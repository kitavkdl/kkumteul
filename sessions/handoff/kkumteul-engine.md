# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-01 02:3x ET · 서른일곱째 엔진 세션(01:25~02:3x): **뇌 2.0 "나" 단계 조각 8(서명 펼침 층 · 편도체 `brain2_amyg`)을 지어 올림(main 5d87379 · 뇌 시험 158 통과)** · 차례 23(곳간 세계 연기 — 더미가 서지 않음: 약하게 없음) · 차례 24 k 1 팔 읽음 · 차례 25(편도체 끔 대 켬 연기 판 `amyg-smoke`) 띄움 · 보고함.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 **진화 시뮬레이션(엔진 판) 전담.** **사용자 12/01 01:12: 메인은 본판 · LLM 마을은 세워 둠 · `kkumteul` 세션은 본판을 돕는다(일 나눔은 이 세션이 정한다).** **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션 인지 — 순서대로 · 속도·도구는 수단.** 이 세션은 Fable · 높음. 아래 `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(**원래 폴더 판**을 읽는다), `<기록>` = `sessions/develop/kkumteul-communication.md`(**작업 폴더 판**이 최신), `<설계>` = `docs/superpowers/specs/2026-11-30-brain-design.md`, `<계획 나>` = `docs/superpowers/plans/2026-12-01-brain2-stage-b.md`(조각 8 ~ 12의 차례 · 끝에 "조각 8을 지으며 정해진 것"), `<계획 가>` = `docs/superpowers/plans/2026-11-30-brain2-stage-a.md`.

## 일하는 꼴
- **이 인수인계는 원래 폴더 판이 최신이다**(작업 폴더 판은 낡았다 — 읽지 않는다).
- **레포 `CLAUDE.md` "일하는 방식 — 결과 먼저"를 먼저 읽는다**: 검토 없음(wrap 때 포함) · 판정은 느슨하게 · 지어 둔 도구 먼저 · 두 번째에 닫고 다른 길. **예외(사용자 11/30 17:49): 뇌는 가볍게 하지 않고 제대로.**
- **사용자는 announcement하고만 소통한다**: 화면은 한 줄만 · 보고와 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉬운 말 · `ToolSearch select:SendMessage` 먼저).
- **작업 폴더 `.claude/worktrees/engine` · 가지 `engine`**. 커밋 → `git pull --rebase -q origin main` → `git push -q origin HEAD:main`(고친 파일만 · **git 명령은 한 응답에 하나씩 · `cd X && git` 말고 `git -C X`**). 인수인계만은 원래 폴더 판을 고치고(**Write 도구로는 못 쓴다 — 스크래치패드에 쓰고 `cp`**) `wrap-close --commit "<원래 폴더>:…"`로 — **`--push`는 붙이지 않는다**.
- `docs/status.md` · `sessions/tasks.md`는 엔진 판 칸만. 기준 · 결과는 `<기록>` 끝에 차례로(지금 끝 = 차례 25의 기준).
- 실행 결과는 원래 폴더의 `runs/`. 띄우기 전 `free` · `uptime`(여유 3GB 미만이나 부하 10 이상이면 기다림) · 상한 2 ~ 3G(`memcap`). 코드 사본은 `bash runs/mkcode.sh <올린 커밋 번호>`. **팔 여럿을 차례로 띄우기: `BASE=<체크포인트> OUT=<runs 아래 폴더> THREADS=2 bash runs/arms-launch.sh <커밋> <스텝> <꼬리표> "<팔 이름>:<설정,설정>" …`**(`DRY=1`이면 명령만 찍음 · 새 코드 사본은 첫 팔이 컴파일에 7분쯤 쓴다).
- **명령이 길면 막힌다 → 스크래치패드에 스크립트를 쓰고 한 줄로 돌린다.** 뇌 시험은 `NUMBA_NUM_THREADS=3 nice $HOME/git/kkumteul/.venv/bin/python -m pytest -q tests/test_brain2_*.py`(158개 · 3분 — 부하가 있으면 10분) · `test_body.py test_core.py test_stages.py`는 `world.py` · `kernels.py`를 고쳤을 때.
- **numba 캐시 함정**: `brain2_core.py` · `brain2_amyg.py`를 고치면 시험 전에 `trash kkumteul/__pycache__/brain2*.nb* >/dev/null 2>&1`.
- **맥락이 빨리 찬다**: `<설계>`(8만 자)는 통째로 읽지 않는다(`grep -n '^## \|^### '`로 절만). 큰 구현은 서브에이전트에(조각 8은 계획 한 장 + 읽을 줄 범위를 주고 47분에 끝남). 다른 세션의 긴 전언이 맥락을 많이 먹는다 — 답은 짧게 청한다.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없음 — announcement가 옮긴 것)
- (12/01 01:12 announcement 전언 · 원문) "그럼 일단 메인은 본판으로 가고, llm은 냅두는 걸로 하자. cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행해줘." → 지키는 중(띄울 때마다 부하 · 메모리 확인 · 판마다 `memcap`)
- (11/30 17:25) "작업 계속 진행해줘. 너무 지지부진했다." · (11/30 17:49) "뇌는 … 제대로" → 지킴
1. **차례 25 읽기 — 조각 8 세계 연기(목표 ①: 벌이 "그 상대"에 붙는가 · 유닛 `amyg-smoke` · 12/01 02:31 띄움 · 코드 `5d87379`)**: `runs/amyg/smoke-off` → `smoke-on`(끝나면 폴더에 `done`) — 차례 24 k 1 팔의 끝 체크포인트에서 감각 다섯을 켜고 `brain2_amyg` 0 대 1 · 5,000스텝. 기준은 `<기록>` 차례 25에 적어 둠: ㉠ 사는가(stats.jsonl의 `pop`) ㉡ `scripts/hitwatch.py <끝 체크포인트> --code runs/code-5d87379 --steps 5000 --windows 20,100,500 --out runs/hitwatch/<이름>.json`(memcap 2G · 팔마다 차례로)의 **닿음 층 특이(other − attacker)가 끔 팔보다 +쪽으로 가는가** — 기준선 −0.3 ~ −0.5%p(`<기록>` "차례 24 앞 기준선") ㉢ 두려움의 크기(`K_PERSIST`의 `PS_FEAR` 평균 · 0이 아닌 몫 — `runs/brain2w/read_brain2w.py`를 본떠 읽거나 `kkumteul`에 맡김). → `<기록>` · status · announcement.
   - 켠 팔이 무너지면: 겉질 입력의 새 네 칸(뇌 블록 17 ~ 20 — 두려움 · 끌림 · 주목 칸 방위)의 가중치가 길든 적 없는 무작위 값(N(0, 0.1))이다 → 넘어올 때 그 열을 0으로 두는 안.
   - 방향이 보이면 긴 판(5만 ~ 10만 스텝)으로: 유전자 `am_out`의 치기 칸(두려움 → 치기 문턱)이 어느 쪽으로 가는가 · `am_us`의 "남의 아픔" 무게.
   - 미확인: 체크포인트에서 감각 다섯을 갈라 켜면 `set_config`가 서명을 새로 뽑는다 — 긴 판에서 본 적 없음.
2. **차례 24 마저 읽기(긴 판 `brain2w-100k` · 코드 `fac5f44`)**: k 1 팔은 읽음(10만 스텝을 삶 · 머릿수 1,122 ~ 1,187 · 침 0.00165 · 되받아침 몫 0.041). 몸만(`100k-body`) · k 0(`100k-k0`)이 끝나면 `python runs/brain2w/stats_brain2w.py runs/brain2w 100k-k1 100k-body 100k-k0`로 나란히 → k 1을 기본값으로 올릴지(올리면 겉질 제안이 무작위인 방 시험을 같이 본다).
3. **붙박이 열매 덤불(insight 12/01 02:06 — "지킬 것" 줄의 마지막 한 번)**: 장치 `bush_enabled`는 **kkumteul 세션이 짓는 중**(02:12 착수 · 난수 49 · 읽기 `scripts/bushwatch.py`). 커밋 번호가 오면 이 세션이 띄운다: 몸 본판 체크포인트(`runs/body1/100k-on/checkpoints/ckpt_000090011957.npz`)에서 옛 뇌 · 뇌 2.0(`preset=brain2,brain2_gate_elig_act=1`) × 덤불 · 대조(`bush_arm=scatter`) 5,000스텝. 첫 잣대: "같은 피해자를 다시 치는 해가 수입의 2%를 넘는가"(지금 0.23 · 0.29% — 도구 `wayfinder/stage2-4/retaliation.py --burn 3000 --segs 12`) · 곁으로 덤불 곁 다툼에서 먼저 있던 쪽이 남는 몫. **못 넘으면 곳간 · 덤불 줄 전체를 닫고**(status 기각 칸) 복제 마을로. 넘으면 그 세계를 복제 마을의 바탕으로.
4. **조각 9 ~ 12(`<계획 나>`의 표)**: 상구(주목 칸의 임시 대역을 갈아 끼움) → 해마 개체 칸 · 낯섦 → 되돌려 틀기 → 소뇌. 조각 8의 세계 판정을 본 뒤 다음 조각을 정한다(두려움이 서는데 행동에 안 닿으면 상구 · `am_out`부터, 개체를 못 가르면 해마 개체 칸부터). 조각 8에 안 넣은 것: 타고난 두려움의 처음 값 · 옥시토신이 낯익은 개체의 두려움을 누름 · 뺏김 통로의 원천(0) · 내가 만든 아픔 빼기.
5. **복제 마을(insight 추천 ②)**: 살아남은 유전체 하나를 복제 · 변이와 번식 끔 · 뇌 2.0 학습만 — 팔 셋(무늬 서명 다름 / 같음 / 편도체 끔). 조각 8의 세계 판정 뒤.
6. 뒤로 둔 것: 통로가 한쪽으로 무너지면 양의 δ는 G로 · 음의 δ는 N으로(insight 00:32) · 몸 물결 2 명세 → grep -n '몸 물결 받기 · 물결 2 명세(2026-11-30 18:0x' `<보관>` | cut -c1-3000 · grep -n '뒤로 둔 것 전문(2026-11-30 0[78]:[15]x' `<보관>` | cut -c1-300
7. kkumteul이 알려 준 것(참고): "넘치는 때 · 모자란 때" 스위치는 이미 있다 — `season_enabled` · `autumn_len/mult` · `winter_mult` · `pile_decay`. 더미 장치(`pile_enabled` · `docs/pile.md`)를 다시 볼 일이 생기면 `season_enabled + autumn_len 800 · autumn_mult 2.0 + winter_mult 0.05 + pile_decay 0.0002`부터.

## 결정 대기 (사용자) — 막지 않음
- 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`) · 연습 자리 `runs/respond/r1-try/`는 사용자 확인 전에는 안 지운다.

## 막다른 길
- **쌓기를 먹이 더미로 남기는 장치(`pile_enabled`)만으로 "지킬 것" 만들기 → 더미가 서지 않는다**(차례 23: 쌓은 이가 도로 먹음 50% · 부스러기로 사라짐 49% · 남이 먹음 0.4% — 쌓아 둘 까닭이 세계에 없다). "N스텝 뒤에야 먹힘" 스위치는 안 지었다(까닭이 안 풀린다).
- **새 개체를 조금 닫힌 문(θ 0.21 · g ≈ 0.3)으로 태어나게 해 "배워서 열기" → 세계에서 굶는다.**
- **도파민 기준선을 빠르게(tau 50) → 되돌림 배움이 깨진다** · **문의 배움을 로그 대칭으로 → 안 풀린다** · **평균 보상 R̄를 비평가에서 빼기만 → 안 풀린다(추정 — 안 지어 봄)**.
- **지금 뇌에서 치는 값 · 보상만 옮겨 가려 치기를 진화로 세우기 → 닫음**(차례 13 · 17 · 18 · 19) · **몸 물결 1만으로 가려 치기 · 삼가기 보기 → 닫음**(차례 20) · **문의 느린 배움만으로 "치고 되맞아 삼가기" → 치기가 한살이에 두세 번뿐이라 못 익힌다**(차례 22 — 그래서 편도체).
- 뇌를 "한 덩어리 신경망 + 입력 덧칸"으로 넓히기 · 스파이크 뉴런 수준 · 기저핵 · 편도체 식을 앞선 꼴(설계 16절의 "글 그대로")로 되돌리기 → 안 한다.
- 문의 배움에 `K_NM_BURST`를 그대로 · 앞이마 통로에 일반 문 · 시상 정규화를 길든 값의 합으로 · 제 문 되먹임을 문턱에 → 안 한다(`<계획 가>` 조각 4 ~ 6 절).
- **`kernels.py`의 `P_*` · `Q_*`, `stages.py`의 `F_*` · `I_*` 칸을 늘리기 → 안 한다**(칸 수를 고정한 시험). 뇌 2.0의 새 표는 저장 안 하는 State 필드로(`b2_ex`처럼).
- 앞선 것 → grep -n '엔진 인수인계 본문(2026-11-30 07:3x' -A 2 `<보관>` | cut -c1-2500

## 시작 때 확인
- `git fetch origin` 뒤 `git status -sb`(깨끗하고 origin/main과 같아야 한다) · `ListAgents`
- `free -m | sed -n 2p; uptime; systemctl --user list-units 'brain2*' 'amyg*' 'pile*' 'bush*' --no-legend | cut -c1-60; ls ~/git/kkumteul/runs/amyg ~/git/kkumteul/runs/brain2w | grep -c .` · `ls ~/git/kkumteul/runs/amyg/*/done ~/git/kkumteul/runs/brain2w/100k-*/done`
- 끝난 것: 조각 8(5d87379 — `brain2_amyg` · preset `brain2_amyg` · `B2_VERSION` 4 · 버전 3 체크포인트는 채워서 읽음 · 난수 48) · 차례 23 · 24 k 1 팔 · hitwatch 기준선(19066d3) · kkumteul이 지은 것: 더미 장치(f89f93b) · `scripts/hitwatch.py`(b7a9b6b)

## 교훈 (상황 → 찾을 곳)
- 편도체를 고칠 때(연합 가능성 내림을 통로 합산으로 · "단서가 꺼졌다"는 켜진 칸의 절반 넘게 바뀔 때만 · 씨앗을 바꿔 가르면 연결 표가 달라져 배운 값의 뜻이 어긋남) → `<계획 나>` 끝 "조각 8을 지으며 정해진 것"
- 다른 세션이 main에 올린 것과 부딪힐 때(`rng.py` 끝 · `kernels.py`의 `OTHER_SCRATCH` 줄은 양쪽 다 살려 합친다 · 난수 번호는 미리 나눠 준다: 47 더미 · 48 펼침 층 · 49 덤불) · 합친 뒤에는 뇌 시험 + `test_pile.py` · `test_hitwatch.py`를 다시 돌린다
- 문이 통로별로 안 갈릴 때 · 벌이 이어지면 안 쓴 통로의 문도 내려가는 까닭 → `<기록>`의 차례 21 · 22
- 메모리 폴더도 Write가 막힌다 → 스크래치패드에 쓰고 `cp` · 띄움 스크립트는 부하를 찍기만 한다 — `uptime`을 먼저 본다
- 굶음의 까닭 둘 · 기준선의 꼴 · 문이 닫히는 길을 찾을 때(G·x̂ · N·x̂ · ρ · δ̃를 항별로) → `<계획 가>`의 "조각 7 뒤" 절
- 앞선 교훈 → grep -n '엔진 교훈(2026-11-30' `<보관>` | cut -c1-160
