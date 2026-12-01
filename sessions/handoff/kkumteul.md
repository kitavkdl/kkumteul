# 꿈틀 인수인계
마지막 갱신: 2026-12-01 00:4x ET · LLM 마을 주민의 몸 층과 모닥불 마을을 지어 올림(유료 호출 0) · 인수인계를 줄임(옛 전문 → grep -n '00:4x #BD2' <보관>)
요약: 세계 시뮬레이션 꿈틀(공개 레포 — 글에는 "사용자"). 최종 목표 셋은 순서대로(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 · `CLAUDE.md`). **이 세션(`kkumteul`)은 LLM 마을(`kkumteul/llm_village/`)을 맡고, 본판은 `kkumteul-engine` 몫(맡긴 조각만 손댄다).** 작업 가지 `night/2026-11-26-kkumteul` · 작업 폴더 `.claude/worktrees/night-2026-11-26` — 시작하면 Bash로 `cd <작업 폴더>` 한 번. 커밋하면 `git fetch origin && git merge origin/main` → `git push` → `git push origin HEAD:main`. **원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다.** 인수인계 · 보관은 두 폴더에 같은 내용(wrap-close는 원래 폴더 판을 받는다 · 6,000자 안). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(통째로 읽지 않고 `grep -n` · `sed -n`). 실행 결과는 원래 폴더의 `runs/llm_village/`에만(`--out`으로 준다).
운영 규칙(전문은 #BD2): ① 사용자는 announcement하고만 소통한다 — 보고 · 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉽게 풀어서) · 막히면 바로 알린다 ② 검토를 받지 않는다(2축 포함) · 판정은 느슨하게 · 지어 둔 도구를 먼저 돌린다 ③ **유료 호출은 닫혀 있다(사용자 11/30 17:04 "멈춰")** — 열린 것은 몸 층의 코드 · 시험뿐. 첫 유료 판은 안 · 값을 announcement에 보내 확인을 받은 뒤에만(`scripts/llm-call`로만 · 누계 $87.87 / 상한 $100) ④ 한 세션에 한 판 — 시작 때 읽기만으로 맥락 12만이 찬다.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없다 · announcement 중계 · 원문 전부는 #BD2의 0번):
- (11/30 17:34) "아니 애초에 감각기관을 다 줘야할 것 같은데. … 근육의 움직임이나 그런것들은 뇌에서 무조건 되게 하고 호르몬도 마찬가지고 자신의 리소스를 소모하는 걸로 … 본판이랑 llm 둘다 포함해서" → 처리됨(본판 물결 1 `084621a` · LLM 마을 몸 층 `df9dfd9`)
- (11/30 17:38) "아니 뇌에 생물학 지식을 넣으라는게 아니라 생물학 관련 내용들을 참고해서 뇌를 시뮬레이션하라는거야" → 지킴(지시문에 생물학 낱말 없음 — 시험이 본다)
- (11/30 17:39) "호르몬, 근육은 진짜 단순하게 얘기만 한거고 뇌가 쓰는 부분이 그거 말고도 엄청나게 많잖아 그걸 가능한 다 해야한다는거임." → 처리됨(위 · 아픔 · 잠 · 추위 · 놀람 · 기억 · 주의까지) / 더할 것은 2번
- (11/30 17:49) "뇌는 린하게 하지 않아도 완전 제대로 … 다른애들은 빠르게 해도 뇌는 제대로" → 뇌 설계는 engine 몫(`docs/superpowers/specs/2026-11-30-brain-design.md`)
- (11/30 17:04) "멈춰" → 지킴(유료 호출 0)
1. **첫 일 — engine이 청한 본판 몸 쪽 감각 다섯(engine 12/01 00:13: "지금 지어 달라 · 급하지는 않다").** 근거는 뇌 설계 문서 5.2 · 8.0 · 8.1 · 14절. ① 개체마다 다른 무늬 서명(8 ~ 12차원 · 발생 때 개체별 잡음 · 잡음 크기도 유전 · 멀수록 흐려짐) ② 닿음 · 아픔이 들어온 방위(눈금은 `vision_sectors`와 같게) ③ 표정 색(통증 · 두려움 · 공격 각성이 겉으로 새는 칸) ④ 통증의 양 · 잃은 에너지(꼬리표가 아니라 양) ⑤ 든 것 · 에너지 변화의 감각. 조절물질 일곱 · `body_gate`는 뺀다(engine이 했다). **손대는 파일은 `kkumteul/body.py` · `config.py`의 "몸 2.0" 절 · `tests/test_body.py`(+ 꼭 필요하면 `world.py`의 몸 갈고리)뿐 — `brain2*.py` · `brain2_*` 설정 · `tests/test_brain2_*.py`는 건드리지 않는다.** 새 저장 필드는 기본값 0 + `HASH_DEFAULTS` · 스위치 기본 꺼짐(꺼진 세계의 고정 해시 그대로) · `rng` 용도는 맨 뒤 · 장부 잔차 0 · 새 감각은 개체별 배열로 세계 상태에(뇌 배선은 engine). 완료 기준: 고친 시험 통과 → 커밋 · push → 커밋 번호를 `kkumteul-engine`에 SendMessage. 짓는 법 → grep -n '18:3x #BC1' <보관>(명세를 정한 뒤 서브에이전트 하나에 · `NUMBA_NUM_THREADS=2` · `memcap` · 파이썬 pid를 기다린다).
2. **LLM 마을 몸 층 — 지음(다시 짓지 않는다) · 남은 것 둘.** 지은 것: `kkumteul/llm_village/body.py` · `hearth.py` · `config.py`의 `BodyConfig` · `HearthConfig` · `fake.py`의 `HearthFake` · `tests/test_llm_village_hearth.py`(8개 · 1초) · 설계 노트 39절(꼴 · 셈 · 읽는 법) · 세션 기록 → grep -n '00:3x #BD1' <보관>. ㉮ 셈 다듬기(무료): `taker` 하나에 넷이 제 몫만 패는 마을이 "춥지만 산다"가 안 된다(추운 밤 1 / 12) — `chop_rate` · `fire_need`를 맞춰 가짜 `share` × `taker`에서 추운 밤이 절반쯤 되게. ㉯ 유료 판의 안 · 값을 announcement에 올린다: 팔 셋(몸 × `taker` · 몸 × `giver` · `--no-body --arms taker`) · 팔 하나 60 ~ 80호출 · 값은 `anthropic_backend`의 값표로 다시 어림(앞 어림 팔 하나 약 $2.5 · 남은 $12.13). 더할 후보(안 지음): 빼앗기 · 생각의 값 · 표정 색.
3. (미룸 — ①이 선 뒤) 얼린 마을의 저녁 대화 · 옛 후보 → #BD2의 2번. 세워 둔 옛 후보(`trust` 등)는 부르지 않는다.

## 결정 대기 (사용자)
- 없음(2번 ㉯의 안 · 값을 올리기 전에는 올릴 것이 없다).

## 막다른 길
- 확인 없이 유료 판 부르기 · 막힌 호출을 꼴을 바꿔 다시 하기 → 안 한다(announcement에 알린다).
- 지시문에 생물학 설명 넣기 → 안 한다(사용자 17:38).
- ② · ③을 노린 판을 ①이 서기 전에 부르기 · 관습 · 신호 맞추기를 성과로 올리기 → 안 한다(사용자 16:00 · 16:03).
- `gifts` · `commons`를 칸만 바꿔 다시 부르기 · 값이 안 드는 끊음이나 혼자서는 안 통하는 벌을 기다리기 → 안 선다(36-4 · 37-4).
- 그 밖에 닫은 줄 · 접은 길 전부 → #BD2의 "닫은 줄" · "막다른 길".

## 시작 때 확인
- `git fetch -q origin; git rev-list --left-right --count HEAD...origin/main`(작업 폴더에서) — 뒤 수가 0이 아니면 `git merge origin/main`
- `scripts/llm-call spend | tail -1` — API 누계(약 $87.87) · `ListAgents`
- `pgrep -af 'llm_village' | grep -v pgrep | head -3 || echo '(없음)'` — 남은 유료 호출이 없는지
- 끝난 것: LLM 마을 몸 층 · 모닥불 마을(`df9dfd9`) · 엔진 몸 2.0 물결 1(`084621a`) · 안 A · B 읽기와 안 C 짓기(36 ~ 38절)

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 시작 때 읽기로 맥락이 찬다 · 지시문에 "벌"이 든 낱말을 피한다 → grep -n '00:3x #BD1' <보관>
- 엔진 코드는 서브에이전트에 맡겨 짓는다 · 설정 칸 수를 못 늘릴 때의 길 → grep -n '18:3x #BC1' <보관>
- 시험은 파이썬 pid를 기다린다 → grep -n '17:5x #BB1' <보관>
- 그 앞의 교훈 줄 전부(벌 · 말길 · 끊음 · insight 답의 때 등) → grep -n '00:4x #BD2' <보관> 뒤 그 절의 "교훈" 칸
