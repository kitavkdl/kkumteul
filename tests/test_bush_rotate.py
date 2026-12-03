"""덤불 돌림(bush_rotate) 시험: 기본 꺼짐 = 옛 세계, 한 마디에 열린 덤불 수가 정확히 bush_rotate_open, 닫힌 덤불은 안 자람(든 양은 뜯을 수 있음),
마디가 바뀌면 열린 곳이 바뀜, (seed, 마디)만의 함수, 총주입 그대로, 장부 잔차 0, 이어 읽기, 설정 검사.

    python3 -m pytest -q tests/test_bush_rotate.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_bush import by_k, quiet, rel_residual, small, stage  # noqa: E402
from kkumteul import bush as bl  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

ROT = 10       # 마디 길이(스텝)
OPEN = 4


def rot_stage(**kw) -> World:
    return stage(bush_rotate=kw.pop("bush_rotate", ROT), bush_rotate_open=kw.pop("bush_rotate_open", OPEN), bush_bite=0.0, **kw)


def grown_mask(w: World, steps: int = 1) -> np.ndarray:
    """steps만큼 돌리고, 덤불 번호 k 순서로 든 양이 늘어난 덤불(bool)."""
    j = by_k(w)
    before = w.s.f_energy[j].copy()
    w.run(steps)
    quiet(w)
    return w.s.f_energy[by_k(w)] > before + 1e-15


# ---------------------------------------------------------------- 꺼짐 = 옛 세계
def test_default_off_and_pack_slots():
    d = Config()
    assert d.bush_rotate == 0 and d.bush_rotate_open == 4
    p = bl.pack_bush_params(small(bush_enabled=True))
    assert len(p) == bl.N_BSP and p[bl.BP_ROT] == 0.0 and p[bl.BP_ROT_OPEN] == 0.0
    p = bl.pack_bush_params(small(bush_enabled=True, bush_rotate=7, bush_rotate_open=3))
    assert p[bl.BP_ROT] == 7.0 and p[bl.BP_ROT_OPEN] == 3.0
    assert rng.S_BUSH_ROT == 51 and rng.S_BUSH == 49      # 새 용도 번호는 뒤에 덧붙였다


def test_all_open_is_bit_identical_to_off():
    """덤불을 전부 열어 두면(bush_rotate_open = bush_n) 돌림이 켜져 있어도 꺼진 세계와 비트 단위로 같다."""
    a = World(small(bush_enabled=True, bush_n=16, bush_regrow=0.05))
    b = World(small(bush_enabled=True, bush_n=16, bush_regrow=0.05, bush_rotate=ROT, bush_rotate_open=16))
    for w in (a, b):
        w.run(150)
    assert a.state_hash() == b.state_hash()


def test_rotate_without_bush_is_the_old_world():
    a = World(small())
    b = World(small(bush_rotate=ROT))       # 덤불을 안 켜면 아무 일도 없다
    for w in (a, b):
        w.run(100)
    assert a.state_hash() == b.state_hash()


# ---------------------------------------------------------------- 열리는 곳: (seed, 마디)만의 함수
@pytest.mark.parametrize("n,n_open", [(32, 4), (32, 1), (32, 32), (7, 3), (64, 10)])
def test_open_count_is_exact(n, n_open):
    for node in range(40):
        assert int(bl.open_bushes(5, node, n, n_open).sum()) == n_open


def test_same_seed_and_node_open_same_places_and_other_seed_differs():
    a = bl.open_bushes(3, 17, 32, 4)
    assert np.array_equal(a, bl.open_bushes(3, 17, 32, 4))
    assert not np.array_equal(a, bl.open_bushes(4, 17, 32, 4))
    # 같은 마디 번호의 집합은 bush_n 앞쪽이 아니라 해시로 정해진다: 몇 마디에 걸쳐 어느 덤불이든 열린다
    cover = np.zeros(32, dtype=int)
    for node in range(60):
        cover += bl.open_bushes(3, node, 32, 4)
    assert (cover > 0).all() and cover.max() < 60 * 4 / 32 * 3        # 한쪽에 몰리지 않는다(평균 7.5회)


def test_adjacent_nodes_mostly_open_different_bushes():
    n, n_open = 32, 4
    same = 0
    overlap = []
    for node in range(300):
        a, b = bl.open_bushes(1, node, n, n_open), bl.open_bushes(1, node + 1, n, n_open)
        overlap.append(int((a & b).sum()))
        same += bool((a == b).all())
    assert same == 0 and np.mean(overlap) < 1.5      # 우연한 겹침의 기대값은 4 × 4 / 32 = 0.5


def test_open_set_ignores_engine_rng_and_is_the_same_in_world():
    """세계가 쓰는 열림은 시험 쪽 얼굴과 같다(step // bush_rotate 마디)."""
    w = rot_stage(bush_regrow=0.01, bush_cap=50.0)
    for _ in range(6):
        t = w.step_no
        want = bl.open_bushes(w.cfg.seed, t // ROT, w.cfg.bush_n, OPEN)
        got = grown_mask(w, 1)
        assert np.array_equal(got, want), (t, np.flatnonzero(got), np.flatnonzero(want))
        w.run(ROT - 1)
        quiet(w)


# ---------------------------------------------------------------- 세계에서
def test_one_node_has_exactly_open_count_grown_and_closed_do_not_grow():
    w = rot_stage(bush_regrow=0.01, bush_cap=50.0)
    for _ in range(5):
        t0 = w.step_no
        node = t0 // ROT
        j = by_k(w)
        before = w.s.f_energy[j].copy()
        # 마디가 끝나기 직전까지 매 스텝: 열린 수는 늘 OPEN, 닫힌 덤불의 양은 그대로
        steps = ROT - (t0 % ROT)
        for _s in range(steps):
            assert (w.step_no // ROT) == node
            pre = w.s.f_energy[by_k(w)].copy()
            w.run(1)
            quiet(w)
            grew = w.s.f_energy[by_k(w)] - pre
            assert int((grew > 0).sum()) == OPEN
            assert (grew >= 0).all()
        closed = ~bl.open_bushes(w.cfg.seed, node, w.cfg.bush_n, OPEN)
        assert np.array_equal(w.s.f_energy[j][closed], before[closed])
        assert (w.s.f_energy[j][~closed] > before[~closed]).all()


def test_node_change_changes_which_bushes_are_open():
    w = rot_stage(bush_regrow=0.01, bush_cap=50.0)
    masks = []
    for _ in range(4):
        masks.append(grown_mask(w, 1))
        w.run(ROT - 1)
        quiet(w)
    assert all(int(m.sum()) == OPEN for m in masks)
    assert all(not np.array_equal(masks[i], masks[i + 1]) for i in range(3))


def test_closed_bush_stock_can_still_be_bitten():
    w = rot_stage()
    s = w.s
    j = by_k(w)
    closed = np.flatnonzero(~bl.open_bushes(w.cfg.seed, w.step_no // ROT, w.cfg.bush_n, OPEN))
    jj = int(j[int(closed[0])])
    s.f_energy[j] = 0.0
    s.f_energy[jj] = 2.0
    a = int(np.flatnonzero(s.alive)[0])
    s.energy[a] = 1.0
    s.x[a], s.y[a] = s.fx[jj], s.fy[jj]
    bite = w.cfg.bush_bite if w.cfg.bush_bite > 0 else 0.03
    bp = w.s.bush_p
    bp[bl.BP_BITE] = bite
    bl.bush_eat(0, s, w.fp, w.ip)
    assert float(s.f_energy[jj]) == pytest.approx(2.0 - bite) and s.energy[a] == pytest.approx(1.0 + bite)


def test_total_injection_is_unchanged_and_ledger_closes():
    """닫힌 덤불에 안 들어간 몫은 흩어진 먹이 유입으로 간다: 덤불 + 넘긴 몫 = 늘 bush_n × bush_regrow × 스텝. 장부 잔차 0."""
    steps = 200
    cfg = small(bush_enabled=True, bush_n=64, bush_regrow=0.05, bush_rotate=ROT, bush_rotate_open=8)
    w = World(cfg)
    w.run(steps)
    st = w.summary()
    assert st["bush_in"] + st["bush_over"] == pytest.approx(steps * 64 * 0.05, rel=1e-9)
    assert st["bush_over"] > (steps * 64 * 0.05) * (1 - 8 / 64) * 0.99          # 닫힌 8/9 몫이 흩어진 먹이로
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-9)
    assert rel_residual(w) < 1e-9
    assert w.s.counters[k.C_NFOOD] == int(w.s.f_alive.sum())


def test_rotate_multiplies_with_commons_and_tenure():
    """공유지 · 자리값과 같이 켜면 배수를 곱한다: 닫힌 덤불은 0, 열린 덤불은 공유지 배수만큼. 총주입은 그대로."""
    w = stage(bush_rotate=ROT, bush_rotate_open=OPEN, bush_commons_knee=0.5, bush_commons_lo=0.25, bush_single=True, bush_tenure_steps=50,
              bush_bite=0.0)
    s = w.s
    j = by_k(w)
    n = len(j)
    reg = w.cfg.bush_regrow
    t = 123
    s.f_energy[j] = 0.0                    # 바닥난 덤불: 공유지 0.25배 · 주인 없음 = 자리값 0.25배
    s.f_otag[j] = -1
    in0, ov0 = float(s.bush_tot[k.BT_IN]), float(s.bush_tot[k.BT_OVER])
    bl.bush_pass(t, s, w.fp, w.ip)
    opened = bl.open_bushes(w.cfg.seed, t // ROT, n, OPEN)
    got = s.f_energy[j]
    assert (got[~opened] == 0.0).all()
    assert np.allclose(got[opened], reg * 0.25 * 0.25, rtol=1e-12)
    d_in, d_ov = float(s.bush_tot[k.BT_IN]) - in0, float(s.bush_tot[k.BT_OVER]) - ov0
    assert d_in + d_ov == pytest.approx(n * reg, rel=1e-12)


def test_resume_from_saved_arrays_matches_continuous_run():
    """마디 한가운데에서 끊어 이어 돌려도 끊지 않고 돈 것과 같다(열림이 상태 없는 함수라서)."""
    cfg = small(bush_enabled=True, bush_regrow=0.05, bush_rotate=ROT, bush_rotate_open=OPEN)
    w = World(cfg)
    w.run(123)
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(cfg, populate=False)
    assert w2.load_arrays(arrays)
    assert w2.state_hash() == w.state_hash()
    w.run(60)
    w2.run(60)
    assert w2.state_hash() == w.state_hash()
    assert np.array_equal(w.s.bush_tot, w2.s.bush_tot)


def test_switching_rotate_on_from_an_off_world_via_set_config():
    cfg = small(bush_enabled=True, bush_regrow=0.05)
    w = World(cfg)
    w.run(50)
    w.set_config(Config.from_dict({**cfg.to_dict(), "bush_rotate": ROT, "bush_rotate_open": OPEN}))
    assert w.s.bush_p[bl.BP_ROT] == float(ROT)
    w.run(100)
    assert rel_residual(w) < 1e-9


# ---------------------------------------------------------------- 설정
def test_old_config_without_the_new_keys_opens():
    d = Config().to_dict()
    del d["bush_rotate"], d["bush_rotate_open"], d["lang_turn_food"]
    cfg = Config.from_dict(d)
    assert cfg.bush_rotate == 0 and cfg.bush_rotate_open == 4 and cfg.lang_turn_food == 0.0
    assert Config.from_dict(Config().to_dict()).to_dict() == Config().to_dict()


def test_config_validation():
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_rotate=-1)
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_rotate=ROT, bush_rotate_open=0)
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_rotate=ROT, bush_rotate_open=33)       # bush_n = 32보다 많다
    cfg = small(bush_enabled=True, bush_rotate=ROT, bush_rotate_open=32)
    assert cfg.bush_rotate == ROT
    small(bush_enabled=True, bush_rotate_open=99)                              # 꺼 두면 열림 수는 안 본다
    cfg = small().with_overrides(["bush_enabled=1", "bush_rotate=20", "bush_rotate_open=5"])
    assert cfg.bush_rotate == 20 and cfg.bush_rotate_open == 5
