"""신호의 시간 결 읽기(phase_sync) 시험 — 합성 시계열만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_phase_sync.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import convention as cv  # noqa: E402
import phase_sync as ps  # noqa: E402

T = 1200
P = ps.PAIR_LAGS


def _sine(period, phase, n=T, noise=0.0, rng=None):
    t = np.arange(n)
    x = np.sin(2 * np.pi * t / period + phase)
    if noise:
        x = x + noise * rng.standard_normal(n)
    return x


def _index(pairs, rng, shift_min=100):
    d0 = []
    for la, lb in pairs:
        m = np.ones(T, bool)
        pc = ps.pair_corrs(la, lb, m, rng, shift_min)
        r, s = pc["delta"]["real"][P.index(0)], pc["delta"]["shift"][P.index(0)]
        if np.isfinite(r) and np.isfinite(s):
            d0.append(r - s)
    return float(np.mean(d0)), len(d0)


def test_same_period_same_phase_gives_large_positive_index():
    rng = np.random.default_rng(1)
    pairs = []
    for _ in range(60):
        ph = rng.uniform(0, 2 * np.pi)
        pairs.append((_sine(20, ph, noise=0.05, rng=rng), _sine(20, ph, noise=0.05, rng=rng)))
    idx, n = _index(pairs, rng)
    assert n == 60 and idx > 0.5


def test_same_period_random_phase_gives_index_near_zero():
    rng = np.random.default_rng(2)
    pairs = [(_sine(20, rng.uniform(0, 6.283), noise=0.2, rng=rng), _sine(20, rng.uniform(0, 6.283), noise=0.2, rng=rng))
             for _ in range(300)]
    idx, n = _index(pairs, rng)
    assert n == 300 and abs(idx) < 0.12


def test_white_noise_pairs_have_zero_index():
    rng = np.random.default_rng(3)
    pairs = [(rng.standard_normal(T), rng.standard_normal(T)) for _ in range(200)]
    idx, _ = _index(pairs, rng)
    assert abs(idx) < 0.05


def test_white_noise_autocorr_and_peak_match_the_shuffled_series():
    rng = np.random.default_rng(4)
    series = [rng.standard_normal(500) for _ in range(300)]
    w = ps.within_stats(series, rng)
    assert abs(w["acf1"]["diff"]) < 0.03 and abs(w["acf5"]["diff"]) < 0.03
    assert abs(w["acf1"]["real"]) < 0.03 and abs(w["acf1"]["shuf"]) < 0.03
    assert abs(w["peak"]["diff"]) < 0.005
    assert w["n_agents"] == 300 and w["n_const"] == 0


def test_periodic_series_beats_its_shuffle():
    rng = np.random.default_rng(5)
    series = [_sine(25, rng.uniform(0, 6.28), 500, 0.3, rng) for _ in range(50)]
    w = ps.within_stats(series, rng)
    assert w["acf1"]["diff"] > 0.5 and w["acf10"]["real"] < w["acf1"]["real"]
    assert w["peak"]["diff"] > 0.3
    assert w["flips"]["diff"] < 0                     # 섞으면 부호가 더 자주 바뀐다
    assert w["acf1"]["q10"] > 0.3 and w["acf1"]["q10"] <= w["acf1"]["q50"] <= w["acf1"]["q90"]


def test_constant_series_is_counted_and_left_out():
    rng = np.random.default_rng(6)
    series = [np.zeros(400), rng.standard_normal(400)]
    w = ps.within_stats(series, rng)
    assert w["n_const"] == 1 and w["n_agents"] == 2


def test_formulas_on_small_known_series():
    x = np.array([1.0, -1.0, 1.0, -1.0, 1.0, -1.0])
    assert np.isclose(ps.acf(x, (1,))[0], -5 / 6)
    assert np.isclose(ps.sign_flips(x), 5 / 5 * 1000)
    assert np.isclose(ps.sign_flips(np.array([1.0, 0.0, 0.0, 1.0, -1.0])), 1 / 4 * 1000)     # 0은 건너뛴다
    assert np.isclose(ps.peak_share(np.sin(2 * np.pi * 5 * np.arange(200) / 200)), 1.0)


def test_rolled_control_keeps_each_series_own_autocorrelation():
    rng = np.random.default_rng(7)
    x = np.zeros(2000)
    for i in range(1, 2000):                       # AR(1): 느린 결
        x[i] = 0.9 * x[i - 1] + rng.standard_normal()
    lb = np.full(2100, np.nan)
    lb[50:2050] = x
    r = ps.roll_within(lb, 777)
    assert np.isnan(r[:50]).all() and np.isnan(r[2050:]).all()
    assert np.allclose(np.sort(r[50:2050]), np.sort(x))
    a0, a1 = ps.acf(x, (1, 5, 20)), ps.acf(r[50:2050], (1, 5, 20))
    assert np.allclose(a0, a1, atol=0.03)
    k0, k1 = ps.shift_range(2000, 100)
    assert k0 == 100 and k1 == 1900
    assert ps.shift_range(120, 100)[0] == 30        # 짧은 구간은 1/4로 줄인다


def test_roll_breaks_the_timing_but_not_the_texture():
    """같은 위상의 두 사인파: 실제는 상관 ≈ 1, 돌려 민 b는 위상이 어긋난다(각자의 결은 남는다)."""
    rng = np.random.default_rng(8)
    a = _sine(20, 0.0)
    m = np.ones(T, bool)
    assert ps.lagged_corr(a, a, m, 0) > 0.99
    r = ps.roll_within(a, 5)                        # 주기의 1/4 어긋남
    assert abs(ps.lagged_corr(a, r, m, 0)) < 0.05
    b = np.roll(a, 3)                               # b[t] = a[t−3] → a[t]와 b[t+3] 일치
    assert ps.lagged_corr(a, b, m, 3) > 0.95
    assert ps.lagged_corr(a, b, m, -3) < 0.95


def test_mask_limits_the_steps_used():
    a = np.arange(100, dtype=float)
    b = np.concatenate([np.arange(50, dtype=float), -np.arange(50, dtype=float)])
    m = np.zeros(100, bool)
    m[:50] = True
    assert np.isclose(ps.lagged_corr(a, b, m, 0), 1.0)
    m[:] = False
    assert np.isnan(ps.lagged_corr(a, b, m, 0))


def test_delta_of_marks_the_first_step_unknown():
    d = ps.delta_of(np.array([np.nan, 1.0, 3.0, 2.0]))
    assert np.isnan(d[0]) and np.isnan(d[1]) and d[2] == 2.0 and d[3] == -1.0


def test_summary_counts_mean_sd_and_split():
    s = ps.msd([0.5, 0.6, 0.55, None, float("nan")], split=True)
    assert s["n"] == 3 and np.isclose(s["mean"], 0.55) and np.isclose(s["sd"], 0.05)
    assert s["split"] is True and s["pos"] == 3 and np.isclose(s["limit"], 0.1)
    assert ps.msd([0.1, -0.1, 0.12, -0.12], split=True)["split"] is False
    assert ps.msd([], split=True) == {"n": 0}
    one = ps.msd([0.3], split=True)
    assert one["sd"] == 0.0 and one["split"] is False
    tree = ps.summarize([{"a": {"index": 0.5, "x": [1.0, 2.0]}}, {"a": {"index": 0.6, "x": [3.0, 2.0]}},
                         {"a": {"index": 0.55, "x": [2.0, 2.0]}}])
    assert tree["a"]["index"]["split"] is True and np.isclose(tree["a"]["index"]["mean"], 0.55)
    assert tree["a"]["x"]["mean"] == [2.0, 2.0] and np.isclose(tree["a"]["x"]["sd"][0], 1.0)


def test_pair_block_index_is_real_minus_shift_at_lag_zero():
    n = len(P)
    real = np.full((4, n), 0.6)
    shift = np.full((4, n), 0.1)
    shift[0, 0] = np.nan                            # 한 쌍은 대조 값이 없어 지수에서 빠진다
    far = np.full((3, n), 0.0)
    b = ps.pair_block({"delta": {"real": real, "shift": shift}, "level": {"real": real, "shift": shift}}, {"delta": far, "level": far})
    assert np.isclose(b["delta"]["index"], 0.5) and b["delta"]["n_both"] == 3 and b["delta"]["n_far"] == 3
    assert b["lags"] == list(P) and len(b["delta"]["index_all"]) == n


def test_pair_finder_matches_brute_force_on_the_torus():
    rng = np.random.default_rng(9)
    n, w, h, r = 400, 100.0, 80.0, 12.0
    x, y = rng.uniform(0, w, n), rng.uniform(0, h, n)
    ids = np.arange(1000, 1000 + n)
    alive = rng.random(n) < 0.8
    f = ps.PairFinder(w, h, r)
    pi, pj = f.find(x, y, ids, alive)
    got = set(zip(pi.tolist(), pj.tolist()))
    want = set()
    for i in range(n):
        for j in range(i + 1, n):
            if alive[i] and alive[j]:
                dx, dy = abs(x[i] - x[j]), abs(y[i] - y[j])
                dx, dy = min(dx, w - dx), min(dy, h - dy)
                if dx * dx + dy * dy <= r * r:
                    want.add((i, j))
    assert got == want and len(got) > 50
    assert f.find(x, y, ids, alive, count_only=True) == len(want)
    thin = ps.PairFinder(w, h, r).find(x, y, ids, alive, keep_mod=4)
    assert 0 < len(thin[0]) < len(want)
    assert set(zip(thin[0].tolist(), thin[1].tolist())) <= want
    again = ps.PairFinder(w, h, r).find(x, y, ids, alive, keep_mod=4)         # 같은 쌍은 늘 같이 남는다
    assert np.array_equal(thin[0], again[0])
    small = ps.PairFinder(30.0, 30.0, 12.0)                                    # 격자 2×2 → 모든 쌍 길
    sp = small.find(x % 30, y % 30, ids, alive)
    assert len(sp[0]) > 0


def test_recorder_tracks_ids_and_agent_segments():
    n, steps = 4, 8
    rec = ps.Recorder(n, 2, steps, False)
    s = SimpleNamespace(alive=np.ones(n, bool), ids=np.arange(10, 10 + n), sig=np.zeros((n, 2), np.float32),
                        x=np.zeros(n), y=np.zeros(n), asleep=np.zeros(n))
    for t in range(steps):
        if t == 4:                                   # 자리 2가 죽고 새 개체가 들어온다
            s.alive[2] = False
        if t == 5:
            s.alive[2], s.ids[2] = True, 99
        s.sig[:, 0] = t + np.arange(n)
        rec.add(s, None)
    segs = ps.agent_segments(rec, 2)
    assert (2, 0, 3, 12) in segs and (2, 5, 7, 99) in segs and (0, 0, 7, 10) in segs
    lv = ps.level_series(rec, 0, 2, 99)
    assert np.isnan(lv[:5]).all() and lv[5] == 5 + 2 and lv[7] == 9
    assert rec.sig[0, 2, 4] == 0.0                   # 죽은 칸의 값은 0


def test_hunt_curve_peaks_at_the_event_and_baseline_is_flat():
    n, steps, w = 30, 400, ps.HUNT_W
    rng = np.random.default_rng(10)
    rec = ps.Recorder(n, 1, steps, True)
    rec.ids[:] = np.arange(n)[:, None]
    rec.sig[0] = np.cumsum(0.01 * rng.standard_normal((n, steps)), 1)
    ev_t = {}
    for a in range(n):
        t = int(rng.integers(100, 300))
        ev_t[a] = t
        rec.hit[a, t] = True
        rec.sig[0, a, t:] += 0.5                      # 친 스텝에 신호가 튄다
    ev = ps.hunt_events(rec.hit, rec.ids, w)
    assert sorted(ev) == sorted((a, t) for a, t in ev_t.items())
    res = ps.measure_hunt(rec, np.random.default_rng(11))
    c = res["0"]
    assert res["n_events"] == n and res["n_matched"] == n
    assert int(np.argmax(c["event"])) == w            # offset 0
    assert c["conc"]["event"] > 3 * c["conc"]["base"] and c["conc"]["d"] > 0
    assert 0.5 < c["conc"]["base"] < 2.0
    run = np.zeros((1, steps), bool)                  # 같은 무리의 두 번째 친 스텝은 사건이 아니다
    run[0, 100:105] = True
    assert ps.hunt_events(run, np.zeros((1, steps), np.int32), w) == [(0, 100)]


def test_permuting_heard_signals_keeps_the_multiset():
    rng = np.random.default_rng(12)
    sig = rng.standard_normal(50).astype(np.float32)
    mask = rng.random(50) < 0.6
    before = sig.copy()
    cv.scramble_heard(sig, mask, "perm", np.random.default_rng(1))
    assert np.array_equal(sig[~mask], before[~mask]) and np.allclose(np.sort(sig[mask]), np.sort(before[mask]))
    assert not np.array_equal(sig[mask], before[mask])


# --- 깬 스텝만 세기(--awake-only): 같이 잠드는 것만으로 지수가 서는 구멍을 막는다 ---

def _rec(sig, asleep):
    n, t = asleep.shape
    return SimpleNamespace(T=t, ids=np.zeros((n, t), np.int64), sig=sig, asleep=asleep)


def test_awake_only_blanks_asleep_steps_and_the_step_after_waking(monkeypatch):
    sig = np.zeros((2, 1, 6))
    sig[1, 0] = [1.0, 1.0, 0.0, 0.0, 1.0, -1.0]      # 2·3번 스텝은 잠(엔진이 0으로 만든 값)
    asleep = np.array([[False, False, True, True, False, False]])
    rec = _rec(sig, asleep)
    monkeypatch.setattr(ps, "AWAKE_ONLY", False)
    assert np.array_equal(ps.level_series(rec, 1, 0, 0), sig[1, 0])      # 꺼져 있으면 옛 값 그대로
    monkeypatch.setattr(ps, "AWAKE_ONLY", True)
    lv = ps.level_series(rec, 1, 0, 0)
    assert np.isnan(lv[2]) and np.isnan(lv[3]) and lv[1] == 1.0 and lv[4] == 1.0
    d = ps.delta_of(lv)
    assert d[1] == 0.0 and d[5] == -2.0
    assert np.isnan(d[2]) and np.isnan(d[3]) and np.isnan(d[4])           # 잠드는·자는·깨는 스텝의 Δ는 안 센다


def _cosleep_pairs(rng, n_pairs):
    """진동 없이 같은 쪽으로 굳은 부호(+ 작은 소음) 쌍. 둘이 같은 네 구간에서 같이 잔다(값 0)."""
    recs = []
    for _ in range(n_pairs):
        asleep = np.zeros((2, T), bool)
        for s in rng.choice(np.arange(50, T - 100, 60), 4, replace=False):
            asleep[:, s:s + 40] = True
        sig = np.zeros((1, 2, T))
        sign = rng.choice([-1.0, 1.0])               # 둘이 같은 쪽으로 굳어 있다(반대쪽이면 지수는 음으로 선다)
        for k in range(2):
            sig[0, k] = sign + 0.05 * rng.standard_normal(T)
        sig[0][asleep] = 0.0
        recs.append(_rec(sig, asleep))
    return recs


def test_sleeping_together_alone_makes_an_index_and_awake_only_removes_it(monkeypatch):
    rng = np.random.default_rng(11)
    recs = _cosleep_pairs(rng, 60)
    monkeypatch.setattr(ps, "AWAKE_ONLY", False)
    with_sleep, n1 = _index([(ps.level_series(r, 0, 0, 0), ps.level_series(r, 0, 1, 0)) for r in recs], np.random.default_rng(1))
    monkeypatch.setattr(ps, "AWAKE_ONLY", True)
    awake, n2 = _index([(ps.level_series(r, 0, 0, 0), ps.level_series(r, 0, 1, 0)) for r in recs], np.random.default_rng(1))
    assert n1 == 60 and n2 == 60
    assert with_sleep > 0.08                         # 진동이 없는데도 같이 자는 것만으로 선다
    assert abs(awake) < 0.02 and with_sleep > 4 * abs(awake)             # 깬 스텝만 세면 바닥 소음


# --- 먼 쌍을 곁 쌍과 같은 가림으로 잰다(--far-window match): 먼 쌍만 긴 창으로 재어 흩어짐이 작게 잡히는 것을 막는다 ---

def test_borrow_mask_keeps_step_count_and_gaps_inside_the_window():
    m = np.zeros(200, bool)
    m[[10, 11, 12, 20, 21, 40]] = True               # 스텝 여섯 · 틈 둘 · 폭 31
    rng = np.random.default_rng(3)
    for _ in range(50):
        f = np.flatnonzero(ps.borrow_mask(m, 100, 150, rng))
        assert f[0] >= 100 and f[-1] <= 150 and np.array_equal(f - f[0], [0, 1, 2, 10, 11, 30])
    assert ps.borrow_mask(m, 100, 129, rng) is None                      # 폭 31은 창 30에 안 들어간다
    assert np.array_equal(np.flatnonzero(ps.borrow_mask(m, 100, 130, rng)), 100 + np.array([0, 1, 2, 10, 11, 30]))


def _far_world(n=12, steps=400, life=None):
    """서로 100칸씩 떨어져 한 번도 곁에 안 오는 개체들(듣는 거리 10)."""
    x = np.tile((np.arange(n) * 100.0)[:, None], (1, steps)).astype(np.float32)
    rec = SimpleNamespace(T=steps, x=x, y=np.zeros_like(x))
    segs = [(i, 0, (life or steps) - 1, 500 + i) for i in range(n)]
    return rec, segs


def test_far_pairs_borrow_each_near_pairs_mask_one_to_one():
    rec, segs = _far_world()
    rng = np.random.default_rng(5)
    near = []
    for k in range(8):
        m = np.zeros(400, bool)
        m[rng.choice(np.arange(50, 300), 60 + 10 * k, replace=False)] = True
        near.append(m)
    far = ps.far_pairs(rec, segs, len(near), 50, 10.0, 5000.0, 5000.0, np.random.default_rng(6), set(), near_masks=near)
    assert len(far) == len(near)
    for (na, _, nb, _, m), mk in zip(far, near):
        f, g = np.flatnonzero(m), np.flatnonzero(mk)
        assert na != nb and np.array_equal(f - f[0], g - g[0])           # 스텝 수와 틈의 꼴이 그 곁 쌍과 같다
    old = ps.far_pairs(rec, segs, 8, 50, 10.0, 5000.0, 5000.0, np.random.default_rng(6), set())
    assert len(old) == 8 and all(int(m.sum()) == 400 for *_, m in old)   # 가림을 안 주면 옛 꼴(겹친 구간 전부)


def test_far_pairs_skip_a_near_mask_that_fits_no_overlap():
    rec, segs = _far_world(life=100)                 # 모두 100스텝만 산다
    wide = np.zeros(400, bool)
    wide[[0, 150]] = True                            # 폭 151 — 어느 겹친 구간에도 안 들어간다
    ok = np.zeros(400, bool)
    ok[200:260] = True                               # 폭 60
    far = ps.far_pairs(rec, segs, 2, 50, 10.0, 5000.0, 5000.0, np.random.default_rng(7), set(), near_masks=[wide, ok])
    assert len(far) == 1 and int(far[0][4].sum()) == 60 and np.flatnonzero(far[0][4])[-1] <= 99


def test_pair_block_gives_index_minus_far():
    n = len(P)
    real, shift, far = np.full((4, n), 0.6), np.full((4, n), 0.1), np.full((3, n), 0.2)
    b = ps.pair_block({"delta": {"real": real, "shift": shift}, "level": {"real": real, "shift": shift}}, {"delta": far, "level": far})
    assert np.isclose(b["delta"]["index_minus_far"], 0.5 - 0.2)
    none = ps.pair_block({"delta": {"real": real, "shift": shift}, "level": {"real": real, "shift": shift}}, None)
    assert "index_minus_far" not in none["delta"]


def _near_far_recorder(far_window):
    n, steps = 20, 500
    rng = np.random.default_rng(8)
    rec = ps.Recorder(n, 1, steps, False)
    rec.t = steps
    rec.ids[:] = (100 + np.arange(n))[:, None]
    rec.sig[0] = rng.standard_normal((n, steps))
    rec.x[:] = (np.arange(n) * 100.0)[:, None]
    for k in range(5):                               # 곁 쌍 다섯: (2k, 2k+1)이 고른 스텝에만 붙는다
        co = np.sort(rng.choice(steps, 80 + 20 * k, replace=False))
        rec.x[2 * k + 1, co] = rec.x[2 * k, co] + 1.0
        rec.pt.append(co.astype(np.int32))
        rec.pi.append(np.full(len(co), 2 * k, np.int32))
        rec.pj.append(np.full(len(co), 2 * k + 1, np.int32))
    cfg = SimpleNamespace(hear_range=10.0, world_w=5000.0, world_h=5000.0)
    segs = ps.agent_segments(rec, 50)
    return ps.measure_pairs(rec, segs, cfg, np.random.default_rng(9), 50, 100, 20, far_window=far_window)


def test_measure_pairs_far_window_match_uses_the_near_step_counts():
    res = _near_far_recorder("match")
    assert res["far_window"] == "match" and res["n_pairs"] == 5 and res["n_far"] == 5
    assert np.isclose(res["co_steps_mean"], 120.0) and np.isclose(res["far_steps_mean"], 120.0)
    assert "index_minus_far" in res["0"]["delta"]
    old = _near_far_recorder("overlap")
    assert old["far_window"] == "overlap" and old["n_far"] == 5 and np.isclose(old["far_steps_mean"], 500.0)


def test_summary_splits_index_minus_far_and_keep_minus_perm_by_lag():
    i0, i1 = P.index(0), P.index(-1)
    reps = []
    for seed, (imf, at_m1) in enumerate([(0.010, 0.020), (0.012, 0.022), (0.011, 0.021)]):
        for arm in ("keep", "perm"):
            ia = [0.0] * len(P)
            ia[i0] = 0.03
            ia[i1] = at_m1 if arm == "keep" else 0.0
            blk = {"index": 0.03, "index_all": ia, "index_minus_far": imf}
            reps.append({"seed": seed, "arm": arm, "within": {"n_segments": 1},
                         "pairs": {"0": {"delta": blk, "level": blk}, "1": {"delta": blk, "level": blk}}, "hunt": None})
    sm = ps.build_summary(reps, ["keep", "perm"])
    imf = sm["keep"]["pairs"]["0"]["delta"]["index_minus_far"]
    assert np.isclose(imf["mean"], 0.011) and imf["split"] is True and imf["pos"] == 3
    by = sm["listen_keep_minus_perm"]["0"]["delta"]["by_lag"]
    assert np.isclose(by["-1"]["d_index"]["mean"], 0.021) and by["-1"]["d_index"]["split"] is True
    assert by["0"]["d_index"]["mean"] == 0.0 and by["0"]["d_index"]["split"] is False


def test_summary_passes_text_leaves_through():
    assert ps.summarize([{"far_window": "match", "n": 2}, {"far_window": "match", "n": 4}]) == \
        {"far_window": "match", "n": {"mean": 3.0, "sd": float(np.std([2, 4], ddof=1)), "n": 2}}
