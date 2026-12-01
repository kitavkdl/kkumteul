# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-01 04:2x ET · 서른여덟째 엔진 세션(02:33~04:2x): 차례 25 · 27 · 28 읽음(**편도체: 아픔 눈금 0.1이면 두려움이 때린 개체에 붙는다(약하게 있음) · 진화는 그 삼가기를 버린다(약하게 없음 — 줄 닫음)**) · 새 설정 `brain2_amyg_out_strike`(main 3607e45) · 차례 24 마무리 · 덤불 판(차례 26) 띄움 — ㉠ · ㉡ 약하게 없음 · 차례 30(맞음이 값비싼 세계) 띄움 · 보고 둘.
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
1. **차례 30 읽기 — 맞음이 값비싸면 진화가 삼가기를 남기는가(목표 ① · 12/01 04:2x 띄움 · 코드 `3607e45`)**: 유닛 `amyg-l2a`(`runs/amyg/l2a-dmg02` — 대조) · `amyg-l2b`(`l2b-dmg10` — `attack_damage=1.0` · `attack_gain=0.1`) 5만 스텝씩 → 끝나면 유닛 `amyg-read30`이 저절로 읽어 `runs/amyg/read30.done`을 세운다. 볼 것: `cat runs/amyg/genes-l2.txt`(유전자 무리 평균 — 출발값: 두려움 → 치기 1.69 ± 0.77 · 앞 · 뒤 · 왼 0.60 · 0.70 · 0.55) · `runs/amyg/read-l2*.json` · `python3 runs/hitwatch/cmp.py runs/hitwatch/amyg-l2a-dmg02.json runs/hitwatch/amyg-l2b-dmg10.json` · stats의 `pop` · `deaths_killed`. 기준은 `<기록>` 차례 30(`dmg10`의 치기 · 굳기 유전자가 대조보다 0.3 넘게 위에 남으면 "약하게 있음"). → `<기록>` · status · announcement.
   - 서면: insight의 "제삼자 피하기" — X가 Y를 치는 것을 본 Z가 못 본 Z′보다 X 앞에서 덜 다가가거나 덜 치는가(새 장치 없이 읽기 도구로 · 대조는 서명 같음 팔) → 피해진 X가 손해를 보는가(곁 이웃 수 · 끼니 · 맞는 몫). 읽기 도구 짓기는 `kkumteul`에 맡길 만하다.
   - 안 서면: 다음 손잡이는 친 쪽의 이득(`attack_gain`을 0 가까이 — insight). 그것도 아니면 이 줄을 닫는다.
2. **kkumteul 세션에 맡겨 둔 것 받기**: ㉠ 차례 26 ㉢ — `bush-retal`(덤불 본 팔 둘의 "같은 피해자를 다시 치는 해 ÷ 수입" U가 2%를 넘는가). ㉡은 이미 "약하게 없음"이므로 U도 못 넘으면 **곳간 · 덤불 줄을 닫는다**(status 기각 칸에 한 줄). ㉡ 차례 29 복제 마을 — 1차(`runs/clone2` · 기증자 = 가장 오래 산 개체)는 세 팔 모두 치기가 1/12로 꺼져 판정 불가 → 치는 개체를 기증자로 다시 도는 중(`runs/clone3` · 유닛 `clone3-chain`). 기준은 `<기록>` 차례 29(서명 다름만 보임 층 비 0.7 아래 · 서명 같음 · 편도체 끔은 1 근처).
3. **뇌 2.0 다음 조각 = 조각 10(해마 개체 칸 · 낯섦 → 아세틸콜린)** — insight 12/01 04:1x: 지금 효과가 "그 개체를 기억해서"인지 "그 순간 두려운 것이 보여서"인지 가르려면 시야에서 사라졌다 돌아와도 이어지는지 봐야 한다(상구 · 소뇌 · 되돌려 틀기는 ①에서 한 칸 더 멀다). 서브에이전트(새 것 · fork 아님)에 한 장 브리프로: 읽을 곳(`<설계>` 해당 절 · 시험 13 · `<계획 나>` 전부 · `brain2.py` · `brain2_amyg.py` · `brain2_lab.py` · `tests/test_brain2_amyg.py`) · 스위치 기본 꺼짐 · 블록은 끝에만 · `B2_VERSION` 5 · 꺼지면 비트까지 그대로 · `P_*`/`F_*` 칸 안 늘림 · 난수 용도 50부터 · 커밋은 내가 · 끝에 `<계획 나>`에 "조각 10을 지으며 정해진 것". (이 세션이 04:19에 조각 9 서브에이전트를 띄웠다가 1분 만에 멈췄다 — 남긴 변경 없음.) 조각 9(상구)는 그다음.
4. 뒤로 둔 것(조각 8에 안 넣은 것 · `brain2_gate_elig_act` 기본값 · 몸 물결 2 등) → grep -n '엔진 막다른 길 · 교훈 전문(2026-12-01 04:2x' -A 40 `<보관>` | grep '뒤로 둔\|안 넣은' | cut -c1-600
5. 참고: 세계에서 편도체를 켜는 꼴 = `body_sig=1,body_dir=1,body_face=1,body_amount=1,body_own=1,brain2_amyg=1,brain2_amyg_scale_pain=0.1`(아픔 눈금 0.1이 있어야 아픔 통로가 선다 — 눈금 1.0이면 2.7%) · 치기 칸 처음 값 `brain2_amyg_out_strike`(기본 0). 유전자 처음 값 설정은 **버전 3 체크포인트(`runs/brain2w/100k-k1` 끝)에서 가를 때만** 먹는다(버전 4에서 가르면 저장된 유전자 그대로). 읽기 스크립트(runs 아래 · git 밖): `runs/amyg/read_amyg.py`(두려움 크기) · `read_genes.py`(편도체 유전자 평균) · `runs/hitwatch/cmp.py` — `PYTHONPATH=<코드 사본>`으로.
- 끝난 것: 차례 25(편도체 연기 — 산다 · 아픔 통로 안 섬) 3607e45 · 차례 27(눈금 0.1이면 때린 개체가 보일 때 0.3 ~ 0.7배만 침: 약하게 있음) abdbab9 · 차례 28(5만 스텝 — 진화가 삼가기를 버림: 약하게 없음 · 이 줄 닫음) · 차례 24 마무리 · 차례 26 ㉠ · ㉡ 4d9be6d

## 결정 대기 (사용자) — 막지 않음
- 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`) · 연습 자리 `runs/respond/r1-try/`는 사용자 확인 전에는 안 지운다.

## 막다른 길
- **편도체만 켜서 "벌이 그 상대에 붙고 진화가 남긴다" → 한살이 안에서는 붙지만(차례 27) 진화가 버린다**(차례 28: 5만 스텝에 두려움 → 굳기 · 치기 유전자 20 ~ 45% 내림 · 치기 1.7 ~ 1.8배 — 침이 싸다(잃는 에너지 ≈ 0.02)). 세계 쪽 손잡이(차례 30) 없이 다시 돌리지 않는다.
- **복제 마을의 기증자를 "가장 오래 산 개체"로 → 치기가 꺼진다**(치기는 무리의 3%가 98%를 한다 — 기증자는 치는 개체에서).
- 앞선 막다른 길 전문(더미 장치 · 닫힌 문으로 태어나기 · 도파민 기준선 · 치기를 진화로 세우기 · 뇌를 한 덩어리로 넓히기 · `P_*`/`F_*` 칸 늘리기 등 — **새 길을 잡기 전에 읽는다**) → grep -n '엔진 막다른 길 · 교훈 전문(2026-12-01 04:2x' -A 14 `<보관>` | cut -c1-600

## 시작 때 확인
- `git fetch origin` 뒤 `git status -sb`(깨끗하고 origin/main과 같아야 한다) · `ListAgents`
- `free -m | sed -n 2p; uptime; systemctl --user list-units 'brain2*' 'amyg*' 'bush*' 'clone*' 'pile*' 'bush*' --no-legend | cut -c1-60; ls ~/git/kkumteul/runs/amyg ~/git/kkumteul/runs/brain2w | grep -c .` · `ls ~/git/kkumteul/runs/amyg/*/done ~/git/kkumteul/runs/brain2w/100k-*/done`
- 끝난 것: 조각 8(5d87379 — `brain2_amyg` · preset `brain2_amyg` · `B2_VERSION` 4 · 버전 3 체크포인트는 채워서 읽음 · 난수 48) · 차례 23 · 24 k 1 팔 · hitwatch 기준선(19066d3) · kkumteul이 지은 것: 더미 장치(f89f93b) · `scripts/hitwatch.py`(b7a9b6b)
- 끝난 것: **차례 24 마저 읽기(긴 판 `brain2w-100k` · 코드 `fac5f44`)** — 세 팔 모두 10만 스텝을 삶 · k 1이 k 0보다 나쁘지 않음(`<기록>` 차례 24 마무리 · 4d9be6d)
- 끝난 것: **복제 마을(insight 추천 ②)**: 살아남은 유전체 하나를 복제 · 변이와 번식 끔 · 뇌 2.0 학습만 — 팔 셋(무늬 서명 다름 / 같음 / 편도체 끔) → 도구는 kkumteul 세션이 지음(`scripts/clonevillage.py` · b8d5f9d) · 판은 위 2번 ㉡(차례 29)으로 이어짐

## 교훈 (상황 → 찾을 곳)
- 편도체를 고칠 때 → `<계획 나>` 끝 "조각 8을 지으며 정해진 것"
- 다른 세션이 main에 올린 것과 부딪힐 때 · 띄움 스크립트(`BASE`는 절대 경로 · `EVERY`) · 읽기 스크립트의 `PYTHONPATH` → grep -n '엔진 막다른 길 · 교훈 전문(2026-12-01 04:2x' -A 40 `<보관>` | cut -c1-400
