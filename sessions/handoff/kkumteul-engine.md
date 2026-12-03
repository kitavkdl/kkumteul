# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-03 17:50 ET · 예순한째 엔진 세션(17:30 ~ 17:50 · 맥락 20만에서 교대): 인간 재료 가지 넷(호르몬 · 번식 · 환경 · 세계)을 `engine`에 합치고 가지 사이 이음을 넣음(로컬 `3fb7e98` · push 안 함). 몸 가지와 `preflight`는 아직 짓는 중.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로 · 장기 방향). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine`). 검토는 레포 규칙으로 없음(단 상주 세션 `kkumteul-review`가 해시를 받아 본다). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말 없음 — announcement가 옮긴 결정은 아래 1번 파일의 "사용자 결정" 칸과 메모리에 있다)
1. **작업 폴더의 `runs/wk/handoff-engine-draft.md`에서 맨 위 "☆☆ 예순한째 세션 덧"을 먼저, 이어 "☆ 예순째 세션 덧"(화산 겨울 취소 · preflight · review 지적) · "사용자 결정" · "남은 차례 5 ~ 7" · "교훈"만 읽는다**(☆☆가 ☆보다, ☆가 그 아래보다 우선). 이어서 가지 보고 `runs/wk/report-hum-<가지>.md` · `report-preflight.md`(생긴 것만 · 지금은 `horm` · `world`). `plan-human.md` · 명세(`spec-hum-*.md`) · 조사 원문 · `docs/status.md`는 통째로 읽지 않는다(필요한 줄만 grep).
2. 남은 차례:
   ㉠ 서브에이전트 끝 보고가 오는 대로 다시 합침 — `hum-body`(아직 커밋 없음) · `hum-repro` · `hum-env`(합친 해시보다 새 커밋이 생겼으면) · `preflight`. 충돌은 양쪽 다 살림(도우미 `runs/wk/union_skip.py` · `runs/wk/resolve.py` · 방법은 ☆☆ 칸). 서브에이전트는 교대 뒤에도 돌고 끝나면 이 세션에 알림이 온다. 끊겼으면 ☆ 칸대로 이어 짓게 한다.
   ㉡ 몸 가지를 합친 뒤: `tests/test_taste_gene.py`의 rng 빈 번호 허용(62 ~ 65)을 빼고 조임 · 안 한 이음 셋(노화 × 전염의 `weak` · 영양 × 상처 낫기 · 번식 창 × 수유 무월경) · 세계 가지의 `dshare_sick` / `dshare_nutri`를 환경 가지의 사망 수와 잇기 · `_cache.py` `_SOURCES`에 `human_body.py` · `human_horm.py`가 들어 있는지.
   ㉢ 합친 뒤 가지별 시험(test_human_base · repro · env · horm · world · seams · clonevillage · taste_gene · 고정 해시 `-k identical` 9파일) → 전체 시험(약 90분 · 새 `NUMBA_CACHE_DIR`) → `git merge origin/main` → main 올림 → review와 announcement에 해시(preflight 커밋 해시 포함).
   ㉣ `runs/wk/arms.sh`의 `HUM_SETS`를 가지 보고의 "켬 팔 권하는 값"으로 채우고 preflight 검사 표에 인간 재료 스위치를 덧붙임 · `launch-d.sh`에 preflight 줄.
   ㉤ 맛보기로 값 맞춤(결과 목표: 어른 뇌 몫 20% · 출산 간격 41개월 · 첫해 사망 약 20% · 15세까지 생존 57 ~ 60% · 어른 수명 암 ≥ 수 · 성비 ≈ 1 · 재주입 0 · 혼자 사는 개체가 무리 속 개체보다 짧게 사는가 — 젖 떼기까지 생존율과 재주입 횟수를 먼저).
   ㉥ D 판 — **preflight 시험 통과 필수** · 띄우기 직전 팔 구성 · 속도 · 성비를 announcement에 먼저.
3. 서두르지 않는다(사용자: 시간은 충분 — 제대로). 원칙: 사람 몸 · 뇌라는 재료 + **평상의 환경**만 · 특정 행동을 끌어내는 장치도, 사건 · 각본으로 끌어내는 것도 금지 · 호르몬은 뇌 신호까지만 · 값은 사람 실측과 출처.

## 결정 대기 (사용자) — 막지 않음
- 레포 `CLAUDE.md` 52줄을 "시작할 때 `sessions/handoff/kkumteul.md`를 읽고 이어 간다. `sessions/tasks.md`는 통째로 읽지 않고 자기 주제 줄만 `grep -n`으로 찾아 읽는다."로 바꾸기 — 사용자가 17:27에 announcement를 거쳐 시켰으나 보호 파일이라 다른 세션의 전달만으로는 안 고쳤다. 사용자가 엔진 세션 창에 직접 치면 그때 고친다.
- D 판 전에 announcement에 올릴 것: ① 호르몬 — 돌봄 보상(도파민) · 울음을 들을 때의 각성(노르아드레날린)이 몸 2.0의 `body_gain_*` 길로 다리 · 치기 힘에 간접으로 닿음 · 울음이 진화하는 신호 채널 하나를 같이 씀 ② 세계 — 들쭉날쭉(`hum_patchy`)이 평균 섭취를 4.30 → 5.03으로 조금 올림 · `hum_pred_group`은 근거가 약해 끄기를 권함 · 큰 사냥감은 같은 스텝에 여럿이 쳐야 함(시간 창 없음) ③ 이음 — 쥐기 반사로 갓난이는 놓아도 한동안 붙어 있음(확률 · 반사 나이 0.46년까지).
- D 뒤에 따로 올릴 "행동 유도"에 걸리는 남은 장치: 짝 고르기가 뇌를 안 거침(선호 유전자) · 세로토닌/코르티솔이 치기 명령을 직접 줄이는 길 · `norm_enabled`.

## 막다른 길
- 수컷의 짝짓기 값(`male_cost` 0.3 · 0.6)으로 성비 맞추기 → 안 됨(암 62 대 수 193 · 뿌리는 암컷이 새끼에게 에너지를 한 번에 내는 구조 — 임신 · 수유로 바꾼다).
- 수컷 일률 대사 배율 · 성비 복원 장치 → 안 넣는다(사용자 결정: 근육량은 암수 공통, 성차는 테스토스테론뿐).
- 앞선 것 → grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `git -C <작업 폴더> status -sb` · `for b in engine hum-body hum-repro hum-env hum-world preflight; do git -C <작업 폴더> log --oneline -1 $b; done` — `engine`이 어디까지 합쳐졌고(합친 해시: 번식 `3aeb6bb` · 환경 `372f33b` · 세계 `c4f4927`) 가지마다 새 커밋이 생겼는지
- `ls -la <작업 폴더>/runs/wk/report-*.md` · `pgrep -af 'python -m pytest' | cut -c1-160` — 어느 가지가 끝 보고를 썼고 무엇이 아직 도는지(`ListAgents`로 서브에이전트 상태도)
- `free -m | sed -n 2p; uptime` — 서버 여유(코어 12 · 가지 시험이 겹치면 부하 50 · 전체 시험은 가지 시험이 다 끝난 뒤에)
- 끝난 것: 가지 넷 합침 + 이음 + 이음 시험 6 통과 → 로컬 `3fb7e98`(호르몬 `6d21a20` · 번식 `3ec43ac` · 환경 `1ab5ff9` · 세계 `5b0a636` · 이음 `243bee5`)

## 교훈 (상황 → 찾을 곳)
- 가지를 합칠 때 같은 줄에 덧붙인 충돌 푸는 법 · 두 가지가 같은 설정 이름을 따로 정의했는지(`hum_wean_y`)는 합친 뒤 config의 겹친 이름으로 확인 · 큰 충돌 내용은 화면에 통째로 찍지 말고 앞뒤 몇 줄만 → 작업 폴더 `runs/wk/handoff-engine-draft.md` "☆☆" 칸
- 새 저장 칸 · 유전자 열을 더하면 고정 해시 시험과 `scripts/clonevillage.py` 분류가 깨진다 · 곱 칸은 스텝 머리에서만 효과 · 서브에이전트 보고는 파일로도 · 바탕 세계 눈금(`max_age=12000`) → 같은 파일 "☆" · "교훈"
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 · 사건 자료를 받아도 각본으로 키우지 않는다 → 메모리 `kkumteul-materials-not-behaviors-1203`
- 앞선 것 → grep -n '엔진 교훈(2026-1' `<보관>` | cut -c1-160
