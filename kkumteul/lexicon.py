"""말 부위(뇌 2.0 조각 15)의 낱말 표. 낱말마다 뜻 하나를 1:1로 짝지어 준다 — 문법 · 어순은 없다.

표가 주는 것은 **뜻**뿐이다: ㉠ 말하는 쪽 — 그 낱말이 지금 "참"인 정도 m_k ∈ [0, 1]를 제 감각 · 몸 · 행동에서 내는 식(셈은 brain2_lang.lang_sense · lang_post,
여기에는 글로 적는다) ㉡ 타고난 이득(유전자 `lang_tie`의 처음 값 — 그 낱말이 얼마나 쉽게 입에 오르나) ㉢ 듣는 쪽 떠올림 — 그 낱말을 들으면 어느 감각 · 뇌 안 칸에
약한 복사를 얹는가. **쓰임**(언제 · 누구에게 · 어떤 차례로 · 거짓으로)은 표에 없다 — 뇌의 문(목소리 통로)과 유전 · 평생 가중치가 정한다.

칸 번호는 24개로 고정이고 **차례를 바꾸지 않는다**(유전자 블록 `lang_tie` · `lang_trust` · `lang_say` · `lang_in` · `lang_own`과 평생 가중치 `lang_w`가 이 번호로 놓인다.
낱말을 갈아 끼우려면 같은 칸의 줄만 고친다 — 뜻이 바뀐 칸은 옛 체크포인트의 가중치가 옛 뜻을 가리킨다).
이 파일은 config.py만 읽는다(brain2.py가 이 파일을 읽으므로 거꾸로는 못 읽는다 — 뇌 블록 칸 번호는 아래에 숫자로 적고 brain2_lang.py가 불러올 때 brain2.py의 것과 같은지 확인한다).
"""
import numpy as np

from .config import BIN_FATIGUE, BIN_PAIN, BIN_TEMP, EXT_CARRY, IN_KIN, IN_SAWEAT, NM_DA

N_WORDS = 24

# ---- 떠올림의 종류(듣는 쪽) ----
(LE_NONE,
 LE_VIS,      # 시야 칸: 말한 쪽 방위의 칸 하나에 e를 얹는다(둘째 값 = 채널: 0 먹이 · 1 개체). 말한 쪽이 시야 밖이면 그쪽 끝 칸
 LE_ADD,      # 칸 더하기: obs[영역 시작 + 칸 … + 칸 수) += 눈금 × e
 LE_MUL,      # 칸 줄이기: obs[…] ×= (1 − 눈금 × e)
 LE_PUSH,     # 운동 통로 문턱 밀기: 문턱 += 눈금 × lang_push × 믿음(양수 = 멈춤/NoGo 쪽 · 음수 = Go 쪽 — 이 스텝만)
 LE_TURN,     # 돌기 명령 기울임: += 눈금 × lang_turn × 믿음 × sin(말한 쪽 방위)(양수 = 말한 쪽으로 · 음수 = 반대로 — 이 스텝만)
 LE_DA,       # 도파민 터짐에 눈금 × lang_da × 믿음을 더한다(lang_da의 기본은 0 = 안 함 — 실험 팔)
 LE_TURN_F) = range(8)   # LE_TURN과 같은 꼴이되 크기는 lang_turn_food에서 읽는다(기본 0 = 안 함): += 눈금 × lang_turn_food × 믿음 × sin(말한 쪽 방위)
# ---- 칸의 영역(obs 안의 시작 자리) ----
(R_BASE,      # 내부 상태 여덟 칸(에너지 · 나이 · 앞 속도 · 옆 속도 · 닿음 · 먹음 · 냄새 · 상수)
 R_STAGE,     # 2 ~ 4단계 블록(호르몬 4 · 듣기 4 · 친족 · 이웃이 먹음 · 흔적 3)
 R_EXT,       # 확장 블록(들기 · 계절 · …)
 R_BODY,      # 몸 2.0 블록(BIN_*)
 R_BRAIN) = range(5)   # 뇌 2.0 블록(BIN2_*)
CH_FOOD, CH_AGENT = 0, 1
# 뇌 블록 칸(brain2.py의 BIN2_*와 같은 숫자 — brain2_lang.py가 확인한다)
LB_BURST_DA = 2 + NM_DA     # 도파민 터짐 칸
LB_A = 11                   # 공격 각성 A
LB_S = 12                   # 수면 압력 S
LB_FEAR = 17                # 두려움
LB_ATTR = 18                # 끌림
# 내부 상태 칸
IB_ENERGY, IB_VFWD, IB_VSIDE, IB_TOUCH, IB_ATE, IB_SMELL = 0, 2, 3, 4, 5, 6

# ---- 말하는 쪽 식의 눈금(임시 결정) ----
KIN_MIN = 0.8        # 가장 가까운 이웃의 색 닮음이 이 위인 만큼이 "피붙이"(안 닮은 개체의 닮음은 0.6 언저리)
EAT_REF = 0.05       # 지난 스텝에 먹어 얻은 에너지 ÷ 번식 문턱이 이 값이면 "먹음" = 1
STOP_V = 0.1         # 빠르기(÷ 최대 속도)가 이 값 이상이면 "멈춤" = 0
COLD_GAIN = 2.0      # 온도 차(지금 추위 − 적응 기준) × 이 값
HIT_TOUCH = 1.5      # 닿음 감각이 이 값 이상이면 맞은 것(그냥 닿음 1.0 · 맞음 2.0)

# ---- 낱말 표: (낱말, 말하는 쪽 뜻 m_k, 타고난 이득, 듣는 쪽 떠올림 ((종류, 영역 또는 채널, 칸, 눈금, 칸 수), …)) ----
# 타고난 이득: 사건 · 대상은 1, 늘 참이기 쉬운 상태는 낮게(안 그러면 입을 열 때마다 "me" · "stop"만 나온다). 모두 임시 결정이고 유전자라 진화가 옮긴다.
LEXICON = (
    # ---- 것 ----
    ("food", "먹이가 보임: 먹이 시야 칸(채널 0)의 가장 큰 |가까움|", 1.0,
     ((LE_VIS, CH_FOOD, 0, 1.0, 1), (LE_TURN_F, 0, 0, 1.0, 1))),
    ("bush", "덤불이 보임 · 곁: 시야 거리 안 가장 가까운 덤불의 가까움(세계가 말 부위에만 알려 준다 — 시야에서는 덤불이 보통 먹이와 같은 칸에 맺힌다)", 1.0,
     ((LE_VIS, CH_FOOD, 0, 1.0, 1), (LE_ADD, R_BASE, IB_SMELL, 1.0, 1), (LE_TURN_F, 0, 0, 1.0, 1))),
    ("you", "가까운 남: 개체 시야 칸(채널 1)의 가장 큰 가까움", 0.7,
     ((LE_ADD, R_BASE, IB_TOUCH, 1.0, 1),)),
    ("me", "자기: 늘 1(달리 할 말이 없을 때 나오는 \"나 여기\" 소리 — 이득을 낮게 둔다)", 0.2,
     ((LE_VIS, CH_AGENT, 0, 1.0, 1),)),
    ("kin", "가까운 이웃이 피붙이: (가장 가까운 이웃의 색 닮음 − KIN_MIN) ÷ (1 − KIN_MIN)", 0.8,
     ((LE_ADD, R_STAGE, IN_KIN, 1.0, 1),)),
    # ---- 상태 ----
    ("pain", "통증(몸 신호)", 1.0,
     ((LE_ADD, R_BODY, BIN_PAIN, 1.0, 1),)),
    ("fear", "두려움(편도체의 지속 상태 — 편도체가 꺼져 있으면 0)", 1.0,
     ((LE_ADD, R_BRAIN, LB_FEAR, 1.0, 1),)),
    ("hungry", "에너지 낮음: 1 − 에너지 ÷ 설정점", 0.6,
     ((LE_ADD, R_BASE, IB_ENERGY, -1.0, 1),)),
    ("full", "에너지 높음: 에너지 ÷ 설정점 − 1", 0.6,
     ((LE_ADD, R_BASE, IB_ENERGY, 1.0, 1),)),
    ("tired", "근육 지친 몫 평균", 0.6,
     ((LE_ADD, R_BODY, BIN_FATIGUE, 1.0, 9),)),
    ("cold", "추움: 온도 차(지금 추위 − 적응 기준) × COLD_GAIN", 0.6,
     ((LE_ADD, R_BODY, BIN_TEMP, 1.0, 1),)),
    # ---- 제 행동 ----
    ("eat", "방금 먹음: 지난 스텝에 먹어 얻은 에너지 ÷ EAT_REF", 1.0,
     ((LE_ADD, R_STAGE, IN_SAWEAT, 1.0, 1),)),
    ("hit", "침: 이번 스텝에 문을 지난 치기 명령", 1.0,
     ((LE_ADD, R_BRAIN, LB_A, 1.0, 1),)),
    ("give", "줌: 이번 스텝에 문을 지난 주기 명령", 1.0,
     ((LE_ADD, R_BRAIN, LB_ATTR, 1.0, 1),)),
    ("go", "나아감: 앞 속도 ÷ 최대 속도", 0.5,
     ((LE_ADD, R_BASE, IB_VFWD, 1.0, 1),)),
    ("stop", "멈춤: 1 − 빠르기 ÷ STOP_V", 0.3,
     ((LE_MUL, R_BASE, IB_VFWD, 1.0, 2),)),
    ("sleep", "졸림: 수면 압력 S(잠든 개체는 말을 못 한다 — 잠들기 앞의 소리)", 0.6,
     ((LE_ADD, R_BRAIN, LB_S, 1.0, 1),)),
    # ---- 사이 · 값 ----
    ("mine", "제 것: 덤불의 주인이거나(bush_single) 든 것이 있음", 0.8,
     ((LE_ADD, R_EXT, EXT_CARRY, 1.0, 1),)),
    ("good", "좋음: 도파민 터짐의 양수 쪽", 1.0,
     ((LE_ADD, R_BRAIN, LB_BURST_DA, 1.0, 1), (LE_DA, 0, 0, 1.0, 1))),
    ("bad", "나쁨: 도파민 터짐의 음수 쪽", 1.0,
     ((LE_ADD, R_BRAIN, LB_BURST_DA, -1.0, 1), (LE_DA, 0, 0, -1.0, 1))),
    ("no", "맞았거나 빼앗김: 닿음 감각이 맞음(≥ HIT_TOUCH)이거나 소뇌가 가른 뺏김", 1.0,
     ((LE_PUSH, 0, 0, 1.0, 1),)),
    ("yes", "받았거나 다정한 닿음: 맞지 않은 닿음(주기는 닿은 이웃에게만 가므로 받은 개체는 늘 닿아 있다)", 0.7,
     ((LE_PUSH, 0, 0, -1.0, 1),)),
    ("come", "끌림(편도체의 끌림 값 — 편도체가 꺼져 있으면 0)", 0.8,
     ((LE_TURN, 0, 0, 1.0, 1),)),
    ("away", "공격 각성 A(뇌간의 지속 상태)", 0.8,
     ((LE_TURN, 0, 0, -1.0, 1),)),
)
assert len(LEXICON) == N_WORDS
WORDS = tuple(e[0] for e in LEXICON)
assert len(set(WORDS)) == N_WORDS and all(w.isascii() and w.islower() and w.isalpha() for w in WORDS)
(W_FOOD, W_BUSH, W_YOU, W_ME, W_KIN, W_PAIN, W_FEAR, W_HUNGRY, W_FULL, W_TIRED, W_COLD, W_EAT, W_HIT, W_GIVE, W_GO, W_STOP, W_SLEEP,
 W_MINE, W_GOOD, W_BAD, W_NO, W_YES, W_COME, W_AWAY) = range(N_WORDS)
assert WORDS[W_FOOD] == "food" and WORDS[W_SLEEP] == "sleep" and WORDS[W_AWAY] == "away"

LEX_GAIN = np.array([e[2] for e in LEXICON], dtype=np.float64)      # 타고난 이득(유전자 lang_tie의 처음 값)
MAX_EV = 3                                                           # 낱말 하나의 떠올림 줄 수 위 끝
LEX_EV = np.zeros((N_WORDS, MAX_EV, 5), dtype=np.float64)            # [낱말, 줄] = (종류, 영역 또는 채널, 칸, 눈금, 칸 수)
for _k, _e in enumerate(LEXICON):
    assert len(_e[3]) <= MAX_EV
    for _q, _row in enumerate(_e[3]):
        LEX_EV[_k, _q] = _row


def word_of(k: int) -> str:
    """낱말 번호 → 영어 낱말(범위 밖이면 "?")."""
    return WORDS[k] if 0 <= k < N_WORDS else "?"
