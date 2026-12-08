# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 03:36 ET · 배움 비교 (가) 끝 — "약하게 있음", 문서 main 반영(7eb977f7) · (다) → (라) → (나) 대기 중
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
- 사용자 취침 중(12/08 01:11 ET부터) — 전역 sleep 문서대로(화면 최소 · 끝에 3줄).

0. 사용자 말(announcement 전언)
- 12/08 00:38 "새로운 시스템을 더 얹기보다 단순한 세계에서 작동했던 '결과와의 선명한 연결'을 사람 닮은 세계로 그대로 옮겨오는 다리 놓기가 가장 빠른 길" → 1번
- 12/07 18:09 "덤불 독차지는 그냥 자연스럽게 독차지가 되어야지 무조건 소유로 낙인을 찍는건 말이 안된다고 생각하기는 하는데 나는" → 2번 측정 중

1. **배움 비교(꿈틀 전체의 맨 앞).** (다) → (라) → (나) 결과 받기.
   - 자리 `runs/wk/learn-1208/`(작업 폴더 아래). 유닛 `kk-e3-learn-chain3`(`pre3.sh`): 고친 맛 시험(`test3.log`)과 `test2.log`의 맛 시험 셋이 rc=0이면 10,000스텝씩 `a-da` → `a-ra` → `a-na`. 옛 `chain` · `pre`는 스스로 끝남(무시). 시험이 실패하면 판이 안 뜨니 로그부터.
   - 속도: 판 하나 약 40분(2,000스텝 8분). 공용 잠금 `/tmp/kk-py.lock`을 measure2 · engine2 실측과 나눠 씀. 기다리는 동안 백그라운드 대기 하나.
   - (다) 결과는 나오는 대로 announcement에: (가)와 같은 나이 기준 — `wean.py out/a-da.npz`(젖 뗀 뒤 7 · 15 · 30 · 40살) + 판 로그의 어른 묶음 · 독 몫 · "들판 A/B 끼니 누계". 그 뒤 `wayfinder/stage2-4/results.md`와 `docs/status.md`에(origin/main에서 딴 임시 worktree에서 커밋 · push).
   - 판정: 방향이 같고 크기가 보이면 "(약하게) 있음", 아니면 "안 보임". 아기 사망은 배움 효과로 안 읽음.
   - 맛 판 한계(보고에 붙임): 덤불이 시야에서 A와 같은 +로 물듦 · 맛 기억 → 피함의 타고난 길 없음(engine 몫 — 나오면 같은 설정으로 (다) 한 번 더, 음성이어도 "맛 배움 소용없다"로 안 적음) · (라)는 끈 개체가 독을 대신 먹어 주니 전원 배우는 세계와 이득 크기가 다를 수 있음.
   - announcement(03:34): 메인 세계 먹이는 지금 그대로 · engine2가 A · B 실측을 앞당김.
   - **판은 systemd 유닛 `kk-e3-learn-*`로만**(engine2 대기열이 이 이름에 양보).
2. **`kk-e3-measure2-c` 결과 보고**(`runs/wk/sc-food-1207/meas2-c/`, 팔 `base` · `hit-new` · `hit-hold` · `pick032` · `pick032-push` · `pick032-push-stun` · `pick0.16-push-stun` · 끝나면 `done`).
   - 팔마다 머릿수 · 어른 굶음(병사 뺀 값) · 병사 따로 / `hit-hold` 대 `base`의 "때린 그 개체에 묶임"("때린 개체를 아는 맞음"이 절반 아래면 안 믿음) / 덤불 한 마리 몫 · 갓난이 움직임 · 안긴 아기 거리.
   - `brain2_hit_hold`는 옛 반사만큼 묶일 때만. `hit_stops_eat`은 `-push` 대 `-stun`을 보고 announcement가 정함.
3. `engine3-wip` 올리기: 맛 시험 통과 뒤 engine 최종 `learn_off`(98731c54) 위에 f8e6c405(맛 칸 막기) · 984fa5da(`taste_field_only`) · df7b0097(시험 고침)을 합침. **`sense`의 `learn_off[i] == 0`일 때만 맛 칸 읽기가 빠지지 않게**, `kernels.py`의 `learn_off` 선언 위치는 engine 쪽(b2 앞)에 맞춤. `N_IP` 38 → 39라 `test_bush` · `test_pile` · `test_body` · `test_brain2_frame`도. main에 올리면 engine에 알림. 2번 통과분의 `docs/status.md`도(8ecef9f8까지는 main).
4. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick`(≈ 0.032 · 임시) · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only`(가지에만)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩. `memcap`, 공용 잠금 + 여유(상한 + 2GB) 확인.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 57자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 맛 장치 시험에 `preset=ext` → 설정 검증에서 멈춤. `preset=taste`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 무엇이 도는지
- `D=.claude/worktrees/engine3/runs/wk/learn-1208; cat $D/test3.log $D/test2.log; grep -h '^==' $D/a-d*.log $D/a-r*.log $D/a-n*.log | cut -c1-200` — 맛 시험과 (다)~(나)가 어디까지
- `ls .claude/worktrees/engine3/runs/wk/sc-food-1207/meas2-c` — 2번(`done`/`failed`)
- 끝난 것: 배움 점검 `c3b-200` 통과 · (가) 보고와 문서 7eb977f7
