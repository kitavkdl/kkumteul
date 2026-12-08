"""뇌 2.0 "나" 단계 조각 10: 해마(설계 8.2) — 개체 칸(CA2) · 사건 칸 · 낯섦 → 아세틸콜린.

한 개체의 줄(b · g)만 만지는 numba 함수들이다(brain2_amyg와 같은 약속). 난수는 쓰지 않는다 — 모두 결정적이다.

  hipp_step   펼침 층 · 편도체 뒤에 부른다. ① 보이는 개체(주목 + 양옆 + 맞은 · 닿은 방위)를 서명 부호로 알아본다(개체 칸 — 열쇠 = 서명 부호의 켜진 칸)
              ② 옥시토신 × 낯익음이 편도체의 두려움 F를 누른다 ③ 사건 칸 떠올리기(열쇠 닮음으로 겨뤄 가중 평균 · 닮음 최댓값이 낮으면 낯섦)
              ④ 쓰기 문(노르아드레날린 터짐 + 낯섦 + 편도체 놀람 > 문턱) → 사건 칸 쓰기(가장 약한 칸 덮어쓰기) ⑤ 개체 칸 쓰기(옥시토신이 곱해진다)
  cortex_key  겉질 뒤(agent_post)에 부른다: 이번 스텝 겉질의 가장 센 8칸을 적어 둔다 — 다음 스텝의 사건 칸 열쇠다(치아이랑의 패턴 분리 · 빽빽한 투사를 새로 셈하지 않는다)

생물학에 없는 지름길은 없다: 세계 좌표 · 개체 번호 · see_slot을 받지 않는다 — 개체는 서명 부호로만 알아본다. "누가 위험하다"는 꼬리표도 안 쓴다 —
개체 칸의 값은 그 개체와 겪은 US의 부호 × 크기를 쌓은 것뿐이다(US의 원천은 편도체의 통로 그대로). 에너지는 만들지 않는다 — 쓴 크기만 HO_DW에 적고 bg_step이 K_DW에 더한다.
"""
import math

import numpy as np
from numba import njit

from .brain2 import (AO_FEAR, AO_FOCUS, AO_SURP, AO_US0, BI_NM0, BQ_AM_FACE_ON, BQ_AM_FRAC, BQ_AM_NEAR, BQ_AM_NEIGH,
                     BQ_HP_CA_NEAR, BQ_HP_CA_TAU, BQ_HP_EV_FULL, BQ_HP_EV_MERGE, BQ_HP_EV_MIN, BQ_HP_EV_SHARP, BQ_HP_EV_TAU,
                     BQ_HP_GATE_NOV, BQ_HP_MATCH, BQ_HP_NOV_TAU, BQ_HP_PRESS, BQ_HP_REFR, BQ_HP_S_NOV, BQ_HP_W_CORTEX,
                     BQ_HP_W_SIG, BQ_HP_XBAR_TAU, CA_FAM, CA_KEY, CA_STR, CA_VAL, CA_W, HEV_CH, HEV_CTX_N, HEV_CX_N, HEV_KEY_N, HEV_PAIN, HEV_R,
                     HEV_SIG, HEV_STR, HEV_W, HEV_X, HEV_XV, HEV_ZS_N, G_HP_PAR, G_HP_US, G_NM_BIAS, HO_CASIM, HO_DW, HO_FAM, HO_FOCUS,
                     HO_GATE, HO_MW, HO_NCA, HO_NEV, HO_NOV, HO_NOV_SLOW, HO_OXT, HO_PRESS, HO_REC_P, HO_REC_R, HO_SIMMAX,
                     HO_SINCE, HO_VAL, HO_WROTE, HP_ID_CTX, HP_ID_CX, HP_STR_MIN, HPP_CA_GAIN, HPP_FAM_GAIN, HPP_OXT_FLOOR,
                     HPP_THETA, K_AM_OUT, K_AM_ZCTX, K_AM_ZS, K_GATE, K_HP_CA, K_HP_CKEY, K_HP_EV, K_HP_OUT, K_HP_XBAR, K_NM_BURST,
                     K_PERSIST, K_REW, K_X, L_H, L_NX, L_SW_HIPP, L_SW_PLACE, L_SW_SR, N_CA, N_CTX, N_HEV, N_HEV_CH, N_HEV_X, N_HO, N_SIG, N_US, N_ZS,
                     NM_NA, NM_OXT, PS_FEAR, R_TOT, SENS_PER, US_OTHER, US_PAIN, US_TOUCH, BQ_SR_MIN, BQ_PL_SIG_ONLY, BQ_HP_AVER_FREE,
                     BQ_HP_BLUR, BQ_HP_BLUR_LO, BQ_HP_BLUR_REF, BQ_HP_BLUR_VIVID, BQ_RP_CTX)
from .brain2_amyg import _sig_code_m
from .brain2_place import place_clear, place_fix, place_store, sr_clear, sr_step

N_PERS = 5      # 한 스텝에 알아보는 개체 수의 위 끝: 주목 · 양옆 둘 · 맞은 방위 · 닿은 방위


# =====================================================================================================================
# 작은 도우미
# =====================================================================================================================
@njit(cache=True)
def _top_cells(vals, n, k, out, off, shift, thresh):
    """vals[0:n] 가운데 thresh보다 큰 칸을 센 순서(같으면 앞 번호)로 최대 k개 골라 번호 + 1 + shift를 out[off ...]에 쓴다. 모자라면 나머지는 그대로(0).
    한 번만 훑으며 센 차례로 k개를 들고 간다 — "가장 센 칸을 k번 고르기"와 같은 차례다."""
    if k <= 0:
        return
    tv = np.empty(k)
    ti = np.empty(k, dtype=np.int64)
    m = 0
    for i in range(n):
        v = vals[i]
        if not (v > thresh):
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
    for q in range(m):
        out[off + q] = ti[q] + 1 + shift


@njit(cache=True)
def _key_sim(b, base, mark, ncur, wc, ws):
    """사건 칸(b[base ...]의 열쇠)과 지금 열쇠(mark = 번호 공간의 0/1 표 · ncur = 부분마다 지금 켜진 수)의 닮음 ∈ [0, 1].
    부분 셋(서명 부호 · 맥락 · 겉질)마다 겹친 수 ÷ 큰 쪽의 수를 내고 무게(서명 부호 ws · 맥락 1 · 겉질 wc)로 평균한다. 둘 다 비어 있는 부분은 셈에서 뺀다."""
    ov0 = 0.0
    ov1 = 0.0
    ov2 = 0.0
    n0 = 0.0
    n1 = 0.0
    n2 = 0.0
    for q in range(HEV_KEY_N):
        v = int(b[base + q])
        if v > 0:
            hit = 1.0 if mark[v - 1] > 0.0 else 0.0
            if q < HEV_ZS_N:
                n0 += 1.0
                ov0 += hit
            elif q < HEV_ZS_N + HEV_CTX_N:
                n1 += 1.0
                ov1 += hit
            else:
                n2 += 1.0
                ov2 += hit
    tot = 0.0
    wt = 0.0
    m = max(ncur[0], n0)
    if m > 0.0:
        tot += ws * ov0 / m
        wt += ws
    m = max(ncur[1], n1)
    if m > 0.0:
        tot += ov1 / m
        wt += 1.0
    m = max(ncur[2], n2)
    if m > 0.0:
        tot += wc * ov2 / m
        wt += wc
    if wt <= 0.0:
        return 0.0
    return tot / wt


@njit(cache=True)
def _ca_find(b, kca, code, ncode, match):
    """개체 칸에서 code(서명 부호 160칸 0/1)와 열쇠가 겹친 몫이 가장 큰 칸을 찾는다. match 미만이면 −1. 돌려주는 값 = (칸 번호 또는 −1, 겹친 몫)."""
    best = -1
    bs = 0.0
    for s in range(N_CA):
        base = kca + s * CA_W
        if b[base + CA_STR] <= HP_STR_MIN:
            continue
        ov = 0.0
        nk = 0.0
        for q in range(8):
            v = int(b[base + CA_KEY + q])
            if v > 0:
                nk += 1.0
                if code[v - 1] > 0.0:
                    ov += 1.0
        sim = ov / max(max(ncode, nk), 1.0)
        if sim > bs:
            bs = sim
            best = s
    if bs < match:
        return -1, bs
    return best, bs


@njit(cache=True)
def _add_person(pcode, pw, pcl, ppain, ptouch, pface, npers, code, w, cl, pain, touch, face, match):
    """알아본 개체 목록에 code를 더한다. 이미 목록에 있는 개체(서명 부호가 match 이상 겹침)면 합친다(세기는 센 쪽 · 표지는 합집합). 돌려주는 값 = (개체 수, 이 개체의 목록 번호)."""
    nc = 0.0
    for i in range(N_ZS):
        if code[i] > 0.0:
            nc += 1.0
    for j in range(npers):
        ov = 0.0
        for i in range(N_ZS):
            if code[i] > 0.0 and pcode[j, i] > 0.0:
                ov += 1.0
        if ov / max(nc, 1.0) >= match:
            pw[j] = max(pw[j], w)
            pcl[j] = max(pcl[j], cl)
            ppain[j] = max(ppain[j], pain)
            ptouch[j] = max(ptouch[j], touch)
            pface[j] = max(pface[j], face)
            return npers, j
    if npers >= pcode.shape[0]:
        return npers, -1
    for i in range(N_ZS):
        pcode[npers, i] = code[i]
    pw[npers] = w
    pcl[npers] = cl
    ppain[npers] = pain
    ptouch[npers] = touch
    pface[npers] = face
    return npers + 1, npers


@njit(cache=True)
def _clear_slot(b, base, w):
    for q in range(w):
        b[base + q] = 0.0


# =====================================================================================================================
# 흐린 기억(brain2_hipp_blur)
# =====================================================================================================================
@njit(cache=True)
def _blend_set(old, b, base, n, beta):
    """칸 번호 목록 둘(0 = 빈 자리 · 앞일수록 두드러짐)을 섞어 b[base : base + n]에 쓴다. old = 옛 목록 · b에는 새 목록이 들어 있다.
    둘에 다 있는 번호는 남고(앞자리), 옛것에만 있는 것은 (1 − beta) 몫, 새것에만 있는 것은 beta 몫만 남는다. 번호는 정수부로 견준다."""
    new = np.empty(n)
    for i in range(n):
        new[i] = b[base + i]
        b[base + i] = 0.0
    in_old = np.zeros(n)
    in_new = np.zeros(n)
    m = 0
    n_o = 0
    n_n = 0
    for i in range(n):
        v = int(old[i])
        if v <= 0:
            continue
        for j in range(n):
            if in_new[j] == 0.0 and int(new[j]) == v:
                in_new[j] = 1.0
                in_old[i] = 1.0
                b[base + m] = new[j]
                m += 1
                break
        if in_old[i] == 0.0:
            n_o += 1
    for j in range(n):
        if in_new[j] == 0.0 and int(new[j]) > 0:
            n_n += 1
    k_o = int((1.0 - beta) * n_o + 0.5)
    k_n = int(beta * n_n + 0.5)
    for j in range(n):                                          # 새것만의 것을 앞에 — 다음에 또 섞이거나 흐려질 때 오래된 세부부터 빠진다
        if k_n > 0 and m < n and int(new[j]) > 0 and in_new[j] == 0.0:
            b[base + m] = new[j]
            m += 1
            k_n -= 1
    for i in range(n):
        if k_o > 0 and m < n and int(old[i]) > 0 and in_old[i] == 0.0:
            b[base + m] = old[i]
            m += 1
            k_o -= 1


@njit(cache=True)
def _blend_event(old, b, base, beta):
    """방금 쓴 사건 칸(b[base ...] = 새 일)에 옛 내용 old(HEV_W)를 섞는다. beta = 새 일의 몫. 열쇠 세 부분 · 상대 서명 · 열린 통로는 목록 섞기,
    보상 · 아픔은 무게 평균, x̂ 조각은 칸마다 무게 평균(한쪽에만 있으면 그 몫만)한 뒤 큰 것부터 N_HEV_X칸. 세기(HEV_STR)는 안 건드린다."""
    _blend_set(old[0:HEV_ZS_N], b, base, HEV_ZS_N, beta)
    _blend_set(old[HEV_ZS_N:HEV_ZS_N + HEV_CTX_N], b, base + HEV_ZS_N, HEV_CTX_N, beta)
    _blend_set(old[HEV_ZS_N + HEV_CTX_N:HEV_KEY_N], b, base + HEV_ZS_N + HEV_CTX_N, HEV_CX_N, beta)
    _blend_set(old[HEV_SIG:HEV_SIG + 8], b, base + HEV_SIG, 8, beta)
    _blend_set(old[HEV_CH:HEV_CH + N_HEV_CH], b, base + HEV_CH, N_HEV_CH, beta)
    b[base + HEV_R] = (1.0 - beta) * old[HEV_R] + beta * b[base + HEV_R]
    b[base + HEV_PAIN] = (1.0 - beta) * old[HEV_PAIN] + beta * b[base + HEV_PAIN]
    code = np.zeros(2 * N_HEV_X)
    val = np.zeros(2 * N_HEV_X)
    m = 0
    for q in range(N_HEV_X):
        c = int(old[HEV_X + q])
        if c > 0:
            code[m] = c
            val[m] = (1.0 - beta) * old[HEV_XV + q]
            m += 1
    for q in range(N_HEV_X):
        c = int(b[base + HEV_X + q])
        if c <= 0:
            continue
        v = beta * b[base + HEV_XV + q]
        for j in range(m):
            if code[j] == c:
                val[j] += v
                break
        else:
            code[m] = c
            val[m] = v
            m += 1
    for q in range(N_HEV_X):
        best = -1
        bv = 0.0
        for j in range(m):
            if val[j] > bv:
                bv = val[j]
                best = j
        if best < 0:
            b[base + HEV_X + q] = 0.0
            b[base + HEV_XV + q] = 0.0
        else:
            b[base + HEV_X + q] = code[best]
            b[base + HEV_XV + q] = bv
            val[best] = 0.0


@njit(cache=True)
def _fade_event(b, base, frac):
    """약해진 사건 칸의 세부를 지운다: 열쇠 세 부분과 x̂ 조각에서 앞의 frac 몫 자리만 남긴다(뒤일수록 덜 두드러진 칸). 같은 frac으로 또 불러도 같다."""
    for part in range(4):
        off = 0 if part == 0 else (HEV_ZS_N if part == 1 else (HEV_ZS_N + HEV_CTX_N if part == 2 else HEV_X))
        n = HEV_ZS_N if part == 0 else (HEV_CTX_N if part == 1 else (HEV_CX_N if part == 2 else N_HEV_X))
        for q in range(int(math.ceil(n * frac)), n):
            b[base + off + q] = 0.0
            if part == 3:
                b[base + HEV_XV + q] = 0.0


# =====================================================================================================================
# 겉질 열쇠
# =====================================================================================================================
@njit(cache=True)
def cortex_key(b, L, P, h, n_hidden):
    """겉질 뒤(agent_post): 이번 스텝 겉질의 |활동|이 가장 센 8칸의 번호 + 1을 K_HP_CKEY에 적는다(다음 스텝의 사건 칸 열쇠). 해마가 꺼져 있으면 아무것도 안 한다.
    복기가 겉질을 가르칠 때(brain2_replay_ctx)는 활동이 음인 칸에 0.5를 더해 부호를 담는다 — 열쇠를 견주는 곳은 모두 정수부만 읽는다."""
    if L[L_SW_HIPP] == 0:
        return
    kk = L[K_HP_CKEY]
    for q in range(HEV_CX_N):
        b[kk + q] = 0.0
    n = min(n_hidden, h.shape[0])
    used = np.zeros(n)
    for q in range(HEV_CX_N):
        best = -1
        bv = 1e-6
        for i in range(n):
            if used[i] == 0.0:
                v = abs(h[i])
                if v == v and v > bv:
                    bv = v
                    best = i
        if best < 0:
            break
        used[best] = 1.0
        b[kk + q] = best + 1
        if P[BQ_RP_CTX] > 0.0 and h[best] < 0.0:
            b[kk + q] += 0.5


# =====================================================================================================================
# 해마
# =====================================================================================================================
@njit(cache=True)
def hipp_step(b, g, L, P, body, groups, sens, ex, memo):
    """펼침 층 · 편도체 뒤(agent_pre). 꺼져 있으면 읽는 자리(K_HP_OUT)만 0으로 둔다. memo = 편도체가 이 스텝에 적어 둔 서명 부호(_sig_code_m)."""
    ko = L[K_HP_OUT]
    if L[L_SW_HIPP] == 0:
        for i in range(N_HO):
            b[ko + i] = 0.0
        return
    ka = L[K_AM_OUT]
    kper = L[K_PERSIST]
    kca = L[K_HP_CA]
    kev = L[K_HP_EV]
    gpar = L[G_HP_PAR]
    gus = L[G_HP_US]
    S = groups[0, 1]
    dw = 0.0

    # ---- 샘: 세기가 시간 상수로 샌다(빈 칸이 되면 비운다) ----
    ca_leak = 1.0 - 1.0 / max(P[BQ_HP_CA_TAU], 1.0)
    ev_leak = 1.0 - 1.0 / max(P[BQ_HP_EV_TAU], 1.0)
    for s in range(N_CA):
        base = kca + s * CA_W
        st = b[base + CA_STR]
        if st > 0.0:
            st *= ca_leak
            if st <= HP_STR_MIN:
                _clear_slot(b, base, CA_W)
            else:
                b[base + CA_STR] = st
    for e in range(N_HEV):
        base = kev + e * HEV_W
        st = b[base + HEV_STR]
        if st > 0.0:
            st *= ev_leak
            if st <= HP_STR_MIN:
                _clear_slot(b, base, HEV_W)
                if L[L_SW_PLACE] != 0:                              # 조각 12나: 칸이 비워지면 그 칸의 위치 내용 · 이어짐 지도의 행 · 열도 비운다
                    place_clear(b, L, e)
                if L[L_SW_SR] != 0:
                    sr_clear(b, L, e)
            else:
                b[base + HEV_STR] = st
                if P[BQ_HP_BLUR] > 0.0 and st < P[BQ_HP_BLUR_REF]:          # 흐린 기억: 약해진 칸은 덜 두드러진 것부터 지워진다
                    lo = min(max(P[BQ_HP_BLUR_LO], 0.0), 1.0)
                    _fade_event(b, base, lo + (1.0 - lo) * st / max(P[BQ_HP_BLUR_REF], 1e-6))

    # ---- 옥시토신 · 쓰기 곱 ----
    oxt = min(max(body[BI_NM0 + NM_OXT] + g[L[G_NM_BIAS] + NM_OXT], 0.0), 1.0)      # 깔린 옥시토신(몸 수치 + 치우침 — nm_step의 깔림과 같은 식 · 이번 스텝 값)
    floor = min(max(g[gpar + HPP_OXT_FLOOR], 0.0), 1.0)
    m_w = floor + (1.0 - floor) * oxt                                               # 개체 칸 쓰기에 곱해진다(옥시토신 0 · 바닥 0이면 아무것도 안 쌓인다)
    ca_gain = max(g[gpar + HPP_CA_GAIN], 0.0)
    fam_gain = max(g[gpar + HPP_FAM_GAIN], 0.0)

    # ---- ① 보이는 개체를 알아본다: 주목 · 양옆 방위(편도체의 단서와 같은 개체) + 맞은 · 닿은 방위의 개체 ----
    pcode = np.zeros((N_PERS, N_ZS))
    pw = np.zeros(N_PERS)
    pcl = np.zeros(N_PERS)
    ppain = np.zeros(N_PERS)
    ptouch = np.zeros(N_PERS)
    pface = np.zeros(N_PERS)
    npers = 0
    fidx = -1
    match = P[BQ_HP_MATCH]
    has_sens = sens.shape[0] >= SENS_PER * S + 4 and ex.shape[0] >= N_ZS * N_SIG
    nact = max(1, int(round(P[BQ_AM_FRAC] * N_ZS)))
    near = P[BQ_AM_NEAR]
    neigh = P[BQ_AM_NEIGH]
    face_on = P[BQ_AM_FACE_ON]
    if has_sens:
        oc, osg, ofc, oht, otc = 0, S, 9 * S, 12 * S, 13 * S + 1
        focus = int(b[ka + AO_FOCUS]) - 1
        code = np.zeros(N_ZS)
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
            fp = sens[ofc + k * 3]
            fl = 1.0 if (fp == fp and fp >= face_on) else 0.0
            npers, jj = _add_person(pcode, pw, pcl, ppain, ptouch, pface, npers, code, 1.0 if it == 0 else neigh, c, 0.0, 0.0, fl, match)
            if it == 0:
                fidx = jj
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
        if kh >= 0 and sens[oc + kh] > near:                       # 맞은 방위의 개체(제 아픔은 들어온 방위의 개체를 묶는다 — 편도체와 같다)
            for i in range(N_ZS):
                code[i] = 0.0
            if _sig_code_m(ex, sens, osg, kh, nact, code, memo):
                fp = sens[ofc + kh * 3]
                fl = 1.0 if (fp == fp and fp >= face_on) else 0.0
                npers, _jj = _add_person(pcode, pw, pcl, ppain, ptouch, pface, npers, code, 1.0, sens[oc + kh], 1.0, 0.0, fl, match)
        if kt >= 0 and sens[oc + kt] > near:                       # 닿은 방위의 개체
            for i in range(N_ZS):
                code[i] = 0.0
            if _sig_code_m(ex, sens, osg, kt, nact, code, memo):
                fp = sens[ofc + kt * 3]
                fl = 1.0 if (fp == fp and fp >= face_on) else 0.0
                npers, _jj = _add_person(pcode, pw, pcl, ppain, ptouch, pface, npers, code, 1.0, sens[oc + kt], 0.0, 1.0, fl, match)

    pslot = np.full(N_PERS, -1)
    psim = np.zeros(N_PERS)
    for j in range(npers):
        nn = 0.0
        for i in range(N_ZS):
            if pcode[j, i] > 0.0:
                nn += 1.0
        s, sim = _ca_find(b, kca, pcode[j], nn, match)
        pslot[j] = s
        psim[j] = sim

    # ---- ② 옥시토신 × 낯익음이 두려움 F를 누른다(주목 개체의 낯익음 — 쓰기 전의 값) ----
    press = 1.0
    val = 0.0
    fam_pre = 0.0
    if fidx >= 0 and pslot[fidx] >= 0:                              # 알아봄(읽는 값)은 이번 스텝의 쓰기 전 — 처음 보는 개체는 이번 스텝에 칸이 생겨도 낯익음 0이다
        sb = kca + pslot[fidx] * CA_W
        fam_pre = b[sb + CA_FAM] * b[sb + CA_STR]
        val = b[sb + CA_VAL] * b[sb + CA_STR]
        press = 1.0 - min(max(P[BQ_HP_PRESS], 0.0), 1.0) * oxt * fam_pre
        if press < 1.0:
            fear = b[ka + AO_FEAR] * press
            b[ka + AO_FEAR] = fear
            b[kper + PS_FEAR] = fear

    # ---- ③ 사건 칸 떠올리기: 열쇠 = 서명 부호 · 맥락 · 겉질 ----
    ckey = np.zeros(HEV_KEY_N)
    _top_cells(b[L[K_AM_ZS]:L[K_AM_ZS] + N_ZS], N_ZS, HEV_ZS_N, ckey, 0, 0, 0.0)
    _top_cells(b[L[K_AM_ZCTX]:L[K_AM_ZCTX] + N_CTX], N_CTX, HEV_CTX_N, ckey, HEV_ZS_N, HP_ID_CTX, 0.0)
    kk = L[K_HP_CKEY]
    for q in range(HEV_CX_N):
        if b[kk + q] > 0.0:
            ckey[HEV_ZS_N + HEV_CTX_N + q] = HP_ID_CX + b[kk + q]       # 정수부 = 칸 번호 · 0.5 = 음의 활동(brain2_replay_ctx)
    mark = np.zeros(HP_ID_CX + L[L_H] + 2)
    ncur = np.zeros(3)
    for q in range(HEV_KEY_N):
        v = int(ckey[q])
        if v > 0:
            mark[v - 1] = 1.0
            ncur[0 if q < HEV_ZS_N else (1 if q < HEV_ZS_N + HEV_CTX_N else 2)] += 1.0
    wc = max(P[BQ_HP_W_CORTEX], 0.0)
    ws = max(P[BQ_HP_W_SIG], 0.0)
    sims = np.zeros(N_HEV)
    simmax = 0.0
    best_e = -1
    for e in range(N_HEV):
        base = kev + e * HEV_W
        if b[base + HEV_STR] <= HP_STR_MIN:
            continue
        sm = _key_sim(b, base, mark, ncur, wc, ws)
        sims[e] = sm
        if sm > simmax:
            simmax = sm
            best_e = e
    full = max(P[BQ_HP_EV_FULL], 1e-6)
    nov = 1.0 - min(1.0, simmax / full)                             # 닮음 최댓값이 낮으면 낯섦(사건 칸이 비었으면 1)
    rec_r = 0.0
    rec_p = 0.0
    if best_e >= 0 and simmax >= P[BQ_HP_EV_MIN]:
        sharp = max(P[BQ_HP_EV_SHARP], 0.0)
        wsum = 0.0
        for e in range(N_HEV):
            base = kev + e * HEV_W
            st = b[base + HEV_STR]
            if st <= HP_STR_MIN or sims[e] <= 0.0:
                continue
            w = math.exp(sharp * (sims[e] - simmax))
            wsum += w
            rec_r += w * st * b[base + HEV_R]
            rec_p += w * st * b[base + HEV_PAIN]
        if wsum > 0.0:
            rec_r /= wsum
            rec_p /= wsum

    if L[L_SW_PLACE] != 0:                                          # 조각 12나: 표지(떠올린 사건이 지금과 아주 닮음)를 보면 위치 어림을 그 사건의 위치 쪽으로 당긴다(쓰기 앞 — 새 칸은 당긴 위치를 담는다)
        fe = best_e
        if fe >= 0 and P[BQ_PL_SIG_ONLY] > 0.5:                     # 서명 부호가 같이 닮을 때만 표지: 지금 개체가 보이고 그 사건 칸에도 서명 열쇠가 있어야
            n0e = 0
            for q in range(HEV_ZS_N):
                if b[kev + fe * HEV_W + q] > 0.0:
                    n0e += 1
            if n0e == 0 or ncur[0] == 0.0:
                fe = -1
        place_fix(b, L, P, fe, simmax)

    # ---- ④ 쓰기 문: 노르아드레날린 터짐 + 낯섦 + 편도체 놀람 > 문턱(유전) ----
    na = min(max(b[L[K_NM_BURST] + NM_NA], 0.0), 1.0)
    surp = min(max(b[ka + AO_SURP], 0.0), 1.0)
    total = na + P[BQ_HP_GATE_NOV] * nov + surp
    since = b[ko + HO_SINCE]
    write = total > g[gpar + HPP_THETA]
    if write and (na + surp) < 0.3 and 0.0 < since <= P[BQ_HP_REFR]:    # 낯섦뿐인 쓰기는 앞 쓰기에서 몇 스텝 지나야(낯설어서 스텝마다 쓰이지 않게). since 0 = 아직 쓴 적 없음
        write = False
    if write and P[BQ_HP_BLUR] > 0.0 and best_e >= 0 and simmax >= P[BQ_HP_EV_MERGE]:
        st = b[kev + best_e * HEV_W + HEV_STR]
        if st >= P[BQ_HP_BLUR_VIVID] and (min(1.0, P[BQ_HP_S_NOV] * nov + na + surp) < st or b[kev + best_e * HEV_W + HEV_PAIN] > b[ka + AO_US0 + US_PAIN]):
            write = False                                           # 또렷한 기억은 같은 일의 덜 아프거나 덜 놀란 뒤끝이 덮지 않는다
    wrote = 0.0
    s_cur = -1                                                      # 이어짐 지도가 보는 "지금 가장 닮은 칸"(쓴 스텝은 쓴 칸 — 그 칸이 지금의 일이다)
    if best_e >= 0 and simmax >= P[BQ_SR_MIN]:
        s_cur = best_e
    if write:
        tgt = -1
        merged = False
        mix = False
        blur = P[BQ_HP_BLUR]
        vivid = P[BQ_HP_BLUR_VIVID]
        soft = blur > 0.0 and na + surp < vivid                     # 흐린 기억: 아주 놀란 일은 옛 꼴(제 칸에 또렷이), 평범한 일은 닮은 칸에 섞는다
        if soft:
            bs = 0.0
            for e in range(N_HEV):
                st = b[kev + e * HEV_W + HEV_STR]
                if HP_STR_MIN < st < vivid and sims[e] > bs:        # 또렷한 칸에는 평범한 일이 안 섞인다
                    bs = sims[e]
                    tgt = e
            if tgt >= 0 and bs >= blur:
                merged = True
                mix = True
            else:
                tgt = -1
        if mix:
            pass
        elif not soft and best_e >= 0 and simmax >= P[BQ_HP_EV_MERGE]:
            tgt = best_e                                            # 같은 일이면 그 칸을 덮는다
            merged = True
        else:
            lowest = 1e30
            for e in range(N_HEV):
                st = b[kev + e * HEV_W + HEV_STR]
                if st <= HP_STR_MIN:
                    tgt = e
                    break
                if st < lowest:
                    lowest = st
                    tgt = e                                         # 가장 약한 칸
        base = kev + tgt * HEV_W
        s_w = min(1.0, P[BQ_HP_S_NOV] * nov + na + surp)
        old_s = b[base + HEV_STR]
        old_ev = b[base:base + (HEV_W if mix else 0)].copy()
        _clear_slot(b, base, HEV_W)
        s_cur = tgt
        if not merged and old_s > HP_STR_MIN and L[L_SW_SR] != 0:    # 조각 12나: 다른 일이 칸을 덮으면 이어짐 지도의 그 칸 행 · 열을 비운다(같은 일을 덮는 쓰기는 그대로 둔다)
            sr_clear(b, L, tgt)
        if L[L_SW_PLACE] != 0:                                      # 조각 12나: 사건 칸의 내용에 그때의 위치 어림을 담는다(같은 일을 덮을 땐 먼저 담긴 위치를 둔다)
            if not merged:
                place_clear(b, L, tgt)
            place_store(b, L, tgt, merged)
        for q in range(HEV_KEY_N):
            b[base + q] = ckey[q]
        b[base + HEV_R] = min(max(b[L[K_REW] + R_TOT], -2.0), 2.0)
        b[base + HEV_PAIN] = b[ka + AO_US0 + US_PAIN]
        if fidx >= 0:                                               # 상대 서명 = 주목 개체의 서명 부호(켜진 칸 번호 + 1)
            q = 0
            for i in range(N_ZS):
                if pcode[fidx, i] > 0.0 and q < 8:
                    b[base + HEV_SIG + q] = i + 1
                    q += 1
        # 되돌려 틀기의 재료(조각 11이 읽는다 — 지금은 담기만): 앞 스텝 x̂에서 두드러진 12칸(번호 + 값) · 그때 열려 있던 통로 4개
        nx = L[L_NX]
        kx = L[K_X]
        kxb = L[K_HP_XBAR]
        dev = np.empty(nx)
        for i in range(nx):
            dev[i] = b[kx + i] - b[kxb + i]
        _top_cells(dev, nx, N_HEV_X, b, base + HEV_X, 0, 0.0)
        for q in range(N_HEV_X):
            v = int(b[base + HEV_X + q])
            if v > 0:
                b[base + HEV_XV + q] = b[kx + v - 1]
        kg = L[K_GATE]
        nch = 0
        used = np.zeros(16)
        for q in range(N_HEV_CH):
            bc = -1
            bv = 0.5
            for c in range(16):
                if used[c] == 0.0 and b[kg + c] > bv:
                    bv = b[kg + c]
                    bc = c
            if bc < 0:
                break
            used[bc] = 1.0
            b[base + HEV_CH + nch] = bc + 1
            nch += 1
        b[base + HEV_STR] = max(old_s if merged else 0.0, s_w)
        if mix:
            _blend_event(old_ev, b, base, min(max(s_w / max(s_w + old_s, 1e-9), 0.0), 1.0))
        dw += s_w
        wrote = 1.0
        since = 1.0
    elif since > 0.0:
        since = min(since + 1.0, 1e6)

    # x̂의 느린 평균(두드러진 칸의 기준 — 쓰고 난 뒤에 고친다)
    nx = L[L_NX]
    kx = L[K_X]
    kxb = L[K_HP_XBAR]
    tx = max(P[BQ_HP_XBAR_TAU], 1.0)
    for i in range(nx):
        b[kxb + i] += (b[kx + i] - b[kxb + i]) / tx

    if L[L_SW_SR] != 0:                                             # 조각 12나: 이어짐 지도 — 가장 닮은 칸이 바뀌면 앞 칸의 행을 고치고 떠올린 값을 센다(배움 값은 해마의 것에 더한다)
        dw += sr_step(b, g, L, P, s_cur)

    # ---- ⑤ 개체 칸 쓰기: 알아본 개체마다 US의 부호 × 크기를 값에 쌓고 낯익음 · 세기를 올린다(옥시토신 곱) ----
    aver_sw = P[BQ_HP_AVER_FREE] > 0.5                              # brain2_hipp_aver_free: 값의 −쪽 몫 · 맞은 개체 칸의 세기는 옥시토신 곱을 안 받는다(곱 1)
    if (m_w > 0.0 or aver_sw) and npers > 0:
        ca_near = P[BQ_HP_CA_NEAR]
        for j in range(npers):
            enc = pcl[j] >= ca_near or ppain[j] > 0.0 or ptouch[j] > 0.0       # 가깝게 만난 개체 · 맞은 · 닿은 방위의 개체만 쓴다
            if not enc:
                continue
            if m_w <= 0.0 and ppain[j] <= 0.0:                      # 옥시토신 곱이 0이면 맞은 개체만 쓴다(적을 것 없는 쓰기로 칸을 덮지 않게 · 스위치가 꺼져 있으면 여기 오지 않는다)
                continue
            slot = pslot[j]
            if slot < 0:                                            # 처음 보는 개체: 빈 칸 또는 가장 약한 칸에 열쇠를 적는다
                lowest = 1e30
                for s in range(N_CA):
                    st = b[kca + s * CA_W + CA_STR]
                    if st <= HP_STR_MIN:
                        slot = s
                        break
                    if st < lowest:
                        lowest = st
                        slot = s
                base = kca + slot * CA_W
                _clear_slot(b, base, CA_W)
                q = 0
                for i in range(N_ZS):
                    if pcode[j, i] > 0.0 and q < 8:
                        b[base + CA_KEY + q] = i + 1
                        q += 1
                pslot[j] = slot
            base = kca + slot * CA_W
            delta = 0.0
            dneg = 0.0
            for u in range(N_US):
                us = b[ka + AO_US0 + u]
                if us <= 0.0:
                    continue
                if u == US_PAIN:
                    share = ppain[j]
                elif u == US_TOUCH:
                    share = ptouch[j]
                elif u == US_OTHER:
                    share = pw[j] * (1.0 - pface[j])
                else:
                    share = pw[j]                                   # 먹이 · 뺏김: 곁에 있던 개체(주목 1 · 양옆 0.5)
                term = g[gus + u] * us * share
                delta += term
                if term < 0.0:
                    dneg += term
            old_v = b[base + CA_VAL]
            if aver_sw:                                             # −쪽 몫은 곱 1 · +쪽 몫은 옥시토신 곱
                new_v = min(max(old_v + ca_gain * (m_w * delta + (1.0 - m_w) * dneg), -1.0), 1.0)
            else:
                new_v = min(max(old_v + ca_gain * m_w * delta, -1.0), 1.0)
            b[base + CA_VAL] = new_v
            fam = b[base + CA_FAM]
            new_f = min(fam + fam_gain * m_w * pw[j] * (1.0 - fam), 1.0)
            b[base + CA_FAM] = new_f
            st = b[base + CA_STR]
            m_s = 1.0 if (aver_sw and ppain[j] > 0.0) else m_w
            new_s = min(1.0, st + m_s * (1.0 if (ppain[j] > 0.0 or ptouch[j] > 0.0) else pw[j]))
            b[base + CA_STR] = new_s
            dw += abs(new_v - old_v) + abs(new_f - fam) + abs(new_s - st)

    # ---- 읽는 자리 · 출력 ----
    casim = psim[fidx] if fidx >= 0 else 0.0
    nca = 0
    for s in range(N_CA):
        if b[kca + s * CA_W + CA_STR] > HP_STR_MIN:
            nca += 1
    nev2 = 0
    for e in range(N_HEV):
        if b[kev + e * HEV_W + HEV_STR] > HP_STR_MIN:
            nev2 += 1
    b[ko + HO_VAL] = val
    b[ko + HO_FAM] = fam_pre
    b[ko + HO_CASIM] = casim
    b[ko + HO_NOV] = nov
    b[ko + HO_NOV_SLOW] += (nov - b[ko + HO_NOV_SLOW]) / max(P[BQ_HP_NOV_TAU], 1.0)
    b[ko + HO_GATE] = total
    b[ko + HO_WROTE] = wrote
    b[ko + HO_REC_R] = rec_r
    b[ko + HO_REC_P] = rec_p
    b[ko + HO_SIMMAX] = simmax
    b[ko + HO_PRESS] = press
    b[ko + HO_MW] = m_w
    b[ko + HO_OXT] = oxt
    b[ko + HO_SINCE] = since
    b[ko + HO_NEV] = nev2
    b[ko + HO_NCA] = nca
    b[ko + HO_DW] = dw
    b[ko + HO_FOCUS] = 1.0 if fidx >= 0 else 0.0
