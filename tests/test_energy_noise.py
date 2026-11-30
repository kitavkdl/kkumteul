"""제 에너지 감각 칸의 잡음(energy_sense_noise) 시험 — 기본은 꺼짐(옛 동작), 켜면 그 칸만 흔든다.

    python3 -m pytest -q tests/test_energy_noise.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.rng import S_ENERGY_NOISE, S_NORM_BLIND  # noqa: E402
from kkumteul.world import World  # noqa: E402


def _after_one_step(**kw) -> World:
    w = World(small("stage4", **kw))
    w.step()                       # 첫 스텝의 감각이 s.obs에 남는다(다음 감각 때까지)
    return w


def test_the_option_is_off_by_default_and_refuses_a_negative_value():
    assert Config().energy_sense_noise == 0.0
    assert small("stage4", energy_sense_noise=0.0).energy_sense_noise == 0.0
    with pytest.raises(ValueError):
        small("stage4", energy_sense_noise=-0.1)


def test_the_noise_stream_is_appended_after_the_old_ones_and_the_param_slot_is_last():
    assert S_ENERGY_NOISE == S_NORM_BLIND + 1 == 40
    assert k.P_E_NOISE == 76 and k.N_FP >= 77      # 출생 흩뿌리기가 77을 덧붙임
    assert k.pack_params(small("stage4", energy_sense_noise=0.7))[0][k.P_E_NOISE] == 0.7
    assert k.pack_params(small("stage4"))[0][k.P_E_NOISE] == 0.0


def test_noise_moves_only_the_energy_cell_of_the_first_sense():
    a, b = _after_one_step(), _after_one_step(energy_sense_noise=1.0)
    alive = a.s.alive & b.s.alive
    col = 2 * a.cfg.vision_sectors            # 몸 감각 블록의 첫 칸 = 제 에너지
    oa, ob = a.s.obs[alive], b.s.obs[alive]
    rest = [c for c in range(oa.shape[1]) if c != col]
    assert np.array_equal(oa[:, rest], ob[:, rest])
    d = (ob[:, col] - oa[:, col]).astype(np.float64)
    assert alive.sum() > 100 and (d != 0.0).all()
    assert abs(d.mean()) < 0.3 and 0.8 < d.std() < 1.2      # 표준편차 1.0의 잡음을 그대로 더한다(자르지 않는다)
    assert (oa[:, col] >= 0.0).all() and (ob[:, col] < 0.0).any()


def test_noise_scales_with_the_setting():
    a, b, c = _after_one_step(), _after_one_step(energy_sense_noise=1.0), _after_one_step(energy_sense_noise=0.25)
    alive = a.s.alive & b.s.alive & c.s.alive
    col = 2 * a.cfg.vision_sectors
    d1 = b.s.obs[alive, col] - a.s.obs[alive, col]
    d4 = c.s.obs[alive, col] - a.s.obs[alive, col]
    assert d4 == pytest.approx(0.25 * d1, abs=1e-5)


def test_noisy_world_lives_closes_the_ledger_and_repeats():
    a = World(small("stage4", energy_sense_noise=1.0))
    a.run(1200)
    a.check_sane()
    assert a.summary()["pop"] > 20 and rel_residual(a) < 1e-9
    b = World(small("stage4", energy_sense_noise=1.0))
    b.run(1200)
    assert a.state_hash() == b.state_hash()
    off = World(small("stage4"))
    off.run(1200)
    assert off.state_hash() != a.state_hash()


def test_zero_noise_is_the_old_world_step_for_step():
    a, b = World(small("stage4")), World(small("stage4", energy_sense_noise=0.0))
    a.run(300)
    b.run(300)
    assert a.state_hash() == b.state_hash()
