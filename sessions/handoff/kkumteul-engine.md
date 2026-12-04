# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-04 16:25 ET · 여든째 엔진 세션(12/04 14:57 ~ 16:25 · 맥락 21만에서 교대): 맞은 기억 대책 둘 커밋(`c0979c9`) · 바탕 값에 셋을 넣음(`d10d6c5`) · 끔 팔의 태아 칸 누수를 찾아 고침 + 체크포인트 정리 도구(`3776de8`) · 끔 팔 맛보기 버팀(status `6458570`) · D 판 띄우기 전 알림 보냄(16:23).
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 진화 시뮬레이션(엔진 판) 전담. 최종 목표 셋(① 규범 · 법 → ② 철학 → ③ 시뮬레이션 인지 — 순서대로 · 장기 방향). 사용자 말은 announcement가 옮기고 보고도 announcement로만(SendMessage). 작업 폴더 = `.claude/worktrees/engine`(가지 `engine` · push는 `git push origin HEAD:main` — 거절되면 fetch · merge 뒤 다시). 검토는 레포 규칙으로 없음. `<보관>` = `sessions/handoff/archive/kkumteul-history.md`.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동 — announcement가 옮긴 결정은 메모리와 초안에 있다)
- (이 세션에 사용자가 친 말 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(답할 말 없음)
1. **★ D 판을 띄우기 전에 메모리부터 확인한다(announcement 16:24 요청)**: 16:24에 판 없이 available 6.4GB · 부하 2.1 — 두 팔 합 8GB면 모자란다. 두 팔의 실측 최대 메모리를 맛보기 기록으로 대조하고(켬 2.5GB쯤 · 끔 미측정 — 캐시 데우기나 짧은 맛보기에서 `ps` RSS로 잰다), 모자라면 한 팔씩 시차를 두거나 놀고 있는 세션 정리를 announcement에 청한다. **띄운 뒤 available 1GB 아래로 떨어지면 멈추고 보고.**
2. **작업 폴더의 `runs/wk/handoff-engine-draft.md`를 읽고(10KB 안쪽 유지 — 고쳐 쓰고, 밀려나는 것은 `runs/wk/handoff-engine-archive.md` 끝에 · 시험/판 대기에 서브에이전트를 붙이지 않는다) 초안 1번 = D 판 띄우기**: announcement에 막는 답이 와 있으면 그것부터 → `bash <레포>/runs/mkcode.sh <main 끝 커밋>` → `WARM=1 bash runs/wk/launch-d.sh <커밋> on` · `off`(캐시 데우기) → 1번의 메모리 확인 · engine2 분석(상한 6G)과 조율 → `bash runs/wk/launch-d.sh <커밋> on` · `off` → announcement · engine2에 알림. 바탕 끝(= `launch-d.sh`의 `BASE` 기본값) = `<레포>/runs/wk/taste-d-on2-vr32-hit-20k/checkpoints/ckpt_000090619221.npz`.
3. D가 뜬 뒤: 두 팔이 도는지 · 재주입 0인지 · 끔 팔의 해마 출력 유전자가 0인지(`runs/wk/genes_an.py` — 평균이 아니라 0 아닌 개체 수) 한 번 본다. engine2가 맞은 기억 측정값(`hitwrite_an.py` · `caexp_an.py`)을 보내오면 status의 12/04 15:4x 줄 옆에 관찰로 적는다(지금은 "미측정").
4. 원칙: 서두르지 않는다 · 사람 몸 · 뇌라는 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 · 사건 · 각본 금지 · 값은 사람 실측과 출처.

## 결정 대기 (사용자) — 판을 막는 것 없음
- 손으로 멈춘 옛 판 8개(`<레포>/runs/wk/ON-s11` · `ON-s12` · `OFF-s11` · `OFF-s12`와 `old-` 넷)의 중간 체크포인트 11개 · 10GB쯤: 끝났다는 표지(`done`)가 없어 정리 도구가 자동으로는 안 건드린다. 지워도 된다는 답이 오면 `bash runs/wk/prune.sh <판 폴더> --dry-run`으로 본 뒤 `--force`(끝 체크포인트는 남음). **답이 오기 전에는 지우지 않는다**(announcement 16:24).
- 해마 "호감 → 다가감" 줄을 켬(거울 값 −1.0 · 임시): 특정 행동을 겨냥한 장치로 보면 이 한 줄만 뺀다.
- 시야 거리 16 → 32(임시값 · 출처 얕음): 바탕 값으로 올림 — 뒤집으면 바탕을 다시 만든다(preflight `vision_range` 줄).
- 포식자 12마리: 사람 쪽(포식 사망 0 ~ 7%)으로 정함. 뒤집으면 `pred_*_max`와 preflight 사람 값 두 줄.
- 저장 상한(`hum_store`)을 켜면 바탕이 2천 스텝 안에 무너진다: ① 첫 D 판은 끔(지금) ② 버티는 시간을 3 ~ 4년으로 ③ 세대에 걸쳐 서서히.
- D 뒤에 따로 올릴 "행동 유도" 잔재: 짝 고르기가 뇌를 안 거침 · 세로토닌/코르티솔이 치기 명령을 직접 줄임 · `norm_enabled` · `bush_single`.

## 막다른 길
- 사춘기 불임기로 첫 출산을 2년 늦추기 → 0.8년만. 초경 14.0 → 14.8세도 0.7년만(17.4 → 18.1세 · 사람 19.7).
- 병을 켜면 밀도가 내려가 굶음이 줄 것 → 안 줄었다(줄인 것은 임시값이던 영양 바닥 사망을 사람 값 0으로 둔 것).
- 꺼림 쓰기 곱을 max(옥시토신 곱, 노르아드레날린 터짐)으로 → 해마가 읽는 터짐은 앞 스텝 값이라 지금 곱 0.43보다 작아 아무것도 안 바뀐다(곱 1로 떼는 꼴로 바꿔 넣음).
- 굶음 줄은 작업 폴더 `runs/wk/handoff-engine2-starve.md` · 앞선 것은 grep -n '엔진 인수인계 본문(2026-1' `<보관>` | cut -c1-160

## 시작 때 확인
- `df -h / | tail -1; free -m | sed -n 2p; uptime; git -C <작업 폴더> status -sb | head -5` — 디스크 · 메모리 · 부하 · 커밋 안 된 것이 없는지
- `systemctl --user is-active kk-d-on kk-d-off; ps -eo pid,etime,rss,args --sort=-rss | grep -E 'kkumteul\.run|_an\.py|[p]ytest' | grep -v grep | cut -c1-120` — D 판이 이미 떠 있는지 · engine2 분석이 도는지
- 끝난 것: 맞은 기억 대책 둘 + 바탕 값 셋(`c0979c9` · `d10d6c5` · 켠 맛보기 140년 버팀 · 사용자 16:00 "둘 다 그대로 둔다")
- 끝난 것: 태아 칸 누수 고침 + 체크포인트 정리 도구(`3776de8` · `scripts/ckpt_prune.py` · `runs/wk/prune.sh` · 띄우기 스크립트 넷에 붙임 · 메모리 `kkumteul-ckpt-prune-rule-1204`)
- 끝난 것: 끔 팔 맛보기 `taste-d-off4-20k` 버팀(15세 0.553 · 재주입 0 · 해마 출력 0 아닌 개체 0 · status `6458570`) — `taste-d-off3-20k`는 누수로 버린 판

## 교훈 (상황 → 찾을 곳)
- 팔을 가른 판의 유전자 확인 · 끝나지 않는 `pgrep -f` 대기 · 생명표 줄 거르기 · 시험 도는 동안 고쳐도 되는 파일 → grep -n '^### ☆ 여든째' -A 5 작업 폴더 `runs/wk/handoff-engine-archive.md`
- 판 폴더를 지우기 전 · 삭제 명령이 안전 검사에 막힘 · 대책의 식을 짓기 전 → grep -n '^### ☆ 일흔아홉째' -A 5 같은 파일
- 판이 2분 만에 "끝"으로 나오면 · 판이 줄 서 있는 동안 커널 코드를 고치지 않는다 · push 거절 · 시각은 `date`로 → 작업 폴더 `runs/wk/handoff-engine-draft.md` "교훈"
- 다른 세션이 옮긴 요청이라도 `CLAUDE.md` · 설정은 사용자가 직접 말해야 고친다 → 메모리 `kkumteul-materials-not-behaviors-1203`
