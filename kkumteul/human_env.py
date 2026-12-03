"""인간 재료 — 환경(hum-env가 채운다). 낮밤(빛) · 기온 · 질병과 전염 · 영양소.

뼈대(hum-base)는 빈 몸통만 둔다. 이 파일만 고치면 된다.

- 환경 신호 s.hm_env(float64[8] · 저장 안 함 · 스텝 머리에 human.reset_mults가 기본값으로 되돌린 뒤 이 step이 다시 센다):
  [0] human.HE_LIGHT 빛 0 ~ 1(기본 1) · [1] human.HE_TEMP 기온(기본 0 = 열중립) · [2 ~ 7] 예비. 호르몬 · 몸 · 감각이 읽는다.
- 이 파일이 쓰는 저장 칸(뼈대가 선언 · float32 · 기본 0): s.hm_sick(앓음 0 ~ 1).
- 곱 칸 s.hm_met(떨림 · 열 대사) · s.hm_spd · s.hm_frc(앓는 동안 힘 ↓) · s.hm_brn에는 *= 로만 곱한다(float64 · 저장 안 함 · 스텝 머리에 1).
- 설정 칸은 hum_p의 환경 구간 100 ~ 139(human.HU_ENV0 ~ HU_ENV_END)에만 둔다. 예:
      HU_LIGHT_PERIOD = HU_ENV0 + 0                      # 이 파일 위쪽에 칸 번호
      p[HU_LIGHT_PERIOD] = cfg.brain2_sleep_period       # pack(cfg, p) 안에서(config.py의 "인간 재료 — 환경" 묶음에 새 설정 칸 추가)
      hu[HU_LIGHT_PERIOD]                                # step(…, hu, …) 안에서 읽기
- 생애 눈금: 1년 = max_age ÷ 85 스텝(human.years(cfg, y)). 하루 눈금은 brain2_sleep_period.
- 새 상태 필드는 kernels.AGENT_FIELDS 끝 b2 앞(저장이면 HASH_DEFAULTS · _reset_body 초기화). 병렬 커널은 배열을 직접 받는다.
- 난수는 rng.py에 용도 번호 75 ~ 84를 덧붙여 쓴다(병원체는 예약된 S_PATHOGEN = 28 · S_RESERVOIR = 29도 쓴다). 꺼진 장치는 난수를 안 뽑는다.
"""


def pack(cfg, p) -> None:
    """hum_p의 환경 구간(100 ~ 139)을 채운다. 뼈대는 비어 있다."""


def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(감각 앞) 환경 단계 — 셋 가운데 가장 먼저 불린다. 뼈대는 아무것도 안 한다(hm_env는 기본값 그대로)."""
