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


def test_gap_phase_windows_and_deaf_steps_line_up():
    ph = [cv.gap_phase(t, 10, 3, 4) for t in range(20)]
    assert ph[:6] == [None] * 6 and ph[6:10] == ["pre"] * 4 and ph[10:13] == ["gap"] * 3
    assert ph[13:17] == ["post"] * 4 and ph[17:] == [None] * 3
    # 스텝 t 뒤에 지운 값은 t + 1에 들린다 → gap 창의 스텝(10·11·12)이 못 듣고 낸 스텝이 되려면 9·10·11 뒤에 지운다
    assert [t for t in range(20) if cv.gap_deaf(t, 10, 3)] == [9, 10, 11]


def test_persist_compares_majority_sign_before_and_after():
    per = cv.Persist(5)
    ids = np.array([1, 2, 3, 4, 5])
    for t in range(6):                                  # 앞 창: 0·1·3은 양, 2는 음, 4는 반반
        per.add(ids, np.array([True, True, False, True, t % 2 == 0]), np.ones(5, dtype=bool), 0)
    ids2 = ids.copy()
    ids2[3] = 99                                        # 자리 3은 다른 개체로 바뀐다
    for t in range(6):                                  # 뒤 창: 0은 그대로 양, 1은 음으로 바뀜, 2는 그대로 음
        per.add(ids2, np.array([True, False, False, True, True]), np.array([True, True, t < 4, True, True]), 1)
    share, n = per.share(min_steps=4)
    assert n == 3 and share == pytest.approx(2 / 3)     # 0·2는 남고 1은 바뀜(3은 개체가 바뀌어, 4는 반반이라 뺌)
    assert per.share(min_steps=5) == (pytest.approx(0.5), 2)     # 2는 뒤 창에서 4스텝만 깨어 있었다
    assert cv.Persist(3).share()[1] == 0


def test_fan_forwards_to_every_live_target():
    a, b = cv.Tally(), cv.Tally()
    same, tot = np.array([1, 1]), np.array([1, 1])
    pos, mask = np.array([True, True]), np.array([True, True])
    cv.Fan([a, None, b]).add(same, tot, pos, mask, mask, 0.0)
    assert a.row()["A"] == 1.0 and b.row()["A"] == 1.0 and a.steps == b.steps == 1


def test_summarize_adds_the_gap_windows_only_when_asked():
    def rep(stay_gap):
        base = {"A": 0.9, "p": 0.5, "constancy": 0.6, "A_pre": 0.9, "A_gap": 0.9, "A_post": 0.9, "stay": 0.98}
        return {"keep": dict(base), "perm": {**base, "A": 0.6},
                "gap": {**base, "A_gap": 0.5, "A_post": 0.85, "stay": stay_gap}}
    out = cv.summarize([rep(0.60 + 0.01 * i) for i in range(6)])
    assert out["gap"]["A_gap"]["mean"] == pytest.approx(0.5) and out["keep"]["stay"]["mean"] == pytest.approx(0.98)
    assert out["stay_keep-gap"]["mean"] == pytest.approx(0.98 - 0.625)
    plain = cv.summarize([_rep(0.9, 0.6, 0.6) for _ in range(6)])
    assert "stay_keep-gap" not in plain and "stay" not in plain["keep"]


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


# ---- 둘째 계단: 터줏대감이 정한 지역 부호를 듣고 따르는가
def test_elder_mask_is_stable_and_near_share():
    ids = np.arange(1, 200_001)
    m = cv.elder_mask(ids, 0.2)
    assert abs(m.mean() - 0.2) < 0.01
    assert np.array_equal(m[::-1], cv.elder_mask(ids[::-1], 0.2))       # 순서와 무관, 번호만으로 정해진다
    assert not cv.elder_mask(ids, 0.0).any() and cv.elder_mask(ids, 1.0).all()


def test_regions_are_resumable_and_flip_only_on_block_edges():
    a, b = cv.Regions(5, 512.0, 512.0), cv.Regions(5, 512.0, 512.0)
    assert a.n == 16
    hist = [a.at(t)[0].copy() for t in range(0, 3000)]
    sign, since = b.at(2999)                                            # 건너뛰어 불러도 같은 값
    assert np.array_equal(sign, hist[-1])
    flips = [t for t in range(1, 3000) if not np.array_equal(hist[t], hist[t - 1])]
    assert flips and all(t % cv.ELDER_BLOCK == 0 for t in flips)
    assert since.min() >= 0 and since.max() <= 2999
    assert not np.array_equal(cv.Regions(6, 512.0, 512.0).at(2999)[0], sign)
    assert a.of(np.array([0.0, 130.0, 511.9]), np.array([0.0, 0.0, 511.9])).tolist() == [0, 1, 15]
    with pytest.raises(ValueError):
        b.at(100)


def test_elder_counts_and_pay_follow_elders_only():
    # 0·1·2 보통, 3·4 터줏대감. 0은 3(같은 부호)·4(다른 부호) 곁, 1은 가장자리 너머 3 곁, 2는 터줏대감이 멀다
    x = np.array([10.0, 99.0, 50.0, 3.0, 12.0])
    y = np.full(5, 50.0)
    pos = np.array([True, False, True, True, False])
    free = np.array([True, True, True, False, False])
    eld = ~free
    same, tot = cv.elder_counts(x, y, pos, free, eld, 100.0, 100.0, 8.0)
    assert tot.tolist() == [2, 1, 0, 0, 0] and same.tolist() == [1, 0, 0, 0, 0]
    f = cv.pay_frac(same, tot, np.ones(5, dtype=bool), free)
    assert f.tolist() == pytest.approx([0.5, 1.0, 0.5, 0.5, 0.5])      # 곁에 없음·터줏대감 자신은 절반
    same2, tot2 = cv.elder_counts(x, y, ~pos, free, eld, 100.0, 100.0, 8.0)
    assert np.allclose(cv.pay_frac(same2, tot2, np.ones(5, dtype=bool), free), f)   # 부호를 통째로 뒤집어도 같다


def test_impose_elders_overwrites_only_awake_elders_on_the_game_channel():
    reg = cv.Regions(3, 256.0, 256.0)
    sign, _ = reg.at(0)
    s = SimpleNamespace(alive=np.array([True, True, True, False]), asleep=np.array([0.0, 0.0, 2.0, 0.0]),
                        x=np.array([10.0, 200.0, 10.0, 10.0]), y=np.array([10.0, 200.0, 10.0, 10.0]),
                        sig=np.full((4, 2), 0.3, dtype=np.float32))
    elders = np.array([True, False, True, True])
    r, since = cv.impose_elders(s, elders, reg, 0)
    assert s.sig[0, 1] == sign[r[0]] and abs(s.sig[0, 1]) == 1.0
    assert s.sig[:, 0].tolist() == pytest.approx([0.3] * 4)             # 신호 1번은 그대로
    assert s.sig[1:, 1].tolist() == pytest.approx([0.3] * 3)            # 보통·자는·죽은 개체는 그대로
    assert r.tolist() == [0, 3, 0, 0] and since.tolist() == [0, 0, 0, 0]


def _erep(m_keep, m_perm, const=None):
    extra = {} if const is None else {"constancy": const, "reach": 0.8}
    return {"keep": {"M": m_keep, "A": 0.55, "p": 0.5, **extra}, "perm": {"M": m_perm, "A": 0.55, "p": 0.5, **extra}}


def test_sorting_without_changing_sign_raises_m_and_is_flagged_fixed():
    # 부호를 동전으로 박은 보통 개체 400이 터줏대감 100 곁에 있다. 어긋난 개체의 40%가 자리를 떠도 M은 오른다
    g = np.random.default_rng(1)
    n_f, n_e = 400, 100
    x = np.concatenate([np.repeat(np.arange(n_e) * 50.0, 4), np.arange(n_e) * 50.0])
    y = np.zeros(n_f + n_e)
    pos = np.concatenate([g.random(n_f) < 0.5, g.random(n_e) < 0.5])
    free = np.arange(n_f + n_e) < n_f
    same, tot = cv.elder_counts(x, y, pos, free, ~free, 5000.0, 5000.0, 8.0)
    m0 = same.sum() / tot.sum()
    leave = free & (tot > 0) & (same == 0) & (g.random(n_f + n_e) < 0.4)
    same2, tot2 = cv.elder_counts(x, y, pos, free & ~leave, ~free, 5000.0, 5000.0, 8.0)
    m1 = same2.sum() / tot2.sum()
    assert abs(m0 - 0.5) < 0.06 and m1 > m0 + 0.06                      # 아무도 부호를 안 바꿨는데 M이 오른다
    got = cv.elder_listen([_erep(m1 + 0.002 * i, m0, const=1.0) for i in range(6)])
    assert got["listen"] is True and got["fixed"] is True               # 탐침은 "들어서"지만 굳은 부호로 표시된다
    assert cv.elder_listen([_erep(0.7 + 0.002 * i, 0.5, const=0.65) for i in range(6)])["fixed"] is False


def test_elder_listen_needs_size_and_two_sd():
    yes = cv.elder_listen([_erep(0.70 + 0.01 * i, 0.50 + 0.005 * i) for i in range(6)])
    assert yes["listen"] is True and yes["listen_share"] == pytest.approx(0.2125)
    assert yes["M"] == pytest.approx(0.725) and yes["M_perm"] == pytest.approx(0.5125)
    small = cv.elder_listen([_erep(0.53 + 0.001 * i, 0.50) for i in range(6)])       # 차 0.03: 크기 문턱 0.05 아래
    assert small["listen"] is False
    noisy = cv.elder_listen([_erep(0.60 + (0.2 if i % 2 else -0.2), 0.50) for i in range(6)])   # 차 0.1이지만 sd가 큼
    assert noisy["listen"] is False


def test_elder_probe_shuffle_moves_elder_signs_off_their_region():
    # perm은 깬 개체(터줏대감 포함)끼리 들릴 값을 섞는다 — 값의 분포는 그대로, 자리와의 묶임만 끊긴다
    sig = np.array([1.0, 1.0, 1.0, -1.0, -1.0, -1.0, 0.3, 0.0], dtype=np.float32)
    mask = np.array([True] * 7 + [False])
    out = cv.scramble_heard(sig.copy(), mask, "perm", np.random.default_rng(0))
    assert sorted(out[:7].tolist()) == sorted(sig[:7].tolist()) and out[7] == 0.0
    assert not np.array_equal(out, sig)
