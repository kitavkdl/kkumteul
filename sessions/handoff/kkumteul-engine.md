# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-11-30 02:35 ET · 둘째 엔진 세션(02:13~02:35 ET): P19 침입 시험의 기준 절 → insight 검토 반영 → 도구 · 시험 → **세기 사다리를 띄우고 교대**(02:31 ET에 띄움 · 약 10~15분). **사용자는 02:12부터 자는 중 — 묻지 말고 아래 차례를 끝까지.**
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 **진화 시뮬레이션(엔진 판) 전담.** LLM 마을은 메인 `kkumteul` 몫 — `kkumteul/llm_village/` · 그 실행 · 유료 호출 · 작업 폴더 `night-2026-11-26`은 건드리지 않는다. **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션 인지 — 속도·도구는 수단.** 이 세션은 Fable · 높음. 아래 `<보관>` = `sessions/handoff/archive/kkumteul-history.md`, `<기록>` = `sessions/develop/kkumteul-communication.md`.

## 일하는 꼴
- **작업 폴더 `.claude/worktrees/engine` · 가지 `engine`**(origin/main을 따름). 커밋 → `git fetch origin && git rebase origin/main` → `git push origin HEAD:main`(고친 파일만 add · 그냥 `git push`는 가지 이름이 달라 안 된다).
- 같이 쓰는 `docs/status.md` · `sessions/tasks.md`는 엔진 판 칸만. status 머리 줄은 LLM 메인도 고친다 — 충돌하면 양쪽 글을 다 살린다. 엔진 판의 기준 · 결과는 `<기록>` 끝에(기준 먼저 커밋 → 그 뒤에 읽거나 돌림).
- 실행 결과는 원래 폴더의 `runs/`. CPU 실험 칸은 이 세션 몫 — 띄우기 전 부하 · 메모리 확인, 칸마다 메모리 상한 2G · 스레드 1, 동시 3~4칸까지.
- 방향 판단은 insight, 바깥 근거는 research(SendMessage), 보고와 사용자께 올릴 결정은 announcement로.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없음 — 셋 다 announcement 중계 원문 · 기록 대조는 미확인)
- (11/30 02:12) "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 진행 중(아래 1~4를 묻지 않고 끝까지 · 사용자 판정이 꼭 필요한 것만 "결정 대기"에 쉬운 말로 · 규칙 A에 걸리는 것은 기다림 · 보고는 announcement로)
- (11/30 02:11) "필요하면 develop problem solving이나 creative thinking은 언제든 돌려도 됨." → 받아 둠(막히면 묻지 않고 `/develop 문제해결` · `/develop 창의성`. 문제해결은 바깥 모델에 보내니 전역 규칙 B·C의 세 줄은 그대로)
- (11/30 02:02) "ㅇㅇ 병행은 ㄱㄱ. 본판 메인을 하는 애(fable)을 따로 해서 둘이 다르게 해도 괜찮을 것 같음. crew 수도 원하면 더 늘리고" → 처리됨(엔진 전담 세션)
- (11/29 11:30 — 메인 인수인계에서) "실험 칸 동시에 여러개 돌려도 됨. … 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 진행 중(아래 1~4)
1. **P19 침입 시험(목표 ①의 발판 — 관습의 앞단)**: 기준 절과 고침 셋은 `<기록>` 맨 끝(grep -n 'P19 침입 시험 — 반 칸'). 도구 `wayfinder/stage2-4/sync_invade.py`(`run` · `select` · `judge`) · 시험 `tests/test_sync_invade.py`. 완료 기준 = 미리 적은 낱말 하나로 닫힘.
   - **ㄱ) 세기 사다리 읽기(도는 중)**: 유닛 `inv-ladder-00375` · `inv-ladder-00265` · `inv-ladder-001875`(이름표뿐 `lab-s10` × 시작 상태 여섯 × (200 + 8,000) · 가림 · 코드 사본 `runs/code-84c130b`). 셋 다 끝나면 `sync_invade.py select runs/sync-invade/ladder/*/lab-s10.json --json runs/sync-invade/ladder/select.json` — 조건 두 값만 읽는다. 결과 절을 `<기록>`에 적고 커밋. **"세기 없음"이면 줄을 닫고 insight에.** 사다리 json의 m · 몫은 본 실행 판정 뒤에만 연다.
   - **ㄴ) 본 실행**: 고른 세기로 19팔(`si.ARMS`)을 세 칸에 나눠 `run <시작 상태 여섯> --arms <팔들> --set sync_bite=<고른 값> --rep0 20 --blind --json-dir runs/sync-invade/i1`. 시작 상태 = `runs/sync-gate/starts/`의 1,201.0만 · 1,201.8만 · 1,202.6만 + `starts2/`의 1,203.4만 · 1,204.2만 · 1,205.0만(차례 그대로 — 판 20~25). 어림 40~60분(판 하나 약 75초). 코드 사본은 **최신 커밋으로 새로**(84c130b 뒤에 바뀐 것은 판정 낱말 · 서술값뿐이라 판 값은 같다). 띄우는 법은 스크래치패드에 스크립트를 써서 `bash`로(아래 교훈).
   - **ㄷ) 판정**: `judge runs/sync-invade/i1/*.json --json …/verdict.json` → 결과 절(예측 채점 포함) · `docs/status.md` 엔진 칸 · insight와 announcement에 보고. "드물면 준다"면 다음 수는 뇌에 "최근 들은 신호의 이동 평균" 입력(grep -n '00:1x #V4' <보관>) — 기준부터. 그 밖의 낱말이면 이 보상 꼴의 줄을 닫고 insight에(첫 후보 "먼저 운 개체만 받기").
   - 안 한 것: 도구를 일부러 망가뜨려 시험이 잡는지 보기 · 전체 시험(이 세션은 `test_sync_invade` 36 + `test_sync_gate` 65만 — 엔진 `kkumteul/`은 안 고침).
2. **버튼의 다음 계단(목표 ②)** — 끼니 신호를 통째로 버리면 손해가 큰 세계 설계 → 기준 → 300만 갈래. insight 메모 → grep -n '인수인계 1ㄹ 줄(2026-11-29 16:1x' <보관>.
3. **능력 사다리 눈금** — status에 눈금 한 절(안 함) → <보관>의 "12:5x 줄 묶음".
4. 5바퀴의 안 잰 다섯(P41 붙박이 이웃 · P44 낯섦 감각부터 · 기준 먼저).
5. 뒤로 둔 것(기록용): 본판 규범 결과의 경쟁 해석 "작은 무리의 정상"을 status 해석 칸에 아직 안 넣음 → grep -n '인수인계 1ㄴ-2 본문(2026-11-29 12:2x' <보관> · develop 실측 5단계(설정만 격자)는 규범 체인 뒤.

## 결정 대기 (사용자) — 막지 않음
- 매-비둘기 판을 지금 구조 판과 나란히 띄울지(지금은 차례로 · 나란히면 메모리 약 0.5GB 더). 차례 그대로가 기본.
- (디스크) 끝난 갈래 중간 체크포인트 약 19G — 11/26 안 지우기로 하심. 빠듯하면 다시 여쭘.
- 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)은 안 지운다(지우기는 사용자 확인 뒤).

## 막다른 길
- 손 팔 관문을 세기만 낮춰 다시 재기 → 몸이 안 묶여도 여섯 판 · 2 sd로 못 가른다. 판만 늘리지 않는다.
- 침입 시험의 주 값을 로짓으로 → 떠돌기만으로도 드문 쪽이 준 것처럼 치우친다(몫 그대로 쓴다 — 기준 절 3).
- P20 첫 계단 기록으로 조대화와 쓸림을 가르기 → 굳는 창이 4~13줄뿐이라 못 가른다. 다시 돌리기는 insight가 청할 때만.
- 프로세스당 스레드를 늘려 빠르게 → 1 · 2스레드가 같다. 동시에 여러 개가 답.
- 쾌락 버튼을 "학습 켠/끈 갈래"로 견주기 → 학습률이 남은 계통은 그 장치가 꺼진 세계다.
- 그 밖의 엔진 쪽 막다른 길 → `sessions/handoff/kkumteul.md` "막다른 길" 칸.

## 시작 때 확인
- `systemctl --user is-active inv-ladder-00375 inv-ladder-00265 inv-ladder-001875; ls runs/sync-invade/ladder/*/lab-s10.json`(원래 폴더에서) — 사다리가 끝났는가(json 안 판 여섯 · 로그 `<세기>.log`에 오류가 없는가)
- `git fetch origin && git log --oneline -3 origin/main` · `ListAgents`(`kkumteul` · `-announcement` · `-insight` · `-research`)
- `free -m | sed -n 2p; uptime` — 본 실행 세 칸을 얹기 전에
- 끝난 것: 침입 시험 기준 절(`734b2fc`) · insight 답 반영 + 도구 · 시험(`84c130b`) · 2축 검토 반영(규칙 0 · 명세 6 — 반영 4 · 기각 2)
- 끝난 것: P20 경계 밀도 다시 읽기(기준 `7d5d930` · 결과 `68be5d4` — "못 가름" · insight 동의)

## 교훈 (상황 → 찾을 곳)
- 시험 돌리는 법: 원래 폴더의 `.venv/bin/python -m pytest -q -p no:cacheprovider`(시스템 python3에는 pytest가 없다 · 메모리 상한 2G · 스레드 2 · 전체 4~8분) → grep -n '인수인계 4b 줄(2026-11-29 15:2x' <보관>
- 이 작업 폴더 세션에서 원래 폴더 경로가 든 긴 한 줄 명령이 막힐 때(경로의 `git` 글자 탓) → 스크래치패드에 스크립트로 써서 `bash <스크립트>`. 코드 사본은 `git archive -o <tar> <커밋>` 뒤 스크립트에서 푼다
- 기록에 시각을 적을 때(어림하지 말고 `TZ=America/New_York date`로) → grep -n '18:5x 둘째' <보관>
- 다른 세션이 청한 읽기를 다른 값으로 바꿔 잴 때(바꾼 것과 까닭을 기준 절에 먼저 밝힌다) → grep -n '2축 검토의 명세 축 지적' <기록>
- 비율 꼴 값을 견줄 때(분모가 작은 줄 · 창 크기가 다른 최댓값끼리 견주지 않는다) → grep -n 'p를 맞춘 비교' <기록>
- 장부 시험 · 겨루기 · 오래 도는 실험 · 씨앗 바꿔 읽기 · 도는 중인 json 열기 → `sessions/handoff/kkumteul.md` "교훈" 칸의 해당 줄
