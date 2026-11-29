# 꿈틀 인수인계
마지막 갱신: 2026-11-29 18:5x ET — **이번 세션: P19 손 팔 관문을 돌려 읽음 — 미리 적은 낱말로 "도구 깨짐 — 값이 안 간다"(시계 팔 한 입 차 +5.2% ± 3.4%, 6/6 양이나 못 가름). 손 무리가 사냥감 몸을 바닥내는 것이 까닭 후보. LLM 마을 0단계는 그대로 승인 대기(호출 0번 — 손 안 댐). 다음은 사용자의 승인 말이 있으면 0단계, 없으면 둘째 관문의 기준 적기(1번 ㄴ).**
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율을 만드는가 ② 철학이 나오는가 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 이 가지에 커밋하면 `git push` 뒤 `git push origin HEAD:main`, 원래 폴더(main)는 `git merge --ff-only origin/main`.** 메인 세션 모델은 Fable·높음. 사용자 11/26 16:26 "싹다 진행해 쭉" — 묻지 말고 끝까지, 서버 메모리·CPU 안 터지게. 11/27 00:41: 규범 체인과 짧은 측정은 같이 돌려도 됨.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 17:17, announcement 중계 — 원문) "지금 아티팩트 디자인 매우 마음에 들어 매우 잘했어. 그대로 작업을 진행해 주고 … 두 개의 아티팩트 둘 다 각각 맨 앞에다가 요양용(→요약용)으로 아무것도 모르는 사람도 어디까지 지금 된 거고 어떤 것까지 만들어졌는지를 쉽게 알 수 있도록 요약 한 문단을 좀 작성해줘 꼭" → 처리됨(`23d1da5` — 글은 `view.py`가 실행 폴더에서 지어 0단계 결과로 다시 만들면 상태 문장이 따라 바뀐다. **디자인은 그대로 둔다.** 0단계 결과가 나오면 같은 두 주소에 새 버전)
- (11/29 15:57, announcement 중계 — 원문) "Api 저장했고 월상환은 없으니까 너가 알아서 누계 확인해서 써. 일단 100달러가 지출상한으로 할게." → 진행 중(★ — 0단계 전 준비 ㉮~㉱ 끝. **0단계 호출은 승인 창이 거절 — "결정 대기" 첫 줄**: 상한 $18, 모든 실행 합쳐 $100은 누계 장부가 지킨다)
- (11/29 12:05, announcement 중계 — 원문은 중계문) "꿈틀 안 곁에 LLM 마을 시제품을 붙여 실측하고 보고한다 … 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다" → 진행 중(아래 ★ — 두 판 모두 돌릴 준비 끝, 비용 보고 드림 12:5x · 14:0x ET · 답 대기). 같은 때 main에 `04a69e5`(리서처 모델 Opus 5.5로 — "LLM 마을 근거 조사")가 올라와 중계와 맞는다
- (11/29 11:40) "아니면은 이거를 이렇게 처음 생명체 부터 하지 말고 … 그냥 llm을 가져와가지고 … 그냥 언나 프랑스로 쓸까?" → 답함(11:4x ET — 의견과 추천을 드림, **사용자의 다음 말을 기다림**: "결정 대기" 둘째 줄). 본문 → grep -n '인수인계 0번 11:40 줄(2026-11-29 17:2x' sessions/handoff/archive/kkumteul-history.md
- (11/29 11:30) "실험 칸 동시에 여러개 돌려도 됨. 개인 메일은 안 가려도 돼. 상주세션 tmux로 세팅해. 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 진행 중(상주 세션 tmux 끝 · 결정 일곱은 1번 순서로)
- (11/29 02:10) "[끼어든 말] 필요하면 언제든 develop 창의성 돌려도 됨. 막히거나 아니면 progress가 더디거나. 암튼 쭉 진행해줘. 난 자러간다" → 진행 중(막히거나 진척이 더디면 묻지 않고 `/develop 창의성`을 돌려도 된다는 허락. 결정이 필요한 것만 "결정 대기"에, 규칙 A는 기다림 · 00:58 말은 보관 파일)
- (11/28 18:23) "그리고 앞으로도 꿈틀 레포는 fable 높음으로 둔다. 기록해줘." → 처리됨(메모리). **메인 세션은 Fable·높음** — 교대·밤샘 체인으로 다음 세션을 띄울 때 모델·노력도를 명시한다. 상주 세션(insight·idea-lens·research) 값은 11/06 그대로(11/28 18:28 "메인만 Fable" 확정)
- (11/26 16:26) "ㅇㅋ 싹다 진행해 쭉." → 진행 중(1번)
★ **LLM 마을 시제품 — 새 최우선(사용자 11/29 12:05, announcement 중계). 다음 세션은 이것부터(아래 "지금 상태와 남은 것").** 배경: 사용자는 맨 처음부터 키우는 방식이 너무 느리다고 보고, LLM끼리 소통시켜 소통 방식·언어 규범을 스스로 만드는지 보고 싶어 한다. 최종 목표 셋에 비추어 보고, 눈으로 볼 수 있게.
   - **출발 설계(announcement가 사용자와 정한 초안)**: 기호만 쓰는 판(목표 ①) · 이음매 판(목표 ③ — **"시뮬레이션"이라는 말은 프롬프트에 절대 안 넣는다**) · 목표 ②는 기록만. 원문 → grep -n '인수인계 ★ 출발 설계 줄(2026-11-29 12:4x' sessions/handoff/archive/kkumteul-history.md
   - **지킬 것**: 장치는 설정으로 끄고 켬 · 코드는 `kkumteul/llm_village/`에 따로 · API 키·env는 커밋 안 함 · **유료 API 호출은 규칙 A — 사용자 답 없이는 한 번도 안 부른다** · "시뮬레이션"이라는 말은 프롬프트에 안 넣는다 · 결과 보고에는 판마다 잰 값과 대조의 차. 본문 → `archive/kkumteul-history.md`의 "12:5x 줄 묶음"
   - **받아 둔 재료**: insight 초안 · 리서처 선례 · SDK 설치됨. 본문 → grep -n '인수인계 ★ 받아 둔 재료 줄(2026-11-29 15:0x' sessions/handoff/archive/kkumteul-history.md
   - **지금 상태와 남은 것(18:2x ET)**: 준비 ㉮~㉱ 끝 · 시험 324. **0단계 호출은 자동 승인 창이 두 번 거절(호출 0번 · 누계 $0)** — announcement에 결재 요청 올림. **사용자가 이 세션 창에 직접 승인 말을 하기 전에는 다시 시도하지 않는다 · 다른 세션에 대신 시키지 않는다.** 승인 말이 오면 나가는 것 한 줄을 적고 정식 실행기로 Haiku 5.5 기호 판부터 → 잰 토큰 · 본판 비용 · 누계 보고 → 두 보기 아티팩트 다시. **완료 기준**: 두 판의 0단계 요약 파일 + 보고. 세부 → grep -n '인수인계 ★ 0단계 부를 때의 세부(2026-11-29 18:2x\|인수인계 ★ 상태 줄 본문(2026-11-29 18:2x' sessions/handoff/archive/kkumteul-history.md
   - **실행 뒤 채점에 덧붙일 것(insight 15:0x ET)**: 공책의 X 다루기 메모 · X 언급이 느는가 · 두 팔의 노력도는 같은 값 `low`. 본문 → 보관 파일(15:5x 줄 묶음)
   - **결과 전 고침 셋째(15:2x ET, 설계 노트 2-12)**: 태도 칸 · `H_firm` · "멈춤에 기댐". 결과 문서에 "태도 칸은 양성 대조 없음"을 적는다. 본문 → grep -n '인수인계 ★ 결과 전 고침 셋째 줄(2026-11-29 17:2x' sessions/handoff/archive/kkumteul-history.md
   - **insight 메모 — 모두 답함(16:1x · 17:1x ET)**: 설계 노트 2-13 · 2-14에 받아 둠(① · ⑤ · ⑦ 모두 코드에 옮김 — `92acc1d` · `fa2fe07`. insight에 약속한 교차 셈도 지음). "하늘 너머에서 지켜보는 이"도 지었다 · 돌린다는 말이 없으면 "지켜봄"(insight 동의), **지켜봄 칸의 원문은 목표 ② 읽기 재료로 남긴다**. 본문 → grep -n '인수인계 ★ insight 메모 줄(2026-11-29 17:2x' sessions/handoff/archive/kkumteul-history.md
   - **차례(중계 원문 그대로)**: "지금 읽는 결과는 기록까지 마치고, 그 뒤 이 일로 넘어간다. 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다." → 꿈틀 본 줄(아래 1번)은 LLM 마을이 사용자 답을 기다리는 동안에만 잇는다.
1. **사용자 11/29 11:30 지시("다 추천대로 · 작업 계속") — 남은 것을 이 순서로(묻지 않고 끝까지)**
   - ㄱ) **P38 셋째 재기 — 끝(11/29 11:4x ET, `9c80c20`)**: +5.4% ± 3.7%(1.5 sd) → "닫는다". 같은 꼴로 다시 안 잰다.
   - ㄴ) **P19 엔진 판(결정 ① — 목표 ①의 발판)**: 설계 `docs/superpowers/specs/2026-11-29-sync-prey-design.md`. ⑤ 엔진 옵션까지 끝(`4b17e81`). **⑤-2 끝(11/29 18:2x ET — 시험의 빈 곳 셋 · 설계 문서에 바뀐 넷, 때 맞춤 시험 21)**. 설계 문서의 진화 갈래 절에 남은 "들을 값 섞기"(짝 3 줄 · 갈래 판정 ㄴ · 틀어지기 쉬운 곳)는 관문의 마당 섞기 결과에 따라 고친다(조건부라 지금은 그대로). **⑥ 관문 끝(11/29 18:4x ET — 결과 절은 develop 기록 끝 "손 팔 관문 결과", status 관찰 · 해석 칸)**: 공식 낱말 **"도구 깨짐 — 값이 안 간다"**(시계 d +0.0515 ± 0.0338 · D +0.0253 ± 0.0313). 서술: 듣고 고치기 M 0.992 · d · D 갈림, 음성 대조 `listen-lag`(insight 답으로 바꾼 것, `14bc01d`)는 "지문까지 섬"(같은 비트 0.742 · 다른 비트 0.267), 박자는 곁마다 굳음(온 세계 0.58), 마당 섞기는 M 0.994로 남음. 손 팔은 한 입 ÷ 끼니 0.35~0.38 · 사냥감 몸이 모자란 스텝 14~46%. **남은 차례(기준을 먼저 적고 돌린다)**: ① **먼저** 사냥감 수가 3이 되는 스텝의 까닭(판 0 · 3, 모든 팔 같음 — 미확인. 기준은 "판정을 읽기 전에"였는데 차례가 어긋남 — 결과 절 끝에 밝힘. 수명 교대가 아니면 결과 절을 다시 읽는다) ② **둘째 관문** — 사냥감 몸이 안 바닥나는 세기(`sync_bite`를 낮추거나 손 개체 몫을 줄임)에서 같은 잣대: 세기 고르는 규칙 · 판정 · 예측을 develop 기록에 결과 전에 적은 뒤 돌린다(같은 설정으로 판만 더하지 않는다 — 기준에 없음). **insight 의견은 이미 받음**(세기는 바탕 + 시계만으로 A−B 차를 안 보고 고름 · 주 값은 끝 A 몫 − 바탕 A 몫 · 새 시작 상태 여섯) → grep -n 'insight 의견 — P19 둘째 관문' sessions/handoff/archive/kkumteul-history.md ③ 둘째 관문이 "통과" · "박자만 통과"면 진화 갈래(띄우기 전에 사용자께 한 줄 알림 · 갈래 기준 따로) — 그때 설계 문서의 "들을 값 섞기"는 귀 옮김 · 늦춤 꼴로 고친다(마당 섞기는 '들어서'를 거짓 기각할 수 있음 — 서술). 도구 쓰는 법: 코드 사본 `runs/code-14bc01d`에서 `PYTHONPATH=. <venv python> wayfinder/stage2-4/sync_gate.py run <시작 상태 여섯> --arms … --json-dir <원래 폴더>/runs/sync-gate/<이름>` → `judge <폴더>/*.json`(아홉 팔 네 칸 동시 18분). 본문 → grep -n '인수인계 1ㄴ 줄(2026-11-29 17:2x' sessions/handoff/archive/kkumteul-history.md
   - ㄴ-2) **(기록용, 지금 할 일 아님)** 본판 규범 결과의 경쟁 해석 "작은 무리의 정상" — status 해석 칸에 **아직 안 넣음**. 본문 → grep -n '인수인계 1ㄴ-2 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - ㄷ) **insight**: 관문 기준에 답 받음(15:0x ET) — 둘 반영(귀 옮김 대조의 소리 밀도 서술값 · "박자만 통과"는 다음 계단을 여는 조건으로 안 셈). 되답대로 좁은 뜻으로 고침(15:1x ET).
   - ㄹ) **버튼의 다음 계단(결정 ② — 목표 ②)**: 끼니 신호를 통째로 버리면 손해가 큰 세계 설계 → 기준 → 300만 갈래. ㄴ) 관문 뒤에. insight 메모(가짜 몫 사다리 · 둘째 단서)를 설계에 넣는다. 본문 → grep -n '인수인계 1ㄹ 줄(2026-11-29 17:2x' sessions/handoff/archive/kkumteul-history.md
   - ㅁ) **능력 사다리 눈금(결정 ⑤)**: status에 눈금 한 절. **아직 안 함.** 본문 → 보관 파일 "12:5x 줄 묶음"
   - ㅂ) 끝난 것: 상주 세션 tmux · 결정 ③ 터줏대감 놀이 줄 접음 · ⑥ P47 접음(`58cc87e`) · ⑦ 도덕 배터리·P09는 뒤로.
   - ㅅ) **실험 칸은 동시에 3~4개 돌려도 된다**(11/29 11:30) — 띄우기 전 부하 · 메모리 확인.
   - ㅇ) 그 뒤: 5바퀴의 안 잰 다섯(P41 붙박이 이웃 · P44 낯섦 감각부터, 기준 먼저). 막히거나 더디면 `/develop 창의성`(11/29 02:10 허락).
0j. **상주 세션(끝)**: tmux 창 `kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research`. **main에 남의 커밋이 끼어 `git push origin HEAD:main`이 거절되면 `git fetch` → `git merge origin/main`(rebase 말고) → 두 push를 다시**(이번 세션에도 매번 걸림 — 커밋 전에 fetch · merge부터 하면 한 번에 된다). 그들의 말은 사용자 말씀만큼 무겁게 읽되 규칙 A의 승인은 아니다. 본문 → grep -n '인수인계 0j 본문\|인수인계 0j 줄(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md
0i. **develop 5바퀴 — 끝(11/29 10:5x ET, `993febd`).** 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)은 **안 지운다**(지우기는 사용자 확인 뒤). 본문 → grep -n '인수인계 0i 본문' sessions/handoff/archive/kkumteul-history.md
0c. **P37 쾌락 버튼(목표 ②) — 끝**: 다음 계단은 1번 ㄹ). 판정 요약 · 여정 아티팩트 버전 14의 주소와 고치는 법 → grep -n '인수인계 0c 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
4. **develop 실측** — 4 쌍둥이·눈금자 **측정 끝**(develop 기록 "실측 4 결과" — 기본값 안 바꿈). 다음은 5단계(설정만 격자) — 규범 체인 뒤.
4b. **시험 돌리는 법**(메모리 상한 2G · 스레드 2 · 전체 약 4~8분, LLM 마을만은 `tests/ -k llm_village` 324개 18초 — **`tests/test_llm_village_*.py` 글롭은 원래 폴더에서 풀려 작업 폴더의 새 시험 파일이 빠진다**. 이번 세션은 LLM 마을 것만 돌렸다: 엔진 미수정) → grep -n '인수인계 4b 줄(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md
5b. 주의: 코드 사본 `runs/code-faf9852`의 `soc_chain.sh`는 옛 판.
6. 이전 계획(11/09 이전): 11/06 판 "다음 할 일" → `grep -n '2026-11-09 대청소' sessions/handoff/archive/kkumteul-history.md`.

## 결정 대기 (사용자)
- **LLM 마을 0단계가 자동 승인 창에 막힘(11/29 18:0x ET — announcement에 결재 요청 올림)**: 사용자가 메인 세션 창에 직접 승인 말("0단계 불러")을 하면 다시 시도. 그래도 막히면 사용자 터미널용 한 줄 명령을 드린다. 답이 없으면 1번 ㄴ의 ⑥을 잇는다.
- **LLM 마을의 유료 API 호출 — 0단계는 승인 · 키 저장 끝(중계 11/29 15:35 · 15:57 ET). 모든 실행 합쳐 $100이 지출 상한(우리 쪽 누계 장부로 지킨다). 본판은 0단계의 잰 토큰으로 다시 보고한 뒤 답을 받는다.** 0단계 상한 $18(기호 판 $10 + 이음매 판 $8) · Haiku 5.5와 Sonnet 5.5 · 노력도 `low`. 본문 → grep -n '인수인계 결정 대기 LLM 마을 유료 호출 본문(2026-11-29 16:1x\|인수인계 결정 대기 LLM 마을 유료 호출 본문(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md
- **(11/29 11:4x ET에 답 드림 — 사용자 다음 말 대기) 세션 이름·역할**: 사용자 "나랑 소통하는 이 세션이 구현·설계도 다 하니 … 그냥 (받아쓰기 "언나 프랑스" — announcement로 읽음)로 쓸까?" 해석❓(이 세션을 창구 겸 메인으로 쓰고 따로 둔 announcement가 필요한가). 드린 추천: 창구는 이 세션(`kkumteul`) 하나, `kkumteul-announcement`는 뒷일만(리서처 파일 올리기 · insight·research 교대). 끄고 그 일을 메인이 가져오는 것은 끄는 일이라 답을 받은 뒤에.
- (알림, 막지 않음 — 11/29 12:0x ET에 사용자께 밝힘) insight가 "실험은 사용자 확인 뒤에만"을 상기시켰다. 읽기 전용 셈 · 짧은 측정은 11/29 11:30 "추천대로 · 계속 진행"의 범위로 보고 돌린다. **진화 갈래처럼 길게 도는 것은 띄우기 전에 한 줄 알린다.** 사용자가 다르게 정하시면 그대로 따른다.
- 매-비둘기 판을 지금 구조 판과 **나란히** 띄울지(지금은 차례로). 나란히면 메모리 약 0.5GB 더. 차례 그대로가 기본.
- (알림, 막지 않음) 매-비둘기 판은 "맞은 쪽이 매면 둘 다 손실" 정의로 진행(같은 스텝 맞공격은 0.5%만 걸림).
- (디스크) 끝난 갈래 중간 체크포인트 약 19G — 11/26 안 지우기로 하심. 빠듯하면 다시 여쭘.

## 막다른 길
- 옛 줄 8개는 보관 파일로 옮김 → grep -n '보관된 막다른 길(2026-11-29 07:5x' sessions/handoff/archive/kkumteul-history.md
- "먹는 자 없이 먹이가 사라짐"을 기적으로 → 이 세계에선 자연 과정(무작위로 남·남이 먹음)이 같은 감각을 만든다. 흉내 못 내는 법칙은 개체의 에너지 보존뿐.
- 프로세스당 스레드를 늘려 빠르게 → 1·2스레드가 같고 4스레드도 1.2배뿐(11/28 실측). 동시에 여러 개가 답.
- 쾌락 버튼을 "학습 켠/끈 갈래"로 견주기 → 보상 학습이 켜진 세계(world4·main)는 학습률이 0으로 진화했고, 학습률이 남은 계통은 그 장치가 꺼진 세계다. 억지로 켜면 무리가 30% 준다(가소성 유전자가 떠돌아 있음).
- 독 끼니 몫을 뒤집힘 몫이 다른 팔끼리 견주기(P24의 majority 대 clock) → 덜 뒤집히는 세계인데 독 끼니 몫이 더 높게 나온다. 안 먹힌 독 더미가 뒤집힐 때 안전한 먹이가 되기 때문으로 본다(추정). 뒤집힘 몫이 비슷한 팔끼리만 견준다.

## 시작 때 확인
- 도는 유닛: 없음(18:4x ET — 관문 유닛 `sync-gate-a`~`d`는 끝남, 코드 사본 `runs/code-14bc01d`). `systemctl --user list-units --type=service --state=running | grep -i "c7\|conv\|button\|c4" || echo 없음`으로 확인
- 끝난 것(다시 안 한다): LLM 마을 준비 ㉮~㉱ · P19 ①~⑥ 도구 · 첫 관문(`8aa5627` — "도구 깨짐"). 이름과 커밋 → grep -n '인수인계 끝난 것 두 줄(2026-11-29 18:1x' sessions/handoff/archive/kkumteul-history.md
- `ListAgents` — 상주 세션 셋(`kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research`)이 보이는지
- 끝난 것: 0a · 0d · 0e · 0f · 0g · 0h · 1. 규범 두 판(이름과 본문 → grep -n '인수인계 끝난 것 이름(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md)
- 끝난 것: develop 5바퀴의 판정 열셋(커밋 해시 목록) → grep -n '인수인계 끝난 것 목록(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
- `git -C <레포>/.claude/worktrees/night-2026-11-26 log --oneline -3` — 이 파일 뒤 새 커밋
- `free -m | sed -n 2p; uptime` — 메모리·부하(08:23 ET에 부하 평균 21 — 새 실측을 얹기 전에 본다)

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 공개 레포 문서에 경로·다른 프로젝트 이야기를 적을 때 → grep -n '공개 레포 문서' sessions/handoff/archive/kkumteul-history.md
- 설계에 목표 비율·"몇 %"를 적을 때 → grep -n '목표 비율\|미루지 않는다' sessions/handoff/archive/kkumteul-history.md
- 장부 시험·측정 코드를 쓸 때 → grep -n '장부 시험\|뻔히 지는\|물질 수지' sessions/handoff/archive/kkumteul-history.md
- 협동·신호·감각 장치를 겨룰 때 → grep -n '협동이 필요\|입력을 0으로\|섞인 겨루기' sessions/handoff/archive/kkumteul-history.md
- 겨루기가 "양쪽 전멸"로 깨질 때 → grep -n '고정 갈래 다시 재기' wayfinder/stage2-4/results.md
- 오래 도는 실험을 시작할 때(코드 사본, memcap `--bg`) → grep -n 'runs/code-\|메모리 디스크\|승인 창이 뜰 수' sessions/handoff/archive/kkumteul-history.md
- 오래 도는 체인을 띄운 뒤·뒤 판 시각을 어림할 때 → grep -n '12.5일' sessions/handoff/archive/kkumteul-history.md
- 걸릴 시간을 사용자에게 말할 때 → grep -n '시간 어림' sessions/handoff/archive/kkumteul-history.md
- 목표·방안을 적을 때 → grep -n '수단을 목표' sessions/handoff/archive/kkumteul-history.md
- 세션을 열었는데 체인이 inactive일 때 → grep -n '재부팅부터' sessions/handoff/archive/kkumteul-history.md
- 판정 도구가 json을 stdout 리다이렉트로 받을 때 → grep -n 'stderr로' sessions/handoff/archive/kkumteul-history.md
- 새 상호작용 장치를 넣을 때·설계 때 어림한 효과 크기 → grep -n '사건 빈도\|3배 빗나' sessions/handoff/archive/kkumteul-history.md
- 마당 판정에서 "대조 칸도 같은 양"이면 → grep -n '대조 칸도 같은 양' sessions/handoff/archive/kkumteul-history.md
- 유전체 함수인 값을 유전체 거리로 통제하면 거꾸로 치우친다 → `dialect_map.py` 주석
- 체크포인트를 씨앗만 바꿔 읽는 탐침을 새로 쓸 때(먹이 자리가 옮겨진다) → grep -n '씨앗 바꿔 읽기 진단' sessions/develop/kkumteul-communication.md
- 도는 중인 결과 json을 구조만 보려고 열 때(값이 같이 보인다 — 열쇠만 찍고, 봤으면 결과 절에 밝힌다) → grep -n '밝혀 둠' sessions/develop/kkumteul-communication.md
- 합성 자료로 시험 문턱을 정할 때(씨앗 하나로 어림하지 말고 씨앗 여러 개로 여유를 본다) → `tests/test_phase_sync.py` 끝의 두 시험
- 문서의 시각·낱말을 한꺼번에 치환할 때 → grep -n '한꺼번에 바꿀 때는 보관 파일을' sessions/handoff/archive/kkumteul-history.md
- 메모리·CLAUDE.md로 올린 것: 최종 목표 셋(CLAUDE.md·메모리 `kkumteul-three-final-goals`), numba prange·rng 용도 번호·에너지 장부·커밋하면 push(CLAUDE.md), `kkumteul-session-model-and-tools`·`phone-notify-script`·`background-sessions-work-on-a-branch`(메모리)
