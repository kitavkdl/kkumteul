# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-07 18:08 ET · 상구에 소리 방위 · 시야 밖 맞음 지음(로컬 가지 · 시험 안 돌림) · 지을 것은 다 지음
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(지금 가지 `engine3-wip` · main에 올릴 때는 `engine3` · `git push origin HEAD:main`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`. **긴 판은 띄우지 않는다.**

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07): 16:48 "구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서" → 구현은 함 · 시험 · 실측 아직(1~2번) · 06:11 "…지금과 같은 문제가 더 있었는지를 꼭 찾아줘" → 일부(아래 "찾은 것")
0-1. **announcement 지시(12/07 17:53)**: 멈춘 시험은 사용자 답이 원문으로 오기 전에 다시 띄우지 않는다. 코드는 로컬 가지 `engine3-wip`에만 커밋. 확인은 문법까지. 18:06 구현 끝남을 보고함.
1. **시험 · 해시**(다시 돌리라는 말을 받은 뒤): `git merge origin/main` → `bash runs/wk/sc-food-1207/run.sh`(파일 하나씩 · memcap · 새 시험 파일은 목록에 더함) → 통과하면 `engine3`에 합쳐 push · status.md. 완료 기준: 목록 통과 + 끈 상태 해시 같음.
   - 지난 상태: `test_brain_choice` 8 통과 · 3 실패(시험 설정 누락 — 고쳤고 다시 안 돌림). `test_sex` 중간에 멈춤. 나머지 파일 · 해시 안 함.
   - 못 본 것: 새 코드의 numba 타입 · import · `_bq` 끼움(7aa937a4)이 설정 묶음 꼬리를 가정하는 시험을 깨는지 · `say_prev`를 건너뛰기에 더한 고정 해시 시험 10줄 · `test_preflight` · `test_body`.
   - 스위치 5개(14b86157 · dea8f0e4)는 시험을 아직 안 썼다.
2. **짧은 측정**: `runs/wk/sc-food-1207/measure.sh`(팔 × 2,000스텝 · 5G + `kk-py.lock`).
   - **먼저**: 맞은 일이 때린 개체에 묶이는 몫 — 옛 `body_orient_hit` 대 새 `brain2_sc_hit_out` + `brain2_sc_orient_mix`. 새 길은 한 스텝 늦게 돌아 그때는 `hit_in`이 사라져 못 묶일 수 있다(추정 · 안 잼). 두 길 중 무엇을 쓸지 이 값으로 가른다.
   - 소리가 넘치는지(`sig`에 문턱이 없다): 시야 안 소리 > 0인 칸의 몫 · 상구가 소리로 이긴 몫. `say_prev`가 0에서 시작하니 켠 첫 스텝은 뺀다.
   - `brain2_sc_food_value`가 상구의 먹이 잡는 몫(눈 가림 켜면 0.079 → 0.038)에 듣는지. 소리 · 맞음을 켠 팔은 `SCO_FWIN`에 섞이니 따로.
   - `repro_gate_min`(문 값 분포를 먼저 · 통계 `repro_gate_blocked/passed`) · `mate_touch` + `mate_choice_sc`(태어남이 줄 수 있음).

## 지은 스위치 (`engine3-wip` · 모두 기본 꺼짐)
- 7aa937a4: `mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt`
- 14b86157: `repro_gate_min` · `mate_touch` · `mate_choice_sc`
- dea8f0e4: `brain2_sc_sound` · `brain2_sc_hit_out`(`brain2_sound.py` — 켜면 `body_orient_cry` · `body_orient_hit`의 곧바로 돌리기는 꺼짐). 설계와 다른 곳: 시야 밖 자극은 가장자리 칸에 합치지 않고 따로 겨룬다 · 아픔 소리는 앞 크기에 안 가려진다(늘 1)

## 찾은 것 (코드 읽기)
- `body_orient_hit` · `body_orient_cry`가 운동 길을 안 거치고 머리 방향을 바로 바꿨다(위 dea8f0e4로 대신할 길을 만듦).

## 지킬 것
- 사람이 타고나는 생리와 환경만. 특정 행동을 이끄는 장치 금지. 값은 사람 실측이 기본. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기(`aim_agent`는 읽기만) · 조합 행동 · **뇌 배치 19**(바꾸려면 main에 오른 뒤 20). engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩. `kk-py.lock`은 4G 넘는 작업만, 나머지는 available ≥ 상한 + 2GB. `memcap`, rc 137 확인.
- 판정: 같은 체크포인트에서 끔/켬 2,000~3,000스텝, 머릿수 · 어른 굶음 · 병사(`deaths_sick` 따로).

## 결정 대기 (사용자 · announcement가 여쭙는 중)
- 멈춘 시험을 다시 돌릴지.
- 메인 세계에서 덤불 독차지(`bush_single`)를 끌지: 프로그램이 정한 "주인" 규칙이다. 끄면 곁의 여럿이 나눠 뜯고 독차지는 행동(내쫓기)으로만 생긴다. 켜 두면 규범 실험의 옛 조건 유지. 추천: 끄기.

## 시작 때 확인
- `git -C .claude/worktrees/engine3 log --oneline -3 engine3-wip` — WIP 커밋 위치
- `free -m` · `systemctl --user list-units 'kk-*' --no-legend` — 메모리와 도는 일
