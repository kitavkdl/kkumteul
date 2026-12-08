# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 00:55 ET · 배움 비교가 맨 앞 일이 됨(지금 세계를 갈라 개체 반반 끔) · 읽기 둘 끝 · 아직 지은 것 없음
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip` · main에 올릴 때는 `engine3`에 합쳐 `git push origin HEAD:main`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언)
- 12/08 00:38 "새로운 시스템을 더 얹기보다 단순한 세계에서 작동했던 '결과와의 선명한 연결'을 사람 닮은 세계로 그대로 옮겨오는 다리 놓기가 가장 빠른 길" → 1번
- 12/07 18:09 "덤불 독차지는 그냥 자연스럽게 독차지가 되어야지 무조건 소유로 낙인을 찍는건 말이 안된다고 생각하기는 하는데 나는" → 2번 측정 중

1. **배움 비교(꿈틀 전체의 맨 앞 · 메인 세계는 이 결과를 받아 띄운다).** 물음 하나: 같은 유전자 풀에서 평생 배움이 그 개체의 먹은 양 · 생존을 올리는가.
   - 작은 세계는 **짓지 않는다**(00:51 변경). `runs/wk/gift-1207-0.3/checkpoints/ckpt_000091706000.npz`를 갈라 조건마다 10,000스텝 한 판(6,000스텝 ≈ 14~18분).
   - 바탕 인자(메인 A): `$(cat runs/wk/e-fed.sets)` 뒤에 `--set hum_sick_size=1 --set hum_path_size=1 --set aim_mode=on --set hum_birth_gift=0.3 --set bush_single=false --set brain2_hipp_blur=0.5 --set brain2_replay_ctx=0.1 --set brain2_replay_rem=true --set brain2_hab_act=0.5 --set brain2_hab_like=0.5`. kappa_floor · kappa_need와 조합 행동 등은 뺀다. 한꺼번에 돌린 적 없음 → 띄운 판의 `config.json`에서 값 확인.
   - 조건 순서: (가) 그대로 → (다) 독 바뀜 + 맛 기억 → (라) + 남 보고 배우기 → (나) 무더기 수명 600. 메모리가 되면 둘씩. (가) · (다)는 나오는 대로 보고.
   - (다) 덧쓰기: `food_kinds_enabled=true kind_flip_period=500 poison=0.3 food_cap_replace=true taste_enabled=true taste_inherit=0 taste_gene_enabled=true`, (라)는 + `soc_taste_enabled=true soc_taste_mode=outcome soc_rate=0.05`. `preset=taste`는 쓰지 않는다.
   - 개체별 끔: **engine이 짓는다** — `s.learn_off`(`!= 0`으로 읽기 · 선언 줄 안 건드림) · `learn_off_frac`(기본 0, 반반 0.5) · u01(seed, 새 용도, id) 추첨, 유전 안 됨. 커밋 번호는 engine이 알려 줌. 경계 = engine 폴더 `runs/wk/learn-off-1208.md`에서 소뇌만 빼고. 조건마다 무엇을 껐는지 표로. 비용 · 잠은 두 쪽 같게.
   - **내 몫**: ㉠ 끔 개체의 맛 기억 · 남 보고 배우기 막기 — `kernels.py` `_sense_par`의 맛 블록(1922~1934줄, obs 50~59)을 안 쓴다. prange라 배열을 인자로. 비용 줄(2538~2565)은 그대로. 끄면 옛 해시. ㉡ 재는 스크립트: **판 안에서 태어난 개체만**, 켬/끔별 먹은 양/스텝 · 수명(나이별 생존) · 독 끼니 몫을 나이별로, 병사 따로. ㉢ `learn_off_frac` 없이 (다)로 200스텝 돌려 독 끼니와 맛 기억 갱신이 생기는지.
   - 띄우기 전: 합친 코드(`merge-1207` + learn_off)가 그 체크포인트를 읽는지 · `taste_g`/`soc_g`가 흘러 실효 속도가 0 근처는 아닌지 · (나)의 수명 키가 `hum_patch_life`인지 `patch_life`인지(`human_world.py` 99~101).
   - 판정: 방향이 같고 크기가 보이면 "있음", 아니면 "안 보임". (다)가 음성이면 "독 아픔이 편도체에 닿음 · 타고난 맛 혐오 길"은 묻지 않고 넣고 알린다(12/04 결정). 8천만은 세대가 아니라 **스텝**.
   - announcement에 준 어림: ㉠~㉢ 02:30~03:30, (가) 첫 값은 learn_off 커밋 뒤 40분~1시간.
   - 읽기 결과(코드): 보상→행동 길은 안 끊김. 문 · 겉질 흔적 절반 3스텝. 맛 기억은 시상 입력까지만(행동 직접 길 없음). 덤불 · 고기 끼니가 "A가 독" 기억을 안전 쪽으로 민다. 독 끼니에도 `ate=1`.
2. **`kk-e3-measure2-c` 결과 보고**(`runs/wk/sc-food-1207/meas2-c/` · 00:46 `base` 진입, 끝 01:30~02:15 어림). 팔: `base` · `hit-new` · `hit-hold` · `pick032` · `pick032-push` · `pick032-push-stun` · `pick0.16-push-stun`.
   - 보고: 팔마다 머릿수 · 어른 굶음(병사 뺀 값) · 병사 따로 / 맞음 = 때린 그 개체에 묶인 몫(`hit-hold` 대 `base`, "때린 개체를 아는 맞음"이 절반 아래면 안 믿음) / 덤불 치기 · 한 마리 몫 · 갓난이 움직임 · 안긴 아기 거리.
   - `brain2_hit_hold`는 옛 반사만큼 묶일 때만. `hit_stops_eat`은 `-push` 대 `-stun`을 보고 announcement가 정함.
   - 얼린 사본의 `test_brain2_sc.py`에만 `hit_hold` 건너뛰기를 얹음(`meas2-c/patched.txt`).
3. 2번이 통과하면 `engine3`에 합쳐 push · `docs/status.md`(`engine3-wip` 8ecef9f8까지).
4. 미룸: `measure-c` · `measure-path`는 사용자 승인으로 announcement가 00:41에 멈춤. 지금 다시 걸지 않는다(눈 값 · 소리 · 짝 · 번식 문 값). `hum_path_size`는 메인 두 세계 다 켜기로 정해짐.

## 12/08 01:01 진행 (1번의 지금 자리)
- **배움 비교 판은 systemd 유닛 `kk-e3-learn-*`로 띄운다**(announcement: engine2 대기열 `kk-e2-live-wait`는 이 이름에만 양보한다 · `kk-e3-measure*`나 유닛 없는 판은 못 알아봄).
- engine `learn_off` 22e0be99를 `engine3-wip`에 합침 + 맛 블록 막기 f8e6c405(시험 전 · main에 안 올림). engine 고침 커밋이 붙으면 합친다.
- 도구는 `runs/wk/learn-1208/`: `meas_learn.py`(㉡) · `run.sh <코드> <이름> <스텝> ga|da|ra|na`(NUMBA_CACHE_DIR 필요) · `test.sh` · `pre.sh`. 얼린 코드 `code/`, 캐시 `nbc`(코드가 바뀌면 새 폴더).
- `kk-e3-learn-pre`가 도는 중: 시험 → `c3-200.log`(㉢) → 맛 시험 셋(`test.log`).
- 점검 끝난 것: `taste_g` · `soc_g`는 전부 0(실효 속도 0.5 · 0.05), (나)의 키는 `hum_patch_life=600`, 맛 기억이 행동에 닿는 길은 obs 맛 블록뿐(teach 꺼짐).

## 지은 스위치 (`engine3-wip` · 모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick`(사람 기준 ≈ 0.032 · 임시) · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size`
- 낱말 "mine"의 덤불 쪽은 주인 표지만 읽는다 → `bush_single`을 끄면 든 것에만 남는다. 아비의 자식 기억은 안 지었다.

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩. `memcap`, 판은 측정 스크립트처럼 공용 잠금 + 여유(상한 + 2GB) 확인. 빈 numba 캐시의 첫 실행은 4G.
- 측정을 걸기 전에, 스크립트가 먼저 돌리는 시험이 그 커밋에서 통과하는지 본다.

## 막다른 길
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 걸거나 사용자 승인.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --no-legend; free -m` — 무엇이 도는지
- `D=.claude/worktrees/engine3/runs/wk/sc-food-1207; grep -E '^(==|실패)|rc=' $D/measure2-c.log | tail -n 6; ls $D/meas2-c` — 2번이 어디까지
- `git -C .claude/worktrees/engine log --oneline -5 engine | grep -i 'learn_off\|배움 끔' || echo '(아직)'` — engine의 learn_off 커밋
