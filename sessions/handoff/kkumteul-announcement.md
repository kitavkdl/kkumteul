# 꿈틀 announcement 인수인계
마지막 갱신: 2026-12-08 06:46 ET · 서른두째 세션(02:51 ~ ): 배움 비교 네 조건 끝 · 메인 세계 A · B 띄움
요약: 꿈틀 현황을 사용자에게 알리고 중계하는 역할. 구현은 engine · engine2 · engine3. 공개 레포라 로컬 경로 · 서버 구성 · 개인 정보를 적지 않는다. 지난 원문은 `sessions/handoff/archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
**사용자 취침 중(12/08 01:10 ET부터) — 전역 docs의 `sleep.md`대로(화면 최소 · 끝에 3줄). 말을 걸어 오면 이 줄을 지운다.**
0. 사용자 최근 말(원문, 자동)
- (12/07 16:48) "… 구현할 것들 싹다 하고, … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서 진행해줘" → 띄움(06:41 · 06:44, 1번)
- (12/07 18:09) "덤불 독차지는 그냥 자연스럽게 독차지가 되어야지 무조건 소유로 낙인을 찍는건 말이 안된다고 생각하기는 하는데 나는" → 처리됨(메인 세계 `bush_single=false` · 7팔에서 쏠림이 늘지 않아 새 값은 모두 끔 47dd869f · 자연스러운 독차지인지는 기준을 안 재서 모름)
- (12/08 00:41) "ㅇㅇ 멈추는 걸로 하자. 크게 필요없잖아" → 처리됨(`kk-e3-measure-c` · `kk-e3-measure-path` 멈춤)
- (12/08 00:51) "그리고 필요하면 fable로 작업 진행해도 되는거임 ㅇㅇ. 그리고 100명 정도 선으로 미니세계 굴리는거 맞지?" → 처리됨(메모리에 적음 · 이번 비교는 약 650마리 지금 세계로 간다고 답함, 반대 없음)
- (12/08 01:07) "다음 내용 확인해봐: Ran search food_kinds and taste usage across codebase ⏎ Analyzed human_eat.py:L1-123 ⏎ Analyzed human.py:L1-88 ⏎ Analyzed config.py:L340-395 ⏎ Analyzed config.py:L1515-1585 ⏎ Analyzed world.py:L1120-1210 ⏎ Ran check taste and poison interactions in brain2, bush, and kernels ⏎ Analyzed brain2.py:L875-950 ⏎ Analyzed brain2_sc.py:L1-120 ⏎ Analyzed bush.py:L490-525 ⏎ Ran search taste input …(잘림)" → 처리됨(외부 검토의 함정 네 가지를 대조해 답하고 engine3 · engine에 보냄, 1번)
- (12/08 01:10) "ㅇㅇ 지워도 됨. 그리고 나 이제 자러 갈게." → 처리됨(죽은 시험의 체크포인트 7개 지움 · 취침 알림)
1. **메인 세계 2개가 돈다**: `kk-main-a`(다 켬) · `kk-main-b`(`learn_off_frac=1.0`). 코드 e08e4b6f 얼린 사본 · 출발 `gift-1207-0.3` 91,706,000 · 판 `runs/wk/main-a` · `main-b` · 멈춤 `bash runs/wk/main-world.sh stop`. 재부팅에도 이어 돈다. 한 세계 하루 50만 ~ 68만 스텝(어림). 먼저 볼 것: 머릿수 · 어른 굶음(병사 뺌) · B의 치기(3,000스텝에 A 2,027 · B 5,374, 까닭 안 봄).
   - B에서 꺼진 것은 확인한 목록 20줄의 평생 배움이다. 소뇌와 무뎌짐은 B에서도 변한다. 말의 평생 배움은 A · B 다 꺼짐(12/02에 닫은 줄).
   - 배움 비교(씨앗 하나씩 · "약하게 있음"): 젖 뗀 뒤 40살 생존 켬/끔 (가) .355/.208 · (다) .229/.143 · (라) .22/.15 · (나) .34/.20. 먹은 양 · 독 가리기에서는 이득이 안 보임. 메인 먹이는 (가) 그대로.
   - engine3: 맛 길(f19662fa)을 끈 (다) → 켠 (다)가 `kk-e3-learn-chain5`로 걸려 있다(available 7G를 기다림). 들판 독 몫을 켬/끔 무리 따로 먼저 본다.
   - 메인 둘이 메모리를 써서 시험 자리가 준다. 임시 파일은 디스크에(`TMPDIR`): /tmp 할당량에 걸려 준비가 한 번 실패했다(06:18).
2. **메인 세계 설정**
   - A 인자: `runs/wk/e-fed.sets` + `hum_sick_size=1 hum_path_size=1 aim_mode=on hum_birth_gift=0.3 bush_single=false brain2_hipp_blur=0.5 brain2_replay_ctx=0.1 brain2_replay_rem=true brain2_hab_act=0.5 brain2_hab_like=0.5`. `kappa_floor` · `kappa_need`는 끔. 실제 쓴 파일은 `runs/wk/main-a-1208.sets`(조합 스위치 넷 · 새 개체 출력 이득 다섯 더함).
   - B: 평생 배움만 끔. 소뇌는 두 세계 다 켬(끄면 감각이 망가져 비교가 안 됨 · 사용자에게 표로 보여 드림). 실제로 안 배우는지는 실측에서 배움 값 배열로 확인한 뒤에 "꺼짐"이라고 적는다.
   - `hum_birth_gift` 0.3은 "크게 나쁜 값 없음"으로 고른 것. 실측에서 아이 굶음이 많으면 0.5부터 본다.
   - 후보: 겉질 → 상구 · 시선 0.25 · 걷기 0.2(굶음이 늘면 이 둘부터 끈다). 값을 보고 정함: `hit_stops_eat` · `brain2_hit_hold` · `bush_pick` 0.032 · 조합 행동과 붙잡기(285f1af1에서 고침 · 3,000스텝 103,524 → 31,739번 · 메인 세계에는 켬).
3. 중계만 하지 말고 일이 실제로 나아가는지 본다: 커밋 · 프로세스 · 시험 rc. 큰 주장은 코드로 확인한 뒤 전한다.
4. 12/08 아침: sonnet + advisor opus로 띄운 엔진 세션들의 주간 한도 % · 다시 고친 횟수 · 막힌 일을 전과 비교해 보고.
5. 그 뒤: 시간 5배(표는 engine 작업 폴더 `runs/wk/step-constants-1208.md` · 값만 바꿔서는 안 됨 · 메인 세계 뒤로 미룸) · 배움 흔적이 짧은 문제(절반 약 3스텝 · 비교 결과를 본 뒤) · 말의 평생 배움 · 굶주린 개체의 주의를 누가 뺏나 · 사망 원인별 선택 기울기 여쭙기.

## 결정 대기 (사용자)
- kkumteul-review의 인수인계 커밋 허용 여부(권한 설정에 막힘 · 급하지 않음 · review 세션은 꺼져 있음). 남긴 말: D 판(d2-on · d3 · d4)은 두 팔끼리만 비교.

## 막다른 길
- 출산 건넴을 한 번에 0으로: 머릿수가 무너짐. 0.15: 아이 굶음이 0.5의 두 배 남짓.
- 어른 굶음 원인으로 질병 · 맴돎 · 돌에 묶임 · 몸/뇌 잠 어긋남: 작거나 없음. 먹이 향하기 반사를 더하기 꼴로: 차이 없음. 감각 무뎌짐(`kappa_floor`): 굶음이 늚.
- 구경꾼이 때린 쪽을 더 치는 값: 조준 규칙이 만든 것. 규범의 근거로 안 쓴다.
- 다른 세션이 권한에 막힌 일을 사용자 승인 없이 announcement가 대신하기 → 하지 않는다.

## 시작 때 확인
- `free -m | sed -n 2,3p; systemctl --user list-units --all 'kk-*' --no-legend | cut -c1-70` — 배움 비교 · 점검이 도는지(옛 failed 유닛은 무시)
- `git fetch -q; git log --oneline -8 origin/main` — 새 커밋
- 끝난 것: 합친 코드 main(5044964f) · 드문 행동 점검(0916859b) · 건넴 비교(b8df7d52)

## 교훈 (상황 → 찾을 곳)
- "굶어 죽음"이 늘었다 → 병사(`deaths_sick`)와 출산 사망(`hm_birth_death`)을 뺀다
- "시험이 돈다"는 보고 → 로그의 rc와 시계로 확인 · 줄 선 측정이 고친 커밋을 쓰는지(`git merge-base --is-ancestor`)
- 측정이 안 시작함 → 잠금 `kk-py.lock` 줄 · available 문턱 · 첫 컴파일 정점
- "배워도 소용없다"는 결과 → "꺼 두고 돌렸나 · 배울 거리가 있나 · 행동으로 가는 길이 있나"를 `config.json`과 코드에서
- "유전자가 0이다"는 보고 → 설정의 처음 값과 산 개체의 중앙값은 다르다. 체크포인트에서 읽는다
- 체크포인트를 지울 일 → 사용자 승인 원문 · `runs/ckpt-keep.txt` · 도는 판의 `--from`
- 공개 레포 커밋이 호칭 검사에 막힘 → "사용자"로 · push `cannot lock ref` → `pull --rebase` 뒤 다시
