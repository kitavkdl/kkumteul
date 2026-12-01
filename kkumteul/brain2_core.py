"""뇌 2.0 "가" 단계의 부위 함수. 모두 한 개체의 줄(b · g)만 만진다 — 세계 갈고리와 시험 틀(Lab)이 같은 함수를 부른다.

배치표 L · 설정 묶음 P · 블록 상수(K_ · G_)는 brain2.py에 있다. 병렬 커널이 부르므로 상태 묶음을 거치지 않고 배열을 직접 받는다.
stem_step은 조각 2, nm_step은 조각 3, thal_step은 조각 4가 채웠다. 나머지 부위는 아직 비어 있다 — 뒤 조각이 제 함수를 채운다.
  stem_step  뇌간 · 시상하부(조각 2)      nm_step    조절물질 핵(조각 3)       thal_step  시상(조각 4)
  bg_step    기저핵(조각 5 · 6)           motor_step 운동핵(조각 6)           brain_cost 뇌 값(조각 6)
"""
import math

from numba import njit

from .brain2 import (AX_PAIN, AX_STRESS, BI_ATE, BI_ENERGY, BI_FATIGUE, BI_HURT, BI_NM0, BI_PAIN, BI_TEMP, BI_TOUCH,
                     BQ_DRIVE_M, BQ_DRIVE_N, BQ_KAPPA_NEG, BQ_NM_ACH_AWAKE, BQ_NM_ACH_REM, BQ_NM_ACH_SWS, BQ_NM_DECAY,
                     BQ_NM_DRIVE_GAIN, BQ_NM_NA_PAIN, BQ_NM_OPI_ATE, BQ_NM_OPI_TAU, BQ_NM_OPI_TOUCH, BQ_NM_RBAR_LIFE,
                     BQ_NM_RBAR_TAU, BQ_NM_STRESS_TAU, BQ_WAKE_PAIN, DE_TILDE, DR_NOW, DR_PREV, G_DRIVE_W, G_NM_BIAS,
                     G_NM_GAIN, G_PERSIST, G_REW_W, G_SETPOINT, G_SLEEP, GP_BASE, GP_GAIN, GP_TAU, GS_A_C, GS_A_H,
                     GS_A_N, GS_A_P, GS_T, GS_T_U, GS_TAU_S, GS_TAU_W, GS_THETA_OFF, GS_THETA_ON, K_DELTA, K_DRIVE,
                     BQ_THAL_ACH, BQ_THAL_CLOSE, BQ_THAL_NA, BQ_THAL_SIGMA, G_THAL, G_THAL_GAIN, K_ADAPT, K_DRIVE_DEV,
                     K_THAL_GATE, L_NM, L_SW_THAL, N_TH, TH_BIAS, TH_FLOOR, TH_KAPPA, TH_NORM, TH_RHO,
                     K_NM_AUX, K_NM_BURST, K_NM_DRIVE, K_NM_PREV, K_NM_TONIC, K_PAIN_PREV, K_PERSIST, K_RBAR, K_REW,
                     K_SLEEP, K_SLEEP_BIAS, L_NK, L_SW_NM, L_SW_SLEEP, L_SW_STEM, NM_5HT, NM_ACH, NM_CORT, NM_DA, NM_NA,
                     NM_OPI, NM_OXT, PS_A, PS_FEAR, R_H, R_L, R_P, R_TOT, RB_FAST, RB_LIFE, SL_ASLEEP, SL_COUNT, SL_PSI,
                     SL_S, SL_STAGE, W_LIKE, W_PAIN, W_TONIC)

_TWO_PI = 2.0 * math.pi
_DEV_MAX = 10.0         # 충동의 한 칸 차이 상한(터무니없이 큰 입력에도 D가 터지지 않게)
_RISE_MAX = 10.0        # 통증 오름분 상한
_A_MAX = 10.0           # 공격 각성 A 상한
_NM_NA = 2              # 몸의 호르몬 수치 가운데 노르아드레날린의 자리(BI_NM0 + 2)
_DT_MAX = 20.0          # δ̃ 상한(터무니없이 큰 입력에도 tanh가 포화로만 가게)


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
        r_n = 0.0                                               # 해마가 없어 이 단계에서는 w_nov × 낯섦 = 0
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
        b[ke + PS_FEAR] = 0.0                                   # 두려움은 이 단계에서 0(편도체는 "나" 단계)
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
            s += (1.0 - s) / max(g[gsl + GS_TAU_W], 1.0)        # 겉질 활동은 stem이 겉질 앞이라 못 읽는다 — 활동 1로 둔다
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
    for m in range(ns):
        start, n, kind = groups[m, 0], groups[m, 1], groups[m, 2]
        t = gt + m * N_TH
        rho = min(max(g[t + TH_RHO], 0.0), 0.98)
        kappa = min(max(g[t + TH_KAPPA], 0.0), 1.0) * dishab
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
def bg_step(b, g, L, P, h, n_hidden, key_id, step):
    """⑦ 기저핵: 입력 x̂ · 작업 기억 칸 · 사건 시계 · 비평가 · Go/NoGo 문."""
    return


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
    dt = min(max(b[ka + DE_TILDE], -_DT_MAX), _DT_MAX)
    da = math.tanh(dt)
    if dt < 0.0:
        da *= max(P[BQ_KAPPA_NEG], 0.0)                         # 바닥 발화가 낮아 내려갈 폭이 좁다(Bayer & Glimcher 2005)
    na = max(math.tanh(P[BQ_NM_NA_PAIN] * rise), decay * b[kq + NM_NA])
    opi = max(math.tanh(P[BQ_NM_OPI_ATE] * ate + P[BQ_NM_OPI_TOUCH] * touch), decay * b[kq + NM_OPI])
    for k in range(7):
        b[kb + k] = 0.0
    b[kb + NM_DA] = da * g[gg + NM_DA]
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
def motor_step(b, g, L, P, act, out_map):
    """⑩ 운동핵: act를 문 지난 명령으로 덮는다. 비어 있으면 겉질의 제안이 그대로 나간다."""
    return


@njit(cache=True)
def brain_cost(b, g, L, P):
    """이번 스텝의 뇌 값(에너지). 쉬는 값 + 활동비 + 배움 값."""
    return 0.0
