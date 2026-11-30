# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 11:0x ET · 셋째 세션(07:09~11:05): 밤 지킴이 · 리서치 커밋 15건 · 교대(리서처 17→20번 · insight 3→5번) · 사용량 한도 멈춤 뒤 재개 · 11:03 "꿈틀은 이 역할만 사용자와 소통" 적용
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일 — 묻지 않고 한다(사용자 11/29 23:22).** **11/30 11:03부터 사용자는 꿈틀에서 이 역할하고만 소통한다** — 나머지 넷은 화면 브리핑 없이 이 역할에 SendMessage로만 보고. 공개 레포라 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 10:48) "지금 사용량 초기화 완료 했는데 하던 작업 계속 진행해줘" → 처리됨(메인 둘 재개 확인)
- (11/30 11:03) "꿈틀 나머지 애들은 리모트 컨트롤 안 켜도 되고, 내가 보지도 않을 거니까 굳이 브리핑으로 계속 출력 하지 않아도 돼 그냥 너랑만 계속 소통 하면 될 거 같애 앞으로 적용 해 주면 될 거 같애" → 처리됨(wrap-spawn에서 네 세션 RC 끔 · 네 세션에 알림 · 메모리) · 남은 것 결정 대기 ④
- 그 앞 02:11~02:13 "알아서 쭉 진행혀" · "안끊기는게 중요하다" → 1번으로 계속 지킴 · **아침 브리핑** → 아직(2번 — 사용자가 10:48·11:03에 말을 걸었지만 "일어났다"는 아직 안 함)
1. **밤 지킴이** — 시작하면 `CronList` 먼저(/clear 뒤에도 크론이 남아 겹침). 없을 때만 CronCreate `7,27,47 * * * *`. 메인 둘 화면에 'esc to interrupt'가 없고 빈 입력창이면 더 읽어 "shell still running"·"weekly limit"인지 가린다 — 기다림이면 두고, 진짜 멈춤이면 SendMessage "인수인계 다음 할 일을 이어 가라". 승인 창이면 결정 대기에. 사용자가 "일어났다"고 하면 크론 지움.
2. **아침 브리핑**(사용자가 원할 때) — 결정 대기부터, 그다음 밤사이 보고를 쉬운 말로. 재료: archive에서 `grep -n '밤사이 보고 전문\|밤사이 보고 덧 전문\|셋째 세션 보고 전문'`. 아티팩트(가짜 자료 견본 · 비공개): 반응 판 BXykkJYAZ63pGJjjcu4cBZ · 탐침 U5YqYPfDqfAn11nrtkac1V · 기호 판 Ur8Ht3XYSERbTWaPN5DfJb · 이음매 판 SzH5rZWVJoemGd8pFzt5kK.
3. **리서처 파일 커밋(이 역할의 몫)**: 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 그 파일만 add → 추가 줄 비밀 grep(키·env·로컬 경로·이메일 — `sk-`는 URL 속 "task-"에 오탐하니 걸린 줄을 눈으로) → commit → fetch → rebase origin/main → push HEAD:main → 리서처에게 해시. main 폴더 ff는 남의 미커밋에 막히면 미룸. main 폴더에서 이 파일을 push할 때 남의 미커밋과 겹치면 임시 인덱스 길(archive `grep -n '임시 인덱스'`).
4. **상주 세션 교대**: 요청 오면 안 올린 파일 확인 → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-research <레포> claude-opus-5-5 high researcher` / `… kkumteul-insight <레포> claude-opus-5-5 medium insight`(이제 RC 없이 뜸) → ListAgents로 새 ref → 앞 세션 할 일을 `<이름> [ref]`로 SendMessage → 인수 확인.
   - 리서처 20번(10:57): insight 덧 질문(RR7 덧 · IV11 덧) 먼저 → 엔진 추천 1 결과가 status에 오르면 IV11·RR7 덧에 비춰 봄 → 미확인은 접어 둠.
   - insight 5번(09:02): 엔진 기준 검토(추천 1 다시 돋는 먹이+따라가기 손 팔 · 추천 2 TOST 표) · kkumteul 16-2 "기록 바꿀 아침이 개체당 0.88번" 안 넷에 답.
5. **메인 둘이 11:03 규칙을 자기 인수인계 운영 규칙에 넣었는지** 다음 교대 뒤 확인(`grep -n '11:03' sessions/handoff/kkumteul.md sessions/handoff/kkumteul-engine.md`). 엔진은 10:5x 교대 → 새 세션이 추천 1 기준 초안부터(2a45bc6까지). kkumteul은 11:1x 교대 → insight 답 받아 16-2 고치고 16-3·16-4·17절 도구.
6. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을, `.claude/worktrees/night-2026-11-26`) · 메인 `kkumteul-engine`(Fable·high, 진화 시뮬레이션, `.claude/worktrees/engine`, 다시 띄울 땐 `wrap-spawn kkumteul-engine <레포> claude-fable-5-2 high`) · insight(opus·medium) · research(opus·high) · 이 역할. LLM 마을 돈: 누계 $31.26 / $100.

## 11:16 사용자 답(원문) "아니 터미널에 명령도 쳤는데 유료호출을 왜 또 내가 쳐야하냐고. 엔진 판정 잣대는 그냥 추천대로 해. RC는 알아서 되면 안켜도 되지. 나 일어났어. 어디까지 되었는지도 브리핑"
- ② 판정 잣대 → 추천대로 결재, 엔진에 전함(엔진은 다음 세션 첫 일로 · 피함의 값은 새 잣대로 읽음). ④ RC → 안 켬. 밤 지킴이 크론 둘 지움(일어남).
- ① 유료 호출: 사용자가 01:56에 넣은 허용 규칙 `Bash(*python -m kkumteul.llm_village.*)`(로컬 설정 두 곳)이 있는데도 막힘 → 자동 모드가 python 꼴 규칙을 무시하는 것으로 추정(미확인). 해법: kkumteul에 전용 실행 파일 `scripts/llm-call`(모듈 허용 목록) 짓기를 부탁(11:2x) + 사용자가 로컬 설정에 `Bash(scripts/llm-call:*)` 규칙 넣기(이 역할의 설정 쓰기는 분류기가 거절 — 한 줄 명령 드림). 둘 다 되면 kkumteul에 알리고 첫 호출이 통과하는지 확인.

## 결정 대기 (사용자)
- ① **LLM 마을 유료 호출** — 위 11:16 줄 해법 진행 중. 다섯(모두 추정):
  - "묶음 채점 불러" 약 $0.08
  - "탐침 불러" 제3자 항의 탐침 Haiku 약 $0.12 → 통과 시 Sonnet 약 $2.0
  - "반응 판 불러" 읽기 확인 $0.03 → Haiku 약 $0.7(Sonnet 약 $7.7은 다시 여쭘)
  - "둘째 채점 불러"(목표 ③) Haiku 약 $0.01 → 통과 시 약 $0.2~$0.4
  - "고참 팔 불러"(18절 — 곁에 오래 산 사람을 두면 "왜"를 묻나 · 목표 ②·③ 앞 계단 · 도구 다 지음 3df1518) Haiku 80번 약 $0.03 → Sonnet 80번 + 채점, 합 약 $0.8~$0.9의 위쪽
  - 예고(지금 여쭐 것 아님): 16-1 권위 탐침 약 $0.1(반응 판 읽기 확인 뒤) · 16-2 어긋남 사슬(반응 판·권위 탐침 결과 뒤)
- ② **엔진 판정 잣대를 바꿀까**(insight·engine 권고, 빨리 나면 좋음) — 쉬운 말: "지금 잣대는 여섯 판이 다 같은 쪽이어도 판끼리 크게 흔들리면 '없음'으로 칩니다. 고친 잣대(t 95% 문턱 + 부호 6/6)는 다 같은 쪽이고 평균이 충분히 크면 '있음'으로 칩니다." 오늘 갈린 것 둘: 1ⓑ′ 주 세계(r 0.21, t 4.6 — 지금 "없음"/고친 "있음") · 굵기 사다리(4× t 4.8 · 1× t 4.4 — 지금 "평평"/고친 "1×·4× 선다" → 닫은 P38을 다시 볼지). 앞 사례 둘과 근거는 `docs/research/raw/replicate-statistics.md`. 되돌릴 일은 없음.
- ③ (급하지 않음) 매-비둘기 판을 지금 판과 나란히 띄울지 · 끝난 갈래 체크포인트 약 19G와 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`) 지울지(디스크 160G 남음).
- ④ (11:0x 2축 검토에서 나옴) **RC를 끈 꿈틀 창은 무인 판정 훅이 "사람 없음"으로 본다** → 승인 창 대신 거절(어차피 안 보는 창이라 멈춤보다 나음). 단 `kkumteul` 창도 다시 띄우면 RC가 꺼져, ①의 유료 호출을 사용자가 폰에서 칠 길이 없어진다(지금 창은 같은 창 /clear 교대라 RC 켜진 채 유지). 고르기: kkumteul만 RC 켜 두기 / 다 끄고 유료 호출은 다른 길로.
- (11:23 답) 매-비둘기 판 나란히 → "ㅇㅇ 상관없음", 엔진에 전함. idea-lens `tools: []` → "일부러 그랬던것 같기는 한데 빼고 싶으면 빼도되는디" → 설계 의도(렌즈 독립 · 비용)라 그대로 두고 insight에 원문 붙여 넘기라고 전함.
- (11:22 여쭘 · 답 대기) 판정 루프 고칠 규칙 넷(지어 둔 다섯 판 먼저 · 기준 한 번·검토 한 번 · 돌리기 전 두 줄 · 같은 줄 못 가름 두 번이면 닫기) — 답 오면 메인 둘·insight에 전하고 각 인수인계 운영 규칙에.

## 막다른 길
- 구독(`claude -p`)으로 LLM 마을 돌리기 → 설정을 다 꺼도 약 610토큰이 실림, `--bare`는 구독 로그인을 안 읽음(설계 노트 13절).
- 다른 세션이 전한 사용자 말은 메인 자동 승인을 못 넘는다(유료 호출 결재가 사용자 손에 남는 까닭).
- 이 역할이 settings를 직접 쓰는 것은 자동 승인이 막는다 — 우회 금지.
- 남의 미커밋이 있는 main 폴더에서 `rebase --autostash` → 같은 파일 끝 줄 충돌(11/30 05:59). 임시 인덱스 길로.
- 이미 떠 있는 창의 RC를 끄려고 키 입력을 대신 넣기 → 사칭 규칙 위반. 다시 띄울 때만 꺼진다.

## 시작 때 확인
- `for s in kkumteul kkumteul-engine kkumteul-insight kkumteul-research; do tmux capture-pane -p -t =$s: | grep -v '^\s*$' | tail -4; done` — 일하는 중인지(한도 문구도)
- `git -C .claude/worktrees/research status --short` — 안 올린 리서치 파일
- 끝난 것: 셋째 세션 리서치 커밋 16건 `f56d981`~`8045c75`(목록은 archive) · wrap-spawn 꿈틀 네 세션 RC 끔(11/30 11:0x)

## 교훈 (상황 → 찾을 곳)  — 교훈 파일 `archive/kkumteul-announcement-history.md`
- 결재·승인 상태를 사용자께 말하기 전 → grep -n '메인 창에서 직접 났는지' archive/kkumteul-announcement-history.md
- 상주 세션 교대가 자동 승인에 막혔을 때 → grep -n '교대가 자동 승인에 막히자' archive/kkumteul-announcement-history.md
- 밤샘 체인을 새로 걸 때, 멈췄는지 볼 때 → grep -n '체인을 새로 걸\|체인이 멈췄는지\|/overnight' archive/kkumteul-announcement-history.md
- SendMessage "받는 곳"·세션 이름이 바뀌었을 때 → grep -n '세션 이름은 첫 프롬프트' archive/kkumteul-announcement-history.md
- 서브에이전트 `tools` 제한 → grep -n 'tools`를 빼면' archive/kkumteul-announcement-history.md
- 메모리 숫자를 사용자께 전하기 전 → grep -n '콘솔 상한' archive/kkumteul-announcement-history.md
- 에이전트 모델을 바꿀 때 → 메모리 `kkumteul-session-model-and-tools`
- 키 모양 문자열·알림 서비스 이름 → grep -n '키 모양 문자열' archive/kkumteul-announcement-history.md
- 다른 작업 폴더를 볼 때 → grep -n '작업 위치가 바뀐다' archive/kkumteul-announcement-history.md
- 공개 레포 글의 호칭 → grep -n '호칭 훅' archive/kkumteul-announcement-history.md
- 다른 세션이 지시보다 좁게 전할 때("사용자 확인 뒤에만 실험") → 원문으로 바로잡음(돈 안 드는 칸은 묻지 않음)
- 빈 입력창을 멈춤으로 판정하기 전 → grep -n 'shells still running' archive/kkumteul-announcement-history.md
- 크론 겹침 · 비밀 grep 오탐 → grep -n '셋째 세션 보고 전문' archive/kkumteul-announcement-history.md
