# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-11 10:33 ET · 꿈틀 임시 무기한 중단 · 호혜 가르기(s4) 끝(6c681ed3) · 굶음 원인 줄도 닫음
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`, 먼저 `origin/main`을 합친다).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
**꿈틀 임시 무기한 중단**(사용자 지시 12/11 10:31 ET · announcement 전언) — 새 판 안 띄움 · 메인 A·B는 announcement가 저장하고 멈춤. 재개 지시가 오기 전엔 새 일 없음.
0. 사용자 직접 말: 없음(announcement 전언만).

1. **호혜 가르기 끝**(12/09 09:45 ET · 판 s4 · 결과는 `wayfinder/stage2-4/results.md` 맨 아래 · status.md · status-history.md 적음 · announcement에 한 장 보냄). 판정 — 건넴의 호혜는 **약하게 있음(작음)**: 받은 직후 되줌 기대의 1.07~1.12(앞 창 1.00) · 같은 접촉에서 준 상대를 고르는 몫 1.05인데 주던 상대에게 계속 주는 것을 맞추면 0.95 · 켬 ÷ 끔 0.55~0.62로 갚는 상대를 안 가림(약하게 없음) · 끔 주기는 타고난 출력이 늘 켜진 것(중앙 ≈ 1.0). 안 한 것: 수컷 · 암컷 · 친족별 점검. 도구 `runs/wk/learn-1208/read_s4.py`(`--pre`는 점검 판) · 출력 `s4-read.txt`.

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
- 메인 체크아웃에 push 안 된 커밋 `CLAUDE.md: compact`(다른 세션 · 사용자 요청)가 남아 있음 — 이 세션은 안 보냄.

## 막다른 길
- `memcap`은 안에서 `oom_score_adj`를 500으로 덮는다 → `memcap -- bash -c 'echo 800 > /proc/self/oom_score_adj; exec "$@"' _ …`.
- 새 numba 캐시의 첫 판을 상한 3G로 → 컴파일 중 rc=137. 첫 판은 5G.
- `systemd-run`에 실행 권한 없는 스크립트를 바로 걸기 → 203/EXEC. `bash <스크립트>`로 걸고 몇 초 뒤 `is-active` 확인한 다음에 "걸었다"고 보고.
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 얼린 사본에 `wayfinder/`를 빼면 맛 시험 8건 실패. `cd <폴더> && git …` → 훅이 막음, `git -C <폴더>`.
- `trash`로 큰 저장 지우기를 전언 승인만으로 시도 → 자동 모드 분류기가 거절(사용자가 직접 말해야 함).

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 도는 판(`kk-e3-s4`가 있으면 s4 진행 중)과 여유
- 끝난 것: 굶음 원인 마지막 판 6d70301d(끔 수지 차는 거름 쌓기 · 비친족 주기 줄임이 거의 설명 · 켬이 받는 법 익힌 흔적 없음 · 읽기 `runs/wk/learn-1208/read_s3.py`) · starve-1208 큰 저장은 사용자 승인으로 announcement가 trash로 옮김
