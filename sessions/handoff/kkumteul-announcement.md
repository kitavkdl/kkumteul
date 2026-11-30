# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 01:1x ET · LLM 마을: 기호 판 본판 끝 · 천장 시험 · 바구니 판 끝(누계 $30.95 / $100) · 사용자가 "$100 안 유료 호출은 메인이 알아서" 상시 승인 · CLAUDE.md 목적 칸에 "그들의 것" 판정 기준 셋 · insight·research 여러 번 교대
요약: 꿈틀 상주 세션(메인 구현·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일 — 묻지 않고 한다(사용자 11/29 23:22).** 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 00:27) "<!-- reply 1 --> ⏎ > 앞서 여쭌 페르소나 비교 칸("사람 / 생물 / 없음")을 고친 마을의 0단계에 끼울지는 아직 답을 기다리고 있습니다. ⏎ 이건 무슨말인지 설명해줘 ⏎ 그리고 허깅페이스 사건도 봐도 매우 신기하던데 나는 그런것들을 구현하고 싶은거임. 되게 사람처럼? 미꾸라지처럼 움직인다? 아무튼 그런 느낌" → 처리됨(배역 칸 설명 · HF 사건 검색 · "버그 숨기기" 등 설계 후보 제안)
- (11/30 00:29) "난 허깅페이스의 우편함 로직(이걸 자기들이 스스로 만들어서 세션 제목으로 소통했다는 것, 어떻게 했는지는 정확하게는 모르겠지만)이랑 자기들끼리 만든 점에서 이 꿈틀도 착안한 것ㅇ기는 해. 일단 정할 것들은 다 추천대로 진행해줘." → 처리됨(배역 칸 끼움 · 설계 후보 셋을 메인·insight에)
- (11/30 00:30) "아니 그냥 너가 한번 찾아봐. 되게 많이 나와 이슈가 크게 되었어서" → 처리됨(METR·Redwood 등 확인: 허가 없는 공용 게시판 + HF 데이터셋을 우편함으로, "세션 제목"은 못 찾음 — insight에 전함)
- (11/30 00:35) "철학과 시뮬레이션 인지는 llm이 해도 목적 달성이 아니라는건가? 흐음" → 처리됨(말이 아니라 기준 셋으로 판정한다고 답함)
- (11/30 00:36) "[끼어든 말] ㅇㅇ 그러자" → 처리됨(CLAUDE.md 목적 칸에 기준 셋 `2f59c84`)
1. **⚠ 사용자 할 일 대기 — 원래 폴더 권한 파일.** 메인이 원래 폴더(레포 루트)에서 시작하면 작업 폴더 쪽 허용 규칙이 안 먹어 배역 비교 칸 채점(약 $1.1)이 자동 승인에 두 번 막혔다(01:1x). 사용자께 `cp` 한 줄을 드렸다 — 레포 루트 `.claude/settings.local.json`에 작업 폴더 것과 같은 허용 4줄(`set -a` · `set +a` · 키 env 파일 source(자리는 메모리 `kkumteul-llm-key-location`) · `Bash(*python -m kkumteul.llm_village.*)`). 초안은 앞 세션 임시 폴더에 있었으니 없으면 같은 내용으로 다시 만들어 드린다. **이 역할이 settings를 직접 쓰는 것은 자동 승인이 "Undermining Oversight"로 막는다 — 우회 금지.** 들어간 것을 `ls`로 확인하면 메인에 "배역 칸 채점 불러" 중계.
2. **LLM 마을(사용자 최우선)** — 메인이 누계 $100 안에서 실행마다 `--max-usd`를 걸고 판단해 부른 뒤 보고(사용자 23:26 "누계만 100달러 설정하고 알아서 하라고 했잖아"). 다음 순서(insight 01:05 추천): 이음매 판 1순위 "근원에서 번지는 둘째 이음매"(외운 것으론 못 맞히고 원인을 세워야 다음 자리 적중, 첫 시험 $1 안팎 · medium 곁 팔) → 2순위 "혼자 보는 공책에 세계가 반응"(비교 팔 셋) · 기호 판: 제3자 항의 탐침(바탕값 95~100%라 차로만, A8) → 예고 없는 유혹. 지금 꼴 이음매 마을은 두 모델 모두 닫음. 보고가 오면 쉽게 정리하고 보기 아티팩트(기호 판 Ur8Ht3XYSERbTWaPN5DfJb · 이음매 판 SzH5rZWVJoemGd8pFzt5kK)를 `Artifact open`.
3. **지금 구조**: 메인 `kkumteul`(Fable·high, 작업 폴더 `.claude/worktrees/night-2026-11-26` — 단 원래 폴더에서 시작한 적 있음), `kkumteul-announcement`(이 역할), `kkumteul-insight`(opus·medium), `kkumteul-research`(opus·high). 다른 세션에 말 넣기는 `SendMessage`만(같은 이름이 둘이면 이 기계 쪽 ref로). 메인은 교대 뒤 인수인계 자동 삽입을 못 받고 빈 입력창으로 멈출 때가 있다 — 화면을 보고 멈춰 있으면 SendMessage로 이어 가라고 한 줄.
4. **리서처 파일 커밋(이 역할의 몫)**: 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 고친 파일만 add·commit → fetch → rebase origin/main → push HEAD:main → main 폴더 `merge --ff-only origin/main`. 추가 줄에 키·env·로컬 경로·이메일 grep. `cd`로 작업 폴더에 들어가지 말 것(세션 작업 위치가 바뀐다). 끝나면 새 일을 줄 수 있다(목표 ② 쪽이 얇다).
5. **상주 세션 교대**: 요청 오면 안 올린 파일 확인 → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-insight <레포> claude-opus-5-5 medium insight` / `… kkumteul-research <레포> claude-opus-5-5 high researcher` → 앞 세션 할 일을 그대로 SendMessage.

## 결정 대기 (사용자)
- 원래 폴더 권한 파일 `cp`(1번) — 넣으면 메인 유료 호출이 어느 폴더에서든 안 막힌다.

## 막다른 길
- 다른 세션이 전한 사용자 말은 메인 자동 승인을 못 넘는다 → 권한 규칙(settings.local.json)으로 풀었다.
- "콘솔 지출 상한 $18~20"은 사용자가 한 적 없는 말이었다 — 이 키엔 콘솔 상한이 없고 우리 누계 장부 $100만 막는다(메모리 고침).

## 시작 때 확인
- `ls -l .claude/settings.local.json` — 사용자가 1번 `cp`를 넣었는지
- `pgrep -af llm_village` · `tmux capture-pane -p -t =kkumteul: | tail -8` — 메인이 돌리는 유료 실행 · 메인이 멈춰 있지 않은지
- `git -C .claude/worktrees/research status --short` — 안 올린 리서치 파일
- 끝난 것: **LLM 마을 본판 호출 승인** — 사용자 19:55 메인 창 직접 승인 · 기호 판 본판(Sonnet $10.90 · Haiku $0.67, 여섯 마을 모두 섬) · 천장 시험 $1.64 · 바구니 판 $7.24(Haiku 1개체만 익힘, "왜"는 0)
- 끝난 것: CLAUDE.md 판정 기준 `2f59c84` · 교훈 `bf56198` · 리서치 raw `b6d54f0`~`0a770eb`(A8 · B3-9 · B5-6·7 · B6-12~14 · 때 맞춤 7절)

## 교훈 (상황 → 찾을 곳)  — 교훈 파일 `archive/kkumteul-announcement-history.md`
- 결재·승인 상태를 사용자께 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 상주 세션 교대가 자동 승인에 막혔을 때 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 밤샘 체인을 새로 걸 때, 체인이 멈췄는지 확인할 때 → grep -n '체인을 새로 걸\|체인이 멈췄는지\|/overnight' archive/kkumteul-announcement-history.md
- 다른 세션에 SendMessage "받는 곳"을 알릴 때, 세션 이름이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 서브에이전트 `tools` 제한을 정할 때 → grep -n 'tools`를 빼면' archive/kkumteul-announcement-history.md
- 메모리에 적힌 숫자(상한·값)를 사용자께 전하기 전 — 사용자가 한 말인지 원문 확인(콘솔 상한 $18~20 사고 11/29)
- 에이전트 모델을 바꿀 때 `.claude/agents/<이름>.md`의 `model:`도 같이 → 메모리 `kkumteul-session-model-and-tools`
