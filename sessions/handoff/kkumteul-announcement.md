# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 16:15 ET · 아홉째 세션(14:14~16:15): LLM 마을 일곱 판 중계 · 사용자가 성과·돈을 문제 삼아 LLM 판 정지·틀 다시 잡기 · "목표 셋은 순서대로" 정정(CLAUDE.md 006a269) · insight 7→8→9번 교대 · 여정 아티팩트 Version 23
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일이라 묻지 않고 한다(11/29 23:22).** **11/30 11:03부터 사용자는 꿈틀에서 이 역할하고만 소통한다.** **11/30 11:24부터 "결과 먼저"(검토 폐지 · 판정 느슨).** **11/30 16:03부터 목표 셋은 순서대로: ①이 서야 ②·③. ②·③이 0인 것을 실패로 세지 않고 ②·③ 판은 ①이 설 때까지 안 돌린다. ①의 증거는 말로 된 규칙·법·벌 — 관습·신호 맞추기는 "누구든지 할 수 있는 것"(사용자).** 보고도 "①이 어디까지 섰나"로 전한다. 공개 레포라 로컬 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 15:53) "엥 벌써 100달러 가까이 썼다고?" → 장부 조회로 $82.32 확인해 답함
- (11/30 15:53) "[끼어든 말] 아니 이거 어떻게 해야하지 그러면 지금 딱히 이렇다 할 성과가 아직까지 아무것도 없는 것 아니야?" → 목표별 정직한 표 + 세 갈래 여쭘, 망대 판 호출 보류시킴
- (11/30 16:00) "<!-- reply 1 --> ⏎ > LLM 마을 판을 멈추고 방향부터 다시 잡는다(추천) ⏎ ㅇㅇ 그렇게 해. 그리고 본판에 집중을 그냥 하는게 나으려나? 내가 llm에게 원하는 그런게 아예 안나오는 듯한 느낌이네. 신호 이딴건 그냥 누구든지 할 수 있는건데 ⏎ 후보 할만한거 진행해" → kkumteul에 전달, /develop creative thinking으로 새 틀 안 받음(1번)
- (11/30 16:03) "그리고 세계 가설이 무조건 지금 바로 나와야 한다는 말은 아니었는데? 핵심은 목적 1, 2, 3이 순서대로 진행이 되는가를 순서대로 하면 된다는 말이었는데. 아직 서로의 규칙도 모르는데 철학이며 시뮬레이션 인지며 그런걸 할 리가 없잖아." → 처리됨(CLAUDE.md 006a269 · 메모리 · kkumteul·insight에 전달)
1. **결재 대기 중계(가장 먼저)**: 16:14에 사용자께 올린 "목표 ① 새 틀 안 A/B/C" 답이 오면 kkumteul에 그대로 전한다(아래 결정 대기). kkumteul은 답 전까지 유료 호출 0, 안 A 코드 고치기(무료)만 함. 기록: kkumteul 작업 가지의 `sessions/develop/llm-village-law.md`.
2. **보고 중계**: 쉬운 말로(무엇을 봤나, 결과, 뜻(추정), 다음, 값). 기다리는 것:
   - kkumteul: 16:14 교대함. 새 세션이 안 A 코드 고치기 → 결재 답 기다림
   - engine: 차례 13 "노획물 털이"(씨앗 a 15:40 · b 16:30쯤) 정식 보고 아직 안 옴. 다음 차례 14 섞인 마당(p 0·0.2·0.5·1). insight 9번이 "표시된 자 골라 치기가 안 서는 원인 셋 진단 먼저 → 고발 표시" 권함
   - insight 9번: 16:05 목표 ① 추천 둘(어기는 주민+저녁 대화 · ① 틀 묶음 $4) 보냄
3. **여정 아티팩트 갱신**(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H · Version 23): 큰 결과 때. Version 23 이후의 장부 판·선포하는 안내 글·돌판·사로스 결과와 "순서대로" 정정, 15:53 방향 전환은 아직 안 넣음. 방법: Artifact read → 저장 파일에서 `grep -n`으로 자리 찾고 필요한 줄만 `sed -n` → 스크래치 복사 + python 바꾸기(`assert count==1`, **11장 "다음 순서" 목록은 10장에도 같은 aria-label이 있으니 rindex**) → publish(처음엔 "안 봤다"로 거절되며 diff가 옴 → 내 변경뿐이면 같은 파일 두 번 더 publish).
4. **낮 지킴이**: 시작하면 `CronList`(7,27,47분 "[announcement 지킴이]", /clear 뒤에도 남음). 없을 때만 CronCreate. 빈 입력창이면 SendMessage, 승인 창이면 사용자께.
5. **리서처 파일 커밋**: `git -C .claude/worktrees/research`로 그 파일만 add → 비밀 grep → commit → fetch → rebase origin/main → push HEAD:main.
6. **상주 세션 교대**: 요청 오면 → 화면이 쉬는지 확인(일하는 중이면 SendMessage `notify_when_idle`로 기다림) → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-insight <레포> claude-opus-5-5 medium insight`(리서처는 `kkumteul-research … high researcher`) → ListAgents 새 ref → 할 일 SendMessage → 인수 확인. 오늘 두 번 이렇게 함.
7. **원래 폴더(main 체크아웃) 맞추기**: 로컬에만 있는 인수인계 커밋이 27개쯤. 미커밋 `CLAUDE.md`·`.claude/agents/insight.md`·`sessions/handoff/kkumteul-engine.md`(남의 것)를 원격판과 견주고 `git reset --keep origin/main`. 그전까지 이 역할의 커밋은 임시 작업 폴더 길(`git worktree add --detach <스크래치>/pw origin/main` → 고침 → commit → `push HEAD:main` → `worktree remove`).
8. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을, `.claude/worktrees/night-2026-11-26`) · `kkumteul-engine`(Fable·high, `.claude/worktrees/engine`, RC 켜짐) · insight 9번(opus·medium) · 리서처 21번 · 이 역할. LLM 마을 누계 $82.32 / $100(`python -m kkumteul.llm_village.spend`로 조회, 장부는 레포 밖 사용자 설정 폴더).

## 결정 대기 (사용자)
- (16:14 올림 · 답 없음) **LLM 마을 목표 ① 새 틀**: "A만"(같이 쓰는 밭 고쳐 다시 — 벌 동사가 실제로 서게 · 같은 날 말 한 번 더 · 벌 받으면 덜 땀 · 대조 넉넉한 밭 · 약 $3, kkumteul·이 역할 추천) / "A+B"(+ 열매는 서로에게서만 · 합 약 $5) / "안 함"(LLM 멈추고 엔진 집중). 근거: 오늘 낮 같이 쓰는 밭에서 모델 다섯 모두 욕심쟁이에게만 벌 동사를 골랐으나 셈이 막아 1번만 섬.
- (13:00 · 답 없음) 엔진 세션 RC 켜진 채 — 그대로 둘지, 다음 교대 때 끈 채로.
- (12:5x · 급하지 않음) 반응 판 화면에 실제 판 덮어쓸지.

## 막다른 길
- 허용 규칙 `Bash(*python -m kkumteul.llm_village.*)`는 자동 모드가 무시(추정) → `scripts/llm-call`.
- 이 역할이 settings를 직접 쓰면 분류기가 거절 → 사용자 한 줄 명령.
- 남의 미커밋이 있는 main 폴더에서 `rebase --autostash` → 충돌. 임시 작업 폴더 길로.
- 떠 있는 창의 RC 끄려고 키 입력 대신 넣기 = 사칭.
- 여정 아티팩트를 통째로 읽으면 토큰 한도 → grep으로 자리 찾기.
- LLM 마을 11/30 닫힌 줄: 목표 ③ 전부(되감기 · 사라짐 · 새는 공책 · 마을 밖 이름 · 선포하는 안내 글 · 사로스 일지 · 물려받은 공책 — 어차피 ①이 서기 전엔 안 돌림) · 벌·감사(미끼+뽑기 · 장부) · 돌판(일기장이 됨). 공통 원인 추정: 하루 일이 빛 고르기 하나 · 말이 하루 늦은 한마디 · 잃을 것 없음 · 같은 모델 넷(질문 2/20,850문장).

## 시작 때 확인
- `for s in kkumteul kkumteul-engine kkumteul-insight kkumteul-research; do tmux capture-pane -p -t =$s: | grep -v '^\s*$' | tail -4; done` — 일하는 중인지
- `git -C .claude/worktrees/research status --short` — 안 올린 리서치 파일
- 끝난 것: CLAUDE.md "목표 셋은 순서대로" 006a269 · 여정 아티팩트 Version 23(15:0x) · insight 9번 교대(15:36)

## 교훈 (상황 → 찾을 곳)
- 사용자가 "이미 했는데 왜 또" → 설정 파일·세션 기록부터 도구로
- 결재·승인 상태를 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 교대가 자동 승인에 막힘 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 세션 이름·받는 곳이 바뀜 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 공개 레포 글의 호칭 → grep -n '호칭 훅' archive/kkumteul-announcement-history.md
- 지킴이에서 빈 입력창 → "N shells"면 기다리는 중이니 깨우지 않음
- 결과를 사용자께 전할 때 → 목표 순서(①→②→③)로 읽는다. 뒤 목표가 0인 것을 "실패"로 쌓아 전하면 사용자가 "성과 없음"으로 받는다(11/30 16:03 지적)
- 돈이 한도에 가까워질 때 → 판 하나씩 전할 때마다 누계·남은 판 수를 같이 적고, 70%쯤에서 미리 여쭌다
