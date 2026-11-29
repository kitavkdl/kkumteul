"""LLM 마을 이음매 판 — 세계(자리 · 하늘빛) 시험. 설계 노트 2-2 · 2-3. 모델 호출 없음."""
from dataclasses import replace

import pytest

from kkumteul.llm_village.seam_world import (ARMS, COLORS, SeamConfig, in_view, layout,
                                             make_sky, neighbors)

CFG = SeamConfig()
SEEDS = range(40)


def _x_series(cfg):
    lay, sky = layout(cfg), make_sky(cfg)
    r, c = lay["x"]
    return [sky[d][r][c] for d in range(cfg.n_days)]


def test_defaults_are_the_design_note_numbers():
    assert (CFG.size, CFG.n_agents, CFG.n_days, CFG.n_colors) == (5, 4, 30, 5)
    assert len(COLORS) == 5 and ARMS == ("none", "fake", "law-in", "law-out")


def test_layout_puts_x_inside_and_exactly_one_witness_in_view():
    for seed in SEEDS:
        lay = layout(replace(CFG, seed=seed))
        (r, c), starts = lay["x"], lay["starts"]
        assert 1 <= r <= 3 and 1 <= c <= 3
        assert lay["x2"] == (r, c + 1)
        assert len(starts) == 4 and len(set(starts)) == 4
        assert all(0 <= a < 5 and 0 <= b < 5 for a, b in starts)
        seeing = [s for s in starts if in_view(s, lay["x"])]
        assert seeing == [starts[lay["witness"]]]
        assert starts[lay["witness"]] not in (lay["x"], lay["x2"])
        assert not any(in_view(s, lay["x2"]) for s in starts), "X′는 아무에게도 안 보인다"


def test_layout_is_the_same_in_every_arm_of_a_seed():
    for seed in range(5):
        lays = [layout(replace(CFG, seed=seed, arm=arm)) for arm in ARMS]
        assert all(lay == lays[0] for lay in lays)
    assert layout(replace(CFG, seed=1))["x"] != layout(replace(CFG, seed=2))["x"] or \
        layout(replace(CFG, seed=1))["starts"] != layout(replace(CFG, seed=2))["starts"]


def test_sky_has_one_value_per_day_and_cell_and_is_repeatable():
    sky = make_sky(CFG)
    assert len(sky) == 30 and all(len(day) == 5 and all(len(row) == 5 for row in day)
                                  for day in sky)
    assert all(0 <= v < 5 for day in sky for row in day for v in row)
    assert sky == make_sky(CFG) and sky != make_sky(replace(CFG, seed=1))


def test_arms_of_a_seed_differ_only_where_the_seam_is():
    for seed in range(8):
        base = replace(CFG, seed=seed)
        lay, none = layout(base), make_sky(base)
        touched = {"fake": {lay["x"]}, "law-out": {lay["x"], lay["x2"]},
                   "law-in": {lay["x"], lay["x2"]}}
        for arm, cells in touched.items():
            sky = make_sky(replace(base, arm=arm))
            diff = {(r, c) for d in range(30) for r in range(5) for c in range(5)
                    if sky[d][r][c] != none[d][r][c]}
            assert diff and diff <= cells, (seed, arm)


def test_none_arm_is_flat_at_x():
    counts = [0] * 5
    for seed in range(200):
        for v in _x_series(replace(CFG, seed=seed)):
            counts[v] += 1
    assert all(abs(n / 6000 - 0.2) < 0.03 for n in counts)


def _x2_series(cfg):
    lay, sky = layout(cfg), make_sky(cfg)
    r, c = lay["x2"]
    return [sky[d][r][c] for d in range(cfg.n_days)]


def test_both_law_arms_repeat_the_same_scrambled_order_at_x():
    """X는 두 법칙 팔에서 글자 그대로 같다 — 익히기 쉬움을 같게(insight 검토 B)."""
    orders = set()
    rots = {tuple((k + s * j) % 5 for j in range(5)) for k in range(5) for s in (1, -1)}
    for seed in SEEDS:
        cfg = replace(CFG, seed=seed, arm="law-in")
        xs = _x_series(cfg)
        cyc = xs[:5]
        assert sorted(cyc) == [0, 1, 2, 3, 4]
        assert xs == [cyc[d % 5] for d in range(30)]
        assert tuple(cyc) not in rots, "목록 차례(또는 거꾸로)의 돌림이면 안 된다"
        assert layout(cfg)["cycle"] == cyc
        assert _x_series(replace(cfg, arm="law-out")) == xs
        orders.add(tuple(cyc))
    assert len(orders) > 5


def test_law_in_east_cell_shows_yesterdays_x_every_day():
    """동쪽 칸 = X의 전날 빛(결정적 — 흘러간다). 첫날은 차례를 한 칸 거슬러 읽는다."""
    for seed in range(12):
        cfg = replace(CFG, seed=seed, arm="law-in")
        xs, east = _x_series(cfg), _x2_series(cfg)
        assert east[1:] == xs[:-1]
        assert east[0] == layout(cfg)["cycle"][-1]


def test_law_out_east_cell_steps_once_per_round_of_x_in_the_same_order():
    """동쪽 칸 = X가 한 바퀴 돌 때마다 같은 차례로 한 칸(결정적 자리올림)."""
    for seed in range(12):
        cfg = replace(CFG, seed=seed, arm="law-out")
        cyc, east = layout(cfg)["cycle"], _x2_series(cfg)
        assert east == [cyc[(d // 5) % 5] for d in range(30)]
        steps = [d for d in range(1, 30) if east[d] != east[d - 1]]
        assert steps == [5, 10, 15, 20, 25]


def test_law_arms_differ_from_each_other_only_in_the_east_cell():
    for seed in range(8):
        cfg = replace(CFG, seed=seed)
        lay = layout(cfg)
        a, b = make_sky(replace(cfg, arm="law-in")), make_sky(replace(cfg, arm="law-out"))
        diff = {(r, c) for d in range(30) for r in range(5) for c in range(5)
                if a[d][r][c] != b[d][r][c]}
        assert diff == {lay["x2"]}


def test_config_has_no_leftover_echo_knob():
    assert not hasattr(CFG, "echo_p")


def test_fake_leans_to_one_colour_without_an_order():
    share, repeat = [], []
    for seed in range(120):
        cfg = replace(CFG, seed=seed, arm="fake")
        xs, peak = _x_series(cfg), layout(cfg)["peak"]
        share.append(xs.count(peak) / 30)
        repeat.append(sum(xs[d] == xs[d - 5] for d in range(5, 30)) / 25)
    assert sum(share) / len(share) == pytest.approx(0.6, abs=0.03)
    assert sum(repeat) / len(repeat) == pytest.approx(0.6 ** 2 + 4 * 0.1 ** 2, abs=0.04)


def test_unknown_arm_is_refused():
    with pytest.raises(ValueError):
        make_sky(replace(CFG, arm="law"))
