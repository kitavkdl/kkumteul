# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-08 04:32 ET · 백열둘째 — 맛 기억의 타고난 길 구현(시험 대기) · 새 개체 출력 이득 정리. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(지금 로컬 가지 `taste-path-1208`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`. status · 인수인계 커밋은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/08 01:10 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 말(announcement 전언 · 지금 유효)
- (12/07 16:48) "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(1 · 2번)
- (12/08 00:32 · 00:38 의견) 한 번에 한 가지만 다르게 · 작은 세계에서 먼저 · 배울 거리 없이 띄우지 않기 → 2번에 반영

1. **★ 시험 확인 → main에 합치기**(engine2의 B 실측과 engine3의 (다) 재실행이 이것을 기다림)
   - 가지 `taste-path-1208` 02b58923(로컬) = engine3-wip df7b0097 + learn-off-1208 98731c54 + origin/main(여기까지가 00feb1e6) + 맛 길.
   - 시험 유닛 `kk-e-learntest`(learn_off 옛 시험 → `runs/wk/learntest-1208.log` · UTC) 뒤에 `kk-e-tastetest`(코드 `runs/code-test-02b58923` → `runs/wk/tastetest-1208.log` · 파일별 `logs/`)가 관련 12파일 → 꺼짐 해시 → 나머지 전부 차례로. engine3의 df7b0097 맛 시험은 모두 통과(04:30).
   - 합치는 기준: learntest "모두 끝" + tastetest의 관련 12파일 + 꺼짐 해시 일치(나머지 파일은 기다리지 않음). 원래부터 실패: test_reused_slot_is_fresh · test_gene_mutation_bounded_and_relative · test_gene_defaults_fresh_vs_migrated(추정). `test_taste_act`는 한 번도 안 돌렸다.
   - 합치기: engine3-wip 새 커밋 · origin/main을 가지에 합치고 push `taste-path-1208:main` → engine3에 커밋 번호 + `--set taste_act_sc=0.7 --set taste_act_jaw=0.7 --set taste_act_nolike=1.0`, announcement에 커밋 번호.
   - 맛 길만 실패해 오래 걸리면 00feb1e6(맛 길 없는 합침)을 먼저 main에 올려 B를 푼다.
   - 보고에 붙일 한계: 지금 메인 설정은 맛 장치가 꺼져 있어 맛 길은 맛 조건 판에서만 움직임 · 독 끼니에도 편도체 먹이 US · 먹음 사건 · 옛 보상(rw × ate)은 그대로 · 덤불 뜯기는 거절 대상 아님 · 돌은 A, 막대는 B 기억에 물듦.
   - learn_off 한계: 끈 개체도 그 스텝 안에서는 Go/NoGo · 편도체 배움이 한 번 섞임. B의 배움 값 배열이 안 변하는지 보기 전에는 "꺼짐"이라 적지 않음. 두 세계의 `eta_gene_med` · `plast_cost_tot` 기록.
2. **메인 세계 2개 — 아직 띄우지 않음**: A = `runs/wk/main-a-1208.sets`, B = A + `learn_off_frac=1`. **이 파일과 A · B 실측은 engine2 담당**(announcement 03:40 — engine은 고치지 않고, 바꿀 값이 있으면 engine2에 먼저). 실측 → 목록을 announcement로 사용자께 → 띄움. engine3의 "한 생애 안에 바뀌는 조건"을 하나 이상 A · B에 똑같이.
   - 코드는 합쳐진 main만(`bash runs/mkcode.sh <커밋>`), 캐시 복사 말고 `WARM=1`부터. 틀 `runs/wk/launch-fed.sh`는 지금 없음(`launch.sh`의 `memcap --bg` 꼴 · 끝나면 중간 체크포인트 자동 삭제).
3. 뒤로: 시간 5배(배움 비교 · 메인 세계 뒤 · 표 `runs/wk/step-constants-1208.md`, 걸림돌은 archive "시간 5배") / 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.
- 옛 `runs/wk/warm-*` 10개는 그대로 둔다(announcement가 사용자께 여쭙는 중).

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩.
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3 ~ 4G` · `<레포>/.venv/bin/python`). 새 `NUMBA_CACHE_DIR`의 첫 컴파일은 20 ~ 30분.
- 꺼짐 해시 `runs/wk/offhash20.py <코드 폴더>`(off a4c6a76d · combo adc00a52 · combo_tool fc7c18a9) · 사람 해시 `runs/wk/build-1207b/humhash.py`.

## sonnet + advisor opus 시험 기록
첫 ~ 열째: advisor 1 ~ 2번 · 맥락 21 ~ 32만. 열한째: 2번 · 37만. 열두째: 1번 · 20만에서 교대.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; systemctl --user list-units 'kk-*' --state=running --no-legend | cut -c1-40` — `kk-e-learntest` · `kk-e-tastetest` · engine2 · engine3 판
- `cat <레포>/runs/wk/learntest-1208.log <레포>/runs/wk/tastetest-1208.log` — 시험 결과
- `git -C <레포> fetch -q; git -C <레포> log --oneline -5 origin/main engine3-wip` — 합칠 밑동
- 끝난 것: 건넴 0.3(b8df7d52) · 붙잡기 줄 다시 뽑기(285f1af1) · 새 개체 출력 이득(soc_out · 끌림은 0 유지, 해마 · 두려움→치기는 A 설정에 D 켬 팔 값 · announcement 확인)

## 교훈 (상황 → 찾을 곳)
- 세계가 새로 읽기 시작하는 출력 줄은 떠돌던 값 → `world.py`의 `new_cols` 다시 뽑기.
- 새 개체 필드는 `b2` · `b2g` 앞에 선언. 새 저장 칸은 `HASH_DEFAULTS`에. 새 유전자 블록은 줄 맨 뒤 + `world.state_hash` 꼬리 빼기.
- 새 hum_p 칸: 번식 구간 40 ~ 69는 꽉 참 → `human.HU_REPRO2_0`(180 ~ 189).
- `--b2g-set`으로 산 개체에만 써 넣은 값은 설정 처음 값에도 넣어야 재주입 개체가 같다.
- systemd 유닛에는 `~/.local/bin`이 없다. git은 `git -C <폴더>`. 보고 시각은 `date`로.
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
