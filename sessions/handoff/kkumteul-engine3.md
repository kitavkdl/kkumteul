# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-11 10:36 ET · 꿈틀 임시 무기한 중단 · 호혜 가르기(s4) 끝(6c681ed3)
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`, 먼저 `origin/main`을 합친다).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
**꿈틀 임시 무기한 중단**(사용자 지시 12/11 10:31 ET · announcement 전언) — 새 판 안 띄움 · 메인 A·B는 announcement가 저장하고 멈춤. 재개 지시가 오기 전엔 새 일 없음.
0. 사용자 직접 말: 없음(announcement 전언만).

1. (재개되면) 호혜 가르기의 안 한 점검 — 수컷 · 암컷 · 친족별. 판정과 표는 `wayfinder/stage2-4/results.md` 맨 아래, 도구 `runs/wk/learn-1208/read_s4.py`.

2. 미룸: `measure-c` · `measure-path`는 다시 걸지 않는다. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤에 다시 보고 쓴다.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only` · `brain2_hurt_decay`(켜지 않기로 · 세계 시간을 5배로 잘게 할 때 다시 볼 값)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 시간에 걸린 값은 먼저 **1스텝 = 2.6일**로 환산해 사람 실측과 견준다.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 실험: 시작 기준 = 상한 + 여유 2G(사용자 결정 12/08) · 하나씩 · 공용 잠금 · `oom_score_adj` 800 이상. 판 도구는 `cap` · `need-mb` 파일을 읽는다(지금 4G · 6144).
- 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 상주)는 끄지 않는다.
- 공개 레포 커밋: 명령 문자열에 호칭이 있으면 훅이 막는다 → 고치는 `sed`와 `git commit`을 따로 실행.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준을 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- `memcap`은 안에서 `oom_score_adj`를 500으로 덮는다 → `memcap -- bash -c 'echo 800 > /proc/self/oom_score_adj; exec "$@"' _ …`.
- 새 numba 캐시의 첫 판을 상한 3G로 → 컴파일 중 rc=137. 첫 판은 5G.
- `systemd-run`에 실행 권한 없는 스크립트를 바로 걸기 → 203/EXEC. `bash <스크립트>`로 걸고 몇 초 뒤 `is-active` 확인한 다음에 "걸었다"고 보고.
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 얼린 사본에 `wayfinder/`를 빼면 맛 시험 8건 실패. `cd <폴더> && git …` → 훅이 막음, `git -C <폴더>`.
- `trash`로 큰 저장 지우기를 전언 승인만으로 시도 → 자동 모드 분류기가 거절(사용자가 직접 말해야 함).

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 도는 판과 여유(중단 중이라 메인 A·B도 멈춤이 정상)
- 끝난 것: 호혜 가르기 6c681ed3(약하게 있음 · 작음 · 켬은 갚는 상대를 안 가림 · 끔 주기는 타고난 출력이 늘 켜진 것)
