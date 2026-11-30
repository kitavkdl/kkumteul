# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-11-30 03:15 ET · 넷째 엔진 세션(02:52~03:15 ET): 버튼 관문 도구 `meal_value.py`를 지음 → **관문 첫 줄의 첫 칸을 띄움**(03:07 ET) → 교대. P19 본 실행 세 칸은 아직 도는 중(03:37쯤 끝). **사용자는 02:12부터 자는 중 — 묻지 말고 끝까지.**
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 **진화 시뮬레이션(엔진 판) 전담.** LLM 마을은 메인 `kkumteul` 몫 — `kkumteul/llm_village/` · 그 실행 · 유료 호출 · 작업 폴더 `night-2026-11-26`은 안 건드린다. **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션 인지 — 속도·도구는 수단.** 이 세션은 Fable · 높음. 아래 `<보관>` = `sessions/handoff/archive/kkumteul-history.md`, `<기록>` = `sessions/develop/kkumteul-communication.md`.

## 일하는 꼴
- **작업 폴더 `.claude/worktrees/engine` · 가지 `engine`**(origin/main을 따름). 커밋 → `git fetch origin && git rebase origin/main` → `git push origin HEAD:main`(고친 파일만 add).
- 같이 쓰는 `docs/status.md` · `sessions/tasks.md`는 엔진 판 칸만(충돌하면 양쪽 글을 다 살린다). 엔진 판의 기준 · 결과는 `<기록>` 끝에(기준 먼저 커밋 → 그 뒤에 읽거나 돌림).
- 실행 결과는 원래 폴더의 `runs/`. CPU 실험 칸은 이 세션 몫 — 띄우기 전 부하 · 메모리 확인, 칸마다 메모리 상한 2G · 스레드 1(칸 하나 약 1.2~1.3G), 동시 3~4칸까지.
- 방향 판단은 insight, 바깥 근거는 research(SendMessage), 보고와 사용자께 올릴 결정은 announcement로.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없음 — 모두 announcement 중계 원문 · 기록 대조는 미확인)
- (11/30 02:12) "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 진행 중(아래 1~4를 묻지 않고 끝까지 · 규칙 A는 기다림 · 보고는 announcement로)
- (11/30 02:11) "필요하면 develop problem solving이나 creative thinking은 언제든 돌려도 됨." → 받아 둠(막히면 `/develop` · 바깥 모델에 보낼 때는 전역 규칙 B·C 그대로)
- (11/30 02:02) "ㅇㅇ 병행은 ㄱㄱ. 본판 메인을 하는 애(fable)을 따로 해서 둘이 다르게 해도 괜찮을 것 같음. crew 수도 원하면 더 늘리고" → 처리됨(엔진 전담 세션)
- (11/29 11:30 — 메인 인수인계에서) "실험 칸 동시에 여러개 돌려도 됨. … 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 진행 중(아래 1~4)
1. **P19 침입 시험(목표 ①의 발판 — 관습의 앞단)**: 기준 절(grep -n 'P19 침입 시험 — 반 칸' <기록>). 도구 `wayfinder/stage2-4/sync_invade.py`. 완료 기준 = 미리 적은 낱말 하나로 닫힘.
   - **ㄴ) 본 실행(도는 중)**: 유닛 `inv-i1-1~3`(세기 0.0375 · 19팔 × 판 20~25 · 가림 · 코드 사본 `runs/code-bc2feee` · 결과 `runs/sync-invade/i1/<팔>.json`). json은 판마다 새로 쓰인다 — 개수 19로는 "끝"이 아니다(유닛이 다 inactive여야).
   - **ㄷ) 판정(셋이 다 끝난 뒤 한 번만)**: `PYTHONPATH=<작업 폴더>`로 `.venv/bin/python wayfinder/stage2-4/sync_invade.py judge runs/sync-invade/i1/*.json --json runs/sync-invade/i1/verdict.json`(json 19 · 팔마다 판 여섯인지 먼저) → 결과 절(예측 채점 · 떠돌기 잣대 · 덩어리 서술 · **표준오차 기준 t(평균 ÷ (sd ÷ √6))를 서술값으로 나란히 — "못 가름"은 "효과 0"이 아니다 · 낱말은 그대로**) · `docs/status.md` 엔진 칸과 머리 줄 · insight와 announcement에 보고. 그 뒤에야 사다리 json의 m을 연다. "드물면 준다"면 다음 수는 뇌에 "최근 들은 신호의 이동 평균" 입력(grep -n '00:1x #V4' <보관>) — 기준부터. 그 밖이면 이 보상 꼴의 줄을 닫고 insight에(첫 후보 "먼저 운 개체만 받기").
2. **버튼의 다음 계단 · 0단계 손 관문(목표 ②)**: 기준 · 고침 ㄱ~ㅅ · 도구가 메운 구석 ㉠~㉫(grep -n '버튼의 다음 계단 — 끼니 신호를' <기록>부터 끝까지). 도구 `wayfinder/stage2-4/meal_value.py`(`run` · `judge`) · 시험 `tests/test_meal_value.py`. 완료 기준 = 관문의 낱말 하나.
   - **첫 줄(72판 · 판 약 70초)**: 유닛 `mv-g1-a`(W0 · W1 · W2)가 03:07 ET부터 도는 중. **남은 두 칸은 P19 세 칸이 끝난 뒤 띄운다**: `memcap --bg mv-g1-b --log <원래 폴더>/runs/meal-value/g1/mv-g1-b.log --max 2G -E NUMBA_NUM_THREADS -E OPENBLAS_NUM_THREADS -E PYTHONPATH -- env -C <원래 폴더>/runs/code-0c16736 nice <원래 폴더>/.venv/bin/python wayfinder/stage2-4/meal_value.py run <원래 폴더>/runs/world4/checkpoints/ckpt_000089611957.npz --worlds W3,W5 --arms lab,mute --blind --json-dir <원래 폴더>/runs/meal-value/g1`(스레드 둘 다 1 · PYTHONPATH = 코드 사본 — 판정은 고친 작업 폴더의 도구로) · `mv-g1-c`는 `--worlds W4`.
   - **판정**: 세 유닛이 다 끝나면 `meal_value.py judge runs/meal-value/g1/*/*.json --json runs/meal-value/g1/verdict1.json` 한 번. "값이 선다(W\*) — 둘째 줄 미완"이면 둘째 줄(`--worlds <W*>,W0 --arms fake-0.25,fake-1,fake-4,fake-16,fake-64` — 60판 · 두세 칸으로) → 같은 judge를 한 번 더(`verdict2.json`) → 결과 절(예측 채점 · r0 · 개체 수 · 출생 서술 · insight ㄱ · ㄴ 줄) · status · insight · announcement. "설정만으로는 안 섬"이면 이 길을 닫고 지도를 insight에. 진화 갈래는 "덫도 선다 — 진화 갈래를 연다"일 때만, 기준을 따로 적고 insight 검토 뒤에.
3. 5바퀴의 안 잰 다섯(P41 붙박이 이웃 · P44 낯섦 감각부터 · 기준 먼저).
4. 뒤로 둔 것(기록용): 본판 규범 결과의 경쟁 해석 "작은 무리의 정상"을 status 해석 칸에 아직 안 넣음 → grep -n '인수인계 1ㄴ-2 본문(2026-11-29 12:2x' <보관> · develop 실측 5단계는 규범 체인 뒤 · P43 자기 신호 메아리 시험(안 돌림) · `sync_invade` 변이 시험 · 전체 시험(안 함).

## 결정 대기 (사용자) — 막지 않음
- **버튼 다음 계단의 진화 갈래 크기**: 관문이 서면 여덟 갈래(가짜 몫 셋 + 대조 × 씨앗 둘) × 300만 스텝(네 칸으로 이틀 안팎)을 돌리려 한다. 11/29에 "추천대로" 하신 것은 갈래 넷 · 하루 안팎 — 답이 없으면 그 크기로 먼저 띄우고 여덟으로 늘릴지는 여쭌다.
- 매-비둘기 판을 지금 구조 판과 나란히 띄울지(나란히면 메모리 약 0.5GB 더). 차례 그대로가 기본.
- (디스크) 끝난 갈래 중간 체크포인트 약 19G — 11/26 안 지우기로 하심(빠듯하면 다시 여쭘). 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)도 사용자 확인 전에는 안 지운다.

## 막다른 길
- 손 팔 관문을 세기만 낮춰 다시 재기 → 못 가른다. 판만 늘리지 않는다.
- 침입 시험의 주 값을 로짓으로 → 떠돌기만으로도 치우친다(몫 그대로).
- 버튼 사다리를 진짜의 0.25 · 1 · 4배로만 → 속는 손해가 선택 눈금 아래라 못 읽는다(64배까지).
- P20 첫 계단 기록으로 조대화와 쓸림을 가르기 → 굳는 창이 4~13줄뿐(다시 돌리기는 insight가 청할 때만).
- 프로세스당 스레드를 늘려 빠르게 → 1 · 2스레드가 같다. 동시에 여러 개가 답.
- 쾌락 버튼을 "학습 켠/끈 갈래"로 견주기 → 학습률이 남은 계통은 그 장치가 꺼진 세계다. 그 밖은 `sessions/handoff/kkumteul.md` "막다른 길" 칸.

## 시작 때 확인
- `systemctl --user is-active inv-i1-1 inv-i1-2 inv-i1-3 mv-g1-a` + 원래 폴더 `runs/sync-invade/i1/slot*.log` · `runs/meal-value/g1/*.log`의 끝 줄과 오류 줄(json은 `judge`로만 연다)
- `git fetch origin && git log --oneline -3 origin/main` · `ListAgents`(`kkumteul` · `-announcement` · `-insight` · `-research`)
- `free -m | sed -n 2p; uptime` — 칸을 얹기 전에(코어 12)
- 끝난 것: 세기 사다리 0.0375(`0425c35`) · 능력 사다리 눈금 절(`778d66c`) · 버튼 기준 초안(`7f898f2`)
- 끝난 것: 관문 도구(시험 24 · 변이 열둘 잡음) + 메운 구석(`0c16736`) · 첫 줄 띄움(`d176acf`) · 2축 검토 반영(㉨~㉫)

## 교훈 (상황 → 찾을 곳)
- 시험 돌리는 법: 원래 폴더의 `.venv/bin/python -m pytest -q -p no:cacheprovider`(메모리 상한 2G · 스레드 2 · 전체 4~8분) → grep -n '인수인계 4b 줄(2026-11-29 15:2x' <보관>
- 이 작업 폴더 세션에서 원래 폴더 경로가 든 명령이 다른 것과 묶이면 막힌다(`;` · `&&` · `cd` · `git -C` · `git archive -o <원래 폴더>`) → 스크래치패드에 스크립트로 써서 `bash <스크립트>` 한 줄로. 코드 사본은 `git archive -o <스크래치>/<tar> <커밋>`(단독 명령) 뒤 스크립트에서 `runs/code-<커밋>`에 푼다.
- 새 코드 사본의 첫 실행은 numba 컴파일로 200초쯤 더 든다 → 한 칸을 먼저 띄워 캐시가 생긴 뒤 나머지를 띄운다. world4 체크포인트는 `runs/world4/checkpoints/` 아래.
- 오래 도는 유닛은 배경 Bash의 `until … sleep` 한 줄로 기다리고 그사이 다음 일 · 기록의 시각은 `TZ=America/New_York date`로 → grep -n '18:5x 둘째' <보관>
- 청한 읽기를 다른 값으로 바꿔 잴 때 → grep -n '2축 검토의 명세 축 지적' <기록> · 비율 꼴 값을 견줄 때 → grep -n 'p를 맞춘 비교' <기록>
- 장부 시험 · 겨루기 · 오래 도는 실험 · 씨앗 바꿔 읽기 · 도는 중인 json 열기 → `sessions/handoff/kkumteul.md` "교훈" 칸
