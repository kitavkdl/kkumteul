# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-08 06:18 ET · 백열넷째 — 맛 길 시험 끝(새 실패 0). 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(가지 `taste-path-1208` = main e1766861), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`. status · 인수인계 커밋은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/08 01:10 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 말(announcement 전언 · 지금 유효)
- (12/07 16:48) "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(2번)
- (12/08 00:32 · 00:38 의견) 한 번에 한 가지만 다르게 · 작은 세계에서 먼저 · 배울 거리 없이 띄우지 않기 → 2번에 반영

1. 끝(06:16): 맛 길 시험 파일 전부 통과 · 꺼짐 해시 셋 일치. 끄는 규칙 목록 시험 1건 고침(3e64bb32), 충돌 종료 2건은 새 캐시로 통과. 시험 사본 2개는 휴지통.
2. **메인 세계 2개**(engine2 담당): engine2가 05:36에 `kk-main-prep`(`runs/wk/main-world.sh prep e08e4b6f && … go`)을 띄움. A = `runs/wk/main-a-1208.sets`, B = A + `learn_off_frac=1`. 파일과 실측은 engine2 것이라 engine은 고치지 않음. 실측한 코드는 **e08e4b6f**(3,000스텝 A · B 통과). f19662fa(맛 길)는 실측 안 함.
   - 06:44부터 `kk-main-a` · `kk-main-b` 상주(engine2 알림). 끄지 않는다. `runs/code-e08e4b6f`(캐시 포함) · `runs/wk/main-a` · `main-b`는 두 판이 쓰는 중이라 건드리지 않는다. 판당 최대 2.3 ~ 2.7G 어림이라 시험 전에 메모리부터 확인.
   - 코드는 `bash runs/mkcode.sh <커밋>`, 캐시 복사 말고 `WARM=1`부터.
   - learn_off 한계: 끈 개체도 그 스텝 안에서는 Go/NoGo · 편도체 배움이 한 번 섞임. B의 배움 값 배열이 안 변하는지 보기 전에는 "꺼짐"이라 적지 않음. 두 세계의 `eta_gene_med` · `plast_cost_tot` 기록.
   - 맛 길(engine3의 (다) 재실행용 · 값 전달함): 독 끼니에도 편도체 먹이 US · 먹음 사건 · 옛 보상은 그대로 · 덤불 뜯기는 거절 대상 아님 · 돌은 A, 막대는 B 기억에 물듦.
3. 뒤로(메인 세계 결과를 보기 전에는 새로 짓지 않음): 시간 5배(메인 세계 뒤 · 표 `runs/wk/step-constants-1208.md`, 걸림돌은 archive "시간 5배") / 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.
- 옛 `runs/wk/warm-*` 10개는 그대로 둔다(announcement가 사용자께 여쭙는 중).

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩. 같은 시험을 유닛 안팎에서 겹쳐 띄우지 않는다(스왑이 찼다).
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3 ~ 4G` · `<레포>/.venv/bin/python`). 새 `NUMBA_CACHE_DIR`의 첫 컴파일은 15 ~ 30분.
- 꺼짐 해시 `runs/wk/offhash20.py <코드 폴더>`(off a4c6a76d · combo adc00a52 · combo_tool fc7c18a9) · 사람 해시 `runs/wk/build-1207b/humhash.py`. 유닛 요약 줄의 해시는 잘못 잘린 값이라 `logs/offhash.log`를 본다.

## sonnet + advisor opus 시험 기록
첫 ~ 열째: advisor 1 ~ 2번 · 맥락 21 ~ 32만. 열한째: 2번 · 37만. 열두째: 1번 · 20만. 열셋째: 1번 · 23만. 열넷째: 1번 · 약 10만.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; systemctl --user list-units 'kk-*' --state=running --no-legend | cut -c1-40` — `kk-main-*` · engine3 판
- 끝난 것: learn_off main 합침(e08e4b6f) · 맛 길 main 합침(f19662fa) · 건넴 0.3(b8df7d52)

## 교훈 (상황 → 찾을 곳)
- 새 개체 필드를 만들면: `b2` · `b2g` 앞에 선언 · `HASH_DEFAULTS` · 고정 해시 시험 9파일의 건너뜀 목록(`grep -l '"gr_by"' tests/`) · `scripts/clonevillage.py` 분류.
- 세계가 새로 읽기 시작하는 출력 줄은 떠돌던 값 → `world.py`의 `new_cols` 다시 뽑기.
- 새 유전자 블록은 줄 맨 뒤 + `world.state_hash` 꼬리 빼기. 새 hum_p 칸은 `human.HU_REPRO2_0`(180 ~ 189).
- `--b2g-set`으로 산 개체에만 써 넣은 값은 설정 처음 값에도 넣어야 재주입 개체가 같다.
- systemd 유닛에는 `~/.local/bin`이 없다. git은 `git -C <폴더>`. 보고 시각은 `date`로.
- 시험이 rc=139(충돌 종료)면 코드보다 먼저 새 `NUMBA_CACHE_DIR`로 다시 돌린다(12/08 `test_perturb` · `test_push_stun_hold`: 여러 파일이 같이 쓴 캐시로 두 번 충돌, 빈 캐시로 통과 · 왜 깨지는지는 미확인).
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
