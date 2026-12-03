# 꿈틀 announcement 인수인계
마지막 갱신: 2026-12-03 10:07 ET · 열여덟째 세션(00:37~10:07): 속도 고침(8~10배) · PC 음성 → "꺼 둔 뇌로 시험했다"로 바로잡음 · 진화 재설계·생물학 정합 전면 수정 착수 · 독립 검토 세션 띄움
요약: 꿈틀 상주 세션의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다. 엔진 세션(worktree `engine`, Fable·high)이 짓고, review 세션(Opus·high)이 독립 검토한다. 공개 레포라 로컬 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·결과 요지는 `sessions/handoff/archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (12/03 09:56) "인간의 맨 처음이 애초에 해마 기억 이런게 세팅값 0에서 진화가 된게 아니지 않아? 확인해봐. 내가 유사하게 좀 하라고 했잖아. 무슨 어이가 없네. 일단 지금 하루 진행해보고 조짐 보이는지 확인해." → 처리됨(문헌 확인 브리핑 · 엔진에 24시간 판 지시 · 메모리 kkumteul-innate-circuits-not-zero-1203)
- (12/03 09:59) "그것 말고 지금 유사하지 않은 거 있어? 방금 문제처럼 말이지" → 처리됨(서브에이전트 점검 · 6+목록 브리핑)
- (12/03 10:02) "[끼어든 말] 문제들 싹다 수정해. 아오 진짜 미치겠네. 유전자 변이는 완전히 랜덤하게 발생하고 그중 생존률이 높은 애들이 살아남는게 진화론 아니야? 진화 원리를 제대로 설계하지 않고 진화라고 말하고 있었네. 변이 편향, 성선택, 유전적 부동도 다 포함한 제대로된 진화를 설계해야지" → 엔진에 A~D 맡김(아래 1번)
- (12/03 10:03) "[끼어든 말] 다음 내용도 참고해: 1. 인간의 변이 편향 … (잘림)" → 엔진에 요지 전달(CpG ~10배 자리·부모 나이 · 이성 선호·과시 신호·동성 경쟁 · 창시자·병목)
- (12/03 10:05) "그리고 엔진이 짓는 것을 맥락을 최소로 준 review가 따로 독립검토하도록 해. 기본으로 돌아가서 실제 세계에 맞도록 해서" → 처리됨(kkumteul-review 띄움 · 레포 '검토 없음'의 예외)
1. **엔진: 진화 재설계 + 생물학 정합 (사용자 10:02 지시)** — A 진화(쏠림 없는 무작위 변이 · 변이 편향 · 유성생식·재조합·성선택 · 부동(창시자·병목) · 선택은 생존·번식만) → B 뇌 회로 처음부터 켬(am_out·hp_out·brain2_soc·학습률 바닥 · 산 개체 유전자에 써 넣기 + 닳음 바닥) → C 불일치(소뇌·replay·place·pfc_learn·sr·ctx 조절 · 뇌 활동 비용 0 · 부모 돌봄 없음 · 두려움 방향 없음 · 되맞음 흔적 1스텝 · 낯익은 이웃 배움 1/5 · attack_damage 1.0) → D 켬 대 끔 24시간 판 → 사다리 1~3. 엔진이 계획 한 장을 보내면 쉽게 풀어 브리핑. 모든 장치 스위치 · 끄면 옛과 같음 · 메모리 available 4GB 이상.
2. **review 세션** — 엔진 커밋마다 실제 생물학 기준으로 검토 → 엔진에 직접, announcement에 3줄. 지적 요지를 사용자에게 중계.
3. **하루 판 결과 확인(12/04 10시쯤)** — D 판의 첫 읽기(사다리 1~3 + 기회 지표) → 조짐 유무 브리핑. (세션 cron은 교대로 사라짐 — 시각을 직접 챙길 것)
4. **엔진 교대는 announcement가 띄움**: 엔진 맥락이 차서 멈추면 `tmux kill-session -t =kkumteul-engine` 뒤 `~/.claude/bin/wrap-spawn kkumteul-engine <repo>/.claude/worktrees/engine claude-fable-5-2 high` → 첫 메시지로 "runs/wk/handoff-engine-draft.md 먼저 · docs/status.md(14만 자) 통째 읽기 금지". 판은 memcap 유닛이라 창을 닫아도 안 죽음(확인함).
5. 뇌·진화 고친 뒤 세계 쪽: 사용자 12/03 00:45 "순서 유지(①→②→③) + 하늘 주기·이상 사건 세계(B)를 옆에서 함께 잼" · /dev ct 후보 C1 의례·D 속이 갈라진 생물.
6. 여정 아티팩트 갱신(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H · Version 23) — 서브에이전트로.
7. 원래 폴더(main 체크아웃) 맞추기: 남의 미커밋 `CLAUDE.md`·`.claude/agents/insight.md` · 로컬만 커밋 76개. 원격과 견준 뒤 `git reset --keep origin/main`. 이 역할의 인수인계 커밋은 로컬만.

## 결정 대기 (사용자)
- 판 띄우기 전 "배움·기억·사회 장치 켜짐 + 학습률 ≠ 0" 자동 검사 시험을 넣을지 · 제안만 · 미답.
- (급하지 않음) 레포 `CLAUDE.md` "시작할 때 tasks.md 읽기"를 "자기 주제 줄만 grep"으로 · 미답.

## 막다른 길
- 엔진 스스로 교대: ops-pack worktree-guard `allowPrefixes`에 `…/kkumteul/sessions/handoff/` 넣었는데(09:51) 10:00·10:05 여전히 차단. 설정·realpath는 맞음 → 원인 미확인(시작 때 읽은 설정 캐시 의심 · 새 엔진 교대 때 다시 볼 것).
- 설정의 "유전자 처음 값"은 체크포인트에서 이어 돌린 산 개체에 안 들어감 → 갈래 때 유전자 직접 써 넣기 필요.
- 말 줄 차례 44~52 · 맛·독 묶음 · Fable API 작은 max_tokens — 세부 archive·status.md.
- `cd X && git` · `sleep N; 명령` → rule-guard가 막음, `git -C`로.

## 시작 때 확인
- `tmux ls | grep kkumteul; pgrep -af 'python -m kkumteul.run' | grep -oE -- '--run [^ ]+'` — 엔진·review 세션과 판(ON-s12 + D 판)
- `free -m | sed -n 2p; uptime` — available 4GB 이상인지
- 끝난 것: 속도 3d0efe7·53c2695(비트 동일) · PC 판정 d870957(1 약하게 있음·2·3 약하게 없음 — 단 꺼 둔 뇌) · OFF 둘 09:50 멈춤·ON-s11 바닥 멈춤

## 교훈 (상황 → 찾을 곳)
- 음성 결과를 "뇌 한계"로 읽음 → 먼저 "장치를 꺼 두고/0으로 둔 채 돌렸나" · 메모리 `kkumteul-innate-circuits-not-zero-1203`
- 누적 통계를 지금 값으로 읽음 → 최근 창만 다시 셀 것 · `docs/real30-preregistration.md`
- 사용자 지시 강도 애매 → 해석 한 줄 + 세션들에 원문 그대로 · 메모리 `kkumteul-no-norm-engineering-1202`
- 메모리가 빠듯 → `df -h /tmp`(tmpfs)부터
