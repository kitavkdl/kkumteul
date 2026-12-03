"""굶어도 죽지 않는 몸(starve_off) 시험 — 기본은 꺼짐(옛 동작·옛 해시), 켜면 에너지가 0 아래로 가도 죽지 않고 늙어서만 죽는다.

    python3 -m pytest -q tests/test_starve_off.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import PINNED_HASH_300, rel_residual, small  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

# 먹이가 거의 안 들어오는 작은 세계: 꺼 두면 수백 스텝 안에 굶어 죽는다
POOR = dict(food_inflow=0.0, food_cap=20, init_agents=60, e_start=0.5)


def _run(steps, **kw):
    w = World(small(**{**POOR, **kw}))
    w.run(steps)
    return w


def test_default_is_off():
    assert Config().starve_off is False


def test_on_nobody_starves_and_energy_stays_nonnegative():
    w = _run(500, starve_off=True)
    w.check_sane()
    sm = w.summary()
    assert sm["deaths_starve"] == 0 and int(w.s.counters[k.C_DEATH_KILLED]) == 0
    assert sm["pop"] > 0
    assert (w.s.energy[w.s.alive] >= 0.0).all()
    assert (w.s.energy[w.s.alive] == 0.0).any()      # 실제로 바닥까지 간 개체가 있다


def test_off_same_world_starves():
    w = _run(500)
    assert w.summary()["deaths_starve"] > 0


def test_on_still_dies_of_old_age():
    w = _run(600, starve_off=True, max_age=300)
    sm = w.summary()
    assert sm["deaths_starve"] == 0
    assert sm["deaths_age"] > 0
    assert int(w.s.age[w.s.alive].max(initial=0)) <= 300


def test_on_ledger_closes():
    w = _run(500, starve_off=True)
    assert w.energy_balance()["inject"] > 0.0
    assert rel_residual(w) < 1e-9
    # 먹이가 있는 보통 세계에서도 장부가 맞는다
    w2 = World(small(starve_off=True))
    w2.run(800)
    assert rel_residual(w2) < 1e-9


def test_off_equals_explicit_false_and_keeps_pinned_hash():
    a = World(small())
    a.run(300)
    b = World(small(starve_off=False))
    b.run(300)
    assert a.state_hash() == b.state_hash() == PINNED_HASH_300[()]


def test_old_config_json_opens():
    d = Config().to_dict()
    del d["starve_off"]
    assert Config.from_dict(d).starve_off is False
