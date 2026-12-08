# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-08 04:53 ET · 서른째 세션: 메인 A · B 실측 끝 · 메인 세계 띄우기 준비를 넘김
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다**(준비만). 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
사용자 취침 중(2026-12-08 01:10 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)

**메모리 규칙(12/07 21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.

1. **메인 세계 띄우기 준비**(announcement 12/08 04:49 · **아직 띄우지 않는다**) — 아직 손대지 않음. 준비되면 띄우는 명령과 함께 announcement에 알린다. 넣을 것:
   - ① 출발점은 A · B 모두 `runs/wk/gift-1207-0.3`의 91,706,000 ② 설정은 원본 레포 `runs/wk/main-a-1208.sets`, B는 + `learn_off_frac=1.0` ③ 코드는 **engine이 learn_off를 main에 합친 커밋**을 얼린 사본 하나로 둘 다 ④ 서버가 다시 켜져도 이어 도는 방식 · 체크포인트 정리(prune) · 메모리 상한 · 디스크 어림 ⑤ 한 세계의 스텝 속도와 하루 스텝 수
   - 띄우는 순간의 available 문턱과 컴파일을 차례로 하는 법도 넣는다(04:49에 스왑 11.5 / 12.1GB라 둘을 함께 띄울 자리가 없었음).
   - 이번에 본 값(부하 중 · 2스레드): 3,000스텝이 불러오기까지 약 8분 30초(≈ 초당 6스텝 · 하루 50만 안팎 — 어림) · 데운 캐시 한 판 RSS 약 1.4G · 3,000스텝 판 폴더 980M(무엇이 차지하는지 미확인) · 디스크 여유 117G.
   - 읽을 곳: `docs/how-to-run.md` · `deploy/` · prune은 `.claude/worktrees/engine/runs/wk/prune.sh <판 폴더>`.
2. **메인 A · B 실측 끝**(announcement에 보고함) — `runs/wk/live-ab-out/`. preflight A · B 통과 · B는 목록의 배운 값 20줄이 안 변함(소뇌 cb_w · 무뎌짐 hab은 변함).
   - 3,000스텝 A / B / 출발 판 끝 3,000스텝: 머릿수 끝 685 / 654 / 667 · 어른 굶음(병사 뺀 값) 147 / 170 / 159 · 붙잡은 횟수 26,697 / 26,480 / 끔 · 치기 2,027 / 5,374. 씨앗 하나. `aim_grab`을 끌 까닭은 약하게 없음.
   - 다시 잴 일이 오면: 코드 `runs/wk/live-1208`(로컬 가지 · push 안 함) · `live-a.sh` · `live-ab.sh` · `live-3k.sh` · 캐시 `runs/wk/nbc-live`. `live-ab-out`을 먼저 치운다.
   - (다) 맛 조건으로 B를 재면 engine3의 맛 블록 막기(f8e6c405 · `engine3-wip`)를 코드에 더해야 한다 — `live-1208`에는 없다.
3. 시선 · 걷기: 실측에서 굶음이 늘면 이 둘부터 끔(이번 A는 안 늘었음). 갈라 보라면 `runs/wk/combo-hash/gw.sh`에서 스위치 하나씩.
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
- `free -h; systemctl --user list-units 'kk-*' --state=running --no-legend` — 메모리 · 도는 판
- `git -C /home/jiyul/git/kkumteul fetch -q; git -C /home/jiyul/git/kkumteul ls-tree --name-only origin/main kkumteul/learn_off.py` — engine이 learn_off를 main에 합쳤나(빈 출력이면 아직)
- 끝난 것: preflight 말하기를 낸 낱말 누계로 셈 main 434236d7 · `test_preflight.py` 286 통과 1 건너뜀(컴파일 끔)
- 끝난 것: 드문 행동 장면 점검 main 0916859b · 던지기 버그 고침 main 5044964f

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 새 유전자 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯\|해시\|유전자' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
