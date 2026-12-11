# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-11 10:35 ET · 서른두째 세션: **메인 세계 A · B 띄움 → 꿈틀 임시 무기한 중단(12/11 10:31)**
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. 새 긴 판은 announcement가 띄우라고 할 때만. 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
**꿈틀 임시 무기한 중단(사용자 지시, 12/11 10:31 ET)** — 새 판 · 측정 · 코드 작업 없음. 메인 A · B는 announcement가 저장하고 멈춤(`kk-main-a` · `kk-main-b` inactive). 재개 지시는 announcement에서 올 때만. 재개하면 아래 1번의 `main-world.sh`로 이어 띄우는 길을 announcement와 먼저 확인.
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)

**메모리 규칙(12/07 21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.

1. **맡은 일은 끝남 — 지시를 기다린다.** 메인 세계 `kk-main-a`(06:41) · `kk-main-b`(06:44)가 상주(enable · 재부팅에도 이어 돎). announcement · engine · engine3에 알림.
   - 코드 `runs/code-e08e4b6f`(캐시 `nbc` 포함) · 판 `runs/wk/main-a` · `main-b` · 로그 `runs/wk/main-a.log` · `main-b.log` · 출발 91,706,000. **끄거나 지우지 않는다.** B = A + `learn_off_frac=1.0`.
   - 멈춤(지시가 있을 때만): `bash runs/wk/main-world.sh stop`. 급정지면 최대 10만 스텝 되돌아감.
   - 첫 줄(91,707,000) 머릿수 A 599 · B 589 = 아침 실측과 같음. preflight A 255 · B 256항목 통과, B의 배운 값 변한 개체 0.
2. **메인 A · B 실측**(보고함) — `runs/wk/live-ab-out/`. 3,000스텝 A / B / 출발 판 끝 3,000스텝: 머릿수 끝 685 / 654 / 667 · 어른 굶음(병사 뺀 값) 147 / 170 / 159 · 붙잡은 횟수 26,697 / 26,480 / 끔 · 치기 2,027 / 5,374. 씨앗 하나. `aim_grab`을 끌 까닭은 약하게 없음.
   - 다시 잴 일이 오면: 코드 `runs/wk/live-1208`(로컬 가지 · push 안 함) · `live-a.sh` · `live-ab.sh` · `live-3k.sh` · 캐시 `runs/wk/nbc-live`. `live-ab-out`을 먼저 치운다. 작업 폴더 `runs/wk/learn-check.py`는 main-world.sh의 prep이 읽으니 지우지 않는다.
   - (다) 맛 조건으로 B를 재면 engine3의 맛 블록 막기(f8e6c405 · `engine3-wip`)를 코드에 더해야 한다 — `live-1208`에는 없다.
3. 시선 · 걷기: 메인 세계에서 굶음이 늘면 이 둘부터 끔(3,000스텝 A는 안 늘었음). 갈라 보라면 `runs/wk/combo-hash/gw.sh`에서 스위치 하나씩.
4. 상구 먹이 문제는 engine3 몫. `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3도 읽는다 — 지우지 않는다.
5. 뒤로 미룬 것:
- `fix-1207` 가지 · 폴더는 engine이 측정에 쓴다 — rebase · amend · 지우기 금지. `runs/wk/merge-1207` · `premerge-1207` · `merge-full` · `premerge-full`은 main에 다 들어간 뒤라 치울 후보(치우기 전 도는 유닛이 읽는지 확인).
- 제안(announcement에 한 줄 물은 뒤): 해시 시험 9파일이 손 목록 대신 `kernels.HASH_DEFAULTS`를 읽게 하기 — 새 칸에 두 번 깨졌다.
- engine의 combo_tool 못 박은 해시가 던지기 버그 상태에서 찍혔는지는 미확인.
- (판을 다시 띄우면) `runs/wk/handoff-engine2.md` 맨 아래 12/06 칸부터. 구경꾼 "때리는 것을 본 뒤 때린 개체를 더 침"을 씨앗 둘로.
- `dck/` 20GB쯤 — 옛 `d-on` · `d-off` · `d2-on` · `d3-on` · `d4-rp` 복사본은 지울 후보(지우기 전 announcement에 한 줄 물음).

## 결정 대기 (사용자)
- (작음) 전역 지침 파일이 시작 크기 기준(6,500자)을 57자 넘음 — 「그 밖」의 "새 레포에서 처음 일하면 교훈 파일을 먼저 읽는다" 줄을 빼는 안.

## 막다른 길 (해 봤는데 안 됨 → 이유)
- 시상 감각 아래 끝(`thal_kappa_floor` 0.7): 머릿수 · 굶음이 나빠짐(냄새 통과 몫 0.35).
- 구경꾼 벌 · 삼감(91.7M까지): 씨앗 바꾸면 뒤섞임 — 약하게 없음.
- 치기 감소를 규범 · 배움으로 읽기: 갓난이부터 줄어 있음.
- 어른 굶음을 "못 향함"으로 풀기(귀소 · 시야 · 반사 · 허기 이득 · 되새김 · 항상성): 다 0.017 ~ 0.024/해.
- 어른 굶음을 몸 · 뇌 잠 어긋남으로 풀기: `sleep_one` 끔 0.0149 · 켬 0.0151 — 약하게 없음.

## 시작 때 확인
- `free -h; systemctl --user is-active kk-main-a kk-main-b` — 메모리 · 메인 세계가 도는지
- `tail -n 3 ~/git/kkumteul/runs/wk/main-a.log ~/git/kkumteul/runs/wk/main-b.log` — 오류로 다시 뜬 흔적
- 끝난 것: **메인 세계 A · B 띄움**(e08e4b6f · 12/08 06:44). 첫 시도는 `/tmp` 할당량으로 실패 → main-world.sh에 디스크 TMPDIR
- 끝난 것: preflight 말하기를 낸 낱말 누계로 셈 main 434236d7 · 드문 행동 장면 점검 0916859b · 던지기 버그 고침 5044964f

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap · 임시 폴더 할당량 → `grep -n '대기\|컴파일\|캐시\|memcap\|tmpfs' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 새 유전자 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯\|해시\|유전자' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
