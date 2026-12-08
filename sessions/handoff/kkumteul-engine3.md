# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-07 19:55 ET · 끈 상태 해시 같음 · 측정을 a1808669로 걸어 둠(meas2-c → meas-c) · 실측 값은 아직
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip` · main에 올릴 때는 `engine3`에 합쳐 `git push origin HEAD:main`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`. **긴 판은 띄우지 않는다.**

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07)
- 16:48 "구현할 것들 싹다 하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서" → 구현함 · 실측 도는 중(1번)
- 18:09 "덤불 독차지는 그냥 자연스럽게 독차지가 되어야지 무조건 소유로 낙인을 찍는건 말이 안된다고 생각하기는 하는데 나는" → 메인 세계 · 비교군 `bush_single=0`, 대신할 장치 지음 · 실측 도는 중
1. **결과 읽고 announcement에 보고**(`runs/wk/sc-food-1207/` · 작업 폴더 기준)
   - `kk-e3-verify` → `summary.txt`. `failed`로 끝난다: `test_brain_choice` · `test_sex` · `test_preflight`. 앞 둘은 시험 쪽 실수(그 시험만 다시 돌려 통과 확인), preflight는 스위치 분류 빠짐(15a30b47에서 고침). **그 밖의 rc≠0과 `해시 같음` 줄을 본다.**
   - `kk-e3-measure-c`(a1808669 · `measure-c.sh` · 팔 11 × 2,000스텝 · `sound` 맨 끝) → `meas-c/<팔>.txt`, `meas-c/done` / `failed`. `meas2-c`가 끝난 뒤 돈다. `bush-own-human`(0.014)은 참고 값. 앞서 건 `meas` · `meas2` · `meas-b` · `meas2-b`의 `failed`는 무시(시험에서 스스로 멈춤).
   - **먼저 볼 것** `kk-e3-measure2-c`(a1808669 · `measure2-c.sh` · `meas2.py`) → `meas2-c/`: 시험 7파일 → 끈 상태 해시 → 40스텝 예비 → `base`(옛 반사) · `hit-new` · `hit-hold` · `pick032` · `pick032-push` · `pick032-push-stun` · `pick0.16-push-stun`(0.16은 사람 범위 밖의 위쪽 비교값). `meas2-c/done` / `failed` · 로그 `measure2-c.log`. 첫 팔이 돌면 끝나는 시각 어림을 announcement에 보낸다.
   - announcement(18:50): 팔마다 머릿수 · 어른 굶음(병사 뺀 값) · 병사를 따로 · 맞음은 맞게 묶인 몫과 옛 반사 대비 크기. `hit_stops_eat`(1스텝 ≈ 3일 못 먹음)은 `pick032-push` 대 `pick032-push-stun`을 보고 announcement가 켤지 정한다. main에는 시험 묶음 · 해시 통과 뒤에만.
   - 걸어 둔 스크립트는 도는 동안 고치지 않는다(멈추고 고친다).
   - 보고할 값: 맞음 = **때린 그 개체에 묶인 몫**(`hit-hold` 대 `base`. "때린 개체를 아는 맞음"이 맞음의 절반 아래면 믿지 않는다) / 덤불 = 머릿수 · 어른 굶음 · 치기 · 한 마리 몫(주인 규칙 · ÷n · 0.014 · 0.032 · 0.16) · 갓난이 움직임 · 안긴 아기 거리 / 눈 값 항 · 소리 칸 몫 · 짝 팔의 태어남 · 번식 문 값 분포(`repro_gate_min` 값은 이걸 보고).
   - 켤 기준(announcement 18:20): `brain2_hit_hold`는 때린 개체를 묶는 몫이 옛 반사만큼 나올 때만 메인 세계에. 아니면 옛 반사 유지.
   - 통과하면 `engine3`에 합쳐 push · `docs/status.md`. 완료 기준: 시험 통과 + 끈 상태 해시 같음 + 보고.
2. 시험 없던 스위치 5개는 `tests/test_gate_mate_sound.py`(16개 통과 · 15a30b47).

## 지은 스위치 (`engine3-wip` · 모두 기본 꺼짐)
- 7aa937a4: `mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt`
- 14b86157: `repro_gate_min` · `mate_touch` · `mate_choice_sc`
- dea8f0e4: `brain2_sc_sound` · `brain2_sc_hit_out`
- 2ce96b32: `bush_pick`(0 = ÷n). 사람 기준 ≈ 0.032(임시 결정 · 근거는 `bush.py` 머리말)
- 72082b6a: `collide_mass` · `hit_stops_eat`(젖 · 건네받기는 안 막음) · `brain2_hit_hold`(권장 2 · 임시 결정). 시험 `tests/test_push_stun_hold.py`

## 알아 둘 것
- 낱말 "mine"의 덤불 쪽은 주인 표지만 읽는다 → `bush_single`을 끄면 든 것에만 남는다.
- 아비의 자식 기억은 안 지었다(아비 id 기록 · 닿음 옥시토신 · `mate_oxt`뿐).

## 지킬 것
- 사람이 타고나는 생리와 환경만. 특정 행동을 이끄는 장치(지키면 이득 등) 금지. 값은 사람 실측이 기본. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기(`aim_agent`는 읽기만) · 조합 행동 · **뇌 배치 19**(바꾸려면 main에 오른 뒤 20). engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩(전체 pytest는 세 줄을 합친 뒤 한 번). 새 캐시에서는 파일 하나가 10분을 넘을 수 있다 → 백그라운드로. `kk-py.lock`은 4G 넘는 작업만, `memcap`, rc 137 확인.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --no-legend; free -m` — 시험 · 측정이 도는지
- `D=.claude/worktrees/engine3/runs/wk/sc-food-1207; cat $D/summary.txt; tail -n 6 $D/measure-c.log $D/measure2-c.log; ls $D/meas-c/done $D/meas-c/failed $D/meas2-c/done $D/meas2-c/failed 2>/dev/null` — 어디까지
- `git -C .claude/worktrees/engine3 log --oneline -3 engine3-wip` — WIP 커밋 위치
