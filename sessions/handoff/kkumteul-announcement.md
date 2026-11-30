# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 02:2x ET · 메인 둘로 나눔(kkumteul=LLM 마을 · kkumteul-engine=엔진 판) · 구독 길 접음(오염 610토큰) · API 절약안 승인 · 사용자 02:13 취침 · 밤 지킴이 · research·insight 교대
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일 — 묻지 않고 한다(사용자 11/29 23:22).** 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 02:11) "<!-- reply 1 --> ⏎ > 메인이 바로 적용할 절약안 ⏎ ㅇㅇ 그렇게 해" → 처리됨(메인에 중계: Haiku 먼저 · 한 번 묻는 판은 Message Batches · 호출 수 미리 셈)
- (11/30 02:12) "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 처리됨(세션 넷에 중계) · **아침에 밤사이 보고를 모아 브리핑할 것**
- (11/30 02:12) "[끼어든 말] 왜 사용자라고 하냐 github 공개로 뜨는 부분에만 사용자라고 하면 되는디. 뭐 딱히 상관은 없기는 한데" → 처리됨(SendMessage엔 대화 호칭, 공개 레포 글엔 '사용자' — 메모리 `honorific-in-session-messages`)
- (11/30 02:13) "안끊기는게 중요하다. 뭐 30분만에 멈췄습니다 이런거 안돼" → 아직(1번 — 계속 지킬 것)
- (11/30 02:13) "이제 진짜 자러 갈게" → 처리됨
- 그 앞(01:38~02:11): 구독 전환 시험 → CLI로 오염 약 610토큰을 못 걷어내 접음(설계 노트 13절, "오염 안되게 가능하면 그때부터 구독") · 키 유출 알림 = 키 검사 훅이 시험 속 가짜 키 문자열 쓰기를 막은 경보(유출 아님) · "본판 메인을 하는 애(fable)을 따로" → `kkumteul-engine` 띄움 · "crew 수도 원하면 더 늘리고" → 지금은 안 늘림(engine이 손 모자라다고 하면 그때) · Fable 노력도 높음 유지("뭐 암튼 ㅇㅋ") · "develop problem solving이나 creative thinking은 언제든" → 메인 둘에 중계(B·C 세 줄은 지킴)
1. **밤 지킴이 — 시작하자마자 다시 건다.** CronCreate(세션 한정)로 20분마다(7·27·47분) `tmux capture-pane`으로 메인 둘(`kkumteul`, `kkumteul-engine`) 화면을 보고, 빈 입력창으로 멈춰 있으면 SendMessage로 "인수인계 다음 할 일을 이어 가라(막히면 /develop 창의성·문제해결 가능)". 승인 창에 막힌 것은 결정 대기에 적어 아침 보고. 리서치 작업 폴더에 안 올린 파일이 있으면 4번 절차로 커밋. 모두 일하는 중이면 조용히 끝. 사용자가 "일어났다"고 할 때까지.
2. **LLM 마을(사용자 최우선, 메인 `kkumteul`)** — API로 계속, 절약안대로. 누계 $31.23 / $100(02:2x, 돈의 85%가 Sonnet). 메인이 실행마다 `--max-usd`를 걸고 판단해 부른 뒤 보고(사용자 11/29 23:26 "누계만 100달러 설정하고 알아서"). 번짐 0단계는 도구 확인 줄에서 멈춤("까닭을 안 묻는다"는 아직 증명 아님) → 고친 재시험(Haiku만) · 배역 칸 채점 · 제3자 항의 탐침(12절, Haiku 먼저 + 묶음) 순. 보고가 오면 쉽게 정리하고 보기 아티팩트(기호 판 Ur8Ht3XYSERbTWaPN5DfJb · 이음매 판 SzH5rZWVJoemGd8pFzt5kK)를 `Artifact open`.
3. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을만, 작업 폴더 `.claude/worktrees/night-2026-11-26`) · 메인 `kkumteul-engine`(Fable·high, 진화 시뮬레이션만, 작업 폴더 `.claude/worktrees/engine`, 인수인계 `sessions/handoff/kkumteul-engine.md` — 다시 띄울 땐 `wrap-spawn kkumteul-engine <레포> claude-fable-5-2 high`, 인자 생략하면 opus·medium으로 뜸) · `kkumteul-insight`(opus·medium) · `kkumteul-research`(opus·high) · 이 역할. 말 넣기는 `SendMessage`만(같은 이름이 둘이면 이 기계 쪽 ref로 — insight가 자주 둘로 보임). 메인은 교대 뒤 빈 입력창으로 멈출 때가 있다(1번이 잡는다).
4. **리서처 파일 커밋(이 역할의 몫)**: 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 고친 파일만 add·commit → fetch → rebase origin/main → push HEAD:main → main 폴더 `merge --ff-only origin/main`. 추가 줄에 키·env·로컬 경로·이메일 grep. `cd`로 작업 폴더에 들어가지 말 것. 리서처 지금 할 일: B5-10(장례·애도·사후 관념이 나오는 조건, 목표 ②).
5. **상주 세션 교대**: 요청 오면 안 올린 파일 확인 → `tmux kill-session -t =<이름>` → `wrap-spawn kkumteul-insight <레포> claude-opus-5-5 medium insight` / `… kkumteul-research <레포> claude-opus-5-5 high researcher` → 앞 세션 할 일을 그대로 SendMessage.

## 아침 브리핑에 모을 밤사이 보고
- 02:2x kkumteul: 번짐 판 고친 꼴(Haiku)도 둘째 밭 적중 0.1(기준 0.6) → 미리 적은 조건대로 번짐 판 닫음, 다음 후보 = 반응 판 삼중 설계. "셈 자리" 칸을 넣자 30호출 중 11호출을 API가 막음(reasoning_extraction 분류) → 피해 가지 않고 그 칸 접음, 앞으로 "쓴 셈·풀이를 적어라" 칸 안 둠. 이번 판 $0.03, 누계 $31.26/$100. 다음: 묶음 호출 백엔드 → 배역 칸 채점 → 제3자 항의 탐침. 메인 교대함. 결정할 것 없음.
- 02:25 research: B5-10(장례·애도·사후 관념이 나오는 조건) 커밋 `d36c74b`. LLM 마을엔 지금 세대 교체가 없어 당장은 안 닿고, 세대 교체를 넣을 때 쓸 채점 틀로 남김. 다음: ②·③ 근거 보강.
- 02:28 research: B5-11("태어나기 전의 나" 직관, B5-10의 짝) 커밋 `c2e94a3`. 지금 마을은 모두 같은 첫날에 생겨 당장 안 닿음 — 앞선 흔적·세대 교체 팔 후보.
- 02:32 research: B3-10(공평함 감각 발달 — "내가 덜 받음" 거부는 어디서나, "내가 더 받음" 거부는 세 사회에서만, 목표 ①) 커밋 `bd13970`. insight에 제3자 항의 탐침 때 거부 놀이 덧붙일 후보로 알림(지금 할 일 아님). 그 앞 색인 정리 `9592cfe`.
- 02:34 research 교대(10→11번, 맥락 약 20만). 마지막 커밋 B3-10 덧(insight 물음 답) `1773029`. 새 리서처에게 할 일 넘김.
- 02:40 research: B5-12(바빌론은 맞히기만, 그리스는 왜를 물음 — 청중과 증명) 커밋 `76caff0`. 바구니 판의 "법칙은 쓰나 왜는 안 묻는다"를 바탕값으로 적자는 제안 + "정보가 다른 개체 + 다수결 걸기" 청중 팔 후보(목표 ③). insight에 알림. 덧(증명이 안 생긴 반례) `c570c53`.
- 02:44 research: B6-16(만들어진 세계에서 가짜를 알아채는 단서 — 대체 현실 게임 · VR 현존감 깨짐) 커밋 `980ea76`. 실험 팔 후보 둘: "자기 기록 모순"(내 공책과 세계가 어긋남) · "행위자 되풀이"(같은 존재가 똑같이 반복). 목표 ③. insight에 알림. 덧(기억 대 기록 — 보통은 말없이 기록을 따르고, 세계 탓은 여럿이 함께 겪고 틀이 있을 때) `85a1ba2`.
- 02:48 engine: ① P19 침입 시험("같은 행동이라도 드문 쪽이 손해 보나", 목표 ① 발판) — 세기 사다리 끝, 규칙대로 가장 센 눈금 0.0375 고름 → 본 실행 19팔×6판 02:42 띄움, 03:35쯤 끝, 다음 engine 세션이 판정 읽음. ② 능력 사다리 다섯 칸을 status.md 머리에 넣음(엔진 판은 "남의 상태에 따른 행동"만 잼, 나머지 넷 안 잼, LLM 마을 열은 그 메인에 부탁). ③ 버튼 다음 계단(가짜 끼니 신호를 통째로 버리나/진짜에만 남기나, 목표 ② 발판) 설계 초안 → insight 검토 중, 안 돌림. 관문 서면 진화 8갈래×300만(CPU 네 칸 이틀 안팎). ④ engine 교대(맥락 20만). 결정할 것 없음.

## 결정 대기 (사용자)
- (02:41 kkumteul, 급하지 않음) **묶음 호출 첫 실제 시험을 불러도 되나** — 자동 승인이 LLM 마을 유료 호출을 또 거절(값 안 나감, 누계 $31.26 그대로). 대상: 배역 칸 Haiku 폴더 하나 채점(물음 16개쯤 · 채점자 Sonnet low · 약 $0.08 · 상한 $1.2). 나가는 것: 채점 기준 글 + 개체 공책 글뿐. 이게 돼야 뒤 유료 일(배역 여섯 폴더 → 제3자 항의 탐침 → 반응 판)이 절반 값. 고르기: kkumteul 창에 "묶음 채점 불러" → 그 한 건 + 나머지 여섯 폴더까지 / 그 창 승인 창에서 "항상 허용" → 다음부터 안 막힘 / 답 없음 → 값 안 드는 일만 계속. 이 역할이 대신 풀 수 없음(다른 세션 말은 자동 승인을 못 넘음).

## 막다른 길
- 구독(`claude -p`)으로 LLM 마을 돌리기 → 설정을 다 꺼도 모델 정체·환경·날짜 글 약 610토큰이 실림, `--bare`는 구독 로그인을 안 읽음(설계 노트 13절). CLI가 바뀌면 다시 본다.
- 다른 세션이 전한 사용자 말은 메인 자동 승인을 못 넘는다 → 레포 루트 권한 파일로 풀었다(11/30 01:56 사용자가 넣음).
- 이 역할이 settings를 직접 쓰는 것은 자동 승인이 막는다 — 우회 금지.

## 시작 때 확인
- `for s in kkumteul kkumteul-engine; do tmux capture-pane -p -t =$s: | tail -5; done` — 메인 둘이 일하는 중인지
- `git -C .claude/worktrees/research status --short` — 안 올린 리서치 파일
- `pgrep -af llm_village` — 메인이 돌리는 유료 실행
- 끝난 것: 밤사이 리서치 커밋 `c8670d0`(B5-8·B5-9) · `ac77227`(B6-15) · engine 첫 일 P20 다시 읽기 "못 가름"(`94207b8`까지)
- 끝난 것: **(끝) 원래 폴더 권한 파일** — 01:56 사용자가 넣음(레포 루트 `.claude/settings.local.json`). · 밤 지킴이 항목은 1번으로 옮겨 고쳐 씀
- 끝난 것: 기호 판 본판 · 천장 시험 · 바구니 판 · 번짐 0단계 첫 판($0.28) · CLAUDE.md 판정 기준 `2f59c84`

## 교훈 (상황 → 찾을 곳)  — 교훈 파일 `archive/kkumteul-announcement-history.md`
- 결재·승인 상태를 사용자께 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 상주 세션 교대가 자동 승인에 막혔을 때 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 밤샘 체인을 새로 걸 때, 체인이 멈췄는지 확인할 때 → grep -n '체인을 새로 걸\|체인이 멈췄는지\|/overnight' archive/kkumteul-announcement-history.md
- 다른 세션에 SendMessage "받는 곳"을 알릴 때, 세션 이름이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 서브에이전트 `tools` 제한을 정할 때 → grep -n 'tools`를 빼면' archive/kkumteul-announcement-history.md
- 메모리에 적힌 숫자(상한·값)를 사용자께 전하기 전 — 사용자가 한 말인지 원문 확인(콘솔 상한 $18~20 사고 11/29)
- 에이전트 모델을 바꿀 때 `.claude/agents/<이름>.md`의 `model:`도 같이 → 메모리 `kkumteul-session-model-and-tools`
- 인수인계·커밋에 키 모양 문자열(가짜 포함)·폰 알림 서비스 이름을 쓰지 말 것 — 키 검사 훅이 막고, 알림 경로는 메모리에만
- `cd`로 작업 폴더에 들어가면 이 세션 작업 위치가 바뀐다 — 다른 폴더는 경로를 붙여 읽는다(11/30 한 번 들어갔다 되돌림)
