"""뇌 2.0 조각 15: 말 부위(brain2_lang) — 영어 낱말 24개를 뜻과 1:1로 짝지어 주고, 쓰임은 뇌에 맡긴다. 낱말 표는 lexicon.py.

생물학 참고(가볍게 본뜬 것): 버빗원숭이의 경보음은 포식자마다 소리가 다르고(대상이 있으면 그 소리가 나오려는 타고난 기울임), 듣는 쪽은 소리만으로 그 포식자에 맞는 반응을
한다(Seyfarth · Cheney · Marler 1980) — "타고난 짝"과 "떠올림"이 그 둘이다. 소리를 낼지 말지는 기저핵 – 운동 겉질 고리가 문으로 정하고(목소리 통로 — 입 고리에서 턱과 다툰다),
어느 소리인지는 겉질(브로카 쪽)이 고른다 — 타고난 기울임 위에 겉질이 덧씌울 수 있어야 거짓 경보(먹이를 차지하려는 가짜 경보음 — Munn 1986 · Wheeler 2009)와 소리의 차례가 나온다.
제가 낸 소리는 운동 명령의 사본으로 제 겉질에 돌아오고(차례 잇기의 바탕), 들은 소리는 청각 겉질을 거쳐 겉질에 들어간다. 듣는 쪽이 소리를 얼마나 믿는가가 유전이라
속는 쪽이 진화로 귀를 닫을 수 있다.

듣는 쪽 평생 배움(lang_hear_eta > 0 · 기본 꺼짐): 파블로프식 감각-감각 연합이자 표상 매개 학습이다(Holland 1990 — 소리가 그 소리가 예고하는 먹이의 표상을 불러낸다).
청각 겉질에서 연합 겉질로 가는 평생 연합이 한 개체의 행렬 V[k, j](들은 낱말 k × 뜻 낱말 j · 24 × 24 · [0, 1](배경 대비를 켜면 [−1, 1]) · 유전 아님 · 태어날 때 0)이다.
들은 낱말이 흔적(낱말 · 세기 1 — 가장 최근 것 하나, 새로 들으면 덮는다)을 남기고, 흔적이 남은 동안 스텝마다 V[k, j] += η × 흔적 × (m_j − V[k, j])로 낱말 k가
뒤따라 오는 뜻 m_j를 예측하게 된다(델타 규칙). m_j는 들은 개체 자신의 lang_sense가 낸 "참인 정도"이고, **들은 바로 다음 스텝의 m부터** 쓴다(예고하는 것을 배우니까 —
lang_evoke가 그 스텝 맨 앞에서 옛 흔적으로 배운 뒤에 새 흔적을 덮고 · 크기를 lang_elig 몫으로 줄이므로 낱말을 들은 스텝의 m은 안 쓴다).
배경 대비(lang_hear_contrast > 0 · 기본 꺼짐): 동물의 조건 학습은 배경 대비다 — 소리가 배경보다 더 예고하는 것만 배운다(Rescorla 1968 우연성 · Rescorla–Wagner 1972의 배경 단서).
개체마다 평소 m의 이동 평균 mbar_j(24칸 · 평생 상태 lang_vbar · 유전 아님 · **태어날 때 0**에서 시작해 스텝마다 mbar_j += lang_hear_bar_rate × (m_j − mbar_j) — 첫 m으로 두려면
"처음인가" 표시 칸이 하나 더 필요해 0에서 시작을 골랐다. 그래서 처음 100스텝쯤은 배경이 덜 쌓여 옛 동작에 가깝다)을 두고, 배움 목표를 m_j − lang_hear_contrast × mbar_j로 바꾼다:
V[k, j] += η × 흔적 × ((m_j − c × mbar_j) − V[k, j]) 이고 V는 [−1, 1]이다(음수 = 그 낱말 뒤에 그 뜻이 평소보다 덜 온다). 배운 떠올림은 V의 부호대로다 — LE_ADD · LE_VIS는
e_j = (식) × V[k, j] 그대로(음수면 그 뜻 칸을 낮춘다), LE_MUL은 V > 0일 때만(곱 효과를 음수로 뒤집으면 키우게 된다). mbar는 꺼져 있으면(contrast 0) 갱신하지 않는다 — 옛 동작과 비트까지 같다.
보상 배움(lang_hear_reward > 0 · 기본 꺼짐): 예측이 아니라 결과로 배운다 — Roth–Erev 강화 학습(Roth & Erev 1995)을 낱말에 단 꼴이다. 개체마다 평생 표 Q[낱말 k, 행동 a](24 × 8 · [−1, 1] ·
유전 아님 · 태어날 때 0)가 있고, 행동 a는 기저핵 문의 통로 여덟(앞 · 뒤 · 왼 · 오른 · 치기 · 들기 · 주기 · 턱 = 먹기)이다. 낱말 k를 들은 스텝에 문 지난 명령이 lang_hear_reward_act 이상인 통로 a마다
흔적 e[k, a] = 1을 세우고(lang_post), 흔적은 스텝마다 (1 − 1/lang_hear_reward_win)씩 남는다. 그 스텝(과 뒤 스텝들)에 먹어서 들어온 양 ÷ 번식 문턱에서 개체 자신의 평소 이득 이동 평균(배경)을 뺀 것을 r로,
Q[k, a] += lang_hear_reward × r × e[k, a](세계의 hear_reward_tail이 스텝 끝에 먹기 · 덤불 뜯기가 끝난 뒤 한다). 득이 날 때만 남고 손해(배경보다 못함)면 내려간다. 쓰임은 **뇌 안**이다:
낱말 k를 들으면 통로 a의 문 문턱 θ_a를 lang_hear_reward_gain × 믿음 × Q[k, a]만큼 낮춘다(_gate_loop — lang_push와 같은 자리 · 같은 길. 근육에 바로 꽂지 않는다). gain = 0이면 배우기만 한다.
난수 · 에너지를 안 쓴다(에너지 장부와 무관 — 읽기만 한다). 평소 이득 mbar와 같은 단순화로 배경은 0에서 시작한다(처음 100스텝쯤은 배경이 덜 쌓여 r이 후하다).
배운 떠올림: 낱말 k를 들으면 타고난 떠올림 뒤에 낱말 j마다 e_j = lang_hear_learn × 믿음 × lang_evoke × V[k, j]로 j의 뜻 칸(감각 칸 쪽 효과 LE_VIS · LE_ADD · LE_MUL만 —
돌기 · 문턱 밀기 · 도파민은 타고난 반사라 배운 몫이 아니다)을 얹는다. 믿음은 들은 낱말 k의 믿음 유전자이고 lang_hear_tie는 곱하지 않는다(타고난 짝을 끈 대조 팔에서도
배운 떠올림은 일한다). 난수 · 에너지 · 먹은 양 · 배움 값(뇌 칸 비용) 모두 안 건드린다.

한 개체의 줄(b · g)만 만지는 numba 함수 셋 + 세계 쪽 커널 둘이다. **난수를 쓰지 않는다**(같으면 낮은 칸).

  lang_sense  시상 앞(날감각): 낱말마다 "참인 정도" m_k ∈ [0, 1]를 제 감각 · 몸 신호 · 뇌 안 상태에서 낸다(K_LANG_M). 떠올림이 얹히기 전의 감각을 읽는다(들은 말을 되뇌지 않게).
  lang_evoke  뇌 블록 입력을 쓴 뒤(시상 뒤 — 떠올림은 시상을 안 거치는 겉질 쪽 표상이다): ㉠ 직전에 제가 낸 낱말 → 유전 가중치(lang_own · 24 × 4) → 뇌 블록 입력 4칸
              ㉡ 들은 낱말 → 유전 가중치(lang_in · 24 × 6) → 뇌 블록 입력 6칸 + 말한 쪽 방향 2칸(× 유전 이득 lang_dir) ㉢ 떠올림: e = lang_hear_tie × 믿음(유전 lang_trust) × lang_evoke 만큼
              그 낱말의 뜻 칸에 약한 복사(lexicon.py의 표). 가중치의 처음 값은 모두 0이라 켠 순간의 겉질 입력은 떠올림뿐이다. 에너지 · 먹은 양 · 몸 신호는 안 건드린다.
  lang_post   운동핵 뒤: 문을 지난 목소리 명령 |act[목소리]|가 lang_gate_thr 위일 때만 낱말 하나를 낸다 — argmax_k z_k,
              z_k = lang_say_tie × 이득_k(유전 lang_tie) × m_k ÷ (1 + 적응_k) + Σ_j (W_유전[k, j] + W_평생[k, j]) × h_j.
              첫 항이 타고난 짝, 둘째 항이 겉질이 마음대로 고르는 길(유전 lang_say · 처음 값 0 — 평생 몫은 lang_eta > 0일 때만 3인자 꼴로 배운다).
              가장 큰 z가 lang_z_min 아래면 문이 열려도 말이 없다. 낸 낱말은 K_LANG_S의 LS_SAID에 남아 ① 다음 스텝 제 뇌 입력 ② 이웃의 듣기 ③ 비용 · 기록이 읽는다.
  hear_pass   (세계 — 감각 뒤 · brain2_pre 앞) 듣는 반경(hear_range) 안에서 가장 가까운 "지난 스텝에 말한 개체"의 낱말 하나와 그 방향을 듣는 쪽 줄에 적는다. 덤불의 가까움 · 제 것도 여기서 적는다.
  speak_tail  (세계 — brain2_post 뒤) 말 한 번의 에너지 값 lang_cost를 몸에서 빼는 동시에 장부의 이동 칸(L_MOVE — 옛 신호 비용과 같은 칸)에 적고 낱말별 누계를 센다.
  hear_reward_tail  (세계 — 스텝 끝, 먹기 · 덤불 뜯기 뒤 · 죽음 · 출생 앞) 보상 배움(lang_hear_reward > 0): 이번 스텝에 먹어 들어온 양으로 Q를 고치고 흔적을 줄인다. 읽기만 한다 — 에너지를 안 건드린다.

말 부위 둘째 묶음(기본 꺼짐 · 넷 다 끄면 옛 동작과 비트까지 같다): 24낱말이 모두 "지금 이 스텝의 나"라 남 · 지난 일 · 앞일 · 약속을 말할 길이 없었다 — 말로 된 규칙 · 벌의 재료.
  lang_third     3인칭: hit · give · eat · pain의 m을 시야 안 가장 가까운 남(몸의 see_slot 가운데 가까움이 가장 큰 칸의 개체)의 것으로. 세계의 hear_pass가 적는다 —
                 hit · give는 그 개체가 지난 스텝 문을 지난 명령(그 개체의 lang_post가 적어 둔 제 행동 칸), eat · pain은 이번 스텝 그 개체의 몸 신호(먹어 들어온 양 · 통증). 아무도 안 보이면 0.
  lang_m_tau     지난 일: 사건 낱말 hit · give · eat · pain의 m을 지수 이동평균 ema += (m − ema) / tau로(eat · pain은 lang_sense, hit · give는 lang_post에서).
  lang_intent    앞일: eat · hit · go · stop · give의 m을 이번 스텝 일어난 일 대신 기저핵 문을 지나기 전 겉질의 제안 크기 K_CH_U(motor_step이 문을 곱하기 전에 적은 값 —
                 문 병변이면 act 그대로)로: eat = 턱 · hit = 치기 · give = 주기 · go = 앞 · stop = 1 − max(앞, 뒤). 문이 닫혀 행동이 안 나가도 "치려 한다"가 참이 된다(위협 · 예고 · 약속).
  lang_self_bind 제 말 묶기: 낱말을 내면 N스텝 동안 그 낱말을 제 떠올림에도 얹는다(들은 낱말과 같은 세기 lang_hear_tie × 믿음 × lang_evoke — 방향이 없으므로 칸 효과 LE_ADD · LE_MUL과
                 문턱 밀기 LE_PUSH · 도파민 LE_DA만, 시야 칸 LE_VIS · 돌기 LE_TURN은 안 한다). 새 낱말을 내면 그 낱말로 덮고 N을 다시 센다. 잠든 동안에는 얹지 않고 수만 준다.
  겹칠 때: 한 낱말에 3인칭 → 이동평균 → 의도 차례로 덮는다(이동평균은 3인칭 값을 평균하고, 의도를 켜면 eat · hit · give는 의도가 이긴다 — pain은 3인칭 · 이동평균만, go · stop은 의도만).
  묶기는 m과 무관하게 따로 돈다. 난수를 안 쓰고 에너지를 안 건드린다.
"""
import math

import numpy as np
from numba import njit, prange

from .brain2 import (AO_ATTR, BI_ATE, BI_ENERGY, BI_FATIGUE, BI_PAIN, BI_TEMP, BIN2_A, BIN2_ATTR, BIN2_BURST0, BIN2_FEAR, BIN2_LANG_DIR,
                     BIN2_LANG_H0, BIN2_LANG_O0, BIN2_S, BQ_IN0, BQ_LG_ADAPT, BQ_LG_ADAPT_DECAY, BQ_LG_BAR_RATE, BQ_LG_CONTRAST, BQ_LG_DA, BQ_LG_ELIG, BQ_LG_ETA, BQ_LG_EVOKE,
                     BQ_LG_FOV, BQ_LG_FOVEA, BQ_LG_HEAR, BQ_LG_HEAR_ETA, BQ_LG_HR, BQ_LG_HR_ACT, BQ_LG_HR_BAR, BQ_LG_HR_GAIN, BQ_LG_HR_WIN, BQ_LG_HEAR_R, BQ_LG_LEARN, BQ_LG_PUSH, BQ_LG_SAY, BQ_LG_THR, BQ_LG_TURN, BQ_LG_TURN_F, BQ_LG_VRANGE, BQ_LG_ZMIN, BQ_ON, CBO_LOST,
                     CH_VOICE0, G_LANG_DIR, G_LANG_IN, G_LANG_OWN, G_LANG_SAY, G_LANG_TIE, G_LANG_TRUST, G_SETPOINT, K_AM_OUT, K_CB_OUT, K_DW,
                     K_LANG_A, K_LANG_B, K_LANG_H, K_LANG_HS, K_LANG_M, K_LANG_S, K_LANG_V, K_LANG_W, K_NM_BURST, K_PERSIST, K_SLEEP, L_H, L_SW_AMYG, L_SW_CB, L_SW_LANG,
                     L_SW_NM, L_SW_SLEEP, LS_BUSH, LS_DW, LS_ELIG_A, LS_ELIG_K, LS_EV, LS_H_COS, LS_H_NEAR, LS_H_SIN, LS_HEARD, LS_HR_B, LS_HR_K, LS_HT_A, LS_HT_K, LS_MINE,
                     LS_N_HEARD, LS_N_SAID, LS_PUSH, LS_SAID, LS_TURN, LS_VOICE, LS_ZMAX, LS_ZTRUE, HG_BAR, HG_INIT, HG_PREV, HR_CH, HR_E0, HR_G0, HR_NAMES, HR_Q0, N_HR_A, N_LEMB_H, N_LEMB_O, PS_A, PS_FEAR, SL_ASLEEP,
                     SL_S, BQ_LG_BIND, BQ_LG_INTENT, BQ_LG_MTAU, BQ_LG_THIRD, CH_BACK, CH_FWD, CH_GIVE, CH_JAW, CH_STRIKE, HR_L2, K_CH_U, L_SW_GATE, L2_EMA0, L2_OWN_GIVE,
                     L2_OWN_HIT, L2_SEEN, L2_TH0, LS_SB_K, LS_SB_N, N_L2)
from .brain2_core import _da_signal
from .human_body import voice_mult as _hum_voice
from .visionmap import sec_bin
from .config import ACT_ATTACK, ACT_GIVE, ACT_TURN, IN_KIN, N_BODY_IN, N_BRAIN_IN, N_INTERNAL, N_STAGE_IN, NM_DA
from .kernels import KIND_BUSH, L_MOVE, P_E_REPRO, P_H, P_INV_CELL, P_W, Q_GH, Q_GW, _wdiff
from .lexicon import (COLD_GAIN, EAT_REF, HIT_TOUCH, IB_ATE, IB_ENERGY, IB_SMELL, IB_TOUCH, IB_VFWD, IB_VSIDE, KIN_MIN, LB_A, LB_ATTR,
                      LB_BURST_DA, LB_FEAR, LB_S, LE_ADD, LE_DA, LE_MUL, LE_NONE, LE_PUSH, LE_TURN, LE_TURN_F, LE_VIS, LEX_EV, MAX_EV, N_WORDS, R_BASE,
                      R_BODY, R_BRAIN, R_EXT, R_STAGE, STOP_V, W_AWAY, W_BAD, W_BUSH, W_COLD, W_COME, W_EAT, W_FEAR, W_FOOD, W_FULL, W_GIVE,
                      W_GO, W_GOOD, W_HIT, W_HUNGRY, W_KIN, W_ME, W_MINE, W_NO, W_PAIN, W_SLEEP, W_STOP, W_TIRED, W_YES, W_YOU, WORDS)

# 낱말 표가 숫자로 적은 뇌 블록 칸이 brain2.py의 것과 같은가(lexicon.py는 brain2.py를 못 읽는다)
assert (LB_BURST_DA, LB_A, LB_S, LB_FEAR, LB_ATTR) == (BIN2_BURST0 + NM_DA, BIN2_A, BIN2_S, BIN2_FEAR, BIN2_ATTR)
assert (IB_ENERGY, IB_VFWD, IB_VSIDE, IB_TOUCH, IB_ATE, IB_SMELL) == (0, 2, 3, 4, 5, 6) and N_INTERNAL == 8

LANG_W_CLIP = 3.0            # 평생 가중치의 안전 끈(유전 가중치의 범위와 같다)
LANG_ELIG_MIN = 1e-3         # 적격 흔적이 이 아래면 배우지 않는다

# 실행 폴더의 talk 기록 한 줄: 말한 스텝 · 말한 개체 id · 낱말 번호 · 자리(들릴 때의 자리) · 그 말을 들은 개체 가운데 가장 가까운 개체의 id(−1 = 아무도 못 들음)
TALK_DTYPE = np.dtype([("step", "<i8"), ("id", "<i8"), ("word", "<i2"), ("x", "<f4"), ("y", "<f4"), ("heard", "<i8")])
TALK_HEADER = "step\tid\tword\tx\ty\theard_by\n"


@njit(cache=True)
def _c01(v):
    """[0, 1]로 묶는다(NaN은 0)."""
    if v != v:
        return 0.0
    return min(max(v, 0.0), 1.0)


@njit(cache=True)
def _c11(v):
    """[−1, 1]로 묶는다(NaN은 0)."""
    if v != v:
        return 0.0
    return min(max(v, -1.0), 1.0)


@njit(cache=True)
def _ema(b, k, v, tau):
    """지수 이동평균 한 걸음: b[k] += (v − b[k]) / tau, 새 평균을 돌려준다(말 부위 둘째 묶음 lang_m_tau)."""
    e = b[k] + (v - b[k]) / max(tau, 1.0)
    b[k] = e
    return _c01(b[k])


@njit(cache=True)
def _cand(b, L, act, out_map, c):
    """통로 c의 문을 지나기 전 겉질의 제안 크기 ∈ [0, 1](lang_intent): 문이 있으면 motor_step이 적은 K_CH_U, 문 병변이면 act가 곧 제안이다(제 부호 쪽만)."""
    if L[L_SW_GATE] != 0:
        return _c01(b[L[K_CH_U] + c])
    sg = out_map[c, 1]
    col = out_map[c, 0]
    if sg == 0 or col >= act.shape[0]:
        return 0.0
    return _c01(sg * act[col])


@njit(cache=True)
def lang_sense(b, g, L, P, obs, body, groups):
    """말하는 쪽 뜻: 낱말마다 "참인 정도" m_k ∈ [0, 1](K_LANG_M). 시상이 obs를 덮기 전의 날감각 · 몸 신호 · 앞 스텝의 뇌 안 상태를 읽는다.
    제 행동 둘(hit · give)은 이번 스텝의 문 지난 명령이라 lang_post가 채운다. 식은 lexicon.py의 표에 글로 적혀 있다."""
    if L[L_SW_LANG] == 0:
        return
    ks, km = L[K_LANG_S], L[K_LANG_M]
    nsec = groups[0, 1]
    base = 2 * nsec
    n_in = obs.shape[0]
    food = 0.0
    you = 0.0
    for s in range(nsec):
        v = abs(obs[s])
        if v > food:
            food = v
        v = obs[nsec + s]
        if v > you:
            you = v
    b[km + W_FOOD] = _c01(food)
    b[km + W_BUSH] = _c01(b[ks + LS_BUSH])
    b[km + W_YOU] = _c01(you)
    b[km + W_ME] = 1.0
    kin = 0.0
    if base + N_INTERNAL + IN_KIN < n_in:
        kin = (obs[base + N_INTERNAL + IN_KIN] - KIN_MIN) / (1.0 - KIN_MIN)
    b[km + W_KIN] = _c01(kin)
    b[km + W_PAIN] = _c01(body[BI_PAIN])
    b[km + W_FEAR] = _c01(b[L[K_PERSIST] + PS_FEAR]) if L[L_SW_AMYG] != 0 else 0.0
    sp = max(g[L[G_SETPOINT]], 1e-3)
    e = body[BI_ENERGY]
    b[km + W_HUNGRY] = _c01(1.0 - e / sp)
    b[km + W_FULL] = _c01(e / sp - 1.0)
    b[km + W_TIRED] = _c01(body[BI_FATIGUE])
    b[km + W_COLD] = _c01(COLD_GAIN * body[BI_TEMP])
    b[km + W_EAT] = _c01(body[BI_ATE] / EAT_REF)
    vf = obs[base + IB_VFWD]
    vs = obs[base + IB_VSIDE]
    b[km + W_GO] = _c01(vf)
    b[km + W_STOP] = _c01(1.0 - math.sqrt(vf * vf + vs * vs) / STOP_V)
    b[km + W_SLEEP] = _c01(b[L[K_SLEEP] + SL_S]) if L[L_SW_SLEEP] != 0 else 0.0
    b[km + W_MINE] = _c01(b[ks + LS_MINE])
    da = b[L[K_NM_BURST] + NM_DA]
    b[km + W_GOOD] = _c01(da)
    b[km + W_BAD] = _c01(-da)
    touch = obs[base + IB_TOUCH]
    no = 1.0 if touch >= HIT_TOUCH else 0.0
    if L[L_SW_CB] != 0:
        no = max(no, _c01(b[L[K_CB_OUT] + CBO_LOST]))
    b[km + W_NO] = no
    b[km + W_YES] = _c01(touch) if touch < HIT_TOUCH else 0.0
    b[km + W_COME] = _c01(b[L[K_AM_OUT] + AO_ATTR]) if L[L_SW_AMYG] != 0 else 0.0
    b[km + W_AWAY] = _c01(b[L[K_PERSIST] + PS_A])
    third = P[BQ_LG_THIRD] > 0.0
    tau = P[BQ_LG_MTAU]
    if third or tau > 0.0:                                 # 둘째 묶음: eat · pain을 3인칭(hear_pass가 적은 남의 것) → 이동평균 차례로 덮는다
        k2 = L[K_LANG_H] + HR_L2
        ve = b[km + W_EAT]
        vp = b[km + W_PAIN]
        if third:
            ve = _c01(b[k2 + L2_TH0 + 2])
            vp = _c01(b[k2 + L2_TH0 + 3])
        if tau > 0.0:
            ve = _ema(b, k2 + L2_EMA0 + 2, ve, tau)
            vp = _ema(b, k2 + L2_EMA0 + 3, vp, tau)
        b[km + W_EAT] = ve
        b[km + W_PAIN] = vp


@njit(cache=True)
def _hear_learn(b, L, P):
    """듣는 쪽 평생 배움(lang_hear_eta > 0): 들은 낱말 흔적 k가 남아 있으면 V[k, j] += η × 흔적 × (m_j − V[k, j]) (j = 0..23, m = 이번 스텝 lang_sense의 K_LANG_M).
    쓰고 나서 흔적을 lang_elig 몫으로 줄인다. 같은 스텝에 새로 들은 낱말은 아직 흔적이 아니다(호출한 쪽이 이 함수 뒤에 덮는다) — 낱말을 들은 스텝의 m은 안 쓴다.
    배경 대비(lang_hear_contrast = c > 0): 목표가 m_j − c × mbar_j(mbar = 이번 스텝 m을 섞기 전의 평소 m 평균)이고 V는 [−1, 1]이다. mbar는 낱말을 안 들은 스텝에도 갱신한다.
    c = 0이면 mbar를 건드리지 않고 옛 식 그대로다."""
    eta = P[BQ_LG_HEAR_ETA]
    if eta <= 0.0:
        return
    ks = L[K_LANG_S]
    km = L[K_LANG_M]
    con = P[BQ_LG_CONTRAST]
    kb = L[K_LANG_B]
    tk = int(b[ks + LS_HT_K]) - 1
    amp = b[ks + LS_HT_A]
    if 0 <= tk < N_WORDS and amp > LANG_ELIG_MIN:
        kv = L[K_LANG_V] + tk * N_WORDS
        step = eta * amp
        if con > 0.0:
            for j in range(N_WORDS):
                v0 = b[kv + j]
                b[kv + j] = _c11(v0 + step * ((_c01(b[km + j]) - con * b[kb + j]) - v0))
        else:
            for j in range(N_WORDS):
                v0 = b[kv + j]
                b[kv + j] = _c01(v0 + step * (_c01(b[km + j]) - v0))
    b[ks + LS_HT_A] = amp * _c01(P[BQ_LG_ELIG])
    if con > 0.0:
        rate = P[BQ_LG_BAR_RATE]
        for j in range(N_WORDS):
            b[kb + j] += rate * (_c01(b[km + j]) - b[kb + j])


@njit(cache=True)
def _evoke_row(obs, word, q, e, hc, hs, P, nsec, base, i0, have):
    """낱말 word의 떠올림 표 q째 줄이 감각 칸 쪽 효과(LE_VIS · LE_ADD · LE_MUL)이면 세기 e로 obs에 얹는다. 다른 종류(돌기 · 문턱 · 도파민)는 안 건드린다.
    타고난 떠올림(들은 낱말 자신의 표)과 배운 떠올림(V가 고른 낱말 j의 표)이 같이 쓴다."""
    kind = int(LEX_EV[word, q, 0])
    a1 = int(LEX_EV[word, q, 1])
    cell = int(LEX_EV[word, q, 2])
    sc = LEX_EV[word, q, 3]
    cnt = int(LEX_EV[word, q, 4])
    n_in = obs.shape[0]
    if kind == LE_VIS:
        fov = P[BQ_LG_FOV]
        sec = sec_bin(math.atan2(hs, hc), 0.5 * fov, fov, nsec, P[BQ_LG_FOVEA])
        sec = min(max(sec, 0), nsec - 1)                   # 시야 밖이면 그쪽 끝 칸
        idx = a1 * nsec + sec
        obs[idx] = min(max(obs[idx] + sc * e, -1.0), 1.0)
    elif kind == LE_ADD or kind == LE_MUL:
        r0 = -1
        if a1 == R_BASE:
            r0 = base
        elif a1 == R_STAGE:
            r0 = base + N_INTERNAL
        elif a1 == R_EXT:
            r0 = base + N_INTERNAL + N_STAGE_IN
        elif a1 == R_BODY and have:
            r0 = i0 - N_BODY_IN
        elif a1 == R_BRAIN and have:
            r0 = i0
        if r0 < 0:
            return
        for j in range(cnt):
            idx = r0 + cell + j
            if idx < n_in:
                if kind == LE_ADD:
                    obs[idx] += sc * e
                else:
                    obs[idx] *= max(1.0 - sc * e, 0.0)


@njit(cache=True)
def lang_evoke(b, g, L, P, obs, groups):
    """듣는 쪽: 제 직전 낱말과 들은 낱말을 뇌 블록 입력에 싣고(유전 가중치 — 처음 값 0), 들은 낱말의 뜻 칸에 약한 복사를 얹는다(떠올림).
    뇌 블록 입력을 쓴 뒤에 부른다. 운동 통로 문턱 밀기(LS_PUSH — _gate_loop이 읽는다)와 돌기 기울임(LS_TURN — lang_post가 읽는다)은 이 스텝에만 선다.
    잠든 개체는 못 듣는다. obs와 뇌 안 칸만 건드린다 — 에너지 · 먹은 양 · 몸 신호 묶음은 안 건드린다.
    듣는 쪽 평생 배움(lang_hear_eta > 0): 맨 앞에서 옛 들은 낱말 흔적으로 V를 배우고, 낱말을 들었으면 흔적을 새로 덮고, 타고난 떠올림 뒤에 배운 떠올림을 얹는다."""
    if L[L_SW_LANG] == 0:
        return
    ks = L[K_LANG_S]
    _hear_learn(b, L, P)                                   # 앞 스텝에 들은 낱말 → 이번 스텝의 m(lang_sense가 이 앞에서 썼다)
    b[ks + LS_PUSH] = 0.0
    b[ks + LS_TURN] = 0.0
    b[ks + LS_EV] = 0.0
    b[ks + LS_HR_K] = 0.0                                  # 보상 배움: 이번 스텝에 들은 낱말(없으면 0 — 잠 · 못 들음 · 끔도 0)
    b[ks + LS_HR_B] = 0.0
    bind_w = -1                                            # 제 말 묶기(lang_self_bind): 묶인 낱말(−1 = 없음). 잠든 동안에도 남은 수는 준다
    if b[ks + LS_SB_N] > 0.0:
        bind_w = int(b[ks + LS_SB_K]) - 1
        b[ks + LS_SB_N] -= 1.0
        if b[ks + LS_SB_N] <= 0.0:
            b[ks + LS_SB_N] = 0.0
            b[ks + LS_SB_K] = 0.0
    if L[L_SW_SLEEP] != 0 and b[L[K_SLEEP] + SL_ASLEEP] > 0.5:
        return
    n_in = obs.shape[0]
    i0 = int(P[BQ_IN0])
    have = P[BQ_ON] > 0.5 and i0 + N_BRAIN_IN <= n_in
    own = int(b[ks + LS_SAID]) - 1
    if have and 0 <= own < N_WORDS:                        # 직전에 제가 낸 낱말(운동 명령의 사본)
        go = L[G_LANG_OWN] + own * N_LEMB_O
        for q in range(N_LEMB_O):
            obs[i0 + BIN2_LANG_O0 + q] = g[go + q]
    if 0 <= bind_w < N_WORDS and P[BQ_LG_BIND] > 0.0:
        _bind_evoke(b, g, L, P, obs, groups, bind_w, i0, have)
    heard = int(b[ks + LS_HEARD]) - 1
    if heard < 0 or heard >= N_WORDS:
        return
    b[ks + LS_N_HEARD] += 1.0
    hc, hs, near = b[ks + LS_H_COS], b[ks + LS_H_SIN], b[ks + LS_H_NEAR]
    if have:                                               # 들은 낱말 → 겉질 쪽 입력 · 말한 쪽 방향
        gi = L[G_LANG_IN] + heard * N_LEMB_H
        for q in range(N_LEMB_H):
            obs[i0 + BIN2_LANG_H0 + q] = g[gi + q]
        gd = g[L[G_LANG_DIR]]
        obs[i0 + BIN2_LANG_DIR] = gd * near * hc
        obs[i0 + BIN2_LANG_DIR + 1] = gd * near * hs
    nsec = groups[0, 1]
    base = 2 * nsec
    trust = max(g[L[G_LANG_TRUST] + heard], 0.0)
    if P[BQ_LG_HR] > 0.0:                                  # 보상 배움: 들은 낱말을 _gate_loop(문 문턱 밀기)와 lang_post(흔적 세우기)에 알린다. lang_hear_tie는 곱하지 않는다
        b[ks + LS_HR_K] = heard + 1.0
        b[ks + LS_HR_B] = trust * P[BQ_LG_HR_GAIN]
    bel = P[BQ_LG_HEAR] * trust                            # 믿음: 0이면 귀를 닫는다(낱말이 무엇인지는 위의 입력으로 여전히 들어온다)
    if bel > 0.0:
        e = bel * P[BQ_LG_EVOKE]
        b[ks + LS_EV] = e
        for q in range(MAX_EV):
            kind = int(LEX_EV[heard, q, 0])
            if kind == LE_NONE:
                continue
            sc = LEX_EV[heard, q, 3]
            if kind == LE_VIS or kind == LE_ADD or kind == LE_MUL:
                _evoke_row(obs, heard, q, e, hc, hs, P, nsec, base, i0, have)
            elif kind == LE_PUSH:
                b[ks + LS_PUSH] += sc * bel * P[BQ_LG_PUSH]
            elif kind == LE_TURN:
                b[ks + LS_TURN] += sc * bel * P[BQ_LG_TURN] * hs
            elif kind == LE_TURN_F:
                if P[BQ_LG_TURN_F] != 0.0:                  # 0이면 아무 일도 안 한다(옛 동작 그대로)
                    b[ks + LS_TURN] += sc * bel * P[BQ_LG_TURN_F] * hs
            elif kind == LE_DA:
                if P[BQ_LG_DA] > 0.0 and L[L_SW_NM] != 0:
                    b[L[K_NM_BURST] + NM_DA] += sc * bel * P[BQ_LG_DA]
    if P[BQ_LG_HEAR_ETA] > 0.0:
        b[ks + LS_HT_K] = heard + 1.0                      # 새 흔적(가장 최근 들은 낱말 하나 — 덮는다 · 크기 1). 다음 스텝의 m부터 배운다
        b[ks + LS_HT_A] = 1.0
        el = P[BQ_LG_LEARN] * trust * P[BQ_LG_EVOKE]       # 배운 떠올림: lang_hear_tie는 곱하지 않는다
        if el > 0.0:
            kv = L[K_LANG_V] + heard * N_WORDS
            signed = P[BQ_LG_CONTRAST] > 0.0               # 배경 대비를 켜면 V < 0도 일한다(감각을 낮춘다). 끄면 V ≥ 0이라 옛 조건(vj > 0)과 같다
            for j in range(N_WORDS):
                vj = b[kv + j]
                if vj > 0.0 or (signed and vj != 0.0):
                    for q in range(MAX_EV):
                        if vj < 0.0 and int(LEX_EV[j, q, 0]) == LE_MUL:     # 곱 효과는 음수로 뒤집으면 키우게 된다 — V > 0일 때만
                            continue
                        _evoke_row(obs, j, q, el * vj, hc, hs, P, nsec, base, i0, have)


@njit(cache=True)
def _bind_evoke(b, g, L, P, obs, groups, w, i0, have):
    """제 말 묶기(lang_self_bind): 제가 낸 낱말 w의 타고난 떠올림을 들은 낱말과 같은 세기(lang_hear_tie × 믿음 × lang_evoke)로 제게 얹는다.
    말한 쪽 방향이 없으므로 칸 효과(LE_ADD · LE_MUL) · 문턱 밀기(LE_PUSH) · 도파민(LE_DA)만 — 시야 칸(LE_VIS) · 돌기(LE_TURN · LE_TURN_F)는 안 한다. LS_EV(들은 떠올림의 세기)는 안 건드린다."""
    ks = L[K_LANG_S]
    bel = P[BQ_LG_HEAR] * max(g[L[G_LANG_TRUST] + w], 0.0)
    if bel <= 0.0:
        return
    e = bel * P[BQ_LG_EVOKE]
    nsec = groups[0, 1]
    base = 2 * nsec
    for q in range(MAX_EV):
        kind = int(LEX_EV[w, q, 0])
        sc = LEX_EV[w, q, 3]
        if kind == LE_ADD or kind == LE_MUL:
            _evoke_row(obs, w, q, e, 1.0, 0.0, P, nsec, base, i0, have)
        elif kind == LE_PUSH:
            b[ks + LS_PUSH] += sc * bel * P[BQ_LG_PUSH]
        elif kind == LE_DA:
            if P[BQ_LG_DA] > 0.0 and L[L_SW_NM] != 0:
                b[L[K_NM_BURST] + NM_DA] += sc * bel * P[BQ_LG_DA]


@njit(cache=True)
def lang_post(b, g, L, P, h, n_hidden, act, out_map):
    """말하기(운동핵 뒤 · 소뇌의 명령 사본 앞): 평생 배움(직전 낱말 · lang_eta > 0) → 떠올림의 돌기 기울임 → 문을 지난 목소리 명령이 문턱 위면 argmax로 낱말 하나.
    난수를 쓰지 않는다 — 같은 z면 낮은 칸이 이긴다."""
    if L[L_SW_LANG] == 0:
        return
    ks, km, ka, kw, khs = L[K_LANG_S], L[K_LANG_M], L[K_LANG_A], L[K_LANG_W], L[K_LANG_HS]
    H = L[L_H]
    nh = min(n_hidden, H)
    ncol = act.shape[0]
    # ---- ① 평생 배움(기저핵의 3인자 꼴): 직전에 낸 낱말 k의 줄 W[k, ·] += η · 도파민 신호 · 흔적 · (그때의 겉질 h) ----
    b[ks + LS_DW] = 0.0
    eta = P[BQ_LG_ETA]
    ek = int(b[ks + LS_ELIG_K]) - 1
    amp = b[ks + LS_ELIG_A]
    if eta > 0.0 and 0 <= ek < N_WORDS and amp > LANG_ELIG_MIN:
        da = _da_signal(b, g, L, P)
        if da != 0.0:
            step = eta * da * amp
            dw = 0.0
            for j in range(nh):
                w0 = b[kw + ek * H + j]
                w1 = min(max(w0 + step * b[khs + j], -LANG_W_CLIP), LANG_W_CLIP)
                dw += abs(w1 - w0)
                b[kw + ek * H + j] = w1
            b[ks + LS_DW] = dw
            b[L[K_DW]] += dw                               # 배움 값은 뇌 칸 비용으로 나간다(brain_cost가 이 뒤에 돈다)
    b[ks + LS_ELIG_A] = amp * _c01(P[BQ_LG_ELIG])
    asleep = L[L_SW_SLEEP] != 0 and b[L[K_SLEEP] + SL_ASLEEP] > 0.5
    # ---- ② 떠올림의 돌기 기울임(come · away): 상구의 향하기 반사와 같은 길(돌기 명령에 더한다) ----
    tb = b[ks + LS_TURN]
    if tb != 0.0 and not asleep and ACT_TURN < ncol:
        act[ACT_TURN] = min(max(act[ACT_TURN] + tb, -1.0), 1.0)
    # ---- ③ 제 행동의 뜻(이번 스텝의 문 지난 명령) ----
    v_hit = _c01(act[ACT_ATTACK]) if ACT_ATTACK < ncol else 0.0
    v_give = _c01(act[ACT_GIVE]) if ACT_GIVE < ncol else 0.0
    third = P[BQ_LG_THIRD] > 0.0
    tau = P[BQ_LG_MTAU]
    if third or tau > 0.0 or P[BQ_LG_INTENT] > 0.0:        # 둘째 묶음: 3인칭 → 이동평균 → 의도 차례로 덮는다
        k2 = L[K_LANG_H] + HR_L2
        if third:
            b[k2 + L2_OWN_HIT] = v_hit                     # 제 행동(문 지난 명령) — 다음 스텝 남의 hear_pass가 3인칭으로 읽는다
            b[k2 + L2_OWN_GIVE] = v_give
            v_hit = _c01(b[k2 + L2_TH0])
            v_give = _c01(b[k2 + L2_TH0 + 1])
        if tau > 0.0:
            v_hit = _ema(b, k2 + L2_EMA0, v_hit, tau)
            v_give = _ema(b, k2 + L2_EMA0 + 1, v_give, tau)
        if P[BQ_LG_INTENT] > 0.0:
            v_hit = _cand(b, L, act, out_map, CH_STRIKE)
            v_give = _cand(b, L, act, out_map, CH_GIVE)
            b[km + W_EAT] = _cand(b, L, act, out_map, CH_JAW)
            u_fwd = _cand(b, L, act, out_map, CH_FWD)
            b[km + W_GO] = u_fwd
            b[km + W_STOP] = _c01(1.0 - max(u_fwd, _cand(b, L, act, out_map, CH_BACK)))
    b[km + W_HIT] = v_hit
    b[km + W_GIVE] = v_give
    # ---- ③b 보상 배움의 흔적: 이번 스텝에 낱말 k를 들었고(LS_HR_K) 통로 a의 문 지난 명령이 문턱 이상이면 짝 (k, a)에 흔적 1 ----
    hk = int(b[ks + LS_HR_K]) - 1
    if hk >= 0 and not asleep:
        thr = P[BQ_LG_HR_ACT]
        ke = L[K_LANG_H] + HR_E0 + hk * N_HR_A
        for ai in range(N_HR_A):
            ch = HR_CH[ai]
            sg = out_map[ch, 1]
            col2 = out_map[ch, 0]
            if sg != 0 and col2 < ncol:
                v = sg * act[col2]                         # 앞뒤 · 왼오른은 한 칸을 나눠 쓴다 — 제 부호 쪽만 센다
                if v == v and v > 0.0 and v >= thr:
                    b[ke + ai] = 1.0
    # ---- ④ 적응(방금 낸 낱말은 잠깐 덜 나온다 — 타고난 짝 쪽에만 걸린다) ----
    dec = _c01(P[BQ_LG_ADAPT_DECAY])
    for k in range(N_WORDS):
        b[ka + k] *= dec
    # ---- ⑤ 문: 목소리 통로의 문 지난 명령 ----
    b[ks + LS_SAID] = 0.0
    b[ks + LS_ZMAX] = 0.0
    b[ks + LS_ZTRUE] = 0.0
    v = 0.0
    col = out_map[CH_VOICE0, 0]
    if out_map[CH_VOICE0, 1] != 0 and col < ncol:
        v = abs(act[col])
        if v != v:
            v = 0.0
    b[ks + LS_VOICE] = v
    if asleep or v <= P[BQ_LG_THR]:
        return
    # ---- ⑥ 어느 낱말인가 ----
    say = P[BQ_LG_SAY]
    gt, gs = L[G_LANG_TIE], L[G_LANG_SAY]
    best = -1
    bz = P[BQ_LG_ZMIN]
    btrue = 0.0
    for k in range(N_WORDS):
        inn = 0.0
        if say > 0.0:
            inn = say * max(g[gt + k], 0.0) * b[km + k] / (1.0 + max(b[ka + k], 0.0))
        free = 0.0
        r0 = gs + k * H
        w0 = kw + k * H
        for j in range(nh):
            free += (g[r0 + j] + b[w0 + j]) * h[j]
        z = inn + free
        if z > bz:                                         # 같으면 앞(낮은 칸)이 남는다
            bz = z
            best = k
            btrue = inn
    if best < 0:
        return
    b[ks + LS_SAID] = best + 1.0
    b[ks + LS_ZMAX] = bz
    b[ks + LS_ZTRUE] = btrue
    b[ks + LS_N_SAID] += 1.0
    b[ka + best] += max(P[BQ_LG_ADAPT], 0.0)
    if P[BQ_LG_BIND] > 0.0:                                # 제 말 묶기: 이 낱말을 N스텝 동안 제 떠올림에도(다음 스텝의 lang_evoke부터)
        b[ks + LS_SB_K] = best + 1.0
        b[ks + LS_SB_N] = P[BQ_LG_BIND]
    if eta > 0.0:                                          # 적격 흔적: 낸 낱말 · 그때의 겉질
        b[ks + LS_ELIG_K] = best + 1.0
        b[ks + LS_ELIG_A] = 1.0
        for j in range(H):
            b[khs + j] = h[j] if j < nh else 0.0


# =====================================================================================================================
# 세계 쪽: 듣기(이웃 찾기) · 말 값과 누계 · 기록
# =====================================================================================================================
@njit(cache=True, parallel=True)
def _hear_par(alive, x, y, heading, ids, a_held, said, any_said, b2, ks, a_start, a_items, gw, gh, w, hgt, inv_cell, hear, vrange,
              bx, by, bown, heard_from, heard_d2):
    """개체마다: 듣는 반경 안에서 가장 가까운 "지난 스텝에 말한 개체"(said > 0)의 낱말 · 방향(제 머리 방향 기준 cos · sin) · 가까움, 가장 가까운 덤불의 가까움, 제 것인가.
    병렬 커널이라 배열을 직접 받는다(제 줄만 쓴다 — 이웃의 낱말은 미리 떠 둔 said에서 읽는다). 거리가 같으면 낮은 칸 번호."""
    n = x.shape[0]
    r2 = hear * hear
    v2 = vrange * vrange
    reach = int(math.ceil(hear * inv_cell))
    nb = bx.shape[0]
    for i in prange(n):
        heard_from[i] = -1
        heard_d2[i] = 0.0
        if not alive[i]:
            continue
        xi = x[i]
        yi = y[i]
        near = -1
        nd2 = r2
        ndx = 0.0
        ndy = 0.0
        if any_said:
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
                        if j == i or said[j] <= 0.0:
                            continue
                        ddx = _wdiff(x[j] - xi, w)
                        ddy = _wdiff(y[j] - yi, hgt)
                        d2 = ddx * ddx + ddy * ddy
                        if d2 > r2:
                            continue
                        if near < 0 or d2 < nd2 or (d2 == nd2 and j < near):
                            near = j
                            nd2 = d2
                            ndx = ddx
                            ndy = ddy
        if near >= 0:
            ang = math.atan2(ndy, ndx) - heading[i]
            b2[i, ks + LS_HEARD] = said[near]
            b2[i, ks + LS_H_COS] = math.cos(ang)
            b2[i, ks + LS_H_SIN] = math.sin(ang)
            b2[i, ks + LS_H_NEAR] = 1.0 - math.sqrt(nd2) / hear
            heard_from[i] = near
            heard_d2[i] = nd2
        else:
            b2[i, ks + LS_HEARD] = 0.0
            b2[i, ks + LS_H_COS] = 0.0
            b2[i, ks + LS_H_SIN] = 0.0
            b2[i, ks + LS_H_NEAR] = 0.0
        bush = 0.0
        mine = 1.0 if a_held[i] >= 0 else 0.0
        for q in range(nb):
            ddx = _wdiff(bx[q] - xi, w)
            ddy = _wdiff(by[q] - yi, hgt)
            d2 = ddx * ddx + ddy * ddy
            if d2 < v2:
                cl = 1.0 - math.sqrt(d2) / vrange
                if cl > bush:
                    bush = cl
            if bown[q] == ids[i]:
                mine = 1.0
        b2[i, ks + LS_BUSH] = bush
        b2[i, ks + LS_MINE] = mine


@njit(cache=True, parallel=True)
def _third_par(alive, see_slot, see_c, b2, k2, ate, pain, e_repro, own_hit, own_give):
    """3인칭(lang_third): 개체마다 시야 칸(몸의 see_slot) 가운데 가까움이 가장 큰 칸의 개체 j를 "가장 가까운 남"으로 골라
    그 개체의 hit · give(지난 스텝 문 지난 명령 — own_* 은 미리 떠 둔 사본) · eat(이번 스텝 먹어 들어온 양 ÷ 번식 문턱 ÷ EAT_REF) · pain(통증)을 제 줄의 3인칭 칸에 적는다.
    아무도 안 보이면 0. 같은 가까움이면 낮은 칸. 병렬 커널이라 배열을 직접 받는다(제 줄만 쓴다)."""
    n = alive.shape[0]
    nsec = see_slot.shape[1]
    for i in prange(n):
        if not alive[i]:
            continue
        best = -1
        bc = 0.0
        for sec in range(nsec):
            j = see_slot[i, sec]
            if j >= 0 and see_c[i, sec] > bc:
                bc = see_c[i, sec]
                best = j
        vh = 0.0
        vg = 0.0
        ve = 0.0
        vp = 0.0
        if best >= 0 and alive[best]:
            vh = own_hit[best]
            vg = own_give[best]
            ve = _c01((ate[best] / e_repro) / EAT_REF)
            vp = _c01(pain[best])
        b2[i, k2 + L2_TH0] = vh
        b2[i, k2 + L2_TH0 + 1] = vg
        b2[i, k2 + L2_TH0 + 2] = ve
        b2[i, k2 + L2_TH0 + 3] = vp
        b2[i, k2 + L2_SEEN] = 1.0 if best >= 0 else 0.0


def clear_lang2(s, cfg) -> None:
    """말 부위 둘째 묶음에서 꺼진 스위치의 칸을 비운다(World.set_config — 처음부터 꺼진 세계에서는 이미 0이라 아무 일도 없다)."""
    L = s.b2_l
    k2 = int(L[K_LANG_H]) + HR_L2
    ks = int(L[K_LANG_S])
    if s.b2.ndim != 2 or s.b2.shape[1] < k2 + N_L2:
        return
    on = bool(cfg.brain2_lang)
    if not (on and cfg.lang_third):
        s.b2[:, k2 + L2_OWN_HIT] = 0.0
        s.b2[:, k2 + L2_OWN_GIVE] = 0.0
        s.b2[:, k2 + L2_TH0:k2 + L2_TH0 + 4] = 0.0
        s.b2[:, k2 + L2_SEEN] = 0.0
    if not (on and cfg.lang_m_tau > 0.0):
        s.b2[:, k2 + L2_EMA0:k2 + L2_EMA0 + 4] = 0.0
    if not (on and cfg.lang_self_bind > 0):
        s.b2[:, ks + LS_SB_K] = 0.0
        s.b2[:, ks + LS_SB_N] = 0.0


def log_window(every: int, length: int, step: int) -> bool:
    """스텝 step에 낸 말을 talk 기록에 적는가: lang_log_every 스텝마다 lang_log_len 스텝 동안만(0이면 안 적는다)."""
    return every > 0 and length > 0 and step >= 0 and step % every < length


def hear_pass(step: int, s, fp, ip, bush_on: bool, log: bool):
    """세계의 듣기(감각 뒤 · brain2_pre 앞 — 격자는 이 스텝 맨 앞에 지은 것을 다시 쓴다): 지난 스텝(step − 1)에 낸 낱말을 듣는 쪽 줄에 적는다.
    log면 그 낱말들의 기록(TALK_DTYPE — 말한 스텝 · 말한 개체 · 낱말 · 자리 · 들은 개체 가운데 가장 가까운 개체)을 돌려준다. 아니면 None."""
    L, P = s.b2_l, s.b2_p
    ks = int(L[K_LANG_S])
    said = np.ascontiguousarray(s.b2[:, ks + LS_SAID])
    n = said.shape[0]
    spoke = s.alive & (said > 0.0)
    if bush_on:
        idx = np.flatnonzero(s.f_alive & (s.f_kind == KIND_BUSH))
        bx, by, bown = s.fx[idx].astype(np.float64), s.fy[idx].astype(np.float64), s.f_otag[idx].astype(np.int64)
    else:
        bx = by = np.zeros(0)
        bown = np.zeros(0, dtype=np.int64)
    hf = np.empty(n, dtype=np.int64)
    hd = np.empty(n, dtype=np.float64)
    _hear_par(s.alive, s.x, s.y, s.heading, s.ids, s.a_held, said, bool(spoke.any()), s.b2, ks, s.a_start, s.a_items, int(ip[Q_GW]), int(ip[Q_GH]),
              float(fp[P_W]), float(fp[P_H]), float(fp[P_INV_CELL]), float(P[BQ_LG_HEAR_R]), float(P[BQ_LG_VRANGE]), bx, by, bown, hf, hd)
    if P[BQ_LG_THIRD] > 0.0:                               # 3인칭: 시야 안 가장 가까운 남의 hit · give · eat · pain(몸의 see_slot은 이 스텝 body_sense가 지었다)
        k2 = int(L[K_LANG_H]) + HR_L2
        _third_par(s.alive, s.see_slot, s.see_c, s.b2, k2, s.ate, s.pain, float(fp[P_E_REPRO]),
                   np.ascontiguousarray(s.b2[:, k2 + L2_OWN_HIT]), np.ascontiguousarray(s.b2[:, k2 + L2_OWN_GIVE]))
    if not log:
        return None
    sp = np.flatnonzero(spoke)
    rec = np.empty(len(sp), dtype=TALK_DTYPE)
    rec["step"] = step - 1
    rec["id"] = s.ids[sp]
    rec["word"] = said[sp].astype(np.int64) - 1
    rec["x"], rec["y"] = s.x[sp], s.y[sp]
    rec["heard"] = -1
    li = np.flatnonzero(hf >= 0)                           # 들은 개체들: 말한 개체마다 가장 가까운 하나
    if len(li) and len(sp):
        order = np.lexsort((li, hd[li], hf[li]))           # 말한 칸 → 거리 → 듣는 칸 번호
        li = li[order]
        first = np.ones(len(li), dtype=np.bool_)
        first[1:] = hf[li][1:] != hf[li][:-1]
        near = np.full(n, -1, dtype=np.int64)
        near[hf[li][first]] = s.ids[li[first]]
        rec["heard"] = near[sp]
    return rec


@njit(cache=True)
def hear_reward_row(b, L, P, eaten, e_repro):
    """보상 배움 한 개체의 한 스텝(lang_hear_reward > 0): 이번 스텝에 먹어 들어온 양 gain = (누계 먹은 양의 증가) ÷ 번식 문턱,
    r = gain − 평소 이득 이동 평균(배경, 고치기 전의 값)으로 Q[k, a] += lang_hear_reward × r × e[k, a](Q는 [−1, 1])를 하고, 흔적을 (1 − 1/창)씩 줄인다(아주 작아지면 0).
    배경은 gain으로 한 걸음 간다(lang_hear_reward_bar). 처음 한 번은 앞 스텝의 누계만 적고 배우지 않는다(켠 순간 쌓여 있던 누계가 이득으로 들어가지 않게).
    낱말을 못 들은 스텝에도 흔적이 남아 있으면 배운다 — 먹은 일은 들은 낱말 뒤 창 안에 오니까. 에너지 · 난수를 안 쓴다."""
    eta = P[BQ_LG_HR]
    if eta <= 0.0:
        return
    kg = L[K_LANG_H] + HR_G0
    if b[kg + HG_INIT] == 0.0:
        b[kg + HG_PREV] = eaten
        b[kg + HG_INIT] = 1.0
        return
    gain = max(eaten - b[kg + HG_PREV], 0.0) / max(e_repro, 1e-9)
    b[kg + HG_PREV] = eaten
    delta = gain - b[kg + HG_BAR]
    b[kg + HG_BAR] += _c01(P[BQ_LG_HR_BAR]) * (gain - b[kg + HG_BAR])
    keep = 1.0 - 1.0 / max(P[BQ_LG_HR_WIN], 1.0)
    kq = L[K_LANG_H] + HR_Q0
    ke = L[K_LANG_H] + HR_E0
    for q in range(N_WORDS * N_HR_A):
        e = b[ke + q]
        if e > 0.0:
            if delta != 0.0:
                b[kq + q] = _c11(b[kq + q] + eta * delta * e)
            e *= keep
            b[ke + q] = e if e > LANG_ELIG_MIN else 0.0


@njit(cache=True)
def _hear_reward_all(alive, eaten, b2, L, P, e_repro):
    for i in range(alive.shape[0]):
        if alive[i]:
            hear_reward_row(b2[i], L, P, eaten[i], e_repro)


def hear_reward_tail(s, e_repro: float) -> None:
    """세계 한 스텝의 끝에서(먹기 · 덤불 뜯기 뒤 · 죽음 · 출생 앞): 산 개체마다 hear_reward_row. 에너지 · 장부를 안 건드린다."""
    _hear_reward_all(s.alive, s.eaten, s.b2, s.b2_l, s.b2_p, float(e_repro))


@njit(cache=True)
def _speak_tail(alive, energy, ledger, b2, ks, cost, tot, age, hu):
    """순차 꼬리: 이번 스텝에 말한 개체마다 말 값을 에너지에서 빼는 동시에 장부의 이동 칸에 더하고(옛 신호 비용과 같은 길 — 빼기만 한다), 낱말별 누계를 센다."""
    for i in range(alive.shape[0]):
        if not alive[i]:
            continue
        w = int(b2[i, ks + LS_SAID])
        if w > 0:
            if cost > 0.0:
                c = cost * _hum_voice(age[i], hu)     # 인간 재료: 말 값도 몸 크기만큼(hum_voice_size 꺼짐 = 1.0)
                energy[i] -= c
                ledger[L_MOVE] += c
            tot[w - 1] += 1
            tot[N_WORDS] += 1


def speak_tail(s, cost: float, tot: np.ndarray) -> None:
    """brain2_post 뒤: 말 값 · 누계. tot = int64 (N_WORDS + 1,) — 낱말별 발화 수와 말한 개체-스텝 수(저장 안 하는 누계)."""
    _speak_tail(s.alive, s.energy, s.ledger, s.b2, int(s.b2_l[K_LANG_S]), float(cost), tot, s.age, s.hum_p)


def lang_stats(s, tot: np.ndarray) -> dict:
    """stats.jsonl에 싣는 값: 낱말별 발화 수 누계(영어 낱말 그대로) · 말한 개체-스텝 수 · 지금 말하는 · 듣는 개체 몫."""
    out = {"lang_said": int(tot[N_WORDS]), "lang_words": {WORDS[k]: int(tot[k]) for k in range(N_WORDS)}}
    a = s.alive
    if a.any():
        ks = int(s.b2_l[K_LANG_S])
        out["lang_say_frac"] = float((s.b2[:, ks + LS_SAID][a] > 0).mean())      # 지난 스텝에 말한 개체 몫
        out["lang_hear_frac"] = float((s.b2[:, ks + LS_HEARD][a] > 0).mean())    # 지난 스텝에 낱말을 들은 개체 몫
        out["lang_voice_mean"] = float(s.b2[:, ks + LS_VOICE][a].mean())         # 문 지난 목소리 명령 크기의 평균(문턱 lang_gate_thr와 견준다)
        if float(s.b2_p[BQ_LG_HEAR_ETA]) > 0.0:                                  # 듣는 쪽 평생 배움: 평생 행렬 V의 크기(살아 있는 개체 평균)
            kv = int(s.b2_l[K_LANG_V])
            V = np.abs(s.b2[:, kv:kv + N_WORDS * N_WORDS][a]).astype(np.float64).reshape(-1, N_WORDS, N_WORDS)
            dg = np.einsum("nkk->nk", V).sum(axis=1)
            out["lang_hear_v_mean"] = float(V.sum(axis=(1, 2)).mean() / (N_WORDS * N_WORDS))                # V 전체 |값| 평균(배경 대비를 끄면 V ≥ 0이라 그냥 평균)
            out["lang_hear_v_diag"] = float(dg.mean() / N_WORDS)                                              # 대각 V[k, k](들은 낱말이 제 뜻을 예고)
            out["lang_hear_v_off"] = float((V.sum(axis=(1, 2)) - dg).mean() / (N_WORDS * (N_WORDS - 1)))    # 비대각(다른 뜻을 예고)
            Vs = s.b2[:, kv:kv + N_WORDS * N_WORDS][a].astype(np.float64).reshape(-1, N_WORDS, N_WORDS)
            out["lang_hear_v_sd"] = float(Vs.std(axis=2).mean())                                              # 낱말 k 줄 V[k, ·]의 표준편차(낱말별 퍼짐) — k 평균 · 개체 평균
    if a.any() and float(s.b2_p[BQ_LG_HR]) > 0.0:                                 # 보상 배움: Q의 퍼짐 · 낱말별 맨 위 행동
        kq = int(s.b2_l[K_LANG_H]) + HR_Q0
        Q = s.b2[:, kq:kq + N_WORDS * N_HR_A][a].astype(np.float64).reshape(-1, N_WORDS, N_HR_A)
        out["lang_hr_q_sd"] = float(Q.std())                                       # Q 전체(개체 · 낱말 · 행동)의 표준편차
        out["lang_hr_q_abs"] = float(np.abs(Q).mean())
        qm = Q.mean(axis=0)                                                        # 개체 평균 — 무리가 낱말 k를 들으면 가장 밀리는 행동
        top = {}
        for w in ("come", "away", "bush", "food", "kin", "go", "stop", "no", "yes"):
            k = WORDS.index(w)
            ai = int(np.argmax(qm[k]))
            top[w] = [ai, HR_NAMES[ai], round(float(qm[k, ai]), 5)]                # [행동 번호 · 이름 · 평균 Q]
        out["lang_hr_top"] = top
    if a.any():                                                                    # 말 부위 둘째 묶음: 켠 스위치가 실제로 일하는가
        out.update(_lang2_stats(s, a))
    return out


def _lang2_stats(s, a) -> dict:
    """말 부위 둘째 묶음의 통계(켠 스위치만): 3인칭 m이 0이 아닌 개체 몫 · 낱말별 평균, 이동평균의 평균, 의도 m의 평균, 묶여 있는 개체 몫."""
    out = dict()
    P, L = s.b2_p, s.b2_l
    k2 = int(L[K_LANG_H]) + HR_L2
    km = int(L[K_LANG_M])
    names = ("hit", "give", "eat", "pain")
    if float(P[BQ_LG_THIRD]) > 0.0:
        th = s.b2[a, k2 + L2_TH0:k2 + L2_TH0 + 4].astype(np.float64)
        out["lang_third_nz"] = float((th.max(axis=1) > 0.0).mean())                # 3인칭 m 넷 가운데 하나라도 0이 아닌 개체 몫
        out["lang_third_seen"] = float((s.b2[a, k2 + L2_SEEN] > 0.0).mean())          # 시야에 남이 있던 개체 몫(3인칭의 대상이 있었다)
        out["lang_third_m"] = dict(zip(names, [round(float(v), 5) for v in th.mean(axis=0)]))
    if float(P[BQ_LG_MTAU]) > 0.0:
        em = s.b2[a, k2 + L2_EMA0:k2 + L2_EMA0 + 4].astype(np.float64)
        out["lang_ema_m"] = dict(zip(names, [round(float(v), 5) for v in em.mean(axis=0)]))      # 사건 낱말 이동평균의 개체 평균
    if float(P[BQ_LG_INTENT]) > 0.0:
        iw = ("eat", "hit", "give", "go", "stop")
        out["lang_intent_m"] = dict(zip(iw, [round(float(s.b2[a, km + WORDS.index(w)].astype(np.float64).mean()), 5) for w in iw]))   # 의도 m(문 앞 제안)의 개체 평균
    if float(P[BQ_LG_BIND]) > 0.0:
        out["lang_bind_frac"] = float((s.b2[a, int(L[K_LANG_S]) + LS_SB_N] > 0.0).mean())   # 제 말에 묶여 있는 개체 몫
    return out


def talk_lines(rec: np.ndarray) -> str:
    """기록(TALK_DTYPE) → 탭으로 나눈 글 줄들(낱말은 영어 그대로)."""
    return "".join(f"{int(r['step'])}\t{int(r['id'])}\t{WORDS[int(r['word'])]}\t{float(r['x']):.1f}\t{float(r['y']):.1f}\t{int(r['heard'])}\n" for r in rec)
