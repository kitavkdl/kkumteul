# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-09 06:30 ET · 호혜 가르기 s4 판 걸어 둠(유닛 kk-e3-s4)
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`, 먼저 `origin/main`을 합친다).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/09 02:48 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 직접 말: 없음(announcement 전언만).

1. **호혜 가르기**(announcement 전언 · 12/09 06:25 ET 사용자 지시 · 목표 ① 규범 — 6d70301d의 건넴이 우연 · 뭉침을 넘는 호혜인지 · 판정 느슨 · 끝나면 results.md 맨 아래 · status.md · status-history.md 적고 커밋 · push → announcement에 한 장 · 화면 출력 최소 · 끝 응답 3줄):
   - 요청 ①: 조우 보정 기준선 — 같은 거리 · 접촉 빈도 짝들끼리 묶은 뒤 "나에게 준 상대"에게 건넬 확률이 같은 접촉의 다른 상대보다 높은가. ②: A→B 직후 N스텝(10 · 50 · 200) 안에 B→A가 돌아오는 비율을 역순(B→A가 먼저인 기준) · 무작위 시점과 비교. ③: 켬 / 끔으로 나눠 켬이 내놓기를 "준 이에게만" 줄였나(되갚을 상대는 남기고 안 갚는 상대를 끊었나). ④(덤): 끔(유전 기본값)이 비친족에게 1,000 개체-스텝당 25~26건이나 주는 까닭 — 주기가 뇌가 고른 것인지 반사 · 충동인지 · 주는 쪽에 무엇이 남는지(코드 읽고 한 줄 · 건넴 양 = 0.02 × 주기 출력값이라 amt/0.02가 출력값).
   - **기존 기록으로 안 되는 이유**: 건넴 짝(`out/s3-ga*.give.npz`)은 있으나 "같은 접촉의 다른 상대"의 분모(어느 짝이 언제 닿아 있었나)가 없다. 그래서 접촉 기록을 얹은 판 `s4`를 걸어 둠(12/09 06:28 ET 유닛 `kk-e3-s4` · 점검 50스텝 `s4-pre` → 씨앗 12 · 13 · 14 `s4-ga12 · 13 · 14` · 한 판 약 40분 + 잠금 대기 · 도구 `runs/wk/learn-1208/meas_s4.py`(= meas_s3 + 닿는 짝 기록) · `chain_s4.sh` · `run_s4.sh` · `cmp_pre4.py`). 판이 안 돌았으면 `systemctl --user is-active kk-e3-s4` · `s4-pre.log` · `s4-cmp.log` 확인(점검 `s4-pre = h-pre` 이어야 함).
   - **s4가 남기는 것**: `out/s4-ga*.give.npz`(s3와 같은 열 20개: t · 받는 id · 주는 id · 받는 무리 · 주는 무리 · 친족 · 주는 나이 · 받는 나이 · 양 · 받은 양 · 후보 켬 수 · 후보 끔 수 · 주는 이가 받는 이 주목 · 받는 이가 주는 이 주목 · 앞5 주목 몫 · 거리 · 5스텝 전 거리 · 10스텝 전 거리 · 주는 이 에너지 · 받는 이 에너지) + `out/s4-ga*.contact.npz`: `ck`(닿는 짝 · 스텝마다 산 개체 사이 거리 < 닿는 거리인 모든 짝의 키 = ((작은 id << 27 | 큰 id) << 2) | 비트0 작은 id가 큰 id를 앞쪽에 둠 | 비트1 반대) · `ct`(그 스텝) · `rec_id` · `rec_sex` · `group`(1 = 끔) · `born` · `age0` · `spy` · `wean`. 개체 나이(t) = age0 + t − (born가 0이 아니면 born) — born = 0이면 age0 + t.
   - **계획(오프라인 · 메모리 가볍게)**: id를 0..N-1로 압축해 키를 만들고 건넴을 방향 짝(주는 → 받는)별로 시각 정렬(`searchsorted`). ①②를 한 틀로: 접촉 중인 순서 있는 짝-스텝 (A, X, t)마다 "X가 A에게 최근 W(10 · 50 · 200)스텝 안에 줬다" 여부별로 A→X 주기 확률을 견줌(분모 = 접촉 짝-스텝 · A가 젖 뗀 나이 이상), 연속 접촉 길이 구간(1~10 · 11~50 · 51~200 · 200 초과)과 "A가 X에게 최근 줌"(자기 지속)으로 층을 나눠 합침. 되돌림 반응은 A→B 시작점(앞 N스텝에 A→B 없던 것)마다 뒤 N스텝 안 B→A 비율을 앞 N스텝 안 B→A 비율 · 같은 접촉 구간 안 다른 시점과 견줌(앞 구간 B→A는 A가 되갚은 것일 수 있어 한쪽 대칭이 아님을 적을 것). ③: 같은 표를 주는 이 무리(켬 · 끔)로 갈라 "최근에 준 상대 / 아닌 상대" 주는 확률의 켬 ÷ 끔 비를 견줌(켬이 안 갚는 상대에게만 더 줄였으면 선택성 있음). 수컷 · 암컷(`rec_sex`) · 친족은 끝에 점검만.
   - 판정(느슨): ① ② 둘 다 기준선보다 한결같이 높으면 "약하게 있음".
1-1. (처리됨) starve-1208 체크포인트는 12/09 06:25 ET 사용자 직접 승인으로 announcement가 trash로 옮김 — 이 세션은 안 지움.
2. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤 — 치기 진단에서 때린 이를 더 치는 것은 보였으니(자리 효과 안 뺌) 다시 보고 쓴다.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only` · `brain2_hurt_decay`(켜지 않기로 · 세계 시간을 5배로 잘게 할 때 다시 볼 값)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 시간에 걸린 값은 먼저 **1스텝 = 2.6일**로 환산해 사람 실측과 견준다.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 실험: 시작 기준 = 상한 + 여유 2G(사용자 결정 12/08) · 하나씩 · 공용 잠금 · `oom_score_adj` 800 이상(메인은 500). 판 도구 `runs/wk/learn-1208/run_hit.sh`는 `cap` · `need-mb` 파일을 읽는다(지금 4G · 6144).
- 시험은 파일 하나씩, `memcap`. 새 캐시의 첫 시험은 10분을 넘으니 백그라운드로.
- 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 상주 · 얼린 사본에서 돎)는 끄지 않는다.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 101자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- `memcap`은 안에서 `oom_score_adj`를 500으로 덮는다 → 바깥에서 800을 써도 소용없음. `memcap -- bash -c 'echo 800 > /proc/self/oom_score_adj; exec "$@"' _ …`.
- 새 numba 캐시의 첫 판을 상한 3G(+swap 1G)로 → 컴파일 중 rc=137. 새 캐시의 첫 판은 5G(캐시가 찬 뒤 RAM 최대 2.1G).
- `systemd-run`에 `run2.sh`를 바로 걸기 → 실행 권한이 없어 203/EXEC. `bash <스크립트>`로 걸고, 몇 초 뒤 `is-active`를 확인한 다음에 "걸었다"고 보고한다.
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 맛 장치 시험에 `preset=ext` → 설정 검증에서 멈춤. `preset=taste`.
- 얼린 사본에 `kkumteul tests scenarios scripts`만 담기 → 맛 시험 8건 실패. `wayfinder/`도 담는다.
- `cd <폴더> && git …` → 훅이 막음. `git -C <폴더>`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 도는 판과 여유(`kk-e3-*`는 없어야 정상)
- 끝난 것: 치기 진단 8040cf1d("덜 치기 때문"은 약하게 없음 · 생존 차는 주로 굶음, 까닭 모름 · 읽기 `runs/wk/learn-1208/read_hit.py`)
- 끝난 것: 흔적 대 탈 시차 fd81f651 · 독 충동 스위치 d55db7ca · 메인 A·B 치기 읽기 3f0df1f8
