# 꿈틀 엔진 둘째 줄 인수인계 (세션 `kkumteul-engine2`)
마지막 갱신: 2026-12-07 22:04 ET · 스물여섯째 세션: 해시 시험 닫음 · 시선/걷기 다시 뽑기와 실측 · 합침, 전체 pytest 대기
요약: engine 곁에서 구현 · 측정하는 줄. **작업 폴더 = `.claude/worktrees/engine2`(가지 `engine2`)로 들어가서 일한다.** 이 인수인계는 메인 체크아웃 판이 기준. 보고는 announcement에 SendMessage로만. **새 긴 판은 띄우지 않는다.** 모델은 sonnet + advisor opus 시험.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(원문, 자동)
- (이 세션에 사용자가 친 메시지 없음 — 자동 교대 · 알림으로만 진행) → 처리됨(해당 없음)
- announcement가 전한 말(12/07 16:48): "…구현할 것들 싹다 하고 … 사전 테스트 비교적 짧은 스텝으로 실측하고 괜찮을 때까지 문제 생기면 알려주고…" → 아직(1번)

**메모리 규칙(12/07 21:18)**: 새 시험은 available > 상한 + 2G이고 다른 kk-* 무거운 작업이 둘 이하일 때 하나씩.

1. **전체 pytest 결과 보기** — `kk-e2-full`이 `merge-1207` 12f52d97(push 안 함 · engine daef687d · engine3 8ecef9f8 · combo-e2 e3e8a345)을 파일마다 따로 돌린다(남은 7G 이상 · `/tmp/kk-py.lock`을 얻은 뒤 시작). 결과 `runs/wk/merge-full/` 아래 `full.log` · `failed.txt` · `done`. 실패는 누구 몫(engine · engine3 · 나)인지 갈라 내 것은 고치고, announcement에 보고. 완료 기준 = 실패 0 또는 남은 실패의 주인이 정해짐.
   - engine 정정(12/07 22:04): 잡기 칸 표를 옮긴 뒤의 "끈 상태 같음"은 아직 추정 — `kk-e-combo-b20`이 해시를 찍는다(engine 작업 폴더 `runs/wk/combo2-1207.unit.log` · 기대 off a4c6a76d · combo adc00a52 · combo_tool fc7c18a9). 깨지면 먼저 볼 곳: `test_aim` · `test_attack_team`의 못 박은 해시, 도구 · 동물(`held_tool` → `strike_tool`), 아기 안기 · 죽음 처리(carry · ungrab), 옛 체크포인트 읽기.
2. 시선 · 걷기 켤지는 announcement 답 대기(22:03 보고: 뚜렷한 해 없음 · 둘째 씨앗 굶음 0.0174 → 0.0211). 갈라 보라면 `runs/wk/combo-hash/gw.sh`에서 스위치 하나씩.
3. 상구 먹이 문제는 engine3 몫. `runs/wk/eye-occ-1207/ck/ckpt_000092400000.npz`는 engine3도 읽는다 — 지우지 않는다.
4. 뒤로 미룬 것:
- (판을 다시 띄우면) `runs/wk/handoff-engine2.md` 맨 아래 12/06 칸부터. 구경꾼 "때리는 것을 본 뒤 때린 개체를 더 침"을 씨앗 둘로.
- `dck/` 20GB쯤 — 옛 `d-on` · `d-off` · `d2-on` · `d3-on` · `d4-rp` 복사본은 지울 후보(지우기 전 announcement에 한 줄 물음).

## 결정 대기 (사용자)
(없음)

## 막다른 길 (해 봤는데 안 됨 → 이유)
- 시상 감각 아래 끝(`thal_kappa_floor` 0.7): 머릿수 · 굶음이 나빠짐(냄새 통과 몫 0.35).
- 구경꾼 벌 · 삼감(91.7M까지): 씨앗 바꾸면 뒤섞임 — 약하게 없음.
- 치기 감소를 규범 · 배움으로 읽기: 갓난이부터 줄어 있음.
- 어른 굶음을 "못 향함"으로 풀기(귀소 · 시야 · 반사 · 허기 이득 · 되새김 · 항상성): 다 0.017 ~ 0.024/해.
- 어른 굶음을 몸 · 뇌 잠 어긋남으로 풀기: `sleep_one` 끔 0.0149 · 켬 0.0151 — 약하게 없음.

## 시작 때 확인
- `systemctl --user list-units 'kk-*' --no-legend; free -h` — `kk-e2-full`이 아직 있는지 · 남은 메모리
- `tail -5 .claude/worktrees/engine2/runs/wk/merge-full/full.log` — 어느 파일까지 갔는지
- 끝난 것: 시선 · 걷기: 안만 보고 → announcement 답대로 지음 · 고정 해시 시험(원인 `hit_hold` 칸 · 기대값 그대로 10개 통과) e4843d2b · 시선/걷기 다시 뽑기(시험 292 통과) e3e8a345 — `combo-e2`(로컬만 · 통째로 main에 올리지 않음)

## 교훈 (상황 → 찾을 곳)
- 긴 대기 · 컴파일 메모리 · 캐시 · memcap → `grep -n '대기\|컴파일\|캐시\|memcap' sessions/handoff/kkumteul-engine2-lessons.md`
- 배치 · 칸 번호 · 가지 합치기 · 컴파일 없는 확인 → `grep -n '배치\|합치기\|빠듯\|해시' sessions/handoff/kkumteul-engine2-lessons.md`
- 측정 도구 · 감각 고치기 · 보고 규칙 → `grep -n '도구\|감각\|보고' sessions/handoff/kkumteul-engine2-lessons.md`
