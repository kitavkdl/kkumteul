# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 06:12 ET · 아흔일곱째 엔진 세션 — 치기 · 주기 대상 고르기 설계(코드 0줄) · 건넴 비교는 시험 도는 중. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 결정(announcement 전언): ㉮ 05:25 굶음을 지금 고쳐 새 판(승인됨) — engine 몫은 아기 · 젖 · 출산 건넴, 건넴은 조금씩 낮춘다. ㉯ 06:07 **치기 · 주기 대상을 뇌가 고르게 당장 고치고, 같은 종류 문제를 더 확인**. 주간 한도가 빠듯하니(05:25에 79%) 이 둘만.
1. 시작하자마자 백그라운드로 `D=runs/wk/baby-1207; until [ -f $D/done ] || [ -f $D/test-failed ]; do sleep 60; done`(메인 체크아웃 경로)을 걸고, **기다리는 동안 대상 고르기 코드를 쓴다**. 지시 원문 · 설계 · 고칠 줄 · 관련 문제 목록은 `runs/wk/aim-directive-1207.md`(메인 체크아웃 · 꼭 읽기 · 교체 때 그대로 넘길 것). 비교가 끝나면 쓰던 중이라도 2 ~ 4번 먼저. 대상 고르기 판은 새 판에 안 넣고 시험이 끝나면 announcement에 알린다.
2. **비교 읽기**: 서비스 `kk-baby-grid`가 시험(`test.log` · 에너지 장부 포함) → `hum_voice_size` 끔/켬 × 건넴 0.5 · 0.3 · 0.15 · 0, 2,000스텝 → `voice-<false|true>-gift-<값>.txt` → `done`. 볼 줄: 살아 있는 몫(70 · 352스텝) · 빤 스텝 에너지 변화 중앙 · 어른 굶음/해 암컷 · 끝 머릿수. 값은 status 관찰 칸에. 소리 고침을 켜도 빠는 스텝이 마이너스면 `hum_rmr_brain` 1.0(설정만 · `_rmr`는 뇌 몫 0.2 가정, 어른은 0.50)을 비교에 더한다.
3. **새 판**(굶음 고침만): e-all 묶음 + `hum_voice_size=1` + `hum_birth_gift=<머릿수가 버틴 가장 낮은 값(0 아님)>` · 코드 `runs/code-d130b83` · `d2-on` 91,700,000에서 · preflight. e-all · e-mix · e-homeo는 announcement가 06:05에 껐다(다시 안 띄움) — 대조는 꺼진 e-all의 같은 스텝 창(끝 92,422,617). 멈출 판 물을 필요 없이 available 4GB · 부하만 확인하고 띄운다.
4. 띄운 뒤 `bash runs/wk/watch-d.sh 800 "<판>"`을 백그라운드로 · 1만 · 2만 스텝에 머릿수와 재주입을 announcement에 보고. 버티면 그 체크포인트에서 건넴을 한 단계 더 낮춰 가른다.
5. 사람 값 근거(검색 요약만 · 원문 미확인): 갓난이 지방 몸무게의 12%(3.5 kg) · 쉬는 대사 55 ~ 70 kcal/kg/일 · 울음 대사 +13% → 사람 비율 건넴은 약 0.05(추정). 건넴 0이면 갓난이 0.063.
6. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 12/10 뒤 `fecund-gene` · `herb` 합치기(`hum_p` 162는 `hum_voice_size`가 씀) · 출산 어미 사망 / 다음 코드 고칠 때 `pred_throw_release`(던진 이 ≠ 붙잡힌 이일 때만 놓기).

## sonnet + advisor opus 시험 기록
첫 세션: advisor 1번 · 다시 고친 것 1번 · 공용 잠금 대기 · 메모리 부족. 둘째: advisor 1번 · 설정 통째 출력으로 맥락이 빨리 참(25만) · 공용 잠금 대기(engine2 측정 약 40분).

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지.
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — 비교 서비스 · engine2 판
- `ls runs/wk/baby-1207/; tail -3 runs/wk/baby-1207/test.log` (메인 체크아웃에서)
- 끝난 것: `hum_voice_size`(9131254) · status 소모 분해(a3f957d)

## 교훈 (상황 → 찾을 곳)
- 시험 · 캐시: 코드 사본 안에서 pytest를 돌리면 그 캐시를 판이 그대로 쓴다. `flock /tmp/kk-py.lock` + 새 `NUMBA_CACHE_DIR`. `memcap`은 여유가 적으면 상한을 낮춘다.
- 설정 확인은 필요한 키만 뽑는다(`config.json` 통째 출력은 맥락 수만).
- 출발 체크포인트 경로는 손으로 적고 `run.json`의 `parent_npz_sha256`을 대조.
- 꺼짐일 때 비트까지 같아야 하는 시험이 있다 — 새 식은 스위치 안에서만.
- git은 `git -C <폴더>`(훅). 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
