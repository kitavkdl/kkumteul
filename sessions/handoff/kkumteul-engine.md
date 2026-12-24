# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-12-24 14:45 ET · LLM 휴경 마을 지음 · 0단계 첫 시도 무효(전부 거절 · $0.40) · 재실행 승인 대기
요약: 목표 ①(규범)을 따로 지은 작은 세계에서 묻는 줄을 맡는다. 본판 메인 A · B는 계속 멈춤(사용자 지시). 사용자 말과 보고는 announcement로만. 공개 레포 · 검토 없음 · 작업은 메인 체크아웃에서.

## 다음 세션이 이어서 할 것
0. 사용자 말(announcement 전언)
- (12/24 05:20) 옛 줄이 아니라 휴경 금기만 진행 → 처리됨(실패로 닫음 · `docs/norm-fallow-1224.md` 결과 절)
- (12/24 14:23) "LLM 개체로 다시 해 보자" → 세계 코드까지 지음 · 확인 판은 다시 불러야 함(1번)
- (12/24 14:30) "ㄱㄱ" → 0단계 확인 판만 승인(240호출 · 상한 $2). 240호출은 거절로 다 씀. 1 · 2단계는 승인 없음
1. **확인 판 다시 부르기 — 새 승인이 온 뒤에만.** `docs/norm-llm-1224.md`의 "고정 값"과 "0단계 첫 시도" 절을 먼저 읽는다. 코드 `kkumteul/llm_village/fallow.py`.
   - 새 이름으로 부른다(`fallow0b-haiku` · `fallow0b-sonnet`). 옛 `runs/llm_village/fallow0-*`는 무작위로 채워진 것이라 읽지 않는다.
   - `scripts/llm-call fallow --name fallow0b-haiku --stage 0 --backend anthropic --model claude-haiku-5-5 --effort low --max-calls 120 --max-usd 0.2` / Sonnet은 `claude-sonnet-5-6 … --max-usd 1.4 --max-tokens 2500`. 상한은 승인받은 금액에 맞춘다(요청한 것은 합 $1.60).
   - 하루치 답부터 본다. 이어서 `python -m kkumteul.llm_village.fallow --name <이름> --read` · `--chronicle main-0` · `--diary main-0 <이름>`.
   - 끝나면 쓴 금액 · 판정 · 읽을 만한 장면을 announcement에 알리고 `docs/status.md`도 고친다.
2. 사용자가 승인하면 그 범위 · 상한까지만 부른다. 접는 선(초안 4절)을 지킨다.
3. 메인 세계 A · B(engine2 담당 · 코드 e08e4b6f): `kk-main-a` · `kk-main-b`는 사용자 지시로 멈춘 상태 — 켜지 않는다. `runs/code-e08e4b6f` · `runs/wk/main-a` · `main-b`는 건드리지 않는다(저장 읽기만).
4. 뒤로(메인 세계 결과 전에는 새로 짓지 않음): 91.9M 판 비교 · 세계 스위치를 개체 유전자로 겨루기 / 알 먹기도 치기 출력을 읽음 / 출산 사망을 굶음과 따로 세기.

## 결정 대기 (사용자)
- LLM 휴경 마을 확인 판을 한 번 더 부를지(240호출 · 남은 $1.60 안 · 추천) / 멈출지. 12/24 14:45에 announcement로 여쭘. 답 전에는 유료 호출 0.
- 저장 정리: `runs/wk/starve-1208/{ramp-s1,ctl,ramp-s2}`(각 2GB) · 옛 `runs/wk/warm-*` 10개 · `food-1209/ck` · `swap-1210`의 저장 · `a1-1210/ck48`(각 1GB) · `ident-1210/ck`(2GB)를 지워도 되는지.
- (본판 재개 때) 위둔덕 먹이 칸이 독 · 돌멩이 쪽으로도 돈다. 먹을 것만 받게 할지(`brain2_sc_food_edible` · 기본 꺼짐).
- (본판 재개 때) 반사 섞기 유전자 0.8 · 허기 이득 8 · 항상성 예산은 임시 값. 판 비교 지표를 한 생애 먹은 양에서 겨루기로 바꿀지.

## 막다른 길
- 휴경 금기(작은 배우는 개체): 깔아 준 동안 40/48무리에 서로 다른 금기가 섰으나 걷어내면 0/40, 변형도 0/45. 세대가 바뀌기 전에 벌부터 꺼졌다. 장치를 덧붙이지 않는다. 다음 안(`docs/norm-next-1224.md`)은 세워 둠.
- 옛 LLM 마을: 벌할 값을 못 치르는 판(114번 중 1번만 섬) · 늘 어기는 코드 주민 · 빠듯한 살림(전멸 두 번). 초안 5절.
- 본판의 A1 · A2 · B1 줄과 측정 도구 자리는 `archive/`와 `wayfinder/stage2-4/results.md` 끝 절.

## 시작 때 확인
- `cd ~/git/kkumteul && git status --short && git log -3 --oneline`
- `uptime; free -m | sed -n 2p; systemctl --user list-units --type=service --state=running --no-legend | grep kk- || echo '(없음)'` — kk 유닛은 없는 것이 정상(본판 멈춤)
- 끝난 것: 휴경 금기 구현 · 판정(0fae660d · 70d3d8df) · 다음 안 초안(2da5796f) · LLM 초안(9ab31824)

## 교훈
- ★ (12/24) 모델에게 "속마음 · 머릿속 생각"을 답에 적으라고 하면 전부 거절된다(`reasoning_extraction`). 표현을 바꿔 비켜 가지 말고 칸을 빼고 API의 생각 요약을 쓴다.
- ★ (12/24) 시험 뒤에 `| tail`을 붙이면 실패가 가려진다 → `set -o pipefail`, 파이썬은 `.venv/bin/python`.
- ★ (12/24) 실패 까닭을 보고할 때 → 무엇이 **먼저** 꺼졌는지 시간 순서를 보고 말한다(이번에 "세대 전달이 빈자리"라고 했다가 "벌할 까닭"으로 고침).
- ★ (12/24) 새 배우는 개체를 지을 때 → 양성 대조부터 살린다. 표식 대조가 죽어 있었던 까닭은 굶어 일찍 죽는 것과 안 해 본 행동이 나빠 보이는 셈이었다.
- ★ systemd로 돌릴 때 → 절대 경로(`~/.local/bin` 없음). memcap은 `<레포>/.venv/bin/python`과 함께.
- 보관된 교훈 → `runs/wk/handoff-engine-archive.md`를 `grep -n '교훈' -A10`

## 원칙
서두르지 않는다 · 작은 세계에서 먼저 · 기준과 값은 결과 전에 고정 · 음성이면 닫는다 · 특정 행동을 시키는 낱말을 주민에게 주지 않는다.
