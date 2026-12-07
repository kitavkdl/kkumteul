# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 10:45 ET · 열일곱째 세션: 눈 가림 · 잠 잇기 스위치를 main에 push(2b01365) · 다음은 ③
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. 겹치는 파일은 engine과 먼저 맞춘다. 무거운 작업은 공용 잠금(`kk-py.lock`, 임시 폴더)으로 한 번에 하나. **새 긴 판은 띄우지 않는다**(12/07 06:05 도는 판 셋 모두 끔). 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/07 06:32 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(announcement 지시는 아래)
1. **③ 무뎌짐 · 흐린 기억 · 잠 복기** — 아직 시작 전. 지시 원문 `sessions/handoff/kkumteul-engine2-tasks.md` ③을 읽는다.
   - 다음 한 걸음: 짧은 설계 요약을 announcement에(첫 줄에 "목표 셋 가운데 무엇에 닿는가") → 승인 안 기다리고 1번(동작 무뎌짐)부터.
   - 완료 기준: 스위치(기본 꺼짐) · 끄면 옛 해시 그대로 · 전체 pytest · push · status.md · 보고.
2. **상구 역효과(열린 물음 · announcement 판단 대기, ③보다 앞세우지 않는다)**: 가림 스위치를 켜면 배고픈 어른이 상구로 먹이를 잡는 몫이 0.079 → 0.031. 까닭은 추정(같은 칸에 개체도 보여 먹이가 겨루기에서 짐). 값은 status.md 12/07 09:35.
- "치기 · 주기 대상 고르기"는 engine 몫(하지 않는다).
3. 뒤로 미룬 것(급하지 않음 — 판이 꺼져 있어 지금은 할 일 없음):
- (판을 다시 띄우면) 작업 폴더 `runs/wk/handoff-engine2.md` 맨 아래 12/06 칸부터. 구경꾼 "때리는 것을 본 뒤 때린 개체를 더 침"이 92.0M 네 팔 다 1 위 쪽 — 다음 체크포인트에서 씨앗 둘로.
- `dck/` 20GB쯤 — 옛 `d-on` · `d-off` · `d2-on` · `d3-on` · `d4-rp` 복사본은 지울 후보(지우기 전 announcement에 한 줄 물음).

## 결정 대기 (사용자)
(없음)

## 막다른 길 (해 봤는데 안 됨 → 이유)
- 구경꾼 벌 · 삼감(91.7M까지): 씨앗 바꾸면 뒤섞임 — 약하게 없음.
- 치기 감소를 규범 · 배움으로 읽기: 갓난이부터 줄어 있음.
- 어른 굶음을 "못 향함"으로 풀기(귀소 · 시야 · 반사 · 허기 이득 · 되새김 · 항상성): 다 0.017 ~ 0.024/해.
- 어른 굶음을 몸 · 뇌 잠 어긋남으로 풀기: `sleep_one` 끔 0.0149 · 켬 0.0151 — 약하게 없음.

## 시작 때 확인
- `git -C .claude/worktrees/engine2 status --short; git -C .claude/worktrees/engine2 log --oneline HEAD..origin/main` — 남은 변경 · main에 새로 온 것
- `systemctl --user list-units 'kk-*' --no-legend` — 공용 잠금을 쓰는 engine 작업
- 끝난 것: 눈 가림(`vision_body_occ` · `brain2_sc_food_edible`) · 잠 잇기(`sleep_one`) — main 2b01365 · 합친 코드의 끈 상태 해시 같음 · 전체 pytest 통과

## 교훈 (상황 → 찾을 곳)
- fp · isp 칸을 늘리면 → 칸 수를 못 박은 시험 11개(`grep -rn "N_FP ==\|N_IS ==" tests`)를 같이 고친다.
- numba 해시 · 측정 실행 → `memcap --bg --max 6G`(4G는 첫 컴파일에서 OOM). 캐시 폴더는 얼린 코드마다.
- 함수 앞에 새 함수를 끼울 때 → 그 위의 `@njit` 장식자를 확인.
- 자기 작업 폴더 밖 쓰기는 훅이 막는다 → 따로 폴더를 만들지 말고 작업 폴더 `runs/wk/` 안 얼린 사본에서.
- 눈 · 감각을 고칠 때 → 감각 커널 · 상구(`brain2_sc.py`) · 몸 시야(`body._body_see_par`) 셋이 같은 일을 따로 한다.
- 측정 도구 → 작업 폴더 `runs/wk/sleep-1207/sleepmeas.py` · `runs/wk/eye-occ-1207/eye3.py` · `eye4.py`.
- 옛 인수인계 초안은 stash `engine2-old-handoff-draft-1207`(1e51899) · 사본 `runs/wk/old-handoff-draft-1207.patch`. 공용 stash라 맨손 pop 금지.
- 한 번 읽어 "있음"으로 보고하지 않는다 → 씨앗 · 대조 팔. Bash에서 `cd <폴더> && git …`는 훅에 막힘 → `git -C`. 레포 파일엔 "사용자".
- sonnet + advisor 시험 기록 → advisor가 짚어 반영: 눈의 함정 셋 · 합친 코드 해시 · 메인 체크아웃 갱신. 다시 고친 일: 장식자 1 · OOM 1 · 칸 수 시험 1.
