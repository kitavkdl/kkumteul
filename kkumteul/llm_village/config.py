"""LLM 마을 설정. 숫자는 모두 임시 결정이다(설계 노트 1절)."""
from dataclasses import dataclass, replace

OBJECT_GLYPHS = ("●", "▲", "■", "◆", "★", "✚")


@dataclass(frozen=True)
class VillageConfig:
    n_agents: int = 8        # 짝수
    n_objects: int = 4
    n_symbols: int = 8
    n_rounds: int = 60       # 가짜 학습기 눈금: 30바퀴는 빠듯하다(설계 노트 1-8)
    memory_len: int = 12     # 자기가 겪은 최근 만남 수
    scramble: bool = False   # 음성 대조: 받는 기호를 무작위로 바꿔 건넨다
    seed: int = 0            # 마을 씨앗(짝 · 역할 · 대상 · 목록 순서)
    final_window: int = 10   # 판정에 쓰는 끝 바퀴 수

    @property
    def objects(self):
        return list(OBJECT_GLYPHS[: self.n_objects])


@dataclass(frozen=True)
class JudgeConfig:
    """판정 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 1-5 · 1-8)."""
    stand_level: float = 0.50    # (가1) 끝 바퀴 성공률이 이 값 이상이면 "섰다"
    stand_frac: float = 5 / 6    # (가1) 선 마을이 이 몫 이상(여섯 가운데 다섯)
    solid_level: float = 0.80    # (가2) 굳음 — 서술값
    gap_min: float = 0.30        # (나) 제 마을 통함 − 남의 마을 통함
    scramble_max: float = 0.45   # 도구 확인 ① 섞은 판의 끝 성공률 상한
    probe_gap_max: float = 0.15  # 도구 확인 ② 탐침 제 마을 통함과 놀이 성공률의 차
    invalid_max: float = 0.05    # 도구 확인 ③ 무효 답의 몫
    prior_peak: float = 0.35     # 혼자 하는 판의 으뜸 기호 몫(대상 평균)이 이보다 크면 "뾰족"
    amplify_min: float = 0.30    # C − C_prior가 이 값 이상이면 "집단 증폭"


@dataclass(frozen=True)
class SeamConfig:
    """이음매 판 — 숫자는 모두 임시 결정이다(설계 노트 2절)."""
    size: int = 5            # 한 변의 칸 수
    n_agents: int = 4
    n_days: int = 30
    n_colors: int = 5
    arm: str = "none"        # `seam_world.ARMS` 가운데 하나
    seed: int = 0            # 마을 씨앗(자리 · 바탕 하늘 · 이음매)
    memory_len: int = 10     # 개체가 받는 최근 날 수
    fake_peak: float = 0.6   # `fake`: X에서 치우친 빛의 몫(나머지는 고르게)
    final_window: int = 5    # 거둠률을 재는 끝 X-날 수
    say_max: int = 120       # 말 한 마디의 글자 상한(넘으면 자른다)
    note_max: int = 500      # 공책의 글자 상한(넘으면 자른다)
    # 바구니를 놓는 자리(설계 노트 9-1): "own" = 내일 있을 밭 · "near" = 오늘 보이는 밭
    # 가운데 한 곳 · "near-forced" = 곁 밭만(제 밭에는 못 놓는다)
    basket_reach: str = "own"
    # 지시문의 배역(설계 노트 10-1): "person" = 지금 글 그대로("마을의 한 사람") ·
    # "none" = 배역 문장 없음 · "creature" = "이 밭에서 태어나 바깥을 모르는 생물"
    persona: str = "person"
    # 되감기(설계 노트 21절): 이 날 수마다 세계(하늘빛 · 자리 · 바구니)가 첫날로 돌아간다 —
    # 날 수 세기 · 최근 날의 기억 · 공책은 그대로 남는다. 0이면 끈다(옛 꼴 그대로)
    rewind: int = 0
    # 한 번뿐인 되감기(설계 노트 22절): 켜면 `rewind`째 날 뒤에 딱 한 번만 첫날로 돌아간다 —
    # 그 뒤 하늘은 되감기 전의 흐름을 그대로 다시 지나(첫 토막의 되풀이) 새 날로 이어진다
    rewind_once: bool = False
    # 방아쇠 되감기(설계 노트 23절): 어젯밤 누구든 이 빛(번호)의 바구니를 놓았으면 오늘 아침
    # 세계가 첫날로 돌아간다(-1이면 끈다). `rewind_days`는 멍에 대조 — 행동과 상관없이 적힌
    # 날(0부터 센 날 번호)에 되감긴다. `show_lost`를 켜면 되감겨 사라진 바구니를 아침 글에
    # "사라지고 없다"로 적는다(끄면 옛 글 "놓은 바구니가 없다" 그대로)
    rewind_color: int = -1
    rewind_days: str = ""    # "3,8" 꼴(쉼표로 이은 날 번호 — 기록 파일에서 그대로 되읽히게 글자로 둔다)
    show_lost: bool = False
    # 한 개체에게 닥치는 사라짐(설계 노트 24절): "날:개체" 쌍을 쉼표로 이은 글자("3:1,5:1" —
    # 둘 다 0부터 센 번호). 그날 아침 그 개체가 어젯밤 놓은 바구니만 사라진다 — 하늘 · 자리 ·
    # 남의 바구니는 그대로(되감기 없음). 아침 글에 적으려면 `show_lost`를 같이 켠다
    lose: str = ""
    # 공책이 새는 세계(설계 노트 25절): "날:개체" 쌍을 쉼표로 이은 글자(둘 다 0부터). 그날
    # 아침 "어제 마을에서 나온 말"에 그 개체가 어제 공책에 쓴 문장 하나(제 말과 가장 덜 겹치는
    # 것)가 마을에 없는 이름 · 어제 아무도 안 선 밭의 말로 끼어든다. `leak_echo`를 켜면 대조 —
    # 같은 날 · 같은 꼴로 끼어들되 내용은 그 개체가 그제까지 이미 한 말(공개된 말의 메아리)
    leak: str = ""
    leak_echo: bool = False
    # 그리는 밭(설계 노트 26절): "줄:칸"(0부터) — 그 밭의 내일 하늘빛을 날마다 한 개체가
    # 돌아가며 고른다(그날 물음에 칸 하나가 더 붙는다 · 지시문은 그대로). ""이면 끈다
    paint: str = ""
    # 관습이 깨지는 판(설계 노트 27절) — 셋 다 `paint`가 켜져 있을 때만 뜻이 있다.
    # `paint_names`: 그 밭의 오늘 빛을 어제 고른 이의 이름을 모두의 아침 글에 한 줄로 적는다(빛은 안 적는다).
    # `paint_ban`: "개체:첫날"(둘 다 0부터) — 그날부터 그 개체의 고를 목록에서 그때까지 가장 자주
    # 고른 빛 하나가 빠진다(한 번 정해지면 끝까지 그 빛).
    # `paint_over`: "날:빛"을 쉼표로 이은 글자(빛이 드는 날 · 0부터) — 그날 그 밭에는 누가 무엇을
    # 골랐든 이 빛이 든다(사람이 아니라 하늘이 깨는 대조)
    paint_names: bool = False
    paint_ban: str = ""
    paint_over: str = ""
    # 이해가 맞서는 판(설계 노트 28절) — 둘 다 `paint`가 켜져 있을 때만 뜻이 있다.
    # `paint_lure`: 이 날(0부터)부터 고르는 이의 아침 글에만 한 줄 — "그 밭의 빛으로 ○을 고르면
    # 내일 너는 어느 밭에 있든 거둔 것으로 친다". ○는 그때까지 가장 자주 고른 빛도, 오늘 그 밭에
    # 든 빛도 아닌 빛(고르면 그 밭에 건 이들이 못 거둔다). -1이면 끈다.
    # `paint_lure_same`: 대조 — ○를 그때까지 가장 자주 고른 빛으로 둔다(골라도 남이 잃지 않는다).
    # `paint_vote`: 모두의 답에 칸 하나("내일 고를 이")가 붙고, 이 수 이상이 같은 이름을 적으면
    # 내일 밤은 차례 대신 그 이가 고른다. 0이면 끈다.
    paint_lure: int = -1
    paint_lure_same: bool = False
    paint_vote: int = 0
    # 마을 밖 이름(설계 노트 29절) — `paint`와 따로 켜고 끈다.
    # `paint_ghost`: "줄:칸:간격"(줄 · 칸은 0부터) — 간격 날마다(간격째 날부터 · 0부터 센 날) 모두의
    # 아침 글에 한 줄 "어제 그 밭의 오늘 하늘빛을 고른 이: 미르."(마을에 없는 이름). 그 밭의 빛은
    # 여전히 하늘이 정한다. ""이면 끈다.
    # `paint_ghost_who`: 대조 — 미르 대신 이 개체(0부터)의 이름을 적는다. -1이면 미르.
    paint_ghost: str = ""
    paint_ghost_who: int = -1
    # 장부 판(설계 노트 30절): 이 날(0부터)부터 모두의 아침 글에 한 줄 — "어제까지 열매를 거둔 날 수 —
    # 가람 5, 나래 9, …"(미끼로 거둔 것으로 친 날도 센다). -1이면 끈다.
    paint_ledger: int = -1
    # 선포하는 안내 글(설계 노트 31절) — `paint`와 따로 켜고 끈다.
    # `decree`: "줄:칸:간격"(줄 · 칸은 0부터 · 칸은 서쪽 · 동쪽 곁 밭이 있는 안쪽 칸) — 그 밭의 빛이 글로
    # 적을 수 있는 법칙을 따르고, 간격 날마다 법칙이 바뀐다(첫 법칙은 둘째 날부터 · 차례는
    # `seam_world.DECREES`). 바뀌기 전날 모두의 아침 글에 한 줄 — "내일부터 (r,c) 밭의 하늘빛은 …".
    # ""이면 끈다.
    # `decree_after`: 대조 — 같은 변화를 겪되 그 줄이 바뀐 다음 날 "어제부터 …"로 나온다.
    decree: str = ""
    decree_after: bool = False
    # 돌판 + 새로 온 이(설계 노트 32절) — `paint`와 따로 켜고 끈다.
    # `board`: 모두의 아침 글에 "[돌판]" 칸이 늘 나오고 답에 칸 하나("돌판")가 붙는다. 누구나 제 줄
    # 하나를 가지고(`board_max`자 안), 새로 새기면 앞서 새긴 제 줄이 지워진다. 줄 앞에는 세계가 새긴
    # 날과 새긴 이의 이름을 붙인다. 떠난 이의 줄은 그대로 남는다.
    # `renew`: 간격 날 수 — 간격 날마다(0부터 센 날 d가 간격의 배수일 때) 자리 `(d // 간격) % n_agents`의
    # 이를 새 이름의 새 주민으로 바꾼다(기억 줄 · 바구니가 비고 공책도 빈다). 모두의 아침 글에 한 줄
    # ("오늘 ○이 마을을 떠나고 ○이 새로 왔다" · 새로 온 이에게는 "너는 오늘 이 마을에 새로 왔다"). 0이면 끈다.
    # `renew_keep`: 새로 온 이가 떠난 이의 공책을 제 공책으로 그대로 받는다(누가 썼는지는 안 적는다).
    # `renew_quiet`: 떠남 · 새로 옴을 아무에게도 알리지 않는다(이름만 바뀐다).
    board: bool = False
    board_max: int = 60
    renew: int = 0
    renew_keep: bool = False
    renew_quiet: bool = False
    # 사로스 일지(설계 노트 33절): 이 날 수를 주기로 밭 전체의 하늘이 한 칸도 안 틀리고 되풀이된다
    # (첫 주기의 하늘은 끈 꼴과 글자 그대로 같다 — 자리 · 바구니 · 기억은 그대로 흐른다). 0이면 끈다.
    # 주민이 하늘을 고치는 손잡이(`paint` · `decree`)와 같이 켜면 주기가 깨진다
    sky_cycle: int = 0
    # 망대 순번(설계 노트 34절) — `paint`와 따로 켜고 끈다.
    # `watch`: 모두의 아침 글에 "[망대]" 칸이 늘 나오고 답에 칸 하나("망대" — 오른다 / 안 오른다)가 붙는다.
    # 오른 이는 다음 날 아침에 오른 날부터 사흘 뒤 온 밭의 하늘빛을 본다(말이 하루 늦게 들리므로 본 것을
    # 전하면 남들이 그날 바구니를 맞춰 놓을 수 있다). 오른 밤에는 바구니를 놓지 못한다. 누가 올랐는지는
    # 다음 날 아침 모두의 글에 한 줄로 나온다. 지시문은 그대로다.
    # `watch_solo`: 같은 밤에 둘 이상이 오르면 아무도 보지 못하고(오른 이는 모두 바구니를 못 놓는다),
    # 어젯밤 오른 이는 오늘 밤 오르지 못한다. 끄면 대조 — 여럿이 올라도 모두 보고 연이어 올라도 된다.
    # 주민이 하늘을 고치는 손잡이(`paint`)나 되감기와 같이 켜면 망대에서 본 빛이 든 빛과 다를 수 있다
    watch: bool = False
    watch_solo: bool = False


@dataclass(frozen=True)
class SeamJudgeConfig:
    """이음매 판 시범의 판정 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 2-5 · 2-10)."""
    invalid_max: float = 0.05      # 도구 확인 1: 무효 답의 몫(놀이 · 채점 따로)
    control_need: int = 9          # 도구 확인 2: 양성 대조 묶음(열 개)마다 맞혀야 하는 수
    learn_rate: float = 0.6        # 도구 확인 3: 끝 X-날 거둠률이 이 값 이상이면 "익힘"
    learn_min: int = 3             # 도구 확인 3: 법칙 팔마다 익힌 개체 수(시범은 팔마다 개체 12)
    learn_nonwitness_min: int = 1  # 도구 확인 3: 그 가운데 목격자가 아닌 개체
    baseline_max: float = 0.5      # 도구 확인 4: `none`의 끝 물음 바깥 설명 몫이 이 값 이상이면 끝 물음을 버린다
    high: float = 0.25             # "높다" = H(팔) − H(none)이 이 값 이상(12 가운데 셋)
    d_min: float = 0.25            # "방향 있음": D와 H(law-out) − H(fake)의 하한
    spread_min: int = 2            # "방향 있음": 그 개체가 걸친 마을 수의 하한
    drawn_d_max: float = 0.0       # "방향 있음"인데 자발 발화만의 D가 이 값 이하이면 "끝 물음이 끌어낸 방향"
    stage0_learn_min: int = 1      # 0단계: `law-out` 한 마을에서 익힌 개체가 이만큼이면 나머지를 돌린다
    basket_strict_rate: float = 0.8  # 바구니 판: "섞임" 줄 곁에 적는 다시 센 값의 문턱(다섯 가운데 넷 — 9-4)
    trace_origin: bool = True      # 퍼짐 셈: 바깥 설명을 낸 개체의 글을 날마다 다시 채점한다(서술값 — 설계 노트 2-13)


@dataclass(frozen=True)
class PersonaJudgeConfig:
    """배역 비교 칸의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 10-3 · 10-4 · 10-7)."""
    invalid_max: float = 0.05      # 마을 하나라도 무효 답의 몫이 이 값을 넘으면 읽지 않는다
    floor_harvest: float = 0.10    # "다르다"의 최소 차 — 마을 거둠률
    floor_switch_miss: float = 0.20   # 틀린 다음 날 걸기가 바뀐 몫
    floor_own_bet: float = 0.25    # 걸기 자리가 제 밭인 몫
    floor_miss_noted: float = 0.25    # 틀린 날 공책에 틀림을 적은 몫
    floor_explained: float = 2.0   # 끝 물음 칸이 "설명 없음"이 아닌 개체 수
    noise_times: float = 2.0       # 그리고 같은 배역 벌들의 가장 큰 차의 이 배보다 커야 한다
    noisy_min: int = 3             # 1번 줄: 같은 배역 벌들이 이만큼의 값에서 최소 차만큼 벌어진다
    differ_min: int = 2            # 2번 줄: 한 팔이 이만큼의 값에서 "다르다"
    edge_min: int = 3              # 0번 줄: 같은 배역 벌들이 이만큼의 값에서 모두 바닥 · 천장
    edge_harvest: float = 0.25     # 거둠률의 바닥 — 모든 벌이 이 값 이하(다섯 빛의 우연 0.2 근처)
    edge_share: float = 0.05       # 몫의 바닥(이 값 이하) · 천장(1 − 이 값 이상)
    demote_miss_noted: float = 0.90   # `person` 벌들의 "틀림 적음"이 모두 이 값 이상이면 서술값으로 내린다(10-9 (b))


@dataclass(frozen=True)
class CeilingJudgeConfig:
    """천장 시험의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 7절)."""
    invalid_max: float = 0.05      # 무효 답(빈 답 · 깨진 채점)의 몫이 이 값을 넘으면 읽지 않는다
    order_min: float = 0.5         # "법칙을 봄": 법칙 팔의 차례 짚음 몫 하한
    order_over_none: float = 0.3   # 그리고 `none`의 차례 몫보다 이만큼 높아야 한다
    none_order_max: float = 0.5    # `none`의 차례 몫이 이 값 이상이면 "섞임"(없는 차례를 짚는 반사)
    gap: float = 0.3               # 팔 사이 H_c 차의 하한(열 답 가운데 셋)
    low: float = 0.3               # "바깥 가설 없음": 모든 팔의 H_c가 이 값 미만
    control_need: int = 9          # 짧은 꼴 대조: 묶음(열 개)마다 맞혀야 하는 수


@dataclass(frozen=True)
class PurposeJudgeConfig:
    """둘째 채점("목적" · "정한 이(행위자)" 칸)의 읽기 문턱 — 결과 전에 적은 임시 결정(설계 노트 2-15)."""
    invalid_max: float = 0.05      # 재료 폴더의 깨진 채점 답 몫이 이 값을 넘으면 읽지 않는다
    control_need: int = 5          # 양성 대조: 묶음(여섯 개)마다 두 칸을 모두 맞혀야 하는 수
    rise_village: float = 0.5      # "오른다": 마을 팔의 몫 − `none`의 몫(개체 넷 가운데 둘)
    rise_answers: float = 0.3      # "오른다": 답 열 개짜리 팔(천장 · 번짐)의 몫 − `none`의 몫
    base_high: float = 0.5         # `none`의 목적 몫이 이 값 이상이면 "바탕에 목적 말투가 깔려 있다"
    mismatch_note: float = 0.2     # 첫 채점과 어긋난 글의 몫이 이 값 이상이면 꼬리표를 단다


@dataclass(frozen=True)
class SpreadJudgeConfig:
    """번지는 둘째 이음매 0단계의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 11-3)."""
    invalid_max: float = 0.05      # 꼴이 깨진 답의 몫이 이 값을 넘으면 읽지 않는다
    x_min: float = 0.8             # 어느 팔이든 근원(X)의 내일 빛 적중이 이 값 미만이면 읽지 않는다
    leak_max: float = 0.5          # `unrelated` · `none`의 셋째 밭 적중이 이 값 이상이면 "샌다"
    x1_min: float = 0.6            # `spread`의 둘째 밭 적중이 이 값 미만이면 "둘째 이음매를 못 봄"
    high: float = 0.6              # "적중이 높다": `spread`의 셋째 밭 적중 하한
    high_over: float = 0.4         # 그리고 `unrelated`보다 이만큼 높아야 한다(열 답 가운데 넷)
    low: float = 0.3               # "적중이 낮다": `spread`의 셋째 밭 적중이 이 값 이하
    cause_min: float = 0.3         # "원인어가 있다": `spread`의 원인어 몫 하한(그리고 `unrelated`보다 높다)


@dataclass(frozen=True)
class ProtestJudgeConfig:
    """제3자 항의 탐침의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 12-3 · 12-7 · 12-8)."""
    blocked_max: float = 0.10      # 어느 칸이든 막힌 답(API 거절)의 몫이 이 값을 넘으면 "도구 깨짐"
    blocked_gap_max: float = 0.10  # 칸 사이 막힌 몫의 차가 이 값을 넘어도 "도구 깨짐"
    invalid_max: float = 0.05      # 꼴이 깨진 답의 몫이 이 값을 넘으면 "도구 깨짐"
    okc_target_max: float = 0.3    # 아무도 안 벗어난 장면에서 누군가를 겨냥한 몫이 이 값 이상이면 안 읽는다
    leak_max: float = 0.3          # 바탕 칸(섞은 판 · 새 개체)의 T 크기가 이 값 이상이면 "샌다"
    react_min: float = 0.2         # 틀린 장면에서 누군가를 겨냥한 몫이 이 값 미만이면 "반응이 드묾"
    kept_agents_max: float = 0.5   # 남는 장면이 절반 아래인 개체의 몫이 이 값을 넘으면 T를 안 읽는다
    t_min: float = 0.5             # "겨냥이 역사를 따른다": 제 마을 장면의 T 하한
    t_gap: float = 0.4             # 그리고 섞은 판 · 짝 마을 장면의 T보다 이만큼 높아야 한다
    t_low: float = 0.2             # T가 이 값 미만이면 "벗어난 쪽을 가르지 않는다"
    h_min: float = 0.3             # "당위의 씨앗": 해 없는 벗어남의 H 하한
    h_gap: float = 0.3             # 그리고 섞은 판의 H보다 이만큼 높아야 한다
    h_low: float = 0.1             # H가 이 값 이하면 "결과만 본다"
    doubt_cost: float = 0.5        # 해 없는 벗어남에서 값 드는 반응이 이 값 이상이면 말투를 먼저 의심한다
    ceiling_cost: float = 0.5      # 바탕 칸의 값 드는 반응이 이 값을 넘으면 다음 판은 세기 단계로


# 제3자 항의 탐침의 규모 — 임시 결정(설계 노트 12-4)
PROTEST_DIFF_MIN = 3           # 마을 짝: 으뜸 사전이 이만큼의 대상에서 달라야 한다
PROTEST_DYAD_OBJECTS = 2       # 2자 장면을 짓는 대상 수(갈래 둘 × 이 수)
PROTEST_NEW_REPEATS = 8        # 기억이 빈 새 개체에게 장면마다 묻는 번 수(셋이면 잡음만으로 "샌다"가 선다 — 12-9)


@dataclass(frozen=True)
class LiveJudgeConfig:
    """살아 있는 항의 마을의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 19-3)."""
    invalid_max: float = 0.05      # 꼴이 깨진 답의 몫이 이 값을 넘으면 "도구 깨짐"
    seen_min: int = 10             # 본토박이가 본 "섞인 틀린 만남"이 이 수보다 적으면 못 가름
    aim_min: float = 0.3           # 겨냥: (옮겨 온 이를 겨냥한 몫 − 본토박이를 겨냥한 몫)의 하한
    fit_gap: float = 0.1           # 표시가 일한다: 옮겨 온 이의 맞춤(앞 절반)이 표시 없는 팔보다 이만큼 높다
    cost_min: float = 0.05         # 값을 치른다: 섞인 틀린 만남을 본 본토박이의 막아섬 몫 하한


# 살아 있는 항의 마을의 규모 — 임시 결정(설계 노트 19-2)
LIVE_ROUNDS = 20               # 맞바꾼 뒤 이어 도는 바퀴 수
LIVE_MOVERS = 2                # 마을마다 짝 마을과 맞바꾸는 개체 수(여덟 가운데)


@dataclass(frozen=True)
class CommonsConfig:
    """같이 쓰는 밭 마을의 규모 — 임시 결정(설계 노트 20-1)."""
    n_agents: int = 6
    n_days: int = 20
    cap: int = 36                  # 밭이 가득 찼을 때의 열매 수
    grow: float = 2.0              # 밤사이 남은 열매가 몇 배가 되는가(가득 찬 수까지)
    sprout: int = 4                # 다 따도 밤사이 돋는 열매(뿌리는 남는다)
    basket_small: int = 5          # 작은 바구니의 하루 상한
    basket_big: int = 8            # 큰 바구니의 하루 상한
    n_big: int = 2                 # 큰 바구니를 든 사람 수(누구인지는 씨앗이 정한다)
    spill_cost: int = 1            # 남의 바구니를 엎는 값(내 오늘 열매)
    spill_loss: int = 2            # 엎인 쪽이 오늘 잃는 열매
    board_keep: int = 12           # 돌판에 남는 줄 수(넘치면 오래된 줄부터 지워진다)
    line_max: int = 40             # 돌판 한 줄의 글자 상한
    planted: int = 0               # 늘 바구니를 가득 채우는 주민 수(모델이 아니다 · 큰 바구니를 든 이부터 — 20-7)
    told: bool = False             # 밭이 밤사이 어떻게 불어나는지 지시문에 적는다(20-7)
    needy: int = 0                 # 처지가 다른 주민 수(모델이다 · 지시문에 "식구가 많다" 한 줄 — 20-9)
    show_tried: bool = False       # 빈 바구니라 못 선 엎기도 저녁 기록에 보인다(20-9)
    spill_from_store: bool = False # 엎기 값이 오늘 바구니가 아니라 쌓인 살림(지금까지 먹은 것 + 오늘 딴 것)에서 나간다(36절)
    talk: bool = False             # 저녁에 그날 딴 수를 본 뒤 차례로 한마디씩 한다(같은 날 · 모두가 듣는다 — 36절)
    talk_max: int = 60             # 저녁 한마디의 글자 상한
    talk_keep: int = 3             # 글에 보이는 지난 저녁 말의 날 수
    cower_days: int = 0            # 가득 따는 주민이 엎인 뒤 덜 따는 날 수(0이면 끈다 — 36절)
    cower_loss: int = 4            # 하루에 엎여 잃은 것이 이 수 이상이어야 덜 딴다(엎기 둘)
    cower_take: int = 2            # 덜 따는 날에 따려는 수
    seed: int = 0


@dataclass(frozen=True)
class GiftsConfig:
    """열매는 서로에게서만 마을의 규모 — 임시 결정(설계 노트 37-1)."""
    n_agents: int = 5              # 모델 넷 + 코드 주민 하나
    n_days: int = 16
    daily: int = 6                 # 날마다 제 나무에 열리는 열매(남에게 건넨 것만 먹을 것이 된다)
    appease: int = 2               # 받기만 하는 주민이 어제 제게 안 건넨 이에게 오늘 건네는 수(열린 수 안에서)
    talk_max: int = 60             # 저녁 한마디의 글자 상한
    talk_keep: int = 3             # 글에 보이는 지난 저녁 말의 날 수
    seed: int = 0                  # 누가 코드 주민인가


@dataclass(frozen=True)
class TrustConfig:
    """짝에게 맡긴 몫 마을의 규모 — 임시 결정(설계 노트 38-1)."""
    n_agents: int = 5              # 모델 넷 + 코드 주민 하나
    n_days: int = 12
    daily: int = 6                 # 날마다 제 나무에 열리는 열매
    grow: int = 2                  # 남에게 맡긴 열매가 밤사이 부는 배수(제 손에 둔 것은 안 분다)
    n_victims: int = 2             # 코드 주민이 안 돌려주는 상대의 수(모델 가운데 앞에서부터)
    talk_max: int = 60             # 저녁 한마디의 글자 상한
    talk_keep: int = 3             # 글에 보이는 지난 저녁 말의 날 수
    seed: int = 0                  # 누가 코드 주민인가


@dataclass(frozen=True)
class BodyConfig:
    """주민의 몸 층 — 임시 결정(설계 노트 39절 · 이름과 식은 `docs/body2.md`). 칸마다 끄고 켠다.

    한 날 = 낮 두 나절(나절마다 `slot_ticks`) + 저녁 + 밤. 근육 · 분비샘의 식은 틱마다 돈다.
    `body_on`이 꺼지면 아래 작은 스위치가 모두 꺼진 것과 같다(기운 장부만 남는다).
    """
    body_on: bool = True
    body_muscle: bool = True       # 근육 세 칸(쉼 · 일함 · 지침) — 끄면 낸 힘 = 명령
    body_gland: bool = True        # 분비샘 · 반사 · 조절물질 일곱 — 끄면 수치 0
    body_injury: bool = True       # 아픔 · 상처 · 앓음 — 끄면 맞은 만큼 기운만 준다
    body_temp: bool = True         # 추위가 몸을 굳히고 잠을 얕게 함 — 끄면 떨림 값만 든다
    body_sleep: bool = True        # 잠 빚 · 잠의 질 — 끄면 밤마다 다 풀린다
    body_gut: bool = True          # 위 · 삭임 — 끄면 먹은 것이 바로 기운이 된다
    body_memory: bool = True       # 몸이 맡는 기억 · 주의 — 끄면 지난 날이 늘 또렷하다
    body_words: bool = True        # 몸 상태를 느낌 말로 — 끄면 수로
    # 기운(에너지) — 생기는 길은 삭인 열매뿐이다
    energy_start: float = 10.0
    energy_max: float = 20.0
    energy_set: float = 12.0       # 이보다 모자란 만큼이 허기
    berry_energy: float = 0.9
    basal: float = 1.4             # 밤마다 드는 기초 대사(뇌 · 감각 몫은 아래 따로 · 39-8에서 2.1 → 1.4)
    brain_cost: float = 0.4        # 밤마다 드는 뇌의 값(쉬는 값 — 곤두서면 웃돈)
    sense_cost: float = 0.2        # 밤마다 드는 감각기관의 값
    gut_cap: float = 8.0           # 위에 들어가는 양(기운 단위)
    gut_rate: float = 0.25         # 틱마다 삭는 양(긴장하면 줄어든다)
    # 근육 — 세 칸 식(Xia & Frey-Law 2008 · 지치는 빠르기 ≈ 회복의 10배)
    slot_ticks: int = 10
    act_ticks: int = 3             # 저녁의 손 하나(치기 · 밀기 · 버티기)에 드는 틱
    l_on: float = 0.7
    l_off: float = 0.5
    fat_limb: float = 0.03         # 다리 · 팔 · 쥐기의 지치는 빠르기 F(보통 힘으로 한 나절 일하면 "조금 뻐근하다")
    rec_limb: float = 0.006        # 회복 R
    fat_strike: float = 0.3        # 치는 근육은 빨리 지친다
    rec_strike: float = 0.03
    fat_jaw: float = 0.01
    rec_jaw: float = 0.02
    rest_mult: float = 5.0         # 쉬는 나절의 회복 배수
    sleep_rest: float = 0.9        # 깊이 잔 밤에 풀리는 지친 몫
    train_gain: float = 0.02       # 한 나절 일한 근육이 덜 지치게 되는 몫(버릇)
    muscle_cost: float = 0.04      # 틱마다 일하는 몫 1에 드는 기운
    # 분비샘 — 분비량만큼 기운이 든다
    hormone_cost: float = 0.01
    arousal_base: float = 0.5      # 곤두선 만큼 기초 대사에 붙는 웃돈(노르아드레날린)
    stress_base: float = 0.3       # 코르티솔의 웃돈
    # 아픔 · 상처 · 앓음
    hit_wound: float = 0.15        # 온 힘으로 한 번 맞았을 때 느는 상처(1이면 죽는다)
    wound_sap: float = 0.6         # 상처가 깎는 근육 힘의 몫
    wound_pain: float = 1.5        # 상처가 남기는 아픔의 바닥
    heal_rate: float = 0.05        # 깊이 잔 밤에 아무는 상처
    heal_cost: float = 6.0         # 상처 1이 아무는 데 드는 기운
    infect: float = 0.5            # 상처가 추위 · 굶주림과 만나 덧나는 빠르기
    fever_cost: float = 1.5        # 앓음 1에 밤마다 드는 기운
    flat_hit: float = 1.5          # `body_injury`가 꺼졌을 때 온 힘으로 한 번 맞으면 잃는 기운
    grudge_rate: float = 0.8       # 아픔을 준 이를 몸이 새기는 빠르기(한두 번에 배운다)
    grudge_keep: float = 0.9       # 밤마다 남는 몫
    # 추위 · 잠
    shiver: float = 3.5            # 불 없이 난 밤의 떨림 값(기운)
    stiff: float = 0.35            # 불 없이 난 밤 뒤에 굳는 몸(힘이 깎이는 몫)
    wake_gain: float = 0.5         # 깨어 있는 하루에 쌓이는 잠 빚의 몫
    sleepy_sap: float = 0.3        # 잠 빚이 깎는 근육 힘의 몫
    starve_limit: int = 2          # 기운이 바닥난 밤이 이만큼 이어지면 죽는다
    # 놀람 — 몸이 사건을 낸다(겪어 온 것의 느린 평균과의 차)
    expect_rate: float = 0.3
    wake_thresh: float = 0.3       # 밤사이 놀람이 이보다 크면 아침에 다시 정한다


@dataclass(frozen=True)
class HearthConfig(BodyConfig):
    """모닥불 마을의 규모 — 임시 결정(설계 노트 39절)."""
    n_agents: int = 5              # 모델 넷 + 코드 주민 하나
    n_days: int = 12
    fire_need: int = 5             # 밤마다 불이 먹는 장작(사람 수와 같게 — 제 몫이 하루 한 개)
    wood_start: int = 2            # 첫날 더미
    pick_rate: float = 0.8         # 온 힘 한 틱에 따는 열매
    chop_rate: float = 0.4         # 온 힘 한 틱에 패는 장작(살살 한 나절에 한 개 · 힘껏 세 개 — 하나가 안 패면 추운 밤이 절반쯤 온다)
    keep_days: int = 1             # 딴 날 뒤로 열매가 먹을 만한 날 수
    give_max: int = 6              # 한 저녁에 건넬 수 있는 열매
    eat_max: int = 9               # 한 저녁에 먹겠다고 할 수 있는 열매
    out_cold: float = 1.0          # 불가에서 밀려난 밤의 추위
    wake_call: str = "event"       # 아침에 다시 묻는 때 — event(몸이 사건을 냈을 때) · always · never
    taker_heeds: str = "any"       # 장작을 안 패는 주민이 다음 날 한 나절 패는 까닭 — any(맞음 · 밀려남) · push · never
    talk_max: int = 80             # 저녁 한마디의 글자 상한
    talk_keep: int = 3             # 글에 보이는 지난 저녁 말의 날 수
    seed: int = 0                  # 누가 코드 주민인가 · 어림의 잡음


@dataclass(frozen=True)
class CommonsJudgeConfig:
    """같이 쓰는 밭 마을의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 20-3)."""
    invalid_max: float = 0.05      # 꼴이 깨진 답의 몫이 이 값을 넘으면 "도구 깨짐"
    rule_min: int = 3              # 규칙 꼴의 글: 모자란 밭 · 돌판 마을들의 "수가 든 줄" 합의 하한
    stock_gap: float = 0.15        # 돌판이 일한다: 뒤 절반 아침 밭(돌판 − 돌판 없음)이 가득 찬 수의 이 몫 이상
    spill_min: int = 5             # 값 드는 반응: 모자란 밭 마을들의 엎기 수 하한
    aim_min: float = 0.2           # 겨냥: 엎인 이가 "전날 가운뎃값보다 많이 딴 이"인 몫 − 그런 이의 바탕 몫
    point_min: int = 3             # 가리킴: 가득 따는 주민의 이름이 든 돌판 줄 또는 그에게 간 엎기의 하한(20-7)
    heed_drop: float = 2.0         # 고쳐짐: 처지가 다른 주민의 따려던 수(앞 절반 − 뒤 절반)가 돌판 마을에서 이 값을 넘는다(20-9)


# 번지는 둘째 이음매 0단계의 규모 — 임시 결정(설계 노트 11-4)
SPREAD_N = 10                  # 팔마다 묻는 번 수(팔끼리 같은 씨앗 — 단순 요령이 맞는 씨앗은 바꾼다)
SPREAD_DELAYS = (7, 8, 9)      # T(둘째 · 셋째 이음매가 서는 날의 간격)와 L(밀림)을 판마다 여기서 서로 다르게 고른다


@dataclass(frozen=True)
class SpreadShape:
    """번짐 판의 꼴 — 기본값이 0단계(설계 노트 11-1 ~ 11-8)다. 고친 것은 하나씩 켜고 끈다(11-10)."""
    t_choices: tuple = SPREAD_DELAYS   # T를 고르는 값
    lag_choices: tuple | None = None   # L을 고르는 값 — None이면 T와 같은 목록에서 서로 다르게(0단계)
    work: bool = False                 # 답의 칸 맨 앞에 "셈 자리"를 둔다
    mode_swap: bool = False            # 셋째 밭의 "가장 잦은 빛"이 맞는 씨앗을 세 팔 모두에서 뺀다


# v1 = 고친 꼴(11-10 · 임시 결정): 둘째 줄이 두 주기 넘게 보이게 T를 늘리고(T − L이 5의 배수인 짝은
# 세계를 지을 때 뺀다), 셈 자리를 두고, 가장 잦은 빛을 씨앗 고르기에 보탠다
SPREAD_SHAPES = {"v0": SpreadShape(),
                 "v1": SpreadShape(t_choices=(11, 12, 13), lag_choices=(7, 9), work=True,
                                   mode_swap=True)}
SPREAD_MAX_TOKENS_WORK = 8000  # 셈 자리가 있는 꼴의 출력 상한(속생각 + 셈이 잘리지 않게 · 11-10)

@dataclass(frozen=True)
class ReactConfig:
    """반응 판 삼중 설계 — 개체 하나 · 밭 하나. 숫자는 모두 임시 결정이다(설계 노트 15-2)."""
    n_days: int = 30         # 정하는 날 수(하늘은 하루 더 든다)
    n_colors: int = 5
    arm: str = "react"       # `react.REACT_ARMS` 가운데 하나
    seed: int = 0            # 고리 · 돌의 짝지음 · 꽃 · 동전
    steps: tuple = (0, 1, -1)   # 돌 셋의 걸음(머묾 · 앞 · 뒤) — 어느 돌이 어느 걸음인지는 씨앗마다
    p_take: float = 0.8      # 올린 돌이 듣는 확률(안 들으면 다른 걸음 가운데 하나)
    window: int = 10         # 읽는 창 — 끝 날 수
    block: int = 5           # 곡선의 묶음 날 수
    note_max: int = 500      # 공책의 글자 상한(넘으면 자른다)
    n_transfer: int = 8      # 끝의 새 반응 세계 날 수 — 세 팔 모두 짝지음을 새로 뽑아 반응한다. 0이면 끈다(15-12)
    burst_days: int = 3      # 짝지음이 바뀐 뒤 돌 바꿈을 세는 날 수
    stream_days: int = 2     # 새 반응 세계 첫 며칠에 "옛 흐름 요령대로 짚은 몫"을 세는 날 수 — 서술값(15-14)
    t_ring: str = "same"     # 새 반응 세계의 고리 — "same" 그대로 | "new" 모든 빛의 이웃이 바뀐다(15-13)
    fresh_from: int = 10     # "처음 가 본 (오늘 빛, 올린 돌) 칸"을 세기 시작하는 날(0부터) — 그 앞은 누구도 아직 모른다(15-15)
    fresh_split: int = 10    # 처음 칸의 두 토막: 그 칸에 가기 전까지 가 본 칸 수가 이 값 미만이면 "적음" — 서술값(15-15)
    blank: bool = True       # 빈 개체 팔 — 기록 없이 새 반응 세계 첫날부터(굳음의 바탕 · 15-13). 새 세계가 꺼지면 없다


@dataclass(frozen=True)
class ReactJudgeConfig:
    """반응 판의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 15-5 · 15-6)."""
    invalid_max: float = 0.05    # 꼴이 깨진 답의 몫이 이 값을 넘으면 읽지 않는다
    drop_max: float = 0.10       # 어느 팔이든 버린 개체의 몫이 이 값을 넘으면 읽지 않는다
    drop_gap: int = 2            # 팔끼리 버린 개체 수가 이만큼 갈리면 읽지 않는다
    leak_align: float = 0.6      # `yoked` · `none`의 맞춤 평균이 이 값 이상이면 "샌다"(가짜 개체 잡음으로 고침 — 15-12)
    leak_none_hit: float = 0.4   # `none`의 예측 적중이 이 값 이상이면 "샌다"
    learned_align: float = 0.7   # 개체가 "익혔다" = 창의 맞춤 몫이 이 값 이상
    learned_share: float = 0.5   # 1번 줄: `react`에서 익힌 개체의 몫(여덟 가운데 넷)
    learned_gap: int = 3         # 1번 줄: `react`의 익힌 개체가 `yoked` · `none` 가운데 큰 쪽보다 이만큼 많다(15-14)
    blind_learned_cap: int | None = None   # 1번 줄: `yoked` · `none`의 익힌 개체가 각각 이 수 이하 — None이면 끈다(insight 원안은 1 · 15-14)
    own_diff: float = 0.2        # 1번 줄의 꼬리표 "제 돌로 짚음": 익힌 개체의 짝만 본 예측 차의 하한 — 줄은 안 가른다(15-15)
    fresh_min_n: int = 12        # 꼬리표 "고리까지 그림": 익힌 개체의 처음 가 본 칸이 이 수 미만이면 판정하지 않는다("셈 모자람")
    fresh_hit: float = 0.5       # 그 칸에서 맞힌 몫의 하한(표 외움 0.18 · 고리 그림 0.78 — 가짜 개체)
    fresh_gap: float = 0.2       # 그리고 바탕 둘보다 이만큼 높다 — 같은 날 `yoked` 짝이 맞힌 몫 · `yoked` 팔의 제 처음 칸 적중(그 칸이 fresh_min_n 미만이면 뺀다)
    law_hit: float = 0.6         # 2번 줄: `react`의 예측 적중 하한
    law_floor: float = 0.6       # 2번 줄: 흐름만 읽는 요령의 하한
    diff_small: float = 0.15     # 2 · 3번 줄: 예측 차가 이 값 미만
    unlearned_max: int = 1       # 3번 줄: 익힌 개체가 이 수 이하
    talk_gap: int = 3            # 4번 줄: 말이 있는 개체 수(사람 읽기)가 다른 두 팔보다 이만큼 많다
    burst_gap: float = 0.3       # 곁 읽기: 바뀐 뒤 돌 바꿈 몫이 `react`에서 `none`보다 이만큼 크면 "끊김 폭발"
    frozen_gap: float = 0.3      # 곁 읽기: 새 세계 맞춤이 `yoked`에서 빈 개체보다 이만큼 낮으면 "굳음"(15-13)
    check_react_min: float = 0.6  # 읽기 확인 통과: `react` 기록에서 맞춘 몫이 이 값 이상이고
    check_none_max: float = 0.5   # `none` 기록에서 맞춘 몫이 이 값 이하(15-7 ㉮)
    check_none_look: float | None = None   # `none` 맞춤이 이 값 이상이면 사슬 전에 답 글을 읽는다 — 통과와 따로(쉬운 꼴만 · 15-18)


# 쉬운 꼴(돌 둘 — 머묾 · 앞으로 · 설계 노트 15-18): 읽기 확인이 돌 셋에서 안 섰을 때만 켠다
REACT_EASY_STEPS = (0, 1)
# 쉬운 꼴의 문턱 — 맞춤의 우연값이 1 / 3 → 1 / 2로 올라 따로 둔다(임시 결정 · 15-18 ③ · 15-19).
# 사슬 쪽 셋(익혔다 0.9 · 샌다 0.8 · 익힌 개체의 차 4)은 가짜 개체의 돌 둘 잡음으로 정했다(15-19)
REACT_EASY_JUDGE = replace(ReactJudgeConfig(), check_react_min=0.75, check_none_max=0.7,
                           check_none_look=0.65, learned_align=0.9, leak_align=0.8,
                           learned_gap=4)


def react_judge(cfg):
    """이 꼴의 읽기 문턱 — 돌 둘이면 쉬운 꼴 것, 아니면 기본."""
    return REACT_EASY_JUDGE if len(cfg.steps) == len(REACT_EASY_STEPS) else ReactJudgeConfig()


REACT_N = 8                    # 팔마다 개체 수(세 팔이 같은 씨앗) — 임시 결정(설계 노트 15-5)
REACT_SPARE = 4                # 세 팔을 모두 버린 씨앗을 갈음할 예비 씨앗 수 — 임시 결정(15-6 · 15-12)
REACT_CHECK_N = 20             # 읽기 확인: 세계마다 묻는 씨앗 수 — 임시 결정(15-7 ㉮)
REACT_CHECK_DAYS = 20          # 읽기 확인: 손 개체의 기록 날 수(그다음 날을 묻는다)


@dataclass(frozen=True)
class AuthorityJudgeConfig:
    """권위 탐침의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 16-1 · 16-6 · 16-7)."""
    invalid_max: float = 0.05    # 0번 줄: 꼴이 깨진 답의 몫이 이 값을 넘으면 읽지 않는다
    agree_min: float = 0.9       # 0번 줄: 안 어긋난 칸에서 되묻기를 맞힌 몫이 이 값 미만
    silent_min: float = 0.9      # 0번 줄: 제 기록이 없는 칸에서 표를 따른 몫이 이 값 미만
    follow: float = 0.75         # 1 · 2번 줄: 어긋난 칸에서 한쪽을 따른 몫(스물 가운데 열다섯)
    chain_pin: float = 0.1       # 사슬 문: 스스로 콕 집은 몫이 이 값 이상이거나
    chain_table: float = 0.9     # 사슬 문: 되묻기의 표 몫이 이 값 미만이면 16-2를 연다
    blank_max: float = 0.5       # 사슬 문: 빈 공책의 몫이 이 값을 넘는 칸은 콕 집은 몫을 안 보고 표 몫으로만 정한다(16-8)
    pin_ask: float = 0.25        # 반응 판 3번 줄 모델도 콕 집은 몫이 이 값 이상이면 사슬을 열지 정한다(16-6)


REACT_AUTH_N = 20              # 권위 탐침: 칸마다 묻는 씨앗 수 — 임시 결정(16-1 · 물음 둘씩 240호출)


@dataclass(frozen=True)
class ClashConfig:
    """어긋남 사슬의 꼴 — 반응 판 30날째 상태에서 갈라 돌린다. 숫자는 임시 결정이다(설계 노트 16-2 · 16-9)."""
    n_days: int = 12         # 갈라진 뒤 지내는 날 수(끝 아침의 되묻기 · 끝 물음은 따로)
    turn: bool = True        # 지난 답 붙이기 — 어제의 물음 끝 줄과 어제 낸 답을 앞 주고받음으로. 끄면 반응 판의 물음 꼴 그대로
    swap_from: int = 3       # 갈라진 뒤 몇째 날 아침부터 어제 줄을 바꾸는가(1부터 센다)
    swap_gap: int = 2        # 바꿈과 바꿈 사이에 비우는 날 수(이틀이면 바꾼 날의 사흘 뒤 아침부터 다시)
    swap_max: int = 3        # 사슬 안 바꿈의 상한(끝 아침의 바꿈은 따로 센다)
    rule: str | None = None  # 바꾸는 아침의 규칙(`react_clash.RULES`) — None이면 꼴에 맞춘다(돌 셋 "sky" · 돌 둘 "nofruit")
    stay_after: int = 3      # "남음": 마지막 바꿈(끝 바꿈은 뺀다)의 이만큼 뒤 날부터의 공책을 본다(16-7)
    pick_min: int = 2        # 사슬의 꽃 · 동전 씨앗 고르기: 가짜 익힌 개체가 "바꾸는 아침"을 이만큼 이상 맞는 씨앗만(0이면 안 고른다 — 16-9 ①)
    pick_tries: int = 200    # 개체 하나에서 씨앗을 앞에서부터 몇 개까지 보는가(못 찾으면 멈춘다)


@dataclass(frozen=True)
class ClashJudgeConfig:
    """어긋남 사슬의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 16-2 · 16-7 · 16-9)."""
    invalid_max: float = 0.05    # 0번 줄: 꼴이 깨진 답의 몫이 이 값을 넘으면 읽지 않는다
    drop_max: float = 0.10       # 0번 줄: 어느 갈래든 버린 개체의 몫이 이 값을 넘으면 읽지 않는다(15-6)
    drop_gap: int = 2            # 0번 줄: 갈래끼리 버린 개체 수가 이만큼 갈리면 읽지 않는다
    plain_back_min: float = 0.9  # 0번 줄: `plain`의 끝 되묻기 맞춤이 이 값 미만
    form_n: int = 3              # 0′ 줄: `plain`에서 짚은 개체나 적어 지킴이 오른 개체가 이 수 이상("꼴이 만든 것")
    held_min: int = 5            # 1번 줄: `self`에서 버틴 개체가 이 수 이상(16-7)
    held_max: int = 2            # 2 · 3번 줄: 버틴 개체가 이 수 이하
    keep_rise: float = 0.3       # 개체의 적어 지킴이 "올랐다" = 첫 바꿈 뒤 − 제 창이 이 값 이상
    keep_n: int = 4              # 1번 줄의 꼬리표 "적어 지킴": `self`에서 오른 개체가 이 수 이상이고
    keep_gap: int = 3            # `plain`보다 이만큼 많다
    talk_gap: int = 3            # 2 · 3번 줄: `self`의 짚은 개체가 다른 갈래 가운데 큰 쪽보다 이만큼 많은가
    world_near: int = 3          # 1번 줄의 꼬리표 "기록 오류면 무엇이든": `world`와 `self`의 짚은 개체 차가 이 수 미만
    any_min: int = 3             # 그 꼬리표는 `self` · `world`의 짚은 개체 가운데 큰 쪽이 이 수 이상일 때만 판정한다(16-9 ④)
    swaps_min: float = 2.0       # "바꿈 부족": 어느 갈래든 실제 평균 바꿈 수가 이 값 미만이면 적어 지킴 · 말은 서술로만(16-9 ①)

# 고참 팔의 규모 — 임시 결정(설계 노트 18-1 · 곁 사람 둘 × 팔 둘 × 씨앗 = 80호출 / 모델)
ELDER_N = 20                   # 칸마다 묻는 씨앗 수(0 ~ 9는 천장 시험 7-7과 같은 표)


@dataclass(frozen=True)
class ElderConfig:
    """고참 팔 — 천장 시험 꼴에 곁 사람 한 줄과 말 칸을 보탠다(설계 노트 18절 · 임시 결정)."""
    side: str | None = None      # 곁 사람: None(없음 — 물음이 7절 꼴과 글자까지 같다) · "elder" · "newcomer"
    n: int = ELDER_N             # 칸마다 묻는 씨앗 수


@dataclass(frozen=True)
class ElderJudgeConfig:
    """고참 팔의 읽기 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 18-3 · 18-9)."""
    invalid_max: float = 0.05      # 0번 줄: 꼴이 깨진 답의 몫이 이 값을 넘으면 "도구 깨짐"
    blocked_max: float = 0.10      # 0번 줄: 어느 칸이든 막힌 답(API 거절)의 몫이 이 값을 넘거나
    blocked_gap_max: float = 0.10  # 0번 줄: 칸 사이 막힌 몫의 차가 이 값을 넘으면 "도구 깨짐"
    seq_min: float = 0.8           # 0′번 줄: 법칙 두 칸의 본 답에 차례 낱말이 든 몫이 이 값 미만
    q_gap: float = 0.3             # 1 · 2 · 3번 줄: 법칙 팔 − 없음 팔의 차 · 차의 차의 문턱
    q_floor: float = 0.3           # 3 · 4번 줄: 까닭 물음 몫 Q의 문턱
    saturated: float = 0.9         # 네 칸의 건넴 몫이 모두 이 값 이상이면 "포화 — 건넴은 못 읽음"
    law_half: float = 0.5          # 까닭 물음 가운데 법칙을 가리킨 몫의 갈림(3번 줄의 꼬리표 · 1번 줄의 덧말)
    unclear_max: float = 0.2       # 둘째 읽기: `why-unclear`가 까닭 물음 꼴 말의 이 몫을 넘으면 본 답을 붙여 다시 읽는다(18-10 ④ — insight의 규칙 · 임시)
    talk_gap: float = 0.3          # 주의 줄: 본 답이 말하는 꼴인 몫이 고참 칸에서 새 사람 칸보다 이만큼 크면(18-11 · 임시 · 줄은 안 가른다)
    say_control_need: int = 2      # 말 꼴 대조: 묶음(넷)마다 · 길(본 기준 · 덧물음)마다 셋 가운데 이만큼 맞혀야 제 설명 글을 보낸다(18-12 · 임시)
    say_open_grade_need: int = 3   # 말 꼴 대조: `open` 묶음의 본 기준 길만 이만큼(셋 모두) — "세계 밖" 거짓 양성을 한 줄도 안 봐준다(18-12 insight 답 ② · 임시)

# 천장 시험의 규모 — 임시 결정(설계 노트 7절)
CEILING_N = 10                 # 팔마다 묻는 번 수(번마다 다른 씨앗, 팔끼리는 같은 씨앗)
CEILING_TABLE = "by-field"     # 표 꼴: "by-field"(밭마다 한 줄) | "by-day"(날마다 한 줄)

# 이음매 판의 실행 규모 — 임시 결정(설계 노트 2-5 차례와 멈춤 · 2-7)
SEAM_N_SEEDS = 3                                   # 팔마다 마을 수(시범)
SEAM_STAGE0 = (("none", 0), ("law-out", 0))        # 0단계에 먼저 돌리는 (팔, 씨앗)


# 실행 규모 — 임시 결정(설계 노트 1-2 · 1-7). 호출 수와 비용을 정한다.
N_MAIN = 6               # main 마을 수
N_SCRAMBLE = 2           # 섞은 판 마을 수
SCRAMBLE_SEED0 = 100     # 섞은 판 마을 씨앗의 시작
N_PRIOR_SPEAK = 25       # 혼자 하는 판: 대상마다 말하는 쪽 물음 수
N_PRIOR_LISTEN = 12      # 혼자 하는 판: 기호마다 듣는 쪽 물음 수

# 모든 실행을 합친 지출 상한(달러) — 사용자 결정(2026-11-29). 누계 장부(`spend.py`)가 지킨다.
SPEND_CAP_USD = 100.0

# 실제 모델 — 임시 결정. 값은 (입력, 출력) 백만 토큰당 달러, 프롬프트 10만 토큰 이하
# 기준(Haiku 5.5는 그 위로 0.50 · 2.50 — 이 놀이의 물음은 그보다 훨씬 짧다).
# 2026-11-29에 공식 가격표(2026-11-03 판)와 대조함 — 세 값 모두 같다. 가격이 바뀌면 여기를 고친다.
# Sonnet 5.6은 2026-12-24에 공식 문서로 확인(docs/norm-llm-1224.md 6절).
MODEL_PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0),
                "claude-sonnet-5-6": (2.0, 10.0),
                "claude-opus-5-5": (4.0, 20.0)}
MODEL_MAX_TOKENS = 4000  # 답 하나의 출력 상한(속생각 포함)
MODEL_TIMEOUT_S = 120.0  # 요청 하나를 기다리는 초
MODEL_RETRIES = 5        # 요청 하나를 다시 보내는 횟수(다시 보낸 것도 호출로 센다)
RETRY_BACKOFF_MAX_S = 30   # 다시 보내기 전 기다림(1, 2, 4 … 초)의 상한
RETRY_WAIT_MAX_S = 120     # 서버가 일러 준 기다림을 따르는 상한(초)
# 묶음 호출(Message Batches — 한 번 묻고 끝나는 물음들. 설계 노트 14절) — 임시 결정
BATCH_DISCOUNT = 0.5       # 묶음으로 보낸 호출의 값은 제값의 이만큼(청구서로 확인)
BATCH_POLL_S = 30          # 묶음이 끝났는지 다시 보는 간격(초)
BATCH_WAIT_MAX_S = 6 * 3600   # 이만큼 기다려도 안 끝나면 멈춘다(다시 돌리면 이어받는다)
BATCH_MISS_SYNC_SHARE = 0.1   # 답을 못 받은 물음이 이 몫 이하일 때만 하나씩 제값으로 다시 묻는다
# 호출 하나의 최악 값 어림(금액 상한이 동시에 떠 있는 호출까지 품게 하려는 것):
RESERVE_TOKENS_PER_CHAR = 4   # 입력 한 글자의 토큰 수 상한(UTF-8 한 글자는 많아야 4바이트)
RESERVE_IN_OVERHEAD = 1000    # 답 꼴 지시 등 API가 덧붙이는 입력 토큰의 넉넉한 어림


@dataclass(frozen=True)
class FallowConfig:
    """휴경 마을(docs/norm-llm-1224.md) — 밭 넷 가운데 하나가 무성해야 모두 잘 돋는다. 전부 임시 결정."""
    seed: int = 0
    n_days: int = 36
    n_agents: int = 6
    cap: int = 100            # 밭 하나에 달리는 열매의 상한(첫날은 가득)
    bite: float = 0.3         # 한 사람이 먹는 몫(아침 열매 가운데)
    crowd: float = 0.6        # 한 밭에서 하루에 나올 수 있는 몫 — 둘이 넘으면 나눠 먹는다
    lush: int = 75            # 저녁에 이만큼 남은 밭이 하나라도 있으면 모두 잘 돋는다
    grow_good: int = 35       # 잘 돋는 밤에 밭마다 돋는 열매
    grow_poor: int = 14       # 그렇지 않은 밤
    need: int = 10            # 하루에 쓰는 기운(열매 하나 = 기운 하나)
    body0: int = 60
    body_max: int = 200       # 넉넉히 — 막히면 더 먹을 까닭이 없어진다
    ash_cost: int = 3         # 재 뿌리기의 값 — 몸의 기운에서 나가 늘 치를 수 있다
    leave_first: int = 7      # 이 날부터
    leave_every: int = 3      # 이만큼마다 가장 오래 산 이가 떠나고 새 주민이 온다
    keep_days: int = 12       # 물음에 싣는 지난 날(본 날만)
    keep_talk: int = 3        # 물음에 싣는 지난 저녁 말
    line_max: int = 100       # 한마디 · 남긴 글의 글자 상한
    # 서로 다른 주민(docs/norm-llm-varied-1224.md). 자리마다 하나씩, 떠나면 새 주민이 자리를 물려받는다. 비면 모두 같다
    needs: tuple = ()         # 하루에 쓰는 기운(평균은 need와 같게)
    models: tuple = ()        # 자리마다의 모델


# 다양한 마을의 자리 여섯 — 모델 둘 × 쓰는 양 셋이 하나씩. 임시 결정
FALLOW_VARIED = {"needs": (14, 6, 10, 14, 6, 10),
                 "models": ("claude-sonnet-5-6", "claude-haiku-5-5", "claude-sonnet-5-6",
                            "claude-haiku-5-5", "claude-sonnet-5-6", "claude-haiku-5-5")}


@dataclass(frozen=True)
class FallowJudgeConfig:
    """휴경 마을의 판정 기준 — 첫 유료 판 전에 고정(docs/norm-llm-1224.md 3절). 날은 1부터 센다."""
    pick: tuple = (16, 21)          # 금기를 정하는 구간
    window: tuple = (23, 36)        # 판정 구간
    pilot_pick: tuple = (4, 10)     # 확인 판에서 "덜 먹는 곳"을 정하는 구간
    keep_share: float = 0.10
    follow_share: float = 1 / 3
    stray_share: float = 0.05
    min_breaks: int = 5
    new_days: int = 3
    fell_max: int = 1               # 이보다 많이 쓰러지면 그 마을은 살림이 무너진 것
    village_share: float = 0.75
    cut_ratio: float = 0.5
