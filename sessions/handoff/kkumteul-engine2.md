# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 17:16 ET · 스무째 세션: 흐린 기억 · 복기 · 감각 풀림 짓고 WIP push · 검증 묶음 도는 중(아직 main에 안 합침)
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만(단계 끝 · 막힘). **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(아래 전달대로)
- announcement가 전한 말(12/07 16:48, 14:54의 목요일 연기는 **취소**): "…구현할 것들 싹다 하고, 필요하면 crew 수 더 늘려서 진행하고, 필요하면 develop 까지 진행한 다음에 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 아직(1번)

1. **검증 묶음 결과 읽기**(systemd `kk-e2-verify` · 17:11 시작 · 스크립트 `runs/wk/blur-1207/verify.sh` · 로그 `verify.log`). 차례 A 기준 해시 → B 새 해시 → C 전체 pytest → D 실측 팔 셋(`m-floor` · `m-floor-need` · `m-mem`.log). **끝날 때까지 작업 폴더의 `kkumteul/` · `tests/`를 고치지 않는다.** 기다릴 때는 백그라운드 until 고리(`해시 같음|해시 다름|== C rc=|== 끝` 또는 유닛 비활성).
   - 스크립트는 해시가 달라도 안 멈춘다 → `해시 다름` · 빈 `h-base.txt` · OOM이면 `systemctl --user stop kk-e2-verify` 뒤 고친다. 상한 3400M + swap 4G로 띄웠다(스왑 여유 3G뿐). 메모리로 죽으면 여유 날 때 `--max 6G`.
   - C에서 볼 곳: `test_brain2_replay.py` · `test_brain2_blur.py`의 장부 시험(둘 다 아직 통과 확인 못 함 — blur의 나머지 5개는 통과) · 새 `brain2_*` 설정의 회로 분류를 보는 preflight 시험.
2. 통과하면: origin/main 합치기(engine3 인수인계 커밋이 와 있음) → main push(**늦추지 말 것** — engine3가 `_bq` 뒤에 덧붙인다) → `docs/status.md` 관찰 · 기각 칸 · 갱신일 → announcement 보고.
   - 보고에 넣을 것: ① "h_l 0.000"은 측정 도구 버그, 실제 h_l 평균 0.450 · 좋아함만 켜면 어른 굶음 0.0153/해(끔 0.0155) · 머릿수 615→576(끔 600) · 줄어든 좋아함 약 9% · 깬 때 D<1 몫 0.953 ② 감각은 `m-floor*`의 시야 · 냄새 통과 몫과 굶음(맛 묶음은 들어온 값 합이 0이면 "맛 입력 없음") ③ 설계 요약에 없던 둘: `brain2_thal_kappa_need`(몸의 모자람이 감각 습관화 아래 끝을 풂) · 또렷한 기억은 같은 일의 덜 아프거나 덜 놀란 뒤끝이 안 덮음 ④ 판정은 팔 하나라 "약하게".
   - 켜는 값: `brain2_hipp_blur=0.5` · `brain2_replay_ctx=0.1` · `brain2_replay_rem=true` · `brain2_hab_act=0.5` · `brain2_hab_like=0.5` · `brain2_thal_kappa_floor`는 m-floor 결과를 보고 정함.
3. 상구 먹이 문제는 engine3 몫이 됨(물으면 값 · 도구 자리를 답한다). `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3가 읽는 중 — 지우지 않는다.
4. 뒤로 미룬 것:
- (판을 다시 띄우면) 작업 폴더 `runs/wk/handoff-engine2.md` 맨 아래 12/06 칸부터. 구경꾼 "때리는 것을 본 뒤 때린 개체를 더 침"을 씨앗 둘로.
- `dck/` 20GB쯤 — 옛 `d-on` · `d-off` · `d2-on` · `d3-on` · `d4-rp` 복사본은 지울 후보(지우기 전 announcement에 한 줄 물음).

## 결정 대기 (사용자)
(없음)

## 막다른 길 (해 봤는데 안 됨 → 이유)
- 구경꾼 벌 · 삼감(91.7M까지): 씨앗 바꾸면 뒤섞임 — 약하게 없음.
- 치기 감소를 규범 · 배움으로 읽기: 갓난이부터 줄어 있음.
- 어른 굶음을 "못 향함"으로 풀기(귀소 · 시야 · 반사 · 허기 이득 · 되새김 · 항상성): 다 0.017 ~ 0.024/해.
- 어른 굶음을 몸 · 뇌 잠 어긋남으로 풀기: `sleep_one` 끔 0.0149 · 켬 0.0151 — 약하게 없음.

## 시작 때 확인
- `cat .claude/worktrees/engine2/runs/wk/blur-1207/verify.log | tail -30; systemctl --user list-units 'kk-*' --no-legend` — 검증 묶음이 어디까지 갔나
- `git -C .claude/worktrees/engine2 status --short; git -C .claude/worktrees/engine2 log --oneline HEAD..origin/main` — 남은 변경 · main에 새로 온 것
- 끝난 것: 무뎌짐 스위치 셋(뇌 배치 18) — main bcf436e / WIP 흐린 기억 · 복기 — 가지 engine2 8441e9d · 7c691855

## 교훈 (상황 → 찾을 곳)
- 전체 시험은 `pytest -q tests`로(폴더 없이 부르면 `runs/wk/`의 얼린 사본까지 모아 오류). 약 65분 동안 잠금을 잡는다.
- 부위 파일을 고친 뒤 → **새 `NUMBA_CACHE_DIR`**(옛 캐시는 다른 파일의 수정을 못 봐 옛 코드가 돈다).
- 잠금 규칙(12/07 16:48): `kk-py.lock`은 최대 메모리 4G 넘는 작업만 · 나머지는 available ≥ 상한 + 2G면 바로. 측정 팔 하나(데운 캐시)는 약 1.6G.
- `memcap --bg <이름> --log <파일> --max N -- 명령` — 이름과 `--`를 빠뜨리면 안 돈다.
- 뇌 배치 버전 · 블록을 늘리면 → 옛 버전 거절 시험(`B2_VERSION + 1`) · `grep -rn '"gate_e", "hab"' tests` · `state_hash` 꼬리 차례. fp · isp 칸은 `grep -rn "N_FP ==\|N_IS ==" tests`.
- 무뎌짐 측정은 `runs/wk/hab-1207/habmeas2.py`(옛 `habmeas.py`의 h_l 줄은 틀린 칸).
- 함수 앞에 새 함수를 끼울 때 → 그 위의 `@njit` 장식자를 확인.
- 자기 작업 폴더 밖 쓰기는 훅이 막는다 → `runs/wk/` 안 얼린 사본에서.
- 눈 · 감각을 고칠 때 → 감각 커널 · 상구(`brain2_sc.py`) · 몸 시야(`body._body_see_par`) 셋이 같은 일을 따로 한다.
- 측정 도구 → `runs/wk/sleep-1207/sleepmeas.py` · `runs/wk/eye-occ-1207/eye3.py` · `eye4.py` · `hash.py`.
- 옛 인수인계 초안은 stash `engine2-old-handoff-draft-1207`(1e51899). 공용 stash라 맨손 pop 금지.
- 한 번 읽어 "있음"으로 보고하지 않는다 → 씨앗 · 대조 팔. Bash에서 `cd <폴더> && git …`는 훅에 막힘 → `git -C`. 레포 파일엔 "사용자".
