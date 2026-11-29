"""자연 끼니 앞뒤의 추력 변화(meal_response)의 고르기·셈·요약 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_meal_response.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import meal_response as mr  # noqa: E402


def test_pick_takes_awake_first_meals_and_matching_non_eaters():
    alive = np.array([True, True, True, True, True, False, True])
    asleep = np.array([0.0, 0.0, 3.0, 0.0, 0.0, 0.0, 0.0])
    energy = np.array([1.0, 1.0, 1.0, 1.0, 0.0, 1.0, 1.0])
    ate = np.array([1.0, 0.0, 1.0, 1.0, 1.0, 1.0, 0.0])
    ate_prev = np.array([0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0])
    ids = np.array([1, 2, 3, 4, 5, 6, 70])
    ids_prev = np.array([1, 2, 3, 4, 5, 6, 7])
    eat, ctl = mr.pick(alive, asleep, energy, ate, ate_prev, ids, ids_prev)
    # 0: 첫 끼니 · 1: 안 먹음 · 2: 자는 중 · 3: 앞 스텝에도 먹음 · 4: 에너지 0 · 5: 죽음 · 6: 앞 스텝과 다른 개체(갓 남)
    assert eat.tolist() == [True, False, False, False, False, False, False]
    assert ctl.tolist() == [False, True, False, False, False, False, False]


def test_tally_reads_the_next_step_only_for_the_same_living_individual():
    t = mr.Tally()
    eat = np.array([True, True, False, False, True])
    ctl = np.array([False, False, True, True, False])
    thr0 = np.array([0.5, 0.4, 0.3, 0.2, 0.9])
    ids0 = np.array([1, 2, 3, 4, 5])
    alive1 = np.array([True, True, True, False, True])
    ids1 = np.array([1, 2, 3, 4, 99])                  # 4번 자리는 죽고 새 개체가 들어옴
    thr1 = np.array([0.1, 0.2, 0.3, 0.7, 0.8])
    t.add(eat, ctl, thr0, ids0, alive1, ids1, thr1)
    out = t.result()
    assert out["n_eat"] == 2 and out["n_ctl"] == 1
    assert out["eat0"] == pytest.approx(0.45) and out["eat1"] == pytest.approx(0.15)
    assert out["ctl0"] == pytest.approx(0.3) and out["ctl1"] == pytest.approx(0.3)
    assert out["R"] == pytest.approx(0.15 - 0.3)
    assert out["D"] == pytest.approx((0.15 - 0.45) - (0.3 - 0.3))


def test_tally_accumulates_over_steps_weighting_by_individuals():
    t = mr.Tally()
    one = np.array([True])
    none = np.array([False])
    for thr1 in (0.0, 0.0, 0.6):
        t.add(one, none, np.array([1.0]), np.array([1]), np.array([True]), np.array([1]), np.array([thr1]))
    t.add(np.array([False, False]), np.array([True, True]), np.array([0.2, 0.4]), np.array([1, 2]),
          np.array([True, True]), np.array([1, 2]), np.array([0.2, 0.4]))
    out = t.result()
    assert out["n_eat"] == 3 and out["eat1"] == pytest.approx(0.2)
    assert out["D"] == pytest.approx((0.2 - 1.0) - 0.0)


def test_tally_without_events_gives_none():
    out = mr.Tally().result()
    assert out["n_eat"] == 0 and out["D"] is None and out["R"] is None


def test_summarize_follows_the_two_sd_rule():
    reps = [{"D": -0.05 + 0.002 * i, "R": -0.03, "eat0": 0.3, "eat1": 0.25, "ctl0": 0.3, "ctl1": 0.3,
             "n_eat": 100, "n_ctl": 900} for i in range(6)]
    s = mr.summarize(reps)
    assert s["D"]["distinct"] and s["D"]["mean"] == pytest.approx(-0.045)
    assert len(s["D"]["per_rep"]) == 6
    noisy = [dict(r, D=d) for r, d in zip(reps, (0.05, -0.06, 0.02, -0.03, 0.04, -0.05))]
    assert not mr.summarize(noisy)["D"]["distinct"]
