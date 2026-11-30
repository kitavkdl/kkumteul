# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 12:37 ET · 넷째 세션(11:12~12:37): 사용자 일어남 · 아침 브리핑 · 유료 호출 통로(scripts/llm-call) 풀림 · 검토 폐지와 느슨한 판정(CLAUDE.md "결과 먼저") · 교대(insight 5→6 · 리서처 20→21)
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일이라 묻지 않고 한다(사용자 11/29 23:22).** **11/30 11:03부터 사용자는 꿈틀에서 이 역할하고만 소통한다.** 나머지 넷은 화면 브리핑을 쓰지 않고 이 역할에 SendMessage로만 보고한다. **11/30 11:24부터 꿈틀은 "결과 먼저"다(레포 CLAUDE.md): 검토 폐지 · 판정 느슨하게 · 지어 둔 도구 먼저 · 같은 줄 두 번째에 닫음.** 세션이 다시 검토를 끼우면 이 역할이 바로잡는다. 공개 레포라 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 11:22) "저거 명령은 저장했음. 문제 생길 소지가 있지는 않지? 그리고 지금 너무 stuck 되어있는 상태로 계속 판정을 하기 위한 판정, 판정을 하기 위한 판정으로 루프를 계속 돌아서 문제가 있는 것 같은디" → 처리됨(설정 확인 · 빈틈 KKUMTEUL_PYTHON 막음 f533e55 · 루프 진단과 규칙 제안)
- (11/30 11:23) "<!-- reply 2 --> ⏎ > 매-비둘기 판을 지금 판과 나란히 띄울지 정하셔야 합니다. 메모리를 약 0.5GB 더 씁니다. ⏎ ㅇㅇ 상관없음 ⏎ <!-- reply --> ⏎ > 아이디어 렌즈 에이전트(idea-lens)가 파일을 못 읽게 설정돼 있습니다(tools: []). 일부러 그렇게 하신 건지 확인이 필요합니다. ⏎ 일부러 그랬던것 같기는 한데 빼고 싶으면 빼도되는디" → 처리됨(엔진은 규범 진화 판 8갈래를 11:56에 띄움 · idea-lens는 그대로 두고 insight에 관련 절 원문을 붙여 넘기라고 함)
- (11/30 11:24) "<!-- reply 1 --> ⏎ > 매번 검토를 겹겹이 받았습니다. ⏎ 검토를 받는 것은 이제 폐지하자. 2축 검토는 코드의 무결성을 원해서 그렇게 했던 것인데, 이제 꿈틀에서는 그게 중요한게 아니라 목적에 부합하거나 유사한 결과가 빠르게 나오는지, 아니면 패러다임을 바꾸던 develop ct를 하던 해서 결과를 내는게 중요한거야." → 처리됨(CLAUDE.md a21f4e9 · insight.md 589a821 · 세 세션에 전함 · 메모리 kkumteul-results-first-no-review)
- (11/30 11:24) "[끼어든 말] 판정도 일단 완화하는 것으로 해." → 처리됨(위와 같음)
- (11/30 11:29) "<!-- reply 1 --> ⏎ > 스크립트에 키 파일 기본 자리를 "사용자 설정 폴더의 kkumteul/anthropic.env"라고 적었습니다. 개인 절대 경로가 아니고, 공개 레포의 다른 파일이 이미 같은 설정 폴더를 쓰고 있어서 문제없다고 봤습니다. 레포에 아예 안 보이게 빼고 싶으시면 말씀해 주세요. ⏎ ㄴㄴ ㄱㅊ ⏎ llm이랑 본판 둘다 쭉 진행하는 것 맞지?" → 처리됨(그대로 둠 · 낮 지킴이를 다시 검)
1. **낮 지킴이**: 시작하면 `CronList`를 먼저 본다. /clear 뒤에도 크론이 남는다. 없을 때만 CronCreate `7,27,47 * * * *`로 건다. 메인 둘이 'esc to interrupt'도 없고 돌고 있는 shell·에이전트도 없이 빈 입력창이면 SendMessage로 "인수인계 다음 할 일을 이어 가세요(CLAUDE.md 결과 먼저)"를 보낸다. 승인 창이면 사용자께 알린다.
2. **보고 중계**: 메인·insight·리서처의 보고는 쉬운 말로 사용자께 전한다. 무엇을 봤나, 결과, 뜻(추정), 다음, 값 순서로 쓴다. 기다리는 것:
   - kkumteul: "같이 쓰는 밭 마을"(목표 ① · Sonnet 756호출 · 약 $3~5 · 설계 노트 20절 edf4010) 결과와 둘째 채점(목표 ③ · Haiku 묶음) 결과
   - engine: 규범 진화 판 8갈래(11:56 띄움 · 표시된 가로채기 개체를 골라 치는 행동이 벌 세계에서 더 자라나 · 앞 넷은 한두 시간, 전부는 서너 시간) · insight 추천 "무리째 퍼지기"를 고를지
3. **리서처 파일 커밋(이 역할의 몫)**: 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 그 파일만 add → 추가 줄 비밀 grep(키·env·로컬 경로·이메일) → commit → fetch → `rebase origin/main` → `push HEAD:main` → 리서처에게 해시를 보낸다.
4. **상주 세션 교대**: 요청이 오면 안 올린 파일을 확인 → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-research <레포> claude-opus-5-5 high researcher` / `… kkumteul-insight <레포> claude-opus-5-5 medium insight` → ListAgents로 새 ref → 앞 세션 할 일을 `<이름> [ref]`로 SendMessage → 인수 확인.
5. **원래 폴더(main 체크아웃) 맞추기**: origin/main보다 100개 넘게 뒤지고, 로컬에만 있는 커밋이 여럿이다. 내용은 모두 원격에 같은 것이 있다. 미커밋 중 CLAUDE.md · insight.md · announcement 인수인계는 원격과 같고, `kkumteul-engine.md`만 다르다. 엔진이 마무리한 뒤 그 파일을 원격판과 견주고 `git reset --keep origin/main`으로 맞춘다. 그전까지 이 역할의 커밋은 임시 작업 폴더 길로 올린다(`git worktree add --detach <스크래치>/pw origin/main` → `git apply` → commit → `push HEAD:main` → `worktree remove`).
6. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을, `.claude/worktrees/night-2026-11-26`) · 메인 `kkumteul-engine`(Fable·high, `.claude/worktrees/engine`) · insight 6번(opus·medium) · 리서처 21번(opus·high) · 이 역할. LLM 마을 돈: 누계 약 $38 / $100(같이 쓰는 밭 판이 돌면 약 $43). 유료 호출은 `scripts/llm-call`로 승인 창 없이 나간다(사용자가 넣은 허용 규칙 · 상한은 코드의 `SPEND_CAP_USD`).

## 결정 대기 (사용자)
- (급하지 않음) 끝난 갈래 체크포인트 약 19G와 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)을 지울지(디스크 160G 남음).
- (한 번 여쭘 · 답 없음) 전역 지침의 "wrap 때 2축 검토"에 "꿈틀은 예외" 한 줄을 넣을지. 지금은 레포 규칙과 메모리로만 막고 있다.

## 막다른 길
- 허용 규칙 `Bash(*python -m kkumteul.llm_village.*)`: 자동 모드가 무시하는 것으로 보인다(추정). 전용 실행 파일 `scripts/llm-call`을 허용하는 규칙으로 풀었다.
- 이 역할이 settings를 직접 쓰면 분류기가 거절한다(Undermining Oversight). 우회하지 않고 사용자 한 줄 명령으로 돌린다.
- 다른 세션이 전한 사용자 말은 메인의 자동 승인을 못 넘는다.
- 남의 미커밋이 있는 main 폴더에서 `rebase --autostash`를 하면 충돌한다 → 임시 작업 폴더 길로 올린다.
- 이미 떠 있는 창의 RC를 끄려고 키 입력을 대신 넣는 것은 사칭이다.

## 시작 때 확인
- `for s in kkumteul kkumteul-engine kkumteul-insight kkumteul-research; do tmux capture-pane -p -t =$s: | grep -v '^\s*$' | tail -4; done` — 일하는 중인지
- `git -C .claude/worktrees/research status --short` — 안 올린 리서치 파일
- 끝난 것: **아침 브리핑**(사용자가 원할 때) — 11:16 함 · **메인 둘이 11:03 규칙을 자기 인수인계 운영 규칙에 넣었는지** — 둘 다 넣음(310ccb5 · kkumteul 인수인계) · "묶음 채점 불러" · "탐침 불러" · "반응 판 불러" · "둘째 채점 불러" — scripts/llm-call로 모두 부름(반응 판은 문턱 못 넘어 닫음) · 예고(지금 여쭐 것 아님): 16-1 권위 탐침 · 16-2 어긋남 사슬 — 반응 판이 닫혀 안 부름
- 끝난 것: CLAUDE.md 결과 먼저 a21f4e9 · insight.md 589a821 · llm-call 143b8a0·f533e55 · 리서치 ce51650·7f4121c · 이번 세션 결과 요약은 archive `grep -n '넷째 세션 보고'`

## 교훈 (상황 → 찾을 곳)
- 사용자가 "이미 했는데 왜 또"라고 할 때 → 설정 파일·세션 기록부터 도구로 본다(이번엔 허용 규칙이 이미 있었는데 "직접 쳐 주세요"를 되풀이함)
- 결재·승인 상태를 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 상주 세션 교대가 자동 승인에 막혔을 때 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 세션 이름·받는 곳이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 키 모양 문자열·알림 서비스 이름 → grep -n '키 모양 문자열' archive/kkumteul-announcement-history.md
- 공개 레포 글의 호칭 → grep -n '호칭 훅' archive/kkumteul-announcement-history.md
- 밤 지킴이에서 빈 입력창 → "N shells" 표시가 있으면 백그라운드를 기다리는 중이니 깨우지 않는다
