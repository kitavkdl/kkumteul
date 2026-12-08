# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 20:08 ET · 스물넷째 세션: 조합 행동 조각 셋 코드를 씀(WIP · 시험 전)
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 진행 중(1 · 2번)

1. **★ 조합 행동 조각 셋 시험** — 코드는 `combo-e2` 0d6e9708(자리 `runs/wk/combo-1207/` · 로컬만, push 안 함 · 통째로 main에 올리지 않음). 불러오기만 확인했다. 다시 읽지 말고 `git show 0d6e9708`.
   - 스위치(모두 0 = 끔): `brain2_sc_w_cortex`(겉질 → 상구, `aim_combo` 필요) · `brain2_sc_gaze`(시선 → 상구) · `body_walk_gain`(≤ 0.5, `body_enabled`).
   - 순서: ① 끈 해시 기준을 **1e2388a2에서 새로** 따고 0d6e9708과 비교(`aim_mode=on` + `mut_model=1` · 도구 `runs/wk/eye-occ-1207/hash.py` · aim_combo 켠 판도 같아야 함) ② 시험 새로 쓰기(`tests/test_combo.py` 곁): sc_top이 안 쌓임 · 끄면 비워짐 · 시선 +1 = 왼쪽 끝 칸 · 걷기 켠 **장부 시험은 `niche_enabled` + `body_enabled`로**(꺼지면 환급 길이 안 돎) ③ 관련 시험 `test_combo · test_aim · test_brain2_sc* · test_body · test_preflight`.
   - 파이썬을 새 가지 코드로 돌리려면 `-P` + `PYTHONPATH`(안 그러면 cwd의 옛 `kkumteul/`이 먼저 불러와짐). MemAvailable 확인 · memcap · 새 `NUMBA_CACHE_DIR`(engine · engine3 작업이 여럿 돌아 20:07에 2G뿐).
   - 켜기 전에 잰다: 시선 = 후보 칸 안에서 `K_SC_SAL` + 시선 항의 argmax가 이긴 칸(`SCO_WIN`/`SCO_FWIN`)과 다른 몫 · 걷기 = `act[BOUT_WALK]` 분포를 보고 폭 정하기.
   - 적어 둘 것: 위치 어림(place)은 명령 사본이라 m을 모름. 닦인 길 환급에 몸 크기 곱이 없어 niche + 자람이면 아기에게 에너지가 생길 수 있음(옛 코드 · 안 고침 · 실행 확인 전 · announcement에 알림).
   - **끝나면 announcement에 알림.** engine이 ① × ②를 main에 올렸으면 main을 합친다. 새 블록 없음(배치 20은 engine) · 붙잡기는 engine · 감각 입력은 engine3.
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
- `git -C .claude/worktrees/engine2 log --oneline -2 combo-e2; git -C .claude/worktrees/engine2 log --oneline -3 main engine engine3-wip` — 내 WIP와 남의 새 커밋
- `systemctl --user list-units 'kk-*' --no-legend; free -h` — 남의 측정 · 남은 메모리
- 끝난 것: 병사 값 status 반영 · 켤 것 확정 main cb42b331 · 합치기 연습 · 흐린 기억 · 복기 main 45fa22cd

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
