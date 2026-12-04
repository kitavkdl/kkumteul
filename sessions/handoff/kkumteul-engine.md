# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-04 06:12 ET · 일흔셋째 엔진 세션(12/04 05:14 ~ 06:12 · 맥락 21만에서 교대): 병을 사람 실측 값으로 맞춤(첫해 생존 0.998 → 0.813 · 병 사망 한 사람당 연 2.65%) · 코드는 전체 시험 도는 중이라 커밋 전 · 남은 어긋남 = 병 아닌 죽음 연 3.1 ~ 3.5%(사람 약 1.3%) · 굶음 줄은 engine2로 분담.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로 · 장기 방향). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine` · push는 `git push origin HEAD:main`). 검토는 레포 규칙으로 없음(상주 세션 `kkumteul-review`에 해시만 보냄). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동 — announcement가 옮긴 결정은 메모리와 초안에 있다)
- (이 세션에 사용자가 친 말 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(답할 말 없음)
1. **작업 폴더의 `runs/wk/handoff-engine-draft.md`를 먼저 읽는다**(약 10KB — 다음 할 일 · 결정 · 지금 판 · 막다른 길 · 교훈). 사용자 승인(12/04 03:24): 이 초안은 **10KB 안쪽으로 유지**(덧칸을 쌓지 말고 고쳐 쓰고, 밀려나는 것은 `runs/wk/handoff-engine-archive.md` 끝에) · 시험/판 대기에 서브에이전트를 붙이지 않는다(분리해 띄우고 `run_in_background` until 알림). `plan-human.md` · 명세 · `docs/status.md`는 통째로 읽지 않는다.
2. **분담(사용자 결정 12/04 05:16 · announcement가 옮김)**: engine = 병 값 → 사춘기 불임기 → 값 굳히기 → D 판 · 공용 코드/`config.py`/status 커밋은 engine만. engine2(작업 폴더 `.claude/worktrees/engine2` · 인수인계 `sessions/handoff/kkumteul-engine2.md`) = 어른 굶음 원인 추적(판 · 분석만 · 고칠 곳은 패치로 engine에 넘김). 판은 engine2와 겹치지 않게 한 번에 하나씩.
3. **★ 병 코드 커밋(전체 시험 확인부터 · 초안 1번)**: 작업 폴더에 커밋 안 된 변경 다섯 파일(`kkumteul/config.py` · `human_eat.py` · `human_env.py` · `rng.py` · `tests/test_human_env.py` · 패치 사본 `runs/wk/patch-disease.diff`). 스위치 넷(기본 꺼짐): `hum_env_inf_y` · `hum_sick_inf_mult`(+ `hum_sick_inf_tau_y`) · `hum_sick_hunger`. 전체 시험을 06:09에 분리해 띄움(`runs/wk/full-tests-m11.out` · 약 1시간) — 끝 줄 `=== 전부 끝`과 실패 줄을 보고, 모두 통과면 다섯 파일만 커밋 → push → review에 해시. **도는 동안 `kkumteul/` · `tests/`를 고치지 않는다.**
4. 사춘기 불임기(초안 2번): 첫 출산 16.6세(사람 19.7) — 초경 뒤 2 ~ 4년 배란 확률을 서서히 올리는 스위치. 출산 간격은 이미 40개월(사람 41 · 병 켬에서는 36개월)이라 수유 쪽은 안 건드린다. 자리 = `human_body.fertility()` · 설정 칸 자리부터 찾을 것 · 고치면 새 캐시.
5. 병을 켠 바탕은 지금 못 버틴다(34년에 438 → 352) → D 판은 engine2의 굶음 줄을 기다린다(초안 3번 · announcement에 06:15 알림 · 병을 꺼서 버티게 하지 않는다). 영양 바닥 사망 연 0.92%의 값 맞춤은 engine 몫(초안 4번 · 출처 조사 먼저).
6. review 물음(오렉신이 걸음마기 아이를 어미 곁에서 떼는가)은 기준값만 잼 — 같은 출발의 끔 판 하나를 돌려 어린 띠 줄을 견주면 끝난다(초안 4번).
7. 그다음: 값 굳히기(`arms.sh` · `preflight.py` — 병 값 묶음 포함) → D 판(띄우기 직전 announcement에 먼저).
8. 원칙: 서두르지 않는다 · 사람 몸 · 뇌라는 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 · 사건 · 각본 금지 · 값은 사람 실측과 출처(넣기 전에 출처 조사를 먼저 받는다).

## 결정 대기 (사용자) — 막지 않음
- 포식자 12마리(12/04 00:15 알림): 옛 목표(포식 25 ~ 55%)와 충돌 — 사람 쪽(0 ~ 7%)으로 정함. 뒤집으면 `pred_*_max`만.
- 저장 상한(`hum_store`)을 켜면 D 바탕이 2천 스텝 안에 무너진다: ① 첫 D 판은 끔(기본값) ② 버티는 시간을 3 ~ 4년으로 ③ 세대에 걸쳐 서서히.
- D 뒤에 따로 올릴 "행동 유도" 잔재: 짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기 명령을 직접 줄임 · `norm_enabled` · `bush_single`.

## 막다른 길
- 병을 켜면 밀도가 내려가 굶음이 줄 것 → 안 줄었다(병 아닌 죽음 연 3.1% → 3.5%).
- 굶음 줄의 막다른 길(향하기 반사 · 먹이 지역 없애기 · 먹이 분포 손잡이 · 위치 어림 · 문 문턱 · `bush_single`)은 작업 폴더 `runs/wk/handoff-engine2-starve.md`.
- "굶으면 더 돌아다니게" → 사람 실측은 반대. 잉태 확률만 사람 값 → 2만 스텝에 재주입. 미숙기 먹이 효율을 사람 눈금으로 → 반대.
- 앞선 것 → 초안 "막다른 길" · grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `git -C <작업 폴더> status -sb | head -8; free -m | sed -n 2p; uptime` — 커밋 안 된 다섯 파일이 그대로인지 · 서버 여유(판은 available 4GB 이상에서)
- `tail -2 <작업 폴더>/runs/wk/full-tests-m11.out; grep '끝 코드 [1-9]' <작업 폴더>/runs/wk/full-tests-m11.out | cut -c1-160` — 전체 시험이 끝났는지 · 실패 파일(없으면 빈 출력)
- `ps -eo pid,etime,args | grep -E 'starvewhy\.py|full-tests\.sh|kkumteul\.run' | grep -v grep | cut -c1-120` — 도는 판 · 시험(engine2 것 포함)
- 끝난 것: **★ 병(환경 재료)의 값을 사람 실측으로 맞춘다**(초안 1번): 2만 스텝 판에서 병으로 죽은 수 0 · 첫해 생존 0.997(사람 약 0.80) → 켜기 전후 네 판으로 맞춤(0.813 · 병 사망 연 2.65%) · status · 조사 문서 `beb18b7`(코드 커밋만 남음 · 위 3번)
- 끝난 것: engine2 인수 파일 · 굶음 쪽 표적 숫자 전달 · announcement 보고(05:24 · 06:15)

## 교훈 (상황 → 찾을 곳)
- 손잡이가 안 먹음 · 여러 판을 until로 기다리기 · 분리해 띄우기 · 판이 메모리 상한에 죽음 · 사인 칸에 섞인 것 → 작업 폴더 `runs/wk/handoff-engine-draft.md` "교훈"
- 앞 세션들의 자세한 교훈(☆ 칸) → grep -n '^### ☆' 작업 폴더 `runs/wk/handoff-engine-archive.md` | cut -c1-120
- 맛보기 수지 · numba 캐시 · 가지 합치기 → grep -n '엔진 교훈(2026-12-03)' `<보관>` | cut -c1-160
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 → 메모리 `kkumteul-materials-not-behaviors-1203`
