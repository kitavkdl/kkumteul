# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-09 03:45 ET · 지출 측정 끝(24a8535f) · announcement에 보고함 · 맡은 일 없음
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`, 먼저 `origin/main`을 합친다).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/09 02:48 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 직접 말: 없음(announcement 전언만).

1. **굶음 원인 줄 마지막 판**(announcement · 12/09 03:27 ET 지시 · 이 판으로 줄을 닫음 · 같은 저장 · 씨앗 12·13·14 · 측정만 · 공용 잠금 · engine `kk-eng-ramp`와 번갈아 · 돌리는 법은 지난 판 그대로 `runs/wk/learn-1208/mk_spend.py` → `meas_spend.py` · `chain_spend.sh` · `run_spend.sh`를 복사해 새 이름으로(`s3-`)). 같이 적을 것: ① `st.after_move`(stages.py 584~)를 잠 할인 · 학습 비용 · 길 환급으로 쪼개 개체별로 적기 ② `st.give`(stages.py 783~)를 주는 쪽 × 받는 쪽(켬→끔 · 끔→켬 · 같은 무리끼리) 건수와 양, 받는 쪽이 준 이에게 되돌려 주는지(짝별 주고받음 균형), 주는 쪽이 친족인지(`s.parent`·`s.father`) ③ 켬이 끔에게서 받아 가는 꼴이면 받기 전후 켬의 주의(`SCO_FWIN` · 개체 칸 주목)와 다가감(거리) — 배워서 얻어먹는 법을 익힌 것인지. 판정 느슨하게 · 끝나면 결과를 `results.md` 맨 아래 · `status.md` · `status-history.md`에 적고 커밋 · push → announcement에 한 장. 목표 ①(규범)로 이어지는 새 실마리라는 것이 announcement의 까닭. 지난 판(지출 측정 24a8535f): 끔의 수지가 먹은 양의 약 4% 낮고 그 차를 `st.after_move` 약 절반과 `st.give` 약 절반이 나눠 가짐 · 켬 순수령 +6 대 끔 순제공 −11(×1e-5/스텝) · 읽기 `read_spend.py`.
2. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤 — 치기 진단에서 때린 이를 더 치는 것은 보였으니(자리 효과 안 뺌) 다시 보고 쓴다.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only` · `brain2_hurt_decay`(켜지 않기로 · 세계 시간을 5배로 잘게 할 때 다시 볼 값)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 시간에 걸린 값은 먼저 **1스텝 = 2.6일**로 환산해 사람 실측과 견준다.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 실험: 시작 기준 = 상한 + 여유 2G(사용자 결정 12/08) · 하나씩 · 공용 잠금 · `oom_score_adj` 800 이상(메인은 500). 판 도구 `runs/wk/learn-1208/run_hit.sh`는 `cap` · `need-mb` 파일을 읽는다(지금 4G · 6144).
- 시험은 파일 하나씩, `memcap`. 새 캐시의 첫 시험은 10분을 넘으니 백그라운드로.
- 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 상주 · 얼린 사본에서 돎)는 끄지 않는다.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 101자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- `memcap`은 안에서 `oom_score_adj`를 500으로 덮는다 → 바깥에서 800을 써도 소용없음. `memcap -- bash -c 'echo 800 > /proc/self/oom_score_adj; exec "$@"' _ …`.
- 새 numba 캐시의 첫 판을 상한 3G(+swap 1G)로 → 컴파일 중 rc=137. 새 캐시의 첫 판은 5G(캐시가 찬 뒤 RAM 최대 2.1G).
- `systemd-run`에 `run2.sh`를 바로 걸기 → 실행 권한이 없어 203/EXEC. `bash <스크립트>`로 걸고, 몇 초 뒤 `is-active`를 확인한 다음에 "걸었다"고 보고한다.
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 맛 장치 시험에 `preset=ext` → 설정 검증에서 멈춤. `preset=taste`.
- 얼린 사본에 `kkumteul tests scenarios scripts`만 담기 → 맛 시험 8건 실패. `wayfinder/`도 담는다.
- `cd <폴더> && git …` → 훅이 막음. `git -C <폴더>`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 도는 판과 여유(`kk-e3-*`는 없어야 정상)
- 끝난 것: 치기 진단 8040cf1d("덜 치기 때문"은 약하게 없음 · 생존 차는 주로 굶음, 까닭 모름 · 읽기 `runs/wk/learn-1208/read_hit.py`)
- 끝난 것: 흔적 대 탈 시차 fd81f651 · 독 충동 스위치 d55db7ca · 메인 A·B 치기 읽기 3f0df1f8
