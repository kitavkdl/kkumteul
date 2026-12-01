# 꿈틀 인수인계
마지막 갱신: 2026-12-01 13:25 ET · 본판을 도움 — engine에 표 다섯을 보냄(keep 대 cb · v1-hard · 나이 칸 · s1-socm 대 s1-soc) · 도구 둘 지음(meetwatch 나이 칸 ㉤ · `witnesswatch.py`) · **남은 것: 해마 끈 읽기 표 보내기 → keep 나이 표 다시 읽기 → 목격 읽기 두 팔**
요약: 세계 시뮬레이션 꿈틀(공개 레포 — 글에는 "사용자"). 최종 목표 셋은 순서대로(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 · `CLAUDE.md`). **이 세션(`kkumteul`)은 본판 일을 `kkumteul-engine`과 겹치지 않게 돕는다 — engine이 맡긴 조각을 짓고 읽는다(판정 기록 · status는 engine 몫). LLM 마을(`kkumteul/llm_village/`)은 세워 뒀다.** 작업 가지 `night/2026-11-26-kkumteul` · 작업 폴더 `.claude/worktrees/night-2026-11-26`. 커밋하면 `git -C <작업 폴더> fetch origin` → `merge origin/main` → `push` → `push origin HEAD:main`(`cd <폴더> && git`은 훅이 막는다 — `git -C`). **원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다.** 인수인계는 두 폴더에 같은 내용(wrap-close는 원래 폴더 판을 받는다 · 6,000자 안 · 원래 폴더 · `runs/`로는 Write가 막히므로 작업 폴더나 scratchpad에 쓰고 `cp`로 옮긴다). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(통째로 읽지 않고 `grep -n` · `sed -n` · **두 폴더 판이 다르다 — `cp`로 덮지 말고 두 곳에 각각 덧붙인다**). 파이썬은 원래 폴더의 `.venv/bin/python`.
운영 규칙(전문은 #BD2): ① 사용자는 announcement하고만 소통한다 — 보고 · 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉽게 풀어서) · 막히면 바로 알린다 ② 검토를 받지 않는다(2축 포함) · 판정은 느슨하게 · 지어 둔 도구를 먼저 돌린다 ③ **LLM 마을은 닫혀 있다**(유료 판 · 무료 손질 모두) — 사용자가 먼저 "다시 열자"고 할 때만 연다(누계 $88.05 / 상한 $100) ④ 엔진 코드 · 읽기 스크립트는 명세를 정해 서브에이전트 하나에 맡기고 확인한다(작은 고침 · git 밖 스크립트는 직접) ⑤ **자원(12코어 · 15GB)**: 시험 · 판 앞에 `uptime; free -g` — 부하 10 이상이거나 여유 3GB 미만이면 기다린다. **읽기 유닛은 한 번에 하나씩만 새로 띄운다**(announcement 자원 지킴이가 13:00에 부하 17.7로 경고 — engine 유닛 여럿이 같이 돈다). 전체 `pytest`는 돌리지 않는다 — 새 시험 + 닿는 시험만 `memcap --max 3G`로. 오래 도는 것은 `memcap --bg <이름> --log <파일>` 유닛으로(2스레드 · 판마다 유닛 하나).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없다 · 앞선 원문 전부는 #BD2의 0번):
- (12/01 01:12 · 중계 · 원문) "그럼 일단 메인은 본판으로 가고, llm은 냅두는 걸로 하자. cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행해줘." → 처리됨(LLM 마을 세움 · 본판 돕기 · 자원 규칙 ⑤)
- (11/30 17:34 ~ 17:49) 몸 2.0 지시 → 지킴(전문 #BD2)
1. **첫 일 — 해마 끈 읽기를 keep과 나란히 engine에 보낸다("덜 친다"가 개체를 알아봐서인가).** 유닛 `meet-keepnohipp`(`v2a-keep` 끝 · `--set brain2_hipp=0` · 1만 스텝 · 12:54 띄움 · 13:35쯤 끝 · 표 `runs/meetwatch/v2a-keep-readnohipp-10000.txt` · 끝나면 `…readnohipp.done`). 대조인 옛 keep 읽기(`v2a-keep-10000` · 자발 침 3,393 · 칸별 ×10⁴ 31.9 · 13.6 · 3.7 · 같은 짝 안 0.0017 → 0.0005 · 부호 69 대 54)에는 나이 표가 없다 → **keep을 새 도구로 한 번 더 돌린다**(아래 틀에서 `--set` 없이 · 이름 `meet-keepage` · 출력 `v2a-keep-age-10000`). 볼 것: 칸별 줄당 치기율 · 같은 짝 안 1번째 → 4번째+ · 표 끝 ㉤의 "같은 받침 표준화 … 비"(json `age.standardized.common`)가 해마를 끄면 1 쪽으로 가는가(가면 "알아봐서 덜 친다" · 그대로면 고름 · 자리).
   띄우는 틀(R = 원래 폴더의 `runs` · W = 작업 폴더): `NUMBA_NUM_THREADS=2 ~/.local/bin/memcap --bg <이름> --log $R/meetwatch/<출력>.txt --max 3G -E NUMBA_NUM_THREADS -- bash -c "nice -n 10 <원래 폴더>/.venv/bin/python $W/scripts/meetwatch.py $R/valley/v2a-keep --code $R/code-af4a834 [--set …] --steps 10000 --out $R/meetwatch/<출력>.json && touch $R/meetwatch/<출력>.done"` — 스텝당 0.2초(1만 스텝 35분쯤).
2. **목격 읽기 두 팔(engine 12:59 청 — 평판의 싹 · 목표 ①).** 도구 `scripts/witnesswatch.py`(커밋 `40b5164` · 시험 12 · 실제 판 400스텝 어긋난 스텝 0 · 창 100에서 스텝당 0.216초 · 창 500의 속도는 미확인). `v2a-keep` 끝 1만 스텝(코드 `af4a834` · `--window 500`)을 그대로 한 번 + `--set brain2_amyg_scale_other=0` 한 번 — 출력은 `runs/witness/v2a-keep-10000` · `v2a-keep-noother-10000`쯤. engine에 표 하나: 구경꾼-사건 수 · ㉠ 닿은 줄 · ㉡ 치기 명령 · 물러남 · ㉢ 두려움의 이중 비((A 뒤 ÷ 앞) ÷ (D 뒤 ÷ 앞)) + 구간 · 끈 팔. 명세와 다른 곳(같이 알릴 것): 깨끗한 사건 간격이 2W(`--clean-gap`) · D k개면 1/k 무게 · 400스텝 시험에서는 사건의 대부분(567 / 680)이 "깨끗하지 않음"으로 빠졌다 — 사건 수가 모자라면 창을 줄여(250) 다시.
3. 그 뒤 engine의 청을 기다린다. engine이 하는 것: 차례 37(사회 예측 · `runs/valley/s1 ~ s3-*` · 코드 `e8d890b`) 뒤 줄. 건드리지 않는 것: `config.py`의 뇌 2.0 절 · `brain2*.py` · `checkpoint.py`. 난수 용도는 새로 쓰기 전에 `rng.py` 끝을 본다.
4. 읽기 도구(전부 `--code <코드 사본>` · 2스레드 · `memcap --max 3G`): `meetwatch`(짝별 만남 번호 + ㉤ 나이 칸 · `--age-bins`) · `witnesswatch` · `stealwatch` · `runs/valley/read_bush.py`(git 밖) · `ctxwatch` · `hitwatch` · `bushwatch` · `clonevillage`.
5. 이 세션이 engine에 보낸 결과(engine이 기록 · status에 적음 — 다시 하지 않는다 · 앞선 것은 `grep -n '13:2x #BH1\|10:3x #BG1' <보관>`):
- 차례 36 ㉣ keep 대 cb: 만남은 안 줄었고(cb가 닿음 12% 더) 치기 명령만 15분의 1 · "덜 친다" 꼴은 keep 그대로, cb(침 227)에서는 같은 짝 안에서 안 보임.
- 차례 35 ② v1-hard: 거듭 만남은 soft보다 더 서는데 침 218 · 방향은 같음(비 0.14 · 부호 18 대 9) → 약하게 있음(표본 작음).
- **나이 칸(v1-soft 2만 스텝)**: 가공 안 한 비 0.19의 절반은 나이(나이 100 아래가 가장 많이 치고 1번째 만남 줄의 39%) · 나이 칸 다섯 모두 0.31 ~ 0.42 · 표준화 비 **0.37** → "거듭 만날수록 덜 친다" 약하게 있음 유지.
- 차례 37 s1-socm 대 s1-soc: 가공 안 한 비 0.25 대 0.54이나 나이 표준화 0.85 대 0.79 · 같은 짝 안 부호 반반 → 갈린다 약하게 없음. **s1 두 팔에서는 0.37이 안 보인다(0.8 안팎)** — keep 끝 창에서 0.37이 되풀이되는지가 1번의 keep 다시 읽기로 같이 나온다.
6. 안 한 것: 처음 보는 상대를 덤불 곁에 넣는 대조(engine이 청하면) · `v2a-nohipp` 팔의 meetwatch는 engine이 거둠.
7. (세워 둠 — 사용자가 열 때만) LLM 마을 모닥불 마을 → #BD2의 2번.

## 결정 대기 (사용자)
- 없음.

## 막다른 길
- 덤불 골짜기에서 씨앗 하나짜리 팔의 침 수 견줌 → 침 수는 치는 소수 계통의 흥망에 떠돈다(engine 판정 · 차례 36). 같은 짝 안의 비 · 같은 창에서 읽는 동안만 설정을 끄는 읽기로 본다.
- 넓은 세계 판에서 "거듭 만남" 재기 → 짝이 다시 안 만난다(덤불 골짜기에서만 선다).
- 더미(곳간) · 덤불 U 줄 → 닫힘. LLM 마을의 유료 판 · 무료 손질 → 닫힘(사용자 12/01 01:12). ② · ③을 노린 판을 ①이 서기 전에 부르기 · 관습 · 신호 맞추기를 성과로 올리기 → 안 한다.
- 그 밖의 닫은 줄 → #BD2.

## 시작 때 확인
- `systemctl --user is-active meet-keepnohipp; ls ../../../runs/meetwatch/ | grep -E 'readnohipp|keep-age'` — 해마 끈 읽기 끝났나
- `git -C . fetch -q origin; git -C . rev-list --left-right --count HEAD...origin/main` — 뒤 수가 0이 아니면 `merge origin/main` · 앞 수가 0이 아니면(wrap 커밋) `push origin HEAD:main`
- `uptime; free -g | sed -n 2p` — 규칙 ⑤ · `ListAgents`로 engine 확인
- 끝난 것: **첫 일 — v1-hard 거듭 만남을 읽어 engine에 보낸다(차례 35 ②).** → 11:36 보냄(5번)
- 끝난 것: 안 한 것 · 알아 둘 것: v1-soft의 "덜 친다"를 나이 칸 안에서 다시 세기 → 12:40 보냄(표준화 0.37) · 나머지는 6번
- 끝난 것: meetwatch ㉤ 나이 칸(`1878b2d` · 시험 11) · `witnesswatch.py`(`40b5164` · 시험 12)

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 만남 번호별 치기율을 읽기 전에 나이 칸부터 가른다 · 표준화 비는 줄이 넉넉한 칸만으로("같은 받침") · 이어 읽은 두 읽기는 독립된 되풀이가 아니다 · 도는 유닛은 고치기 전 스크립트로 끝난다 → grep -n '13:2x #BH1' <보관>
- 치기를 읽기 전에 자발과 강제 충동을 가른다 · 새 판에 읽기를 걸기 전에 200스텝으로 스텝당 시간과 "어긋난 스텝 0"을 본다 · 대조 팔까지 본 뒤에 "알아본다"를 말한다 · 재는 도구는 "상태 해시가 같다" 시험을 같이 둔다 → grep -n '10:3x #BG1' <보관>
- 그 앞의 교훈 → grep -n '#BF1\|#BE1\|#BD2' <보관>
