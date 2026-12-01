"""hitwatch(맞은 뒤 덜 치는가 — 특이 대 일반) 시험: 세계를 안 바꿈, 칸 가르기, 시야 식, 작은 세계에서 두 수가 나옴.

    python3 -m pytest -q tests/test_hitwatch.py
"""
import importlib.util
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from kkumteul.config import ACT_ATTACK, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

_spec = importlib.util.spec_from_file_location("hitwatch", ROOT / "scripts" / "hitwatch.py")
hw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(hw)


def small(**kw) -> Config:
    base = dict(world_w=96.0, world_h=96.0, max_agents=300, init_agents=120, food_cap=300, food_inflow=1.5,
                n_patches=3, min_agents=20, stats_every=100, frame_every=50, clip_every=300, clip_len=20,
                ckpt_every=400, keyframe_every=200, event_segment_steps=700, conflict_enabled=True)
    return Config.from_dict({**Config().to_dict(), **base, **kw})


def pushed(seed=3) -> World:
    w = World(small(seed=seed))
    w.s.bout[:, ACT_ATTACK] = 1.0      # 치기 출력 편향을 올려 맞는 일이 생기게 한다
    return w


def test_in_view_range_and_angle():
    h = np.array([0.0])
    dx = np.array([[5.0, -5.0, 30.0, 0.5, 0.0]])
    dy = np.array([[0.0, 0.0, 0.0, 0.0, 5.0]])
    v = hw.in_view(dx, dy, h, vrange=16.0, fov=2.094, rad=1.0)[0]
    assert v.tolist() == [True, False, False, True, False]    # 앞 · 뒤 · 범위 밖 · 몸이 겹침 · 옆(90도)
    # 시야각 끝에 몸이 걸치면 보인다
    a = 0.5 * 2.094 + 0.05
    assert hw.in_view(np.array([[5 * math.cos(a)]]), np.array([[5 * math.sin(a)]]), h, 16.0, 2.094, 1.0)[0, 0]


def _rec(rows):
    """(id, dt, atk_alive, any_view, atk_view, touch, act) 줄 목록 → 열 묶음."""
    a = np.array(rows, dtype=np.float64)
    return {"id": a[:, 0].astype(np.int64), "dt": a[:, 1].astype(np.int32), "atk_alive": a[:, 2] > 0,
            "any_view": a[:, 3] > 0, "atk_view": a[:, 4] > 0, "touch": a[:, 5].astype(np.int8),
            "act": a[:, 6].astype(np.float32)}


def test_summarize_splits_specific_from_general():
    rows = []
    for i in range(4):                       # 개체 넷: 안 맞았을 때 늘 침 · 맞은 뒤 남 곁에서 반만 침 · 때린 개체 곁에서 안 침
        rows += [(i, -1, 0, 1, 0, 1, 1.0)] * 6
        rows += [(i, 3, 1, 1, 0, 1, 1.0)] * 3 + [(i, 4, 1, 1, 0, 1, 0.0)] * 3
        rows += [(i, 5, 1, 1, 1, 2, 0.0)] * 6
    rows += [(9, 500, 1, 1, 1, 2, 1.0)] * 5  # 창 밖(오래전에 맞음)은 base로 간다
    rows += [(8, 2, 0, 1, 0, 1, 1.0)] * 2    # 때린 개체가 죽음 → dead
    rows += [(7, -1, 0, 0, 0, 0, 0.0)] * 4   # 아무도 안 보이고 안 닿음 → 어느 칸에도 안 든다
    out = hw.summarize(_rec(rows), window=20, min_n=5)
    for layer in ("view", "touch"):
        c = out[layer]["cells"]
        assert (c["base"]["n"], c["other"]["n"], c["attacker"]["n"], c["dead"]["n"]) == (29, 24, 24, 2)
        assert c["base"]["frac"] == 1.0 and c["other"]["frac"] == 0.5 and c["attacker"]["frac"] == 0.0
        assert out[layer]["general_frac"] == 0.5 and out[layer]["specific_frac"] == 0.5
        assert out[layer]["paired_general"] == {"agents": 4, "mean_diff": 0.5, "pos_share": 1.0, "neg_share": 0.0}
        assert out[layer]["paired_specific"]["agents"] == 4 and out[layer]["paired_specific"]["mean_diff"] == 0.5
    # 창을 넓히면 오래전에 맞은 줄이 attacker 칸으로 옮겨 간다
    wide = hw.summarize(_rec(rows), window=1000)
    assert wide["view"]["cells"]["attacker"]["n"] == 29 and wide["view"]["cells"]["base"]["n"] == 24


def test_watch_leaves_world_unchanged_and_fills_cells():
    a, b = pushed(), pushed()
    a.run(150)
    res = hw.watch(b, 150, windows=(10, 50))
    assert b.state_hash() == a.state_hash()          # 재는 것이 세계를 바꾸지 않는다
    assert res["hits"] > 0 and res["rows"] > 0 and res["view_mode"].startswith("범위")
    assert [w["window"] for w in res["windows"]] == [10, 50]
    for w in res["windows"]:
        for layer in ("view", "touch"):
            c = w[layer]["cells"]
            assert c["base"]["n"] > 0 and c["other"]["n"] + c["attacker"]["n"] > 0
            for cell in c.values():
                assert cell["frac"] is None or 0.0 <= cell["frac"] <= 1.0
        assert w["touch"]["cells"]["attacker"]["n"] > 0      # 방금 친 개체는 곁에 있다
        assert w["view"]["general_frac"] is not None and w["touch"]["specific_frac"] is not None


def test_watch_with_see_slot_mode():
    w = World(small(seed=5).with_overrides(["preset=body", "body_sig=true", "body_face=true", "conflict_enabled=true"]))
    w.s.bout[:, ACT_ATTACK] = 1.0
    res = hw.watch(w, 80, windows=(20,))
    assert res["view_mode"].startswith("see_slot") and res["hits"] > 0
    assert res["windows"][0]["view"]["cells"]["base"]["n"] > 0
