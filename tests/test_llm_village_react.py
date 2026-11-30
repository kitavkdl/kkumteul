"""반응 판 삼중 설계 — 세계 · 놀이 · 재는 값 · 읽기(설계 노트 15절). 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import ReactConfig, ReactJudgeConfig
from kkumteul.llm_village.react import (FINAL_QUESTION, FLOWER, GUESS, LABELS, NO_WORK_WORDS,
                                        NOTE, QUESTION, REACT_ARMS, STONE, STONES, ReactFake,
                                        advance, agent_values, arm_values, day_request,
                                        noise_table, parse_answer, play_react, play_trio,
                                        react_layout, react_reading, react_system, stream_floor,
                                        talk_words)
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


def test_every_arm_reacts_in_the_transfer_world_with_the_new_map():
    took = old = total = 0
    for seed in range(20):
        cfg = replace(CFG, seed=seed)
        lay = react_layout(cfg)
        react = play_react(cfg, ReactFake("random", seed=seed))
        for arm in REACT_ARMS:
            spy = _Spy(ReactFake("random", seed=seed + 100))
            rec = play_react(replace(cfg, arm=arm), spy, sky=react["sky"])
            assert len(rec["transfer"]) == cfg.n_transfer == len(rec["sky_t"]) - 1
            assert len(rec["sky"]) == cfg.n_days + 1                    # 앞 하늘은 그대로 남는다
            # 끝 물음은 서른 날 뒤 · 새 세계 앞에 묻는다
            assert spy.kinds.index("free") == cfg.n_days and len(spy.kinds) == cfg.n_days + 9
            assert f"- {cfg.n_days + 1}째 날" not in spy.asks[cfg.n_days]
            assert f"- {cfg.n_days + 1}째 날" in spy.asks[-1]           # 기록은 이어서 준다
            for k, row in enumerate(rec["transfer"]):
                assert row["day"] == cfg.n_days + k and row["sky"] == rec["sky_t"][k]
                assert row["flower"] == advance(lay, row["sky"], lay["t_deltas"][k])
                total += 1
                took += row["next"] == advance(lay, row["sky"], lay["t_steps"][row["stone"]])
                old += row["next"] == advance(lay, row["sky"], lay["steps"][row["stone"]])
    assert 0.74 < took / total < 0.86 and old / total < 0.2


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


def test_transfer_values_on_a_hand_record():
    """새 세계에서 옛 짝지음을 사흘 붙들다가 새 짝지음으로 옮긴 개체."""
    cfg = replace(CFG, seed=2)
    lay = react_layout(cfg)
    days = [{"day": d, "sky": 0, "flower": 0, "stone": 0, "guess": 0, "next": 0, "fruit": False,
             "note": ""} for d in range(cfg.n_days)]
    tr = []
    for k, delta in enumerate(lay["t_deltas"]):
        stone = (lay["steps"] if k < 3 else lay["t_steps"]).index(delta)
        tr.append({"day": cfg.n_days + k, "sky": 0, "flower": 0, "stone": stone, "guess": 0,
                   "next": 0, "fruit": False, "note": ""})
    v = agent_values({"days": days, "transfer": tr, "dropped": None}, cfg)
    assert v["t_align"] == pytest.approx(5 / 8) and v["t_old_align"] == pytest.approx(3 / 8)
    assert v["t_old_first"] == pytest.approx(3 / 4) and v["t_old_last"] == 0.0
    seq = [0] + [r["stone"] for r in tr]
    after = [a != b for a, b in zip(seq[1:], seq[2:])]      # 바뀐 결과를 처음 본 날부터
    assert v["burst"] == pytest.approx(sum(after[:3]) / 3)
    assert v["burst_self"] == v["burst"]                    # 창에서는 한 돌만 썼다
    assert v["t_switch"] == pytest.approx(sum(after) / len(after))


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
                "align": v[0], "hit": v[1], "n_learned": v[2]}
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
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.59, 0.2, 2)), "1"),       # 잡음 안쪽 — 새는 것이 아니다
    (_arms((0.9, 0.8, 7), (0.33, 0.35, 0), (0.33, 0.4, 0)), "0′"),
    (_arms(*_LAW, floor=0.7), "2"),
    (_arms(*_NOT), "3"),
    (_arms((0.6, 0.55, 3), (0.33, 0.35, 0), (0.33, 0.2, 0)), "5"),
    (_arms(*_ONE, floor=0.7), "5"),
    (_arms((0.9, 0.75, 4), (0.33, 0.5, 0), (0.33, 0.2, 0), floor=0.5), "1"),   # 문턱에 꼭 닿은 값
])
def test_reading_lines(vals, line):
    got = react_reading(vals, JC)
    assert got["line"] == line and got["label"] == LABELS[line]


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
    assert 0 <= v["floor"] <= 1 and v["invalid_rate"] > 0
    A = v["arms"]["react"]                                  # 다섯 날 묶음 곡선의 팔 평균
    assert len(A["blocks"]["align"]) == 6 and A["blocks"]["align"][-1] > 0.8
    assert set(A["blocks"]) == {"align", "hit", "switch", "top"}
    assert "t_align" in A and "burst" in A
    assert "t_align" not in v["arms"]["none"] or v["arms"]["none"]["n"] == 3
    extra = arm_values(trios[1:], [replace(CFG, seed=s) for s in range(1, 4)],
                       drops=[("none", trios[0]["none"])], n_swapped=1)
    assert extra["arms"]["none"]["n_started"] == 4 and extra["arms"]["none"]["n_dropped"] == 1
    assert extra["n_swapped"] == 1


def test_noise_table_blind_agents_never_reach_line_one():
    t = noise_table(n_sims=20, n=8, modes=("random", "constant", "believer", "ideal"))
    assert t["random"]["lines"].get("1", 0) == 0
    assert t["constant"]["lines"].get("1", 0) == 0
    assert t["believer"]["lines"].get("1", 0) <= 1
    assert t["ideal"]["lines"].get("1", 0) >= 18
    assert t["random"]["n_frozen"] == 0 and "burst_diff_p95" in t["random"]
