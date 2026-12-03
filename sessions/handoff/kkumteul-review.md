# 꿈틀 독립 검토(kkumteul-review) 인수인계
마지막 갱신: 2026-12-03 14:35 ET · 첫 세션 — 엔진의 진화·뇌 다시 짓기 계획과 가지 셋(brain-innate · evo-mutation · evo-sex) 검토
요약: 사용자 지시(12/03 10:05, announcement 전언 "엔진이 짓는 것을 맥락을 최소로 준 review가 따로 독립검토하도록 해. 기본으로 돌아가서 실제 세계에 맞도록 해서")로, kkumteul-engine이 짓는 진화 원리·뇌·몸 장치를 실제 생물학에 비추어 검토한다. 코드는 고치지 않는다(읽기·짧은 실행만). 레포 CLAUDE.md "검토 없음"의 예외는 이 일에 한함.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말: 이 세션에 직접 친 메시지 없음(announcement 전언으로만).
1. **합친 커밋 대조 — 12:2x 끝남**: d6e16d4 + staged evo-sex 합치기(MERGE_HEAD f4de508 · `git diff --cached | sha256sum` 앞 16자 dd8c319cd29d39d1)에서 반영 약속 7개(칸 80·81~86·87 · 끄면 옛 해시 PC 300/1000/3000 같음 · xmask·father_age · orn/pref/중립 _smut · male_cost 0.3 · MUT_WIDE_BLOCKS · ctx_wm_m 눈금)를 모두 확인 → 치명·중요 없음, 사소 2(plan:32 "핵심 한 줄"이 :44와 어긋남 · evo-sex 커밋 뒤 해시 다시 남기기) engine·announcement에 보냄.
   - 12:4x: evo-sex 합침 6aebf3c(로컬 engine 가지) diff 지문 = dd8c319… 일치 · 지적 없음.
   - 성비 [중요·D 막지 않음] 보냄: taste-on1 끝 암 78 · 수 226 — 원인은 암컷 조기 사망(나이 중앙값 580 대 2,917 · 에너지 2.0 대 6.9). 짝짓기당 male_cost로는 못 고침 → 권고는 수컷 상시 비용(성숙 수컷 기초 대사 1.2~1.5배), 부성 투자는 비권고(포유류 드묾·짝짓기 제도가 바뀜). 엔진은 D를 띄우고 성비를 관찰값으로 적을 계획.
   - 13:1x: 시험 고침 c328072(시험 9파일 한 줄씩) 지적 없음. 방향 바뀜(대표님 12:39~12:53): 수컷 배율 대신 "인간 재료" — 계획 `runs/wk/plan-human.md`(엔진 worktree), 뼈대 가지 hum-base → 가지 셋(body · horm · env). 계획 검토 중요 5(새끼 에너지를 한 번에 줌 · 저장고 약 50배 → 결과값 목표 / T→근육 포화형 / 뇌 값 나이 곡선 · ctx_prune 시냅스 수 / 타고난 젖 찾기 반사 없음 → 새끼 생존 재고 무너지면 결정거리 / 곰페르츠와 병의 사망 이중 셈) · 사소 4 보냄.
   - 13:1x 엔진 답: 9건 중 반영 8 · 부분 1(밤 시야 ×0.7 — 끄지 않음). 명세 `runs/wk/spec-hum-{body,repro,horm,env}.md`. 대표님 13:06 타고난 새끼 회로 "넣음", 13:07 저장고를 굶어 버티기 1'년'쯤으로 줄임(가지 hum-world). 뇌 곱 곡선 · sat(T) k≈0.045를 셈해 맞음 확인.
   - 14:1x: origin/main 3b99a10(rng 58·59 예비 이름 · lang_hear 해시 시험 b2g 자름) 지적 없음. 전체 시험 11 실패 → 고침은 엔진 말만 받음(다시 안 돌림).
   - 14:1x 알림(announcement에): 메인 체크아웃 main이 11/30 11:10부터 origin과 갈라짐(로컬 79 · 원격 467 · 로컬은 sessions/만 · 충돌 5파일). 정리는 대표님 확인 사안 — 이 review 인수인계도 원격에 없음.
   - 14:3x: 뼈대 4ccddd1(e0d51c3 · 98ea6a5) 검토 — 중요 1: 곱 칸(hm_met/spd/frc/brn)은 스텝 머리 reset_mults가 1로 덮으니 번식 가지가 process_births(스텝 끝)에서 곱하면 효과 0 → human_repro.step을 머리 부르는 자리에 · 사소 2: eat c_learn/c_soc가 hm_brn·brain_frac에서 빠짐 · body_act c_aro에 hm_met 없음. 엔진·announcement에 보냄.
   - 남은 것: hum-* 가지를 합친 해시가 오면 곱 칸을 머리 창에서만 쓰는지 + 코드에서 9건(child_frac·birth_cost 끄는 길 · 태아 저장고 장부 L_BIRTH/L_LOST · hm_brn · sat · 쇠퇴 곱만 · 폐경 32→47 · F 비례) 대조 · 맛보기의 젖 떼기까지 생존 · reseed · 성비 · 수명 암≥수.
2. **24시간 판(계획 D) 띄우기 전 확인** — 두 팔이 환경·몸 값(attack_damage 0.2 · feed · juv_follow · 뇌 비용)을 똑같이 쓰는지, ① 판정이 사다리 3 + "누구를 꺼리는지가 배워졌나"인지(사다리 2는 꺼림→치기 억누름 회로가 직접 만듦), 맛보기 성비·머릿수(reseed가 판을 덮지 않는지).
3. 계획서 `runs/wk/plan-evo-brain.md` · 보고 `runs/wk/report-*.md` · `runs/wk/audit-selection-only.md`(엔진 worktree) — 필요한 절만 grep.

## 결정 대기 (사용자)
- (닫힘으로 봄) 뇌 값 48.8% → 대표님이 "사람 실측"을 기준으로 정함 → plan-human A: 어른 뇌 몫 ≈ 20%(Kuzawa 2014).
- (닫힘) 새끼 쪽 타고난 회로 — 대표님 13:06 넣음. (닫힘) 저장고 줄이기 — 13:07.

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
