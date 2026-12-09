# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-08 22:02 ET · 백스무째 — 탐침 마무리 대기 · 굶음 줄이기 확인 1 ~ 3 끝(8940b268). 지난 경과 · 교훈 전문은 작업 폴더 `runs/wk/handoff-engine-archive.md`를 `grep -n`으로.
요약: 진화 시뮬레이션(엔진 판) 전담 · 공개 레포. 목표 셋(① 규범 → ② 철학 → ③ 시뮬레이션 인지). 사용자 말과 보고는 announcement로만. 작업 폴더 `.claude/worktrees/engine`(push는 `git push origin HEAD:main`만), `runs/`는 메인 체크아웃 것. 검토 없음. 돌리는 법 `docs/how-to-run.md`. status · 인수인계 커밋은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언)
- (12/08 15:19) `docs/time-split-design.md` 2절 "닿음을 보장한 탐침"만 진행. 쪼개기 코드와 작은 세계 12판은 아직 아니다 → 아직(1번)
- (12/08 21:47 결정) 굶어 버티는 기간을 몇 세대에 걸쳐 서서히 줄이는 판. 탐침 보고 다음 차례 → 아직(2번) · 21:52 접수 답 함

1. **탐침 마무리** — 유닛 `kk-eng-probe-more`(시드 15 ~ 23 + 전체 보고)가 engine3 `kk-e3-starve`와 잠금을 번갈아 써 22:30 ~ 23:00에 끝(21:34에 `s22-ret`까지). `runs/wk/probe-1208/more.log`에 `== report 끝 rc=0`이면 끝. 안 끝났으면 **백그라운드 대기를 새로 건다**(앞 세션 것은 멈춤). `main.log`의 보고(시드 셋)는 중간값이라 안 쓴다.
   - 판정 = 설계 글 **2-1** + 시드 늘림 문단(넷씩 세 묶음 모두 음수 · cf9702fc). 켬 · 끔 되맞음, 없음 판 켬 · 끔 B 앞 치기 명령 중 하나라도 150 미만이거나 nan이면 "못 가름". 도는 동안 `scripts/punishprobe.py`는 안 고친다.
   - 관찰에 적을 것: B를 치는 몫이 배움 끔 ≫ 켬 · 끔은 치기 문 약 0.92로 늘 높음(끔이 중립이 아님) · 켬 자료가 훨씬 적음 · A가 많이 죽음(`s12-ret` 87 중 64가 에너지가 서서히 0 · 21은 상대 죽음 · 붙여 둔 탓인지 미확인).
   - 완료: 설계 글 · `wayfinder/stage2-4/results.md` · `docs/status.md`에 적어 커밋 → announcement(`ListAgents`의 interactive 쪽)에 결론 세 줄 + 커밋 번호 + rc. 안 줄면 "시간이 문제가 아님 — 배움 길의 어디에서 끊기는가" 한 줄(보고의 "사슬 중간값").
2. **굶음 기간 줄이기** — `docs/starve-ramp-design.md`에 확인 결과 · 짝 값 규칙 · 팔과 단계까지 적음. 1단계 각본 초안 `runs/wk/starve-1208/ramp-s1-draft.json`(미리보기는 `hum_starve_y`만 검사 · `male_min_energy`를 넣은 뒤 다시 검사 안 함).
   - 다음 한 걸음(1번 뒤): 설계의 "띄우기 전 남은 것" 4 · 5 — 무너짐 기준과 감시 → 코드 e08e4b6f 따로 베껴 새 캐시 데우기 → `branch` 두 팔.
   - 상한 + 2GB · oom 800 · `kk-py.lock` · 끝나면 prune. 완료: 띄우면 유닛 이름과 단계 시각을 announcement로.
3. 메인 세계 A · B(engine2 담당 · 코드 e08e4b6f): `kk-main-a` · `kk-main-b`를 끄지 않는다. `runs/code-e08e4b6f`(캐시 포함) · `runs/wk/main-a` · `main-b`는 건드리지 않는다(저장 읽기만).
4. 뒤로(메인 세계 결과 전에는 새로 짓지 않음): 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기(archive 3 · 4번) / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.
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
- `systemctl --user is-active kk-eng-probe-more; tail -15 ~/git/kkumteul/runs/wk/probe-1208/more.log; free -m | sed -n 2p` — 탐침
- `~/git/kkumteul/.venv/bin/python ~/git/kkumteul/runs/wk/probe-1208/harvest.py` — 켬 · 끔 사건 수
- 끝난 것: 굶음 줄이기 확인 1 ~ 3 · 짝 값 규칙(8940b268) · 시드 늘림 판정 고정(cf9702fc)

## 교훈 (상황 → 찾을 곳)
- `memcap` 작업 멈추기 · 첫 컴파일 · 새 개체 필드 · 새 유전자 블록 · `--b2g-set` · rc=139 → grep -n '교훈' -A10 <작업 폴더>/runs/wk/handoff-engine-archive.md
- systemd 유닛에는 `~/.local/bin`이 없다. 도는 bash 스크립트는 제자리에서 고치지 않는다.

## 원칙
서두르지 않는다 · 한 번에 한 가지만 다르게 · 작은 세계에서 먼저 · 배울 거리 없이 띄우지 않기 · 사람 몸 · 뇌 재료 + 평상의 환경만 · 특정 행동을 끌어내는 장치 금지 · 값은 사람 실측과 출처 · 머릿수는 근거로 안 쓴다.
