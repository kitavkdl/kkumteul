"""떨어진 여러 지역(bush_regions) 시험: 꺼짐 = 옛 세계(해시까지), 덤불 · 흩어진 먹이가 지역 안에만, 켜는 순간 한 번 옮김(덤불 곁 개체를
덤불과 같이 · 에너지 그대로 · 다시 열어도 또 안 옮김), 장부가 닫힘, 저장 · 이어 읽기, 켠 채 bush_n 늘리기, 지역별 머릿수 · 이주 계수.

    python3 -m pytest -q tests/test_bush_regions.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import bush as bl  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

R = 12.0


def small(**kw) -> Config:
    base = dict(world_w=128.0, world_h=128.0, max_agents=300, init_agents=80, food_cap=300, food_inflow=1.5,
                n_patches=3, min_agents=20, stats_every=100, frame_every=50, clip_every=300, clip_len=20,
                ckpt_every=400, keyframe_every=200, event_segment_steps=700)
    return Config.from_dict({**Config().to_dict(), **base, **kw})


def reg(**kw) -> Config:
    return small(**{**dict(seed=5, bush_enabled=True, bush_n=8, bush_regrow=0.05, bush_regions=4, bush_region_r=R), **kw})


def bushes(w: World) -> np.ndarray:
    j = np.flatnonzero(w.s.f_alive & (w.s.f_kind == k.KIND_BUSH))
    return j[np.argsort(w.s.f_owner[j])]


def wd(d, size):
    return (d + 0.5 * size) % size - 0.5 * size


def dist_to_center(cfg, x, y):
    c = bl.region_centers(cfg)
    dx = wd(x[:, None] - c[None, :, 0], cfg.world_w)
    dy = wd(y[:, None] - c[None, :, 1], cfg.world_h)
    return np.sqrt(dx * dx + dy * dy).min(axis=1)


def rel_residual(w: World) -> float:
    b = w.energy_balance()
    return abs(b["residual"]) / (b["spawn"] + b["inject"])


# 옛 코드(5b2b115)에서 같은 세계를 200스텝 돌린 해시 — 지역 장치를 넣은 뒤에도 꺼진 세계는 비트까지 같아야 한다
OLD = {
    "off": "3a4ec897aad0148d9e9f1a5d0737875e98a3f7859ab6131af8e3b981431d93ca",
    "bush": "ea415609c06a5b3e20f51395306707ee5b70068717a8f0ac0df2a5e6891ed771",
    "single": "402a8ed650eed552a158fbcc330998f5302fe8ffcdad4c71e382a69af260bf2e",
}


@pytest.mark.parametrize("name,kw", [("off", dict(seed=5)),
                                     ("bush", dict(seed=5, bush_enabled=True, bush_n=8, bush_regrow=0.05)),
                                     ("single", dict(seed=5, bush_enabled=True, bush_n=8, bush_regrow=0.05, bush_single=True))])
def test_default_is_bit_identical_to_old_code(name, kw):
    w = World(small(**kw))
    w.run(200)
    assert w.state_hash() == OLD[name]


def test_bushes_and_scattered_food_stay_inside_regions():
    w = World(reg())
    w.run(150)
    s = w.s
    j = bushes(w)
    assert len(j) == 8
    xs, ys = bl.bush_xy(w.cfg)
    assert np.array_equal(s.fx[j], xs) and np.array_equal(s.fy[j], ys)
    assert (dist_to_center(w.cfg, xs, ys) <= R + 1e-9).all()
    # 덤불 k는 지역 k % 4
    assert np.array_equal(bl.region_of(w.cfg, xs, ys), np.arange(8) % 4)
    # 흩어진 보통 먹이(스텝 안에 난 것)도 모두 지역 안
    m = s.f_alive & (s.f_kind == k.KIND_A) & (s.f_born >= 1)
    assert m.sum() > 20
    assert (dist_to_center(w.cfg, s.fx[m], s.fy[m]) <= R + 1e-9).all()
    # bush_region_food를 끄면 지역 밖에도 난다
    v = World(reg(bush_region_food=False))
    v.run(150)
    m = v.s.f_alive & (v.s.f_kind == k.KIND_A) & (v.s.f_born >= 1)
    assert (dist_to_center(v.cfg, v.s.fx[m], v.s.fy[m]) > R + 1e-9).any()


@pytest.mark.parametrize("single", [False, True])
def test_ledger_closes_over_thousands_of_steps(single):
    w = World(reg(bush_single=single, init_agents=60))
    w.run(3000)
    assert rel_residual(w) < 1e-9
    st = w.summary()
    assert sum(st[f"reg{r}_n"] for r in range(4)) == st["pop"]
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-6)


def test_switch_on_moves_bushes_and_families_once():
    old = World(small(seed=5, bush_enabled=True, bush_n=8, bush_regrow=0.05, bush_single=True))
    old.run(120)
    s = old.s
    j = bushes(old)
    ox, oy = s.fx[j].copy(), s.fy[j].copy()
    a = np.flatnonzero(s.alive)
    ddx = wd(s.x[a][:, None] - ox[None, :], 128.0)
    ddy = wd(s.y[a][:, None] - oy[None, :], 128.0)
    near = np.argmin(ddx * ddx + ddy * ddy, axis=1)
    offx, offy = ddx[np.arange(a.size), near], ddy[np.arange(a.size), near]
    e_before = old.energy_balance()
    energy = s.energy.copy()
    arrays = {n: v.copy() for n, v in old.state_arrays().items()}

    old.set_config(reg(bush_single=True))
    s = old.s
    xs, ys = bl.bush_xy(old.cfg)
    assert np.array_equal(s.fx[j], xs) and np.array_equal(s.fy[j], ys)
    # 개체는 가장 가까웠던 덤불에서 같은 거리 · 방향에 있다
    assert np.allclose(wd(s.x[a] - xs[near], 128.0), offx, atol=1e-9)
    assert np.allclose(wd(s.y[a] - ys[near], 128.0), offy, atol=1e-9)
    assert ((s.x[a] >= 0) & (s.x[a] < 128) & (s.y[a] >= 0) & (s.y[a] < 128)).all()
    assert np.array_equal(s.energy, energy)
    e_after = old.energy_balance()
    assert e_after["residual"] == pytest.approx(e_before["residual"], abs=1e-12)
    assert old.region_moves == {"bushes": 8, "agents": int(a.size)}
    # 두 번째는 아무것도 안 옮긴다
    assert bl.bush_relocate(s, old.cfg) == {"bushes": 0, "agents": 0}
    old.set_config(reg(bush_single=True))
    assert old.region_moves["bushes"] == 8

    # 같은 일을 체크포인트를 읽어 갈래로(load → set_config)
    b = World(small(seed=5, bush_enabled=True, bush_n=8, bush_regrow=0.05, bush_single=True), populate=False)
    assert b.load_arrays(arrays)
    b.set_config(reg(bush_single=True))
    assert b.state_hash() == old.state_hash()
    old.run(200)
    b.run(200)
    assert b.state_hash() == old.state_hash()
    assert rel_residual(b) < 1e-9


def test_checkpoint_save_load_does_not_move_again(tmp_path):
    w = World(small(seed=5, bush_enabled=True, bush_n=8, bush_regrow=0.05, bush_single=True))
    w.run(80)
    w.set_config(reg(bush_single=True))
    w.run(60)
    path = ckpt.save(w, tmp_path / "ck")
    # 저장된 설정으로 다시 연다(이어 돌리기)
    v, _ = ckpt.load(path)
    assert v.state_hash() == w.state_hash()
    # 같은 설정을 주고 갈래로 연다(set_config를 지난다): 덤불이 이미 제자리라 안 옮긴다
    u, _ = ckpt.load(path, reg(bush_single=True))
    assert u.region_moves == {"bushes": 0, "agents": 0}
    assert u.state_hash() == w.state_hash()
    for x in (w, v, u):
        x.run(100)
    assert v.state_hash() == w.state_hash() == u.state_hash()


def test_resume_from_arrays_matches_continuous_run():
    cfg = reg()
    w = World(cfg)
    w.run(120)
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(cfg, populate=False)
    assert w2.load_arrays(arrays)
    assert w2.state_hash() == w.state_hash()
    w.run(80)
    w2.run(80)
    assert w2.state_hash() == w.state_hash()


def test_bush_n_grows_inside_regions():
    w = World(reg(bush_n=8))
    w.run(20)
    s = w.s
    old = {int(s.f_owner[j]): (float(s.fx[j]), float(s.fy[j])) for j in bushes(w)}
    w.set_config(reg(bush_n=20))
    assert w.region_moves == {"bushes": 0, "agents": 0}     # 옛 덤불은 그대로
    w.run(5)
    s = w.s
    new = {int(s.f_owner[j]): (float(s.fx[j]), float(s.fy[j])) for j in bushes(w)}
    assert len(new) == 20 and all(new[kk] == old[kk] for kk in old)
    xs, ys = bl.bush_xy(w.cfg)
    assert np.array_equal(np.bincount(bl.region_of(w.cfg, xs, ys)), [5, 5, 5, 5])
    assert rel_residual(w) < 1e-9


def test_switch_off_moves_bushes_back():
    w = World(reg())
    w.run(30)
    w.set_config(small(seed=5, bush_enabled=True, bush_n=8, bush_regrow=0.05))
    xs, ys = bl.bush_xy(w.cfg)
    j = bushes(w)
    assert np.array_equal(w.s.fx[j], xs) and np.array_equal(w.s.fy[j], ys)
    assert w.region_moves["bushes"] == 8
    w.run(30)
    assert rel_residual(w) < 1e-9


def test_region_counts_and_migration_window():
    w = World(reg())
    w.run(50)
    assert w.region_window() == {"w_reg_moved": 0}      # 첫 창은 견줄 것이 없다
    s = w.s
    a = np.flatnonzero(s.alive)
    i = a[0]
    r0 = int(bl.region_of(w.cfg, s.x[i:i + 1], s.y[i:i + 1])[0])
    c = bl.region_centers(w.cfg)[(r0 + 1) % 4]
    s.x[i], s.y[i] = c
    assert w.region_window() == {"w_reg_moved": 1}
    assert w.region_window() == {"w_reg_moved": 0}
    st = w.summary()
    assert sum(st[f"reg{r}_n"] for r in range(4)) == st["pop"] == a.size
    assert World(small()).region_window() == {}


def test_config_validation():
    with pytest.raises(ValueError):
        small(bush_regions=4).validate()                         # 덤불 없이
    with pytest.raises(ValueError):
        reg(bush_region_r=25.0).validate()                       # 지역 사이가 듣기 거리보다 가깝다
    with pytest.raises(ValueError):
        reg(bush_regions=-1).validate()
    reg(bush_regions=1, bush_region_r=60.0).validate()           # 하나면 간격 검사가 없다
    Config(bush_enabled=True, bush_regions=4).validate()         # 기본 크기 세계(512)에 기본 반지름
