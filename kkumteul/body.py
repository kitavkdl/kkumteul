"""몸 2.0 물결 1: 근육 세 칸 식 · 턱 문 · 분비샘·반사 · 통증·온도·평형·고유감각·시간 감각 · 도파민으로 배우기.

설계 docs/body2.md. 한 스텝 안의 갈고리 넷(world.step이 body_enabled일 때만 부른다):
body_sense(감각 뒤) → body_gate(마음이 있을 때, 뇌 앞) → body_act(뇌 뒤) → body_inherit(출생 뒤).

규칙은 kernels.py와 같다: 난수는 rng의 상태 없는 해시만, fastmath 없음, 에너지 비용은 s.energy에서 빼는 동시에
장부 칸에 더한다(에너지가 생기는 길은 만들지 않는다). 모두 순차 커널(prange 없음)이라 상태 묶음 s를 거쳐 쓴다.
설정 묶음은 칸 수가 고정인 P_*·Q_*에 더하지 않고 여기의 제 묶음(s.body_p)을 쓴다. 숫자는 모두 임시 결정이다.
"""
import math

import numpy as np
from numba import njit

from .config import (ACT_ATTACK, ACT_CARRY, ACT_REPRO, ACT_SIG0, ACT_THRUST, ACT_TURN, BIN_AROUSAL, BIN_ACCEL, BIN_FATIGUE,
                     BIN_FORCE, BIN_NM, BIN_PAIN, BIN_SINCE_MEAL, BIN_SINCE_PAIN, BIN_SPIN, BIN_TEMP, BOUT_JAW, BOUT_NM,
                     IN_HEAR, IN_KIN, M_GRIP, M_JAW, M_LEG_BACK, M_LEG_FWD, M_STRIKE, M_TURN_L, M_TURN_R, M_VOICE0,
                     M_VOICE1, N_INTERNAL, N_MUSCLE, N_NM, N_REFLEX_IN, NM_5HT, NM_CORT, NM_DA, NM_NA, NM_OXT, RS_ATE,
                     RS_COLD, RS_FATIGUE, RS_HUNGER, RS_PAIN, RS_TOUCH)
from .kernels import (BP_JAW, BP_JAW_BIAS, BP_JAW_OUT, BP_ON, BP_REFLEX0, L_BASAL, L_BRAIN, L_MOVE, N_BP_HEAD, P_BASAL,
                      P_E_REPRO, P_MAX_TURN, P_VMAX, Q_MUT, Q_SEED, TOUCH_HIT)
from .rng import S_BODY_GENE, normal

# ---- 세계 배열 body_tot(저장하지 않는 누계) 칸 ----
BT_COST_MUSCLE, BT_COST_HORMONE, BT_COST_AROUSAL, BT_JAW_SHUT, BT_ALIVE, N_BT = range(6)

# ---- 설정 묶음 body_p의 칸: 머리(BP_ON ~ BP_REFLEX0 + 30)는 kernels.py가 읽으므로 거기에 있고, 이어서 이 파일이 쓰는 칸 ----
(BP_MUSCLE, BP_GLAND, BP_REFLEX_SW, BP_PAIN, BP_TEMP, BP_BALANCE, BP_PROPRIO, BP_CLOCK,
 BP_IN0, BP_OUT0, BP_STAGE0,
 BP_L_ON, BP_L_OFF, BP_L_ON_NA, BP_REST_SLEEP, BP_F_CORT, BP_FLOOR,
 BP_G_LEG_DA, BP_G_LEG_NA, BP_G_STRIKE_NA, BP_S_5HT, BP_S_CORT, BP_REPRO_CORT, BP_JAW_THETA,
 BP_C_JAW, BP_C_GRIP, BP_C_GLAND, BP_A_NA, BP_A_CORT, BP_OXT_CORT, BP_OXT_SOCIAL,
 BP_PAIN_DECAY, BP_PAIN_HIT, BP_PAIN_POISON, BP_TEMP_RATE, BP_SINCE_SCALE, BP_DA_GAIN, BP_DA_RATE,
 BP_REFLEX_SIGMA, BP_REFLEX_CLIP) = range(N_BP_HEAD, N_BP_HEAD + 40)
BP_F0 = N_BP_HEAD + 40            # 근육 아홉의 지침 F
BP_R0 = BP_F0 + N_MUSCLE          # 근육 아홉의 회복 R
BP_UP0 = BP_R0 + N_MUSCLE         # 호르몬 다섯의 오름
BP_DN0 = BP_UP0 + N_NM            # 호르몬 다섯의 내림
N_BP = BP_DN0 + N_NM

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
    bp[BP_STAGE0] = float(2 * cfg.vision_sectors + N_INTERNAL)      # 2~4단계 입력 블록의 첫 번호(옥시토신이 닮음·듣기를 곱한다)
    bp[BP_L_ON], bp[BP_L_OFF], bp[BP_L_ON_NA] = cfg.body_l_on, cfg.body_l_off, cfg.body_l_on_na
    bp[BP_REST_SLEEP], bp[BP_F_CORT], bp[BP_FLOOR] = cfg.body_rest_sleep, cfg.body_f_cort, cfg.body_force_floor
    bp[BP_G_LEG_DA], bp[BP_G_LEG_NA], bp[BP_G_STRIKE_NA] = cfg.body_gain_leg_da, cfg.body_gain_leg_na, cfg.body_gain_strike_na
    bp[BP_S_5HT], bp[BP_S_CORT], bp[BP_REPRO_CORT] = cfg.body_strike_5ht, cfg.body_strike_cort, cfg.body_repro_cort
    bp[BP_JAW_THETA] = cfg.body_jaw_theta
    bp[BP_C_JAW], bp[BP_C_GRIP], bp[BP_C_GLAND] = cfg.body_cost_jaw, cfg.body_cost_grip, cfg.body_cost_gland
    bp[BP_A_NA], bp[BP_A_CORT] = cfg.body_arousal_na, cfg.body_arousal_cort
    bp[BP_OXT_CORT], bp[BP_OXT_SOCIAL] = cfg.body_oxt_cort, cfg.body_oxt_social
    bp[BP_PAIN_DECAY], bp[BP_PAIN_HIT], bp[BP_PAIN_POISON] = cfg.body_pain_decay, cfg.body_pain_hit, cfg.body_pain_poison
    bp[BP_TEMP_RATE], bp[BP_SINCE_SCALE] = cfg.body_temp_rate, cfg.body_since_scale
    bp[BP_DA_GAIN], bp[BP_DA_RATE] = cfg.body_da_gain, cfg.body_da_rate
    bp[BP_REFLEX_SIGMA], bp[BP_REFLEX_CLIP] = cfg.body_reflex_sigma, cfg.body_reflex_clip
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
    for i in range(n):
        if not s.alive[i]:
            continue
        # 통증: 촉각과 따로. 맞음(닿음 ≥ TOUCH_HIT)·독(hurt)이 올리고 스텝마다 가라앉는다
        hit = s.touch[i] >= TOUCH_HIT
        poisoned = s.hurt[i] > 0.0
        pain = 0.0
        if pain_sw:
            pain = float(s.pain[i]) * (1.0 - bp[BP_PAIN_DECAY])
            if hit:
                pain += bp[BP_PAIN_HIT] * (1.0 - pain)
            if poisoned:
                pain += bp[BP_PAIN_POISON] * (1.0 - pain)
            s.obs[i, in0 + BIN_PAIN] = pain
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
    has_carry = n_out > ACT_CARRY
    tot = s.body_tot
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
                if s.jaw_ok[i] == 0:
                    tot[BT_JAW_SHUT] += 1.0
            else:
                s.jaw_ok[i] = 1
            c_mus = bp[BP_C_JAW] * force[M_JAW] + bp[BP_C_GRIP] * force[M_GRIP]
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
                c_hor += bp[BP_C_GLAND] * rel
            c_aro = (bp[BP_A_NA] * float(s.nm[i, NM_NA]) + bp[BP_A_CORT] * float(s.nm[i, NM_CORT])) * basal
            s.energy[i] -= c_hor + c_aro
            s.ledger[L_BRAIN] += c_hor
            s.ledger[L_BASAL] += c_aro
            tot[BT_COST_HORMONE] += c_hor
            tot[BT_COST_AROUSAL] += c_aro
            # 번식 명령은 코르티솔이 누른다
            s.act[i, ACT_REPRO] -= bp[BP_REPRO_CORT] * co


# ======================= 4. 출생 뒤: 반사 변이 · 평형·온도 맞춤 =======================
@njit(cache=True)
def body_inherit(step, s, fp, ip, basal_mult):
    """스텝 끝(출생·재주입 뒤). 산 개체마다 이번 스텝의 추위를 적어 둔다(다음 스텝 body_sense가 읽는다).
    이번 스텝에 태어난 개체는 반사 칸마다 정규 변이를 받고(처음 무리의 첫 스텝도 같다) 평형 기준을 지금 값으로 맞춘다."""
    bp = s.body_p
    n = s.x.shape[0]
    seed = ip[Q_SEED]
    mut = ip[Q_MUT] != 0
    sigma = bp[BP_REFLEX_SIGMA]
    clip = bp[BP_REFLEX_CLIP]
    for i in range(n):
        if not s.alive[i]:
            continue
        born = s.birth_step[i] == step
        if born:
            s.temp_ref[i, 1] = basal_mult - 1.0
            s.bal[i, 0] = s.heading[i]
            s.bal[i, 1] = math.sqrt(s.vx[i] * s.vx[i] + s.vy[i] * s.vy[i])
            if mut:
                for g in range(N_NM):
                    for q in range(N_REFLEX_IN):
                        v = float(s.reflex[i, g, q]) + sigma * normal(seed, S_BODY_GENE, s.ids[i], g * N_REFLEX_IN + q)
                        if v > clip:
                            v = clip
                        elif v < -clip:
                            v = -clip
                        s.reflex[i, g, q] = v
        else:
            s.temp_ref[i, 1] = basal_mult * (1.0 - s.huddle_cut[i]) - 1.0
