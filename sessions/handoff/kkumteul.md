# 꿈틀 인수인계
마지막 갱신: 2026-12-01 05:25 ET · 본판을 도움 — engine이 맡긴 넷을 끝냄(복제 마을 도구 · 덤불 네 팔 표 · 복제 마을 판 두 번 · 맥락별 치기 표) · **남은 것 하나: 덤불 U(retaliation 두 판이 유닛으로 도는 중) → 읽어서 engine에 보내기**
요약: 세계 시뮬레이션 꿈틀(공개 레포 — 글에는 "사용자"). 최종 목표 셋은 순서대로(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 · `CLAUDE.md`). **이 세션(`kkumteul`)은 본판 일을 `kkumteul-engine`과 겹치지 않게 돕는다 — engine이 맡긴 조각을 짓고 읽는다(판을 띄우는 것도 engine이 맡기면 한다 · 판정 기록 · status는 engine 몫). LLM 마을(`kkumteul/llm_village/`)은 세워 뒀다.** 작업 가지 `night/2026-11-26-kkumteul` · 작업 폴더 `.claude/worktrees/night-2026-11-26` — 시작하면 Bash로 `cd <작업 폴더>` 한 번. 커밋하면 `git fetch origin && git merge origin/main` → `git push` → `git push origin HEAD:main`. **원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다.** 인수인계는 두 폴더에 같은 내용(wrap-close는 원래 폴더 판을 받는다 · 6,000자 안 · 원래 폴더 · `runs/`로는 Write가 막히므로 작업 폴더에 쓰고 `cp`로 옮긴다 · 유닛용 스크립트는 scratchpad에). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(통째로 읽지 않고 `grep -n` · `sed -n` · **두 폴더 판이 다르다 — `cp`로 덮지 말고 두 곳에 각각 덧붙인다**). 파이썬은 원래 폴더의 `.venv/bin/python`.
운영 규칙(전문은 #BD2): ① 사용자는 announcement하고만 소통한다 — 보고 · 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉽게 풀어서) · 막히면 바로 알린다 ② 검토를 받지 않는다(2축 포함) · 판정은 느슨하게 · 지어 둔 도구를 먼저 돌린다 ③ **LLM 마을은 닫혀 있다** — 유료 판 0 · 무료 손질도 안 한다. 사용자가 먼저 "다시 열자"고 할 때만 연다(누계 $88.05 / 상한 $100) ④ 엔진 코드 · 읽기 스크립트는 명세를 정해 서브에이전트 하나에 맡기고 확인한다(시작 때 읽기만으로 맥락이 찬다) ⑤ **자원(12코어 · 15GB)**: 시험 · 판 앞에 `uptime; free -g` — 부하 10 이상이거나 여유 3GB 미만이면 기다린다. 전체 `pytest`는 돌리지 않는다 — 새 시험 + 닿는 시험만 `memcap --max 3G`로. 오래 도는 것은 `memcap --bg <이름> --log <파일>` 유닛으로(2스레드 · 부하 9 이상이면 기다리는 묶음).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없다 · 앞선 원문 전부는 #BD2의 0번):
- (12/01 01:12 · 중계 · 원문) "그럼 일단 메인은 본판으로 가고, llm은 냅두는 걸로 하자. cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행해줘." → 처리됨(LLM 마을 세움 · 본판 돕기 · 자원 규칙 ⑤)
- (11/30 17:34 ~ 17:49) 감각기관을 다 준다 · 근육 · 호르몬은 뇌를 거쳐서만 · 지시문에 생물학 지식을 넣지 않는다 → 지킴(전문 #BD2)
1. **첫 일 — 덤불 U(차례 26 ㉢)를 읽어 engine에 보낸다.** `retaliation.py --burn 3000 --segs 12`가 유닛 둘로 돈다: `bush-retal`(old-bush · 03:57 띄움 · 토막 하나에 18분쯤 → 07:40쯤 끝 · 로그 `runs/bush/retal/old-bush.log` · 결과 `runs/bush/retal/old-bush.json`) · `bush-retal-b2`(b2-bush · 05:21 띄움 · 더 느릴 수 있음 · 끝나면 `runs/bush/retal/b2-bush.done`). ⚠ `bush-retal`은 묶음이라 old-bush가 끝나면 b2-bush를 **또** 돌리기 시작한다(같은 json을 덮어씀) — `runs/bush/retal-chain.log`에 "끝: old-bush"가 서면 `systemctl --user stop bush-retal`로 멈춘다(내가 띄운 유닛). 볼 값: "같은 피해자를 다시 치는 해 ÷ 수입"(U)이 2%를 넘는가(지금 0.23 · 0.29%) — json의 U · U_모두. 기준 · 닫는 조건은 engine 기록 차례 26(`sessions/develop/kkumteul-communication.md`): U가 두 뇌 모두 2% 아래 + leaver_hit가 대조와 안 갈림(이미 안 갈림) → 곳간 · 덤불 줄을 닫는다. 표 + 한 줄로 `kkumteul-engine`에 보낸다. 스크립트가 제 레포 코드로 읽는다(1fcbe2e와는 편도체 설정 한 줄 차이 — 덤불 판에는 무관).
2. 그 뒤 engine의 청을 기다린다(없으면 `ListAgents`로 살아 있는지 보고 "다음 조각이 있나" 한 줄). engine이 지금 하는 것: 차례 30 · 31(attack_damage · attack_gain 팔 · 빼앗기 팔 5만 스텝) · 조각 10(해마 개체 칸). 건드리지 않는 것: `config.py`의 뇌 2.0 절 · `brain2*.py` · `checkpoint.py`의 뇌 2.0 버전 검사. 난수 용도는 49까지 씀 — 새 용도는 50부터.
3. 이 세션이 engine에 보낸 결과(engine이 기록 · status에 적음 — 다시 하지 않는다):
- 덤불 네 팔(bushwatch): 치기가 덤불 곁에 몰린다(곁 치기율 old 0.75% · b2 0.47% — 대조의 같은 터의 5배) · 그러나 leaver_hit 3 ~ 4%로 대조와 안 갈림 · prior_stays 절반 아래 → "붐벼서 치는 것"(약하게 없음 쪽).
- 복제 마을(차례 29 · 닫힘): 1차(`runs/clone2` · 가장 오래 산 개체)는 치기가 1/12로 꺼져 판정 불가 — 바탕 판에서 치기는 소수에 몰려 있다(87%는 0번 · 상위 10%가 98%). 2차(`runs/clone3` · 치는 개체 79466045)는 치기 몫 16.6%(치는 성질은 유전체에 있다) · 보임 층 비가 서명 다름 0.81 · 서명 같음 0.86 · 편도체 끔 0.78 → "서명으로 알아보고 삼간다"는 약하게 없음.
- 맥락별 치기(ctxwatch · 네 판): 쏠림은 되갚기 자리(저를 친 개체가 닿아 있으면 2배 · 편도체 판에서는 사라짐)와 친척(더 침)뿐 · 먼저 온 쪽이 지키는 꼴 · 남을 치는 꼴 · 덤불 다툼의 비대칭은 없음. 결과 `runs/ctxwatch/<판>-5000.json`.
4. 안 한 것 · 알아 둘 것: clonevillage의 채움(`min_agents`)은 새 개체에 `e_start`를 공짜로 넣는다(L_INJECT) · ctxwatch의 되갚기는 "싸움의 이어짐"과 못 가른다 · 덤불 곁에 붙어 있으면 끼니 수 계수가 불어난다 · 본판 몸 쪽 감각의 뒷일(독 아픔 꼬리표 1.0 · `note_hit` 전용 시험 없음)은 engine이 청하면.
5. (세워 둠 — 사용자가 다시 열 때만) LLM 마을 모닥불 마을: 살림은 맞춰 뒀다(설계 노트 39-8). 다시 열리면 안 · 값부터 올린다. 옛 후보 → #BD2의 2번.

## 결정 대기 (사용자)
- 없음.

## 막다른 길
- 복제 마을에서 기증자를 "가장 오래 산 개체"로 두기 → 안 치는 다수 쪽이라 치기가 사라진다. 치기를 볼 판은 `--donor`로 치는 개체를 고른다(개체별 치기 몫 표: `runs/clone2/attack-by-agent-s2-p01.json`).
- 더미(곳간) 줄: engine의 연기 판에서 더미가 서지 않았다(쌓은 이가 도로 먹음 24 ~ 50% · 썩음 49 ~ 76% · 남이 먹음 1% 아래) → 지연 스위치는 짓지 않는다 · 줄은 덤불 꼴로 넘어갔고 덤불도 "지킴"은 안 보였다.
- LLM 마을의 유료 판 · 무료 손질 · 안 올리기 → 닫힘(사용자 12/01 01:12).
- 부하가 높을 때 전체 `pytest` 돌리기 → 10분을 넘겨 멈췄다. 닿는 시험만 고른다.
- ② · ③을 노린 판을 ①이 서기 전에 부르기 · 관습 · 신호 맞추기를 성과로 올리기 → 안 한다.
- 그 밖에 닫은 줄 · 접은 길 전부 → #BD2의 "닫은 줄" · "막다른 길".

## 시작 때 확인
- `systemctl --user is-active bush-retal bush-retal-b2; cat ../../../runs/bush/retal-chain.log; tail -2 ../../../runs/bush/retal/*.log | cut -c1-200`(작업 폴더에서) — retaliation 두 판이 어디까지 왔나
- `git fetch -q origin; git rev-list --left-right --count HEAD...origin/main` — 뒤 수가 0이 아니면 `git merge origin/main` · 앞 수가 0이 아니면(wrap 커밋) `git push origin HEAD:main`
- `uptime; free -g | sed -n 2p` — 부하 · 여유 메모리(규칙 ⑤) · `ListAgents`로 engine이 살아 있는지
- 끝난 것: 맥락별 치기 읽기 도구 `scripts/ctxwatch.py`(`1ae2d1c` · 시험 6) · 복제 마을 도구 `scripts/clonevillage.py`(`b8d5f9d` · 시험 7 · `docs/clonevillage.md`) · `tests/test_replay.py` 38 통과(덤불 합침 뒤) · 덤불 장치 + `scripts/bushwatch.py`(`a27f846`) · `scripts/hitwatch.py`(`b7a9b6b`)

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 무리의 평균 행동(치기 몫 · 비)을 읽기 전에 개체별 분포부터 본다 — 소수가 전부를 낼 수 있다 · 대조 팔(편도체 끔)까지 본 뒤에 "알아본다"를 말한다 · 뒤에서 돈 것이 예상보다 빨리 끝나면 출력부터 본다(이번엔 numba 캐시 덕에 정상) · 오래 도는 묶음은 차례로 걸지 말고 처음부터 유닛을 나눈다(묶음 안의 뒷일은 도중에 못 뺀다) → 이 인수인계
- 혼자 서는 읽기 스크립트(`scripts/` · `--code`로 코드 사본을 받음)는 옛 체크포인트도 읽는다 · `see_slot`은 `body_enabled`까지 켜져야 채워진다 · 재는 도구는 "상태 해시가 같다" 시험을 같이 둔다 · engine과 같은 날 `rng.py` · `kernels.py` 끝에 덧붙이면 합칠 때 부딪힌다 → 이 인수인계
- 살림이 빠듯한지는 "하루 드는 기운 대 먹는 양"부터 셈한다 · 사용자 결정이 일 도중에 닿으면 끝난 것은 커밋만 하고 "세워 둠"을 적는다 → grep -n '01:5x #BF1' <보관>
- 가짜 개체에 맞춘 살림은 실제 모델에게 빠듯하다 · 엔진 조각은 서브에이전트 + 그동안 다른 일 → grep -n '00:5x #BE1' <보관>
- 그 앞의 교훈 줄 전부 → grep -n '00:4x #BD2' <보관> 뒤 그 절의 "교훈" 칸
