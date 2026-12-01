# 꿈틀 인수인계
마지막 갱신: 2026-12-01 17:22 ET · 본판을 도움 — engine 청 넷 다 끝 · `ownwatch.py` ㉰에 되돌아옴 + 다른 덤불 곁에 든 몫 + 뒤 201 ~ 1000스텝 창(시험 6) · **도는 유닛 없음 · engine의 다음 청(`runs/own41/t-ten100`에 ownwatch)을 기다린다**
요약: 세계 시뮬레이션 꿈틀(공개 레포 — 글에는 "사용자"). 최종 목표 셋은 순서대로(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 · `CLAUDE.md`). **이 세션(`kkumteul`)은 본판 일을 `kkumteul-engine`과 겹치지 않게 돕는다 — engine이 맡긴 조각을 짓고 읽는다(판정 기록 · status는 engine 몫). LLM 마을(`kkumteul/llm_village/`)은 세워 뒀다.** 작업 가지 `night/2026-11-26-kkumteul` · 작업 폴더 `.claude/worktrees/night-2026-11-26`. 커밋하면 `git -C <작업 폴더> fetch origin` → `merge origin/main` → `push` → `push origin HEAD:main`(`cd <폴더> && git`은 훅이 막는다 — `git -C`). **원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다.** 인수인계는 두 폴더에 같은 내용(wrap-close는 원래 폴더 판을 받는다 · 6,000자 안 · 원래 폴더 · `runs/`로는 Write가 막히므로 작업 폴더나 scratchpad에 쓰고 `cp`로 옮긴다). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(통째로 읽지 않고 `grep -n` · `sed -n` · **두 폴더 판이 다르다 — `cp`로 덮지 말고 두 곳에 각각 덧붙인다**). 파이썬은 원래 폴더의 `.venv/bin/python`.
운영 규칙(전문은 #BD2): ① 사용자는 announcement하고만 소통한다 — 보고 · 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉽게 풀어서) · 막히면 바로 알린다 ② 검토를 받지 않는다(2축 포함) · 판정은 느슨하게 · 지어 둔 도구를 먼저 돌린다 ③ **LLM 마을은 닫혀 있다**(유료 판 · 무료 손질 모두) — 사용자가 먼저 "다시 열자"고 할 때만 연다(누계 $88.05 / 상한 $100) ④ 엔진 코드 · 읽기 스크립트는 명세를 정해 서브에이전트 하나에 맡기고 확인한다(작은 고침 · git 밖 스크립트는 직접) ⑤ **자원(12코어 · 15GB)**: 시험 · 판 앞에 `uptime; free -g` — 부하 10 이상이거나 여유 3GB 미만이면 기다린다. **읽기 유닛은 한 번에 하나씩만 새로 띄운다**(announcement 자원 지킴이가 13:00에 부하 17.7로 경고 — engine 유닛 여럿이 같이 돈다). 전체 `pytest`는 돌리지 않는다 — 새 시험 + 닿는 시험만 `memcap --max 3G`로. 오래 도는 것은 `memcap --bg <이름> --log <파일>` 유닛으로(2스레드 · 판마다 유닛 하나).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없다 · 앞선 원문 전부는 #BD2의 0번):
- (12/01 01:12 · 중계 · 원문) "그럼 일단 메인은 본판으로 가고, llm은 냅두는 걸로 하자. cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행해줘." → 처리됨(LLM 마을 세움 · 본판 돕기 · 자원 규칙 ⑤)
1. **첫 일 — engine(17:20에 교대)의 청을 기다린다: 새 장치 판 `runs/own41/t-ten100`(`bush_tenure_steps=100` — 오래 지킬수록 덤불이 더 자람 · 코드 `runs/code-fba8c30` · 17:45쯤 끝)에서 자리 지킨 길이가 늘었으면 engine이 그 판에 `ownwatch`(제3자 벌 · 되침 · 되돌아옴)를 청한다. 그때까지 새로 띄우지 않는다.** 띄우는 틀: `scripts/ownwatch.py <실행 폴더> --code $R/code-fba8c30 --steps 10000 --window 200 --out $R/own/<이름>.json`(스텝당 0.045초 · 7분 · 1.9GB · ㉮ · ㉯ · ㉰가 한 번에). **셋째 창(201 ~ 1000)은 실제 판에서 처음 도는 것이다 — 표의 그 줄이 나오는지 본다.** 알아 둘 것: 200 ~ 300스텝 안에는 다른 덤불에 거의 못 닿는다(덤불 24 · 사이 거리 중앙 50.6 · 300스텝 자리 옮김 중앙 7.4 — s-single에서 255 가운데 1) → 떠났는지는 201 ~ 1000스텝 창으로 본다. engine에 물어 둔 침 수 어긋남(16:35)은 답 미확인(추정: 구간 · 판 흔들림 — a 짝도 1,395 대 5,430).
   자원: engine 유닛이 같이 돈다(branch 판 하나 3GB) — 띄우기 전 `uptime; free -m`(부하 10 미만 · available 3,000MB 이상) · **한 번에 하나만 띄우고 끝난 뒤 다음**(둘을 같이 띄우면 여유가 2GB 아래로 내려간다). 건드리지 않는 것: `config.py`의 뇌 2.0 절 · `brain2*.py` · `checkpoint.py` · `rng.py` 순서.
2. **읽는 동안 끄는 읽기의 함정**: 유전자의 처음 값인 설정(`brain2.py`의 `_gene_block` — 편도체 `us_w` · `scale` · `alpha` 등)은 `--set`으로 이미 사는 개체에 안 먹는다(스위치 `brain2_hipp` 등은 먹는다). 유전자는 witnesswatch · meetwatch의 `--zero-gene 블록:칸`(스텝마다 0으로 누름 · 예 `am_us:4` = 남의 아픔 통로)으로 끈다.
3. 띄우는 틀(R = 원래 폴더의 `runs` · W = 작업 폴더): `NUMBA_NUM_THREADS=2 ~/.local/bin/memcap --bg <이름> --log $R/<폴더>/<출력>.txt --max 3G -E NUMBA_NUM_THREADS -- bash -c "nice -n 10 <원래 폴더>/.venv/bin/python $W/scripts/<도구>.py <체크포인트> --code $R/code-af4a834 … --out $R/<폴더>/<출력>.json && touch $R/<폴더>/<출력>.done"` · 1분 뒤 `is-active` 확인 · 실패한 이름을 다시 쓰려면 `systemctl --user reset-failed <이름>`.
4. 읽기 도구(`ownwatch` · `quellwatch` 더함 · 전부 `--code <코드 사본>` · 2스레드 · `memcap --max 3G`): `meetwatch`(짝별 만남 번호 + ㉤ 나이 칸 · `--age-bins`) · `witnesswatch` · `stealwatch` · `runs/valley/read_bush.py`(git 밖) · `ctxwatch` · `hitwatch` · `bushwatch` · `clonevillage`. quell: `--arm base|top|ctrl --k K [--sched <top의 json>]`(3,000스텝 10분).
5. 이 세션이 engine에 보낸 결과(engine이 기록 · status에 적음 — 다시 하지 않는다 · 앞선 것은 `grep -n '13:2x #BH1\|10:3x #BG1' <보관>`):
- 해마 끈 읽기 · 목격 읽기 두 팔 · 청 1 quell(K 16 · 4 — "소수가 다툼을 눌러 왔다" 약하게 없음 · 두 번째에 닫음) · 청 2 편도체 배움 끈 읽기(침 +33% · 거듭 만나 덜 침은 남음) → `grep -n '16:3x #BI1' <보관>`.
- **청 3 ownwatch(`runs/own39/s-single` 끝 1만 스텝 · 16:27)**: 구경꾼 이중 비 own 1.19[0.86 ~ 1.75] · non 1.01 · 침 기록 제3자 침 own ÷ non 0.70 · 0.88 → 제3자 벌 약하게 없음 · 주인이 맞은 침의 36%는 주인이 먼저 친 뒤 · 주인이 친 침입자의 되침 5.2% → 12.7%.
- **청 4 ownwatch(`w-single-w3` 끝 1만 스텝 · 16:35)**: 침 3,373(s-single 3,138) — 준 갈래는 "주인이 곁을 침" 821(937)뿐 · 주인에게 맞은 개체의 되침 5스텝 0.074 → 0.113(s-single 0.052 → 0.127) · 구경꾼 이중 비 own 0.79 · non 0.64[0.50 ~ 0.79] → 제3자 벌 약하게 없음 그대로(표 전문은 `runs/own/*.txt`).
- **청 4 되돌아옴(네 판 · 17:10 · `runs/own/*-back-10000.txt`)**: 주인에게 맞은 비주인이 뒤 50 ~ 200스텝에 그 덤불 곁에 다시 있는 몫 — s-single 0.828 · w-single-w3 0.719 · a-single 0.704 · a-single-w3 0.667 / 안 맞은 바탕 대비 1.00 · 0.89 · 0.94 · 0.95 / 머문 스텝 몫 바탕 대비 0.87 · 0.82 · 0.98 · 0.80 → "맞으면 그 덤불을 피하게 배운다" 약하게 없음(차이가 시작점 사이 흔들림만 함 · 두 번째에 닫음) · 뒤 1 ~ 49스텝은 네 판 다 0.98(바로 안 떠난다).
6. engine에 알린 것: 청 1 ~ 4 표 전부(끝 17:10) — 판정 기록 · status는 engine 몫. 안 한 것: 처음 보는 상대를 덤불 곁에 넣는 대조(engine이 청하면).
7. (세워 둠 — 사용자가 열 때만) LLM 마을 모닥불 마을 → #BD2의 2번.

## 결정 대기 (사용자)
- 없음.

## 막다른 길
- 덤불 골짜기에서 씨앗 하나짜리 팔의 침 수 견줌 → 침 수는 치는 소수 계통의 흥망에 떠돈다(engine 판정 · 차례 36). 같은 짝 안의 비 · 같은 창에서 읽는 동안만 설정을 끄는 읽기로 본다.
- 넓은 세계 판에서 "거듭 만남" 재기 → 짝이 다시 안 만난다(덤불 골짜기에서만 선다). 그 밖의 닫은 줄 → #BD2.
- 더미(곳간) · 덤불 U 줄 → 닫힘. LLM 마을의 유료 판 · 무료 손질 → 닫힘(사용자 12/01 01:12). ② · ③을 노린 판을 ①이 서기 전에 부르기 · 관습 · 신호 맞추기를 성과로 올리기 → 안 한다.

## 시작 때 확인
- `systemctl --user list-units --type=service --state=running --no-legend | grep -i 'quell\|own-back\|meet'; ls ../../../runs/own` — 이 세션 유닛이 남아 있나(`own39-*`는 engine 것) · engine이 새 청을 보냈나(announcement · 받은 메시지)
- `git -C . fetch -q origin; git -C . rev-list --left-right --count HEAD...origin/main` — 뒤 수가 0이 아니면 `merge origin/main` · 앞 수가 0이 아니면(wrap 커밋) `push origin HEAD:main`
- `uptime; free -g | sed -n 2p` — 규칙 ⑤ · `ListAgents`로 engine 확인

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 설정을 끄는 읽기를 걸기 전에 그 값이 스위치인지 유전자 처음 값인지 본다(유전자면 `--set`은 헛돈다 · 검증에도 걸릴 수 있다) · 유닛을 띄운 뒤 1분 안에 살아 있는지 본다 → 2번
- 만남 번호별 치기율을 읽기 전에 나이 칸부터 가른다 · 표준화 비는 줄이 넉넉한 칸만으로("같은 받침") · 이어 읽은 두 읽기는 독립된 되풀이가 아니다 · 도는 유닛은 고치기 전 스크립트로 끝난다 → grep -n '13:2x #BH1' <보관>
- 앞선 교훈 → grep -n '10:3x #BG1\|#BF1\|#BE1\|#BD2' <보관>
