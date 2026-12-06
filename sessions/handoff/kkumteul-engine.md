# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-05 23:08 ET · 아흔한째 엔진 세션. 이 글은 2,000자 안으로 유지한다 — 지난 경과 · 교훈 · 막다른 길은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로(통째로 읽지 않는다).
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지 · 순서대로). 사용자 말과 보고는 announcement로만(SendMessage · 시각은 `date`로). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`). 검토 없음(레포 규칙). 로그 · 큰 파일은 `grep` 또는 서브에이전트로(일꾼은 최대 2개 · `runs/wk/agent-common.md`).

## 다음 세션이 이어서 할 것
0. 대표님 취침 중(12/05 22:16 ET부터) — ~/.claude/docs/sleep.md
0-1. 사용자 최근 말(announcement 전언 · 12/05 21:59 ~ 22:12): 부하 높아도 d4-rp 띄움 · d-on 멈추고 d3-on도 · 밤에는 d4-rp 먼저, 그 뒤 **available 4GB 이상일 때만 d3-on**(판은 멈추지 않는다) · '좋았던 곳'은 걷기 선이 아니라 가까우면 내부 보상 · 편안함으로 · 잉태 확률은 유전 형질로 · 약초 배치와 병의 무게 맞추기. 뒤 셋은 "짓기까지 · 자리가 나면 켬/끔".
1. **도는 판 셋(모두 91,600,000에서 가름 · 코드 211113f)**: `kk-d2-on`(바탕) · `kk-d4-rp`(재생 8 · `brain2_replay_drain=0.00375` — ÷ 8은 review 지적 반영 · 22:37 띄움) · `kk-d3-on`(포식 물리 셋 · 22:46 띄움 · 상한 3489M). 23:03에 d2-on 91,631,000 · d4-rp 91,611,000 · d3-on 91,608,000 · 재주입 모두 0 · 속도 10분에 5,000 / 4,000 / 4,000스텝(재생 비용 거칠게 20%). `kk-d-on`은 22:04에 대표님이 직접 멈춤(91,760,765 · 끝 체크포인트 남음). 지킴이: `bash runs/wk/watch-d.sh 800 "d2-on d4-rp d3-on"`을 백그라운드로.
2. **읽기**: 첫 읽기 2만 스텝(91,620,000 — 23:30 ~ 23:40쯤) · 믿을 만한 읽기 10만 스텝(91,700,000 — 새벽 2시 반 ~ 3시쯤). d4-rp = d2-on과 견줘 한 생애 안 배움(나이 들수록 먹기 · 피하기가 느는가 — 보이면 시간 3배는 안 함). d3-on = 포식 사망 · `fc_rescues` · 주검 먹은 양. 읽으면 `docs/status.md` 관찰 줄 + announcement 한 줄.
3. 캐시 데우기 교훈: 4G 상한에서는 OOM(31분 허비) · 상한 5G쯤이면 5분.
4. **지어 둔 것 셋 — 시험을 아직 한 번도 못 돌림(메모리)**. 판 셋이 자리를 잡고 available이 4GB 넘게 남을 때 `flock /tmp/kk-py.lock memcap --max 4G` + 새 `NUMBA_CACHE_DIR`로:
   - 장소 가치 `brain2_place_val`(작업 폴더에 커밋 전 변경 · `tests/test_brain2_place.py` 끝 시험): 좋았던 곳에 가까우면 떠올린 값(SRS_V → 비평가 V)에 세기 × 보상 × exp(−거리 ÷ 27). 편안함(진정) 쪽은 안 지음. 켤 때 "엉뚱한 곳에서 값이 나는가"(`starvewhy.py`의 `pagree`)를 같이 잰다.
   - 가지 `fecund-gene`(26e0506 · b2_version 17 → 18 · `hum_fecund_gene`) · 가지 `herb`(672144e · `herb_enabled` · rng 91 · 조사 `docs/research/raw/herb-self-medication.md`). 둘 다 바탕 acd2324 · 합칠 때 `human.py` N_HU · `hum_p` 칸 · 시험의 b2_version 줄이 겹친다. 일꾼 보고의 "빠진 대가 후보"(출산 때 어미 사망 0.7 ~ 2.2% · 미확인)와 병 무게 보정 식(m = (0.7/0.3) × (1 − p0)/p0 · `dshare_sick`을 먼저 잰다)은 announcement에 아직 안 올림.
   - 묶어 가르는 법(엔진 판단 · 보고만): 셋을 한 팔에 섞지 않고, 자리 나는 대로 하나씩 켬 팔.
5. review 지적 ②(`pred_throw_release`: 던진 이 ≠ 붙잡힌 이)는 다음 코드 고칠 때.

## 결정 대기(사용자) — 판을 막는 것 없음
출산 때 어미 사망을 대가로 넣을지(근거 미확인) · 병 치명률을 몇 배 올릴지(`dshare_sick` 잰 뒤) · 시간 3배는 재생 판 뒤.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user is-active kk-d2-on kk-d4-rp kk-d3-on`
- `for n in d2-on d4-rp d3-on; do tail -1 <레포>/runs/wk/$n/stats.jsonl | cut -c1-60; done` — 머릿수 · 재주입은 꼭 같이

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다 · 시험은 `.venv` 파이썬 + `memcap --max 4G` + 새 `NUMBA_CACHE_DIR`(첫 컴파일 35 ~ 45분 · 4G에서 OOM이 나면 상한을 올린다).
