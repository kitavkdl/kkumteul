# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 21:43 ET · 스물여섯째 세션: 해시 원인 · 시선/걷기 안 · 합침 끝, 시험 대기
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 진행 중

announcement 지시(12/07 21:31) 셋은 했고 **시험 결과만 남음** · 21:42 중간 보고 보냄. **메모리 규칙(21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.

1. 고정 해시: 원인 = engine3 72082b6a의 `hit_hold` 칸(꺼지면 0)을 시험의 손 목록이 모름 → 기대값 그대로, 시험 9파일에 더함(combo-e2 e4843d2b). **통과 확인 남음**: `kk-e2-pin` → `runs/wk/combo-hash/pin.log` · `pin.done`(10개). 컴파일 없는 비교 `kk-e2-h300`(스크래치, 없어져도 됨).
2. 시선 · 걷기: 안만 보고(켤 때 그 출력 한 줄을 새 개체처럼 다시 뽑기 · 편향 0 · 가중치 0.1×정규). 짓기는 announcement 답 뒤.
3. 합침: `merge-1207` 8267c591(push 안 함)에 셋 다 합침. **전체 pytest 남음**: `kk-e2-full` → `runs/wk/merge-full/full.log` · `done`(pin 뒤 · 남은 7G 이상).
4. 상구 먹이 문제는 engine3 몫. `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3도 읽는다 — 지우지 않는다.
5. 뒤로 미룬 것:
- (판을 다시 띄우면) `runs/wk/handoff-engine2.md` 맨 아래 12/06 칸부터. 구경꾼 "때리는 것을 본 뒤 때린 개체를 더 침"을 씨앗 둘로.
- `dck/` 20GB쯤 — 옛 `d-on` · `d-off` · `d2-on` · `d3-on` · `d4-rp` 복사본은 지울 후보(지우기 전 announcement에 한 줄 물음).

## 결정 대기 (사용자)
(없음)

## 막다른 길 (해 봤는데 안 됨 → 이유)
- 시상 감각 아래 끝(`thal_kappa_floor` 0.7): 머릿수 · 굶음이 나빠짐(냄새 통과 몫 0.35).
- 구경꾼 벌 · 삼감(91.7M까지): 씨앗 바꾸면 뒤섞임 — 약하게 없음.
- 치기 감소를 규범 · 배움으로 읽기: 갓난이부터 줄어 있음.
- 어른 굶음을 "못 향함"으로 풀기(귀소 · 시야 · 반사 · 허기 이득 · 되새김 · 항상성): 다 0.017 ~ 0.024/해.
- 어른 굶음을 몸 · 뇌 잠 어긋남으로 풀기: `sleep_one` 끔 0.0149 · 켬 0.0151 — 약하게 없음.

## 시작 때 확인
- `git -C .claude/worktrees/engine2 log --oneline -2 combo-e2; git -C .claude/worktrees/engine2 log --oneline -3 origin/main engine engine3-wip` — 내 WIP와 남의 새 커밋
- `systemctl --user list-units 'kk-*' --no-legend; free -h` — 남의 측정 · 남은 메모리
- 끝난 것: 조합 조각 셋 시험(442 통과 · 1 실패) · 짧은 실측 해로움 없음 — `combo-e2` e8a5753b(자리 `runs/wk/combo-1207/` · 로컬만 · 통째로 main에 올리지 않음) · 로그 `runs/wk/combo-hash/`

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯\|해시' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
