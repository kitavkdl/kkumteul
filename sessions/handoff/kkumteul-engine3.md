# 꿈틀 엔진 셋째 줄 인수인계 (세션 `kkumteul-engine3`)
마지막 갱신: 2026-12-08 17:2x ET · 씨앗 12 끝(기준 판과 전 칸 같음) · 씨앗 13 · 14는 `kk-e3-hit2`에서 대기 · 판정은 셋 다 본 뒤
요약: engine · engine2 곁에서 구현 · 측정하는 셋째 줄. 공개 레포. **작업 폴더 = `.claude/worktrees/engine3`(가지 `engine3-wip`).** 보고는 announcement에 SendMessage로만. 검토 없음. 돌리는 법 `docs/how-to-run.md`, 상태 `docs/status.md`.

## 다음 세션이 이어서 할 것
0. 사용자 직접 말: 없음(announcement 전언만).

1. **"평생 배움의 생존 이득이 그냥 덜 치기 때문인가" 진단**(사용자 방향 12/08 15:01 · announcement 전언 · 시간 쪼개기보다 먼저)
   - 건 것: 유닛 `kk-e3-hit` = `runs/wk/learn-1208/chain_hit.sh`: 점검 50스텝(`h-pre.log`) → 씨앗 12(`h-ga12`, (가) 재현 · 대조 `h-cmp.log`) → 씨앗 13 → 14. 판마다 약 40분.
   - `h-pre`가 끝나면 `check_pre.py`(치기 칸이 차는가 · 세계가 `a-ga`와 같은가), 씨앗 셋이 끝나면 `read_hit.py h-ga12 h-ga13 h-ga14`.
   - 씨앗 12 한 판(판정 아님): 켬/끔의 30살 생존 0.365 / 0.268 · 친 수 2.8 / 11.2(개체-스텝 1000당) · 맞음 2.0 / 1.9 · 싸움 순손실 차는 먹은 양의 0.2% · 치기 0인 개체끼리도 생존 차 남음. 컴파일 캐시가 찬 뒤 RAM 최대 2.1G→ 씨앗 13 · 14는 상한 4G · 시작 기준 6144(announcement 지시 17:17).
   - 유닛 이름은 지금 `kk-e3-hit2`. 이 판은 상한 5G · 시작 기준 7168MB(사용자 승인 12/08 16:26, announcement 전언). 끝나면 무엇으로 돌았는지 · rc를 announcement에 보낸다.
   - 확인: `h-cmp.log`가 모든 칸 "같음"인가 · 도는 파이썬의 `/proc/<PID>/oom_score_adj`가 800인가.
   - 도구: `meas_hit.py`(`meas_learn.py` + 읽기) · `code_hit/`((가) 얼린 `code`에 치기 사건 기록만 `s.atk_tot`에 더함) · `run_hit.sh` · 캐시 `nbc_hit`.
   - 결과 `out/<이름>.hit.npz`: 개체 × 나이 칸(젖~7 · 7~15 · 15~30 · 30~40 · 40살+)의 `steps eaten strike cost hit_p gain_p taken_p lost_p prey meat lost_all wound_e` / `opp`[창 5 · 20 · 100, 켬0 · 끔1, 때린이0 · 맞은 뒤 남1 · 안 맞음2, 기회 · 친 것] / `run_weaned` · `run_adult`(닿는 거리에 이어 머문 스텝 히스토그램).
   - 읽을 것: ㉠ 켬/끔의 친 수 · 맞은 수 차이 ㉡ 개체-스텝당 싸움 순 에너지(`cost + lost_all + wound_e − gain_p − meat`) 차이 대 먹은 양 차이(`eaten`에는 `gain_p` · `meat`가 안 들어감) ㉢ 7살까지 산 개체를 젖~7살의 치기율로 나눠도 그 뒤 생존 차이가 남는가 ㉣ 나이 칸별 먹은 양 ③ `opp`의 친 몫 ④ 마주침 길이 중앙값 · 분포. 맞아 죽는 스텝은 빠지고, `wound_e`는 어림, ③ · ④는 막대기의 늘어난 거리를 뺀다.
   - 판정은 판마다 머릿수부터 보고 **씨앗 셋을 다 본 뒤** "약하게 있음 / 없음 / 모름" → `wayfinder/stage2-4/results.md` · `docs/status.md`(이력 `docs/status-history.md`) 커밋 · push → announcement에 세 줄 + 커밋 번호.
2. 미룸: `measure-c` · `measure-path`는 지금 다시 걸지 않는다. `hum_path_size`는 메인 두 세계 다 켬. "맞은 쪽으로 안 돌아봄"(추정)은 메인 세계 뒤.

## 지은 스위치 (모두 기본 꺼짐)
`mate_consent` · `nurse_front` · `body_horm_brain` · `brain2_sc_food_value` · `mate_oxt` · `repro_gate_min` · `mate_touch` · `mate_choice_sc` · `brain2_sc_sound` · `brain2_sc_hit_out` · `bush_pick` · `collide_mass` · `hit_stops_eat` · `brain2_hit_hold` · `hum_path_size` · `taste_field_only` · `brain2_hurt_decay`(켜지 않기로 · 세계 시간을 5배로 잘게 할 때 다시 볼 값)

## 지킬 것
- 사람이 타고나는 생리와 환경만. 행동을 이끄는 장치 금지. 하나씩 스위치 · 끄면 옛 해시 · 에너지 장부 시험.
- 시간에 걸린 값은 먼저 **1스텝 = 2.6일**로 환산해 사람 실측과 견준다.
- 겹침: engine = `sc_top` · 시선 · 대상 고르기 · 조합 행동 · 뇌 배치 · learn_off. engine2 = 무뎌짐 · 기억 · 복기.
- 실험: 시작 기준 = 상한 + 여유 2G(12/08 16:16 사용자 결정, announcement 전언 · `cap` · `need-mb` 파일, 지금 4G · 6144) · 하나씩 · `oom_score_adj` 800 이상(메인은 500. `memcap`이 500으로 덮으므로 그 안쪽에서 다시 800을 쓴다 — `run_hit.sh` 참고). 시험은 파일 하나씩, `memcap`, 공용 잠금. 새 캐시의 첫 시험은 10분을 넘으니 백그라운드로.
- 메인 세계 `kk-main-a` · `kk-main-b`(engine2 · 상주 · 얼린 사본에서 돎)는 끄지 않는다.

## 결정 대기 (사용자)
- (급하지 않음) 전역 지침 파일이 크기 기준 6,500자를 101자 넘음 — 「그 밖」의 세션 진단 제안 줄을 문서로 옮기는 안.

## 막다른 길
- `systemd-run`에 `run2.sh`를 바로 걸기 → 실행 권한이 없어 203/EXEC로 즉사. `bash <스크립트>`로 걸고, 몇 초 뒤 `systemctl --user is-active`를 확인한 다음에 "걸었다"고 보고한다.
- 걸어 둔 `kk-e3-*` 서비스를 `systemctl --user stop`으로 끄기 → 자동 모드가 거절. 새 이름 · 새 폴더로 건다.
- 유닛 안에서 `memcap`만 부르기 → PATH에 없음. 스크립트에 `export PATH="$HOME/.local/bin:$PATH"`.
- (참고) 전에 문턱 5G로 띄웠을 때 available 1.7G까지 떨어지고 대기 셸이 자동 종료된 일이 있다. 상한 + 2G 기준은 사용자 결정이므로 그대로 쓰되, 띄운 뒤 `free -m`을 본다.
- 맛 장치 시험에 `preset=ext` → 설정 검증에서 멈춤. `preset=taste`.
- 얼린 사본에 `kkumteul tests scenarios scripts`만 담기 → 맛 시험 8건 실패. `wayfinder/`도 담는다.
- `cd <폴더> && git …` → 훅이 막음. `git -C <폴더>`.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --state=running --no-legend; free -m` — `kk-e3-hit2`가 아직 도는지(끝났으면 목록에서 사라짐)
- `grep -h '^==' .claude/worktrees/engine3/runs/wk/learn-1208/h-*.log` — 어느 판까지 시작 · 끝났는지(빈 출력 = 아직 메모리 대기)
- 끝난 것: 흔적 대 탈 시차 fd81f651 · 독 충동 스위치 d55db7ca · 메인 A·B 치기 읽기 3f0df1f8(배움 켠 A는 사람 · 사냥감 모두 덜 침(약하게) · 가려 삼가는 것은 아님 · 어느 배움 부품인지 모름)
