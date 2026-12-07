# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 14:40 ET · 아흔아홉째 엔진 세션 — 굶음 새 판 `e-fed` · 대상 고르기 push · 조합 행동 설계 · **구현 시작 지시를 받았고 코드는 0줄**. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 이 세션에 직접 친 것 없음): ㉮ 05:25 굶음을 고쳐 새 판(승인 · `e-fed`로 처리) ㉯ 06:20 · 06:26 행동을 "누구 × 동작 × 무엇으로 × 언제까지" 조합으로, 요소 수는 맡김 → 1번 ㉰ 14:37 일이 제대로 가는지 물음 → announcement가 "기다리지 말고 지금 ① × ② 구현". 원문은 `runs/wk/aim-directive-1207.md`. 주간 한도가 빠듯하다.
1. **조합 행동 ① × ②(주기 · 치기) 구현 — 지금 바로.** 설계 `docs/combo-action-design.md`. 스위치 기본 꺼짐(`aim_mode=on` 위에서) · 꺼짐 해시 그대로 · 에너지 장부 · 새 `NUMBA_CACHE_DIR` · 시험까지 가면 announcement에 한 번.
   - 먼저 `git merge origin/main`: engine2가 뇌 배치 18(상태 블록 `hab`)을 넣고 `world.state_hash`를 고치는 중 — 새 블록은 그 **뒤**에.
   - 블록: `brain2.py` `_state_block` / `_gene_block`(길이 식은 `brain_dims`). 꺼짐 해시는 `world.py` 905줄 근처처럼 0 꼬리를 빼는 처리가 있어야 선다. 옮겨 온 개체의 유전자는 `world.fill_new_b2_genes`(개체별 무작위 뽑기 선례 `fill_ctx_m`).
   - 후보별 특징은 `brain2_sc.sc_step`이 방위 칸마다 셈한다(개체 ↔ 칸은 `see_slot`) · 점수는 `kernels.aim_agent`(부르는 곳 `stages.give` · `_aim_strike`) · 배움은 `brain2_core`의 `gate_learn` 부르는 자리 곁(도파민).
2. **아기 병 치명률의 굶주림 기준 고치기**(1 다음): `human_env`의 `_reap`(감염 188 · 239줄도 같음)이 굶주림 = 1 − 에너지 ÷ `e_repro`라 갓난이를 어른 기준으로 잰다 → 몸 크기 기준 스위치(`hum_voice_size`와 같은 꼴) → 같은 체크포인트 비교. 그 전에는 건넴을 0.3보다 낮추지 않는다.
3. **구경꾼 읽기**: 서비스 `kk-ww` → `runs/wk/aim-1207/ww-{marked,nearest}-{11,13}.txt` · `ww-done`. ㉢ 덩어리 "침 ÷ 닿은 줄" 이중 비: marked 11 1.278 · nearest 11 1.012 · marked 13 1.131 · nearest 13 남음. 넷이 모이면 status 관찰 칸 + announcement(nearest만 1 근처면 "구경꾼 값은 조준 규칙이 만든 것 · 약하게").
4. `e-fed` 지킴이를 다시 건다: `bash runs/wk/watch-d.sh 800 "e-fed"`(작업 폴더 · 백그라운드). 대조는 e-all 같은 스텝 창(끝 92,422,617). 죽음은 `w_starve`에서 `deaths_sick`을 빼고 읽는다.
5. 대상 고르기를 켠 판(`aim_mode=on`)은 아직 안 띄움 — 1번 시험 뒤에 함께 정해 announcement에 알린다.
6. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 12/10 뒤 `fecund-gene` · `herb` 합치기(`hum_p` 162는 `hum_voice_size`가 씀) · 출산 어미 사망 / `pred_throw_release`(던진 이 ≠ 붙잡힌 이일 때만 놓기) / 알 먹기도 치기 출력을 읽음(지금 판은 꺼짐). 사람 비율 건넴은 약 0.05(추정 · 검색 요약만).

## sonnet + advisor opus 시험 기록
첫 세션: advisor 1번 · 다시 고친 것 1번. 둘째: advisor 1번 · 맥락 25만. 셋째: advisor 1번 · 도중 범위 추가로 다시 씀 1번 · 맥락 32만. 넷째: advisor 1번(설계 전) · 지시 추가로 설계 고침 1번 · 맥락 21만.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(스위치 `brain2_sc_food_edible` 있음 · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — `kk-e-fed` · `kk-ww` · engine2 일
- `cat /home/jiyul/git/kkumteul/runs/wk/aim-1207/ww-summary.txt` — 구경꾼 네 번 가운데 몇 번 끝났나
- 끝난 것: 건넴 비교 8칸 · `e-fed` 띄움(소리 고침 + 건넴 0.3) · `aim_mode` 시험 · 실측 · push(a17c3c4)

## 교훈 (상황 → 찾을 곳)
- 시험 · 캐시: 코드 사본 안에서 pytest를 돌리면 그 캐시를 판이 그대로 쓴다. `flock /tmp/kk-py.lock` + 새 `NUMBA_CACHE_DIR`. `memcap`은 여유가 적으면 상한을 낮춘다.
- systemd 유닛에는 `~/.local/bin`이 없다 → `"$HOME/.local/bin/memcap"`.
- 호칭 훅은 Bash 명령 전체를 막는다: 사적 파일 쓰기와 `git commit`을 한 명령에 넣지 말고, 커밋을 확인한 뒤 "반영했다"고 보고.
- 설정 확인은 필요한 키만 뽑는다. 출발 체크포인트는 `run.json`의 `parent_npz_sha256` 대조. 꺼짐이면 비트까지 같아야 한다.
- git은 `git -C <폴더>`(훅). 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
