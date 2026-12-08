"""평생 배움 끔 개체는 맛 기억(자기 끼니 · 남 보고 배운 것)을 뇌 입력으로 못 읽는다."""
import numpy as np

from kkumteul import kernels as k
from kkumteul.config import TASTE_VAL, Config
from kkumteul.world import World


def test_learn_off_blocks_taste_block_only_for_marked():
    cfg = Config.from_dict({}).with_overrides(["preset=ext", "food_kinds_enabled=true", "taste_enabled=true"])
    w = World(cfg)
    s = w.s
    w.run(3)
    a = np.flatnonzero(s.alive)
    off, on = int(a[0]), int(a[1])
    s.taste_m[a] = (0.5, -0.5)
    t0 = int(w.ip[k.Q_TASTE_IN0])
    assert t0 >= 0
    s.learn_off[off] = 1
    k.sense(w.step_no, s, w.fp, w.ip)
    assert s.obs[off, t0 + TASTE_VAL] == 0.0 and s.obs[off, t0 + TASTE_VAL + 1] == 0.0
    assert not np.any(s.obs[off, t0:t0 + TASTE_VAL + 2])
    assert s.obs[on, t0 + TASTE_VAL] == np.float32(0.5) and s.obs[on, t0 + TASTE_VAL + 1] == np.float32(-0.5)
