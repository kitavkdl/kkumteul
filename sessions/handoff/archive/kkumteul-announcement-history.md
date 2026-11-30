# 꿈틀 announcement 인수인계 보관
새 양식 전환(2026-11-12) 때 만든 교훈 파일. 인수인계 `../kkumteul-announcement.md`에서 뺀 글을 글자 그대로 모은 창고. 평소엔 열지 말고 `grep -n`으로 필요한 곳만 읽는다.

## 보관된 교훈
- ★ (11/06) **체인을 새로 걸 때는 main을 밤샘 가지에 먼저 합친다.** 가지가 갈라진 뒤 main에 생긴 파일(status.md)을 다음 할 일이 가리키면 심사자가 "없는 파일"로 바로잡기를 반복해 체인이 멈춘다(18:00~19:57 ET 2시간 공백). 멈춘 체인은 이어 가는 명령이 없다 — 새 날짜 이름(예: `2026-11-07b`)으로 init하고, 작업 폴더를 앞 가지 끝에서 미리 만들어 두면 launch가 그대로 쓴다.
- ★ (11/06) 체인이 멈췄는지 스스로 확인한다(`night.py status`, 밤 폴더 events.log). 사용자가 "잘 진행 중이야?" 물으실 때까지 몰랐다 — 중계 세션은 메인이 ListAgents에서 사라지면 바로 본다.
- (11/06) 체인 재시작은 사용자 `/overnight`가 있어야 한다. 기다릴 때는 "사용자가 /overnight를 치셔야 시작된다"를 분명히 쓴다.
- ★ (11/06) 세션 이름은 첫 프롬프트 훅으로만 붙는다. 떠 있는 세션은 스스로 이름을 못 바꾼다(사용자가 `/rename`). 앱이 제목을 바꾸면 SendMessage 주소도 바뀌니, 다른 세션에 "받는 곳"을 알릴 때 `ListAgents`로 실제 이름을 확인한다(이 세션이 `kkumteul-2e`로 알렸다가 이름이 바뀌어 정정함).
- ★ (11/06) 서브에이전트 `tools`를 빼면 전부 물려받는다. `[]`가 0개. 문서에 없어 `claude -p`로 시험해 확인했다. "list-agents 스킬"은 없다 — `ListAgents`·`SendMessage` 도구.
- 공개 레포: 이 파일에 로컬 절대 경로·서버 구성·개인 정보 적지 않는다.

## 2026-11-12 새 양식 전환 때 옮김
(kkumteul-announcement.md의 옛 판 원문. 교훈 줄은 위 `## 보관된 교훈`에 있다)

# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-06 20:0x ET (announcement 2131b3d6)

## 역할 (사용자 11/06 17:47 ET)
꿈틀 세션들의 현황을 사용자에게 알리고 중계한다. 구현은 하지 않는다.
- 지켜볼 세션: 메인 구현(지금은 밤샘 체인 `night-kkumteul-learn-2`, 작업 폴더 `.claude/worktrees/night-2026-11-07-kkumteul-learn`, 가지 `night/2026-11-07-kkumteul-learn`), `kkumteul-insight`, `kkumteul-research`.
- 현황은 `ListAgents`(busy/idle) + 각 세션 기록 jsonl의 마지막 말·도구(읽기만)로 본다. 메인 가지는 `git -C <작업 폴더> log --oneline`.
- 다른 세션에 말 넣기는 `SendMessage`만. 실험 실행·설정 변경·합치기 같은 규칙 A 일은 사용자에게.

## 구조 (11/06 이 세션에서 만듦, `fb33047`, `2db2aa4`)
- `.claude/agents/insight.md` — opus, tools `Read, Glob, Grep, Agent(idea-lens), ListAgents, SendMessage`. 0단계: status.md 갱신일이 결과 문서보다 오래면 메인에게 갱신 요청. 결론은 메인에게.
- `.claude/agents/researcher.md` — sonnet, tools `ListAgents, SendMessage, WebSearch, WebFetch, Read, Write, Edit, Glob, Grep`(Bash·브라우저 없음). `docs/research/raw/`에 쌓고 인사이트에게만 알림.
- `.claude/agents/idea-lens.md` — `tools: []`(도구 0개). 인사이트가 status.md 전문·리서치 요약을 붙여 준다.
- 상주 세션은 `claude --agent insight` / `claude --agent researcher`로 띄워야 프롬프트·도구 제한이 걸린다. 떠 있는 세션은 파일을 고쳐도 안 바뀜.
- `docs/status.md` — 세계 규칙·관찰(수치만)·해석(추정만)·막힌 점·기각. 갱신은 메인 몫(레포 CLAUDE.md 「세션 운영」).

## 모델·노력도와 상주 세션 교대 (사용자 11/06 17:5x ET, 18:0x 정정)
- **insight·idea-lens·announcement는 claude-opus-5-5 · medium, research는 claude-sonnet-5-5 · high** (사용자 17:39 "리서처는 model: sonnet", 18:0x "리서치는 원래 소넷 높음"). 앞 세션이 17:48 "모든 애들 이 모델·노력도"를 리서처까지로 읽어 opus로 바꿨다가 정정함. 메인 구현은 Opus·high(사용자 18:0x 확정: "넌 오퍼스 중간, 리서치는 소넷 높음, 인사이트는 오퍼스 중간, 메인구현은 오퍼스 높음").
- **insight·research는 계속 돈다.** 맥락이 차면 에이전트 파일 「교대」 절대로 announcement에 "교대 요청"(할 일 3~5줄)을 보낸다. 인수인계 파일·유언은 남기지 않는다.
- 교대 요청을 받으면: ① `~/.claude/bin/wrap-spawn kkumteul-insight <레포 경로> claude-opus-5-5 medium insight` / `wrap-spawn kkumteul-research <레포 경로> claude-sonnet-5-5 high researcher` (5번째 인자가 `--agent`) ② `띄움:` 출력 확인 ③ 새 세션에 SendMessage로 할 일 전달 — 이름이 겹치니 `ListAgents`의 `[ref]`(bg 쪽이 새 세션)로 보낸다 ④ 옛 세션 끄기: `~/.local/bin/claude agents --json`에서 id → `claude stop <id>`. 손으로 띄운 세션(id 없음)은 안 꺼지니 사용자에게 창을 닫아 달라고 한 줄.
- **커밋·push (사용자 11/06 18:0x):** 이 레포는 main에 자동 커밋·push. 검사는 개인정보·API 키·env만. 리서처는 Bash가 없어 raw 파일을 못 올리므로 announcement가 커밋한다(리서처가 파일 이름을 알려 줌). 리서처는 백그라운드라 main 폴더에 못 쓰므로 전용 작업 폴더 `.claude/worktrees/research`(가지 `research`)에 쓴다 → `git -C <그 폴더>`로 add·commit·fetch·rebase origin/main·push HEAD:main, 그 뒤 main 폴더 `git pull --ff-only`. 리서처를 새로 띄우면 이 경로를 할 일에 넣는다.

## 지금 걸린 것 (위에서부터)
1. **밤샘 체인 2026-11-07b 진행 중** (사용자 19:4x ET `/overnight` "다들 진행 ㄱㄱ 자정까지"). 메인 세션 `night-kkumteul-learn-1`(교대하면 -2, -3…), 작업 폴더 `.claude/worktrees/night-2026-11-07b-kkumteul-learn`, 가지 `night/2026-11-07b-kkumteul-learn`(앞 가지 끝 `8f6c200`에서 갈라 미리 만듦). 계획은 밤 폴더 `2026-11-07b/plan.md`. 자정 멈춤 타이머 `night-stop-20261107c`. 확인: `python3 ~/.claude/skills/overnight/night.py status 2026-11-07b`. 첫 동작이 status.md 갱신 → 그다음 0 판정 실험 마무리 → 1 개인 학습.
   - 옛 체인 2026-11-07은 18:00 ET 멈춤(심사자가 "status.md가 가지에 없다"로 바로잡기 2번). 옛 타이머 `night-stop-20261107b`는 옛 체인을 가리켜 무해. 옛 가지는 `8f6c200`(main 합침)까지.
   - 결과 가지의 main 병합은 사용자 몫(아침).
2. **인사이트**: 메인 이름 바뀜을 알림. status.md 갱신을 기다렸다가 추천 1·2 결과 → 개인 학습 방향 발산.
3. **리서처**: 대기. raw 파일 알림이 오면 `.claude/worktrees/research`에서 커밋(위 절차).

## 현황 (20:0x ET)
- 메인 `night-kkumteul-learn-1`: 19:57 ET 시작, git log 읽는 중. insight `[111f6c]`(opus·medium, bg)·research `[a53060]`(sonnet·high, bg) 대기. 옛 창 둘은 사용자 지시로 프로세스 종료함(20:3x 전).

## 교훈·주의
(교훈 줄은 위 `## 보관된 교훈`으로 옮김)

### 사용자 승인이 메인 창에서 직접 났는지 확인하지 않고 "대기 중"이라 답함 (2026-11-29 19:16 ET)
- 상황: 메인 결재 요청(17:45)을 중계한 뒤, 사용자가 19:00에 메인 창에 직접 "0단계 불러 ㄱㄱ"라고 승인했다. 19:16 사용자 물음에 이 역할은 메인 tmux 화면(교대 직후)과 커밋만 보고 "아직 한마디를 기다린다"고 틀리게 답했다.
- 막는 법: 결재·승인 상태를 말하기 전에 메인 인수인계의 "결정 대기"와 메인 실행 기록(runs/·커밋 메시지의 유료 호출·장부)을 함께 본다. 사용자는 이 창을 거치지 않고 메인 창에 직접 답할 수 있다.

### 상주 세션 교대가 자동 승인에 막히자 사용자께 허락을 되물음 (2026-11-29 20:0x~23:22 ET)
- 상황: research·insight 교대 요청 → `tmux kill-session`이 자동 승인 검사에 "파괴적"으로 거절됨 → 이 역할이 두 번 사용자께 "교대해라고 쳐 주세요"를 부탁. 사용자 23:22 "항상 하던거잖아 세션 교대하는거 announcement가 하는건데". 그 말 뒤 같은 명령이 통과했다. 세 시간 동안 교대가 밀렸다.
- 막는 법: 교대는 이 역할의 일상 일이다(사용자 11/29 23:22 재확인). 거절되면 묻는 대신 "교대 명령이 자동 승인에 막혔다 — 사용자가 이 역할에 맡긴 일(23:22 원문)"을 밝히고 한 번 더 시도한다. 그래도 막히면 그때만 한 줄로 알린다.
