"""bushwatch(덤불 곁의 치기 · 머묾 · 다툼) 시험: 세는 부분(Tally)은 손으로 만든 줄로, 세계 쪽은 작은 덤불 세계로.

    python3 -m pytest -q tests/test_bushwatch.py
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

_spec = importlib.util.spec_from_file_location("bushwatch", ROOT / "scripts" / "bushwatch.py")
bw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bw)


def test_nearest_bush_wraps_and_respects_reach():
    bx, by = np.array([1.0, 50.0]), np.array([1.0, 50.0])
    x, y = np.array([99.0, 52.0, 30.0]), np.array([99.5, 50.0, 30.0])
    assert bw.nearest_bush(x, y, bx, by, 3.0, 100.0, 100.0).tolist() == [0, 1, -1]    # 세계 끝을 넘어 가까움 · 곁 · 멂
    assert bw.nearest_bush(x, y, bx[:0], by[:0], 3.0, 100.0, 100.0).tolist() == [-1, -1, -1]


def _step(tl, t, near, hit=(), hb=None, alive=None, ids=None):
    n = len(near)
    alive = np.ones(n, bool) if alive is None else np.asarray(alive, bool)
    ids = np.arange(100, 100 + n) if ids is None else np.asarray(ids)
    hit_now = np.zeros(n, bool)
    hit_now[list(hit)] = True
    hb_id = np.full(n, -1, dtype=np.int64)
    hb_t = np.full(n, -1, dtype=np.int64)
    for slot, (who, when) in (hb or {}).items():
        hb_id[slot], hb_t[slot] = who, when
    tl.update(t, alive, ids, np.asarray(near, dtype=np.int64), hit_now, hb_id, hb_t)


def test_tally_counts_attacks_occupancy_tenure_and_contests():
    tl = bw.Tally(n_slots=4, n_bush=2, hit_window=20)
    _step(tl, 0, [0, -1, -1, -1])                       # 칸 0이 덤불 0 곁에 먼저 옴
    _step(tl, 1, [0, 0, -1, -1])                        # 칸 1이 뒤에 옴 → 곁에 둘
    _step(tl, 2, [0, 0, -1, -1], hit=[1, 2], hb={1: (100, 2), 2: (103, 2)})    # 곁에서 한 번 · 밖에서 한 번 맞음
    _step(tl, 3, [0, -1, -1, -1], hb={1: (100, 2)})     # 뒤에 온 칸 1이 떠남(남은 칸 0에게 맞은 뒤) → 먼저 있던 쪽이 남음
    _step(tl, 4, [0, -1, 1, -1])
    _step(tl, 5, [-1, -1, 1, -1])                       # 칸 0도 떠남(혼자였으니 다툼 아님)
    r = tl.result()
    assert (r["agent_steps_near"], r["agent_steps_far"]) == (9, 15)
    assert (r["hits_near"], r["hits_far"]) == (1, 1)
    assert r["attack_rate_ratio"] == pytest.approx((1 / 9) / (1 / 15))
    assert r["contests"] == {"n": 1, "ties": 0, "prior_stays": 1.0, "leaver_hit": 1.0}
    assert r["tenure"]["n"] == 2 and sorted(tl.tenures) == [2, 5]      # 칸 1: 스텝 1 ~ 2 · 칸 0: 스텝 0 ~ 4
    assert r["occupancy"] == {"0": 0.4167, "1": 0.4167, "2+": 0.1667}     # 덤불 · 스텝 12 가운데 5 · 5 · 2


def test_tally_ignores_death_and_ties_and_intruder_win():
    tl = bw.Tally(n_slots=3, n_bush=1)
    _step(tl, 0, [0, 0, -1])                            # 둘이 같은 스텝에 옴
    _step(tl, 1, [0, -1, -1])                           # 하나가 떠남 → 다툼이지만 먼저 온 쪽이 없다(tie)
    _step(tl, 2, [0, 0, -1])                            # 칸 1이 다시 옴(이번에는 뒤에 온 쪽)
    _step(tl, 3, [-1, 0, -1])                           # 먼저 있던 칸 0이 떠남 → 뒤에 온 쪽이 남음
    _step(tl, 4, [-1, 0, 0])
    _step(tl, 5, [-1, 0, 0], alive=[True, True, False])   # 칸 2가 죽음 → 다툼으로 세지 않는다
    _step(tl, 6, [-1, 0, 0], ids=[100, 101, 999])         # 칸 2가 다른 개체로 다시 쓰임 → 새 머묾
    r = tl.result()
    assert r["contests"] == {"n": 2, "ties": 1, "prior_stays": 0.0, "leaver_hit": 0.0}


def _bush_world(**kw) -> World:
    base = dict(world_w=96.0, world_h=96.0, max_agents=300, init_agents=150, food_cap=300, food_inflow=1.5,
                n_patches=3, min_agents=20, stats_every=100, frame_every=50, clip_every=300, clip_len=20,
                ckpt_every=400, keyframe_every=200, event_segment_steps=700, conflict_enabled=True,
                bush_enabled=True, bush_n=6, seed=4)
    w = World(Config.from_dict({**Config().to_dict(), **base, **kw}))
    w.s.bout[:, ACT_ATTACK] = 1.0
    return w


def test_watch_on_bush_world_and_scatter_arm_share_sites():
    pytest.importorskip("kkumteul.bush")
    a, b = _bush_world(), _bush_world()
    a.run(120)
    res = bw.watch(b, 120)
    assert b.state_hash() == a.state_hash()                 # 재는 것이 세계를 바꾸지 않는다
    assert res["sites"] == 6 and res["sites_are_bushes"] and res["agent_steps_near"] > 0
    assert sum(res["occupancy"].values()) == pytest.approx(1.0, abs=1e-3)
    sc = bw.watch(_bush_world(bush_arm="scatter"), 60)      # 대조 팔: 덤불 칸은 없지만 같은 자리를 터로 센다
    assert sc["sites"] == 6 and not sc["sites_are_bushes"]
    bx, by, _ = bw.bush_sites(a)
    sx, sy, _ = bw.bush_sites(_bush_world(bush_arm="scatter"))
    assert sorted(zip(bx.tolist(), by.tolist())) == sorted(zip(sx.tolist(), sy.tolist()))
