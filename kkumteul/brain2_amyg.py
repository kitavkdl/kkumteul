"""뇌 2.0 "나" 단계 조각 8: 펼침 층(서명 구역) + 맥락 층 + 편도체(설계 8.0 · 8.1 · 16절의 "고친 꼴").

한 개체의 줄(b · g)만 만지는 numba 함수들이다 — 세계 갈고리와 시험 틀(Lab)이 같은 함수를 부른다(brain2_core와 같은 약속).
연결 표(고정된 성긴 무작위 연결)는 세계 전체가 함께 쓰고 저장하지 않는다 — `build_table`이 씨앗에서 다시 만든다(난수 용도 S_B2_EXPAND).

  ctx_step   맥락 층: 시상의 습관화 앞의 날감각(시야 빼고) → 느린 평균 − 평생 평균 → 64칸 중 약 10% 켜짐
  amyg_step  주목 칸(상구의 임시 대역) → 서명 구역 펼침(개체마다 따로) → US 다섯 → 통로마다 배움 · 소거 → 두려움 · 끌림

편도체 식은 설계 16절의 "고친 꼴"이다(글 그대로로 되돌리지 않는다): 갈아 끼우는 흔적 · 먼저 온 단서로 배움 · 오차는 US가 온 스텝에만 · 예측은 켜진 단서 전부의 합 ·
세기의 합으로 나눔 · 연합 가능성의 바닥 · w의 위 끝과 느린 샘 · 소거는 맥락 억제로(단서가 꺼지는 스텝에 한 번) · US가 다시 오면 억제부터 풂 · US 뒤 쉬는 틈 ·
제 아픔은 들어온 방위의 개체를 단서에 넣음 · 남의 아픔 통로에서 US를 실은 개체는 단서에서 뺌.
생물학에 없는 지름길은 없다: 세계 좌표 · 개체 번호 · "누가 위험하다"는 꼬리표를 받지 않는다 — 받는 것은 방위 칸에 맺힌 서명 · 가까움 · 표정 색 · 맞은 방위뿐이다.
"""
import math

import numpy as np
from numba import njit

from .brain2 import (AO_ATT_C, AO_ATT_S, AO_ATTR, AO_DW, AO_F0, AO_FC, AO_FEAR, AO_FEAR_PREV, AO_FOCUS, AO_RISE, AO_SURP, AO_US0,
                     AP_ALPHA_E, AP_ALPHA_R, AP_ETA, AP_FLOOR, BI_ATE, BQ_AM_CTX_BIAS, BQ_AM_CTX_FRAC, BQ_AM_CTX_GAIN, BQ_AM_CTX_LIFE,
                     BQ_AM_CTX_TAU, BQ_AM_E_LEAK, BQ_AM_FACE_ON, BQ_AM_FRAC, BQ_AM_NEAR, BQ_AM_NEIGH, BQ_AM_REFR, BQ_AM_TRACE,
                     BQ_AM_TRACE_MIN, BQ_AM_W_LEAK, BQ_AM_WMAX, G_AM_ALPHA, G_AM_PAR, G_AM_SCALE, G_AM_US, K_AM_ASSOC, K_AM_CAGE,
                     K_AM_CLIFE, K_AM_CSLOW, K_AM_E, K_AM_FPAIN, K_AM_OUT, K_AM_REFR, K_AM_W, K_AM_ZBAR, K_AM_ZCTX, K_AM_ZLAST,
                     K_AM_ZS, K_PERSIST, K_SC_OUT, L_SW_AMYG, L_SW_SC, N_CTX, N_SIG, N_US, N_Z, N_ZS, PS_FEAR, SENS_PER, US_FOOD, US_OTHER,
                     US_PAIN, US_TOUCH, SCO_WIN)
from .brain2 import BQ_AM_PH_NOW      # brain-innate: 놀람이 연합 가능성을 바로 되살리는 몫
from .brain2 import CBO_LOST, CBO_PAIN_EFF, CBO_TOUCH_SHARE, K_CB_OUT, L_SW_CB, US_LOST
from .brain2 import G_SOC_ASSOC, K_SOC_OUT, L_SW_PLACE, L_SW_SOC, SOO_GATE
from .brain2_place import place_ctx_bias
from .rng import S_B2_EXPAND, normal, u01
from .visionmap import sec_center

_NCELL_SIG = N_ZS
_CTX_BIAS = 1                    # 맥락 표의 줄마다 마지막 칸 = 그 맥락 칸의 고정된 치우침(무작위 · 표준 정규)


# =====================================================================================================================
# 연결 표 — 세계 전체가 함께 쓰는 고정된 성긴 무작위 연결(저장 안 한다)
# =====================================================================================================================
@njit(cache=True)
def _fill_sparse(tbl, off, stride, n_cell, n_in, fan, seed, zone):
    """tbl[off + 칸 × stride + 입력]에 칸마다 입력 fan개(순위가 앞선 것 · 부호 섞인 표준 정규 가중치)를 채운다. 난수는 (씨앗, S_B2_EXPAND, 구역 × 2 + 0 순위 · 1 가중치, 칸 × 입력 수 + 입력)."""
    rank = np.empty(n_in)
    for c in range(n_cell):
        for j in range(n_in):
            rank[j] = u01(seed, S_B2_EXPAND, zone * 2, c * n_in + j)
        for _ in range(min(fan, n_in)):
            best = -1
            bv = 2.0
            for j in range(n_in):
                if rank[j] < bv:
                    bv = rank[j]
                    best = j
            rank[best] = 3.0                                     # 뽑았다
            tbl[off + c * stride + best] = normal(seed, S_B2_EXPAND, zone * 2 + 1, c * n_in + best)


@njit(cache=True)
def _build(tbl, seed, nsec, nci, fan_sig, fan_ctx, half, fovea):
    _fill_sparse(tbl, 0, N_SIG, N_ZS, N_SIG, fan_sig, seed, 0)                         # 서명 구역: 160 × 8
    o = N_ZS * N_SIG
    _fill_sparse(tbl, o, nci + _CTX_BIAS, N_CTX, nci, fan_ctx, seed, 1)               # 맥락 층: 64 × (입력 + 치우침)
    for c in range(N_CTX):
        tbl[o + c * (nci + _CTX_BIAS) + nci] = normal(seed, S_B2_EXPAND, 3, c)
    o += N_CTX * (nci + _CTX_BIAS)
    for k in range(nsec):                                                              # 방위 칸 가운데의 (cos, sin) — 시야각 안을 칸으로 가른 것
        th = sec_center(k, half, nsec, fovea)
        tbl[o + k] = math.cos(th)
        tbl[o + nsec + k] = math.sin(th)


_CACHE: dict = {}


def build_table(seed: int, nsec: int, nci: int, fan_sig: int, fan_ctx: int, fov: float, fovea: float = 0.0) -> np.ndarray:
    """펼침 층 · 맥락 층의 연결 표(float64 1차원): [서명 160 × 8] [맥락 64 × (nci + 1)] [방위 칸 cos nsec] [방위 칸 sin nsec]."""
    key = (int(seed), int(nsec), int(nci), int(fan_sig), int(fan_ctx), float(fov), float(fovea))
    t = _CACHE.get(key)
    if t is None:
        t = np.zeros(N_ZS * N_SIG + N_CTX * (nci + _CTX_BIAS) + 2 * nsec)
        _build(t, int(seed), int(nsec), int(nci), int(fan_sig), int(fan_ctx), 0.5 * float(fov), float(fovea))
        t.setflags(write=False)
        _CACHE[key] = t
    return t


# =====================================================================================================================
# 작은 도우미
# =====================================================================================================================
@njit(cache=True)
def _top_k(score, k, out):
    """score가 가장 큰 k칸을 out에 1로 쓴다(같으면 앞 칸). out은 0으로 시작한다.
    한 번만 훑으며 센 차례로 k개를 들고 간다 — "가장 센 칸을 k번 고르기"와 같은 칸들이 켜진다(값이 같으면 앞 번호가 이긴다 · NaN과 이미 켜진 칸은 안 고른다)."""
    n = score.shape[0]
    if k <= 0:
        return
    tv = np.empty(k)
    ti = np.empty(k, dtype=np.int64)
    m = 0
    for i in range(n):
        if out[i] != 0.0:
            continue
        v = score[i]
        if not (v > -1e300):
            continue
        if m == k and not (v > tv[k - 1]):
            continue
        j = m if m < k else k - 1
        while j > 0 and tv[j - 1] < v:
            tv[j] = tv[j - 1]
            ti[j] = ti[j - 1]
            j -= 1
        tv[j] = v
        ti[j] = i
        if m < k:
            m += 1
    for j in range(m):
        out[ti[j]] = 1.0


@njit(cache=True)
def _sig_code(ex, sens, o_sig, sector, nact, out):
    """방위 칸 sector에 보이는 서명(8차원)을 서명 구역 160칸으로 펼쳐 가장 센 nact칸을 1로 쓴다(out은 0으로 시작). 서명이 모두 0이면 아무 칸도 안 켠다."""
    tot = 0.0
    x = np.empty(N_SIG)
    for j in range(N_SIG):
        v = sens[o_sig + sector * N_SIG + j]
        if v != v:
            v = 0.0
        x[j] = v
        tot += abs(v)
    if tot < 1e-6:
        return False
    score = np.empty(N_ZS)
    for c in range(N_ZS):
        a = 0.0
        for j in range(N_SIG):
            a += ex[c * N_SIG + j] * x[j]
        score[c] = a
    _top_k(score, nact, out)
    return True


SIGM_SLOTS = 5                  # 한 개체 · 한 스텝에 묻는 방위는 많아야 다섯(주목 · 양옆 · 맞은 방위 · 닿은 방위)
SIGM_W = 2 + N_ZS               # 칸 하나 = (방위, 서명 있음, 부호 N_ZS칸)
SIGM_LEN = 1 + SIGM_SLOTS * SIGM_W


@njit(cache=True)
def _sig_code_m(ex, sens, o_sig, sector, nact, out, memo):
    """_sig_code와 같은 값을 낸다(out은 0으로 시작). 한 개체 · 한 스텝 안에서 같은 방위를 다시 물으면 memo에 적어 둔 것을 베낀다 — 편도체와 해마가 같은 개체의
    서명을 따로 펼치지 않게 하는 속도 장치다(결과는 비트까지 같다). memo[0] = 적힌 수(부르는 쪽이 0으로 두고 넘긴다) · 그 뒤 칸마다 (방위, 서명 있음, 부호).
    ex · sens · o_sig · nact가 같은 호출끼리만 한 memo를 쓴다."""
    n = int(memo[0])
    for s in range(n):
        base = 1 + s * SIGM_W
        if memo[base] == sector:
            if memo[base + 1] == 0.0:
                return False
            for i in range(N_ZS):
                out[i] = memo[base + 2 + i]
            return True
    ok = _sig_code(ex, sens, o_sig, sector, nact, out)
    if n < SIGM_SLOTS:
        base = 1 + n * SIGM_W
        memo[base] = sector
        memo[base + 1] = 1.0 if ok else 0.0
        if ok:
            for i in range(N_ZS):
                memo[base + 2 + i] = out[i]
        memo[0] = n + 1
    return ok


# =====================================================================================================================
# 맥락 층(설계 8.1 · 16절 끝): 깔린 감각의 느린 평균에서 제 평생 평균을 뺀 값을 작은 펼침 층으로
# =====================================================================================================================
@njit(cache=True)
def ctx_step(b, g, L, P, obs, groups, ex):
    """시상이 obs를 덮기 전에 부른다. 입력은 시야가 아닌 감각 묶음의 날값(시상의 습관화 앞 — 깔린 냄새 · 온도 같은 것이 맥락이다).
    느린 평균 − 평생 평균(처음 몇 스텝은 지금까지의 평균 — 태어난 첫 스텝은 둘 다 지금 값)을 이득으로 키워 64칸의 맥락 층에 펼치고 가장 센 약 10%만 켠다.
    입력이 거의 0이면 칸마다 고정된 치우침이 맥락 부호를 정해 평소의 맥락이 흔들리지 않는다."""
    if L[L_SW_AMYG] == 0:
        return
    ns = groups.shape[0]
    nci = 0
    for m in range(2, ns):
        nci += groups[m, 1]
    nsec = groups[0, 1]
    o_ctx = N_ZS * N_SIG
    if ex.shape[0] < o_ctx + N_CTX * (nci + _CTX_BIAS) + 2 * nsec:
        return                                                     # 연결 표가 없다(이 호출은 편도체를 안 쓴다)
    kslow, klife, kage, kz = L[K_AM_CSLOW], L[K_AM_CLIFE], L[K_AM_CAGE], L[K_AM_ZCTX]
    age = b[kage]
    tau_s = max(P[BQ_AM_CTX_TAU], 1.0)
    tau_l = max(P[BQ_AM_CTX_LIFE], 1.0)
    gain = P[BQ_AM_CTX_GAIN]
    inp = np.empty(nci)
    q = 0
    for m in range(2, ns):
        start, n = groups[m, 0], groups[m, 1]
        for i in range(n):
            x = obs[start + i]
            if x != x:
                x = 0.0
            if age < 0.5:                                          # 처음 보는 스텝: 둘 다 지금 값에서 시작(안 그러면 첫 몇 스텝이 터무니없이 큰 "차이"다)
                b[kslow + q] = x
                b[klife + q] = x
            else:
                b[kslow + q] += (x - b[kslow + q]) / tau_s
                b[klife + q] += (x - b[klife + q]) / min(age + 1.0, tau_l)
            v = gain * (b[kslow + q] - b[klife + q])
            inp[q] = min(max(v, -3.0), 3.0)
            q += 1
    b[kage] = min(age + 1.0, 1e7)
    stride = nci + _CTX_BIAS
    bias = P[BQ_AM_CTX_BIAS]
    score = np.empty(N_CTX)
    for c in range(N_CTX):
        a = bias * ex[o_ctx + c * stride + nci]
        for j in range(nci):
            w = ex[o_ctx + c * stride + j]
            if w != 0.0:
                a += w * inp[j]
        score[c] = a
    if L[L_SW_PLACE] != 0:                                         # 조각 12나: 위치 어림이 맥락에 얹힌다(세기 brain2_place_ctx — 0이면 안 닿는다)
        place_ctx_bias(b, L, P, score)
    zc = np.zeros(N_CTX)
    _top_k(score, max(1, int(round(P[BQ_AM_CTX_FRAC] * N_CTX))), zc)
    for i in range(N_CTX):
        b[kz + i] = zc[i]


# =====================================================================================================================
# 편도체(설계 8.1 — 16절의 "고친 꼴")
# =====================================================================================================================
@njit(cache=True)
def amyg_step(b, g, L, P, body, groups, sens, ex, memo):
    """시상 뒤에 부른다. ① 주목 칸(상구의 임시 대역): 두드러짐 = 가까움 + (그 방위에 닿음 · 아픔이 있으면 +1), 가장 센 칸 하나 ② 단서 z_s = 주목 대상(세기 1)과 양옆 방위 칸의
    개체(세기 0.5)의 서명을 개체마다 따로 펼친 부호(칸마다 센 쪽 — 많아야 셋) ③ US 다섯(몸이 겪은 양 ÷ 유전 눈금 · 유전 무게 → [0, 1]) ④ 통로마다: 앞 스텝까지의 흔적(+ 제 아픔 · 닿음이 들어온
    방위의 개체)으로 US가 온 스텝에만 오차를 내 w를 배우고 · US가 없고 단서가 꺼진 스텝에 한 번 맥락 억제를 키운다 ⑤ 흔적을 갈아 끼우고 두려움 · 끌림을 낸다.
    에너지는 만들지 않는다 — 배움 값 Σ|Δ|만 K_AM_OUT의 AO_DW에 적고 bg_step이 K_DW에 이어 담는다.
    memo = 이 개체 · 이 스텝의 서명 부호를 적어 두는 자리(_sig_code_m · 길이 SIGM_LEN · memo[0] = 0으로 받는다 — 뒤에 도는 해마가 이어 쓴다)."""
    ko = L[K_AM_OUT]
    kper = L[K_PERSIST]
    if L[L_SW_AMYG] == 0:
        b[ko + AO_DW] = 0.0
        return
    S = groups[0, 1]
    nci = 0
    for m in range(2, groups.shape[0]):
        nci += groups[m, 1]
    o_cs = N_ZS * N_SIG + N_CTX * (nci + _CTX_BIAS)
    if sens.shape[0] < SENS_PER * S + 4 or ex.shape[0] < o_cs + 2 * S:
        b[kper + PS_FEAR] = 0.0                                    # 몸 쪽 감각이 안 들어온 호출 — 단서가 없다
        b[ko + AO_DW] = 0.0
        return
    oc, osg, ofc, oht, otc, opn = 0, S, 9 * S, 12 * S, 13 * S + 1, 14 * S + 2
    near = P[BQ_AM_NEAR]
    nact = max(1, int(round(P[BQ_AM_FRAC] * N_ZS)))
    neigh = P[BQ_AM_NEIGH]
    kw0, ke0, ka, kzb, kzs, kzl, kzc, kr, kfp = (L[K_AM_W], L[K_AM_E], L[K_AM_ASSOC], L[K_AM_ZBAR], L[K_AM_ZS], L[K_AM_ZLAST],
                                                  L[K_AM_ZCTX], L[K_AM_REFR], L[K_AM_FPAIN])
    gus, gsc, gal, gpr = L[G_AM_US], L[G_AM_SCALE], L[G_AM_ALPHA], L[G_AM_PAR]
    alpha_e = min(max(g[gpr + AP_ALPHA_E], 0.0), 1.0)
    alpha_r = min(max(g[gpr + AP_ALPHA_R], 0.0), 1.0)
    eta = min(max(g[gpr + AP_ETA], 0.0), 1.0)
    floor = min(max(g[gpr + AP_FLOOR], 0.0), 1.0)

    # ---- 앞 스텝의 단서를 밀어 두고 이번 스텝의 단서를 비운다 ----
    for i in range(N_Z):
        b[kzl + i] = b[kzs + i]
        b[kzs + i] = 0.0

    # ---- ① 주목 칸(상구가 꺼져 있으면 임시 대역: 두드러짐 = 가까움 + 맞음 · 닿음 +1, 켜져 있으면 상구가 고른 칸) ----
    focus = -1
    best = 0.0
    hit_tot = 0.0
    touch_tot = 0.0
    for k in range(S + 1):
        h = sens[oht + k]
        t = sens[otc + k]
        if h == h and h > 0.0:
            hit_tot += h
        if t == t and t > 0.0:
            touch_tot += t
    if L[L_SW_SC] != 0:
        focus = int(b[L[K_SC_OUT] + SCO_WIN]) - 1                   # 상구(조각 9)가 이번 스텝에 고른 칸(sc_step이 amyg_step 앞에 돈다). 없으면 −1
    else:
        for k in range(S):                                          # 상구가 꺼져 있으면 조각 8의 임시 대역(그대로 — 비트까지 같다)
            c = sens[oc + k]
            sal = c if (c == c and c > near) else 0.0
            if (sens[oht + k] > 0.0) or (sens[otc + k] > 0.0):
                sal += 1.0
            if sal > best:
                best = sal
                focus = k
    cfoc = 0.0
    if focus >= 0:
        cfoc = sens[oc + focus]
        if cfoc != cfoc or cfoc <= near:
            cfoc = 0.0

    # ---- ② 단서: 개체마다 따로 펼쳐 칸마다 센 쪽 ----
    zs = np.zeros(N_ZS)
    zex = np.zeros(N_ZS)                                            # 표정의 통증 색이 켜진 개체의 부호(남의 아픔 통로에서 단서로 안 친다)
    code = np.zeros(N_ZS)
    face_on = P[BQ_AM_FACE_ON]
    for it in range(3):
        k = focus - 1 if it == 1 else (focus + 1 if it == 2 else focus)
        if focus < 0 or k < 0 or k >= S:
            continue
        c = sens[oc + k]
        if c != c or c <= near:
            continue
        for i in range(N_ZS):
            code[i] = 0.0
        if not _sig_code_m(ex, sens, osg, k, nact, code, memo):
            continue
        w = 1.0 if it == 0 else neigh
        fp = sens[ofc + k * 3]
        for i in range(N_ZS):
            if code[i] > 0.0:
                zs[i] = max(zs[i], w * code[i])
                if fp == fp and fp >= face_on:
                    zex[i] = 1.0
    for i in range(N_ZS):
        b[kzs + i] = zs[i]

    # ---- 제 아픔 · 닿음이 들어온 방위의 개체: 이번 스텝에 처음 보였어도 단서다(방위에 아무도 안 보이면 못 배운다) ----
    srcp = np.zeros(N_ZS)
    srct = np.zeros(N_ZS)
    kh = -1
    bh = 0.0
    kt = -1
    for k in range(S):
        h = sens[oht + k]
        if h == h and h > bh:
            bh = h
            kh = k
        t = sens[otc + k]
        if t == t and t > 0.0 and kt < 0:
            kt = k
    if kh >= 0 and sens[oc + kh] > near:
        _sig_code_m(ex, sens, osg, kh, nact, srcp, memo)
    if kt >= 0 and sens[oc + kt] > near:
        _sig_code_m(ex, sens, osg, kt, nact, srct, memo)
    srch = np.zeros(N_ZS)                                           # 남은 아픔(brain2_hit_hold): 맞은 쪽을 돌아봐 보인 개체. 감각 묶음에 두 칸이 덧붙은 때만
    p_held = 0.0
    if sens.shape[0] > opn + 3 and sens[opn + 2] > 0.0:
        p_held = sens[opn + 2]
        _sig_code_m(ex, sens, osg, int(sens[opn + 3]), nact, srch, memo)

    # ---- ③ US 다섯: 몸이 겪은 양 ÷ 유전 눈금 · 유전 무게, [0, 1]로 묶는다(1에서 포화) ----
    us = np.zeros(N_US)
    p_hit = sens[opn]
    if p_hit != p_hit:
        p_hit = 0.0
    p_us = p_hit                                                    # US로 읽는 아픔: 소뇌(조각 12가)가 켜져 있으면 예측된 몫(내가 가서 부딪혀 생긴 아픔)을 유전 몫만큼 뺀 "남이 만든" 아픔
    cbo = L[K_CB_OUT]
    if L[L_SW_CB] != 0:
        p_us = b[cbo + CBO_PAIN_EFF]
    if p_us > 0.0:                                                  # 아픔 = pain_new의 맞은 몫
        us[US_PAIN] = min(1.0, max(g[gus + US_PAIN], 0.0) * p_us / max(g[gsc + US_PAIN], 1e-6))
    held = p_held > 0.0 and not p_us > 0.0                          # 새 아픔이 있으면 그쪽이 먼저
    if held:
        us[US_PAIN] = min(1.0, max(g[gus + US_PAIN], 0.0) * p_held / max(g[gsc + US_PAIN], 1e-6))
    ate = max(body[BI_ATE], 0.0)
    if ate > 0.0:                                                   # 먹이
        us[US_FOOD] = min(1.0, max(g[gus + US_FOOD], 0.0) * ate / max(g[gsc + US_FOOD], 1e-6))
    if L[L_SW_CB] != 0 and b[cbo + CBO_LOST] > 0.0:                 # 뺏김 = 남이 만든 닿음과 같은 스텝에 온, 소뇌가 예측 못 한 에너지 줄어듦(조각 12가 — 꺼져 있으면 0)
        us[US_LOST] = min(1.0, max(g[gus + US_LOST], 0.0) * b[cbo + CBO_LOST] / max(g[gsc + US_LOST], 1e-6))
    if touch_tot > 0.0 and hit_tot <= 0.0 and p_hit <= 0.0:         # 다정한 닿음 = 맞지 않은 닿음
        us[US_TOUCH] = min(1.0, max(g[gus + US_TOUCH], 0.0) / max(g[gsc + US_TOUCH], 1e-6))
        if L[L_SW_CB] != 0:
            us[US_TOUCH] *= max(b[cbo + CBO_TOUCH_SHARE], 0.0)      # 내가 가서 닿아 예측된 닿음은 상대에 대한 끌림이 아니다(소뇌가 가른 남이 만든 몫만)
    if cfoc > 0.0:                                                  # 남의 아픔 = 주목 대상의 표정에서 통증 색이 켜진 몫(앞 스텝보다 늘어난 만큼)
        rise = sens[ofc + focus * 3] - b[kfp + focus]
        if rise == rise and rise > 0.0:
            us[US_OTHER] = min(1.0, max(g[gus + US_OTHER], 0.0) * rise / max(g[gsc + US_OTHER], 1e-6))
    for k in range(S):
        f = sens[ofc + k * 3]
        b[kfp + k] = f if (f == f and f > 0.0) else 0.0

    # ---- ④ 통로마다 배움 · 소거 ----
    # 속도: 단서 · 맥락 · 흔적은 거의 다 0이다 → 0 아닌 칸의 번호를 한 번 모아 통로 고리들이 그 칸만 돈다(번호 차례 그대로라 합의 차례가 같고,
    # 유한한 가중치 × 0은 합에 더해도 값이 안 바뀐다 — 결과는 비트까지 같다). 가중치가 새는 고리(leak)는 모든 칸을 돈다.
    ix = np.empty(N_CTX + 3 * N_Z, dtype=np.int64)
    xa0, xo0, xb0 = N_CTX, N_CTX + N_Z, N_CTX + 2 * N_Z            # 맥락 칸 [0, n_cx) · 단서 후보 [xa0, +n_za) · 이번에 꺼진 단서 [xo0, +n_zo) · 새 흔적 [xb0, +n_zb)
    nc = 0.0
    n_cx = 0
    for i in range(N_CTX):
        c = b[kzc + i]
        if c != 0.0:
            ix[n_cx] = i
            n_cx += 1
            if c > 0.0:
                nc += 1.0
    nc = max(nc, 1.0)
    wmax = max(P[BQ_AM_WMAX], 1e-6)
    leak_w = 1.0 - min(max(P[BQ_AM_W_LEAK], 0.0), 1.0)
    leak_e = 1.0 - min(max(P[BQ_AM_E_LEAK], 0.0), 1.0)
    zbar_old = np.empty(N_Z)
    n_za = 0
    for i in range(N_Z):
        zbar_old[i] = b[kzb + i]
        if zbar_old[i] != 0.0 or (i < N_ZS and (srcp[i] != 0.0 or srct[i] != 0.0 or srch[i] != 0.0)):
            ix[xa0 + n_za] = i                                      # 통로 가운데 하나에서라도 단서(zp)가 0이 아닐 수 있는 칸
            n_za += 1
    # 단서가 "꺼졌다"는 것은 그 개체가 사라진 것이다. 멀리 보일 때 서명에 잡음이 끼어(세계의 흐림) 켜진 칸 몇 개가 스텝마다 바뀌는 것은 꺼짐이 아니다 —
    # 앞 스텝에 켜졌던 칸의 절반 이상이 아직 켜져 있으면 같은 단서가 이어지는 것으로 보고 "안 왔다"를 세지 않는다(설계 글과 달라진 곳 — 구현 계획에 적었다)
    keep = 0.0
    tot_last = 0.0
    n_zo = 0
    for i in range(N_Z):
        tot_last += b[kzl + i]
        keep += min(b[kzs + i], b[kzl + i])
        if b[kzl + i] > 0.0 and b[kzs + i] == 0.0:
            ix[xo0 + n_zo] = i                                      # 앞 스텝에 켜졌다가 이번에 꺼진 칸
            n_zo += 1
    cont = tot_last > 0.0 and keep >= 0.5 * tot_last
    zp = np.zeros(N_Z)                                              # 후보 밖 칸은 어느 통로에서든 0이다
    dw = 0.0
    surp = 0.0
    f_off_max = 0.0                                                 # 이번 스텝에 꺼진 단서가 통로들에서 못 맞힌 예측의 가장 큰 값(연합 가능성은 통로들이 함께 쓴다)
    n_us = 0
    n_refr = 0
    for u in range(N_US):
        if us[u] > 0.0:
            n_us += 1
        if b[kr + u] >= 0.5:
            n_refr += 1
    for u in range(N_US):
        kw = kw0 + u * N_Z
        ke = ke0 + u * N_CTX
        alpha_u = min(max(g[gal + u], 0.0), 1.0)
        zsum = 0.0
        for q in range(n_za):
            i = ix[xa0 + q]
            v = zbar_old[i]
            if i < N_ZS:
                if u == US_PAIN and srcp[i] > v:
                    v = srcp[i]                                     # 제 아픔: 들어온 방위의 개체를 단서에 넣는다(먼저 온 단서만 쓰면 뒤에서 맞았을 때 영영 못 배운다)
                elif u == US_TOUCH and srct[i] > v:
                    v = srct[i]
                elif u == US_LOST and L[L_SW_CB] != 0 and max(srcp[i], srct[i]) > v:
                    v = max(srcp[i], srct[i])                       # 뺏김: 빼앗은 쪽이 들어온 방위의 개체(맞은 · 닿은 방위 — 조각 12가)
                elif u == US_OTHER and zex[i] > 0.0:
                    v = 0.0                                         # US를 실은 개체는 그 US의 단서에서 뺀다
            if held and u == US_PAIN:
                v = srch[i] if i < N_ZS else 0.0                    # 남은 아픔은 돌아봐 보인 개체 하나에만 묶는다(앞서 본 단서들의 흔적에는 다시 안 싣는다)
            zp[i] = v
            zsum += v
        edot = 0.0
        for q in range(n_cx):
            i = ix[q]
            edot += b[ke + i] * b[kzc + i]
        inh = min(1.0, edot)
        us_u = us[u]
        eps = 0.0
        if us_u > 0.0 and zsum > 0.0:
            wz = 0.0
            for q in range(n_za):
                i = ix[xa0 + q]
                wz += b[kw + i] * zp[i]
            eps = us_u - min(max(wz * (1.0 - inh), 0.0), 1.0)
            if eps > 0.0:                                           # 온 것이 예측보다 크다: 그 맥락의 억제부터 풀고 단서에 싣는다
                rel = alpha_r * eps / nc
                for q in range(n_cx):
                    i = ix[q]
                    if b[kzc + i] > 0.0:
                        old = b[ke + i]
                        new = max(0.0, old - rel * b[kzc + i])
                        dw += abs(new - old)
                        b[ke + i] = new
                step = alpha_u * eps / zsum
                ph_now = P[BQ_AM_PH_NOW]
                eps_c = min(eps, 1.0)
                for q in range(n_za):
                    i = ix[xa0 + q]
                    if zp[i] > 0.0:
                        old = b[kw + i]
                        a_use = 1.0 - b[ka + i]
                        if ph_now > 0.0 and ph_now * eps_c > a_use:
                            a_use = ph_now * eps_c                   # brain-innate: 예상 밖 US는 아는 단서의 연합 가능성도 이 스텝에 바로 되살린다(Pearce-Hall의 한 스텝 지연을 줄임)
                        new = min(wmax, old + step * a_use * zp[i])
                        dw += abs(new - old)
                        b[kw + i] = new
            for q in range(n_za):                                   # 연합 가능성: 놀라게 한 단서에 주의가 붙고 잘 맞히는 단서에서는 빠진다(바닥이 있다)
                i = ix[xa0 + q]
                if zp[i] > 0.0:
                    a_new = max(floor, (1.0 - eta) * (1.0 - b[ka + i]) + eta * abs(eps))
                    b[ka + i] = 1.0 - a_new
        elif us_u <= 0.0:
            # "올 것이 안 왔다"는 단서가 꺼지는 스텝에 한 번만 센다(이어지는 동안에는 안 센다)
            wzo = 0.0
            for q in range(n_zo):
                i = ix[xo0 + q]
                wzo += b[kw + i] * b[kzl + i]
            if n_zo > 0 and not cont:
                f_off = min(max(wzo * (1.0 - inh), 0.0), 1.0)
                eps = -f_off
                if b[kr + u] < 0.5:                                 # 지우지 않고 맥락 억제를 키운다(합이 1을 넘지 않게)
                    room = max(0.0, 1.0 - edot)
                    add = min(alpha_e * f_off, room) / nc
                    for q in range(n_cx):
                        i = ix[q]
                        if b[kzc + i] > 0.0:
                            b[ke + i] += add * b[kzc + i]
                            dw += add * b[kzc + i]
                    f_off_max = max(f_off_max, f_off)
        # US 뒤 흔적 길이만큼은 "안 왔다"를 세지 않는다 · 평생에 걸쳐 아주 느리게 샌다
        if us_u > 0.0:
            b[kr + u] = P[BQ_AM_REFR]
        else:
            b[kr + u] = max(0.0, b[kr + u] - 1.0)
        for i in range(N_CTX):
            b[ke + i] *= leak_e
        for i in range(N_Z):
            b[kw + i] *= leak_w
        surp = max(surp, abs(eps))
        b[ko + AO_US0 + u] = us_u

    # 결과 없이 꺼진 단서(어느 통로에도 US가 없었고 쉬는 틈도 아닌 스텝)는 잘 맞히는 단서다: 연합 가능성이 통로 가운데 가장 큰 놀람(못 맞힌 예측)을 따라 내려간다 → 잠재 억제
    if n_us == 0 and n_refr == 0 and not cont:
        for q in range(n_zo):
            i = ix[xo0 + q]
            a_new = max(floor, (1.0 - eta) * (1.0 - b[ka + i]) + eta * f_off_max)
            b[ka + i] = 1.0 - a_new

    # 사회 예측(조각 13): 남이 평소와 달랐다는 기대 위반이 서면 그 순간 켜진 단서의 연합 가능성(주의)이 오른다. 무게(유전자)가 0이면 안 닿는다.
    # 단서 칸마다 연합 가능성 ← 연합 가능성 + η · (min(1, 무게 × 기대 위반 신호) − 연합 가능성)⁺ (b[ka]는 1 − 연합 가능성이다)
    if L[L_SW_SOC] != 0:
        w_soc = min(max(g[L[G_SOC_ASSOC]], 0.0), 3.0)
        s_soc = b[L[K_SOC_OUT] + SOO_GATE]
        if w_soc > 0.0 and s_soc > 0.0:
            tgt = min(w_soc * s_soc, 1.0)
            for i in range(N_ZS):
                if b[kzs + i] > 0.0:
                    av = 1.0 - b[ka + i]
                    if tgt > av:
                        b[ka + i] = 1.0 - (av + eta * (tgt - av))

    # ---- ⑤ 흔적(갈아 끼우는 꼴 — 쌓지 않는다) · 두려움 · 끌림 ----
    tr = P[BQ_AM_TRACE]
    tmin = P[BQ_AM_TRACE_MIN]
    n_zb = 0
    for i in range(N_Z):
        v = max(b[kzs + i], tr * zbar_old[i])
        b[kzb + i] = v if v >= tmin else 0.0
        if b[kzb + i] != 0.0:
            ix[xb0 + n_zb] = i
            n_zb += 1
    f = np.zeros(N_US)
    for u in range(N_US):
        kw = kw0 + u * N_Z
        ke = ke0 + u * N_CTX
        edot = 0.0
        for q in range(n_cx):
            i = ix[q]
            edot += b[ke + i] * b[kzc + i]
        wz = 0.0
        for q in range(n_zb):
            i = ix[xb0 + q]
            wz += b[kw + i] * b[kzb + i]
        f[u] = min(max(wz * (1.0 - min(1.0, edot)), 0.0), 1.0)
        b[ko + AO_F0 + u] = f[u]
    fear = min(f[US_PAIN] + f[US_OTHER], 1.0)                       # 두려움 = 아픔 통로 + 남의 아픔 통로의 예측
    attr = min(f[US_FOOD] + f[US_TOUCH], 1.0)                       # 끌림 = 먹이 + 닿음 통로
    b[ko + AO_RISE] = max(fear - b[ko + AO_FEAR_PREV], 0.0)         # 두려움의 오름분(노르아드레날린 터짐이 읽는다)
    b[ko + AO_FEAR_PREV] = fear
    b[ko + AO_FEAR] = fear
    b[ko + AO_ATTR] = attr
    b[ko + AO_SURP] = surp                                          # 부호 없는 놀람 |ε|(해마의 쓰기 문이 읽을 자리)
    b[ko + AO_FOCUS] = focus + 1.0 if focus >= 0 else 0.0
    b[ko + AO_FC] = cfoc
    b[ko + AO_ATT_C] = ex[o_cs + focus] * cfoc if focus >= 0 else 0.0     # 주목 칸의 방위(제 몸 기준) × 가까움 — 겉질 입력
    b[ko + AO_ATT_S] = ex[o_cs + S + focus] * cfoc if focus >= 0 else 0.0
    b[ko + AO_DW] = dw
    b[kper + PS_FEAR] = fear
