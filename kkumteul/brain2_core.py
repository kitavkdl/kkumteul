"""뇌 2.0 "가" 단계의 부위 함수. 모두 한 개체의 줄(b · g)만 만진다 — 세계 갈고리와 시험 틀(Lab)이 같은 함수를 부른다.

배치표 L · 설정 묶음 P · 블록 상수(K_ · G_)는 brain2.py에 있다. 병렬 커널이 부르므로 상태 묶음을 거치지 않고 배열을 직접 받는다.
stem_step은 조각 2, nm_step은 조각 3, thal_step은 조각 4, bg_step의 앞 절반(x̂ · 작업 기억 · 사건 시계 · 비평가)은 조각 5, 뒤 절반(Go/NoGo 문 · 시상밑핵 · 버팀)과
motor_step · brain_cost는 조각 6이 채웠다.
  stem_step  뇌간 · 시상하부(조각 2)      nm_step    조절물질 핵(조각 3)       thal_step  시상(조각 4)
  bg_step    기저핵(조각 5 · 6)           motor_step 운동핵(조각 6)           brain_cost 뇌 값(조각 6)
"""
import math

import numpy as np
from numba import njit

from .brain2 import (AX_PAIN, AX_STRESS, BI_ATE, BI_CARE, BI_DISLIKE, BI_ENERGY, BI_FATIGUE, BI_HURT, BI_NM0, BI_PAIN, BI_TEMP, BI_TOUCH,
                     BQ_DRIVE_M, BQ_DRIVE_N, BQ_NM_ACH_AWAKE, BQ_NM_ACH_REM, BQ_NM_ACH_SWS, BQ_NM_DECAY,
                     BQ_NM_DRIVE_GAIN, BQ_NM_NA_PAIN, BQ_NM_OPI_ATE, BQ_NM_OPI_TAU, BQ_NM_OPI_TOUCH, BQ_NM_RBAR_LIFE,
                     BQ_NM_RBAR_TAU, BQ_NM_STRESS_TAU, BQ_WAKE_PAIN, DE_TILDE, DR_NOW, DR_PREV, G_DRIVE_W, G_NM_BIAS,
                     G_NM_GAIN, G_PERSIST, G_REW_W, G_SETPOINT, G_SLEEP, GP_BASE, GP_GAIN, GP_TAU, GS_A_C, GS_A_H,
                     GS_A_N, GS_A_P, GS_T, GS_T_U, GS_TAU_S, GS_TAU_W, GS_THETA_OFF, GS_THETA_ON, K_DELTA, K_DRIVE,
                     BQ_THAL_ACH, BQ_THAL_CLOSE, BQ_THAL_NA, BQ_THAL_SIGMA, G_THAL, G_THAL_GAIN, K_ADAPT, K_DRIVE_DEV,
                     K_THAL_GATE, L_NM, L_SW_THAL, N_TH, TH_BIAS, TH_FLOOR, TH_KAPPA, TH_NORM, TH_RHO,
                     K_NM_AUX, K_NM_BURST, K_NM_DRIVE, K_NM_PREV, K_NM_TONIC, K_PAIN_PREV, K_PERSIST, K_RBAR, K_REW,
                     K_SLEEP, K_SLEEP_BIAS, L_NK, L_SW_NM, L_SW_SLEEP, L_SW_STEM, NM_5HT, NM_ACH, NM_CORT, NM_DA, NM_NA,
                     NM_OPI, NM_OXT, PS_A, PS_FEAR, R_H, R_L, R_P, R_TOT, RB_FAST, RB_LIFE, SL_ASLEEP, SL_COUNT, SL_PSI,
                     SL_S, SL_STAGE, W_LIKE, W_PAIN, W_TONIC,
                     BI_LOST, BQ_CLK_BASES, BQ_CLK_EVENT, BQ_CLK_NOISE, BQ_CLK_OPEN, BQ_CLK_WIDTH, BQ_GAMMA_MAX,
                     BQ_GATE_SLOPE, BQ_PFC_BURST, BQ_SCALE_FLOOR, BQ_SEED, BQ_THETA_PFC, BQ_WM_CLOSED, BQ_X_SIGMA, BQ_WM_DA_W,
                     CR_ALPHA, CR_GAMMA, CR_KAPPA, CR_LAMBDA, CR_SCALE_TAU, DE_RAW, EV_ATE, EV_LOST, EV_PAIN,
                     EV_TOUCH, G_CLK_D, G_CRITIC, G_WM, G_WM_W, K_CLK, K_DRV_PREV, K_EVT_SIG, K_REW_SCALE, K_V_E,
                     K_V_PREV, K_V_W, K_WM, K_X, K_X_PREV, L_H, L_NWM, L_NX, L_SW_CLOCK, L_SW_CRITIC, L_SW_GATE, L_SW_STN, L_SW_WM, N_BASE,
                     N_EVT, WMG_D0, WMG_DA_OPT, WMG_K)
from .brain2 import (BQ_COST_ACT, BQ_COST_PLAST, BQ_COST_REST, BQ_EXPLORE, BQ_EXPLORE_NA, BQ_GATE_ATTACK, BQ_GATE_FEAR, BQ_GATE_WIDTH,
                     BQ_OUT0, BQ_SLEEP_BIAS, BQ_SLEEP_CTX, CH_BACK, CH_FWD, CH_LEFT, CH_RIGHT, CH_STRIKE, CH_WM0, G_GATE, G_THETA,
                     GATE_MAX, GATE_MIN, GT_ALPHA_G, GT_ALPHA_N, GT_K_H, GT_K_RHO, GT_K_STN, GT_K_W, GT_KAPPA, GT_SLOPE,
                     GT_TAU_CH, GT_TAU_STN, K_ACT_SUM, K_CH_A, K_COST, K_CTX_ACT, K_DW, K_GATE, K_GATE_PREV, K_GO, K_NOGO,
                     K_STN, LOOP_OF, N_CH, N_LOOPS)
from .brain2 import BQ_GATE_DA_CLIP, BQ_GATE_ELIG, BQ_GATE_ELIG_ACT, BQ_GATE_REQ, BQ_PFC_LEARN, CH_VOICE0, CH_VOICE1, K_CH_U, L_NC
from .brain2 import BQ_DA_BASE_CLIP, BQ_DA_BASE_TAU, K_DA_BASE
from .brain2 import BQ_COMBO, BQ_COMBO_DECAY, BQ_COMBO_ETA, CB_DW, CB_E, K_COMBO
from .brain2 import BQ_GRAB, BQ_HAND, BQ_LAST, C2_DW, C2_E, K_COMBO2
from .brain2 import BQ_HAB_ACT, BQ_HAB_LIKE, BQ_HAB_TAU_REC, BQ_HAB_TAU_UP, BQ_THAL_KFLOOR, BQ_THAL_KNEED, K_HAB      # 무뎌짐
from .brain2 import AO_ATT_C, AO_ATT_S, BQ_FEAR_DIR, BQ_GATE_ELIG_LAMBDA, G_AM_FLEE, K_GATE_E      # brain-innate: 두려움 방향 · 문 자격 흔적
from .brain2 import AO_ATTR, AO_DW, AO_RISE, BQ_AM_NA, G_AM_OUT, K_AM_OUT, L_SW_AMYG
from .brain2 import BQ_HP_ACH, G_HP_OUT, HO_DW, HO_FAM, HO_NOV, HO_NOV_SLOW, HO_VAL, K_HP_OUT, L_SW_HIPP, W_NOV
from .brain2 import BQ_SC_MIX, G_SC_ORIENT, K_SC_OUT, L_SW_SC, SCO_FWIN, SCO_PRE, SCO_SIN, SCO_TURN, SCO_WIN
from .brain2 import L_SW_REPLAY
from .brain2 import BQ_CB_NA, BQ_CB_SURP_ON, CBO_SURP, K_CB_OUT, L_SW_CB
from .brain2 import BQ_SOC_NA, G_SOC_OUT, K_SOC_OUT, L_SW_SOC, SOO_DW, SOO_EXCESS, SOO_GATE
from .brain2 import G_SR_GAIN, K_SR_S, L_SW_SR, SRS_V, SRS_VPREV
from .brain2 import CS_DW, K_CTX_S, L_SW_CTX_W3
from .brain2 import HR_CH, HR_Q0, K_LANG_H, K_LANG_S, L_SW_LANG, LS_HR_B, LS_HR_K, LS_PUSH, N_HR_A
from .config import ACT_SLEEP, ACT_TURN, BOUT_NM
from .rng import S_B2_CLOCK, S_B2_EXPLORE, normal

_TWO_PI = 2.0 * math.pi
_DEV_MAX = 10.0         # 충동의 한 칸 차이 상한(터무니없이 큰 입력에도 D가 터지지 않게)
_RISE_MAX = 10.0        # 통증 오름분 상한
_A_MAX = 10.0           # 공격 각성 A 상한
_NM_NA = 2              # 몸의 호르몬 수치 가운데 노르아드레날린의 자리(BI_NM0 + 2)
_DT_MAX = 20.0          # δ̃ 상한(터무니없이 큰 입력에도 tanh가 포화로만 가게)
_R_MAX = 10.0           # 비평가가 받는 보상의 상한
_V_MAX = 50.0           # 비평가 가중치의 상한(정상 동작에서는 닿지 않는 안전 끈)
_H_MAX = 1e3            # 겉질 활동의 상한(안전 끈)


@njit(cache=True)
def _need(body, k):
    """충동 k의 현재 몸 값 h_k: 에너지 · 피로 · 체온 차(크기) · 상처."""
    if k == 0:
        return body[BI_ENERGY]
    if k == 1:
        return body[BI_FATIGUE]
    if k == 2:
        return abs(body[BI_TEMP])
    return body[BI_HURT]


@njit(cache=True)
def stem_step(b, g, L, P, body):
    """① 뇌간 · 시상하부: 충동 · 타고난 보상 · 공격 각성 · 잠 스위치(설계 4.1 · 4.3 · 4.5).

    충동 D = (Σ w_k |h*_k − h_k|^n)^(1/m) · 항상성 보상 r_h = D(앞) − D(지금) · 아픔 r_p = −w_pain × 통증 오름분 − w_tonic × 통증 ·
    r = r_h + r_l + r_p(r_l은 앞 스텝의 아편계 터짐 오름분 × w_like · r_n은 해마가 없어 0). 공격 각성 A는 새는 적분기(도발 = 통증의 오름분).
    잠은 압력 S와 졸림 Z의 맞버팀 스위치. 스위치(stem · sleep)가 꺼지면 제 칸을 0으로 둔다."""
    kd, kr, kp, ke, kz = L[K_DRIVE], L[K_REW], L[K_PAIN_PREV], L[K_PERSIST], L[K_SLEEP]
    gsp, gdw, grw, gsl, gps = L[G_SETPOINT], L[G_DRIVE_W], L[G_REW_W], L[G_SLEEP], L[G_PERSIST]
    pain = min(max(body[BI_PAIN], 0.0), _DEV_MAX)

    if L[L_SW_STEM] != 0:
        # ---- 충동과 항상성 보상 ----
        n = P[BQ_DRIVE_N]
        m = max(P[BQ_DRIVE_M], 1e-3)
        acc = 0.0
        kdv = L[K_DRIVE_DEV]
        for k in range(L[L_NK]):
            dev = min(abs(g[gsp + k] - _need(body, k)), _DEV_MAX)
            b[kdv + k] = dev                                    # 시상의 이득(몸 상태 × 감각 묶음)이 읽는다
            acc += max(g[gdw + k], 0.0) * dev ** n
        d_new = acc ** (1.0 / m)
        has_prev = b[kd + DR_PREV] != 0.0                       # 0이면 앞 스텝이 없다(막 태어남)
        d_old = b[kd + DR_NOW]
        r_h = (d_old - d_new) if has_prev else 0.0
        b[kd + DR_PREV] = 1.0 + (d_old if has_prev else d_new)  # "D 앞 + 1": 0은 "없음"의 표지로 남긴다
        b[kd + DR_NOW] = d_new
        # ---- 아픔 · 좋아함 ----
        rise = min(max(pain - b[kp], 0.0), _RISE_MAX)
        r_p = -g[grw + W_PAIN] * rise - g[grw + W_TONIC] * pain
        # 좋아함 = w_like × 아편계 터짐의 오름분(nm_step이 앞 스텝에 쓴 터짐 − 그 앞 스텝 값). 도파민과 다른 길이다(Berridge)
        kb, kq = L[K_NM_BURST], L[K_NM_PREV]
        r_l = max(g[grw + W_LIKE], 0.0) * max(b[kb + NM_OPI] - b[kq + NM_OPI], 0.0)
        if P[BQ_HAB_LIKE] > 0.0:                                # 좋아함 무뎌짐: 되풀이된 맛은 덜 좋다 · 모자람이 크면 덜 무뎌진다. h_l은 원래 좋아함의 크기만큼 오르고 샌다
            kh = L[K_HAB] + L[L_NC]
            h_l = b[kh]
            raw = min(r_l, 1.0)
            r_l *= max(1.0 - P[BQ_HAB_LIKE] * h_l * (1.0 - min(max(d_new, 0.0), 1.0)), 0.0)
            h_l += raw * (1.0 - h_l) - h_l / max(P[BQ_HAB_TAU_REC], 1.0)
            b[kh] = min(max(h_l, 0.0), 1.0)
        r_n = 0.0                                               # 해마가 꺼져 있으면 낯섦이 없어 0
        if L[L_SW_HIPP] != 0:                                   # 해마(조각 10): 낯섦 보상 r_n = w_nov × 낯섦(앞 스텝의 값 — 해마는 이 뒤에 돈다). 무게 w_nov는 유전자이고 기본 0
            r_n = max(g[grw + W_NOV], 0.0) * b[L[K_HP_OUT] + HO_NOV]
        b[kr + R_TOT] = r_h + r_l + r_p + r_n
        b[kr + R_H] = r_h
        b[kr + R_P] = r_p
        b[kr + R_L] = r_l
        b[kp] = pain
        # ---- 공격 각성: 느리게 새는 적분기 ----
        tau = max(g[gps + GP_TAU], 2.0)
        base = g[gps + GP_BASE]
        a = base + (b[ke + PS_A] - base) * (1.0 - 1.0 / tau) + g[gps + GP_GAIN] * rise
        b[ke + PS_A] = min(max(a, 0.0), _A_MAX)
        if L[L_SW_AMYG] == 0:
            b[ke + PS_FEAR] = 0.0                               # 편도체(조각 8)가 꺼져 있으면 두려움은 0 — 켜져 있으면 amyg_step이 이 스텝에 적는다
    else:
        for i in range(2):
            b[kd + i] = 0.0
            b[ke + i] = 0.0
        for i in range(4):
            b[kr + i] = 0.0
            b[L[K_DRIVE_DEV] + i] = 0.0
        b[kp] = 0.0

    # ---- 잠 스위치 ----
    if L[L_SW_SLEEP] != 0:
        asleep = b[kz + SL_ASLEEP] > 0.5
        s = b[kz + SL_S]
        if asleep:
            s -= s / max(g[gsl + GS_TAU_S], 1.0)
        else:
            # 겉질 활동은 stem이 겉질보다 먼저 돌아 앞 스텝의 값(K_CTX_ACT)을 읽는다. 몫(brain2_sleep_cortex)이 0이면 늘 1배(조각 2의 꼴)
            ctx = min(max(b[L[K_CTX_ACT]], 0.0), 1.0)
            share = min(max(P[BQ_SLEEP_CTX], 0.0), 1.0)
            s += (1.0 - s) / max(g[gsl + GS_TAU_W], 1.0) * (1.0 - share * 0.5 * (1.0 - ctx))
        s = min(max(s, 0.0), 1.0)
        psi = b[kz + SL_PSI] + _TWO_PI / max(g[gsl + GS_T], 1.0)
        if psi >= _TWO_PI:
            psi -= _TWO_PI * math.floor(psi / _TWO_PI)
        hunger = max(g[gsp] - body[BI_ENERGY], 0.0)             # 굶주림(에너지 설정점과의 모자람 — 오렉신)
        na = body[BI_NM0 + _NM_NA]
        z = (s + g[gsl + GS_A_C] * math.cos(psi) - g[gsl + GS_A_N] * na - g[gsl + GS_A_P] * pain
             - g[gsl + GS_A_H] * hunger + b[L[K_SLEEP_BIAS]])
        th_on = g[gsl + GS_THETA_ON]
        th_off = min(g[gsl + GS_THETA_OFF], th_on - 0.05)       # 깨는 문턱은 잠드는 문턱보다 늘 낮다(맞버팀)
        loud = pain >= P[BQ_WAKE_PAIN]                          # 큰 자극은 바로 깨운다
        count = b[kz + SL_COUNT]
        if asleep:
            if loud or z < th_off:
                asleep = False
                count = 0.0
            else:
                count += 1.0
        elif z > th_on and not loud:
            asleep = True
            count = 0.0
        stage = 0.0
        if asleep:                                              # 잠든 뒤로 T_u 주기: 앞 4/5 느린파 · 끝 1/5 REM
            tu = max(g[gsl + GS_T_U], 2.0)
            stage = 1.0 if (count % tu) < 0.8 * tu else 2.0
        b[kz + SL_S] = s
        b[kz + SL_PSI] = psi
        b[kz + SL_ASLEEP] = 1.0 if asleep else 0.0
        b[kz + SL_COUNT] = count
        b[kz + SL_STAGE] = stage
    else:
        b[kz + SL_ASLEEP] = 0.0
        b[kz + SL_COUNT] = 0.0
        b[kz + SL_STAGE] = 0.0


@njit(cache=True)
def thal_step(b, g, L, P, obs, groups):
    """② 시상: 적응 → 몸 상태의 이득 → 나눗셈 정규화 → 문(설계 5.1). obs의 감각 묶음 칸을 제자리에서 덮는다(뇌 블록 · 내부 상태 칸은 안 건드린다).

    칸마다: a ← a + ρ(raw − a) · 나가는 값 v = raw − κ_eff · a(부호는 안 뒤집는다 — 길든 뒤 쉬어도 되튐이 없다) · κ_eff = κ × (1 − 노르아드레날린 터짐 × 세기).
    이득 = 1 + Σ 이득행렬 × [충동마다의 모자람 · 깔린 수치 일곱]. 정규화: (1 − n)·v + n·v/(σ + Σ|raw|) — 풀은 **들어온 값(적응 전)**의 합이다
    (길든 칸이 풀을 줄여 도로 키우는 일이 없고, 딴 칸이 길든 칸의 영향을 안 받는다). 문: g = σ(편향 + c · 아세틸콜린)이고
    통증 묶음은 σ(편향 − c' · (아편계 + 노르아드레날린 터짐)). 잠든 동안 보통 묶음은 g = 0(통증 · 큰 소리 묶음은 열림). 지나가는 몫 = 바닥 + (1 − 바닥) · g."""
    ns = groups.shape[0]
    kgate = L[K_THAL_GATE]
    if L[L_SW_THAL] == 0:                                       # 병변: obs 그대로 · 상태 칸은 안 건드린다(적응도 안 쌓고 문 칸은 0 그대로)
        return
    ka, gt, gg = L[K_ADAPT], L[G_THAL], L[G_THAL_GAIN]
    nk, nm = L[L_NK], L[L_NM]
    ncol = nk + nm
    kdv, kt, kb = L[K_DRIVE_DEV], L[K_NM_TONIC], L[K_NM_BURST]
    asleep = L[L_SW_SLEEP] != 0 and b[L[K_SLEEP] + SL_ASLEEP] > 0.5
    ach = b[kt + NM_ACH]
    opi = max(b[kb + NM_OPI], 0.0)
    na = max(b[kb + NM_NA], 0.0)
    dishab = min(max(1.0 - P[BQ_THAL_NA] * na, 0.0), 1.0)
    sigma = max(P[BQ_THAL_SIGMA], 1e-3)
    off = 0
    kfloor = min(max(P[BQ_THAL_KFLOOR], 0.0), 1.0)
    if P[BQ_THAL_KNEED] > 0.0:                                  # 몸의 모자람이 크면 아래 끝이 풀린다(배고플 때 먹이 신호에 덜 길든다) · 유전자 몫은 그대로
        kfloor *= 1.0 - min(P[BQ_THAL_KNEED], 1.0) * min(max(b[L[K_DRIVE] + DR_NOW], 0.0), 1.0)
    for m in range(ns):
        start, n, kind = groups[m, 0], groups[m, 1], groups[m, 2]
        t = gt + m * N_TH
        rho = min(max(g[t + TH_RHO], 0.0), 0.98)
        kappa = min(max(g[t + TH_KAPPA], kfloor if kind != 1 else 0.0), 1.0) * dishab      # 타고난 감각 습관화의 아래 끝(통증 묶음은 뺀다)
        nmix = min(max(g[t + TH_NORM], 0.0), 1.0)
        floor = min(max(g[t + TH_FLOOR], 0.0), 1.0)
        # 몸 상태의 이득
        gain = 1.0
        for k in range(nk):
            gain += g[gg + m * ncol + k] * b[kdv + k]
        for j in range(nm):
            gain += g[gg + m * ncol + nk + j] * b[kt + j]
        gain = min(max(gain, 0.0), 5.0)
        pool = 0.0                                              # 정규화 풀: 들어온 값의 크기 합
        for i in range(n):
            raw = obs[start + i]
            if raw != raw:
                raw = 0.0
            pool += abs(raw)
        # 문
        if kind == 1:
            x = g[t + TH_BIAS] - P[BQ_THAL_CLOSE] * (opi + na)
        else:
            x = g[t + TH_BIAS] + P[BQ_THAL_ACH] * ach
        x = min(max(x, -30.0), 30.0)
        gm = 1.0 / (1.0 + math.exp(-x))
        if asleep and kind == 0:
            gm = 0.0
        pas = floor + (1.0 - floor) * gm
        b[kgate + m] = pas
        scale = (1.0 - nmix) + nmix / (sigma + pool)
        for i in range(n):
            raw = obs[start + i]
            if raw != raw:
                raw = 0.0
            a = b[ka + off + i]
            a += rho * (raw - a)                                # 적응: 그 칸에만 듣는다
            b[ka + off + i] = a
            v = raw - kappa * a
            if raw >= 0.0:                                      # 길든 값이 입력의 부호를 뒤집지 않는다
                v = max(v, 0.0)
            else:
                v = min(v, 0.0)
            obs[start + i] = v * gain * scale * pas
        off += n


@njit(cache=True)
def evt_step(b, L, body):
    """보상 통로 넷(먹이 · 아픔 · 뺏김 · 닿음)의 이번 스텝 값을 K_EVT_SIG에 옮기고 앞 스텝 값을 뒤 넷으로 민다.
    bg_step은 body를 못 받아서 몸 신호를 이 칸으로 건네받는다(agent_pre가 stem_step 앞에서 부른다)."""
    if L[L_SW_CLOCK] == 0:                                      # 시계를 끊으면 건네받을 일이 없다
        return
    k = L[K_EVT_SIG]
    for c in range(N_EVT):
        b[k + N_EVT + c] = b[k + c]
    b[k + EV_ATE] = min(max(body[BI_ATE], 0.0), _DEV_MAX)
    b[k + EV_PAIN] = min(max(body[BI_PAIN], 0.0), _DEV_MAX)
    b[k + EV_LOST] = min(max(body[BI_LOST], 0.0), _DEV_MAX)
    b[k + EV_TOUCH] = min(max(body[BI_TOUCH], 0.0), _DEV_MAX)


@njit(cache=True)
def _micro(y, i, nb, width):
    """미세 자극(Ludvig 2008): 새는 흔적 y 위에 놓인 가우스 바탕 nb개 가운데 i번째 × y. 늦을수록 낮고 넓다."""
    c = (i + 1.0) / nb
    return math.exp(-(y - c) * (y - c) / (2.0 * width * width)) * y


@njit(cache=True)
def _combo_learn(b, L, P, da):
    """조합 행동의 배움: 앞 스텝까지 고른 흔적(고른 상대의 특징 − 후보 평균 · stages가 적는다) × 지금 온 도파민 → 그 동작의 무게. 흔적은 가라앉는다."""
    k = L[K_COMBO]
    for q in range(16):
        e = b[k + CB_E + q]
        if e != 0.0:
            b[k + CB_DW + q] = min(max(b[k + CB_DW + q] + P[BQ_COMBO_ETA] * da * e, -3.0), 3.0)
            e *= P[BQ_COMBO_DECAY]
            b[k + CB_E + q] = e if abs(e) > 1e-6 else 0.0
    if P[BQ_LAST] > 0.5 or P[BQ_HAND] > 0.5 or P[BQ_GRAB] > 0.5:          # 둘째 묶음(그 이 · 손 · 잡기)도 같은 식
        k = L[K_COMBO2]
        for q in range(15):
            e = b[k + C2_E + q]
            if e != 0.0:
                b[k + C2_DW + q] = min(max(b[k + C2_DW + q] + P[BQ_COMBO_ETA] * da * e, -3.0), 3.0)
                e *= P[BQ_COMBO_DECAY]
                b[k + C2_E + q] = e if abs(e) > 1e-6 else 0.0


@njit(cache=True)
def bg_step(b, g, L, P, h, n_hidden, key_id, step, rfx_c=0.0, rfx_s=0.0, orx=0.0, hstr=0.0):
    """⑦ 기저핵: 입력 x̂ · 작업 기억 칸 · 사건 시계 · 비평가 · Go/NoGo 문(설계 6.0 ~ 6.2).

    차례: ㉠ 앞이마 고리(작업 기억 칸 넷 — 통로 CH_WM0 ~ 3)의 문을 셈한다 — 입력은 앞 스텝의 x̂(이번 x̂는 이 칸들의 값을 품어서 아직 없다) · 터짐은
    앞 스텝의 것. 그 문 값이 칸의 쓰기 몫이다(`brain2_wm_closed` 아래는 0) → 작업 기억 칸을 고친다(칸이 새로 쓰이면 그 칸의 시계가 다시 선다) ·
    보상 통로의 사건을 본다 →
    ㉡ 이번 스텝의 x̂를 짓는다(겉질 활동 양 · 음 몫 · 작업 기억 양 · 음 몫 · A · 두려움 · 사건 시계 72칸, 모두 0 이상 · σ_x + Σx로 나눔) →
    ㉢ δ = r + γV(지금) − V(앞)를 내고 비평가를 배운다(걸음을 앞 입력의 크기로 나눔) → 적격 흔적에 이번 입력을 더한다 →
    ㉣ 문: 앞 입력(K_X_PREV)과 그 입력으로 낸 문으로 G · N을 배운다(이번 스텝의 도파민 터짐) → 나머지 고리 다섯의 문을 이번 x̂로 셈한다.
    δ는 설계 6.0 끝 줄의 "배운 뒤 셈"과 같은 값이다(V(지금)이 필요해서 x̂를 먼저 짓는다 — 시제품의 차례).
    rfx_c · rfx_s = 인간 재료(호르몬 가지)의 어미 냄새 쪽 돌기 반사: 방위(cos · sin) 성분 × 반사 이득이 운동 통로 문턱을 미는 크기 — 두려움 방향과 같은 자리 · 같은 길(문 경쟁에 들어가고 다른 충동이 이길 수 있다). 0이면 옛과 같다.
    orx = 인간 재료(호르몬 가지)의 굶주림 각성(오렉신 → 중뇌 걷기 중추): 앞 통로의 문턱을 이만큼 내린다(같은 길 · 0이면 옛과 같다)."""
    dw0 = b[L[K_AM_OUT] + AO_DW]
    if L[L_SW_HIPP] != 0:
        dw0 += b[L[K_HP_OUT] + HO_DW]                           # 해마가 쓴 크기(개체 칸 값 · 낯익음 · 사건 칸 세기의 바뀐 몫)도 배움 값이다
    if L[L_SW_SOC] != 0:
        dw0 += b[L[K_SOC_OUT] + SOO_DW]                          # 사회 예측이 쓴 크기(W의 바뀐 몫)도 배움 값이다
    b[L[K_DW]] = dw0                                            # 이번 스텝의 배움 값(편도체가 먼저 적은 몫에 비평가 · 문이 더한다 — brain_cost가 읽는다. 편도체가 꺼져 있으면 0)
    if (L[L_SW_CRITIC] == 0 and L[L_SW_GATE] == 0 and L[L_SW_STN] == 0 and L[L_SW_WM] == 0 and L[L_SW_CLOCK] == 0):
        return                                                  # 기저핵 부위가 모두 병변이면 x̂도 안 짓는다(상태가 한 칸도 안 바뀐다)
    H, nwm, nk, nx = L[L_H], L[L_NWM], L[L_NK], L[L_NX]
    kx, kxp, kw, kc = L[K_X], L[K_X_PREV], L[K_WM], L[K_CLK]
    kv, ke, kdp, kes = L[K_V_W], L[K_V_E], L[K_DRV_PREV], L[K_EVT_SIG]
    gwm, gw, gcd, gcr = L[G_WM_W], L[G_WM], L[G_CLK_D], L[G_CRITIC]
    nh = min(max(n_hidden, 0), H)
    kb, kt = L[K_NM_BURST], L[K_NM_TONIC]

    # ---- ㉠ 작업 기억 칸 · 사건 시계 ----
    sw_wm = L[L_SW_WM] != 0
    sw_clk = L[L_SW_CLOCK] != 0
    # 앞이마 문: 통로 CH_WM0 + j의 문(Go/NoGo · 새는 적분 · 제 문 되먹임 · 시상밑핵을 거친 g). 문턱은 (타고난 θ − 세기 × (NA 터짐 + 도파민 몫 × |DA 터짐|))
    # — 앞 스텝의 터짐. 닫힌 문(g < closed)은 새 값이 안 들어온다
    kgt = L[K_GATE]
    go_a = np.empty(L[L_NC])                                    # 통로마다 Go · NoGo 합(Σ 가중치 × x̂) — _go_nogo가 채우고 _gate_loop이 읽는다
    nogo_a = np.empty(L[L_NC])
    if L[L_SW_GATE] != 0:
        if P[BQ_PFC_LEARN] >= 0.5:                              # 앞이마 고리가 Go/NoGo를 쓰는 판에서만(타고난 꼴은 합을 안 읽는다) — 입력은 앞 스텝의 x̂
            _go_nogo(b, L, CH_WM0, L[L_NC], go_a, nogo_a)
        _gate_loop(b, g, L, P, 5, key_id, step, go_a, nogo_a, rfx_c, rfx_s, orx)
    else:
        for c in range(L[L_NC]):
            b[kgt + c] = 1.0
    closed = min(max(P[BQ_WM_CLOSED], 0.0), 0.99)
    da_t = min(max(b[kt + NM_DA], 0.0), 5.0)                   # 깔린 도파민(너무 적어도 많아도 버팀이 약하다)
    for j in range(nwm):
        wopen = max(b[kgt + CH_WM0 + j] - closed, 0.0) / (1.0 - closed)    # 칸에 새 값이 들어오는 몫 ∈ [0, 1]
        if sw_wm:
            dev = min(max(da_t - g[gw + WMG_DA_OPT], -5.0), 5.0)
            leak = min(max(g[gw + WMG_D0] * (1.0 + g[gw + WMG_K] * dev * dev), 0.0), 1.0)
            acc = 0.0
            for i in range(nh):
                hv = h[i]
                if hv != hv:
                    hv = 0.0
                acc += g[gwm + j * H + i] * min(max(hv, -_H_MAX), _H_MAX)
            new = math.tanh(min(max(acc, -30.0), 30.0))
            b[kw + j] = (1.0 - wopen) * b[kw + j] * (1.0 - leak) + wopen * new
        else:
            b[kw + j] = 0.0
        # 칸마다 사건 흔적: 칸이 새로 쓰인 스텝에 1, 아니면 d배로 샌다
        if sw_clk and sw_wm:
            y = b[kc + j] * min(max(g[gcd + j], 0.0), 0.99)
            if wopen > P[BQ_CLK_OPEN]:
                y = 1.0
            b[kc + j] = y
        else:
            b[kc + j] = 0.0
    for c in range(N_EVT):                                     # 보상 통로: 값의 오름분이 문턱을 넘은 스텝이 사건
        if sw_clk:
            y = b[kc + nwm + c] * min(max(g[gcd + nwm + c], 0.0), 0.99)
            if b[kes + c] - b[kes + N_EVT + c] > P[BQ_CLK_EVENT]:
                y = 1.0
            b[kc + nwm + c] = y
        else:
            b[kc + nwm + c] = 0.0

    # ---- ㉡ 이번 스텝의 x̂ ----
    for i in range(nx):
        b[kxp + i] = b[kx + i]
    total = 0.0
    for i in range(H):
        hv = 0.0
        if i < nh:
            hv = h[i]
            if hv != hv:
                hv = 0.0
            hv = min(max(hv, -_H_MAX), _H_MAX)
        b[kx + i] = max(hv, 0.0)
        b[kx + H + i] = max(-hv, 0.0)
        total += abs(hv)
    b[L[K_CTX_ACT]] = min(total / max(nh, 1), 1.0)             # 겉질 활동(평균 |h|) — 다음 스텝의 수면 압력이 읽는다
    base = 2 * H
    for j in range(nwm):
        m = b[kw + j]
        b[kx + base + j] = max(m, 0.0)
        b[kx + base + nwm + j] = max(-m, 0.0)
        total += abs(m)
    base += 2 * nwm
    pa = min(max(b[L[K_PERSIST] + PS_A], 0.0), _A_MAX)
    fear = min(max(b[L[K_PERSIST] + PS_FEAR], 0.0), _A_MAX)
    b[kx + base] = pa
    b[kx + base + 1] = fear
    total += pa + fear
    base += 2
    nb = min(max(int(P[BQ_CLK_BASES]), 1), N_BASE)
    width = max(P[BQ_CLK_WIDTH], 1e-3)
    noise = P[BQ_CLK_NOISE]
    seed = int(P[BQ_SEED])
    nclk = L[L_NX] - base                                      # 사건 시계 칸 수(72)
    for i in range(nclk):
        b[kx + base + i] = 0.0
    if sw_clk:
        for j in range(nwm + N_EVT):                           # 흔적마다 제 잡음(용도 S_B2_CLOCK: 개체 id, 스텝 × 시계 칸 수 + 흔적 번호)
            y = b[kc + j]
            if y > 0.0 and noise > 0.0:
                y = max(y * (1.0 + noise * normal(seed, S_B2_CLOCK, key_id, step * nclk + j)), 0.0)
            if j < nwm:
                for s in range(2):                             # 칸의 양 · 음 몫 × 바탕
                    m = b[kw + j]
                    mm = max(m, 0.0) if s == 0 else max(-m, 0.0)
                    if mm > 0.0 and y > 0.0:
                        off = base + (s * nwm + j) * N_BASE
                        for i in range(nb):
                            v = mm * _micro(y, i, nb, width)
                            b[kx + off + i] = v
                            total += v
            elif y > 0.0:
                off = base + 2 * nwm * N_BASE + (j - nwm) * N_BASE
                for i in range(nb):
                    v = _micro(y, i, nb, width)
                    b[kx + off + i] = v
                    total += v
    inv = 1.0 / (max(P[BQ_X_SIGMA], 1e-3) + total)
    for i in range(nx):
        b[kx + i] *= inv

    # ---- ㉢ 비평가: δ와 배움 ----
    if L[L_SW_CRITIC] == 0:
        b[L[K_DELTA] + DE_RAW] = 0.0
        b[L[K_DELTA] + DE_TILDE] = 0.0
        b[L[K_DA_BASE]] = 0.0
        for i in range(nx + nk):
            b[kv + i] = 0.0
            b[ke + i] = 0.0
        b[L[K_V_PREV]] = 0.0
    else:
        _critic(b, g, L, P)
        if P[BQ_COMBO] > 0.5:
            _combo_learn(b, L, P, _da_signal(b, g, L, P))

    # ---- ㉣ 문: 배움 → 나머지 고리 다섯의 문 ----
    kgp = L[K_GATE_PREV]
    nc = L[L_NC]
    if L[L_SW_GATE] != 0:
        gate_learn(b, g, L, P, _da_signal(b, g, L, P))
        _go_nogo(b, L, 0, CH_WM0, go_a, nogo_a)                 # 나머지 고리 다섯의 통로(0 ~ CH_WM0 − 1): 배운 뒤의 가중치 × 이번 x̂
        for lp in range(N_LOOPS - 1):
            _gate_loop(b, g, L, P, lp, key_id, step, go_a, nogo_a, rfx_c, rfx_s, orx, hstr)
    else:
        for c in range(nc):
            b[kgt + c] = 1.0
    for c in range(nc):
        b[kgp + c] = min(max(b[kgt + c], 1e-6), 1.0)             # 다음 스텝의 "앞 스텝의 문"(0은 "앞 스텝 없음"의 표지라 아래를 묶는다)


@njit(cache=True)
def _critic(b, g, L, P):
    """㉢의 몸통: δ와 TD(λ) 배움(bg_step이 x̂를 지은 뒤 부른다). |Δv|를 K_DW에 더한다."""
    nx, nk = L[L_NX], L[L_NK]
    kx, kxp = L[K_X], L[K_X_PREV]
    kv, ke, kdp = L[K_V_W], L[K_V_E], L[K_DRV_PREV]
    gcr, kt = L[G_CRITIC], L[K_NM_TONIC]
    kdev = L[K_DRIVE_DEV]
    v_now = 0.0
    v_prev = 0.0
    n_prev = 0.0
    for i in range(nx):
        v_now += b[kv + i] * b[kx + i]
        v_prev += b[kv + i] * b[kxp + i]
        n_prev += b[kxp + i] * b[kxp + i]
    for k in range(nk):
        v_now += b[kv + nx + k] * b[kdev + k]
        v_prev += b[kv + nx + k] * b[kdp + k]
        n_prev += b[kdp + k] * b[kdp + k]
    if L[L_SW_SR] != 0:                                             # 조각 12나: 이어짐 지도가 떠올린 값(Σ M × 칸의 보상)이 V에 유전 무게만큼 더해진다(0이면 비평가는 모른다). 배우는 가중치 v는 그 나머지를 맡는다
        gsr = g[L[G_SR_GAIN]]
        if gsr != 0.0:
            v_now += gsr * b[L[K_SR_S] + SRS_V]
            v_prev += gsr * b[L[K_SR_S] + SRS_VPREV]
    gmax = min(P[BQ_GAMMA_MAX], 0.98)
    ser = min(max(b[kt + NM_5HT], 0.0), 1.0)
    g0 = min(max(g[gcr + CR_GAMMA], 0.0), gmax)
    gam = min(g0 + (gmax - g0) * ser, gmax)
    r = min(max(b[L[K_REW] + R_TOT], -_R_MAX), _R_MAX)
    delta = min(max(r + gam * v_now - v_prev, -_R_MAX), _R_MAX)
    # 눈금: 제 보상 크기의 아주 느린 평균(쓰고 나서 갱신)
    scale = max(b[L[K_REW_SCALE]], P[BQ_SCALE_FLOOR])
    b[L[K_DELTA] + DE_RAW] = delta
    dt = min(max(delta / scale, -_DT_MAX), _DT_MAX)
    # 도파민 기준선(깔린 발화): 보상이 언제 올지 모르면 보상 없는 스텝마다 δ = −(1 − γ)V의 잔 음수가 서고 드문 보상 때만 크게 양수다(평균은 0).
    # 그 잔 음수를 그대로 배우면 "보상 직전이 아닌 모든 상태"의 문이 한쪽으로만 닫힌다(세계 실측) — 기다림의 값은 깔린 도파민(ρ)이 맡는 몫이다(Niv 2007).
    # 그래서 터짐 · 빠짐은 기준선에 대한 차로 읽는다. 기준선은 느리게 따라가되 큰 차는 잘라서(짧은 터짐은 기준선을 못 옮긴다) 따라간다. 쓰고 나서 고친다
    tau_b = P[BQ_DA_BASE_TAU]
    if tau_b >= 1.0:
        base = b[L[K_DA_BASE]]
        ph = dt - base
        cb = max(P[BQ_DA_BASE_CLIP], 0.0)
        b[L[K_DA_BASE]] = base + min(max(ph, -cb), cb) / tau_b
        dt = min(max(ph, -_DT_MAX), _DT_MAX)
    else:
        b[L[K_DA_BASE]] = 0.0
    b[L[K_DELTA] + DE_TILDE] = dt
    b[L[K_REW_SCALE]] += (abs(r) - b[L[K_REW_SCALE]]) / max(g[gcr + CR_SCALE_TAU], 1.0)
    b[L[K_V_PREV]] = v_now
    # TD(λ): 걸음을 앞 입력의 크기로 나눠 빠른 배움에서도 발산하지 않게 한다
    step_size = min(max(g[gcr + CR_ALPHA], 0.0), 1.0) / (1e-3 + n_prev)
    lam = min(max(g[gcr + CR_LAMBDA], 0.0), 1.0)
    dw = 0.0
    for i in range(nx + nk):
        w = min(max(b[kv + i] + step_size * delta * b[ke + i], -_V_MAX), _V_MAX)
        dw += abs(w - b[kv + i])
        b[kv + i] = w
    b[L[K_DW]] += dw
    decay = gam * lam
    for i in range(nx):
        b[ke + i] = decay * b[ke + i] + b[kx + i]
    for k in range(nk):
        b[ke + nx + k] = decay * b[ke + nx + k] + b[kdev + k]
        b[kdp + k] = b[kdev + k]


@njit(cache=True)
def _da_signal(b, g, L, P):
    """도파민 신호 = clip(δ̃, ±brain2_gate_da_clip) × 유전 이득(G_NM_GAIN[도파민]). 문의 배움이 읽는 값이다 — 이번 스텝의 δ̃(한 스텝 늦은 터짐을 읽으면 앞 스텝의
    흔적과 짝이 안 맞는다). 이득 0이거나 nm 병변이면 0이라 "도파민 뺌"이 문 배움에도 절로 먹는다.
    터짐(tanh · 음수는 κ_neg배)과 다른 점 둘(조각 6 실측): ① 음수를 좁히지 않는다 — 좁히면 벌 쪽 배움이 절반이라 보상이 바뀐 뒤 옛 쪽이 안 풀린다(삼가기의 크기는 α_N이 따로 맡는다 — 설계 4.4).
    ② 거의 선형이다 — tanh로 누르면 드문 보상(+)은 1로 눌리고 잦은 작은 빠짐(−)은 그대로라 평균이 음수로 새서 먹이를 부르는 문이 닫힌다."""
    if L[L_SW_NM] == 0:
        return 0.0
    dt = min(max(b[L[K_DELTA] + DE_TILDE], -_DT_MAX), _DT_MAX)
    cl = max(P[BQ_GATE_DA_CLIP], 1e-3)
    return min(max(dt, -cl), cl) * g[L[G_NM_GAIN] + NM_DA]


@njit(cache=True)
def _da_burst(b, g, L):
    """이번 스텝의 도파민 터짐(발화율에 실리는 값) = 도파민 신호 × (음수면 κ_neg). nm_step이 K_NM_BURST에 쓴다."""
    if L[L_SW_NM] == 0:
        return 0.0
    dt = min(max(b[L[K_DELTA] + DE_TILDE], -_DT_MAX), _DT_MAX)
    da = math.tanh(dt)
    if dt < 0.0:
        da *= max(g[L[G_CRITIC] + CR_KAPPA], 0.0)               # 바닥 발화가 낮아 내려갈 폭이 좁다(Bayer & Glimcher 2005)
    return da * g[L[G_NM_GAIN] + NM_DA]


@njit(cache=True)
def nm_step(b, g, L, P, body):
    """⑧ 조절물질 핵: 터짐 일곱과 깔린 수치(설계 4.4 · 6.1). 이번 스텝의 터짐을 K_NM_BURST에 쓰고(다음 스텝의 다른 부위가 읽는다),
    쓰기 전의 값을 K_NM_PREV에 남긴다.

    도파민 터짐 = tanh(δ̃)(δ̃ = δ ÷ 눈금, K_DELTA의 둘째 칸 — 조각 5가 채운다) · 음수면 κ_neg배.
    노르아드레날린 터짐 = tanh(통증 오름분 × 세기) — "나" 단계: 소뇌의 예측 못 한 오차 · 편도체가 이 자리에 더해진다.
    아편계 터짐 = tanh(먹어 얻은 에너지 × 세기 + 닿음 × 세기) — "나" 단계: 큰 스트레스(진통)가 더해진다.
    NA · 아편계는 앞 스텝 값의 decay배로 가라앉는다(한두 스텝짜리). 터짐마다 유전 효과 세기(G_NM_GAIN)를 곱해 쓴다.
    깔림: 앞 다섯은 몸 수치의 사본 + 치우침 · 아세틸콜린은 깸 · 느린파 · REM에 따른 값 + 치우침 · 아편계는 터짐을 느리게 따라간 값 + 치우침.
    r̄ = 타고난 보상의 느린 평균(깔린 도파민 — 설계 6.2의 ρ는 이 값과 그 평생 평균의 차) · K_NM_DRIVE = 뇌 안 신호가 몸의 분비샘에 더할 기울임."""
    kb, kq, kt, kr = L[K_NM_BURST], L[K_NM_PREV], L[K_NM_TONIC], L[K_RBAR]
    kd, kx, ka = L[K_NM_DRIVE], L[K_NM_AUX], L[K_DELTA]
    gb, gg = L[G_NM_BIAS], L[G_NM_GAIN]
    if L[L_SW_NM] == 0:                                         # 병변: 터짐 · 깔림 · 기울임이 모두 0
        for k in range(7):
            b[kb + k] = 0.0
            b[kq + k] = 0.0
            b[kt + k] = 0.0
        for k in range(5):
            b[kd + k] = 0.0
        b[kr + RB_FAST] = 0.0
        b[kr + RB_LIFE] = 0.0
        b[kx + AX_PAIN] = 0.0
        b[kx + AX_STRESS] = 0.0
        return
    for k in range(7):
        b[kq + k] = b[kb + k]

    pain = min(max(body[BI_PAIN], 0.0), _DEV_MAX)
    ate = min(max(body[BI_ATE], 0.0), _DEV_MAX)
    touch = min(max(body[BI_TOUCH], 0.0), _DEV_MAX)
    rise = min(max(pain - b[kx + AX_PAIN], 0.0), _RISE_MAX)
    decay = P[BQ_NM_DECAY]

    # ---- 터짐 ----
    na = max(math.tanh(P[BQ_NM_NA_PAIN] * rise), decay * b[kq + NM_NA])
    if L[L_SW_AMYG] != 0 and P[BQ_AM_NA] > 0.0:                 # 편도체: 두려움의 오름분이 노르아드레날린 터짐을 더 세게 터뜨린다(조각 8)
        na = max(na, math.tanh(P[BQ_AM_NA] * b[L[K_AM_OUT] + AO_RISE]))
    if L[L_SW_CB] != 0 and P[BQ_CB_NA] > 0.0:                   # 소뇌(조각 12가): 예측 못 한 감각(놀람이 문턱을 넘은 만큼)이 노르아드레날린 터짐을 더 세게 터뜨린다
        na = max(na, math.tanh(P[BQ_CB_NA] * max(b[L[K_CB_OUT] + CBO_SURP] - P[BQ_CB_SURP_ON], 0.0)))
    if L[L_SW_SOC] != 0 and P[BQ_SOC_NA] > 0.0:                 # 사회 예측(조각 13): 남이 평소와 달랐다(기대 위반이 문턱을 넘은 만큼)가 노르아드레날린 터짐을 더 세게 터뜨린다
        na = max(na, math.tanh(P[BQ_SOC_NA] * b[L[K_SOC_OUT] + SOO_EXCESS]))
    care = min(max(body[BI_CARE], 0.0), _DEV_MAX)               # 인간 재료 — 호르몬: 아기와 닿음 · 젖 물림 × (옥시토신 + 프로락틴)의 보상(꺼져 있으면 0 · 뇌 신호까지만)
    opi = max(math.tanh(P[BQ_NM_OPI_ATE] * ate * (1.0 - min(max(body[BI_DISLIKE], 0.0), 1.0)) + P[BQ_NM_OPI_TOUCH] * touch + care), decay * b[kq + NM_OPI])
    for k in range(7):
        b[kb + k] = 0.0
    b[kb + NM_DA] = _da_burst(b, g, L)                          # 도파민 터짐(δ̃가 바닥 발화가 낮아 내려갈 폭이 좁다 — Bayer & Glimcher 2005)
    b[kb + NM_NA] = na * g[gg + NM_NA]
    b[kb + NM_OPI] = opi * g[gg + NM_OPI]

    # ---- 깔린 수치 ----
    for k in range(5):
        b[kt + k] = body[BI_NM0 + k] + g[gb + k]
    stage = 0.0
    if L[L_SW_SLEEP] != 0:
        stage = b[L[K_SLEEP] + SL_STAGE]
    if stage > 1.5:
        ach = P[BQ_NM_ACH_REM]
    elif stage > 0.5:
        ach = P[BQ_NM_ACH_SWS]                                  # 느린파 잠에 낮아야 되돌려 틀기가 겉질로 흐른다(9절)
    else:
        ach = P[BQ_NM_ACH_AWAKE]                                # "나" 단계: 해마의 낯섦이 깸의 값에 더해진다
        if L[L_SW_HIPP] != 0:
            ach += P[BQ_HP_ACH] * b[L[K_HP_OUT] + HO_NOV_SLOW]  # 조각 10: 낯섦의 느린 평균 × 세기(잠잘 때는 안 더한다 — 느린파 잠에 낮아야 되돌려 틀기가 흐른다)
    b[kt + NM_ACH] = (ach + g[gb + NM_ACH]) * g[gg + NM_ACH]
    tau_o = max(P[BQ_NM_OPI_TAU], 1.0)
    b[kt + NM_OPI] = b[kt + NM_OPI] + (b[kb + NM_OPI] - b[kt + NM_OPI]) / tau_o   # 터짐을 느리게 따라간다
    b[kt + NM_OPI] = max(b[kt + NM_OPI], 0.0)

    # ---- 보상 빠르기 r̄와 평생 평균 ----
    r = min(max(b[L[K_REW] + R_TOT], -_DEV_MAX), _DEV_MAX)
    b[kr + RB_FAST] += (r - b[kr + RB_FAST]) / max(P[BQ_NM_RBAR_TAU], 1.0)
    b[kr + RB_LIFE] += (r - b[kr + RB_LIFE]) / max(P[BQ_NM_RBAR_LIFE], 1.0)

    # ---- 뇌 안 신호 → 분비샘 기울임 ----
    hunger = max(g[L[G_SETPOINT]] - body[BI_ENERGY], 0.0)
    b[kx + AX_STRESS] += (min(pain + hunger, _DEV_MAX) - b[kx + AX_STRESS]) / max(P[BQ_NM_STRESS_TAU], 1.0)
    sat = 1.0 - min(b[L[K_DRIVE] + DR_NOW], 1.0)                # 충동이 낮을수록 배부름
    safe = 1.0 - min(pain, 1.0)
    gain = P[BQ_NM_DRIVE_GAIN]
    b[kd + NM_DA] = gain * min(max(b[kr + RB_FAST], -1.0), 1.0)   # 보상 빠르기 → 도파민
    b[kd + NM_5HT] = gain * sat * safe                          # 배부름 · 안전 → 세로토닌
    b[kd + NM_NA] = 0.0                                         # 노르아드레날린의 깔림은 몸의 반사(통증 → NA)가 이미 맡는다
    b[kd + NM_OXT] = gain * min(touch, 1.0)                     # 닿음 → 옥시토신
    b[kd + NM_CORT] = gain * min(b[kx + AX_STRESS], 1.0)        # 통증 · 굶주림의 느린 적분 → 코르티솔
    b[kx + AX_PAIN] = pain


@njit(cache=True)
def gate_learn(b, g, L, P, da):
    """문의 3인자 배움(설계 6.2 · OpAL): G_c ← max(하한, G_c + α_G · da · e_c ⊙ G_c) · N_c ← max(하한, N_c − α_N · da · e_c ⊙ N_c).
    da = 도파민 터짐(δ > 0이면 한 것을 더 하게 G↑ N↓ · δ < 0이면 삼가게). 적격 흔적은 한 스텝짜리다: e_c = g_c · m_c · x̂ ÷ ‖x̂‖²(m_c = (1 − k) + k × 앞 스텝의 제안 크기 K_CH_U · k = brain2_gate_elig_act · 0이면 m_c = 1) — 이 입력으로 낸 문 g_c(K_GATE)와
    그때의 입력 x̂(K_X_PREV) — 닫힌 문도 바닥(brain2_gate_elig_floor)만큼은 배운다. 곱셈 항을 안 빼므로 G · N은 [GATE_MIN, GATE_MAX]에서 멈추고 부호가 거꾸로 오면 다시 움직인다. 바뀐 크기 Σ|ΔG| + |ΔN|을 K_DW에 더한다."""
    if P[BQ_GATE_ELIG_LAMBDA] > 0.0:
        _gate_learn_trace(b, g, L, P, da)       # 자격 흔적을 여러 스텝으로(brain-innate) — 꺼져 있으면(0) 아래 옛 꼴 그대로
        return
    nc, nx = L[L_NC], L[L_NX]
    kxp, kgt, kg, kn, gg = L[K_X_PREV], L[K_GATE], L[K_GO], L[K_NOGO], L[G_GATE]
    n2 = 0.0
    for i in range(nx):
        n2 += b[kxp + i] * b[kxp + i]
    if n2 <= 0.0 or da == 0.0:
        return
    inv = 1.0 / (1e-3 + n2)
    floor = min(max(P[BQ_GATE_ELIG], 0.0), 1.0)
    ka = min(max(P[BQ_GATE_ELIG_ACT], 0.0), 1.0)                # "한 일"의 몫: 0이면 옛 꼴 그대로(곱하지 않는다 — 비트까지 같다)
    ku = L[K_CH_U]
    ag = min(max(g[gg + GT_ALPHA_G], 0.0), 1.0) * da
    an = min(max(g[gg + GT_ALPHA_N], 0.0), 1.0) * da
    dw = 0.0
    pfc_learn = P[BQ_PFC_LEARN] > 0.5
    for c in range(nc):
        if c >= CH_WM0 and not pfc_learn:
            continue                                            # 앞이마 통로의 문은 "가"에서 배우지 않는다(타고난 꼴 그대로)
        gc = max(b[kgt + c], floor)                             # 닫힌 문도 바닥만큼은 배운다(안 그러면 문이 닫힌 채 굳는다)
        if ka > 0.0:
            gc *= (1.0 - ka) + ka * b[ku + c]                   # 앞 스텝에 이 통로로 낸 제안이 없었으면 그만큼 공 · 벌을 안 받는다
        if gc <= 0.0:
            continue
        base = c * nx
        for i in range(nx):
            xi = b[kxp + i]
            if xi == 0.0:
                continue
            e = gc * xi * inv
            gv = b[kg + base + i]
            nv = b[kn + base + i]
            g2 = min(max(gv + ag * e * gv, GATE_MIN), GATE_MAX)
            n2v = min(max(nv - an * e * nv, GATE_MIN), GATE_MAX)
            dw += abs(g2 - gv) + abs(n2v - nv)
            b[kg + base + i] = g2
            b[kn + base + i] = n2v
    b[L[K_DW]] += dw


@njit(cache=True)
def _gate_learn_trace(b, g, L, P, da):
    """문 배움의 자격 흔적을 여러 스텝으로(brain2_gate_elig_lambda = λ > 0): 흔적 e[c, i] ← λ·e[c, i] + (gate_learn의 한 스텝 값 gc · x̂ᵢ ÷ (1e-3 + ‖x̂‖²)) 를 **스텝마다** 쌓고
    (도파민이 0인 스텝에도 — 쌓지 않으면 "내가 친 뒤 몇 스텝 뒤에 되맞음"을 못 잇는다), 도파민 터짐 da ≠ 0이면 G ← G + α_G · da · e · G · N ← N − α_N · da · e · N을 **흔적 전체**로 한다
    (한 스텝 값 대신). 닫힌 문 바닥 · 제안 크기 곱 · 앞이마 통로 건너뛰기는 gate_learn과 같다. 같은 입력이 이어지면 흔적의 합이 1/(1 − λ)배까지 커진다. 바뀐 크기는 K_DW에 더한다."""
    nc, nx = L[L_NC], L[L_NX]
    kxp, kgt, kg, kn, gg, ke = L[K_X_PREV], L[K_GATE], L[K_GO], L[K_NOGO], L[G_GATE], L[K_GATE_E]
    lam = min(max(P[BQ_GATE_ELIG_LAMBDA], 0.0), 0.999)
    n2 = 0.0
    for i in range(nx):
        n2 += b[kxp + i] * b[kxp + i]
    inv = 1.0 / (1e-3 + n2)
    floor = min(max(P[BQ_GATE_ELIG], 0.0), 1.0)
    ka = min(max(P[BQ_GATE_ELIG_ACT], 0.0), 1.0)
    ku = L[K_CH_U]
    ag = min(max(g[gg + GT_ALPHA_G], 0.0), 1.0) * da
    an = min(max(g[gg + GT_ALPHA_N], 0.0), 1.0) * da
    dw = 0.0
    pfc_learn = P[BQ_PFC_LEARN] > 0.5
    for c in range(nc):
        if c >= CH_WM0 and not pfc_learn:
            continue
        gc = max(b[kgt + c], floor)
        if ka > 0.0:
            gc *= (1.0 - ka) + ka * b[ku + c]
        if n2 <= 0.0 or gc < 0.0:
            gc = 0.0
        base = c * nx
        for i in range(nx):
            e = lam * b[ke + base + i]
            if gc > 0.0:
                xi = b[kxp + i]
                if xi != 0.0:
                    e += gc * xi * inv
            b[ke + base + i] = e
            if da != 0.0 and e != 0.0:
                gv = b[kg + base + i]
                nv = b[kn + base + i]
                g2 = min(max(gv + ag * e * gv, GATE_MIN), GATE_MAX)
                n2v = min(max(nv - an * e * nv, GATE_MIN), GATE_MAX)
                dw += abs(g2 - gv) + abs(n2v - nv)
                b[kg + base + i] = g2
                b[kn + base + i] = n2v
    b[L[K_DW]] += dw


@njit(cache=True)
def _go_nogo(b, L, c0, c1, go_a, nogo_a):
    """통로 c0 ~ c1 − 1의 Go · NoGo 합(Σᵢ 가중치 × x̂ᵢ)을 go_a · nogo_a에 쓴다. 통로마다 더하는 차례는 i가 커지는 차례 그대로이고 x̂ᵢ = 0인 칸만 건너뛴다
    (유한한 가중치 × 0은 0이라 합이 비트까지 같다). 통로들을 한 고리에서 같이 더해 덧셈 사슬 여럿이 나란히 돈다 — 속도만 다르다."""
    nx = L[L_NX]
    kx, kg, kn = L[K_X], L[K_GO], L[K_NOGO]
    for c in range(c0, c1):
        go_a[c] = 0.0
        nogo_a[c] = 0.0
    for i in range(nx):
        xi = b[kx + i]
        if xi == 0.0:
            continue
        for c in range(c0, c1):
            go_a[c] += b[kg + c * nx + i] * xi
            nogo_a[c] += b[kn + c * nx + i] * xi


@njit(cache=True)
def _gate_loop(b, g, L, P, lp, key_id, step, go_a, nogo_a, rfx_c=0.0, rfx_s=0.0, orx=0.0, hstr=0.0):
    """고리 lp의 통로들의 문(설계 6.2). 입력은 K_X의 지금 값(㉠에서 앞이마 고리를 셈할 때는 앞 스텝의 x̂, 나머지 고리는 이번 x̂).
    a_c = (1 + ρ)·Go − (1 − ρ)·NoGo + 탐색 잡음 → 새는 적분기 A ← A + (a − A)/τ_ch → 제 문 되먹임 A_c' = A + k_h·(2g(앞) − 1) →
    시상밑핵: 같은 고리 1등 · 2등이 가까우면 갈등 = max(0, 1 − 차/폭) · θ_stn = k_stn · 갈등 · s(s는 이번 스텝에 쓰고 나서 지친다) →
    g_c = σ(k · (A_c' − κ · 딴 통로들의 평균 A' − θ_c − θ_stn)). θ_c = 타고난 θ − 앞이마 통로의 터짐 몫 + 두려움(앞뒤 · 돌기) − 공격 각성(치기) − 버팀(k_w · 세로토닌 · V⁺ · (2g(앞) − 1)).
    brain2_gate_req = r > 0이면 겨루기의 "딴 통로들의 평균"에서 딴 통로마다 앞 스텝의 겉질 제안 크기 u_j(K_CH_U · 0 ~ 1)를 곱한 평균을 r만큼 섞는다
    (r = 1: 겉질이 청한 통로끼리만 겨룬다 — 청하지 않은 통로의 활성은 딴 통로를 못 누른다 · Gurney · Prescott · Redgrave 2001의 통로 현저성). 0 = 옛 꼴(비트까지 같다)."""
    nc, nx = L[L_NC], L[L_NX]
    kx, kg, kn, ka = L[K_X], L[K_GO], L[K_NOGO], L[K_CH_A]
    kgt, kgp = L[K_GATE], L[K_GATE_PREV]
    gg, gth = L[G_GATE], L[G_THETA]
    kb, kt, kr = L[K_NM_BURST], L[K_NM_TONIC], L[K_RBAR]
    slope = max(g[gg + GT_SLOPE], 0.0)
    tau_ch = max(g[gg + GT_TAU_CH], 1.0)
    kappa = min(max(g[gg + GT_KAPPA], 0.0), 1.0)
    rho = math.tanh(min(max(g[gg + GT_K_RHO] * (b[kr + RB_FAST] - b[kr + RB_LIFE]), -20.0), 20.0))
    k_h = g[gg + GT_K_H]
    k_w = g[gg + GT_K_W]
    ser = min(max(b[kt + NM_5HT], 0.0), 1.0)
    vplus = min(max(b[L[K_V_PREV]], 0.0), _V_MAX)
    explore = P[BQ_EXPLORE] + P[BQ_EXPLORE_NA] * min(max(b[kt + NM_NA], 0.0), 5.0)
    fear = b[L[K_PERSIST] + PS_FEAR]
    aggr = b[L[K_PERSIST] + PS_A]
    amyg = L[L_SW_AMYG] != 0                                    # 편도체가 켜지면 두려움 · 끌림 → 통로 문턱은 유전자(G_AM_OUT)가 정한다(치기를 삼가라는 식은 없다)
    attract = b[L[K_AM_OUT] + AO_ATTR]
    gao = L[G_AM_OUT]
    hipp = L[L_SW_HIPP] != 0                                    # 해마(조각 10): 주목 개체의 꺼림(−값) · 호감(+값) · 낯익음 → 통로 문턱(유전자 G_HP_OUT · 처음 값 0)
    hv = b[L[K_HP_OUT] + HO_VAL]
    h_aver = max(-hv, 0.0)
    h_like = max(hv, 0.0)
    h_fam = b[L[K_HP_OUT] + HO_FAM]
    ghp = L[G_HP_OUT]
    fdir = amyg and P[BQ_FEAR_DIR] > 0.5                        # brain-innate 두려움 방향: 위협의 방위(주목 칸의 cos · sin × 가까움)로 위협 쪽 통로는 닫고(문턱 +) 반대쪽은 연다(문턱 −)
    f_att_c = b[L[K_AM_OUT] + AO_ATT_C]
    f_att_s = b[L[K_AM_OUT] + AO_ATT_S]
    f_flee = g[L[G_AM_FLEE]] * fear
    soc = L[L_SW_SOC] != 0                                      # 사회 예측(조각 13): 기대 위반 → 통로 문턱(유전자 G_SOC_OUT · 처음 값 0 — 0이면 남이 평소와 달라도 무심)
    soc_v = b[L[K_SOC_OUT] + SOO_GATE]
    gso = L[G_SOC_OUT]
    lang = L[L_SW_LANG] != 0                                    # 말 부위(조각 15): 들은 no · yes가 이 스텝의 운동 통로 문턱을 민다(no = 멈춤 쪽 + · yes = Go 쪽 − · 믿음 유전자가 0이면 0)
    lang_push = b[L[K_LANG_S] + LS_PUSH]
    hr_k = int(b[L[K_LANG_S] + LS_HR_K]) - 1                    # 보상 배움(lang_hear_reward): 이 스텝에 들은 낱말(−1 = 없음) · 배운 Q[k, a]가 통로 a의 문턱을 미는 세기(믿음 × lang_hear_reward_gain)
    hr_b = b[L[K_LANG_S] + LS_HR_B]
    kq = L[K_LANG_H] + HR_Q0
    pfc = P[BQ_PFC_BURST] * (max(b[kb + NM_NA], 0.0) + P[BQ_WM_DA_W] * abs(b[kb + NM_DA]))
    seed = int(P[BQ_SEED])
    width = max(P[BQ_GATE_WIDTH], 1e-3)
    k_req = min(max(P[BQ_GATE_REQ], 0.0), 1.0)
    k_hab = P[BQ_HAB_ACT]                                       # 동작 무뎌짐: h_c가 문턱을 올린다 · 몸의 모자람(충동 D)이 크면 덜
    hab_w = k_hab * (1.0 - min(max(b[L[K_DRIVE] + DR_NOW], 0.0), 1.0))
    kuq = L[K_CH_U]
    if lp == 5 and P[BQ_PFC_LEARN] < 0.5:
        # 앞이마 고리(작업 기억 칸)의 타고난 꼴(조각 5의 문): g = σ(k · (−θ_c + 세기 × (NA 터짐 + 도파민 몫 × |DA 터짐|))) — Go/NoGo · 되먹임 · 겨루기 없이
        # 터짐이 문을 연다. 앞이마 문의 배움은 brain2_gate_pfc_learn을 켠 판에서 본다(설계 7.3 — "다" 단계)
        for c in range(nc):
            if LOOP_OF[c] == lp:
                x = min(max(slope * (pfc - g[gth + c]), -30.0), 30.0)
                b[kgt + c] = 1.0 / (1.0 + math.exp(-x))
        return
    # ---- 활성(활동의 새는 적분) ----
    n = 0
    for c in range(nc):
        if LOOP_OF[c] != lp:
            continue
        n += 1
        go = go_a[c]                                            # Σ Go 가중치 × x̂ · Σ NoGo 가중치 × x̂(_go_nogo가 미리 셈했다)
        nogo = nogo_a[c]
        a = (1.0 + rho) * go - (1.0 - rho) * nogo
        a += explore * normal(seed, S_B2_EXPLORE, key_id, step * nc + c)
        a = min(max(a, -100.0), 100.0)
        b[ka + c] = min(max(b[ka + c] + (a - b[ka + c]) / tau_ch, -100.0), 100.0)
    # ---- 제 문 되먹임 · 1등 2등 · 합 ----
    top1 = -1e30
    top2 = -1e30
    tot = 0.0
    totw = 0.0                                                  # Σ 제안 크기 × A'(brain2_gate_req가 켜졌을 때만 읽는다)
    for c in range(nc):
        if LOOP_OF[c] != lp:
            continue
        gp = b[kgp + c]
        if gp <= 0.0:
            gp = 0.5                                            # 앞 스텝이 없으면 반쯤 열린 것으로 친다
        a_eff = b[ka + c] + k_h * (2.0 * gp - 1.0)
        tot += a_eff
        if k_req > 0.0:
            totw += min(max(b[kuq + c], 0.0), 1.0) * a_eff
        if a_eff > top1:
            top2 = top1
            top1 = a_eff
        elif a_eff > top2:
            top2 = a_eff
    conflict = 0.0
    if n > 1:
        conflict = max(0.0, 1.0 - (top1 - top2) / width)
    # ---- 시상밑핵 ----
    stn = 0.0
    ks = L[K_STN] + lp
    if L[L_SW_STN] != 0:
        s_now = b[ks]
        stn = g[gg + GT_K_STN] * conflict * s_now
        if conflict > 0.0:
            b[ks] = s_now * (1.0 - 1.0 / max(g[gg + GT_TAU_STN], 1.0))
        else:
            b[ks] = 1.0
    # ---- 문 ----
    for c in range(nc):
        if LOOP_OF[c] != lp:
            continue
        gp = b[kgp + c]
        if gp <= 0.0:
            gp = 0.5
        a_eff = b[ka + c] + k_h * (2.0 * gp - 1.0)
        others = 0.0
        if n > 1:
            others = (tot - a_eff) / (n - 1)
            if k_req > 0.0:                                     # 겉질이 청한 통로끼리만: 딴 통로의 활성을 그 통로의 앞 스텝 제안 크기로 무게 준다
                ow = (totw - min(max(b[kuq + c], 0.0), 1.0) * a_eff) / (n - 1)
                others = (1.0 - k_req) * others + k_req * ow
        th = g[gth + c]
        if c >= CH_WM0:
            th -= pfc
        else:
            if amyg:
                th += g[gao + 2 * c] * fear + g[gao + 2 * c + 1] * attract
                if fdir:
                    if c == CH_FWD:                             # 위협이 앞(cos > 0)이면 앞을 더 닫고 · 뒤(cos < 0)면 앞으로 달아나게 연다
                        th += f_flee * f_att_c
                    elif c == CH_BACK:
                        th -= f_flee * f_att_c                  # 위협이 앞이면 뒤를 연다(물러나기)
                    elif c == CH_LEFT:                          # 위협이 왼쪽(sin > 0 · 방위각은 반시계 = 왼쪽)이면 왼쪽 돌기를 닫고
                        th += f_flee * f_att_s
                    elif c == CH_RIGHT:
                        th -= f_flee * f_att_s                  # 오른쪽 돌기를 연다
            elif c == CH_FWD or c == CH_BACK or c == CH_LEFT or c == CH_RIGHT:
                th += P[BQ_GATE_FEAR] * fear
            if hipp:
                th += g[ghp + 3 * c] * h_aver + g[ghp + 3 * c + 1] * h_like + g[ghp + 3 * c + 2] * h_fam
            if soc:
                th += g[gso + c] * soc_v
            if lang:
                th += lang_push
                if hr_k >= 0 and hr_b != 0.0:                   # 배운 Q > 0이면 문턱을 낮춘다(열리기 쉬움) · < 0이면 높인다 — 문을 거치는 길(근육 직결이 아니다)
                    for ai in range(N_HR_A):
                        if HR_CH[ai] == c:
                            th -= hr_b * b[kq + hr_k * N_HR_A + ai]
            if c == CH_FWD:                                     # 인간 재료 — 호르몬: 어미 냄새 쪽 돌기(타고난 충동). 어미가 앞(cos > 0)이면 앞을 열고 뒤를 닫고 · 왼쪽(sin > 0)이면 왼쪽 돌기를 연다. 문 문턱을 밀 뿐이다
                th -= rfx_c
                th -= orx                                       # 굶주림 각성(오렉신 → 걷기 중추): 앞 통로의 문턱만 내린다 · 깨어 있을 때만(human_horm이 셈) · 문 경쟁은 그대로 거친다
            elif c == CH_BACK:
                th += rfx_c
            elif c == CH_LEFT:
                th -= rfx_s
            elif c == CH_RIGHT:
                th += rfx_s
            if c == CH_STRIKE:
                th -= P[BQ_GATE_ATTACK] * aggr
                if hstr > 0.0:                                  # body_horm_brain: 세로토닌 · 코르티솔이 치기 통로를 닫는다(문 겨루기를 거친다)
                    th += hstr / max(slope, 1e-3)
            if k_hab > 0.0:
                th += hab_w * b[L[K_HAB] + c]
        th -= k_w * ser * vplus * (2.0 * gp - 1.0)             # 버팀: 기대 값이 높을 때 세로토닌이 하던 것을 이어 가게 한다
        x = slope * (a_eff - kappa * others - th - stn)
        x = min(max(x, -30.0), 30.0)
        b[kgt + c] = 1.0 / (1.0 + math.exp(-x))


@njit(cache=True)
def motor_step(b, g, L, P, act, out_map):
    """⑩ 운동핵: act(겉질의 제안 u)를 문 지난 명령으로 덮는다. 같은 칸을 나눠 쓰는 앞뒤 · 왼오른은 g_앞 · u⁺ − g_뒤 · u⁻(u⁺ = max(u, 0) · u⁻ = max(−u, 0)),
    그 밖의 통로는 g_c × u_c. 분비 출력 칸 다섯에 K_NM_DRIVE(뇌 안 신호 → 분비 기울임)를 더한다. 잠 출력 칸은 읽어서 졸림 Z의 기울임(K_SLEEP_BIAS)으로만 남기고
    잠 스위치의 상태(잠 +1 · 깸 −1)로 덮는다(뜻대로 눕기는 기울임일 뿐). 이번 스텝의 활동 Σ|문 × 제안|은 K_ACT_SUM에 적는다. 병변이면 그 부분은 겉질의 제안이 그대로 나간다."""
    nc = L[L_NC]
    ncol = act.shape[0]
    total = 0.0
    if L[L_SW_GATE] != 0:
        ku = L[K_CH_U]
        for c in range(nc):                                         # 문을 곱하기 전의 제안 크기(통로마다): 앞뒤 · 왼오른은 제 부호 쪽만 · 소리는 |u| · 나머지는 양수 쪽(음수 = 안 함)
            sign = out_map[c, 1]
            m = 1.0                                                 # 출력이 없는 통로(앞이마)는 늘 1
            if sign != 0:
                m = 0.0
                col = out_map[c, 0]
                if col < ncol:
                    u = act[col]
                    if u != u:
                        u = 0.0
                    if c == CH_VOICE0 or c == CH_VOICE1:
                        m = abs(u)
                    else:
                        m = max(sign * u, 0.0)
                    m = min(m, 1.0)
            b[ku + c] = m
        kg = L[K_GATE]
        for c in range(nc):
            sign = out_map[c, 1]
            if sign == 0:
                continue
            col = out_map[c, 0]
            if col >= ncol:
                continue
            first = True
            for c2 in range(c):
                if out_map[c2, 1] != 0 and out_map[c2, 0] == col:
                    first = False
                    break
            if not first:
                continue                                        # 이 칸은 앞 통로가 이미 셈했다
            gp = -1.0
            gn = -1.0
            for c2 in range(c, nc):
                if out_map[c2, 1] != 0 and out_map[c2, 0] == col:
                    if out_map[c2, 1] > 0:
                        gp = b[kg + c2]
                    else:
                        gn = b[kg + c2]
            u = act[col]
            if u != u:
                u = 0.0
            if gp >= 0.0 and gn >= 0.0:
                new = gp * max(u, 0.0) - gn * max(-u, 0.0)
            elif gp >= 0.0:
                new = gp * u
            else:
                new = gn * u
            total += abs(new)
            act[col] = new
        if P[BQ_HAB_ACT] > 0.0:
            # 무뎌짐 갱신: 한 만큼(문 × 제안 · 자면 0) 오르고 안 한 만큼 돌아온다. 놀람(NA 터짐)은 한꺼번에 푼다(탈습관화)
            kh = L[K_HAB]
            asleep = L[L_SW_SLEEP] != 0 and b[L[K_SLEEP] + SL_ASLEEP] > 0.5
            keep = min(max(1.0 - P[BQ_THAL_NA] * max(b[L[K_NM_BURST] + NM_NA], 0.0), 0.0), 1.0)
            up = 1.0 / max(P[BQ_HAB_TAU_UP], 1.0)
            rec = 1.0 / max(P[BQ_HAB_TAU_REC], 1.0)
            for c in range(CH_WM0):
                if out_map[c, 1] == 0:
                    continue
                use = 0.0 if asleep else min(max(b[kg + c] * b[ku + c], 0.0), 1.0)
                h = b[kh + c]
                h += use * (1.0 - h) * up - (1.0 - use) * h * rec
                b[kh + c] = min(max(h * keep, 0.0), 1.0)
    if L[L_SW_REPLAY] != 0 and L[L_SW_SLEEP] != 0 and b[L[K_SLEEP] + SL_ASLEEP] > 0.5:
        # 되돌려 틀기(조각 11 · 설계 9): 자는 동안 모든 운동 통로의 문은 닫힌다(근육으로 가는 명령 0 — 잠의 근육 풀림). 되돌려 틀기가 몸을 움직이지 않게 한다.
        # 꺼져 있으면 옛 꼴 그대로(세계의 몸이 자는 동안 명령을 따로 무시한다 — body.py)
        for c in range(nc):
            if out_map[c, 1] != 0 and out_map[c, 0] < ncol:
                act[out_map[c, 0]] = 0.0
        total = 0.0
    b[L[K_ACT_SUM]] = total
    if L[L_SW_SC] != 0:
        # 상구의 향하기 반사(설계 5.2 · 15절 ⑩ "문을 지난 명령 + 반사"): 이긴 칸 쪽으로 도는 기울임을 돌기 명령에 더한다(근육을 직접 움직이지 않는다 — 지금 있는 돌기 길 act[ACT_TURN]을 거친다).
        # 시야 칸의 각 th는 왼쪽이 + 이고 돌기 명령도 왼쪽이 +이므로 sin(th)를 그대로 쓴다. 자는 동안 · 이긴 칸이 없으면 0. 이 기울임은 겉질이 낸 제안이 아니라 활동비(K_ACT_SUM)에 안 든다
        ko = L[K_SC_OUT]
        tilt = 0.0
        asleep = L[L_SW_SLEEP] != 0 and b[L[K_SLEEP] + SL_ASLEEP] > 0.5
        if (b[ko + SCO_WIN] > 0.0 or b[ko + SCO_FWIN] > 0.0) and not asleep and ACT_TURN < ncol:   # 이긴 칸이 개체 칸이든 먹이 칸(brain2_sc_food)이든 같은 기울임 · 추력엔 안 닿는다
            tilt = g[L[G_SC_ORIENT]] * b[ko + SCO_SIN] * min(max(b[ko + SCO_PRE], 0.0), 1.0)   # 옛 꼴(더하기) — 곱 차례를 바꾸지 않는다(비트 같음)
            if P[BQ_SC_MIX] > 0.5:                               # 섞기(brain2_sc_orient_mix): 반사 몫 w만큼 겉질 명령을 덮는다 — 명령이 ±1로 꽉 차 있어도 w > 0.5면 방향이 바뀐다
                w = min(max(g[L[G_SC_ORIENT]] * min(max(b[ko + SCO_PRE], 0.0), 1.0), 0.0), 1.0)
                u0 = act[ACT_TURN]
                if u0 != u0:
                    u0 = 0.0
                tilt = w * (b[ko + SCO_SIN] - u0)
            act[ACT_TURN] = min(max(act[ACT_TURN] + tilt, -1.0), 1.0)
        b[ko + SCO_TURN] = tilt
    if L[L_SW_NM] != 0:
        o = int(P[BQ_OUT0]) + BOUT_NM
        if o + 5 <= ncol:
            kd = L[K_NM_DRIVE]
            for k in range(5):
                act[o + k] += b[kd + k]
    if L[L_SW_SLEEP] != 0 and ACT_SLEEP < ncol:
        u = act[ACT_SLEEP]
        if u != u:
            u = 0.0
        b[L[K_SLEEP_BIAS]] = P[BQ_SLEEP_BIAS] * min(max(u, -1.0), 1.0)
        act[ACT_SLEEP] = 1.0 if b[L[K_SLEEP] + SL_ASLEEP] > 0.5 else -1.0


@njit(cache=True)
def brain_cost(b, g, L, P):
    """이번 스텝의 뇌 값(에너지, 설계 10절): 쉬는 값 c_rest(한 스텝에 한 몫) + 활동비 c_act × (Σ|문 × 제안| + Σ|작업 기억|) + 배움 값 c_plast × (Σ|ΔG| + |ΔN| + |Δv|).
    세 갈래를 K_COST에 남겨 세계의 장부 칸(BT2_REST · ACT · PLAST)이 읽는다. 기본 계수는 0이라 값이 0이다."""
    act = b[L[K_ACT_SUM]]
    kw = L[K_WM]
    for j in range(L[L_NWM]):
        act += abs(b[kw + j])
    rest = max(P[BQ_COST_REST], 0.0)
    use = max(P[BQ_COST_ACT], 0.0) * act
    dw = float(b[L[K_DW]])
    if L[L_SW_CTX_W3] != 0:
        dw += b[L[K_CTX_S] + CS_DW]                              # 조각 14: 겉질 빠른 겹의 배움 크기 Σ|Δw_fast| · 잠에서 굳은 겹으로 옮긴 크기(겉질은 이 함수보다 먼저 돈다)
    plast = max(P[BQ_COST_PLAST], 0.0) * dw
    kc = L[K_COST]
    b[kc] = rest
    b[kc + 1] = use
    b[kc + 2] = plast
    return rest + use + plast
