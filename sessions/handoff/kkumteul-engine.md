# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-07 05:51 ET · 아흔여섯째 엔진 세션 — 갓난이 소모 원인(소리 값) 찾아 고침 · 건넴 비교 8판을 서비스로 돌림. 지난 경과는 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(가지 `engine` · `git push origin HEAD:main`), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`.

## 다음 세션이 이어서 할 것
0. 사용자 결정(announcement 전언 12/07 05:25): 굶음은 치명적이라 지금 고쳐 새 판을 띄운다(승인됨). engine 몫은 ① 아기 · 젖 · 출산 건넴(② 눈 가림은 engine2 · ③ 덤불 독차지는 ①② 뒤). 건넴은 한 번에 0으로 끊지 않고 조금씩. 주간 한도 79%라 이 일만.
1. **비교 결과 읽기**: 서비스 `kk-baby-grid`(`runs/wk/baby-1207/run.sh`)가 시험(`test.log`) → `hum_voice_size` 끔/켬 × 건넴 0.5 · 0.3 · 0.15 · 0, 2,000스텝씩 → `voice-<false|true>-gift-<값>.txt`, 끝나면 `done`(시험 실패면 `test-failed`). 처음에 백그라운드로 `until [ -f <그 폴더>/done ] || [ -f <그 폴더>/test-failed ]; do sleep 60; done`을 걸어 둔다. 볼 줄: 살아 있는 몫(70 · 352스텝) · 빤 스텝 에너지 변화 중앙 · 어른 굶음/해 암컷 · 끝 머릿수. 값은 status 관찰 칸에. 에너지 장부 시험은 `test.log`에서 처음 돈다(아직 통과 확인 전).
2. 소리 고침을 켜도 빠는 스텝이 마이너스면 젖 쪽: 젖 · 태아 건넴이 쓰는 `_rmr`는 뇌 몫 0.2를 가정하는데 어른 `brain_frac_adult`는 0.50 → `hum_rmr_brain` 1.0(설정만)을 비교에 더한다.
3. **새 판**: e-all 묶음 + `hum_voice_size=1` + `hum_birth_gift=<머릿수가 버틴 가장 낮은 값(0 아님)>` · 코드 `runs/code-d130b83`(캐시는 비교가 데움) · `d2-on` 91,700,000에서 · 대조 e-all(코드 8a33220 · 스위치 꺼짐은 같은 계산이어야 함) · preflight. available 4GB · 부하 확인, 모자라면 멈출 판을 announcement에 먼저 묻는다. engine2도 판 하나를 띄우려 한다.
4. 띄운 뒤 `bash runs/wk/watch-d.sh 800 "<판들>"`을 백그라운드로 · 1만 · 2만 스텝에 머릿수와 재주입 확인(지난번 11시간 놓침). 버티면 그 판 체크포인트에서 건넴을 한 단계 더 낮춰 가른다. announcement에 보고.
5. 사람 값 근거(검색 요약만 · 원문 미확인): 갓난이 지방 몸무게의 12%(3.5 kg · UNU 표) · 쉬는 대사 55 ~ 70 kcal/kg/일 · 울음은 대사 +13%. 갓난 지방 0.42 kg ÷ 어른 지방 약 12 kg(어른 값 미확인) ≈ 3.5% → 이 세계 에너지 약 0.28 → 건넴 약 0.05가 사람 비율(추정). 건넴 0이면 갓난이 0.063.
6. 뒤로: 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive의 3 · 4번) / 12/10 뒤 `fecund-gene` · `herb` 합치기(`hum_p` 162는 `hum_voice_size`가 씀) · 출산 어미 사망 / 다음 코드 고칠 때 `pred_throw_release`(던진 이 ≠ 붙잡힌 이일 때만 놓기).

## sonnet + advisor opus 시험 기록(첫 세션)
advisor 1번 · 다시 고친 것 1번(비교 서비스의 메모리 기준) · 막힌 일: 공용 잠금 대기(측정 하나 10분 넘겨 끔) · 메모리 부족(05:49 available 2.6GB · 부하 14)으로 새 판 못 띄움.

## 결정 대기(사용자) — 판을 막는 것 없음
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지.
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `free -m | sed -n 2p; cat /proc/loadavg; systemctl --user list-units 'kk-*' --no-legend | cut -c1-40` — 도는 판 e-all · e-mix · e-homeo + 비교
- `ls runs/wk/baby-1207/; tail -3 runs/wk/baby-1207/test.log` (메인 체크아웃에서)
- 끝난 것: `hum_voice_size`(9131254) · status 소모 분해(a3f957d)

## 교훈 (상황 → 찾을 곳)
- 시험 · 캐시: 코드 사본 안에서 pytest를 돌리면 그 캐시를 판이 그대로 쓴다. `flock /tmp/kk-py.lock` + 새 `NUMBA_CACHE_DIR`. `memcap`은 여유가 적으면 상한을 낮춘다.
- 출발 체크포인트 경로는 손으로 적고 `run.json`의 `parent_npz_sha256`을 대조.
- 꺼짐일 때 비트까지 같아야 하는 시험이 있다 — 새 식은 스위치 곱 1.0 안에서만.
- git은 `git -C <폴더>`(훅). 그 밖 → grep -n '교훈' <작업 폴더>/runs/wk/handoff-engine-archive.md

## 원칙
서두르지 않는다 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
