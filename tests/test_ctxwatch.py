"""ctxwatch(닿은 대상의 맥락별 치기 몫) 시험: 세계를 안 바꿈, 꼬리표 세기, 섞기 대조, 다툼 세기를 손으로 만든 배열로.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_ctxwatch.py
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kkumteul.config import ACT_ATTACK, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

_spec = importlib.util.spec_from_file_location("ctxwatch", ROOT / "scripts" / "ctxwatch.py")
cw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cw)
bw = cw.bw


def _world(**kw) -> World:
    base = dict(world_w=96.0, world_h=96.0, max_agents=300, init_agents=150, food_cap=300, food_inflow=1.5,
                n_patches=3, min_agents=20, stats_every=100, frame_every=50, clip_every=300, clip_len=20,
                ckpt_every=400, keyframe_every=200, event_segment_steps=700, conflict_enabled=True, seed=4)
    w = World(Config.from_dict({**Config().to_dict(), **base, **kw}))
    w.s.bout[:, ACT_ATTACK] = 1.0
    return w


# ---------------------------------------------------------------- 손으로 만든 배열
def test_perm_diff_detects_label_effect_and_null():
    rng = np.random.default_rng(0)
    # 개체 8: A 줄에서는 늘 치고 B 줄에서는 안 친다 → 개체 성향은 같으니 섞으면 차이가 0 근처, 잰 차이는 1
    ids = np.repeat(np.arange(8), 20)
    a = np.tile(np.r_[np.ones(10, bool), np.zeros(10, bool)], 8)
    hit = a.copy()
    r = cw.perm_diff(ids, hit, a, ~a, 200, rng)
    assert r["obs"] == pytest.approx(1.0) and abs(r["perm_mean"]) < 0.05 and r["z"] > 10 and r["p"] == pytest.approx(1 / 201)
    # 꼬리표와 무관한 치기(개체마다 몫이 다름) → z가 작다
    p_i = np.repeat(rng.uniform(0.1, 0.9, 8), 20)
    hit2 = rng.random(160) < p_i
    r2 = cw.perm_diff(ids, hit2, a, ~a, 400, np.random.default_rng(1))
    assert abs(r2["z"]) < 3 and r2["p"] > 0.01
    # 한쪽 칸이 비면 None
    assert cw.perm_diff(ids, hit, a, np.zeros(160, bool), 10, rng) is None


def test_perm_diff_matches_row_level_shuffle():
    """초기하로 뽑은 분포가 줄별 순열(개체 안 꼬리표 섞기)과 같은 평균 · 표준편차를 낸다."""
    rng = np.random.default_rng(5)
    ids = np.repeat(np.arange(6), [7, 12, 5, 9, 20, 6])
    n = len(ids)
    a = rng.random(n) < 0.4
    hit = rng.random(n) < 0.3
    r = cw.perm_diff(ids, hit, a, ~a, 4000, np.random.default_rng(6))
    NA, NB = a.sum(), (~a).sum()
    ds = []
    for _ in range(4000):
        lab = a.copy()
        for g in range(6):
            m = np.flatnonzero(ids == g)
            lab[m] = rng.permutation(lab[m])
        ds.append(hit[lab].sum() / NA - hit[~lab].sum() / NB)
    assert r["obs"] == pytest.approx(hit[a].sum() / NA - hit[~a].sum() / NB)
    assert r["perm_mean"] == pytest.approx(np.mean(ds), abs=0.01)
    assert r["perm_sd"] == pytest.approx(np.std(ds, ddof=1), rel=0.08)


def _rec(rows):
    """(id, act, first, kin, color, retal, site) 줄 목록 → 열 묶음."""
    a = np.array(rows, dtype=np.float64)
    return {"id": a[:, 0].astype(np.int64), "act": a[:, 1].astype(np.float32), "rec_first": a[:, 2].astype(np.int8),
            "rec_kin": a[:, 3].astype(np.int8), "rec_color": a[:, 4].astype(np.int8), "rec_retal": a[:, 5].astype(np.int8),
            "rec_site": a[:, 6].astype(np.int8)}


def test_summarize_counts_cells_and_pairs():
    rows = []
    for i in range(3):      # 개체 셋: 친척에게는 늘 치고 남에게는 안 친다 · 되갚기 자리에서 반만 · 터 곁에서만 침
        rows += [(i, 1, 1, 1, 1, 1, 1)] * 6 + [(i, 0, 1, 1, 1, 1, 1)] * 6          # first=prior, kin, similar, retaliate, at_site
        rows += [(i, 0, 2, 2, 2, 3, 2)] * 6                                         # later, not_kin, dissimilar, none, away
    rows += [(9, 1, 0, 1, 0, 2, 2)] * 4                                              # first 없음 · color 없음 · other_hit
    out = cw.summarize(_rec(rows), window=100, min_n=5, perm=50, seed=0)
    assert out["kin"]["cells"]["kin"]["n"] == 36 + 4 and out["kin"]["cells"]["not_kin"]["n"] == 18
    assert out["kin"]["cells"]["kin"]["frac"] == pytest.approx((18 + 4) / 40) and out["kin"]["cells"]["not_kin"]["frac"] == 0.0
    assert out["first"]["no_tag_rows"] == 4 and out["first"]["cells"]["prior"]["n"] == 36 and out["first"]["cells"]["tie"]["n"] == 0
    assert out["color"]["no_tag_rows"] == 4
    c = out["kin"]["contrasts"][0]
    assert c["paired"]["agents"] == 3 and c["paired"]["mean_diff"] == pytest.approx(0.5) and c["paired"]["pos_share"] == 1.0
    assert c["perm"]["obs"] == pytest.approx((22 / 40) - 0.0) and c["perm"]["perm"] == 50
    assert out["retal"]["cells"]["other_hit"]["n"] == 4 and len(out["retal"]["contrasts"]) == 3
    # 개체 9는 칸 하나에만 있어 짝 비교에 안 들어간다(min_n 미달 · 짝 없음)
    assert out["retal"]["contrasts"][0]["paired"]["agents"] == 0       # other_hit은 개체 9에만 → 짝 없음
    assert out["site"]["cells"]["at_site"]["n"] == 36 and out["site"]["cells"]["away"]["n"] == 18 + 4


def test_kin_pair_and_row_tags():
    ids = np.array([10, 11, 12, 13, 14])
    parent = np.array([-1, 10, 10, -1, -1])
    # 부모-자식(0,1) · 형제(1,2) · 둘 다 부모 없음(3,4) 은 친척 아님
    i, j = np.array([0, 1, 2, 3, 1]), np.array([1, 2, 0, 4, 3])
    assert cw.kin_pair(parent, ids, i, j).tolist() == [True, True, True, False, False]
    color = np.zeros((5, 3), dtype=np.float32)
    color[4] = [0.3, 0.4, 0.0]
    hb_id = np.array([-1, 13, 14, -1, -1])
    hb_t = np.array([-1, 95, 40, -1, -1])
    hb_own = ids.copy()
    t = 100
    # 줄 1: i=1 → j=3: i는 5스텝 전에 3에게 맞음(되갚기) · 줄 2: i=2 → j=0: 60스텝 전에 14에게 맞음(창 W=50 밖 → none) ·
    # 줄 3: i=1 → j=4: 맞은 적은 있으나 친 개체가 아님(other_hit)
    i2, j2 = np.array([1, 2, 1]), np.array([3, 0, 4])
    site_i, since_i = np.array([0, 0, 0]), np.array([5, 5, 7])
    site_j, since_j = np.array([0, -1, 0]), np.array([9, 0, 7])
    f, k, cd, rt, st = cw.row_tags(i2, j2, ids, parent, color, hb_id, hb_t, hb_own, t, 50, site_i, since_i, site_j, since_j)
    assert f.tolist() == [1, 0, 3]                 # i가 먼저 · 둘이 같은 곁이 아님 · 같은 스텝
    assert k.tolist() == [2, 1, 2]                 # (1,3) 친척 아님 · (2,0) 친척(형제 아님: 2의 부모가 0) · (1,4) 아님
    assert rt.tolist() == [1, 3, 2] and st.tolist() == [1, 1, 1]
    assert cd[2] == pytest.approx(0.5)
    # 터가 없으면 away
    assert cw.row_tags(i2, j2, ids, parent, color, hb_id, hb_t, hb_own, t, 50, -np.ones(3, int), since_i, site_j, since_j)[4].tolist() == [2, 2, 2]


def _step(tl, log, t, near, ids=None, hb=None, parent=None):
    """bushwatch 시험과 같은 꼴: 다툼을 먼저 모으고 Tally를 갱신한다."""
    n = len(near)
    alive = np.ones(n, bool)
    ids = np.arange(100, 100 + n) if ids is None else np.asarray(ids)
    near = np.asarray(near, dtype=np.int64)
    hb_id = np.full(n, -1, dtype=np.int64)
    hb_t = np.full(n, -1, dtype=np.int64)
    for slot, (who, when) in (hb or {}).items():
        hb_id[slot], hb_t[slot] = who, when
    parent = np.full(n, -1, dtype=np.int64) if parent is None else np.asarray(parent)
    before = tl.contests
    stay, leave, first = cw.contest_pairs(tl, alive, ids, near)
    log.add(t, stay, leave, first, ids, parent, hb_id, hb_t, ids.astype(np.int64))
    tl.update(t, alive, ids, near, np.zeros(n, bool), hb_id, hb_t)
    assert tl.contests - before == len(stay)           # bushwatch의 다툼 세기와 같다
    return stay, leave


def test_contests_count_asymmetry_and_kin_split():
    tl, log = bw.Tally(n_slots=4, n_bush=2), cw.ContestLog(window=20)
    par = [-1, 100, -1, -1]            # 칸 1(id 101)은 칸 0(id 100)의 자식
    _step(tl, log, 0, [0, -1, 1, -1], parent=par)             # 칸 0이 덤불 0에 먼저 옴 · 칸 2는 덤불 1에 먼저 옴
    _step(tl, log, 1, [0, 0, 1, 1], parent=par)               # 칸 1이 덤불 0에, 칸 3이 덤불 1에 뒤에 옴
    # 스텝 2: 덤불 0에서 칸 1이 떠남(남은 쪽 0 · 떠난 쪽 1: 부모-자식), 덤불 1에서 칸 2가 떠남(먼저 온 쪽이 떠남 · 남은 3 · 떠난 2: 남)
    #   떠난 1은 남은 0에게 맞음(최근) · 떠난 2는 맞은 적 없음 · 남은 3은 떠난 2에게 맞음
    stay, leave = _step(tl, log, 2, [0, -1, -1, 1], hb={1: (100, 2), 3: (102, 2)}, parent=par)
    assert stay.tolist() == [0, 3] and leave.tolist() == [1, 2]
    c = log.arrays()
    assert c["lh"].tolist() == [True, False] and c["sh"].tolist() == [False, True] and c["kin"].tolist() == [True, False]
    assert c["first"].tolist() == [1, 2]
    r = cw.summarize_contests(c["lh"], c["sh"], c["kin"], 20)
    assert r["all"]["n"] == 2 and r["all"]["leaver_hit"] == 0.5 and r["all"]["stayer_hit"] == 0.5 and r["all"]["asym"] == 0.0
    assert r["kin"]["leaver_hit"] == 1.0 and r["kin"]["stayer_hit"] == 0.0 and r["kin"]["asym"] == 1.0
    assert r["not_kin"]["leaver_hit"] == 0.0 and r["not_kin"]["stayer_hit"] == 1.0 and r["not_kin"]["asym"] == -1.0
    assert (r["kin"]["only_leaver"], r["kin"]["only_stayer"]) == (1, 0)
    # 창 밖에서 맞은 것은 안 센다
    log2 = cw.ContestLog(window=1)
    log2.add(10, np.array([0]), np.array([1]), np.array([1], dtype=np.int8), np.array([100, 101]), np.array([-1, -1]),
             np.array([-1, 100]), np.array([-1, 5]), np.array([100, 101]))
    assert not log2.arrays()["lh"][0]


# ---------------------------------------------------------------- 세계
def test_watch_leaves_world_unchanged_bush_scatter_and_nosite():
    pytest.importorskip("kkumteul.bush")
    kw = dict(bush_enabled=True, bush_n=6)
    a, b = _world(**kw), _world(**kw)
    a.run(120)
    res = cw.watch(b, 120, window=50, perm=30)
    assert b.state_hash() == a.state_hash()                 # 재는 것이 세계를 바꾸지 않는다
    assert res["site_mode"] == "bush" and res["sites"] == 6 and res["rows"] > 0
    assert set(res["tags"]) == {"first", "kin", "color", "retal", "site"}
    cells = res["tags"]["site"]["cells"]
    assert cells["at_site"]["n"] + cells["away"]["n"] == res["rows"]
    # bushwatch가 같은 세계에서 세는 다툼 수와 같다
    bres = bw.watch(_world(**kw), 120, hit_window=50)
    assert res["contests"]["all"]["n"] == res["contests"]["bushwatch_n"] == bres["contests"]["n"]
    # 대조 팔(터)
    c, d = _world(**kw, bush_arm="scatter"), _world(**kw, bush_arm="scatter")
    c.run(60)
    sc = cw.watch(d, 60, perm=10)
    assert d.state_hash() == c.state_hash() and sc["site_mode"] == "scatter(터)" and sc["sites"] == 6
    # 덤불 기능이 없는 세계: ㉠ · ㉣이 빠진다
    e, f = _world(), _world()
    e.run(80)
    ns = cw.watch(f, 80, perm=10)
    assert f.state_hash() == e.state_hash() and ns["site_mode"] == "none" and "contests" not in ns
    assert set(ns["tags"]) == {"kin", "color", "retal"} and ns["rows"] > 0
    assert "치기 몫" in cw.table(res) and "덤불 다툼" in cw.table(res)
