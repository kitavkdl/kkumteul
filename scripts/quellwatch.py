"""늘 치는 소수의 치기만 막으면, 남은 개체들끼리의 다툼이 느는가 — 팔(arm)에 따라 일부 개체의 치기만 막고 막히지 않은 개체들의 치기를 세는 도구.

체크포인트를 열어 N스텝 더 돌린다. 막는 것 말고는 세계를 안 건드리고 난수 순서도 안 바꾼다(계수기 norm_measure만 켠다 — stealwatch · witnesswatch와 같다).

    python scripts/quellwatch.py <체크포인트.npz 또는 실행 폴더> --arm base|top|ctrl [--steps 3000] [--k K] [--sched <top 팔의 결과.json>]
                                 [--cmax 40] [--code <코드 사본 폴더>] [--set 이름=값 ...] [--out 결과.json]

--code: 그 체크포인트를 만든 코드 사본(안에 kkumteul/ 이 있는 폴더). 안 주면 이 스크립트가 든 레포의 코드로 읽는다.
--set:  읽은 뒤 덮어쓸 설정.

팔
  base ㉮ 그대로(아무도 안 막음).
  top  ㉯ 읽는 동안 자발 침 횟수가 K번째에 닿은 개체를 그다음 스텝부터 죽을 때까지 막는다(--k 필수). 막힌 개체는 뇌의 치기 출력만 0으로 눌린다
       (몸 · 뇌 · 다른 출력은 그대로 — 근육은 안 쓰이고 뇌는 친 줄 안다).
  ctrl ㉰ 대조: --sched로 받은 top 팔의 막은 일정(스텝 · 그 개체의 나이)대로, 같은 스텝에 "읽는 동안 한 번도 안 친 · 아직 안 막힌 · 살아 있는 개체" 가운데
       나이가 가장 가까운 하나(동률이면 id가 작은 쪽 — 세계의 난수는 안 쓴다)를 막는다. 고를 개체가 없으면 건너뛰고 수를 센다.
       K를 안 주면 --sched 파일에 적힌 K를 쓴다.

막는 법
  stealwatch._install로 공격 단계를 감싼 뒤 그 위에 한 겹 더 감싼다: 공격 단계 직전에 모든 칸의 치기 출력 원본을 복사해 두고, 막힌 개체(살아 있고 id가 막힌 집합에 든 칸)의 값을
  0으로 누른 채 안쪽 감싸개(→ 엔진 공격 단계)를 부른 뒤 곧바로 원본으로 되돌린다. 안쪽 감싸개의 스냅샷은 눌린 값을 보므로 다시 셈이 엔진과 맞는다.
  막힌 집합이 비면(base) 세계는 그대로다. 충동 구간(norm_impulse > 0)은 막은 개체도 강제로 치게 하므로 top · ctrl 팔은 거부한다.

센 것 — 누적 배열은 모두 모양 (2, cmax + 1): 첫 축 = 읽기 앞 절반 / 뒤 절반, 둘째 축 = min(그 개체의 앞선 자발 침 횟수 c, cmax). 그 스텝에 막혀 있지 않은 개체만 넣는다.
  alive_steps 살아 있는 개체-스텝 · awake_rows 깨어 있는 줄 · cmd_rows 깨어 있고 치기 출력 원본 > 0인 줄 · touch_lines 닿은 줄(meetwatch의 줄: 닿는 짝 (i, j)마다
  깨어 있는 쪽 몫으로 하나씩) · hits 자발 침(친 쪽의 c로) · loss 그 침이 맞은 쪽에게서 깎은 양(친 쪽의 c로, hit_dmg + hit_rob) ·
  near_bush 덤불 곁(cfg.bush_reach 안)의 개체-스텝 · eaten 먹어 얻은 양.
  막힌 쪽은 절반별 스칼라: b_alive_steps · b_touch_lines · b_want_rows(깨어 있고 원본 치기 출력 > 0) · b_near_bush · b_eaten · b_deaths.

요약: "남은 개체" = 안 막힌 · c < K인 개체. summarize(acc, K)가 침 ÷ 닿은 줄 · 침 ÷ 1,000 살아 있는 스텝 · 새로 치기 시작한 개체(c = 0 칸의 침) · 뺏긴 양 · 덤불 곁 몫 · 치기 명령 몫 · 먹음을 낸다.
  세 팔이 같은 K로 같은 무리를 견준다(JSON의 누적 배열 원본으로 다른 K로 다시 더할 수도 있다).
"""
import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
import bushwatch as bw  # noqa: E402
import meetwatch as mw  # noqa: E402
import stealwatch as sw  # noqa: E402

ARMS = ("base", "top", "ctrl")
ARR = ("alive_steps", "awake_rows", "cmd_rows", "touch_lines", "hits", "loss", "near_bush", "eaten")
HALF = ("b_alive_steps", "b_touch_lines", "b_want_rows", "b_near_bush", "b_eaten", "b_deaths", "pop_sum", "pop_unblk_sum", "pop_blk_sum",
        "step_n", "deaths_unblk", "births_nat", "hits_on_blocked", "imp_hits")
SUM_NAMES = ("front", "back", "all")
SUM_TEXT = (("alive_steps", "남은 개체-스텝", 0), ("hit_per_touch", "침 ÷ 닿은 줄", 4), ("hits_per_1k", "침 ÷ 1,000 살아 있는 스텝", 3),
            ("starters", "새로 치기 시작한 개체 수", 0), ("starters_per_1k", "  ÷ 1,000 살아 있는 스텝(c=0)", 3), ("loss_per_1k", "뺏긴 양 ÷ 1,000 살아 있는 스텝", 3),
            ("bush_share", "덤불 곁 몫", 4), ("cmd_share", "치기 명령 몫(깨어 있는 줄 중)", 4), ("eaten_per_1k", "먹음 ÷ 1,000 살아 있는 스텝", 3))


# ---------------------------------------------------------------- 순수 함수(시험할 수 있게)
def pick_control(ids, ages, ok, want_age):
    """ok인 칸 가운데 나이가 want_age에 가장 가까운 개체의 id(동률이면 작은 id). 없으면 None. 세계의 난수는 안 쓴다."""
    ids, ages, ok = np.asarray(ids), np.asarray(ages), np.asarray(ok, dtype=bool)
    idx = np.flatnonzero(ok)
    if len(idx) == 0:
        return None
    d = np.abs(ages[idx].astype(np.float64) - float(want_age))
    return int(ids[idx][np.lexsort((ids[idx], d))[0]])


def k_table(final_counts, kmax=20):
    """K = 1 … kmax마다 {k, n_ge(끝 cnt ≥ K인 개체 수), share_ge(그들이 낸 침의 몫), share_over(K번째를 넘는 침의 몫 Σ max(0, n − K) ÷ 전체)}."""
    n = np.asarray(final_counts, dtype=np.int64)
    tot = int(n.sum())
    rows = []
    for k in range(1, int(kmax) + 1):
        m = n >= k
        rows.append({"k": k, "n_ge": int(m.sum()), "share_ge": float(n[m].sum() / tot) if tot else None,
                     "share_over": float(np.maximum(n - k, 0).sum() / tot) if tot else None})
    return rows


def k_suggest(rows):
    """'끝 cnt ≥ K인 개체의 침 몫'이 0.5에 가장 가까운 K(동률이면 작은 K). 침이 없으면 None."""
    best = None
    for r in rows:
        if r["share_ge"] is None:
            return None
        if best is None or abs(r["share_ge"] - 0.5) < abs(best["share_ge"] - 0.5) - 1e-12:
            best = r
    return None if best is None else best["k"]


def _div(a, b, scale=1.0):
    return None if not b else float(a) / float(b) * scale


def summarize(acc, K):
    """절반별(front · back) + 전체(all)로 '남은 개체'(안 막힌 · c < K) 값을 낸다. acc의 배열은 모양 (2, cmax + 1)."""
    A = {k_: np.asarray(acc[k_], dtype=np.float64) for k_ in ARR}
    K = int(K)
    if K < 1 or K > A["hits"].shape[1] - 1:
        raise ValueError(f"K는 1 이상 cmax({A['hits'].shape[1] - 1}) 이하여야 한다: {K}")
    out = {"K": K}
    for name, rows in zip(SUM_NAMES, ([0], [1], [0, 1])):
        v = {k_: float(A[k_][rows, :K].sum()) for k_ in ARR}
        z = float(A["alive_steps"][rows, 0].sum())
        st0 = float(A["hits"][rows, 0].sum())
        out[name] = {"alive_steps": v["alive_steps"], "hits": v["hits"], "touch_lines": v["touch_lines"],
                     "hit_per_touch": _div(v["hits"], v["touch_lines"]), "hits_per_1k": _div(v["hits"], v["alive_steps"], 1000.0),
                     "starters": st0, "starters_per_1k": _div(st0, z, 1000.0), "loss_per_1k": _div(v["loss"], v["alive_steps"], 1000.0),
                     "bush_share": _div(v["near_bush"], v["alive_steps"]), "cmd_share": _div(v["cmd_rows"], v["awake_rows"]),
                     "eaten_per_1k": _div(v["eaten"], v["alive_steps"], 1000.0)}
    return out


def blocked_summary(acc):
    """막힌 무리의 절반별 · 전체 값."""
    H = {k_: np.asarray(acc[k_], dtype=np.float64) for k_ in HALF}
    out = {}
    for name, rows in zip(SUM_NAMES, ([0], [1], [0, 1])):
        g = {k_: float(H[k_][rows].sum()) for k_ in HALF}
        sn = g["step_n"]
        out[name] = {"pop_mean": _div(g["pop_sum"], sn), "pop_unblk_mean": _div(g["pop_unblk_sum"], sn), "pop_blk_mean": _div(g["pop_blk_sum"], sn),
                     "alive_steps": g["b_alive_steps"], "touch_lines": g["b_touch_lines"], "want_rows": g["b_want_rows"],
                     "bush_share": _div(g["b_near_bush"], g["b_alive_steps"]), "eaten_per_1k": _div(g["b_eaten"], g["b_alive_steps"], 1000.0),
                     "deaths": g["b_deaths"], "deaths_unblk": g["deaths_unblk"], "births_nat": g["births_nat"],
                     "hits_on_blocked": g["hits_on_blocked"], "imp_hits": g["imp_hits"]}
    return out


# ---------------------------------------------------------------- 막는 감싸개
def _install_block(st, box, state):
    """stealwatch의 감싸개 위에 한 겹 더: 막힌 개체의 치기 출력만 공격 단계 동안 0으로 누르고 곧바로 원본으로 되돌린다.
    state["blk_arr"] = 막힌 id 배열(읽고만 한다) · 스텝마다 state["last"] = (치기 출력 원본 복사, 막힌 칸 마스크)를 남긴다. 되돌릴 원래 공격 단계를 돌려준다."""
    from kkumteul.config import ACT_ATTACK
    orig = sw._install(st, box)
    inner = st.attack

    def wrapped(step, s, fs, isp):
        act0 = s.act[:, ACT_ATTACK].copy()
        ba = state["blk_arr"]
        m = (s.alive & np.isin(s.ids, ba)) if len(ba) else np.zeros(len(s.alive), dtype=bool)
        idx = np.flatnonzero(m)
        if len(idx):
            s.act[idx, ACT_ATTACK] = 0.0
        try:
            inner(step, s, fs, isp)
        finally:
            if len(idx):
                s.act[idx, ACT_ATTACK] = act0[idx]
        state["last"] = (act0, m)

    st.attack = wrapped
    return orig


# ---------------------------------------------------------------- 세계 읽기
def watch(world, steps, arm="base", k=None, sched=None, cmax=40):
    from kkumteul import kernels as kn
    from kkumteul import stages as st
    if arm not in ARMS:
        raise ValueError(f"팔은 {ARMS} 가운데 하나: {arm}")
    cfg = world.cfg
    if not cfg.conflict_enabled:
        raise ValueError("공격(conflict_enabled)이 꺼진 세계다 — 칠 일이 없다")
    if cfg.passive:
        raise ValueError("대조 실행(passive)은 죽음 · 출생이 따로 정해져 읽지 않는다")
    cmax, steps = int(cmax), int(steps)
    if arm == "top" and (k is None or int(k) < 1):
        raise ValueError("top 팔은 --k(1 이상)가 필요하다")
    if k is not None and int(k) > cmax:
        raise ValueError(f"k({k})는 cmax({cmax}) 이하여야 한다")
    if arm == "ctrl" and sched is None:
        raise ValueError("ctrl 팔은 --sched(top 팔의 막은 일정)가 필요하다")
    if not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    P0 = sw._params(st, world.fs, world.isp)
    if arm != "base" and P0["imp_p"] > 0.0:
        raise ValueError("충동 구간(norm_impulse > 0)은 막은 개체도 강제로 치게 한다 — top · ctrl 팔은 못 읽는다")
    s = world.s
    n_slots = len(s.alive)
    t0 = int(world.step_no)
    reach = float(getattr(cfg, "bush_reach", 3.0))
    bx, by, _real = bw.bush_sites(world)
    k = None if k is None else int(k)
    sched = sorted(sched or [], key=lambda e: (int(e["t"]), int(e["id"])))

    acc = {k_: np.zeros((2, cmax + 1)) for k_ in ARR}
    acc.update({k_: np.zeros(2) for k_ in HALF})
    rec = {}                                   # id -> [읽는 동안 자발 침 횟수, 첫 침 스텝, 첫 침 때 나이]
    slot_id = np.full(n_slots, -1, dtype=np.int64)
    slot_cnt = np.zeros(n_slots, dtype=np.int64)
    blocked, hit_set = set(), set()
    state = {"blk_arr": np.zeros(0, dtype=np.int64), "last": None}
    schedule, picked, skipped, si = [], [], 0, 0
    box = []
    orig = _install_block(st, box, state)
    bad, seen, max_err = 0, 0, 0.0
    tot = {"hits_sp": 0, "hits_imp": 0}

    def block(ident):
        blocked.add(int(ident))
        state["blk_arr"] = np.array(sorted(blocked), dtype=np.int64)

    try:
        for _ in range(steps):
            t = int(world.step_no)
            half = int((t - t0) >= steps // 2)
            if arm == "ctrl":
                while si < len(sched) and int(sched[si]["t"]) <= t:     # 막기 시작 스텝이 된 일정: 이 스텝 공격 단계부터 막는다
                    e = sched[si]
                    si += 1
                    ages = s.age if getattr(s, "age", None) is not None else np.zeros(n_slots)
                    elig = s.alive & ~np.isin(s.ids, np.fromiter(hit_set, dtype=np.int64, count=len(hit_set))) & ~np.isin(s.ids, state["blk_arr"])
                    pid = pick_control(s.ids, ages, elig, e["age"])
                    if pid is None:
                        skipped += 1
                        continue
                    block(pid)
                    pa = int(ages[np.flatnonzero(s.ids == pid)[0]])
                    picked.append({"t": t, "id": pid, "age": pa, "want_age": int(e["age"])})
            ids0 = s.ids.copy()
            eaten0 = s.eaten.copy()
            nb0 = len(world.births)
            world.step()
            if not box:
                raise RuntimeError("공격 단계가 안 돌았다")
            sn = box.pop()
            act0, blk = state["last"]
            rp = sw.replay_attack(sn)
            chk = sw.check_replay(sn, rp)
            seen += 1
            bad += int(not chk["ok"])
            max_err = max(max_err, chk["energy_err"])
            ids, alive, P = sn["ids"], sn["alive"], sn["P"]
            age = sn["age"] if sn.get("age") is not None else np.zeros(n_slots, dtype=np.int64)
            # 칸 → 개체 기록
            need = slot_id != ids
            if need.any():
                for sl in np.flatnonzero(need & alive).tolist():
                    slot_cnt[sl] = rec.setdefault(int(ids[sl]), [0, -1, -1])[0]
                slot_cnt[need & ~alive] = 0
                slot_id[need] = ids[need]
            nbm = alive & ~blk
            cbin = np.minimum(slot_cnt, cmax)
            awake = alive & (sn["asleep"] <= 0.0)

            def add(name, mask, w=None):
                acc[name][half] += np.bincount(cbin[mask], weights=None if w is None else w[mask], minlength=cmax + 1)

            add("alive_steps", nbm)
            add("awake_rows", awake & nbm)
            add("cmd_rows", awake & nbm & (act0 > 0.0))
            acc["b_alive_steps"][half] += int((alive & blk).sum())
            acc["b_want_rows"][half] += int((awake & blk & (act0 > 0.0)).sum())
            # 닿은 줄
            i, j = mw.touch_pairs(sn["x"], sn["y"], alive & (sn["energy"] > 0.0), P["W"], P["H"], P["reach2"])
            for own in (i, j):
                lo = awake[own]
                acc["touch_lines"][half] += np.bincount(cbin[own[lo & ~blk[own]]], minlength=cmax + 1)
                acc["b_touch_lines"][half] += int((lo & blk[own]).sum())
            # 침
            ha, hv, himp = rp["hit_att"], rp["hit_vic"], rp["hit_imp"]
            ok = ~himp & ~blk[ha] if len(ha) else np.zeros(0, dtype=bool)
            acc["hits"][half] += np.bincount(cbin[ha[ok]], minlength=cmax + 1)
            acc["loss"][half] += np.bincount(cbin[ha[ok]], weights=(rp["hit_dmg"] + rp["hit_rob"])[ok], minlength=cmax + 1)
            acc["hits_on_blocked"][half] += int(blk[hv].sum()) if len(hv) else 0
            acc["imp_hits"][half] += int(himp.sum())
            tot["hits_sp"] += int((~himp).sum())
            tot["hits_imp"] += int(himp.sum())
            # 덤불 곁
            near = np.zeros(n_slots, dtype=bool)
            ai = np.flatnonzero(alive)
            if len(ai):
                near[ai] = bw.nearest_bush(sn["x"][ai], sn["y"][ai], bx, by, reach, P["W"], P["H"]) >= 0
            add("near_bush", nbm & near)
            acc["b_near_bush"][half] += int((blk & near).sum())
            # 먹음(칸이 다른 개체로 바뀐 칸은 뺀다)
            d = np.maximum(sn["eaten"] - eaten0, 0.0)
            valid = alive & (ids == ids0)
            add("eaten", nbm & valid, d)
            acc["b_eaten"][half] += float(d[blk & valid].sum())
            # 죽음 · 출생 · 머릿수
            died = alive & ((~s.alive) | (s.ids != ids))
            acc["deaths_unblk"][half] += int((died & ~blk).sum())
            acc["b_deaths"][half] += int((died & blk).sum())
            nb0 = nb0 if len(world.births) >= nb0 else 0
            for r_ in world.births[nb0:]:
                acc["births_nat"][half] += int((r_["kind"] == kn.BIRTH_NATURAL).sum())
            acc["pop_sum"][half] += int(alive.sum())
            acc["pop_unblk_sum"][half] += int(nbm.sum())
            acc["pop_blk_sum"][half] += int((alive & blk).sum())
            acc["step_n"][half] += 1
            # 개체별 횟수 · 막기(막기는 다음 스텝부터)
            for a in ha[ok].tolist():
                ident = int(ids[a])
                r_ = rec[ident]
                if r_[0] == 0:
                    r_[1], r_[2] = t, int(age[a])
                    hit_set.add(ident)
                r_[0] += 1
                slot_cnt[a] += 1
                if arm == "top" and r_[0] == k:
                    schedule.append({"t": t + 1, "id": ident, "age": int(age[a])})
                    block(ident)
    finally:
        st.attack = orig
    skipped += max(len(sched) - si, 0)         # 읽기가 끝나도록 막기 시작 스텝이 안 온 일정
    end_t = int(world.step_no)
    base = {"steps": steps, "end_step": end_t, "pop_mean": float(acc["pop_sum"].sum() / max(acc["step_n"].sum(), 1))}
    if not seen:
        return {**base, "note": "읽은 스텝이 없다"}
    counts = np.array([r_[0] for r_ in rec.values()], dtype=np.int64)
    kt = k_table(counts, 20)
    ks = k_suggest(kt)
    k_used = k if k is not None else ks
    if k_used is None:
        k_used = 1
    k_used = min(int(k_used), cmax)
    top30 = sorted(((ident, r_[0], r_[1], r_[2]) for ident, r_ in rec.items() if r_[0] > 0), key=lambda v: (-v[1], v[2], v[0]))[:30]
    res = {**base, "params": {"arm": arm, "k": k, "k_used": k_used, "cmax": cmax, "t0": t0, "bush_reach": reach, "n_bush": int(len(bx))}}
    res["replay"] = {"steps": seen, "bad_steps": bad, "max_energy_err": max_err}
    res["hits"] = {"sp": tot["hits_sp"], "imp": tot["hits_imp"]}
    res["acc"] = {k_: np.asarray(v).tolist() for k_, v in acc.items()}
    res["summary"] = summarize(acc, k_used)
    res["blocked"] = blocked_summary(acc)
    res["final_hist"] = np.bincount(np.minimum(counts, cmax), minlength=cmax + 1).tolist()
    res["k_table"] = kt
    res["k_suggest"] = ks
    res["top30"] = [{"id": a, "cnt": b, "first_t": c, "first_age": d_} for a, b, c, d_ in top30]
    res["n_blocked"] = len(blocked)
    res["blocked_cnt"] = [[ident, rec[ident][0] if ident in rec else 0] for ident in sorted(blocked)]    # 막힌 개체의 끝 횟수(top은 K · ctrl은 0이어야 한다)
    if arm == "top":
        res["schedule"] = schedule
    if arm == "ctrl":
        res["picked"] = picked
        res["skipped"] = skipped
    res["caveats"] = _caveats(res)
    return res


def _caveats(res):
    pm, r = res["params"], res["replay"]
    c = [f"침은 stealwatch의 공격 단계 다시 셈이 낸 것이고 엔진 상태와 스텝마다 대조했다: 어긋난 스텝 {r['bad_steps']}/{r['steps']} (0이어야 한다).",
         "막힌 개체는 뇌의 치기 출력만 공격 단계 동안 0으로 눌린다 — 몸 · 뇌는 그대로라 근육은 안 쓰이고 뇌는 자기가 친 줄 안다(자기 출력 원본은 되돌려 둔다). "
         "치기 값(attack_cost × 출력)도 안 낸다(실제로는 쳤다면 냈을 비용이라 막힌 개체가 그만큼 에너지를 아낀다). 이웃의 출력을 읽는 규칙(fight_rule=hawk)이 켜져 있으면 막힌 개체의 출력은 눌린 0으로 읽힌다.",
         "횟수 c는 읽는 동안 센 자발 침뿐이다 — 읽기 앞의 버릇은 모른다(처음에 c = 0인 개체 가운데 이미 늘 치던 개체가 섞여 있다). 그래서 K번째 침에 닿은 개체를 막아도 '늘 치는' 개체를 다 막은 것은 아니다.",
         "팔끼리는 첫 막기 뒤 갈라진 다른 세계다(막은 개체가 얻지 못한 에너지 · 이웃의 처지가 달라져 그 뒤의 난수 쓰임과 사건이 어긋난다). 같은 체크포인트에서 첫 막기 전까지만 같다.",
         "남은 개체 = 안 막힌 · c < K인 개체(같은 K로 세 팔을 견준다). c는 스텝마다 오르므로 한 개체가 읽는 동안 여러 칸(c)에 걸쳐 든다 — 팔마다 c 구성이 달라질 수 있다.",
         "충동 침은 세지 않는다(수만 낸다). 침은 침 맞은 쪽 기준이 아니라 친 쪽의 c로 모으고 '뺏긴 양'도 친 쪽의 c 칸에 넣었다(그 침이 맞은 쪽에게서 깎은 양)."]
    if pm["arm"] == "ctrl":
        c.append(f"대조 고르기는 나이만 맞춘다(안 친 · 안 막힌 · 살아 있는 개체 중 가장 가까운 나이, 동률은 작은 id). 에너지 · 위치 · 유전은 안 맞춘다. 건너뜀 {res['skipped']}.")
    return c


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "    -" if v is None else f"{v:.{d}f}"


def table(res) -> str:
    if "note" in res:
        return f"{res['note']} (steps={res['steps']})"
    L = []
    pm, r, sm, bl = res["params"], res["replay"], res["summary"], res["blocked"]
    L.append(f"팔 {pm['arm']} · K {sm['K']}{'' if pm['k'] is not None else ' (제안값)'} · 스텝 {res['steps']} (끝 {res['end_step']}) · cmax {pm['cmax']}")
    L.append(f"[검증] 어긋난 스텝 {r['bad_steps']}/{r['steps']} · 자발 침 {res['hits']['sp']} · 충동 침 {res['hits']['imp']} · 평균 머릿수 {res['pop_mean']:.0f}"
             f" (안 막힌 {_f(bl['all']['pop_unblk_mean'], 0).strip()} · 막힌 {_f(bl['all']['pop_blk_mean'], 1).strip()})")
    if pm["arm"] == "base":
        L.append("[팔] 아무도 안 막음")
    elif pm["arm"] == "top":
        L.append(f"[팔] 막은 개체 {res['n_blocked']} (K = {pm['k']}번째 침 뒤 죽을 때까지) · 막힌 개체가 맞은 침 {int(bl['all']['hits_on_blocked'])}")
    else:
        L.append(f"[팔] 고른 대조 {len(res['picked'])} · 건너뜀 {res['skipped']} · 막힌 개체가 맞은 침 {int(bl['all']['hits_on_blocked'])}")
    L.append(f"\n[남은 개체 = 안 막힌 · c < {sm['K']}]  {'값':32s}{'앞 절반':>11s}{'뒤 절반':>11s}{'전체':>11s}")
    for key, label, d in SUM_TEXT:
        L.append(f"  {label:34s}" + "".join(f"{_f(sm[n][key], d):>11s}" for n in SUM_NAMES))
    b = bl["all"]
    L.append(f"[막힌 무리] 살아 있는 스텝 {int(b['alive_steps'])} · 닿은 줄 {int(b['touch_lines'])} · 치려 한 줄 {int(b['want_rows'])} · 덤불 곁 몫 {_f(b['bush_share'], 3).strip()}"
             f" · 먹음/1,000 {_f(b['eaten_per_1k'], 3).strip()} · 죽음 {int(b['deaths'])}")
    L.append(f"[그 밖] 안 막힌 개체 죽음 {int(b['deaths_unblk'])} · 자연 출생 {int(b['births_nat'])} · 앞 절반 평균 머릿수 {_f(bl['front']['pop_mean'], 0).strip()}"
             f" · 뒤 절반 {_f(bl['back']['pop_mean'], 0).strip()}")
    if pm["arm"] == "base":
        L.append(f"\n[K 표] 끝 cnt ≥ K인 개체 수 · 그들의 침 몫 · K번째를 넘는 침 몫 (제안 K = {res['k_suggest']})")
        kt = res["k_table"]
        half = (len(kt) + 1) // 2
        for a_ in range(half):
            line = ""
            for x in (kt[a_], kt[a_ + half] if a_ + half < len(kt) else None):
                if x is not None:
                    line += f"  K={x['k']:2d} 수 {x['n_ge']:5d} 몫 {_f(x['share_ge'], 3)} 넘음 {_f(x['share_over'], 3)}   "
            L.append(line.rstrip())
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--arm", required=True, choices=ARMS)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--k", type=int, default=None, help="top 팔: 자발 침이 K번째에 닿은 개체를 막는다(필수). base · ctrl: 요약에 쓸 K(기본: base는 제안값, ctrl은 --sched의 K)")
    ap.add_argument("--sched", default=None, help="ctrl 팔: top 팔의 결과 json(그 안의 schedule)")
    ap.add_argument("--cmax", type=int, default=40)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.arm == "top" and a.k is None:
        raise SystemExit("--arm top은 --k가 필요하다")
    if a.arm == "ctrl" and not a.sched:
        raise SystemExit("--arm ctrl은 --sched(top 팔의 결과 json)가 필요하다")
    sched, k = None, a.k
    if a.arm == "ctrl":
        sj = json.loads(Path(a.sched).read_text())
        sched = sj["schedule"]
        if k is None:
            k = sj.get("params", {}).get("k")
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import checkpoint as ckpt
    p = Path(a.path)
    if p.is_dir():
        p = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)[-1][1]
    world, meta = ckpt.load(p)
    if a.set:
        world.set_config(world.cfg.with_overrides(list(a.set)))
    t_start = time.time()
    res = watch(world, a.steps, a.arm, k, sched, a.cmax)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 (체크포인트 열기 제외) · 스텝당 {res['seconds'] / max(res['steps'], 1):.3f}초")
    if "caveats" in res:
        print("\n[주의 · 근사]")
        for c in res["caveats"]:
            print("  - " + c)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(f"\n저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
