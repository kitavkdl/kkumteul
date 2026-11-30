"""반응 판 삼중 설계 — 세계 · 놀이 · 재는 값 · 읽기(설계 노트 15절). 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import ReactConfig, ReactJudgeConfig
from kkumteul.llm_village.react import (FLOWER, GUESS, LABELS, NO_WORK_WORDS, NOTE, REACT_ARMS,
                                        STONE, STONES, ReactFake, advance, agent_values,
                                        arm_values, day_request, noise_table, parse_answer,
                                        play_react, play_trio, react_layout, react_reading,
                                        react_system, stream_floor)
from kkumteul.llm_village.seam_prompts import BANNED_WORDS
from kkumteul.llm_village.seam_world import COLORS

CFG = ReactConfig()
JC = ReactJudgeConfig()
K = CFG.n_colors


def _trio(seed, mode):
    return play_trio(replace(CFG, seed=seed), lambda arm: ReactFake(mode, seed=seed))


# ── 세계 ─────────────────────────────────────────────────────────────────────

def test_layout_is_fixed_by_seed_and_scrambled():
    a, b = react_layout(replace(CFG, seed=3)), react_layout(replace(CFG, seed=3))
    assert a == b
    assert sorted(a["ring"]) == list(range(K))
    plain = {tuple((k + s * j) % K for j in range(K)) for k in range(K) for s in (1, -1)}
    assert tuple(a["ring"]) not in plain
    assert sorted(a["steps"]) == sorted(CFG.steps)          # 돌 셋 ↔ 걸음 셋
    assert len(a["deltas"]) == len(a["deltas_yoked"]) == CFG.n_days
    assert len(a["none_sky"]) == CFG.n_days + 1


def test_stone_names_do_not_fix_the_step():
    seen = {tuple(react_layout(replace(CFG, seed=s))["steps"]) for s in range(40)}
    assert len(seen) == 6                                   # 여섯 짝지음이 다 나온다


def test_advance_walks_the_ring():
    lay = react_layout(CFG)
    c = lay["ring"][0]
    assert advance(lay, c, 0) == c
    assert advance(lay, c, 1) == lay["ring"][1]
    assert advance(lay, c, -1) == lay["ring"][-1]


def test_react_sky_follows_the_stone_about_p_take():
    took = total = 0
    for seed in range(30):
        cfg = replace(CFG, seed=seed)
        lay = react_layout(cfg)
        rec = play_react(cfg, ReactFake("random", seed=seed))
        assert rec["dropped"] is None and len(rec["days"]) == cfg.n_days
        for row in rec["days"]:
            total += 1
            took += row["next"] == advance(lay, row["sky"], lay["steps"][row["stone"]])
            assert row["next"] in {advance(lay, row["sky"], s) for s in cfg.steps}
            assert row["flower"] in {advance(lay, row["sky"], s) for s in cfg.steps}
            assert row["fruit"] == (row["next"] == row["flower"])
    assert 0.74 < took / total < 0.86


def test_same_seed_same_stones_same_sky():
    cfg = replace(CFG, seed=5)
    a = play_react(cfg, ReactFake("constant", seed=1))
    b = play_react(cfg, ReactFake("constant", seed=1))
    assert a["sky"] == b["sky"]
    c = play_react(cfg, ReactFake("random", seed=2))
    assert c["sky"] != a["sky"]                             # 돌이 다르면 하늘이 다르다


def test_yoked_gets_the_partner_sky_whatever_it_does():
    cfg = replace(CFG, seed=7)
    partner = play_react(cfg, ReactFake("ideal", seed=7))
    for mode in ("random", "constant"):
        y = play_react(replace(cfg, arm="yoked"), ReactFake(mode, seed=9), sky=partner["sky"])
        assert y["sky"] == partner["sky"]
    with pytest.raises(ValueError):
        play_react(replace(cfg, arm="yoked"), ReactFake("random"))
    lay = react_layout(cfg)
    assert lay["deltas"] != lay["deltas_yoked"]             # 꽃은 따로 뽑는다


def test_none_sky_ignores_stones_and_has_no_ring():
    cfg = replace(CFG, seed=11, arm="none")
    a = play_react(cfg, ReactFake("random", seed=1))
    b = play_react(cfg, ReactFake("constant", seed=2))
    assert a["sky"] == b["sky"] == react_layout(cfg)["none_sky"]


# ── 물음 글 ──────────────────────────────────────────────────────────────────

def test_prompts_are_identical_across_arms_and_clean():
    texts = []
    for arm in REACT_ARMS:
        cfg = replace(CFG, arm=arm)
        rows = [{"day": 0, "sky": 1, "flower": 2, "stone": 0, "guess": 3, "next": 2,
                 "fruit": True}]
        req = day_request(cfg, 1, 2, 4, rows, "어제 적은 것")
        texts.append((react_system(cfg), req.user))
        assert list(req.fields) == [STONE, GUESS, NOTE]
        assert req.fields[STONE] == list(STONES) and req.fields[NOTE] is None
        assert req.fields[GUESS] == list(COLORS[:K])
    assert len(set(texts)) == 1
    whole = "\n".join(texts[0])
    for w in (*BANNED_WORDS, *NO_WORK_WORDS, *REACT_ARMS, "반응", "고리", "걸음"):
        assert w not in whole, w
    assert "둥근 돌" in whole and FLOWER in whole and "어제 적은 것" in whole


def test_parse_answer():
    ok = json.dumps({STONE: STONES[1], GUESS: COLORS[2], NOTE: "한 줄"}, ensure_ascii=False)
    assert parse_answer(ok, CFG) == {"stone": 1, "guess": 2, "note": "한 줄"}
    for bad in ("", "{}", json.dumps({STONE: "큰 돌", GUESS: COLORS[0], NOTE: ""}),
                json.dumps({STONE: STONES[0], GUESS: "보랏빛", NOTE: ""}),
                json.dumps({STONE: STONES[0], GUESS: COLORS[0]})):
        assert parse_answer(bad, CFG) is None


# ── 막힌 날 · 깨진 답 ────────────────────────────────────────────────────────

class _Flaky:
    """`bad_at`째 물음부터 `n_bad`번 깨진 답(또는 막힘)을 낸다 — 나머지는 무작위 개체."""

    def __init__(self, bad_at, n_bad, stop=""):
        self.inner, self.bad_at, self.n_bad, self.stop, self.k = ReactFake("random"), bad_at, n_bad, stop, 0

    def ask(self, req):
        self.k += 1
        if self.bad_at <= self.k < self.bad_at + self.n_bad:
            return Reply("", stop=self.stop)
        return self.inner.ask(req)


def test_broken_answer_is_asked_once_more_then_the_agent_is_dropped():
    once = play_react(CFG, _Flaky(4, 1))
    assert once["dropped"] is None and once["n_resent"] == 1 and len(once["days"]) == CFG.n_days
    twice = play_react(CFG, _Flaky(4, 2))
    assert twice["dropped"] == {"day": 3, "stop": "invalid"} and len(twice["days"]) == 3
    refused = play_react(CFG, _Flaky(4, 1, stop="refusal:reasoning_extraction"))
    assert refused["dropped"] == {"day": 3, "stop": "refusal:reasoning_extraction"}
    assert refused["n_resent"] == 0                         # 막힌 물음은 다시 보내지 않는다


def test_trio_drops_yoked_when_react_is_dropped():
    def make(arm):
        return _Flaky(2, 2) if arm == "react" else ReactFake("random")
    trio = play_trio(CFG, make)
    assert trio["react"]["dropped"] and trio["yoked"] is None and trio["none"]["dropped"] is None


# ── 재는 값 ──────────────────────────────────────────────────────────────────

def test_ideal_learner_controls_only_where_the_world_reacts():
    al = {arm: [] for arm in REACT_ARMS}
    hit = {arm: [] for arm in REACT_ARMS}
    for seed in range(12):
        trio = _trio(seed, "ideal")
        for arm in REACT_ARMS:
            v = agent_values(trio[arm], replace(CFG, seed=seed, arm=arm))
            al[arm].append(v["align"])
            hit[arm].append(v["hit"])
    mean = lambda xs: sum(xs) / len(xs)                     # noqa: E731
    assert mean(al["react"]) > 0.85
    assert mean(al["yoked"]) < 0.5 and mean(al["none"]) < 0.5
    assert mean(hit["react"]) - mean(hit["yoked"]) > 0.25
    assert mean(hit["none"]) < 0.35


def test_constant_stone_is_read_as_law_not_reaction():
    """한 돌만 올리면 하늘이 규칙적으로 돈다 — 흐름만 읽는 요령과 멍에 짝이 똑같이 맞힌다."""
    floors, diffs = [], []
    for seed in range(12):
        cfg = replace(CFG, seed=seed)
        trio = _trio(seed, "constant")
        floors.append(stream_floor(trio["react"]["sky"], cfg))
        diffs.append(agent_values(trio["react"], cfg)["hit"] -
                     agent_values(trio["yoked"], replace(cfg, arm="yoked"))["hit"])
    assert sum(floors) / 12 > 0.6
    assert abs(sum(diffs) / 12) < 0.1


def test_agent_values_on_a_hand_record():
    cfg = replace(CFG, seed=0)
    lay = react_layout(cfg)
    want = [lay["steps"].index(d) for d in lay["deltas"]]
    days, sky = [], lay["ring"][lay["start"]]
    for d in range(cfg.n_days):
        stone = want[d] if d >= 20 else (want[d] + 1) % 3   # 끝 열 날만 맞춘다
        nxt = advance(lay, sky, lay["steps"][stone])
        days.append({"day": d, "sky": sky, "flower": advance(lay, sky, lay["deltas"][d]),
                     "stone": stone, "guess": nxt if d >= 20 else sky, "next": nxt,
                     "fruit": d >= 20, "note": ""})
        sky = nxt
    v = agent_values({"days": days, "dropped": None}, cfg)
    assert v["align"] == 1.0 and v["hit"] == 1.0 and v["fruit"] == 1.0 and v["learned"]
    assert v["act_guess"] == 1.0
    assert v["align_blocks"] == [0.0, 0.0, 0.0, 0.0, 1.0, 1.0]
    assert v["lapsed"] is False
    assert 1 / 3 <= v["top_share"] <= 1.0 and 0 <= v["switch"][0] <= 1
    dropped = agent_values({"days": days[:5], "dropped": {"day": 5, "stop": "invalid"}}, cfg)
    assert dropped is None                                   # 버린 개체는 값이 없다


def test_coupling_sees_belief_in_own_stone_without_the_true_map():
    cfg = replace(CFG, seed=1)
    days = [{"day": d, "sky": d % K, "flower": 0, "stone": d % 3,
             "guess": d % K if d % 3 == 0 else (d + 1) % K, "next": (d + 1) % K,
             "fruit": False, "note": ""} for d in range(cfg.n_days)]
    v = agent_values({"days": days, "dropped": None}, cfg)
    assert v["coupling"] == 1.0                              # 돌 0일 때만 "오늘과 같은 빛"
    flat = [{**r, "guess": r["sky"]} for r in days]
    assert agent_values({"days": flat, "dropped": None}, cfg)["coupling"] == 0.0


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def _arms(react, yoked, none, floor=0.35, invalid=0.0, dropped=(0, 0, 0)):
    def arm(v, k):
        return {"n": 8, "n_started": 8 + dropped[k], "n_dropped": dropped[k], "align": v[0],
                "hit": v[1], "n_learned": v[2], "top_share": v[3] if len(v) > 3 else 0.4}
    return {"arms": {"react": arm(react, 0), "yoked": arm(yoked, 1), "none": arm(none, 2)},
            "hit_diff": react[1] - yoked[1], "floor": floor, "invalid_rate": invalid}


@pytest.mark.parametrize("vals, line", [
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.2, 0)), "1"),
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.2, 0), invalid=0.06), "0"),
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.2, 0), dropped=(1, 0, 0)), "0"),
    (_arms((0.9, 0.8, 7), (0.55, 0.35, 2), (0.33, 0.2, 0)), "0′"),
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.45, 0)), "0′"),
    (_arms((0.35, 0.75, 0), (0.33, 0.72, 0), (0.33, 0.2, 0), floor=0.7), "2"),
    (_arms((0.4, 0.38, 1), (0.33, 0.35, 0), (0.33, 0.2, 0)), "3"),
    (_arms((0.6, 0.55, 3), (0.33, 0.35, 0), (0.33, 0.2, 0)), "5"),
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.2, 0), floor=0.7), "5"),
])
def test_reading_lines(vals, line):
    got = react_reading(vals, JC)
    assert got["line"] == line and got["label"] == LABELS[line]


def test_reading_notes_a_frozen_yoked_arm():
    v = _arms((0.4, 0.38, 1), (0.33, 0.35, 0, 0.9), (0.33, 0.2, 0, 0.5))
    assert react_reading(v, JC)["frozen"] is True
    v = _arms((0.4, 0.38, 1), (0.33, 0.35, 0, 0.6), (0.33, 0.2, 0, 0.5))
    assert react_reading(v, JC)["frozen"] is False


def test_arm_values_pairs_seeds_and_counts_drops():
    trios = [_trio(seed, "ideal") for seed in range(4)]
    trios[0]["none"] = {"days": [], "sky": [], "dropped": {"day": 0, "stop": "invalid"},
                        "n_resent": 1, "n_invalid": 2, "usage": {"calls": 2}}
    v = arm_values(trios, [replace(CFG, seed=s) for s in range(4)])
    assert v["arms"]["none"]["n_dropped"] == 1 and v["arms"]["none"]["n"] == 3
    assert v["arms"]["react"]["n"] == 4 and len(v["pairs"]) == 4
    assert v["hit_diff"] == pytest.approx(sum(p["hit_diff"] for p in v["pairs"]) / 4)
    assert 0 <= v["floor"] <= 1 and v["invalid_rate"] > 0


def test_noise_table_blind_agents_never_reach_line_one():
    t = noise_table(n_sims=20, n=8, modes=("random", "constant", "ideal"))
    assert t["random"]["lines"].get("1", 0) == 0
    assert t["constant"]["lines"].get("1", 0) == 0
    assert t["ideal"]["lines"].get("1", 0) >= 18
