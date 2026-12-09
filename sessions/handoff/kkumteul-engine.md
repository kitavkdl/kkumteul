# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-09 06:25 ET · 백스물셋째 — 굶음 줄이기 닫음(4789f9e9) · 어른 굶음 직전 측정 도구 지음(0282caf2) · 측정 사슬 도는 중. 지난 경과 · 교훈 전문은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(push는 `git push origin HEAD:main`만), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`. status · 인수인계 커밋은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언)
- (12/09 05:22) 어른이 굶어 죽기 직전 구간이 "안 먹어서(미섭식)"인지 "먹었는데 더 써서(과소비)"인지 가르기 → 측정 중(1번). 기저핵 누르기 고쳐졌는지 한 줄은 보고함(`hum_orexin` 0.22 켜짐 · `brain2_gate_kappa` 0.5 그대로 → 걸음 수로 직접 확인)

1. **어른 굶음 직전 측정(측정만 · 새 코드 없음)**: 메인 A 92,080,000(10년 통) · 씨앗 12 · 13 · 14 · 각 1만 스텝. 유닛 `kk-e1-death`(사슬 `runs/wk/death-1209/chain.sh`: 점검 통과 → s12 06:20 시작 → s13 → s14, 판당 약 30 ~ 40분 · 공용 잠금 · 시작 여유 7G · 상한 6G). 로그 `runs/wk/death-1209/s1{2,3,4}.log` · 결과 `runs/wk/death-1209/out/s1{2,3,4}.npz`.
   - 끝나면: `python scripts/death_window_read.py runs/wk/death-1209/out s12 s13 s14`(먼저 `--list-funcs`로 함수 이름을 보고 스크립트의 `CAT`(치기 · 건넴 · 젖 · 몸 · 출산) 매핑이 맞는지 확인). 읽기 스크립트는 점검 결과로 `--list-funcs`만 시험했고 본 표(창 15개 · ㉠ ㉡ ㉢)는 아직 안 돌려 봄 → 고칠 수 있음.
   - 주의: 점검 60스텝에서 죽은 어른 7이 전부 `sickdeath`(reap = 병 · 영양으로 에너지 0)였다. "굶음 어른"(cause 0 · 병 아님)이 비면 병 죽음과 합쳐 본다.
   - 가를 꼴: ㉠ 먹은 양 0 근처인 긴 창 반복(그때 잠 · 걸음 · 치기) ㉡ 병 · 큰 소모 창 ㉢ 늘 조금씩 적자(15살 앞뒤 스텝당 수지). 한 꼴이 굶은 어른의 절반 넘으면 "있음", 느슨하게. 덤: 4년 판 "덜 써서 덜 먹었나"는 이 기록의 걸음 수 · 먹은 양으로 갈음(새 판 없음).
   - 끝나면 결과 커밋 + `wayfinder/stage2-4/results.md` 끝 절 + `docs/status.md`(관찰 · 해석) + announcement에 한 장 보고.
   - 죽으면(rc=137): 새 캐시 첫 컴파일은 5G도 넘음(6G로 올림) · 캐시는 이미 데워짐. 도는 스크립트(`run.sh` · `chain.sh`)는 유닛을 멈추고 고친다.
2. 메인 세계 A · B(engine2 담당 · 코드 e08e4b6f): `kk-main-a` · `kk-main-b`를 끄지 않는다. `runs/code-e08e4b6f` · `runs/wk/main-a` · `main-b`는 건드리지 않는다(저장 읽기만).
3. 뒤로(메인 세계 결과 전에는 새로 짓지 않음): 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기 / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩. 공용 잠금 `/tmp/kk-py.lock`(engine3와 번갈아).
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3G ~ 4G` · `<레포>/.venv/bin/python`).
- 꺼짐 해시 `runs/wk/offhash20.py <코드 폴더>` · 사람 해시 `runs/wk/build-1207b/humhash.py`.

## 결정 대기(사용자) — 판을 막는 것 없음
- `runs/wk/starve-1208/{ramp-s1,ctl,ramp-s2}` 저장(각 2GB) 정리 여부 · 옛 `runs/wk/warm-*` 10개(announcement가 여쭙는 중).
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산은 임시 값. 판 비교 지표를 한 생애 먹은 양에서 겨루기로 바꿀지.

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `systemctl --user is-active kk-e1-death; ls ~/git/kkumteul/runs/wk/death-1209/out; tail -2 ~/git/kkumteul/runs/wk/death-1209/s1*.log | cut -c1-120; free -m | sed -n 2p` — 측정 사슬 · 결과 · 메모리
- 끝난 것: 굶음 줄이기 닫음(4789f9e9) · 어른 굶음 직전 측정 도구(0282caf2 · 점검 통과)

## 교훈 (상황 → 찾을 곳)
- `memcap` 작업 멈추기 · 첫 컴파일 · 새 개체 필드 · 새 유전자 블록 · `--b2g-set` · rc=139 → grep -n '교훈' -A10 <작업 폴더>/runs/wk/handoff-engine-archive.md
- ★ 세계 파일에서 부르는 모듈 이름을 파이썬 껍데기로 바꿔 감싸면 새 캐시 컴파일에서 numba 타입 오류(같은 모듈의 numba 함수가 그 이름을 전역으로 씀). 모듈 자체가 아니라 세계 파일의 이름만 껍데기(`_Px`)로 바꾼다.
- ★ `systemd-run`엔 절대 경로 · systemd 유닛에는 `~/.local/bin`이 없다 · 도는 bash 스크립트는 제자리에서 고치지 않는다(유닛을 멈추고 고침).

## 원칙
서두르지 않는다 · 한 번에 한 가지만 다르게 · 작은 세계에서 먼저 · 배울 거리 없이 띄우지 않기 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
