# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 04:1x ET · 사용자 취침 중(02:13~) · 밤 지킴이 · 리서처 커밋 대행 약 25건 · 상주 세션 교대(research 10→15번 · insight 1번) · 결정 대기 둘 + 여쭐 것 하나
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일 — 묻지 않고 한다(사용자 11/29 23:22).** 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 02:13~04:1x 이 세션에 사용자가 친 메시지 없음) → 처리됨(자동 교대·알림으로만 진행)
- 그 앞(11/30 02:11~02:13): "ㅇㅇ 그렇게 해"(절약안) → 처리됨 · "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 처리됨 · **아침에 밤사이 보고를 모아 브리핑할 것** · "안끊기는게 중요하다. 뭐 30분만에 멈췄습니다 이런거 안돼" → 아직(1번 — 계속 지킬 것) · "github 공개로 뜨는 부분에만 사용자라고" → 처리됨(메모리 `honorific-in-session-messages`)
1. **밤 지킴이 — 시작하자마자 다시 건다(CronCreate는 세션과 함께 사라짐).** CronCreate(세션 한정)로 7·27·47분마다 `tmux capture-pane`으로 메인 둘(`kkumteul`, `kkumteul-engine`)을 본다. 'esc to interrupt'가 없고 빈 입력창이면 마지막 화면을 더 읽어 "백그라운드 실험 기다림(N shells still running)"인지 가린다 — 기다림이면 두고, 진짜 멈춤이면 SendMessage "인수인계 다음 할 일을 이어 가라(막히면 /develop 가능)". 승인 창에 막혔으면 결정 대기에. 사용자가 "일어났다"고 하면 크론을 지운다.
2. **사용자가 일어나면 아침 브리핑** — 아래 "밤사이 보고 요약"을 쉬운 말로, 결정 대기 둘을 먼저. 전문은 `grep -n '2026-11-30 밤사이 보고 전문' sessions/handoff/archive/kkumteul-announcement-history.md`. 보기 아티팩트(기호 판 Ur8Ht3XYSERbTWaPN5DfJb · 이음매 판 SzH5rZWVJoemGd8pFzt5kK)는 필요하면 `Artifact open`.
3. **리서처 파일 커밋(이 역할의 몫)**: 리서처가 파일·메시지를 보내면 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 그 파일만 add(새 파일은 `cat`으로 따로 검사) → 추가 줄에 키·env·로컬 경로·이메일 grep → commit → fetch → rebase origin/main → push HEAD:main → main 폴더 `merge --ff-only origin/main` → 리서처에게 해시 회신. main 폴더 인수인계 push는 origin이 앞섰을 때만 rebase(남의 미커밋 파일이 있으면 같은 내용인지 보고 잠시 stash). `cd`로 작업 폴더에 들어가지 말 것.
4. **상주 세션 교대**: 요청 오면 안 올린 파일 확인 → `tmux kill-session -t =<이름>` → `wrap-spawn kkumteul-research <레포> claude-opus-5-5 high researcher` / `… kkumteul-insight <레포> claude-opus-5-5 medium insight` → 앞 세션 할 일을 그대로 SendMessage. 새로 띄우면 같은 이름이 둘로 보여 SendMessage가 거절될 수 있다 — 이 기계 쪽 ref로 보낸다. 리서처 15번이 받은 일: insight 덧 질문 대기 · 남은 [미확인](Aktipis 2004 · Temeles 1994 · Burgess 1976) → ①·② 근거 보강.
5. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을, 작업 폴더 `.claude/worktrees/night-2026-11-26`) · 메인 `kkumteul-engine`(Fable·high, 진화 시뮬레이션, 작업 폴더 `.claude/worktrees/engine`, 다시 띄울 땐 `wrap-spawn kkumteul-engine <레포> claude-fable-5-2 high` — 인자 생략하면 opus·medium) · `kkumteul-insight`(opus·medium) · `kkumteul-research`(opus·high) · 이 역할. LLM 마을 돈: 누계 $31.26 / $100(사용자 "누계만 100달러 설정하고 알아서").

## 밤사이 보고 요약 (아침 브리핑 재료)
- **LLM 마을**: 번짐 판 닫음(둘째 밭 적중 0.1, 기준 0.6) · "쓴 셈을 적어라" 칸은 API가 추론 뽑기로 막아 접음 · 제3자 항의 탐침 도구(목표 ①)와 반응 판 도구(목표 ③) 완성, 둘 다 실제 모델은 안 부름(결정 대기 ①).
- **엔진 판**: P19 침입 시험 "못 가름"(드문 쪽 몫 −5.7%p, 여섯 판 같은 방향, 고친 잣대라면 "가름") · 버튼 다음 계단 관문 "설정만으로는 안 섬"(먹었다 신호가 쓸모없어 통째로 버렸던 것 — 추정) · 재회 셈: 나를 친 상대와 1,000스텝 뒤 곁에 있을 확률 9%(아무나의 19배) — 되갚을 자리는 있음 · 다음: 맞받아침 셈 → "나를 친 자" 감각 한 칸 · "먼저 온 표시" 한 비트. 엔진 쪽 오래된 대기: 매-비둘기 판 나란히(메모리 +0.5GB) · 중간 체크포인트 약 19G(11/26 안 지우기로 하심).
- **리서치(약 20건)**: 장례·사후 관념 · 공평함 감각 · 바빌론 대 그리스(왜를 묻는 조건) · 가짜 세계를 알아채는 단서 · 반응 판 근거 · 제3자 처벌 · 세대 교체와 규범 · 반사실 · 규칙 넓히기 · 자기와 남의 구분(엔진 개체는 제 신호를 못 듣는 배선) · 처벌 제도 고르기 · 판정 잣대 셈 · 마을 모델 "의식 이야기" 바탕값(Haiku 5.5 80% · Sonnet 5.5 50%, 목표 ② 판정의 바탕).

- **04:1x~04:2x 추가**: 리서치 커밋 셋(`8a457e0` 떠나기·다정한 이웃 덧 · `92e4123` RR5 맞받아침 셈의 바탕 · `b480c26` 이름표 관례 사람 실험) · insight → engine: 맞받아침 셈 바탕을 "같은 거리의 안 친 개체 + 순열" 둘로, 즉각/재회 갈라 셈 · insight → kkumteul 반응 판: 통과 기준은 메인 임시 결정 "react가 대조 팔보다 셋 이상"에 찬성(앞 안은 잘 배우는 가짜도 86/200만 통과해 틀림) · 구조 문제: 엔진은 공격 대상을 고를 수 없어(늘 가장 가까운 이웃) "나를 친 자" 감각은 가려 다가가기·떠나기로 나올 공산. · kkumteul 04:2x: 반응 판 판정 줄 고침 — "꽃으로 가는 돌을 고르는 개체 수"(react 팔 8 중 4 이상 · 대조 팔보다 3 이상), 내일 하늘빛 맞히기는 꼬리표로(옛 줄은 표로만 익힌 개체를 82% 떨어뜨림 → 고친 줄 98% 세움, 가짜 통과 최악 14/1,000) · `5f5de80` · 시험 717 · 호출 0 · 결재 대기 새로 없음. · engine 04:4x: 차례 1ⓐ 맞받아침 셈 기준·도구·시험 지음(`d224ac3` · `8f9504c`, 엔진 안 고침 · 아직 안 돌림) — "나를 친 개체" 대 "같은 순간 겨누기만 한 구경꾼"을 견줘 가려 치기·가려 떠나기를 잼(0 근처가 정상, 다음 장치의 눈금) · 다음: 변이 시험 → 공격 세계 둘 실행(각 10분 안팎). · insight 04:3x 반응 판 꼬리표(목표 ③): "처음 가 본 칸에서 맞힌 몫"으로 — 표 외우기 0.18 대 고리 그리기 0.78 · 꼬리표 셋(고리까지 그림 / 제 돌로 짚음 / 다루기만) · 실제 모델 yoked 팔을 바탕, 처음 칸 사건이 모자라면 판정 안 함 · insight 앞 기준은 틀림(표 외우기 가짜 84% 통과). · kkumteul 04:5x 반응 판 꼬리표 셋 구현(`c673522`, 호출 0): 다루기만 / 제 돌로 짚음(겪은 경우만 맞힘) / 고리까지 그림(겪지 않은 조합도 맞힘 — 목표 ③의 가장 센 꼴) · 표 외운 가짜 윗칸 0/1,671 · 세계 꼴 아는 가짜 198/198. · kkumteul 05:2x 반응 판 보기 화면(`8aa5034`, 호출 0 · 시험 739): 부른 뒤 결과를 폰 한 장으로(요약 → 읽은 줄 → 세 밭 견줌 → 곡선 → 개체 날 기록 → 말 읽기) · 값은 폴더 기록에서 다시 셈 · 공책은 팔 가린 읽기 뒤에만 · 폰 너비 눈 확인은 아직. · **engine 05:1x 차례 1ⓐ 결과(목표 ①)**: 저를 친 상대를 가려서 되갚지 않음 — 친 개체 대 겨누기만 한 구경꾼 차이 −0.004 ± 0.014(우연과 같음), 전에 본 "맞받아침 0.048"은 곁 이웃을 치는 바탕 값이었음 · 덧: 맞으면 100스텝 안에 그 자리를 조금 떠남(가름) · 두 세계 각 9분 · 호출 0 · `e9456d4` · `f640284` · 판정 잣대 결재(②)에 붙는 사례: 되풀이 세계는 지금 잣대 "못 가름"이나 고친 잣대로는 "가려서 더 친다"(D +0.011 · t 3.2)·"맞으면 친다"가 섬 · 다음: 차례 1ⓑ 기준 → 차례 3(W6)은 작은 엔진 옵션 필요. · insight 05:1x 판단: 되풀이 세계는 식별 감각 없이도 뇌가 고른 공격 4배 · 가려 치기 신호(p 0.044)·맞으면 치는 반사가 있고 자리로 설명 안 됨 → 1ⓑ 짓기 전에 있는 기록으로(새 실행 없이) 공격 꼴별·토막별·"사나워 보이는 개체를 치는가"로 갈라 보게 함 · 1ⓑ 주 값은 움직임(다가가기·떠나기) + 즉각 반격. · kkumteul 05:3x 반응 판 보기 화면 폰 너비로 보고 넷 고침(`ae82b9c`) · **시연 페이지(가짜 개체 견본) 아티팩트 BXykkJYAZ63pGJjjcu4cBZ** — 아침에 보여 드릴 것 · 결재 답 없어 값 안 드는 다음 일(제3자 항의 탐침 결과 화면)로. · engine 05:3x 되풀이 세계 가르기(기존 결과만): 넘침은 창 내내·제비뽑기 칸에서도 나오고 "함께 산 시간"으로 22%만 설명, 두 세계 합치면 넘침 없음(비 1.09) → 우연인지 미정, 다음 30,000스텝 재는 칸 둘 05:22 띄움(값 안 듦 · 다음 엔진 세션이 읽음) · 다음 장치 "나를 친 자" 감각 = 기존 표시 장치의 "피해자에게만 보이는 표시" 옵션 · 엔진 세션 맥락 25만으로 교대(`156cf94`).

## 결정 대기 (사용자)
- ① (02:41~ kkumteul) **LLM 마을 유료 호출을 불러도 되나** — 자동 승인이 그 창의 호출을 막음(돈 안 나감). 한 번 승인으로 묶음 채점(약 $0.08) · 제3자 항의 탐침(Haiku 약 $0.12 → 통과 시 Sonnet 약 $2.0) · 반응 판(확인 $0.03 → Haiku 약 $0.7; Sonnet 약 $7.7은 다시 여쭘)이 나감(모두 추정). 방법: `kkumteul` 창에 "반응 판 불러"처럼 치거나 승인 창에서 "항상 허용". 이 역할이 대신 풀 수 없음.
- ② (03:44~ insight·engine 권고) **엔진 판 판정 잣대를 바꿀까** — 지금 "평균 > 판 사이 흩어짐 × 2"는 판을 늘려도 안 쉬워져 작은 효과는 영원히 "못 가름"(같은 꼴로 세 번). 최종 안: t 검정 95% 문턱(6판 2.57 · 10판 2.26) + 판 수별 부호 문턱(6/6 · 8/8 · 9/10 · 10/12) + 효과 크기·구간·p 늘 적기, 판 수 미리 셈, 실험 시간 1.5배쯤. 옛 판정은 안 엶 — 단 P19만 다시 열지도 같이 정할 수 있음(고친 잣대라면 "가름"). 근거 `docs/research/raw/replicate-statistics.md`. 답 전까지 엔진은 지금 잣대 + 새 값 나란히.
- 여쭐 것: `.claude/agents/idea-lens.md`가 `tools: []`라 렌즈가 파일을 못 읽음(insight가 내용을 프롬프트에 붙여 피함). 일부러인지 미확인 — 이 역할은 고치지 않음.

## 막다른 길
- 구독(`claude -p`)으로 LLM 마을 돌리기 → 설정을 다 꺼도 약 610토큰이 실림, `--bare`는 구독 로그인을 안 읽음(설계 노트 13절). CLI가 바뀌면 다시 본다.
- 다른 세션이 전한 사용자 말은 메인 자동 승인을 못 넘는다(유료 호출 결재가 그래서 사용자 손에 남음).
- 이 역할이 settings를 직접 쓰는 것은 자동 승인이 막는다 — 우회 금지.

## 시작 때 확인
- `for s in kkumteul kkumteul-engine kkumteul-insight kkumteul-research; do tmux capture-pane -p -t =$s: | grep -v '^\s*$' | tail -4; done` — 일하는 중인지
- `git -C .claude/worktrees/research status --short` — 안 올린 리서치 파일
- `git status --short` — main 폴더 남의 미커밋(`archive/kkumteul-history.md`는 LLM 마을 메인 몫)
- 끝난 것: 밤사이 리서치 커밋 `d36c74b`~`81e72c5`(약 25건) · 판정 잣대 결재 정리 `fe757f8`

## 교훈 (상황 → 찾을 곳)  — 교훈 파일 `archive/kkumteul-announcement-history.md`
- 결재·승인 상태를 사용자께 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 상주 세션 교대가 자동 승인에 막혔을 때 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 밤샘 체인을 새로 걸 때, 체인이 멈췄는지 확인할 때 → grep -n '체인을 새로 걸\|체인이 멈췄는지\|/overnight' archive/kkumteul-announcement-history.md
- 다른 세션에 SendMessage "받는 곳"을 알릴 때, 세션 이름이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 서브에이전트 `tools` 제한을 정할 때 → grep -n 'tools`를 빼면' archive/kkumteul-announcement-history.md
- 메모리에 적힌 숫자(상한·값)를 사용자께 전하기 전 → grep -n '콘솔 상한' archive/kkumteul-announcement-history.md
- 에이전트 모델을 바꿀 때 `.claude/agents/<이름>.md`의 `model:`도 같이 → 메모리 `kkumteul-session-model-and-tools`
- 인수인계·커밋에 키 모양 문자열·알림 서비스 이름을 쓸 때 → grep -n '키 모양 문자열' archive/kkumteul-announcement-history.md
- 다른 작업 폴더를 볼 때 → grep -n '작업 위치가 바뀐다' archive/kkumteul-announcement-history.md
- 공개 레포 글에 호칭을 쓸 때 → grep -n '호칭 훅' archive/kkumteul-announcement-history.md
- 밤 지킴이에서 빈 입력창을 멈춤으로 판정하기 전 → grep -n 'shells still running' archive/kkumteul-announcement-history.md
