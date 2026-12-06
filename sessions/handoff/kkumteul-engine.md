# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-06 02:42 ET · 아흔한째 엔진 세션. 이 글은 2,000자 안으로 유지한다 — 지난 경과 · 교훈 · 막다른 길은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로(통째로 읽지 않는다).
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지 · 순서대로). 사용자 말과 보고는 announcement로만(SendMessage · 시각은 `date`로). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`). 검토 없음(레포 규칙). 로그 · 큰 파일은 `grep` 또는 서브에이전트로(일꾼은 최대 2개 · `runs/wk/agent-common.md`).

## 다음 세션이 이어서 할 것
0. 사용자 취침 여부 미확인(12/05 22:16 ET 취침 · 12/06 01:53 · 02:31에 announcement로 결정이 옴) — 직접 말이 오기 전에는 ~/.claude/docs/sleep.md대로
0-1. 사용자 최근 말(announcement 전언 · 12/05 21:59 ~ 22:12): 부하 높아도 d4-rp 띄움 · d-on 멈추고 d3-on도 · 밤에는 d4-rp 먼저, 그 뒤 **available 4GB 이상일 때만 d3-on**(판은 멈추지 않는다) · '좋았던 곳'은 걷기 선이 아니라 가까우면 내부 보상 · 편안함으로 · 잉태 확률은 유전 형질로 · 약초 배치와 병의 무게 맞추기. 뒤 셋은 "짓기까지 · 자리가 나면 켬/끔".
1. **도는 판 셋(모두 91,600,000에서 가름 · 코드 211113f)**: `kk-d2-on`(바탕) · `kk-d4-rp`(재생 8 · `brain2_replay_drain=0.00375` — ÷ 8은 review 지적 반영 · 22:37 띄움) · `kk-d3-on`(포식 물리 셋 · 22:46 띄움 · 상한 3489M). 23:03에 d2-on 91,631,000 · d4-rp 91,611,000 · d3-on 91,608,000 · 재주입 모두 0 · 속도 10분에 5,000 / 4,000 / 4,000스텝(재생 비용 거칠게 20%). `kk-d-on`은 22:04에 사용자이 직접 멈춤(91,760,765 · 끝 체크포인트 남음). 지킴이: `bash runs/wk/watch-d.sh 800 "d2-on d4-rp d3-on"`을 백그라운드로.
2. **10만 스텝 읽기 끝(12/06 02:40 · `docs/status.md` 관찰 · 기각 줄)**: 재생 8배 = 약하게 없음(먹기 33.5 대 33.8 · 나이대별 같음) · 포식 물리 셋 = 구해 냄 0 · 포식 사망은 팔 사이 잡음이 큼(48 / 96 / 81). 판 셋은 그대로 돈다(사용자: 멈추지 않는다). 나이대별 먹기는 한 체크포인트의 산 개체 `eaten` ÷ `age`로 잼(수명 3,300스텝이라 두 체크포인트의 같은 id는 없다).
2-1. **사용자 결정(12/06 02:31 · announcement 전언)**: place-val만 진행 — 시험 → 통과하면 켬 팔(메모리 조건 그대로 · 시험은 available 6GB쯤일 때 상한 5G). fecund-gene · 어미 사망 · herb는 **시험도 판도 12/10 08:00 ET 뒤**. 사용량 아끼기(주간 한도 · kkumteul이 가장 큰 몫): 기다림은 긴 백그라운드 줄 하나로 · 코드 초안 · 요약은 `~/.claude/docs/gemini.md` 끝 「일 맡기기」.
3. 캐시 데우기 교훈: 4G 상한에서는 OOM(31분 허비) · 상한 5G쯤이면 5분.
4. **지어 둔 것 — 시험을 아직 한 번도 못 돌림(메모리 · 컴파일이 4G를 넘는다)**. 다른 무거운 계산이 끝나(새벽 2 ~ 5:45 추정) available이 6GB쯤 될 때 `flock /tmp/kk-py.lock memcap --max 5G` + 새 `NUMBA_CACHE_DIR`로 하나씩:
   - 가지 `place-val`(99907f1 · engine 위 커밋 하나 · WIP): `brain2_place_val` — 좋았던 곳에 가까우면 떠올린 값(SRS_V → 비평가 V)에 세기 × 보상 × exp(−거리 ÷ 27). 운동 · 타고난 보상에는 안 닿음. 편안함(진정) 쪽은 안 지음. 시험 = `tests/test_brain2_place.py`(끝 시험 + 끔 동일 + 장부). 켤 때 "엉뚱한 곳에서 값이 나는가"(`starvewhy.py`의 `pagree`)를 같이 잰다.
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
