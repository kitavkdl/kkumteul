# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 21:07 ET · 백둘째 — 배치 20(③ · ④) 짓기 명세를 설계 문서에 씀 · 코드는 아직 없음. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07 16:48 · 지금 유효): "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(1 ~ 4번)
1. **③ · ④ 짓기 — 바로 코드부터**: `docs/combo-action-design.md` 끝 "배치 20 짓기 명세"대로(④ → 건네기 → ③ → 붙잡기). 코드를 다시 훑지 말고 명세에 적힌 자리만 `grep -n`으로 읽는다(지난 세션은 훑기와 명세만으로 맥락 25만). `sc_top` · 시선 · 걷기 빠르기는 engine2 몫. announcement에 알린 어림 = 12/08 오전.
   - ① × ②의 임시 값: 배움 속도 0.05 · 흔적 0.9 · 처음 폭 0.1.
2. **짧은 측정 읽기**(짓는 틈에 · 기다리지 않는다): 유닛 `kk-e-combo3k`(`runs/wk/measure-combo.sh` · 3,000스텝 · 켬 → 끔 · 켠 팔은 21:01 시작) → `runs/wk/combo-1207-on` 요약의 `combo_multi` · `combo_not_rule` · `combo_give_ne_attack`(끈 팔은 `-off`) → `docs/status.md` 관찰 칸. 너무 적게 세어지면 늘린다. 로그 `runs/wk/combo-1207.unit.log`.
3. **건넴 값 비교**: engine3의 길 환급 고침 스위치가 main에 든 뒤(engine3 인수인계에서 이름 확인), 그 스위치와 `hum_sick_size`를 둘 다 켜고 `hum_birth_gift` 0.5 · 0.3 · 0.15. 아이 병사(첫해 · 1~15세)를 따로 적는다. engine3 측정과 안 겹치게 free를 본다.
4. **마지막**: 셋 합친 뒤 전체 pytest(engine2가 한 번) → 짧은 사전 실측 → 메인 세계 2개 권장(최대 3). 틀 `runs/wk/launch-fed.sh`. engine2 권고(새것): 켜기 `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1` · `brain2_replay_rem` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5` / 끄기 kappa_floor · kappa_need. 눈 고침 안 켬 · `norm_aim` 그대로.
5. **구경꾼 읽기**: `runs/wk/aim-1207/ww-summary.txt` · `ww-{marked,nearest}-{11,13}.txt`. "침 ÷ 닿은 줄" 이중 비 marked 11 1.278 · nearest 11 1.012 · marked 13 1.131 · nearest 13 확인. 넷이면 status 관찰 칸(nearest만 1 근처면 "구경꾼 값은 조준 규칙이 만든 것 · 약하게").
6. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / `fecund-gene` · `herb` 합치기(`hum_p` 162 = 소리 · 163 = 병) · 출산 어미 사망 / `pred_throw_release` / 알 먹기도 치기 출력을 읽음.

## 시험 · 서버 규칙
- `/tmp/kk-py.lock`은 최대 메모리 4G를 넘는 작업만. 나머지는 available ≥ 상한 + 2GB면 바로.
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3G` · `<레포>/.venv/bin/python` · 첫 실패에서 멈춤 · rc 찍기). 19파일 한 바퀴 약 80분.
- 꺼짐 해시는 `aim_mode=on` · `mut_model=1`로 앞 코드 사본과 비교(`runs/wk/offhash.py`에 `mut_model=1`을 더해서). 새 `NUMBA_CACHE_DIR`의 첫 컴파일은 20 ~ 30분.

## sonnet + advisor opus 시험 기록
첫 ~ 다섯째: advisor 1번씩 · 맥락 21 ~ 32만(다섯째는 메모리로 죽은 시험을 1시간 놓침). 여섯째: advisor 1번 · 다시 고친 것 0 · 맥락 21만 이상. 일곱째: advisor 1번 · 맥락 25만 · 명세만(코드 0).

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — `kk-e-combo3k`와 다른 engine 일
- `ls -d /home/<사용자>/git/kkumteul/runs/wk/combo-1207-*; tail -4 <같은 폴더>/combo-1207.unit.log` — 측정이 시작 · 끝났는지(메인 체크아웃의 `runs/`)
- 끝난 것: 조합 ① × ② push(0e5f39ff) · 병 고침 `hum_sick_size` · 배치 20 명세 push

## 교훈 (상황 → 찾을 곳)
- 새 뇌 블록 → 설계 문서 "짓기 나눔"과 "배치 20 짓기 명세"의 공통 규칙.
- systemd 유닛에는 `~/.local/bin`이 없다 → `"$HOME/.local/bin/memcap"`. 대기형 유닛은 `--force`(안 그러면 상한이 낮아진다).
- 호칭 훅은 Bash 명령 전체를 막는다: 사적 파일 쓰기와 `git commit`을 한 명령에 넣지 않는다. git은 `git -C <폴더>`(`cd … && git`은 막힌다).
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
