# 꿈틀 독립 검토(kkumteul-review) 인수인계
마지막 갱신: 2026-12-04 09:28 ET · 셋째 세션 — engine2 패치 둘(걷는 힘 지수 · 섭식 반사) 커밋 전 대조 · 지적 보냄
요약: 사용자 지시(12/03 10:05, announcement 전언 "엔진이 짓는 것을 맥락을 최소로 준 review가 따로 독립검토하도록 해. 기본으로 돌아가서 실제 세계에 맞도록 해서")로, kkumteul-engine이 짓는 진화·뇌·몸 장치를 실제 생물학에 비추어 검토한다. 코드는 고치지 않는다(읽기·짧은 실행만). 레포 CLAUDE.md "검토 없음"의 예외는 이 일에 한함. 보고: [치명/중요/사소 · 파일:줄 · 생물학 근거 · 고칠 방향]을 kkumteul-engine에 SendMessage, 같은 요지 3줄을 kkumteul-announcement에(작은 확인은 엔진에만).

## 다음 세션이 이어서 할 것
0. 사용자 최근 말: 이 세션에 직접 친 메시지 없음(엔진 알림·announcement 전언으로만).
1. **D 판(켬 대 끔 24시간) 결과 대조** — D 전 확인은 다 끝남(caad5a7 preflight: 몸·환경·사람 값 22줄이 두 팔 공통 · 끔 팔은 뇌 회로·성선택·mut_model만 끔 · 1f2bbc1 초경 14.8 eq 줄 · d64b4da 오렉신 대조로 아이 피해 없음 확인). D 바탕 = 초경 판(dis-n0-sub-pub-20k) 끝 체크포인트.
   - 다음 한 걸음: 엔진이 D를 띄우면 ① 판정이 사다리 3 + "누구를 꺼리는지가 배워졌나"인지(사다리 2는 써 넣은 회로가 만듦 — 엔진 worktree `runs/wk/plan-evo-brain.md:44`) · reseed가 판을 덮지 않는지 · 두 팔 preflight 통과를 확인.
2. **남은 사람 값 어긋남**(엔진이 손대면 대조): 15세 생존 0.49~0.53(사람 0.57~0.60) · 첫 출산 18.1세(사람 19.0~19.7) · 출산 간격 가운데값 35개월(사람 41 — hum_fecund · 수유 곱을 굳힌 뒤 다시 봄).
3. **engine2 패치 둘 커밋 대조**(12/04 커밋 전 diff로 지적 보냄): ㉠ 중요 — `body_jaw_reflex`가 뇌 턱 명령과 OR(body.py:543)라 뇌 거부권 없음 · 바탕에 spoil + hum_spoil_sick 켜져 있어 상한 먹이 회피를 덮음(Grill & Norgren 1978 = 대뇌 떼면 bait shyness 사라짐 → 온전한 뇌는 막을 수 있음) · 고칠 방향 편향/거부 문턱/상한 먹이 제외 ㉡ 사소 — `hum_walk_exp`가 hm_frc 전체에 걸려 80세 0.83(실제 약 0.70 · 원문 미대조) · 몸 크기만 1/6 권함(5세 0.83 = Voss 0.82 맞음). 커밋 해시가 오면 반영 여부 확인.
4. 엔진이 해시를 보내면: `git -C <레포> show <해시>`로 로직 대조 → 짧게 답 → 인수인계 한 줄. 문서 자리(엔진 worktree): `runs/wk/plan-human.md` · `spec-hum-*.md` · `report-*.md` · 조사 `docs/research/raw/2026-12-0{3,4}-*.md` — 필요한 절만 grep.

## 결정 대기 (사용자)
- 없음

## 막다른 길
- 짝짓기당 male_cost로 성비 바로잡기 — 0.3·0.6 모두 3배 남음. 원인은 암컷 조기 사망이었음.

## 시작 때 확인
- `git -C /home/jiyul/git/kkumteul log --oneline -10 origin/main` — 엔진 새 커밋(마지막으로 본 것 d64b4da)
- `ls -t /home/jiyul/git/kkumteul/runs/wk/ | head` — D 판 폴더(`d-on` · `d-off`)가 생겼나
- 끝난 것: 갓난이 고침 2cecd4a · birth_gift/juv_solid d9d1269 · hum_fecund b39cf7c · gate_req/orexin a1a2a3c · 병 da11744 · 불임기 d51343e · preflight caad5a7 — 모두 지적 반영 또는 없음. 세부는 `sessions/handoff/archive/kkumteul-review-history.md`

## 교훈 (상황 → 찾을 곳)
- "사람 값에서 벗어난다/값이 몇이다"고 말하기 전에 판의 stats.jsonl·조사 문서 실측부터 볼 것 — 뇌 값 0.42배·초경 15.5를 잘못 짚었음(12/03~04)
- 체크포인트·numpy 읽기 → 레포 `.venv/bin/python -I`, 판 체크포인트는 메인 체크아웃 `runs/wk/<판>/checkpoints/` · 1년 = 141스텝 · 성 코드 1 = 암, 2 = 수
- `cd <폴더> && git` 은 훅이 막음 → `git -C <폴더>` · 엔진 worktree에서 pytest를 돌리지 않음(numba 캐시)
- 엔진 말은 체크포인트·코드로 다시 잼 · push 거절이면 `git pull --rebase` 뒤 다시 push
