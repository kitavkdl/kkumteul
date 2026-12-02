"""말 부위(brain2_lang)에서 들은 낱말 뒤 듣는 쪽 행동이 바뀌는가 — 낱말마다 듣는 쪽이 말한 쪽에게 다가가나 · 치나 · 먹나 · 되받아 말하나를 읽는 도구.

체크포인트를 열어 N스텝 더 돌리며 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(누가 쳤나 hitby_*가 안 적히는 세계면 계수기 norm_measure만 켠다).
듣기 커널(_hear_par)을 감싸 "누가 누구에게서 무슨 낱말을 들었나"를 스텝마다 그대로 받아 적는다(엔진의 듣기와 같은 값 — 다시 계산하지 않는다).
떠올림을 끈 대조 판(lang_hear_tie=0)에도 똑같이 돌려 견준다 — 낱말의 효과는 켬 판 − 대조 판의 차로 읽는다.

    python scripts/hearwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 3000] [--code <코드 사본 폴더>] [--set 이름=값 ...] [--out 결과.json]
                                [--third] [--intent]

읽는 것(들음 한 번 = 듣는 개체 L이 스텝 t에 말한 개체 S의 낱말 w를 들음)
  ① 거리: L–S 거리의 바뀜(t+5 · t+20 − 들을 때) · 다가간 몫(줄어든 몫). 둘 다 살아 있을 때만.
  ② 치기: L이 S를 (t, t+20]에 친 몫 · S가 L을 친 몫. "그 전 20스텝에 L이 S를 쳤다"(S가 맞은 쪽 — 맞은 쪽이 한 말)로 가른 줄도.
  ③ 먹기: L이 (t, t+5]에 먹은 몫.
  ④ 되받음: L이 다음 스텝에 낸 낱말(같은 낱말 되풀이 몫 · 위 셋).

덧붙은 읽기 둘(켰을 때만 — 옛 출력 · 동작은 그대로. 결과는 json의 새 키 third · intent):
  ⑤ --third(3인칭 lang_third를 겨눔): S가 낱말을 낸 스텝에 S의 시야 안 가장 가까운 남 X — 엔진의 듣기(hear_pass)가 그 스텝에 쓴 시야 칸
     (몸의 see_slot · see_c — 3인칭 커널 _third_par이 받는 바로 그 배열)에서 _third_par과 같은 규칙(가까움이 가장 큰 칸 · 같으면 앞 칸)으로 받아 적는다.
     lang_third가 켜진 세계면 _third_par도 감싸 엔진이 적은 3인칭 칸(L2_SEEN · hit 칸 = X의 own_hit)과 고른 X가 맞는지 스텝마다 대조한다(check.bad = 0이어야 한다).
     꺼진 대조 판에서는 "켰다면 X였을 개체"다. 들은 L마다 L–X 거리 바뀜(t+5 · t+20)과 다가간 몫, L이 X를 (t, t+20]에 친 몫 — 낱말별.
     "X가 그 전 20스텝에 남을 쳤다"(xp) · "안 쳤다"(xq)로 가른 줄도. X가 L 자신이거나 X가 없는 들음은 n_x_is_l · n_nox로만 센다.
  ⑥ --intent(앞일 lang_intent를 겨눔): S가 낱말 w(hit · eat · give)를 낸 스텝 t 뒤 (t, t+10]에 S가 실제로 그 행동을 한 몫
     (hit → 쳐서 맞힘(hitby) · 치기 출력 > 0(hit_try) · eat → 먹음(ate) · give → 건넴(주기 출력 > 0이고 주기 단계에서 에너지가 바뀐 개체)),
     같은 판에서 그 스텝 그 낱말을 안 낸 개체-스텝의 바탕 율과 나란히(same0 = 낸 스텝 t 자신에 한 몫). 그리고 낱말별로 들은 L이 S에게서
     멀어진 몫(away5 · away20 — 물러남, hit 줄을 본다). lang_intent가 꺼진 대조 판에도 그대로 돈다.
"""
import argparse
import collections
import json
import sys
import time
from pathlib import Path

import numpy as np

HZ = (5, 20)          # 거리를 보는 지평
HIT_W = 20            # 치기를 보는 창
EAT_W = 5
PRIOR_W = 20          # "그 전에 쳤다"를 보는 창
INT_W = 10            # --intent: 낱말 뒤 제 행동을 보는 창
INT_PAIRS = (("hit", "hit"), ("hit", "hit_try"), ("eat", "eat"), ("give", "give"))     # (낸 낱말, 뒤에 한 행동)


def wdiff(d, size):
    """둥근 세계에서 가장 짧은 차이."""
    return d - size * np.round(d / size)


class Acc:
    """낱말 하나(또는 묶음)의 누계."""

    def __init__(self):
        self.n = 0
        self.dd = {k: [0, 0.0, 0] for k in HZ}      # 센 수 · Δd 합 · 다가간 수
        self.away = {k: 0 for k in HZ}               # 멀어진 수(--intent에서만 내보낸다)
        self.hit_ls = self.hit_sl = self.ate = 0
        self.n_hit = self.n_ate = 0
        self.echo = 0
        self.n_reply = 0
        self.reply = collections.Counter()

    def out(self, words):
        r = {"n": self.n}
        for k in HZ:
            c, s, a = self.dd[k]
            r[f"dd{k}"] = s / c if c else None
            r[f"near{k}"] = a / c if c else None
            r[f"n_dd{k}"] = c
        r["n_hit"] = self.n_hit
        r["hit_ls"] = self.hit_ls / self.n_hit if self.n_hit else None
        r["hit_sl"] = self.hit_sl / self.n_hit if self.n_hit else None
        r["ate5"] = self.ate / self.n_ate if self.n_ate else None
        r["reply_frac"] = self.n_reply / self.n if self.n else None
        r["echo"] = self.echo / self.n_reply if self.n_reply else None
        r["reply_top"] = [(words[w], c / self.n_reply) for w, c in self.reply.most_common(3)] if self.n_reply else []
        return r


class Acc3:
    """--third: 낱말 하나(또는 묶음)의 L–X 누계."""

    def __init__(self):
        self.n_all = self.n = self.n_nox = self.n_x_is_l = 0
        self.dd = {k: [0, 0.0, 0] for k in HZ}
        self.n_hit = self.hit_lx = 0

    def out(self):
        r = {"n_all": self.n_all, "n": self.n, "n_nox": self.n_nox, "n_x_is_l": self.n_x_is_l}
        for k in HZ:
            c, s, a = self.dd[k]
            r[f"dd{k}"] = s / c if c else None
            r[f"near{k}"] = a / c if c else None
            r[f"n_dd{k}"] = c
        r["n_hit"] = self.n_hit
        r["hit_lx"] = self.hit_lx / self.n_hit if self.n_hit else None
        return r


def third_best(see_slot, see_c):
    """3인칭 커널 _third_par과 같은 고름: 개체마다 시야 칸 가운데 가까움이 가장 큰 칸(> 0, 같으면 앞 칸)의 개체 칸 번호. 없으면 −1."""
    ss = np.asarray(see_slot)
    c = np.where(ss >= 0, np.asarray(see_c, dtype=np.float64), 0.0)
    if c.shape[1] == 0:
        return np.full(c.shape[0], -1, dtype=np.int64)
    sec = c.argmax(axis=1)
    rows = np.arange(c.shape[0])
    best = ss[rows, sec].astype(np.int64)
    best[c[rows, sec] <= 0.0] = -1
    return best


def _lookup(sid, val, q, miss=-1):
    """정렬된 id 배열 sid에서 q마다 val을 찾는다(없으면 miss). (값, 찾음)을 돌려준다."""
    q = np.asarray(q, dtype=np.int64)
    if len(sid) == 0:
        return np.full(len(q), miss), np.zeros(len(q), dtype=bool)
    j = np.minimum(np.searchsorted(sid, q), len(sid) - 1)
    ok = sid[j] == q
    return np.where(ok, val[j], miss), ok


def watch(world, steps, lg, words, third=False, intent=False):
    cfg = world.cfg
    if not getattr(cfg, "brain2_lang", False):
        raise ValueError("말 부위(brain2_lang)가 꺼진 세계다")
    if cfg.conflict_enabled and not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    W, H = float(cfg.world_w), float(cfg.world_h)
    cap = {}
    orig = lg._hear_par

    def wrap(*a):
        orig(*a)
        ids, said, hf, hd = a[4], a[6], a[-2], a[-1]
        li = np.flatnonzero(hf >= 0)
        cap["L"] = np.array(ids[li], dtype=np.int64)
        cap["S"] = np.array(ids[hf[li]], dtype=np.int64)
        cap["w"] = np.array(said[hf[li]], dtype=np.int64) - 1
        cap["d"] = np.sqrt(np.array(hd[li], dtype=np.float64))

    lg._hear_par = wrap
    # ---- --third: 시야 안 가장 가까운 남 X(엔진의 3인칭과 같은 고름) ----
    third_on = bool(getattr(cfg, "lang_third", False))
    chk = {"n": 0, "bad": 0}
    orig3 = lg._third_par
    if third:
        if getattr(s, "see_slot", None) is None or np.asarray(s.see_slot).ndim != 2 or s.see_slot.shape[1] == 0:
            raise ValueError("몸 시야(see_slot)가 없는 세계다 — 3인칭은 body_sig · body_face 시야를 쓴다")

        def wrap_hear3(*a):
            wrap(*a)
            al, x, y, ids_ = np.asarray(a[0]), a[1], a[2], np.asarray(a[4])
            ia = np.flatnonzero(al)
            best = third_best(s.see_slot, s.see_c)[ia]
            xid = np.full(len(ia), -1, dtype=np.int64)
            okb = best >= 0
            okb[okb] = al[best[okb]]
            xid[okb] = ids_[best[okb]]
            sid = ids_[ia].astype(np.int64)
            o = np.argsort(sid)
            cap["X"] = (sid[o], xid[o])
            cap["pos"] = (sid[o], np.asarray(x, dtype=np.float64)[ia][o], np.asarray(y, dtype=np.float64)[ia][o])

        lg._hear_par = wrap_hear3

        if third_on:
            def wrap3(*a):
                orig3(*a)
                al, see_slot, see_c, b2, kk = np.asarray(a[0]), a[1], a[2], a[3], a[4]
                own_hit = np.asarray(a[8])
                ia = np.flatnonzero(al)
                best = third_best(see_slot, see_c)[ia]
                seen = np.asarray(b2[ia, kk + lg.L2_SEEN]) > 0.0
                chk["n"] += len(ia)
                chk["bad"] += int((seen != (best >= 0)).sum())
                m = best >= 0
                ok = ia[m]
                bb = best[m]
                g = al[bb]
                chk["bad"] += int((np.asarray(b2[ok[g], kk + lg.L2_TH0]) != own_hit[bb[g]]).sum())

            lg._third_par = wrap3
    third_by = {}        # t → (정렬된 S id, X id) — 스텝 t의 듣기 때 고른 X(그 스텝에 S가 낸 말의 3인칭 대상)
    ev3s = {}            # t → (L, X, w, d0x, ok, xprior)
    acc3 = collections.defaultdict(Acc3)
    # ---- --intent: 낱말 뒤 제 행동 ----
    from kkumteul import stages as stg
    from kkumteul.config import ACT_ATTACK, ACT_GIVE
    orig_give = stg.give
    if intent:
        def wrap_give(*a):
            e0 = s.energy.copy()
            orig_give(*a)
            if s.act.shape[1] > ACT_GIVE:
                g = s.alive & (s.act[:, ACT_GIVE] > 0.0) & (s.energy != e0)
                cap["gave"] = set(np.asarray(s.ids)[g].tolist())

        stg.give = wrap_give
    acts = {}            # t → {행동: id 집합}
    alive_ids = {}       # t → 산 개체 id
    int_acc = {pr: [0, 0, 0, 0, 0, 0] for pr in INT_PAIRS}     # 낸 수 · 낸 뒤 함 · 낸 스텝에 함 · 바탕 수 · 바탕 뒤 함 · 바탕 그 스텝 함
    wix = {w: i for i, w in enumerate(words)}
    ks = int(s.b2_l[lg.K_LANG_S])
    has_ate = hasattr(s, "ate")
    hits = {}            # t → {(때린 id,맞은 id)}
    ate = {}             # t → {먹은 id}
    said_by = {}         # t → {id: 낱말}
    events = {}          # t → (L, S, w, d0, prior)
    acc = collections.defaultdict(Acc)
    pops = []
    t0 = int(world.step_no)
    try:
        for _ in range(int(steps)):
            tb = int(world.step_no)
            cap.clear()
            world.step()
            t = tb
            a = s.alive
            ids = np.asarray(s.ids)
            pops.append(int(a.sum()))
            m = a & (s.hitby_t >= tb) & (s.hitby_own == ids)
            hits[t] = set(zip(s.hitby_id[m].tolist(), ids[m].tolist()))
            if has_ate:
                ate[t] = set(ids[a & (np.asarray(s.ate) > 0)].tolist())
            sw = np.asarray(s.b2[:, ks + lg.LS_SAID])
            sm = a & (sw > 0)
            said_by[t] = dict(zip(ids[sm].tolist(), (sw[sm].astype(np.int64) - 1).tolist()))
            # 들음(이 스텝의 듣기 — 지난 스텝에 낸 말)
            if "L" in cap and len(cap["L"]):
                L, S = cap["L"], cap["S"]
                prior = np.array([any((l, s_) in hits.get(u, ()) for u in range(t - PRIOR_W, t)) for l, s_ in zip(L.tolist(), S.tolist())], dtype=bool)
                events[t] = (L, S, cap["w"], cap["d"], prior)
                if third:
                    pv = third_by.get(t - 1)        # S가 말한 스텝(t − 1)의 듣기 때 고른 X
                    X = _lookup(pv[0], pv[1], S)[0].astype(np.int64) if pv is not None else np.full(len(S), -1, dtype=np.int64)
                    psid, px, py = cap["pos"]
                    lx_, okl = _lookup(psid, px, L, 0.0)
                    ly_ = _lookup(psid, py, L, 0.0)[0]
                    xx_, okx = _lookup(psid, px, X, 0.0)
                    xy_ = _lookup(psid, py, X, 0.0)[0]
                    d0x = np.hypot(wdiff(lx_ - xx_, W), wdiff(ly_ - xy_, H))
                    ok3 = (X >= 0) & (X != L) & okl & okx
                    hitters = [set(h for h, _ in hits.get(u, ())) for u in range(t - PRIOR_W, t)]
                    xprior = np.array([any(x in hs for hs in hitters) for x in X.tolist()], dtype=bool)
                    ev3s[t] = (L, X, cap["w"], d0x, ok3, xprior)
                    for l, x, wi, ok_, xp in zip(L.tolist(), X.tolist(), cap["w"].tolist(), ok3.tolist(), xprior.tolist()):
                        for key in (wi, -1, ("xp" if xp else "xq", wi), ("xp" if xp else "xq", -1)):
                            A3 = acc3[key]
                            A3.n_all += 1
                            if x < 0:
                                A3.n_nox += 1
                            elif x == l:
                                A3.n_x_is_l += 1
                            else:
                                A3.n += ok_
            if third and "X" in cap:
                third_by[t] = cap["X"]
            if intent:
                aw = a & (np.asarray(s.asleep) <= 0.0)
                acts[t] = {"hit": set(h for h, _ in hits[t]),
                           "hit_try": set(ids[aw & (np.asarray(s.act[:, ACT_ATTACK]) > 0.0)].tolist()) if s.act.shape[1] > ACT_ATTACK else set(),
                           "eat": ate.get(t, set()),
                           "give": cap.get("gave", set())}
                alive_ids[t] = ids[a].astype(np.int64)
                t0_ = t - INT_W
                if t0_ in alive_ids and t0_ in acts:
                    ids0 = alive_ids[t0_]
                    sb0 = said_by.get(t0_, {})
                    sw0 = np.array([sb0.get(i, -1) for i in ids0.tolist()], dtype=np.int64)
                    for word, act_name in INT_PAIRS:
                        if act_name == "eat" and not has_ate:
                            continue
                        un = set()
                        for u in range(t0_ + 1, t + 1):
                            un |= acts.get(u, {}).get(act_name, set())
                        did = np.isin(ids0, np.fromiter(un, dtype=np.int64, count=len(un)))
                        sm = acts[t0_][act_name]
                        same = np.isin(ids0, np.fromiter(sm, dtype=np.int64, count=len(sm)))
                        spk = sw0 == wix[word]
                        c = int_acc[(word, act_name)]
                        c[0] += int(spk.sum()); c[1] += int(did[spk].sum()); c[2] += int(same[spk].sum())
                        c[3] += int((~spk).sum()); c[4] += int(did[~spk].sum()); c[5] += int(same[~spk].sum())
            # 지평에 닿은 들음 읽기
            order = np.argsort(ids[a])
            sid = ids[a][order]
            sx, sy = np.asarray(s.x)[a][order], np.asarray(s.y)[a][order]

            def pos(q):
                j = np.searchsorted(sid, q)
                j = np.minimum(j, len(sid) - 1)
                ok = sid[j] == q
                return ok, sx[j], sy[j]

            for k in HZ:
                ev = events.get(t - k)
                if ev is None:
                    continue
                L, S, w, d0, prior = ev
                okl, lx, ly = pos(L)
                oks, qx, qy = pos(S)
                ok = okl & oks
                d1 = np.hypot(wdiff(lx - qx, W), wdiff(ly - qy, H))
                dd = d1 - d0
                for i in np.flatnonzero(ok):
                    for key in (int(w[i]), -1):
                        c = acc[key].dd[k]
                        c[0] += 1; c[1] += dd[i]; c[2] += dd[i] < 0
                        acc[key].away[k] += dd[i] > 0
                ev3 = ev3s.get(t - k)
                if ev3 is not None:
                    L3, X3, w3, d0x, ok3, xp3 = ev3
                    okl, lx, ly = pos(L3)
                    okx, qx, qy = pos(X3)
                    ok = ok3 & okl & okx
                    dd = np.hypot(wdiff(lx - qx, W), wdiff(ly - qy, H)) - d0x
                    for i in np.flatnonzero(ok):
                        tag = "xp" if xp3[i] else "xq"
                        for key in (int(w3[i]), -1, (tag, int(w3[i])), (tag, -1)):
                            c = acc3[key].dd[k]
                            c[0] += 1; c[1] += dd[i]; c[2] += dd[i] < 0
            # 되받음(한 스텝 뒤)
            ev = events.get(t - 1)
            if ev is not None:
                L, S, w, d0, prior = ev
                sb = said_by[t]
                for l, wi in zip(L.tolist(), w.tolist()):
                    for key in (wi, -1):
                        A = acc[key]
                        A.n += 1
                        r = sb.get(l)
                        if r is not None:
                            A.n_reply += 1; A.reply[r] += 1; A.echo += r == wi
            ev = events.get(t - EAT_W)
            if ev is not None and has_ate:
                L, S, w, d0, prior = ev
                for l, wi in zip(L.tolist(), w.tolist()):
                    e = any(l in ate.get(u, ()) for u in range(t - EAT_W + 1, t + 1))
                    for key in (wi, -1):
                        acc[key].n_ate += 1; acc[key].ate += e
            ev = events.get(t - HIT_W)
            if ev is not None:
                L, S, w, d0, prior = ev
                rng_u = range(t - HIT_W + 1, t + 1)
                for l, s_, wi, pr in zip(L.tolist(), S.tolist(), w.tolist(), prior.tolist()):
                    hls = any((l, s_) in hits.get(u, ()) for u in rng_u)
                    hsl = any((s_, l) in hits.get(u, ()) for u in rng_u)
                    keys = (wi, -1, ("pr", wi), ("pr", -1)) if pr else (wi, -1)
                    for key in keys:
                        A = acc[key]
                        A.n_hit += 1; A.hit_ls += hls; A.hit_sl += hsl
            ev3 = ev3s.get(t - HIT_W)
            if ev3 is not None:
                L3, X3, w3, d0x, ok3, xp3 = ev3
                rng_u = range(t - HIT_W + 1, t + 1)
                for l, x, wi, ok_, xp in zip(L3.tolist(), X3.tolist(), w3.tolist(), ok3.tolist(), xp3.tolist()):
                    if not ok_:
                        continue
                    hlx = any((l, x) in hits.get(u, ()) for u in rng_u)
                    tag = "xp" if xp else "xq"
                    for key in (wi, -1, (tag, wi), (tag, -1)):
                        A3 = acc3[key]
                        A3.n_hit += 1; A3.hit_lx += hlx
            # 지난 기록 버리기
            for dct in (hits, ate, said_by, events, third_by, ev3s, acts, alive_ids):
                for u in [u for u in dct if u < t - 2 * HIT_W - PRIOR_W]:
                    del dct[u]
    finally:
        lg._hear_par = orig
        lg._third_par = orig3
        stg.give = orig_give
    names = list(words) + ["(전부)"]

    def nm(key):
        if isinstance(key, tuple):
            return "맞은쪽:" + nm(key[1])
        return names[key] if key >= 0 else "(전부)"

    res = {"steps": int(steps), "t0": t0, "pop_mean": float(np.mean(pops)), "has_ate": has_ate,
           "words": {nm(k): v.out(words) for k, v in acc.items()}}
    if third:
        def nm3(key):
            if isinstance(key, tuple):
                return ("X친적있음:" if key[0] == "xp" else "X친적없음:") + nm3(key[1])
            return names[key] if key >= 0 else "(전부)"

        res["third"] = {"lang_third": third_on, "check": dict(chk) if third_on else None,
                        "words": {nm3(k): v.out() for k, v in acc3.items()}}
    if intent:
        out_i = {}
        for (word, act_name), c in int_acc.items():
            if act_name == "eat" and not has_ate:
                continue
            out_i[f"{word}->{act_name}"] = {
                "n_said": c[0], "did_said": c[1] / c[0] if c[0] else None, "same0_said": c[2] / c[0] if c[0] else None,
                "n_base": c[3], "did_base": c[4] / c[3] if c[3] else None, "same0_base": c[5] / c[3] if c[3] else None,
                "ratio": (c[1] / c[0]) / (c[4] / c[3]) if c[0] and c[3] and c[4] else None}
        away = {}
        for k_, v in acc.items():
            if isinstance(k_, tuple):
                continue
            r = {"n": v.dd[HZ[0]][0]}
            for k in HZ:
                r[f"away{k}"] = v.away[k] / v.dd[k][0] if v.dd[k][0] else None
                r[f"n_dd{k}"] = v.dd[k][0]
            away[nm(k_)] = r
        res["intent"] = {"lang_intent": bool(getattr(cfg, "lang_intent", False)), "window": INT_W,
                         "give_stage": bool(cfg.social_enabled), "acts": out_i, "away": away}
    return res


def _f(v, d=3):
    return "-" if v is None else f"{v:.{d}f}"


def table(res) -> str:
    out = [f"스텝 {res['steps']} · 평균 머릿수 {res['pop_mean']:.0f}",
           "낱말        들음(맞은쪽 줄은 침 창 수)",
           "낱말        들음   Δd5    Δd20   다가감20  L→S침20  S→L침20  먹음5   되받음  같은말  되받은 위 셋"]
    rows = sorted(res["words"].items(), key=lambda kv: -kv[1]["n"])
    for name, r in rows:
        if r["n"] < 30 and not name.startswith("맞은쪽"):
            continue
        n_show = r["n"] if r["n"] else r["n_hit"]
        out.append(f"{name:<10} {n_show:6d} {_f(r['dd5'], 2):>6} {_f(r['dd20'], 2):>6} {_f(r['near20']):>8} {_f(r['hit_ls'], 4):>8} {_f(r['hit_sl'], 4):>8} "
                   f"{_f(r['ate5']):>6} {_f(r['reply_frac']):>7} {_f(r['echo']):>6}  " + " ".join(f"{w} {c:.2f}" for w, c in r["reply_top"]))
    return "\n".join(out)


def table_third(r3) -> str:
    out = [f"--third: 3인칭 대상 X(lang_third={'켬' if r3['lang_third'] else '끔 — 켰다면 X였을 개체'})"
           + (f" · 엔진 대조 어긋남 {r3['check']['bad']} / {r3['check']['n']}" if r3["check"] else ""),
           "낱말                 들음   X있음  X=L   X없음  ΔdX5   ΔdX20  다가감20  L→X침20"]
    rows = sorted(r3["words"].items(), key=lambda kv: (kv[0].startswith("X친"), -kv[1]["n_all"]))
    for name, r in rows:
        if r["n_all"] < 30 and not name.endswith("hit") and not name.endswith("(전부)"):
            continue
        out.append(f"{name:<18} {r['n_all']:6d} {r['n']:6d} {r['n_x_is_l']:5d} {r['n_nox']:5d} {_f(r['dd5'], 2):>6} {_f(r['dd20'], 2):>6} "
                   f"{_f(r['near20']):>8} {_f(r['hit_lx'], 4):>8}")
    return "\n".join(out)


def table_intent(ri) -> str:
    out = [f"--intent: 낱말 뒤 (t, t+{ri['window']}]에 제가 한 몫(lang_intent={'켬' if ri['lang_intent'] else '끔'})",
           "낱말->행동      낸 수   낸 뒤   바탕    비     낸 스텝  바탕 스텝"]
    for name, r in ri["acts"].items():
        out.append(f"{name:<14} {r['n_said']:6d} {_f(r['did_said'], 4):>7} {_f(r['did_base'], 4):>7} {_f(r['ratio'], 2):>5} "
                   f"{_f(r['same0_said'], 4):>8} {_f(r['same0_base'], 4):>8}")
    out.append("들은 L이 S에게서 멀어진 몫(물러남)")
    out.append("낱말        들음   멀어짐5  멀어짐20")
    for name, r in sorted(ri["away"].items(), key=lambda kv: -kv[1]["n"]):
        if r["n"] < 30 and name not in ("hit", "(전부)"):
            continue
        out.append(f"{name:<10} {r['n']:6d} {_f(r['away5']):>8} {_f(r['away20']):>8}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--out", default=None)
    ap.add_argument("--third", action="store_true", help="3인칭 대상 X(시야 안 가장 가까운 남)에 대한 L의 거리 · 치기")
    ap.add_argument("--intent", action="store_true", help="낱말(hit · eat · give) 뒤 말한 개체 자신의 행동 · hit 뒤 물러남")
    a = ap.parse_args(argv)
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import brain2_lang as lg
    from kkumteul import checkpoint as ckpt
    from kkumteul.lexicon import WORDS
    p = Path(a.path)
    if p.is_dir():
        p = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)[-1][1]
    world, meta = ckpt.load(p)
    if a.set:
        world.set_config(world.cfg.with_overrides(list(a.set)))
    t_start = time.time()
    res = watch(world, a.steps, lg, WORDS, third=a.third, intent=a.intent)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    if "third" in res:
        print("\n" + table_third(res["third"]))
    if "intent" in res:
        print("\n" + table_intent(res["intent"]))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 · 스텝당 {res['seconds'] / max(res['steps'], 1):.3f}초")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(f"저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
