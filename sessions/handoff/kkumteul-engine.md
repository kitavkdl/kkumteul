# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-08 18:24 ET · 백열일곱째 — 탐침 점검 통과 · 본판 6판을 18:22에 띄움. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(push는 `git push origin HEAD:main`만), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`. status · 인수인계 커밋은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언)
- (12/08 00:32 · 00:38 의견) 한 번에 한 가지만 다르게 · 작은 세계에서 먼저 · 배울 거리 없이 띄우지 않기 → 계속 지킴
- (12/08 15:19) `docs/time-split-design.md` 2절 "닿음을 보장한 탐침"만 진행. 쪼개기 코드와 작은 세계 12판은 아직 아니다 → 아직(1번)
- (12/08 16:16 · 16:26) 시작 여유 = 상한 + 2GB. 상한은 올려도 됨(점검 5G) → 본판 4G · 6144MB(둘째 점검 팔 최대 2.4G · announcement 조건)

1. **탐침 본판** — 유닛 `kk-eng-probe`(18:22 · 시드 12 · 13 · 14 × 되침 있음/없음 6판 + 보고 · 어림 2시간 + 잠금 대기). 로그 `runs/wk/probe-1208/main.log`, 결과 `…/out/`. 짜임 · 판정 기준은 설계 글 **2-1**(고정).
   - 먼저: `s12-ret` 500스텝 뒤 `harvest.py`로 켬 · 끔 수확량. 점검(60스텝)은 켬 되맞음 3 · 끔 24, 치기가 첫 20스텝에 몰림. 모자라면 **시드를 늘린다**(A는 약 89에서 막힘 · 기준은 안 바꿈). 시드 13 로그의 `바뀐 설정`에 `seed [12, 13]`이 있는지.
   - 보고의 ㉠ · ㉡ 판정 줄은 사건이 모자라도 찍힌다. 켬 · 끔 되맞음, 없음 판 켬 · 끔 B 앞 치기 명령 중 하나라도 150 미만이거나 값이 nan이면 **"못 가름"**으로 적고 그 줄은 안 옮긴다.
   - 관찰에 적을 것: 점검에서 B를 치는 몫이 배움 끔 0.15 ~ 0.19 · 켬 0 ~ 0.05, 끔은 치기 문 약 0.92로 늘 높음(끔이 중립이 아님) · 켬 자료가 훨씬 적음.
   - 점검 통과 값(`check.log`): 강제 되침 맞은 몫 1.000 · 끔 어긋남 0 · 짝 확인 True.
   - 조건: 세계 규칙 · 설정 기본값 · `rng` 순서 안 바꿈 · A의 치기 강제 안 함 · 판정 전에 판 상태부터 · 잠금 `kk-py.lock` · `oom_score_adj` 800(`run_probe.sh`가 `memcap` 안쪽에서 다시 씀 · `memcap`은 안 고침) · 메인 A · B 안 건드림.
   - 완료: 결과를 설계 글 · `wayfinder/stage2-4/results.md` · `docs/status.md`에 적어 커밋 → announcement에 결론 세 줄 + 커밋 번호 + rc. 안 줄면 "시간이 문제가 아님 — 배움 길의 어디에서 끊기는가" 한 줄(보고의 "사슬 중간값").
2. 메인 세계 A · B(engine2 담당 · 코드 e08e4b6f): `kk-main-a` · `kk-main-b`를 끄지 않는다. `runs/code-e08e4b6f`(캐시 포함) · `runs/wk/main-a` · `main-b`는 건드리지 않는다.
   - 코드 사본은 캐시 복사 말고 데우기부터.
   - learn_off 한계: 끈 개체도 그 스텝 안에서는 Go/NoGo · 편도체 배움이 한 번 섞임.
3. 설계 글의 마주침 길이 L 칸은 engine3 측정값(`kk-e3-hit` · `hit2`)이 오면 채움.
4. 뒤로(메인 세계 결과를 보기 전에는 새로 짓지 않음): 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.
- 옛 `runs/wk/warm-*` 10개는 그대로 둔다(announcement가 사용자께 여쭙는 중).

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩. 같은 시험을 유닛 안팎에서 겹쳐 띄우지 않는다.
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3 ~ 4G` · `<레포>/.venv/bin/python`).
- 꺼짐 해시 `runs/wk/offhash20.py <코드 폴더>`(off a4c6a76d · combo adc00a52 · combo_tool fc7c18a9) · 사람 해시 `runs/wk/build-1207b/humhash.py`. 해시는 `logs/offhash.log`를 본다.

## sonnet + advisor opus 시험 기록
첫 ~ 열째: advisor 1 ~ 2번 · 맥락 21 ~ 32만. 열한째 ~ 열여섯째: 1 ~ 2번 · 20 ~ 37만. 열일곱째: 1번 · 24만.

## 결정 대기(사용자) — 판을 막는 것 없음
- 시간 쪼개기 남은 둘(탐침 결과 뒤): ㉯ 생애 전체 대신 닿은 동안만 몸 + 뇌를 잘게(권함) ㉰ 작은 세계는 새로 시작(권함) / 메인 저장에서 오려 내기.
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.
- 전역 지침 파일이 기준 크기를 약 100자 넘음 — 줄일지(announcement 판단).

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `systemctl --user is-active kk-eng-probe; tail -15 ~/git/kkumteul/runs/wk/probe-1208/main.log; free -m | sed -n 2p` — 본판
- `~/git/kkumteul/.venv/bin/python ~/git/kkumteul/runs/wk/probe-1208/harvest.py` — 켬 · 끔 사건 수
- 끝난 것: 탐침 기준 고정(9a6b4d9c) · 탐침 스크립트(f842edc9) · 점검 판 두 팔 rc=0(12/08)

## 교훈 (상황 → 찾을 곳)
- `memcap` 작업을 멈출 때: 유닛을 꺼도 python은 별도 묶음에 남는다 → `pgrep -f` 뒤 `killpid`.
- 첫 컴파일이 메모리 상한에 죽어도 같은 `NUMBA_CACHE_DIR`로 다시 돌리면 이어 컴파일한다.
- 새 개체 필드를 만들면: `b2` · `b2g` 앞에 선언 · `HASH_DEFAULTS` · 고정 해시 시험 9파일의 건너뜀 목록(`grep -l '"gr_by"' tests/`) · `scripts/clonevillage.py` 분류.
- 세계가 새로 읽기 시작하는 출력 줄은 떠돌던 값 → `world.py`의 `new_cols` 다시 뽑기.
- 새 유전자 블록은 줄 맨 뒤 + `world.state_hash` 꼬리 빼기. 새 hum_p 칸은 `human.HU_REPRO2_0`(180 ~ 189).
- `--b2g-set`으로 산 개체에만 써 넣은 값은 설정 처음 값에도 넣어야 재주입 개체가 같다.
- systemd 유닛에는 `~/.local/bin`이 없다. git은 `git -C <폴더>`. 보고 시각은 `date`로.
- 시험이 rc=139(충돌 종료)면 코드보다 먼저 새 `NUMBA_CACHE_DIR`로 다시 돌린다(12/08 · 까닭 미확인).
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
