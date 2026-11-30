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


def _hit(r, t, pos, pairs, brain=(), on=(), asleep=()):
    """pairs = [(가해 번호, 피해 번호)] · brain = 뇌가 고른 가해 번호 · on = 맞히지 못했어도 공격을 건 번호."""
    ids, x, y = _arrs(pos)
    at = {i: q for q, i in enumerate(ids.tolist())}
    att = {a for a, _ in pairs} | set(on)
    r.hits(t, ids, x, y, np.array([i not in asleep for i in ids.tolist()]), np.array([i in att for i in ids.tolist()]),
           np.array([i in brain for i in ids.tolist()]), [(at[a], at[v]) for a, v in pairs])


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


def _sm(d_any, reflex=(0.0, 0.1), leave=(0.0, 0.1), d_re=(0.0, 0.1), d_imp=(0.0, 0.1)):
    def v(m_sd):
        m, sd = m_sd
        return {"mean": m, "sd": sd, "n": 6, "split": abs(m) > 2 * sd, "pos": 6 if m > 0 else 0}
    d = {k: v((0.0, 0.1)) for k in rt_.MAIN}
    d.update(any=v(d_any), re=v(d_re), imp=v(d_imp))
    return {"d": d, "reflex_d": v(reflex), "leave": {"100": v(leave)}, "leave_hit": {"100": v(leave)}}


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


# ---------------------------------------------------------------- 작은 세계
def _world():
    from kkumteul.world import World
    from test_stages import small
    w = World(small("ext", conflict_enabled=True, norm_measure=True, norm_impulse=0.2, norm_impulse_len=5))
    w.s.bout[:, 8] = 0.0                                  # 뇌가 고른 공격과 충동이 섞이게
    w.run(200)
    return w


def test_tool_does_not_perturb_the_world_and_matches_the_reencounter_hits():
    a, b, c = _world(), _world(), _world()
    out = rt_.measure(a, burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    b.run(250)
    assert a.step_no == b.step_no and a.state_hash() == b.state_hash()
    ref = re_.measure(c, burn=50, seg=100, n_seg=2, every=10)
    assert out["harm"] and out["hits_engine"] == ref["hits_engine"] > 50 and out["hits_found"] == ref["hits_found"]
    assert sum(bk["ep"]["n"] for bk in out["blocks"]) > 10 and sum(bk["ctrl"]["n"] for bk in out["blocks"]) > 0
    sm = rt_.build_summary(out["segments"])
    pooled = rt_.pooled_perm(out["blocks"], n_perm=200)
    vd = rt_.verdict(sm, pooled, 2, out["hit_match"])
    rt_.print_summary(out, sm, pooled, vd, out=open("/dev/null", "w"))
    import json
    json.dumps({**out, "summary": sm, "pooled": pooled, "verdict": vd}, default=float)
