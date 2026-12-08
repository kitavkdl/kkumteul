"""몸 2.0 물결 1: 근육 세 칸 식 · 턱 문 · 분비샘·반사 · 통증·온도·평형·고유감각·시간 감각 · 도파민으로 배우기.
물결 1.5: 몸 쪽 감각 다섯(무늬 서명 · 닿음·아픔의 방위 · 표정 색 · 통증의 양 · 든 것·에너지 변화). 모두 개체별 세계 상태 배열에만 쓰고
뇌 입력(obs)에는 넣지 않는다(뇌 배선은 뇌 2.0이 한다). 비용도 에너지 이동도 없다. 스위치 다섯(body_sig · body_dir · body_face ·
body_amount · body_own)은 기본 꺼짐이고 꺼져 있으면 아무것도 안 쓴다(새 저장 필드는 기본값에 머문다).

설계 docs/body2.md. 한 스텝 안의 갈고리 넷(world.step이 body_enabled일 때만 부른다):
body_sense(감각 뒤) → body_gate(마음이 있을 때, 뇌 앞) → body_act(뇌 뒤) → body_inherit(출생 뒤).

규칙은 kernels.py와 같다: 난수는 rng의 상태 없는 해시만, fastmath 없음, 에너지 비용은 s.energy에서 빼는 동시에
장부 칸에 더한다(에너지가 생기는 길은 만들지 않는다). 모두 순차 커널(prange 없음)이라 상태 묶음 s를 거쳐 쓴다.
설정 묶음은 칸 수가 고정인 P_*·Q_*에 더하지 않고 여기의 제 묶음(s.body_p)을 쓴다. 숫자는 모두 임시 결정이다.
"""
import math

import numpy as np
from numba import njit, prange

from .config import (ACT_ATTACK, ACT_CARRY, ACT_REPRO, ACT_SIG0, ACT_THRUST, ACT_TURN, BIN_AROUSAL, BIN_ACCEL, BIN_FATIGUE,
                     BIN_GONAD, BIN_KIN, BIN_MOM_C, BIN_MOM_S,
                     BIN_FORCE, BIN_NM, BIN_PAIN, BIN_SEE_HIT, BIN_SINCE_MEAL, BIN_SINCE_PAIN, BIN_SPIN, BIN_TEMP, BOUT_JAW, BOUT_WALK, BOUT_NM,
                     IN_HEAR, IN_KIN, M_GRIP, M_JAW, M_LEG_BACK, M_LEG_FWD, M_STRIKE, M_TURN_L, M_TURN_R, M_VOICE0,
                     M_VOICE1, N_INTERNAL, N_MUSCLE, N_NM, N_REFLEX_IN, NM_5HT, NM_CORT, NM_DA, NM_NA, NM_OXT, RS_ATE,
                     RS_COLD, RS_FATIGUE, RS_HUNGER, RS_PAIN, RS_TOUCH, FACE_ANGER, FACE_FEAR, FACE_PAIN, N_FACE, N_SIG)
from .kernels import (BP_WALK_COL, BP_WALK_GAIN, mut_age_mult, BP_JAW, BP_JAW_BIAS, BP_JAW_OUT, BP_ON, BP_REFLEX0, BP_TASTE_JAW, BP_TASTE_NOLIKE, BP_TASTE_REF, BP_TASTE_THETA, L_BASAL, L_BRAIN, L_MOVE, N_BP_HEAD, P_A_RAD,
                      P_BASAL, P_E_MAX, P_E_REPRO, P_FACE_ECC, P_VIS_OCC, P_FOV, P_FOVEA, P_INV_CELL, P_H, P_MAX_TURN, P_VMAX, P_VRANGE, P_W, Q_GH, Q_GW, Q_MUT,
                      Q_SECTORS, Q_SEED, TOUCH_HIT, _wdiff)
from .human_body import size_mult as _hum_size   # 인간 재료 — 몸 크기 곱(human_body는 kernels · body를 안 불러온다)
from .visionmap import mid_center, sec_bin, sec_center
from .rng import S_BODY_BLUR, S_BODY_CRY, S_BODY_GENE, S_BODY_SIG, normal, u01

# ---- 세계 배열 body_tot(저장하지 않는 누계) 칸 ----
BT_COST_MUSCLE, BT_COST_HORMONE, BT_COST_AROUSAL, BT_JAW_SHUT, BT_ALIVE, N_BT = range(6)

# ---- 설정 묶음 body_p의 칸: 머리(BP_ON ~ BP_REFLEX0 + 30)는 kernels.py가 읽으므로 거기에 있고, 이어서 이 파일이 쓰는 칸 ----
(BP_MUSCLE, BP_GLAND, BP_REFLEX_SW, BP_PAIN, BP_TEMP, BP_BALANCE, BP_PROPRIO, BP_CLOCK,
 BP_IN0, BP_OUT0, BP_STAGE0,
 BP_L_ON, BP_L_OFF, BP_L_ON_NA, BP_REST_SLEEP, BP_F_CORT, BP_FLOOR,
 BP_G_LEG_DA, BP_G_LEG_NA, BP_G_STRIKE_NA, BP_S_5HT, BP_S_CORT, BP_REPRO_CORT, BP_JAW_THETA,
 BP_C_JAW, BP_C_GRIP, BP_C_GLAND, BP_A_NA, BP_A_CORT, BP_OXT_CORT, BP_OXT_SOCIAL,
 BP_PAIN_DECAY, BP_PAIN_HIT, BP_PAIN_POISON, BP_TEMP_RATE, BP_SINCE_SCALE, BP_DA_GAIN, BP_DA_RATE,
 BP_REFLEX_SIGMA, BP_REFLEX_CLIP,
 # 물결 1.5(몸 쪽 감각 다섯): 스위치 다섯(body_enabled가 꺼져 있으면 모두 0) · 숫자
 BP_SIG, BP_DIR, BP_FACE, BP_AMOUNT, BP_OWN,
 BP_SIG_INIT, BP_SIG_SIGMA, BP_SIG_NOISE0, BP_SIG_NOISE_SIGMA, BP_SIG_NOISE_MAX, BP_SIG_BLUR, BP_PAIN_REF,
 BP_FACE_UP, BP_FACE_DECAY, BP_FACE_NA, BP_FACE_CORT) = range(N_BP_HEAD, N_BP_HEAD + 56)
BP_F0 = N_BP_HEAD + 56            # 근육 아홉의 지침 F
BP_R0 = BP_F0 + N_MUSCLE          # 근육 아홉의 회복 R
BP_UP0 = BP_R0 + N_MUSCLE         # 호르몬 다섯의 오름
BP_DN0 = BP_UP0 + N_NM            # 호르몬 다섯의 내림
# 최근 침 흔적(짝 거절 · body_see_hit): 흔적을 쓰는가(stages.attack이 줄이고 세운다) · 한 스텝에 남는 몫 · 보이는 침 감각 칸을 쓰는가
BP_HITTR = BP_DN0 + N_NM
BP_HITTR_KEEP = BP_HITTR + 1
BP_SEE_HIT = BP_HITTR + 2
BP_JAW_REFLEX = BP_HITTR + 3       # 뇌줄기 섭식 반사의 에너지 문턱(저장 상한의 몫 · 0 = 꺼짐)
BP_ORIENT_HIT = BP_HITTR + 4      # 향하기 반사(body_orient_hit): 시야 밖에서 맞으면 맞은 쪽으로 돌아본다(0 = 꺼짐)
BP_CRY_P = BP_HITTR + 5           # 아픔 소리(body_pain_cry): 맞은 개체가 소리를 낼 확률(0 = 꺼짐)
BP_CRY_RANGE = BP_HITTR + 6       # 아픔 소리가 들리는 반경(body_cry_range · 0이면 hear_range)
BP_ORIENT_CRY = BP_HITTR + 7      # 소리 쪽 향하기 반사(body_orient_cry): 시야 밖에서 난 아픔 소리 쪽으로 돌아본다(0 = 꺼짐)
N_BP = BP_HITTR + 8

_TWO_PI = 6.283185307179586
_PI = 3.141592653589793


def pack_body_params(cfg) -> np.ndarray:
    """몸 2.0 설정 묶음(float64). body_enabled가 꺼져 있어도 같은 모양이고 BP_ON만 0이다."""
    bp = np.zeros(N_BP, dtype=np.float64)
    on = cfg.body_enabled
    bp[BP_ON] = float(on)
    bp[BP_JAW] = float(on and cfg.body_jaw and cfg.body_muscle)       # 근육이 없으면 문을 닫을 근육도 없다
    bp[BP_JAW_OUT] = float(cfg.body_out0 + BOUT_JAW)
    bp[BP_JAW_BIAS] = cfg.body_jaw_bias
    # 반사 처음 값(행 = 샘, 열 = 몸 감각 여섯). 나머지는 0
    for g, c, v in ((NM_CORT, RS_PAIN, cfg.body_reflex_pain_cort), (NM_NA, RS_PAIN, cfg.body_reflex_pain_na),
                    (NM_DA, RS_ATE, cfg.body_reflex_eat_da), (NM_5HT, RS_ATE, cfg.body_reflex_eat_5ht),
                    (NM_OXT, RS_TOUCH, cfg.body_reflex_touch_oxt)):
        bp[BP_REFLEX0 + g * N_REFLEX_IN + c] = v
    bp[BP_MUSCLE], bp[BP_GLAND], bp[BP_REFLEX_SW] = float(cfg.body_muscle), float(cfg.body_gland), float(cfg.body_reflex)
    bp[BP_PAIN], bp[BP_TEMP], bp[BP_BALANCE] = float(cfg.body_pain), float(cfg.body_temp), float(cfg.body_balance)
    bp[BP_PROPRIO], bp[BP_CLOCK] = float(cfg.body_proprio), float(cfg.body_clock)
    bp[BP_IN0], bp[BP_OUT0] = float(cfg.body_in0), float(cfg.body_out0)
    bp[BP_WALK_GAIN], bp[BP_WALK_COL] = cfg.body_walk_gain, float(cfg.body_out0 + BOUT_WALK)
    bp[BP_STAGE0] = float(2 * cfg.vision_sectors + N_INTERNAL)      # 2~4단계 입력 블록의 첫 번호(옥시토신이 닮음·듣기를 곱한다)
    bp[BP_L_ON], bp[BP_L_OFF], bp[BP_L_ON_NA] = cfg.body_l_on, cfg.body_l_off, cfg.body_l_on_na
    bp[BP_REST_SLEEP], bp[BP_F_CORT], bp[BP_FLOOR] = cfg.body_rest_sleep, cfg.body_f_cort, cfg.body_force_floor
    bp[BP_G_LEG_DA], bp[BP_G_LEG_NA], bp[BP_G_STRIKE_NA] = cfg.body_gain_leg_da, cfg.body_gain_leg_na, cfg.body_gain_strike_na
    bp[BP_S_5HT], bp[BP_S_CORT], bp[BP_REPRO_CORT] = cfg.body_strike_5ht, cfg.body_strike_cort, cfg.body_repro_cort
    if cfg.body_horm_brain:                                 # 두 호르몬은 뇌의 치기 문턱으로 간다(brain2.agent_post) — 근육 명령에는 안 곱한다
        bp[BP_S_5HT] = bp[BP_S_CORT] = 0.0
    bp[BP_JAW_THETA] = cfg.body_jaw_theta
    bp[BP_JAW_REFLEX] = cfg.body_jaw_reflex if (on and cfg.body_jaw and cfg.body_muscle) else 0.0
    bp[BP_TASTE_JAW] = cfg.taste_act_jaw
    bp[BP_TASTE_THETA] = cfg.body_jaw_theta
    bp[BP_TASTE_REF] = bp[BP_JAW_REFLEX]
    bp[BP_TASTE_NOLIKE] = cfg.taste_act_nolike
    bp[BP_C_JAW], bp[BP_C_GRIP], bp[BP_C_GLAND] = cfg.body_cost_jaw, cfg.body_cost_grip, cfg.body_cost_gland
    bp[BP_A_NA], bp[BP_A_CORT] = cfg.body_arousal_na, cfg.body_arousal_cort
    bp[BP_OXT_CORT], bp[BP_OXT_SOCIAL] = cfg.body_oxt_cort, cfg.body_oxt_social
    bp[BP_PAIN_DECAY], bp[BP_PAIN_HIT], bp[BP_PAIN_POISON] = cfg.body_pain_decay, cfg.body_pain_hit, cfg.body_pain_poison
    bp[BP_TEMP_RATE], bp[BP_SINCE_SCALE] = cfg.body_temp_rate, cfg.body_since_scale
    bp[BP_DA_GAIN], bp[BP_DA_RATE] = cfg.body_da_gain, cfg.body_da_rate
    bp[BP_REFLEX_SIGMA], bp[BP_REFLEX_CLIP] = cfg.body_reflex_sigma, cfg.body_reflex_clip
    # 물결 1.5: 스위치는 body_enabled가 켜져 있을 때만 뜻이 있다
    bp[BP_SIG], bp[BP_DIR], bp[BP_FACE] = float(on and cfg.body_sig), float(on and cfg.body_dir), float(on and cfg.body_face)
    bp[BP_AMOUNT], bp[BP_OWN] = float(on and cfg.body_amount), float(on and cfg.body_own)
    bp[BP_ORIENT_HIT] = float(on and cfg.body_dir and cfg.body_orient_hit and not cfg.brain2_sc_hit_out)   # 새 길(상구)이 켜지면 머리를 바로 돌리지 않는다
    bp[BP_CRY_P] = cfg.body_pain_cry if on else 0.0
    bp[BP_CRY_RANGE] = cfg.body_cry_range if cfg.body_cry_range > 0.0 else cfg.hear_range
    bp[BP_ORIENT_CRY] = float(on and cfg.body_pain_cry > 0.0 and cfg.body_orient_cry and not cfg.brain2_sc_sound)
    bp[BP_SIG_INIT], bp[BP_SIG_SIGMA], bp[BP_SIG_NOISE0] = cfg.body_sig_init, cfg.body_sig_sigma, cfg.body_sig_noise0
    bp[BP_SIG_NOISE_SIGMA], bp[BP_SIG_NOISE_MAX], bp[BP_SIG_BLUR] = cfg.body_sig_noise_sigma, cfg.body_sig_noise_max, cfg.body_sig_blur
    bp[BP_PAIN_REF] = cfg.body_pain_ref
    bp[BP_FACE_UP], bp[BP_FACE_DECAY] = cfg.body_face_up, cfg.body_face_decay
    bp[BP_FACE_NA], bp[BP_FACE_CORT] = cfg.body_face_na, cfg.body_face_cort
    # 근육 아홉의 지침 F · 회복 R(근육 번호 순서: 앞·뒤 다리, 돌기 둘, 턱, 치기, 쥐기, 소리 둘)
    f_leg, r_leg = cfg.body_f_leg, cfg.body_r_leg
    f = [f_leg, f_leg, f_leg, f_leg, cfg.body_f_jaw, cfg.body_f_strike, f_leg, cfg.body_f_voice, cfg.body_f_voice]
    r = [r_leg, r_leg, r_leg, r_leg, cfg.body_r_jaw, cfg.body_r_strike, r_leg, cfg.body_r_voice, cfg.body_r_voice]
    for m in range(N_MUSCLE):
        bp[BP_F0 + m] = f[m]
        bp[BP_R0 + m] = r[m]
    # 호르몬 수치의 오름·내림(도파민, 세로토닌, 노르아드레날린, 옥시토신, 코르티솔)
    ups = (cfg.body_up_da, cfg.body_up_5ht, cfg.body_up_na, cfg.body_up_oxt, cfg.body_up_cort)
    dns = (cfg.body_dn_da, cfg.body_dn_5ht, cfg.body_dn_na, cfg.body_dn_oxt, cfg.body_dn_cort)
    for g in range(N_NM):
        bp[BP_UP0 + g] = ups[g]
        bp[BP_DN0 + g] = dns[g]
    # 최근 침 흔적: 보이는 침 감각(body_see_hit)이나 짝 거절(bush_twokey_open — 먼저 뜯은 쪽 통계가 읽는다)이 켜져 있을 때만 쓴다
    see_hit = on and cfg.body_see_hit and cfg.conflict_enabled
    tk_open = cfg.bush_enabled and cfg.bush_twokey_steps > 0 and cfg.bush_twokey_open and cfg.conflict_enabled
    bp[BP_SEE_HIT] = float(see_hit)
    bp[BP_HITTR] = float(see_hit or tk_open)
    bp[BP_HITTR_KEEP] = 1.0 - cfg.body_see_hit_decay
    return bp


# ======================= 1. 감각 =======================
@njit(cache=True)
def body_sense(step, s, fp, ip):
    """통증·온도·평형·고유감각·호르몬 수치·시간 감각을 몸 입력 블록에 쓴다(감각들이 다 쓴 뒤, 마음·뇌 앞).
    입력은 모두 지난 스텝까지의 몸 상태다. 온도의 "추위"는 지난 스텝 끝에 body_inherit가 적어 둔 값(저장되는 상태)이라
    저장하지 않는 huddle_cut을 직접 읽지 않는다(끊고 이어 돌린 것 = 안 끊은 것). 옥시토신은 사회 입력(닮음·듣기)에 곱한다."""
    bp = s.body_p
    n = s.x.shape[0]
    in0 = int(bp[BP_IN0])
    stage0 = int(bp[BP_STAGE0])
    pain_sw = bp[BP_PAIN] != 0.0
    temp_sw = bp[BP_TEMP] != 0.0
    bal_sw = bp[BP_BALANCE] != 0.0
    prop_sw = bp[BP_PROPRIO] != 0.0
    clock_sw = bp[BP_CLOCK] != 0.0
    gland = bp[BP_GLAND] != 0.0
    max_turn = fp[P_MAX_TURN]
    vmax = fp[P_VMAX]
    scale = bp[BP_SINCE_SCALE]
    amount_sw = bp[BP_AMOUNT] != 0.0
    own_sw = bp[BP_OWN] != 0.0
    pain_ref = bp[BP_PAIN_REF]
    for i in range(n):
        if not s.alive[i]:
            continue
        # 통증: 촉각과 따로. 맞음(닿음 ≥ TOUCH_HIT)·독(hurt)이 올리고 스텝마다 가라앉는다
        hit = s.touch[i] >= TOUCH_HIT
        poisoned = s.hurt[i] > 0.0
        pain = 0.0
        if pain_sw:
            pain = float(s.pain[i]) * (1.0 - bp[BP_PAIN_DECAY])
            p_hit = 0.0
            p_poison = 0.0
            if hit:
                if amount_sw:
                    # 통증의 양(body_amount): 맞은 몫이 지난 스텝 끝에 적어 둔 잃은 에너지(lost)에 비례한다(온 힘의 공격 한 번 = body_pain_ref)
                    q = float(s.lost[i]) / pain_ref
                    if q > 1.0:
                        q = 1.0
                    p_hit = bp[BP_PAIN_HIT] * q * (1.0 - pain)
                else:
                    p_hit = bp[BP_PAIN_HIT] * (1.0 - pain)
                pain += p_hit
            if poisoned:
                p_poison = bp[BP_PAIN_POISON] * (1.0 - pain)
                pain += p_poison
            if amount_sw:
                s.pain_new[i, 0] = p_hit
                s.pain_new[i, 1] = p_poison
            s.obs[i, in0 + BIN_PAIN] = pain
        elif amount_sw:
            s.pain_new[i, 0] = 0.0
            s.pain_new[i, 1] = 0.0
        s.pain[i] = pain
        s.hurt[i] = 0.0
        # 시간 감각: 끼니·아픔 뒤 스텝(1e6에서 멈춤)
        t0 = float(s.since[i, 0]) + 1.0
        if s.ate[i] > 0.0:
            t0 = 0.0
        elif t0 > 1.0e6:
            t0 = 1.0e6
        t1 = float(s.since[i, 1]) + 1.0
        if hit or poisoned:
            t1 = 0.0
        elif t1 > 1.0e6:
            t1 = 1.0e6
        s.since[i, 0] = t0
        s.since[i, 1] = t1
        if clock_sw:
            s.obs[i, in0 + BIN_SINCE_MEAL] = math.tanh(t0 / scale)
            s.obs[i, in0 + BIN_SINCE_PAIN] = math.tanh(t1 / scale)
        # 온도: 적응한 기준과의 차(절대값이 아니다). [1] = 지난 스텝의 추위, [0] = 적응 기준
        cur = float(s.temp_ref[i, 1])
        ref = float(s.temp_ref[i, 0])
        if temp_sw:
            s.obs[i, in0 + BIN_TEMP] = cur - ref
        s.temp_ref[i, 0] = ref + bp[BP_TEMP_RATE] * (cur - ref)
        # 평형: 방향 변화 ÷ 최대 회전, 빠르기 변화 ÷ 최대 속도. 처음 무리(첫 스텝)는 지금 값으로 맞춘다
        hd = np.float32(s.heading[i])
        sp = np.float32(math.sqrt(s.vx[i] * s.vx[i] + s.vy[i] * s.vy[i]))
        if s.birth_step[i] == step:
            s.bal[i, 0] = hd
            s.bal[i, 1] = sp
        if bal_sw:
            dh = float(hd) - float(s.bal[i, 0])
            dh -= _TWO_PI * math.floor((dh + _PI) / _TWO_PI)
            s.obs[i, in0 + BIN_SPIN] = dh / max_turn
            s.obs[i, in0 + BIN_ACCEL] = (float(sp) - float(s.bal[i, 1])) / vmax
        s.bal[i, 0] = hd
        s.bal[i, 1] = sp
        # 고유감각: 근육마다 지친 몫, 온몸의 힘
        if prop_sw:
            tot = 0.0
            for m in range(N_MUSCLE):
                s.obs[i, in0 + BIN_FATIGUE + m] = s.musc_f[i, m]
                tot += s.musc_a[i, m]
            s.obs[i, in0 + BIN_FORCE] = tot / N_MUSCLE
        # 호르몬 수치와 각성(= 노르아드레날린), 옥시토신의 사회 이득
        if gland:
            for g in range(N_NM):
                s.obs[i, in0 + BIN_NM + g] = s.nm[i, g]
            s.obs[i, in0 + BIN_AROUSAL] = s.nm[i, NM_NA]
            mult = 1.0 + bp[BP_OXT_SOCIAL] * float(s.nm[i, NM_OXT])
            for c in range(4):
                s.obs[i, stage0 + IN_HEAR + c] *= mult
            s.obs[i, stage0 + IN_KIN] *= mult
        # 인간 재료 — 호르몬이 스텝 머리에 저장 칸에서 셈해 둔 뇌 입력 빈칸: 생식 수치(테스토스테론) · 친족 단서 · 어미 냄새 방위(cos · sin × 가까움).
        # 꺼져 있으면 저장 칸 · 셈한 값이 모두 0이라 이 칸들은 늘 0이다(옛과 같다). 시상을 안 거치는 겉질 입력 칸이다
        s.obs[i, in0 + BIN_GONAD] = s.hm_T[i]
        s.obs[i, in0 + BIN_KIN] = s.hm_sns[i, 0]
        s.obs[i, in0 + BIN_MOM_C] = s.hm_sns[i, 1]
        s.obs[i, in0 + BIN_MOM_S] = s.hm_sns[i, 2]
        # 든 것 · 에너지 변화(body_own): 지난 body_sense와의 차. 처음 감각하는 개체(처음 무리)는 변화 0
        if own_sw:
            held_val = 0.0
            hh = s.a_held[i]
            if hh >= 0 and s.f_alive[hh] and s.f_holder[hh] == i:
                held_val = float(s.f_energy[hh])
            if s.birth_step[i] == step:
                s.own[i, 0] = 0.0
                s.own[i, 2] = 0.0
            else:
                s.own[i, 0] = s.energy[i] - s.e_last[i]
                s.own[i, 2] = held_val - float(s.held_last[i])
            s.own[i, 1] = held_val
            s.e_last[i] = s.energy[i]
            s.held_last[i] = held_val
    if bp[BP_SIG] != 0.0 or bp[BP_FACE] != 0.0 or bp[BP_SEE_HIT] != 0.0:
        _body_see_par(step, fp, ip, bp[BP_SIG] != 0.0, bp[BP_FACE] != 0.0, bp[BP_SIG_BLUR], s.alive, s.x, s.y, s.heading,
                      s.ids, s.bsig, s.face, s.a_start, s.a_items, s.see_slot, s.see_c, s.see_sig, s.see_face,
                      bp[BP_SEE_HIT] != 0.0, s.hit_tr, s.obs, in0 + BIN_SEE_HIT, s.hm_by)


# ======================= 1b. 보이는 개체: 방위 칸마다 가장 가까운 개체의 서명 · 표정 =======================
@njit(cache=True, parallel=True)
def _body_see_par(step, fp, ip, sig_on, face_on, blur, alive, x, y, heading, ids, bsig, face, a_start, a_items,
                  see_slot, see_c, see_sig, see_face, hit_on, hit_tr, obs, hit_col, hm_by):
    """산 개체마다 시야 S칸(시야각 P_FOV를 S칸으로) 각각에서 가까움이 가장 큰 개체 하나를 찾아 그 서명 · 표정을 적는다.
    hit_on(body_see_hit)이면 보이는 개체의 최근 침 흔적 × 가까움 가운데 가장 큰 값 하나를 obs[i, hit_col](몸 블록 BIN_SEE_HIT)에 쓴다.
    이웃 훑기 · 각도 · 칸 범위(몸이 걸치는 칸 모두) · 가까움 식은 kernels._sense_par의 개체 쪽 고리와 kernels._see를 그대로 본떴다
    (같은 float32 가까움, 같은 순회 순서 · 동률 규칙이라 먹이가 없으면 obs의 개체 시야 칸과 켜진 칸이 같다).
    임시 결정: 먹이가 개체를 가리는 것은 무시한다(개체끼리만 가린다). 서명은 멀수록 흐려진다(S_BODY_BLUR 잡음).
    주의: prange 안에서 상태 묶음을 거쳐 쓰면 쓰기가 사라진다 — 배열을 직접 받는다."""
    n = x.shape[0]
    seed = ip[Q_SEED]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    nsec = ip[Q_SECTORS]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    fov = fp[P_FOV]
    fovea = fp[P_FOVEA]
    face_ecc = fp[P_FACE_ECC]
    body_occ = fp[P_VIS_OCC] > 0.5
    vrange = fp[P_VRANGE]
    vr2 = vrange * vrange
    rad = fp[P_A_RAD]
    reach = int(math.ceil(vrange * inv_cell))
    half = 0.5 * fov
    for i in prange(n):
        if not alive[i]:
            continue
        for sec in range(nsec):
            see_slot[i, sec] = -1
            see_c[i, sec] = 0.0
            for d in range(N_SIG):
                see_sig[i, sec, d] = 0.0
            for d in range(N_FACE):
                see_face[i, sec, d] = 0.0
        xi = x[i]
        yi = y[i]
        hi = heading[i]
        cx = int(xi * inv_cell)
        cy = int(yi * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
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
                    ddy = _wdiff(y[j] - yi, hgt)
                    d2 = ddx * ddx + ddy * ddy
                    if d2 > vr2:
                        continue
                    dist = math.sqrt(d2)
                    ang = math.atan2(ddy, ddx) - hi
                    ang = ang - 6.283185307179586 * math.floor((ang + 3.141592653589793) / 6.283185307179586)
                    if dist <= rad:
                        delta = 3.141592653589793
                    else:
                        delta = math.asin(rad / dist)
                    lo = ang - delta
                    hi_a = ang + delta
                    if body_occ and hm_by[j] == i + 1:     # vision_body_occ: 내가 안은 아기는 앞 가운데 한 칸에만
                        lo = 0.0
                        hi_a = 0.0
                    if hi_a < -half or lo > half:
                        continue
                    s_lo = sec_bin(lo, half, fov, nsec, fovea)
                    s_hi = sec_bin(hi_a, half, fov, nsec, fovea)
                    if s_lo < 0:
                        s_lo = 0
                    if s_hi > nsec - 1:
                        s_hi = nsec - 1
                    gap = dist - rad
                    if gap < 0.0:
                        gap = 0.0
                    cc = np.float32(1.0 - gap / vrange)
                    if cc <= 0.0:
                        continue
                    for sec in range(s_lo, s_hi + 1):
                        if cc > see_c[i, sec]:
                            see_c[i, sec] = cc
                            see_slot[i, sec] = j
        for sec in range(nsec):
            j = see_slot[i, sec]
            if j < 0:
                continue
            if sig_on:
                far = blur * (1.0 - float(see_c[i, sec]))
                for d in range(N_SIG):
                    v = float(bsig[j, d])
                    if far > 0.0:
                        v += far * normal(seed, S_BODY_BLUR, ids[i], (step * nsec + sec) * N_SIG + d)
                    see_sig[i, sec, d] = v
            if face_on and (face_ecc <= 0.0 or abs(sec_center(sec, half, nsec, fovea)) <= face_ecc):
                # 표정은 가운데 쪽 칸에서만 읽힌다(body_face_ecc > 0일 때 · 칸 가운데 각이 한계 안 · 0이면 옛과 같이 어느 칸에서나)
                for d in range(N_FACE):
                    see_face[i, sec, d] = face[j, d]
        if hit_on:
            # 곁 개체의 최근 침: 칸마다 보이는 개체 하나의 흔적 × 가까움, 가장 큰 것 하나(누군지 · 어느 쪽인지는 안 준다)
            mh = 0.0
            for sec in range(nsec):
                j = see_slot[i, sec]
                if j >= 0:
                    v = float(hit_tr[j]) * float(see_c[i, sec])
                    if v > mh:
                        mh = v
            obs[i, hit_col] = mh


@njit(cache=True)
def body_init_sig(s, ip):
    """산 개체의 서명을 새로 뽑고 드러난 서명을 계산한다(body_sig를 이미 사는 세계에서 새로 켤 때 — world.set_config).
    body_inherit의 처음 무리 · 재주입 가지와 같은 식이다."""
    bp = s.body_p
    seed = ip[Q_SEED]
    for i in range(s.x.shape[0]):
        if s.alive[i]:
            _draw_sig(s, i, seed, bp)
            _develop_sig(s, i, seed)


@njit(cache=True)
def _draw_sig(s, i, seed, bp):
    """서명 유전자를 처음 값으로 뽑는다(부모가 없는 개체): 유전자 = 0.5 × 정규(±1에서 자름), 발생 잡음 크기 = 처음 값."""
    for d in range(N_SIG):
        v = bp[BP_SIG_INIT] * normal(seed, S_BODY_SIG, s.ids[i], 2 * N_SIG + 1 + d)
        if v > 1.0:
            v = 1.0
        elif v < -1.0:
            v = -1.0
        s.sig_g[i, d] = v
    s.sig_ng[i] = bp[BP_SIG_NOISE0]


@njit(cache=True)
def _develop_sig(s, i, seed):
    """드러난 서명 = 유전자 + 발생 잡음(개체마다 따로 — 형제도 서로 다르다), ±1에서 자른다. 평생 고정."""
    for d in range(N_SIG):
        v = float(s.sig_g[i, d]) + float(s.sig_ng[i]) * normal(seed, S_BODY_SIG, s.ids[i], N_SIG + 1 + d)
        if v > 1.0:
            v = 1.0
        elif v < -1.0:
            v = -1.0
        s.bsig[i, d] = v


# ======================= 2. 도파민으로 배우기 (임시) =======================
@njit(cache=True)
def body_gate(s):
    """임시 — 뇌 설계가 나오면 갈아 끼운다. 마음의 학습 조절 신호를 손 공식 대신 도파민 수치의 순간 변화로 덮는다:
    mod = tanh(이득 × (도파민 − 깔린 평균)), 깔린 평균은 느리게 따라간다. body_da_learn 스위치 하나로 통째로 끄고 켠다
    (world.step이 스위치가 켜져 있고 마음이 있을 때만 부른다). 마음 갱신(mind_update) 뒤, 뇌 앞."""
    bp = s.body_p
    gain = bp[BP_DA_GAIN]
    rate = bp[BP_DA_RATE]
    for i in range(s.x.shape[0]):
        if not s.alive[i]:
            continue
        da = float(s.nm[i, NM_DA])
        avg = float(s.da_avg[i])
        s.mod[i] = math.tanh(gain * (da - avg))
        s.da_avg[i] = avg + rate * (da - avg)


# ======================= 3. 행동: 근육 · 턱 · 분비 =======================
@njit(cache=True)
def body_act(step, s, fp, ip, basal_mult):
    """뇌 출력을 근육 명령·분비 명령으로 읽는다(뇌 뒤, after_think 앞).
    근육: 쉬는·일하는·지친 세 칸 식으로 힘을 정하고 옛 행동 칸(추력·회전·공격·들기·신호)을 힘으로 덮어쓴다.
    턱: 턱 힘이 문턱을 넘어야 eat가 먹게 jaw_ok를 적는다. 분비: 뇌 출력 + 반사가 분비량, 호르몬 수치가 오르내린다.
    새 비용은 모두 s.energy에서 빼는 동시에 장부 칸에 더한다."""
    bp = s.body_p
    n = s.x.shape[0]
    n_out = s.act.shape[1]
    out0 = int(bp[BP_OUT0])
    jaw_out = int(bp[BP_JAW_OUT])
    muscle = bp[BP_MUSCLE] != 0.0
    jaw_sw = bp[BP_JAW] != 0.0
    gland = bp[BP_GLAND] != 0.0
    reflex_sw = gland and bp[BP_REFLEX_SW] != 0.0
    pain_sw = bp[BP_PAIN] != 0.0
    temp_sw = bp[BP_TEMP] != 0.0
    e_repro = fp[P_E_REPRO]
    basal = fp[P_BASAL] * basal_mult
    floor = bp[BP_FLOOR]
    theta = bp[BP_JAW_THETA]
    jaw_ref = bp[BP_JAW_REFLEX] * fp[P_E_MAX]      # 뇌줄기 섭식 반사: 에너지가 이 값 × 저장 상한 곱 아래이고 뇌의 턱 출력이 음수가 아니면 턱 문을 연다(0 = 꺼짐)
    has_carry = n_out > ACT_CARRY
    tot = s.body_tot
    face_sw = bp[BP_FACE] != 0.0
    face_up = bp[BP_FACE_UP]
    face_decay = bp[BP_FACE_DECAY]
    cmd = np.zeros(N_MUSCLE)
    force = np.zeros(N_MUSCLE)
    sens = np.zeros(N_REFLEX_IN)
    for i in range(n):
        if not s.alive[i]:
            continue
        tot[BT_ALIVE] += 1.0
        asleep = s.asleep[i] > 0.0
        ht = float(s.nm[i, NM_5HT])
        na = float(s.nm[i, NM_NA])
        da = float(s.nm[i, NM_DA])
        ox = float(s.nm[i, NM_OXT])
        co = float(s.nm[i, NM_CORT])
        # ---- 근육 ----
        if muscle:
            thrust = float(s.act[i, ACT_THRUST])
            turn = float(s.act[i, ACT_TURN])
            sg0 = -1.0 if s.act[i, ACT_SIG0] < 0.0 else 1.0
            sg1 = -1.0 if s.act[i, ACT_SIG0 + 1] < 0.0 else 1.0
            for m in range(N_MUSCLE):
                cmd[m] = 0.0
            jv = 0.0
            if not asleep:
                cmd[M_LEG_FWD] = thrust if thrust > 0.0 else 0.0
                cmd[M_LEG_BACK] = -thrust if thrust < 0.0 else 0.0
                cmd[M_TURN_L] = turn if turn > 0.0 else 0.0
                cmd[M_TURN_R] = -turn if turn < 0.0 else 0.0
                if jaw_sw:
                    jv = float(s.act[i, jaw_out])
                    cmd[M_JAW] = jv if jv > 0.0 else 0.0
                av = float(s.act[i, ACT_ATTACK])
                if av > 0.0:
                    cmd[M_STRIKE] = av * (1.0 - bp[BP_S_5HT] * ht) * (1.0 - bp[BP_S_CORT] * co)
                if has_carry:
                    gv = float(s.act[i, ACT_CARRY])
                    cmd[M_GRIP] = gv if gv > 0.0 else 0.0
                cmd[M_VOICE0] = abs(float(s.act[i, ACT_SIG0]))
                cmd[M_VOICE1] = abs(float(s.act[i, ACT_SIG0 + 1]))
            l_on = bp[BP_L_ON] * (1.0 + bp[BP_L_ON_NA] * na)
            if l_on > 1.0:
                l_on = 1.0
            l_off = bp[BP_L_OFF]
            f_mult = 1.0 - bp[BP_F_CORT] * co
            r_mult = bp[BP_REST_SLEEP] if asleep else 1.0
            for m in range(N_MUSCLE):
                ma = float(s.musc_a[i, m])
                mf = float(s.musc_f[i, m])
                mr = 1.0 - ma - mf
                if mr < 0.0:
                    mr = 0.0
                f = bp[BP_F0 + m] * f_mult
                r = bp[BP_R0 + m] * r_mult
                c = cmd[m]
                if ma < c:
                    d = c - ma
                    gain_c = l_on * (d if d < mr else mr)
                else:
                    gain_c = l_off * (c - ma)
                na_ = ma + gain_c - f * ma
                nf_ = mf + f * ma - r * mf
                if na_ < 0.0:
                    na_ = 0.0
                if nf_ < 0.0:
                    nf_ = 0.0
                if na_ + nf_ > 1.0:
                    nf_ = 1.0 - na_
                s.musc_a[i, m] = na_
                s.musc_f[i, m] = nf_
                force[m] = na_
            # 힘 = 일하는 몫 × 이득(1에서 자름). 치기·쥐기는 힘이 문턱 아래면 0
            g_leg = 1.0 + bp[BP_G_LEG_DA] * da + bp[BP_G_LEG_NA] * na
            ff = force[M_LEG_FWD] * g_leg
            fb = force[M_LEG_BACK] * g_leg
            fl = force[M_TURN_L]
            fr = force[M_TURN_R]
            fs_ = force[M_STRIKE] * (1.0 + bp[BP_G_STRIKE_NA] * na)
            fg = force[M_GRIP]
            if ff > 1.0:
                ff = 1.0
            if fb > 1.0:
                fb = 1.0
            if fs_ > 1.0:
                fs_ = 1.0
            if fs_ < floor:
                fs_ = 0.0
            if fg < floor:
                fg = 0.0
            s.act[i, ACT_THRUST] = ff - fb
            s.act[i, ACT_TURN] = fl - fr
            s.act[i, ACT_ATTACK] = fs_
            if has_carry:
                s.act[i, ACT_CARRY] = fg if fg > 0.0 else -1.0
            s.act[i, ACT_SIG0] = sg0 * force[M_VOICE0]
            s.act[i, ACT_SIG0 + 1] = sg1 * force[M_VOICE1]
            # 턱: 힘이 문턱을 넘어야 먹는다
            if jaw_sw:
                s.jaw_ok[i] = 1 if force[M_JAW] >= theta else 0
                if s.jaw_ok[i] == 0 and jaw_ref > 0.0 and not asleep and jv >= 0.0 and s.energy[i] < jaw_ref * s.hm_cap[i]:
                    s.jaw_ok[i] = 1         # 뇌줄기 섭식 반사: 배가 차지 않은 몸은 뇌의 턱 명령이 없어도(문이 안 열렸거나 턱이 지쳤어도) 닿은 먹이를 씹는다. 뇌가 닫기 명령(턱 출력 음수)을 내면 반사는 눌린다(앞뇌의 거부권)
                if s.jaw_ok[i] == 0:
                    tot[BT_JAW_SHUT] += 1.0
            else:
                s.jaw_ok[i] = 1
            c_mus = (bp[BP_C_JAW] * force[M_JAW] + bp[BP_C_GRIP] * force[M_GRIP]) * _hum_size(s.age[i], s.hum_p)    # 인간 재료: 근육 값도 몸 크기를 따른다(자람이 꺼져 있으면 1.0)
            s.energy[i] -= c_mus
            s.ledger[L_MOVE] += c_mus
            tot[BT_COST_MUSCLE] += c_mus
        # ---- 분비 ----
        if gland:
            # 반사의 몸 감각 여섯(순서 고정): 통증 · 허기 · 먹음 · 닿음 · 피로 · 추위. 꺼진 감각은 0
            hunger = 1.0 - s.energy[i] / e_repro
            if hunger < 0.0:
                hunger = 0.0
            elif hunger > 1.0:
                hunger = 1.0
            tch = float(s.touch[i])
            if tch > 1.0:
                tch = 1.0
            cold = float(s.temp_ref[i, 1])
            if cold < 0.0 or not temp_sw:
                cold = 0.0
            sens[RS_PAIN] = float(s.pain[i]) if pain_sw else 0.0
            sens[RS_HUNGER] = hunger
            sens[RS_ATE] = float(s.ate[i])
            sens[RS_TOUCH] = tch
            sens[RS_FATIGUE] = float(s.fatigue[i])
            sens[RS_COLD] = cold
            c_hor = 0.0
            for g in range(N_NM):
                cm = 0.0
                if not asleep:
                    cm = float(s.act[i, out0 + BOUT_NM + g])
                if reflex_sw:
                    for q in range(N_REFLEX_IN):
                        cm += float(s.reflex[i, g, q]) * sens[q]
                cm += s.hm_out[i, g]          # 인간 재료 — 호르몬: 출산 · 젖 물림 · 아기와 닿음 · 울음 소리 · 돌봄 보상이 분비 반사에 더하는 항(꺼져 있으면 0 · 운동 출력에는 닿지 않는다)
                rel = math.tanh(cm)
                if rel < 0.0:
                    rel = 0.0
                v = float(s.nm[i, g])
                dn = bp[BP_DN0 + g]
                if g == NM_CORT:
                    dn = dn * (1.0 + bp[BP_OXT_CORT] * ox)
                v += bp[BP_UP0 + g] * rel * (1.0 - v) - dn * v
                if v < 0.0:
                    v = 0.0
                elif v > 1.0:
                    v = 1.0
                s.nm[i, g] = v
                c_hor += bp[BP_C_GLAND] * rel * s.hm_met[i]      # 인간 재료: 분비 값은 조직 크기(기초 대사 곱)를 따른다(꺼져 있으면 1.0)
            c_aro = (bp[BP_A_NA] * float(s.nm[i, NM_NA]) + bp[BP_A_CORT] * float(s.nm[i, NM_CORT])) * basal * s.hm_met[i]    # 인간 재료: 각성 비용은 기초 대사의 몫이라 기초 대사 곱을 따른다
            s.energy[i] -= c_hor + c_aro
            s.ledger[L_BRAIN] += c_hor
            s.ledger[L_BASAL] += c_aro
            tot[BT_COST_HORMONE] += c_hor
            tot[BT_COST_AROUSAL] += c_aro
            # 번식 명령은 코르티솔이 누른다
            s.act[i, ACT_REPRO] -= bp[BP_REPRO_CORT] * co
        # ---- 표정 색(body_face): 근육 · 분비를 고친 뒤. 본인 뜻과 무관하게 겉으로 새는 정직한 단서(비용 없음) ----
        if face_sw:
            tgt0 = float(s.pain[i]) if pain_sw else 0.0
            tgt1 = 0.0
            if gland:
                tgt1 = bp[BP_FACE_NA] * float(s.nm[i, NM_NA]) + bp[BP_FACE_CORT] * float(s.nm[i, NM_CORT])
                if tgt1 > 1.0:
                    tgt1 = 1.0
            if muscle:
                tgt2 = float(s.musc_a[i, M_STRIKE])
            else:
                tgt2 = float(s.act[i, ACT_ATTACK])
                if tgt2 < 0.0:
                    tgt2 = 0.0
            if tgt2 > 1.0:
                tgt2 = 1.0
            for q in range(N_FACE):
                if q == FACE_PAIN:
                    tg = tgt0
                elif q == FACE_FEAR:
                    tg = tgt1
                else:
                    tg = tgt2
                cur = float(s.face[i, q])
                if tg > cur:
                    cur += face_up * (tg - cur)
                else:
                    cur -= face_decay * (cur - tg)
                s.face[i, q] = cur


# ======================= 4. 출생 뒤: 반사 변이 · 평형·온도 맞춤 =======================
@njit(cache=True, inline="always")
def _bearing_bin(th, half, nsec, fovea):
    """제 몸 기준 방위 th(−π ~ π)의 시야 칸. 시야각(±half) 안이면 0 ~ nsec−1, 밖(옆 · 뒤)이면 마지막 칸 nsec."""
    if th < -half or th > half:
        return nsec
    q = sec_bin(th, half, 2.0 * half, nsec, fovea)
    if q < 0:
        q = 0
    elif q > nsec - 1:
        q = nsec - 1
    return q


@njit(cache=True)
def body_inherit(step, s, fp, ip, basal_mult):
    """스텝 끝(출생·재주입 뒤). 산 개체마다 이번 스텝의 추위를 적어 둔다(다음 스텝 body_sense가 읽는다).
    이번 스텝에 태어난 개체는 반사 칸마다 정규 변이를 받고(처음 무리의 첫 스텝도 같다) 평형 기준을 지금 값으로 맞춘다.
    몸 쪽 감각(스위치가 켜져 있을 때만): 서명 변이·발생(body_sig) · 에너지 기준(body_own) · 맞은 기록을 저장 필드로 옮김(body_dir · body_amount)."""
    bp = s.body_p
    n = s.x.shape[0]
    seed = ip[Q_SEED]
    mut = ip[Q_MUT] != 0
    sigma = bp[BP_REFLEX_SIGMA]
    clip = bp[BP_REFLEX_CLIP]
    sig_sw = bp[BP_SIG] != 0.0
    dir_sw = bp[BP_DIR] != 0.0
    amt_sw = bp[BP_AMOUNT] != 0.0
    own_sw = bp[BP_OWN] != 0.0
    orient_sw = bp[BP_ORIENT_HIT] != 0.0
    half = 0.5 * fp[P_FOV]
    fovea = fp[P_FOVEA]
    nsec = ip[Q_SECTORS]
    # 아픔 소리(body_pain_cry) + 소리 쪽 향하기 반사(body_orient_cry): 이번 스텝에 맞은 산 개체가 확률 p로 소리를 낸다(상태 없는 동전).
    # 꺼져 있으면 낸 개체가 0이라 아래 가지가 하나도 안 돈다(옛과 비트까지 같다)
    cry_sw = bp[BP_ORIENT_CRY] != 0.0
    cry_idx = np.empty(n if cry_sw else 0, np.int64)
    ncry = 0
    if cry_sw:
        cry_p = bp[BP_CRY_P]
        for i in range(n):
            if s.alive[i] and s.birth_step[i] != step and s.hit_t[i] == step and s.hit_amt[i] > 0.0:
                if u01(seed, S_BODY_CRY, step, s.ids[i]) < cry_p:
                    cry_idx[ncry] = i
                    ncry += 1
    cry_r2 = bp[BP_CRY_RANGE] * bp[BP_CRY_RANGE]
    ww = fp[P_W]
    wh = fp[P_H]
    for i in range(n):
        if not s.alive[i]:
            continue
        born = s.birth_step[i] == step
        if ncry > 0 and not born and not (s.hit_t[i] == step and s.hit_amt[i] > 0.0):
            # 반경 안에서 가장 가까운 아픔 소리가 시야 밖이면 그쪽으로 돌아본다(제가 맞은 스텝은 건너뛴다 — 맞은 쪽 향하기가 먼저다).
            # 아래의 닿음 방위(touch_in · ctc_bear)가 돌아본 뒤의 방향으로 적히게 이 자리(방위 칸을 적기 전)에서 돈다
            cbest = -1.0
            cdx = 0.0
            cdy = 0.0
            for c in range(ncry):
                j = cry_idx[c]
                ddx = _wdiff(s.x[j] - s.x[i], ww)
                ddy = _wdiff(s.y[j] - s.y[i], wh)
                d2 = ddx * ddx + ddy * ddy
                if d2 > 0.0 and d2 <= cry_r2 and (cbest < 0.0 or d2 < cbest):
                    cbest = d2
                    cdx = ddx
                    cdy = ddy
            if cbest > 0.0:
                cb = math.atan2(cdy, cdx)
                th = cb - float(s.heading[i])
                th -= _TWO_PI * math.floor((th + _PI) / _TWO_PI)
                if th < -half or th > half:
                    hd = cb - mid_center(half, nsec, fovea)
                    hd -= _TWO_PI * math.floor(hd / _TWO_PI)
                    s.heading[i] = hd
        # 새 변이 모형(mut_model = 1): 부모 나이 배율의 sqrt를 변이 표준편차에 곱한다(변이율이 r배 = 분산이 r배). 꺼져 있으면 1.0이라 옛 식과 비트까지 같다
        am = math.sqrt(mut_age_mult(fp, ip, s.page_m[i])) if born else 1.0
        if born and sig_sw:
            # 서명: 부모에게서 받은 것(유전자가 0이 아님)은 변이, 처음 무리 · 재주입(전부 0)은 새로 뽑는다. 그다음 발생 잡음으로 드러낸다
            fresh = s.sig_ng[i] == 0.0
            for d in range(N_SIG):
                if s.sig_g[i, d] != 0.0:
                    fresh = False
            if fresh:
                _draw_sig(s, i, seed, bp)
            elif mut:
                for d in range(N_SIG):
                    v = float(s.sig_g[i, d]) + bp[BP_SIG_SIGMA] * am * normal(seed, S_BODY_SIG, s.ids[i], d)
                    if v > 1.0:
                        v = 1.0
                    elif v < -1.0:
                        v = -1.0
                    s.sig_g[i, d] = v
                v = float(s.sig_ng[i]) + bp[BP_SIG_NOISE_SIGMA] * am * normal(seed, S_BODY_SIG, s.ids[i], N_SIG)
                if v < 0.0:
                    v = 0.0
                elif v > bp[BP_SIG_NOISE_MAX]:
                    v = bp[BP_SIG_NOISE_MAX]
                s.sig_ng[i] = v
            _develop_sig(s, i, seed)
        if born and own_sw:
            s.e_last[i] = s.energy[i]       # 첫 감각의 변화가 0이 되게(든 것은 없다)
            s.held_last[i] = 0.0
        if dir_sw or amt_sw:
            # 이번 스텝에 맞아 잃은 것 · 닿음의 방위를 저장 필드로 옮긴다(다음 스텝 body_sense · 뇌 배선이 읽는다). 태어난 개체는 0
            s.lost[i] = 0.0
            for q in range(nsec + 1):
                s.hit_in[i, q] = 0.0
                s.touch_in[i, q] = 0.0
            for q in range(4):
                s.ctc_bear[i, q] = 0.0
            if not born:
                hit_now = s.hit_t[i] == step
                amt = 0.0
                hdx = 0.0
                hdy = 0.0
                if hit_now:
                    amt = s.hit_amt[i]
                    hdx = s.hit_dx[i]
                    hdy = s.hit_dy[i]
                s.lost[i] = amt
                if dir_sw:
                    hd = float(s.heading[i])
                    hbin = nsec           # 맞은 방위의 칸(시야 밖이거나 방위가 없으면 마지막 칸)
                    if hdx != 0.0 or hdy != 0.0:
                        th = math.atan2(hdy, hdx) - hd
                        th -= _TWO_PI * math.floor((th + _PI) / _TWO_PI)
                        if orient_sw and amt > 0.0 and (th < -half or th > half):
                            # 향하기 반사: 시야 밖에서 맞았으면 맞은 쪽으로 돌아본다. 맞은 방위가 가운데 칸(nsec ÷ 2)의 한가운데에 오게 돌려
                            # 다음 스텝의 눈이 때린 것을 그 칸에서 본다(칸 경계에 걸리지 않게 반 칸 비낀다)
                            th = mid_center(half, nsec, fovea)
                            hd = math.atan2(hdy, hdx) - th
                            hd -= _TWO_PI * math.floor(hd / _TWO_PI)
                            s.heading[i] = hd
                        hbin = _bearing_bin(th, half, nsec, fovea)
                        s.ctc_bear[i, 2] = math.cos(th)
                        s.ctc_bear[i, 3] = math.sin(th)
                    if hit_now and amt > 0.0:
                        s.hit_in[i, hbin] = amt
                    if s.touch[i] > 0.0:
                        tbin = nsec
                        tdx = -s.dispx[i]
                        tdy = -s.dispy[i]
                        if tdx != 0.0 or tdy != 0.0:
                            th = math.atan2(tdy, tdx) - hd
                            th -= _TWO_PI * math.floor((th + _PI) / _TWO_PI)
                            tbin = _bearing_bin(th, half, nsec, fovea)
                            s.ctc_bear[i, 0] = math.cos(th)
                            s.ctc_bear[i, 1] = math.sin(th)
                        elif hit_now:
                            tbin = hbin        # 밀림이 없고 맞기만 했으면 맞은 방위
                            s.ctc_bear[i, 0] = s.ctc_bear[i, 2]
                            s.ctc_bear[i, 1] = s.ctc_bear[i, 3]
                        s.touch_in[i, tbin] = 1.0
        if born:
            s.temp_ref[i, 1] = basal_mult - 1.0
            s.bal[i, 0] = s.heading[i]
            s.bal[i, 1] = math.sqrt(s.vx[i] * s.vx[i] + s.vy[i] * s.vy[i])
            if mut:
                for g in range(N_NM):
                    for q in range(N_REFLEX_IN):
                        v = float(s.reflex[i, g, q]) + sigma * am * normal(seed, S_BODY_GENE, s.ids[i], g * N_REFLEX_IN + q)
                        if v > clip:
                            v = clip
                        elif v < -clip:
                            v = -clip
                        s.reflex[i, g, q] = v
        else:
            s.temp_ref[i, 1] = basal_mult * (1.0 - s.huddle_cut[i]) - 1.0
