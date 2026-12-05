# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-04 20:57 ET · 여든넷째 엔진 세션(12/04 20:15 ~ · **VM 재부팅 전 중간 저장**): 옛 판 중간 체크포인트 10.8GB 지움 · D 두 팔 상구 꺼짐 확인(status `37fbf28`) · 시야 새 시험 5개 통과 · 전체 시험은 도는 중에 재부팅을 맞음(칸 수 시험 8줄 고침 · 미커밋) · 재부팅 뒤 이어 띄우기 스크립트 준비.
**맥락 당부(announcement 12/04 19:29)**: 엔진 세션이 30 ~ 40분마다 맥락 20만에 닿아 교대 중이다. 로그 · 판 출력 · 다른 세션의 원본 출력 · 큰 파일 읽기 · 전체 시험 출력 확인은 서브에이전트에 맡기고 결론만 받는다. 본 세션에는 결정 · 코드 수정 · 보고만 남긴다.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로 · 장기 방향). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine` · push는 `git push origin HEAD:main` — 거절되면 fetch · merge 뒤 다시). 검토는 레포 규칙으로 없음. `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## ★★ 재부팅 뒤 맨 먼저 (사용자가 12/04 21시 전후 VM을 재부팅 — 메모리 17 → 19GB · announcement 20:56)
D 두 팔(`kk-d-on` · `kk-d-off`)은 재부팅에 꺼지고 저절로 안 살아난다. 판은 종료 신호를 받으면 그 스텝에서 체크포인트를 쓰고 끝나게 되어 있다(쓰기는 임시 파일 → 바꿔치기 · 깨진 것이 최근이면 `resume`이 그 앞 것으로 내려간다).
1. 확인: `free -m | sed -n 2p; systemctl --user is-active kk-d-on kk-d-off; for a in on off; do ls <레포>/runs/wk/d-$a/checkpoints | grep 'npz$' | tail -2; tail -1 <레포>/runs/wk/d-$a/stats.jsonl | cut -c1-40; done` — 유닛은 inactive가 정상. 재부팅 직전(20:57) 켬 90781000(10만 배수 저장은 90700000) · 끔 90935000(90900000). 종료 때 저장이 됐으면 그 스텝 이름의 체크포인트가 하나 더 있다. 없으면 켬 8만 · 끔 3.5만 스텝쯤 잃은 것(announcement에 잃은 스텝을 한 줄).
2. **이어 띄우기**(작업 폴더에서 · available 4GB 이상일 때만 뜸 · 같은 코드 사본 `code-a85b7a3` · 설정은 판 폴더의 `config.json` 그대로): `bash runs/wk/resume-d.sh on && bash runs/wk/resume-d.sh off && echo 띄움`. 검증함(20:56 — 켬 판 사본에서 90700000 → 90700030 · 20초 · 꼭대기 2.7GB). 띄운 뒤 `systemctl --user is-active kk-d-on kk-d-off`와 `stats.jsonl`이 느는지 본다. 판 폴더에 `done`이 생겨 있으면(종료 때 줄 스크립트가 살아 있었던 경우) 스크립트가 멈춘다 — 판은 끝난 것이 아니니 `done`을 지우고 다시(그때 `pruned-checkpoints.txt`로 무엇이 지워졌는지 확인 · 90700000은 `<레포>/runs/wk/d-keep/on|off/checkpoints/`에 하드링크로 남아 있다).
3. numba 캐시(`<레포>/runs/code-a85b7a3/nbc`)는 디스크에 남는다. VM의 CPU 구성이 바뀌어 캐시가 안 맞으면 첫 컴파일이 23분쯤 걸리고 4G 상한에 붙는다 — 스텝이 한참 안 늘면 이것부터 의심.
4. 다시 걸 것: 지킴이 `bash runs/wk/watch-d.sh 1300`(세션의 백그라운드 줄) · engine2의 대기 스크립트(끔 팔 체크포인트 복사 · 러너 줄 — engine2 몫이니 SendMessage로 알림) · **전체 시험**(재부팅에 끊김 — `CAP=2G NT=2 bash runs/wk/full-tests.sh nbc-m18` 다시 · 재부팅 전 53/149까지 실패는 칸 수 87을 못 박은 시험 넷뿐이었고 `tests/`의 6개 파일 8줄을 89로 고쳐 둠(미커밋)).
5. 재부팅 뒤 announcement에 한 줄: 두 팔이 어느 스텝에서 이어졌는지 · 잃은 스텝 · available.
6. 그 밖에 이 세션에서 생긴 것: D 두 팔 다 상구(`brain2_sc`)가 꺼져 있었다 → 구경꾼 줄 값은 주목 회로 없이 잰 값(status `37fbf28` · announcement 20:47) · engine2가 상구 켠 표를 재는 중이었음(`wfoc-on907-sc` · `sc-on907-wit3` — 재부팅에 끊겼으면 다시 부탁) → 값이 오면 원본 대조 → status → announcement에 "상구 켠 새 D를 띄울지"를 쉬운 말로. 옛 판 8개 중간 체크포인트는 지움(결정 대기에서 뺌). 자세한 것은 작업 폴더 `runs/wk/handoff-engine-draft.md` 3-1 · 3-2.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동 — announcement가 옮긴 결정은 메모리와 초안에 있다)
- (이 세션에 사용자가 친 말 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(답할 말 없음)
1. **★ 시야 스위치 마무리(작업 폴더에 미커밋 — `git status -sb`로 확인)**: 고친 파일 = `kkumteul/`의 `kernels.py` · `body.py` · `stages.py` · `brain2.py` · `brain2_amyg.py` · `brain2_lang.py` · `config.py` + 새 `kkumteul/visionmap.py` · `tests/test_visionmap.py`. 스위치 = `vision_fovea`(칸 폭을 가운데 좁게 · 가장자리 넓게 · 0 = 옛과 같음) · `body_face_ecc`(표정이 읽히는 이심각 한계 · 0 = 꺼짐). 순서: ① 새 시험 결과 — 로그 `runs/wk/full/visionmap-first.log`(교대 때 첫 컴파일 중 · 비었거나 끊겼으면 캐시 `runs/nbc-m18`로 다시 · 명령 꼴은 `runs/wk/full-tests.sh` 11줄) ② 전체 시험 `CAP=2G NT=2 bash runs/wk/full-tests.sh nbc-m18`(31분쯤) ③ 커밋 · push ④ engine2에 해시 알림(분석 도구가 `visionmap.sec_bin`을 쓰게 — 그쪽이 기다림) ⑤ 맛보기: D 켬 체크포인트 90700000에서 `--set vision_fov=3.49 --set vision_fovea=0.0471 --set body_face_ecc=0.262` 끔 대 켬(얼린 코드 사본 + 캐시 옮겨 심기 · 생명표 · 굶음 · 띄우기 전 available 4GB) ⑥ announcement에 숫자(설계는 20:14에 알림). 완료 기준: 스위치 꺼짐 = 옛과 같음(전체 시험 통과) + 맛보기 숫자 보고. D 바탕은 안 건드린다.
2. **D 판이 돌고 있다(유닛 `kk-d-on` · `kk-d-off` · 폴더 `<레포>/runs/wk/d-on` · `d-off` · 코드 사본 `<레포>/runs/code-a85b7a3`)**: 멈추는 스텝 없음. **available 1GB 아래면 멈추고 보고**. 판을 멈추거나 설정을 바꾸는 일은 먼저 보고. 지킴이는 교대로 꺼졌으니 **다시 건다**: 작업 폴더에서 `bash runs/wk/watch-d.sh 1300`을 세션의 백그라운드 줄로.
3. **작업 폴더의 `runs/wk/handoff-engine-draft.md` 3-1을 읽는다(지금 10.6KB — 먼저 10KB 안쪽으로 줄이고, 밀려나는 것은 `runs/wk/handoff-engine-archive.md` 끝에)**. 값 · 고친 자리 · engine2와 주고받은 것이 거기 있다.
4. engine2가 재는 중(오면 원본과 대조 → status 관찰 칸 → announcement에 쉬운 말로): 가정 셈에 새 칸 식 줄(200도 × 8칸 · E2 2.7도) · 때린 개체가 칸에 든 구경꾼의 주목이 누구로 가는지와 윗둔덕 두드러짐에 표정 · 움직임이 들어가는지 · 켬 팔만 치는 일이 준 까닭(6.85 → 5.07). 구경꾼 벌 줄은 닫았으니 새 판을 벌리지 않는다 — 다시 열 조건은 status 기각 칸.
5. 원칙: 서두르지 않는다 · 사람 몸 · 뇌라는 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 · 사건 · 각본 금지 · 값은 사람 실측과 출처. D 판정은 두 팔끼리만 · 앞 몇천 스텝은 빼고 · 머릿수는 근거로 안 쓴다.

## 결정 대기 (사용자) — 판을 막는 것 없음
- 해마 "호감 → 다가감" 줄을 켬(거울 값 −1.0 · 임시): 특정 행동을 겨냥한 장치로 보면 이 한 줄만 뺀다.
- 시야 거리 16 → 32(임시값 · 출처 얕음): 뒤집으면 바탕을 다시 만든다.
- 포식자 12마리(사람 쪽 포식 사망 0 ~ 7%로 정함): 뒤집으면 `pred_*_max`와 preflight 두 줄.
- 저장 상한(`hum_store`)을 켜면 바탕이 2천 스텝 안에 무너진다: ① 첫 D 판은 끔(지금) ② 버티는 시간을 3 ~ 4년으로 ③ 세대에 걸쳐 서서히.
- D 뒤에 따로 올릴 "행동 유도" 잔재: 짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기 명령을 직접 줄임 · `norm_enabled` · `bush_single`.

## 막다른 길
- 방위 칸 수(`vision_sectors`) 늘려 옛 체크포인트에서 잇기 → 유전 입력 가중치 · 뇌 2.0 상태 블록 · 소뇌 배선이 다 걸리고 `norm_enabled`가 칸 8을 요구해 버림(칸 폭만 바꾸는 길로 감).
- 아픔 소리 + 소리 쪽 돌아보기를 D에 켜기 → 때린 개체를 보는 몫은 안 오르고 개체가 몰려 인구가 줆(582 → 518 · 1500스텝).
- 사춘기 불임기로 첫 출산을 2년 늦추기 → 0.8년만. 초경 14.0 → 14.8세도 0.7년만.
- 병을 켜면 밀도가 내려가 굶음이 줄 것 → 안 줄었다.
- 굶음 줄은 작업 폴더 `runs/wk/handoff-engine2-starve.md` · 앞선 것은 grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `df -h / | tail -1; free -m | sed -n 2p; uptime; git -C <작업 폴더> status -sb | head -12` — 디스크 · 메모리 · 부하 · 미커밋 시야 코드가 그대로인지
- `systemctl --user is-active kk-d-on kk-d-off; for a in on off; do tail -1 <레포>/runs/wk/d-$a/stats.jsonl | cut -c1-60; done` — D 두 팔이 도는지 · 어디까지 갔는지
- `tail -3 <작업 폴더>/runs/wk/full/visionmap-first.log; pgrep -f test_visionmap` — 새 시야 시험이 끝났는지
- 끝난 것: engine2 답 셋을 status에(`8a04650` · `1c59890` · `2f99a02` 앞 커밋) · 구경꾼 벌 줄 닫음 · announcement 보고 둘(19:51 · 20:14)
- 끝난 것: `vision_fov` 상한 3.75 rad(`10c20dc`) · 사람 값 조사 `docs/research/raw/2026-12-04-peripheral-vision-crowding.md`
- 끝난 것: 재료 ㉮ 스위치(`d430f01` · 기본 꺼짐) · D 판 띄움(12/04 16:51 · `a85b7a3`) · 첫 읽기(생애 값 차이 약하게 없음 · `b9ee0a6`)

## 교훈 (상황 → 찾을 곳)
- 다른 세션의 원본 출력 대조 · 칸 수에 걸린 것 · 감각 식을 바꿨을 때 engine2 도구 → grep -n '^### ☆ 여든셋째' -A 5 작업 폴더 `runs/wk/handoff-engine-archive.md`
- 새 코드 사본을 데울 때(캐시 옮겨 심기) · D가 도는 동안 전체 시험 돌리기 → grep -n '^### ☆ 여든두째' -A 6 같은 파일
- 체크포인트 시각 어림 · 유닛 메모리 꼭대기 찾기 · 구경꾼 분모 → grep -n '^### ☆ 여든한째' -A 6 같은 파일
- 판이 2분 만에 "끝"으로 나오면 · 판이 줄 서 있는 동안 커널 코드를 고치지 않는다 · push 거절 · 시각은 `date`로 → 작업 폴더 `runs/wk/handoff-engine-draft.md` "교훈"
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 → 메모리 `kkumteul-materials-not-behaviors-1203`
