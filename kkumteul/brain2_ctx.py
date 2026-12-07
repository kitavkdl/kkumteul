"""뇌 2.0 "다" 단계 조각 14: 겉질 보강(설계 7절).

겉질은 옛 순환 신경망 그대로다(가중치의 유전 꼴 · 뉴런 수의 진화는 안 건드린다). 이 파일은 그 한 스텝에 넷을 더한다. 스위치 다섯(`brain2_ctx_*`)이 모두 꺼져 있으면
이 파일은 불리지 않고 옛 커널(`stages.think_plastic`)이 돌아 앞 조각 코드와 비트까지 같다. 하나라도 켜지면 `world.step`이 그 자리에 `brain2.brain2_think` → `ctx_par`를 부른다.

  ① 억제 풀(나눗셈 정규화 — `ctx_inh`): h = f(a ÷ (1 + g_I × 평균|h(앞 스텝)|)). g_I는 유전(0이면 옛 신경망과 같다).
  ② 조절물질(`ctx_nm`): 이득 × (1 + g_n × 노르아드레날린 터짐) · 감각 입력 항 × (1 + c_a · ACh) · 되먹임 항 × max(0, 1 − c_r · ACh). 넷 다 유전.
  ③ 작업 기억 → 뉴런의 이득(`ctx_wmg`): 이득ₖ = clip(1 + Σⱼ M[j, k] · mⱼ, 0, 위 끝). M은 유전(개체마다 뽑는다). 내용을 더해 넣지 않고 지금 쓸 연결을 골라 키운다.
  ④ 세 겹 가중치(`ctx_w3`): w = w_gen(Win · Wrec — 평생 안 바뀜) + w_fast(Hin · Hrec 배열을 그대로 쓴다) + w_slow(상태 블록 ctx_slow).
     깨어 있는 동안에는 w_fast만 바뀐다: Δw_fast = η_h · ACh · 나이 문 · (앞 × 뒤 − 뒤² × w_fast) + η_r · 도파민 터짐 × (앞 활동 흔적 × 뒤 활동 흔적).
       η_h = eta(개체의 학습률 유전자) × (1 − 피로) × 유전 몫, η_r도 같다 · 나이 문 = 1 + κ · exp(−나이 ÷ τ_c).
       배움 문(ACh × 나이 문 + |도파민 터짐|)이 문턱 아래인 스텝은 건너뛰고, 그 동안의 샘(수백 스텝)은 다음 배움 스텝에 한꺼번에 건다.
       |w_fast|는 위 끝(∝ |w_gen| 눈금)에서 멈춘다.
       뉴런 하나로 드는 Σ|w_fast|는 예산(∝ ‖그 뉴런의 w_gen‖₂)을 못 넘는다 — 넘으면 그 스텝 안에서 그 뉴런의 빠른 겹을 한꺼번에 줄인다(시냅스 스케일링).
     느린파 잠: 꼬리표(|w_fast| > 제 뉴런 예산을 고르게 나눈 몫의 몇 배)가 붙은 시냅스만, 그날 쌓인 터짐(|도파민| + 노르아드레날린)의 몫만큼 w_slow로 옮긴다.
       꼬리표 없는 w_fast는 지워진다(시냅스 내림). |w_slow|는 |w_gen| 눈금에 비례한 위 끝과 제 뉴런 예산에서 멈추고 잠든 스텝마다 아주 조금 샌다. 깨어 있는 동안에는 w_slow를 한 칸도 안 만진다.
     세 겹이 꺼진 팔(이득만 켠 팔)은 옛 평생 배움(alpha × Hin · 보상 조절 헤브 · 잠의 지움)을 옛 커널과 같은 식으로 한다.
  ⑤ 가지치기(`ctx_prune` — 세 겹과 시냅스 유지비가 있어야 켠다): 시냅스마다 쓰임 |앞 × 뒤|의 느린 평균을 재고, 어린 시기에 정해진 횟수로 나눠 쓰임이 낮은 것부터
     줄어드는 몫으로 자른다. 잘린 시냅스는 평생 0(세 겹 모두)이고 유지비를 안 낸다(잘린 수를 syn_off에 적어 kernels.move가 뺀다).

한 개체의 줄만 만지는 numba 함수 `ctx_agent`를 세계 커널(`ctx_par` — prange · 배열을 직접 받는다)과 시험 틀(`Lab`)이 같이 부른다. 난수는 쓰지 않는다.
에너지는 만들지 않는다: 배움 크기 Σ|Δw_fast| · 옮긴 크기를 상태 칸 CS_DW에 적고 brain_cost가 c_plast를 곱해 장부의 뇌 칸에 올린다. 숫자는 모두 임시 결정(config.py의 brain2_ctx_*).
"""
import math

import numpy as np
from numba import njit, prange

from .brain2 import BQ_CTX_ETA_FLOOR, BQ_CTX_FAST_BUDGET, BQ_CTX_HOMEO, BQ_CTX_HOMEO_OUT, BQ_CTX_SLOW_BUDGET
from .brain2 import BQ_RP_CTX, HEV_CTX_N, HEV_CX_N, HEV_W, HEV_ZS_N, HP_ID_CX, K_HP_EV, K_RP_OUT, RPO_SLOT     # 복기가 겉질을 가르친다
from .brain2 import (BQ_CTX_BURST_DRAIN, BQ_CTX_BURST_REF, BQ_CTX_CAP_FLOOR, BQ_CTX_CONS, BQ_CTX_FAST_CAP, BQ_CTX_FAST_TAU, BQ_CTX_GATE_MIN,
                     BQ_CTX_GMAX, BQ_CTX_PR_RATIO, BQ_CTX_PR_ROUNDS, BQ_CTX_SLEEP_FORGET, BQ_CTX_SLOW_CAP, BQ_CTX_SLOW_LEAK, BQ_CTX_TAG,
                     BQ_CTX_USE_TAU, CG_ACH_IN, CG_ACH_REC, CG_INH, CG_NA, CP_AGE_K, CP_AGE_TAU, CP_DA, CP_HEBB, CS_ACC, CS_AGE, CS_B, CS_DIV,
                     CS_DW, CS_FAST_ABS, CS_GAIN, CS_GATE, CS_INIT, CS_MOVED, CS_NCONS, CS_NLEARN, CS_NPRUNED, CS_NSKIP, CS_NTAG, CS_PINIT,
                     CS_ROUND, CS_SLOW_ABS, G_CTX_GAIN, G_CTX_PLAST, G_CTX_PRUNE, G_CTX_WM_M, K_CTX_S, K_CTX_SCALE, K_CTX_SLOW, K_CTX_USE,
                     K_NM_BURST, K_NM_TONIC, K_SLEEP, K_WM, L_H, L_NWM, L_SW_CTX_INH, L_SW_CTX_NM, L_SW_CTX_PRUNE, L_SW_CTX_W3,
                     L_SW_CTX_WMG, L_SW_SLEEP, NM_ACH, NM_NA, PRG_END, PRG_FRAC, SL_ASLEEP, SL_STAGE)

_NM_MAX = 3.0            # 조절물질 수치 · 터짐을 읽을 때의 안전 끈
_PRE_MAX = 30.0          # 활성 전 값의 안전 끈(tanh 앞)
PRUNE_FRAC_MAX = 0.9     # 자르는 몫의 위 끝(유전자가 넘겨도 여기서 멈춘다)


@njit(cache=True)
def _fin(v):
    """NaN은 0으로."""
    if v != v:
        return 0.0
    return v


@njit(cache=True)
def prune_share(i, rounds, ratio):
    """i번째(0부터) 가지치기가 자르는 몫(전체 자를 몫 가운데) — ratio < 1이면 줄어드는 빠르기(처음에 많이 · 다음에 적게). 모두 더하면 1."""
    if rounds <= 1:
        return 1.0
    if abs(ratio - 1.0) < 1e-9:
        return 1.0 / rounds
    return (ratio ** i) * (1.0 - ratio) / (1.0 - ratio ** rounds)


@njit(cache=True)
def _prune_round(b, L, n_in, nh, H, n_cut, Hin, Hrec):
    """쓰임이 가장 낮은 시냅스 n_cut개를 자른다(안 잘린 것 가운데 · 같은 쓰임이면 앞 번호부터). 잘린 시냅스의 w_fast · w_slow는 0으로 두고 가리개(쓰임 = −1)를 건다.
    w_gen(유전체)은 안 건드린다 — 가리개가 셈에서 뺀다. 돌려주는 값 = 실제로 자른 수."""
    ku, ksl = L[K_CTX_USE], L[K_CTX_SLOW]
    rec0 = n_in * H
    n_live = 0
    for j in range(n_in + nh):
        base = j * H if j < n_in else rec0 + (j - n_in) * H
        for k in range(nh):
            if b[ku + base + k] >= 0.0:
                n_live += 1
    n_cut = min(n_cut, n_live)
    if n_cut <= 0:
        return 0
    vals = np.empty(n_live, dtype=np.float32)
    q = 0
    for j in range(n_in + nh):
        base = j * H if j < n_in else rec0 + (j - n_in) * H
        for k in range(nh):
            u = b[ku + base + k]
            if u >= 0.0:
                vals[q] = u
                q += 1
    vals = np.sort(vals)
    thr = vals[n_cut - 1]
    done = 0
    for strict in range(2):                                    # 먼저 문턱보다 낮은 것 모두, 그다음 문턱과 같은 것을 앞 번호부터 모자란 만큼
        for j in range(n_in + nh):
            base = j * H if j < n_in else rec0 + (j - n_in) * H
            for k in range(nh):
                if done >= n_cut:
                    break
                u = b[ku + base + k]
                if u < 0.0:
                    continue
                if (strict == 0 and u < thr) or (strict == 1 and u == thr):
                    b[ku + base + k] = -1.0
                    b[ksl + base + k] = 0.0
                    if j < n_in:
                        Hin[j, k] = 0.0
                    else:
                        Hrec[j - n_in, k] = 0.0
                    done += 1
    return done


@njit(cache=True)
def ctx_agent(b, g, L, P, obs, h, hnew, act, n_hidden, Win, Wrec, bh, Wout, bout, alpha, eta, mod, fatigue, asleep_old, Hin, Hrec,
              epre_in, epre_h, epost, age, lam, keep_old, sleep_forget_old, sleep_keep_old):
    """한 개체의 겉질 한 스텝(파일 머리의 ① ~ ⑤). obs는 시상을 지난 감각 줄, h는 앞 스텝의 은닉(끝에 이번 값으로 덮는다), act에는 운동 제안 tanh(bout + Wout · h)를 쓴다.
    조절물질 · 작업 기억은 앞 스텝의 기저핵 · 조절물질 핵이 쓴 값(K_NM_TONIC · K_NM_BURST · K_WM), 도파민 신호는 mod(brain2_pre가 앞 스텝의 도파민 터짐으로 덮어 둔 칸)다.
    asleep_old = 옛 잠 표지(s.asleep > 0) — 세 겹이 꺼진 팔의 옛 평생 배움이 옛 커널과 같이 읽는다. 세 겹은 뇌 2.0의 잠 스위치(K_SLEEP)를 읽고, 그것이 꺼져 있으면 옛 표지를 읽는다.
    돌려주는 값 = 잘린 시냅스 수(유지비에서 빼는 수 · 가지치기가 꺼져 있으면 0)."""
    H = L[L_H]
    n_in = obs.shape[0]
    n_out = act.shape[0]
    nh = min(max(n_hidden, 0), H)
    sw_w3 = L[L_SW_CTX_W3] != 0
    sw_inh = L[L_SW_CTX_INH] != 0
    sw_nm = L[L_SW_CTX_NM] != 0
    sw_wmg = L[L_SW_CTX_WMG] != 0
    sw_pr = L[L_SW_CTX_PRUNE] != 0 and sw_w3
    ks, ksc, ksl, ku = L[K_CTX_S], L[K_CTX_SCALE], L[K_CTX_SLOW], L[K_CTX_USE]
    kt, kb = L[K_NM_TONIC], L[K_NM_BURST]
    gg, gp = L[G_CTX_GAIN], L[G_CTX_PLAST]
    rec0 = n_in * H                                             # 블록 안에서 은닉 → 은닉 시냅스의 시작 칸
    ach = min(max(_fin(b[kt + NM_ACH]), 0.0), _NM_MAX)
    na = min(max(_fin(b[kb + NM_NA]), 0.0), _NM_MAX)
    da = min(max(_fin(mod), -_NM_MAX), _NM_MAX)
    b[ks + CS_AGE] += 1.0
    b[ks + CS_DW] = 0.0

    # ---- 처음 한 번: 뉴런마다 드는 |w_gen|의 평균(위 끝의 눈금) · 가지치기 시작 맞추기 ----
    ho = P[BQ_CTX_HOMEO]                                        # 항상성 예산(0 = 꺼짐)
    ho_out = P[BQ_CTX_HOMEO_OUT]
    if (sw_w3 or ho > 0.0) and b[ks + CS_INIT] == 0.0:
        for k in range(nh):
            acc = 0.0
            for j in range(n_in):
                acc += abs(Win[j, k])
            for j in range(nh):
                acc += abs(Wrec[j, k])
            b[ksc + k] = acc / max(n_in + nh, 1)
            sq = 0.0
            for j in range(n_in):
                sq += float(Win[j, k]) * float(Win[j, k])
            for j in range(nh):
                sq += float(Wrec[j, k]) * float(Wrec[j, k])
            b[ksc + H + k] = math.sqrt(sq)                              # 뉴런으로 드는 w_gen의 크기 ‖w_gen‖₂(배운 겹의 뉴런별 예산의 눈금)
        b[ks + CS_INIT] = 1.0
    rounds = min(max(int(P[BQ_CTX_PR_ROUNDS]), 1), 16)
    pr_frac = 0.0
    pr_end = 1.0
    if sw_pr:
        pr_frac = min(max(_fin(g[L[G_CTX_PRUNE] + PRG_FRAC]), 0.0), PRUNE_FRAC_MAX)
        pr_end = max(_fin(g[L[G_CTX_PRUNE] + PRG_END]), 1.0)
        if b[ks + CS_PINIT] == 0.0:
            # 이 개체를 처음 본 스텝: 이미 지난 가지치기 때는 건너뛴 것으로 친다(넘어온 어른은 안 자른다 — 태어난 개체는 나이 0이라 0번째부터)
            passed = 0
            for r in range(rounds):
                if age >= pr_end * (r + 1) / rounds:
                    passed += 1
            b[ks + CS_ROUND] = passed
            b[ks + CS_PINIT] = 1.0
    masked = sw_pr and b[ks + CS_NPRUNED] > 0.0

    # ---- 이득 ----
    c_in = 1.0
    c_rec = 1.0
    g_all = 1.0
    if sw_nm:
        c_in = 1.0 + max(_fin(g[gg + CG_ACH_IN]), 0.0) * ach          # 아세틸콜린: 바깥(감각 입력)을 더 믿는다
        c_rec = max(1.0 - max(_fin(g[gg + CG_ACH_REC]), 0.0) * ach, 0.0)   # 되먹임을 덜 믿는다(0 아래로는 안 간다)
        g_all *= 1.0 + max(_fin(g[gg + CG_NA]), 0.0) * na             # 노르아드레날린 터짐: 온 겉질의 이득
    div = 1.0
    if sw_inh:
        pool = 0.0
        for k in range(nh):
            pool += abs(_fin(h[k]))
        pool /= max(nh, 1)
        div = 1.0 + max(_fin(g[gg + CG_INH]), 0.0) * pool             # 억제 풀: 앞 스텝의 활동이 클수록 모두의 이득을 나눈다
    g_all /= div
    b[ks + CS_DIV] = div

    # ---- 활성 전 값: 감각 입력 항 · 되먹임 항을 따로 모은다 ----
    a_in = np.zeros(nh)
    a_rec = np.zeros(nh)
    if sw_w3:
        for j in range(n_in):
            xj = obs[j]
            if xj != 0.0:
                base = ksl + j * H
                for k in range(nh):
                    if masked and b[ku + j * H + k] < 0.0:
                        continue
                    a_in[k] += (Win[j, k] + Hin[j, k] + b[base + k]) * xj
        for j in range(nh):
            hj = h[j]
            base = ksl + rec0 + j * H
            for k in range(nh):
                if masked and b[ku + rec0 + j * H + k] < 0.0:
                    continue
                a_rec[k] += (Wrec[j, k] + Hrec[j, k] + b[base + k]) * hj
    else:
        for j in range(n_in):
            xj = obs[j]
            if xj != 0.0:
                for k in range(nh):
                    a_in[k] += (Win[j, k] + alpha[k] * Hin[j, k]) * xj
        for j in range(nh):
            hj = h[j]
            for k in range(nh):
                a_rec[k] += (Wrec[j, k] + alpha[k] * Hrec[j, k]) * hj
    gmax = max(P[BQ_CTX_GMAX], 1.0)
    kw, gm, nwm = L[K_WM], L[G_CTX_WM_M], L[L_NWM]
    gsum = 0.0
    for k in range(nh):
        gk = g_all
        if sw_wmg:
            acc = 1.0
            for j in range(nwm):
                acc += _fin(g[gm + j * H + k]) * min(max(_fin(b[kw + j]), -1.0), 1.0)
            gk *= min(max(acc, 0.0), gmax)                              # 작업 기억은 지금 쓸 뉴런의 이득을 골라 키운다(음수로는 안 간다)
        a = gk * (bh[k] + c_in * a_in[k] + c_rec * a_rec[k])
        if ho > 0.0 and b[ksc + H + k] > ho:
            # ponytail: 활동이 아니라 타고난 가중치 크기로 묶는다(상태 칸이 안 든다). 활동 설정점을 따라가게 하려면 뉴런별 상태 블록 + B2_VERSION 18
            a *= ho / b[ksc + H + k]
        hnew[k] = math.tanh(min(max(a, -_PRE_MAX), _PRE_MAX))
        gsum += gk
    b[ks + CS_GAIN] = gsum / max(nh, 1)

    # ---- 가소성 ----
    if not sw_w3:
        # 옛 평생 배움(stages._think_plastic_par의 헤브 갈래와 같은 식): 쓰는 가중치 = 타고난 것 + alpha × 배운 것
        if asleep_old:
            fg = 1.0 - sleep_forget_old
            for j in range(n_in):
                for k in range(nh):
                    if abs(Hin[j, k]) < sleep_keep_old:
                        Hin[j, k] *= fg
            for j in range(nh):
                for k in range(nh):
                    if abs(Hrec[j, k]) < sleep_keep_old:
                        Hrec[j, k] *= fg
        else:
            gq = eta * (1.0 - fatigue) * mod
            for j in range(n_in):
                gpj = gq * epre_in[j]
                for k in range(nh):
                    v = Hin[j, k] * keep_old + gpj * epost[k]
                    if v > 1.0:
                        v = 1.0
                    if v < -1.0:
                        v = -1.0
                    Hin[j, k] = v
            for j in range(nh):
                gpj = gq * epre_h[j]
                for k in range(nh):
                    v = Hrec[j, k] * keep_old + gpj * epost[k]
                    if v > 1.0:
                        v = 1.0
                    if v < -1.0:
                        v = -1.0
                    Hrec[j, k] = v
    else:
        asleep = asleep_old
        sws = asleep_old
        if L[L_SW_SLEEP] != 0:
            asleep = b[L[K_SLEEP] + SL_ASLEEP] > 0.5
            sws = asleep and b[L[K_SLEEP] + SL_STAGE] < 1.5              # 느린파 잠(REM에는 안 옮긴다)
        r_fast = max(P[BQ_CTX_FAST_CAP], 0.0)
        r_slow = max(P[BQ_CTX_SLOW_CAP], 0.0)
        c0 = max(P[BQ_CTX_CAP_FLOOR], 0.0)
        bud_f = max(P[BQ_CTX_FAST_BUDGET], 0.0)
        bud_s = max(P[BQ_CTX_SLOW_BUDGET], 0.0)
        l1f = np.zeros(nh)                                              # 이번 스텝의 뉴런별 Σ|w_fast| · Σ|w_slow|(시냅스 스케일링이 읽는다)
        l1s = np.zeros(nh)
        if asleep:
            b[ks + CS_GATE] = 0.0
            if sws:
                # 느린파 잠: 꼬리표 붙은 w_fast만, 그날 쌓인 터짐의 몫만큼 w_slow로 옮긴다. 꼬리표 없는 것은 지워진다. w_slow는 아주 조금 샌다
                ref = max(P[BQ_CTX_BURST_REF], 1e-6)
                bfrac = min(max(b[ks + CS_ACC], 0.0) / ref, 1.0)
                rate = min(max(P[BQ_CTX_CONS], 0.0), 1.0) * bfrac
                tag = max(P[BQ_CTX_TAG], 0.0)
                thr = np.empty(nh)                                      # 꼬리표의 문턱: 제 뉴런의 빠른 겹 예산을 시냅스 수로 고르게 나눈 몫의 tag배(크게 바뀐 시냅스만 넘는다)
                for k in range(nh):
                    thr[k] = tag * bud_f * b[ksc + H + k] / max(n_in + nh, 1)
                keep_s = 1.0 - min(max(P[BQ_CTX_SLOW_LEAK], 0.0), 1.0)
                keep_f = 1.0 - min(max(P[BQ_CTX_SLEEP_FORGET], 0.0), 1.0)
                moved = 0.0
                ntag = 0.0
                fabs = 0.0
                sabs = 0.0
                sk = np.ones(nh)
                taught = 0.0
                rp = P[BQ_RP_CTX]
                slot = int(b[L[K_RP_OUT] + RPO_SLOT]) - 1 if rp > 0.0 else -1
                if slot >= 0:
                    # 복기가 겉질 패턴을 가르친다(brain2_replay_ctx): 앞 스텝에 튼 사건의 겉질 칸들이 다시 함께 켜진 것으로 치고, 서로 잇는 되먹임 빠른 겹을
                    # 두 칸 활동의 부호 곱 쪽으로 민다. 아래의 "옮기기"가 같은 스텝에 굳은 겹으로 가져간다
                    base = L[K_HP_EV] + slot * HEV_W + HEV_ZS_N + HEV_CTX_N
                    unit = np.zeros(HEV_CX_N, dtype=np.int64)
                    sgn = np.zeros(HEV_CX_N)
                    m = 0
                    for q in range(HEV_CX_N):
                        v = b[base + q]
                        u = int(v) - HP_ID_CX - 1
                        if v > 0.0 and 0 <= u < nh:
                            unit[m] = u
                            sgn[m] = -1.0 if v - int(v) > 0.25 else 1.0
                            m += 1
                    for q in range(m):
                        k = unit[q]
                        for r in range(m):
                            j = unit[r]
                            if j == k or (masked and b[ku + rec0 + j * H + k] < 0.0):
                                continue
                            w0 = float(Hrec[j, k])
                            cap = r_fast * (abs(Wrec[j, k]) + c0 * b[ksc + k])
                            Hrec[j, k] = min(max(w0 + rp * sgn[q] * sgn[r] * cap, -cap), cap)
                            taught += abs(float(Hrec[j, k]) - w0)
                        l1 = 0.0                                            # 시냅스 스케일링: 깬 때의 빠른 겹과 같은 뉴런별 예산
                        for j in range(n_in):
                            l1 += abs(float(Hin[j, k]))
                        for j in range(nh):
                            l1 += abs(float(Hrec[j, k]))
                        lim = bud_f * b[ksc + H + k]
                        if l1 > lim:
                            for j in range(n_in):
                                Hin[j, k] *= lim / l1
                            for j in range(nh):
                                Hrec[j, k] *= lim / l1
                for j in range(n_in + nh):
                    is_in = j < n_in
                    jj = j if is_in else j - n_in
                    off = j * H if is_in else rec0 + jj * H
                    for k in range(nh):
                        if masked and b[ku + off + k] < 0.0:
                            continue
                        if is_in:
                            wf = float(Hin[jj, k])
                            wg = abs(Win[jj, k])
                        else:
                            wf = float(Hrec[jj, k])
                            wg = abs(Wrec[jj, k])
                        sl = float(b[ksl + off + k]) * keep_s
                        scale = wg + c0 * b[ksc + k]
                        if abs(wf) > thr[k]:
                            ntag += 1.0
                            if rate > 0.0:                                  # 꼬리표가 있어도 재료(터짐)가 없으면 못 옮긴다 — 그대로 둔다
                                cap = r_slow * scale
                                s2 = min(max(sl + rate * wf, -cap), cap)    # 위 끝에서 멈춘다(w_gen이 평생 안 바뀌어 위 끝도 평생 같다)
                                got = s2 - sl                               # 실제로 굳은 겹이 받은 만큼만 빠른 겹에서 뺀다
                                wf -= got
                                moved += abs(got)
                                sl = s2
                        else:
                            wf *= keep_f
                        b[ksl + off + k] = sl
                        if is_in:
                            Hin[jj, k] = wf
                        else:
                            Hrec[jj, k] = wf
                        fabs += abs(wf)
                        l1s[k] += abs(sl)
                # 시냅스 스케일링: 뉴런으로 드는 Σ|w_slow|가 예산(∝ ‖w_gen‖₂)을 넘었으면 그 뉴런의 굳은 겹을 한꺼번에 줄인다(새로 굳은 것이 옛것을 조금씩 밀어낸다)
                over = False
                for k in range(nh):
                    lim = bud_s * b[ksc + H + k]
                    sk[k] = 1.0
                    if l1s[k] > lim:
                        sk[k] = lim / l1s[k]
                        l1s[k] = lim
                        over = True
                    sabs += l1s[k]
                if over:
                    for j in range(n_in + nh):
                        off = j * H if j < n_in else rec0 + (j - n_in) * H
                        for k in range(nh):
                            if sk[k] < 1.0:
                                b[ksl + off + k] *= sk[k]
                b[ks + CS_ACC] *= 1.0 - min(max(P[BQ_CTX_BURST_DRAIN], 0.0), 1.0)     # 재료는 쓰는 만큼 닳는다
                b[ks + CS_NTAG] = ntag
                b[ks + CS_MOVED] += moved
                b[ks + CS_NCONS] += 1.0
                b[ks + CS_FAST_ABS] = fabs
                b[ks + CS_SLOW_ABS] = sabs
                b[ks + CS_B] = bfrac
                b[ks + CS_DW] = moved + taught
        else:
            ref = max(P[BQ_CTX_BURST_REF], 1e-6)
            b[ks + CS_ACC] = min(b[ks + CS_ACC] + abs(da) + na, 3.0 * ref)          # 그날의 터짐을 쌓는다(잠에서 옮기는 재료)
            age_gate = 1.0 + max(_fin(g[gp + CP_AGE_K]), 0.0) * math.exp(-max(age, 0.0) / max(_fin(g[gp + CP_AGE_TAU]), 1.0))
            gate_h = ach * age_gate
            gate = gate_h + abs(da)
            b[ks + CS_GATE] = gate
            if gate < P[BQ_CTX_GATE_MIN]:
                b[ks + CS_NSKIP] += 1.0                                              # 가소성은 조절물질이 허락할 때만 — 이 스텝은 건너뛴다
            else:
                g0 = max(_fin(eta), P[BQ_CTX_ETA_FLOOR], 0.0) * min(max(1.0 - _fin(fatigue), 0.0), 1.0)
                gh = g0 * max(_fin(g[gp + CP_HEBB]), 0.0) * gate_h
                gr = g0 * max(_fin(g[gp + CP_DA]), 0.0) * da
                keep_f = (1.0 - 1.0 / max(P[BQ_CTX_FAST_TAU], 1.0)) ** (b[ks + CS_NSKIP] + 1.0)     # 건너뛴 스텝의 샘까지 한꺼번에
                b[ks + CS_NSKIP] = 0.0
                dws = 0.0
                fabs = 0.0
                dwk = np.zeros(nh)
                for j in range(n_in + nh):
                    is_in = j < n_in
                    jj = j if is_in else j - n_in
                    off = j * H if is_in else rec0 + jj * H
                    if is_in:
                        pre = float(obs[jj])
                        ep = float(epre_in[jj])
                    else:
                        pre = float(h[jj])
                        ep = float(epre_h[jj])
                    for k in range(nh):
                        if masked and b[ku + off + k] < 0.0:
                            continue
                        post = float(hnew[k])
                        if is_in:
                            w0 = float(Hin[jj, k]) * keep_f
                            wg = abs(Win[jj, k])
                        else:
                            w0 = float(Hrec[jj, k]) * keep_f
                            wg = abs(Wrec[jj, k])
                        w = w0 + gh * (pre * post - post * post * w0) + gr * ep * float(epost[k])
                        cap = r_fast * (wg + c0 * b[ksc + k])
                        if w > cap:
                            w = cap
                        elif w < -cap:
                            w = -cap
                        dwk[k] += abs(w - w0)
                        l1f[k] += abs(w)
                        if is_in:
                            Hin[jj, k] = w
                        else:
                            Hrec[jj, k] = w
                # 시냅스 스케일링(Turrigiano 2008): 뉴런으로 드는 Σ|w_fast|가 예산(∝ ‖w_gen‖₂)을 넘었으면 그 뉴런의 빠른 겹을 그 스텝 안에서 한꺼번에 줄인다.
                # 시냅스마다의 위 끝만으로는 같은 쪽으로 쌓인 작은 변화의 합이 타고난 몫을 덮는 것을 못 막는다(시험 18 실측)
                over = False
                fk = np.ones(nh)
                for k in range(nh):
                    lim = bud_f * b[ksc + H + k]
                    if l1f[k] > lim:
                        fk[k] = lim / l1f[k]
                        l1f[k] = lim
                        over = True
                    dws += dwk[k] * fk[k]
                    fabs += l1f[k]
                if over:
                    for j in range(n_in + nh):
                        is_in = j < n_in
                        jj = j if is_in else j - n_in
                        for k in range(nh):
                            if fk[k] < 1.0:
                                if is_in:
                                    Hin[jj, k] *= fk[k]
                                else:
                                    Hrec[jj, k] *= fk[k]
                b[ks + CS_DW] = dws
                b[ks + CS_NLEARN] += 1.0
                b[ks + CS_FAST_ABS] = fabs
            # ---- 가지치기(깨어 있는 어린 시기): 쓰임의 느린 평균 → 때가 되면 낮은 것부터 자른다 ----
            if sw_pr and pr_frac > 0.0 and b[ks + CS_ROUND] < rounds:
                inv_tau = 1.0 / max(P[BQ_CTX_USE_TAU], 1.0)
                for j in range(n_in + nh):
                    is_in = j < n_in
                    off = j * H if is_in else rec0 + (j - n_in) * H
                    pre = abs(float(obs[j])) if is_in else abs(float(h[j - n_in]))
                    for k in range(nh):
                        u = b[ku + off + k]
                        if u >= 0.0:
                            b[ku + off + k] = u + (pre * abs(float(hnew[k])) - u) * inv_tau
                r = int(b[ks + CS_ROUND])
                if age >= pr_end * (r + 1) / rounds:
                    total = nh * (n_in + nh)
                    n_cut = int(pr_frac * prune_share(r, rounds, P[BQ_CTX_PR_RATIO]) * total + 0.5)
                    b[ks + CS_NPRUNED] += _prune_round(b, L, n_in, nh, H, n_cut, Hin, Hrec)
                    b[ks + CS_ROUND] = r + 1.0

    # ---- 활동 흔적 · 은닉 갱신 · 운동 제안(옛 커널과 같은 차례) ----
    for k in range(nh):
        epost[k] = lam * epost[k] + hnew[k]
    for j in range(n_in):
        epre_in[j] = lam * epre_in[j] + obs[j]
    for j in range(nh):
        epre_h[j] = lam * epre_h[j] + h[j]
    for k in range(nh):
        h[k] = hnew[k]
    for o in range(n_out):
        acc = bout[o]
        for k in range(nh):
            acc += Wout[o, k] * h[k]
        if ho_out > 0.0:
            sq = 0.0
            for k in range(nh):
                sq += float(Wout[o, k]) * float(Wout[o, k])
            if sq > ho_out * ho_out:
                acc *= ho_out / math.sqrt(sq)
        act[o] = math.tanh(acc)
    if sw_pr:
        return b[ks + CS_NPRUNED]
    return 0.0


@njit(cache=True, parallel=True)
def ctx_par(alive, n_hidden, obs, h, hnew, act, Win, Wrec, bh, Wout, bout, alpha, eta, mod, fatigue, asleep, Hin, Hrec, epre_in, epre_h, epost,
            age, syn_off, b2, b2g, L, P, lam, keep_old, sleep_forget_old, sleep_keep_old):
    """개체마다 ctx_agent. 병렬 커널이라 상태 묶음을 거치지 않고 배열을 직접 받는다(제 줄만 쓴다). syn_off = 유지비에서 빼는 시냅스 수(kernels.move가 읽는다)."""
    n = alive.shape[0]
    for i in prange(n):
        if not alive[i]:
            continue
        syn_off[i] = ctx_agent(b2[i], b2g[i], L, P, obs[i], h[i], hnew[i], act[i], int(n_hidden[i]), Win[i], Wrec[i], bh[i], Wout[i], bout[i],
                               alpha[i], float(eta[i]), float(mod[i]), float(fatigue[i]), asleep[i] > 0.0, Hin[i], Hrec[i], epre_in[i],
                               epre_h[i], epost[i], float(age[i]), lam, keep_old, sleep_forget_old, sleep_keep_old)


def fast_from_old(Hin, Hrec, alpha, alive) -> None:
    """세 겹을 켜는 순간(옛 세계에서 넘어오기 — 설계 10절): 옛 평생 몫은 Win + alpha × Hin으로 쓰였으므로 w_fast = alpha ⊙ Hin으로 옮긴다(넘어온 순간의 가중치가 같다)."""
    a = alpha[alive][:, None, :]
    Hin[alive] = Hin[alive] * a
    Hrec[alive] = Hrec[alive] * a


def fast_to_old(Hin, Hrec, alpha, alive) -> None:
    """세 겹을 끄는 순간: w_fast를 옛 꼴(alpha로 나눈 값 · ±1로 묶음)로 되돌린다. alpha가 0인 뉴런의 평생 몫은 옛 꼴로 적을 수 없어 0이 된다."""
    a = alpha[alive][:, None, :].astype(np.float64)
    ok = np.abs(a) > 1e-6
    safe = np.where(ok, a, 1.0)
    Hin[alive] = np.clip(np.where(ok, Hin[alive] / safe, 0.0), -1.0, 1.0)
    Hrec[alive] = np.clip(np.where(ok, Hrec[alive] / safe, 0.0), -1.0, 1.0)
