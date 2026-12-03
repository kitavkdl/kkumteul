"""덤불 주인을 친 개체를 제3자가 그 뒤에 더 치는가 — 덤불 곁 침만 사건으로 잡아 "맞은 쪽이 그 덤불의 주인인 침"과 "주인이 아닌 침"을 갈라 읽는 도구.

한 마리만 뜯는 덤불(bush_single) 판의 체크포인트를 열어 N스텝 더 돌리며 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(계수기 norm_measure만 켠다 — witnesswatch와 같다).

    python scripts/ownwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 5000] [--window 200] [--code <코드 사본 폴더>] [--set 이름=값 ...] [--out 결과.json]
                               [--max-ctrl 4] [--seed 0] [--clean-gap 2W] [--boot 200]

팔(사건 = 자발 침 A → B 가운데 맞은 쪽 B가 덤불 곁(cfg.bush_reach 안)에 있던 침)
  own  B가 곁에 둔 덤불의 주인(f_otag = B의 id — 그 스텝 앞이나 뒤의 값 어느 쪽이든).
  non  B가 덤불 곁이지만 주인이 아니다. 침 기록 쪽에서는 친 쪽 A가 주인인 침(주인이 남을 침)과 아닌 침으로 더 가른다.

읽는 것
  ㉮ 창 읽기(witnesswatch.WitnessTracker를 팔마다 하나씩): 구경꾼 C = A · B 둘 다 시야 반지름 안에 둔 깨어 있는 제3자. C가 A를 대한 값(침 ÷ 닿은 줄 · 치기 명령 몫 ·
     닿은 줄 · 두려움)의 뒤 ÷ 앞, 대조 D(같은 C의 시야 안 · 앞 창에 아무도 안 친 개체)와의 이중 비 A÷D. 팔 견줌 = own의 이중 비 ÷ non의 이중 비.
  ㉯ 침 기록 읽기(짧은 창): 사건마다 그 뒤 k스텝 (t, t + k]과 앞 k스텝 [t − k, t)에
     · 되침: B가 A를 친 사건의 몫(k = 5 · 20)
     · 제3자 침: A · B가 아닌 개체가 A를 친 횟수(k = 20 · 100) — 구경꾼 조건 없이 세계의 모든 침에서 센다.
  ㉰ 되돌아옴(ReturnTracker): 주인 A에게 맞은 곁의 비주인 B(팔 non_ao)가 그 뒤 창 [t + 1, t + 49] · [t + 50, t + 200] · [t + 201, t + 1000]에 그 덤불 자리의 닿는 거리 안에 다시 있는가.
     바탕 D = 같은 스텝 그 덤불 곁에 있던 비주인 가운데 그 스텝에 안 맞았고 앞 50스텝에 주인에게 맞은 적도 없는 개체(B와 잠 상태가 같은 것만).
     창 끝까지 산 줄만 분모. 같은 B가 50스텝 안에 또 맞은 것은 같은 판으로 보고 새 사건으로 안 센다.
     다른 덤불 = 같은 창에 그 덤불 말고 다른 덤불(자리가 다른 산 덤불)의 닿는 거리 안에 든 몫 — 떠날 곳이 있는가.
"""
import argparse
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
import ctxwatch as cw  # noqa: E402
import hitwatch as hw  # noqa: E402
import meetwatch as mw  # noqa: E402
import stealwatch as sw  # noqa: E402
import witnesswatch as ww  # noqa: E402

OWN, NON_AO, NON_AN, ELSE = 0, 1, 2, 3
ARM_TEXT = {"own": "맞은 쪽이 주인", "non": "맞은 쪽이 주인 아님", "non_ao": "  └ 친 쪽이 주인", "non_an": "  └ 친 쪽도 주인 아님"}
RET_K = (5, 20)
THIRD_K = (20, 100)
BACK_BINS = ((1, 49), (50, 200), (201, 1000))      # 셋째 창은 '다른 덤불로 떠났는가'용 — 200스텝 안에는 다른 덤불에 거의 못 닿는다
BACK_GAP = 50


# ---------------------------------------------------------------- 순수 함수(시험할 수 있게)
def _near(x, y, alive, bx, by, W, H, reach):
    """(산 칸 번호 a, 곁 행렬 nb[산 칸, 덤불], 거리 제곱 d2)."""
    a = np.flatnonzero(alive)
    d2 = hw.wdiff(np.asarray(x)[a][:, None] - np.asarray(bx)[None, :], W) ** 2 + hw.wdiff(np.asarray(y)[a][:, None] - np.asarray(by)[None, :], H) ** 2
    return a, d2 <= float(reach) ** 2, d2


def bush_flags(x, y, ids, alive, bx, by, ot_pre, ot_post, W, H, reach, pre=None):
    """칸마다 (덤불 곁인가, 곁에 둔 덤불의 주인인가). 주인 = 그 덤불의 f_otag(스텝 앞 값 ot_pre 또는 뒤 값 ot_post)가 그 개체의 id."""
    n = len(x)
    near, owner = np.zeros(n, dtype=bool), np.zeros(n, dtype=bool)
    if not np.any(alive) or not len(bx):
        return near, owner
    a, nb, _ = pre if pre is not None else _near(x, y, alive, bx, by, W, H, reach)
    ia = np.asarray(ids)[a][:, None]
    mine = nb & ((np.asarray(ot_pre)[None, :] == ia) | (np.asarray(ot_post)[None, :] == ia))
    near[a], owner[a] = nb.any(1), mine.any(1)
    return near, owner


def pick_bush(nb_row, d2_row, owned_by_a):
    """맞은 개체가 곁에 둔 덤불 가운데 하나: 친 주인의 덤불이 있으면 그것(여럿이면 가까운 것), 없으면 가장 가까운 곁 덤불. 없으면 -1."""
    nb_row, d2_row = np.asarray(nb_row, dtype=bool), np.asarray(d2_row, dtype=float)
    for m in (nb_row & np.asarray(owned_by_a, dtype=bool), nb_row):
        if m.any():
            return int(np.flatnonzero(m)[np.argmin(d2_row[m])])
    return -1


class ReturnTracker:
    """사건(스텝 t · 개체 id · 덤불 자리) 줄마다, 그 뒤 창 [t + lo, t + hi]에 그 개체가 덤불 자리의 닿는 거리 안에 있던 스텝을 센다.
    kind 0 = 주인에게 맞은 개체 B · 1 = 바탕 D(같은 스텝 같은 덤불 곁의 안 맞은 비주인)."""

    def __init__(self, W, H, reach, bins=BACK_BINS):
        self.W, self.H, self.r2 = float(W), float(H), float(reach) ** 2
        self.bins = tuple((int(lo), int(hi)) for lo, hi in bins)
        self.hi = max(hi for _, hi in self.bins)
        self.t, self.uid, self.bx, self.by, self.kind, self.ev = [], [], [], [], [], []
        self.near, self.seen, self.end = [], [], []          # 줄마다 창별: 곁이던 스텝 수 · 살아 있던 스텝 수 · 창 끝 스텝에 살아 있었나
        self.other = []                                      # 줄마다 창별: 다른 덤불 곁이던 스텝 수
        self.act = []
        self.n_ev = 0

    def add_event(self, t, b_id, bx, by, ctrl_ids=()):
        for kind, u in [(0, b_id)] + [(1, c) for c in ctrl_ids]:
            self.act.append(len(self.t))
            self.t.append(int(t)), self.uid.append(int(u)), self.bx.append(float(bx)), self.by.append(float(by)), self.kind.append(kind), self.ev.append(self.n_ev)
            self.near.append([0] * len(self.bins)), self.seen.append([0] * len(self.bins)), self.end.append([False] * len(self.bins))
            self.other.append([0] * len(self.bins))
        self.n_ev += 1

    def update(self, t, ids, x, y, bush_x=None, bush_y=None):
        """스텝 t의 산 개체(id · 자리)와 그 스텝의 산 덤불 자리(주면 '다른 덤불 곁'도 센다). 사건이 난 스텝보다 뒤 스텝에만 센다."""
        self.act = [r for r in self.act if self.t[r] + self.hi >= t]
        if not self.act or not len(ids):
            return
        ids = np.asarray(ids, dtype=np.int64)
        o = np.argsort(ids, kind="stable")
        rows = np.asarray(self.act, dtype=np.int64)
        u = np.asarray([self.uid[r] for r in self.act], dtype=np.int64)
        p = np.minimum(np.searchsorted(ids[o], u), len(ids) - 1)
        here = ids[o][p] == u
        k = o[p]
        d2 = hw.wdiff(np.asarray(x, dtype=float)[k] - np.asarray([self.bx[r] for r in self.act]), self.W) ** 2 \
            + hw.wdiff(np.asarray(y, dtype=float)[k] - np.asarray([self.by[r] for r in self.act]), self.H) ** 2
        nr = here & (d2 <= self.r2)
        ot = np.zeros(len(rows), dtype=bool)
        if bush_x is not None and len(bush_x):
            gx, gy = np.asarray(bush_x, dtype=float), np.asarray(bush_y, dtype=float)
            ex, ey = np.asarray([self.bx[r] for r in self.act]), np.asarray([self.by[r] for r in self.act])
            du = hw.wdiff(np.asarray(x, dtype=float)[k][:, None] - gx[None, :], self.W) ** 2 + hw.wdiff(np.asarray(y, dtype=float)[k][:, None] - gy[None, :], self.H) ** 2
            same = hw.wdiff(ex[:, None] - gx[None, :], self.W) ** 2 + hw.wdiff(ey[:, None] - gy[None, :], self.H) ** 2 <= 1e-6
            ot = here & ((du <= self.r2) & ~same).any(1)
        for q in np.flatnonzero(here).tolist():
            r, dt = int(rows[q]), t - self.t[int(rows[q])]
            for b, (lo, hi) in enumerate(self.bins):
                if lo <= dt <= hi:
                    self.seen[r][b] += 1
                    self.near[r][b] += int(nr[q])
                    self.other[r][b] += int(ot[q])
                    if dt == hi:
                        self.end[r][b] = True

    def result(self, t_last):
        """창이 읽기 안에 다 든 줄만. 창 끝까지 산 줄에서: 돌아옴 몫(곁이던 스텝이 하나라도) · 곁에 머문 스텝 몫 평균."""
        t, kind = np.asarray(self.t, dtype=np.int64), np.asarray(self.kind, dtype=np.int64)
        near, seen, end, other = (np.asarray(v).reshape(len(t), len(self.bins)) for v in (self.near, self.seen, self.end, self.other))
        out = {"events": int(self.n_ev), "bins": {}}
        for b, (lo, hi) in enumerate(self.bins):
            full = t + hi <= t_last
            g = {}
            for name, kd in (("B", 0), ("D", 1)):
                m = full & (kind == kd)
                ok = m & end[:, b].astype(bool)
                n = int(ok.sum())
                g[name] = {"rows": int(m.sum()), "alive_end": n, "died_frac": 1.0 - n / int(m.sum()) if m.any() else None,
                           "back": int((near[ok, b] > 0).sum()), "back_frac": float((near[ok, b] > 0).mean()) if n else None,
                           "stay_frac": float((near[ok, b] / np.maximum(seen[ok, b], 1)).mean()) if n else None,
                           "other": int((other[ok, b] > 0).sum()), "other_frac": float((other[ok, b] > 0).mean()) if n else None,
                           "other_stay_frac": float((other[ok, b] / np.maximum(seen[ok, b], 1)).mean()) if n else None}
            g["B_over_D"] = None if not (g["B"]["back_frac"] is not None and g["D"]["back_frac"]) else g["B"]["back_frac"] / g["D"]["back_frac"]
            g["stay_B_over_D"] = None if not (g["B"]["stay_frac"] is not None and g["D"]["stay_frac"]) else g["B"]["stay_frac"] / g["D"]["stay_frac"]
            g["other_B_over_D"] = None if not (g["B"]["other_frac"] is not None and g["D"]["other_frac"]) else g["B"]["other_frac"] / g["D"]["other_frac"]
            out["bins"][f"{lo}-{hi}"] = g
        return out


def classify(near, owner, ha, hv):
    """침(친 칸 ha → 맞은 칸 hv)마다 팔 번호: OWN 맞은 쪽이 덤불 곁 주인 · NON_AO 맞은 쪽은 곁의 비주인이고 친 쪽이 주인 · NON_AN 둘 다 주인 아님 · ELSE 덤불 밖."""
    ha, hv = np.asarray(ha, dtype=np.int64), np.asarray(hv, dtype=np.int64)
    arm = np.full(len(ha), ELSE, dtype=np.int64)
    nb = near[hv]
    arm[nb & owner[hv]] = OWN
    arm[nb & ~owner[hv] & owner[ha]] = NON_AO
    arm[nb & ~owner[hv] & ~owner[ha]] = NON_AN
    return arm


def hitlog_stats(t, a, b, arm, t_first, t_last):
    """침 기록(스텝 · 친 id · 맞은 id · 팔)에서 팔별 짧은 창 값. 앞 · 뒤 k스텝이 읽기 안에 다 드는 사건만 센다.
    되침 = B가 A를 친 일이 그 창에 있던 사건의 몫 · 제3자 침 = A · B가 아닌 개체가 A를 친 횟수(사건당 평균)."""
    t, a, b, arm = (np.asarray(v, dtype=np.int64) for v in (t, a, b, arm))
    by_vic = {}
    for vid in np.unique(b).tolist():
        m = b == vid
        o = np.argsort(t[m], kind="stable")
        by_vic[vid] = (t[m][o], a[m][o])

    def cnt(vid, lo, hi, only=None, skip=None):          # 맞은 개체 vid가 스텝 [lo, hi]에 맞은 횟수(친 쪽 조건)
        if vid not in by_vic:
            return 0
        tt, aa = by_vic[vid]
        sl = slice(np.searchsorted(tt, lo, side="left"), np.searchsorted(tt, hi, side="right"))
        x = aa[sl]
        if only is not None:
            return int((x == only).sum())
        return int((x != skip).sum())
    out = {}
    groups = {"own": (OWN,), "non": (NON_AO, NON_AN), "non_ao": (NON_AO,), "non_an": (NON_AN,)}
    for name, codes in groups.items():
        idx = np.flatnonzero(np.isin(arm, codes))
        g = {"events": int(len(idx)), "ret": {}, "third": {}}
        for k in RET_K:
            ok = idx[(t[idx] - k >= t_first) & (t[idx] + k <= t_last)]
            post = sum(cnt(int(a[e]), int(t[e]) + 1, int(t[e]) + k, only=int(b[e])) > 0 for e in ok)
            pre = sum(cnt(int(a[e]), int(t[e]) - k, int(t[e]) - 1, only=int(b[e])) > 0 for e in ok)
            g["ret"][str(k)] = {"n": int(len(ok)), "post": int(post), "pre": int(pre),
                                "post_frac": post / len(ok) if len(ok) else None, "pre_frac": pre / len(ok) if len(ok) else None}
        for k in THIRD_K:
            ok = idx[(t[idx] - k >= t_first) & (t[idx] + k <= t_last)]
            post = sum(cnt(int(a[e]), int(t[e]) + 1, int(t[e]) + k, skip=int(b[e])) for e in ok)
            pre = sum(cnt(int(a[e]), int(t[e]) - k, int(t[e]) - 1, skip=int(b[e])) for e in ok)
            g["third"][str(k)] = {"n": int(len(ok)), "post": int(post), "pre": int(pre),
                                  "post_per_event": post / len(ok) if len(ok) else None, "pre_per_event": pre / len(ok) if len(ok) else None,
                                  "post_over_pre": post / pre if pre else None}
        out[name] = g
    return out


# ---------------------------------------------------------------- 읽기
def watch(world, steps, window=200, max_ctrl=4, seed=0, gap=20, retreat=5, clean_gap=None, boot=200):
    from kkumteul import kernels as k
    from kkumteul import stages as st
    cfg = world.cfg
    if not cfg.conflict_enabled:
        raise ValueError("공격(conflict_enabled)이 꺼진 세계다 — 칠 일이 없다")
    if cfg.passive:
        raise ValueError("대조 실행(passive)은 읽지 않는다")
    if not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))
        cfg = world.cfg
    s = world.s
    if not hasattr(s, "f_otag"):
        raise ValueError("덤불 주인 칸(f_otag)이 없는 코드다")
    vr, reach = float(cfg.vision_range), float(cfg.bush_reach)
    steps = int(steps)
    t0 = int(world.step_no)
    trs = {"own": ww.WitnessTracker(window, max_ctrl, t0, gap, retreat, clean_gap), "non": ww.WitnessTracker(window, max_ctrl, t0, gap, retreat, clean_gap)}
    box = []
    orig = sw._install(st, box)
    pops, bad, seen = [], 0, 0
    L_t, L_a, L_b, L_arm = [], [], [], []
    owner_rows = near_rows = 0
    back = None
    last_ao, back_skip = {}, 0
    e0, eb = np.zeros(0, dtype=np.int64), np.zeros(0, dtype=bool)
    try:
        for _ in range(steps):
            t = int(world.step_no)
            bj = np.flatnonzero(s.f_alive & (s.f_kind == k.KIND_BUSH))
            ot_pre = s.f_otag[bj].astype(np.int64)
            world.step()
            if not box:
                raise RuntimeError("공격 단계가 안 돌았다")
            sn = box.pop()
            rp = sw.replay_attack(sn)
            chk = sw.check_replay(sn, rp)
            seen += 1
            bad += int(not chk["ok"])
            ids, alive, P = sn["ids"], sn["alive"], sn["P"]
            pops.append(int(alive.sum()))
            awake = alive & (sn["asleep"] <= 0.0)
            ai = np.flatnonzero(alive)
            bxs, bys, ot_post = np.array(s.fx[bj], dtype=float), np.array(s.fy[bj], dtype=float), s.f_otag[bj].astype(np.int64)
            nm = _near(sn["x"], sn["y"], alive, bxs, bys, P["W"], P["H"], reach) if (len(ai) and len(bj)) else None
            near, owner = bush_flags(sn["x"], sn["y"], ids, alive, bxs, bys, ot_pre, ot_post, P["W"], P["H"], reach, pre=nm)
            near_rows += int(near.sum())
            owner_rows += int(owner.sum())
            vi, vj, vd = ww.view_pairs(sn["x"], sn["y"], alive, P["W"], P["H"], vr)
            i, j = mw.touch_pairs(sn["x"], sn["y"], alive & (sn["energy"] > 0.0), P["W"], P["H"], P["reach2"])
            ha, hv, himp = rp["hit_att"], rp["hit_vic"], rp["hit_imp"]
            arm = classify(near, owner, ha, hv)
            sp = ~np.asarray(himp, dtype=bool)
            L_t.extend([t] * int(sp.sum())), L_a.extend(ids[ha[sp]].tolist()), L_b.extend(ids[hv[sp]].tolist()), L_arm.extend(arm[sp].tolist())
            if back is None:
                back = ReturnTracker(P["W"], P["H"], reach)
            back.update(t, ids[ai], sn["x"][ai], sn["y"][ai], bxs, bys)
            ev = np.flatnonzero(sp & (arm == NON_AO))
            if len(ev) and nm is not None:
                a_idx, nb, d2 = nm
                row = np.full(len(alive), -1, dtype=np.int64)
                row[a_idx] = np.arange(len(a_idx))
                hit_now = np.zeros(len(alive), dtype=bool)
                hit_now[np.asarray(hv, dtype=np.int64)] = True
                for e in ev.tolist():
                    A, B = int(ha[e]), int(hv[e])
                    bid, aid = int(ids[B]), int(ids[A])
                    fresh = t - last_ao.get(bid, -10 ** 9) > BACK_GAP
                    last_ao[bid] = t
                    if not fresh:
                        back_skip += 1
                        continue
                    q = pick_bush(nb[row[B]], d2[row[B]], (ot_pre == aid) | (ot_post == aid))
                    if q < 0:
                        continue
                    c = a_idx[nb[:, q] & ~owner[a_idx] & ~hit_now[a_idx] & (awake[a_idx] == awake[B])]
                    c = [int(ids[z]) for z in c.tolist() if t - last_ao.get(int(ids[z]), -10 ** 9) > BACK_GAP]
                    back.add_event(t, bid, bxs[q], bys[q], c)
            if len(i):
                att = np.unique(np.concatenate([i[awake[i]], j[awake[j]]]))
                tgt = np.full(len(alive), -1, dtype=np.int64)
                if len(att):
                    tgt[att] = cw.touch_target(sn["x"], sn["y"], sn["energy"], alive, att, P["W"], P["H"], P["reach2"])
                li, lj = awake[i], awake[j]
                ti, tj = li & (tgt[i] == j), lj & (tgt[j] == i)
                ci, cj = ti & (sn["act"][i] > 0.0), tj & (sn["act"][j] > 0.0)
                targs = (ids[i], ids[j], li, lj, ti, tj, ci, cj)
            else:
                targs = (e0, e0, eb, eb, eb, eb, eb, eb)
            fe = sn.get("fear")
            for name, ok in (("own", arm == OWN), ("non", (arm == NON_AO) | (arm == NON_AN))):
                trs[name].update(t, ids[ai], awake[ai], ids[vi], ids[vj], vd, *targs, ids[ha], ids[hv], himp, fear=None if fe is None else fe[ai], ev_ok=ok)
    finally:
        st.attack = orig
    t_last = int(world.step_no) - 1
    arm_all = np.asarray(L_arm, dtype=np.int64)
    res = {"steps": steps, "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)) if pops else 0.0,
           "params": {"window": int(window), "max_ctrl": int(max_ctrl), "clean_gap": trs["own"].clean_gap, "vision_range": vr, "bush_reach": reach,
                      "boot": int(boot), "bush_single": bool(getattr(cfg, "bush_single", False))},
           "replay": {"steps": seen, "bad_steps": bad},
           "hits": {"sp": int(len(arm_all)), "own": int((arm_all == OWN).sum()), "non_ao": int((arm_all == NON_AO).sum()),
                    "non_an": int((arm_all == NON_AN).sum()), "elsewhere": int((arm_all == ELSE).sum())},
           "owner_share_of_near": owner_rows / near_rows if near_rows else None}
    res["window_read"] = {}
    for name, tr in trs.items():
        tr.finish()
        res["window_read"][name] = tr.result(boot, seed)
    res["short"] = hitlog_stats(L_t, L_a, L_b, L_arm, t0, t_last)
    res["back"] = {**back.result(t_last), "skipped_same_bout": int(back_skip), "gap": BACK_GAP} if back is not None else None
    res["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    res["caveats"] = _caveats(res)
    return res


def _caveats(res):
    pm = res["params"]
    return [
        f"침은 stealwatch의 공격 단계 다시 셈이 낸 것이고 엔진 상태와 스텝마다 대조했다: 어긋난 스텝 {res['replay']['bad_steps']}/{res['replay']['steps']} (0이어야 한다).",
        f"주인 = 맞은 쪽이 덤불 곁({pm['bush_reach']})에 있고 그 덤불의 f_otag가 그 스텝 앞이나 뒤에 그 개체의 id. 맞은 그 스텝에 막 주인이 된 개체도 주인으로 센다.",
        "own 팔의 A는 그 침으로 덤불을 차지하는 일이 많다(맞아서 바뀐 자리는 거의 친 개체가 잇는다). 그래서 'A가 그 뒤에 더 맞는다'는 벌이 아니라 "
        "'새 주인이라 도전받는다'일 수 있다 — 침 기록의 non_ao(친 쪽이 이미 주인) 줄과 같이 읽는다. 누가 왜 쳤는지는 이 도구로 안 가른다.",
        f"창 읽기의 구경꾼은 '시야 반지름({pm['vision_range']}) 안'일 뿐이다(시야각 · 가림 · 주목 여부는 모른다). 깨끗한 사건 간격({pm['clean_gap']})은 팔마다 따로 센다 — "
        "같은 (C, A) 짝이 두 팔에 겹쳐 들 수 있다. 그 밖의 한계는 witnesswatch의 주의와 같다(A는 싸움 한가운데라 D와 처지가 다르다 등).",
        "침 기록 읽기는 침마다 사건으로 센다 — 연달아 치는 침이 여러 사건으로 겹쳐 든다(두 팔에 같이 걸리는 버릇이다). 구경꾼 조건이 없어 A를 친 제3자가 그 침을 봤는지는 모른다.",
        "되돌아옴(㉰)의 바탕 D는 무작위 대조가 아니다: 주인이 고른 B는 주인에게 더 가깝거나 덤불에 더 붙어 있던 개체일 수 있다. 덤불 자리는 사건 스텝의 자리로 잡는다(덤불이 사라져도 그 자리로 센다). "
        "창 끝까지 산 줄만 세므로 맞고 죽은 개체는 빠진다(죽음 몫을 같이 적는다).",
        "팔은 무작위로 나눈 것이 아니다: 주인을 치는 개체 · 그 자리 · 붐빔이 본디 다를 수 있다. 앞 창 대비(뒤 ÷ 앞)와 대조 D로 일부만 걸러진다."]


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "  -  " if v is None else f"{v:.{d}f}"


def _div(a, b):
    return None if (a is None or b is None or not b) else a / b


def table(res) -> str:
    L = []
    pm, h = res["params"], res["hits"]
    L.append(f"스텝 {res['steps']} (끝 {res['end_step']}) · 평균 개체 {res['pop_mean']:.0f} · 창 W {pm['window']} · 덤불 곁 {pm['bush_reach']} · 시야 반지름 {pm['vision_range']}"
             f" · bush_single {int(pm['bush_single'])} · 최대 메모리 {res['peak_rss_mb']:.0f}MB")
    L.append(f"[검증] 어긋난 스텝 {res['replay']['bad_steps']}/{res['replay']['steps']} · 자발 침 {h['sp']} = 맞은 쪽이 주인 {h['own']} · 곁의 비주인 {h['non_ao'] + h['non_an']}"
             f" (친 쪽이 주인 {h['non_ao']} · 아님 {h['non_an']}) · 덤불 밖 {h['elsewhere']} · 덤불 곁 개체 가운데 주인 몫 {_f(res['owner_share_of_near'])}")
    L.append(f"\n[㉮ 창 읽기 — 구경꾼 C가 친 쪽 A를 대한 값, 창 {pm['window']}]  앞 → 뒤 (분자/분모) · 뒤÷앞 · 대조 D 뒤÷앞 · 이중 비 A÷D [5~95%]")
    dbl = {}
    for name in ("own", "non"):
        r = res["window_read"][name]
        cn = r["counts"]
        L.append(f"  {name} ({ARM_TEXT[name]}): 사건 {cn['events_eval']} · (C, A) 짝 {cn['pairs_A']} · 구경꾼 {r['witness_units']} · 건너뜀 구경꾼 없음 {cn['skip_no_witness']}"
                 f" · 깨끗하지 않음 {cn['skip_clean']} · 대조 없음 {cn['skip_no_ctrl']} · 창 모자람 {cn['skip_front'] + cn['skip_back']}")
        if "metrics" not in r:
            L.append("    (센 사건이 없다)")
            continue
        for key in ("hit", "cmd", "touch", "fear"):
            m = r["metrics"][key]
            A, D = m["A"], m["D"]
            ci = m.get("double_ci")
            L.append(f"    {m['label']:26s} A 앞 {A['pre_num']:8.1f}/{A['pre_den']:9.1f} = {_f(A['pre_rate'], 4)} → 뒤 {A['post_num']:8.1f}/{A['post_den']:9.1f} = {_f(A['post_rate'], 4)}"
                     f" · 뒤÷앞 {_f(A['post_over_pre'])} · D {_f(D['post_over_pre'])} · 이중 비 {_f(m['double'])}" + (f" [{ci[0]:.2f} ~ {ci[1]:.2f}]" if ci else ""))
            dbl.setdefault(key, {})[name] = (m["double"], A["post_over_pre"])
    L.append("  팔 견줌 own ÷ non: " + " · ".join(
        f"{key} 이중 비 {_f(_div(v.get('own', (None,))[0], v.get('non', (None,))[0]), 2)} (A 뒤÷앞끼리 {_f(_div(v.get('own', (None, None))[1], v.get('non', (None, None))[1]), 2)})"
        for key, v in dbl.items()))
    L.append("\n[㉯ 침 기록 읽기 — 짧은 창]  되침 = B가 A를 친 사건의 몫(뒤 / 앞) · 제3자 침 = A · B 아닌 개체가 A를 친 횟수(사건당 뒤 / 앞 · 뒤÷앞)")
    for name in ("own", "non", "non_ao", "non_an"):
        g = res["short"][name]
        ret = " · ".join(f"되침 {k}스텝 {_f(v['post_frac'])} / {_f(v['pre_frac'])} (n {v['n']})" for k, v in g["ret"].items())
        thr = " · ".join(f"제3자 {k}스텝 {_f(v['post_per_event'])} / {_f(v['pre_per_event'])} = {_f(v['post_over_pre'], 2)} ({v['post']} / {v['pre']}건)" for k, v in g["third"].items())
        L.append(f"  {name:6s} {ARM_TEXT[name]:14s} 사건 {g['events']:5d} · {ret}")
        L.append(f"  {'':21s} {thr}")
    o, n = res["short"]["own"]["third"], res["short"]["non"]["third"]
    L.append("  팔 견줌 own ÷ non (제3자 침 뒤÷앞): " + " · ".join(f"{k}스텝 {_f(_div(o[k]['post_over_pre'], n[k]['post_over_pre']), 2)}" for k in o))
    bk = res.get("back")
    if bk:
        L.append(f"\n[㉰ 되돌아옴 — 주인에게 맞은 비주인 B가 그 덤불 곁({pm['bush_reach']})에 다시 있는가]  사건 {bk['events']} (같은 판이라 뺀 침 {bk['skipped_same_bout']} · 간격 {bk['gap']})"
                 " · 바탕 D = 같은 스텝 같은 덤불 곁의 안 맞은 비주인 · 창 끝까지 산 줄만")
        for name, g in bk["bins"].items():
            B, D = g["B"], g["D"]
            L.append(f"  뒤 {name:8s}스텝  B 돌아옴 {B['back']:4d}/{B['alive_end']:4d} = {_f(B['back_frac'])} · 머문 스텝 몫 {_f(B['stay_frac'])} · 죽음 {_f(B['died_frac'])}"
                     f"  |  D {D['back']:5d}/{D['alive_end']:5d} = {_f(D['back_frac'])} · 머문 몫 {_f(D['stay_frac'])} · 죽음 {_f(D['died_frac'])}"
                     f"  |  B÷D 돌아옴 {_f(g['B_over_D'], 2)} · 머문 몫 {_f(g['stay_B_over_D'], 2)}")
            if B.get("other_frac") is not None:
                L.append(f"  {'':17s}다른 덤불 곁에 든 몫  B {B['other']:4d}/{B['alive_end']:4d} = {_f(B['other_frac'])} (머문 몫 {_f(B['other_stay_frac'])})"
                         f"  |  D {D['other']:5d}/{D['alive_end']:5d} = {_f(D['other_frac'])} (머문 몫 {_f(D['other_stay_frac'])})  |  B÷D {_f(g['other_B_over_D'], 2)}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=5000)
    ap.add_argument("--window", type=int, default=200)
    ap.add_argument("--max-ctrl", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--clean-gap", type=int, default=None, help="깨끗한 사건 간격(기본 2 × window)")
    ap.add_argument("--boot", type=int, default=200)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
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
    res = watch(world, a.steps, a.window, a.max_ctrl, a.seed, clean_gap=a.clean_gap, boot=a.boot)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 (체크포인트 열기 제외) · 스텝당 {res['seconds'] / max(res['steps'], 1):.3f}초")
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
