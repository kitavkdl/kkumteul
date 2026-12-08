"""뇌 2.0 "나" 단계 조각 11: 되돌려 틀기(잠 — 설계 9).

한 개체의 줄(b · g)만 만지는 numba 함수다(brain2_amyg와 같은 약속). 난수는 쓰지 않는다 — 칸 고르기는 개체 상태에서 나오는 결정적 순번이다.

  replay_step  agent_post 안 bg_step 뒤에 부른다. 느린파 잠(SL_STAGE == 1)인 스텝마다 해마 사건 칸 하나를 골라
               ① 칸에 담아 둔 x̂의 조각(두드러진 12칸의 번호 · 값)으로 비평가를 한 번 더 배운다: δ = 칸의 값 − V(조각) · 빠르기 = 유전(깬 때보다 작다)
               ② 칸에 담아 둔 열린 통로(최대 4)의 Go/NoGo 문을 같은 조각 위에서 한 번 더 배운다(깬 때의 식 그대로 · 도파민 신호 = δ ÷ 눈금)
               ③ 튼 칸은 세기가 준다(해마 → 겉질로 옮겨 감).
  칸 고르기: 매끄러운 가중 순번(스텝마다 외상 += 가중 ÷ 가중 합 · 외상이 가장 큰 칸을 고르고 1을 뺀다). 가중 = 세기 × |값|, 값 = min(보상, −아픔).
             난수 없이 세기 × |값|에 비례해 돌고, 고르는 대상은 어제의 칸만이 아니라 모든 칸이다(새것만 틀면 옛것이 덮여 지워진다).
  REM(SL_STAGE == 2 · 스위치 brain2_replay_rem): 아팠던 사건의 맥락에서 편도체의 아픔 억제(소거)만 키운다(_rem_extinct). RPO_REM은 그런 REM 스텝 수.
  겉질 패턴의 복기(brain2_replay_ctx)는 겉질 커널(brain2_ctx)이 앞 스텝에 튼 칸(RPO_SLOT)을 읽어 한다.
  자는 동안 운동 통로의 문은 닫힌다: 되돌려 틀기가 켜져 있으면 motor_step이 자는 동안 운동 통로의 명령을 0으로 둔다(brain2_core).

생물학에 없는 지름길은 없다: 읽는 것은 해마 사건 칸에 담긴 것(앞 스텝 x̂의 조각 · 열린 통로 · 보상 · 아픔)뿐이다. 에너지는 만들지 않는다 —
배움 크기(Σ|Δv| + Σ|ΔG| + |ΔN| + 옮겨 간 세기)를 K_DW에 더한다(brain_cost가 c_plast를 곱해 장부의 뇌 칸에 올린다).
"""
import numpy as np
from numba import njit

from .brain2 import (BQ_GATE_DA_CLIP, BQ_PFC_LEARN, BQ_RP_DRAIN, BQ_RP_MIN, BQ_RP_N, BQ_RP_PAIN, BQ_RP_PE, BQ_SCALE_FLOOR, CH_WM0, G_GATE,
                     G_NM_GAIN, G_RP_PAR, GATE_MAX, GATE_MIN, GT_ALPHA_G, GT_ALPHA_N, HEV_CH, HEV_PAIN, HEV_R, HEV_STR, HEV_W, HEV_X,
                     HEV_XV, HP_STR_MIN, K_DW, K_GO, K_HP_EV, K_NOGO, K_REW_SCALE, K_RP_CREDIT, K_RP_OUT, K_SLEEP, K_V_W,
                     L_NC, L_NX, L_SW_CRITIC, L_SW_GATE, L_SW_HIPP, L_SW_NM, L_SW_REPLAY, L_SW_REPLAY_REM, L_SW_SLEEP, N_HEV,
                     N_HEV_CH, N_HEV_X, N_RPO, NM_DA, RPO_DELTA, RPO_DRAIN, RPO_DW, RPO_IDLE, RPO_N, RPO_NELIG, RPO_REM,
                     RPO_SLOT, RPO_STEPS, RPO_STR, RPO_V, RPO_VAL, RPP_ALPHA_C, RPP_ALPHA_G, SL_STAGE)
from .brain2 import BQ_RP_REM_A, HEV_CTX_N, HEV_ZS_N, HP_ID_CTX, K_AM_E, L_SW_AMYG, N_CTX, US_PAIN      # REM의 아픔 소거
from .brain2_hipp import _clear_slot

_DT_MAX = 20.0          # brain2_core와 같은 안전 끈들(δ̃ · 보상 · 비평가 가중치)
_R_MAX = 10.0
_V_MAX = 50.0


@njit(cache=True)
def _rem_extinct(b, L, P):
    """REM 한 스텝(설계 9): 아팠던 사건 칸 하나를 노르아드레날린 없이 되돌려 튼다 — 편도체의 두려움 가중치는 그대로 두고, 그 사건의 맥락 칸에서
    아픔 통로의 억제(소거)만 키운다(합이 1을 넘지 않게 · 감정의 날을 무디게). 칸은 REM 스텝 수로 돌려 고른다(난수 없음). 억제는 원래대로 새고, 다시 아프면 풀린다."""
    kev = L[K_HP_EV]
    n_el = 0
    for e in range(N_HEV):
        if b[kev + e * HEV_W + HEV_STR] > HP_STR_MIN and b[kev + e * HEV_W + HEV_PAIN] > 0.0:
            n_el += 1
    if n_el == 0:
        return
    pick = int(b[L[K_RP_OUT] + RPO_REM]) % n_el
    ke = L[K_AM_E] + US_PAIN * N_CTX
    for e in range(N_HEV):
        base = kev + e * HEV_W
        if not (b[base + HEV_STR] > HP_STR_MIN and b[base + HEV_PAIN] > 0.0):
            continue
        if pick > 0:
            pick -= 1
            continue
        edot = 0.0
        n = 0
        for q in range(HEV_CTX_N):
            i = int(b[base + HEV_ZS_N + q]) - HP_ID_CTX - 1
            if 0 <= i < N_CTX:
                edot += b[ke + i]
                n += 1
        if n == 0:
            return
        add = min(max(P[BQ_RP_REM_A], 0.0), 1.0) * max(1.0 - edot, 0.0) / n
        for q in range(HEV_CTX_N):
            i = int(b[base + HEV_ZS_N + q]) - HP_ID_CTX - 1
            if 0 <= i < N_CTX:
                b[ke + i] += add
        b[L[K_DW]] += add * n
        return


@njit(cache=True)
def replay_step(b, g, L, P):
    """느린파 잠이면 사건 칸 하나를 되돌려 튼다. 꺼져 있으면 읽는 자리(K_RP_OUT)와 외상(K_RP_CREDIT)을 0으로 두고 아무것도 안 만진다.
    깨어 있을 때와 REM에는 이번 스텝의 칸(RPO_SLOT · DELTA · V · DW · VAL · STR · NELIG)만 0으로 비운다(누적 셋은 그대로)."""
    ko = L[K_RP_OUT]
    kc = L[K_RP_CREDIT]
    if L[L_SW_REPLAY] == 0 or L[L_SW_HIPP] == 0:
        for i in range(N_RPO):
            b[ko + i] = 0.0
        for e in range(N_HEV):
            b[kc + e] = 0.0
        return
    b[ko + RPO_SLOT] = 0.0
    b[ko + RPO_DELTA] = 0.0
    b[ko + RPO_V] = 0.0
    b[ko + RPO_DW] = 0.0
    b[ko + RPO_VAL] = 0.0
    b[ko + RPO_STR] = 0.0
    b[ko + RPO_NELIG] = 0.0
    stage = 0.0
    if L[L_SW_SLEEP] != 0:
        stage = b[L[K_SLEEP] + SL_STAGE]
    if stage > 1.5:
        if L[L_SW_REPLAY_REM] != 0:
            b[ko + RPO_REM] += 1.0
            if L[L_SW_AMYG] != 0:
                _rem_extinct(b, L, P)
        return
    if stage < 0.5:
        return
    b[ko + RPO_STEPS] += 1.0

    # 한 스텝에 튼 칸 수(brain2_replay_n · 1 = 옛 꼴): 느린파 잠의 잔물결(sharp-wave ripple)이 깬 때보다 압축돼 여러 번 도는 것을 흉내 낸다. 틀 칸이 없으면 거기서 멈춘다
    for _rep in range(max(int(P[BQ_RP_N]), 1)):
        # ---- 칸 고르기: 가중 = 세기 × |값|(값 = min(보상, −아픔)) ----
        kev = L[K_HP_EV]
        wmin = max(P[BQ_RP_MIN], 0.0)
        cpain = max(P[BQ_RP_PAIN], 0.0)
        pe = max(P[BQ_RP_PE], 0.0)
        wt = np.zeros(N_HEV)
        val = np.zeros(N_HEV)
        tot = 0.0
        nel = 0
        for e in range(N_HEV):
            base = kev + e * HEV_W
            st = b[base + HEV_STR]
            if st <= HP_STR_MIN:
                b[kc + e] = 0.0                                         # 빈 칸의 외상은 없다
                continue
            v = b[base + HEV_R]
            if b[base + HEV_PAIN] > 0.0:
                v = min(v, -cpain * b[base + HEV_PAIN])                 # 아픔이 있으면 보상과 −아픔 가운데 더 나쁜 쪽(보상 r_p가 이미 아픔을 품었어도 두 번 세지 않는다)
            val[e] = v
            w = st * abs(v)
            if pe > 0.0:                                                # 놀람 몫: 그 사건의 값이 지금 비평가의 예측과 어긋난 만큼 더 자주 튼다(배워서 맞게 되면 준다)
                vh = 0.0
                for q in range(N_HEV_X):
                    code = int(b[base + HEV_X + q])
                    if 0 < code <= L[L_NX] and b[base + HEV_XV + q] > 0.0:
                        vh += b[L[K_V_W] + code - 1] * b[base + HEV_XV + q]
                w += st * pe * abs(v - vh)
            if w >= wmin and w > 0.0:
                wt[e] = w
                tot += w
                nel += 1
        b[ko + RPO_NELIG] = nel
        if tot <= 0.0 or L[L_SW_CRITIC] == 0:
            b[ko + RPO_IDLE] += 1.0
            return
        best = -1
        bc = -1e30
        for e in range(N_HEV):
            if wt[e] > 0.0:
                b[kc + e] += wt[e] / tot
                if b[kc + e] > bc:
                    bc = b[kc + e]
                    best = e
        b[kc + best] -= 1.0

        # ---- 되돌려 틀기: 칸의 x̂ 조각 · 열린 통로 ----
        base = kev + best * HEV_W
        nx = L[L_NX]
        kv = L[K_V_W]
        idx = np.zeros(N_HEV_X, dtype=np.int64)
        xv = np.zeros(N_HEV_X)
        ns = 0
        n2 = 0.0
        v_now = 0.0
        for q in range(N_HEV_X):
            code = int(b[base + HEV_X + q])
            if code <= 0 or code > nx:
                continue
            x = b[base + HEV_XV + q]
            if x <= 0.0:
                continue
            idx[ns] = code - 1
            xv[ns] = x
            n2 += x * x
            v_now += b[kv + code - 1] * x
            ns += 1
        if ns == 0:
            b[ko + RPO_IDLE] += 1.0
            return
        gp = L[G_RP_PAR]
        r = min(max(val[best], -_R_MAX), _R_MAX)
        delta = min(max(r - v_now, -_R_MAX), _R_MAX)
        dw = 0.0
        inv = 1.0 / (1e-3 + n2)
        step_c = min(max(g[gp + RPP_ALPHA_C], 0.0), 1.0) * inv
        for k in range(ns):
            i = kv + idx[k]
            w = min(max(b[i] + step_c * delta * xv[k], -_V_MAX), _V_MAX)
            dw += abs(w - b[i])
            b[i] = w
        # 문: 깬 때의 3인자 식(gate_learn) 그대로 — 도파민 신호 = clip(δ ÷ 눈금) × 유전 이득, 적격 = 문 1(칸이 담은 열린 통로) × x̂ 조각 ÷ (1e-3 + ‖조각‖²)
        if L[L_SW_GATE] != 0 and L[L_SW_NM] != 0:
            scale = max(b[L[K_REW_SCALE]], P[BQ_SCALE_FLOOR])
            dt = min(max(delta / scale, -_DT_MAX), _DT_MAX)
            cl = max(P[BQ_GATE_DA_CLIP], 1e-3)
            da = min(max(dt, -cl), cl) * g[L[G_NM_GAIN] + NM_DA]
            gg = L[G_GATE]
            fac = min(max(g[gp + RPP_ALPHA_G], 0.0), 5.0)
            ag = min(max(g[gg + GT_ALPHA_G], 0.0), 1.0) * da * fac
            an = min(max(g[gg + GT_ALPHA_N], 0.0), 1.0) * da * fac
            kg, kn = L[K_GO], L[K_NOGO]
            pfc_learn = P[BQ_PFC_LEARN] > 0.5
            for q in range(N_HEV_CH):
                ch = int(b[base + HEV_CH + q])
                if ch <= 0 or ch > L[L_NC]:
                    continue
                c = ch - 1
                if c >= CH_WM0 and not pfc_learn:
                    continue
                for k in range(ns):
                    e = inv * xv[k]                                    # 문 값 1 × 조각 ÷ 크기
                    j = c * nx + idx[k]
                    gv = b[kg + j]
                    nv = b[kn + j]
                    g2 = min(max(gv + ag * e * gv, GATE_MIN), GATE_MAX)
                    n2v = min(max(nv - an * e * nv, GATE_MIN), GATE_MAX)
                    dw += abs(g2 - gv) + abs(n2v - nv)
                    b[kg + j] = g2
                    b[kn + j] = n2v
        # 튼 칸은 세기가 준다(해마 → 겉질로 옮겨 감)
        st = b[base + HEV_STR]
        drained = st * min(max(P[BQ_RP_DRAIN], 0.0), 1.0)
        st2 = st - drained
        if st2 <= HP_STR_MIN:
            _clear_slot(b, base, HEV_W)
            b[kc + best] = 0.0
        else:
            b[base + HEV_STR] = st2
        dw += drained
        b[L[K_DW]] += dw
        b[ko + RPO_SLOT] = best + 1
        b[ko + RPO_DELTA] = delta
        b[ko + RPO_V] = v_now
        b[ko + RPO_DW] = dw
        b[ko + RPO_VAL] = val[best]
        b[ko + RPO_STR] = st
        b[ko + RPO_N] += 1.0
        b[ko + RPO_DRAIN] += drained
