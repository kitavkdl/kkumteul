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


# ---------------------------------------------------------------- 0단계 덧셈: 매끄러운 문턱 · 손 팔 몫별 기대 · 첫걸음
def test_fraction_thresholds_between_half_and_three_quarters():
    n = np.array([2, 3, 5, 10])
    assert sc.threshold(n, "f60").tolist() == [2, 2, 3, 6]
    assert sc.threshold(n, "f66").tolist() == [2, 2, 4, 7]


def test_weight_is_zero_one_for_threshold_rules_and_graded_for_smooth_ones():
    n = np.array([2, 3, 4, 4, 5, 1, 0])
    k = np.array([2, 2, 2, 3, 3, 1, 0])
    assert sc.weight(k, n, "f75").tolist() == [1.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0]
    assert sc.weight(k, n, "s50") == pytest.approx([1.0, 1 / 3, 0.0, 0.5, 0.2, 0.0, 0.0])      # 울린 몫이 절반을 넘는 만큼
    assert sc.weight(k, n, "lin") == pytest.approx([1.0, 0.5, 1 / 3, 2 / 3, 0.5, 0.0, 0.0])     # 같이 울린 남의 몫
    assert sc.weight(np.array([1]), np.array([4]), "lin").tolist() == [0.0]                     # 혼자 울림은 0


def test_bites_and_virtual_with_smooth_rule():
    k, n = np.array([[2, 2, 3]]), np.array([[2, 4, 4]])
    ev, bt = sc.bites(k, n, "s50")
    assert ev == 2 and bt == pytest.approx(2 * 1.0 + 3 * 0.5)
    assert sc.virtual(np.array([2]), "s50") == pytest.approx((0.5, 1.0))
    assert sc.virtual(np.array([4]), "s50") == pytest.approx((0.625, 2.0))       # 3·½·4/16 + 4·1·1/16
    r, s = sc.virtual(np.full(5, 40), "lin")                                     # 같이 울린 남의 몫: 박자의 값은 두 배 언저리
    assert 1.9 < s / r < 2.2


def test_flip_table_with_smooth_rule_weighs_by_value():
    k, n = np.array([[1, 2, 0]]), np.full((1, 3), 4)
    f = sc.flip_table(k, n, "s50")               # 스텝 0의 혼자 울림을 늦추면 넷 가운데 셋 — 값 ½. 스텝 1의 둘은 늦추면 혼자
    assert f["got"] == 0.0 and f["alt"] == pytest.approx(0.5 / 3)
    assert f["gain"] == pytest.approx(0.5 / 3) and f["loss"] == 0.0


def test_ebin_is_expected_bites_of_a_binomial_crowd():
    assert sc.ebin(2, 0.5, "m2") == pytest.approx(0.5)
    assert sc.ebin(4, 1.0, "f75") == pytest.approx(4.0)
    assert sc.ebin(4, 0.0, "m2") == 0.0
    assert sc.ebin(4, 0.5, "f75") == pytest.approx(1.0)
    assert sc.ebin(0, 0.5, "m2") == 0.0


def _brute(n, phi, rho, rule, kind):
    """손 팔 기대를 모든 경우를 세어 구한다: 곁 n명이 저마다 손(φ)이거나 아니고, 손은 박자(clock: 짝수 스텝에 모두 · rand: 스텝마다 ½), 나머지는 ρ."""
    import itertools
    hand = rest = 0.0
    for parity in (0, 1):
        for st in itertools.product((0, 1, 2, 3), repeat=n):       # 0 손·울림 1 손·안 울림 2 남·울림 3 남·안 울림
            pr = 0.5
            for x in st:
                is_hand = x < 2
                if kind == "clock":
                    p_pulse = (1.0 if parity == 0 else 0.0) if is_hand else rho
                else:
                    p_pulse = 0.5 if is_hand else rho
                pr *= (phi if is_hand else 1.0 - phi) * (p_pulse if x in (0, 2) else 1.0 - p_pulse)
            if pr == 0.0:
                continue
            a, b = sum(x == 0 for x in st), sum(x == 2 for x in st)
            w = float(sc.weight(np.array([a + b]), np.array([n]), rule)[0])
            hand += pr * a * w
            rest += pr * b * w
    return hand, rest


@pytest.mark.parametrize("rule", ["m2", "f75", "s50", "lin"])
@pytest.mark.parametrize("kind", ["clock", "rand"])
def test_arm_expect_matches_brute_force(rule, kind):
    for n, phi, rho in ((2, 0.5, 0.0), (4, 0.25, 0.1), (5, 0.125, 0.04), (3, 1.0, 0.3)):
        assert sc.arm_expect(n, phi, rho, rule, kind) == pytest.approx(_brute(n, phi, rho, rule, kind), abs=1e-12)


def test_arm_expect_whole_flock_equals_virtual():
    for n in (2, 4, 9):
        rand, sync = sc.virtual(np.array([n]), "f75")
        assert sc.arm_expect(n, 1.0, 0.04, "f75", "clock")[0] == pytest.approx(sync)
        assert sc.arm_expect(n, 1.0, 0.04, "f75", "rand")[0] == pytest.approx(rand)


def test_lone_is_what_one_focal_agent_gets_per_near_step():
    assert sc.lone(2, 0.5, 0.2, "m2") == pytest.approx(0.5 * 0.2)              # 곁의 하나가 같이 울려야
    assert sc.lone(3, 0.5, 0.2, "f75") == pytest.approx(0.5 * 0.2 * 0.2)       # 셋 가운데 셋
    assert sc.lone(3, 0.5, 0.2, "lin") == pytest.approx(0.5 * 0.2)             # 같이 울린 남의 몫의 기대 = ρ
    assert sc.lone(1, 0.5, 0.2, "m2") == 0.0


def test_analyze_reports_histogram_and_arm_table():
    rng = np.random.default_rng(0)
    T, n = 1200, 6
    P, ids, dist = _world(n, T, [0] * n)
    a = sc.analyze(P, ids, dist, rng, ranges=(8.0,), draws=2)
    assert a["n_hist"]["8"][6] == T and sum(a["n_hist"]["8"]) == T
    x = a["ch"]["0"]["r"]["8"]
    arm = x["arm"]["f75"]
    assert arm["clock_1"] == pytest.approx(500.0, rel=0.01)        # 모두 시계에 맞추면 개체마다 두 스텝에 한 입
    assert arm["clock_1"] > 3.0 * arm["rand_1"]
    assert arm["clock_0.125"] < arm["clock_0.5"] < arm["clock_1"]
    assert x["near_pulses_per_agent_k"] == pytest.approx(500.0, rel=0.01)
    assert arm["lone_half"] > arm["lone_res"] * 0.0                # 열쇠가 있고 음이 아니다
    reps = []
    for seed in (1, 2):
        r = dict(a, seed=seed, arm="keep", pop=n, meal_rate_k=1.0, prey_n_mean=1.0, prey_energy_mean=24.0)
        reps.append(r)
    sm = sc.build_summary(reps, ["keep"])
    assert "n_hist" not in sm["keep"]                              # 분포는 판마다 따로 둔다(요약에는 안 넣는다)
    assert sm["keep"]["ch"]["0"]["r"]["8"]["arm"]["f75"]["clock_1"]["mean"] == pytest.approx(arm["clock_1"])
