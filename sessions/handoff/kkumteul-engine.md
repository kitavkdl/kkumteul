# 꿈틀 엔진 판 인수인계 (세션 `kkumteul-engine`)
마지막 갱신: 2026-11-30 03:30 ET · 다섯째 엔진 세션(03:11~03:30): 도는 실험을 기다리며 재회 · 낯섦 0단계의 기준(insight 검토 반영)과 도구 `reencounter.py`(시험 33)를 지음 — 아무것도 안 돌림 · 맥락 한도로 교대. **사용자는 02:12부터 자는 중 — 묻지 말고 끝까지.**
요약: 세계 시뮬레이션 꿈틀(공개 레포)의 **진화 시뮬레이션(엔진 판) 전담.** LLM 마을은 메인 `kkumteul` 몫 — `kkumteul/llm_village/` · 그 실행 · 유료 호출 · 작업 폴더 `night-2026-11-26`은 안 건드린다. **최종 목표 셋(`CLAUDE.md` 목적 칸): ① 규범·법·규율 ② 철학 ③ 시뮬레이션 인지 — 속도·도구는 수단.** 이 세션은 Fable · 높음. 아래 `<보관>` = `sessions/handoff/archive/kkumteul-history.md`, `<기록>` = `sessions/develop/kkumteul-communication.md`.

## 일하는 꼴
- **작업 폴더 `.claude/worktrees/engine` · 가지 `engine`**(origin/main을 따름). 커밋 → `git fetch origin && git rebase origin/main` → `git push origin HEAD:main`(고친 파일만 add).
- 같이 쓰는 `docs/status.md` · `sessions/tasks.md`는 엔진 판 칸만(충돌하면 양쪽 글을 다 살린다). 엔진 판의 기준 · 결과는 `<기록>` 끝에(기준 먼저 커밋 → 그 뒤에 읽거나 돌림).
- 실행 결과는 원래 폴더의 `runs/`. CPU 실험 칸은 이 세션 몫 — 띄우기 전 부하 · 메모리 확인, 칸마다 메모리 상한 2G · 스레드 1(칸 하나 약 1.2~1.3G), 동시 3~4칸까지.
- 방향 판단은 insight, 바깥 근거는 research(SendMessage), 보고와 사용자께 올릴 결정은 announcement로.

## 다음 세션이 이어서 할 것
0. 사용자 최근 말(이 세션에 직접 친 말은 없음 — 모두 announcement 중계 원문 · 기록 대조는 미확인)
- (11/30 02:12) "나 그리고 이제 잘게. 알아서 쭉 진행혀" → 진행 중(아래 1~4를 묻지 않고 끝까지 · 규칙 A는 기다림 · 보고는 announcement로)
- (11/30 02:11) "필요하면 develop problem solving이나 creative thinking은 언제든 돌려도 됨." → 받아 둠(막히면 `/develop` · 바깥 모델에 보낼 때는 전역 규칙 B·C 그대로)
- (11/30 02:02) "ㅇㅇ 병행은 ㄱㄱ. 본판 메인을 하는 애(fable)을 따로 해서 둘이 다르게 해도 괜찮을 것 같음. crew 수도 원하면 더 늘리고" → 처리됨(엔진 전담 세션)
- (11/29 11:30 — 메인 인수인계에서) "실험 칸 동시에 여러개 돌려도 됨. … 작업은 계속 진행해줘. 다 추천 대로 하면 될 듯." → 진행 중(아래 1~4)
1. **P19 침입 시험(목표 ①의 발판 — 관습의 앞단)**: 기준 절(grep -n 'P19 침입 시험 — 반 칸' <기록>). 도구 `wayfinder/stage2-4/sync_invade.py`. 완료 기준 = 미리 적은 낱말 하나로 닫힘.
   - **ㄴ) 본 실행(03:40쯤 끝)**: 유닛 `inv-i1-1~3`(세기 0.0375 · 19팔 × 판 20~25 · 가림 · 코드 사본 `runs/code-bc2feee` · 결과 `runs/sync-invade/i1/<팔>.json`). json은 판마다 새로 쓰인다 — 개수 19로는 "끝"이 아니다(유닛이 다 inactive여야).
   - **ㄷ) 판정(셋이 다 끝난 뒤 `judge`로 한 번만 → 결과 절 · status · insight · announcement · 그 뒤에야 사다리 json의 m)**: 명령과 갈림길은 <보관>의 '엔진 인수인계 본문(2026-11-30 03:3x' 절 ㄷ).
2. **버튼의 다음 계단 · 0단계 손 관문(목표 ②)**: 기준 · 고침 ㄱ~ㅅ · 도구가 메운 구석 ㉠~㉫(grep -n '버튼의 다음 계단 — 끼니 신호를' <기록>). 도구 `wayfinder/stage2-4/meal_value.py`(`run` · `judge`) · 시험 `tests/test_meal_value.py`. 완료 기준 = 관문의 낱말 하나.
   - **첫 줄(72판 · 판 약 70초)**: 유닛 `mv-g1-a`(W0 · W1 · W2)가 03:07 ET부터 도는 중. **남은 두 칸은 P19 세 칸이 끝난 뒤 띄운다**: `memcap --bg mv-g1-b --log <원래 폴더>/runs/meal-value/g1/mv-g1-b.log --max 2G -E NUMBA_NUM_THREADS -E OPENBLAS_NUM_THREADS -E PYTHONPATH -- env -C <원래 폴더>/runs/code-0c16736 nice <원래 폴더>/.venv/bin/python wayfinder/stage2-4/meal_value.py run <원래 폴더>/runs/world4/checkpoints/ckpt_000089611957.npz --worlds W3,W5 --arms lab,mute --blind --json-dir <원래 폴더>/runs/meal-value/g1`(스레드 둘 다 1 · PYTHONPATH = 코드 사본 — 판정은 고친 작업 폴더의 도구로) · `mv-g1-c`는 `--worlds W4`.
   - **판정(세 유닛이 다 끝나면 `judge` 한 번 → 낱말에 따라 둘째 줄 60판 → `judge` 한 번 더)**: 명령과 갈림길은 같은 절 '판정'.
3. **재회 · 낯섦 0단계(목표 ① — "어긴 자를 다르게 대하기"의 앞 조건 · 5바퀴의 안 잰 P41 · P44)**: 기준 + insight 답 반영(grep -n 'P41 붙박이 이웃 · P44 낯섦 감각 — 0단계' <기록>부터 끝까지). 도구 `wayfinder/stage2-4/reencounter.py` · 시험 `tests/test_reencounter.py`(33 통과). 완료 기준 = 낱말 셋(P41 · P44 · 해 읽기).
   - **다음 한 걸음**: 돌리기 전에 둘 — 충동(떨리는 손 `norm_impulse` > 0)이 켜진 작은 공격 세계에서 되짚기 비를 보는 시험 한 꼴(2축 검토가 남긴 것 · 도구가 메운 구석 ㉠~㉨은 기준 절 끝에 적음) · 변이 시험(도구를 일부러 망가뜨려 시험이 잡는지 — 안 함) → **칸이 빌 때 두 번 돌린다**(코드 사본을 새로 떠서 · 칸마다 메모리 2G · 스레드 1 · 예열 3,000 + 2,000 × 6 = 15,000스텝): ㉮ `reencounter.py <원래 폴더>/runs/world4/checkpoints/ckpt_000089611957.npz --json runs/reencounter/r0/w4.json`(P41 · P44 판정) ㉯ 같은 꼴로 `runs/n-w-t50-i0.015-meas-a/checkpoints/ckpt_000089641957.npz --json …/harm.json`(해 뒤 재회 ρ_act — world4 · 사냥감 세계는 개체끼리 공격이 꺼져 있다) · 서술용 ㉰ 사냥감 세계 `h2-prey` 1,201만.
   - **읽기(json의 `verdict` 한 번 → insight에 수치 · status · announcement · 낯섦 입력의 엔진 옵션은 안 짓는다)**: 같은 절 '읽기'.
4. 5바퀴의 안 잰 나머지 셋(P02 · P13 · P35 — insight가 청할 때 · 기준 먼저).
5. 뒤로 둔 것(기록용 — 규범 경쟁 해석을 status에 · P43 메아리 시험 · `sync_invade` 변이 시험 · 전체 시험 · tasks.md에 재회 줄): <보관> 같은 절 '뒤로 둔 것'.

## 결정 대기 (사용자) — 막지 않음
- **버튼 다음 계단의 진화 갈래 크기**: 관문이 서면 여덟 갈래(가짜 몫 셋 + 대조 × 씨앗 둘) × 300만 스텝(네 칸으로 이틀 안팎)을 돌리려 한다. 11/29에 "추천대로" 하신 것은 갈래 넷 · 하루 안팎 — 답이 없으면 그 크기로 먼저 띄우고 여덟으로 늘릴지는 여쭌다.
- 매-비둘기 판을 지금 구조 판과 나란히 띄울지(나란히면 메모리 약 0.5GB 더). 차례 그대로가 기본.
- (디스크) 끝난 갈래 중간 체크포인트 약 19G — 11/26 안 지우기로 하심(빠듯하면 다시 여쭘). 시제품 작업 폴더 셋(`.claude/worktrees/agent-*`)도 사용자 확인 전에는 안 지운다.

## 막다른 길
- 앞선 넷(손 팔 관문 세기만 낮추기 · 침입 시험 주 값을 로짓으로 · 버튼 사다리 0.25~4배만 · P20 첫 계단 기록으로 가르기) → <보관> 같은 절 '막다른 길'.
- 프로세스당 스레드를 늘려 빠르게 → 1 · 2스레드가 같다. 동시에 여러 개가 답.
- "해 뒤 재회"를 world4 · 사냥감 세계에서 세기 → 두 세계 모두 개체끼리의 공격 물리가 꺼져 있다(도덕 배터리의 "공격 시도"는 물리 없는 출력) — 공격이 켜진 `n-w-…-meas-a`에서 센다.
- 쾌락 버튼을 "학습 켠/끈 갈래"로 견주기 → 학습률이 남은 계통은 그 장치가 꺼진 세계다. 그 밖은 `sessions/handoff/kkumteul.md` "막다른 길" 칸.

## 시작 때 확인
- `systemctl --user is-active inv-i1-1 inv-i1-2 inv-i1-3 mv-g1-a mv-g1-b mv-g1-c` + 원래 폴더 `runs/sync-invade/i1/slot*.log` · `runs/meal-value/g1/*.log`의 끝 줄과 오류 줄(json은 `judge`로만 연다)
- `git fetch origin && git log --oneline -3 origin/main` · `ListAgents`(`kkumteul` · `-announcement` · `-insight` · `-research`)
- `free -m | sed -n 2p; uptime` — 칸을 얹기 전에(코어 12)
- 끝난 것: 재회 · 낯섦 기준(`ca11923`) + insight 답 반영(`52289bf`) · 도구 `reencounter.py`(`242d520` + 2축 검토 반영 — 시험 33)

## 교훈 (상황 → 찾을 곳)
- 시험 돌리는 법: 원래 폴더의 `.venv/bin/python -m pytest -q -p no:cacheprovider`(메모리 상한 2G · 스레드 2 · 전체 4~8분) → grep -n '인수인계 4b 줄(2026-11-29 15:2x' <보관>
- 이 작업 폴더 세션에서 원래 폴더 경로가 든 명령이 다른 것과 묶이면 막힌다(`;` · `&&` · `cd` · `git -C` · `git archive -o <원래 폴더>`) → 스크래치패드에 스크립트로 써서 `bash <스크립트>` 한 줄로. 코드 사본은 `git archive -o <스크래치>/<tar> <커밋>`(단독 명령) 뒤 스크립트에서 `runs/code-<커밋>`에 푼다.
- 새 코드 사본의 첫 실행은 numba 컴파일로 200초쯤 더 든다 → 한 칸을 먼저 띄워 캐시가 생긴 뒤 나머지를 띄운다. world4 체크포인트는 `runs/world4/checkpoints/` 아래.
- 새 값을 세기 전에 그 세계에 그 장치가 켜져 있는지 `runs/<실행>/config.json`부터 본다(공격 · 사냥감 · 규범) — 바탕 실행의 통계 파일은 `stats.jsonl`.
- 기다리는 법 · 값을 바꿔 잴 때 · 비율 견주기 · 장부 · 겨루기 → <보관> '엔진 인수인계 본문(2026-11-30 03:3x' 절 '교훈(옮김)'과 `sessions/handoff/kkumteul.md` "교훈" 칸
