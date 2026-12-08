# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 22:52 ET · 스물일곱째 세션: 합친 뒤 실패 원인 가림 · 던지기 버그 고침(fix-1207) · 합치기 → main 남음
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 아직(1번)

**메모리 규칙(12/07 21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.

1. **전체 시험 마저 보고 → 합치고 → main**(announcement 22:46 지시). 자리는 모두 `runs/wk/` 아래.
   - `kk-e2-full`이 `merge-1207`(12f52d97)을 파일마다 돌리는 중. `merge-full/`의 `done` · `failed.txt` · `full.log`. **`done` 전에는 `merge-1207` 파일을 고치지 않는다.** 감시해 주는 곳이 없다 → 한 번짜리 예약(CronCreate · 23:07에 건 `a69e1485`가 CronList에 없으면 다시).
   - 22:50까지 실패 12파일(해시 9 · clonevillage · eta_gene_floor · evo_merge)은 원인을 알고 로컬 가지 `fix-1207`(e47ee9cb · 자리 `fix-1207/`)에서 고침. `test_tools` 던지기 0도 거기서 고침(통과 확인). 새로 나는 실패만 가른다.
   - `done` 뒤: `merge-1207`에 `fix-1207`과 engine의 `build-1207b`(c81fd07c · 구현 넷)를 합침(글자 충돌 없음) → origin/main도 합침 → 실패했던 파일 + 바뀐 파일에 걸리는 시험(던지기를 켠 시험 · `test_tools` · `test_aim` · `test_attack_team` · combo)을 같은 `NUMBA_CACHE_DIR=merge-full/nbc`로 다시 → 통과하면 main push → announcement 보고. 통과 전에는 main에 올리지 않는다.
   - announcement 22:52: main을 급히 올릴 필요 없음 · engine이 `fix-1207`로 측정을 다시 걸므로 **그 가지와 두 커밋(1bfc344a · e47ee9cb)은 rebase · amend · 옮기기 금지** · 던지기 시험은 새로 짓지 않음 · main에 올리면 커밋과 남은 실패 수를 알린다.
   - 던지기 버그: engine 2978b3cf에서 `world.py`의 `throw_pass`가 `if cfg.aim_grab:` 안으로 밀림. **지금 main에도 있다**(본판 설정은 던지기 켬 · 붙잡기 끔 → 안 던짐). engine의 combo_tool 못 박은 해시가 이 상태에서 찍혔다면 달라질 수 있다(미확인).
2. 시선 · 걷기 켤지는 announcement 답 대기(22:03 보고: 뚜렷한 해 없음 · 둘째 씨앗 굶음 0.0174 → 0.0211). 갈라 보라면 `runs/wk/combo-hash/gw.sh`에서 스위치 하나씩.
3. 상구 먹이 문제는 engine3 몫. `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3도 읽는다 — 지우지 않는다.
4. 뒤로 미룬 것:
- 제안(announcement에 한 줄 물은 뒤): 해시 시험 9파일이 손 목록 대신 `kernels.HASH_DEFAULTS`를 읽게 하기 — 새 칸에 두 번 깨졌다.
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
- `systemctl --user list-units 'kk-*' --no-legend; free -h` — `kk-e2-full`이 아직 있는지 · 남은 메모리
- `cd .claude/worktrees/engine2/runs/wk/merge-full; tail -5 full.log; cat failed.txt; ls done` — 어디까지 · 새 실패
- 끝난 것: 해시 실패는 새 칸 `gr_hold` · `gr_by`뿐(기대값 그대로 10개 통과 · 꺼진 동작 안 바뀜) · announcement · engine에 보고함(22:50)

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯\|해시' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
