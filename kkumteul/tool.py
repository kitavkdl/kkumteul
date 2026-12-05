"""도구(돌 · 막대기): 물리 성질만 있는 물건. 줍거나 쓰게 하는 행동 규칙 · 보상은 없다.

- 도구는 먹이 칸 하나(KIND_STONE · KIND_STICK)다. 자리는 씨앗이 정한다(tool_target). 칸은 사라지지 않는다:
  못 먹고(kernels.eat가 건너뛴다), 안 썩고(spoil_food), 먹이 상한 · 밀어내기에 안 걸리고(is_field · _evict_oldest · evict_stored · store_room의 셈 C_NTOOL),
  들판 알 수(C_NFIELD)에 안 세고, 운석(strike)에도 남고, 초식 동물이 안 뜯는다. 에너지 0이라 장부에 줄이 없다.
- 들기(carry)로 쥔다(손 하나 — 한 손 규칙 그대로). 든 개체가 죽으면 그 자리에 떨어진다(_remove).
- 물리: 시야 값 돌 +0.5 · 막대기 −0.5(먹이 ±1과 다르다) · 손 감각 돌 0.5 · 막대기 −0.5 / 도구를 쥐고 치면 피해 × tool_strike_mult(stages.attack · animals.attack_animals) /
  막대기를 쥐면 치기의 닿는 거리 + tool_stick_reach / 들면 이동 비용 곱이 1 + (carry_cost_mult − 1) × tool_load(kernels.move).
- 놓는 길은 덤불(bush.py)을 본떴다: 도구 번호 kk(돌이 먼저, 막대기가 그 뒤)마다 칸 하나, f_owner가 kk다. 스텝 앞(tool_pass)에서 빠진 kk만 다시 놓으므로
  도구 없이 저장한 옛 체크포인트를 tool_enabled로 이어 돌려도 놓인다.
"""
import numpy as np
from numba import njit

from .kernels import (C_FOOD_CURSOR, C_TOOL_HITS, KIND_STICK, KIND_STONE, P_H, P_W, Q_FIELD_CAP, Q_SEED, TP_STICK_N, TP_STONE_N, _place_food,
                      is_tool)
from .rng import S_TOOL, u01


@njit(cache=True)
def tool_target(seed, kk, w, hgt):
    """도구 kk의 자리(세계 아무 데나, 씨앗으로 정한다)."""
    return u01(seed, S_TOOL, kk, 0) * w, u01(seed, S_TOOL, kk, 1) * hgt


@njit(cache=True)
def tool_pass(t, s, fp, ip):
    """스텝 앞(spawn_food 앞): 빠진 도구 칸(번호 kk)을 씨앗이 정한 자리에 놓는다. 난수 흐름이 아니라 상태 없는 해시라 순서와 무관하다."""
    tp = s.tool_p
    n_stone = int(tp[TP_STONE_N])
    n = n_stone + int(tp[TP_STICK_N])
    if n == 0:
        return
    slot = np.full(n, -1, dtype=np.int64)
    for j in range(s.fx.shape[0]):
        if s.f_alive[j] and is_tool(s.f_kind[j]):
            kk = s.f_owner[j]
            if kk >= 0 and kk < n and slot[kk] < 0:
                slot[kk] = j
    seed = ip[Q_SEED]
    for kk in range(n):
        if slot[kk] < 0:
            px, py = tool_target(seed, kk, fp[P_W], fp[P_H])
            kind = KIND_STONE if kk < n_stone else KIND_STICK
            if _place_food(s, px, py, 0.0, kind, t, ip[Q_FIELD_CAP]):
                s.f_owner[s.counters[C_FOOD_CURSOR] - 1] = kk


def tool_stats(s) -> dict:
    """도구 통계(도구를 켠 세계에만 적는다): tool_held_stone · tool_held_stick(지금 쥔 개체 수) · tool_hits(도구를 쥔 채 맞힌 누적 횟수 — 사람 · 동물 합)."""
    h = s.a_held[s.alive]
    h = h[h >= 0]
    kinds = s.f_kind[h]
    return {"tool_held_stone": int((kinds == KIND_STONE).sum()), "tool_held_stick": int((kinds == KIND_STICK).sum()),
            "tool_hits": int(s.counters[C_TOOL_HITS])}
