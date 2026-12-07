"""잠 잇기(sleep_one): 몸의 잠 표지가 뇌 2.0 잠 스위치를 따른다. 꺼져 있으면 옛 두 겹 그대로(해시는 판 밖에서 맞춘다)."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul.world import World  # noqa: E402


def mk(**kw):
    return World(small("stage4", "conflict", "brain2_replay", **kw))


def cols(w):
    k = int(w.s.b2_l[b2.K_SLEEP])
    return k + b2.SL_S, k + b2.SL_ASLEEP


def test_needs_brain_sleep():
    assert not small("stage4", "conflict", "brain2_replay").sleep_one
    with pytest.raises(ValueError, match="sleep_one"):
        small("stage4", "conflict", "brain2_hipp", brain2_sleep=False, sleep_one=True)


def test_body_follows_brain_and_ledger():
    w = mk(sleep_one=True)
    _, ia = cols(w)
    for _ in range(120):
        w.step()
        a = w.s.alive
        assert np.array_equal(w.s.asleep[a] > 0, w.s.b2[a, ia] > 0.5)
    assert rel_residual(w) < 1e-3


def test_brain_wake_wakes_body_with_fatigue_left():
    w = mk(sleep_one=True)
    w.run(5)
    s, (iS, ia) = w.s, cols(w)
    a = s.alive.copy()
    s.asleep[a], s.fatigue[a] = 1.0, 1.0          # 몸은 자고 지쳤는데
    s.b2[a, ia], s.b2[a, iS] = 0.0, 0.0           # 뇌는 깨어 있고 졸림 압력이 없다
    ids = s.ids.copy()
    w.step()
    m = a & s.alive & (s.ids == ids) & (s.b2[:, ia] <= 0.5)
    assert m.sum() > 0
    assert np.all(s.asleep[m] == 0.0)             # 몸도 깬다
    assert np.all(s.fatigue[m] > 0.9)             # 피로는 남는다


def test_rested_body_stays_asleep_while_brain_sleeps():
    w = mk(sleep_one=True)
    w.run(5)
    s, (iS, ia) = w.s, cols(w)
    a = s.alive.copy()
    s.asleep[a], s.fatigue[a] = 1.0, 0.0          # 옛 꼴이면 이 스텝에 몸만 깬다
    s.b2[a, ia], s.b2[a, iS] = 1.0, 1.0
    ids = s.ids.copy()
    w.step()
    m = a & s.alive & (s.ids == ids) & (s.b2[:, ia] > 0.5)
    assert m.sum() > 0
    assert np.all(s.asleep[m] > 0.0)
