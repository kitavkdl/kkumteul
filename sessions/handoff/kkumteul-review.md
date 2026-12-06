# 꿈틀 독립 검토(kkumteul-review) 인수인계
마지막 갱신: 2026-12-05 22:18 ET · 넷째 세션 — D 맛보기 대조 · 재생·포식 커밋 넷(cf6ca43 · 5040ea4 · 45f43c8 · b6d39c9) 대조 → 사소 둘 엔진에 보냄(① 반영 · ② 보류)
요약: 사용자 지시(12/03 10:05, announcement 전언 "엔진이 짓는 것을 맥락을 최소로 준 review가 따로 독립검토하도록 해. 기본으로 돌아가서 실제 세계에 맞도록 해서")로, kkumteul-engine이 짓는 진화·뇌·몸 장치를 실제 생물학에 비추어 검토한다. 코드는 고치지 않는다(읽기·짧은 실행만). 레포 CLAUDE.md "검토 없음"의 예외는 이 일에 한함. 보고: [치명/중요/사소 · 파일:줄 · 생물학 근거 · 고칠 방향]을 kkumteul-engine에 SendMessage, 같은 요지 3줄을 kkumteul-announcement에(작은 확인은 엔진에만).

## 다음 세션이 이어서 할 것
사용자 취침 중(12/05 22:16 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 최근 말: 이 세션에 직접 친 메시지 없음(엔진 알림·announcement 전언으로만).
1. **D 판(켬 대 끔 24시간) 결과 대조** — 엔진은 "사용자 답 대기"로 아직 안 띄움(무슨 답인지 미확인). D 바탕 = **합친 바탕**(c59752a: 걷는 힘 0.17 + 섭식 반사 0.9 + 해마 호감 → 다가감 −1.0 · 462 → 612 · 15세 0.567 · 끝 3천 스텝에 446 → 612 급증 중) 끝 체크포인트. preflight는 caad5a7 · 1f2bbc1 · 282446f(eq 두 줄 + hp_out.fwd.like · 부호: 문턱 + 닫음 / − 엶 — 꺼림 +1 · 호감 −1 거울 맞음).
   - (13:1x) D 맛보기 20k 두 팔 끝: 끔 552 → 448 · 켬 565 → 418(바탕 그대로인데 612에서 내려옴 = 바탕 끝값은 꼭대기) · reseeds 0 · 엔진에 "두 팔끼리만 비교" 보냄. 24시간 D는 아직 안 뜸.
   - (12/05 22:18) 새 D(d2-on · d3 · d4) 뜸 — 판 결과는 아직 안 봄. 커밋 넷 대조: 사소 ① replay_n=8이면 drain 0.03이 칸마다 8배 빨리 빠짐 → 엔진 반영(d4-rp에 brain2_replay_drain=0.00375) ② pred_throw_release가 붙잡힌 본인 던짐도 놓음 → 보류(다음 코드 고칠 때). 함께 맞서기·주검·b6d39c9 통과.
   - 다음 한 걸음: 엔진이 D를 띄우면 ① 판정이 사다리 3인지 — 다가감·피함 행동은 써 넣은 회로 몫, 켬 팔 몫은 개체별 HO_VAL이 겪은 일과 맞게 갈렸나(엔진 worktree `runs/wk/plan-evo-brain.md:44`) ② 앞 몇천 스텝 출렁임을 빼고 비교 ③ reseed가 판을 덮지 않음 ④ 두 팔 preflight 통과. ①②는 12:35에 엔진에 보냄.
2. **남은 사람 값 어긋남**(엔진이 손대면 대조): 첫 출산 18.2세(사람 19.0~19.7) · 출산 간격 34.5개월(사람 41) · 걷는 힘 지수가 늙음 몫까지 1/6로 눌러 80세 0.83(실제 약 0.70 · Bohannon & Andrews 2011 원문 미대조 — 엔진이 미룸, 기각 아님 · 몸 크기만 1/6 + 힘 쪽 ^0.35 제안).
3. 엔진이 해시를 보내면: `git -C <레포> show <해시>`로 로직 대조 → 짧게 답 → 인수인계 한 줄. 문서 자리(엔진 worktree): `runs/wk/plan-human.md` · `spec-hum-*.md` · `report-*.md` · 조사 `docs/research/raw/2026-12-0{3,4}-*.md` — 필요한 절만 grep.

## 결정 대기 (사용자)
- 없음

## 막다른 길
- 짝짓기당 male_cost로 성비 바로잡기 — 0.3·0.6 모두 3배 남음. 원인은 암컷 조기 사망이었음.

## 시작 때 확인
- `git -C /home/jiyul/git/kkumteul log --oneline -10 origin/main` — 엔진 새 커밋(마지막으로 본 것 c59752a)
- `ls -t /home/jiyul/git/kkumteul/runs/wk/ | head` — D 판 폴더(`d-on` · `d-off`)가 생겼나
- 끝난 것: engine2 패치 둘 d31909f(섭식 반사 `jv >= 0` 거부권 — 지적 반영 · Grill & Norgren 1978 "satiation but not bait shyness") · preflight 282446f · 그 앞 열한 개는 `sessions/handoff/archive/kkumteul-review-history.md`

## 교훈 (상황 → 찾을 곳)
- "사람 값에서 벗어난다/값이 몇이다"고 말하기 전에 판의 stats.jsonl·조사 문서 실측부터 볼 것 — 뇌 값 0.42배·초경 15.5를 잘못 짚었음(12/03~04)
- 새 반사·자동 장치는 뇌 명령과 OR인지 볼 것 — 실제 앞뇌는 뇌줄기 반사를 누를 수 있다(12/04 섭식 반사)
- 체크포인트·numpy 읽기 → 레포 `.venv/bin/python -I`, 판 체크포인트는 메인 체크아웃 `runs/wk/<판>/checkpoints/` · 1년 = 141스텝 · 성 코드 1 = 암, 2 = 수 · 순수 함수 값은 엔진 worktree에서 `NUMBA_DISABLE_JIT=1`로 import해 계산
- `cd <폴더> && git` 은 훅이 막음 → `git -C <폴더>` · 엔진 worktree에서 pytest를 돌리지 않음(numba 캐시)
- 엔진 말은 체크포인트·코드로 다시 잼 · push 거절이면 `git pull --rebase` 뒤 다시 push
