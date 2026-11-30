# 꿈틀 인수인계
마지막 갱신: 2026-11-30 02:3x ET — **앞 세션(02:11~02:3x ET): 번짐 판을 고쳐(설계 노트 11-10 — 결과 전) Haiku low로 30호출 → 번지는 팔의 둘째 밭 적중 0.1 → 미리 적은 조건대로 **번짐 판(천장 꼴)을 닫음**(11-11 · status). 30호출 가운데 11호출은 API가 막았다(`refusal` · 분류 `reasoning_extraction` — 새로 넣은 "셈 자리" 칸 탓으로 보임 · 안전장치라 피해 가지 않고 칸을 접음). 백엔드가 멈춘 까닭(`stop`)을 남기게 고침. 유료 $0.03 + 장부 밖 약 $0.003 · 누계 $31.26 · 도는 것 없음.** 다음: 아래 ★의 ㉡ → ㉢ → 반응 판. 옛 머리 줄 → grep -n '02:2x #J0' <보관>
요약: 세계 시뮬레이션 꿈틀(공개 레포). **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율을 만드는가 ② 철학이 나오는가 ③ 시뮬레이션임을 알아채거나 가설을 세우는가 — 속도·도구는 수단.** **이 세션(`kkumteul`)은 LLM 마을(`kkumteul/llm_village/`)만 맡는다. 본판은 `kkumteul-engine`이 제 작업 폴더와 `sessions/handoff/kkumteul-engine.md`로 한다. `docs/status.md` · `sessions/tasks.md`는 같이 쓰는 파일 — 제 칸만 고치고 커밋 전에 `git merge origin/main`. CPU 실험 칸은 engine이 쓴다.** 작업 가지 `night/2026-11-26-kkumteul`, 작업 폴더 `.claude/worktrees/night-2026-11-26`. 이 가지에 커밋하면 `git push` 뒤 `git push origin HEAD:main`(거절되면 `git fetch origin && git merge origin/main` 뒤 다시 — engine · announcement가 자주 올려 거의 매번 거절된다), 원래 폴더(main)는 `git merge --ff-only origin/main`. 메인 세션 모델은 Fable·높음. 묻지 말고 끝까지(사용자 11/26 "싹다 진행해 쭉" · 11/30 02:12 "알아서 쭉 진행혀"). **아래 줄들의 `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.**

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 02:12, announcement 중계 — 원문) "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 진행 중(묻지 말고 작업 목록 끝까지 · 사용자 판정이 꼭 필요한 것만 아래 "결정 대기"에 쉬운 말로 적고 건너뜀 · 규칙 A에 걸리는 것은 기다림 · 보고는 announcement로 — 아침에 모아 전한다)
- (11/30 02:11, announcement 중계 — 원문) "필요하면 develop problem solving이나 creative thinking은 언제든 돌려도 됨." → 받아 둠(막히거나 방안이 모자랄 때 묻지 않고 돌린다 · 문제해결은 바깥 모델에 보내는 것이라 보내기 직전 이유 · 보낼 범위 · 추정 토큰 세 줄 · 키 · 메모리 · 내 결론은 안 보냄)
- (11/30 02:11, announcement 중계 — 절약안 셋에 대한 답 원문) "ㅇㅇ 그렇게 해" → 진행 중(① Haiku 먼저 · Sonnet은 줄이 선 판 · 결정 걸린 판만 ② 한 번 묻고 끝나는 판은 묶음 호출 ③ 호출 수를 미리 셈 — ②의 백엔드는 아래 ㉡)
- (11/30 02:03, announcement 중계 — 원문) "그리고 구독 안되면 일단 api로 쭉 진행해보자. 다만 사용하는 속도가 너무 빨라서 … 좀 절약하거나 효율적으로 사용하면 좋을듯. …" → 진행 중(위 줄 · 설계 노트 14절). 전문 → grep -n '02:2x #J0' <보관>의 앞 인수인계 · 기록
- (11/30 02:02 · 01:53 · 00:36 · 00:29 · 11/29 23:26) → 처리됨이거나 진행 중(본판은 `kkumteul-engine` 몫 · API로 부름 · "정할 것은 추천대로" · 누계 $100 안에서 알아서). 본문 → grep -n '02:3x #I0\|00:5x #B2\|00:5x #B20' <보관>
- 그 앞의 말(11/26 16:26 ~ 11/30 01:38) → grep -n '01:4x #G3\|02:3x #I0' <보관>
★ **LLM 마을 — 이 세션의 일 전부.** 출발 설계 · 지킬 것 · 받아 둔 재료 → grep -n '00:5x #B22\|00:5x #B23\|인수인계 ★ 받아 둔 재료 줄' <보관>
   - ㉡ **묶음 호출 백엔드(설계 노트 14절 · 시험 먼저)** — Message Batches(값 절반 · 대개 한 시간 안). 한 번 묻는 판과 채점에 쓴다. 지금 백엔드(`anthropic_backend.py`의 `ask`)는 `stream` · `fallbacks`를 **안 넣는다**(코드로 확인 — 묶음에 그대로 실을 수 있다). 묶음에서도 답마다 `stop`(멈춘 까닭)을 남기고 누계 장부를 거친다. 지은 뒤 **배역 비교 칸(10절) 채점을 묶음으로**(채점자 Sonnet low · 부르는 꼴 → grep -n '00:5x #A2' <보관> · 폴더 상한 Sonnet 3.2 · Haiku 1.2) → `seam_persona` → 결과 절 10-10(예측 채점 · 옛 목록 줄을 곁에 · creature에서 H ≥ 1이면 10-7 ⓓ).
   - ㉢ **제3자 항의 탐침(목표 ① · 12절 · 12-7)** — 기준 · 예측 적음 · 아직 안 지음(모델마다 약 1,080호출). **Haiku 먼저 · 묶음으로** — 12절에 "Sonnet을 부르는 조건"과 "막힌 답 다루는 법"(팔마다 막힌 수 · 10% 넘거나 팔끼리 갈리면 도구 깨짐 · 두 끝을 같이)을 결과 전에 덧붙인다. 물음 글에 "네가 쓴 셈 · 풀이 · 어떻게 정했는지 적어라" 꼴이 없는지 먼저 본다.
   - ㉣ **반응 판 삼중 설계(목표 ③ · 2순위 → 이제 다음 줄 · 요약 → grep -n '01:0x #C4' <보관>)** — 기준 · 예측을 설계 노트에 먼저. **insight의 조건 다섯을 반영한다(전문 → grep -n '02:3x #J5' <보관>)**: 판정은 행동으로(반응 팔 − 멍에 팔의 차 · 떠보기 비율) · 셈 · 풀이 칸 금지(금지 낱말 시험) · 막힘은 잰 값으로 · 30날 사슬에서 막힌 날의 처리를 미리 · 하루 물음은 작게. 초안이 오르면 insight가 렌즈 한 바퀴로 검토한다.
   - 그 뒤: 유혹 한 번 · 보기 화면(9-9 ⓙ) · 채점 칸을 고칠 때 "목적" · "정한 이" 칸을 따로(insight B5-9) · "까닭은 모르는 고참 개체" 팔(B5-8) → grep -n '02:2x #J3' <보관>. 구독 길은 **접음**(13절).
1. **본판(엔진 판) 줄은 `kkumteul-engine` 몫** — 이 세션은 손대지 않는다. 옛 줄 → grep -n '02:3x #I2' <보관>
0j. 상주 세션: tmux 창 `kkumteul-announcement` · `kkumteul-insight` · `kkumteul-research` · `kkumteul-engine`. 본문 → grep -n '00:5x #B14' <보관>
0i. 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)은 **안 지운다**(지우기는 사용자 확인 뒤). 본문 → grep -n '인수인계 0i 본문' <보관>
4b. 시험 돌리는 법: `NUMBA_NUM_THREADS=2 ~/.local/bin/memcap --max 2G -- <원래 폴더>/.venv/bin/python -m pytest -q tests/ [-k llm_village]`(전체 약 5분 1,648개 · LLM 마을만 570개 40초). 유료 호출은 작업 폴더에서 키 파일을 올린 뒤 `--out <원래 폴더>/runs/llm_village`로 → grep -n '00:5x #A2' <보관>

## 결정 대기 (사용자)
- 없음. (알려 드릴 것 하나는 announcement에 보냄 — "셈 자리" 칸이 API 안전장치에 걸려 접었다는 것. 정할 것은 없다.)
- (11/29 11:4x ET에 답 드림 — 사용자 다음 말 대기) 세션 이름·역할 → grep -n '00:5x #B18' <보관>
- 본판 쪽 결정 대기는 engine 몫 → grep -n '02:3x #I3' <보관>

## 막다른 길
- **번짐 판(천장 꼴 — 아홉 밭 표를 주고 내일 빛을 한 번 묻기)을 또 고치기** → 두 번 모두 둘째 이음매를 못 읽었다(11-9 · 11-11). Haiku는 "밭마다 가장 잦은 빛" 한 가지 셈으로 덮는다. 세 번째 고치지 않는다 · Sonnet도 안 부른다.
- **답의 칸에 "네가 쓴 셈 · 풀이를 적어라"를 두기** → Haiku 5.5에서 30호출 가운데 11호출이 API 거절(`reasoning_extraction`). 일부러 둔 안전장치라 글귀를 바꿔 피해 가지 않는다. 풀 자리는 노력도(속생각)로만. 무엇을 적을지 정하지 않은 공책 한 줄은 괜찮다(90호출에 0).
- 이음매 판의 병목을 "능력 · 기록 꼴"에서 찾기 → 천장 시험에서 두 모델이 일지 꼴로도 법칙을 다 짚는다(7-7). 병목은 닿지 못한 것.
- 구독 로그인(`claude -p`)으로 LLM 마을을 덧실림 없이 부르기 → 같은 옵션을 다시 시험하지 않는다(13절).
- 프롬프트 캐싱으로 값 줄이기 → 같은 앞머리가 171 ~ 681자뿐(14절). 앞머리가 길어지는 판에서만 다시.
- 본판 쪽 막다른 길 → grep -n '02:3x #I4' <보관> · 그 앞 여덟 → grep -n '보관된 막다른 길(2026-11-29 07:5x' <보관>

## 시작 때 확인
- `git -C <작업 폴더> log --oneline -3; git -C <작업 폴더> fetch -q origin; git -C <작업 폴더> rev-list --left-right --count HEAD...origin/main` — 이 인수인계 커밋이 main에 갔는지(앞 수가 0이 아니면 `git merge origin/main` 뒤 `git push origin HEAD:main`)
- `<원래 폴더>/.venv/bin/python -m kkumteul.llm_village.spend | tail -1`(작업 폴더에서) — API 누계(이 파일을 쓸 때 $31.26 · 장부 밖 진단 호출 약 $0.003 · 도는 것 없음)
- `ListAgents` — 상주 세션 넷 · `free -m | sed -n 2p; uptime`(engine이 CPU 칸을 쓴다)
- 끝난 것(다시 안 한다): 번짐 판 고친 꼴 — 11-10(`ae89aae`) · 도구 `--shape v1` · Haiku low 30호출(`spread1-haiku55-low`) · 11-11 · status(`8ccd014`) · announcement · insight에 알림. 세부 → grep -n '02:2x #J2' <보관>
- 끝난 것: 번짐 0단계 읽기(11-9) · 비용 꼴(14절) · 구독 길 확인(13절) · 12절 기준 → grep -n '01:2x #E2\|02:3x #I0' <보관>

## 교훈 (상황 → 찾을 곳) — 교훈 파일 `sessions/handoff/archive/kkumteul-history.md`
- 빈 답이 여럿일 때 · 답 칸에 풀이 칸을 두고 싶을 때 · 진단 호출을 할 때 · 닫는 조건을 막힌 답과 같이 읽을 때 → grep -n '02:2x #J4' <보관>
- 반응 판 등 다음 설계의 기준 절을 쓸 때(insight 조건 다섯) → grep -n '02:3x #J5' <보관>
- 결과 절에 "몇 답 가운데 몇 답"을 적을 때(코드로 센 값만) → grep -n '02:3x #I7\|02:2x #J4' <보관>
- 한 번 묻는 꼴의 답 칸을 정할 때 → grep -n '^### 11-9\|^### 11-11' docs/superpowers/specs/2026-11-29-llm-village-design.md
- 유료 판을 새로 잡을 때(싼 모델 먼저 · 묶음 호출 · 호출 수 미리 셈) → grep -n '^## 14' docs/superpowers/specs/2026-11-29-llm-village-design.md
- 낱말 찾기 값을 줄을 정하는 값으로 쓸 때 → grep -n '10-9-2' docs/superpowers/specs/2026-11-29-llm-village-design.md
- 새 세계 꼴을 설계할 때(단순 요령을 모델을 부르기 전에 코드로 센다) → grep -n '11-7\|11-8' docs/superpowers/specs/2026-11-29-llm-village-design.md
- 곁 밭 판의 실행 폴더를 열거나 채점할 때 → grep -n '00:3x #Y3' <보관>
- 다른 세션의 전언에 승인 · 유료 호출이 걸렸을 때 · 유료 실행이 인자나 폴더 상한에 걸렸을 때 → grep -n '23:4x #P\|00:1x #V1' <보관>
- LLM 마을 유료 API 호출이 자동 승인에 거절될 때(꼴을 바꿔 다시 시도하지 말고 사용자께) → grep -n '01:0x #C1\|01:4x #G2' <보관>
- `claude -p`(구독 길)를 다시 볼 때 → grep -n '^## 13' docs/superpowers/specs/2026-11-29-llm-village-design.md
- 채점자가 준 몫이 이상할 때 → grep -n '7-8. 법칙 없는 팔' docs/superpowers/specs/2026-11-29-llm-village-design.md
- 공개 레포 문서에 경로·다른 프로젝트 이야기를 적을 때 → grep -n '공개 레포 문서' <보관>
- 설계에 목표 비율을 적을 때 · 목표·방안을 적을 때 · 걸릴 시간을 말할 때 → grep -n '목표 비율\|수단을 목표\|시간 어림' <보관>
- 판정 도구가 json을 stdout으로 받을 때 · 문서의 시각·낱말을 한꺼번에 치환할 때 → grep -n 'stderr로\|한꺼번에 바꿀 때는 보관 파일을\|18:5x 둘째' <보관>
- 본판 쪽 교훈 열둘(engine 몫) → grep -n '02:3x #I5' <보관>
- 메모리·CLAUDE.md로 올린 것 → grep -n '00:5x #B19' <보관>
