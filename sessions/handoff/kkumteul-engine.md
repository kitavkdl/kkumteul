# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 23:55 ET · 백열째 — 조합 켬/끔 측정 끝(status) · 판이 끝나면 체크포인트 정리. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`, `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07 16:48 · 지금 유효): "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(1 ~ 3번)
1. **engine2의 합치기 기다리기**: engine2가 전체 시험(`kk-e2-full2`) 뒤 `fix-1207`(던지기 고침)과 로컬 가지 `build-1207b`(c81fd07c · 구현 넷)를 합쳐 main에 올린다. 우리는 올리지 않고 가지를 지우지 않는다. 작업 폴더에는 아직 `build-1207b`가 체크아웃돼 있다(합쳐지면 `git switch engine` 뒤 main을 받음). status · 인수인계 커밋은 메인 체크아웃에서.
2. **메인 세계 띄우기**(1번 뒤): 짧은 사전 실측 → 2개 권장(최대 3). 메모리는 됨(컴파일 정점 2.8GB · 판 1.4 ~ 1.7GB).
   - 코드는 합쳐진 main만(`bash runs/mkcode.sh <커밋>`). **캐시는 복사하지 말고** `WARM=1`부터(`build-1207b`가 커널을 바꿔 옛 캐시는 조용히 틀린다).
   - 틀 `runs/wk/launch-fed.sh`의 팔 f-a/b/c는 옛 것 — 새 팔을 만든다. 두 팔 모두 `aim_mode=on`. engine2 권고: 켜기 `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1` · `brain2_replay_rem` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5` / 끄기 kappa_floor · kappa_need. 눈 고침 안 켬.
   - **붙잡기(`aim_grab`)**: 3,000스텝에 새로 붙잡음 103,524(공격 대상 고름 3,567) · 뿌리침 26,769 — 선택압 없이 떠돈 출력 무게 탓으로 추정. announcement 권고(23:57) = **붙잡기 출력 무게를 0에서 시작**. 이미 있는 설정(다시 뽑기 e3e8a345 · `--b2g-set` 등)으로 되면 쓰고, 안 되면 무엇이 필요한지 먼저 announcement에 알린다.
   - 정리: 이 틀은 판이 어떻게 끝나든 `ExecStopPost`로 중간 체크포인트를 지운다(손으로 멈춰 확인 · `done` 표지는 이제 안 만든다 · `t-stop`은 시험용 팔).
3. **건넴 값 비교 — 돌고 있음**(유닛 `kk-e-gift` · 23:54 시작 · 끝 00:45쯤 · `runs/wk/measure-gift.sh e47ee9cb` · 로그 `runs/wk/gift-1207.unit.log` · 판 `runs/wk/gift-1207-{0.5,0.3,0.15}` 6,000스텝 · `hum_sick_size` · `hum_path_size` · `aim_mode=on`): `stats.jsonl`의 `deaths_sick_y0`(첫해) · `deaths_sick_juv`(1~15세)는 1,000스텝 창 값이라 합치고 `hm_birth` · `w_starve`와 같이 → `docs/status.md` 관찰 칸 + announcement. 팔마다 한 번.
4. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기(지금은 요약의 `hm_birth_death`를 뺀다).
- 옛 `runs/wk/warm-*` 10개는 그대로 둔다(announcement가 사용자께 여쭙는 중).

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩(announcement 12/07 21:18).
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3 ~ 4G` · `<레포>/.venv/bin/python`). 새 `NUMBA_CACHE_DIR`의 첫 컴파일은 20 ~ 30분.
- 꺼짐 해시 `runs/wk/offhash20.py <코드 폴더>`(off a4c6a76d · combo adc00a52 · combo_tool fc7c18a9) · 사람 해시 `runs/wk/build-1207b/humhash.py`.

## sonnet + advisor opus 시험 기록
첫 ~ 아홉째: advisor 1 ~ 2번 · 맥락 21 ~ 32만. 열째: advisor 2번 · 맥락 29만 · 틀린 팔 비교를 시작 전에 바로잡음.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — `kk-e2-full2`
- `git -C <레포> fetch -q; git -C <레포> log --oneline -5 origin/main` — engine2의 합치기가 들어왔나
- 끝난 것: 조합 켬/끔 측정(d797030c) · 체크포인트 정리 · 구현 넷 시험(c81fd07c)

## 교훈 (상황 → 찾을 곳)
- 새 hum_p 칸: 번식 구간 40 ~ 69는 꽉 참 → `human.HU_REPRO2_0`(180 ~ 189). 가지를 합친 뒤엔 시험 전에 `import kkumteul.world`부터.
- 새 저장 칸은 `HASH_DEFAULTS`에. 새 유전자 블록은 줄 맨 뒤 + `world.state_hash` 꼬리 빼기에 이름 추가.
- systemd 유닛에는 `~/.local/bin`이 없다. git은 `git -C <폴더>`. 보고 시각은 `date`로.
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
