# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-07 18:20 ET · 시험 · 측정 서비스 걸어 둠 · 덤불 저마다 뜯기(`bush_pick`) 지음 · 결과는 아직
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(지금 가지 `engine3-wip` · main에 올릴 때는 `engine3` · `git push origin HEAD:main`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`. **긴 판은 띄우지 않는다.**

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언 · 12/07)
- 16:48 "구현할 것들 싹다 하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고 시간이 더 필요한 것만 남았을 때 메인 세계 최대 3개(비교군 한개 해서 2개 권장)만 띄워서" → 구현함 · 시험 · 실측 도는 중(1번)
- 18:08 "ㅇㅇ 다시 돌려도 되고, 덤줄 독차지 규칙은 일단 설명으 해줘" → 시험 다시 걸음
- 18:09 "덤불 독차지는 그냥 자연스럽게 독차지가 되어야지 무조건 소유로 낙인을 찍는건 말이 안된다고 생각하기는 하는데 나는" → announcement 지시: 메인 세계 · 비교군 `bush_single=0`, `bush_pick` 지음 · 실측 도는 중
1. **결과 읽고 보고**(`runs/wk/sc-food-1207/` · 작업 폴더 기준)
   - `kk-e3-verify`(`run.sh`): 고친 둘레 시험 21파일 + 끈 상태 해시 → `summary.txt`, `done` / `failed`, 파일별 `test_*.txt`. 얼린 사본에는 `bush_pick`이 없다.
   - `kk-e3-measure`(`measure.sh 12b6b24f`): 위가 끝나고 해시가 같으면 → `test_bush` · `test_preflight` · 해시 · 40스텝 예비 → 팔 11 × 2,000스텝 → `meas/<팔>.txt`, `meas/done` / `failed`. 걸어 둔 스크립트는 도는 동안 고치지 않는다(멈추고 고친다). 스크립트는 돌려 본 적 없다(문법 · 팔 설정만 확인) → 예비에서 깨질 수 있다.
   - 팔: `old`(주인 규칙) 말고는 모두 `bush_single=false`, 기준은 `base`.
   - 보고할 값: 맞음 = 시야 밖 몫 · 때린 쪽이 시야 안(0~3스텝) · 묶일 수 있는 몫 / 덤불 = 머릿수 · 어른 굶음 · 치기 · 한 마리 몫(켬 · ÷n · 0.014 · 0.16, 주인 표지 남은 수) / 눈 값 항 · 소리 칸 몫 · 짝 팔의 태어남 · 번식 문 값 분포(`repro_gate_min` 값은 이걸 보고).
   - 통과하면 `engine3`에 합쳐 push · `docs/status.md`. 완료 기준: 목록 통과 + 끈 상태 해시 같음 + 보고.
2. **짓기 — 지금 바로, 시험 결과를 기다리지 않는다**(announcement 18:20 두 번째: "18:20 지시(맞음 ㉠ · 덤불 1~3)는 시험 결과를 기다리지 말고 지금 지어 주세요") · 아직 시작 안 함 · 새 팔은 `kk-e3-measure` 뒤에 붙인다.
   - 작업 폴더의 `kkumteul/` · `tests/`는 고쳐도 된다(두 서비스는 얼린 사본 · 커밋에서 꺼낸 사본을 쓴다). **`runs/wk/sc-food-1207/`의 `run.sh` · `measure.sh` · `meas.py`는 도는 동안 고치지 않는다**(`meas.py`는 팔마다 다시 읽힌다) — 새 팔은 따로 파일.
> 맞음 길은 추천대로 ㉡(옛 반사 유지)로 두고, ㉠을 지어 크기를 재 주세요. 새 길은 때린 개체를 기억에 묶는 몫이 옛 반사만큼 나올 때만 메인 세계에 켭니다. 아픔이 몇 스텝 남는 것은 사람이 타고나는 것이라 넣어도 됩니다. 남는 길이는 사람 값으로.
> 덤불(모두 스위치 · 기본 꺼짐):
> 1. 뜯는 빠르기: 0.014는 장이 흡수하는 한계라서 손과 입으로 뜯는 빠르기가 아닙니다. 흩어진 먹이와 사체에 상한이 없는데 덤불에만 걸면 덤불이 나쁜 먹이터가 될 뿐입니다. 사람이 열매를 따 먹는 빠르기의 실측으로 값을 다시 찾아 주세요. 못 찾으면 0.16 팔을 기본 후보로 두고 "임시 결정"으로 적습니다. 0.014 팔은 참고로만 재세요.
> 2. 밀치기: 겹쳤을 때 똑같이 밀리는 것을 몸무게에 따라 밀리게(무거운 쪽이 덜 밀림 · 두 몸의 운동량이 맞게). 덤불에서만이 아니라 어디서나 같은 물리로 넣습니다. 갓난이 · 안긴 아기가 튕겨 나가지 않는지 봐 주세요.
> 3. 맞으면 뜯기가 끊기는 것: 주인 규칙을 끄면 사라지니 따로 살려 주세요. 맞은 다음 스텝은 못 뜯는다(지금 bush_single의 꼴 그대로, 주인 표지 없이). 덤불 말고 다른 먹이도 같은지 보고, 다르면 같게.
> 지키는 쪽에 이득을 더 주는 장치는 넣지 않습니다. 2 · 3을 더한 팔 하나를 실측에 붙여 주세요(지금 걸린 kk-e3-measure는 그대로 두고 뒤에).

   - 자리: 맞음 = `body.py`의 `hit_in` 지우기 · `brain2_amyg.py`의 "제 아픔 · 닿음이 들어온 방위" 단서 / 밀치기 = `kernels.py` `_collide_find`(몸 크기 곱 `human_body.size_mult`) / 뜯기 끊김 = `bush.py` `bush_pass`의 `TOUCH_HIT`.
3. 스위치 5개(14b86157 · dea8f0e4)는 시험을 아직 안 썼다.

## 지은 스위치 (`engine3-wip` · 모두 기본 꺼짐)
- 7aa937a4: `mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt`
- 14b86157: `repro_gate_min` · `mate_touch` · `mate_choice_sc`
- dea8f0e4: `brain2_sc_sound` · `brain2_sc_hit_out`(`brain2_sound.py` — 켜면 `body_orient_cry` · `body_orient_hit`의 곧바로 돌리기는 꺼짐)
- 2ce96b32: `bush_pick`(0 = ÷n · 저마다 값 × 몸 크기 · 모자라면 비례). 사람 기준 0.014 = 장 흡수 상한(기초대사 2.5배 · Thurber 2019) × 이 세계 한 스텝 약 2.6일. 지금 `bush_bite` 0.16의 11분의 1이고 흩어진 먹이 · 사체에는 상한이 없다.

## 코드에서 확인한 것 (announcement에 18:18 보고)
- `brain2_sc_hit_out`은 시야 밖에서 때린 개체를 편도체에 못 묶는다: 아픔이 온 스텝에 맞은 칸에 보이는 개체만 단서인데 머리가 그 뒤에 돈다.
- 몸은 겹치면 서로 똑같이 밀릴 뿐(스텝당 0.5까지 · 크기 · 힘 무관), 한 덤불에 약 10마리 설 수 있다(어림). 서 있기만으로는 자리를 못 지킨다. 주인 규칙을 끄면 맞아도 뜯기가 안 끊긴다.
- 낱말 "mine"의 덤불 쪽은 주인 표지만 읽는다 → 끄면 든 것에만 남는다.
- 아비의 자식 기억은 안 지었다(아비 id 기록 · 닿음 옥시토신 · `mate_oxt`뿐).

## 지킬 것
- 사람이 타고나는 생리와 환경만. 특정 행동을 이끄는 장치(지키면 이득 등) 금지. 값은 사람 실측이 기본. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기(`aim_agent`는 읽기만) · 조합 행동 · **뇌 배치 19**(바꾸려면 main에 오른 뒤 20). engine2 = 무뎌짐 · 기억 · 복기.
- 시험은 파일 하나씩(전체 pytest는 세 줄을 합친 뒤 한 번). `kk-py.lock`은 4G 넘는 작업만, 시작 전 available ≥ 상한 + 2GB. `memcap`, rc 137 확인.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --no-legend; free -m` — 시험 · 측정이 도는지
- `D=.claude/worktrees/engine3/runs/wk/sc-food-1207; tail -n 8 $D/summary.txt $D/measure.log; ls $D/done $D/failed $D/meas/done $D/meas/failed 2>/dev/null` — 어디까지
- `git -C .claude/worktrees/engine3 log --oneline -3 engine3-wip` — WIP 커밋 위치
