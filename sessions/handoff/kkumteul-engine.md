# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-11-30 02:3x ET — **이 세션(02:02 ET~)이 처음 쓴다.** 사용자 11/30 02:02 ET(announcement 중계 원문): "ㅇㅇ 병행은 ㄱㄱ. 본판 메인을 하는 애(fable)을 따로 해서 둘이 다르게 해도 괜찮을 것 같음. crew 수도 원하면 더 늘리고" → 메인이 둘로 나뉨: `kkumteul` = LLM 마을만 · **`kkumteul-engine` = 진화 시뮬레이션(엔진 판)만.** 도는 실험 없음.
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션 인지 — 속도·도구는 수단.** 이 세션은 Fable · 높음.

## 일하는 꼴
- **작업 폴더 `.claude/worktrees/engine` · 가지 `engine`**(origin/main을 따름). LLM 마을 메인의 작업 폴더(`night-2026-11-26`)와 `kkumteul/llm_village/` · 그 실행 · 유료 호출은 건드리지 않는다.
- 커밋 직전에 `git fetch origin && git rebase origin/main` → 커밋 → `git push origin HEAD:main`(고친 파일만 add).
- 같이 쓰는 파일(`docs/status.md` · `sessions/tasks.md`)은 엔진 판 칸만 고친다. 엔진 판의 기준 · 결과는 `sessions/develop/kkumteul-communication.md` 끝에 덧붙인다(기준 먼저 커밋 → 그 뒤에 읽거나 돌림).
- 실행 결과는 원래 폴더의 `runs/`(git에 안 올림). CPU 실험 칸은 이 세션이 쓴다 — 띄우기 전 `free -m | sed -n 2p; uptime`, 칸마다 메모리 상한(`memcap`), 동시 3~4칸까지.
- 방향 판단은 insight, 바깥 근거는 research(둘 다 SendMessage), 사용자께 올릴 결정은 announcement로. 손이 모자라면 서브에이전트, crew를 늘리려면 announcement에.
- 옛 본문은 메인 인수인계의 보관 파일 `sessions/handoff/archive/kkumteul-history.md`에 있다(아래 `<보관>`).

## 다음에 할 것 (위에서부터 · 묻지 않고 끝까지 — 사용자 11/29 11:30 "다 추천대로 · 작업 계속")
1. **P19 때 맞춤 줄(목표 ① — 관습의 발판)**
   - 끝: 손 팔 관문 둘 다 "못 가름"으로 닫음(develop 기록 "둘째 관문 결과"). 같은 꼴로 판만 늘려 다시 재지 않는다.
   - 끝(이 세션): **P20 첫 계단 경계 밀도 다시 읽기 — "못 가름 — 뭉침이 조금 늘다 만 꼴"**(develop 기록 끝 두 절 · status 관찰 칸). insight에 넘김 — 답을 기다리지 않고 아래로.
   - **다음: 침입 시험의 기준 절**(insight 추천 → grep -n '00:1x #V2\|00:1x #V3' <보관>). 시계 세계에 박자만 반 칸 민 손 계통을 소수로 넣어 같은 체크포인트에서 소수 몫 5% · 10% · 20~30% + 거꾸로 다수 + 덩어리 심기 대 흩어 심기. 판정은 "같은 덩어리 크기에서 다수 쪽과 소수 쪽의 1인당 증가율이 빈도에 따라 뒤집히는가". "흩어 심으면 줄고 덩어리면 버틴다"는 이 보상 꼴의 예상 그대로라 증거로 안 세고 예측에 넣는다. 끝 몫과 증가율 가운데 어느 것으로 판정할지는 씨앗 여럿으로 둘 다 재서 미리 적는다. 도구는 `wayfinder/stage2-4/sync_gate.py`(시험 `tests/test_sync_gate.py`)와 엔진 옵션 `sync_prey`(`kkumteul/animals.py`)에서 출발 — 시험 먼저.
   - 그 뒤(침입 시험이 "드물면 줄고 흔하면 버틴다"일 때): 뇌에 "최근 들은 신호의 이동 평균" 입력을 설정으로 켜고 끄기(→ grep -n '00:1x #V4' <보관>).
2. **버튼의 다음 계단(목표 ②)** — 끼니 신호를 통째로 버리면 손해가 큰 세계 설계 → 기준 → 300만 갈래. insight 메모(가짜 몫 사다리 0.25 · 1 · 4배 · "둘째 단서 없는 팔에서는 '가려서'가 원리상 안 선다"를 결과 전에) → grep -n '인수인계 1ㄹ 줄(2026-11-29 16:1x' <보관>.
3. **능력 사다리 눈금** — status에 눈금 한 절(아직 안 함) → <보관>의 "12:5x 줄 묶음".
4. 5바퀴의 안 잰 다섯(P41 붙박이 이웃 · P44 낯섦 감각부터 · 기준 먼저). 막히거나 더디면 `/develop 창의성`(사용자 11/29 02:10 허락).

## 시작 때 확인
- `git -C .claude/worktrees/engine log --oneline -3` · `git fetch origin` 뒤 main과의 차이
- `ListAgents` — `kkumteul`(LLM 마을 메인) · `kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research`
- `free -m | sed -n 2p; uptime` · `systemctl --user list-units --type=service --state=running | grep -i 'sync\|kkum\|c7'`(도는 실험)
- 시험: `python3 -m pytest -q`(전체 4~8분 · 메모리 상한 2G · 스레드 2). 엔진만 고쳤으면 LLM 마을 시험은 빼도 된다(`-k 'not llm_village'`).

## 막다른 길 (엔진 판 — 메인 인수인계의 것 가운데 추림)
- 손 팔 관문을 세기만 낮춰 다시 재기 → 몸이 안 묶여도 여섯 판 · 2 sd 잣대로 못 가른다. 판만 늘리지 않는다.
- 프로세스당 스레드를 늘려 빠르게 → 1 · 2스레드가 같다. 동시에 여러 개가 답.
- 쾌락 버튼을 "학습 켠/끈 갈래"로 견주기 → 학습률이 남은 계통은 그 장치가 꺼진 세계다.
- P20 첫 계단 기록(1만 스텝 줄의 쌍 통계)으로 조대화와 쓸림을 가르기 → 굳는 창이 4~13줄뿐이라 못 가른다. 가르려면 자리별 지도를 남기는 다시 돌리기(insight가 청할 때만).

## 교훈 (상황 → 찾을 곳)
- 메인 인수인계 `sessions/handoff/kkumteul.md`의 "교훈" 칸 가운데 엔진 줄(장부 시험 · 겨루기 · 오래 도는 실험 · 체크포인트 씨앗 바꿔 읽기 · 도는 중인 json 열기)을 그대로 따른다.
