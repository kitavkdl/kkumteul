# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 05:00 ET · (다) 보고 · 문서 main 반영(8c64a3e5) · (라) 도는 중 → (나)
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
- 사용자 취침 중(12/08 01:11 ET부터) — 전역 sleep 문서대로(화면 최소 · 끝에 3줄).

0. 사용자 말(announcement 전언)
- 12/08 00:38 "새로운 시스템을 더 얹기보다 단순한 세계에서 작동했던 '결과와의 선명한 연결'을 사람 닮은 세계로 그대로 옮겨오는 다리 놓기가 가장 빠른 길" → 1번

1. **배움 비교(꿈틀 전체의 맨 앞).** (라) → (나) 결과 받기.
   - 자리 `runs/wk/learn-1208/`(작업 폴더 아래). 유닛 `kk-e3-learn-chain4`(`pre4.sh`)가 10,000스텝씩 `a-ra`(04:55 시작) → `a-na`. 판 하나 25~40분. 기다리는 동안 백그라운드 대기 하나. 다른 `kk-e3-learn-*` 옛 유닛은 스스로 끝남(무시).
   - 결과는 나오는 대로 announcement에: `wean.py out/a-ra.npz`(젖 뗀 뒤 7 · 15 · 30 · 40살) + 로그의 어른 묶음. 독 몫은 **들판 기준** = 로그의 "독 끼니 누계 분자 ÷ 들판 A/B 끼니 합"(무리별 "독 끼니 몫"은 덤불 끼니가 섞여 비교에 안 씀). (다)는 0.505였다.
   - 그 뒤 `wayfinder/stage2-4/results.md` · `docs/status.md` · `docs/status-history.md`에(origin/main에서 딴 임시 worktree에서 `git -C`로 커밋 · push).
   - 판정: 방향이 같고 크기가 보이면 "(약하게) 있음", 아니면 "안 보임". 아기 사망은 배움 효과로 안 읽음.
   - 맛 판 한계(보고에 붙임): 덤불이 시야에서 A와 같은 +로 물듦 · 맛 기억 → 피함의 타고난 길 없음("맛 배움 소용없다"로 안 적음) · (라)는 끈 개체가 독을 대신 먹어 주니 전원 배우는 세계와 이득 크기가 다를 수 있음.
   - **판은 systemd 유닛 `kk-e3-learn-*`로만**(engine2 대기열이 이 이름에 양보). 공용 잠금 `/tmp/kk-py.lock`.
2. **(다) 다시 — engine이 합친 뒤**(급하지 않음): `engine3-wip`는 main에 합치지 않는다(engine의 `taste-path-1208`에 다 들어 있고 engine이 합침 · 맛 시험 통과는 04:30에 알림). 설정에 `--set taste_act_sc=0.7 --set taste_act_jaw=0.7 --set taste_act_nolike=1.0`. 새로 얼리는 사본에 `wayfinder/`도. **띄우기 전에 `meas_learn.py`에 무리별 덤불 끼니 계수를 넣어 켬/끔의 들판 독 몫이 나오게**(없으면 그 판은 헛돈다).
3. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬. "맞은 쪽으로 안 돌아봄"(추정 · 시선 쪽)은 메인 세계 뒤.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only`(가지에만)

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
- 얼린 사본에 `kkumteul tests scenarios scripts`만 담기 → 맛 시험 8건 실패. `wayfinder/`도 담는다.
- `cd <폴더> && git …` → 훅이 막음. `git -C <폴더>`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 무엇이 도는지
- `D=.claude/worktrees/engine3/runs/wk/learn-1208; grep -h '^==' $D/a-r*.log $D/a-n*.log | cut -c1-250` — (라) · (나)가 어디까지
- 끝난 것: (가) 7eb977f7 · 덤불 · 맞음 7팔 47dd869f(메인 세계 모두 끔) · (다) 8c64a3e5
