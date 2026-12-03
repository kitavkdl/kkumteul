"""인간 재료 — 호르몬(hum-horm이 채운다). 테스토스테론 · 돌봄 호르몬(옥시토신 · 프로락틴) · 스트레스 · 울음 · 친족 단서.

뼈대(hum-base)는 빈 몸통만 둔다. 이 파일만 고치면 된다. 호르몬은 뇌 신호까지만 준다 — 그 뒤 행동은 그들 뇌가 정한다.

- 이 파일이 쓰는 저장 칸(뼈대가 선언 · float32 · 기본 0): s.hm_T(테스토스테론 0 ~ 1) · s.hm_prl(프로락틴 0 ~ 1).
  읽기만: s.hm_win(직전 스텝의 이김 + / 짐 −) · s.hm_inf(직전 스텝에 아기와 닿은 정도) · s.hm_suck · s.hm_birth(번식 쪽이 쓴다) · s.hm_sick(환경이 쓴다).
- 곱 칸 s.hm_met · s.hm_spd · s.hm_frc · s.hm_brn(float64 · 저장 안 함 · 스텝 머리에 1)을 건드릴 필요가 생기면 *= 로만 곱한다(순서와 상관없게).
- 환경 신호 s.hm_env(float64[8] · 저장 안 함): [0] 빛 · [1] 기온 — human_env.step이 먼저 채운다(읽기만).
- 설정 칸은 hum_p의 호르몬 구간 70 ~ 99(human.HU_HORM0 ~ HU_HORM_END)에만 둔다. 예:
      HU_T_RISE = HU_HORM0 + 0                           # 이 파일 위쪽에 칸 번호
      p[HU_T_RISE] = cfg.hum_t_rise                      # pack(cfg, p) 안에서(config.py의 "인간 재료 — 호르몬" 묶음에 hum_t_rise 추가)
      hu[HU_T_RISE]                                      # step(…, hu, …) 안에서 읽기
- 새 상태 필드는 kernels.AGENT_FIELDS 끝 b2 앞(저장이면 HASH_DEFAULTS · _reset_body 초기화). 병렬 커널은 배열을 직접 받는다.
- 난수는 rng.py에 용도 번호 70 ~ 74를 덧붙여 쓴다. 꺼진 장치는 난수를 안 뽑는다.
"""


def pack(cfg, p) -> None:
    """hum_p의 호르몬 구간(70 ~ 99)을 채운다. 뼈대는 비어 있다."""


def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(감각 앞) 호르몬 단계. 순서: human_env.step → human_horm.step → human_body.step. 뼈대는 아무것도 안 한다."""
