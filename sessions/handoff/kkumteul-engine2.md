# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 21:30 ET · 스물다섯째 세션: 조합 행동 조각 셋 시험 · 짧은 실측 끝, test7 하나만 남음
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 진행 중(1 · 2번)

1. **조합 행동 조각 셋 — 시험 · 실측 끝** — `combo-e2` e8a5753b(코드 0d6e9708 + `tests/test_combo_sc.py` · 자리 `runs/wk/combo-1207/` · 로컬만, push 안 함 · 통째로 main에 올리지 않음). 도구 · 로그 `runs/wk/combo-hash/`.
   - 관련 시험 442 통과 · 1 실패 · 1 건너뜀. 끈 해시 = 바탕 1e2388a2(옛 세계 · 체크포인트 설정 `aim_mode=on` · `aim_combo` 켬).
   - 짧은 실측(92.4M 체크포인트 1200스텝 · 씨앗 하나): 대조 / 겉질 1.0 / 셋 다(시선 0.25 · 걷기 0.2 · 임시) — 산 수 620/625/620 · 굶음 205/195/201 · 장부 잔차 바뀜 셋 다 0.017. 해로움 안 보임 · 효과 판정 없음. 겉질 항은 약함(중앙값 0.023 대 1·2등 차 0.215). 시선 · 걷기 출력은 ±1에 몰림.
   - **남은 하나: `test_brain2_sc::test7_sc_off_is_bit_identical…`(고정 해시)** — 그 세계를 컴파일 없이 돌리면 바탕과 조합 가지가 같음 → 합치며 들어온 쪽 탓으로 **추정**(engine: 6dcca0a4에서는 73개 통과). **먼저 싼 확인**: `git archive 6dcca0a4 kkumteul tests`를 스크래치에 풀고, 그 트리와 merge-1207에서 `NUMBA_DISABLE_JIT=1`로 `World(small("stage4","conflict","brain2_amyg"))`를 만들기만 해 `state_arrays()` 이름 · shape · dtype 비교(다르면 `_hash300` 건너뛰기 목록 · 고정값만 손보면 됨). 같으면 메모리가 풀린 뒤 `runs/wk/combo-hash/base7.sh`(바탕에서 그 시험만)를 memcap --bg로. 바탕에서도 나면 6dcca0a4..1e2388a2의 engine3 변경부터.
2. **합침 가지 마무리** — `merge-1207`(push 안 함) · 자리 `runs/wk/merge-1207/`. 넣을 것: engine 배치 20(로컬 `engine` 2978b3cf · WIP · 시험 통과 알림을 기다림) · engine3 909d9689(`hum_path_size` · `hum_p` 칸 +4) · combo-e2. 미리 본 충돌(2978b3cf): brain2 · brain2_sc, combo-e2까지면 config · stages · world 더. `stages.after_move`의 환급 줄은 걷기 m² 와 몸 크기 곱을 둘 다 살린다. 그 뒤 전체 pytest 한 번(컴파일 켠 · 새 캐시) + 긴 세계 · 장부 시험 5개. 남은 `kk-e2-mergetest` failed 유닛 로그는 그때 한 번.
   - **메모리 규칙(announcement 12/07 21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.
3. 상구 먹이 문제는 engine3 몫(물으면 값 · 도구 자리를 답한다). `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3도 읽는다 — 지우지 않는다.
4. 뒤로 미룬 것:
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
- `git -C .claude/worktrees/engine2 log --oneline -2 combo-e2; git -C .claude/worktrees/engine2 log --oneline -3 main engine engine3-wip` — 내 WIP와 남의 새 커밋
- `systemctl --user list-units 'kk-*' --no-legend; free -h` — 남의 측정 · 남은 메모리
- 끝난 것: 병사 값 status 반영 · 켤 것 확정 main cb42b331 · 합치기 연습 · 흐린 기억 · 복기 main 45fa22cd

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
