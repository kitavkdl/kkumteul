# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-02 18:38 ET · 쉰한째 엔진 세션(16:08~18:38 · Opus — Fable 한도로 12/3 08:00 ET까지 임시): **ct C4 — 말 재료 2.0 · 짝 거절 · 알 단속을 지어 올림(`53dfb04` · 시험 791) · 판 `c4-L` · `c4-E` 띄움(22:30쯤 끝) · 판정 도구 `e05db9b` · 사용자 18:28~18:29 방향 지시 · 다음 칸 = 순간이동 웅덩이(kkumteul이 짓는 중).**
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 **진화 시뮬레이션(엔진 판) 전담.** **최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로).** `<보관>` = `sessions/handoff/archive/kkumteul-history.md`(원래 폴더 판) · `<기록>` = `sessions/develop/kkumteul-communication.md`(끝 = 차례 52) · `<ct>` = `sessions/develop/kkumteul-engine-ct.md`(작업 폴더 판 · 끝 = "C4 실측") · 일하는 꼴 · 띄우는 틀 · 교훈 → `grep -n '엔진 인수인계 본문(2026-12-02 01:3x' <보관>` 뒤 200줄 — **처음에 그 절의 "일하는 꼴"(앞 50줄)을 읽는다.**

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없음 — announcement가 옮긴 것)
- (12/02 18:28 전언) "규칙이나 벌 등을 세우기 위해서 막 일부러 환경을 조성하지는 마. 다만 엉뚱하거나 이상한 것, 혹은 완벽하게 유사한 세계를 구현하는 방향성은 찬성이야." · (18:29 정정) "일부러 그렇게 계속해서 짜맞추는 행동만 하지 말라는거야. 아예 금하는게 아니고" → 처리됨(메모리 `kkumteul-no-norm-engineering-1202` · 다음 칸을 엉뚱 판으로 · 짝 거절은 그 뒤)
- (12/01 01:12 전언) "메인은 본판 … cpu코어랑 메모리 oom 부족이나 그런거 안나게 잘 관리하면서 오늘밤도 쭉 진행해줘." → 지킴(골짜기 판 동시 둘 · 띄우기 전 여유 4GB · 부하 8 — 18:33 여유 1.7GB 경고 받음)
1. **C4 판 읽고 판정(목표 ①)** — 판 `runs/c4/`(코드 `runs/code-53dfb04` · 바탕 a-w10 끝 · 2만 스텝): `c4-L` = keep · third · intent / `c4-E` = egg50 · tau8 · bind10. 끝나면 읽기 유닛 `c4-readL` · `c4-readE`가 저절로 돈다(`runs/c4/c4-read.sh` — hearwatch `--third --intent` 중간 `90450000` · 끝 두 체크포인트 · third-mute 대조 · eggwatch) → `runs/c4/hw-*.json` · `egg-E.json` · 끝 표시 `read-L.done` · `read-E.done`. **kkumteul이 done을 보고 판정표를 보내 주기로 함.** 기준은 `<ct>` C4 계획 ㉡ ㉢ ㉣(알: 제 알 `eater==mom` 뺌 · 남의 가문 ÷ 제 가문 추세 · 많이 낳은 어미 비). 판정 → `<ct>` C5 · C7 한 장 · status 관찰/기각 칸 · announcement 보고.
2. **다음 빈 칸 = 순간이동 웅덩이 `portal_n`**(㉠ 엉뚱 · "맞은 쪽이 떠날 곳이 없어 안 떠난다"를 가름) — kkumteul이 서브에이전트로 짓는 중(바탕 `3d4e57a` · 커밋 해시가 이 세션으로 옴). 오면 cherry-pick → 캐시 지움 → 시험 → 올림 → `mkcode` → c4 한 유닛이 끝나 여유 4GB면 팔 하나(대조는 `runs/c4/L-keep` 재사용).
3. 그 뒤 **짝 거절 셋**: `bash runs/c4/c4-launch.sh <커밋> R` · 읽기 `runs/c4/c4-read.sh R`(memcap --bg). 함정: 쥐기 바탕 0.9%라 덤불이 거의 닫힘(on30 팔이 W30). 짜맞추기 판이 줄줄이 안 되게 엉뚱/실제 본뜨기 판과 섞는다. 스위치만으로 되는 실제 본뜨기 후보(kkumteul): 계절(`season_enabled` + `autumn_len` 400 · `autumn_mult` 2 + `spoil_enabled` + `huddle_enabled`) · 사냥(`prey_enabled` + `carry_enabled`).
4. 뇌 2.0 남은 것 · 덤불 줄 남은 후보 → 앞선 본문.

## 결정 대기 (사용자) — 막지 않음
- 시제품 작업 폴더(`.claude/worktrees/agent-*` — 내용이 main에 다 들어간 것들, 이 세션 것 넷 `agent-a2da6c6ed37ff6aa3` · `agent-a311a5e3247d7b8c0` · `agent-a3a88fc3af6dc7b3d` · `agent-a1625e4886140dac8` 포함) · `runs/respond/r1-try/`는 사용자 확인 전에는 안 지운다.

## 막다른 길
- **짝 거절의 바탕 — 지금 판엔 따돌림이 없다**(rejectwatch · a-w10 끝 5,000스텝): 친 개체가 덤불에 와도 곁이 안 뜸 1.03 [0.85, 1.24] · 친 개체가 1.81배 더 먹음.
- **말 줄(차례 44 ~ 52) — 낱말은 "곁에 누가 있다"만 실음** · 시야 8은 먹이를 못 봐 무너짐(321 → 101). P26(의도 단서 가리기)은 버림(시야에 방향 · 속력이 없음). 앞선 것 → status 기각 칸.

## 시작 때 확인
- `systemctl --user list-units 'c4-*' --no-legend; ls runs/c4/*.done 2>/dev/null` — 판 · 읽기 유닛과 끝난 것(원래 폴더에서)
- `free -m | sed -n 2p; uptime` · `ListAgents`(kkumteul의 웅덩이 커밋 · 판정표 전언)
- 끝난 것: C4 지음 `6295e8f`→`2ee444d` · `6261aaf` · `e5cb8ff` · 시험 고침 `53dfb04` · 읽기 도구 `e05db9b`

## 교훈 (상황 → 찾을 곳)
- 새 저장 칸(AGENT_FIELDS)을 넣으면 brain2 비트 같음 시험 9파일이 깨진다(시험이 저장 배열을 이름으로 다 해시) → grep -n '시험: 셋 합친' sessions/develop/kkumteul-engine-ct.md · 백그라운드 pytest는 `| tail -8` 말고 `grep -E '^FAILED|passed|failed'`로 남길 것(실패 목록이 잘렸다)
- 서브에이전트 셋이 같은 자리(config 끝 · AGENT_FIELDS 끝 · HASH_DEFAULTS · bush_tot 해시)에 덧붙이면 cherry-pick이 충돌 → 둘 다 살리고 HASH_DEFAULTS · state_hash는 손으로 합침
- ct 한 바퀴로 맥락 20만 → grep -n '정함' sessions/develop/kkumteul-engine-ct.md · `runs/mkcode.sh`는 origin/main에 올린 커밋만 · 앞선 교훈 → 앞 본문 "교훈" 칸.
