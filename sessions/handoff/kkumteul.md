# 꿈틀 인수인계
마지막 갱신: 2026-11-29 12:4x ET · 낮 — **이번 세션(12:24~12:4x): LLM 마을 시제품 ① 설계 노트 첫째 판(`bab53c1`) + 결과 전 고침 1-8절(바퀴 수 60 · insight 검토 다섯 반영) ② 기호 판 엔진 첫 묶음(TDD, 시험 12개) — 실제 모델 호출 0번, 사용자께 비용 보고는 아직 안 함. 도는 유닛 없음. 다음은 아래 ★의 "남은 것" ㉠부터.**
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율을 만드는가 ② 철학이 나오는가 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 이 가지에 커밋하면 `git push` 뒤 `git push origin HEAD:main`, 원래 폴더(main)는 `git merge --ff-only origin/main`.** 메인 세션 모델은 Fable·높음. 사용자 11/26 16:26 "싹다 진행해 쭉" — 묻지 말고 끝까지, 서버 메모리·CPU 안 터지게. 11/27 00:41: 규범 체인과 짧은 측정은 같이 돌려도 됨.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 12:05, announcement 중계 — 원문은 중계문) "꿈틀 안 곁에 LLM 마을 시제품을 붙여 실측하고 보고한다 … 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다" → 진행 중(아래 ★ — 설계 노트와 엔진 첫 묶음까지, 비용 보고 전). 같은 때 main에 `04a69e5`(리서처 모델 Opus 5.5로 — "LLM 마을 근거 조사")가 올라와 중계와 맞는다
- (11/29 11:40) "아니면은 이거를 이렇게 처음 생명체 부터 하지 말고 맨 처음부터 이렇게 설계 하지 말고 그냥 llm을 가져와가지고 아무런 목적도 쓰지 말고 처음부터 학습을 하게 해가지고 거기에서 만들어진는지를 보는 게 더 빠르고 재미 있으려나 어떻게 생각해? 왜냐면은 물론 이게 AI가 그냥 통계적 모델을 뿐이다 라고는 이야기를 하긴 하지만 그런 애도 뭔가 자아가 만들어질 수 있는가를 보는 거에 있어서 어떻게 재밌지 않을까 라는 생각이 드네. 근데 이 꿈틀 레 포지토리에서는 사실 나랑 소통하는 이 announcement 세션이 메인 구현과 설계작업도 다 하니까 약간 그냥 소통이라기 보다는 좀 더 메인이라고 하는 게 더 많을 거 같기도 하고 그냥 언나 프랑스로 쓸까?" → 답함(11:4x ET — 의견과 추천을 드림, **사용자의 다음 말을 기다림**: "결정 대기" 맨 위 두 줄. 답이 오기 전에는 1번을 그대로 이어 간다)
- (11/29 11:30) "실험 칸 동시에 여러개 돌려도 됨. 개인 메일은 안 가려도 돼. 상주세션 tmux로 세팅해. 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 진행 중(상주 세션 tmux 끝 · 결정 일곱은 1번 순서로)
- (11/29 02:10) "[끼어든 말] 필요하면 언제든 develop 창의성 돌려도 됨. 막히거나 아니면 progress가 더디거나. 암튼 쭉 진행해줘. 난 자러간다" → 진행 중(막히거나 진척이 더디면 묻지 않고 `/develop 창의성`을 돌려도 된다는 허락. 결정이 필요한 것만 "결정 대기"에, 규칙 A는 기다림)
- (11/29 00:58) "[끼어든 말] 그리고 이제 잘테니깐 쭉 진행해줘 그냥" → 진행 중(결정이 필요한 것만 "결정 대기"에 모으고 나머지는 끝까지, 규칙 A는 기다림)
- (11/28 18:23) "그리고 앞으로도 꿈틀 레포는 fable 높음으로 둔다. 기록해줘." → 처리됨(메모리). **메인 세션은 Fable·높음** — 교대·밤샘 체인으로 다음 세션을 띄울 때 모델·노력도를 명시한다. 상주 세션(insight·idea-lens·research) 값은 11/06 그대로(11/28 18:28 "메인만 Fable" 확정)
- (11/26 16:26) "ㅇㅋ 싹다 진행해 쭉." → 진행 중(1번)
★ **LLM 마을 시제품 — 새 최우선(사용자 11/29 12:05, announcement 중계). 다음 세션은 이것부터(아래 "지금 상태와 남은 것").** 배경: 사용자는 맨 처음부터 키우는 방식이 너무 느리다고 보고, LLM끼리 소통시켜 소통 방식·언어 규범을 스스로 만드는지 보고 싶어 한다. 최종 목표 셋에 비추어 보고, 눈으로 볼 수 있게.
   - **출발 설계(announcement가 사용자와 정한 초안 — insight 설계 초안이 오면 맞춰 고쳐도 됨)**: 1) **기호만 쓰는 판(목표 ①)** — 사람 말 금지, 처음 보는 기호만으로 짝 맞추기·이름 맞히기 같은 협동 과제. 무리 안에 관습이 생기는지 · 기호의 뜻이 굳는지를 잰다. 대조는 기호를 섞은 판 · 혼자 하는 판(꿈틀식). 2) **이음매 판(목표 ③)** — 세계에 이음매(같은 장면이 되풀이 · 물리가 어긋남)를 숨긴 판과 안 숨긴 판을 나란히. "만들어진 곳 같다"는 말이 이음매 판에서만 더 나오는지. **"시뮬레이션"이라는 말은 프롬프트에 절대 넣지 않는다.** 3) 목표 ②(철학)는 오염 판정이 어려워 기록만.
   - **지킬 것**: 장치는 설정으로 끄고 켬 · 코드는 따로(`kkumteul/llm_village/`) · API 키·env는 절대 커밋 안 함(`.gitignore`에 관련 줄이 아직 없다 — 먼저 넣는다) · **유료 API 호출은 규칙 A: 돌리기 전에 모델 · 호출 수 · 예상 비용 · 밖으로 나가는 내용(합성 세계 텍스트뿐, 레포 코드 안 보냄)을 사용자께 보고하고 답을 기다린다**(announcement는 Haiku급으로 작게 시작을 추천) · 보기는 마을 지도와 주고받은 기호를 보여 주는 웹 페이지(아티팩트 가능) · 결과 보고에는 판마다 잰 값과 대조의 차.
   - **받아 둔 재료**: insight의 설계 초안 · 고침 · 덧붙임 · "제3자 항의" 지표 후보 · 측정 보탬은 `docs/superpowers/specs/2026-11-29-llm-village-insight-draft.md` 한 파일에 있다(설계 노트를 쓰기 전에 끝까지 읽는다 — 마을 크기가 6~8마리와 24마리로 갈려 있어 하나로 정하고 호출 수·비용을 다시 셈한다) · 리서처 선례 `docs/research/raw/llm-village-precedents.md`(첫 실험은 누출 대조를 넣은 이름 맞히기 재현이 맞다) 외 `docs/research/raw/`의 새 파일 셋 · 환경: API 키 환경변수 없음 · venv에 `anthropic` SDK 없음 · Haiku 5.5 입력 $0.10 · 출력 $0.50 /백만 토큰 · 최신 모델은 `temperature`를 못 바꾼다 · 코드를 쓰기 전에 `claude-api` 스킬을 다시 읽는다. 요약 본문 → grep -n '인수인계 ★ 재료 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - **지금 상태와 남은 것(12:4x ET)**: **끝난 것** — 설계 노트 `docs/superpowers/specs/2026-11-29-llm-village-design.md`(1절 기호 판: 듣고 맞추는 놀이 · 대상 4 · 기호 8 · 마을 8마리 × 60바퀴 · 기억 12 · main 6마을 + 섞은 판 2 + 혼자 하는 판 · 판정 (가1) 5/6 마을이 끝 10바퀴 ≥ 0.50 — 0.80은 서술값 (나) (가1)을 넘은 마을만으로 제 마을 − 남의 마을 통함 ≥ 0.30 · 예측 · 1-8 결과 전 고침 / 2절 이음매 판은 밑그림뿐, 판정 기준 없음) · `.gitignore`에 env·키 줄 · `kkumteul/llm_village/`의 `config` · `symbols` · `backend`(Request/Reply) · `prompts`(금지 낱말 · 보상 수치 없음) · `fake`(LearnerFake · RandomFake) · `game.play_village` · `metrics`(바퀴별 · 끝 성공률) · 시험 `tests/test_llm_village_game.py` 8개(돌리는 법: `<레포>/.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_llm_village_game.py`, 0.3초). **가짜 학습기 눈금(잰 값)**: 끝 10바퀴 ≥ 0.80인 마을이 30바퀴 3/12(평균 0.69) · 60바퀴 7/12(평균 0.84), 기억 길이는 영향 없음 → 기본 바퀴 수를 60으로 고침. (가) 문턱은 insight 셈(단순 학습기로는 5/6 ≥ 0.80의 확률 약 0.20)에 따라 결과 전에 (가1) 0.50으로 고침(1-8절). **남은 것(이 순서, TDD — 시험 먼저 쓰고 실패 확인)**: ㉠ 탐침 `probe.py`(얼린 기억으로 낼 사전 · 들을 사전 / 혼자 하는 판 `prior` / 닮은 것 물음 — 모든 팔에 · nonce는 물음마다 다르게) ㉡ 지표와 판정 함수(마을 안 합의 · 통함 행렬 전체와 "쓰이는 기호만" · C · C_prior · 수렴 바퀴 수 · 도구 확인 셋 → 판정 표). 가짜 셋으로 도구가 가르는지 본다: LearnerFake 여섯 마을 = (나) 통과 / 사전대로만 답하는 PriorFake(아직 없음 — 대상 i → 기호 i, 기억 무시) = "메아리" / RandomFake와 섞은 판 = 우연 ㉢ 실행기 `run.py`(0단계 · 본판 · 마을 하나 = 파일 하나 `runs/llm_village/<이름>/` · 끝난 마을은 건너뜀 · 호출 수와 금액 상한 · 같은 씨앗의 가짜 학습기 마을을 나란히) ㉣ 실제 백엔드 `anthropic_backend.py`(`client.messages.create` · 고르기는 `output_config.format`의 json_schema enum · `thinking={"type":"adaptive","display":"summarized"}` · `output_config.effort` 명시 · `stop_reason`이 refusal · max_tokens면 무효 · usage 기록 · 가짜 client를 넣어 요청 꼴을 시험 — 쓰기 전에 `claude-api` 스킬의 `python/claude-api/README.md`와 `tool-use.md` 구조화 출력 절을 읽는다) ㉤ 가짜 백엔드 마른 실행으로 호출 수 · 글자 수 확인 → **사용자께 비용 보고, 답 대기** ㉥ 기다리는 동안 보기 페이지(가짜 자료에는 "가짜 모델 — 시연용" 딱지, 실측 뒤 같은 주소로 갈아 끼움) · 이음매 판(**insight 추천 받음 12:39 ET — `docs/superpowers/specs/2026-11-29-llm-village-insight-draft.md` 끝 절, 설계 노트 2절에는 아직 반영 안 함**: 법칙 이음매를 세계 안 원인 꼴 / 바깥 계수기 꼴로 갈라 팔 넷 · 생활 꼴로 바꾸기 · 메타 질문은 끝에 한 번 · 일곱 칸 채점. 반영하고 판정 기준 · 예측을 돌리기 전에 적는다). **모델 관문(같은 절 4번)**: Haiku 단독의 "안 생김"은 판정하지 않는다고 설계 노트에 미리 적고, 비용 보고에 Haiku 팔과 Sonnet급 팔을 나란히 올린다.
   - **비용 보고에 넣을 것(확인된 사실)**: 깨끗한 길은 API 키 하나뿐 — `claude -p`(구독)는 `--bare`가 API 키 전용이라, 구독으로 돌리면 전역 지침 · 훅이 실험 개체에게 섞인다(`claude --help`로 확인, 호출은 안 함) · 키는 사용자가 발급해 환경변수로만(wizard 스킬로 안내) · venv에 `anthropic` 설치가 필요(한 줄 알림) · 기호 판 약 4,660호출(0단계 772) · 호출당 입력 1.0~1.5천 · 출력 50~400 토큰 어림(속생각은 출력으로 과금) → Haiku 5.5($0.10 · $0.50) 약 $1~2 · Sonnet 5.5($2 · $10) 약 20배 · Opus 5.5($4 · $20) 약 40배 · 이음매 판은 약 1,100호출 더 · 키에 지출 상한 $5를 걸면 두 판과 재실행이 그 안 · 밖으로 나가는 것은 지시문과 합성 놀이 기록(도형 · 기호 · 맞음/틀림)뿐 · 싼 모델에서 안 서면 "모델이 약해서"가 대안 설명이 되므로 모델 선택지를 같이 올린다. 리서처 판정 색인 `docs/research/raw/llm-village-index.md`(announcement 12:33 중계 — 끝의 공통 다섯 줄은 1-8절에 견줘 둠).
   - **차례(중계 원문 그대로)**: "지금 읽는 결과는 기록까지 마치고, 그 뒤 이 일로 넘어간다. 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다." → 꿈틀 본 줄(아래 1번)은 LLM 마을이 사용자 답을 기다리는 동안에만 잇는다. (앞 세션은 지시가 온 뒤에 10분짜리 0단계 덧셈을 돌려 두고 넘겼다 — 차례와 어긋난 것, 사용자께 밝힘.)
1. **사용자 11/29 11:30 지시("다 추천대로 · 작업 계속") — 남은 것을 이 순서로(묻지 않고 끝까지)**
   - ㄱ) **P38 셋째 재기 — 끝(11/29 11:4x ET, `9c80c20`)**: 먹이 아는 쪽의 가기만 하는 쪽 대비 처음 개체 섭취 +5.4% ± 3.7%(1.5 sd) → 미리 적은 잣대로 "닫는다". develop 기록 "P38 셋째 재기 결과" · status 관찰·해석·기각 칸에 적음. 같은 꼴로 다시 안 잰다.
   - ㄴ) **P19 엔진 판(결정 ① — 목표 ①의 발판)**: 설계 초안 첫째 판 `docs/superpowers/specs/2026-11-29-sync-prey-design.md`. 0단계 셈과 덧셈 끝(develop 기록 끝의 세 절 · status). 지금 아는 것: 같은 스텝 겹침은 서 있으나 듣기 몫은 0 · `sync_min` 2 버림 · 12.5% 손 팔 버림(상한은 무리 전체를 시계에 맞춘 세계끼리, 21%) · 곧은 꼴 lin(값 = 같이 울린 남의 몫)이 문턱 꼴보다 열 배 낫지만 실제 걸음(울림 두 배)의 이득은 약 0.07%로 떠돌기 눈금과 같다. **둘째 판의 핵심 물음(insight 12:22 ET): "선택이 이 평평한 첫 구간을 어떻게 넘나" — 답을 적거나 "넘는 길 없음, 상한 팔로 도달 가능성부터 따로 본다"를 적는다(insight가 이 물음 하나로 발산을 돌려 줄 수 있다 — 급하지 않음).** 판정 대조는 "횟수는 같고 박자만 흩은 팔", 기준은 박자 몫, 조임 일정은 미리 고정. 차례: ② 둘째 판 → ③ 독립 검토(새 서브에이전트 opus) + insight 한 바퀴 → ④ 손 팔 관문의 기준·예측 → ⑤ 엔진 옵션 TDD(기본 꺼짐 · 꺼지면 상태 해시 같음 · 에너지 장부 시험 · 새 난수 없음) → ⑥ 관문 → 서면 진화 갈래(길게 도는 것은 띄우기 전에 한 줄 알림). 임시 숫자 · insight 추천 · 남은 확인의 본문 → grep -n '인수인계 1ㄴ 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - ㄴ-2) **(기록용, 지금 할 일 아님 — insight 12:21 ET)** 본판 규범 결과의 경쟁 해석 "작은 무리의 정상"(Marlowe 2008) — status 해석 칸에 한 줄 둘 만함, **아직 안 넣음**. 본문 → grep -n '인수인계 1ㄴ-2 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - ㄷ) **insight에 알릴 것**: 0단계 결과 한 줄은 보냄(12:0x ET) · insight의 수치 점검 셋은 받음(위 ㄴ). 둘째 판을 올리면 한 줄 — insight가 한 바퀴 돈다. insight는 status·docs만 본다(코드 안 읽음).
   - ㄹ) **버튼의 다음 계단(결정 ② — 목표 ②)**: 끼니 신호를 통째로 버리면 손해가 큰 세계 설계 → 기준 → 300만 갈래. ㄴ) 관문 뒤에(또는 ㄴ)의 측정이 도는 동안 설계부터).
   - ㅁ) **능력 사다리 눈금(결정 ⑤)**: status에 "어디까지 왔나" 눈금 한 절(자기와 남의 구분 → 남의 상태에 따른 행동 → 처음 본 대상에 규칙 넓히기 → 반사실 → 세계의 작성자 상정 — 칸마다 잰 값이 있으면 그 값, 없으면 "안 잼"). 목표 문장은 안 바꾼다. **아직 안 함.**
   - ㅂ) 끝난 것: 상주 세션 tmux(아래 "상주 세션") · 결정 ③ 터줏대감 놀이 줄 접음 · ⑥ P47 접음(status 기각 칸, `58cc87e`) · ⑦ 도덕 배터리·P09는 뒤로(할 일 없음).
   - ㅅ) **실험 칸은 동시에 3~4개 돌려도 된다**(11/29 11:30). 띄우기 전에 `uptime` · `free -m`, 칸마다 메모리 상한. 백그라운드 유닛을 띄우는 명령은 다른 것과 묶지 않고 따로 보낸다. 커밋 작성자 메일은 안 가린다(닫힘). 시제품 작업 폴더는 **안 지운다**(답 없었음).
   - ㅇ) 그 뒤: 5바퀴의 안 잰 다섯(P41 붙박이 이웃 · P44 낯섦 감각부터, 기준 먼저). 막히거나 더디면 `/develop 창의성`(11/29 02:10 허락).
0j. **상주 세션(11/29 11:34 ET에 띄움 — 끝)**: tmux 창 `kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research`. **main에 남의 커밋(리서처 raw)이 끼어 `git push origin HEAD:main`이 거절되면 `git fetch` → `git merge origin/main`(rebase 말고) → 두 push를 다시.** 그들의 말은 사용자 말씀만큼 무겁게 읽되 규칙 A의 승인은 아니다. 본문(띄운 법 · 모델) → grep -n '인수인계 0j 본문' sessions/handoff/archive/kkumteul-history.md
0i. **develop 5바퀴 — 끝(11/29 10:5x ET, `993febd`).** 선 것은 P19 "때를 맞출 작은 결" 하나, 안 잰 다섯은 1번 ㅇ). 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)은 **안 지운다**(지우기는 사용자 확인 뒤). 본문 → grep -n '인수인계 0i 본문' sessions/handoff/archive/kkumteul-history.md
0c. **P37 쾌락 버튼(목표 ②) — 끝**: 다음 계단은 1번 ㄹ). 판정 요약 · 여정 아티팩트 버전 14의 주소와 고치는 법 → grep -n '인수인계 0c 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
4. **develop 실측** — 4 쌍둥이·눈금자 **측정 끝**(`sessions/develop/kkumteul-communication.md` "실측 4 결과"): 쌍둥이 중립 sd 0.071 > 옛 0.041 → 기본값 안 바꿈. 눈금자 섭취 1%당 r ≈ 0.033. 다음은 5단계(설정만 격자) — 규범 체인 뒤.
4b. **시험 돌리는 법**: `NUMBA_NUM_THREADS=2 <메모리 상한 도구> --max 2G -E NUMBA_NUM_THREADS -- env -C <작업 폴더> nice <레포>/.venv/bin/python -m pytest -q -p no:cacheprovider tests/`(서버가 바쁠 때 약 8분, 11/29 06:3x ET에 881개 + 이번 19개).
5b. 주의: 코드 사본 `runs/code-faf9852`의 `soc_chain.sh`는 옛 판(같은 기록 폴더로 DRY하면 로그를 자름).
6. 이전 계획(11/09 이전): 11/06 판 "다음 할 일" → `grep -n '2026-11-09 대청소' sessions/handoff/archive/kkumteul-history.md`.
7. 11/06 판 "먼저 할 것"(다시 보기 새 파일 올리기, `runs/replay-two.html` 14MB) — 상태 미확인.

## 결정 대기 (사용자)
- **LLM 마을의 유료 API 호출 승인**(아직 안 여쭘 — 설계·가짜 백엔드 시험 뒤 모델 · 호출 수 · 예상 비용 · 나가는 내용을 보고하고 답을 기다린다). LLM 갈래 자체는 사용자가 12:05에 "한다"로 정함(위 ★).
- **(11/29 11:4x ET에 답 드림 — 사용자 다음 말 대기) 세션 이름·역할**: 사용자 "나랑 소통하는 이 세션이 구현·설계도 다 하니 … 그냥 (받아쓰기 "언나 프랑스" — announcement로 읽음)로 쓸까?" 해석❓(이 세션을 창구 겸 메인으로 쓰고 따로 둔 announcement가 필요한가). 드린 추천: 창구는 이 세션(`kkumteul`) 하나, `kkumteul-announcement`는 뒷일만(리서처 파일 올리기 · insight·research 교대). 끄고 그 일을 메인이 가져오는 것은 끄는 일이라 답을 받은 뒤에.
- (알림, 막지 않음 — 11/29 12:0x ET에 사용자께 밝힘) insight가 "실험은 사용자 확인 뒤에만"을 상기시켰다. 0단계(읽기 전용 셈, 10분)는 11/29 11:30 "추천대로 · 계속 진행"의 범위로 보고 돌렸다. 손 팔 관문 같은 짧은 측정은 같은 범위로 보되, **진화 갈래처럼 길게 도는 것은 띄우기 전에 한 줄 알린다.** 사용자가 다르게 정하시면 그대로 따른다.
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
- 도는 유닛: 없음(12:1x ET — `c7-sync0b` 끝). `systemctl --user list-units --type=service --state=running | grep -i "c7\|conv\|button\|c4" || echo 없음`으로 확인
- 끝난 것: 0단계 덧셈과 그 2축 검토(12:2x ET) — 규칙 축 지적 3 반영(status 관찰·기각 칸 줄 · 도구 머리말) · 명세 축 지적 6 가운데 5 반영(결과 절 끝 "바로잡음") · 1 기각. 다시 안 한다.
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
- 메모리·CLAUDE.md로 올린 것: 최종 목표 셋(CLAUDE.md·메모리 `kkumteul-three-final-goals`), numba prange·rng 용도 번호·에너지 장부·커밋하면 push(CLAUDE.md), `kkumteul-session-model-and-tools`·`phone-notify-script`·`background-sessions-work-on-a-branch`(메모리)
