"""인간 재료 — 번식(hum-repro가 채운다). 임신 · 수유 · 안김(아기와 닿음) · 근친의 값.

뼈대(hum-base)는 이 빈 모듈과 hum_p 구간만 만든다. **world.step에 부르는 자리를 만들지 않았다** — 번식 에이전트가 process_births 둘레와
스텝 안의 제 자리에 직접 건다(다른 셋과 달리 스텝 머리 한 곳이 아니다).

- 이 파일이 쓰는 저장 칸(뼈대가 선언 · float32 · 기본 0): s.hm_suck(직전 스텝에 젖을 물린 / 빤 양) · s.hm_birth(직전 스텝에 낳았으면 1) ·
  s.hm_inf(직전 스텝에 아기와 닿아 있던 정도 0 ~ 1). 호르몬(human_horm)이 다음 스텝에 읽는다.
- 곱 칸 s.hm_met(임신 · 수유의 대사) · s.hm_spd(임신 후기 속도 ↓) · s.hm_frc · s.hm_brn에는 *= 로만 곱한다(float64 · 저장 안 함). 곱 칸은 스텝 머리에 1로
  되돌아가므로 스텝 머리(감각 앞)에서만 효과가 있다 — 스텝 안 다른 자리에서 곱하면 그 스텝의 move에 닿는지 순서를 확인한다.
- 설정 칸은 hum_p의 번식 구간 40 ~ 69(human.HU_REPRO0 ~ HU_REPRO_END)에만 둔다. 예:
      HU_GESTATION = HU_REPRO0 + 0                       # 이 파일 위쪽에 칸 번호
      p[HU_GESTATION] = human.years(cfg, 0.75)           # pack(cfg, p) 안에서(config.py의 "인간 재료 — 번식" 묶음에 설정 칸 추가)
      s.hum_p[HU_GESTATION]                              # 커널 안에서 읽기
- 새 상태 필드는 kernels.AGENT_FIELDS 끝 b2 앞(저장이면 HASH_DEFAULTS · _reset_body 초기화).
- 난수는 rng.py에 새 용도를 덧붙인다(번호는 엔진 세션이 준 구간). 꺼진 장치는 난수를 안 뽑는다. 에너지 이동은 장부에 적는다.
"""


def pack(cfg, p) -> None:
    """hum_p의 번식 구간(40 ~ 69)을 채운다. 뼈대는 비어 있다."""
