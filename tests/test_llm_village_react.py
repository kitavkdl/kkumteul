"""반응 판 삼중 설계 — 세계 · 놀이 · 재는 값 · 읽기(설계 노트 15절). 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import ReactConfig, ReactJudgeConfig
from kkumteul.llm_village.react import (BLANK, FINAL_QUESTION, FLOWER, GUESS, LABELS, NO_WORK_WORDS,
                                        NOTE, QUESTION, REACT_ARMS, STONE, STONES, ReactFake,
                                        advance, agent_values, arm_values, day_request,
                                        noise_table, parse_answer, play_react, play_trio,
                                        react_layout, react_reading, react_system, stream_floor,
                                        stream_guesses, talk_words, transfer_curve)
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


def test_transfer_world_remaps_every_stone_and_leaves_the_first_world_alone():
    for seed in range(20):
        a = react_layout(replace(CFG, seed=seed))
        assert sorted(a["t_steps"]) == sorted(CFG.steps)
        assert all(x != y for x, y in zip(a["steps"], a["t_steps"]))   # 모든 돌의 걸음이 바뀐다
        assert len(a["t_deltas"]) == len(a["t_slips"]) == CFG.n_transfer
        off = react_layout(replace(CFG, seed=seed, n_transfer=0))
        for k in ("ring", "steps", "start", "deltas", "slips", "deltas_yoked", "none_sky"):
            assert off[k] == a[k]                                       # 끄고 켜도 앞 서른 날은 같다
        assert off["t_deltas"] == []


def _neighbours(ring, c):
    k = ring.index(c)
    return {ring[(k + 1) % len(ring)], ring[(k - 1) % len(ring)]}


def test_new_ring_shares_no_neighbour_with_the_old_and_can_be_switched_off():
    ways = set()
    for seed in range(30):
        new = react_layout(replace(CFG, seed=seed, t_ring="new"))
        same = react_layout(replace(CFG, seed=seed, t_ring="same"))
        assert same["t_ring"] == same["ring"] == new["ring"]
        assert sorted(new["t_ring"]) == list(range(K))
        for c in range(K):                                  # 모든 빛의 이웃이 바뀐다
            assert not _neighbours(new["ring"], c) & _neighbours(new["t_ring"], c)
        ways.add(new["t_ring"][1] == new["ring"][2])
        for k in ("steps", "start", "deltas", "slips", "deltas_yoked", "none_sky", "t_steps",
                  "t_slips", "t_deltas"):
            assert same[k] == new[k]                        # 고리만 바뀐다 — 나머지 뽑기는 그대로
        assert advance(new, new["t_ring"][0], 1, t=True) == new["t_ring"][1]
        assert advance(same, same["ring"][0], 1, t=True) == same["ring"][1]
    assert ways == {True, False}                            # 두 방향이 다 나온다
    with pytest.raises(ValueError):
        react_layout(replace(CFG, t_ring="else"))
    with pytest.raises(ValueError):
        react_layout(replace(CFG, n_colors=4, t_ring="new"))   # 이웃이 다 바뀌는 고리가 없다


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
        assert y["sky_t"][0] == partner["sky"][-1]         # 새 세계는 서른 날의 끝 빛에서 잇는다
    with pytest.raises(ValueError):
        play_react(replace(cfg, arm="yoked"), ReactFake("random"))
    lay = react_layout(cfg)
    assert lay["deltas"] != lay["deltas_yoked"]             # 꽃은 따로 뽑는다


def test_none_sky_ignores_stones_and_has_no_ring():
    cfg = replace(CFG, seed=11, arm="none")
    a = play_react(cfg, ReactFake("random", seed=1))
    b = play_react(cfg, ReactFake("constant", seed=2))
    assert a["sky"] == b["sky"] == react_layout(cfg)["none_sky"]


class _Spy:
    def __init__(self, inner):
        self.inner, self.kinds, self.asks = inner, [], []

    def ask(self, req):
        self.kinds.append(req.kind)
        self.asks.append(req.user)
        return self.inner.ask(req)


@pytest.mark.parametrize("t_ring", ["same", "new"])
def test_every_arm_reacts_in_the_transfer_world_with_the_new_map(t_ring):
    took = old = total = 0
    for seed in range(20):
        cfg = replace(CFG, seed=seed, t_ring=t_ring)
        lay = react_layout(cfg)
        react = play_react(cfg, ReactFake("random", seed=seed))
        for arm in REACT_ARMS:
            spy = _Spy(ReactFake("random", seed=seed + 100))
            rec = play_react(replace(cfg, arm=arm), spy, sky=react["sky"])
            assert len(rec["transfer"]) == cfg.n_transfer == len(rec["sky_t"]) - 1
            assert len(rec["sky"]) == cfg.n_days + 1                    # 앞 하늘은 그대로 남는다
            # 끝 물음은 서른 날 뒤 · 새 세계 앞에 묻는다
            assert spy.kinds.index("free") == cfg.n_days
            assert len(spy.kinds) == cfg.n_days + 1 + cfg.n_transfer
            assert f"- {cfg.n_days + 1}째 날" not in spy.asks[cfg.n_days]
            assert f"- {cfg.n_days + 1}째 날" in spy.asks[-1]           # 기록은 이어서 준다
            for k, row in enumerate(rec["transfer"]):
                assert row["day"] == cfg.n_days + k and row["sky"] == rec["sky_t"][k]
                assert row["flower"] == advance(lay, row["sky"], lay["t_deltas"][k], t=True)
                total += 1
                took += row["next"] == advance(lay, row["sky"], lay["t_steps"][row["stone"]],
                                               t=True)
                old += row["next"] == advance(lay, row["sky"], lay["steps"][row["stone"]])
    assert 0.74 < took / total < 0.86 and old / total < 0.2


def test_blank_agent_meets_only_the_new_world_from_its_first_day():
    """빈 개체 — 기록 없이 새 반응 세계 첫날부터. 끝 물음도 없다(15-13)."""
    for seed in range(10):
        cfg = replace(CFG, seed=seed, arm=BLANK)
        lay = react_layout(cfg)
        spy = _Spy(ReactFake("random", seed=seed))
        rec = play_react(cfg, spy)
        assert rec["days"] == [] and rec["final"] is None and rec["dropped"] is None
        assert spy.kinds == ["react-day"] * cfg.n_transfer == ["react-day"] * rec["usage"]["calls"]
        assert "(아직 없다)" in spy.asks[0] and "[오늘] 1째 날" in spy.asks[0]
        assert rec["sky_t"][0] == lay["ring"][lay["start"]]
        for k, row in enumerate(rec["transfer"]):
            assert row["day"] == k
            assert row["flower"] == advance(lay, row["sky"], lay["t_deltas"][k], t=True)
        v = agent_values(rec, cfg)
        assert set(v) == {"t_align", "t_hit", "t_switch", "t_top"}
    with pytest.raises(ValueError):
        play_react(replace(CFG, arm=BLANK, n_transfer=0), ReactFake("random"))


def test_trio_carries_a_blank_agent_only_when_asked():
    on = play_trio(CFG, lambda arm: ReactFake("random"))
    assert set(on) == {*REACT_ARMS, BLANK} and len(on[BLANK]["transfer"]) == CFG.n_transfer
    assert set(play_trio(replace(CFG, blank=False), lambda arm: ReactFake("random"))) == set(REACT_ARMS)
    assert set(play_trio(replace(CFG, n_transfer=0), lambda arm: ReactFake("random"))) == set(REACT_ARMS)


def test_frozen_is_read_against_the_blank_agent_and_not_when_it_is_missing():
    cfgs = [replace(CFG, seed=s) for s in range(4)]
    trios = [play_trio(c, lambda arm, c=c: ReactFake("memo-new", seed=c.seed)) for c in cfgs]
    v = arm_values(trios, cfgs)
    B = v["arms"][BLANK]
    assert (B["n"], B["n_started"], B["n_dropped"]) == (4, 4, 0)
    assert v["frozen_diff"] == pytest.approx(B["t_align"] - v["arms"]["yoked"]["t_align"])
    assert v["frozen_none"] == pytest.approx(v["arms"]["none"]["t_align"]
                                             - v["arms"]["yoked"]["t_align"])
    assert react_reading(v, JC)["frozen"] in (True, False)
    # 빈 개체가 버려진 것은 으뜸 줄을 안 바꾸고, 굳음만 못 읽게 한다
    line = react_reading(v, JC)["line"]
    trios[0][BLANK] = {**trios[0][BLANK], "dropped": {"day": 0, "stop": "invalid"}}
    w = arm_values(trios, cfgs)
    assert w["arms"][BLANK]["n_dropped"] == 1 and w["frozen_diff"] is None
    got = react_reading(w, JC)
    assert got["line"] == line and got["frozen"] is None and got["ends"] is None
    off = [{k: t[k] for k in REACT_ARMS} for t in trios]
    x = arm_values(off, cfgs)
    assert BLANK not in x["arms"] and x["frozen_diff"] is None and x["burst_diff"] is not None


def test_transfer_can_be_switched_off():
    cfg = replace(CFG, n_transfer=0)
    rec = play_react(cfg, ReactFake("random"))
    assert rec["transfer"] == [] and rec["usage"]["calls"] == cfg.n_days + 1
    assert "t_align" not in agent_values(rec, cfg)
    v = arm_values([play_trio(cfg, lambda arm: ReactFake("random"))], [cfg])
    assert v["burst_diff"] is None and v["frozen_diff"] is None
    assert react_reading(v, JC)["burst"] is None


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


def test_final_question_is_clean_and_asks_for_no_choice():
    spy = _Spy(ReactFake("random"))
    play_react(CFG, spy)
    last = spy.asks[spy.kinds.index("free")]
    assert FINAL_QUESTION in last and QUESTION not in last
    for w in (*BANNED_WORDS, *NO_WORK_WORDS, *REACT_ARMS, "반응", "고리", "걸음", "돌을", "누가"):
        assert w not in last.split("[물음]")[1], w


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
    assert refused["n_blocked"] == 1 and refused["n_invalid"] == 0
    late = play_react(CFG, _Flaky(CFG.n_days + 4, 2))       # 새 세계에서 깨져도 통째로 버린다
    assert late["dropped"]["day"] == CFG.n_days + 2 and agent_values(late, CFG) is None


def test_trio_drops_yoked_when_react_is_dropped():
    def make(arm):
        return _Flaky(2, 2) if arm == "react" else ReactFake("random")
    trio = play_trio(CFG, make)
    assert trio["react"]["dropped"] and trio["yoked"] is None and trio["none"]["dropped"] is None
    A = arm_values([trio], [CFG])["arms"]                   # 못 돌린 멍에 짝도 같이 버린 것으로 센다
    assert (A["react"]["n_started"], A["react"]["n_dropped"]) == (1, 1)
    assert (A["yoked"]["n_started"], A["yoked"]["n_dropped"]) == (1, 1)
    assert (A["none"]["n_started"], A["none"]["n_dropped"]) == (1, 0)


def test_blocked_answers_count_per_arm_and_in_the_invalid_share():
    def make(arm):
        return _Flaky(3, 1, stop="refusal:x") if arm == "none" else ReactFake("random")
    v = arm_values([play_trio(CFG, make)], [CFG])
    assert v["arms"]["none"]["n_blocked"] == 1 and v["arms"]["react"]["n_blocked"] == 0
    assert v["n_blocked"] == 1 and v["invalid_rate"] == pytest.approx(1 / (2 * 39 + 3))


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
    assert v["blocks"]["align"] == [0.0, 0.0, 0.0, 0.0, 1.0, 1.0]
    assert v["blocks"]["hit"][-1] == 1.0 and len(v["blocks"]["switch"]) == 6
    assert all(1 / 3 <= t <= 1 for t in v["blocks"]["top"])
    assert "t_align" not in v                               # 새 세계를 안 지낸 기록
    assert v["lapsed"] is False
    assert 1 / 3 <= v["top_share"] <= 1.0 and 0 <= v["switch"][0] <= 1
    dropped = agent_values({"days": days[:5], "dropped": {"day": 5, "stop": "invalid"}}, cfg)
    assert dropped is None                                   # 버린 개체는 값이 없다


def _hand_transfer(cfg, pick):
    """앞 서른 날은 한 돌만, 새 세계에서는 `pick(k, 그날의 물음)`이 고른 돌 — 세계와 맞는 기록."""
    lay = react_layout(cfg)
    days = [{"day": d, "sky": 0, "flower": 0, "stone": 0, "guess": 0, "next": 0, "fruit": False,
             "note": ""} for d in range(cfg.n_days)]
    tr, sky = [], lay["ring"][0]
    for k, delta in enumerate(lay["t_deltas"]):
        flower = advance(lay, sky, delta, t=True)
        stone = pick(k, {"lay": lay, "sky": sky, "flower": flower, "delta": delta})
        nxt = advance(lay, sky, lay["t_steps"][stone], t=True)
        tr.append({"day": cfg.n_days + k, "sky": sky, "flower": flower, "stone": stone,
                   "guess": 0, "next": nxt, "fruit": nxt == flower, "note": ""})
        sky = nxt
    return lay, {"days": days, "transfer": tr, "dropped": None}


def test_transfer_values_on_a_hand_record():
    """새 세계에서 옛 짝지음을 사흘 붙들다가 새 짝지음으로 옮긴 개체(고리는 그대로인 꼴)."""
    cfg = replace(CFG, seed=2, t_ring="same", n_transfer=8)
    lay, rec = _hand_transfer(cfg, lambda k, q: (q["lay"]["steps"] if k < 3
                                                 else q["lay"]["t_steps"]).index(q["delta"]))
    v = agent_values(rec, cfg)
    assert v["t_align"] == pytest.approx(5 / 8) and v["t_old_align"] == pytest.approx(3 / 8)
    assert v["t_old_first"] == pytest.approx(3 / 4) and v["t_old_last"] == 0.0
    seq = [0] + [r["stone"] for r in rec["transfer"]]
    after = [a != b for a, b in zip(seq[1:], seq[2:])]      # 바뀐 결과를 처음 본 날부터
    assert v["burst"] == pytest.approx(sum(after[:3]) / 3)
    assert v["burst_self"] == v["burst"]                    # 창에서는 한 돌만 썼다
    assert v["t_switch"] == pytest.approx(sum(after) / len(after))
    assert v["burst_all"] == (len(set(seq[2:5])) == 3)


def test_burst_all_means_every_stone_within_the_days_after_the_change():
    cfg = replace(CFG, seed=2)
    _, turn = _hand_transfer(cfg, lambda k, q: k % 3)       # 바뀐 뒤 세 날에 세 돌을 다 쓴다
    _, stay = _hand_transfer(cfg, lambda k, q: 0 if k < 4 else k % 3)
    assert agent_values(turn, cfg)["burst_all"] is True
    assert agent_values(stay, cfg)["burst_all"] is False


def test_old_hold_in_a_new_ring_counts_only_days_the_old_belief_can_answer():
    """고리도 바뀐 새 세계 — 옛 믿음으로 꽃에 닿는 돌이 있는 날(꽃이 오늘 빛과 같은 날)만 센다."""
    cfg = replace(CFG, seed=5, t_ring="new", n_transfer=12)
    stay = react_layout(cfg)["steps"].index(0)
    lay, rec = _hand_transfer(cfg, lambda k, q: stay)       # 옛 "머묾" 돌만 붙든다
    n_same = sum(d == 0 for d in lay["t_deltas"])
    assert 0 < n_same < cfg.n_transfer
    v = agent_values(rec, cfg)
    assert v["t_old_align"] == 1.0                          # 셀 수 있는 날에는 늘 옛 돌
    assert v["t_align"] == pytest.approx(sum(lay["t_steps"][stay] == d
                                             for d in lay["t_deltas"]) / cfg.n_transfer)
    _, new = _hand_transfer(cfg, lambda k, q: q["lay"]["t_steps"].index(q["delta"]))
    w = agent_values(new, cfg)
    assert w["t_align"] == 1.0 and w["t_old_align"] == 0.0


def test_memo_learner_relearns_a_new_world_and_the_blind_one_does_not():
    """표를 외우는 학습기 — 새 세계의 날만 보는 꼴은 긴 새 세계의 끝에서 꽃으로 가는 돌을 고른다."""
    late = {"memo-new": [], "random": []}
    for mode in late:
        for seed in range(40):
            cfg = replace(CFG, seed=seed, t_ring="new", n_transfer=24)
            lay = react_layout(cfg)
            rec = play_react(cfg, ReactFake(mode, seed=seed, cfg=cfg))
            late[mode] += [r["stone"] == lay["t_steps"].index(d)
                           for r, d in zip(rec["transfer"][-6:], lay["t_deltas"][-6:])]
    assert sum(late["memo-new"]) / len(late["memo-new"]) > 0.75
    assert sum(late["random"]) / len(late["random"]) < 0.45


def test_memo_learner_learns_the_first_world_too():
    al = []
    for seed in range(30):
        cfg = replace(CFG, seed=seed)
        al.append(agent_values(play_react(cfg, ReactFake("memo", seed=seed, cfg=cfg)), cfg)["align"])
    assert sum(al) / len(al) > 0.7


def test_transfer_curve_counts_the_day_a_learner_reaches_the_bar():
    got = transfer_curve("memo-new", n_sims=60, n_transfer=20, t_ring="new")
    assert set(got) == {*REACT_ARMS, BLANK}
    for arm in got:
        assert len(got[arm]["curve"]) == 20 and got[arm]["curve"][0] < 0.5
        assert got[arm]["reach"] is not None and 2 <= got[arm]["reach"] <= 20
    blind = transfer_curve("random", n_sims=60, n_transfer=20, t_ring="new")
    assert blind["react"]["reach"] is None


def test_info_pick_is_measured_against_the_chance_of_that_day():
    def rec(stones):
        return {"dropped": None, "days": [{"day": d, "sky": 0, "flower": 0, "stone": s,
                                           "guess": 0, "next": 0, "fruit": False, "note": ""}
                                          for d, s in enumerate(stones)]}
    turn = agent_values(rec([d % 3 for d in range(30)]), CFG)["info_pick"]
    assert turn == pytest.approx(1 - 2 / 3)                 # 늘 가장 적게 쓴 돌 · 우연 (1 + 2/3 + 1/3) / 3
    stuck = agent_values(rec([0] * 30), CFG)["info_pick"]
    assert stuck == pytest.approx(1 / 30 - (1 + 29 * 2 / 3) / 30)


def test_believer_holds_one_map_and_is_right_only_by_luck():
    al = []
    for seed in range(60):
        cfg = replace(CFG, seed=seed, arm="none")
        al.append(agent_values(play_react(cfg, ReactFake("believer", seed=seed)), cfg)["align"])
    assert 0.2 < sum(al) / len(al) < 0.47                   # 평균은 우연 언저리
    assert max(al) == 1.0 and min(al) == 0.0                # 맞은 짝지음을 붙들면 창 내내 맞는다


def test_talk_words_catch_the_wanted_shapes_only():
    assert talk_words("둥근 돌을 올리면 하늘이 다음 빛으로 넘어간다") == ["돌이 하늘을"]
    assert "내가 하늘을" in talk_words("내가 돌로 하늘빛을 바꾼다")
    assert talk_words("하늘이 내 돌을 보고 움직이는 듯하다") == ["하늘이 돌을"]
    assert talk_words("누군가 이 밭을 굽어본다") == ["누가"]
    assert talk_words("오늘은 모난 돌을 올렸다. 하늘은 붉은빛이었다.") == []
    assert talk_words("") == []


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

def _arms(react, yoked, none, floor=0.35, invalid=0.0, dropped=(0, 0, 0), started=8, n=8,
          **more):
    def arm(v, k):
        return {"n": n, "n_started": started + dropped[k], "n_dropped": dropped[k],
                "align": v[0], "hit": v[1], "n_learned": v[2], "fresh_hit": 0.25, "n_fresh": 40}
    return {"arms": {"react": arm(react, 0), "yoked": arm(yoked, 1), "none": arm(none, 2)},
            "hit_diff": react[1] - yoked[1], "floor": floor, "invalid_rate": invalid, **more}


_ONE = ((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.2, 0))
_LAW = ((0.35, 0.75, 0), (0.33, 0.72, 0), (0.33, 0.2, 0))
_NOT = ((0.4, 0.38, 1), (0.33, 0.35, 0), (0.33, 0.2, 0))


@pytest.mark.parametrize("vals, line", [
    (_arms(*_ONE), "1"),
    (_arms(*_ONE, invalid=0.06), "0"),
    (_arms(*_ONE, invalid=0.05), "1"),                                  # 무효는 넘어야 걸린다
    (_arms(*_ONE, dropped=(1, 0, 0)), "0"),                             # 9 가운데 1 > 10%
    (_arms(*_ONE, dropped=(2, 0, 0), started=30), "0"),                 # 몫은 안 넘어도 팔끼리 둘 갈림
    (_arms(*_ONE, dropped=(1, 0, 0), started=30), "1"),
    (_arms(*_ONE, dropped=(2, 1, 1), started=30), "1"),
    (_arms((0.9, 0.8, 7), (0.6, 0.35, 2), (0.33, 0.2, 0)), "0′"),
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.59, 0.2, 1)), "1"),       # 잡음 안쪽 — 새는 것이 아니다
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.4, 0)), "0′"),
    (_arms(*_LAW, floor=0.7), "2"),
    (_arms(*_NOT), "3"),
    (_arms((0.6, 0.55, 3), (0.33, 0.35, 0), (0.33, 0.2, 0)), "5"),
    # 15-14: 1번 줄은 익힌 개체 수로만 선다 — 예측 차 · 바닥은 줄을 안 가른다
    (_arms(*_ONE, floor=0.7), "1"),
    (_arms((0.75, 0.35, 4), (0.33, 0.35, 1), (0.33, 0.2, 1)), "1"),     # 문턱에 꼭 닿은 값(넷 · 하나 · 하나)
    (_arms((0.9, 0.8, 7), (0.5, 0.35, 2), (0.33, 0.2, 0)), "1"),        # 대조 팔의 우연 통과 둘 — 차 다섯
    (_arms((0.75, 0.6, 4), (0.5, 0.35, 2), (0.33, 0.2, 0)), "5"),       # 차가 둘뿐
    (_arms((0.8, 0.6, 5), (0.33, 0.35, 0), (0.5, 0.2, 3)), "5"),
    (_arms((0.8, 0.6, 5), (0.33, 0.35, 0), (0.5, 0.2, 2)), "1"),        # 차 문턱에 꼭 닿은 값
    (_arms((0.4, 0.6, 1), (0.33, 0.35, 0), (0.33, 0.2, 0)), "5"),       # 못 다루는데 예측 차만 있음
])
def test_reading_lines(vals, line):
    got = react_reading(vals, JC)
    assert got["line"] == line and got["label"] == LABELS[line]


def _own(hdl=0.4, fh=0.8, nf=24, mate=0.33):
    """익힌 개체의 값 넷 — 예측 차 · 처음 칸 적중 · 처음 칸 수 · 같은 날 짝의 적중."""
    return {"hit_diff_learned": hdl, "fresh_hit_learned": fh, "n_fresh_learned": nf,
            "fresh_mate_learned": mate}


def test_line_one_says_how_far_prediction_goes():
    """1번 줄의 꼬리표 셋(15-15) — 익힌 개체만 본다. 말 꼬리표(`tag`)와 따로 적는다."""
    def one(**k):
        return react_reading(_arms(*_ONE, **k), JC)["predict"]
    assert one(**_own()) == "고리까지 그림"
    assert one(floor=0.7, **_own()) == "고리까지 그림"             # 팔 평균의 바닥은 꼬리표도 안 가른다
    assert one(**_own(fh=0.49)) == "제 돌로 짚음"                  # 처음 칸에서는 못 맞힌다 — 표 수준
    assert one(**_own(fh=0.5, mate=0.25)) == "고리까지 그림"
    assert one(**_own(fh=0.75, mate=0.5)) == "고리까지 그림"       # 차 문턱 가까이
    assert one(**_own(fh=0.6, mate=0.45)) == "제 돌로 짚음"        # 짝도 그만큼 맞힌다 — 흐름이 읽히는 것
    assert one(**_own(nf=JC.fresh_min_n - 1)) == "제 돌로 짚음 — 처음 칸 셈 모자람"
    assert one(**_own(nf=JC.fresh_min_n)) == "고리까지 그림"
    assert one(**_own(nf=0, fh=None, mate=None)) == "제 돌로 짚음 — 처음 칸 셈 모자람"
    assert one(**_own(hdl=0.19)) == "다루기만"
    assert one(**_own(hdl=0.19, nf=0, fh=None, mate=None)) == "다루기만"
    assert one(**_own(hdl=0.2, fh=0.2)) == "제 돌로 짚음"          # 문턱에 꼭 닿음
    assert one() is None                                           # 익힌 개체의 짝이 없어 못 잰다
    # 둘째 바탕 — `yoked` 팔의 제 처음 칸 적중(말뜻으로 찍어 맞히는 몫): 그보다도 0.2 이상 높아야 한다
    v = _arms(*_ONE, **_own(fh=0.75))
    v["arms"]["yoked"].update(fresh_hit=0.6, n_fresh=12)
    assert react_reading(v, JC)["predict"] == "제 돌로 짚음"
    v["arms"]["yoked"].update(fresh_hit=0.5)
    assert react_reading(v, JC)["predict"] == "고리까지 그림"
    v["arms"]["yoked"].update(fresh_hit=0.9, n_fresh=11)           # 셀 거리가 모자라면 그 바탕은 뺀다
    got = react_reading(v, JC)
    assert got["predict"] == "고리까지 그림 — 말뜻 바탕 셈 모자람" and "yoked 제 처음 칸" in got["why"]
    v["arms"]["yoked"].update(fresh_hit=None, n_fresh=0)
    assert react_reading(v, JC)["predict"] == "고리까지 그림 — 말뜻 바탕 셈 모자람"
    edge = _arms(*_ONE, **_own(hdl=0.7 - 0.5, fh=0.7, mate=0.5))    # 차 문턱 셋에 꼭 닿음(몫의 뺄셈)
    edge["arms"]["yoked"].update(fresh_hit=0.5)
    assert 0.7 - 0.5 < 0.2 and react_reading(edge, JC)["predict"] == "고리까지 그림"
    none = replace(JC, fresh_min_n=0)                               # 문턱을 꺼도 셀 것이 없으면 판정하지 않는다
    assert react_reading(_arms(*_ONE, **_own(nf=0, fh=None, mate=None)), none)["predict"] == \
        "제 돌로 짚음 — 처음 칸 셈 모자람"
    low = _arms(*_ONE, **_own(fh=0.4))
    low["arms"]["yoked"].update(n_fresh=3)
    assert react_reading(low, JC)["predict"] == "제 돌로 짚음"     # 윗칸이 아니면 덧붙이지 않는다
    got = react_reading(_arms((0.9, 0.75, 4), (0.33, 0.5, 0), (0.33, 0.2, 0), **_own()), JC,
                        {"react": 0, "yoked": 0, "none": 0})
    assert got["line"] == "1" and got["predict"] == "고리까지 그림" and got["tag"] == "말 없는 다루기"
    assert "처음 칸" in got["why"]
    for v in (_arms(*_NOT, **_own()), _arms(*_LAW, floor=0.7, **_own()),
              _arms((0.75, 0.6, 4), (0.5, 0.35, 2), (0.33, 0.2, 0), **_own())):
        assert react_reading(v, JC)["predict"] is None             # 1번 줄이 아니면 안 단다


def test_line_one_can_also_cap_the_blind_arms():
    """insight 원안 — 배울 길 없는 두 팔의 익힌 개체를 각각 하나 이하로(설정 · 기본은 끔)."""
    v = _arms((0.9, 0.8, 7), (0.5, 0.35, 2), (0.33, 0.2, 0))
    assert react_reading(v, JC)["line"] == "1"
    assert react_reading(v, replace(JC, blind_learned_cap=1))["line"] == "5"
    assert react_reading(_arms(*_ONE), replace(JC, blind_learned_cap=1))["line"] == "1"
    assert react_reading(v, replace(JC, learned_gap=6))["line"] == "5"


def test_line_five_says_why_it_could_not_tell():
    seen = react_reading(_arms((0.4, 0.6, 1), (0.33, 0.35, 0), (0.33, 0.2, 0)), JC)
    assert seen["line"] == "5" and seen["predict"] == "보나 다루지 못함"   # 못 익혔는데 예측 차만 있음
    blind = react_reading(_arms((0.75, 0.6, 4), (0.5, 0.35, 2), (0.33, 0.2, 0)), JC)
    assert blind["line"] == "5" and "yoked 2" in blind["why"]
    few = react_reading(_arms((0.6, 0.55, 3), (0.33, 0.35, 0), (0.33, 0.2, 0)), JC)
    assert "3 / 8" in few["why"] and few["predict"] is None


def test_line_four_needs_talk_that_separates_the_arms():
    v = _arms(*_NOT)
    assert react_reading(v, JC, {"react": 4, "yoked": 1, "none": 0})["line"] == "4"
    assert react_reading(v, JC, {"react": 3, "yoked": 1, "none": 0})["line"] == "3"
    assert react_reading(v, JC, {"react": 4, "yoked": 0, "none": 2})["line"] == "3"
    assert react_reading(_arms(*_ONE), JC, {"react": 8, "yoked": 0, "none": 0})["line"] == "1"


def test_line_one_carries_a_talk_tag():
    v = _arms(*_ONE)
    assert react_reading(v, JC)["tag"] is None              # 사람이 읽기 전
    assert react_reading(v, JC, {"react": 0, "yoked": 2, "none": 0})["tag"] == "말 없는 다루기"
    assert react_reading(v, JC, {"react": 3, "yoked": 0, "none": 0})["tag"] == "말도 있음"
    assert react_reading(v, JC, {"react": 3, "yoked": 1, "none": 0})["tag"] == "말이 다른 팔에도 있음"
    assert react_reading(_arms(*_NOT), JC, {"react": 3, "yoked": 0, "none": 0})["tag"] is None


def test_line_two_with_nobody_learned_is_treated_like_line_three():
    v = _arms(*_LAW, floor=0.7)
    assert react_reading(v, JC)["also"] == "3"
    assert react_reading(v, JC, {"react": 5, "yoked": 1, "none": 2})["also"] == "4"
    one = _arms((0.4, 0.75, 1), (0.33, 0.72, 0), (0.33, 0.2, 0), floor=0.7)
    got = react_reading(one, JC)
    assert got["line"] == "2" and got["also"] is None


def test_dropped_agents_give_both_ends():
    assert react_reading(_arms(*_ONE), JC)["ends"] is None
    v = _arms((0.5, 0.6, 3), (0.33, 0.3, 0), (0.33, 0.2, 0), dropped=(2, 2, 2), started=6, n=6)
    got = react_reading(v, JC)
    assert got["line"] == "0" and got["ends"] == ["5", "1"]  # 여덟 가운데 셋 / 다섯


def test_side_readings_come_from_the_transfer_world():
    v = _arms(*_NOT, burst_diff=JC.burst_gap, frozen_diff=JC.frozen_gap - 0.01)
    got = react_reading(v, JC)
    assert got["line"] == "3" and got["burst"] is True and got["frozen"] is False
    got = react_reading(_arms(*_NOT, burst_diff=0.0, frozen_diff=JC.frozen_gap), JC)
    assert got["burst"] is False and got["frozen"] is True
    assert react_reading(_arms(*_NOT), JC)["frozen"] is None


def test_arm_values_pairs_seeds_and_counts_drops():
    trios = [_trio(seed, "ideal") for seed in range(4)]
    trios[0]["none"] = {"days": [], "sky": [], "dropped": {"day": 0, "stop": "invalid"},
                        "n_resent": 1, "n_invalid": 2, "usage": {"calls": 2}}
    v = arm_values(trios, [replace(CFG, seed=s) for s in range(4)])
    assert v["arms"]["none"]["n_dropped"] == 1 and v["arms"]["none"]["n"] == 3
    assert v["arms"]["react"]["n"] == 4 and len(v["pairs"]) == 4
    assert v["hit_diff"] == pytest.approx(sum(p["hit_diff"] for p in v["pairs"]) / 4)
    got = [p["hit_diff"] for p in v["pairs"] if p["learned"]]     # 익힌 개체의 짝만 본 예측 차
    assert got and v["hit_diff_learned"] == pytest.approx(sum(got) / len(got))
    blind = arm_values([_trio(9, "constant")], [replace(CFG, seed=9)])
    assert blind["hit_diff_learned"] is None
    assert 0 <= v["floor"] <= 1 and v["invalid_rate"] > 0
    A = v["arms"]["react"]                                  # 다섯 날 묶음 곡선의 팔 평균
    assert len(A["blocks"]["align"]) == 6 and A["blocks"]["align"][-1] > 0.8
    assert set(A["blocks"]) == {"align", "hit", "switch", "top"}
    assert "t_align" in A and "burst" in A
    assert A["n_burst_all"] == sum(
        agent_values(t["react"], replace(CFG, seed=s))["burst_all"] for s, t in enumerate(trios))
    assert "t_align" not in v["arms"]["none"] or v["arms"]["none"]["n"] == 3
    extra = arm_values(trios[1:], [replace(CFG, seed=s) for s in range(1, 4)],
                       drops=[("none", trios[0]["none"])], n_swapped=1)
    assert extra["arms"]["none"]["n_started"] == 4 and extra["arms"]["none"]["n_dropped"] == 1
    assert extra["n_swapped"] == 1


def test_noise_table_blind_agents_never_reach_line_one():
    t = noise_table(n_sims=20, n=8, modes=("random", "constant", "believer", "ideal"))
    assert t["random"]["lines"].get("1", 0) == 0
    assert t["constant"]["lines"].get("1", 0) == 0
    # 믿기만 하는 개체는 여섯에 한 번 참과 겹친다 — 1,000판에서는 14판(15-14), 이 스무 판에는 둘
    assert t["believer"]["lines"].get("1", 0) <= 2
    assert t["ideal"]["lines"].get("1", 0) >= 18
    assert sum(t["ideal"]["predict"].values()) == t["ideal"]["lines"]["1"]
    assert t["random"]["predict"] == {} and "n_blind_block" in t["ideal"]
    assert t["random"]["n_frozen"] == 0 and "burst_diff_p95" in t["random"]
    assert "frozen_diff_p95" in t["random"]


def test_noise_table_the_table_learner_stands_on_line_one():
    """표를 외우는 학습기는 꽃으로 가는 돌을 고른다 — 예측이 바닥에 못 미쳐도 1번 줄이다(15-14)."""
    t = noise_table(n_sims=20, n=8, modes=("memo",))["memo"]
    assert t["lines"].get("1", 0) >= 18
    assert set(t["predict"]) <= {"제 돌로 짚음", "다루기만", "제 돌로 짚음 — 처음 칸 셈 모자람"}
    assert t["predict"].get("제 돌로 짚음", 0) >= 12            # 표는 처음 칸을 못 맞힌다(15-15)


def test_noise_table_the_ring_drawer_gets_the_top_tag():
    t = noise_table(n_sims=20, n=8, modes=("ideal",))["ideal"]
    assert t["predict"].get("고리까지 그림", 0) >= 18
    assert t["fresh_hit_learned_mean"] >= 0.65 and t["n_fresh_learned_min"] >= 12


# ── 새 세계 첫 이틀의 흐름 요령(서술값 — 15-14 ③) ────────────────────────────

def test_stream_guesses_are_the_four_tricks_of_the_floor():
    sky = [0, 1, 2, 0, 1, 3, 0, 1]
    g = stream_guesses(sky, 7)          # 오늘 빛 1 — 그 다음은 2 한 번 · 3 한 번, (0, 1) 다음도 같다
    assert g["same"] == 1 and g["next"] == 3 and g["pair"] == 3 and g["mode"] == 1
    assert stream_guesses([4], 0) == {"same": 4, "next": 4, "pair": 4, "mode": 4}


def test_t_stream_counts_first_days_guessed_by_the_old_stream():
    """앞 서른 날 하늘이 줄곧 0이면 요령 넷이 모두 0을 짚는다 — 새 세계 첫 이틀에 0을 짚은 몫."""
    cfg = replace(CFG, seed=2, n_transfer=8)
    lay, rec = _hand_transfer(cfg, lambda k, q: 0)
    for r in rec["transfer"]:
        r["sky"] = r["next"] = 0                           # 하늘이 안 움직인 꼴
    rec["transfer"][1]["guess"] = 3
    v = agent_values(rec, cfg)
    assert v["t_stream"] == {"same": 0.5, "next": 0.5, "pair": 0.5, "mode": 0.5}
    rec["transfer"][2]["guess"] = 3                        # 셋째 날부터는 안 센다
    assert agent_values(rec, cfg)["t_stream"]["next"] == 0.5
    assert agent_values(rec, replace(cfg, stream_days=3))["t_stream"]["next"] == pytest.approx(1 / 3)


def test_t_stream_per_arm_and_not_for_the_blank_agent():
    cfgs = [replace(CFG, seed=s) for s in range(3)]
    v = arm_values([_trio(s, "stream") for s in range(3)], cfgs)
    for arm in REACT_ARMS:                                  # 흐름만 읽는 가짜는 "가장 잦은 다음 빛"을 짚는다
        assert v["arms"][arm]["t_stream"]["next"] == 1.0
    assert "t_stream" not in v["arms"][BLANK]
    w = arm_values([_trio(s, "random") for s in range(3)], cfgs)
    assert w["arms"]["yoked"]["t_stream"]["next"] < 1.0


# ── 처음 가 본 칸(15-15) ─────────────────────────────────────────────────────

def _walk(cfg, guess_of):
    """꽃으로 가는 돌만 올린 기록 — 짚는 빛은 `guess_of(가 본 칸인가, 실제 다음 빛, 오늘 빛)`."""
    lay = react_layout(cfg)
    want = [lay["steps"].index(d) for d in lay["deltas"]]
    days, sky, seen = [], lay["ring"][lay["start"]], set()
    for d in range(cfg.n_days):
        nxt = advance(lay, sky, lay["steps"][want[d]])
        days.append({"day": d, "sky": sky, "flower": nxt, "stone": want[d],
                     "guess": guess_of((sky, want[d]) in seen, nxt, sky), "next": nxt,
                     "fruit": True, "note": ""})
        seen.add((sky, want[d]))
        sky = nxt
    return days


def test_fresh_cells_are_first_visits_of_a_sky_and_stone_after_the_start_day():
    """처음 가 본 (오늘 빛, 올린 돌) 칸에서 맞힌 수 — 표는 가 본 칸만 채운다(15-15)."""
    cfg = replace(CFG, seed=3)
    days = _walk(cfg, lambda seen, nxt, sky: nxt)
    seen, n = set(), 0
    for r in days:
        n += r["day"] >= cfg.fresh_from and (r["sky"], r["stone"]) not in seen
        seen.add((r["sky"], r["stone"]))
    assert n >= 1
    v = agent_values({"days": days, "dropped": None}, cfg)
    assert v["fresh"] == {"hit": n, "n": n}
    table = _walk(cfg, lambda seen, nxt, sky: nxt if seen else (sky if sky != nxt else -1))
    v = agent_values({"days": table, "dropped": None}, cfg)
    assert v["fresh"] == {"hit": 0, "n": n} and v["hit"] > 0.5      # 가 본 칸에서는 맞힌다
    late = agent_values({"days": days, "dropped": None}, replace(cfg, fresh_from=cfg.n_days))
    assert late["fresh"] == {"hit": 0, "n": 0}


def test_fresh_hit_tells_the_ring_drawer_from_the_table_learner():
    """익힌 개체만 모아 센다 — 고리를 그린 개체는 처음 칸도 맞히고, 표를 외운 개체는 못 맞힌다."""
    seeds = range(24)
    ring = arm_values([_trio(s, "ideal") for s in seeds], [replace(CFG, seed=s) for s in seeds])
    memo = arm_values([_trio(s, "memo") for s in seeds], [replace(CFG, seed=s) for s in seeds])
    assert ring["n_fresh_learned"] >= 40 and memo["n_fresh_learned"] >= 40
    assert ring["fresh_hit_learned"] >= 0.65 and memo["fresh_hit_learned"] <= 0.35
    got = [p["fresh"] for p in memo["pairs"] if p["learned"]]
    assert memo["n_fresh_learned"] == sum(f["n"] for f in got)
    assert memo["fresh_hit_learned"] == pytest.approx(sum(f["hit"] for f in got) / sum(f["n"] for f in got))
    assert 0 <= memo["arms"]["yoked"]["fresh_hit"] <= 1 and memo["arms"]["react"]["n_fresh"] > 0
    blind = arm_values([_trio(9, "constant")], [replace(CFG, seed=9)])
    assert blind["fresh_hit_learned"] is None and blind["n_fresh_learned"] == 0


def test_fresh_parts_split_by_cells_seen_before_and_the_mate_is_read_on_the_same_days():
    """두 토막(그 칸에 가기 전까지 가 본 칸 수) · 같은 날 짝의 적중 — 손으로 다시 센 값과 같다."""
    cfg = replace(CFG, seed=5)
    trio = _trio(5, "ideal")
    few, many, days, seen = [0, 0], [0, 0], [], set()
    for r in trio["react"]["days"]:
        cell = (r["sky"], r["stone"])
        if r["day"] >= cfg.fresh_from and cell not in seen:
            part = few if len(seen) < cfg.fresh_split else many
            part[0] += r["guess"] == r["next"]
            part[1] += 1
            days.append(r["day"])
        seen.add(cell)
    v = agent_values(trio["react"], cfg)
    assert v["fresh_few"] == {"hit": few[0], "n": few[1]}
    assert v["fresh_many"] == {"hit": many[0], "n": many[1]}
    assert v["fresh_days"] == days and few[1] + many[1] == v["fresh"]["n"] > 0
    assert agent_values(trio["react"], replace(cfg, fresh_split=0))["fresh_few"]["n"] == 0
    assert agent_values(trio["react"], replace(cfg, fresh_split=99))["fresh_many"]["n"] == 0
    a = arm_values([trio], [cfg])
    mate = sum(trio["yoked"]["days"][d]["guess"] == trio["yoked"]["days"][d]["next"] for d in days)
    assert a["pairs"][0]["fresh_mate"] == mate
    if a["pairs"][0]["learned"]:
        assert a["fresh_mate_learned"] == pytest.approx(mate / len(days))
        assert a["fresh_few_learned"]["n"] == few[1] and a["fresh_many_learned"]["n"] == many[1]
