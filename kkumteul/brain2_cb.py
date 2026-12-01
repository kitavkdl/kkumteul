"""뇌 2.0 "나" 단계 조각 12가: 소뇌 — 내 움직임의 결과를 예측하고, 빗나간 만큼을 "남이 만든 감각"으로 가른다(설계 8.3).

한 개체의 줄(b · g)만 만지는 numba 함수 둘이다(brain2_amyg와 같은 약속). 난수를 쓰지 않는다 — 과립층의 성긴 투사는 고정된 정수 해시(아래 `_build_table`)로 모듈을 불러올 때 한 번 만든다.

  cb_pre   감각 뒤 · 시상 앞(맥락 층 바로 뒤)에 부른다. 이번 스텝의 감각 y(평형 · 닿음 · 아픔 · 고유감각 · 시야의 흐름 · 에너지 변화)를 앞 스텝 끝에 낸 예측 ŷ와 견줘
           ε = y − ŷ(등반섬유)를 내고, 앞 스텝의 과립 부호 z로 W를 배운다: W ← W · (1 − 샘) + η · ε · zᵀ / ‖z‖². "올바른 움직임"은 어디에서도 안 준다.
           나가는 것: ㉠ 놀람(|ε|를 칸마다 제 최근 크기로 나눈 값 — nm_step이 노르아드레날린 터짐에 더한다) ㉡ 남이 만든 아픔 · 닿음(편도체가 읽는 US의 몫)
           ㉢ 뺏김(남이 만든 닿음과 같은 스텝에 온, 예측 못 한 에너지 줄어듦 — 편도체의 뺏김 통로의 원천).
  cb_post  운동핵 뒤에 부른다. 이번 스텝의 명령 사본(문을 지난 근육 명령) · 아까 적어 둔 감각 · 겉질 맥락으로 과립 부호 z를 만들고(고정된 성긴 투사 → 가장 센 약 10%만 켬)
           다음 스텝의 감각 예측 ŷ = W · z를 낸다. 배움 값을 K_DW에 더한다(뇌 칸 비용으로 나간다 — 에너지가 생기는 길은 없다).

생물학에 없는 지름길은 없다: 세계 좌표 · 개체 번호 · "누가 쳤다"는 꼬리표를 받지 않는다 — 받는 것은 지금 뇌가 실제로 받는 감각 · 제 명령의 사본 · 겉질 활동뿐이다.
예측하는 감각에서 뺀 것: "든 것의 값" — 뇌 입력에 안 들어온다(body_own의 own는 세계 필드에만 있고 뇌가 안 받는다). 에너지 변화는 몸 신호의 에너지(BI_ENERGY)의 차로 낸다.
"""
import numpy as np
from numba import njit

from .brain2 import (BI_ATE, BI_ENERGY, BQ_CB_ETA, BQ_CB_FAN, BQ_CB_FLOOR, BQ_CB_FRAC, BQ_CB_LEAK, BQ_CB_LOST_GAIN, BQ_CB_LOST_MIN,
                     BQ_CB_LOST_K, BQ_CB_LOST_PAIN, BQ_CB_RS_TAU, BQ_CB_TOUCH_ON, CBO_AGE, CBO_DW, CBO_E_ERR, CBO_ERR, CBO_LOST, CBO_N_LOST, CBO_N_OTHER, CBO_NACT,
                     CBO_OTHER_PAIN, CBO_OTHER_TOUCH, CBO_P_PAIN, CBO_P_TOUCH, CBO_PAIN_EFF, CBO_SURP, CBO_SURP_MAX, CBO_TOUCH_SHARE,
                     CBO_Y_PAIN, CBO_Y_TOUCH, CBP_USE_PAIN, CBP_USE_TOUCH, CH_VOICE0, CH_VOICE1, G_CB_USE, K_CB_OUT, K_CB_PREV, K_CB_RS,
                     K_CB_SIN, K_CB_W, K_CB_YH, K_CB_Z, K_DW, L_NC, L_SW_AMYG, L_SW_CB, N_CBG, N_CBY_FIXED, SENS_PER, SG_BALANCE,
                     SG_PROPRIO)

CB_MAXFAN = 16               # 과립 칸 하나가 받는 입력 수의 위 끝(brain2_cb_fan이 이 아래여야 한다 — 설정 검사)
CB_IN_SCALE_CMD = 2.0        # 입력 줄의 눈금: 명령 사본 · 가까움 · 그 변화 · 고유감각 · 평형 · 겉질 맥락 · 편향(임시 — 뚜렷한 입력이 과립 칸을 이끌고 잔물결은 덜 흔들게)
CB_IN_SCALE_CLOSE = 1.0
CB_IN_SCALE_FLOW = 3.0       # 가까움의 변화는 작아서(±0.1) 키운다
CB_IN_SCALE_PROP = 0.5
CB_IN_SCALE_BAL = 0.5
CB_IN_SCALE_CTX = 0.25
CB_IN_BIAS = 1.0             # 편향 입력(늘 켜진 이끼섬유) — 아무 일도 없는 스텝에도 "아무 일 없음"의 부호가 선다
CB_N_PROP = 10               # 고유감각 칸 수(근육 아홉의 지친 몫 + 온몸의 힘)
CB_N_CTX = 4                 # 겉질 맥락 입력 수(겉질 은닉을 넷으로 묶은 평균)
CB_Y_CLIP = 3.0              # 예측 오차 ε의 안전 끈(에너지 변화 칸이 번식 때 크게 떨어진다)
CB_W_CLIP = 10.0


def _build_table():
    """과립 칸마다 입력 CB_MAXFAN개의 (해시 번호 · 가중치) 표. 입력 번호 = 해시 % 입력 수(입력 수는 시야 칸 수에 기대므로 호출 때 나눈다). 가중치는 균등 넷의 합 → 표준 정규 꼴.
    난수 호출이 아니라 고정된 splitmix64 섞기다(같은 입력 → 늘 같은 표)."""
    u = np.uint64
    with np.errstate(over="ignore"):
        def mix(z):
            z = (z ^ (z >> u(30))) * u(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> u(27))) * u(0x94D049BB133111EB)
            return z ^ (z >> u(31))

        j = np.arange(N_CBG, dtype=np.uint64)[:, None]
        f = np.arange(CB_MAXFAN, dtype=np.uint64)[None, :]
        base = mix(u(0xCB12) + j * u(0x9E3779B97F4A7C15) + f * u(0xC2B2AE3D27D4EB4F))
        idx = (mix(base + u(1)) >> u(2)).astype(np.int64)
        w = np.zeros((N_CBG, CB_MAXFAN))
        for k in range(4):
            w += (mix(base + u(10 + k)) >> u(11)).astype(np.float64) / 9007199254740992.0
        w = (w - 2.0) * np.sqrt(3.0)                                 # 합의 평균 2 · 분산 4/12 → 표준 정규 꼴
    return idx, w


_CB_I, _CB_W = _build_table()


@njit(cache=True)
def _code(u, n_in, fan, nact, z):
    """입력 줄 u(길이 n_in)를 과립 칸 N_CBG로 펼쳐 가장 센 nact칸을 1로 z에 쓴다(z는 0으로 시작 — 같으면 앞 칸)."""
    score = np.empty(N_CBG)
    for j in range(N_CBG):
        a = 0.0
        for f in range(fan):
            a += _CB_W[j, f] * u[_CB_I[j, f] % n_in]
        score[j] = a
    for _ in range(nact):
        best = -1
        bv = -1e300
        for j in range(N_CBG):
            if z[j] == 0.0 and score[j] > bv:
                bv = score[j]
                best = j
        if best < 0:
            break
        z[best] = 1.0


@njit(cache=True)
def cb_pre(b, g, L, P, obs, body, groups, sens):
    """감각 뒤 · 시상 앞(obs는 아직 시상의 습관화를 안 거친 날값). 스위치가 꺼졌거나 몸 쪽 감각 묶음이 없으면 읽는 자리만 0으로 두고 아무것도 안 만진다."""
    ko = L[K_CB_OUT]
    S = groups[0, 1]
    if L[L_SW_CB] == 0 or L[L_SW_AMYG] == 0 or sens.shape[0] < SENS_PER * S + 4 or groups.shape[0] <= SG_PROPRIO:
        b[ko + CBO_DW] = 0.0
        b[ko + CBO_SURP] = 0.0
        b[ko + CBO_LOST] = 0.0
        b[ko + CBO_PAIN_EFF] = 0.0
        b[ko + CBO_TOUCH_SHARE] = 0.0
        return
    ny = N_CBY_FIXED + S
    kw, kz, kyh, krs, ksin, kprev = L[K_CB_W], L[K_CB_Z], L[K_CB_YH], L[K_CB_RS], L[K_CB_SIN], L[K_CB_PREV]
    use_p = min(max(g[L[G_CB_USE] + CBP_USE_PAIN], 0.0), 1.0)
    use_t = min(max(g[L[G_CB_USE] + CBP_USE_TOUCH], 0.0), 1.0)
    have_obs = b[kprev + S + 1] > 0.5
    have_pred = b[kprev + S + 2] > 0.5

    # ---- 이번 스텝의 감각 y ----
    y = np.zeros(ny)
    close = np.zeros(S)
    flow = np.zeros(S)
    for k in range(S):
        c = sens[k]
        if c != c:
            c = 0.0
        close[k] = c
        if have_obs:
            flow[k] = c - b[kprev + k]
    touch = 0.0
    for k in range(S + 1):
        t = sens[13 * S + 1 + k]
        if t == t and t > 0.0:
            touch += t
    touch = min(touch, 1.0)
    pain = sens[14 * S + 2]
    if pain != pain or pain < 0.0:
        pain = 0.0
    bal = np.zeros(2)
    prop = np.zeros(CB_N_PROP)
    sb, nb_ = groups[SG_BALANCE, 0], groups[SG_BALANCE, 1]
    for i in range(min(nb_, 2)):
        v = obs[sb + i]
        bal[i] = v if v == v else 0.0
    sp, np_ = groups[SG_PROPRIO, 0], groups[SG_PROPRIO, 1]
    for i in range(min(np_, CB_N_PROP)):
        v = obs[sp + i]
        prop[i] = v if v == v else 0.0
    e_now = body[BI_ENERGY]
    d_e = 0.0
    if have_obs:
        d_e = P[BQ_CB_LOST_GAIN] * ((e_now - b[kprev + S]) - max(body[BI_ATE], 0.0))          # 먹어 얻은 몫은 뺀다(입안의 맛으로 알린 것) · "공격 한 번 = 1"의 눈금
        d_e = min(max(d_e, -CB_Y_CLIP), CB_Y_CLIP)
    y[0] = bal[0]
    y[1] = bal[1]
    y[2] = touch
    y[3] = pain
    for i in range(CB_N_PROP):
        y[4 + i] = prop[i]
    for k in range(S):
        y[4 + CB_N_PROP + k] = flow[k]
    y[ny - 1] = d_e

    # ---- 읽는 자리의 기본(예측이 없으면 있는 그대로 — 편도체가 날것을 읽는다) ----
    b[ko + CBO_Y_TOUCH] = touch
    b[ko + CBO_Y_PAIN] = pain
    b[ko + CBO_PAIN_EFF] = pain
    b[ko + CBO_TOUCH_SHARE] = 1.0
    b[ko + CBO_OTHER_TOUCH] = touch
    b[ko + CBO_OTHER_PAIN] = pain
    b[ko + CBO_LOST] = 0.0
    b[ko + CBO_SURP] = 0.0
    b[ko + CBO_SURP_MAX] = 0.0
    b[ko + CBO_ERR] = 0.0
    b[ko + CBO_E_ERR] = 0.0
    b[ko + CBO_P_TOUCH] = 0.0
    b[ko + CBO_P_PAIN] = 0.0
    b[ko + CBO_DW] = 0.0
    b[ko + CBO_NACT] = 0.0

    if have_pred:
        eps = np.empty(ny)
        for c in range(ny):
            eps[c] = min(max(y[c] - b[kyh + c], -CB_Y_CLIP), CB_Y_CLIP)
        # 남이 만든 감각: 닿음 · 아픔의 예측 못 한 몫 / 편도체가 읽는 US의 몫
        p_t = max(b[kyh + 2], 0.0)
        p_p = max(b[kyh + 3], 0.0)
        b[ko + CBO_P_TOUCH] = p_t
        b[ko + CBO_P_PAIN] = p_p
        other_t = max(touch - p_t, 0.0)
        other_p = max(pain - p_p, 0.0)
        b[ko + CBO_OTHER_TOUCH] = other_t
        b[ko + CBO_OTHER_PAIN] = other_p
        b[ko + CBO_PAIN_EFF] = pain - use_p * min(pain, p_p)                 # 유전자 몫만큼 예측된 아픔을 뺀다(0이면 날것 그대로)
        if touch > 0.0:
            b[ko + CBO_TOUCH_SHARE] = 1.0 - use_t * min(1.0, p_t / touch)
        # 뺏김: 남이 만든 닿음과 같은 스텝에 온, 예측 못 한 에너지 줄어듦
        e_err = eps[ny - 1]
        b[ko + CBO_E_ERR] = e_err
        lost = 0.0
        if other_t > P[BQ_CB_TOUCH_ON] and other_p >= P[BQ_CB_LOST_PAIN]:
            lost = max(-e_err - P[BQ_CB_LOST_MIN] - P[BQ_CB_LOST_K] * b[krs + ny - 1], 0.0)      # 잔물결 거름: 에너지 칸의 오차가 평소에 흔들리는 크기(최근 |ε|)의 몇 배는 뺏김이 아니다
            if lost > 0.0:
                b[ko + CBO_N_LOST] += 1.0
            b[ko + CBO_N_OTHER] += 1.0
        b[ko + CBO_LOST] = lost
        # 놀람: 칸마다 |ε| ÷ (제 최근 크기 + 바닥), 그 제곱평균의 제곱근 / 가장 큰 칸
        floor = max(P[BQ_CB_FLOOR], 1e-6)
        tau = max(P[BQ_CB_RS_TAU], 1.0)
        acc = 0.0
        mx = 0.0
        mean_abs = 0.0
        for c in range(ny):
            a = abs(eps[c])
            r = a / (b[krs + c] + floor)
            acc += r * r
            mx = max(mx, r)
            mean_abs += a
            b[krs + c] += (a - b[krs + c]) / tau
        b[ko + CBO_SURP] = (acc / ny) ** 0.5
        b[ko + CBO_SURP_MAX] = mx
        b[ko + CBO_ERR] = mean_abs / ny
        # 배움: W ← W · (1 − 샘) + η · ε · zᵀ / ‖z‖²  (z는 앞 스텝 끝에 만든 0/1 부호 — ‖z‖² = 켜진 칸 수)
        nact = 0.0
        for j in range(N_CBG):
            nact += b[kz + j]
        keep = 1.0 - min(max(P[BQ_CB_LEAK], 0.0), 1.0)
        eta = min(max(P[BQ_CB_ETA], 0.0), 1.0)
        dw = 0.0
        if keep != 1.0:
            for i in range(N_CBG * ny):
                b[kw + i] *= keep
        if nact > 0.0:
            step = eta / nact
            for j in range(N_CBG):
                if b[kz + j] > 0.0:
                    base = kw + j * ny
                    for c in range(ny):
                        d = step * eps[c]
                        v = min(max(b[base + c] + d, -CB_W_CLIP), CB_W_CLIP)
                        dw += abs(v - b[base + c])
                        b[base + c] = v
        b[ko + CBO_DW] = dw
        b[ko + CBO_NACT] = nact

    # ---- 다음 스텝의 예측이 읽을 입력을 적어 둔다 · 앞 값 밀기 ----
    for k in range(S):
        b[ksin + k] = close[k]
        b[ksin + S + k] = flow[k]
        b[kprev + k] = close[k]
    for i in range(CB_N_PROP):
        b[ksin + 2 * S + i] = prop[i]
    b[ksin + 2 * S + CB_N_PROP] = bal[0]
    b[ksin + 2 * S + CB_N_PROP + 1] = bal[1]
    b[kprev + S] = e_now
    b[kprev + S + 1] = 1.0
    b[ko + CBO_AGE] = min(b[ko + CBO_AGE] + 1.0, 1e7)


@njit(cache=True)
def cb_post(b, g, L, P, h, n_hidden, act, out_map):
    """운동핵 뒤: 이번 스텝의 명령 사본 · 적어 둔 감각 · 겉질 맥락으로 과립 부호 z를 만들고 다음 스텝의 감각 예측 ŷ = W · z를 낸다. 배움 값을 K_DW에 더한다."""
    if L[L_SW_CB] == 0 or L[L_SW_AMYG] == 0:
        return
    ko = L[K_CB_OUT]
    kprev = L[K_CB_PREV]
    ksin = L[K_CB_SIN]
    ny = L[K_CB_RS] - L[K_CB_YH]                  # 예측 칸 수 = N_CBY_FIXED + 시야 칸 수(블록은 이웃이다 — 길이를 따로 안 싣는다)
    S = ny - N_CBY_FIXED
    if b[kprev + S + 1] < 0.5:
        return                                    # 아직 감각을 한 번도 못 봤다(cb_pre가 안 돌았다 — 몸 쪽 감각 묶음이 없는 호출)
    b[L[K_DW]] += b[ko + CBO_DW]
    nc = L[L_NC]
    ncol = act.shape[0]
    n_in = nc + 2 * S + CB_N_PROP + 2 + CB_N_CTX + 1
    u = np.zeros(n_in)
    q = 0
    for c in range(nc):                           # 명령 사본: 문을 지난 근육 명령(통로마다 제 부호 쪽 크기 — 소리는 |u|). 출력이 없는 통로(앞이마)는 0
        sign = out_map[c, 1]
        if sign != 0:
            col = out_map[c, 0]
            if col < ncol:
                v = act[col]
                if v != v:
                    v = 0.0
                if c == CH_VOICE0 or c == CH_VOICE1:
                    m = abs(v)
                else:
                    m = max(sign * v, 0.0)
                u[q] = CB_IN_SCALE_CMD * min(m, 1.0)
        q += 1
    for k in range(S):
        u[q] = CB_IN_SCALE_CLOSE * b[ksin + k]
        q += 1
    for k in range(S):
        u[q] = CB_IN_SCALE_FLOW * b[ksin + S + k]
        q += 1
    for i in range(CB_N_PROP):
        u[q] = CB_IN_SCALE_PROP * b[ksin + 2 * S + i]
        q += 1
    u[q] = CB_IN_SCALE_BAL * b[ksin + 2 * S + CB_N_PROP]
    u[q + 1] = CB_IN_SCALE_BAL * b[ksin + 2 * S + CB_N_PROP + 1]
    q += 2
    nh = min(n_hidden, h.shape[0])
    for k in range(CB_N_CTX):                     # 겉질 맥락: 은닉 활동을 넷으로 묶은 평균
        lo = (nh * k) // CB_N_CTX
        hi = (nh * (k + 1)) // CB_N_CTX
        a = 0.0
        for i in range(lo, hi):
            v = h[i]
            if v == v:
                a += v
        if hi > lo:
            a /= (hi - lo)
        u[q] = CB_IN_SCALE_CTX * a
        q += 1
    u[q] = CB_IN_BIAS
    fan = min(max(int(P[BQ_CB_FAN]), 1), CB_MAXFAN)
    nact = max(1, int(round(P[BQ_CB_FRAC] * N_CBG)))
    z = np.zeros(N_CBG)
    _code(u, n_in, fan, nact, z)
    kw, kz, kyh = L[K_CB_W], L[K_CB_Z], L[K_CB_YH]
    for c in range(ny):
        b[kyh + c] = 0.0
    for j in range(N_CBG):
        b[kz + j] = z[j]
        if z[j] > 0.0:
            base = kw + j * ny
            for c in range(ny):
                b[kyh + c] += b[base + c]
    b[kprev + S + 2] = 1.0
