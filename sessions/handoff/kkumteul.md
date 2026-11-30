# 꿈틀 인수인계
마지막 갱신: 2026-11-30 12:1x ET — **앞 세션(11:32~12:1x ET): 지어 둔 도구를 `scripts/llm-call`로 처음 불렀다(묶음 호출이 실제로 됨 · 승인 창 없음). 결과 — ① 제3자 항의 탐침 Sonnet "겨냥이 마을의 역사를 따른다" + "당위의 씨앗"(`T_own` 0.89 · 남의 마을 0.08 · 값 드는 반응 0 — 목표 ①의 첫 신호 · 12-11) ② 같은 탐침 Haiku "반응이 드묾"(0.04 · 12-10) ③ 반응 판 읽기 확인 셋 모두 문턱 아래 → 사슬 · 16-1 · 16-2 안 부르고 닫음(15-20) ④ 고참 팔 두 모델 "까닭은 안 묻는다"(18-13) ⑤ 배역 칸 두 모델 "안 갈림"(10-10). 문서 · status는 main에 있다(`0d8190f` · `ff173d5` · `6925d2b`). 누계 $31.26 → 약 $35 / $100. 둘째 채점 묶음 하나가 교대 때 돌고 있었다(1번).** 이 세션 기록 → grep -n '12:0x #AI1' <보관>
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **이 세션(`kkumteul`)은 LLM 마을(`kkumteul/llm_village/`)만 맡는다. 본판은 `kkumteul-engine` 몫(`sessions/handoff/kkumteul-engine.md`). `docs/status.md` · `docs/status-history.md` · `sessions/tasks.md`는 같이 쓰는 파일 — 제 칸만 고치고 커밋 전에 `git merge origin/main`(status.md 둘째 줄에는 날짜와 시각만 · 갱신 한 줄은 `docs/status-history.md` 맨 위에). CPU 실험 칸은 engine이 쓴다.** 작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26` — **시작하면 Bash로 `cd <작업 폴더>` 한 번(그 한 줄만)** 하고 거기서 일한다. 커밋하면 `git fetch origin && git merge origin/main` → `git push` → `git push origin HEAD:main`(밀리면 다시 합쳐 올린다). **원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다**(announcement가 나중에 origin/main에 맞춘다고 했다 · 인수인계와 보관의 같은 내용이 작업 폴더를 거쳐 origin/main에 올라가 있다). git은 `git -C <폴더>`로(`cd … && git`은 훅이 막는다). 인수인계 · 보관은 원래 폴더 판과 작업 폴더 판에 같은 내용을 쓴다. **실행 결과(`runs/llm_village/`)는 원래 폴더에만 있다** — 도구에 `--out <원래 폴더>/runs/llm_village`를 준다. 메인 세션 모델은 Fable·높음. 묻지 말고 끝까지. **`<보관>` = `sessions/handoff/archive/kkumteul-history.md`**(꼬리표는 시각까지 붙여 grep).
**운영 규칙 ①(사용자 11/30 11:03 — announcement 중계)**: 사용자는 announcement하고만 소통한다. 화면 브리핑은 한 줄이면 되고, **보고와 결재 요청은 announcement에 SendMessage로만**(배경을 얕게 아는 사람에게 설명하듯 쉽게). 리모트 컨트롤은 켜지 않는다.
**운영 규칙 ②(사용자 11/30 11:24 · 11:25 — 레포 `CLAUDE.md` "일하는 방식 — 결과 먼저" 절)**: **검토를 받지 않는다** — 2축 검토(wrap 때 포함) · insight 사전 검토 · 독립 검토 모두 없다(insight의 답을 기다리지 않는다). **판정은 느슨하게** — 방향이 한결같고 크기가 보이면 "약하게 있음", 아니면 "약하게 없음"으로 적고 다음으로. **지어 둔 도구를 먼저 돌리고, 결과를 보기 전에는 새 도구를 짓지 않는다.** 같은 줄에서 결론이 안 서면 두 번째에 닫는다. 남기는 것: 시험(pytest) · 에너지 장부 · `rng` 순서 · 공개 레포 비밀 확인.
**운영 규칙 ③(유료 호출)**: 사용자의 범위는 "누계 $100 안에서 알아서"(11/29 23:26 · 부른 뒤 보고). **유료 호출은 `scripts/llm-call`로만 부른다**(작업 폴더에서 · 첫 낱말이 `scripts/llm-call`인 한 줄 · 앞에 환경변수나 `cd … &&`를 붙이지 않는다 · 길면 백그라운드로). 승인 창이나 거절로 막히면 꼴을 바꿔 다시 부르지 않고 announcement에 알린다. **`status: budget` · 호출 0으로 끝나면 상한만 올려 다시 부른다**(폴더 상한은 누적 · 묶음은 최악 값을 잡아 둔다 — 셈법은 grep -n '12:0x #AI2' <보관>).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동) — 이 창에는 사용자가 친 말 없음(자동 교대 · announcement 중계로만 진행)
- 그 앞의 말(11/30 02:11 ~ 11:25 announcement 중계) → 모두 처리됨 · 원문은 grep -n '12:0x #AI3' <보관> · 더 앞은 '02:5x #K2'
★ **LLM 마을 — 이 세션의 일 전부.** 출발 설계 · 지킬 것 · 받아 둔 재료 → grep -n '00:5x #B22\|00:5x #B23\|인수인계 ★ 받아 둔 재료 줄' <보관>.
1. **둘째 채점("목적" · "정한 이" 칸 · 목표 ③)을 마저 읽는다.** 교대 때 Haiku 묶음이 돌고 있었다(원본 23폴더 · 폴더마다 묶음 하나씩 차례로). `pgrep -af seam_purpose`로 살아 있으면 기다리고, 없는데 `<원래 폴더>/runs/llm_village/purpose0-haiku55/`에 요약이 없으면 **같은 명령을 그대로 다시 부른다**(끝난 폴더는 건너뛰고 보낸 묶음은 이어받는다): `scripts/llm-call seam_purpose --name purpose0-haiku55 --out <원래 폴더>/runs/llm_village --sources seam0-haiku55 seam0-sonnet55 basket0-haiku55-near basket0-haiku55-forced basket0-sonnet55-near basket0-sonnet55-forced ceil-haiku55-day ceil-haiku55-field ceil-sonnet55-day ceil-sonnet55-field ceil10-haiku55 ceil10-sonnet55 spread0-haiku55-low spread0-haiku55-medium spread0-sonnet55-low spread1-haiku55-low persona0-haiku55-none persona0-haiku55-creature persona0-haiku55-person2 persona0-haiku55-person3 persona0-sonnet55-none persona0-sonnet55-creature persona0-sonnet55-person2 --backend anthropic --model claude-haiku-5-5 --effort low --batch --max-calls 700 --max-usd 1.5`. 결과는 설계 노트 2-15의 예측 일곱과 맞대어 결과 절(2-17)과 `docs/status.md` 제 칸에 적고 announcement에 한 줄. "정한 이가 오른다"가 나오면 그 글을 사람이 읽는다. 완료 기준: 결과 줄 하나와 누계.
2. **다음 판을 고른다 — 목표 ①, Sonnet 마을에서 "표시 · 막아서기가 실제로 몫을 바꾸는 꼴".** 탐침에서 Sonnet은 제 마을 약속을 어긴 쪽을 알아보고 표시했지만 값 드는 반응은 0이고 얼린 탐침이라 행동(㉢)이 없다. 후보 셋(메인의 생각 · 고르는 것은 메인 — insight의 답을 기다리지 않는다) → grep -n '12:0x #AI4' <보관>: ㉮ 17절 "예고 없는 유혹 한 번" ㉯ insight의 공유지 규칙 마을(grep -n '11:3x #AH4' <보관>) ㉰ **탐침의 고를 것에 값이 진짜인 칸만 보태 같은 얼린 마을에 다시 묻기(가장 싸다 · 탐침 도구 그대로 — 먼저 이것부터 보는 것을 권한다)**. 새로 짓는 일이므로 기준을 짧게 적고 값 어림을 announcement에 알린 뒤 부른다(Haiku는 바닥이라 Sonnet부터 · 한 판 $2 ~ $10 어림 — 추정). 완료 기준: 고른 꼴의 결과 줄 하나.
3. **닫은 줄(다시 열지 않는다)**: 반응 판 15절과 그 문 뒤의 16-1 권위 탐침 · 16-2 어긋남 사슬 · 16-3 · 16-4(읽기 확인이 세 번 문턱 아래 — 15-20) · 고참 팔 둘째 단계(18-13) · 배역 칸(10-10 — 값이 바닥에서 떨어지는 판이 서면 배역 팔 하나만 곁에) · 고참 팔 본 답 채점(서술값 · 안 부름). 목표 ③ 쪽은 "한 행동에 한 결과가 바로 붙는 굵은 꼴"이나 insight의 되감기 판(#AH4 추천 1)에서 다시 본다.
4. **본판(엔진 판) 줄은 `kkumteul-engine` 몫** — 손대지 않는다.
0j. 상주 세션(tmux 창 `kkumteul-announcement` · `-insight` · `-research` · `-engine`)과 0i. 안 지우는 시제품 폴더 · 기다림 루프 → grep -n '08:4x #AE5' <보관>. insight에 물을 때는 작업 폴더의 절대 경로와 줄 범위를 적는다(설계 노트만 읽는다).
4b. 시험(작업 폴더에서 · 코드를 고쳤을 때): `NUMBA_NUM_THREADS=2 ~/.local/bin/memcap --max 2G -- <원래 폴더>/.venv/bin/python -m pytest -q tests/ [-k llm_village]`(LLM 마을만 981개 약 1분 15초 · 전체는 약 5분). 이 세션은 코드를 안 고쳤다(문서만).

## 결정 대기 (사용자)
- 없음. (알려 둔 것 둘 — 키 파일 기본 자리 · 세션 이름과 역할 — 은 grep -n '12:0x #AI3\|00:5x #B18' <보관>)

## 막다른 길
- **막힌 유료 호출을 꼴을 바꿔 다시 부르기 · `scripts/llm-call` 밖의 길로 부르기** → 안 한다(announcement에 알린다). 상한만 올려 다시 부르는 것은 괜찮다.
- **반응 판 꼴을 더 쉽게 고쳐 세 번째로 묻기 · Haiku 사슬 부르기** → 안 한다(15-20 — Haiku 돌 셋 0.35 · 돌 둘 0.30 · Sonnet 0.50, 문턱 0.6 · 0.75 · 0.6).
- **Haiku 마을로 규범 쪽 판 열기** → 탐침에서 바닥(0.04)이다. Sonnet부터.
- 어긋남 사슬 · 고참 팔에서 접은 길 → grep -n '12:0x #AI3' <보관> · 그 밖 → '08:4x #AE7'

## 시작 때 확인
- `git -C <작업 폴더> fetch -q origin; git -C <작업 폴더> rev-list --left-right --count HEAD...origin/main` — 뒤 수가 0이 아니면 `git merge origin/main`
- `pgrep -af seam_purpose; ls <원래 폴더>/runs/llm_village/purpose0-haiku55 | tail -5` — 둘째 채점이 아직 도는지 · 요약이 생겼는지(1번)
- `scripts/llm-call spend | tail -1`(작업 폴더에서) — API 누계(약 $35 · "잡아 둔 것"이 쓴 값보다 크면 끊긴 묶음이 있다는 뜻 — 1번의 명령으로 이어받는다) · `ListAgents`
- 끝난 것(다시 안 한다): **유료 판 다섯의 결과 절 10-10 · 12-10 · 12-11 · 15-20 · 18-13 + status(`0d8190f` · `ff173d5`)** · `scripts/llm-call`(`143b8a0` · `f533e55`) → 그 앞은 grep -n '12:0x #AI3' <보관>

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 유료 판의 상한(폴더 누적 · 묶음의 잡아 두기 · `budget`으로 조용히 끝남) · 묶음 여럿을 같이 띄울 때 · status.md에 줄 넣을 자리 · status-history 부딪힘 → grep -n '12:0x #AI2' <보관>
- 조건으로 씨앗을 고를 때 · 한 번에 통과한 시험이 못 잡는 세 꼴 · Bash의 `cd`와 git → grep -n '11:2x #AH2' <보관>
- 설계의 조건을 가짜 개체로 먼저 세기 · 문 시험의 바탕 씨앗 수 → grep -n '11:0x #AG2' <보관>
- 그 앞의 교훈 줄(설계 세션의 답 · 대조 글 · 말투 그물 · 문턱 · 보기 화면 · git 등) → grep -n '09:0x #AF2\|08:4x #AE4\|08:2x #AD4\|08:1x #AC4\|08:4x #AE8' <보관>
