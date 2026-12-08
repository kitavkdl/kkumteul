# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 08:53 ET · 독 충동 스위치 줄 닫음(d55db7ca · 기본 끔) · announcement의 다음 일 대기
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
- 사용자 취침 중(12/08 01:11 ET부터 · 깨어남 확인 못 함) — 전역 sleep 문서대로(화면 최소 · 끝에 3줄).

0. 사용자 직접 말: 없음(announcement 전언만).

1. **메인 세계 읽기 — 바로 시작(announcement 12/08 08:53 지시 · 아직 안 함 · 새 판 없음 · 읽기만).** 가지에 `main`을 먼저 합친다.
   - 물음: 평생 배움을 끈 B가 왜 A보다 훨씬 많이 치나. 같은 스텝 구간(91,707,000 ~ 91,749,000)에서 맞아 죽은 수 A 15 / B 85, 첫 3,000스텝 치기 2,027 / 5,374(announcement가 준 값 · 내가 대조 전). 목표 ①과 닿는 까닭: 겪어 배워 덜 치게 된다면 "서로 삼가는 일"의 첫 재료.
   - ㉠ `runs/wk/main-a` · `main-b`(메인 체크아웃 쪽 `runs/`)의 `stats.jsonl`에서 치기 수를 머릿수로 나눠 시간에 따라(누계 칸은 차이로). 차이가 이어지는지 처음만인지부터.
   - ㉡ 누가 누구를 치나(먹이 다툼 · 되갚기 · 겨냥 없음 — `aim_attack_*` · `contest_hits`)로 나눠 어느 몫이 다른지.
   - ㉢ 까닭 후보: 가) A의 개체가 맞거나 손해를 겪고 덜 치게 됨 나) B는 출발 때 어른의 배운 값을 지워 생긴 차이(그렇다면 새로 태어난 개체만 남으면 줄어야 함) 다) 조준 규칙이 만든 것. 기록으로 못 가르면 "모름".
   - 조심: 세계가 하나씩이라 "약하게 있음 / 약하게 없음"까지만. 도는 판은 멈추거나 바꾸지 않는다. 규범의 증거라고 쓰지 않는다.
   - 완료: 결과 문서(`wayfinder/stage2-4/results.md`) · `docs/status.md`에 적어 커밋 · push → announcement에 세 줄 + 커밋 번호.
2. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤.

- 판 도구(`runs/wk/learn-1208/`): `run2.sh`(문턱 `need-mb` 7168 · 상한 `cap` 3G) · `meas_learn2.py` · `wean.py` · `probe3.sh` + `probe_lag.py` · `test_c.sh` · 얼린 사본 `code3` · 캐시 `nbc3`(d55db7ca와 같은 코드).

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only` · `brain2_hurt_decay`(켜지 않기로 · 세계 시간을 5배로 잘게 할 때 다시 볼 값)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 시간에 걸린 값은 먼저 **1스텝 = 2.6일**로 환산해 사람 실측과 견준다.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩. `memcap`, 공용 잠금 + 여유(상한 + 2GB) 확인. 새 캐시의 첫 시험은 10분을 넘으니 백그라운드로.
- 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 상주 · 얼린 사본에서 돎)는 끄지 않는다.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 57자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- `systemd-run`에 `run2.sh`를 바로 걸기 → 실행 권한이 없어 203/EXEC로 즉사. `bash <스크립트>`로 걸고, 몇 초 뒤 `systemctl --user is-active`를 확인한 다음에 "걸었다"고 보고한다.
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 메모리 문턱을 7G → 5G로 낮춰 띄우기 → available 1.7G까지 떨어지고 대기 셸이 자동 종료됨. announcement 결정: 낮추지 않는다.
- 맛 장치 시험에 `preset=ext` → 설정 검증에서 멈춤. `preset=taste`.
- 얼린 사본에 `kkumteul tests scenarios scripts`만 담기 → 맛 시험 8건 실패. `wayfinder/`도 담는다.
- `cd <폴더> && git …` → 훅이 막음. `git -C <폴더>`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 무엇이 도는지(내 `kk-e3-*` 유닛은 없어야 정상)
- 끝난 것: 맛 길 끔/켬 2b6cc28a · 흔적 대 탈 시차 fd81f651 · a4737ed9 · 독 충동 스위치 d55db7ca
