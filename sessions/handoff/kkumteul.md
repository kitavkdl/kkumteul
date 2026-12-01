# 꿈틀 인수인계
마지막 갱신: 2026-12-01 18:20 ET · 본판을 도움 — engine 청 6(차례 43 공유지 덤불 읽기) 진행 중: `scripts/commonswatch.py` 지음(시험 5 · push) · 대조 중간 읽기 끝 · **남은 것: `runs/own43/c-com` 첫 체크포인트 읽기 + 끝 읽기 둘(도는 유닛 없음)**
요약: 세계 시뮬레이션 꿈틀(공개 레포 — 글에는 "사용자"). 최종 목표 셋은 순서대로(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 · `CLAUDE.md`). **이 세션(`kkumteul`)은 본판 일을 `kkumteul-engine`과 겹치지 않게 돕는다 — engine이 맡긴 조각을 짓고 읽는다(판정 기록 · status는 engine 몫). LLM 마을(`kkumteul/llm_village/`)은 세워 뒀다.** 작업 가지 `night/2026-11-26-kkumteul` · 작업 폴더 `.claude/worktrees/night-2026-11-26`. 커밋하면 `git -C <작업 폴더> fetch origin` → `merge origin/main` → `push` → `push origin HEAD:main`(`cd <폴더> && git`은 훅이 막는다 — `git -C`). **원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다.** 인수인계는 두 폴더에 같은 내용(wrap-close는 원래 폴더 판을 받는다 · 6,000자 안 · 원래 폴더 · `runs/`로는 Write가 막히므로 작업 폴더나 scratchpad에 쓰고 `cp`로 옮긴다). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(통째로 읽지 않고 `grep -n` · `sed -n` · **두 폴더 판이 다르다 — `cp`로 덮지 말고 두 곳에 각각 덧붙인다**). 파이썬은 원래 폴더의 `.venv/bin/python`.
운영 규칙(전문은 #BD2): ① 사용자는 announcement하고만 소통한다 — 보고 · 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉽게 풀어서) · 막히면 바로 알린다 ② 검토를 받지 않는다(2축 포함) · 판정은 느슨하게 · 지어 둔 도구를 먼저 돌린다 ③ **LLM 마을은 닫혀 있다**(유료 판 · 무료 손질 모두) — 사용자가 먼저 "다시 열자"고 할 때만 연다(누계 $88.05 / 상한 $100) ④ 엔진 코드 · 읽기 스크립트는 명세를 정해 서브에이전트 하나에 맡기고 확인한다(작은 고침 · git 밖 스크립트는 직접) ⑤ **자원(12코어 · 15GB)**: 시험 · 판 앞에 `uptime; free -g` — 부하 10 이상이거나 여유 3GB 미만이면 기다린다. **읽기 유닛은 한 번에 하나씩만 새로 띄운다**(announcement 자원 지킴이가 13:00에 부하 17.7로 경고 — engine 유닛 여럿이 같이 돈다). 전체 `pytest`는 돌리지 않는다 — 새 시험 + 닿는 시험만 `memcap --max 3G`로. 오래 도는 것은 `memcap --bg <이름> --log <파일>` 유닛으로(2스레드 · 판마다 유닛 하나).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없다 · 앞선 원문 전부는 #BD2의 0번):
- (12/01 01:12 · 중계 · 원문) "그럼 일단 메인은 본판으로 가고, llm은 냅두는 걸로 하자. cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행해줘." → 처리됨(LLM 마을 세움 · 본판 돕기 · 자원 규칙 ⑤)
1. **첫 일 — engine 청 6(18:06 · 목표 ①): 차례 43 공유지 덤불 판 `runs/own43/c-com`(`bush_commons_knee=0.5,bush_commons_lo=0.25` — 덤불에 남은 양이 0.5 아래면 덜 자란다 · 코드 `runs/code-306f308` · 10만 스텝 · 19:40쯤 끝 · 체크포인트 2만 5천 스텝쯤마다)을 `commonswatch`로 읽어 대조 `runs/own39/L-single-long`(코드 `runs/code-33b9cbc`)과 표 하나로 engine에 보낸다.** 볼 것: 가문이 참아서 덤불이 남는가(① 든 양 · 턱 이상 스텝 몫 · 들어간 몫 ② 곁 머릿수 ③ 주인이 곁에 있으면서 안 뜯은 몫 ④ 턱 아래에서 뜯은 개체가 뒤 20스텝에 맞는 몫).
   - ㉠ `ls $R/own43/c-com/checkpoints/*.npz`에 첫 새 체크포인트(90,291,957쯤 · 18:30쯤)가 보이면: `scripts/commonswatch.py $R/own43/c-com --code $R/code-306f308 --steps 3000 --out $R/own43/read/c-com-<스텝>-3000.json`(3번 틀 · 2분 반 · 1.9GB) → 이미 끝난 대조 중간 `runs/own43/read/L-090300000-3000.txt`와 나란히.
   - ㉡ `c-com/done`이 서면(19:40쯤): `c-com` 끝 읽기 + 대조 끝 `… $R/own39/L-single-long --code $R/code-33b9cbc …` 한 번씩(하나씩 차례로).
   - 대조 중간 값(바탕): 든 양 평균 0.221 · 턱 이상 스텝 몫 0.117 · 들어간 몫 0.993 · 남은 덤불 0/24 · 머릿수 3 안 2.57 · 10 안 9.73 · 주인 뜯음 0.988(턱 닫음 0.001) · 뒤 20스텝에 맞은 몫 — 턱 아래에서 뜯음 0.019 · 턱 이상 0.090 · 곁 0.015 · 0.061(대조에서도 든 양 많은 덤불이 4배 더 맞는다). 공유지를 켜자마자 500스텝(적응 전): 들어간 몫 0.323 · 주인 뜯음 0.989.
   자원: engine 판이 같이 돈다 — 띄우기 전 `uptime; free -m`(부하 10 미만 · available 3,000MB 이상 · 18:13에 부하 10.2였다) · **한 번에 하나만**. 건드리지 않는 것: `config.py`의 뇌 2.0 절 · `brain2*.py` · `checkpoint.py` · `rng.py` 순서.
2. **읽는 동안 끄는 읽기의 함정**: 유전자의 처음 값인 설정(`brain2.py`의 `_gene_block` — 편도체 `us_w` · `scale` · `alpha` 등)은 `--set`으로 이미 사는 개체에 안 먹는다(스위치 `brain2_hipp` 등은 먹는다). 유전자는 witnesswatch · meetwatch의 `--zero-gene 블록:칸`(예 `am_us:4` = 남의 아픔 통로)으로 끈다.
3. 띄우는 틀(R = 원래 폴더의 `runs` · W = 작업 폴더): `NUMBA_NUM_THREADS=2 ~/.local/bin/memcap --bg <이름> --log $R/<폴더>/<출력>.txt --max 3G -E NUMBA_NUM_THREADS -- bash -c "nice -n 10 <원래 폴더>/.venv/bin/python $W/scripts/<도구>.py <체크포인트> --code $R/code-af4a834 … --out $R/<폴더>/<출력>.json && touch $R/<폴더>/<출력>.done"` · 1분 뒤 `is-active` · 실패한 이름은 `systemctl --user reset-failed <이름>`.
4. 읽기 도구(`commonswatch` · `ownwatch` · `quellwatch` 더함 · 전부 `--code <코드 사본>` · 2스레드 · `memcap --max 3G`): `meetwatch`(`--age-bins`) · `witnesswatch` · `stealwatch` · `runs/valley/read_bush.py`(git 밖) · `ctxwatch` · `hitwatch` · `bushwatch` · `clonevillage`. quell: `--arm base|top|ctrl --k K [--sched <top의 json>]`(3,000스텝 10분).
5. 이 세션이 engine에 보낸 결과(engine이 기록 · status에 적음 — 다시 하지 않는다): 청 1 ~ 5(quell · 편도체 배움 끈 읽기 · ownwatch 제3자 벌 · 되돌아옴 · 긴 창 — 전부 약하게 없음) + 친족도 스냅샷(한 덤불 = 한 핏줄 · 같은 덤불 곁 짝의 12세대 안 공통 조상 0.900 대 다른 덤불 0.010 · `runs/valley/kin_bush.py`) → `grep -n '#BJ1\|#BI1\|#BH1' <보관>`. engine이 그사이 적은 것: 치기는 덤불 24곳 가운데 세 곳(8 · 13 · 20번) 가문만 · 가문 섞기(`birth_scatter=60`) · 자리값 · 떠남 줄 모두 닫음.
7. (세워 둠 — 사용자가 열 때만) LLM 마을 모닥불 마을 → #BD2의 2번.

## 결정 대기 (사용자)
- 없음.

## 막다른 길
- 덤불 골짜기에서 씨앗 하나짜리 팔의 침 수 견줌 → 침 수는 치는 소수 계통의 흥망에 떠돈다(engine 판정 · 차례 36). 같은 짝 안의 비 · 같은 창에서 읽는 동안만 설정을 끄는 읽기로 본다.
- 넓은 세계 판에서 "거듭 만남" 재기 → 짝이 다시 안 만난다(덤불 골짜기에서만 선다). 그 밖의 닫은 줄 → #BD2.
- 더미(곳간) · 덤불 U 줄 → 닫힘. LLM 마을의 유료 판 · 무료 손질 → 닫힘(사용자 12/01 01:12). ② · ③을 노린 판을 ①이 서기 전에 부르기 · 관습 · 신호 맞추기를 성과로 올리기 → 안 한다.

## 시작 때 확인
- `systemctl --user list-units --type=service --state=running --no-legend | grep -i 'com-\|own-\|quell'; ls ../../../runs/own43/read ../../../runs/own43/c-com/checkpoints` — 이 세션 유닛이 남아 있나(`own4x-*`는 engine 것) · 새 체크포인트 · engine의 새 청(받은 메시지)
- `git -C . fetch -q origin; git -C . rev-list --left-right --count HEAD...origin/main` — 뒤 수가 0이 아니면 `merge origin/main` · 앞 수가 0이 아니면(wrap 커밋) `push origin HEAD:main`
- `uptime; free -g | sed -n 2p` — 규칙 ⑤ · `ListAgents`로 engine 확인

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 설정을 끄는 읽기를 걸기 전에 그 값이 스위치인지 유전자 처음 값인지 본다(유전자면 `--set`은 헛돈다 · 검증에도 걸릴 수 있다) · 유닛을 띄운 뒤 1분 안에 살아 있는지 본다 → 2번
- 한 짝만 읽고 판정을 보내지 않는다(되돌아옴을 첫 짝에서 "약하게 있음"으로 보냈다가 다른 시작점 짝에서 뒤집혀 고쳐 보냄 — 안 배우는 두 판끼리의 차부터 본다) · 인수인계는 커밋 전에 글자 수를 `assert`로 본다 · 값이 전부 0이면 버그인지 따로 세어 본다 → 5번의 #BJ1
- 만남 번호별 치기율을 읽기 전에 나이 칸부터 가른다 · 표준화 비는 줄이 넉넉한 칸만으로("같은 받침") · 이어 읽은 두 읽기는 독립된 되풀이가 아니다 · 도는 유닛은 고치기 전 스크립트로 끝난다 → grep -n '13:2x #BH1' <보관>
- 앞선 교훈 → grep -n '10:3x #BG1\|#BF1\|#BE1\|#BD2' <보관>
