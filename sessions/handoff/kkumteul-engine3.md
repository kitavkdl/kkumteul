# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 06:55 ET · (라) · (나) 보고 · 문서 끝(24c0030f) · (다) 맛 길 끔/켬 판은 메모리 문턱에서 대기
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
- 사용자 취침 중(12/08 01:11 ET부터) — 전역 sleep 문서대로(화면 최소 · 끝에 3줄).

1. **(다) 맛 길 끔/켬 비교(announcement 지시).** 자리 `runs/wk/learn-1208/`(작업 폴더 아래). 유닛 `kk-e3-learn-chain6`(`chain6.sh` → `run2.sh` · `meas_learn2.py` · 얼린 사본 `code2` = f19662fa · 캐시 `nbc2`): 200스텝 점검 `c3-b200` → `b-da0`(맛 길 끔) → `b-da1`(켬 0.7 / 0.7 / 1.0). 판 하나 25~40분.
   - 메모리: 상한 `cap` 파일(3G) · 문턱 `need-mb` 파일(7168). 06:49에 available 1.7G까지 떨어져 5120 → 7168로 되돌리고 announcement에 (가) 대기 / (나) 6G / (다) 접기 를 물음. 답이 6G면 `echo 6144 > need-mb`(도는 유닛이 다음 팔부터 읽는다). 600분 안에 문턱이 안 나오면 그 팔은 안 뜨고 끝난다.
   - 백그라운드 대기 셸은 메모리 부족으로 자동 종료됨 — 요청받기 전에는 다시 걸지 않는다.
   - 점검 판에서 볼 것: `eat 끼니 누계(덤불 뺌)`이 `들판 A/B 끼니 누계` 합과 가까운가(크게 다르면 사체 · 고기가 섞인 것 → 보고에 적음).
   - 읽는 순서: 들판 독 몫(로그의 "덤불 뺀 독 몫" · 배움 켬/끔 무리 따로) → 1,000스텝당 독 → `wean.py out/b-da0.npz` · `b-da1.npz` 생존. 맛 길 끔 판의 값을 바탕으로 켬 판을 견준다. 덤불 뜯기는 거절 대상 아님.
   - 뒤: announcement 보고 → `wayfinder/stage2-4/results.md` · `docs/status.md` · `docs/status-history.md`(origin/main에서 딴 임시 worktree에서 `git -C`로 커밋 · push). 한계(engine): 독 끼니에도 편도체 먹이 US · 옛 보상(rw × ate)은 그대로 · 돌은 A, 막대는 B 기억에 물듦.
2. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤.
3. 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 06:44부터 상주)는 끄지 않는다.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only`(가지에만)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩. `memcap`, 공용 잠금 + 여유(상한 + 2GB) 확인.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 57자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- 맛 장치 시험에 `preset=ext` → 설정 검증에서 멈춤. `preset=taste`.
- 얼린 사본에 `kkumteul tests scenarios scripts`만 담기 → 맛 시험 8건 실패. `wayfinder/`도 담는다.
- `cd <폴더> && git …` → 훅이 막음. `git -C <폴더>`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 무엇이 도는지
- `D=.claude/worktrees/engine3/runs/wk/learn-1208; grep -h '^==' $D/c3-b200.log $D/b-da*.log | cut -c1-300; cat $D/need-mb $D/cap` — 판이 어디까지
- 끝난 것: (가) 7eb977f7 · (다) 8c64a3e5 · (라)(나) 24c0030f · 덤불 · 맞음 7팔 47dd869f(메인 세계 모두 끔)
