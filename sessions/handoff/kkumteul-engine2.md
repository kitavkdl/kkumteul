# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 06:35 ET · 열여섯째 세션: 눈 가림 스위치 구현(시험 대기 중) · ㉠ ㉡ 코드 확인 보고
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준(작업 폴더의 같은 파일은 낡은 초안 → `git -C <작업 폴더> checkout -- sessions/handoff/kkumteul-engine2.md`). 보고는 announcement에 SendMessage로만. 겹치는 파일은 engine과 먼저 맞춘다. 무거운 작업은 공용 잠금(`kk-py.lock`, 임시 폴더)으로 한 번에 하나. **새 긴 판은 띄우지 않는다**(12/07 06:05 도는 판 셋 모두 끔). 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/07 06:32 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(announcement 지시는 1 ~ 3번)
1. **눈 가림 마무리**. 코드는 작업 폴더에 **커밋 전**(body · brain2 · brain2_sc · config · kernels · preflight · `tests/test_vision_occ.py`). 시험은 얼린 사본으로 서비스 `kk-eyeocc`가 돈다 → `runs/wk/eye-occ-1207/run.log`(작업 폴더 · "== 끝"이면 성공, "실패" · "해시 다름"이면 `t-new.txt` · `hash-new.txt`). engine 비교(`kk-baby-grid`)와 잠금을 나눠 써서 1 ~ 2시간 걸릴 수 있다. 끝나기 전에는 기다리고, 한 번 확인한 뒤 배경 Bash로 `systemctl --user is-active`가 아닐 때까지 기다린다.
   - 통과하면: 커밋 → `git merge origin/main`(engine ① 코드 9131254가 올라가 있음 · config.py · stages.py) → 전체 `python3 -m pytest -q`(memcap · 잠금) → `git push origin engine2:main`.
   - `docs/status.md` 관찰 칸에 `eye-off.txt` · `eye-on.txt` 값(옛 · 새 눈의 먹이 든 칸 · 0칸 몫 · 상구가 먹이 잡은 몫 — 옛 값 1.5칸 · 0.47)을 적고 announcement에 보고. "상구가 먹이 잡은 몫"이 안 오르면 상구까지 안 닿은 것.
   - 완료 기준 = push + 보고. 긴 판은 안 띄움.
2. **잠 잇기** → 3. **무뎌짐 · 흐린 기억 · 잠 복기**: 지시 원문 전부 `sessions/handoff/kkumteul-engine2-tasks.md`(시작 전에 읽는다). 2번은 고치기 전에 몫부터 재고, 3번은 짓기 전에 짧은 설계 요약을 announcement에.
- "치기 · 주기 대상 고르기"는 engine 몫(하지 않는다).

4. 뒤로 미룬 것(급하지 않음 — 판이 꺼져 있어 지금은 할 일 없음):
- (다시 띄워졌다면) 작업 폴더의 `runs/wk/handoff-engine2.md` 맨 아래 12/06 칸을 먼저 읽는다. 출력은 `cut -c1-250`.
- **구경꾼 이어 보기**: 92.0M에서 "때리는 것을 본 뒤 때린 개체를 더 침"이 네 팔 다 1 위 쪽으로 나왔다(91.8M에는 없었음). 다음 체크포인트에서도 이어지는지 씨앗 둘로(판을 다시 띄우면).
- `dck/` 20GB쯤 — 옛 `d-on` · `d-off` · `d2-on` · `d3-on` · `d4-rp` 복사본은 지울 후보(지우기 전 announcement에 한 줄 물음).

## 결정 대기 (사용자)
(없음)

## 막다른 길 (해 봤는데 안 됨 → 이유)
- 구경꾼 벌 · 삼감(91.7M까지): 씨앗 바꾸면 뒤섞임 — 약하게 없음.
- 치기 감소를 규범 · 배움으로 읽기: 갓난이부터 줄어 있음.
- 어른 굶음을 "못 향함"으로 풀기(귀소 · 시야 · 반사 · 허기 이득 · 되새김 · 항상성): 다 0.017 ~ 0.024/해.

## 시작 때 확인
- `tail -20 .claude/worktrees/engine2/runs/wk/eye-occ-1207/run.log; systemctl --user is-active kk-eyeocc` — 눈 가림 시험
- `git -C .claude/worktrees/engine2 status --short` — 커밋 전 눈 가림 코드
- 끝난 것: ㉠ ㉡ 확인 보고(05:50 announcement) — 뺏긴 먹이는 다음 스텝에 후보에서 빠짐 · 짝 유대 · 아비 각인 없음

## 교훈 (상황 → 찾을 곳)
- 눈 · 감각을 고칠 때 → 감각 커널 · 상구(`brain2_sc.py`) · 몸 시야(`body._body_see_par`) 셋이 같은 일을 따로 한다.
- numba 처음 컴파일은 부하에서 36분 → 기준값부터 백그라운드로 걸고 코드를 고친다. 멎었는지는 CPU 시간과 캐시 `.nbc` 수(완성 318쯤).
- 세션을 넘길 수 있는 긴 시험 → 처음부터 `memcap --bg`로 건다.
- 한 번 읽어 "있음"으로 보고하지 않는다 → 씨앗 · 대조 팔.
- Bash에서 `cd <폴더> && git …`는 훅에 막힘 → `git -C`. 레포 파일엔 "사용자".
- sonnet + advisor 시험 기록 → advisor 1번이 함정 셋(상구 문턱 · 돌 구별 · 측정 도구)을 짚어 다 반영 · 막힘은 컴파일 대기뿐.
