# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-04 14:25 ET · 일흔여덟째 엔진 세션(12/04 13:24 ~ 14:25 · 맥락 23만에서 교대): "두 팔 모두 진화 켬" 꼴을 지어 올림(`dfc68d0`) · engine2가 "맞은 기억이 거의 안 적힘"을 재 옴 → 대책 둘을 정함 · 디스크 61GB 풀림(여유 69GB) · 시야 32 판 다시 띄움 · 옛 판 폴더 지우기는 다음 세션 첫 일.
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로 · 장기 방향). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine` · push는 `git push origin HEAD:main` — 거절되면 fetch · merge 뒤 다시). 검토는 레포 규칙으로 없음. `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동 — announcement가 옮긴 결정은 메모리와 초안에 있다)
- (이 세션에 사용자가 친 말 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(답할 말 없음)
- announcement가 옮긴 말: (12/04 14:19) "ㅇㅇ 디스크 지울만한거 지우고 계속 진행해" → 처리됨(맛보기 중간 체크포인트 63개 · 61GB) / (12/04 14:20) "옛 판 폴더는 왜 안지워?" → 아직(1번)
1. **작업 폴더의 `runs/wk/handoff-engine-draft.md`를 먼저 읽는다**(10KB 안쪽 유지 — 고쳐 쓰고, 밀려나는 것은 `runs/wk/handoff-engine-archive.md` 끝에 · 시험/판 대기에 서브에이전트를 붙이지 않는다). **첫 일 = 초안 0-1번 옛 판 폴더 지우기**: `runs/` 바로 아래 폴더 334개(`wk` 제외 · 약 145GB). 조건 넷 — 지금 쓰는 곳 grep으로 참조되는 폴더는 남김 · 남길 것/지울 것 목록을 `runs/wk/old-runs-delete.txt`에 · 완전 삭제 · 끝나면 announcement에 df 여유와 남긴 폴더 한 줄. 판 결과가 아닌 것(코드 사본 `code-*` · `main` · `llm_village` · `worktree-patches` · `_snap`)과 12/03 뒤 수정된 것은 남기는 쪽으로 하고 까닭을 목록에. 지우기 직전 개수 · 합계를 한 번 보인다.
2. **시야 32 판 읽기**(초안 1번): `taste-d-on2-vr32-20k`(14:22 뜸 · 2만 스텝 · 출력 `runs/wk/chain-n0k.out`)가 끝나면 기준 `d-on2-20k`와 견줌 → 버티면 바탕 값으로 · 약하게 없음이면 닫음. 끝 체크포인트 경로를 engine2에. **이 판이 끝날 때까지 jit 파일을 고치지 않는다.**
3. **★ D 띄우기 전에 고칠 것 — 맞은 기억**(초안 3번 · announcement가 "묻지 않고 넣는 범위"로 확인 14:21): ㉮ 향하기 반사 `body_orient_hit` — 패치와 시험을 써 둠(`python3 runs/wk/orient_patch.py` · 안 돌려 봄). ㉯ 꺼림 쪽 쓰기 곱 = max(옥시토신 곱, 노르아드레날린 터짐) 스위치를 `brain2_hipp.py`에 지음(`us_pain` 값은 그대로). 새 캐시 `nbc-m16` · 전체 시험 → 켜기 전후 2만 스텝 맛보기 → engine2에 끝 체크포인트 둘과 커밋을 주고 다시 재 달라고(`hitwrite_an.py`) → 버티면 바탕 묶음 · preflight · `launch-d.sh`에.
4. 그다음(초안 2번): 끔 팔 맛보기 `chain-n0l.sh` → **announcement에 띄우기 전 알림**(팔 구성 · 속도 · 성비) → `launch-d.sh`.
5. 원칙: 서두르지 않는다 · 사람 몸 · 뇌라는 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 · 사건 · 각본 금지 · 값은 사람 실측과 출처.

## 결정 대기 (사용자) — 판을 막는 것 없음
- 맞은 기억 대책 둘(㉮ · ㉯)은 감각 · 기억 값으로 보고 넣는다고 알림: "특정 행동을 겨냥한 장치"로 보면 뺀다.
- 해마 "호감 → 다가감" 줄을 켬(거울 값 −1.0 · 임시): 특정 행동을 겨냥한 장치로 보면 이 한 줄만 뺀다.
- 시야 거리 16 → 32(임시값 · 출처 얕음): 켜기 전후 판이 버티면 바탕 값으로 올린다.
- 포식자 12마리: 사람 쪽(포식 사망 0 ~ 7%)으로 정함. 뒤집으면 `pred_*_max`와 preflight 사람 값 두 줄.
- 저장 상한(`hum_store`)을 켜면 바탕이 2천 스텝 안에 무너진다: ① 첫 D 판은 끔(지금) ② 버티는 시간을 3 ~ 4년으로 ③ 세대에 걸쳐 서서히.
- D 뒤에 따로 올릴 "행동 유도" 잔재: 짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기 명령을 직접 줄임 · `norm_enabled` · `bush_single`.

## 막다른 길
- 사춘기 불임기로 첫 출산을 2년 늦추기 → 0.8년만. 초경 14.0 → 14.8세도 0.7년만(17.4 → 18.1세 · 사람 19.7).
- 병을 켜면 밀도가 내려가 굶음이 줄 것 → 안 줄었다(줄인 것은 임시값이던 영양 바닥 사망을 사람 값 0으로 둔 것).
- 굶음 줄은 작업 폴더 `runs/wk/handoff-engine2-starve.md` · 앞선 것은 grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `df -h / | tail -1; free -m | sed -n 2p; git -C <작업 폴더> status -sb | head -3` — 디스크 여유(판은 10GB 넘어야 돈다) · 메모리 · 커밋 안 된 변경
- `systemctl --user is-active kk-taste-d-on2-vr32-20k; tail -3 <작업 폴더>/runs/wk/chain-n0k.out` — 시야 판이 도는지 · 끝났는지(도는 동안 jit 파일을 안 고친다)
- `ps -eo pid,etime,rss,args --sort=-rss | grep -E 'kkumteul\.run|full-tests\.sh|_an\.py' | grep -v grep | cut -c1-120` — 도는 판 · 시험 · 분석(engine2 것 포함)
- 끝난 것: 두 팔 모두 진화 켬 꼴(`brain2_hipp_out_lock` · preflight · 전체 시험 147파일 통과) → `dfc68d0`
- 끝난 것: 맛보기 중간 체크포인트 63개 지움(61GB · 목록 `runs/wk/delete-list-1204.txt` · 폴더마다 끝 하나 남음)
- 끝난 것: 조사 `docs/research/raw/2026-12-04-negativity-weight.md`(나쁜 일 대 좋은 일의 무게 — 직접 측정 없음 · 3 ~ 5배)

## 교훈 (상황 → 찾을 곳)
- 판이 2분 만에 "끝"으로 나오면 판 로그의 "디스크 여유" 줄부터 · 판이 줄 서 있는 동안 커널 코드를 고치지 않는다 · push 거절 · 시각은 `date`로 → 작업 폴더 `runs/wk/handoff-engine-draft.md` "교훈"
- 회로가 켜져 있는데 결과가 음성 · 다른 세션이 옮긴 삭제 승인 · 메모리를 새로 쓰기 전 → grep -n '^### ☆ 일흔여덟째' 작업 폴더 `runs/wk/handoff-engine-archive.md`
- 앞 세션들의 자세한 교훈(☆ 칸) → grep -n '^### ☆' 작업 폴더 `runs/wk/handoff-engine-archive.md` | cut -c1-120
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 → 메모리 `kkumteul-materials-not-behaviors-1203`
