# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-08 00:57 ET · 스물아홉째 세션: 드문 행동 장면 점검 main 반영(0916859b) · 실제 실측만 남음
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 사용자 의견(12/08 00:32 · 00:38): 켠 행동이 실제로 일어나는지 띄우기 전에 보고, 드문 행동은 장면을 만들어 강제로 일으켜 본다 → 장면은 지음 · 실제 실측은 아직(1번)

**메모리 규칙(12/07 21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.

1. **메인 A 실제 실측**(announcement 12/08 00:55). 메모리는 **engine3의 배움 비교가 먼저** — 비는 때 돌리고, 메인 세계를 띄우기 전에는 꼭 끝낸다.
   - 설정은 `runs/wk/live-a.sh`에 담음: 출발 `runs/wk/gift-1207-0.3` 끝 체크포인트(91706000) · `e-fed.sets` + 켬 목록 · `--want`. 인자 없이 돌리면 설정 검사만(12/08 00:56 통과 221항목).
   - 실측(engine2 폴더에서 · 새 캐시라 컴파일 30 ~ 40분):
     `memcap --bg kk-e2-live --log $PWD/runs/wk/live-a.log --max 4G -- env NUMBA_CACHE_DIR=$PWD/runs/wk/nbc-live bash $PWD/runs/wk/live-a.sh live`
     (코드는 `runs/wk/fix2-1207` · 다른 코드를 볼 때는 `W=<폴더>`를 env에 더한다. 띄울 main이 더 나아갔으면 먼저 합친다)
   - 완료 기준: `preflight 통과` + `장면 던지기 ≥ 1`(장면이 안 돌면 실패) → announcement에 보고.
   - 원래 코드인데 던지기 0번이면 버그라고 적기 전에 고른 개체의 `hm_hold` · `a_held`를 찍는다(갓난이를 먼저 안았거나, 후보가 비어도 문구는 "0번").
   - 조합 행동(`aim_combo` · `aim_grab`)은 지금 끔 — engine의 grab 측정을 보고 켜기로 하면 그 설정으로 한 번 더.
2. **메인 B**(`learn_off_frac=1.0`): engine의 learn_off가 main에 들어온 뒤 같은 방법으로.
3. 시선 · 걷기: announcement 인수인계에 "후보"(실측에서 굶음이 늘면 이 둘부터 끔). 갈라 보라면 `runs/wk/combo-hash/gw.sh`에서 스위치 하나씩.
4. 상구 먹이 문제는 engine3 몫. `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3도 읽는다 — 지우지 않는다.
5. 뒤로 미룬 것:
- `fix-1207` 가지 · 폴더는 engine이 측정에 쓴다 — rebase · amend · 지우기 금지. `runs/wk/merge-1207` · `premerge-1207` · `merge-full` · `premerge-full`은 main에 다 들어간 뒤라 치울 후보(치우기 전 도는 유닛이 읽는지 확인).
- 제안(announcement에 한 줄 물은 뒤): 해시 시험 9파일이 손 목록 대신 `kernels.HASH_DEFAULTS`를 읽게 하기 — 새 칸에 두 번 깨졌다.
- engine의 combo_tool 못 박은 해시가 던지기 버그 상태에서 찍혔는지는 미확인.
- (판을 다시 띄우면) `runs/wk/handoff-engine2.md` 맨 아래 12/06 칸부터. 구경꾼 "때리는 것을 본 뒤 때린 개체를 더 침"을 씨앗 둘로.
- `dck/` 20GB쯤 — 옛 `d-on` · `d-off` · `d2-on` · `d3-on` · `d4-rp` 복사본은 지울 후보(지우기 전 announcement에 한 줄 물음).

## 결정 대기 (사용자)
(없음)

## 막다른 길 (해 봤는데 안 됨 → 이유)
- 시상 감각 아래 끝(`thal_kappa_floor` 0.7): 머릿수 · 굶음이 나빠짐(냄새 통과 몫 0.35).
- 구경꾼 벌 · 삼감(91.7M까지): 씨앗 바꾸면 뒤섞임 — 약하게 없음.
- 치기 감소를 규범 · 배움으로 읽기: 갓난이부터 줄어 있음.
- 어른 굶음을 "못 향함"으로 풀기(귀소 · 시야 · 반사 · 허기 이득 · 되새김 · 항상성): 다 0.017 ~ 0.024/해.
- 어른 굶음을 몸 · 뇌 잠 어긋남으로 풀기: `sleep_one` 끔 0.0149 · 켬 0.0151 — 약하게 없음.

## 시작 때 확인
- `free -h; systemctl --user list-units 'kk-*' --state=running --no-legend` — 실측을 돌릴 메모리 · engine3 비교가 끝났나
- `ls .claude/worktrees/engine2/runs/wk/live-a.*; git -C .claude/worktrees/engine2/runs/wk/fix2-1207 log --oneline -1 origin/main` — 실측 로그가 이미 있나 · main이 나아갔나
- 끝난 것: `preflight --live` · `--want` · 드문 행동 장면(던지기 · 치기 · 건네기 · 붙잡기) main 0916859b — 던지기 호출을 `aim_grab` 안으로 되돌린 코드에서 던지기만 0번 · `test_preflight.py` 285 통과 1 건너뜀(작은 세계 · 컴파일 끔)
- 끝난 것: 합친 코드 main 5044964f(던지기 버그 고침)

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 새 유전자 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯\|해시\|유전자' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
