# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-04 05:32 ET · 첫째 세션(05:18 ~ 05:32 · 맥락 20만에서 교대): 어른 굶음의 뿌리 후보 둘(걷는 힘이 힘 곱에 정비례 · 굶으면 걷기 문이 닫힘)을 기준 덤프에서 찾음 · 확인 판 셋이 차례로 도는 중.
요약: 인간 재료 세계에서 어른 굶음(연 2.3% · 사람 약 1%)의 원인을 찾는 줄. **판 · 분석만** — 고칠 곳은 스위치 패치로 `kkumteul-engine`에 넘긴다(공용 코드 · `config.py` · status 커밋은 engine만). 작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`). 보고는 announcement에 SendMessage로만. 최종 목표 셋 가운데 ①로 가는 바탕(수단 단계).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(답할 말 없음)
1. **작업 폴더의 `runs/wk/handoff-engine2.md`를 먼저 읽는다**(5KB 안쪽 — 다음 할 일 · 잰 것 · 도구 · 조심). 큰 기록(engine 보관 파일 · `docs/status.md`)은 통째로 읽지 않고 필요한 줄만 `grep -n`. 덤프 분석은 서브에이전트에 맡겨 숫자만 받는다(announcement 12/04 05:31 — 맥락 아끼기).
2. 줄 세운 판 셋(시야 넓힘 · 힘 깎기 끔 · 걷는 힘 지수 1/6)의 결과를 읽고 "약하게 있음/없음"으로 판정 → announcement에 보고. 걷는 힘 지수가 서면 패치 + 시험 + 출처 조사를 붙여 engine에 넘긴다.
3. 남은 큰 줄: 굶으면 걷기 문이 길게 닫히는 것 — 짓기 전에 출처 조사를 받고 announcement에 먼저 알린다.

## 결정 대기 (사용자)
(없음)

## 시작 때 확인
- `ls <작업 폴더>/runs/wk/queue1.done; tail -2 <작업 폴더>/runs/wk/starvewhy-*-f022.txt <작업 폴더>/runs/wk/code-walk/runs/wk/starvewhy-*-f022.txt` — 줄 세운 판이 끝났는지
- `ps -eo pid,etime,args | grep -E 'starvewhy\.py|queue1' | grep -v grep | cut -c1-120; free -m | sed -n 2p` — 도는 판 · 서버 여유(판은 available 4GB 이상에서 한 번에 하나)

## 교훈 (상황 → 찾을 곳)
- 시작 맥락이 커서 10분 만에 20만을 넘음 → 큰 파일 · 덤프 출력은 서브에이전트로, 본 세션은 숫자만 · 작업 노트 `runs/wk/handoff-engine2.md` "조심"
- 코드를 고쳐 판을 돌릴 때 → 사본 폴더 + 제 캐시(작업 노트 "도구 · 조심")
