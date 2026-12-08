"""뇌 2.0 "나" 단계 조각 9: 상구(시개 — 설계 5.2) — 방위 칸의 두드러짐 · 겨루기 · 되돌아오기 억제 · 향하기 반사.

한 개체의 줄(b · g)만 만지는 numba 함수다(brain2_amyg와 같은 약속). 난수는 쓰지 않는다 — 모두 결정적이다.

  sc_step   시상 뒤 · 편도체 앞에 부른다. 방위 칸(시야 칸과 같은 8개)마다
              두드러짐 = 타고난 무게(가까움 · 움직임 · 맞은 방위 · 닿은 방위 · 남의 표정의 통증 색)
                       + 편도체 값(그 칸 개체의 서명에 선 두려움 · 끌림 — 앞 스텝까지 배운 값) + 해마(개체 칸의 |값| · 낯섦) + 겉질의 내림(자리만: 지금은 0)
            가장 센 칸 하나가 이긴다(겨루기). 방금 본 칸은 감점한다(되돌아오기 억제 — 이긴 칸에 걸리고 시간이 가며 가라앉는다).
            다만 아픔 · 닿음이 들어온 방위는 감점을 뚫는다. 이긴 칸이 조각 8의 "주목 칸" 자리를 채운다(편도체 · 해마 · 뇌 입력이 읽는 꼴은 그대로).
  향하기 반사는 brain2_core.motor_step이 한다: 이긴 칸 쪽으로 도는 기울임을 돌기 명령에 더한다(근육을 직접 움직이지 않고 지금 있는 운동 길을 거친다).

생물학에 없는 지름길은 없다: 받는 것은 방위 칸에 맺힌 가까움 · 서명 · 표정 색 · 맞은 · 닿은 방위뿐이다. 세계 좌표 · 개체 번호 · see_slot은 받지 않는다.
소리의 방위는 brain2_sc_sound(brain2_sound)가 준다 · 냄새의 방위는 아직 없다. 에너지는 만들지 않는다(상태만 적는다).
"""
import math

import numpy as np
from numba import njit

from .brain2 import (BQ_OUT0, BQ_SC_GAZE, BQ_SC_WCORTEX, CG_M, G_COMBO, L_NWM, BQ_LAST, BQ_LAST_SIM, C2_HAS, C2_SIG, G2_HOLD0, G2_HOLDM, G_COMBO2, K_COMBO2, K_WM, BQ_COMBO, CB_FEAT, K_COMBO, N_CF, BQ_SC_HITOUT, BQ_SC_SOUND, BQ_SC_FVAL, BI_ENERGY, BQ_AM_FRAC, BQ_AM_NEAR, BQ_HP_MATCH, BQ_SC_FOOD, BQ_VIS_OCC, BQ_SC_HGAIN, G_SETPOINT, SCO_FWIN, CA_FAM, CA_STR, CA_VAL, CA_W, G_SC_INH, G_SC_W, K_AM_E, K_AM_W,
                     K_AM_ZCTX, K_HP_CA, K_SC_CPREV, K_SC_INH, K_SC_OUT, K_SC_SAL, K_SC_TOP, L_SW_AMYG, L_SW_HIPP, L_SW_SC,
                     N_CTX, N_SIG, N_US, N_Z, N_ZS, SCI_PEN, SCI_TAU, SCO_AMYG, SCO_COS, SCO_GAP, SCO_HIPP, SCO_HOLD, SCO_INH,
                     SCO_NCAND, SCO_PRE, SCO_PREV, SCO_SAL, SCO_SHIFT, SCO_SIN, SCO_TURN, SCO_WIN, SCW_AMYG, SCW_CORTEX, SCW_HIPP,
                     SCW_HURT, SCW_MOVE, SCW_NEAR, SCW_NOV, SCW_TOUCH, SCW_FACE, SENS_PER, US_FOOD, US_OTHER, US_PAIN, US_TOUCH)
from .brain2_amyg import _CTX_BIAS, _sig_code
from .config import BOUT_GAZE
from .brain2_hipp import _ca_find


@njit(cache=True)
def _clear(b, L):
    """상구가 아무것도 못 고른 스텝(감각이 안 들어옴 · 후보 없음)의 읽는 자리를 비운다. 억제 감점은 시간이 가며 가라앉게 둔다."""
    ko = L[K_SC_OUT]
    for q in range(16):
        b[ko + q] = 0.0


@njit(cache=True)
def _last_keep(b, g, L, P, sens, S, osg):
    """④ 붙든 상대를 놓을지: 작업 기억 칸의 값(1 + 치우침 + Σ 유전자 × 칸 ≤ 0이면 놓는다)과, 보이는 방위 가운데 닮은 서명이 하나라도 있는지. 없으면 비운다."""
    k2 = L[K_COMBO2]
    if b[k2 + C2_HAS] <= 0.0:
        return
    g2 = L[G_COMBO2]
    kw = L[K_WM]
    v = 1.0 + g[g2 + G2_HOLD0]
    for m in range(4):
        v += g[g2 + G2_HOLDM + m] * b[kw + m]
    seen = False
    if v > 0.0:
        for k in range(S):
            ab = 0.0
            aa = 0.0
            bb = 0.0
            for c in range(8):
                x = sens[osg + k * 8 + c]
                y = b[k2 + C2_SIG + c]
                ab += x * y
                aa += x * x
                bb += y * y
            if aa > 0.0 and bb > 0.0 and ab / math.sqrt(aa * bb) >= P[BQ_LAST_SIM]:
                seen = True
                break
    if not seen:
        b[k2 + C2_HAS] = 0.0
        for c in range(8):
            b[k2 + C2_SIG + c] = 0.0


@njit(cache=True)
def sc_step(b, g, L, P, body, groups, sens, ex, food, snd):
    """상구의 두드러짐 지도 · 겨루기 · 되돌아오기 억제. 시상 뒤 · 편도체 앞에서 부른다(맥락 부호 · 편도체 · 해마의 값은 앞 스텝까지의 것이다).
    후보 칸 = 개체가 보이거나(가까움이 brain2_amyg_near 위) 아픔 · 닿음이 들어온 방위. 후보가 없으면 주목 없음. 후보가 하나뿐이면 감점이 있어도 그 칸이 이긴다
    (되돌아오기 억제는 순서를 바꿀 뿐 볼 것을 없애지 않는다). 같은 점수면 앞 칸.
    food = 방위 칸마다 먹이 시야의 날 가까움(시상 앞 · 길이 S — brain2_sc_food가 꺼져 있으면 길이 1이라 안 읽는다). 켜져 있으면 가까움이 brain2_amyg_near 위이고 그 방위의
    개체보다 가까운 먹이(obs는 칸마다 더 가까운 쪽만 남긴다)가 있는 칸은 "먹이 칸"으로 후보가 된다: 두드러짐 = w_near × 가까움 × (1 + brain2_sc_hunger_gain × 허기)
    + 맞음 · 닿음 항. 개체 쪽 항(움직임 · 표정 · 편도체 · 해마)은 그 칸에 개체가 안 보이는 것으로 쳐서 안 더한다. 겨루기 · 되돌아오기 억제는 개체 칸과 같다.
    먹이 칸이 이기면 SCO_WIN은 0(개체를 읽는 쪽은 주목 없음)이고 SCO_FWIN에 그 칸 + 1을 적는다 — 향하기 반사는 둘 다 읽는다. 추력에는 안 닿는다.
    snd = [시야 안 소리 S | 시야 밖 소리 왼 · 오른 | 시야 밖 맞음 왼 · 오른](brain2_sound · 두 스위치가 꺼져 있으면 안 읽는다). 시야 안 소리는 그 칸 두드러짐에 w_move × 크기를 더한다.
    시야 밖 자극은 가장자리 칸에 합치지 않고 따로 겨룬다(후보 S = 왼 · S + 1 = 오른 — 보이는 개체에 아픔이 잘못 묶이지 않게). 이기면 SCO_FWIN = 그쪽 가장자리 칸 + 1(왼 = S − 1 · 오른 = 0).
    맞음은 감점이 없고, 되돌아오기 억제는 시야 밖 후보에는 안 걸린다(블록 길이가 S다)."""
    if L[L_SW_SC] == 0 or L[L_SW_AMYG] == 0:
        return
    S = groups[0, 1]
    nci = 0
    for m in range(2, groups.shape[0]):
        nci += groups[m, 1]
    o_cs = N_ZS * N_SIG + N_CTX * (nci + _CTX_BIAS)
    ko = L[K_SC_OUT]
    ksal, kcp, kin = L[K_SC_SAL], L[K_SC_CPREV], L[K_SC_INH]
    combo = P[BQ_COMBO] > 0.5                                    # 조합 행동: 대상 고르기(kernels.aim_agent)가 읽을 특징을 방위 칸마다 남긴다
    kf = L[K_COMBO] + CB_FEAT
    if combo:
        for q in range(S * N_CF):
            b[kf + q] = 0.0
    if sens.shape[0] < SENS_PER * S + 4 or ex.shape[0] < o_cs + 2 * S:
        _clear(b, L)
        for k in range(S):
            b[ksal + k] = 0.0
        return
    oc, osg, ofc, oht, otc = 0, S, 9 * S, 12 * S, 13 * S + 1
    if P[BQ_LAST] > 0.5:
        _last_keep(b, g, L, P, sens, S, osg)
    near = P[BQ_AM_NEAR]
    nact = max(1, int(round(P[BQ_AM_FRAC] * N_ZS)))
    gw, gi = L[G_SC_W], L[G_SC_INH]
    w_near = max(g[gw + SCW_NEAR], 0.0)
    w_move = max(g[gw + SCW_MOVE], 0.0)
    w_hurt = max(g[gw + SCW_HURT], 0.0)
    w_touch = max(g[gw + SCW_TOUCH], 0.0)
    w_face = max(g[gw + SCW_FACE], 0.0)
    w_amyg = max(g[gw + SCW_AMYG], 0.0)
    w_hipp = max(g[gw + SCW_HIPP], 0.0)
    w_nov = max(g[gw + SCW_NOV], 0.0)
    pen = max(g[gi + SCI_PEN], 0.0)
    tau = max(g[gi + SCI_TAU], 1.0)
    kw0, ke0, kzc, kca = L[K_AM_W], L[K_AM_E], L[K_AM_ZCTX], L[K_HP_CA]
    ktop = L[K_SC_TOP]
    hipp_on = L[L_SW_HIPP] != 0
    match = P[BQ_HP_MATCH]

    # 편도체 통로마다 맥락 억제(앞 스텝까지 — 맥락 부호는 이번 스텝 것이다)
    inh_u = np.zeros(N_US)
    for u in range(N_US):
        ed = 0.0
        for i in range(N_CTX):
            ed += b[ke0 + u * N_CTX + i] * b[kzc + i]
        inh_u[u] = min(1.0, ed)

    food_on = P[BQ_SC_FOOD] > 0.5 and food.shape[0] >= S
    body_occ = P[BQ_VIS_OCC] > 0.5                               # vision_body_occ: 먹이 값은 몸에 안 덮인 것만 온다 → 거리로 다시 가리지 않는다
    fgain = 1.0
    fval = 0.0                                                   # brain2_sc_food_value: 먹이 칸의 값 항(개체 칸의 편도체 항과 같은 무게 · 허기만큼)
    if food_on:                                                  # 허기 = 에너지 설정점과의 모자람(stem_step의 굶주림과 같은 식 · 감각 이득이지 걷기 명령이 아니다)
        hunger = max(g[L[G_SETPOINT]] - body[BI_ENERGY], 0.0)
        fgain = 1.0 + max(P[BQ_SC_HGAIN], 0.0) * hunger
        if P[BQ_SC_FVAL] > 0.5:
            fval = w_amyg * min(hunger, 1.0)
    snd_on = (P[BQ_SC_SOUND] > 0.5 or P[BQ_SC_HITOUT] > 0.5) and snd.shape[0] >= S + 4
    NC = S + 2                                                   # 뒤 두 후보 = 시야 밖 왼 · 오른
    pre = np.zeros(NC)
    isfood = np.zeros(NC)                                        # 개체를 안 가리키는 후보(먹이 칸 · 소리만 · 시야 밖)
    cand = np.zeros(NC)
    bump = np.zeros(NC)
    t_amyg = np.zeros(NC)
    t_hipp = np.zeros(NC)
    code = np.zeros(N_ZS)
    for k in range(S):
        c = sens[oc + k]
        if c != c:
            c = 0.0
        hit = sens[oht + k]
        tch = sens[otc + k]
        is_hit = hit == hit and hit > 0.0
        is_tch = tch == tch and tch > 0.0
        fc = 0.0
        if food_on:
            fc = food[k]
            if fc != fc or fc <= near or (not body_occ and fc <= c):   # 옛 꼴: 먹이가 그 방위에서 가장 가까운 것일 때만(아니면 개체 칸 그대로)
                fc = 0.0
        fc_both = 0.0                                            # vision_body_occ: 한 칸에 먹이와 개체가 다 보이면 두드러짐이 큰 쪽
        if body_occ and fc > 0.0 and c > near:
            fc_both = fc
            fc = 0.0
        is_food = fc > 0.0
        vis = c > near and not is_food
        if is_hit or is_tch:
            bump[k] = 1.0
        sv = snd[k] if snd_on else 0.0
        if not (vis or is_hit or is_tch or is_food or sv > 0.0):
            continue
        cand[k] = 1.0
        s = 0.0
        if vis:
            s += w_near * c
        if is_food:
            isfood[k] = 1.0
            s += w_near * fc * fgain + fval                     # 먹이 칸: 개체 칸과 같은 눈금의 가까움 × 허기 이득(+ 값 항)
        else:
            s += w_move * min(abs(c - b[kcp + k]), 1.0)         # 움직임 = 앞 스텝과의 바뀜(새로 나타난 것 · 사라져 가는 것도 바뀜)
        if is_hit:
            s += w_hurt
        if is_tch:
            s += w_touch
        s += b[ktop + k]                                        # 겉질 · 시선의 내림(sc_top_write가 무게까지 곱해 적는다 · 꺼져 있으면 0)
        if sv > 0.0:
            s += w_move * min(sv, 1.0)
            if not (vis or is_hit or is_tch or is_food):
                isfood[k] = 1.0                                 # 소리만 난 칸: 볼 개체가 없다
        if vis:
            fp = sens[ofc + k * 3]
            if fp == fp and fp > 0.0:
                s += w_face * min(fp, 1.0)                      # 남의 표정의 통증 색
            if combo:
                o = kf + k * N_CF
                b[o + 1] = min(abs(c - b[kcp + k]), 1.0)
                b[o + 2] = min(fp, 1.0) if fp == fp and fp > 0.0 else 0.0
                b[o + 3] = 1.0 if is_hit or is_tch else 0.0
            for i in range(N_ZS):
                code[i] = 0.0
            if _sig_code(ex, sens, osg, k, nact, code):
                # 편도체 값: 이 개체의 서명에 선 두려움(아픔 + 남의 아픔 통로) · 끌림(먹이 + 닿음 통로) — 편도체가 쓰는 식 그대로(예측 = 켜진 칸의 w 합 × (1 − 맥락 억제))
                f = np.zeros(N_US)
                for u in range(N_US):
                    wz = 0.0
                    for i in range(N_ZS):
                        if code[i] > 0.0:
                            wz += b[kw0 + u * N_Z + i]
                    f[u] = min(max(wz * (1.0 - inh_u[u]), 0.0), 1.0)
                fear = min(f[US_PAIN] + f[US_OTHER], 1.0)
                attr = min(f[US_FOOD] + f[US_TOUCH], 1.0)
                if combo:
                    b[kf + k * N_CF + 4] = fear
                    b[kf + k * N_CF + 5] = attr
                av = min(fear + attr, 1.0)
                t_amyg[k] = w_amyg * av
                s += t_amyg[k]
                if hipp_on:                                     # 해마: 개체 칸의 |값| × 세기 + 낯섦(모르거나 낯익지 않은 개체일수록 눈에 띈다)
                    ncode = 0.0
                    for i in range(N_ZS):
                        if code[i] > 0.0:
                            ncode += 1.0
                    slot, _sim = _ca_find(b, kca, code, ncode, match)
                    hv = 0.0
                    nv = 1.0
                    if slot >= 0:
                        sb = kca + slot * CA_W
                        st = b[sb + CA_STR]
                        hv = min(abs(b[sb + CA_VAL]) * st, 1.0)
                        nv = 1.0 - min(max(b[sb + CA_FAM] * st, 0.0), 1.0)
                        if combo:
                            b[kf + k * N_CF + 6] = min(max(b[sb + CA_VAL] * st, -1.0), 1.0)
                            b[kf + k * N_CF + 7] = 1.0 - nv
                    t_hipp[k] = w_hipp * hv + w_nov * nv
                    s += t_hipp[k]
        if fc_both > 0.0:
            sf = w_near * fc_both * fgain + fval + b[ktop + k]
            if is_hit:
                sf += w_hurt
            if is_tch:
                sf += w_touch
            if sv > 0.0:
                sf += w_move * min(sv, 1.0)
            if sf > s:
                s = sf
                isfood[k] = 1.0
                t_amyg[k] = 0.0
                t_hipp[k] = 0.0
        pre[k] = s
    if snd_on:
        for side in range(2):
            cry = snd[S + side]
            hurt = snd[S + 2 + side] > 0.0
            if not (cry > 0.0 or hurt):
                continue
            q = S + side
            cand[q] = 1.0
            isfood[q] = 1.0
            pre[q] = w_move * min(cry, 1.0)
            if hurt:
                pre[q] += w_hurt
                bump[q] = 1.0

    # ---- 겨루기: 감점 뒤 점수가 가장 센 후보(같으면 앞 칸). 아픔 · 닿음이 들어온 방위는 감점을 뚫는다 ----
    win = -1
    bv = -1e300
    second = -1e300
    ncand = 0
    for k in range(NC):
        if cand[k] == 0.0:
            if k < S:
                b[ksal + k] = 0.0
            continue
        ncand += 1
        v = pre[k]
        if k < S:
            v -= 0.0 if bump[k] > 0.0 else b[kin + k]
            b[ksal + k] = v
        if v > bv:
            second = bv
            bv = v
            win = k
        elif v > second:
            second = v

    pw = int(b[ko + SCO_WIN])                                    # 앞 스텝의 이긴 칸 + 1(이 함수가 지난 스텝에 적은 값 — 먹이 칸이 이겼으면 SCO_FWIN)
    if pw <= 0:
        pw = int(b[ko + SCO_FWIN])
    prev = pw - 1
    hold = b[ko + SCO_HOLD]
    for q in range(16):
        b[ko + q] = 0.0
    if win >= 0:
        cell = win if win < S else (S - 1 if win == S else 0)   # 시야 밖 후보는 그쪽 가장자리 칸으로 적는다
        if isfood[win] > 0.0:
            b[ko + SCO_FWIN] = cell + 1.0
        else:
            b[ko + SCO_WIN] = cell + 1.0
        b[ko + SCO_SAL] = bv
        b[ko + SCO_GAP] = (bv - second) if ncand >= 2 else bv
        b[ko + SCO_INH] = 0.0 if win >= S or bump[win] > 0.0 else b[kin + win]
        b[ko + SCO_SHIFT] = 1.0 if cell != prev else 0.0
        b[ko + SCO_HOLD] = (hold + 1.0) if cell == prev else 1.0
        b[ko + SCO_COS] = ex[o_cs + cell]
        b[ko + SCO_SIN] = ex[o_cs + S + cell]
        b[ko + SCO_PRE] = pre[win]
        b[ko + SCO_AMYG] = t_amyg[win]
        b[ko + SCO_HIPP] = t_hipp[win]
    b[ko + SCO_PREV] = prev + 1.0 if prev >= 0 else 0.0
    b[ko + SCO_NCAND] = ncand

    # ---- 되돌아오기 억제를 고친다: 모든 칸의 감점이 가라앉고, 이긴 칸에 새 감점이 걸린다 ----
    decay = math.exp(-1.0 / tau)
    for k in range(S):
        b[kin + k] *= decay
    if 0 <= win < S:
        b[kin + win] = pen
    for k in range(S):                                           # 이번 스텝의 방위 칸 가까움을 적어 둔다(움직임 = 다음 스텝과의 바뀜)
        c = sens[oc + k]
        b[kcp + k] = c if c == c else 0.0


@njit(cache=True)
def sc_top_write(b, g, L, P, act):
    """겉질 → 상구(sc_top). motor_step 뒤에 불러 다음 스텝의 sc_step이 읽는다. 칸마다 새로 적는다(쌓이지 않는다).
    ① brain2_sc_w_cortex > 0: 이번 스텝의 특징(CB_FEAT) · (작업 기억 × CG_M, 동작 둘 평균)의 곱을 ±1로 자르고 (유전자 + 설정)을 곱한다.
       특징 0(가까움)은 sc_step이 안 적어 0이다(가까움은 상구의 w_near가 이미 본다).
    ② brain2_sc_gaze > 0: 시선 출력(문을 안 지나는 날값)이 가리키는 방위에 삼각 모양으로 더한다(칸 0 = 오른쪽 끝, S − 1 = 왼쪽 끝).
    sc_step은 후보 칸에만 더하므로 빈 방위를 후보로 만들지 않는다."""
    wc = P[BQ_SC_WCORTEX]
    gz = P[BQ_SC_GAZE]
    if (wc <= 0.0 and gz <= 0.0) or L[L_SW_SC] == 0 or L[L_SW_AMYG] == 0:
        return
    ktop = L[K_SC_TOP]
    S = L[K_SC_OUT] - ktop                                      # sc_top 블록 길이(바로 뒤가 sc_out)
    wf = np.zeros(N_CF)
    w = 0.0
    if wc > 0.0:
        w = max(g[L[G_SC_W] + SCW_CORTEX], 0.0) + wc
        kg, kw, nwm = L[G_COMBO] + CG_M, L[K_WM], L[L_NWM]
        for a in range(2):
            for m in range(nwm):
                for f in range(N_CF):
                    wf[f] += 0.5 * g[kg + (a * nwm + m) * N_CF + f] * b[kw + m]
    pos = -10.0
    o = int(P[BQ_OUT0]) + BOUT_GAZE
    if gz > 0.0 and o < act.shape[0]:
        u = act[o]
        if u == u:
            pos = (min(max(u, -1.0), 1.0) + 1.0) * 0.5 * (S - 1)
    kf = L[K_COMBO] + CB_FEAT
    for k in range(S):
        v = 0.0
        if wc > 0.0:
            for f in range(N_CF):
                v += wf[f] * b[kf + k * N_CF + f]
            v = w * min(max(v, -1.0), 1.0)
        if pos >= 0.0:
            v += gz * max(0.0, 1.0 - abs(k - pos))
        b[ktop + k] = v
