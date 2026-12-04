# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-04 14:56 ET · 일흔아홉째 엔진 세션(12/04 14:24 ~ 14:56 · 맥락 20만에서 교대): 옛 판 폴더 240개 · 120GB 지움(여유 190GB) · 시야 32 판 읽음(약하게 있음 · status `6c45b72`) · 맞은 기억 대책 둘을 작업 폴더에 붙임(커밋 전) · 켠 맛보기와 전체 시험이 도는 중.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로 · 장기 방향). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine` · push는 `git push origin HEAD:main` — 거절되면 fetch · merge 뒤 다시). 검토는 레포 규칙으로 없음. `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동 — announcement가 옮긴 결정은 메모리와 초안에 있다)
- (이 세션에 사용자가 친 말 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(답할 말 없음)
1. **작업 폴더의 `runs/wk/handoff-engine-draft.md`를 먼저 읽는다**(10KB 안쪽 유지 — 고쳐 쓰고, 밀려나는 것은 `runs/wk/handoff-engine-archive.md` 끝에 · 시험/판 대기에 서브에이전트를 붙이지 않는다). **첫 일 = 초안 1번**: 도는 것 둘을 읽는다 — ㉠ 맛보기 `taste-d-on2-vr32-hit-20k`(D 바탕 + 시야 32 + `body_orient_hit` + `brain2_hipp_aver_free` · 14:53 뜸 · 15:40쯤 끝) → `lifetable.py`로 켜기 전 `taste-d-on2-vr32-20k`와 견줌 ㉡ 전체 시험(`runs/wk/full-m16.out`의 "=== 전부 끝"). **둘이 도는 동안 jit 파일을 고치지 않는다.**
2. **작업 폴더에 커밋 안 된 코드 여섯 파일**(맞은 기억 대책 둘 — `body.py` · `brain2.py` · `brain2_hipp.py` · `config.py` · 시험 둘 · 사본에서 해마 47 · 몸 41 통과): 전체 시험이 통과하면 커밋 · push → **engine2에 커밋 번호와 `brain2_hipp.py`에서 고친 줄을 알림**(engine2가 코드 사본을 떠 두 끝 체크포인트의 맞은 기억을 다시 잼 · 시야 32 어른 굶음 확인도). 실패하면 그 시험부터 고친다(스위치 둘은 기본 꺼짐 = 옛과 비트까지 같아야 한다).
3. **바탕 묶음에 넣기**: 시야 32는 버팀(넣는다). 맞은 기억 맛보기도 버티면 셋을 한 번에 — preflight 사람 값 줄 · `tests/test_preflight.py` 묶음 · `arms.sh`/`launch-d.sh`의 `BASE`를 그 끝 체크포인트로 · status · announcement. 안 버티면 시야 32만(`BASE` = `taste-d-on2-vr32-20k` 끝).
4. 그다음(초안 2번): 끔 팔 맛보기 `chain-n0l.sh`(캐시 이름을 `nbc-m16`으로) → **announcement에 띄우기 전 알림**(팔 구성 · 속도 · 성비) → `launch-d.sh`.
5. 원칙: 서두르지 않는다 · 사람 몸 · 뇌라는 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 · 사건 · 각본 금지 · 값은 사람 실측과 출처.

## 결정 대기 (사용자) — 판을 막는 것 없음
- 맞은 기억 대책 둘(시야 밖에서 맞으면 돌아봄 · 꺼림 쪽 쓰기를 옥시토신 곱에서 뗌)은 감각 · 기억 값으로 보고 넣는다고 알림(14:54 — 둘째는 처음 알린 "노르아드레날린으로도 열림"에서 꼴을 바꿈): "특정 행동을 겨냥한 장치"로 보면 이 둘만 뺀다.
- 해마 "호감 → 다가감" 줄을 켬(거울 값 −1.0 · 임시): 특정 행동을 겨냥한 장치로 보면 이 한 줄만 뺀다.
- 시야 거리 16 → 32(임시값 · 출처 얕음): 켜기 전후 판이 버텨 바탕 값으로 올린다 — 뒤집으면 바탕 묶음의 `vision_range` 한 줄.
- 포식자 12마리: 사람 쪽(포식 사망 0 ~ 7%)으로 정함. 뒤집으면 `pred_*_max`와 preflight 사람 값 두 줄.
- 저장 상한(`hum_store`)을 켜면 바탕이 2천 스텝 안에 무너진다: ① 첫 D 판은 끔(지금) ② 버티는 시간을 3 ~ 4년으로 ③ 세대에 걸쳐 서서히.
- D 뒤에 따로 올릴 "행동 유도" 잔재: 짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기 명령을 직접 줄임 · `norm_enabled` · `bush_single`.
- 남은 큰 옛 폴더(`runs/main` 8.9GB · `real30` 8.6GB · `lang50` 5.6GB)는 스크립트가 가리켜 남김 — 더 줄이려면 말해 주면 된다(급하지 않음 · 여유 190GB).

## 막다른 길
- 사춘기 불임기로 첫 출산을 2년 늦추기 → 0.8년만. 초경 14.0 → 14.8세도 0.7년만(17.4 → 18.1세 · 사람 19.7).
- 병을 켜면 밀도가 내려가 굶음이 줄 것 → 안 줄었다(줄인 것은 임시값이던 영양 바닥 사망을 사람 값 0으로 둔 것).
- 꺼림 쓰기 곱을 max(옥시토신 곱, 노르아드레날린 터짐)으로 → 해마가 읽는 터짐은 앞 스텝 값이고 보통 세기의 침에서 0.13쯤(어림)이라 지금 곱 0.43보다 작아 아무것도 안 바뀐다.
- 굶음 줄은 작업 폴더 `runs/wk/handoff-engine2-starve.md` · 앞선 것은 grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `df -h / | tail -1; free -m | sed -n 2p; git -C <작업 폴더> status -sb | head -8` — 디스크 · 메모리 · 커밋 안 된 코드 여섯 파일이 그대로인지
- `systemctl --user is-active kk-taste-d-on2-vr32-hit-20k; ls <레포>/runs/wk/taste-d-on2-vr32-hit-20k/done; tail -3 <작업 폴더>/runs/wk/full-m16.out` — 맛보기가 끝났는지 · 전체 시험이 어디까지 갔는지(실패 줄)
- `ps -eo pid,etime,rss,args --sort=-rss | grep -E 'kkumteul\.run|full-tests\.sh|pytest|_an\.py' | grep -v grep | cut -c1-120` — 도는 판 · 시험 · 분석(engine2 것 포함)
- 끝난 것: 옛 판 폴더 240개 · 120GB 완전 삭제(목록 `<레포>/runs/wk/old-runs-delete.txt` · 안의 스크립트 · 로그는 `old-runs-small-1204.tar.gz` · 남김 93개)
- 끝난 것: 시야 32 판 — 15세 생존 0.547 → 0.568 · 병 아닌 죽음 1.64 → 1.37%/년 · 재주입 0 → status `6c45b72`

## 교훈 (상황 → 찾을 곳)
- 판 폴더를 지우기 전 · 삭제 명령이 안전 검사에 막힘 · 대책의 식을 짓기 전 · 판을 기다리는 동안 패치 시험 → grep -n '^### ☆ 일흔아홉째' -A 5 작업 폴더 `runs/wk/handoff-engine-archive.md`
- 판이 2분 만에 "끝"으로 나오면 · 판이 줄 서 있는 동안 커널 코드를 고치지 않는다 · push 거절 · 시각은 `date`로 → 작업 폴더 `runs/wk/handoff-engine-draft.md` "교훈"
- 앞 세션들의 자세한 교훈(☆ 칸) → grep -n '^### ☆' 작업 폴더 `runs/wk/handoff-engine-archive.md` | cut -c1-120
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 → 메모리 `kkumteul-materials-not-behaviors-1203`
