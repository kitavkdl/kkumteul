"""인간 재료 — 환경 가지(hum-env)의 칸 번호와 먹을 때 쓰는 njit 갈고리.

kernels.eat · bush.bush_eat가 이 파일의 `eat_hook` · `nut_fill`을 부른다. 그래서 이 파일은 kernels · human_env를 불러오지 않는다
(칸 번호는 여기에 두고 human_env.py가 가져다 쓴다 — 불러오는 방향이 kernels → human_eat 한쪽이어야 한다).

먹는 순간에 일어나는 일(영양소가 참 · 상한 먹이로 앓음)은 그 자리에서 **저장 칸**(hm_nut · hm_sick)에 바로 쌓는다.
곱 칸(hm_met · hm_spd · hm_frc)은 스텝 머리에서 reset_mults가 1로 되돌리므로, 먹은 뒤에 곱하면 다음 머리에서 지워진다.
앓는 동안의 대사 ↑ · 힘 ↓ 같은 곱은 다음 스텝 머리에서 human_env.step이 hm_sick · hm_nut로 다시 센다.

hum_p 칸 번호: 환경 가지 몫 100 ~ 124에 25칸, 모자란 것은 덧구간 140 ~ 159(human.HU_ENV2_0)에 둔다. 번호는 `_slot(k)`로만 만든다.
"""
import math

import numpy as np
from numba import njit

from .human import HU_ENV0, HU_ENV2_0
from .rng import S_HUM_ENV_SPOIL, u01


def _slot(k: int) -> int:
    """환경 가지의 k번째 칸: 앞 25칸은 100 ~ 124, 그 뒤는 덧구간 140 ~."""
    return HU_ENV0 + k if k < 25 else HU_ENV2_0 + (k - 25)


_NAMES = (
    # 낮밤(O)
    "HU_DAY_ON", "HU_DAY_PERIOD", "HU_NIGHT_FRAC", "HU_NIGHT_VIS", "HU_CIRC", "HU_VRANGE0", "HU_BIN0",
    # 체온(P)
    "HU_TEMP_ON", "HU_T_BASE", "HU_T_SEASON", "HU_T_NIGHT", "HU_T_LAT", "HU_TNZ", "HU_SHIVER", "HU_HEAT", "HU_HEAT_SPD",
    "HU_SEASON_P", "HU_WINTER_LEN",
    # 질병(Q) — 앞 24칸(100 ~ 123)
    "HU_DIS_ON", "HU_BETA", "HU_SPOIL_SICK", "HU_RESERVOIR", "HU_IMM_TAU", "HU_SICK_STEPS",
    # 24번째부터 124 · 그 뒤 덧구간 140 ~
    "HU_FEVER", "HU_SICK_FRC", "HU_SICK_CFR", "HU_SICK_MULT", "HU_SICK_JUV", "HU_SICK_OLD", "HU_CONTACT_R2", "HU_HUNGER_WEAK",
    "HU_SPOIL_ON",
    # 영양소(R)
    "HU_NUT_ON", "HU_NUT_P_STEPS", "HU_NUT_C_STEPS", "HU_NUT_FRC", "HU_NUT_DEATH", "HU_NUT_LOW", "HU_NUT_REF",
    # 질병 덧칸(뒤에 덧붙임): 환경에서 오는 병의 스텝당 확률 · 갓난이 치명률 배수와 그 시간 상수(스텝) · 굶주림의 치명률 곱
    "HU_ENV_EACH", "HU_SICK_INF_MULT", "HU_SICK_INF_TAU", "HU_SICK_HUNGER",
)
(HU_DAY_ON, HU_DAY_PERIOD, HU_NIGHT_FRAC, HU_NIGHT_VIS, HU_CIRC, HU_VRANGE0, HU_BIN0,
 HU_TEMP_ON, HU_T_BASE, HU_T_SEASON, HU_T_NIGHT, HU_T_LAT, HU_TNZ, HU_SHIVER, HU_HEAT, HU_HEAT_SPD,
 HU_SEASON_P, HU_WINTER_LEN,
 HU_DIS_ON, HU_BETA, HU_SPOIL_SICK, HU_RESERVOIR, HU_IMM_TAU, HU_SICK_STEPS,
 HU_FEVER, HU_SICK_FRC, HU_SICK_CFR, HU_SICK_MULT, HU_SICK_JUV, HU_SICK_OLD, HU_CONTACT_R2, HU_HUNGER_WEAK,
 HU_SPOIL_ON,
 HU_NUT_ON, HU_NUT_P_STEPS, HU_NUT_C_STEPS, HU_NUT_FRC, HU_NUT_DEATH, HU_NUT_LOW, HU_NUT_REF,
 HU_ENV_EACH, HU_SICK_INF_MULT, HU_SICK_INF_TAU, HU_SICK_HUNGER) = tuple(_slot(k) for k in range(len(_NAMES)))
N_ENV_SLOTS = len(_NAMES)
assert N_ENV_SLOTS <= 25 + 20

# ---- 세계 배열 hm_dn(저장 안 하는 누계, float64): 환경 가지가 센 것. 이 프로세스가 돈 것만(체크포인트에 안 실린다) ----
# 뒤 넷(덧붙임): 환경에서 온 병 건수 · 병으로 죽은 수를 나이 띠로(첫해 · 1 ~ 15세 · 15세 이상 — 죽음 기록의 사인은 굶음과 같은 칸이라 여기서 가른다)
# 맨 뒤 둘(약초): 앓는 중에 약초를 먹은 수 · 건강할 때 먹은 수(kernels.eat가 쓴다)
(DN_CONTACT, DN_SPOIL, DN_RESERVOIR, DN_SICK_DEATH, DN_NUT_DEATH, DN_SLEEP, DN_ALIVE, DN_SICK_STEPS,
 DN_ENV_EACH, DN_SICK_D_Y0, DN_SICK_D_JUV, DN_SICK_D_AD, DN_HERB_ILL, DN_HERB_WELL) = range(14)
N_DN = 14

# 먹이 종류(kernels.KIND_*)의 숫자 — kernels를 안 불러오려고 여기에 적는다(바뀌면 tests/test_human_env.py가 잡는다)
_KIND_CORPSE, _KIND_MEAT, _KIND_PILE, _KIND_BUSH = 2, 3, 4, 5
_KIND_HERB = 8

# 먹이 종류별 영양 함량(먹은 에너지 1당 저장고가 차는 몫의 상대값): [0] 동물성에 많은 것(단백질 · 지방) · [1] 식물성에 많은 것(비타민 C).
# 임시 결정(미확인): 풀 · 덤불은 [1]이 많고 [0]은 적다 / 사체 · 고기는 [0]이 많고 [1]은 적다 / 더미는 들어간 것을 몰라 반반.
# 사람 식단의 45 ~ 65%가 동물성이어도(Cordain 2000 [2차]) 한 가지만 먹으면 바닥나는 것은 이 두 줄의 비대칭이 만든다.
CP_PLANT, CC_PLANT = 0.05, 1.0
CP_MEAT, CC_MEAT = 1.0, 0.1
CP_PILE, CC_PILE = 0.5, 0.5


@njit(cache=True)
def nut_fill(hu, hm_nut, i, gain, fk):
    """먹은 에너지 gain(먹이 종류 fk)만큼 몸 저장고 둘을 채운다(저장 칸 hm_nut = 저장고 − 1 · 가득 = 0). 영양소 장치가 꺼져 있으면 아무것도 안 한다."""
    if hu[HU_NUT_ON] == 0.0:
        return
    if fk == _KIND_CORPSE or fk == _KIND_MEAT:
        cp = CP_MEAT
        cc = CC_MEAT
    elif fk == _KIND_PILE:
        cp = CP_PILE
        cc = CC_PILE
    else:
        cp = CP_PLANT
        cc = CC_PLANT
    ref = hu[HU_NUT_REF]
    v = hm_nut[i, 0] + gain * cp / ref
    hm_nut[i, 0] = v if v < 0.0 else 0.0
    v = hm_nut[i, 1] + gain * cc / ref
    hm_nut[i, 1] = v if v < 0.0 else 0.0


@njit(cache=True)
def milk_fill(hu, hm_nut, i, gain):
    """젖으로 받은 에너지 gain만큼 저장고 둘을 채운다(젖은 둘 다 든 먹이 — 함량 1 · 1). 번식 가지의 젖 건넴(kernels._repro_tick)이 부른다. 영양소 장치가 꺼져 있으면 아무것도 안 한다."""
    if hu[HU_NUT_ON] == 0.0:
        return
    ref = hu[HU_NUT_REF]
    v = hm_nut[i, 0] + gain / ref
    hm_nut[i, 0] = v if v < 0.0 else 0.0
    v = hm_nut[i, 1] + gain / ref
    hm_nut[i, 1] = v if v < 0.0 else 0.0


@njit(cache=True)
def eat_hook(step, seed, hu, i, uid, fk, gain, over, spoil_rate, hm_nut, hm_sick, hm_imm, hm_dn):
    """kernels.eat가 독 아닌 먹기를 끝낸 자리에서 부른다. ① 영양소 저장고를 채운다 ② 상한 먹이면 확률로 앓는다.

    over = 먹은 먹이가 난 지 spoil_after를 넘긴 스텝 수(0 이하면 안 상함), spoil_rate = 그 먹이의 스텝당 썩는 비율(고기는 배수 곱한 값).
    상한 정도 deg = 1 − (1 − spoil_rate)^over, 앓을 확률 = hum_spoil_sick × deg × (1 − 면역). 이미 앓는 개체는 건너뛴다(난수도 안 뽑는다).
    """
    nut_fill(hu, hm_nut, i, gain, fk)
    if hu[HU_DIS_ON] == 0.0 or hu[HU_SPOIL_ON] == 0.0 or hu[HU_SPOIL_SICK] <= 0.0 or over <= 0.0:
        return
    if fk == _KIND_PILE or fk == _KIND_BUSH or fk == _KIND_HERB:
        return              # 더미는 pile.py가 따로 썩히고 덤불 · 약초는 안 썩는다
    if hm_sick[i] > 0.0:
        return
    deg = 1.0 - math.exp(over * math.log(1.0 - min(spoil_rate, 0.999999)))
    p = hu[HU_SPOIL_SICK] * deg * (1.0 - hm_imm[i])
    if u01(seed, S_HUM_ENV_SPOIL, step, uid) < p:
        hm_sick[i] = 1.0
        hm_dn[DN_SPOIL] += 1.0
