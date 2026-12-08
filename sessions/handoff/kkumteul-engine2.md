# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 21:33 ET · 스물다섯째 세션: 조합 행동 조각 셋 시험 · 짧은 실측 끝, announcement 새 지시 접수
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 진행 중

announcement 지시(12/07 21:31) 순서대로. **메모리 규칙(21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.

1. **고정 해시 시험 가르기** — `test_brain2_sc::test7_sc_off_is_bit_identical…` 하나만 origin/main · engine · engine3-wip에서 따로 돌려 어느 변경에서 값이 바뀌었는지 찾는다. 끈 상태가 옛것과 달라졌으면 버그 → 고침. 기대값이 낡은 것이면 근거를 적고 바꾼다(근거 없이 새로 찍지 않기).
   - 아는 것: 컴파일 없이 그 세계를 돌리면 바탕 1e2388a2와 combo-e2가 같음(→ 내 조각 탓 아님). engine: 6dcca0a4에서는 73개 통과.
   - 싼 확인 먼저: `git archive 6dcca0a4 kkumteul tests`를 스크래치에 풀고, 그 트리와 merge-1207에서 `NUMBA_DISABLE_JIT=1`로 `World(small("stage4","conflict","brain2_amyg"))`를 만들기만 해 `state_arrays()` 이름 · shape · dtype 비교. 바탕 시험 스크립트 `runs/wk/combo-hash/base7.sh`.
2. **시선 · 걷기는 지금 꼴로 메인 세계에 안 켠다** — 각각 안을 짧게 제안한다. 겉질 → 상구는 켤 후보(해로움 안 보임 · 효과 모름).
   - 시선: 타고난 상태에서 출력이 가운데 근처가 되게 하는 방법 **하나**(예: 켤 때 그 출력의 가중치 · 편향을 작은 값으로 다시 놓기). 특정 대상을 보게 하는 규칙은 안 됨.
   - 걷기: 켠 순간의 보통 빠르기가 지금 고정 빠르기와 같게. 주의: 출력이 ±1 두 봉우리라(중앙값 0.76) 기준점만 옮기면 절반이 크게 느려짐.
3. **합침 가지** `merge-1207`(push 안 함 · 자리 `runs/wk/merge-1207/`)에 engine 2978b3cf(③ · ④ WIP · 배치 20) · engine3 909d9689(길 환급 고침 · `hum_p` 칸 +4) · combo-e2를 더한다. 미리 본 충돌: brain2 · brain2_sc, combo-e2까지면 config · stages · world 더. `stages.after_move` 환급 줄은 걷기 m²와 몸 크기 곱 둘 다 살린다. 그 뒤 전체 pytest(새 캐시) + 긴 세계 · 장부 시험 5개. `kk-e2-mergetest` failed 유닛 로그도 한 번.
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
