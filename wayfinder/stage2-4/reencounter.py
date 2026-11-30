"""재회와 낯섦의 셈(재는 도구 — 엔진을 안 고친다): 같은 상대를 다시 만나는가 · 가장 가까운 이웃이 처음 본 얼굴인가 ·
해를 준 상대를 다시 만나는가. 기준은 develop 기록 "P41 붙박이 이웃 · P44 낯섦 감각 — 0단계" 절(돌리기 전에 적음).

    PYTHONPATH=. python wayfinder/stage2-4/reencounter.py <체크포인트.npz> --json <파일>

체크포인트를 **저장된 설정 · 씨앗 그대로** 읽어 이어 돌린다(세계에 아무것도 안 쓴다 — 시험이 상태 해시로 지킨다).
예열(기본 = 최대 수명 한 번) 뒤 seg 스텝짜리 토막 segs개를 every 스텝마다 본다.

낱말
    곁           산 두 개체의 감긴 거리 ≤ near(16 — 서로 보이는 거리). 자는 개체도 센다.
    만남         한 짝이 곁이 되는 일. 앞선 gap(100)스텝 안에 곁이었던 짝이 다시 곁이 되면 같은 만남의 이어짐.
    재회         전에 곁이었던 적이 있는 짝의 만남. 첫 만남 = 그 밖.
    ρ            재회 수 ÷ 만남 수(토막 안).
    u            곁에 누가 있는 깬 개체의 가장 가까운 이웃 가운데, 그 짝이 처음 곁이 된 지 novel(100)스텝이 안 된 몫.
    w(Δ)         곁이던 짝이 Δ스텝 뒤(둘 다 살아 있을 때)에도 곁인 몫.   c = 무작위 산 짝이 곁인 몫.
    κ            산 짝 가운데 전에 곁이었던 적 있는 짝의 몫(아는 얼굴의 몫).
    해           공격이 맞은 일(가해 → 피해). 엔진은 누가 누구를 쳤는지 안 남겨서 스텝마다 되짚는다(find_hits).
    w_act(Δ)     해가 있었던 짝(스냅숏 사이에 한 번이라도)이 Δ스텝 뒤 둘 다 살아 있을 때 곁인 몫. ρ_act = w_act(1,000).
    w_touch(Δ)   같은 스냅숏에 닿아 있었으나(거리 < touch) 해가 없었던 짝의 같은 몫(대조).
    일화         i가 j를 처음 친 때부터 episode(1,000)스텝. 그 안에 gap 넘게 지나 i가 j를 다시 친 몫 · j가 i를 친 몫.
    내력 모름    도구가 시작할 때 둘 다 살아 있던 짝(처음 곁이 된 때를 모른다) — 만남 · 낯섦 셈에서 뺀다.

한계: 재회 · 낯섦은 자리의 셈이지 그들이 서로를 알아본다는 뜻이 아니다 · 토막은 한 실행의 이어진 창 · 문턱은 손으로 정함 ·
되짚기는 스텝 끝 자리로 한다(도구 확인 hit_match가 그 크기).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kin_near as kn  # noqa: E402
import phase_sync as ps  # noqa: E402

NEAR, GAP, NOVEL, EPISODE, BLOCK = 16.0, 100, 100, 1000, 500
DELTAS = (10, 100, 300, 1000)
RHO_HI, RHO_LO = 0.5, 0.1          # P41 문턱(임시 결정 — develop 기록)
W_OVER_C = 5.0                     # "이미 붙박이"의 덧 조건: w(1,000) ÷ c
U_LO, U_HI = 0.2, 0.8              # P44 문턱
KIN_OVERLAP = 0.5                  # 낯익은 이웃의 친척 몫 − 낯선 이웃의 친척 몫
HIT_MATCH = (0.95, 1.05)           # 되짚은 맞힘 ÷ 엔진 계수기
KIN_G = 2                          # 친척 = 2대 이하
AGE_BINS = ("lt100", "100to1000", "gt1000")


# ---------------------------------------------------------------- 짝
def pair_key(a, b) -> np.ndarray:
    """번호 둘 → 차례 없는 짝 열쇠(작은 번호가 위 32비트)."""
    a, b = np.asarray(a, dtype=np.int64), np.asarray(b, dtype=np.int64)
    if len(a) and (max(int(a.max()), int(b.max())) >= 2 ** 31 or min(int(a.min()), int(b.min())) < 0):
        raise ValueError("개체 번호가 0 ~ 2^31 밖이다")
    return (np.minimum(a, b) << 32) | np.maximum(a, b)


def key_ids(k) -> tuple[np.ndarray, np.ndarray]:
    k = np.asarray(k, dtype=np.int64)
    return k >> 32, k & 0xFFFFFFFF


def near_pairs(x, y, w: float, h: float, r: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """자리 → (i, j, 거리) — i < j이고 감긴 거리 ≤ r인 짝."""
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    if len(x) < 2:
        e = np.empty(0, np.int64)
        return e, e, np.empty(0)
    dx = np.abs(x[:, None] - x[None, :])
    dy = np.abs(y[:, None] - y[None, :])
    np.minimum(dx, w - dx, out=dx)
    np.minimum(dy, h - dy, out=dy)
    d2 = dx * dx + dy * dy
    i, j = np.nonzero(d2 <= r * r)
    m = i < j
    i, j = i[m], j[m]
    return i, j, np.sqrt(d2[i, j])


def related(ca: np.ndarray, cb: np.ndarray, g: int = KIN_G) -> np.ndarray:
    """줄 (n, L) 둘 → 줄마다 "g대 이하에서 조상을 나눠 가졌는가". 모르는 칸(−1)끼리는 안 맞는다."""
    if len(ca) == 0:
        return np.zeros(0, bool)
    L = ca.shape[1]
    lev = np.maximum.outer(np.arange(L), np.arange(L))
    eq = (ca[:, :, None] == cb[:, None, :]) & (ca[:, :, None] >= 0)
    return np.where(eq, lev[None], L + 1).min(axis=(1, 2)) <= g


# ---------------------------------------------------------------- 해 짝 되짚기
def find_hits(ids, x, y, touch, atk_on, w: float, h: float, reach: float, hit_val: float = 2.0) -> list:
    """스텝 끝의 산 개체들 → [(가해 번호, 피해 번호)]. atk_on = 이 스텝에 공격을 건 개체(출력 > 0 또는 충동).
    가해 후보의 닿는 거리(< reach) 안 가장 가까운 이웃이 맞은 표시(touch == hit_val)를 달고 있으면 그 짝을 해로 센다."""
    ids = np.asarray(ids)
    x, y = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64)
    att = np.flatnonzero(np.asarray(atk_on, bool))
    hit = np.asarray(touch) == hit_val
    if len(att) == 0 or not hit.any():
        return []
    dx = np.abs(x[att, None] - x[None, :])
    dy = np.abs(y[att, None] - y[None, :])
    d2 = np.minimum(dx, w - dx) ** 2 + np.minimum(dy, h - dy) ** 2
    d2[np.arange(len(att)), att] = np.inf
    j = d2.argmin(axis=1)
    ok = (d2[np.arange(len(att)), j] < reach * reach) & hit[j]
    return [(int(ids[a]), int(ids[b])) for a, b in zip(att[ok].tolist(), j[ok].tolist())]


def attack_time_slots(idx0, ids0, alive, ids, deaths, present) -> tuple[np.ndarray, int]:
    """공격 때 있던 개체의 칸. idx0 · ids0 = 스텝 앞에 산 개체의 칸과 번호, alive · ids = 스텝 끝의 배열, deaths = 이 스텝의 죽음 기록.
    → (스텝 앞뒤로 같은 번호가 산 칸 + 이 스텝에 present 원인으로 죽었고 칸이 아직 빈 개체의 칸, 칸이 새 개체에게 넘어가 못 찾은 수).
    이 스텝에 태어난 개체는 스텝 앞에 없었으므로 저절로 빠진다."""
    idx0, ids0 = np.asarray(idx0), np.asarray(ids0)
    same = np.asarray(ids)[idx0] == ids0
    live = np.asarray(alive, bool)[idx0]
    if not len(deaths):
        return idx0[same & live], 0
    was = np.isin(ids0, np.asarray(deaths["id"])[np.isin(np.asarray(deaths["cause"]), present)])
    return idx0[same & (live | was)], int((was & ~same).sum())


# ---------------------------------------------------------------- 셈
def _empty_seg(deltas) -> dict:
    return {"snaps": 0, "pop": 0, "first": 0, "reunion": 0, "unknown_meet": 0,
            "nn_n": 0, "nn_novel": 0, "nn_unknown": 0, "age": {b: 0 for b in AGE_BINS},
            "kin": {"novel": [0, 0], "fam": [0, 0]}, "kin_known": [0, 0],
            "w": {d: [0, 0] for d in deltas}, "w_act": {d: [0, 0] for d in deltas},
            "w_touch": {d: [0, 0] for d in deltas},
            "c": [0, 0], "kappa": [0, 0], "near_pairs": 0,
            "hits": 0, "ep": {"n": 0, "rehit": 0, "retal": 0, "alive": 0, "alive_rehit": 0, "alive_retal": 0},
            "life": {"n": 0, "faces": 0, "refaces": 0}}


class Tracker:
    """스냅숏(산 개체의 번호 · 자리 · 깸)과 해를 받아 토막마다 셈을 낸다. 세계를 모른다(합성 자료로 시험한다)."""

    def __init__(self, w: float, h: float, near: float = NEAR, touch: float = 2.5, gap: int = GAP, novel: int = NOVEL,
                 deltas=DELTAS, episode: int = EPISODE, block: int = BLOCK, kappa_every: int = 100, lineage=None):
        self.w, self.h, self.near, self.touch = float(w), float(h), float(near), float(touch)
        self.gap, self.novel, self.deltas, self.episode, self.block = int(gap), int(novel), tuple(deltas), int(episode), int(block)
        self.kappa_every = int(kappa_every)
        self.lin = lineage
        self.pairs: dict[int, list] = {}          # 짝 열쇠 → [처음 곁이 된 스텝, 마지막 곁 스텝, 만남 수]
        self.old: set[int] = set()                # 시작 때 살아 있던 번호(서로의 내력을 모른다)
        self.faces: dict[int, list] = {}          # 번호 → [만난 얼굴 수, 다시 만난 얼굴 수]
        self.prev_alive: set[int] = set()
        self.ring: dict[int, tuple] = {}          # 스텝 → (곁 열쇠, 해 열쇠, 닿았으나 해 없는 열쇠)
        self.hbuf: set[int] = set()               # 지난 스냅숏 뒤의 해 짝
        self.eps: dict[tuple, list] = {}          # (가해, 피해) → [처음 친 스텝, 다시 침, 맞받아침]
        self.epq: deque = deque()                 # (닫히는 스텝, (가해, 피해))
        self.ind: dict[int, dict] = {}            # 번호 → {묶음: [관측, 낯섦]}
        self.ind_done: list[list] = []            # 끝난 개체의 묶음별 u
        self.t0: int | None = None                # 세는 창의 첫 스냅숏 스텝
        self.started = False
        self.last_kappa: int | None = None
        self.seg = _empty_seg(self.deltas)

    # -- 해
    def hit(self, step: int, attacker: int, victim: int, count: bool = True) -> None:
        a, v = int(attacker), int(victim)
        if a == v:
            return
        self.hbuf.add(int(pair_key([a], [v])[0]))
        if count:
            self.seg["hits"] += 1
        rev = self.eps.get((v, a))
        if rev is not None:
            rev[2] = True                         # 맞은 쪽이 친 쪽을 일화 안에 쳤다
        ep = self.eps.get((a, v))
        if ep is None:
            self.eps[(a, v)] = [int(step), False, False]
            self.epq.append((int(step) + self.episode, (a, v)))
        elif step - ep[0] > self.gap:
            ep[1] = True

    # -- 스냅숏
    def snapshot(self, step: int, ids, x, y, awake, count: bool = True) -> None:
        ids = np.asarray(ids, dtype=np.int64)
        awake = np.asarray(awake, bool)
        step = int(step)
        alive = set(ids.tolist())
        if not self.started:
            self.old = set(alive)
            self.started = True
        if count and self.t0 is None:
            self.t0 = step
        sg = self.seg
        # 죽은 개체: 평생 셈을 닫는다(이 도구 안에서 태어난 개체만)
        for i in self.prev_alive - alive:
            f = self.faces.pop(i, None)
            if count and f is not None and i not in self.old:
                sg["life"]["n"] += 1
                sg["life"]["faces"] += f[0]
                sg["life"]["refaces"] += f[1]
            self._close_ind(i)
        self.prev_alive = alive
        n = len(ids)
        ia, ib, d = near_pairs(x, y, self.w, self.h, self.near)
        keys = pair_key(ids[ia], ids[ib])
        first_of = np.empty(len(keys), np.int64)
        unknown = np.zeros(len(keys), bool)
        old, pairs, faces = self.old, self.pairs, self.faces
        ida, idb = ids[ia].tolist(), ids[ib].tolist()
        for q, k in enumerate(keys.tolist()):
            rec = pairs.get(k)
            a, b = ida[q], idb[q]
            unk = a in old and b in old
            unknown[q] = unk
            if rec is None:
                pairs[k] = [step, step, 1]
                first_of[q] = step
                for z in (a, b):
                    f = faces.get(z)
                    if f is None:
                        faces[z] = [1, 0]
                    else:
                        f[0] += 1
                if count:
                    sg["unknown_meet" if unk else "first"] += 1
            else:
                if step - rec[1] > self.gap:
                    if rec[2] == 1:
                        faces.setdefault(a, [1, 0])[1] += 1
                        faces.setdefault(b, [1, 0])[1] += 1
                    rec[2] += 1
                    if count:
                        sg["unknown_meet" if unk else "reunion"] += 1
                rec[1] = step
                first_of[q] = rec[0]
        if count:
            sg["snaps"] += 1
            sg["pop"] += n
            sg["near_pairs"] += len(keys)
            sg["c"][0] += len(keys)
            sg["c"][1] += n * (n - 1) // 2
            self._nearest(step, ids, awake, ia, ib, d, first_of, unknown)
        # Δ 뒤에도 곁인가
        ksort = np.sort(keys)
        if count:
            ids_sorted = np.sort(ids)
            for dl in self.deltas:
                prev = self.ring.get(step - dl)
                if prev is None:
                    continue
                for name, pk in (("w", prev[0]), ("w_act", prev[1]), ("w_touch", prev[2])):
                    if len(pk) == 0:
                        continue
                    pa, pb = key_ids(pk)
                    both = np.isin(pa, ids_sorted) & np.isin(pb, ids_sorted)
                    sg[name][dl][1] += int(both.sum())
                    sg[name][dl][0] += int(np.isin(pk[both], ksort).sum())
        hk = np.array(sorted(self.hbuf), dtype=np.int64)
        tk = keys[d < self.touch]
        tk = np.sort(tk[~np.isin(tk, hk)]) if len(hk) else np.sort(tk)
        self.ring[step] = (ksort, hk, tk)
        self.hbuf = set()
        horizon = step - max(self.deltas)
        for s_ in [s_ for s_ in self.ring if s_ < horizon]:
            del self.ring[s_]
        # 일화 닫기
        while self.epq and self.epq[0][0] <= step:
            _, key = self.epq.popleft()
            ep = self.eps.pop(key)
            if count:
                e = sg["ep"]
                e["n"] += 1
                e["rehit"] += int(ep[1])
                e["retal"] += int(ep[2])
                if key[0] in alive and key[1] in alive:
                    e["alive"] += 1
                    e["alive_rehit"] += int(ep[1])
                    e["alive_retal"] += int(ep[2])
        # 아는 얼굴의 몫 · 죽은 짝 치우기
        if self.last_kappa is None:
            self.last_kappa = step
        if step - self.last_kappa >= self.kappa_every:
            self.last_kappa = step
            self.pairs = pairs = {k: v for k, v in pairs.items() if (k >> 32) in alive and (k & 0xFFFFFFFF) in alive}
            if count:
                sg["kappa"][0] += len(pairs)
                sg["kappa"][1] += n * (n - 1) // 2

    def _nearest(self, step, ids, awake, ia, ib, d, first_of, unknown) -> None:
        """깬 개체마다 곁 안 가장 가까운 이웃 → 낯섦 · 안 지 얼마 · 친척."""
        if len(ia) == 0:
            return
        sub = np.concatenate([ia, ib])
        oth = np.concatenate([ib, ia])
        dd = np.concatenate([d, d])
        fo = np.concatenate([first_of, first_of])
        un = np.concatenate([unknown, unknown])
        order = np.lexsort((ids[oth], dd, sub))           # 개체 → 거리 → 상대 번호(동률은 작은 번호)
        sub, oth, fo, un = sub[order], oth[order], fo[order], un[order]
        head = np.ones(len(sub), bool)
        head[1:] = sub[1:] != sub[:-1]
        head &= awake[sub]
        sub, oth, fo, un = sub[head], oth[head], fo[head], un[head]
        sg = self.seg
        sg["nn_unknown"] += int(un.sum())
        sub, oth, fo = sub[~un], oth[~un], fo[~un]
        age = step - fo
        nov = age < self.novel
        sg["nn_n"] += int(len(sub))
        sg["nn_novel"] += int(nov.sum())
        sg["age"]["lt100"] += int((age < 100).sum())
        sg["age"]["100to1000"] += int(((age >= 100) & (age <= 1000)).sum())
        sg["age"]["gt1000"] += int((age > 1000).sum())
        if self.lin is not None and len(sub):
            ca = self.lin.chains(ids[sub])
            rel = related(ca, self.lin.chains(ids[oth]))
            sg["kin_known"][0] += int((ca[:, 1] >= 0).sum())
            sg["kin_known"][1] += int(len(sub))
            sg["kin"]["novel"][0] += int((rel & nov).sum())
            sg["kin"]["novel"][1] += int(nov.sum())
            sg["kin"]["fam"][0] += int((rel & ~nov).sum())
            sg["kin"]["fam"][1] += int((~nov).sum())
        blk = (step - self.t0) // self.block
        for i, v in zip(ids[sub].tolist(), nov.tolist()):
            cell = self.ind.setdefault(i, {}).setdefault(blk, [0, 0])
            cell[0] += 1
            cell[1] += int(v)

    def _close_ind(self, i: int, min_obs: int = 10) -> None:
        blocks = self.ind.pop(i, None)
        if blocks:
            vals = [c[1] / c[0] for c in blocks.values() if c[0] >= min_obs]
            if len(vals) >= 3:
                self.ind_done.append(vals)

    def close_segment(self) -> dict:
        out, self.seg = self.seg, _empty_seg(self.deltas)
        return out

    def individual_spread(self) -> dict:
        """개체마다 묶음별 u의 sd(개체 안) 평균과 개체 평균 u의 sd(개체 사이). 아직 산 개체도 닫는다."""
        for i in list(self.ind):
            self._close_ind(i)
        if not self.ind_done:
            return {"n": 0}
        within = [float(np.std(v, ddof=1)) for v in self.ind_done]
        means = [float(np.mean(v)) for v in self.ind_done]
        return {"n": len(means), "within_sd_mean": float(np.mean(within)),
                "between_sd": float(np.std(means, ddof=1)) if len(means) > 1 else 0.0, "mean": float(np.mean(means)),
                "always_0_or_1": float(np.mean([all(x in (0.0, 1.0) for x in v) and len(set(v)) == 1 for v in self.ind_done]))}


# ---------------------------------------------------------------- 토막 → 값
def _div(a, b):
    return a / b if b else None


def ratios(sg: dict) -> dict:
    meets = sg["first"] + sg["reunion"]
    out = {"snaps": sg["snaps"], "pop_mean": _div(sg["pop"], sg["snaps"]), "meets": meets,
           "near_mean": _div(2.0 * sg["near_pairs"], sg["pop"]),
           "rho": _div(sg["reunion"], meets), "u": _div(sg["nn_novel"], sg["nn_n"]), "nn_n": sg["nn_n"],
           "unknown_meet": sg["unknown_meet"], "nn_unknown": sg["nn_unknown"],
           "c": _div(*sg["c"]), "kappa": _div(*sg["kappa"]),
           "age": {b: _div(v, sg["nn_n"]) for b, v in sg["age"].items()},
           "kin_novel": _div(*sg["kin"]["novel"]), "kin_fam": _div(*sg["kin"]["fam"]), "kin_known": _div(*sg["kin_known"]),
           "hits": sg["hits"]}
    for name in ("w", "w_act", "w_touch"):
        out[name] = {str(d): _div(*v) for d, v in sg[name].items()}
        out[name + "_n"] = {str(d): v[1] for d, v in sg[name].items()}
    e = sg["ep"]
    out["ep"] = {"n": e["n"], "rehit": _div(e["rehit"], e["n"]), "retal": _div(e["retal"], e["n"]),
                 "alive": _div(e["alive"], e["n"]), "alive_rehit": _div(e["alive_rehit"], e["alive"]),
                 "alive_retal": _div(e["alive_retal"], e["alive"])}
    lf = sg["life"]
    out["life"] = {"n": lf["n"], "faces_mean": _div(lf["faces"], lf["n"]), "reface_share": _div(lf["refaces"], lf["faces"])}
    big = str(max(int(d) for d in out["w"]))
    w1, c, ra, wt = out["w"][big], out["c"], out["w_act"][big], out["w_touch"][big]
    out["rho_over_kappa"] = _div(out["rho"], out["kappa"]) if out["rho"] is not None and out["kappa"] else None
    out["w_big_over_c"] = (w1 / c) if w1 is not None and c else None
    out["rho_act"] = ra
    out["rho_act_minus_c"] = (ra - c) if ra is not None and c is not None else None
    out["rho_act_over_c"] = (ra / c) if ra is not None and c else None
    out["rho_act_minus_touch"] = (ra - wt) if ra is not None and wt is not None else None
    out["kin_gap"] = (out["kin_fam"] - out["kin_novel"]) if out["kin_fam"] is not None and out["kin_novel"] is not None else None
    return out


SPLIT_KEYS = ("rho_act_minus_c", "rho_act_minus_touch")


def build_summary(segs: list) -> dict:
    out = {}
    for key in ("rho", "u", "c", "kappa", "near_mean", "pop_mean", "rho_over_kappa", "w_big_over_c", "rho_act", "rho_act_over_c",
                "kin_novel", "kin_fam", "kin_gap", "kin_known", "meets", "nn_n", "hits", "rho_act_minus_c", "rho_act_minus_touch"):
        out[key] = ps.msd([sg.get(key) for sg in segs], key in SPLIT_KEYS)
    for name in ("w", "w_act", "w_touch", "age", "ep", "life"):
        ks = list(segs[0][name]) if segs else []
        out[name] = {k: ps.msd([sg[name].get(k) for sg in segs]) for k in ks}
    return out


def _band(v: dict, lo: float, hi: float) -> tuple[str, bool]:
    """평균이 [lo, hi) 가운데 어디인가 + 평균 ± 2 sd가 그 문턱을 걸치는가. → ("lo" | "mid" | "hi", 걸침)."""
    m, sd = v["mean"], v.get("sd", 0.0)
    if m >= hi:
        return "hi", (m - 2.0 * sd) < hi
    if m < lo:
        return "lo", (m + 2.0 * sd) >= lo
    return "mid", False


def verdict(sm: dict, n_seg: int, hit_match: float | None = None) -> dict:
    out = {"p41": None, "p44": None, "act": None, "notes": []}
    rho, u = sm.get("rho", {}), sm.get("u", {})
    if rho.get("n", 0) < n_seg or u.get("n", 0) < n_seg:
        out["p41"] = out["p44"] = "셈 없음"
    else:
        band, straddle = _band(rho, RHO_LO, RHO_HI)
        wc = sm.get("w_big_over_c", {}).get("mean")
        if band == "hi" and not straddle and wc is not None and wc >= W_OVER_C:
            out["p41"] = "이웃이 이미 붙박이다"
        elif band == "lo" and not straddle:
            out["p41"] = "이웃이 흘러간다"
        else:
            out["p41"] = "반쯤 붙박이"
            if straddle:
                out["notes"].append("ρ가 문턱에 걸침")
            elif band == "hi":
                out["notes"].append("작은 무리라 다 아는 얼굴")
        m, sd2 = u["mean"], 2.0 * u.get("sd", 0.0)
        inside = U_LO <= m <= U_HI
        straddle = (not inside) and ((m < U_LO and m + sd2 >= U_LO) or (m > U_HI and m - sd2 <= U_HI))
        if inside or straddle:
            gap = sm.get("kin_gap", {}).get("mean")
            out["p44"] = "낯섦이 갈리나 혈연 입력과 겹친다" if gap is not None and gap >= KIN_OVERLAP else "낯섦이 갈린다"
            if straddle:
                out["notes"].append("u가 문턱에 걸침")
        else:
            out["p44"] = "낯섦은 거의 상수다"
    d = sm.get("rho_act_minus_c", {})
    if hit_match is None:
        out["act"] = "해 없음(공격이 꺼진 세계)"
    elif not (HIT_MATCH[0] <= hit_match <= HIT_MATCH[1]):
        out["act"] = "도구 깨짐 — 해 짝을 못 되짚음"
    elif d.get("n", 0) < n_seg:
        out["act"] = "셈 없음"
    elif d.get("split") and d["mean"] > 0:
        out["act"] = "해 준 상대를 다시 만난다"
    else:
        out["act"] = "되갚을 기회가 없다 — 알아보는 감각을 줘도 쓸 데가 없다"
        if d.get("split") and d["mean"] < 0:
            out["notes"].append("ρ_act − c가 음으로 가름(기준 밖 — 까닭부터)")
    return out


# ---------------------------------------------------------------- 세계를 굴리며 센다
def measure(world, burn: int | None = None, seg: int = 2000, n_seg: int = 6, every: int = 10, near: float = NEAR,
            log=None) -> dict:
    from kkumteul import kernels as k
    from kkumteul import stages as st
    from kkumteul.config import ACT_ATTACK

    cfg, s = world.cfg, world.s
    burn = int(cfg.max_age) if burn is None else int(burn)
    w, h = float(cfg.world_w), float(cfg.world_h)
    reach = 2.0 * float(cfg.agent_radius) + 0.5
    lin = kn.Lineage()
    tr = Tracker(w, h, near=near, touch=reach, lineage=lin)
    harm = bool(cfg.conflict_enabled) and not bool(getattr(cfg, "prey_enabled", False))
    imp_p = float(getattr(cfg, "norm_impulse", 0.0)) if harm else 0.0
    imp_len = int(getattr(cfg, "norm_impulse_len", 1)) if harm else 1
    seed = int(world.isp[st.I_SEED])
    start = int(world.step_no)
    t0 = time.time()
    world.drain_events()
    idx = np.flatnonzero(s.alive)
    tr.snapshot(start, s.ids[idx], s.x[idx], s.y[idx], s.asleep[idx] <= 0.0, count=False)
    segs, found, engine, lost = [], 0, 0, 0
    present = (int(k.DEATH_KILLED), int(k.DEATH_AGE))
    for i in range(burn + seg * n_seg):
        t = int(world.step_no)
        counting = i >= burn
        c0 = int(s.counters[k.C_ATTACKS]) if harm else 0
        if harm:
            idx0 = np.flatnonzero(s.alive)
            ids0 = s.ids[idx0].copy()
        world.step()
        b, dd = world.drain_events()
        if len(b):
            lin.add(b["id"], b["parent"])
        idx = np.flatnonzero(s.alive)
        if harm:
            dc = int(s.counters[k.C_ATTACKS]) - c0
            if dc > 0:
                # 공격 때 있던 개체로 되짚는다: 이 스텝에 태어난 개체는 빼고(출생은 공격 뒤다), 이 스텝에 맞아 죽었거나 늙어 죽은
                # 개체는 넣는다(죽음도 공격 뒤다 — 칸이 새 개체에게 안 넘어갔으면 자리 · 출력 · 맞은 표시가 그대로 남아 있다).
                # 굶어 죽은 개체는 공격 때 이미 에너지가 바닥이라 엔진도 건너뛴다
                hidx, n_lost = attack_time_slots(idx0, ids0, s.alive, s.ids, dd, present)
                ids = s.ids[hidx]
                on = np.asarray(s.act[hidx, ACT_ATTACK]) > 0.0
                if imp_p > 0.0:
                    awake = np.flatnonzero(s.asleep[hidx] <= 0.0)
                    for q in awake.tolist():
                        if not on[q] and st._impulse_on(seed, t, int(ids[q]), imp_len, imp_p):
                            on[q] = True
                hits = find_hits(ids, s.x[hidx], s.y[hidx], s.touch[hidx], on, w, h, reach, float(k.TOUCH_HIT))
                for a, v in hits:
                    tr.hit(t, a, v, count=counting)
                if counting:
                    found += len(hits)
                    engine += dc
                    lost += n_lost
        done = i + 1
        if done % every == 0:
            tr.snapshot(int(world.step_no), s.ids[idx], s.x[idx], s.y[idx], s.asleep[idx] <= 0.0, count=counting)
        j = done - burn
        if j > 0 and j % seg == 0:
            segs.append(ratios(tr.close_segment()))
            if log is not None:
                sg = segs[-1]
                print(f"토막 {len(segs)}/{n_seg}: 스텝 {world.step_no} · 개체 {sg['pop_mean']:.0f} · 만남 {sg['meets']}"
                      f" · {time.time() - t0:.0f}s", file=log, flush=True)
    return {"start_step": start, "end_step": int(world.step_no), "burn": burn, "seg": seg, "every": every,
            "harm": harm, "hits_found": found, "hits_engine": engine, "dead_lost": lost,
            "hit_match": (found / engine if engine else None) if harm else None,
            "old_left": int(len(tr.old & tr.prev_alive)), "segments": segs, "individual": tr.individual_spread(),
            "t_total_s": time.time() - t0}


def _fmt(v: dict | None, nd: int = 4) -> str:
    if not v or v.get("mean") is None:
        return "—"
    s_ = f"{v['mean']:.{nd}f} ± {v.get('sd', 0.0):.{nd}f}"
    if "split" in v:
        s_ += f"({'가름' if v['split'] else '못 가름'}, {v['pos']}/{v['n']} 양)"
    return s_


def print_summary(res: dict, sm: dict, vd: dict, out=None) -> None:
    out = out or sys.stdout
    print(f"[바탕] 개체 {_fmt(sm['pop_mean'], 0)} · 곁 인원 {_fmt(sm['near_mean'], 2)} · 토막당 만남 {_fmt(sm['meets'], 0)}"
          f" · 내력 모르는 채 남은 개체 {res['old_left']}", file=out)
    print(f"[P41] ρ {_fmt(sm['rho'])} · κ {_fmt(sm['kappa'])} · ρ ÷ κ {_fmt(sm['rho_over_kappa'], 2)} · c {_fmt(sm['c'], 5)}"
          f" · w(Δ) " + " · ".join(f"{d}: {_fmt(v)}" for d, v in sm["w"].items())
          + f" · w(끝) ÷ c {_fmt(sm['w_big_over_c'], 2)} → {vd['p41']}", file=out)
    print(f"[P44] u {_fmt(sm['u'])} · 안 지 얼마 " + " · ".join(f"{b}: {_fmt(v, 3)}" for b, v in sm["age"].items())
          + f" · 친척 몫 낯선 {_fmt(sm['kin_novel'], 3)} / 낯익은 {_fmt(sm['kin_fam'], 3)}(어미를 아는 몫 {_fmt(sm['kin_known'], 3)}) · 개체 안 흩어짐 {res['individual']}"
          f" → {vd['p44']}", file=out)
    print(f"[평생] " + " · ".join(f"{k_}: {_fmt(v, 3)}" for k_, v in sm["life"].items()), file=out)
    if res.get("harm"):
        print(f"[해] 되짚기 비 {res['hit_match']}(엔진 {res['hits_engine']} · 되짚음 {res['hits_found']} · 칸이 넘어가 못 찾은 죽은 개체"
              f" {res.get('dead_lost', 0)}) · 토막당 해 {_fmt(sm['hits'], 0)} · w_act " + " · ".join(
            f"{d}: {_fmt(v)}" for d, v in sm["w_act"].items()) + " · w_touch " + " · ".join(
            f"{d}: {_fmt(v)}" for d, v in sm["w_touch"].items()) + f" · ρ_act − c {_fmt(sm['rho_act_minus_c'])}"
            f" · ρ_act ÷ c {_fmt(sm['rho_act_over_c'], 2)} · ρ_act − w_touch {_fmt(sm['rho_act_minus_touch'])}", file=out)
        print("[일화] " + " · ".join(f"{k_}: {_fmt(v, 3)}" for k_, v in sm["ep"].items()), file=out)
    print(f"[해 읽기] {vd['act']}" + (f" · 덧: {' / '.join(vd['notes'])}" if vd["notes"] else ""), file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--burn", type=int, default=None, help="예열 스텝(기본 = 최대 수명)")
    ap.add_argument("--seg", type=int, default=2000)
    ap.add_argument("--segs", type=int, default=6)
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--near", type=float, default=NEAR)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    from kkumteul import checkpoint as ckpt

    world, _ = ckpt.load(a.ckpt)                          # 저장된 설정 · 씨앗 그대로
    res = measure(world, a.burn, a.seg, a.segs, a.every, a.near, log=sys.stderr)
    sm = build_summary(res["segments"])
    vd = verdict(sm, a.segs, res["hit_match"] if res["harm"] else None)
    if res["harm"] and res["hit_match"] is None:
        vd["act"] = "셈 없음"                             # 공격은 켜졌는데 세는 창에 맞힘이 0
    out = {"ckpt": a.ckpt.name, "args": {k_: (str(v) if isinstance(v, Path) else v) for k_, v in vars(a).items()},
           **res, "summary": sm, "verdict": vd}
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    print_summary(res, sm, vd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
