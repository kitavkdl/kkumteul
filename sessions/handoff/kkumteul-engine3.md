# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 15:03 ET · announcement의 새 진단 지시를 옮겨 적음(아직 시작 전)
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
0. 사용자 직접 말: 없음(announcement 전언만).

1. **바로 시작 — "평생 배움의 생존 이득이 그냥 덜 치기 때문인가" 진단**(사용자 방향 12/08 15:01 · announcement 전언 · 시간 쪼개기보다 먼저). 먼저 가지에 `main`을 합친다(CLAUDE.md에 새 줄 3d6649ae: 판정 전에 판 전체 상태 확인 · 무작위 실험은 시드를 바꿔 여러 번).
   - 알려진 것(announcement 값 · 내가 대조 전): (가)의 `a-ga.npz`에는 개체별 치기 · 맞음 칸이 없어 기존 기록으로는 못 가름. (가)에서 맞아 죽음 켬 0 / 끔 2, 굶음 106 / 145, 병 156 / 145.
   - ① (가)와 같은 저장(91,706,000) · 같은 설정 · 개체 반반(`learn_off_frac=0.5`)으로 10,000스텝 한 판 다시. 개체마다 **친 수 · 맞은 수 · 치기에 쓴 에너지 · 맞아 잃은 에너지 · 상처 때문에 더 쓴 에너지**를 적는다. 세계 동작 · rng 순서는 안 바꾸고 기존 칸이 `a-ga.npz`와 같은지 대조. (가)의 코드는 22e0be99 + 맛 칸 막기 얼린 사본(`results.md`의 (가) 절).
   - ② 읽기: ㉠ 켬/끔의 친 수 · 맞은 수가 정말 다른가 ㉡ 치기로 잃은 에너지 차이가 먹은 양 차이에 견줘 얼마나 큰가 ㉢ 친 수가 비슷한 개체끼리도 생존 차이가 남는가 ㉣ 나이별 먹은 양이 다른가(개체 평균 0.00877 / 0.00781이 나이 구성 탓인가).
   - ③ 상대 가리기(같은 판): X에게 맞은 개체가 그 뒤 X를 치는 정도 대 곁의 다른 개체를 치는 정도. 켬/끔 따로 · 마주친 기회로 나눔. `scripts/hitwatch.py`가 맞으면 쓴다.
   - ④ 한 번의 마주침(닿는 거리에 이어서 머문 스텝 수)의 중앙값 · 분포 — 시간 쪼개기 설계가 쓴다.
   - 조건: 메모리 문턱 7G · 상한 3G · 하나씩. 실험 프로세스 `oom_score_adj` **800 이상**(메인은 500). 메인 A · B는 안 건드림.
   - 완료: "약하게 있음 / 없음 / 모름" 판정 → `wayfinder/stage2-4/results.md` · `docs/status.md`(이력은 `docs/status-history.md`) 커밋 · push → announcement에 세 줄 + 커밋 번호.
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
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 101자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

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
- 끝난 것: 흔적 대 탈 시차 fd81f651 · 독 충동 스위치 d55db7ca · 메인 A·B 치기 읽기 3f0df1f8(배움 켠 A는 사람 · 사냥감 모두 덜 침(약하게) · 가려 삼가는 것은 아님 · 어느 배움 부품인지 모름)
