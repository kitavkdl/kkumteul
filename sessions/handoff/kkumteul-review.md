# 꿈틀 독립 검토(kkumteul-review) 인수인계
마지막 갱신: 2026-12-03 20:05 ET · 둘째 세션 — 갓난이 고침 미커밋 diff 대조(치명·중요 0 · 사소 2) / 첫 세션 — 진화 가지 셋 합침 대조 · 성비 원인 · 인간 재료 계획·뼈대·합친 코드 검토 · 갓난이 사망 원인
요약: 사용자 지시(12/03 10:05, announcement 전언 "엔진이 짓는 것을 맥락을 최소로 준 review가 따로 독립검토하도록 해. 기본으로 돌아가서 실제 세계에 맞도록 해서")로, kkumteul-engine이 짓는 진화·뇌·몸 장치를 실제 생물학에 비추어 검토한다. 코드는 고치지 않는다(읽기·짧은 실행만). 레포 CLAUDE.md "검토 없음"의 예외는 이 일에 한함. 보고: [치명/중요/사소 · 파일:줄 · 생물학 근거 · 고칠 방향]을 kkumteul-engine에 SendMessage, 같은 요지 3줄을 kkumteul-announcement에.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말: 이 세션에 직접 친 메시지 없음(announcement 전언으로만).
1. **갓난이 사망 고침 대조** — 19:5x에 엔진에 보낸 것(맛보기 첫해 생존 0.16, 목표 ≈ 0.80):
   - [치명1] 젖 되먹임 교착: human_horm.py:250 prl은 suck(젖이 건너갔을 때만 1 · kernels.py:3436-3443)으로만 오르는데, `_lactating`(kernels.py:3183-3186)은 prl > 0이면 prl > 0.2를 요구 → 출산 뒤 3스텝 못 물리면 영영 끊김. 고칠 방향: suck = 닿음·안김(빠는 시도), 또는 산후 prl 바닥값.
   - [중요2] 이동 비용 c_move(kernels.py:1461)·분비샘(body.py:589)·턱·쥐기(body.py:543)가 몸 크기(m·hm_frc·hm_met)를 안 따름 — 갓난이가 기초의 10배를 이동에 씀.
   - [중요3] 젖 뗀 뒤 0.5~2.5년 젖 순입력 0.00102 < 1세 지출 0.00138, 4.5세 뇌 0.003 — 1·2 고친 뒤에도 무너지면 "먹이 대 주기를 장치로 줄지 뇌의 건네기에 맡길지"를 엔진이 announcement 결정거리로.
   - [사소] human_env.py:285 fill_nutrients를 부르는 곳 없음(서브에이전트 grep · 미확인).
   - 20:0x 대조함(엔진 작업 폴더의 커밋 전 diff): 치명1(마른 젖 물림 kernels.py:3477-3508) · 중요2(이동·턱/쥐기 hm_frc, 분비샘 hm_met) · 사소(milk_fill로 대체) 반영 확인. 중요3은 diff에 없음. 새 사소 둘 보냄: a) 이동 값에 hm_frc를 곱해서 상처·노화가 오히려 값을 줄임(실제는 +15~30%) b) 따름 끌림 속도는 hm_frc를 안 곱함(원래 있던 것). 시험은 안 돌림.
   - 다음 한 걸음: 엔진이 고친 커밋 해시를 보내면 위 넷이 코드에 있는지 + 고친 뒤 맛보기 첫해·15세 생존 · reseed 0 · 성비 ≈ 1 · 수명 암 ≥ 수(결과값 목표 — plan-human.md 4단계)를 확인. 숫자는 max_age 3000 기본값으로 셈했음(D 판은 12000).
2. **D 판(24시간) 띄우기 전 확인** — 20:1x 보냄: [중요] off 팔이 ENV_SETS만이라 HUM_SETS(환경·몸)가 on에만 있음(arms.sh · launch-d.sh:12-15) → 환경·몸을 공통으로, 뇌 회로·진화만 on에 두라고 권함 · off는 preflight 건너뜀(사소). 엔진 답·고친 arms.sh를 대조할 것. 원래 항목: — 켬·끔 팔이 환경·몸 값을 똑같이 쓰는지(엔진 worktree `runs/wk/arms.sh`) · ① 판정은 사다리 3 + "누구를 꺼리는지가 배워졌나"(사다리 2는 써 넣은 회로가 만듦 — plan-evo-brain.md:44) · reseed가 판을 덮지 않는지.
3. 문서 자리(엔진 worktree): `runs/wk/plan-human.md` · `spec-hum-{body,repro,horm,env}.md` · `plan-evo-brain.md` · `report-*.md` — 필요한 절만 grep. 큰 diff 대조는 서브에이전트에(이번에 그렇게 함).

## 결정 대기 (사용자)
- 없음(위 1-[중요3]이 올라올 수 있음 — 엔진이 올림)

## 막다른 길
- 짝짓기당 male_cost로 성비 바로잡기 — 0.3·0.6 모두 3배 남음(수컷 짝짓기 천 스텝에 0.6번이라 못 메움). 원인은 암컷 조기 사망이었음.

## 시작 때 확인
- `git -C <레포> log --oneline -8 origin/main` — 엔진이 갓난이 고침을 올렸나(마지막으로 본 것 f5f661b)
- `ls -t runs/wk/ | head` (메인 체크아웃) — 새 맛보기 판 폴더
- 끝난 것: 진화 가지 셋 합침 d6e16d4·6aebf3c·c328072·3b99a10 지적 없음 · 인간 재료 계획 중요 5·뼈대 4ccddd1 중요 1 모두 반영 · 합친 코드 f5f661b 대조(A1~A8 있음) — 세부는 `sessions/handoff/archive/kkumteul-review-history.md`

## 교훈 (상황 → 찾을 곳)
- 체크포인트·numpy 읽기 → 레포 `.venv/bin/python -I`(시스템 python3엔 numpy 없음), 판 체크포인트는 메인 체크아웃 `runs/wk/<판>/checkpoints/` · 성 코드 1 = 암, 2 = 수
- `cd <폴더> && git` 은 훅이 막음 → `git -C <폴더>`
- 엔진 말(예: "칸이 전부 같음", 성비 원인)은 체크포인트·코드로 다시 잼 — 성비는 재 보니 출생이 아니라 암컷 수명 문제였음
- 커밋 전 staged 내용을 검토했으면 `git diff --cached | sha256sum` 지문을 남겨 커밋 뒤 대조
- push가 거절되면(엔진이 origin/main을 자주 올림) `git -C <레포> rebase origin/main` 뒤 다시 push(내 커밋만 앞서 있을 때)
