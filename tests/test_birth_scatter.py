"""출생 흩뿌리기(birth_scatter) 시험 — 기본은 꺼짐(옛 동작), 켜면 새끼가 부모에게서 먼 자리에 태어난다.

    python3 -m pytest -q tests/test_birth_scatter.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def _litter(n: int = 300, parent: int = 0, step: int = 1, **kw):
    """살아 있는 parent번째 개체가 새끼 n마리를 낳게 한다(커널의 _child를 바로 부른다). (세계, 부모 칸, 새끼 칸들)."""
    cfg = small("stage3", max_agents=n + 160, **kw)
    w = World(cfg)
    s = w.s
    i = int(np.flatnonzero(s.alive)[parent])
    free = np.flatnonzero(~s.alive)[:n]
    assert len(free) == n
    for j in free:
        k._child(s, i, int(j), step, w.fp, w.ip, 1.0, k.BIRTH_INJECT, 0)   # 기록 칸은 0번을 덮어쓴다(자리만 본다)
    return w, i, free


def _tdist(cfg, x0, y0, x, y) -> np.ndarray:
    dx = np.abs(x - x0)
    dy = np.abs(y - y0)
    return np.hypot(np.minimum(dx, cfg.world_w - dx), np.minimum(dy, cfg.world_h - dy))


def _centers(w, step: int = 1) -> np.ndarray:
    c = w.cfg
    return np.array([k.patch_center(c.seed, q, step, c.n_patches, c.patch_life, c.world_w, c.world_h)
                     for q in range(c.n_patches)])


def _landing_patch(w, free) -> np.ndarray:
    """새끼마다 가장 가까운 먹이 자리 번호와 그 거리."""
    cs = _centers(w)
    d = np.stack([_tdist(w.cfg, cx, cy, w.s.x[free], w.s.y[free]) for cx, cy in cs])
    return d.argmin(0), d.min(0)


def _birth_dists(scatter: float, n: int = 300) -> np.ndarray:
    """부모 하나가 새끼 n마리를 낳게 하고 부모와의 거리를 돌려준다."""
    w, i, free = _litter(n, birth_scatter=scatter)
    s, cfg = w.s, w.cfg
    dx = np.abs(s.x[free] - s.x[i])
    dy = np.abs(s.y[free] - s.y[i])
    dx = np.minimum(dx, cfg.world_w - dx)
    dy = np.minimum(dy, cfg.world_h - dy)
    return np.hypot(dx, dy)


def test_the_option_is_off_by_default_the_slot_is_appended_and_a_negative_value_is_refused():
    assert Config().birth_scatter == 0.0
    assert k.P_BIRTH_SCATTER == 77 and k.P_BIRTH_BUD == 78 and k.N_FP >= 79      # 흩는 몫이 79를 덧붙임
    assert k.pack_params(small("stage3", birth_scatter=40.0))[0][k.P_BIRTH_SCATTER] == 40.0
    with pytest.raises(ValueError):
        small("stage3", birth_scatter=-1.0)


def test_off_the_child_is_born_two_radii_away_and_zero_is_the_old_world():
    d = _birth_dists(0.0)
    assert np.allclose(d, 2.0 * Config().agent_radius)
    a, b = World(small("stage3")), World(small("stage3", birth_scatter=0.0))
    a.run(600)
    b.run(600)
    assert a.state_hash() == b.state_hash()


def test_a_middle_radius_spreads_births_inside_that_radius():
    d = _birth_dists(40.0)
    r0 = 2.0 * Config().agent_radius
    assert d.min() >= r0 - 1e-9 and d.max() <= r0 + 40.0 + 1e-9
    assert d.mean() > 20.0                      # 원 안에 고르면 평균은 반지름의 2/3쯤


def test_a_radius_of_half_the_world_or_more_means_anywhere():
    d = _birth_dists(128.0)                     # small 세계의 짧은 변 256의 절반
    assert d.max() > 128.0                      # 원이 아니라 세계 전체에 고르게
    assert 80.0 < d.mean() < 115.0              # 256 토러스의 고른 두 점 사이 평균 거리 ≈ 98


def test_a_scattered_world_lives_conserves_energy_and_differs_from_the_old_one():
    a = World(small("stage3", "conflict", birth_scatter=40.0))
    a.run(1500)
    a.check_sane()
    assert a.summary()["births"] > 0
    assert rel_residual(a) < 1e-9
    b = World(small("stage3", "conflict"))
    b.run(1500)
    assert a.state_hash() != b.state_hash()


# ---- 먹이 자리로 태어나기(birth_patch)와 무리째 퍼지기(birth_bud_steps) ----
def test_patch_birth_options_are_checked():
    assert Config().birth_patch is False and Config().birth_bud_steps == 0
    fp = k.pack_params(small("stage3"))[0]
    assert fp[k.P_BIRTH_BUD] == -1.0
    assert k.pack_params(small("stage3", birth_patch=True))[0][k.P_BIRTH_BUD] == 0.0
    assert k.pack_params(small("stage3", birth_patch=True, birth_bud_steps=1500))[0][k.P_BIRTH_BUD] == 1500.0
    for bad in (dict(birth_bud_steps=10), dict(birth_patch=True, birth_bud_steps=-1),
                dict(birth_patch=True, birth_scatter=5.0), dict(birth_patch=True, n_patches=0)):
        with pytest.raises(ValueError):
            small("stage3", **bad)


def test_solo_patch_births_land_inside_patches_and_spread_over_all_of_them():
    w, i, free = _litter(birth_patch=True)
    which, d = _landing_patch(w, free)
    assert d.max() <= w.cfg.patch_sigma + 1e-9
    assert len(set(which.tolist())) == w.cfg.n_patches        # 새끼마다 따로 뽑으니 자리 넷에 다 간다


def test_budding_sends_one_patch_and_window_to_one_patch_and_another_window_elsewhere():
    w, i, free = _litter(birth_patch=True, birth_bud_steps=1500)
    cs = _centers(w)
    d = np.stack([_tdist(w.cfg, cx, cy, w.s.x[free], w.s.y[free]) for cx, cy in cs])
    assert (d.min(0) <= w.cfg.patch_sigma + 1e-9).all()
    # 모두 같은 자리의 퍼짐 안에 있다(자리들이 겹쳐 있어도 통하게 "한 자리가 모두를 덮는다"로 본다)
    assert (d <= w.cfg.patch_sigma + 1e-9).all(axis=1).any()
    # 창이 바뀌면 다른 자리로도 간다: 창 스무 개의 목적지가 하나로 몰리지 않는다
    seen = set()
    for win in range(20):
        w2, i2, free2 = _litter(8, step=1 + 1500 * win, birth_patch=True, birth_bud_steps=1500)
        cs2 = _centers(w2, 1 + 1500 * win)
        d2 = np.stack([_tdist(w2.cfg, cx, cy, w2.s.x[free2], w2.s.y[free2]) for cx, cy in cs2])
        seen.add(int(np.flatnonzero((d2 <= w2.cfg.patch_sigma + 1e-9).all(axis=1))[0]))
    assert len(seen) >= 2


@pytest.mark.parametrize("bud", [0, 300])
def test_a_patch_birth_world_lives_and_conserves_energy(bud):
    a = World(small("stage3", "conflict", birth_patch=True, birth_bud_steps=bud))
    a.run(1500)
    a.check_sane()
    assert a.summary()["births"] > 0
    assert rel_residual(a) < 1e-9


# ---- 흩는 몫(birth_patch_p): 새끼마다 확률 p로만 먹이 자리로 간다 ----
def test_patch_share_is_one_by_default_appended_and_checked():
    assert Config().birth_patch_p == 1.0
    assert k.P_BIRTH_P == 79 and k.N_FP > 79
    assert k.pack_params(small("stage3", birth_patch=True, birth_patch_p=0.2))[0][k.P_BIRTH_P] == 0.2
    for bad in (dict(birth_patch_p=0.5), dict(birth_patch=True, birth_patch_p=-0.1), dict(birth_patch=True, birth_patch_p=1.5)):
        with pytest.raises(ValueError):
            small("stage3", **bad)


@pytest.mark.parametrize("p", [0.0, 0.3, 1.0])
def test_a_share_p_of_the_litter_goes_to_patches_and_the_rest_stays_by_the_parent(p):
    w, i, free = _litter(600, birth_patch=True, birth_patch_p=p)
    s, cfg = w.s, w.cfg
    near = np.isclose(_tdist(cfg, s.x[i], s.y[i], s.x[free], s.y[free]), 2.0 * cfg.agent_radius)
    assert abs((~near).mean() - p) < 0.07
    if p == 1.0:                                 # 1이면 옛 하나씩 판과 자리가 똑같다
        w0, i0, free0 = _litter(600, birth_patch=True)
        assert np.array_equal(w0.s.x[free0], s.x[free]) and np.array_equal(w0.s.y[free0], s.y[free])


def test_a_mixed_birth_world_lives_and_conserves_energy():
    a = World(small("stage3", "conflict", birth_patch=True, birth_patch_p=0.3))
    a.run(1500)
    a.check_sane()
    assert a.summary()["births"] > 0
    assert rel_residual(a) < 1e-9
