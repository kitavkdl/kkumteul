# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-05 21:40 ET · 아흔째 엔진 세션. 이 글은 2,000자 안으로 유지한다 — 지난 경과 · 교훈 · 막다른 길은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로(통째로 읽지 않는다).
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지 · 순서대로). 사용자 말과 보고는 announcement로만(SendMessage · 시각은 `date`로). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`). 검토 없음(레포 규칙). 로그 · 큰 파일은 `grep` 또는 서브에이전트로(일꾼은 최대 2개 · `runs/wk/agent-common.md`).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 직접 친 메시지 없음 — announcement 전언으로만: 사용량 줄이기 넷 "넷다 진행" · "깨어 있는 동안 했던 것들 중에서 알아서 기억 재생하는 것" · "3배는 말고 기억 재생만") → 처리됨(운영 셋 끝 · 재생 스위치 넣음) / 아직(2번 — 재생 팔 띄우기)
0-1. **announcement의 결재 답 둘을 기다리는 중(20:38에 올림 · 답 전에는 아무것도 멈추거나 띄우지 않는다)**: ① 부하 20 ~ 25(다른 프로젝트 계산)인데도 띄울지 — (가) 띄운다(추천) (나) 기다린다 ② 자리 — (가) 옛 켬 팔 `kk-d-on`을 멈추고 d3-on도 띄운다(추천) (나) 두고 d3-on은 뒤로. 메모리로는 4G 판 하나만 더 들어간다(여유 6.8GB).
1. 지킴이: `bash runs/wk/watch-d.sh 2000`을 백그라운드로(이상일 때만 끝난다). 도는 판: `kk-d-on`(21:36에 91,748,000 · 483명 · 재주입 0) · `kk-d2-on`(91,594,000 · 523명 · 재주입 0 · 상한 4G에 3.7GB). 멈추거나 바꾸는 일은 먼저 보고.
2. **재생 팔 d4-rp 먼저**(대표님 12/05 19:57 · "기억 재생만 · 3배는 말고"): d2-on의 91,600,000 체크포인트가 나오면(21:50쯤) 거기서 가른다 — `source runs/wk/arms.sh; WARM=1 NAME=d4-rp BASE=<체크포인트> bash runs/wk/launch-d.sh 211113f on $D4_RP_SETS`로 데운 뒤 `WARM` 빼고 띄운다(코드 사본 `runs/code-211113f` 있음 · 스위치 `brain2_replay_n=8` · `brain2_replay_pe=1.0`). **추가 계산 비용을 재서 보고**(데울 때 n = 1 대 8의 스텝/초). 판정 = d2-on과 견줘 한 생애 안 배움(나이 들수록 먹기 · 피하기가 느는가) — 보이면 시간 3배는 안 하고, 안 보이면 그때 `time_scale` 3배. 띄우면 announcement에 한 줄.
3. **d3-on**(포식 물리 셋 · `$D3_ON_SETS` · 같은 체크포인트 · 코드 211113f로 써도 됨): 자리 결재(위 0-1 ②) 뒤. 볼 것: 포식 사망 · `fc_rescues` · 주검 먹은 양.
4. 장소 방향 → 걷기 회로(`pl_out` 읽는 곳 0줄)를 넣을지 결재로 올리기(아직 안 올림).
5. 전체 시험 한 바퀴는 안 돌림(먹이사슬 24 · 재생 28만 통과) — `flock /tmp/kk-py.lock`으로 줄 세워서.

## 이 세션에 한 것(12/05 17:56 ~ 21:40)
- 포식 물리 스위치 셋(45f43c8 · 5040ea4 · 기본 꺼짐): `pred_carcass` · `pred_throw_release` · `pred_mob_p`(0.5는 사례 어림 · rng 90). 조사 `docs/research/raw/mobbing-predator-deterrence.md`.
- 재생 스위치 둘(cf6ca43): `brain2_replay_n` · `brain2_replay_pe`. 고르는 법은 원래 세기 × |값| 가중 — 놀람 몫만 덧붙임.
- 시간 재배치 조사: 느린 생리 몫 5 ~ 10%라 "같은 연산"은 안 됨 → 대표님이 보류(재생 판 결과 뒤).
- 새 D 첫 43,000스텝: 포식 사망 68 대 392 · 초식 동물 240(status 12/05 줄).
- 운영(대표님 19:51): status.md 한 장(지난 것 `docs/status-archive.md`) · 지킴이 조용히 · 일꾼 지침 flock · 상한.

## 결정 대기(사용자) — 판을 막는 것 없음
부하 · 자리(위 0-1) · 장소 방향 회로(위 4) · 시간 3배는 재생 판 뒤 · 그 밖의 임시값 · 잔재 목록은 archive의 "옛 인수인계 본문" 절.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user is-active kk-d-on kk-d2-on; ls <레포>/runs/wk/d2-on/checkpoints/ | tail -2` — 메모리 · 부하 · 두 판 · 가를 체크포인트(91,600,000)가 나왔는지
- `for n in d-on d2-on; do tail -1 <레포>/runs/wk/$n/stats.jsonl | cut -c1-60; done` — 머릿수 · 재주입은 꼭 같이

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다 · 시험은 `.venv` 파이썬 + `memcap --max 4G` + 새 `NUMBA_CACHE_DIR`(첫 컴파일 35 ~ 45분).
