# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 17:15 ET · 백째 엔진 세션 — 병 고침 `hum_sick_size` push · 조합 행동 ① × ②는 로컬 가지 `combo-wip`(시험 전). 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만(단계가 끝날 때 · 막혔을 때). 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 16:48 · 지금 유효한 지시): "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(1 ~ 4번). 그 전의 "목요일까지 연기 · 판 A·B·C 띄우기"는 취소. `e-fed`는 announcement가 저장하고 껐다.
1. **조합 행동 ① × ② 마무리**: `git cherry-pick 3b6febc`(가지 `combo-wip` · 파일 7 + `tests/test_combo.py` · 뇌 배치 **19**) → `test_combo` · `test_aim` + 배치 번호를 못 박은 시험 → 꺼짐 해시(`runs/wk/offhash.py <코드 폴더>`를 cherry-pick 앞 코드 사본과 뒤에서 돌려 같아야 함) → push → 짧게 재기(`d2-on` 91,700,000 + `runs/wk/e-fed.sets` + `hum_sick_size=1 aim_mode=on aim_combo=1` → 요약의 `combo_multi` · `combo_not_rule` · `combo_give_ne_attack`).
   - WIP가 설계와 다른 점: 작업 기억 몫은 동작마다 따로 · 겉질 → 상구(`sc_top`)와 시선은 아직 안 넣음 · 배움 속도 0.05 · 흔적 0.9 · 처음 폭 0.1은 임시.
2. **설계 나머지**(`docs/combo-action-design.md` · 하나씩 스위치 · 기본 꺼짐): ③ 건네기 · 붙잡기/뿌리치기 → ④ "방금 그 상대" 칸 · `sc_top` · 시선 출력 · 걷기 빠르기(`BOUT_WALK`). `brain2_sc.py`는 engine3과 나눔(engine = `sc_top` · 시선 · 특징 저장 / engine3 = 겨루기 값 · 감각 입력). engine3에 "배치 19는 engine, 바꾸려면 20으로 19가 main에 오른 뒤"라고 답함.
3. **건넴 다시 비교**: `hum_sick_size=1`을 켠 채 `hum_birth_gift` 0.5 · 0.3 · 0.15 → 값 정하기.
4. **마지막**: 셋(engine · engine2 · engine3) 합친 뒤 전체 pytest 한 번 → 짧은 사전 실측 → 메인 세계 2개 권장(최대 3). 띄우기 틀 `runs/wk/launch-fed.sh`(작업 폴더 · 판 이름과 `--set`만 고친다 · `prune.sh` 포함). engine2 권고: 무뎌짐은 `brain2_hab_act=0.5`만(`like` · `kappa_floor`는 머릿수 · 어른 굶음이 나빠짐). 눈 고침은 안 켬(announcement 판단). `norm_aim`은 안 바꿈.
5. **구경꾼 읽기**: `runs/wk/aim-1207/ww-summary.txt` · `ww-{marked,nearest}-{11,13}.txt`. "침 ÷ 닿은 줄" 이중 비 marked 11 1.278 · nearest 11 1.012 · marked 13 1.131 · nearest 13 확인할 것. 넷이면 status 관찰 칸(nearest만 1 근처면 "구경꾼 값은 조준 규칙이 만든 것 · 약하게").
6. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / `fecund-gene` · `herb` 합치기(`hum_p` 162 = 소리 · 163 = 병) · 출산 어미 사망 / `pred_throw_release` / 알 먹기도 치기 출력을 읽음. 사람 비율 건넴은 약 0.05(추정).

## 시험 · 서버 규칙(12/07 16:48부터)
- `/tmp/kk-py.lock`은 최대 메모리 4G를 넘는 작업만. 나머지는 available ≥ 상한 + 2GB면 바로.
- pytest는 파일 하나씩 따로 프로세스(몰면 3G에 죽음 · rc=137). 스크립트는 첫 실패에서 멈추게. memcap 안에서는 `<레포>/.venv/bin/python`.
- 부하가 높으면 새 캐시 컴파일만 25분 넘게 걸린다(멈춘 게 아니다 — `.nbc` 수가 느는지 본다).

## sonnet + advisor opus 시험 기록
첫 세션: advisor 1번 · 다시 고친 것 1번. 둘째: advisor 1번 · 맥락 25만. 셋째: advisor 1번 · 범위 추가로 다시 씀 1번 · 맥락 32만. 넷째: advisor 1번 · 설계 고침 1번 · 맥락 21만. 다섯째: advisor 1번 · 지시 변경 2번 · 시험이 메모리로 죽은 것을 1시간 놓침 · 맥락 28만.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — 남은 판 · 다른 engine 일
- `git -C .claude/worktrees/engine log --oneline -3 combo-wip` — WIP 커밋 3b6febc가 있는지
- 끝난 것: 병 고침 `hum_sick_size` push(d2eb5850 · 시험 5파일 · 꺼짐 해시 같음) · `e-fed` · 대상 고르기 push

## 교훈 (상황 → 찾을 곳)
- 시험 · 캐시: 코드 사본 안에서 pytest를 돌리면 그 캐시를 판이 그대로 쓴다. 새 `NUMBA_CACHE_DIR`.
- systemd 유닛에는 `~/.local/bin`이 없다 → `"$HOME/.local/bin/memcap"`.
- 호칭 훅은 Bash 명령 전체를 막는다: 사적 파일 쓰기와 `git commit`을 한 명령에 넣지 않는다.
- 꺼짐이면 비트까지 같아야 한다. git은 `git -C <폴더>`(훅 — `cd` 뒤 git 금지).
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
