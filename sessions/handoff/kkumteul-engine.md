# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 22:07 ET · 백셋째 — 배치 20(③ 손 · 건네기 · ④ 방금 그 상대 · 붙잡기) 지어 main(daef687d). 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07 16:48 · 지금 유효): "세계 필요한것만 남기고 체크포인트만 저장하고 끄고, 구현할 것들 싹다 하고, 필요하면 [세션] 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 아직(1 ~ 3번)
1. (announcement 22:05 요청에 답함)
2. **측정 읽기**: 유닛 `kk-e-combo-b20c`(상한 6G · kk-e2-full 끝 + available 8GB에서 시작 · `runs/wk/measure-combo.sh daef687d`) · 로그 `runs/wk/combo2-1207.unit.log` —
   - 해시 셋이 앞 코드와 같은지: off `a4c6a76d` · combo `adc00a52` · combo_tool `fc7c18a9`(기본값 표를 옮긴 뒤로는 아직 안 돌림).
   - `데우기 … 컴파일 정점 RSS`와 `rss <팔>` 줄(도는 동안 느는지) → announcement에: 메인 세계 2개를 띄울 수 있는지가 여기 달림.
   - `runs/wk/combo2-1207-{b20,off}` 요약의 `combo_multi` · `not_rule` · `give_ne_attack` · `last_pick` · `hand_over` · `grab` · `grab_free` → `docs/status.md` 관찰 칸. v19 체크포인트를 v20 코드로 읽는 첫 실행이기도 하다.
   - 붙잡기: 빈칸의 출력 무게는 선택압 없이 떠돈 값. `grab` 수를 보고 0에서 시작할지 정한다. `grab_free ≈ grab`이면 한 스텝 만에 풀리는 것(문턱 0.5 임시) — 적기만 하고 고치지 않는다.
3. **마지막**: engine2의 전체 pytest(`kk-e2-full` · merge-1207 12f52d97에 배치 20 합침) → 짧은 사전 실측 → 메인 세계 2개 권장(최대 3). 틀 `runs/wk/launch-fed.sh`. engine2 권고: 켜기 `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1` · `brain2_replay_rem` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5` / 끄기 kappa_floor · kappa_need. 눈 고침 안 켬 · `norm_aim` 그대로.
4. **건넴 값 비교**: engine3의 길 환급 고침 스위치가 main에 든 뒤(engine3 인수인계에서 이름 확인), 그 스위치와 `hum_sick_size`를 둘 다 켜고 `hum_birth_gift` 0.5 · 0.3 · 0.15. 아이 병사(첫해 · 1~15세)를 따로 적는다.
5. **구경꾼 읽기**: `runs/wk/aim-1207/ww-summary.txt` · `ww-{marked,nearest}-{11,13}.txt`. "침 ÷ 닿은 줄" 이중 비 marked 11 1.278 · nearest 11 1.012 · marked 13 1.131 · nearest 13 확인. 넷이면 status 관찰 칸(nearest만 1 근처면 "구경꾼 값은 조준 규칙이 만든 것 · 약하게").
6. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / `fecund-gene` · `herb` 합치기(`hum_p` 162 = 소리 · 163 = 병) · 출산 어미 사망 / `pred_throw_release` / 알 먹기도 치기 출력을 읽음.

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩(announcement 12/07 21:18).
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3G` · `<레포>/.venv/bin/python` · 첫 실패에서 멈춤 · rc 찍기). 새 캐시로 `test_combo` 통째는 3G에 걸린다 → 마지막 통합 시험은 따로.
- 꺼짐 해시는 `runs/wk/offhash20.py <코드 폴더>`(앞 코드 사본과 비교). 새 `NUMBA_CACHE_DIR`의 첫 컴파일은 20 ~ 30분이고 메모리 4G를 넘을 수 있다(12/07 측정이 첫 컴파일 중 죽음).

## sonnet + advisor opus 시험 기록
첫 ~ 일곱째: advisor 1번씩 · 맥락 21 ~ 32만. 여덟째: advisor 2번 · 배치 20 코드와 시험까지 · 고친 것 2(njit 빠짐 · 표 자리) · 맥락 23만.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — `kk-e-combo-b20c` · `kk-e2-full`
- `grep -v '^rss' <메인 체크아웃>/runs/wk/combo2-1207.unit.log | tail -8` — 측정이 어디까지 갔는지
- 끝난 것: 조합 ① × ② push(0e5f39ff) · 배치 20 push(76c29285 · daef687d · test_combo 14 + 배치 번호 12 통과) · 병 고침 `hum_sick_size`

## 교훈 (상황 → 찾을 곳)
- 새 저장 칸은 `HASH_DEFAULTS`에(바로 아래 `UNSAVED_DEFAULTS`가 아니다 — 옛 체크포인트를 못 읽는다). 꺼짐 해시가 잡아 준다.
- 파이썬 함수 앞에 커널을 끼워 넣을 때 `@njit` 장식을 빠뜨리지 않는다.
- 새 뇌 블록 → `docs/combo-action-design.md` "짓기 나눔"과 "배치 20 짓기 명세"의 공통 규칙.
- systemd 유닛에는 `~/.local/bin`이 없다 → `"$HOME/.local/bin/memcap"`. 대기형 유닛은 `--bg 이름 --force`.
- 호칭 훅은 Bash 명령 전체를 막는다: 사적 파일 쓰기와 `git commit`을 한 명령에 넣지 않는다. git은 `git -C <폴더>`(`cd … && git`은 막힌다).
- 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
