# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-06 04:48 ET · 아흔한째 엔진 세션. 이 글은 2,000자 안으로 유지한다 — 지난 경과 · 교훈 · 막다른 길은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로(통째로 읽지 않는다).
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지 · 순서대로). 사용자 말과 보고는 announcement로만(SendMessage · 시각은 `date`로). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`). 검토 없음(레포 규칙). 로그 · 큰 파일은 `grep` 또는 서브에이전트로(일꾼은 최대 2개 · `runs/wk/agent-common.md`).

## 다음 세션이 이어서 할 것
0. 사용자 취침 중(12/06 03:12 ET쯤부터 · announcement 전달) — ~/.claude/docs/sleep.md
1. **도는 판 둘 — 고친 세계 E 판(12/06 04:15 띄움 · 코드 8a33220 · `d2-on` 91,700,000에서 가름 · `runs/wk/arms.sh`의 `E_*_SETS`)**: `kk-e-all`(학습률 유전자 아래 끝 `eta_gene_floor=0.01` + 위둔덕에 먹이 칸 `brain2_sc_food=1` · `brain2_sc_hunger_gain=1.0` + `brain2_place_val=1.0`) · `kk-e-nofood`(방향 잡기만 뺌). 셋째 팔(`E_NOETA_SETS` · `E_NOPLACE_SETS`)은 available 4GB 이상일 때. 옛 판 셋(`d2-on` · `d3-on` · `d4-rp`)은 사용자 뜻(12/06 03:07 전언: 구멍 난 세계라 비교군으로도 쓸모 다함)으로 멈춤 — 끝 체크포인트 남음. 지킴이: `bash runs/wk/watch-d.sh 800 "e-all e-nofood"`를 백그라운드로.
1-1. **왜 고쳤나(12/06 새벽 · `docs/status.md` 관찰)**: ① 학습률 유전자가 1e-11 — 값은 유전자에 붙고 배움은 아래 끝(0.005)으로 돌아 유전자가 배움과 끊겨 있었다(진화의 판정이 아니라 코드 구멍 · 사용자 강한 불만) ② 바라보기 · 향하기 반사(위둔덕)에 먹이가 아예 안 들어가 있었다(후보가 개체 칸뿐 · 걸음 · 먹이 cos 0.025). 둘 다 사용자 결정으로 지음("둘 다 해"). 걷기(추력)는 안 건드림.
2. **읽기**: E 두 팔을 견준다 — 한 생애 먹은 양(`w_eaten_per_life`) · 굶음 몫 · `eta_mean`(0.01 근처로 돌아오나) · 가능하면 engine2의 `starvewhy`로 걸음 · 먹이 cos(옛 0.025). 첫 읽기 1만 스텝 · 믿을 만한 읽기 10만 스텝. 옛 결과: 재생 8배 · 포식 물리 셋 = 약하게 없음(12/06 02:40).
   - 첫 1만 스텝(04:40): 먹은 양 `e-all` 34.5 · `e-nofood` 35.6 · 옛 바탕 33.7 — 차이 아직 없음 · `eta_mean` 0.0105로 돌아옴. 10만 스텝(91,800,000)은 07:40쯤 — 읽으면 `docs/status.md` + announcement 한 줄. 기다리는 줄은 교대하면 사라지니 새로 건다.
   - engine2에 부탁해 둠(04:42): `warm-e-all` 91,700,050(다 켠 설정)에서 `starvewhy`로 걸음 · 먹이 cos(옛 0.025) — 05:10쯤 시작 · 결과가 이 세션과 announcement로 온다. 91,800,000의 두 팔도 같은 꼴로. cos가 안 오르면 다음 차례는 `brain2_sc_orient`(0.2) 키우기 · 먹이 칸이 붐비는 개체 칸에 덮이는지(`kernels.py` 시야 칸은 더 가까운 쪽만 남긴다) 보기.
   - engine2 참고: 옛 `d4-rp`에서 구경꾼 이중 비 1.20(한 번 읽음) — 91.8M 다시 읽기를 원했으나 옛 판은 이미 멈춤(끝 체크포인트 `d4-rp` 91,718,473 · `d2-on` 91,748,671). 더 돌릴지는 announcement로.
2-1. **12/10 08:00 ET 뒤로 미룸(사용자 12/06 02:31)**: fecund-gene · 어미 사망 · herb(시험도 판도) · 시간 3배. 사용량 아끼기(주간 한도): 새 코드 20줄 넘으면 Gemini Neon 초안(`~/.claude/docs/gemini.md` 「일 맡기기」) · 기다림은 긴 백그라운드 줄 하나로.
3. 캐시 데우기 교훈: 4G 상한에서는 OOM(31분 허비) · 상한 5G쯤이면 5분.
4. **지어 둔 것 — 시험을 아직 한 번도 못 돌림(메모리 · 컴파일이 4G를 넘는다)**. 다른 무거운 계산이 끝나(새벽 2 ~ 5:45 추정) available이 6GB쯤 될 때 `flock /tmp/kk-py.lock memcap --max 5G` + 새 `NUMBA_CACHE_DIR`로 하나씩:
   - `place-val` · `eta-floor`(학습률 아래 끝 + 위둔덕 먹이 칸)는 시험 통과해 main에 들어감(8a33220 · 기본 꺼짐).
   - 가지 `fecund-gene`(26e0506 · b2_version 17 → 18 · `hum_fecund_gene`): 같은 가지에 **출산 때 어미 사망**을 얹음(3b45f09 · `hum_birth_death` 기본 0 · 켬 팔 권하는 값 0.015 = Hiwi 1.3 ~ 1.8% · 전근대 영국 1.2 ~ 1.7% · rng 92 · 통계 `hm_birth_death` · 조사 `docs/research/raw/maternal-mortality.md` · 시험 미실행 — announcement가 "실제 몸의 대가라 묻지 않고 넣기"로 전함 · 판에 싣는 것은 자리 날 때 · 아침에 알리기만). 합칠 때: 이 가지엔 rng 91(herb)이 비어 `test_taste_gene`의 번호 이어짐 검사가 herb와 합쳐야 통과 · 그 줄의 `max(vals)==89`는 이미 낡음 · `HU_REPRO_USED_END`=`_B+33`.
   - 가지 `herb`(672144e · `herb_enabled` · rng 91 · 조사 `docs/research/raw/herb-self-medication.md`).
   - 합칠 때: fecund-gene과 herb가 `human.py` N_HU · `hum_p` 칸 · 시험의 b2_version 줄에서 겹친다(둘 다 바탕 acd2324). 셋을 한 팔에 섞지 않고 자리 나는 대로 하나씩 켬 팔.
5. **병의 무게는 이미 맞다(잼 · 12/05 23:04)**: 최근 30창 사망 원인 몫 — d2-on 병 0.686 · 굶음 0.283 · 포식 0.005(사람 수렵채집 병 0.701 — Gurven & Kaplan 2007 표 5). 치명률은 올리지 않는다 → announcement에 23:07 알림 · `docs/status.md` 관찰 줄에도.
6. review 지적 ②(`pred_throw_release`: 던진 이 ≠ 붙잡힌 이)는 다음 코드 고칠 때.

## 결정 대기(사용자) — 판을 막는 것 없음
시간 3배는 재생 판 뒤 · 지어 둔 셋을 어느 차례로 판에 실을지는 엔진 판단(보고만).

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user is-active kk-d2-on kk-d4-rp kk-d3-on`
- `for n in d2-on d4-rp d3-on; do tail -1 <레포>/runs/wk/$n/stats.jsonl | cut -c1-60; done` — 머릿수 · 재주입은 꼭 같이

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다 · 시험은 `.venv` 파이썬 + `memcap --max 4G` + 새 `NUMBA_CACHE_DIR`(첫 컴파일 35 ~ 45분 · 4G에서 OOM이 나면 상한을 올린다).
