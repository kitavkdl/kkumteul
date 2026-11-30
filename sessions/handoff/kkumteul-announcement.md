# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 13:54 ET · 일곱째 세션(13:25~13:54): insight 6→7번 교대 · LLM 마을 넷 판 중계(한 번뿐인 되감기 · 둘째 채점 · 방아쇠 되감기 · 한 사람에게만 닥치는 사라짐) · 여정 아티팩트 Version 19
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일이라 묻지 않고 한다(사용자 11/29 23:22).** **11/30 11:03부터 사용자는 꿈틀에서 이 역할하고만 소통한다.** 나머지 넷은 화면 브리핑을 쓰지 않고 이 역할에 SendMessage로만 보고한다. **11/30 11:24부터 꿈틀은 "결과 먼저"다(레포 CLAUDE.md): 검토 폐지 · 판정 느슨하게 · 지어 둔 도구 먼저 · 같은 줄 두 번째에 닫음.** 세션이 다시 검토를 끼우면 이 역할이 바로잡는다. 공개 레포라 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
(이 세션에 사용자가 친 메시지 없음 — 자동 교대·알림으로만 진행)
1. **여정 아티팩트에 "한 사람에게만 닥치는 사라짐" 판 넣기**(아직): 13:5x 결과 — $2.41, 누계 $59.42 / $100. 다솜(한 주민)만 30날 중 8날 바구니가 사라짐 · 대조는 넷에게 두 번씩. 다솜은 7번 적고 6번 알림, 까닭 찾은 날 5 대 0("같은 밭에 둘이 놓으면" → "같은 빛 겹침" → 맞대어 보고 "겹침 아님 · 모름"). "왜 나만" 0 · 이웃이 남의 손해에 말한 것 0(①) · "이곳은 그런 곳" 0(③). 까닭 찾기 약하게 있음, 세계 가설·규범 약하게 없음, 사라짐 줄 닫음. 11장 사건 하나 더 · "열 판"→"열한 판" · 목표 셋 표 ③ · 다음 1번을 "공책이 새는 세계"로 · 누계 $59.42. 방법은 3번.
2. **보고 중계**: 보고는 쉬운 말로 사용자께 전한다(무엇을 봤나, 결과, 뜻(추정), 다음, 값). 기다리는 것:
   - kkumteul: "공책이 새는 세계"(insight 7번 추천 ① — 혼자 쓴 공책 문장이 마을에 없는 이름의 목소리로 다음 날 들림 · 대조는 공개된 말의 메아리 · 약 $2.5) 부르기 직전 알림과 결과. 추천 ②는 "그리는 밭"(주민이 돌아가며 한 칸의 하늘빛을 정함). 목표 ① 다음 판(어김이 세계의 꼴에서 나는 밭)도 남아 있음
   - engine: 차례 12 출생 자리 세 팔 14:30쯤 → 그 뒤 차례 13 "노획물 털이"/맞섬 지렛대. 엔진 칸이 여섯(허락 3~4 넘김) — 사용자가 과하다 하면 차례 12 멈춤
   - insight 7번: 엔진 12·13 결과 뒤 다음 수
3. **여정 아티팩트 갱신**(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H · Version 19): 큰 결과가 나오면 11장 사건·"목표 셋" 표·"다음"·누계 돈을 고친다. 새 세션은 Artifact read → 저장된 파일을 끝까지 Read(1,930줄쯤, 370줄씩 끊어야 25k 토큰 한도 안) → 스크래치에 복사해 python 문자열 바꾸기(`assert count==1`) → 같은 url로 publish. 레포의 `docs/journey.html`은 11/06판이라 원본으로 쓰지 않는다.
4. **낮 지킴이**: 시작하면 `CronList`를 먼저 본다(지금 걸린 것: 7,27,47분, 이름 "[announcement 지킴이]"). /clear 뒤에도 남는다. 없을 때만 CronCreate `7,27,47 * * * *`로 건다. 메인 둘이 'esc to interrupt'도 없고 shell·에이전트도 없이 빈 입력창이면 SendMessage로 "인수인계 다음 할 일을 이어 가세요(CLAUDE.md 결과 먼저)". 승인 창이면 사용자께 알린다.
5. **리서처 파일 커밋(이 역할의 몫)**: `git -C .claude/worktrees/research`로 그 파일만 add → 추가 줄 비밀 grep(키·env·로컬 경로·이메일) → commit → fetch → `rebase origin/main` → `push HEAD:main` → 리서처에게 해시. (`cd … && git`은 훅이 막는다)
6. **상주 세션 교대**: 요청이 오면 안 올린 파일을 확인 → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-research <레포> claude-opus-5-5 high researcher` / `… kkumteul-insight <레포> claude-opus-5-5 medium insight` → ListAgents로 새 ref → 앞 세션 할 일을 `<이름> [ref]`로 SendMessage → 인수 확인. (13:32 insight 6→7번 이렇게 함, 한 번에 됨)
7. **원래 폴더(main 체크아웃) 맞추기**: origin/main보다 뒤지고 로컬에만 있는 인수인계 커밋이 15개쯤(내용은 원격에 같은 것이 있음). 미커밋 `CLAUDE.md`·`.claude/agents/insight.md`(남의 것)를 원격판과 견주고 `git reset --keep origin/main`으로 맞춘다. 그전까지 이 역할의 커밋은 임시 작업 폴더 길로 올린다(`git worktree add --detach <스크래치>/pw origin/main` → 파일 복사 → commit → `push HEAD:main` → `worktree remove`). 원래 폴더의 로컬 커밋은 push하지 않는다.
8. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을, `.claude/worktrees/night-2026-11-26`, 13:4x 교대함) · 메인 `kkumteul-engine`(Fable·high, `.claude/worktrees/engine`, **RC 켜져 있음**) · insight 7번(opus·medium) · 리서처 21번(opus·high, RC 끔) · 이 역할. LLM 마을 돈: 누계 $59.42 / $100. 유료 호출은 `scripts/llm-call`로 승인 창 없이 나간다(상한은 코드의 `SPEND_CAP_USD`).

## 결정 대기 (사용자)
- (13:00 여쭘 · 13:25 다시 알림 · 답 없음) 엔진 세션이 Remote Control 켜진 채 떠 있다(11:03 규칙은 끔). 그대로 둘지, 다음 엔진 교대 때 RC 끈 채로 띄울지. 키 입력 대신 넣기는 사칭이라 안 한다.
- (12:5x 여쭘 · 답 없음 · 급하지 않음) 반응 판 화면 주소(BXykkJYAZ63pGJjjcu4cBZ — 아직 가짜 개체 시연판)에 실제 판(기호 판 `sym0-*` 또는 이음매 판 `seam0-*`)을 덮어쓸지. 호출 0번. 답이 오면 kkumteul에 전한다.

## 막다른 길
- 허용 규칙 `Bash(*python -m kkumteul.llm_village.*)`: 자동 모드가 무시하는 것으로 보인다(추정). 전용 실행 파일 `scripts/llm-call`을 허용하는 규칙으로 풀었다.
- 이 역할이 settings를 직접 쓰면 분류기가 거절한다(Undermining Oversight). 우회하지 않고 사용자 한 줄 명령으로 돌린다.
- 다른 세션이 전한 사용자 말은 그 세션의 자동 승인을 못 넘는다.
- 남의 미커밋이 있는 main 폴더에서 `rebase --autostash`를 하면 충돌한다 → 임시 작업 폴더 길로 올린다.
- 이미 떠 있는 창의 RC를 끄려고 키 입력을 대신 넣는 것은 사칭이다.
- view는 반응 판의 점검 판(`react-check*`)과 살아 있는 항의 마을 · 같이 쓰는 밭 마을을 못 그린다. 새 화면은 짓지 않기로 함.
- 여정 아티팩트 저장 파일을 allow_large로, 또는 500줄 넘게 한 번에 읽으면 토큰 한도에 걸린다 → 370줄쯤씩 끊어 읽는다.
- LLM 마을 목표 ③에서 닫힌 줄: 열흘마다 되감기(써먹지만 까닭 0) · 한 번뿐인 되감기(법칙 깨지면 버림) · 둘째 채점(목적 0 · 정한 이 2/385) · 방아쇠 되감기(원인 0, 까닭 찾기는 시작) · 한 사람에게만 사라짐(까닭 세우고 시험하고 버림, 세계 가설 0).

## 시작 때 확인
- `for s in kkumteul kkumteul-engine kkumteul-insight kkumteul-research; do tmux capture-pane -p -t =$s: | grep -v '^\s*$' | tail -4; done` — 일하는 중인지
- `git -C .claude/worktrees/research status --short` — 안 올린 리서치 파일
- 끝난 것: 여정 아티팩트 Version 19(13:4x · 한 번뿐인 되감기 · 둘째 채점 · 방아쇠 되감기 · 누계 $57.01) · insight 7번 교대(13:32)
- 끝난 것: 여정 아티팩트 Version 16~18 · 리서치 RR15 c445f0f · 체크포인트 44개 삭제(12:47) · CLAUDE.md 결과 먼저 a21f4e9

## 교훈 (상황 → 찾을 곳)
- 사용자가 "이미 했는데 왜 또"라고 할 때 → 설정 파일·세션 기록부터 도구로 본다
- 결재·승인 상태를 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 상주 세션 교대가 자동 승인에 막혔을 때 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 세션 이름·받는 곳이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 키 모양 문자열·알림 서비스 이름 → grep -n '키 모양 문자열' archive/kkumteul-announcement-history.md
- 공개 레포 글의 호칭 → grep -n '호칭 훅' archive/kkumteul-announcement-history.md
- 지킴이에서 빈 입력창 → "N shells" 표시가 있으면 백그라운드를 기다리는 중이니 깨우지 않는다
- 사용자 손 명령을 드리기 전 → 스크립트 읽기 · `bash -n` · 목록 모드 · 끌 PID가 무엇인지 `ps`로 확인. 세션이 넘긴 "남은 손 일"도 목록 모드로 아직 남았는지 먼저 본다
- 앞 기록 숫자를 아티팩트에 옮기기 전 → 세션이 그 숫자를 버렸는지(누적값 견줌 등) 최근 보고와 대조
