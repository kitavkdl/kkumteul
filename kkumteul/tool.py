"""도구(돌 · 막대기): 물리 성질만 있는 물건. 줍거나 쓰게 하는 행동 규칙 · 보상은 없다.

- 도구는 먹이 칸 하나(KIND_STONE · KIND_STICK)다. 자리는 씨앗이 정한다(tool_target). 칸은 사라지지 않는다:
  못 먹고(kernels.eat가 건너뛴다), 안 썩고(spoil_food), 먹이 상한 · 밀어내기에 안 걸리고(is_field · _evict_oldest · evict_stored · store_room의 셈 C_NTOOL),
  들판 알 수(C_NFIELD)에 안 세고, 운석(strike)에도 남고, 초식 동물이 안 뜯는다. 에너지 0이라 장부에 줄이 없다.
- 들기(carry)로 쥔다(손 하나 — 한 손 규칙 그대로). 든 개체가 죽으면 그 자리에 떨어진다(_remove).
- 물리: 시야 값 돌 +0.5 · 막대기 −0.5(먹이 ±1과 다르다) · 손 감각 돌 0.5 · 막대기 −0.5 / 도구를 쥐고 치면 피해 × tool_strike_mult(stages.attack · animals.attack_animals) /
  막대기를 쥐면 치기의 닿는 거리 + tool_stick_reach / 들면 이동 비용 곱이 1 + (carry_cost_mult − 1) × tool_load(kernels.move).
- 둘째 손(hand2_enabled · kernels.carry2): 새 상태 a_held2(먹이 칸 번호 · −1 = 빈손). 물건만 든다. 쥐기 명령 = 몸 출력의 빈칸 BOUT_SPARE 첫 칸, 감각 = 몸 입력의 빈칸 BIN_HELD2(47).
  f_holder는 든 개체 칸 그대로(어느 손인지는 개체 쪽 배열로 안다). 물리: 어느 손이든 도구를 쥐면 치기 피해 배수(한 번만) · 막대기면 닿는 거리 + · 이동 비용은 손마다 짐 몫의 초과분을 더한다.
- 던지기(throw_enabled · throw_pass): 도구를 쥔 손이 놓는 스텝에 그 개체의 치기 출력 > 0이면 도구가 머리 방향 앞으로 날아간다(거리 = throw_range × min(1, 출력)).
  선분에서 옆으로 반지름 안의 가장 가까운 산 개체 · 동물이 후보이고 거리에 따라(가까이 58% → 멀리 17%) 맞는다. 맞으면 도구는 대상 자리에 떨어지고 피해 = 맨손 치기 × tool_strike_mult × min(1, 출력),
  던진 쪽은 에너지를 안 얻는다(잃은 몫은 L_LOST). 던진 스텝에는 근접 치기를 안 한다(치기 비용은 던질 때 한 번). 행동 규칙 · 보상은 없다: 치기 출력과 놓기 출력이 겹친 몸이 물리적으로 그렇게 될 뿐이다.
- 놓는 길은 덤불(bush.py)을 본떴다: 도구 번호 kk(돌이 먼저, 막대기가 그 뒤)마다 칸 하나, f_owner가 kk다. 스텝 앞(tool_pass)에서 빠진 kk만 다시 놓으므로
  도구 없이 저장한 옛 체크포인트를 tool_enabled로 이어 돌려도 놓인다.
"""
import math

import numpy as np
from numba import njit

from .animals import ANIMAL_PREY
from .config import ACT_ATTACK
from .human_horm import HU_HORM_ON
from .kernels import (C_FOOD_CURSOR, C_THROW_HITS, C_THROWS, C_TOOL_HITS, KIND_STICK, KIND_STONE, L_LOST, L_MOVE, P_H, P_W, Q_FIELD_CAP, Q_SEED,
                      TOUCH_HIT, TP_A_RAD, TP_ATK_COST, TP_ATK_DMG, TP_H2_COL, TP_PRED_RAD, TP_PREY_RAD, TP_STICK_N, TP_STONE_N, TP_STRIKE, TP_THROW,
                      TP_T_FAR, TP_T_NEAR, TP_T_RANGE, _place_food, _wdiff, _wrap, is_tool, note_hit)
from .rng import S_THROW, S_TOOL, u01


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


@njit(cache=True)
def throw_pass(t, s, fp, ip, fa, ia):
    """던지기(carry · carry2 뒤). s.thr[i, 손]에 이번 스텝에 놓인 도구 칸이 적혀 있으면 날린다. 난수는 상태 없는 해시 u01(seed, S_THROW, 스텝, 개체 칸 + 손 × n).
    # ponytail: 던지는 일이 드물다는 전제로 후보를 산 개체 · 동물 전체에서 훑는다(던지기 하나에 O(n + 동물)). 던지기가 스텝마다 수십 번이면 격자 순회로 바꾼다."""
    tp = s.tool_p
    n = s.x.shape[0]
    n_an = s.an_alive.shape[0]
    w = fp[P_W]
    hgt = fp[P_H]
    seed = ip[Q_SEED]
    rng = tp[TP_T_RANGE]
    near_d = 0.25 * rng
    for i in range(n):
        for hand in range(2):
            j = s.thr[i, hand]
            if j < 0 or not s.alive[i]:
                continue
            a = float(s.act[i, ACT_ATTACK])
            f = 1.0 if a > 1.0 else a
            cost = tp[TP_ATK_COST] * a          # 치기 한 번의 비용(빗나가도 든다). 던진 스텝에는 근접 치기를 안 하므로(thr 표시) 이중 과금이 아니다
            s.energy[i] -= cost
            s.ledger[L_MOVE] += cost
            s.counters[C_THROWS] += 1
            d = rng * f
            ux = math.cos(s.heading[i])
            uy = math.sin(s.heading[i])
            best = -1
            is_an = False
            bd = math.inf
            r2 = tp[TP_A_RAD] * tp[TP_A_RAD]
            for b in range(n):
                if b == i or not s.alive[b] or s.hm_by[b] == i + 1:     # 자신과 내가 안고 있는 아기는 뺀다
                    continue
                rx = _wdiff(s.x[b] - s.x[i], w)
                ry = _wdiff(s.y[b] - s.y[i], hgt)
                tt = rx * ux + ry * uy
                tt = 0.0 if tt < 0.0 else (d if tt > d else tt)
                ex = rx - tt * ux
                ey = ry - tt * uy
                if ex * ex + ey * ey <= r2:
                    d2 = rx * rx + ry * ry
                    if d2 < bd:
                        bd = d2
                        best = b
            for b in range(n_an):
                if not s.an_alive[b]:
                    continue
                rad = tp[TP_PREY_RAD] if s.an_kind[b] == ANIMAL_PREY else tp[TP_PRED_RAD]
                rx = _wdiff(s.an_x[b] - s.x[i], w)
                ry = _wdiff(s.an_y[b] - s.y[i], hgt)
                tt = rx * ux + ry * uy
                tt = 0.0 if tt < 0.0 else (d if tt > d else tt)
                ex = rx - tt * ux
                ey = ry - tt * uy
                if ex * ex + ey * ey <= rad * rad:
                    d2 = rx * rx + ry * ry
                    if d2 < bd:
                        bd = d2
                        best = b
                        is_an = True
            hit = False
            if best >= 0:
                x = math.sqrt(bd)
                fr = 0.0 if x <= near_d else (1.0 if x >= rng else (x - near_d) / (rng - near_d))
                p = tp[TP_T_NEAR] + (tp[TP_T_FAR] - tp[TP_T_NEAR]) * fr         # 가까우면 높고 멀면 낮다(직선)
                hit = u01(seed, S_THROW, t, i + hand * n) < p
            if not hit:
                s.fx[j] = _wrap(s.x[i] + d * ux, w)
                s.fy[j] = _wrap(s.y[i] + d * uy, hgt)
                continue
            s.counters[C_THROW_HITS] += 1
            dmg = tp[TP_ATK_DMG] * tp[TP_STRIKE] * f        # 맨손 치기 한 번의 피해 × 도구 배수 × min(1, 출력)
            if is_an:
                s.fx[j] = s.an_x[best]
                s.fy[j] = s.an_y[best]
                s.an_thr_n[best] += 1       # attack_animals가 an_natt · an_dmg에 합쳐 포화 · 쓰러짐 · 아묾을 한 길로 처리한다
                s.an_thr_d[best] += dmg
                if s.an_tgt[best] != i:
                    s.an_thr_o[best] += 1       # 던진 이 ≠ 붙잡힌 이(구하러 온 이) — pred_throw_release=2는 이 수만 센다
                continue
            s.fx[j] = s.x[best]
            s.fy[j] = s.y[best]
            dmg *= s.hm_frc[i]              # stages.attack과 같은 길: 인간 재료의 힘 곱 · 가진 것까지만 · 맞은 표시 · 닿음 · 승자 효과. 던진 쪽은 에너지를 얻지 않는다
            if dmg > s.energy[best]:
                dmg = s.energy[best]
            e_pre = s.energy[best]
            s.energy[best] -= dmg
            s.ledger[L_LOST] += dmg
            note_hit(s, best, t, _wdiff(s.x[i] - s.x[best], w), _wdiff(s.y[i] - s.y[best], hgt), e_pre - s.energy[best])
            s.touch[best] = TOUCH_HIT
            if s.hum_p[HU_HORM_ON] != 0.0:
                s.hm_win[i] = 1.0
                if s.hm_win[best] <= 0.0:
                    s.hm_win[best] = -1.0


def tool_stats(s) -> dict:
    """도구 통계(도구를 켠 세계에만 적는다): tool_held_stone · tool_held_stick(지금 쥔 개체 수 — 두 손 합) · tool_hits(도구를 쥔 채 맞힌 누적 횟수 — 사람 · 동물 합).
    둘째 손을 켠 세계는 hand2_held(둘째 손에 무엇이든 쥔 개체 수), 던지기를 켠 세계는 tool_throws · tool_throw_hits(누적 — 사람 · 동물 합)를 더한다."""
    kinds = np.concatenate([s.f_kind[h[h >= 0]] for h in (s.a_held[s.alive], s.a_held2[s.alive])])
    out = {"tool_held_stone": int((kinds == KIND_STONE).sum()), "tool_held_stick": int((kinds == KIND_STICK).sum()),
           "tool_hits": int(s.counters[C_TOOL_HITS])}
    if s.tool_p[TP_H2_COL] >= 0.0:
        out["hand2_held"] = int((s.a_held2[s.alive] >= 0).sum())
    if s.tool_p[TP_THROW] != 0.0:
        out["tool_throws"] = int(s.counters[C_THROWS])
        out["tool_throw_hits"] = int(s.counters[C_THROW_HITS])
    return out
