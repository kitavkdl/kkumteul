"""피함의 값(재는 도구 — 엔진을 안 고친다): 맞으면 닿는 거리 밖으로 피하는 손 규칙 개체를 섞어, 피하는 값이 해를 아끼는 값보다
큰지 가른다. 기준은 develop 기록 "차례 10 — 피함의 값" 절(돌리기 전에 적음 — 낱말 · 잣대 · 도구 확인이 거기 있다).

    PYTHONPATH=. python wayfinder/stage2-4/flee.py measure <체크포인트.npz> --burn 3000 --seg 5000 --segs 6 --seed 1
        --shares 0.2,0.2 --json <원자료 json> --npz <원자료 npz> [--set 키=값 ...]
    PYTHONPATH=. python wayfinder/stage2-4/flee.py read <주 npz> <주 json> [<되풀이 npz> <되풀이 json>] [--json <파일>] [--log <주 로그> [<되풀이 로그>]]

무리(토막마다 처음에 산 개체를 도구 난수로 새로 뽑는다 — 토막 안에서 태어난 개체는 s.parent로 부모의 무리를 물려받는다. `s.tag`는 안 쓴다)
    피하는 쪽(--shares의 첫째 · 0.2)  닿음 칸(obs[2 × 시야 칸 + 4])이 2.0이면(= 바로 앞 스텝에 맞음) 그 스텝부터 5스텝(충동 길이) 피한다. 친 개체
                  (앞 스텝의 친 짝 — 죽었거나 모르면 가장 가까운 이웃)에게서 멀어지는 방향이 몸 앞 90도 안이면 그쪽으로 돌며 추력 +1,
                  아니면 등을 그쪽으로 돌리며 추력 −1. 피하는 동안 또 맞으면 그 스텝부터 다시 5스텝. 자는 개체에는 안 건다.
    헛 피하는 쪽(둘째 · 0.2)  맞은 것과 상관없이 도구의 제비로 같은 5스텝 피함을 시작한다 — 스텝마다 확률 q = 그때까지 피하는 쪽의 피함 시작
                  수 ÷ 깨어 있는 개체-스텝(예열 동안은 무리 없이 같은 시작 정의로 센 값으로 채운다). 방향은 가장 가까운 이웃(16 안)에게서
                  멀어지는 쪽(없으면 앞으로). 맞아도 따로 안 피한다.
    보통(나머지)  손 안 댐. 같은 제비를 표시만 한다(몸짓 없음) — 헛 일화의 대조.
손은 `kernels.move` 직전에 `s.act`의 회전 · 추력 칸만 바꾼다(info_value.patched_move). 도구 난수는 `default_rng(--seed)` 하나.

일화(진짜) = 받개(respond.Resp)의 정의 그대로 — 충동만의 침으로 연 새 일화 · 창 100스텝. 받개를 달아 그 줄을 쓰고 무리는 줄의 grp 열로 가른다.
헛 일화 = 제비가 뽑힌 스텝(보통 무리의 표시 포함) · 창 100스텝(피함이 시작된 스텝을 받개의 늦음 1에 맞춘다).

한계: 손 규칙은 피하는 한 가지 꼴(친 개체를 아는 신탁 방향)이라 값은 하한 · 한 체크포인트의 두 세계 · 토막 안 마지막 100스텝에 연 일화(와 헛 일화)는 창이 안
닫혀 안 센다 · 헛 피함의 방향은 진짜 피함과 꼭 같지 않다 · 토막 처음에 새로 뽑으므로 앞 토막의 손 규칙이 남긴 자리 · 에너지 차가 다음
토막의 처음 상태에 조금 실린다.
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
import info_value as iv  # noqa: E402
import phase_sync as ps  # noqa: E402
import respond as rp  # noqa: E402
import retaliation as rt_  # noqa: E402

G_NORM, G_FLEE, G_FAKE = 0, 1, 2
GROUPS = ("보통", "피하는 쪽", "헛 피하는 쪽")
FLEE_LEN = 5                            # 충동 길이(norm_impulse_len)와 같다 — 세계 설정이 있으면 그 값을 쓴다
SEED = 20261201                         # 도구 난수 기본 씨앗(세계 난수와 무관)
SHARES = (0.2, 0.2)
HIT_VAL = 2.0                           # kernels.TOUCH_HIT — 맞은 다음 스텝의 닿음 칸 값
FAKE_NEAR = rt_.NEAR                    # 헛 피함이 방향을 잡는 이웃의 거리(16)
LEAVE = 2.5                             # 닿는 거리(2 × agent_radius + 0.5) — 2 · 5스텝 뒤 거리가 이를 넘으면 닿는 거리 밖
MIN_EP = 150                            # "셈 모자람" 문턱: 토막당 피하는 쪽 진짜 일화 · 헛 일화
RATE_BAND = (0.8, 1.25)                 # 헛 피함 시작률 ÷ 피함 시작률
ARMED_MIN = 0.8                         # 피하는 쪽의 피함이 걸린 몫
LEDGER_MAX = 1e-6                       # 에너지 장부 잔차 ÷ (낳은 + 넣은) 에너지
R1 = {0: (3.49, 0.204), 1: (3.47, 0.195)}   # 차례 4 r1 두 세계의 (친 스텝 수 평균, v 죽음 몫) — 곁에만 적는다
EXTRA = ("t_meal", "d2", "d5")          # 받개 줄 곁의 열: v의 첫 끼까지의 스텝(없으면 −1) · 2 · 5스텝 뒤 v–o 거리(둘 중 하나가 죽었으면 nan)
FAKE_COLS = ("blk", "t0", "id", "grp", "e0", "age", "meals", "first", "dead", "e_end", "moved")
TALLY = ("astep", "awake", "meals", "births", "deaths", "onset", "pop0", "pop1")


# ---------------------------------------------------------------- 손 규칙의 기하
def nearest_other(x, y, pos, w: float, h: float):
    """pos(점 번호들)마다 자기를 뺀 가장 가까운 점의 번호와 거리(토러스). 점이 하나뿐이면 (−1, inf)."""
    pos = np.asarray(pos, dtype=np.int64)
    m = len(pos)
    if len(x) < 2 or m == 0:
        return np.full(m, -1, dtype=np.int64), np.full(m, np.inf)
    j, d = np.empty(m, dtype=np.int64), np.empty(m)
    for a in range(0, m, 256):                      # 행렬이 커지지 않게 토막낸다
        p = pos[a:a + 256]
        dx, dy = iv.wrap(x[None, :] - x[p][:, None], w), iv.wrap(y[None, :] - y[p][:, None], h)
        d2 = dx * dx + dy * dy
        d2[np.arange(len(p)), p] = np.inf
        k = d2.argmin(axis=1)
        j[a:a + 256], d[a:a + 256] = k, np.sqrt(d2[np.arange(len(p)), k])
    return j, d


def away_controls(dx, dy, heading, max_turn: float):
    """과녁까지의 차이 (dx, dy)에서 멀어지는 방향으로 가는 (회전 출력, 추력 출력). 몸 앞이 그 방향에서 90도 안이면 그쪽으로 돌며 추력 +1,
    아니면 등을 그쪽으로 돌리며 추력 −1(후진). 회전은 스텝당 max_turn rad까지라 출력을 ±1로 자른다."""
    away = np.arctan2(-np.asarray(dy, dtype=np.float64), -np.asarray(dx, dtype=np.float64))
    diff = iv.wrap(away - np.asarray(heading, dtype=np.float64), 2.0 * math.pi)
    front = np.abs(diff) <= 0.5 * math.pi
    aim = np.where(front, diff, iv.wrap(diff + math.pi, 2.0 * math.pi))
    return np.clip(aim / max_turn, -1.0, 1.0), np.where(front, 1.0, -1.0)


# ---------------------------------------------------------------- 무리
class Groups:
    """개체 번호(ids)로 무리를 든다 — 칸(slot)이 다른 개체로 다시 쓰이는 것은 칸의 주인 번호로 가린다. 태그는 안 쓴다."""

    def __init__(self, n_slots: int):
        self.on = False                                     # 첫 토막이 시작되기 전(예열)은 무리가 없다
        self.of_id: dict[int, int] = {}
        self.slot_id = np.full(n_slots, -1, dtype=np.int64)  # 칸의 지금 주인(−1 = 빈 칸)
        self.slot_grp = np.full(n_slots, -1, dtype=np.int64)

    def group_of(self, i) -> int:
        return self.of_id.get(int(i), -1)

    def draw(self, rng, s, shares) -> np.ndarray:
        """산 개체를 도구 난수로 새로 나눈다(피하는 쪽 · 헛 피하는 쪽 · 나머지 보통). 토막 처음마다 부른다. 무리별 머릿수를 낸다."""
        live = np.flatnonzero(s.alive)
        tags = iv.assign_tags(rng, np.ones(len(live), bool), 0.0, [float(shares[0]), float(shares[1]), 0.0, 0.0])
        self.of_id = {int(i): int(g) for i, g in zip(s.ids[live], tags)}
        self.slot_id[:], self.slot_grp[:] = -1, -1
        self.slot_id[live], self.slot_grp[live] = s.ids[live], tags
        self.on = True
        return self.count(s)

    def count(self, s) -> np.ndarray:
        return np.bincount(self.slot_grp[s.alive & (self.slot_grp >= 0)], minlength=3)[:3]

    def sync(self, s):
        """칸의 주인이 바뀐 것을 반영한다: 새로 난 개체는 s.parent의 무리를 물려받는다(부모를 모르면 보통).
        돌려주는 것 = (새로 난 칸들, 죽은 개체의 무리들)."""
        alive, ids = s.alive, s.ids
        gone = (self.slot_id >= 0) & (~alive | (self.slot_id != ids))
        new = alive & (self.slot_id != ids)
        gone_grp = self.slot_grp[gone].copy()
        born = np.flatnonzero(new)
        for j in born.tolist():
            g = self.of_id.get(int(s.parent[j]), G_NORM) if self.on else -1
            self.of_id[int(ids[j])] = g
            self.slot_grp[j] = g
        self.slot_id[new] = ids[new]
        drop = gone & ~alive
        self.slot_id[drop], self.slot_grp[drop] = -1, -1
        return born, gone_grp


class FleeHand:
    """움직이기 직전에 무리별 손 규칙을 건다. 피하는 쪽은 맞은 다음 스텝에 시작, 헛 피하는 쪽은 제비로 시작, 보통은 제비를 표시만 한다.
    timer = 칸별로 남은 피함 스텝(보통은 몸짓 없이 세기만). 칸의 주인이 바뀌면 지운다."""

    def __init__(self, world, groups: Groups, rng, seg: int, n_seg: int, flee_len: int | None = None):
        from kkumteul.config import ACT_THRUST, ACT_TURN
        cfg = world.cfg
        self.world, self.groups, self.rng = world, groups, rng
        self.a_thrust, self.a_turn = ACT_THRUST, ACT_TURN
        self.w, self.h, self.max_turn = float(cfg.world_w), float(cfg.world_h), float(cfg.max_turn)
        self.touch_col = 2 * int(cfg.vision_sectors) + 4
        self.length = int(getattr(cfg, "norm_impulse_len", FLEE_LEN)) if flee_len is None else int(flee_len)
        self.seg, self.n_seg, self.edge0 = int(seg), int(n_seg), None
        n = len(world.s.alive)
        self.timer = np.zeros(n, dtype=np.int64)
        self.owner = np.full(n, -1, dtype=np.int64)
        self.hitter = np.full(n, -1, dtype=np.int64)         # 이 피함을 연 맞음의 친 개체 번호(모르면 −1)
        self.hitters: dict[int, int] = {}                    # 앞 스텝에 맞은 개체 번호 → 친 개체 번호(받개가 스텝 끝에 채운다)
        self.onset = np.zeros((n_seg, 3), dtype=np.int64)    # 피함(헛 피함 · 표시) 시작 수 — 이미 피하는 중의 연장은 안 센다
        self.awake = np.zeros((n_seg, 3), dtype=np.int64)    # 깨어 있는 개체-스텝
        self.tot_on, self.tot_aw = np.zeros(3, dtype=np.int64), np.zeros(3, dtype=np.int64)
        self.burn_starts, self.burn_awake = 0, 0             # 예열(무리 없음) 동안 같은 시작 정의로 센 값
        self.trig: list = []                                 # 피하는 쪽이 맞은 다음 스텝에 규칙이 걸린 (개체 번호, 스텝)
        self.new_fake: list = []                             # 이 스텝에 뽑힌 제비(헛 피함 · 보통의 표시) — 받개가 스텝 끝에 가져간다
        self.fired = np.zeros(3, dtype=np.int64)             # 몸짓을 낸 개체-스텝

    def sg(self, t: int) -> int:
        e0 = 0 if self.edge0 is None else self.edge0
        return min(max((int(t) - e0) // self.seg, 0), self.n_seg - 1)

    def q(self) -> float:
        """헛 피함의 스텝당 확률: 그때까지 피하는 쪽의 피함 시작 수 ÷ 깨어 있는 개체-스텝. 시작이 아직 없으면 예열에서 센 값."""
        if self.tot_on[G_FLEE] > 0 and self.tot_aw[G_FLEE] > 0:
            return float(self.tot_on[G_FLEE]) / float(self.tot_aw[G_FLEE])
        return self.burn_starts / self.burn_awake if self.burn_awake > 0 else 0.0

    def note_hits(self, hit) -> None:
        """스텝 끝의 해 묶음에서 다음 스텝의 피함이 쓸 "누가 누구를 쳤나"를 적는다(한 개체가 둘에게 맞으면 먼저 나온 짝)."""
        self.hitters = {}
        if hit is not None:
            ids = hit["ids"]
            for ai, vi in hit["pairs"]:
                self.hitters.setdefault(int(ids[vi]), int(ids[ai]))

    def apply(self, s) -> None:
        t = int(self.world.step_no)
        idx = np.flatnonzero(s.alive)
        if len(idx) == 0:
            return
        ids = s.ids[idx]
        fresh = self.owner[idx] != ids                       # 칸이 다른 개체로 다시 쓰였다 → 앞 주인의 시계를 지운다
        if fresh.any():
            self.timer[idx[fresh]], self.hitter[idx[fresh]], self.owner[idx[fresh]] = 0, -1, ids[fresh]
        tm = self.timer[idx].copy()
        awake = np.asarray(s.asleep[idx]) <= 0.0
        hit = awake & (np.asarray(s.obs[idx, self.touch_col]) == HIT_VAL)
        if not self.groups.on:                               # 예열: 몸짓 없이 같은 시작 정의로 세기만
            self.burn_starts += int((hit & (tm == 0)).sum())
            self.burn_awake += int(awake.sum())
            tm[hit] = self.length
            self.timer[idx] = np.maximum(tm - 1, 0)
            return
        sg = self.sg(t)
        grp = self.groups.slot_grp[idx]
        flee = grp == G_FLEE
        trig = flee & hit
        onset_flee = trig & (tm == 0)
        for i in np.flatnonzero(trig).tolist():
            self.trig.append((int(ids[i]), t))
            self.hitter[idx[i]] = self.hitters.get(int(ids[i]), -1)
        tm[trig] = self.length
        draw = self.rng.random(len(idx))                     # 스텝마다 산 개체 수만큼 — 난수 소비가 상태로만 정해진다
        pick = ((grp == G_FAKE) | (grp == G_NORM)) & awake & (tm == 0) & (draw < self.q())
        x, y = np.asarray(s.x[idx], dtype=np.float64), np.asarray(s.y[idx], dtype=np.float64)
        for i in np.flatnonzero(pick).tolist():
            self.new_fake.append([int(ids[i]), int(idx[i]), t, int(grp[i]), sg, float(s.energy[idx[i]]),
                                  float(s.age[idx[i]]) if hasattr(s, "age") else math.nan, float(x[i]), float(y[i])])
        tm[pick] = self.length
        for g in (G_NORM, G_FLEE, G_FAKE):                   # 시작 수 · 깨어 있는 개체-스텝
            a, o = int((awake & (grp == g)).sum()), int((onset_flee if g == G_FLEE else pick & (grp == g)).sum())
            self.awake[sg, g] += a
            self.onset[sg, g] += o
            self.tot_aw[g] += a
            self.tot_on[g] += o
        for g in (G_FLEE, G_FAKE):
            act = np.flatnonzero((grp == g) & awake & (tm > 0))
            if len(act):
                self._steer(s, idx, ids, x, y, act, g)
                self.fired[g] += len(act)
        self.timer[idx] = np.maximum(tm - 1, 0)

    def _steer(self, s, idx, ids, x, y, pos, g: int) -> None:
        """pos(산 개체 목록 안의 자리들)에 피하는 회전 · 추력을 쓴다."""
        if g == G_FLEE:
            hid = self.hitter[idx[pos]]
            order = np.argsort(ids, kind="stable")
            p = np.minimum(np.searchsorted(ids[order], hid), len(ids) - 1)
            tgt = np.where((hid >= 0) & (ids[order][p] == hid) & (order[p] != pos), order[p], -1)
            need = tgt < 0                                   # 친 개체가 죽었거나 모르면 가장 가까운 이웃
            if need.any():
                tgt[need] = nearest_other(x, y, pos[need], self.w, self.h)[0]
        else:
            j, d = nearest_other(x, y, pos, self.w, self.h)
            tgt = np.where(d < FAKE_NEAR, j, -1)             # 16 안에 없으면 앞으로
        has = tgt >= 0
        dx = np.zeros(len(pos))
        dy = np.zeros(len(pos))
        dx[has] = iv.wrap(x[tgt[has]] - x[pos[has]], self.w)
        dy[has] = iv.wrap(y[tgt[has]] - y[pos[has]], self.h)
        turn, thrust = away_controls(dx, dy, np.asarray(s.heading[idx[pos]], dtype=np.float64), self.max_turn)
        turn, thrust = np.where(has, turn, 0.0), np.where(has, thrust, 1.0)
        rows = idx[pos]
        s.act[rows, self.a_turn] = turn.astype(s.act.dtype)
        s.act[rows, self.a_thrust] = thrust.astype(s.act.dtype)


# ---------------------------------------------------------------- 받개
class FleeTap(rp.Resp):
    """받개(respond.Resp)에 무리 · 손 규칙의 장부를 얹는다. 일화 정의 · 대조 짝 · 줄은 받개의 코드 그대로이고, 곁으로 (가) 줄마다 첫 끼 ·
    2 · 5스텝 뒤 거리 (나) 무리별 개체-스텝 · 끼니 · 죽음 · 출생 · 토막 처음 · 끝 머릿수 (다) 헛 일화(제비가 뽑힌 스텝의 창 100스텝)를 센다."""

    def __init__(self, world, groups: Groups, hand: FleeHand, rng, shares, burn: int, seg: int, n_seg: int, every: int = 10,
                 window: int = rt_.WINDOW, span: int = rp.SPAN):
        cfg = world.cfg
        super().__init__(float(cfg.world_w), float(cfg.world_h), 2.0 * float(cfg.agent_radius) + 0.5, seg=seg, n_seg=n_seg, burn=burn,
                         every=every, window=window, horizon=span + every, span=span, group_of=groups.group_of)
        self.world, self.groups, self.hand, self.rng, self.shares = world, groups, hand, rng, tuple(shares)
        self.edge0: int | None = None
        self.tally = {k: np.zeros((n_seg, 3), dtype=np.int64) for k in TALLY}
        self._x: dict[int, list] = {}                        # id(열린 줄) → [첫 끼 스텝, 2스텝 뒤 거리, 5스텝 뒤 거리]
        self.extra: list = []                                # 닫힌 줄과 같은 차례의 곁 열
        self.fk_open: deque = deque()
        self.fake_rows: list = []

    # ---- measure가 부르는 쪽
    def edge(self, t: int, ids, energy=None, parent=None) -> None:
        k = len(self.edges)
        super().edge(t, ids, energy, parent)
        if k >= 1 and k <= self.n_seg:
            self.tally["pop1"][k - 1] = self.groups.count(self.world.s)       # 앞 토막의 끝 머릿수(새로 뽑기 전)
        if k < self.n_seg:
            if k == 0:
                self.edge0 = self.hand.edge0 = int(t)
            self.hand.timer[:] = 0                         # 무리가 바뀌므로 앞 토막(예열 포함)의 남은 피함은 끊는다
            self.tally["pop0"][k] = self.groups.draw(self.rng, self.world.s, self.shares)

    def _seg_of(self, t: int):
        if not self.groups.on or self.edge0 is None:
            return None
        k = (int(t) - self.edge0) // self.seg
        return k if 0 <= k < self.n_seg else None

    def step(self, t: int, world, hit) -> None:
        s = world.s
        self._side_rows(int(t), s)
        super().step(t, world, hit)
        self.hand.note_hits(hit)
        born, gone_grp = self.groups.sync(s)
        k = self._seg_of(t)
        if k is None:
            return
        gp, alive = self.groups.slot_grp, s.alive
        on = alive & (gp >= 0)
        for key, vals in (("astep", gp[on]), ("meals", gp[on & (np.asarray(s.ate) > 0.0)]), ("births", gp[born]), ("deaths", gone_grp)):
            self.tally[key][k] += np.bincount(vals[vals >= 0], minlength=3)[:3]
        self.tally["awake"][k], self.tally["onset"][k] = self.hand.awake[k], self.hand.onset[k]
        self.fk_open.extend(self.hand.new_fake)
        self.hand.new_fake = []
        self._fake_update(int(t), s)

    def _side_rows(self, t: int, s) -> None:
        """받개의 step 앞에서 열린 줄(낡은 것 = 앞 스텝까지 열린 줄)의 첫 끼 · 2 · 5스텝 뒤 거리를 적는다."""
        alive, ids, ate = s.alive, s.ids, s.ate
        for r in self.open:
            x = self._x.setdefault(id(r), [-1.0, math.nan, math.nan])
            lag = t - r.t0
            v_ok = bool(alive[r.sv] and ids[r.sv] == r.v)
            if lag >= 1 and x[0] < 0 and v_ok and ate[r.sv] > 0.0:
                x[0] = float(lag)
            if lag in (2, 5) and v_ok and alive[r.so] and ids[r.so] == r.o:
                x[1 if lag == 2 else 2] = math.hypot(float(rp._tor(float(s.x[r.sv]) - float(s.x[r.so]), self.w)),
                                                    float(rp._tor(float(s.y[r.sv]) - float(s.y[r.so]), self.h)))

    def _close(self, r, s) -> None:
        x = self._x.pop(id(r), [-1.0, math.nan, math.nan])
        super()._close(r, s)
        self.extra.append(x)

    def _fake_update(self, t: int, s) -> None:
        """열린 헛 일화마다 창 100스텝(피함이 시작된 스텝 = 늦음 1)의 끼니 · 죽음을 적고, 창이 차면 닫는다."""
        span, keep = self.span, deque()
        for e in self.fk_open:
            i = e[1]
            lag = t - e[2] + 1
            same = bool(s.alive[i] and s.ids[i] == e[0])
            if len(e) == 9:
                e += [0, -1, -1]                             # 끼니 수 · 첫 끼 늦음 · 죽은 늦음
            if e[11] < 0 and not same:
                e[11] = lag
            elif same and s.ate[i] > 0.0:
                e[9] += 1
                if e[10] < 0:
                    e[10] = lag
            if lag >= span:
                end = [float(s.energy[i]), math.hypot(float(rp._tor(float(s.x[i]) - e[7], self.w)),
                                                      float(rp._tor(float(s.y[i]) - e[8], self.h)))] if same else [math.nan, math.nan]
                self.fake_rows.append([e[4], e[2], e[0], e[3], e[5], e[6], e[9], e[10], e[11], *end])
            else:
                keep.append(e)
        self.fk_open = keep

    def arrays(self) -> dict:
        out = super().arrays()
        out.update(extra=np.asarray(self.extra, dtype=np.float64).reshape(len(self.extra), len(EXTRA)), extra_cols=np.array(EXTRA),
                   fake=np.asarray(self.fake_rows, dtype=np.float64).reshape(len(self.fake_rows), len(FAKE_COLS)),
                   fake_cols=np.array(FAKE_COLS), trig=np.asarray(self.hand.trig, dtype=np.int64).reshape(-1, 2),
                   tally_cols=np.array(TALLY))
        out.update({f"tally_{k}": v for k, v in self.tally.items()})
        return out


# ---------------------------------------------------------------- 재기
def measure(world, burn: int = 3000, seg: int = 5000, n_seg: int = 6, seed: int = SEED, shares=SHARES, every: int = 10,
            window: int = rt_.WINDOW, deltas=rt_.DELTAS, span: int = rp.SPAN, log=None):
    """체크포인트에서 이어 돌린 세계를 굴리며 센다 → (원자료 json용 dict, npz용 배열 dict). 세계는 손 규칙으로 바뀐다(되돌리지 않는다)."""
    cfg = world.cfg
    rng = np.random.default_rng(seed)
    groups = Groups(len(world.s.alive))
    hand = FleeHand(world, groups, rng, seg, n_seg)
    tap = FleeTap(world, groups, hand, rng, shares, burn, seg, n_seg, every, window, span)
    with iv.patched_move(hand):
        res = rt_.measure(world, burn, seg, n_seg, every, window=window, deltas=deltas, log=log, tap=tap)
    if not res["harm"]:
        raise ValueError("해(공격)가 꺼진 세계다 — 피함의 값을 못 잰다")
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    meta = {"seed": int(seed), "shares": [float(x) for x in shares], "burn": int(burn), "seg": int(seg), "n_seg": int(n_seg),
            "edge0": tap.edge0, "flee_len": hand.length, "dmg": float(cfg.attack_damage), "near": rt_.NEAR, "span": int(span),
            "window": int(window), "every": int(every), "start_step": res["start_step"], "end_step": res["end_step"],
            "hits_engine": res["hits_engine"], "hits_found": res["hits_found"], "hit_match": res["hit_match"],
            "dead_lost": res["dead_lost"], "segments_done": len(res["blocks"]), "burn_starts": int(hand.burn_starts),
            "burn_awake": int(hand.burn_awake), "fired": [int(x) for x in hand.fired],
            "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0, "t_total_s": res["t_total_s"]}
    return meta, tap.arrays()


# ---------------------------------------------------------------- 줄 → 값
def _none_nan(v):
    return None if v is None or not math.isfinite(v) else float(v)


def _sub(a, b):
    return None if a is None or b is None else a - b


def _m(v) -> dict:
    return rp._m(v)


def _w(v: dict, n_seg: int, sign: int, crit: str) -> bool:
    """v(msd + t)가 sign 쪽으로 가름인가 — crit "now" = 지금 잣대(|평균| > 2 sd) · "t" = 고친 잣대 꼴(t 문턱 + 모든 토막 부호)."""
    return rp._stands(v, n_seg, 0.0, sign) if crit == "now" else rp._stands_t(v, n_seg, 0.0, sign)


def min_effect(v: dict) -> dict:
    """낱말과 같은 줄에 적는 "잡을 수 있는 최소 효과": 지금 잣대 2 × sd · 고친 잣대 t 문턱 × sd ÷ √n."""
    n, sd = v.get("n", 0), v.get("sd", 0.0)
    if n < 2:
        return {"now": None, "t": None}
    return {"now": 2.0 * sd, "t": rt_.t_crit(n - 1) * sd / math.sqrt(n)}


def analyze_arrays(z: dict, meta: dict, log: dict | None = None, world_i: int = 0) -> dict:
    """원자료(받개 줄 · 곁 열 · 헛 일화 · 무리별 장부)에서 값 · 도구 확인 · 낱말을 낸다."""
    n_seg, seg, edge0, dmg = int(meta["n_seg"]), int(meta["seg"]), int(meta["edge0"]), float(meta["dmg"])
    tab, ex, fk, trig = z["table"], z["extra"], z["fake"], z["trig"]
    if tab.shape[1] != len(rp.COLS):
        raise ValueError("받개 줄에 무리 · 친족 · 나이 열이 없다(옛 npz) — 이 도구의 npz가 아니다")
    C = rp.C
    col = lambda n: tab[:, C[n]]  # noqa: E731
    tally = {k: np.asarray(z[f"tally_{k}"], dtype=np.int64) for k in TALLY}
    resp = rp.classify(tab, float(meta["near"]))
    sg = np.floor((col("t0") - edge0) / seg).astype(np.int64)
    grp = col("grp").astype(np.int64)
    ep = (col("kind") == rp.K_IMP) & (sg >= 0) & (sg < n_seg) & (grp >= 0)
    gm = {g: ep & (grp == g) for g in range(3)}

    def per(mask_g, fn):
        out = []
        for c in range(n_seg):
            m = mask_g & (sg == c)
            out.append(_none_nan(fn(m)) if m.any() else None)
        return out

    def meas(fn) -> dict:
        v = {g: per(gm[g], fn) for g in range(3)}
        return {"g": {GROUPS[g]: ps.msd(v[g]) for g in range(3)},
                "d": _m([_sub(a, b) for a, b in zip(v[G_FLEE], v[G_NORM])]), "per": v}

    def mean_ok(vals, ok):
        return float(vals[ok].mean()) if ok.any() else None

    t_meal = ex[:, 0] if len(ex) == len(tab) else np.full(len(tab), -1.0)
    d2, d5 = (ex[:, 1], ex[:, 2]) if len(ex) == len(tab) else (np.full(len(tab), math.nan),) * 2
    M = {"hits": meas(lambda m: (1.0 + col("fwd_n")[m]).mean()),
         "lost": meas(lambda m: dmg * (col("amt0")[m] + col("fwd_amt")[m]).mean()),
         "dead": meas(lambda m: (col("dead_v")[m] >= 0).mean()),
         "dead_c": meas(lambda m: (resp[m] == rp.R_DEAD_V).mean()),
         "meals": meas(lambda m: col("meal_v")[m].mean()),
         "ate": meas(lambda m: (t_meal[m] > 0).mean()),
         "t_meal": meas(lambda m: mean_ok(t_meal[m], t_meal[m] > 0)),
         "d2": meas(lambda m: mean_ok((d2[m] > LEAVE).astype(float), np.isfinite(d2[m]))),
         "d5": meas(lambda m: mean_ok((d5[m] > LEAVE).astype(float), np.isfinite(d5[m])))}
    n_ep = np.array([[int((gm[g] & (sg == c)).sum()) for g in range(3)] for c in range(n_seg)])
    astep = np.maximum(tally["astep"], 1)
    rate_ep = {g: [float(n_ep[c, g] / astep[c, g]) for c in range(n_seg)] for g in range(3)}
    rates = {"ep": {"g": {GROUPS[g]: ps.msd(rate_ep[g]) for g in range(3)},
                    "d_flee": _m([a - b for a, b in zip(rate_ep[G_FLEE], rate_ep[G_NORM])]),
                    "d_fake": _m([a - b for a, b in zip(rate_ep[G_FAKE], rate_ep[G_NORM])])}}
    for key in ("meals", "deaths", "births"):
        r = {g: [float(tally[key][c, g] / astep[c, g]) for c in range(n_seg)] for g in range(3)}
        rates[key] = {GROUPS[g]: ps.msd(r[g]) for g in range(3)}
    # W — 토막 5,000스텝의 계통 로그 성장 차
    p0, p1 = tally["pop0"].astype(float), tally["pop1"].astype(float)
    lg = np.log((p1 + 0.5) / (p0 + 0.5))
    W = {"flee": _m(list(lg[:, G_FLEE] - lg[:, G_NORM])), "fake": _m(list(lg[:, G_FAKE] - lg[:, G_NORM])),
         "pop0": [float(x) for x in p0.mean(axis=0)], "pop1": [float(x) for x in p1.mean(axis=0)]}
    W["min_flee"] = min_effect(W["flee"])
    # 헛 일화: 제비가 뽑힌 스텝(헛 피하는 쪽 · 보통의 표시)
    fcol = lambda n: fk[:, FAKE_COLS.index(n)]  # noqa: E731
    fblk, fgrp = fcol("blk").astype(np.int64), fcol("grp").astype(np.int64)
    fm = {g: (fgrp == g) & (fblk >= 0) & (fblk < n_seg) for g in (G_NORM, G_FAKE)}

    def fper(g, fn):
        out = []
        for c in range(n_seg):
            m = fm[g] & (fblk == c)
            out.append(_none_nan(fn(m)) if m.any() else None)
        return out

    def fmeas(fn) -> dict:
        v = {g: fper(g, fn) for g in (G_NORM, G_FAKE)}
        return {"g": {GROUPS[g]: ps.msd(v[g]) for g in v}, "d": _m([_sub(a, b) for a, b in zip(v[G_FAKE], v[G_NORM])]), "per": v}

    F = {"meals": fmeas(lambda m: fcol("meals")[m].mean()), "dead": fmeas(lambda m: (fcol("dead")[m] > 0).mean()),
         "e_end": fmeas(lambda m: mean_ok(fcol("e_end")[m], np.isfinite(fcol("e_end")[m]))),
         "moved": fmeas(lambda m: mean_ok(fcol("moved")[m], np.isfinite(fcol("moved")[m]))),
         "n": {GROUPS[g]: ps.msd([int((fm[g] & (fblk == c)).sum()) for c in range(n_seg)]) for g in (G_NORM, G_FAKE)}}
    first = fcol("first")[fm[G_NORM]]
    F["t_base"] = {"mean": _none_nan(first[first > 0].mean()) if (first > 0).any() else None,
                   "seen": _none_nan((first > 0).mean()) if len(first) else None, "n": int(len(first))}
    # 생애 일화 수의 어림 · 손셈 s = 생애 일화 수 × (−D)
    a_n, d_n, e_n = int(tally["astep"][:, G_NORM].sum()), int(tally["deaths"][:, G_NORM].sum()), int(n_ep[:, G_NORM].sum())
    life = {"ep_rate": e_n / a_n if a_n else None, "lifespan": a_n / d_n if d_n else None}
    life["eps"] = life["ep_rate"] * life["lifespan"] if life["ep_rate"] is not None and life["lifespan"] is not None else None
    D = M["dead"]["d"]
    life["s"] = life["eps"] * (-D["mean"]) if life["eps"] is not None and D.get("mean") is not None else None
    # 곁: 친족 · 나이별 D(합친 값 — 서술)
    side = {"kin": {}, "age": {}}
    kin, age = col("kin"), col("age_v")
    dead = col("dead_v") >= 0
    for name, sel in (("남", kin == 0), ("친족", kin > 0)):
        side["kin"][name] = {"share_flee": _none_nan((sel[gm[G_FLEE]]).mean()) if gm[G_FLEE].any() else None,
                             "share_norm": _none_nan((sel[gm[G_NORM]]).mean()) if gm[G_NORM].any() else None,
                             "d": _sub(_none_nan(dead[gm[G_FLEE] & sel].mean()) if (gm[G_FLEE] & sel).any() else None,
                                       _none_nan(dead[gm[G_NORM] & sel].mean()) if (gm[G_NORM] & sel).any() else None),
                             "n": [int((gm[G_FLEE] & sel).sum()), int((gm[G_NORM] & sel).sum())]}
    allm = (gm[G_FLEE] | gm[G_NORM]) & np.isfinite(age)
    if allm.any():
        q = np.quantile(age[allm], [0.25, 0.5, 0.75])
        lay = np.digitize(age, q)
        side["age"] = {"cuts": [float(x) for x in q], "bins": []}
        for k in range(4):
            f_, n_ = gm[G_FLEE] & (lay == k) & np.isfinite(age), gm[G_NORM] & (lay == k) & np.isfinite(age)
            side["age"]["bins"].append({"d": _sub(_none_nan(dead[f_].mean()) if f_.any() else None,
                                                  _none_nan(dead[n_].mean()) if n_.any() else None),
                                        "n": [int(f_.sum()), int(n_.sum())]})
    # 도구 확인
    trig_set = set(map(tuple, trig.tolist()))
    fl = np.flatnonzero(gm[G_FLEE])
    armed = (sum((int(tab[i, C["v"]]), int(tab[i, C["t0"]]) + 1) in trig_set for i in fl) / len(fl)) if len(fl) else None
    on, aw = tally["onset"].sum(axis=0), np.maximum(tally["awake"].sum(axis=0), 1)
    r_flee, r_fake, r_norm = (on[g] / aw[g] for g in (G_FLEE, G_FAKE, G_NORM))
    start = {"flee": float(r_flee), "fake": float(r_fake), "mark": float(r_norm), "ratio": float(r_fake / r_flee) if r_flee > 0 else None}
    ck = {"segments": int(meta.get("segments_done", 0)) == n_seg and len(tab) > 0,
          "rate_same": not (_w(rates["ep"]["d_flee"], n_seg, 1, "now") or _w(rates["ep"]["d_flee"], n_seg, -1, "now")
                            or _w(rates["ep"]["d_fake"], n_seg, 1, "now") or _w(rates["ep"]["d_fake"], n_seg, -1, "now")),
          "start_ratio": start["ratio"] is not None and RATE_BAND[0] <= start["ratio"] <= RATE_BAND[1],
          "armed": armed is not None and armed >= ARMED_MIN,
          "enough_ep": ps.msd([int(n_ep[c, G_FLEE]) for c in range(n_seg)]).get("mean", 0.0) >= MIN_EP,
          "enough_fake": F["n"][GROUPS[G_FAKE]].get("mean", 0.0) >= MIN_EP,
          "ledger": float(meta.get("ledger_rel", 1.0)) < LEDGER_MAX}
    if log is not None:
        ck["log"] = log["seg_lines"] == n_seg and log["errors"] == 0
    ck["ok"] = all(ck.values())
    d = {"n_seg": n_seg, "check": ck, "armed": armed, "start": start, "log": log, "rates": rates, "W": W, "meas": M, "fake": F,
         "life": life, "side": side, "n_ep": {GROUPS[g]: ps.msd([int(n_ep[c, g]) for c in range(n_seg)]) for g in range(3)},
         "ep_total": int(n_ep.sum()), "q_burn": (meta["burn_starts"] / meta["burn_awake"]) if meta.get("burn_awake") else None,
         "r1": {"hits": M["hits"]["g"][GROUPS[G_NORM]].get("mean"), "dead_c": M["dead_c"]["g"][GROUPS[G_NORM]].get("mean"),
                "ref": R1.get(world_i)}, "hit_match": meta.get("hit_match")}
    d["words"], d["words_t"] = words(d, n_seg, "now"), words(d, n_seg, "t")
    return d


# ---------------------------------------------------------------- 낱말
W_FEW, W_VOID = "셈 모자람", "셈 없음"
W_NO, W_VALUE, W_HARM = "손 규칙이 못 피한다", "피함은 값을 한다", "피함은 손해다"
W_LESS = "피하면 덜 죽는다 — 자식 수로는 이 판으로 못 봄"
W_MORE = "피하면 더 죽는다 — 피하는 값이 아끼는 해보다 크다"
W_EVEN = "아끼는 해와 놓친 먹이가 비긴다"
W_SMALL = "덜 맞아도 죽음이 안 준다 — 아끼는 해가 작다"
W_OUT = "낱말 밖 — 헛 피함이 끼니를 더 얻는다(M 양으로 가름)"


def words(d: dict, n_seg: int, crit: str = "now") -> dict:
    """미리 적은 순서대로 처음 맞는 줄(crit "now" = 지금 잣대 · "t" = 고친 잣대 꼴).
    1 H(친 스텝 수의 차)가 음으로 가름이 아니다 → 못 피한다 · 2 W 가름 양 → 값을 한다 · 3 W 가름 음 → 손해다 ·
    4 W 못 가름이면 D 가름 음 → 덜 죽는다 / D 가름 양 → 더 죽는다 / D 못 가름이고 M 가름 음 → 비긴다 / M도 못 가름 → 아끼는 해가 작다."""
    out = {"word": None, "line": None, "note": None}
    H, Wf, Dd, Mm = d["meas"]["hits"]["d"], d["W"]["flee"], d["meas"]["dead"]["d"], d["fake"]["meals"]["d"]
    if d["n_ep"][GROUPS[G_FLEE]].get("mean", 0.0) < MIN_EP:
        return {**out, "word": W_FEW, "note": "피하는 쪽 진짜 일화가 토막당 150 아래"}
    if H.get("n", 0) < n_seg or Wf.get("n", 0) < n_seg:
        return {**out, "word": W_VOID}
    if not _w(H, n_seg, -1, crit):
        s2, s5 = d["meas"]["d2"]["g"], d["meas"]["d5"]["g"]
        side = (f"2스텝 뒤 닿는 거리 밖 몫 {s2[GROUPS[G_FLEE]].get('mean', float('nan')):.2f}/{s2[GROUPS[G_NORM]].get('mean', float('nan')):.2f}"
                f" · 5스텝 뒤 {s5[GROUPS[G_FLEE]].get('mean', float('nan')):.2f}/{s5[GROUPS[G_NORM]].get('mean', float('nan')):.2f}(피함/보통)")
        mh = min_effect(H)["now" if crit == "now" else "t"]
        return {**out, "word": W_NO, "line": 1, "note": side + (f" · H의 최소 효과 {mh:.3f}" if mh is not None else "")}
    mw = min_effect(Wf)["now" if crit == "now" else "t"]
    wnote = f"W의 최소 효과 {mw:.3f}" if mw is not None else None
    if _w(Wf, n_seg, 1, crit):
        return {**out, "word": W_VALUE, "line": 2, "note": wnote}
    if _w(Wf, n_seg, -1, crit):
        return {**out, "word": W_HARM, "line": 3, "note": wnote}
    if Dd.get("n", 0) < n_seg:
        return {**out, "word": W_VOID}
    me = mw
    s = d["life"].get("s")
    if _w(Dd, n_seg, -1, crit):
        tiny = s is not None and me is not None and s < me
        return {**out, "word": W_LESS, "line": 4, "note": f"W의 최소 효과 {me:.3f} · 손셈 s {s:.4f}" + (" — 잴 수 없는 크기" if tiny else "")
                if me is not None and s is not None else "W의 최소 효과 · 손셈 s 없음"}
    if _w(Dd, n_seg, 1, crit):
        return {**out, "word": W_MORE, "line": 4, "note": wnote}
    if d["fake"]["n"][GROUPS[G_FAKE]].get("mean", 0.0) < MIN_EP:
        return {**out, "word": W_FEW, "note": "헛 일화가 토막당 150 아래"}
    if Mm.get("n", 0) < n_seg:
        return {**out, "word": W_VOID}
    key = "now" if crit == "now" else "t"
    md, mm = min_effect(Dd)[key], min_effect(Mm)[key]
    dm = f"D의 최소 효과 {md:.3f} · M의 최소 효과 {mm:.3f} · " + (wnote or "")
    if _w(Mm, n_seg, -1, crit):
        return {**out, "word": W_EVEN, "line": 4, "note": dm}
    if _w(Mm, n_seg, 1, crit):
        return {**out, "word": W_OUT, "line": 4, "note": dm}
    return {**out, "word": W_SMALL, "line": 4, "note": dm}


# ---------------------------------------------------------------- 읽기 · 인쇄
def _log_counts(path: Path | None):
    if path is None:
        return None
    lines = Path(path).read_text(encoding="utf-8", errors="replace").splitlines()
    return {"seg_lines": sum(1 for x in lines if x.startswith("토막 ")),
            "errors": sum(1 for x in lines if "Traceback" in x or "Error" in x or "오류" in x)}


def analyze(npz_path: Path, json_path: Path, log_path: Path | None = None, world_i: int = 0) -> dict:
    z = np.load(npz_path)
    meta = json.loads(Path(json_path).read_text())
    d = analyze_arrays({k: z[k] for k in z.files}, meta, _log_counts(log_path), world_i)
    d["file"] = Path(npz_path).name
    return d


def _clean(o):
    """json에 nan · inf를 쓰지 않는다 — None으로 바꾼다."""
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return float(o) if math.isfinite(o) else None
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def _fv(v: dict | None, nd: int = 3, n_seg: int = 6) -> str:
    """평균 ± sd [지금 잣대 가름 · 양 수 / 고친 잣대 t 통과]."""
    if not v or v.get("mean") is None:
        return "—"
    s_ = f"{v['mean']:+.{nd}f}±{v.get('sd', 0.0):.{nd}f}"
    if "split" in v:
        sign = 1 if v["mean"] > 0 else -1
        s_ += f"[{'가름' if v['split'] else '못가름'} {v['pos']}/{v['n']}" + (f" t{v['t']:+.1f}" if "t" in v else "") \
              + (" t통과" if rp._stands_t(v, n_seg, 0.0, sign) else "") + "]"
    return s_


def _ci(v: dict | None, nd: int = 3) -> str:
    return "" if not v or "ci95" not in v else f"95%[{v['ci95'][0]:+.{nd}f},{v['ci95'][1]:+.{nd}f}]"


def _gv(v: dict | None, nd: int = 3, scale: float = 1.0) -> str:
    return "—" if not v or v.get("mean") is None else f"{scale * v['mean']:.{nd}f}±{scale * v.get('sd', 0.0):.{nd}f}"


def _x(v, nd: int = 2) -> str:
    return "—" if v is None else f"{v:.{nd}f}"


def print_world(d: dict, name: str, out=None) -> None:
    out = out or sys.stdout
    n = d["n_seg"]
    ck = d["check"]
    bad = [k for k, v in ck.items() if k != "ok" and not v]
    G = GROUPS
    P = lambda s_: print(s_ if len(s_) <= 200 else s_[:199] + "…", file=out)  # noqa: E731 — 한 줄 200자 안(넘치면 …로 잘려 시험이 잡는다)
    lg = d["log"]
    P(f"== {name}({d['file']}) ==")
    st = d["start"]
    P(f"[도구 확인] {'통과' if ck['ok'] else '걸림 — ' + ' · '.join(bad)} · 로그 " + ("미확인(유닛 success · 오류 줄 0 · 토막 줄 6은 밖에서)" if lg is None
      else f"토막 줄 {lg['seg_lines']} · 오류 줄 {lg['errors']}") + f" · 되짚기 비 {_x(d['hit_match'], 3)} · 장부 잔차 비 통과 {ck['ledger']}")
    P(f"            피함이 걸린 몫 {_x(d['armed'])}(≥0.8) · 시작률(×1e-3 / 깬 개체-스텝) 피함 {1e3 * st['flee']:.2f} · 헛 {1e3 * st['fake']:.2f} · 표시 "
      f"{1e3 * st['mark']:.2f} → 헛 ÷ 피함 {_x(st['ratio'])}(0.8 ~ 1.25) · 예열의 q {_x(d['q_burn'] and 1e3 * d['q_burn'])}e-3")
    P(f"            토막당 진짜 일화 보통 {_gv(d['n_ep'][G[0]], 0)} · 피함 {_gv(d['n_ep'][G[1]], 0)} · 헛 {_gv(d['n_ep'][G[2]], 0)}(문턱 150) · 헛 일화 표시 "
      f"{_gv(d['fake']['n'][G[0]], 0)} · 헛 {_gv(d['fake']['n'][G[2]], 0)}(문턱 150) · 일화율(×1e-3)의 차 피함−보통 "
      f"{_gv(d['rates']['ep']['d_flee'], 3, 1e3)} · 헛−보통 {_gv(d['rates']['ep']['d_fake'], 3, 1e3)}")
    r = d["rates"]
    P("[무리별 ×1e-3 / 개체-스텝 · 보통 · 피함 · 헛] 끼니 " + " · ".join(f"{_gv(r['meals'][g], 2, 1e3)}" for g in G) + " | 죽음 "
      + " · ".join(f"{_gv(r['deaths'][g], 2, 1e3)}" for g in G) + " | 출생 " + " · ".join(f"{_gv(r['births'][g], 2, 1e3)}" for g in G)
      + " | 일화 " + " · ".join(f"{_gv(r['ep']['g'][g], 2, 1e3)}" for g in G))
    w = d["W"]
    me = w["min_flee"]
    P(f"[W] 로그 성장 차 피함−보통 {_fv(w['flee'], 3, n)} {_ci(w['flee'])} · 헛−보통 {_fv(w['fake'], 3, n)} · W의 최소 효과 2sd {_x(me['now'], 3)} · t꼴 {_x(me['t'], 3)}")
    P("[W 곁] 토막 평균 머릿수 처음→끝(보통 / 피함 / 헛): " + " / ".join(f"{a:.0f}→{b:.0f}" for a, b in zip(w["pop0"], w["pop1"])))
    m = d["meas"]
    P(f"[H] 친 스텝 수의 차(피함−보통) {_fv(m['hits']['d'], 3, n)} {_ci(m['hits']['d'])} (보통 {_gv(m['hits']['g'][G[0]], 2)} · 피함 {_gv(m['hits']['g'][G[1]], 2)}) · "
      f"최소 효과 {_x(min_effect(m['hits']['d'])['now'], 3)} / {_x(min_effect(m['hits']['d'])['t'], 3)}")
    P(f"[H] 잃은 에너지의 차 {_fv(m['lost']['d'], 3, n)} (보통 {_gv(m['lost']['g'][G[0]])})")
    P(f"[D] v 죽음 몫의 차 {_fv(m['dead']['d'], 3, n)} {_ci(m['dead']['d'])} (보통 {_gv(m['dead']['g'][G[0]])} · 피함 {_gv(m['dead']['g'][G[1]])}) · 최소 효과 "
      f"{_x(min_effect(m['dead']['d'])['now'], 3)} / {_x(min_effect(m['dead']['d'])['t'], 3)} · 받개 분류의 v 죽음 몫 보통 {_gv(m['dead_c']['g'][G[0]])}")
    P(f"[D 곁] 창 안 끼니 수의 차 {_fv(m['meals']['d'], 3, n)} · 끼니를 먹은 몫의 차 {_fv(m['ate']['d'], 3, n)} · 첫 끼까지 T의 차 {_fv(m['t_meal']['d'], 2, n)}")
    P(f"[곁] 닿는 거리 밖 몫(> 2.5) 2스텝 뒤 피함 {_gv(m['d2']['g'][G[1]], 2)} / 보통 {_gv(m['d2']['g'][G[0]], 2)} · 5스텝 뒤 피함 "
      f"{_gv(m['d5']['g'][G[1]], 2)} / 보통 {_gv(m['d5']['g'][G[0]], 2)} · 5스텝 뒤의 차 {_fv(m['d5']['d'], 3, n)}")
    f = d["fake"]
    P(f"[헛] M 창 안 끼니 수의 차(헛−표시) {_fv(f['meals']['d'], 3, n)} {_ci(f['meals']['d'])} · 최소 효과 {_x(min_effect(f['meals']['d'])['now'], 3)} / "
      f"{_x(min_effect(f['meals']['d'])['t'], 3)} · D_헛 {_fv(f['dead']['d'], 3, n)}")
    P(f"[헛 곁] 100스텝 뒤 에너지의 차(산 개체) {_fv(f['e_end']['d'], 3, n)} · 옮긴 거리의 차(산 개체) {_fv(f['moved']['d'], 2, n)}")
    tb = f["t_base"]
    lf = d["life"]
    P(f"[바탕] T_바탕(표시 {tb['n']}건 · 창 안 첫 끼까지 평균 {_x(tb['mean'], 1)}스텝 · 먹은 몫 {_x(tb['seen'])}) · 보통의 일화율 "
      f"{_x(lf['ep_rate'] and 1e3 * lf['ep_rate'], 3)}e-3 × 평균 수명 {_x(lf['lifespan'], 0)}스텝 = 생애 일화 {_x(lf['eps'], 2)} · 손셈 s = 생애 일화 × (−D) = {_x(lf['s'], 4)}")
    kn = d["side"]["kin"]
    ag = d["side"].get("age", {})
    P(f"[서술] 친족 몫(피함/보통) {_x(kn['친족']['share_flee'], 3)}/{_x(kn['친족']['share_norm'], 3)} · D(피함−보통) 남 {_x(kn['남']['d'], 3)}(n {kn['남']['n']}) · 친족 "
      f"{_x(kn['친족']['d'], 3)}(n {kn['친족']['n']})")
    if ag:
        P(f"[서술] v 나이 사분위(금 {'/'.join(f'{x:.0f}' for x in ag['cuts'])})별 D(피함−보통): "
          + " · ".join(f"{_x(b['d'], 3)}(n {b['n']})" for b in ag["bins"]))
    r1 = d["r1"]
    if r1["ref"]:
        P(f"[r1 곁] 보통 무리의 진짜 일화: 친 스텝 수 평균 {_x(r1['hits'])} · v 죽음 몫(받개 분류) {_x(r1['dead_c'], 3)} — r1(손 규칙 없음): {r1['ref'][0]} · {r1['ref'][1]}"
          " (무리의 4할이 손 규칙이라 같지는 않다)")
    for tag, wd in (("지금 잣대", d["words"]), ("고친 잣대 꼴", d["words_t"])):
        P(f"[낱말 · {tag}] {wd['word']}" + (f"(위에서 {wd['line']}번째 줄)" if wd["line"] else "") + (f" — {wd['note']}" if wd["note"] else ""))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    ms = sub.add_parser("measure", help="체크포인트 → 원자료(npz · json)")
    ms.add_argument("ckpt", type=Path)
    ms.add_argument("--burn", type=int, default=3000)
    ms.add_argument("--seg", type=int, default=5000)
    ms.add_argument("--segs", type=int, default=6)
    ms.add_argument("--seed", type=int, default=SEED, help="도구 난수의 씨앗(무리 뽑기 · 헛 피함 제비)")
    ms.add_argument("--shares", type=lambda t: tuple(float(x) for x in t.split(",")), default=SHARES, metavar="a,b",
                    help="피하는 쪽 · 헛 피하는 쪽의 몫(나머지는 보통)")
    ms.add_argument("--every", type=int, default=10)
    ms.add_argument("--set", action="append", default=[], metavar="키=값", help="저장된 설정을 덮어쓴다(여러 번)")
    ms.add_argument("--json", type=Path, required=True)
    ms.add_argument("--npz", type=Path, required=True)
    rd = sub.add_parser("read", help="원자료 → 도구 확인 → 낱말 → 서술(주 세계 · 되풀이 세계)")
    rd.add_argument("files", type=Path, nargs="+", help="<npz> <json> 짝을 하나 또는 둘")
    rd.add_argument("--json", type=Path)
    rd.add_argument("--log", type=Path, nargs="*", default=[], help="measure의 표준 오류 로그(세계마다 하나 — 토막 줄 · 오류 줄을 센다)")
    a = ap.parse_args(argv)
    if a.cmd == "measure":
        if len(a.shares) != 2 or min(a.shares) < 0 or sum(a.shares) > 1.0:
            ap.error("--shares는 몫 둘(0 이상 · 합 1 이하)")
        from kkumteul import checkpoint as ckpt

        world, _ = ckpt.load(a.ckpt)                      # 저장된 설정 · 씨앗 그대로
        over = rt_.apply_sets(world, a.set)
        meta, arr = measure(world, a.burn, a.seg, a.segs, a.seed, a.shares, a.every, log=sys.stderr)
        meta.update(ckpt=a.ckpt.name, set=over)
        for p in (a.json, a.npz):
            p.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(a.npz, **arr)
        a.json.write_text(json.dumps(_clean(meta), indent=1, ensure_ascii=False, allow_nan=False))
        print(f"[재기] 줄 {len(arr['table'])} · 헛 일화 {len(arr['fake'])} · 피함이 걸린 수 {len(arr['trig'])} · 장부 잔차 비 {meta['ledger_rel']:.2e}"
              f" · {meta['t_total_s']:.0f}s")
        return 0
    if len(a.files) not in (2, 4):
        ap.error("<npz> <json> 짝을 하나 또는 둘 준다")
    pairs = [(a.files[i], a.files[i + 1]) for i in range(0, len(a.files), 2)]
    logs = list(a.log) + [None] * (len(pairs) - len(a.log))
    worlds = [analyze(n_, j_, lg, i) for i, ((n_, j_), lg) in enumerate(zip(pairs, logs))]
    if not all(w["check"]["ok"] for w in worlds):
        print("도구 확인 걸림 — 아래 낱말을 읽기 전에 걸린 줄부터 본다")
    for w, name in zip(worlds, ("주 세계", "되풀이 세계")):
        print_world(w, name)
    out = {"worlds": worlds}
    if len(worlds) == 2:
        same = worlds[0]["words"]["word"] == worlds[1]["words"]["word"]
        out["same"] = same
        print("[두 세계] " + (f"같은 낱말 — {worlds[0]['words']['word']}" if same else "두 세계가 갈린다"))
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(_clean(out), indent=1, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
