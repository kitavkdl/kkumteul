# 뇌 2.0 "가" 단계 구현 계획 — 틀 · 뇌간/시상하부 · 조절물질 · 시상 · 기저핵

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 설계 14절의 "가"를 짓는다 — 뇌만 떼어 돌리는 시험 틀 위에서 뇌간 · 시상하부, 조절물질 핵, 시상, 기저핵(비평가 · Go/NoGo 문)이 시험 1 · 4 · 5 · 10 · 11 · 12 · 14 · 21 · 22를 통과하고, `brain2_enabled`가 꺼진 세계는 한 비트도 달라지지 않는다.

**Architecture:** 개체마다의 뇌 상태를 **한 줄짜리 벡터 둘**(평생 상태 `b2` · 유전자 `b2g`)에 두고 칸 자리는 배치표 `L`이 정한다. 부위마다 "한 개체의 줄만 만지는" numba 함수 하나씩이고, 세계 갈고리(`brain2_pre` · `brain2_post` · `brain2_inherit`)와 시험 틀(`Lab`)이 **같은 함수**를 부른다. 겉질은 이 단계에서 지금의 평생 배움 신경망 그대로이고, 그 출력이 기저핵의 문을 지난다.

**Tech Stack:** Python 3 · numpy · numba(`@njit(cache=True)`, fastmath 없음) · pytest.

**Spec:** `docs/superpowers/specs/2026-11-30-brain-design.md`(아래 "설계") — 식은 설계의 절 번호로 가리킨다. 식의 본보기 구현과 합격 수치는 `docs/superpowers/specs/2026-11-30-brain-proto.py`(아래 "시제품")와 설계 16절의 표 둘. 조각을 맡은 사람은 제 조각이 가리키는 절과 시제품의 해당 클래스를 읽는다(설계를 통째로 읽지 않는다 — 7만 자).

**다음 계획:** "나"(상구 · 펼침 층 · 편도체 · 소뇌 · 해마 · 되돌려 틀기)와 "다"(겉질 보강 · 사회 예측)는 이 단계가 끝난 뒤 따로 쓴다. 시제품으로 먼저 정할 것 셋 가운데 ②(되돌려 틀기의 번짐) · ③(맥락 층 평균 빼기)은 "나" 계획의 첫 조각이다. 설계 4.2의 "감각 → 근육 반사"(아픔이 온 쪽의 반대로 돌기 · 굳기)는 아픔의 방위가 몸에서 온 뒤라야 뜻이 있어 "나"에서 상구와 함께 짓는다 — 이 단계의 반사는 몸 물결 1의 "감각 → 분비샘" 그대로다.

## Global Constraints

- `brain2_enabled`가 꺼진 세계의 상태 해시는 지금과 같다(고정 300스텝 해시 시험 · `tests/test_core.py`와 `tests/test_body.py`의 해시 시험이 그대로 통과).
- `kernels.py`의 `P_*` · `Q_*`, `stages.py`의 `F_*` · `I_*` 칸은 늘리지 않는다. 뇌 2.0의 설정은 제 묶음(`b2_p` · `b2_l`)에 둔다.
- 새 저장 필드는 `AGENT_FIELDS` **맨 뒤**에 덧붙이고 `HASH_DEFAULTS`에 넣는다.
- 난수는 `rng.py`의 상태 없는 해시(`u01` · `normal`)만. 새 용도 번호는 맨 뒤에 장치마다 따로: `S_B2_GENE = 42`(유전자 변이 · 처음 값) · `S_B2_EXPLORE = 43`(탐색 잡음) · `S_B2_CLOCK = 44`(사건 시계 잡음). 있던 번호와 호출 차례는 안 건드린다.
- 유전 가중치 배열(`Win` · `Wrec` · `Wout`)의 모양과 변이 차례는 안 건드린다.
- 병렬 커널(`prange`)은 상태 묶음 `s`를 거치지 않고 배열을 직접 받는다. numba는 범위 검사가 없다 — 줄의 길이를 넘겨 쓰지 않는다.
- 에너지가 생기는 길을 만들지 않는다. 뇌 값은 `s.energy`에서 빼는 동시에 장부의 뇌 칸(`L_BRAIN`)에 더한다.
- 나누는 값에는 하한을 둔다. 수치마다 범위를 묶는다: ρ ∈ (−1, 1) · 샘과 문 ∈ [0, 1] · γ ≤ 0.98 · 선조체 입력 ≥ 0 · Go/NoGo ∈ [0.05, 10].
- 한 스텝 안에서 뒤에 도는 부위의 값(조절물질 터짐 · 문 · 작업 기억)은 **앞 스텝의 것**을 읽는다. 배움은 "앞 스텝까지의 흔적으로 배우고 → 이번 스텝의 것을 흔적에 더한다".
- 프롬프트 · 입력에 범주를 건네지 않는다(설계의 ✱): 어느 감각 칸이 "먹이" · "위험"인지를 코드에 적지 않는다. 감각 묶음은 배열의 이웃으로만 나눈다.
- 숫자는 모두 임시 결정이다 — `config.py`에 `brain2_` 머리로 두고 주석에 근거(설계 절 · 시제품)를 한 줄.
- 공개 레포: 절대 경로 · 서버 구성 · 다른 프로젝트 이야기를 적지 않는다. 주석과 문서는 한국어, "사용자"라고 쓴다.
- 시험은 `nice .venv/bin/python -m pytest -q <고친 시험 파일>`(전체 묶음은 서버 부하가 높으면 100분이 넘는다 — 조각마다 제 파일과 `tests/test_body.py` · `tests/test_core.py`만).
- 커밋은 조각마다 한 번, 고친 파일만 `git add`. push는 메인 세션이 한다.

## Review Focus

1. **모두 0인 입력과 터무니없이 큰 입력**(감각 1e6 · 에너지 0): 어느 칸도 NaN · inf가 되지 않고 문은 [0, 1]에 머문다 → 조각 4 · 5 · 6의 `test_*_extreme_inputs`.
2. **죽은 자리에 새 개체가 태어남**: 앞 개체의 평생 상태(Go/NoGo · 비평가 · 수면 압력)가 한 칸도 남지 않는다 → 조각 7의 `test_reused_slot_is_fresh`.
3. **`n_hidden`이 `h_max`보다 작은 개체**: 안 쓰는 은닉 칸이 x̂ · 작업 기억에 새지 않는다(0으로 읽힘) → 조각 5의 `test_small_hidden_no_leak`.
4. **꺼진 체크포인트를 켜서 읽기 · 켠 체크포인트를 꺼서 읽기**: 앞은 "넘어온 꼴" 기본값으로 채워지고, 뒤는 뇌 상태가 지워져 꺼진 세계와 같은 해시로 돈다 → 조각 7의 `test_switch_on_from_old_checkpoint` · `test_switch_off_clears`.
5. **벌만 오래 받는 개체**: NoGo가 위 끝(10)에서 멈추고, 보상이 돌아오면 다시 열린다(문이 영영 닫힌 채 굳지 않는다) → 조각 6의 `test_nogo_ceiling_recovers`.

---

## 파일 구조

| 파일 | 맡는 일 |
|---|---|
| `kkumteul/brain2.py`(새로) | 배치표(`STATE_BLOCKS` · `GENE_BLOCKS` · `brain_layout`) · 설정 묶음(`pack_brain_params` · `BQ_*`) · 몸 신호 묶음의 칸(`BI_*`) · 개체 한 스텝(`agent_pre` · `agent_post`) · 세계 갈고리(`brain2_pre` · `brain2_post` · `brain2_inherit`) · 출생/넘어오기(`init_agent` · `gene_defaults`) |
| `kkumteul/brain2_core.py`(새로) | "가"의 부위 함수: `stem_step` · `nm_step` · `thal_step` · `bg_step` · `motor_step` · `brain_cost`. 모두 한 개체의 줄만 만진다 |
| `kkumteul/brain2_lab.py`(새로) | 세계 없이 뇌만 돌리는 시험 틀 `Lab`(각본 · 닫힌 고리 공용) |
| `kkumteul/config.py` | `brain2_*` 설정 · 입력 "뇌 블록" 40칸 · `preset=brain2_size` · `preset=brain2` |
| `kkumteul/kernels.py` | `AGENT_FIELDS` 끝에 `b2` · `b2g` · `HASH_DEFAULTS` · `alloc_state`의 차원 `"B2"` · `"B2G"`와 `b2_p` · `b2_l` · `b2_tot` |
| `kkumteul/rng.py` | 용도 번호 셋(42 ~ 44) |
| `kkumteul/world.py` | 갈고리 셋 · 켜고 끌 때의 `init_brain2` · `clear_brain2` · 통계 몇 줄 |
| `kkumteul/knockout.py` · `kkumteul/measure.py` · `kkumteul/pack.py` | `brain2_enabled`인 세계를 받으면 "뇌 2.0은 아직 못 읽는다"는 예외(옮기기는 "다" 단계) |
| `tests/test_brain2_frame.py` · `test_brain2_stem.py` · `test_brain2_nm.py` · `test_brain2_thal.py` · `test_brain2_critic.py` · `test_brain2_gate.py` · `test_brain2_world.py` | 조각마다 하나 |

### 정해 둔 꼴 (모든 조각이 따른다)

**상태**: `b2`는 `float32 (max_agents, NB)`, `b2g`는 `float32 (max_agents, NG)`. 꺼진 세계에서는 둘 다 `(max_agents, 1)`의 0이라 해시에 안 든다. 블록은 이름과 길이의 차례 있는 목록이고, 조각이 제 블록을 **목록 뒤에 덧붙인다**.

```python
# brain2.py
B2_VERSION = 1                       # 배치가 바뀌면 올린다. b2_l[0]에 실리고, 체크포인트의 것과 다르면 읽기를 거부한다
STATE_BLOCKS: list[tuple[str, str]]  # (이름, 길이 식) — 길이 식은 dims의 열쇠나 정수 문자열의 곱("NC*NX")
GENE_BLOCKS: list[tuple[str, str, float, float, float, float, float]]
#            (이름, 길이 식, 새 개체 기본값, 넘어온 개체 기본값, 변이 σ, 아래 끝, 위 끝)

def brain_dims(cfg) -> dict[str, int]
#   H = cfg.h_max · NC = 통로 수 16 · NWM = 4 · NM = 7 · NK = 충동 넷 · NS = 감각 묶음 수 · NCLK = 72 · NX = 2*H + 2*NWM + 2 + NCLK
def brain_layout(cfg) -> tuple[np.ndarray, int, int]
#   (L, NB, NG). L은 int64: L[0] = B2_VERSION, 이어서 dims, 스위치, 블록마다 시작 칸.
#   블록의 시작 칸은 상수 K_<이름>(상태) · G_<이름>(유전자)로 읽는다: b[L[K_GO] : L[K_GO] + NC*NX]
def pack_brain_params(cfg) -> np.ndarray          # float64, 칸은 BQ_* 상수
def gene_defaults(cfg, fresh: bool) -> np.ndarray # float32 (NG,)
```

**통로 16개와 고리**(설계 6.2 · 지금 출력과의 짝): `CH_FWD, CH_BACK`(앞뒤) / `CH_LEFT, CH_RIGHT`(돌기) / `CH_STRIKE, CH_GRIP, CH_GIVE, CH_DEPOSIT`(손) / `CH_JAW, CH_VOICE0, CH_VOICE1`(입) / `CH_REPRO`(번식) / `CH_WM0 … CH_WM3`(앞이마). 고리 번호는 `LOOP_OF[ch]`(0 ~ 5). 추력 u는 u⁺가 앞 · u⁻가 뒤 통로, 회전도 같다. 잠 출력과 분비 출력은 문을 안 지난다. 주의 고리(감각 묶음마다 하나)는 이 단계에서 통로로 두지 않고 시상 문의 편향 + 아세틸콜린만으로 돈다.

**몸 신호 묶음**(`float64 (N_BI,)` — 세계 갈고리는 `s.*`에서, `Lab`은 각본에서 채운다): `BI_ENERGY`(에너지 ÷ 번식 문턱) · `BI_FATIGUE`(근육 지친 몫 평균) · `BI_TEMP`(적응 기준과의 온도 차) · `BI_HURT`(상처) · `BI_PAIN`(통증) · `BI_ATE`(지난 스텝에 먹어 얻은 에너지 ÷ 번식 문턱) · `BI_TOUCH`(닿음) · `BI_LOST`(든 것 · 에너지의 까닭 모를 줄어듦 — 이 단계에서는 0) · `BI_NM0 … BI_NM0 + 4`(몸의 호르몬 수치 다섯: 도파민 · 세로토닌 · 노르아드레날린 · 옥시토신 · 코르티솔) · `BI_AGE` · `N_BI`.

**조절물질의 주인**: 깔린 수치 가운데 몸에 있는 다섯은 **몸의 것을 읽기만** 한다(`BI_NM0 …`). 뇌가 따로 갖는 것은 터짐 일곱과 깔린 수치 둘(아세틸콜린 · 아편계)이다. 뇌 안 신호가 몸의 깔린 수치를 움직이는 길은 `motor_step`이 분비 출력 칸에 더하는 기울임 하나다(`body.py`는 안 고친다).

**개체 한 스텝**(둘 다 `@njit(cache=True)`):

```python
def agent_pre(b, g, L, P, obs, body, groups, key_id, step) -> None
#   ① stem_step → ② thal_step(obs를 제자리에서 덮음) → 뇌 블록 입력 칸 쓰기
def agent_post(b, g, L, P, h, n_hidden, act, out_map, body, key_id, step) -> float
#   ⑦ bg_step → ⑧ nm_step → ⑩ motor_step(act를 문 지난 명령으로 덮음). 돌려주는 값 = 이번 스텝의 뇌 값(에너지)
```

**한 스텝의 자리**(`world.step`): 감각들 → `body_sense` → `mind_update` → **`brain2_pre`**(`body_gate` 자리 — `brain2`가 켜지면 `body_gate`는 안 부른다. 학습 조절 신호 `mod` 칸을 앞 스텝의 도파민 터짐으로 덮는다) → `think_plastic`(겉질) → **`brain2_post`** → `body_act` → … → `body_inherit` → **`brain2_inherit`**.

**스위치**(`config.py` · 병변 실험용 · `brain2_enabled`일 때만 뜻이 있다): `brain2_stem` · `brain2_nm` · `brain2_thal` · `brain2_critic` · `brain2_gate` · `brain2_stn` · `brain2_clock` · `brain2_wm` · `brain2_sleep`. 모두 꺼져 있으면 `brain2_enabled`가 켜져 있어도 행동이 `body` 세계와 같다(조각 7의 시험).

**켜는 조건**: `brain2_enabled`는 `mind_enabled`와 `body_enabled`가 함께 켜져 있어야 한다(아니면 설정 검증에서 오류).

**기본값 표**(임시 결정 — `config.py`의 `brain2_<이름>`. 유전자인 것은 ✦, 넘어온 개체의 기본값이 다르면 "새/넘"):

| 묶음 | 값 |
|---|---|
| 충동(4.1) | n 4 · m 3 · 설정점 ✦ 에너지 1.0, 나머지 0 · 무게 ✦ 에너지 1.0 · 피로 0.3 · 체온 0.3 · 상처 0.5 |
| 보상(4.1) | ✦ w_pain 1.0 · w_tonic 0.1 · w_like 1.0 · w_nov 0(해마가 없어 이 단계에서는 안 쓰임) |
| 잠(4.3) | ✦ τ_w 200 · τ_s 40 · θ_on 0.7 · θ_off 0.2 · a_c 0 · a_n 0.5 · a_p 1.0 · a_h 0.5 · 일주기 T 400 · T_u 10 |
| 지속 상태(4.5) | ✦ τ_A 50 · k_A 0.5 · 기준 0. 이 단계의 도발 = 통증의 오름분(소뇌가 "남이 만든 아픔"을 가르기 전의 임시) |
| 시상(5.1) | ✦ 묶음마다 ρ_m 0.1 · κ_m 새 0.7/넘 0 · 정규화 섞는 몫 새 1/넘 0(σ_m 0.5) · 문 편향 새 2.2/넘 6 · 바닥 0.2 · NA 터짐이 κ를 낮추는 세기 1.0 · 이득 행렬 0(허기 × 맛 · 냄새 묶음만 새 0.5) |
| 입력(6.0) | σ_x 0.5 · 가우스 바탕 6 · 폭 0.12 · ✦ 빠르기: 작업 기억 칸 0.7 · 0.8 · 0.9 · 0.95, 보상 통로 넷 0.8 · 시계 잡음 0.05 |
| 비평가(6.1) | ✦ α_v 0.1 · γ₀ 0.9 · γ_max 0.98 · λ 0.5 · κ_neg 0.5 · 보상 눈금의 시간 상수 2000스텝 · 눈금 하한 0.05 |
| 문(6.2) | ✦ G · N의 처음 값 1 · α_G 0.1 · α_N 0.1 · 기울기 k 4 · τ_ch 2 · κ 0.5 · k_ρ 2 · k_stn 0.5 · τ_stn 1.5 · 폭 0.5 · k_w 1.0 · k_h 0.4(제 문 되먹임 — **활성에** 더한다: A_c += k_h · (2 · g_c(앞 스텝) − 1). 조각 0의 시제품: 같은 값 40번 × 씨앗 5 모두 갈림 · 평균 6.0스텝) · θ_c 새 0.21(g ≈ 0.3)/넘 −0.55(g ≈ 0.9) · 앞이마 θ 0.74(g ≈ 0.05) · 터짐이 앞이마 문턱을 내리는 세기 1.5 · 탐색 잡음 0.03 + 0.3 × 깔린 노르아드레날린 |
| 작업 기억(7.3) | ✦ W(칸 4 × 은닉 — 개체마다 N(0, 0.5)로 뽑음) · d₀ 0.02 · k 1.0 · DA_opt 0.5 |
| 값(10절) | c_rest 0 · c_act 0 · c_plast 0(넘어오는 순간 값이 같게 — 생물 비율 팔은 설정으로 올린다) |

시제품에 같은 수치가 있으면 시제품의 것이 우선이다(이 표가 틀렸으면 표를 고친다).

### 조각 1을 지으며 정해진 것 (조각 2 ~ 7은 이 꼴을 쓴다)

- **블록 덧붙이기**: `K_이름 = _state_block("이름", "길이 식")` · `G_이름 = _gene_block("이름", "길이 식", 새, 넘, σ, 아래, 위)`. 둘 다 `L` 안의 칸 번호를 돌려준다(`b[L[K_이름] : L[K_이름] + 길이]`). 길이 식은 dims 열쇠와 정수의 `+` · `*` · 괄호. 유전자 기본값(새 · 넘)은 숫자 · `config` 속성 이름 문자열 · 함수 `f(cfg)` 가운데 하나. 등록은 `brain2.py` 맨 아래의 `from . import brain2_core as _core` 줄 **위**에 둔다(`brain2_core`가 `from .brain2 import K_…`로 불러 쓴다 — 순환 import를 피하는 자리). 블록은 상태 · 유전자 각각 48개까지(`MAX_BLOCKS`).
- **`L`의 머리**: `L_VERSION, L_H, L_NC, L_NWM, L_NM, L_NK, L_NS, L_NCLK, L_NX, L_NB, L_NG` · 스위치 아홉 `L_SW_STEM … L_SW_SLEEP`(값 = `brain2_enabled`와 제 스위치의 AND).
- **`P`의 칸**: `BQ_X = _bq("brain2_x")`로 덧붙인다. 있는 칸: `BQ_ON` · `BQ_SEED`(난수 씨앗) · `BQ_IN0`(뇌 블록 입력의 시작 칸) + 유전자가 아닌 전역 값. 유전자인 값은 `P`에 없다(`gene_defaults`가 `cfg`에서 읽는다).
- **뇌 블록 입력**: `obs[P[BQ_IN0] : P[BQ_IN0] + 40]`. 40칸의 차례는 조각 2가 `agent_pre` 끝에서 정해 적는다(충동 D · 앞 스텝의 r · 터짐 7 · 깔림 둘 · A · 수면 압력 S · 작업 기억 4 = 17칸, 나머지 0 — 칸 번호는 `BIN2_*` 상수로).
- **프리셋**: `preset=brain2`는 `mind_enabled`를 켜지 않는다(`body`와 같은 꼴) — 작은 세계는 `small("stage4", "conflict", "brain2")`처럼 만든다.
- **고정 해시**: 상수는 `tests/test_stages.py`의 `PINNED_HASH_300`이다(`tests/test_core.py`에는 없다). 조각마다 끝에 돌릴 것은 `tests/test_brain2_frame.py`와 제 시험 파일 — `tests/test_body.py tests/test_core.py`는 43분이 걸리므로 `kernels.py` · `config.py` · `world.py`를 고친 조각(7)에서만 돌린다.
- **`sense_groups(cfg)`는 이미 있다**(NS = 11: 시야 둘 · 듣기[종류 2] · 냄새 · 닿음 · 보이는 맛 · 입안의 맛 · 통증[종류 1] · 온도 · 평형 · 고유감각). 조각 4는 `thal_step`만 짓는다.
- **`out_map_of(cfg)`도 이미 있다**(int64 `(NC, 2)` · 앞이마 통로는 `(0, 0)`) · `LOOP_OF = [0,0,1,1,2,2,2,2,3,3,3,4,5,5,5,5]`.
- **`Lab`**: 대역 겉질의 은닉은 `lab.h`, 제안은 `lab.u`. `lab.obs`는 스텝 뒤에는 시상을 지난 값이고 들어온 감각은 `lab._obs_in`. `body` 기본값은 `BI_ENERGY = 1.0` · 나머지 0. `agent_pre` · `agent_post`는 한 개체의 줄을 받고 `key_id`는 개체 번호다.
- **조각 7에 남은 것**: `world.set_config`가 `b2_p` · `b2_l`을 다시 채우게 하기 · 실행 중 `brain2_enabled`를 바꿀 때의 `init_brain2` · `clear_brain2` · 출생 때 `b2` 줄 비우기.

### 조각 2를 지으며 정해진 것 (조각 3 ~ 7은 이 꼴을 쓴다)

- **numba 캐시 함정**: `brain2.agent_pre` · `agent_post`는 `brain2_core`의 부위 함수를 안에 품은 채 캐시된다. `brain2_core.py`만 고치면 옛 캐시가 그대로 쓰여 **새 코드가 돌지 않는다.** 부위 함수를 고친 뒤 시험을 돌리기 전에 `kkumteul/__pycache__/brain2*.nb*`를 지운다(`trash`).
- **`K_SLEEP_BIAS`(1칸)는 조각 2가 이미 등록했다**(`stem_step`이 읽는다). 조각 6은 다시 등록하지 않고 `motor_step`이 값만 적는다.
- **`K_DRIVE`의 둘째 칸**은 "D 앞 + 1"이고 0은 "앞 스텝 없음"이다(갓 태어난 개체의 첫 스텝에 r_h가 튀지 않게). 출생 때는 0으로 둔다.
- **r_l은 지금 0이다** — 조각 3이 `stem_step`의 `r_l = 0.0` 자리를 아편계 터짐의 오름분 × 무게로 바꾼다. r_n(낯섦)은 해마가 없어 0.
- **뇌 블록 입력의 칸(`BIN2_*`)**: D 0 · r(앞 스텝) 1 · 터짐 일곱 2 ~ 8 · 깔림 둘 9 ~ 10 · A 11 · S 12 · 작업 기억 13 ~ 16 — 쓰는 칸 17(`BIN2_USED`). `agent_pre`가 `P[BQ_ON]`이 켜졌을 때만 쓴다. 조각 3 · 5는 제 칸을 채우기만 한다.
- **충동이 읽는 몸 신호**: 에너지 `BI_ENERGY` · 피로 `BI_FATIGUE` · 체온 |`BI_TEMP`| · 상처 `BI_HURT`. 유전자 기본값: 설정점 [1.0, 0, 0, 0] · 충동 무게 [1.0, 0.3, 0.3, 0.5] · 보상 무게 [1.0, 0.1, 1.0, 0] · 지속 상태 [50, 0.5, 0].
- **잠**: 통증이 `brain2_sleep_wake_pain`(0.5) 이상이면 바로 깨고 잠들지 않는다 · 굶주림(에너지 0)도 깨운다 · θ_off는 θ_on − 0.05를 넘지 못한다. 수면 압력의 "겉질 활동 몫"은 아직 1로 둔다(`stem_step`은 겉질보다 먼저 돈다 — 앞 스텝의 활동을 담을 칸은 조각 5 · 6에서 정한다).
- **끄기**: `stem` 스위치가 꺼지면 충동 · 보상 · 앞 통증 · 공격 각성 칸이 0, `sleep` 스위치가 꺼지면 잠 상태만 0(S · ψ는 그대로).
- **조각 7이 볼 것**: 유전자 블록의 변이 폭 σ는 블록마다 하나다 — `G_SLEEP`은 시간 상수(수백)와 문턱(0 ~ 1)이 섞여 있어 변이가 문턱 쪽에만 닿는다. 변이 커널에서 상대 변이로 할지 정한다.
- 잰 값: 포만 보상 비 1.84(모자람 0.8의 0.0612 ÷ 0.15의 0.0333 · 합격선 1.5) · 과식 r_h −0.0184 · 통증 r_p −0.55 → −0.05 · 잠듦 240스텝 / 깸 290스텝 · 공격 각성의 50스텝 뒤 비 0.364.

### 조각 3을 지으며 정해진 것 (조각 4 ~ 7은 이 꼴을 쓴다)

- **`K_DELTA`(2칸: `DE_RAW` · `DE_TILDE`)는 조각 3이 이미 등록했다.** 조각 5는 다시 등록하지 않고 `bg_step`이 두 칸을 채운다(`K_REW_SCALE`은 조각 5 몫). `nm_step`은 `DE_TILDE`(δ ÷ 눈금)만 읽는다 — 도파민 터짐 = tanh(δ̃), 음수면 κ_neg배.
- **κ_neg는 지금 전역 `BQ_KAPPA_NEG`(`brain2_critic_kappa_neg` 0.5)에서 읽는다.** 조각 5가 `G_CRITIC` 유전자로 옮기면 `nm_step`의 그 한 줄도 같이 고친다.
- **`K_NM_AUX`(2칸: `AX_PAIN` 통증의 앞 스텝 값 · `AX_STRESS` 느린 스트레스 적분)를 더했다** — `stem_step`이 `K_PAIN_PREV`를 같은 스텝에 덮어써 `nm_step`은 제 사본이 있어야 통증 오름을 본다.
- **`nm_step`은 `agent_post`에서 돈다.** 터짐은 한 스텝 늦게 다른 부위에 닿는다 — r_l = w_like × max(아편계 터짐(앞 스텝) − `K_NM_PREV`[아편계], 0)는 먹은 **다음** 스텝에 뜬다(r_h는 같은 스텝).
- **`G_NM_GAIN`은 터짐 일곱과 뇌의 깔림 둘(아세틸콜린 · 아편계)에만 곱한다.** `K_NM_BURST`에 담긴 값은 이미 곱해진 것 — 조각 6의 문이 도파민을 `K_NM_BURST[NM_DA]`에서 읽으면 "도파민 뺌"이 절로 먹는다(`K_DELTA`를 직접 읽으면 안 먹는다). 몸 수치의 사본 다섯에는 `G_NM_BIAS`만 더한다.
- **터짐의 원천**: 도파민 δ̃ · 노르아드레날린 tanh(2.0 × 통증 오름) · 아편계 tanh(4.0 × 먹은 양 + 0.5 × 닿음). 나머지 넷은 "가"에서 0. 노르아드레날린 · 아편계는 앞 값의 0.4배로 가라앉는다. 아세틸콜린 깔림: 깸 0.6 · 느린파 0.1 · REM 0.9. 깔린 아편계는 터짐을 τ 20으로 따른다.
- **`K_RBAR`**: [0] r의 τ 100 평균 · [1] τ 2000 평균("평생 평균"의 자리). 조각 6의 ρ = tanh(k_ρ × ([0] − [1])). **`K_NM_DRIVE`**(5) = 0.5 × [보상 빠르기 · 배부름 × 안전 · 0 · 닿음 · 느린 스트레스](노르아드레날린 칸은 몸의 반사가 맡아 0).
- **끄기**: `nm` 스위치가 꺼지면 터짐 · 앞 값 · 깔림(사본 다섯 포함) · 기울임 · r̄ · 보조값이 모두 0, r_l도 0.
- 숫자는 모두 임시 결정(`config.py`의 `brain2_nm_*`). **볼 것**: r_l(한 입 0.197)이 굶주린 한 입의 r_h(0.061)의 세 배쯤이다 — 비평가가 붙은 뒤 좋아함이 먹이 학습을 덮으면 `brain2_nm_opi_ate`나 w_like를 낮춘다.
- 잰 값: 도파민 터짐 δ̃ +0.8 → 0.664 · −0.8 → −0.332 / 노르아드레날린 통증 0 → 0.6에 0.834, 머문 스텝 0.334 / 아편계 먹기 0.197 · 닿음 0.245 / r̄ 500스텝 뒤 0.0993(평생 0.0221) / 좋아함 줄은 도파민을 뺀 개체와 같음(차 0) · 도파민 터짐은 0.762 대 0.

### 조각 4를 지으며 정해진 것 (조각 5 ~ 7은 이 꼴을 쓴다)

- **새 블록**: 상태 `K_ADAPT`(길이 `NTH` = 묶음 길이의 합 · `brain_dims`의 새 열쇠, `L`의 머리에는 없다) · `K_THAL_GATE`(`NS` — 이번 스텝에 문이 지나가게 한 몫) · `K_DRIVE_DEV`(`NK` — 충동마다 |설정점 − 몸 값|, `stem_step`이 적는다: `thal_step`의 서명에 `body`가 없어서). 유전자 `G_THAL`(`NS*5` — 묶음 m의 칸은 `m*5 + TH_RHO/KAPPA/NORM/BIAS/FLOOR`) · `G_THAL_GAIN`(`NS*(NK+7)`).
- **설계와 달리 한 곳 — 정규화의 풀은 들어온 값(적응 전)의 합이다.** 길든 값의 합으로 나누면 길든 칸이 풀을 줄여 도로 커진다(습관화 비 0.67 · 딴 칸 5.9% 어긋남). 길든 값이 입력의 부호를 뒤집으면 0으로 둔다(쉬는 동안 음수로 되튀지 않게).
- **차례**: 적응 → 이득 → 정규화 → 문. 탈습관화는 κ_eff = κ × (1 − `brain2_thal_na_dishab` × 노르아드레날린 터짐(앞 스텝)).
- **문**: 보통 · 큰 소리 묶음은 σ(편향 + `brain2_thal_ach` × 깔린 아세틸콜린) · 통증 묶음은 σ(편향 − `brain2_thal_pain_close` × (아편계 + 노르아드레날린 터짐)). 잠든 동안 보통 묶음만 닫힌다. 주의 출력은 "가"에 없다.
- **이득의 기본값**: 새 개체만 에너지 충동 × 냄새 · 보이는 맛 · 입안의 맛 묶음 0.5(`SG_SMELL = 3` · `SG_TASTE_VIS = 5` · `SG_TASTE_VAL = 6`). 넘어온 개체는 이득 0.
- **넘어온 개체의 어긋남**은 1e-3이 아니라 0.2%까지다(편향 6에서 지나가는 몫 0.998 — 통증 묶음과 첫 스텝). 조각 7의 "넘어온 개체는 옛 뇌와 같다" 시험은 이 폭을 허용한다. 더 좁히려면 `brain2_thal_bias_mig`를 7로.
- **끄기**: `thal` 스위치가 꺼지면 `thal_step`은 `b`를 건드리지 않는다(`K_THAL_GATE`의 0은 "닫힘"이 아니라 "안 돌았음").
- **유전자 기본값은 새 개체와 넘어온 개체가 블록에 따라 다르다** — 앞 조각 시험의 "전체가 같다"는 제 블록만 견주게 고쳤다.
- **볼 것**: 통증이 갑자기 오르면 노르아드레날린 터짐(0.83)이 다음 스텝의 통증 문을 0.7배쯤으로 닫는다 — 세계에서 통증 학습이 약하면 `brain2_thal_pain_close`(2.0)부터 본다. 갓 태어난 첫 스텝은 깔린 아세틸콜린이 0이라 감각이 조금 작다.
- 잰 값: 습관화 20스텝째 0.438배 · 100스텝 쉰 뒤 1.06배 / 딴 칸 차 0.00% / 탈습관화 2.27배 / 정규화 무늬 차 0 · 나가는 합 0.761 → 0.845(들어온 합 열 배) / 잠든 시야 0.22배 · 통증은 그대로 / 아편계에 통증 0.78배 / 허기에 냄새 1.30배.

### 조각 5를 지으며 정해진 것 (조각 6 · 7은 이 꼴을 쓴다)

- **새 상태 블록**: `K_X`(NX — 이번 스텝의 x̂) · `K_X_PREV`(NX) · `K_WM`(4 — 작업 기억 m) · `K_CLK`(8 — 사건 흔적: 앞 넷은 작업 기억 칸, 뒤 넷은 보상 통로) · `K_V_W`(NX+NK — 비평가 가중치) · `K_V_E`(NX+NK — 적격 흔적) · `K_V_PREV`(1 — 이번 스텝의 V, 배움 전 가중치로 잰 값) · `K_REW_SCALE`(1) · `K_DRV_PREV`(NK) · `K_EVT_SIG`(8 — 보상 통로 값 [이번 넷 · 앞 넷]). 뒤 둘은 계획에 없던 것.
- **새 유전자 블록**: `G_CRITIC`(5: α_v · γ₀ · λ · κ_neg · 눈금 τ) · `G_WM`(3) · `G_CLK_D`(8) · `G_WM_W`(4 × H · 기본 0). κ_neg는 이제 `G_CRITIC`에서 읽는다(`BQ_KAPPA_NEG`는 없앴다).
- **x의 차례**: [h⁺ · h⁻ · m⁺ · m⁻ · A · 두려움 · 시계 72]. 시계는 `(음양*4 + 칸)*6 + 바탕` 48칸 뒤에 보상 통로 `채널*6 + 바탕` 24칸. x̂ = x ÷ (σ_x + Σx). 비평가의 입력은 [x̂ · `K_DRIVE_DEV`]. 이번 스텝 x̂의 앞 2H칸의 합이 Σ|h|(겉질 활동)이다.
- **`bg_step` 안의 차례**: 작업 기억 → 시계 → x̂ → V → δ → 배움(시제품의 차례). `evt_step`(새 함수)은 `agent_pre`가 `stem_step` 앞에서 부른다 — 보상 통로의 오름분이 `brain2_clk_event`(0.05)를 넘는 스텝이 사건.
- **출생 때**: `b2.draw_wm_w(g, L, seed, key_id, sigma)`로 작업 기억의 읽기 무게 W를 뽑는다(난수 용도 `S_B2_GENE`). 넘어온 개체는 W = 0이라 m이 늘 0.
- **계획과 달리 한 곳 — 앞이마(작업 기억) 문**: g = σ(k · (−θ + 세기 · (NA + `brain2_wm_da_weight`(0.2) × |DA|))). 도파민 몫을 1.0 · 0.5로 두면 다 배운 뒤의 잔 오차(±0.04)가 문을 열어 시계를 스텝마다 다시 세운다(틈 4 실패). `brain2_wm_closed`(0.2) 아래의 문 값은 0으로 친다(스텝마다 5%씩 새면 10스텝 뒤 70%를 못 지킨다) · `brain2_clk_open`(0.3) 위로 쓰인 칸만 시계가 다시 선다.
- **조각 6이 할 것**: ⓐ 앞이마 문 넷은 지금 같은 문 값을 쓴다 — `K_GATE`의 앞이마 통로 값으로 바꿀 때 `wopen` 셈(`closed` 하한 포함)을 같이 옮긴다 ⓑ 수면 압력의 "겉질 활동 몫"(조각 2가 미룬 것) — 쓰면 조각 2의 잠 시험 수치(240 / 290스텝)가 흔들리니 켜고 끌 수 있게 두고 기본은 지금 꼴 ⓒ 도파민 터짐은 보상 눈금의 하한(0.05) 때문에 |δ| 0.03쯤부터 크게 선다 — 문의 학습이 이 포화를 만난다.
- **끄기**: 비평가를 끄면 δ · δ̃ · 가중치 0 / 시계를 끄면 사건 흔적 · 시계 칸 0(`evt_step`은 아무것도 안 씀) / 작업 기억을 끄면 m = 0 / 기저핵 쪽 스위치가 모두 꺼지면 `bg_step`은 `b`를 건드리지 않는다.
- **볼 것**: 작업 기억은 한 번 쓰이면 오래 남아 비평가가 단서 사이의 빈 구간에도 값(~0.4)을 매긴다 — 단서의 δ가 시제품보다 작은 까닭으로 본다(추정). 틈 12의 먹이 δ 0.221은 합격선 0.25에 가깝다.
- 잰 값(씨앗 0 · 1 · 2): 틈 0 · 300번 — 단서 δ 0.372 · 0.388 · 0.399(> 0.3) · 먹이 δ 0.93 → 0.093 · 0.086 · 0.055 · 빠짐 −0.33 · −0.42 · −0.33 / 틈 4 · 800번 — 단서 0.225 · 0.227 · 0.221(위 끝 0.336의 0.66배 · 시제품은 0.79배) · 먹이 0.116 · 0.141 · 0.121 · 빠짐 −0.21 · −0.16 · −0.25 · 내린 자리는 먹이 자리 +1 ~ 2스텝 / 틈 8 먹이 0.127 · 틈 12 0.221 / 시계를 끄면 틈 4의 먹이 δ 0.596 / α_v 0.02 ~ 0.3에서 |V| 최대 0.62 ~ 0.67 / 작업 기억 10스텝 뒤 0.757 / γ 0.90 ~ 0.98.

### 조각 6을 지으며 정해진 것 (조각 7은 이 꼴을 쓴다)

- **새 상태 블록**: `K_GO`(NC×NX) · `K_NOGO`(NC×NX) · `K_CH_A`(NC) · `K_GATE`(NC) · `K_GATE_PREV`(NC — 0은 "앞 스텝 없음", 담는 값은 1e-6 ~ 1) · `K_STN`(6) · `K_DW`(1) · `K_ACT_SUM`(1) · `K_COST`(3 = [쉬는 값 · 활동비 · 배움 값] — 장부 칸 `BT2_REST` · `BT2_ACT` · `BT2_PLAST`가 읽는다) · `K_CTX_ACT`(1 — 겉질 평균 |h|의 앞 스텝 값). **새 유전자 블록**: `G_GO0`(NC) · `G_NOGO0`(NC) · `G_THETA`(NC) · `G_GATE`(10: `GT_ALPHA_G · GT_ALPHA_N · GT_SLOPE · GT_TAU_CH · GT_KAPPA · GT_K_RHO · GT_K_STN · GT_TAU_STN · GT_K_W · GT_K_H`). 기본 θ: 새 개체 0.21 · 넘어온 개체 −0.55 · 앞이마 통로 0.74.
- **출생 · 넘어오기 때 `brain2.init_gate(b, g, L)`을 꼭 부른다**(G/N을 유전자의 처음 값으로 채우고 `K_STN`을 1로). 안 부르면 G = N = 0에서 못 떠난다.
- **`agent_post`의 차례**: `bg_step`(안에서 앞이마 문 → 작업 기억 · 시계 → x̂ → 비평가 → `gate_learn` → 고리 0 ~ 4의 문) → `nm_step` → `motor_step` → `brain_cost`(합을 돌려주고 `K_COST`에 세 갈래를 남긴다).
- **`motor_step`이 `act`를 덮는 법**: 문 스위치가 켜지면 추력 · 회전 칸은 g_앞 · max(u, 0) − g_뒤 · max(−u, 0), 나머지 통로는 g_c × u_c / nm 스위치가 켜지면 분비 출력 다섯 칸(`body_out0 + BOUT_NM + 0..4`)에 `K_NM_DRIVE`를 더함 / 잠 스위치가 켜지면 `act[ACT_SLEEP]`을 읽어 `K_SLEEP_BIAS`(= `brain2_sleep_bias` 0.3 × clip(u, −1, 1))에 적고 잠 +1 · 깸 −1로 덮음.
- **`brain_cost`**: 쉬는 값 = `c_rest`(스텝마다 상수 — 뉴런 수에 비례하지 않는다) · 활동비 = `c_act` × (Σ|문 × 제안| + Σ|작업 기억|) · 배움 값 = `c_plast` × `K_DW`. 기본 계수는 0.
- **계획과 달리 한 곳 넷**:
  1. **문의 배움이 읽는 도파민은 같은 스텝의 δ̃** — clip(δ̃, ±`brain2_gate_da_clip` 20) × `G_NM_GAIN[DA]`(도파민 뺌 · nm 끄기는 먹고 κ_neg는 안 먹는다). `K_NM_BURST`는 한 스텝 늦어 흔적과 짝이 안 맞고, tanh나 κ_neg 0.5로 누르면 틀어진다(κ_neg 0.5: 보상을 바꾼 뒤 400번 안에 옛 쪽이 안 풀림 · tanh/±3: 드문 보상이 눌려 먹이를 부르는 문이 0.01로 닫힘).
  2. **적격 흔적에 바닥** — e_c = max(g_c, `brain2_gate_elig_floor` 0.1) · x̂ ÷ (1e-3 + ‖x̂‖²). 바닥이 없으면 닫힌 문은 영영 못 배운다.
  3. **앞이마 통로의 문은 "가"에서 Go/NoGo를 안 쓴다**(조각 5의 타고난 꼴 그대로 · `brain2_gate_pfc_learn` 기본 꺼짐). 일반 문의 기계를 쓰면 되먹임이 문턱을 올려 시계가 안 서고 조각 5의 시험 셋이 깨진다(틈 0 단서 δ 0.280 · 틈 4 0.068 · 틈 8 먹이 0.491). 켠 판은 안 쟀다 — "나" 단계에서 다시 본다.
  4. **고르기 시험(시험 5)은 방의 설정 `ROOM`(탐색 잡음 1.0 · α 0.2)에서 잰다.** 기본값(α 0.1 · `brain2_gate_explore` 0.03)에서는 처음 틀린 쪽으로 굳은 채 못 빠져나오는 씨앗이 있다(반대쪽을 해 볼 길이 없다 — 시제품의 시험 5는 잡음 0.3으로 쟀다). **기본 탐색 잡음을 올릴지는 세계 연기에서 정한다**(같은 체크포인트에서 `brain2_gate_explore` 0.03 대 0.3의 두 팔).
- **시험이 계획과 달리 잰 것**: 벌은 ‖N‖ 비가 아니라 N·x̂ 비(시제품이 재는 값) · 시험 22는 x̂로 무게를 준 NoGo ÷ Go · 시상밑핵 끄기는 "가까운 값이 한 스텝 안에 갈림" · 문 끄기의 우연 수준은 α = 0에 k_ρ = 0도 같이(깔린 도파민 ρ만으로도 "보상이 늘면 열린 채 굳고 줄면 풀려" 고르기를 넘는다 — **시험 5는 G/N 배움만 가르지 않는다**) · 시험 11은 씨앗마다 방향, 크기는 다섯 평균.
- **수면 압력의 겉질 몫**: `brain2_sleep_cortex`(기본 0 — 조각 2와 비트까지 같다). 1이면 60스텝 뒤 S 0.146(0이면 0.260).
- **볼 것**: 완전히 닫힌 문은 바닥 0.1로만 배워 되돌아오는 데 400스텝쯤 걸린다 — 세계에서 오래 벌만 받은 개체가 얼마나 빨리 풀리는지는 모른다. `agent_post`가 통로 16 × x̂ 약 210칸을 스텝마다 곱한다 — 조각 7의 속도 한도에 걸리면 x̂ = 0인 칸을 건너뛴다.
- 잰 값(씨앗 0 ~ 4): 시험 5 고르기 앞 반 0.89 ~ 0.96 · 보상을 바꾼 뒤 반 0.94 ~ 1.00(> 0.80) · 벌의 N·x̂ 비 6.3 ~ 13.7(> 1.3) / 문을 끄면 0.508 · 0.509 / 시험 12 망설임 — 먼 값 0.03 ~ 0.12스텝 · 가까운 값 2.25 ~ 2.40 · 같은 값 6.28 ~ 7.22(안 갈림 0/40) / 시상밑핵을 끄면 가까운 값 0.88 ~ 0.97 / 시험 21 기다리기 — 세로토닌 높음 ÷ 낮음 2.53 ~ 2.94(V⁺ ≈ 0이면 1.00) / 시험 22 과식 — 턱 NoGo ÷ Go 1.26 ~ 1.39 · 턱 문 0.11 ~ 0.34 → 0.013 ~ 0.038 / 시험 11 원함 — 멀쩡 0.744 대 도파민 뺌 0.369(비 0.50 · 씨앗마다 0.30 ~ 0.90).

### 조각 7을 지으며 정해진 것 ("가"의 끝 — 세계 연기 전에 볼 것)

- **세계는 `--set preset=brain2`만으로 켜진다**(작은 세계는 `small("stage4", "conflict", "brain2")`). 갈고리 자리: `mind_update` 뒤 `brain2_pre`(`body_gate`는 안 부른다) · `think_plastic` 뒤 `body_act` 앞 `brain2_post` · `body_inherit` 뒤 `brain2_inherit`. `nm` 스위치가 켜졌을 때만 `mod` 칸을 `K_NM_BURST[NM_DA]`(앞 스텝)로 덮고, 꺼지면 임시 도파민 문(`body_gate`)이 다시 맡는다 — "스위치 아홉 끔 = `body` 세계"가 비트까지 같다.
- **변이는 상대 변이**: v ← v + σ × max(|v|, 0.1) × N(0, 1) · `GENE_BLOCKS`의 아래 · 위로 묶음 · σ = 0인 칸은 그대로 · 난수 `normal(씨앗, S_B2_GENE, 새 개체 id, 유전자 칸)`.
- **계획에 없던 것**: 상태 블록 `K_HURT_LAST`(1 — `body_sense`가 `s.hurt`를 같은 스텝에 지워 `BI_HURT`가 늘 0이 되므로 스텝 끝 갈고리가 옮겨 적는다) · 저장 안 하는 표 셋(`b2_gt` · `b2_grp` · `b2_om`) · 체크포인트의 `b2_version`(다르면 읽기를 거부) · `bench.py`의 `--arm {base,body,brain2}` · `--set`. 켜거나 끄면 `world.s`가 새 `State`로 바뀐다(도구는 `w.s`를 다시 읽는다). `measure` · `knockout` · `pack`은 뇌 2.0 세계를 거부한다.
- 잰 값: 장부 잔차 7.2 × 10⁻¹²(값 계수 셋 0.001 · 300스텝) · 끊고 이은 해시 == 안 끊은 해시 · 스위치 아홉을 끈 세계 == `body` 세계 · 넘어온 개체의 시상 어긋남 1.98 × 10⁻³ · 문 첫 스텝 0.591 → 열두 스텝 뒤 0.946 · bench 4스레드 `body` 4.1 ~ 4.4 ms 대 `brain2` 7.0 ~ 7.3 ms(약 1.7배 · 개체당 약 2배). 시험: `tests/test_brain2_*.py` 104 통과 · `test_body.py test_core.py test_stages.py` 76 통과(38분 · 고정 해시 그대로).
- **열린 문제 — 기본값의 세계에서는 무리가 굶는다**(작은 세계 5,000스텝 끝 개체 수: `body` 267 · `brain2` 기본값 20(재투입 바닥) · 문을 연 판 233):
  - 새 개체의 문 g ≈ 0.3(θ 0.21)이라 턱 · 다리 · 번식이 눌려 못 먹는다. 통로 하나만 열어서는 안 돌아오고 열두 통로를 다 열어야 한다.
  - 문을 열어 두어도(θ −0.55) 기본 NoGo 배움(α_N 0.1)에서는 문 평균이 0.46까지 닫히고 개체 수가 50쯤으로 준다 — 이 세계에서는 도파민 터짐의 평균이 음수(−0.03 ~ −0.12)라 NoGo가 자란다. α_N 0.02이면 문 평균 0.82 · 개체 수 233.
  - 살아남는 설정: `brain2_gate_theta=-0.55` · `brain2_gate_alpha_n=0.02`. 기본값 시험 `test_population_survives_5000`은 xfail로 두었고 문을 연 설정의 시험은 통과한다.
  - **다음에 정할 것**: ⓐ 왜 δ의 평균이 음수인가(타고난 보상의 평균 · 보상 눈금 · 비평가의 처음 값 — δ가 0 둘레로 서야 문이 한쪽으로 안 샌다) ⓑ 새 개체의 문턱 · α_N의 기본값을 살아남는 쪽으로 옮기고 조각 6의 시험이 기대는 값을 같이 고칠지. 세계 연기(큰 세계 · 넘어오기 팔)는 그때까지 위의 살아남는 설정으로 띄운다.

---

### 조각 7 뒤: 기본값의 세계에서 굶던 문제를 푼 꼴 (세계 연기는 이 기본값으로 띄운다)

- **잰 것**(작은 세계 `small("stage4", "conflict", "brain2")` 5,000스텝 끝 개체 수 · `body` 267): 옛 기본값 20 → **새 기본값 264**(문 평균 0.97 · NoGo 평균 0.93). 탐색 잡음 0.3이면 258 · 기준선 500이면 240(문 0.84) · 기준선 50이면 234(문 0.996).
- **까닭 ㉠ — 조금 닫힌 채 태어나면 못 연다**: 문 0.3이면 턱 · 다리 출력이 0.3배라 못 먹고, 못 먹으니 문을 열 보상이 없다(기준선을 켜도 20 → 42). → `brain2_gate_theta` 기본값을 0.21 → **−0.55**(넘어온 개체와 같음 · g ≈ 0.9 — 포화 아님). "열린 채 태어나고 벌 · 과식이 가려 닫는다."
- **까닭 ㉡ — 기다림의 값을 문이 "이 행동이 나빴다"로 읽었다**: δ의 평균은 0 둘레다(잰 값 −0.005 ~ +0.007). 그러나 보상이 드물면 보상 없는 스텝마다 δ = −(1 − γ)V의 잔 음수가 서고 드문 보상 때만 크게 양수다. 문의 적격 흔적은 문 값에 비례하므로(e ∝ g) 열린 문은 잔 음수를 온전히 받아 닫히고, 닫힌 문은 터짐을 바닥(0.1)만큼만 받아 못 돌아온다 — 평균 0인 신호가 닫힌 쪽에 눌어붙는다(방 실측: G·x̂ 0.92 → 0.10 · N·x̂ 0.92 → 2.0 · 문 0.93 → 0.10).
  → **도파민 기준선**(`brain2_da_base_tau` 200 · `brain2_da_base_clip` 1 · 상태 블록 `K_DA_BASE` · `B2_VERSION` 2): δ̃ = δ ÷ 눈금 − 기준선. 기준선은 느리게 따라가되 한 스텝의 차를 ±1로 잘라(짧고 큰 터짐 · 빠짐은 기준선을 못 옮긴다) 따라간다. 스텝마다 드는 기다림의 값은 깔린 도파민(ρ)의 몫이고 문의 배움은 평소에 대한 차만 읽는다(Niv 2007). tau 0 = 끔.
- **시간 상수 200인 까닭**: 50은 "보상이 바뀜"까지 금방 평소로 삼아 되돌림 배움을 깬다(시험 5의 뒤 반 0.33 ~ 0.58이 셋). 200은 다섯 씨앗 모두 통과(앞 0.87 ~ 0.99 · 뒤 0.91 ~ 1.00) · 500 ~ 1,000은 앞 반이 0.71 ~ 0.72로 내려가는 씨앗이 있다.
- **해 보고 버린 것**: 배움을 로그 대칭으로(G ← G·exp(α·da·e)) — 방에서 N·x̂가 여전히 2.5 ~ 4로 자라고 고르기 씨앗 하나를 깬다(뿌리는 곱셈꼴의 치우침이 아니라 e ∝ g).
- **볼 것**: ① 기준선은 오래 이어지는 벌 · 실망도 수백 스텝 뒤 평소로 삼는다 — 행동과 무관하게 스텝마다 오는 벌 2,000번 뒤에는 문이 다시 열린다(`test_nogo_ceiling_recovers`는 그래서 기준선을 끄고 잰다). 한두 스텝짜리 벌(맞음)은 그대로 남는다(벌 한 번의 δ̃ −20 · 기준선은 0.005만 움직임). ② 세계에서 문 평균이 0.97로 높다 — 가려 닫는 통로가 있는지는 세계 연기에서 통로별 문 · NoGo로 본다. ③ 시험이 기대던 값을 고친 곳: 틀 시험 셋(판 번호 2 · 문턱) · 타고난 문 시험(문턱 0.21은 유전자를 손으로 올려 잰다) · 시험 11(문턱 0.21에서 시작) · 틈 4의 빠짐 선 −0.15 → −0.12 · 생존 시험의 xfail을 뗌.

### Task 0: 시제품 — 값이 같은 두 선택이 갈리게 하는 되먹임(k_h)

**Files:**
- Modify: `docs/superpowers/specs/2026-11-30-brain-proto.py`(`Gate.act` · `test12`)
- Modify: `docs/superpowers/specs/2026-11-30-brain-design.md`(6.2의 "아직 덜 됨" 문단 · 16절 둘째 표의 시험 12 줄)
- Modify: `sessions/develop/brain2.md`(끝에 세 줄)

**Interfaces:**
- Produces: `k_h`의 기본값 하나(조각 6의 `brain2_k_h`).

- [ ] **Step 1**: `Gate.act`의 문턱에 `− k_h · (2 · g_앞 − 1)`을 더한다(`g_앞` = 앞 스텝의 제 문 값 · 처음에는 0.5). `test12`에 `k_h` 인자를 더하고 `k_h ∈ {0, 0.1, 0.2, 0.4}` × 씨앗 5개를 돌려 표로 찍는다: 먼 값 · 가까운 값 · 같은 값의 갈린 스텝(30스텝 안에 안 갈리면 "안 갈림").
- [ ] **Step 2**: 합격선을 모두 채우는 가장 작은 `k_h`를 고른다 — 같은 값: 잡음 0.03에서 5/5 씨앗이 30스텝 안에 갈림 · 먼 값: 1스텝 이하 · 가까운 값: 1 ~ 5스텝이고 먼 값보다 늦음 · `test5` 두 팔이 여전히 5/5 · 5/5 · 통로 하나짜리 고리는 NoGo가 3배가 되면 g < 0.2.
- [ ] **Step 3**: 어느 값도 못 채우면 되먹임을 문턱이 아니라 활성에 준다(`A_c += k_h · (2 · g_앞 − 1)`)를 같은 표로 한 번 더 재고, 그래도 안 되면 표와 함께 "덜 됨"으로 적고 멈춘다(세 번째 꼴을 짓지 않는다 — 메인 세션이 정한다).
- [ ] **Step 4**: 설계 6.2 · 16절과 `sessions/develop/brain2.md`에 고른 값과 잰 수치를 적는다. Run: `.venv/bin/python docs/superpowers/specs/2026-11-30-brain-proto.py | grep -n '12\|망설임'` → 고른 값의 줄이 찍힌다.
- [ ] **Step 5**: 커밋 `설계: 뇌 2.0 문에 제 문 되먹임(k_h) — 같은 값의 두 선택이 갈린다`.

### Task 1: 틀 — 설정 · 배치표 · 상태 필드 · 시험 틀

**Files:**
- Create: `kkumteul/brain2.py` · `kkumteul/brain2_core.py`(빈 부위 함수 여섯 — 아무것도 안 함) · `kkumteul/brain2_lab.py` · `tests/test_brain2_frame.py`
- Modify: `kkumteul/config.py`(몸 2.0 묶음 뒤) · `kkumteul/kernels.py`(`AGENT_FIELDS` 끝 · `HASH_DEFAULTS` · `alloc_state`) · `kkumteul/rng.py`(끝)

**Interfaces:**
- Produces: 위 "정해 둔 꼴"의 모든 이름 + 아래.

```python
# brain2_lab.py
class Lab:
    def __init__(self, n: int = 1, seed: int = 0, fresh: bool = True, n_hidden: int | None = None, **cfg_overrides)
    cfg; L; P; b; g; obs; h; act; body        # 배열: b (n, NB) · g (n, NG) · obs (n, n_in) · h (n, H) · act (n, n_out) · body (n, N_BI)
    u_fixed: np.ndarray | None                 # 주면 겉질의 운동 제안을 이 값으로 덮는다 (n, n_out)
    def step(self, obs: np.ndarray | None = None, body: np.ndarray | None = None) -> np.ndarray
    #   agent_pre → 대역 겉질(씨앗으로 뽑은 고정 Win · Wout의 tanh 한 층: h = tanh(Win @ obs), u = tanh(Wout @ h)) → agent_post.
    #   돌려주는 값 = 문을 지난 act (n, n_out). 스텝 번호는 안에서 센다
    def block(self, name: str) -> np.ndarray   # 상태 블록의 보기(view) (n, 길이)
    def gene(self, name: str) -> np.ndarray    # 유전자 블록의 보기
    def lesion(self, part: str) -> None        # 스위치 이름("stem" · "nm" · "thal" · "critic" · "gate" · "stn" · "clock" · "wm" · "sleep")을 끈다
    cost_total: float                          # 지금까지의 뇌 값 합
```

`Lab`의 대역 겉질은 "다" 단계에서 진짜 겉질 커널로 바뀐다 — 그때까지 `Lab`의 시험은 겉질을 시험하지 않는다.

- [ ] **Step 1: 실패하는 시험을 쓴다** — `tests/test_brain2_frame.py`

```python
def test_layout_blocks_do_not_overlap():      # brain_layout(cfg): 블록 시작 칸이 단조 증가 · 마지막 블록 끝 == NB · L[0] == B2_VERSION
def test_off_world_has_tiny_fields():         # brain2_enabled=False: s.b2.shape == (max_agents, 1) · s.b2g.shape == (max_agents, 1) · 둘 다 0
def test_off_world_hash_unchanged():          # tests/test_core.py의 고정 300스텝 해시 시험과 같은 설정 → 같은 해시(그 시험의 상수를 불러 쓴다)
def test_enable_requires_mind_and_body():     # body_enabled=False · brain2_enabled=True → 설정 검증 오류
def test_gene_defaults_fresh_vs_migrated():   # gene_defaults(cfg, True) != gene_defaults(cfg, False) · 모든 값이 GENE_BLOCKS의 [아래 끝, 위 끝] 안
def test_lab_runs_with_all_parts_off():       # 스위치를 모두 끈 Lab(n=3): step() 50번 → act == u(대역 겉질의 제안 그대로) · b는 처음 그대로 · cost_total == 0
def test_rng_uses_appended():                 # rng.S_B2_GENE == 42 · S_B2_EXPLORE == 43 · S_B2_CLOCK == 44 · S_BODY_GENE == 41 그대로
```

- [ ] **Step 2**: Run `nice .venv/bin/python -m pytest -q tests/test_brain2_frame.py` → FAIL(`No module named 'kkumteul.brain2'`).
- [ ] **Step 3**: 구현. `config.py`에 `brain2_enabled: bool = False` · 스위치 아홉 · 기본값 표의 숫자 · 입력 "뇌 블록" 40칸(`brain_in0` — 몸 블록 뒤 · 꺼져 있으면 0칸) · `preset=brain2_size`(= `body_size` + 뇌 블록) · `preset=brain2`(= `body` + `brain2_enabled`). `alloc_state`의 차원에 `"B2": NB if cfg.brain2_enabled else 1` · `"B2G"` 같은 꼴, `d["b2_p"]` · `d["b2_l"]` · `d["b2_tot"]`(뇌 값 누계 `BT2_REST, BT2_ACT, BT2_PLAST, N_BT2`)는 `body_p`와 같은 자리에서 지연 import로. 옛 체크포인트를 큰 입력으로 읽을 때 `Win`을 0으로 늘리는 길은 `body_size`가 쓰는 것을 그대로 쓴다.
- [ ] **Step 4**: Run 같은 명령 + `tests/test_body.py tests/test_core.py` → PASS.
- [ ] **Step 5**: 커밋 `뇌 2.0 틀: 설정 · 배치표 · 상태 필드 · 시험 틀(Lab) — 꺼진 세계는 그대로`.

### Task 2: 뇌간 · 시상하부 — 충동 · 타고난 보상 · 지속 상태 · 잠 스위치

**읽을 것:** 설계 4.1 · 4.3 · 4.5 · 시제품 `test10`.

**Files:**
- Modify: `kkumteul/brain2_core.py`(`stem_step`) · `kkumteul/brain2.py`(블록 · 유전자 덧붙임)
- Test: `tests/test_brain2_stem.py`

**Interfaces:**
- Produces: `stem_step(b, g, L, P, body) -> None`. 상태 블록 `K_DRIVE`(길이 2: D 지금 · D 앞) · `K_REW`(4: r · r_h · r_p · r_l) · `K_PAIN_PREV`(1) · `K_PERSIST`(2: 공격 각성 A · 두려움 — 두려움은 이 단계에서 0) · `K_SLEEP`(5: 압력 S · 위상 ψ · 잠들었는가 0/1 · 잠든 뒤 스텝 수 · 단계 0 깸/1 느린파/2 REM). 유전자 블록 `G_SETPOINT`(NK) · `G_DRIVE_W`(NK) · `G_REW_W`(4) · `G_SLEEP`(10) · `G_PERSIST`(3).
- Consumes: r_l에 쓸 아편계 오름분은 `K_NM_BURST`(조각 3)의 **앞 스텝** 값 — 조각 3 전에는 0으로 읽힌다.

- [ ] **Step 1: 실패하는 시험**

```python
def test_drive_formula():                 # 에너지 0.2 · 설정점 1.0 · 무게 1 · 나머지 0 → D == (0.8**4) ** (1/3) (오차 1e-5)
def test_satiety_reward_ratio():          # 시험 10: 같은 한 입(BI_ENERGY +0.05)의 r_h — 모자람 0.8에서의 값 ÷ 모자람 0.15에서의 값 > 1.5 (시제품 0.121 대 0.061)
def test_overeating_is_punished():        # 시험 22 앞 절반: 설정점 위에서 한 입 더 → r_h < 0
def test_pain_reward():                   # 통증 0 → 0.5: r_p == −(w_pain × 0.5 + w_tonic × 0.5) · 통증이 0.5에 머무는 다음 스텝: r_p == −w_tonic × 0.5
def test_sleep_pressure_and_switch():     # 깬 채 600스텝: S가 단조로 오르고 θ_on을 넘은 스텝에 잠듦 · 잠든 뒤 S가 내리고 θ_off 아래에서 깸 · 잠든 길이 > 5스텝
def test_pain_wakes_immediately():        # 잠든 개체에 통증 0.8 → 그 스텝에 깸
def test_sleep_stages_cycle():            # 잠든 동안 T_u = 10 주기: 주기마다 앞 8스텝 단계 1 · 끝 2스텝 단계 2
def test_arousal_integrates_and_leaks():  # 통증 오름 한 번 → A가 k_A만큼 오르고 τ_A = 50으로 샘(50스텝 뒤 처음의 0.30 ~ 0.42)
def test_stem_lesion():                   # lesion("stem"): r == 0 · D == 0 · A == 0 / lesion("sleep"): 잠들었는가가 늘 0
```

- [ ] **Step 2**: Run `… pytest -q tests/test_brain2_stem.py` → FAIL.
- [ ] **Step 3**: `stem_step`을 설계 4.1 · 4.3 · 4.5의 식 그대로. 졸림 Z의 "겉질의 잠 출력"은 `K_SLEEP_BIAS`(1칸 — 조각 6의 `motor_step`이 앞 스텝에 적어 둔 값)에서 읽는다. 일주기 잡음은 이 단계에서 넣지 않는다(a_c 기본 0).
- [ ] **Step 4**: Run → PASS.
- [ ] **Step 5**: 커밋 `뇌 2.0 뇌간 · 시상하부: 충동 · 타고난 보상 · 공격 각성 · 잠 스위치`.

### Task 3: 조절물질 핵 — 터짐 일곱 · 깔린 수치

**읽을 것:** 설계 4.4 · 6.1의 "도파민 터짐" 줄.

**Files:**
- Modify: `kkumteul/brain2_core.py`(`nm_step`) · `kkumteul/brain2.py`
- Test: `tests/test_brain2_nm.py`

**Interfaces:**
- Produces: `nm_step(b, g, L, P, body) -> None`. 상수 `NM_DA, NM_5HT, NM_NA, NM_OXT, NM_CORT, NM_ACH, NM_OPI`(앞 다섯은 `config.py`의 것과 같은 번호). 블록 `K_NM_BURST`(7 — 이번 스텝의 터짐. 다음 스텝의 다른 부위가 읽는다) · `K_NM_TONIC`(7 — 앞 다섯은 `BI_NM0 …`의 사본, 뒤 둘은 뇌의 것) · `K_NM_PREV`(7 — 터짐의 앞 스텝 값: r_l의 오름분 셈) · `K_RBAR`(2: 보상 빠르기의 느린 평균 · 그 평생 평균) · `K_NM_DRIVE`(5 — 몸의 분비샘에 더할 기울임: `motor_step`이 읽는다). 유전자 `G_NM_BIAS`(7) · `G_NM_GAIN`(7 — 효과의 세기).
- Consumes: `K_DELTA`(조각 5 — 그 전에는 0) · `K_REW` · `K_PAIN_PREV`.

- [ ] **Step 1: 실패하는 시험**

```python
def test_da_burst_is_squashed_delta():    # K_DELTA에 δ를 손으로 넣음: 터짐 == tanh(δ/눈금) (δ > 0) · δ < 0이면 κ_neg배(음수 폭 0.5)
def test_na_burst_on_pain_rise():         # 통증 0 → 0.6: NA 터짐 > 0.3 · 통증이 머무는 다음 스텝: 터짐이 앞의 절반 이하
def test_opioid_on_eating_and_touch():    # BI_ATE > 0 또는 BI_TOUCH > 0 → 아편계 터짐 > 0 · 둘 다 0이면 0
def test_tonic_copies_body_levels():      # K_NM_TONIC[:5] == body[BI_NM0:BI_NM0+5] · 아세틸콜린 깔림은 깨어 있을 때 > 느린파 잠일 때
def test_rbar_tracks_reward_rate():       # r = 0.1을 500스텝: K_RBAR[0] → 0.1(오차 0.02) · r = 0으로 바꾸면 내려감 · 평생 평균은 더 느리게 따라감
def test_nm_lesion():                     # lesion("nm"): 터짐 일곱 == 0 · 깔림 뒤 둘 == 0
def test_wanting_vs_liking():             # 시험 11의 좋아함 절반: G_NM_GAIN[NM_DA] = 0(도파민 뺌)인 개체와 멀쩡한 개체에 같은 먹이 줄 → K_REW의 r_l 줄이 서로 같다(오차 1e-6)
```

- [ ] **Step 2**: Run → FAIL.
- [ ] **Step 3**: `nm_step`을 4.4의 표대로. 이 단계에 없는 부위가 내는 신호(소뇌 오차 · 편도체 · 해마의 낯섦)는 0으로 두고, 그 자리를 `# "나" 단계: …` 주석 한 줄로 남긴다. 세로토닌 · 옥시토신 · 코르티솔의 "뇌 안 신호"는 `K_NM_DRIVE`에 적는다(배부름 · 안전 → 세로토닌 / 닿음 → 옥시토신 / 통증 · 굶주림의 느린 적분 → 코르티솔 / 보상 빠르기 → 도파민).
- [ ] **Step 4**: Run → PASS.
- [ ] **Step 5**: 커밋 `뇌 2.0 조절물질 핵: 터짐 일곱과 깔린 수치`.

### Task 4: 시상 — 적응 · 몸 상태의 이득 · 나눗셈 정규화 · 문

**읽을 것:** 설계 5.1.

**Files:**
- Modify: `kkumteul/brain2_core.py`(`thal_step`) · `kkumteul/brain2.py`(`sense_groups`)
- Test: `tests/test_brain2_thal.py`

**Interfaces:**
- Produces: `sense_groups(cfg) -> np.ndarray`(int64 `(NS, 3)`: 시작 칸 · 길이 · 종류 0 보통/1 통증/2 큰 소리). 묶음은 `config.py`의 입력 블록 경계에서 만든다: 시야는 채널마다 하나(방위 칸 여덟이 한 묶음) · 듣기 · 맛(보이는 맛 · 입안의 맛 따로) · 닿음 · 몸 블록의 통증 · 온도 · 평형 · 고유감각 각각. 내부 상태 · 옛 호르몬 칸 · 친족 · 흔적 · 규범 블록 · 뇌 블록은 **시상을 안 거친다**(옛 `Win`이 보던 뜻을 그대로).
  `thal_step(b, g, L, P, obs, groups) -> None`. 블록 `K_ADAPT`(시상을 거치는 칸 수) · `K_THAL_GATE`(NS). 유전자 `G_THAL`(NS × 5: ρ · κ · 정규화 몫 · 문 편향 · 바닥) · `G_THAL_GAIN`(NS × (NK + 7)).

- [ ] **Step 1: 실패하는 시험**(모두 `fresh=True`인 `Lab`에서 `thal_step`을 지난 `obs`를 읽는다)

```python
def test_habituation_and_recovery():       # 시험 4: 한 칸에 1.0을 20스텝 → 나가는 값이 첫 스텝의 50% 아래 · 100스텝 쉰 뒤 80% 위
def test_habituation_is_column_specific(): # 그동안 같은 묶음의 딴 칸에 처음 준 자극은 길들지 않은 개체의 값과 5% 안
def test_dishabituation_by_na_burst():     # 길든 뒤 K_NM_BURST[NM_NA] = 0.8 → 다음 스텝 나가는 값이 길든 값의 1.3배 위
def test_divisive_normalisation():         # 한 묶음에 [1, 2, 1]과 [10, 20, 10] → 나가는 무늬(합으로 나눈 것)의 차 < 0.05
def test_sleep_closes_all_but_pain():      # 잠든 개체: 보통 묶음의 나가는 값 ≤ 바닥 × 들어온 값 · 통증 묶음은 깬 때와 같음
def test_opioid_closes_pain_gate():        # K_NM_BURST[NM_OPI] = 0.8 → 통증 묶음의 나가는 값이 줄어듦
def test_migrated_agent_is_identity():     # fresh=False: thal_step 앞뒤의 obs가 1e-3 안에서 같다(문 편향 6 → σ ≈ 0.9975)
def test_thal_lesion():                    # lesion("thal"): obs 그대로 · 20번 되풀이해도 안 줆
def test_thal_extreme_inputs():            # obs 모두 0 · 모두 1e6 · NaN 없는지 · 문 ∈ [0, 1]
```

- [ ] **Step 2**: Run → FAIL.
- [ ] **Step 3**: `thal_step`을 5.1의 차례(적응 → 이득 → 정규화 → 문)대로. 정규화는 "섞는 몫" n으로: 나가는 값 = (1 − n) · v + n · v/(σ_m + Σ|v|).
- [ ] **Step 4**: Run → PASS.
- [ ] **Step 5**: 커밋 `뇌 2.0 시상: 적응 · 이득 · 정규화 · 문`.

### Task 5: 기저핵 입력 x̂ · 작업 기억 칸 · 사건 시계 · 비평가

**읽을 것:** 설계 6.0 · 6.1 · 7.3 · 시제품의 `Critic`(v1) · `microstim` · `test1` · `test1_gap`.

**Files:**
- Modify: `kkumteul/brain2_core.py`(`bg_step`의 앞 절반: `_build_x` · `_wm_update` · `_critic`) · `kkumteul/brain2.py`
- Test: `tests/test_brain2_critic.py`

**Interfaces:**
- Produces: `bg_step(b, g, L, P, h, n_hidden, key_id, step) -> None`(이 조각에서는 x̂ · 작업 기억 · 시계 · 비평가까지 — 문은 조각 6이 같은 함수 뒤에 붙인다). 블록 `K_X`(NX — 이번 스텝의 x̂) · `K_X_PREV`(NX) · `K_WM`(NWM) · `K_CLK`(NWM + 4 — 사건 흔적 y: 작업 기억 칸 넷 · 보상 통로 넷[먹이 · 아픔 · 뺏김 · 닿음]) · `K_V_W`(NX + NK — 비평가 가중치) · `K_V_E`(NX + NK — 적격 흔적) · `K_V_PREV`(1) · `K_DELTA`(2: δ · δ̃ = δ ÷ 눈금) · `K_REW_SCALE`(1). 유전자 `G_WM_W`(NWM × H) · `G_WM`(3: d₀ · k · DA_opt) · `G_CLK_D`(NWM + 4) · `G_CRITIC`(5: α_v · γ₀ · λ · κ_neg · 눈금 시간 상수).
- x의 차례: `[h⁺(H) · h⁻(H) · 작업 기억⁺(NWM) · 작업 기억⁻(NWM) · A · 두려움 · 시계(작업 기억 칸 4 × 양/음 2 × 바탕 6 = 48, 보상 통로 4 × 6 = 24)]`. `n_hidden`을 넘는 은닉 칸은 0으로 읽는다.
- 작업 기억 칸의 문은 이 조각에서 `K_GATE`(조각 6)의 **앞 스텝** 앞이마 값 — 조각 6 전에는 타고난 꼴을 `_wm_update` 안에서 바로 셈한다: `g = σ(k · (−θ_앞이마 + 세기 × (NA 터짐 + |DA 터짐|)))`(앞 스텝의 터짐).

- [ ] **Step 1: 실패하는 시험**(각본은 시제품 `test1` · `test1_gap`을 `Lab`으로 옮긴 것 — 씨앗 0 · 1 · 2 모두 통과해야 한다. 단서 = 한 시야 칸에 1.0 + 그 스텝에 `K_NM_BURST[NM_NA] = 0.5`(두드러진 일 — 소뇌가 놀람을 내기 전의 대역), 먹이 = `BI_ATE`와 `BI_ENERGY`의 오름. 단서 사이 간격은 6 ~ 30스텝으로 흩는다)

```python
def test_dopamine_moves_to_cue_gap0():     # 시험 1 · 틈 0: 300번 뒤 단서 때 δ > 0.3 · 먹이 때 δ < 처음의 50% · 먹이를 뺀 스텝의 δ < −0.2
def test_dopamine_moves_to_cue_gap4():     # 틈 4 · 800번: 단서 때 δ > 0.6 × 이론 위 끝(시제품의 ceil 식) · 먹이 때 δ < 0.25 · 빠진 시각의 내림 < −0.15 · 내린 자리가 먹이 자리 ±2
def test_long_gaps_are_bridged():          # 틈 8 · 12: 먹이 때 δ < 0.25
def test_clock_lesion_breaks_gap4():       # lesion("clock") · 틈 4: 먹이 때 δ > 0.5(예측 못 함)
def test_critic_stable_at_fast_rates():    # α_v 0.02 · 0.1 · 0.3 모두에서 |V| < 5로 머묾(발산 없음 — 걸음을 ‖입력‖²로 나눔)
def test_wm_holds_until_next_salient():    # 두드러진 일에 칸이 쓰이고, 10스텝 뒤 |m|이 쓴 직후의 70% 위 · 다음 두드러진 일에 새 값으로 바뀜 / lesion("wm"): 칸이 늘 0
def test_gamma_capped():                   # 세로토닌 깔림 1.0에서도 쓰이는 γ ≤ 0.98
def test_small_hidden_no_leak():           # n_hidden = 16 · h의 16번 칸부터 쓰레기 값(7.0)을 넣음 → K_X의 그 자리와 K_WM이 쓰레기 없는 판과 같다
def test_critic_extreme_inputs():          # h 모두 0 · r = 1e6 한 번: NaN 없음 · V와 가중치가 유한
```

- [ ] **Step 2**: Run → FAIL.
- [ ] **Step 3**: 구현. 차례(6.0 끝 줄): ㉠ 앞 스텝의 x̂ · 흔적과 지금의 r로 δ를 내고 비평가를 배운다 → ㉡ 작업 기억 칸 · 사건 시계를 고친다(사건이 일어난 스텝에 y = 1 · 아니면 d배로 샘 · 잡음은 `S_B2_CLOCK`) → ㉢ 이번 스텝의 x̂를 짓고 흔적에 더한다. 보상 통로의 "사건" = 그 값의 오름분이 문턱(0.05)을 넘은 스텝.
- [ ] **Step 4**: Run → PASS(틈 4의 수치를 시제품 둘째 바퀴 표 — 단서 0.31 · 먹이 0.03 · 내림 −0.27 — 와 나란히 커밋 글에 적는다. 20% 넘게 어긋나면 식을 시제품과 줄마다 대조한다).
- [ ] **Step 5**: 커밋 `뇌 2.0 비평가: x̂ · 작업 기억 칸 · 사건 시계(미세 자극) · δ`.

### Task 6: 행위자 — Go/NoGo 문 · 시상밑핵 · 버팀 · 운동핵

**읽을 것:** 설계 6.2 · 시제품의 `Gate`(v1) · `test5` · `test12` · 조각 0이 고친 6.2 문단.

**Files:**
- Modify: `kkumteul/brain2_core.py`(`bg_step`의 뒤 절반 `_gate` · `motor_step` · `brain_cost`) · `kkumteul/brain2.py`
- Test: `tests/test_brain2_gate.py`

**Interfaces:**
- Produces: 블록 `K_GO`(NC × NX) · `K_NOGO`(NC × NX) · `K_CH_A`(NC — 새는 적분기) · `K_GATE`(NC — 이번 스텝의 문) · `K_GATE_PREV`(NC) · `K_STN`(6 — 고리마다 s) · `K_SLEEP_BIAS`(1). 유전자 `G_GO0`(NC) · `G_NOGO0`(NC) · `G_THETA`(NC) · `G_GATE`(10: α_G · α_N · k · τ_ch · κ · k_ρ · k_stn · τ_stn · k_w · k_h).
  `motor_step(b, g, L, P, act, out_map) -> None` — `out_map`은 int64 `(NC, 2)`: 통로마다 (act의 칸 · 부호 +1/−1/0 = 그 통로가 지금 출력에 없음). `act`의 추력 칸은 `g_앞 · u⁺ − g_뒤 · u⁻`로, 나머지는 `g_c × u_c`로 덮고, 잠 출력 칸은 읽어서 `K_SLEEP_BIAS`에 적은 뒤 잠 스위치의 상태(잠 +1 · 깸 −1)로 덮는다. 분비 출력 칸에 `K_NM_DRIVE`를 더한다.
  `brain_cost(b, g, L, P) -> float` — 10절의 쉬는 값 + 활동비(Σ|문 × 제안| + Σ|작업 기억|) + 배움 값(이번 스텝 Σ|ΔG| + |ΔN| + |Δv|를 `K_DW`(1칸)에 모아 둔 것).
- 적격 흔적은 따로 두지 않는다 — 앞 스텝의 `K_X_PREV`와 `K_GATE_PREV`에서 그때그때 셈한다(흔적 한 스텝 · 설계 15절의 칸 어림).

- [ ] **Step 1: 실패하는 시험**(닫힌 고리 작은 방은 시험 파일 안의 함수 몇 줄이다 — `Lab.step`이 낸 문 값으로 다음 `body` · `obs`를 정한다. 씨앗 다섯 모두)

```python
def test_choose_and_switch():              # 시험 5: 왼 · 오른 통로 가운데 보상 주는 쪽의 문이 더 열린 시행 > 80%(400번의 끝 100번) · 보상을 바꾸면 다시 400번 안에 > 80%
def test_punished_action_grows_nogo():     # 시험 5 벌: 벌 받은 통로의 ‖N‖ ÷ 안 받은 통로의 ‖N‖ > 1.3(시제품 1.6)
def test_gate_learning_lesion():           # lesion("gate"): 문이 늘 1 · G/N 안 바뀜 / α_G = α_N = 0: 시험 5가 우연 수준(45 ~ 55%)
def test_go_nogo_start_at_one_and_floor(): # 새 개체의 G · N == 유전자 처음 값(1) · δ̃ = −1을 1,000번 줘도 G ≥ 0.05
def test_nogo_ceiling_recovers():          # δ̃ = −1 × 2,000번: N ≤ 10 · 그 뒤 δ̃ = +1 × 400번이면 문 > 0.5로 돌아옴
def test_hesitation():                     # 시험 12(θ = 0): 먼 값 ≤ 1스텝 · 가까운 값 1 ~ 5스텝이고 먼 값보다 늦음 · 같은 값도 30스텝 안에 한쪽으로(잡음 0.03 · 씨앗마다 40번 되풀이해 **40번 모두** — 평균만 보면 못 가른 판이 가려진다)
def test_single_channel_loop_closes():     # 번식 통로: N을 3배로 키우면 문 < 0.2
def test_stn_lesion_removes_hesitation():  # lesion("stn"): 가까운 값의 갈린 스텝 == 먼 값의 것
def test_waiting_needs_value_and_5ht():    # 시험 21: 기대 값 V⁺ 높음에서 세로토닌 0.8 대 0.1 → 열린 문이 이어지는 스텝 수의 비 > 1.3 · V⁺ ≈ 0에서는 비가 0.9 ~ 1.1
def test_overeating_closes_jaw():          # 시험 22 뒤 절반: 설정점을 넘겨 먹이는 닫힌 고리 300스텝 → 턱 통로의 ‖N‖이 처음의 1.2배 위 · 턱 문의 평균이 처음보다 낮음
def test_wanting_needs_dopamine():         # 시험 11의 원함 절반: G_NM_GAIN[NM_DA] = 0 → 배운 뒤의 앞 통로 문이 멀쩡한 개체보다 30% 넘게 낮음
def test_motor_signed_thrust():            # u = +0.8 · g_앞 0.5 · g_뒤 1 → act 추력 0.4 / u = −0.8 → −0.8
def test_sleep_output_is_only_a_bias():    # 잠 출력 +1을 계속 내도 S가 θ_on − 기울임 아래면 안 잠듦 · 잠 출력 칸은 스위치의 상태로 덮임
def test_gate_extreme_inputs():            # x̂ 모두 0 · δ̃ = ±1e6: NaN 없음 · 문 ∈ [0, 1] · G, N ∈ [0.05, 10]
def test_cost_nonnegative_and_zero_default(): # 기본 계수: brain_cost == 0 / c_rest · c_act · c_plast를 0.001로: 값 > 0이고 유한
```

- [ ] **Step 2**: Run → FAIL.
- [ ] **Step 3**: 구현. 차례(6.2의 "배움" 줄): 앞 스텝의 `K_X_PREV` · `K_GATE_PREV`와 이번 δ̃로 G · N을 배운다 → 순간 활성 → 새는 적분기 → 시상밑핵(s는 쓰고 나서 지친다) → 문 → `K_GATE_PREV` ← `K_GATE`. θ_c에 더해지는 것: 두려움(앞뒤 · 돌기) · 공격 각성(치기 — 내림) · 버팀. 제 문 되먹임(k_h)은 문턱이 아니라 **시상밑핵과 새는 적분을 거친 뒤의 A_c에** 더한다(시제품 `Gate.act`의 `h_form='활성'` — 문턱에 주면 0.4에서도 40번 중 4 ~ 9번이 안 갈리고 0.6부터는 가까운 값까지 안 열린다). 탐색 잡음은 `normal(seed, S_B2_EXPLORE, key_id, step × NC + c)`.
- [ ] **Step 4**: Run → PASS. 시험 5 · 12의 수치를 16절의 표와 나란히 커밋 글에.
- [ ] **Step 5**: 커밋 `뇌 2.0 행위자: Go/NoGo 문 · 시상밑핵 · 버팀 · 운동핵`.

### Task 7: 세계에 끼우기 — 갈고리 · 출생과 변이 · 넘어오기 · 장부 · 끊고 잇기

**읽을 것:** 설계 10절 · 15절 "지을 때 지킬 것" · `kkumteul/body.py`의 `body_inherit` · `kkumteul/world.py`의 `init_body` · `clear_body` · `tests/test_body.py`의 해시 · 장부 · 끊고 잇기 시험(같은 꼴로 쓴다).

**Files:**
- Modify: `kkumteul/brain2.py`(`brain2_pre` · `brain2_post` · `brain2_inherit` · `init_agent` · `_fill_body`) · `kkumteul/world.py`(`step`의 갈고리 셋 · `init_brain2` · `clear_brain2` · `stats`에 `b2_*` 몇 줄) · `kkumteul/knockout.py` · `kkumteul/measure.py` · `kkumteul/pack.py`(첫 줄에서 예외) · `kkumteul/bench.py`(`brain2` 팔)
- Test: `tests/test_brain2_world.py`

**Interfaces:**
- Consumes: `agent_pre` · `agent_post` · `gene_defaults` · `brain_layout`.
- Produces: `brain2_pre(step, s, fp, ip)` · `brain2_post(step, s, fp, ip, basal_mult)` · `brain2_inherit(step, s, fp, ip)` — `body.py`의 갈고리와 같은 서명. 안쪽은 "배열을 직접 받는 `prange` 커널(개체마다 `agent_pre`/`agent_post`) + 값 빼기 · 장부 더하기를 하는 순차 꼬리"의 두 토막이다. `World.init_brain2()`(산 개체를 넘어온 꼴 기본값으로) · `World.clear_brain2()`.
- 통계: `b2_da_burst_mean` · `b2_gate_mean` · `b2_asleep_frac` · `b2_nogo_mean` · `b2_cost`.

- [ ] **Step 1: 실패하는 시험**(작은 세계: `tests/test_body.py`가 쓰는 크기)

```python
def test_all_parts_off_equals_body_world(): # preset=brain2 + 스위치 아홉을 모두 끔 대 preset=body(입력 크기는 둘 다 brain2_size) · 300스텝: b2 · b2g 말고 모든 저장 필드가 같다
def test_ledger_residual_zero():            # 시험 14: preset=brain2 · c_rest = c_act = c_plast = 0.001 · 300스텝: 에너지 장부 잔차 == 0(있는 장부 시험의 식)
def test_resume_equals_uninterrupted():     # 150스텝에 저장 → 읽어 150스텝 더 == 안 끊은 300스텝(상태 해시)
def test_switch_on_from_old_checkpoint():   # 꺼진 세계의 체크포인트를 brain2로 읽음: 산 개체의 문이 0.85 ~ 0.95(g ≈ 0.9) · G == N == 1 · 비평가 0 · 시상을 지난 obs가 안 지난 것과 1e-3 안
def test_switch_off_clears():               # 켠 체크포인트를 꺼서 읽음: s.b2.shape == (max_agents, 1) · 그 뒤 스텝이 오류 없이 돎
def test_reused_slot_is_fresh():            # 개체를 죽이고 같은 자리에 태어나게 함: 새 개체의 평생 상태 == init_agent가 주는 값(부모 · 앞 개체의 G · N · 비평가 · S가 안 남음) · 유전자는 부모의 것 ± 변이
def test_gene_mutation_bounded():           # 200세대 흉내(brain2_inherit만 되풀이): 모든 유전자가 GENE_BLOCKS의 범위 안 · 변이 σ가 0인 유전자는 그대로
def test_population_survives_5000():        # preset=brain2 · 작은 세계 5,000스텝: 끝 개체 수 ≥ 같은 씨앗 preset=body의 50%(@pytest.mark.slow)
def test_tools_refuse_brain2():             # knockout · measure · pack에 brain2 세계를 주면 NotImplementedError("뇌 2.0")
```

- [ ] **Step 2**: Run → FAIL.
- [ ] **Step 3**: 구현. `brain2_pre`는 `world.step`에서 `body_gate`가 있던 자리(`mind_update` 뒤 · `think_plastic` 앞)에, `brain2_post`는 `think_plastic` 뒤 · `body_act` 앞에, `brain2_inherit`는 `body_inherit` 뒤에. `brain2`가 켜지면 `body_gate`는 부르지 않고 `mod` 칸을 `K_NM_BURST[NM_DA]`(앞 스텝)로 덮는다. `_fill_body`가 `s.energy` · `s.musc_f` · `s.temp_ref` · `s.hurt` · `s.pain` · `s.ate` · `s.touch` · `s.nm` · `s.age`에서 `BI_*`를 채운다. 새 유전자의 변이는 `normal(seed, S_B2_GENE, 개체 id, 유전자 칸 번호)`.
- [ ] **Step 4**: Run `… pytest -q tests/test_brain2_world.py tests/test_body.py tests/test_core.py` → PASS. 이어서 `.venv/bin/python -m kkumteul.bench`의 `body` 팔 대 `brain2` 팔 스텝 시간을 재어 커밋 글에(어림 1.6 ~ 2.2배 — 3배를 넘으면 `agent_post`에서 0인 입력 칸을 건너뛰게 한다).
- [ ] **Step 5**: 커밋 `뇌 2.0을 세계에 끼움: 갈고리 셋 · 출생과 변이 · 넘어오기 · 장부 — 임시 도파민 문(body_gate)을 갈아 끼움`.

---

## "가"가 끝난 뒤 (메인 세션)

- `docs/status.md`의 엔진 판 칸과 `sessions/develop/brain2.md`에 조각마다 잰 수치를 적는다(시험 번호 · 씨앗 수 · 값).
- 세계 연기: 같은 체크포인트에서 `preset=body` 대 `preset=brain2` · 5,000스텝 · 메모리 상한 3G(띄우기 전에 사용자께 보고). 개체 수가 안 무너지면 "나" 계획을 쓴다.
- "나" 계획의 첫 조각: 시제품으로 되돌려 틀기의 번짐(조각 12 대 24칸 · 배움 빠르기)과 맥락 층 입력의 평균 빼기를 정한다.
