# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-09 03:45 ET · 지출 측정 끝(24a8535f) · announcement에 보고함 · 맡은 일 없음
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`, 먼저 `origin/main`을 합친다).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/09 02:48 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 직접 말: 없음(announcement 전언만).

1. **다음 지시 대기**(announcement). 걸어 둔 판 · 기다리는 일 없음. 지출 측정은 끝나 보고함(24a8535f · 끔의 수지가 먹은 양의 약 4% 낮고 그 차를 `st.after_move`(잠 할인 · 학습 비용 · 닦인 길 환급) 약 절반과 `st.give`(이웃에게 건넴) 약 절반이 나눠 가짐 · 약하게 있음 · 원인 미확인 · 읽기 `runs/wk/learn-1208/read_spend.py 12 13 14` · 판 `meas_spend.py`는 `mk_spend.py`가 만듦). 제안해 둔 다음 판: after_move 안의 환급 · 학습 비용을 따로 적고 give의 주는 쪽 · 받는 쪽 무리를 적기(같은 저장 · 씨앗 12 · 13 · 14). 그 전 굶음 측정 bc103ceb(끔은 모든 생애 칸에서 더 굶음 · 병 · 먹이 · 창 안 먹은 양으로 안 갈림).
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
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m; tail -2 /home/jiyul/git/kkumteul/.claude/worktrees/engine3/runs/wk/learn-1208/s2-ga1*.log | cut -c1-120` — 도는 판과 여유(`(없음)`이 돌아야 정상 · 끝나면 `s2-ga12 · 13 · 14.log`에 `끝 rc=0`)
- 끝난 것: 치기 진단 8040cf1d("덜 치기 때문"은 약하게 없음 · 생존 차는 주로 굶음, 까닭 모름 · 읽기 `runs/wk/learn-1208/read_hit.py`)
- 끝난 것: 흔적 대 탈 시차 fd81f651 · 독 충동 스위치 d55db7ca · 메인 A·B 치기 읽기 3f0df1f8
