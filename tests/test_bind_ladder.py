"""묶임 세기 사다리(bind_ladder) 시험 — 합성 자료와 손으로 만든 뇌만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_bind_ladder.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import bind_ladder as bl  # noqa: E402
import convention as cv  # noqa: E402
import signal_bind as sb  # noqa: E402

CFG = SimpleNamespace(vision_sectors=1)
COLS = sb.hear2_cols(CFG)
N_IN, H, N_OUT = 24, 3, 10


def _state(n, seed=0):
    g = np.random.default_rng(seed)
    return SimpleNamespace(
        alive=np.ones(n, dtype=bool), ids=np.arange(100, 100 + n, dtype=np.int64), tag=np.zeros(n, dtype=np.int32),
        eaten=np.zeros(n), sig=np.zeros((n, 2), dtype=np.float32), act=np.zeros((n, N_OUT), dtype=np.float32),
        Win=g.standard_normal((n, N_IN, H)).astype(np.float32), Wrec=np.zeros((n, H, H), dtype=np.float32),
        bh=np.zeros((n, H)), Wout=g.standard_normal((n, N_OUT, H)).astype(np.float32), bout=np.zeros((n, N_OUT)),
        n_hidden=np.full(n, H))


def test_pick_takes_only_living_non_elders_and_is_repeatable():
    s = _state(400)
    s.alive[:50] = False
    rows = bl.pick(np.random.default_rng(3), s, 0.05)
    eld = cv.elder_mask(s.ids)
    assert len(rows) == round(0.05 * int((s.alive & ~eld).sum()))
    assert s.alive[rows].all() and not eld[rows].any() and len(set(rows.tolist())) == len(rows)
    assert np.array_equal(rows, bl.pick(np.random.default_rng(3), s, 0.05))
    assert not np.array_equal(rows, bl.pick(np.random.default_rng(4), s, 0.05))


def test_scale_touches_only_the_two_heard_columns_of_the_picked_rows():
    s = _state(6)
    before = s.Win.copy()
    rows = np.array([1, 4])
    bl.scale_hear2(s, rows, COLS, -3.0)
    assert np.allclose(s.Win[rows][:, COLS, :], -3.0 * before[rows][:, COLS, :])
    rest = [c for c in range(N_IN) if c not in COLS]
    assert np.array_equal(s.Win[:, rest, :], before[:, rest, :])
    others = [0, 2, 3, 5]
    assert np.array_equal(s.Win[others], before[others])


def test_scale_by_one_leaves_every_bit_alone():
    s = _state(5)
    before = s.Win.copy()
    bl.scale_hear2(s, np.arange(5), COLS, 1.0)
    assert s.Win.tobytes() == before.tobytes()


def test_scale_by_minus_one_is_the_same_as_hearing_the_opposite_sign():
    s = _state(4, seed=2)
    rows = np.arange(4)
    obs = np.random.default_rng(9).standard_normal((4, N_IN)) * 0.4
    hid0 = np.zeros((4, H))
    z_flip, _ = sb.replay(sb.Brain(s, rows, False), [obs], hid0, COLS, "flip")
    bl.scale_hear2(s, rows, COLS, -1.0)
    z_neg, _ = sb.replay(sb.Brain(s, rows, False), [obs], hid0, COLS, "keep")
    assert np.allclose(z_flip, z_neg, atol=1e-6)


def _ladder(n=6):
    """0·1: 표시 받은 처음 개체 · 2: 손 안 댄 처음 개체 · 3: 터줏대감 · 4: 표시 받은 개체의 새끼(뒤에 태어남) · 5: 죽은 칸."""
    s = _state(n)
    s.alive[[4, 5]] = False
    s.tag[[0, 1]] = bl.TAG
    eld = np.zeros(n, dtype=bool)
    eld[3] = True
    lad = bl.Ladder(s, cost=0.01, elders=lambda ids: eld[: len(ids)])
    return s, lad, eld


def test_ladder_counts_m_paid_and_intake_for_founders_only():
    s, lad, eld = _ladder()
    alive = s.alive.copy()
    free = np.array([True, True, True, False, False, False])        # 깨어 신호를 낸 보통 개체
    # 개체 0: 곁 터줏대감 2 가운데 2와 같음(낼 몫 0) · 개체 1: 1 가운데 0(낼 몫 1) · 개체 2: 곁에 없음(0.5)
    same, tot = np.array([2, 0, 0, 0, 0, 0]), np.array([2, 1, 0, 0, 0, 0])
    s.eaten[:] = [0.3, 0.1, 0.2, 0.9, 0.0, 0.0]
    s.act[:, bl.A_THRUST] = [0.5, 0.1, 0.2, 0.0, 0.0, 0.0]
    s.sig[:, cv.CH] = [0.4, -0.2, 0.1, 1.0, 0.0, 0.0]
    lad.add(same, tot, free, eld & alive, alive, np.zeros(6, dtype=bool))
    r = lad.rows()
    t, u = r["tagged"], r["plain"]
    assert t["agent_steps"] == 2 and u["agent_steps"] == 1           # 터줏대감(3)은 어느 무리에도 안 든다
    assert t["M"] == pytest.approx(2 / 3) and u["M"] is None
    assert t["paid"] == pytest.approx(0.01 * (0.0 + 1.0) / 2) and u["paid"] == pytest.approx(0.005)
    assert t["intake"] == pytest.approx((0.3 + 0.1) / 2) and u["intake"] == pytest.approx(0.2)
    assert t["net"] == pytest.approx(t["intake"] - t["paid"])
    assert t["thrust"] == pytest.approx(0.3) and t["reach"] == pytest.approx(1.0) and u["reach"] == pytest.approx(0.0)
    assert t["awake"] == pytest.approx(1.0) and t["pos"] == pytest.approx(0.5)
    assert t["left"] == pytest.approx(1.0)


def test_ladder_drops_replaced_slots_and_keeps_children_in_the_lineage_only():
    s, lad, eld = _ladder()
    free = np.array([True, True, True, False, False, False])
    z = np.zeros(6, dtype=np.int64)
    lad.add(z, z, free, eld & s.alive, s.alive.copy(), np.zeros(6, dtype=bool))
    # 개체 1이 죽고 그 칸에 표시 받은 새끼가 태어났다(번호가 바뀜). 칸 4에도 새끼.
    s.ids[1] = 900
    s.eaten[1] = 5.0
    s.alive[4] = True
    s.ids[4] = 901
    s.tag[4] = bl.TAG
    s.eaten[0] = 0.4
    free2 = np.array([True, True, True, False, True, False])
    same, tot = np.array([1, 1, 0, 0, 0, 0]), np.array([1, 1, 0, 0, 2, 0])
    lad.add(same, tot, free2, eld & s.alive, s.alive.copy(), np.zeros(6, dtype=bool))
    r = lad.rows()
    t, lin = r["tagged"], r["lineage"]
    assert t["agent_steps"] == 3                                      # 첫 스텝 둘 + 둘째 스텝은 개체 0뿐
    assert t["intake"] == pytest.approx(0.4 / 3)                      # 새끼가 먹은 5.0은 안 든다
    assert t["M"] == pytest.approx(1.0)                               # 둘째 스텝의 개체 0만(쌍 1 가운데 1)
    assert t["left"] == pytest.approx(0.5)
    assert lin["agent_steps"] == 2 + 3                                # 첫 스텝 둘 + 둘째 스텝 셋(0 · 새끼 둘)
    assert lin["M"] == pytest.approx(2 / 4)                           # 쌍 1 + 1 + 2 가운데 같은 것 1 + 1 + 0


def test_ladder_keeps_tagged_elder_children_out_of_the_lineage():
    s, lad, eld = _ladder()
    s.tag[3] = bl.TAG                                                 # 표시를 물려받았지만 터줏대감인 개체
    free = np.array([True, True, True, False, False, False])
    z = np.zeros(6, dtype=np.int64)
    lad.add(z, z, free, eld & s.alive, s.alive.copy(), np.zeros(6, dtype=bool))
    assert lad.rows()["lineage"]["agent_steps"] == 2


def _rep(seed, g, m, paid, intake):
    row = {"M": m, "paid": paid, "intake": intake, "net": intake - paid, "thrust": 0.3, "left": 0.2}
    return {"seed": seed, "g": g, "tagged": row, "plain": dict(row), "lineage": {"M": m}}


def test_contrast_pairs_each_arm_with_the_same_seed_control():
    reps = []
    for i in range(6):
        reps.append(_rep(7700 + i, 1.0, 0.47 + 0.001 * i, 6.0e-4, 4.0e-3))
        reps.append(_rep(7700 + i, -1.0, 0.52 + 0.001 * i, 5.7e-4, 4.0e-3 + 1e-4 * (i - 2.5)))
        reps.append(_rep(7700 + i, -10.0, 0.80, 4.0e-4, 3.0e-3 + 1e-5 * i))
    c = bl.contrast(reps)
    a = c["-1"]
    assert a["M"]["mean"] == pytest.approx(0.52 + 0.0025) and a["dM"]["mean"] == pytest.approx(0.05)
    assert a["dM"]["split"] and a["d_paid"]["split"] and a["d_paid"]["mean"] == pytest.approx(-3e-5)
    assert not a["d_intake"]["split"] and not a["d_net"]["split"]     # 섭취 차가 판마다 흩어진다
    assert a["d_intake"]["limit"] == pytest.approx(2 * a["d_intake"]["sd"])
    assert a["paid_rel"]["mean"] == pytest.approx(-0.05)
    b = c["-10"]
    assert b["d_net"]["split"] and b["d_net"]["mean"] < 0             # 섭취가 절약보다 크게 깎였다 — 골
    assert set(c) == {"1", "-1", "-10"} and c["1"]["M"]["mean"] == pytest.approx(0.4725)
    assert "step_paid" not in c["1"] and c["-1"]["step_paid"]["mean"] == pytest.approx(-3e-5)
    assert c["-10"]["step_paid"]["mean"] == pytest.approx(-1.7e-4)   # 바로 앞 칸(−1)과의 차


def test_read_names_the_first_rung_over_the_floor_and_any_valley():
    def rung(m, d_paid, step, d_net=0.0, net_split=False, d_intake=0.0, intake_split=False):
        return {"M": {"mean": m}, "d_paid": {"mean": d_paid, "split": True}, "step_paid": {"mean": step, "split": True},
                "d_net": {"mean": d_net, "split": net_split},
                "d_intake": {"mean": d_intake, "split": intake_split, "limit": 3e-4}}

    c = {"1": {"M": {"mean": 0.475}}, "0": rung(0.50, -1e-5, -1e-5), "-1": rung(0.52, -3e-5, -2e-5),
         "-3": rung(0.61, -8e-5, -5e-5),
         "-10": rung(0.8, -2e-4, -1.2e-4, d_net=-6e-4, net_split=True, d_intake=-8e-4, intake_split=True)}
    r = bl.read(c, [1.0, 0.0, -1.0, -3.0, -10.0])
    assert r["flip_reaches_floor"] is False and r["first_over_floor"] == "-3"
    assert r["paid_one_way"] is True and r["valleys"] == ["-10"]
    assert r["cannot_tell_net"] == ["0", "-1", "-3"]                  # 절약이 섭취의 검출 한계보다 작은 칸
    c["-1"]["M"]["mean"] = 0.56
    c["-3"]["step_paid"] = {"mean": 2e-5, "split": True}             # 앞 칸보다 더 내고 갈린다 → 한 방향이 아니다
    r2 = bl.read(c, [1.0, 0.0, -1.0, -3.0, -10.0])
    assert r2["flip_reaches_floor"] is True and r2["first_over_floor"] == "-1" and r2["paid_one_way"] is False
    c["-3"]["step_paid"] = {"mean": 2e-5, "split": False}            # 더 냈어도 못 가르면 한 방향으로 둔다
    assert bl.read(c, [1.0, 0.0, -1.0, -3.0, -10.0])["paid_one_way"] is True
