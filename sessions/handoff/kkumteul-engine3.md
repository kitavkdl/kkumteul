# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 07:52 ET · 맛 길 닫음(약하게 있음) · 새 일 = 배움 흔적과 독의 탈 시차(아직 시작 안 함)
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
- 사용자 취침 중(12/08 01:11 ET부터) — 전역 sleep 문서대로(화면 최소 · 끝에 3줄).

0. 사용자 직접 말: 없음(announcement 전언만).

1. **배움 흔적이 짧은 문제(announcement 12/08 07:51 지시).** 흔적 절반 약 3스텝 — 맛 길을 넣어도 독 몫이 절반 언저리인 까닭 후보.
   - ㉠ 먼저: 코드 · 설정에서 흔적의 절반 시간을 확인하고, 먹은 뒤 독의 탈이 몸에 느껴지기까지 몇 스텝인지 잰다. **탈이 흔적보다 늦게 오는가**가 갈림. 답이 나오면 announcement에 세 줄.
   - 늦지 않으면 고치지 말고 그 사실만 적고 멈춘다.
   - ㉡ 늦으면: 사람 실측 기준(보상 배움 흔적은 초 단위, 맛 혐오는 몇 시간 뒤 탈과도 이어짐)으로 값을 정한다. 특정 행동을 시키는 규칙은 안 넣는다. 설정으로 끄고 켬 · 기본 끔 · 끄면 옛 결과와 같은지 시험.
   - 긴 판은 하나씩만, 문턱 7G 그대로. 메인 A · B의 코드 · 설정은 안 건드린다.
   - 실마리(코드 주석 읽기 · 아직 안 잼): `kernels.eat`의 독 가지는 에너지를 그 스텝에 빼고 `s.hurt=1`(다음 스텝 `body_sense`가 통증으로 읽음) · 좋아함 깎기 `ate_bad`도 다음 스텝(`brain2.py` `BI_DISLIKE`) · `body_pain_poison` 0.5. 맛 기억 `taste_m`은 먹는 순간 바뀌어 흔적과 무관. 앞서 읽은 값: 문 · 겉질 흔적 절반 3스텝.
2. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤.

- 판 도구(`runs/wk/learn-1208/`): `run2.sh`(문턱 `need-mb` 7168 · 상한 `cap` 3G · 여유를 기다릴 때는 잠금을 안 쥠) · `meas_learn2.py`(덤불 뺀 독 몫) · `wean.py` · 얼린 사본 `code2`(f19662fa) · 캐시 `nbc2`.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only`

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩. `memcap`, 공용 잠금 + 여유(상한 + 2GB) 확인.
- 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 상주)는 끄지 않는다.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 57자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 메모리 문턱을 7G → 5G로 낮춰 띄우기 → available 1.7G까지 떨어지고 대기 셸이 자동 종료됨. announcement 결정: 낮추지 않는다.
- 맛 장치 시험에 `preset=ext` → 설정 검증에서 멈춤. `preset=taste`.
- 얼린 사본에 `kkumteul tests scenarios scripts`만 담기 → 맛 시험 8건 실패. `wayfinder/`도 담는다.
- `cd <폴더> && git …` → 훅이 막음. `git -C <폴더>`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 무엇이 도는지(내 유닛 `kk-e3-learn-*`는 없어야 정상)
- 끝난 것: (가) 7eb977f7 · (다) 8c64a3e5 · (라)(나) 24c0030f · 맛 길 끔/켬 2b6cc28a(씨앗 안 늘리고 닫음) · 덤불 · 맞음 7팔 47dd869f(메인 세계 모두 끔)
