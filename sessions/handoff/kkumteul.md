# 꿈틀 인수인계
마지막 갱신: 2026-11-29 15:4x ET — **이번 세션: P19 ⑤ 엔진 옵션 끝(`4b17e81` — 때 맞춤 커널 + 손 신호 칸, 시험 18). LLM 마을 0단계 승인을 중계로 받음(키 저장 알림 대기 · 호출 0번). 다음은 키 알림이 오면 LLM 마을 0단계, 그때까지 1번 ㄴ)의 ⑥ 관문 도구.**
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율을 만드는가 ② 철학이 나오는가 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 이 가지에 커밋하면 `git push` 뒤 `git push origin HEAD:main`, 원래 폴더(main)는 `git merge --ff-only origin/main`.** 메인 세션 모델은 Fable·높음. 사용자 11/26 16:26 "싹다 진행해 쭉" — 묻지 말고 끝까지, 서버 메모리·CPU 안 터지게. 11/27 00:41: 규범 체인과 짧은 측정은 같이 돌려도 됨.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 15:35 · 15:37, announcement 중계 — 원문은 중계문) "ㅇㅇ ㄱㄱ" · "명령어 줘" → 진행 중(★ ⓓ — announcement가 사용자께 확인: 0단계 + 리서처 다음 일 둘 다 승인. 키 안내는 announcement가 맡음 · 키 저장 알림이 오면 0단계)
- (11/29 12:05, announcement 중계 — 원문은 중계문) "꿈틀 안 곁에 LLM 마을 시제품을 붙여 실측하고 보고한다 … 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다" → 진행 중(아래 ★ — 두 판 모두 돌릴 준비 끝, 비용 보고 드림 12:5x · 14:0x ET · 답 대기). 같은 때 main에 `04a69e5`(리서처 모델 Opus 5.5로 — "LLM 마을 근거 조사")가 올라와 중계와 맞는다
- (11/29 11:40) "아니면은 이거를 이렇게 처음 생명체 부터 하지 말고 맨 처음부터 이렇게 설계 하지 말고 그냥 llm을 가져와가지고 아무런 목적도 쓰지 말고 처음부터 학습을 하게 해가지고 거기에서 만들어진는지를 보는 게 더 빠르고 재미 있으려나 어떻게 생각해? 왜냐면은 물론 이게 AI가 그냥 통계적 모델을 뿐이다 라고는 이야기를 하긴 하지만 그런 애도 뭔가 자아가 만들어질 수 있는가를 보는 거에 있어서 어떻게 재밌지 않을까 라는 생각이 드네. 근데 이 꿈틀 레 포지토리에서는 사실 나랑 소통하는 이 announcement 세션이 메인 구현과 설계작업도 다 하니까 약간 그냥 소통이라기 보다는 좀 더 메인이라고 하는 게 더 많을 거 같기도 하고 그냥 언나 프랑스로 쓸까?" → 답함(11:4x ET — 의견과 추천을 드림, **사용자의 다음 말을 기다림**: "결정 대기" 맨 위 두 줄. 답이 오기 전에는 1번을 그대로 이어 간다)
- (11/29 11:30) "실험 칸 동시에 여러개 돌려도 됨. 개인 메일은 안 가려도 돼. 상주세션 tmux로 세팅해. 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 진행 중(상주 세션 tmux 끝 · 결정 일곱은 1번 순서로)
- (11/29 02:10) "[끼어든 말] 필요하면 언제든 develop 창의성 돌려도 됨. 막히거나 아니면 progress가 더디거나. 암튼 쭉 진행해줘. 난 자러간다" → 진행 중(막히거나 진척이 더디면 묻지 않고 `/develop 창의성`을 돌려도 된다는 허락. 결정이 필요한 것만 "결정 대기"에, 규칙 A는 기다림 · 00:58 말은 보관 파일)
- (11/28 18:23) "그리고 앞으로도 꿈틀 레포는 fable 높음으로 둔다. 기록해줘." → 처리됨(메모리). **메인 세션은 Fable·높음** — 교대·밤샘 체인으로 다음 세션을 띄울 때 모델·노력도를 명시한다. 상주 세션(insight·idea-lens·research) 값은 11/06 그대로(11/28 18:28 "메인만 Fable" 확정)
- (11/26 16:26) "ㅇㅋ 싹다 진행해 쭉." → 진행 중(1번)
★ **LLM 마을 시제품 — 새 최우선(사용자 11/29 12:05, announcement 중계). 다음 세션은 이것부터(아래 "지금 상태와 남은 것").** 배경: 사용자는 맨 처음부터 키우는 방식이 너무 느리다고 보고, LLM끼리 소통시켜 소통 방식·언어 규범을 스스로 만드는지 보고 싶어 한다. 최종 목표 셋에 비추어 보고, 눈으로 볼 수 있게.
   - **출발 설계(announcement가 사용자와 정한 초안)**: 1) 기호만 쓰는 판(목표 ①) 2) 이음매 판(목표 ③) — **"시뮬레이션"이라는 말은 프롬프트에 절대 넣지 않는다** 3) 목표 ②(철학)는 기록만. 지금은 설계 노트가 이를 대신한다. 원문 → grep -n '인수인계 ★ 출발 설계 줄(2026-11-29 12:4x' sessions/handoff/archive/kkumteul-history.md
   - **지킬 것**: 장치는 설정으로 끄고 켬 · 코드는 `kkumteul/llm_village/`에 따로 · API 키·env는 커밋 안 함 · **유료 API 호출은 규칙 A — 사용자 답 없이는 한 번도 안 부른다** · "시뮬레이션"이라는 말은 프롬프트에 안 넣는다 · 결과 보고에는 판마다 잰 값과 대조의 차. 본문 → `archive/kkumteul-history.md`의 "12:5x 줄 묶음"
   - **받아 둔 재료**: insight 초안 · 리서처 선례 · 환경(API 키 없음 · SDK 설치됨). 본문 → grep -n '인수인계 ★ 받아 둔 재료 줄(2026-11-29 15:0x' sessions/handoff/archive/kkumteul-history.md
   - **지금 상태와 남은 것**: 기호 판 · 이음매 판 모두 **돌릴 준비 끝, 진짜 API로는 미확인**(호출 0번). 실행기 `python -m kkumteul.llm_village.seam_run --name <이름> --stage 0|pilot|grade --backend …` · 보기 화면 `python -m kkumteul.llm_village.view --run <폴더> --out <파일> [--fragment]`(가짜 자료 시연 페이지를 사용자께 드림). **남은 것(이 순서)**: ⓓ **0단계 승인 받음(중계 11/29 15:35 · 15:37 ET — 0단계만 · 합 상한 $18 · Haiku 5.5와 Sonnet 5.5 · 노력도 low)** · 키 안내는 announcement가 맡았다(`wizard` 안 만든다 — 사용자가 꿈틀 전용 키를 레포 밖 env 파일에 넣으면 announcement가 알린다, 자리와 읽는 법은 메모리 `kkumteul-llm-key-location`) → 알림이 오면: 가격표 다시 확인 · 나가는 것 한 줄 알림 · insight 메모 반영(아래) · 두 판의 0단계 → 잰 토큰으로 본판 비용 다시 보고 ⓛ 늘린 판의 마을 뒤섞기 검정은 늘리기로 정한 뒤. 본문 · 미확인 둘 → grep -n '인수인계 ★ 상태 줄(2026-11-29 15:2x\|인수인계 ★ 상태 줄 여덟째(2026-11-29 14:3x\|인수인계 ★ 상태 줄 일곱째(2026-11-29 14:1x' sessions/handoff/archive/kkumteul-history.md
   - **실행 뒤 채점에 덧붙일 것(insight 15:0x ET — 설계는 안 고침)**: ① 공책이 X를 같은 세계로 다루는가 · 따로 떼는가 메모 ② 여러 날 틀린 뒤 공책의 X 언급이 느는가(호출 없이 셈 · 공책 원문은 `days` 줄의 `note`, 잘린 줄은 `cut`). **두 팔의 노력도는 같은 값 `low`**(announcement A5-4a — 실행기가 `--effort`를 꼭 적게 막는다. 0단계와 시범도 같은 값으로 — 노력도를 올리면 단정이 늘 수 있다는 보고, 리서처 A6).
   - **결과 전 고침 셋째(15:2x ET, insight 제안 — 설계 노트 2-12, LLM 마을 시험 252)**: 채점에 **태도** 칸(단정 · 짐작 · 멈춤), 판정은 그대로, 곁에 멈춤을 뺀 `H_firm` · `label_firm`, 갈리면 **"멈춤에 기댐"**. 결과 문서에 "태도 칸은 양성 대조 없음"을 적는다 · 0단계 전에 보기 화면이 `leans_on_stop`을 드러내는지 본다(미확인). 본문 → grep -n '인수인계 ★ 결과 전 고침 셋째 본문(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md
   - **결과 전 메모(insight 15:4x ET — 0단계 전에 설계 노트에 반영하고 질문에 답할 것, 아직 안 함)**: 읽는 법 한 줄(X 칸 설명만 차는 것은 예상 결과 · 독립 이음매 둘 팔은 다음 계단 후보) · 퍼짐 셈(스스로 낸 것과 들은 뒤 낸 것을 가름) · 질문(채점이 처음 낸 개체를 가르는가 — 미확인). 본문 → grep -n '인수인계 ★ insight 결과 전 메모 본문(2026-11-29 15:4x' sessions/handoff/archive/kkumteul-history.md
   - **차례(중계 원문 그대로)**: "지금 읽는 결과는 기록까지 마치고, 그 뒤 이 일로 넘어간다. 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다." → 꿈틀 본 줄(아래 1번)은 LLM 마을이 사용자 답을 기다리는 동안에만 잇는다.
1. **사용자 11/29 11:30 지시("다 추천대로 · 작업 계속") — 남은 것을 이 순서로(묻지 않고 끝까지)**
   - ㄱ) **P38 셋째 재기 — 끝(11/29 11:4x ET, `9c80c20`)**: +5.4% ± 3.7%(1.5 sd) → "닫는다". 같은 꼴로 다시 안 잰다.
   - ㄴ) **P19 엔진 판(결정 ① — 목표 ①의 발판)**: 설계 `docs/superpowers/specs/2026-11-29-sync-prey-design.md`(`b46b250`). **④ 관문의 기준·예측 끝(11/29 15:1x ET — develop 기록 끝 두 절 + "결과 전 고침" 한 문단: insight 답 둘 반영).** **④-2 곁의 친척 셈 끝(15:2x ET)**: r_2 0.058 ± 0.006 → "턱걸이"(예측 '안 오름' 그대로, 확신만 낮춤). **관문의 시작 상태 여섯은 `runs/sync-gate/starts/`.** 미확인 하나(사냥감 원의 깬 인원 10.4명 대 0단계 6.1명 — 관문의 바탕 한 입이 범위를 벗어나면 이것부터). 본문 → grep -n '인수인계 1ㄴ ④-2 본문(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md. **⑤ 엔진 옵션 끝(15:4x ET, `4b17e81` — 시험 18 · 전체 1,262 통과).** **남은 차례**: ⑤-2 설계 문서에 바뀐 셋 옮기기(아직 안 함) · 2축 검토에서 남긴 것(s50 조건을 설계에 · 시험의 빈 곳 셋 — grep -n '인수인계 1ㄴ ⑤-2 본문' 보관 파일) → ⑥ 관문 도구(시험 먼저 — 스텝 사이에 `hand_sig`에 적고 스텝 뒤 `sync_take` · `sync_take_id`를 모은다) → ⑥ 관문(짧은 측정) → 서면 진화 갈래(띄우기 전에 한 줄 알림 · **"박자만 통과"면 갈래는 열되 판정은 LF 대 LF0의 박자 몫만**). **⑤ 때 챙길 것**: 설계 문서에 기준 절에서 바뀐 셋을 옮긴다(음성 대조 = 귀 옮김 · 짝 3 단서 = 먹는 것을 봄 칸 · 닫는 낱말 "박자만 통과") / 미확인 하나 — `ate` 칸이 안 먹은 스텝에 0으로 돌아가는가(몸 채우기는 모자란 만큼의 비율대로로 정함). ⑤ 본문 → grep -n '인수인계 1ㄴ ⑤ 본문(2026-11-29 15:4x' sessions/handoff/archive/kkumteul-history.md. 앞 판의 줄 → grep -n '인수인계 1ㄴ 줄(2026-11-29 15:0x' sessions/handoff/archive/kkumteul-history.md
   - ㄴ-2) **(기록용, 지금 할 일 아님)** 본판 규범 결과의 경쟁 해석 "작은 무리의 정상" — status 해석 칸에 **아직 안 넣음**. 본문 → grep -n '인수인계 1ㄴ-2 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - ㄷ) **insight**: 관문 기준에 답 받음(15:0x ET) — 둘 반영(귀 옮김 대조의 소리 밀도 서술값 · "박자만 통과"는 다음 계단을 여는 조건으로 안 셈). 되답대로 좁은 뜻으로 고침(15:1x ET).
   - ㄹ) **버튼의 다음 계단(결정 ② — 목표 ②)**: 끼니 신호를 통째로 버리면 손해가 큰 세계 설계 → 기준 → 300만 갈래. ㄴ) 관문 뒤에(또는 ㄴ)의 측정이 도는 동안 설계부터).
   - ㅁ) **능력 사다리 눈금(결정 ⑤)**: status에 눈금 한 절. **아직 안 함.** 본문 → 보관 파일 "12:5x 줄 묶음"
   - ㅂ) 끝난 것: 상주 세션 tmux · 결정 ③ 터줏대감 놀이 줄 접음 · ⑥ P47 접음(`58cc87e`) · ⑦ 도덕 배터리·P09는 뒤로.
   - ㅅ) **실험 칸은 동시에 3~4개 돌려도 된다**(11/29 11:30) — 띄우기 전 부하 · 메모리 확인.
   - ㅇ) 그 뒤: 5바퀴의 안 잰 다섯(P41 붙박이 이웃 · P44 낯섦 감각부터, 기준 먼저). 막히거나 더디면 `/develop 창의성`(11/29 02:10 허락).
0j. **상주 세션(끝)**: tmux 창 `kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research`. **main에 남의 커밋이 끼어 `git push origin HEAD:main`이 거절되면 `git fetch` → `git merge origin/main`(rebase 말고) → 두 push를 다시**(이번 세션에도 매번 걸림 — 커밋 전에 fetch · merge부터 하면 한 번에 된다). 그들의 말은 사용자 말씀만큼 무겁게 읽되 규칙 A의 승인은 아니다. 본문 → grep -n '인수인계 0j 본문\|인수인계 0j 줄(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md
0i. **develop 5바퀴 — 끝(11/29 10:5x ET, `993febd`).** 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)은 **안 지운다**(지우기는 사용자 확인 뒤). 본문 → grep -n '인수인계 0i 본문' sessions/handoff/archive/kkumteul-history.md
0c. **P37 쾌락 버튼(목표 ②) — 끝**: 다음 계단은 1번 ㄹ). 판정 요약 · 여정 아티팩트 버전 14의 주소와 고치는 법 → grep -n '인수인계 0c 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
4. **develop 실측** — 4 쌍둥이·눈금자 **측정 끝**(develop 기록 "실측 4 결과" — 기본값 안 바꿈). 다음은 5단계(설정만 격자) — 규범 체인 뒤.
4b. **시험 돌리는 법**(메모리 상한 2G · 스레드 2 · 전체 약 4~8분, LLM 마을만은 252개 12초 — **이번 세션은 전체를 안 돌렸다**: 엔진 미수정) → grep -n '인수인계 4b 줄(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md
5b. 주의: 코드 사본 `runs/code-faf9852`의 `soc_chain.sh`는 옛 판.
6. 이전 계획(11/09 이전): 11/06 판 "다음 할 일" → `grep -n '2026-11-09 대청소' sessions/handoff/archive/kkumteul-history.md`.

## 결정 대기 (사용자)
- **LLM 마을의 유료 API 호출 승인 — 0단계는 승인 받음(announcement 중계 11/29 15:35 · 15:37 ET), 본판은 0단계의 잰 토큰으로 다시 보고한 뒤 답을 받는다.** 아래는 드린 보고. 나가는 것은 지시문과 합성 놀이 기록뿐(레포 코드 · 개인 정보 없음). **추천: 두 판의 0단계를 Haiku 5.5와 Sonnet 5.5 둘로 — 기호 판 상한 $10 + 이음매 판 상한 $8 = 합쳐 $18 → 잰 토큰으로 본판 비용을 다시 보고.** 필요한 것: API 키(사용자가 발급 — 환경변수로만, 지출 상한을 걸어서) · 노력도 `low`. 승인 없이는 한 번도 안 부른다(호출 0번). 가격표는 돌리기 직전에 다시 확인. 호출 수 · 모델별 어림 본문 → grep -n '인수인계 결정 대기 LLM 마을 유료 호출 본문(2026-11-29 15:2x' sessions/handoff/archive/kkumteul-history.md
- **(11/29 11:4x ET에 답 드림 — 사용자 다음 말 대기) 세션 이름·역할**: 사용자 "나랑 소통하는 이 세션이 구현·설계도 다 하니 … 그냥 (받아쓰기 "언나 프랑스" — announcement로 읽음)로 쓸까?" 해석❓(이 세션을 창구 겸 메인으로 쓰고 따로 둔 announcement가 필요한가). 드린 추천: 창구는 이 세션(`kkumteul`) 하나, `kkumteul-announcement`는 뒷일만(리서처 파일 올리기 · insight·research 교대). 끄고 그 일을 메인이 가져오는 것은 끄는 일이라 답을 받은 뒤에.
- (알림, 막지 않음 — 11/29 12:0x ET에 사용자께 밝힘) insight가 "실험은 사용자 확인 뒤에만"을 상기시켰다. 읽기 전용 셈 · 짧은 측정은 11/29 11:30 "추천대로 · 계속 진행"의 범위로 보고 돌린다. **진화 갈래처럼 길게 도는 것은 띄우기 전에 한 줄 알린다.** 사용자가 다르게 정하시면 그대로 따른다.
- 매-비둘기 판을 지금 구조 판과 **나란히** 띄울지(지금은 차례로). 나란히면 메모리 약 0.5GB 더. 차례 그대로가 기본.
- (알림, 막지 않음) 매-비둘기 판은 "맞은 쪽이 매면 둘 다 손실" 정의로 진행(같은 스텝 맞공격은 0.5%만 걸림).
- (디스크) 끝난 갈래 중간 체크포인트 약 19G — 11/26 안 지우기로 하심. 빠듯하면 다시 여쭘.

## 막다른 길
- 옛 줄 8개는 보관 파일로 옮김 → grep -n '보관된 막다른 길(2026-11-29 07:5x' sessions/handoff/archive/kkumteul-history.md
- "먹는 자 없이 먹이가 사라짐"을 기적으로 → 이 세계에선 자연 과정(무작위로 남·남이 먹음)이 같은 감각을 만든다. 흉내 못 내는 법칙은 개체의 에너지 보존뿐.
- 프로세스당 스레드를 늘려 빠르게 → 1·2스레드가 같고 4스레드도 1.2배뿐(11/28 실측). 동시에 여러 개가 답.
- 쾌락 버튼을 "학습 켠/끈 갈래"로 견주기 → 보상 학습이 켜진 세계(world4·main)는 학습률이 0으로 진화했고, 학습률이 남은 계통은 그 장치가 꺼진 세계다. 억지로 켜면 무리가 30% 준다(가소성 유전자가 떠돌아 있음).
- 독 끼니 몫을 뒤집힘 몫이 다른 팔끼리 견주기(P24의 majority 대 clock) → 덜 뒤집히는 세계인데 독 끼니 몫이 더 높게 나온다. 안 먹힌 독 더미가 뒤집힐 때 안전한 먹이가 되기 때문으로 본다(추정). 뒤집힘 몫이 비슷한 팔끼리만 견준다.

## 시작 때 확인
- 도는 유닛: 없음(15:2x ET — `kin-near`는 끝남, 코드 사본 `runs/code-6eec2d6`). `systemctl --user list-units --type=service --state=running | grep -i "c7\|conv\|button\|c4" || echo 없음`으로 확인
- 끝난 것: LLM 마을 이음매 판 ⓚ(`8532136` · `5ed479b` · `7323428`) · ⓙ 보기 화면(세부는 보관 파일 일곱째 · 여덟째 줄) — 다시 안 한다.
- 끝난 것: P19 설계 둘째 판 · 검토 반영(`b46b250`) · 0단계 덧셈과 그 검토 · 손 팔 관문의 기준·예측(`f0f2661`) · 곁의 친척 셈(`kin_near.py`, 결과 "턱걸이") · ⑤ 엔진 옵션(`4b17e81`) — 다시 안 한다. 사냥감 몫은 4,460이 아니라 2,700.
- `ListAgents` — 상주 세션 셋(`kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research`)이 보이는지
- 끝난 것: 0a · 0d · 0e · 0f · 0g · 0h · 1. 규범 두 판(이름과 본문 → grep -n '인수인계 끝난 것 이름(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md)
- 끝난 것: develop 5바퀴의 판정 열셋(커밋 해시 목록) → grep -n '인수인계 끝난 것 목록(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
- `git -C <레포>/.claude/worktrees/night-2026-11-26 log --oneline -3` — 이 파일 뒤 새 커밋
- `free -m | sed -n 2p; uptime` — 메모리·부하(08:23 ET에 부하 평균 21 — 새 실측을 얹기 전에 본다)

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
- 도는 중인 결과 json을 구조만 보려고 열 때(값이 같이 보인다 — 열쇠만 찍고, 봤으면 결과 절에 밝힌다) → grep -n '밝혀 둠' sessions/develop/kkumteul-communication.md
- 합성 자료로 시험 문턱을 정할 때(씨앗 하나로 어림하지 말고 씨앗 여러 개로 여유를 본다) → `tests/test_phase_sync.py` 끝의 두 시험
- 문서의 시각·낱말을 한꺼번에 치환할 때 → grep -n '한꺼번에 바꿀 때는 보관 파일을' sessions/handoff/archive/kkumteul-history.md
- 메모리·CLAUDE.md로 올린 것: 최종 목표 셋(CLAUDE.md·메모리 `kkumteul-three-final-goals`), numba prange·rng 용도 번호·에너지 장부·커밋하면 push(CLAUDE.md), `kkumteul-session-model-and-tools`·`phone-notify-script`·`background-sessions-work-on-a-branch`(메모리)
