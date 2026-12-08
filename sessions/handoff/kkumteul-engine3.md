# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-07 20:14 ET · 길 환급 버그 고침 · 측정 셋 걸어 둠(meas2-c → meas-c → meas-path) · 실측 값은 아직
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip` · main에 올릴 때는 `engine3`에 합쳐 `git push origin HEAD:main`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`. **긴 판은 띄우지 않는다.**

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07)
- 16:48 "구현할 것들 싹다 하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서" → 구현함 · 실측 대기(1번)
- 18:09 "덤불 독차지는 그냥 자연스럽게 독차지가 되어야지 무조건 소유로 낙인을 찍는건 말이 안된다고 생각하기는 하는데 나는" → 메인 세계 · 비교군 `bush_single=0`, 대신할 장치 지음 · 실측 대기
1. **측정 기다렸다가 읽고 announcement에 보고**(`runs/wk/sc-food-1207/` · 작업 폴더 기준. 백그라운드 until 반복으로 기다린다)
   - **먼저** `kk-e3-measure2-c`(a1808669) → `meas2-c/`: 시험 7파일 → 해시 → 예비 → `base`(옛 반사) · `hit-new` · `hit-hold` · `pick032` · `pick032-push` · `pick032-push-stun` · `pick0.16-push-stun`(0.16은 사람 범위 밖의 위쪽 비교값). 로그 `measure2-c.log`. **`== base`가 찍히면 끝나는 시각 어림을 announcement에 보낸다.**
   - 다음 `kk-e3-measure-c`(a1808669 · 팔 11 · `sound` 맨 끝) → `meas-c/`. `bush-own-human`(0.014)은 참고 값.
   - 끝 `kk-e3-measure-path`(909d9689) → `meas-path/`: 시험(`test_path_size`) · 해시 · `off` / `on` — 아이 길 순이익이 먹은 값의 몇 % · 머릿수 · 아이 죽음. `path.py`는 아직 안 돌려 봤다(40스텝 예비가 먼저).
   - 앞서 건 `meas` · `meas2` · `meas-b` · `meas2-b`의 `failed`는 무시(시험에서 스스로 멈춤).
   - 보고할 값(announcement): 팔마다 머릿수 · 어른 굶음(병사 뺀 값) · 병사 따로 / 맞음 = **때린 그 개체에 묶인 몫**(`hit-hold` 대 `base` · "때린 개체를 아는 맞음"이 맞음의 절반 아래면 안 믿는다) / 덤불 = 치기 · 한 마리 몫(주인 규칙 · ÷n · 0.014 · 0.032 · 0.16) · 갓난이 움직임 · 안긴 아기 거리 / 눈 값 항 · 소리 칸 몫 · 짝 팔 태어남 · 번식 문 값 분포(`repro_gate_min` 값은 이걸 보고).
   - 켤 기준: `brain2_hit_hold`는 때린 개체를 묶는 몫이 옛 반사만큼 나올 때만. `hit_stops_eat`(1스텝 ≈ 3일 못 먹음)은 `pick032-push` 대 `-stun`을 보고 announcement가 정한다. **`hum_path_size`는 메인 세계 · 비교군 둘 다 켠다.**
2. 시험 · 해시 통과 뒤 `engine3`에 합쳐 push · `docs/status.md`. engine2의 합치기 연습 가지(`merge-1207`)에 909d9689까지 알림. 완료 기준: 시험 통과 + 끈 상태 해시 같음 + 보고.

## 지은 스위치 (`engine3-wip` · 모두 기본 꺼짐)
- 7aa937a4: `mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt`
- 14b86157 · dea8f0e4: `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out`(시험 `test_gate_mate_sound.py`)
- 2ce96b32: `bush_pick`(0 = ÷n). 사람 기준 ≈ 0.032(임시 결정 · `bush.py` 머리말)
- 72082b6a: `collide_mass` · `hit_stops_eat` · `brain2_hit_hold`(권장 2 · 임시 결정). 시험 `test_push_stun_hold.py`
- 909d9689: `hum_path_size`(길 환급에 몸 크기 · `hum_p` 칸 `HU_BODY2_0 + 4`)

## 알아 둘 것
- 낱말 "mine"의 덤불 쪽은 주인 표지만 읽는다 → `bush_single`을 끄면 든 것에만 남는다.
- 아비의 자식 기억은 안 지었다(아비 id 기록 · 닿음 옥시토신 · `mate_oxt`뿐).
- 시험 묶음(`summary.txt`, 76244ffc)은 끝남: 깨진 셋은 원인 확인 · 고침, 끈 상태 해시 같음.

## 지킬 것
- 사람이 타고나는 생리와 환경만. 특정 행동을 이끄는 장치(지키면 이득 등) 금지. 값은 사람 실측이 기본. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기(`aim_agent`는 읽기만) · 조합 행동 · **뇌 배치 19**. engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩(전체 pytest는 세 줄을 합친 뒤 한 번). `memcap`, rc 137 확인.
- 측정을 걸기 전에, 스크립트가 먼저 돌리는 시험이 그 커밋에서 통과하는지 본다(두 번 멈출 뻔함). 빈 numba 캐시의 첫 시험은 3G로 모자란다 → 4G.

## 막다른 길
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 스크립트가 스스로 끝나게 두고 새 이름 · 새 폴더로 건다.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --no-legend; free -m` — 측정이 도는지
- `D=.claude/worktrees/engine3/runs/wk/sc-food-1207; tail -n 6 $D/measure2-c.log $D/measure-c.log $D/measure-path.log; ls $D/meas*-c/done $D/meas*-c/failed $D/meas-path/done $D/meas-path/failed 2>/dev/null` — 어디까지
- `git -C .claude/worktrees/engine3 log --oneline -3 engine3-wip` — WIP 커밋 위치
