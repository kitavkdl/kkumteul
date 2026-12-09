# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-09 02:40 ET · 백스물한째 — 탐침 닫음(못 가름 · 627b6e18) · 굶음 줄이기 본판 도는 중(`kk-eng-ramp` · 02:33 시작). 지난 경과 · 교훈 전문은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(push는 `git push origin HEAD:main`만), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`. status · 인수인계 커밋은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
사용자 취침 중(12/09 02:48 ET부터) — ~/.claude/docs/sleep.md
0. 사용자 말(announcement 전언)
- (12/08 15:19) 시간 쪼개기는 "닿음을 보장한 탐침"만 승인 → 끝남(못 가름 · 쪼개기 코드 · 작은 세계 12판은 안 지음 · 결정 대기에 남음)
- (12/08 21:47 결정) 굶어 버티는 기간을 몇 세대에 걸쳐 서서히 줄이는 판 → **도는 중**(2번)

1. **굶음 기간 줄이기 읽기** — 유닛 `kk-eng-ramp`(12/09 02:33 ET 시작 · 판당 약 35분 · 6판 약 4시간 + 잠금 대기). `runs/wk/starve-1208/run.log`에 `== 사슬 끝`이면 끝, `collapsed` 파일이 있으면 무너져 멈춘 것(그 단계 로그 · `stats.jsonl` 먼저).
   - 차례: `ramp-s1`(줄임) → `ctl`(대조 · 1만 스텝) → `ramp-s2` → `ctl` 이어 → `ramp-s3` → `ctl` 이어. 단계마다 `hum_starve_y` 10.3 → 4 → 2 → 1, 앞 3,000스텝에 내리고 평평. 설계 `docs/starve-ramp-design.md`(무너짐 기준: 재주입 1번이라도 · 머릿수 350 아래 세 기록 연속).
   - 읽기: 같은 스텝 창(`ctl`의 스텝은 91,940,000 + 1만 · 2만 · 3만)끼리 머릿수 · 재주입 · 굶음 몫(`dshare_starve`) · 먹은 양(`w_eaten_per_life`) · 에너지 평균을 줄임 대 대조, 배움 켬 · 끔 차. 판이 끝난 뒤 `ramp-sN`의 끝 저장에서 굶음 추적 · 구경꾼을 돌릴 수도 있다(`docs/how-to-run.md` 5). 남는 차이는 설계 글 "팔과 단계"에 적음.
   - 완료: 결과를 `wayfinder/stage2-4/results.md` · `docs/status.md`(관찰 · 기각 · 마지막 갱신일) · `status-history.md`에 적고 커밋 → announcement에 결론 세 줄 + 커밋. 사슬이 끝까지 가면 중간 저장은 스스로 지움(손으로 멈추면 `ckpt_prune.py --force`).
   - 알아 둘 것: 각본을 쓴 판에서 가르면 설정이 앞 단계의 시작값으로 돌아가 2 · 3단계는 `hum_starve_y` · `male_min_energy`를 `--set`으로 다시 준다(ramp.sh에 반영). `memcap` 안 명령 속 `$$`는 `$`로 바뀐다 → 안쪽은 파일(`inner.sh`)로. 데우기는 4G 상한으로 되었다(첫 시도 rc=137 · 둘째 성공).
   - 도는 동안 새 도구를 짓지 않는다. 판을 멈추거나 설정을 바꾸려면 먼저 보고.
2. 메인 세계 A · B(engine2 담당 · 코드 e08e4b6f): `kk-main-a` · `kk-main-b`를 끄지 않는다. `runs/code-e08e4b6f`(캐시 포함) · `runs/wk/main-a` · `main-b`는 건드리지 않는다(저장 읽기만).
3. 뒤로(메인 세계 결과 전에는 새로 짓지 않음): 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.
- 옛 `runs/wk/warm-*` 10개는 그대로 둔다(announcement가 사용자께 여쭙는 중).

## 시험 · 서버 규칙
- 새 시험 · 측정은 available ≥ 상한 + 2GB이고 다른 무거운 kk 작업이 둘 이하일 때만 하나씩.
- pytest는 파일 하나씩 따로 프로세스(`memcap --max 3 ~ 4G` · `<레포>/.venv/bin/python`).
- 꺼짐 해시 `runs/wk/offhash20.py <코드 폴더>`(off a4c6a76d · combo adc00a52 · combo_tool fc7c18a9) · 사람 해시 `runs/wk/build-1207b/humhash.py`.

## 결정 대기(사용자) — 판을 막는 것 없음
- 시간 쪼개기 남은 둘(탐침 결과 뒤 · 마주침 길이 중앙값 12라 쪼갤 까닭이 약해짐): ㉯ 닿은 동안만 몸 + 뇌를 잘게(권함) ㉰ 작은 세계는 새로 시작(권함) / 메인 저장에서 오려 내기.
- 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산(은닉 4 · 운동 제안 2)은 임시 값.
- 판 비교 지표를 한 생애 먹은 양에서 겨루기(유전자 몫)로 바꿀지.
- 전역 지침 파일이 기준 크기를 약 200자 넘음 — 줄일지(announcement 판단).

## 막다른 길
- 출산 건넴을 한 번에 0(`e-nogift`): 2만 스텝에 머릿수 128 → 끔.

## 시작 때 확인
- `systemctl --user is-active kk-eng-ramp; cat ~/git/kkumteul/runs/wk/starve-1208/run.log; ls ~/git/kkumteul/runs/wk/starve-1208/collapsed 2>&1 | tail -1; free -m | sed -n 2p`
- 끝난 것: 탐침 닫음(627b6e18 · 못 가름) · 굶음 줄이기 설계 · 무너짐 기준(03983716)

## 교훈 (상황 → 찾을 곳)
- `memcap` 작업 멈추기 · 첫 컴파일 · 새 개체 필드 · 새 유전자 블록 · `--b2g-set` · rc=139 → grep -n '교훈' -A10 <작업 폴더>/runs/wk/handoff-engine-archive.md
- systemd 유닛에는 `~/.local/bin`이 없다. 도는 bash 스크립트는 제자리에서 고치지 않는다.

## 원칙
서두르지 않는다 · 한 번에 한 가지만 다르게 · 작은 세계에서 먼저 · 배울 거리 없이 띄우지 않기 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
