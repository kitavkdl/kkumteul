# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-29 11:4x ET · 상주 세션 재개(사용자 11/29 11:30 "상주세션 tmux로 세팅해") — 메인 세션이 고쳐 씀
요약: 꿈틀 상주 세션(메인 구현·insight·research)의 현황을 사용자에게 알리고 중계하는 역할 — 구현은 하지 않는다(사용자 11/06 17:47 ET). **11/09의 "실험 중지"는 끝났다**(11/26부터 메인 세션이 실험을 다시 돌리고 있고, 11/29 11:30 사용자 지시로 상주 세션 셋을 tmux 창으로 다시 띄웠다). 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 11:30, 메인 세션에 하신 말) "실험 칸 동시에 여러개 돌려도 됨. 개인 메일은 안 가려도 돼. 상주세션 tmux로 세팅해. 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 처리됨(상주 세션 셋을 tmux로 띄움)
1. **지금 구조(11/29)**
   - 세션 넷: 메인 구현 `kkumteul`(Fable·high, 작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26` — 진행은 `sessions/handoff/kkumteul.md`), `kkumteul-announcement`(이 역할, opus·medium), `kkumteul-insight`(opus·medium, `--agent insight`), `kkumteul-research`(sonnet·high, `--agent researcher`). 모두 tmux 창이라 8시간 자동 정리에 걸리지 않는다.
   - 현황은 `ListAgents`(busy/idle) + 각 세션 기록 jsonl의 마지막 말·도구(읽기만)로 본다. 메인 가지는 `git -C <작업 폴더> log --oneline`. 다른 세션에 말 넣기는 `SendMessage`만. 실험 실행·설정 변경·합치기 같은 규칙 A 일은 사용자에게.
   - 기준 문서는 `docs/status.md`(메인 세션이 갱신). 최종 목표 셋은 `CLAUDE.md` 목적 칸.
2. **리서처 파일 커밋(이 역할의 몫)**: 리서처는 Bash가 없다. raw 파일은 전용 작업 폴더 `.claude/worktrees/research`(가지 `research`)의 `docs/research/raw/`에 쓰고 파일 이름을 알려 준다 → `git -C <그 폴더>`로 고친 파일만 add·commit → fetch → rebase origin/main → push HEAD:main → 원래 폴더(main)는 `git merge --ff-only origin/main`. 검사는 개인정보·API 키·env만(사용자 11/06). 메인 세션도 같은 main에 올리므로 push가 거절되면 fetch·rebase부터 다시.
3. **상주 세션 교대**: insight·research가 맥락이 차면 "교대 요청"(할 일 3~5줄)을 보낸다 → 옛 tmux 창을 먼저 끈다(`tmux kill-session -t =<이름>` — 같은 이름 창이 있으면 새로 못 띄운다. 유닛 stop은 쓰지 않는다) → `~/.claude/bin/wrap-spawn kkumteul-insight <레포 경로> claude-opus-5-5 medium insight` / `wrap-spawn kkumteul-research <레포 경로> claude-sonnet-5-5 high researcher` → `띄움:` 확인 → 새 세션에 SendMessage로 할 일 전달. 이 역할 세션 자신의 교대는 `/wrap`(같은 창에서 이어짐).
4. 에이전트 파일 셋 `.claude/agents/`: `insight.md`, `researcher.md`(Bash·브라우저 없음), `idea-lens.md`(`tools: []`). 떠 있는 세션은 파일을 고쳐도 안 바뀐다.

## 결정 대기 (사용자)
- 없음(실험 재개·tmux 건은 11/29 11:30에 답 받음)

## 시작 때 확인
- `ListAgents` — `kkumteul` · `kkumteul-insight` · `kkumteul-research`가 보이는지(안 보이면 `tmux ls`로 창이 남았는지 보고 사용자에게 한 줄)
- `git worktree list` — research 작업 폴더가 남아 있는지, `git -C <research 폴더> status --short`에 안 올린 raw 파일이 있는지
- `ls .claude/agents/` — insight·researcher·idea-lens 파일이 그대로인지
- 끝난 것: 상주 세션 구조(에이전트 파일 셋·status.md) `fb33047`·`2db2aa4` (11/06) · tmux로 다시 띄움(11/29)

## 교훈 (상황 → 찾을 곳)  — 교훈 파일 `archive/kkumteul-announcement-history.md`
- 밤샘 체인을 새로 걸 때, 체인이 멈췄는지 확인할 때, 재시작을 기다릴 때 → grep -n '체인을 새로 걸\|체인이 멈췄는지\|/overnight' archive/kkumteul-announcement-history.md
- 다른 세션에 SendMessage "받는 곳"을 알릴 때, 세션 이름이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 서브에이전트 `tools` 제한을 정할 때 → grep -n 'tools`를 빼면' archive/kkumteul-announcement-history.md
