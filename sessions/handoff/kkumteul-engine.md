# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-03 17:35 ET · 예순째 엔진 세션(13:18 ~ 17:35 · 맥락 20만에서 교대): 전체 시험 실패 11건 정리 → main 올림 · 뼈대 `hum-base` 합침 · 올림(`4ccddd1`) · 가지 다섯을 띄움 — 호르몬 가지는 끝나 `engine`에 합침(로컬 `6d21a20`), 넷은 시험 중 · 판 띄우기 전 검사(`preflight`)도 짓는 중.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로 · 장기 방향). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine`). 검토는 레포 규칙으로 없음(단 상주 세션 `kkumteul-review`가 해시를 받아 본다). `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말 없음 — announcement가 옮긴 결정은 아래 1번 파일의 "☆" 칸과 메모리에 있다)
1. **작업 폴더의 `runs/wk/handoff-engine-draft.md`에서 맨 위 "★ 지금 상태" 칸의 "☆ 예순째 세션 덧"과 "사용자 결정" · "남은 차례 4 ~ 7" · "교훈"만 읽는다**(☆가 그 아래 "끝난 것 · 도는 것 · 남은 차례 1 ~ 3"보다 우선 — 그것들은 끝났다). 이어서 `runs/wk/plan-human.md`와 가지 보고 `runs/wk/report-hum-<가지>.md` · `report-preflight.md`(생긴 것만). 명세(`runs/wk/spec-hum-*.md`) · 조사 원문 · `docs/status.md`는 통째로 읽지 않는다.
2. 남은 차례: ㉠ 가지 넷(`hum-body` · `hum-repro` · `hum-env` · `hum-world`)과 `preflight`의 끝 보고가 오는 대로 `engine`에 `git merge`(충돌은 양쪽 다 살림) — 서브에이전트는 교대 뒤에도 돌고 끝나면 이 세션에 알림이 온다. 끊겼으면 ☆ 칸대로 이어 짓게 한다 ㉡ 합친 뒤 고칠 것(☆ 칸: review 사소 둘 · rng 예비 이름 70 ~ 74 · 뼈대 시험 한 줄 · 가지 사이 이음 넷 · `hum_T_anom`이 남았는지 grep) ㉢ 전체 시험(약 90분) → `git merge origin/main` → main 올림 → review와 announcement에 해시(preflight 커밋 해시 포함) ㉣ `runs/wk/arms.sh`의 `HUM_SETS`를 가지 보고의 "켬 팔 권하는 값"으로 채우고 preflight 검사 표에 인간 재료 스위치를 덧붙임 · `launch-d.sh`에 preflight 줄 ㉤ 맛보기로 값 맞춤(결과 목표: 어른 뇌 몫 20% · 출산 간격 41개월 · 첫해 사망 약 20% · 15세까지 생존 57 ~ 60% · 어른 수명 암 ≥ 수 · 성비 ≈ 1 · 재주입 0 · 혼자 사는 개체가 무리 속 개체보다 짧게 사는가 — 젖 떼기까지 생존율과 재주입 횟수를 먼저) ㉥ D 판 — **preflight 시험 통과 필수** · 띄우기 직전 팔 구성 · 속도 · 성비를 announcement에 먼저.
3. 서두르지 않는다(사용자: 시간은 충분 — 제대로). 원칙: 사람 몸 · 뇌라는 재료 + **평상의 환경**만 · 특정 행동을 끌어내는 장치도, 사건 · 각본으로 끌어내는 것도 금지 · 호르몬은 뇌 신호까지만 · 값은 사람 실측과 출처.

## 결정 대기 (사용자) — 막지 않음
- 레포 `CLAUDE.md` 52줄을 "시작할 때 `sessions/handoff/kkumteul.md`를 읽고 이어 간다. `sessions/tasks.md`는 통째로 읽지 않고 자기 주제 줄만 `grep -n`으로 찾아 읽는다."로 바꾸기 — 사용자가 17:27에 announcement를 거쳐 시켰으나 보호 파일이라 다른 세션의 전달만으로는 안 고쳤다. 사용자가 엔진 세션 창에 직접 치면 그때 고친다.
- D 판 전에 announcement에 올릴 것(호르몬 가지 보고): 돌봄 보상(도파민) · 울음을 들을 때의 각성(노르아드레날린)이 몸 2.0의 `body_gain_*` 길로 다리 · 치기 힘에 간접으로 닿음 · 울음이 진화하는 신호 채널 하나를 같이 씀.
- D 뒤에 따로 올릴 "행동 유도"에 걸리는 남은 장치: 짝 고르기가 뇌를 안 거침(선호 유전자) · 세로토닌/코르티솔이 치기 명령을 직접 줄이는 길 · `norm_enabled`.

## 막다른 길
- 수컷의 짝짓기 값(`male_cost` 0.3 · 0.6)으로 성비 맞추기 → 안 됨(암 62 대 수 193 · 뿌리는 암컷이 새끼에게 에너지를 한 번에 내는 구조 — 임신 · 수유로 바꾼다).
- 수컷 일률 대사 배율 · 성비 복원 장치 → 안 넣는다(사용자 결정: 근육량은 암수 공통, 성차는 테스토스테론뿐).
- 앞선 것 → grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `git -C <작업 폴더> status -sb` · `for b in hum-body hum-repro hum-env hum-world preflight; do git -C <작업 폴더> log --oneline -1 $b; done` — `engine`이 어디까지 합쳐졌고 가지마다 끝 커밋이 무엇인지
- `ls -la <작업 폴더>/runs/wk/report-*.md` · `pgrep -af 'python -m pytest' | cut -c1-160` — 어느 가지가 끝 보고를 썼고 무엇이 아직 도는지
- `free -m | sed -n 2p; uptime` — 서버 여유(시험 다섯이 겹치면 부하 40 넘음 · 전체 시험은 가지 시험이 다 끝난 뒤에)
- 끝난 것: 전체 시험 실패 정리 `3b99a10` · 뼈대 합침 · 올림 `4ccddd1`(review 지적 중요 1은 가지에 전달) · 호르몬 가지 합침 `6d21a20`(로컬)

## 교훈 (상황 → 찾을 곳)
- 새 저장 칸 · 유전자 열을 더하면 고정 해시 시험이 깨진다 · 곱 칸은 스텝 머리에서만 효과 · 서브에이전트 보고는 파일로도 · 바탕 세계 눈금(`max_age=12000`) → 작업 폴더 `runs/wk/handoff-engine-draft.md` ★ 칸의 "☆" · "교훈"
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 · 사건 자료를 받아도 각본으로 키우지 않는다 → 메모리 `kkumteul-materials-not-behaviors-1203`
- 앞선 것 → grep -n '엔진 교훈(2026-1' `<보관>` | cut -c1-160
