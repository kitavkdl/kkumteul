# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-06 05:08 ET · 아흔셋째 엔진 세션. 이 글은 짧게 유지한다 — 지난 경과 · 교훈 · 막다른 길은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로(통째로 읽지 않는다).
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지 · 순서대로). 사용자 말과 보고는 announcement로만(SendMessage · 시각은 `date`로). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`). 검토 없음(레포 규칙). 로그 · 큰 파일은 `grep` 또는 서브에이전트로(일꾼은 최대 2개 · `runs/wk/agent-common.md`).

## 다음 세션이 이어서 할 것
0. 사용자 취침 중(12/06 03:12 ET쯤부터 · announcement 전달) — ~/.claude/docs/sleep.md
0-1. 사용자 최근 말(announcement 전언 · 12/06 02:31 ~ 03:09): place-val만 먼저, 나머지 셋은 12/10 뒤 · "진화가 배움이 이득인 세계를 만들어 줘야" → 학습률 구멍은 "세계 문제였잖아"(강한 불만) · 학습률 잇기와 타고난 방향 잡기 "둘 다 해" · 옛 판 · 비교군은 쓸모 다함 — 이것부터 해결하고 고친 세계를 새로 띄운다 · 다 켜도 사후에 무엇 덕인지 가를 수 있으면 판 둘이든 셋이든 · 사용량은 Gemini에 꽉 채워 맡기기.
1. **도는 판 둘 — 고친 세계 E 판(12/06 04:15 띄움 · 코드 8a33220 · `d2-on` 91,700,000에서 가름 · `runs/wk/arms.sh`의 `E_*_SETS`)**: `kk-e-all`(학습률 유전자 아래 끝 `eta_gene_floor=0.01` + 위둔덕에 먹이 칸 `brain2_sc_food=1` · `brain2_sc_hunger_gain=1.0` + `brain2_place_val=1.0` — 값 셋은 임시 결정) · `kk-e-nofood`(방향 잡기만 뺌). 셋째 팔(`E_NOETA_SETS` · `E_NOPLACE_SETS`)은 available 4GB 이상일 때. 옛 판 셋(`d2-on` · `d3-on` · `d4-rp`)은 멈춤 — 끝 체크포인트 남음(`d2-on` 91,748,671 · `d4-rp` 91,718,473). 지킴이: `bash runs/wk/watch-d.sh 800 "e-all e-nofood e-hg8"`를 백그라운드로(교대하면 사라지니 새로 건다).
1-1. **왜 고쳤나(`docs/status.md` 관찰)**: ① 학습률 유전자가 1e-11 — 값은 유전자에 붙고 배움은 아래 끝(0.005)으로 돌아 유전자가 배움과 끊겨 있었다(진화의 판정이 아니라 코드 구멍) ② 바라보기 · 향하기 반사(위둔덕)의 후보가 개체 칸뿐이라 먹이 쪽으로 돈 적이 없었다(걸음 · 먹이 cos 0.025). 걷기(추력)는 안 건드림.
1-2. **셋째 팔 `kk-e-hg8`(12/06 05:02 띄움 · `runs/wk/arms.sh`의 `E_HG8_SETS` = 다 켬 + `brain2_sc_hunger_gain=8.0` · 임시 결정)**: 허기 이득 1.0에서는 먹이 칸이 붐비는 개체 칸에 덮여 깬 개체의 4.6%만 먹이 칸이 이겼다(배고픈 개체도 4.5%) — 50스텝 데우기 판(`warm-e-hg8`)에서 이득 8.0이면 배고픈 개체 32%. 재는 법: 코드 사본 폴더에서 `PYTHONPATH=. NUMBA_DISABLE_JIT=1 <.venv 파이썬> <작업 폴더>/runs/wk/fwin.py <체크포인트…>`. 10만 스텝(91,800,000)은 07:55쯤.
2. **읽기**: E 두 팔을 견준다 — 한 생애 먹은 양(`w_eaten_per_life`) · 굶음 몫 · `eta_mean`. 10만 스텝(91,800,000)은 07:40쯤 — 읽으면 `docs/status.md` 관찰 줄 + announcement 한 줄(기다리는 줄을 새로 건다). 나이대별 먹기는 한 체크포인트의 산 개체 `eaten` ÷ `age`.
   - 첫 1만 스텝(04:40): 먹은 양 `e-all` 34.5 · `e-nofood` 35.6 · 옛 바탕 33.7 — 차이 아직 없음 · `eta_mean` 0.0105로 돌아옴.
   - engine2에 부탁해 둠(04:42 · 05:10쯤 시작): `warm-e-all` 91,700,050(다 켠 설정)에서 `starvewhy`로 걸음 · 먹이 cos — 결과가 이 세션과 announcement로 온다. 91,800,000의 두 팔도 같은 꼴로. engine2 결과(04:58): 3,000스텝에 걸음 · 먹이 cos 0.024 → 0.020 안 바뀜 → 덮임 확인(1-2). `e-hg8`에서도 cos가 안 오르면 다음 차례: `brain2_sc_orient`(유전자 평균 0.27 · 기울임 0.12) 키우기.
   - engine2 참고: 옛 `d4-rp`(재생 8배)에서 구경꾼 이중 비 1.20(한 번 읽음) — 씨앗만 바꿔 다시 읽는 중(07시쯤). 같은 방향이면 재생 8배를 다음 묶음에 넣을 근거.
3. **12/10 08:00 ET 뒤로 미룸(사용자 12/06 02:31)** — 시험도 판도: 가지 `fecund-gene`(26e0506 잉태 확률 유전자 + 3b45f09 출산 때 어미 사망 `hum_birth_death` · 켬 값 0.015 · rng 92) · 가지 `herb`(672144e · rng 91) · 시간 3배. 합칠 때: 둘 다 바탕 acd2324 · `human.py` N_HU · `hum_p` 칸 · 시험의 b2_version 줄에서 겹침 · fecund-gene엔 rng 91이 비어 `test_taste_gene` 번호 이어짐 검사가 herb와 합쳐야 통과(`max(vals)==89`는 이미 낡음) · `HU_REPRO_USED_END`=`_B+33`.
4. 사용량 아끼기(주간 한도 · 꿈틀이 가장 큰 몫): 새 코드 20줄 넘으면 Gemini Neon 초안(`~/.claude/docs/gemini.md` 「일 맡기기」 — 부르기 전 전부 읽기) · 기다림은 긴 백그라운드 줄 하나로 · 읽기 조사는 `sonnet` 일꾼.
5. review 지적 ②(`pred_throw_release`: 던진 이 ≠ 붙잡힌 이)는 다음 코드 고칠 때.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸은 부호를 안 가려 독 · 돌멩이 쪽으로도 돈다(도는 것만 하는 시각 반사로 봄). 먹을 것만 받게 할지.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user is-active kk-e-all kk-e-nofood kk-e-hg8`
- `for n in e-all e-nofood e-hg8; do tail -1 <레포>/runs/wk/$n/stats.jsonl | cut -c1-60; done` — 머릿수 · 재주입은 꼭 같이
- 끝난 것: 재생 8배 · 포식 물리 셋 10만 스텝 = 약하게 없음(12/06 02:40) · 병 사망 몫 0.686(사람 0.701 — 치명률 안 고침) · place-val · eta-floor 시험 통과 → main(8a33220 · 기본 꺼짐)

## 교훈 (상황 → 찾을 곳)
- 시험 · 캐시 데우기: `.venv` 파이썬 + `flock /tmp/kk-py.lock memcap --max 5G` + 새 `NUMBA_CACHE_DIR`(첫 컴파일 25 ~ 45분 · 4G에서는 OOM) · 여러 가지를 한 가지에 모아 한 번에 컴파일한다.
- 음성 결과가 나오면 "그 길이 코드에서 이어져 있나"부터 본다(학습률 · 위둔덕 둘 다 끊겨 있었다) → grep -n '끊' runs/wk/handoff-engine-archive.md
- 일꾼은 제 작업 폴더 밖에 Write를 못 한다 — 고칠 가지의 작업 폴더를 일꾼 것으로 주거나 결과를 받아 직접 넣는다.

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
