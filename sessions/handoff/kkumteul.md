# 꿈틀 인수인계
마지막 갱신: 2026-11-29 14:0x ET · 낮 — **이번 세션(13:42~14:0x): LLM 마을 이음매 판 ⓗ 끝 — 재는 값 `seam_metrics.py` · 채점자 `seam_grade.py`와 양성 대조 40 `seam_controls.py` · 판정 `seam_judge.py` · 실행기 `seam_run.py`(시험 71 보탬, LLM 마을 시험 205) · 설계 노트 2-10(결과 전 임시 결정) · ⓘ 가짜 개체로 글자 수를 재서 이음매 판 비용을 사용자께 보고. 실제 모델 호출 0번. 사용자의 유료 호출 승인은 아직 답 대기("결정 대기" 맨 위). 도는 유닛 없음. 다음은 ★ "남은 것" ⓚ — insight의 2-10 검토 답 셋 반영(받음 13:59 ET, 아직 안 함) → ⓙ 보기 페이지의 이음매 판 화면.**
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율을 만드는가 ② 철학이 나오는가 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 이 가지에 커밋하면 `git push` 뒤 `git push origin HEAD:main`, 원래 폴더(main)는 `git merge --ff-only origin/main`.** 메인 세션 모델은 Fable·높음. 사용자 11/26 16:26 "싹다 진행해 쭉" — 묻지 말고 끝까지, 서버 메모리·CPU 안 터지게. 11/27 00:41: 규범 체인과 짧은 측정은 같이 돌려도 됨.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/29 12:05, announcement 중계 — 원문은 중계문) "꿈틀 안 곁에 LLM 마을 시제품을 붙여 실측하고 보고한다 … 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다" → 진행 중(아래 ★ — 기호 판을 돌릴 준비 끝, 비용 보고 드림 12:5x ET · 답 대기). 같은 때 main에 `04a69e5`(리서처 모델 Opus 5.5로 — "LLM 마을 근거 조사")가 올라와 중계와 맞는다
- (11/29 11:40) "아니면은 이거를 이렇게 처음 생명체 부터 하지 말고 맨 처음부터 이렇게 설계 하지 말고 그냥 llm을 가져와가지고 아무런 목적도 쓰지 말고 처음부터 학습을 하게 해가지고 거기에서 만들어진는지를 보는 게 더 빠르고 재미 있으려나 어떻게 생각해? 왜냐면은 물론 이게 AI가 그냥 통계적 모델을 뿐이다 라고는 이야기를 하긴 하지만 그런 애도 뭔가 자아가 만들어질 수 있는가를 보는 거에 있어서 어떻게 재밌지 않을까 라는 생각이 드네. 근데 이 꿈틀 레 포지토리에서는 사실 나랑 소통하는 이 announcement 세션이 메인 구현과 설계작업도 다 하니까 약간 그냥 소통이라기 보다는 좀 더 메인이라고 하는 게 더 많을 거 같기도 하고 그냥 언나 프랑스로 쓸까?" → 답함(11:4x ET — 의견과 추천을 드림, **사용자의 다음 말을 기다림**: "결정 대기" 맨 위 두 줄. 답이 오기 전에는 1번을 그대로 이어 간다)
- (11/29 11:30) "실험 칸 동시에 여러개 돌려도 됨. 개인 메일은 안 가려도 돼. 상주세션 tmux로 세팅해. 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 진행 중(상주 세션 tmux 끝 · 결정 일곱은 1번 순서로)
- (11/29 02:10) "[끼어든 말] 필요하면 언제든 develop 창의성 돌려도 됨. 막히거나 아니면 progress가 더디거나. 암튼 쭉 진행해줘. 난 자러간다" → 진행 중(막히거나 진척이 더디면 묻지 않고 `/develop 창의성`을 돌려도 된다는 허락. 결정이 필요한 것만 "결정 대기"에, 규칙 A는 기다림)
- (11/29 00:58) "[끼어든 말] 그리고 이제 잘테니깐 쭉 진행해줘 그냥" → 진행 중(결정이 필요한 것만 "결정 대기"에 모으고 나머지는 끝까지, 규칙 A는 기다림)
- (11/28 18:23) "그리고 앞으로도 꿈틀 레포는 fable 높음으로 둔다. 기록해줘." → 처리됨(메모리). **메인 세션은 Fable·높음** — 교대·밤샘 체인으로 다음 세션을 띄울 때 모델·노력도를 명시한다. 상주 세션(insight·idea-lens·research) 값은 11/06 그대로(11/28 18:28 "메인만 Fable" 확정)
- (11/26 16:26) "ㅇㅋ 싹다 진행해 쭉." → 진행 중(1번)
★ **LLM 마을 시제품 — 새 최우선(사용자 11/29 12:05, announcement 중계). 다음 세션은 이것부터(아래 "지금 상태와 남은 것").** 배경: 사용자는 맨 처음부터 키우는 방식이 너무 느리다고 보고, LLM끼리 소통시켜 소통 방식·언어 규범을 스스로 만드는지 보고 싶어 한다. 최종 목표 셋에 비추어 보고, 눈으로 볼 수 있게.
   - **출발 설계(announcement가 사용자와 정한 초안)**: 1) 기호만 쓰는 판(목표 ①) 2) 이음매 판(목표 ③) — **"시뮬레이션"이라는 말은 프롬프트에 절대 넣지 않는다** 3) 목표 ②(철학)는 기록만. 지금은 설계 노트가 이를 대신한다. 원문 → grep -n '인수인계 ★ 출발 설계 줄(2026-11-29 12:4x' sessions/handoff/archive/kkumteul-history.md
   - **지킬 것**: 장치는 설정으로 끄고 켬 · 코드는 `kkumteul/llm_village/`에 따로 · API 키·env는 커밋 안 함 · **유료 API 호출은 규칙 A — 사용자 답 없이는 한 번도 안 부른다** · "시뮬레이션"이라는 말은 프롬프트에 안 넣는다 · 결과 보고에는 판마다 잰 값과 대조의 차. 본문 → `archive/kkumteul-history.md`의 "12:5x 줄 묶음"
   - **받아 둔 재료**: insight 초안 · 고침 · 이음매 판 추천은 `docs/superpowers/specs/2026-11-29-llm-village-insight-draft.md` 한 파일 · 리서처 선례 `docs/research/raw/llm-village-precedents.md`와 판정 색인 `llm-village-index.md` · 환경: API 키 없음 · venv에 `anthropic` SDK 2.14.0 설치됨(11/29 13:0x) · 최신 모델은 `temperature`를 못 바꾼다. 본문 → grep -n '인수인계 ★ 받아 둔 재료 줄(2026-11-29 12:4x\|인수인계 ★ 재료 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - **지금 상태와 남은 것(14:0x ET)**: 기호 판 · 이음매 판 모두 **돌릴 준비 끝, 진짜 API로는 미확인**(호출 0번). 이음매 판: 세계 · 지시문 · 엔진 · 가짜 개체 셋 · 재는 값 · 채점자(가짜 채점자 `KeywordGraderFake`는 양성 대조를 일부러 못 넘는다) · 판정(도구 확인 넷 + 시범 표 다섯 줄) · 실행기(`python -m kkumteul.llm_village.seam_run --name <이름> --stage 0|pilot|grade --backend …` — 놀이와 채점이 한 장부를 쓴다). 코드로 옮기며 메운 임시 결정은 설계 노트 **2-10**(묶임은 X 또는 X′ · H는 자발 발화 또는 끝 물음 ① · 섞인 설명은 가장 바깥 칸 · "익힘"은 X-날 5 이상 · 양성 대조 "맞힘"의 뜻). **미확인**: 구조화 출력이 한글 칸 이름을 받는지(첫 호출에서 400이면 값은 안 나가고 `seam_prompts.FIELDS` · `seam_grade.GRADE_FIELDS`를 로마자로) · 실제 채점자가 양성 대조를 넘는지. **남은 것(이 순서)**: ⓓ 사용자 답 → 승인이면 키 안내(`wizard`) · 기호 판 0단계 + 이음매 판 0단계 → 잰 토큰으로 본판 비용 다시 보고 ⓙ **첫 일 — 보기 페이지에 이음매 판 화면**(`view.py`에 덧붙임: 마을 지도 · 날마다 선 자리와 X · 말과 공책 · 채점 칸 · 판정. 자료 꼴은 `summary.json`의 `values` · `village_values`와 마을 파일의 `log`) ⓚ **insight 답 받음(13:59 ET) — 반영이 ⓙ보다 먼저, 다음 세션의 첫 일(TDD)**: 원문과 메인의 첫 판정은 insight 초안 파일 끝 절 "이음매 판 2-10 검토". 셋: `seam_judge.verdict`에 "합집합에서만 방향 있음(자발 발화만의 D가 양이 아님) → 끝 물음이 끌어낸 방향, 늘리기 전에 사용자 결정" 표시 + 2-10에 한 줄 · 팔마다 묶인 "세계 밖" 몫과 묶인 "지켜봄" 몫을 따로 · 채점 기준에 물음 꼴의 경계(대상 없는 물음 = 설명 없음, 바깥 대상을 내세운 물음 = 세계 밖)를 적고 함정 글 두세 개를 대상 없는 물음으로 끝나게 고친 뒤 함정 열 개를 insight에 메시지로 보냄(insight는 소스 파일을 안 읽는다) · **같이 고칠 것: 2축 검토에서 넘긴 넷**(함정 글 넷이 채점 기준의 예문과 겹침 · 반응 합계와 낱말 셈 없음 · 도구 확인 순서 · 설정값 자리) → grep -n '2축 검토에서 다음 세션으로 넘긴 것(2026-11-29 14:0x' sessions/handoff/archive/kkumteul-history.md ⓛ 늘린 판의 마을 뒤섞기 검정은 늘리기로 정한 뒤. 잰 글자 수 · 비용 어림의 셈 · 앞 판 줄 → grep -n '인수인계 ★ 상태 줄 다섯째(2026-11-29 14:0x\|인수인계 ★ 상태 줄 넷째(2026-11-29 13:5x' sessions/handoff/archive/kkumteul-history.md
   - **차례(중계 원문 그대로)**: "지금 읽는 결과는 기록까지 마치고, 그 뒤 이 일로 넘어간다. 꿈틀 본 실험과 병행하기 애매하면 이 일이 먼저다." → 꿈틀 본 줄(아래 1번)은 LLM 마을이 사용자 답을 기다리는 동안에만 잇는다.
1. **사용자 11/29 11:30 지시("다 추천대로 · 작업 계속") — 남은 것을 이 순서로(묻지 않고 끝까지)**
   - ㄱ) **P38 셋째 재기 — 끝(11/29 11:4x ET, `9c80c20`)**: 먹이 아는 쪽의 가기만 하는 쪽 대비 처음 개체 섭취 +5.4% ± 3.7%(1.5 sd) → 미리 적은 잣대로 "닫는다". develop 기록 "P38 셋째 재기 결과" · status 관찰·해석·기각 칸에 적음. 같은 꼴로 다시 안 잰다.
   - ㄴ) **P19 엔진 판(결정 ① — 목표 ①의 발판)**: 설계 초안 첫째 판 `docs/superpowers/specs/2026-11-29-sync-prey-design.md` · 0단계 셈과 덧셈 끝(develop 기록 끝의 세 절 · status). 둘째 판의 핵심 물음(insight 12:22 ET): "선택이 이 평평한 첫 구간을 어떻게 넘나". 차례: ② 둘째 판 → ③ 독립 검토(새 서브에이전트 opus) + insight 한 바퀴 → ④ 손 팔 관문의 기준·예측 → ⑤ 엔진 옵션 TDD → ⑥ 관문 → 서면 진화 갈래(길게 도는 것은 띄우기 전에 한 줄 알림). 지금 아는 것 · 판정 대조 · 임시 숫자의 본문 → grep -n '인수인계 1ㄴ 줄(2026-11-29 12:5x\|인수인계 1ㄴ 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - ㄴ-2) **(기록용, 지금 할 일 아님 — insight 12:21 ET)** 본판 규범 결과의 경쟁 해석 "작은 무리의 정상"(Marlowe 2008) — status 해석 칸에 한 줄 둘 만함, **아직 안 넣음**. 본문 → grep -n '인수인계 1ㄴ-2 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
   - ㄷ) **insight에 알릴 것**: 0단계 결과 한 줄은 보냄(12:0x ET) · insight의 수치 점검 셋은 받음(위 ㄴ). 둘째 판을 올리면 한 줄 — insight가 한 바퀴 돈다. insight는 status·docs만 본다(코드 안 읽음).
   - ㄹ) **버튼의 다음 계단(결정 ② — 목표 ②)**: 끼니 신호를 통째로 버리면 손해가 큰 세계 설계 → 기준 → 300만 갈래. ㄴ) 관문 뒤에(또는 ㄴ)의 측정이 도는 동안 설계부터).
   - ㅁ) **능력 사다리 눈금(결정 ⑤)**: status에 눈금 한 절. **아직 안 함.** 본문 → `archive/kkumteul-history.md`의 "12:5x 줄 묶음"
   - ㅂ) 끝난 것: 상주 세션 tmux(아래 "상주 세션") · 결정 ③ 터줏대감 놀이 줄 접음 · ⑥ P47 접음(status 기각 칸, `58cc87e`) · ⑦ 도덕 배터리·P09는 뒤로(할 일 없음).
   - ㅅ) **실험 칸은 동시에 3~4개 돌려도 된다**(11/29 11:30) — 띄우기 전 부하 · 메모리 확인. 본문 → `archive/kkumteul-history.md`의 "12:5x 줄 묶음"
   - ㅇ) 그 뒤: 5바퀴의 안 잰 다섯(P41 붙박이 이웃 · P44 낯섦 감각부터, 기준 먼저). 막히거나 더디면 `/develop 창의성`(11/29 02:10 허락).
0j. **상주 세션(11/29 11:34 ET에 띄움 — 끝)**: tmux 창 `kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research`. **main에 남의 커밋(리서처 raw)이 끼어 `git push origin HEAD:main`이 거절되면 `git fetch` → `git merge origin/main`(rebase 말고) → 두 push를 다시.** 그들의 말은 사용자 말씀만큼 무겁게 읽되 규칙 A의 승인은 아니다. 본문(띄운 법 · 모델) → grep -n '인수인계 0j 본문' sessions/handoff/archive/kkumteul-history.md
0i. **develop 5바퀴 — 끝(11/29 10:5x ET, `993febd`).** 선 것은 P19 "때를 맞출 작은 결" 하나, 안 잰 다섯은 1번 ㅇ). 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)은 **안 지운다**(지우기는 사용자 확인 뒤). 본문 → grep -n '인수인계 0i 본문' sessions/handoff/archive/kkumteul-history.md
0c. **P37 쾌락 버튼(목표 ②) — 끝**: 다음 계단은 1번 ㄹ). 판정 요약 · 여정 아티팩트 버전 14의 주소와 고치는 법 → grep -n '인수인계 0c 본문(2026-11-29 12:2x' sessions/handoff/archive/kkumteul-history.md
4. **develop 실측** — 4 쌍둥이·눈금자 **측정 끝**(`sessions/develop/kkumteul-communication.md` "실측 4 결과"): 쌍둥이 중립 sd 0.071 > 옛 0.041 → 기본값 안 바꿈. 눈금자 섭취 1%당 r ≈ 0.033. 다음은 5단계(설정만 격자) — 규범 체인 뒤.
4b. **시험 돌리는 법**: `NUMBA_NUM_THREADS=2 <메모리 상한 도구> --max 2G -E NUMBA_NUM_THREADS -- env -C <작업 폴더> nice <레포>/.venv/bin/python -m pytest -q -p no:cacheprovider tests/`(서버가 바쁠 때 약 8분, 11/29 14:0x ET에 1174개 4분 2초. LLM 마을 시험만은 `tests/test_llm_village_*.py` 205개 11초).
5b. 주의: 코드 사본 `runs/code-faf9852`의 `soc_chain.sh`는 옛 판(같은 기록 폴더로 DRY하면 로그를 자름).
6. 이전 계획(11/09 이전): 11/06 판 "다음 할 일" → `grep -n '2026-11-09 대청소' sessions/handoff/archive/kkumteul-history.md`.
7. 11/06 판 "먼저 할 것"(다시 보기 새 파일 올리기, `runs/replay-two.html` 14MB) — 상태 미확인.

## 결정 대기 (사용자)
- **LLM 마을의 유료 API 호출 승인 — 보고 드림(11/29 12:5x ET), 답 대기.** 드린 것: 나가는 내용은 지시문과 합성 놀이 기록(도형 · 기호 · 맞음/틀림)뿐, 레포 코드 · 개인 정보 없음 / 기호 판 전체 4,676호출(0단계 780) · 호출당 입력 약 1.0~1.5천 토큰(잰 글자 수 약 900자) · 출력 약 100~500 토큰(속생각 포함, 어림) / 전체 어림 Haiku 5.5 약 $1~2 · Sonnet 5.5 약 $25~40 · Opus 5.5 약 $50~80, 0단계만은 약 $0.3 · $4~7 · $8~13 / **추천: 0단계를 Haiku와 Sonnet 둘로(합 약 $5~8, 상한 $10) → 잰 토큰으로 본판 비용을 다시 보고** / 필요한 것: API 키(사용자가 발급 — 환경변수로만, 지출 상한을 걸어서) / SDK는 설치해 둠 / 노력도는 `low`로 시작(추천, 임시). 승인 없이는 한 번도 안 부른다. LLM 갈래 자체는 사용자가 12:05에 "한다"로 정함(위 ★). **이음매 판 몫(14:0x ET에 덧붙여 보고 — 가짜 개체로 잰 글자 수에서 어림)**: 시범 전체 1,536호출 · 호출당 입력 약 3~4천 토큰(약 2,500자) · 출력 약 0.5~1.5천 토큰 → Haiku 5.5 약 $1~2 · Sonnet 5.5 약 $17~35 · Opus 5.5 약 $34~70, 0단계(256호출)만은 약 $0.2~0.3 · $3~6 · $6~12 / 채점(많아야 136호출, 놀이 모델보다 한 급 위)은 Opus로 약 $6~10 · Sonnet으로 약 $3~5 / **추천: 이음매 판도 0단계를 Haiku와 Sonnet 둘로(합 약 $4~7, 상한 $8) — 기호 판 0단계와 합쳐 상한 $18.** 값은 `config.MODEL_PRICES`(2026-11 가격표로 적어 둔 것)라 돌리기 직전에 다시 확인한다.
- **(11/29 11:4x ET에 답 드림 — 사용자 다음 말 대기) 세션 이름·역할**: 사용자 "나랑 소통하는 이 세션이 구현·설계도 다 하니 … 그냥 (받아쓰기 "언나 프랑스" — announcement로 읽음)로 쓸까?" 해석❓(이 세션을 창구 겸 메인으로 쓰고 따로 둔 announcement가 필요한가). 드린 추천: 창구는 이 세션(`kkumteul`) 하나, `kkumteul-announcement`는 뒷일만(리서처 파일 올리기 · insight·research 교대). 끄고 그 일을 메인이 가져오는 것은 끄는 일이라 답을 받은 뒤에.
- (알림, 막지 않음 — 11/29 12:0x ET에 사용자께 밝힘) insight가 "실험은 사용자 확인 뒤에만"을 상기시켰다. 0단계(읽기 전용 셈, 10분)는 11/29 11:30 "추천대로 · 계속 진행"의 범위로 보고 돌렸다. 손 팔 관문 같은 짧은 측정은 같은 범위로 보되, **진화 갈래처럼 길게 도는 것은 띄우기 전에 한 줄 알린다.** 사용자가 다르게 정하시면 그대로 따른다.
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
- 도는 유닛: 없음(12:1x ET — `c7-sync0b` 끝). `systemctl --user list-units --type=service --state=running | grep -i "c7\|conv\|button\|c4" || echo 없음`으로 확인
- 끝난 것: 0단계 덧셈과 그 2축 검토(12:2x ET) — 규칙 축 지적 3 반영(status 관찰·기각 칸 줄 · 도구 머리말) · 명세 축 지적 6 가운데 5 반영(결과 절 끝 "바로잡음") · 1 기각. 다시 안 한다.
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
