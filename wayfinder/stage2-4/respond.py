"""빼앗긴 쪽은 무엇을 하는가 — 맞섬 · 떠남 · 참음 세기(재는 도구 — 엔진을 안 고친다). 기준은 develop 기록
"차례 4 — 빼앗긴 쪽은 무엇을 하는가" 절과 그 끝의 "insight 검토 덧"(덧이 본문보다 앞선다).

    PYTHONPATH=. python wayfinder/stage2-4/retaliation.py <체크포인트.npz> --json <되갚기 json> --resp <이 도구의 npz>
    PYTHONPATH=. python wayfinder/stage2-4/respond.py read <주 npz> <주 되갚기 json> [<되풀이 npz> <되풀이 되갚기 json>] --json <파일>

되갚기 도구(retaliation.measure)의 곁 받개 `Resp`로 붙는다 — 세계에 아무것도 안 쓰고 되갚기 도구의 옛 칸도 안 건드린다
(시험이 결과 · 상태 해시로 지킨다).

낱말
    일화         o가 v를 침 · 앞선 window(1,000)스텝에 서로 친 적 없음(되갚기 도구의 깨끗한 일화) · v가 깨어 있고 앞선
                 soon(10)스텝에 누구에게도 안 맞음. 한 스텝에 v가 둘에게 맞으면 먼저 나온 짝 하나만 연다(multi에 수).
    대조 짝      같은 스텝에 깨어 있고 공격을 안 걸었고 닿는 이웃이 있는 개체 a와, a의 가장 가까운 닿는 이웃 u — u는 깨어
                 있고 그 스텝과 앞선 soon스텝에 안 맞았고 a와 u가 앞선 window스텝에 서로 친 적 없다. 일화마다 후보를 도구
                 난수 차례로 tries(20)번까지 훑어 처음 맞는 짝 하나(그 일화의 o · v는 뺀다). 줄에서는 u = v 자리 · a = o 자리.
    친 꼴        충동만의 침(뇌의 공격 출력 ≤ 0 — 제비뽑기 쪽 · 주 값) · 뇌가 고른 침.
    반응         맞은 뒤 1 ~ span(100)스텝 · 차례대로 하나: 맞섬(v가 뇌가 고른 공격으로 o를 맞힘) → v 죽음 → o 죽음 →
                 v 떠남(둘 다 살아 span스텝째 거리 > near(16)이고 v가 더 옮김) → o 떠남(o가 더 옮김) → 참음.
    F · N        F = 맞은 스텝 끝에 v에게서 거리 16(주) · 32 · 48 안의 들지 않은 먹이 알 수 · N = o에게서 거리 16 안의
                 다른 산 개체 수(v는 뺀다). 칸은 그 세계 · 그 친 꼴 일화의 가운데값 이하 = 낮음 · 초과 = 높음.
    고르는 v     맞은 스텝 앞 look(250)스텝에 공격 출력이 한 번이라도 0 위였던 v(대조 u도 같은 규칙).
    토막         되갚기 도구가 그 일화를 닫아 세는 토막(일화를 연 때부터 window스텝 뒤의 스냅숏) — 수를 그 json과 맞댄다.

열 36개 중 뒤 넷(grp · kin · age_v · age_o)은 차례 10에서 덧붙였다 — 앞 32개의 값 · 순서는 그대로이고, 옛 npz(32열)도 읽는다.
    grp = 손 규칙 도구(flee.py)가 준 v의 무리(없으면 −1) · kin = v–o 친족 분류(엔진 `_kin_class`와 같은 규칙) · age_v · age_o =
    맞은 스텝 끝의 나이(엔진의 `s.age`).

한계: 식별 감각이 없는 세계 · 칸은 무작위 배정이 아니다 · 자리 · 잠 · 출력은 스텝 끝 값 · 창 100스텝 하나 · 문턱은 손으로 정함.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from collections import deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase_sync as ps  # noqa: E402
import retaliation as rt_  # noqa: E402

SPAN, LOOK, TRIES = 100, 250, 20
RADII = (16.0, 32.0, 48.0)
SEED = 20261132                     # 도구의 제 난수(대조 뽑기) — 세계 난수와 무관
NEVER = -(1 << 60)
K_IMP, K_BRAIN, K_CTRL = 0, 1, 2
COLS_OLD = ("blk", "t0", "kind", "ekind", "has_c", "multi", "v", "o", "f16", "f32", "f48", "n16", "d0", "e_v", "e_o", "amt0",
            "v_ch", "o_ch", "dead_v", "dead_o", "ret_b", "ret_i", "v_any", "fwd_n", "fwd_last", "fwd_amt", "o_other",
            "meal_v", "meal_o", "d_end", "mv_v", "mv_o")                      # r1까지의 줄 — 값 · 순서를 바꾸지 않는다
COLS_NEW = ("grp", "kin", "age_v", "age_o")   # 뒤에 덧붙인 열: 무리(손 규칙 도구가 줌 · 없으면 -1) · v–o 친족 분류(0 남 · 1 o가 v의 부모 ·
#                                               2 그 밖의 친족 · 모르면 -1) · 맞은 스텝 끝의 v · o 나이(모르면 nan)
COLS = COLS_OLD + COLS_NEW
C = {name: i for i, name in enumerate(COLS)}
COUNTS = ("new", "clean", "awake", "quiet", "rows", "ctrl")
RESP = ("맞섬", "v 죽음", "o 죽음", "v 떠남", "o 떠남", "참음")
R_FIGHT, R_DEAD_V, R_DEAD_O, R_LEAVE_V, R_LEAVE_O, R_STAY = range(6)
D_MIN, G_MIN = 0.01, 0.02           # 반응 · 갈림의 문턱(develop 기록)
MIN_EP, MIN_CELL = 600, 150         # "셈 모자람" 문턱: 토막당 일화 · 칸마다 일화(토막 평균으로 본다)
SELS = (("imp", (K_IMP,), "충동만의 침으로 연 일화(주)"), ("all", (K_IMP, K_BRAIN), "합친 꼴"),
        ("brain", (K_BRAIN,), "뇌가 고른 침으로 연 일화"))
W_FIGHT, W_LEAVE, W_BOTH = "맞선다", "떠난다", "맞서고 떠난다"
W_STAY = "참는다 — 맞은 것이 100스텝 안의 맞섬 · 떠남을 안 바꾼다"
G_BOTH, G_LEAVE = "떠날 곳이 있으면 떠나고 없으면 맞선다", "떠날 곳이 있으면 떠난다(맞섬은 안 갈린다)"
G_FIGHT, G_REV, G_FLAT = "떠날 곳이 없으면 맞선다(떠남은 안 갈린다)", "거꾸로 갈린다", "떠날 곳을 따라 안 갈린다"
W_FEW, W_VOID = "셈 모자람", "셈 없음"


def _tor(d, size: float):
    d = np.abs(d)
    return np.minimum(d, size - d)


class Row:
    __slots__ = ("t0", "blk", "kind", "ekind", "has_c", "multi", "v", "o", "sv", "so", "xv", "yv", "xo", "yo", "f", "n16",
                 "d0", "e_v", "e_o", "amt0", "v_ch", "o_ch", "dead_v", "dead_o", "ret_b", "ret_i", "v_any", "fwd_n",
                 "fwd_last", "fwd_amt", "o_other", "meal_v", "meal_o", "d_end", "mv_v", "mv_o", "grp", "kin", "age_v", "age_o")

    def flat(self) -> list:
        return [self.blk, self.t0, self.kind, self.ekind, self.has_c, self.multi, self.v, self.o, *self.f, self.n16, self.d0,
                self.e_v, self.e_o, self.amt0, self.v_ch, self.o_ch, self.dead_v, self.dead_o, self.ret_b, self.ret_i,
                self.v_any, self.fwd_n, self.fwd_last, self.fwd_amt, self.o_other, self.meal_v, self.meal_o, self.d_end,
                self.mv_v, self.mv_o, self.grp, self.kin, self.age_v, self.age_o]


def kin_class(parent, ids, i: int, j: int) -> int:
    """i가 본 j의 친족 분류 — 엔진 `kernels._kin_class`와 같은 규칙(0 남 · 1 j가 i의 부모 · 2 그 밖의 친족)."""
    if parent[i] == ids[j]:
        return 1
    if parent[j] == ids[i] or (parent[i] >= 0 and parent[i] == parent[j]):
        return 2
    return 0


class Resp:
    """받개: 새 깨끗한 일화와 그 대조 짝을 열어 span스텝 동안 따라간다. 세계 배열을 읽기만 한다."""

    def __init__(self, w: float, h: float, reach: float = 2.5, seg: int = 5000, n_seg: int = 6, burn: int = 3000,
                 every: int = 10, window: int = rt_.WINDOW, horizon: int | None = None, soon: int = rt_.SOON,
                 span: int = SPAN, near: float = rt_.NEAR, look: int = LOOK, tries: int = TRIES, seed: int = SEED,
                 group_of=None):
        self.group_of = group_of                          # 개체 번호 → 무리(손 규칙 도구가 쥔다). 없으면 열 grp는 −1
        self.w, self.h, self.reach, self.near = float(w), float(h), float(reach), float(near)
        self.seg, self.n_seg, self.burn, self.every = int(seg), int(n_seg), int(burn), int(every)
        self.window, self.soon, self.span, self.look, self.tries = int(window), int(soon), int(span), int(look), int(tries)
        hz = max(self.window, max(rt_.DELTAS)) if horizon is None else int(horizon)
        self.hz = -(-hz // self.every) * self.every       # 되갚기 도구가 일화를 닫는 스냅숏까지의 스텝(스냅숏 눈금으로 올림)
        if self.span >= self.hz:
            raise ValueError("따라가는 창은 되갚기 도구의 창보다 짧아야 한다")
        self.bin = self.seg                               # measure가 토막 처음마다 edge를 부른다
        self.rng = np.random.default_rng(seed)
        self.start: int | None = None
        self.edges: list = []
        self.last_hit: dict[tuple, int] = {}              # (가해, 피해) → 마지막으로 친 스텝
        self.hit_any: dict[int, int] = {}                 # 번호 → 마지막으로 (누구에게든) 맞은 스텝
        self.last_on: dict[int, int] = {}                 # 번호 → 마지막으로 공격 출력을 켠 스텝
        self._on_now: list = []
        self.open: deque = deque()
        self.as_v: dict[int, list] = {}
        self.as_o: dict[int, list] = {}
        self.rows: list = []
        self.counts = np.zeros((self.n_seg, len(COUNTS)), dtype=np.int64)

    # ---- measure가 부르는 쪽(Who와 같은 꼴 — step만 새것) ----
    def edge(self, t: int, ids, energy=None, parent=None) -> None:
        self.edges.append(int(t))

    def acts(self, t: int, ids, on, touch) -> None:
        self._on_now = np.asarray(ids, dtype=np.int64)[np.asarray(on, bool)].tolist()   # 이 스텝의 것은 step 끝에 적는다

    def hits(self, t: int, ids, pairs: list, brain, touch, alive=None) -> None:
        pass

    def close(self, t: int) -> None:
        pass

    def _fresh(self, a: int, b: int, t: int) -> bool:
        return t - self.last_hit.get((a, b), NEVER) > self.window

    def block_of(self, t: int) -> int:
        """되갚기 도구가 스텝 t에 연 일화를 닫아 세는 토막(안 세면 −1)."""
        done = ((t - self.start) // self.every + 1) * self.every + self.hz
        j = done - self.burn
        if j <= 0:
            return -1
        b = (j - 1) // self.seg
        return b if b < self.n_seg else -1

    def step(self, t: int, world, hit: dict | None) -> None:
        """스텝 t의 끝 — hit = 그 스텝의 해 묶음(ids · slots · pairs · brain · awake · on · touch · x · y · amt) 또는 None."""
        t, s = int(t), world.s
        if self.start is None:
            self.start = t
        if hit is not None and hit["pairs"]:
            self._hits(t, s, hit)
        if self.open:
            alive, ids, ate = s.alive, s.ids, s.ate
            for r in self.open:
                lag = t - r.t0
                if r.dead_v < 0 and not (alive[r.sv] and ids[r.sv] == r.v):
                    r.dead_v = lag
                if r.dead_o < 0 and not (alive[r.so] and ids[r.so] == r.o):
                    r.dead_o = lag
                if lag >= 1:
                    r.meal_v += int(r.dead_v < 0 and ate[r.sv] > 0.0)
                    r.meal_o += int(r.dead_o < 0 and ate[r.so] > 0.0)
            while self.open and t - self.open[0].t0 >= self.span:
                self._close(self.open.popleft(), s)
        for i in self._on_now:
            self.last_on[i] = t
        self._on_now = []
        if (t - self.start) % 100 == 99:
            self.last_hit = {k: v for k, v in self.last_hit.items() if t - v <= self.window + 1}
            self.hit_any = {k: v for k, v in self.hit_any.items() if t - v <= self.window + 1}
            self.last_on = {k: v for k, v in self.last_on.items() if t - v <= self.look + 1}

    def _hits(self, t: int, s, hit: dict) -> None:
        ids, pairs, brain, amt = hit["ids"], hit["pairs"], hit["brain"], hit["amt"]
        for ai, vi in pairs:                              # 1) 열린 줄에 이 스텝의 해를 적는다(늦음 1 ~ span)
            a, b, br = int(ids[ai]), int(ids[vi]), bool(brain[ai])
            for r in self.as_o.get(a, ()):                # r의 o(= a)가 쳤다
                if b == r.v:
                    r.fwd_n += 1
                    r.fwd_last = t - r.t0
                    r.fwd_amt += float(amt[ai])
                else:
                    r.o_other += 1
            for r in self.as_v.get(a, ()):                # r의 v(= a)가 쳤다
                r.v_any += int(br)
                if b == r.o:
                    if not br:
                        r.ret_i += 1
                    elif r.ret_b < 0:
                        r.ret_b = t - r.t0
        awake = hit["awake"]
        b = self.block_of(t)
        n_hit: dict[int, int] = {}
        for _, vi in pairs:
            n_hit[vi] = n_hit.get(vi, 0) + 1
        new, taken = [], set()
        for ai, vi in pairs:                              # 2) 새 일화 — 이 스텝의 해를 적기 전의 내력으로 본다
            o, v = int(ids[ai]), int(ids[vi])
            if o == v or not self._fresh(o, v, t):
                continue
            clean = self._fresh(v, o, t)
            wake = clean and bool(awake[vi])
            quiet = wake and t - self.hit_any.get(v, NEVER) > self.soon
            if b >= 0:
                self.counts[b, :4] += (1, int(clean), int(wake), int(quiet))
            if quiet and b >= 0 and vi not in taken:
                taken.add(vi)
                new.append((ai, vi))
        if new:
            self._open_all(t, b, s, hit, new, n_hit)
        for ai, vi in pairs:
            a, v = int(ids[ai]), int(ids[vi])
            if a != v:
                self.last_hit[(a, v)] = t
                self.hit_any[v] = t

    def _open_all(self, t: int, b: int, s, hit: dict, new: list, n_hit: dict) -> None:
        ids, x, y, awake, on = hit["ids"], hit["x"], hit["y"], hit["awake"], hit["on"]
        fm = np.asarray(s.f_alive, bool) & (np.asarray(s.f_holder) < 0)
        food = (np.asarray(s.fx, dtype=np.float64)[fm], np.asarray(s.fy, dtype=np.float64)[fm])
        live = np.flatnonzero(s.alive)
        pop = (live, np.asarray(s.x, dtype=np.float64)[live], np.asarray(s.y, dtype=np.float64)[live])
        cand = np.flatnonzero(np.asarray(awake, bool) & ~np.asarray(on, bool) & (np.asarray(hit["touch"]) > 0.0))
        for ai, vi in new:
            ep = self._open(t, b, K_BRAIN if brain_of(hit, ai) else K_IMP, None, s, hit, vi, ai, food, pop)
            ep.multi, ep.amt0 = n_hit[vi], float(hit["amt"][ai])
            self.counts[b, 4] += 1
            for q in self.rng.permutation(len(cand))[: self.tries].tolist():
                a = int(cand[q])
                if a == vi or a == ai:
                    continue
                u = rt_.nearest_touching(x, y, a, self.w, self.h, self.reach)
                if u < 0 or u == ai or u in n_hit or not awake[u]:
                    continue
                ia, iu = int(ids[a]), int(ids[u])
                if t - self.hit_any.get(iu, NEVER) <= self.soon or not (self._fresh(ia, iu, t) and self._fresh(iu, ia, t)):
                    continue
                self._open(t, b, K_CTRL, ep.kind, s, hit, u, a, food, pop)
                ep.has_c = 1
                self.counts[b, 5] += 1
                break

    def _open(self, t: int, b: int, kind: int, ekind, s, hit: dict, vi: int, oi: int, food, pop) -> Row:
        ids, x, y, slots = hit["ids"], hit["x"], hit["y"], hit["slots"]
        r = Row()
        r.t0, r.blk, r.kind, r.ekind, r.has_c, r.multi = t, b, kind, kind if ekind is None else ekind, 0, 0
        r.v, r.o, r.sv, r.so = int(ids[vi]), int(ids[oi]), int(slots[vi]), int(slots[oi])
        r.xv, r.yv, r.xo, r.yo = float(x[vi]), float(y[vi]), float(x[oi]), float(y[oi])
        d2 = _tor(food[0] - r.xv, self.w) ** 2 + _tor(food[1] - r.yv, self.h) ** 2
        r.f = [int((d2 <= rad * rad).sum()) for rad in RADII]
        live, lx, ly = pop
        m = (_tor(lx - r.xo, self.w) ** 2 + _tor(ly - r.yo, self.h) ** 2 <= self.near * self.near)
        r.n16 = int((m & (live != r.so) & (live != r.sv)).sum())
        r.d0 = math.hypot(float(_tor(r.xv - r.xo, self.w)), float(_tor(r.yv - r.yo, self.h)))
        r.e_v, r.e_o, r.amt0 = float(s.energy[r.sv]), float(s.energy[r.so]), 0.0
        r.v_ch = int(self.last_on.get(r.v, NEVER) >= t - self.look)
        r.o_ch = int(self.last_on.get(r.o, NEVER) >= t - self.look)
        r.dead_v = r.dead_o = r.ret_b = -1
        r.ret_i = r.v_any = r.fwd_n = r.fwd_last = r.o_other = r.meal_v = r.meal_o = 0
        r.fwd_amt, r.d_end, r.mv_v, r.mv_o = 0.0, math.nan, math.nan, math.nan
        r.grp = -1 if self.group_of is None else int(self.group_of(r.v))
        parent, age = getattr(s, "parent", None), getattr(s, "age", None)
        r.kin = -1 if parent is None else kin_class(parent, s.ids, r.sv, r.so)
        r.age_v, r.age_o = (math.nan, math.nan) if age is None else (float(age[r.sv]), float(age[r.so]))
        self.open.append(r)
        self.as_v.setdefault(r.v, []).append(r)
        self.as_o.setdefault(r.o, []).append(r)
        return r

    def _close(self, r: Row, s) -> None:
        for book, key in ((self.as_v, r.v), (self.as_o, r.o)):
            lst = book[key]
            lst.remove(r)
            if not lst:
                del book[key]
        pv = (float(s.x[r.sv]), float(s.y[r.sv])) if r.dead_v < 0 else None
        po = (float(s.x[r.so]), float(s.y[r.so])) if r.dead_o < 0 else None
        if pv:
            r.mv_v = math.hypot(float(_tor(pv[0] - r.xv, self.w)), float(_tor(pv[1] - r.yv, self.h)))
        if po:
            r.mv_o = math.hypot(float(_tor(po[0] - r.xo, self.w)), float(_tor(po[1] - r.yo, self.h)))
        if pv and po:
            r.d_end = math.hypot(float(_tor(pv[0] - po[0], self.w)), float(_tor(pv[1] - po[1], self.h)))
        self.rows.append(r.flat())

    def table(self) -> np.ndarray:
        return np.asarray(self.rows, dtype=np.float64).reshape(len(self.rows), len(COLS))

    def arrays(self) -> dict:
        return dict(table=self.table(), cols=np.array(COLS), counts=self.counts, count_cols=np.array(COUNTS),
                    start=self.start if self.start is not None else -1, burn=self.burn, seg=self.seg,
                    n_seg=self.n_seg, every=self.every, span=self.span, near=self.near, look=self.look,
                    edges=np.asarray(self.edges, dtype=np.int64))

    def dump(self, path: Path) -> None:
        np.savez_compressed(path, **self.arrays())


def brain_of(hit: dict, ai: int) -> bool:
    return bool(hit["brain"][ai])


# ---------------------------------------------------------------- 줄 → 반응 · 값
def classify(tab: np.ndarray, near: float = rt_.NEAR) -> np.ndarray:
    """줄마다 반응 하나(차례: 맞섬 → v 죽음 → o 죽음 → v 떠남 → o 떠남 → 참음)."""
    col = lambda n: tab[:, C[n]]  # noqa: E731
    out = np.full(len(tab), R_STAY, dtype=np.int64)
    far = (col("dead_v") < 0) & (col("dead_o") < 0) & (col("d_end") > near)
    v_more = col("mv_v") > col("mv_o")
    out[far & ~v_more] = R_LEAVE_O
    out[far & v_more] = R_LEAVE_V
    out[col("dead_o") >= 0] = R_DEAD_O
    out[col("dead_v") >= 0] = R_DEAD_V
    out[col("ret_b") >= 1] = R_FIGHT
    return out


def _m(v, split: bool = True) -> dict:
    return rt_.with_t(ps.msd(v, split))


def _shares(resp: np.ndarray):
    return None if len(resp) == 0 else np.bincount(resp, minlength=len(RESP)) / len(resp)


def _by_block(blk, n_seg: int, ep, ct, fn) -> list:
    """토막마다 fn(일화 줄의 가림) − fn(대조 줄의 가림). 어느 쪽이 비면 None."""
    out = []
    for b in range(n_seg):
        e, c = ep & (blk == b), ct & (blk == b)
        out.append(None if not e.any() or not c.any() else fn(e) - fn(c))
    return out


def _delta(tab, resp, n_seg: int, ep, ct) -> dict:
    """반응마다 Δ = 일화의 몫 − 대조의 몫(토막 평균 ± sd · t)."""
    d = _by_block(tab[:, C["blk"]], n_seg, ep, ct, lambda m: _shares(resp[m]))
    return {name: _m([None if x is None else float(x[i]) for x in d]) for i, name in enumerate(RESP)}


def _cells(tab, resp, n_seg: int, ep, ct, key: str) -> dict:
    """key 값의 가운데값(일화)으로 낮음 · 높음 칸을 갈라 칸마다 Δ와, 갈림 G_떠남(높음 − 낮음) · G_맞섬(낮음 − 높음)."""
    val, blk = tab[:, C[key]], tab[:, C["blk"]]
    if not ep.any():
        return {"thr": None}
    thr = float(np.median(val[ep]))
    lo, hi = val <= thr, val > thr
    out = {"thr": thr, "n_low": ps.msd([int((ep & lo & (blk == b)).sum()) for b in range(n_seg)]),
           "n_high": ps.msd([int((ep & hi & (blk == b)).sum()) for b in range(n_seg)])}
    dl = _by_block(blk, n_seg, ep & lo, ct & lo, lambda m: _shares(resp[m]))
    dh = _by_block(blk, n_seg, ep & hi, ct & hi, lambda m: _shares(resp[m]))
    for name, i in (("fight", R_FIGHT), ("leave", R_LEAVE_V)):
        out[f"{name}_low"] = _m([None if x is None else float(x[i]) for x in dl])
        out[f"{name}_high"] = _m([None if x is None else float(x[i]) for x in dh])
    both = [(a, b_) for a, b_ in zip(dl, dh)]
    out["g_leave"] = _m([None if a is None or b_ is None else float(b_[R_LEAVE_V] - a[R_LEAVE_V]) for a, b_ in both])
    out["g_fight"] = _m([None if a is None or b_ is None else float(a[R_FIGHT] - b_[R_FIGHT]) for a, b_ in both])
    for tag, cell in (("low", lo), ("high", hi)):         # o가 v 아닌 개체를 맞힌 몫(일화 − 대조)
        out[f"other_{tag}"] = _m(_by_block(blk, n_seg, ep & cell, ct & cell,
                                           lambda m: float((tab[m, C["o_other"]] > 0).mean())))
    return out


def _move(tab, n_seg: int, ep, ct) -> dict:
    """v · o가 옮긴 거리(맞은 스텝 끝 자리 → span스텝째 끝 자리 · 그때 산 개체만)의 일화 / 대조 평균과 토막마다의 차."""
    blk, out = tab[:, C["blk"]], {}
    for n in ("mv_v", "mv_o"):
        val = tab[:, C[n]]
        ok = np.isfinite(val)
        mean = lambda m, val=val, ok=ok: float(val[m & ok].mean()) if (m & ok).any() else None  # noqa: E731
        d = []
        for b in range(n_seg):
            e, c = mean(ep & (blk == b)), mean(ct & (blk == b))
            d.append(None if e is None or c is None else e - c)
        out[n] = {"ep": mean(ep), "ct": mean(ct), "d": _m(d)}
    return out


def sel_stats(tab: np.ndarray, resp: np.ndarray, n_seg: int, eks, dmg: float) -> dict:
    kind, blk = tab[:, C["kind"]], tab[:, C["blk"]]
    pick = np.isin(tab[:, C["ekind"]], eks)
    ep, ct = pick & (kind < K_CTRL), pick & (kind == K_CTRL)
    col = lambda n: tab[:, C[n]]  # noqa: E731
    out = {"n_ep": ps.msd([int((ep & (blk == b)).sum()) for b in range(n_seg)]),
           "n_ct": ps.msd([int((ct & (blk == b)).sum()) for b in range(n_seg)]),
           "has_c": float(col("has_c")[ep].mean()) if ep.any() else None,
           "share_ep": {}, "share_ct": {}, "delta": _delta(tab, resp, n_seg, ep, ct),
           "delta_c": _delta(tab, resp, n_seg, ep & (col("has_c") > 0), ct),      # 대조가 붙은 일화만(곁 — 낱말에 안 쓴다)
           "move": _move(tab, n_seg, ep, ct)}
    for i, name in enumerate(RESP):
        for key, m in (("share_ep", ep), ("share_ct", ct)):
            out[key][name] = ps.msd([float((resp[m & (blk == b)] == i).mean()) if (m & (blk == b)).any() else None
                                     for b in range(n_seg)])
    out["f"] = {str(int(r)): _cells(tab, resp, n_seg, ep, ct, f"f{int(r)}") for r in RADII}
    out["n"] = _cells(tab, resp, n_seg, ep, ct, "n16")
    ch = col("v_ch") > 0                                  # 고르는 v로 가른 Δ맞섬
    out["chooser"] = {"share_ep": float(ch[ep].mean()) if ep.any() else None,
                      "share_ct": float(ch[ct].mean()) if ct.any() else None,
                      "fight_ch": _delta(tab, resp, n_seg, ep & ch, ct & ch)[RESP[R_FIGHT]],
                      "fight_rest": _delta(tab, resp, n_seg, ep & ~ch, ct & ~ch)[RESP[R_FIGHT]]}
    mean_of = lambda n: (lambda m: float(col(n)[m].mean()))  # noqa: E731
    out["v_any"] = _m(_by_block(blk, n_seg, ep, ct, lambda m: float((col("v_any")[m] > 0).mean())))
    out["o_other"] = _m(_by_block(blk, n_seg, ep, ct, lambda m: float((col("o_other")[m] > 0).mean())))
    out["meal_v"] = _m(_by_block(blk, n_seg, ep, ct, mean_of("meal_v")))
    out["meal_o"] = _m(_by_block(blk, n_seg, ep, ct, mean_of("meal_o")))
    out["balance"] = {n: {"ep": float(col(n)[ep].mean()) if ep.any() else None,
                          "ct": float(col(n)[ct].mean()) if ct.any() else None,
                          "d": _m(_by_block(blk, n_seg, ep, ct, mean_of(n)))}
                      for n in ("f16", "f32", "f48", "n16", "d0", "e_v", "e_o")}
    out["contam"] = float((col("fwd_n")[ct] > 0).mean()) if ct.any() else None     # 대조의 a가 창 안에 u를 친 몫
    if ep.any():                                          # 싸움 한 번의 길이와 값(서술)
        n_hit = 1 + col("fwd_n")[ep]
        out["fight_len"] = {"mean": float(n_hit.mean()), "median": float(np.median(n_hit)),
                            "one": float((n_hit == 1).mean()), "few": float(((n_hit >= 2) & (n_hit <= 5)).mean()),
                            "many": float((n_hit > 5).mean()), "span_mean": float(col("fwd_last")[ep].mean()),
                            "span_median": float(np.median(col("fwd_last")[ep])),
                            "lost": float(dmg * (col("amt0")[ep] + col("fwd_amt")[ep]).mean())}
    return out


def kin_age(tab: np.ndarray, n_seg: int) -> dict:
    """곁 서술(판정 · 낱말 없음 — 차례 10의 곁 실행 r2가 읽는다): ① 충동만의 침 일화의 Δ(v 죽음)을 v 나이 사분위로 층을 맞춘 값과
    안 맞춘 값으로(`sessions/develop/run7/pre_energy.py`가 에너지로 한 것과 같은 꼴 — 층마다 일화 수로 가중) ② 친족 몫(v–o 친족
    분류 > 0 · 분류 1 · 2)의 일화 대 대조 짝 — 뇌가 고른 침 일화(주)와 충동만의 침 일화(충동의 침은 상대를 안 가린다). 줄이 없으면 빈 셈."""
    col = lambda n: tab[:, C[n]]  # noqa: E731
    kind, ekind, blk = col("kind"), col("ekind"), col("blk")
    dead = classify(tab) == R_DEAD_V
    out: dict = {}
    ep, ct = kind == K_IMP, (kind == K_CTRL) & (ekind == K_IMP)
    age = col("age_v")
    both = (ep | ct) & np.isfinite(age)
    if both.any():
        q = np.quantile(age[both], [0.25, 0.5, 0.75])
        lay = np.where(np.isfinite(age), np.digitize(age, q), -1)
        mat, raw = [], []
        for b in range(n_seg):
            acc, wsum = 0.0, 0.0
            for k in range(4):
                me, mc = ep & (blk == b) & (lay == k), ct & (blk == b) & (lay == k)
                if me.any() and mc.any():
                    acc += me.sum() * (dead[me].mean() - dead[mc].mean())
                    wsum += me.sum()
            mat.append(acc / wsum if wsum else None)
            e, c = ep & (blk == b), ct & (blk == b)
            raw.append(float(dead[e].mean() - dead[c].mean()) if e.any() and c.any() else None)
        out["age_q"] = [float(x) for x in q]
        out["d_dead_matched"], out["d_dead_raw"] = _m(mat), _m(raw)
    else:
        out["age_q"], out["d_dead_matched"], out["d_dead_raw"] = None, {"n": 0}, {"n": 0}
    kin = col("kin")
    for name, ek in (("brain", K_BRAIN), ("imp", K_IMP)):
        e, c = (kind == ek) & (kin >= 0), (kind == K_CTRL) & (ekind == ek) & (kin >= 0)
        cell = {"n_ep": ps.msd([int((e & (blk == b)).sum()) for b in range(n_seg)]),
                "n_ct": ps.msd([int((c & (blk == b)).sum()) for b in range(n_seg)])}
        for tag, fn in (("any", lambda m: (kin[m] > 0).mean()), ("c1", lambda m: (kin[m] == 1).mean()),
                        ("c2", lambda m: (kin[m] == 2).mean())):
            cell[tag] = {"ep": ps.msd([float(fn(e & (blk == b))) if (e & (blk == b)).any() else None for b in range(n_seg)]),
                         "ct": ps.msd([float(fn(c & (blk == b))) if (c & (blk == b)).any() else None for b in range(n_seg)]),
                         "d": _m(_by_block(blk, n_seg, e, c, fn))}
        out[name] = cell
    return out


def _stands(v: dict, n_seg: int, lo: float, sign: int = 1) -> bool:
    return v.get("n", 0) >= n_seg and bool(v.get("split")) and sign * v["mean"] >= lo


def _stands_t(v: dict, n_seg: int, lo: float, sign: int = 1) -> bool:
    """고친 잣대 안(판 수별 t 문턱 + 모든 토막의 부호)으로 같은 문턱."""
    return (v.get("n", 0) >= n_seg and "t" in v and sign * v["mean"] >= lo and sign * v["t"] >= rt_.t_crit(v["n"] - 1)
            and v.get("pos") == (v["n"] if sign > 0 else 0))


def words(sel: dict, n_seg: int, stands=_stands, f_key: str = "16") -> dict:
    """반응의 낱말 · 갈림의 낱말(주 값 = v 떠남의 Δ · F 16)."""
    out = {"resp": None, "split": None, "notes": []}
    d, f = sel["delta"], sel["f"][f_key]
    if sel["n_ep"].get("mean", 0.0) < MIN_EP:
        return {**out, "resp": W_FEW, "split": W_FEW}
    fight, leave = stands(d[RESP[R_FIGHT]], n_seg, D_MIN), stands(d[RESP[R_LEAVE_V]], n_seg, D_MIN)
    if min(d[RESP[R_FIGHT]].get("n", 0), d[RESP[R_LEAVE_V]].get("n", 0)) < n_seg:
        out["resp"] = W_VOID
    else:
        out["resp"] = W_BOTH if fight and leave else W_FIGHT if fight else W_LEAVE if leave else W_STAY
        if stands(d[RESP[R_DEAD_V]], n_seg, 0.0):
            out["notes"].append("맞은 쪽이 더 죽는다")
    if f.get("thr") is None or min(f["n_low"].get("mean", 0.0), f["n_high"].get("mean", 0.0)) < MIN_CELL:
        out["split"] = W_FEW
    elif min(f["g_leave"].get("n", 0), f["g_fight"].get("n", 0)) < n_seg:
        out["split"] = W_VOID
    else:
        lp, fp = stands(f["g_leave"], n_seg, G_MIN), stands(f["g_fight"], n_seg, G_MIN)
        ln, fn = stands(f["g_leave"], n_seg, G_MIN, -1), stands(f["g_fight"], n_seg, G_MIN, -1)
        out["split"] = G_BOTH if lp and fp else G_LEAVE if lp else G_FIGHT if fp else G_REV if ln or fn else G_FLAT
        out["notes"] += ["G_떠남이 거꾸로"] * ln + ["G_맞섬이 거꾸로"] * fn
    return out


def checks(tab: np.ndarray, counts: np.ndarray, resp: np.ndarray, ret: dict, n_seg: int) -> dict:
    """도구 확인(값보다 먼저): 되갚기 도구와 일화 수가 같은가 · 줄 수가 맞는가 · 되짚기 비."""
    kind, blk = tab[:, C["kind"]], tab[:, C["blk"]]
    blocks = ret.get("blocks", [])
    hm = ret.get("hit_match")
    out = {"n_blocks": len(blocks) == n_seg == len(counts),
           "new": [int(x) for x in counts[:, 0]] == [b["ep"]["n"] for b in blocks],
           "clean": [int(x) for x in counts[:, 1]] == [b["ep"]["clean"] for b in blocks],
           "rows": all(int(((kind < K_CTRL) & (blk == b)).sum()) == int(counts[b, 4]) and
                       int(((kind == K_CTRL) & (blk == b)).sum()) == int(counts[b, 5]) for b in range(len(counts))),
           "shares": bool(len(resp) == len(tab) and ((resp >= 0) & (resp < len(RESP))).all()),
           "hit_match": hm is not None and rt_.HIT_MATCH[0] <= hm <= rt_.HIT_MATCH[1]}
    out["ok"] = all(out.values())
    return out


def analyze(npz_path: Path, ret_path: Path) -> dict:
    z = np.load(npz_path)
    ret = json.loads(Path(ret_path).read_text())
    tab, counts, n_seg = z["table"], z["counts"], int(z["n_seg"])
    if list(z["cols"]) not in (list(COLS_OLD), list(COLS)):       # 옛 npz(r1 · 열 32)와 새 npz(열 36)를 다 읽는다
        raise ValueError(f"줄의 꼴이 다르다: {npz_path}")
    resp = classify(tab, float(z["near"]))
    if not ret.get("blocks"):
        raise ValueError(f"되갚기 json에 토막이 없다(해 값 dmg를 못 읽는다): {ret_path}")
    dmg = float(ret["blocks"][0]["tot"]["dmg"])
    out = {"file": Path(npz_path).name, "n_seg": n_seg, "check": checks(tab, counts, resp, ret, n_seg),
           "counts": {name: [int(x) for x in counts[:, i]] for i, name in enumerate(COUNTS)},
           "hit_match": ret.get("hit_match"), "multi": float((tab[tab[:, C["kind"]] < K_CTRL, C["multi"]] > 1).mean())
           if (tab[:, C["kind"]] < K_CTRL).any() else None, "sel": {}}
    for name, eks, _ in SELS:
        out["sel"][name] = sel_stats(tab, resp, n_seg, eks, dmg)
    out["kinage"] = kin_age(tab, n_seg) if tab.shape[1] == len(COLS) else None      # 옛 npz에는 친족 · 나이 열이 없다
    out["words"] = words(out["sel"]["imp"], n_seg)
    out["words_t"] = words(out["sel"]["imp"], n_seg, _stands_t)
    out["words_side"] = {f"{name}/F{fk}": words(out["sel"][name], n_seg, f_key=fk)
                         for name, fk in (("imp", "32"), ("imp", "48"), ("all", "16"), ("brain", "16"))}
    return out


# ---------------------------------------------------------------- 인쇄
def _f(v: dict | None, nd: int = 4) -> str:
    if not v or v.get("mean") is None:
        return "—"
    s_ = f"{v['mean']:+.{nd}f} ± {v.get('sd', 0.0):.{nd}f}"
    if "split" in v:
        s_ += f"({'가름' if v['split'] else '못 가름'} · {v['pos']}/{v['n']} 양"
        if "t" in v:
            s_ += f" · t {v['t']:+.2f} · 95% [{v['ci95'][0]:+.4f}, {v['ci95'][1]:+.4f}] · p {v['p']:.3f}"
        s_ += ")"
    return s_


def _c(v: dict | None, nd: int = 3) -> str:
    """평균 ± sd (양인 토막 수 / 토막 수) — 곁 서술용 짧은 꼴."""
    if not v or v.get("mean") is None:
        return "—"
    return f"{v['mean']:+.{nd}f} ± {v.get('sd', 0.0):.{nd}f}" + (f"({v['pos']}/{v['n']} 양)" if "pos" in v else "")


def _g(v: dict | None, nd: int = 3) -> str:
    return "—" if not v or v.get("mean") is None else f"{v['mean']:.{nd}f} ± {v.get('sd', 0.0):.{nd}f}"


def _x(v, nd: int = 3) -> str:
    return "—" if v is None else f"{v:.{nd}f}"


def print_world(d: dict, name: str, out=None) -> None:
    out = out or sys.stdout
    ck = d["check"]
    bad = [k for k, v in ck.items() if k != "ok" and not v]
    print(f"== {name}({d['file']}) ==", file=out)
    print(f"[도구 확인] {'통과' if ck['ok'] else '걸림 — ' + ' · '.join(bad)} · 되짚기 비 {d['hit_match']} · 토막마다 "
          + " / ".join(f"{k} {v}" for k, v in d["counts"].items()) + f" · 한 스텝에 둘 이상에게 맞은 몫 {_x(d['multi'])}", file=out)
    for key, _, label in SELS:
        s = d["sel"][key]
        print(f"-- {label}: 토막당 일화 {_g(s['n_ep'], 0)} · 대조 {_g(s['n_ct'], 0)} · 대조가 붙은 몫 {_x(s['has_c'])}"
              f" · 대조의 a가 창 안에 u를 친 몫 {_x(s['contam'])}", file=out)
        print("   몫(일화 / 대조): " + " · ".join(f"{r} {_g(s['share_ep'][r])} / {_g(s['share_ct'][r])}" for r in RESP), file=out)
        for r in RESP:
            print(f"   Δ {r}: {_f(s['delta'][r])} / 대조가 붙은 일화만 {_f(s['delta_c'][r])}", file=out)
        mv = s["move"]
        print("   옮긴 거리(일화 / 대조 · 차 — 창 끝에 산 개체만): " + " · ".join(
            f"{who} {_x(mv[k]['ep'], 2)} / {_x(mv[k]['ct'], 2)} · {_f(mv[k]['d'], 2)}" for who, k in (("v", "mv_v"), ("o", "mv_o"))),
              file=out)
        for fk, f in s["f"].items():
            if f.get("thr") is None:
                continue
            print(f"   F {fk}(금 {f['thr']:.0f} · 칸의 일화 낮음 {_g(f['n_low'], 0)} · 높음 {_g(f['n_high'], 0)}): G_떠남 {_f(f['g_leave'])}"
                  f" · G_맞섬 {_f(f['g_fight'])} / Δv 떠남 낮음 {_f(f['leave_low'])} · 높음 {_f(f['leave_high'])}"
                  f" / Δ맞섬 낮음 {_f(f['fight_low'])} · 높음 {_f(f['fight_high'])}", file=out)
        n = s["n"]
        if n.get("thr") is not None:
            print(f"   N(금 {n['thr']:.0f} · 칸의 일화 낮음 {_g(n['n_low'], 0)} · 높음 {_g(n['n_high'], 0)}): Δv 떠남 높음 − 낮음 {_f(n['g_leave'])}"
                  f" · Δ맞섬 낮음 − 높음 {_f(n['g_fight'])} / o가 남을 맞힌 몫의 Δ 낮음 {_f(n['other_low'])} · 높음 {_f(n['other_high'])}", file=out)
        c = s["chooser"]
        print(f"   고르는 v의 몫 일화 {_x(c['share_ep'])} · 대조 {_x(c['share_ct'])} · Δ맞섬 고르는 v {_f(c['fight_ch'])}"
              f" · 안 고르는 v {_f(c['fight_rest'])}", file=out)
        print(f"   v가 누구든 뇌가 고른 공격으로 맞힌 몫의 Δ {_f(s['v_any'])} · o가 v 아닌 개체를 맞힌 몫의 Δ {_f(s['o_other'])}"
              f" · 창 안 끼니 수의 차 v − u {_f(s['meal_v'])} · o − a {_f(s['meal_o'])}", file=out)
        fl = s.get("fight_len")
        if fl:
            print(f"   싸움: o가 v를 친 스텝 수 평균 {fl['mean']:.2f} · 가운데값 {fl['median']:.0f} · 1번 {fl['one']:.3f} · 2 ~ 5번"
                  f" {fl['few']:.3f} · 6번 넘게 {fl['many']:.3f} · 첫 침 ~ 마지막 침 평균 {fl['span_mean']:.2f}스텝(가운데값"
                  f" {fl['span_median']:.0f}) · v가 잃은 에너지 {fl['lost']:.3f}", file=out)
        print("   맞은 스텝의 값(일화 / 대조 · 차): " + " · ".join(
            f"{k} {_x(b['ep'], 2)} / {_x(b['ct'], 2)} · {_f(b['d'], 2)}" for k, b in s["balance"].items()), file=out)
    ka = d.get("kinage")
    if ka:                                                # 곁 실행 r2의 서술(옛 npz에는 없다) — 판정 · 낱말 없음
        q = ka["age_q"]
        print(f"[곁 r2 · 나이] 충동만의 침 일화 Δ(v 죽음) 나이 사분위(금 {'/'.join(f'{x:.0f}' for x in q) if q else '—'})로 층을 맞춤 {_c(ka['d_dead_matched'])}"
              f" · 안 맞춤 {_c(ka['d_dead_raw'])}", file=out)
        for key, label in (("brain", "뇌가 고른 침"), ("imp", "충동만의 침")):
            c = ka[key]
            print(f"[곁 r2 · 친족] {label} 일화 대 대조 짝(토막당 {_g(c['n_ep'], 0)} / {_g(c['n_ct'], 0)}): 친족 몫 {_g(c['any']['ep'])} / {_g(c['any']['ct'])}"
                  f" · 차 {_c(c['any']['d'])} · 분류 1 {_g(c['c1']['ep'])} / {_g(c['c1']['ct'])} · 분류 2 {_g(c['c2']['ep'])} / {_g(c['c2']['ct'])}", file=out)
    for tag, w in (("지금 잣대", d["words"]), ("고친 잣대 꼴", d["words_t"])):
        print(f"[낱말 · {tag}] 반응: {w['resp']} · 갈림: {w['split']}" + (f" · 덧: {' / '.join(w['notes'])}" if w["notes"] else ""),
              file=out)
    print("[곁 낱말] " + " · ".join(f"{k}: {w['resp']} / {w['split']}" for k, w in d["words_side"].items()), file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("read", help="받개의 npz와 되갚기 json을 읽어 낱말을 낸다(주 세계 · 되풀이 세계)")
    rd.add_argument("files", type=Path, nargs="+", help="<npz> <되갚기 json> 짝을 하나 또는 둘")
    rd.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if len(a.files) not in (2, 4):
        ap.error("<npz> <되갚기 json> 짝을 하나 또는 둘 준다")
    worlds = [analyze(a.files[i], a.files[i + 1]) for i in range(0, len(a.files), 2)]
    if not all(w["check"]["ok"] for w in worlds):
        print("도구 확인 걸림 — 아래 낱말을 읽기 전에 걸린 줄부터 본다")
    for w, name in zip(worlds, ("주 세계", "되풀이 세계")):
        print_world(w, name)
    out = {"worlds": worlds}
    if len(worlds) == 2:
        same = all(worlds[0]["words"][k] == worlds[1]["words"][k] for k in ("resp", "split"))
        out["same"] = same
        print("[두 세계] " + ("같은 낱말" if same else "둘째 세계에서 안 되풀이됨"))
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
