# 꿈틀 인수인계
마지막 갱신: 2026-12-02 18:52 ET · **꿈틀 무기한 중지**(사용자 18:48 · announcement 전언) — wrapbo로 보관 · 이 세션 유닛 · 백그라운드 없음 · 순간이동 웅덩이는 짓다 멈춤(로컬 WIP)
요약: 세계 시뮬레이션 꿈틀(공개 레포 — 글에는 "사용자"). 최종 목표 셋은 순서대로(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 · `CLAUDE.md`). 이 세션(`kkumteul`)은 본판 일을 `kkumteul-engine`과 겹치지 않게 돕는 자리였다(engine이 맡긴 조각을 짓고 읽음 · 판정 기록 · status는 engine 몫). 작업 가지 `night/2026-11-26-kkumteul` · 작업 폴더 `.claude/worktrees/night-2026-11-26`. 커밋하면 `git -C <작업 폴더> fetch origin` → `merge origin/main` → `push` → `push origin HEAD:main`(`cd <폴더> && git`은 훅이 막는다). 원래 폴더(main)는 origin/main과 갈라져 있다 — 거기서 push하지 않는다. 인수인계는 두 폴더에 같은 내용. `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(통째로 읽지 않고 `grep -n` · 두 폴더 판이 달라 각각 덧붙인다). 파이썬은 원래 폴더의 `.venv/bin/python`.
운영 규칙(전문 #BD2): ① 사용자와는 announcement로만 ② 검토 없음 · 판정 느슨하게 ③ 엔진 코드는 서브에이전트 하나에 명세로 ④ 자원: `uptime; free -g` — 부하 10 이상 · 여유 3GB 미만이면 기다린다(12/02 18:33 smoke 둘을 여유 3GB에서 띄웠다가 engine 판 둘 위에 겹쳐 1.7GB까지 떨어짐 — announcement 경고) · 전체 pytest 안 돌림.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없다 · 중계 원문):
- (12/02 18:48) "꿈틀은 일단 무기한 중지다. 실제를 충실히 본뜬 세계 (하나? 두개? 어떻게 생각해?)를 한 일주일 돌려보는걸로 할게. 세팅한 이후에는 이 세션(announcement)만 남기고 일단 하던작업이랑 세션들 다 wrapbo하고 종료해줘." → 처리됨(이 세션 wrapbo · 일주일 판은 engine이 띄움)
1. **사용자가 다시 열 때까지 일 없음.** 다시 열면 announcement가 정한 일부터 받는다.
2. 짓다 만 것 — **순간이동 웅덩이**(㉠ 엉뚱 · engine이 고름 · insight 후보 3번): 로컬 가지 `portal` 커밋 `8b4e7e6`(WIP · 시험 안 돌림 · push 안 함) · 폴더 `.claude/worktrees/agent-ad94969111a30d627`. 명세: `portal_n`(0 끔 · 계획 5) · `portal_r` · `portal_cool` · 웅덩이에 들면 다른 웅덩이 가장자리로(위치만 · rng 새 용도 맨 뒤) · 웅덩이는 보이고 순간이동은 알리지 않음 · 사건 `events/portal_*.bin`(스텝 · 개체 · 나간/든 웅덩이 · 20스텝 안 맞았나). 이을 때: 꺼짐 비트 같음 · 장부 · 새 시험만 돌리고 engine 가지에 맞춘다.
3. 스위치만으로 되는 실제 본뜨기 후보(기록): ㉮ 계절 세계 = `season_enabled` + `autumn_len 400 · autumn_mult 2` + `spoil_enabled` + `huddle_enabled`(겨울 추위가 몸 체온 감각 `temp_ref`로 들어감 · a-w10은 `n_spare_in 136`이라 확장 크기 조건 넘음) ㉯ 사냥 세계 = `prey_enabled` + `carry_enabled`(+`prey_bite`). 둘 다 a-w10 끝에서 branch해 43스텝까지 오류 없음 — memcap 2GB 상한에 걸려 200스텝은 못 채움.
4. 읽는 동안 끄는 읽기의 함정 · 띄우는 틀 · 읽기 도구 목록 → `grep -n '#BJ1\|#BK1' <보관>`.

## 결정 대기 (사용자)
- 없음.

## 막다른 길
- 덤불 골짜기에서 씨앗 하나짜리 팔의 침 수 견줌 → 치는 소수 계통의 흥망에 떠돈다(차례 36). 넓은 세계에서 "거듭 만남" → 짝이 다시 안 만난다. 더미 · 덤불 U 줄 → 닫힘. ② · ③을 ①보다 먼저 노리기 · 관습 · 신호 맞추기를 성과로 올리기 → 안 한다. 그 밖 → #BD2.

## 시작 때 확인
- `systemctl --user list-units --type=service --state=running --no-legend | grep -i 'portal\|need\|com-'` — 이 세션 유닛이 남았나(일주일 판은 engine 것)
- `git -C . fetch -q origin; git -C . rev-list --left-right --count HEAD...origin/main` — 뒤 수가 있으면 merge
- `git -C .claude/worktrees/agent-ad94969111a30d627 log --oneline -1` — 웅덩이 WIP가 남았나

## 교훈 (상황 → 찾을 곳) — `sessions/handoff/archive/kkumteul-history.md`
- 여유 메모리가 기준선(3GB) 딱일 때는 짧은 branch 시험도 띄우지 않는다(memcap이 상한을 여유만큼 줄여 시험도 죽고 남의 판도 위협) → grep -n '#BK1' <보관>
- 정수 · 실수 설정 칸을 더하면 칸 수 고정 시험을 같이 고친다 · 유전자 처음 값은 `--set`으로 안 꺼진다 · 한 짝만 읽고 판정을 보내지 않는다 → grep -n '#BJ1\|#BH1\|#BG1\|#BD2' <보관>
