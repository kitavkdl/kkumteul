# 꿈틀 인수인계
마지막 갱신: 2026-11-29 00:4x ET · 밤 — **develop 4바퀴 C5: 증류·속 읽기·도덕 배터리 json은 나옴(아직 안 읽음), P38·P09 손셈 관문은 2축 검토가 잡은 버그(자는 개체가 걸음)를 고쳐 00:46 ET에 유닛 `c5-a`·`c5-b`로 다시 띄움. 맥락 한도로 교대 — 새 세션은 결과 json 여섯을 읽어 예측과 대조하는 것부터.** 버튼 진화 갈래 넷은 모두 끝남(`done` 확인함, 00:46 ET) → 0c의 b 짝 탐침·판정이 남음, 관습 갈래는 K-4·K-5·K-6 도는 중·K-7 남음.
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율을 만드는가 ② 철학이 나오는가 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 이 가지에 커밋하면 `git push` 뒤 `git push origin HEAD:main`, 원래 폴더(main)는 `git merge --ff-only origin/main`.** 메인 세션 모델은 Fable·높음. 사용자 11/26 16:26 "싹다 진행해 쭉" — 묻지 말고 끝까지, 서버 메모리·CPU 안 터지게. 11/27 00:41: 규범 체인과 짧은 측정은 같이 돌려도 됨.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/28 23:47) "지금 잘 작업하고 있어? /develop 창의성 << 이거 새롭게 개편했는데 바뀐 매뉴얼로 한번 돌려봐봐. 목적은 원래 알던대로." → 진행 중(0a — C4까지 끝, C5 본 측정이 유닛 `c5-a`·`c5-b`로 도는 중, 결과 읽기 → C6 → C7 남음)
- (11/28 18:52) "좀더 빨리 진행할 수 있는 방법은 없음? 그리고 /develop 창의성도 돌려줘." → 처리됨(develop 3바퀴 끝 — 한 장 요약을 20:1x ET 마지막 메시지로 보냄, 기록 `sessions/develop/kkumteul-communication.md` 끝)
- (11/28 18:23) "그리고 앞으로도 꿈틀 레포는 fable 높음으로 둔다. 기록해줘." → 처리됨(메모리). **메인 세션은 Fable·높음** — 교대·밤샘 체인으로 다음 세션을 띄울 때 모델·노력도를 명시한다. 상주 세션(insight·idea-lens·research) 값은 11/06 그대로(11/28 18:28 "메인만 Fable" 확정)
- (11/26 16:26) "ㅇㅋ 싹다 진행해 쭉." → 진행 중(1번)
0a. **develop 4바퀴 — 창의성 모드, 개편된 매뉴얼(사용자 11/28 23:47) → C1~C4 끝, C5 본 측정 도는 중(도구 셋: `policy_trace.py`·`moral_battery.py`·`info_value.py`), 새 세션은 결과 읽기부터.** develop 스킬을 창의성 인수로 부르면 그 폴더의 `creative.md` C5~C7이 나온다(다시 읽을 것은 C5 끝 "지표 해킹 공격"·C6·C7뿐). 기록은 `sessions/develop/kkumteul-communication.md` 끝 두 절 **"C5. 실측 — 도구 둘과 연기 시험까지"**·**"C5 이어서 — 씨앗 바꿔 읽기 진단, P38·P09 설계와 판정 기준"**(관문을 바꾼 까닭 · 연기 시험 값 · 예측 · 명령 · 남은 순서)와 그 위 "C4 판정 기준". **남긴 7**: P38 정보의 값 상한 지도 · P41 정책 증류 잔차 · P09 알릴 까닭 만들기 · P47 읽히는 마음 · P20 도덕 배터리 · P30 이주 통로 · P43 자기 신호 메아리.
   - **지금 도는 것(00:46 ET 다시 시작, 1스레드 × 2, 상한 2G)**: 유닛 `c5-a` = (끝남: 증류 · 속 읽기 · 도덕 배터리 `runs/policy-trace/{distill,readmind,battery}-w4.{json,out}`) → P38 `--go 0` 팔(`runs/info-value/info-nosense-go0.{json,out}`). 유닛 `c5-b` = P38 주 팔(`info-nosense-go05`) → P09(`call-nosense-go05`). 진행 `runs/info-value/chain-{a,b}.log`. 끊기면 `memcap --bg c5-a --log <레포>/runs/info-value/chain-a.log --max 2G -- env -C <작업 폴더> ROOT=<레포> CODE=<작업 폴더> bash <레포>/runs/info-value/chain.sh a`(b도 같은 꼴 — 이미 있는 json은 건너뜀). 어림: P38·P09 한 팔에 15~25분(판마다 시작 시점을 3,000스텝씩 늦춰 앞 돌리기가 김, 서버 부하 30).
   - **다음 한 걸음(차례로)**: ① json 여섯을 읽어 예측과 대조(P41은 `gate.ok`부터, P38·P09는 `summary`의 `intake_rate_g*_vs0`·`_vs3`·`growth_*`와 `fired_frac`) → develop 기록에 "C5 결과" 절, status 관찰·해석 ② 맛 계통 `runs/t-inh-a/checkpoints/ckpt_000002600000.npz` 기록 세 판 + `distill --hide <taste_cols>`(서술) ③ 지표 해킹 공격은 건너뜀(켠 엔진 방안 없음) → C6 독립 검토(opus) → C7 한 장 요약을 사용자에게. 판정 기준·예측·명령은 develop 기록 끝 절 "C5 이어서 — 씨앗 바꿔 읽기 진단, P38·P09 설계와 판정 기준".
   - **이번 세션이 알게 된 것**: 탐침이 체크포인트를 `seed=`만 바꿔 읽으면 먹이 자리 16곳이 통째로 옮겨진다(`patch_center`가 씨앗으로 정해짐). 진단 결과 교란은 약하고 약 1,000스텝이면 사라지며 끼니율·머릿수는 그대로 — 같은 씨앗끼리의 짝 비교는 유효(develop 기록 같은 절, 원자료 `runs/seed-shift/diag.json`). 새 도구는 저장된 씨앗 그대로 이어 돌린다. status에는 아직 안 적음(C5 결과와 같이).
   - **첫 본 측정(P38·P09)은 버렸다**: 자는 개체에도 손 규칙이 걸려 자면서 걸었다(2축 검토 지적, 고침). 틀린 출력은 `runs/info-value/sleepbug/`(주 팔 첫 두 판의 끼니율·머릿수만 봄). 읽을 때 확인 둘: P09의 듣는 쪽·못 듣는 짝 `fired_frac`이 비슷한가 · 속 읽기의 건넴 사건이 모자라 `note`가 붙지 않았나(develop 기록 끝 줄).
   - **분석 명령에는 반드시 `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1`** — 안 붙이면 numpy가 스레드 12개로 헛돌아 9초짜리가 6분 넘게 안 끝난다(서버 부하 때문, 11/29 실측).
   - 연기 시험에서 이미 본 값(판정 아님)은 develop 기록 C5 절과 보관 파일 "2026-11-29 00:2x" 절.
   - 발산·심사는 다시 띄우지 않는다. 따로 둔 탐침 씨앗 7900~7905는 C7에서만. 시제품은 1스레드·메모리 상한 2G·동시 2개까지. **결정 질문으로 모아 둔 것(C7 요약에)**: "목표 셋을 선행 능력 사다리 하나로 다시 쓸지"(P43 앞 절반 — 연결 안 함). 서브에이전트 토큰: 발산·수렴 39.8만 + 심사 11.7만.
0c. **P37 쾌락 버튼(목표 ②) — 시제품 끝, 둘째 계단(진화 갈래) 도는 중 → 다음 세션이 맨 먼저 읽는다.** 기록은 `sessions/develop/kkumteul-communication.md` 끝 세 절("P37 설계" · "P37 결과" · "P37 둘째 계단"), status 관찰·해석 한 줄씩.
   - **둘째 계단(실행 전 설계·예측 `5f681f2`, 스크립트 `16d1eae`)**: world4 8,961만에서 버튼 갈래 `B-a`·`B-b`(씨앗 8100·8101, 체크무늬 50%에 끼니 신호만 심음)와 대조 `C-a`·`C-b`를 각 100만 스텝. **유닛 `button-evo`(21:00 ET 시작, 코드 사본 `runs/code-16d1eae`, 실행 스크립트 `runs/button-evo.sh`, 진행 `runs/button-evo/progress.txt`, 갈래 `runs/button-evo/{B,C}-{a,b}/`, 갈래별 1만 스텝마다 한 줄 `progress.jsonl`)**. 1스레드 × 동시 2개, a 짝 → b 짝. 어림: 100만 스텝에 약 1.8시간 × 두 차례 → **11/29 00:40 ET쯤 끝**(연기 시험 2,000스텝 14초에서 어림, 체인과 같이 돌아 더 걸릴 수 있음). 끊기면 같은 명령으로 다시 띄우면 이어 돈다(이어 돌린 상태 해시가 끊지 않은 것과 같음을 확인): `memcap --bg button-evo --log <레포>/runs/button-evo.log --max 2G -- env -C <레포>/runs/code-16d1eae ROOT=<레포> CODE=<레포>/runs/code-16d1eae bash <레포>/runs/button-evo.sh`.
   - **지금 도는 실행의 `progress.txt` "종료 코드"는 믿지 않는다**(늘 0으로 찍히는 버그 — 21:03 ET에 스크립트는 고쳤으나 돌고 있는 것은 옛 판). 갈래가 끝났는지는 `runs/button-evo/<갈래>/done`과 `progress.jsonl` 끝 줄의 `rel`(100만)로 본다. 메모리는 프로세스당 0.36GB(유닛 합 0.6GB, 상한 2G).
   - **판정 셈은 도구로(결과 전에 커밋 `bad7a12`, 기준 원문은 develop 기록의 설계 절 — 옛 인수인계 줄은 보관 파일 "2026-11-28 23:5x" 절)**: 탐침 json 넷(+기적 json 넷)을 만든 뒤 `PYTHONPATH=. python wayfinder/stage2-4/branch_judge.py button runs/button-evo --json runs/button-evo/judge.json` → 가·나·다가 한 번에 나온다(시험 `tests/test_branch_judge.py` 7개). 가)의 "둘 다 양이면 늘었다"는 "줄었다"와 같은 잣대(두 짝 모두 2 sd 초과)로 읽음 — 도구 머리말에 적음.
   - **a 짝 결과(22:5x ET)**: 끌림 Δ −0.091 ± 0.057(6/6 음, 1.6 sd — 문턱 미달) → 가)는 b 짝과 무관하게 "가를 수 없음", 나)도 a 짝만으로 "가를 수 없음" 쪽(수·궤적 본문은 보관 파일 "2026-11-29 00:2x" 절). **b 짝이 끝나면**: `memcap --max 2G -- env ROOT=<레포> CODE=<레포>/runs/code-16d1eae bash <레포>/runs/button-judge.sh B-b`와 같은 명령의 `C-b`를 동시에(각 약 7분) → `branch_judge.py button` → 결과 절.
   - 결과는 develop 기록에 "P37 둘째 계단 결과" 절로, status 관찰·해석과 작업 목록도 같이.
0d. **P20 관습 첫 계단(목표 ①) — 갈래 열 도는 중 → 끝나면 판정.** 설계·판정 기준·예측은 `sessions/develop/kkumteul-communication.md` 끝 절 "P20 관습 첫 계단"(실행 전 커밋 `5e7c3b6`), 도구 `wayfinder/stage2-4/convention.py`(`evolve`·`probe`, 시험 `tests/test_convention.py` 9개).
   - 장치·바탕값 본문은 develop 기록 "P20 관습 첫 계단" 절과 보관 파일 "2026-11-29 00:3x" 절(c = 0.0012, 바탕 A 0.543).
   - **유닛 `convention`(11/28 21:23 ET 시작, 코드 사본 `runs/code-5e7c3b6`, 실행 스크립트 `runs/convention.sh`, 진행 `runs/convention/progress.txt`, 갈래 `runs/convention/{K-0..K-7,F-0,F-1}/`의 `progress.jsonl`(1만 스텝마다 A·p·낸 양))**. 1스레드 × 동시 3개, 각 50만 스텝(연기 시험 스텝당 8ms → 갈래 하나 약 67분 × 열 ÷ 3 → 어림 약 4~5시간). 끊기면 같은 명령으로 이어 돈다(이어 돌린 배열 80개가 끊지 않은 것과 같음을 확인): `memcap --bg convention --log <레포>/runs/convention.log --max 2G -- env -C <레포>/runs/code-5e7c3b6 ROOT=<레포> CODE=<레포>/runs/code-5e7c3b6 COST=0.0012 STEPS=500000 bash <레포>/runs/convention.sh`.
   - **가·나·연장 규칙 셈은 도구로**: `PYTHONPATH=. python wayfinder/stage2-4/branch_judge.py convention runs/convention --json runs/convention/judge.json`(도는 중에도 읽기 전용으로 돌려 볼 수 있음, 탐침 json이 있으면 다)의 길도 같이 찍음).
   - 결과는 develop 기록에 "P20 결과" 절, status 관찰·해석, 작업 목록.
1. **규범 두 판 — 지금 구조 판은 공식 관문에서 닫힘(11/28 19:58 ET, 종료 코드 4 "도구 깨짐"), 체인(유닛 `norm-two`, 사본 `runs/code-74ef54e`, 로그 `runs/norm-two.log`)은 나머지 일곱 칸(`REST`) → 매-비둘기 판으로 저절로 넘어간다.** 판정·읽기는 `wayfinder/stage2-4/results.md` 끝 세 절과 `docs/status.md`에 적음(`a95a492`).
   - 공식 관문·대조 진단·α′ 확인 측정("작동", 문턱 7.0%에 7.1%)의 수와 읽기는 `wayfinder/stage2-4/results.md` 끝 세 절과 `docs/status.md`. **문턱·설정을 고쳐 다시 돌리지 않는다.** 옛 인수인계 본문은 보관 파일 "2026-11-28 21시" 절.
   - **α′가 "작동"이어도 β가 검출 한계 아래라 진화 갈래를 열 근거는 없다**(결과 문서에 적음). 띄우지 않는다.
   - **매-비둘기 판**: 같은 사본이라 α는 같은 까닭으로 "도구 깨짐"이 날 것(추정). 읽을 때 같은 씨앗의 `inert_sym` 칸을 `--set fight_extra=0.08 --set fight_rule=hawk`와 함께 따로 재어 짝으로(`runs/norm-confirm.sh`를 본떠 — 코드 사본 `runs/code-88a91fe`, 1스레드 × 동시 3개, 메모리 상한 2G). 관문 −1부터 다시 재므로 판정 0은 몇 시간 뒤.
   - **`memcap --bg`에는 변수를 `--` 뒤 `env -C <사본> ROOT=… CODE=… bash <스크립트>`로**(앞에 두면 유닛에 안 넘어가 즉시 실패). 새 코드 사본은 첫 프로세스가 numba 컴파일에 4~5분·메모리 1.3GB를 쓴다(그 뒤는 0.47GB).
   - 두 판 견주기 `wayfinder/stage2-4/norm_twin_compare.py`. 남은 걱정: 매-비둘기 판의 판정 0은 집행자 싸움 비용 포함이라 같은 잣대로 안 견줌, 손 집행자가 표시 없는 이웃도 침, 기울기 시작판 켜짐(문턱 위 0.0007).
   - **아티팩트 "꿈틀 여정"**: 버전 11(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H), 올린 원본 사본은 원래 폴더 `runs/journey-artifact-v11.html`(git에 없음). 남은 것(작음): `noise` 칸 대조 한 문장(9장 `<span id="rest-cells">`)과 P37 결과를 10장에 — 다른 세션에서 올리려면 Artifact read 뒤 사본 약 1,680줄을 끝까지 Read해야 해서(맥락 약 5만 5천) 0c 판정이 나온 뒤 한 번에.
4. **develop 실측** — 4 쌍둥이·눈금자 **측정 끝**(`sessions/develop/kkumteul-communication.md` "실측 4 결과"): 쌍둥이 중립 sd 0.071 > 옛 0.041 → 기본값 안 바꿈. 눈금자 섭취 1%당 r ≈ 0.033. 다음은 5단계(설정만 격자) — 규범 체인 뒤.
4b. **시험 돌리는 법**: `NUMBA_NUM_THREADS=2 <메모리 상한 도구> --max 2G -E NUMBA_NUM_THREADS -- env -C <작업 폴더> nice <레포>/.venv/bin/python -m pytest -q -p no:cacheprovider tests/`(약 4분, 785개).
5b. 주의: 코드 사본 `runs/code-faf9852`의 `soc_chain.sh`는 옛 판(같은 기록 폴더로 DRY하면 로그를 자름).
6. 이전 계획(11/09 이전): 11/06 판 "다음 할 일" → `grep -n '2026-11-09 대청소' sessions/handoff/archive/kkumteul-history.md`.
7. 11/06 판 "먼저 할 것"(다시 보기 새 파일 올리기, `runs/replay-two.html` 14MB) — 상태 미확인.

## 결정 대기 (사용자)
- **다음에 무엇을 먼저 할지**: ㄱ) 거주민 몫 읽기 끝 ㄴ) P37 둘째 계단(진화 갈래) 도는 중(0c) ㄷ) P20 관습 첫 계단 갈래 열 도는 중(0d). (11/28 23:47 뒤) develop 4바퀴 C2를 먼저 띄우고(0a), 그 사이 0c 판정(00:35 ET쯤) → 0d 판정 → 매-비둘기 판 읽기 → 여정 아티팩트에 P37·P20·`noise` 한 번에.
- **다음 체인부터 칸을 동시에 3~4개씩 돌릴지**("한 번에 하나" 규칙을 바꾸는 일). 고르면 약 3.5배 빨라지고(실측), 서버 부하 평균이 4~5 → 8~9로 오른다. 메모리 약 2GB. 짧은 측정(이번 확인 측정)은 이미 동시 3개로 돌렸다(11/27 "같이 돌려도 됨" 범위). 지금 도는 체인은 건드리지 않았다.
- 매-비둘기 판을 지금 구조 판과 **나란히** 띄울지(지금은 차례로). 나란히면 메모리 약 0.5GB 더. 차례 그대로가 기본.
- 상주 세션(announcement·insight·research)을 tmux로 띄울지, 세션 안 예약 작업을 둘지(앱 백그라운드 세션 8시간 자동 정리)
- (알림, 막지 않음) 매-비둘기 판은 "맞은 쪽이 매면 둘 다 손실" 정의로 진행(같은 스텝 맞공격은 0.5%만 걸림).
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
- `systemctl --user is-active button-evo; cat runs/button-evo/progress.txt; tail -1 runs/button-evo/*/progress.jsonl` — 버튼 진화 갈래(0c). 넷 다 `done`이면 판정
- `systemctl --user is-active convention; cat runs/convention/progress.txt; ls runs/convention/*/done` — 관습 갈래 열(0d). 열 다 `done`이면 판정
- `systemctl --user is-active norm-two; tail -4 runs/norm-two.log; ls runs/norm-exp-t50-i0.035/gate*.json` — 규범 체인이 도는지, 판정 0 뒤 관문이 났는지(레포 원래 폴더 기준, inactive면 `uptime -s`)
- `systemctl --user is-active c5-a c5-b; cat runs/info-value/chain-{a,b}.log; ls runs/policy-trace/*-w4.json runs/info-value/*.json` — develop C5 본 측정(0a). json 여섯(증류·속 읽기·배터리·P38 둘·P09)이 다 있으면 읽기. `c5-a`가 `failed`면 메모리 상한(증류가 2G에 닿아 돈다) — `--max-rows`를 2만으로 낮춰 다시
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
