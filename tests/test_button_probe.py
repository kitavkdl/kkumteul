"""쾌락 버튼 시제품(button_probe)의 자리·방문·판정 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_button_probe.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import button_probe as bp  # noqa: E402


def test_in_zones_wraps_around_the_world_edge():
    cx, cy = np.array([2.0]), np.array([50.0])
    x = np.array([98.0, 10.0, 2.0, 60.0])
    y = np.array([50.0, 50.0, 55.1, 50.0])
    assert bp.in_zones(x, y, cx, cy, 5.0, 100.0, 100.0).tolist() == [True, False, False, False]


def test_pick_zones_keeps_separation_and_is_seeded():
    a = bp.pick_zones(np.random.default_rng(3), 16, 20.0, 60.0, 512.0, 512.0)
    b = bp.pick_zones(np.random.default_rng(3), 16, 20.0, 60.0, 512.0, 512.0)
    assert np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1])
    for i in range(16):
        for j in range(i):
            d = math.hypot(bp._wrap(a[0][i] - a[0][j], 512.0), bp._wrap(a[1][i] - a[1][j], 512.0))
            assert d > 60.0
    with pytest.raises(ValueError):
        bp.pick_zones(np.random.default_rng(3), 50, 20.0, 200.0, 512.0, 512.0, tries=500)


def test_visits_drop_censored_and_count_deaths():
    v = bp.Visits(4)
    alive = np.array([True, True, True, True])
    ids = np.array([1, 2, 3, 4])
    # 시작: 0번은 이미 안(잘린 방문), 나머지는 밖
    v.start(np.array([True, False, False, False]), alive, ids)
    v.update(1, np.array([True, True, False, False]), alive, ids)      # 1번이 들어옴
    v.update(2, np.array([False, True, True, False]), alive, ids)      # 0번 나감(잘린 방문 — 안 셈), 2번 들어옴
    v.update(5, np.array([False, False, True, False]), alive, ids)     # 1번 나감: 길이 4
    ids2 = np.array([1, 2, 9, 4])                                      # 2번 자리의 개체가 죽고 새 개체가 그 자리에
    v.update(6, np.array([False, False, True, False]), alive, ids2)
    v.update(8, np.array([False, False, False, False]), alive, ids2)   # 새 개체 나감: 길이 2
    assert v.lengths == [4, 2]
    assert v.deaths_in == 1


def _arm(occ, visit=100.0, pop=1000, dopa=0.0):
    mean = {w: {s: {f: (dopa if f == "dopa" and s == "in" else 0.1) for f in bp.FIELDS} for s in ("in", "out")}
            for w in bp.WINDOWS}
    return {"occ": {"early": occ, "steady": occ}, "visit_mean": visit, "pop_end": pop, "deaths_in_per_kstep": 1.0,
            "mean": mean}


def test_summarize_verdicts_follow_the_two_sd_rule():
    pulled = [{"S": _arm(0.070), "Z": _arm(0.070 * math.exp(0.20 + 0.01 * i))} for i in range(6)]
    out = bp.summarize(pulled)
    assert out["verdict"] == "끌린다"
    assert out["ZvS"]["lnocc_steady"]["mean"] == pytest.approx(0.225)
    assert "learn_share" not in out
    noisy = [{"S": _arm(0.070), "Z": _arm(0.070 * math.exp(d))} for d in (0.2, -0.1, 0.15, -0.2, 0.1, 0.05)]
    assert bp.summarize(noisy)["verdict"] == "가를 수 없음"
    avoid = [{"S": _arm(0.070), "Z": _arm(0.070 * math.exp(-0.20 - 0.01 * i))} for i in range(6)]
    assert bp.summarize(avoid)["verdict"] == "피한다"


def test_learning_share_is_difference_of_paired_contrasts():
    reps = [{"S": _arm(0.07), "Z": _arm(0.07 * math.exp(0.1)), "Se": _arm(0.06),
             "Ze": _arm(0.06 * math.exp(0.3 + 0.01 * i))} for i in range(4)]
    out = bp.summarize(reps)
    assert out["learn_share"]["lnocc_steady"]["mean"] == pytest.approx(0.2 + 0.015)
    assert out["SevS"]["lnocc_steady"]["mean"] == pytest.approx(math.log(0.06 / 0.07))


# ---- button_evolve: 체크무늬 버튼 자리 ----
import button_evolve as be  # noqa: E402


def test_checker_zone_covers_half_and_has_no_seam_on_the_torus():
    g = np.random.default_rng(0)
    x, y = g.uniform(0, 512, 200_000), g.uniform(0, 512, 200_000)
    ox, oy = be.pattern_offset(8100, 3, 64.0)
    z = be.checker_zone(x, y, ox, oy, 64.0)
    assert abs(z.mean() - 0.5) < 0.01
    # 세계 크기(512)가 2 × cell의 배수라 한 바퀴 돌아도 같은 칸
    assert np.array_equal(z, be.checker_zone(x + 512.0, y - 512.0, ox, oy, 64.0))
    # 한 칸(64) 옆은 반대 칸
    assert np.array_equal(z, ~be.checker_zone(x + 64.0, y, ox, oy, 64.0))


def test_pattern_offset_depends_on_seed_and_epoch_only():
    assert be.pattern_offset(8100, 3, 64.0) == be.pattern_offset(8100, 3, 64.0)
    assert be.pattern_offset(8100, 3, 64.0) != be.pattern_offset(8100, 4, 64.0)
    assert be.pattern_offset(8100, 3, 64.0) != be.pattern_offset(8101, 3, 64.0)
    ox, oy = be.pattern_offset(8100, 3, 64.0)
    assert 0.0 <= ox < 128.0 and 0.0 <= oy < 128.0


# --- 체크무늬 탐침(--zone checker): 버튼 세계와 같은 꼴의 자리 ---

def test_make_zone_circles_is_the_old_seeded_circles():
    w = h = 512.0
    inz, info = bp.make_zone("circles", 7, w, h, k=16, r=20.0, sep=60.0, cell=64.0)
    cx, cy = bp.pick_zones(np.random.default_rng(7), 16, 20.0, 60.0, w, h)
    g = np.random.default_rng(1)
    x, y = g.uniform(0, w, 500), g.uniform(0, h, 500)
    assert np.array_equal(inz(x, y), bp.in_zones(x, y, cx, cy, 20.0, w, h))
    assert info["k"] == 16 and np.isclose(info["area_frac"], 16 * math.pi * 400 / (w * h))


def test_make_zone_checker_matches_the_button_world_pattern():
    w = h = 512.0
    inz, info = bp.make_zone("checker", 7, w, h, k=16, r=20.0, sep=60.0, cell=64.0)
    ox, oy = be.pattern_offset(7, 0, 64.0)
    g = np.random.default_rng(2)
    x, y = g.uniform(0, w, 20000), g.uniform(0, h, 20000)
    m = inz(x, y)
    assert np.array_equal(m, be.checker_zone(x, y, ox, oy, 64.0))
    assert abs(m.mean() - 0.5) < 0.02 and info == {"kind": "checker", "cell": 64.0, "area_frac": 0.5}
    other, _ = bp.make_zone("checker", 8, w, h, k=16, r=20.0, sep=60.0, cell=64.0)
    assert not np.array_equal(other(x, y), m)        # 씨앗이 다르면 무늬가 밀린다


def test_make_zone_checker_refuses_a_world_with_a_seam():
    with pytest.raises(ValueError):
        bp.make_zone("checker", 7, 500.0, 512.0, k=16, r=20.0, sep=60.0, cell=64.0)
    with pytest.raises(ValueError):
        bp.make_zone("squares", 7, 512.0, 512.0, k=16, r=20.0, sep=60.0, cell=64.0)
