# 꿈틀 인수인계
마지막 갱신: 2026-12-02 18:30 ET · Opus·high(Fable 한도 — 12/3 08:00 ET까지 임시) · 욕구 → 자기 모델 닫음(약하게 없음 · `docs/need.md`) · engine 청 6(공유지 덤불 끝 읽기 — 약하게 없음) · 청 7(차례 46 장치 `af5513b`) 넘김 · 도는 유닛 없음
요약: 세계 시뮬레이션 꿈틀(공개 레포 — 글에는 "사용자"). 최종 목표 셋은 순서대로(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 · `CLAUDE.md`). **이 세션(`kkumteul`)은 본판 일을 `kkumteul-engine`과 겹치지 않게 돕는다 — engine이 맡긴 조각을 짓고 읽는다(판정 기록 · status는 engine 몫).** 작업 가지 `night/2026-11-26-kkumteul` · 작업 폴더 `.claude/worktrees/night-2026-11-26`. 커밋하면 `git -C <작업 폴더> fetch origin` → `merge origin/main` → `push` → `push origin HEAD:main`(`cd <폴더> && git`은 훅이 막는다 — `git -C`). **원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다.** 인수인계는 두 폴더에 같은 내용(wrap-close는 원래 폴더 판을 받는다 · 6,000자 안 · 원래 폴더 · `runs/`로는 Write가 막히므로 작업 폴더나 scratchpad에 쓰고 `cp`로 옮긴다). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(통째로 읽지 않고 `grep -n` · `sed -n` · **두 폴더 판이 다르다 — `cp`로 덮지 말고 두 곳에 각각 덧붙인다**). 파이썬은 원래 폴더의 `.venv/bin/python`.
운영 규칙(전문은 #BD2): ① 사용자는 announcement하고만 소통한다 — 보고 · 결재 요청은 `kkumteul-announcement`에 SendMessage로만(쉽게 풀어서) · 막히면 바로 알린다 ② 검토를 받지 않는다(2축 포함) · 판정은 느슨하게 · 지어 둔 도구를 먼저 돌린다 ③ 엔진 코드 · 읽기 스크립트는 명세를 정해 서브에이전트 하나에 맡기고 확인한다(작은 고침 · git 밖 스크립트는 직접) ④ **자원(12코어 · 15GB)**: 시험 · 판 앞에 `uptime; free -g` — 부하 10 이상이거나 여유 3GB 미만이면 기다린다. **읽기 유닛은 한 번에 하나씩만 새로 띄운다**(announcement 자원 지킴이가 13:00에 부하 17.7로 경고 — engine 유닛 여럿이 같이 돈다). 전체 `pytest`는 돌리지 않는다 — 새 시험 + 닿는 시험만 `memcap --max 3G`로. 오래 도는 것은 `memcap --bg <이름> --log <파일>` 유닛으로(2스레드 · 판마다 유닛 하나).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없다 · 중계 원문):
- (12/02 18:28) "규칙이나 벌 등을 세우기 위해서 막 일부러 환경을 조성하지는 마. 다만 엉뚱하거나 이상한 것, 혹은 완벽하게 유사한 세계를 구현하는 방향성은 찬성이야." (18:29 정정) "일부러 그렇게 계속해서 짜맞추는 행동만 하지 말라는거야. 아예 금하는게 아니고" → 아직(1번 — engine을 도울 때 규칙 · 벌 노린 장치만 줄줄이 말고 엉뚱한 세계 · 실제를 본뜬 세계를 섞는다)
- (12/01 18:21) "그러면 그냥 2번 3번은 폐기하고, 1위만 가지고 계속 돌리는 것으로 하되, 말은 언어규범을 주는 것으로 하자(영어로)" → 본판만 · 말 장치는 engine 몫
1. **첫 일 — engine의 다음 청을 받는다(0번 기준으로 · 규범 짜맞추기 장치만 잇따르면 엉뚱 · 실제 본뜨기 쪽을 같이 제안).** 차례 45(시야 8 · 떠올림 0.6 · `runs/lang45`) 읽기 · 차례 46(덤불 돌림 + 먹이 낱말 기울임 — 듣는 쪽이 못 보는 먹이를 말한 쪽이 아는 세계) 판은 engine 몫. 욕구 → 자기 모델은 닫았다(복사 실험 안 함). 칸은 engine과 합쳐 둘.
2. **읽는 동안 끄는 읽기의 함정**: 유전자의 처음 값인 설정(`brain2.py`의 `_gene_block` — 편도체 `us_w` · `scale` · `alpha` 등)은 `--set`으로 이미 사는 개체에 안 먹는다(스위치 `brain2_hipp` 등은 먹는다). 유전자는 witnesswatch · meetwatch의 `--zero-gene 블록:칸`(예 `am_us:4` = 남의 아픔 통로)으로 끈다.
3. 띄우는 틀(R = 원래 폴더의 `runs` · W = 작업 폴더): `NUMBA_NUM_THREADS=2 ~/.local/bin/memcap --bg <이름> --log $R/<폴더>/<출력>.txt --max 3G -E NUMBA_NUM_THREADS -- bash -c "nice -n 10 <원래 폴더>/.venv/bin/python $W/scripts/<도구>.py <체크포인트> --code $R/code-af4a834 … --out $R/<폴더>/<출력>.json && touch $R/<폴더>/<출력>.done"` · 1분 뒤 `is-active` · 실패한 이름은 `systemctl --user reset-failed <이름>`.
4. 읽기 도구(`commonswatch` · `ownwatch` · `quellwatch` 더함 · 전부 `--code <코드 사본>` · 2스레드 · `memcap --max 3G`): `meetwatch`(`--age-bins`) · `witnesswatch` · `stealwatch` · `runs/valley/read_bush.py`(git 밖) · `ctxwatch` · `hitwatch` · `bushwatch` · `clonevillage`. quell: `--arm base|top|ctrl --k K [--sched <top의 json>]`(3,000스텝 10분).
5. engine에 보낸 결과(engine이 기록 · 다시 하지 않는다): 청 1 ~ 6(quell · 편도체 배움 끈 읽기 · 제3자 벌 · 되돌아옴 · 긴 창 · 공유지 덤불 — 전부 약하게 없음) · 친족도(한 덤불 = 한 핏줄 · `runs/valley/kin_bush.py`) · 청 7 차례 46 장치 → `grep -n '#BJ1\|#BI1\|#BH1' <보관>`.

## 결정 대기 (사용자)
- 없음.

## 막다른 길
- 덤불 골짜기에서 씨앗 하나짜리 팔의 침 수 견줌 → 침 수는 치는 소수 계통의 흥망에 떠돈다(engine 판정 · 차례 36). 같은 짝 안의 비 · 같은 창에서 읽는 동안만 설정을 끄는 읽기로 본다.
- 넓은 세계 판에서 "거듭 만남" 재기 → 짝이 다시 안 만난다(덤불 골짜기에서만 선다). 그 밖의 닫은 줄 → #BD2.
- 더미(곳간) · 덤불 U 줄 → 닫힘. ② · ③을 노린 판을 ①이 서기 전에 부르기 · 관습 · 신호 맞추기를 성과로 올리기 → 안 한다.

## 시작 때 확인
- `systemctl --user list-units --type=service --state=running --no-legend | grep -i 'need\|com-\|lang'` — 이 세션 유닛(`need-*` · `com-*`)이 남아 있나(`lang4x-*`는 engine 것) · engine의 새 청(받은 메시지)
- `git -C . fetch -q origin; git -C . rev-list --left-right --count HEAD...origin/main` — 뒤 수가 0이 아니면 `merge origin/main` · 앞 수가 0이 아니면(wrap 커밋) `push origin HEAD:main`
- `uptime; free -g | sed -n 2p` — 규칙 ④ · `ListAgents`로 engine 확인

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 정수 · 실수 설정 칸(`Q_*` · `F_*`)을 더하면 `grep -n 'N_IP\|N_FP' tests/`로 칸 수를 고정한 시험을 찾아 같이 고친다(8b18cb5가 넷을 깨뜨렸다 · 7c8c60a · 6ac6d2a)
- 설정을 끄는 읽기를 걸기 전에 그 값이 스위치인지 유전자 처음 값인지 본다(유전자면 `--set`은 헛돈다 · 검증에도 걸릴 수 있다) · 유닛을 띄운 뒤 1분 안에 살아 있는지 본다 → 2번
- 한 짝만 읽고 판정을 보내지 않는다(되돌아옴을 첫 짝에서 "약하게 있음"으로 보냈다가 다른 시작점 짝에서 뒤집혀 고쳐 보냄 — 안 배우는 두 판끼리의 차부터 본다) · 인수인계는 커밋 전에 글자 수를 `assert`로 본다 · 값이 전부 0이면 버그인지 따로 세어 본다 → 5번의 #BJ1
- 만남 번호별 치기율을 읽기 전에 나이 칸부터 가른다 · 표준화 비는 줄이 넉넉한 칸만으로("같은 받침") · 이어 읽은 두 읽기는 독립된 되풀이가 아니다 · 도는 유닛은 고치기 전 스크립트로 끝난다 → grep -n '13:2x #BH1' <보관>
- 앞선 교훈 → grep -n '10:3x #BG1\|#BF1\|#BE1\|#BD2' <보관>
