# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-07 17:55 ET · 스위치 5개 구현(로컬 가지) · 시험은 서버 메모리 부족으로 중간에 멈춤
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3` · `git push origin HEAD:main`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`. **긴 판은 띄우지 않는다.**

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07): 16:48 "구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서" → 아직(1~3번) · 06:11 "…지금과 같은 문제가 더 있었는지를 꼭 찾아줘" → 일부(아래 "찾은 것")
0-1. **announcement 지시(12/07 17:53)**: 멈춘 시험은 사용자 답이 원문으로 오기 전에 다시 띄우지 않는다(시험 재실행 · `bush_single`을 announcement가 여쭙는 중). 그동안 시험 없이 5 · 3번을 짓는다(스위치 · 기본 꺼짐). 코드 보관은 `engine3-wip`로 해 둠(main에 안 올림) — 새로 짓는 것도 그 가지에 커밋. 시험 묶음은 `run.sh`(파일 하나씩 · memcap · rc · 시작 전 available 확인 · 전체 pytest 없음) — 새 시험 파일을 만들면 그 목록에 더한다.
1. **시험 · 해시 마치기** — 코드는 로컬 가지 `engine3-wip`(커밋 `7aa937a4` · push 안 함 · main에 없음). 17:26에 띄운 시험이 서버 메모리 부족으로 Claude Code에 의해 멈췄다. **다시 돌리라는 말을 받은 뒤에** 돌린다.
   - `test_brain_choice`: 8 통과 · 3 실패(시험의 설정 누락 — 고쳐서 커밋에 넣음, 다시 안 돌림). `test_sex` 중간에 멈춤. `test_human_repro` · `test_brain2_sc_food` · `test_brain2_gate` · `test_stages` · 끈 상태 해시: 안 함.
   - 순서: `git switch engine3-wip` → `git merge origin/main`(engine2가 `_bq` 7개를 덧붙임) → `bash runs/wk/sc-food-1207/run.sh`(시험 + 해시) → 통과하면 `engine3`에 합쳐 push · status.md.
2. **상구의 먹이 겨루기**: 눈 가림 스위치(`vision_body_occ` · `brain2_sc_food_edible`)를 켜면 배고픈 어른의 상구가 먹이를 잡는 몫이 0.079 → 0.038로 준다. `brain2_sc_food_value`를 지었고 효과는 안 쟀다. 짧은 측정 — `runs/wk/sc-food-1207/measure.sh`(run.sh가 얼린 코드 · 팔 다섯 × 2,000스텝: 옛 눈 / 새 눈 / +먹이 값 항 / +허기 이득 8 / 스위치 묶음+`bush_single` 끔). 본판 크기 세계는 3G 상한에 걸려 죽는다(rc 137) → 5G + `kk-py.lock`.
3. **소리 · 냄새의 방위를 상구 주의에** 넣기(지금은 없다). 설계만: 말소리는 거의 늘 난다(|sig| 중앙 0.6) → 절대 크기 말고 **새로 커진 몫**만. 저장 칸 `hear_az`(n, 방위 칸 · `HASH_DEFAULTS` 0)를 더하고, 켜지면 `brain2_pre`가 `see_food`에 이어 붙여(길이 2S) `sc_step`에 넘긴다. 시야 밖 소리는 가장자리 칸. 냄새는 사람 상구에 방위 지도가 없어 넣지 않는 쪽.

4. **짝 유대와 아비의 자식 기억**: 재료로만 — `mate_oxt`를 지었다. 1번 시험이 통과하면 끝.
5. **찾은 셋 짓기**(announcement 지시 · 순서대로):
   - 번식 통로의 뇌 문을 낳기 결정에 잇기: `process_births`의 `act[ACT_REPRO] <= 0` 판정에 문 값(`b2[K_GATE + CH_REPRO]`)을 함께. 문 값 분포를 먼저 본다(태어남이 무너질 수 있음). 확률로 쓰면 `rng.py` 새 용도는 맨 뒤.
   - 짝짓기는 몸이 닿아야 · 암컷도 뇌로 고르기: 후보 거리를 닿는 거리로, 고르기는 상구가 주목한 개체(`aim_p[AP_SC]` · `aim_agent`는 engine 몫이라 읽기만).
   - `body_orient_hit`: 머리 방향을 바로 바꾸지 말고 반사 회로를 거치게(상구의 맞음 항 + `brain2_sc_orient`). 시야 밖(`hit_in`의 마지막 칸)은 방위 칸이 없어 가장자리 칸으로 보낼 길이 필요 — 3번 소리와 같은 방식.

## 지은 스위치 (모두 기본 꺼짐)
- `mate_consent` 수컷도 제 번식 출력 > 0이어야 짝 · `nurse_front` 안았거나 어미 몸 앞(`aim_fov`)의 젖먹이만 · `body_horm_brain` 세로토닌/코르티솔 → 치기 근육 곱 대신 뇌의 치기 문턱 · `brain2_sc_food_value` 먹이 칸에 `w_amyg × 허기` 항 · `mate_oxt` 짝짓기 때 두 쪽 옥시토신.
- 아비의 자식 알아보기는 새로 안 지음: 서명이 두 부모에게서 섞이고, 친족 단서(`BIN_KIN`) · 해마 낯익음이 이미 있다(코드 읽기).

## 찾은 것 (코드 읽기 · 고치지 않음)
- 번식 통로의 문(기저핵)은 결정에 안 닿는다: 명령 = 문 × 겉질 제안이고 문은 늘 양수라 `> 0` 판정은 겉질 부호만 본다.
- 짝짓기는 닿지 않아도 `mate_range` 안이면 된다 · 암컷의 고르기는 뇌가 아니라 선호 유전자.
- `body_orient_hit`는 운동 길을 안 거치고 머리 방향을 바로 바꾼다.

## 지킬 것
- 사람이 타고나는 생리와 환경만. 특정 행동을 이끄는 장치 금지. 값은 사람 실측이 기본. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · **뇌 배치 19**(배치를 바꾸려면 engine 것이 main에 오른 뒤 20). engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩 따로. `kk-py.lock`은 4G 넘는 작업만, 나머지는 available ≥ 상한 + 2GB. `memcap`, rc 137 확인.
- 판정: 같은 체크포인트에서 끔/켬 2,000~3,000스텝, 머릿수 · 어른 굶음 · 병사(`deaths_sick` 따로).

## 결정 대기 (사용자)
- 메인 세계에서 덤불 독차지(`bush_single`)를 끌지: 사람 생리 · 환경이 아니라 프로그램이 정한 "주인" 규칙이다. 끄면 곁의 여럿이 나눠 뜯고, 독차지는 행동(내쫓기)으로만 생긴다. 켜 두면 규범 실험의 옛 조건이 유지된다. 추천: 끄기(측정 묶음 팔에 넣어 둠).

## 시작 때 확인
- `git -C .claude/worktrees/engine3 status --short; git -C .claude/worktrees/engine3 log --oneline -2 engine3-wip`
- `free -m | sed -n 2p; systemctl --user list-units 'kk-*' --no-legend`
