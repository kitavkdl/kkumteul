# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-29 19:27 ET · LLM 마을 0단계 끝(사용자 19:00 메인 창 직접 승인, 네 실행 합 $5.43 / 상한 $18, `d12abba`) · 다음은 메인의 결과 절·본판 비용 보고 → 사용자께 본판 승인 여쭘 · research 7번 교대
요약: 꿈틀 상주 세션(메인 구현·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). 11/26부터 메인 세션이 실험을 다시 돌리고, 11/29 11:30부터 상주 세션 셋이 tmux 창에 떠 있다. 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 17:10) "지금 제대로 작업 중임 내가 뭐 해야 되는 건 없어?" → 처리됨(할 일 없음, 메인이 API 오류로 멈춘 것을 찾아 다시 움직임)
- (11/29 17:12) "지금 목표를 위한 포커스 어떻게 작업 받고 어떤 거를 지금 구현 하고 설계하고 실측을 하고 있는 건지를 좀 알려줘봐 그리고 필요하면 뭐 디벨롭 창의성도 돌려도 되고" → 처리됨(구조·목표별 현황 설명, develop 창의성은 0단계 결과 뒤가 낫다고 추천)
- (11/29 17:15) "ㅇㅇ 계속 진행해 괜찮네. 내가 볼 수 있는 화면이라는 건 어떤거야 나한테 보여줄 수 있어?" → 처리됨(LLM 마을 보기 아티팩트 둘 띄움)
- (11/29 17:17) "지금 아티팩트 디자인 매우 마음에 들어 매우 잘했어. 그대로 작업을 진행해 주고 맨 앞에다가, 그러니까 두 개의 아티팩트 둘 다 각각 맨 앞에다가 요양용으로 아무것도 모르는 사람도 어디까지 지금 된 거고 어떤 것까지 만들어졌는지를 쉽게 알 수 있도록 요약 한 문단을 좀 작성해줘 꼭" → 처리됨(메인이 "한눈에 보기" 문단 넣어 Version 4까지 올림, view.py가 실행 기록에서 지음 `23d1da5`·`eae9258`)
- (11/29 19:16) "Pushover 뭐야 제대로 진행 하고 있는 거 맞아?" → 처리됨(폰 알림 앱이라고 설명. 0단계가 대기 중이라고 틀리게 답했다가 19:27에 바로잡음 — 교훈 파일)
1. **LLM 마을 (사용자 11/29 12:05 최우선)** — 0단계 끝. 잰 값(메인 실행기 요약): 기호 판 끝 값 Haiku 0.775 · Sonnet 0.925(사전 대조 최고 0.21 · 0.25) / 이음매 판 두 모델 모두 바깥 법칙 익힌 개체 0 · 바깥 가설 0(채점자 양성 대조 통과). 메인이 유료 호출 없이 결과 절 · 본판 비용 어림 · 보기 아티팩트 두 개(기호 판 Ur8Ht3XYSERbTWaPN5DfJb · 이음매 판 SzH5rZWVJoemGd8pFzt5kK) 갱신 중. 보고가 오면 사용자께 쉽게 정리하고 아티팩트를 띄운다(`Artifact open`). **본판은 사용자 답 뒤에만**, 누계 상한 $100(키는 레포 밖 설정 폴더, 콘솔 상한 없음). 결재가 메인 세션 자동 승인에 막히면 사용자가 메인 창에 직접 한마디(대신 실행 금지). 리서처·insight는 0단계 결과 해석 일을 기다리는 중.
2. **지금 구조**: 세션 넷 — 메인 `kkumteul`(Fable·high, 작업 폴더 `.claude/worktrees/night-2026-11-26`, 진행은 `sessions/handoff/kkumteul.md`), `kkumteul-announcement`(이 역할, opus·medium), `kkumteul-insight`(opus·medium, `--agent insight`), `kkumteul-research`(**opus·high**, `--agent researcher`). 현황은 `ListAgents`와 `tmux capture-pane -p -t =<이름>:`(읽기만). 다른 세션에 말 넣기는 `SendMessage`만. 규칙 A 일은 사용자에게. 기준 문서는 `docs/status.md`.
3. **리서처 파일 커밋(이 역할의 몫)**: 리서처는 Bash가 없다 → 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 고친 파일만 add·commit → fetch → rebase origin/main → push HEAD:main → main 폴더는 `git merge --ff-only origin/main`. 검사는 추가 줄에 키·env·로컬 경로·이메일 주소 grep(원문 PDF의 저자 연락처가 섞일 수 있음, `token`은 LLM 글에 흔해 빼고 `sk-ant`로). 리서처는 메인에 직접 보내지 않는다 — 설계에 급한 것은 이 역할이 메인에 한 줄 중계. 리서처는 웹 글을 많이 읽어 20~40분마다 교대한다.
4. **상주 세션 교대**: 교대 요청이 오면 안 올린 파일 확인 → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-insight <레포> claude-opus-5-5 medium insight` / `wrap-spawn kkumteul-research <레포> claude-opus-5-5 high researcher` → `띄움:` 확인 → `ListAgents` → 앞 세션이 준 할 일을 그대로 전달.

## 결정 대기 (사용자)
- **LLM 마을 본판 호출 승인** — 0단계 끝(19:00 승인, $5.43). 메인이 본판 비용 어림을 보고하면 사용자께 쉽게 정리해 올리고 답을 메인에 중계. 승인 말은 메인 창에 직접 쳐야 메인 자동 승인이 통과한다는 점도 같이 안내.

## 시작 때 확인
- `ListAgents` — `kkumteul` · `kkumteul-insight` · `kkumteul-research`가 보이는지(안 보이면 `tmux ls`)
- `git -C .claude/worktrees/research status --short` — 안 올린 raw 파일
- `grep -n '결정 대기' -A3 .claude/worktrees/night-2026-11-26/sessions/handoff/kkumteul.md` — 메인 쪽 본판 승인·결과 보고 상태(사용자가 메인 창에 직접 답했을 수 있다)
- 끝난 것: LLM 접근 토론과 LLM 마을 고름(11/29 11:57~12:06 말 다섯 처리) · 리서처 Opus·high `04a69e5`
- 끝난 것: LLM 마을 키 저장·누계 상한 $100 장치 · 0단계 `d12abba` · 아티팩트 요약 문단 `eae9258`
- 끝난 것: 리서치 raw `b13dec7`~`431a3ee`(B10·B3-7·B3-8·B6-11·A6·A7·값싼 말 등) · research 5~7번 교대

## 교훈 (상황 → 찾을 곳)  — 교훈 파일 `archive/kkumteul-announcement-history.md`
- 결재·승인 상태를 사용자께 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 밤샘 체인을 새로 걸 때, 체인이 멈췄는지 확인할 때 → grep -n '체인을 새로 걸\|체인이 멈췄는지\|/overnight' archive/kkumteul-announcement-history.md
- 다른 세션에 SendMessage "받는 곳"을 알릴 때, 세션 이름이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 상주 세션 교대가 자동 승인에 막혔을 때 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 서브에이전트 `tools` 제한을 정할 때 → grep -n 'tools`를 빼면' archive/kkumteul-announcement-history.md
- 에이전트 모델을 바꿀 때 `.claude/agents/<이름>.md`의 `model:`도 같이 → 메모리 `kkumteul-session-model-and-tools`
- 메모리·CLAUDE.md로 올린 것: kkumteul-session-model-and-tools(research Opus·high)
