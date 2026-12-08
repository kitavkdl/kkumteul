"""평생 배움 끔 개체는 맛 기억(자기 끼니 · 남 보고 배운 것)을 뇌 입력으로 못 읽는다."""
import numpy as np

from kkumteul import kernels as k
from kkumteul.config import TASTE_VAL, Config
from kkumteul.world import World


def test_learn_off_blocks_taste_block_only_for_marked():
    cfg = Config.from_dict({}).with_overrides(["preset=taste", "food_kinds_enabled=true", "taste_enabled=true"])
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


def _meal(field_only, kind):
    """kind 먹이 하나를 개체의 발밑에 놓고 먹게 해, 맛 기억이 움직였는지 본다."""
    cfg = Config.from_dict({}).with_overrides(["preset=taste", "food_kinds_enabled=true", "taste_enabled=true",
                                               "soc_taste_enabled=true", f"taste_field_only={'true' if field_only else 'false'}"])
    w = World(cfg)
    s = w.s
    i = int(np.flatnonzero(s.alive)[0])
    s.alive[:] = False
    s.alive[i] = True
    s.energy[i] = 1.0
    s.taste_m[i] = 0.0
    s.f_alive[:] = False
    j = 0
    s.f_alive[j], s.f_kind[j], s.f_holder[j], s.f_energy[j] = True, kind, -1, 1.0
    s.fx[j], s.fy[j] = s.x[i], s.y[i]
    gw, gh, inv = int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), w.fp[k.P_INV_CELL]
    k.build_grid(s.x, s.y, s.alive, inv, gw, gh, s.a_start, s.a_items, s.cursor)
    k.build_grid(s.fx, s.fy, s.f_alive, inv, gw, gh, s.f_start, s.f_items, s.cursor)
    k.eat(w.step_no, s, w.fp, w.ip)
    assert not s.f_alive[j], "먹지 못했다"
    return np.any(s.taste_m[i] != 0.0), s.meal_o[i] != 0.0


def test_field_only_keeps_corpse_out_of_taste_memory():
    assert _meal(False, k.KIND_CORPSE) == (True, True)      # 옛 동작: 사체도 A 칸에 적힌다
    assert _meal(True, k.KIND_CORPSE) == (False, False)
    assert _meal(True, k.KIND_A) == (True, True)
    assert _meal(True, k.KIND_B) == (True, True)
