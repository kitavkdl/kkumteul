"""관습 첫 계단(convention.py)의 이웃 맞춤 세기·낼 몫·장부·판정 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_convention.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import convention as cv  # noqa: E402


def test_match_counts_wraps_and_skips_masked():
    # 0·1은 세계 가장자리를 사이에 둔 이웃(거리 4), 2는 0 곁(거리 3)이지만 부호가 다르다, 3은 곁이지만 mask 밖, 4는 멀다
    x = np.array([1.0, 97.0, 4.0, 2.0, 50.0])
    y = np.array([50.0, 50.0, 50.0, 50.0, 50.0])
    pos = np.array([True, True, False, True, True])
    mask = np.array([True, True, True, False, True])
    same, tot = cv.match_counts(x, y, pos, mask, 100.0, 100.0, 5.0)
    assert tot.tolist() == [2, 1, 1, 0, 0]
    assert same.tolist() == [1, 1, 0, 0, 0]


def test_pay_frac_alone_and_asleep_pay_half():
    same = np.array([3, 0, 0, 0, 1])
    tot = np.array([4, 2, 0, 0, 1])
    alive = np.array([True, True, True, True, True])
    mask = np.array([True, True, True, False, True])     # 3은 자는 개체
    f = cv.pay_frac(same, tot, alive, mask)
    assert f.tolist() == pytest.approx([0.25, 1.0, 0.5, 0.5, 0.0])
    dead = cv.pay_frac(same, tot, np.zeros(5, dtype=bool), mask)
    assert dead.tolist() == [0.0] * 5


def test_pay_frac_is_symmetric_under_sign_flip():
    g = np.random.default_rng(0)
    x, y = g.uniform(0, 64, 80), g.uniform(0, 64, 80)
    pos = g.random(80) < 0.4
    mask = g.random(80) < 0.9
    alive = np.ones(80, dtype=bool)
    a = cv.pay_frac(*cv.match_counts(x, y, pos, mask, 64.0, 64.0, 10.0), alive, mask)
    b = cv.pay_frac(*cv.match_counts(x, y, ~pos, mask, 64.0, 64.0, 10.0), alive, mask)
    assert np.allclose(a, b)


def test_charge_moves_energy_into_the_move_ledger():
    s = SimpleNamespace(energy=np.array([1.0, 2.0, 3.0], dtype=np.float32), ledger=np.zeros(8))
    paid = cv.charge(s, np.array([0.5, 0.0, 1.0]), 0.1, ledger_slot=3)
    assert s.energy.tolist() == pytest.approx([0.95, 2.0, 2.9])
    assert paid == pytest.approx(0.15) and s.ledger[3] == pytest.approx(0.15)
    assert s.ledger.sum() == pytest.approx(0.15)


def test_game_mask_drops_sleepers_and_silent_newborns():
    s = SimpleNamespace(alive=np.array([True, True, True, False]), asleep=np.array([0.0, 1.0, 0.0, 0.0]),
                        sig=np.array([[0.0, 0.3], [0.0, 0.0], [0.5, 0.0], [0.0, 0.9]], dtype=np.float32))
    assert cv.game_mask(s).tolist() == [True, False, False, False]


def test_scramble_heard_keeps_values_but_moves_them():
    sig = np.arange(10, dtype=np.float32) + 1
    mask = np.ones(10, dtype=bool)
    mask[3] = False
    out = cv.scramble_heard(sig.copy(), mask, "perm", np.random.default_rng(1))
    assert sorted(out[mask].tolist()) == sorted(sig[mask].tolist()) and out[3] == sig[3]
    assert not np.array_equal(out, sig)
    assert cv.scramble_heard(sig.copy(), mask, "zero", None)[mask].tolist() == [0.0] * 9
    assert np.array_equal(cv.scramble_heard(sig.copy(), mask, "keep", None), sig)


def test_constancy_counts_majority_sign_share():
    c = cv.Constancy(3)
    ids = np.array([7, 8, 9])
    for t in range(10):
        pos = np.array([True, t < 7, t % 2 == 0])
        mask = np.array([True, True, t < 4])            # 2는 4스텝만 깨어 있다
        c.add(ids, pos, mask)
    assert c.shares(min_steps=5).tolist() == pytest.approx([1.0, 0.7])
    ids[1] = 99                                         # 자리 1이 다른 개체로 바뀌면 그 자리는 뺀다
    c.add(ids, np.array([True, True, True]), np.array([True, True, False]))
    assert c.shares(min_steps=5).tolist() == pytest.approx([1.0])


def _rep(a_keep, a_perm, const, p=0.5):
    return {"keep": {"A": a_keep, "p": p, "constancy": const}, "perm": {"A": a_perm, "p": p, "constancy": const},
            "zero": {"A": a_perm, "p": p, "constancy": const}}


def test_classify_route_listening_fixed_cue_and_none():
    listen = [_rep(0.90 + 0.01 * i, 0.60 + 0.01 * i, 0.6) for i in range(6)]
    assert cv.classify(cv.summarize(listen), base_a=0.575)["route"] == "L"
    fixed = [_rep(0.95, 0.95 + 0.001 * (i % 2), 0.97, p=0.97) for i in range(6)]
    assert cv.classify(cv.summarize(fixed), base_a=0.575)["route"] == "G"
    cue = [_rep(0.80, 0.80 + 0.001 * (i % 2), 0.6) for i in range(6)]
    assert cv.classify(cv.summarize(cue), base_a=0.575)["route"] == "P"
    none = [_rep(0.58, 0.58 + 0.001 * (i % 2), 0.6) for i in range(6)]
    assert cv.classify(cv.summarize(none), base_a=0.575)["route"] == "none"


def test_classify_needs_both_size_and_two_sd_for_listening():
    small = [_rep(0.80 + 0.01 * i, 0.78 + 0.01 * i, 0.6) for i in range(6)]      # 차 0.02: 크기 문턱 0.05 아래
    assert cv.classify(cv.summarize(small), base_a=0.575)["route"] == "P"
    noisy = [_rep(0.80 + (0.2 if i % 2 else -0.2), 0.70, 0.6) for i in range(6)]  # 차 0.1이지만 sd가 큼
    assert cv.classify(cv.summarize(noisy), base_a=0.575)["route"] != "L"
