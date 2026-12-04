"""인간 재료 — 호르몬(hum-horm). 테스토스테론 · 돌봄 호르몬(옥시토신 · 프로락틴) · 스트레스 · 울음 · 신생아 반사 · 친족 단서.

원칙(사용자 결정): 호르몬은 뇌 신호와 몸의 사실까지만 준다. 행동 출력(뇌가 낸 명령)을 직접 고치는 새 길은 없다 — "지키기 · 곁에 머물기를 강하게"를 넣지 않는다.
신생아 반사만은 뇌 안의 타고난 충동이다(기저핵 문 문턱을 두려움 방향과 같은 길로 밀 뿐 · 다른 충동이 이길 수 있다 · 자라며 0이 된다).
human_enabled와 hum_horm_enabled 둘 다 켜져야 돈다. 꺼져 있으면 난수도 상태 변화도 없다(이 가지는 난수를 안 쓴다 — rng 70 ~ 74 미사용).

스텝 머리(감각 앞)에 step이 저장 칸에서 모든 것을 다시 셈한다(그 뒤 스텝 안에서 쌓이는 일 — 이김 · 아기와 닿음 · 젖 물림 — 은 저장 칸에 적히고 다음 머리가 읽는다):
- 저장 칸 쓰기: hm_T(테스토스테론 0 ~ 1) · hm_prl(프로락틴 0 ~ 1) · hm_win(읽고 0으로) · hm_imprint(낳아 준 개체의 서명 사본 — 태어난 뒤 IMPRINT_WINDOW스텝 안에 한 번).
  읽기: hm_win(stages.attack이 쓴다) · hm_inf · hm_suck · hm_birth(번식 가지가 쓴다) · hm_sick(환경 가지가 쓴다).
- 저장 안 하는 칸(스텝 머리에 다시 셈): s.hm_out(10) = [분비 반사 가산 항 다섯(도파민 · 세로토닌 · 노르아드레날린 · 옥시토신 · 코르티솔) · 돌봄 보상 · 어미 냄새 충동 cos · sin · 들은 울음 · 굶주림 각성(오렉신 — 앞 통로 문턱)]
  s.hm_sns(3) = [친족 단서 · 어미 냄새 방위 cos · sin × 가까움].
  읽는 곳: body.body_act(분비 반사 가산) · body.body_sense(뇌 입력 빈칸 BIN_GONAD · BIN_KIN · BIN_MOM_C · BIN_MOM_S) · brain2._fill_one(BI_CARE · BI_RFX_C · BI_RFX_S → nm_step의 아편계 터짐 · bg_step의 문 문턱).
- 울음은 옛 신호 채널(s.sig)에 max로 싣는다(스텝 머리에서 · 비용 없음 · 감출 수 없는 몸의 사실). after_think가 매 스텝 act에서 sig를 새로 쓰므로 저장된 sig에는 안 남는다.
- hum_p 칸 70 ~ 99(HU_HORM0 ~)만 쓴다.

한계(보고에도 적음): ① 어미 냄새 반사는 body_sig(서명)와 brain2가 켜져 있어야 뜻이 있다(서명이 없으면 각인이 0) ② 도파민 · 노르아드레날린 수치는 몸 2.0이 이미 다리 힘 · 치기 힘 이득(body_gain_*)에 쓴다 — 호르몬이 거기를 거쳐 힘에 간접으로 닿는다(새 길은 아님)
③ 표정(face)에 앓음을 실을 빈자리가 없어 앓음 표정은 안 넣었다.
"""
import math

import numpy as np
from numba import njit

from .config import NM_CORT, NM_OXT
from .human import HU_ADULT_AGE, HU_GRASP_K, HU_HORM0, years
from .kernels import P_E_MAX, P_E_REPRO, P_H, P_INV_CELL, P_W, Q_GH, Q_GW, _wdiff

# ---- hum_p 칸(호르몬 구간 70 ~ 99) ----
HU_HORM_ON = HU_HORM0
(HU_T_PUB, HU_T_PRE, HU_T_MALE, HU_T_FEM, HU_T_TAU, HU_T_WIN, HU_T_INF, HU_T_SICK, HU_T_CORT,
 HU_OXT_BIRTH, HU_OXT_SUCK, HU_OXT_INF, HU_PRL_UP, HU_PRL_TAU, HU_PRL_BIRTH, HU_REWARD, HU_CORT_IMM,
 HU_CRY_STEPS, HU_CRY_HUNGER, HU_CRY_CH, HU_CRY_NA, HU_GRASP_STEPS, HU_WEAN_STEPS, HU_RFX_GAIN, HU_SMELL_R,
 HU_SMELL_TOL, HU_KIN_REF, HU_HEAR_R) = range(HU_HORM0 + 1, HU_HORM0 + 29)
HU_OREXIN = HU_HORM0 + 29                  # 굶주림 각성(오렉신)이 앞 통로 문턱을 내리는 크기(호르몬 구간의 마지막 칸 99)
assert HU_GRASP_STEPS == HU_GRASP_K        # kernels의 안김(쥐기 반사 이음)이 human.HU_GRASP_K로 이 칸을 읽는다

IMPRINT_WINDOW = 3          # 태어난 뒤 이 스텝 안에 낳아 준 개체의 서명을 한 번 각인한다(부모가 곁에 없으면 못 한다)
# hm_out 칸 번호
HO_CARE, HO_RFX_C, HO_RFX_S, HO_HEARD, HO_ORX = 5, 6, 7, 8, 9


def pack(cfg, p) -> None:
    """hum_p의 호르몬 구간(70 ~ 98)을 채운다. 사람 년 값은 human.years로 스텝으로 옮긴다."""
    if not (cfg.human_enabled and cfg.hum_horm_enabled):
        return                                       # 꺼짐 = 구간이 모두 0(스위치 칸도 0)
    p[HU_HORM_ON] = 1.0
    p[HU_T_PUB] = years(cfg, cfg.hum_puberty_y)
    p[HU_T_PRE] = cfg.hum_T_pre
    p[HU_T_MALE] = cfg.hum_T_male
    p[HU_T_FEM] = cfg.hum_T_female
    p[HU_T_TAU] = max(years(cfg, cfg.hum_T_tau_y), 1.0)
    p[HU_T_WIN] = cfg.hum_T_win
    p[HU_T_INF] = cfg.hum_T_infant
    p[HU_T_SICK] = cfg.hum_T_sick
    p[HU_T_CORT] = cfg.hum_T_cort
    p[HU_OXT_BIRTH] = cfg.hum_oxt_birth
    p[HU_OXT_SUCK] = cfg.hum_oxt_suck
    p[HU_OXT_INF] = cfg.hum_oxt_infant
    p[HU_PRL_UP] = cfg.hum_prl_up
    p[HU_PRL_TAU] = max(years(cfg, cfg.hum_prl_tau_y), 1.0)
    p[HU_PRL_BIRTH] = cfg.hum_prl_birth
    p[HU_REWARD] = cfg.hum_care_reward
    p[HU_CORT_IMM] = cfg.hum_cort_immune
    p[HU_CRY_STEPS] = max(years(cfg, cfg.hum_cry_y), 1.0)
    p[HU_CRY_HUNGER] = cfg.hum_cry_hunger
    p[HU_CRY_CH] = float(cfg.hum_cry_ch)
    p[HU_CRY_NA] = cfg.hum_cry_na
    p[HU_GRASP_STEPS] = max(years(cfg, cfg.hum_reflex_y), 1.0)
    p[HU_WEAN_STEPS] = max(years(cfg, cfg.hum_wean_y), 1.0)
    p[HU_RFX_GAIN] = cfg.hum_reflex_gain
    p[HU_SMELL_R] = cfg.hum_smell_r
    p[HU_SMELL_TOL] = cfg.hum_smell_tol
    p[HU_KIN_REF] = cfg.hum_kin_ref
    p[HU_HEAR_R] = cfg.hear_range
    p[HU_OREXIN] = cfg.hum_orexin


# ======================= 값 함수(다른 가지가 읽는다) =======================
def slow_stress(s) -> np.ndarray:
    """개체마다 느린 스트레스 0 ~ 1(float64). 뇌 2.0이 있으면 뇌의 통증 · 허기 느린 적분(AX_STRESS), 없으면 코르티솔 수치(이미 천천히 오르내린다). 저장 칸 없음."""
    if s.b2.ndim == 2 and s.b2.shape[1] > 1:
        from .brain2 import AX_STRESS, K_NM_AUX
        col = int(s.b2_l[K_NM_AUX]) + AX_STRESS
        return np.clip(s.b2[:, col].astype(np.float64), 0.0, 1.0)
    return np.clip(s.nm[:, NM_CORT].astype(np.float64), 0.0, 1.0)


def immune_factor(s, hu) -> np.ndarray:
    """면역 인자 = 1 − hum_cort_immune × 느린 스트레스(개체마다 · 1이 온전). 환경 가지(질병)가 읽는다 — 오래 높은 코르티솔이 면역을 낮춘다(Dickerson & Kemeny 2004 [2차])."""
    return 1.0 - hu[HU_CORT_IMM] * slow_stress(s)


def reflex_gain(age, steps) -> np.ndarray:
    """반사 이득 r(나이) = 곧게 줄어 steps스텝에 0(0 ~ 1). age는 스칼라 · 배열 모두 된다."""
    return np.clip(1.0 - np.asarray(age, dtype=np.float64) / steps, 0.0, 1.0)


def grasp_reflex(age, hu):
    """손 쥐기 반사의 이득 r(나이)(0 ~ 1) — 쥐기가 떨어짐을 늦추는 정도. 번식 가지의 안김(든 쪽이 놓아도 아기가 붙어 있는 몫)이 합칠 때 이 값을 읽는다.
    이음(합침 때 이음): kernels._grasp_holds가 같은 식 r = 1 − 나이 ÷ 반사 스텝으로 "놓여도 이번 스텝은 붙어 있을 확률"을 낸다(든 쪽이 놓을 때 · 든 쪽이 크게 다쳤을 때)."""
    return reflex_gain(age, hu[HU_GRASP_STEPS])


def cry_level(s, hu, fp) -> np.ndarray:
    """울음 세기(개체마다 float64 0 ~ 1). 나이 < hum_cry_y인 개체의 허기(에너지가 e_max × hum_cry_hunger 아래일수록) · 통증 가운데 큰 쪽 × 나이에 곧게 줄어 3년에 0."""
    age = s.age.astype(np.float64)
    thr = hu[HU_CRY_HUNGER] * fp[P_E_MAX]
    hung = np.clip((thr - s.energy) / thr, 0.0, 1.0)
    lvl = np.maximum(hung, s.pain.astype(np.float64)) * reflex_gain(age, hu[HU_CRY_STEPS])
    return np.where(s.alive, lvl, 0.0)


# ======================= 이웃 훑기(들은 울음 · 친족 단서 · 어미 냄새) =======================
@njit(cache=True)
def _nb_scan(alive, x, y, heading, bsig, imprint, imp_ok, cry, hear_r, smell_r, tol, kin_ref, inv_cell, gw, gh, w, h,
             a_start, a_items, out):
    """산 개체마다 이웃을 한 번 훑어 out(n, 4)에 쓴다: [0] 들은 울음 Σ 울음 × (1 − 거리 ÷ 듣기 거리) · [1] 가장 가까운 개체(냄새 거리 안)와 서명 닮음 clip(1 − 서명 거리 ÷ kin_ref) ·
    [2] [3] 각인한 서명과 tol 이내로 닮은 이웃(가장 닮은 쪽 · 동률이면 가까운 쪽)의 방위 cos · sin(제 몸 기준 · 왼쪽이 +) × (1 − 거리 ÷ 냄새 거리). 읽기만 한다 · 난수 없음.
    상태 묶음을 거치지 않고 배열을 직접 받는다."""
    n = x.shape[0]
    rmax = max(hear_r, smell_r)
    r2max = rmax * rmax
    reach = int(math.ceil(rmax * inv_cell))
    for i in range(n):
        out[i, 0] = 0.0
        out[i, 1] = 0.0
        out[i, 2] = 0.0
        out[i, 3] = 0.0
        if not alive[i]:
            continue
        xi = x[i]
        yi = y[i]
        ch = math.cos(heading[i])
        sh = math.sin(heading[i])
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        heard = 0.0
        near = -1
        near_d2 = smell_r * smell_r
        mom_sd = 1.0e30
        mom_d2 = 1.0e30
        mom_dx = 0.0
        mom_dy = 0.0
        mom = False
        for oy in range(-reach, reach + 1):
            yy = (cy + oy) % gh
            for ox in range(-reach, reach + 1):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(a_start[c], a_start[c + 1]):
                    j = a_items[p]
                    if j == i:
                        continue
                    ddx = _wdiff(x[j] - xi, w)
                    ddy = _wdiff(y[j] - yi, h)
                    d2 = ddx * ddx + ddy * ddy
                    if d2 > r2max:
                        continue
                    d = math.sqrt(d2)
                    if cry[j] > 0.0 and d <= hear_r:
                        heard += cry[j] * (1.0 - d / hear_r)
                    if d <= smell_r:
                        if d2 < near_d2:
                            near_d2 = d2
                            near = j
                        if imp_ok[i]:
                            sd = 0.0
                            for q in range(8):
                                t = float(bsig[j, q]) - float(imprint[i, q])
                                sd += t * t
                            sd = math.sqrt(sd)
                            if sd <= tol and (sd < mom_sd or (sd == mom_sd and d2 < mom_d2)):
                                mom_sd = sd
                                mom_d2 = d2
                                mom_dx = ddx
                                mom_dy = ddy
                                mom = True
        out[i, 0] = heard
        if near >= 0:
            sd = 0.0
            for q in range(8):
                t = float(bsig[near, q]) - float(bsig[i, q])
                sd += t * t
            k = 1.0 - math.sqrt(sd) / kin_ref
            if k < 0.0:
                k = 0.0
            out[i, 1] = k
        if mom:
            d = math.sqrt(mom_d2)
            if d > 1e-9:
                wgt = 1.0 - d / smell_r
                if wgt < 0.0:
                    wgt = 0.0
                out[i, 2] = (mom_dx * ch + mom_dy * sh) / d * wgt
                out[i, 3] = (-mom_dx * sh + mom_dy * ch) / d * wgt


# ======================= 스텝 머리 =======================
def _imprint(s) -> None:
    """태어난 지 IMPRINT_WINDOW스텝 안의 개체가 낳아 준 개체(s.parent)의 서명 bsig를 hm_imprint에 한 번 베낀다(부모가 산 칸에 있을 때만 · 이미 있으면 안 한다)."""
    al = s.alive
    imp = s.hm_imprint
    need = al & (s.age <= IMPRINT_WINDOW) & (s.parent >= 0) & ~((imp != 0.0).any(axis=1))
    if not need.any():
        return
    idx = np.flatnonzero(need)
    live = np.flatnonzero(al)
    order = live[np.argsort(s.ids[live], kind="stable")]
    sorted_ids = s.ids[order]
    par = s.parent[idx]
    pos = np.minimum(np.searchsorted(sorted_ids, par), len(order) - 1)
    ok = sorted_ids[pos] == par
    if ok.any():
        imp[idx[ok]] = s.bsig[order[pos[ok]]]


def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(감각 앞) 호르몬 단계. 순서: human_env.step → human_horm.step → human_body.step. 켜져 있을 때만 일한다."""
    if hu[HU_HORM_ON] == 0.0:
        return
    al = s.alive
    if not al.any():
        return
    n = al.shape[0]
    f64 = np.float64
    age = s.age.astype(f64)

    _imprint(s)

    # ---- J. 테스토스테론: 바탕 수치(나이 · 성) × 느린 오르내림. 저장 칸 hm_T가 느린 평균이다(hum_T_tau_y) ----
    inf = np.clip(s.hm_inf.astype(f64), 0.0, 1.0)
    suck = np.clip(s.hm_suck.astype(f64), 0.0, 1.0)
    sick = np.clip(s.hm_sick.astype(f64), 0.0, 1.0)
    stress = slow_stress(s)
    adult_t = np.where(s.sex == 2, hu[HU_T_MALE], hu[HU_T_FEM])
    base = np.where(age >= hu[HU_T_PUB], adult_t, hu[HU_T_PRE])
    tgt = base * (1.0 - hu[HU_T_INF] * inf) * (1.0 - hu[HU_T_SICK] * sick) * (1.0 - hu[HU_T_CORT] * stress)
    tt = s.hm_T.astype(f64)
    tt = np.where(tt == 0.0, tgt, tt)                                  # 처음 · 새로 태어난 개체는 바탕 수치에서 시작
    tt = tt * (1.0 + hu[HU_T_WIN] * s.hm_win.astype(f64))              # 이김 + / 짐 − 직후 잠깐(바탕으로 다시 다가간다)
    tt = np.clip(tt + (tgt - tt) / hu[HU_T_TAU], 0.0, 1.0)
    s.hm_T[al] = tt[al].astype(np.float32)
    s.hm_win[al] = 0.0

    # ---- K. 프로락틴(어른만): 젖 물림으로 오르고 시간 상수로 내린다. 출산 때 바닥값 ----
    adult = age >= hu[HU_ADULT_AGE]
    prl = s.hm_prl.astype(f64)
    prl = prl + hu[HU_PRL_UP] * suck * (1.0 - prl) - prl / hu[HU_PRL_TAU]
    birth = s.hm_birth.astype(f64) > 0.0
    prl = np.where(birth, np.maximum(prl, hu[HU_PRL_BIRTH]), prl)
    prl = np.where(adult, np.clip(prl, 0.0, 1.0), 0.0)
    s.hm_prl[al] = prl[al].astype(np.float32)

    # ---- 울음: 옛 신호 채널에 max로 싣는다(감출 수 없는 몸의 사실 · 비용 없음) ----
    lvl = cry_level(s, hu, fp)
    ch = int(hu[HU_CRY_CH])
    m = al & (lvl > 0.0)
    if m.any():
        s.sig[m, ch] = np.maximum(s.sig[m, ch], lvl[m].astype(np.float32))

    # ---- 이웃 훑기: 들은 울음 · 친족 단서 · 어미 냄새 ----
    rfx = reflex_gain(age, hu[HU_WEAN_STEPS])
    imp_ok = al & (s.hm_imprint != 0.0).any(axis=1)                   # 각인한 개체는 평생 어미 서명의 방위를 감각한다(충동 이득만 나이에 줄어든다)
    nb = np.zeros((n, 4), dtype=f64)
    _nb_scan(s.alive, s.x, s.y, s.heading, s.bsig, s.hm_imprint, imp_ok, lvl, hu[HU_HEAR_R], hu[HU_SMELL_R], hu[HU_SMELL_TOL],
             hu[HU_KIN_REF], fp[P_INV_CELL], int(ip[Q_GW]), int(ip[Q_GH]), fp[P_W], fp[P_H], s.a_start, s.a_items, nb)

    # ---- 분비 반사 가산 항(몸 2.0 body_act가 tanh 안에서 더한다) · 돌봄 보상 · 어미 냄새 충동 ----
    oxt = s.nm[:, NM_OXT].astype(f64)
    contact = np.maximum(inf, suck)
    care = hu[HU_REWARD] * (oxt + prl) * contact                        # 보상 신호(뇌 신호까지만)
    buf = np.zeros((n, 10), dtype=f64)
    buf[:, 0] = care                                                    # 도파민
    buf[:, 2] = hu[HU_CRY_NA] * np.minimum(nb[:, 0], 1.0)               # 노르아드레날린(울음을 들음 — 각성)
    buf[:, 3] = hu[HU_OXT_BIRTH] * birth + hu[HU_OXT_SUCK] * suck + hu[HU_OXT_INF] * inf     # 옥시토신(출산 · 젖 물림 · 아기와 닿음)
    buf[:, HO_CARE] = care                                              # 아편계 터짐 항(brain2.BI_CARE)
    gain = rfx * hu[HU_RFX_GAIN]
    buf[:, HO_RFX_C] = gain * nb[:, 2]                                  # 어미 냄새 쪽 돌기: 문 문턱을 미는 크기(brain2.BI_RFX_C · BI_RFX_S)
    buf[:, HO_RFX_S] = gain * nb[:, 3]
    buf[:, HO_HEARD] = nb[:, 0]
    if hu[HU_OREXIN] > 0.0:                                             # 굶주림 각성(오렉신 세포 → 중뇌 걷기 중추): 에너지가 설정점(e_repro — 뇌의 충동 D와 같은 자리) 아래로 내려간 몫 × 이득 · 자는 동안 0(오렉신 세포는 잠에 조용하다)
        hung = np.clip(1.0 - s.energy.astype(f64) / fp[P_E_REPRO], 0.0, 1.0)
        buf[:, HO_ORX] = hu[HU_OREXIN] * hung * (s.asleep <= 0.0)
    s.hm_out[al] = buf[al]
    sns = np.zeros((n, 3), dtype=f64)
    sns[:, 0] = nb[:, 1]                                                # 친족 단서(서명 닮음)
    sns[:, 1] = nb[:, 2]                                                # 어미 냄새 방위(감각 — 나이에 안 줄어든다)
    sns[:, 2] = nb[:, 3]
    s.hm_sns[al] = sns[al]


def stats(s, hu, fp) -> dict:
    """통계(World.summary): hm_T_f · hm_T_m(암 · 수 평균 — 그 성이 있을 때만) · hm_prl_mean(어른) · oxt_mean(옥시토신 수치 평균) · cry_n(우는 개체 수)."""
    a = s.alive
    out = {}
    for nm_, code in (("f", 1), ("m", 2)):
        g = a & (s.sex == code)
        if g.any():
            out["hm_T_" + nm_] = float(s.hm_T[g].mean())
    ad = a & (s.age >= hu[HU_ADULT_AGE])
    if ad.any():
        out["hm_prl_mean"] = float(s.hm_prl[ad].mean())
    if a.any():
        out["oxt_mean"] = float(s.nm[a, NM_OXT].mean())
        out["cry_n"] = int((cry_level(s, hu, fp)[a] > 0.0).sum())
    return out
