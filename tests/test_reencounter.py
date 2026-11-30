"""재회와 낯섦의 셈(reencounter) 시험 — 짝 · 만남 · 낯섦 · Δ 뒤 곁 · 해 되짚기 · 일화 · 갈림길은 합성 자료로,
끝에 작은 세계로 "세계를 안 건드린다"와 해 되짚기 비를 본다.

    python3 -m pytest -q tests/test_reencounter.py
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
import reencounter as re_  # noqa: E402

W = H = 200.0
FAR = {1: (10.0, 10.0), 2: (60.0, 10.0), 3: (110.0, 10.0), 4: (160.0, 10.0), 5: (10.0, 100.0), 6: (60.0, 100.0)}


def _snap(tr, step, pos: dict, count=True, asleep=()):
    """pos = {번호: (x, y)} — 산 개체 전부."""
    ids = np.array(sorted(pos), dtype=np.int64)
    x = np.array([pos[i][0] for i in ids.tolist()])
    y = np.array([pos[i][1] for i in ids.tolist()])
    awake = np.array([i not in asleep for i in ids.tolist()])
    tr.snapshot(step, ids, x, y, awake, count=count)


def _tr(**kw):
    return re_.Tracker(W, H, **kw)


def _apart(*ids):
    return {i: FAR[i] for i in ids}


def _together(a, b, rest=(), d=5.0):
    pos = {a: FAR[a], b: (FAR[a][0] + d, FAR[a][1])}
    pos.update({i: FAR[i] for i in rest})
    return pos


# ---------------------------------------------------------------- 짝
def test_pair_key_is_unordered_and_reversible():
    k = re_.pair_key([7, 3], [3, 7])
    assert k[0] == k[1]
    a, b = re_.key_ids(k)
    assert a.tolist() == [3, 3] and b.tolist() == [7, 7]
    with pytest.raises(ValueError):
        re_.pair_key([2 ** 31], [1])


def test_near_pairs_wraps_and_uses_inclusive_radius():
    x = np.array([1.0, 199.0, 17.0, 100.0])
    y = np.array([1.0, 1.0, 1.0, 100.0])
    i, j, d = re_.near_pairs(x, y, W, H, 16.0)
    got = {(int(a), int(b)): float(v) for a, b, v in zip(i, j, d)}
    assert set(got) == {(0, 1), (0, 2)}                  # 0-1은 감겨서 2, 0-2는 꼭 16(포함), 1-2는 18
    assert got[(0, 1)] == pytest.approx(2.0) and got[(0, 2)] == pytest.approx(16.0)
    assert len(re_.near_pairs(x[:1], y[:1], W, H, 16.0)[0]) == 0


def test_related_within_two_generations():
    lin = kn.Lineage()
    lin.add([2, 3, 21], [1, 1, 20])
    lin.add([4, 6], [2, 3])
    lin.add([7, 8], [4, 6])
    ca = lin.chains(np.array([2, 4, 7, 2, 1]))
    cb = lin.chains(np.array([3, 6, 8, 21, 99]))
    assert re_.related(ca, cb).tolist() == [True, True, False, False, False]   # 형제 · 사촌 · 육촌(3대) · 남 · 모름


# ---------------------------------------------------------------- 만남 · 재회
def test_first_meeting_then_continuation_then_reunion():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)              # 시작(둘은 old이지만 아래에서 새 개체로 바꿔 본다)
    tr.old = set()
    _snap(tr, 10, _together(1, 2))                       # 첫 만남
    _snap(tr, 20, _together(1, 2))                       # 이어짐
    _snap(tr, 30, _apart(1, 2))
    _snap(tr, 80, _together(1, 2))                       # 50스텝 만에 — 같은 만남의 이어짐(gap 100 안)
    _snap(tr, 90, _apart(1, 2))
    _snap(tr, 300, _together(1, 2))                      # 210스텝 만에 — 재회
    sg = tr.close_segment()
    assert (sg["first"], sg["reunion"]) == (1, 1)
    assert re_.ratios(sg)["rho"] == pytest.approx(0.5)


def test_gap_boundary_is_exclusive():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.old = set()
    _snap(tr, 10, _together(1, 2))
    _snap(tr, 110, _together(1, 2))                      # 꼭 100스텝 — 이어짐
    _snap(tr, 211, _together(1, 2))                      # 101스텝 — 재회
    sg = tr.close_segment()
    assert (sg["first"], sg["reunion"]) == (1, 1)


def test_history_from_burn_counts_as_reunion_but_burn_events_are_not_counted():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.old = set()
    _snap(tr, 10, _together(1, 2), count=False)          # 예열 안의 첫 만남 — 안 센다
    _snap(tr, 20, _apart(1, 2), count=False)
    _snap(tr, 400, _together(1, 2))                      # 세는 창의 재회
    sg = tr.close_segment()
    assert (sg["first"], sg["reunion"]) == (0, 1)


def test_pairs_alive_at_start_have_unknown_history_but_old_young_pairs_count():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)              # 1 · 2는 시작 때 살아 있었다
    _snap(tr, 10, _together(1, 2, rest=(3,)))            # 1-2: 내력 모름. 3은 새로 태어남
    _snap(tr, 20, {1: FAR[1], 2: FAR[2], 3: (FAR[1][0] + 4.0, FAR[1][1])})   # 1-3: 첫 만남(3의 내력은 다 안다)
    sg = tr.close_segment()
    assert (sg["first"], sg["reunion"], sg["unknown_meet"]) == (1, 0, 1)
    assert sg["nn_unknown"] == 2 and sg["nn_n"] == 2     # 스텝 10의 1 · 2는 빠지고 스텝 20의 1 · 3만


def test_segment_counters_reset_but_history_stays():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.old = set()
    _snap(tr, 10, _together(1, 2))
    a = tr.close_segment()
    _snap(tr, 20, _apart(1, 2))
    _snap(tr, 500, _together(1, 2))
    b = tr.close_segment()
    assert (a["first"], a["reunion"]) == (1, 0) and (b["first"], b["reunion"]) == (0, 1)


def test_rho_is_reunions_over_meetings():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2, 3), count=False)
    tr.old = set()
    for t in (10, 300, 600):                             # 첫 만남 하나 · 재회 둘
        _snap(tr, t, _together(1, 2, rest=(3,)))
        _snap(tr, t + 10, _apart(1, 2, 3))
    sg = tr.close_segment()
    assert (sg["first"], sg["reunion"]) == (1, 2)
    assert re_.ratios(sg)["rho"] == pytest.approx(2 / 3)


# ---------------------------------------------------------------- 낯섦
def test_age_bin_upper_boundary_is_inclusive():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.old = set()
    _snap(tr, 10, _together(1, 2), count=False)
    _snap(tr, 1010, _together(1, 2))                     # 안 지 꼭 1,000 — 가운데 칸
    _snap(tr, 1011, _together(1, 2))                     # 1,001 — 끝 칸
    assert tr.close_segment()["age"] == {"lt100": 0, "100to1000": 2, "gt1000": 2}


@pytest.mark.parametrize("last, n", [(10, 2), (9, 0)])
def test_individual_spread_needs_ten_observations_in_each_of_three_blocks(last, n):
    tr = _tr(block=100)
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.old = set()
    _snap(tr, 10, _together(1, 2), count=False)
    t = 200
    for n_obs in (10, 10, last):                         # 묶음 셋 — 마지막 묶음의 관측이 열이냐 아홉이냐
        for q in range(10):
            _snap(tr, t, _together(1, 2) if q < n_obs else _apart(1, 2))
            t += 10
    assert tr.individual_spread()["n"] == n


def test_novelty_of_nearest_neighbour_and_age_bins():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2, 3), count=False)
    tr.old = set()
    for t in range(10, 1300, 10):                        # 1 · 2가 오래 같이 있다
        _snap(tr, t, _together(1, 2, rest=(3,), d=5.0), count=False)
    tr.close_segment()
    pos = {1: FAR[1], 2: (FAR[1][0] + 5.0, FAR[1][1]), 3: (FAR[1][0] + 8.0, FAR[1][1])}   # 3이 2 곁(3)에 온다
    _snap(tr, 1300, pos)
    sg = tr.close_segment()
    # 1의 가장 가까운 이웃 2(안 지 1,290) · 2의 가장 가까운 이웃 3(방금) · 3의 가장 가까운 이웃 2(방금)
    assert sg["nn_n"] == 3 and sg["nn_novel"] == 2
    assert sg["age"] == {"lt100": 2, "100to1000": 0, "gt1000": 1}
    assert re_.ratios(sg)["u"] == pytest.approx(2 / 3)


def test_novelty_boundary_and_middle_bin():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.old = set()
    _snap(tr, 10, _together(1, 2), count=False)
    _snap(tr, 109, _together(1, 2))                      # 안 지 99 — 낯섦
    _snap(tr, 110, _together(1, 2))                      # 안 지 100 — 낯익음
    sg = tr.close_segment()
    assert sg["nn_n"] == 4 and sg["nn_novel"] == 2
    assert sg["age"] == {"lt100": 2, "100to1000": 2, "gt1000": 0}


def test_sleepers_are_neighbours_but_not_subjects_and_loners_are_skipped():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2, 3), count=False)
    tr.old = set()
    _snap(tr, 10, _together(1, 2, rest=(3,)), asleep=(2,))
    sg = tr.close_segment()
    assert sg["nn_n"] == 1                               # 깬 1만 — 자는 2는 대상이 아니고 3은 곁에 아무도 없다


def test_kin_share_of_novel_and_familiar_neighbours():
    lin = kn.Lineage()
    lin.add([2, 3], [1, 1])                              # 2 · 3은 형제, 4는 남
    tr = _tr(lineage=lin)
    _snap(tr, 0, _apart(2, 3, 4), count=False)
    tr.old = set()
    for t in range(10, 300, 10):
        _snap(tr, t, _together(2, 3, rest=(4,)), count=False)
    pos = {2: FAR[2], 3: (FAR[2][0] + 5.0, FAR[2][1]), 4: (FAR[2][0] - 3.0, FAR[2][1])}   # 4가 2 곁에
    _snap(tr, 300, pos)
    sg = tr.close_segment()
    # 2 → 4(낯선 · 남) · 3 → 2(낯익은 · 형제) · 4 → 2(낯선 · 남)
    assert sg["kin"] == {"novel": [0, 2], "fam": [1, 1]}
    assert sg["kin_known"] == [2, 3]                     # 2 · 3은 어미를 알고 4는 모른다
    r = re_.ratios(sg)
    assert r["kin_gap"] == pytest.approx(1.0)


def test_individual_spread_separates_constant_from_changing_individuals():
    tr = _tr(block=100)
    _snap(tr, 0, _apart(1, 2, 3, 4, 5, 6), count=False)
    tr.old = set()
    for t in range(10, 200, 10):                         # 1 · 2는 예열에서 이미 낯익다(안 지 100 넘음)
        _snap(tr, t, _together(1, 2, rest=(3, 4, 5, 6)), count=False)
    t = 200
    for blk in range(4):
        for q in range(10):
            pos = _together(1, 2, rest=(5, 6))
            if blk % 2 == 0:                             # 3 · 4는 짝수 묶음에만 처음 보는 새 얼굴과 붙는다
                pos[300 + blk] = (FAR[3][0] + 4.0, FAR[3][1])
                pos[3] = FAR[3]
                pos[400 + blk] = (FAR[4][0] + 4.0, FAR[4][1])
                pos[4] = FAR[4]
            else:
                pos[3], pos[4] = FAR[3], (FAR[3][0] + 4.0, FAR[3][1])
            _snap(tr, t, pos)
            t += 10
    sp = tr.individual_spread()
    assert sp["n"] == 4                                  # 1 · 2(늘 낯익음) · 3 · 4(묶음마다 바뀜) — 새 얼굴은 묶음이 모자람
    # 1 · 2는 묶음마다 0 · 3 · 4는 [1, 1, 1, 0](첫 세 묶음은 새 얼굴, 넷째 묶음은 둘째 묶음에 만난 서로) → sd 0.5
    assert sp["within_sd_mean"] == pytest.approx(0.25) and sp["always_0_or_1"] == pytest.approx(0.5)
    assert sp["mean"] == pytest.approx(0.375)


# ---------------------------------------------------------------- Δ 뒤 곁 · 우연 · 아는 얼굴
def test_w_delta_counts_pairs_still_near_among_pairs_both_alive():
    tr = _tr(deltas=(10, 100))
    _snap(tr, 0, _apart(1, 2, 3, 4), count=False)
    tr.old = set()
    pos = {1: FAR[1], 2: (FAR[1][0] + 5.0, FAR[1][1]), 3: FAR[3], 4: (FAR[3][0] + 5.0, FAR[3][1])}
    _snap(tr, 100, pos)                                  # 곁: 1-2 · 3-4
    for t in range(110, 200, 10):
        _snap(tr, t, _apart(1, 2, 3, 4), count=False)
    tr.close_segment()
    _snap(tr, 200, {1: FAR[1], 2: (FAR[1][0] + 5.0, FAR[1][1]), 3: FAR[3]})   # 4는 죽음 · 1-2는 곁
    sg = tr.close_segment()
    assert sg["w"][100] == [1, 1]                        # 3-4는 분모에서 빠진다
    assert sg["w"][10] == [0, 0]                         # 스텝 190에는 곁 짝이 없었다
    assert re_.ratios(sg)["w_big_over_c"] == pytest.approx(3.0)   # 가장 긴 Δ(100)의 w 1.0 ÷ c(곁 짝 1 / 가능한 짝 3)


def test_w_delta_zero_when_pair_drifted_apart():
    tr = _tr(deltas=(10,))
    _snap(tr, 0, _apart(1, 2), count=False)
    _snap(tr, 10, _together(1, 2))
    _snap(tr, 20, _apart(1, 2))
    assert tr.close_segment()["w"][10] == [0, 1]


def test_chance_and_kappa():
    tr = _tr(kappa_every=100)
    _snap(tr, 0, _apart(1, 2, 3, 4), count=False)
    tr.old = set()
    _snap(tr, 90, _together(1, 2, rest=(3, 4)))
    _snap(tr, 100, _apart(1, 2, 3, 4))                   # 곁 짝 0 · 아는 짝 1(1-2) / 가능한 짝 6
    sg = tr.close_segment()
    assert sg["c"] == [1, 12] and sg["kappa"] == [1, 6]
    r = re_.ratios(sg)
    assert r["c"] == pytest.approx(1 / 12) and r["kappa"] == pytest.approx(1 / 6) and r["near_mean"] == pytest.approx(0.25)


def test_kappa_and_pruning_run_when_steps_are_not_multiples_of_the_period():
    tr = _tr(kappa_every=100)
    _snap(tr, 57, _apart(1, 2, 3, 4), count=False)       # world4 체크포인트처럼 끝자리가 어긋난 스텝
    tr.old = set()
    _snap(tr, 147, _together(1, 2, rest=(3, 4)))         # 90스텝 — 아직
    _snap(tr, 157, _apart(1, 3, 4))                      # 100스텝 — 센다(2는 죽어 1-2 짝이 치워진다)
    sg = tr.close_segment()
    assert sg["kappa"] == [0, 3] and tr.pairs == {}
    _snap(tr, 247, _apart(1, 3, 4))
    assert tr.close_segment()["kappa"] == [0, 0]         # 157에서 90스텝 — 아직
    _snap(tr, 257, _apart(1, 3, 4))
    assert tr.close_segment()["kappa"] == [0, 3]


def test_dead_pairs_are_pruned_and_lifetime_faces_are_closed():
    tr = _tr(kappa_every=100)
    _snap(tr, 0, _apart(1), count=False)
    _snap(tr, 10, _together(2, 3, rest=(1, 4)))          # 2 · 3 · 4는 도구 안에서 태어남
    _snap(tr, 20, _apart(1, 2, 3, 4))
    _snap(tr, 300, _together(2, 3, rest=(1, 4)))         # 2-3 재회
    _snap(tr, 310, {2: FAR[2], 4: (FAR[2][0] + 5.0, FAR[2][1]), 3: FAR[3], 1: FAR[1]})   # 2-4 첫 만남
    _snap(tr, 400, _apart(1, 3, 4))                      # 2가 죽음
    sg = tr.close_segment()
    assert sg["life"] == {"n": 1, "faces": 2, "refaces": 1}
    assert all(2 not in re_.key_ids(np.array([k]))[0].tolist() + re_.key_ids(np.array([k]))[1].tolist() for k in tr.pairs)
    assert re_.ratios(sg)["life"]["reface_share"] == pytest.approx(0.5)


def test_a_face_met_three_times_is_one_reface():
    tr = _tr(kappa_every=100)
    _snap(tr, 0, _apart(1), count=False)
    for t in (10, 300, 600):                             # 2-3: 첫 만남 뒤 재회 둘 — 다시 만난 얼굴은 하나다
        _snap(tr, t, _together(2, 3, rest=(1,)))
        _snap(tr, t + 10, _apart(1, 2, 3))
    _snap(tr, 700, _apart(1, 3))                         # 2가 죽음
    assert tr.close_segment()["life"] == {"n": 1, "faces": 1, "refaces": 1}


def test_lifetime_of_individuals_alive_at_start_is_not_counted():
    tr = _tr()
    _snap(tr, 0, _apart(1, 2), count=False)
    _snap(tr, 10, _together(1, 2))
    _snap(tr, 20, _apart(2))
    assert tr.close_segment()["life"]["n"] == 0


# ---------------------------------------------------------------- 해
def test_find_hits_pairs_attacker_with_nearest_touching_marked_victim():
    ids = np.array([11, 12, 13, 14])
    x = np.array([10.0, 11.5, 12.4, 50.0])
    y = np.array([10.0, 10.0, 10.0, 50.0])
    touch = np.array([0.0, 2.0, 1.0, 2.0])
    on = np.array([True, False, True, True])
    # 11의 가장 가까운 닿은 이웃 12(맞음) → 해. 13의 가장 가까운 이웃 12(0.9) → 해. 14는 닿은 이웃이 없다
    assert sorted(re_.find_hits(ids, x, y, touch, on, W, H, 2.5)) == [(11, 12), (13, 12)]


def test_find_hits_needs_mark_and_reach_and_attack():
    ids = np.array([1, 2])
    x, y = np.array([10.0, 12.0]), np.array([10.0, 10.0])
    assert re_.find_hits(ids, x, y, np.array([0.0, 1.0]), np.array([True, False]), W, H, 2.5) == []      # 표시 없음
    assert re_.find_hits(ids, x, y, np.array([0.0, 2.0]), np.array([False, False]), W, H, 2.5) == []     # 공격 안 함
    assert re_.find_hits(ids, np.array([10.0, 12.5]), y, np.array([0.0, 2.0]), np.array([True, False]), W, H, 2.5) == []
    assert re_.find_hits(ids, np.array([199.5, 1.0]), y, np.array([0.0, 2.0]), np.array([True, False]), W, H, 2.5) == [(1, 2)]


def test_attack_time_slots_drop_newborns_and_keep_the_killed_and_the_old():
    dt = np.dtype([("id", "<i8"), ("cause", "<i4")])
    idx0 = np.array([0, 1, 2, 3, 4, 6])                  # 스텝 앞에 산 칸(5번 칸은 비어 있었다)
    ids0 = np.array([10, 11, 12, 13, 14, 16])
    # 스텝 끝: 11은 맞아 죽고(칸 그대로) · 12는 굶어 죽고 · 13은 늙어 죽고 · 14는 맞아 죽었는데 칸이 새 개체 20에게 넘어감 · 5번 칸에 새 개체 21
    alive = np.array([True, False, False, False, True, True, True])
    ids = np.array([10, 11, 12, 13, 20, 21, 16])
    deaths = np.array([(11, 4), (12, 0), (13, 1), (14, 4)], dtype=dt)
    slots, lost = re_.attack_time_slots(idx0, ids0, alive, ids, deaths, (4, 1))
    assert slots.tolist() == [0, 1, 3, 6] and lost == 1  # 산 10 · 16 + 맞아 죽은 11 + 늙어 죽은 13. 새 개체 20 · 21과 굶은 12는 없다
    slots, lost = re_.attack_time_slots(idx0, ids0, alive, ids, deaths[:0], (4, 1))
    assert slots.tolist() == [0, 6] and lost == 0


def test_w_act_and_touch_control():
    tr = _tr(deltas=(100,), touch=2.5)
    _snap(tr, 0, _apart(1, 2, 3, 4, 5, 6), count=False)
    tr.hit(95, 1, 2)
    pos = _apart(1, 2, 3, 4, 5, 6)
    pos[2] = (FAR[1][0] + 2.0, FAR[1][1])                # 1-2 닿음 + 해
    pos[4] = (FAR[3][0] + 2.0, FAR[3][1])                # 3-4 닿음 · 해 없음
    pos[6] = (FAR[5][0] + 9.0, FAR[5][1])                # 5-6 곁이나 안 닿음
    _snap(tr, 100, pos)
    for t in range(110, 200, 10):
        _snap(tr, t, _apart(1, 2, 3, 4, 5, 6))
    tr.close_segment()
    pos = _apart(1, 2, 3, 4, 5, 6)
    pos[2] = (FAR[1][0] + 9.0, FAR[1][1])                # 해 짝은 100스텝 뒤에도 곁
    _snap(tr, 200, pos)
    sg = tr.close_segment()
    assert sg["w_act"][100] == [1, 1] and sg["w_touch"][100] == [0, 1] and sg["w"][100] == [1, 3]
    r = re_.ratios(sg)
    assert r["rho_act"] == pytest.approx(1.0) and r["rho_act_minus_touch"] == pytest.approx(1.0)
    assert r["rho_act_minus_c"] == pytest.approx(1.0 - 1.0 / 15.0)


def test_hits_between_snapshots_only_mark_the_next_snapshot():
    tr = _tr(deltas=(10,))
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.hit(5, 1, 2)
    _snap(tr, 10, _together(1, 2, d=2.0))
    _snap(tr, 20, _together(1, 2, d=2.0))                # 스텝 10의 해 짝 → 곁. 스텝 10~20에는 해 없음
    _snap(tr, 30, _together(1, 2, d=2.0))
    sg = tr.close_segment()
    assert sg["w_act"][10] == [1, 1] and sg["w_touch"][10] == [1, 1]


def test_episode_rehit_and_retaliation_close_after_window():
    tr = _tr(episode=1000)
    _snap(tr, 0, _apart(1, 2, 3, 4), count=False)
    tr.hit(10, 1, 2)                                     # 일화 (1 → 2)
    tr.hit(50, 1, 2)                                     # gap 안 — 다시 침 아님
    tr.hit(200, 1, 2)                                    # 다시 침
    tr.hit(300, 3, 4)                                    # 일화 (3 → 4)
    tr.hit(400, 4, 3)                                    # 맞받아침 + 새 일화 (4 → 3)
    _snap(tr, 1000, _apart(1, 2, 3, 4))                  # 아직 아무 일화도 안 닫힘(닫힘 1,010)
    assert tr.close_segment()["ep"]["n"] == 0
    _snap(tr, 1010, _apart(1, 3, 4))                     # (1 → 2) 닫힘 — 2는 죽음
    sg = tr.close_segment()
    assert sg["ep"] == {"n": 1, "rehit": 1, "retal": 0, "alive": 0, "alive_rehit": 0, "alive_retal": 0}
    _snap(tr, 1400, _apart(1, 3, 4))
    sg = tr.close_segment()
    assert sg["ep"] == {"n": 2, "rehit": 0, "retal": 1, "alive": 2, "alive_rehit": 0, "alive_retal": 1}
    assert not tr.eps and not tr.epq


@pytest.mark.parametrize("again, rehit", [(50, 0), (110, 0), (111, 1)])
def test_rehit_needs_more_than_the_gap_since_the_first_hit(again, rehit):
    tr = _tr(episode=1000)
    _snap(tr, 0, _apart(1, 2), count=False)
    tr.hit(10, 1, 2)
    tr.hit(again, 1, 2)                                  # 처음 친 때부터 100스텝까지는 같은 다툼
    _snap(tr, 1010, _apart(1, 2))
    assert tr.close_segment()["ep"]["rehit"] == rehit


def test_hit_counts_only_when_counting_and_ignores_self():
    tr = _tr()
    tr.hit(1, 1, 1)
    tr.hit(2, 1, 2, count=False)
    tr.hit(3, 1, 2)
    assert tr.seg["hits"] == 1 and len(tr.hbuf) == 1


# ---------------------------------------------------------------- 갈림길
def _segs(rho, u, w_over_c=10.0, kin_gap=0.0, act=None):
    out = []
    for i, (r, v) in enumerate(zip(rho, u)):
        sg = {"rho": r, "u": v, "c": 0.01, "kappa": 0.1, "near_mean": 5.0, "pop_mean": 1000.0, "rho_over_kappa": r / 0.1,
              "w_big_over_c": w_over_c, "rho_act": None, "rho_act_over_c": None, "kin_novel": 0.1, "kin_fam": 0.1 + kin_gap,
              "kin_gap": kin_gap, "kin_known": 0.9, "meets": 100, "nn_n": 100, "hits": 0, "rho_act_minus_c": None if act is None else act[i],
              "rho_act_minus_touch": None, "w": {"1000": 0.1}, "w_act": {"1000": None}, "w_touch": {"1000": None},
              "age": {b: 0.3 for b in re_.AGE_BINS}, "ep": {"n": 0}, "life": {"n": 0}}
        out.append(sg)
    return out


def _v(rho, u, **kw):
    hm = kw.pop("hit_match", None)
    return re_.verdict(re_.build_summary(_segs(rho, u, **kw)), 6, hm)


SIX = lambda v, e=0.01: [v - e, v + e, v, v - e, v + e, v]   # noqa: E731


def test_verdict_p41_three_branches():
    assert _v(SIX(0.7), SIX(0.5))["p41"] == "이웃이 이미 붙박이다"
    assert _v(SIX(0.3), SIX(0.5))["p41"] == "반쯤 붙박이"
    assert _v(SIX(0.05), SIX(0.5))["p41"] == "이웃이 흘러간다"


def test_verdict_p41_sessile_needs_w_over_c():
    v = _v(SIX(0.7), SIX(0.5), w_over_c=3.0)
    assert v["p41"] == "반쯤 붙박이" and "작은 무리라 다 아는 얼굴" in v["notes"]


def test_verdict_p41_straddle_goes_to_the_middle():
    v = _v(SIX(0.52, 0.05), SIX(0.5))                    # 평균 0.52, sd 약 0.045 → 0.5를 걸침
    assert v["p41"] == "반쯤 붙박이" and "ρ가 문턱에 걸침" in v["notes"]
    v = _v(SIX(0.09, 0.02), SIX(0.5))
    assert v["p41"] == "반쯤 붙박이" and "ρ가 문턱에 걸침" in v["notes"]


def test_verdict_p44_branches_and_kin_overlap():
    assert _v(SIX(0.3), SIX(0.5))["p44"] == "낯섦이 갈린다"
    assert _v(SIX(0.3), SIX(0.5), kin_gap=0.6)["p44"] == "낯섦이 갈리나 혈연 입력과 겹친다"
    assert _v(SIX(0.3), SIX(0.05))["p44"] == "낯섦은 거의 상수다"
    assert _v(SIX(0.3), SIX(0.95))["p44"] == "낯섦은 거의 상수다"
    v = _v(SIX(0.3), SIX(0.19, 0.02))
    assert v["p44"] == "낯섦이 갈린다" and "u가 문턱에 걸침" in v["notes"]
    v = _v(SIX(0.3), SIX(0.81, 0.02))
    assert v["p44"] == "낯섦이 갈린다" and "u가 문턱에 걸침" in v["notes"]


def test_verdict_missing_segment_is_no_count():
    segs = _segs(SIX(0.3), SIX(0.5))
    segs[2]["rho"] = None
    v = re_.verdict(re_.build_summary(segs), 6, None)
    assert v["p41"] == "셈 없음" and v["p44"] == "셈 없음"


def test_verdict_act_words():
    assert _v(SIX(0.3), SIX(0.5))["act"] == "해 없음(공격이 꺼진 세계)"
    assert _v(SIX(0.3), SIX(0.5), act=SIX(0.2), hit_match=0.9)["act"] == "도구 깨짐 — 해 짝을 못 되짚음"
    assert _v(SIX(0.3), SIX(0.5), act=SIX(0.2), hit_match=1.0)["act"] == "해 준 상대를 다시 만난다"
    assert _v(SIX(0.3), SIX(0.5), act=SIX(0.002, 0.01), hit_match=1.0)["act"].startswith("되갚을 기회가 없다")
    assert _v(SIX(0.3), SIX(0.5), act=SIX(-0.2), hit_match=1.0)["act"].startswith("되갚을 기회가 없다")
    assert any("음으로 가름" in n for n in _v(SIX(0.3), SIX(0.5), act=SIX(-0.2), hit_match=1.0)["notes"])
    assert _v(SIX(0.3), SIX(0.5), hit_match=1.0)["act"] == "셈 없음"


# ---------------------------------------------------------------- 작은 세계
def _tiny(**kw):
    from kkumteul.world import World
    from test_stages import small
    return World(small("ext", **kw))


def test_tool_does_not_perturb_the_world():
    a, b = _tiny(), _tiny()
    a.run(300)
    b.run(300)
    out = re_.measure(a, burn=60, seg=40, n_seg=3, every=10)
    b.run(60 + 3 * 40)
    assert a.step_no == b.step_no and a.state_hash() == b.state_hash()
    assert len(out["segments"]) == 3 and all(sg["snaps"] == 4 for sg in out["segments"])
    assert out["harm"] is False and out["hit_match"] is None
    assert any((sg["kin_known"] or 0.0) > 0.0 for sg in out["segments"])   # 도구가 출생을 받아 계보를 쌓는다
    sm = re_.build_summary(out["segments"])
    re_.verdict(sm, 3, None)
    re_.print_summary(out, sm, re_.verdict(sm, 3, None), out=open("/dev/null", "w"))


def test_hit_reconstruction_matches_engine_counter_in_a_conflict_world():
    a, b = _tiny(conflict_enabled=True), _tiny(conflict_enabled=True)
    a.s.bout[:, 8] = 2.0                                 # 공격 출력의 편향을 올려 맞힘이 나오게 한다(두 세계 똑같이)
    b.s.bout[:, 8] = 2.0
    a.run(200)
    b.run(200)
    out = re_.measure(a, burn=50, seg=100, n_seg=2, every=10)
    b.run(250)
    assert a.state_hash() == b.state_hash()
    assert out["harm"] is True and out["hits_engine"] > 50
    assert 0.9 <= out["hit_match"] <= 1.1
    assert sum(sg["hits"] for sg in out["segments"]) == out["hits_found"]


class _SaysPrey:
    """설정의 prey_enabled만 켜진 것처럼 읽히는 세계 껍데기(세계는 그대로 돈다)."""

    def __init__(self, world):
        self.__dict__["_w"] = world

    def __getattr__(self, name):
        if name == "cfg":
            cfg = self._w.cfg
            return type("Cfg", (), {"__getattr__": lambda _, k: True if k == "prey_enabled" else getattr(cfg, k)})()
        return getattr(self._w, name)


def test_prey_world_is_not_read_as_a_harm_world():
    """사냥감 세계의 맞은 표시는 사냥감의 반격이다 — 공격 설정이 켜져 있어도 해를 안 센다."""
    a = _tiny(conflict_enabled=True)
    a.s.bout[:, 8] = 2.0
    a.run(50)
    out = re_.measure(_SaysPrey(a), burn=10, seg=20, n_seg=1, every=10)
    assert out["harm"] is False and out["hit_match"] is None and out["hits_found"] == 0


def _impulse_world(length, p=0.2, bias=-5.0):
    """해 세계(`n-w-…-meas-a`)의 꼴: 공격 물리 + 떨리는 손 + 규범은 계수기만. bias < 0이면 자발 공격이 거의 없다."""
    w = _tiny(conflict_enabled=True, norm_measure=True, norm_impulse=p, norm_impulse_len=length)
    w.s.bout[:, 8] = bias
    w.run(200)
    return w


@pytest.mark.parametrize("length", [1, 5])
def test_hit_reconstruction_follows_impulse_hits(length, monkeypatch):
    """맞힘이 거의 다 떨리는 손(충동)에서 나오는 세계 — 도구가 충동 구간을 엔진과 같은 스텝 · 같은 번호로 되짚는가.
    구간 길이 1은 스텝이 하나만 어긋나도 비가 무너지는 꼴이다."""
    from kkumteul import stages as st
    a, b = _impulse_world(length), _impulse_world(length)
    out = re_.measure(a, burn=50, seg=100, n_seg=2, every=10)
    b.run(250)
    assert a.state_hash() == b.state_hash()
    assert out["harm"] is True and out["hits_engine"] > 50
    assert 0.97 <= out["hit_match"] <= 1.03              # 본 실행의 문턱(0.95~1.05)보다 좁게 — 죽은 개체 · 새 개체를 가린 뒤의 값
    # 도구의 충동 조회를 끄면(자발 공격만 보면) 되짚기가 무너져야 한다 — 위의 비가 충동 길로 나온 값이라는 확인
    c = _impulse_world(length)
    monkeypatch.setattr(st, "_impulse_on", lambda *a_: False)
    blind = re_.measure(c, burn=50, seg=100, n_seg=2, every=10)
    assert blind["hits_engine"] == out["hits_engine"] and blind["hit_match"] < 0.5
    # 스텝을 하나 밀어 조회해도 무너져야 한다(길이 1에서는 우연 수준, 5에서는 구간 경계만큼)
    monkeypatch.undo()
    real = st._impulse_on
    d = _impulse_world(length)
    monkeypatch.setattr(st, "_impulse_on", lambda seed, t, aid, L, p: real(seed, t + 1, aid, L, p))
    shifted = re_.measure(d, burn=50, seg=100, n_seg=2, every=10)
    assert shifted["hit_match"] < out["hit_match"] - (0.4 if length == 1 else 0.05)


def test_hit_reconstruction_with_voluntary_and_impulse_attacks_mixed():
    """자발 공격(뇌 출력)과 충동이 섞인 세계 — 실제 해 세계의 충동 세기(0.015 · 길이 5)."""
    a = _impulse_world(5, p=0.015, bias=2.0)
    out = re_.measure(a, burn=50, seg=100, n_seg=2, every=10)
    assert out["hits_engine"] > 50 and 0.9 <= out["hit_match"] <= 1.1
