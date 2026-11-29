"""때 맞춤 자리의 0단계 셈(sync_count) 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_sync_count.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import sync_count as sc  # noqa: E402


def test_pulse_is_nonpositive_to_positive_of_same_agent():
    sig = np.array([[-1.0, 1.0, 1.0, 0.0, 0.5, -0.2],
                    [0.3, 0.4, -0.1, 0.2, 0.2, 0.2]])
    ids = np.array([[7, 7, 7, 7, 7, 7],
                    [8, 8, 8, 9, 9, 9]])                  # 둘째 자리는 스텝 3에 개체가 바뀐다
    p = sc.pulses(sig, ids)
    assert p[0].tolist() == [False, True, False, False, True, False]     # 0 → 양도 울림, 양 → 양은 아니다
    assert p[1].tolist() == [False] * 6                                   # 바뀐 스텝의 음 → 양은 울림이 아니다


def test_empty_slot_never_pulses():
    sig = np.array([[-1.0, 1.0, -1.0, 1.0]])
    ids = np.array([[-1, -1, 5, 5]])
    assert sc.pulses(sig, ids)[0].tolist() == [False, False, False, True]


def test_threshold_and_bites():
    n = np.array([[2, 4, 8, 3]])
    assert sc.threshold(n, "m2").tolist() == [[2, 2, 2, 2]]
    assert sc.threshold(n, "f50").tolist() == [[2, 2, 4, 2]]
    assert sc.threshold(n, "f75").tolist() == [[2, 3, 6, 3]]
    k = np.array([[2, 2, 6, 1]])
    assert sc.bites(k, n, "m2") == (3, 10)
    assert sc.bites(k, n, "f75") == (2, 8)                # 곁 4에 둘은 문턱(3) 아래
    assert sc.bites(k, n, "m3") == (1, 6)


def test_virtual_matches_hand_sums():
    assert sc.virtual(np.array([2]), "m2") == pytest.approx((0.5, 1.0))        # 둘: 무작위는 넷에 한 번 둘 다
    assert sc.virtual(np.array([3]), "m2") == pytest.approx((1.125, 1.5))
    assert sc.virtual(np.array([4]), "f75") == pytest.approx((1.0, 2.0))       # 문턱 3: 3·4/16 + 4·1/16
    assert sc.virtual(np.array([1, 0]), "m2") == (0.0, 0.0)
    r, s = sc.virtual(np.full(10, 12), "m2")                                    # 곁이 많으면 m2에서는 박자가 값이 아니다
    assert s / r < 1.01
    r, s = sc.virtual(np.full(10, 12), "f75")
    assert s / r > 5.0


def _world(n_agents, T, parity, near_all=True):
    """개체마다 두 스텝에 한 번 울리는 신호. parity[i] = 울리는 스텝의 짝·홀."""
    t = np.arange(T)
    sig = np.where((t[None, :] % 2) == np.asarray(parity)[:, None], 1.0, -1.0)
    ids = np.tile(np.arange(n_agents)[:, None], (1, T))
    dist = np.full((1, n_agents, T), 5.0 if near_all else 100.0, np.float16)
    return sc.pulses(sig, ids)[None], ids, dist


def test_lag_pairs_same_and_opposite_parity():
    P, ids, dist = _world(2, 200, [0, 0])
    near = dist[0] <= 8
    assert sc.lag_pairs(P[0], near, ids, 0) == 2 * 99      # 울린 스텝 99번(첫 스텝 빼고) × 순서쌍 2
    assert sc.lag_pairs(P[0], near, ids, 1) == 0
    assert sc.lag_pairs(P[0], near, ids, 2) > 0            # 자기 자신은 빼고 센다
    P, ids, dist = _world(2, 200, [0, 1])
    assert sc.lag_pairs(P[0], near, ids, 0) == 0
    assert sc.lag_pairs(P[0], near, ids, 1) > 150


def test_far_pairs_need_shared_prey():
    P, ids, dist = _world(2, 200, [0, 0], near_all=False)
    assert sc.lag_pairs(P[0], dist[0] <= 8, ids, 0) == 0


def test_roll_control_keeps_counts_inside_segments():
    rng = np.random.default_rng(3)
    p = rng.random((4, 600)) < 0.1
    segs = [(0, 0, 599), (1, 50, 449), (3, 100, 599)]
    for kind in ("far", "jit"):
        out = sc.roll_control(p, segs, rng, kind)
        for s, a, b in segs:
            assert out[s, a:b + 1].sum() == p[s, a:b + 1].sum()
        assert out[2].sum() == 0 and out[1, :50].sum() == 0          # 구간 밖은 비운다


@pytest.mark.parametrize("seed", [1, 2, 3, 4, 5])
def test_analyze_splits_synced_from_random_parity(seed):
    rng = np.random.default_rng(seed)
    T, n = 1200, 6
    P, ids, dist = _world(n, T, [0] * n)
    a = sc.analyze(P, ids, dist, rng, ranges=(8.0,), draws=40)
    x = a["ch"]["0"]["r"]["8"]
    assert x["rule"]["f75"]["ex_far"] > 1.0                # 박자가 맞으면 돌려 민 대조의 몇 배(기대 약 +4)
    assert x["rule"]["m2"]["ex_far"] < 0.2                 # 여섯이 곁이면 m2에서는 무작위로도 거의 다 얻는다
    assert x["pairs"]["0"]["ex_far"] > 0.5 and x["pairs"]["1"]["ex_far"] < -0.9
    assert x["virt"]["f75"]["sync_over_rand"] > 3.0 and x["virt"]["m2"]["sync_over_rand"] < 1.1
    P, ids, dist = _world(n, T, rng.integers(0, 2, n).tolist())
    b = sc.analyze(P, ids, dist, rng, ranges=(8.0,), draws=3)["ch"]["0"]["r"]["8"]
    assert b["rule"]["f75"]["bites_k"] < x["rule"]["f75"]["bites_k"]
    assert abs(a["near"]["8"]["mean"] - n) < 1e-9 and a["elig_frac"] == 1.0
    assert x["same_share"]["real"] == 1.0 and x["same_share"]["d_far"] > 0.2      # 모두 같은 박자 — 대조는 반반 근처
    f = x["rule"]["f75"]["flip"]
    assert f["got"] == 1.0 and f["alt"] == 0.0 and f["loss"] == 1.0                # 한 스텝 늦추면 혼자 운다


def test_flip_table_counts_what_a_late_pulse_would_get():
    k = np.array([[1, 2, 0, 1, 0]])                # 스텝 0의 혼자 울림은 한 스텝 늦추면 둘과 겹친다
    n = np.full((1, 5), 4)
    f = sc.flip_table(k, n, "m2")
    assert f["got"] == pytest.approx(2 / 4) and f["alt"] == pytest.approx(1 / 4)
    assert f["gain"] == pytest.approx(1 / 4) and f["loss"] == pytest.approx(2 / 4)


def test_tree_diff_only_numeric_leaves():
    d = sc.tree_diff({"a": {"x": 2.0, "y": None, "s": "k"}, "b": 1}, {"a": {"x": 0.5, "y": 1.0, "s": "k"}, "b": 3})
    assert d == {"a": {"x": {"d": 1.5}}, "b": {"d": -2}}


def test_print_summary_survives_missing_leaves(capsys):
    rng = np.random.default_rng(0)
    P, ids, dist = _world(3, 700, [0, 0, 1])
    reps = []
    for seed, arm in ((1, "keep"), (1, "perm")):
        r = sc.analyze(P, ids, dist, rng, draws=2)
        r.update({"seed": seed, "arm": arm, "pop": 3, "meal_rate_k": 1.0, "prey_n_mean": 1.0, "prey_energy_mean": 24.0})
        for c in r["ch"].values():
            c.update({"wake_share": 0.0, "parity_bias_near": 0.1})
        reps.append(r)
    sc.print_summary(sc.build_summary(reps, ["keep", "perm"]))      # 값이 없는 잎(대조가 0이라 비가 없음)이 있어도 안 죽는다
    assert "[keep − perm]" in capsys.readouterr().out
