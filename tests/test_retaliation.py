"""맞받아침의 바탕 셈(retaliation) 시험 — 일화 · 구경꾼 · 세 때 · 반사 · 순열 · 낱말은 합성 자료로,
끝에 작은 세계로 "세계를 안 건드린다"와 해 되짚기가 재회 도구와 같은지를 본다.

    python3 -m pytest -q tests/test_retaliation.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import reencounter as re_  # noqa: E402
import retaliation as rt_  # noqa: E402

W = H = 200.0
# v = 1 · 친 개체 o = 2(거리 1.5) · 겨눈 구경꾼 k = 3(거리 1.6 — 제 가장 가까운 이웃이 v) · 느슨한 구경꾼 m = 4(거리 2.2 — 제 가장
# 가까운 이웃은 5) · 5는 v에게 안 닿는다
POS = {1: (50.0, 50.0), 2: (51.5, 50.0), 3: (48.4, 50.0), 4: (50.0, 52.2), 5: (50.0, 53.5)}


def _arrs(pos):
    ids = np.array(sorted(pos), dtype=np.int64)
    return ids, np.array([pos[i][0] for i in ids.tolist()]), np.array([pos[i][1] for i in ids.tolist()])


def _snap(r, step, pos, asleep=()):
    ids, x, y = _arrs(pos)
    r.snapshot(step, ids, x, y, np.array([i not in asleep for i in ids.tolist()]))


def _hit(r, t, pos, pairs, brain=(), on=(), asleep=(), amt=None):
    """pairs = [(가해 번호, 피해 번호)] · brain = 뇌가 고른 가해 번호 · on = 맞히지 못했어도 공격을 건 번호 · amt = {번호: 출력}."""
    ids, x, y = _arrs(pos)
    at = {i: q for q, i in enumerate(ids.tolist())}
    att = {a for a, _ in pairs} | set(on)
    kw = {} if amt is None else {"amt": np.array([amt.get(i, 1.0) for i in ids.tolist()])}
    r.hits(t, ids, x, y, np.array([i not in asleep for i in ids.tolist()]), np.array([i in att for i in ids.tolist()]),
           np.array([i in brain for i in ids.tolist()]), [(at[a], at[v]) for a, v in pairs], **kw)


def _new(**kw):
    r = rt_.Retal(W, H, ctrl_per_snap=kw.pop("ctrl_per_snap", 0), **kw)
    r.counting = True
    return r


def _run_out(r, pos, upto=1200, start=110, step=10):
    for s in range(start, upto + 1, step):
        _snap(r, s, pos)
    return r.close_block()


def test_hit_pairs_follows_the_reencounter_rule():
    rng = np.random.default_rng(3)
    x, y = rng.uniform(0, 30, 60), rng.uniform(0, 30, 60)
    ids = np.arange(100, 160)
    touch = np.where(rng.random(60) < 0.5, 2.0, 1.0)
    on = rng.random(60) < 0.5
    got = rt_.hit_pairs(x, y, touch, on, 30.0, 30.0, 2.5)
    assert len(got) > 3
    assert [(int(ids[a]), int(ids[v])) for a, v in got] == re_.find_hits(ids, x, y, touch, on, 30.0, 30.0, 2.5)


def test_episode_with_bystanders_three_times_and_two_kinds():
    r = _new()
    _snap(r, 0, POS)                                      # 모두 아는 사이가 된다(맞은 스텝 100 → 100스텝 이상)
    _hit(r, 100, POS, [(2, 1)])                           # o가 v를 친다(충동)
    _hit(r, 105, POS, [(1, 2)], brain={1})                # 즉각 · 뇌가 고른 침
    _snap(r, 110, POS)
    _hit(r, 150, POS, [(1, 3)])                           # 구경꾼을 붙어 있는 동안 · 충동으로
    far = {**POS, 2: (120.0, 120.0)}
    _snap(r, 200, far)                                    # o가 곁을 떠난다
    _snap(r, 300, POS)                                    # 다시 닿는다
    _hit(r, 320, POS, [(1, 2)], brain={1})                # 재회 때
    b = _run_out(r, POS, start=310)
    tri = [ev for ev in b["tri"] if ev[4] == 1]
    assert tri == [[1, 0, 0b010001, [0b001000], 1]]
    assert [ev for ev in b["loose"] if ev[4] == 1] == [[1, 0, 0b010001, [0b001000, 0], 1]]
    assert b["tri_re"] == {"o_sep": 1, "o_recontact": 1, "k_n": 1, "k_sep": 0, "k_recontact": 0}
    g = b["geo"]
    assert g["o_tri"]["nn_hit"] == [1, 1] and g["k_tri"]["nn_hit"] == [0, 1]
    assert g["o_tri"]["d"][0][0] == pytest.approx(1.5) and g["k_tri"]["d"][0][0] == pytest.approx(1.6)
    assert b["near"]["o_tri"][100] == [1, 1] and b["near"]["k_tri"][1000] == [1, 1]
    rr = rt_.ratios(b)
    assert rr["d"]["soon"] == 1.0 and rr["d"]["stay"] == -1.0 and rr["d"]["re"] == 1.0 and rr["d"]["any"] == 0.0
    assert rr["d"]["brain"] == 1.0 and rr["d"]["imp"] == -1.0 and rr["d"]["loose"] == 0.5


def test_same_step_counter_hit_is_old_style_only_and_freshness_rules():
    r = _new()
    _hit(r, 100, POS, [(2, 1), (1, 2)])                   # 같은 스텝의 맞공격: 둘 다 깨끗한 일화를 연다
    _hit(r, 600, POS, [(2, 1)])                           # 1,000스텝 안 — 새 일화가 아니다
    b = _run_out(r, POS, upto=1300)
    _hit(r, 1601, POS, [(2, 1)])                          # 마지막으로 친 뒤 1,000스텝 넘음 — 새 일화(v가 앞서 친 것은 1,501스텝 전이라 깨끗)
    e = b["ep"]
    assert e["n"] == 2 and e["clean"] == 2 and e["old_retal"] == 2 and e["retal"] == 1   # 1 → 2 일화에서는 600스텝의 침이 맞받아침이다
    assert e["refight_late"] == 2                         # 600스텝의 다시 침이 두 일화 모두에 적힌다(한쪽은 "다시 침", 한쪽은 "맞받아침")
    assert len(r.open) == 1 and r.open[0].t0 == 1601 and r.open[0].clean
    r2 = _new()
    _hit(r2, 100, POS, [(1, 2)])
    _hit(r2, 500, POS, [(2, 1)])                          # v가 앞선 1,000스텝에 o를 쳤다 — 깨끗하지 않다(구경꾼을 안 단다)
    assert [ep.clean for ep in r2.open] == [True, False] and r2.open[1].ks == []


def test_bystander_exclusions_and_familiarity_match():
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 50, POS, [(4, 1)])                            # 4가 앞서 v를 쳤다 → 구경꾼에서 빠진다
    _hit(r, 100, POS, [(2, 1)], on={3})                   # 3은 그 스텝에 공격을 걸었다 → 빠진다
    assert r.open[-1].ks == []
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)], asleep={3})               # 자는 구경꾼은 느슨한 겹에만
    assert [(k.x, k.aim) for k in r.open[-1].ks] == [(3, False), (4, False)]
    r = _new()
    _snap(r, 0, {i: p for i, p in POS.items() if i != 3})  # 3은 v를 방금 처음 봤다(낯선 사이) — o는 아는 사이
    _snap(r, 90, POS)
    _hit(r, 100, POS, [(2, 1)])
    assert [(k.x, k.aim, k.fam) for k in r.open[-1].ks] == [(3, True, False), (4, False, True)]
    b = _run_out(r, POS)
    assert b["tri"] == [] and [ev[3] for ev in b["loose"]] == [[0]]


def test_reflex_window_death_and_recent_hit():
    r = _new()
    ids, _, _ = _arrs(POS)
    _hit(r, 100, POS, [(2, 1)])
    r.acts(100, ids, ids == 1)                            # 맞은 스텝의 출력은 안 센다
    assert r.open[0].reflex is False
    r.acts(111, ids, ids == 1)                            # 11스텝 뒤도 안 센다(그 앞 스텝들에 꺼져 있었다)
    for t in range(101, 111):
        r.acts(t, ids, ids == 99)
    assert r.open[0].reflex is False and not r.watch
    _hit(r, 2000, POS, [(2, 1)])
    r.acts(2010, ids, ids == 1)                           # 10스텝째는 센다
    assert r.open[1].reflex is True
    _hit(r, 2005, POS, [(3, 1)])                          # 앞선 10스텝에 이미 맞았다 → 반사 셈에 안 든다
    assert r.open[2].reflex is None
    _hit(r, 4000, POS, [(2, 1)])
    r.acts(4001, ids[ids != 1], np.zeros(4, bool))        # 10스텝 안에 죽으면 뺀다
    assert r.open[3].reflex_dead is True
    b = _run_out(r, POS, upto=5200, start=4010)
    assert b["reflex"]["hit"] == [1, 2, 1]


def test_controls_pick_aimed_but_unhit_individuals():
    r = _new(ctrl_per_snap=5)
    _hit(r, 95, POS, [(5, 4)])                            # 4는 방금 맞았다 → 대조에서 빠진다(5도: 저를 겨눈 4와 서로 친 사이)
    _snap(r, 100, POS)
    got = sorted((ep.v, ep.o) for ep in r.open if ep.kind == "ctrl")
    assert got == [(1, 2), (2, 1)]                        # v = 1을 겨눈 것은 2 · 3 — 번호가 작은 쪽 / 2를 겨눈 것은 1 / 4 · 5 짝은 서로 친 사이
    assert all(ep.t0 == 99 and ep.reflex is False for ep in r.open if ep.kind == "ctrl")
    b = _run_out(r, POS, upto=1100)
    assert b["ctrl"]["n"] >= 2 and b["reflex"]["ctrl"][0] == 0 and b["reflex"]["ctrl"][2] == 0


def test_event_d_and_permutation():
    lop = [[1, 0, 1, [0, 0], v] for v in range(40)]       # 늘 o만 친다
    even = [[1, 0, 1, [1], v] for v in range(20)] + [[1, 0, 0, [0], v] for v in range(20)]
    assert rt_.event_d(lop, rt_.SEL["any"])["d"] == 1.0 and rt_.event_d(even, rt_.SEL["any"])["d"] == 0.0
    assert rt_.event_d(lop, rt_.SEL["re"])["d"] == 0.0
    p1, p0 = rt_.perm_test(lop, rt_.SEL["any"], 2000), rt_.perm_test(even, rt_.SEL["any"], 2000)
    assert p1["p"] < 0.01 and p1["p_v"] < 0.01 and p1["exp"] == pytest.approx(40 / 3) and p1["ret_o"] == 40 and p1["ret_k"] == 0
    assert p0["p"] == 1.0 and p0["obs"] == p0["exp"] == 20.0
    one_v = [[1, 0, 1, [0, 0], 7] for _ in range(40)]     # 같은 개체의 일화 마흔 — 묶으면 한 덩이라 가를 수 없다
    assert rt_.perm_test(one_v, rt_.SEL["any"], 2000)["p_v"] == 1.0


def test_t_helpers_match_tables():
    assert rt_.t_crit(5) == pytest.approx(2.571, abs=2e-3) and rt_.t_crit(11) == pytest.approx(2.201, abs=2e-3)
    assert rt_.t_two_sided_p(2.571, 5) == pytest.approx(0.05, abs=1e-3)
    v = rt_.with_t({"mean": 0.1, "sd": 0.1, "n": 6, "split": False, "pos": 6})
    assert v["t"] == pytest.approx(2.449, abs=1e-3) and v["ci95"][0] < 0 < v["ci95"][1]


def _sm(d_any, reflex=(0.0, 0.1), leave=(0.0, 0.1), d_re=(0.0, 0.1), d_imp=(0.0, 0.1), leave_hit=None):
    def v(m_sd):
        m, sd = m_sd
        return {"mean": m, "sd": sd, "n": 6, "split": abs(m) > 2 * sd, "pos": 6 if m > 0 else 0}

    def two(m_sd):                                        # 긴 Δ에는 부호를 뒤집은 값 — 가장 짧은 Δ만 읽어야 한다
        return {"100": v(m_sd), "300": v((-m_sd[0], m_sd[1]))}
    d = {k: v((0.0, 0.1)) for k in rt_.MAIN}
    d.update(any=v(d_any), re=v(d_re), imp=v(d_imp))
    return {"d": d, "reflex_d": v(reflex), "leave": two(leave), "leave_hit": two(leave if leave_hit is None else leave_hit),
            "nn_d": v((0.0, 0.1))}


def _pool(p=0.5, n=1000, ret=(40, 40), p_re=0.5):
    base = {"n": n, "p": p, "ret_o": ret[0], "ret_k": ret[1]}
    return {**{k: dict(base) for k in rt_.MAIN}, "re": {**base, "p": p_re}}


def test_verdict_words():
    f = rt_.verdict
    assert f(_sm((0.1, 0.01)), _pool(0.001), 6, 1.0)["main"] == "해친 상대를 가려서 더 친다"
    assert f(_sm((-0.1, 0.01)), _pool(0.001), 6, 1.0)["main"] == "해친 상대를 가려서 덜 친다"
    one = f(_sm((0.1, 0.01)), _pool(0.2), 6, 1.0)
    assert one["main"].startswith("해친 상대를 가려 치지 않는다") and one["notes"] == ["바탕 하나만 넘음(㉮ 토막 여섯)"]
    assert f(_sm((0.1, 0.2)), _pool(0.001), 6, 1.0)["notes"] == ["바탕 하나만 넘음(㉯ 순열)"]
    assert f(_sm((0.0, 0.1)), _pool(0.5), 6, 1.0)["notes"] == []
    assert f(_sm((0.1, 0.01)), _pool(0.001, n=299), 6, 1.0)["main"] == "셈 모자람"
    assert f(_sm((0.1, 0.01)), _pool(0.001, ret=(15, 14)), 6, 1.0)["main"] == "셈 모자람"
    assert f(_sm((0.1, 0.01)), _pool(0.001), 6, 0.9)["main"].startswith("도구 깨짐")
    assert f(_sm((0.1, 0.01)), _pool(0.001), 6, None)["main"].startswith("해 없음")
    notes = f(_sm((0.0, 0.1), d_re=(0.1, 0.01), d_imp=(0.1, 0.01)), _pool(0.5, p_re=0.01), 6, 1.0)["notes"]
    assert len(notes) == 2 and notes[0].startswith("재회 때 가름") and notes[1].startswith("기회의 눈금이 어긋남")
    w = f(_sm((0.0, 0.1), reflex=(0.2, 0.01), leave=(-0.2, 0.01)), _pool(), 6, 1.0)
    assert (w["reflex"], w["leave"], w["leave_hit"]) == ("맞으면 친다(반사가 있다)", "해친 상대를 가려 떠난다", "맞으면 떠난다")
    w = f(_sm((0.0, 0.1), reflex=(-0.2, 0.01), leave=(0.2, 0.01)), _pool(), 6, 1.0)
    assert (w["reflex"], w["leave"], w["leave_hit"]) == ("맞으면 움츠린다", "해친 상대 곁에 가려 남는다", "맞으면 남는다")
    w = f(_sm((0.0, 0.1)), _pool(), 6, 1.0)
    assert (w["reflex"], w["leave"], w["leave_hit"]) == ("맞아도 공격 출력이 안 달라진다", "가려 떠나지 않는다", "맞아도 안 떠난다")
    w = f(_sm((0.0, 0.1), leave=(-0.2, 0.01), leave_hit=(0.2, 0.01)), _pool(), 6, 1.0)
    assert (w["leave"], w["leave_hit"]) == ("해친 상대를 가려 떠난다", "맞으면 남는다")


def test_verdict_edges():
    f = rt_.verdict
    assert f(_sm((0.1, 0.01)), _pool(0.001), 6, 1.1)["main"].startswith("도구 깨짐")           # 되짚기 비의 위 끝
    ok = "해친 상대를 가려서 더 친다"
    assert f(_sm((0.1, 0.01)), _pool(0.001, n=300), 6, 1.0)["main"] == ok                      # 문턱은 "아래"다(300 · 30은 선다)
    assert f(_sm((0.1, 0.01)), _pool(0.001, ret=(16, 14)), 6, 1.0)["main"] == ok               # 맞받아침은 o 쪽 + 구경꾼 쪽
    sm = _sm((0.1, 0.01))
    sm["d"]["any"]["n"] = 5                                                                    # 값이 안 나온 토막이 있다
    assert f(sm, _pool(0.001), 6, 1.0)["main"] == "셈 없음"
    sm = _sm((0.0, 0.1), reflex=(0.2, 0.01))
    sm["reflex_d"]["n"] = 5
    assert f(sm, _pool(), 6, 1.0)["reflex"] == "셈 없음"
    # 재회 덧 줄은 바탕 둘(토막 가름 · 순열 p)을 다 넘을 때만
    assert f(_sm((0.0, 0.1), d_re=(0.1, 0.01)), _pool(0.5, p_re=0.5), 6, 1.0)["notes"] == []
    assert f(_sm((0.0, 0.1), d_re=(0.1, 0.2)), _pool(0.5, p_re=0.01), 6, 1.0)["notes"] == []


def test_ratios_from_a_hand_made_block():
    b = rt_._empty_block(rt_.DELTAS)
    b["ep"].update(n=10, clean=8, sep=4, recontact=2, old_retal=4, old_retal_brain=1)
    b["tri"] = [[1, 1, 1, [0], 1], [0, 0, 0, [1], 2]]       # 아는 사이 · 뇌가 고른 해: o만 침 / 낯선 사이 · 충동 해: 구경꾼만 침
    b["near"]["o_all"][100], b["near"]["o_clean"][100] = [1, 4], [1, 2]
    b["near"]["o_tri"][100], b["near"]["k_tri"][100], b["near"]["ctrl"][100] = [3, 4], [1, 4], [1, 10]
    g = b["geo"]
    g["o_tri"]["d"][0], g["k_tri"]["d"][0], g["o_clean"]["d"][0], g["ctrl"]["d"][0] = [2.0, 2], [6.0, 2], [4.0, 2], [1.0, 2]
    g["o_tri"]["nn"], g["k_tri"]["nn"], g["o_clean"]["nn"] = [3, 4], [1, 4], [1, 10]
    g["o_tri"]["nn_hit"], g["k_tri"]["nn_hit"] = [1, 1], [0, 1]
    b["reflex"] = {"hit": [1, 4, 4], "ctrl": [1, 10, 0]}
    b["ctrl"] = {"n": 10, "ret": 2, "fwd": 5}
    r = rt_.ratios(b)
    assert (r["d"]["known"], r["d"]["novel"], r["d"]["brain_hit"], r["d"]["imp_hit"]) == (1.0, -1.0, 1.0, -1.0)
    assert r["leave"]["100"] == pytest.approx(0.5) and r["leave_hit"]["100"] == pytest.approx(0.4)
    assert r["approach"]["0"] == pytest.approx(-2.0) and r["approach_hit"]["0"] == pytest.approx(1.5)
    assert r["nn_d"] == pytest.approx(0.5) and r["nn_hit_d"] == 1.0
    assert r["reflex_hit"] == 0.25 and r["reflex_ctrl"] == 0.1 and r["reflex_d"] == pytest.approx(0.15)
    assert r["recontact_given_sep"] == 0.5 and r["old_retal_brain_share"] == 0.25
    assert (r["ctrl_ret"], r["ctrl_fwd"]) == (0.2, 0.5) and r["tri_share"] == 0.25 and r["tri_share_all"] == 0.2


def test_pooled_cells_and_two_sided_permutation():
    b = rt_._empty_block(rt_.DELTAS)
    b["tri"] = [[1, 0, 0b000001, [0], v] for v in range(5)]                 # 즉각 · 뇌가 고른 침으로 o만
    b["loose"] = [[1, 0, 0, [0b000010, 0], v] for v in range(5)]            # 느슨한 겹에서는 구경꾼만
    pooled = rt_.pooled_perm([b], n_perm=200)
    assert (pooled["soon"]["ret_o"], pooled["brain"]["ret_o"], pooled["re"]["ret_o"], pooled["imp"]["ret_o"]) == (5, 5, 0, 0)
    assert (pooled["loose"]["n"], pooled["loose"]["ret_o"], pooled["loose"]["ret_k"]) == (5, 0, 5)
    mixed = [[1, 0, 1, [0], v] for v in range(20)] + [[1, 0, 0, [1], v] for v in range(20)]   # 잰 수 = 기대(20) · 분포는 흩어진다
    assert rt_.perm_test(mixed, rt_.SEL["any"], 2000)["p"] == 1.0                              # 양쪽이면 1 — 한쪽만 세면 0.56쯤
    v = rt_.with_t({"mean": 2.5706 * 0.1 / 6 ** 0.5, "sd": 0.1, "n": 6, "split": False, "pos": 6})
    assert v["p"] == pytest.approx(0.05, abs=1e-3)                                             # 자유도 n − 1


def test_keys_boundaries_of_windows_and_familiarity():
    assert rt_._key(5, 3) == rt_._key(3, 5) == int(re_.pair_key(np.array([3]), np.array([5]))[0])
    x, y = np.array([10.0, 14.0, 40.0]), np.array([10.0, 10.0, 10.0])
    assert rt_.nearest_touching(x, y, 0, W, H, 2.5) == -1 and rt_.nearest_touching(x, y, 0, W, H, 4.5) == 1
    r = _new()
    _snap(r, 1, POS)
    _hit(r, 100, POS, [(2, 1)])                           # 스텝 100의 끝 = 스냅숏 101 → 처음 곁(1)부터 꼭 100스텝: 아는 사이
    assert r.open[-1].arm.fam is True and r.open[-1].arm.fwd == 0
    _hit(r, 100, POS, [(1, 2)])                           # 번호가 큰 쪽이 v여도 같은 짝 열쇠
    assert r.open[-1].arm.fam is True
    r = _new()
    _snap(r, 2, POS)
    _hit(r, 100, POS, [(2, 1)])                           # 99스텝 — 낯선 사이
    assert r.open[-1].arm.fam is False
    r = _new()
    _hit(r, 100, POS, [(2, 1)])
    _hit(r, 110, POS, [(1, 2)])                           # 10스텝째까지가 즉각(충동만의 침)
    assert r.open[0].arm.ret == 0b000010 and r.open[0].arm.old == 0b10
    _hit(r, 1100, POS, [(2, 1)])                          # 꼭 1,000스텝 뒤: 새 일화가 아니고(> 1,000이어야 연다) 창 안의 다시 침이다
    assert [(ep.o, ep.v) for ep in r.open] == [(2, 1), (1, 2)] and r.open[0].arm.fwd == 0b001000
    _hit(r, 2101, POS, [(2, 1)])                          # 1,001스텝 뒤 — 새 일화
    assert [(ep.o, ep.v, ep.t0) for ep in r.open][-1] == (2, 1, 2101)
    r = _new()
    _hit(r, 100, POS, [(2, 1)])
    _hit(r, 1100, POS, [(1, 2)], brain={1})               # 창의 끝 스텝(1,000스텝 뒤)의 맞받아침도 센다
    assert r.open[0].arm.old == 0b01 and r.open[0].arm.ret == 0b000100
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 50, POS, [(1, 4)])                            # v가 앞서 4를 쳤다 → 4는 구경꾼에서 빠진다
    _hit(r, 100, POS, [(2, 1)])
    assert [k.x for k in r.open[-1].ks] == [3]
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(3, 1)])                           # 친 개체가 v의 가장 가까운 이웃이 아닌 일화(가장 가까운 것은 구경꾼 2)
    ep = r.open[-1]
    assert ep.arm.nn_hit is False and ep.arm.d0 == pytest.approx(1.6)
    assert [(k.x, k.aim, k.nn_hit) for k in ep.ks] == [(2, True, True), (4, False, False)] and ep.ks[0].d0 == pytest.approx(1.5)
    r = _new()
    _hit(r, 2000, POS, [(2, 1)])
    _hit(r, 2010, POS, [(3, 1)])                          # 앞선 10스텝 안(꼭 10스텝 앞)에 맞았다 → 반사 셈에 안 든다
    assert [ep.reflex for ep in r.open] == [False, None]


def test_reflex_reads_every_step_of_the_window_and_unsorted_ids():
    ids, _, _ = _arrs(POS)
    r = _new()
    _hit(r, 100, POS, [(2, 1)])
    for t in range(101, 111):
        r.acts(t, ids, ids == 99)                         # 열 스텝 내내 꺼져 있다
    assert r.open[0].reflex is False and not r.watch
    r = _new()
    _hit(r, 100, POS, [(2, 1)])
    for t in range(101, 110):
        r.acts(t, ids, ids == 99)
    assert 1 in r.watch                                   # 아홉 스텝 뒤에도 아직 지켜본다
    r.acts(110, ids[::-1], ids[::-1] == 1)                # 10스텝째에 켜짐 · 번호가 거꾸로 온다
    assert r.open[0].reflex is True and not r.watch


def test_counters_by_time_kind_and_cleanliness():
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)])
    _hit(r, 105, POS, [(1, 2)], brain={1})                # 즉각 · 뇌가 고른 맞받아침(1 → 2 일화는 안 깨끗하다)
    e = _run_out(r, POS, upto=1300)["ep"]
    assert (e["n"], e["clean"], e["with_k"]) == (2, 1, 1)
    assert (e["retal"], e["retal_brain"], e["old_retal"], e["old_retal_brain"]) == (1, 1, 1, 1)
    assert (e["refight_late"], e["refight_re"]) == (0, 0)  # 즉각의 침은 "10스텝 넘어 다시 침"이 아니다
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)])
    _hit(r, 150, POS, [(1, 2)])                           # 붙어 있는 동안 · 충동만의 맞받아침
    b = _run_out(r, POS, upto=1300)
    e = b["ep"]
    assert (e["retal"], e["retal_brain"], e["old_retal"], e["old_retal_brain"]) == (1, 0, 1, 0)
    assert (e["refight_late"], e["refight_re"]) == (1, 0)  # 10스텝 넘어 다시 침(2 → 1 일화에만) — 떠난 적은 없다
    assert b["near"]["o_all"][100] == [2, 2] and b["near"]["o_clean"][100] == [1, 1]
    assert b["geo"]["o_tri"]["nn"] == [101, 101] and b["geo"]["k_tri"]["nn"] == [0, 101]   # 창 안의 스냅숏 101장 · v의 가장 가까운 이웃은 o
    assert b["contam"] == [0, 1]
    r = rt_.Retal(W, H, ctrl_per_snap=0)                  # 예열(counting 꺼짐)에 닫힌 일화는 안 센다
    _hit(r, 100, POS, [(2, 1)])
    assert _run_out(r, POS)["ep"]["n"] == 0


def test_leaving_recontact_distance_and_wrap():
    far = {**POS, 2: (120.0, 120.0), 3: (20.0, 120.0)}
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)])
    _snap(r, 110, POS)
    b = _run_out(r, far, start=120)                       # o와 구경꾼이 떠나 안 돌아온다
    assert b["tri_re"] == {"o_sep": 1, "o_recontact": 0, "k_n": 1, "k_sep": 1, "k_recontact": 0}
    assert b["near"]["o_tri"][100] == [0, 1] and b["near"]["k_tri"][100] == [0, 1] and b["ep"]["sep"] == 1
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)])
    _snap(r, 110, POS)
    _snap(r, 200, far)
    _snap(r, 300, {**POS, 2: (60.0, 50.0)})               # 곁(거리 10)으로 돌아왔으나 닿지는 않는다
    assert (r.open[0].arm.sep, r.open[0].arm.recontact) == (True, False)
    _snap(r, 310, POS)
    assert r.open[0].arm.recontact is True
    edge = {1: (0.5, 50.0), 2: (199.0, 50.0)}             # 세계 둘레를 넘어 닿는 짝(거리 1.5)
    r = _new()
    _hit(r, 100, edge, [(2, 1)])
    _snap(r, 110, edge)
    _snap(r, 120, {**edge, 2: (198.5, 50.0)})             # 맞은 뒤 첫 스냅숏에서 10스텝: 거리 2.0
    b = _run_out(r, {**edge, 2: (197.5, 50.0)}, start=130)
    d = b["geo"]["o_clean"]["d"]
    assert d[0] == [pytest.approx(1.5), 1] and d[10] == [pytest.approx(2.0), 1] and d[100] == [pytest.approx(3.0), 1]


def test_controls_rules_one_by_one():
    def ctrls(r):
        return sorted((ep.v, ep.o) for ep in r.open if ep.kind == "ctrl")

    r = _new(ctrl_per_snap=9)
    _snap(r, 100, POS, asleep={2})                        # 자는 개체는 "겨눈 개체"가 못 된다 → v′ = 1의 짝은 3
    assert ctrls(r) == [(1, 3), (2, 1), (4, 5), (5, 4)]
    r.ctrl_per_snap = 0
    _hit(r, 150, POS, [(1, 3)])                           # 대조의 v′가 겨눈 개체를 친다(거꾸로는 아니다)
    b = _run_out(r, POS, upto=1200, start=110)
    assert b["ctrl"] == {"n": 4, "ret": 1, "fwd": 0} and b["reflex"]["ctrl"][1] == 4 and b["reflex"]["hit"][1] == 1
    r = _new(ctrl_per_snap=9)
    _hit(r, 89, POS, [(3, 1)])                            # v′ = 1은 꼭 10스텝 앞에 (남에게) 맞았다 → 대조에서 빠진다
    _snap(r, 100, POS)
    assert ctrls(r) == [(2, 1), (4, 5), (5, 4)]
    r = _new(ctrl_per_snap=9)
    _hit(r, 50, POS, [(2, 1)])                            # 2가 1을 친 내력 → 짝 (1, 2) · (2, 1)은 빠지고 v′ = 1의 짝은 3
    _snap(r, 100, POS)
    assert ctrls(r) == [(1, 3), (4, 5), (5, 4)]
    r = _new(ctrl_per_snap=1)
    _snap(r, 100, POS)
    assert len(ctrls(r)) == 1                             # 스냅숏마다 정한 수까지만


def test_double_hit_in_one_step_enters_the_reflex_count_once():
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1), (3, 1)])                   # v가 같은 스텝에 둘에게 맞는다 — 일화는 둘, 반사 셈은 한 번
    assert [ep.reflex for ep in r.open] == [False, None] and len(r.watch[1]) == 1
    _hit(r, 100 + 11, POS, [(4, 1)])                      # 10스텝이 지난 뒤의 새 해는 다시 센다
    assert r.open[2].reflex is False
    b = _run_out(r, POS, upto=1300)
    assert b["ep"]["n"] == 3 and b["reflex"]["hit"][1] == 2


def test_alive_only_events_and_death_counts():
    six = {**POS, 6: (50.0, 48.3)}                        # 겨눈 구경꾼 둘(3 · 6 — 6의 가장 가까운 닿는 이웃도 v)

    def run(gone, hit_k=True):
        r = _new()
        _snap(r, 0, six)
        _hit(r, 100, six, [(2, 1)])
        assert [(k.x, k.aim) for k in r.open[-1].ks] == [(3, True), (4, False), (6, True)]
        _snap(r, 110, six)
        if hit_k:
            _hit(r, 150, six, [(1, 3)])                   # v가 구경꾼 3을 친다(붙어 있는 동안 · 충동)
        return _run_out(r, {i: p for i, p in six.items() if i not in gone}, start=200)

    b = run(gone=())
    assert b["tri"] == b["tri_alive"] == [[1, 0, 0, [0b001000, 0], 1]] and b["tri_dead"] == {"v": 0, "o": 0, "k": 0}
    b = run(gone={3})                                     # 맞받아침을 받은 구경꾼이 죽는다 → 산 구경꾼만으로
    assert b["tri"] == [[1, 0, 0, [0b001000, 0], 1]] and b["tri_alive"] == [[1, 0, 0, [0], 1]]
    assert b["tri_dead"] == {"v": 0, "o": 0, "k": 1}
    rr = rt_.ratios(b)
    assert rr["d"]["any"] == -0.5 and rr["d"]["alive"] == 0.0 and rr["tri_alive_n"] == 1
    assert rr["tri_dead"] == {"v": 0.0, "o": 0.0, "k": 0.5}
    b = run(gone={3, 6})                                  # 겨눈 구경꾼이 다 죽으면 뺀다
    assert len(b["tri"]) == 1 and b["tri_alive"] == [] and b["tri_dead"] == {"v": 0, "o": 0, "k": 2}
    assert rt_.ratios(b)["d"]["alive"] is None
    b = run(gone={2})                                     # 친 개체가 죽는다
    assert len(b["tri"]) == 1 and b["tri_alive"] == [] and b["tri_dead"] == {"v": 0, "o": 1, "k": 0}
    b = run(gone={1})                                     # v가 죽는다 — o · 구경꾼 쪽 죽음으로는 안 센다
    assert len(b["tri"]) == 1 and b["tri_alive"] == [] and b["tri_dead"] == {"v": 1, "o": 0, "k": 0}
    assert rt_.ratios(b)["tri_alive_n"] == 0 and run(gone=())["contam"] == [0, 2]   # v가 구경꾼을 친 것은 오염이 아니다
    r = _new()
    _snap(r, 0, six)
    _hit(r, 100, six, [(2, 1)])
    _snap(r, 110, six)
    _hit(r, 150, six, [(3, 1)])                           # 구경꾼이 그 뒤 v를 친다 — 오염
    _snap(r, 200, {i: p for i, p in six.items() if i != 2})          # o가 먼저 죽고
    b = _run_out(r, {i: p for i, p in six.items() if i not in (1, 2)}, start=300)   # 그 뒤 v가 죽는다
    # 세 개체 일화 둘(2 → 1 · 3 → 1 — 뒤의 것은 구경꾼이 6뿐): v의 죽음은 둘 다에, o의 죽음은 앞의 것에만
    assert b["tri_dead"] == {"v": 2, "o": 1, "k": 0} and b["contam"] == [1, 3]
    pooled = rt_.pooled_perm([run(gone={3}), run(gone=())], n_perm=200)
    assert pooled["alive"]["n"] == 2 and pooled["alive"]["ret_k"] == 1 and pooled["any"]["ret_k"] == 2


def test_three_way_share_of_all_episodes():
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)])                           # 깨끗한 세 개체 일화
    _hit(r, 200, POS, [(1, 2)])                           # 1 → 2 일화: 2가 앞서 1을 쳤으니 깨끗하지 않다
    b = _run_out(r, POS, upto=1400)
    rr = rt_.ratios(b)
    assert (b["ep"]["n"], b["ep"]["clean"], len(b["tri"])) == (2, 1, 1)
    assert rr["tri_share"] == 1.0 and rr["tri_share_all"] == 0.5


# ---------------------------------------------------------------- 작은 세계
def _world(bias=0.0, impulse=0.2):
    from kkumteul.world import World
    from test_stages import small
    w = World(small("ext", conflict_enabled=True, norm_measure=True, norm_impulse=impulse, norm_impulse_len=5))
    w.s.bout[:, 8] = bias                                 # 0 = 뇌가 고른 공격과 충동이 섞이게
    w.run(200)
    return w


def _spy(monkeypatch, world):
    """Retal이 불린 때(세계의 스텝 번호)와 받은 것을 적는다."""
    seen = {"hits": [], "acts": [], "snap": [], "close": [], "imp_only": 0, "brain": 0, "att_on": True}
    real = {n: getattr(rt_.Retal, n) for n in ("hits", "acts", "snapshot", "close_block")}

    def hits(self, step, ids, x, y, awake, on, brain, pairs, amt=None):
        seen["hits"].append((int(step), int(world.step_no)))
        seen["imp_only"] += int((np.asarray(on) & ~np.asarray(brain)).sum())
        seen["brain"] += int(np.asarray(brain).sum())
        seen["att_on"] &= all(bool(on[a]) for a, _ in pairs)
        seen["amt"] = seen.get("amt", 0.0) + float(sum(amt[a] for a, _ in pairs))
        seen["amt_lo"] = min(seen.get("amt_lo", 9.0), *(float(amt[a]) for a, _ in pairs)) if pairs else seen.get("amt_lo", 9.0)
        return real["hits"](self, step, ids, x, y, awake, on, brain, pairs, amt=amt)

    def acts(self, step, ids, brain_on):
        seen["acts"].append((int(step), int(world.step_no)))
        return real["acts"](self, step, ids, brain_on)

    def snapshot(self, step, *a):
        seen["snap"].append(int(step))
        return real["snapshot"](self, step, *a)

    def close_block(self):
        seen["close"].append(int(world.step_no))
        return real["close_block"](self)

    for n, f in (("hits", hits), ("acts", acts), ("snapshot", snapshot), ("close_block", close_block)):
        monkeypatch.setattr(rt_.Retal, n, f)
    return seen


def test_measure_feeds_steps_and_brain_versus_impulse(monkeypatch):
    a = _world(bias=-50.0)                                # 뇌는 공격을 안 고른다 — 해는 모두 충동
    seen = _spy(monkeypatch, a)
    start = int(a.step_no)
    out = rt_.measure(a, burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    assert seen["snap"] == list(range(start, start + 251, 10)) and seen["close"] == [start + 150, start + 250]
    assert len(seen["acts"]) == 250 and all(t == now - 1 for t, now in seen["acts"])     # 스텝 t의 출력은 t로 넘긴다
    assert len(seen["hits"]) > 20 and all(t == now - 1 for t, now in seen["hits"])
    assert seen["brain"] == 0 and seen["imp_only"] > 0 and seen["att_on"]                # on = 충동까지 · brain = 뇌만
    rh = [bk["reflex"]["hit"] for bk in out["blocks"]]
    assert sum(c[1] for c in rh) > 10 and sum(c[0] for c in rh) == 0
    assert sum(bk["ep"]["brain_hit"] for bk in out["blocks"]) == 0
    assert seen["amt_lo"] == 1.0 and seen["amt"] > 20            # 충동 침의 출력은 1
    tot = [bk["tot"] for bk in out["blocks"]]
    assert sum(t["hits"] for t in tot) == out["hits_found"] and sum(t["amt"] for t in tot) == out["hits_found"]
    assert all(t["pop_steps"] > 100 and t["steps"] == 100 and t["dmg"] == 0.2 and t["food_e"] > 0 for t in tot)
    monkeypatch.undo()
    b = _world(bias=50.0, impulse=0.0)                    # 뇌가 늘 공격을 고른다
    out = rt_.measure(b, burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    rh = [bk["reflex"]["hit"] for bk in out["blocks"]]
    n = sum(bk["ep"]["n"] for bk in out["blocks"])
    assert sum(c[1] for c in rh) > 0 and sum(c[0] for c in rh) == sum(c[1] for c in rh)
    assert n > 10 and sum(bk["ep"]["brain_hit"] for bk in out["blocks"]) == n
    c = _world(bias=0.3, impulse=0.0)                     # 뇌 출력 tanh(0.3쯤) — 출력의 합이 해의 수보다 작다
    out = rt_.measure(c, burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    hits, amt = sum(bk["tot"]["hits"] for bk in out["blocks"]), sum(bk["tot"]["amt"] for bk in out["blocks"])
    assert hits > 10 and 0.0 < amt < 0.9 * hits


def test_tool_does_not_perturb_the_world_and_matches_the_reencounter_hits():
    a, b, c = _world(), _world(), _world()
    d = _world()
    d.run(50)
    eat_at_count_start = int(d.s.counters[9])              # 예열 50스텝 뒤의 끼니 계수기(C_EATEN)
    out = rt_.measure(a, burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    b.run(250)
    assert a.step_no == b.step_no and a.state_hash() == b.state_hash()
    ref = re_.measure(c, burn=50, seg=100, n_seg=2, every=10)
    assert out["harm"] and out["hits_engine"] == ref["hits_engine"] > 50 and out["hits_found"] == ref["hits_found"]
    assert sum(bk["ep"]["n"] for bk in out["blocks"]) > 10 and sum(bk["ctrl"]["n"] for bk in out["blocks"]) > 0
    sm = rt_.build_summary(out["segments"])
    pooled = rt_.pooled_perm(out["blocks"], n_perm=200)
    assert "alive" in sm["d"] and "alive" in pooled and "tri_share_all" in sm and "k" in sm["tri_dead"]
    assert all(len(bk["tri_alive"]) <= len(bk["tri"]) for bk in out["blocks"])
    for bk in out["blocks"]:                              # 끈질김 칸: 짝 수가 일화 수와 맞고 깬 쪽은 모두의 부분이다
        f = bk["fwd"]
        assert f["o_all"]["n"] == bk["ep"]["n"] and f["o_clean"]["n"] == bk["ep"]["clean"] and f["ctrl"]["n"] == bk["ctrl"]["n"]
        assert f["o_withk"]["n"] == bk["ep"]["with_k"] and f["o_tri"]["n"] == len(bk["tri"])
        assert f["k_tri"]["n"] == bk["contam"][1]
        assert all(f[g]["n_awake"] <= f[g]["n"] and sum(f[g]["h_awake"]) <= sum(f[g]["h"]) <= bk["tot"]["hits"] * 3 for g in f)
    assert sum(sum(bk["fwd"]["o_all"]["h"]) for bk in out["blocks"]) > 0
    assert sum(bk["tot"]["eaten"] for bk in out["blocks"]) == int(a.s.counters[9]) - eat_at_count_start
    vd = rt_.verdict(sm, pooled, 2, out["hit_match"])
    rt_.print_summary(out, sm, pooled, vd, out=open("/dev/null", "w"))
    import json
    json.dumps({**out, "summary": sm, "pooled": pooled, "verdict": vd}, default=float)


def test_persistence_counts_forward_hits_by_lag_kind_and_wakefulness():
    r = _new()
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)])                           # 일화 1: o = 2가 v = 1을 친다(충동 구간 100 ~ 104)
    _hit(r, 101, POS, [(2, 1)])                           # 1스텝 뒤 · 같은 구간의 충동 침
    _hit(r, 103, POS, [(2, 1)], brain={2}, amt={2: 0.5})  # 3스텝 뒤 · 뇌가 고른 침(출력 0.5) — "같은 구간" 셈에는 안 든다
    _hit(r, 104, POS, [(2, 1)])                           # 4스텝 뒤 · 같은 구간
    _hit(r, 105, POS, [(2, 1)])                           # 5스텝 뒤 · 다음 구간
    _hit(r, 140, POS, [(3, 1)])                           # 겨눈 구경꾼 3이 40스텝 뒤에 v를 친다(일화 2를 연다 — 구경꾼은 4뿐)
    _hit(r, 700, POS, [(2, 1)])                           # 600스텝 뒤(51 ~ 칸 · 새 일화는 아니다)
    b = _run_out(r, POS)
    f = b["fwd"]
    assert (b["ep"]["n"], b["ep"]["clean"], len(b["tri"])) == (2, 2, 1)
    for g in ("o_all", "o_clean", "o_withk"):
        assert f[g]["n"] == f[g]["n_awake"] == 2 and f[g]["h"] == f[g]["h_awake"] == [1, 0, 1, 1, 1, 0, 1]
        assert f[g]["a"] == [1.0, 0.0, 0.5, 1.0, 1.0, 0.0, 1.0] and f[g]["same"] == [2, 2.0]
    assert f["o_tri"]["n"] == 1 and f["o_tri"]["h"] == [1, 0, 1, 1, 1, 0, 1]
    assert f["k_tri"]["n"] == 1 and f["k_tri"]["h"] == [0, 0, 0, 0, 0, 1, 0] and f["k_tri"]["same"] == [0, 0.0]
    assert f["ctrl"]["n"] == 0
    r = _new()                                            # 맞을 때 v가 자고 있으면 "깬 쪽" 칸에는 안 든다
    _snap(r, 0, POS)
    _hit(r, 100, POS, [(2, 1)], asleep={1})
    _hit(r, 102, POS, [(2, 1)])
    f = _run_out(r, POS)["fwd"]
    assert (f["o_clean"]["n"], f["o_clean"]["n_awake"]) == (1, 0)
    assert f["o_clean"]["h"] == [0, 1, 0, 0, 0, 0, 0] and sum(f["o_clean"]["h_awake"]) == 0 and f["k_tri"]["n_awake"] == 0
    r = _new(ctrl_per_snap=3)                             # 대조 짝: 겨눈 개체가 뒤에 친 것도 같은 칸으로 · v가 깼는지는 스냅숏에서
    _snap(r, 0, POS, asleep={1})
    ctrl = [ep for ep in r.open if ep.kind == "ctrl" and ep.v == 1]
    assert len(ctrl) == 1 and ctrl[0].v_awake is False
    _hit(r, 7, POS, [(ctrl[0].o, 1)])
    f = _run_out(r, POS, upto=1100, start=10)["fwd"]
    assert f["ctrl"]["n"] >= 1 and f["ctrl"]["h"][4] == 1 and f["ctrl"]["h_awake"][4] == 0


def test_persist_from_a_hand_made_block():
    b = rt_._empty_block(rt_.DELTAS)
    assert rt_.persist(b) is None and rt_.ratios(b)["persist"] is None       # 수입 칸이 없는 토막(옛 json · 합성 자료)
    b["tot"] = {"eaten": 100, "food_e": 1.0, "dmg": 0.2, "amt": 50.0, "hits": 50, "pop_steps": 1000, "steps": 10}
    f = b["fwd"]
    f["o_clean"].update(n=10, n_awake=8, h=[4, 3, 2, 1, 1, 1, 5], a=[4.0, 3.0, 2.0, 1.0, 1.0, 1.0, 5.0],
                        a_awake=[3.0, 2.0, 2.0, 1.0, 1.0, 0.0, 4.0], same=[6, 6.0])
    f["o_withk"].update(n=5, n_awake=4, a_awake=[1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0])
    f["k_tri"].update(n=4, n_awake=4, a=[0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 0.0], a_awake=[0.0, 0.0, 0.0, 0.0, 0.0, 2.0, 0.0])
    f["o_tri"].update(n=2, n_awake=2, a=[2.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0], a_awake=[2.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0])
    f["ctrl"].update(n=20, a=[0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 9.0])
    p = rt_.persist(b)
    ap = pytest.approx
    assert p["income"] == 100.0 and p["harm_share"] == ap(0.1) and p["eaten_per_step"] == ap(0.1)
    assert p["u_raw"] == ap(0.008) and p["u"] == ap(0.0)              # 3 ~ 50스텝 · 깬 v: 4 − 8 × 0.5
    assert p["u_all_raw"] == ap(0.024) and p["u_all"] == ap(0.014)    # 1 ~ 50스텝: 12 − 10 × 0.5
    assert p["u_late"] == ap(0.01) and p["u_withk"] == ap(0.0) and p["withk_share"] == ap(0.5)
    assert p["same_share"] == ap(0.5) and p["awake_share"] == ap(0.8) and p["rehit_per_ep"] == ap(1.2)
    assert (p["tri_o"], p["tri_k"], p["tri_o_mv"], p["tri_k_mv"], p["ctrl"]) == (ap(1.0), ap(0.5), ap(0.5), ap(0.5), ap(0.05))
    assert p["lag_share"][0] == ap(4 / 12) and len(p["lag_share"]) == 6 and p["lag_u"][6] == ap(0.01)
    sm = rt_.build_summary([rt_.ratios(b), rt_.ratios(b)])
    assert sm["persist"]["u_all"]["mean"] == ap(0.014) and "split" in sm["persist"]["u"] and len(sm["persist"]["lag_share"]) == 6
    assert "persist" not in rt_.build_summary([rt_.ratios(rt_._empty_block(rt_.DELTAS))])
