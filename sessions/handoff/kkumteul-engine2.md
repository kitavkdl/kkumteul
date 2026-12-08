# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 20:02 ET · 스물셋째 세션: 병사 값 반영 · 조합 행동 조각 셋 배정 받음(아직 안 지음)
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 진행 중(1 · 2번)

1. **★ 바로 짓는다: 조합 행동 조각 셋**(announcement 20:01 "main을 기다리지 말고 바로"). 설계 `docs/combo-action-design.md`.
   - 바탕: 로컬 `merge-1207`(1e2388a2)에서 새 로컬 가지를 딴다(engine ① × ② db2655e9 + engine3 것이 합쳐져 있음). engine이 ① × ②를 main에 올리면(어림 20:30) main을 합친다.
   - **그 가지를 통째로 main에 올리지 않는다**(engine3 시험 덜 끝남 — 전체 pytest 뒤 한 번에).
   - 조각마다 스위치 기본 꺼짐 · 끄면 옛 해시(`aim_mode=on` + `mut_model=1`) · 관련 시험 · 하나 끝날 때마다 커밋. **셋이 끝나면 announcement에 알림.**
   - 새 블록 없음(engine에 알림 — 배치 20은 engine). engine2는 움직임에 빠르기 곱만(붙잡기는 engine) · `brain2_sc.py` 겨루기 값 · 감각 입력은 engine3 몫.
   - **sc_top**: `sc_step` 안에서는 못 채운다(`w_cortex` 줄이 특징보다 앞 · 특징은 첫머리에서 지움). `brain2.agent_post`(motor_step 뒤)에서 이번 스텝 `CB_FEAT` × (작업 기억 `K_WM` × `G_COMBO`의 CG_M, 동작 둘 평균)을 `K_SC_TOP`에 적고 다음 스텝 상구가 읽는다. `aim_combo` 필수. CG_M 색인 순서는 `kernels.aim_agent`의 `kg` · `kw`에서 확인.
   - `w_cortex` 유전자는 설정 기본 0이라 떠돈 값 → `sc_step`에서 설정값을 **더한다**(`brain2_sc_w_cortex` 기본값은 안 바꿈 — 해시).
   - **시선**: `agent_post`에서 `act[body_out0 + BOUT_GAZE]` → 방위 하나를 `K_SC_TOP`에 더함(운동핵 문을 안 지나는 날값인지 확인). 켜기 전에 잰다: 짧은 판에서 `K_SC_SAL` + 시선 항의 argmax가 `SCO_WIN`과 다른 몫(커널에 셈 장치 짓지 않음).
   - **걷기 빠르기**: `kernels.move`에서 m = 1 + gain × `act[BOUT_WALK]`(자름)를 힘 · 상한에 곱하고 추력 비용에 m²(공짜 속도 금지), `stages.py` 닦인 길 환급에도 같은 곱(에너지가 생기면 안 됨). `body_enabled` 필수 · 켠 장부 시험. 먼저 출력 분포를 보고 폭을 정한다. 위치 어림(place)은 명령 사본이라 m을 모름 — 적어만 둔다.
   - engine3 측정이 여럿 돈다 — MemAvailable 확인 · memcap · 새 `NUMBA_CACHE_DIR`.
2. **합침 가지 마무리**(announcement 알림을 기다림) — `merge-1207`(push 안 함) · 자리 `runs/wk/merge-1207/`. engine · engine3가 끝나면 새 커밋을 합치고 1번 조각까지 넣어 전체 pytest 한 번(컴파일 켠 · 새 캐시) + 긴 세계 · 장부 시험 5개. 남은 `kk-e2-mergetest` failed 유닛의 로그는 그때 한 번 본다.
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
- `git -C .claude/worktrees/engine2 log --oneline -1 merge-1207; git -C .claude/worktrees/engine2 log --oneline -3 engine3-wip engine; git -C .claude/worktrees/engine2 branch --list 'combo*'` — 바탕과 새 커밋
- `systemctl --user list-units 'kk-*' --no-legend; free -h` — 남의 측정 · 남은 메모리
- 끝난 것: 병사 값 status 반영 · 켤 것 확정 main cb42b331 · 합치기 연습 · 흐린 기억 · 복기 main 45fa22cd

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
