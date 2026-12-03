"""인간 재료 — 몸(hum-body가 채운다). 자람(몸 크기) · 사춘기 · 폐경 · 노화 · 근육량 · 부상 · 근친의 값 중 몸 쪽.

뼈대(hum-base)는 빈 몸통만 둔다. 이 파일만 고치면 된다(kernels.py · stages.py의 뜨거운 자리는 곱 칸 넷 hm_met · hm_spd · hm_frc · hm_brn만 읽는다).

- 곱 칸에 *= 로 제 몫을 넣는다: s.hm_met(기초 대사 곱) · s.hm_spd(속도 상한 곱) · s.hm_frc(추력 · 치기 피해 곱) · s.hm_brn(뇌 값 곱 — 옛 뇌 · 가소성 · 뇌 2.0 값 전부). float64 · 개체마다 · 저장 안 함 ·
  human.reset_mults가 스텝 머리에서 1로 되돌린 뒤 이 파일이 불린다. 죽은 칸(~s.alive)은 안 만져도 된다(move · attack이 안 읽는다).
- 이 파일이 읽고 쓰는 저장 칸(뼈대가 선언): s.hm_musc(근육량 · 0 = 아직 안 정함) · s.hm_wound(상처 0 ~ 1). 읽기만: s.hm_T(테스토스테론).
- 새 상태 필드가 더 필요하면 kernels.AGENT_FIELDS 끝 b2 앞에 덧붙이고(저장이면 HASH_DEFAULTS에 기본값, 저장 안 하는데 기본값이 0이 아니면
  UNSAVED_DEFAULTS), _reset_body에서 초기화한다.
- 설정 칸은 hum_p의 몸 구간 10 ~ 39(human.HU_BODY0 ~ HU_BODY_END)에만 둔다. 아래 pack이 채운다. 예:
      HU_MUSC_COST = HU_BODY0 + 0                       # 이 파일 위쪽에 칸 번호
      p[HU_MUSC_COST] = cfg.hum_musc_cost               # pack(cfg, p) 안에서(config.py의 "인간 재료 — 몸" 묶음에 hum_musc_cost 추가)
      s.hum_p[HU_MUSC_COST]                             # 커널 안에서 읽기(hu = s.hum_p를 step에 넘겨받는다)
- 병렬(prange) 커널을 쓰면 상태 묶음 s를 거쳐 배열에 쓰지 않는다 — 배열을 직접 받는다(kernels.py 머리말의 규칙).
- 난수는 rng.py에 용도 번호 62 ~ 69를 덧붙여 쓴다. 꺼진 장치는 난수를 한 번도 뽑지 않는다. 에너지를 빼면 장부(ledger)에 같이 적는다.
"""


def pack(cfg, p) -> None:
    """hum_p의 몸 구간(10 ~ 39)을 채운다. 뼈대는 비어 있다."""


def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(감각 앞) 몸 단계. t = 스텝 번호, s = 상태 묶음, hu = s.hum_p(설정 묶음), fp · ip = 기본 설정 묶음(kernels.P_* · Q_*).
    뼈대는 아무것도 안 한다."""
