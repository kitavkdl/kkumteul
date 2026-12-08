"""뇌 2.0 "가" 단계의 틀: 배치표 · 설정 묶음 · 몸 신호 묶음 · 개체 한 스텝.

개체마다의 뇌 상태는 한 줄짜리 벡터 둘이다. 평생 상태 `b2`(float32 (max_agents, NB))와 유전자 `b2g`(float32 (max_agents, NG)).
어느 칸이 무엇인지는 배치표 `L`(int64, 저장 안 함)이 정하고, 설정은 제 묶음 `P`(float64, 저장 안 함)에 둔다.
부위(brain2_core.py)는 모두 "한 개체의 줄만 만지는" numba 함수라서 세계 갈고리와 시험 틀(brain2_lab.Lab)이 같은 함수를 부른다.

규칙은 kernels.py와 같다: 난수는 rng의 상태 없는 해시만, fastmath 없음, 에너지 값은 s.energy에서 빼는 동시에 장부에 적는다.
`P_*`·`Q_*`(kernels)·`F_*`·`I_*`(stages)는 칸을 늘리지 않는다. 숫자는 모두 임시 결정이고 config.py의 `brain2_*`에 있다.

블록 덧붙이는 법(뒤 조각이 따른다)
  K_이름 = _state_block("이름", "길이 식")                       # 상태 블록: 목록 뒤에 덧붙고, K_이름은 L 안의 칸 번호다
  G_이름 = _gene_block("이름", "길이 식", 새, 넘, σ, 아래, 위)   # 유전자 블록
  읽는 법(numba 안): b[L[K_이름] : L[K_이름] + 길이]
  길이 식은 dims의 열쇠와 정수의 덧셈 · 곱셈 · 괄호("NC*NX" · "NX + NK" · "NS*(NK+7)")다.
  **블록 등록은 이 파일 맨 아래의 `from . import brain2_core` 줄 위에 둔다**(부위 파일이 이 파일의 K_·G_ 상수를 불러 쓰기 때문).
"""
import ast
import math

import numpy as np
from numba import njit, prange

from .rng import S_B2_GENE as _S_B2_GENE, S_MUT_B2 as _S_MUT_B2, laplace as _rng_laplace, normal as _rng_normal, u01 as _rng_u01

from .config import (ACT_ATTACK, ACT_CARRY, ACT_DEPOSIT, ACT_GIVE, ACT_REPRO, ACT_SIG0, ACT_THRUST, ACT_TURN, BIN_PAIN,
                     BIN_SPIN, BIN_FATIGUE, BIN_TEMP, BOUT_JAW, BOUT_SPARE, IN_HEAR, N_INTERNAL, N_TASTE_IN,
                     TASTE_VAL, TASTE_VIS, N_TASTE_VIS, N_BRAIN_IN, NM_5HT, NM_CORT, NM_DA, NM_NA, NM_OXT)
from .lexicon import LEX_GAIN as _LEX_GAIN, N_WORDS

B2_VERSION = 21     # 배치가 바뀌면 올린다. L[0]에 실리고, 체크포인트의 것과 다르면 읽기를 거부한다(세계에 끼울 때 정한다)
B2_READABLE = (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21)    # 읽을 수 있는 체크포인트 버전: 3 → 4 → … → 18은 블록을 끝에만 덧붙였으므로 뒤를 채워 읽는다(World.load_arrays · checkpoint.load)

# ---- 크기 상수 ----
N_CH = 16           # 통로 수
N_LOOPS = 6         # 고리 수
N_WM = 4            # 작업 기억 칸 수
N_NM7 = 7           # 조절물질 수(몸의 다섯 + 아세틸콜린 · 아편계)
N_NK = 4            # 충동 수: 에너지 · 피로 · 체온 · 상처
N_CLK = 72          # 사건 시계 칸 수: 작업 기억 칸 4 × 양/음 2 × 바탕 6 + 보상 통로 4 × 6

# ---- 통로 16개와 고리(설계 6.2) ----
(CH_FWD, CH_BACK, CH_LEFT, CH_RIGHT, CH_STRIKE, CH_GRIP, CH_GIVE, CH_DEPOSIT,
 CH_JAW, CH_VOICE0, CH_VOICE1, CH_REPRO, CH_WM0, CH_WM1, CH_WM2, CH_WM3) = range(N_CH)
# 같은 몸 부위를 다투는 통로끼리 한 고리: 앞뒤 0 · 돌기 1 · 손 2 · 입 3 · 번식 4 · 앞이마 5
LOOP_OF = np.array([0, 0, 1, 1, 2, 2, 2, 2, 3, 3, 3, 4, 5, 5, 5, 5], dtype=np.int64)

# ---- 몸 신호 묶음 body(float64 (N_BI,)): 세계 갈고리는 s.*에서, Lab은 각본에서 채운다 ----
(BI_ENERGY,         # 에너지 ÷ 번식 문턱
 BI_FATIGUE,        # 근육 지친 몫 평균
 BI_TEMP,           # 적응 기준과의 온도 차
 BI_HURT,           # 상처
 BI_PAIN,           # 통증
 BI_ATE,            # 지난 스텝에 먹어 얻은 에너지 ÷ 번식 문턱
 BI_TOUCH,          # 닿음
 BI_LOST,           # 든 것 · 에너지의 까닭 모를 줄어듦(이 단계에서는 0)
 BI_NM0) = range(9)  # 몸의 호르몬 수치 다섯(도파민 · 세로토닌 · 노르아드레날린 · 옥시토신 · 코르티솔) — BI_NM0 ~ BI_NM0 + 4
BI_AGE = BI_NM0 + 5
# 인간 재료 — 호르몬(hum-horm)이 스텝 머리에 저장 칸에서 셈해 두는 몸 신호 셋(꺼져 있으면 0): 어미 냄새 쪽 돌기 충동의 방위 성분 둘(문 문턱을 미는 크기 · agent_post가 bg_step에 넘긴다) · 돌봄 보상(아편계 터짐 항)
BI_RFX_C = BI_AGE + 1
BI_RFX_S = BI_AGE + 2
BI_CARE = BI_AGE + 3
BI_ORX = BI_AGE + 4       # 굶주림 각성(오렉신 → 걷기 중추): 앞 통로의 문턱을 내리는 크기(호르몬 가지가 셈 · 꺼져 있으면 0)
BI_DISLIKE = BI_ORX + 1   # 지난 끼니가 독이었던 몫(taste_act_nolike · 꺼져 있으면 0) — 좋아함의 먹음 몫만 깎는다
N_BI = BI_DISLIKE + 1

# ---- 세계 배열 b2_tot(저장하지 않는 누계) 칸: 뇌 값을 갈래별로 ----
BT2_REST, BT2_ACT, BT2_PLAST, N_BT2 = range(4)

# ---- 스위치(병변 실험): L에 실린다. 이름 차례가 곧 L_SW0 이후의 칸 차례다 ----
SWITCHES = ("stem", "nm", "thal", "critic", "gate", "stn", "clock", "wm", "sleep", "amyg", "hipp", "sc", "replay", "replay_rem", "cb", "soc", "place", "sr",
            "ctx_w3", "ctx_inh", "ctx_nm", "ctx_wmg", "ctx_prune", "lang")

# ---- 배치표 L의 머리(버전 · dims · 스위치 열). 칸 번호는 이름 붙은 상수로만 읽는다 ----
(L_VERSION, L_H, L_NC, L_NWM, L_NM, L_NK, L_NS, L_NCLK, L_NX, L_NB, L_NG,
 L_SW_STEM, L_SW_NM, L_SW_THAL, L_SW_CRITIC, L_SW_GATE, L_SW_STN, L_SW_CLOCK, L_SW_WM, L_SW_SLEEP, L_SW_AMYG, L_SW_HIPP, L_SW_SC, L_SW_REPLAY, L_SW_REPLAY_REM,
 L_SW_CB, L_SW_SOC, L_SW_PLACE, L_SW_SR, L_SW_CTX_W3, L_SW_CTX_INH, L_SW_CTX_NM, L_SW_CTX_WMG, L_SW_CTX_PRUNE, L_SW_LANG) = range(35)
L_SW0 = L_SW_STEM
L_DIMS = ("H", "NC", "NWM", "NM", "NK", "NS", "NCLK", "NX")      # L_H부터 이 차례로 실린다
MAX_BLOCKS = 112                   # 상태 블록 · 유전자 블록이 각각 가질 수 있는 수(L 안에 자리를 미리 잡아 둔다). 조각 12가에서 상태 블록이 64를 채워 64 → 80, 조각 12나에서 84개가 되어 80 → 96, brain-innate(gate_e)에서 96개가 꽉 차 96 → 112(L은 저장 안 한다)
L_K0 = 35                          # 상태 블록 시작 칸들이 L_K0 + 블록 순서에 실린다
L_G0 = L_K0 + MAX_BLOCKS           # 유전자 블록 시작 칸들
N_L = L_G0 + MAX_BLOCKS

# ---- 설정 묶음 P(float64)의 칸: (이름, 읽을 설정 이름). 칸 번호는 _bq가 차례로 준다. 유전자인 값은 여기에 없고 gene_defaults가 읽는다 ----
_BQ: list[str] = []


def _bq(attr: str) -> int:
    _BQ.append(attr)
    return len(_BQ) - 1


BQ_ON = _bq("brain2_enabled")
BQ_SEED = _bq("seed")                        # 난수 해시의 씨앗(부위 함수가 rng를 부를 때)
BQ_IN0 = _bq("brain_in0")                    # 뇌 블록 입력 칸의 시작 번호(obs 안)
BQ_DRIVE_N = _bq("brain2_drive_n")
BQ_DRIVE_M = _bq("brain2_drive_m")
BQ_THAL_SIGMA = _bq("brain2_thal_sigma")
BQ_THAL_NA = _bq("brain2_thal_na_dishab")
BQ_THAL_ACH = _bq("brain2_thal_ach")              # 아세틸콜린이 문을 여는 세기(문 g = σ(편향 + c · 아세틸콜린))
BQ_THAL_CLOSE = _bq("brain2_thal_pain_close")     # 아편계 · 노르아드레날린 터짐이 통증 문을 닫는 세기
BQ_X_SIGMA = _bq("brain2_x_sigma")
BQ_CLK_BASES = _bq("brain2_clk_bases")
BQ_CLK_WIDTH = _bq("brain2_clk_width")
BQ_CLK_NOISE = _bq("brain2_clk_noise")
BQ_GAMMA_MAX = _bq("brain2_critic_gamma_max")
BQ_SCALE_FLOOR = _bq("brain2_critic_scale_floor")
BQ_GATE_WIDTH = _bq("brain2_gate_width")
BQ_THETA_PFC = _bq("brain2_gate_theta_pfc")
BQ_PFC_BURST = _bq("brain2_gate_pfc_burst")
BQ_EXPLORE = _bq("brain2_gate_explore")
BQ_EXPLORE_NA = _bq("brain2_gate_explore_na")
BQ_COST_REST = _bq("brain2_cost_rest")
BQ_COST_ACT = _bq("brain2_cost_act")
BQ_COST_PLAST = _bq("brain2_cost_plast")
BQ_WAKE_PAIN = _bq("brain2_sleep_wake_pain")      # 이 통증 이상이면 잠든 개체가 바로 깬다
BQ_NM_NA_PAIN = _bq("brain2_nm_na_pain")
BQ_NM_OPI_ATE = _bq("brain2_nm_opi_ate")
BQ_NM_OPI_TOUCH = _bq("brain2_nm_opi_touch")
BQ_NM_DECAY = _bq("brain2_nm_burst_decay")
BQ_NM_OPI_TAU = _bq("brain2_nm_opi_tau")
BQ_NM_ACH_AWAKE = _bq("brain2_nm_ach_awake")
BQ_NM_ACH_SWS = _bq("brain2_nm_ach_sws")
BQ_NM_ACH_REM = _bq("brain2_nm_ach_rem")
BQ_NM_RBAR_TAU = _bq("brain2_nm_rbar_tau")
BQ_NM_RBAR_LIFE = _bq("brain2_nm_rbar_life")
BQ_NM_STRESS_TAU = _bq("brain2_nm_stress_tau")
BQ_NM_DRIVE_GAIN = _bq("brain2_nm_drive_gain")
BQ_GATE_SLOPE = _bq("brain2_gate_slope")          # 문의 기울기 k(조각 5의 앞이마 문 셈도 쓴다)
BQ_WM_CLOSED = _bq("brain2_wm_closed")            # 앞이마 문 값이 이 아래면 작업 기억 칸에 새 값이 안 들어온다
BQ_WM_DA_W = _bq("brain2_wm_da_weight")           # 도파민 터짐(|DA|)이 앞이마 문을 여는 세기(노르아드레날린 터짐에 대한 비)
BQ_CLK_OPEN = _bq("brain2_clk_open")              # 칸 쓰기 몫이 이 위면 그 칸의 사건 시계가 다시 선다
BQ_CLK_EVENT = _bq("brain2_clk_event")            # 보상 통로 값의 오름분이 이 위인 스텝이 사건
BQ_OUT0 = _bq("body_out0")                        # 몸 출력 블록의 시작 칸(분비 출력 칸 = 이 칸 + BOUT_NM + 물질 번호)
BQ_SLEEP_BIAS = _bq("brain2_sleep_bias")          # 겉질의 잠 출력이 졸림 Z에 더하는 기울임의 크기
BQ_SLEEP_CTX = _bq("brain2_sleep_cortex")         # 수면 압력이 겉질 활동에 기대는 몫(0 = 지금 꼴)
BQ_GATE_FEAR = _bq("brain2_gate_fear")            # 두려움이 앞뒤 · 돌기 통로의 문턱을 올리는 세기
BQ_GATE_ATTACK = _bq("brain2_gate_attack")        # 공격 각성이 치기 통로의 문턱을 내리는 세기
BQ_GATE_DA_CLIP = _bq("brain2_gate_da_clip")      # 문의 배움이 읽는 도파민 신호 δ̃의 윗 · 아래 끝(선형 · 끝에서만 자른다)
BQ_GATE_ELIG = _bq("brain2_gate_elig_floor")     # 적격 흔적의 문 값 바닥(닫힌 문도 이만큼은 배운다)
BQ_PFC_LEARN = _bq("brain2_gate_pfc_learn")       # 앞이마 통로(작업 기억 칸)의 문도 Go/NoGo로 배우는가(꺼짐 = 타고난 꼴 그대로)
BQ_WM_SIGMA = _bq("brain2_wm_sigma")              # 새 개체의 작업 기억 읽기 무게 W를 뽑는 폭(init_agent)
BQ_DA_BASE_TAU = _bq("brain2_da_base_tau")        # 도파민 기준선(깔린 발화)이 δ̃를 따라가는 시간 상수(스텝). 0 = 기준선 없음(δ̃ 그대로)
BQ_DA_BASE_CLIP = _bq("brain2_da_base_clip")      # 기준선이 한 스텝에 따라가는 차의 윗 · 아래 끝(짧고 큰 터짐은 기준선을 못 옮긴다)
BQ_GATE_ELIG_ACT = _bq("brain2_gate_elig_act")   # 적격 흔적에 앞 스텝의 제안 크기(K_CH_U)를 곱하는 몫(0 = 옛 꼴)
# (음수 δ의 도파민 폭 κ_neg는 조각 5부터 유전자 G_CRITIC에 있다 — nm_step이 거기서 읽는다)
# 조각 8: 펼침 층 · 편도체(설계 8.0 · 8.1). 길이가 설정에 기대지 않는 값만 여기에 둔다(연결 표는 P가 아니라 b2_ex — expand_table)
BQ_AM_NEAR = _bq("brain2_amyg_near")
BQ_AM_FRAC = _bq("brain2_amyg_frac")
BQ_AM_NEIGH = _bq("brain2_amyg_neigh")
BQ_AM_CTX_FRAC = _bq("brain2_amyg_ctx_frac")
BQ_AM_CTX_TAU = _bq("brain2_amyg_ctx_tau")
BQ_AM_CTX_LIFE = _bq("brain2_amyg_ctx_life_tau")
BQ_AM_CTX_GAIN = _bq("brain2_amyg_ctx_gain")
BQ_AM_CTX_BIAS = _bq("brain2_amyg_ctx_bias")
BQ_AM_TRACE = _bq("brain2_amyg_trace")
BQ_AM_TRACE_MIN = _bq("brain2_amyg_trace_min")
BQ_AM_WMAX = _bq("brain2_amyg_wmax")
BQ_AM_W_LEAK = _bq("brain2_amyg_w_leak")
BQ_AM_E_LEAK = _bq("brain2_amyg_e_leak")
BQ_AM_REFR = _bq("brain2_amyg_refr")
BQ_AM_FACE_ON = _bq("brain2_amyg_face_on")
BQ_AM_NA = _bq("brain2_amyg_na")
# 조각 10: 해마(설계 8.2). 길이에 안 기대는 값만 여기에 둔다(칸 수 N_CA · N_EV는 상수)
BQ_HP_ACH = _bq("brain2_hipp_ach_nov")
BQ_HP_PRESS = _bq("brain2_hipp_fear_press")
BQ_HP_MATCH = _bq("brain2_hipp_ca2_match")
BQ_HP_CA_NEAR = _bq("brain2_hipp_ca2_near")
BQ_HP_CA_TAU = _bq("brain2_hipp_ca2_tau")
BQ_HP_EV_TAU = _bq("brain2_hipp_ev_tau")
BQ_HP_EV_FULL = _bq("brain2_hipp_ev_full")
BQ_HP_EV_SHARP = _bq("brain2_hipp_ev_sharp")
BQ_HP_EV_MIN = _bq("brain2_hipp_ev_min")
BQ_HP_EV_MERGE = _bq("brain2_hipp_ev_merge")
BQ_HP_W_CORTEX = _bq("brain2_hipp_w_cortex")
BQ_HP_W_SIG = _bq("brain2_hipp_w_sig")
BQ_HP_XBAR_TAU = _bq("brain2_hipp_xbar_tau")
BQ_HP_NOV_TAU = _bq("brain2_hipp_nov_tau")
BQ_HP_GATE_NOV = _bq("brain2_hipp_gate_nov")
BQ_HP_S_NOV = _bq("brain2_hipp_s_nov")
BQ_HP_REFR = _bq("brain2_hipp_refr")
# 조각 11: 되돌려 틀기(설계 9). 새 숫자는 모두 임시 결정(config.py의 brain2_replay_*)
BQ_RP_DRAIN = _bq("brain2_replay_drain")
BQ_RP_MIN = _bq("brain2_replay_min")
BQ_RP_PAIN = _bq("brain2_replay_pain")
# 조각 12가: 소뇌(설계 8.3). 새 숫자는 모두 임시 결정(config.py의 brain2_cb_*)
BQ_CB_FRAC = _bq("brain2_cb_frac")
BQ_CB_FAN = _bq("brain2_cb_fan")
BQ_CB_ETA = _bq("brain2_cb_eta")
BQ_CB_LEAK = _bq("brain2_cb_leak")
BQ_CB_RS_TAU = _bq("brain2_cb_rs_tau")
BQ_CB_FLOOR = _bq("brain2_cb_floor")
BQ_CB_SURP_ON = _bq("brain2_cb_surp_on")
BQ_CB_NA = _bq("brain2_cb_na")
BQ_CB_LOST_GAIN = _bq("brain2_cb_lost_gain")
BQ_CB_LOST_MIN = _bq("brain2_cb_lost_min")
BQ_CB_LOST_K = _bq("brain2_cb_lost_k")
BQ_CB_LOST_PAIN = _bq("brain2_cb_lost_pain")
BQ_CB_TOUCH_ON = _bq("brain2_cb_touch_on")
# 조각 13: 사회 예측(설계 8.4). 새 숫자는 모두 임시 결정(config.py의 brain2_soc_*)
BQ_SOC_FRAC = _bq("brain2_soc_frac")
BQ_SOC_FAN = _bq("brain2_soc_fan")
BQ_SOC_FAN_SIG = _bq("brain2_soc_fan_sig")
BQ_SOC_SIG_GAIN = _bq("brain2_soc_sig_gain")
BQ_SOC_ETA = _bq("brain2_soc_eta")
BQ_SOC_LEAK = _bq("brain2_soc_leak")
BQ_SOC_RS_TAU = _bq("brain2_soc_rs_tau")
BQ_SOC_FLOOR = _bq("brain2_soc_floor")
BQ_SOC_ON = _bq("brain2_soc_on")
BQ_SOC_NA = _bq("brain2_soc_na")
BQ_SOC_SAME = _bq("brain2_soc_same")
BQ_SOC_TRACE = _bq("brain2_soc_trace")
BQ_SOC_TRACK = _bq("brain2_soc_track")
# 조각 12나: 위치 어림 · 이어짐 지도(설계 8.2). 새 숫자는 모두 임시 결정(config.py의 brain2_place_* · brain2_sr_*)
BQ_PL_STEP = _bq("brain2_place_step")
BQ_PL_TURN = _bq("brain2_place_turn")
BQ_PL_NOISE_D = _bq("brain2_place_noise_dist")
BQ_PL_NOISE_T = _bq("brain2_place_noise_turn")
BQ_PL_MARK = _bq("brain2_place_mark")
BQ_PL_PULL = _bq("brain2_place_pull")
BQ_PL_GOOD = _bq("brain2_place_good_min")
BQ_PL_SIG_ONLY = _bq("brain2_place_sig_only")
BQ_PL_CTX = _bq("brain2_place_ctx")
BQ_PL_CTX_SIGMA = _bq("brain2_place_ctx_sigma")
BQ_PL_CTX_RANGE = _bq("brain2_place_ctx_range")
BQ_SR_ALPHA = _bq("brain2_sr_alpha")
BQ_SR_GAMMA = _bq("brain2_sr_gamma")
BQ_SR_MIN = _bq("brain2_sr_min")
BQ_SR_HOLD = _bq("brain2_sr_hold")
# 조각 14: 겉질 보강(설계 7절). 새 숫자는 모두 임시 결정(config.py의 brain2_ctx_*). 유전자인 값(이득 넷 · 배움 넷 · 가지치기 둘 · M)은 여기에 없다
BQ_CTX_GMAX = _bq("brain2_ctx_gain_max")
BQ_CTX_GATE_MIN = _bq("brain2_ctx_gate_min")
BQ_CTX_FAST_TAU = _bq("brain2_ctx_fast_tau")
BQ_CTX_FAST_CAP = _bq("brain2_ctx_fast_cap")
BQ_CTX_SLOW_CAP = _bq("brain2_ctx_slow_cap")
BQ_CTX_CAP_FLOOR = _bq("brain2_ctx_cap_floor")
BQ_CTX_TAG = _bq("brain2_ctx_tag")
BQ_CTX_CONS = _bq("brain2_ctx_consolidate")
BQ_CTX_BURST_REF = _bq("brain2_ctx_burst_ref")
BQ_CTX_BURST_DRAIN = _bq("brain2_ctx_burst_drain")
BQ_CTX_SLOW_LEAK = _bq("brain2_ctx_slow_leak")
BQ_CTX_SLEEP_FORGET = _bq("brain2_ctx_sleep_forget")
BQ_CTX_WM_SIGMA = _bq("brain2_ctx_wm_sigma")
BQ_CTX_MIG = _bq("brain2_ctx_mig")
BQ_CTX_PR_ROUNDS = _bq("brain2_ctx_prune_rounds")
BQ_CTX_PR_RATIO = _bq("brain2_ctx_prune_ratio")
BQ_CTX_USE_TAU = _bq("brain2_ctx_use_tau")
BQ_CTX_FAST_BUDGET = _bq("brain2_ctx_fast_budget")
BQ_CTX_SLOW_BUDGET = _bq("brain2_ctx_slow_budget")
BQ_CTX_ETA_FLOOR = _bq("brain2_ctx_eta_floor")
# 조각 15: 말 부위(설정 이름은 lang_* — 스위치만 brain2_lang)
BQ_LG_SAY = _bq("lang_say_tie")               # 타고난 짝(말하는 쪽): 뜻 m_k가 그 낱말을 미는 세기(0 = 이 짝만 끔)
BQ_LG_HEAR = _bq("lang_hear_tie")             # 타고난 짝(듣는 쪽): 떠올림의 세기에 곱하는 값(0 = 이 짝만 끔)
BQ_LG_THR = _bq("lang_gate_thr")              # 문을 지난 목소리 명령 |값|이 이 위일 때만 말한다
BQ_LG_ZMIN = _bq("lang_z_min")                # 가장 큰 z가 이 아래면 문이 열려도 말이 없다
BQ_LG_EVOKE = _bq("lang_evoke")               # 떠올림의 세기(감각 칸에 얹는 복사 = lang_hear_tie × 믿음 × 이 값)
BQ_LG_PUSH = _bq("lang_push")                 # no · yes가 운동 통로 문턱을 미는 크기
BQ_LG_TURN = _bq("lang_turn")                 # come · away가 돌기 명령에 더하는 기울임의 크기
BQ_LG_TURN_F = _bq("lang_turn_food")          # food · bush가 돌기 명령에 더하는 기울임의 크기(기본 0 = 안 함)
BQ_LG_DA = _bq("lang_da")                     # good · bad가 도파민 터짐에 더하는 크기(기본 0 = 안 함)
BQ_LG_ADAPT = _bq("lang_adapt")               # 낸 낱말의 적응이 오르는 크기
BQ_LG_ADAPT_DECAY = _bq("lang_adapt_decay")   # 적응이 스텝마다 남는 몫
BQ_LG_ETA = _bq("lang_eta")                   # 평생 배움의 빠르기(0 = 끔)
BQ_LG_ELIG = _bq("lang_elig")                 # 평생 배움의 적격 흔적이 스텝마다 남는 몫
BQ_LG_HEAR_ETA = _bq("lang_hear_eta")         # 듣는 쪽 평생 배움의 빠르기(0 = 끔 — 배움도 배운 떠올림도 없다)
BQ_LG_LEARN = _bq("lang_hear_learn")          # 배운 떠올림의 세기(× 믿음 × lang_evoke × V)
BQ_LG_CONTRAST = _bq("lang_hear_contrast")    # 듣는 쪽 평생 배움의 배경 대비(0 = 끔 — 옛 동작 · 1 = 배움 목표가 m_j − 평소 m의 평균)
BQ_LG_BAR_RATE = _bq("lang_hear_bar_rate")    # 평소 m 이동 평균 mbar의 스텝당 걸음
BQ_LG_HR = _bq("lang_hear_reward")            # 듣는 쪽 보상 배움의 빠르기(0 = 끔 — Q도 흔적도 쓰임도 없다)
BQ_LG_HR_WIN = _bq("lang_hear_reward_win")    # 보상 배움의 흔적 창(스텝)
BQ_LG_HR_GAIN = _bq("lang_hear_reward_gain")  # 배운 Q가 문 문턱을 미는 세기(0 = 배우기만 하고 안 쓴다)
BQ_LG_HR_ACT = _bq("lang_hear_reward_act")    # "그 행동을 했다"의 문턱(문 지난 명령 크기)
BQ_LG_HR_BAR = _bq("lang_hear_reward_bar")    # 평소 이득 이동 평균의 스텝당 걸음
BQ_LG_FOVEA = _bq("vision_fovea")             # 시야 칸을 사람 눈처럼 가르는 값(0 = 같은 폭 = 옛과 같다)
BQ_LG_FOV = _bq("vision_fov")                 # 시야각(떠올림이 말한 쪽 방위의 시야 칸을 고를 때)
BQ_LG_HEAR_R = _bq("hear_range")              # 듣는 반경(옛 신호와 같은 값)
BQ_LG_VRANGE = _bq("vision_range")            # 덤불이 보이는 거리
# 말 부위 둘째 묶음(설정 묶음의 맨 끝에 덧붙인다 — 앞 칸 번호를 안 바꾼다): 남 · 지난 일 · 앞일 · 약속을 말할 재료. 모두 기본 꺼짐
BQ_LG_THIRD = _bq("lang_third")               # 0/1: hit · give · eat · pain의 m을 시야 안 가장 가까운 남의 것으로(3인칭)
BQ_LG_MTAU = _bq("lang_m_tau")                # 0 = 끔. 사건 낱말 hit · give · eat · pain의 m을 지난 tau스텝 지수 이동평균으로("아까 쳤다")
BQ_LG_INTENT = _bq("lang_intent")             # 0/1: eat · hit · go · stop · give의 m을 문을 지나기 전 겉질의 제안(K_CH_U)으로(예고 · 위협 · 약속)
BQ_LG_BIND = _bq("lang_self_bind")            # 0 = 끔. 제가 낸 낱말을 N스텝 동안 제 떠올림에도 얹는다(말이 제 몸을 묶는 약한 약속)
# brain-innate(설정 묶음의 맨 끝에 덧붙인다): 두려움 방향 · 문 자격 흔적 · 놀람 되살림 — 모두 기본 꺼짐
BQ_FEAR_DIR = _bq("brain2_fear_dir")                  # 0/1: 두려움이 위협의 방위를 따라 통로를 닫고 여는가(물러나기)
BQ_GATE_ELIG_LAMBDA = _bq("brain2_gate_elig_lambda")  # 문 배움의 자격 흔적이 스텝마다 남는 몫(0 = 옛 한 스텝짜리)
BQ_AM_PH_NOW = _bq("brain2_amyg_ph_now")              # 놀람이 연합 가능성을 바로 되살리는 몫(0 = 옛 동작)
# 새 변이 모형(mut_model — mutate_genes_v2가 읽는다). 뜨거운 자리 · 칸의 눈금은 유전자 표 gt의 4 · 5행
BQ_MUT_MODEL = _bq("mut_model")               # 0 = 옛 식(mutate_genes) · 1 = 새 식(mutate_genes_v2)
BQ_MUT_RATE = _bq("mut_rate")                 # 칸 하나가 출생마다 변이할 확률 μ
BQ_MUT_SIZE = _bq("mut_size")                 # 변이 크기의 바탕(× 블록 σ 비율 × 칸의 눈금 × 라플라스)
BQ_MUT_HOT_MULT = _bq("mut_hot_mult")         # 뜨거운 칸의 변이율 배율
BQ_MUT_BASE_M = _bq("mut_base_m")             # 어미(무성 부모) 쪽 바탕 배율
BQ_MUT_BASE_F = _bq("mut_base_f")             # 아비 쪽 바탕 배율
BQ_MUT_AGE_M = _bq("mut_age_slope")           # 어미 쪽 부모 나이 기울기
BQ_MUT_AGE_F = _bq("mut_age_slope_f")         # 아비 쪽 부모 나이 기울기
BQ_MUT_LOF = _bq("mut_lof_bias")              # 기능 상실 쪽 쏠림 확률
BQ_MUT_RMIN = _bq("repro_min_age")            # 부모 나이 배율의 기준(번식 시작 나이)
BQ_GATE_REQ = _bq("brain2_gate_req")          # 기저핵 겨루기에서 딴 통로의 활성을 앞 스텝의 겉질 제안 크기로 무게 주는 몫(0 = 옛 꼴)
BQ_HP_AVER_FREE = _bq("brain2_hipp_aver_free")    # 개체 칸 값의 −쪽 몫 · 맞은 개체 칸의 세기는 옥시토신 곱 없이(곱 1) 쓴다(0 = 옛 꼴)
BQ_RP_N = _bq("brain2_replay_n")              # 느린파 잠 한 스텝에 되돌려 트는 칸 수(1 = 옛 꼴)
BQ_RP_PE = _bq("brain2_replay_pe")            # 칸 고르기 가중에 놀람(|값 − 비평가 예측|)을 얹는 몫(0 = 옛 꼴)
BQ_PL_VAL = _bq("brain2_place_val")            # 좋았던 곳 가까움 → 떠올린 값(비평가 V)에 얹는 세기(0 = 옛 꼴)
BQ_PL_VAL_SIGMA = _bq("brain2_place_val_sigma")  # 그 가까움의 폭(뇌 단위)
BQ_SC_FOOD = _bq("brain2_sc_food")            # 상구: 먹이가 가장 가까운 방위 칸도 후보(0 = 옛 꼴)
BQ_SC_HGAIN = _bq("brain2_sc_hunger_gain")    # 상구: 먹이 칸 두드러짐 × (1 + 이 값 × 허기)(0 = 옛 꼴)
BQ_SC_MIX = _bq("brain2_sc_orient_mix")       # 상구: 향하기 반사를 돌기 명령에 섞는다(0 = 옛 꼴 — 더한다)
BQ_CTX_HOMEO = _bq("brain2_ctx_homeo")        # 겉질 항상성: 은닉 뉴런으로 드는 ‖w_gen‖₂의 예산(0 = 옛 꼴 — 안 묶는다)
BQ_CTX_HOMEO_OUT = _bq("brain2_ctx_homeo_out")  # 겉질 항상성: 운동 제안 뉴런으로 드는 ‖Wout‖₂의 예산(0 = 옛 꼴)
BQ_SC_EDIBLE = _bq("brain2_sc_food_edible")   # 상구: 먹이 후보에서 돌 · 막대 · 빈 덤불을 뺀다(0 = 옛 꼴)
BQ_VIS_OCC = _bq("vision_body_occ")           # 몸이 가리는 각만큼만 가린다 → 상구도 한 칸의 먹이 · 개체를 따로 본다(0 = 옛 꼴)
BQ_SC_FVAL = _bq("brain2_sc_food_value")      # 상구: 먹이 칸에 w_amyg × 허기의 값 항(0 = 옛 꼴)
BQ_HORM_BRAIN = _bq("body_horm_brain")        # 세로토닌 · 코르티솔 → 치기 통로 문턱(0 = 옛 꼴 — body.py가 근육 명령에 곱한다)
BQ_HB_5HT = _bq("body_strike_5ht")
BQ_HB_CORT = _bq("body_strike_cort")
# 무뎌짐(설정 묶음의 맨 끝에 덧붙인다 — 모두 기본 꺼짐)
BQ_HAB_ACT = _bq("brain2_hab_act")              # 동작 무뎌짐이 통로 문턱을 올리는 세기(0 = 끔)
BQ_HAB_LIKE = _bq("brain2_hab_like")            # 좋아함 보상이 되풀이에 줄어드는 몫(0 = 끔)
BQ_HAB_TAU_UP = _bq("brain2_hab_tau_up")
BQ_HAB_TAU_REC = _bq("brain2_hab_tau_rec")
BQ_THAL_KFLOOR = _bq("brain2_thal_kappa_floor")  # 시상 감각 습관화 κ의 아래 끝(0 = 유전자 그대로)
BQ_THAL_KNEED = _bq("brain2_thal_kappa_need")    # 그 아래 끝을 몸의 모자람이 푸는 몫(0 = 옛 꼴)
BQ_HP_BLUR = _bq("brain2_hipp_blur")             # 흐린 기억: 이 닮음 이상이면 섞는다(0 = 옛 꼴 — 덮어쓴다)
BQ_HP_BLUR_VIVID = _bq("brain2_hipp_blur_vivid")
BQ_HP_BLUR_REF = _bq("brain2_hipp_blur_ref")
BQ_HP_BLUR_LO = _bq("brain2_hipp_blur_lo")
BQ_RP_CTX = _bq("brain2_replay_ctx")             # 복기가 겉질 되먹임 빠른 겹을 가르치는 빠르기(0 = 옛 꼴)
BQ_RP_REM_A = _bq("brain2_replay_rem_alpha")     # REM의 아픔 소거 빠르기(brain2_replay_rem이 켜졌을 때만)
# 조합 행동 ① × ②(주기 · 치기의 대상 고르기)
BQ_COMBO = _bq("aim_combo")
BQ_COMBO_ETA = _bq("aim_combo_eta")
BQ_COMBO_DECAY = _bq("aim_combo_decay")
BQ_COMBO_SD = _bq("aim_combo_sd")
BQ_SC_SOUND = _bq("brain2_sc_sound")             # 상구: 새로 커진 소리의 방위(0 = 끔)
BQ_SC_HITOUT = _bq("brain2_sc_hit_out")          # 상구: 시야 밖에서 맞은 쪽(0 = 끔)
BQ_HIT_HOLD = _bq("brain2_hit_hold")             # 시야 밖 맞음의 아픔이 남는 스텝(0 = 끔)
BQ_LAST = _bq("aim_last")
BQ_LAST_SIM = _bq("aim_last_sim")
BQ_HAND = _bq("aim_hand")
BQ_GRAB = _bq("aim_grab")
BQ_SC_WCORTEX = _bq("brain2_sc_w_cortex")        # 겉질 → 상구(0 = 끔)
BQ_SC_GAZE = _bq("brain2_sc_gaze")               # 시선 → 상구(0 = 끔)
BQ_TASTE_SC = _bq("taste_act_sc")                # 나쁜 맛 기억이 상구의 먹이 두드러짐을 깎는 몫(0 = 끔)
BQ_TASTE_VIS0 = _bq("taste_vis0")                # 물든 먹이 시야 첫 칸(obs 안 · −1 = 없음)
BQ_HURT_DECAY = _bq("brain2_hurt_decay")         # 충동이 읽는 독 아픔이 스텝마다 가라앉는 몫(0 = 끔: 한 스텝만)

# ---- 상태 · 유전자 블록 목록(조각마다 제 블록을 뒤에 덧붙인다) ----
STATE_BLOCKS: list[tuple[str, str]] = []
# (이름, 길이 식, 새 개체 기본값, 넘어온 개체 기본값, 변이 σ, 아래 끝, 위 끝). 기본값은 숫자 · 설정 이름(문자열) · 설정을 받는 함수 ·
# 블록 길이의 배열 가운데 하나. 개체마다 달리 뽑는 값(예: 작업 기억 읽기 가중치)은 기본값을 0으로 두고 출생 때(init_agent) 뽑는다
GENE_BLOCKS: list[tuple] = []


def _state_block(name: str, expr: str) -> int:
    """상태 블록을 목록 뒤에 덧붙이고 L 안의 칸 번호(K_이름)를 돌려준다."""
    pos = len(STATE_BLOCKS)
    assert pos < MAX_BLOCKS, "상태 블록이 너무 많다(MAX_BLOCKS를 올린다)"
    assert all(name != n for n, _ in STATE_BLOCKS), f"상태 블록 이름이 겹친다: {name}"
    STATE_BLOCKS.append((name, expr))
    return L_K0 + pos


def _gene_block(name: str, expr: str, fresh, migrated, sigma: float, lo: float, hi: float) -> int:
    """유전자 블록을 목록 뒤에 덧붙이고 L 안의 칸 번호(G_이름)를 돌려준다."""
    pos = len(GENE_BLOCKS)
    assert pos < MAX_BLOCKS, "유전자 블록이 너무 많다(MAX_BLOCKS를 올린다)"
    assert all(name != e[0] for e in GENE_BLOCKS), f"유전자 블록 이름이 겹친다: {name}"
    GENE_BLOCKS.append((name, expr, fresh, migrated, sigma, lo, hi))
    return L_G0 + pos


# ---- 조각 2: 뇌간 · 시상하부(설계 4.1 · 4.3 · 4.5) ----
# 블록 안의 칸 번호(b[L[K_이름] + 칸])
DR_NOW, DR_PREV = 0, 1                      # K_DRIVE: 충동 D(지금) · D(앞 스텝)+1 (0 = 아직 앞 스텝이 없음. 첫 스텝의 r_h를 0으로 두는 표지)
R_TOT, R_H, R_P, R_L = 0, 1, 2, 3           # K_REW: 타고난 보상 r · 항상성 r_h · 아픔 r_p · 좋아함 r_l
PS_A, PS_FEAR = 0, 1                        # K_PERSIST: 공격 각성 A · 두려움(이 단계에서는 0)
SL_S, SL_PSI, SL_ASLEEP, SL_COUNT, SL_STAGE = range(5)   # K_SLEEP: 압력 S · 위상 ψ · 잠들었는가 0/1 · 잠든 뒤 스텝 수 · 단계 0 깸/1 느린파/2 REM
W_PAIN, W_TONIC, W_LIKE, W_NOV = range(4)  # G_REW_W
(GS_TAU_W, GS_TAU_S, GS_THETA_ON, GS_THETA_OFF, GS_A_C, GS_A_N, GS_A_P, GS_A_H, GS_T, GS_T_U) = range(10)   # G_SLEEP
GP_TAU, GP_GAIN, GP_BASE = range(3)         # G_PERSIST: τ_A · k_A · 기준

K_DRIVE = _state_block("drive", "2")
K_REW = _state_block("rew", "4")
K_PAIN_PREV = _state_block("pain_prev", "1")
K_PERSIST = _state_block("persist", "2")
K_SLEEP = _state_block("sleep", "5")
# 겉질의 잠 출력(뜻대로 눕기): 조각 6의 motor_step이 앞 스텝에 적고 stem_step의 졸림 Z가 읽는다. 블록은 조각 2에서 미리 등록한다
K_SLEEP_BIAS = _state_block("sleep_bias", "1")

# 새 개체와 넘어온 개체의 기본값이 같다(설정점 · 무게 · 잠 · 지속 상태는 옛 뇌에 없던 것). σ · 끝은 블록 하나에 한 쌍이라 칸마다 다른 눈금은 쓸 때 묶는다
G_SETPOINT = _gene_block("setpoint", "NK", lambda c: [c.brain2_setpoint_energy, 0.0, 0.0, 0.0],
                         lambda c: [c.brain2_setpoint_energy, 0.0, 0.0, 0.0], 0.02, 0.0, 2.0)
G_DRIVE_W = _gene_block("drive_w", "NK", lambda c: [c.brain2_w_energy, c.brain2_w_fatigue, c.brain2_w_temp, c.brain2_w_hurt],
                        lambda c: [c.brain2_w_energy, c.brain2_w_fatigue, c.brain2_w_temp, c.brain2_w_hurt], 0.02, 0.0, 5.0)
G_REW_W = _gene_block("rew_w", "4", lambda c: [c.brain2_w_pain, c.brain2_w_tonic, c.brain2_w_like, c.brain2_w_nov],
                      lambda c: [c.brain2_w_pain, c.brain2_w_tonic, c.brain2_w_like, c.brain2_w_nov], 0.02, 0.0, 5.0)
_sleep_vals = lambda c: [c.brain2_sleep_tau_w, c.brain2_sleep_tau_s, c.brain2_sleep_on, c.brain2_sleep_off, c.brain2_sleep_a_c,
                         c.brain2_sleep_a_n, c.brain2_sleep_a_p, c.brain2_sleep_a_h, c.brain2_sleep_period, c.brain2_sleep_cycle]
G_SLEEP = _gene_block("sleep", "10", _sleep_vals, _sleep_vals, 0.02, 0.0, 2000.0)
_persist_vals = lambda c: [c.brain2_persist_tau, c.brain2_persist_gain, c.brain2_persist_base]
G_PERSIST = _gene_block("persist", "3", _persist_vals, _persist_vals, 0.02, 0.0, 1000.0)

# ---- 조각 3: 조절물질 핵(설계 4.4 · 6.1의 도파민 터짐) ----
NM_ACH, NM_OPI = 5, 6                        # 앞 다섯(NM_DA ~ NM_CORT)은 config.py의 번호. 아세틸콜린 · 아편계는 뇌가 갖는 깔림
DE_RAW, DE_TILDE = 0, 1                      # K_DELTA: δ · δ̃ = δ ÷ 눈금(조각 5의 bg_step이 쓴다. 조각 3의 nm_step은 δ̃만 읽는다)
RB_FAST, RB_LIFE = 0, 1                      # K_RBAR: 보상 빠르기의 느린 평균(깔린 도파민) · 그 평생 평균
AX_PAIN, AX_STRESS = 0, 1                    # K_NM_AUX: 통증의 앞 스텝 값(NA 터짐의 오름분 셈) · 느린 스트레스 적분

K_NM_BURST = _state_block("nm_burst", "NM")  # 터짐 일곱(이번 스텝 nm_step이 쓴다. 다음 스텝의 다른 부위가 읽는다)
K_NM_TONIC = _state_block("nm_tonic", "NM")  # 깔린 수치 일곱(앞 다섯 = 몸 수치의 사본 + 치우침 · 뒤 둘 = 아세틸콜린 · 아편계)
K_NM_PREV = _state_block("nm_prev", "NM")    # 터짐의 앞 스텝 값(stem_step의 r_l이 아편계의 오름분을 셀 때 쓴다)
K_RBAR = _state_block("rbar", "2")
K_NM_DRIVE = _state_block("nm_drive", "5")   # 몸의 분비샘에 더할 기울임 다섯(motor_step이 읽는다)
K_DELTA = _state_block("delta", "2")         # 조각 5의 bg_step이 채우는 칸. 그 전에는 0이다
K_NM_AUX = _state_block("nm_aux", "2")

G_NM_BIAS = _gene_block("nm_bias", "NM", "brain2_nm_bias", "brain2_nm_bias", 0.02, -1.0, 1.0)
G_NM_GAIN = _gene_block("nm_gain", "NM", "brain2_nm_gain", "brain2_nm_gain", 0.02, 0.0, 3.0)

# ---- 조각 4: 시상(설계 5.1) ----
# sense_groups의 줄 번호(묶음 이름이 아니라 감각 종류의 자리 — 어느 칸이 먹이인지는 안 적는다 ✱). 이득 행렬의 기본값(초파리 꼴: 허기가 냄새 · 맛을 키움)만 쓴다
SG_SMELL, SG_TASTE_VIS, SG_TASTE_VAL = 3, 5, 6
SG_BALANCE, SG_PROPRIO = 9, 10      # 평형(제 회전 · 제 가속 2칸) · 고유감각(근육 아홉의 지친 몫 + 온몸의 힘 10칸) — 소뇌(조각 12가)가 읽는다
TH_RHO, TH_KAPPA, TH_NORM, TH_BIAS, TH_FLOOR = range(5)    # G_THAL: 묶음마다 이 다섯 칸(묶음 m의 칸 = m * 5 + 위 번호)
N_TH = 5

K_ADAPT = _state_block("adapt", "NTH")           # 시상을 거치는 칸마다 적응 상태 a(묶음 차례대로 이어 붙임)
K_THAL_GATE = _state_block("thal_gate", "NS")    # 묶음마다 이번 스텝에 문이 통과시킨 몫(바닥 + (1 − 바닥) · g) ∈ [바닥, 1]
K_DRIVE_DEV = _state_block("drive_dev", "NK")    # 충동마다 |설정점 − 몸 값|(stem_step이 쓴다 — 시상의 이득이 읽는다)


def _thal_default(fresh: bool):
    def f(c):
        row = [c.brain2_thal_rho, c.brain2_thal_kappa if fresh else c.brain2_thal_kappa_mig,
               c.brain2_thal_norm if fresh else c.brain2_thal_norm_mig,
               c.brain2_thal_bias if fresh else c.brain2_thal_bias_mig, c.brain2_thal_floor]
        return np.tile(np.asarray(row, dtype=np.float64), len(sense_groups(c)))
    return f


def _thal_gain_default(fresh: bool):
    def f(c):
        m = np.zeros((len(sense_groups(c)), N_NK + N_NM7))
        if fresh:
            m[[SG_SMELL, SG_TASTE_VIS, SG_TASTE_VAL], 0] = c.brain2_thal_gain_taste    # 에너지 충동(0번) × 냄새 · 맛
        return m.reshape(-1)
    return f


G_THAL = _gene_block("thal", "NS*5", _thal_default(True), _thal_default(False), 0.02, -10.0, 10.0)
G_THAL_GAIN = _gene_block("thal_gain", "NS*(NK+7)", _thal_gain_default(True), _thal_gain_default(False), 0.02, -3.0, 3.0)

# ---- 조각 5: 기저핵 입력 x̂ · 작업 기억 칸 · 사건 시계 · 비평가(설계 6.0 · 6.1 · 7.3) ----
CR_ALPHA, CR_GAMMA, CR_LAMBDA, CR_KAPPA, CR_SCALE_TAU = range(5)    # G_CRITIC: α_v · γ₀ · λ · κ_neg · 보상 눈금의 시간 상수
WMG_D0, WMG_K, WMG_DA_OPT = range(3)                                # G_WM: d₀ · k · DA_opt
N_EVT = 4                                                           # 보상 통로 수: 먹이 · 아픔 · 뺏김 · 닿음
EV_ATE, EV_PAIN, EV_LOST, EV_TOUCH = range(4)                       # K_EVT_SIG의 앞 넷(이번 스텝 값) · 뒤 넷(앞 스텝 값)
N_BASE = 6                                                          # 사건 시계 한 줄의 가우스 바탕 수(칸 수 72의 근거 — brain2_clk_bases는 이 아래로만)

K_X = _state_block("x", "NX")                     # 이번 스텝의 x̂(= x ÷ (σ_x + Σx))
K_X_PREV = _state_block("x_prev", "NX")           # 앞 스텝의 x̂
K_WM = _state_block("wm", "NWM")                  # 작업 기억 칸 m(앞이마)
K_CLK = _state_block("clk", "NWM + 4")            # 사건 흔적 y: 작업 기억 칸 넷 · 보상 통로 넷
K_V_W = _state_block("v_w", "NX + NK")            # 비평가 가중치 v([x̂, 충동 모자람])
K_V_E = _state_block("v_e", "NX + NK")            # 적격 흔적 e
K_V_PREV = _state_block("v_prev", "1")            # 이번 스텝의 V(배움 전 가중치로 잰 값 — 관찰용)
K_REW_SCALE = _state_block("rew_scale", "1")      # 보상 크기의 아주 느린 평균(눈금)
K_DRV_PREV = _state_block("drv_prev", "NK")       # 앞 스텝의 충동 모자람(비평가의 앞 입력 — K_DRIVE_DEV는 stem_step이 덮는다)
K_EVT_SIG = _state_block("evt_sig", "8")          # 보상 통로 값 [이번 스텝 4 · 앞 스텝 4](agent_pre의 evt_step이 몸 신호에서 옮긴다 — bg_step은 body를 못 받는다)

_crit_vals = lambda c: [c.brain2_critic_alpha, c.brain2_critic_gamma, c.brain2_critic_lambda, c.brain2_critic_kappa_neg,
                        c.brain2_critic_scale_tau]
_wm_vals = lambda c: [c.brain2_wm_d0, c.brain2_wm_k, c.brain2_wm_da_opt]
_clk_vals = lambda c: [c.brain2_wm_rate0, c.brain2_wm_rate1, c.brain2_wm_rate2, c.brain2_wm_rate3] + [c.brain2_clk_rate_rew] * N_EVT

G_CRITIC = _gene_block("critic", "5", _crit_vals, _crit_vals, 0.02, 0.0, 5000.0)
G_WM = _gene_block("wm", "3", _wm_vals, _wm_vals, 0.02, 0.0, 5.0)
G_CLK_D = _gene_block("clk_d", "NWM + 4", _clk_vals, _clk_vals, 0.02, 0.3, 0.99)
# 읽기 가중치 W(칸 4 × 은닉)는 개체마다 N(0, brain2_wm_sigma)로 뽑는다 — 기본값은 0이고 출생 때 draw_wm_w가 채운다
G_WM_W = _gene_block("wm_w", "NWM*H", 0.0, 0.0, 0.05, -5.0, 5.0)

# ---- 조각 6: 행위자 — Go/NoGo 문 · 시상밑핵 · 버팀 · 운동핵(설계 6.2) ----
GT_ALPHA_G, GT_ALPHA_N, GT_SLOPE, GT_TAU_CH, GT_KAPPA, GT_K_RHO, GT_K_STN, GT_TAU_STN, GT_K_W, GT_K_H = range(10)   # G_GATE

K_GO = _state_block("go", "NC*NX")               # Go 가중치 G(통로 × 입력 x̂) — 통로 c의 줄은 [c * NX, (c + 1) * NX)
K_NOGO = _state_block("nogo", "NC*NX")           # NoGo 가중치 N
K_CH_A = _state_block("ch_a", "NC")              # 통로 활성의 새는 적분기(제 문 되먹임을 더하기 전의 값)
K_GATE = _state_block("gate", "NC")              # 이번 스텝의 문 g_c ∈ [0, 1]. 문 병변이면 늘 1
K_GATE_PREV = _state_block("gate_prev", "NC")    # 앞 스텝의 문(0 = 앞 스텝 없음 — 되먹임은 0.5로 친다. 저장할 때 아래를 1e-6으로 묶는다)
K_STN = _state_block("stn", "6")                 # 시상밑핵: 고리마다 지치는 몫 s(1 = 쌩쌩함. 출생 때 init_gate가 1로 둔다)
K_DW = _state_block("dw", "1")                   # 이번 스텝의 배움 값 Σ|ΔG| + |ΔN| + |Δv|(brain_cost의 c_plast가 곱한다)
K_ACT_SUM = _state_block("act_sum", "1")         # 이번 스텝의 활동 Σ|문 × 제안|(motor_step이 적는다 — brain_cost는 act를 못 받는다)
K_COST = _state_block("cost", "3")               # 이번 스텝의 뇌 값 [쉬는 값 · 활동비 · 배움 값](세계의 장부 칸 BT2_REST · ACT · PLAST가 읽는다)
K_CTX_ACT = _state_block("ctx_act", "1")         # 겉질 활동(평균 |h|)의 앞 스텝 값 — stem_step의 수면 압력이 읽는다(stem이 겉질보다 먼저 돈다)

_gate_vals = lambda c: [c.brain2_gate_alpha_g, c.brain2_gate_alpha_n, c.brain2_gate_slope, c.brain2_gate_tau_ch, c.brain2_gate_kappa,
                        c.brain2_gate_k_rho, c.brain2_gate_k_stn, c.brain2_gate_tau_stn, c.brain2_gate_k_w, c.brain2_k_h]


def _theta_default(fresh: bool):
    def f(c):
        th = np.full(N_CH, c.brain2_gate_theta if fresh else c.brain2_gate_theta_mig, dtype=np.float64)
        th[CH_WM0:CH_WM0 + N_WM] = c.brain2_gate_theta_pfc       # 앞이마 통로(작업 기억 칸)의 문턱은 새 · 넘어온 개체가 같다(g ≈ 0.05)
        return th
    return f


G_GO0 = _gene_block("go0", "NC", "brain2_gate_g0", "brain2_gate_g0", 0.02, 0.05, 10.0)      # G의 처음 값(곱셈 꼴 배움은 0에서 못 떠난다 — 1 언저리)
G_NOGO0 = _gene_block("nogo0", "NC", "brain2_gate_n0", "brain2_gate_n0", 0.02, 0.05, 10.0)
G_THETA = _gene_block("gate_theta", "NC", _theta_default(True), _theta_default(False), 0.02, -3.0, 3.0)
G_GATE = _gene_block("gate", "10", _gate_vals, _gate_vals, 0.02, 0.0, 50.0)

# ---- 조각 7: 세계에 끼우기 ----
K_HURT_LAST = _state_block("hurt_last", "1")     # 지난 스텝 끝에 본 독 아픔(s.hurt). body_sense가 같은 스텝 안에서 읽고 지우므로 스텝 끝 갈고리가 옮겨 적어 둔다(BI_HURT의 원천)
K_DA_BASE = _state_block("da_base", "1")         # 도파민 기준선: δ ÷ 눈금의 느린 평균(큰 차는 잘라서 따라간다). δ̃ = δ ÷ 눈금 − 이 값
K_CH_U = _state_block("ch_u", "NC")              # 통로마다 이번 스텝에 겉질이 낸 제안의 크기 ∈ [0, 1](motor_step이 문을 곱하기 전에 적는다 — 다음 스텝의 gate_learn이 "앞 스텝에 한 일"로 읽는다). 출력이 없는 통로(앞이마)는 1

# ---- 조각 8: 펼침 층(서명 구역) + 편도체(설계 8.0 · 8.1). 새 블록은 끝에만 덧붙인다(버전 3 줄이 버전 4 줄의 앞머리) ----
N_Z, N_ZS, N_ZO, N_ZH = 256, 160, 48, 48       # 펼침 층 256칸 = 서명 160 · 냄새 48 · 소리 48(이 조각은 서명 구역만 채운다)
N_CTX = 64                                       # 맥락 층 칸 수
N_US = 5                                         # US 통로: 아픔 · 먹이 · 뺏김 · 다정한 닿음 · 남의 아픔
US_PAIN, US_FOOD, US_LOST, US_TOUCH, US_OTHER = range(5)
N_SIG = 8                                        # 무늬 서명 차원(몸 쪽 감각)
SENS_PER = 14                                    # 몸 쪽 감각 묶음 sens의 길이 = 14 × 시야 칸 수 + 4: [가까움 S · 서명 8S · 표정 3S · 맞음 S+1 · 닿음 S+1 · 새 통증 2]
(AO_FEAR, AO_ATTR, AO_F0, AO_SURP, AO_RISE, AO_FOCUS, AO_FC, AO_ATT_C, AO_ATT_S, AO_US0, AO_DW, AO_FEAR_PREV) = (
    0, 1, 2, 7, 8, 9, 10, 11, 12, 13, 18, 19)    # K_AM_OUT: 두려움 · 끌림 · 통로 예측 5 · 놀람 |ε| · 두려움 오름분 · 주목 칸+1(0 = 없음) · 그 가까움 · 방위 cos · sin × 가까움 · US 5 · 이번 스텝 배움 값 · 앞 스텝 두려움
N_AO = 20
AP_ALPHA_E, AP_ALPHA_R, AP_ETA, AP_FLOOR = range(4)    # G_AM_PAR

K_AM_W = _state_block("am_w", "5*256")           # 연합 가중치 w(통로 × 펼침 층 칸)
K_AM_E = _state_block("am_e", "5*64")            # 소거의 억제 가중치 e(통로 × 맥락 칸)
K_AM_ASSOC = _state_block("am_assoc", "256")     # 1 − 연합 가능성(0 = 처음 값 1 — 출생 때 블록을 0으로 비우므로 거꾸로 적는다). 통로들이 함께 쓴다
K_AM_ZBAR = _state_block("am_zbar", "256")       # 단서 흔적 z̄(갈아 끼우는 꼴)
K_AM_ZS = _state_block("am_zs", "256")           # 이번 스텝의 단서 z_s(펼침 층 출력)
K_AM_ZLAST = _state_block("am_zlast", "256")     # 앞 스텝의 단서(단서가 꺼지는 스텝을 알아본다)
K_AM_ZCTX = _state_block("am_zctx", "64")        # 이번 스텝의 맥락 부호 z_ctx
K_AM_REFR = _state_block("am_refr", "5")         # 통로마다 US 뒤 남은 쉬는 스텝
K_AM_FPAIN = _state_block("am_fpain", "NSEC")    # 방위 칸마다 앞 스텝에 보인 표정의 통증 색(켜짐 = 오름분)
K_AM_CSLOW = _state_block("am_cslow", "NCI")     # 맥락 입력의 느린 평균
K_AM_CLIFE = _state_block("am_clife", "NCI")     # 맥락 입력의 제 평생 평균
K_AM_CAGE = _state_block("am_cage", "1")         # 맥락 입력을 본 스텝 수(0 = 아직 못 봤다)
K_AM_OUT = _state_block("am_out", "20")          # 편도체 출력 · 읽는 자리(AO_*)

# 새 개체와 넘어온 개체의 기본값이 같다(옛 뇌에 없던 것이라 "옛 뇌와 같게"를 따질 바가 없다)
_am_us_w = lambda c: [c.brain2_amyg_us_w, c.brain2_amyg_us_w, c.brain2_amyg_us_w, c.brain2_amyg_us_w, c.brain2_amyg_us_w_other]
_am_scale = lambda c: [c.brain2_amyg_scale_pain, c.brain2_amyg_scale_food, c.brain2_amyg_scale_lost, c.brain2_amyg_scale_touch,
                       c.brain2_amyg_scale_other]
_am_alpha = lambda c: [c.brain2_amyg_alpha, c.brain2_amyg_alpha_soft, c.brain2_amyg_alpha, c.brain2_amyg_alpha_soft, c.brain2_amyg_alpha]
_am_par = lambda c: [c.brain2_amyg_alpha_e, c.brain2_amyg_alpha_r, c.brain2_amyg_eta, c.brain2_amyg_floor]


def _am_out_default(c):
    """통로 × [두려움 → 문턱, 끌림 → 문턱]. 처음 값은 두려움 → 앞뒤 · 돌기 통로 brain2_gate_fear(조각 6의 굳기와 같은 꼴), 나머지 0. 치기를 삼가는지는 식이 아니라 진화와 배움이 정한다."""
    m = np.zeros((N_CH, 2))
    m[[CH_FWD, CH_BACK, CH_LEFT, CH_RIGHT], 0] = c.brain2_gate_fear
    m[CH_STRIKE, 0] = c.brain2_amyg_out_strike
    m[:, 1] = c.brain2_amyg_out_attract
    return m.reshape(-1)


G_AM_US = _gene_block("am_us", "5", _am_us_w, _am_us_w, 0.05, 0.0, 3.0)                 # US 통로 무게(0이면 그 통로는 무관심)
G_AM_SCALE = _gene_block("am_scale", "5", _am_scale, _am_scale, 0.05, 0.01, 20.0)       # US 눈금(몸이 겪은 양 ÷ 눈금 → [0, 1])
G_AM_ALPHA = _gene_block("am_alpha", "5", _am_alpha, _am_alpha, 0.05, 0.0, 1.0)         # 통로마다 배움 빠르기 α
G_AM_PAR = _gene_block("am_par", "4", _am_par, _am_par, 0.05, 0.0, 1.0)                 # α_e · α_r · η · 연합 가능성의 바닥
G_AM_OUT = _gene_block("am_out", "NC*2", _am_out_default, _am_out_default, 0.1, -3.0, 3.0)   # 두려움 · 끌림 → 통로 문턱

# ---- 조각 10: 해마(설계 8.2). 새 블록은 끝에만 덧붙인다(버전 3 · 4 줄이 버전 5 줄의 앞머리) ----
N_CA, CA_W = 8, 11            # 개체 칸(CA2): 칸 수 · 한 칸의 길이 — [열쇠 8(서명 부호의 켜진 칸 번호 + 1 · 0 = 빔) · 값 · 낯익음 · 세기]
CA_KEY, CA_VAL, CA_FAM, CA_STR = 0, 8, 9, 10
N_HEV, HEV_W = 8, 71            # 사건 칸: 칸 수 · 한 칸의 길이 — [열쇠 32 · 보상 · 아픔 · 상대 서명 8 · x̂의 두드러진 12칸(번호 + 1) · 그 값 12 · 열린 통로 4(번호 + 1) · 세기]
HEV_ZS_N, HEV_CTX_N, HEV_CX_N = 16, 8, 8       # 열쇠 = 서명 부호의 켜진 칸 16 · 맥락 층 켜진 칸 8 · 겉질 가장 센 8칸
HEV_KEY_N = HEV_ZS_N + HEV_CTX_N + HEV_CX_N     # 32
HEV_R, HEV_PAIN, HEV_SIG, HEV_X, HEV_XV, HEV_CH, HEV_STR = 32, 33, 34, 42, 54, 66, 70
N_HEV_X, N_HEV_CH = 12, 4
HP_ID_CTX, HP_ID_CX = N_ZS, N_ZS + N_CTX     # 열쇠 번호 공간: 서명 부호 1 ~ 160 · 맥락 161 ~ 224 · 겉질 225 ~(+ 칸 번호)
(HO_VAL, HO_FAM, HO_CASIM, HO_NOV, HO_NOV_SLOW, HO_GATE, HO_WROTE, HO_REC_R, HO_REC_P, HO_SIMMAX, HO_PRESS, HO_MW, HO_OXT,
 HO_SINCE, HO_NEV, HO_NCA, HO_DW, HO_FOCUS) = range(18)    # K_HP_OUT: 읽는 자리 — 주목 개체의 값 · 낯익음 · 개체 칸 닮음 · 낯섦 · 낯섦의 느린 평균 · 쓰기 문 합 · 이번 스텝에 사건을 썼나 ·
# 떠올린 보상 · 아픔 · 사건 칸 닮음 최댓값 · 두려움 누르는 곱 · 개체 칸 쓰기 곱 · 옥시토신 · 앞 사건 쓰기 뒤 스텝 수 + 1(0 = 아직 안 씀) · 쓰인 사건 칸 수 · 쓰인 개체 칸 수 · 이번 스텝 배움 값 · 주목 개체가 있나
N_HO = 20
HPP_THETA, HPP_OXT_FLOOR, HPP_CA_GAIN, HPP_FAM_GAIN = range(4)    # G_HP_PAR
HP_STR_MIN = 1e-3             # 세기가 이 이하면 빈 칸

K_HP_CA = _state_block("hp_ca", f"{N_CA * CA_W}")           # 개체 칸(CA2) 8 × 11
K_HP_EV = _state_block("hp_ev", f"{N_HEV * HEV_W}")           # 사건 칸 8 × 71
K_HP_CKEY = _state_block("hp_ckey", "8")                    # 앞 스텝 겉질의 가장 센 8칸(칸 번호 + 1 — agent_post가 쓰고 다음 스텝의 해마가 읽는다)
K_HP_XBAR = _state_block("hp_xbar", "NX")                   # x̂의 느린 평균(두드러진 칸을 가르는 기준)
K_HP_OUT = _state_block("hp_out", f"{N_HO}")                # 해마 출력 · 읽는 자리(HO_*)

_hp_par = lambda c: [c.brain2_hipp_theta, c.brain2_hipp_oxt_floor, c.brain2_hipp_ca_gain, c.brain2_hipp_fam_gain]
_hp_us = lambda c: [c.brain2_hipp_us_pain, c.brain2_hipp_us_food, c.brain2_hipp_us_lost, c.brain2_hipp_us_touch, c.brain2_hipp_us_other]


def _hp_out_default(c):
    """통로 × [꺼림(= −값) → 문턱, 호감(= +값) → 문턱, 낯익음 → 문턱]. 처음 값은 모두 0(설정으로 줄 수 있다) — 값이 −인 개체 앞에서 치기 · 다가가기를 삼가는지는 진화와 배움이 정한다."""
    m = np.zeros((N_CH, 3))
    m[CH_STRIKE, 0] = c.brain2_hipp_out_strike
    m[CH_FWD, 0] = c.brain2_hipp_out_fwd
    m[CH_FWD, 1] = c.brain2_hipp_out_like_fwd
    m[CH_STRIKE, 2] = c.brain2_hipp_out_fam_strike
    return m.reshape(-1)


G_HP_PAR = _gene_block("hp_par", "4", _hp_par, _hp_par, 0.05, 0.0, 3.0)          # 쓰기 문턱 · 개체 칸 옥시토신 바닥 · 값 쓰기 크기 · 낯익음 쓰기 크기
G_HP_US = _gene_block("hp_us", "5", _hp_us, _hp_us, 0.05, -3.0, 3.0)             # US 통로가 개체 칸 값에 싣는 부호 · 크기
_hp_out_sigma = lambda c: 0.0 if c.brain2_hipp_out_lock else 0.1                 # noqa: E731 — brain2_hipp_out_lock: 변이를 묶는다(처음 값 그대로 대물림)
G_HP_OUT = _gene_block("hp_out", "NC*3", _hp_out_default, _hp_out_default, _hp_out_sigma, -3.0, 3.0)   # 꺼림 · 호감 · 낯익음 → 통로 문턱

# ---- 조각 9: 상구(시개 — 설계 5.2). 새 블록은 끝에만 덧붙인다(버전 3 · 4 · 5 줄이 버전 6 줄의 앞머리) ----
N_SCO = 16                    # K_SC_OUT 길이
(SCO_WIN, SCO_SAL, SCO_GAP, SCO_INH, SCO_SHIFT, SCO_PREV, SCO_HOLD, SCO_NCAND, SCO_COS, SCO_SIN, SCO_PRE, SCO_TURN, SCO_AMYG,
 SCO_HIPP) = range(14)        # K_SC_OUT: 이긴 칸 + 1(0 = 없음) · 그 두드러짐(감점 뒤) · 2등과의 차(후보가 하나면 제 두드러짐) · 그 칸의 감점(0이면 뚫었거나 없음) · 시선이 바뀐 스텝인가 ·
# 앞 스텝 이긴 칸 + 1 · 같은 칸에 머문 스텝 수 · 후보 칸 수 · 이긴 칸의 방위 cos · sin · 감점 앞 두드러짐 · 이번 스텝 향하기 명령의 기울임 · 이긴 칸의 편도체 항 · 해마 항 (14 · 15는 자리만)
# 두드러짐 무게 SCW_*(G_SC_W의 칸): 가까움 · 움직임 · 맞은 방위 · 닿은 방위 · 남의 표정 통증 색 · 편도체 값 · 해마 개체 칸 |값| · 해마 낯섦 · 겉질의 내림(자리만)
(SCW_NEAR, SCW_MOVE, SCW_HURT, SCW_TOUCH, SCW_FACE, SCW_AMYG, SCW_HIPP, SCW_NOV, SCW_CORTEX) = range(9)
N_SCW = 9
SCO_FWIN = 14                 # K_SC_OUT의 14번 칸: 이긴 칸이 먹이만 보이는 칸이면 그 칸 + 1(그때 SCO_WIN은 0 — 개체를 읽는 편도체 · 사회 쪽은 주목 없음으로 지나간다 · brain2_sc_food 꺼짐이면 늘 0)
SCI_PEN, SCI_TAU = 0, 1       # G_SC_INH: 되돌아오기 억제의 감점 크기 · 가라앉는 시간 상수

K_SC_CPREV = _state_block("sc_cprev", "NSEC")    # 앞 스텝의 방위 칸 가까움(움직임 = 바뀜을 센다)
K_SC_INH = _state_block("sc_inh", "NSEC")        # 방위 칸마다 되돌아오기 억제의 감점(이긴 칸에 걸리고 시간이 가며 가라앉는다)
K_SC_SAL = _state_block("sc_sal", "NSEC")        # 읽는 자리: 방위 칸마다 이번 스텝의 두드러짐(감점 뒤 · 후보가 아닌 칸은 0)
K_SC_TOP = _state_block("sc_top", "NSEC")        # 겉질의 내림이 방위 칸에 싣는 몫 — 겉질 출력 칸을 늘릴 수 없어 지금은 아무도 안 쓴다(0). 쓰는 조각이 오면 여기를 채운다
K_SC_OUT = _state_block("sc_out", f"{N_SCO}")    # 상구 출력 · 읽는 자리(SCO_*)

_sc_w = lambda c: [c.brain2_sc_w_near, c.brain2_sc_w_move, c.brain2_sc_w_hurt, c.brain2_sc_w_touch, c.brain2_sc_w_face,
                   c.brain2_sc_w_amyg, c.brain2_sc_w_hipp, c.brain2_sc_w_nov, 0.0]   # 겉질 칸의 유전자는 0에서 — 설정값은 sc_top_write가 더한다
_sc_inh = lambda c: [c.brain2_sc_inh_pen, c.brain2_sc_inh_tau]
G_SC_W = _gene_block("sc_w", f"{N_SCW}", _sc_w, _sc_w, 0.05, 0.0, 5.0)                   # 두드러짐의 타고난 무게
G_SC_INH = _gene_block("sc_inh", "2", _sc_inh, _sc_inh, 0.05, 0.0, 50.0)                 # 되돌아오기 억제: 감점 크기 · 가라앉는 시간 상수
G_SC_ORIENT = _gene_block("sc_orient", "1", "brain2_sc_orient", "brain2_sc_orient", 0.05, 0.0, 1.0)   # 향하기 반사의 세기(0이면 없음)

# ---- 조각 11: 되돌려 틀기(잠 — 설계 9). 새 블록은 끝에만 덧붙인다(버전 3 ~ 6 줄이 버전 7 줄의 앞머리) ----
N_RPO = 12
(RPO_SLOT, RPO_DELTA, RPO_V, RPO_DW, RPO_VAL, RPO_STR, RPO_NELIG, RPO_N, RPO_IDLE, RPO_DRAIN, RPO_REM,
 RPO_STEPS) = range(12)    # K_RP_OUT: 이번 스텝에 튼 칸 + 1(0 = 안 틀었다) · 그 δ · 틀기 전 V(조각) · 이번 스텝 배움 값 · 칸의 값(min(보상, −아픔)) · 칸의 세기(틀기 전) · 틀 만한 칸 수 ·
# (누적) 튼 횟수 · 틀 칸이 없던 느린파 스텝 수 · 옮겨 간 세기의 합 · REM 스텝 수(brain2_replay_rem을 켰을 때만 셈 — 자리만) · 느린파 잠 스텝 수
RPP_ALPHA_C, RPP_ALPHA_G = 0, 1   # G_RP_PAR: 비평가의 빠르기 · 문의 빠르기(깬 때의 α_G · α_N에 곱하는 몫)

K_RP_CREDIT = _state_block("rp_credit", f"{N_HEV}")     # 칸 고르기의 외상(매끄러운 가중 순번 — 난수 없이 세기 × |값|에 비례해 돈다)
K_RP_OUT = _state_block("rp_out", f"{N_RPO}")            # 되돌려 틀기 읽는 자리(RPO_*)

_rp_par = lambda c: [c.brain2_replay_alpha_c, c.brain2_replay_alpha_g]
G_RP_PAR = _gene_block("rp_par", "2", _rp_par, _rp_par, 0.05, 0.0, 5.0)    # 되돌려 틀 때의 배움 빠르기(깬 때보다 작다)

# ---- 조각 12가: 소뇌(설계 8.3). 새 블록은 끝에만 덧붙인다(버전 3 ~ 7 줄이 버전 8 줄의 앞머리) ----
N_CBG = 128                   # 과립 칸 수(W는 과립 × 예측 칸이라 크게 안 잡는다)
N_CBY_FIXED = 15              # 예측 칸 수 = 15 + 시야 칸 수: 평형 2 · 닿음 1 · 아픔 1 · 고유감각 10 · 시야의 흐름(시야 칸마다) · 에너지 변화 1
N_CBO = 20
(CBO_SURP, CBO_SURP_MAX, CBO_ERR, CBO_OTHER_TOUCH, CBO_OTHER_PAIN, CBO_PAIN_EFF, CBO_TOUCH_SHARE, CBO_LOST, CBO_Y_TOUCH, CBO_Y_PAIN,
 CBO_P_TOUCH, CBO_P_PAIN, CBO_E_ERR, CBO_DW, CBO_N_LOST, CBO_N_OTHER, CBO_AGE, CBO_NACT) = range(18)
# K_CB_OUT: 놀람(|ε| ÷ 제 최근 크기의 제곱평균 제곱근) · 그 가장 큰 칸 · |ε|의 평균 · 남이 만든 닿음(y − ŷ의 +) · 남이 만든 아픔 · 편도체가 읽는 아픔(예측된 몫을 유전 몫만큼 뺀 것) ·
# 닿음 US에 곱하는 몫 · 뺏김(예측 못 한 에너지 줄어듦 — "공격 한 번 = 1" 눈금 · 남이 만든 닿음과 같은 스텝에만) · 닿음 y · 아픔 y · 예측한 닿음 · 예측한 아픔 · 에너지 변화의 오차 ε ·
# 이번 스텝 배움 값 · (누적) 뺏김이 선 횟수 · 남이 만든 닿음이 선 횟수 · 본 스텝 수 · 켜진 과립 칸 수
CBP_USE_PAIN, CBP_USE_TOUCH = 0, 1     # G_CB_USE: 아픔 · 닿음 US에서 예측된 몫을 빼는 정도(0 = 안 뺌 · 1 = 남이 만든 몫만)

K_CB_W = _state_block("cb_w", f"{N_CBG}*({N_CBY_FIXED}+NSEC)")      # 푸르키네 출력 가중치 W(과립 칸 × 예측 칸)
K_CB_Z = _state_block("cb_z", f"{N_CBG}")                            # 앞 스텝 끝에 만든 과립 부호 z(0/1 — 이번 스텝에 이것으로 배운다)
K_CB_YH = _state_block("cb_yhat", f"{N_CBY_FIXED}+NSEC")             # 앞 스텝 끝에 낸 예측 ŷ(이번 스텝의 감각에 대한 것)
K_CB_RS = _state_block("cb_rs", f"{N_CBY_FIXED}+NSEC")               # 칸마다 |ε|의 최근 크기(놀람의 분모)
K_CB_SIN = _state_block("cb_sin", "2*NSEC+12")                       # 이번 스텝에 적어 둔 감각 입력[시야 가까움 S · 그 변화 S · 고유감각 10 · 평형 2](cb_post가 읽는다)
K_CB_PREV = _state_block("cb_prev", "NSEC+3")                        # [앞 스텝 가까움 S · 앞 스텝 에너지 · 감각을 봤나 · 예측이 있나]
K_CB_OUT = _state_block("cb_out", f"{N_CBO}")                        # 소뇌 출력 · 읽는 자리(CBO_*)

_cb_use = lambda c: [c.brain2_cb_use_pain, c.brain2_cb_use_touch]
G_CB_USE = _gene_block("cb_use", "2", _cb_use, _cb_use, 0.05, 0.0, 1.0)    # 편도체가 읽는 아픔 · 닿음에서 소뇌가 예측한 몫을 얼마나 빼는가(유전)

# ---- 조각 13: 사회 예측(설계 8.4). 새 블록은 끝에만 덧붙인다(버전 3 ~ 8 줄이 버전 9 줄의 앞머리) ----
N_SOCG = 192                  # 과립 칸 수
N_SOCY = 6                    # 예측 칸 수: 움직임 셋(제 몸 기준 위치의 바뀜 x · y · 가까움의 바뀜) + 표정 색 셋
N_SOO = 24
(SOO_VIOL, SOO_VIOL_MAX, SOO_EXCESS, SOO_GATE, SOO_ERR, SOO_DW, SOO_SAME, SOO_HAS, SOO_OVERLAP, SOO_NACT) = range(10)
SOO_PRED0 = 10                # 10 ~ 15: 다음 스텝 예측 ŷ 여섯
(SOO_N_HAS, SOO_N_SAME, SOO_N_NEW, SOO_N_GONE, SOO_RUN, SOO_AGE) = range(16, 22)
# K_SOC_OUT: 기대 위반(칸마다 |ε| ÷ 제 최근 크기의 제곱평균 제곱근) · 그 가장 큰 칸 · 문턱 위 몫(터짐이 읽는다) · 행동에 잇는 신호(문턱 위 몫 ÷ 3, [0, 1] · 짧게 이어 줌) · |ε|의 평균 · 이번 스텝 배움 값 ·
# 오차를 센 스텝인가(같은 개체가 이어짐) · 주목 대상이 있나 · 앞 스텝 대상과 서명 부호가 겹친 몫 · 켜진 과립 칸 수 · 다음 스텝 예측 여섯 ·
# (누계) 대상이 있던 스텝 · 오차를 센 스텝 · 앞 대상과 다른 개체가 된 스텝 · 대상을 놓친 스텝 · 지금 같은 개체가 이어진 길이 · 본 스텝 수
SP_HAVE_PREV, SP_PX, SP_PY, SP_C, SP_HAVE_PRED = range(5)    # K_SOC_PREV: 앞 스텝에 대상이 있었나 · 그 제 몸 기준 위치 x · y · 가까움 · 예측이 있나

K_SOC_W = _state_block("soc_w", f"{N_SOCG * N_SOCY}")         # 푸르키네 출력 가중치 W(과립 칸 × 예측 칸)
K_SOC_Z = _state_block("soc_z", f"{N_SOCG}")                  # 앞 스텝 끝에 만든 과립 부호 z(0/1 — 이번 스텝에 이것으로 배운다)
K_SOC_ZS = _state_block("soc_zs", f"{N_ZS}")                  # 앞 스텝 주목 대상의 서명 부호(같은 개체인지 가른다)
K_SOC_YH = _state_block("soc_yhat", f"{N_SOCY}")              # 앞 스텝 끝에 낸 예측 ŷ
K_SOC_RS = _state_block("soc_rs", f"{N_SOCY}")                # 칸마다 |ε|의 최근 크기(기대 위반의 분모)
K_SOC_PREV = _state_block("soc_prev", "5")                    # SP_*
K_SOC_OUT = _state_block("soc_out", f"{N_SOO}")               # 사회 예측 출력 · 읽는 자리(SOO_*)


def _soc_out_default(c):
    """통로 × [기대 위반 → 문턱]. 처음 값은 모두 0(설정으로 줄 수 있다) — 평소와 다른 개체 앞에서 치기 · 다가가기를 삼가는지 · 더 하는지는 진화와 배움이 정한다."""
    m = np.zeros(N_CH)
    m[CH_STRIKE] = c.brain2_soc_out_strike
    m[CH_FWD] = c.brain2_soc_out_fwd
    return m


G_SOC_OUT = _gene_block("soc_out", "NC", _soc_out_default, _soc_out_default, 0.1, -3.0, 3.0)         # 기대 위반 → 통로 문턱
G_SOC_ASSOC = _gene_block("soc_assoc", "1", "brain2_soc_assoc", "brain2_soc_assoc", 0.05, 0.0, 3.0)   # 기대 위반 → 편도체 연합 가능성

# ---- 조각 12나: 위치 어림(경로 적분) · 이어짐 지도(후속 표상)(설계 8.2). 새 블록은 끝에만 덧붙인다(버전 3 ~ 9 줄이 버전 10 줄의 앞머리) ----
(PLS_X, PLS_Y, PLS_TH, PLS_PATH, PLS_NFIX, PLS_AGE) = range(6)
# K_PL_S: 위치 어림 p = (x, y)(뇌 단위 — 태어난 자리가 원점 · 처음 머리 방향이 x축) · 머리 방향 어림 θ(rad) · 마지막 표지(또는 출생) 뒤 걸은 거리 어림 · 표지로 당긴 횟수 · 본 스텝 수
PL_EW = 3                     # 사건 칸마다 위치 내용의 길이: [있나 0/1 · x · y](사건 칸 hp_ev와 같은 번호 — 칸이 덮이면 같이 덮인다)
(PLO_X, PLO_Y, PLO_TH, PLO_HAS, PLO_GX, PLO_GY, PLO_DIST, PLO_COS, PLO_SIN, PLO_R, PLO_SLOT, PLO_FIXED, PLO_PATH, PLO_N_FIX, PLO_AGE,
 PLO_NPL) = range(16)
N_PLO = 16
# K_PL_OUT: 위치 어림 x · y · 머리 방향 · "좋았던 곳"이 있나 · 그곳으로 가는 벡터(뇌 단위 · 어림 좌표) · 거리 · 그 방향(제 머리 방향 기준) cos · sin · 그곳의 보상 · 그 사건 칸 번호 ·
# 이번 스텝에 표지로 당겼나 · 마지막 표지 뒤 걸은 거리 · (누계) 당긴 횟수 · 본 스텝 수 · 위치가 적힌 사건 칸 수
N_SRO = 12
(SRS_PREV, SRS_GAP, SRS_V, SRS_VPREV, SRS_NUPD, SRS_NCLR) = range(6)
# K_SR_S: 앞 스텝의 "가장 닮은 칸" 번호 + 1(0 = 없음) · 알아보는 칸이 없던 스텝 수 · 지금 떠올린 값 · 앞 스텝의 떠올린 값(비평가가 V(앞)에 쓴다) · (누계) 표를 고친 횟수 · 행 · 열을 비운 횟수
(SRO_V, SRO_S, SRO_ROW, SRO_LINKED, SRO_DW, SRO_NUPD, SRO_NCLR, SRO_NSTATE, SRO_MAXLINK, SRO_AGE) = range(10)
# K_SR_OUT: 떠올린 값 Σⱼ M[s, j] · (칸 j의 보상) · 지금 가장 닮은 칸 번호(−1 = 없음) · 그 행의 합 · 그 칸에서 이어진 칸 수(M[s, j] > 0.01) · 이번 스텝 배움 값 Σ|ΔM| ·
# (누계) 표를 고친 횟수 · 행 · 열을 비운 횟수 · 표에 든 칸(행이 0이 아닌) 수 · M의 가장 큰 값 · 본 스텝 수

K_PL_S = _state_block("pl_s", "6")                                # 위치 어림 · 머리 방향 어림 · 걸은 거리(PLS_*)
K_PL_EV = _state_block("pl_ev", f"{N_HEV * PL_EW}")               # 사건 칸마다 그때의 위치 어림(PL_EW)
K_PL_OUT = _state_block("pl_out", f"{N_PLO}")                     # 위치 어림 읽는 자리(PLO_*)
K_SR_M = _state_block("sr_m", f"{N_HEV * N_HEV}")                 # 이어짐 지도 M(칸 i의 일 다음에 칸 j의 일이 얼마나 오는가의 할인된 기대 — 줄 i = [i * N_HEV, (i + 1) * N_HEV))
K_SR_S = _state_block("sr_s", "6")                                # 이어짐 지도의 상태(SRS_*)
K_SR_OUT = _state_block("sr_out", f"{N_SRO}")                     # 이어짐 지도 읽는 자리(SRO_*)

G_SR_GAIN = _gene_block("sr_gain", "1", "brain2_sr_gain", "brain2_sr_gain", 0.05, 0.0, 3.0)   # 이어짐 지도가 떠올린 값이 비평가의 V에 더해지는 무게

# ---- 조각 14: 겉질 보강(설계 7절 — 세 겹 가중치 · 억제 풀 · 조절물질 이득 · 작업 기억 이득 · 가지치기). 새 블록은 끝에만 덧붙인다(버전 3 ~ 10 줄이 버전 11 줄의 앞머리) ----
(CS_ACC, CS_NSKIP, CS_DW, CS_GAIN, CS_DIV, CS_GATE, CS_NTAG, CS_MOVED, CS_NPRUNED, CS_ROUND, CS_AGE, CS_INIT, CS_PINIT, CS_NLEARN, CS_NCONS, CS_FAST_ABS,
 CS_SLOW_ABS, CS_B) = range(18)
N_CS = 18
# K_CTX_S: 깨어 있는 동안 쌓인 터짐(|도파민| + 노르아드레날린 — 잠에서 옮기는 재료) · 배움 문이 닫혀 건너뛴 스텝 수(샘을 한꺼번에 걸 몫) · 이번 스텝의 배움 값 Σ|Δw_fast| + 옮긴 크기(brain_cost가 읽는다) ·
# (읽는 자리) 이번 스텝 뉴런 이득의 평균 · 억제 풀의 나누는 값 · 배움 문 값 · 지난 잠 스텝에 꼬리표가 붙어 있던 시냅스 수 · (누계) w_slow로 옮긴 크기 · 잘린 시냅스 수 · 가지치기를 마친 횟수 · 겉질 보강 커널이 본 스텝 수 ·
# 뉴런 눈금을 쟀나 0/1 · 가지치기 시작을 맞췄나 0/1 · (누계) 배운 스텝 수 · 옮긴 스텝 수 · (읽는 자리) 지난 배움 · 잠 스텝의 Σ|w_fast| · Σ|w_slow| · 지난 잠 스텝에 쓴 "터짐이 쌓인 몫"
(CG_INH, CG_NA, CG_ACH_IN, CG_ACH_REC) = range(4)          # G_CTX_GAIN: g_I · g_n · c_a · c_r
(CP_HEBB, CP_DA, CP_AGE_K, CP_AGE_TAU) = range(4)          # G_CTX_PLAST: 헤브 걸음 · 도파민 걸음 · 나이 문 κ · τ_c
(PRG_FRAC, PRG_END) = range(2)                             # G_CTX_PRUNE: 자르는 몫 · 끝나는 나이(스텝)

K_CTX_S = _state_block("ctx_s", f"{N_CS}")                 # 겉질 보강의 작은 상태 · 읽는 자리(CS_*)
K_CTX_SCALE = _state_block("ctx_scale", "2*H")             # 뉴런마다 [드는 |w_gen|의 평균(시냅스 위 끝의 눈금) · ‖w_gen‖₂(뉴런 예산의 눈금)] — w_gen은 평생 안 바뀌므로 처음 한 번 잰다
K_CTX_SLOW = _state_block("ctx_slow", "NIN*H + H*H")       # 굳은 겹 w_slow: 입력 → 은닉 [j * H + k] (j < NIN) 뒤에 은닉 → 은닉 [NIN * H + j * H + k]
K_CTX_USE = _state_block("ctx_use", "NIN*H + H*H")         # 시냅스마다 쓰임 |앞 × 뒤|의 느린 평균(≥ 0). 잘린 시냅스는 −1(가리개) — 같은 차례


def _ctx_gain_default(fresh: bool):
    def f(c):
        m = 1.0 if fresh else float(c.brain2_ctx_mig)       # 넘어온 개체는 0(옛 신경망과 같게) — brain2_ctx_mig로 올릴 수 있다
        return [c.brain2_ctx_g_inh * m, c.brain2_ctx_g_na * m, c.brain2_ctx_ach_in * m, c.brain2_ctx_ach_rec * m]
    return f


def _ctx_prune_default(fresh: bool):
    def f(c):
        m = 1.0 if fresh else float(c.brain2_ctx_mig)
        return [c.brain2_ctx_prune_frac * m, c.brain2_ctx_prune_end]
    return f


_ctx_plast = lambda c: [c.brain2_ctx_eta_hebb, c.brain2_ctx_eta_da, c.brain2_ctx_age_k, c.brain2_ctx_age_tau]   # noqa: E731
G_CTX_GAIN = _gene_block("ctx_gain", "4", _ctx_gain_default(True), _ctx_gain_default(False), 0.05, 0.0, 5.0)      # 억제 풀 g_I · 노르아드레날린 이득 g_n · 아세틸콜린 c_a · c_r
G_CTX_WM_M = _gene_block("ctx_wm_m", "NWM*H", 0.0, 0.0, 0.05, -5.0, 5.0)                                          # 작업 기억 → 뉴런 이득의 무게 M(칸 j × 은닉 k = [j * H + k] — 새 개체는 출생 때 개체마다 뽑는다)
G_CTX_PLAST = _gene_block("ctx_plast", "4", _ctx_plast, _ctx_plast, 0.05, 0.0, 5000.0)                            # 빠른 겹의 헤브 걸음 · 도파민 걸음 · 나이 문 κ · τ_c
G_CTX_PRUNE = _gene_block("ctx_prune", "2", _ctx_prune_default(True), _ctx_prune_default(False), 0.05, 0.0, 5000.0)   # 자르는 몫(쓸 때 0 ~ 0.9로 묶는다) · 끝나는 나이

# ---- 조각 15: 말 부위(낱말 표 lexicon.py). 새 블록은 끝에만 덧붙인다(버전 3 ~ 11 줄이 버전 12 줄의 앞머리) ----
N_LEMB_H, N_LEMB_O = 6, 4     # 들은 낱말 · 제 직전 낱말이 뇌 블록 입력에 실리는 칸 수(낱말 24 → 이 칸들로 가는 유전 가중치)
N_LS = 24
(LS_SAID, LS_HEARD, LS_H_COS, LS_H_SIN, LS_H_NEAR, LS_BUSH, LS_MINE, LS_VOICE, LS_ZMAX, LS_ZTRUE, LS_PUSH, LS_TURN, LS_ELIG_K, LS_ELIG_A,
 LS_N_SAID, LS_N_HEARD, LS_EV, LS_DW, LS_HT_K, LS_HT_A, LS_HR_K, LS_HR_B, LS_SB_K, LS_SB_N) = range(24)
# K_LANG_S: 이번(지난) 스텝에 낸 낱말 + 1(0 = 말 없음 — lang_post가 쓰고 다음 스텝의 제 뇌 입력 · 이웃의 듣기 · 말 값이 읽는다) · 들은 낱말 + 1(0 = 못 들음 — 세계의 hear_pass가 쓴다) ·
# 말한 쪽 방향(제 머리 방향 기준) cos · sin · 가까움(1 − 거리 ÷ 듣는 반경) · 가장 가까운 덤불의 가까움 · 제 것인가(덤불 주인 · 든 것 — 둘 다 hear_pass) ·
# (읽는 자리) 문 지난 목소리 명령의 크기 · 이긴 z · 그 가운데 타고난 짝의 몫 · 이번 스텝의 운동 통로 문턱 밀기(no +, yes − — _gate_loop이 읽는다) · 돌기 기울임(come · away — lang_post가 읽는다) ·
# 평생 배움의 적격 흔적: 낱말 + 1 · 크기 · (누계) 말한 횟수 · 들은 횟수 · (읽는 자리) 이번 스텝 떠올림의 세기 e · 평생 배움 값 · 들은 낱말 흔적(듣는 쪽 평생 배움 lang_hear_eta): 낱말 + 1 · 크기 · 보상 배움(lang_hear_reward): 이번 스텝에 들은 낱말 + 1(0 = 안 들음 · 잠 · 끔 — 문 문턱 밀기와 흔적 세우기가 읽는다) · 문 문턱을 미는 세기 = 믿음 × lang_hear_reward_gain ·
# 제 말 묶기(lang_self_bind): 묶인 낱말 + 1(0 = 없음) · 남은 스텝 수(lang_post가 말할 때 N으로 세우고 lang_evoke가 스텝마다 하나씩 줄인다)

K_LANG_S = _state_block("lang_s", f"{N_LS}")                # 말 부위의 작은 상태 · 읽는 자리(LS_*)
K_LANG_M = _state_block("lang_m", f"{N_WORDS}")             # 낱말마다 "참인 정도" m_k ∈ [0, 1](lang_sense · lang_post가 쓴다)
K_LANG_A = _state_block("lang_adapt", f"{N_WORDS}")         # 낱말마다 적응(방금 낸 낱말은 잠깐 덜 나온다)
K_LANG_W = _state_block("lang_w", f"{N_WORDS}*H")           # 평생 가중치 W(낱말 k × 은닉 j = [k * H + j] — lang_eta > 0일 때만 움직인다)
K_LANG_HS = _state_block("lang_hs", "H")                    # 직전에 말할 때의 겉질 h(적격 흔적의 앞쪽 인자)
K_LANG_V = _state_block("lang_v", f"{N_WORDS * N_WORDS}")    # 듣는 쪽 평생 행렬 V(들은 낱말 k × 뜻 낱말 j = [k * 24 + j] ∈ [0, 1] — lang_hear_eta > 0일 때만 움직인다. 유전 아님 · 태어날 때 0)
K_LANG_B = _state_block("lang_vbar", f"{N_WORDS}")         # 듣는 쪽 평소 m의 이동 평균 mbar_j(뜻 낱말 j · 평생 상태 · 유전 아님 · 태어날 때 0 — lang_hear_contrast > 0일 때만 움직인다)

# 듣는 쪽 보상 배움(lang_hear_reward): 개체마다 평생 표 Q[낱말 k, 행동 a] · 흔적 e[k, a](= [k * N_HR_A + a]) · 작은 상태 셋. 유전 아님 · 태어날 때 0.
# 행동 a = 기저핵 문의 통로 여덟 가운데 하나(앞 · 뒤 · 왼 · 오른 · 치기 · 들기 · 주기 · 턱 = 먹기) — 이산으로 셀 수 있는 운동 출력. 쓰임은 그 통로의 문 문턱이다(뇌 안 — 근육 직결 아님)
HR_CH = np.array([CH_FWD, CH_BACK, CH_LEFT, CH_RIGHT, CH_STRIKE, CH_GRIP, CH_GIVE, CH_JAW], dtype=np.int64)
HR_NAMES = ("fwd", "back", "left", "right", "strike", "grip", "give", "jaw")
N_HR_A = len(HR_CH)
(HG_BAR, HG_PREV, HG_INIT) = range(3)       # K_LANG_G: 평소 이득 이동 평균 · 앞 스텝의 누계 먹은 양 · 처음 본 뒤인가 0/1
HR_Q0, HR_E0, HR_G0 = 0, N_WORDS * N_HR_A, 2 * N_WORDS * N_HR_A      # 블록 안의 구간: Q[k, a] ∈ [−1, 1] · 흔적 e[k, a] ∈ [0, 1](낱말 k를 들은 스텝에 한 행동 a에 1 · 스텝마다 줄어든다) · 작은 상태(HG_*)
# 말 부위 둘째 묶음(버전 16 — 상태 블록이 96개로 꽉 차 보상 배움 블록 끝에 덧붙였다): 3인칭 · 지난 일 · 의도. 모두 꺼져 있으면 0 그대로다.
# 제 행동 hit · give(문 지난 명령 — 남이 3인칭으로 읽는다, lang_third일 때만 적는다) · 3인칭 m 넷(hit · give · eat · pain — 세계의 hear_pass가 시야 안 가장 가까운 남에게서 적는다) ·
# 사건 낱말의 지수 이동평균 넷(hit · give · eat · pain — lang_m_tau > 0일 때만) · 시야에 남이 있었는가 0/1(3인칭 — 통계용)
L2_OWN_HIT, L2_OWN_GIVE, L2_TH0, L2_EMA0, L2_SEEN = 0, 1, 2, 6, 10
N_L2 = 11
HR_L2 = 2 * N_WORDS * N_HR_A + 3              # lang_hr 블록 안에서 둘째 묶음이 시작하는 칸
K_LANG_H = _state_block("lang_hr", f"{HR_L2 + N_L2}")   # 듣는 쪽 보상 배움의 Q · 흔적 · 작은 상태 + 말 부위 둘째 묶음(상태 블록 칸이 96개로 꽉 차 하나로 묶었다)
B2_HR_TAIL = HR_L2                           # 보상 배움 칸 수 — 둘째 묶음 꼬리를 뺀 뒤 이 꼬리도 모두 0이면 상태 해시가 빼고 센다(꺼진 세계의 해시가 이 장치가 생기기 전과 같게)
B2_L2_TAIL = N_L2                            # 맨 끝 꼬리(둘째 묶음)의 칸 수 — 모두 0이면 상태 해시가 먼저 이 꼬리를 뺀다(보상 배움만 켠 세계의 해시가 버전 15와 같게)
assert STATE_BLOCKS[-1][0] == "lang_hr", "보상 배움 블록은 상태 블록의 맨 끝이어야 한다(새 블록은 이 뒤에 덧붙이고 B2_HR_TAIL을 손본다)"

_lang_sigma = lambda c: float(c.lang_w_sigma) if c.brain2_lang else 0.0       # noqa: E731 — 말 부위가 꺼진 세계에서는 변이도 없다(켜는 순간 처음 값 그대로)
_lang_sigma_s = lambda c: 0.05 if c.brain2_lang else 0.0                      # noqa: E731
G_LANG_TIE = _gene_block("lang_tie", f"{N_WORDS}", _LEX_GAIN, _LEX_GAIN, _lang_sigma_s, 0.0, 3.0)                # 타고난 짝의 이득(낱말마다 — 처음 값은 낱말 표)
G_LANG_TRUST = _gene_block("lang_trust", f"{N_WORDS}", "lang_trust", "lang_trust", _lang_sigma_s, 0.0, 3.0)      # 믿음(낱말마다 — 떠올림에 곱한다 · 0이면 귀를 닫는다)
G_LANG_SAY = _gene_block("lang_say", f"{N_WORDS}*H", 0.0, 0.0, _lang_sigma, -3.0, 3.0)                           # 겉질 h → 낱말(마음대로 고르는 길 — 처음 값 0)
G_LANG_IN = _gene_block("lang_in", f"{N_WORDS * N_LEMB_H}", 0.0, 0.0, _lang_sigma, -3.0, 3.0)                    # 들은 낱말 → 뇌 블록 입력 6칸(처음 값 0)
G_LANG_OWN = _gene_block("lang_own", f"{N_WORDS * N_LEMB_O}", 0.0, 0.0, _lang_sigma, -3.0, 3.0)                  # 제 직전 낱말 → 뇌 블록 입력 4칸(처음 값 0)
G_LANG_DIR = _gene_block("lang_dir", "1", "lang_dir_gain", "lang_dir_gain", _lang_sigma, -3.0, 3.0)              # 말한 쪽 방향(cos · sin × 가까움) → 뇌 블록 입력 2칸의 이득(처음 값 0)

# ---- brain-innate(버전 17): 문 자격 흔적(상태 블록) · 물러나기 세기(유전자 블록). 둘 다 줄 맨 뒤에 덧붙인다 — 꺼져 있으면 0이라 상태 해시가 빼고 센다(World.state_hash) ----
K_GATE_E = _state_block("gate_e", "NC*NX")     # 문 배움의 자격 흔적 e[통로 c × 입력 i = c * NX + i](brain2_gate_elig_lambda > 0일 때만 쓴다. 평생 상태 · 유전 아님)
# ---- 무뎌짐(버전 18): 통로마다 h_c(NC칸) + 좋아함 h_l(1칸). 상태 줄 맨 뒤 — 꺼져 있으면 0이라 상태 해시가 빼고 센다 ----
K_HAB = _state_block("hab", "NC+1")
_flee_default = lambda c: float(c.brain2_fear_flee) if c.brain2_fear_dir else 0.0      # noqa: E731 — 꺼진 세계에서는 0(해시 꼬리 · 옛 비트)
_flee_sigma = lambda c: 0.05 if c.brain2_fear_dir else 0.0                             # noqa: E731
G_AM_FLEE = _gene_block("am_flee", "1", _flee_default, _flee_default, _flee_sigma, 0.0, 5.0)   # 물러나기 세기(두려움 × 위협 방위 → 통로 문턱의 열고 닫는 크기)

# ---- 조합 행동(버전 19): 주기 · 치기마다 "어떤 이를 찾는가". 상태 · 유전자 블록 모두 줄 맨 뒤 — 꺼져 있으면 0이라 상태 해시가 빼고 센다 ----
# 특징 N_CF칸: 0 가까움(거리에서 직접) · 1 움직임 · 2 아파 보임 · 3 그 방위에서 맞음/닿음 · 4 두려움 · 5 끌림 · 6 기억의 값(±) · 7 낯익음. 동작 N_CACT: 0 주기 · 1 치기
N_CF, N_CACT = 8, 2
CB_DW, CB_E, CB_FEAT = 0, 16, 32     # K_COMBO 안: 배운 무게[동작 × 특징] · 고른 흔적[동작 × 특징] · 방위 칸마다 특징[칸 × 특징]
CG_W0, CG_M = 0, 16                  # G_COMBO 안: 타고난 무게[동작 × 특징] · 작업 기억이 바꾸는 몫[동작 × 작업 기억 칸 × 특징]
K_COMBO = _state_block("combo", "NSEC*8+32")
_combo_sigma = lambda c: 0.05 if c.aim_combo else 0.0                                  # noqa: E731
G_COMBO = _gene_block("combo", "NWM*16+16", 0.0, 0.0, _combo_sigma, -5.0, 5.0)          # 처음 값은 개체마다 뽑는다(draw_combo)

# ---- 조합 행동 둘째 묶음(버전 20): ④ 방금 그 상대 · ③ 손 고르기 · 붙잡기의 대상 무게. 둘 다 줄 맨 뒤 — 모두 0이면 상태 해시가 combo보다 먼저 뺀다. 작업 기억 칸은 넷(NWM = 4) ----
# K_COMBO2: 배운 몫 15칸 · 그 흔적 15칸(둘의 차례가 같다) · 붙든 서명 8 · 있음 1
C2_DW, C2_E, C2_SIG, C2_HAS = 0, 15, 30, 38
C2_LAST, C2_HAND, C2_GRAB = 0, 3, 7      # 배운 몫 안: "그 이" 무게[주기 · 치기 · 잡기] · 손에 든 종류[빈손 · 먹이 · 돌 · 막대기] · 잡기의 특징 8
# G_COMBO2: 타고남
G2_LAST0, G2_LASTM, G2_HOLD0, G2_HOLDM, G2_HAND, G2_GRAB0, G2_GRABM = 0, 3, 15, 16, 20, 24, 32
N_G_COMBO2 = 64
K_COMBO2 = _state_block("combo2", "39")
_combo2_on = lambda c: c.aim_last or c.aim_hand or c.aim_grab                           # noqa: E731
_combo2_sigma = lambda c: 0.05 if _combo2_on(c) else 0.0                                # noqa: E731
G_COMBO2 = _gene_block("combo2", "64", 0.0, 0.0, _combo2_sigma, -5.0, 5.0)              # 처음 값은 개체마다 뽑는다(draw_combo2)

# ---- fecund-gene(버전 21): 주기당 잉태 확률 유전자(hum_fecund_gene) — 줄 맨 뒤에 덧붙인다(상태 해시는 combo2보다 먼저 뺀다). 꺼진 세계에서는 처음 값 0 · σ 0 · 상태 해시가 빼고 센다(World.state_hash) ----
_fecund_default = lambda c: float(c.hum_fecund) if c.hum_fecund_gene else 0.0      # noqa: E731 — 처음 값 = 팔의 hum_fecund(꺼진 세계는 0)
_fecund_sigma = lambda c: 0.1 if c.hum_fecund_gene else 0.0                        # noqa: E731 — 임시 결정: σ = MUT_SIGMA_REF(0.1) = 다른 일반 블록과 같은 눈금(새 변이 모형에서는 눈금 = 처음 값 · 칸 변이 크기 mut_size × 0.22)
_fecund_lo = lambda c: 0.01 if c.hum_fecund_gene else 0.0                          # noqa: E731 — 꺼진 세계의 값 0이 끝 안에 들도록
G_FECUND = _gene_block("fecund", "1", _fecund_default, _fecund_default, _fecund_sigma, _fecund_lo, 0.95)   # 주기당 잉태 확률(0 < p < 1 안쪽으로 묶는다 — 번식 루프가 암컷 자신의 값을 스텝당 확률로 바꿔 쓴다)

GATE_MIN, GATE_MAX = 0.05, 10.0               # G · N의 아래 · 위 끝(설계 6.2: 위 끝에서 멈추고 보상이 돌아오면 다시 열린다)


@njit(cache=True)
def init_go_nogo(b, g, L):
    """갓 태어난 개체의 G · N = 유전자 처음 값(통로마다 한 값을 모든 입력 칸에). init_gate와 learn_off.reset이 부른다."""
    nx, nc = L[L_NX], L[L_NC]
    kg, kn, g0, n0 = L[K_GO], L[K_NOGO], L[G_GO0], L[G_NOGO0]
    for c in range(nc):
        gv = min(max(g[g0 + c], GATE_MIN), GATE_MAX)
        nv = min(max(g[n0 + c], GATE_MIN), GATE_MAX)
        for i in range(nx):
            b[kg + c * nx + i] = gv
            b[kn + c * nx + i] = nv


@njit(cache=True)
def init_gate(b, g, L):
    """태어난 개체(또는 넘어온 개체)의 문 상태: G · N = 유전자 처음 값(통로마다 한 값을 모든 입력 칸에) · 시상밑핵 s = 1. 나머지 평생 상태는 0.
    출생을 맡는 init_agent(조각 7)와 시험 틀(Lab)이 부른다."""
    init_go_nogo(b, g, L)
    for k in range(6):
        b[L[K_STN] + k] = 1.0


# ---- 뇌 블록 입력 40칸의 차례(obs[P[BQ_IN0] + 칸]). agent_pre 끝에서 채운다. 조각 2는 D · r · A · S, 뒤 조각이 제 칸을 채운다 ----
BIN2_D = 0              # 충동 D
BIN2_R = 1              # 앞 스텝의 타고난 보상 r
BIN2_BURST0 = 2         # 조절물질 터짐 일곱(2 ~ 8) — 조각 3
BIN2_TONIC0 = 9         # 깔린 수치 둘: 아세틸콜린 · 아편계(9 ~ 10) — 조각 3
BIN2_A = 11             # 공격 각성 A
BIN2_S = 12             # 수면 압력 S
BIN2_WM0 = 13           # 작업 기억 넷(13 ~ 16) — 조각 5
BIN2_FEAR = 17          # 두려움(편도체 — 조각 8)
BIN2_ATTR = 18          # 끌림(편도체)
BIN2_ATT_C = 19         # 주목 칸의 방위 cos × 가까움(상구의 임시 대역)
BIN2_ATT_S = 20         # 주목 칸의 방위 sin × 가까움
BIN2_HP_VAL = 21        # 주목 개체의 개체 칸 값 × 세기(해마 — 조각 10. 모르는 개체 · 안 보이면 0)
BIN2_HP_FAM = 22        # 주목 개체의 낯익음 × 세기
BIN2_HP_NOV = 23        # 낯섦(사건 칸 닮음이 낮을수록 1)
BIN2_HP_REC_R = 24      # 사건 칸에서 떠올린 보상
BIN2_HP_REC_P = 25      # 사건 칸에서 떠올린 아픔
BIN2_LANG_H0 = 26       # 들은 낱말의 유전 가중치 줄 여섯(26 ~ 31) — 조각 15(말 부위가 꺼져 있으면 0)
BIN2_LANG_O0 = 32       # 제 직전 낱말의 유전 가중치 줄 넷(32 ~ 35)
BIN2_LANG_DIR = 36      # 말한 쪽 방향 cos · sin × 가까움 × 유전 이득(36 ~ 37)
BIN2_USED = 38          # 쓰는 칸 수. 나머지는 0


# ---- 배치 ----
def sense_groups(cfg) -> np.ndarray:
    """시상을 거치는 감각 묶음(int64 (NS, 3): 시작 칸 · 길이 · 종류 0 보통/1 통증/2 큰 소리).
    시야는 채널마다 하나(방위 칸이 한 묶음), 듣기 · 냄새 · 닿음 · 맛(보이는 맛 · 입안의 맛 따로) · 몸 블록의 통증 · 온도 · 평형 ·
    고유감각 각각. 내부 상태 · 옛 호르몬 칸 · 친족 · 흔적 · 확장 · 규범 블록 · 뇌 블록은 시상을 안 거친다(옛 `Win`이 보던 뜻 그대로).
    감각 묶음은 배열의 이웃으로만 나눈다 — 어느 칸이 먹이인지 위험인지는 여기에 안 적는다(설계의 ✱)."""
    nsec = cfg.vision_sectors
    base = 2 * nsec                       # 내부 상태 여덟 칸의 시작(에너지 · 나이 · 앞 속도 · 옆 속도 · 닿음 · 먹음 · 냄새 · 상수)
    stage0 = base + N_INTERNAL            # 2~4단계 블록(호르몬 4 · 듣기 4 · 친족 · 이웃이 먹음 · 흔적 3)
    b0 = cfg.body_in0
    t0 = cfg.taste_in0
    assert N_TASTE_IN == TASTE_VAL + 2 and N_TASTE_VIS == TASTE_VAL - TASTE_VIS
    rows = [
        (0, nsec, 0), (nsec, nsec, 0),                 # 시야 두 채널
        (stage0 + IN_HEAR, 4, 2),                      # 듣기(신호 1 앞 · 뒤, 신호 2 앞 · 뒤) — 큰 소리로 깨는 묶음
        (base + 6, 1, 0),                              # 냄새
        (base + 4, 1, 0),                              # 닿음
        (t0 + TASTE_VIS, N_TASTE_VIS, 0),              # 보이는 맛(기억으로 물든 시야)
        (t0 + TASTE_VAL, 2, 0),                        # 입안의 맛(기억 값 둘)
        (b0 + BIN_PAIN, 1, 1),                         # 통증
        (b0 + BIN_TEMP, 1, 0),                         # 온도
        (b0 + BIN_SPIN, 2, 0),                         # 평형(제 회전 · 제 가속)
        (b0 + BIN_FATIGUE, 10, 0),                     # 고유감각(근육 아홉의 지친 몫 + 온몸의 힘)
    ]
    return np.array(rows, dtype=np.int64)


def brain_dims(cfg) -> dict:
    """블록 길이 식이 읽는 크기들. H 은닉 최대 · NC 통로 · NWM 작업 기억 칸 · NM 조절물질 · NK 충동 · NS 감각 묶음 · NCLK 시계 · NX 기저핵 입력."""
    h = int(cfg.h_max)
    groups = sense_groups(cfg)
    return {"H": h, "NC": N_CH, "NWM": N_WM, "NM": N_NM7, "NK": N_NK, "NS": len(groups), "NCLK": N_CLK,
            "NX": 2 * h + 2 * N_WM + 2 + N_CLK,
            "NTH": int(groups[:, 1].sum()),    # NTH: 시상을 거치는 감각 칸 수(L 머리에는 안 실린다 — 블록 길이 식만 읽는다)
            "NSEC": int(cfg.vision_sectors),   # 시야 칸 수(편도체의 표정 앞 값 칸)
            "NIN": int(cfg.n_in),              # 겉질 입력 칸 수(조각 14: 굳은 겹 · 쓰임 블록의 길이 — 입력 칸이 늘면 이 두 블록이 길어져 뒤 블록이 밀린다)
            "NCI": int(groups[2:, 1].sum())}   # 맥락 층이 읽는 칸 수 = 시야 둘을 뺀 감각 묶음의 칸 수


def _eval_len(expr: str, dims: dict) -> int:
    """길이 식("NC*NX" · "NX + NK" · "NS*(NK+7)" · "7")을 센다. 이름은 dims의 열쇠, 연산은 + · * · 괄호만 받는다."""
    def ev(node):
        if isinstance(node, ast.Expression):
            return ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name):
            if node.id not in dims:
                raise KeyError(f"길이 식에 모르는 이름: {node.id} (식: {expr})")
            return dims[node.id]
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Mult)):
            a, b = ev(node.left), ev(node.right)
            return a + b if isinstance(node.op, ast.Add) else a * b
        raise ValueError(f"길이 식이 읽을 수 없는 꼴: {expr}")
    n = ev(ast.parse(expr.strip(), mode="eval"))
    if n < 0:
        raise ValueError(f"길이가 음수다: {expr}")
    return int(n)


def block_table(cfg, genes: bool = False) -> dict:
    """블록 이름 → (시작 칸, 길이). genes=True면 유전자 줄, 아니면 상태 줄."""
    dims = brain_dims(cfg)
    out, col = {}, 0
    for e in (GENE_BLOCKS if genes else STATE_BLOCKS):
        n = _eval_len(e[1], dims)
        out[e[0]] = (col, n)
        col += n
    return out


def gene_cuts(cfg) -> np.ndarray:
    """유전자 블록 경계(int64): [블록 0의 시작, 블록 1의 시작, ..., 줄 끝]. 유성생식의 섞기(kernels.cross_b2g)가 블록 하나를 염색체 하나로 본다.
    길이가 0인 블록은 경계가 겹쳐 아무 일도 안 한다. 뇌 2.0이 꺼져 있으면 [0, 1](한 칸짜리 줄)."""
    dims = brain_dims(cfg)
    cuts, col = [], 0
    for e in GENE_BLOCKS:
        cuts.append(col)
        col += _eval_len(e[1], dims)
    cuts.append(max(col, 1))
    return np.array(cuts, dtype=np.int64)


def brain_layout(cfg) -> tuple:
    """(L, NB, NG). L은 int64: 머리(버전 · dims · NB · NG · 스위치 아홉) 뒤에 상태 블록 시작 칸들, 유전자 블록 시작 칸들.
    블록이 하나도 없어도 NB ≥ 1 · NG ≥ 1이다(배열이 0칸이 되지 않게)."""
    dims = brain_dims(cfg)
    L = np.zeros(N_L, dtype=np.int64)
    L[L_VERSION] = B2_VERSION
    for i, key in enumerate(L_DIMS):
        L[L_H + i] = dims[key]
    on = bool(cfg.brain2_enabled)
    for i, name in enumerate(SWITCHES):
        L[L_SW0 + i] = int(on and bool(getattr(cfg, "brain2_" + name)))
    nb = ng = 0
    for i, (_, expr) in enumerate(STATE_BLOCKS):
        L[L_K0 + i] = nb
        nb += _eval_len(expr, dims)
    for i, e in enumerate(GENE_BLOCKS):
        L[L_G0 + i] = ng
        ng += _eval_len(e[1], dims)
    nb, ng = max(nb, 1), max(ng, 1)
    L[L_NB], L[L_NG] = nb, ng
    return L, nb, ng


def pack_brain_params(cfg) -> np.ndarray:
    """뇌 2.0 설정 묶음(float64). brain2_enabled가 꺼져 있어도 같은 모양이고 BQ_ON만 0이다."""
    return np.array([float(getattr(cfg, a)) for a in _BQ], dtype=np.float64)


def _default_of(v, cfg, n: int) -> np.ndarray:
    if callable(v):
        v = v(cfg)
    elif isinstance(v, str):
        v = getattr(cfg, v)
    return np.broadcast_to(np.asarray(v, dtype=np.float64), (n,))


def gene_defaults(cfg, fresh: bool) -> np.ndarray:
    """유전자 한 줄(float32 (NG,))의 기본값. fresh=True면 새 개체의 처음 값, False면 옛 세계에서 넘어온 개체의 값."""
    dims = brain_dims(cfg)
    parts = []
    for e in GENE_BLOCKS:
        n = _eval_len(e[1], dims)
        parts.append(_default_of(e[2] if fresh else e[3], cfg, n))
    out = np.concatenate(parts) if parts else np.zeros(0)
    pad = max(1, len(out)) - len(out)
    return np.concatenate([out, np.zeros(pad)]).astype(np.float32)


# ---- 산 개체의 유전자에 값을 써 넣는 길(갈래 때 — run branch --b2g-set) ----
CH_NAMES = ("fwd", "back", "left", "right", "strike", "grip", "give", "deposit", "jaw", "voice0", "voice1", "repro", "wm0", "wm1", "wm2", "wm3")
GENE_COL_NAMES = {"am_out": ("fear", "attract"), "hp_out": ("aver", "like", "fam"), "soc_out": ()}     # 통로 × 열 꼴 블록의 열 이름(칸 = 통로 × 열 수 + 열)


def resolve_gene_key(cfg, key: str) -> tuple:
    """"블록.통로.열"(예: am_out.strike.fear · hp_out.fwd.like · soc_out.strike) 또는 "블록.칸번호" · "블록"(블록 전체)을 (블록 이름, 칸 번호 배열(유전자 줄 안), 아래 끝, 위 끝)으로 푼다.
    통로 이름은 CH_NAMES. 열 이름은 GENE_COL_NAMES(열이 하나뿐인 soc_out은 통로만 쓴다)."""
    parts = key.strip().split(".")
    tab = block_table(cfg, genes=True)
    block = parts[0]
    if block not in tab:
        raise ValueError(f"모르는 유전자 블록: {block}(있는 것: {', '.join(tab)})")
    c0, n = tab[block]
    cols = GENE_COL_NAMES.get(block)
    if cols is not None and len(parts) >= 2:
        if parts[1] not in CH_NAMES:
            raise ValueError(f"모르는 통로 이름: {parts[1]}(있는 것: {', '.join(CH_NAMES)})")
        ch = CH_NAMES.index(parts[1])
        w = max(len(cols), 1)
        if cols:
            if len(parts) != 3 or parts[2] not in cols:
                raise ValueError(f"{block}은 열 이름이 필요하다: {block}.{parts[1]}.<{'|'.join(cols)}>")
            idx = ch * w + cols.index(parts[2])
        else:
            if len(parts) != 2:
                raise ValueError(f"{block}은 통로 이름만 쓴다: {block}.{parts[1]}")
            idx = ch
        sel = np.array([c0 + idx], dtype=np.int64)
    elif len(parts) == 2 and parts[1].lstrip("-").isdigit():
        i = int(parts[1])
        if not 0 <= i < n:
            raise ValueError(f"{block}의 칸 번호는 0 ~ {n - 1}: {i}")
        sel = np.array([c0 + i], dtype=np.int64)
    elif len(parts) == 1:
        sel = np.arange(c0, c0 + n, dtype=np.int64)
    else:
        raise ValueError(f"읽을 수 없는 유전자 이름: {key}")
    _, lo, hi = gene_bounds(cfg)
    return block, sel, float(lo[sel].max()), float(hi[sel].min())


@njit(cache=True)
def draw_wm_w(g, L, seed, key_id, sigma):
    """작업 기억 읽기 가중치 W(칸 4 × 은닉)를 개체마다 N(0, σ)로 뽑아 유전자 줄 g에 쓴다(출생 · 시험 틀이 부른다). 난수는 S_B2_GENE: (개체 id, 유전자 칸 번호)."""
    g0 = L[G_WM_W]
    n = L[L_NWM] * L[L_H]
    for i in range(n):
        g[g0 + i] = sigma * _rng_normal(seed, _S_B2_GENE, key_id, g0 + i)


@njit(cache=True)
def draw_combo(g, L, seed, key_id, sigma):
    """조합 행동의 타고난 무게(G_COMBO 전체)를 개체마다 N(0, σ)로 뽑는다. 난수는 S_B2_GENE: (개체 id, 유전자 칸 번호) — 제 블록의 칸이라 다른 뽑기와 안 겹친다."""
    g0 = L[G_COMBO]
    for i in range(16 + 16 * L[L_NWM]):
        g[g0 + i] = sigma * _rng_normal(seed, _S_B2_GENE, key_id, g0 + i)


@njit(cache=True)
def draw_combo2(g, L, seed, key_id, sigma):
    """조합 둘째 묶음의 타고난 값(G_COMBO2 전체)을 개체마다 N(0, σ)로 뽑는다(draw_combo와 같은 식 — 제 블록의 칸이라 안 겹친다)."""
    g0 = L[G_COMBO2]
    for i in range(N_G_COMBO2):
        g[g0 + i] = sigma * _rng_normal(seed, _S_B2_GENE, key_id, g0 + i)


def fill_combo(s, cfg) -> None:
    """켜진 세계에서 조합 무게가 통째로 0인 개체(산 것 · 태아 · 알)에게 처음 값을 뽑아 준다 — 옛 배치에서 읽었거나 꺼 둔 채 저장한 것을 켜는 갈래."""
    if not cfg.aim_combo:
        return
    tab = block_table(cfg, genes=True)
    for name, draw, on in (("combo", draw_combo, True), ("combo2", draw_combo2, _combo2_on(cfg))):
        if not on:
            continue
        c0, n = tab[name]
        for j in np.flatnonzero(np.asarray(s.alive, dtype=bool) | (np.asarray(s.egg_t) != 0)):
            if not s.b2g[j, c0:c0 + n].any():
                draw(s.b2g[j], s.b2_l, int(cfg.seed), int(s.ids[j]), float(cfg.aim_combo_sd))


@njit(cache=True)
def draw_ctx_m(g, L, seed, key_id, sigma):
    """작업 기억 → 겉질 뉴런 이득의 무게 M(칸 4 × 은닉)을 개체마다 N(0, σ)로 뽑아 유전자 줄 g에 쓴다(출생 · 시험 틀이 부른다). 난수는 S_B2_GENE: (개체 id, 유전자 칸 번호) —
    유전자 칸 번호가 제 블록의 것이라 다른 블록의 뽑기 · 변이와 안 겹친다. σ가 0이면 0으로 둔다."""
    g0 = L[G_CTX_WM_M]
    n = L[L_NWM] * L[L_H]
    for i in range(n):
        g[g0 + i] = sigma * _rng_normal(seed, _S_B2_GENE, key_id, g0 + i) if sigma > 0.0 else 0.0


def gene_bounds(cfg) -> tuple:
    """유전자 한 줄의 (σ, 아래 끝, 위 끝) 배열 셋(모두 float32 (NG,)). 블록이 없으면 σ 0 · 끝 ±inf의 한 칸."""
    dims = brain_dims(cfg)
    sig, lo, hi = [], [], []
    for e in GENE_BLOCKS:
        n = _eval_len(e[1], dims)
        sig.append(np.full(n, e[4](cfg) if callable(e[4]) else e[4]))      # σ가 함수면 설정을 읽는다(말 부위: 꺼진 세계에서는 0)
        lo.append(np.full(n, e[5](cfg) if callable(e[5]) else e[5]))      # 아래 끝도 함수면 설정을 읽는다(꺼진 블록의 값 0)
        hi.append(np.full(n, e[6]))
    if not sig:
        return (np.zeros(1, np.float32), np.full(1, -np.inf, np.float32), np.full(1, np.inf, np.float32))
    return tuple(np.concatenate(x).astype(np.float32) for x in (sig, lo, hi))


def out_map_of(cfg) -> np.ndarray:
    """통로마다 (act의 칸, 부호 +1/−1/0 = 그 통로가 지금 출력에 없음) — int64 (NC, 2). 추력 · 회전은 앞뒤 · 왼오른이 한 칸을 나눠 쓴다."""
    m = np.zeros((N_CH, 2), dtype=np.int64)
    rows = {CH_FWD: (ACT_THRUST, 1), CH_BACK: (ACT_THRUST, -1), CH_LEFT: (ACT_TURN, 1), CH_RIGHT: (ACT_TURN, -1),
            CH_STRIKE: (ACT_ATTACK, 1), CH_GRIP: (ACT_CARRY, 1), CH_GIVE: (ACT_GIVE, 1), CH_DEPOSIT: (ACT_DEPOSIT, 1),
            CH_JAW: (cfg.body_out0 + BOUT_JAW, 1), CH_VOICE0: (ACT_SIG0, 1), CH_VOICE1: (ACT_SIG0 + 1, 1),
            CH_REPRO: (ACT_REPRO, 1)}           # 앞이마 통로(작업 기억 칸)는 출력이 없다
    if cfg.hand2_enabled:      # 둘째 손 쥐기: 손 고리의 쌓기 통로를 빌린다 — 이 세계에서는 쌓기 출력(ACT_DEPOSIT)이 0에 머물러 거름 쌓기가 멈춘다(길 닳기는 그대로 · 더미 pile_enabled는 validate가 막는다).
        rows[CH_DEPOSIT] = (cfg.body_out0 + BOUT_SPARE, 1)     # ponytail: 통로를 따로 내려면 N_CH 17 · B2_VERSION 18 + 옛 체크포인트 옮기기가 든다 — 쌓기와 둘째 손을 같이 써야 할 때
    for ch, (col, sign) in rows.items():
        m[ch, 0], m[ch, 1] = col, sign
    return m


# ---- 개체 한 스텝 ----
# 부위 파일을 여기서 불러온다(이 줄 위에 K_·G_ 상수가 모두 있어야 한다).
from . import brain2_core as _core  # noqa: E402
from . import brain2_amyg as _amyg  # noqa: E402
from . import brain2_hipp as _hipp  # noqa: E402
from . import brain2_sc as _sc  # noqa: E402
from . import brain2_replay as _replay  # noqa: E402
from . import brain2_cb as _cb  # noqa: E402
from . import brain2_soc as _soc  # noqa: E402
from . import brain2_place as _place  # noqa: E402
from . import brain2_ctx as _ctx  # noqa: E402
from . import brain2_lang as _lang  # noqa: E402

_NO_SENS = np.zeros(1)      # 몸 쪽 감각 묶음이 없는 호출(조각 8 앞의 시험 · 편도체를 안 쓰는 호출)이 넘기는 빈 묶음
_NO_EX = np.zeros(1)
_NO_FOOD = np.zeros(1)      # "먹을 수 있는 먹이" 줄이 없는 호출
_NO_SND = np.zeros(1)       # 방위 자극(snd_in) 줄이 없는 호출


@njit(cache=True)
def taste_food(food, obs, v0, ts):
    """조건 맛 혐오: 물든 시야 칸 obs[v0 + k]가 음수(나쁜 기억)면 그 방위의 먹이 가까움 food[k]를 그 값 × ts만큼 낮춘다(제자리). 배움 끈 개체는 칸이 0."""
    if ts > 0.0 and v0 >= 0 and v0 + food.shape[0] <= obs.shape[0]:
        for k in range(food.shape[0]):
            m = obs[v0 + k]
            if m < 0.0:
                food[k] = max(food[k] + ts * m, 0.0)


@njit(cache=True)
def agent_pre(b, g, L, P, obs, body, groups, key_id, step):
    """조각 7까지의 호출 꼴(몸 쪽 감각 묶음 없음). 편도체 스위치가 꺼져 있으면 agent_pre_s와 같다."""
    agent_pre_s(b, g, L, P, obs, body, groups, key_id, step, _NO_SENS, _NO_EX)


@njit(cache=True)
def agent_pre_s(b, g, L, P, obs, body, groups, key_id, step, sens, ex):
    """agent_pre_f를 "먹을 수 있는 먹이" 줄 없이 부르는 꼴(시험 · 뇌만 돌리는 도구)."""
    agent_pre_f(b, g, L, P, obs, body, groups, key_id, step, sens, ex, _NO_FOOD, _NO_SND)


@njit(cache=True)
def agent_pre_f(b, g, L, P, obs, body, groups, key_id, step, sens, ex, see_food, snd):
    """감각 뒤 · 겉질 앞: ① 뇌간 · 시상하부 → 맥락 층(시상 앞의 날감각) → ② 시상(obs를 제자리에서 덮음) → 펼침 층 · 편도체 → 뇌 블록 입력 칸 쓰기.
    sens = 몸 쪽 감각 묶음(14 × 시야 칸 + 4 칸 — 가까움 · 서명 · 표정 · 맞음 · 닿음 · 새 통증. see_slot · 세계 좌표 · 개체 번호는 안 준다), ex = 펼침 층의 연결 표."""
    r_prev = b[L[K_REW] + R_TOT]                       # 입력의 r은 앞 스텝의 것(stem_step이 덮기 전에 읽는다)
    _core.evt_step(b, L, body)                         # 보상 통로 값(사건 시계가 읽는다)
    _core.stem_step(b, g, L, P, body)
    _amyg.ctx_step(b, g, L, P, obs, groups, ex)        # 맥락 층: 깔린 감각(시상의 습관화 앞)의 느린 평균 − 평생 평균
    _cb.cb_pre(b, g, L, P, obs, body, groups, sens)    # 소뇌(조각 12가): 날감각 y를 앞 스텝의 예측 ŷ와 견줘 배운다 · 놀람 · 남이 만든 닿음 · 아픔 · 뺏김(시상 앞 — 편도체가 읽는다)
    _lang.lang_sense(b, g, L, P, obs, body, groups)    # 말 부위(조각 15): 낱말마다 "참인 정도" m_k를 날감각 · 몸 신호에서(시상 앞 · 떠올림이 얹히기 전)
    food = np.zeros(1)                                 # 상구가 읽는 먹이 시야 가까움(시상이 obs를 덮기 전의 날 값 |채널 0| · brain2_sc_food가 꺼져 있으면 안 채운다)
    if P[BQ_SC_FOOD] > 0.5 and L[L_SW_SC] != 0 and L[L_SW_AMYG] != 0:
        food = np.zeros(groups[0, 1])
        for k in range(food.shape[0]):
            v = obs[k]
            if v == v:
                food[k] = abs(v)
        if P[BQ_SC_EDIBLE] > 0.5 and see_food.shape[0] >= food.shape[0]:     # 돌 · 막대 · 빈 덤불을 뺀 가까움(감각 커널이 따로 낸다)
            for k in range(food.shape[0]):
                food[k] = see_food[k]
        taste_food(food, obs, int(P[BQ_TASTE_VIS0]), P[BQ_TASTE_SC])
    _core.thal_step(b, g, L, P, obs, groups)
    _sc.sc_step(b, g, L, P, body, groups, sens, ex, food, snd)        # 상구(조각 9): 두드러짐 · 겨루기 · 되돌아오기 억제 → 주목 칸(꺼져 있으면 편도체가 조각 8의 임시 대역을 쓴다)
    _soc.soc_step(b, g, L, P, groups, sens, ex)            # 사회 예측(조각 13): 주목 대상의 다음 움직임 · 표정을 예측하고 빗나간 크기(기대 위반)를 낸다 — 노르아드레날린 터짐 · 문턱 · 편도체의 연합 가능성이 읽는다
    memo = np.empty(_amyg.SIGM_LEN)                        # 이 개체 · 이 스텝의 서명 부호를 적어 두는 자리(편도체가 펼친 것을 해마가 이어 쓴다 — 속도 장치)
    memo[0] = 0.0
    _amyg.amyg_step(b, g, L, P, body, groups, sens, ex, memo)    # 펼침 층 → 편도체 → 두려움 · 끌림(K_PERSIST의 PS_FEAR)
    _hipp.hipp_step(b, g, L, P, body, groups, sens, ex, memo)    # 해마(조각 10): 개체 칸 · 사건 칸 · 낯섦 — 두려움을 옥시토신 × 낯익음으로 누른다
    if P[BQ_ON] > 0.5:
        i0 = int(P[BQ_IN0])
        if i0 + N_BRAIN_IN <= obs.shape[0]:            # 뇌 블록 입력 칸 쓰기(터짐 · 깔림 · 작업 기억 칸은 뒤 조각이 채운다)
            obs[i0 + BIN2_D] = b[L[K_DRIVE] + DR_NOW]
            obs[i0 + BIN2_R] = r_prev
            obs[i0 + BIN2_A] = b[L[K_PERSIST] + PS_A]
            obs[i0 + BIN2_S] = b[L[K_SLEEP] + SL_S]
            kb, kt = L[K_NM_BURST], L[K_NM_TONIC]          # 터짐 일곱 · 깔림 둘은 앞 스텝에 nm_step이 쓴 값
            for k in range(N_NM7):
                obs[i0 + BIN2_BURST0 + k] = b[kb + k]
            obs[i0 + BIN2_TONIC0] = b[kt + NM_ACH]
            obs[i0 + BIN2_TONIC0 + 1] = b[kt + NM_OPI]
            kw = L[K_WM]                                   # 작업 기억 칸 넷(앞 스텝의 bg_step이 쓴 값)
            for j in range(N_WM):
                obs[i0 + BIN2_WM0 + j] = b[kw + j]
            if L[L_SW_AMYG] != 0:                          # 편도체 출력(조각 8): 두려움 · 끌림 · 주목 칸의 방위(cos · sin × 가까움)
                ko = L[K_AM_OUT]
                obs[i0 + BIN2_FEAR] = b[L[K_PERSIST] + PS_FEAR]
                obs[i0 + BIN2_ATTR] = b[ko + AO_ATTR]
                obs[i0 + BIN2_ATT_C] = b[ko + AO_ATT_C]
                obs[i0 + BIN2_ATT_S] = b[ko + AO_ATT_S]
            if L[L_SW_HIPP] != 0:                          # 해마 출력(조각 10): 주목 개체의 값 · 낯익음 · 낯섦 · 떠올린 보상 · 아픔
                kh = L[K_HP_OUT]
                obs[i0 + BIN2_HP_VAL] = b[kh + HO_VAL]
                obs[i0 + BIN2_HP_FAM] = b[kh + HO_FAM]
                obs[i0 + BIN2_HP_NOV] = b[kh + HO_NOV]
                obs[i0 + BIN2_HP_REC_R] = b[kh + HO_REC_R]
                obs[i0 + BIN2_HP_REC_P] = b[kh + HO_REC_P]
    _lang.lang_evoke(b, g, L, P, obs, groups)              # 말 부위(조각 15): 제 직전 낱말 · 들은 낱말 → 뇌 블록 입력(유전 가중치) · 들은 낱말의 뜻 칸에 약한 복사(떠올림)


@njit(cache=True)
def agent_post(b, g, L, P, h, n_hidden, act, out_map, body, key_id, step):
    """겉질 뒤: ⑦ 기저핵 → ⑧ 조절물질 핵 → ⑩ 운동핵(act를 문 지난 명령으로 덮음). 돌려주는 값 = 이번 스텝의 뇌 값(에너지)."""
    hstr = 0.0                                          # body_horm_brain: 몸의 세로토닌 · 코르티솔이 치기 통로를 닫는 크기(문턱에 더하기 앞의 값 — _gate_loop가 기울기로 나눈다)
    if P[BQ_HORM_BRAIN] > 0.5:
        hstr -= math.log(max(1.0 - P[BQ_HB_5HT] * min(max(body[BI_NM0 + NM_5HT], 0.0), 1.0), 0.05))
        hstr -= math.log(max(1.0 - P[BQ_HB_CORT] * min(max(body[BI_NM0 + NM_CORT], 0.0), 1.0), 0.05))
    _core.bg_step(b, g, L, P, h, n_hidden, key_id, step, min(max(body[BI_RFX_C], -5.0), 5.0), min(max(body[BI_RFX_S], -5.0), 5.0),
                  min(max(body[BI_ORX], 0.0), 5.0), hstr)   # 인간 재료 — 호르몬: 어미 냄새 쪽 돌기 충동 · 굶주림 각성(0이면 옛과 같다)
    _replay.replay_step(b, g, L, P)                    # 되돌려 틀기(조각 11): 느린파 잠이면 사건 칸 하나를 비평가 · 문에 다시 틀어 준다(K_DW에 배움 값을 더한다 — bg_step 뒤)
    _hipp.cortex_key(b, L, P, h, n_hidden)              # 해마의 사건 칸 열쇠: 이번 스텝 겉질의 가장 센 8칸(다음 스텝의 해마가 읽는다)
    _core.nm_step(b, g, L, P, body)
    _core.motor_step(b, g, L, P, act, out_map)
    _sc.sc_top_write(b, g, L, P, act)                  # 겉질 · 시선 → 상구의 내림(다음 스텝의 sc_step이 읽는다 · 꺼져 있으면 아무것도 안 한다)
    _lang.lang_post(b, g, L, P, h, n_hidden, act, out_map)   # 말 부위(조각 15): 문 지난 목소리 명령이 문턱 위면 낱말 하나(argmax — 난수 없음) · 평생 배움 값을 K_DW에 더한다(brain_cost 앞)
    _cb.cb_post(b, g, L, P, h, n_hidden, act, out_map)  # 소뇌(조각 12가): 명령 사본 · 감각 · 겉질 맥락 → 다음 스텝의 감각 예측. 배움 값을 K_DW에 더한다(brain_cost 앞)
    _place.place_post(b, g, L, P, act, out_map, key_id, step)   # 위치 어림(조각 12나): 문을 지난 명령의 사본으로 경로 적분 → "좋았던 곳의 방향"(brain_cost 앞 — 난수는 새 용도 S_B2_PLACE)
    return _core.brain_cost(b, g, L, P)


# =====================================================================================================================
# 조각 7: 세계에 끼우기 — 몸 신호 채우기 · 출생(init_agent) · 변이 · 갈고리 셋(brain2_pre · brain2_post · brain2_inherit)
# =====================================================================================================================
from .body import BP_TEMP as _BP_TEMP                                                      # noqa: E402
from .human import HT_BRAIN_AD as _HT_BRAIN_AD, HT_BRAIN_JUV as _HT_BRAIN_JUV, HU_ADULT_AGE as _HU_ADULT_AGE   # noqa: E402
from .kernels import L_BRAIN as _L_BRAIN, P_E_REPRO as _P_E_REPRO, Q_MAX_AGE as _Q_MAX_AGE  # noqa: E402
from .kernels import Q_MUT as _Q_MUT, Q_SEED as _Q_SEED                                    # noqa: E402

MUT_FLOOR = 0.1          # 상대 변이의 바닥: 변이 폭 = σ × max(|값|, MUT_FLOOR) × 정규 난수. 0인 칸도 σ × 0.1씩은 움직인다


MUT_SIGMA_REF = 0.1      # 새 변이 모형의 "블록 σ 비율" = 옛 표의 블록 σ ÷ 이 값(블록마다 변이 세기의 상대 크기를 지킨다)
MUT_HOT_KEY = 0x6B756D74        # 뜨거운 자리 해시의 고정 열쇠(세계 씨앗과 무관 — 같은 칸이 어느 세계에서나 뜨겁다)
MUT_HOT_ID = 1 << 40            # 뜨거운 자리 해시의 a 인자(진짜 개체 id와 안 겹치는 큰 수)


@njit(cache=True)
def _hot_flags(n, frac, key):
    out = np.zeros(n)
    for c in range(n):
        if _rng_u01(key, _S_MUT_B2, MUT_HOT_ID, c) < frac:
            out[c] = 1.0
    return out


def hot_flags(n: int, frac: float) -> np.ndarray:
    """칸 번호의 해시로 고정된 뜨거운 자리 표지(float64 0/1, 길이 n): 칸 c가 뜨거운 것은 u01(고정 열쇠, S_MUT_B2, 2^40, c) < frac. frac이 같으면 앞 칸들의 표지는 n과 무관하다."""
    return _hot_flags(int(n), float(frac), MUT_HOT_KEY) if frac > 0.0 else np.zeros(int(n))


def hot_cells(cfg) -> np.ndarray:
    """뜨거운 유전자 칸 번호 목록(읽기 도구용 — 세계를 안 만들고 설정에서 바로)."""
    sig, _, _ = gene_bounds(cfg)
    return np.flatnonzero(hot_flags(len(sig), float(cfg.mut_hot_frac)) != 0.0)


MUT_WIDE_BLOCKS = ("am_out", "hp_out", "soc_out")      # 눈금을 범위 ÷ 3으로 잡는 블록: 통로 문턱에 얹는 출력 무게 셋(기본값이 0이어도 서로 같은 속도로 진화). 임시 결정


def mut_wide_mask(cfg) -> np.ndarray:
    """MUT_WIDE_BLOCKS에 드는 유전자 칸의 표지(bool, 길이 NG)."""
    cuts = gene_cuts(cfg)
    m = np.zeros(int(cuts[-1]), dtype=bool)
    for b, e in enumerate(GENE_BLOCKS):
        if e[0] in MUT_WIDE_BLOCKS:
            m[cuts[b]:cuts[b + 1]] = True
    return m


def mut_scales(dflt: np.ndarray, lo: np.ndarray, hi: np.ndarray, wide=None) -> np.ndarray:
    """새 변이 모형의 칸마다 고정 눈금 s_c(float64): 출력 무게 블록(wide 표지 — MUT_WIDE_BLOCKS) 가운데 아래 · 위 끝이 유한하고 대칭(±B)인 칸은 B ÷ 3
    (써 넣은 값 · 기본값 0에 흔들리지 않는다 — 기본값이 0인 해마 · 사회 출력도 두려움 출력과 같은 속도로 진화), 그 밖은 max(|설계 기본값|, MUT_FLOOR).
    wide를 안 주면 대칭인 칸 모두에 B ÷ 3(처음 규칙 — 시상 ±10 · 문턱 · 작업 기억 ±5까지 걸려 좁혔다).
    "지금 값"이 아니라 고정 눈금이라 값이 0으로 닳거나 커져도 변이 크기가 안 변한다(곱셈 떠돌기가 없다)."""
    d = np.abs(np.asarray(dflt, dtype=np.float64))
    lo = np.asarray(lo, dtype=np.float64)
    hi = np.asarray(hi, dtype=np.float64)
    sym = np.isfinite(lo) & np.isfinite(hi) & (hi > 0.0) & (lo == -hi)
    if wide is not None:
        sym = sym & np.asarray(wide, dtype=bool)[:len(sym)]
    return np.where(sym, hi / 3.0, np.maximum(d, MUT_FLOOR))


def brain_tables(cfg) -> tuple:
    """세계가 들고 있는 저장 안 하는 표 셋: 유전자 표 (6, NG)(새 개체 처음 값 · σ · 아래 끝 · 위 끝 · 뜨거운 자리 표지 · 새 변이 모형의 칸 눈금, float32) ·
    감각 묶음 int64 (NS, 3) · 통로 출력 지도 int64 (NC, 2). 갈고리(njit)가 cfg 없이 읽는다."""
    sig, lo, hi = gene_bounds(cfg)
    dflt = gene_defaults(cfg, True)
    sc = mut_scales(dflt, lo, hi, mut_wide_mask(cfg))
    cuts = gene_cuts(cfg)
    for b, e in enumerate(GENE_BLOCKS):
        if e[0] == "ctx_wm_m" and cuts[b + 1] > cuts[b]:      # 기본값 0 · 개체마다 뽑는 블록: 눈금 = 새 개체들 사이에 퍼진 폭(바닥 0.1로 떨어지지 않게). 임시 결정
            sc[cuts[b]:cuts[b + 1]] = max(float(cfg.brain2_ctx_wm_sigma), MUT_FLOOR)
        if e[0] in ("combo", "combo2") and cuts[b + 1] > cuts[b]:
            sc[cuts[b]:cuts[b + 1]] = max(float(cfg.aim_combo_sd), MUT_FLOOR)
    gt = np.stack([dflt, sig, lo, hi, hot_flags(len(sig), float(cfg.mut_hot_frac)), sc]).astype(np.float32)
    return gt, sense_groups(cfg), out_map_of(cfg)


def expand_table(cfg) -> np.ndarray:
    """펼침 층 · 맥락 층의 고정된 성긴 연결 표(float64 1차원, 저장 안 함): 세계 전체가 함께 쓰고 씨앗(cfg.seed)에서 다시 만든다."""
    nsec = int(cfg.vision_sectors)
    nci = int(sense_groups(cfg)[2:, 1].sum())
    return _amyg.build_table(int(cfg.seed), nsec, nci, int(cfg.brain2_amyg_fan), int(cfg.brain2_amyg_ctx_fan), float(cfg.vision_fov), float(cfg.vision_fovea))


def refuse_brain2(cfg, who: str = "") -> None:
    """측정 · 옮기기 도구가 뇌 2.0 세계를 받으면 멈춘다(유전체 모양이 옛 뇌와 달라 읽을 수 없다 — 옮기기는 "다" 단계)."""
    if cfg.brain2_enabled:
        raise NotImplementedError(f"뇌 2.0 세계는 아직 못 읽는다{(' — ' + who) if who else ''}(측정 · 옮기기 도구는 \"다\" 단계에서 뇌 2.0을 읽게 한다)")


@njit(cache=True)
def _fill_one(body, energy, musc_f, temp_ref, pain, ate, touch, nm, age, hurt_last, e_repro, max_age, temp_on, hmo, bad):
    """한 개체의 몸 신호 묶음(BI_*)을 세계 상태에서 채운다. 추위는 몸의 온도 감각과 같은 차(지금 추위 − 적응 기준)."""
    for q in range(body.shape[0]):
        body[q] = 0.0
    body[BI_ENERGY] = energy / e_repro
    f = 0.0
    for m in range(musc_f.shape[0]):
        f += musc_f[m]
    body[BI_FATIGUE] = f / musc_f.shape[0]
    if temp_on:
        body[BI_TEMP] = temp_ref[1] - temp_ref[0]
    body[BI_HURT] = hurt_last
    body[BI_PAIN] = pain
    body[BI_ATE] = ate / e_repro
    body[BI_DISLIKE] = bad
    body[BI_TOUCH] = min(max(touch, 0.0), 1.0)           # 몸의 반사와 같은 눈금(맞은 닿음 2.0도 1)
    for g in range(5):
        body[BI_NM0 + g] = nm[g]
    body[BI_AGE] = age / max_age
    body[BI_CARE] = hmo[5]                                # 인간 재료 — 호르몬(꺼져 있으면 hm_out이 0)
    body[BI_RFX_C] = hmo[6]
    body[BI_RFX_S] = hmo[7]
    body[BI_ORX] = hmo[9]


@njit(cache=True)
def _body_all(alive, energy, musc_f, temp_ref, pain, ate, touch, nm, age, b2, L, e_repro, max_age, temp_on, out, hm_out, ate_bad):
    kh = L[K_HURT_LAST]
    for i in range(alive.shape[0]):
        if alive[i]:
            _fill_one(out[i], energy[i], musc_f[i], temp_ref[i], pain[i], ate[i], touch[i], nm[i], age[i], b2[i, kh],
                      e_repro, max_age, temp_on, hm_out[i], ate_bad[i])


def body_signals(s, fp, ip) -> np.ndarray:
    """세계 상태에서 몸 신호 묶음 (max_agents, N_BI)을 채운다(`_fill_body` — 죽은 칸은 0). 갈고리 둘이 쓰는 것과 같은 식."""
    out = np.zeros((s.alive.shape[0], N_BI), dtype=np.float64)
    _body_all(s.alive, s.energy, s.musc_f, s.temp_ref, s.pain, s.ate, s.touch, s.nm, s.age, s.b2, s.b2_l,
              fp[_P_E_REPRO], float(ip[_Q_MAX_AGE]), s.body_p[_BP_TEMP] != 0.0, out, s.hm_out, s.ate_bad)
    return out


@njit(cache=True)
def init_agent(b, g, L, P, gdef, key_id, fresh):
    """태어난(또는 넘어온) 개체의 줄을 채운다: 평생 상태 b는 0으로 비우고 유전자 g는 gdef(새 개체 또는 넘어온 개체의 기본값)로 두고,
    새 개체(fresh)는 작업 기억 읽기 무게 W를 개체마다 N(0, σ)로 뽑는다(넘어온 개체는 0 — 옛 뇌에 없던 것). 마지막으로 init_gate가
    문의 G · N과 시상밑핵을 처음 값으로 채운다. K_DRIVE의 둘째 칸은 0(= 앞 스텝 없음)."""
    for q in range(b.shape[0]):
        b[q] = 0.0
    for q in range(g.shape[0]):
        g[q] = gdef[q]
    if fresh:
        draw_wm_w(g, L, int(P[BQ_SEED]), key_id, P[BQ_WM_SIGMA])
        draw_ctx_m(g, L, int(P[BQ_SEED]), key_id, P[BQ_CTX_WM_SIGMA])      # 조각 14: 작업 기억 → 겉질 이득의 무게 M
    elif P[BQ_CTX_MIG] > 0.0:
        draw_ctx_m(g, L, int(P[BQ_SEED]), key_id, P[BQ_CTX_WM_SIGMA] * P[BQ_CTX_MIG])   # 넘어온 개체: 기본 0(옛 신경망과 같게) — brain2_ctx_mig만큼만
    if P[BQ_COMBO] > 0.5:
        draw_combo(g, L, int(P[BQ_SEED]), key_id, P[BQ_COMBO_SD])          # 새 개체 · 넘어온 개체 모두(평균 0 — 어느 쪽을 좋아하라는 값은 없다)
        if P[BQ_LAST] > 0.5 or P[BQ_HAND] > 0.5 or P[BQ_GRAB] > 0.5:
            draw_combo2(g, L, int(P[BQ_SEED]), key_id, P[BQ_COMBO_SD])
    init_gate(b, g, L)


@njit(cache=True)
def mutate_genes(g, gt, seed, key_id):
    """유전자 한 줄에 상대 변이: v ← v + σ × max(|v|, MUT_FLOOR) × N(0, 1), 이어서 [아래, 위]로 묶는다.
    블록마다 σ가 하나라 눈금이 섞인 블록(τ 수백 대 문턱 0 ~ 1)에서 절대 변이는 문턱 쪽에만 닿는다 — 값에 비례하게 해서 둘 다 움직인다.
    σ = 0인 칸은 그대로. 난수는 (씨앗, S_B2_GENE, 새 개체 id, 유전자 칸 번호)."""
    for c in range(g.shape[0]):
        sg = gt[1, c]
        if sg > 0.0:
            v = float(g[c])
            v += sg * max(abs(v), MUT_FLOOR) * _rng_normal(seed, _S_B2_GENE, key_id, c)
            lo, hi = gt[2, c], gt[3, c]
            if v < lo:
                v = lo
            elif v > hi:
                v = hi
            g[c] = v


@njit(cache=True)
def mutate_genes_v2(g, gt, seed, key_id, P, src, age_m, age_f):
    """새 변이 모형(mut_model = 1): 유전자 한 줄 g에 칸마다 확률 μ_c로 더하기 꼴 변이, 이어서 [아래, 위]로 자른다(경계에서만 잘림).
    - 일어날지: μ_c = mut_rate × (뜨거운 칸이면 mut_hot_mult) × 그 칸을 준 부모의 배율(1 넘으면 1). 부모 배율 = 바탕 × (1 + 기울기 × max(0, 나이 − repro_min_age) ÷ repro_min_age):
      src[c] = 0이면 어미(또는 무성 부모 — mut_base_m · mut_age_slope · age_m), 1이면 아비(mut_base_f · mut_age_slope_f · age_f. age_f < 0이면 아비 나이 0으로 본다).
    - 크기: v += mut_size × (블록 σ ÷ MUT_SIGMA_REF) × s_c × 라플라스(0, 1). s_c는 gt[5, c]의 고정 눈금(지금 값이 아니다 — 값에 비례하는 곱셈 떠돌기가 없다 = 쏠림 없음).
      세대당 변이 분산 = μ · 2 · (mut_size · s_c)² ≈ 눈금²의 10⁻⁴ (mut_size 0.03 · μ 0.05).
    - mut_lof_bias p: 변이가 일어났을 때 확률 p로 부호를 |v|가 줄어드는 쪽으로 고정(v = 0이면 줄일 것이 없어 변이 없음).
    σ = 0인 칸은 그대로. 난수는 (씨앗, S_MUT_B2, 새 개체 id, 4 × 칸 번호 + 용도 0 일어남 · 1 크기 · 2 기능 상실 동전)."""
    rmin = P[BQ_MUT_RMIN]
    if rmin < 1.0:
        rmin = 1.0
    fm = (float(age_m) - rmin) / rmin
    if fm < 0.0:
        fm = 0.0
    ff = (float(age_f) - rmin) / rmin
    if ff < 0.0:
        ff = 0.0
    rate_m = P[BQ_MUT_RATE] * P[BQ_MUT_BASE_M] * (1.0 + P[BQ_MUT_AGE_M] * fm)
    rate_f = P[BQ_MUT_RATE] * P[BQ_MUT_BASE_F] * (1.0 + P[BQ_MUT_AGE_F] * ff)
    size = P[BQ_MUT_SIZE]
    lof = P[BQ_MUT_LOF]
    for c in range(g.shape[0]):
        sg = gt[1, c]
        if sg > 0.0:
            mu = rate_f if src[c] != 0 else rate_m
            if gt[4, c] != 0.0:
                mu *= P[BQ_MUT_HOT_MULT]
            if mu > 1.0:
                mu = 1.0
            if _rng_u01(seed, _S_MUT_B2, key_id, 4 * c) < mu:
                v = float(g[c])
                step = size * (sg / MUT_SIGMA_REF) * gt[5, c] * _rng_laplace(seed, _S_MUT_B2, key_id, 4 * c + 1)
                if lof > 0.0 and _rng_u01(seed, _S_MUT_B2, key_id, 4 * c + 2) < lof:
                    if v > 0.0:
                        step = -abs(step)
                    elif v < 0.0:
                        step = abs(step)
                    else:
                        step = 0.0
                v += step
                lo, hi = gt[2, c], gt[3, c]
                if v < lo:
                    v = lo
                elif v > hi:
                    v = hi
                g[c] = v


@njit(cache=True, parallel=True)
def _pre_par(alive, ids, b2, b2g, L, P, obs, groups, step, energy, musc_f, temp_ref, pain, ate, touch, nm, age, hurt_last_col,
             e_repro, max_age, temp_on, sens, ex, hm_out, see_food, snd_in, ate_bad):
    """개체마다 agent_pre. 병렬 커널이라 상태 묶음을 거치지 않고 배열을 직접 받는다(제 줄만 쓴다)."""
    n = alive.shape[0]
    for i in prange(n):
        if not alive[i]:
            continue
        body = np.zeros(N_BI)
        _fill_one(body, energy[i], musc_f[i], temp_ref[i], pain[i], ate[i], touch[i], nm[i], age[i], b2[i, hurt_last_col],
                  e_repro, max_age, temp_on, hm_out[i], ate_bad[i])
        agent_pre_f(b2[i], b2g[i], L, P, obs[i], body, groups, ids[i], step, sens[i], ex, see_food[i], snd_in[i])


@njit(cache=True, parallel=True)
def _post_par(alive, ids, b2, b2g, L, P, h, n_hidden, act, out_map, step, energy, musc_f, temp_ref, pain, ate, touch, nm, age,
              hurt_last_col, e_repro, max_age, temp_on, hm_out, ate_bad):
    """개체마다 agent_post. 이번 스텝의 뇌 값(에너지)을 개체마다 돌려준다(빼기 · 장부는 순차 꼬리가 한다)."""
    n = alive.shape[0]
    cost = np.zeros(n)
    for i in prange(n):
        if not alive[i]:
            continue
        body = np.zeros(N_BI)
        _fill_one(body, energy[i], musc_f[i], temp_ref[i], pain[i], ate[i], touch[i], nm[i], age[i], b2[i, hurt_last_col],
                  e_repro, max_age, temp_on, hm_out[i], ate_bad[i])
        cost[i] = agent_post(b2[i], b2g[i], L, P, h[i], int(n_hidden[i]), act[i], out_map, body, ids[i], step)
    return cost


@njit(cache=True)
def _cost_tail(alive, energy, ledger, tot, b2, L, cost, hm_brn, age, adult_age, hm_tot):
    """순차 꼬리: 뇌 값을 몸의 에너지에서 빼는 동시에 장부의 뇌 칸에 더하고 갈래별 누계(BT2_*)에 쌓는다. 뇌 값은 빼기만 한다.
    인간 재료: 뇌 값 곱 hm_brn(꺼져 있으면 1.0이라 값이 안 바뀐다)을 곱하고, 곱한 뒤의 값을 뇌 몫 누계 hm_tot(어른 · 미숙 칸)에도 더한다."""
    kc = L[K_COST]
    for i in range(alive.shape[0]):
        if not alive[i]:
            continue
        c = cost[i]
        if c > 0.0:
            m = hm_brn[i]
            c = c * m
            energy[i] -= c
            ledger[_L_BRAIN] += c
            tot[BT2_REST] += b2[i, kc] * m
            tot[BT2_ACT] += b2[i, kc + 1] * m
            tot[BT2_PLAST] += b2[i, kc + 2] * m
            hm_tot[_HT_BRAIN_AD if age[i] >= adult_age else _HT_BRAIN_JUV] += c


@njit(cache=True)
def _inherit_par(alive, birth_step, parent, ids, hurt, b2, b2g, L, P, gt, seed, mut, step, page_m, father_age, xmask):
    """스텝 끝(출생 뒤): 이번 스텝에 태어난 개체를 채우고, 산 개체마다 이번 스텝의 독 아픔을 옮겨 적는다(다음 스텝의 BI_HURT).
    - 부모가 있는 새끼(자연 출생 · 재투입 복제 · 대조): 유전자는 copy_genome이 부모의 것을 베껴 놓았다 → 변이 → 문 처음 값.
    - 부모가 없는 새 개체의 유전자 줄이 비었으면(앞 개체의 것은 _reset_body가 지웠다) 새 개체 기본값 + W 뽑기.
      처음 무리는 World가 만들 때 이미 채웠으므로 줄이 안 비어 건너뛴다."""
    kh = L[K_HURT_LAST]
    n = alive.shape[0]
    src0 = np.zeros(b2g.shape[1], dtype=np.uint8)      # 새 변이 모형: 칸마다 준 부모(0 어미 · 무성 부모, 1 아비)
    has_x = xmask.shape[0] == n and xmask.shape[1] == b2g.shape[1]      # 유성 세계만 마스크가 제 크기다(copy_genome의 섞기가 새끼마다 채운다 · 무성 출생은 전부 0)
    for j in range(n):
        if not alive[j]:
            continue
        if birth_step[j] == step:
            if parent[j] >= 0:
                if mut:
                    if P[BQ_MUT_MODEL] != 0.0:
                        fa = father_age[j] if father_age.shape[0] == n else -1      # father_age 필드가 없는 세계(유성생식 앞)는 길이 1짜리 빈 배열을 넘겨받는다
                        mutate_genes_v2(b2g[j], gt, seed, ids[j], P, xmask[j] if has_x else src0, page_m[j], fa)
                    else:
                        mutate_genes(b2g[j], gt, seed, ids[j])
                for q in range(b2.shape[1]):
                    b2[j, q] = 0.0
                init_gate(b2[j], b2g[j], L)
            else:
                empty = True
                for q in range(b2g.shape[1]):
                    if b2g[j, q] != 0.0:
                        empty = False
                        break
                if empty:
                    init_agent(b2[j], b2g[j], L, P, gt[0], ids[j], True)
        h = hurt[j]
        if P[BQ_HURT_DECAY] > 0.0 and birth_step[j] != step:
            left = b2[j, kh] * (1.0 - P[BQ_HURT_DECAY])      # 남은 독 아픔. 새로 먹으면 큰 쪽(= 새 값)
            if left > h and left > 1e-6:
                h = left
        b2[j, kh] = h


def body_sens(s) -> np.ndarray:
    """몸 쪽 감각 묶음 (max_agents, 14 × 시야 칸 + 4) float32: [가까움 S · 서명 8S · 표정 3S · 맞음 S+1 · 닿음 S+1 · 새 통증 2].
    `see_slot`(누가 보이나 — 측정용) · 세계 좌표 · 개체 번호는 담지 않는다."""
    n = s.alive.shape[0]
    parts = [s.see_c, s.see_sig.reshape(n, -1), s.see_face.reshape(n, -1), s.hit_in, s.touch_in, s.pain_new]
    if s.b2_p[BQ_HIT_HOLD] > 0.0:
        parts.append(s.held_in)      # 남은 아픔이 이번 스텝에 묶이는 개체: [아픔, 방위 칸]. 꺼져 있으면 묶음의 폭이 옛 그대로다
    return np.concatenate(parts, axis=1).astype(np.float32, copy=False)


def brain2_pre(step, s, fp, ip) -> None:
    """감각 · 마음 갱신 뒤, 겉질 앞(`body_gate`가 있던 자리): 개체마다 agent_pre(뇌간 → 시상 → 뇌 블록 입력). 겉질의 학습 조절 신호 mod를
    앞 스텝의 도파민 터짐으로 덮는다(nm 스위치가 켜져 있을 때만 — 꺼지면 world.step이 임시 도파민 문 body_gate에 맡긴다)."""
    L = s.b2_l
    _pre_par(s.alive, s.ids, s.b2, s.b2g, L, s.b2_p, s.obs, s.b2_grp, step, s.energy, s.musc_f, s.temp_ref, s.pain, s.ate, s.touch,
             s.nm, s.age, L[K_HURT_LAST], fp[_P_E_REPRO], float(ip[_Q_MAX_AGE]), s.body_p[_BP_TEMP] != 0.0,
             body_sens(s) if L[L_SW_AMYG] != 0 else np.zeros((s.alive.shape[0], 1), dtype=np.float32), s.b2_ex, s.hm_out, s.see_food, s.snd_in, s.ate_bad)
    if L[L_SW_NM] != 0:
        a = s.alive
        s.mod[a] = s.b2[a, L[K_NM_BURST] + NM_DA]


def brain2_post(step, s, fp, ip, basal_mult=1.0) -> None:
    """겉질 뒤 · body_act 앞: 개체마다 agent_post(기저핵 → 조절물질 → 운동핵이 s.act를 문 지난 명령으로 덮음). 뇌 값은 에너지에서 빼고 장부에 올린다."""
    L = s.b2_l
    cost = _post_par(s.alive, s.ids, s.b2, s.b2g, L, s.b2_p, s.h, s.n_hidden, s.act, s.b2_om, step, s.energy, s.musc_f, s.temp_ref,
                     s.pain, s.ate, s.touch, s.nm, s.age, L[K_HURT_LAST], fp[_P_E_REPRO], float(ip[_Q_MAX_AGE]),
                     s.body_p[_BP_TEMP] != 0.0, s.hm_out, s.ate_bad)
    _cost_tail(s.alive, s.energy, s.ledger, s.b2_tot, s.b2, L, cost, s.hm_brn, s.age, s.hum_p[_HU_ADULT_AGE], s.hm_tot)


def ctx_active(L) -> bool:
    """겉질 보강 스위치(조각 14)가 하나라도 켜졌는가 — 켜졌으면 world.step이 옛 겉질 커널(stages.think_plastic) 대신 brain2_think를 부른다."""
    return bool(L[L_SW_CTX_W3] != 0 or L[L_SW_CTX_INH] != 0 or L[L_SW_CTX_NM] != 0 or L[L_SW_CTX_WMG] != 0 or L[L_SW_CTX_PRUNE] != 0)


def brain2_think(step, s, lam, keep, sleep_forget, sleep_keep) -> None:
    """겉질 한 스텝(조각 14 — 스위치가 하나라도 켜진 세계에서 stages.think_plastic 자리에 선다): 이득(억제 풀 · 조절물질 · 작업 기억) → h → 세 겹 배움 또는 옛 평생 배움 → 운동 제안.
    lam · keep · sleep_forget · sleep_keep는 옛 평생 배움의 설정(활동 흔적이 남는 몫 · 1 − hebb_decay · 잠의 지움 몫 · 문턱) — 세 겹이 꺼진 팔이 옛 커널과 같은 배움을 하게 world가 넘긴다."""
    L = s.b2_l
    n_in, H = s.obs.shape[1], int(L[L_H])
    if int(L[K_CTX_USE] - L[K_CTX_SLOW]) != n_in * H + H * H:
        raise ValueError("겉질 보강: 굳은 겹 블록의 길이가 겉질의 시냅스 수와 다르다(입력 칸 수가 배치표와 다르다)")
    _ctx.ctx_par(s.alive, s.n_hidden, s.obs, s.h, s.hnew, s.act, s.Win, s.Wrec, s.bh, s.Wout, s.bout, s.alpha, s.eta, s.mod, s.fatigue, s.asleep,
                 s.Hin, s.Hrec, s.epre_in, s.epre_h, s.epost, s.age, s.syn_off, s.b2, s.b2g, L, s.b2_p, float(lam), float(keep), float(sleep_forget),
                 float(sleep_keep))


def ctx_fast_in(s) -> None:
    """세 겹을 켜는 순간(World.set_config): 산 개체의 옛 평생 몫을 w_fast = alpha ⊙ Hin으로 옮긴다(설계 10절 — 넘어온 순간의 가중치가 같다)."""
    _ctx.fast_from_old(s.Hin, s.Hrec, s.alpha, s.alive)


def ctx_fast_out(s, clear: bool) -> None:
    """세 겹을 끄는 순간: w_fast를 옛 꼴(÷ alpha · ±1)로 되돌린다. clear면(뇌 2.0은 켜진 채) 굳은 겹 · 뉴런 눈금 · 작은 상태 블록을 비운다 — 끈 팔은 굳은 겹을 안 쓴다."""
    _ctx.fast_to_old(s.Hin, s.Hrec, s.alpha, s.alive)
    if clear:
        L = s.b2_l
        s.b2[:, L[K_CTX_S]:L[K_CTX_USE]] = 0.0          # ctx_s · ctx_scale · ctx_slow(차례대로 붙어 있다)


def ctx_prune_clear(s) -> None:
    """가지치기를 끄는 순간: 가리개(쓰임 블록)를 풀고 잘린 수 · 횟수를 0으로 돌린다(잘렸던 시냅스는 w_gen으로 되살아난다)."""
    L = s.b2_l
    n = s.Win.shape[1] * int(L[L_H]) + int(L[L_H]) * int(L[L_H])
    s.b2[:, L[K_CTX_USE]:L[K_CTX_USE] + n] = 0.0
    for c in (CS_NPRUNED, CS_ROUND, CS_PINIT):
        s.b2[:, L[K_CTX_S] + c] = 0.0


def fill_ctx_m(s, cfg, ng_old: int) -> None:
    """옛 배치에서 채워 읽은 산 개체의 M(작업 기억 → 겉질 이득): 기본은 0 그대로, brain2_ctx_mig > 0이면 그 몫의 폭으로 개체마다 뽑는다(init_agent의 넘어온 꼴과 같다)."""
    start = block_table(cfg, genes=True)["ctx_wm_m"][0]
    sig = float(cfg.brain2_ctx_wm_sigma) * float(cfg.brain2_ctx_mig)
    if ng_old <= start and sig > 0.0:
        for j in np.flatnonzero(s.alive):
            draw_ctx_m(s.b2g[j], s.b2_l, int(cfg.seed), int(s.ids[j]), sig)


def brain2_inherit(step, s, fp, ip) -> None:
    """스텝 끝(body_inherit 뒤): 이번 스텝에 태어난 개체의 유전자 변이와 처음 상태, 독 아픔 옮겨 적기."""
    _inherit_par(s.alive, s.birth_step, s.parent, s.ids, s.hurt, s.b2, s.b2g, s.b2_l, s.b2_p, s.b2_gt, int(ip[_Q_SEED]),
                 ip[_Q_MUT] != 0, step, s.page_m, s.father_age, s.b2_xmask)


def init_brain2_agents(s, gdef: np.ndarray, fresh: bool) -> None:
    """산 개체 모두를 gdef(유전자 기본값 한 줄)로 채운다 — 처음 무리(fresh) · 꺼진 세계에서 넘어온 개체(not fresh)."""
    _init_all(s.alive, s.ids, s.b2, s.b2g, s.b2_l, s.b2_p, gdef.astype(np.float32), fresh)


@njit(cache=True)
def _init_all(alive, ids, b2, b2g, L, P, gdef, fresh):
    for j in range(alive.shape[0]):
        if alive[j]:
            init_agent(b2[j], b2g[j], L, P, gdef, ids[j], fresh)
