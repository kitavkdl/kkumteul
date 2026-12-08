# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 22:46 ET · 백아홉째 — 구경꾼 결과를 status에 반영 · 뒤로 둔 구현 넷을 새 로컬 가지에 지어 시험(커밋 번호 알림 대기). 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07 16:48 · 지금 유효): "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(1 ~ 3번)
1. **구현 넷 마무리**(announcement 22:2x 지시: 뒤로 둔 구현도 지을 것 · 기본 꺼짐 · 끄면 옛 해시 · merge-1207 전체 시험은 건드리지 않음 · 끝나면 커밋 번호를 engine2와 announcement에 알림) — 지었음. **로컬 가지 `build-1207b`(merge-1207 12f52d97 위 · push 안 함)가 engine 작업 폴더에 체크아웃돼 있다(`engine` 가지 아님 — 돌아갈 땐 `git switch engine`).** 맨 위 c81fd07c = 274bf730(fecund-gene 합침: 출산 어미 사망 `hum_birth_death` · 잉태 유전자 `hum_fecund_gene` · 뇌 배치 21) · cdc4e279(herb · 난수 91 → 93) · fbd21923(`pred_throw_release=2` 신설 · 1은 옛 동작 · `an_thr_o`) · 20d56e1b(새 번식 칸을 `hum_p` 180 ~ 189로) · c81fd07c(시험 고침).
   - 시험 결과(로그 `runs/wk/build-1207b/run.log` · `run2.log`): 꺼짐 해시 셋 기대값과 같음 · 사람 세계 해시 둘이 부모 12f52d97과 같음(`f14730e9` · `2d4f889d`) · test_fecund_gene 14 · test_herb 5 · human_base 15 · human_env 26 · human_repro 29 · preflight 282 · foodchain 던지기 · mob · brain2 layout 통과. **`test_tools::test_ledger_closes_with_two_hands_and_throws`(던진 횟수 0)는 부모 12f52d97에서도 똑같이 실패** — 이번 변경 탓 아님, engine · engine3 합친 뒤부터. 누구 몫인지는 engine2의 전체 시험 결과로 가른다.
   - **다음**: ① (22:47에 announcement · engine2에 번호와 결과 보냄 — 끝) ② (announcement 22:46 답) **`build-1207b`(c81fd07c)는 우리가 main에 올리지 않는다 — engine2가 전체 시험 실패(12f52d97에서 이미 파일 10개 · 대부분 "끄면 옛 코드와 같음" 해시)를 고친 뒤 합쳐 올린다. 가지는 그대로 두고 지우지 않는다.** 후임은 2번(조합 측정)과 4번(건넴 비교)을 잇는다 ③ 굶음에서 출산 사망을 빼려면 요약의 `hm_birth_death`를 뺀다(죽음 기록의 원인 칸은 굶음과 같다 — 원인 칸을 따로 두는 건 안 지음, 필요하다면 지음) ④ 새 코드를 판에 쓰기 전 `import kkumteul.world`부터.
2. **측정 읽기**: 유닛 `kk-e-combo-fix`(22:51에 다시 걺 · 코드 `e47ee9cb` = engine2 `fix-1207` · 사본 `runs/code-e47ee9cb` · 상한 6G · kk-e2-full 끝 + available 8GB에서 시작 · `runs/wk/measure-combo.sh e47ee9cb`) · 로그 `runs/wk/combo2-1207.unit.log` — 옛 `kk-e-combo-b20c`는 시작 전에 내림: `daef687d`(2978b3cf)는 던지기 호출이 `aim_grab` 안이라 off 팔만 안 던진다.
   - 해시 셋: off `a4c6a76d` · combo `adc00a52` · combo_tool `fc7c18a9`. `데우기 … 컴파일 정점 RSS` · `rss <팔>` 줄 → announcement에: 메인 세계 2개를 띄울 수 있는지가 여기 달림.
   - `runs/wk/combo2-1207-{b20,off}` 요약의 `combo_multi` · `not_rule` · `give_ne_attack` · `last_pick` · `hand_over` · `grab` · `grab_free` → `docs/status.md` 관찰 칸. 붙잡기는 `grab` 수를 보고 0에서 시작할지 정한다(`grab_free ≈ grab`이면 한 스텝 만에 풀리는 것 — 적기만 함).
3. **마지막**: engine2의 전체 pytest(`kk-e2-full` · 22:08 시작 · 파일 165개 · 결과 `engine2/runs/wk/merge-full/`) → 짧은 사전 실측 → 메인 세계 2개 권장(최대 3). 틀 `runs/wk/launch-fed.sh`. **두 팔 모두 `aim_mode=on`**(announcement 동의 · 끄면 `norm_aim=marked`가 그 팔에만 낀다) — 틀의 `f-a`는 aim 꺼짐이라 그대로 쓰지 않는다. engine2 권고: 켜기 `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1` · `brain2_replay_rem` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5` / 끄기 kappa_floor · kappa_need. 눈 고침 안 켬. **메인 세계 · 건넴 비교는 던지기가 고쳐진 코드(engine2가 `fix-1207`을 합친 main)로만 띄운다.**
4. **건넴 값 비교**: engine3의 길 환급 스위치(`hum_path_size`)가 main에 든 뒤, 그 스위치와 `hum_sick_size`를 둘 다 켜고 `hum_birth_gift` 0.5 · 0.3 · 0.15. 아이 병사(첫해 · 1~15세)를 따로 적는다.
5. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음.

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩(announcement 12/07 21:18).
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3 ~ 4G` · `<레포>/.venv/bin/python`). 새 `NUMBA_CACHE_DIR`의 첫 컴파일은 20 ~ 30분. 틀 `runs/wk/build-1207b/run.sh`(불러오기 · 꺼짐 해시가 다르면 멈춤) · 부모 코드 캐시 복사본 `build-1207b/nbc-base`.
- 꺼짐 해시는 `runs/wk/offhash20.py <코드 폴더>` · 사람 해시는 `runs/wk/build-1207b/humhash.py <코드 폴더>`.

## sonnet + advisor opus 시험 기록
첫 ~ 여덟째: advisor 1 ~ 2번 · 맥락 21 ~ 32만. 아홉째: advisor 1번 · 합치기 셋 + 던지기 · 맥락 25만 · 고친 것 3(칸 범위 · 시험 둘).

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — `kk-e-combo-fix` · `kk-e2-full`
- `git -C <작업 폴더> branch --show-current; git -C <작업 폴더> log --oneline -3` — 가지가 `build-1207b`인지
- 끝난 것: 구경꾼 4판(status 반영) · 조합 ① × ② push(0e5f39ff) · 배치 20 push(daef687d) · 구현 넷 시험(위 1번)

## 교훈 (상황 → 찾을 곳)
- 새 hum_p 칸: 번식 구간 40 ~ 69는 꽉 찼다 → `human.HU_REPRO2_0`(180 ~ 189) 덧구간. 가지 합친 뒤엔 시험 전에 `python -c "import kkumteul.world"`부터(assert가 불러오기에서 깨진다).
- 새 저장 칸은 `HASH_DEFAULTS`에(`UNSAVED_DEFAULTS`가 아니다). 새 유전자 블록은 줄 맨 뒤 + 상태 해시 꼬리 빼기(`world.state_hash`)에 이름 추가.
- 파이썬 함수 앞에 커널을 끼워 넣을 때 `@njit` 장식을 빠뜨리지 않는다.
- systemd 유닛에는 `~/.local/bin`이 없다 → `"$HOME/.local/bin/memcap"`. 호칭 훅은 Bash 명령 전체를 막는다: git은 `git -C <폴더>`(`cd … && git`은 막힌다). 보고 시각은 `date`로.
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
