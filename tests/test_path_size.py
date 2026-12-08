"""닦인 길 환급의 몸 크기(hum_path_size) 시험.

    python3 -m pytest -q tests/test_path_size.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_THRUST, ACT_TURN, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

AGES = (0, 200, 1000, 3000, 10 ** 6)
HUMAN = dict(niche_enabled=True, human_enabled=True, hum_growth=True)


def _paid_and_back(w, age, thrust, trail):
    """한 마리만 남기고 이동 값(낸 것)과 길 환급(돌려받은 것)을 장부에서 읽는다."""
    s = w.s
    i = int(np.flatnonzero(s.alive)[0])
    s.alive[:] = False
    s.alive[i] = True
    s.age[i] = age
    s.act[i] = 0.0
    s.act[i, ACT_THRUST], s.act[i, ACT_TURN] = thrust, 0.0
    s.trail[:] = trail * w.cfg.trail_sat
    s.a_held[i], s.a_held2[i], s.hm_hold[i] = -1, -1, 0
    before = float(s.ledger[k.L_MOVE])
    k.move(s, w.fp, w.ip, 1.0)
    paid = float(s.ledger[k.L_MOVE]) - before
    st.after_move(s, w.fs, w.isp, 1.0)
    return paid, before + paid - float(s.ledger[k.L_MOVE])


def test_default_off_and_needs_growth():
    c = Config()
    assert not c.hum_path_size
    with pytest.raises(ValueError):
        Config.from_dict({**c.to_dict(), "hum_path_size": True})


@pytest.mark.parametrize("thrust", [1.0, 0.3, -1.0])
@pytest.mark.parametrize("trail", [0.4, 1.0, 3.0])
def test_refund_never_exceeds_the_move_cost_when_on(thrust, trail):
    w = World(small("stage4", **HUMAN, hum_path_size=True))
    for age in AGES:
        paid, back = _paid_and_back(w, age, thrust, trail)
        assert 0.0 < back <= paid, (age, paid, back)


def test_off_gives_the_newborn_more_than_it_paid_and_adults_are_unchanged():
    off, on = World(small("stage4", **HUMAN)), World(small("stage4", **HUMAN, hum_path_size=True))
    paid, back = _paid_and_back(off, 0, 1.0, 1.0)
    assert back > paid                                    # 옛 꼴: 갓난이는 걸을수록 번다
    a, b = _paid_and_back(off, 10 ** 6, 1.0, 1.0), _paid_and_back(on, 10 ** 6, 1.0, 1.0)
    assert a == pytest.approx(b, rel=1e-9)


def test_world_run_keeps_ledger_closed():
    w = World(small("stage4", **HUMAN, hum_path_size=True))
    w.run(300)
    assert rel_residual(w) < 1e-9
