"""상태 없는 난수.

(seed, stream, a, b) 네 정수를 섞어 값을 만든다. 내부 상태가 없으므로
스레드 수·호출 순서와 무관하게 같은 값이 나오고, 체크포인트에는 seed와 step만 있으면 된다.
"""
import math

import numpy as np
from numba import njit

_U = np.uint64
_C1 = _U(0x9E3779B97F4A7C15)
_C2 = _U(0xC2B2AE3D27D4EB4F)
_C3 = _U(0x165667B19E3779F9)
_M1 = _U(0xBF58476D1CE4E5B9)
_M2 = _U(0x94D049BB133111EB)
_S30 = _U(30)
_S27 = _U(27)
_S31 = _U(31)
_S11 = _U(11)
_INV53 = 1.0 / 9007199254740992.0

# 용도별 stream 번호 (값이 바뀌면 재현성이 깨지므로 고치지 말고 뒤에 덧붙인다)
S_INIT_POS = 1
S_INIT_GENOME = 2
S_FOOD = 3
S_PATCH = 4
S_NOISE = 5
S_MUT_W = 6
S_MUT_GENE = 7
S_BIRTH_POS = 8
S_RESEED = 9
S_PASSIVE = 10
S_ASSAY = 11
S_INIT_AGE = 12
S_BIRTH_ORDER = 13
S_SCENARIO = 14     # 각본의 재난(운석): 떨어지는 자리와 죽는 개체
S_FERTILE = 15      # 거름 땅에 나는 먹이의 자리
S_KIND = 16         # 먹이 종류와, 어느 종류가 독인지
S_ATTACK_ORDER = 17 # 공격을 처리하는 순서의 시작 칸(스텝마다 돌린다)
S_PERTURB = 18      # 노드 섭동: 은닉 뉴런의 출력을 흔드는 잡음 (개체 id, 스텝 × h_max + 뉴런 번호)
S_ANIMAL_POS = 19   # 동물이 나타나는 자리
S_WANDER = 20       # 동물의 떠돎
S_CHASE = 21        # 동물의 추격
S_CONFUSE = 22      # 동물을 헷갈리게 하는 것
S_MEAT = 23         # 고기(시체 먹이)
S_SHUFFLE = 24      # 처리 순서 섞기
S_SEX = 25          # 암수 정하기
S_ORNAMENT = 26     # 장식 형질
S_CROSS = 27        # 교배
S_PATHOGEN = 28     # 병원체
S_RESERVOIR = 29    # 병원체 보균 자리
S_SEX_SPARE = 30    # 암수용 예비
S_TASTE_GENE = 31   # 맛 배움 속도 유전자의 변이
S_SOC_GENE = 32     # 보고 배우기 속도 유전자의 변이
S_SOC_BLIND = 33    # 눈가림 대조의 모양 동전
S_TEACH_GENE = 34   # 보여 주기 강도 유전자의 변이
S_FEED_GENE = 35    # 먹이 대주기 유전자의 변이
S_NORM_IMPULSE = 36 # 떨리는 손의 구간 상태: (step // L, id)
S_NORM_NOISE = 37   # 엉뚱한 표시 잡음: (step, id)
S_NORM_MIX = 38     # 섞기의 옮김·위치: (step, 3 × id + k)
S_NORM_BLIND = 39   # 삼가기 눈가림 동전
S_ENERGY_NOISE = 40 # 제 에너지 감각 칸의 잡음: (개체 칸 i, step)
S_BODY_GENE = 41    # 몸 2.0 반사 유전자의 변이: (개체 id, 반사 칸 번호 = 샘 × 6 + 감각)
S_B2_GENE = 42      # 뇌 2.0 유전자의 변이 · 처음 값: (개체 id, 유전자 칸 번호)
S_B2_EXPLORE = 43   # 뇌 2.0 문의 탐색 잡음: (개체 id, 스텝 × 통로 수 + 통로)
S_B2_CLOCK = 44     # 뇌 2.0 사건 시계의 잡음: (개체 id, 스텝 × 시계 칸 수 + 칸)
S_BODY_SIG = 45     # 몸 쪽 감각의 무늬 서명: (개체 id, 칸) — 0~7 유전자 변이 · 8 발생 잡음 크기 변이 · 9~16 발생 잡음 · 17~24 처음 값
S_BODY_BLUR = 46    # 멀리 볼 때 보이는 서명의 흐림: (개체 id, (스텝 × 시야 칸 수 + 칸) × 서명 차원 + 차원)
S_PILE = 47         # 더미 장치: (일련번호 pile_tot[PT_SERIAL], 용도) — 0·1 옮겨진 더미의 자리 · 2 무작위 주인 · 3·4 흩어 돌려주는 먹이의 자리
S_B2_EXPAND = 48    # 뇌 2.0 펼침 층의 고정된 성긴 연결 표(세계 전체가 함께 쓴다 — 씨앗에서 다시 만든다): (구역 번호 × 2 + 0 순위 · 1 가중치, 칸 × 입력 수 + 입력). 47은 S_PILE
S_BUSH = 49         # 붙박이 열매 덤불: (덤불 번호 k, 용도) — 0·1 덤불의 x · y 자리. 48은 S_B2_EXPAND
S_B2_PLACE = 50     # 뇌 2.0 위치 어림(경로 적분)의 잡음: (개체 id, 스텝 × 2 + 0 거리 · 1 방향). 49는 S_BUSH
S_BUSH_ROT = 51     # 덤불 돌림(bush_rotate)의 순번 해시: (마디 번호 = step // bush_rotate, 덤불 번호 k). 상태 없는 해시라 난수 흐름이 아니다. 50은 S_B2_PLACE
S_EGG = 52          # 알 단속(egg_steps): 알 먹기 차례의 시작 칸 (step, 0). 상태 없는 해시. 51은 S_BUSH_ROT
S_PRED = 53         # 먹이사슬 포식자: 떠돎 (칸, 4 × 스텝 + 용도) · 들여온 자리 (스텝, 8 × 칸 + 용도)
S_PREY_BREED = 54   # 먹이사슬 초식 동물: 들여온 자리 (스텝, 8 × 칸 + 용도) · 나뉜 새끼 자리 (스텝, 8 × 칸 + 용도)
S_FC_MEAT = 55      # 쓰러진 포식자의 고기 자리 (일련번호 = 늘리기 전 C_FC_SOLO_KILLED + C_FC_PACK_KILLED, 2q · 2q+1)
S_MUT_B2 = 56       # 새 변이 모형(mut_model = 1) 뇌 2.0 유전자: (새 개체 id, 4 × 칸 번호 + 용도) — 0 일어남 · 1 크기(라플라스) · 2 기능 상실 쪽 쏠림 동전. 뜨거운 자리 해시는 (고정 열쇠, 이 용도, 2^40, 칸 번호)
S_MUT_OLD = 57      # 새 변이 모형 옛 유전체 가중치: (새 개체 id, 2 × 줄 번호 q + 용도) — 0 일어남 · 1 크기(라플라스). q는 copy_genome의 가중치 줄 번호
S_MUT_SPARE_A = 58  # 새 변이 모형용 예비(아직 안 씀 — 번호에 빈칸을 두지 않으려고 이름만 잡아 둔다)
S_MUT_SPARE_B = 59  # 새 변이 모형용 예비(아직 안 씀)

# 아래는 유성생식 묶음(evo-sex)이 덧붙인 용도(25~27 · 30은 위에서 예약돼 있던 것을 이 묶음이 처음 쓴다)
#   S_SEX(25): 성 배정 (개체 id, 0) · S_ORNAMENT(26): (개체 id, 0 orn · 1 pref_orn · 2 pref_voice 처음 값 · 3 · 4 · 5 변이)
#   S_CROSS(27): 옛 유전체 섞기에서 낱값 · 뉴런마다 어느 부모인가 (새끼 id, 칸 번호) · S_SEX_SPARE(30): 암컷의 짝 고르기 동전 (스텝, 어미 id)
S_NEUTRAL = 60      # 중립 표지: 처음 값 (개체 id, 2k) · 변이 (새끼 id, 2k + 1) · 새 변이 모형(mut_model = 1)의 변이 (새끼 id, 2^20 + 2k 일어남 · + 1 크기)
S_CROSS_B2 = 61     # 뇌 2.0 유전자 섞기: 블록의 시작 부모 (새끼 id, 블록 번호) · 교차 (새끼 id, 2^20 + 칸 번호)
# 인간 재료 — 번식(hum-repro): 66 ~ 69. 62 ~ 65는 몸 가지의 자리(합칠 때 채워진다)
S_HUM_MISCARRY = 66   # 임신 바탕 유산: (태아 id, 0 정해짐 동전 · 1 끝나는 시점) — 잉태 때만
S_HUM_TRAUMA = 67     # 임신 중 외상 유산 동전: (스텝, 태아 id) — 맞은 스텝에만 뽑는다
S_HUM_INBREED = 68    # 근친 어린 시절 사망 동전: (스텝, 개체 id) — F > 0인 어린 개체만 뽑는다
S_HUM_LACT = 69       # 수유 중 잉태 문턱 동전: (스텝, 어미 id) — 수유 중인 암컷이 잉태 조건을 채웠을 때만 뽑는다
# 인간 재료 — 호르몬(hum-horm) 구간 70 ~ 74. 71 ~ 74는 예비(번호에 빈칸을 두지 않으려고 이름만 잡아 둔다)
S_HUM_GRASP = 70          # 손 쥐기 반사 동전: (스텝, 아기 id) — 든 쪽이 놓거나 크게 다쳐 떨어뜨리려는 스텝에만 뽑는다(호르몬 장치가 켜져 있고 아기가 반사 나이일 때)
S_HUM_HORM_SPARE_1 = 71
S_HUM_HORM_SPARE_2 = 72
S_HUM_HORM_SPARE_3 = 73
S_HUM_HORM_SPARE_4 = 74

# 인간 재료 — 환경(hum-env) 용도 75 ~ 79(62 ~ 74는 몸 · 번식 · 호르몬 가지 몫이라 이 가지에는 없다 — 합친 뒤 빈 번호가 없어진다). 병원체는 예약된 S_PATHOGEN(28) · S_RESERVOIR(29)도 쓴다
S_HUM_ENV_DEATH = 75      # 병 · 영양 모자람 사망: (스텝, 개체 id) — 사망 위험을 한 번에 한 번만 뽑는다
S_HUM_ENV_SPOIL = 76      # 상한 먹이를 먹고 앓음: (스텝, 개체 id)
S_HUM_ENV_EACH = 77       # 환경에서 오는 병(hum_env_inf_y > 0일 때만): (스텝, 개체 id) — 앓지 않는 산 개체마다 한 번(옛 이름 S_HUM_ENV_SPARE_1)
S_HUM_ENV_SPARE_2 = 78    # 환경 가지 예비(아직 안 씀)
S_HUM_ENV_SPARE_3 = 79    # 환경 가지 예비(아직 안 씀)

# 인간 재료(plan-human.md): body 62 ~ 65 · repro 66 ~ 69 · horm 70 ~ 74 · env 75 ~ 79 · world 80 ~ 84. 아래는 world 구간(다른 가지의 62 ~ 79는 합칠 때 채워진다)
S_HUM_WORLD_PRED_GROUP = 80   # 무리 앞의 포식자가 그래도 덤비는 동전(hum_pred_p > 0일 때만): (포식자 칸 j, 스텝 × 4096 + 겨눈 개체 칸). 상태 없는 해시
S_HUM_WORLD_SPARE_1 = 81      # 세계 가지 예비(아직 안 씀 — 번호에 빈칸을 두지 않으려고 이름만 잡아 둔다)
S_HUM_WORLD_SPARE_2 = 82
S_HUM_WORLD_SPARE_3 = 83
S_HUM_WORLD_SPARE_4 = 84
S_HUM_FECUND = 85         # 주기당 잉태 확률의 동전(hum_fecund < 1일 때만): (스텝, 암컷 id) — 잉태 조건(에너지 · 나이 · 뇌 출력 · 번식 창)을 채운 스텝에만 뽑는다

S_BODY_CRY = 86           # 아픔 소리(body_pain_cry > 0일 때만): (스텝, 개체 id) — 이번 스텝에 맞은 산 개체마다 한 번. 상태 없는 해시라 분석 도구가 같은 동전을 다시 셀 수 있다
S_PRED_IMMIG = 87         # 포식자 느린 유입(pred_immig_p > 0일 때만): (스텝, 종 0 혼자 · 1 무리) — 그 종이 0마리인 스텝에만 뽑는다. 상태 없는 해시
S_TOOL = 88               # 도구(tool_enabled): 도구 번호 kk(돌이 먼저, 막대기가 그 뒤)의 자리 (kk, 0 x · 1 y). 상태 없는 해시
S_THROW = 89              # 던지기(throw_enabled): 던진 도구가 후보에 맞는가의 동전 (스텝, 던진 개체 칸 + 손 × max_agents). 상태 없는 해시
S_PRED_MOB = 90           # 함께 맞서기(pred_mob_p > 0): 맞은 포식자가 물러나는가의 동전 (포식자 칸 j, 스텝). 상태 없는 해시
S_OUT_RESEED = 91         # 출력 줄 다시 뽑기(시선 · 걷기 · 붙잡기를 새로 켜는 순간에만): (개체 id, 출력 번호 × h_max + 은닉 칸). 상태 없는 해시라 다른 난수에 안 닿는다
S_HUM_BIRTH_DEATH = 92    # 출산 때 어미 사망(hum_birth_death > 0일 때만): (스텝, 어미 id) — 출산마다 한 번. 상태 없는 해시
S_HERB = 93               # 약초(herb_enabled): 새 포기가 나는가와 자리 (스텝, 0 동전 · 1 x · 2 y). 상태 없는 해시. herb_enabled가 꺼지면 한 번도 안 뽑는다
S_LEARN_OFF = 94          # 평생 배움 끔(learn_off_frac > 0)의 개체별 표시: (개체 id, 0). 상태 없는 해시라 다른 난수에 안 닿는다

# 인간 재료 — 몸(hum-body · 62 ~ 65). 번식 62 ~ 69 · 호르몬 70 ~ 74 등 다른 가지의 번호는 계획서의 구간표를 따른다
S_HUM_FERT = 62            # 번식 창의 확률: (스텝, 개체 id) — 번식력 0 < f < 1일 때만 뽑는다
S_HUM_SEN = 63             # 노화의 직접 사망(hum_sen_h0 > 0일 때만): (스텝, 개체 id)
S_HUM_BODY_SPARE_1 = 64    # 몸 예비(아직 안 씀 — 번호에 빈칸을 두지 않으려고 이름만 잡아 둔다)
S_HUM_BODY_SPARE_2 = 65    # 몸 예비(아직 안 씀)

# 눈가림 동전의 (관찰자, 시연자) 묶음 키 = 관찰자 id × SOC_ID_STRIDE + 시연자 id. id < 2^32를 가정한다(상수는 이 한 곳에만 둔다)
SOC_ID_STRIDE = 1 << 32


@njit(cache=True, inline="always")
def _mix(z):
    z = (z ^ (z >> _S30)) * _M1
    z = (z ^ (z >> _S27)) * _M2
    return z ^ (z >> _S31)


@njit(cache=True, inline="always")
def hash_u64(seed, stream, a, b):
    z = _mix(_U(seed) + _C1)
    z = _mix(z ^ (_U(stream) * _C2))
    z = _mix(z + _U(a) * _C3)
    z = _mix(z ^ (_U(b) * _C1 + _C2))
    return z


@njit(cache=True, inline="always")
def soc_pair_key(oid, eid):
    """눈가림 동전의 b 인자: (관찰자 id, 시연자 id) 쌍마다 다른 값(id < 2^32이면 겹치지 않는다)."""
    return _U(oid) * _U(SOC_ID_STRIDE) + _U(eid)


@njit(cache=True, inline="always")
def u01(seed, stream, a, b):
    """[0, 1) 균등."""
    return (hash_u64(seed, stream, a, b) >> _S11) * _INV53


@njit(cache=True, inline="always")
def normal(seed, stream, a, b):
    """표준 정규 (Box-Muller)."""
    z = hash_u64(seed, stream, a, b)
    u1 = ((z >> _S11) + 0.5) * _INV53
    z2 = _mix(z + _C1)
    u2 = (z2 >> _S11) * _INV53
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(6.283185307179586 * u2)


@njit(cache=True)
def randint(seed, stream, a, b, n):
    """[0, n) 정수."""
    return int(u01(seed, stream, a, b) * n)


@njit(cache=True, inline="always")
def laplace(seed, stream, a, b):
    """표준 라플라스(양쪽 지수 분포 · 평균 0 · 척도 1 · 분산 2). 역변환: u < 1/2이면 ln(2u), 아니면 −ln(2(1−u))."""
    u = u01(seed, stream, a, b)
    if u < 0.5:
        t = 2.0 * u
        if t < 1e-300:
            t = 1e-300
        return math.log(t)
    t = 2.0 * (1.0 - u)
    if t < 1e-300:
        t = 1e-300
    return -math.log(t)
