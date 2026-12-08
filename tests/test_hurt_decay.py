"""brain2_hurt_decay — 충동이 읽는 독 아픔이 천천히 가라앉는 스위치.

    python3 -m pytest -q tests/test_hurt_decay.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_brain2_world import _newborn_row, b2_cfg  # noqa: E402
from test_stages import rel_residual  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul.world import World  # noqa: E402

POISON = {"food_kinds_enabled": True, "poison": 0.3}


def _trace(w: World, n: int) -> list:
    """산 개체 하나에게 독을 한 번 주고 스텝 끝 갈고리만 n번 부른다 → hurt_last의 값들."""
    s = w.s
    col = int(s.b2_l[b2.K_HURT_LAST])
    i = int(np.flatnonzero(s.alive & (s.birth_step != w.step_no))[0])
    s.b2[i, col] = 0.0
    out = []
    for t in range(n):
        s.hurt[i] = 1.0 if t == 0 else 0.0
        b2.brain2_inherit(w.step_no, s, w.fp, w.ip)
        out.append(float(s.b2[i, col]))
    return out


def test_off_is_one_step():
    w = World(b2_cfg())
    w.run(20)
    assert _trace(w, 3) == [1.0, 0.0, 0.0]


def test_on_fades():
    w = World(b2_cfg(brain2_hurt_decay=0.1))
    w.run(20)
    assert _trace(w, 4) == pytest.approx([1.0, 0.9, 0.81, 0.729], rel=1e-6)
    assert _trace(w, 200)[-1] == 0.0                      # 아주 작아지면 0으로 끊는다


def test_newborn_does_not_inherit_pain():
    w = World(b2_cfg(brain2_hurt_decay=0.1))
    w.run(120)
    s = w.s
    idx = np.flatnonzero(s.alive)
    parent, j = int(idx[0]), int(idx[1])
    s.b2[j] = 123.0
    _newborn_row(w, j, parent)
    b2.brain2_inherit(w.step_no, s, w.fp, w.ip)
    assert s.b2[j, int(s.b2_l[b2.K_HURT_LAST])] == 0.0


def test_decay_one_equals_off_and_ledger():
    """1은 옛과 같은 세계다. 0.1은 다른 세계이고 에너지 장부는 맞는다."""
    a, one, on = (World(b2_cfg(**POISON, **kw)) for kw in ({}, {"brain2_hurt_decay": 1.0}, {"brain2_hurt_decay": 0.1}))
    for w in (a, one, on):
        w.run(300)
        w.check_sane()
        assert rel_residual(w) < 1e-9
    assert a.state_hash() == one.state_hash()
    assert a.state_hash() != on.state_hash()


def test_range_checked():
    for bad in (-0.1, 1.5):
        with pytest.raises(ValueError):
            b2_cfg(brain2_hurt_decay=bad)
