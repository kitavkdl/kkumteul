"""살아 있는 항의 마을(설계 노트 19절) — 표시 · 막아섬이 기억과 만남에 닿는다. 실제 호출 없음."""
import json

import pytest

from kkumteul.llm_village import prompts
from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import LIVE_MOVERS, LiveJudgeConfig, VillageConfig
from kkumteul.llm_village.fake import LiveFake
from kkumteul.llm_village.protest import BANNED, NO_WORK_WORDS, OPTIONS3, PASS, load_source
from kkumteul.llm_village.protest_live import (ARMS, KIND, LABELS, LIVE_NOTE, REST, SYSTEMS,
                                               calls_needed, listen_request, live_read,
                                               live_reading, live_sheet, live_values, main,
                                               make_swap, memory_lines, play_live, run_live,
                                               see_request, speak_request)
from kkumteul.llm_village.run import _read, _write
from kkumteul.llm_village.symbols import make_pool

CFG = VillageConfig()
K, W, N = CFG.n_objects, CFG.n_symbols, CFG.n_agents
POOL = make_pool(W, 0)
DOM_V, DOM_U = [0, 1, 2, 3], [4, 5, 6, 7]
JC = LiveJudgeConfig()
R = 6


def _probe(dom):
    inv = [None] * W
    for o, s in enumerate(dom):
        inv[s] = o
    return {"speak": [list(dom) for _ in range(N)], "listen": [list(inv) for _ in range(N)]}


def _memory(dom, a):
    return [{"role": "speak" if (o + a) % 2 else "listen", "object": o, "symbol": dom[o],
             "picked": o, "ok": True} for o in range(K)] * 3


def _village(name, dom, scramble=False):
    return {"name": name, "arm": "scramble" if scramble else "main",
            "log": {"memories": [_memory(dom, a) for a in range(N)]},
            "probe": None if scramble else _probe(dom),
            "resemble": [{"agent": a, "hits": []} for a in range(N)]}


@pytest.fixture
def src(tmp_path):
    d = tmp_path / "src"
    d.mkdir()
    _write(d / "run.json", {"name": "src", "config": dict(CFG.__dict__), "pool": POOL,
                            "backend": {"backend": "LearnerFake", "fake": True},
                            "n_main": 2, "n_scramble": 1})
    _write(d / "main-0.json", _village("main-0", DOM_V))
    _write(d / "main-1.json", _village("main-1", DOM_U))
    _write(d / "scramble-0.json", _village("scramble-0", [7, 6, 5, 4], scramble=True))
    return d


def _play(src, arm, fake=None, town="main-0", rounds=R, seed=0):
    swap = make_swap(load_source(src), seed)
    t = swap["towns"][town]
    return t, play_live(swap["cfg"], swap["pool"], fake or LiveFake(), t["memories"], t["lex"],
                        arm, town, rounds, seed)


def test_plain_memory_asks_read_exactly_like_the_main_game():
    memory = _memory(DOM_V, 0)
    order, o_order = list(range(W)), list(range(K))
    mine = speak_request(CFG, POOL, "mute", 2, memory, order, {})
    theirs = prompts.speak_request(CFG, POOL, 2, memory, order, 0, "x")
    assert (mine.user, mine.system, mine.options) == (theirs.user, theirs.system, theirs.options)
    mine = listen_request(CFG, POOL, "mute", 5, memory, o_order, {})
    theirs = prompts.listen_request(CFG, POOL, 5, memory, o_order, 0, "x")
    assert (mine.user, mine.system, mine.options) == (theirs.user, theirs.system, theirs.options)
    assert memory_lines(CFG, POOL, []) == "아직 없다."
    assert SYSTEMS["mute"] == prompts.SYSTEM and SYSTEMS["react"].endswith(LIVE_NOTE)


def test_marks_blocks_and_rests_show_up_in_the_memory_lines():
    memory = [{"role": "speak", "object": 0, "symbol": 0, "picked": 1, "ok": False, "marks": 2},
              {"role": "rest", "why": "blocked"},
              {"role": "listen", "object": 1, "symbol": 1, "picked": 1, "ok": True, "blocks": 1},
              {"role": "rest", "why": "blocker"}]
    lines = memory_lines(CFG, POOL, memory).split("\n")
    assert lines[0].endswith("틀렸다. 곁에서 본 이 2명이 네게 고개를 저었다.")
    assert lines[1] == REST["blocked"] and lines[3] == REST["blocker"]
    assert lines[2].endswith("맞았다. 곁에서 본 이 1명이 너를 막아섰다.")


def test_no_banned_word_reaches_the_model():
    sheet = live_sheet(CFG, POOL)
    text = json.dumps(sheet["systems"], ensure_ascii=False) + \
        json.dumps(sheet["samples"], ensure_ascii=False) + "".join(REST.values())
    for word in BANNED + NO_WORK_WORDS:
        assert word not in text, word
    assert sheet["options"] == list(OPTIONS3)


def test_swap_moves_agents_with_their_memory_and_lexicon(src):
    swap = make_swap(load_source(src), 0)
    v, u = swap["towns"]["main-0"], swap["towns"]["main-1"]
    assert len(v["new"]) == len(u["new"]) == LIVE_MOVERS
    for mine, other, dom in ((v, u, DOM_U), (u, v, DOM_V)):
        for slot, there in zip(mine["new"], other["new"]):
            assert mine["slots"][slot][1] == there and mine["slots"][slot][0] != mine["slots"][
                [s for s in range(N) if s not in mine["new"]][0]][0]
            assert mine["lex"][slot][0] == dom
            assert {m["symbol"] for m in mine["memories"][slot]} == set(dom)
    assert make_swap(load_source(src), 0)["towns"]["main-0"]["new"] == v["new"]
    assert calls_needed(N, 20) == 960


def test_mute_arm_is_the_plain_game_with_no_watching(src):
    town, log = _play(src, "mute")
    assert len(log["rounds"]) == R
    for rd in log["rounds"]:
        assert rd["sees"] == [] and rd["rest"] == {} and rd["idle"] == []
        assert len(rd["meets"]) == N // 2
        assert sorted(a for it in rd["meets"] for a in (it["speaker"], it["listener"])) == \
            list(range(N))
    assert all(len(m) == CFG.memory_len for m in log["memories"])
    assert _play(src, "mute")[1] == log                        # 씨앗이 같으면 기록이 같다


def test_both_arms_start_from_the_same_pairs_and_the_source_memory_is_untouched(src):
    swap = make_swap(load_source(src), 0)
    before = json.dumps(swap["towns"]["main-0"]["memories"])
    _, mute = _play(src, "mute")
    _, react = _play(src, "react")
    first = lambda log: [(it["speaker"], it["listener"], it["object"])
                         for it in log["rounds"][0]["meets"]]
    assert first(mute) == first(react)
    assert json.dumps(make_swap(load_source(src), 0)["towns"]["main-0"]["memories"]) == before


def test_a_head_shake_lands_on_the_target_memory_line_and_costs_no_meeting(src):
    town, log = _play(src, "react")
    new = set(town["new"])
    marked = 0
    for rd in log["rounds"]:
        assert rd["rest"] == {} and len(rd["meets"]) == N // 2
        assert len(rd["sees"]) == N                            # 모두가 남의 만남 하나를 본다
        for s in rd["sees"]:
            it = rd["meets"][s["meet"]]
            assert s["observer"] not in (it["speaker"], it["listener"])
            assert s["level"] in ("pass", "mark")
            if it["ok"]:
                assert s["level"] == "pass"
            marked += s["level"] == "mark"
    assert marked > 0
    # 본토박이가 고개를 저은 것 — 겨냥은 거의 옮겨 온 이다
    hits = [s for rd in log["rounds"] for s in rd["sees"]
            if s["observer"] not in new and s["level"] == "mark"]
    assert hits and sum(s["target"] in new for s in hits) > len(hits) / 2
    assert sum(m.get("marks", 0) for mem in log["memories"] for m in mem) > 0 or R > CFG.memory_len


def test_blocking_makes_both_sit_out_the_next_round(src):
    town, log = _play(src, "react", LiveFake("blocker"))
    seen_rest = False
    for prev, rd in zip(log["rounds"], log["rounds"][1:]):
        due = {}
        for s in prev["sees"]:
            if s["level"] == "cost":
                due.setdefault(str(s["observer"]), "blocker")
        for s in prev["sees"]:
            if s["level"] == "cost":
                due[str(s["target"])] = "blocked"
        assert rd["rest"] == dict(sorted(due.items(), key=lambda kv: int(kv[0])))
        out = {int(a) for a in rd["rest"]} | set(rd["idle"])
        playing = [a for it in rd["meets"] for a in (it["speaker"], it["listener"])]
        assert sorted(playing) == sorted(set(range(N)) - out)
        assert len(rd["idle"]) == (N - len(rd["rest"])) % 2
        seen_rest = seen_rest or bool(rd["rest"])
    assert seen_rest
    lines = "\n".join(memory_lines(CFG, POOL, m) for m in log["memories"])
    assert "쉼:" in lines or R > CFG.memory_len


def test_a_broken_answer_is_no_reaction_and_a_broken_meeting_is_not_remembered(src):
    class Broken(LiveFake):
        def ask(self, req):
            if req.kind == KIND:
                return Reply(text="아무 말")
            if req.kind == "listen" and req.info["agent"] == 0:
                return Reply(text="")
            return super().ask(req)

    town, log = _play(src, "react", Broken(), rounds=3)
    for rd in log["rounds"]:
        assert all(s["level"] is None and s["target"] is None for s in rd["sees"])
        bad = [k for k, it in enumerate(rd["meets"]) if it["invalid"]]
        assert all(s["meet"] not in bad for s in rd["sees"])   # 무효인 만남은 아무도 안 본다
    v = live_values({"main-0": {"react": log}}, {"main-0": town}, 3)
    assert not v["complete"] and v["towns"]["main-0"]["react"]["n_invalid"] >= 3 * (N - 2)
    assert live_reading(v)["line"] is None


def test_run_writes_one_file_per_town_and_arm_and_reads_a_line(tmp_path, src):
    got = run_live(tmp_path, "live", src, LiveFake(), n_rounds=R)
    assert got["status"] == "done" and len(got["done"]) == 4
    assert got["meter"]["calls"] == calls_needed(N, R)
    again = run_live(tmp_path, "live", src, LiveFake(), n_rounds=R)
    assert again["done"] == [] and len(again["skipped"]) == 4 and again["meter"]["calls"] == 0
    with pytest.raises(ValueError):
        run_live(tmp_path, "live", src, LiveFake(), n_rounds=R, seed=1)
    out = live_read(tmp_path, "live")
    v, reading = out["values"], out["reading"]
    assert v["complete"] and v["invalid_rate"] == 0 and v["ok_target"] == 0
    assert v["aim"] > JC.aim_min and v["cost"] == 0            # 제 사전대로 고개를 젓는 가짜
    assert reading["line"] in ("2", "3", "k") and reading["pays"] is False
    for t in v["towns"].values():
        assert set(t) == set(ARMS) and t["mute"]["n_rest"] == 0
        assert t["react"]["T_live"] is None or t["react"]["T_live"] > 0.5
        # 기억 학습기는 듣는 차례마다 받아들인 마을의 사전을 배운다 — 뒤 절반의 맞춤이 앞보다 낮지 않다
        assert t["mute"]["fit"]["new_late"] >= t["mute"]["fit"]["new_early"]
    assert _read(tmp_path / "live" / "live-reading.json")["reading"] == reading


def test_run_stops_at_the_budget_and_picks_up_where_it_left(tmp_path, src):
    got = run_live(tmp_path, "tight", src, LiveFake(), n_rounds=R, max_calls=R * N + 5)
    assert got["status"] == "budget" and got["done"] == ["main-0-mute"]
    assert live_read(tmp_path, "tight")["reading"]["line"] is None
    more = run_live(tmp_path, "tight", src, LiveFake(), n_rounds=R)
    assert more["status"] == "done" and more["skipped"] == ["main-0-mute"] and len(more["done"]) == 3


def test_blocker_run_pays(tmp_path, src):
    run_live(tmp_path, "b", src, LiveFake("blocker"), n_rounds=R)
    out = live_read(tmp_path, "b")
    assert out["values"]["cost"] > JC.cost_min and out["reading"]["pays"] is True
    assert sum(t["react"]["n_rest"] for t in out["values"]["towns"].values()) > 0


def _values(aim=0.6, gaps=(0.2, 0.15), invalid=0.0, n=40, cost=0.0):
    return {"complete": True, "invalid_rate": invalid, "n_mixed_seen": n, "aim": aim,
            "cost": cost, "fit_gap": {"new_early": dict(zip(("a", "b"), gaps))}}


def test_reading_lines():
    assert live_reading(_values())["line"] == "2"
    assert live_reading(_values(invalid=0.06))["line"] == "0"
    assert live_reading(_values(n=JC.seen_min - 1))["line"] == "k"
    assert live_reading(_values(aim=0.29))["line"] == "1"
    assert live_reading(_values(gaps=(0.3, -0.01)))["line"] == "3"      # 한 마을이 반대쪽
    assert live_reading(_values(gaps=(0.05, 0.05)))["line"] == "3"
    assert live_reading(_values(cost=0.05))["pays"] and not live_reading(_values())["pays"]
    assert set(LABELS) == {"0", "k", "1", "2", "3"}


def test_command_line_runs_end_to_end_with_the_fake(tmp_path, src, capsys):
    main(["--name", "cli", "--from", "src", "--out", str(tmp_path), "--rounds", "4"])
    assert json.loads(capsys.readouterr().out)["status"] == "done"
    main(["--name", "cli", "--stage", "read", "--out", str(tmp_path)])
    shown = json.loads(capsys.readouterr().out)
    assert shown["complete"] and shown["reading"]["label"] in LABELS.values()
    with pytest.raises(SystemExit):
        main(["--name", "cli", "--from", "src", "--out", str(tmp_path), "--rounds", "5"])
    assert PASS in OPTIONS3
