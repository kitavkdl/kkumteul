"""맞받아침의 바탕 셈(재는 도구 — 엔진을 안 고친다): 맞은 개체가 저를 친 개체를 **가려서** 치는가 · 맞으면 치는가(반사) ·
맞으면 떠나는가. 기준은 develop 기록 "차례 1ⓐ 맞받아침의 바탕 셈" 절(돌리기 전에 적음).

    PYTHONPATH=. python wayfinder/stage2-4/retaliation.py <체크포인트.npz> --json <파일>

체크포인트를 **저장된 설정 · 씨앗 그대로** 읽어 이어 돌린다(세계에 아무것도 안 쓴다 — 시험이 상태 해시로 지킨다).
해(누가 누구를 쳤나)는 재회 도구(reencounter)와 같은 규칙으로 스텝마다 되짚는다.

낱말
    일화         o가 v를 친 일(앞선 window(1,000)스텝에 o가 v를 친 적 없음)부터 window스텝. 닫히는 토막에 센다.
    깨끗한 일화  그때 v도 앞선 window스텝에 o를 친 적이 없다.
    구경꾼 k     맞은 스텝에 v에게 닿아 있었고(거리 < reach) 그 스텝에 공격을 걸지 않았고 앞선 window스텝에 v와 서로 친 적 없는 개체.
    겨눈 구경꾼  깨어 있고 제 가장 가까운 닿는 이웃이 v인 구경꾼(공격을 걸었다면 v가 맞았다 — 친 개체와 같은 자리 조건).
    낯익음       짝이 처음 곁(거리 ≤ near)이 된 지 novel(100)스텝 이상이면 아는 사이. 주 값은 o와 같은 칸의 구경꾼만 쓴다.
    세 때        즉각 = 맞은 뒤 1 ~ soon(10)스텝 · 붙어 있는 동안 = 그 뒤, 짝이 아직 곁을 안 떠남 · 재회 = 한 번 곁 밖이 된 뒤.
    친 꼴        뇌가 고른 침(공격 출력 > 0) · 충동만의 침(출력 ≤ 0인데 충동 구간 — 기회의 눈금).
    D            세 개체 일화(깨끗하고 낯익음이 같은 겨눈 구경꾼이 하나 이상)에서 v가 o를 친 몫 − 구경꾼을 친 몫(일화 평균).
                 D alive(서술) = 창이 닫힐 때 v · o · 구경꾼이 다 산 일화만(죽은 구경꾼은 뺀다)으로 낸 같은 값.
    순열 p       일화마다 {o, 구경꾼들}에서 "친 개체"를 다시 뽑은 분포에서 잰 수가 얼마나 바깥인가(양쪽).
    Δ_반사       일화의 v가 맞은 뒤 1 ~ soon스텝에 한 번이라도 공격 출력 > 0이었던 몫 − 겨눠졌으나 안 맞은 개체의 같은 몫.
    L(Δ)         맞은 뒤 Δ스텝에 둘 다 살아 곁인 몫: o 짝 − 구경꾼 짝.   L_맞음(Δ) = 깨끗한 일화의 o 짝 − 안 맞은 대조 짝.
    끈질김       (서술 — 기준은 develop 기록 "차례 1ⓑ 앞 셈" 절) 짝마다 x가 v를 (다시) 친 횟수와 출력의 합을 늦음 칸(LAGS)으로.
                 U = attack_damage × [깨끗한 일화의 o가 낸 출력 합(맞은 뒤 3 ~ 50스텝 · 맞을 때 v가 깬 일화) − 그 일화 수 ×
                 겨눈 구경꾼 한 짝의 같은 값] ÷ 수입(끼니 수 × food_energy). U_모두 = 1 ~ 50스텝 · 잠든 v 포함.

한계: 식별 감각이 없는 세계의 눈금 세우기다(D ≈ 0이 정상) · 토막은 한 실행의 이어진 창 · 구경꾼은 스텝 끝의 자리 · 잠 · 출력으로
본다 · 제비뽑기는 충동이 낸 해에서만 성립한다 · 문턱은 손으로 정함.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase_sync as ps  # noqa: E402
import reencounter as re_  # noqa: E402

NEAR, WINDOW, SOON, NOVEL = 16.0, 1000, 10, 100
DELTAS = (100, 300, 1000)
DIST_DELTAS = (10, 100, 1000)         # 거리를 적는 때(맞은 스텝의 거리는 0 칸에)
CTRL_PER_SNAP = 3                  # 스냅숏마다 뽑는 "겨눠졌으나 안 맞은 개체"
SEED = 20261130                    # 도구의 제 난수(대조 뽑기 · 순열) — 세계 난수와 무관
MIN_TRI, MIN_RET = 300, 30         # "셈 모자람" 문턱(임시 결정 — develop 기록)
P_MAX, N_PERM = 0.05, 20000
HIT_MATCH = re_.HIT_MATCH
LAGS = (1, 2, 3, 4, 10, 50, 1000)  # 끈질김의 늦음 칸 위 끝: 맞은 뒤 1 · 2 · 3 · 4 · 5 ~ 10 · 11 ~ 50 · 51 ~ 스텝
LAG_ALL, LAG_MOVE, LAG_LATE = (0, 1, 2, 3, 4, 5), (2, 3, 4, 5), (6,)   # 1 ~ 50 · 3 ~ 50(움직여 피할 수 있는 쪽) · 51 ~
FWD_GROUPS = ("o_all", "o_clean", "o_withk", "o_tri", "k_tri", "ctrl")
BIG = 1 << 60
# 맞받아침 칸: 비트 = 2 × 때 + 꼴 (때: 0 즉각 · 1 붙어 있는 동안 · 2 재회 / 꼴: 0 뇌 · 1 충동만)
SEL = {"any": 0b111111, "soon": 0b000011, "stay": 0b001100, "re": 0b110000, "brain": 0b010101, "imp": 0b101010}
LATE = SEL["stay"] | SEL["re"]
MAIN = ("any", "soon", "stay", "re", "brain", "imp")


def _key(a: int, b: int) -> int:
    return (a << 32) | b if a < b else (b << 32) | a


def _d2(x, y, i: int, w: float, h: float) -> np.ndarray:
    dx = np.abs(x - x[i])
    dy = np.abs(y - y[i])
    return np.minimum(dx, w - dx) ** 2 + np.minimum(dy, h - dy) ** 2


def nearest_touching(x, y, i: int, w: float, h: float, reach: float) -> int:
    """i에게 닿는 거리(< reach) 안 가장 가까운 개체의 칸. 없으면 −1."""
    d2 = _d2(x, y, i, w, h)
    d2[i] = np.inf
    j = int(d2.argmin())
    return j if d2[j] < reach * reach else -1


def hit_pairs(x, y, touch, atk_on, w: float, h: float, reach: float, hit_val: float = 2.0) -> list:
    """재회 도구의 find_hits와 같은 규칙 — 번호 대신 칸 짝 [(가해 칸, 피해 칸)]을 낸다."""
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
    return list(zip(att[ok].tolist(), j[ok].tolist()))


# ---------------------------------------------------------------- 일화
class Arm:
    """v와 상대 x(친 개체 o · 구경꾼 k · 대조의 겨눈 개체) 한 짝의 자취."""
    __slots__ = ("ep", "v", "x", "role", "aim", "fam", "sep", "dead", "dead_v", "ret", "fwd", "old", "near", "recontact",
                 "d0", "dist", "nn", "snaps", "nn_hit", "fh", "fa", "same_h", "same_a")

    def __init__(self, ep, v: int, x: int, role: str, aim: bool, fam: bool):
        self.ep, self.v, self.x, self.role, self.aim, self.fam = ep, v, x, role, aim, fam
        self.sep = self.dead = self.dead_v = self.recontact = False   # dead_v: 짝이 끊긴 스냅숏에 v가 없었다(둘 다 없으면 v 쪽)
        self.ret = self.fwd = self.old = 0        # ret: v가 x를 친 칸 · fwd: x가 v를 (다시) 친 칸 · old: 같은 스텝 포함(비트 = 꼴)
        self.near: dict[int, bool] = {}
        self.d0: float | None = None              # 맞은 스텝의 거리(v, x)
        self.dist: dict[int, float] = {}          # Δ → 거리(둘 다 살아 있을 때)
        self.nn = self.snaps = 0                  # v의 가장 가까운 닿는 이웃이 x였던 스냅숏 수 · 둘 다 산 스냅숏 수
        self.nn_hit: bool | None = None           # 맞은 스텝에 v의 가장 가까운 닿는 이웃이 x였나
        self.fh: list | None = None               # 끈질김: x가 v를 친 횟수(늦음 칸마다 · 처음 칠 때 만든다)
        self.fa: list | None = None               #         그 출력의 합
        self.same_h, self.same_a = 0, 0.0         #         그 가운데 첫 침과 같은 충동 구간 안의 충동 침


class Ep:
    __slots__ = ("t0", "o", "v", "clean", "brain", "kind", "arm", "ks", "snap0", "reflex", "reflex_dead", "v_awake")

    def __init__(self, t0: int, o: int, v: int, clean: bool, brain: bool, kind: str):
        self.t0, self.o, self.v, self.clean, self.brain, self.kind = t0, o, v, clean, brain, kind
        self.arm: Arm | None = None
        self.ks: list[Arm] = []
        self.snap0: int | None = None
        self.reflex: bool | None = None           # None = 반사 셈에 안 듦(앞선 soon스텝에 이미 맞았다)
        self.reflex_dead = False
        self.v_awake = True                       # 맞은 스텝(대조는 뽑힌 스냅숏)에 v가 깨어 있었나


def _fwd_cell() -> dict:
    n = len(LAGS)
    return {"n": 0, "n_awake": 0, "h": [0] * n, "a": [0.0] * n, "h_awake": [0] * n, "a_awake": [0.0] * n,
            "same": [0, 0.0], "same_awake": [0, 0.0]}


def _lag_bin(lag: int) -> int:
    for i, top in enumerate(LAGS):
        if lag <= top:
            return i
    return len(LAGS) - 1


def _empty_block(deltas) -> dict:
    return {"ep": {k: 0 for k in ("n", "clean", "brain_hit", "old_retal", "old_retal_brain", "retal", "retal_brain", "with_k",
                                  "sep", "recontact", "refight_re", "refight_late")},
            "tri": [], "loose": [],                # 일화 = [낯익음, o의 해가 뇌가 고른 것인가, o 쪽 칸, [구경꾼 쪽 칸 …], v 번호]
            "tri_alive": [],                       # 창이 닫힐 때 v · o · 구경꾼이 다 산 세 개체 일화(죽은 구경꾼은 빼고 · 산 구경꾼이 하나 이상)
            "tri_dead": {"v": 0, "o": 0, "k": 0},  # 세 개체 일화에서 창 안에 죽은 수: v(일화) · o(일화 — v는 산 채) · 구경꾼(짝 — v는 산 채)
            "near": {g: {d: [0, 0] for d in deltas} for g in ("o_all", "o_clean", "o_tri", "k_tri", "ctrl")},
            "geo": {g: {"d": {d: [0.0, 0] for d in (0, *DIST_DELTAS)}, "nn": [0, 0], "nn_hit": [0, 0]}
                    for g in ("o_tri", "k_tri", "o_clean", "ctrl")},
            "tri_re": {k: 0 for k in ("o_sep", "o_recontact", "k_n", "k_sep", "k_recontact")},
            "contam": [0, 0], "ctrl": {"n": 0, "ret": 0, "fwd": 0},
            "fwd": {g: _fwd_cell() for g in FWD_GROUPS},          # 끈질김(서술): 짝 수 · x가 v를 친 횟수 · 출력 합
            "reflex": {"hit": [0, 0, 0], "ctrl": [0, 0, 0]}}      # [공격 출력이 켜진 수, 수, soon스텝 안에 죽어 뺀 수]


class Retal:
    """스텝마다의 해 · 공격 출력과 스냅숏을 받아 토막마다 셈을 낸다. 세계를 모른다(합성 자료로 시험한다)."""

    def __init__(self, w: float, h: float, near: float = NEAR, reach: float = 2.5, window: int = WINDOW, soon: int = SOON,
                 novel: int = NOVEL, deltas=DELTAS, ctrl_per_snap: int = CTRL_PER_SNAP, prune_every: int = 100,
                 seed: int = SEED, imp_len: int = 5):
        self.w, self.h, self.near, self.reach = float(w), float(h), float(near), float(reach)
        self.window, self.soon, self.novel, self.deltas = int(window), int(soon), int(novel), tuple(deltas)
        self.horizon = max(self.window, max(self.deltas))
        self.ctrl_per_snap, self.prune_every = int(ctrl_per_snap), int(prune_every)
        self.imp_len = max(1, int(imp_len))
        self.rng = np.random.default_rng(seed)
        self.last_hit: dict[tuple, int] = {}      # (가해, 피해) → 마지막으로 친 스텝
        self.hit_any: dict[int, int] = {}         # 번호 → 마지막으로 (누구에게든) 맞은 스텝
        self.first_near: dict[int, int] = {}      # 짝 열쇠 → 처음 곁이 된 스냅숏
        self.by_pair: dict[tuple, list] = {}      # (v, x) → [Arm]
        self.open: deque = deque()                # 열린 일화 · 대조(연 차례)
        self.watch: dict[int, list] = {}          # 번호 → 반사를 지켜보는 일화들
        self.counting = False
        self.last_prune: int | None = None
        self.blk = _empty_block(self.deltas)

    # -- 짝
    def _arm(self, ep: Ep, v: int, x: int, role: str, aim: bool, t: int) -> Arm:
        first = self.first_near.get(_key(v, x))
        fam = first is not None and (t + 1) - first >= self.novel      # 스텝 t의 끝 = 스냅숏 번호 t + 1
        arm = Arm(ep, v, x, role, aim, fam)
        self.by_pair.setdefault((v, x), []).append(arm)
        return arm

    def _fresh(self, a: int, b: int, t: int) -> bool:
        return t - self.last_hit.get((a, b), -BIG) > self.window

    def _bit(self, arm: Arm, lag: int, kind: int) -> int:
        when = 0 if lag <= self.soon else (2 if arm.sep else 1)
        return 1 << (2 * when + kind)

    # -- 해: 스텝마다
    def hits(self, step: int, ids, x, y, awake, on, brain, pairs: list, amt=None) -> None:
        """pairs = [(가해 칸, 피해 칸)]. ids · x · y · awake · on(공격을 걸었나) · brain(뇌의 공격 출력 > 0)은 공격 때 있던 개체의 배열.
        amt = 칸마다 그 스텝의 공격 출력(충동이면 1 — 끈질김의 무게 · 없으면 침마다 1)."""
        if not pairs:
            return
        t = int(step)
        hitters: dict[int, set] = {}
        for ai, vi in pairs:
            hitters.setdefault(vi, set()).add(ai)
        reflexed: set = set()                     # 이 스텝에 반사 셈에 든 v(둘에게 맞아도 한 번만)
        for ai, vi in pairs:                      # 1) 일화 열기 — 이 스텝의 해를 적기 전의 내력으로 본다
            o, v = int(ids[ai]), int(ids[vi])
            if o == v or not self._fresh(o, v, t):
                continue
            ep = Ep(t, o, v, self._fresh(v, o, t), bool(brain[ai]), "ep")
            ep.arm = self._arm(ep, v, o, "o", True, t)
            ep.v_awake = bool(awake[vi])
            if ep.clean:
                d2 = _d2(x, y, vi, self.w, self.h)
                d2[vi] = np.inf
                nv = int(d2.argmin())             # v의 가장 가까운 닿는 이웃(o는 닿아 있으니 늘 있다)
                ep.arm.d0, ep.arm.nn_hit = float(math.sqrt(d2[ai])), nv == ai
                for j in np.flatnonzero(d2 < self.reach * self.reach).tolist():
                    if j == ai or on[j] or j in hitters[vi]:
                        continue
                    k = int(ids[j])
                    if not (self._fresh(k, v, t) and self._fresh(v, k, t)):
                        continue
                    aim = bool(awake[j]) and nearest_touching(x, y, j, self.w, self.h, self.reach) == vi
                    arm = self._arm(ep, v, k, "k", aim, t)
                    arm.d0, arm.nn_hit = float(math.sqrt(d2[j])), nv == j
                    ep.ks.append(arm)
            if v not in reflexed and t - self.hit_any.get(v, -BIG) > self.soon:
                reflexed.add(v)
                ep.reflex = False
                self.watch.setdefault(v, []).append(ep)
            self.open.append(ep)
        for ai, vi in pairs:                      # 2) 열린 짝들에 이 스텝의 해를 적는다
            a, b = int(ids[ai]), int(ids[vi])
            kind = 0 if brain[ai] else 1
            for arm in self.by_pair.get((a, b), ()):          # arm.v(= a)가 arm.x(= b)를 쳤다
                lag = t - arm.ep.t0
                if 0 <= lag <= self.window:
                    arm.old |= 1 << kind
                    if lag >= 1:
                        arm.ret |= self._bit(arm, lag, kind)
            for arm in self.by_pair.get((b, a), ()):          # arm.x(= a)가 arm.v(= b)를 쳤다
                lag = t - arm.ep.t0
                if 1 <= lag <= self.window:
                    arm.fwd |= self._bit(arm, lag, kind)
                    if arm.fh is None:
                        arm.fh, arm.fa = [0] * len(LAGS), [0.0] * len(LAGS)
                    wgt = 1.0 if amt is None else float(amt[ai])
                    q = _lag_bin(lag)
                    arm.fh[q] += 1
                    arm.fa[q] += wgt
                    if kind == 1 and t // self.imp_len == arm.ep.t0 // self.imp_len:
                        arm.same_h += 1
                        arm.same_a += wgt
        for ai, vi in pairs:
            a, b = int(ids[ai]), int(ids[vi])
            if a != b:
                self.last_hit[(a, b)] = t
                self.hit_any[b] = t

    # -- 공격 출력: 스텝마다(반사)
    def acts(self, step: int, ids, brain_on) -> None:
        if not self.watch:
            return
        t = int(step)
        ids = np.asarray(ids, dtype=np.int64)
        wid = np.fromiter(self.watch.keys(), np.int64, len(self.watch))
        if len(ids):
            order = np.argsort(ids, kind="stable")
            sid = ids[order]
            p = np.minimum(np.searchsorted(sid, wid), len(sid) - 1)
            here = sid[p] == wid
            fire = here & np.asarray(brain_on, bool)[order][p]
        else:
            here = fire = np.zeros(len(wid), bool)
        for i, h_, f_ in zip(wid.tolist(), here.tolist(), fire.tolist()):
            keep = []
            for ep in self.watch[i]:
                if t <= ep.t0:
                    keep.append(ep)
                    continue
                if t > ep.t0 + self.soon:
                    continue                      # 창이 지났다(차례대로 부르면 여기 안 온다)
                if not h_:
                    ep.reflex_dead = True
                    continue
                if f_:
                    ep.reflex = True
                if t < ep.t0 + self.soon:
                    keep.append(ep)
            if keep:
                self.watch[i] = keep
            else:
                del self.watch[i]

    # -- 스냅숏
    def snapshot(self, step: int, ids, x, y, awake) -> None:
        S = int(step)
        ids = np.asarray(ids, dtype=np.int64)
        awake = np.asarray(awake, bool)
        ia, ib, d = re_.near_pairs(x, y, self.w, self.h, self.near)
        keys = re_.pair_key(ids[ia], ids[ib])
        tm = d < self.reach
        near, touch = set(keys.tolist()), set(keys[tm].tolist())
        fn = self.first_near
        for k in near:
            if k not in fn:
                fn[k] = S
        idl = ids.tolist()
        alive = set(idl)
        pos = dict(zip(idl, range(len(idl))))
        # 개체마다 가장 가까운 닿는 이웃(동률은 작은 번호) — 자리 값과 대조 뽑기가 같이 쓴다
        ta, tb, td = ia[tm], ib[tm], d[tm]
        sub, oth, dd = np.concatenate([ta, tb]), np.concatenate([tb, ta]), np.concatenate([td, td])
        order = np.lexsort((ids[oth], dd, sub))
        sub, oth, dd = sub[order], oth[order], dd[order]
        head = np.ones(len(sub), bool)
        head[1:] = sub[1:] != sub[:-1]
        sub, oth, dd = sub[head], oth[head], dd[head]
        nearest = dict(zip(ids[sub].tolist(), ids[oth].tolist()))
        for ep in self.open:
            if ep.snap0 is None:
                ep.snap0 = S
            el = S - ep.snap0
            for arm in (ep.arm, *ep.ks):
                if arm.dead:
                    continue
                if arm.v not in alive or arm.x not in alive:
                    arm.dead, arm.dead_v = True, arm.v not in alive
                    continue
                k = _key(arm.v, arm.x)
                nr = k in near
                if not nr:
                    arm.sep = True
                elif arm.sep and k in touch:
                    arm.recontact = True
                if el <= self.window:
                    arm.snaps += 1
                    arm.nn += int(nearest.get(arm.v) == arm.x)
                for dl in self.deltas:
                    if dl not in arm.near and el >= dl:
                        arm.near[dl] = nr
                for dl in DIST_DELTAS:
                    if dl not in arm.dist and el >= dl:
                        i, j = pos[arm.v], pos[arm.x]
                        dx, dy = abs(float(x[i]) - float(x[j])), abs(float(y[i]) - float(y[j]))
                        arm.dist[dl] = math.hypot(min(dx, self.w - dx), min(dy, self.h - dy))
        while self.open and self.open[0].snap0 is not None and S - self.open[0].snap0 >= self.horizon:
            self._close(self.open.popleft())
        self._controls(S, ids, awake, sub, oth, dd)
        if self.last_prune is None:
            self.last_prune = S
        if S - self.last_prune >= self.prune_every:
            self.last_prune = S
            self.first_near = {k: v for k, v in fn.items() if (k >> 32) in alive and (k & 0xFFFFFFFF) in alive}
            self.last_hit = {k: v for k, v in self.last_hit.items() if S - v <= self.window + 1}
            self.hit_any = {k: v for k, v in self.hit_any.items() if S - v <= self.window + 1}

    def _controls(self, S: int, ids, awake, sub, oth, dd) -> None:
        """겨눠졌으나 안 맞은 개체: 깬 개체 k′의 가장 가까운 닿는 이웃 v′ 가운데, 이 스텝과 앞선 soon스텝에 안 맞았고
        앞선 window스텝에 k′와 서로 친 적 없는 것. 스냅숏마다 ctrl_per_snap까지 뽑는다(v′ 하나에 겨눈 개체는 번호가 작은 쪽).
        sub · oth · dd = 개체의 칸 · 그 가장 가까운 닿는 이웃의 칸 · 거리."""
        if self.ctrl_per_snap <= 0 or len(sub) == 0:
            return
        t0 = S - 1                                # 스냅숏 S는 스텝 S − 1의 끝이다
        head = awake[sub]
        cand: dict[int, tuple] = {}
        for kp, vp, dv, aw in zip(ids[sub[head]].tolist(), ids[oth[head]].tolist(), dd[head].tolist(),
                                  awake[oth[head]].tolist()):
            if t0 - self.hit_any.get(vp, -BIG) <= self.soon:
                continue
            if not (self._fresh(kp, vp, t0) and self._fresh(vp, kp, t0)):
                continue
            if vp not in cand or kp < cand[vp][0]:
                cand[vp] = (kp, dv, aw)
        if not cand:
            return
        vs = sorted(cand)
        m = min(self.ctrl_per_snap, len(vs))
        for q in sorted(self.rng.choice(len(vs), size=m, replace=False).tolist()):
            vp = vs[q]
            kp, dv, aw = cand[vp]
            ep = Ep(t0, kp, vp, True, False, "ctrl")
            ep.v_awake = bool(aw)
            ep.arm = self._arm(ep, vp, kp, "c", True, t0)
            ep.arm.d0 = float(dv)
            ep.snap0 = S
            ep.reflex = False
            self.watch.setdefault(vp, []).append(ep)
            self.open.append(ep)

    # -- 닫기
    def _close(self, ep: Ep) -> None:
        for arm in (ep.arm, *ep.ks):
            lst = self.by_pair[(arm.v, arm.x)]
            lst.remove(arm)
            if not lst:
                del self.by_pair[(arm.v, arm.x)]
        if not self.counting:
            return
        b, a = self.blk, ep.arm
        group = "ctrl" if ep.kind == "ctrl" else "hit"
        if ep.reflex is not None:
            cell = b["reflex"][group]
            if ep.reflex_dead:
                cell[2] += 1
            else:
                cell[0] += int(ep.reflex)
                cell[1] += 1
        if ep.kind == "ctrl":
            b["ctrl"]["n"] += 1
            b["ctrl"]["ret"] += int(a.ret != 0)
            b["ctrl"]["fwd"] += int(a.fwd != 0)
            self._near_add("ctrl", a)
            self._geo_add("ctrl", a)
            self._fwd_add("ctrl", a, ep.v_awake)
            return
        e = b["ep"]
        both = a.ret | a.fwd
        for name, val in (("n", True), ("clean", ep.clean), ("brain_hit", ep.brain), ("old_retal", a.old != 0),
                          ("old_retal_brain", a.old & 1), ("retal", a.ret != 0), ("retal_brain", a.ret & SEL["brain"]),
                          ("with_k", bool(ep.ks)), ("sep", a.sep), ("recontact", a.recontact),
                          ("refight_re", both & SEL["re"]), ("refight_late", both & LATE)):
            e[name] += int(bool(val))
        self._near_add("o_all", a)
        self._fwd_add("o_all", a, ep.v_awake)
        if not ep.clean:
            return
        self._near_add("o_clean", a)
        self._geo_add("o_clean", a)
        self._fwd_add("o_clean", a, ep.v_awake)
        if ep.ks:
            self._fwd_add("o_withk", a, ep.v_awake)
        same = [k for k in ep.ks if k.fam == a.fam]
        aim = [k for k in same if k.aim]
        if same:
            b["loose"].append([int(a.fam), int(ep.brain), a.ret, [k.ret for k in same], ep.v])
        if aim:
            b["tri"].append([int(a.fam), int(ep.brain), a.ret, [k.ret for k in aim], ep.v])
            self._near_add("o_tri", a)
            self._geo_add("o_tri", a)
            self._fwd_add("o_tri", a, ep.v_awake)
            tr = b["tri_re"]
            tr["o_sep"] += int(a.sep)
            tr["o_recontact"] += int(a.recontact)
            td = b["tri_dead"]
            td["v"] += int(a.dead_v or any(k.dead_v for k in aim))
            td["o"] += int(a.dead and not a.dead_v)
            td["k"] += sum(int(k.dead and not k.dead_v) for k in aim)
            live = [k for k in aim if not k.dead]
            if live and not a.dead:
                b["tri_alive"].append([int(a.fam), int(ep.brain), a.ret, [k.ret for k in live], ep.v])
            for k in aim:
                self._near_add("k_tri", k)
                self._geo_add("k_tri", k)
                self._fwd_add("k_tri", k, ep.v_awake)
                b["contam"][0] += int(k.fwd != 0)
                b["contam"][1] += 1
                tr["k_n"] += 1
                tr["k_sep"] += int(k.sep)
                tr["k_recontact"] += int(k.recontact)

    def _near_add(self, group: str, arm: Arm) -> None:
        cell = self.blk["near"][group]
        for dl, nr in arm.near.items():
            cell[dl][0] += int(nr)
            cell[dl][1] += 1

    def _fwd_add(self, group: str, arm: Arm, awake: bool) -> None:
        c = self.blk["fwd"][group]
        keys = (("n", "h", "a", "same"), ("n_awake", "h_awake", "a_awake", "same_awake"))[: 2 if awake else 1]
        for kn, kh, ka, ks in keys:
            c[kn] += 1
            if arm.fh is None:
                continue
            for i in range(len(LAGS)):
                c[kh][i] += arm.fh[i]
                c[ka][i] += arm.fa[i]
            c[ks][0] += arm.same_h
            c[ks][1] += arm.same_a

    def _geo_add(self, group: str, arm: Arm) -> None:
        cell = self.blk["geo"][group]
        for dl, v in ((0, arm.d0), *arm.dist.items()):
            if v is not None:
                cell["d"][dl][0] += v
                cell["d"][dl][1] += 1
        cell["nn"][0] += arm.nn
        cell["nn"][1] += arm.snaps
        if arm.nn_hit is not None:
            cell["nn_hit"][0] += int(arm.nn_hit)
            cell["nn_hit"][1] += 1

    def close_block(self) -> dict:
        out, self.blk = self.blk, _empty_block(self.deltas)
        return out


# ---------------------------------------------------------------- 토막 → 값
def _div(a, b):
    return a / b if b else None


def _sub(a, b):
    return (a - b) if a is not None and b is not None else None


def event_d(events: list, sel: int) -> dict:
    """세 개체 일화들 → v가 o를 친 몫 R_o · 구경꾼을 친 몫의 일화 평균 R_k · D = R_o − R_k."""
    if not events:
        return {"n": 0, "r_o": None, "r_k": None, "d": None}
    io = [1.0 if ev[2] & sel else 0.0 for ev in events]
    ik = [sum(1.0 for m in ev[3] if m & sel) / len(ev[3]) for ev in events]
    r_o, r_k = sum(io) / len(io), sum(ik) / len(ik)
    return {"n": len(events), "r_o": r_o, "r_k": r_k, "d": r_o - r_k}


def perm_test(events: list, sel: int, n_perm: int = N_PERM, seed: int = SEED) -> dict:
    """바탕 ㉯: 일화마다 {o, 구경꾼들}에서 "친 개체"를 고르게 다시 뽑는다 → "v가 '친 개체'를 친 일화 수"의 분포와 잰 수."""
    if not events:
        return {"n": 0, "obs": 0, "exp": None, "p": None, "p_v": None, "n_v": 0, "ret_o": 0, "ret_k": 0}
    io = np.array([1.0 if ev[2] & sel else 0.0 for ev in events])
    nk = np.array([sum(1 for m in ev[3] if m & sel) for ev in events], dtype=float)
    q = (io + nk) / (1.0 + np.array([len(ev[3]) for ev in events], dtype=float))
    obs, exp = float(io.sum()), float(q.sum())
    rng = np.random.default_rng(seed)
    out_n, left, gap = 0, int(n_perm), abs(obs - exp) - 1e-9
    while left > 0:
        c = min(left, max(1, 2_000_000 // len(events)))
        sim = (rng.random((c, len(events))) < q).sum(axis=1)
        out_n += int((np.abs(sim - exp) >= gap).sum())
        left -= c
    # 덧 p(서술): 한 개체가 여러 일화에 든다 — v마다 (잰 값 − 기대)를 묶어 묶음째 부호를 뒤집는다
    by_v: dict[int, float] = {}
    for ev, a_, q_ in zip(events, io.tolist(), q.tolist()):
        by_v[ev[4]] = by_v.get(ev[4], 0.0) + (a_ - q_)
    cv = np.array(list(by_v.values()))
    out_v, left = 0, int(n_perm)
    while left > 0:
        c = min(left, max(1, 2_000_000 // len(cv)))
        sim = (rng.integers(0, 2, size=(c, len(cv))) * 2 - 1) @ cv
        out_v += int((np.abs(sim) >= gap).sum())
        left -= c
    return {"n": len(events), "obs": obs, "exp": exp, "p": (out_n + 1) / (n_perm + 1), "p_v": (out_v + 1) / (n_perm + 1),
            "n_v": len(cv), "ret_o": int(io.sum()), "ret_k": int(nk.sum())}


def persist(b: dict) -> dict | None:
    """끈질김(서술): 토막의 끈질김 칸과 수입 → U들(수입 대비 몫). 수입 · 끈질김 칸이 없는 토막(합성 자료 · 옛 json)은 None."""
    tot, f = b.get("tot"), b.get("fwd")
    if not tot or not f:
        return None
    inc = float(tot["eaten"]) * float(tot["food_e"])
    if inc <= 0.0:
        return None
    dmg = float(tot["dmg"])

    def S(g: str, key: str, bins) -> float:
        return float(sum(f[g][key][i] for i in bins))

    oc, ow, ot, kt, ct = (f[g] for g in ("o_clean", "o_withk", "o_tri", "k_tri", "ctrl"))
    k_all = _div(S("k_tri", "a", LAG_ALL), kt["n"])
    k_mv = _div(S("k_tri", "a_awake", LAG_MOVE), kt["n_awake"])
    raw_all, raw_mv = S("o_clean", "a", LAG_ALL), S("o_clean", "a_awake", LAG_MOVE)
    return {"income": inc, "harm_share": dmg * float(tot["amt"]) / inc,
            "eaten_per_step": _div(float(tot["eaten"]), tot["pop_steps"]),
            "u": dmg * (raw_mv - oc["n_awake"] * (k_mv or 0.0)) / inc, "u_raw": dmg * raw_mv / inc,
            "u_all": dmg * (raw_all - oc["n"] * (k_all or 0.0)) / inc, "u_all_raw": dmg * raw_all / inc,
            "u_late": dmg * S("o_clean", "a", LAG_LATE) / inc,
            "u_withk": dmg * (S("o_withk", "a_awake", LAG_MOVE) - ow["n_awake"] * (k_mv or 0.0)) / inc,
            "withk_share": _div(S("o_withk", "a_awake", LAG_MOVE), raw_mv),
            "same_share": _div(oc["same"][1], raw_all), "awake_share": _div(oc["n_awake"], oc["n"]),
            "rehit_per_ep": _div(S("o_clean", "h", LAG_ALL), oc["n"]),
            "tri_o": _div(S("o_tri", "a", LAG_ALL), ot["n"]), "tri_k": k_all,
            "tri_o_mv": _div(S("o_tri", "a_awake", LAG_MOVE), ot["n_awake"]), "tri_k_mv": k_mv,
            "ctrl": _div(S("ctrl", "a", LAG_ALL), ct["n"]),
            "lag_share": [_div(oc["a"][i], raw_all) for i in LAG_ALL],
            "lag_u": [dmg * oc["a"][i] / inc for i in range(len(LAGS))]}


def ratios(b: dict) -> dict:
    e = b["ep"]
    out = {"ep_n": e["n"], "tri_n": len(b["tri"]), "loose_n": len(b["loose"])}
    for name in ("clean", "brain_hit", "old_retal", "retal", "with_k", "sep", "refight_re", "refight_late"):
        out[name] = _div(e[name], e["n"])
    out["old_retal_brain_share"] = _div(e["old_retal_brain"], e["old_retal"])
    out["recontact"] = _div(e["recontact"], e["n"])
    out["recontact_given_sep"] = _div(e["recontact"], e["sep"])
    out["tri_share"] = _div(len(b["tri"]), e["clean"])
    out["tri_share_all"] = _div(len(b["tri"]), e["n"])
    out["tri_alive_n"] = len(b["tri_alive"])
    td = b["tri_dead"]
    out["tri_dead"] = {"v": _div(td["v"], len(b["tri"])), "o": _div(td["o"], len(b["tri"])), "k": _div(td["k"], b["tri_re"]["k_n"])}
    out["d"], out["r_o"], out["r_k"] = {}, {}, {}
    for name in MAIN:
        v = event_d(b["tri"], SEL[name])
        out["d"][name], out["r_o"][name], out["r_k"][name] = v["d"], v["r_o"], v["r_k"]
    out["d"]["known"] = event_d([ev for ev in b["tri"] if ev[0]], SEL["any"])["d"]
    out["d"]["novel"] = event_d([ev for ev in b["tri"] if not ev[0]], SEL["any"])["d"]
    out["d"]["brain_hit"] = event_d([ev for ev in b["tri"] if ev[1]], SEL["any"])["d"]
    out["d"]["imp_hit"] = event_d([ev for ev in b["tri"] if not ev[1]], SEL["any"])["d"]
    lo = event_d(b["loose"], SEL["any"])
    out["d"]["loose"], out["r_o"]["loose"], out["r_k"]["loose"] = lo["d"], lo["r_o"], lo["r_k"]
    al = event_d(b["tri_alive"], SEL["any"])
    out["d"]["alive"], out["r_o"]["alive"], out["r_k"]["alive"] = al["d"], al["r_o"], al["r_k"]
    out["contam"] = _div(*b["contam"])
    out["ctrl_n"], out["ctrl_ret"], out["ctrl_fwd"] = b["ctrl"]["n"], _div(b["ctrl"]["ret"], b["ctrl"]["n"]), _div(b["ctrl"]["fwd"], b["ctrl"]["n"])
    out["near"] = {g: {str(d): _div(*v) for d, v in cell.items()} for g, cell in b["near"].items()}
    out["leave"] = {str(d): _sub(out["near"]["o_tri"][str(d)], out["near"]["k_tri"][str(d)]) for d in b["near"]["o_tri"]}
    out["leave_hit"] = {str(d): _sub(out["near"]["o_clean"][str(d)], out["near"]["ctrl"][str(d)]) for d in b["near"]["ctrl"]}
    geo = b["geo"]
    out["dist"] = {g: {str(d): _div(*v) for d, v in cell["d"].items()} for g, cell in geo.items()}
    out["nn"] = {g: _div(*cell["nn"]) for g, cell in geo.items()}
    out["nn_hit"] = {g: _div(*cell["nn_hit"]) for g, cell in geo.items()}
    ds = [str(d) for d in geo["o_tri"]["d"]]
    out["approach"] = {d: _sub(out["dist"]["o_tri"][d], out["dist"]["k_tri"][d]) for d in ds}        # 음 = o 쪽이 더 가깝다
    out["approach_hit"] = {d: _sub(out["dist"]["o_clean"][d], out["dist"]["ctrl"][d]) for d in ds}
    out["nn_d"] = _sub(out["nn"]["o_tri"], out["nn"]["k_tri"])
    out["nn_hit_d"] = _sub(out["nn_hit"]["o_tri"], out["nn_hit"]["k_tri"])
    out["tri_re"] = dict(b["tri_re"])
    rh, rc = b["reflex"]["hit"], b["reflex"]["ctrl"]
    out["reflex_hit"], out["reflex_ctrl"] = _div(rh[0], rh[1]), _div(rc[0], rc[1])
    out["reflex_n"] = {"hit": rh[1], "ctrl": rc[1], "hit_dead": rh[2], "ctrl_dead": rc[2]}
    out["reflex_d"] = _sub(out["reflex_hit"], out["reflex_ctrl"])
    out["persist"] = persist(b)
    return out


# ---------------------------------------------------------------- 고친 꼴의 서술값(t · 95% 구간 · p)
def _t_pdf(x: float, df: int) -> float:
    return math.exp(math.lgamma((df + 1) / 2) - math.lgamma(df / 2)) / math.sqrt(df * math.pi) * (1 + x * x / df) ** (-(df + 1) / 2)


def t_two_sided_p(t: float, df: int, n: int = 4000) -> float:
    """양쪽 p = 1 − 2 ∫₀^|t| pdf(Simpson). scipy 없이 표준 라이브러리로."""
    a = abs(float(t))
    if a == 0.0:
        return 1.0
    hgt = a / n
    s = _t_pdf(0.0, df) + _t_pdf(a, df) + sum((4 if i % 2 else 2) * _t_pdf(i * hgt, df) for i in range(1, n))
    return max(0.0, 1.0 - 2.0 * s * hgt / 3.0)


def t_crit(df: int, alpha: float = 0.05) -> float:
    lo, hi = 0.0, 200.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if t_two_sided_p(mid, df, 400) > alpha else (lo, mid)
    return (lo + hi) / 2


def with_t(v: dict) -> dict:
    """msd 결과에 t = 평균 ÷ (sd ÷ √n) · 95% 구간 · 양쪽 p를 붙인다(낱말은 안 바꾼다)."""
    n, sd = v.get("n", 0), v.get("sd", 0.0)
    if n < 2 or sd == 0.0:
        return v
    se = sd / math.sqrt(n)
    half = t_crit(n - 1) * se
    t = v["mean"] / se
    return {**v, "t": t, "ci95": [v["mean"] - half, v["mean"] + half], "p": t_two_sided_p(t, n - 1)}


def build_summary(segs: list) -> dict:
    out = {}
    for key in ("ep_n", "tri_n", "loose_n", "clean", "brain_hit", "old_retal", "old_retal_brain_share", "retal", "with_k",
                "sep", "recontact", "recontact_given_sep", "refight_re", "refight_late", "tri_share", "tri_share_all", "tri_alive_n",
                "contam", "ctrl_n",
                "ctrl_ret", "ctrl_fwd", "reflex_hit", "reflex_ctrl"):
        out[key] = ps.msd([sg.get(key) for sg in segs])
    for key in ("reflex_d", "nn_d", "nn_hit_d"):
        out[key] = with_t(ps.msd([sg.get(key) for sg in segs], True))
    for name in ("d", "leave", "leave_hit", "approach", "approach_hit"):
        ks = list(segs[0][name]) if segs else []
        out[name] = {k: with_t(ps.msd([sg[name].get(k) for sg in segs], True)) for k in ks}
    for name in ("r_o", "r_k", "reflex_n", "nn", "nn_hit", "tri_re", "tri_dead"):
        ks = list(segs[0][name]) if segs else []
        out[name] = {k: ps.msd([sg[name].get(k) for sg in segs]) for k in ks}
    for name in ("near", "dist"):
        out[name] = {g: {k: ps.msd([sg[name][g].get(k) for sg in segs]) for k in cell} for g, cell in (segs[0][name].items() if segs else ())}
    pp = [sg.get("persist") for sg in segs]
    if pp and all(pp):
        out["persist"] = {k: ([ps.msd([p_[k][i] for p_ in pp]) for i in range(len(v))] if isinstance(v, list)
                              else with_t(ps.msd([p_[k] for p_ in pp], k.startswith("u"))))
                          for k, v in pp[0].items()}
    return out


def pooled_perm(blocks: list, n_perm: int = N_PERM, seed: int = SEED) -> dict:
    """여섯 토막의 세 개체 일화를 모아 칸마다 순열 p. loose = 느슨한 겹(서술)."""
    tri = [ev for b in blocks for ev in b["tri"]]
    out = {name: perm_test(tri, SEL[name], n_perm, seed) for name in MAIN}
    out["loose"] = perm_test([ev for b in blocks for ev in b["loose"]], SEL["any"], n_perm, seed)
    out["alive"] = perm_test([ev for b in blocks for ev in b["tri_alive"]], SEL["any"], n_perm, seed)
    out["tri_re"] = {k: sum(b["tri_re"][k] for b in blocks) for k in (blocks[0]["tri_re"] if blocks else ())}
    return out


def _word3(v: dict, n_seg: int, pos: str, neg: str, none: str) -> str:
    if v.get("n", 0) < n_seg:
        return "셈 없음"
    if v.get("split"):
        return pos if v["mean"] > 0 else neg
    return none


def verdict(sm: dict, pooled: dict, n_seg: int, hit_match: float | None) -> dict:
    out = {"main": None, "reflex": None, "leave": None, "leave_hit": None, "notes": []}
    if hit_match is None:
        return {**out, "main": "해 없음(공격이 꺼진 세계)"}
    if not (HIT_MATCH[0] <= hit_match <= HIT_MATCH[1]):
        return {**out, "main": "도구 깨짐 — 해 짝을 못 되짚음"}
    pa, d = pooled["any"], sm["d"]["any"]
    if pa["n"] < MIN_TRI or pa["ret_o"] + pa["ret_k"] < MIN_RET:
        out["main"] = "셈 모자람"
    elif d.get("n", 0) < n_seg:
        out["main"] = "셈 없음"
    else:
        a_ok, b_ok = bool(d.get("split")), pa["p"] < P_MAX
        if a_ok and b_ok:
            out["main"] = "해친 상대를 가려서 더 친다" if d["mean"] > 0 else "해친 상대를 가려서 덜 친다"
        else:
            out["main"] = "해친 상대를 가려 치지 않는다 — 맞받아침 0.048은 자리와 공격 성향의 값이다"
            if a_ok != b_ok:
                out["notes"].append("바탕 하나만 넘음(" + ("㉮ 토막 여섯" if a_ok else "㉯ 순열") + ")")
        d_re, p_re = sm["d"]["re"], pooled["re"]
        if d_re.get("n", 0) >= n_seg and d_re.get("split") and p_re["p"] is not None and p_re["p"] < P_MAX:
            out["notes"].append("재회 때 가름 — 식별 감각이 없는 세계에서는 기준 밖(도구 · 자리 치우침부터 본다)")
        d_imp = sm["d"]["imp"]
        if d_imp.get("n", 0) >= n_seg and d_imp.get("split"):
            out["notes"].append("기회의 눈금이 어긋남 — 구경꾼 맞추기가 덜 됐다")
    out["reflex"] = _word3(sm["reflex_d"], n_seg, "맞으면 친다(반사가 있다)", "맞으면 움츠린다", "맞아도 공격 출력이 안 달라진다")
    first = str(min(int(k) for k in sm["leave"])) if sm.get("leave") else None
    if first is not None:
        out["leave"] = _word3(sm["leave"][first], n_seg, "해친 상대 곁에 가려 남는다", "해친 상대를 가려 떠난다", "가려 떠나지 않는다")
        out["leave_hit"] = _word3(sm["leave_hit"][first], n_seg, "맞으면 남는다", "맞으면 떠난다", "맞아도 안 떠난다")
    return out


# ---------------------------------------------------------------- 세계를 굴리며 센다
def measure(world, burn: int | None = None, seg: int = 5000, n_seg: int = 6, every: int = 10, near: float = NEAR,
            window: int = WINDOW, deltas=DELTAS, log=None, tap=None) -> dict:
    """tap = 곁 받개(aggressor.Who · respond.Resp) — 세계 배열을 읽기만 하고 이 함수의 결과에는 아무것도 안 보탠다.
    받개에 `step`이 있으면 스텝 끝마다 세계와 그 스텝의 해 묶음(없으면 None)을 넘긴다."""
    from kkumteul import kernels as k
    from kkumteul import stages as st
    from kkumteul.config import ACT_ATTACK

    cfg, s = world.cfg, world.s
    burn = int(cfg.max_age) if burn is None else int(burn)
    w, h = float(cfg.world_w), float(cfg.world_h)
    reach = 2.0 * float(cfg.agent_radius) + 0.5
    harm = bool(cfg.conflict_enabled) and not bool(getattr(cfg, "prey_enabled", False))
    imp_p = float(getattr(cfg, "norm_impulse", 0.0)) if harm else 0.0
    imp_len = int(getattr(cfg, "norm_impulse_len", 1)) if harm else 1
    seed = int(world.isp[st.I_SEED])
    start = int(world.step_no)
    t0 = time.time()
    rt = Retal(w, h, near=near, reach=reach, window=window, deltas=deltas, imp_len=imp_len)
    tot = {"hits": 0, "amt": 0.0, "pop_steps": 0}         # 끈질김의 분모(토막마다): 해 · 출력 합 · 산 개체-스텝
    eat0 = 0
    world.drain_events()
    idx = np.flatnonzero(s.alive)
    rt.snapshot(start, s.ids[idx], s.x[idx], s.y[idx], s.asleep[idx] <= 0.0)
    blocks, found, engine, lost = [], 0, 0, 0
    present = (int(k.DEATH_KILLED), int(k.DEATH_AGE))
    for i in range(burn + seg * n_seg):
        t = int(world.step_no)
        rt.counting = i >= burn
        if i == burn:
            eat0 = int(s.counters[k.C_EATEN])
        if tap is not None and i >= burn and (i - burn) % tap.bin == 0:
            live = np.flatnonzero(s.alive)
            tap.edge(t, s.ids[live], energy=s.energy[live], parent=s.parent[live])
        c0 = int(s.counters[k.C_ATTACKS]) if harm else 0
        hit = None
        if harm:
            idx0 = np.flatnonzero(s.alive)
            ids0 = s.ids[idx0].copy()
        world.step()
        _, dd = world.drain_events()
        idx = np.flatnonzero(s.alive)
        if harm:
            rt.acts(t, s.ids[idx], np.asarray(s.act[idx, ACT_ATTACK]) > 0.0)
            if tap is not None:
                tap.acts(t, s.ids[idx], np.asarray(s.act[idx, ACT_ATTACK]) > 0.0, np.asarray(s.touch[idx]) > 0.0)
            dc = int(s.counters[k.C_ATTACKS]) - c0
            if dc > 0:
                # 공격 때 있던 개체로 되짚는다(재회 도구와 같은 규칙 — 이 스텝에 태어난 개체는 빼고 맞아 죽었거나 늙어 죽은 개체는 넣는다)
                hidx, n_lost = re_.attack_time_slots(idx0, ids0, s.alive, s.ids, dd, present)
                ids = s.ids[hidx]
                brain = np.asarray(s.act[hidx, ACT_ATTACK]) > 0.0
                awake = np.asarray(s.asleep[hidx]) <= 0.0
                on = brain.copy()
                if imp_p > 0.0:
                    for q in np.flatnonzero(awake).tolist():
                        if not on[q] and st._impulse_on(seed, t, int(ids[q]), imp_len, imp_p):
                            on[q] = True
                hx, hy = np.asarray(s.x[hidx], dtype=np.float64), np.asarray(s.y[hidx], dtype=np.float64)
                pairs = hit_pairs(hx, hy, s.touch[hidx], on, w, h, reach, float(k.TOUCH_HIT))
                # 그 스텝의 공격 출력(엔진 규칙: 깨어 있고 충동 구간이면 max(출력, 1)) — 맞힌 개체만 채운다
                amt = np.asarray(s.act[hidx, ACT_ATTACK], dtype=np.float64).copy()
                for q in {ai for ai, _ in pairs}:
                    if amt[q] < 1.0 and awake[q] and (not brain[q] or (imp_p > 0.0 and st._impulse_on(
                            seed, t, int(ids[q]), imp_len, imp_p))):
                        amt[q] = 1.0
                rt.hits(t, ids, hx, hy, awake, on, brain, pairs, amt=amt)
                if tap is not None:
                    tap.hits(t, ids, pairs, brain, np.asarray(s.touch[hidx]) > 0.0, alive=np.asarray(s.alive[hidx]))
                    hit = {"ids": ids, "slots": hidx, "pairs": pairs, "brain": brain, "awake": awake, "on": on,
                           "touch": np.asarray(s.touch[hidx]), "x": hx, "y": hy, "amt": amt}
                if rt.counting:
                    tot["hits"] += len(pairs)
                    tot["amt"] += float(sum(amt[ai] for ai, _ in pairs))
                    found += len(pairs)
                    engine += dc
                    lost += n_lost
        if tap is not None:
            tap.close(t)
            if hasattr(tap, "step"):
                tap.step(t, world, hit)
        if rt.counting:
            tot["pop_steps"] += int(len(idx))
        done = i + 1
        if done % every == 0:
            rt.snapshot(int(world.step_no), s.ids[idx], np.asarray(s.x[idx], dtype=np.float64),
                        np.asarray(s.y[idx], dtype=np.float64), s.asleep[idx] <= 0.0)
        j = done - burn
        if j > 0 and j % seg == 0:
            blocks.append(rt.close_block())
            eat1 = int(s.counters[k.C_EATEN])
            blocks[-1]["tot"] = {**tot, "eaten": eat1 - eat0, "steps": seg, "dmg": float(cfg.attack_damage),
                                 "food_e": float(cfg.food_energy)}
            tot, eat0 = {"hits": 0, "amt": 0.0, "pop_steps": 0}, eat1
            if log is not None:
                b = blocks[-1]
                print(f"토막 {len(blocks)}/{n_seg}: 스텝 {world.step_no} · 일화 {b['ep']['n']} · 세 개체 일화 {len(b['tri'])}"
                      f" · {time.time() - t0:.0f}s", file=log, flush=True)
    if tap is not None:
        live = np.flatnonzero(s.alive)
        tap.edge(int(world.step_no), s.ids[live], energy=s.energy[live], parent=s.parent[live])
    return {"start_step": start, "end_step": int(world.step_no), "burn": burn, "seg": seg, "every": every, "window": window,
            "harm": harm, "hits_found": found, "hits_engine": engine, "dead_lost": lost,
            "hit_match": (found / engine if engine else None) if harm else None,
            "blocks": blocks, "segments": [ratios(b) for b in blocks], "t_total_s": time.time() - t0}


def _fmt(v: dict | None, nd: int = 4) -> str:
    if not v or v.get("mean") is None:
        return "—"
    s_ = f"{v['mean']:.{nd}f} ± {v.get('sd', 0.0):.{nd}f}"
    if "split" in v:
        s_ += f"({'가름' if v['split'] else '못 가름'}, {v['pos']}/{v['n']} 양"
        if "t" in v:
            s_ += f" · t {v['t']:+.2f} · 95% [{v['ci95'][0]:+.4f}, {v['ci95'][1]:+.4f}] · p {v['p']:.3f}"
        s_ += ")"
    return s_


def _pct(v: dict | None, nd: int = 2) -> str:
    if not v or v.get("mean") is None:
        return "—"
    return f"{100 * v['mean']:.{nd}f}% ± {100 * v.get('sd', 0.0):.{nd}f}%"


def print_summary(res: dict, sm: dict, pooled: dict, vd: dict, out=None) -> None:
    out = out or sys.stdout
    if not res.get("harm"):
        print(f"[맞받아침] {vd['main']}", file=out)
        return
    print(f"[해] 되짚기 비 {res['hit_match']}(엔진 {res['hits_engine']} · 되짚음 {res['hits_found']} · 못 찾은 죽은 개체 {res['dead_lost']})"
          f" · 토막당 일화 {_fmt(sm['ep_n'], 0)} · 깨끗한 몫 {_fmt(sm['clean'], 3)} · 뇌가 고른 해의 몫 {_fmt(sm['brain_hit'], 3)}"
          f" · 구경꾼이 있는 몫 {_fmt(sm['with_k'], 3)} · 세 개체 일화 {_fmt(sm['tri_n'], 0)}(깨끗한 일화의 {_fmt(sm['tri_share'], 3)} · 모든 일화의 {_fmt(sm['tri_share_all'], 3)})"
          f" · 셋 다 산 일화 {_fmt(sm['tri_alive_n'], 0)} · 창 안에 죽은 몫 v {_fmt(sm['tri_dead']['v'], 3)} · o {_fmt(sm['tri_dead']['o'], 3)}"
          f" · 구경꾼 {_fmt(sm['tri_dead']['k'], 3)}", file=out)
    print(f"[옛 꼴] 맞받아침(같은 스텝 포함) {_fmt(sm['old_retal'])} · 그 가운데 뇌가 고른 침 {_fmt(sm['old_retal_brain_share'], 3)}"
          f" · 새 꼴(1스텝 뒤부터) {_fmt(sm['retal'])} · 안 맞은 대조 짝의 같은 몫 {_fmt(sm['ctrl_ret'])}(대조 {_fmt(sm['ctrl_n'], 0)})", file=out)
    for name in (*MAIN, "known", "novel", "brain_hit", "imp_hit", "loose", "alive"):
        pp = pooled.get(name)
        tail = (f" · 순열 p {pp['p']:.4f}(v로 묶은 덧 p {pp['p_v']:.4f} · 잰 수 {pp['obs']:.0f} · 기대 {pp['exp']:.1f} · 일화 {pp['n']}"
                f" · 구경꾼 쪽 {pp['ret_k']})") if pp and pp.get("p") is not None else ""
        ro, rk = sm["r_o"].get(name), sm["r_k"].get(name)
        mid = f" · R_o {_fmt(ro)} · R_k {_fmt(rk)}" if ro else ""
        print(f"[D {name}] {_fmt(sm['d'][name])}{mid}{tail}", file=out)
    print(f"[다시 맞붙음] 곁을 떠난 몫 {_fmt(sm['sep'], 3)} · 떠난 뒤 다시 닿은 몫 {_fmt(sm['recontact'])}(떠난 것 가운데"
          f" {_fmt(sm['recontact_given_sep'])}) · 떠난 뒤 다시 친 몫 {_fmt(sm['refight_re'])} · 10스텝 넘어 다시 친 몫 {_fmt(sm['refight_late'])}"
          f" · 구경꾼 오염 {_fmt(sm['contam'])}", file=out)
    print(f"[반사] 맞은 개체 {_fmt(sm['reflex_hit'])} · 겨눠졌으나 안 맞은 개체 {_fmt(sm['reflex_ctrl'])} · Δ_반사 {_fmt(sm['reflex_d'])}"
          f" · 수 " + " · ".join(f"{k_}: {_fmt(v, 0)}" for k_, v in sm["reflex_n"].items()), file=out)
    for name, label in (("leave", "L"), ("leave_hit", "L_맞음")):
        print(f"[떠나기 {label}] " + " · ".join(f"{d}: {_fmt(v)}" for d, v in sm[name].items()), file=out)
    print(f"[재회 쪽 셈(여섯 토막 합)] {pooled.get('tri_re')} · 재회 때 맞받아침 o 쪽 {pooled['re']['ret_o']} · 구경꾼 쪽 {pooled['re']['ret_k']}", file=out)
    print(f"[자리] 맞은 스텝에 v의 가장 가까운 닿는 이웃인 몫 o {_fmt(sm['nn_hit']['o_tri'], 3)} · k {_fmt(sm['nn_hit']['k_tri'], 3)} · 차 {_fmt(sm['nn_hit_d'])}"
          f" / 그 뒤 스냅숏 몫 o {_fmt(sm['nn']['o_tri'])} · k {_fmt(sm['nn']['k_tri'])} · 차 {_fmt(sm['nn_d'])}", file=out)
    for name, label in (("approach", "거리(v, o) − 거리(v, k)"), ("approach_hit", "거리: 맞은 짝 − 안 맞은 대조 짝")):
        print(f"[{label}] " + " · ".join(f"{d}: {_fmt(v, 3)}" for d, v in sm[name].items()), file=out)
    print("[거리] " + " / ".join(f"{g} " + " · ".join(f"{d}: {_fmt(v, 2)}" for d, v in cell.items()) for g, cell in sm["dist"].items()), file=out)
    print("[곁인 몫] " + " / ".join(f"{g} " + " · ".join(f"{d}: {_fmt(v, 3)}" for d, v in cell.items()) for g, cell in sm["near"].items()), file=out)
    p = sm.get("persist")
    if p:
        print(f"[끈질김] U(3 ~ 50스텝 · 깬 v) {_pct(p['u'])} · U_모두(1 ~ 50) {_pct(p['u_all'])} · 구경꾼 값을 안 뺀 꼴 {_pct(p['u_raw'])} ·"
              f" {_pct(p['u_all_raw'])} · 51스텝 뒤 {_pct(p['u_late'])} · 해 전체 {_pct(p['harm_share'])} · 일화당 다시 침 {_fmt(p['rehit_per_ep'], 2)}"
              f" · 같은 충동 구간의 몫 {_fmt(p['same_share'], 3)} · 깬 v의 몫 {_fmt(p['awake_share'], 3)}"
              f" · 구경꾼이 있던 일화: U {_pct(p['u_withk'])}(몫 {_fmt(p['withk_share'], 3)})"
              f" · 세 개체 일화 짝당 출력 o {_fmt(p['tri_o'], 3)} 대 k {_fmt(p['tri_k'], 3)} · 대조 짝 {_fmt(p['ctrl'], 3)}"
              f" · 늦음 칸의 몫(1 · 2 · 3 · 4 · 5 ~ 10 · 11 ~ 50) " + " · ".join(_fmt(v, 3) for v in p["lag_share"]), file=out)
    print(f"[낱말] 맞받아침: {vd['main']} · 반사: {vd['reflex']} · 떠나기: {vd['leave']} / {vd['leave_hit']}"
          + (f" · 덧: {' / '.join(vd['notes'])}" if vd["notes"] else ""), file=out)


def apply_sets(world, sets) -> dict:
    """`키=값` 목록으로 세계의 설정을 덮어쓴다(배열 크기를 안 바꾸는 설정만 — World.set_config). 덮어쓴 값을 돌려준다."""
    from kkumteul.config import Config

    d, over = world.cfg.to_dict(), {}
    for kv in sets or ():
        key, eq, val = kv.partition("=")
        if not eq or key not in d:
            raise ValueError(f"모르는 설정이거나 `키=값` 꼴이 아니다: {kv}")
        old = d[key]
        if isinstance(old, bool):
            if val.lower() not in ("true", "false", "1", "0"):
                raise ValueError(f"{key}는 true · false로 준다: {val}")
            over[key] = val.lower() in ("true", "1")
        elif isinstance(old, (int, float, str)):
            over[key] = type(old)(val)
        else:
            raise ValueError(f"{key}는 이 인자로 못 바꾼다({type(old).__name__})")
    if over:
        world.set_config(Config.from_dict({**d, **over}))
    return over


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--burn", type=int, default=None, help="예열 스텝(기본 = 최대 수명)")
    ap.add_argument("--seg", type=int, default=5000)
    ap.add_argument("--segs", type=int, default=6)
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--set", action="append", default=[], metavar="키=값", help="저장된 설정을 덮어쓴다(여러 번)")
    ap.add_argument("--who", type=Path, help="개체별 공격성 진단(aggressor)의 json — 곁 받개를 단다")
    ap.add_argument("--resp", type=Path, help="맞섬 · 떠남 · 참음 세기(respond)의 npz — 곁 받개를 단다(--who와 같이 못 쓴다)")
    a = ap.parse_args(argv)
    if a.who and a.resp:
        ap.error("--who와 --resp는 같이 못 쓴다(곁 받개는 하나)")
    from kkumteul import checkpoint as ckpt

    world, _ = ckpt.load(a.ckpt)                          # 저장된 설정 · 씨앗 그대로
    over = apply_sets(world, a.set)                       # --set이 없으면 아무것도 안 건드린다
    tap = None
    if a.who:
        import aggressor as ag
        tap = ag.Who(seg=a.seg, imp_len=int(getattr(world.cfg, "norm_impulse_len", 1)))
    elif a.resp:
        import respond as rp
        tap = rp.Resp(float(world.cfg.world_w), float(world.cfg.world_h), 2.0 * float(world.cfg.agent_radius) + 0.5,
                      seg=a.seg, n_seg=a.segs, burn=int(world.cfg.max_age) if a.burn is None else a.burn, every=a.every)
    res = measure(world, a.burn, a.seg, a.segs, a.every, log=sys.stderr, tap=tap)
    sm = build_summary(res["segments"])
    pooled = pooled_perm(res["blocks"])
    vd = verdict(sm, pooled, a.segs, res["hit_match"] if res["harm"] else None)
    if res["harm"] and res["hit_match"] is None:
        vd["main"] = "셈 없음"                            # 공격은 켜졌는데 세는 창에 맞힘이 0
    out = {"ckpt": a.ckpt.name, "args": {k_: (str(v) if isinstance(v, Path) else v) for k_, v in vars(a).items()},
           "set": over, **res, "summary": sm, "pooled": pooled, "verdict": vd}
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    print_summary(res, sm, pooled, vd)
    if a.resp:
        a.resp.parent.mkdir(parents=True, exist_ok=True)
        tap.dump(a.resp)
        print(f"[받개] 줄 {len(tap.rows)} · 토막마다 " + " / ".join(
            f"{n} {tap.counts[:, i].tolist()}" for i, n in enumerate(rp.COUNTS)), file=sys.stderr)
    if a.who:
        wd = {"ckpt": a.ckpt.name, "set": over, "start_step": res["start_step"], "end_step": res["end_step"],
              "burn": res["burn"], "hits_found": res["hits_found"], "hit_match": res["hit_match"], **ag.summarize(tap)}
        a.who.parent.mkdir(parents=True, exist_ok=True)
        a.who.write_text(json.dumps(wd, indent=1, ensure_ascii=False, default=float))
        tap.dump(a.who.with_suffix(".npz"))
        ag.print_who(wd, a.ckpt.name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
