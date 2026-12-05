# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-04 21:27 ET · 여든넷째 엔진 세션(12/04 20:15 ~ 21:27 · 맥락 20만에서 교대): 시야 스위치 올림(`92b1585` · 전체 시험 149개 파일 통과) · 맛보기 켬 팔 띄움 · 상구 꺼짐 확인 → 상구 켠 측정까지 보고 구경꾼 벌 줄 닫음 확정 · "켬 팔만 싸움이 준 까닭" = 회로 묶음의 직접 효과 · 옛 판 중간 체크포인트 10.8GB 지움 · 재부팅 대비(`resume-d.sh`).
**맥락 당부(announcement 12/04 19:29)**: 로그 · 판 출력 · 다른 세션의 원본 출력 · 큰 파일 · 전체 시험 출력은 필요한 줄만 `grep`으로 보거나 서브에이전트에 맡긴다. 본 세션에는 결정 · 코드 수정 · 보고만.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage · 시각은 `date`로 찍는다). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine` · push는 `git push origin HEAD:main` — 거절되면 fetch · merge 뒤 다시). 검토는 레포 규칙으로 없음. `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(답할 말 없음)
1. **★ 재부팅됐는지부터(`uptime -s` — 사용자가 12/04 밤 VM을 재부팅한다고 함 · 메모리 17 → 19GB · 21:27까지는 아직)**: 재부팅됐으면 D 두 팔 · 맛보기 · 지킴이가 다 꺼져 있다(저절로 안 살아남). 판은 종료 신호에 그 스텝 체크포인트를 쓰고 끝난다.
 - 확인: `for a in on off; do ls <레포>/runs/wk/d-$a/checkpoints | grep 'npz$' | tail -2; tail -1 <레포>/runs/wk/d-$a/stats.jsonl | cut -c1-40; done` — 10만 배수가 아닌 이름이 있으면 종료 때 저장된 것. 없으면 마지막 10만 배수(21:24에 켬 90800000 · 20:32에 끔 90900000)에서 잇는다 — 잃은 스텝을 센다.
 - 이어 띄우기(작업 폴더 · available 4GB 이상에서만 뜸 · 코드 사본 `code-a85b7a3` · 설정은 판 폴더 것): `bash runs/wk/resume-d.sh on && bash runs/wk/resume-d.sh off && echo 띄움`(사본에서 30스텝 검증함). `done`이 있어 멈추면 판은 끝난 것이 아니니 `done`을 지우고 다시. 캐시가 안 맞으면(CPU 구성이 바뀜) 첫 컴파일 23분.
 - 맛보기가 덜 끝났으면: `kkumteul.run resume --run <레포>/runs/wk/taste-vis-on-20k`(`branch.sh`와 같은 환경 — `PYTHONPATH`=작업 폴더 · 캐시 `runs/nbc-m18` · memcap 4G).
 - announcement에 한 줄: 두 팔이 어느 스텝에서 이어졌는지 · 잃은 스텝 · available. engine2에도 알림(그쪽 러너 · 대기 스크립트는 engine2 몫).
2. **★ 시야 맛보기 읽기**: 켬 팔 = 유닛 `kk-taste-vis-on-20k` · `<레포>/runs/wk/taste-vis-on-20k`(21:13 띄움 · D 켬 90700000에서 2만 스텝 · `vision_fov=3.49 vision_fovea=0.0471 body_face_ecc=0.262` · 21:46쯤 끝). 끔 팔 = 도는 D 켬 판의 같은 구간. 읽기: `python runs/wk/lifetable.py <레포>/runs/wk/taste-vis-on-20k 0 20000` 대 `… <레포>/runs/wk/d-on 80779 20000` + 두 `stats.jsonl`의 인구 · 굶음 · 침. → status 관찰 칸 → announcement에 숫자(생애 값이 버티는지 · 무엇이 달라졌는지). 완료 기준: 숫자 보고. 판이 도는 동안 작업 폴더의 커널 코드는 안 고친다. D 바탕은 안 건드린다.
3. **D 판 지킴이를 다시 건다**: `bash runs/wk/watch-d.sh 1300`을 세션의 백그라운드 줄로. available 1GB 아래면 멈추고 보고. 판을 멈추거나 설정을 바꾸는 일은 먼저 보고.
4. **작업 폴더의 `runs/wk/handoff-engine-draft.md` 3-1 · 3-2를 읽는다(10KB 안쪽 유지 · 밀려나는 것은 `runs/wk/handoff-engine-archive.md` 끝에)**.
5. announcement 답 대기(막지 않음 · 21:09 · 21:26 보고): 상구를 다음 D에 켤지(아래 결정 대기) · "어느 회로가 치기를 누르는지" 스위치 하나씩 끄는 판(사용자가 원하면 engine2가 돌림).
6. 원칙: 서두르지 않는다 · 사람 몸 · 뇌라는 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 · 사건 · 각본 금지 · 값은 사람 실측과 출처. D 판정은 두 팔끼리만 · 앞 몇천 스텝은 빼고 · 머릿수는 근거로 안 쓴다.

## 결정 대기 (사용자) — 판을 막는 것 없음
- 상구(`brain2_sc` · 주목 고르는 회로 · D 두 팔 다 꺼져 있었음): ㉮ D는 그대로 이어 돌리고 상구는 다음 바탕 후보로(맛보기 먼저) — 추천 · 답이 없으면 이것 / ㉯ 켬 팔에 상구를 켠 새 D를 처음부터.
- 해마 "호감 → 다가감" 줄을 켬(거울 값 −1.0 · 임시): 특정 행동을 겨냥한 장치로 보면 이 한 줄만 뺀다.
- 시야 거리 16 → 32(임시값 · 출처 얕음): 뒤집으면 바탕을 다시 만든다.
- 포식자 12마리(사람 쪽 포식 사망 0 ~ 7%로 정함): 뒤집으면 `pred_*_max`와 preflight 두 줄.
- 저장 상한(`hum_store`)을 켜면 바탕이 2천 스텝 안에 무너진다: ① 첫 D 판은 끔(지금) ② 버티는 시간을 3 ~ 4년으로 ③ 세대에 걸쳐 서서히.
- D 뒤에 따로 올릴 "행동 유도" 잔재: 짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기 명령을 직접 줄임 · `norm_enabled` · `bush_single` · 켬 팔 회로 묶음이 치기를 바로 0.6배로 누름(어느 회로인지 미확인).

## 막다른 길
- 상구를 켜면 구경꾼 벌이 설 것 → 주목이 때린 개체로 0.20 → 0.21 · 침 이중 비 0.89 대 끔 1.04(약하게 없음 · 치기 수준만 1.26배). 다시 열 조건은 status 기각 칸.
- 방위 칸 수(`vision_sectors`)를 늘려 옛 체크포인트에서 잇기 → 유전 입력 가중치 · 뇌 2.0 상태 블록 · 소뇌 배선 · `norm_enabled`의 칸 8에 걸림(칸 폭만 바꾸는 길로 감).
- 아픔 소리 + 소리 쪽 돌아보기를 D에 켜기 → 때린 개체를 보는 몫은 안 오르고 개체가 몰려 인구가 줆.
- 사춘기 불임기로 첫 출산을 2년 늦추기 → 0.8년만. 병을 켜면 굶음이 줄 것 → 안 줄었다.
- 굶음 줄은 작업 폴더 `runs/wk/handoff-engine2-starve.md` · 앞선 것은 grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `uptime -s; df -h / | tail -1; free -m | sed -n 2p; git -C <작업 폴더> status -sb | head -5` — 재부팅 여부 · 디스크 · 메모리 · 미커밋(없어야 정상)
- `systemctl --user is-active kk-d-on kk-d-off kk-taste-vis-on-20k; for a in d-on d-off taste-vis-on-20k; do tail -1 <레포>/runs/wk/$a/stats.jsonl | cut -c1-48; done` — 세 판이 도는지 · 어디까지 갔는지
- `ls <레포>/runs/wk/taste-vis-on-20k/ | tr '\n' ' '; tail -2 <레포>/runs/wk/taste-vis-on-20k.log | cut -c1-200` — 맛보기가 끝났는지(`done`)
- 끝난 것: 시야 스위치 `vision_fovea` · `body_face_ecc`(`92b1585` · 기본 꺼짐 · engine2에 해시 보냄)
- 끝난 것: 상구 꺼짐 확인 · 상구 켠 주목 표 · 구경꾼 표 · 켬 팔 싸움 감소 까닭을 status에(`37fbf28` · `90c8b01` 앞뒤 커밋 넷) · announcement 보고 넷(20:47 · 20:57 · 21:09 · 21:26)
- 끝난 것: 옛 판 8개 중간 체크포인트 11개 10.8GB 지움(사용자 승인 20:24) · D 두 팔의 90700000을 `<레포>/runs/wk/d-keep/`에 하드링크

## 교훈 (상황 → 찾을 곳)
- 설정 칸을 늘렸을 때 깨지는 시험 · 음성 결과 전에 꺼진 회로 보기 · 끔 팔을 안 돌려도 되는 경우 · 재부팅과 이어 돌리기 → grep -n '^### ☆ 여든넷째' -A 7 작업 폴더 `runs/wk/handoff-engine-archive.md`
- 다른 세션의 원본 출력 대조 · 칸 수에 걸린 것 → grep -n '^### ☆ 여든셋째' -A 5 같은 파일
- 새 코드 사본을 데울 때(캐시 옮겨 심기) · D가 도는 동안 전체 시험 → grep -n '^### ☆ 여든두째' -A 6 같은 파일
- 판이 2분 만에 "끝"으로 나오면 · 판이 줄 서 있는 동안 커널 코드를 고치지 않는다 · push 거절 → 작업 폴더 `runs/wk/handoff-engine-draft.md` "교훈"
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 → 메모리 `kkumteul-materials-not-behaviors-1203`
