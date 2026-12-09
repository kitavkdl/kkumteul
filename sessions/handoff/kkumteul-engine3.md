# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-09 01:30 ET · 굶음 측정 끝(bc103ceb) · 지출 측정 판이 돌고 있음(kk-e3-spend4)
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`, 먼저 `origin/main`을 합친다).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/09 02:48 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 직접 말: 없음(announcement 전언만).

1. **지출 측정**(announcement · 12/08 23:37 요청 · 씨앗 12·13·14 · 같은 저장 · 측정만) — `kk-e3-spend4` 유닛이 걸려 있음(12/09 01:27 · 첫 판은 이름표 버그로 치기 · 돌봄 · 배움이 0이라 다시 돌림 · 이번엔 스텝 함수 전부를 자동으로 잡아 `sps`에 함수별 저장 · 점검 통과 · 첫 판에서 이미 보인 것: 끔은 스텝당 총지출이 +42 ~ 52(×1e-5 · 먹은 양의 약 5%) 더 많고 기초 · 뇌 · 이동 · 출산 차는 합 −8 ~ +2뿐이라 차는 그 밖 갈래(몸 `bd.body_act` · 말 `lg.speak_tail` · 배움 `st.after_think` · 치기 등)에 있음 · 바닥 몫 켬 0.055 대 끔 0.07 · 주의→다가감→먹음 몫은 끔이 켬보다 낮음, 먹음 0.052 대 0.038 · 셋이 끝나기까지 약 2~3시간). 도구 `runs/wk/learn-1208/` — 판 `meas_spend.py`(`mk_spend.py`가 만듦 · 스텝 칸마다 에너지 차를 잼) · 읽기 `read_spend.py 12 13 14`(켬/끔 × 생애 칸: 먹기·기초·뇌·이동·치기·돌봄·몸·배움·출산·그 밖 · 바닥 몫 · 개체별 분포 · 주의→다가감→먹음). 끝나면 읽어 `wayfinder/stage2-4/results.md` 맨 아래 · `docs/status.md`(관찰 · 해석 · 날짜) · `status-history.md`에 적고 커밋·push(합칠 때 충돌은 양쪽 남김) → announcement에 한 장. 판정 기준(announcement): 끔의 추가 굶음 몫을 한 갈래가 절반 넘게 설명하면 "있음"(총지출 차 대비 갈래 차와 바닥 몫 · 먹은 양은 이미 같음). 굶음 측정은 끝나 보고함(bc103ceb · 끔은 모든 생애 칸에서 더 굶음 · 병 · 먹이 · 창 안 먹은 양으로 안 갈림 · 굶주린 끔의 먹이 칸 주의 3배).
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
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m; tail -2 /home/jiyul/git/kkumteul/.claude/worktrees/engine3/runs/wk/learn-1208/s2-ga1*.log | cut -c1-120` — 도는 판과 여유(`kk-e3-spend4`이 돌아야 정상 · 끝나면 `s2-ga12 · 13 · 14.log`에 `끝 rc=0`)
- 끝난 것: 치기 진단 8040cf1d("덜 치기 때문"은 약하게 없음 · 생존 차는 주로 굶음, 까닭 모름 · 읽기 `runs/wk/learn-1208/read_hit.py`)
- 끝난 것: 흔적 대 탈 시차 fd81f651 · 독 충동 스위치 d55db7ca · 메인 A·B 치기 읽기 3f0df1f8
