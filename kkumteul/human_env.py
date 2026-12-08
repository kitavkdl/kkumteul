"""인간 재료 — 환경(hum-env). 낮밤(빛) · 체온(기온) · 질병과 전염 · 영양소. 설계 runs/wk/spec-hum-env.md O ~ R.

사람 몸 · 뇌라는 재료와 환경만 준다. "아프면 덜 움직이게" 같은 행동 장치는 넣지 않는다 — 몸의 값(대사 · 힘 · 속도 · 사망 위험)과 뇌 입력 빈칸뿐이다.
장치마다 스위치(hum_day · hum_temp · hum_disease · hum_nutri · 모두 human_enabled와 함께 켜져야 돈다)이고 꺼진 장치는 난수를 안 뽑고 상태를 안 바꾼다.

스텝 안의 부르는 자리(world.World.step — 모두 human_enabled일 때만):
    step(t, s, hu, fp, ip)          스텝 머리(감각 앞 · 뼈대의 reset_mults 바로 뒤): 빛 · 기온 신호 · 곱 칸 · 병의 진행 · 전염 · 영양 저장고 줄임
    sense_tail(t, s, hu, fp, ip)    body_sense 바로 뒤: 뇌 입력 빈칸(BIN_LIGHT · BIN_MELATONIN · BIN_SICK · 영양 모자람 둘). k.sense가 obs를 0으로 지우므로 그 뒤에 쓴다
    huddle_on / huddle_fix          k.huddle 앞 · 뒤: 뭉쳐 자기가 추울 때만 듣게(hum_temp가 켜지면 겨울 달력 대신 기온으로)
    cold_tail(t, s, hu, fp, ip)     body_inherit 뒤: 이미 있는 추위 감각(temp_ref[:, 1])에 새 기온에서 셈한 추위를 적는다
    reap(t, s, fp, ip, hu)          process_deaths 앞: 병 · 영양 모자람으로 죽을 개체의 에너지를 0으로(장부 L_LOST) — 죽음은 process_deaths가 굶어 죽음과 같은 규칙으로 처리한다
먹는 순간의 일(영양소 채우기 · 상한 먹이로 앓음)은 human_eat.py의 njit 갈고리가 kernels.eat · bush.bush_eat 안에서 저장 칸(hm_nut · hm_sick)에 바로 쌓는다.

곱 칸(hm_met · hm_spd · hm_frc)은 스텝 머리에서 1로 되돌아가므로 **step 안에서만, 저장 칸 · hm_env에서 다시 셈해** 곱한다.

- 새 저장 칸(AGENT_FIELDS): hm_imm(면역 0 ~ 1) · hm_nut(float32 × 2 · 저장고 − 1: 0 가득 · −1 바닥). 기본 0 · HASH_DEFAULTS. 앓음은 뼈대 칸 hm_sick을 쓴다.
- 환경 신호 s.hm_env: [0] HE_LIGHT 빛 0 ~ 1 · [1] HE_TEMP 세계 기온(개체별 위도 기울기 빼고).
- 설정 칸은 hum_p 100 ~ 124 + 덧구간 140 ~ 159(human_eat._slot). 난수: S_PATHOGEN(28 · 닿아서 옮음) · S_RESERVOIR(29 · 바깥 저장소) · 75(사망) · 76(상한 먹이 · 먹을 때).
- 이음: 호르몬 가지 human_horm.immune_factor(…)는 `_contact`의 받는 쪽 약함(weak)에 곱해져 있다. 몸 가지의 노화(human_body.weaken_by_age — 2 − sen(나이))도 같은 자리에 곱해져 있다.
- 이음: 번식 가지의 젖은 커널 안에서 `human_eat.milk_fill`로 두 저장고를 채운다(받은 에너지 ÷ hum_nut_ref · 함량 1 · 1). `fill_nutrients(s, idx, frac)`는 커널 밖(시험 · 손 세계)용.
- 이음: 몸 가지의 상처 낫기(human_body.tail)는 낫는 속도에 (1 − 모자람 정도 deficiency의 큰 쪽)을 곱한다 — 바닥나면 멈춘다. `nutri_ok(s, i)`는 같은 물음의 한 개체판.
"""
import math

import numpy as np
from numba import njit

from .config import BIN_LIGHT, BIN_MELATONIN, BIN_SICK, BIN_SPARE
from . import human_body, human_horm
from .human import HE_LIGHT, HE_TEMP, HU_HERB_ON, years
from .human_eat import *     # noqa: F401,F403  — 칸 번호 · DN_* · 먹기 갈고리
from .human_eat import (DN_HERB_ILL, DN_HERB_WELL, DN_ALIVE, DN_CONTACT, DN_ENV_EACH, DN_NUT_DEATH, DN_RESERVOIR, DN_SICK_D_AD, DN_SICK_D_JUV, DN_SICK_D_Y0, DN_SICK_DEATH,
                        DN_SICK_STEPS, DN_SLEEP, DN_SPOIL, HU_BETA, HU_ENV_EACH, HU_SICK_HUNGER, HU_SICK_INF_MULT, HU_SICK_INF_TAU,
                        HU_BIN0, HU_CIRC, HU_CONTACT_R2, HU_DAY_ON, HU_DAY_PERIOD, HU_DIS_ON, HU_FEVER, HU_HEAT, HU_HEAT_SPD,
                        HU_HUNGER_WEAK, HU_IMM_TAU, HU_NIGHT_FRAC, HU_NIGHT_VIS, HU_NUT_C_STEPS, HU_NUT_DEATH, HU_NUT_FRC,
                        HU_NUT_LOW, HU_NUT_ON, HU_NUT_P_STEPS, HU_NUT_REF, HU_RESERVOIR, HU_SEASON_P, HU_SHIVER, HU_SICK_CFR,
                        HU_SICK_FRC, HU_SICK_JUV, HU_SICK_MULT, HU_SICK_OLD, HU_SICK_STEPS, HU_SPOIL_ON, HU_SPOIL_SICK,
                        HU_T_BASE, HU_T_LAT, HU_T_NIGHT, HU_T_SEASON, HU_TEMP_ON, HU_TNZ, HU_VRANGE0, HU_WINTER_LEN)
from .kernels import L_LOST, P_E_REPRO, P_H, P_INV_CELL, P_VRANGE, P_W, Q_GH, Q_GW, Q_SEED, _wdiff
from .rng import S_HUM_ENV_DEATH, S_HUM_ENV_EACH, S_PATHOGEN, S_RESERVOIR, u01

_TWO_PI = 2.0 * math.pi
SHIVER_CAP = 5.0                 # 떨림은 쉬는 대사의 최대 약 5배(Eyolfson 2001 [2차])
MELATONIN_LAG = 0.06             # 멜라토닌 = 1 − (하루의 이만큼 전의 빛). 빛을 느리게 따라가는 것을 닫힌 식으로(상태 없이) 낸다. 임시
BIN_NUT_P = BIN_SPARE + 2        # 뇌 입력 빈칸: 동물성에 많은 것이 모자란 정도 0 ~ 1(사람의 특정 허기 — 무엇이 모자란지는 느낀다)
BIN_NUT_C = BIN_SPARE + 3        # 뇌 입력 빈칸: 식물성에 많은 것이 모자란 정도 0 ~ 1


def pack(cfg, p) -> None:
    """hum_p의 환경 칸을 채운다. 장치 스위치 칸은 human_enabled와 함께 켜져 있을 때만 1이다(hooks는 이 칸만 본다)."""
    on = bool(cfg.human_enabled)
    p[HU_DAY_ON] = float(on and cfg.hum_day)
    p[HU_DAY_PERIOD] = float(cfg.brain2_sleep_period)
    p[HU_NIGHT_FRAC] = cfg.hum_night_frac
    p[HU_NIGHT_VIS] = cfg.hum_night_vis
    p[HU_CIRC] = cfg.hum_circadian
    p[HU_VRANGE0] = cfg.vision_range
    p[HU_BIN0] = float(cfg.body_in0) if cfg.body_enabled else -1.0
    p[HU_TEMP_ON] = float(on and cfg.hum_temp)
    p[HU_T_BASE] = cfg.hum_T_base
    p[HU_T_SEASON] = cfg.hum_T_season
    p[HU_T_NIGHT] = cfg.hum_T_night
    p[HU_T_LAT] = cfg.hum_T_lat
    p[HU_TNZ] = cfg.hum_tnz
    p[HU_SHIVER] = cfg.hum_shiver
    p[HU_HEAT] = cfg.hum_heat
    p[HU_HEAT_SPD] = cfg.hum_heat_spd
    p[HU_SEASON_P] = float(cfg.season_period) if cfg.season_enabled else 0.0
    p[HU_WINTER_LEN] = float(cfg.winter_len)
    p[HU_DIS_ON] = float(on and cfg.hum_disease)
    p[HU_BETA] = cfg.hum_beta
    p[HU_SPOIL_SICK] = cfg.hum_spoil_sick
    p[HU_RESERVOIR] = cfg.hum_reservoir
    p[HU_IMM_TAU] = max(years(cfg, cfg.hum_imm_tau_y), 1.0)
    p[HU_SICK_STEPS] = max(years(cfg, cfg.hum_sick_y), 1.0)
    p[HU_FEVER] = cfg.hum_fever
    p[HU_SICK_FRC] = cfg.hum_sick_frc
    p[HU_SICK_CFR] = cfg.hum_sick_cfr
    p[HU_SICK_MULT] = cfg.hum_sick_mult
    p[HU_SICK_JUV] = years(cfg, cfg.hum_sick_juv_y)
    p[HU_SICK_OLD] = years(cfg, cfg.hum_sick_old_y)
    p[HU_ENV_EACH] = cfg.hum_env_inf_y / max(years(cfg, 1.0), 1.0)
    p[HU_SICK_INF_MULT] = cfg.hum_sick_inf_mult
    p[HU_SICK_HUNGER] = cfg.hum_sick_hunger
    p[HU_SICK_INF_TAU] = max(years(cfg, cfg.hum_sick_inf_tau_y), 1e-9)
    r = cfg.hum_contact_r if cfg.hum_contact_r > 0.0 else 2.0 * cfg.agent_radius + 0.5     # 0 = 뭉쳐 자기와 같은 닿음 거리
    p[HU_CONTACT_R2] = r * r
    p[HU_HUNGER_WEAK] = cfg.hum_hunger_weak
    p[HU_SPOIL_ON] = float(cfg.spoil_enabled)
    p[HU_NUT_ON] = float(on and cfg.hum_nutri)
    p[HU_NUT_P_STEPS] = max(years(cfg, cfg.hum_nutP_y), 1.0)
    p[HU_NUT_C_STEPS] = max(years(cfg, cfg.hum_nutC_y), 1.0)
    p[HU_NUT_FRC] = cfg.hum_nut_frc
    p[HU_NUT_DEATH] = cfg.hum_nut_death
    p[HU_NUT_LOW] = cfg.hum_nut_low
    p[HU_NUT_REF] = cfg.hum_nut_ref


# ======================= O. 낮밤 =======================
def light_at(t, hu) -> float:
    """스텝 t의 빛 0 ~ 1. 주기 = 뇌 2.0 잠 주기, 밤 몫 = hum_night_frac. 낮의 한가운데가 t = 0(주기의 시작) — 새 세계는 한낮에서 시작한다.
    코사인 파형을 문턱으로 잘라 가장자리를 비스듬하게 한 주기 함수(문턱 둘레 코사인 ± 0.25 구간에서 0 ↔ 1)."""
    nf = float(hu[HU_NIGHT_FRAC])
    if nf <= 0.0:
        return 1.0
    period = float(hu[HU_DAY_PERIOD])
    theta = _TWO_PI * ((t % period) / period)
    thr = math.cos(math.pi * (1.0 - nf))
    v = 0.5 + (math.cos(theta) - thr) / 0.5
    return min(max(v, 0.0), 1.0)


def _theta(t, hu) -> float:
    period = float(hu[HU_DAY_PERIOD])
    return _TWO_PI * ((t % period) / period)


def melatonin_at(t, hu) -> float:
    """멜라토닌 = 1 − 빛의 느린 따라가기(= MELATONIN_LAG × 주기 전의 빛)."""
    return 1.0 - light_at(t - MELATONIN_LAG * float(hu[HU_DAY_PERIOD]), hu)


def _sleep_on(s) -> bool:
    from . import brain2 as b2m
    return int(s.b2_l[b2m.L_SW_SLEEP]) != 0


def _entrain_sleep(t, s, hu) -> None:
    """뇌 2.0 잠의 일주기 몫을 세계의 빛에 맞물린다(빛이 몸 시계를 맞춘다): 위상 ψ를 이번 스텝에 θ + π가 되게 쓰고(밤에 졸림이 커진다)
    유전자 a_c를 hum_circadian으로 둔다. 뇌 2.0 잠 스위치가 꺼져 있으면 아무것도 안 한다."""
    from . import brain2 as b2m
    a = s.alive
    if not _sleep_on(s) or not a.any():
        return
    L = s.b2_l
    kz, gsl = int(L[b2m.K_SLEEP]), int(L[b2m.G_SLEEP])
    T = np.maximum(s.b2g[a, gsl + b2m.GS_T].astype(np.float64), 1.0)       # 이 스텝 stem_step이 ψ에 2π/T를 먼저 더한다
    s.b2[a, kz + b2m.SL_PSI] = (_theta(t, hu) + math.pi - _TWO_PI / T).astype(np.float32)
    s.b2g[a, gsl + b2m.GS_A_C] = np.float32(hu[HU_CIRC])


# ======================= P. 체온 =======================
def t_world(t, hu, light) -> float:
    """세계 전체의 기온(열중립 가운데 = 0 · 눈금 단위): 바탕 − 계절 − 밤. 계절은 이미 있는 겨울 달력의 위상을 쓴다
    (겨울 한가운데가 가장 춥고 반대쪽이 가장 더운 코사인 · 진폭 hum_T_season)."""
    T = float(hu[HU_T_BASE])
    P = float(hu[HU_SEASON_P])
    if P > 0.0:
        W = float(hu[HU_WINTER_LEN])
        u = t % P
        T -= float(hu[HU_T_SEASON]) * math.cos(_TWO_PI * (u - (P - 0.5 * W)) / P)
    T -= float(hu[HU_T_NIGHT]) * (1.0 - light)
    return T


def t_agents(tw, y, hu, height):
    """개체별 기온 = 세계 기온 + 세로 방향 기울기(y = 0 쪽이 hum_T_lat만큼 따뜻하고 y = 높이 쪽이 그만큼 춥다)."""
    return tw + float(hu[HU_T_LAT]) * (1.0 - 2.0 * y / height)


def _cold_heat(T, hu):
    """열중립 구간(± hum_tnz) 밖의 정도: (모자란 정도, 넘친 정도) — 안이면 둘 다 0."""
    tnz = float(hu[HU_TNZ])
    return np.maximum(0.0, -tnz - T), np.maximum(0.0, T - tnz)


def temp_state(t, s, hu, fp):
    """(세계 기온, 개체별 기온 배열) — step · cold_tail · huddle_fix가 같은 식으로 셈한다(빛은 이 스텝의 hm_env)."""
    tw = t_world(t, hu, float(s.hm_env[HE_LIGHT]))
    return tw, t_agents(tw, s.y, hu, float(fp[P_H]))


# ======================= Q. 질병 =======================
@njit(cache=True)
def _contact(step, seed, hu, fp, ip, alive, ids, x, y, energy, hm_sick, hm_imm, a_start, a_items, new, weak, age):
    """닿음 전염: 앓지 않는 개체 j마다 닿는 거리(hum_contact_r) 안의 앓는 개체 수 k를 세어
    확률 1 − (1 − β × (1 − 면역) × 약함)^k로 한 번 뽑는다(스텝 · 받는 쪽 id로 난수 — 칸 순서와 무관). new[j]에 표시만 하고 상태는 안 바꾼다. 감염 수를 돌려준다."""
    n = x.shape[0]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    r2 = hu[HU_CONTACT_R2]
    reach = int(math.ceil(math.sqrt(r2) * inv_cell))
    beta = hu[HU_BETA]
    weak_k = hu[HU_HUNGER_WEAK]
    e_ref = fp[P_E_REPRO]
    cnt = 0
    for j in range(n):
        new[j] = False
        if not alive[j] or hm_sick[j] > 0.0:
            continue
        xj = x[j]
        yj = y[j]
        cx = int(xj * inv_cell)
        cy = int(yj * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        k = 0
        for oy in range(-reach, reach + 1):
            yy = (cy + oy) % gh
            for ox in range(-reach, reach + 1):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(a_start[c], a_start[c + 1]):
                    i = a_items[p]
                    if i == j or not alive[i] or hm_sick[i] <= 0.0:
                        continue
                    ddx = _wdiff(x[i] - xj, w)
                    ddy = _wdiff(y[i] - yj, hgt)
                    if ddx * ddx + ddy * ddy <= r2:
                        k += 1
        if k == 0:
            continue
        hunger = 1.0 - energy[j] / human_body.sick_ref(age[j], hu, e_ref)
        if hunger < 0.0:
            hunger = 0.0
        elif hunger > 1.0:
            hunger = 1.0
        p1 = beta * (1.0 - hm_imm[j]) * (1.0 + weak_k * hunger) * weak[j]      # 약함 = 굶주릴수록 큼 × 받는 쪽 약함(weak — 호르몬 가지의 느린 스트레스 · 1이 온전)
        if p1 > 1.0:
            p1 = 1.0
        p = 1.0 - (1.0 - p1) ** k
        if u01(seed, S_PATHOGEN, step, ids[j]) < p:
            new[j] = True
            cnt += 1
    return cnt


@njit(cache=True)
def _env_each(step, seed, hu, fp, alive, ids, energy, hm_sick, hm_imm, new, weak, age):
    """환경에서 오는 병: 앓지 않는 산 개체 j마다 확률 HU_ENV_EACH × (1 − 면역) × 약함(닿음 전염과 같은 식)으로 한 번 뽑는다(스텝 · id 난수 — 칸 순서와 무관).
    new[j]에 표시만 한다(이미 표시된 개체는 건너뛴다). 건수를 돌려준다."""
    p0 = hu[HU_ENV_EACH]
    weak_k = hu[HU_HUNGER_WEAK]
    e_ref = fp[P_E_REPRO]
    cnt = 0
    for j in range(alive.shape[0]):
        if not alive[j] or hm_sick[j] > 0.0 or new[j]:
            continue
        hunger = 1.0 - energy[j] / human_body.sick_ref(age[j], hu, e_ref)
        if hunger < 0.0:
            hunger = 0.0
        elif hunger > 1.0:
            hunger = 1.0
        p = p0 * (1.0 - hm_imm[j]) * (1.0 + weak_k * hunger) * weak[j]
        if p <= 0.0:
            continue
        if u01(seed, S_HUM_ENV_EACH, step, ids[j]) < p:
            new[j] = True
            cnt += 1
    return cnt


def _disease_step(t, s, hu, fp, ip) -> None:
    """병의 진행 → 전염(닿음 · 바깥 저장소) → 곱. 상한 먹이로 앓는 것은 먹는 순간(human_eat.eat_hook)에 hm_sick에 이미 쌓여 있다."""
    a = s.alive
    sick, imm = s.hm_sick, s.hm_imm
    ill0 = a & (sick > 0.0)
    # 면역은 앓지 않는 개체에서 천천히 내려간다(앓는 동안은 안 건드린다)
    decay = np.float32(math.exp(-1.0 / float(hu[HU_IMM_TAU])))
    imm[a & ~ill0] *= decay
    # 병의 진행: 앓음이 sick_steps에 걸쳐 곧게 줄고 0이 되면 나은 것(면역 1)
    sick[ill0] -= np.float32(1.0 / float(hu[HU_SICK_STEPS]))
    cured = ill0 & (sick <= 0.0)
    sick[cured] = 0.0
    imm[cured] = 1.0
    # 닿음 전염
    seed = int(ip[Q_SEED])
    new = np.zeros(sick.shape[0], dtype=np.bool_)
    weak = np.ones(sick.shape[0], dtype=np.float64)
    if hu[human_horm.HU_HORM_ON] != 0.0:
        weak = 2.0 - human_horm.immune_factor(s, hu)      # 이음(호르몬 L): 오래 높은 스트레스가 면역을 낮춘다 → 옮을 확률 × (1 + hum_cort_immune × 느린 스트레스)
    if (int(hu[human_body.HU_SW]) & human_body.SW_SEN) != 0:
        human_body.weaken_by_age(a, s.age, hu, weak)       # 이음(몸 D): 늙어 쇠한 몸은 옮기 쉽다 → 옮을 확률 × (2 − sen(나이))
    nc = _contact(t, seed, hu, fp, ip, a, s.ids, s.x, s.y, s.energy, sick, imm, s.a_start, s.a_items, new, weak, s.age)
    s.hm_dn[DN_CONTACT] += nc
    # 바깥 저장소: 스텝당 hum_reservoir × 머릿수의 확률로 아무 개체 하나(작은 집단에서는 접촉 전염병이 끊기므로 바깥에서 가끔 들어온다)
    if hu[HU_RESERVOIR] > 0.0:
        na = int(a.sum())
        if na > 0 and u01(seed, S_RESERVOIR, t, 0) < min(1.0, float(hu[HU_RESERVOIR]) * na):
            idx = np.flatnonzero(a)[min(int(u01(seed, S_RESERVOIR, t, 1) * na), na - 1)]
            if sick[idx] <= 0.0 and not new[idx] and u01(seed, S_RESERVOIR, t, 2) < 1.0 - float(imm[idx]):
                new[idx] = True
                s.hm_dn[DN_RESERVOIR] += 1.0
    # 환경에서 오는 병(hum_env_inf_y > 0): 개체마다 따로 — 한 스텝에 여럿이 걸릴 수 있다
    if hu[HU_ENV_EACH] > 0.0:
        s.hm_dn[DN_ENV_EACH] += _env_each(t, seed, hu, fp, a, s.ids, s.energy, sick, imm, new, weak, s.age)
    sick[new] = 1.0
    # 곱: 앓는 동안 대사 ↑ · 힘 ↓ · 속도 ↓ (저장 칸 hm_sick에서 다시 셈)
    ill = a & (sick > 0.0)
    if ill.any():
        sv = np.where(ill, sick, 0.0).astype(np.float64)
        s.hm_met[:] *= 1.0 + float(hu[HU_FEVER]) * sv
        k = 1.0 - float(hu[HU_SICK_FRC]) * sv
        s.hm_frc[:] *= k
        s.hm_spd[:] *= k
    s.hm_dn[DN_SICK_STEPS] += float(ill.sum())


# ======================= R. 영양소 =======================
def deficiency(s, hu):
    """저장고 둘의 모자람 정도 (n × 2, 0 ~ 1): 저장고(= 1 + hm_nut)가 hum_nut_low 이하로 내려갈수록 1."""
    store = 1.0 + s.hm_nut.astype(np.float64)
    return np.clip(1.0 - store / float(hu[HU_NUT_LOW]), 0.0, 1.0)


def nutri_ok(s, i) -> bool:
    """몸 가지가 상처 낫기를 멈출지 묻는 자리: 개체 i의 영양 저장고 둘이 모두 hum_nut_low 위면 True. 영양소 장치가 꺼져 있으면 늘 True."""
    if s.hum_p[HU_NUT_ON] == 0.0:
        return True
    return bool(deficiency(s, s.hum_p)[i].max() <= 0.0)


def fill_nutrients(s, idx, frac) -> None:
    """번식 가지(젖)가 쓰는 자리: idx 개체의 두 저장고를 frac(저장고 몫)만큼 채운다(가득이 상한). 영양소 장치가 꺼져 있으면 아무것도 안 한다."""
    if s.hum_p[HU_NUT_ON] == 0.0:
        return
    s.hm_nut[idx] = np.minimum(0.0, s.hm_nut[idx] + np.float32(frac))


def _nutri_step(t, s, hu) -> None:
    a = s.alive
    s.hm_nut[a, 0] = np.maximum(s.hm_nut[a, 0] - np.float32(1.0 / float(hu[HU_NUT_P_STEPS])), np.float32(-1.0))
    s.hm_nut[a, 1] = np.maximum(s.hm_nut[a, 1] - np.float32(1.0 / float(hu[HU_NUT_C_STEPS])), np.float32(-1.0))
    d = deficiency(s, hu).max(axis=1)
    s.hm_frc[:] *= 1.0 - (1.0 - float(hu[HU_NUT_FRC])) * d


# ======================= 스텝 머리 =======================
def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(감각 앞) 환경 단계 — 셋 가운데 가장 먼저 불린다. 곱 칸은 저장 칸 · hm_env에서 다시 셈해 *= 로만 넣는다."""
    a = s.alive
    s.hm_dn[DN_ALIVE] += float(a.sum())
    # ---- O. 낮밤 ----
    if hu[HU_DAY_ON] != 0.0:
        light = light_at(t, hu)
        s.hm_env[HE_LIGHT] = light
        # 밤의 시야: 보는 거리 × (night_vis ~ 1). 감각 커널과 몸 시야(body_see)가 fp[P_VRANGE]를 읽는다 — set_config가 설정을 다시 실으면 원래 값으로 돌아간다
        nv = float(hu[HU_NIGHT_VIS])
        fp[P_VRANGE] = float(hu[HU_VRANGE0]) * (nv + (1.0 - nv) * light)
        if hu[HU_CIRC] > 0.0:
            _entrain_sleep(t, s, hu)
            if _sleep_on(s) and a.any():
                from . import brain2 as b2m
                s.hm_dn[DN_SLEEP] += float((s.b2[a, int(s.b2_l[b2m.K_SLEEP]) + b2m.SL_ASLEEP] > 0.5).sum())
    # ---- P. 체온 ----
    if hu[HU_TEMP_ON] != 0.0:
        tw = t_world(t, hu, float(s.hm_env[HE_LIGHT]))
        s.hm_env[HE_TEMP] = tw
        T = t_agents(tw, s.y, hu, float(fp[P_H]))
        cold, hot = _cold_heat(T, hu)
        s.hm_met[:] *= np.minimum(1.0 + float(hu[HU_SHIVER]) * cold, SHIVER_CAP) * (1.0 + float(hu[HU_HEAT]) * hot)
        s.hm_spd[:] *= np.maximum(0.2, 1.0 - float(hu[HU_HEAT_SPD]) * hot)
    # ---- Q. 질병 ----
    if hu[HU_DIS_ON] != 0.0:
        _disease_step(t, s, hu, fp, ip)
    # ---- R. 영양소 ----
    if hu[HU_NUT_ON] != 0.0:
        _nutri_step(t, s, hu)


# ======================= 뇌 입력 · 추위 · 뭉침 · 죽음 =======================
def sense_tail(t, s, hu, fp, ip) -> None:
    """k.sense가 obs를 비운 뒤(body_sense 바로 뒤)에 몸 블록의 빈칸 BIN_*에 쓴다. 몸 2.0이 꺼져 있으면(HU_BIN0 < 0) 쓸 자리가 없어 안 한다."""
    in0 = int(hu[HU_BIN0])
    if in0 < 0:
        return
    a = s.alive
    if hu[HU_DAY_ON] != 0.0:
        s.obs[a, in0 + BIN_LIGHT] = np.float32(s.hm_env[HE_LIGHT])
        s.obs[a, in0 + BIN_MELATONIN] = np.float32(melatonin_at(t, hu))
    if hu[HU_DIS_ON] != 0.0:
        s.obs[a, in0 + BIN_SICK] = s.hm_sick[a]
    if hu[HU_NUT_ON] != 0.0:
        d = deficiency(s, hu)
        s.obs[a, in0 + BIN_NUT_P] = d[a, 0].astype(np.float32)
        s.obs[a, in0 + BIN_NUT_C] = d[a, 1].astype(np.float32)


def cold_tail(t, s, hu, fp, ip) -> None:
    """이미 있는 추위 감각(temp_ref[:, 1] — body_sense가 다음 스텝에 읽는다)을 새 기온에서 셈한 추위로 덮는다: 떨림 곱 × (1 − 뭉침으로 줄인 몫) − 1.
    저장되는 상태만 읽는 식이라 끊고 이어 돌린 것 = 안 끊은 것(huddle_cut은 이 스텝에 방금 셈한 값)."""
    if hu[HU_TEMP_ON] == 0.0:
        return
    tw, T = temp_state(t, s, hu, fp)
    cold, _ = _cold_heat(T, hu)
    m = np.minimum(1.0 + float(hu[HU_SHIVER]) * cold, SHIVER_CAP)
    s.temp_ref[:, 1] = (m * (1.0 - s.huddle_cut) - 1.0).astype(np.float32)


def huddle_on(t, s, hu, fp, winter: bool) -> bool:
    """뭉쳐 자기가 돌 때: 기온 장치가 꺼져 있으면 옛 겨울 달력, 켜져 있으면 추운 개체가 하나라도 있을 때."""
    if hu[HU_TEMP_ON] == 0.0:
        return winter
    tw, T = temp_state(t, s, hu, fp)
    cold, _ = _cold_heat(T, hu)
    return bool((s.alive & (cold > 0.0)).any())


def huddle_fix(t, s, hu, fp) -> None:
    """k.huddle 뒤: 춥지 않은 개체는 뭉쳐도 대사가 안 준다(따뜻하면 붙어 있어도 덜 들 까닭이 없다)."""
    if hu[HU_TEMP_ON] == 0.0:
        return
    tw, T = temp_state(t, s, hu, fp)
    cold, _ = _cold_heat(T, hu)
    s.huddle_cut[cold <= 0.0] = 0.0


@njit(cache=True)
def _reap(step, seed, hu, spy, e_ref, alive, ids, age, energy, ledger, hm_sick, hm_nut, hm_dn):
    """병 · 영양 모자람의 사망 위험을 스텝당 한 번(스텝 · id 난수)만 뽑고, 죽을 개체의 에너지를 0으로 만든다(남은 에너지는 L_LOST) — 죽음은 process_deaths가 맡는다.
    병: 치명률 hum_sick_cfr(5세 아래 · 60세 위는 배수 hum_sick_mult · 갓난이 배수 1 + hum_sick_inf_mult × exp(−나이 ÷ τ) · 굶주림 곱 1 + hum_sick_hunger × 굶주림²)를 앓는 기간 sick_steps에 나눈 스텝당 위험.
    병으로 죽은 수는 나이 띠(첫해 · 1 ~ 15세 · 그 위 — spy = 한 해 스텝 수)로도 센다. 영양: 모자람 정도 합 × hum_nut_death."""
    n = alive.shape[0]
    cfr0 = hu[HU_SICK_CFR]
    mult = hu[HU_SICK_MULT]
    steps = hu[HU_SICK_STEPS]
    juv = hu[HU_SICK_JUV]
    old = hu[HU_SICK_OLD]
    inf_m = hu[HU_SICK_INF_MULT]
    hung_k = hu[HU_SICK_HUNGER]
    inf_tau = hu[HU_SICK_INF_TAU]
    low = hu[HU_NUT_LOW]
    nd = hu[HU_NUT_DEATH]
    dis_on = hu[HU_DIS_ON] != 0.0
    nut_on = hu[HU_NUT_ON] != 0.0
    for i in range(n):
        if not alive[i]:
            continue
        hs = 0.0
        hn = 0.0
        if dis_on and hm_sick[i] > 0.0:
            cfr = cfr0
            if age[i] < juv or age[i] > old:
                cfr = cfr0 * mult
            if inf_m > 0.0:
                cfr *= 1.0 + inf_m * math.exp(-age[i] / inf_tau)
            if hung_k > 0.0:
                hg = 1.0 - energy[i] / human_body.sick_ref(age[i], hu, e_ref)
                if hg > 1.0:
                    hg = 1.0
                if hg > 0.0:
                    cfr *= 1.0 + hung_k * hg * hg
            if cfr > 0.999999:
                cfr = 0.999999
            hs = -math.log(1.0 - cfr) / steps
        if nut_on:
            for q in range(2):
                d = 1.0 - (1.0 + hm_nut[i, q]) / low
                if d > 0.0:
                    hn += nd * (d if d < 1.0 else 1.0)
        h = hs + hn
        if h <= 0.0:
            continue
        u = u01(seed, S_HUM_ENV_DEATH, step, ids[i])
        pk = 1.0 - math.exp(-h)
        if u < pk:
            if u < pk * hs / h:
                hm_dn[DN_SICK_DEATH] += 1.0
                if age[i] < spy:
                    hm_dn[DN_SICK_D_Y0] += 1.0
                elif age[i] < 15.0 * spy:
                    hm_dn[DN_SICK_D_JUV] += 1.0
                else:
                    hm_dn[DN_SICK_D_AD] += 1.0
            else:
                hm_dn[DN_NUT_DEATH] += 1.0
            e = energy[i]
            if e > 0.0:
                ledger[L_LOST] += e
                energy[i] = 0.0


def reap(t, s, fp, ip, hu) -> None:
    if hu[HU_DIS_ON] == 0.0 and hu[HU_NUT_ON] == 0.0:
        return
    _reap(t, int(ip[Q_SEED]), hu, max(float(hu[human_body.HU_SPY]), 1.0), float(fp[P_E_REPRO]), s.alive, s.ids, s.age, s.energy, s.ledger, s.hm_sick, s.hm_nut, s.hm_dn)


# ======================= 통계 =======================
def stats(world, window: bool = True) -> dict:
    """summary에 더하는 환경 통계. 누계(hm_dn)는 이 프로세스가 돈 것만이고 창 = 지난 summary 이후.
    sleep_frac = 창 안에서 잠든 개체-스텝 ÷ 산 개체-스텝(뇌 2.0 잠이 켜져 있고 hum_circadian > 0일 때만 센다 — 잠 5.7 ~ 7.1시간 = 하루의 24 ~ 30%가 사람 값).
    키는 켜진 장치만 낸다."""
    s, hu = world.s, world.s.hum_p
    out: dict = {}
    a = s.alive
    n = int(a.sum())
    cur = s.hm_dn.copy()
    prev = getattr(world, "hm_dn_prev", None)
    d = cur - prev if prev is not None else cur
    if window:
        world.hm_dn_prev = cur
    if hu[HU_DAY_ON] != 0.0:
        out["hm_light"] = float(s.hm_env[HE_LIGHT])
        if d[DN_ALIVE] > 0 and hu[HU_CIRC] > 0.0 and _sleep_on(s):
            out["sleep_frac"] = float(d[DN_SLEEP] / d[DN_ALIVE])
    if hu[HU_TEMP_ON] != 0.0:
        out["hm_temp_world"] = float(s.hm_env[HE_TEMP])
        if n:
            cold, hot = _cold_heat(t_agents(float(s.hm_env[HE_TEMP]), s.y[a], hu, float(world.fp[P_H])), hu)
            out["hm_cold_frac"] = float((cold > 0.0).mean())
            out["hm_hot_frac"] = float((hot > 0.0).mean())
    if hu[HU_DIS_ON] != 0.0:
        out["sick_frac"] = float((s.hm_sick[a] > 0.0).mean()) if n else 0.0
        out["imm_mean"] = float(s.hm_imm[a].mean()) if n else 0.0
        out["sick_contact"] = int(d[DN_CONTACT])
        out["sick_spoil"] = int(d[DN_SPOIL])
        out["sick_reservoir"] = int(d[DN_RESERVOIR])
        out["deaths_sick"] = int(d[DN_SICK_DEATH])
        if hu[HU_ENV_EACH] > 0.0:
            out["sick_env"] = int(d[DN_ENV_EACH])
            out["deaths_sick_y0"] = int(d[DN_SICK_D_Y0])
            out["deaths_sick_juv"] = int(d[DN_SICK_D_JUV])
            out["deaths_sick_ad"] = int(d[DN_SICK_D_AD])
    if hu[HU_HERB_ON] != 0.0:
        out["herb_n"] = int((s.f_alive & (s.f_kind == 8)).sum())      # 산 약초 포기 수(KIND_HERB = 8 · kernels를 안 불러오려고 숫자로)
        out["herb_ate_ill"] = int(d[DN_HERB_ILL])                        # 창 안에 앓는 중 약초를 먹은 수
        out["herb_ate_well"] = int(d[DN_HERB_WELL])                      # 창 안에 건강할 때 먹은 수
    if hu[HU_NUT_ON] != 0.0:
        if n:
            dd = deficiency(s, hu)[a]
            out["nut_low_p"] = float((dd[:, 0] > 0.0).mean())
            out["nut_low_c"] = float((dd[:, 1] > 0.0).mean())
        out["deaths_nut"] = int(d[DN_NUT_DEATH])
    return out
