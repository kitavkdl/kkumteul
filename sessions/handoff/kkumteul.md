# 꿈틀 인수인계
마지막 갱신: 2026-11-29 01:2x ET · 밤(사용자 00:58 "이제 잘 테니 쭉 진행해 줘") — **develop 4바퀴: P09 읽기(미통과)·C6 독립 검토(opus, 지적 13 — 반영 12·기각 1)까지 끝. 검토 반영으로 P38을 다시 재는 유닛 `c6-info`를 띄움(01:18 ET). 남은 것은 그 결과 읽기 → C7 한 장 요약.** 관습 갈래는 K-7만 도는 중(끝 02:35 ET쯤)·끝난 아홉의 탐침은 유닛 `conv-probe`. 버튼 연장 `button-ext`는 아침. 맥락 한도로 교대.
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율을 만드는가 ② 철학이 나오는가 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 이 가지에 커밋하면 `git push` 뒤 `git push origin HEAD:main`, 원래 폴더(main)는 `git merge --ff-only origin/main`.** 메인 세션 모델은 Fable·높음. 사용자 11/26 16:26 "싹다 진행해 쭉" — 묻지 말고 끝까지, 서버 메모리·CPU 안 터지게. 11/27 00:41: 규범 체인과 짧은 측정은 같이 돌려도 됨.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 00:58) "[끼어든 말] 그리고 이제 잘테니깐 쭉 진행해줘 그냥" → 진행 중(결정이 필요한 것만 "결정 대기"에 모으고 나머지는 끝까지, 규칙 A는 기다림)
- (11/28 23:47) "지금 잘 작업하고 있어? /develop 창의성 << 이거 새롭게 개편했는데 바뀐 매뉴얼로 한번 돌려봐봐. 목적은 원래 알던대로." → 진행 중(0a — C6까지 끝, P38 다시 재기 읽기 → C7 남음)
- (11/28 18:52) "좀더 빨리 진행할 수 있는 방법은 없음? 그리고 /develop 창의성도 돌려줘." → 처리됨(develop 3바퀴 끝 — 한 장 요약을 20:1x ET 마지막 메시지로 보냄, 기록 `sessions/develop/kkumteul-communication.md` 끝)
- (11/28 18:23) "그리고 앞으로도 꿈틀 레포는 fable 높음으로 둔다. 기록해줘." → 처리됨(메모리). **메인 세션은 Fable·높음** — 교대·밤샘 체인으로 다음 세션을 띄울 때 모델·노력도를 명시한다. 상주 세션(insight·idea-lens·research) 값은 11/06 그대로(11/28 18:28 "메인만 Fable" 확정)
- (11/26 16:26) "ㅇㅋ 싹다 진행해 쭉." → 진행 중(1번)
0a. **develop 4바퀴 — 창의성 모드, 개편된 매뉴얼(사용자 11/28 23:47) → C6까지 끝. 새 세션은 P38 다시 재기 결과 읽기 → C7 한 장 요약.** 매뉴얼은 develop 스킬 폴더의 `creative.md` C7만 다시 읽으면 된다. 기록은 `sessions/develop/kkumteul-communication.md` 끝의 두 절 "C6. 독립 검토 … 지적 13과 처리" · "P38 다시 재기(C6 반영)"(기준·예측·연기 시험 값), 그 위 "C5 결과" 절 셋(오프라인 셋 · P38 · P09).
   - **① P38 다시 재기 읽기**: 유닛 `c6-info`(11/29 01:18 ET 시작, 팔 넷 × 약 15~25분, 동시 2개 → 끝 02:00~02:20 ET쯤). 원자료 `runs/info-value/info2-{go05,go05-r32,go05-r48,go0}.{json,out}`, 진행 `runs/info-value/chain2.log`(마지막 줄 `끝`), 끝난 팔은 `.done`. 읽는 법: `grep -v 주의 runs/info-value/info2-go05-r32.out | grep 'intake_rate_f_g\|fsurv\|growth_g._vs4\|intake_rate_g4_vs0'`, 요약 평균은 json `summary`의 `turn_abs_when_armed`·`turn_abs_fired`·`founder_surv`·`fired_frac`. **관문 = `intake_rate_f_g*_vs4`(가기만 하는 쪽 대비 처음 개체 섭취) ≥ 2%이고 > 2 sd** — 가) 팔 `go05` 나) 팔 `r32`가 결정 질문의 갈림 다) 팔 `go0`의 회전 절약 몫(서술). 기록에 "P38 다시 재기 결과" 절(예측 대조), status 관찰 한 줄(지금은 "다시 재는 중"이라고 해석 칸에 적혀 있다 — 고칠 것).
   - **② C7 한 장 요약을 사용자에게**(쉬운 말, 목표 셋의 전 → 후, 결정 질문). 켠 엔진 방안이 없어 따로 둔 씨앗 7900~7905는 "안 엶", 지표 해킹 공격·소거 실험은 "건너뜀(측정 도구뿐)". 서브에이전트 토큰: 발산·수렴 39.8만 + 심사 11.7만 + 독립 검토 12.6만. 기록 파일에 "사용자가 채택·반려한 방안 수: 대기" 한 줄.
   - **요약에 넣을 결과(한 줄씩, 숫자는 기록·status)**: P41 증류 — 지난 감각이 행동에 쓰임(+0.0385), 5~20스텝의 짧은 재귀 상태까지("기억에 기댄 전략"은 말 못 함) · P47 속 읽기 — +0.0044, 값이라 부를 크기 아님 · P20 도덕 배터리 — 공격 시도는 이웃이 보이면 줄어듦(반사), 혈연·배고픔은 0과 못 가름, **건넴은 출력 포화라 못 읽음·뒤섞은 배선 대조는 못 씀**(C6) · P38 첫 판정 — 자리 미통과 +3.2%, 먹이 통과 +10.2%(단 움직이게 한 몫이 섞임 → 다시 재기) · P09 — +1.4% ± 4.2% **"못 가름"(알릴 값이 없다는 뜻 아님 — 검정력 부족)** · 맛 계통 대조 — 맛 칸이 R² 0.0256 보탬.
   - **결정 질문(모아 둔 것)**: ㄱ) "지금 있는 먹이의 위치" 감각으로 진화 갈래를 설계할지 — **다시 재기 나)의 결과에 따라 "근거 있음 / 거리 48부터 / 신탁일 때만"으로 올린다** ㄴ) 목표 셋을 선행 능력 사다리 하나로 다시 쓸지(P43 앞 절반) ㄷ) P47을 접을지 ㄹ) 도덕 배터리·P09를 고친 꼴(활성화 전 값·사건 기준 지표)로 다시 잴지 — 작아서 묻지 않고 해도 되는 범위지만 우선순위는 여쭘.
   - **분석 명령에는 반드시 `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`**. 시제품은 1스레드·메모리 상한 2G. `c6-info`가 도는 동안 작업 폴더의 `kkumteul/`·`info_value.py`를 고치지 않는다(코드 사본이 아니라 작업 폴더를 바로 쓴다).
0c. **P37 쾌락 버튼(목표 ②) — 둘째 계단 100만 판정 끝("가를 수 없음" 둘), 연장 도는 중 → 끝나면 판정.** 기록은 develop 기록의 "P37 둘째 계단 결과" · "P37 둘째 계단 연장"(기준·예측, 실행 전에 적음) 절.
   - **유닛 `button-ext`(11/29 01:00 ET 시작, 코드 사본 `runs/code-16d1eae`, 스크립트 `runs/button-ext.sh`, 갈래 `runs/button-ext/{B,C}-{a,b}/`, 진행 `runs/button-ext/progress.txt`·갈래별 `progress.jsonl`)**: 100만 끝 체크포인트에서 200만 스텝 더(합 300만), 1스레드 × 동시 2개, a 짝 → b 짝(b 짝 폴더는 a 짝이 끝난 뒤 복사로 만들어진다 — 복사 도중 죽어 `checkpoints/`가 비면 그 갈래 폴더를 지우고 다시 띄울 것, 안 그러면 처음부터 돈다). 어림: 짝마다 3.5~4시간 → **끝 08:30~09:00 ET쯤**. 끊기면 같은 명령으로 이어 돈다: `memcap --bg button-ext --log <레포>/runs/button-ext.log --max 2G -- env -C <레포>/runs/code-16d1eae ROOT=<레포> CODE=<레포>/runs/code-16d1eae bash <레포>/runs/button-ext.sh`.
   - **끝나면(300만 끝 체크포인트 `ckpt_000092611957.npz`에 한 번만 — 중간 체크포인트로 판정하지 않는다)**: 만들어 둔 `runs/button-ext-judge.sh`(`runs/button-judge.sh`에서 폴더·체크포인트 이름만 바꿈, 쓰는 법은 `ROOT=<레포> CODE=<레포>/runs/code-16d1eae bash … B-a C-a` 꼴)로 갈래마다 탐침 둘(1스레드·상한 2G·동시 2개, 갈래당 약 7분) → `PYTHONPATH=. python wayfinder/stage2-4/branch_judge.py button runs/button-ext --json runs/button-ext/judge.json` → 기록에 "연장 결과" 절(예측 대조, "결과를 보고 정한 연장"임을 밝힘), status, 작업 목록.
   - 100만 값: Δ a 짝 −0.091 ± 0.057 · b 짝 −0.031 ± 0.046. 갈래 안 속력 안÷밖 `B-a` 0.787 → 0.868 · `B-b` 0.772 → 0.825(대조 0.99~1.01).
0d. **P20 관습 첫 계단(목표 ①) — 갈래 열 도는 중 → 끝나면 판정.** 설계·판정 기준·예측은 `sessions/develop/kkumteul-communication.md` 끝 절 "P20 관습 첫 계단"(실행 전 커밋 `5e7c3b6`), 도구 `wayfinder/stage2-4/convention.py`(`evolve`·`probe`, 시험 `tests/test_convention.py` 9개).
   - 장치·바탕값 본문은 develop 기록 "P20 관습 첫 계단" 절과 보관 파일 "2026-11-29 00:3x" 절(c = 0.0012, 바탕 A 0.543).
   - **유닛 `convention`(11/28 21:23 ET 시작, 코드 사본 `runs/code-5e7c3b6`, 실행 스크립트 `runs/convention.sh`, 진행 `runs/convention/progress.txt`, 갈래 `runs/convention/{K-0..K-7,F-0,F-1}/`의 `progress.jsonl`(1만 스텝마다 A·p·낸 양))**. 1스레드 × 동시 3개, 각 50만 스텝(연기 시험 스텝당 8ms → 갈래 하나 약 67분 × 열 ÷ 3 → 어림 약 4~5시간). 끊기면 같은 명령으로 이어 돈다(이어 돌린 배열 80개가 끊지 않은 것과 같음을 확인): `memcap --bg convention --log <레포>/runs/convention.log --max 2G -- env -C <레포>/runs/code-5e7c3b6 ROOT=<레포> CODE=<레포>/runs/code-5e7c3b6 COST=0.0012 STEPS=500000 bash <레포>/runs/convention.sh`.
   - **(11/29 01:1x ET) 아홉 끝남, `K-7`만 도는 중(00:49 시작 → 끝 02:35 ET쯤).** 판정 다)의 탐침은 유닛 `conv-probe`로 끝난 아홉에 띄움(스크립트 `runs/convention-probe.sh`, 로그 `runs/convention-probe.log`, 출력 `runs/convention/probe-<갈래>.json`, 갈래당 약 5분). **`K-7`이 `done`이면 같은 스크립트를 `K-7` 하나로 한 번 더**: `memcap --bg conv-probe --log <레포>/runs/convention-probe.log --max 2G -- env -C <레포>/runs/code-5e7c3b6 ROOT=<레포> CODE=<레포>/runs/code-5e7c3b6 bash <레포>/runs/convention-probe.sh K-7` → 그 뒤 아래 판정 도구.
   - **가·나·연장 규칙 셈은 도구로**: `PYTHONPATH=. python wayfinder/stage2-4/branch_judge.py convention runs/convention --json runs/convention/judge.json`(도는 중에도 읽기 전용으로 돌려 볼 수 있음, 탐침 json이 있으면 다)의 길도 같이 찍음).
   - 결과는 develop 기록에 "P20 결과" 절, status 관찰·해석, 작업 목록.
1. **규범 두 판 — 지금 구조 판은 공식 관문에서 닫힘(11/28 19:58 ET, 종료 코드 4 "도구 깨짐"), 체인(유닛 `norm-two`, 사본 `runs/code-74ef54e`, 로그 `runs/norm-two.log`)은 나머지 일곱 칸(`REST`) → 매-비둘기 판으로 저절로 넘어간다.** 판정·읽기는 `wayfinder/stage2-4/results.md` 끝 세 절과 `docs/status.md`에 적음(`a95a492`).
   - **α′가 "작동"이어도 β가 검출 한계 아래라 진화 갈래를 열 근거는 없다**(결과 문서에 적음). 띄우지 않는다.
   - **매-비둘기 판**: 같은 사본이라 α는 같은 까닭으로 "도구 깨짐"이 날 것(추정). 읽을 때 같은 씨앗의 `inert_sym` 칸을 `--set fight_extra=0.08 --set fight_rule=hawk`와 함께 따로 재어 짝으로(`runs/norm-confirm.sh`를 본떠 — 코드 사본 `runs/code-88a91fe`, 1스레드 × 동시 3개, 메모리 상한 2G). 관문 −1부터 다시 재므로 판정 0은 몇 시간 뒤.
   - **`memcap --bg`에는 변수를 `--` 뒤 `env -C <사본> ROOT=… CODE=… bash <스크립트>`로**(앞에 두면 유닛에 안 넘어가 즉시 실패). 새 코드 사본은 첫 프로세스가 numba 컴파일에 4~5분·메모리 1.3GB를 쓴다(그 뒤는 0.47GB).
   - 옮긴 줄 셋(관문 수치 찾을 곳 · 두 판 견주기 도구와 남은 걱정 · 연기 시험 값 찾을 곳): 보관 파일 "2026-11-29 00:5x" 절.
   - **아티팩트 "꿈틀 여정"**: 버전 11(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H), 올린 원본 사본은 원래 폴더 `runs/journey-artifact-v11.html`(git에 없음). 남은 것(작음): `noise` 칸 대조 한 문장(9장 `<span id="rest-cells">`)과 P37 결과를 10장에 — 다른 세션에서 올리려면 Artifact read 뒤 사본 약 1,680줄을 끝까지 Read해야 해서(맥락 약 5만 5천) 0c 판정이 나온 뒤 한 번에.
4. **develop 실측** — 4 쌍둥이·눈금자 **측정 끝**(`sessions/develop/kkumteul-communication.md` "실측 4 결과"): 쌍둥이 중립 sd 0.071 > 옛 0.041 → 기본값 안 바꿈. 눈금자 섭취 1%당 r ≈ 0.033. 다음은 5단계(설정만 격자) — 규범 체인 뒤.
4b. **시험 돌리는 법**: `NUMBA_NUM_THREADS=2 <메모리 상한 도구> --max 2G -E NUMBA_NUM_THREADS -- env -C <작업 폴더> nice <레포>/.venv/bin/python -m pytest -q -p no:cacheprovider tests/`(약 4분, 785개).
5b. 주의: 코드 사본 `runs/code-faf9852`의 `soc_chain.sh`는 옛 판(같은 기록 폴더로 DRY하면 로그를 자름).
6. 이전 계획(11/09 이전): 11/06 판 "다음 할 일" → `grep -n '2026-11-09 대청소' sessions/handoff/archive/kkumteul-history.md`.
7. 11/06 판 "먼저 할 것"(다시 보기 새 파일 올리기, `runs/replay-two.html` 14MB) — 상태 미확인.

## 결정 대기 (사용자)
- **(develop 4바퀴 C7 요약에서 물을 것 — 0a에 모음)** "지금 있는 먹이 위치" 정보로 진화 갈래를 설계할지 · 목표 셋을 선행 능력 사다리로 다시 쓸지. 요약을 보내기 전에는 묻지 않는다.
- **다음 순서(묻지 않고 진행)**: P38 다시 재기 읽기 → C7 요약 → 0d 관습 판정(열 다 `done` 뒤) → 매-비둘기 판 읽기 → 버튼 연장 판정(아침) → 여정 아티팩트에 P37·P20·`noise` 한 번에.
- **다음 체인부터 칸을 동시에 3~4개씩 돌릴지**("한 번에 하나" 규칙을 바꾸는 일). 고르면 약 3.5배 빨라지고(실측), 서버 부하 평균이 4~5 → 8~9로 오른다. 메모리 약 2GB. 짧은 측정(이번 확인 측정)은 이미 동시 3개로 돌렸다(11/27 "같이 돌려도 됨" 범위). 지금 도는 체인은 건드리지 않았다.
- 매-비둘기 판을 지금 구조 판과 **나란히** 띄울지(지금은 차례로). 나란히면 메모리 약 0.5GB 더. 차례 그대로가 기본.
- 상주 세션(announcement·insight·research)을 tmux로 띄울지, 세션 안 예약 작업을 둘지(앱 백그라운드 세션 8시간 자동 정리)
- (알림, 막지 않음) 매-비둘기 판은 "맞은 쪽이 매면 둘 다 손실" 정의로 진행(같은 스텝 맞공격은 0.5%만 걸림).
- (알림, 11/29 2축 검토가 짚음) 이 레포 커밋의 작성자 메일이 개인 메일로 찍혀 있다(git 설정 — 옛 커밋 전부 같음, 공개 레포). 가릴지(GitHub noreply 주소로 바꾸기)는 사용자 결정. 기록을 고쳐 쓰는 일은 하지 않았다.
- (디스크) 끝난 갈래 중간 체크포인트 약 19G — 11/26 안 지우기로 하심. 빠듯하면 다시 여쭘.

## 막다른 길
- 고정 갈래 겨루기 "양쪽 전멸"을 볼드윈 증거로 → 마당 독 순서 측정 버그(`53f1000`).
- 가르침 곁 머무름을 새끼 속도 상한으로 → +0.03 남짓. 따름 반응(F1)으로 해결.
- world4 `saweat`가 신호 자리를 차지한다 → 막아도 가를 수 없음.
- 매-비둘기를 "같은 스텝 맞공격 추가 손실"로 → 공격의 0.5%라 거의 안 걸림(`a915ea9`).
- 방언을 world4에서 찾기 → 배움 0이라 문화적 방언이 생길 길 없음.
- 가르침 끼니 비용 판 순이득을 가르침 효과로 → `costonly`도 같은 크기(`0071eae`).
- 쌍둥이 겨루기를 막기 겨루기 기본값으로 → 중립 sd가 오히려 큼(0.071 대 0.041).
- 규범 판정 0에서 `base`·`inert`를 손 집행자 칸의 대조로 → 구성·표시 규칙이 달라 억지 효과를 가림. 같은 φ·마당·씨앗의 `inert_sym` 짝으로(`88a91fe`).
- "먹는 자 없이 먹이가 사라짐"을 기적으로 → 이 세계에선 자연 과정(무작위로 남·남이 먹음)이 같은 감각을 만든다. 흉내 못 내는 법칙은 개체의 에너지 보존뿐.
- 프로세스당 스레드를 늘려 빠르게 → 1·2스레드가 같고 4스레드도 1.2배뿐(11/28 실측). 동시에 여러 개가 답.
- 쾌락 버튼을 "학습 켠/끈 갈래"로 견주기 → 보상 학습이 켜진 세계(world4·main)는 학습률이 0으로 진화했고, 학습률이 남은 계통은 그 장치가 꺼진 세계다. 억지로 켜면 무리가 30% 준다(가소성 유전자가 떠돌아 있음).

## 시작 때 확인
- `systemctl --user is-active button-ext; cat runs/button-ext/progress.txt; tail -n 1 runs/button-ext/*/progress.jsonl | cut -c1-60` — 버튼 연장(0c). 넷 다 `done`이면 판정
- `systemctl --user is-active convention; cat runs/convention/progress.txt; ls runs/convention/*/done` — 관습 갈래 열(0d). 열 다 `done`이면 판정
- `systemctl --user is-active norm-two; tail -4 runs/norm-two.log; ls runs/norm-exp-t50-i0.035/gate*.json` — 규범 체인이 도는지, 판정 0 뒤 관문이 났는지(레포 원래 폴더 기준, inactive면 `uptime -s`)
- `systemctl --user is-active c6-info; cat runs/info-value/chain2.log; ls runs/info-value/*.done` — P38 다시 재기(0a). `끝`이면 읽기
- `systemctl --user is-active conv-probe; cat runs/convention-probe.log` — 관습 탐침(0d)
- `git -C <레포>/.claude/worktrees/night-2026-11-26 log --oneline -3` — 이 파일 뒤 새 커밋
- `free -m | sed -n 2p; df -h ~ | tail -1` — 메모리·디스크
- 끝난 것: 0b. **develop 3바퀴(창의성) — 끝(11/28 20:1x ET).** 남은 것은 P37·P20 결과를 여정 아티팩트 10장에 넣기(0d 판정 뒤 한 번에)
- 끝난 것: 2. **사회 학습 — 끝.** 판정 나 다섯 갈래 모두 지지 · 3. **가르침 — 끝(접음).** `0071eae`
- 끝난 것: 1a. **거주민 몫 읽기(목표 ①) — 끝(11/28 21:2x ET).** 본문은 보관 파일 "2026-11-29 00:0x" 절

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 공개 레포 문서에 경로·다른 프로젝트 이야기를 적을 때 → grep -n '공개 레포 문서' sessions/handoff/archive/kkumteul-history.md
- 설계에 목표 비율·"몇 %"를 적을 때 → grep -n '목표 비율\|미루지 않는다' sessions/handoff/archive/kkumteul-history.md
- 장부 시험·측정 코드를 쓸 때 → grep -n '장부 시험\|뻔히 지는\|물질 수지' sessions/handoff/archive/kkumteul-history.md
- 협동·신호·감각 장치를 겨룰 때 → grep -n '협동이 필요\|입력을 0으로\|섞인 겨루기' sessions/handoff/archive/kkumteul-history.md
- 겨루기가 "양쪽 전멸"로 깨질 때 → grep -n '고정 갈래 다시 재기' wayfinder/stage2-4/results.md
- 오래 도는 실험을 시작할 때(코드 사본, memcap `--bg`) → grep -n 'runs/code-\|메모리 디스크\|승인 창이 뜰 수' sessions/handoff/archive/kkumteul-history.md
- 오래 도는 체인을 띄운 뒤·뒤 판 시각을 어림할 때 → grep -n '12.5일' sessions/handoff/archive/kkumteul-history.md
- 걸릴 시간을 사용자에게 말할 때 → grep -n '시간 어림' sessions/handoff/archive/kkumteul-history.md
- 목표·방안을 적을 때 → grep -n '수단을 목표' sessions/handoff/archive/kkumteul-history.md
- 세션을 열었는데 체인이 inactive일 때 → grep -n '재부팅부터' sessions/handoff/archive/kkumteul-history.md
- 판정 도구가 json을 stdout 리다이렉트로 받을 때 → grep -n 'stderr로' sessions/handoff/archive/kkumteul-history.md
- 새 상호작용 장치를 넣을 때·설계 때 어림한 효과 크기 → grep -n '사건 빈도\|3배 빗나' sessions/handoff/archive/kkumteul-history.md
- 마당 판정에서 "대조 칸도 같은 양"이면 → grep -n '대조 칸도 같은 양' sessions/handoff/archive/kkumteul-history.md
- 유전체 함수인 값을 유전체 거리로 통제하면 거꾸로 치우친다 → `dialect_map.py` 주석
- 체크포인트를 씨앗만 바꿔 읽는 탐침을 새로 쓸 때(먹이 자리가 옮겨진다) → grep -n '씨앗 바꿔 읽기 진단' sessions/develop/kkumteul-communication.md
- 메모리·CLAUDE.md로 올린 것: 최종 목표 셋(CLAUDE.md·메모리 `kkumteul-three-final-goals`), numba prange·rng 용도 번호·에너지 장부·커밋하면 push(CLAUDE.md), `kkumteul-session-model-and-tools`·`phone-notify-script`·`background-sessions-work-on-a-branch`(메모리)
