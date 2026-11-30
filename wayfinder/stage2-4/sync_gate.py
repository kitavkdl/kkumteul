"""때 맞춤 손 팔 관문(P19 엔진 판): 박자를 맞추는 손 무리가 같은 세계 안의 못 맞추는 무리보다 더 얻는가.
설계 `docs/superpowers/specs/2026-11-29-sync-prey-design.md`의 "손 팔 관문", 기준 · 예측은 develop 기록
(`sessions/develop/kkumteul-communication.md`의 "P19 엔진 판 — 손 팔 관문" 절 — 돌리기 전에 적었다).

    PYTHONPATH=. python wayfinder/stage2-4/sync_gate.py run <시작 상태.npz …> --arms base,clock,… --json-dir <폴더>
    PYTHONPATH=. python wayfinder/stage2-4/sync_gate.py judge <폴더>/*.json [--json <판정.json>]
둘째 관문(develop 기록 "P19 엔진 판 — 둘째 관문" 절 — 도구를 고치기 전에 적었다)
    … run <옛 시작 상태 여섯> --arms clock --set sync_bite=<세기> --blind --json-dir <사다리>/<세기>   세기 사다리(가림)
    … select <사다리>/*/clock.json [--json <고름.json>]      조건 두 값과 도구 확인 값만 읽어 세기를 고른다
    … run <새 시작 상태 여섯> --set sync_bite=<고른 세기> --rep0 6 --blind --json-dir <폴더>
    … judge2 <폴더>/*.json [--json <판정.json>] [--base-reason "<근거>"]   적어 둔 차례대로, 앞이 깨지면 뒤는 안 찍는다

판 r은 r번째 시작 상태를 **저장된 씨앗 그대로** 읽어 `sync_prey_enabled`만 켜고(값의 꼴은 팔대로) 이어 돌린다.
시작 때 산 개체를 도구 난수(seed + r)로 반반 나눠 태그 1 = A · 태그 2 = B를 붙인다(자손이 물려받는다 — 홀수면 하나는 태그 0).
모든 팔이 같은 시작 상태 · 같은 나눔을 쓴다. 예열 burn 스텝은 손 규칙만 돌리고 안 센다.

손 규칙 — 손 개체는 sync_channel에 켜는 스텝 +1 · 끄는 스텝 −1을 낸다. 켜는 스텝은 (스텝 + 제 박자 p) % 2 == 0.
도구는 스텝 사이에 엔진의 손 신호 칸(hand_sig)에 다음 스텝의 값을 적는다(죽은 칸 · 태그 0은 NaN = 뇌 그대로).
    clock   시계: p = 0
    random  무작위(모든 짝의 B): p = 개체 번호의 해시 한 비트(평생 고정 — 새 난수 없음)
    listen  듣고 고치기: 무작위처럼 시작. 깬 스텝 t에 들은 값 H(sync_channel의 앞 칸 + 뒤 칸 — 엔진의 듣기 커널을 그대로
            불러 읽는다)가 thr를 넘으면 t+1에 울리게 p를 고친다(음에는 안 움직임 · 번호와 스텝의 해시 동전 ½로만)
    cue     함께 보는 단서: "곁에서 누가 방금 먹었다" 칸이나 제 끼니가 0에서 양으로 넘어간 스텝 t에 울리게 p를 고친다(동전 없음)
팔 — base(손 안 댐) · clock(짝 1) · clock-f75 · clock-s50(값의 꼴, 서술) · listen(짝 2) ·
    listen-lag(음성 대조: 귀는 제자리, A의 반 — 번호 해시의 늦춤 비트 — 은 한 스텝 전에 들은 값으로 고친다. 박자가 두 스텝
               주기라 늦게 듣는 쪽은 곁의 다수와 반대 박자를 고른다 — 정보를 지우는 것이 아니라 반쪽에게 뒤집어 준다) ·
    listen-far(서술: H를 개체마다 다른 먼 자리 — 번호 해시로 정한 가로 · 세로 ¼~¾ 옮김 — 에서 들리는 값으로) ·
    listen-perm(서술: 스텝 사이에 깬 개체들의 낸 값을 서로 뒤바꾼다 — 곁의 둘은 같은 섞인 마당을 듣는다) · cue(짝 3)

읽는 값(판마다)
    D            처음 개체(시작 때 태그를 받은 개체)의 총섭취율 A ÷ B − 1. 총섭취 = 끼니(eaten 늘어난 양) + 한 입(sync_take)
    D_all        무리 전체(새끼 포함)의 같은 값
    d            한 입 차 = (A의 개체-스텝당 한 입 − B의) ÷ 처음 개체 전체의 끼니 섭취율
    M_A · M_B    같은 스텝 · 같은 사냥감 곁의 깬 같은 무리 둘이 같은 박자(둘 다 켬이거나 둘 다 끔)인 짝의 몫. 우연 0.5
    M_AB         A 하나 · B 하나 짝의 같은 값
    M_A_same · M_A_cross   같은 곁의 깬 A 짝을 늦춤 비트가 같은 짝 · 다른 짝으로 갈라 본 박자 일치율. listen-lag 팔에서
                 듣기가 박자를 정하면 같은 비트끼리는 높고 다른 비트끼리는 0.5 아래다(지문). 비트를 안 쓰는 팔에서는 둘이 같다
    M_A_world    곁과 무관하게 온 세계의 깬 A 둘이 같은 박자인 짝의 몫(서술) — 박자가 곳곳에서 따로 굳는지(M_A는 높고 이 값은
                 0.5 언저리) 온 세계가 한 박자로 모이는지(둘 다 높음)를 귀 옮김 팔과 함께 읽는다
    season       철별(rest · autumn · winter) D와 d
    그 밖(서술)  울림 횟수 · 곁에 머문 몫 · 빈 자리에 잘린 몫 · 몸이 모자라 줄인 스텝의 몫 · 사냥감 수와 몸 ·
                 처음 개체가 끝까지 산 몫 · 끝 무리의 A 몫 · 손 규칙의 걸림 · 고침 횟수(늦춤 비트별로도) · (귀 옮김 팔) 소리 밀도 ·
                 ring_n(깬 A 하나의 듣기 거리 안에서 그 채널에 |값| > thr를 낸 다른 개체 수 — RING_EVERY 스텝마다)
한 입은 스텝 앞의 칸 주인에게 돌린다(같은 스텝에 죽어도 센다). 끼니는 스텝 뒤에도 산 개체만 센다(P38의 읽기 그대로).

판정(develop 기록에 미리 적은 대로 — verdict). "가름"은 |평균| > 2 sd(판 간 표본 sd).
둘째 판정(verdict2)의 주 값은 ΔA = 그 팔의 끝 무리 A 몫 − **같은 판** 바탕 팔의 끝 A 몫(판 번호로 짝짓는다).
차례는 바탕 → 세기 확인 → 짝 1 → 짝 2 → 음성 대조이고, 앞에서 닫히면 뒤의 값은 판정에도 출력에도 json에도 안 싣는다.
기준 절이 안 적은 구석을 도구가 메운 것: ΔA가 음으로 갈리는데 D가 서면 낱말은 "값이 번식에 안 닿음"에 덧 줄 "맞추는 쪽이 준다" ·
팔마다 판 번호가 바탕과 다르거나 세기가 섞이면 "미완"(읽지 않는다) · 짝 2의 M이 못 미치면 음성 대조는 안 읽는다.

한계: 손 규칙은 듣기 · 단서를 쓰는 한 가지 방법(하한) · 한 체크포인트에서 이어 돌린 여섯 해 · 태그를 물려주므로 얻는 쪽이
창 안에서 조금 분다 · 반반 손 팔은 무리 전체의 신호 한 채널을 덮어쓴다.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase_sync as ps  # noqa: E402

A, B = 1, 2
N_G = 3                                    # 태그 0(손 안 댐 · 다시 뿌려진 개체) · A · B
SEASONS = ("rest", "autumn", "winter")
ARMS = {
    "base":        dict(a=None, b=None, shape="lin", ear="own"),
    "clock":       dict(a="clock", b="random", shape="lin", ear="own"),
    "clock-f75":   dict(a="clock", b="random", shape="f75", ear="own"),
    "clock-s50":   dict(a="clock", b="random", shape="s50", ear="own"),
    "listen":      dict(a="listen", b="random", shape="lin", ear="own"),
    "listen-lag":  dict(a="listen", b="random", shape="lin", ear="own", lag=True),
    "listen-far":  dict(a="listen", b="random", shape="lin", ear="far"),
    "listen-perm": dict(a="listen", b="random", shape="lin", ear="perm"),
    "cue":         dict(a="cue", b="random", shape="lin", ear="own"),
}
# 판정 문턱(임시 결정 — develop 기록)
D_MIN, M_MIN, M_DOWN = 0.02, 0.60, 0.55
M_SAME, M_CROSS = 0.60, 0.45               # 늦춤 팔의 지문: 같은 비트 짝은 이 위 · 다른 비트 짝은 이 아래
RING_EVERY = 10
BASE_BITE = (0.0005, 0.0025)
THR = 0.1
# 둘째 관문(임시 결정 — develop 기록 "P19 엔진 판 — 둘째 관문" 절)
LADDER = (0.075, 0.0375, 0.01875, 0.009375)        # 세기 사다리: 0.15의 ½ · ¼ · ⅛ · 1⁄16
CUT_MAX, CUT_BREAK = 0.05, 0.10                    # 조건 ①: 몸이 모자라 줄인 스텝의 몫(고를 때 · 새 판에서 닫는 문턱)
SHARE_RANGE = (0.05, 0.20)                         # 조건 ②: 무리 전체의 한 입 ÷ 끼니
DA_MIN = 0.03                                      # 주 값 ΔA의 문턱
BASE_BITE_AT, BASE_BAND = (0.0023, 0.15), (0.5, 1.5)   # 바탕의 한 입 ÷ 끼니: 세기 0.15에서 0.0023 — 세기에 비례 · 0.5~1.5배
PREY_MEAN_SLACK = 0.036                            # 수명 교대로 수가 주는 스텝(묶음 넷 × 아홉 스텝)까지: 평균 ≥ n_prey − 0.036
ARM_KEYS = ("sync_prey_enabled", "sync_shape", "sig_hand_enabled")   # 팔이 정하는 설정 — 덮어쓸 수 없다
EPS = 1e-12


# ---------------------------------------------------------------- 해시(세계 난수도 새 난수도 안 쓴다)
def mix64(v) -> np.ndarray:
    z = np.asarray(v).astype(np.uint64)
    with np.errstate(over="ignore"):
        z = (z + np.uint64(0x9E3779B97F4A7C15))
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return z ^ (z >> np.uint64(31))


def _salted(ids, salt: int) -> np.ndarray:
    with np.errstate(over="ignore"):
        return mix64(mix64(ids) + np.uint64(salt) * np.uint64(0xD6E8FEB86659FD93))


def _unit(h: np.ndarray) -> np.ndarray:
    return (h >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def beat_bit(ids) -> np.ndarray:
    """개체 번호 → 박자 0 · 1(평생 고정)."""
    return (_salted(ids, 1) >> np.uint64(40) & np.uint64(1)).astype(np.int64)


def coin(ids, step: int) -> np.ndarray:
    """개체 번호와 스텝 → 동전 ½."""
    return (_salted(ids, 1000 + int(step)) >> np.uint64(41) & np.uint64(1)).astype(bool)


def ear_shift(ids, w: float, h: float):
    """개체 번호 → 귀를 옮길 (dx, dy): 가로 · 세로 각각 세계 크기의 ¼~¾."""
    return (0.25 + 0.5 * _unit(_salted(ids, 2))) * w, (0.25 + 0.5 * _unit(_salted(ids, 3))) * h


def lag_bit(ids) -> np.ndarray:
    """개체 번호 → 한 스텝 늦게 듣는가(평생 고정 · 박자 비트 · 동전 · 귀 옮김과 다른 소금)."""
    return (_salted(ids, 4) >> np.uint64(42) & np.uint64(1)).astype(bool)


def split_half(rng, alive: np.ndarray) -> np.ndarray:
    """산 개체를 반반 A · B로(홀수면 하나는 0). 죽은 칸은 0."""
    tag = np.zeros(alive.shape[0], dtype=np.int32)
    idx = rng.permutation(np.flatnonzero(alive))
    m = len(idx) // 2
    tag[idx[:m]] = A
    tag[idx[m:2 * m]] = B
    return tag


# ---------------------------------------------------------------- 손 규칙(합성 자료로 시험한다)
def emit_value(t: int, p) -> np.ndarray:
    return np.where((int(t) + np.asarray(p)) % 2 == 0, 1.0, -1.0).astype(np.float32)


def listen_fix(p, t: int, H, awake, flip, thr: float = THR):
    """깬 스텝 t에 H > thr이면 t+1에 울리게: p = (t + 1) % 2. → (새 p, 걸림, 고침). 고침 = 동전 앞면이고 박자가 실제로 바뀜."""
    p = np.asarray(p).copy()
    armed = np.asarray(awake, bool) & (np.asarray(H) > thr)
    target = (int(t) + 1) % 2
    fixed = armed & np.asarray(flip, bool) & (p != target)
    p[fixed] = target
    return p, armed, fixed


def lagged(H, prev, lag) -> np.ndarray:
    """늦게 듣는 개체는 한 스텝 전에 들은 값을, 나머지는 지금 들은 값을."""
    return np.where(np.asarray(lag, bool), np.asarray(prev), np.asarray(H))


def ring_count(x, y, w: float, h: float, listeners, ringers, reach: float):
    """듣는 개체마다 reach 안(세계를 감아서)의 울린 다른 개체 수 → (합, 듣는 개체 수)."""
    li = np.flatnonzero(listeners)
    rj = np.flatnonzero(ringers)
    if len(li) == 0:
        return 0, 0
    dx = np.abs(np.asarray(x, float)[li, None] - np.asarray(x, float)[None, rj])
    dy = np.abs(np.asarray(y, float)[li, None] - np.asarray(y, float)[None, rj])
    dx, dy = np.minimum(dx, w - dx), np.minimum(dy, h - dy)
    near = (dx * dx + dy * dy <= reach * reach) & (li[:, None] != rj[None, :])
    return int(near.sum()), int(len(li))


def cue_fix(p, t: int, event, awake):
    """깬 스텝 t에 단서가 서면 바로 그 스텝에 울리게: p = t % 2. → (새 p, 고침)."""
    p = np.asarray(p).copy()
    hit = np.asarray(event, bool) & np.asarray(awake, bool)
    fixed = hit & (p != int(t) % 2)
    p[hit] = int(t) % 2
    return p, fixed


def season_of(cfg, t: int) -> int:
    """0 그 밖 · 1 가을 · 2 겨울."""
    if not cfg.season_enabled:
        return 0
    y = int(t) % cfg.season_period
    if y >= cfg.season_period - cfg.winter_len:
        return 2
    return 1 if y >= cfg.season_period - cfg.winter_len - cfg.autumn_len else 0


# ---------------------------------------------------------------- 박자 일치
def _c2(n: np.ndarray) -> int:
    return int((n * (n - 1) // 2).sum())


def pair_agreement(near, on, mask, n_slots: int):
    """같은 사냥감 곁(near ≥ 0)의 mask 개체 짝 가운데 같은 박자인 짝 → (같은 짝, 모든 짝)."""
    m = np.asarray(mask, bool) & (np.asarray(near) >= 0)
    nj, o = np.asarray(near)[m], np.asarray(on, bool)[m]
    n_on = np.bincount(nj[o], minlength=n_slots)
    n_off = np.bincount(nj[~o], minlength=n_slots)
    return _c2(n_on) + _c2(n_off), _c2(n_on + n_off)


def cross_agreement(near, on, mask_a, mask_b, n_slots: int):
    """A 하나 · B 하나 짝 가운데 같은 박자인 짝 → (같은 짝, 모든 짝)."""
    near, on = np.asarray(near), np.asarray(on, bool)
    c = []
    for m in (mask_a, mask_b):
        m = np.asarray(m, bool) & (near >= 0)
        c.append((np.bincount(near[m & on], minlength=n_slots), np.bincount(near[m & ~on], minlength=n_slots)))
    (a1, a0), (b1, b0) = c
    return int((a1 * b1 + a0 * b0).sum()), int(((a1 + a0) * (b1 + b0)).sum())


# ---------------------------------------------------------------- 듣기(엔진의 듣기 커널을 따로 둔 배열로 부른다)
def hear(world, ch: int, shift=None):
    """다음 스텝에 엔진이 뇌에 줄 값: (H = 채널 ch의 앞 칸 + 뒤 칸, saw = 곁에서 누가 방금 먹었다 칸). 세계에는 안 쓴다.
    shift = (dx, dy)를 주면 듣는 자리만 그만큼 옮긴다 — 소리를 안 내는 허깨비 청자를 옮긴 자리에 놓고 같은 커널을 부른다."""
    from kkumteul import kernels as k
    from kkumteul import stages as st
    from kkumteul.config import IN_HEAR, IN_SAWEAT

    s, cfg = world.s, world.cfg
    n = s.x.shape[0]
    gw, gh = int(world.ip[k.Q_GW]), int(world.ip[k.Q_GH])
    inv_cell = world.fp[k.P_INV_CELL]
    if shift is None:
        x, y, alive, heading, color, ate, sig = s.x, s.y, s.alive, s.heading, s.color, s.ate, s.sig
        m = n
    else:
        dx, dy = shift
        x = np.concatenate([s.x, ((s.x + dx) % cfg.world_w).astype(s.x.dtype)])
        y = np.concatenate([s.y, ((s.y + dy) % cfg.world_h).astype(s.y.dtype)])
        x[n:][x[n:] >= cfg.world_w] = 0.0                    # 반올림으로 끝에 닿은 값
        y[n:][y[n:] >= cfg.world_h] = 0.0
        alive = np.concatenate([s.alive, s.alive])
        heading = np.concatenate([s.heading, s.heading])
        color = np.concatenate([s.color, s.color])
        ate = np.concatenate([s.ate, np.zeros_like(s.ate)])
        sig = np.concatenate([s.sig, np.zeros_like(s.sig)])
        m = 2 * n
    a_start = np.zeros(gw * gh + 1, dtype=s.a_start.dtype)
    a_items = np.zeros(m, dtype=s.a_items.dtype)
    cursor = np.zeros(gw * gh, dtype=s.cursor.dtype)
    obs = np.zeros((m, s.obs.shape[1]), dtype=s.obs.dtype)
    k.build_grid(x, y, alive, inv_cell, gw, gh, a_start, a_items, cursor)
    st._social_sense_par(world.fs, world.isp, alive, x, y, heading, color, ate, sig, obs, a_start, a_items)
    base = int(world.isp[st.I_STAGE_IN])
    H = obs[m - n:, base + IN_HEAR + 2 * ch] + obs[m - n:, base + IN_HEAR + 2 * ch + 1]
    return H.astype(np.float64), obs[m - n:, base + IN_SAWEAT].astype(np.float64)


class Hand:
    """스텝 사이에 불러 다음 스텝의 손 신호를 엔진 칸에 적는다. p는 칸마다의 박자(칸의 개체가 바뀌면 번호 해시로 다시)."""

    def __init__(self, world, arm: str, seed: int = 0, thr: float = THR, spec: dict | None = None):
        """spec을 주면 ARMS[arm] 대신 그 규칙을 쓴다(침입 시험 — b가 "clock"이면 B도 박자 0 · "shift"면 박자 1로 붙든다)."""
        self.world, self.arm, self.spec, self.thr = world, arm, (ARMS[arm] if spec is None else spec), thr
        if self.spec["a"] is not None and not world.cfg.sig_hand_enabled:
            raise ValueError("손 팔은 sig_hand_enabled를 켠 세계여야 한다")
        n = world.s.x.shape[0]
        self.ch = int(world.cfg.sync_channel)
        self.p = np.zeros(n, dtype=np.int64)
        self.p_id = np.full(n, -1, dtype=np.int64)
        self.prev_saw = np.zeros(n)
        self.prev_ate = np.zeros(n)
        self.bit = np.zeros(n, dtype=bool)                   # 늦춤 비트(번호 해시 — 비트별 셈에는 모든 팔이 쓴다)
        self.lag = np.zeros(n, dtype=bool)                   # 실제로 늦게 듣는가(늦춤 팔에서만 bit와 같다)
        self.h_prev = np.zeros(n)                            # 한 스텝 전에 들은 값(칸의 주인이 바뀌면 0)
        self.rng = np.random.default_rng([seed, 5151])       # 마당 섞기만 — 세계 난수와 무관
        self.stats = {"armed": 0, "fixes": 0, "events": 0, "awake_a": 0, "h_abs": 0.0, "h_over": 0,
                      "own_h_abs": 0.0, "own_h_over": 0, "awake_a_lag0": 0, "awake_a_lag1": 0, "fixes_lag0": 0,
                      "fixes_lag1": 0, "ring_sum": 0, "ring_obs": 0}

    def write(self) -> None:
        if self.spec["a"] is None:
            return
        world, s, st_ = self.world, self.world.s, self.stats
        t, ch = int(world.step_no), self.ch
        alive = s.alive
        fresh = alive & (self.p_id != s.ids)
        self.p[fresh] = beat_bit(s.ids[fresh])
        self.prev_saw[fresh] = 0.0
        self.prev_ate[fresh] = 0.0
        self.bit[fresh] = lag_bit(s.ids[fresh])
        self.lag[fresh] = self.bit[fresh] if self.spec.get("lag") else False
        self.h_prev[fresh] = 0.0
        self.p_id[alive] = s.ids[alive]
        awake = alive & (s.asleep <= 0.0)
        is_a = alive & (s.tag == A)
        rule = self.spec["a"]
        if rule == "clock":
            self.p[is_a] = 0
        elif rule == "listen":
            ear = self.spec["ear"]
            if ear == "perm":
                idx = np.flatnonzero(awake)
                s.sig[idx, ch] = s.sig[self.rng.permutation(idx), ch]
            H, _ = hear(world, ch)
            if ear == "far":
                st_["own_h_abs"] += float(np.abs(H[is_a & awake]).sum())
                st_["own_h_over"] += int((H[is_a & awake] > self.thr).sum())
                H, _ = hear(world, ch, shift=ear_shift(s.ids, world.cfg.world_w, world.cfg.world_h))
            if self.spec.get("lag"):
                H, self.h_prev = lagged(H, self.h_prev, self.lag), H
            m = is_a & awake
            st_["awake_a"] += int(m.sum())
            st_["h_abs"] += float(np.abs(H[m]).sum())
            st_["h_over"] += int((H[m] > self.thr).sum())
            p2, armed, fixed = listen_fix(self.p, t, H, m, coin(s.ids, t), self.thr)
            self.p = p2
            st_["armed"] += int(armed.sum())
            st_["fixes"] += int(fixed.sum())
            for q in (0, 1):
                st_[f"awake_a_lag{q}"] += int((m & (self.bit == bool(q))).sum())
                st_[f"fixes_lag{q}"] += int((fixed & (self.bit == bool(q))).sum())
            if t % RING_EVERY == 0:
                tot, n_l = ring_count(s.x, s.y, world.cfg.world_w, world.cfg.world_h, m,
                                      alive & (np.abs(s.sig[:, ch]) > self.thr), world.cfg.hear_range)
                st_["ring_sum"] += tot
                st_["ring_obs"] += n_l
        elif rule == "cue":
            _, saw = hear(world, ch)
            ate = s.ate.astype(np.float64)
            event = ((saw > 0.0) & (self.prev_saw <= 0.0)) | ((ate > 0.0) & (self.prev_ate <= 0.0))
            m = is_a & awake
            st_["awake_a"] += int(m.sum())
            st_["events"] += int((event & m).sum())
            self.p, fixed = cue_fix(self.p, t, event, m)
            st_["fixes"] += int(fixed.sum())
            self.prev_saw[alive] = saw[alive]
            self.prev_ate[alive] = ate[alive]
        if self.spec.get("b") in ("clock", "shift"):         # B도 시계(침입 시험): 박자 0이거나 반 칸 민 1
            self.p[alive & (s.tag == B)] = 0 if self.spec["b"] == "clock" else 1
        s.hand_sig[:, ch] = np.nan                           # 죽은 칸 · 태그 0의 낡은 값은 스텝마다 다시 덮는다
        tagged = alive & ((s.tag == A) | (s.tag == B))
        s.hand_sig[tagged, ch] = emit_value(t, self.p[tagged])


# ---------------------------------------------------------------- 셈
class Tally:
    """스텝마다 무리(태그 0 · A · B) × 철별 개체-스텝 · 끼니 · 한 입과 박자 일치를 센다. 만든 때 산 개체가 처음 개체다."""

    def __init__(self, world):
        from kkumteul import animals as an
        from kkumteul import kernels as kn
        self.world, self.an, self.c_killed = world, an, kn.C_PREY_KILLED
        self.prey_killed = 0                                 # 센 창 안에서 사냥으로 죽은 사냥감 수
        s = world.s
        self.ch = int(world.cfg.sync_channel)
        z = lambda: np.zeros((len(SEASONS), N_G))            # noqa: E731
        self.astep_s, self.astep_f_s, self.meal_s, self.meal_f_s, self.bite_s, self.bite_f_s = (z() for _ in range(6))
        self.awake, self.pulse, self.near, self.same_steps = (np.zeros(N_G) for _ in range(4))
        self.pair_same, self.pair_tot = np.zeros(N_G, dtype=np.int64), np.zeros(N_G, dtype=np.int64)
        self.world_same, self.world_tot = np.zeros(N_G, dtype=np.int64), np.zeros(N_G, dtype=np.int64)
        self.cross_same = self.cross_tot = 0
        self.lag_same, self.lag_tot = np.zeros(2, dtype=np.int64), np.zeros(2, dtype=np.int64)   # A 짝: 같은 비트 · 다른 비트
        self.bite_unmatched = 0.0
        self.births = np.zeros(N_G, dtype=np.int64)          # 센 창 안에서 칸에 새로 든 개체(무리별)
        self.pop_c0 = None                                   # 센 창 첫 스텝 앞의 무리별 수
        self.steps = self.body_cut_steps = 0
        self.prey_n, self.prey_body, self.prey_n_min = 0, 0.0, None
        self.f_alive, self.f_ids = s.alive.copy(), s.ids.copy()
        self.pop0 = self._pop()
        self.tot0 = None
        self.remember()

    astep = property(lambda self: self.astep_s.sum(axis=0))
    astep_f = property(lambda self: self.astep_f_s.sum(axis=0))
    meal = property(lambda self: self.meal_s.sum(axis=0))
    meal_f = property(lambda self: self.meal_f_s.sum(axis=0))
    bite = property(lambda self: self.bite_s.sum(axis=0))
    bite_f = property(lambda self: self.bite_f_s.sum(axis=0))

    def _tag(self):
        t = self.world.s.tag
        return np.where((t == A) | (t == B), t, 0)

    def _pop(self):
        s, tag = self.world.s, self._tag()
        return [int((s.alive & (tag == g)).sum()) for g in range(N_G)]

    def founders_left(self):
        s, tag = self.world.s, self._tag()
        f = s.alive & self.f_alive & (s.ids == self.f_ids)
        return [int((f & (tag == g)).sum()) for g in range(N_G)]

    def remember(self) -> None:
        s = self.world.s
        self.p_alive, self.p_ids, self.p_eaten, self.p_tag = s.alive.copy(), s.ids.copy(), s.eaten.copy(), self._tag()
        self.p_tot = s.sync_tot.copy()
        self.p_killed = int(s.counters[self.c_killed])

    def update(self, count: bool = True) -> None:
        """world.step() 바로 뒤에 부른다. count가 거짓이면(예열) 기억만 새로 한다."""
        if count:
            self._count()
        self.remember()

    def _count(self) -> None:
        world, s, an = self.world, self.world.s, self.an
        if self.tot0 is None:
            self.tot0 = self.p_tot.copy()
            self.pop_c0 = [int((self.p_alive & (self.p_tag == g)).sum()) for g in range(N_G)]
        sea = season_of(world.cfg, world.step_no - 1)
        alive, tag = s.alive, self._tag()
        same = alive & self.p_alive & (s.ids == self.p_ids)
        new = alive & ~same
        dm = np.where(same, s.eaten - self.p_eaten, np.where(new, s.eaten, 0.0))
        f_now = alive & self.f_alive & (s.ids == self.f_ids)
        f_pre = self.p_alive & self.f_alive & (self.p_ids == self.f_ids)
        take = s.sync_take
        ok = (take > 0.0) & self.p_alive & (s.sync_take_id == self.p_ids)
        self.bite_unmatched += float(take[(take > 0.0) & ~ok].sum())
        awake = same & (s.asleep <= 0.0)                     # 신호를 낸 스텝에 깨어 있었다(잠은 생각 직후에만 바뀐다)
        on = s.own_sig[:, self.ch] > 0.0
        n_an = s.an_alive.shape[0]
        for g in range(N_G):
            m = alive & (tag == g)
            self.astep_s[sea, g] += m.sum()
            self.births[g] += (new & (tag == g)).sum()
            self.astep_f_s[sea, g] += (m & f_now).sum()
            self.meal_s[sea, g] += float(dm[m].sum())
            self.meal_f_s[sea, g] += float(dm[m & f_now].sum())
            b = ok & (self.p_tag == g)
            self.bite_s[sea, g] += float(take[b].sum())
            self.bite_f_s[sea, g] += float(take[b & f_pre].sum())
            ms = same & (tag == g)
            self.same_steps[g] += ms.sum()
            self.near[g] += (ms & (s.sync_near >= 0)).sum()
            self.awake[g] += (ms & awake).sum()
            self.pulse[g] += int(s.sync_pulse[ms].sum())
            ps_, pt = pair_agreement(s.sync_near, on, awake & (tag == g), n_an)
            self.pair_same[g] += ps_
            self.pair_tot[g] += pt
            ws, wt = pair_agreement(np.zeros(len(on), dtype=np.int64), on, awake & (tag == g), 1)   # 곁과 무관: 온 세계가 한 원
            self.world_same[g] += ws
            self.world_tot[g] += wt
        cs, ct = cross_agreement(s.sync_near, on, awake & (tag == A), awake & (tag == B), n_an)
        self.cross_same += cs
        self.cross_tot += ct
        bit, ma = lag_bit(s.ids), awake & (tag == A)
        for q in (False, True):
            ps_, pt = pair_agreement(s.sync_near, on, ma & (bit == q), n_an)
            self.lag_same[0] += ps_
            self.lag_tot[0] += pt
        cs, ct = cross_agreement(s.sync_near, on, ma & ~bit, ma & bit, n_an)
        self.lag_same[1] += cs
        self.lag_tot[1] += ct
        prey = s.an_alive & (s.an_kind == an.ANIMAL_PREY)
        npy = int(prey.sum())
        self.prey_n += npy
        self.prey_n_min = npy if self.prey_n_min is None else min(self.prey_n_min, npy)
        self.prey_body += float(s.an_energy[prey].mean()) if npy else 0.0
        if s.sync_tot[an.ST_BODY_CUT] > self.p_tot[an.ST_BODY_CUT]:
            self.body_cut_steps += 1
        self.prey_killed += int(s.counters[self.c_killed]) - self.p_killed
        self.steps += 1


def _ratio(a, b):
    return float(a) / float(b) if b else None


def rep_values(t: dict) -> dict:
    """셈(무리별 목록 astep_f · meal_f · bite_f · astep · meal · bite) → D · D_all · d · bite_share."""
    af, mf, bf = (np.asarray(t[key], dtype=float) for key in ("astep_f", "meal_f", "bite_f"))
    a, m, b = (np.asarray(t[key], dtype=float) for key in ("astep", "meal", "bite"))

    def ratio(aa, mm, bb):
        if aa[A] <= 0 or aa[B] <= 0 or (mm[B] + bb[B]) <= 0:
            return None
        return ((mm[A] + bb[A]) / aa[A]) / ((mm[B] + bb[B]) / aa[B]) - 1.0

    d = None
    if af[A] > 0 and af[B] > 0 and mf.sum() > 0:
        d = (bf[A] / af[A] - bf[B] / af[B]) / (mf.sum() / af.sum())
    return {"D": ratio(af, mf, bf), "D_all": ratio(a, m, b), "d": d, "bite_share": _ratio(b.sum(), m.sum())}


def run_world(world, arm: str, seed: int, burn: int = 200, steps: int = 4000, log=None, spec: dict | None = None,
              trace_every: int = 0) -> dict:
    """태그가 붙은 세계를 예열 burn + 센 스텝 steps만큼 굴리며 손 규칙을 적고 센다.
    trace_every > 0이면 센 스텝 0 · trace_every · 2 × trace_every · …에서 [센 스텝, A 수, B 수]를 trace에 남긴다."""
    an = __import__("kkumteul.animals", fromlist=["animals"])
    s = world.s
    hand = Hand(world, arm, seed, spec=spec)
    tally = Tally(world)
    trace = []
    if trace_every > 0 and burn == 0:
        trace.append([0, tally.pop0[A], tally.pop0[B]])
    t0 = time.time()
    for i in range(burn + steps):
        hand.write()
        world.step()
        tally.update(count=i >= burn)
        c = i + 1 - burn
        if trace_every > 0 and c >= 0 and c % trace_every == 0:
            pop = tally._pop()
            trace.append([c, pop[A], pop[B]])
        if log is not None and (i + 1) % 1000 == 0:
            print(f"  {arm}: {i + 1}/{burn + steps} · 개체 {int(s.alive.sum())} · {time.time() - t0:.0f}s", file=log, flush=True)
    tot = s.sync_tot - (tally.tot0 if tally.tot0 is not None else s.sync_tot)
    out = {"arm": arm, "shape": hand.spec["shape"], "burn": burn, "steps": tally.steps, "pop0": tally.pop0,
           "pop1": tally._pop(), "n_prey": int(world.cfg.n_prey)}
    if trace_every > 0:
        out["trace"] = trace
    if tally.pop_c0 is not None:
        out["births"] = [int(x) for x in tally.births]
        out["deaths"] = [int(c0 + b - p1) for c0, b, p1 in zip(tally.pop_c0, tally.births, out["pop1"])]
        out["birth_rate"] = [_ratio(b, a) for b, a in zip(out["births"], tally.astep)]
        out["death_rate"] = [_ratio(d, a) for d, a in zip(out["deaths"], tally.astep)]
    lists = {key: getattr(tally, key).tolist() for key in ("astep_f", "meal_f", "bite_f", "astep", "meal", "bite")}
    out.update(lists)
    out.update(rep_values(lists))
    out["season"] = {}
    for q, name in enumerate(SEASONS):
        v = rep_values({key: getattr(tally, key + "_s")[q] for key in lists})
        out["season"][name] = {"D": v["D"], "d": v["d"], "astep_f": tally.astep_f_s[q].tolist()}
    out["M_A"], out["M_B"] = _ratio(tally.pair_same[A], tally.pair_tot[A]), _ratio(tally.pair_same[B], tally.pair_tot[B])
    out["M_AB"] = _ratio(tally.cross_same, tally.cross_tot)
    out["M_A_same"] = _ratio(tally.lag_same[0], tally.lag_tot[0])
    out["M_A_cross"] = _ratio(tally.lag_same[1], tally.lag_tot[1])
    out["pairs_A_same"], out["pairs_A_cross"] = int(tally.lag_tot[0]), int(tally.lag_tot[1])
    out["M_A_world"] = _ratio(tally.world_same[A], tally.world_tot[A])
    out["M_B_world"] = _ratio(tally.world_same[B], tally.world_tot[B])
    out["pairs_A"], out["pairs_B"], out["pairs_AB"] = int(tally.pair_tot[A]), int(tally.pair_tot[B]), int(tally.cross_tot)
    out["pulse_rate"] = [_ratio(tally.pulse[g], tally.awake[g]) for g in range(N_G)]
    out["awake_share"] = [_ratio(tally.awake[g], tally.same_steps[g]) for g in range(N_G)]
    out["near_share"] = [_ratio(tally.near[g], tally.same_steps[g]) for g in range(N_G)]
    out["room_cut_share"] = _ratio(tot[an.ST_ROOM_CUT], tot[an.ST_WANT])
    out["body_cut_step_share"] = _ratio(tally.body_cut_steps, tally.steps)
    out["take_engine"], out["bite_unmatched"] = float(tot[an.ST_TAKE]), tally.bite_unmatched
    out["prey_n_mean"], out["prey_n_min"] = _ratio(tally.prey_n, tally.steps), tally.prey_n_min
    out["prey_body_mean"] = _ratio(tally.prey_body, tally.steps)
    out["prey_killed"], out["sync_bite"] = int(tally.prey_killed), float(world.cfg.sync_bite)
    out["founder_surv"] = [_ratio(a, b) for a, b in zip(tally.founders_left(), tally.pop0)]
    p1 = out["pop1"]
    out["a_share_end"] = _ratio(p1[A], p1[A] + p1[B])
    hs = dict(hand.stats)
    aw = hs["awake_a"]
    hs.update({"armed_share": _ratio(hs["armed"], aw), "fix_rate": _ratio(hs["fixes"], aw),
               "h_abs_mean": _ratio(hs["h_abs"], aw), "h_over_share": _ratio(hs["h_over"], aw),
               "own_h_abs_mean": _ratio(hs["own_h_abs"], aw), "own_h_over_share": _ratio(hs["own_h_over"], aw),
               "fix_rate_lag0": _ratio(hs["fixes_lag0"], hs["awake_a_lag0"]),
               "fix_rate_lag1": _ratio(hs["fixes_lag1"], hs["awake_a_lag1"]),
               "ring_n": _ratio(hs["ring_sum"], hs["ring_obs"])})
    out["hand"] = hs
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    out["ledger_rel"] = abs(bal["residual"]) / den if den > 0 else 0.0
    out["state_hash"] = world.state_hash()
    out["t_s"] = time.time() - t0
    return out


def check_extra(extra) -> list:
    """덮어쓸 설정(k=v 목록)을 본다. 팔이 정하는 설정은 거절한다."""
    out = []
    for item in extra:
        key, sep, _ = str(item).partition("=")
        if not sep or not key.strip():
            raise ValueError(f"덮어쓸 설정은 k=v 꼴이어야 한다: {item}")
        if key.strip() in ARM_KEYS:
            raise ValueError(f"{key.strip()}는 팔이 정한다 — 덮어쓸 수 없다")
        out.append(str(item))
    return out


def run_rep(path: Path, rep: int, arm: str, seed: int = 9500, burn: int = 200, steps: int = 4000, log=None,
            extra=()) -> dict:
    from kkumteul import checkpoint as ckpt

    spec = ARMS[arm]
    over = ["sync_prey_enabled=true", f"sync_shape={spec['shape']}"]
    if spec["a"] is not None:
        over.append("sig_hand_enabled=true")
    over += check_extra(extra)
    world, _ = ckpt.load(path, ckpt.read_config(path).with_overrides(over))
    s = world.s
    if world.cfg.norm_enabled or world.cfg.teach_enabled:
        raise ValueError("규범 · 가르침이 켜진 세계는 태그가 장치에 닿는다 — 이 도구로 재지 않는다")
    if int(np.abs(s.tag[s.alive]).max(initial=0)) != 0:
        raise ValueError("체크포인트에 이미 태그가 붙어 있다")
    start = int(world.step_no)
    s.tag[:] = split_half(np.random.default_rng(seed + rep), s.alive)
    out = run_world(world, arm, seed + rep, burn, steps, log)
    out.update({"rep": rep, "seed": seed + rep, "ckpt": Path(path).name, "start_step": start})
    return out


# ---------------------------------------------------------------- 요약과 판정
def summarize(reps: list) -> dict:
    out = {"n": len(reps), "n_prey": reps[0].get("n_prey")}
    for key in ("D", "D_all", "d"):
        out[key] = ps.msd([r.get(key) for r in reps], True)
    for key in ("M_A", "M_A_same", "M_A_cross"):
        out[key + "_off"] = ps.msd([None if r.get(key) is None else r[key] - 0.5 for r in reps], True)
    for key in ("M_A", "M_B", "M_AB", "M_A_same", "M_A_cross", "M_A_world", "M_B_world", "bite_share", "prey_n_min", "prey_n_mean", "prey_body_mean", "ledger_rel",
                "room_cut_share", "body_cut_step_share", "a_share_end", "bite_unmatched"):
        if any(key in r for r in reps):
            out[key] = ps.msd([r.get(key) for r in reps])
    for key in ("pulse_rate", "awake_share", "near_share", "founder_surv"):
        if all(key in r for r in reps):
            out[key] = [ps.msd([r[key][g] for r in reps]) for g in range(N_G)]
    hand_keys = sorted({k_ for r in reps for k_ in r.get("hand", {})})
    for key in hand_keys:
        out[key] = ps.msd([r["hand"].get(key) for r in reps])
    out["season"] = {name: {key: ps.msd([r["season"][name].get(key) for r in reps], True) for key in ("D", "d")}
                     for name in SEASONS if all("season" in r for r in reps)}
    return out


def _stands(v: dict | None, floor: float) -> bool:
    return bool(v and v.get("mean") is not None and v["mean"] >= floor and v.get("split"))


def _m_stands(a: dict) -> bool:
    m, off = a.get("M_A", {}), a.get("M_A_off", {})
    return bool(m.get("mean") is not None and m["mean"] >= M_MIN and off.get("split") and off.get("mean", 0.0) > 0.0)


def _fingerprint(lag: dict) -> bool:
    """늦춤 팔의 지문: 같은 비트 짝은 M_SAME 이상 · 다른 비트 짝은 M_CROSS 이하 · 둘 다 0.5에서 갈림."""
    same, cross = lag.get("M_A_same", {}), lag.get("M_A_cross", {})
    s_off, c_off = lag.get("M_A_same_off", {}), lag.get("M_A_cross_off", {})
    if same.get("mean") is None or cross.get("mean") is None:
        return False
    return bool(same["mean"] >= M_SAME and cross["mean"] <= M_CROSS and s_off.get("split") and c_off.get("split")
                and s_off.get("mean", 0.0) > 0.0 and c_off.get("mean", 0.0) < 0.0)


def verdict(arms: dict) -> dict:
    """팔별 요약(summarize) → 미리 적은 판정. 없는 팔의 칸은 None이고 닫는 낱말은 "미완"이다.
    음성 대조는 listen-lag(제자리 · 늦춤 반반), listen-far(귀 옮김)는 서술이라 닫는 낱말을 안 바꾼다."""
    v = {"base": None, "pair1": None, "pair2": None, "control": None, "far": None, "perm": None, "pair3": None,
         "word": None, "notes": []}
    base = arms.get("base")
    if base is not None:
        bad = []
        share = base.get("bite_share", {}).get("mean")
        if share is None or not (BASE_BITE[0] <= share <= BASE_BITE[1]):
            bad.append(f"한 입이 끼니의 {share} — 범위 {BASE_BITE[0]}~{BASE_BITE[1]} 밖")
        if base.get("prey_n_min", {}).get("mean") != base.get("n_prey"):
            bad.append("사냥감 수가 줄어든 스텝이 있다")
        if (base.get("ledger_rel", {}).get("mean") or 0.0) > 1e-6:
            bad.append("장부 잔차")
        v["base"] = "맞음" if not bad else "벗어남 — " + " · ".join(bad)
    missing = [name for name in ("base", "clock", "listen", "listen-lag") if name not in arms]
    c = arms.get("clock")
    if c is None:
        v["word"] = "미완 — 팔 없음: " + ", ".join(missing)
        return v
    if (c.get("M_A", {}).get("mean") or 0.0) < 0.999:
        v["notes"].append("시계 팔의 M이 1.0이 아니다 — 도구 확인")
    d_ok = _stands(c.get("d"), D_MIN)
    D = c.get("D", {})
    if _stands(D, D_MIN):
        v["pair1"] = "선다"
    elif not d_ok:
        v["pair1"] = "도구 깨짐 — 값이 안 간다"
    elif c.get("n", 0) < 12 and (D.get("mean") or 0.0) > 0.0 and not D.get("split"):
        v["pair1"] = "판 여섯 더"
    else:
        v["pair1"] = "도구 깨짐 — 값은 가나 섭취의 흩어짐에 묻힌다"
        if D.get("split") and (D.get("mean") or 0.0) > 0.0:
            v["notes"].insert(0, "짝 1의 D가 양으로 갈리나 +2% 아래다(더할 조건이 아니라 미리 적은 낱말로 닫음)")
    if v["pair1"] != "선다":
        v["word"] = "판 여섯 더(짝 1)" if v["pair1"] == "판 여섯 더" else "도구 깨짐"
        return v
    p = arms.get("listen-perm")
    if p is not None:
        v["perm"] = ("소리 마당을 섞는 대조는 '들어서'를 거짓으로 기각할 수 있다 — 갈래의 섞기를 귀 옮김 꼴로"
                     if (p.get("M_A", {}).get("mean") or 0.0) >= M_MIN else "지금 섞기 그대로")
    q = arms.get("cue")
    if q is not None:
        v["pair3"] = "공통 단서로 박자를 거는 길이 있다" if _m_stands(q) else "이 단서로는 안 선다"
    li, lag, far = arms.get("listen"), arms.get("listen-lag"), arms.get("listen-far")
    if li is None:
        v["word"] = "미완 — 팔 없음: " + ", ".join(missing)
        return v
    m_ok, val_ok = _m_stands(li), _stands(li.get("D"), D_MIN)
    v["pair2"] = ("들어서는 못 닿음" if not m_ok else
                  "박자가 듣기로 맞고 값도 선다" if val_ok else "들어서 맞추나 값은 B와 못 가른다")
    if far is not None:
        mw, fm, fw = (x.get("mean") for x in (li.get("M_A_world", {}), far.get("M_A", {}), far.get("M_A_world", {})))
        where = "온 세계로 모임" if mw is not None and mw >= M_DOWN else "지역마다(온 세계 일치는 0.5 언저리)"
        v["far"] = (f"서술 — {where}: 짝 2의 온 세계 일치 {_num(mw)} · 귀 옮김 팔의 곁 M {_num(fm)}"
                    f" · 온 세계 일치 {_num(fw)}")
    if lag is not None:
        # 무효 조건은 곁에서 울린 개체 수(부호 무시)로 본다 — 걸림(H > thr인 스텝 수)은 엇박 반반이 서로 지워 줄 수 있어 서술로만
        r_lag, r_li = lag.get("ring_n", {}).get("mean"), li.get("ring_n", {}).get("mean")
        if r_lag is not None and r_li and r_lag < 0.5 * r_li:
            v["control"] = "무효 — 곁에서 울린 개체 수가 짝 2의 절반 아래"
        elif (lag.get("M_A", {}).get("mean") or 1.0) >= M_DOWN:
            v["control"] = "안 내려옴"
        else:
            v["control"] = "내려옴 — 지문까지 섬" if _fingerprint(lag) else "내려옴, 지문 없음"
    if not m_ok:
        v["word"] = "들어서는 못 닿음"
    elif lag is None:
        v["word"] = "미완 — 팔 없음: listen-lag"
    elif v["control"].startswith("무효"):
        v["word"] = "음성 대조 무효"
    elif v["control"] == "안 내려옴":
        v["word"] = "듣기가 아님"
    elif v["control"] == "내려옴, 지문 없음":
        v["word"] = "음성 대조 지문 없음"
    else:
        v["word"] = "통과" if val_ok else "박자만 통과"
    return v


def _num(x) -> str:
    return "—" if x is None else f"{x:.3f}"


# ---------------------------------------------------------------- 둘째 관문: 세기 고르기와 판정
def _same(a, b) -> bool:
    return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=EPS)


def select(reps: list, n: int = 6, arm: str = "clock", ladder=LADDER) -> dict:
    """세기 사다리의 판 목록(시계 팔만 — 침입 시험은 arm · ladder를 준다) → 세기별 조건 두 값 · 도구 확인 값과 고른 세기
    (둘 다 맞는 가장 큰 값). A와 B의 차(D · d · A 몫 · M)는 읽지도 내지도 않는다. 눈금이나 판이 비면 고르지 않는다("미완")."""
    out = {"rows": [], "chosen": None, "word": None, "notes": []}
    bad = []
    if any(r.get("arm") != arm for r in reps):
        bad.append("시계 팔이 아닌 판이 섞였다" if arm == "clock" else f"{arm} 팔이 아닌 판이 섞였다")
    if any(r.get("sync_bite") is None or r.get("prey_killed") is None for r in reps):
        bad.append("세기 · 죽은 수가 안 적힌 판(옛 도구의 결과)")
    known = [r for r in reps if r.get("sync_bite") is not None]
    if any(not any(_same(r["sync_bite"], b) for b in ladder) for r in known):
        bad.append("사다리에 없는 세기의 판")
    rep_sets = []
    for bite in sorted(ladder, reverse=True):
        rr = [r for r in known if _same(r["sync_bite"], bite)]
        ids = {r.get("rep") for r in rr}
        if len(rr) != n or len(ids) != n:
            bad.append(f"세기 {bite}: 판 {len(rr)}개(있어야 할 수 {n})")
            continue
        rep_sets.append(ids)
        cut = ps.msd([r.get("body_cut_step_share") for r in rr])
        share = ps.msd([r.get("bite_share") for r in rr])
        if cut.get("n") != n or share.get("n") != n:
            bad.append(f"세기 {bite}: 조건 값이 빈 판")
            continue
        ok_cut = bool(cut["mean"] <= CUT_MAX + EPS)
        ok_share = bool(SHARE_RANGE[0] - EPS <= share["mean"] <= SHARE_RANGE[1] + EPS)
        mins = [r.get("prey_n_min") for r in rr if r.get("prey_n_min") is not None]
        out["rows"].append({
            "sync_bite": bite, "n": n, "body_cut_step_share": cut, "bite_share": share, "ok_cut": ok_cut,
            "ok_share": ok_share, "ok": ok_cut and ok_share,
            "prey_n_mean": ps.msd([r.get("prey_n_mean") for r in rr]), "prey_n_min": min(mins) if mins else None,
            "prey_killed": sum(int(r.get("prey_killed") or 0) for r in rr),
            "prey_body_mean": ps.msd([r.get("prey_body_mean") for r in rr]),
            "room_cut_share": ps.msd([r.get("room_cut_share") for r in rr]),
            "ledger_rel_max": max(float(r.get("ledger_rel") or 0.0) for r in rr)})
    if any(x != rep_sets[0] for x in rep_sets[1:]):
        bad.append("세기마다 판 번호가 다르다")
    if bad:
        out["word"] = "미완 — " + " · ".join(bad)
        return out
    fit = [row["sync_bite"] for row in out["rows"] if row["ok"]]
    if fit:
        out["chosen"], out["word"] = max(fit), "고름"
    else:
        out["word"] = "세기 없음 — 이 세계에서 박자의 값은 사냥감 몸에 묶여서만 선다"
    return out


def _paired(reps: list, base: list, key: str = "a_share_end") -> dict:
    """같은 판 번호끼리 그 팔의 값 − 바탕 팔의 값. 판 간 평균 ± 표본 sd와 가름."""
    b = {r["rep"]: r.get(key) for r in base}
    return ps.msd([None if r.get(key) is None or b.get(r["rep"]) is None else r[key] - b[r["rep"]] for r in reps], True)


def verdict2(by_arm: dict, base_reason: str | None = None, n: int = 6, first_rep: int = 6) -> dict:
    """팔별 판 목록 → 둘째 관문의 판정. 차례: 바탕 → 세기 확인 → 짝 1 → 짝 2 → 음성 대조.
    앞에서 닫히면 뒤의 칸은 None이고 values에도 그 단계의 값이 없다(읽지 않는다).
    base_reason: 바탕이 벗어났을 때 이어 읽는 근거(없으면 "바탕 벗어남"으로 멈춘다)."""
    v = {"sync_bite": None, "base": None, "strength": None, "pair1": None, "pair2": None, "control": None,
         "far": None, "perm": None, "pair3": None, "word": None, "notes": [], "values": {}}
    missing = [name for name in ("base", "clock", "listen", "listen-lag") if not by_arm.get(name)]
    if missing:
        v["word"] = "미완 — 팔 없음: " + ", ".join(missing)
        return v
    every = [r for reps in by_arm.values() for r in reps]
    bad = []
    if any(r.get("sync_bite") is None or r.get("prey_killed") is None for r in every):
        bad.append("세기 · 죽은 수가 안 적힌 판(옛 도구의 결과)")
    elif any(not _same(r["sync_bite"], every[0]["sync_bite"]) for r in every):
        bad.append("세기가 섞였다: " + ", ".join(str(x) for x in sorted({float(r["sync_bite"]) for r in every})))
    base_ids = sorted(r.get("rep", -1) for r in by_arm["base"])
    if len(set(base_ids)) != len(base_ids):
        bad.append("바탕 팔에 같은 판이 두 번")
    if base_ids and base_ids[0] < first_rep:
        bad.append(f"판 번호가 {first_rep}보다 작다 — 세기를 고를 때 쓴 판은 판정에 안 쓴다")
    for arm, reps in by_arm.items():
        if sorted(r.get("rep", -1) for r in reps) != base_ids:
            bad.append(f"{arm}의 판 번호가 바탕과 다르다")
    if bad:
        v["word"] = "미완 — " + " · ".join(bad)
        return v
    if len(base_ids) != n:
        v["notes"].append(f"판 {len(base_ids)}개 — 미리 적은 수는 {n}")
    bite = v["sync_bite"] = float(every[0]["sync_bite"])
    sm = {arm: summarize(reps) for arm, reps in by_arm.items()}
    dA = {arm: _paired(reps, by_arm["base"]) for arm, reps in by_arm.items() if arm != "base"}
    for arm, reps in by_arm.items():
        if arm != "base" and max(float(r.get("ledger_rel") or 0.0) for r in reps) > 1e-6:
            v["notes"].append(f"장부 잔차: {arm}")

    # 1) 바탕(도구 확인)
    base, b = by_arm["base"], sm["base"]
    lo, hi = (BASE_BITE_AT[0] * bite / BASE_BITE_AT[1] * f for f in BASE_BAND)
    share = b.get("bite_share", {}).get("mean")
    killed = sum(int(r["prey_killed"]) for r in base)
    n_prey = base[0].get("n_prey")
    means, mins = [r.get("prey_n_mean") for r in base], [r.get("prey_n_min") for r in base]
    ledger = max(float(r.get("ledger_rel") or 0.0) for r in base)
    bad = []
    if share is None or not (lo - EPS <= share <= hi + EPS):
        bad.append(f"한 입이 끼니의 {share} — 범위 {lo:.6f}~{hi:.6f} 밖")
    if killed:
        bad.append(f"사냥으로 죽은 사냥감 {killed}")
    if n_prey is None or any(x is None or x < n_prey - PREY_MEAN_SLACK - 1e-9 for x in means):
        bad.append(f"사냥감 수 평균이 {None if n_prey is None else n_prey - PREY_MEAN_SLACK} 아래인 판")
    if n_prey is None or any(x is None or x < n_prey - 1 for x in mins):
        bad.append("사냥감 수 최소가 n_prey − 1 아래인 판")
    if ledger > 1e-6:
        bad.append("장부 잔차")
    v["values"]["base"] = {"bite_share": b.get("bite_share"), "bite_range": [lo, hi], "prey_killed": killed,
                           "prey_n_mean": means, "prey_n_min": mins, "ledger_rel_max": ledger}
    v["base"] = "맞음" if not bad else "벗어남 — " + " · ".join(bad)
    if bad:
        if not base_reason:
            v["word"] = "바탕 벗어남"
            return v
        v["notes"].append(f"바탕이 벗어났으나 이어 읽음 — 적어 둔 근거: {base_reason}")

    # 2) 세기 확인(시계 팔 — 새 판에서도 몸이 안 묶이는가)
    c = sm["clock"]
    cut, shr = c.get("body_cut_step_share", {}).get("mean"), c.get("bite_share", {}).get("mean")
    v["values"]["strength"] = {"body_cut_step_share": c.get("body_cut_step_share"), "bite_share": c.get("bite_share")}
    if cut is None:
        v["word"] = "미완 — 시계 팔에 몸 조건 값이 없다"
        return v
    if cut > CUT_BREAK + EPS:
        v["strength"] = f"깨짐 — 몸이 모자란 스텝의 몫 {cut:.3f} > {CUT_BREAK}"
        v["word"] = "세기 깨짐 — 새 판에서 몸이 다시 묶인다"
        return v
    v["strength"] = "맞음"
    if cut > CUT_MAX + EPS:
        v["notes"].append(f"세기 확인 ①: 몸이 모자란 스텝의 몫 {cut:.3f} — {CUT_MAX}~{CUT_BREAK} 사이")
    if shr is None or not (SHARE_RANGE[0] - EPS <= shr <= SHARE_RANGE[1] + EPS):
        v["notes"].append(f"세기 확인 ②: 한 입 ÷ 끼니 {shr} — 범위 {SHARE_RANGE[0]}~{SHARE_RANGE[1]} 밖")

    # 3) 짝 1(시계) — 박자의 값
    da = dA["clock"]
    v["values"]["pair1"] = {
        "dA": da, "D": c.get("D"), "d": c.get("d"), "a_share_end": c.get("a_share_end"),
        "a_share_end_base": b.get("a_share_end"), "M_A": c.get("M_A"), "season": c.get("season"),
        "astep_f_A_over_B": ps.msd([_ratio(r["astep_f"][A], r["astep_f"][B]) for r in by_arm["clock"] if "astep_f" in r]),
        "pulse_rate": c.get("pulse_rate"), "prey_body_mean": c.get("prey_body_mean")}
    if (c.get("M_A", {}).get("mean") or 0.0) < 0.999:
        v["notes"].append("시계 팔의 M이 1.0이 아니다 — 도구 확인")
    a_ok, D_ok, d_ok = _stands(da, DA_MIN), _stands(c.get("D"), D_MIN), _stands(c.get("d"), D_MIN)
    if a_ok:
        v["pair1"] = "선다 — 번식 · 섭취 둘 다" if D_ok else "선다 — 번식엔 닿으나 섭취율로는 못 가름"
    elif D_ok:
        v["pair1"] = v["word"] = "값이 번식에 안 닿음"
    else:
        v["pair1"] = "못 가름 — " + ("값은 가나 번식 · 섭취로는 못 가름" if d_ok else "값이 안 간다")
        v["word"] = "못 가름"
    if not a_ok:
        if da.get("mean") is not None and da["mean"] <= -DA_MIN and da.get("split"):
            v["notes"].append("맞추는 쪽이 준다(ΔA가 음으로 갈림)")
        return v

    # 서술 팔 — 짝 1이 선 뒤에만
    desc = {arm: {"dA": dA[arm], "D": sm[arm].get("D"), "d": sm[arm].get("d"), "M_A": sm[arm].get("M_A"),
                  "M_A_world": sm[arm].get("M_A_world")}
            for arm in ("clock-f75", "clock-s50", "listen-far", "listen-perm", "cue") if arm in sm}
    if desc:
        v["values"]["desc"] = desc
    p, q, far = sm.get("listen-perm"), sm.get("cue"), sm.get("listen-far")
    if p is not None:
        v["perm"] = ("소리 마당을 섞는 대조는 '들어서'를 거짓으로 기각할 수 있다 — 갈래의 섞기를 귀 옮김 꼴로"
                     if (p.get("M_A", {}).get("mean") or 0.0) >= M_MIN else "지금 섞기 그대로")
    if q is not None:
        v["pair3"] = "공통 단서로 박자를 거는 길이 있다" if _m_stands(q) else "이 단서로는 안 선다"

    # 4) 짝 2(듣고 고치기)
    li, lag = sm["listen"], sm["listen-lag"]
    v["values"]["pair2"] = {"M_A": li.get("M_A"), "M_A_off": li.get("M_A_off"), "dA": dA["listen"], "D": li.get("D"),
                            "d": li.get("d"), "M_A_world": li.get("M_A_world")}
    if far is not None:
        mw, fm, fw = (x.get("mean") for x in (li.get("M_A_world", {}), far.get("M_A", {}), far.get("M_A_world", {})))
        where = "온 세계로 모임" if mw is not None and mw >= M_DOWN else "지역마다(온 세계 일치는 0.5 언저리)"
        v["far"] = (f"서술 — {where}: 짝 2의 온 세계 일치 {_num(mw)} · 귀 옮김 팔의 곁 M {_num(fm)}"
                    f" · 온 세계 일치 {_num(fw)}")
    if not _m_stands(li):
        v["pair2"] = v["word"] = "들어서는 못 닿음"
        return v

    # 5) 음성 대조(제자리 · 늦춤 반반)
    v["values"]["control"] = {
        "M_A": lag.get("M_A"), "M_A_same": lag.get("M_A_same"), "M_A_cross": lag.get("M_A_cross"), "dA": dA["listen-lag"],
        "ring_n": {"listen": li.get("ring_n"), "listen-lag": lag.get("ring_n")},
        "pulse_rate": {"listen": li.get("pulse_rate"), "listen-lag": lag.get("pulse_rate")}}
    r_lag, r_li = lag.get("ring_n", {}).get("mean"), li.get("ring_n", {}).get("mean")
    if r_lag is not None and r_li and r_lag < 0.5 * r_li:
        v["control"] = "무효 — 곁에서 울린 개체 수가 짝 2의 절반 아래"
    elif lag.get("M_A", {}).get("mean") is None or lag["M_A"]["mean"] >= M_DOWN:
        v["control"] = "안 내려옴"
    else:
        v["control"] = "내려옴 — 지문까지 섬" if _fingerprint(lag) else "내려옴, 지문 없음"
    lag_grows = _stands(dA["listen-lag"], DA_MIN)
    val_ok = _stands(dA["listen"], DA_MIN) and not lag_grows
    if lag_grows:
        v["pair2"] = "들어서 맞춘다 — 듣기 팔의 ΔA는 안 읽음"
        v["notes"].append("듣기 팔의 ΔA는 안 읽음 — 늦춤 팔의 ΔA가 서서 박자의 값으로 읽지 않는다(손 규칙에 다른 이득 길)")
    else:
        v["pair2"] = "박자가 듣기로 맞고 값도 선다" if val_ok else "들어서 맞추나 번식 몫은 못 가른다"
    if v["control"].startswith("무효"):
        v["word"] = "음성 대조 무효(진행 상태 — 닫는 낱말 아님)"
    elif v["control"] == "안 내려옴":
        v["word"] = "듣기가 아님"
    elif v["control"] == "내려옴, 지문 없음":
        v["word"] = "음성 대조 지문 없음(진행 상태 — 닫는 낱말 아님)"
    else:
        v["word"] = "통과" if val_ok else "박자만 통과"
    return v


# ---------------------------------------------------------------- 명령줄
def _fmt(v) -> str:
    if not isinstance(v, dict) or v.get("mean") is None:
        return "—"
    s_ = f"{v['mean']:+.4f} ± {v.get('sd', 0.0):.4f}"
    if "split" in v:
        s_ += f"({'가름' if v['split'] else '못 가름'}, {v['pos']}/{v['n']} 양)"
    return s_


def progress_line(arm: str, rep: dict, blind: bool = False) -> str:
    """판 하나가 끝났을 때의 진행 줄. blind면 A와 B의 차(D · d · M · A 몫)를 안 찍는다."""
    head = f"[{arm}] 판 {rep['rep']}: "
    if blind:
        return (head + f"한 입/끼니 {rep.get('bite_share')} · 몸이 모자란 스텝 {rep.get('body_cut_step_share')}"
                f" · {rep['t_s']:.0f}s")
    return (head + f"D {rep['D']} · d {rep['d']} · M_A {rep['M_A']} · 한 입/끼니 {rep['bite_share']}"
            f" · {rep['t_s']:.0f}s")


def cmd_run(a) -> int:
    arms = [x for x in a.arms.split(",") if x]
    check_extra(a.set)
    for arm in arms:
        if arm not in ARMS:
            raise SystemExit(f"모르는 팔: {arm} (있는 것: {', '.join(ARMS)})")
    a.json_dir.mkdir(parents=True, exist_ok=True)
    for arm in arms:
        reps = []
        for r, path in enumerate(a.ckpts):
            rep = run_rep(path, a.rep0 + r, arm, a.seed, a.burn, a.steps, log=sys.stderr, extra=a.set)
            reps.append(rep)
            print(progress_line(arm, rep, a.blind), file=sys.stderr, flush=True)
            out = {"arm": arm, "args": {k_: (str(v) if isinstance(v, Path) else [str(x) for x in v] if isinstance(v, list)
                                             else v) for k_, v in vars(a).items() if k_ != "fn"}, "reps": reps}
            (a.json_dir / f"{arm}{a.suffix}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    return 0


def cmd_judge(a) -> int:
    by_arm: dict[str, list] = {}
    for path in a.files:
        d = json.loads(Path(path).read_text())
        by_arm.setdefault(d["arm"], []).extend(d["reps"])
    sm = {arm: summarize(reps) for arm, reps in by_arm.items()}
    vd = verdict(sm)
    for arm in ARMS:
        if arm in sm:
            x = sm[arm]
            print(f"[{arm}] n {x['n']} · D {_fmt(x['D'])} · d {_fmt(x['d'])} · M_A {_fmt(x.get('M_A'))}"
                  f" · M_A − 0.5 {_fmt(x['M_A_off'])} · 같은 비트 {_fmt(x.get('M_A_same'))} · 다른 비트 {_fmt(x.get('M_A_cross'))}"
                  f" · 한 입/끼니 {_fmt(x.get('bite_share'))}")
    for key in ("base", "pair1", "pair2", "control", "far", "perm", "pair3", "word"):
        print(f"{key}: {vd[key]}")
    for note in vd["notes"]:
        print(f"덧: {note}")
    if a.json:
        a.json.write_text(json.dumps({"summary": sm, "verdict": vd}, indent=1, ensure_ascii=False, default=float))
    return 0


def _load(files) -> dict:
    by_arm: dict[str, list] = {}
    for path in files:
        d = json.loads(Path(path).read_text())
        by_arm.setdefault(d["arm"], []).extend(dict(r, arm=d["arm"]) for r in d["reps"])
    return by_arm


def _show(label: str, x, out) -> None:
    """읽은 값만 줄로 찍는다(평균 ± sd 꼴은 한 줄, 그 밖의 dict · 목록은 풀어서)."""
    if isinstance(x, dict) and ("mean" in x or set(x) == {"n"}):
        print(f"  {label}: {_fmt(x)}" + ("" if "split" in x or x.get("mean") is None else f" (n {x.get('n')})"), file=out)
    elif isinstance(x, dict):
        for key, val in x.items():
            _show(f"{label}.{key}", val, out)
    elif isinstance(x, list) and any(isinstance(y, (dict, list)) for y in x):
        for q, val in enumerate(x):
            _show(f"{label}[{q}]", val, out)
    else:
        print(f"  {label}: {x}", file=out)


def cmd_select(a) -> int:
    reps = [r for rr in _load(a.files).values() for r in rr]
    out = select(reps, a.n)
    for row in out["rows"]:
        print(f"[세기 {row['sync_bite']}] n {row['n']} · ① 몸이 모자란 스텝 {_fmt(row['body_cut_step_share'])}"
              f"({'맞음' if row['ok_cut'] else '안 맞음'}) · ② 한 입/끼니 {_fmt(row['bite_share'])}"
              f"({'맞음' if row['ok_share'] else '안 맞음'}) · 사냥감 수 {_fmt(row['prey_n_mean'])} · 최소 {row['prey_n_min']}"
              f" · 사냥으로 죽은 수 {row['prey_killed']} · 사냥감 몸 {_fmt(row['prey_body_mean'])}"
              f" · 빈 자리에 잘린 몫 {_fmt(row['room_cut_share'])} · 장부 {row['ledger_rel_max']}")
    print(f"word: {out['word']}")
    print(f"chosen: {out['chosen']}")
    for note in out["notes"]:
        print(f"덧: {note}")
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    return 0


def cmd_judge2(a) -> int:
    vd = verdict2(_load(a.files), a.base_reason, a.n)
    print(f"세기: {vd['sync_bite']}")
    for stage in ("base", "strength", "pair1", "desc", "pair2", "control"):
        if stage in vd["values"]:
            print(f"[{stage}]")
            _show(stage, vd["values"][stage], sys.stdout)
    for key in ("base", "strength", "pair1", "pair2", "control", "far", "perm", "pair3", "word"):
        print(f"{key}: {vd[key]}")
    for note in vd["notes"]:
        print(f"덧: {note}")
    if a.json:
        a.json.write_text(json.dumps({"verdict": vd}, indent=1, ensure_ascii=False, default=float))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("ckpts", type=Path, nargs="+", help="판마다의 시작 상태(차례대로 판 rep0, rep0 + 1, …)")
    r.add_argument("--arms", default=",".join(ARMS))
    r.add_argument("--json-dir", type=Path, required=True)
    r.add_argument("--suffix", default="", help="파일 이름 뒤에 붙일 글자(판을 더할 때 앞 결과를 안 덮게)")
    r.add_argument("--rep0", type=int, default=0)
    r.add_argument("--seed", type=int, default=9500)
    r.add_argument("--burn", type=int, default=200)
    r.add_argument("--steps", type=int, default=4000)
    r.add_argument("--set", action="append", default=[], metavar="k=v",
                   help="덮어쓸 설정(여러 번 — 예: sync_bite=0.0375). 팔이 정하는 설정은 거절한다")
    r.add_argument("--blind", action="store_true", help="진행 줄에 A와 B의 차(D · d · M)를 안 찍는다")
    r.set_defaults(fn=cmd_run)
    c = sub.add_parser("select", help="세기 사다리에서 조건 두 값만 읽어 세기를 고른다")
    c.add_argument("files", type=Path, nargs="+")
    c.add_argument("--n", type=int, default=6, help="세기마다 있어야 할 판 수")
    c.add_argument("--json", type=Path)
    c.set_defaults(fn=cmd_select)
    j2 = sub.add_parser("judge2", help="둘째 관문의 판정 — 적어 둔 차례대로")
    j2.add_argument("files", type=Path, nargs="+")
    j2.add_argument("--n", type=int, default=6, help="미리 적은 판 수(다르면 덧 줄)")
    j2.add_argument("--base-reason", default=None,
                    help="바탕이 벗어났을 때 이어 읽는 근거(까닭이 A와 B의 견줌에 안 닿는다는 것 — 결과 절에 같이 적는다)")
    j2.add_argument("--json", type=Path)
    j2.set_defaults(fn=cmd_judge2)
    j = sub.add_parser("judge")
    j.add_argument("files", type=Path, nargs="+")
    j.add_argument("--json", type=Path)
    j.set_defaults(fn=cmd_judge)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
