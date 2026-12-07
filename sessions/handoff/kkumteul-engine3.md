# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-07 17:59 ET · 스위치 3개 더 지음(로컬 가지 · 시험 안 돌림) · 남은 것은 맞음 반사 + 소리 방위
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3` · `git push origin HEAD:main`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`. **긴 판은 띄우지 않는다.**

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07): 16:48 "구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서" → 아직(1~3번) · 06:11 "…지금과 같은 문제가 더 있었는지를 꼭 찾아줘" → 일부(아래 "찾은 것")
0-1. **announcement 지시(12/07 17:53)**: 멈춘 시험은 사용자 답이 원문으로 오기 전에 다시 띄우지 않는다. 그동안 시험 없이 짓는다(스위치 · 기본 꺼짐). 코드는 로컬 가지 `engine3-wip`에만 커밋(main에 안 올림). 시험 묶음은 `run.sh`(파일 하나씩 · memcap) — 새 시험 파일은 그 목록에 더한다. 확인은 문법까지.
1. **맞음 반사를 뇌 거치게 + 소리 방위**(한 배관 · 설계):
   - 새 파생 배열 (n, S+4) = [시야 안 소리 S | 시야 밖 소리 좌 · 우 | 시야 밖 맞음 좌 · 우]를 `_pre_par → agent_pre_f → sc_step` 새 인자로(`food`는 꺼지면 길이 1이라 안 묶는다 · `agent_pre`엔 빈 배열). `body_sens` 배치는 안 바꾼다.
   - 시야 밖 맞음: `hit_in[:, S] > 0` + `ctc_bear[:, 3]` 부호 → 가장자리 칸(칸 순서 부호는 `sec_bin` 확인). 감점을 뚫는다(bump), 무게 `w_hurt`.
   - 소리: 새로 커진 몫만, 무게 `w_move`. **듣는 쪽 칸이 아니라 내는 쪽의 앞 크기를 저장**(`say_prev` (n,) — 듣는 이가 돌아도 가짜 새 소리가 안 생김). 크기 = max(|sig| 평균, 낱말 냈으면 1) × (1 − 거리 / hear_range). 저장 칸 손볼 곳: AGENT_FIELDS 끝(b2 앞) · `HASH_DEFAULTS` 0 · 새끼 칸 지우기 · world.py 필드 목록 · 고정 해시 시험 건너뛰기 줄. prange 커널은 배열 직접.
   - 시야 밖 자극이 이기면 `SCO_FWIN`(개체를 읽는 쪽은 주목 없음).
   - 켜면 `BP_ORIENT_HIT` · `BP_ORIENT_CRY` = 0(아픔 소리도 같은 길 — `u01(S_BODY_CRY, step−1, id)`로 다시 셈). 설정 주석: `brain2_sc_orient_mix`와 같이 켜야 뜻이 있다(더하는 꼴은 효과 1.3%).
   - 새 유전자 · 상태 블록 금지(배치 19는 engine). 새 `_bq`는 `BQ_THAL_KFLOOR` 뒤 맨 끝. 냄새는 안 넣는다.
2. **시험 · 해시 마치기**(다시 돌리라는 말을 받은 뒤): `git switch engine3-wip` → `git merge origin/main` → `bash runs/wk/sc-food-1207/run.sh` → 통과하면 `engine3`에 합쳐 push · status.md.
   - 지난 상태: `test_brain_choice` 8 통과 · 3 실패(시험 설정 누락 — 고쳤고 다시 안 돌림). `test_sex` 중간에 멈춤. `test_human_repro` · `test_brain2_sc_food` · `test_brain2_gate` · `test_stages` · 끈 상태 해시 안 함.
   - 새 스위치 셋은 시험을 아직 안 썼다. `_bq`를 꼬리 앞에 끼운 것(7aa937a4)이 설정 묶음 꼬리를 가정하는 시험을 깨는지 본다.
3. **짧은 측정**: `runs/wk/sc-food-1207/measure.sh`(팔 다섯 × 2,000스텝 · 5G + `kk-py.lock`). 상구가 먹이를 잡는 몫(눈 가림 켜면 0.079 → 0.038)에 `brain2_sc_food_value`가 듣는지. 팔 더하기: `repro_gate_min`(문 값 분포를 먼저 보고 문턱 정함 · 통계 `repro_gate_blocked/passed`) · `mate_touch` + `mate_choice_sc`(태어남이 줄 수 있음).

## 지은 스위치 (`engine3-wip` · 모두 기본 꺼짐)
- 7aa937a4: `mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt`(짝 유대 · 아비 기억의 재료 — 시험 통과하면 끝)
- 14b86157: `repro_gate_min` · `mate_touch` · `mate_choice_sc`(상구가 주목한 후보, 아니면 머리 방향에 가장 가까운 후보 · `mate_top_frac` = 상구로 고른 몫)

## 찾은 것 (코드 읽기)
- `body_orient_hit` · `body_orient_cry`는 운동 길을 안 거치고 머리 방향을 바로 바꾼다(1번에서 고침).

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
