"""인간 재료 — 몸(hum-body). 자람(몸 크기) · 사춘기 · 폐경 · 노화 · 근육량 · 부상. 설계 runs/wk/plan-human.md 표 B · C · D · E · H.

원칙: 사람 몸의 사실만 넣는다. 뇌가 낸 행동 출력을 고치거나 미는 장치는 없다. 이 파일이 세계에 닿는 길은 뼈대의 곱 칸 넷(hm_met · hm_spd · hm_frc · hm_brn),
번식 가능 여부(fertility), 에너지 저장 상한(hm_cap), 뇌 입력 빈칸 BIN_INJURY, 그리고 직접 사망 스위치(hum_sen_h0 > 0)뿐이다.

한 스텝에 두 번 불린다(둘 다 human_enabled일 때만 · 장치마다 하위 스위치가 꺼져 있으면 아무것도 안 한다 · 난수도 안 뽑는다).
  step(t, s, hu, fp, ip)   스텝 머리(감각 앞): 저장 칸(hm_musc · hm_wound)에서 곱 칸에 제 몫을 곱해 넣는다 — 곱 칸은 reset_mults가 매 머리에서 1로 되돌리므로 여기서만 곱한다.
  tail(t, s, hu, fp, ip)   스텝 끝(process_deaths 앞): 이번 스텝에 일어난 일(맞음 · 근육 쓰임)을 저장 칸 hm_wound · hm_scar · hm_musc에 쌓는다.
                           act · hit_t는 저장하지 않는 칸이라, 다음 머리에서 읽으면 이어 돌린 결과가 끊지 않은 결과와 달라진다 → 끝에서 저장 칸으로 옮겨 둔다.
  sense(s)                 body_sense 바로 뒤: 몸 2.0 입력 블록의 빈칸 BIN_INJURY에 hm_wound를 싣는다(배치는 그대로).
  fertility(age, sex, hu) · senescence(age, hu) · body_size(age, hu)   다른 가지가 쓰는 작은 함수(njit · 파이썬에서도 부를 수 있다).

설정 칸은 hum_p의 몸 구간 10 ~ 39. 나이는 사람 나이(년)로 두고 hum_p의 해당 스텝 수 환산(HU_SPY = max_age ÷ 85)으로 스텝에 옮긴다(작은 시험 세계에서도 비율이 맞게).
하위 스위치 여섯은 한 칸(HU_SW)의 비트다(구간이 30칸뿐이라 설정 24칸 + 스위치 한 칸 + 해 환산 한 칸 + 노화 곡선 4칸으로 맞췄다).

이음(합칠 때 엔진 세션):
  # 이음: hm_T는 호르몬 가지가 채운다(없으면 0 = 암수 같음). hm_sick은 환경 가지가 채운다(없으면 0 = 안 앓음).
  # 이음: 환경 가지는 면역에 senescence(age, hu)를 쓴다. 번식 가지는 수유 무월경과 fertility()를 곱으로 쓴다(process_births의 번식력 자리).
  # 이음: 번식 가지의 안김이 든 아기가 맞아 hm_wound가 크게 오르면 떨어뜨린다(hm_wound > 임계는 번식 가지 몫).
"""
import numpy as np
from numba import njit

from . import human
from .config import ACT_ATTACK, ACT_THRUST, BIN_INJURY, M_LEG_BACK, M_LEG_FWD, M_STRIKE
from .rng import S_HUM_BODY_SPARE_1, S_HUM_BODY_SPARE_2, S_HUM_FERT, S_HUM_SEN, u01   # noqa: F401 (예비 이름은 번호를 채우려고 불러 둠)

# ---- hum_p 몸 구간(10 ~ 39) 칸 번호 ----
_B = human.HU_BODY0
(HU_SW, HU_SPY, HU_M0, HU_ADULT_Y, HU_MET_EXP, HU_BRN_NEWBORN, HU_BRN_PEAK_Y, HU_BRN_PEAK, HU_STORE_FLOOR,
 HU_PUB_Y, HU_DECL_Y, HU_MENO_Y, HU_SEN_START_Y, HU_SEN_RATE, HU_SEN_H0,
 HU_MUSC_LO, HU_MUSC_USE, HU_MUSC_T, HU_MUSC_T_HALF, HU_MUSC_TAU_Y, HU_MUSC_STARVE, HU_MUSC_COST,
 HU_WOUND_GAIN, HU_WOUND_HEAL_Y, HU_WOUND_SPD, HU_WOUND_MET,
 HU_SEN_LATE_Y, HU_SEN_RATE_LATE, HU_SEN_FLOOR, HU_SEN_DOUBLING_Y) = range(_B, _B + 30)
assert _B + 30 == human.HU_BODY_END
HU_SUBFEC_Y, HU_SUBFEC_LO = human.HU_BODY2_0, human.HU_BODY2_0 + 1      # 몸 덧구간(160 ~ 169): 사춘기 불임기
HU_VOICE_SIZE = human.HU_BODY2_0 + 2      # 소리 값(신호 · 말)도 몸 크기를 따른다(hum_voice_size · 0 = 옛)
HU_PATH_SIZE = human.HU_BODY2_0 + 4       # 닦인 길의 환급도 몸 크기를 따른다(hum_path_size · 0 = 옛)
HU_SICK_SIZE = human.HU_BODY2_0 + 3       # 병의 굶주림을 몸 크기 기준으로(hum_sick_size · 0 = 옛)
# 하위 스위치 비트(HU_SW)
SW_GROWTH, SW_STORE, SW_FERT, SW_SEN, SW_MUSC, SW_WOUND = 1, 2, 4, 8, 16, 32

# 굳힌 값(설정 칸으로 안 뺀 것 · 임시)
MUSC_STARVE_F = 0.7        # 굶을 때 근육 목표 배율(명세)
WOUND_FRC = 0.5            # 상처가 힘을 줄이는 몫(명세: hm_frc *= 1 − 0.5 × hm_wound)
WOUND_BIG = 0.5            # 한 번에 이만큼 넘게 쌓이면 큰 상처
WOUND_SCAR = 0.1           # 큰 상처의 이 몫은 안 낫는다(hm_scar · 명세)
MUSC_U_REF = 1.0           # 쓰임 u의 상한

# 세계 배열 hm_btot(저장 안 하는 누계 · float64): 통계용
BT_SEN_KILL, BT_WOUND_GAIN, N_BTOT = 0, 1, 4


def pack(cfg, p) -> None:
    """hum_p의 몸 구간(10 ~ 39)을 채운다."""
    sw = 0
    if cfg.hum_growth:
        sw |= SW_GROWTH
        if cfg.hum_growth_store:
            sw |= SW_STORE
    if cfg.hum_fertile:
        sw |= SW_FERT
    if cfg.hum_senesce:
        sw |= SW_SEN
    if cfg.hum_muscle:
        sw |= SW_MUSC
    if cfg.hum_wound:
        sw |= SW_WOUND
    p[HU_SW] = float(sw)
    p[HU_SPY] = cfg.max_age / human.LIFE_YEARS
    p[HU_M0], p[HU_ADULT_Y], p[HU_MET_EXP] = cfg.hum_m0, cfg.hum_adult_y, cfg.hum_met_exp
    p[HU_BRN_NEWBORN], p[HU_BRN_PEAK_Y], p[HU_BRN_PEAK] = cfg.hum_brn_newborn, cfg.hum_brn_peak_y, cfg.hum_brn_peak
    p[HU_STORE_FLOOR] = cfg.hum_store_floor
    p[HU_PUB_Y], p[HU_DECL_Y], p[HU_MENO_Y] = cfg.hum_puberty_y, cfg.hum_fert_decline_y, cfg.hum_menopause_y
    p[HU_SUBFEC_Y], p[HU_SUBFEC_LO] = cfg.hum_subfec_y, cfg.hum_subfec_lo
    p[HU_VOICE_SIZE] = float(bool(cfg.hum_voice_size))
    p[HU_SICK_SIZE] = float(bool(cfg.hum_sick_size))
    p[HU_PATH_SIZE] = float(bool(cfg.hum_path_size))
    p[HU_SEN_START_Y], p[HU_SEN_RATE], p[HU_SEN_H0] = cfg.hum_sen_start_y, cfg.hum_sen_rate, cfg.hum_sen_h0
    p[HU_SEN_LATE_Y], p[HU_SEN_RATE_LATE], p[HU_SEN_FLOOR] = cfg.hum_sen_late_y, cfg.hum_sen_rate_late, cfg.hum_sen_floor
    p[HU_SEN_DOUBLING_Y] = cfg.hum_sen_doubling_y
    p[HU_MUSC_LO], p[HU_MUSC_USE], p[HU_MUSC_T] = cfg.hum_musc_lo, cfg.hum_musc_use, cfg.hum_musc_T
    p[HU_MUSC_T_HALF], p[HU_MUSC_TAU_Y] = cfg.hum_musc_T_half, cfg.hum_musc_tau_y
    p[HU_MUSC_STARVE], p[HU_MUSC_COST] = cfg.hum_musc_starve, cfg.hum_musc_cost
    p[HU_WOUND_GAIN], p[HU_WOUND_HEAL_Y] = cfg.hum_wound_gain, cfg.hum_wound_heal_y
    p[HU_WOUND_SPD], p[HU_WOUND_MET] = cfg.hum_wound_spd, cfg.hum_wound_met
    p[human.HU_WALK_EXP] = cfg.hum_walk_exp       # 뼈대 예비 칸(몸 구간 10 ~ 39가 꽉 참)


# ---- 순수 함수(njit · 다른 가지와 커널이 불러 쓴다) ----
@njit(cache=True, inline="always")
def _on(hu, bit):
    return hu[human.HU_ON] != 0.0 and (int(hu[HU_SW]) & bit) != 0


@njit(cache=True)
def body_size(age, hu):
    """몸 크기 m(나이): hum_m0 → hum_adult_y년에 1.0까지 곧게(어른 = 1). 상태 칸 없이 나이에서 바로 셈한다."""
    a = hu[HU_ADULT_Y] * hu[HU_SPY]
    f = age / a
    if f > 1.0:
        f = 1.0
    return hu[HU_M0] + (1.0 - hu[HU_M0]) * f


_HU_ON = human.HU_ON


@njit(cache=True)
def size_mult(age, hu):
    """몸 크기 곱(자람 hum_growth가 꺼져 있으면 1.0). 이동 · 턱 · 쥐기 값이 읽는다 — 움직이는 몸이 작으면 값도 작다. 근육 · 노화 · 상처(힘 곱의 나머지 몫)는 안 넣는다:
    늙거나 다친 몸의 걷는 값은 줄지 않는다(오히려 는다)."""
    if hu[_HU_ON] == 0.0 or (int(hu[HU_SW]) & SW_GROWTH) == 0:      # human_enabled가 꺼져 있으면 하위 스위치는 아무 일도 안 한다
        return 1.0
    return body_size(age, hu)


@njit(cache=True)
def path_mult(age, hu):
    """닦인 길 환급 곱: hum_path_size가 켜지면 이동 값과 같은 몸 크기를 곱한다(안 곱하면 작은 몸은 낸 값보다 더 돌려받는다). 꺼져 있으면 1.0."""
    if hu[HU_PATH_SIZE] == 0.0:
        return 1.0
    return size_mult(age, hu)


@njit(cache=True)
def voice_mult(age, hu):
    """소리 값(신호 · 말) 곱: hum_voice_size가 켜지면 몸 크기를 따른다(이동 · 턱 · 쥐기 값과 같은 규칙). 꺼져 있으면 1.0."""
    if hu[HU_VOICE_SIZE] == 0.0:
        return 1.0
    return size_mult(age, hu)


@njit(cache=True)
def sick_ref(age, hu, e_ref):
    """병의 굶주림을 재는 분모. hum_sick_size가 꺼져 있으면 e_ref 그대로(어른 기준). 켜지면 몸 크기만큼 — 저장 상한(hm_cap)과 같은 max(몸 크기, hum_store_floor)."""
    if hu[HU_SICK_SIZE] == 0.0:
        return e_ref
    m = size_mult(age, hu)
    floor = hu[HU_STORE_FLOOR]
    return e_ref * (m if m > floor else floor)


@njit(cache=True)
def brain_curve(age, hu):
    """뇌 값의 나이 곡선 g(나이): 갓난 hum_brn_newborn → hum_brn_peak_y년에 hum_brn_peak → hum_adult_y에 1.0(곧은 두 토막)."""
    y = age / hu[HU_SPY]
    py = hu[HU_BRN_PEAK_Y]
    ay = hu[HU_ADULT_Y]
    if y >= ay:
        return 1.0
    if y < py:
        return hu[HU_BRN_NEWBORN] + (hu[HU_BRN_PEAK] - hu[HU_BRN_NEWBORN]) * y / py
    return hu[HU_BRN_PEAK] + (1.0 - hu[HU_BRN_PEAK]) * (y - py) / (ay - py)


@njit(cache=True)
def senescence(age, hu):
    """몸의 쇠퇴 곱 sen(나이): 1(hum_sen_start_y까지) → 10년마다 hum_sen_rate씩 줄고 hum_sen_late_y 뒤는 10년마다 hum_sen_rate_late씩, 바닥 hum_sen_floor.
    노화 스위치(또는 human_enabled)가 꺼져 있으면 1.0. 환경 가지가 면역에 쓰도록 낸다."""
    if not _on(hu, SW_SEN):
        return 1.0
    y = age / hu[HU_SPY]
    y0 = hu[HU_SEN_START_Y]
    if y <= y0:
        return 1.0
    y1 = hu[HU_SEN_LATE_Y]
    if y <= y1:
        v = 1.0 - hu[HU_SEN_RATE] * (y - y0) / 10.0
    else:
        v = 1.0 - hu[HU_SEN_RATE] * (y1 - y0) / 10.0 - hu[HU_SEN_RATE_LATE] * (y - y1) / 10.0
    if v < hu[HU_SEN_FLOOR]:
        v = hu[HU_SEN_FLOOR]
    return v


@njit(cache=True)
def weaken_by_age(alive, age, hu, weak):
    """이음(환경 가지의 전염): 받는 쪽 약함 weak에 (2 − sen(나이))를 곱한다 — 늙어 몸이 쇠하면 옮기 쉽다(sen 0.75 → × 1.25 · 바닥 0.2 → × 1.8).
    노화 스위치가 꺼져 있으면 sen = 1이라 아무것도 안 바뀐다."""
    for i in range(alive.shape[0]):
        if alive[i]:
            weak[i] *= 2.0 - senescence(age[i], hu)


@njit(cache=True)
def fertility(age, sex, hu):
    """번식력(0 ~ 1). 암컷(sex 1 · 무성 0): 사춘기 앞 0 → 사춘기 ~ hum_fert_decline_y년 1(hum_subfec_y > 0이면 사춘기 뒤 그 기간에 hum_subfec_lo → 1로 곧게 오름 — 사춘기 불임기) → 곧게 줄어 hum_menopause_y년 0. 수컷(sex 2): 사춘기부터 평생 1.
    번식 창 스위치(또는 human_enabled)가 꺼져 있으면 1.0(옛 동작). 확률로 쓴다: 번식 조건이 맞은 스텝에 번식력의 확률로만 임신 · 출생(난수 S_HUM_FERT)."""
    if not _on(hu, SW_FERT):
        return 1.0
    y = age / hu[HU_SPY]
    if y < hu[HU_PUB_Y]:
        return 0.0
    if sex == 2:
        return 1.0
    f = 1.0
    r = hu[HU_SUBFEC_Y]
    if r > 0.0:                         # 사춘기 불임기: 초경 뒤 r년에 걸쳐 lo → 1(곧게)
        t = (y - hu[HU_PUB_Y]) / r
        if t < 1.0:
            lo = hu[HU_SUBFEC_LO]
            f = lo + (1.0 - lo) * t
    d = hu[HU_DECL_Y]
    m = hu[HU_MENO_Y]
    if y < d:
        return f
    if y >= m:
        return 0.0
    return f * (m - y) / (m - d)


@njit(cache=True)
def _sat(T, k):
    return T * (1.0 + k) / (T + k)


# ---- 스텝 머리 ----
@njit(cache=True)
def _head(alive, age, hm_met, hm_spd, hm_frc, hm_brn, hm_cap, hm_musc, hm_wound, hu):
    sw = int(hu[HU_SW])
    growth = (sw & SW_GROWTH) != 0
    store = (sw & SW_STORE) != 0
    sen = (sw & SW_SEN) != 0
    musc = (sw & SW_MUSC) != 0
    wound = (sw & SW_WOUND) != 0
    exp = hu[HU_MET_EXP]
    cost = hu[HU_MUSC_COST]
    w_spd = hu[HU_WOUND_SPD]
    w_met = hu[HU_WOUND_MET]
    floor = hu[HU_STORE_FLOOR]
    for i in range(alive.shape[0]):
        if not alive[i]:
            continue
        a = age[i]
        if growth:
            m = body_size(a, hu)
            hm_met[i] *= m ** exp
            hm_frc[i] *= m
            hm_brn[i] *= brain_curve(a, hu)
            if store:
                hm_cap[i] = m if m > floor else floor
        if sen:
            hm_frc[i] *= senescence(a, hu)
        if musc:
            if hm_musc[i] == 0.0:
                hm_musc[i] = 1.0           # 아직 안 정함 → 처음 볼 때 어른 평균
            mu = float(hm_musc[i])
            hm_met[i] *= 1.0 + cost * (mu - 1.0)
            hm_frc[i] *= mu
        if wound:
            wd = float(hm_wound[i])
            hm_spd[i] *= 1.0 - w_spd * wd
            hm_frc[i] *= 1.0 - WOUND_FRC * wd
            hm_met[i] *= 1.0 + w_met * wd


def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(감각 앞) 몸 단계. 하위 스위치가 모두 꺼져 있으면 아무것도 안 한다."""
    sw = int(hu[HU_SW])
    if sw == 0:
        return
    if (sw & SW_GROWTH) and not (sw & SW_STORE):
        s.hm_cap[:] = 1.0                    # 저장 상한을 껐으면 되돌린다(갈래에서 끈 경우)
    _head(s.alive, s.age, s.hm_met, s.hm_spd, s.hm_frc, s.hm_brn, s.hm_cap, s.hm_musc, s.hm_wound, hu)


# ---- 스텝 끝 ----
@njit(cache=True)
def _tail(t, alive, age, energy, hm_musc, hm_wound, hm_scar, hm_T, hm_sick, nut_def, hit_t, hit_amt, act, musc_a, ids,
          hu, e_max, use_musc_a, seed, max_age, btot, n_leg_a, n_leg_b, n_strike, a_thrust, a_attack):
    sw = int(hu[HU_SW])
    musc = (sw & SW_MUSC) != 0
    wound = (sw & SW_WOUND) != 0
    sen = (sw & SW_SEN) != 0
    spy = hu[HU_SPY]
    h0 = hu[HU_SEN_H0]
    tau = hu[HU_MUSC_TAU_Y] * spy
    if tau < 1.0:
        tau = 1.0
    heal = 1.0 / (hu[HU_WOUND_HEAL_Y] * spy)
    starve_e = hu[HU_MUSC_STARVE] * e_max
    for i in range(alive.shape[0]):
        if not alive[i]:
            continue
        a = age[i]
        if musc:
            # 쓰임 u: 몸 2.0이면 다리 · 치기 근육이 일하는 몫 평균, 아니면 |추력| + 치기 출력(0 ~ 1)
            if use_musc_a:
                u = (musc_a[i, n_leg_a] + musc_a[i, n_leg_b] + musc_a[i, n_strike]) / 3.0
            else:
                thr = act[i, a_thrust]
                if thr < 0.0:
                    thr = -thr
                atk = act[i, a_attack]
                if atk < 0.0:
                    atk = 0.0
                u = 0.5 * (thr + atk)
            if u > MUSC_U_REF:
                u = MUSC_U_REF
            elif u < 0.0:
                u = 0.0
            target = (hu[HU_MUSC_LO] + hu[HU_MUSC_USE] * u) * (1.0 + hu[HU_MUSC_T] * _sat(float(hm_T[i]), hu[HU_MUSC_T_HALF]))
            if energy[i] < starve_e:
                target *= MUSC_STARVE_F
            mu = float(hm_musc[i])
            if mu == 0.0:
                mu = 1.0
            hm_musc[i] = mu + (target - mu) / tau
        if wound:
            wd = float(hm_wound[i])
            sc = float(hm_scar[i])
            if hit_t[i] == t:
                gain = hu[HU_WOUND_GAIN] * hit_amt[i] / e_max
                if gain > 1.0:
                    gain = 1.0
                if gain > 0.0:
                    btot[BT_WOUND_GAIN] += gain
                    if gain > WOUND_BIG:
                        sc += WOUND_SCAR * gain          # 큰 상처의 일부는 낫지 않는다
                        if sc > 1.0:
                            sc = 1.0
                    wd += gain
                    if wd > 1.0:
                        wd = 1.0
            rate = heal
            if sen:
                rate *= senescence(a, hu)                 # 늙으면 상처가 더디 낫는다
            if hm_sick[i] > 0.5 or energy[i] < starve_e:
                rate *= 0.5                               # 앓거나 굶는 동안은 낫는 속도 절반
            if nut_def.shape[0] > 0:
                rate *= 1.0 - nut_def[i]                  # 이음(환경 I): 영양소가 모자랄수록 더디 낫고 바닥나면 멈춘다(괴혈병에서 상처가 안 아묾)
            wd -= rate
            if wd < sc:
                wd = sc
            hm_wound[i] = wd
            hm_scar[i] = sc
        if h0 > 0.0:
            # 직접 사망 위험(기본 꺼짐): 이번 스텝 끝에 늙어 죽음 문턱으로 보낸다(process_deaths가 사체 · 기록을 그대로 처리)
            h = h0 * 2.0 ** ((a / spy - hu[HU_SEN_START_Y]) / hu[HU_SEN_DOUBLING_Y])
            if h > 1.0:
                h = 1.0
            if u01(seed, S_HUM_SEN, t, ids[i]) < h:
                age[i] = max_age
                btot[BT_SEN_KILL] += 1.0


_NO_DEF = np.zeros(0, dtype=np.float64)        # 영양소 장치가 꺼진 세계: 길이 0 = 상처 낫기에 영양을 안 본다


def tail(t, s, hu, fp, ip) -> None:
    """스텝 끝(process_deaths 앞): 일어난 일을 저장 칸에 쌓는다. 근육 · 상처 · 직접 사망 스위치가 모두 꺼져 있으면 아무것도 안 한다."""
    sw = int(hu[HU_SW])
    if not (sw & (SW_MUSC | SW_WOUND)) and hu[HU_SEN_H0] <= 0.0:
        return
    from . import body as bd                       # 지연 import(body.py가 kernels를 불러온다)
    from . import kernels as k
    bp = s.body_p
    use_a = bool(bp[k.BP_ON] != 0.0 and bp[bd.BP_MUSCLE] != 0.0)
    nut_def = _NO_DEF
    if sw & SW_WOUND:
        from . import human_env                    # 지연 import(human_env가 kernels · 이 파일을 불러온다)
        if hu[human_env.HU_NUT_ON] != 0.0:
            nut_def = human_env.deficiency(s, hu).max(axis=1)      # 이음(환경 I): 저장고 둘 가운데 더 모자란 쪽 0 ~ 1
    _tail(t, s.alive, s.age, s.energy, s.hm_musc, s.hm_wound, s.hm_scar, s.hm_T, s.hm_sick, nut_def, s.hit_t, s.hit_amt, s.act, s.musc_a, s.ids,
          hu, float(fp[k.P_E_MAX]), use_a, int(ip[k.Q_SEED]), int(ip[k.Q_MAX_AGE]), s.hm_btot,
          M_LEG_FWD, M_LEG_BACK, M_STRIKE, ACT_THRUST, ACT_ATTACK)


# ---- 뇌 입력 ----
def sense(s) -> None:
    """body_sense 바로 뒤: 몸 2.0 입력 블록의 빈칸 BIN_INJURY(상처)에 hm_wound를 싣는다. 빈칸을 채우는 것이라 입력 배치는 안 바뀐다."""
    hu = s.hum_p
    if not _on(hu, SW_WOUND):
        return
    from . import body as bd
    in0 = int(s.body_p[bd.BP_IN0])
    a = s.alive
    s.obs[a, in0 + BIN_INJURY] = s.hm_wound[a]


# ---- 통계 ----
def stats(s, hu) -> dict:
    """World.summary에 얹는 몸 통계. 켜진 장치의 칸만 낸다(꺼진 세계는 키가 없다)."""
    out = {}
    if hu[human.HU_ON] == 0.0:
        return out
    a = s.alive
    if (int(hu[HU_SW]) & SW_MUSC) and a.any():
        musc = s.hm_musc[a]
        sex = s.sex[a]
        if (sex == 0).all():
            out["hm_musc_mean"] = float(musc.mean())
        else:
            if (sex == 1).any():
                out["hm_musc_f"] = float(musc[sex == 1].mean())
            if (sex == 2).any():
                out["hm_musc_m"] = float(musc[sex == 2].mean())
    if (int(hu[HU_SW]) & SW_WOUND) and a.any():
        out["hm_wound_mean"] = float(s.hm_wound[a].mean())
    if (int(hu[HU_SW]) & SW_SEN) or hu[HU_SEN_H0] > 0.0:
        out["hm_sen_deaths"] = int(s.hm_btot[BT_SEN_KILL])
    return out
