# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-01 06:25 ET · 서른아홉째 엔진 세션(04:22~06:25): 차례 29 · 30 읽음(약하게 없음 둘) · **차례 31 빼앗기 세계 — 진화가 "두려울 때 치지 않기"를 남김(약하게 있음 · 이 줄의 첫 양성)** · 뇌 2.0 조각 10(해마 `c3228cc`) · 조각 9(상구 `d090fc6`) 올림 · 차례 32(해마 세계 연기 — 장부가 + 뿐: 약하게 없음) · 보고 둘.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 **진화 시뮬레이션(엔진 판) 전담.** **사용자 12/01 01:12: 메인은 본판 · LLM 마을은 세워 둠 · `kkumteul` 세션은 본판을 돕는다(일 나눔은 이 세션이 정한다).** **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션 인지 — 순서대로 · 속도·도구는 수단.** 이 세션은 Fable · 높음. 아래 `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(**원래 폴더 판**), `<기록>` = `sessions/develop/kkumteul-communication.md`(**작업 폴더 판**이 최신), `<설계>` = `docs/superpowers/specs/2026-11-30-brain-design.md`, `<계획 나>` = `docs/superpowers/plans/2026-12-01-brain2-stage-b.md`(끝에 "조각 8 · 10 · 9를 지으며 정해진 것" — 세계에서 켜는 설정 · 가를 팔 제안이 거기 있다).

## 일하는 꼴
- **이 인수인계는 원래 폴더 판이 최신이다**(작업 폴더 판은 낡았다 — 읽지 않는다).
- **레포 `CLAUDE.md` "일하는 방식 — 결과 먼저"를 먼저 읽는다**: 검토 없음(wrap 때 포함) · 판정은 느슨하게 · 지어 둔 도구 먼저 · 두 번째에 닫고 다른 길. **예외(사용자 11/30 17:49): 뇌는 가볍게 하지 않고 제대로.**
- **사용자는 announcement하고만 소통한다**: 화면은 한 줄만 · 보고와 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉬운 말 · `ToolSearch select:SendMessage` 먼저).
- **작업 폴더 `.claude/worktrees/engine` · 가지 `engine`**. 커밋 → `git pull --rebase -q origin main` → `git push -q origin HEAD:main`(고친 파일만 · **git 명령은 한 응답에 하나씩 · `cd X && git` 말고 `git -C X`**). 인수인계만은 원래 폴더 판을 고치고(**Write 도구로는 못 쓴다 — 스크래치패드에 쓰고 `cp`**) `wrap-close --commit "<원래 폴더>:…"`로 — **`--push`는 붙이지 않는다**.
- `docs/status.md`(+ `docs/status-history.md` 맨 위 한 줄) · `sessions/tasks.md`는 엔진 판 칸만. 기준 · 결과는 `<기록>` 끝에 차례로(지금 끝 = 차례 32 결과 + "차례 31 덧붙임").
- 실행 결과는 원래 폴더의 `runs/`. 띄우기 전 `free` · `uptime`(여유 3GB 미만이나 부하 10 이상이면 기다림) · 상한 3G(`memcap`). 코드 사본은 `bash runs/mkcode.sh <올린 커밋 번호>`. **팔 띄우기: `BASE=<체크포인트 — 반드시 절대 경로> OUT=<runs 아래 폴더> THREADS=3 EVERY=5000 bash runs/arms-launch.sh <커밋> <스텝> <꼬리표> "<팔 이름>:<설정,설정>" …`** — **띄운 뒤 1분쯤 지나 실행 폴더와 `<팔>.log`를 꼭 본다**(이 세션이 상대 경로를 줘 30분을 날렸다). 새 코드 사본은 첫 팔이 컴파일에 7분쯤.
- 끝나면 저절로 읽는 유닛: 스크래치패드에 `until ! systemctl --user is-active -q <유닛>; do sleep 30; done` 뒤 읽기 스크립트들을 돌리는 sh를 쓰고 `memcap --bg <이름> --log … --max 3G -- bash <sh>`. 읽기 스크립트(runs 아래 · git 밖 · `PYTHONPATH=<코드 사본>`): `runs/amyg/read_genes.py`(편도체 유전자 평균) · `read_amyg.py`(두려움) · `runs/hipp/read_hipp.py`(해마 읽는 자리 · `hp_out` 유전자) · `scripts/hitwatch.py` + `runs/hitwatch/cmp.py` · kkumteul이 지은 `scripts/ctxwatch.py`(맥락별 치기) · `scripts/stealwatch.py`(개체별 장부 · 되받아친 짝).
- **명령이 길면 막힌다 → 스크래치패드에 스크립트를 쓰고 한 줄로.** 시험: `NUMBA_NUM_THREADS=3 nice $HOME/git/kkumteul/.venv/bin/python -m pytest -q tests/test_brain2_*.py tests/test_body.py tests/test_core.py tests/test_stages.py`(369개 · 15분 · 백그라운드로). **numba 캐시 함정**: `brain2_*.py`가 바뀌면 시험 전에 `trash kkumteul/__pycache__/brain2*.nb* >/dev/null 2>&1`.
- **큰 구현은 서브에이전트에**(`Agent` · `isolation: worktree` · 한 장 브리프 — 조각 10은 50분 · 조각 9는 33분): 그쪽 가지에 커밋만 시키고, 돌아오면 `git show --stat`로 보고 `git cherry-pick <커밋>` → 시험을 내가 다시 돌린 뒤 올린다.
- **맥락이 빨리 찬다**: `<설계>`(8만 자)는 절만. 다른 세션의 긴 전언이 맥락을 많이 먹는다 — 답은 짧게 청한다. 맥락 20만이 넘으면 일을 더 벌리지 말고 교대.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없음 — announcement가 옮긴 것)
- (12/01 01:12 announcement 전언 · 원문) "그럼 일단 메인은 본판으로 가고, llm은 냅두는 걸로 하자. cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행해줘." → 지키는 중(띄울 때마다 부하 · 메모리 확인 · 판마다 `memcap`)
- (11/30 17:25) "작업 계속 진행해줘. 너무 지지부진했다." · (11/30 17:49) "뇌는 … 제대로" → 지킴
1. **차례 33 — 자발 치기만 남긴 빼앗기 세계(목표 ① · 가장 먼저)**: kkumteul의 `stealwatch`가 밝힌 것 — **실제 침의 88%가 강제 충동(`norm_impulse` 0.015)이다.** 차례 28 ~ 32의 치기 수 · 맞은 횟수는 대부분 진화가 고를 수 없는 몫이었다. 바탕 = 빼앗기 팔 끝 `runs/amyg/l2c-steal/checkpoints/ckpt_000090216957.npz` · 코드 사본 `d090fc6`(새로 만든다) · 팔: 그대로 / `norm_impulse=0`(자발만) / `norm_impulse=0` + 해마 켬(`brain2_hipp=1,brain2_hipp_oxt_floor=0.3,brain2_hipp_us_touch=0` — 설정 이름은 `grep -n 'brain2_hipp_us_' kkumteul/config.py`로 확인). 5,000스텝 연기 → 살면 5만. 볼 것: 강제 치기 없이도 치기가 남는가(빼앗는 이득으로) · 두려움 → 치기 문턱 유전자 · 해마 개체 칸에 − 가 서는가(차례 32에서는 개체당 0.005 — 닿음의 + 에 묻힘 · **두 번째이자 마지막**: − 가 안 서면 "맞음이 개체 장부에 남을 만큼 잦지 않다"로 닫는다). 기준을 `<기록>`에 먼저 적고 띄운다.
2. **상구(조각 9) 세계 연기**: 같은 바탕에서 해마 켬 / + `brain2_sc=1` / + `brain2_sc_orient=0` / + `brain2_sc_inh_pen=0`(팔 제안은 `<계획 나>` 끝). 볼 것: 사는가 · `sc_out`의 시선 바뀜(`SCO_SHIFT` · `SCO_HOLD`) · 닿음 층 비. 차례 29의 기준("셋이 같으면 상구가 먼저")에 닿는 판이다.
3. **kkumteul에서 받을 것**: 덤불 U(`bush-retal` — old-bush 07:55쯤 · b2-bush 09:20쯤 · `runs/bush/retal/<팔>.json`). U가 2%를 못 넘으면 **곳간 · 덤불 줄을 닫는다**(status 기각 칸에 한 줄). 손이 비면 자발 치기만 가른 `stealwatch` 옵션을 청한다.
4. **빼앗기 줄의 남은 것**: 차례 31은 씨앗 하나(두려움 → 치기 문턱 1.84 대 대조 1.17 · 손해만 5배 1.10). 1번의 긴 판이 되풀이 구실을 한다. insight의 다음 팔("맞은 개체가 N스텝 안에 그 때린 개체를 치면 피해 k배" — 새 규칙 · 새 개체 칸 필요)은 약탈이 퍼지지 않아 안 띄웠다 — 1번에서 자발 치기가 사라지면 그때. 피붙이 복수(편도체 손질)는 개체 알아봄이 선 뒤(리서처 RR19 · RR20: `docs/research/raw/recognition-retaliation.md`).
5. **뇌 2.0 다음 조각 = 조각 11(되돌려 틀기 — 잠)**: 먼저 시제품으로 번짐(12 대 24칸)을 정한다(`<계획 나>` 조각의 차례). 해마 사건 칸이 재료(앞 스텝 x̂의 두드러진 12칸 · 열린 통로 4개)를 이미 담는다. 1 · 2번 판이 도는 동안 서브에이전트로.
6. 뒤로 둔 것(조각 8에 안 넣은 것 · `brain2_gate_elig_act` 기본값 · 몸 물결 2 등) → grep -n '엔진 막다른 길 · 교훈 전문(2026-12-01 04:2x' -A 40 `<보관>` | grep '뒤로 둔\|안 넣은' | cut -c1-600
- 끝난 것: 차례 29(복제 마을 — 서명으로 알아보고 삼간다: 약하게 없음 · 편도체를 꺼도 같은 비) 9d19b4a · 차례 30(손해만 5배: 약하게 없음) 35759e1 · 차례 31(빼앗기: 약하게 있음) df90b0c · 차례 32 + 차례 31 덧붙임 02b41e5

## 결정 대기 (사용자) — 막지 않음
- 시제품 작업 폴더 셋(`.claude/worktrees/agent-*` 옛 것) · 연습 자리 `runs/respond/r1-try/`는 사용자 확인 전에는 안 지운다. 이 세션이 만든 서브에이전트 작업 폴더 둘(`agent-ac1ed706237f21da9` · `agent-ab12bc6b5b8482d87`)은 내용이 main에 다 들어갔다(지워도 잃는 것 없음 — 아직 안 지움).

## 막다른 길
- **맞은 쪽 손해만 올리기(차례 30) · 편도체만 켜기(차례 28)로는 진화가 삼가기를 안 남긴다** — 친 쪽 이득이 함께 커야 한다(차례 31). 판돈 없는 세계에서 삼가기 긴 판을 다시 돌리지 않는다.
- **복제 마을(차례 29)은 닫음**: 치는 개체를 복제하면 모두가 쳐서 두려움이 누구에게나 차고, 편도체를 꺼도 "때린 개체가 보이면 덜 침"의 비가 같다 — **`hitwatch` 보임 층 비는 재는 칸의 구조 탓이 섞여 판정에 쓰지 않는다**(닿음 층 · 유전자 평균으로 본다).
- **해마 개체 칸에 꺼림(− 값) → 치기 문턱 유전자를 줘도 안 갈린다(차례 32)**: − 칸이 거의 없다(닿음 US + 1이 흔함). 닿음 부호를 0으로 하기 전에는 `avoid` / `retal` 팔을 다시 안 돌린다.
- 복제 마을의 기증자를 "가장 오래 산 개체"로 → 치기가 꺼진다(치기는 무리의 3%가 98%).
- 앞선 막다른 길 전문(**새 길을 잡기 전에 읽는다**) → grep -n '엔진 막다른 길 · 교훈 전문(2026-12-01 04:2x' -A 14 `<보관>` | cut -c1-600

## 시작 때 확인
- `git fetch origin` 뒤 `git status -sb`(깨끗하고 origin/main과 같아야 한다) · `ListAgents`
- `free -m | sed -n 2p; uptime; systemctl --user list-units 'amyg*' 'hipp*' 'bush*' 'clone*' 'ctx*' 'steal*' --no-legend | cut -c1-60`(이 세션이 띄운 것은 모두 끝났다 — 도는 것은 kkumteul의 `bush-retal`뿐이어야 한다)
- `ls ~/git/kkumteul/runs/code-d090fc6 2>/dev/null || echo '(코드 사본 아직 없음 — bash runs/mkcode.sh d090fc6)'`
