# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 19:52 ET · 스물두째 세션: 합치기 연습 끝 · 보고 · 병사 측정 마지막 팔
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 진행 중(1 · 2번)

★ **새 일(announcement 19:55)** — `docs/combo-action-design.md`의 남은 ③ · ④를 engine과 나눠 짓는다. 어느 조각인지는 **engine이 정해 보낸다**(announcement 제안: 걷기 빠르기 `BOUT_WALK` · 시선 출력). 기다리는 동안 설계 문서의 ③ · ④를 읽는다. 완료 기준: 스위치 기본 꺼짐 · 끄면 옛 해시 · 관련 시험 통과. 전체 pytest · 긴 시험 5개는 이 조각들까지 합친 뒤 한 번만(announcement가 알림). 머릿수 30 → 10 건은 닫힘.

1. **병사 측정 읽기**(systemd `kk-e2-sick` · 팔 `s-off` · `s-mem` · `s-blur` · `s-floor` · `s-floor-need`.log · 폴더 `runs/wk/blur-1207/`). announcement가 `sick-done` / `sick-failed`를 지켜보다 "확인해"를 보냄. 대기 고리를 걸지 않는다.
   - 맞게 돌았는지: 머릿수가 앞 측정과 같아야 함(끔 600 · mem 611 · floor 547 · floor-need 579). `s-blur`(기억만 · 무뎌짐 없음)는 새 팔.
   - 보고: 병사 · 병사 뺀 어른 굶음 → `docs/status.md` 관찰 줄에 덧붙이고 main push. announcement는 켬(기억 묶음 다섯) · 끔(`kappa_floor` · `kappa_need`) 권고를 받았고 병사 값을 보고 확정.
   - 켜는 값: `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1`(`brain2_ctx_w3`가 켜진 설정에서만) · `brain2_replay_rem=true` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5`.
   - **끝나기 전에는 engine2 폴더에 origin/main을 합치지 않는다.** 끝난 뒤 합치고, 그다음 실행은 새 `NUMBA_CACHE_DIR`.
2. **합침 가지 마무리**(announcement 알림을 기다림) — 로컬 `merge-1207`(1e2388a2 · push 안 함 · main 안 올림) · 자리 `runs/wk/merge-1207/`. engine db2655e9 + engine3-wip a1808669까지 들어감(소리 반올림 고침 포함).
   - 남은 것: engine이 끝났다고 알림이 오면 두 가지의 새 커밋을 합치고 전체 pytest 한 번(컴파일 켠 · 새 캐시). 긴 세계 · 장부 시험 5개도 그때.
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
- `systemctl --user list-units 'kk-*' --no-legend; ls .claude/worktrees/engine2/runs/wk/blur-1207/` — 병사 측정이 끝났나
- `git -C .claude/worktrees/engine2 log --oneline -1 merge-1207; git -C .claude/worktrees/engine2 log --oneline -3 engine3-wip engine` — 합칠 새 커밋
- 끝난 것: 합치기 연습(충돌 셋 파일 · 끈 해시 main과 같음 · 번호 시험 38 · preflight 통과) · 흐린 기억 · 복기 main 45fa22cd

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
