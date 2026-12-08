"""약초(herb_enabled): 병에 듣는 풀. 환경 재료만 준다 — "앓으면 약초를 먹어라"를 가르치는 회로 · 보상 · 끌림 장치는 없다.

- 약초는 먹이 칸 하나(KIND_HERB)다. 스텝마다 herb_rate 확률로 세계 아무 데나 한 포기가 나고(산 포기가 herb_cap 미만일 때), 먹히면 사라진다.
  늘 먹을 수 있는 종류(독이 아니고 · 안 썩고 · 들판 알 수에 안 센다). 시야 값은 −0.25라 이미 있는 맛 기억의 음의 칸으로 물든다.
- 먹었을 때의 물리 · 화학은 kernels.eat에 있다: 앓는 중이면 hm_sick × (1 − herb_effect) · 건강하면 에너지 herb_harm를 잃고(L_LOST) ·
  맛 기억의 음의 칸이 −herb_bitter 쪽으로 움직인다. 찾아 먹는지는 배움 · 진화에 맡긴다.
- 영양 herb_energy가 0이면 이 장치가 세계에 넣는 에너지는 없다. 0보다 크면 놓일 때 L_SPAWN에 적힌다(먹으면 먹기 길 그대로 장부에서 개체로 간다).
- 난수는 rng.S_HERB(상태 없는 해시: (스텝, 0 동전 · 1 x · 2 y))만 쓰고, herb_enabled가 꺼지면 이 파일은 불리지 않는다.
"""
from __future__ import annotations

from numba import njit

from .human import HU_HERB_CAP, HU_HERB_ENERGY, HU_HERB_RATE
from .kernels import KIND_HERB, L_SPAWN, P_H, P_W, Q_FIELD_CAP, Q_SEED, _place_food
from .rng import S_HERB, u01


@njit(cache=True)
def herb_pass(t, s, fp, ip):
    """스텝 앞(spawn_food 앞): 산 포기가 herb_cap 미만이면 herb_rate 확률로 새 포기 하나를 놓는다."""
    hp = s.hum_p
    cap = int(hp[HU_HERB_CAP])
    n = 0
    for j in range(s.fx.shape[0]):
        if s.f_alive[j] and s.f_kind[j] == KIND_HERB:
            n += 1
    if n >= cap:
        return
    seed = ip[Q_SEED]
    if u01(seed, S_HERB, t, 0) >= hp[HU_HERB_RATE]:
        return
    e = hp[HU_HERB_ENERGY]
    if _place_food(s, u01(seed, S_HERB, t, 1) * fp[P_W], u01(seed, S_HERB, t, 2) * fp[P_H], e, KIND_HERB, t, ip[Q_FIELD_CAP]):
        s.ledger[L_SPAWN] += e
