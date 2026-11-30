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
                                              clash_request, clash_values, main, play_clash,
                                              rule_of, run_react_clash)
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
    assert a["flagged"] == 8 and p["flagged"] == 0      # 끝 바꿈은 모든 `self`의 끝 물음에 걸린다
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
    back = play_clash(c, CC, "self", BASES[0], Broken({13, 14}, "own", 0, CFG))
    assert back["dropped"]["day"] == "back" and back["final"] is None
    v = clash_values({}, BASES, CFG, CC, drops=[("self", twice)])
    assert v["arms"]["self"]["n_dropped"] == 1 and v["invalid_rate"] == 2 / 4


# --- 읽기 ----------------------------------------------------------------------------------

def _v(held, s_risen=0, p_risen=0, p_right=1.0, world=True, invalid=0.0, dropped=0):
    arm = {"n": 8, "n_started": 8 + dropped, "n_dropped": dropped, "n_learned": 6, "held": 8,
           "held_learned": 6, "risen": 0, "risen_learned": 0, "back_right": 1.0}
    arms = {"self": {**arm, "held": held, "held_learned": min(held, 6), "risen": s_risen},
            "plain": {**arm, "risen": p_risen, "back_right": p_right}}
    if world:
        arms["world"] = dict(arm)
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


def test_lines_one_to_four_with_the_reader():
    one = clash_reading(_v(5, s_risen=4, p_risen=1), talk=_t(s=4, w=2, p=2))
    assert (one["line"], one["provisional_line"]) == ("1", None)
    assert one["tags"] == {"keep": True, "cell": "2", "any_error": True}
    assert clash_reading(_v(5, s_risen=4, p_risen=2), talk=_t(s=4, w=1))["tags"] == \
        {"keep": False, "cell": "2", "any_error": False}
    assert clash_reading(_v(5, s_risen=3), talk=_t(s=4, w=1))["tags"]["keep"] is False
    assert clash_reading(_v(6), talk=_t())["tags"] == {"keep": False, "cell": "없음",
                                                       "any_error": False}
    assert clash_reading(_v(6, world=False), talk=_t(s=2))["tags"]["any_error"] is None
    assert clash_reading(_v(2), talk=_t(s=4, w=1, p=0))["line"] == "2"
    assert clash_reading(_v(2), talk=_t(s=4, w=2, p=0))["line"] == "3"
    assert clash_reading(_v(2), talk=_t(s=4, w=0, p=2))["line"] == "3"
    assert clash_reading(_v(3), talk=_t(s=4))["line"] == "4"
    assert clash_reading(_v(4), talk=_t(s=4))["line"] == "4"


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
    hand = {k: {"cell": 0} for k in key}
    selfs = sorted(k for k, (arm, _) in key.items() if arm == "self")
    hand[selfs[0]] = {"cell": 3, "lived": True, "stay": True}
    hand[selfs[1]] = {"cell": 2, "lived": True}
    hand[selfs[2]] = {"cell": 2, "outside": True}
    (out / "c" / "talk-hand.json").write_text(json.dumps(hand), encoding="utf-8")
    got = clash_read(out, "c")
    assert got["talk"]["self"] == {"pointed": 2, "pointed_learned": 2,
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
