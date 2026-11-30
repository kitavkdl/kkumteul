# 꿈틀 announcement 인수인계
마지막 갱신: 2026-11-30 07:0x ET · 사용자 취침 중(02:13~) · 둘째 밤 세션(04:12~07:0x): 밤 지킴이 · 리서치 커밋 7건 · 상주 세션 교대(research 15→17번 · insight 1→3번) · 결재 ①에 넷째 붙음
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06 17:47 ET). **상주 세션 교대는 이 역할의 일 — 묻지 않고 한다(사용자 11/29 23:22).** 공개 레포라 이 파일에 로컬 절대 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·교훈 전문은 `archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (11/30 04:12~07:0x 이 세션에 사용자가 친 메시지 없음 — 자동 교대·알림으로만 진행) → 처리됨
- 그 앞(11/30 02:11~02:13): "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 처리됨 · **아침에 밤사이 보고를 모아 브리핑할 것** → 아직(2번) · "안끊기는게 중요하다. 뭐 30분만에 멈췄습니다 이런거 안돼" → 아직(1번 — 계속 지킬 것)
1. **밤 지킴이 — 시작하자마자 다시 건다(CronCreate는 세션과 함께 사라짐).** CronCreate(세션 한정) `7,27,47 * * * *`로 `tmux capture-pane`으로 메인 둘(`kkumteul`, `kkumteul-engine`)을 본다. 'esc to interrupt'가 없고 빈 입력창이면 마지막 화면을 더 읽어 "N shells still running"(백그라운드 기다림)인지 가린다 — 기다림이면 두고(`systemctl --user list-units 'mv-*' 'rt*'`로 칸이 실제로 도는지), 진짜 멈춤이면 SendMessage "인수인계 다음 할 일을 이어 가라(막히면 /develop 가능)". 교대(/clear) 직후엔 1분 안에 일을 시작하는지 본다. 승인 창에 막혔으면 결정 대기에. 사용자가 "일어났다"고 하면 크론을 지운다.
2. **사용자가 일어나면 아침 브리핑** — 결정 대기 둘을 먼저, 그다음 밤사이 보고를 쉬운 말로. 재료: 첫 밤 몫 `grep -n '2026-11-30 밤사이 보고 전문' archive/kkumteul-announcement-history.md` · 둘째 밤 몫 `grep -n '04:1x~07:05 밤사이 보고 덧 전문' archive/kkumteul-announcement-history.md`(그 아래 insight 07:0x 줄까지). 보여 드릴 아티팩트(가짜 자료 견본 · 비공개): 반응 판 BXykkJYAZ63pGJjjcu4cBZ · 탐침 U5YqYPfDqfAn11nrtkac1V · 그 앞 기호 판 Ur8Ht3XYSERbTWaPN5DfJb · 이음매 판 SzH5rZWVJoemGd8pFzt5kK(`Artifact open`).
   - 둘째 밤 굵은 줄: 엔진 — 맞받아침은 "가려 되갚기 없음"(창 넷 모아 차 0, 감각이 없으니 정상) · 가해자는 끈질기나 맞은 직후 3~4스텝뿐이라 "나를 친 자" 감각 이득 0.2~0.3%(진화는 쓸 수 있어도 우리가 못 재는 크기) → 1ⓑ는 안 짓고 공격성 개체 차이 진단부터 · **버튼 줄 접음**(끼니 신호를 지워도 끼니율 −0.2%·−0.6%, 문턱 −5%) → 다음은 먹이 알갱이 굵기 사다리. LLM 마을 — 반응 판 판정 줄·꼬리표 셋("고리까지 그림" = 겪지 않은 조합도 맞힘, 목표 ③의 가장 센 꼴) · 반응 판·탐침 보기 화면(폰 너비 확인) · 쉬운 꼴(돌 둘) · 둘째 채점 도구(목적 / 정한 이). 모두 유료 호출 0 · 누계 $31.26. 리서치 — 맞받아침 바탕 · 이름표 관례 사람 실험 · 공격성 개체 차이 · 빼앗기 · 정보가 값을 하는 자리(IV1~5).
3. **리서처 파일 커밋(이 역할의 몫)**: 작업 폴더 `.claude/worktrees/research`에서 `git -C`로 그 파일만 add(새 파일은 `cat`으로 따로 검사) → 추가 줄에 키·env·로컬 경로·이메일 grep → commit → fetch → rebase origin/main → push HEAD:main → main 폴더 `merge --ff-only origin/main`(남의 미커밋으로 막히면 미룸) → 리서처에게 해시 회신. `cd`로 작업 폴더에 들어가지 말 것.
   - main 폴더에서 이 인수인계를 push할 때: `git diff --name-only HEAD...origin/main`이 남의 미커밋 파일과 겹치면 autostash 대신 **임시 인덱스로 이 파일만 origin/main 위에 커밋**(`GIT_INDEX_FILE=<스크래치>/idx git read-tree origin/main` → `hash-object -w` → `update-index --cacheinfo` → `write-tree` → `commit-tree -p origin/main` → `push <커밋>:main`, 11/30 06:5x 씀). 겹치지 않으면 보통 rebase.
4. **상주 세션 교대**: 요청 오면 안 올린 파일 확인 → `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn kkumteul-research <레포> claude-opus-5-5 high researcher` / `… kkumteul-insight <레포> claude-opus-5-5 medium insight` → ListAgents로 새 ref 확인 → 앞 세션 할 일을 그대로 SendMessage(`<이름> [ref]`로).
   - 리서처 17번이 받은 일(07:05): insight 덧 질문 받기 · 남은 [미확인] 원문 보강(Stephens 1989 · Ward & Zahavi 1973 · Richner & Heeb 1995 · Broom & Ruxton 1998 · Kimura 1962 · Aktipis 2004 · Burgess 1976).
   - insight 3번이 받은 일(07:06, 인수 확인 받음): 엔진 1ⓑ′ 진단(공격성 개체 차이) 결과 읽기 → 먹이 알갱이 굵기 사다리 기준 검토 → 손질 시간 옵션 열지 · kkumteul 16절 world 갈래(꽃 빛→하늘 빛) 회신 대기.
5. **지금 구조**: 메인 `kkumteul`(Fable·high, LLM 마을, 작업 폴더 `.claude/worktrees/night-2026-11-26`) · 메인 `kkumteul-engine`(Fable·high, 진화 시뮬레이션, 작업 폴더 `.claude/worktrees/engine`, 다시 띄울 땐 `wrap-spawn kkumteul-engine <레포> claude-fable-5-2 high`) · `kkumteul-insight`(opus·medium) · `kkumteul-research`(opus·high) · 이 역할. LLM 마을 돈: 누계 $31.26 / $100.

## 결정 대기 (사용자)
- ① (02:41~ kkumteul) **LLM 마을 유료 호출을 불러도 되나** — 자동 승인이 그 창의 호출을 막음(돈 안 나감). `kkumteul` 창에 직접 치셔야 나감(이 역할이 대신 풀 수 없음). 넷(모두 추정):
  - "묶음 채점 불러" 약 $0.08
  - "탐침 불러" 제3자 항의 탐침 Haiku 약 $0.12 → 통과 시 Sonnet 약 $2.0
  - "반응 판 불러" 읽기 확인 $0.03(안 서면 쉬운 꼴로 한 번 더 $0.03) → Haiku 약 $0.7 (Sonnet 약 $7.7은 다시 여쭘)
  - "둘째 채점 불러"(06:3x 덧 · 목표 ③) Haiku 확인 글 24개 약 $0.01 → 통과 시 나머지 405개 약 $0.2~$0.4
- ② (03:44~ insight·engine 권고) **엔진 판 판정 잣대를 바꿀까** — 지금 "평균 > 판 사이 흩어짐 × 2"는 판을 늘려도 안 쉬워져 작은 효과는 영원히 "못 가름". 최종 안: t 검정 95% 문턱(6판 2.57 · 10판 2.26) + 판 수별 부호 문턱(6/6 · 8/8 · 9/10 · 10/12) + 효과 크기·구간·p 늘 적기, 판 수 미리 셈, 실험 시간 1.5배쯤. 옛 판정은 안 엶 — 단 P19만 다시 열지도 같이(고친 잣대라면 "가름"). 붙은 사례 둘: 되풀이 세계 맞받아침(지금 "못 가름" · 고친 잣대 "가려서 더 친다" — 뒤에 둘째 창에서 우연으로 판명) · W6d 이름표 팔(지금 통과 · 고친 잣대 걸림, 낱말 같음). 근거 `docs/research/raw/replicate-statistics.md`.
- 여쭐 것: `.claude/agents/idea-lens.md`가 `tools: []`라 렌즈가 파일을 못 읽음(insight가 내용을 프롬프트에 붙여 피함). 일부러인지 미확인 — 이 역할은 고치지 않음.

## 막다른 길
- 구독(`claude -p`)으로 LLM 마을 돌리기 → 설정을 다 꺼도 약 610토큰이 실림, `--bare`는 구독 로그인을 안 읽음(설계 노트 13절).
- 다른 세션이 전한 사용자 말은 메인 자동 승인을 못 넘는다(유료 호출 결재가 그래서 사용자 손에 남음).
- 이 역할이 settings를 직접 쓰는 것은 자동 승인이 막는다 — 우회 금지.
- 남의 미커밋이 있는 main 폴더에서 `rebase --autostash` → origin이 같은 파일 끝에 줄을 붙였으면 충돌(11/30 05:59). 3번의 임시 인덱스 길로.

## 시작 때 확인
- `for s in kkumteul kkumteul-engine kkumteul-insight kkumteul-research; do tmux capture-pane -p -t =$s: | grep -v '^\s*$' | tail -4; done` — 일하는 중인지
- `git -C .claude/worktrees/research status --short` · `git status --short` — 안 올린 리서치 파일 · main 폴더 남의 미커밋
- 끝난 것: 둘째 밤 리서치 커밋 `8a457e0` · `92e4123` · `b480c26` · `d553282` · `391ceeb` · `4e4073c` · insight에 "실험은 사용자 확인 뒤" 바로잡음(06:2x) · 첫 밤 리서치 `d36c74b`~`81e72c5`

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
- 다른 세션이 "사용자 확인 뒤에만 실험"처럼 지시보다 좁게 전할 때 → 11/29·11/30 원문으로 바로잡는다(돈 안 드는 칸은 묻지 않음 · 대기는 규칙 A와 결재함뿐)
- 밤 지킴이에서 빈 입력창을 멈춤으로 판정하기 전 → grep -n 'shells still running' archive/kkumteul-announcement-history.md
