"""약초(herb_*) 시험: 꺼짐 = 옛과 같음 · 앓을 때 먹으면 앓음이 준다 · 건강할 때 먹으면 해 · 쓴맛은 맛 기억의 음의 칸으로 · 에너지 장부.

    python3 -m pytest -q tests/test_herb.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_human_env import _eat_once, henv  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import human, human_eat, rng  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

HERB = dict(hum_disease=True, herb_enabled=True, herb_effect=0.5, herb_harm=0.1, herb_bitter=0.5, hum_beta=0.0)


def test_defaults_off_and_layout():
    c = Config()
    assert c.herb_enabled is False
    assert rng.S_HERB == 93 and k.KIND_HERB == 8 and k.KIND_HERB in k.ALWAYS_EDIBLE
    assert human.N_HU == 190 and human.HU_HERB_END == 180 and human_eat.N_DN == 14
    for bad in (dict(herb_rate=1.5), dict(herb_effect=-0.1), dict(herb_bitter=2.0), dict(herb_cap=-1), dict(herb_harm=-1.0)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", **bad)


def test_rate_zero_equals_off():
    """켜도 포기가 한 번도 안 나면(herb_rate = 0) 꺼짐과 비트까지 같다(난수 · 상태 · 장부)."""
    a = World(small("stage4", "conflict"))
    b = World(small("stage4", "conflict", herb_enabled=True, herb_rate=0.0))
    a.run(150)
    b.run(150)
    assert np.array_equal(a.s.energy, b.s.energy) and np.array_equal(a.s.x, b.s.x) and np.array_equal(a.s.ledger, b.s.ledger)
    assert int((b.s.f_alive & (b.s.f_kind == k.KIND_HERB)).sum()) == 0


def test_eat_when_ill_shortens_the_illness():
    w = henv("ext", **HERB)
    s = w.s
    s.hm_sick[0] = 0.8
    _eat_once(w, kind=k.KIND_HERB, e=0.0, x=float(s.x[0]), y=float(s.y[0]))
    assert s.ate[0] == 1.0 and s.hm_sick[0] == pytest.approx(0.4, abs=1e-6)
    assert s.hm_dn[human_eat.DN_HERB_ILL] == 1.0 and s.hm_dn[human_eat.DN_HERB_WELL] == 0.0
    assert s.energy[0] == pytest.approx(1.0)                          # 영양 0 · 앓을 때는 해도 없다
    assert s.taste_m[0, 1] < 0.0 or not w.cfg.taste_enabled          # 쓴맛 = 맛 기억의 음의 칸(맛 장치가 켜져 있을 때)


def test_eat_when_healthy_costs_energy_with_ledger():
    w = henv("ext", **HERB)
    s = w.s
    lost0 = float(s.ledger[k.L_LOST])
    _eat_once(w, kind=k.KIND_HERB, e=0.0, x=float(s.x[0]), y=float(s.y[0]))
    assert s.hm_sick[0] == 0.0 and s.hm_dn[human_eat.DN_HERB_WELL] == 1.0
    assert s.energy[0] == pytest.approx(0.9)
    assert float(s.ledger[k.L_LOST]) - lost0 == pytest.approx(0.1)


def test_herb_world_conserves_energy():
    """영양이 있는 약초(herb_energy > 0)도 놓일 때 L_SPAWN에 적혀 장부가 맞는다. 산 포기는 herb_cap을 안 넘는다."""
    w = World(small("stage4", "conflict", herb_enabled=True, herb_rate=1.0, herb_cap=12, herb_energy=0.5))
    w.run(400)
    w.check_sane()
    n = int((w.s.f_alive & (w.s.f_kind == k.KIND_HERB)).sum())
    assert 0 < n <= 12
    assert rel_residual(w) < 1e-9
