# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-06 17:20 ET · 아흔다섯째 엔진 세션 — 사용자 결정(17:13 · 사용량 아끼기)으로 **보관함**. 다시 띄울 때는 `docs/how-to-run.md` 한 장부터. 지난 경과 · 교훈 · 막다른 길은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로(통째로 읽지 않는다).
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지 · 순서대로). 사용자 말과 보고는 announcement로만(SendMessage · 시각은 `date`로). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`). 검토 없음(레포 규칙). 로그 · 큰 파일은 `grep` 또는 서브에이전트로(일꾼은 최대 2개 · `runs/wk/agent-common.md`).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(announcement 전언): (12/06 17:13) 사용량을 아끼려고 엔진 세션은 굶음 원인 판 하나 띄우기 + 돌리는 법 문서까지만 하고 보관 → 처리됨(`e-nogift` · `docs/how-to-run.md`). (12/06 02:31 ~ 03:09) "진화가 배움이 이득인 세계를 만들어 줘야" · 학습률 잇기와 타고난 방향 잡기 "둘 다 해" · 다 켜도 사후에 무엇 덕인지 가를 수 있으면 판 둘이든 셋이든 · 사용량은 Gemini에 꽉 채워 맡기기 · 가지 `fecund-gene` · `herb` · 시간 3배는 12/10 08:00 ET 뒤.
1. **도는 판 다섯(모두 `d2-on` 91,700,000에서 가름 · 설정은 `runs/wk/arms.sh` · 표는 `docs/how-to-run.md` 7절)**: `kk-e-all`(코드 8a33220) · `kk-e-nofood` · `kk-e-mix`(b29938c) · `kk-e-homeo`(ce30e66 · 대조 = e-mix) · **`kk-e-nogift`(12/06 17:17 띄움 · 8a33220 · `E_NOGIFT_SETS` = e-all + `hum_birth_gift` 0.5 → 0 · 대조 = e-all)**. 값은 모두 임시 결정. 그대로 돌게 둔다(사용자 지시). 지킴이는 세션에 묶여 있어 지금은 없다 — 새 세션이 걸려면 `bash runs/wk/watch-d.sh 800 "e-all e-nofood e-mix e-homeo e-nogift"`(백그라운드).
2. **`e-nogift` 읽기(첫 일)**: 근거는 engine2 추적(status 12/06 17:22 줄) — 어른 굶음의 76%가 암컷 · 임신도 젖도 아닌 암컷 0.043/해 대 수컷 0.008 · 굶어 죽기 600 ~ 100스텝 전 임신 몫 두 배 → "낳고 나서 에너지 바닥" 꼴. `hum_birth_gift` 0.5는 옛 세계 `child_frac`의 자취고 사람 값은 0이다. 볼 것: `e-all`과 같은 스텝 창에서 어른 굶음/해를 성별로(추적 줄의 `dread/chain-arm.sh 8a33220 e-nogift <스텝 12자리> <꼬리표>` · 성별 줄은 출력 92 ~ 95째 줄) · 젖먹이 죽음 · 머릿수 · 재주입. 갓난이가 태아 저장고만으로 시작하니 젖먹이 죽음이 늘 수 있다. 암컷 굶음이 그대로면 젖 부담(`hum_milk` · `hum_wean_y`) 쪽을 다음으로.
3. **안 한 읽기 — 20만 스텝(91,900,000)**: 네 판을 91.88 ~ 91.90M 창에서 나란히(`stats.jsonl`의 먹은 양 ÷ 죽음 차 · `attacks` 차 · 굶음 몫 · `pop` · `eta_mean` · `reseeds`) + `sc_orient` 분포(코드 사본 폴더에서 `preflight._gene_arrays` + `b2.resolve_gene_key(cfg, "sc_orient.0")` · `NUMBA_DISABLE_JIT=1` · `memcap --max 2G`). `e-homeo`의 공격이 어디까지 되오르는지가 핵심(10만 스텝에 13분의 1 · 창마다 998 → 1,432 → 2,455). 지난 판정은 `docs/status.md` 관찰 12/06 줄 · 기각 칸.
4. **다음 지을 후보(추정)**: 먹이가 모자란 세계라 한 생애 먹은 양은 어느 판이든 31 ~ 35에 묶인다 — 판끼리 비교에 둔하다. 겨루기로 가르려면 세계 스위치를 개체별 유전자로 돌린다(항상성 예산 · 섞기 몫을 유전자로 — 한 세계 안에서 어느 쪽 자손 몫이 느는지). 지금 항상성은 활동이 아니라 가중치 크기로 묶는 꼴(`brain2_ctx.py`의 `ponytail:` 표시 · 활동 설정점을 따르게 하려면 뉴런별 상태 블록 + B2_VERSION 18). 20줄 넘으면 Gemini Neon 초안(`~/.claude/docs/gemini.md` 전부 읽고).
5. 12/10 뒤 합칠 때: `fecund-gene`(26e0506 · 3b45f09 · rng 92) · `herb`(672144e · rng 91) 둘 다 바탕 acd2324 · `human.py` N_HU · `hum_p` 칸 · 시험의 b2_version 줄에서 겹침 · `HU_REPRO_USED_END`=`_B+33` · 시험의 칸 수 검사는 지금 N_FP 91 · N_FS 65 · rng 최대 90. 출산 어미 사망도 그때.
6. review 지적(`pred_throw_release`: 붙잡힌 본인이 던져도 놓인다 — 던진 이 ≠ 붙잡힌 이일 때만)은 다음 코드 고칠 때.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸은 부호를 안 가려 독 · 돌멩이 쪽으로도 돈다(도는 것만 하는 시각 반사로 봄). 먹을 것만 받게 할지.
- 반사 섞기의 반사 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2) · 출산 건넴 0은 임시 값 — 그대로 둘지.
- 판끼리 견주는 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user is-active kk-e-all kk-e-nofood kk-e-mix kk-e-homeo kk-e-nogift`
- `for n in e-all e-nofood e-mix e-homeo e-nogift; do tail -1 <레포>/runs/wk/$n/stats.jsonl | cut -c1-60; done` — 머릿수 · 재주입은 꼭 같이
- 끝난 것: `docs/how-to-run.md` · `e-nogift` 띄움 · engine2 굶음 추적 두 건을 status에(16:16 · 17:22 줄)

## 교훈 (상황 → 찾을 곳)
- 시험 · 캐시 데우기: `.venv` 파이썬 + `flock /tmp/kk-py.lock memcap --max 4G` + 새 `NUMBA_CACHE_DIR`. 판이 돌 때는 전체 시험(5G · 47분) 대신 고친 둘레 파일만. JIT 끔은 시험 하나 골라 돌릴 때만. 부위 파일을 고치면 캐시 폴더도 새로.
- 출발 체크포인트는 경로를 손으로 적는다 — `ls … | head -1`로 고르면 이름순으로 다른 판(`d-off`) 것이 잡힌다(사전 점검이 막아 줬다). 가른 뒤 `run.json`의 `parent_npz_sha256`을 다른 팔과 견준다.
- 데우기(`WARM=1 WARMCAP=4G`)는 50스텝 체크포인트의 json을 못 남기고 끝날 수 있다 — 사전 점검은 따로 `python -m kkumteul.preflight <데운 폴더> --arm on`.
- 음성 결과가 나오면 "그 길이 코드에서 이어져 있나"부터 → grep -n '끊' runs/wk/handoff-engine-archive.md
- 꺼짐일 때 비트까지 같아야 하는 시험이 있다 — 옛 식의 곱 차례를 바꾸지 않는다(스위치 가지 안에서만 새 식).
- 훅: `cd <폴더> && git …`에 다른 명령이 섞이면 막힌다 — git은 `git -C <폴더>`. push가 거절되면 `git pull --no-rebase --no-edit origin main` 뒤 다시.
- 일꾼은 제 작업 폴더 밖에 Write를 못 한다 — 고칠 가지의 작업 폴더를 일꾼 것으로 주거나 결과를 받아 직접 넣는다.

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
