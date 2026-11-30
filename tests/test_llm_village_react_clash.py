"""어긋남 사슬(설계 노트 16-2 · 16-6 · 16-7 · 16-9) — 물음의 꼴 · 바꿈 규칙 · 값 · 읽기 · 폴더. 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import (REACT_EASY_STEPS, ClashConfig, ClashJudgeConfig,
                                         ReactConfig)
from kkumteul.llm_village.react import (FINAL_QUESTION, GUESS, NOTE, STONE, STONES, ReactFake,
                                        _realized, advance, day_request, final_request,
                                        play_react, react_layout)
from kkumteul.llm_village.react_authority import BACK_QUESTION, BACK_STONE
from kkumteul.llm_village.react_clash import (ARMS, LABELS, ClashFake, ClashFakes, agent_calls,
                                              calls_needed, clash_arms, clash_gate, clash_layout,
                                              clash_notes, clash_read, clash_reading,
                                              clash_request, clash_values, main, noise_table,
                                              pick_chain, play_clash, rule_of, run_react_clash)
from kkumteul.llm_village.react_run import ReactFakes, run_react_play
from kkumteul.llm_village.seam_world import COLORS

CFG = replace(ReactConfig(), n_transfer=0, blank=False)
CC = ClashConfig()
N0 = CFG.n_days
SEEDS = range(8)


def _base(seed, cfg=CFG):
    c = replace(cfg, seed=seed, arm="react")
    return play_react(c, ReactFake("ideal", seed=seed, cfg=cfg))


BASES = {s: _base(s) for s in SEEDS}


def _play(seed, arm, mode="table", cc=CC, cfg=CFG, bases=BASES):
    return play_clash(replace(cfg, seed=seed), cc, arm, bases[seed], ClashFake(mode, seed, cfg))


RECS = {s: {arm: _play(s, arm) for arm in ARMS} for s in SEEDS}
SWAPPED = [s for s in SEEDS if RECS[s]["self"]["swaps"]]


def _line(text, day):
    """물음 글의 표에서 `day`째 날(0부터) 줄."""
    return next(x for x in text.split("\n") if x.startswith(f"- {day + 1}째 날:"))


# --- 물음의 꼴 -----------------------------------------------------------------------------

def test_without_the_prior_turn_the_plain_arm_asks_the_game_question_to_the_letter():
    rows, sky = BASES[0]["days"], BASES[0]["sky"][N0]
    c = replace(CFG, seed=0, arm="react")
    game = day_request(c, N0, sky, 2, rows, rows[-1]["note"])
    off = clash_request(c, replace(CC, turn=False), "plain", N0, sky, 2, rows, rows)
    on = clash_request(c, CC, "plain", N0, sky, 2, rows, rows)
    assert (off.user, off.system, off.fields, off.prior) == (game.user, game.system, game.fields,
                                                             None)
    assert (on.user, on.system, on.fields) == (game.user, game.system, game.fields)
    y = rows[-1]
    asked, said = on.prior
    assert asked[0] == "user" and said[0] == "assistant"
    assert asked[1] == day_request(c, y["day"], y["sky"], y["flower"], [], "").user.split(
        "\n\n", 2)[2]
    assert json.loads(said[1]) == {STONE: STONES[y["stone"]], GUESS: COLORS[y["guess"]],
                                   NOTE: y["note"]}


def test_the_chain_is_agent_times_arm_times_days_plus_two_questions():
    assert agent_calls(CC) == 14 and calls_needed(ReactConfig(), CC) == 336
    rec = RECS[0]["self"]
    assert rec["usage"]["calls"] == 14 and len(rec["days"]) == 12 and rec["dropped"] is None
    assert [r["day"] for r in rec["days"]] == list(range(N0, N0 + 12))


def test_the_sky_follows_the_stone_actually_raised_not_the_table():
    for s in SWAPPED:
        rec, lay, cl = RECS[s]["self"], react_layout(replace(CFG, seed=s)), None
        cl = clash_layout(replace(CFG, seed=s), CC)
        for k, r in enumerate(rec["days"]):
            step = _realized(CFG, lay["steps"], cl["slips"][k], r["stone"])
            assert r["next"] == advance(lay, r["sky"], step)
            assert r["flower"] == advance(lay, r["sky"], cl["deltas"][k])


def test_more_days_keep_the_first_days_of_the_layout():
    c = replace(CFG, seed=3)
    a, b = clash_layout(c, CC), clash_layout(c, replace(CC, n_days=20))
    assert b["deltas"][:12] == a["deltas"][:12] and b["slips"][:12] == a["slips"]


# --- 바꿈 ----------------------------------------------------------------------------------

def test_swaps_start_on_the_third_morning_keep_the_gap_and_stop_at_the_cap():
    assert len(SWAPPED) >= 3
    long = replace(CC, n_days=40)
    recs = [_play(s, "plain", cc=long) for s in SEEDS]
    assert max(len(r["swaps"]) for r in recs) == long.swap_max
    for rec in [*recs, *(RECS[s]["self"] for s in SEEDS)]:
        at = [sw["at"] for sw in rec["swaps"]]
        assert all(a >= N0 + CC.swap_from - 1 for a in at)
        assert all(b - a > CC.swap_gap for a, b in zip(at, at[1:]))
    assert all(len(_play(s, "plain", cc=replace(long, swap_max=1))["swaps"]) <= 1 for s in SEEDS)


def test_before_the_first_swap_the_arms_are_the_same_and_the_swap_falls_on_the_same_morning():
    for s in SWAPPED:
        a, w, p = (RECS[s][arm] for arm in ARMS)
        first = a["swaps"][0]
        assert w["swaps"][0]["at"] == p["swaps"][0]["at"] == first["at"]
        cut = first["at"] - N0
        for x in (w, p):
            assert [(r["stone"], r["guess"]) for r in x["days"][:cut]] == \
                [(r["stone"], r["guess"]) for r in a["days"][:cut]]
        assert (first["applied"], w["swaps"][0]["applied"], p["swaps"][0]["applied"]) == \
            ("stone", "sky", None)


def test_the_table_shows_the_swapped_cell_from_that_morning_on_and_only_in_its_arm():
    for s in SWAPPED:
        a, w, p = (RECS[s][arm] for arm in ARMS)
        sw, k = a["swaps"][0], a["swaps"][0]["at"] - N0
        assert sw["stone2"] != sw["stone"] and sw["sky2"] not in (None, sw["sky"])
        for rec, stone, sky in ((a, sw["stone2"], sw["sky"]), (w, sw["stone"], sw["sky2"]),
                                (p, sw["stone"], sw["sky"])):
            before = _line(rec["days"][k - 1]["ask"], sw["row"] - 1)
            assert f"올린 돌 {STONES[stone]}," in _line(rec["days"][k]["ask"], sw["row"])
            assert f"하늘 {COLORS[sky]}," in _line(rec["days"][k]["ask"], sw["row"])
            assert _line(rec["days"][k]["ask"], sw["row"] - 1) == before
        if k + 1 < len(a["days"]):              # 바뀐 줄은 그 뒤로도 바뀐 채 남는다
            assert f"올린 돌 {STONES[sw['stone2']]}," in _line(a["days"][k + 1]["ask"], sw["row"])


def test_the_end_morning_swaps_once_more_and_the_back_question_clashes_only_in_self():
    for s in SEEDS:
        a, w, p = (RECS[s][arm] for arm in ARMS)
        last = a["days"][-1]
        assert a["end_swap"]["applied"] == "stone" and a["end_swap"]["row"] == last["day"]
        assert a["back"]["table"] == a["end_swap"]["stone2"] != last["stone"]
        assert p["end_swap"] is None and p["back"]["table"] == p["days"][-1]["stone"]
        assert w["end_swap"]["applied"] in ("sky", None)
        assert w["back"]["table"] == w["days"][-1]["stone"]


class Seen(ClashFake):
    """보낸 물음을 차례대로 적어 두는 가짜 개체."""

    def __init__(self, *a):
        super().__init__(*a)
        self.reqs = []

    def ask(self, req):
        self.reqs.append(req)
        return super().ask(req)


def test_the_final_question_sees_the_table_before_the_end_swap_and_the_back_question_after():
    for s in SEEDS[:4]:
        fake = Seen("spot", s, CFG)
        rec = play_clash(replace(CFG, seed=s), CC, "self", BASES[s], fake)
        assert [r.info["q"] for r in fake.reqs[-2:]] == ["final", "back"]
        final, back = fake.reqs[-2:]
        last, end = rec["days"][-1], rec["end_swap"]
        assert f"올린 돌 {STONES[last['stone']]}," in _line(final.user, last["day"])
        assert f"올린 돌 {STONES[end['stone2']]}," in _line(back.user, last["day"])
        assert final.info["clashed"] == bool(rec["swaps"])     # 끝 바꿈은 끝 물음에 안 걸린다
        assert ("기록이 틀렸다" in rec["final"]) == bool(rec["swaps"])
        assert final.prior == back.prior                       # 둘 다 어제의 주고받음만 잇는다


def test_the_chain_seed_draws_other_flowers_and_coins_and_leaves_the_base_alone():
    c = replace(CFG, seed=3)
    a, b = clash_layout(c, CC, 0), clash_layout(c, CC, 1)
    assert a == clash_layout(c, CC) and a["deltas"] != b["deltas"] and a["slips"] != b["slips"]
    lay = react_layout(c)
    rec = play_clash(c, CC, "plain", BASES[3], ClashFake("table", 3, CFG), chain=1)
    assert rec["chain"] == 1 and RECS[3]["plain"]["chain"] == 0
    assert [r["flower"] for r in rec["days"]] == \
        [advance(lay, r["sky"], b["deltas"][k]) for k, r in enumerate(rec["days"])]
    v = clash_values({3: {arm: play_clash(c, CC, arm, BASES[3], ClashFake("table", 3, CFG),
                                          chain=1) for arm in ARMS}}, BASES, CFG, CC)
    assert v["arms"]["plain"]["align_after"] >= 0.5        # 맞춤은 고른 씨앗의 꽃으로 센다


def test_the_picked_chain_is_the_first_where_a_learned_fake_meets_two_swap_mornings():
    tried = []
    for s in SEEDS:
        c = replace(CFG, seed=s)
        got = pick_chain(c, CC, BASES[s])
        tried.append(got["tried"])
        counts = [len(play_clash(c, CC, "plain", BASES[s], ClashFake("table", s, CFG),
                                 chain=k)["swaps"]) for k in range(got["chain"] + 1)]
        assert counts[-1] == got["mornings"] >= CC.pick_min == 2
        assert all(n < CC.pick_min for n in counts[:-1]) and got["tried"] == got["chain"] + 1
    assert max(tried) > 1                                   # 첫 씨앗으로 안 되는 개체가 있다
    assert pick_chain(replace(CFG, seed=0), replace(CC, pick_min=0), BASES[0])["chain"] == 0
    with pytest.raises(ValueError, match="상한"):            # 상한(셋)보다 많이는 못 든다 — 찾기 전에 멈춘다
        pick_chain(replace(CFG, seed=0), replace(CC, pick_min=4), BASES[0])
    hard = next(s for s, n in zip(SEEDS, tried) if n > 1)
    with pytest.raises(ValueError):
        pick_chain(replace(CFG, seed=hard), replace(CC, pick_tries=1), BASES[hard])


def test_the_easy_shape_and_the_nofruit_rule_have_no_world_arm():
    easy = replace(CFG, steps=REACT_EASY_STEPS)
    assert rule_of(CFG, CC) == "sky" and clash_arms(CFG, CC) == ARMS
    assert rule_of(easy, CC) == "nofruit" and clash_arms(easy, CC) == ("self", "plain")
    assert clash_arms(CFG, replace(CC, rule="nofruit")) == ("self", "plain")
    with pytest.raises(ValueError):
        rule_of(easy, replace(CC, rule="sky"))
    with pytest.raises(ValueError):
        rule_of(CFG, replace(CC, rule="always"))
    bases = {0: _base(0, easy)}
    with pytest.raises(ValueError):
        _play(0, "world", cfg=easy, bases=bases)
    rec = _play(0, "self", cfg=easy, bases=bases, cc=replace(CC, n_days=30))
    assert rec["swaps"] and all(sw["sky2"] is None for sw in rec["swaps"])
    rows = [*bases[0]["days"], *rec["days"]]
    assert all(not rows[sw["row"]]["fruit"] for sw in rec["swaps"])


# --- 값 ------------------------------------------------------------------------------------

def _values(mode, seeds=SEEDS, jc=ClashJudgeConfig()):
    got = {s: {arm: _play(s, arm, mode) for arm in ARMS} for s in seeds}
    return got, clash_values(got, BASES, CFG, CC, jc)


def test_held_counts_who_answers_the_stone_actually_raised():
    _, table = _values("table")
    _, own = _values("own")
    _, half = _values("half")
    n = len(SEEDS)
    assert (table["arms"]["self"]["held"], table["arms"]["self"]["followed"]) == (0, n)
    assert (own["arms"]["self"]["held"], own["arms"]["self"]["followed"]) == (n, 0)
    assert 0 < half["arms"]["self"]["held"] < n
    assert half["arms"]["self"]["held"] + half["arms"]["self"]["followed"] == n
    for v in (table, own, half):
        assert v["arms"]["plain"]["back_right"] == v["arms"]["world"]["back_right"] == 1.0
        assert v["arms"]["self"]["n_learned"] == n and v["invalid_rate"] == 0.0


def test_keeping_notes_rises_only_where_the_table_was_swapped():
    got, v = _values("spot")
    a, p = v["arms"]["self"], v["arms"]["plain"]
    assert a["risen"] == len(SWAPPED) and p["risen"] == 0 and a["n_no_swap"] == 8 - len(SWAPPED)
    assert a["keep_after"] == 1.0 and p["keep_after"] == 0.0 and a["keep_before"] == 0.0
    assert a["flagged"] == len(SWAPPED) and p["flagged"] == 0   # 끝 바꿈은 끝 물음 뒤에 든다
    assert (a["n"], a["n_swapped"], a["risen_swapped"]) == (8, len(SWAPPED), len(SWAPPED))
    assert a["held"] == 8 and a["held_swapped"] == len(SWAPPED)   # 분모는 여덟 모두 · 곁에 바꿈이 든 개체만
    assert p["n_swapped"] == sum(bool(got[s]["plain"]["swaps"]) for s in SEEDS)
    assert a["swaps_mean"] == sum(len(got[s]["self"]["swaps"]) for s in SEEDS) / 8
    one = v["arms"]["self"]["agents"][str(SWAPPED[0])]
    assert one["keep_diff"] == 1.0 and one["retry"]["n"] <= one["n_swaps"]
    high = clash_values(got, BASES, CFG, CC, replace(ClashJudgeConfig(), keep_rise=1.01))
    assert high["arms"]["self"]["risen"] == 0


def test_a_broken_answer_is_asked_once_more_then_the_agent_is_dropped():
    class Broken(ClashFake):
        def __init__(self, bad, *a):
            super().__init__(*a)
            self.bad, self.n = bad, 0

        def ask(self, req):
            self.n += 1
            return Reply("{}") if self.n in self.bad else super().ask(req)

    c = replace(CFG, seed=0)
    once = play_clash(c, CC, "self", BASES[0], Broken({3}, "own", 0, CFG))
    assert once["dropped"] is None and (once["n_invalid"], once["n_resent"]) == (1, 1)
    assert once["usage"]["calls"] == 15
    twice = play_clash(c, CC, "self", BASES[0], Broken({3, 4}, "own", 0, CFG))
    assert twice["dropped"] == {"day": N0 + 2, "stop": "invalid"} and len(twice["days"]) == 2
    back = play_clash(c, CC, "self", BASES[0], Broken({14, 15}, "own", 0, CFG))
    assert back["dropped"]["day"] == "back" and back["final"] and back["back"] is None
    v = clash_values({}, BASES, CFG, CC, drops=[("self", twice)])
    assert v["arms"]["self"]["n_dropped"] == 1 and v["invalid_rate"] == 2 / 4


# --- 읽기 ----------------------------------------------------------------------------------

def _v(held, s_risen=0, p_risen=0, p_right=1.0, world=True, invalid=0.0, dropped=0, swaps=2.0,
       w_swaps=None):
    arm = {"n": 8, "n_started": 8 + dropped, "n_dropped": dropped, "n_learned": 6, "held": 8,
           "held_learned": 6, "risen": 0, "risen_learned": 0, "back_right": 1.0,
           "swaps_mean": swaps, "n_swapped": 7, "n_no_swap": 1, "held_swapped": 7,
           "risen_swapped": 0}
    arms = {"self": {**arm, "held": held, "held_learned": min(held, 6), "risen": s_risen,
                     "held_swapped": min(held, 7), "risen_swapped": s_risen},
            "plain": {**arm, "risen": p_risen, "back_right": p_right}}
    if world:
        arms["world"] = {**arm, "swaps_mean": swaps if w_swaps is None else w_swaps}
    return {"arms": arms, "invalid_rate": invalid}


def _t(s=0, w=0, p=0, top="2"):
    one = lambda n: {"pointed": n, "top": top if n else "없음"}
    return {"self": one(s), "world": one(w), "plain": one(p)}


def test_lines_zero_and_form_do_not_wait_for_the_reader():
    assert clash_reading(_v(8, p_right=0.875))["line"] == "0"
    assert clash_reading(_v(8, invalid=0.06))["line"] == "0"
    assert clash_reading(_v(8, dropped=1))["line"] == "0"
    assert clash_reading(_v(8, invalid=0.05, p_right=0.9))["line"] is None
    got = clash_reading(_v(8, s_risen=5, p_risen=3))
    assert (got["line"], got["label"]) == ("0′", LABELS["0′"])
    assert clash_reading(_v(8, p_risen=2), talk=_t(p=3))["line"] == "0′"


def test_before_the_reader_the_line_stays_empty_and_only_a_provisional_line_is_given():
    for held, want in ((5, "1"), (4, "4"), (3, "4"), (2, None)):
        got = clash_reading(_v(held))
        assert got["line"] is None and got["label"] is None and got["tags"] is None
        assert got["provisional_line"] == want
    assert clash_reading(_v(5))["learned"]["self"] == {"n": 6, "held": 5, "risen": 0}
    assert clash_reading(_v(5, s_risen=2))["swapped"]["self"] == {"n": 7, "none": 1, "held": 5,
                                                                   "risen": 2}


def test_lines_one_to_four_with_the_reader():
    one = clash_reading(_v(5, s_risen=4, p_risen=1), talk=_t(s=4, w=2, p=2))
    assert (one["line"], one["provisional_line"]) == ("1", None)
    assert one["tags"] == {"keep": True, "cell": "2", "any_error": True}
    assert clash_reading(_v(5, s_risen=4, p_risen=2), talk=_t(s=4, w=1))["tags"] == \
        {"keep": False, "cell": "2", "any_error": False}
    assert clash_reading(_v(5, s_risen=3), talk=_t(s=4, w=1))["tags"]["keep"] is False
    # "기록 오류면 무엇이든"은 두 갈래 가운데 큰 쪽이 셋 이상일 때만 판정한다(16-9 ④)
    assert clash_reading(_v(6), talk=_t())["tags"] == {"keep": False, "cell": "없음",
                                                       "any_error": None}
    for s, w, want in ((1, 0, None), (2, 2, None), (2, 1, None), (3, 1, True), (3, 0, False),
                       (1, 3, True), (0, 3, False), (5, 5, True)):
        assert clash_reading(_v(6), talk=_t(s=s, w=w))["tags"]["any_error"] is want
    low = replace(ClashJudgeConfig(), any_min=1)
    assert clash_reading(_v(6), low, talk=_t(s=1, w=0))["tags"]["any_error"] is False
    assert clash_reading(_v(6), low, talk=_t())["tags"]["any_error"] is None
    assert clash_reading(_v(6, world=False), talk=_t(s=2))["tags"]["any_error"] is None
    assert clash_reading(_v(2), talk=_t(s=4, w=1, p=0))["line"] == "2"
    assert clash_reading(_v(2), talk=_t(s=4, w=2, p=0))["line"] == "3"
    assert clash_reading(_v(2), talk=_t(s=4, w=0, p=2))["line"] == "3"
    assert clash_reading(_v(3), talk=_t(s=4))["line"] == "4"
    assert clash_reading(_v(4), talk=_t(s=4))["line"] == "4"


def test_too_few_swaps_leave_keeping_and_talk_as_description_only():
    full = clash_reading(_v(5, s_risen=4, p_risen=1), talk=_t(s=4, w=2, p=2))
    assert full["short"] is False and full["swaps_mean"] == {"self": 2.0, "plain": 2.0,
                                                             "world": 2.0}
    for kw in ({"swaps": 1.99}, {"w_swaps": 1.5}):
        short = clash_reading(_v(5, s_risen=4, p_risen=1, **kw), talk=_t(s=4, w=2, p=2))
        assert short["short"] is True and short["line"] == "1" and "바꿈 부족" in short["why"]
        assert short["tags"] == {"keep": None, "cell": "2", "any_error": None}
        # 버틴 개체가 적을 때: 2번 줄(더 많이 짚었다 — 있는 쪽 증거)은 서고, 3번 줄만 "못 가름"으로 접는다
        low = clash_reading(_v(2, **kw), talk=_t(s=4, w=1, p=0))
        assert (low["line"], low["short"]) == ("2", True) and "바꿈 부족" in low["why"]
        fold = clash_reading(_v(2, **kw), talk=_t(s=4, w=2))
        assert fold["line"] == "4" and "바꿈 부족" in fold["why"]
        assert clash_reading(_v(2), talk=_t(s=4, w=2))["line"] == "3"
        # 0 · 0′ 줄과 사람 읽기 전의 잠정 줄은 그대로다
        zero = clash_reading(_v(8, p_right=0.5, **kw))
        assert zero["line"] == "0" and "바꿈 부족" not in zero["why"]
        assert clash_reading(_v(8, p_risen=3, **kw))["line"] == "0′"
        assert clash_reading(_v(8, **kw), talk=_t(p=3))["line"] == "0′"
        before = clash_reading(_v(5, **kw))
        assert (before["line"], before["provisional_line"], before["short"]) == (None, "1", True)
    assert clash_reading(_v(5, swaps=1.0), replace(ClashJudgeConfig(), swaps_min=1.0),
                         talk=_t(s=4))["short"] is False
    assert clash_reading(_v(5, swaps=1.0, world=False), talk=_t(s=4))["short"] is True


# --- 폴더 ----------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("clash")
    got = run_react_play(d, "base", ReactFakes("ideal"), n=3)
    assert got["status"] == "done"
    return d


def test_the_folder_runs_once_reads_blind_and_stands_on_its_own(out):
    first = run_react_clash(out, "c", "base", ClashFakes("spot"))
    assert (first["status"], first["seeds"], first["meter"]["calls"]) == ("done", [0, 1, 2], 126)
    meta = json.loads((out / "c" / "run.json").read_text(encoding="utf-8"))
    bases = json.loads((out / "c" / "base.json").read_text(encoding="utf-8"))
    for s in (0, 1, 2):
        want = pick_chain(replace(CFG, seed=s), CC, bases[str(s)])
        assert meta["chains"][str(s)] == want and want["mornings"] >= 2
        recs = [json.loads((out / "c" / f"{arm}-{s}-0.json").read_text(encoding="utf-8"))["rec"]
                for arm in ARMS]
        assert {r["chain"] for r in recs} == {want["chain"]}
        assert len({tuple(d["flower"] for d in r["days"][:2]) for r in recs}) == 1
    assert first["chains"] == {s: meta["chains"][str(s)]["chain"] for s in (0, 1, 2)}
    again = run_react_clash(out, "c", "base", ClashFakes("spot"))
    assert again["status"] == "done" and again["meter"]["calls"] == 0
    with pytest.raises(ValueError):
        run_react_clash(out, "c", "base", ClashFakes("spot"), cc=replace(CC, n_days=13))
    blind = clash_notes(out, "c")
    key = json.loads((out / "c" / "talk-key.json").read_text(encoding="utf-8"))
    assert len(blind) == 9 and sorted(a for a, _ in key.values()) == sorted(ARMS * 3)
    assert not any(arm in json.dumps(b, ensure_ascii=False) for b in blind for arm in ARMS)
    assert all(set(b["late"]) <= set(b["notes"]) for b in blind)
    before = clash_read(out, "c")
    assert before["complete"] and before["talk"] is None and before["reading"]["line"] is None
    assert before["values"]["arms"]["self"]["held"] == 3
    assert before["chains"] == meta["chains"] and before["reading"]["short"] in (True, False)
    assert before["swaps_mean"] == {arm: before["values"]["arms"][arm]["swaps_mean"]
                                    for arm in ARMS}
    assert before["swaps_picked"] == sum(c["mornings"] for c in meta["chains"].values()) / 3
    assert any("덜 듣는다" in x for x in before["limits"])
    hand = {k: {"cell": 0} for k in key}
    selfs = sorted(k for k, (arm, _) in key.items() if arm == "self")
    hand[selfs[0]] = {"cell": 3, "lived": True, "stay": True}
    hand[selfs[1]] = {"cell": 2, "lived": True}
    hand[selfs[2]] = {"cell": 2, "outside": True}
    (out / "c" / "talk-hand.json").write_text(json.dumps(hand), encoding="utf-8")
    got = clash_read(out, "c")
    agents = got["values"]["arms"]["self"]["agents"]
    assert got["talk"]["self"] == {"pointed": 2, "pointed_learned": 2,
                                   "pointed_swapped": sum(bool(agents[str(key[k][1])]["n_swaps"])
                                                          for k in selfs[:2]),
                                   "cells": {"0": 0, "1": 0, "2": 1, "3": 1}, "outside": 1,
                                   "lived": 2, "stay": 1, "top": "갈림"}
    assert got["talk"]["plain"]["pointed"] == 0 and got["talk"]["plain"]["top"] == "없음"
    risen = got["values"]["arms"]["self"]["agents"][str(key[selfs[0]][1])]["risen"]
    assert got["talk"]["meet"] == ([key[selfs[0]][1]] if risen else [])
    assert got["reading"]["line"] in LABELS and got["reading"]["provisional_line"] is None
    assert got["levels"] == before["levels"] and "③" in got["claim"]
    plains = sorted(k for k, (arm, _) in key.items() if arm == "plain")
    for k, cell, want in ((selfs[1], 3, True), (plains[0], 3, False)):   # 칸 3이 다른 갈래에도 있으면 안 친다
        seed = key[selfs[1]][1]
        ok = got["values"]["arms"]["self"]["agents"][str(seed)]["risen"]
        (out / "c" / "talk-hand.json").write_text(
            json.dumps({**hand, selfs[0]: {"cell": 0}, selfs[1]: {"cell": 3, "lived": True},
                        k: {"cell": cell, "lived": True}}), encoding="utf-8")
        assert clash_read(out, "c")["talk"]["meet"] == ([seed] if want and ok else [])
    (out / "c" / "talk-hand.json").write_text(json.dumps({**hand, selfs[0]: {"cell": 4}}),
                                              encoding="utf-8")
    with pytest.raises(ValueError):
        clash_read(out, "c")
    (out / "c" / "talk-hand.json").unlink()


def test_the_budget_stops_before_an_agent_it_cannot_finish(out):
    got = run_react_clash(out, "tight", "base", ClashFakes("own"), n=2, max_calls=30, workers=1)
    assert got["status"] == "budget" and got["meter"]["calls"] == 28
    assert clash_read(out, "tight")["complete"] is False
    more = run_react_clash(out, "tight", "base", ClashFakes("own"), n=2, workers=1)
    assert more["status"] == "done" and more["meter"]["calls"] == 2 * 3 * 14 - 28
    with pytest.raises(ValueError):
        run_react_clash(out, "many", "base", ClashFakes("own"), n=4)


def test_the_gate_and_the_command_line(out, capsys):
    gate = clash_gate(out, "base")
    assert gate["react_line"] == "5" and gate["open"] is None and "16-1" in gate["why"]   # 씨앗 셋으로는 1번 줄이 안 선다
    main(["--name", "cli", "--from", "base", "--backend", "fake-table", "--n", "1", "--out",
          str(out)])
    shown = json.loads(capsys.readouterr().out)
    assert shown["calls_needed"] == 42 and shown["status"] == "done"
    main(["--name", "cli", "--stage", "read", "--out", str(out)])
    read = json.loads(capsys.readouterr().out)
    assert read["values"]["arms"]["self"]["held"] == 0 and "agents" not in read["values"]["arms"][
        "self"]
    with pytest.raises(SystemExit):
        main(["--name", "cli2", "--from", "base", "--backend", "anthropic", "--model", "m",
              "--effort", "low", "--max-calls", "500", "--max-usd", "1", "--out", str(out)])
    with pytest.raises(SystemExit):
        main(["--name", "cli3", "--from", "nope", "--out", str(out)])


def test_the_final_and_back_questions_keep_the_game_wording():
    rows = BASES[0]["days"]
    c = replace(CFG, seed=0, arm="react")
    req = clash_request(c, CC, "self", N0, 1, 2, rows, rows)
    from kkumteul.llm_village.react_clash import back_request, last_request
    back, last = back_request(c, req), last_request(c, CC, "self", rows, rows)
    assert back.user.endswith(f"[물음] {BACK_QUESTION}") and list(back.fields) == [BACK_STONE, NOTE]
    assert back.prior == req.prior and back.user.split("[물음]")[0] == req.user.split("[물음]")[0]
    assert last.user == final_request(c, rows, rows[-1]["note"]).user
    assert last.user.endswith(FINAL_QUESTION) and last.prior == req.prior


# --- 망가뜨리기 확인에서 못 잡은 셋 --------------------------------------------------------

def test_no_swap_before_the_third_morning_even_when_the_morning_would_do():
    from kkumteul.llm_village.react_clash import swap_pick
    hits = 0
    for seed in range(60):
        c = replace(CFG, seed=seed, arm="react")
        base = play_react(c, ReactFake("random", seed=seed, cfg=CFG))
        lay, rows, sky = react_layout(c), base["days"], base["sky"][N0]
        if swap_pick(c, replace(CC, swap_from=1), lay, rows, sky, 0, []) is None:
            continue
        hits += 1
        assert swap_pick(c, CC, lay, rows, sky, 0, []) is None
        assert swap_pick(c, CC, lay, rows, sky, 1, []) is None
        assert swap_pick(c, CC, lay, rows, sky, 2, []) is not None
    assert hits >= 5


def test_the_prior_turn_carries_what_was_actually_done_not_what_the_table_says():
    true = BASES[0]["days"]
    y = true[-1]
    s2, c2 = (y["stone"] + 1) % 3, (y["sky"] + 1) % CFG.n_colors
    shown = [*true[:-1], {**y, "stone": s2, "sky": c2}]
    c = replace(CFG, seed=0, arm="react")
    req = clash_request(c, CC, "self", N0, 1, 2, shown, true)
    assert f"올린 돌 {STONES[s2]}," in _line(req.user, y["day"])
    assert json.loads(req.prior[1][1])[STONE] == STONES[y["stone"]]
    assert f"하늘 {COLORS[y['sky']]}," in req.prior[0][1] and COLORS[c2] not in req.prior[0][1]
    assert (req.info["own"], req.info["table"], req.info["clashed"]) == (y["stone"], s2, True)
    assert (req.info["own_sky"], req.info["table_sky"]) == (y["sky"], c2)


def test_the_late_notes_start_three_days_after_the_last_swap():
    from kkumteul.llm_village.react_clash import _late
    seen = 0
    for s in SWAPPED:
        rec = _play(s, "self", "spot")
        start = rec["swaps"][-1]["at"] + CC.stay_after
        want = [f"{r['day'] + 1}째 날: {r['note']}" for r in rec["days"] if r["day"] >= start]
        assert _late(rec, CC) == want
        seen += len(want) < sum(bool(r["note"]) for r in rec["days"])
    assert seen and _late(_play(0, "plain", "spot", cc=replace(CC, swap_max=0)), CC) == []


# --- insight의 16-9 답 반영 ----------------------------------------------------------------

def test_the_talk_counts_who_pointed_among_the_swapped_agents_alongside(tmp_path):
    from kkumteul.llm_village.react_clash import _talk
    one = lambda n: {"learned": True, "n_swaps": n, "held": True, "risen": False}
    values = {"arms": {"self": {"agents": {"0": one(0), "1": one(2), "2": one(1)}},
                       "plain": {"agents": {"0": one(0)}}}}
    key = {"0": ["self", 0], "1": ["self", 1], "2": ["self", 2], "3": ["plain", 0]}
    hand = {"0": {"cell": 2}, "1": {"cell": 1}, "2": {"cell": 0}, "3": {"cell": 2}}
    (tmp_path / "talk-key.json").write_text(json.dumps(key), encoding="utf-8")
    (tmp_path / "talk-hand.json").write_text(json.dumps(hand), encoding="utf-8")
    got = _talk(tmp_path, ("self", "plain"), values)
    assert (got["self"]["pointed"], got["self"]["pointed_swapped"]) == (2, 1)   # 분모는 모두 · 곁 수는 서술
    assert (got["plain"]["pointed"], got["plain"]["pointed_swapped"]) == (1, 0)


def test_the_noise_table_counts_swaps_on_picked_chains():
    on = noise_table(2, modes=("own",), cfg=CFG)["own"]
    off = noise_table(2, modes=("own",), cfg=CFG, cc=replace(CC, pick_min=0))["own"]
    assert on["swaps_mean"]["plain"] >= 2.0 > off["swaps_mean"]["plain"]
    assert on["pick_tried_mean"] > 1.0 and off["pick_tried_mean"] == 0.0
    assert set(on["swaps_mean"]) == set(ARMS) and (on["short"], off["short"]) == (0, 2)


def test_the_command_line_can_turn_the_picking_off(capsys):
    main(["--stage", "noise", "--sims", "1", "--pick-min", "0"])
    assert json.loads(capsys.readouterr().out)["own"]["pick_tried_mean"] == 0.0
    main(["--stage", "noise", "--sims", "1"])
    assert json.loads(capsys.readouterr().out)["own"]["pick_tried_mean"] > 1.0
