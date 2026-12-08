# 엔진 둘째 줄 교훈 (상황 → 할 일)

- 긴 대기: 백그라운드 고리는 메모리 압박에 꺼진다 → systemd 서비스 + 끝 표시 파일 + announcement가 깨움(`runs/wk/blur-1207/next.sh` 꼴).
- 측정이 코드를 읽는 중에 main을 올려야 함 → `runs/wk/` 안 detached worktree에서 합쳐 `push origin HEAD:main`, 끝나면 `worktree remove`.
- 컴파일 시간 · 메모리: 새 `NUMBA_CACHE_DIR` 컴파일은 부하가 높으면 30~40분 · 최대 약 5.6G(RSS + swap).
- 캐시: 부위 파일을 고친 뒤에는 새 `NUMBA_CACHE_DIR`(옛 캐시는 다른 파일의 수정을 못 봄).
- 잠금: `kk-py.lock`은 최대 메모리 4G 넘는 작업만 · 나머지는 available ≥ 상한 + 2G면 바로. 측정 팔 하나(데운 캐시)는 약 1.6G.
- 전체 시험: `pytest -q tests`로(폴더 없이 부르면 `runs/wk/`의 얼린 사본까지 모음).
- memcap: `memcap --bg <이름> --log <파일> --max N -- 명령` — 이름과 `--`를 빠뜨리면 안 돈다. 파이썬은 레포의 `.venv/bin/python`(시스템 python3에는 numba가 없다).
- 메모리가 빠듯할 때 확인: `NUMBA_DISABLE_JIT=1`이면 컴파일 없이 작은 세계(30개체 200스텝 ≈ 70초)로 끈 해시 비교 · 장부 확인이 된다. 긴 세계 시험은 10분을 넘긴다.
- 컴파일 끈 결과의 한계(합치기 · 빠듯할 때): float32 셈이 컴파일 켠 판과 다를 수 있다(`float(float32)`를 numba는 float32로 둠). 끈 판에서만 나는 실패를 "실제 판 버그"라고 적지 않는다.
- 배치 · 칸: 뇌 배치 버전 · 블록을 늘리면 → 옛 버전 거절 시험(`B2_VERSION + 1`) · `grep -rn '"gate_e", "hab"' tests` · `state_hash` 꼬리 차례. fp · isp 칸은 `grep -rn "N_FP ==\|N_IS ==" tests`.
- 가지 합치기: 글자 충돌 말고도 파라미터 칸 수 시험(`N_FP`) · 스위치 분류(`tests/test_preflight.py`) · `_bq` 이름 겹침을 본다.
- 측정 도구: 무뎌짐은 `runs/wk/hab-1207/habmeas2.py` · 병사 포함은 `runs/wk/blur-1207/sickmeas.py` · 해시는 `runs/wk/eye-occ-1207/hash.py`.
- 함수 앞에 새 함수를 끼움 → 그 위의 `@njit` 장식자를 확인.
- 눈 · 감각 고치기 → 감각 커널 · 상구(`brain2_sc.py`) · 몸 시야(`body._body_see_par`) 셋이 같은 일을 따로 한다.
- 옛 인수인계 초안은 stash `engine2-old-handoff-draft-1207`(1e51899). 공용 stash라 맨손 pop 금지.
- 보고: 한 번 읽어 "있음"으로 보고하지 않는다 → 씨앗 · 대조 팔. Bash의 `cd <폴더> && git …`는 훅에 막힘 → `git -C`. 레포 파일엔 "사용자".
- 컴파일 없는 해시 비교(체크포인트 설정을 작은 세계로): `runs/wk/combo-hash/hash2.py` — `bush_regions=1` 필요 · 해시 줄만 비교(경고에 코드 경로가 섞임) · 빈 출력끼리도 "같음"이 되니 step 줄이 있는지 본다.
- 컴파일 대기: 공용 잠금이 막혀 상한 4G로 잠금 없이 띄웠다가 서버 스왑이 다 차 멈춤(12/07) → 잠금을 기다리거나 컴파일 없는 비교로.
