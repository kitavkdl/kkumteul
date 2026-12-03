# 꿈틀 announcement 인수인계
마지막 갱신: 2026-12-03 16:39 ET · 열아홉째 세션(10:08~16:39): 갈래 덮임 버그 확인 → 진화·뇌 재설계 합침 · "인간 재료"(사람 실측 기준 · 행동 유도 금지) 가지 다섯 짓는 중 · ON-s12 멈춤 · 메인 main과 origin 합쳐 push · 엔진 교대 셋
요약: 꿈틀 상주 세션의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다. 엔진 세션(worktree `engine`, Fable·high)이 짓고, review 세션(Opus·high)이 독립 검토한다. 공개 레포라 로컬 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·결과 요지는 `sessions/handoff/archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (12/03 13:07) "어 한 사람이 너무 길게도 그렇다고 너무 짧게도 하지 말고 다만 이제 협력을 해야지만 살아남을 수 있는 그런 환경을 만들어 주면 되지 않을까 라고 생각" → 처리됨(엔진: 신생아 반사 넣음 · 몸 저장고 10'년'→약 1'년' · 협력 환경 = 큰 사냥감·먹이 들쭉날쭉·포식자(근거 약해 기본 꺼짐) · 덤 없음)
- (12/03 13:08) "넣어 ㄱㄱ" → 처리됨(신생아 반사)
- (12/03 13:56) "아니면 다음 내용같은 것을 유도해봐도 괜찮을 것 같고. 지금 전체 시험 다 돈거야? 본 테스트는 시작 안한거지 아직?: …(토바 화산·병목 자료)" → 시험·판 답함 · 화산 겨울은 16:38에 취소
- (12/03 14:13) "ㅇㅇ 합쳐서 ㄱㄱ" → 처리됨(메인 main에 origin/main 합쳐 push · 앞뒤 0/0)
- (12/03 16:38) "아니 근데 학계 소수 의견이면 안해도 되지 않을까? 그냥 재료들만 주고싶은건데 다시한번 말하지만" → 처리됨(엔진에 각본 취소 · 사건성 장치 목록 받음)
- (12/03 16:41) "ㅇㅇ ㄱㄱ" → 처리됨(질병 바깥 유입 그대로 둠 · 엔진에 전달)
- (12/03 17:27) "ㅇㅇ 1 2 둘 다 해" → 엔진에 넘김(판 전 장치 켜짐 검사 시험 · CLAUDE.md tasks.md grep)
1. **엔진: 인간 재료 가지 다섯 → D 판** — 뼈대 4ccddd1(main). 14:25부터 hum-body·hum-repro·hum-horm·hum-env·hum-world 짓는 중 → 합침·전체 시험(90분) → 맛보기 값 맞춤(뇌 몫 20% · 출산 간격 ~41개월 · 15세 생존 ~60% · 암컷 수명 ≥ 수컷 · 성비 ≈ 1 · 혼자 사는 개체가 확연히 짧게 사나) → **D 판(켬 대 끔 24시간)** 12/04 새벽~아침 어림. 엔진이 띄우기 직전 팔 구성·속도·성비를 올리면 쉽게 풀어 브리핑. 계획 `runs/wk/plan-human.md`(engine 작업 폴더).
2. **중계**: 사건성 장치 목록은 받음(16:4x · 한 번 터지는 사건 꼴 없음 · hum_T_anom 뺌 · 질병 바깥 유입은 사용자 16:41 "둠") · 남겨 둔 원칙 위반(짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기를 직접 줄임 — D 뒤에 올리기로).
3. **D 판 첫 읽기(띄운 뒤 24시간)** — 사다리 3(제3자 벌)·"누구를 꺼리는지가 겪은 일에서 배워졌나" + 위 결과 목표 → 조짐 브리핑. 사다리 2는 회로가 직접 만드므로 증거로 안 씀.
4. **review 세션** — 엔진 커밋마다 생물학 기준 검토 → 엔진에 직접, announcement에 짧게. 요지만 사용자에게.
5. **엔진 교대는 announcement가 띄움** — 맥락이 40분~1시간에 20만을 넘김. 닫기 전 화면에 서브에이전트가 돌면("← N agents") 커밋/WIP 남기고 "닫아도 됨"을 받은 뒤 `tmux kill-session -t =kkumteul-engine` → `~/.claude/bin/wrap-spawn kkumteul-engine <repo>/.claude/worktrees/engine claude-fable-5-2 high` → 첫 메시지 "runs/wk/handoff-engine-draft.md ★ 칸만 · 큰 파일 통째 금지". 판·pytest는 systemd 유닛이라 안 죽음.
6. 여정 아티팩트 갱신(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H · Version 23) — 서브에이전트로.

## 결정 대기 (사용자)
- (없음) — 12/03 17:27 "1 2 둘 다 해": 자동 검사 시험 · CLAUDE.md tasks.md grep ①검사 시험은 엔진이 짓는 중(`kkumteul/preflight.py` · `tests/test_preflight.py::test_d_arm_passes_preflight` · launch-d.sh에서 유닛 전) · ②CLAUDE.md 52줄은 엔진이 거절(보호 파일 · 막음 우회) → **사용자가 엔진 창에 "52줄 고쳐" 직접 쳐야 함** · 안내함

## 막다른 길
- 엔진이 메인 체크아웃 인수인계에 못 씀(worktree-guard) → 엔진 인수인계는 작업 폴더 `runs/wk/handoff-engine-draft.md`.
- 메인 체크아웃의 남의 미커밋 되돌리기(`git checkout --`)는 승인 창이 막음 → stash(`ann-merge-1203-stale-claude-insight`, 원격에 이미 있는 옛 수정본)로 보관함. 지우는 건 사용자 승인 뒤.
- `cd X && git` · `sleep N; 명령` → rule-guard가 막음, `git -C`로. tmux capture는 `-t '=이름:'`.

## 시작 때 확인
- `tmux ls | grep kkumteul; systemctl --user list-units --state=running | grep -oE '^ *(kk|wk)[^ ]*'` — 엔진·review 세션과 판·맛보기 유닛
- `free -m | sed -n 2p; uptime` — available 4GB 이상인지
- 끝난 것: **엔진: 진화 재설계 + 생물학 정합 (사용자 10:02 지시)** — 갈래 덮임 고침·새 변이·유성생식 합침 6aebf3c(D 판은 위 1번으로 이어짐) · 시험 정리 3b99a10 · 인간 재료 뼈대 4ccddd1 · ON-s12 멈춤(마지막 체크포인트 ckpt_000090544221)

## 교훈 (상황 → 찾을 곳)
- 값의 기준은 현실 인간, 사람 재료+환경만, 사건·각본으로 키우지 말 것 → 메모리 `kkumteul-human-reference-values-1203` · `kkumteul-materials-not-behaviors-1203`
- 음성 결과를 "뇌 한계"로 읽음 → 먼저 "장치를 꺼 두고/0으로 둔 채 돌렸나" · 메모리 `kkumteul-innate-circuits-not-zero-1203`
- 다른 세션의 숫자(“푸시 한 번이면 됨” 등)는 그대로 옮기지 말고 확인 → 이번엔 갈라짐 453/79였음
- 메모리가 빠듯 → `df -h /tmp`(tmpfs)부터
