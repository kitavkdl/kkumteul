# 꿈틀 announcement 인수인계
마지막 갱신: 2026-12-02 22:38 ET · 열여섯째 세션(19:18~22:38): /tmp 정리 · 먹이사슬+지역+문화 그릇 세계로 범위 확장 · /dev ps·ct 패널 · 쌍 판 결정
요약: 꿈틀 상주 세션의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다. 12/02 18:48 "무기한 중지" 뒤 engine 하나만 남아 새 세계를 짓고 한 달 판(1주 중간 읽기)을 띄우는 중. 공개 레포라 로컬 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·결과 요지는 `sessions/handoff/archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (12/02 19:37) "[끼어든 말] 7개 모델 어떤것들인지 알려줘. 그리고 내가 gemini한테도 물어봐줄게" → 처리됨(모델 표 · Gemini용 질문지 두 개 보냄)
- (12/02 19:42) (개인 내용 — 생략: 로컬 경로가 든 Gemini 답 파일 첨부 두 개) → 처리됨(run7·run8 answers/gemini.txt로 넣어 대조)
- (12/02 19:43) "fable에 한해 두번 api 써서 물어보게 하면 될듯." → 19:45 두 번 빈 답(max_tokens 6000을 생각에 다 씀 — 내 설정 실수)
- (12/02 22:35) "ㅇㅇ fable도 돌리고 추천 세개 다 해줘. 지우는 건 나 안으로 갈게. 짝지어 내기로 하고, 수명 늘리기는 굶주림 줄이기랑 같이 할게. 그리고 일단 1주일을 하고 보는 것으로 하자." → 처리됨(engine 전달) · Fable 재호출은 사용자 중단으로 끊김 → 아직(2번)
- (12/02 22:36) "수명 늘리기 굳이 필요없으면 안해도 되고." → 처리됨(engine에 "선택, 엔진 판단"으로 정정)
1. **engine 보고 받기** — 전달된 결정: 짝지어 내기(같은 체크포인트에서 다 켬/다 뺌 × 씨앗 둘 = 판 넷) · 굶주림 줄이기(먹이 유입을 개체 수에 맞춤) · 수명 늘리기는 선택 · 약 930마리(덤불 96곳, 4지역, 초당 ~6스텝, 한 달 ≈ 1,500만 스텝) · 1주 돌리고 본다. engine은 먹이사슬 커밋 뒤 새 엔진 세션으로 교대 → 시험 → 다 켠 짧은 판 → 판 넷 → wrapbo. 판 넷이 메모리에 안 들어가면 사용자께 다시 여쭐 것.
   - 완료 기준: `pgrep -af kkumteul.run`에 판 넷 + PC · engine tmux 꺼짐 → 사용자에게 판 이름·1주 시점(12/09~10쯤)·미리 적기 문서 경로 브리핑.
2. **Fable 재시도 여부를 한 줄로 여쭙기** — 유료 API(max_tokens 2만·스트리밍, 1~2달러 추정) 또는 08:00 ET 구독 한도 풀린 뒤. 돌리면 프롬프트는 scratchpad가 날아갔을 수 있으니 `sessions/develop/run7/answers/fable.prompt.txt`·`run8/answers/fable.prompt.txt`, 답은 같은 폴더 fable.txt로 넣고 `sessions/develop/kkumteul-three-goals.md`에 덧붙임. API 누계 장부 남은 돈 약 $11.9(19:45 빈 답 둘·22:35 끊긴 호출 비용은 콘솔에서만 보임).
3. **1주 중간 읽기**(12/09~10쯤) 브리핑 — 미리 적기 문서 + 기회 지표(생애당 위반·목격 제3자·같은 쌍 재조우)로. 계속/중단은 사용자.
4. **1주 중간 읽기 뒤에 짓기**: /dev ct 추천 셋 — B 하늘 주기·숨은 반복 이상(재난이 주기에 맞춤 vs 무작위 대조) · C1 세계가 응답하는 의례(진짜·무작위·무응답 3팔) · D 속이 갈라진 생물. ("짓는 건 나 안"으로 해석 — 원문은 "지우는 건 나 안으로")
5. 여정 아티팩트 갱신(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H · Version 23): 몸 2.0·뇌 2.0·말 줄 닫힘·새 세계·쌍 판. 서브에이전트로.
6. 원래 폴더(main 체크아웃) 맞추기: 남의 미커밋 `CLAUDE.md`·`.claude/agents/insight.md` · 로컬만 커밋 70여 개. 원격과 견준 뒤 `git reset --keep origin/main`. 이 역할의 인수인계 커밋은 로컬만.

## 결정 대기 (사용자)
- /dev ct "목표 순서 의심"(③ 먼저 — Gemini·terra): 추천 = 순서 유지 + 하늘·이상 사건 세계를 옆에서 함께 재기(B와 겹침) · 미답.
- (12/02 02:36 · 급하지 않음) 레포 `CLAUDE.md` "시작할 때 tasks.md 읽기"를 "자기 주제 줄만 grep"으로 · 미답.

## 막다른 길
- 말 줄 차례 44~52 모두 약하게 없음 — 세부 status.md.
- Fable API를 max_tokens 작게 부르면 생각에 다 써 빈 답 → 2만 이상·스트리밍.
- `cd X && git` → rule-guard가 막음, `git -C`로. `sleep N; 명령`도 막힘.

## 시작 때 확인
- `tmux ls | grep kkumteul; pgrep -af 'python -m kkumteul.run' | grep -oE -- '--run [^ ]+'` — 남은 세션·도는 판
- `free -m | sed -n 2p; uptime; df -h /tmp / | tail -2` — 자원(/tmp는 메모리 칸)
- 끝난 것: /tmp 꿈틀 scratchpad 5.5GB를 레포 밖 tar로 묶고 지움(메모리 +1.2GB) · /dev ps·ct = `sessions/develop/kkumteul-three-goals.md`(run7 ct · run8 ps) · 속도 원인 bush_single=0(5배) · 지역 장치 d240ff8

## 교훈 (상황 → 찾을 곳)
- 사용자 지시의 강도가 애매 → 해석 한 줄 + 세션들에 원문 그대로 · 메모리 `kkumteul-no-norm-engineering-1202`
- 메모리가 이상하게 빠듯 → `df -h /tmp`(tmpfs)부터 · 끝난 세션 scratchpad가 GB 단위로 쌓임
- 패널 브리프를 서브에이전트에 맡길 때 → 호출은 메인이 브리프 전문을 화면에 보인 뒤(규칙 B·C)
