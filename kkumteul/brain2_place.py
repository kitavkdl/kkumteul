"""뇌 2.0 "나" 단계 조각 12나: 해마의 위치 어림(경로 적분)과 이어짐 지도(후속 표상) — 설계 8.2의 남은 두 항목.

한 개체의 줄(b · g)만 만지는 numba 함수들이다(brain2_amyg와 같은 약속). 해마(brain2_hipp)가 사건 칸을 읽고 쓰는 자리에서 부르고, 위치의 경로 적분은 운동핵 뒤(agent_post)에서 한다.

  place_post   운동핵 뒤. p ← p + 회전(머리 방향 어림) · (문을 지난 제 다리 명령의 사본) · (1 + 잡음 × 정규 난수), 머리 방향 θ ← θ + (제 회전 명령의 사본) × 어림한 도는 각 + 잡음.
               잡음의 크기는 명령의 크기에 비례한다(실제로 움직인 거리 · 각은 뇌가 모른다 — 오차가 쌓인다). 세계 좌표 · 속도 · 개체 번호는 한 번도 받지 않는다.
               "좋았던 곳의 방향" = 사건 칸 가운데 보상이 좋았던(세기 × 보상이 가장 큰) 칸의 위치 어림이 가리키는 쪽을 **제 어림에서** 셈한 것(제 머리 방향 기준 cos · sin · 거리)이다.
  place_fix    해마의 떠올리기 뒤 · 쓰기 앞에서 부른다. 떠올린 사건의 감각이 지금과 아주 닮으면(표지) p를 그 사건의 위치 쪽으로 당긴다.
  place_store  해마가 사건 칸을 쓸 때 부른다. 새 칸이면 지금의 p를 담고, 같은 일을 덮는 쓰기(merged)면 먼저 담긴 위치를 그대로 둔다(표지의 닻이 흔들리지 않게).
  sr_step      해마의 쓰기 뒤에 부른다. 가장 닮은 칸 s가 바뀌면 M[s_앞] ← M[s_앞] + α_M · (한 칸 표시(s) + γ_M · M[s] − M[s_앞]).
               떠올린 값 = Σⱼ M[s, j] · (칸 j의 보상) — 비평가의 V에 유전 무게만큼 더해진다(brain2_core의 _critic). 칸이 덮이면 그 행 · 열을 비운다(sr_clear).
  place_ctx_bias  맥락 층(편도체)의 점수에 위치 어림이 칸마다 고정된 "선호하는 자리"를 따라 얹는 몫(설계 8.1의 "느린 감각(위치 어림 …)" — 세기 0이면 안 닿는다).

에너지는 만들지 않는다 — 이어짐 지도가 고친 크기 Σ|ΔM|만 해마의 배움 값(HO_DW)에 더해 bg_step이 K_DW에 담는다(뇌 칸 비용). 난수는 위치 어림의 잡음에만 쓴다(rng.S_B2_PLACE).
"""
import math

import numpy as np
from numba import njit

from .brain2 import (BQ_PL_CTX, BQ_PL_CTX_RANGE, BQ_PL_CTX_SIGMA, BQ_PL_GOOD, BQ_PL_MARK, BQ_PL_NOISE_D, BQ_PL_NOISE_T, BQ_PL_PULL,
                     BQ_PL_STEP, BQ_PL_TURN, BQ_PL_VAL, BQ_PL_VAL_SIGMA, BQ_SEED, BQ_SR_ALPHA, BQ_SR_GAMMA, BQ_SR_HOLD, CH_FWD, CH_LEFT, HEV_R, HEV_STR, HEV_W, HP_STR_MIN,
                     K_HP_EV, K_PL_EV, K_PL_OUT, K_PL_S, K_SR_M, K_SR_OUT, K_SR_S, L_SW_PLACE, N_CTX, N_HEV, PL_EW,
                     PLO_AGE, PLO_COS, PLO_DIST, PLO_FIXED, PLO_GX, PLO_GY, PLO_HAS, PLO_N_FIX, PLO_NPL, PLO_PATH, PLO_R, PLO_SIN, PLO_SLOT,
                     PLO_TH, PLO_X, PLO_Y, PLS_AGE, PLS_NFIX, PLS_PATH, PLS_TH, PLS_X, PLS_Y, SRO_AGE, SRO_DW, SRO_LINKED, SRO_MAXLINK,
                     SRO_NCLR, SRO_NSTATE, SRO_NUPD, SRO_ROW, SRO_S, SRO_V, SRS_GAP, SRS_NCLR, SRS_NUPD, SRS_PREV, SRS_V, SRS_VPREV)
from .rng import S_B2_PLACE, normal

_PI = math.pi
_POS_MAX = 1e6              # 위치 어림의 안전 끈
_M_MAX = 50.0               # 이어짐 지도 값의 안전 끈(이론 위 끝은 1 ÷ (1 − γ_M))


def _build_ctx_table():
    """맥락 칸마다 고정된 "선호하는 자리"(x, y) ∈ [−1, 1]²(고정된 splitmix64 섞기 — 난수 호출이 아니다. 실제 자리 = 이 값 × brain2_place_ctx_range)."""
    u = np.uint64
    with np.errstate(over="ignore"):
        def mix(z):
            z = (z ^ (z >> u(30))) * u(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> u(27))) * u(0x94D049BB133111EB)
            return z ^ (z >> u(31))

        c = np.arange(N_CTX, dtype=np.uint64)
        fx = (mix(u(0x91AC) + c * u(0x9E3779B97F4A7C15)) >> u(11)).astype(np.float64) / 9007199254740992.0
        fy = (mix(u(0x91AD) + c * u(0xC2B2AE3D27D4EB4F)) >> u(11)).astype(np.float64) / 9007199254740992.0
    return 2.0 * fx - 1.0, 2.0 * fy - 1.0


_PL_CX, _PL_CY = _build_ctx_table()


# =====================================================================================================================
# 위치 어림(경로 적분)
# =====================================================================================================================
@njit(cache=True)
def place_clear(b, L, e):
    """사건 칸 e가 비워질 때 그 칸의 위치 내용도 비운다."""
    base = L[K_PL_EV] + e * PL_EW
    for q in range(PL_EW):
        b[base + q] = 0.0


@njit(cache=True)
def place_fix(b, L, P, best_e, simmax):
    """표지: 떠올린 사건 칸(best_e)의 닮음(simmax)이 brain2_place_mark 이상이고 그 칸에 위치가 적혀 있으면 위치 어림 p를 그 위치 쪽으로 brain2_place_pull만큼 당긴다."""
    ks = L[K_PL_S]
    ko = L[K_PL_OUT]
    b[ko + PLO_FIXED] = 0.0
    if best_e < 0 or simmax < P[BQ_PL_MARK]:
        return
    base = L[K_PL_EV] + best_e * PL_EW
    if b[base] < 0.5:
        return
    pull = min(max(P[BQ_PL_PULL], 0.0), 1.0)
    if pull <= 0.0:
        return
    b[ks + PLS_X] += pull * (b[base + 1] - b[ks + PLS_X])
    b[ks + PLS_Y] += pull * (b[base + 2] - b[ks + PLS_Y])
    b[ks + PLS_PATH] = 0.0
    b[ks + PLS_NFIX] += 1.0
    b[ko + PLO_FIXED] = 1.0


@njit(cache=True)
def place_store(b, L, tgt, merged):
    """사건 칸 tgt를 쓸 때: 새 칸이면(또는 위치가 아직 없으면) 지금의 위치 어림을 담고, 같은 일을 덮는 쓰기면 먼저 담긴 위치(표지의 닻)를 그대로 둔다."""
    base = L[K_PL_EV] + tgt * PL_EW
    if (not merged) or b[base] < 0.5:
        ks = L[K_PL_S]
        b[base] = 1.0
        b[base + 1] = b[ks + PLS_X]
        b[base + 2] = b[ks + PLS_Y]


@njit(cache=True)
def place_post(b, g, L, P, act, out_map, key_id, step):
    """운동핵 뒤(agent_post): 문을 지난 명령의 사본으로 경로 적분하고 "좋았던 곳의 방향"을 읽는 자리에 낸다. 꺼져 있으면 아무것도 안 만진다."""
    if L[L_SW_PLACE] == 0:
        return
    ks = L[K_PL_S]
    ko = L[K_PL_OUT]
    ncol = act.shape[0]
    thrust = 0.0
    turn = 0.0
    col = out_map[CH_FWD, 0]
    if out_map[CH_FWD, 1] != 0 and col < ncol:
        v = act[col] * out_map[CH_FWD, 1]
        if v == v:
            thrust = min(max(v, -1.0), 1.0)
    col = out_map[CH_LEFT, 0]
    if out_map[CH_LEFT, 1] != 0 and col < ncol:
        v = act[col] * out_map[CH_LEFT, 1]
        if v == v:
            turn = min(max(v, -1.0), 1.0)
    seed = int(P[BQ_SEED])
    th = b[ks + PLS_TH]
    if turn != 0.0:
        th += P[BQ_PL_TURN] * turn + P[BQ_PL_NOISE_T] * abs(turn) * normal(seed, S_B2_PLACE, key_id, step * 2 + 1)
        th = (th + _PI) % (2.0 * _PI) - _PI
        b[ks + PLS_TH] = th
    if thrust != 0.0:
        d = P[BQ_PL_STEP] * thrust * (1.0 + P[BQ_PL_NOISE_D] * normal(seed, S_B2_PLACE, key_id, step * 2))
        b[ks + PLS_X] = min(max(b[ks + PLS_X] + d * math.cos(th), -_POS_MAX), _POS_MAX)
        b[ks + PLS_Y] = min(max(b[ks + PLS_Y] + d * math.sin(th), -_POS_MAX), _POS_MAX)
        b[ks + PLS_PATH] += abs(d)
    b[ks + PLS_AGE] = min(b[ks + PLS_AGE] + 1.0, 1e7)
    # ---- 읽는 자리: 좋았던 곳(세기 × 보상이 가장 큰 사건 칸 — 위치가 적혀 있고 보상이 brain2_place_good_min 이상)의 방향을 제 어림에서 셈한다 ----
    kev = L[K_HP_EV]
    kpe = L[K_PL_EV]
    best = -1
    bs = 0.0
    npl = 0
    gmin = P[BQ_PL_GOOD]
    for e in range(N_HEV):
        if b[kpe + e * PL_EW] > 0.5:
            npl += 1
            st = b[kev + e * HEV_W + HEV_STR]
            r = b[kev + e * HEV_W + HEV_R]
            if st > HP_STR_MIN and r >= gmin and st * r > bs:
                bs = st * r
                best = e
    x = b[ks + PLS_X]
    y = b[ks + PLS_Y]
    b[ko + PLO_X] = x
    b[ko + PLO_Y] = y
    b[ko + PLO_TH] = b[ks + PLS_TH]
    b[ko + PLO_PATH] = b[ks + PLS_PATH]
    b[ko + PLO_N_FIX] = b[ks + PLS_NFIX]
    b[ko + PLO_AGE] = b[ks + PLS_AGE]
    b[ko + PLO_NPL] = npl
    if best < 0:
        b[ko + PLO_HAS] = 0.0
        b[ko + PLO_GX] = 0.0
        b[ko + PLO_GY] = 0.0
        b[ko + PLO_DIST] = 0.0
        b[ko + PLO_COS] = 0.0
        b[ko + PLO_SIN] = 0.0
        b[ko + PLO_R] = 0.0
        b[ko + PLO_SLOT] = -1.0
        return
    gx = b[kpe + best * PL_EW + 1] - x
    gy = b[kpe + best * PL_EW + 2] - y
    dist = math.sqrt(gx * gx + gy * gy)
    b[ko + PLO_HAS] = 1.0
    b[ko + PLO_GX] = gx
    b[ko + PLO_GY] = gy
    b[ko + PLO_DIST] = dist
    if dist > 1e-9:
        ego = math.atan2(gy, gx) - b[ks + PLS_TH]
        b[ko + PLO_COS] = math.cos(ego)
        b[ko + PLO_SIN] = math.sin(ego)
    else:
        b[ko + PLO_COS] = 0.0
        b[ko + PLO_SIN] = 0.0
    b[ko + PLO_R] = b[kev + best * HEV_W + HEV_R]
    b[ko + PLO_SLOT] = best


@njit(cache=True)
def place_ctx_bias(b, L, P, score):
    """맥락 층의 점수(score[N_CTX])에 위치 어림을 얹는다: 칸마다 고정된 선호 자리 둘레의 가우스 장 × brain2_place_ctx. 세기 0이면 안 만진다."""
    gain = P[BQ_PL_CTX]
    if gain <= 0.0:
        return
    ks = L[K_PL_S]
    x = b[ks + PLS_X]
    y = b[ks + PLS_Y]
    rng_ = P[BQ_PL_CTX_RANGE]
    inv = 1.0 / (2.0 * P[BQ_PL_CTX_SIGMA] * P[BQ_PL_CTX_SIGMA])
    for c in range(N_CTX):
        dx = x - rng_ * _PL_CX[c]
        dy = y - rng_ * _PL_CY[c]
        score[c] += gain * math.exp(-(dx * dx + dy * dy) * inv)


# =====================================================================================================================
# 이어짐 지도(후속 표상)
# =====================================================================================================================
@njit(cache=True)
def sr_clear(b, L, e):
    """사건 칸 e가 덮이거나 비워질 때 지도의 그 행 · 열을 비운다. 앞 칸이 e였다면 이어짐 끊김."""
    km = L[K_SR_M]
    ks = L[K_SR_S]
    for j in range(N_HEV):
        b[km + e * N_HEV + j] = 0.0
        b[km + j * N_HEV + e] = 0.0
    if int(b[ks + SRS_PREV]) - 1 == e:
        b[ks + SRS_PREV] = 0.0
    b[ks + SRS_NCLR] += 1.0


@njit(cache=True)
def sr_step(b, g, L, P, s_cur):
    """이어짐 지도: s_cur(지금 가장 닮은 칸 번호, 없으면 −1)가 앞 칸과 다르면 앞 칸의 행을 고치고, 떠올린 값 Σⱼ M[s, j] · (칸 j의 보상)을 센다. 돌려주는 값 = 이번 스텝 배움 값 Σ|ΔM|.
    알아보는 칸이 없는 스텝이 brain2_sr_hold 이하로 이어지면 앞 칸 · 앞 떠올린 값을 붙든다(그 뒤로는 끊는다)."""
    ks = L[K_SR_S]
    km = L[K_SR_M]
    ko = L[K_SR_OUT]
    kev = L[K_HP_EV]
    b[ks + SRS_VPREV] = b[ks + SRS_V]
    dw = 0.0
    prev = int(b[ks + SRS_PREV]) - 1
    fresh = False
    if s_cur >= 0:
        if prev >= 0 and prev != s_cur:
            alpha = min(max(P[BQ_SR_ALPHA], 0.0), 1.0)
            gamma = min(max(P[BQ_SR_GAMMA], 0.0), 1.0)
            for j in range(N_HEV):
                tgt = gamma * b[km + s_cur * N_HEV + j]
                if j == s_cur:
                    tgt += 1.0
                old = b[km + prev * N_HEV + j]
                new = min(max(old + alpha * (tgt - old), 0.0), _M_MAX)
                dw += abs(new - old)
                b[km + prev * N_HEV + j] = new
            b[ks + SRS_NUPD] += 1.0
        b[ks + SRS_PREV] = s_cur + 1.0
        b[ks + SRS_GAP] = 0.0
        v = 0.0
        for j in range(N_HEV):
            m = b[km + s_cur * N_HEV + j]
            if m != 0.0 and b[kev + j * HEV_W + HEV_STR] > HP_STR_MIN:
                v += m * b[kev + j * HEV_W + HEV_R]
        b[ks + SRS_V] = v
        fresh = True
    else:
        gap = b[ks + SRS_GAP] + 1.0
        b[ks + SRS_GAP] = min(gap, 1e7)
        if gap > P[BQ_SR_HOLD]:
            b[ks + SRS_PREV] = 0.0
            b[ks + SRS_V] = 0.0
            fresh = True
    # 조건 장소 선호(brain2_place_val > 0): 좋았던 곳에 가까울수록 떠올린 값이 오른다(V에만 — 보상 · 운동에는 안 닿는다). 붙든 스텝(fresh 아님)은 앞 값 그대로
    pv_gain = P[BQ_PL_VAL]
    if pv_gain > 0.0 and fresh and L[L_SW_PLACE] != 0:
        kp = L[K_PL_OUT]
        if b[kp + PLO_HAS] > 0.5:
            b[ks + SRS_V] += pv_gain * b[kp + PLO_R] * math.exp(-b[kp + PLO_DIST] / P[BQ_PL_VAL_SIGMA])
    # ---- 읽는 자리 ----
    s = int(b[ks + SRS_PREV]) - 1
    row = 0.0
    linked = 0.0
    nstate = 0.0
    mx = 0.0
    for i in range(N_HEV):
        rs = 0.0
        for j in range(N_HEV):
            m = b[km + i * N_HEV + j]
            rs += m
            if m > mx:
                mx = m
            if i == s and m > 0.01:
                linked += 1.0
        if i == s:
            row = rs
        if rs > 0.0:
            nstate += 1.0
    b[ko + SRO_V] = b[ks + SRS_V]
    b[ko + SRO_S] = s
    b[ko + SRO_ROW] = row
    b[ko + SRO_LINKED] = linked
    b[ko + SRO_DW] = dw
    b[ko + SRO_NUPD] = b[ks + SRS_NUPD]
    b[ko + SRO_NCLR] = b[ks + SRS_NCLR]
    b[ko + SRO_NSTATE] = nstate
    b[ko + SRO_MAXLINK] = mx
    b[ko + SRO_AGE] = min(b[ko + SRO_AGE] + 1.0, 1e7)
    return dw
