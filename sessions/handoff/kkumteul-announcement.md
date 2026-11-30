# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 02:1x ET · 메인 둘로 나눔(kkumteul=LLM 마을 · kkumteul-engine=엔진 판) · 권한 파일 들어감 · 구독 길 접음(오염 610토큰) · API 절약안 승인 · 사용자 02:12 취침("알아서 쭉 진행")
요약: 꿈틀 상주 세션(메인 구현·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일 — 묻지 않고 한다(사용자 11/29 23:22).** 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 01:38) "구독으로 돌릴 수 있음? … api키는 유지하고 할거는 잘 마무리하고 구독으로 ㄱㄱ." → 처리됨(메인이 시험 → CLI로는 오염 약 610토큰을 못 걷어내 접음, 설계 노트 13절)
- (01:53) "일단 api로 계속 하고, 오염 안되게 가능하면 그때부터 … 구독으로" · "본판도 계속 병행하는게 나은게 맞아?" → 처리됨
- (01:54) 키 유출 알림 물음 → 처리됨(pushover는 secret-guard가 시험 파일 속 가짜 키 문자열 쓰기를 막은 경보 · 유출 아님 · 파일은 휴지통)
- (02:02) "병행은 ㄱㄱ. 본판 메인을 하는 애(fable)을 따로 해서 … crew 수도 원하면 더 늘리고" → 처리됨(`kkumteul-engine` Fable·high 띄움, 메모리 고침)
- (02:03) "api로 쭉 진행 … 좀 절약하거나 효율적으로 … api는 잔액이 그정도까지는 아니라서" → 처리됨(메인 비용 분석: Sonnet 85% · 절약안 셋, 02:11 "ㅇㅇ 그렇게 해")
- (02:06) Fable 노력도 중간 추천 물음 → 높음 유지("뭐 암튼 ㅇㅋ")
- (02:11) "필요하면 develop problem solving이나 creative thinking은 언제든 돌려도 됨." → 메인 둘에 중계(B·C 세 줄은 지킴)
- (02:12) "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 세션 넷에 중계. **아침에 밤사이 보고를 모아 브리핑할 것.**
- (02:12) 세션 중계문 호칭 지적 → 처리됨(SendMessage엔 대화 호칭, 공개 레포 글엔 '사용자' — 메모리 `honorific-in-session-messages`)
- 밤사이 한 일(02:13~02:21): engine 교대 1회(이어 감 확인) · 리서치 커밋 `c8670d0`(B5-8·B5-9) · `ac77227`(B6-15) · research 교대(할 일 B5-10 장례·애도 조건 넘김) · insight 교대(대기 · 기다리는 답: 번짐 재시험 · 12절 제3자 항의 · engine P19). insight는 이름이 둘로 보일 수 있다 — 이 기계 쪽 ref로 보낼 것.
0-1. **밤 지킴이(사용자 02:13 "안끊기는게 중요하다. 뭐 30분만에 멈췄습니다 이런거 안돼")** — 이 역할이 CronCreate로 20분마다(7·27·47분) 메인 둘의 tmux 화면을 보고, 멈춰 있으면 SendMessage로 깨운다. 세션 한정이라 **교대하면 새 세션이 바로 다시 건다**(사용자가 일어났다고 할 때까지).
1. **(끝) 원래 폴더 권한 파일** — 01:56 사용자가 넣음(레포 루트 `.claude/settings.local.json`).
2. **LLM 마을(사용자 최우선)** — API로 계속(구독은 오염 걷어낼 수 있을 때만). 절약안: Haiku 먼저 · 한 번 묻는 판은 Message Batches · 호출 수 미리 셈. 누계 $31.23(02:2x). 번짐 0단계는 도구 확인에서 멈춤(고침 안 insight 검토 중) · 배역 칸 채점 남음. 메인이 누계 $100 안에서 실행마다 `--max-usd`를 걸고 판단해 부른 뒤 보고(사용자 23:26 "누계만 100달러 설정하고 알아서 하라고 했잖아"). 다음 순서(insight 01:05 추천): 이음매 판 1순위 "근원에서 번지는 둘째 이음매"(외운 것으론 못 맞히고 원인을 세워야 다음 자리 적중, 첫 시험 $1 안팎 · medium 곁 팔) → 2순위 "혼자 보는 공책에 세계가 반응"(비교 팔 셋) · 기호 판: 제3자 항의 탐침(바탕값 95~100%라 차로만, A8) → 예고 없는 유혹. 지금 꼴 이음매 마을은 두 모델 모두 닫음. 보고가 오면 쉽게 정리하고 보기 아티팩트(기호 판 Ur8Ht3XYSERbTWaPN5DfJb · 이음매 판 SzH5rZWVJoemGd8pFzt5kK)를 `Artifact open`.
3. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을만, 작업 폴더 `.claude/worktrees/night-2026-11-26`) · 메인 `kkumteul-engine`(Fable·high, 진화 시뮬레이션만, 작업 폴더 `.claude/worktrees/engine`, 인수인계 `sessions/handoff/kkumteul-engine.md`, 11/30 02:02 사용자 지시로 띄움 — 다시 띄울 땐 `wrap-spawn kkumteul-engine <레포> claude-fable-5-2 high`), `kkumteul-announcement`(이 역할), `kkumteul-insight`(opus·medium), `kkumteul-research`(opus·high). 다른 세션에 말 넣기는 `SendMessage`만(같은 이름이 둘이면 이 기계 쪽 ref로). 메인은 교대 뒤 인수인계 자동 삽입을 못 받고 빈 입력창으로 멈출 때가 있다 — 화면을 보고 멈춰 있으면 SendMessage로 이어 가라고 한 줄.
4. **리서처 파일 커밋(이 역할의 몫)**: 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 고친 파일만 add·commit → fetch → rebase origin/main → push HEAD:main → main 폴더 `merge --ff-only origin/main`. 추가 줄에 키·env·로컬 경로·이메일 grep. `cd`로 작업 폴더에 들어가지 말 것(세션 작업 위치가 바뀐다). 끝나면 새 일을 줄 수 있다(목표 ② 쪽이 얇다).
5. **상주 세션 교대**: 요청 오면 안 올린 파일 확인 → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-insight <레포> claude-opus-5-5 medium insight` / `… kkumteul-research <레포> claude-opus-5-5 high researcher` → 앞 세션 할 일을 그대로 SendMessage.

## 결정 대기 (사용자)
- 없음(02:12 기준).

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
