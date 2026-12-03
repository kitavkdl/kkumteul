# 꿈틀 독립 검토(kkumteul-review) 인수인계
마지막 갱신: 2026-12-03 12:08 ET · 첫 세션 — 엔진의 진화·뇌 다시 짓기 계획과 가지 셋(brain-innate · evo-mutation · evo-sex) 검토
요약: 사용자 지시(12/03 10:05, announcement 전언 "엔진이 짓는 것을 맥락을 최소로 준 review가 따로 독립검토하도록 해. 기본으로 돌아가서 실제 세계에 맞도록 해서")로, kkumteul-engine이 짓는 진화 원리·뇌·몸 장치를 실제 생물학에 비추어 검토한다. 코드는 고치지 않는다(읽기·짧은 실행만). 레포 CLAUDE.md "검토 없음"의 예외는 이 일에 한함.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말: 이 세션에 직접 친 메시지 없음(announcement 전언으로만).
1. **합친 커밋 대조** — 새 엔진 세션이 가지 셋을 engine 가지에 합쳐 시험 중. 해시가 오면 `git -C .claude/worktrees/engine log` 로 읽고, 아래 "엔진이 반영하겠다고 한 것"이 코드에 실제로 있는지 하나씩 대조 → [치명/중요/사소 · 파일:줄 · 생물학 근거 · 고칠 방향]으로 kkumteul-engine에 SendMessage, 같은 요지 3줄을 kkumteul-announcement에.
   - 반영 약속: 실수 설정 칸 번호 정리(P_FEED_G_INIT 80 · P_MUT_* 81~86 · N_FP 87 + tests/test_evo_merge.py) · 끄면 옛 해시(작은 세계 1,200스텝 출생 > 20 · PC 끝 체크포인트 300/1,000/3,000스텝 옛 대 새, 출생 수 찍음) · `_inherit_par`에 b2_xmask · father_age(아비 배율) · mut_model=1이면 orn · pref · 중립 표지도 μ·라플라스 · 켬 팔 male_cost 0.3(성비가 여전히 수컷 2배 넘으면 0.6) · 눈금 B/3은 am_out · hp_out · soc_out만(`MUT_WIDE_BLOCKS`).
   - 내가 덧붙였고 답 없음: ctx_wm_m 눈금 = brain2_ctx_wm_sigma(좁히면 바닥 0.1로 떨어짐).
2. **24시간 판(계획 D) 띄우기 전 확인** — 두 팔이 환경·몸 값(attack_damage 0.2 · feed · juv_follow · 뇌 비용)을 똑같이 쓰는지, ① 판정이 사다리 3 + "누구를 꺼리는지가 배워졌나"인지(사다리 2는 꺼림→치기 억누름 회로가 직접 만듦), 맛보기 성비·머릿수(reseed가 판을 덮지 않는지).
3. 계획서 `runs/wk/plan-evo-brain.md` · 보고 `runs/wk/report-*.md` · `runs/wk/audit-selection-only.md`(엔진 worktree) — 필요한 절만 grep.

## 결정 대기 (사용자)
- [중요-A] 뇌 값이 쉬는 대사의 48.8%(엔진이 잰 값 · 척추동물 2~8%, Mink 1981) → 두 팔 공통으로 5~10%로 낮출지. announcement가 사용자에게 올림 · 미답. 손잡이: brain_cost 0.006 · plast_cost 0.002(--set).

## 막다른 길
- 없음

## 시작 때 확인
- `git -C .claude/worktrees/engine log --oneline -8` — 합친 커밋이 올라왔나
- `git branch --list brain-innate evo-mutation evo-sex` — 가지 셋(합치기 전 검토는 `git diff e638be8..<가지> -- kkumteul/`)
- 끝난 것: 계획 검토(중요 7 → 반영 8·부분 2·기각 1) · brain-innate·evo-mutation 검토(중요 3) · evo-sex 검토(중요 2) · e638be8 속도 고침 지적 없음

## 교훈 (상황 → 찾을 곳)
- 체크포인트·numpy 읽기 → 레포 `.venv/bin/python -I`(시스템 python3엔 numpy 없음), 판 체크포인트는 메인 체크아웃 `runs/wk/<판>/checkpoints/`
- `cd <폴더> && git` 은 훅이 막음 → `git -C <폴더>`
- 엔진 말(예: "칸이 전부 같음")은 숫자로 다시 잼 — 이번에 2,778칸 중 90칸은 달랐음
