# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-08 03:32 ET · 백열한째 — 건넴 0.3 · 붙잡기 고침 main · learn_off 구현. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(지금 로컬 가지 `learn-off-1208`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`. status · 인수인계 커밋은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/08 01:10 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 말(announcement 전언 · 지금 유효)
- (12/07 16:48) "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(1 ~ 4번)
- (12/08 00:32 · 00:38 의견) 한 번에 한 가지만 다르게 · 작은 세계에서 먼저 · 배울 거리 없이 띄우지 않기 → 4번에 반영
1. **맛 기억 → 행동의 타고난 길**(engine3의 독 · 맛 비교가 기다림). 스위치 · 기본 끔 · 끄면 비트까지 같게.
   - ㉠ 상구의 먹이 칸 두드러짐을 그 칸의 나쁜 맛 기억이 낮춤(기억 0이면 지금과 같음 · 지금은 `brain2.py agent_pre_f`가 `taste_m`을 안 봄). 좋은 기억에 더 끌릴지는 근거 보고 정함.
   - ㉡ 나쁜 기억의 먹이가 입 앞이면 턱 통로 문턱 오름(막는 규칙 아님 · 배고픔이 이길 세기).
   - ㉢ 독 끼니는 좋아함(아편) 터짐을 없애거나 줄임 · 아픔 길 그대로. `ate`를 읽는 다른 곳부터 확인(`kernels.py` 2630 근처).
   - 근거 = 조건 맛 혐오(타고나는 회로) · 묻지 않고 넣고 알림 · 세기는 동물 자료로 임시. 배움 끈 개체는 맛 기억 0으로 읽혀야 함(engine3 f8e6c405는 sense 맛 블록을 건너뜀 → 새로 읽는 자리도 막는다). 어려우면 Fable 가능(쓴 까닭 한 줄).
2. **새 개체 출력 이득이 0**: `brain2_hipp_out_strike · _fwd · _like_fwd` · `brain2_amyg_out_attract` · `brain2_soc_out_*`. d2-on의 hp_out은 큼(gift-1207-0.3 끝 중앙값: 꺼림→앞 1.16 · 호감→앞 −1.58 · 꺼림→치기 1.80 · 끌림→앞 −0.24 · soc_out 0). ① d2-on에 처음 준 값과 0으로 둔 까닭을 기록에서 찾기(일부러면 알림) ② 까닭 없으면 작동하는 처음 값(해마는 d2-on 값 · 끌림 · 사회 위반은 동물의 타고난 반응 근거 · 행동 끌어내기용 금지) ③ A · B · 재주입 개체 모두 같은지 확인 → announcement.
3. **learn_off 마무리**: 로컬 `learn-off-1208` 98731c54(push 안 함 · `learn_off_frac` · `s.learn_off` · 난수 94 · `kkumteul/learn_off.py`).
   - 옛 시험 유닛 `kk-e-learntest` → `runs/wk/learntest-1208.log`(UTC · 파일별 `runs/code-98731c54/logs/`). 원래 실패: test_reused_slot_is_fresh · test_gene_mutation_bounded_and_relative(5dd62c52에서도) · test_gene_defaults_fresh_vs_migrated(추정).
   - 통과하면 engine3 f8e6c405(그쪽이 시험 통과를 알린 뒤)와 함께 main에 합침 → engine3 · announcement에 알림.
   - 남는 영향: 끈 개체도 그 스텝 안에서는 Go/NoGo · 편도체 배움이 한 번 섞임 · 옛 호기심 link가 늘 0. 소뇌는 켬(announcement 임시 결정).
   - 실측 때 B의 배움 값 배열이 안 변하는지 보기 전에는 "꺼짐"이라 적지 않음. 두 세계의 `eta_gene_med` · `plast_cost_tot` 기록.
4. **메인 세계 2개 — 아직 띄우지 않음**: engine3의 "한 생애 안에 바뀌는 조건"을 하나 이상 A · B에 똑같이 → 2,000 ~ 3,000스텝 실측 → 목록을 announcement로 사용자께 → 띄움.
   - A = `runs/wk/e-fed.sets`(건넴 0.3 · `eta_gene_floor=0.01` 포함) + `hum_sick_size` · `hum_path_size` · `aim_mode=on` · `aim_combo` · `aim_last` · `aim_hand` · `aim_grab` · `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1` · `brain2_replay_rem` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5`(kappa_floor · kappa_need · 눈 고침 끔). B = A + `learn_off_frac=1`(그 밖은 같음).
   - 코드는 합쳐진 main만(`bash runs/mkcode.sh <커밋>`), 캐시 복사 말고 `WARM=1`부터. 틀 `runs/wk/launch-fed.sh`(팔 이름은 새로 · 끝나면 중간 체크포인트 자동 삭제).
5. **시간 5배 — 멈춤**(배움 비교 · 메인 세계 뒤에). 표 `runs/wk/step-constants-1208.md`(작업 폴더에만 · 줄 단위 대조 안 함 · 모름 37개 더 조사 안 함). 걸림돌: γ 상한 0.98이 코드에 박힘 · 합산 흔적은 감쇠만 바꾸면 5배 · 신경조절 터짐 발산 가능 · 추력은 별도 식 · 산 개체 유전자는 개체별 환산 필요 · 해(141) · 하루(400) · 계절이 따로. 임시 결정: 맞기 · 베어 물기 = 사건(크기 그대로 · 횟수 맞춤), 굶주림 · 추위 · 병 = 흐름(스텝당 ÷5).
6. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.
- 옛 `runs/wk/warm-*` 10개는 그대로 둔다(announcement가 사용자께 여쭙는 중).

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩.
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3 ~ 4G` · `<레포>/.venv/bin/python`). 새 `NUMBA_CACHE_DIR`의 첫 컴파일은 20 ~ 30분.
- 꺼짐 해시 `runs/wk/offhash20.py <코드 폴더>`(off a4c6a76d · combo adc00a52 · combo_tool fc7c18a9) · 사람 해시 `runs/wk/build-1207b/humhash.py`.

## sonnet + advisor opus 시험 기록
첫 ~ 열째: advisor 1 ~ 2번 · 맥락 21 ~ 32만. 열한째: advisor 2번 · 맥락 37만 · 구현 · 조사는 서브에이전트.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; systemctl --user list-units 'kk-*' --state=active --no-legend | cut -c1-40` — `kk-e-learntest` · engine3 판
- `grep rc= <레포>/runs/wk/learntest-1208.log` — 옛 시험 결과
- `git -C <레포> fetch -q; git -C <레포> log --oneline -5 origin/main` — 합칠 밑동
- 끝난 것: 건넴 비교 → 0.3(b8df7d52) · 붙잡기 줄 다시 뽑기(285f1af1 · 붙잡음 103,524 → 31,739) · 배움 끔 목록 `runs/wk/learn-off-1208.md`

## 교훈 (상황 → 찾을 곳)
- 세계가 새로 읽기 시작하는 출력 줄은 떠돌던 값 → `world.py`의 `new_cols` 다시 뽑기.
- 새 개체 필드는 `b2` · `b2g` 앞에 선언(옛 시험 규칙). 새 저장 칸은 `HASH_DEFAULTS`에. 새 유전자 블록은 줄 맨 뒤 + `world.state_hash` 꼬리 빼기.
- 새 hum_p 칸: 번식 구간 40 ~ 69는 꽉 참 → `human.HU_REPRO2_0`(180 ~ 189).
- systemd 유닛에는 `~/.local/bin`이 없다. git은 `git -C <폴더>`. 보고 시각은 `date`로.
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
