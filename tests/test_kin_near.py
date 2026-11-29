"""곁의 친척 셈(kin_near) 시험 — 계보 · 짝의 대 · 곁 · 대조 원 · 갈림길은 합성 자료로, 끝에 작은 세계로 "세계를 안 건드린다"를 본다.

    python3 -m pytest -q tests/test_kin_near.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import kin_near as kn  # noqa: E402


def _family():
    """1 → (2, 3) · 2 → (4, 5) · 3 → 6 · 4 → 7 · 6 → 8, 그리고 남 20 → 21. 1과 20은 처음부터 있던 개체(어미 모름)."""
    lin = kn.Lineage()
    lin.add([2, 3, 21], [1, 1, 20])
    lin.add([4, 5, 6], [2, 2, 3])
    lin.add([7, 8], [4, 6])
    return lin


# ---------------------------------------------------------------- 계보
def test_chain_lists_self_then_ancestors_and_pads_unknown():
    lin = _family()
    assert lin.chain(7) == (7, 4, 2, 1)
    assert lin.chain(4) == (4, 2, 1, -1)
    assert lin.chain(2) == (2, 1, -1, -1)            # 어미 번호는 알지만 그 위는 모른다
    assert lin.chain(1) == (1, -1, -1, -1)           # 처음부터 있던 개체
    assert lin.chain(99) == (99, -1, -1, -1)         # 기록에 없는 번호


def test_negative_parent_is_unknown():
    lin = kn.Lineage()
    lin.add([5, 6], [-1, 5])                         # 다시 뿌린 개체는 어미가 없다
    assert lin.chain(5) == (5, -1, -1, -1)
    assert lin.chain(6) == (6, 5, -1, -1)


def test_chain_is_cut_at_depth():
    lin = kn.Lineage(depth=2)
    lin.add([2], [1])
    lin.add([3], [2])
    lin.add([4], [3])
    assert lin.chain(4) == (4, 3, 2)


def test_chains_array_matches_chain():
    lin = _family()
    c = lin.chains(np.array([7, 1, 21]))
    assert c.tolist() == [[7, 4, 2, 1], [1, -1, -1, -1], [21, 20, -1, -1]]
    assert lin.chains(np.array([], dtype=np.int64)).shape == (0, 4)


# ---------------------------------------------------------------- 짝의 대
def _depth(lin, a, b):
    return int(kn.pair_depth(lin.chains(np.array([a, b])))[0, 1])


def test_pair_depth_counts_generations_to_the_shared_ancestor():
    lin = _family()
    assert _depth(lin, 2, 3) == 1                    # 형제(어미가 같다)
    assert _depth(lin, 1, 2) == 1                    # 어미와 새끼 — 한쪽이 다른 쪽의 조상인 것도 센다
    assert _depth(lin, 1, 4) == 2                    # 할미와 손주
    assert _depth(lin, 4, 6) == 2                    # 사촌(할미가 같다)
    assert _depth(lin, 3, 4) == 2                    # 이모와 조카: 조카 쪽에서 두 대
    assert _depth(lin, 1, 7) == 3                    # 증조
    assert _depth(lin, 7, 8) == 3                    # 육촌뻘(증조가 같다)
    assert _depth(lin, 5, 7) == 2                    # 이모와 조카(5의 어미 2 = 7의 할미)


def test_pair_depth_is_symmetric_and_unrelated_is_past_depth():
    lin = _family()
    c = lin.chains(np.array([7, 8, 21, 20]))
    d = kn.pair_depth(c)
    assert (d == d.T).all()
    assert d[0, 2] == kn.G + 1 and d[1, 3] == kn.G + 1     # 남
    assert d[2, 3] == 1                                     # 20 → 21


def test_unknown_ancestors_never_match_each_other():
    lin = kn.Lineage()
    c = lin.chains(np.array([1, 2, 3]))              # 셋 다 어미 모름(−1)
    d = kn.pair_depth(c)
    assert d[0, 1] == d[0, 2] == d[1, 2] == kn.G + 1


def test_count_group_is_cumulative_over_generations():
    lin = _family()
    n, rel, known = kn.count_group(lin.chains(np.array([2, 3, 4, 6, 21])))
    # 짝 10: (2,3) 1대 · (2,4) 1대 · (3,6) 1대 · (2,6) 2대 · (3,4) 2대 · (4,6) 2대 · 21과의 넷은 남
    assert n == 10
    assert rel == [3, 6, 6]
    assert known == [5, 2, 0]                        # 어미를 아는 개체 5 · 할미까지 2(4, 6) · 증조까지 0


def test_count_group_of_one_or_zero_has_no_pairs():
    lin = _family()
    assert kn.count_group(lin.chains(np.array([7])))[0] == 0
    assert kn.count_group(lin.chains(np.array([], dtype=np.int64))) == (0, [0, 0, 0], [0, 0, 0])


# ---------------------------------------------------------------- 곁과 대조 원
def test_torus_dist_wraps_both_axes():
    d = kn.torus_dist(np.array([1.0, 50.0]), np.array([99.0, 50.0]), 99.0, 1.0, 100.0, 100.0)
    assert d[0] == pytest.approx(np.hypot(2.0, 2.0))
    assert d[1] == pytest.approx(np.hypot(49.0, 49.0))


def test_pick_centers_only_takes_awake_agents_far_from_every_prey():
    x = np.array([10.0, 60.0, 120.0, 180.0, 200.0])
    y = np.zeros(5) + 100.0
    awake = np.array([True, True, True, False, True])
    prey = np.array([[20.0, 100.0], [150.0, 100.0]])
    # 0번은 사냥감 0에서 10, 1번은 40(문턱은 "보다 먼"이라 탈락), 2번은 30, 3번은 자고, 4번만 50으로 멀다
    for seed in range(5):
        got = kn.pick_centers(x, y, awake, prey, 256.0, 256.0, 40.0, 3, np.random.default_rng(seed))
        assert got.tolist() == [4]


def test_pick_centers_draws_without_replacement_and_is_repeatable():
    rng = np.random.default_rng(3)
    x, y = rng.uniform(0, 500, 200), rng.uniform(0, 500, 200)
    awake = np.ones(200, bool)
    prey = np.array([[250.0, 250.0]])
    a = kn.pick_centers(x, y, awake, prey, 500.0, 500.0, 40.0, 8, np.random.default_rng(11))
    b = kn.pick_centers(x, y, awake, prey, 500.0, 500.0, 40.0, 8, np.random.default_rng(11))
    assert a.tolist() == b.tolist() and len(set(a.tolist())) == 8
    assert (kn.torus_dist(x[a], y[a], 250.0, 250.0, 500.0, 500.0) > 40.0).all()


def test_pick_centers_with_no_prey_or_no_candidate():
    x, y = np.array([5.0]), np.array([5.0])
    assert kn.pick_centers(x, y, np.array([True]), np.zeros((0, 2)), 100.0, 100.0, 40.0, 2,
                           np.random.default_rng(0)).tolist() == [0]
    assert len(kn.pick_centers(x, y, np.array([False]), np.zeros((0, 2)), 100.0, 100.0, 40.0, 2,
                               np.random.default_rng(0))) == 0


def _snap_world():
    """사냥감 하나(100, 100). 곁에 형제 2·3과 남 21(깬 것), 형제 5(자는 것). 멀리 (200, 200) 둘레에 사촌 4·6과 남 20."""
    lin = _family()
    ids = np.array([2, 3, 21, 5, 4, 6, 20, 7])
    x = np.array([100.0, 105.0, 95.0, 101.0, 200.0, 203.0, 198.0, 30.0])
    y = np.array([100.0, 100.0, 104.0, 99.0, 200.0, 200.0, 205.0, 230.0])
    awake = np.array([True, True, True, False, True, True, True, True])
    prey = np.array([[100.0, 100.0]])
    return lin, ids, x, y, awake, prey


def test_snapshot_counts_awake_pairs_near_the_same_prey():
    lin, ids, x, y, awake, prey = _snap_world()
    out = kn.snapshot(x, y, ids, awake, prey, 256.0, 256.0, lin, np.random.default_rng(0), near=16.0, far=40.0,
                      ctrl_mult=0)
    p = out["prey"]
    assert p["groups"] == 1 and p["members"] == 3 and p["pairs"] == 3      # 자는 5는 안 센다
    assert p["rel"] == [1, 1, 1]                                            # (2, 3)만 친척
    assert out["ctrl"]["pairs"] == 0


def test_snapshot_pairs_do_not_cross_prey():
    lin = _family()
    ids = np.array([2, 3])
    x, y = np.array([50.0, 150.0]), np.array([50.0, 150.0])
    prey = np.array([[50.0, 50.0], [150.0, 150.0]])
    out = kn.snapshot(x, y, ids, np.ones(2, bool), prey, 256.0, 256.0, lin, np.random.default_rng(0), ctrl_mult=0)
    assert out["prey"]["groups"] == 2 and out["prey"]["pairs"] == 0        # 형제지만 다른 사냥감 곁


def test_snapshot_control_circles_are_centred_on_far_agents():
    lin, ids, x, y, awake, prey = _snap_world()
    out = kn.snapshot(x, y, ids, awake, prey, 256.0, 256.0, lin, np.random.default_rng(0), near=16.0, far=40.0,
                      ctrl_mult=100)                 # 후보(4·6·20·7)를 다 중심으로 쓴다
    c = out["ctrl"]
    assert c["groups"] == 4
    # 4 · 6 · 20은 서로의 원 안(셋 다 16 안) → 원 셋 × 짝 3, 7은 혼자 → 짝 0
    assert c["members"] == 3 * 3 + 1 and c["pairs"] == 9
    assert c["rel"] == [0, 3, 3]                     # (4, 6) 사촌이 원 셋에서 한 번씩


def test_add_counts_and_ratios():
    a = kn.empty_counts()
    kn.add_counts(a, {"groups": 2, "members": 5, "pairs": 4, "rel": [1, 2, 2], "known": [5, 3, 0]})
    kn.add_counts(a, {"groups": 1, "members": 3, "pairs": 6, "rel": [0, 1, 3], "known": [3, 3, 3]})
    r = kn.ratios(a)
    assert r["pairs"] == 10 and r["r"] == [0.1, 0.3, 0.5]
    assert r["known"] == [1.0, 0.75, 0.375] and r["size_mean"] == pytest.approx(8 / 3)
    assert kn.ratios(kn.empty_counts())["r"] == [None, None, None]         # 짝이 없으면 몫도 없다


# ---------------------------------------------------------------- 갈림길
def _segs(r2, ctrl2=None, r1=0.02, r3=None):
    out = []
    for i, v in enumerate(r2):
        c = v if ctrl2 is None else ctrl2[i]
        out.append({"prey": {"r": [r1, v, v if r3 is None else r3], "pairs": 100},
                    "ctrl": {"r": [r1, c, c], "pairs": 100}})
    return out


def test_verdict_three_branches():
    assert kn.verdict(kn.build_summary(_segs([0.12, 0.13, 0.11, 0.12, 0.14, 0.12])))["branch"] == "넘을 수 있다"
    assert kn.verdict(kn.build_summary(_segs([0.07, 0.08, 0.06, 0.07, 0.07, 0.08])))["branch"] == "턱걸이"
    assert kn.verdict(kn.build_summary(_segs([0.03, 0.02, 0.04, 0.03, 0.03, 0.02])))["branch"] == "안 오름 그대로"


def test_verdict_high_mean_that_does_not_split_is_only_borderline():
    v = kn.verdict(kn.build_summary(_segs([0.36, 0.0, 0.0, 0.36, 0.0, 0.0])))     # 평균 0.12, sd 0.186 → 못 가름
    assert v["branch"] == "턱걸이" and v["r2_split"] is False


def test_verdict_notes_more_kin_near_prey_only_when_difference_splits():
    more = kn.verdict(kn.build_summary(_segs([0.12, 0.13, 0.11, 0.12, 0.14, 0.12], [0.05, 0.06, 0.05, 0.06, 0.05, 0.05])))
    same = kn.verdict(kn.build_summary(_segs([0.12, 0.13, 0.11, 0.12, 0.14, 0.12], [0.12, 0.11, 0.13, 0.12, 0.12, 0.14])))
    assert more["more_near_prey"] is True and same["more_near_prey"] is False


def test_summary_skips_segments_without_pairs():
    segs = _segs([0.12, 0.12, 0.12])
    segs.append({"prey": {"r": [None, None, None], "pairs": 0}, "ctrl": {"r": [0.1, 0.1, 0.1], "pairs": 5}})
    sm = kn.build_summary(segs)
    assert sm["prey"]["r2"]["n"] == 3 and sm["diff"]["r2"]["n"] == 3


# ---------------------------------------------------------------- 작은 세계: 세계를 안 건드린다 · 시작 상태를 뜬다
def _tiny():
    from kkumteul.world import World
    from test_stages import small
    return World(small("ext", prey_enabled=True))


def test_tool_does_not_perturb_the_world_and_saves_start_states(tmp_path):
    from kkumteul import checkpoint as ckpt
    a, b = _tiny(), _tiny()
    a.run(300)                                       # 첫 새끼가 날 만큼 굴린 뒤 시작
    b.run(300)
    start = a.step_no
    out = kn.measure(a, burn=60, seg=40, n_seg=3, every=10, seed=5, save_dir=tmp_path, save_offsets=(0, 60, 100))
    b.run(60 + 3 * 40)
    assert a.step_no == b.step_no and a.state_hash() == b.state_hash()
    assert len(out["segments"]) == 3
    assert all(sg["snaps"] == 4 for sg in out["segments"])
    assert out["saved"] == [start, start + 60, start + 100]
    for st in out["saved"]:
        w, _ = ckpt.load(tmp_path / f"ckpt_{st:012d}.npz")
        assert w.step_no == st
    # 떠 둔 상태에서 이어 돌리면 같은 끝에 닿는다(관문이 쓸 시작 상태)
    w, _ = ckpt.load(tmp_path / f"ckpt_{start + 100:012d}.npz")
    w.run(a.step_no - w.step_no)
    assert w.state_hash() == a.state_hash()


def test_measure_tracks_births_into_the_lineage():
    a = _tiny()
    a.run(300)
    out = kn.measure(a, burn=900, seg=100, n_seg=1, every=10, seed=5)
    assert out["births_seen"] > 0
    assert out["segments"][0]["ctrl"]["known"][0] is None or 0.0 <= out["segments"][0]["ctrl"]["known"][0] <= 1.0
