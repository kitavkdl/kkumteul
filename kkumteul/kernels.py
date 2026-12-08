"""numba 커널. 상태는 numpy 배열 묶음(State)이고 계산은 여기서 한다.

재현성 규칙
- 병렬(prange) 커널은 자기 개체 칸에만 쓴다. 합계는 순차 커널에서만 낸다.
- fastmath를 쓰지 않는다.
- 난수는 rng의 상태 없는 해시만 쓴다.
- 대사 에너지가 늘어나는 길은 먹기와 명시적 주입(처음·재주입)뿐이다. 충돌·경계는 에너지를 건드리지 않는다.
"""
import math
from collections import namedtuple

import numpy as np
from numba import njit, prange

from .config import (M_JAW, ACT_ATTACK, ACT_CARRY, ACT_DEPOSIT, BOUT_SPARE, ACT_GIVE, ACT_REPRO, ACT_SIG0, ACT_SIG1, ACT_THRUST, ACT_TURN, FIRST_MEALS, N_NORM_IN, N_REWARD, NM_OXT,
                     N_TASTE_IN, N_TASTE_VIS, SOC_BLIND, SOC_INERT, SOC_MODES, SOC_WHAT, TASTE_VAL, TASTE_VIS,
                     TEACH_ANY, TEACH_COSTONLY, TEACH_DRIFT, TEACH_KNOWER, TEACH_MODES, TEACH_WHENS, WHEN_MEAL)
from .human_eat import DN_HERB_ILL, DN_HERB_WELL, HU_DIS_ON, HU_NUT_ON, N_DN, eat_hook as _hum_eat_hook, milk_fill as _hum_milk_fill      # 인간 재료 — 환경: 먹을 때의 갈고리(kernels를 안 불러온다)
from .human import HE_DEFAULTS, HT_BASAL_AD, HT_BASAL_JUV, HT_BRAIN_AD, HT_BRAIN_JUV, HU_ADULT_AGE, HU_BIRTH_GIFT, HU_FECUND, HU_GRASP_K, HU_HORM0, HU_HERB_BITTER, HU_HERB_EFFECT, HU_HERB_HARM, HU_JUV_SOLID, HU_ON, HU_WALK_EXP, N_HE, N_HT, pack_human_params   # 인간 재료 뼈대(kernels를 안 불러온다)
from .human_repro import (HRT_BIRTH_DEATH, HU_BIRTH_DEATH, HU_FECUND_EXP, HU_FECUND_GENE, HU_CARRY_AGE, HU_CARRY_ON, HU_CARRY_REACH, HU_DROP_WOUND, HU_DRY, HU_GEST, HU_INBREED_AGE, HU_INBREED_K, HU_INBREED_ON, HU_INFANT_LOAD,   # 인간 재료 번식(kernels를 안 불러온다)
                          HU_LACT_AMEN, HU_LACT_ON, HU_LACT_PRL, HU_MILK1, HU_MILK2, HU_MILK_LOSS, HU_MILK_SWITCH, HU_MISC_HIT, HU_MISCARRY, HU_PREG_LOSS,
                          HU_PREG_ON, HU_PREG_STARVE, HU_RMR_BRAIN, HU_TRI1, HU_TRI2, HU_TRI3, HU_WEAN, N_HRT, HRT_BIRTH, HRT_CONCEIVE, HRT_FATE_MISC,
                          HRT_GEST_LOSS, HRT_INBRED_DEATH, HRT_MILK, HRT_MILK_LOSS, HRT_MISC_BASE, HRT_MISC_HIT, HRT_MISC_STARVE, HRT_MOM_DIED)
from .human_body import HU_SW, SW_FERT, fertility, size_mult as _hum_size   # 인간 재료 — 몸의 번식 창(human_body는 kernels를 안 불러온다)
from .visionmap import sec_bin
from .rng import (S_MUT_OLD, laplace, S_BIRTH_ORDER, S_BIRTH_POS, S_ENERGY_NOISE, S_FOOD, S_KIND, S_INIT_AGE, S_INIT_GENOME, S_INIT_POS, S_MUT_GENE,
                  S_MUT_W, S_NOISE, S_PASSIVE, S_PATCH, S_RESEED, S_SOC_BLIND, S_CROSS, S_CROSS_B2, S_NEUTRAL, S_ORNAMENT, S_SEX, S_SEX_SPARE, S_HUM_FERT,
                  S_SOC_GENE, S_TASTE_GENE, S_TEACH_GENE, S_FEED_GENE, normal,
                  S_HUM_BIRTH_DEATH, S_HUM_FECUND, S_HUM_GRASP, S_HUM_INBREED, S_HUM_LACT, S_HUM_MISCARRY, S_HUM_TRAUMA,
                  soc_pair_key, u01)

# ---- 상태 묶음 ----
AGENT_FIELDS = [
    # (이름, dtype, 뒤 차원, 저장 여부)
    ("alive", np.bool_, (), True),
    ("ids", np.int64, (), True),
    ("parent", np.int64, (), True),
    ("gen", np.int32, (), True),
    ("tag", np.int32, (), True),
    ("birth_step", np.int64, (), True),
    ("x", np.float64, (), True),
    ("y", np.float64, (), True),
    ("vx", np.float64, (), True),
    ("vy", np.float64, (), True),
    ("heading", np.float64, (), True),
    ("energy", np.float64, (), True),
    ("age", np.int32, (), True),
    ("n_off", np.int32, (), True),
    ("eaten", np.float64, (), True),
    ("touch", np.float32, (), True),
    ("ate", np.float32, (), True),
    ("n_hidden", np.int32, (), True),
    ("sigma", np.float32, (), True),
    ("color", np.float32, ("3",), True),
    ("Win", np.float32, ("I", "H"), True),    # 입력 j -> 은닉 k
    ("Wrec", np.float32, ("H", "H"), True),   # 은닉 j -> 은닉 k
    ("bh", np.float32, ("H",), True),
    ("Wout", np.float32, ("O", "H"), True),   # 은닉 k -> 출력 o
    ("bout", np.float32, ("O",), True),
    ("h", np.float32, ("H",), True),
    # 2단계 유전자: 보상 가중치, 학습률, 뉴런별 가소성
    ("rw", np.float32, ("NR",), True),
    ("eta", np.float32, (), True),
    ("alpha", np.float32, ("H",), True),
    # 2~3단계 평생 상태(태어날 때 0). PI·PH·NP·ND는 마음이 꺼져 있으면 1이다
    ("horm", np.float32, ("4",), True),       # 허기, 스트레스, 도파민, 지루함
    ("mod", np.float32, (), True),            # 이번 스텝의 학습 조절 신호
    ("exp_r", np.float32, (), True),          # 기대 보상
    ("e_prev", np.float64, (), True),
    ("fatigue", np.float32, (), True),
    ("asleep", np.float32, (), True),
    ("epost", np.float32, ("PH",), True),
    ("epre_h", np.float32, ("PH",), True),
    ("epre_in", np.float32, ("PI",), True),
    ("Hin", np.float32, ("PI", "PH"), True),  # 살면서 배운 것(입력 -> 은닉)
    ("Hrec", np.float32, ("PH", "PH"), True),
    ("proto", np.float32, ("NP", "ND"), True),
    ("link", np.float32, ("NP", "NP"), True),
    ("last_proto", np.int32, (), True),
    ("sig", np.float32, ("2",), True),        # 지난 스텝에 낸 신호
    # 노드 섭동(perturb_sigma > 0)의 연결별 흔적: 무엇이 들어올 때 어느 뉴런을 흔들었는가. EI·EH는 꺼져 있으면 1이다
    ("elig_in", np.float32, ("EI", "EH"), True),
    ("elig_rec", np.float32, ("EH", "EH"), True),
    ("a_held", np.int32, (), True),           # 든 물건의 먹이 칸 번호(-1이면 빈손)
    ("a_held2", np.int32, (), True),          # 둘째 손(hand2_enabled)이 든 물건의 먹이 칸 번호(-1이면 빈손). 물건만 든다(아기는 첫째 손만)
    ("taste_m", np.float32, ("2",), True),    # 맛 기억: +로 보이는 먹이, -로 보이는 먹이(-1~+1, 태어날 때 0)
    ("taste_g", np.float32, (), True),        # 맛 배움 속도 유전자: taste_rate에서 벗어난 몫(물려받음, 장치 꺼지면 안 쓰임)
    ("soc_g", np.float32, (), True),          # 보고 배우기 속도 유전자: 0이면 안 배움(물려받음, 장치 꺼지면 안 쓰임)
    ("show_g", np.float32, (), True),         # 보여 주기 강도 유전자: 0이면 안 보여 줌(물려받음, 장치 꺼지면 안 쓰임)
    ("feed_g", np.float32, (), True),         # 먹이 대주기 강도 유전자: 0이면 안 건넴(물려받음, 장치 꺼지면 안 쓰임)
    # 규범의 씨앗(평생 상태, 유전체가 아니다. 기본값이면 해시에 안 들어간다)
    ("mark_t", np.int32, (), True),           # 표시가 마지막으로 붙은 스텝(−1이면 없음). 밝기는 이 시각에서 계산한다
    ("pun_t", np.int32, (), True),            # 마지막으로 벌 받은 스텝(−1이면 없음)
    ("mem", np.float32, (), True),            # 삼가기 기억 [0, 1]
    ("loot", np.float64, (), True),           # 노획물 털이(norm_loot_steps): 쳐서 얻어 아직 창 안에 있는 에너지(몸의 에너지에 들어 있다)
    ("loot_t", np.int32, (), True),           # 그 노획물을 빈손에서 처음 얻은 스텝(−1이면 없음)
    # 몸 2.0(body_enabled가 꺼져 있으면 늘 0 — 기본값이면 해시에 안 들어간다). reflex만 유전체, 나머지는 평생 상태
    ("musc_a", np.float32, ("9",), True),     # 근육 아홉의 일하는 몫
    ("musc_f", np.float32, ("9",), True),     # 근육 아홉의 지친 몫
    ("nm", np.float32, ("5",), True),         # 호르몬 수치 다섯(도파민 · 세로토닌 · 노르아드레날린 · 옥시토신 · 코르티솔)
    ("reflex", np.float32, ("5", "6"), True), # 반사 유전자: 분비샘 다섯 × 몸 감각 여섯(통증 · 허기 · 먹음 · 닿음 · 피로 · 추위)
    ("pain", np.float32, (), True),           # 통증 수치
    ("hurt", np.float32, (), True),           # eat가 적는 이번 스텝 독 아픔(다음 body_sense가 읽고 지운다)
    ("temp_ref", np.float32, ("2",), True),   # [0] 온도 적응 기준, [1] 지난 스텝 끝에 적어 둔 추위
    ("bal", np.float32, ("2",), True),        # 평형: 지난 방향 · 지난 빠르기
    ("since", np.float32, ("2",), True),      # 끼니 뒤 · 아픔 뒤 스텝
    ("da_avg", np.float32, (), True),         # 깔린 도파민 평균(body_gate)
    # 몸 2.0 물결 1.5 몸 쪽 감각 다섯(스위치가 모두 꺼져 있으면 늘 기본값 — 해시에 안 들어간다). 설계 docs/body2.md "물결 1.5"
    ("sig_g", np.float32, ("8",), True),      # 무늬 서명 유전자(유전, 변이). body_sig
    ("sig_ng", np.float32, (), True),         # 서명 발생 잡음의 크기(유전). body_sig
    ("bsig", np.float32, ("8",), True),       # 겉으로 드러난 서명 = 유전자 + 발생 잡음(평생 고정). 이름이 sig가 아닌 것은 sig가 지난 신호 둘이라서
    ("see_slot", np.int32, ("S",), True),     # 보이는 개체: 방위 칸마다 가장 가까운 개체의 칸 번호(없으면 −1 — 측정용). body_sig 또는 body_face
    ("see_c", np.float32, ("S",), True),      # 그 개체의 가까움(없으면 0)
    ("see_sig", np.float32, ("S", "8"), True),    # 보이는 서명(멀수록 흐림). body_sig
    ("see_face", np.float32, ("S", "3"), True),   # 보이는 표정. body_face
    ("face", np.float32, ("3",), True),       # 표정 색: 통증 · 두려움 · 공격 각성. body_face
    ("lost", np.float32, (), True),           # 지난 스텝에 맞아 잃은 에너지. body_amount 또는 body_dir
    ("hit_in", np.float32, ("S1",), True),    # 방위 칸(시야 S칸 + 시야 밖 1칸)마다 맞아 잃은 에너지. body_dir
    ("touch_in", np.float32, ("S1",), True),  # 방위 칸마다 닿음(1). body_dir
    ("ctc_bear", np.float32, ("4",), True),   # [닿은 쪽 cos, sin, 맞은 쪽 cos, sin](제 몸 기준 단위 벡터, 없으면 0). body_dir
    ("pain_new", np.float32, ("2",), True),   # 지난 body_sense에서 통증에 실제로 더해진 양 [맞음 몫, 독 몫]. body_amount
    ("e_last", np.float64, (), True),         # 지난 body_sense 때의 내 에너지. body_own
    ("held_last", np.float32, (), True),      # 지난 body_sense 때 든 것의 값. body_own
    ("own", np.float32, ("3",), True),        # [에너지 변화, 든 것의 값, 든 것의 값 변화]. body_own
    ("hit_tr", np.float32, (), True),         # 최근 침 흔적(남을 친 스텝에 1, 스텝마다 줄어듦). body_see_hit 또는 짝 거절(bush_twokey_open)일 때만 오르고, 아니면 늘 0
    # 알 단속(egg_steps > 0 — egg.py). 꺼져 있으면 늘 기본값이라 해시에 안 들어간다. 알인 칸은 alive = False이고 egg_t > 0이다
    ("egg_t", np.int32, (), True),            # 알로 남은 스텝(0 = 알 아님)
    ("egg_sig", np.float32, ("8",), True),    # 알인 동안 맡겨 둔 제 드러난 서명(그동안 bsig 칸에는 어미의 서명이 보인다 — 깰 때 되돌린다)
    ("hit_hold", np.float32, ("3",), True),   # brain2_hit_hold: [남은 스텝, 맞은 쪽(세계 각), 아픔]. 꺼져 있으면 늘 0
    ("held_in", np.float32, ("2",), False),   # brain2_hit_hold: 이번 스텝에 묶을 [아픔, 방위 칸](아픔 0 = 없음)
    ("say_prev", np.float32, (), True),       # 앞 스텝에 낸 소리 크기(brain2_sc_sound — 새로 커진 몫만 들린다). 꺼져 있으면 늘 0
    ("hnew", np.float32, ("H",), False),
    ("obs", np.float32, ("I",), False),
    ("act", np.float32, ("O",), False),
    ("dispx", np.float64, (), False),
    ("bite_stun", np.uint8, (), False),       # hit_stops_eat: 지난 스텝에 맞아 이번 스텝에 못 먹는다(스텝 머리에 닿음에서 다시 적는다)
    ("dispy", np.float64, (), False),
    ("a_hit", np.int32, (), False),           # 이번 스텝에 친 동물 칸(-1이면 없음)
    ("huddle_cut", np.float64, (), False),    # 이번 스텝 기초 대사를 줄이는 비율(뭉쳐 자기, 겨울 밖이면 0)
    ("syn_off", np.float64, (), False),       # 유지비를 안 내는 시냅스 수(뇌 2.0 겉질 가지치기가 잘라 낸 수 — brain2_ctx가 스텝마다 적는다. 가지치기가 꺼져 있으면 늘 0)
    # 측정용 개체별 계수(태어날 때 0, 저장하지 않는다)
    ("n_meal", np.int32, (), False),          # 먹은 알 수
    ("n_poison", np.int32, (), False),        # 그 가운데 독
    ("n_poison10", np.int32, (), False),      # 첫 FIRST_MEALS끼 가운데 독
    # 보고 배우기용(태어날 때 0, 저장하지 않는다)
    ("meal_k", np.int8, (), False),           # 이번 스텝에 먹은 끼니의 보이는 모양 칸(0/1, 끼니가 없으면 0)
    ("meal_o", np.float32, (), False),        # 그 끼니의 결과(독 -1, 아니면 +1)
    ("n_seen", np.int32, (), False),          # 본 끼니 수
    ("n_seen_poison", np.int32, (), False),   # 그 가운데 독
    ("n_seen_kin", np.int32, (), False),      # 그 가운데 가까운 피붙이의 끼니
    ("seen_age_sum", np.int64, (), False),    # 본 시연자의 나이 합
    # 부모의 학습 보조 투자용(저장하지 않는다). know_age의 "아직 모름"은 −1이라 HASH_DEFAULTS가 채운다
    ("know_age", np.int32, (), False),        # 독 모양을 처음 "안" 나이(−1이면 아직 모름)
    ("know_src", np.int8, (), False),         # 그 앎을 만든 사건의 출처(1 자기 끼니, 2 부모, 3 부모 아닌 친족, 4 비친족)
    ("n_seen_par", np.int32, (), False),      # 부모의 끼니를 본 수
    ("n_seen_par_poison", np.int32, (), False),   # 그 가운데 독
    ("n_taught", np.int32, (), False),        # 보여 주기 boost가 붙은 관찰 수
    ("n_taught_knower", np.int32, (), False),     # 그 가운데 시연자가 독을 아는 쪽이었던 수
    ("par_near_steps", np.int32, (), False),  # 부모가 곁이었던 스텝 수
    ("par_alive_steps", np.int32, (), False), # 부모가 산 스텝 수
    ("juv_alive_steps", np.int32, (), False), # 미숙기를 센 스텝 수
    ("adult_near_sum", np.int64, (), False),  # 곁의 부모 아닌 어른 이웃 수의 합
    ("par_slot", np.int32, (), False),        # 스크래치: 부모의 산 칸(−1이면 없음)
    ("jscr_i", np.int32, (), False),          # 스크래치(정수)
    ("jscr_d", np.float64, (), False),        # 스크래치(실수)
    ("tflag", np.int8, (), False),            # 스크래치: 이번 스텝 보여 주기 표시
    # 규범의 씨앗 계수용(저장하지 않는다). 피해자 칸·id는 −2 = 미지(이어 읽은 직후·주입·재사용), −1 = 없음(sig·잡음)
    ("mark_vslot", np.int32, (), False),      # 이 표시의 피해자 칸
    ("mark_vid", np.int64, (), False),        # 이 표시의 피해자 id(칸이 다른 개체로 바뀌었는지 가린다)
    ("mark_pun", np.int8, (), False),         # 이 표시 에피소드 안에 벌 받았는가(0/1, 2 = 이어 읽기 전에 붙어 모름)
    ("pun_role", np.int8, (), False),         # 벌 받았을 때 집행자의 역할(0 2자, 1 3자 친족, 2 3자 남, −1 없음)
    # 되치기 계수용(저장하지 않는다, 계수가 켜졌을 때만 쓴다). −1 = 기록 없음(이어 읽은 직후도)
    ("hitby_id", np.int64, (), False),        # 마지막으로 나를 친 개체의 id
    ("hitby_t", np.int64, (), False),         # 그 스텝
    ("hitby_own", np.int64, (), False),       # 맞을 때의 내 id(칸이 다른 개체로 바뀌면 기록을 안 쓴다)
    # 때 맞춤(sync_prey)·손 신호 칸(저장하지 않는다). 울림은 sig가 아니라 own_sig로 판정한다: 측정 도구의 "들을 값 섞기"는
    # 스텝 사이에 sig를 뒤섞는다. 이어 읽으면 World.load_arrays가 sig로 채운다
    ("own_sig", np.float32, ("2",), False),   # 제가 지난 스텝에 낸 신호
    ("own_sig_id", np.int64, (), False),      # 그 값을 낸 개체의 id(칸의 개체가 바뀌었으면 지난 신호를 0으로 본다, −1 = 없음)
    ("sync_pulse", np.int8, (), False),       # 이번 스텝에 sync_channel이 울렸는가(after_think가 적는다)
    ("sync_near", np.int32, (), False),       # 이번 스텝에 곁이었던 사냥감 칸(−1이면 없음)
    ("sync_want", np.float64, (), False),     # 이번 스텝에 바란 한 입(sync_bite × 값, 빈 자리·몸에 잘리기 전)
    ("sync_take", np.float64, (), False),     # 이번 스텝에 얻은 한 입
    ("sync_take_id", np.int64, (), False),    # 그 한 입을 얻은 개체의 id(−1이면 없음 — 같은 스텝에 죽고 칸이 다시 쓰여도 가릴 수 있게)
    ("thr", np.int32, ("2",), False),         # 던지기(throw_enabled): 이번 스텝에 (첫째 · 둘째) 손에서 던져진 도구의 먹이 칸(−1이면 없음). carry · carry2가 적고 tool.throw_pass가 읽는다
    ("hand_sig", np.float32, ("2",), False),  # 손 신호 칸: 다음 스텝에 낼 신호(NaN이면 뇌 출력 그대로). sig_hand_enabled일 때만 읽는다
    ("jaw_ok", np.int8, (), False),           # 이번 스텝 턱 문이 열렸는가(body_act가 적는다, 기본 1). 안 저장: 매 스텝 body_act가 다시 정한다
    # 맞은 기록 긁개(안 저장: 같은 스텝 안에서 attack · attack_animals가 적고 스텝 끝 body_inherit가 저장 필드로 옮긴다). note_hit 참고
    ("hit_t", np.int64, (), False),           # 마지막으로 맞은 스텝(−1이면 없음)
    ("hit_amt", np.float64, (), False),       # 그 스텝에 맞아 잃은 에너지 합
    ("hit_dx", np.float64, (), False),        # 맞은 쪽(맞은 개체에서 본 친 것의 자리) 벡터의 에너지 가중 합
    ("hit_dy", np.float64, (), False),
    # 새 변이 모형(mut_model): 낳은 부모의 출생 시점 나이(처음 개체 · 옛 체크포인트는 0). 부모 나이 배율이 변이 자리(brain2_inherit · body_inherit)까지 가져간다.
    # 저장하지만 mut_model = 0이면 해시에 안 넣는다(world.state_hash — 옛 해시와 같게)
    ("page_m", np.int32, (), True),
    # 유성생식 · 성선택 · 중립 표지(evo-sex · 설정이 꺼져 있으면 기본값 그대로라 해시에 안 든다). 읽는 법 config.py의 같은 이름 묶음
    ("sex", np.int8, (), True),               # 0 무성 · 1 암 · 2 수
    ("father", np.int64, (), True),           # 아비의 id(없으면 −1)
    ("father_age", np.int32, (), True),       # 짝짓는 순간 아비의 나이(없으면 0 — 변이의 부모 나이 효과가 읽는다)
    ("n_sire", np.int32, (), True),           # 아비로서 낳은 새끼 수(수컷 번식 성공의 쏠림을 재는 데 쓴다)
    ("orn", np.float32, (), True),            # 장식 유전자(0 이상, 암수 모두 물려받고 수컷만 드러낸다)
    ("pref_orn", np.float32, (), True),       # 암컷의 선호 유전자: 보이는 장식에 대한 가중(음수도 된다)
    ("pref_voice", np.float32, (), True),     # 암컷의 선호 유전자: 목소리 자취에 대한 가중(음수도 된다)
    ("voice_tr", np.float32, (), True),       # 목소리 · 말 자취: 요 근래 낸 소리와 말의 지수 이동 평균(유전자가 아니라 행동)
    ("hit_step", np.int64, (), True),         # 수컷에게 마지막으로 맞은 스텝(수컷끼리 겨루기. −1이면 없음)
    ("neu", np.float32, ("NU",), True),       # 중립 표지 유전자(neutral_n칸, 0이면 한 칸짜리 0)
    # 인간 재료 신호 칸 아홉(hum-base가 선언 · 모두 float32 · 기본 0이라 꺼진 세계에서는 해시에 안 든다 · 새끼에게 물려주지 않는다). 스텝을 넘어 전달되는 신호라 저장한다.
    # 읽고 쓰는 장치는 괄호. 설계 runs/wk/plan-human.md, 구현 human*.py
    ("hm_musc", np.float32, (), True),        # 근육량(0 = 아직 안 정함 · 몸)
    ("hm_wound", np.float32, (), True),       # 상처 0 ~ 1(몸)
    ("hm_T", np.float32, (), True),           # 테스토스테론 0 ~ 1(호르몬)
    ("hm_prl", np.float32, (), True),         # 프로락틴 0 ~ 1(호르몬)
    ("hm_sick", np.float32, (), True),        # 앓음 0 ~ 1(환경)
    ("hm_suck", np.float32, (), True),        # 직전 스텝에 젖을 물린 / 빤 양(번식)
    ("hm_birth", np.float32, (), True),       # 직전 스텝에 낳았으면 1(번식)
    ("hm_inf", np.float32, (), True),         # 직전 스텝에 아기와 닿아 있던 정도 0 ~ 1(번식)
    ("hm_win", np.float32, (), True),         # 직전 스텝의 이김(+) / 짐(−)(호르몬)
    ("hm_imprint", np.float32, ("8",), True),   # 낳아 준 개체의 서명 사본(태어난 뒤 몇 스텝 안에 한 번 각인 · 0 = 아직 없음 · 호르몬)
    # 인간 재료 — 환경(hum-env): 저장 칸 둘. 기본 0이라 꺼진 세계에서는 해시에 안 든다 · 새끼에게 물려주지 않는다
    ("hm_imm", np.float32, (), True),         # 면역 0 ~ 1(나은 뒤 1 → 천천히 내려감 · 환경)
    ("hm_nut", np.float32, ("2",), True),     # 몸 영양 저장고 둘 − 1(0 = 가득 · −1 = 바닥) [0] 동물성에 많은 것 [1] 식물성에 많은 것(환경)
    ("hm_soc", np.float32, (), True),         # 평생 평균: 둘레에 다른 깨어 있는 어른이 있던 스텝의 몫(세계 · hum_life_stat일 때만 갱신)
    ("hm_scar", np.float32, (), True),        # 낫지 않는 상처 몫 0 ~ 1(몸 · hm_wound의 바닥값)
    # 인간 재료 곱 칸 넷(저장 안 함 · 기본 1 · human_enabled이면 human.reset_mults가 매 스텝 머리에서 1로 되돌린다). move · after_move · attack · 뇌 2.0 값이 읽는다
    ("hm_met", np.float64, (), False),        # 기초 대사 곱
    ("hm_spd", np.float64, (), False),        # 속도 상한 곱
    ("hm_frc", np.float64, (), False),        # 힘 곱(추력 · 치기 피해)
    ("hm_brn", np.float64, (), False),        # 뇌 값 곱(옛 뇌 c_brain · 가소성 plast_cost · 뇌 2.0 값)
    # 호르몬 가지가 스텝 머리에 저장 칸에서 다시 셈해 두는 값(저장 안 함 · 감각 · 뇌 · 분비 단계가 같은 스텝 안에서 읽는다)
    ("hm_out", np.float64, ("10",), False),   # 분비 반사 가산 항 다섯(도파민 · 세로토닌 · 노르아드레날린 · 옥시토신 · 코르티솔) · 돌봄 보상 · 어미 냄새 충동 cos · sin · 들은 울음 · 굶주림 각성(오렉신)
    ("hm_sns", np.float64, ("3",), False),    # 뇌 입력 빈칸 셋: 친족 단서 · 어미 냄새 방위 cos · sin(× 가까움)
    # 인간 재료 — 번식(hum-repro) 저장 칸. 뜻은 human_repro.py 머리말. 모두 저장 · 기본값이면 해시에 안 든다
    ("hm_gest", np.int32, (), True),          # 태아 칸의 남은 임신 스텝(0 = 태아 아님). 태아 칸은 alive = False · egg_t = −1
    ("hm_mom", np.int64, (), True),           # 태아 칸의 어미 id(−1)
    ("hm_link", np.int32, (), True),          # 태아 칸 = 어미 칸 + 1 · 임신 중인 어미 = 태아 칸 + 1(0 = 없음)
    ("hm_mc", np.int32, (), True),            # 태아 칸: 이 임신이 끝나기로 정해진 남은 스텝 문턱(0 = 바탕 유산 없음)
    ("hm_lact", np.int32, (), True),          # 출산 뒤 젖이 나올 수 있는 남은 스텝
    ("hm_lsuck", np.int32, (), True),         # 마지막으로 젖을 물린 뒤 "최근"인 남은 스텝
    ("hm_hold", np.int32, (), True),          # 든 아기 칸 + 1(0 = 안 듦)
    ("hm_by", np.int32, (), True),            # 나를 든 개체 칸 + 1(0 = 안 들림)
    ("gr_hold", np.int32, (), True),          # 붙잡기(aim_grab): 내가 잡은 개체 칸 + 1(0 = 안 잡음 · −1 = 이번 스텝에 뿌리쳐짐)
    ("gr_by", np.int32, (), True),            # 나를 잡은 개체 칸 + 1(0 = 안 잡힘)
    ("hm_gp", np.int64, ("4",), True),        # 조부모 id 넷(−1)
    ("hm_F", np.float32, (), True),           # 근친 계수 F(0)
    ("hw_near", np.float32, (), False),       # 둘레의 깨어 있는 다른 어른 수(저장 안 함 · 세계 가지가 스텝 머리에 셈 · 포식자 규칙 · 평생 통계가 읽는다)
    ("hm_cap", np.float64, (), False),        # 에너지 저장 상한 곱(몸 · hum_growth_store · 기본 1 → e_max × 1)
    ("ate_bad", np.float32, (), True),        # 이번 스텝에 독 끼니를 먹었으면 taste_act_nolike(다음 스텝의 뇌가 좋아함을 깎는다). 꺼져 있으면 늘 0
    # 평생 배움 끔(learn_off_frac — learn_off.py). 개체 id에서 다시 셈하는 0/1이라 저장 · 해시에 안 넣는다. 꺼진 세계에서는 늘 0
    ("learn_off", np.int8, (), False),
    # 뇌 2.0(brain2_enabled가 꺼져 있으면 (max_agents, 1)의 0 — 기본값이면 해시에 안 들어간다). 칸 자리는 brain2.py의 배치표가 정한다
    ("b2", np.float32, ("B2",), True),        # 개체마다 뇌 2.0 평생 상태 한 줄
    ("b2g", np.float32, ("B2G",), True),      # 개체마다 뇌 2.0 유전자 한 줄
]
FOOD_FIELDS = [
    ("fx", np.float64, True),
    ("fy", np.float64, True),
    ("f_alive", np.bool_, True),
    ("f_energy", np.float64, True),
    ("f_kind", np.int8, True),       # 먹이 종류 0/1, 2는 늘 먹을 수 있는 것(사체), 3은 고기(쓰러진 사냥감)
    ("f_born", np.int64, True),      # 놓인 스텝(상한에서 가장 오래된 것을 고를 때, 부패의 나이를 셀 때 쓴다)
    ("f_holder", np.int32, True),    # 이 물건을 든 개체 칸(-1이면 아무도 들지 않음)
    ("f_dropped", np.int8, True),    # 1이면 들판을 떠난 적 있는 물건(들 때 켜고, 내려놓아도 1로 남는다)
    # 더미(KIND_PILE) 전용. 더미가 아닌 먹이는 _place_food가 기본값(−1, −1, 0, 0)으로 둔다. 뇌 · 감각은 읽지 않는다
    ("f_owner", np.int64, True),     # 더미를 쌓은 개체의 id(더미에 보태는 쪽을 가르는 데 쓴다). −1이면 더미 아님
    ("f_otag", np.int64, True),      # 측정용 주인 꼬리표(보통 f_owner와 같다. pile_owner_random이면 쌓은 개체가 아닌 아무 산 개체)
    ("f_ax", np.float64, True),      # 더미를 쌓은 자리(닻). 보통은 먹이 자리와 같고, 더미가 옮겨지는 대조 팔에서만 다르다
    ("f_ay", np.float64, True),
]
# 동물(사냥감 등). 개체·먹이와 따로 늘 max_animals칸이고, 산 칸만 뜻이 있다
ANIMAL_FIELDS = [
    # (이름, dtype, 저장 여부)
    ("an_alive", np.bool_, True),
    ("an_kind", np.int8, True),       # 동물 종류(animals.ANIMAL_*)
    ("an_x", np.float64, True),
    ("an_y", np.float64, True),
    ("an_heading", np.float64, True),
    ("an_hp", np.float64, True),      # 남은 체력
    ("an_energy", np.float64, True),  # 몸에 든 에너지(쓰러지면 고기가 된다). 장부에서는 세계 안의 에너지다
    ("an_tx", np.float64, True),      # 떠도는 목적지
    ("an_ty", np.float64, True),
    ("an_timer", np.int32, True),     # 0보다 크면 목적지 둘레를 맴도는 중(남은 스텝), 0이면 목적지로 가는 중
    ("an_rest", np.int32, True),      # 마지막으로 맞은 뒤 지난 스텝 수(prey_rest에서 멈춘다)
    ("an_born", np.int64, True),      # 태어난 스텝(수명을 셀 때 쓴다)
    ("an_tgt", np.int32, True),       # 먹이사슬 포식자: 쫓거나 붙잡은 대상. ≥ 0 개체 칸, ≤ −2 동물 칸 −(값 + 2), −1 없음(사냥감은 늘 −1)
    ("an_tid", np.int64, True),       # 그 대상의 신원(개체 id, 동물이면 an_born) — 칸이 다시 쓰였는지 가린다. 없으면 −1
    ("an_natt", np.int32, False),     # 이번 스텝의 공격자 수
    ("an_dmg", np.float64, False),    # 이번 스텝에 받은 피해
    ("an_thr_n", np.int32, False),    # 던져 맞은 도구 수(throw_enabled — tool.throw_pass가 적고 attack_animals가 an_natt · an_dmg에 합친 뒤 비운다)
    ("an_thr_d", np.float64, False),  # 그 피해의 합
    ("an_thr_o", np.int32, False),    # 그 가운데 붙잡힌 이(an_tgt)가 아닌 다른 개체가 던진 수(pred_throw_release=2가 읽는다)
    ("an_sync_n", np.int32, False),   # 때 맞춤: 이번 스텝의 곁 인원
    ("an_sync_k", np.int32, False),   # 그 가운데 울린 수
    ("an_sync_dem", np.float64, False),   # 이번 스텝에 이 몸에서 바란 양의 합(빈 자리에 자른 뒤)
]
ANIMAL_SAVED = tuple(f[0] for f in ANIMAL_FIELDS if f[2])
# ---- 먹이 종류 (f_kind) ----
KIND_A = 0           # 시야에서 양수로 보이는 종류
KIND_B = 1           # 시야에서 음수로 보이는 종류
KIND_CORPSE = 2      # 죽은 개체가 남긴 먹이. 어느 쪽이 독이든 늘 먹을 수 있고 시야에서는 양수로 보인다
KIND_MEAT = 3        # 쓰러진 큰 사냥감이 남긴 고기. 사체처럼 늘 먹을 수 있고 들판 알이 아니며, 사체보다 빨리 썩는다
KIND_PILE = 4        # 쌓기(ACT_DEPOSIT)로 쌓은 더미(pile_enabled). 사체처럼 늘 먹을 수 있고 시야에서는 보통 먹이처럼 양수로 보이며,
                     # 누구나 먹을 수 있다. 부패는 spoil_food가 아니라 pile.py의 pile_pass가 따로 맡는다
KIND_BUSH = 5        # 붙박이 열매 덤불(bush_enabled). 사라지지 않는 고정 칸: 통째로 먹히지 않고 · 안 썩고 · 들 수 없고 · 상한에 안 걸린다.
                     # 시야에서는 보통 먹이처럼 양수로 보인다(든 양이 0이어도). 뜯는 길은 bush.py의 bush_eat
KIND_STONE = 6       # 돌(tool_enabled). 물리 성질만 있는 도구 칸: 에너지 0 · 못 먹고 · 안 썩고 · 상한과 들판 알 수에 안 걸리고 · 사라지지 않는다. 들 수 있다.
                     # 시야에서는 +0.5, 손 감각에서는 0.5. 놓는 길은 tool.py의 tool_pass
KIND_STICK = 7       # 막대기(tool_enabled). 돌과 같되 시야 · 손 감각이 −0.5이고 쥐면 치기의 닿는 거리가 늘어난다
KIND_HERB = 8        # 약초(herb_enabled). 늘 먹을 수 있는 먹이(독 아님 · 안 썩음). 시야 값 −0.25(맛 기억의 음의 칸으로 물든다) · 먹으면 앓음이 줄거나(앓는 중) 에너지를 조금 잃는다(건강). herb.py
ALWAYS_EDIBLE = (KIND_CORPSE, KIND_MEAT, KIND_PILE, KIND_BUSH, KIND_HERB)    # 독이 아니고 들판 알 수에도 세지 않는 종류(한 곳에서만 정한다)
TOUCH_HIT = 2.0      # 이번 스텝에 공격을 맞은 개체의 닿음 감각(그냥 닿으면 1.0)


@njit(cache=True, inline="always")
def note_hit(s, j, step, ddx, ddy, amt):
    """몸 2.0 물결 1.5(body_dir · body_amount)의 맞은 기록. j가 이번 스텝에 (ddx, ddy) 쪽(j에서 본 친 것의 자리)에서 amt만큼 깎였다.
    스텝이 바뀌면 스스로 비운다. 저장 안 하는 긁개에만 적으므로(세계의 다른 상태를 안 건드린다) 꺼진 세계의 동작·해시는 그대로다."""
    if s.hit_t[j] != step:
        s.hit_t[j] = step
        s.hit_amt[j] = 0.0
        s.hit_dx[j] = 0.0
        s.hit_dy[j] = 0.0
    d = math.sqrt(ddx * ddx + ddy * ddy)
    s.hit_amt[j] += amt
    if d > 0.0:
        s.hit_dx[j] += amt * ddx / d
        s.hit_dy[j] += amt * ddy / d

OTHER_SAVED = ["counters", "ledger", "budget", "trail", "soil", "pile_tot", "bush_tot", "egg_tot", "sex_tot"]
# 크기가 설정에 따라 달라도 되는 평생 상태(체크포인트와 크기가 다르면 0에서 시작한다)
LIFETIME_FLEX = ("epost", "epre_h", "epre_in", "Hin", "Hrec", "proto", "link", "elig_in", "elig_rec")
# 노드 섭동을 켰을 때만 크게 잡는 배열
PERTURB_FLEX = ("elig_in", "elig_rec")
# 나중에 생긴 저장 필드의 기본값. 값이 모두 기본값이면 상태 해시에 넣지 않고(그 필드가 생기기 전 해시와 같게),
# 이 필드가 없는 옛 체크포인트를 읽으면 기본값으로 둔다(alloc_state가 이 값으로 채운다). 새 저장 필드는 여기에 더한다.
HASH_DEFAULTS = {"ate_bad": 0, "gr_hold": 0, "gr_by": 0, "elig_in": 0, "elig_rec": 0, "a_held": -1, "a_held2": -1, "f_holder": -1, "f_dropped": 0, "taste_m": 0, "taste_g": 0, "soc_g": 0,
                 "show_g": 0, "feed_g": 0, "know_age": -1, "mark_t": -1, "pun_t": -1, "mem": 0,
                 "loot": 0, "loot_t": -1,
                 "musc_a": 0, "musc_f": 0, "nm": 0, "reflex": 0, "pain": 0, "hurt": 0, "temp_ref": 0, "bal": 0, "since": 0,
                 "da_avg": 0, "b2": 0, "b2g": 0,
                 "sig_g": 0, "sig_ng": 0, "bsig": 0, "see_slot": -1, "see_c": 0, "see_sig": 0, "see_face": 0, "face": 0,
                 "lost": 0, "hit_hold": 0, "hit_in": 0, "touch_in": 0, "ctc_bear": 0, "pain_new": 0, "e_last": 0, "held_last": 0, "own": 0, "hit_tr": 0,
                 "f_owner": -1, "f_otag": -1, "f_ax": 0, "f_ay": 0, "pile_tot": 0, "bush_tot": 0,
                 "egg_t": 0, "egg_sig": 0, "egg_tot": 0, "an_tgt": -1, "an_tid": -1, "page_m": 0,
                 "sex": 0, "father": -1, "father_age": 0, "n_sire": 0, "orn": 0, "pref_orn": 0, "pref_voice": 0, "voice_tr": 0, "hit_step": -1,
                 "neu": 0, "sex_tot": 0,
                 "hm_musc": 0, "hm_wound": 0, "hm_T": 0, "hm_prl": 0, "hm_sick": 0, "hm_suck": 0, "hm_birth": 0, "hm_inf": 0, "hm_win": 0, "hm_imprint": 0,
                 "hm_gest": 0, "hm_mom": -1, "hm_link": 0, "hm_mc": 0, "hm_lact": 0, "hm_lsuck": 0, "hm_hold": 0, "hm_by": 0, "hm_gp": -1, "hm_F": 0,
                 "hm_imm": 0, "hm_nut": 0, "hm_soc": 0, "hm_scar": 0, "say_prev": 0}
# 저장하지 않는 필드 가운데 기본값이 0이 아닌 것(alloc_state가 채운다)
UNSAVED_DEFAULTS = {"thr": -1, "mark_vslot": -2, "mark_vid": -2, "pun_role": -1, "hitby_id": -1, "hitby_t": -1, "hitby_own": -1,
                    "own_sig_id": -1, "sync_near": -1, "sync_take_id": -1, "hand_sig": np.nan, "jaw_ok": 1, "hit_t": -1,
                    "hm_met": 1.0, "hm_spd": 1.0, "hm_frc": 1.0, "hm_brn": 1.0, "hm_cap": 1.0}
OTHER_SCRATCH = ["a_start", "a_items", "f_start", "f_items", "cursor", "bbuf", "dbuf", "dbuf_f", "grad_tab",
                 "norm_tab", "norm_tab_role", "norm_hist", "norm_blind", "sync_tot", "body_p", "body_tot",
                 "b2_p", "b2_l", "b2_tot", "b2_gt", "b2_grp", "b2_om", "b2_ex", "pile_p", "pile_head", "pile_next", "bush_p", "tool_p", "atk_tot",
                 "sex_p", "b2_xmask", "b2_cuts", "hum_p", "hm_tot", "hm_env", "hm_rtot", "hm_dn", "hm_btot", "see_food",
                 "aim_p", "aim_tot", "aim_flag", "gate_tot", "snd_in", "plast_tot"]

# ---- 졸업표(grad_tab[TAG_ROWS][N_GT], 저장하지 않는 세계 배열): 행은 태그(범위 밖은 접는다), 칸은 아래 GT_* ----
TAG_ROWS = 8
(GT_GRAD, GT_DEAD, GT_N1, GT_M1, GT_K1, GT_N2, GT_M2, GT_K2, GT_M3, GT_K3,
 GT_SRC1, GT_SRC2, GT_SRC3, GT_SRC4, GT_PAR_NEAR, GT_PAR_ALIVE, GT_ADULT_NEAR, GT_ALIVE_STEPS,
 GT_SEEN, GT_SEEN_PAR, GT_SEEN_PAR_POISON, GT_TAUGHT, GT_TAUGHT_KNOWER, GT_MEALS, GT_POISON_MEALS,
 GT_E_GRAD, GT_TEACH_COST, GT_FEED_GIVEN, N_GT) = range(29)
# 판정 도구가 쓰는 칸 이름표(GT_* 순서와 같다)
GT_NAMES = ("grad", "dead", "n1", "m1", "k1", "n2", "m2", "k2", "m3", "k3",
            "src1", "src2", "src3", "src4", "par_near", "par_alive", "adult_near", "alive_steps",
            "seen", "seen_par", "seen_par_poison", "taught", "taught_knower", "meals", "poison_meals",
            "e_grad", "teach_cost", "feed_given")

# ---- 규범 계수표(norm_tab[TAG_ROWS_NORM][N_NT], 저장하지 않는 세계 배열) ----
# 행 = 행위 개체(공격자·집행자·관찰자)의 태그, 단 *_RECV 칸은 받은 개체의 태그. 태그 0~3은 그 행, 그 밖(음수 포함)은
# 행 4에 접는다(tag는 int32이고 numba는 범위를 안 본다). 섬(4단계)의 무리별 칸은 이 판 밖이다.
TAG_ROWS_NORM = 5
(NT_TAKE, NT_TAKE_KIN, NT_TAKE_SIM0, NT_TAKE_SIM1, NT_TAKE_SIM2, NT_TAKE_SIM3, NT_TAKE_LINE, NT_TAKE_IMP,
 NT_TAKE_ON_MARKED, NT_PUN, NT_TAKE_KILL, NT_PUN_KILL, NT_PUN_2ND, NT_PUN_3_KIN, NT_PUN_3_STR,
 NT_PUN_3_SIM0, NT_PUN_3_SIM1, NT_PUN_3_SIM2, NT_PUN_3_SIM3, NT_PUN_3_LINE, NT_PUN_NOVICT, NT_PUN_UNKNOWN,
 NT_PUN_VGONE, NT_EXPO, NT_OPP_SELF, NT_OPP_OTHER, NT_OPP_OTHER_SIM0, NT_OPP_OTHER_SIM1, NT_OPP_OTHER_SIM2,
 NT_OPP_OTHER_SIM3, NT_OPP_OTHER_LINE, NT_OPP_MARKED, NT_OPP_PLAIN, NT_ATK_VOL_MARKED, NT_ATK_VOL_PLAIN,
 NT_MARK_EPIS0, NT_MARK_EPIS1, NT_MARK_EPIS2, NT_MARK_EPIS_PUN0, NT_MARK_EPIS_PUN1, NT_MARK_EPIS_PUN2,
 NT_ALIVE_STEPS, NT_MARKED_STEPS, NT_SAW_PUN, NT_TAKE_DMG_RECV, NT_PUN_DMG_RECV, NT_VIOL_DMG_RECV,
 NT_TAKE_GAIN, NT_PUN_FINE, NT_PUN_COST, NT_ATK_COST, NT_EATEN_DEAD, NT_LIVES_DONE,
 NT_HIT, NT_MUTUAL, NT_RET1, NT_RET5, NT_RET20, NT_HIT_HAWK, NT_HIT_HAWK5,
 NT_ROB, NT_ROB_AMT, NT_ROB_PUN, NT_COAL, N_NT) = range(65)
# 칸 뜻: TAKE = 벌이 아닌 공격이 맞음(KIN 친족 = 계보만, SIM 닮음 구간, LINE 계보 = 부모·자식·형제 — KIN과 같은 값),
# ATK_COST = 모든 공격 비용(빗나감 포함), PUN_COST = 그 가운데 벌의 몫,
# VIOL_DMG_RECV = 때린 순간 표시가 없던 대상이 받은 피해(위반 피해율의 분자; 표시가 없는 측정 세계는 모든 피해)
# HIT = 맞은 공격(벌·가로채기 모두), MUTUAL = 같은 스텝에 서로 친 쌍(뒤 차례 쪽 행에 한 번),
# RET<k> = 친 대상이 경과 0~k스텝 안에 나를 마지막으로 친 개체였던 공격(되치기; 같은 스텝 맞공격의 뒤 차례도 든다),
# HIT_HAWK = 맞은 대상의 이번 스텝 뇌 공격 출력이 0 위였던 공격("매"를 침, 자는 개체는 출력이 0), HIT_HAWK5 = 0.5 위
# ROB = 노획물을 턴 공격(norm_loot_steps, 친 쪽 행), ROB_AMT = 턴 에너지, ROB_PUN = 그 가운데 벌(표시된 대상을 친 자발 공격)
# COAL = 함께 친 공격(norm_coal_steps, 친 쪽 행): 대상을 다른 개체가 창 안에 마지막으로 친 뒤에 맞힌 공격
RET_KS = (1, 5, 20)
NT_NAMES = ("take", "take_kin", "take_sim0", "take_sim1", "take_sim2", "take_sim3", "take_line", "take_imp",
            "take_on_marked", "pun", "take_kill", "pun_kill", "pun_2nd", "pun_3_kin", "pun_3_str",
            "pun_3_sim0", "pun_3_sim1", "pun_3_sim2", "pun_3_sim3", "pun_3_line", "pun_novict", "pun_unknown",
            "pun_vgone", "expo", "opp_self", "opp_other", "opp_other_sim0", "opp_other_sim1", "opp_other_sim2",
            "opp_other_sim3", "opp_other_line", "opp_marked", "opp_plain", "atk_vol_marked", "atk_vol_plain",
            "mark_epis0", "mark_epis1", "mark_epis2", "mark_epis_pun0", "mark_epis_pun1", "mark_epis_pun2",
            "alive_steps", "marked_steps", "saw_pun", "take_dmg_recv", "pun_dmg_recv", "viol_dmg_recv",
            "take_gain", "pun_fine", "pun_cost", "atk_cost", "eaten_dead", "lives_done",
            "hit", "mutual", "ret1", "ret5", "ret20", "hit_hawk", "hit_hawk5", "rob", "rob_amt", "rob_pun",
            "coal")
# 집행 역할별 표(norm_tab_role[3][N_RT]): 행 = 2자·3자 친족·3자 남. 지킨 피해의 추정은 판정 도구가 norm_hist로 낸다
(RT_PUN_FINE, RT_PUN_COST, RT_N_PUN, N_RT) = range(4)
RT_ROLES = ("self", "kin", "stranger")

State = namedtuple(
    "State",
    [f[0] for f in AGENT_FIELDS] + [f[0] for f in FOOD_FIELDS] + [f[0] for f in ANIMAL_FIELDS]
    + OTHER_SAVED + OTHER_SCRATCH,
)
SAVED_FIELDS = ([f[0] for f in AGENT_FIELDS if f[3]] + [f[0] for f in FOOD_FIELDS if f[2]]
                + list(ANIMAL_SAVED) + OTHER_SAVED)

# ---- counters 칸 ----
C_NEXT_ID = 0
C_FOOD_SERIAL = 1
C_NFOOD = 2
C_FOOD_CURSOR = 3
C_BIRTHS = 4
C_DEATH_STARVE = 5
C_DEATH_AGE = 6
C_RESEED = 7
C_BLOCKED = 8
C_EATEN = 9
C_NALIVE = 10
C_DEATH_PASSIVE = 11
C_STEP = 12
C_DEATH_DISASTER = 13   # 각본의 재난으로 죽은 수
C_GIFTS = 14            # 건넨 횟수 (stages.give)
C_FERTILE = 15          # 거름 땅에 난 먹이 수 (stages.niche_world)
C_ATTACKS = 16          # 공격이 맞은 횟수 (stages.attack)
C_POISONED = 17
C_FOOD_REPLACED = 18    # 상한에서 새 먹이에 자리를 내주고 사라진 먹이 수(food_cap_replace)
C_DEATH_KILLED = 19     # 공격을 맞은 스텝에 에너지가 바닥나 죽은 수
C_MIGRANTS = 20         # 다른 세계에서 옮겨 심은 개체 수(pack.migrate). 0이 아니면 이주가 있었던 세계다
C_SPOILED = 21          # 썩어서 사라진 먹이 수(spoil_food)
C_NFIELD = 22           # 들판 알 수(든 적 없는 알, 사체 제외). 먹이 상한이 들판 알만 셀 때(Config.field_cap)만 맞춘다
C_CARRIES = 23
# 아래 칸은 확장 크기 세계에만 있다. 꼬리가 모두 0이면 상태 해시에 넣지 않는다.
C_STORE_EVICTED = 24    # 저장소 자리가 차서 밀려난 먹이 수
C_DEATH_PREDATED = 25   # 포식자에게 죽은 수
C_SCAVENGED = 26        # 시체를 먹은 수
C_PREY_KILLED = 27      # 사냥감이 잡혀 죽은 수
C_ANIMAL_REPELLED = 28  # 동물이 쫓겨난 수
C_CHASES = 29           # 쫓은 횟수
C_MATINGS = 30          # 짝짓기로 태어난 새끼 수(암컷 + 수컷 한 쌍마다 1)
# 31~35: 암수용 예비(병원체는 짓지 않았다). 유성생식의 나머지 계수는 저장하는 sex_tot에 둔다
C_RESCUES = 36          # 구해 준 횟수
C_HUNTERS = 37          # 쓰러뜨린 사냥감마다 그 스텝의 공격자 수를 더한다(C_HUNTERS / C_PREY_KILLED = 한 마리에 붙은 평균 머릿수)
C_PREY_HITS = 38        # 사냥감을 친 개체-스텝 수(animals.attack_animals)
C_SYNC_BITES = 39       # 값을 얻은 울림 수(animals.sync_prey)
# 40~55: 먹이사슬(animals.py 머리말 "먹이사슬"). 이 꼬리가 모두 0이면 상태 해시에 40칸까지만 넣는다(먹이사슬 앞 해시와 같게)
C_FC_PREY_BORN = 40     # 초식 동물이 나뉘어 태어난 수
C_FC_PREY_STARVED = 41  # 초식 동물이 굶어 죽은 수
C_FC_PREY_EATEN = 42    # 초식 동물이 포식자에게 먹힌 수
C_FC_SOLO_BORN = 43     # 혼자 다니는 포식자가 나뉘어 태어난 수
C_FC_SOLO_STARVED = 44  # 굶어 죽은 수
C_FC_SOLO_KILLED = 45   # 우리 생물에게 맞아 죽은 수
C_FC_PACK_BORN = 46     # 무리 포식자가 나뉘어 태어난 수
C_FC_PACK_STARVED = 47
C_FC_PACK_KILLED = 48
C_FC_INJECT = 49        # 마릿수가 0이라 들여온 횟수(종 하나를 들여온 것이 한 번)
C_FC_GRABS = 50         # 포식자가 붙잡은 횟수(개체 · 초식 동물)
C_FC_PRED_HITS = 51     # 포식자를 친 개체-스텝 수
C_FC_PACK_PREDATED = 52  # 우리 생물 가운데 무리 포식자에게 죽은 수(C_DEATH_PREDATED에도 든다)
C_FC_AGED = 53          # 포식자가 늙어 사라진 수
C_NTOOL = 54            # 지금 놓인 도구 칸 수(돌 · 막대기, 든 것 포함). _place_food · _drop_food_slot이 맞춘다. 저장 칸 수 셈에서 뺀다(tool_enabled일 때만 0이 아니다)
C_TOOL_HITS = 55        # 도구를 든 채 맞힌 횟수(사람 대 사람 · 사람 대 동물 합, tool_enabled일 때만 센다)
C_THROWS = 56           # 던진 도구 수(throw_enabled일 때만 센다)
C_THROW_HITS = 57       # 던진 도구가 맞은 수(사람 · 동물 합)
N_COUNTERS_BASE = 24    # 번호는 이 파일에만 둔다. 기본 크기 세계의 계수기 길이
N_COUNTERS_HARSH = 40   # 먹이사슬 앞 확장 세계의 계수기 길이(해시에서 꼬리를 자르는 자리)
N_COUNTERS_EXT = 58     # 확장 크기 세계(Config.ext_size)의 계수기 길이
N_COUNTERS_EXT_OLD = 56  # 던지기 앞의 확장 길이(해시에서 꼬리를 자르는 자리 — 던지기를 안 쓴 세계의 해시는 옛 그대로)
N_COUNTERS = N_COUNTERS_BASE    # 바깥 코드 호환용 이름
N_BUDGET_BASE = 2       # [0] 보통 먹이, [1] 거름 땅에 날 먹이
N_BUDGET_EXT = 3        # 확장 크기 세계는 한 칸이 더 있다
# ---- pile_tot 칸(더미 장치의 누계, 에너지 양. 저장한다. 설계 docs/pile.md) ----
PT_DEPOSITED = 0   # 더미(또는 흩어 돌려줄 몫)에 실제로 들어간 양(쌓다 잃은 몫을 뺀 것)
PT_OWNER_ATE = 1   # 주인 꼬리표(f_otag)가 가리키는 개체가 먹은 양
PT_OTHER_ATE = 2   # 그 밖의 개체가 먹은 양
PT_ROT = 3         # 썩어 없어진 양(하한 아래로 내려가 통째로 지운 몫 포함)
PT_FAILED = 4      # 놓을 자리가 없어 잃은 양(장부 L_LOST로 갔다)
PT_BUF = 5         # 흩어 돌려주는 팔(scatter)에서 아직 먹이 한 알이 못 된 몫(세계 안의 에너지다 — 장부 잔차에 든다)
PT_SERIAL = 6      # 더미 장치가 난수를 뽑은 횟수(난수 번호의 일련번호)
N_PT = 8
# ---- bush_tot 칸(덤불 장치의 누계, 에너지 양. 저장한다. 설계 docs/bush.md) ----
BT_IN = 0          # 덤불에 들어간 양(장부 L_SPAWN)
BT_OVER = 1        # 덤불 상한을 넘어(또는 scatter 팔이라) 흩어진 보통 먹이 유입으로 넘긴 양
BT_EATEN = 2       # 덤불에서 개체가 뜯어 먹은 양
BT_SOLO = 3        # 혼자 뜯은 개체-스텝 수(덤불마다 센다)
BT_SHARED = 4      # 둘 이상이 나눠 뜯은 개체-스텝 수
BT_LOST = 5        # 운석으로 잃은 양(장부 L_LOST) + 장치를 끌 때 사체로 옮긴 양
BT_SLOTS = 6       # (누계 아님) 지금 놓인 덤불 칸 수. bush_pass가 스텝마다 다시 센다. 먹이 상한 셈에서 이만큼을 뺀다
BT_OPEN2 = 8       # 두 열쇠 덤불(bush_twokey_steps)이 열린 덤불-스텝 수(누계)
BT_TKSOLO = 9      # 두 열쇠 덤불에서 자격자가 한 마리뿐이고 W스텝 안에 다른 개체도 없어 못 연 덤불-스텝 수(누계)
BT_OPENN = 10      # 열린 덤불-스텝마다 그 스텝에 뜯은 자격자(연 개체) 수의 합(정족수 누계. 평균 정족수 = BT_OPENN / BT_OPEN2)
BT_TK_NEAR = 11    # 짝 거절(bush_twokey_open): 두 열쇠 덤불 곁에서 뜯을 수 있던(_can_bite) 개체-스텝 수(누계)
BT_TK_OPENED = 12  # 그 가운데 '연다'(쥐기 출력 > 0)를 낸 개체-스텝 수(누계)
BT_TK_NONE = 13    # 곁에 뜯을 수 있는 개체가 있었는데 아무도 안 열어 안 열린 덤불-스텝 수(누계)
BT_FIRST_N = 14    # 둘 이상이 뜯은(먼저 뜯는 쪽이 있는) 덤불-스텝 수(누계)
BT_FIRST_AMT = 15  # 그때 먼저 뜯는 쪽이 받은 양의 합(누계)
BT_FIRST_HIT = 16  # 그때 먼저 뜯는 쪽이 최근에 남을 친 개체(침 흔적 ≥ 0.5)였던 수(누계)
N_BUSH_T_BASE = 8  # 두 열쇠가 생기기 전 길이. 늘어난 꼬리가 모두 0이면 해시에 안 넣고(옛 해시와 같게) 옛 체크포인트는 0 꼬리로 읽는다
N_BUSH_T = 11      # 두 열쇠 세계의 길이(짝 거절 앞)
N_BUSH_T_OPEN = 17  # 짝 거절(bush_twokey_open) 세계의 길이. 늘어난 꼬리가 모두 0이면 해시에 안 넣는다(두 열쇠 해시와 같게)


def bush_tot_len(cfg) -> int:
    """그 설정이 쓰는 bush_tot 길이: 짝 거절이면 N_BUSH_T_OPEN, 두 열쇠면 N_BUSH_T, 아니면 N_BUSH_T_BASE."""
    if cfg.bush_twokey_steps > 0:
        return N_BUSH_T_OPEN if cfg.bush_twokey_open else N_BUSH_T
    return N_BUSH_T_BASE
# 알 단속 누계 egg_tot(저장한다 — 알을 안 쓴 세계는 모두 0이라 해시에 안 든다). 읽는 법 egg.egg_stats
(EG_LAID, EG_EATEN, EG_HATCHED, EG_FREED, EG_E_LAID, EG_E_EATEN) = range(6)
N_EGG_T = 8
# ---- atk_tot 칸(함께 쳐야 먹히는 치기의 누계. 저장 안 함 — 이 프로세스가 돈 것만. attack_team_steps가 켜졌을 때만 오른다) ----
AT_TEAM = 0        # 함께 친 맞힘 수(피해가 다 들어간 것)
AT_SOLO = 1        # 혼자 친 맞힘 수(피해가 attack_solo_frac배로 준 것)
N_ATK_T = 4
# ---- 손을 뻗는 행동의 대상 고르기(aim_mode: 주기 · 치기 · 동물 치기 · 물건 들기 · 아기 안기) ----
# aim_p = [방식, cos(앞쪽 각의 절반), 상구 이긴 칸이 있는 b2 열(상구가 꺼졌으면 −1), 사냥감이 닿는 거리, 포식자가 닿는 거리(동물이 없는 세계는 둘 다 0)]
# aim_tot[갈래 × N_AIM_T + 칸] 누계 · aim_flag[개체] = 이번 스텝의 치기가 사람에게 갔다(동물 치기는 건너뛴다). 셋 다 저장 안 함
AIM_OFF, AIM_MEASURE, AIM_ON = 0, 1, 2     # 재기만(measure)은 세계 동작이 꺼짐과 같고 "켜면 누구였을까"만 센다
AIM_MODES = {"off": AIM_OFF, "measure": AIM_MEASURE, "on": AIM_ON}
(AP_MODE, AP_COS, AP_SC, AP_PREY_R, AP_PRED_R, AP_COMBO, AP_CG, AP_WM,
 AP_C2, AP_C2G, AP_LAST, AP_LAST_SIM, AP_HAND, AP_GRAB_COL, AP_GRAB_COST) = range(15)
# 조합 행동(aim_combo): AP_COMBO = b2의 조합 블록 시작 열(꺼졌으면 −1) · AP_CG = b2g의 조합 블록 시작 열 · AP_WM = 작업 기억 칸 열.
# aim_tot 꼬리(CT0부터): 후보가 둘 이상인 고르기 수 · 옛 규칙과 다른 대상 · 주기와 치기의 대상이 갈림 · (임시) 방금 후보 수 · (임시) 고른 특징 − 평균 8칸
CT0 = 40
(CT_N, CT_RULE, CT_ACT, CT_PEND, CT_DIFF) = range(5)      # CT_DIFF는 9칸(특징 8 + "방금 그 이")
(CT_OVER, CT_GRAB, CT_FREE, CT_LAST) = range(13, 17)      # 물건을 건넴 · 붙잡음 · 뿌리침 · "방금 그 이"를 고름
N_COMBO_T = 20
# 조합 둘째 묶음의 블록 안 자리(brain2.py의 C2_* · G2_*와 같은 값 — 시험이 맞춰 본다)
K2_DW, K2_E, K2_SIG, K2_HAS = 0, 15, 30, 38
K2_LAST, K2_HAND, K2_GRAB = 0, 3, 7
K2G_LAST0, K2G_LASTM, K2G_HAND, K2G_GRAB0, K2G_GRABM = 0, 3, 20, 24, 32
(AIM_GIVE, AIM_ATTACK, AIM_ANIMAL, AIM_ITEM, AIM_INFANT) = range(5)
AIM_KINDS = ("give", "attack", "animal", "item", "infant")
(AM_N, AM_MULTI, AM_BACK, AM_NONE, AM_SC, AM_ANG, AM_FAR, AM_YIELD) = range(8)
AIM_COLS = ("n",        # 닿는 대상이 있던 행동
            "multi",    # 닿는 대상이 둘 이상
            "back",     # 가장 가까운 대상(옛 대상)이 앞쪽 각 밖
            "none",     # 앞쪽 각 안에 아무것도 없음(켜면 대상 없음)
            "sc",       # 상구가 이긴 칸의 개체를 고름
            "ang",      # 각 규칙(머리 방향에 가장 가까운 것)으로 고름
            "far",      # 고른 것이 가장 가까운 것이 아님
            "yield")    # 앞에 대상이 있었지만 다른 갈래(사람 ↔ 동물 · 물건 ↔ 아기)가 이겨 이 갈래로는 안 감
N_AIM_T = 8
(AF_ALL, AF_ENERGY, AF_INFANT) = range(3)     # aim_agent가 훑는 후보: 산 개체 · 에너지가 있는 개체 · 안을 수 있는 아기


def pack_aim_params(cfg):
    from .brain2 import G_COMBO, G_COMBO2, K_COMBO, K_COMBO2, K_SC_OUT, K_WM, L_SW_AMYG, L_SW_SC, SCO_WIN, brain_layout
    L = brain_layout(cfg)[0]
    sc = L[K_SC_OUT] + SCO_WIN if L[L_SW_SC] != 0 and L[L_SW_AMYG] != 0 else -1
    combo = (L[K_COMBO], L[G_COMBO], L[K_WM]) if cfg.aim_combo else (-1, 0, 0)
    c2 = (L[K_COMBO2], L[G_COMBO2]) if cfg.aim_last or cfg.aim_hand or cfg.aim_grab else (-1, 0)
    grab = cfg.body_out0 + BOUT_SPARE + 1 if cfg.aim_grab else -1
    an = cfg.prey_enabled or cfg.predator_enabled
    return np.array([AIM_MODES[cfg.aim_mode], math.cos(0.5 * cfg.aim_fov), sc,
                     cfg.prey_radius + cfg.agent_radius + 0.5 if an else 0.0,
                     cfg.pred_radius + cfg.agent_radius + 0.5 if an else 0.0, combo[0], combo[1], combo[2],
                     c2[0], c2[1], float(cfg.aim_last), cfg.aim_last_sim, float(cfg.aim_hand), grab, cfg.aim_grab_cost], dtype=np.float64)


@njit(cache=True)
def combo_commit(s, i, act, j):
    """방금 aim_agent가 고른 대상 j에게 동작 act(0 주기 · 1 치기 · 2 붙잡기)를 실제로 했다: 후보가 둘 이상이었으면 흔적을 적는다(하나뿐이면 배울 것이 없다).
    aim_last면 후보 수와 상관없이 j의 서명을 붙든다(시야에 없던 상대면 비운다)."""
    kc = int(s.aim_p[AP_COMBO])
    k2 = int(s.aim_p[AP_C2])
    if kc >= 0 and s.aim_tot[CT0 + CT_PEND] >= 2.0:
        if act < 2:
            for f in range(8):
                s.b2[i, kc + 16 + act * 8 + f] = s.aim_tot[CT0 + CT_DIFF + f]
        else:
            for f in range(8):
                s.b2[i, k2 + K2_E + K2_GRAB + f] = s.aim_tot[CT0 + CT_DIFF + f]
        if s.aim_p[AP_LAST] > 0.0:
            s.b2[i, k2 + K2_E + K2_LAST + act] = s.aim_tot[CT0 + CT_DIFF + 8]
    s.aim_tot[CT0 + CT_PEND] = 0.0
    if kc >= 0 and s.aim_p[AP_LAST] > 0.0:
        seen = -1
        for sec in range(s.see_slot.shape[1]):
            if s.see_slot[i, sec] == j:
                seen = sec
                break
        s.b2[i, k2 + K2_HAS] = 1.0 if seen >= 0 else 0.0
        for c in range(8):
            s.b2[i, k2 + K2_SIG + c] = s.see_sig[i, seen, c] if seen >= 0 else 0.0


@njit(cache=True)
def _last_like(s, i, k2, sec):
    """방위 칸 sec에 보이는 서명이 i가 붙든 서명과 닮은 정도(코사인 · 아래 끝 0). 멀수록 흐려지는 크기에는 안 휜다."""
    ab = 0.0
    aa = 0.0
    bb = 0.0
    for c in range(8):
        x = float(s.see_sig[i, sec, c])
        y = float(s.b2[i, k2 + K2_SIG + c])
        ab += x * y
        aa += x * x
        bb += y * y
    if aa <= 0.0 or bb <= 0.0:
        return 0.0
    return max(ab / math.sqrt(aa * bb), 0.0)


@njit(cache=True)
def aim_count(tot, kind, n_reach, near, near_front, pick, by_sc):
    """대상 고르기 한 번을 누계에 적는다. near = 가장 가까운 것, pick = 앞쪽 각 안에서 고른 것(없으면 −1). 닿는 것이 없으면 안 센다."""
    if n_reach <= 0:
        return
    o = kind * N_AIM_T
    tot[o + AM_N] += 1.0
    if n_reach >= 2:
        tot[o + AM_MULTI] += 1.0
    if not near_front:
        tot[o + AM_BACK] += 1.0
    if pick < 0:
        tot[o + AM_NONE] += 1.0
        return
    if by_sc:
        tot[o + AM_SC] += 1.0
    else:
        tot[o + AM_ANG] += 1.0
    if pick != near:
        tot[o + AM_FAR] += 1.0


@njit(cache=True)
def aim_agent(s, i, w, hgt, gw, gh, inv_cell, r2, filt, max_age, act=-1):
    """i가 손을 뻗을 개체. 후보 = 닿는 거리 안 ∩ 지금 머리 방향의 앞쪽 각(aim_fov) 안 — 등 뒤는 손이 안 닿는다.
    상구가 이긴 방위 칸의 개체(see_slot — 편도체 · 해마 · 표정 · 서명이 겨루기를 정한다)가 후보면 그 개체,
    아니면 머리 방향과 각이 가장 작은 후보(같으면 가까운 쪽) — 뇌가 몸을 돌려 고른다. 누구를 좋아하라는 규칙은 없고 난수도 없다.
    상구 칸은 이번 스텝 감각 때의 것이라 그 개체가 지금도 후보일 때만 쓴다.
    filt = AF_*(AF_INFANT는 나이 < max_age이고 안 들려 있는 개체 · 거리 = 반경도 닿는다).
    돌려주는 값 (닿는 수, 가장 가까운 개체, 그것이 앞인가, 고른 개체, 고른 개체의 cos, 거리 제곱, 상구로 골랐는가) — 없으면 −1."""
    xi = s.x[i]
    yi = s.y[i]
    cx = int(xi * inv_cell)
    cy = int(yi * inv_cell)
    if cx >= gw:
        cx = gw - 1
    if cy >= gh:
        cy = gh - 1
    hx = math.cos(s.heading[i])
    hy = math.sin(s.heading[i])
    min_cos = s.aim_p[AP_COS]
    want = -1       # 상구가 주목하는 개체
    col = int(s.aim_p[AP_SC])
    if col >= 0:
        sec = int(s.b2[i, col]) - 1
        if sec >= 0 and sec < s.see_slot.shape[1]:
            want = s.see_slot[i, sec]
    near = -1
    near_d = math.inf
    near_front = False
    front = -1
    front_cos = -2.0
    front_d = math.inf
    want_cos = -2.0
    want_d = math.inf
    n_reach = 0
    # 조합 행동(act ≥ 0이고 켜져 있을 때): 점수 = Σ 무게[동작][특징] × 후보의 값. 두 동작을 함께 매겨 대상이 갈리는지도 센다. 같은 점수면 옛 규칙. 난수 없음
    kc = int(s.aim_p[AP_COMBO]) if act >= 0 else -1
    wt = np.zeros((3, 9))     # 동작 셋(주기 · 치기 · 붙잡기) × 특징 아홉(마지막 = "방금 그 이" · aim_last가 꺼지면 값이 늘 0)
    fv = np.zeros(9)
    fsum = np.zeros(9)
    fbest = np.zeros((3, 9))
    best = np.full(3, -1, dtype=np.int64)
    bs = np.full(3, -math.inf)
    bco = np.full(3, -2.0)
    bdd = np.full(3, math.inf)
    nf = 0
    k2 = int(s.aim_p[AP_C2])
    last = kc >= 0 and s.aim_p[AP_LAST] > 0.0 and s.b2[i, k2 + K2_HAS] > 0.0
    last_here = False         # 붙든 이로 보이는 후보가 손 닿는 앞에 있다
    if kc >= 0:
        kg = int(s.aim_p[AP_CG])
        kw = int(s.aim_p[AP_WM])
        for a in range(2):
            for f in range(8):
                v = float(s.b2g[i, kg + a * 8 + f]) + float(s.b2[i, kc + a * 8 + f])
                for m in range(4):
                    v += float(s.b2g[i, kg + 16 + a * 32 + m * 8 + f]) * float(s.b2[i, kw + m])
                wt[a, f] = v
        if k2 >= 0:
            g2 = int(s.aim_p[AP_C2G])
            for f in range(8):
                v = float(s.b2g[i, g2 + K2G_GRAB0 + f]) + float(s.b2[i, k2 + K2_DW + K2_GRAB + f])
                for m in range(4):
                    v += float(s.b2g[i, g2 + K2G_GRABM + m * 8 + f]) * float(s.b2[i, kw + m])
                wt[2, f] = v
            for a in range(3):
                v = float(s.b2g[i, g2 + K2G_LAST0 + a]) + float(s.b2[i, k2 + K2_DW + K2_LAST + a])
                for m in range(4):
                    v += float(s.b2g[i, g2 + K2G_LASTM + a * 4 + m]) * float(s.b2[i, kw + m])
                wt[a, 8] = v
    for oy in range(-1, 2):
        yy = (cy + oy) % gh
        for ox in range(-1, 2):
            xx = (cx + ox) % gw
            c = yy * gw + xx
            for p in range(s.a_start[c], s.a_start[c + 1]):
                j = s.a_items[p]
                if j == i or not s.alive[j]:
                    continue
                if filt == AF_ENERGY and s.energy[j] <= 0.0:
                    continue
                if filt == AF_INFANT and (s.hm_by[j] != 0 or s.age[j] >= max_age):
                    continue
                ddx = _wdiff(s.x[j] - xi, w)
                ddy = _wdiff(s.y[j] - yi, hgt)
                d2 = ddx * ddx + ddy * ddy
                if d2 > r2 or (d2 == r2 and filt != AF_INFANT):
                    continue
                n_reach += 1
                co = 1.0 if d2 <= 0.0 else (hx * ddx + hy * ddy) / math.sqrt(d2)
                ahead = co >= min_cos
                if d2 < near_d:
                    near_d = d2
                    near = j
                    near_front = ahead
                if not ahead:
                    continue
                if kc >= 0:
                    nf += 1
                    for f in range(9):
                        fv[f] = 0.0
                    fv[0] = 1.0 - math.sqrt(d2 / r2) if r2 > 0.0 else 0.0     # 가까움은 모든 후보를 같은 눈금(거리)으로
                    for sec in range(s.see_slot.shape[1]):
                        if s.see_slot[i, sec] == j:                           # 시야에 맺힌 후보만 나머지 특징이 있다
                            for f in range(1, 8):
                                fv[f] = s.b2[i, kc + 32 + sec * 8 + f]
                            if last:
                                fv[8] = _last_like(s, i, k2, sec)
                                if fv[8] >= s.aim_p[AP_LAST_SIM]:
                                    last_here = True
                            break
                    for f in range(9):
                        fsum[f] += fv[f]
                    for a in range(3):
                        sc = 0.0
                        for f in range(9):
                            sc += wt[a, f] * fv[f]
                        tie = sc == bs[a] and best[a] != want and (j == want or co > bco[a] or (co == bco[a] and d2 < bdd[a]))
                        if sc > bs[a] or tie:
                            bs[a] = sc
                            best[a] = j
                            bco[a] = co
                            bdd[a] = d2
                            for f in range(9):
                                fbest[a, f] = fv[f]
                if j == want:
                    want_cos = co
                    want_d = d2
                if co > front_cos or (co == front_cos and d2 < front_d):
                    front_cos = co
                    front_d = d2
                    front = j
    if last and not last_here:      # 붙든 이가 손 밖이다: 비운다
        s.b2[i, k2 + K2_HAS] = 0.0
        for c in range(8):
            s.b2[i, k2 + K2_SIG + c] = 0.0
    if kc >= 0:
        s.aim_tot[CT0 + CT_PEND] = nf
        if nf > 0:
            pick = best[act]
            if last_here and fbest[act, 8] >= s.aim_p[AP_LAST_SIM]:
                s.aim_tot[CT0 + CT_LAST] += 1.0
            if nf >= 2:
                s.aim_tot[CT0 + CT_N] += 1.0
                if pick != (want if want_cos > -2.0 else front):
                    s.aim_tot[CT0 + CT_RULE] += 1.0
                if best[0] != best[1]:
                    s.aim_tot[CT0 + CT_ACT] += 1.0
                for f in range(9):
                    s.aim_tot[CT0 + CT_DIFF + f] = fbest[act, f] - fsum[f] / nf
            return n_reach, near, near_front, pick, bco[act], bdd[act], pick == want
    if want_cos > -2.0:
        return n_reach, near, near_front, want, want_cos, want_d, True
    return n_reach, near, near_front, front, front_cos, front_d, False


@njit(cache=True)
def aim_item(s, i, w, hgt, gw, gh, inv_cell, r2):
    """i가 집을 물건(carry와 같은 후보: 안 들린 것 · 덤불 아님 · 거리 제곱 ≤ r2) 가운데 앞쪽 각 안에서 머리 방향에 가장 가까운 것.
    돌려주는 값 (닿는 수, 가장 가까운 것, 그것이 앞인가, 고른 것, 그 cos, 거리 제곱)."""
    xi = s.x[i]
    yi = s.y[i]
    cx = int(xi * inv_cell)
    cy = int(yi * inv_cell)
    if cx >= gw:
        cx = gw - 1
    if cy >= gh:
        cy = gh - 1
    hx = math.cos(s.heading[i])
    hy = math.sin(s.heading[i])
    near = -1
    near_d = math.inf
    near_front = False
    front = -1
    front_cos = -2.0
    front_d = math.inf
    n_reach = 0
    for oy in range(-1, 2):
        yy = (cy + oy) % gh
        for ox in range(-1, 2):
            xx = (cx + ox) % gw
            c = yy * gw + xx
            for p in range(s.f_start[c], s.f_start[c + 1]):
                j = s.f_items[p]
                if not s.f_alive[j] or s.f_holder[j] >= 0 or s.f_kind[j] == KIND_BUSH:
                    continue
                ddx = _wdiff(s.fx[j] - xi, w)
                ddy = _wdiff(s.fy[j] - yi, hgt)
                d2 = ddx * ddx + ddy * ddy
                if d2 > r2:
                    continue
                n_reach += 1
                co = 1.0 if d2 <= 0.0 else (hx * ddx + hy * ddy) / math.sqrt(d2)
                ahead = co >= s.aim_p[AP_COS]
                if d2 < near_d:
                    near_d = d2
                    near = j
                    near_front = ahead
                if ahead and (co > front_cos or (co == front_cos and d2 < front_d)):
                    front_cos = co
                    front_d = d2
                    front = j
    return n_reach, near, near_front, front, front_cos, front_d


@njit(cache=True)
def aim_animal(s, i, w, hgt, r2_prey, r2_pred, prey_kind):
    """i의 치기가 닿는 산 동물 가운데 앞쪽 각 안에서 머리 방향에 가장 가까운 것(상구는 동물을 안 본다).
    돌려주는 값 (닿는 수, 가장 가까운 것, 그것이 앞인가, 고른 것, 그 cos, 거리 제곱)."""
    hx = math.cos(s.heading[i])
    hy = math.sin(s.heading[i])
    near = -1
    near_d = math.inf
    near_front = False
    front = -1
    front_cos = -2.0
    front_d = math.inf
    n_reach = 0
    for j in range(s.an_alive.shape[0]):
        if not s.an_alive[j]:
            continue
        ddx = _wdiff(s.an_x[j] - s.x[i], w)
        ddy = _wdiff(s.an_y[j] - s.y[i], hgt)
        d2 = ddx * ddx + ddy * ddy
        if not d2 < (r2_prey if s.an_kind[j] == prey_kind else r2_pred):
            continue
        n_reach += 1
        co = 1.0 if d2 <= 0.0 else (hx * ddx + hy * ddy) / math.sqrt(d2)
        ahead = co >= s.aim_p[AP_COS]
        if d2 < near_d:
            near_d = d2
            near = j
            near_front = ahead
        if ahead and (co > front_cos or (co == front_cos and d2 < front_d)):
            front_cos = co
            front_d = d2
            front = j
    return n_reach, near, near_front, front, front_cos, front_d


@njit(cache=True)
def write_held_infant(alive, hm_hold, obs, col):
    """손 감각(hand_feels_infant): 아기를 안고 있으면 −1(먹이 1 · 돌 0.5 · 막대기 −0.5 · 빈손 0과 겹치지 않는 값). write_held 뒤에 부른다."""
    for i in range(alive.shape[0]):
        if alive[i] and hm_hold[i] > 0:
            obs[i, col] = -1.0

# ---- ledger 칸 (에너지 장부) ----
L_SPAWN = 0      # 먹이로 세계에 들어온 에너지
L_BASAL = 1      # 기초 대사로 사라진 에너지
L_BRAIN = 2      # 뇌 유지비
L_MOVE = 3       # 이동·회전 비용
L_BIRTH = 4      # 번식 때 사라진 에너지
L_LOST = 5       # 세계에서 사라진 에너지: 죽을 때 먹이로 못 돌아간 것(굶어 죽으면 음수 잔액 포함),
                 # 독·재난·상한에서 밀려나 없어진 먹이, 썩어 줄어든 먹이, 건네기·공격·거름의 손실
L_INJECT = 6     # 처음·재주입·대조 실행에서 개체에게 직접 준 에너지
L_DISCARD = 7    # 먹이 상한 때문에 버린 유입(세계에 들어오지 않음)
N_LEDGER = 8

# ---- 사건 종류 ----
BIRTH_NATURAL = 0
BIRTH_INITIAL = 1
BIRTH_RESEED = 2
BIRTH_INJECT = 3     # 겨루기 실험에서 넣은 개체
BIRTH_PASSIVE = 4
DEATH_STARVE = 0
DEATH_AGE = 1
DEATH_PASSIVE = 2
DEATH_DISASTER = 3       # 각본의 재난(운석)
DEATH_KILLED = 4         # 공격을 맞은 스텝에 에너지가 바닥남
DEATH_EGG = 5            # 알로 있다가 먹힘(egg_steps — egg.egg_eat)
DEATH_PREDATED = 6       # 포식자에게 붙잡혀 죽음(animals.pred_kill)

# ---- 실수 설정 칸 ----
(P_W, P_H, P_INV_CELL, P_INFLOW, P_E_FOOD, P_PATCH_SIGMA, P_UNIFORM, P_A_RAD, P_F_RAD,
 P_THRUST, P_BACK, P_DRAG, P_VMAX, P_MAX_TURN, P_PUSH, P_E_START, P_E_MAX, P_E_REPRO,
 P_CHILD_FRAC, P_BIRTH_COST, P_BASAL, P_BRAIN, P_BRAIN_ACT, P_THRUST_COST, P_TURN_COST,
 P_FOV, P_VRANGE, P_VNOISE, P_SMELL_LEN, P_SMELL_GAIN, P_INIT_WIN, P_INIT_WREC, P_INIT_WOUT,
 P_BIAS_THRUST, P_BIAS_REPRO, P_SIGMA_INIT, P_SIGMA_MIN, P_SIGMA_MAX, P_SIGMA_TAU,
 P_P_HIDDEN, P_COLOR_SIGMA, P_SYN, P_BACK_COST, P_ETA_INIT, P_ETA_MAX, P_ALPHA_INIT, P_POISON,
 P_KIND_RATIO, P_SPOIL_RATE, P_SPOIL_MIN, P_CARRY_COST, P_MEAT_SPOIL, P_HUDDLE_CAP, P_HUDDLE_EXP,
 P_TASTE_RATE, P_TASTE_DECAY, P_TASTE_INHERIT, P_TASTE_GENE_SIGMA, P_TASTE_COST,
 P_SOC_RATE, P_SOC_COST, P_SOC_GENE_SIGMA, P_SOC_RADIUS,
 P_JUV_EAT_FLOOR, P_JUV_MOVE_FLOOR, P_JUV_POISON_MULT, P_JUV_KNOW_THETA, P_TEACH_GAIN, P_TEACH_COST,
 P_TEACH_GENE_SIGMA, P_FEED_RATE, P_FEED_GENE_SIGMA, P_FEED_LOSS, P_FEED_MIN,
 P_JUV_FOLLOW, P_JUV_FOLLOW_R,
 # 뒤에만 덧붙인다
 P_E_NOISE, P_BIRTH_SCATTER, P_BIRTH_BUD, P_BIRTH_P,
 P_FEED_G_INIT,         # brain-innate: 새 개체의 feed_g 처음 값(feed_enabled일 때만)
 # 새 변이 모형(mut_model — 옛 유전체 변이와 부모 나이 배율이 읽는다)
 P_MUT_MODEL, P_MUT_RATE, P_MUT_BASE_M, P_MUT_AGE_M,
 P_MUT_BASE_F, P_MUT_AGE_F,      # 아비 쪽 배율(유성생식 — 아비에게서 온 칸만)
 P_FOVEA, P_FACE_ECC,            # 시야 칸을 사람 눈처럼 가르는 값(vision_fovea) · 표정이 읽히는 이심각 한계(body_face_ecc) — 0이면 옛과 같다
 P_HID_INHERIT,                  # 유성생식에서 새끼의 뇌 크기(hidden_inherit): 0 큰 부모 쪽(옛) · 1 한쪽 부모를 반반으로
 P_ETA_GFLOOR,
 P_VIS_OCC, P_SC_EDIBLE,         # vision_body_occ · brain2_sc_food_edible(0 = 옛과 같다)
 P_COLLIDE_MASS,                 # collide_mass(0 = 반씩 밀린다)
 N_FP) = range(95)

# ---- 정수 설정 칸 ----
(Q_SEED, Q_GW, Q_GH, Q_FOOD_CAP, Q_N_PATCH, Q_PATCH_LIFE, Q_MAX_AGE, Q_MIN_AGENTS,
 Q_SECTORS, Q_H_MAX, Q_H_INIT, Q_H_MIN, Q_REPRO_BRAIN, Q_REPRO_MIN_AGE, Q_MUT, Q_CORPSE,
 Q_PASSIVE, Q_KINDS, Q_KIND_PERIOD, Q_CAP_REPLACE, Q_SPOIL_AFTER, Q_FIELD_CAP, Q_TASTE_IN0, Q_TASTE_GENE,
 Q_KIND_SEED, Q_KIND_STEP0, Q_SOC, Q_SOC_MODE,
 Q_JUV, Q_JUV_COUNT, Q_JUV_STEPS, Q_TEACH, Q_TEACH_MODE, Q_TEACH_WHEN, Q_FEED,
 # 규범의 씨앗(뒤에만 덧붙인다): process_deaths가 표시 에피소드를 닫고 죽은 개체의 먹은 양을 모을 때만 읽는다
 Q_NORM, Q_NORM_TAU, Q_STARVE_OFF, Q_TASTE_FIELD, N_IP) = range(40)


def pack_params(cfg):
    from .human_world import eff as _hw_eff     # 지연 import: 인간 재료 세계 가지가 에너지 눈금 · 먹이 자리 설정을 바꿔치는 길(꺼져 있으면 cfg 그대로)
    cfg = _hw_eff(cfg)
    fp = np.zeros(N_FP, dtype=np.float64)
    ip = np.zeros(N_IP, dtype=np.int64)
    fp[P_W] = cfg.world_w
    fp[P_H] = cfg.world_h
    fp[P_INV_CELL] = 1.0 / cfg.cell
    fp[P_INFLOW] = cfg.food_inflow
    fp[P_E_FOOD] = cfg.food_energy
    fp[P_PATCH_SIGMA] = cfg.patch_sigma
    fp[P_UNIFORM] = cfg.food_uniform_frac
    fp[P_A_RAD] = cfg.agent_radius
    fp[P_F_RAD] = cfg.food_radius
    fp[P_THRUST] = cfg.thrust_force
    fp[P_BACK] = cfg.back_frac
    fp[P_DRAG] = cfg.drag
    fp[P_VMAX] = cfg.v_max
    fp[P_MAX_TURN] = cfg.max_turn
    fp[P_PUSH] = cfg.collide_max_push
    fp[P_COLLIDE_MASS] = float(bool(cfg.collide_mass))
    fp[P_E_START] = cfg.e_start
    fp[P_E_MAX] = cfg.e_max
    fp[P_E_REPRO] = cfg.e_repro
    fp[P_CHILD_FRAC] = cfg.child_frac
    fp[P_BIRTH_COST] = cfg.birth_cost
    fp[P_BASAL] = cfg.basal_cost
    fp[P_BRAIN] = cfg.brain_cost
    fp[P_BRAIN_ACT] = cfg.brain_activity_cost
    fp[P_THRUST_COST] = cfg.thrust_cost
    fp[P_TURN_COST] = cfg.turn_cost
    fp[P_FOV] = cfg.vision_fov
    fp[P_FOVEA] = cfg.vision_fovea
    fp[P_FACE_ECC] = cfg.body_face_ecc
    fp[P_VIS_OCC] = float(bool(cfg.vision_body_occ))
    fp[P_SC_EDIBLE] = float(bool(cfg.brain2_sc_food_edible))
    fp[P_VRANGE] = cfg.vision_range
    fp[P_VNOISE] = cfg.vision_noise
    fp[P_SMELL_LEN] = cfg.smell_length
    fp[P_SMELL_GAIN] = cfg.smell_gain
    fp[P_INIT_WIN] = cfg.init_w_in
    fp[P_INIT_WREC] = cfg.init_w_rec
    fp[P_INIT_WOUT] = cfg.init_w_out
    fp[P_BIAS_THRUST] = cfg.init_bias_thrust
    fp[P_BIAS_REPRO] = cfg.init_bias_repro
    fp[P_SIGMA_INIT] = cfg.sigma_init
    fp[P_SIGMA_MIN] = cfg.sigma_min
    fp[P_SIGMA_MAX] = cfg.sigma_max
    fp[P_SIGMA_TAU] = cfg.sigma_tau
    fp[P_P_HIDDEN] = cfg.p_hidden_change
    fp[P_COLOR_SIGMA] = cfg.color_sigma
    fp[P_SYN] = cfg.synapse_cost
    fp[P_BACK_COST] = cfg.back_cost_mult
    fp[P_ETA_INIT] = cfg.eta_init
    fp[P_ETA_MAX] = cfg.eta_max
    fp[P_ETA_GFLOOR] = cfg.eta_gene_floor
    fp[P_ALPHA_INIT] = cfg.alpha_init
    fp[P_POISON] = cfg.poison
    fp[P_KIND_RATIO] = cfg.kind_ratio
    fp[P_SPOIL_RATE] = cfg.spoil_rate
    fp[P_SPOIL_MIN] = cfg.spoil_min_frac * cfg.food_energy
    fp[P_CARRY_COST] = cfg.carry_cost_mult
    fp[P_MEAT_SPOIL] = cfg.meat_spoil_mult
    fp[P_HUDDLE_CAP] = cfg.huddle_cap
    fp[P_HUDDLE_EXP] = cfg.huddle_exp
    fp[P_TASTE_RATE] = cfg.taste_rate
    fp[P_TASTE_DECAY] = cfg.taste_decay
    fp[P_TASTE_INHERIT] = cfg.taste_inherit
    fp[P_TASTE_GENE_SIGMA] = cfg.taste_gene_sigma
    fp[P_TASTE_COST] = cfg.taste_cost
    fp[P_SOC_RATE] = cfg.soc_rate
    fp[P_SOC_COST] = cfg.soc_cost
    fp[P_SOC_GENE_SIGMA] = cfg.soc_gene_sigma
    fp[P_SOC_RADIUS] = cfg.soc_radius
    ip[Q_SEED] = cfg.seed
    ip[Q_GW] = cfg.grid_w
    ip[Q_GH] = cfg.grid_h
    ip[Q_FOOD_CAP] = cfg.food_cap
    ip[Q_N_PATCH] = cfg.n_patches
    ip[Q_PATCH_LIFE] = cfg.patch_life
    ip[Q_MAX_AGE] = cfg.max_age
    ip[Q_MIN_AGENTS] = cfg.min_agents
    ip[Q_SECTORS] = cfg.vision_sectors
    ip[Q_H_MAX] = cfg.h_max
    ip[Q_H_INIT] = cfg.h_init
    ip[Q_H_MIN] = cfg.h_min
    ip[Q_REPRO_BRAIN] = int(cfg.repro_brain_controlled)
    ip[Q_REPRO_MIN_AGE] = cfg.repro_min_age
    ip[Q_MUT] = int(cfg.mutation_enabled)
    ip[Q_CORPSE] = int(cfg.corpse_to_food)
    ip[Q_PASSIVE] = int(cfg.passive)
    ip[Q_STARVE_OFF] = int(cfg.starve_off)
    ip[Q_KINDS] = int(cfg.food_kinds_enabled)
    ip[Q_KIND_PERIOD] = cfg.kind_flip_period
    ip[Q_KIND_SEED] = kind_seed_of(cfg)
    ip[Q_KIND_STEP0] = cfg.kind_step0
    ip[Q_CAP_REPLACE] = int(cfg.food_cap_replace)
    ip[Q_SPOIL_AFTER] = cfg.spoil_after
    ip[Q_FIELD_CAP] = int(cfg.field_cap)
    # 맛 블록의 첫 입력 번호. 장치가 꺼져 있거나 입력 칸이 모자라면 -1(맛 블록에 쓰지 않는다)
    taste_on = cfg.taste_enabled and cfg.n_in >= cfg.taste_in0 + N_TASTE_IN
    ip[Q_TASTE_IN0] = cfg.taste_in0 if taste_on else -1
    # 맛 배움 속도 유전자: 맛 블록이 실제로 쓰일 때만(아니면 배움도 비용도 없다)
    ip[Q_TASTE_GENE] = int(cfg.taste_gene_enabled and taste_on)
    # 보고 배우기: 맛 블록이 실제로 쓰일 때만(아니면 배움도 비용도 없다)
    ip[Q_SOC] = int(cfg.soc_taste_enabled and taste_on)
    ip[Q_TASTE_FIELD] = int(cfg.taste_field_only and taste_on)
    ip[Q_SOC_MODE] = SOC_MODES[cfg.soc_taste_mode]
    # 부모의 학습 보조 투자. 곁 계수기·졸업표는 juv_enabled나 juv_measure 둘 중 하나면 돈다(Q_JUV_COUNT)
    soc_on = bool(ip[Q_SOC])
    juv_on = cfg.juv_enabled
    ip[Q_JUV] = int(juv_on)
    ip[Q_JUV_COUNT] = int(juv_on or cfg.juv_measure)
    ip[Q_JUV_STEPS] = cfg.juv_steps
    ip[Q_TEACH] = int(cfg.teach_enabled and juv_on and soc_on)
    ip[Q_TEACH_MODE] = TEACH_MODES[cfg.teach_mode]
    ip[Q_TEACH_WHEN] = TEACH_WHENS[cfg.teach_cost_when]
    ip[Q_FEED] = int(cfg.feed_enabled and juv_on)
    # stages.I_NORM_ON과 같은 조건(입력 칸이 모자라면 장치 전체가 꺼진다)
    ip[Q_NORM] = int(cfg.norm_enabled and cfg.n_in >= cfg.norm_in0 + N_NORM_IN)
    ip[Q_NORM_TAU] = cfg.norm_mark_tau
    fp[P_JUV_EAT_FLOOR] = cfg.juv_eat_floor
    fp[P_JUV_MOVE_FLOOR] = cfg.juv_move_floor
    fp[P_JUV_POISON_MULT] = cfg.juv_poison_mult
    fp[P_JUV_KNOW_THETA] = cfg.juv_know_theta
    fp[P_TEACH_GAIN] = cfg.teach_gain
    fp[P_TEACH_COST] = cfg.teach_cost
    fp[P_TEACH_GENE_SIGMA] = cfg.teach_gene_sigma
    fp[P_FEED_RATE] = cfg.feed_rate
    fp[P_FEED_GENE_SIGMA] = cfg.feed_gene_sigma
    fp[P_FEED_LOSS] = cfg.give_loss
    fp[P_FEED_MIN] = cfg.give_min_energy
    fp[P_JUV_FOLLOW] = cfg.juv_follow
    fp[P_JUV_FOLLOW_R] = cfg.juv_follow_r
    fp[P_E_NOISE] = cfg.energy_sense_noise
    fp[P_BIRTH_SCATTER] = cfg.birth_scatter
    fp[P_BIRTH_BUD] = float(cfg.birth_bud_steps) if cfg.birth_patch else -1.0   # −1 꺼짐 · 0 하나씩 · T 무리째
    fp[P_BIRTH_P] = cfg.birth_patch_p
    fp[P_FEED_G_INIT] = cfg.feed_g_init if cfg.feed_enabled else 0.0
    fp[P_MUT_MODEL] = float(cfg.mut_model)
    fp[P_HID_INHERIT] = float(cfg.hidden_inherit)
    fp[P_MUT_RATE] = cfg.mut_rate
    fp[P_MUT_BASE_M] = cfg.mut_base_m
    fp[P_MUT_AGE_M] = cfg.mut_age_slope
    fp[P_MUT_BASE_F] = cfg.mut_base_f
    fp[P_MUT_AGE_F] = cfg.mut_age_slope_f
    return fp, ip


# ---- 몸 2.0 설정 묶음 body_p(저장 안 하는 세계 배열, float64): 칸 수가 고정인 P_*·Q_*에 안 더하고 따로 둔다 ----
# 이 파일이 읽는 머리 칸만 여기 둔다. 나머지 칸 번호와 채우는 함수(pack_body_params)는 body.py가 N_BP_HEAD부터 이어서 정한다.
# World.set_config가 설정을 바꿀 때마다 다시 채운다
BP_ON = 0            # body_enabled
BP_JAW = 1           # 턱 문(body_jaw이고 body_muscle일 때만 1)
BP_JAW_OUT = 2       # 턱 출력의 절대 번호
BP_JAW_BIAS = 3      # 턱 출력의 처음 편향
BP_REFLEX0 = 4       # 반사 처음 값 5 × 6 = 30칸(샘 × 6 + 몸 감각)
BP_WALK_GAIN = 34      # body_walk_gain(0 = 끔)
BP_WALK_COL = 35       # act의 걷기 빠르기 칸
BP_TASTE_JAW = 36    # taste_act_jaw(0 = 끔)
BP_TASTE_THETA = 37  # 턱 문턱(body_jaw_theta)
BP_TASTE_REF = 38    # 뇌줄기 섭식 반사의 에너지 문턱(body_jaw_reflex · 저장 상한의 몫)
BP_TASTE_NOLIKE = 39 # taste_act_nolike(0 = 끔)
N_BP_HEAD = 40


# ---- 유성생식 · 성선택 설정 묶음 sex_p(저장 안 하는 세계 배열, float64): 칸 수가 고정인 P_*·Q_*에 안 더하고 따로 둔다(evo-sex) ----
(SX_ON, SX_RANGE, SX_N, SX_MALE_MIN_E, SX_MALE_COST, SX_CHOICE, SX_CONTEST, SX_LOCKOUT, SX_ORN_ON, SX_ORN_COND, SX_ORN_REF,
 SX_ORN_COST, SX_GENE_SIGMA, SX_INIT_SIGMA, SX_CROSS_RATE, SX_NEU_N, SX_NEU_SIGMA, SX_VOICE_DECAY, SX_VOICE_ON, SX_CONSENT, SX_NURSE_FRONT, SX_NURSE_COS, SX_MATE_OXT,
 SX_GATE_COL, SX_GATE_MIN, SX_SC_COL, N_SX) = range(27)     # SX_GATE_COL · SX_SC_COL = b2 열 + 1(0 = 꺼짐)
# sex_tot 칸(유성생식 누계. 저장한다 — 안 쓴 세계는 모두 0이라 해시에 안 든다)
ST_NOCAND = 0       # 낳을 조건을 갖춘 암컷이 범위 안에 후보 수컷이 없어 못 낳은 수
ST_CAND1 = 1        # 낳을 조건을 갖춘 암컷 가운데 후보가 1 · 2 · 3 · 4마리 이상이었던 수(1 ~ 4번 칸)
ST_LOCKED = 5       # 겨루기 잠금 때문에 후보에서 빠진 횟수(암컷 한 번의 훑기에서 수컷마다)
ST_CONTEST_HITS = 6 # 수컷이 수컷에게 맞은 횟수
ST_TOP = 7          # 후보가 둘 이상일 때 고른 수컷이 점수 1등이었던 수(동점 포함)
ST_MULTI = 8        # 후보가 둘 이상이었던 짝짓기 수
ST_BLOCKED = 9      # 후보는 있었으나 빈 칸이 없어 못 낳은 수
N_SX_T = 12


def pack_sex_params(cfg) -> np.ndarray:
    """유성생식 설정 묶음. 꺼져 있어도 같은 모양이고 SX_ON만 0이다."""
    p = np.zeros(N_SX, dtype=np.float64)
    on = bool(cfg.sex_enabled)
    p[SX_ON] = float(on)
    p[SX_RANGE] = cfg.mate_range
    p[SX_N] = cfg.mate_n
    p[SX_MALE_MIN_E] = cfg.male_min_energy
    p[SX_MALE_COST] = cfg.male_cost
    p[SX_CHOICE] = float(on and cfg.mate_choice == 1)
    p[SX_CONSENT] = float(on and cfg.mate_consent)
    p[SX_NURSE_FRONT] = float(bool(cfg.nurse_front))      # 젖 상대(성과 무관) · 앞쪽 각은 손이 닿는 각(aim_fov)과 같다
    p[SX_NURSE_COS] = math.cos(0.5 * cfg.aim_fov)
    p[SX_MATE_OXT] = cfg.mate_oxt if on else 0.0
    if on and cfg.mate_touch:                              # 닿아야 짝: 아기 들기 · 젖 물림과 같은 닿는 거리
        p[SX_RANGE] = 2.0 * cfg.agent_radius + cfg.hum_touch_r
    if cfg.repro_gate_min > 0.0 or (on and cfg.mate_choice_sc):
        from .brain2 import CH_REPRO, K_GATE, K_SC_OUT, SCO_WIN, brain_layout
        L = brain_layout(cfg)[0]
        if cfg.repro_gate_min > 0.0:
            p[SX_GATE_COL] = L[K_GATE] + CH_REPRO + 1
            p[SX_GATE_MIN] = cfg.repro_gate_min
        if on and cfg.mate_choice_sc:
            p[SX_SC_COL] = L[K_SC_OUT] + SCO_WIN + 1
    p[SX_CONTEST] = float(on and cfg.contest_enabled)
    p[SX_LOCKOUT] = cfg.contest_lockout
    p[SX_ORN_ON] = float(on and cfg.orn_enabled)
    p[SX_ORN_COND] = float(on and cfg.orn_enabled and cfg.orn_condition)
    p[SX_ORN_REF] = cfg.orn_ref
    p[SX_ORN_COST] = cfg.orn_cost
    p[SX_GENE_SIGMA] = cfg.sex_gene_sigma
    p[SX_INIT_SIGMA] = cfg.sex_init_sigma
    p[SX_CROSS_RATE] = cfg.cross_rate
    p[SX_NEU_N] = cfg.neutral_n
    p[SX_NEU_SIGMA] = cfg.neutral_sigma
    p[SX_VOICE_DECAY] = 0.5 ** (1.0 / cfg.voice_halflife)
    p[SX_VOICE_ON] = float(on)
    return p


def alloc_state(cfg) -> State:
    n = cfg.max_agents
    mind = cfg.mind_enabled
    perturb = mind and cfg.perturb_sigma > 0.0
    dims = {"3": 3, "4": 4, "2": 2, "I": cfg.n_in, "H": cfg.h_max, "O": cfg.n_out, "NR": N_REWARD,
            "PI": cfg.n_in if mind else 1, "PH": cfg.h_max if mind else 1,
            "EI": cfg.n_in if perturb else 1, "EH": cfg.h_max if perturb else 1,
            "NP": cfg.n_proto if mind else 1, "ND": 2 * cfg.vision_sectors if mind else 1,
            "9": 9, "10": 10, "5": 5, "6": 6, "S": cfg.vision_sectors, "S1": cfg.vision_sectors + 1, "8": 8,
            "NU": max(1, cfg.neutral_n)}
    from .brain2 import N_BT2, brain_layout, pack_brain_params    # 지연 import: brain2.py가 이 파일의 이름을 쓰게 된다
    b2_l, nb, ng = brain_layout(cfg)
    dims["B2"] = nb if cfg.brain2_enabled else 1       # 꺼진 세계는 한 칸짜리 0이라 해시에 안 든다
    dims["B2G"] = ng if cfg.brain2_enabled else 1
    d = {}
    for name, dt, extra, _ in AGENT_FIELDS:
        d[name] = np.zeros((n,) + tuple(dims[e] for e in extra), dtype=dt)
    nf = cfg.food_slots
    for name, dt, _ in FOOD_FIELDS:
        d[name] = np.zeros(nf, dtype=dt)
    for name, dt, _ in ANIMAL_FIELDS:
        d[name] = np.zeros(cfg.max_animals, dtype=dt)    # 모두 0: 산 동물이 없다
    ncell = cfg.grid_w * cfg.grid_h
    ext = cfg.ext_size
    # 암수(sex_enabled)는 확장 입출력 없이도 켤 수 있는데 번식 커널이 C_MATINGS(30)에 쓴다 — 기본 길이(24)면 배열 밖 힙을 덮어쓴다(시험 프로세스가 아무 데서나 죽던 원인 · 2026-12-04)
    d["counters"] = np.zeros(N_COUNTERS_EXT if (ext or cfg.sex_enabled) else N_COUNTERS_BASE, dtype=np.int64)
    d["ledger"] = np.zeros(N_LEDGER, dtype=np.float64)
    d["budget"] = np.zeros(N_BUDGET_EXT if ext else N_BUDGET_BASE, dtype=np.float64)
    d["trail"] = np.zeros(ncell, dtype=np.float64)
    d["soil"] = np.zeros(ncell, dtype=np.float64)
    d["a_start"] = np.zeros(ncell + 1, dtype=np.int32)
    d["a_items"] = np.zeros(n, dtype=np.int32)
    d["f_start"] = np.zeros(ncell + 1, dtype=np.int32)
    d["f_items"] = np.zeros(nf, dtype=np.int32)
    d["cursor"] = np.zeros(ncell, dtype=np.int32)
    d["bbuf"] = np.zeros((2 * n + 8, 6), dtype=np.int64)
    d["dbuf"] = np.zeros((2 * n + 8, 7), dtype=np.int64)
    d["dbuf_f"] = np.zeros(2 * n + 8, dtype=np.float64)
    d["grad_tab"] = np.zeros((TAG_ROWS, N_GT), dtype=np.float64)
    d["norm_tab"] = np.zeros((TAG_ROWS_NORM, N_NT), dtype=np.float64)
    d["norm_tab_role"] = np.zeros((3, N_RT), dtype=np.float64)
    # 구간표: 행 0~2 = 벌 받은 개체를 벌 준 집행자의 역할, 행 3 = 표시됐으나 벌 안 받음; 열 = 벌 뒤 경과 구간 넷;
    # 마지막 축 = [노출, 가로채기]
    d["norm_hist"] = np.zeros((4, 4, 2), dtype=np.float64)
    # 눈가림(blind) 비율의 지수평활 [합, 무게](최근 ~norm_mem_tau 스텝, 무게로 나눠 시작 편향 없음). 계수표와 따로 지우지 않는다
    d["norm_blind"] = np.zeros(2, dtype=np.float64)
    # 때 맞춤의 누적(측정용): [바란 합, 빈 자리에 잘린 합, 사냥감 몸이 모자라 줄인 합, 얻은 합] (animals.ST_*)
    d["sync_tot"] = np.zeros(4, dtype=np.float64)
    from .body import N_BT, pack_body_params    # 지연 import: body.py가 이 파일을 불러온다
    d["body_p"] = pack_body_params(cfg)
    d["body_tot"] = np.zeros(N_BT, dtype=np.float64)    # 몸 비용 누계(저장 안 함)
    from .pile import pack_pile_params                  # 지연 import: pile.py가 이 파일을 불러온다
    d["pile_tot"] = np.zeros(N_PT, dtype=np.float64)    # 더미 누계(저장한다)
    d["pile_p"] = pack_pile_params(cfg)                 # 더미 설정 묶음(저장 안 함)
    d["pile_head"] = np.full(ncell, -1, dtype=np.int32)       # 칸마다 더미 목록의 머리(저장 안 함, 매 스텝 pile_pass가 다시 짓는다)
    d["pile_next"] = np.full(nf, -1, dtype=np.int32)          # 더미 목록의 다음 칸(저장 안 함)
    from .bush import pack_bush_params                  # 지연 import: bush.py가 이 파일을 불러온다
    # 덤불 누계(저장한다). 두 열쇠(bush_twokey_steps)가 켜진 세계만 꼬리 칸(BT_OPEN2 ~ BT_OPENN)을 둔다 — 꺼진 세계의 배열 길이 · 해시는 옛날 그대로
    d["bush_tot"] = np.zeros(bush_tot_len(cfg), dtype=np.float64)     # 짝 거절이면 꼬리가 더 길다(BT_TK_NEAR ~ BT_FIRST_HIT)
    d["bush_p"] = pack_bush_params(cfg)                 # 덤불 설정 묶음(저장 안 함)
    d["tool_p"] = pack_tool_params(cfg)                 # 도구 설정 묶음(저장 안 함)
    d["egg_tot"] = np.zeros(N_EGG_T, dtype=np.float64)  # 알 단속 누계(저장한다)
    d["sex_tot"] = np.zeros(N_SX_T, dtype=np.float64)      # 유성생식 누계(저장한다 — 안 쓴 세계는 모두 0이라 해시에 안 든다)
    d["sex_p"] = pack_sex_params(cfg)                      # 유성생식 설정 묶음(저장 안 함)
    d["hum_p"] = pack_human_params(cfg)                    # 인간 재료 설정 묶음(저장 안 함 · 구간표 human.py)
    d["hm_tot"] = np.zeros(N_HT, dtype=np.float64)         # 뇌 몫 재기 누계(저장 안 함 · human_enabled와 무관하게 늘 센다 · 곱 칸을 거친 값)
    d["hm_env"] = np.array(HE_DEFAULTS, dtype=np.float64)  # 인간 재료 환경 신호(저장 안 함 · 빛 · 기온 …)
    d["hm_rtot"] = np.zeros(N_HRT, dtype=np.float64)        # 인간 재료 번식 통계 누계(저장 안 함 · human_repro.HRT_*)
    d["hm_dn"] = np.zeros(N_DN, dtype=np.float64)          # 인간 재료 환경 가지가 센 것(저장 안 함 · human_eat.DN_*)
    d["hm_btot"] = np.zeros(4, dtype=np.float64)           # 인간 재료 몸 통계 누계(저장 안 함 · human_body.BT_*)
    d["aim_p"] = pack_aim_params(cfg)                      # 대상 고르기 설정 묶음(저장 안 함)
    d["aim_tot"] = np.zeros(CT0 + N_COMBO_T, dtype=np.float64)    # 대상 고르기 누계(저장 안 함)
    d["aim_flag"] = np.zeros(cfg.max_agents, dtype=np.int8)   # 이번 스텝의 치기가 사람에게 갔는가(저장 안 함)
    d["atk_tot"] = np.zeros(N_ATK_T, dtype=np.float64)     # 함께 쳐야 먹히는 치기 누계(저장 안 함 — 저장 필드를 늘리면 옛 해시가 깨진다)
    d["b2_p"] = pack_brain_params(cfg)                   # 뇌 2.0 설정 묶음(저장 안 함)
    d["b2_l"] = b2_l                                     # 뇌 2.0 배치표(저장 안 함)
    d["b2_tot"] = np.zeros(N_BT2, dtype=np.float64)      # 뇌 값 누계(저장 안 함)
    d["gate_tot"] = np.zeros(2)                            # 번식 문(repro_gate_min) 누계 [막힘, 지남] · 저장 안 함
    d["plast_tot"] = np.zeros(1)                           # 학습 비용(plast_cost) 누계 · 저장 안 함
    d["see_food"] = np.zeros((n, cfg.vision_sectors), dtype=np.float32)   # 시야 칸마다 먹을 수 있는 먹이의 가까움(brain2_sc_food_edible · 저장 안 함 — 감각이 스텝마다 다시 쓴다)
    d["snd_in"] = np.zeros((n, cfg.vision_sectors + 4), dtype=np.float32)   # 상구로 가는 방위 자극(brain2_sound · 저장 안 함)
    from .brain2 import brain_tables, expand_table
    d["b2_gt"], d["b2_grp"], d["b2_om"] = brain_tables(cfg)    # 유전자 표(새 처음 값 · σ · 아래 · 위) · 감각 묶음 · 통로 출력 지도(저장 안 함)
    from .brain2 import gene_cuts
    d["b2_cuts"] = gene_cuts(cfg)                         # 뇌 2.0 유전자 블록(= 섞기의 염색체) 경계: 시작 칸들 + 끝(저장 안 함)
    # 섞기 마스크: 새끼의 유전자 칸마다 0 = 어미 · 1 = 아비에게서 왔다(스텝 끝 변이 호출이 읽는다. 저장 안 함). 유성 세계만 크게 잡는다 — 아니면 한 칸짜리
    d["b2_xmask"] = np.zeros((n, ng) if (cfg.sex_enabled and cfg.brain2_enabled) else (1, 1), dtype=np.uint8)
    d["b2_ex"] = np.array(expand_table(cfg))               # 펼침 층 · 맥락 층의 고정된 성긴 연결 표(저장 안 함 — 씨앗에서 다시 만든다)
    for name, v in HASH_DEFAULTS.items():
        d[name][...] = v    # 옛 체크포인트에 없는 필드는 이 값 그대로 남는다(a_held가 0이면 0번 칸을 든 꼴이 된다)
    for name, v in UNSAVED_DEFAULTS.items():
        d[name][...] = v
    return State(**d)


# ---- 작은 도우미 ----
@njit(cache=True, inline="always")
def _wrap(v, size):
    v = v - math.floor(v / size) * size
    if v >= size:
        v = 0.0
    return v


@njit(cache=True, inline="always")
def _wdiff(d, size):
    half = 0.5 * size
    if d > half:
        d -= size
    elif d < -half:
        d += size
    return d


@njit(cache=True)
def patch_center(seed, k, step, n_patches, patch_life, w, h):
    """먹이 자리 k의 지금 위치. step만으로 정해진다(저장할 상태 없음)."""
    e = (step + (k * patch_life) // n_patches) // patch_life
    return u01(seed, S_PATCH, k, 2 * e) * w, u01(seed, S_PATCH, k, 2 * e + 1) * h


# 떨어진 여러 지역(bush_regions > 0). 덤불 설정 묶음 bush_p(저장 안 함)의 꼬리 칸 — spawn_food도 읽으므로 bush.py가 아니라 여기 둔다
BSP_REG_K = 17       # 지역 수 K(0 = 끔)
BSP_REG_R = 18       # 지역 반지름
BSP_REG_FOOD = 19    # 1이면 흩어진 보통 먹이도 지역 안에서만 난다(bush_region_food)


@njit(cache=True)
def region_center(r, n_reg, w, h):
    """지역 r(0 ~ n_reg − 1)의 중심. 세계를 cols × rows 격자로 고르게 나눈 칸의 가운데(cols = ⌈√n_reg⌉) — 씨앗과 무관하다."""
    cols = int(math.ceil(math.sqrt(n_reg)))
    rows = (n_reg + cols - 1) // cols
    return (r % cols + 0.5) * w / cols, (r // cols + 0.5) * h / rows


@njit(cache=True)
def region_point(cx, cy, rr, u1, u2, w, h):
    """중심 (cx, cy) · 반지름 rr인 원 안의 고른 점(u1 · u2는 [0, 1) 균등). 토러스로 감는다."""
    d = rr * math.sqrt(u1)
    a = 6.283185307179586 * u2
    return _wrap(cx + d * math.cos(a), w), _wrap(cy + d * math.sin(a), h)


@njit(cache=True)
def good_kind(seed, step, period):
    """지금 먹어도 되는 먹이 종류(0 또는 1). 구간마다 무작위로 다시 정해진다."""
    return int(u01(seed, S_KIND, step // period, 1) * 2.0)


def kind_seed_of(cfg):
    """독 순서를 정하는 씨앗(kind_seed가 -1이면 seed)."""
    return cfg.seed if cfg.kind_seed < 0 else cfg.kind_seed


def cfg_good_kind(cfg, step):
    """세계 설정 기준으로 이 스텝에 먹어도 되는 종류. 커널 eat과 같은 셈(kind_seed·kind_step0 반영)."""
    return int(good_kind(kind_seed_of(cfg), step + cfg.kind_step0, cfg.kind_flip_period))


@njit(cache=True, inline="always")
def pick_kind(seed, a, b, ratio):
    """새로 나는 먹이의 종류. ratio는 KIND_B가 나는 비율이다. 난수 번호 (a, b)는 부르는 쪽이 서로 겹치지 않게 준다."""
    if u01(seed, S_KIND, a, b) < ratio:
        return KIND_B
    return KIND_A


@njit(cache=True, inline="always")
def juv_ramp(a, floor, steps):
    """미숙기 비율: floor에서 시작해 a가 steps에 이르면 1. 연속·선형이다(문턱 아님).
    a는 부르는 쪽이 맞춘다: move는 증가 전 나이(age), eat·계수는 age - 1."""
    if a >= steps:
        return 1.0
    return floor + (1.0 - floor) * (a / steps)


@njit(cache=True, inline="always")
def always_edible(kind):
    """이 종류는 어느 쪽이 독이든 늘 먹을 수 있고 들판 알이 아닌가(사체·고기)."""
    for e in ALWAYS_EDIBLE:
        if kind == e:
            return True
    return False


@njit(cache=True, inline="always")
def is_tool(kind):
    """이 종류는 도구(돌 · 막대기)인가. 도구는 먹이가 아니다: 못 먹고 · 안 썩고 · 상한에 안 걸리고 · 들판 알이 아니다. 먹이 종류를 가리는 자리는 모두 이것을 거친다."""
    return kind == KIND_STONE or kind == KIND_STICK


def tool_mask(kinds):
    """is_tool의 배열 판(파이썬). 다시 보기와 시험이 쓴다."""
    return np.isin(kinds, (KIND_STONE, KIND_STICK))


# 도구 설정 묶음 tool_p(저장 안 하는 세계 배열) 칸. kernels의 P_* · stages의 F_* · animals의 AF_* 칸 수는 시험이 고정하므로 따로 둔다.
# 치기(stages.attack · animals.attack_animals)와 이동(move)이 읽는다. 꺼져 있으면 배수 1 · 닿음 0이라 옛 동작과 같다
# 둘째 손(TP_H2_COL = 쥐기 명령을 읽는 출력 칸, −1이면 꺼짐)과 던지기(TP_THROW …)도 여기에 둔다: carry2 · tool.throw_pass · 이동이 읽는다
(TP_ON, TP_STRIKE, TP_REACH, TP_LOAD, TP_STONE_N, TP_STICK_N, TP_H2_COL, TP_THROW, TP_T_RANGE, TP_T_NEAR, TP_T_FAR,
 TP_ATK_DMG, TP_ATK_COST, TP_A_RAD, TP_PREY_RAD, TP_PRED_RAD, N_TP) = range(17)


def pack_tool_params(cfg):
    p = np.zeros(N_TP, dtype=np.float64)
    p[TP_STRIKE] = 1.0
    p[TP_LOAD] = 1.0
    if cfg.tool_enabled:
        p[TP_ON] = 1.0
        p[TP_STRIKE] = cfg.tool_strike_mult
        p[TP_REACH] = cfg.tool_stick_reach
        p[TP_LOAD] = cfg.tool_load
        p[TP_STONE_N] = cfg.tool_stone_n
        p[TP_STICK_N] = cfg.tool_stick_n
    p[TP_H2_COL] = float(cfg.body_out0 + BOUT_SPARE) if cfg.hand2_enabled else -1.0
    if cfg.tool_enabled and cfg.throw_enabled:
        p[TP_THROW] = 1.0
        p[TP_T_RANGE], p[TP_T_NEAR], p[TP_T_FAR] = cfg.throw_range, cfg.throw_hit_near, cfg.throw_hit_far
        p[TP_ATK_DMG], p[TP_ATK_COST], p[TP_A_RAD] = cfg.attack_damage, cfg.attack_cost, cfg.agent_radius
        p[TP_PREY_RAD], p[TP_PRED_RAD] = cfg.prey_radius, cfg.pred_radius
    return p


@njit(cache=True, inline="always")
def held_tool(s, i):
    """개체 i가 든 도구의 종류(KIND_STONE · KIND_STICK). 도구를 안 들었으면 -1. 두 손을 다 본다: 어느 손이든 도구면 치기 피해 배수가 한 번 걸리고,
    막대기가 한 손이라도 있으면 막대기로 돌려준다(닿는 거리가 늘어난다)."""
    kk = -1
    j = s.a_held[i]
    if j >= 0 and is_tool(s.f_kind[j]):
        kk = s.f_kind[j]
    j = s.a_held2[i]
    if j >= 0 and is_tool(s.f_kind[j]) and (kk < 0 or s.f_kind[j] == KIND_STICK):
        kk = s.f_kind[j]
    return kk


@njit(cache=True)
def _hand_class(s, j):
    """든 것의 갈래: 0 빈손 · 1 먹이(도구가 아닌 것) · 2 돌 · 3 막대기."""
    if j < 0:
        return 0
    if not is_tool(s.f_kind[j]):
        return 1
    return 3 if s.f_kind[j] == KIND_STICK else 2


@njit(cache=True)
def hand_pick(s, i):
    """③ 이번에 쓸 손: 1 첫째 · 2 둘째 · 0 빈손 · −1 지금까지의 동작(든 것이 없거나 빈손과 값이 같다). 값 = 든 갈래마다 타고남 + 배움. 같은 갈래면 첫째 손. 난수 없음."""
    if s.aim_p[AP_HAND] <= 0.0:
        return -1
    j1 = s.a_held[i]
    j2 = s.a_held2[i]
    if j1 < 0 and j2 < 0:
        return -1
    k2 = int(s.aim_p[AP_C2])
    g2 = int(s.aim_p[AP_C2G])
    v0 = float(s.b2g[i, g2 + K2G_HAND]) + float(s.b2[i, k2 + K2_DW + K2_HAND])
    best = -1
    bv = -math.inf
    for h in range(1, 3):
        j = j1 if h == 1 else j2
        if j >= 0:
            c = _hand_class(s, j)
            v = float(s.b2g[i, g2 + K2G_HAND + c]) + float(s.b2[i, k2 + K2_DW + K2_HAND + c])
            if v > bv:
                bv = v
                best = h
    if v0 > bv:
        return 0
    if v0 == bv:
        return -1
    return best


@njit(cache=True)
def hand_commit(s, i):
    """고른 손으로 실제로 했다: 후보(빈손 + 든 손)가 둘 이상이면 흔적 = 고른 갈래 − 후보 평균."""
    h = hand_pick(s, i)
    if h < 0:
        return
    k2 = int(s.aim_p[AP_C2])
    c1 = _hand_class(s, s.a_held[i])
    c2 = _hand_class(s, s.a_held2[i])
    n = 1.0 + (1.0 if c1 > 0 else 0.0) + (1.0 if c2 > 0 else 0.0)
    chosen = 0 if h == 0 else (c1 if h == 1 else c2)
    for c in range(4):
        share = (1.0 if c == 0 else 0.0) + (1.0 if c == c1 and c1 > 0 else 0.0) + (1.0 if c == c2 and c2 > 0 else 0.0)
        s.b2[i, k2 + K2_E + K2_HAND + c] = (1.0 if c == chosen else 0.0) - share / n


@njit(cache=True)
def strike_tool(s, i):
    """치기에 쓰는 도구: aim_hand가 꺼졌거나 고를 것이 없으면 held_tool 그대로, 아니면 고른 손의 도구(빈손 · 먹이 손이면 −1)."""
    h = hand_pick(s, i)
    if h < 0:
        return held_tool(s, i)
    if h == 0:
        return -1
    j = s.a_held[i] if h == 1 else s.a_held2[i]
    return s.f_kind[j] if is_tool(s.f_kind[j]) else -1


def always_edible_mask(kinds):
    """always_edible의 배열 판(파이썬). 다시 보기와 시험이 쓴다."""
    return np.isin(kinds, ALWAYS_EDIBLE)


@njit(cache=True, inline="always")
def is_field(s, j):
    """먹이 칸 j가 들판 알인가: 들판을 떠난 적 없고 늘 먹을 수 있는 종류(사체·고기)도 도구도 아니다."""
    return s.f_dropped[j] == 0 and not always_edible(s.f_kind[j]) and not is_tool(s.f_kind[j])


@njit(cache=True)
def _place_food(s, px, py, e, kind, step, field_cap):
    """빈 먹이 칸에 아무도 들지 않은 들판 물건으로 놓는다. field_cap이면 들판 알 수도 센다. 자리가 없으면 False."""
    nslots = s.fx.shape[0]
    cur = s.counters[C_FOOD_CURSOR]
    for _ in range(nslots):
        if cur >= nslots:
            cur = 0
        if not s.f_alive[cur]:
            s.fx[cur] = px
            s.fy[cur] = py
            s.f_energy[cur] = e
            s.f_kind[cur] = kind
            s.f_born[cur] = step
            s.f_holder[cur] = -1
            s.f_dropped[cur] = 0
            s.f_owner[cur] = -1     # 더미 전용 칸은 더미를 놓는 pile.py가 이 뒤에 채운다(다시 쓰는 칸에 낡은 주인이 안 남게)
            s.f_otag[cur] = -1
            s.f_ax[cur] = 0.0
            s.f_ay[cur] = 0.0
            s.f_alive[cur] = True
            s.counters[C_NFOOD] += 1
            if is_tool(kind):
                s.counters[C_NTOOL] += 1
            if field_cap != 0 and is_field(s, cur):
                s.counters[C_NFIELD] += 1
            s.counters[C_FOOD_CURSOR] = cur + 1
            return True
        cur += 1
    return False


@njit(cache=True)
def _drop_food_slot(s, j, field_cap):
    """먹이 칸 j를 비운다. 먹이 칸을 없애는 길은 모두 여기를 지난다.
    든 개체가 있으면 손을 풀고, field_cap이고 들판 알이면 들판 알 수도 줄인다. 에너지 장부는 부르는 쪽이 쓴다."""
    h = s.f_holder[j]
    if h >= 0:
        if s.a_held[h] == j:
            s.a_held[h] = -1
        if s.a_held2[h] == j:
            s.a_held2[h] = -1
        s.f_holder[j] = -1
    if field_cap != 0 and is_field(s, j):
        s.counters[C_NFIELD] -= 1
    s.f_alive[j] = False
    s.counters[C_NFOOD] -= 1
    if is_tool(s.f_kind[j]):
        s.counters[C_NTOOL] -= 1


@njit(cache=True)
def _evict_oldest(s, field_cap):
    """가장 먼저 놓인 먹이 하나를 없앤다(같은 스텝에 놓인 것끼리는 낮은 칸부터).
    field_cap이면 들판 알만 고르고(든 알·내려놓은 알·사체는 두고), 아니면 사체도 가리지 않는다.
    없앤 에너지는 장부의 L_LOST로 간다. 없앨 먹이가 없으면 False."""
    best = -1
    born = 0
    for j in range(s.fx.shape[0]):
        if not s.f_alive[j] or (field_cap != 0 and not is_field(s, j)) or s.f_kind[j] == KIND_BUSH or is_tool(s.f_kind[j]):
            continue
        if best < 0 or s.f_born[j] < born:
            best = j
            born = s.f_born[j]
    if best < 0:
        return False
    _drop_food_slot(s, best, field_cap)
    s.counters[C_FOOD_REPLACED] += 1
    s.ledger[L_LOST] += s.f_energy[best]
    return True


@njit(cache=True)
def make_room(s, cap, replace, field_cap):
    """새 먹이 한 알을 놓아도 되는가. 상한에 닿았으면 replace일 때만 가장 오래된 것을 치우고 True.
    field_cap이면 들판 알 수로, 아니면 칸 점유 수로 상한과 견준다."""
    n = s.counters[C_NFIELD] if field_cap != 0 else s.counters[C_NFOOD] - int(s.bush_tot[BT_SLOTS])    # 덤불 칸은 상한에 안 센다
    if n < cap:
        return True
    if replace == 0:
        return False
    return _evict_oldest(s, field_cap)


@njit(cache=True)
def evict_stored(s, field_cap):
    """들지 않은 들판 아닌 물건(내려놓은 알·사체) 가운데 가장 먼저 놓인 것(같으면 낮은 칸)을 치운다.
    에너지는 장부의 L_LOST로 간다. 치울 것이 없으면 False."""
    best = -1
    born = 0
    for j in range(s.fx.shape[0]):
        if not s.f_alive[j] or s.f_holder[j] >= 0 or is_field(s, j) or s.f_kind[j] == KIND_BUSH or is_tool(s.f_kind[j]):
            continue
        if best < 0 or s.f_born[j] < born:
            best = j
            born = s.f_born[j]
    if best < 0:
        return False
    _drop_food_slot(s, best, field_cap)
    s.counters[C_STORE_EVICTED] += 1
    s.ledger[L_LOST] += s.f_energy[best]
    return True


@njit(cache=True)
def store_room(s, field_cap):
    """들판 아닌 물건 하나를 더 둘 자리가 있는가. 들판 아닌 물건은 개체 칸 수(max_agents)까지만 둔다.
    찼으면 evict_stored로 자리를 내 보고 그 결과를 돌려준다. 들판 알 수를 세는 세계(field_cap)에서만 부른다."""
    if s.counters[C_NFOOD] - s.counters[C_NFIELD] - int(s.bush_tot[BT_SLOTS]) - s.counters[C_NTOOL] < s.x.shape[0]:    # 도구 칸도 상한에 안 센다
        return True
    return evict_stored(s, field_cap)


# ---- 먹이 ----
@njit(cache=True)
def spawn_food(step, s, fp, ip, mult=1.0):
    seed = ip[Q_SEED]
    w = fp[P_W]
    h = fp[P_H]
    e_food = fp[P_E_FOOD]
    n_patches = ip[Q_N_PATCH]
    n_reg = int(s.bush_p[BSP_REG_K]) if s.bush_p[BSP_REG_FOOD] != 0.0 else 0     # 지역 먹이: 흩어진 먹이도 지역 안에서만
    s.budget[0] += fp[P_INFLOW] * mult
    while s.budget[0] >= e_food:
        if not make_room(s, ip[Q_FOOD_CAP], ip[Q_CAP_REPLACE], ip[Q_FIELD_CAP]):
            s.ledger[L_DISCARD] += s.budget[0]
            s.budget[0] = 0.0
            break
        serial = s.counters[C_FOOD_SERIAL]
        s.counters[C_FOOD_SERIAL] += 1
        if n_reg > 0:
            r = int(u01(seed, S_FOOD, serial, 3) * n_reg)
            if r >= n_reg:
                r = n_reg - 1
            cx, cy = region_center(r, n_reg, w, h)
            px, py = region_point(cx, cy, s.bush_p[BSP_REG_R], u01(seed, S_FOOD, serial, 1), u01(seed, S_FOOD, serial, 2), w, h)
        elif n_patches == 0 or u01(seed, S_FOOD, serial, 0) < fp[P_UNIFORM]:
            px = u01(seed, S_FOOD, serial, 1) * w
            py = u01(seed, S_FOOD, serial, 2) * h
        else:
            k = int(u01(seed, S_FOOD, serial, 3) * n_patches)
            cx, cy = patch_center(seed, k, step, n_patches, ip[Q_PATCH_LIFE], w, h)
            px = _wrap(cx + fp[P_PATCH_SIGMA] * normal(seed, S_FOOD, serial, 4), w)
            py = _wrap(cy + fp[P_PATCH_SIGMA] * normal(seed, S_FOOD, serial, 5), h)
        kind = KIND_A
        if ip[Q_KINDS] != 0:
            kind = pick_kind(seed, serial, 0, fp[P_KIND_RATIO])
        if _place_food(s, px, py, e_food, kind, step, ip[Q_FIELD_CAP]):
            s.ledger[L_SPAWN] += e_food
            s.budget[0] -= e_food
        else:
            s.ledger[L_DISCARD] += s.budget[0]
            s.budget[0] = 0.0
            break


@njit(cache=True)
def spoil_food(step, s, fp, ip, rate_mult=1.0):
    """난 지 spoil_after 스텝이 지난 먹이(사체 포함)를 스텝마다 spoil_rate * rate_mult 비율로 줄인다.
    고기(KIND_MEAT)는 여기에 meat_spoil_mult를 더 곱한다. 줄어든 에너지는 장부의 L_LOST로 가고, 남은 것이 하한(spoil_min_frac * food_energy) 아래면 남은 것도
    L_LOST로 넣고 칸을 비운다. 순차 커널이다."""
    after = ip[Q_SPOIL_AFTER]
    rate = fp[P_SPOIL_RATE] * rate_mult
    floor = fp[P_SPOIL_MIN]
    for j in range(s.fx.shape[0]):
        if not s.f_alive[j] or step - s.f_born[j] < after or s.f_kind[j] == KIND_PILE or s.f_kind[j] == KIND_BUSH or s.f_kind[j] == KIND_HERB or is_tool(s.f_kind[j]):
            continue    # 더미는 pile.py의 pile_pass가 따로 썩히고, 덤불 · 도구는 안 썩는다
        r = rate
        if s.f_kind[j] == KIND_MEAT:
            r = rate * fp[P_MEAT_SPOIL]
        lost = s.f_energy[j] * r
        s.f_energy[j] -= lost
        s.ledger[L_LOST] += lost
        if s.f_energy[j] < floor:
            s.ledger[L_LOST] += s.f_energy[j]
            _drop_food_slot(s, j, ip[Q_FIELD_CAP])
            s.counters[C_SPOILED] += 1


# ---- 격자 ----
@njit(cache=True)
def build_grid(x, y, alive, inv_cell, gw, gh, start, items, cursor):
    ncell = gw * gh
    for c in range(ncell + 1):
        start[c] = 0
    n = x.shape[0]
    for i in range(n):
        if alive[i]:
            cx = int(x[i] * inv_cell)
            cy = int(y[i] * inv_cell)
            if cx >= gw:
                cx = gw - 1
            if cy >= gh:
                cy = gh - 1
            start[cy * gw + cx + 1] += 1
    for c in range(ncell):
        start[c + 1] += start[c]
    for c in range(ncell):
        cursor[c] = start[c]
    for i in range(n):
        if alive[i]:
            cx = int(x[i] * inv_cell)
            cy = int(y[i] * inv_cell)
            if cx >= gw:
                cx = gw - 1
            if cy >= gh:
                cy = gh - 1
            c = cy * gw + cx
            items[cursor[c]] = i
            cursor[c] += 1


# ---- 감각 ----
@njit(cache=True, inline="always")
def _see(obs, i, ch, nsec, ddx, ddy, d, rad, hi, fov, vrange, sgn, fovea):
    """물체 하나를 시야 칸에 반영한다. 칸마다 가장 가까운 것 하나만 남는다(가림).
    sgn이 -1이면 그 값을 음수로 적는다(먹이 종류 1). 가까움의 비교는 절댓값으로 한다."""
    ang = math.atan2(ddy, ddx) - hi
    ang = ang - 6.283185307179586 * math.floor((ang + 3.141592653589793) / 6.283185307179586)
    if d <= rad:
        delta = 3.141592653589793
    else:
        delta = math.asin(rad / d)
    half = 0.5 * fov
    lo = ang - delta
    hi_a = ang + delta
    if hi_a < -half or lo > half:
        return
    s_lo = sec_bin(lo, half, fov, nsec, fovea)
    s_hi = sec_bin(hi_a, half, fov, nsec, fovea)
    if s_lo < 0:
        s_lo = 0
    if s_hi > nsec - 1:
        s_hi = nsec - 1
    gap = d - rad
    if gap < 0.0:
        gap = 0.0
    c = np.float32(1.0 - gap / vrange)
    if c <= 0.0:
        return
    other = 1 - ch
    for sec in range(s_lo, s_hi + 1):
        cur = abs(obs[i, sec])
        if obs[i, nsec + sec] > cur:
            cur = obs[i, nsec + sec]
        if c > cur:
            obs[i, ch * nsec + sec] = c * sgn
            obs[i, other * nsec + sec] = 0.0


VIS_FINE = 256       # vision_body_occ의 잔칸 수(시야각 200도면 잔칸 하나가 0.8도)


@njit(cache=True, inline="always")
def _span(ddx, ddy, d, rad, hi, half, vrange):
    """물체 하나가 차지하는 각(정면 기준 lo ~ hi_a)과 가까움 c. 시야 밖이면 첫 값이 False. 식은 _see와 같다."""
    ang = math.atan2(ddy, ddx) - hi
    ang = ang - 6.283185307179586 * math.floor((ang + 3.141592653589793) / 6.283185307179586)
    if d <= rad:
        delta = 3.141592653589793
    else:
        delta = math.asin(rad / d)
    lo = ang - delta
    hi_a = ang + delta
    gap = d - rad
    if gap < 0.0:
        gap = 0.0
    c = np.float32(1.0 - gap / vrange)
    if hi_a < -half or lo > half or c <= 0.0:
        return False, 0.0, 0.0, np.float32(0.0)
    return True, lo, hi_a, c


@njit(cache=True, inline="always")
def _fine_range(lo, hi_a, half, fov):
    k0 = int(math.floor((lo + half) / fov * VIS_FINE))
    k1 = int(math.floor((hi_a + half) / fov * VIS_FINE))
    return min(max(k0, 0), VIS_FINE - 1), min(max(k1, 0), VIS_FINE - 1)


@njit(cache=True)
def _occ_body(obs, i, depth, nsec, lo, hi_a, c, half, fov, fovea, blocks):
    """vision_body_occ: 개체 하나를 개체 칸에 맺고(칸마다 가장 가까운 개체 — 물건은 개체를 안 가린다), blocks면 덮는 잔칸에 깊이를 남긴다."""
    s_lo = max(sec_bin(lo, half, fov, nsec, fovea), 0)
    s_hi = min(sec_bin(hi_a, half, fov, nsec, fovea), nsec - 1)
    for sec in range(s_lo, s_hi + 1):
        if c > obs[i, nsec + sec]:
            obs[i, nsec + sec] = c
    if blocks:
        k0, k1 = _fine_range(lo, hi_a, half, fov)
        for k in range(k0, k1 + 1):
            if c > depth[k]:
                depth[k] = c


@njit(cache=True)
def _put_thing(obs, see_food, i, depth, bin2sec, nsec, lo, hi_a, c, val, edible, half, fov, fovea, occ):
    """물건 하나(먹이 · 돌 · 막대). occ(vision_body_occ)면 더 가까운 몸이 덮지 않은 각의 칸에만 시야 값(c × val)을 쓴다. occ가 아니면 시야 값은 _see가 쓴다.
    edible이면 같은 칸에 "먹을 수 있는 먹이의 가까움"도 남긴다."""
    s_lo = max(sec_bin(lo, half, fov, nsec, fovea), 0)
    s_hi = min(sec_bin(hi_a, half, fov, nsec, fovea), nsec - 1)
    hidden = False
    k0 = 0
    k1 = -1
    if occ:
        k0, k1 = _fine_range(lo, hi_a, half, fov)
        for k in range(k0, k1 + 1):
            if depth[k] >= c:
                hidden = True
    if not hidden:
        for sec in range(s_lo, s_hi + 1):
            if occ and c > abs(obs[i, sec]):
                obs[i, sec] = c * val
            if edible and c > see_food[i, sec]:
                see_food[i, sec] = c
        return
    for k in range(k0, k1 + 1):      # 일부 또는 전부 가림: 안 덮인 잔칸이 속한 칸만
        if depth[k] < c:
            sec = min(max(bin2sec[k], s_lo), s_hi)
            if c > abs(obs[i, sec]):
                obs[i, sec] = c * val
            if edible and c > see_food[i, sec]:
                see_food[i, sec] = c


@njit(cache=True, parallel=True)
def _sense_par(step, fp, ip, alive, x, y, heading, vx, vy, energy, age, touch, ate, obs,
               fx, fy, f_alive, f_kind, f_holder, a_start, a_items, f_start, f_items, taste_m, f_energy, hm_by, see_food, learn_off):
    # 주의: prange 안에서 상태 묶음을 거쳐 배열에 쓰면 numba가 그 쓰기를 조용히 버린다.
    # 병렬 커널은 반드시 배열을 직접 받는다.
    n = x.shape[0]
    n_in = obs.shape[1]
    seed = ip[Q_SEED]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    nsec = ip[Q_SECTORS]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    fov = fp[P_FOV]
    fovea = fp[P_FOVEA]
    vrange = fp[P_VRANGE]
    vr2 = vrange * vrange
    a_rad = fp[P_A_RAD]
    f_rad = fp[P_F_RAD]
    noise = fp[P_VNOISE]
    e_noise = fp[P_E_NOISE]
    sl2 = fp[P_SMELL_LEN] * fp[P_SMELL_LEN]
    reach = int(math.ceil(vrange * inv_cell))
    base = 2 * nsec
    t0 = ip[Q_TASTE_IN0]
    taste = t0 >= 0 and t0 + N_TASTE_IN <= n_in
    occ = fp[P_VIS_OCC] > 0.5
    edible_on = fp[P_SC_EDIBLE] > 0.5
    half = 0.5 * fov
    bin2sec = np.zeros(VIS_FINE, dtype=np.int64)
    if occ:
        for k in range(VIS_FINE):
            bin2sec[k] = min(max(sec_bin(-half + (k + 0.5) * fov / VIS_FINE, half, fov, nsec, fovea), 0), nsec - 1)
    for i in prange(n):
        if not alive[i]:
            continue
        for k in range(n_in):
            obs[i, k] = 0.0
        xi = x[i]
        yi = y[i]
        hi = heading[i]
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        smell = 0.0
        depth = np.zeros(VIS_FINE if occ else 1, dtype=np.float32)   # vision_body_occ: 잔칸마다 가장 가까운 몸의 가까움
        if edible_on:
            for k in range(nsec):
                see_food[i, k] = 0.0
        if occ:     # 몸을 먼저 다 놓아야 물건이 가려지는지 알 수 있다
            for oy in range(-reach, reach + 1):
                yy = (cy + oy) % gh
                for ox in range(-reach, reach + 1):
                    c = yy * gw + (cx + ox) % gw
                    for p in range(a_start[c], a_start[c + 1]):
                        j = a_items[p]
                        if j == i:
                            continue
                        if hm_by[j] == i + 1:     # 내가 안은 아기: 앞 가운데 한 칸에만 맺히고 아무것도 안 가린다
                            _occ_body(obs, i, depth, nsec, 0.0, 0.0, np.float32(1.0), half, fov, fovea, False)
                            continue
                        ddx = _wdiff(x[j] - xi, w)
                        ddy = _wdiff(y[j] - yi, hgt)
                        d2 = ddx * ddx + ddy * ddy
                        if d2 > vr2:
                            continue
                        ok, lo, hi_a, cc = _span(ddx, ddy, math.sqrt(d2), a_rad, hi, half, vrange)
                        if ok:
                            _occ_body(obs, i, depth, nsec, lo, hi_a, cc, half, fov, fovea, True)
        for oy in range(-reach, reach + 1):
            yy = (cy + oy) % gh
            for ox in range(-reach, reach + 1):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(f_start[c], f_start[c + 1]):
                    j = f_items[p]
                    if not f_alive[j] or f_holder[j] == i:
                        continue    # 자기가 든 물건은 보지도 냄새 맡지도 않는다(곁 개체에게는 보인다)
                    ddx = _wdiff(fx[j] - xi, w)
                    ddy = _wdiff(fy[j] - yi, hgt)
                    d2 = ddx * ddx + ddy * ddy
                    h = f_holder[j]
                    tool = f_kind[j] == KIND_STONE or f_kind[j] == KIND_STICK      # 도구(돌 · 막대기): 냄새가 없고 시야 값이 먹이(±1)와 다르다
                    if h >= 0:
                        # 남이 든 알은 시야에서만 든 개체 머리 앞(몸 반지름 + 알 반지름)에 있는 것으로 본다.
                        # 든 개체가 이쪽을 보면 알이 앞에 보이고, 등을 돌리면 몸 뒤에 가려진다. 냄새는 저장된 자리 그대로
                        if d2 <= vr2 and not tool:
                            smell += 1.0 / (1.0 + d2 / sl2)
                        reach_h = a_rad + f_rad
                        ddx = _wdiff(x[h] + math.cos(heading[h]) * reach_h - xi, w)
                        ddy = _wdiff(y[h] + math.sin(heading[h]) * reach_h - yi, hgt)
                        d2 = ddx * ddx + ddy * ddy
                        if d2 > vr2:
                            continue
                    else:
                        if d2 > vr2:
                            continue
                        if not tool:
                            smell += 1.0 / (1.0 + d2 / sl2)
                    fv = np.float32(1.0)
                    if f_kind[j] == KIND_B:
                        fv = np.float32(-1.0)
                    elif f_kind[j] == KIND_STONE:
                        fv = np.float32(0.5)
                    elif f_kind[j] == KIND_STICK:
                        fv = np.float32(-0.5)
                    elif f_kind[j] == KIND_HERB:
                        fv = np.float32(-0.25)
                    if not occ:
                        _see(obs, i, 0, nsec, ddx, ddy, math.sqrt(d2), f_rad, hi, fov, vrange, fv, fovea)
                    eat_it = edible_on and not tool and not (f_kind[j] == KIND_BUSH and f_energy[j] <= 0.0)
                    if occ or eat_it:
                        ok, lo, hi_a, cc = _span(ddx, ddy, math.sqrt(d2), f_rad, hi, half, vrange)
                        if ok:
                            _put_thing(obs, see_food, i, depth, bin2sec, nsec, lo, hi_a, cc, fv, eat_it, half, fov, fovea, occ)
                if occ:
                    continue
                for p in range(a_start[c], a_start[c + 1]):
                    j = a_items[p]
                    if j == i:
                        continue
                    ddx = _wdiff(x[j] - xi, w)
                    ddy = _wdiff(y[j] - yi, hgt)
                    d2 = ddx * ddx + ddy * ddy
                    if d2 > vr2:
                        continue
                    _see(obs, i, 1, nsec, ddx, ddy, math.sqrt(d2), a_rad, hi, fov, vrange, np.float32(1.0), fovea)
        if taste and learn_off[i] == 0:      # 평생 배움 끔 개체는 맛 기억 · 보고 배운 것을 뇌가 못 읽는다(값은 그대로 낸다)
            # 맛 블록: 먹이 시야 칸을 그 모양(부호)의 기억으로 물들인다. 잡음 전 부호로 모양을 읽는다.
            # 꺼져 있으면 위에서 0으로 비운 그대로 둔다
            m_pos = taste_m[i, 0]
            m_neg = taste_m[i, 1]
            for sec in range(min(nsec, N_TASTE_VIS)):     # 물든 시야 칸을 넘어 기억 값 칸에 쓰지 않는다
                v = obs[i, sec]
                if v > 0.0:
                    obs[i, t0 + TASTE_VIS + sec] = v * m_pos
                elif v < 0.0:
                    obs[i, t0 + TASTE_VIS + sec] = -v * m_neg
            obs[i, t0 + TASTE_VAL + 0] = m_pos
            obs[i, t0 + TASTE_VAL + 1] = m_neg
        if noise > 0.0:
            for k in range(base):
                obs[i, k] += noise * normal(seed, S_NOISE, i * 64 + k, step)
        ch = math.cos(hi)
        sh = math.sin(hi)
        vmax = fp[P_VMAX]
        e = energy[i] / fp[P_E_REPRO]
        if e > 2.0:
            e = 2.0
        if e_noise > 0.0:
            # 제 에너지 감각의 잡음(자르지 않고 더한다). 꺼져 있으면 난수도 안 부른다. 에너지 자체는 안 건드린다
            e += e_noise * normal(seed, S_ENERGY_NOISE, i, step)
        obs[i, base + 0] = e
        obs[i, base + 1] = age[i] / ip[Q_MAX_AGE]
        obs[i, base + 2] = (vx[i] * ch + vy[i] * sh) / vmax
        obs[i, base + 3] = (-vx[i] * sh + vy[i] * ch) / vmax
        obs[i, base + 4] = touch[i]
        obs[i, base + 5] = ate[i]
        obs[i, base + 6] = math.tanh(smell * fp[P_SMELL_GAIN])
        obs[i, base + 7] = 1.0


@njit(cache=True)
def sense(step, s, fp, ip):
    _sense_par(step, fp, ip, s.alive, s.x, s.y, s.heading, s.vx, s.vy, s.energy, s.age, s.touch,
               s.ate, s.obs, s.fx, s.fy, s.f_alive, s.f_kind, s.f_holder, s.a_start, s.a_items, s.f_start, s.f_items,
               s.taste_m, s.f_energy, s.hm_by, s.see_food, s.learn_off)


# ---- 뇌 ----
@njit(cache=True, parallel=True)
def _think_par(alive, n_hidden, obs, h, hnew, act, Win, Wrec, bh, Wout, bout):
    n = alive.shape[0]
    n_in = obs.shape[1]
    n_out = act.shape[1]
    for i in prange(n):
        if not alive[i]:
            continue
        nh = n_hidden[i]
        for k in range(nh):
            hnew[i, k] = bh[i, k]
        for j in range(n_in):
            xj = obs[i, j]
            if xj != 0.0:
                for k in range(nh):
                    hnew[i, k] += Win[i, j, k] * xj
        for j in range(nh):
            hj = h[i, j]
            for k in range(nh):
                hnew[i, k] += Wrec[i, j, k] * hj
        for k in range(nh):
            h[i, k] = math.tanh(hnew[i, k])
        for o in range(n_out):
            acc = bout[i, o]
            for k in range(nh):
                acc += Wout[i, o, k] * h[i, k]
            act[i, o] = math.tanh(acc)


@njit(cache=True)
def write_ext2(alive, obs, col, a, b):
    """살아 있는 개체의 입력 두 칸(col, col+1)에 같은 값 a, b를 쓴다(계절 sin·cos 같은 세계 공통 감각)."""
    for i in range(alive.shape[0]):
        if alive[i]:
            obs[i, col] = a
            obs[i, col + 1] = b


@njit(cache=True)
def write_held2(alive, a_held2, f_kind, obs, col):
    """둘째 손 감각(몸 입력 빈칸 BIN_HELD2): write_held와 같은 값 규칙 — 먹이 1 · 돌 0.5 · 막대기 −0.5 · 빈손 0."""
    for i in range(alive.shape[0]):
        if alive[i]:
            v = 0.0
            j = a_held2[i]
            if j >= 0:
                v = 1.0
                if f_kind[j] == KIND_STONE:
                    v = 0.5
                elif f_kind[j] == KIND_STICK:
                    v = -0.5
            obs[i, col] = v


@njit(cache=True)
def write_held(alive, a_held, f_kind, obs, col):
    """살아 있는 개체의 입력 칸 col에 손 감각을 쓴다: 먹이를 들고 있으면 1, 돌이면 0.5, 막대기면 −0.5, 빈손이면 0."""
    for i in range(alive.shape[0]):
        if alive[i]:
            v = 0.0
            j = a_held[i]
            if j >= 0:
                v = 1.0
                if f_kind[j] == KIND_STONE:
                    v = 0.5
                elif f_kind[j] == KIND_STICK:
                    v = -0.5
            obs[i, col] = v


@njit(cache=True)
def think(s):
    _think_par(s.alive, s.n_hidden, s.obs, s.h, s.hnew, s.act, s.Win, s.Wrec, s.bh, s.Wout, s.bout)


# ---- 움직임과 대사 ----
@njit(cache=True)
def huddle(s, fp, ip, on):
    """뭉쳐 자기: 산 개체마다 닿은(중심 거리 2 * agent_radius + 0.5 안) 다른 산 개체 수 n을 세어
    기초 대사를 줄이는 비율 huddle_cut = min(huddle_cap, 1 - (1 + n) ** -huddle_exp)를 적는다.
    개체 격자는 스텝 처음에 세운 것을 쓴다(그 뒤 move 전까지 자리가 바뀌지 않는다). on이 아니면(겨울 밖) 모두 0이다."""
    n = s.x.shape[0]
    if not on:
        for i in range(n):
            s.huddle_cut[i] = 0.0
        return
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    reach = 2.0 * fp[P_A_RAD] + 0.5
    reach2 = reach * reach
    cap = fp[P_HUDDLE_CAP]
    ex = fp[P_HUDDLE_EXP]
    for i in range(n):
        if not s.alive[i]:
            s.huddle_cut[i] = 0.0
            continue
        xi = s.x[i]
        yi = s.y[i]
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        cnt = 0
        for oy in range(-1, 2):
            yy = (cy + oy) % gh
            for ox in range(-1, 2):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(s.a_start[c], s.a_start[c + 1]):
                    j = s.a_items[p]
                    if j == i or not s.alive[j]:
                        continue
                    ddx = _wdiff(s.x[j] - xi, w)
                    ddy = _wdiff(s.y[j] - yi, hgt)
                    if ddx * ddx + ddy * ddy < reach2:
                        cnt += 1
        cut = 1.0 - (1.0 + cnt) ** (-ex)
        if cut > cap:
            cut = cap
        s.huddle_cut[i] = cut


@njit(cache=True)
def walk_mult(s, i):
    """걷기 빠르기 곱 m(body_walk_gain). 꺼져 있으면 1.0. move와 after_move(닦인 길 환급)가 같은 값을 쓴다."""
    gain = s.body_p[BP_WALK_GAIN]
    if gain <= 0.0:
        return 1.0
    u = float(s.act[i, int(s.body_p[BP_WALK_COL])])
    if u != u:
        return 1.0
    return 1.0 + gain * min(max(u, -1.0), 1.0)


@njit(cache=True)
def move(s, fp, ip, basal_mult=1.0):
    n = s.x.shape[0]
    w = fp[P_W]
    hgt = fp[P_H]
    vmax = fp[P_VMAX]
    keep = 1.0 - fp[P_DRAG]
    h_max = ip[Q_H_MAX]
    n_io = s.obs.shape[1] + s.act.shape[1]
    syn_max = h_max * h_max + h_max * n_io
    juv = ip[Q_JUV] != 0
    juv_steps = ip[Q_JUV_STEPS]
    follow = fp[P_JUV_FOLLOW]
    follow_r = fp[P_JUV_FOLLOW_R]
    adult_age = s.hum_p[HU_ADULT_AGE]
    walk_exp = s.hum_p[HU_WALK_EXP]
    walk_on = walk_exp > 0.0 and walk_exp != 1.0      # 꺼짐(0 또는 1) = 옛 식 그대로
    for i in range(n):
        if not s.alive[i]:
            continue
        # 미숙기 속도 상한: move는 age를 올리기 전이라 age가 곧 a
        vm = vmax
        if juv and s.age[i] < juv_steps:
            vm = vmax * juv_ramp(s.age[i], fp[P_JUV_MOVE_FLOOR], juv_steps)
        vm = vm * s.hm_spd[i]       # 인간 재료: 속도 상한 곱(꺼져 있으면 1.0이라 값이 안 바뀐다)
        thrust = float(s.act[i, ACT_THRUST])
        turn = float(s.act[i, ACT_TURN])
        hd = s.heading[i] + turn * fp[P_MAX_TURN]
        hd = hd - 6.283185307179586 * math.floor(hd / 6.283185307179586)
        s.heading[i] = hd
        frc = s.hm_frc[i]
        if walk_on and frc > 0.0:
            frc = frc ** walk_exp      # 걷는 빠르기는 힘 · 몸 크기에 약하게만 따른다(hum_walk_exp · 치기 피해는 그대로 정비례)
        f = thrust * fp[P_THRUST] * frc     # 인간 재료: 힘 곱
        if thrust < 0.0:
            f *= fp[P_BACK]
        m = walk_mult(s, i)
        f *= m
        vx = (s.vx[i] + f * math.cos(hd)) * keep
        vy = (s.vy[i] + f * math.sin(hd)) * keep
        # 따름 반응(셋째 판 F1): 미숙기 새끼가 부모에게서 juv_follow_r보다 멀면 부모 쪽으로 끈다.
        # par_slot은 앞 스텝 juv_pass가 채운 것이라 그사이 칸이 다른 개체로 바뀌었을 수 있어 id로 다시 확인한다.
        c_follow = 0.0
        if follow > 0.0 and juv and s.age[i] < juv_steps:
            q = s.par_slot[i]
            if q >= 0 and s.alive[q] and s.ids[q] == s.parent[i]:
                ddx = _wdiff(s.x[q] - s.x[i], w)
                ddy = _wdiff(s.y[q] - s.y[i], hgt)
                dd = math.sqrt(ddx * ddx + ddy * ddy)
                if dd > follow_r:
                    vx += follow * vm * ddx / dd
                    vy += follow * vm * ddy / dd
                    c_follow = fp[P_THRUST_COST] * follow   # 끌림도 이동이다: 추력 follow를 낸 것처럼 매긴다
        sp = math.sqrt(vx * vx + vy * vy)
        cap = vm
        if m != 1.0:
            cap = vm * (min(m, 1.0) if c_follow > 0.0 else m)     # 따름 끌림은 m의 값을 안 내므로 상한을 올리지 않는다
        if sp > cap:
            vx *= cap / sp
            vy *= cap / sp
        s.vx[i] = vx
        s.vy[i] = vy
        s.x[i] = _wrap(s.x[i] + vx, w)
        s.y[i] = _wrap(s.y[i] + vy, hgt)
        # 비용은 명령한 출력에 매긴다(환급 없음)
        nh = s.n_hidden[i]
        c_move = fp[P_THRUST_COST] * abs(thrust) + fp[P_TURN_COST] * abs(turn)
        if thrust < 0.0:
            c_move += fp[P_THRUST_COST] * abs(thrust) * (fp[P_BACK_COST] - 1.0)
        if m != 1.0:      # 추력 몫만 × m²(돌기는 그대로) · 공짜 속도 없음
            c_thr = fp[P_THRUST_COST] * abs(thrust) * (fp[P_BACK_COST] if thrust < 0.0 else 1.0)
            c_move += c_thr * (m * m - 1.0)
        mult = 1.0
        if s.a_held[i] >= 0:
            if is_tool(s.f_kind[s.a_held[i]]):
                mult = 1.0 + (fp[P_CARRY_COST] - 1.0) * s.tool_p[TP_LOAD]     # 도구: 짐 몸무게 몫만큼만 더 든다(먹이를 들 때의 통째가 아니다)
            else:
                mult = fp[P_CARRY_COST]      # 들고 있으면 이동·회전이 더 든다. 든 물건의 자리는 carry가 맞춘다
        elif s.hm_hold[i] > 0:
            mult = 1.0 + (fp[P_CARRY_COST] - 1.0) * s.hum_p[HU_INFANT_LOAD]      # 인간 재료 안김: 든 아기의 몸 크기 몫만큼 더 든다
        if s.a_held2[i] >= 0:
            # 둘째 손: 손마다 짐 몫의 초과분(배수 − 1)을 더한다(곱하지 않는다). 먹이 알은 carry_cost_mult 통째, 도구는 tool_load 몫
            if is_tool(s.f_kind[s.a_held2[i]]):
                mult += (fp[P_CARRY_COST] - 1.0) * s.tool_p[TP_LOAD]
            else:
                mult += fp[P_CARRY_COST] - 1.0
        c_move *= mult
        c_move += c_follow
        c_move *= _hum_size(s.age[i], s.hum_p)      # 인간 재료: 이동 값은 몸 크기를 따른다(갓난이 0.06 → 어른 1 · 자람이 꺼져 있으면 1.0). age는 아직 안 올렸다
        c_brain = fp[P_BRAIN] * nh / h_max + fp[P_SYN] * (nh * nh + nh * n_io - s.syn_off[i]) / syn_max    # 잘린 시냅스는 유지비를 안 낸다(syn_off는 가지치기가 꺼져 있으면 0)
        if fp[P_BRAIN_ACT] > 0.0:
            a = 0.0
            for k in range(nh):
                a += abs(s.h[i, k])
            c_brain += fp[P_BRAIN_ACT] * a / h_max
        basal = fp[P_BASAL] * basal_mult * (1.0 - s.huddle_cut[i]) * s.hm_met[i]    # 인간 재료: 기초 대사 곱
        c_brain = c_brain * s.hm_brn[i]                                              # 인간 재료: 뇌 값 곱
        s.energy[i] -= basal + c_brain + c_move
        s.ledger[L_BASAL] += basal
        s.ledger[L_BRAIN] += c_brain
        s.ledger[L_MOVE] += c_move
        # 뇌 몫 재기(저장 안 함 · 늘 센다): 어른 / 미숙 × 기초 / 뇌. 나이는 아직 안 올렸다
        if s.age[i] >= adult_age:
            s.hm_tot[HT_BASAL_AD] += basal
            s.hm_tot[HT_BRAIN_AD] += c_brain
        else:
            s.hm_tot[HT_BASAL_JUV] += basal
            s.hm_tot[HT_BRAIN_JUV] += c_brain
        s.age[i] += 1


@njit(cache=True)
def mark_bite_stun(alive, touch, stun, on):
    """스텝 머리(collide가 닿음을 지우기 전): 지난 스텝에 공격을 맞은 개체를 적는다. 꺼져 있으면 모두 0."""
    for i in range(stun.shape[0]):
        stun[i] = 1 if (on and alive[i] and touch[i] >= TOUCH_HIT) else 0


@njit(cache=True, parallel=True)
def _collide_find(fp, ip, alive, x, y, dispx, dispy, touch, a_start, a_items, mass):
    n = x.shape[0]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    rad = fp[P_A_RAD]
    dmin = 2.0 * rad
    dmin2 = dmin * dmin
    max_push = fp[P_PUSH]
    for i in prange(n):
        dispx[i] = 0.0
        dispy[i] = 0.0
        touch[i] = 0.0
        if not alive[i]:
            continue
        xi = x[i]
        yi = y[i]
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        px = 0.0
        py = 0.0
        hit = False
        for oy in range(-1, 2):
            yy = (cy + oy) % gh
            for ox in range(-1, 2):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(a_start[c], a_start[c + 1]):
                    j = a_items[p]
                    if j == i:
                        continue
                    ddx = _wdiff(x[j] - xi, w)
                    ddy = _wdiff(y[j] - yi, hgt)
                    d2 = ddx * ddx + ddy * ddy
                    if d2 >= dmin2:
                        continue
                    hit = True
                    d = math.sqrt(d2)
                    pen = mass[j] / (mass[i] + mass[j]) * (dmin - d)     # 내가 밀리는 몫(몸무게가 같으면 꼭 0.5)
                    if d > 1e-9:
                        px -= ddx / d * pen
                        py -= ddy / d * pen
                    elif i < j:
                        px -= pen
                    else:
                        px += pen
        if hit:
            m = math.sqrt(px * px + py * py)
            if m > max_push:
                px *= max_push / m
                py *= max_push / m
            dispx[i] = px
            dispy[i] = py
            touch[i] = 1.0


@njit(cache=True)
def collide(s, fp, ip):
    """겹친 원을 위치만 밀어낸다. 속도·에너지는 건드리지 않는다. collide_mass면 겹친 거리를 상대의 몸무게 몫만큼 내가 물러난다(상한 collide_max_push는 그대로)."""
    n = s.x.shape[0]
    mass = np.ones(n, dtype=np.float64)
    if fp[P_COLLIDE_MASS] != 0.0:
        for i in range(n):
            mass[i] = _hum_size(s.age[i], s.hum_p)      # 어른 = 1(hum_m0 = 갓난 3.4 kg ÷ 어른 60 kg). 자람이 꺼져 있으면 모두 1
    _collide_find(fp, ip, s.alive, s.x, s.y, s.dispx, s.dispy, s.touch, s.a_start, s.a_items, mass)
    for i in range(n):
        if s.touch[i] > 0.0:
            s.x[i] = _wrap(s.x[i] + s.dispx[i], fp[P_W])
            s.y[i] = _wrap(s.y[i] + s.dispy[i], fp[P_H])


# ---- 들기 ----
@njit(cache=True)
def carry(step, s, fp, ip):
    """들고 내려놓기. collide 뒤, eat 앞에 부르는 순차 커널이다.
    먼저 든 물건을 모두 든 개체의 자리로 옮긴다. 이어 step % n 칸부터 산 개체를 돌며(늘 낮은 칸이 먼저 들지 않게)
    들기 출력이 0보다 크고 빈손이면 닿는 거리 안의 들지 않은 물건(들판 알·내려놓은 알·사체) 가운데 가장 가까운 것을 들고,
    0 이하이고 들고 있으면 그 자리에 내려놓는다. 자는 개체는 든 채로 둔다(자는 동안 출력이 0이 되어도 놓지 않는다).
    들판 알을 들려면 저장 칸에 자리가 있어야 한다(store_room). 에너지는 옮기지 않는다.
    먹이 격자는 스텝 처음에 세운 것을 쓴다(든 물건 말고는 먹이가 움직이지 않는다). 기본 크기 세계에서는 하는 일이 없다."""
    if s.act.shape[1] <= ACT_CARRY:
        return
    n = s.x.shape[0]
    hu = s.hum_p
    cinf = hu[HU_ON] != 0.0 and hu[HU_CARRY_ON] != 0.0      # 인간 재료 안김: 아기도 손에 든다
    throw = s.tool_p[TP_THROW] != 0.0
    for i in range(n):
        j = s.a_held[i]
        if j >= 0:
            s.fx[j] = s.x[i]
            s.fy[j] = s.y[i]
        if throw:
            s.thr[i, 0] = -1        # 이번 스텝의 던지기 표시를 비운다(둘째 손 표시도 carry2 앞에서 같이)
            s.thr[i, 1] = -1
    if cinf:
        _infant_follow(s, hu, step, ip[Q_SEED])
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    r = fp[P_A_RAD] + fp[P_F_RAD]
    r2 = r * r
    field_cap = ip[Q_FIELD_CAP]
    start = step % n
    for q in range(n):
        i = start + q
        if i >= n:
            i -= n
        if not s.alive[i] or s.asleep[i] > 0.0:
            continue
        if s.act[i, ACT_CARRY] <= 0.0:
            j = s.a_held[i]
            if j >= 0:
                s.f_holder[j] = -1
                s.a_held[i] = -1
                if throw and is_tool(s.f_kind[j]) and s.act[i, ACT_ATTACK] > 0.0 and s.energy[i] > 0.0:
                    s.thr[i, 0] = j     # 던지기: 도구를 놓는 스텝에 치기 출력이 0보다 크면 날아간다(tool.throw_pass가 처리)
            if cinf and s.hm_hold[i] > 0:
                q = s.hm_hold[i] - 1
                if not _grasp_holds(s, q, hu, step, ip[Q_SEED]):     # 손 쥐기 반사: 갓난이는 놓여도 붙어 있을 수 있다
                    if s.hm_by[q] == i + 1:
                        s.hm_by[q] = 0
                    s.hm_hold[i] = 0
            continue
        if s.a_held[i] >= 0:
            continue
        if cinf and s.hm_hold[i] > 0:
            continue                # 한 손이라 아기를 들면 먹이를 못 든다
        if s.gr_hold[i] > 0:
            continue                # 첫째 손이 누군가를 붙잡고 있다
        xi = s.x[i]
        yi = s.y[i]
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        best = -1
        bd = r2
        for oy in range(-1, 2):
            yy = (cy + oy) % gh
            for ox in range(-1, 2):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(s.f_start[c], s.f_start[c + 1]):
                    j = s.f_items[p]
                    if not s.f_alive[j] or s.f_holder[j] >= 0 or s.f_kind[j] == KIND_BUSH:
                        continue    # 덤불은 들 수 없다
                    ddx = _wdiff(s.fx[j] - xi, w)
                    ddy = _wdiff(s.fy[j] - yi, hgt)
                    d2 = ddx * ddx + ddy * ddy
                    if d2 <= bd and (best < 0 or d2 < bd):
                        best = j
                        bd = d2
        mode = s.aim_p[AP_MODE]
        if mode != AIM_OFF:
            item, baby = _aim_carry(s, i, fp, ip, hu, cinf, r2)
            if mode == AIM_ON:
                if baby >= 0:
                    _hold_infant(s, i, baby)
                    continue
                best = item
        if cinf and mode != AIM_ON:
            if _try_hold_infant(s, i, fp, ip, hu, bd if best >= 0 else -1.0):
                continue
        if best < 0:
            continue
        if is_field(s, best):
            # 들판 알은 들면 저장 칸 물건이 된다. 자리가 없으면 들지 않는다(store_room은 들지 않은 들판 아닌 것만 치운다)
            if not store_room(s, field_cap):
                continue
            s.counters[C_NFIELD] -= 1
            s.f_dropped[best] = 1
        s.a_held[i] = best
        s.f_holder[best] = i
        s.counters[C_CARRIES] += 1


@njit(cache=True)
def carry2(step, s, fp, ip):
    """둘째 손(hand2_enabled): carry 바로 뒤에 부른다. 쥐기 명령은 몸 출력의 빈칸(act[TP_H2_COL]) — 값 > 0이면 쥐고(빈손이고 닿는 거리 안에 물건이 있으면)
    ≤ 0이면 놓는다(첫째 손과 같은 규칙. 자는 개체는 든 채로). 물건만 든다(아기는 첫째 손만 — 한 손에 아기, 다른 손에 돌이 된다).
    첫째 손이 이미 든 물건(f_holder ≥ 0)은 못 집으므로 두 손이 같은 물건을 집지 않는다. f_holder는 든 개체 칸 그대로(어느 손인지는 a_held2로 안다)."""
    n = s.x.shape[0]
    col = int(s.tool_p[TP_H2_COL])
    throw = s.tool_p[TP_THROW] != 0.0
    for i in range(n):
        j = s.a_held2[i]
        if j >= 0:
            s.fx[j] = s.x[i]
            s.fy[j] = s.y[i]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    r = fp[P_A_RAD] + fp[P_F_RAD]
    r2 = r * r
    field_cap = ip[Q_FIELD_CAP]
    start = step % n
    for q in range(n):
        i = start + q
        if i >= n:
            i -= n
        if not s.alive[i] or s.asleep[i] > 0.0:
            continue
        if s.act[i, col] <= 0.0:
            j = s.a_held2[i]
            if j >= 0:
                s.f_holder[j] = -1
                s.a_held2[i] = -1
                if throw and is_tool(s.f_kind[j]) and s.act[i, ACT_ATTACK] > 0.0 and s.energy[i] > 0.0:
                    s.thr[i, 1] = j
            continue
        if s.a_held2[i] >= 0:
            continue
        xi = s.x[i]
        yi = s.y[i]
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        best = -1
        bd = r2
        for oy in range(-1, 2):
            yy = (cy + oy) % gh
            for ox in range(-1, 2):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(s.f_start[c], s.f_start[c + 1]):
                    j = s.f_items[p]
                    if not s.f_alive[j] or s.f_holder[j] >= 0 or s.f_kind[j] == KIND_BUSH:
                        continue
                    ddx = _wdiff(s.fx[j] - xi, w)
                    ddy = _wdiff(s.fy[j] - yi, hgt)
                    d2 = ddx * ddx + ddy * ddy
                    if d2 <= bd and (best < 0 or d2 < bd):
                        best = j
                        bd = d2
        if s.aim_p[AP_MODE] != AIM_OFF:
            n_r, near, near_front, front, _, _ = aim_item(s, i, w, hgt, gw, gh, inv_cell, r2)
            aim_count(s.aim_tot, AIM_ITEM, n_r, near, near_front, front, False)
            if s.aim_p[AP_MODE] == AIM_ON:
                best = front
        if best < 0:
            continue
        if is_field(s, best):
            if not store_room(s, field_cap):
                continue
            s.counters[C_NFIELD] -= 1
            s.f_dropped[best] = 1
        s.a_held2[i] = best
        s.f_holder[best] = i
        s.counters[C_CARRIES] += 1


# ---- 먹기 ----
@njit(cache=True)
def _taste_takes(s, i, rej, e_max):
    """나쁜 맛 기억(rej: 0 ~ 1)이 있는 먹이를 그래도 무는가: 턱 힘이 오른 문턱을 넘거나, 반사가 설 만큼 배고프다."""
    bp = s.body_p
    theta = bp[BP_TASTE_THETA]
    if s.musc_a[i, M_JAW] >= theta + rej * (1.0 - theta):
        return True
    ref = bp[BP_TASTE_REF] * (1.0 - rej)
    return ref > 0.0 and not s.asleep[i] > 0.0 and s.act[i, int(bp[BP_JAW_OUT])] >= 0.0 and s.energy[i] < ref * e_max * s.hm_cap[i]


@njit(cache=True)
def eat(step, s, fp, ip):
    n = s.x.shape[0]
    kinds = ip[Q_KINDS] != 0
    good = 0
    if kinds:
        good = good_kind(ip[Q_KIND_SEED], step + ip[Q_KIND_STEP0], ip[Q_KIND_PERIOD])
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    r = fp[P_A_RAD] + fp[P_F_RAD]
    r2 = r * r
    e_max = fp[P_E_MAX]
    field_cap = ip[Q_FIELD_CAP]
    taste = ip[Q_TASTE_IN0] >= 0
    rate0 = fp[P_TASTE_RATE]
    rate = rate0
    gene = taste and ip[Q_TASTE_GENE] != 0
    cost = fp[P_TASTE_COST]
    soc = taste and ip[Q_SOC] != 0
    soc_rate0 = fp[P_SOC_RATE]
    soc_cost = fp[P_SOC_COST]
    keep = 1.0 - fp[P_TASTE_DECAY]
    juv = ip[Q_JUV] != 0
    juv_steps = ip[Q_JUV_STEPS]
    juv_count = ip[Q_JUV_COUNT] != 0
    kp = _poison_slot(step, ip)
    bp = s.body_p
    body_on = bp[BP_ON] != 0.0
    jaw_gate = body_on and bp[BP_JAW] != 0.0
    t_jaw = bp[BP_TASTE_JAW] if (jaw_gate and taste) else 0.0
    t_nolike = bp[BP_TASTE_NOLIKE]
    juv_solid = s.hum_p[HU_JUV_SOLID] != 0.0       # 미숙기 효율을 사체 · 고기에도(hum_juv_solid)
    hum_env = s.hum_p[HU_NUT_ON] != 0.0 or s.hum_p[HU_DIS_ON] != 0.0       # 인간 재료 환경: 영양소 · 상한 먹이 갈고리를 쓰는가(꺼져 있으면 아래 호출이 없다)
    hum_after = float(ip[Q_SPOIL_AFTER])
    for i in range(n):
        s.ate[i] = 0.0
        s.ate_bad[i] = 0.0
        s.meal_o[i] = 0.0       # 이번 스텝의 끼니 기록(보고 배우기용). 죽은 칸·배불러 건너뛰는 개체도 비운다
        if not s.alive[i]:
            continue
        # 미숙기: eat는 move가 age를 올린 뒤라 a = age - 1이 move 시점 나이. 들판 알 효율 m, 독 배수 pm
        m = 1.0
        pm = 1.0
        if juv:
            a_juv = s.age[i] - 1
            if a_juv < juv_steps:
                m = juv_ramp(a_juv, fp[P_JUV_EAT_FLOOR], juv_steps)
                pm = fp[P_JUV_POISON_MULT]
        if taste:
            # 잊기: 배부른 개체도 스텝마다 기억이 0 쪽으로 줄어든다
            s.taste_m[i, 0] *= keep
            s.taste_m[i, 1] *= keep
            if gene:
                # 실제 배움 속도 = clamp(taste_rate + taste_g, 0, 1). 빨리 배우는 만큼 스텝마다 값을 치른다(뇌의 값)
                rate = rate0 + s.taste_g[i]
                if rate < 0.0:
                    rate = 0.0
                elif rate > 1.0:
                    rate = 1.0
                c_learn = cost * rate * s.hm_brn[i]            # 인간 재료: 뇌 값 곱(배움도 뇌의 값)
                s.energy[i] -= c_learn
                s.ledger[L_BRAIN] += c_learn
                s.hm_tot[HT_BRAIN_AD if s.age[i] >= s.hum_p[HU_ADULT_AGE] else HT_BRAIN_JUV] += c_learn     # 뇌 몫 재기(저장 안 함)
            if soc:
                # 보고 배우는 속도의 값: 실제 속도 clamp(soc_rate + soc_g, 0, 1)에 비례해 스텝마다 치른다(뇌의 값).
                # 배불러 아래에서 continue하는 개체도 낸다. inert 모드도 낸다(비용은 watch_meals에 두지 않는다)
                rate_s = soc_rate0 + s.soc_g[i]
                if rate_s < 0.0:
                    rate_s = 0.0
                elif rate_s > 1.0:
                    rate_s = 1.0
                c_soc = soc_cost * rate_s * s.hm_brn[i]        # 인간 재료: 뇌 값 곱
                s.energy[i] -= c_soc
                s.ledger[L_BRAIN] += c_soc
                s.hm_tot[HT_BRAIN_AD if s.age[i] >= s.hum_p[HU_ADULT_AGE] else HT_BRAIN_JUV] += c_soc       # 뇌 몫 재기(저장 안 함)
        if jaw_gate and s.jaw_ok[i] == 0:
            continue        # 몸 2.0: 턱 문이 닫혀 있으면 닿아도 못 먹는다(삼킬 수 없다)
        if s.bite_stun[i] != 0:
            continue        # hit_stops_eat: 맞은 다음 스텝
        if s.energy[i] >= e_max * s.hm_cap[i]:      # 인간 재료: 저장 상한 곱(꺼져 있으면 1.0이라 값이 안 바뀐다)
            continue
        xi = s.x[i]
        yi = s.y[i]
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        full = False
        for oy in range(-1, 2):
            if full:
                break
            yy = (cy + oy) % gh
            for ox in range(-1, 2):
                if full:
                    break
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(s.f_start[c], s.f_start[c + 1]):
                    j = s.f_items[p]
                    if not s.f_alive[j] or s.f_holder[j] >= 0 or s.f_kind[j] == KIND_BUSH or is_tool(s.f_kind[j]):
                        continue    # 든 물건은 먹지 않는다(먹으려면 내려놓는다). 덤불은 통째로 먹지 않는다(bush_eat가 뜯는다). 도구는 먹이가 아니다
                    ddx = _wdiff(s.fx[j] - xi, w)
                    ddy = _wdiff(s.fy[j] - yi, hgt)
                    if ddx * ddx + ddy * ddy > r2:
                        continue
                    if t_jaw > 0.0 and s.learn_off[i] == 0 and (ip[Q_TASTE_FIELD] == 0 or s.f_kind[j] == KIND_A or s.f_kind[j] == KIND_B):
                        rej = t_jaw * -float(s.taste_m[i, 1 if (s.f_kind[j] == KIND_B or s.f_kind[j] == KIND_HERB) else 0])
                        if rej > 0.0 and not _taste_takes(s, i, min(rej, 1.0), e_max):
                            continue        # 조건 맛 혐오: 입 앞의 이것은 안 문다(다른 먹이는 이어서 본다)
                    _drop_food_slot(s, j, field_cap)
                    s.counters[C_EATEN] += 1
                    fk = s.f_kind[j]
                    poison = kinds and not always_edible(fk) and fk != good
                    if s.n_meal[i] < FIRST_MEALS and poison:
                        s.n_poison10[i] += 1
                    s.n_meal[i] += 1
                    if poison:
                        s.n_poison[i] += 1
                    if taste and (ip[Q_TASTE_FIELD] == 0 or fk == KIND_A or fk == KIND_B):    # taste_field_only: A · B 들판 먹이만
                        # 먹은 순간: 보인 모양의 칸이 결과(독 -1, 아니면 +1) 쪽으로 움직인다
                        mc = 1 if (fk == KIND_B or fk == KIND_HERB) else 0
                        o = -1.0 if poison else 1.0
                        if fk == KIND_HERB:
                            o = -s.hum_p[HU_HERB_BITTER]        # 약초의 쓴맛: 이미 있는 맛 길(음의 칸)로만 전해진다
                        s.taste_m[i, mc] += rate * (o - s.taste_m[i, mc])
                        if juv_count and s.age[i] <= juv_steps:
                            _note_know(s, i, kp, 1, fp)     # 앎 도우미: 미숙기 새끼의 자기 끼니(읽기 전용 계수)
                        if soc and fk != KIND_HERB:
                            # 끼니 기록: 독 우선, 아니면 마지막 좋은 알(독 분기의 continue보다 앞에서 적는다)
                            if poison:
                                s.meal_k[i] = mc
                                s.meal_o[i] = -1.0
                            elif s.meal_o[i] != -1.0:
                                s.meal_k[i] = mc
                                s.meal_o[i] = 1.0
                    if poison:
                        # 독: 먹이의 에너지는 사라지고 먹은 쪽도 에너지를 잃는다
                        # (미숙기 새끼는 독 배수 pm만큼 더 잃는다. 어른·꺼짐은 pm = 1.0이라 비트가 같다)
                        s.energy[i] -= fp[P_POISON] * pm
                        s.ledger[L_LOST] += s.f_energy[j] + fp[P_POISON] * pm
                        s.counters[C_POISONED] += 1
                        s.ate[i] = 1.0
                        s.ate_bad[i] = t_nolike
                        if body_on:
                            s.hurt[i] = 1.0     # 독의 아픔(다음 스텝 body_sense가 통증으로 읽는다)
                        continue
                    # 들판 알은 미숙기 효율 m을 곱해 얻고 못 얻은 몫은 L_LOST로 간다(장부). 사체·고기는 효율 1
                    gain = s.f_energy[j]
                    if juv_solid or not always_edible(fk):
                        gain = s.f_energy[j] * m
                    s.energy[i] += gain
                    s.eaten[i] += gain
                    s.ledger[L_LOST] += s.f_energy[j] - gain
                    if fk == KIND_HERB:
                        # 약초의 물리 · 화학: 앓는 중이면 남은 앓음이 줄고, 건강하면 작은 해(에너지 손실 · 장부 L_LOST). 행동 규칙은 없다
                        if s.hm_sick[i] > 0.0:
                            s.hm_sick[i] = np.float32(s.hm_sick[i] * (1.0 - s.hum_p[HU_HERB_EFFECT]))
                            s.hm_dn[DN_HERB_ILL] += 1.0
                        else:
                            hh = s.hum_p[HU_HERB_HARM]
                            s.energy[i] -= hh
                            s.ledger[L_LOST] += hh
                            s.hm_dn[DN_HERB_WELL] += 1.0
                    if hum_env:
                        # 인간 재료 환경: 영양소 저장고가 차고 상한 먹이면 확률로 앓는다(저장 칸에 바로 쌓는다 — 곱 칸은 다음 스텝 머리에서 다시 센다)
                        rs = fp[P_SPOIL_RATE] * fp[P_MEAT_SPOIL] if fk == KIND_MEAT else fp[P_SPOIL_RATE]
                        _hum_eat_hook(step, ip[Q_SEED], s.hum_p, i, s.ids[i], fk, gain, float(step - s.f_born[j]) - hum_after, rs,
                                      s.hm_nut, s.hm_sick, s.hm_imm, s.hm_dn)
                    if fk == KIND_PILE:
                        # 더미를 먹은 양의 측정(뇌에는 주지 않는다): 주인 꼬리표가 먹었나, 남이 먹었나
                        if s.f_otag[j] == s.ids[i]:
                            s.pile_tot[PT_OWNER_ATE] += gain
                        else:
                            s.pile_tot[PT_OTHER_ATE] += gain
                    s.ate[i] = 1.0
                    if s.energy[i] >= e_max * s.hm_cap[i]:
                        full = True
                        break


# ---- 보고 배우기 ----
@njit(cache=True)
def watch_meals(step, s, fp, ip):
    """이번 스텝에 끼니를 먹은 개체(meal_o != 0)를 반지름 안의 이웃이 보고 맛 기억을 움직인다(사회 학습).

    순차 전용: prange 금지, 상태 묶음 s를 거쳐 쓴다. 적용 순서 = 시연자 j의 칸 번호 오름차순
    (같은 관찰자의 한 칸을 여러 시연자가 차례로 갱신하는 지수평활은 비가환이라 순서가 값을 가른다).
    먹은 j 자신의 기억은 여기서 안 바뀐다(자기 끼니는 eat의 개인 학습). id < 2^32를 가정한다(눈가림 쌍 키).
    모드: outcome = 시연자의 (모양, 결과)대로, what = 결과를 늘 +1로(무엇을 먹었나만), inert = 기억을 안 바꾼다(보기만),
    blind = 결과·속도·때는 outcome과 같되 갱신할 모양 칸을 동전으로(정보량만 0). 보기 계수기는 모든 모드에서 같다.

    부모의 보여 주기(ip[Q_TEACH]): 시연자 j가 어른(age > juv_steps)이고 관찰자 i가 미숙기(age <= juv_steps)인 쌍에서
    자격이 있으면(kin·costonly·drift = j가 i의 부모, knower = 부모이고 j가 그 스텝 독 모양을 앎, any = 모두)
    실제 속도 = clamp(soc_rate + soc_g[i] + boost, 0, 1), boost = teach_gain × clamp(show_g[j], 0, 1)
    (costonly·drift는 boost 0; 갱신식은 그대로). boost가 붙은 관찰마다 n_taught(시연자가 아는 쪽이면 n_taught_knower도).
    teach_cost_when == "meal"이면 자격 있는 관찰이 하나라도 있었던 시연자 j가 그 스텝 한 번
    teach_cost × clamp(show_g[j], 0, 1)을 energy에서 빼 L_BRAIN·GT_TEACH_COST에 더한다(drift 제외, boost 0이어도 자격이 있으면).
    미숙기 관찰자는 앎 도우미 _note_know로 know_age·know_src를, 부모 끼니를 보면 n_seen_par(독이면 n_seen_par_poison)를 센다
    (juv_enabled나 juv_measure일 때; 세계 동작을 안 바꾸는 읽기 전용 계수).
    """
    n = s.x.shape[0]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    rad = fp[P_SOC_RADIUS]
    rad2 = rad * rad
    rate0 = fp[P_SOC_RATE]
    mode = ip[Q_SOC_MODE]
    juv_count = ip[Q_JUV_COUNT] != 0
    juv_steps = ip[Q_JUV_STEPS]
    teach = ip[Q_TEACH] != 0
    tmode = ip[Q_TEACH_MODE]
    meal_cost = teach and ip[Q_TEACH_WHEN] == WHEN_MEAL and tmode != TEACH_DRIFT
    kp = _poison_slot(step, ip)
    for j in range(n):
        if not s.alive[j] or s.meal_o[j] == 0.0:
            continue
        xj = s.x[j]
        yj = s.y[j]
        cx = int(xj * inv_cell)
        cy = int(yj * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        o_j = s.meal_o[j]
        mc_j = s.meal_k[j]
        j_adult = s.age[j] > juv_steps
        j_knows = False
        if teach and j_adult:
            j_knows = _knows_now(s, j, kp, fp)
        served = False
        for oy in range(-1, 2):
            # 격자가 3칸보다 좁으면 같은 칸을 두 번 훑지 않게 겹치는 쪽을 건너뛴다
            if (oy == 1 and gh <= 2) or (oy == -1 and gh == 1):
                continue
            yy = (cy + oy) % gh
            for ox in range(-1, 2):
                if (ox == 1 and gw <= 2) or (ox == -1 and gw == 1):
                    continue
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for p in range(s.a_start[c], s.a_start[c + 1]):
                    i = s.a_items[p]
                    if i == j or not s.alive[i]:
                        continue
                    ddx = _wdiff(s.x[i] - xj, w)
                    ddy = _wdiff(s.y[i] - yj, hgt)
                    if ddx * ddx + ddy * ddy > rad2:
                        continue
                    s.n_seen[i] += 1
                    if o_j < 0.0:
                        s.n_seen_poison[i] += 1
                    kc = _kin_class(s, i, j)
                    if kc != 0:
                        s.n_seen_kin[i] += 1
                    s.seen_age_sum[i] += s.age[j]
                    i_juv = juv_count and s.age[i] <= juv_steps
                    if i_juv and kc == 1:
                        s.n_seen_par[i] += 1
                        if o_j < 0.0:
                            s.n_seen_par_poison[i] += 1
                    # 보여 주기 자격과 boost(시연자 어른, 관찰자 미숙기)
                    boost = 0.0
                    if teach and j_adult and s.age[i] <= juv_steps:
                        if tmode == TEACH_ANY:
                            elig = True
                        elif tmode == TEACH_KNOWER:
                            elig = kc == 1 and j_knows
                        else:
                            elig = kc == 1
                        if elig:
                            served = True
                            if tmode != TEACH_COSTONLY and tmode != TEACH_DRIFT:
                                g = s.show_g[j]
                                if g < 0.0:
                                    g = 0.0
                                elif g > 1.0:
                                    g = 1.0
                                boost = fp[P_TEACH_GAIN] * g
                    if mode == SOC_INERT:
                        continue        # inert: 기억을 안 바꾼다
                    rate = rate0 + s.soc_g[i] + boost
                    if rate < 0.0:
                        rate = 0.0
                    elif rate > 1.0:
                        rate = 1.0
                    o = o_j
                    if mode == SOC_WHAT:
                        o = 1.0
                    mc = mc_j
                    if mode == SOC_BLIND:
                        # 눈가림: 같은 관찰·같은 결과·같은 속도, 모양 칸만 (스텝, 관찰자·시연자 쌍)의 동전으로
                        mc = int(u01(ip[Q_SEED], S_SOC_BLIND, step, soc_pair_key(s.ids[i], s.ids[j])) * 2.0)
                    s.taste_m[i, mc] += rate * (o - s.taste_m[i, mc])
                    if boost > 0.0:
                        s.n_taught[i] += 1
                        if j_knows:
                            s.n_taught_knower[i] += 1
                    if i_juv:
                        # 앎 도우미: 부모 끼니 2, 그 밖의 친족 3, 남 4
                        src = 4
                        if kc == 1:
                            src = 2
                        elif kc == 2:
                            src = 3
                        _note_know(s, i, kp, src, fp)
        if meal_cost and served and s.show_g[j] > 0.0:
            g = s.show_g[j]
            if g > 1.0:
                g = 1.0
            cost = fp[P_TEACH_COST] * g
            s.energy[j] -= cost
            s.ledger[L_BRAIN] += cost
            row = s.tag[j]
            if row < 0:
                row = 0
            elif row > TAG_ROWS - 1:
                row = TAG_ROWS - 1
            s.grad_tab[row, GT_TEACH_COST] += cost


@njit(cache=True, inline="always")
def _kin_class(s, i, j):
    """i가 본 j의 친족 분류: 0 남, 1 j가 i의 부모, 2 그 밖의 친족(i가 j의 부모, 같은 부모 >= 0)."""
    if s.parent[i] == s.ids[j]:
        return 1
    if s.parent[j] == s.ids[i] or (s.parent[i] >= 0 and s.parent[i] == s.parent[j]):
        return 2
    return 0


@njit(cache=True, inline="always")
def _norm_row(tag):
    """규범 계수표의 행: 태그 0~3은 그 행, 그 밖(음수 포함)은 TAG_ROWS_NORM − 1(4)에 접는다."""
    if tag < 0:
        return TAG_ROWS_NORM - 1
    if tag > TAG_ROWS_NORM - 1:
        return TAG_ROWS_NORM - 1
    return tag


@njit(cache=True)
def _norm_close_episode(s, i):
    """i의 표시 에피소드 하나를 닫아 센다: MARK_EPIS[종류], 이 에피소드 안에 벌 받았으면(mark_pun) MARK_EPIS_PUN[종류].
    종류 = (마지막) 피해자 값: 0 가로채기(id ≥ 0), 1 피해자 없음(sig·잡음, −1), 2 미지(−2).
    mark_pun 2(체크포인트에서 이어 읽을 때 이미 표시돼 있던 에피소드: 저장 전의 벌 여부를 모른다)는 피해자와 상관없이
    종류 2로 닫고 벌 칸에는 안 센다(표시당 집행 확률은 종류 0·1만 쓴다).
    닫는 곳은 셋이고 한 에피소드는 한 곳에서만 닫힌다: 만료 스텝의 norm_account, 만료 스텝에 다시 붙는 _attach_mark,
    표시된 채 죽을 때 process_deaths."""
    row = _norm_row(s.tag[i])
    v = s.mark_vid[i]
    kind = 0
    if s.mark_pun[i] == 2 or (v < 0 and v != -1):
        kind = 2
    elif v == -1:
        kind = 1
    s.norm_tab[row, NT_MARK_EPIS0 + kind] += 1.0
    if s.mark_pun[i] == 1:
        s.norm_tab[row, NT_MARK_EPIS_PUN0 + kind] += 1.0


@njit(cache=True)
def _norm_death_hook(step, s, i, ip):
    """죽는 개체: 아직 표시돼 있으면(경과 ≤ τ) 그 에피소드를 닫는다(만료 스텝 경과 τ + 1은 norm_account가 이미 셌다).
    먹은 양(eaten)과 끝난 생 하나를 태그 행에 더한다(개체 스텝당 순수입용)."""
    mt = s.mark_t[i]
    if mt >= 0 and step - mt <= ip[Q_NORM_TAU]:
        _norm_close_episode(s, i)
    row = _norm_row(s.tag[i])
    s.norm_tab[row, NT_EATEN_DEAD] += s.eaten[i]
    s.norm_tab[row, NT_LIVES_DONE] += 1.0


@njit(cache=True, inline="always")
def _note_know(s, i, kp, src, fp):
    """새끼 i가 독 모양(칸 kp)을 처음 "안" 때만 그 나이와 출처(src)를 적는다(한 번만; 읽기 전용 계수)."""
    if kp >= 0 and s.know_age[i] < 0 and s.taste_m[i, kp] <= -fp[P_JUV_KNOW_THETA]:
        s.know_age[i] = s.age[i]
        s.know_src[i] = src


@njit(cache=True, inline="always")
def _poison_slot(step, ip):
    """이 스텝에 독인 모양의 맛 기억 칸(= 1 - good_kind). 먹이 종류가 꺼진 세계는 -1(독 칸이 없다)."""
    if ip[Q_KINDS] == 0:
        return -1
    return 1 - good_kind(ip[Q_KIND_SEED], step + ip[Q_KIND_STEP0], ip[Q_KIND_PERIOD])


@njit(cache=True, inline="always")
def _knows(s, i, kp, fp):
    """새끼 i가 독 모양(칸 kp)을 "아는가": 기억이 -juv_know_theta 아래. 한 번 안 새끼(know_age >= 0)는 계속 안다(누적)."""
    if kp < 0:
        return False
    return s.know_age[i] >= 0 or s.taste_m[i, kp] <= -fp[P_JUV_KNOW_THETA]


@njit(cache=True, inline="always")
def _knows_now(s, j, kp, fp):
    """시연자 j(어른)가 그 스텝 독 모양(칸 kp)을 "아는가": 그 스텝 기억만 본다(누적 know_age는 안 봄)."""
    if kp < 0:
        return False
    return s.taste_m[j, kp] <= -fp[P_JUV_KNOW_THETA]


@njit(cache=True)
def juv_pass(step, s, fp, ip):
    """미숙기 새끼의 곁 머무름 계수기와 졸업표(읽기 전용 측정: 세계 동작을 안 바꾼다).

    순차 전용, prange 금지. 격자를 안 쓰고 산 개체를 선형으로 훑는다(칸 경계 0.5 안쪽 이웃을 놓치지 않고
    s.a_start·s.a_items를 안 건드린다). O(J×N). eat 뒤에 부른다: 나이는 move가 이미 올린 값이다.
    기록 조건 = 부모가 있고 태어난 스텝부터 계수기를 쭉 센 새끼(juv_alive_steps == age)만 졸업표에 든다.
    """
    n = s.x.shape[0]
    steps = ip[Q_JUV_STEPS]
    w = fp[P_W]
    hgt = fp[P_H]
    r2 = fp[P_SOC_RADIUS] * fp[P_SOC_RADIUS]
    kp = _poison_slot(step, ip)
    for i in range(n):
        s.par_slot[i] = -1
    for i in range(n):
        if not s.alive[i] or s.age[i] > steps:
            continue
        s.juv_alive_steps[i] += 1
        p = s.parent[i]
        q = -1
        near = False
        n_adult = 0
        for j in range(n):
            if j == i or not s.alive[j]:
                continue
            ddx = _wdiff(s.x[j] - s.x[i], w)
            ddy = _wdiff(s.y[j] - s.y[i], hgt)
            close = ddx * ddx + ddy * ddy <= r2
            if p >= 0 and s.ids[j] == p:
                q = j
                if close:
                    near = True
            elif close and s.age[j] > steps:
                n_adult += 1
        s.par_slot[i] = q
        if q >= 0:
            s.par_alive_steps[i] += 1
            if near:
                s.par_near_steps[i] += 1
        s.adult_near_sum[i] += n_adult
        if p < 0 or s.juv_alive_steps[i] != s.age[i]:
            continue
        row = s.tag[i]
        if row < 0:
            row = 0
        elif row > TAG_ROWS - 1:
            row = TAG_ROWS - 1
        a = s.age[i]
        if a == steps // 4 or a == steps // 2:
            if kp >= 0:
                if a == steps // 4:
                    c_n, c_m, c_k = GT_N1, GT_M1, GT_K1
                else:
                    c_n, c_m, c_k = GT_N2, GT_M2, GT_K2
                s.grad_tab[row, c_n] += 1.0
                s.grad_tab[row, c_m] += -s.taste_m[i, kp]
                if _knows(s, i, kp, fp):
                    s.grad_tab[row, c_k] += 1.0
        if a == steps:
            tab = s.grad_tab
            tab[row, GT_GRAD] += 1.0
            if kp >= 0:
                tab[row, GT_M3] += -s.taste_m[i, kp]
                if _knows(s, i, kp, fp):
                    tab[row, GT_K3] += 1.0
            src = s.know_src[i]
            if src >= 1 and src <= 4:
                tab[row, GT_SRC1 + src - 1] += 1.0
            tab[row, GT_PAR_NEAR] += s.par_near_steps[i]
            tab[row, GT_PAR_ALIVE] += s.par_alive_steps[i]
            tab[row, GT_ADULT_NEAR] += s.adult_near_sum[i]
            tab[row, GT_ALIVE_STEPS] += s.juv_alive_steps[i]
            tab[row, GT_SEEN] += s.n_seen[i]
            tab[row, GT_SEEN_PAR] += s.n_seen_par[i]
            tab[row, GT_SEEN_PAR_POISON] += s.n_seen_par_poison[i]
            tab[row, GT_TAUGHT] += s.n_taught[i]
            tab[row, GT_TAUGHT_KNOWER] += s.n_taught_knower[i]
            tab[row, GT_MEALS] += s.n_meal[i]
            tab[row, GT_POISON_MEALS] += s.n_poison[i]
            tab[row, GT_E_GRAD] += s.energy[i]


@njit(cache=True)
def teach_pass(step, s, fp, ip):
    """보여 주기 비용(teach_cost_when == "near"): 어른 시연자가 곁의 미숙기 새끼 때문에 스텝당 한 번 내는 비용.

    순차 전용, prange 금지. 격자를 안 쓴다(juv_pass가 채운 par_slot과 선형 탐색). juv_pass 뒤에 부른다.
    - kin·costonly·drift·knower: 어른 p가 자기 미숙기 새끼 i(par_slot[i] == p)가 soc_radius 안일 때 표시
      (knower는 p가 독 모양을 알 때만). any: 곁(soc_radius 안)의 미숙기 새끼마다 그 곁의 어른 모두를 표시.
    - 표시된 어른 q(칸 번호 오름차순)가 drift가 아니고 show_g[q] > 0이면 c = teach_cost × clamp(show_g[q], 0, 1)을
      energy에서 빼 L_BRAIN에 더한다(새 에너지원 없음) + 태그별 GT_TEACH_COST. 새끼가 몇이든 어른 한 번.
    - 미숙기(age <= juv_steps) 개체는 시연자가 아니다.
    """
    n = s.x.shape[0]
    steps = ip[Q_JUV_STEPS]
    mode = ip[Q_TEACH_MODE]
    w = fp[P_W]
    hgt = fp[P_H]
    r2 = fp[P_SOC_RADIUS] * fp[P_SOC_RADIUS]
    kp = _poison_slot(step, ip)
    for q in range(n):
        s.tflag[q] = 0
    for i in range(n):
        if not s.alive[i] or s.age[i] > steps:
            continue
        if mode == TEACH_ANY:
            for j in range(n):
                if j == i or not s.alive[j] or s.age[j] <= steps:
                    continue
                ddx = _wdiff(s.x[j] - s.x[i], w)
                ddy = _wdiff(s.y[j] - s.y[i], hgt)
                if ddx * ddx + ddy * ddy <= r2:
                    s.tflag[j] = 1
        else:
            q = s.par_slot[i]
            if q < 0 or not s.alive[q] or s.age[q] <= steps:
                continue
            if mode == TEACH_KNOWER and not _knows_now(s, q, kp, fp):
                continue
            ddx = _wdiff(s.x[q] - s.x[i], w)
            ddy = _wdiff(s.y[q] - s.y[i], hgt)
            if ddx * ddx + ddy * ddy <= r2:
                s.tflag[q] = 1
    if mode == TEACH_DRIFT:
        return
    for q in range(n):
        if s.tflag[q] != 1 or s.show_g[q] <= 0.0:
            continue
        g = s.show_g[q]
        if g > 1.0:
            g = 1.0
        c = fp[P_TEACH_COST] * g
        s.energy[q] -= c
        s.ledger[L_BRAIN] += c
        row = s.tag[q]
        if row < 0:
            row = 0
        elif row > TAG_ROWS - 1:
            row = TAG_ROWS - 1
        s.grad_tab[row, GT_TEACH_COST] += c


@njit(cache=True)
def feed_pass(step, s, fp, ip):
    """먹이 대주기(돌봄 대조): 어른 p가 닿는 거리(2 x agent_radius + 0.5) 안의 자기 미숙기 새끼 가운데
    가장 가까운 하나에게 스텝당 feed_rate x clamp(feed_g[p], 0, 1)을 건넨다.

    순차 전용, prange 금지. 격자를 안 쓴다(juv_pass가 채운 par_slot과 선형 탐색). juv_pass 뒤에 부른다.
    stages.give와 같은 식: 받는 쪽은 (1 - give_loss) 배, 손실은 L_LOST(새 에너지원 없음), 주는 쪽 에너지가
    give_min_energy 이하이면 못 준다(그 위에서는 주고 나서 아래로 내려갈 수 있다). 받는 쪽 e_max 상한은 없다.
    가장 가까운 새끼가 같은 거리면 칸 번호가 낮은 쪽. 어른은 칸 번호 오름차순으로 건넨다. 태그별 GT_FEED_GIVEN.
    teach·soc 장치와 무관하게 동작한다(juv_enabled만 요구).
    """
    n = s.x.shape[0]
    steps = ip[Q_JUV_STEPS]
    w = fp[P_W]
    hgt = fp[P_H]
    reach = 2.0 * fp[P_A_RAD] + 0.5
    reach2 = reach * reach
    for q in range(n):
        s.jscr_i[q] = -1
        s.jscr_d[q] = 1e30
    for i in range(n):
        if not s.alive[i] or s.age[i] > steps:
            continue
        q = s.par_slot[i]
        if q < 0 or not s.alive[q] or s.age[q] <= steps or s.feed_g[q] <= 0.0:
            continue
        ddx = _wdiff(s.x[q] - s.x[i], w)
        ddy = _wdiff(s.y[q] - s.y[i], hgt)
        d2 = ddx * ddx + ddy * ddy
        if d2 <= reach2 and d2 < s.jscr_d[q]:
            s.jscr_d[q] = d2
            s.jscr_i[q] = i
    for q in range(n):
        i = s.jscr_i[q]
        if i < 0 or s.energy[q] <= fp[P_FEED_MIN]:
            continue
        g = s.feed_g[q]
        if g > 1.0:
            g = 1.0
        amt = fp[P_FEED_RATE] * g
        got = amt * (1.0 - fp[P_FEED_LOSS])
        s.energy[q] -= amt
        s.energy[i] += got
        s.ledger[L_LOST] += amt - got
        row = s.tag[q]
        if row < 0:
            row = 0
        elif row > TAG_ROWS - 1:
            row = TAG_ROWS - 1
        s.grad_tab[row, GT_FEED_GIVEN] += amt


# ---- 유전체 ----
@njit(cache=True)
def _reset_body(s, j, aid, parent, gen, tag, step, px, py, hd, e):
    s.alive[j] = True
    s.ids[j] = aid
    s.parent[j] = parent
    s.gen[j] = gen
    s.tag[j] = tag
    s.birth_step[j] = step
    s.x[j] = px
    s.y[j] = py
    s.vx[j] = 0.0
    s.vy[j] = 0.0
    s.heading[j] = hd
    s.energy[j] = e
    s.age[j] = 0
    s.n_off[j] = 0
    s.eaten[j] = 0.0
    s.touch[j] = 0.0
    s.ate[j] = 0.0
    s.ate_bad[j] = 0.0
    for k in range(s.h.shape[1]):
        s.h[j, k] = 0.0
    # 평생 상태는 물려받지 않는다
    for k in range(4):
        s.horm[j, k] = 0.0
    s.mod[j] = 0.0
    s.exp_r[j] = 0.0
    s.e_prev[j] = e
    s.fatigue[j] = 0.0
    s.asleep[j] = 0.0
    s.last_proto[j] = 0
    s.sig[j, 0] = 0.0
    s.sig[j, 1] = 0.0
    for k in range(s.epost.shape[1]):
        s.epost[j, k] = 0.0
        s.epre_h[j, k] = 0.0
    for a in range(s.epre_in.shape[1]):
        s.epre_in[j, a] = 0.0
        for k in range(s.Hin.shape[2]):
            s.Hin[j, a, k] = 0.0
    for a in range(s.Hrec.shape[1]):
        for k in range(s.Hrec.shape[2]):
            s.Hrec[j, a, k] = 0.0
    for a in range(s.proto.shape[1]):
        for k in range(s.proto.shape[2]):
            s.proto[j, a, k] = 0.0
        for k in range(s.link.shape[2]):
            s.link[j, a, k] = 0.0
    for a in range(s.elig_in.shape[1]):
        for k in range(s.elig_in.shape[2]):
            s.elig_in[j, a, k] = 0.0
    for a in range(s.elig_rec.shape[1]):
        for k in range(s.elig_rec.shape[2]):
            s.elig_rec[j, a, k] = 0.0
    s.a_held[j] = -1
    s.a_held2[j] = -1
    s.taste_m[j, 0] = 0.0
    s.taste_m[j, 1] = 0.0
    s.taste_g[j] = 0.0
    s.n_meal[j] = 0
    s.n_poison[j] = 0
    s.n_poison10[j] = 0
    s.soc_g[j] = 0.0
    s.show_g[j] = 0.0
    s.feed_g[j] = 0.0
    s.meal_k[j] = 0
    s.meal_o[j] = 0.0
    s.n_seen[j] = 0
    s.n_seen_poison[j] = 0
    s.n_seen_kin[j] = 0
    s.seen_age_sum[j] = 0
    # 부모의 학습 보조 투자 계수(저장 안 함): 앎은 -1("아직 모름"), 부모 칸도 -1(없음), 나머지는 0
    s.know_age[j] = -1
    s.know_src[j] = 0
    s.n_seen_par[j] = 0
    s.n_seen_par_poison[j] = 0
    s.n_taught[j] = 0
    s.n_taught_knower[j] = 0
    s.par_near_steps[j] = 0
    s.par_alive_steps[j] = 0
    s.juv_alive_steps[j] = 0
    s.adult_near_sum[j] = 0
    s.par_slot[j] = -1
    s.jscr_i[j] = 0
    s.jscr_d[j] = 0.0
    s.tflag[j] = 0
    # 규범: 표시·벌·삼가기 기억은 물려받지 않는다(norm_mem_inherit는 과제 19). 피해자는 −2(미지)
    s.mark_t[j] = -1
    s.pun_t[j] = -1
    s.mem[j] = 0.0
    s.loot[j] = 0.0
    s.loot_t[j] = -1
    s.mark_vslot[j] = -2
    s.mark_vid[j] = -2
    s.mark_pun[j] = 0
    s.pun_role[j] = -1
    # 몸 2.0: 평생 상태는 물려받지 않는다(반사 유전자는 random_genome·copy_genome이 채운다). 꺼진 세계에서도 0이라 해시가 같다
    for m in range(9):
        s.musc_a[j, m] = 0.0
        s.musc_f[j, m] = 0.0
    for m in range(5):
        s.nm[j, m] = 0.0
    for m in range(2):
        s.temp_ref[j, m] = 0.0
        s.bal[j, m] = 0.0
        s.since[j, m] = 0.0
    s.pain[j] = 0.0
    s.hurt[j] = 0.0
    s.da_avg[j] = 0.0
    s.jaw_ok[j] = 1
    # 인간 재료: 신호 칸은 물려받지 않는다(0), 곱 칸은 1(꺼진 세계에서도 같은 값이라 해시가 같다)
    s.hm_musc[j] = 0.0
    s.hm_wound[j] = 0.0
    s.hm_T[j] = 0.0
    s.hm_prl[j] = 0.0
    s.hm_sick[j] = 0.0
    s.hm_suck[j] = 0.0
    s.hm_birth[j] = 0.0
    s.hm_inf[j] = 0.0
    s.hm_win[j] = 0.0
    for q in range(8):
        s.hm_imprint[j, q] = 0.0
    for q in range(10):
        s.hm_out[j, q] = 0.0
    for q in range(3):
        s.hm_sns[j, q] = 0.0
    s.hm_imm[j] = 0.0
    s.hm_nut[j, 0] = 0.0
    s.hm_nut[j, 1] = 0.0
    s.hm_soc[j] = 0.0
    s.hw_near[j] = 0.0
    s.hm_scar[j] = 0.0
    s.hm_met[j] = 1.0
    s.hm_spd[j] = 1.0
    s.hm_frc[j] = 1.0
    s.hm_brn[j] = 1.0
    # 인간 재료 번식: 상태 칸은 물려받지 않는다(태아 칸을 잡는 잉태 · 출산이 이 뒤에 채운다)
    s.hm_gest[j] = 0
    s.hm_mom[j] = -1
    s.hm_link[j] = 0
    s.hm_mc[j] = 0
    s.hm_lact[j] = 0
    s.hm_lsuck[j] = 0
    s.hm_hold[j] = 0
    s.hm_by[j] = 0
    s.gr_hold[j] = 0
    s.gr_by[j] = 0
    for m in range(4):
        s.hm_gp[j, m] = -1
    s.hm_F[j] = 0.0
    s.hm_cap[j] = 1.0
    # 몸 쪽 감각 다섯: 평생 상태와 서명 유전자를 비운다(서명은 copy_genome이 부모 것을 베끼고, 처음 무리 · 재주입은 body_inherit가 새로 뽑는다)
    for m in range(s.sig_g.shape[1]):
        s.sig_g[j, m] = 0.0
        s.bsig[j, m] = 0.0
    s.sig_ng[j] = 0.0
    for m in range(s.see_slot.shape[1]):
        s.see_slot[j, m] = -1
        s.see_c[j, m] = 0.0
        for c in range(s.see_sig.shape[2]):
            s.see_sig[j, m, c] = 0.0
        for c in range(s.see_face.shape[2]):
            s.see_face[j, m, c] = 0.0
    for m in range(s.face.shape[1]):
        s.face[j, m] = 0.0
    s.lost[j] = 0.0
    for m in range(3):
        s.hit_hold[j, m] = 0.0
    for m in range(s.hit_in.shape[1]):
        s.hit_in[j, m] = 0.0
        s.touch_in[j, m] = 0.0
    for m in range(4):
        s.ctc_bear[j, m] = 0.0
    s.pain_new[j, 0] = 0.0
    s.pain_new[j, 1] = 0.0
    s.e_last[j] = 0.0
    s.held_last[j] = 0.0
    for m in range(3):
        s.own[j, m] = 0.0
    s.hit_tr[j] = 0.0
    s.say_prev[j] = 0.0
    s.hit_t[j] = -1
    s.hit_amt[j] = 0.0
    s.hit_dx[j] = 0.0
    s.hit_dy[j] = 0.0
    s.egg_t[j] = 0          # 알 단속: 새 칸은 알이 아니다(알로 바꾸는 것은 스텝 끝 egg.egg_tick)
    for m in range(s.egg_sig.shape[1]):
        s.egg_sig[j, m] = 0.0
    # 뇌 2.0: 평생 상태와 유전자 줄을 비운다(앞 개체의 것이 안 남게. 부모가 있으면 copy_genome이 유전자를 채우고, 없으면 brain2_inherit가 새 개체 기본값을 넣는다).
    # 꺼진 세계에서는 한 칸짜리 0이라 아무 일도 안 일어난다
    for m in range(s.b2.shape[1]):
        s.b2[j, m] = 0.0
    for m in range(s.b2g.shape[1]):
        s.b2g[j, m] = 0.0
    # 유성생식 · 성선택 · 중립 표지: 성 · 아비 · 자취 · 맞은 기록 · 유전자를 비운다(부모가 있으면 copy_genome · _child가, 새 개체면 add_random_agent가 채운다). 꺼진 세계에서도 기본값이라 해시가 같다
    s.sex[j] = 0
    s.father[j] = -1
    s.father_age[j] = 0
    s.n_sire[j] = 0
    s.orn[j] = 0.0
    s.pref_orn[j] = 0.0
    s.pref_voice[j] = 0.0
    s.voice_tr[j] = 0.0
    s.hit_step[j] = -1
    for m in range(s.neu.shape[1]):
        s.neu[j, m] = 0.0
    s.counters[C_NALIVE] += 1


@njit(cache=True)
def random_genome(s, j, aid, fp, ip):
    seed = ip[Q_SEED]
    n_in = s.Win.shape[1]
    hm = s.Win.shape[2]
    n_out = s.Wout.shape[1]
    q = 0
    for a in range(n_in):
        for k in range(hm):
            s.Win[j, a, k] = fp[P_INIT_WIN] * normal(seed, S_INIT_GENOME, aid, q)
            q += 1
    for a in range(hm):
        for k in range(hm):
            s.Wrec[j, a, k] = fp[P_INIT_WREC] * normal(seed, S_INIT_GENOME, aid, q)
            q += 1
    for o in range(n_out):
        for k in range(hm):
            s.Wout[j, o, k] = fp[P_INIT_WOUT] * normal(seed, S_INIT_GENOME, aid, q)
            q += 1
    for k in range(hm):
        s.bh[j, k] = 0.0
    for o in range(n_out):
        s.bout[j, o] = 0.0
    s.bout[j, ACT_THRUST] = fp[P_BIAS_THRUST]
    s.bout[j, ACT_REPRO] = fp[P_BIAS_REPRO]
    s.bout[j, ACT_GIVE] = -1.0       # 주기·쌓기·공격은 처음에는 꺼진 쪽으로 기울여 둔다
    s.bout[j, ACT_ATTACK] = -1.0
    s.bout[j, ACT_DEPOSIT] = -1.0
    if n_out > ACT_CARRY:            # 기본 크기(9칸)에서는 쓰지 않는다: numba는 범위를 검사하지 않아 다음 개체를 덮는다
        s.bout[j, ACT_CARRY] = -1.0
    h2 = int(s.tool_p[TP_H2_COL])
    if h2 >= 0 and h2 < n_out:
        s.bout[j, h2] = -1.0         # 둘째 손의 쥐기 명령도 처음에는 놓은 쪽으로 기울여 둔다(첫째 손과 같다)
    gc = int(s.aim_p[AP_GRAB_COL])
    if gc >= 0 and gc < n_out:
        s.bout[j, gc] = -1.0         # 붙잡기 명령도 놓은 쪽에서 출발
    s.n_hidden[j] = ip[Q_H_INIT]
    s.sigma[j] = fp[P_SIGMA_INIT]
    for c in range(3):
        s.color[j, c] = u01(seed, S_INIT_GENOME, aid, q)
        q += 1
    # 몸 2.0 유전자(난수를 안 쓴다): 반사는 0, 몸이 켜져 있을 때만 처음 값과 턱 편향(늘 물고 있는 쪽에서 출발)
    bp = s.body_p
    for g in range(5):
        for c in range(6):
            s.reflex[j, g, c] = 0.0
    if bp[BP_ON] != 0.0:
        for g in range(5):
            for c in range(6):
                s.reflex[j, g, c] = bp[BP_REFLEX0 + g * 6 + c]
        s.bout[j, int(bp[BP_JAW_OUT])] = bp[BP_JAW_BIAS]
    # 서명 유전자: 0으로 둔다(처음 값은 출생 뒤 body_inherit가 뽑는다 — 스위치가 켜져 있을 때만)
    for c in range(s.sig_g.shape[1]):
        s.sig_g[j, c] = 0.0
        s.bsig[j, c] = 0.0
    s.sig_ng[j] = 0.0
    # 2단계 유전자. 타고난 보상: 먹으면 좋고, 에너지가 늘면 좋고, 새 연결이 생기면 조금 좋다
    for f in range(N_REWARD):
        s.rw[j, f] = 0.1 * normal(seed, S_INIT_GENOME, aid, q)
        q += 1
    s.rw[j, 0] += 1.0
    s.rw[j, 1] += 0.5
    s.rw[j, 3] += 0.2
    s.rw[j, 4] += 0.5
    s.rw[j, 5] -= 0.2
    s.rw[j, 6] += 0.2
    s.eta[j] = fp[P_ETA_INIT]
    for k in range(hm):
        s.alpha[j, k] = fp[P_ALPHA_INIT] * normal(seed, S_INIT_GENOME, aid, q)
        q += 1
    if fp[P_FEED_G_INIT] > 0.0:
        s.feed_g[j] = fp[P_FEED_G_INIT]      # 새끼 먹이기 유전자의 처음 값(난수를 안 쓴다 · 0이면 아무것도 안 한다)


@njit(cache=True)
def mut_age_mult(fp, ip, age):
    """새 변이 모형(mut_model = 1)의 어미(무성 부모) 쪽 변이율 배율 = mut_base_m × (1 + mut_age_slope × max(0, 나이 − repro_min_age) ÷ repro_min_age).
    mut_model = 0이면 1(옛 코드 길 그대로). 옛 유전체의 칸 확률 μ에는 그대로, 변이 표준편차에는 sqrt(이 값)을 곱한다(변이율이 r배 = 분산이 r배).
    뜨거운 자리는 뇌 2.0 유전자에만 있다(옛 유전체는 칸이 뉴런 수에 따라 움직여 고정 자리가 없다). 아비 쪽 배율은 유성생식이 합쳐진 뒤 같은 식에 mut_base_f · mut_age_slope_f로 낸다."""
    if fp[P_MUT_MODEL] == 0.0:
        return 1.0
    rmin = float(ip[Q_REPRO_MIN_AGE])
    if rmin < 1.0:
        rmin = 1.0
    f = (float(age) - rmin) / rmin
    if f < 0.0:
        f = 0.0
    return fp[P_MUT_BASE_M] * (1.0 + fp[P_MUT_AGE_M] * f)


@njit(cache=True)
def mut_age_mult_f(fp, ip, age):
    """아비 쪽 변이율 배율 = mut_base_f × (1 + mut_age_slope_f × max(0, 나이 − repro_min_age) ÷ repro_min_age). mut_model = 0이면 1.
    유성생식에서 아비에게서 온 칸 · 뉴런 · 낱값에만 쓴다(사람의 새 변이는 아비 쪽이 3 ~ 4배이고 아비 나이에 비례해 는다)."""
    if fp[P_MUT_MODEL] == 0.0:
        return 1.0
    rmin = float(ip[Q_REPRO_MIN_AGE])
    if rmin < 1.0:
        rmin = 1.0
    f = (float(age) - rmin) / rmin
    if f < 0.0:
        f = 0.0
    return fp[P_MUT_BASE_F] * (1.0 + fp[P_MUT_AGE_F] * f)


@njit(cache=True)
def _smut(v, seed, stream, cid, idx_old, idx_new, sigma, newm, mu, rate):
    """낱값 유전자(성선택 · 중립 표지)의 더하기 변이. 옛 식(newm 거짓): 늘 v + sigma × N(0, 1)(난수 (stream, cid, idx_old) — 옛 순서 그대로).
    새 식: 확률 mu(= mut_rate × 그 값을 준 부모의 배율)로만 일어나고 크기는 라플라스 척도 sigma ÷ sqrt(2 · mut_rate)
    (배율 1일 때 세대당 변이 분산이 옛 식과 같은 sigma²). 난수는 (stream, cid, idx_new 일어남 · idx_new + 1 크기)."""
    if newm:
        if u01(seed, stream, cid, idx_new) < mu:
            return v + sigma / math.sqrt(2.0 * rate) * laplace(seed, stream, cid, idx_new + 1)
        return v
    return v + sigma * normal(seed, stream, cid, idx_old)


@njit(cache=True)
def _wmut(v, seed, cid, q, amp, newm, mu, lb):
    """옛 유전체 가중치 한 칸의 변이. 옛 식(newm가 거짓): v + amp × N(0, 1)(난수는 S_MUT_W). 새 식: 확률 mu로만 일어나고 크기는 라플라스 척도 lb(난수는 S_MUT_OLD — 옛 호출 순서를 안 건드린다)."""
    if newm:
        if u01(seed, S_MUT_OLD, cid, 2 * q) < mu:
            return v + lb * laplace(seed, S_MUT_OLD, cid, 2 * q + 1)
        return v
    return v + amp * normal(seed, S_MUT_W, cid, q)


@njit(cache=True)
def _pick(seed, cid, idx, i, f):
    """섞기에서 낱값 하나(또는 한 묶음)의 부모: 아비가 없으면(f < 0) 늘 어미 i(난수를 안 뽑는다), 있으면 반반(S_CROSS, (새끼 id, idx))."""
    if f < 0:
        return i
    if u01(seed, S_CROSS, cid, idx) < 0.5:
        return i
    return f


@njit(cache=True)
def cross_b2g(dst, mask, pa, pb, cuts, seed, cid, rate):
    """뇌 2.0 유전자 섞기: 블록 = 염색체. 블록마다 시작 부모를 반반으로 뽑고(독립 분리), 블록 안에서는 칸 경계마다 확률 rate로 부모를 바꾼다(교차).
    한 벌 유전체다(우성 · 열성 없음 — 한계: 한 칸의 값은 늘 한 부모의 것이라 가려진 대립유전자 · 이형 접합의 이점이 없다).
    mask[c] = 0이면 pa(어미) · 1이면 pb(아비)에게서 온 칸. 난수는 S_CROSS_B2: 블록 시작 (새끼 id, 블록 번호) · 교차 (새끼 id, 2^20 + 칸)."""
    for b in range(cuts.shape[0] - 1):
        c0 = cuts[b]
        c1 = cuts[b + 1]
        par = 0
        if u01(seed, S_CROSS_B2, cid, b) < 0.5:
            par = 1
        for c in range(c0, c1):
            if c > c0 and u01(seed, S_CROSS_B2, cid, (1 << 20) + c) < rate:
                par = 1 - par
            mask[c] = par
            if par == 0:
                dst[c] = pa[c]
            else:
                dst[c] = pb[c]


@njit(cache=True)
def copy_genome(s, i, j, cid, fp, ip, f=-1):
    """부모 칸 i(어미)의 유전체를 자식 칸 j로 복사하면서 변이시킨다. f ≥ 0이면 아비 칸: 복사 대신 섞는다(복사 → 섞기 → 변이).
    옛 유전체는 은닉 뉴런 단위(들어오는 가중치 Win · Wrec 열 · 바이어스 bh · 나가는 가중치 Wout 열 · alpha를 한 부모에게서 통째로,
    n_hidden이 다르면 큰 쪽이 자식 크기이고 한 부모에게만 있는 뉴런은 그 부모에게서), 낱값은 하나씩 무작위 부모, 색은 한쪽 통째.
    f < 0(무성)이면 아래 모든 읽기가 어미 줄이고 섞기용 난수를 안 뽑아 옛 결과와 비트까지 같다."""
    seed = ip[Q_SEED]
    mut = ip[Q_MUT] != 0
    n_in = s.Win.shape[1]
    hm = s.Win.shape[2]
    n_out = s.Wout.shape[1]
    nh_i = s.n_hidden[i]
    nh_p = nh_i
    srcn = np.empty(hm, dtype=np.int64)     # 뉴런마다 어느 칸에서 읽나(무성이면 모두 i)
    for k in range(hm):
        srcn[k] = i
    pm = i
    if f >= 0:
        nh_f = s.n_hidden[f]
        if fp[P_HID_INHERIT] != 0.0:
            # 한쪽 부모의 크기를 반반으로(위쪽 편향 없음 · 섞여 묽어지지도 않음). 작은 쪽을 받으면 큰 부모에게만 있던 뉴런은 값만 실려 오고 꺼져 있다
            nh_p = s.n_hidden[_pick(seed, cid, 1001, i, f)]
        elif nh_f > nh_p:
            nh_p = nh_f
        for k in range(hm):
            if k < nh_i and k < nh_f:
                srcn[k] = _pick(seed, cid, k, i, f)
            elif k < nh_f and k >= nh_i:
                srcn[k] = f
        pm = _pick(seed, cid, 1000, i, f)
    sig = float(s.sigma[pm])
    nh = nh_p
    # 새 변이 모형(mut_model = 1): 가중치 칸마다 확률 μ = mut_rate × 부모 나이 배율로만 변이하고, 크기는 라플라스 척도 b = sig ÷ sqrt(2 · mut_rate)
    # (세대당 변이 분산 μ · 2b² = 나이 배율 × sig² — 옛 "모든 칸 N(0, sig)"와 같다). 색 · eta · 맛 · 보기 · 보여 주기 · 대주기 유전자는 σ × sqrt(나이 배율)만.
    # 꺼져 있으면 mult = am = 1이라 옛 식과 비트까지 같다
    newm = fp[P_MUT_MODEL] != 0.0
    mult = mut_age_mult(fp, ip, s.age[i])
    am = math.sqrt(mult)
    mu = 0.0
    lb = 0.0
    # 아비 쪽(f ≥ 0일 때만): 아비에게서 온 뉴런 · 낱값은 아비 배율(mut_base_f · mut_age_slope_f · 아비 나이)을 쓴다. 무성이면 어미 값과 같아 옛 길 그대로
    mult_f = mult
    if f >= 0:
        mult_f = mut_age_mult_f(fp, ip, s.age[f])
    am_f = math.sqrt(mult_f)
    mu_f = 0.0
    if newm:
        mu = fp[P_MUT_RATE] * mult
        if mu > 1.0:
            mu = 1.0
        mu_f = fp[P_MUT_RATE] * mult_f
        if mu_f > 1.0:
            mu_f = 1.0
    mun = np.empty(hm)                      # 뉴런마다 변이 확률(준 부모에 따라)
    for k in range(hm):
        mun[k] = mu_f if srcn[k] == f else mu
    if mut:
        if not newm:        # 변이 크기 sigma 자체가 진화하는 길(sigma_tau)은 새 식에서 끈다(실제의 변이율 진화와 다른 장치)
            sig = sig * math.exp(fp[P_SIGMA_TAU] * normal(seed, S_MUT_GENE, cid, 0))
        if sig < fp[P_SIGMA_MIN]:
            sig = fp[P_SIGMA_MIN]
        if sig > fp[P_SIGMA_MAX]:
            sig = fp[P_SIGMA_MAX]
        if u01(seed, S_MUT_GENE, cid, 1) < fp[P_P_HIDDEN]:
            if u01(seed, S_MUT_GENE, cid, 2) < 0.5:
                nh += 1
            else:
                nh -= 1
            if nh < ip[Q_H_MIN]:
                nh = ip[Q_H_MIN]
            if nh > hm:
                nh = hm
    s.sigma[j] = sig
    s.n_hidden[j] = nh
    if newm:
        lb = sig / math.sqrt(2.0 * fp[P_MUT_RATE])      # 클램프한 sig 기준
    amp = sig if mut else 0.0
    q = 0
    for a in range(n_in):
        for k in range(hm):
            v = s.Win[srcn[k], a, k]
            if mut:
                v = _wmut(v, seed, cid, q, amp, newm, mun[k], lb)
            s.Win[j, a, k] = v
            q += 1
    for a in range(hm):
        for k in range(hm):
            v = s.Wrec[srcn[k], a, k]
            if mut:
                v = _wmut(v, seed, cid, q, amp, newm, mun[k], lb)
            s.Wrec[j, a, k] = v
            q += 1
    for o in range(n_out):
        for k in range(hm):
            v = s.Wout[srcn[k], o, k]
            if mut:
                v = _wmut(v, seed, cid, q, amp, newm, mun[k], lb)
            s.Wout[j, o, k] = v
            q += 1
    for k in range(hm):
        v = s.bh[srcn[k], k]
        if mut:
            v = _wmut(v, seed, cid, q, amp, newm, mun[k], lb)
        s.bh[j, k] = v
        q += 1
    for o in range(n_out):
        po = _pick(seed, cid, 1100 + o, i, f)
        v = s.bout[po, o]
        if mut:
            v = _wmut(v, seed, cid, q, amp, newm, mu_f if po == f else mu, lb)
        s.bout[j, o] = v
        q += 1
    pc = _pick(seed, cid, 1200, i, f)       # 색은 한쪽 부모 통째
    for c in range(3):
        v = s.color[pc, c]
        if mut:
            v += fp[P_COLOR_SIGMA] * (am_f if pc == f else am) * normal(seed, S_MUT_W, cid, q)
            if v < 0.0:
                v = 0.0
            if v > 1.0:
                v = 1.0
        s.color[j, c] = v
        q += 1
    # 2단계 유전자(뒤에 덧붙여 앞쪽 난수 번호가 바뀌지 않게 한다)
    for f2 in range(N_REWARD):
        pr = _pick(seed, cid, 1300 + f2, i, f)
        v = s.rw[pr, f2]
        if mut:
            v = _wmut(v, seed, cid, q, amp, newm, mu_f if pr == f else mu, lb)
        s.rw[j, f2] = v
        q += 1
    pe = _pick(seed, cid, 1400, i, f)
    v = float(s.eta[pe])
    if mut:
        v = v * math.exp(0.1 * (am_f if pe == f else am) * normal(seed, S_MUT_W, cid, q))
        if v > fp[P_ETA_MAX]:
            v = fp[P_ETA_MAX]
    if v < fp[P_ETA_GFLOOR]:      # 학습률 유전자의 아래 끝(0이면 옛과 같다 · 난수는 안 쓴다)
        v = fp[P_ETA_GFLOOR]
    s.eta[j] = v
    q += 1
    for k in range(hm):
        v = s.alpha[srcn[k], k]
        if mut:
            v = _wmut(v, seed, cid, q, amp, newm, mun[k], lb)
        s.alpha[j, k] = v
        q += 1
    if nh > nh_p:
        # 새로 켜진 뉴런은 처음에는 아무 데도 영향을 주지 않는다(중립)
        k = nh - 1
        for t in range(hm):
            s.Wrec[j, k, t] = 0.0
        for o in range(n_out):
            s.Wout[j, o, k] = 0.0
    # 맛 배움 속도 유전자(맨 뒤에 덧붙임, 자기 난수 용도라 앞의 흐름은 그대로). 장치가 꺼져 있으면 변이 없이 베낀다.
    # 선형 변이(0 근처가 덫이 되지 않게), 실제 속도가 [0, 1] 안에 들게 [−taste_rate, 1 − taste_rate]로 자른다
    pg = _pick(seed, cid, 1500, i, f)
    g = float(s.taste_g[pg])
    if mut and ip[Q_TASTE_GENE] != 0:
        g += fp[P_TASTE_GENE_SIGMA] * (am_f if pg == f else am) * normal(seed, S_TASTE_GENE, cid, 0)
        lo = -fp[P_TASTE_RATE]
        hi = 1.0 - fp[P_TASTE_RATE]
        if g < lo:
            g = lo
        elif g > hi:
            g = hi
    s.taste_g[j] = g
    # 보고 배우기 속도 유전자(맨 뒤, 자기 난수 용도 S_SOC_GENE라 앞의 흐름은 그대로). 꺼져 있으면 변이 없이 베낀다.
    # 실제 속도 = clamp(soc_rate + soc_g, 0, 1)이라 soc_g를 [−soc_rate, 1 − soc_rate]로 자른다
    pg2 = _pick(seed, cid, 1501, i, f)
    g2 = float(s.soc_g[pg2])
    if mut and ip[Q_SOC] != 0:
        g2 += fp[P_SOC_GENE_SIGMA] * (am_f if pg2 == f else am) * normal(seed, S_SOC_GENE, cid, 0)
        lo2 = -fp[P_SOC_RATE]
        hi2 = 1.0 - fp[P_SOC_RATE]
        if g2 < lo2:
            g2 = lo2
        elif g2 > hi2:
            g2 = hi2
    s.soc_g[j] = g2
    # 보여 주기·먹이 대주기 강도 유전자(맨 뒤, 자기 난수 용도 S_TEACH_GENE·S_FEED_GENE). 꺼져 있으면 변이 없이 베낀다.
    # 강도는 [0, 1]이라 그 안으로 자른다. 섞기에서는 낱값 유전자라 하나씩 무작위 부모
    pg3 = _pick(seed, cid, 1502, i, f)
    g3 = float(s.show_g[pg3])
    if mut and ip[Q_TEACH] != 0:
        g3 += fp[P_TEACH_GENE_SIGMA] * (am_f if pg3 == f else am) * normal(seed, S_TEACH_GENE, cid, 0)
        if g3 < 0.0:
            g3 = 0.0
        elif g3 > 1.0:
            g3 = 1.0
    s.show_g[j] = g3
    pg4 = _pick(seed, cid, 1503, i, f)
    g4 = float(s.feed_g[pg4])
    if mut and ip[Q_FEED] != 0:
        g4 += fp[P_FEED_GENE_SIGMA] * (am_f if pg4 == f else am) * normal(seed, S_FEED_GENE, cid, 0)
        if g4 < 0.0:
            g4 = 0.0
        elif g4 > 1.0:
            g4 = 1.0
    s.feed_g[j] = g4
    # 몸 2.0 반사 유전자: 변이 없이 그대로 베낀다(변이는 출생 뒤 body_inherit가 자기 난수 용도 S_BODY_GENE로). 섞기에서는 분비샘 하나(여섯 칸)가 한 묶음
    for g in range(5):
        pg = _pick(seed, cid, 1600 + g, i, f)
        for c in range(6):
            s.reflex[j, g, c] = s.reflex[pg, g, c]
    # 몸 쪽 감각 서명 유전자: 그대로 베낀다(변이 · 발생 잡음은 출생 뒤 body_inherit가). 꺼진 세계에서는 0. 섞기에서는 칸마다 무작위 부모, 발생 잡음 크기는 하나
    for c in range(s.sig_g.shape[1]):
        s.sig_g[j, c] = s.sig_g[_pick(seed, cid, 1700 + c, i, f), c]
    s.sig_ng[j] = s.sig_ng[_pick(seed, cid, 1800, i, f)]
    # 뇌 2.0 유전자: 그대로 베낀다(변이는 출생 뒤 brain2_inherit가 자기 난수 용도 S_B2_GENE로). 꺼진 세계에서는 한 칸짜리 0.
    # 섞기에서는 블록 = 염색체(cross_b2g). 유성 세계는 칸마다 어느 부모였는지(0 어미 · 1 아비) 마스크를 남겨 변이 호출이 쓰게 한다(무성 출생은 전부 0)
    sx = s.sex_p
    ng = s.b2g.shape[1]
    has_mask = ng > 1 and s.b2_xmask.shape[1] == ng
    if f >= 0 and has_mask:
        cross_b2g(s.b2g[j], s.b2_xmask[j], s.b2g[i], s.b2g[f], s.b2_cuts, seed, cid, sx[SX_CROSS_RATE])
    else:
        for c in range(ng):
            s.b2g[j, c] = s.b2g[i, c]
        if has_mask:
            for c in range(ng):
                s.b2_xmask[j, c] = 0
    if sx[SX_ON] != 0.0:
        # 성선택 유전자(orn · 선호): 하나씩 무작위 부모 + 더하기 변이(orn은 0 아래로 자름). 꺼진 장치의 유전자는 변이 없이 베낀다.
        # 새 변이 모형(mut_model = 1)이면 다른 유전자와 같은 규칙(_smut: 확률 μ · 라플라스 · 준 부모의 배율) — S_ORNAMENT 6 ~ 11
        ps = _pick(seed, cid, 1900, i, f)
        v = float(s.orn[ps])
        if mut and sx[SX_ORN_ON] != 0.0:
            v = _smut(v, seed, S_ORNAMENT, cid, 3, 6, sx[SX_GENE_SIGMA], newm, mu_f if ps == f else mu, fp[P_MUT_RATE])
            if v < 0.0:
                v = 0.0
        s.orn[j] = v
        ps = _pick(seed, cid, 1901, i, f)
        v = float(s.pref_orn[ps])
        if mut and sx[SX_CHOICE] != 0.0:
            v = _smut(v, seed, S_ORNAMENT, cid, 4, 8, sx[SX_GENE_SIGMA], newm, mu_f if ps == f else mu, fp[P_MUT_RATE])
        s.pref_orn[j] = v
        ps = _pick(seed, cid, 1902, i, f)
        v = float(s.pref_voice[ps])
        if mut and sx[SX_CHOICE] != 0.0:
            v = _smut(v, seed, S_ORNAMENT, cid, 5, 10, sx[SX_GENE_SIGMA], newm, mu_f if ps == f else mu, fp[P_MUT_RATE])
        s.pref_voice[j] = v
    if sx[SX_NEU_N] > 0.0:
        # 중립 표지(아무 형질에도 안 쓰인다): 하나씩 무작위 부모 + 더하기 변이. 켜져 있을 때만 난수를 뽑는다
        for k in range(s.neu.shape[1]):
            pn = _pick(seed, cid, 2000 + k, i, f)
            v = float(s.neu[pn, k])
            if mut:      # 새 변이 모형이면 다른 유전자와 같은 규칙(부동을 재는 자라 같은 변이 규칙이어야 한다) — 난수 (새끼 id, 2^20 + 2k · + 1)
                v = _smut(v, seed, S_NEUTRAL, cid, 2 * k + 1, (1 << 20) + 2 * k, sx[SX_NEU_SIGMA], newm, mu_f if pn == f else mu, fp[P_MUT_RATE])
            s.neu[j, k] = v


# ---- 죽음 ----
@njit(cache=True)
def ungrab(s, i):
    """i가 붙잡은 손을 편다(잡힌 쪽 표시도 지운다)."""
    q = s.gr_hold[i] - 1
    if q >= 0 and s.gr_by[q] == i + 1:
        s.gr_by[q] = 0
    s.gr_hold[i] = 0


@njit(cache=True)
def _remove(s, i, cause, step, recycle, nd, field_cap):
    s.alive[i] = False
    s.counters[C_NALIVE] -= 1
    ungrab(s, i)
    if s.gr_by[i] > 0:
        ungrab(s, s.gr_by[i] - 1)
    if s.hm_hold[i] > 0:
        # 인간 재료 안김: 죽은 개체가 들고 있던 아기는 그 자리에 내려놓는다(아기는 이미 든 개체의 자리에 있다)
        q = s.hm_hold[i] - 1
        if s.hm_by[q] == i + 1:
            s.hm_by[q] = 0
        s.hm_hold[i] = 0
    if s.hm_by[i] > 0:
        # 들려 있던 아기가 죽었다: 든 개체의 손을 비운다
        q = s.hm_by[i] - 1
        if s.hm_hold[q] == i + 1:
            s.hm_hold[q] = 0
        s.hm_by[i] = 0
    j = s.a_held[i]
    if j >= 0:
        # 들고 있던 물건은 죽은 자리에 내려놓는다(f_dropped는 들 때 이미 1이다)
        s.fx[j] = s.x[i]
        s.fy[j] = s.y[i]
        s.f_holder[j] = -1
        s.a_held[i] = -1
    j = s.a_held2[i]
    if j >= 0:
        s.fx[j] = s.x[i]      # 둘째 손의 물건도 같다
        s.fy[j] = s.y[i]
        s.f_holder[j] = -1
        s.a_held2[i] = -1
    e = s.energy[i]
    # 사체는 들판 아닌 물건이다. 들판 알만 세는 세계에서는 저장 칸에 자리가 있어야 남는다
    if (recycle and e > 0.0 and (field_cap == 0 or store_room(s, field_cap))
            and _place_food(s, s.x[i], s.y[i], e, KIND_CORPSE, step, field_cap)):
        pass
    else:
        s.ledger[L_LOST] += e
    s.energy[i] = 0.0
    s.dbuf[nd, 0] = s.ids[i]
    s.dbuf[nd, 1] = step
    s.dbuf[nd, 2] = cause
    s.dbuf[nd, 3] = s.age[i]
    s.dbuf[nd, 4] = s.n_off[i]
    s.dbuf[nd, 5] = s.gen[i]
    s.dbuf[nd, 6] = s.n_hidden[i]
    s.dbuf_f[nd] = s.eaten[i]


@njit(cache=True)
def process_deaths(step, s, fp, ip):
    n = s.x.shape[0]
    nd = 0
    passive = ip[Q_PASSIVE] != 0
    corpse = ip[Q_CORPSE] != 0
    for i in range(n):
        if not s.alive[i]:
            continue
        if passive:
            # 대조 실행: 자연사는 없다. 굶으면 에너지를 채워 준다(장부에 기록)
            if s.energy[i] <= 0.0:
                add = fp[P_E_START] - s.energy[i]
                s.energy[i] += add
                s.ledger[L_INJECT] += add
            continue
        if s.energy[i] <= 0.0 and ip[Q_STARVE_OFF] != 0:
            # 굶어도 죽지 않는 몸(대조): 모자란 만큼 명시적 주입으로 0까지 채우고(장부에 기록) 죽이지 않는다.
            # 미숙기 사망 기록·규범 갈고리·_remove는 안 탄다. 늙어 죽음 검사는 아래로 그대로 간다
            add = -s.energy[i]
            s.energy[i] = 0.0
            s.ledger[L_INJECT] += add
        inb = False
        if s.energy[i] > 0.0 and ip[Q_STARVE_OFF] == 0 and s.hum_p[HU_ON] != 0.0 and s.hum_p[HU_INBREED_ON] != 0.0:
            # 인간 재료 근친의 값: 근친 새끼의 어린 시절 사망 위험. 사인 · 미숙기 사망 기록은 굶어 죽음과 같은 길(가장 가까운 기존 사인)
            inb = _inbred_dies(step, s, i, ip)
            if inb:
                s.hm_rtot[HRT_INBRED_DEATH] += 1.0
        if (s.energy[i] <= 0.0 and ip[Q_STARVE_OFF] == 0) or inb:
            # 미숙기 사망 기록(졸업률의 분모). 나이 == juv_steps인 새끼는 이 스텝 juv_pass가 이미 졸업으로 세었으니 뺀다.
            # 노쇠 사망은 미숙기일 수 없어 안 넣는다. strike(운석) 사망은 안 센다
            if (ip[Q_JUV_COUNT] != 0 and s.parent[i] >= 0 and s.age[i] < ip[Q_JUV_STEPS]
                    and s.juv_alive_steps[i] == s.age[i]):
                row = s.tag[i]
                if row < 0:
                    row = 0
                elif row > TAG_ROWS - 1:
                    row = TAG_ROWS - 1
                s.grad_tab[row, GT_DEAD] += 1.0
            if ip[Q_NORM] != 0:
                _norm_death_hook(step, s, i, ip)    # 규범: 에피소드 닫기·먹은 양. strike(운석) 사망은 안 센다
            if s.touch[i] == TOUCH_HIT and not inb:
                # 이번 스텝에 공격을 맞았고 에너지가 바닥났다. 굶어 죽음과 따로 센다
                # (맞은 뒤 제 공격 비용으로 바닥난 드문 경우도 여기에 든다)
                _remove(s, i, DEATH_KILLED, step, False, nd, ip[Q_FIELD_CAP])
                s.counters[C_DEATH_KILLED] += 1
            else:
                _remove(s, i, DEATH_STARVE, step, False, nd, ip[Q_FIELD_CAP])
                s.counters[C_DEATH_STARVE] += 1
            nd += 1
        elif s.age[i] >= ip[Q_MAX_AGE]:
            if ip[Q_NORM] != 0:
                _norm_death_hook(step, s, i, ip)
            _remove(s, i, DEATH_AGE, step, corpse, nd, ip[Q_FIELD_CAP])
            s.counters[C_DEATH_AGE] += 1
            nd += 1
    return nd


# ---- 출생 ----
@njit(cache=True)
def _log_birth(s, nb, cid, parent, step, gen, nh, kind):
    s.bbuf[nb, 0] = cid
    s.bbuf[nb, 1] = parent
    s.bbuf[nb, 2] = step
    s.bbuf[nb, 3] = gen
    s.bbuf[nb, 4] = nh
    s.bbuf[nb, 5] = kind


@njit(cache=True)
def _birth_xy(s, i, cid, step, fp, ip):
    """칸 i(어미)가 새끼 cid를 낳는 자리 (px, py). 어미 곁(2 × agent_radius) · birth_scatter · birth_bud 규칙 그대로(_child와 인간 재료 출산이 같이 쓴다)."""
    seed = ip[Q_SEED]
    ang = 6.283185307179586 * u01(seed, S_BIRTH_POS, cid, 0)
    dist = 2.0 * fp[P_A_RAD]
    px = _wrap(s.x[i] + dist * math.cos(ang), fp[P_W])
    py = _wrap(s.y[i] + dist * math.sin(ang), fp[P_H])
    sc = fp[P_BIRTH_SCATTER]
    if sc > 0.0:
        # 출생 흩뿌리기(기본 꺼짐): 같은 용도 번호의 새 칸 2 · 3만 쓴다 — 꺼져 있으면 난수 호출이 옛것 그대로다
        u2 = u01(seed, S_BIRTH_POS, cid, 2)
        if sc >= 0.5 * min(fp[P_W], fp[P_H]):
            px = u2 * fp[P_W]
            py = u01(seed, S_BIRTH_POS, cid, 3) * fp[P_H]
        else:
            dist += sc * math.sqrt(u2)      # 반지름 sc인 원 안에 고르게
            px = _wrap(s.x[i] + dist * math.cos(ang), fp[P_W])
            py = _wrap(s.y[i] + dist * math.sin(ang), fp[P_H])
    bud = fp[P_BIRTH_BUD]
    if bud >= 0.0 and ip[Q_N_PATCH] > 0 and (fp[P_BIRTH_P] >= 1.0 or u01(seed, S_BIRTH_POS, cid, 5) < fp[P_BIRTH_P]):
        # 먹이 자리로 태어나기(기본 꺼짐): 새 칸 2 · 4만 쓴다. bud가 0이면 새끼마다 따로, T면 부모와 가장 가까운 먹이 자리와
        # 창(step // T)이 같은 새끼들이 같은 자리로 간다. birth_patch_p가 1보다 작으면 새 칸 5로 새끼마다 갈지 말지를 뽑는다
        # (안 가는 새끼는 위에서 정한 부모 곁 자리 그대로).
        npch = ip[Q_N_PATCH]
        if bud >= 1.0:
            src = 0
            best = 1e300
            for kq in range(npch):
                qx, qy = patch_center(seed, kq, step, npch, ip[Q_PATCH_LIFE], fp[P_W], fp[P_H])
                ddx = _wdiff(qx - s.x[i], fp[P_W])
                ddy = _wdiff(qy - s.y[i], fp[P_H])
                d2 = ddx * ddx + ddy * ddy
                if d2 < best:
                    best = d2
                    src = kq
            kp = int(u01(seed, S_BIRTH_POS, (step // int(bud)) * npch + src, 4) * npch)
        else:
            kp = int(u01(seed, S_BIRTH_POS, cid, 4) * npch)
        cx, cy = patch_center(seed, kp, step, npch, ip[Q_PATCH_LIFE], fp[P_W], fp[P_H])
        rr = fp[P_PATCH_SIGMA] * math.sqrt(u01(seed, S_BIRTH_POS, cid, 2))
        px = _wrap(cx + rr * math.cos(ang), fp[P_W])
        py = _wrap(cy + rr * math.sin(ang), fp[P_H])
    return px, py


@njit(cache=True)
def _child(s, i, j, step, fp, ip, e_child, kind, nb, f=-1, gest=0):
    """칸 i(어미)가 칸 j에 새끼를 낳는다. f ≥ 0이면 아비 칸(유성생식: 유전체를 섞고 father · father_age를 적는다). f < 0이면 어미 복제 — 옛 동작.
    gest > 0이면(인간 재료 임신) 잉태: 같은 순서의 같은 난수로 유전체를 만들되 칸은 태아 칸(alive = False · hm_gest = gest)으로 잡아 두고
    출생 계수기 · n_off · n_sire · 출생 기록은 적지 않는다(출산 때 _deliver가 적는다)."""
    seed = ip[Q_SEED]
    cid = s.counters[C_NEXT_ID]
    s.counters[C_NEXT_ID] += 1
    px, py = _birth_xy(s, i, cid, step, fp, ip)
    hd = 6.283185307179586 * u01(seed, S_BIRTH_POS, cid, 1)
    _reset_body(s, j, cid, s.ids[i], s.gen[i] + 1, s.tag[i], step, px, py, hd, e_child)
    s.page_m[j] = s.age[i]      # 새 변이 모형: 낳은 부모의 나이(변이 단계가 부모 나이 배율에 읽는다)
    copy_genome(s, i, j, cid, fp, ip, f)
    if s.sex_p[SX_ON] != 0.0:
        # 성 배정은 여기서(자연 출생 · 재주입이 모두 지나간다): 짝짓기로 난 새끼와 성이 있는 어미의 복제(재주입)는 반반, 성 없는(0) 어미의 복제는 0
        if f >= 0 or s.sex[i] != 0:
            if u01(seed, S_SEX, cid, 0) < 0.5:
                s.sex[j] = 1
            else:
                s.sex[j] = 2
        if f >= 0:
            s.father[j] = s.ids[f]
            s.father_age[j] = s.age[f]
            if gest == 0:
                s.n_sire[f] += 1
    if kind == BIRTH_NATURAL and ip[Q_TASTE_IN0] >= 0:
        # 자연 출생만 부모의 맛 기억을 물려받는다(재주입·대조 새끼는 _reset_body가 지운 0 그대로)
        inh = fp[P_TASTE_INHERIT]
        s.taste_m[j, 0] = inh * s.taste_m[i, 0]
        s.taste_m[j, 1] = inh * s.taste_m[i, 1]
    if f >= 0 and s.hum_p[HU_ON] != 0.0 and s.hum_p[HU_INBREED_ON] != 0.0:
        _set_inbreed(s, i, j, f)        # 인간 재료 근친의 값: 조부모 id와 근친 계수(꺼져 있으면 안 부른다)
    if gest > 0:
        _make_fetus(s, i, j, cid, gest, ip)
        return
    s.n_off[i] += 1
    s.counters[C_BIRTHS] += 1
    _log_birth(s, nb, cid, s.ids[i], step, s.gen[j], s.n_hidden[j], kind)


@njit(cache=True)
def _visible_orn(s, j, sx):
    """수컷 j의 보이는 장식. 기본은 orn 그대로. orn_condition이 켜지면 × clip(먹이 찾기 실력 / orn_ref, 0, 1) — 실력 = 평생 먹은 양 / max(나이, 200)."""
    o = float(s.orn[j])
    if sx[SX_ORN_COND] != 0.0:
        a = float(s.age[j])
        if a < 200.0:
            a = 200.0
        r = (s.eaten[j] / a) / sx[SX_ORN_REF]
        if r < 0.0:
            r = 0.0
        elif r > 1.0:
            r = 1.0
        o *= r
    return o


@njit(cache=True)
def _find_mates(s, i, step, fp, ip, mated, cand, cd):
    """암컷 칸 i의 짝 후보: 범위(mate_range) 안의 수컷 가운데 가까운 mate_n마리를 가까운 차례로 cand[0:m]에 적고 m을 돌려준다(cd = 거리 제곱).
    후보 조건: 산 수컷 · birth_step < step · 번식 시작 나이를 넘김 · 에너지 ≥ male_min_energy · 이 스텝에 아직 안 짝지음 · 겨루기 잠금 중이 아님.
    잠금 때문에 빠진 수컷은 sex_tot[ST_LOCKED]에 센다. 개체 격자(이동 뒤 · 충돌 앞에 지은 것 — 충돌로 한 칸쯤 어긋날 수 있어 한 칸 더 본다)를 쓴다."""
    sx = s.sex_p
    w = fp[P_W]
    hgt = fp[P_H]
    inv = fp[P_INV_CELL]
    gw = int(round(w * inv))
    gh = int(round(hgt * inv))
    rng2 = sx[SX_RANGE] * sx[SX_RANGE]
    reach = int(math.ceil(sx[SX_RANGE] * inv)) + 1
    mn = int(sx[SX_N])
    lock = int(sx[SX_LOCKOUT])
    contest = sx[SX_CONTEST] != 0.0
    consent = sx[SX_CONSENT] != 0.0 and ip[Q_REPRO_BRAIN] != 0      # mate_consent: 수컷의 번식 출력도 있어야 한다
    min_age = ip[Q_REPRO_MIN_AGE]
    hum_fert = s.hum_p[HU_ON] != 0.0 and (int(s.hum_p[HU_SW]) & SW_FERT) != 0     # 인간 재료 — 몸의 번식 창
    xi = s.x[i]
    yi = s.y[i]
    cx = int(xi * inv)
    cy = int(yi * inv)
    if cx >= gw:
        cx = gw - 1
    if cy >= gh:
        cy = gh - 1
    m = 0
    for oy in range(-reach, reach + 1):
        yy = (cy + oy) % gh
        for ox in range(-reach, reach + 1):
            xx = (cx + ox) % gw
            c = yy * gw + xx
            for p in range(s.a_start[c], s.a_start[c + 1]):
                q = s.a_items[p]
                if q == i or not s.alive[q] or s.sex[q] != 2 or s.birth_step[q] >= step or mated[q]:
                    continue
                if s.age[q] < min_age or s.energy[q] < sx[SX_MALE_MIN_E]:
                    continue
                if hum_fert and fertility(s.age[q], 2, s.hum_p) <= 0.0:
                    continue                # 인간 재료: 사춘기 앞 수컷은 아비가 못 된다
                if consent and s.act[q, ACT_REPRO] <= 0.0:
                    continue                # 수컷의 뇌가 지금 번식 쪽이 아니다
                if consent and sx[SX_GATE_COL] > 0.0 and s.b2[q, int(sx[SX_GATE_COL]) - 1] < sx[SX_GATE_MIN]:
                    continue                # repro_gate_min: 수컷의 번식 통로 문도 열려 있어야 한다
                ddx = _wdiff(s.x[q] - xi, w)
                ddy = _wdiff(s.y[q] - yi, hgt)
                d2 = ddx * ddx + ddy * ddy
                if d2 > rng2:
                    continue
                if contest and lock > 0 and s.hit_step[q] >= 0 and step - s.hit_step[q] < lock:
                    s.sex_tot[ST_LOCKED] += 1.0
                    continue
                # 거리 차례로 끼워 넣기(같은 거리는 칸 번호가 작은 쪽 먼저 — 격자 훑는 차례와 무관하게 같은 결과)
                pos = m
                while pos > 0 and (cd[pos - 1] > d2 or (cd[pos - 1] == d2 and cand[pos - 1] > q)):
                    pos -= 1
                if pos >= mn:
                    continue
                last = m
                if last >= mn:
                    last = mn - 1
                for r in range(last, pos, -1):
                    cd[r] = cd[r - 1]
                    cand[r] = cand[r - 1]
                cd[pos] = d2
                cand[pos] = q
                if m < mn:
                    m += 1
    return m


@njit(cache=True)
def _choose_mate(s, i, step, fp, ip, cand, m):
    """후보 m마리(m ≥ 1) 가운데 하나를 고른다: mate_choice가 켜지면 점수 = pref_orn × 보이는 장식 + pref_voice × 목소리 자취의 softmax(온도 1),
    꺼져 있으면 균등 무작위(난수는 S_SEX_SPARE, (스텝, 어미 id)). 후보가 하나면 난수를 안 뽑는다. 고른 후보의 번호(0 ~ m − 1)와 그가 점수 1등(동점 포함)이었는지를 돌려준다."""
    sx = s.sex_p
    col = int(sx[SX_SC_COL]) - 1
    if col >= 0:
        # mate_choice_sc: 뇌가 고른다 — 상구가 이긴 방위 칸의 개체가 후보면 그 개체, 아니면 머리 방향과 각이 가장 작은 후보
        # (aim_agent의 손 뻗기와 같은 규칙 · 난수 없음). 둘째 값 = 상구로 골랐는가(ST_TOP에 센다)
        want = -1
        sec = int(s.b2[i, col]) - 1
        if sec >= 0 and sec < s.see_slot.shape[1]:
            want = s.see_slot[i, sec]
        hx = math.cos(s.heading[i])
        hy = math.sin(s.heading[i])
        best = 0
        best_cos = -2.0
        for r in range(m):
            q = cand[r]
            if q == want:
                return r, True
            dx = _wdiff(s.x[q] - s.x[i], fp[P_W])
            dy = _wdiff(s.y[q] - s.y[i], fp[P_H])
            d = math.sqrt(dx * dx + dy * dy)
            co = (dx * hx + dy * hy) / d if d > 0.0 else 1.0
            if co > best_cos:
                best_cos = co
                best = r
        return best, False
    if m == 1:
        return 0, True
    u = u01(ip[Q_SEED], S_SEX_SPARE, step, s.ids[i])
    if sx[SX_CHOICE] == 0.0:
        pick = int(u * m)
        if pick >= m:
            pick = m - 1
        return pick, True
    sc = np.empty(m, dtype=np.float64)
    top = -1e300
    for r in range(m):
        q = cand[r]
        sc[r] = float(s.pref_orn[i]) * _visible_orn(s, q, sx) + float(s.pref_voice[i]) * float(s.voice_tr[q])
        if sc[r] > top:
            top = sc[r]
    tot = 0.0
    for r in range(m):
        sc[r] = math.exp(sc[r] - top)
        tot += sc[r]
    acc = 0.0
    pick = m - 1
    thr = u * tot
    for r in range(m):
        acc += sc[r]
        if thr < acc:
            pick = r
            break
    return pick, sc[pick] >= 1.0


# ---- 인간 재료 — 번식(hum-repro) 커널 · 설계 runs/wk/spec-hum-repro.md · 칸 · 흐름은 human_repro.py 머리말 ----
@njit(cache=True)
def _find_slot(s, aid):
    """살아 있는 개체 id의 칸(없으면 −1)."""
    for q in range(s.ids.shape[0]):
        if s.alive[q] and s.ids[q] == aid:
            return q
    return -1


@njit(cache=True)
def _rmr(s, i, fp, hu):
    """쉬는 대사 어림: 기초대사 × hm_met × (1 + 뇌 몫 어림). 저장 상태만으로 셈한다(이어 돌리기가 같게)."""
    return fp[P_BASAL] * s.hm_met[i] * (1.0 + hu[HU_RMR_BRAIN])


@njit(cache=True)
def _nurse_ok(s, m, q, w, hgt):
    """nurse_front: 어미 m의 몸 앞에 젖먹이 q가 있는가(꺼져 있으면 늘 참). 안고 있거나 같은 자리면 참."""
    if s.sex_p[SX_NURSE_FRONT] == 0.0 or s.hm_by[q] == m + 1:
        return True
    ddx = _wdiff(s.x[q] - s.x[m], w)
    ddy = _wdiff(s.y[q] - s.y[m], hgt)
    d = math.sqrt(ddx * ddx + ddy * ddy)
    if d < 1e-9:
        return True
    return (ddx * math.cos(s.heading[m]) + ddy * math.sin(s.heading[m])) / d >= s.sex_p[SX_NURSE_COS]


@njit(cache=True)
def _lactating(s, i, hu):
    """젖이 나오는가: 출산 뒤 젖 떼기 전(hm_lact > 0)이고, hm_prl이 있으면(호르몬 가지) hm_prl > hum_lact_prl, 없으면 최근에 젖을 물렸다(hm_lsuck > 0)."""
    if s.hm_lact[i] <= 0:
        return False
    if s.hm_prl[i] > 0.0:
        return s.hm_prl[i] > hu[HU_LACT_PRL]
    return s.hm_lsuck[i] > 0


@njit(cache=True)
def _kin_f(s, i, f):
    """부모 둘(암컷 칸 i · 수컷 칸 f)의 가까움 F: 부모–자식 · 친남매 0.25 · 의붓남매(한쪽 부모만 같음) 0.125 · 조부모를 나눔 0.0625 × 나눈 수 ÷ 2. 가장 큰 값."""
    mid = s.ids[i]
    did = s.ids[f]
    big = 0.0
    if s.parent[i] == did or s.father[i] == did or s.parent[f] == mid or s.father[f] == mid:
        big = 0.25
    same_p = s.parent[i] >= 0 and s.parent[i] == s.parent[f]
    same_f = s.father[i] >= 0 and s.father[i] == s.father[f]
    if same_p and same_f:
        if big < 0.25:
            big = 0.25
    elif same_p or same_f:
        if big < 0.125:
            big = 0.125
    cnt = 0
    for a in range(4):
        ga = s.hm_gp[i, a]
        if ga < 0:
            continue
        for b in range(4):
            if s.hm_gp[f, b] == ga:
                cnt += 1
                break
    g = 0.0625 * cnt / 2.0
    if g > big:
        big = g
    return big


@njit(cache=True)
def _set_inbreed(s, i, j, f):
    """새끼 칸 j의 조부모 id 넷(어미의 부모 둘 · 아비의 부모 둘)과 근친 계수 hm_F."""
    s.hm_gp[j, 0] = s.parent[i]
    s.hm_gp[j, 1] = s.father[i]
    s.hm_gp[j, 2] = s.parent[f]
    s.hm_gp[j, 3] = s.father[f]
    s.hm_F[j] = _kin_f(s, i, f)


@njit(cache=True)
def _make_fetus(s, i, j, cid, gest, ip):
    """_child가 만든 칸 j를 태아 칸으로 바꾼다: 산 개체가 아니고(alive = False) 자리 차지 표지 egg_t = −1(알 단속의 egg_t > 0과 섞이지 않는다 · 빈 칸 찾기는 egg_t == 0만 빈 칸으로 본다).
    바탕 유산은 잉태 때 정한다(난수 rng 66: 정해짐 동전 · 끝나는 시점)."""
    hu = s.hum_p
    s.alive[j] = False
    s.counters[C_NALIVE] -= 1
    s.egg_t[j] = -1
    s.hm_gest[j] = gest
    s.hm_mom[j] = s.ids[i]
    s.hm_link[j] = i + 1
    s.hm_link[i] = j + 1
    s.hm_mc[j] = 0
    pm = hu[HU_MISCARRY]
    if pm > 0.0 and gest > 1:
        seed = ip[Q_SEED]
        if u01(seed, S_HUM_MISCARRY, cid, 0) < pm:
            stop = int(u01(seed, S_HUM_MISCARRY, cid, 1) * (gest / 3.0))      # 앞 1/3 안의 어느 스텝에 끝나는가
            s.hm_mc[j] = gest - 1 - stop
            s.hm_rtot[HRT_FATE_MISC] += 1.0


@njit(cache=True)
def _release_fetus(s, j, m):
    """태아 칸 j를 비운다(유산 · 어미 죽음). 저장고 에너지는 세계 밖으로(L_LOST). m ≥ 0이면 어미 칸의 임신 표시도 지운다."""
    s.ledger[L_LOST] += s.energy[j]
    s.energy[j] = 0.0
    s.egg_t[j] = 0
    s.hm_gest[j] = 0
    s.hm_mc[j] = 0
    s.hm_link[j] = 0
    s.hm_mom[j] = -1
    if m >= 0 and s.hm_link[m] == j + 1:
        s.hm_link[m] = 0


@njit(cache=True)
def _postpartum(s, m, j, hu):
    """출산 직후(임신으로든 즉시 출생으로든) 어미 칸 m · 새끼 칸 j: hm_birth 표지 · 젖 타이머 · 어미 손이 비어 있으면 아기를 안은 채로(안김)."""
    s.hm_birth[m] = 1.0
    if hu[HU_LACT_ON] != 0.0:
        s.hm_lact[m] = int(hu[HU_WEAN])
        s.hm_lsuck[m] = int(hu[HU_DRY])
    if hu[HU_CARRY_ON] != 0.0 and s.a_held[m] < 0 and s.hm_hold[m] == 0:
        s.hm_hold[m] = j + 1
        s.hm_by[j] = m + 1
        s.x[j] = s.x[m]
        s.y[j] = s.y[m]


@njit(cache=True)
def _deliver(s, j, m, step, fp, ip, hu, nb):
    """태아 칸 j가 어미 칸 m 곁에서 태어난다: 산 개체가 된다(나이 0 · birth_step = 이 스텝). 출생 계수기 · n_off · n_sire · 출생 기록은 지금 형식대로 여기서 적는다."""
    cid = s.ids[j]
    px, py = _birth_xy(s, m, cid, step, fp, ip)
    s.x[j] = px
    s.y[j] = py
    s.vx[j] = 0.0
    s.vy[j] = 0.0
    s.alive[j] = True
    s.counters[C_NALIVE] += 1
    s.egg_t[j] = 0
    s.hm_gest[j] = 0
    s.hm_mc[j] = 0
    s.hm_link[j] = 0
    s.hm_link[m] = 0
    s.birth_step[j] = step
    s.age[j] = 0
    s.page_m[j] = s.age[m]      # 새 변이 모형: 낳은 부모의 나이(뇌 · 몸 변이는 출생 스텝 끝에 일어난다)
    s.n_off[m] += 1
    s.counters[C_BIRTHS] += 1
    if s.father[j] >= 0:
        f = _find_slot(s, s.father[j])
        if f >= 0:
            s.n_sire[f] += 1
    _log_birth(s, nb, cid, s.ids[m], step, s.gen[j], s.n_hidden[j], BIRTH_NATURAL)
    s.hm_rtot[HRT_BIRTH] += 1.0
    gift = hu[HU_BIRTH_GIFT]
    if gift > 0.0:
        # 출산 때 한 번에 건넴(hum_birth_gift — 옛 세계의 child_frac 길을 닮은 옮김 · 장부에 안 적는다: 사라지는 것이 없다). 어른 저장 상한(P_E_MAX)까지만 —
        # hum_growth_store를 같이 켜려면 상한을 e_max × max(size_mult(0), hum_store_floor)로 바꿔야 한다(지금은 갓난이 상한을 넘겨 받는다 · hm_cap도 다음 _head에서야 정해짐)
        amt = s.energy[m] * gift
        room = fp[P_E_MAX] - s.energy[j]
        if amt > room:
            amt = room
        if amt > 0.0:
            s.energy[m] -= amt
            s.energy[j] += amt
    _postpartum(s, m, j, hu)
    bd = hu[HU_BIRTH_DEATH]
    if bd > 0.0 and u01(ip[Q_SEED], S_HUM_BIRTH_DEATH, step, s.ids[m]) < bd:
        # 출산 때 어미 사망(hum_birth_death): 어미 에너지를 0으로(남은 에너지는 L_LOST) — 죽음은 다음 스텝 process_deaths가 굶주림과 같은 길로 맡는다(human_env.reap과 같은 꼴). 갓난이는 살아 있다
        s.ledger[L_LOST] += s.energy[m]
        s.energy[m] = 0.0
        s.hm_rtot[HRT_BIRTH_DEATH] += 1.0


@njit(cache=True)
def _repro_tick(step, s, fp, ip, nb):
    """인간 재료 번식의 스텝 일(process_births 머리 · 사망 뒤). ① 표지(hm_suck · hm_birth · hm_inf) 지우기 ② 젖 타이머 ③ 태아 저장고: 어미가 죽었으면 태아도 죽는다 ·
    유산(바탕 · 외상 · 굶주림) · 어미 → 태아 에너지(삼분기 비율 × 어미 쉬는 대사) · 기간이 차면 출산 ④ 젖: 젖이 나오는 암컷과 닿은 젖먹이에게(친자 확인 없음)
    ⑤ 아기와 닿음 표지. 새로 태어난 수를 더해 돌려준다(nb부터 출생 기록)."""
    hu = s.hum_p
    n = s.x.shape[0]
    preg = hu[HU_PREG_ON] != 0.0
    lact = hu[HU_LACT_ON] != 0.0
    carry_on = hu[HU_CARRY_ON] != 0.0
    seed = ip[Q_SEED]
    e_max = fp[P_E_MAX]
    wean = hu[HU_WEAN]
    reach = 2.0 * fp[P_A_RAD] + hu[HU_CARRY_REACH]
    r2 = reach * reach
    w = fp[P_W]
    hgt = fp[P_H]
    for i in range(n):
        if s.alive[i]:
            s.hm_suck[i] = 0.0
            s.hm_birth[i] = 0.0
            s.hm_inf[i] = 0.0
    if lact:
        for i in range(n):
            if s.alive[i]:
                if s.hm_lact[i] > 0:
                    s.hm_lact[i] -= 1
                if s.hm_lsuck[i] > 0:
                    s.hm_lsuck[i] -= 1
    if preg:
        gest_n = hu[HU_GEST]
        for j in range(n):
            if s.hm_gest[j] <= 0 or s.alive[j]:
                continue
            m = s.hm_link[j] - 1
            if m < 0 or not s.alive[m] or s.ids[m] != s.hm_mom[j] or s.hm_link[m] != j + 1:
                _release_fetus(s, j, -1)            # 어미가 죽었다: 태아도 죽는다(저장고는 L_LOST)
                s.hm_rtot[HRT_MOM_DIED] += 1.0
                continue
            s.hm_gest[j] -= 1
            rem = s.hm_gest[j]
            if s.hm_mc[j] > 0 and rem <= s.hm_mc[j]:
                _release_fetus(s, j, m)             # 바탕 유산
                s.hm_rtot[HRT_MISC_BASE] += 1.0
                continue
            if hu[HU_MISC_HIT] > 0.0 and s.hit_t[m] == step and s.hit_amt[m] > 0.0:
                pr = s.hit_amt[m] / e_max * hu[HU_MISC_HIT]
                if pr > 0.5:
                    pr = 0.5
                if u01(seed, S_HUM_TRAUMA, step, s.ids[j]) < pr:
                    _release_fetus(s, j, m)         # 외상 유산
                    s.hm_rtot[HRT_MISC_HIT] += 1.0
                    continue
            if s.energy[m] < hu[HU_PREG_STARVE] * e_max:
                _release_fetus(s, j, m)             # 굶주림 유산
                s.hm_rtot[HRT_MISC_STARVE] += 1.0
                continue
            prog = (gest_n - rem) / gest_n
            if prog < 1.0 / 3.0:
                rate = hu[HU_TRI1]
            elif prog < 2.0 / 3.0:
                rate = hu[HU_TRI2]
            else:
                rate = hu[HU_TRI3]
            amt = rate * _rmr(s, m, fp, hu)
            if amt > s.energy[m]:
                amt = s.energy[m]
            if amt > 0.0:
                loss = amt * hu[HU_PREG_LOSS]
                s.energy[m] -= amt
                s.energy[j] += amt - loss
                s.ledger[L_BASAL] += loss           # 합성 손실은 열로 사라진다(기초 대사 칸)
                s.hm_rtot[HRT_GEST_LOSS] += loss
            if rem <= 0:
                _deliver(s, j, m, step, fp, ip, hu, nb)
                nb += 1
    if lact or carry_on or preg:
        ninf = 0
        for i in range(n):
            if s.alive[i] and s.age[i] < wean:
                ninf += 1
        if ninf > 0:
            inf = np.empty(ninf, dtype=np.int64)
            c = 0
            for i in range(n):
                if s.alive[i] and s.age[i] < wean:
                    inf[c] = i
                    c += 1
            if lact:
                fed = np.zeros(ninf, dtype=np.bool_)        # 젖이 나오는 암컷에게 물린 젖먹이(아래 마른 젖 물림에서 뺀다)
                nl = 0
                for i in range(n):
                    if s.alive[i] and _lactating(s, i, hu):
                        nl += 1
                if nl > 0:
                    lac = np.empty(nl, dtype=np.int64)
                    c = 0
                    for i in range(n):
                        if s.alive[i] and _lactating(s, i, hu):
                            lac[c] = i
                            c += 1
                    src = np.full(ninf, -1, dtype=np.int64)         # 젖먹이마다 젖어미(lac의 번호)
                    rate_a = np.zeros(ninf, dtype=np.float64)
                    want = np.zeros(nl, dtype=np.float64)
                    for a in range(ninf):
                        q = inf[a]
                        if s.energy[q] >= e_max:
                            continue
                        best = -1
                        hh = s.hm_by[q] - 1
                        if hh >= 0:
                            for b in range(nl):
                                if lac[b] == hh:
                                    best = b
                                    break
                        if best < 0:
                            bd = r2
                            for b in range(nl):
                                m = lac[b]
                                if m == q or not _nurse_ok(s, m, q, w, hgt):
                                    continue
                                ddx = _wdiff(s.x[m] - s.x[q], w)
                                ddy = _wdiff(s.y[m] - s.y[q], hgt)
                                d2 = ddx * ddx + ddy * ddy
                                if d2 <= bd and (best < 0 or d2 < bd):
                                    bd = d2
                                    best = b
                        if best < 0:
                            continue
                        src[a] = best
                        fed[a] = True
                        m = lac[best]
                        if s.age[q] < hu[HU_MILK_SWITCH]:
                            rate_a[a] = hu[HU_MILK1] * _rmr(s, m, fp, hu)
                        else:
                            rate_a[a] = hu[HU_MILK2] * _rmr(s, m, fp, hu)
                        want[best] += rate_a[a]
                    for a in range(ninf):
                        b = src[a]
                        if b < 0:
                            continue
                        q = inf[a]
                        m = lac[b]
                        cap = hu[HU_MILK1] * _rmr(s, m, fp, hu)     # 젖어미 한 명이 한 스텝에 낼 수 있는 최대(젖먹이들이 나눠 받는다)
                        amt = rate_a[a]
                        if want[b] > cap:
                            amt = amt * cap / want[b]
                        if amt > s.energy[m]:
                            amt = s.energy[m]
                        room = e_max - s.energy[q]
                        if amt > room:
                            amt = room
                        if amt <= 0.0:
                            continue
                        loss = amt * hu[HU_MILK_LOSS]
                        s.energy[m] -= amt
                        s.energy[q] += amt - loss
                        _hum_milk_fill(hu, s.hm_nut, q, amt - loss)      # 인간 재료 — 환경: 젖은 영양 저장고 둘을 다 채운다(영양소 장치가 꺼져 있으면 아무것도 안 한다)
                        s.ledger[L_BASAL] += loss           # 젖 합성 손실은 열로 사라진다
                        s.hm_rtot[HRT_MILK] += amt
                        s.hm_rtot[HRT_MILK_LOSS] += loss
                        s.hm_lsuck[m] = int(hu[HU_DRY])
                        frac = amt / cap
                        s.hm_suck[m] = min(1.0, s.hm_suck[m] + frac)
                        s.hm_suck[q] = min(1.0, s.hm_suck[q] + frac)
                # 마른 젖 물림: 젖이 마른 산후 암컷(젖 타이머 hm_lact > 0)에게 닿은 젖먹이는 젖은 못 받아도 빠는 자극을 준다 — 프로락틴을 올리는 것은 젖의 흐름이 아니라
                # 빠는 자극이고, 끊겼던 젖은 다시 물리면 돈다(자극 → hm_suck · hm_lsuck → 다음 스텝부터 hm_prl 또는 타이머 조건이 다시 열린다). 에너지는 안 움직인다.
                if hu[HU_MILK1] > 0.0:
                    for a in range(ninf):
                        if fed[a]:
                            continue
                        q = inf[a]
                        if s.energy[q] >= e_max:
                            continue
                        best = -1
                        hh = s.hm_by[q] - 1
                        if hh >= 0 and s.alive[hh] and s.hm_lact[hh] > 0 and not _lactating(s, hh, hu):
                            best = hh
                        if best < 0:
                            bd = r2
                            for m in range(n):
                                if m == q or not s.alive[m] or s.hm_lact[m] <= 0 or _lactating(s, m, hu) or not _nurse_ok(s, m, q, w, hgt):
                                    continue
                                ddx = _wdiff(s.x[m] - s.x[q], w)
                                ddy = _wdiff(s.y[m] - s.y[q], hgt)
                                d2 = ddx * ddx + ddy * ddy
                                if d2 <= bd and (best < 0 or d2 < bd):
                                    bd = d2
                                    best = m
                        if best < 0:
                            continue
                        frac = 1.0
                        if s.age[q] >= hu[HU_MILK_SWITCH]:
                            frac = hu[HU_MILK2] / hu[HU_MILK1]
                        s.hm_lsuck[best] = int(hu[HU_DRY])
                        s.hm_suck[best] = min(1.0, s.hm_suck[best] + frac)
                        s.hm_suck[q] = min(1.0, s.hm_suck[q] + frac)
            # 아기와 닿음: 든 개체 · 닿는 거리 안의 다른 개체와 아기 모두 1
            for a in range(ninf):
                q = inf[a]
                hh = s.hm_by[q] - 1
                if hh >= 0 and s.alive[hh]:
                    s.hm_inf[hh] = 1.0
                    s.hm_inf[q] = 1.0
                for m in range(n):
                    if m == q or not s.alive[m]:
                        continue
                    ddx = _wdiff(s.x[m] - s.x[q], w)
                    ddy = _wdiff(s.y[m] - s.y[q], hgt)
                    if ddx * ddx + ddy * ddy <= r2:
                        s.hm_inf[m] = 1.0
                        s.hm_inf[q] = 1.0
    return nb


@njit(cache=True)
def _inbred_dies(step, s, i, ip):
    """근친의 값: 나이 < hum_inbreed_age인 근친 새끼의 이번 스텝 사망(스텝당 위험 = −ln(1 − k × F ÷ 0.0625) ÷ 적용 스텝 수 · 난수 rng 68). F = 0이면 난수를 안 뽑는다."""
    hu = s.hum_p
    F = float(s.hm_F[i])
    if F <= 0.0 or s.age[i] >= hu[HU_INBREED_AGE]:
        return False
    x = hu[HU_INBREED_K] * F / 0.0625
    if x > 0.999:
        x = 0.999
    p = -math.log(1.0 - x) / hu[HU_INBREED_AGE]
    return u01(ip[Q_SEED], S_HUM_INBREED, step, s.ids[i]) < p


@njit(cache=True)
def _grasp_holds(s, q, hu, step, seed):
    """손 쥐기 반사(호르몬 가지 M · 번식 가지 안김과의 이음): 든 쪽이 놓거나 떨어뜨려도 아기 q가 이번 스텝은 붙어 있으면 True.
    확률 r = 1 − 나이 ÷ 반사가 사라지는 스텝(hum_reflex_y) — 자라며 곧게 줄어 0. 호르몬 장치가 꺼져 있거나 반사 나이를 넘었으면 난수를 안 뽑고 False."""
    if hu[HU_HORM0] == 0.0:
        return False
    g = hu[HU_GRASP_K]
    if g <= 0.0:
        return False
    r = 1.0 - s.age[q] / g
    if r <= 0.0:
        return False
    return u01(seed, S_HUM_GRASP, step, s.ids[q]) < r


@njit(cache=True)
def _infant_follow(s, hu, step, seed):
    """carry 머리(안김): 든 아기를 든 개체의 자리로 옮기고, 놓아야 하는 경우(든 개체나 아기가 죽음 · 아기가 들 나이를 넘음 · 든 개체의 상처가 큼)는 내려놓는다."""
    n = s.x.shape[0]
    carry_age = hu[HU_CARRY_AGE]
    for i in range(n):
        h = s.hm_hold[i]
        if h <= 0:
            continue
        q = h - 1
        gone = (not s.alive[i]) or (not s.alive[q]) or s.hm_by[q] != i + 1 or s.age[q] >= carry_age
        if (not gone) and s.hm_wound[i] > hu[HU_DROP_WOUND]:
            gone = not _grasp_holds(s, q, hu, step, seed)       # 든 쪽이 크게 다쳐 떨어뜨림 — 갓난이는 쥐기 반사로 붙어 있을 수 있다
        if gone:
            if s.hm_by[q] == i + 1:
                s.hm_by[q] = 0
            s.hm_hold[i] = 0
            continue
        s.x[q] = s.x[i]
        s.y[q] = s.y[i]
        s.vx[q] = 0.0
        s.vy[q] = 0.0


@njit(cache=True)
def _near_infant(s, i, fp, ip, hu):
    """개체 i의 닿는 거리(2 × agent_radius + hum_touch_r) 안에서 들 수 있는 가장 가까운 아기(나이 < hum_carry_y · 안 들려 있음)의 칸과 거리 제곱(없으면 −1)."""
    w = fp[P_W]
    hgt = fp[P_H]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    inv_cell = fp[P_INV_CELL]
    reach = 2.0 * fp[P_A_RAD] + hu[HU_CARRY_REACH]
    bd = reach * reach
    carry_age = hu[HU_CARRY_AGE]
    cx = int(s.x[i] * inv_cell)
    cy = int(s.y[i] * inv_cell)
    if cx >= gw:
        cx = gw - 1
    if cy >= gh:
        cy = gh - 1
    best = -1
    for oy in range(-1, 2):
        yy = (cy + oy) % gh
        for ox in range(-1, 2):
            xx = (cx + ox) % gw
            c = yy * gw + xx
            for p in range(s.a_start[c], s.a_start[c + 1]):
                q = s.a_items[p]
                if q == i or not s.alive[q] or s.hm_by[q] != 0 or s.age[q] >= carry_age:
                    continue
                ddx = _wdiff(s.x[q] - s.x[i], w)
                ddy = _wdiff(s.y[q] - s.y[i], hgt)
                d2 = ddx * ddx + ddy * ddy
                if d2 <= bd and (best < 0 or d2 < bd):
                    best = q
                    bd = d2
    return best, bd


@njit(cache=True)
def _try_hold_infant(s, i, fp, ip, hu, bd_food):
    """carry 안에서(안김): 개체 i가 닿는 거리 안의 가장 가까운 아기를 든다. 먹이 후보가 더 가까우면(bd_food ≥ 0은 그 거리 제곱) 먹이를 고른다 — 들었으면 True.
    크게 다친 개체(hm_wound > hum_drop_wound)는 못 든다(떨어뜨린 아기를 곧바로 다시 들지 않게)."""
    if s.hm_wound[i] > hu[HU_DROP_WOUND]:
        return False
    qb, qd = _near_infant(s, i, fp, ip, hu)
    if qb < 0:
        return False
    if bd_food >= 0.0 and qd >= bd_food:
        return False
    _hold_infant(s, i, qb)
    return True


@njit(cache=True)
def _hold_infant(s, i, q):
    s.hm_hold[i] = q + 1
    s.hm_by[q] = i + 1
    s.x[q] = s.x[i]
    s.y[q] = s.y[i]
    s.counters[C_CARRIES] += 1


@njit(cache=True)
def _aim_carry(s, i, fp, ip, hu, cinf, r2):
    """첫째 손이 집을 것(aim_mode): (물건, 아기) — 둘 가운데 하나만 0 이상이거나 둘 다 −1.
    상구가 주목한 아기면 아기, 아니면 머리 방향에 더 가까운 쪽(같으면 가까운 쪽). "먹이가 더 가까우면 먹이" 규칙을 대신한다."""
    w = fp[P_W]
    hgt = fp[P_H]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    inv_cell = fp[P_INV_CELL]
    n_r, near, near_front, item, icos, id2 = aim_item(s, i, w, hgt, gw, gh, inv_cell, r2)
    aim_count(s.aim_tot, AIM_ITEM, n_r, near, near_front, item, False)
    if not cinf or s.hm_wound[i] > hu[HU_DROP_WOUND]:
        return item, -1
    reach = 2.0 * fp[P_A_RAD] + hu[HU_CARRY_REACH]
    qn, qnear, qnear_front, baby, qcos, qd2, by_sc = aim_agent(s, i, w, hgt, gw, gh, inv_cell, reach * reach, AF_INFANT, hu[HU_CARRY_AGE])
    aim_count(s.aim_tot, AIM_INFANT, qn, qnear, qnear_front, baby, by_sc)
    if baby >= 0 and (item < 0 or by_sc or qcos > icos or (qcos == icos and qd2 < id2)):
        if item >= 0:
            s.aim_tot[AIM_ITEM * N_AIM_T + AM_YIELD] += 1.0
        return -1, baby
    if baby >= 0:
        s.aim_tot[AIM_INFANT * N_AIM_T + AM_YIELD] += 1.0
    return item, -1


@njit(cache=True)
def process_births(step, s, fp, ip):
    n = s.x.shape[0]
    nb = 0
    if ip[Q_PASSIVE] != 0:
        return 0
    brain = ip[Q_REPRO_BRAIN] != 0
    sx = s.sex_p
    sex_on = sx[SX_ON] != 0.0
    hu = s.hum_p
    hon = hu[HU_ON] != 0.0
    preg_on = hon and hu[HU_PREG_ON] != 0.0
    lact_on = hon and hu[HU_LACT_ON] != 0.0
    rep_any = preg_on or lact_on or (hon and hu[HU_CARRY_ON] != 0.0)
    mated = np.zeros(n if sex_on else 1, dtype=np.bool_)    # 이 스텝에 짝지은 수컷(한 스텝에 한 번)
    cand = np.empty(16, dtype=np.int64)
    cd = np.empty(16, dtype=np.float64)
    free = 0
    if rep_any:
        nb = _repro_tick(step, s, fp, ip, nb)       # 인간 재료 번식: 출산 · 유산 · 젖 · 표지(잉태는 아래 번식 루프)
    # 훑는 시작 칸을 스텝마다 바꾼다. 늘 0번 칸부터 훑으면 빈 칸이 모자랄 때(상한 포화)
    # 낮은 칸의 부모만 번식해서 칸 번호가 혈통처럼 이어진다(독립 검토 2026-11-04).
    start = int(u01(ip[Q_SEED], S_BIRTH_ORDER, step, 0) * n)
    hu = s.hum_p
    hum_fert = hu[HU_ON] != 0.0 and (int(hu[HU_SW]) & SW_FERT) != 0     # 인간 재료 — 몸의 번식 창(hum_fertile)
    fec = hu[HU_FECUND]
    fec_on = hu[HU_ON] != 0.0 and 0.0 < fec < 1.0                       # 인간 재료 — 주기당 잉태 확률(hum_fecund < 1일 때만 · 스텝당 값으로 실려 온다)
    fgc = int(hu[HU_FECUND_GENE]) - 1                                   # 인간 재료 — 잉태 확률 유전 형질(hum_fecund_gene): 뇌 2.0 유전자 줄 안의 칸 번호(−1 = 안 씀)
    fgene = fec_on and fgc >= 0 and s.b2g.shape[1] > fgc
    fgex = hu[HU_FECUND_EXP]
    for q in range(n):
        i = start + q
        if i >= n:
            i -= n
        if not s.alive[i] or s.birth_step[i] == step:
            continue
        if sex_on and s.sex[i] == 2:
            continue                # 수컷은 혼자 못 낳는다(암컷이 고른 짝으로만 아비가 된다)
        if preg_on and s.hm_link[i] > 0:
            continue                # 임신 중에는 다시 잉태하지 않는다(한 번에 한 태아)
        if s.energy[i] < fp[P_E_REPRO] or s.age[i] < ip[Q_REPRO_MIN_AGE]:
            continue
        if brain and s.act[i, ACT_REPRO] <= 0.0:
            continue
        if brain and sx[SX_GATE_COL] > 0.0:
            # repro_gate_min: 기저핵의 번식 통로 문이 열려 있어야 한다(명령 = 문 × 제안이라 위 부호 판정에는 문이 안 닿는다)
            if s.b2[i, int(sx[SX_GATE_COL]) - 1] < sx[SX_GATE_MIN]:
                s.gate_tot[0] += 1.0
                continue
            s.gate_tot[1] += 1.0
        if hum_fert:
            # 번식 창: 사춘기 앞 · 폐경 뒤는 0, 사이에서 번식력의 확률로만(0 < f < 1일 때만 난수 S_HUM_FERT를 뽑는다). 이음: 번식 가지의 수유 무월경은 이 번식력과 곱으로
            fert = fertility(s.age[i], s.sex[i] if sex_on else 0, hu)
            if fert <= 0.0:
                continue
            if fert < 1.0 and u01(ip[Q_SEED], S_HUM_FERT, step, s.ids[i]) >= fert:
                continue
        if fgene:
            # 암컷 자신의 주기당 잉태 확률 유전자를 스텝당 확률로(같은 난수 S_HUM_FECUND · 같은 호출 순서 — 고정 값 대신 개체 값만 다르다)
            if u01(ip[Q_SEED], S_HUM_FECUND, step, s.ids[i]) >= 1.0 - (1.0 - s.b2g[i, fgc]) ** fgex:
                continue
        elif fec_on and u01(ip[Q_SEED], S_HUM_FECUND, step, s.ids[i]) >= fec:
            continue                # 이 스텝에는 잉태가 안 된다(주기당 잉태 확률 · 번식 창 · 수유 무월경과 곱)
        if lact_on and s.hm_lsuck[i] > 0 and hu[HU_LACT_AMEN] > 0.0:
            # 수유 중 번식력↓(수유 무월경): 지난 hum_dry_y 안에 젖을 물렸으면 잉태 확률 × (1 − hum_lact_amen). 난수 rng 69
            # 이음: 몸 가지의 번식 창(위)과 곱 — 따로 뽑은 난수 둘이라 잉태 확률 = 번식력 × (1 − hum_lact_amen)
            if u01(ip[Q_SEED], S_HUM_LACT, step, s.ids[i]) >= 1.0 - hu[HU_LACT_AMEN]:
                continue
        mate = -1
        if sex_on and s.sex[i] == 1:
            m = _find_mates(s, i, step, fp, ip, mated, cand, cd)
            if m == 0:
                s.sex_tot[ST_NOCAND] += 1.0
                continue
            s.sex_tot[ST_CAND1 + (m if m < 4 else 4) - 1] += 1.0
            pk, is_top = _choose_mate(s, i, step, fp, ip, cand, m)
            mate = cand[pk]
            if m > 1:
                s.sex_tot[ST_MULTI] += 1.0
                if (sx[SX_CHOICE] != 0.0 or sx[SX_SC_COL] > 0.0) and is_top:
                    s.sex_tot[ST_TOP] += 1.0
        while free < n and (s.alive[free] or s.egg_t[free] != 0):    # 알(egg_t > 0) · 태아(egg_t = −1)인 칸은 빈 칸이 아니다
            free += 1
        if free >= n:
            s.counters[C_BLOCKED] += 1
            if mate >= 0:
                s.sex_tot[ST_BLOCKED] += 1.0
            continue
        e_child = 0.0
        if not preg_on:
            # 임신이 켜지면 잉태 때 에너지를 안 뗀다(child_frac · birth_cost 길은 안 씀 — 태아 저장고가 맡는다)
            e_child = s.energy[i] * fp[P_CHILD_FRAC]
            cost = fp[P_BIRTH_COST]
            rest = s.energy[i] - e_child
            if cost > rest:
                cost = rest
            s.energy[i] = rest - cost
            s.ledger[L_BIRTH] += cost
        if mate >= 0:
            # 수컷은 짝짓기 값만 낸다(빈 칸을 확인한 뒤에 뗀다). 새끼 에너지 · birth_cost는 암컷이 냈다
            mc = sx[SX_MALE_COST]
            if mc > s.energy[mate]:
                mc = s.energy[mate]
            s.energy[mate] -= mc
            s.ledger[L_BIRTH] += mc
            if sx[SX_MATE_OXT] > 0.0:               # 짝짓기 → 두 쪽의 옥시토신(알아보게 하는 재료)
                s.nm[i, NM_OXT] += sx[SX_MATE_OXT] * (1.0 - s.nm[i, NM_OXT])
                s.nm[mate, NM_OXT] += sx[SX_MATE_OXT] * (1.0 - s.nm[mate, NM_OXT])
            mated[mate] = True
            s.counters[C_MATINGS] += 1
        if preg_on:
            _child(s, i, free, step, fp, ip, e_child, BIRTH_NATURAL, nb, mate, int(hu[HU_GEST]))     # 잉태: 태아 칸만 잡는다(출생은 _repro_tick이 기간 뒤에)
            s.hm_rtot[HRT_CONCEIVE] += 1.0
        else:
            _child(s, i, free, step, fp, ip, e_child, BIRTH_NATURAL, nb, mate)
            nb += 1
            if rep_any:
                _postpartum(s, i, free, hu)
    return nb


@njit(cache=True)
def sex_pass(s, said_col):
    """유성생식 · 성선택의 스텝 일(순차, 행동이 정해진 뒤 · 이동 앞): ① 목소리 · 말 자취 voice_tr 갱신 — 낸 소리(ACT_SIG0 · ACT_SIG1의 양수 몫 평균)와
    말(said_col ≥ 0이면 b2의 그 칸이 0보다 크면 낱말을 냄)의 지수 이동 평균 ② 수컷의 장식 유지비 orn_cost × orn²(장부 L_BASAL — 에너지가 느는 길이 아니다)."""
    sx = s.sex_p
    decay = sx[SX_VOICE_DECAY]
    orn_on = sx[SX_ORN_ON] != 0.0
    cost = sx[SX_ORN_COST]
    for i in range(s.alive.shape[0]):
        if not s.alive[i]:
            continue
        a0 = s.act[i, ACT_SIG0]
        a1 = s.act[i, ACT_SIG1]
        v = 0.0
        if a0 > 0.0:
            v += 0.5 * a0
        if a1 > 0.0:
            v += 0.5 * a1
        if said_col >= 0 and s.b2[i, said_col] > 0.0:
            v += 1.0
        s.voice_tr[i] = decay * s.voice_tr[i] + (1.0 - decay) * v
        if orn_on and s.sex[i] == 2 and s.orn[i] > 0.0:
            c = cost * s.orn[i] * s.orn[i]
            s.energy[i] -= c
            s.ledger[L_BASAL] += c


@njit(cache=True)
def sex_init_alive(s, ip, do_sex, do_orn, do_pref):
    """꺼진 장치를 갈라 켜는 순간(World.set_config) 산 개체를 맞춘다: do_sex면 반반으로 성 배정(개체 id 키), do_orn이면 orn = |N(0, σ)|, do_pref면 선호 = N(0, σ)."""
    seed = ip[Q_SEED]
    sx = s.sex_p
    for i in range(s.alive.shape[0]):
        if not s.alive[i]:
            continue
        aid = s.ids[i]
        if do_sex:
            if u01(seed, S_SEX, aid, 0) < 0.5:
                s.sex[i] = 1
            else:
                s.sex[i] = 2
        if do_orn:
            s.orn[i] = abs(sx[SX_INIT_SIGMA] * normal(seed, S_ORNAMENT, aid, 0))
        if do_pref:
            s.pref_orn[i] = sx[SX_INIT_SIGMA] * normal(seed, S_ORNAMENT, aid, 1)
            s.pref_voice[i] = sx[SX_INIT_SIGMA] * normal(seed, S_ORNAMENT, aid, 2)


@njit(cache=True)
def neutral_init_alive(s, ip, k0):
    """중립 표지 칸 k0 이후를 산 개체에게 N(0, 1)로 뿌린다(개체 id · 칸 키)."""
    seed = ip[Q_SEED]
    for i in range(s.alive.shape[0]):
        if s.alive[i]:
            for k in range(k0, s.neu.shape[1]):
                s.neu[i, k] = normal(seed, S_NEUTRAL, s.ids[i], 2 * k)


@njit(cache=True)
def _nth_alive(s, r):
    n = s.x.shape[0]
    c = 0
    for i in range(n):
        if s.alive[i]:
            if c == r:
                return i
            c += 1
    return -1


@njit(cache=True)
def add_random_agent(s, step, fp, ip, kind, tag, stream, nb):
    """무작위 유전체 개체 하나를 빈 칸에 넣는다. 넣었으면 True."""
    n = s.x.shape[0]
    seed = ip[Q_SEED]
    j = -1
    for t in range(n):
        if not s.alive[t] and s.egg_t[t] == 0:
            j = t
            break
    if j < 0:
        return False
    aid = s.counters[C_NEXT_ID]
    s.counters[C_NEXT_ID] += 1
    px = u01(seed, stream, aid, 0) * fp[P_W]
    py = u01(seed, stream, aid, 1) * fp[P_H]
    hd = 6.283185307179586 * u01(seed, stream, aid, 2)
    _reset_body(s, j, aid, -1, 0, tag, step, px, py, hd, fp[P_E_START])
    s.ledger[L_INJECT] += fp[P_E_START]
    random_genome(s, j, aid, fp, ip)
    sx = s.sex_p
    if sx[SX_ON] != 0.0:
        if u01(seed, S_SEX, aid, 0) < 0.5:
            s.sex[j] = 1
        else:
            s.sex[j] = 2
        if sx[SX_ORN_ON] != 0.0:
            s.orn[j] = abs(sx[SX_INIT_SIGMA] * normal(seed, S_ORNAMENT, aid, 0))
        if sx[SX_CHOICE] != 0.0:
            s.pref_orn[j] = sx[SX_INIT_SIGMA] * normal(seed, S_ORNAMENT, aid, 1)
            s.pref_voice[j] = sx[SX_INIT_SIGMA] * normal(seed, S_ORNAMENT, aid, 2)
    if sx[SX_NEU_N] > 0.0:
        for k in range(s.neu.shape[1]):
            s.neu[j, k] = normal(seed, S_NEUTRAL, aid, 2 * k)
    _log_birth(s, nb, aid, -1, step, 0, s.n_hidden[j], kind)
    return True


@njit(cache=True)
def populate_initial(s, n_init, max_age, fp, ip):
    seed = ip[Q_SEED]
    nb = 0
    for _ in range(n_init):
        if add_random_agent(s, 0, fp, ip, BIRTH_INITIAL, 0, S_INIT_POS, nb):
            nb += 1
    # 처음 무리가 한꺼번에 늙어 죽지 않게 나이를 흩어 놓는다
    n = s.x.shape[0]
    for j in range(n):
        if s.alive[j]:
            s.age[j] = int(u01(seed, S_INIT_AGE, s.ids[j], 0) * 0.5 * max_age)
    return nb


@njit(cache=True)
def reseed(step, s, fp, ip, nb):
    """개체 수가 하한 아래면 채운다. 살아 있는 개체가 있으면 그중 무작위 하나의 변이 복제본을,
    아무도 없으면 무작위 유전체를 넣는다. 넣은 수를 돌려준다."""
    added = 0
    if ip[Q_PASSIVE] != 0:
        return 0
    n = s.x.shape[0]
    seed = ip[Q_SEED]
    while s.counters[C_NALIVE] < ip[Q_MIN_AGENTS]:
        na = s.counters[C_NALIVE]
        if na > 0:
            i = _nth_alive(s, int(u01(seed, S_RESEED, step, added) * na))
            j = -1
            for t in range(n):
                if not s.alive[t] and s.egg_t[t] == 0:
                    j = t
                    break
            if i < 0 or j < 0:
                break
            s.ledger[L_INJECT] += fp[P_E_START]
            _child(s, i, j, step, fp, ip, fp[P_E_START], BIRTH_RESEED, nb + added)
            s.counters[C_BIRTHS] -= 1
            s.n_off[i] -= 1
        elif not add_random_agent(s, step, fp, ip, BIRTH_RESEED, 0, S_RESEED, nb + added):
            break
        s.counters[C_RESEED] += 1
        added += 1
    return added


# ---- 대조 실행 ----
@njit(cache=True)
def passive_events(step, s, fp, ip, n_births, n_deaths):
    """기록된 출생·사망 횟수를 무작위 개체에 적용한다(선택 없는 대조)."""
    seed = ip[Q_SEED]
    n = s.x.shape[0]
    nd = 0
    nb = 0
    for k in range(n_deaths):
        na = s.counters[C_NALIVE]
        if na <= 1:
            break
        i = _nth_alive(s, int(u01(seed, S_PASSIVE, step, 2 * k) * na))
        if i < 0:
            break
        _remove(s, i, DEATH_PASSIVE, step, False, nd, ip[Q_FIELD_CAP])
        s.counters[C_DEATH_PASSIVE] += 1
        nd += 1
    for k in range(n_births):
        na = s.counters[C_NALIVE]
        if na <= 0 or na >= n:
            break
        i = _nth_alive(s, int(u01(seed, S_PASSIVE, step, 2 * k + 1) * na))
        j = -1
        for t in range(n):
            if not s.alive[t] and s.egg_t[t] == 0:
                j = t
                break
        if i < 0 or j < 0:
            break
        s.ledger[L_INJECT] += fp[P_E_START]
        _child(s, i, j, step, fp, ip, fp[P_E_START], BIRTH_PASSIVE, nb)
        nb += 1
    return nb, nd


# ---- 점검용 ----
@njit(cache=True)
def totals(s):
    """(살아 있는 수, 개체 에너지 합, 먹이 수, 먹이 에너지 합)"""
    na = 0
    ea = 0.0
    for i in range(s.x.shape[0]):
        if s.alive[i]:
            na += 1
            ea += s.energy[i]
    nf = 0
    ef = 0.0
    for j in range(s.fx.shape[0]):
        if s.f_alive[j]:
            nf += 1
            ef += s.f_energy[j]
    return na, ea, nf, ef


# ---- 재난 (각본) ----
# 이 아래는 각본(scenario.py)이 쓰는 커널이다. 파일 위쪽의 import 줄을 건드리지 않으려고 여기서 불러온다.
from .rng import S_SCENARIO  # noqa: E402


@njit(cache=True)
def strike(step, s, fp, ip, x, y, radius, kill_prob, burn_food, stream_seed, nd):
    """운석: (x, y)를 중심으로 반지름 radius인 원 안의 개체를 kill_prob 확률로 죽이고,
    burn_food면 원 안의 먹이도 없앤다. 세계가 반대편으로 이어지므로 거리는 가까운 쪽으로 잰다.

    사라진 에너지(개체의 남은 에너지, 먹이의 에너지)는 모두 장부의 L_LOST에 적는다.
    사망 기록은 dbuf의 nd번 줄부터 쓰고, 죽은 수를 돌려준다.
    누가 죽는지는 (씨앗, 개체 id, stream_seed)만으로 정해진다(칸 번호·스레드 수와 무관).
    prange를 쓰지 않는 순차 커널이다(상태 묶음을 거쳐 배열에 쓴다).
    """
    seed = ip[Q_SEED]
    w = fp[P_W]
    hgt = fp[P_H]
    r2 = radius * radius
    killed = 0
    for i in range(s.x.shape[0]):
        if not s.alive[i]:
            continue
        ddx = _wdiff(s.x[i] - x, w)
        ddy = _wdiff(s.y[i] - y, hgt)
        if ddx * ddx + ddy * ddy > r2:
            continue
        if kill_prob < 1.0 and u01(seed, S_SCENARIO, s.ids[i], stream_seed) >= kill_prob:
            continue
        _remove(s, i, DEATH_DISASTER, step, False, nd + killed, ip[Q_FIELD_CAP])
        s.counters[C_DEATH_DISASTER] += 1
        killed += 1
    if burn_food:
        for j in range(s.fx.shape[0]):
            if not s.f_alive[j]:
                continue
            ddx = _wdiff(s.fx[j] - x, w)
            ddy = _wdiff(s.fy[j] - y, hgt)
            if ddx * ddx + ddy * ddy > r2:
                continue
            if s.f_kind[j] == KIND_BUSH:
                # 덤불 칸은 남는다: 든 양만 사라진다(장부 L_LOST)
                s.ledger[L_LOST] += s.f_energy[j]
                s.bush_tot[BT_LOST] += s.f_energy[j]
                s.f_energy[j] = 0.0
                continue
            if is_tool(s.f_kind[j]):
                continue    # 도구는 사라지지 않는다(운석에도 남는다)
            _drop_food_slot(s, j, ip[Q_FIELD_CAP])
            s.ledger[L_LOST] += s.f_energy[j]
    return killed
