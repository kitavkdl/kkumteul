"""인간 재료 — 뼈대(hum-base). 설계 runs/wk/plan-human.md.

사람의 몸 · 뇌라는 재료와 환경만 준다. 특정 행동을 끌어내는 장치는 넣지 않는다. 이 파일은 네 장치(몸 · 번식 · 호르몬 · 환경)가
서로 다른 파일만 고치면 되도록 공용 자리를 한곳에 모은다.

한 스텝(world.step의 머리, 감각 앞)에서 human_enabled이면:
    human.reset_mults(s, hu)            # 곱 칸 넷 hm_met · hm_spd · hm_frc · hm_brn을 1로(시험 칸이 있으면 그 값으로), hm_env를 기본값으로
    human_env.step(t, s, hu, fp, ip)    # 환경: 빛 · 기온(hm_env) · 질병 · 영양소
    human_horm.step(t, s, hu, fp, ip)   # 호르몬: 테스토스테론 · 프로락틴 · 옥시토신 · 코르티솔(hm_T · hm_prl …)
    human_body.step(t, s, hu, fp, ip)   # 몸: 자람 · 근육 · 노화 · 상처 · (곱 칸에 제 몫을 곱해 넣는다)
번식(임신 · 수유 · 안김 · 근친의 값)은 human_repro.py가 따로 맡고, 부르는 자리를 이 뼈대가 만들지 않는다(그 장치가 제 자리에 건다).

뜨거운 커널(kernels.move · stages.after_move · stages.attack · brain2._cost_tail)은 곱 칸 넷만 읽는다. 장치들은 곱 칸에 *= 로 제 몫을 넣는다 → 커널의 고침 자리는 한 곳.
human_enabled가 꺼져 있으면 곱 칸은 늘 1.0이라 옛과 비트까지 같다(IEEE에서 x * 1.0 = x).

이 파일은 kernels.py를 불러오지 않는다(kernels.py가 이 파일의 칸 번호를 쓴다).
"""
import numpy as np

# ---- 설정 묶음 hum_p(저장 안 하는 세계 배열, float64) 칸 구간. 서로 번호가 안 겹치게 미리 나눠 둔다 ----
#   0 ~ 9 뼈대 · 시험용 | 10 ~ 39 몸 | 40 ~ 69 번식 | 70 ~ 99 호르몬 | 100 ~ 139 환경 · 세계 | 140 ~ 159 환경 가지 덧구간(hum-env가 100 ~ 124만으로 모자라 더함) | 160 ~ 169 몸 덧구간
(HU_ON, HU_TEST_MET, HU_TEST_SPD, HU_TEST_FRC, HU_TEST_BRN, HU_ADULT_AGE) = range(6)      # 9는 뼈대 예비
HU_WALK_EXP = 9       # 걷는 힘이 힘 곱(hm_frc)을 따르는 지수(hum_walk_exp · 0 또는 1 = 정비례 = 옛) — human_body.pack이 싣고 kernels.move가 읽는다
HU_BIRTH_GIFT, HU_JUV_SOLID, HU_FECUND = 6, 7, 8     # 번식 구간(40 ~ 69)이 차서 여기 둔다: 출산 때 한 번에 건넴 몫 · 미숙기 효율을 사체 · 고기에도 · 스텝당 잉태 확률(0 또는 1 = 안 씀)(human_repro.pack이 싣는다)
HU_BODY0, HU_BODY_END = 10, 40
HU_REPRO0, HU_REPRO_END = 40, 70
HU_HORM0, HU_HORM_END = 70, 100
HU_GRASP_K = HU_HORM0 + 22            # 호르몬 가지의 손 쥐기 반사가 사라지는 스텝 수 칸(= human_horm.HU_GRASP_STEPS — kernels는 human_horm을 못 불러와 번호를 여기에도 둔다 · human_horm이 같은지 확인한다)
HU_ENV0, HU_ENV_END = 100, 140
HU_ENV2_0, HU_ENV2_END = 140, 160       # 환경 가지(human_env)의 덧구간. 100 ~ 124만 환경 가지 몫이고 125 ~ 139는 세계 가지 몫이다
HU_BODY2_0, HU_BODY2_END = 160, 170     # 몸 가지(human_body)의 덧구간(10 ~ 39가 차서 더함 · 저장 안 하는 배열이라 늘려도 옛 체크포인트와 무관)
HU_HERB0, HU_HERB_END = 170, 180        # 약초 칸(herb_*): 환경 가지가 차서 뒤에 더함(저장 안 하는 배열). 일곱 칸 — 순서는 HU_HERB_* 이름대로
(HU_HERB_ON, HU_HERB_EFFECT, HU_HERB_HARM, HU_HERB_BITTER, HU_HERB_CAP, HU_HERB_RATE, HU_HERB_ENERGY) = range(HU_HERB0, HU_HERB0 + 7)
HU_REPRO2_0, HU_REPRO2_END = 180, 190  # 번식 가지(human_repro)의 덧구간: 40 ~ 69가 차서 뒤에 더함(저장 안 하는 배열 · 잉태 확률 유전자 · 출산 때 어미 사망)
N_HU = 190

# ---- 생애 눈금: max_age ↔ 85세 (1년 = max_age ÷ 85 스텝) ----
LIFE_YEARS = 85.0

# ---- 세계 배열 hm_tot(저장 안 하는 누계, float64): 뇌 몫 재기. human_enabled와 무관하게 늘 센다 ----
# 어른 = age >= repro_min_age. 기초 대사에서 잠 할인(after_move의 돌려받음)은 뺀다
HT_BASAL_AD, HT_BRAIN_AD, HT_BASAL_JUV, HT_BRAIN_JUV = range(4)
N_HT = 4

# ---- 세계 배열 hm_env(저장 안 하는 환경 신호, float64): 매 스텝 human_env.step이 다시 셈. reset_mults가 기본값으로 되돌린다 ----
HE_LIGHT, HE_TEMP = 0, 1          # [0] 빛 0 ~ 1(기본 1) · [1] 기온(기본 0 = 열중립). 2 ~ 7은 예비
N_HE = 8
HE_DEFAULTS = (1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0)


def pack_human_params(cfg) -> np.ndarray:
    """인간 재료 설정 묶음. 꺼져 있어도 같은 모양이고 HU_ON만 0이다. 장치별 칸은 각 파일의 pack이 채운다(제 구간 밖에 쓰지 않는다)."""
    p = np.zeros(N_HU, dtype=np.float64)
    p[HU_ON] = float(bool(cfg.human_enabled))
    p[HU_TEST_MET] = cfg.hum_test_met
    p[HU_TEST_SPD] = cfg.hum_test_spd
    p[HU_TEST_FRC] = cfg.hum_test_frc
    p[HU_TEST_BRN] = cfg.hum_test_brn
    p[HU_ADULT_AGE] = float(cfg.repro_min_age)       # 뇌 몫 재기의 어른 기준(켜짐과 무관)
    from . import human_body, human_env, human_horm, human_repro, human_world      # 지연 import(이 파일이 먼저 불러와진다)
    human_body.pack(cfg, p)
    human_repro.pack(cfg, p)
    human_horm.pack(cfg, p)
    human_env.pack(cfg, p)
    human_world.pack(cfg, p)
    p[HU_HERB_ON] = float(bool(cfg.herb_enabled))      # 약초는 human_enabled와 무관하게 켜진다(앓음 효과만 병 장치가 있어야 닿는다)
    p[HU_HERB_EFFECT] = cfg.herb_effect
    p[HU_HERB_HARM] = cfg.herb_harm
    p[HU_HERB_BITTER] = cfg.herb_bitter
    p[HU_HERB_CAP] = float(cfg.herb_cap)
    p[HU_HERB_RATE] = cfg.herb_rate
    p[HU_HERB_ENERGY] = cfg.herb_energy
    return p


def years(cfg, y: float) -> float:
    """사람 나이 y년을 스텝 수로: y × max_age / 85. (뒤 장치들이 사람 값을 스텝으로 옮길 때 쓴다)"""
    return y * cfg.max_age / LIFE_YEARS


def reset_mults(s, hu) -> None:
    """스텝 머리: 곱 칸 넷을 1로 되돌리고(시험 칸 hum_test_*가 1이 아니면 그 값으로) 환경 신호 hm_env를 기본값으로 되돌린다.
    human_enabled일 때만 world.step이 부른다. 곱 칸은 저장 안 하는 float64라 이 함수가 매번 처음부터 다시 쓴다."""
    s.hm_met[:] = hu[HU_TEST_MET]
    s.hm_spd[:] = hu[HU_TEST_SPD]
    s.hm_frc[:] = hu[HU_TEST_FRC]
    s.hm_brn[:] = hu[HU_TEST_BRN]
    s.hm_env[:] = HE_DEFAULTS
