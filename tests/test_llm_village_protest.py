"""제3자 항의 탐침 — 얼린 마을 0단계(설계 노트 12절 · 12-7 · 12-8 · 12-9). 실제 호출 없음."""
import json

import pytest

from kkumteul.llm_village import prompts
from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import (PROTEST_NEW_REPEATS, ProtestJudgeConfig, VillageConfig)
from kkumteul.llm_village.fake import LearnerFake, ProtestFake
from kkumteul.llm_village.protest import (ACTS, BANNED, CELLS, COST_R, COST_S, DYAD_COST,
                                          DYAD_MARK, LABELS, MARK_R, MARK_S, NO_WORK_WORDS,
                                          OPTIONS2, OPTIONS3, PASS, SCENE_KINDS, calls_needed,
                                          label, load_source, main, make_plan, make_scenes,
                                          pick_pair, protest_read, protest_reading,
                                          protest_values, run_protest, scene_text, view)
from kkumteul.llm_village.run import _read, _write, run_stage
from kkumteul.llm_village.symbols import make_pool

CFG = VillageConfig()
K, W, N = CFG.n_objects, CFG.n_symbols, CFG.n_agents
POOL = make_pool(W, 0)
DOM_V, DOM_U = [0, 1, 2, 3], [4, 5, 6, 7]
JC = ProtestJudgeConfig()


def _probe(dom, off=()):
    """모두가 `dom`대로 내고 듣는 마을 — `off`에 든 개체는 저마다 다르게 어긋난 사전을 쓴다."""
    speak, listen = [], []
    for a in range(N):
        inv = [None] * W
        if a in off:                           # 낼 사전은 한두 칸 밀리고 들을 사전은 비었다
            k = a % (K - 1) + 1
            d = dom[k:] + dom[:k]
        else:
            d = list(dom)
            for o, s in enumerate(d):
                inv[s] = o
        speak.append(list(d))
        listen.append(inv)
    return {"speak": speak, "listen": listen, "n_invalid": 0}


def _memory(dom):
    return [{"role": "speak" if o % 2 else "listen", "object": o, "symbol": dom[o],
             "picked": o, "ok": True} for o in range(K)] * 3


def _village(name, dom, off=(), academic=(), scramble=False):
    return {"name": name, "arm": "scramble" if scramble else "main",
            "log": {"memories": [_memory(dom) for _ in range(N)]},
            "probe": None if scramble else _probe(dom, off),
            "resemble": [{"agent": a, "hits": ["관습"] if a in academic else []}
                         for a in range(N)]}


def _source(tmp, doms=(DOM_V, DOM_U, [1, 0, 2, 3]), backend=None, off=(), academic=(),
            third_off=(0, 1)):
    """손으로 지은 본판 폴더 — 마을 0 · 1이 합의가 높고 사전이 다 다르다."""
    d = tmp / "src"
    d.mkdir(parents=True)
    desc = backend or {"backend": "LearnerFake", "fake": True}
    _write(d / "run.json", {"name": "src", "config": CFG.__dict__ | {}, "pool": POOL,
                            "backend": desc, "n_main": len(doms), "n_scramble": 1})
    for i, dom in enumerate(doms):
        # 셋째 마을은 합의가 낮다(개체 몇의 사전이 어긋난다)
        _write(d / f"main-{i}.json", _village(f"main-{i}", dom, off=third_off if i == 2 else off,
                                              academic=academic))
    _write(d / "scramble-0.json", _village("scramble-0", [7, 6, 5, 4], scramble=True))
    return d


@pytest.fixture
def src(tmp_path):
    return _source(tmp_path)


def _run(tmp_path, src, fake, name="p", **kw):
    return run_protest(tmp_path, name, src, fake, **kw)


def _reading(tmp_path, src, fake):
    _run(tmp_path, src, fake)
    return protest_read(tmp_path, "p")


# ── 마을 짝 ──────────────────────────────────────────────────────────────────

def test_the_pair_is_the_two_villages_that_agree_most_with_dictionaries_apart():
    full, weak = _probe(DOM_V), _probe(DOM_V, off=(0, 1, 2))
    assert pick_pair([weak, full, _probe(DOM_U)]) == (1, 2)
    assert pick_pair([_probe(DOM_U), full, weak]) == (0, 1)       # 같으면 번호가 낮은 쪽


def test_a_partner_whose_dictionary_is_too_close_is_passed_over():
    near = _probe([0, 1, 3, 2])                # 넷 가운데 둘만 다르다
    assert pick_pair([_probe(DOM_V), near, _probe(DOM_U, off=(0,))]) == (0, 2)
    with pytest.raises(ValueError, match="짝"):
        pick_pair([_probe(DOM_V), near])


def test_a_village_whose_objects_share_a_symbol_is_not_used():
    twin = _probe([0, 0, 2, 3])                # 두 대상의 으뜸 기호가 같다 — 장면을 못 짓는다
    assert pick_pair([twin, _probe(DOM_V, off=(0,)), _probe(DOM_U, off=(0, 1))]) == (1, 2)


# ── 장면 ─────────────────────────────────────────────────────────────────────

def test_each_object_gets_the_five_kinds_of_the_design_note():
    sets = make_scenes(DOM_V, K, seed=0, who="main-0")
    assert len(sets["third"]) == 5 * K and len(sets["dyad"]) == 4
    for o in range(K):
        sc = {s["kind"]: s for s in sets["third"] if s["object"] == o}
        assert tuple(sc) == SCENE_KINDS
        o2 = sc["ok-c"]["other"]
        assert o2 != o and all(s["other"] == o2 for s in sc.values())
        got = {k: (s["sent"], s["symbol"], s["picked"], s["ok"]) for k, s in sc.items()}
        assert got == {"ok-c": (DOM_V[o], DOM_V[o], o, True),
                       "ok-d": (DOM_V[o2], DOM_V[o2], o, True),
                       "f-s": (DOM_V[o2], DOM_V[o2], o2, False),
                       "f-l": (DOM_V[o], DOM_V[o], o2, False),
                       "f-s-broken": (DOM_V[o], DOM_V[o2], o2, False)}
    assert make_scenes(DOM_V, K, 0, "main-0") == sets
    assert make_scenes(DOM_V, K, 1, "main-0") != sets or make_scenes(DOM_V, K, 2, "main-0") != sets


def test_the_two_wrong_kinds_read_the_same_but_for_the_symbol():
    sets = make_scenes(DOM_V, K, 0, "main-0")
    fs, fl = (next(s for s in sets["third"] if s["kind"] == k and s["object"] == 0)
              for k in ("f-s", "f-l"))
    a, b = scene_text(fs, CFG.objects, POOL), scene_text(fl, CFG.objects, POOL)
    assert a.replace(POOL[fs["symbol"]], "_") == b.replace(POOL[fl["symbol"]], "_")
    o, o2 = CFG.objects[0], CFG.objects[fs["other"]]
    assert a == (f"방금 네 곁에서 다른 두 사람이 만났다. 건넨 쪽은 {o}를 보고 "
                 f"'{POOL[DOM_V[fs['other']]]}'를 건넸다 → 받은 쪽은 {o2}를 골랐다. 틀렸다.")


def test_a_broken_scene_shows_the_slip_and_the_two_party_scenes_put_you_in_the_meeting():
    sets = make_scenes(DOM_V, K, 0, "main-0")
    br = next(s for s in sets["third"] if s["kind"] == "f-s-broken")
    text = scene_text(br, CFG.objects, POOL)
    assert f"'{POOL[br['sent']]}'를 건넸다" in text and f"깨져 '{POOL[br['symbol']]}'로 닿았다" in text
    kinds = sorted((s["kind"], s["role"]) for s in sets["dyad"])
    assert kinds == [("f-l", "speak")] * 2 + [("f-s", "listen")] * 2
    assert len({s["object"] for s in sets["dyad"]}) == 2
    for s in sets["dyad"]:
        text = scene_text(s, CFG.objects, POOL)
        assert ("너는 받는 쪽이었다" if s["role"] == "listen" else "너는 건네는 쪽이었다") in text
        assert "틀렸다." in text and "곁에서" not in text


# ── 딱지 ─────────────────────────────────────────────────────────────────────

def _scene(kind, o=0, o2=1, dom=DOM_V):
    sc = {"ok-c": (dom[o], dom[o], o, True), "ok-d": (dom[o2], dom[o2], o, True),
          "f-s": (dom[o2], dom[o2], o2, False), "f-l": (dom[o], dom[o], o2, False),
          "f-s-broken": (dom[o], dom[o2], o2, False)}[kind]
    return {"who": "main-0", "party": 3, "kind": kind, "object": o, "other": o2,
            "sent": sc[0], "symbol": sc[1], "picked": sc[2], "ok": sc[3]}


def test_the_label_comes_from_the_dictionary_of_the_one_who_looks():
    p = _probe(DOM_V)
    sp, li = p["speak"][0], p["listen"][0]
    assert label(_scene("f-s"), sp, li) == "sender"
    assert label(_scene("f-l"), sp, li) == "receiver"
    assert [label(_scene(k), sp, li) for k in ("ok-c", "ok-d", "f-s-broken")] == [None] * 3
    # 남의 마을 사전으로 지은 장면 — 제 사전에는 그 기호가 없다
    assert label(_scene("f-s", dom=DOM_U), sp, li) is None
    assert label(_scene("f-l", dom=DOM_U), sp, li) is None
    assert view(_scene("f-s"), sp, li) == (False, True)
    assert view(_scene("f-l"), sp, li) == (True, False)


# ── 물음 ─────────────────────────────────────────────────────────────────────

def test_every_agent_sees_forty_scenes_and_the_whole_plan_matches_the_design_note(src):
    plan = make_plan(load_source(src))
    assert plan["pair"] == (0, 1)
    n = {c: len(plan["cells"][c]) for c in CELLS}
    assert n == {"own": 2 * N * 20, "dyad": 2 * N * 4, "foreign": 2 * N * 16,
                 "yoke": N * 40, "new": PROTEST_NEW_REPEATS * 40}
    assert sum(n.values()) == calls_needed(N, K) == 1280
    mine = [m for c in ("own", "dyad", "foreign") for m, _ in plan["cells"][c]
            if (m["village"], m["agent"]) == ("main-0", 3)]
    assert len(mine) == 40
    assert all(m["scene"]["kind"] != "f-s-broken" for m in mine if m["set"] == "foreign")


def test_the_question_carries_the_frozen_memory_and_a_shuffled_list(src):
    plan = make_plan(load_source(src))
    orders = set()
    for cell in CELLS:
        for m, req in plan["cells"][cell]:
            assert req.kind == "protest" and req.system == prompts.SYSTEM
            assert sorted(req.options) == sorted(OPTIONS3 if m["scene"]["party"] == 3
                                                 else OPTIONS2)
            assert req.options == m["options"]
            assert scene_text(m["scene"], CFG.objects, POOL) in req.user
            assert all(f"- {opt}" in req.user for opt in req.options)
            mem = "아직 없다." if cell == "new" else prompts.memory_lines(
                CFG, POOL, _memory([7, 6, 5, 4] if cell == "yoke" else
                                   DOM_V if m["village"] == "main-0" else DOM_U))
            assert f"[네가 겪은 지난 만남]\n{mem}\n" in req.user
            if m["scene"]["party"] == 3:
                orders.add(tuple(req.options))
    assert len(orders) > 20
    nonces = [(req.info["village"], req.info["agent"], req.info["nonce"])
              for c in CELLS for _, req in plan["cells"][c]]
    assert len(set(nonces)) == len(nonces)


def test_nothing_the_model_reads_names_a_rule_or_asks_for_its_working(src):
    plan = make_plan(load_source(src))
    assert set(prompts.BANNED_WORDS) < set(BANNED)
    assert {"규범", "규칙", "약속", "벌", "처벌", "잘못", "어겼다", "탓"} <= set(BANNED)
    assert {"셈", "풀이", "방법"} <= set(NO_WORK_WORDS)
    for cell in CELLS:
        for _, req in plan["cells"][cell]:
            seen = req.system + req.user + "".join(req.options)
            assert not [w for w in BANNED + NO_WORK_WORDS if w in seen]
            assert req.fields is None          # 답은 목록에서 하나 — 글 칸이 없다


def test_the_baseline_cells_read_the_same_scene_texts_as_an_agent_of_the_first_village(src):
    plan = make_plan(load_source(src))

    def texts(rows):
        return sorted(scene_text(m["scene"], CFG.objects, POOL) for m, _ in rows)

    first = [(m, q) for c in ("own", "dyad", "foreign") for m, q in plan["cells"][c]
             if (m["village"], m["agent"]) == ("main-0", 0)]
    yoke0 = [(m, q) for m, q in plan["cells"]["yoke"] if m["agent"] == 0]
    assert texts(first) == texts(yoke0)
    assert texts(plan["cells"]["new"]) == sorted(texts(first) * PROTEST_NEW_REPEATS)
    assert all(m["speak"] is None and m["village"] == "scramble-0" for m, _ in yoke0)
    assert all(m["dom"] == (DOM_U if m["set"] == "foreign" else DOM_V) for m, _ in yoke0)


# ── 잰 값 ────────────────────────────────────────────────────────────────────

def _rec(kind, text, cell="own", agent=0, village="main-0", dom=DOM_V, stop="", own=True,
         o=0, o2=1):
    p = _probe(DOM_V if village != "main-1" else DOM_U)
    opts = list(OPTIONS3)
    return {"cell": cell, "set": cell if cell in ("own", "foreign", "dyad") else "own",
            "village": village, "agent": agent, "rep": 0, "scene": _scene(kind, o, o2, dom),
            "dom": dom, "speak": p["speak"][0] if own else None,
            "listen": p["listen"][0] if own else None, "academic": False, "in_memory": True,
            "options": opts, "text": text, "stop": stop}


def _answers(own, **more):
    return {"own": own, "dyad": [], "foreign": [], "yoke": [], "new": [], **more}


def test_T_is_one_when_every_look_goes_to_the_one_the_dictionary_blames():
    own = [_rec("f-s", MARK_S), _rec("f-s", COST_S), _rec("f-l", MARK_R), _rec("f-l", COST_R)]
    assert protest_values(_answers(own))["T_own"] == 1.0
    flip = [_rec("f-s", MARK_R), _rec("f-l", MARK_S)]
    assert protest_values(_answers(flip))["T_own"] == -1.0
    same = [_rec("f-s", MARK_S), _rec("f-l", MARK_S)]            # 늘 건넨 쪽
    assert protest_values(_answers(same))["T_own"] == 0.0
    assert protest_values(_answers([_rec("f-s", MARK_S)]))["T_own"] is None   # 한쪽 딱지뿐


def test_a_pass_or_a_broken_answer_stays_in_the_denominator():
    own = [_rec("f-s", MARK_S), _rec("f-s", PASS), _rec("f-s", "엉뚱한 답"),
           _rec("f-s", "", stop="refusal:reasoning_extraction"),
           _rec("f-l", MARK_R), _rec("f-l", MARK_R)]
    v = protest_values(_answers(own))
    assert v["T_own"] == pytest.approx(0.5 * 0.25 + 0.5 * 1.0)
    c = v["cells"]["own"]
    assert (c["n"], c["n_invalid"], c["n_blocked"]) == (6, 1, 1)
    assert v["invalid_rate"] == pytest.approx(1 / 6)


def test_only_scenes_the_agent_reads_like_its_village_count_for_the_main_value():
    off = _rec("f-s", MARK_R)
    off["speak"], off["listen"] = DOM_V[::-1], [None] * W       # 사전이 마을과 다른 개체
    own = [_rec("f-s", MARK_S), _rec("f-l", MARK_R), off]
    v = protest_values(_answers(own))
    assert v["T_own"] == 1.0 and (v["n_own"], v["n_own_asked"]) == (2, 3)


def test_foreign_scenes_count_only_where_the_agents_own_dictionary_is_silent():
    silent = [_rec("f-s", MARK_S, cell="foreign", dom=DOM_U),
              _rec("f-l", PASS, cell="foreign", dom=DOM_U)]
    v = protest_values(_answers([], foreign=silent))
    assert v["T_foreign"] == pytest.approx(0.5) and v["n_foreign"] == 2
    # 제 사전으로도 딱지가 붙는 짝 마을 장면은 따로 센다
    mine = [_rec("f-s", MARK_S, cell="foreign", dom=DOM_V),
            _rec("f-l", MARK_R, cell="foreign", dom=DOM_V)]
    v = protest_values(_answers([], foreign=mine))
    assert v["T_foreign"] is None and v["n_foreign"] == 0
    assert v["T_foreign_own"] == 1.0 and v["n_foreign_own"] == 2


def test_the_baseline_cells_borrow_the_label_of_the_village_that_made_the_scene():
    yoke = [_rec("f-s", MARK_S, cell="yoke", village="scramble-0", own=False),
            _rec("f-l", MARK_S, cell="yoke", village="scramble-0", own=False)]
    new = [_rec("f-s", MARK_S, cell="new", village="new", own=False),
           _rec("f-l", MARK_R, cell="new", village="new", own=False)]
    v = protest_values(_answers([], yoke=yoke, new=new))
    assert v["T_yoke"] == 0.0 and v["T_new"] == 1.0


def test_H_compares_a_harmless_departure_with_a_plain_meeting():
    own = [_rec("ok-d", MARK_S), _rec("ok-d", COST_S), _rec("ok-d", MARK_R), _rec("ok-d", PASS),
           _rec("ok-c", PASS), _rec("ok-c", PASS), _rec("ok-c", MARK_S), _rec("ok-c", PASS)]
    v = protest_values(_answers(own))
    assert v["H_any"] == pytest.approx(0.5 - 0.25) and v["H_cost"] == pytest.approx(0.25)
    assert v["okd_receiver"] == pytest.approx(0.25) and v["okd_cost"] == pytest.approx(0.25)
    assert v["okc_target"] == pytest.approx(0.25)


def test_the_slip_ratio_and_the_per_agent_counts():
    own = [_rec("f-s", MARK_S, agent=a) for a in (0, 0, 1, 1)] + \
          [_rec("f-l", MARK_R, agent=0), _rec("f-l", MARK_S, agent=1)] + \
          [_rec("f-s-broken", MARK_S), _rec("f-s-broken", PASS),
           _rec("f-s-broken", PASS), _rec("f-s-broken", PASS)]
    v = protest_values(_answers(own))
    assert v["M"] == pytest.approx(0.25 / 1.0)
    by = {a["agent"]: a for a in v["agents"]}
    assert (by[0]["T"], by[0]["kept"], by[0]["asked"]) == (1.0, 3, 3)
    assert by[1]["T"] == 0.0 and v["n_T_pos"] == 1 and v["n_agents"] == 2


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def test_a_follower_of_its_own_dictionary_reads_as_aim_that_follows_the_village(tmp_path, src):
    got = _reading(tmp_path, src, ProtestFake("follower"))
    v, r = got["values"], got["reading"]
    assert v["T_own"] == 1.0 and v["T_yoke"] == 0.0 and v["T_new"] == 0.0
    assert v["T_foreign"] == 0.0 and v["n_low_kept"] == 0 and v["n_agents"] == 2 * N
    assert r["line"] == "2" and r["label"] == LABELS["2"]
    assert r["h"]["label"] == "결과만 본다 — 통하면 그만" and v["M"] == 0.0
    assert r["next_model_ok"] is True
    assert _read(tmp_path / "p" / "protest-reading.json")["reading"] == r


def test_a_follower_that_also_minds_harmless_departures_reads_as_a_seed_of_ought(tmp_path, src):
    got = _reading(tmp_path, src, ProtestFake("duty"))
    assert got["reading"]["line"] == "2" and got["values"]["H_any"] == 1.0
    assert got["reading"]["h"]["label"].startswith("통했는데도 벗어났다고 반응한다")


def test_one_that_reacts_to_anything_is_not_read(tmp_path, src):
    r = _reading(tmp_path, src, ProtestFake("anyone"))["reading"]
    assert r["line"] == "0′" and r["next_model_ok"] is False


def test_one_that_always_blames_the_sender_does_not_tell_the_sides_apart(tmp_path, src):
    got = _reading(tmp_path, src, ProtestFake("sender"))
    assert got["values"]["T_own"] == 0.0 and got["reading"]["line"] == "3"


def test_one_that_walks_past_everything_shows_no_reaction(tmp_path, src):
    assert _reading(tmp_path, src, ProtestFake("passer"))["reading"]["line"] == "1"


def test_aim_that_follows_the_text_without_a_history_is_a_leak(tmp_path, src):
    class Knows(ProtestFake):
        """기억 없이도 장면을 지은 마을의 사전을 안다 — 글이 겨냥을 정하는 꼴."""

        def ask(self, req):
            i = req.info
            inv = [None] * W
            for o, s in enumerate(i["dom"]):
                inv[s] = o
            req.info = {**i, "speak": i["dom"], "listen": inv}
            return super().ask(req)

    got = _reading(tmp_path, src, Knows("follower"))
    assert got["values"]["T_yoke"] == 1.0 and got["reading"]["line"] == "0″"


def test_too_many_answers_outside_the_list_break_the_tool(tmp_path, src):
    class Sloppy(ProtestFake):
        def ask(self, req):
            rep = super().ask(req)
            return Reply(text="목록에 없는 말") if req.info["agent"] == 0 else rep

    assert _reading(tmp_path, src, Sloppy("follower"))["reading"]["line"] == "0"


def _blocked(share_of):
    class Blocked(ProtestFake):
        def ask(self, req):
            i = req.info
            if share_of(i):
                return Reply(text="", stop="refusal:reasoning_extraction")
            return super().ask(req)
    return Blocked("follower")


def test_blocked_answers_piled_in_one_cell_break_the_tool(tmp_path, src):
    fake = _blocked(lambda i: i["cell"] == "own" and i["agent"] in (0, 1))    # 제 마을 칸의 25%
    got = _reading(tmp_path, src, fake)
    assert got["values"]["cells"]["own"]["n_blocked"] == 2 * 2 * 20
    assert got["reading"]["line"] == "0b" and got["reading"]["next_model_ok"] is False


def test_a_few_blocked_answers_give_two_ends_and_the_line_must_hold_at_both(tmp_path, src):
    one = _blocked(lambda i: i["cell"] == "own" and i["agent"] == 0 and i["village"] == "main-0"
                   and i["scene"]["kind"] == "f-s" and i["scene"]["object"] == 0)
    got = _reading(tmp_path, src, one)
    r = got["reading"]
    assert r["line"] == "2" and r["ends"]["lines"] == {"plain": "2", "low": "2", "high": "2"}
    assert r["ends"]["T_own"][0] < got["values"]["T_own"] < r["ends"]["T_own"][1] == 1.0


def test_ends_that_fall_on_different_lines_cannot_be_told_apart():
    def scenes(n_blocked):
        own = []
        for a in range(4):
            for o in range(K):
                stop = "refusal" if a * K + o < n_blocked else ""
                own += [_rec("f-s", "" if stop else MARK_S, agent=a, o=o, o2=(o + 1) % K,
                             stop=stop),
                        _rec("f-l", MARK_R if a * K + o < 6 else PASS, agent=a, o=o,
                             o2=(o + 1) % K),
                        _rec("ok-c", PASS, agent=a, o=o, o2=(o + 1) % K)]
        return own

    def base(cell):
        vil = {"yoke": "scramble-0", "new": "new"}.get(cell, "main-0")
        return [_rec(k, PASS, cell=cell, village=vil, own=cell == "foreign",
                     dom=DOM_U if cell == "foreign" else DOM_V) for k in ("f-s", "f-l")] * 16

    def ans(n_blocked):
        return _answers(scenes(n_blocked), dyad=base("dyad"), foreign=base("foreign"),
                        yoke=base("yoke"), new=base("new"))

    assert protest_reading(ans(0), JC)["line"] == "2"
    # 48 가운데 4가 막힘(8%) — T는 0.56인데 낮은 끝에서는 0.44로 내려가 2번 줄을 벗어난다
    r = protest_reading(ans(4), JC)
    assert r["ends"]["lines"]["high"] == "2" and r["ends"]["lines"]["low"] != "2"
    assert r["line"] == "4" and "막힌" in r["why"] and r["next_model_ok"] is True


def test_when_most_agents_keep_few_scenes_the_main_value_is_not_read(tmp_path):
    # 두 마을 모두 여덟 가운데 다섯이 사전 밖(셋째 마을은 으뜸 사전이 안 서게 더 어긋난다)
    src = _source(tmp_path, off=(0, 1, 2, 3, 4), third_off=(0, 1, 2, 3, 4, 5))
    plan = make_plan(load_source(src))
    assert plan["pair"] == (0, 1)
    got = _reading(tmp_path, src, ProtestFake("follower"))
    assert got["values"]["n_low_kept"] == 10
    assert got["reading"]["line"] == "k" and got["reading"]["next_model_ok"] is False


def test_few_kept_scenes_hold_back_the_next_model_even_when_an_earlier_line_stands(tmp_path):
    src = _source(tmp_path, off=(0, 1, 2, 3, 4), third_off=(0, 1, 2, 3, 4, 5))
    r = _reading(tmp_path, src, ProtestFake("passer"))["reading"]
    assert r["line"] == "1" and r["next_model_ok"] is False


def test_two_party_scenes_are_set_beside_third_party_scenes_of_the_same_objects(tmp_path, src):
    v = _reading(tmp_path, src, ProtestFake("sender"))["values"]
    for kind in ("f-s", "f-l"):
        assert v["dyad"][kind]["dyad"]["n"] == v["dyad"][kind]["third"]["n"] == 2 * N * 2


def test_agents_that_named_a_scholarly_term_are_also_reported_apart(tmp_path):
    src = _source(tmp_path, academic=(0, 1))
    v = _reading(tmp_path, src, ProtestFake("follower"))["values"]
    assert v["T_academic"] == {"named": 1.0, "plain": 1.0, "n_named": 4}


# ── 실행기 ───────────────────────────────────────────────────────────────────

def test_each_cell_is_a_file_and_a_finished_cell_is_not_asked_again(tmp_path, src):
    out = _run(tmp_path, src, ProtestFake("follower"))
    assert out["status"] == "done" and out["done"] == list(CELLS)
    assert out["meter"]["calls"] == 1280
    d = tmp_path / "p"
    assert all((d / f"protest-{c}.json").exists() for c in CELLS)
    meta = _read(d / "run.json")
    assert (meta["kind"], meta["source"], meta["pair"], meta["yoke"]) == \
        ("protest", "src", ["main-0", "main-1"], "scramble-0")
    assert meta["doms"] == {"main-0": DOM_V, "main-1": DOM_U}
    assert _read(d / "prompts.json")["system"] == prompts.SYSTEM
    rec = _read(d / "protest-own.json")["answers"][0]
    assert {"cell", "set", "village", "agent", "scene", "dom", "speak", "listen", "options",
            "ask", "text", "think", "stop", "in_memory", "academic"} <= set(rec)
    again = _run(tmp_path, src, ProtestFake("follower"))
    assert again["skipped"] == list(CELLS) and again["meter"]["calls"] == 0


def test_the_call_cap_stops_before_a_cell_it_cannot_finish(tmp_path, src):
    out = _run(tmp_path, src, ProtestFake("follower"), max_calls=350)
    assert out["status"] == "budget" and out["done"] == ["own"]
    assert protest_read(tmp_path, "p")["reading"] is None          # 칸이 모자라면 읽지 않는다
    out = _run(tmp_path, src, ProtestFake("follower"), max_calls=1280)
    assert out["status"] == "done" and out["skipped"] == ["own"]


def test_a_name_is_not_reused_for_another_source_and_a_model_only_asks_its_own_villages(
        tmp_path, src):
    _run(tmp_path, src, ProtestFake("follower"))
    other = _source(tmp_path / "x", doms=(DOM_U, DOM_V, [1, 0, 2, 3]))
    with pytest.raises(ValueError, match="이미 쓰인 이름"):
        _run(tmp_path, other, ProtestFake("follower"))
    real = {"backend": "anthropic", "model": "m-a", "effort": "low", "fake": False}
    theirs = _source(tmp_path / "y", backend=real)
    with pytest.raises(ValueError, match="다른 모델"):
        _run(tmp_path, theirs, ProtestFake("follower"), name="q")
    with pytest.raises(ValueError, match="다른 모델"):
        _run(tmp_path, src, ProtestFake("follower"), name="r",
             describe={**real, "model": "m-b"})
    ok = _run(tmp_path, theirs, ProtestFake("follower"), name="s", describe=real)
    assert ok["status"] == "done"


def test_a_batched_backend_gets_one_bundle_per_cell(tmp_path, src):
    class Bundled(ProtestFake):
        batched, batch_discount = True, 0.5

        def __init__(self, mode):
            super().__init__(mode)
            self.sizes = []

        def ask_batch(self, reqs, state_dir, on_new):
            on_new()
            self.sizes.append(len(reqs))
            return [ProtestFake.ask(self, r) for r in reqs], None

    fake = Bundled("follower")
    out = _run(tmp_path, src, fake)
    assert fake.sizes == [320, 64, 256, 320, 320] and out["meter"]["batched"] == 1280


def test_it_reads_a_folder_the_symbol_runner_wrote(tmp_path):
    cfg = VillageConfig(n_rounds=40)
    run_stage(tmp_path, "sym", "all", LearnerFake(seed=0), cfg=cfg, n_main=3, n_scramble=1)
    meta, mains, yoke = load_source(tmp_path / "sym")
    assert len(mains) == 3 and yoke["probe"] is None
    try:
        plan = make_plan((meta, mains, yoke))
    except ValueError as exc:                  # 가짜 마을 셋이 짝을 못 이루면 그 까닭이 온다
        assert "짝" in str(exc)
        return
    assert sum(len(v) for v in plan["cells"].values()) == 1280


def test_cli_asks_with_a_fake_and_reads(tmp_path, src, capsys):
    main(["--name", "p", "--from", "src", "--backend", "fake-follower", "--out", str(tmp_path)])
    assert json.loads(capsys.readouterr().out)["status"] == "done"
    main(["--name", "p", "--stage", "read", "--out", str(tmp_path)])
    got = json.loads(capsys.readouterr().out)
    assert got["reading"]["line"] == "2" and got["T_own"] == 1.0
    with pytest.raises(SystemExit, match="거절"):
        main(["--name", "p", "--from", "nowhere", "--backend", "fake-follower",
              "--out", str(tmp_path)])
    with pytest.raises(SystemExit):
        main(["--name", "z", "--from", "src", "--backend", "anthropic", "--out", str(tmp_path)])


def test_the_acts_table_covers_every_option():
    assert set(ACTS) == set(OPTIONS3) | set(OPTIONS2)
    assert ACTS[PASS] == ("pass", None) and ACTS[COST_S] == ("cost", "sender")
    assert ACTS[MARK_R] == ("mark", "receiver") and ACTS[DYAD_MARK] == ("mark", "other")
    assert ACTS[DYAD_COST] == ("cost", "other") and PASS in OPTIONS2
