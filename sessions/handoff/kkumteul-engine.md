# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-06 15:58 ET · 아흔넷째 엔진 세션. 이 글은 짧게 유지한다 — 지난 경과 · 교훈 · 막다른 길은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로(통째로 읽지 않는다).
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지 · 순서대로). 사용자 말과 보고는 announcement로만(SendMessage · 시각은 `date`로). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`). 검토 없음(레포 규칙). 로그 · 큰 파일은 `grep` 또는 서브에이전트로(일꾼은 최대 2개 · `runs/wk/agent-common.md`).

## 다음 세션이 이어서 할 것
0. 사용자 취침 중(12/06 03:12 ET쯤부터 · announcement 전달) — ~/.claude/docs/sleep.md
0-1. 사용자 최근 말(announcement 전언 · 12/06 02:31 ~ 03:09): "진화가 배움이 이득인 세계를 만들어 줘야" · 학습률 잇기와 타고난 방향 잡기 "둘 다 해" · 옛 판은 쓸모 다함 — 고친 세계를 새로 · 다 켜도 사후에 무엇 덕인지 가를 수 있으면 판 둘이든 셋이든 · 사용량은 Gemini에 꽉 채워 맡기기 · 가지 `fecund-gene` · `herb` · 시간 3배는 12/10 08:00 ET 뒤.
1. **도는 판 넷(모두 `d2-on` 91,700,000에서 가름 · 설정은 `runs/wk/arms.sh`)**: `kk-e-all`(코드 8a33220) · `kk-e-nofood`(먹이 칸만 뺌) · `kk-e-mix`(코드 b29938c · `E_MIX_SETS` = 다 켬 + 허기 이득 8 + 반사 섞기 + 반사 유전자 0.8) · `kk-e-homeo`(12:37 띄움 · 코드 ce30e66 · `E_HOMEO_SETS` = e-mix + `brain2_ctx_homeo=4` · `brain2_ctx_homeo_out=2` · 대조 = e-mix). 값은 모두 임시 결정. 지킴이는 세션에 묶여 있어 새로 건다: `bash runs/wk/watch-d.sh 800 "e-all e-nofood e-mix e-homeo"`(백그라운드).
2. **지금까지의 판정(`docs/status.md` 관찰 12/06 줄 · 기각 칸)**: 10만 스텝 끝 2만 스텝의 한 생애 먹은 양 `e-all` 34.8 / `e-nofood` 33.3 / `e-mix` 32.6 / `e-homeo` 31.3 — 섞기 · 항상성 둘 다 먹기는 약하게 없음. 공격은 `e-mix` 두 배(30,894 대 13,833) · `e-homeo` 13분의 1(2,455 — 창마다 998 → 1,432 → 2,455로 다시 오르는 중). 학습률 유전자 평균은 넷 다 0.018 ~ 0.020. 반사 유전자 `sc_orient`는 10만 스텝에 `e-mix` 0.800 → 0.794 · `e-homeo` 0.779(고름 압력 안 보임). engine2 추적: 섞기는 배고플 때 먹이 쪽 걸음을 유지(cos 0.212)하나 어른 굶음은 안 줆 · 항상성은 침 10분의 1 · 굶음 그대로 · 덜 태어남(젖먹이 · 걸음마 17 ~ 19% 적음).
3. **다음 읽기 — 20만 스텝(91,900,000 · `e-all` 계열 18:40쯤 · `e-homeo` 19:20쯤)**: 네 판을 91.88 ~ 91.90M 창에서 나란히(`w_eaten_per_life` · `attacks` 차 · `dshare_starve` · `pop` · `eta_mean` · `reseeds`) + `sc_orient` 분포(코드 사본 폴더에서 `preflight._gene_arrays` + `b2.resolve_gene_key(cfg, "sc_orient.0")` · `NUMBA_DISABLE_JIT=1` · `memcap --max 2G`). `e-homeo`의 공격이 어디까지 되오르는지가 핵심. 읽으면 status 관찰 + 갱신 이력 + announcement 한 줄. engine2가 `e-homeo` 91.8M 굶음 추적을 걸어 둠 — 결과가 오면 status에 적는다.
4. **다음 지을 후보(추정 · announcement 15:46 제안과 같은 방향)**: 먹이가 모자란 세계라 한 생애 먹은 양은 어느 판이든 31 ~ 35에 묶인다(맬서스 상한) — 이 지표는 판끼리 비교에 둔하다. 겨루기로 가르려면 세계 스위치를 개체별 유전자로 돌려야 한다(예: 항상성 예산 · 섞기 몫을 유전자로 — 한 세계 안에서 어느 쪽 자손 몫이 느는지). 지금 항상성은 활동이 아니라 가중치 크기로 묶는 꼴(`brain2_ctx.py`의 `ponytail:` 표시 · 활동 설정점을 따르게 하려면 뉴런별 상태 블록 + B2_VERSION 18). 20줄 넘으면 Gemini Neon 초안(`~/.claude/docs/gemini.md` 전부 읽고).
5. 12/10 뒤 합칠 때: `fecund-gene`(26e0506 · 3b45f09 · rng 92) · `herb`(672144e · rng 91) 둘 다 바탕 acd2324 · `human.py` N_HU · `hum_p` 칸 · 시험의 b2_version 줄에서 겹침 · `HU_REPRO_USED_END`=`_B+33` · 시험의 칸 수 검사는 지금 N_FP 91 · N_FS 65 · rng 최대 90.
6. review 지적 ②(`pred_throw_release`: 던진 이 ≠ 붙잡힌 이)는 다음 코드 고칠 때.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸은 부호를 안 가려 독 · 돌멩이 쪽으로도 돈다(도는 것만 하는 시각 반사로 봄). 먹을 것만 받게 할지.
- 반사 섞기의 반사 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값 — 그대로 둘지. 뒤집으면 `e-homeo`를 끈다.
- 판끼리 견주는 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user is-active kk-e-all kk-e-nofood kk-e-mix kk-e-homeo`
- `for n in e-all e-nofood e-mix e-homeo; do tail -1 <레포>/runs/wk/$n/stats.jsonl | cut -c1-60; done` — 머릿수 · 재주입은 꼭 같이
- 끝난 것: 항상성 스위치 → main(ce30e66) · `e-mix` · `e-homeo` 10만 스텝 읽기 · 반사 유전자 읽기(status 15:55 줄)

## 교훈 (상황 → 찾을 곳)
- 시험 · 캐시 데우기: `.venv` 파이썬 + `flock /tmp/kk-py.lock memcap --max 4G` + 새 `NUMBA_CACHE_DIR`. 판이 돌 때는 전체 시험(5G · 47분) 대신 고친 둘레 파일만(세 파일 62개 23분). JIT를 끄면 `test_off_world_hash_unchanged`가 원래부터 깨지고 겉질 시험 파일은 50분을 넘긴다 — JIT 끔은 시험 하나 골라 돌릴 때만. 부위 파일을 고치면 캐시 폴더도 새로.
- 데우기(`WARM=1 WARMCAP=4G`)는 50스텝 체크포인트의 json을 못 남기고 끝날 수 있다 — 사전 점검은 따로 `python -m kkumteul.preflight <데운 폴더> --arm on`, 추적은 같은 폴더의 91,700,000에서.
- 음성 결과가 나오면 "그 길이 코드에서 이어져 있나"부터 — 스위치가 이어져도 다음 단(겨루기 · 포화된 명령)에서 묻힐 수 있다 → grep -n '끊' runs/wk/handoff-engine-archive.md
- 꺼짐일 때 비트까지 같아야 하는 시험이 있다 — 옛 식의 곱 차례를 바꾸지 않는다(스위치 가지 안에서만 새 식).
- 훅: `cd <폴더> && git …`에 다른 명령이 섞이면 막힌다 — git은 `git -C <폴더>`, 나머지는 절대 경로로 따로.
- 일꾼은 제 작업 폴더 밖에 Write를 못 한다 — 고칠 가지의 작업 폴더를 일꾼 것으로 주거나 결과를 받아 직접 넣는다.

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
