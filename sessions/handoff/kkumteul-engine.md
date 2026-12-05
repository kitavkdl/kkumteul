# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-05 11:00 ET · 여든여덟째 엔진 세션(12/05 07:42 ~ 11:00 · 맥락 20만에서 교대): 둘째 손을 뇌 2.0에 이음(`1d9330f`) · 도구 2단계 맛보기 · 풀(초식 동물만 뜯는 먹이) 넣고 맛보기 · 새 D 결재를 announcement에 올림.
**맥락 당부(announcement 12/04 19:29)**: 로그 · 판 출력 · 다른 세션의 원본 출력 · 큰 파일 · 전체 시험 출력은 필요한 줄만 `grep`으로 보거나 서브에이전트에 맡긴다. 본 세션에는 결정 · 코드 수정 · 보고만.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage · 시각은 `date`로 찍는다). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine` · push는 `git push origin HEAD:main` — 거절되면 fetch · merge 뒤 다시). 검토는 레포 규칙으로 없음. `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → announcement에 올린 결재 둘(09:23 · 10:59)의 답을 기다린다(아래 결정 대기 맨 위 둘)
1. **켬 팔 지킴이를 다시 건다**: `bash runs/wk/watch-d.sh 1300`을 세션의 백그라운드 줄로(앞 세션 것이 살아 있으면 `killpid -f watch-d`로 보고 끈 뒤). 판을 멈추거나 설정을 바꾸는 일은 먼저 보고.
2. **★ 풀 코드의 전체 시험 결과 확인**(10:52에 `CAP=2G NT=2 bash runs/wk/full-tests.sh nbc-m22`로 띄움 · 새 캐시라 1시간 넘게 걸림 · 풀 커밋은 먹이사슬 시험 21개만 통과한 채 push됨): 아래 "시작 때 확인" 셋째 줄로 실패 파일을 본다 — 150파일이 다 안 돌았으면(세션 교대로 끊김) 다시 띄운다. 실패하면 고친다.
3. **풀을 상한까지 올린 맛보기**(announcement에 하겠다고 알림): `BASE=<레포>/runs/wk/taste-grass06-20k/checkpoints/ckpt_000090760000.npz NBC=nbc-m22 bash runs/wk/branch.sh grass4-20k 20000 --set prey_grass=4.0`(초식 동물 상한 `prey_breed_max=240` · 동물 칸 384는 이어 돌릴 때 못 바꿈 · 띄우기 전 여유 3GB · 전체 시험과 같이 돌리면 5GB). 볼 것 = 초식 동물 수 · 포식자가 잡은 것 가운데 사람 몫(`fc_predated` 대 `fc_prey_eaten` 구간 차 — 지금 26% · 현실은 1% 아래) · 생애 값. 결과는 status에. 값 근거 `docs/research/raw/2026-12-05-grass-and-herbivore-values.md`(사람 한 명당 유제류 4 ~ 400마리 · 풀 20 ~ 100 · 포식자 12는 그대로 · 뜯기 상한 3배는 그대로).
4. **새 D 묶음**(답을 받으면 띄운다): 뇌 묶음(작업 폴더 `runs/wk/handoff-engine-draft.md` 3-4) + 포식자 값(`pred_immig_p=0.00035` · `pred_human_hungry=5.0` · 상한 6/6) + 도구(`tool_enabled=1 tool_stone_n=300 tool_stick_n=300 hand2_enabled=1 throw_enabled=1`) + 풀(`prey_grass`). 띄울 때 preflight(`brain2_sc` · `pred_*_max` eq 6 줄) · arms.sh · 시험 `BRAIN_SETS`를 같이 고친다. 포식자 여러 종은 아직 손대지 않음(종이 `ANIMAL_PRED` · `ANIMAL_PACK` 둘로 박힘).
5. engine2: 15시 켬 팔 91,500,000 읽기를 받으면 원본과 대조해 status에(치기가 는 · 준 까닭은 미확인 — 추세만 보고 판을 늘리지 않는다).
6. 원칙: 서두르지 않는다 · 사람 몸 · 뇌라는 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 · 사건 · 각본 금지 · 값은 사람 실측과 출처. 머릿수는 근거로 안 쓴다.

## 결정 대기 (사용자) — 판을 막는 것 없음
- **새 D를 언제 · 어떻게 띄울지**(09:23 · 10:59 보고): (가) 지금 켬 팔에서 갈라 띄움(풀은 초식 동물 240까지) (나) 처음부터 새로(동물 칸을 늘려 현실 비율로 · 바탕을 다시 길러야 함 · 걸리는 시간 미확인). 지금 켬 팔을 멈출지 같이 돌릴지도.
- **둘째 손이 거름 쌓기 통로를 빌림**(09:23 보고): 둘째 손을 켠 세계에서는 거름 쌓기가 멈춘다(길 닳기는 그대로). 싫으면 통로를 17개로(`N_CH` · `B2_VERSION` 18 · 옛 체크포인트 옮기는 코드 필요).
- `soc_out` 치기 · 앞 값을 0으로(행동 유도로 봄 · 묶음에 넣어 둠): 뒤집으면 묶음에서 뺀다.
- 해마 "호감 → 다가감" 줄을 켬(거울 값 −1.0 · 임시): 특정 행동을 겨냥한 장치로 보면 이 한 줄만 뺀다.
- 시야 거리 16 → 32(임시값 · 출처 얕음): 뒤집으면 바탕을 다시 만든다.
- 저장 상한(`hum_store`)을 켜면 바탕이 2천 스텝 안에 무너진다: ① 첫 D 판은 끔(지금) ② 버티는 시간을 3 ~ 4년으로 ③ 세대에 걸쳐 서서히.
- D 뒤에 따로 올릴 "행동 유도" 잔재: 짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기 명령을 직접 줄임 · `norm_enabled` · `bush_single`.
- 임시값: 도구(돌 +0.5 · 막대기 −0.5 · 300개씩 · `tool_stick_reach=1.0` · `throw_range=20`) · 풀(`prey_grass=0.6` · `prey_grass_bite=0.012`) — 뒤집으면 `config.py`만 바꾼다.

## 막다른 길
- 사냥감을 늘리려고 동물 배열 크기를 탓함 → 까닭은 굶음(사람과 같은 들판 먹이를 다툼 · 2만 스텝에 굶어 죽음 75).
- 포식자 기초 대사를 2배로 해 수를 먹이에 맞추기 → 수는 안 줄고 더 자주 배고파져 사람을 더 잡음(포식 28%).
- D 켬 팔에서 뇌가 커져 치기가 줄었다 → 같은 판 안에서는 큰 뇌 묶음이 더 침.
- 끊긴 회로에 세기 값만 넣어 잇기 → 위치 어림이 ±100까지 퍼져 자리 범위 12로는 어른 94%에서 항이 0(범위 80 · 폭 27로 넓힘) · 이어짐 지도가 떠올린 값은 V의 0.4%라 무게 0.5로도 거의 안 닿음.
- 치기를 혼자 누르는 회로 찾기 → 없음 · 상구를 켜면 구경꾼 벌이 설 것 → 약하게 없음.
- 방위 칸 수(`vision_sectors`)를 늘려 옛 체크포인트에서 잇기 · 아픔 소리 + 돌아보기를 D에 켜기 → 안 됨.
- 굶음 줄은 작업 폴더 `runs/wk/handoff-engine2-starve.md` · 앞선 것은 grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `uptime -s; free -m | sed -n 2p; git -C <작업 폴더> status -sb | head -5; systemctl --user is-active kk-d-on` — 재부팅 · 메모리 · 미커밋(없어야 정상) · 켬 팔(끔 팔 `kk-d-off`는 멈춘 것이 정상)
- `tail -1 <레포>/runs/wk/d-on/stats.jsonl | python3 -c "import json,sys;r=json.loads(sys.stdin.read());print(r['step'],r['pop'],r['reseeds'],r['fc_solo_alive'],r['fc_pack_alive'],r['prey_alive'])"` — **머릿수와 재주입을 꼭 같이 본다**
- `cd <작업 폴더>/runs/wk/full; pgrep -af full-tests | head -2; find . -name 'test_*.log' -newer ../../../tests/test_foodchain.py | wc -l; for f in $(find . -name 'test_*.log' -newer ../../../tests/test_foodchain.py); do l=$(tail -n1 $f); case "$l" in *failed*|*error*) echo "$f: $l";; *passed*) ;; *) echo "$f: $l";; esac; done | cut -c1-160` — 풀 코드 전체 시험: 아직 도는지 · 돈 파일 수(150이어야 끝) · 실패 줄
- 끝난 것: 둘째 손을 뇌 2.0에 이음 `1d9330f`(전체 시험 150파일 통과) · 도구 2단계 맛보기(둘째 손 2 ~ 17 · 던지기 1,457번 가운데 맞힘 24) · 풀 맛보기(초식 동물 12.6 → 124 · 사람 몫 75% → 26%) — 모두 status(12/05 09:23 · 10:55쯤 줄)

## 교훈 (상황 → 찾을 곳)
- 구현 에이전트가 새 저장 필드를 넣은 뒤 · 전체 시험 도는 중에 코드를 고칠 때 · 본판 설정을 안 보고 통로를 빌릴 때 → grep -n '^### ☆ 여든여덟째' -A 5 작업 폴더 `runs/wk/handoff-engine-archive.md`
- rng 용도를 덧붙일 때 · 구현을 맡길 때의 명세 · 값 둘을 같이 바꾼 맛보기 · status 시각 · 메모리 빠듯할 때 → grep -n '^### ☆ 여든일곱째' -A 6 같은 파일
- 시작 확인에서 재주입을 놓침 · branch에서 못 바꾸는 설정 · 실패한 유닛 다시 띄우기 → grep -n '^### ☆ 여든여섯째' -A 5 같은 파일
- 통계의 누적 칸 · 재부팅 뒤 잇기 · preflight만 고쳤을 때 전체 시험 → grep -n '^### ☆ 여든다섯째' -A 5 같은 파일
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 → 메모리 `kkumteul-materials-not-behaviors-1203`
