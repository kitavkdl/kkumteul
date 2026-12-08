# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 19:09 ET · 스물한째 세션: 흐린 기억 · 복기 main 올림 · 실측 보고 · 병사 측정 도는 중 · 다음은 합치기 연습
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 진행 중(1번)

1. **합치기 연습(announcement 19:08 지시 · 바로 시작)** — 합치기 담당은 engine2.
   - 새 로컬 가지 `merge-1207`(origin/main에서)에 engine의 조합 행동(`combo-wip`으로 알고 있음 · `git branch`로 확인)과 `engine3-wip`을 합쳐 겹치는 곳을 미리 푼다. 작업은 `runs/wk/merge-1207/`에 따로 만든 worktree에서(2번 측정이 engine2 폴더의 코드를 읽는 중).
   - announcement가 merge-tree로 본 충돌: main × engine = `brain2.py` · `brain2_core.py` / main × engine3-wip = `brain2.py` / engine × engine3-wip = 그 둘 + `brain2_sc.py`.
   - 배치 번호 · `rng.py` 용도 번호(뒤에만 덧붙임) · 상태 배열이 서로 안 겹치는지 본다.
   - 두 세션의 작업 폴더와 가지는 **건드리지 않는다**(둘 다 아직 바뀌는 중). 뜻이 갈리는 충돌은 engine · engine3에 직접 묻는다. **main에 올리지 않는다.**
   - 메모리가 빠듯함: import와 짧은 시험까지만. 전체 pytest는 engine · engine3가 끝난 뒤 한 번(announcement가 알림).
   - 끝나면 충돌을 어떻게 풀었는지 짧게 보고.
2. **병사 측정 읽기**(systemd `kk-e2-sick` · 팔 `s-off` · `s-mem` · `s-blur` · `s-floor` · `s-floor-need`.log · 폴더 `runs/wk/blur-1207/`). announcement가 `sick-done` / `sick-failed`를 지켜보다 "확인해"를 보냄. 스스로 대기 고리를 걸지 않아도 된다.
   - 맞게 돌았는지: 머릿수가 앞 측정과 같아야 함(끔 600 · mem 611 · floor 547 · floor-need 579). `s-blur`(기억만 · 무뎌짐 없음)는 새 팔.
   - 보고: 병사 · 병사 뺀 어른 굶음 → `docs/status.md` 관찰 줄에 덧붙이고 main push. announcement는 켬(기억 묶음 다섯) · 끔(`kappa_floor` · `kappa_need`) 권고를 받았고 병사 값을 보고 확정.
   - 켜는 값: `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1` · `brain2_replay_rem=true` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5`.
   - **끝나기 전에는 engine2 폴더에 origin/main을 합치지 않는다.** 끝난 뒤 합치고, 그다음 실행은 새 `NUMBA_CACHE_DIR`.
3. 상구 먹이 문제는 engine3 몫(물으면 값 · 도구 자리를 답한다). `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3도 읽는다 — 지우지 않는다.
4. 뒤로 미룬 것:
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
- `systemctl --user list-units 'kk-*' --no-legend; ls .claude/worktrees/engine2/runs/wk/blur-1207/` — 병사 측정이 끝났나
- `git -C .claude/worktrees/engine2 fetch -q; git -C .claude/worktrees/engine2 branch -vv; git -C .claude/worktrees/engine2 worktree list` — 합칠 가지 이름 · 상태
- 끝난 것: 흐린 기억 · 복기 · REM 소거 · 감각 풀림(기본 꺼짐) — main 45fa22cd + status 커밋

## 교훈 (상황 → 찾을 곳)
- 긴 대기는 백그라운드 고리가 메모리 압박에 꺼진다 → systemd 서비스 + 끝 표시 파일 + announcement가 깨움(`runs/wk/blur-1207/next.sh` 꼴).
- 측정이 코드를 읽는 중에 main을 올려야 하면 → `runs/wk/` 안 detached worktree에서 합쳐 `push origin HEAD:main`, 끝나면 `worktree remove`.
- 새 `NUMBA_CACHE_DIR` 컴파일은 부하가 높으면 30~40분 · 최대 약 5.6G(RSS + swap).
- 부위 파일을 고친 뒤 → **새 `NUMBA_CACHE_DIR`**(옛 캐시는 다른 파일의 수정을 못 봄).
- 잠금 규칙: `kk-py.lock`은 최대 메모리 4G 넘는 작업만 · 나머지는 available ≥ 상한 + 2G면 바로. 측정 팔 하나(데운 캐시)는 약 1.6G.
- 전체 시험은 `pytest -q tests`로(폴더 없이 부르면 `runs/wk/`의 얼린 사본까지 모음).
- `memcap --bg <이름> --log <파일> --max N -- 명령` — 이름과 `--`를 빠뜨리면 안 돈다.
- 뇌 배치 버전 · 블록을 늘리면 → 옛 버전 거절 시험(`B2_VERSION + 1`) · `grep -rn '"gate_e", "hab"' tests` · `state_hash` 꼬리 차례. fp · isp 칸은 `grep -rn "N_FP ==\|N_IS ==" tests`.
- 무뎌짐 측정은 `runs/wk/hab-1207/habmeas2.py` · 병사 포함은 `runs/wk/blur-1207/sickmeas.py` · 해시는 `runs/wk/eye-occ-1207/hash.py`.
- 함수 앞에 새 함수를 끼울 때 → 그 위의 `@njit` 장식자를 확인.
- 눈 · 감각을 고칠 때 → 감각 커널 · 상구(`brain2_sc.py`) · 몸 시야(`body._body_see_par`) 셋이 같은 일을 따로 한다.
- 옛 인수인계 초안은 stash `engine2-old-handoff-draft-1207`(1e51899). 공용 stash라 맨손 pop 금지.
- 한 번 읽어 "있음"으로 보고하지 않는다 → 씨앗 · 대조 팔. Bash의 `cd <폴더> && git …`는 훅에 막힘 → `git -C`. 레포 파일엔 "사용자".
