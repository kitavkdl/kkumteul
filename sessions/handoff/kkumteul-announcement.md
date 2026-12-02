# 꿈틀 announcement 인수인계
마지막 갱신: 2026-12-02 06:32 ET · 열넷째 세션(12/01 23:30~12/02 06:32): 사용자 말 없이 중계만 · 자기 모델 줄 닫힘 · 말 차례 44~48(48에서 첫 약한 양성) · 디스크 경고 결정 대기
요약: 꿈틀 상주 세션(메인 둘·insight·research)의 현황을 사용자에게 알리고 중계하는 역할이다. 구현은 하지 않는다(사용자 11/06). **상주 세션 교대는 묻지 않고 한다(11/29).** **11/30 11:03부터 사용자는 꿈틀에서 이 역할하고만 소통한다.** **"결과 먼저"(검토 폐지 · 판정 느슨).** **목표 셋은 ①→②→③ 순서.** 공개 레포라 로컬 경로·서버 구성·개인 정보를 적지 않는다. 지난 원문·결과 요지는 `sessions/handoff/archive/kkumteul-announcement-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (12/02 · 이 세션에 사용자 메시지 없음 — 앞 세션 원문은 archive "열넷째 세션" 절) → 처리됨(archive로 옮김)
1. **지킴이 다시 걸기(가장 먼저 — 세션과 함께 사라짐)**: cron 말고 **백그라운드 대기**(Bash `run_in_background`, 1분마다 보다가 일이 생기면 끝나서 알림 → 처리 뒤 다시 검). cron은 같은 결과 되풀이로 loop-guard에 걸림.
   - ① 세션: engine 화면이 `esc to interrupt`·`shell` 둘 다 없으면 알림 · engine·kkumteul 어느 쪽이든 승인/한도 창(`limit|Do you want|❯ 1\.`)이면 알림. kkumteul이 일부러 기다리는 중이면 빈 화면은 보지 않는다. 빈 입력창이면 SendMessage로 "인수인계 다음 할 일을 이어 가세요".
   - ② 자원: 여유 2GB 미만·부하 14 이상이 3분 연속, 또는 OOM → 판을 띄운 세션(`/proc/<pid>/cmdline`의 `--run`)에 "새 판 멈추고 동시 칸 줄여라"(직접 끄지 않음). 사용자 12/01 01:12 원문: "cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행".
2. **기다리는 결과**: engine — 말 줄은 차례 49로 닫음(44~49 모두 같은 벽: 말로 전할 "남이 모르는 것"이 없음 · `7b90cbe`). 다음은 "함께 쳐야 먹히는 세계"(혼자 치면 피해 1/4 · 둘 이상 거의 동시에 쳐야 제대로 · 기본 꺼짐) 짓는 중 → 누구를 같이 칠지가 말할 까닭 · 무리 벌(①)로. insight에 다음 길 후보 청함. kkumteul은 engine 일을 돕는다.
3. **12/3(목) 08:00 ET Fable 한도 풀림** → 메인 둘을 Fable·high로 되돌릴지(11/30 결정은 Fable · 지금 Opus는 사용자 12/01 23:27 임시). 메인 교대 때 `wrap-spawn kkumteul … claude-fable-5-2 high`(메인 kill은 분류기가 막으면 사용자 한 줄 명령).
4. **사용자 브리핑 틀**: ①(규범)이 어디까지 섰나 + 말 실험. 첫 양성엔 "씨앗 하나 · 되풀이 전".
5. **결재창 규칙**: 추천 안 한 선택지마다 `반대 논거(research): …`가 있어야 hook 통과 → research에 먼저 받거나, 글로 묻는다.
6. **리서처 파일 커밋**: `R=.claude/worktrees/research; git -C $R diff | grep 비밀` → add 그 파일만 → commit → fetch → rebase origin/main → push HEAD:main.
7. **상주 세션 교대**: `tmux kill-session -t =<이름>` → `~/.claude/bin/wrap-spawn <이름> <폴더> <모델> <effort> [에이전트]` → 할 일 SendMessage. insight = `kkumteul-insight <레포> claude-opus-5-5 medium insight`(12/02 01:5x 교대함) · research = `kkumteul-research <레포>/.claude/worktrees/research claude-opus-5-5 high researcher`(12/02 08:1x 교대함 · 할 일: 두 열쇠 먹이의 모으는 신호 조건 · 냄새 표지 존중 조건 — insight 추천 둘의 근거). 메인 둘 폴더: kkumteul = `.claude/worktrees/night-2026-11-26` · engine = `.claude/worktrees/engine`. 메인 둘은 스스로 교대한다.
8. **여정 아티팩트 갱신**(https://claude.ai/artifact/EZUf6Mkz429VDmrkWddk3H · Version 23): 아직 안 넣음(몸 2.0·뇌 2.0·덤불 골짜기·영어 말·자기 모델 닫힘). read → `grep -n` → 필요한 줄만 바꾸기 → publish.
9. **원래 폴더(main 체크아웃) 맞추기**: 로컬에만 있는 커밋 · 남의 미커밋(`CLAUDE.md`·`.claude/agents/insight.md`·`sessions/handoff/kkumteul.md`). 원격판과 견준 뒤 `git reset --keep origin/main`. 이 역할의 인수인계 커밋은 로컬만(push 안 함).

## 결정 대기 (사용자)
- **(12/02 02:36 · 급함) 디스크 보관 기준** — ops-checkup 경고: 디스크 83%·86GB 남음, `runs/` 190GB(체크포인트 569개 177GB), ops 추산 약 4일 뒤 참. 추천 (가) 끝난 실행은 마지막 체크포인트 + 다른 판의 `--from` 출발점만 남김 → 약 99GB 비움 / (나) 찰 때마다 그때그때. 삭제는 규칙 A — "가"면 engine에 지울 목록부터 뽑게 해 보여 드린 뒤 지움. 사용자께 02:36에 물음 · 미답.
- (12/02 02:36 · 급하지 않음) 레포 `CLAUDE.md` "시작할 때 sessions/tasks.md 읽기"를 "자기 주제 줄만 grep"으로 + worktree도 원래 폴더 경로로(ops 제안 · 교대 276회/7일 · tasks.md 2.5만 자). 이전 결정과 충돌 없음 · 미답.
- (11/30 18:30 · 급하지 않음 · 기본=지금대로) 원래 폴더의 인수인계·메모리를 세션들이 쓸 수 있게 풀지.
- (급하지 않음) 반응 판 화면에 실제 판 덮어쓸지.

## 막다른 길
- 메인 세션 `tmux kill-session`은 분류기가 막음 → 사용자 한 줄 명령(kill 둘 && wrap-spawn 둘 && echo 저장됨).
- 다른 세션의 선택 창(한도 창 포함)에 키를 대신 넣기 = 사칭 → 사용자 판단 받고 교대로 푼다.
- 뜻 없는 신호 칸(world4~) · 덤불 관례·벌·공유지 · 욕구→자기 모델(옛 뇌, 씨앗 둘+잡음 변형) · 정보 몰아 주기로 말 쓰이게(차례 45·46) · 말하는 쪽만 배움(47) — 모두 약하게 없음. 세부는 status.md·archive.
- `cd X && git` → rule-guard가 막음, `git -C`로.

## 시작 때 확인
- `for s in kkumteul kkumteul-engine kkumteul-insight kkumteul-research; do tmux capture-pane -p -t =$s: | grep -v '^\s*$' | tail -4; done` — 일하는 중인지 · 한도 창인지
- `free -m | sed -n 2p; uptime; df -h / | tail -1; ps -eo pid,rss,etime,args --sort=-rss | grep kkumteul.run | head` — 자원·디스크·도는 판
- 끝난 것: 말 장치 `cc9c242` · 차례 47 `26cd653` · 차례 48 `73b3942`

## 교훈 (상황 → 찾을 곳)
- 붙여 준 다른 대화의 사실 주장 → status.md와 대조
- 지킴이가 같은 화면·숫자를 되풀이 → loop-guard 3번째에 cron 지우고 백그라운드 대기로(이번 세션 둘 다)
- "약하게 있음" 첫 양성은 자주 거둬짐(차례 45 싸움 648→44도 되풀이에서 우연) → "씨앗 하나 · 되풀이 전"
- 사용자 지시를 다른 세션에 옮길 때 → 원문을 붙이고 내 해석은 따로
- 두 갈래로 읽히는 지시 → 해석 한 줄 먼저, 세부는 물어서
