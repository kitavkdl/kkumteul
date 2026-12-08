# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 02:50 ET · 배움 비교 도구를 짓고 점검 통과 · (가)~(나) 네 판을 유닛으로 걸어 둠 · 결과는 아직 없음
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
- 사용자 취침 중(12/08 01:11 ET부터) — 전역 sleep 문서대로(화면 최소 · 끝에 3줄).

0. 사용자 말(announcement 전언)
- 12/08 00:38 "새로운 시스템을 더 얹기보다 단순한 세계에서 작동했던 '결과와의 선명한 연결'을 사람 닮은 세계로 그대로 옮겨오는 다리 놓기가 가장 빠른 길" → 1번
- 12/07 18:09 "덤불 독차지는 그냥 자연스럽게 독차지가 되어야지 무조건 소유로 낙인을 찍는건 말이 안된다고 생각하기는 하는데 나는" → 2번 측정 중

1. **배움 비교(꿈틀 전체의 맨 앞).** 물음: 같은 유전자 풀에서 평생 배움이 그 개체의 먹은 양 · 생존을 올리는가. 메인 세계는 이 결과를 받아 띄운다.
   - 자리 `runs/wk/learn-1208/`(작업 폴더 아래): `run.sh <코드> <이름> <스텝> ga|da|ra|na`(인자 전부 · `learn_off_frac=0.5`, `c3*` 이름만 0) · `meas_learn.py` · 얼린 코드 `code/`(984fa5da) · 캐시 `nbc`. 코드가 바뀌면 새 폴더 · 새 캐시.
   - 걸어 둔 유닛: `kk-e3-learn-a2`((가) → `a-ga.log`) · `kk-e3-learn-pre2`(맛 시험 4개 → `test2.log`) · `kk-e3-learn-chain`(시험 4개 모두 rc=0이면 (다) `a-da` → (라) `a-ra` → (나) `a-na`). `kk-e3-learn-pre`는 옛 실패분(무시).
   - **할 일**: 로그를 기다려(백그라운드 대기 하나) (가) · (다)는 나오는 대로 announcement에 보고, 조건마다 무엇을 껐는지 표로(engine `learn_off.py` 머리글 + 내 맛 블록 막기). 판정: 방향이 같고 크기가 보이면 "있음", 아니면 "안 보임".
   - 점검 `c3b-200`(02:48 통과): 체크포인트 읽힘 · 맛 칸 켜짐 · 200스텝에 먹이 B 0 → 470/2016 · 독 끼니 1.4%(244/17800, 끼니에 덤불 뜯기 포함 — 들판 A/B 끼니 몫은 판 로그의 "들판 A/B 끼니 누계"로 확인). 맛 기억 |값|>0.05인 개체 92%.
   - announcement 지시(01:09): (다) · (라)는 `taste_field_only=true` · `taste_gene_enabled=false`, (라)는 `soc_gene_sigma=0`도(run.sh에 반영). 재기: ㉠ 처음 3,000스텝 출생 ㉡ 갈래 때 어른 · 젖 뗀 뒤만 · 섞이기 전 제외. 아기 사망은 배움 효과로 안 읽는다.
   - 보고에 붙일 한계: 덤불이 시야에서 A와 같은 +로 물듦 · 맛 기억 → 피함의 타고난 길 없음(engine 몫 — 나오면 같은 설정으로 (다) 한 번 더, 길 없는 음성은 "맛 배움 소용없다"로 안 적음) · (라)는 끈 개체 절반이 독을 대신 먹어 주니 전원 배우는 메인 세계와 이득 크기가 다를 수 있음.
   - **판은 systemd 유닛 `kk-e3-learn-*`로만**(engine2 대기열 `kk-e2-live-wait`가 이 이름에 양보 · 유닛 없는 판은 못 알아봄).
2. **`kk-e3-measure2-c` 결과 보고**(`runs/wk/sc-food-1207/meas2-c/`, 팔 `base` · `hit-new` · `hit-hold` · `pick032` · `pick032-push` · `pick032-push-stun` · `pick0.16-push-stun` · 끝나면 `done`).
   - 팔마다 머릿수 · 어른 굶음(병사 뺀 값) · 병사 따로 / `hit-hold` 대 `base`의 "때린 그 개체에 묶임"("때린 개체를 아는 맞음"이 절반 아래면 안 믿음) / 덤불 한 마리 몫 · 갓난이 움직임 · 안긴 아기 거리.
   - `brain2_hit_hold`는 옛 반사만큼 묶일 때만. `hit_stops_eat`은 `-push` 대 `-stun`을 보고 announcement가 정함.
3. `engine3-wip` 올리기: engine `learn_off`(22e0be99 · 시험 전이었음) + f8e6c405(맛 블록 막기) + 984fa5da(`taste_field_only`) + a25cdd0e. 맛 시험이 통과하고 engine 쪽 learn_off 시험 · 고침 커밋을 합친 뒤 main에(engine에 알림). `N_IP` 38 → 39라 `test_bush` · `test_pile` · `test_body` · `test_brain2_frame`도 돌려 본다. 2번 통과분의 `docs/status.md`(8ecef9f8까지는 이미 main).
4. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick`(≈ 0.032 · 임시) · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only`(가지에만)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩. `memcap`, 공용 잠금 + 여유(상한 + 2GB) 확인.

## 막다른 길
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — 무엇이 도는지
- `D=.claude/worktrees/engine3/runs/wk/learn-1208; cat $D/test2.log; grep -h '^==' $D/a-*.log | cut -c1-200` — 배움 비교가 어디까지
- `ls .claude/worktrees/engine3/runs/wk/sc-food-1207/meas2-c` — 2번(`done`/`failed`)
