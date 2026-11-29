# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-29 16:0x ET · LLM 마을 0단계 승인·키 저장 끝, 누계 상한 $100(0단계 $18) — 메인 교대 중, 새 메인이 누계 장부부터 · 리서치 raw 마지막 b29c7bc · research 7번 교대(다음: 0단계 해석 조사 최우선, 그 전엔 미확인 Ravid·EvalAwareBench F2·Sally 1995) · **17:17 사용자 요청: LLM 마을 두 아티팩트 맨 앞에 쉬운 요약 한 문단(꼭) — 메인에 중계, 다시 올렸는지 확인하고 사용자께 띄우기** · **17:45 메인 결재 요청: 0단계 호출이 메인 세션 자동 승인에서 두 번 거절(새 세션이라 승인 말이 대화에 없음) — 사용자가 메인 창에 "0단계 불러" 한마디가 추천, 대신 실행 금지. 답 전엔 메인은 P19 본 줄**
요약: 꿈틀 상주 세션(메인 구현·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). 11/26부터 메인 세션이 실험을 다시 돌리고, 11/29 11:30부터 상주 세션 셋이 tmux 창에 떠 있다. 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 11:57) "내가 이런 거를 아까 말했었는데 이거에 대해서 한번 얘기 좀 해 보자" → 처리됨(LLM 접근 토론)
- (11/29 11:59) "근데 내말은 단순 말로만 대화하고 일기를 쓰는게 아니라 얘네들한테 잊혀지는 기억, 그리고 지금까지 밝혀진 모든 생물학적 지식이 반영된 실제처럼 움직이는 뇌, 그리고 하나하나 제어할 수 있는 감각기관이나 근육의 움직임, 관절의 이동 등의 자유도를 주고, 그것에 대한 지식은 주지 않는 것이지. 그렇게 하고 나서 에이전트들을 풀어놓으면 재미있지 않으려나" → 처리됨(답함: 세계가 압력을 줘야 학습이 살아남는다 — world4 학습률이 0으로 진화)
- (11/29 12:04) "근데 그정도의 거의 무한한 컨텐츠를 담은 세계를 시뮬레이션하는 것은 거의 불가능에 가깝지 않을까? 만약 그렇다면 굳이 꿈틀은 의미가 없고 내가봤을 때 그냥 llm들끼리 소통을 하거나(소통 방식 혹은 언어규범을 만드는지를 보는거지.) 우리의 3목적에 유사한 것을 구현해낼 수 있는 환경을 만들고 시각적으로 보고 싶네. 그리고 내말은 예를 들어 뉴런을 만든다고 치면 실제 뉴런을 구현하라는게 아니라 뉴런의 행동원리나 로직 등만 구현한 훨씬 값싼 무언가로 진행하자는 거야." → 처리됨(LLM 마을 제안, 사용자가 12:05에 고름)
- (11/29 12:05) "꿈틀 안에서, 옆에다가 한번 붙이고 실측해서 보고하는 걸 먼저 해보자. 꿈틀은 병행 애매하면 일단 이것부터 진행해줘." → 처리됨(메인·insight·research에 중계, 메인이 두 판 준비 끝) · 유료 호출 승인은 "결정 대기"
- (11/29 12:06) "research가 매우 중요할거야. 방대한 정보들을 하나하나 탐색(특히 사람에 관련된(왜냐하면 사람과 유사도가 높아야 하니깐) 수많은 과학적 내용들)을 한 뒤에 쓸모있는 것과 없는 것, 참고할 것들을 분류하고 암튼 잘 진행해야해. 모델은 claude중에서 목적을 이루기 위해 가장 적합한 모델 너가 알아서 사용해줘." → 처리됨(리서처 Opus·high `04a69e5`, 판정 색인 `llm-village-index.md`), 리서처는 남은 빈칸을 계속 채우는 중(1번)
1. **LLM 마을 (사용자 11/29 12:05 최우선)** — 메인이 `kkumteul/llm_village/`에 기호 판·이음매 판과 보기 화면을 다 만들었다. 진짜 호출은 0번이다. 사용자 답이 오면 메인(`kkumteul`)에 그대로 중계한다. 승인이면 메인이 키 안내(`wizard`)와 0단계를 진행한다. 리서처는 색인 세 갈래를 한 바퀴 돌았고(b13dec7·4034aac·fc625c2), 지금은 B3-7 "안 본 것"(Peterson 1993·Blurton Jones·Henrich 외 2006·Westbrook·Bottéro)을 잇는다. 막힌 미확인 넷은 다른 경로가 생기면. 노력도 맞춤(두 팔 모두 `low`, 코드가 강제)은 메인이 확인했다. insight는 기다리는 일 셋(sync-prey 둘째 판 반영 확인, ㄴ) 끼니 신호 버리는 세계 설계, LLM 마을 0단계 결과)이 있다.
2. **지금 구조**: 세션 넷 — 메인 `kkumteul`(Fable·high, 작업 폴더 `.claude/worktrees/night-2026-11-26`, 진행은 `sessions/handoff/kkumteul.md`), `kkumteul-announcement`(이 역할, opus·medium), `kkumteul-insight`(opus·medium, `--agent insight`), `kkumteul-research`(**opus·high**, `--agent researcher`, 11/29부터). 현황은 `ListAgents`와 `tmux capture-pane -p -t =<이름>:`(읽기만)로 본다. 다른 세션에 말 넣기는 `SendMessage`만. 규칙 A 일은 사용자에게. 기준 문서는 `docs/status.md`.
3. **리서처 파일 커밋(이 역할의 몫)**: 리서처는 Bash가 없다 → 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 고친 파일만 add·commit → fetch → rebase origin/main → push HEAD:main → main 폴더는 `git merge --ff-only origin/main`. 검사는 개인정보·API 키·env만(추가 줄에 grep). 리서처는 규칙상 메인에 직접 보내지 않는다 — 설계에 급한 것은 이 역할이 메인에 한 줄 중계.
4. **상주 세션 교대**: 교대 요청이 오면 `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-insight <레포> claude-opus-5-5 medium insight` / `wrap-spawn kkumteul-research <레포> claude-opus-5-5 high researcher` → `띄움:` 확인 → `ListAgents`로 새 ref 확인(옛 RC 행이 같은 이름으로 남아 있으면 `이름 [ref]`로 보낸다) → 할 일 전달.

## 결정 대기 (사용자)
- **LLM 마을 유료 API 0단계 승인 — 사용자 15:35 "ㅇㅇ ㄱㄱ"를 승인으로 읽고 메인에 중계함(해석 사용자께 밝힘, 키 발급 전엔 지출 없음). 남은 것: 사용자 키 발급.** 이전 경위: 메인이 12:5x·14:0x ET에 보고했고, 이 역할이 14:46에 다시 쉽게 정리해 드렸다. 추천안: 두 판의 0단계를 Haiku 5.5와 Sonnet 5.5로 나란히 돌린다. 상한은 합 $18이다. 그 뒤 잰 토큰으로 본판 비용을 다시 보고한다. 밖으로 나가는 것은 지시문과 합성 놀이 기록뿐이다. 승인이면 사용자가 지출 상한을 건 API 키를 발급한다. 답이 없으면 메인은 꿈틀 본 줄(P19 때 맞춤 자리)을 잇는다.

## 시작 때 확인
- `ListAgents` — `kkumteul` · `kkumteul-insight` · `kkumteul-research`가 보이는지(안 보이면 `tmux ls`)
- `git -C .claude/worktrees/research status --short` — 안 올린 raw 파일
- `grep -n '결정 대기' -A3 sessions/handoff/kkumteul.md` — 메인 쪽 LLM 마을 승인 상태
- 끝난 것: 리서처 모델 Opus·high `04a69e5` · LLM 마을 리서치 raw와 판정 색인("없음" 표·평판·마음 이론·도덕 감정·Haiku/Sonnet 5.5 지표 포함) `2fa4870`~`917c7b5` · 상주 세션 tmux(11/29)

## 교훈 (상황 → 찾을 곳)  — 교훈 파일 `archive/kkumteul-announcement-history.md`
- 밤샘 체인을 새로 걸 때, 체인이 멈췄는지 확인할 때 → grep -n '체인을 새로 걸\|체인이 멈췄는지\|/overnight' archive/kkumteul-announcement-history.md
- 다른 세션에 SendMessage "받는 곳"을 알릴 때, 세션 이름이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 서브에이전트 `tools` 제한을 정할 때 → grep -n 'tools`를 빼면' archive/kkumteul-announcement-history.md
- 에이전트 모델을 바꿀 때: `--agent`로 띄우면 `.claude/agents/<이름>.md` frontmatter의 `model:`이 있으니 그 파일도 같이 고친다(11/29) → 메모리 `kkumteul-session-model-and-tools`
- 메모리·CLAUDE.md로 올린 것: kkumteul-session-model-and-tools(research Opus·high)
