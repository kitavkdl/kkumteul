# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-09 06:35 ET · 호혜 가르기용 접촉 기록 판(s4) 걸어 둠 · 굶음 원인 줄은 닫음(6d70301d)
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`, 먼저 `origin/main`을 합친다).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/09 02:48 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 직접 말: 없음(announcement 전언만).

1. **호혜 가르기**(announcement · 사용자 지시 12/09 06:25 ET · 목표 ① 규범 — 6d70301d의 건넴(비친족 91% · 주고받은 짝 32~34%)이 우연 · 뭉침을 넘는 호혜인지 · 판정 느슨 · 끝나면 `results.md` 맨 아래 · `status.md` · `status-history.md` 적고 커밋 · push → announcement에 한 장 · 끝 응답 3줄).
   - 요청: ① 조우 보정 — 같은 접촉의 다른 상대보다 "나에게 준 상대"에게 줄 확률이 높은가 ② A→B 직후 N(10 · 50 · 200)스텝 안 B→A 비율 vs 역순 · 무작위 시점 ③ 켬 / 끔으로 나눠 켬이 "안 갚는 상대"에게만 줄였나 ④ 덤: 끔이 비친족에게 1,000 개체-스텝당 25건이나 주는 까닭(뇌가 고른 것 · 반사 · 충동 · 주는 쪽에 남는 것 · 코드 읽고 한 줄 · 건넴 양 ÷ 0.02 = 주기 출력값). ① ② 둘 다 기준선보다 한결같이 높으면 "약하게 있음".
   - **판 `s4`(12/09 06:28 ET 유닛 `kk-e3-s4`)**: 점검 `s4-pre` → 씨앗 12 · 13 · 14(`s4-ga12 · 13 · 14` · 한 판 약 40분 + 잠금 대기). 도구 `runs/wk/learn-1208/meas_s4.py`(= `meas_s3` + 닿는 짝 기록) · `chain_s4.sh` · `run_s4.sh`. 먼저 `systemctl --user is-active kk-e3-s4` · `s4-cmp.log`(`s4-pre = h-pre`여야) · 로그 끝.
   - 남는 것 `out/s4-ga*.give.npz`(건넴 20열: t · 받는 id · 주는 id · 받는 무리 · 주는 무리 · 친족 · 주는 나이 · 받는 나이 · 양 · 받은 양 · … 읽기 `read_s3.py` 참고) + `out/s4-ga*.contact.npz`: `ck`(스텝마다 닿는 모든 짝 = ((작은 id << 27 | 큰 id) << 2) | 비트0 작은 id가 큰 id를 앞쪽에 둠 | 비트1 반대) · `ct`(스텝) · `rec_id` · `rec_sex` · `group`(1 = 끔) · `born` · `age0` · `spy` · `wean`. 나이(t) = age0 + t − (born > 0이면 born).
   - 계획(오프라인): id 압축 → 건넴을 방향 짝별 시각 정렬(`searchsorted`) → 접촉 중인 순서 있는 짝-스텝 (A, X, t)마다 "X가 A에게 최근 W스텝 안에 줬다"별로 A→X 확률을 견줌(층: 연속 접촉 길이 1~10 · 11~50 · 51~200 · 200 초과, "A가 X에게 최근 줌"). 되돌림은 A→B 시작점 뒤 N스텝 B→A 비율을 앞 N스텝 · 같은 접촉 구간 다른 시점과(앞 구간 B→A는 A가 되갚은 것일 수 있어 대칭이 아님을 적을 것). ③은 같은 표를 켬 / 끔으로 갈라 두 칸의 켬 ÷ 끔 비를 견줌. 수컷 · 암컷 · 친족은 끝에 점검.
2. 미룸: `measure-c` · `measure-path`는 다시 걸지 않는다. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤에 다시 보고 쓴다.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only` · `brain2_hurt_decay`(켜지 않기로 · 세계 시간을 5배로 잘게 할 때 다시 볼 값)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 시간에 걸린 값은 먼저 **1스텝 = 2.6일**로 환산해 사람 실측과 견준다.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 실험: 시작 기준 = 상한 + 여유 2G(사용자 결정 12/08) · 하나씩 · 공용 잠금 · `oom_score_adj` 800 이상. 판 도구는 `cap` · `need-mb` 파일을 읽는다(지금 4G · 6144).
- 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 상주)는 끄지 않는다.
- 공개 레포 커밋: 명령 문자열에 호칭이 있으면 훅이 막는다 → 고치는 `sed`와 `git commit`을 따로 실행.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준을 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.
- 메인 체크아웃에 push 안 된 커밋 `CLAUDE.md: compact`(다른 세션 · 사용자 요청)가 남아 있음 — 이 세션은 안 보냄.

## 막다른 길
- `memcap`은 안에서 `oom_score_adj`를 500으로 덮는다 → `memcap -- bash -c 'echo 800 > /proc/self/oom_score_adj; exec "$@"' _ …`.
- 새 numba 캐시의 첫 판을 상한 3G로 → 컴파일 중 rc=137. 첫 판은 5G.
- `systemd-run`에 실행 권한 없는 스크립트를 바로 걸기 → 203/EXEC. `bash <스크립트>`로 걸고 몇 초 뒤 `is-active` 확인한 다음에 "걸었다"고 보고.
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 얼린 사본에 `wayfinder/`를 빼면 맛 시험 8건 실패. `cd <폴더> && git …` → 훅이 막음, `git -C <폴더>`.
- `trash`로 큰 저장 지우기를 전언 승인만으로 시도 → 자동 모드 분류기가 거절(사용자가 직접 말해야 함).

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 도는 판(`kk-e3-s4`가 있으면 s4 진행 중)과 여유
- 끝난 것: 굶음 원인 마지막 판 6d70301d(끔 수지 차는 거름 쌓기 · 비친족 주기 줄임이 거의 설명 · 켬이 받는 법 익힌 흔적 없음 · 읽기 `runs/wk/learn-1208/read_s3.py`) · starve-1208 큰 저장은 사용자 승인으로 announcement가 trash로 옮김
