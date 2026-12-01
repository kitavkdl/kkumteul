"""뇌 2.0 "나" 단계 조각 13: 사회 예측(설계 8.4) — 주목 대상의 다음 움직임 · 표정을 예측하고, 빗나간 크기를 "기대 위반"으로 낸다.

한 개체의 줄(b · g)만 만지는 numba 함수 하나다(brain2_amyg와 같은 약속). 난수를 쓰지 않는다 — 과립층의 성긴 투사는 고정된 정수 해시(아래 `_build_tables`)로 모듈을 불러올 때 한 번 만든다(소뇌와 같다).

  soc_step  상구 뒤 · 편도체 앞에 부른다(주목 칸은 상구가 고른 칸 — 상구가 꺼져 있으면 편도체의 임시 대역과 같은 식으로 고른 칸).
            ① 주목 대상의 지금 모습 = 제 몸 기준 방위 · 가까움 · 표정 · 서명의 성긴 부호(160칸 가운데 켜진 8칸). 앞 스텝의 주목 대상과 **같은 개체인지는 서명 부호가 이번에도
               켜져 있는 몫으로 가린다**(멀리 보이면 서명에 잡음이 끼어 몇 칸은 바뀐다 — 편도체의 "단서가 이어지는가"와 같은 눈금).
            ② 같은 개체가 이어졌으면 그 개체의 움직임(제 몸 기준 위치가 앞 스텝에서 바뀐 만큼 — 세계의 속도 값을 읽지 않는다. 위치는 `brain2_soc_track`이 켜져 있으면 서명 부호가 같이 켜진 방위 칸 모두의
               평균이다 — 몸이 칸 몇 개에 걸쳐 보이고 시선이 그 사이를 오가면 주목 칸의 방위만 읽을 때 개체가 안 움직였는데도 "가짜 움직임"이 선다) · 표정을 앞 스텝 끝에 낸 예측 ŷ와 견줘
               ε = y − ŷ(등반섬유)를 내고 W ← W · (1 − 샘) + η · ε · zᵀ / ‖z‖²로 배운다(샘은 대상이 있든 없든 스텝마다). 보상은 없다. 주목 대상이 바뀐 스텝(다른 개체가 됨 · 대상 없음)은 오차를 세지 않는다.
            ③ 기대 위반 = |ε|를 칸마다 제 최근 크기로 나눈 값의 제곱평균 제곱근(소뇌의 놀람과 같은 꼴). 나가는 것: 노르아드레날린 터짐(nm_step) · 읽는 자리 · 문턱(유전자 무게 — 0이면 무심) ·
               편도체의 연합 가능성(유전자 무게 — 0이면 안 이음).
            ④ 이번 스텝의 모습으로 과립 부호 z(성긴 펼침 → 가장 센 약 10%)를 만들고 다음 스텝의 움직임 · 표정 예측 ŷ = W · z를 낸다.

생물학에 없는 지름길은 없다: 세계 좌표 · 개체 번호 · 속도 값 · "누가 평소와 다르다"는 꼬리표를 받지 않는다 — 받는 것은 방위 칸에 맺힌 가까움 · 서명 · 표정 색뿐이고, 움직임은 그 값의 앞 스텝과의 차다.
에너지는 만들지 않는다 — 배움 값 Σ|ΔW|만 SOO_DW에 적고 bg_step이 K_DW에 더한다(뇌 칸 비용으로 나간다).
"""
import numpy as np
from numba import njit

from .brain2 import (BQ_AM_FRAC, BQ_AM_NEAR, BQ_SOC_ETA, BQ_SOC_FAN, BQ_SOC_FAN_SIG, BQ_SOC_FLOOR, BQ_SOC_FRAC, BQ_SOC_LEAK, BQ_SOC_ON,
                     BQ_SOC_RS_TAU, BQ_SOC_SAME, BQ_SOC_SIG_GAIN, BQ_SOC_TRACE, BQ_SOC_TRACK, K_SC_OUT, K_SOC_OUT, K_SOC_PREV, K_SOC_RS, K_SOC_W,
                     K_SOC_YH, K_SOC_Z, K_SOC_ZS, L_SW_AMYG, L_SW_SC, L_SW_SOC, N_CTX, N_SIG, N_SOCG, N_SOCY, N_ZS, SCO_WIN, SENS_PER, SOO_AGE,
                     SOO_DW, SOO_ERR, SOO_EXCESS, SOO_GATE, SOO_HAS, SOO_N_GONE, SOO_N_HAS, SOO_N_NEW, SOO_N_SAME, SOO_NACT, SOO_OVERLAP,
                     SOO_PRED0, SOO_RUN, SOO_SAME, SOO_VIOL, SOO_VIOL_MAX, SP_HAVE_PRED, SP_HAVE_PREV, SP_C, SP_PX, SP_PY)
from .brain2_amyg import _CTX_BIAS, _sig_code

SOC_N_DYN = 13               # 움직임 · 표정 · 거리 쪽 입력 수(아래 차례)
SOC_MAXFAN = 13              # 과립 칸 하나가 받는 움직임 쪽 입력 수의 위 끝(brain2_soc_fan이 이 아래여야 한다 — 설정 검사)
SOC_MAXFAN_SIG = 24          # 서명 쪽 입력 수의 위 끝(brain2_soc_fan_sig)
# 입력 줄의 눈금(임시 — 소뇌와 같은 생각: 뚜렷한 입력이 과립 칸을 이끌고 잔물결은 덜 흔들게)
SOC_S_POS = 1.0              # 제 몸 기준 위치(방위 × 거리)
SOC_S_CLOSE = 1.0            # 가까움
SOC_S_BEAR = 0.5             # 방위의 cos · sin
SOC_S_MOVE = 4.0             # 위치 · 가까움이 앞 스텝에서 바뀐 만큼(작아서 키운다)
SOC_S_KNOWN = 0.5            # "움직임을 안다(같은 개체가 이어졌다)" 표시
SOC_S_FACE = 2.0             # 표정 색 셋
SOC_BIAS = 1.0
SOC_Y_CLIP = 3.0             # 예측 오차 ε의 안전 끈
SOC_W_CLIP = 10.0
SOC_GATE_CAP = 3.0           # 행동에 잇는 신호 = min(문턱 위 몫, 이 값) ÷ 이 값 ∈ [0, 1]


def _build_tables():
    """과립 칸마다 입력의 (해시 번호 · 가중치) 표 둘: 움직임 쪽(SOC_MAXFAN개 · 번호 = 해시 % SOC_N_DYN)과 서명 쪽(SOC_MAXFAN_SIG개 · 번호 = 해시 % 160).
    가중치는 균등 넷의 합 → 표준 정규 꼴. 난수 호출이 아니라 고정된 splitmix64 섞기다(같은 입력 → 늘 같은 표)."""
    u = np.uint64
    with np.errstate(over="ignore"):
        def mix(z):
            z = (z ^ (z >> u(30))) * u(0xBF58476D1CE4E5B9)
            z = (z ^ (z >> u(27))) * u(0x94D049BB133111EB)
            return z ^ (z >> u(31))

        def table(salt, nfan, nin):
            j = np.arange(N_SOCG, dtype=np.uint64)[:, None]
            f = np.arange(nfan, dtype=np.uint64)[None, :]
            base = mix(u(salt) + j * u(0x9E3779B97F4A7C15) + f * u(0xC2B2AE3D27D4EB4F))
            idx = ((mix(base + u(1)) >> u(2)) % u(nin)).astype(np.int64)
            w = np.zeros((N_SOCG, nfan))
            for k in range(4):
                w += (mix(base + u(10 + k)) >> u(11)).astype(np.float64) / 9007199254740992.0
            return idx, (w - 2.0) * np.sqrt(3.0)

        i_d, w_d = table(0x50C1, SOC_MAXFAN, SOC_N_DYN)
        i_s, w_s = table(0x50C2, SOC_MAXFAN_SIG, N_ZS)
    return i_d, w_d, i_s, w_s


_SOC_I, _SOC_W, _SOC_IS, _SOC_WS = _build_tables()


@njit(cache=True)
def _code(ud, zsig, fan, fan_sig, sig_gain, nact, z):
    """움직임 · 표정 · 거리 입력 ud(SOC_N_DYN)와 서명 부호 zsig(160칸 0/1)를 과립 칸 N_SOCG로 펼쳐 가장 센 nact칸을 1로 z에 쓴다(z는 0으로 시작 — 같으면 앞 칸)."""
    score = np.empty(N_SOCG)
    for j in range(N_SOCG):
        a = 0.0
        for f in range(fan):
            a += _SOC_W[j, f] * ud[_SOC_I[j, f]]
        for f in range(fan_sig):
            a += sig_gain * _SOC_WS[j, f] * zsig[_SOC_IS[j, f]]
        score[j] = a
    for _ in range(nact):
        best = -1
        bv = -1e300
        for j in range(N_SOCG):
            if z[j] == 0.0 and score[j] > bv:
                bv = score[j]
                best = j
        if best < 0:
            break
        z[best] = 1.0


@njit(cache=True)
def _focus_band(sens, S, near):
    """상구가 꺼져 있을 때의 주목 칸: 편도체의 임시 대역과 같은 식(두드러짐 = 가까움 + 맞음 · 닿음 +1, 가장 센 칸 하나 · 같으면 앞 칸). 없으면 −1."""
    oc, oht, otc = 0, 12 * S, 13 * S + 1
    focus = -1
    best = 0.0
    for k in range(S):
        c = sens[oc + k]
        sal = c if (c == c and c > near) else 0.0
        if (sens[oht + k] > 0.0) or (sens[otc + k] > 0.0):
            sal += 1.0
        if sal > best:
            best = sal
            focus = k
    return focus


@njit(cache=True)
def soc_step(b, g, L, P, groups, sens, ex):
    """사회 예측(설계 8.4). 상구 뒤 · 편도체 앞에서 부른다. 스위치가 꺼졌거나 몸 쪽 감각 묶음이 없으면 읽는 자리의 몇 칸만 0으로 두고 아무것도 안 만진다."""
    ko = L[K_SOC_OUT]
    S = groups[0, 1]
    nci = 0
    for m in range(2, groups.shape[0]):
        nci += groups[m, 1]
    o_cs = N_ZS * N_SIG + N_CTX * (nci + _CTX_BIAS)
    if L[L_SW_SOC] == 0 or L[L_SW_AMYG] == 0 or sens.shape[0] < SENS_PER * S + 4 or ex.shape[0] < o_cs + 2 * S:
        b[ko + SOO_VIOL] = 0.0
        b[ko + SOO_EXCESS] = 0.0
        b[ko + SOO_GATE] = 0.0
        b[ko + SOO_DW] = 0.0
        return
    kp, kzs, kw, kz, kyh, krs = L[K_SOC_PREV], L[K_SOC_ZS], L[K_SOC_W], L[K_SOC_Z], L[K_SOC_YH], L[K_SOC_RS]
    oc, osg, ofc = 0, S, 9 * S
    near = P[BQ_AM_NEAR]
    nact_sig = max(1, int(round(P[BQ_AM_FRAC] * N_ZS)))
    have_prev = b[kp + SP_HAVE_PREV] > 0.5
    have_pred = b[kp + SP_HAVE_PRED] > 0.5

    # ---- ① 주목 대상: 상구가 고른 칸(꺼져 있으면 임시 대역) · 그 개체의 서명 부호 ----
    if L[L_SW_SC] != 0:
        focus = int(b[L[K_SC_OUT] + SCO_WIN]) - 1
    else:
        focus = _focus_band(sens, S, near)
    present = False
    c = 0.0
    code = np.zeros(N_ZS)
    if focus >= 0 and focus < S:
        c = sens[oc + focus]
        if c == c and c > near:
            present = _sig_code(ex, sens, osg, focus, nact_sig, code)
    overlap = 0.0
    same = False
    if present and have_prev:
        tot_prev = 0.0
        keep = 0.0
        for i in range(N_ZS):
            tot_prev += b[kzs + i]
            keep += min(code[i], b[kzs + i])
        if tot_prev > 0.0:
            overlap = keep / tot_prev
            same = overlap >= P[BQ_SOC_SAME]
    px = 0.0
    py = 0.0
    cth = 0.0
    sth = 0.0
    face = np.zeros(3)
    if present:
        cth = ex[o_cs + focus]
        sth = ex[o_cs + S + focus]
        if P[BQ_SOC_TRACK] > 0.5:
            # 같은 개체가 걸친 방위 칸 모두의 평균: 개체의 몸은 칸 몇 개에 걸쳐 보이고(같은 가까움 · 칸마다 다른 방위) 시선이 그 칸들 사이를 오가면
            # 개체가 안 움직였는데도 방위가 바뀐 "가짜 움직임"이 선다. 서명 부호가 주목 대상과 같이 켜진 칸의 방위 · 가까움을 가까움으로 가중해 평균한다.
            sw = c
            scc = c * c
            scs = c * cth
            sss = c * sth
            tot_code = 0.0
            for i in range(N_ZS):
                tot_code += code[i]
            code_k = np.zeros(N_ZS)
            for k in range(S):
                if k == focus:
                    continue
                ck = sens[oc + k]
                if not (ck == ck and ck > near):
                    continue
                for i in range(N_ZS):
                    code_k[i] = 0.0
                if not _sig_code(ex, sens, osg, k, nact_sig, code_k):
                    continue
                kk = 0.0
                for i in range(N_ZS):
                    kk += min(code_k[i], code[i])
                if kk >= P[BQ_SOC_SAME] * tot_code:
                    sw += ck
                    scc += ck * ck
                    scs += ck * ex[o_cs + k]
                    sss += ck * ex[o_cs + S + k]
            c = scc / sw
            cth = scs / sw
            sth = sss / sw
        r = 1.0 - c
        px = r * cth
        py = r * sth
        for d in range(3):
            v = sens[ofc + focus * 3 + d]
            face[d] = v if (v == v and v > 0.0) else 0.0

    # ---- ② 같은 개체가 이어졌으면 앞 스텝의 예측과 견주고 배운다(배운 것은 대상이 있든 없든 스텝마다 조금씩 샌다 — 소뇌의 수동 감쇠와 같다) ----
    ny = N_SOCY
    keep_w = 1.0 - min(max(P[BQ_SOC_LEAK], 0.0), 1.0)
    if keep_w != 1.0:
        for i in range(N_SOCG * ny):
            b[kw + i] *= keep_w
    viol = 0.0
    vmax = 0.0
    mean_abs = 0.0
    dw = 0.0
    counted = False
    nact = 0.0
    if present and same and have_pred:
        counted = True
        y = np.empty(ny)
        y[0] = px - b[kp + SP_PX]
        y[1] = py - b[kp + SP_PY]
        y[2] = c - b[kp + SP_C]
        for d in range(3):
            y[3 + d] = face[d]
        eps = np.empty(ny)
        for q in range(ny):
            eps[q] = min(max(y[q] - b[kyh + q], -SOC_Y_CLIP), SOC_Y_CLIP)
        floor = max(P[BQ_SOC_FLOOR], 1e-6)
        tau = max(P[BQ_SOC_RS_TAU], 1.0)
        acc = 0.0
        for q in range(ny):
            a = abs(eps[q])
            rr = a / (b[krs + q] + floor)
            acc += rr * rr
            vmax = max(vmax, rr)
            mean_abs += a
            b[krs + q] += (a - b[krs + q]) / tau
        viol = (acc / ny) ** 0.5
        mean_abs /= ny
        for j in range(N_SOCG):
            nact += b[kz + j]
        eta = min(max(P[BQ_SOC_ETA], 0.0), 1.0)
        if nact > 0.0:
            step = eta / nact
            for j in range(N_SOCG):
                if b[kz + j] > 0.0:
                    base = kw + j * ny
                    for q in range(ny):
                        v = min(max(b[base + q] + step * eps[q], -SOC_W_CLIP), SOC_W_CLIP)
                        dw += abs(v - b[base + q])
                        b[base + q] = v

    # ---- ③ 나가는 것: 읽는 자리 · 행동에 잇는 신호(짧게 이어 준다) ----
    excess = max(viol - P[BQ_SOC_ON], 0.0)
    gate_now = min(excess, SOC_GATE_CAP) / SOC_GATE_CAP
    b[ko + SOO_GATE] = max(gate_now, min(max(P[BQ_SOC_TRACE], 0.0), 1.0) * b[ko + SOO_GATE])
    b[ko + SOO_VIOL] = viol
    b[ko + SOO_VIOL_MAX] = vmax
    b[ko + SOO_EXCESS] = excess
    b[ko + SOO_ERR] = mean_abs
    b[ko + SOO_DW] = dw
    b[ko + SOO_SAME] = 1.0 if counted else 0.0
    b[ko + SOO_HAS] = 1.0 if present else 0.0
    b[ko + SOO_OVERLAP] = overlap
    b[ko + SOO_NACT] = nact
    if present:
        b[ko + SOO_N_HAS] += 1.0
        if counted:
            b[ko + SOO_N_SAME] += 1.0
        if not same:
            b[ko + SOO_N_NEW] += 1.0
        b[ko + SOO_RUN] = (b[ko + SOO_RUN] + 1.0) if same else 1.0
    else:
        if have_prev:
            b[ko + SOO_N_GONE] += 1.0
        b[ko + SOO_RUN] = 0.0
    b[ko + SOO_AGE] = min(b[ko + SOO_AGE] + 1.0, 1e7)

    # ---- ④ 이번 스텝의 모습으로 다음 스텝의 예측을 낸다 ----
    z = np.zeros(N_SOCG)
    for q in range(ny):
        b[kyh + q] = 0.0
    if present:
        ud = np.zeros(SOC_N_DYN)
        ud[0] = SOC_S_POS * px
        ud[1] = SOC_S_POS * py
        ud[2] = SOC_S_CLOSE * c
        ud[3] = SOC_S_BEAR * cth
        ud[4] = SOC_S_BEAR * sth
        if same:                                          # 움직임을 안다: 앞 스텝의 같은 개체에서 바뀐 만큼
            ud[5] = SOC_S_MOVE * (px - b[kp + SP_PX])
            ud[6] = SOC_S_MOVE * (py - b[kp + SP_PY])
            ud[7] = SOC_S_MOVE * (c - b[kp + SP_C])
            ud[8] = SOC_S_KNOWN
        for d in range(3):
            ud[9 + d] = SOC_S_FACE * face[d]
        ud[12] = SOC_BIAS
        fan = min(max(int(P[BQ_SOC_FAN]), 1), SOC_MAXFAN)
        fan_sig = min(max(int(P[BQ_SOC_FAN_SIG]), 0), SOC_MAXFAN_SIG)
        nz = max(1, int(round(P[BQ_SOC_FRAC] * N_SOCG)))
        _code(ud, code, fan, fan_sig, P[BQ_SOC_SIG_GAIN], nz, z)
        for j in range(N_SOCG):
            if z[j] > 0.0:
                base = kw + j * ny
                for q in range(ny):
                    b[kyh + q] += b[base + q]
        for q in range(ny):
            b[ko + SOO_PRED0 + q] = b[kyh + q]
        for i in range(N_ZS):
            b[kzs + i] = code[i]
        b[kp + SP_PX] = px
        b[kp + SP_PY] = py
        b[kp + SP_C] = c
        b[kp + SP_HAVE_PREV] = 1.0
        b[kp + SP_HAVE_PRED] = 1.0
    else:
        for i in range(N_ZS):
            b[kzs + i] = 0.0
        for q in range(ny):
            b[ko + SOO_PRED0 + q] = 0.0
        b[kp + SP_HAVE_PREV] = 0.0
        b[kp + SP_HAVE_PRED] = 0.0
    for j in range(N_SOCG):
        b[kz + j] = z[j]
