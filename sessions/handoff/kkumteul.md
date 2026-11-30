# 꿈틀 인수인계
마지막 갱신: 2026-11-30 11:3x ET — **앞 세션(11:11~11:3x ET): ① insight의 16-9 답 넷 + 둘째 답 셋을 어긋남 사슬 도구에 반영(사슬 씨앗 고르기 · 끝 아침 차례 · 분모 곁 수 · "바꿈 부족" · 꼬리표 바닥 · 시험 29개 · `63d5edb` · `e7da5f7` — 가짜 익힌 개체의 평균 바꿈 0.88 → 2.08) ② 유료 호출 통로 `scripts/llm-call`을 지음(`143b8a0` · 손질 `f533e55` · announcement가 읽고 "이상 없음") ③ `docs/status.md` 둘째 줄 이력을 `docs/status-history.md`로 옮김(`8744dc0`). LLM 마을 981개 통과 · 유료 호출 0 · 누계 $31.26 그대로 · 도는 것 없음.** 이 세션 기록 → grep -n '11:2x #AH1' <보관>
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **이 세션(`kkumteul`)은 LLM 마을(`kkumteul/llm_village/`)만 맡는다. 본판은 `kkumteul-engine` 몫(`sessions/handoff/kkumteul-engine.md`). `docs/status.md` · `sessions/tasks.md`는 같이 쓰는 파일 — 제 칸만 고치고 커밋 전에 `git merge origin/main`(status.md 둘째 줄에는 날짜와 시각만 · 갱신 한 줄은 `docs/status-history.md` 맨 위에). CPU 실험 칸은 engine이 쓴다.** 작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 거기에 커밋하면 `git fetch origin && git merge origin/main` → `git push` → `git push origin HEAD:main`(밀리면 다시 합쳐 올린다), 원래 폴더(main)는 `git merge --ff-only origin/main`(안 되면 그대로 둔다 — 지금 안 된다: 원래 폴더가 origin/main과 갈라져 있고 안 올라간 커밋 둘 — announcement의 `9d84239`와 이 인수인계 커밋 — 이 있다. 같이 밀지는 announcement에 물어 뒀다(11:3x) · 답 전에는 원래 폴더에서 push하지 않는다). git은 `git -C <폴더>`로(`cd … && git`은 훅이 막는다 · Bash에서 그냥 `cd`하면 세션의 자리가 옮겨진다). 인수인계 · 보관은 원래 폴더 판에 쓴다. **실행 결과(`runs/llm_village/`)는 원래 폴더에만 있다** — 도구에 `--out <원래 폴더>/runs/llm_village`를 준다. 메인 세션 모델은 Fable·높음. 묻지 말고 끝까지. **`<보관>` = `sessions/handoff/archive/kkumteul-history.md`**(꼬리표는 시각까지 붙여 grep).
**운영 규칙 ①(사용자 11/30 11:03 — announcement 중계)**: 사용자는 announcement하고만 소통한다. 화면 브리핑은 한 줄이면 되고, **보고와 결재 요청은 announcement에 SendMessage로만**(배경을 얕게 아는 사람에게 설명하듯 쉽게). 리모트 컨트롤은 켜지 않는다.
**운영 규칙 ②(사용자 11/30 11:24 · 11:25 — 레포 `CLAUDE.md` "일하는 방식 — 결과 먼저" 절 · 원문은 #AH1)**: **검토를 받지 않는다** — 2축 검토(wrap 때 포함) · insight 사전 검토 · 독립 검토 모두 없다(insight의 답을 기다리지 않는다). **판정은 느슨하게** — 방향이 한결같고 크기가 보이면 "약하게 있음", 아니면 "약하게 없음"으로 적고 다음으로. **지어 둔 도구를 먼저 돌리고, 결과를 보기 전에는 새 도구를 짓지 않는다.** 같은 줄에서 결론이 안 서면 두 번째에 닫는다. 남기는 것: 시험(pytest) · 에너지 장부 · `rng` 순서 · 공개 레포 비밀 확인.
**운영 규칙 ③(유료 호출)**: 사용자의 범위는 "누계 $100 안에서 알아서"(11/29 23:26 · 부른 뒤 보고)이고, 11/30 11:20 ET에 허용 규칙 `Bash(scripts/llm-call:*)` · `Bash(./scripts/llm-call:*)`가 원래 폴더와 작업 폴더의 `.claude/settings.local.json`에 들어갔다(앞 세션이 직접 확인 — 부르기 전에 다시 본다). **유료 호출은 `scripts/llm-call`로만 부른다.** 승인 창이나 거절로 막히면 꼴을 바꿔 다시 부르지 않고 announcement에 알린다.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동) — 이 창에는 사용자가 친 말 없음(자동 교대 · announcement 중계로만 진행)
- (11/30 11:24 · 11:25, announcement 중계 — 원문은 #AH1) 검토 폐지 · 판정 완화 → 처리됨(운영 규칙 ②)
- (11/30 11:16, announcement 중계 — 원문) "터미널에 명령도 쳤는데 유료호출을 왜 또 내가 쳐야하냐고" → 처리됨(`scripts/llm-call` · 운영 규칙 ③) · **호출은 아직(1번)**
- (11/30 11:03, announcement 중계 — 요지) announcement하고만 소통 → 처리됨(운영 규칙 ①)
- (11/30 10:48, announcement 중계 — 원문) "하던 작업 계속 진행" → 진행 중
- (11/30 02:12, announcement 중계 — 원문) "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 진행 중
- (11/30 02:11, announcement 중계 — 원문) "필요하면 develop problem solving이나 creative thinking은 언제든 돌려도 됨." → 받아 둠(바깥 모델에 보내기 직전 이유 · 범위 · 추정 토큰 세 줄)
- (11/30 02:11, announcement 중계 — 절약안 셋에 대한 답 원문) "ㅇㅇ 그렇게 해" → 진행 중(Haiku 먼저 · 묶음 호출 · 호출 수 미리 셈)
- 그 앞의 말(11/26 16:26 ~ 11/30 02:03) → grep -n '02:5x #K2' <보관>
★ **LLM 마을 — 이 세션의 일 전부.** 출발 설계 · 지킬 것 · 받아 둔 재료 → grep -n '00:5x #B22\|00:5x #B23\|인수인계 ★ 받아 둔 재료 줄' <보관>.
1. **다음 첫 일 — 지어 둔 도구를 `scripts/llm-call`로 차례로 부른다(announcement가 스크립트를 읽고 11:29 ET에 "이상 없음 · ㉡-2부터 부르라"고 알림).** 부르는 법 · 차례 → grep -n '11:2x #AH3' <보관>(첫 낱말이 `scripts/llm-call`인 한 줄 · 앞에 환경변수나 `cd … &&`를 붙이지 않는다 · 작업 폴더에서). 옛 명령 전문(모듈 · 인자 그대로 옮긴다) → grep -n '08:4x #AE5' <보관>, 고참 팔 → '08:2x #AD2' + 채점 상한 '09:0x #AF3'. 차례: ㉡-2 묶음 첫 시험(약 $0.08) → ㉢-2 제3자 항의 탐침(Haiku 약 $0.12 → Sonnet 약 $2.0) → ㉣-4 반응 판(읽기 확인 약 $0.03 → Haiku 사슬 약 $0.7) → ⓓ 둘째 채점(약 $0.2 ~ $0.4) → 고참 팔(Haiku 약 $0.03 → Sonnet 약 $0.35 + 본 답 채점 약 $0.5) → 반응 판이 서면 권위 탐침(Haiku 묶음 약 $0.1) → 문(`clash_gate`)이 열리면 어긋남 사슬(Haiku 약 $0.3) — 값은 모두 추정. **판마다 결과를 announcement에 짧게 보고하고, 판정은 느슨하게 적고 바로 다음 판으로.** 결과를 결과 문서와 `docs/status.md` 제 칸에 적는다. 실제 키 파일로는 아직 안 불러 봤다(첫 호출이 인증 오류면 #AH3의 길로). 완료 기준: 판마다 결과 줄 하나와 누계.
2. **새 도구(16-3 · 16-4 · 17절 · 고참 팔 둘째 단계 · 보기 화면)는 위 결과를 보기 전에는 짓지 않는다**(운영 규칙 ②). 구독 길은 접음(13절). **그다음 판의 후보(insight 11:3x — 되감기 판[목표 ③] · 공유지 규칙 마을[목표 ①]) → grep -n '11:3x #AH4' <보관>** — 1번의 결과를 본 뒤 메인이 고른다(insight의 답을 기다리지 않는다).
3. **본판(엔진 판) 줄은 `kkumteul-engine` 몫** — 손대지 않는다.
0j. 상주 세션(tmux 창 `kkumteul-announcement` · `-insight` · `-research` · `-engine`)과 0i. 안 지우는 시제품 폴더 · 기다림 루프 → grep -n '08:4x #AE5' <보관>. insight에 물을 때는 작업 폴더의 절대 경로와 줄 범위를 적는다(설계 노트만 읽는다).
4b. 시험(작업 폴더에서): `NUMBA_NUM_THREADS=2 ~/.local/bin/memcap --max 2G -- <원래 폴더>/.venv/bin/python -m pytest -q tests/ [-k llm_village]`(LLM 마을만 981개 약 1분 15초 · 전체는 약 5분).

## 결정 대기 (사용자)
- 없음(유료 호출은 운영 규칙 ③으로 풀림 — 막히면 announcement에 알린다).
- (알려 둠 · 답 없어도 됨) `scripts/llm-call`에 키 파일의 기본 자리를 "사용자 설정 폴더의 `kkumteul/anthropic.env`"로 적었다 — 메모의 "키 자리는 공개 레포에 안 적는다"와 맞대 보았고 개인 경로가 아니라 장부와 같은 관례라 그대로 뒀다(announcement도 괜찮다고 봄). 사용자가 싫다 하면 레포 밖 설정으로 뺀다.
- (11/29 답 드림 — 사용자 다음 말 대기) 세션 이름·역할 → grep -n '00:5x #B18' <보관>

## 막다른 길
- **막힌 유료 호출을 꼴을 바꿔 다시 부르기 · `scripts/llm-call` 밖의 길로 부르기** → 안 한다(announcement에 알린다).
- **어긋남 사슬: `self`만 조건 없이 자주 바꾸기 · 날 수를 30으로 늘리기 · 바뀐 개체만 분모로 삼기 · "어제 열매도 없던 아침"까지 겹치기 · 고르는 문턱을 셋으로 올리기(기울임이 커진다) · "바꿈 부족"일 때 2번 줄까지 접기** → 안 한다(16-9).
- **고참 팔: 7-7의 채점 기준 글에 칸 보태기 · "못 가름" 수를 "세계 밖" 수에 더하기 · 본 기준과 덧물음이 엇갈린 글을 옮겨 세기 · 제 설명 글 채점에 본 답 붙이기 · `provisional_line`을 결과로 옮기기** → 안 한다(18-11 · 18-12).
- 그 밖(고참 팔 · 쉬운 꼴 · 반응 판 · 옛 셋)의 전문 → grep -n '08:4x #AE7' <보관>

## 시작 때 확인
- `git -C <작업 폴더> fetch -q origin; git -C <작업 폴더> rev-list --left-right --count HEAD...origin/main` — 뒤 수가 0이 아니면 `git merge origin/main`
- `scripts/llm-call spend | tail -1`(작업 폴더에서) — API 누계($31.26이어야 한다 · 통로가 도는지도 같이 본다)
- `grep -n 'llm-call' <작업 폴더>/.claude/settings.local.json` — 허용 규칙이 그대로 있는지 · `ListAgents`
- 끝난 것(다시 안 한다): **`scripts/llm-call`(`143b8a0` · `f533e55`)** · **어긋남 사슬에 insight 답 넷 + 둘째 답 셋 반영(`63d5edb` · `e7da5f7`)** · 16-2 어긋남 사슬 도구 첫 판(`9c0aaa3`) → 그 앞은 grep -n '06:0x #V4\|06:1x #W4\|06:3x #X4\|06:5x #Y1\|07:1x #Z\|07:2x #AA\|07:5x #AB\|08:1x #AC\|08:2x #AD\|09:0x #AF\|11:0x #AG' <보관>

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 조건으로 씨앗을 고를 때(세계가 기운다) · 한 번에 통과한 시험이 못 잡는 세 꼴 · Bash의 `cd`와 git · 망가뜨리기를 임시 복사본에서 → grep -n '11:2x #AH2' <보관>
- 설계의 조건을 가짜 개체로 먼저 세기 · 문 시험의 바탕 씨앗 수 · 잡음 표의 판 수 → grep -n '11:0x #AG2' <보관>
- 설계 세션의 답을 받아 지을 때 · 두 수를 가르는 시험 · 설정으로 바뀌는 문턱과 저장 파일 → grep -n '09:0x #AF2' <보관>
- 일감을 묶어 보내는 고리 · 손으로 쓰는 대조 글 · 겹칠 수 있는 두 수 → grep -n '08:4x #AE4' <보관>
- 그 앞의 교훈 줄 열(말투 그물 · 쉬운 꼴 · 문턱 · 보기 화면 · 유료 호출 거절 · git 등) → grep -n '08:2x #AD4\|08:1x #AC4\|08:4x #AE8' <보관>
