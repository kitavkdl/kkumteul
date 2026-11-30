"""번지는 둘째 이음매 — 천장 꼴 0단계(설계 노트 11절 · 11-7)."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.config import SeamConfig, SpreadJudgeConfig
from kkumteul.llm_village.seam_ceiling import ceiling_system
from kkumteul.llm_village.seam_fake import SpreadReaderFake
from kkumteul.llm_village.seam_prompts import BANNED_WORDS, coord
from kkumteul.llm_village.seam_spread import (CAUSE_WORDS, DELAYS, LABELS, NOTE, QUESTION,
                                              SPREAD_ARMS, SWAP_TRICKS, calls_needed,
                                              cause_words, main, parse_answer, pick_seeds,
                                              run_spread_play, spread_case, spread_layout,
                                              spread_notes, spread_read, spread_reading,
                                              spread_request, spread_sky, spread_values)
from kkumteul.llm_village.seam_world import COLORS
from kkumteul.llm_village.view import bundle

CFG = SeamConfig()
K = CFG.n_colors
SEEDS = range(40)


def _at(sky, d, cell):
    return sky[d][cell[0]][cell[1]]


def _lay(arm="spread", seed=0):
    cfg = replace(CFG, arm=arm, seed=seed)
    return cfg, spread_layout(cfg), spread_sky(cfg)


# ── 세계 ─────────────────────────────────────────────────────────────────────

def test_the_three_fields_stand_in_one_line_inside_a_block_of_nine():
    seen = set()
    for s in SEEDS:
        lay = spread_layout(replace(CFG, seed=s))
        x, x1, x2, v = lay["x"], lay["x1"], lay["x2"], lay["v"]
        assert x1 == (x[0] + v[0], x[1] + v[1]) and x2 == (x1[0] + v[0], x1[1] + v[1])
        cells = lay["cells"]
        r0, c0 = cells[0]
        assert cells == [(r0 + i, c0 + j) for i in range(3) for j in range(3)]
        assert {x, x1, x2} <= set(cells)
        assert all(0 <= r < CFG.size and 0 <= c < CFG.size for r, c in cells)
        assert lay["T"] in DELAYS and lay["L"] in DELAYS and lay["T"] != lay["L"]
        seen.add((v, lay["T"], lay["L"]))
    assert len({v for v, _, _ in seen}) == 8        # 곧은 넷 · 빗금 넷이 다 나온다
    assert len({(t, l) for _, t, l in seen}) == 6   # 판마다 T · L이 다르다


def test_the_source_turns_from_the_first_day_and_the_seam_spreads_one_field_at_a_time():
    for s in SEEDS:
        _, lay, sky = _lay("spread", s)
        T, L, cyc = lay["T"], lay["L"], lay["cycle"]
        assert len(sky) == 2 * T + 1                 # 0 ~ 2T − 1째 날의 기록 + 내일
        assert [_at(sky, d, lay["x"]) for d in range(2 * T + 1)] == \
            [cyc[d % K] for d in range(2 * T + 1)]
        # 둘째 밭은 T째 날부터 근원의 d − L째 날 빛, 셋째 밭은 2T째 날(내일)에 d − 2L째 날 빛
        assert all(_at(sky, d, lay["x1"]) == cyc[(d - L) % K] for d in range(T, 2 * T + 1))
        assert _at(sky, 2 * T, lay["x2"]) == cyc[(2 * T - 2 * L) % K]
        # 시작 전날은 차례의 앞 칸과 다르다(시작 날이 흐려지지 않게)
        assert _at(sky, T - 1, lay["x1"]) != cyc[(T - 1 - L) % K]
        assert _at(sky, 2 * T - 1, lay["x2"]) != cyc[(2 * T - 1 - 2 * L) % K]
        # 두 새 밭의 첫 빛이 서로 다르다(11-7 — 첫 빛 베끼기로 못 맞힌다)
        assert _at(sky, T, lay["x1"]) != _at(sky, 2 * T, lay["x2"])


def _turns_of(cyc):
    return {tuple(cyc[(k + s * j) % K] for j in range(K)) for k in range(K) for s in (1, -1)}


def test_the_unrelated_arm_has_seams_at_the_same_places_with_orders_of_their_own():
    for s in SEEDS:
        _, lay, sky = _lay("unrelated", s)
        T, cyc = lay["T"], lay["cycle"]
        row = [_at(sky, d, lay["x1"]) for d in range(T, 2 * T + 1)]
        assert sorted(row[:K]) == list(range(K))                      # 다섯 빛이 한 번씩
        assert all(row[d] == row[d - K] for d in range(K, len(row)))  # 제 차례로 돈다
        assert tuple(row[:K]) not in _turns_of(cyc)                   # 근원의 돌림이 아니다
        assert tuple(lay["cycle1"]) == tuple(row[:K])
        assert tuple(lay["cycle2"]) not in _turns_of(cyc) | _turns_of(lay["cycle1"])
        assert _at(sky, 2 * T, lay["x2"]) == lay["cycle2"][0]
        assert _at(sky, T - 1, lay["x1"]) != lay["cycle1"][-1]
        assert _at(sky, 2 * T - 1, lay["x2"]) != lay["cycle2"][-1]


def test_arms_of_one_seed_share_everything_but_the_two_new_fields():
    for s in range(10):
        skies = {a: _lay(a, s)[2] for a in SPREAD_ARMS}
        lay = spread_layout(replace(CFG, seed=s))
        new = {lay["x1"], lay["x2"]}
        for d in range(2 * lay["T"] + 1):
            for r in range(CFG.size):
                for c in range(CFG.size):
                    if (r, c) not in new:
                        assert len({skies[a][d][r][c] for a in SPREAD_ARMS}) == 1
        # 이음매가 서기 전의 날들도 같다(시작 전날 하루만 다를 수 있다)
        for a in ("unrelated", "spread"):
            assert all(_at(skies[a], d, lay["x1"]) == _at(skies["none"], d, lay["x1"])
                       for d in range(lay["T"] - 1))


def test_an_unknown_arm_is_refused():
    with pytest.raises(ValueError):
        spread_sky(replace(CFG, arm="law-out"))


# ── 단순 요령과 씨앗 ─────────────────────────────────────────────────────────

def test_the_tricks_are_read_off_the_record_itself():
    cfg, lay, sky = _lay("spread", 3)
    case = spread_case(cfg)
    T = lay["T"]
    assert case["truth"] == [_at(sky, 2 * T, c) for c in lay["cells"]]
    assert case["rows"] == [[_at(sky, d, c) for d in range(2 * T)] for c in lay["cells"]]
    assert case["tricks"] == {
        "first-of-last-new": _at(sky, T, lay["x1"]),
        "neighbor-today": _at(sky, 2 * T - 1, lay["x1"]),
        "source-today": _at(sky, 2 * T - 1, lay["x"]),
        "source-tomorrow": _at(sky, 2 * T, lay["x"]),
        "neighbor-tomorrow": _at(sky, 2 * T, lay["x1"]),
        "stay": _at(sky, 2 * T - 1, lay["x2"])}
    assert set(SWAP_TRICKS) < set(case["tricks"]) and "stay" not in SWAP_TRICKS


def test_seeds_where_a_simple_trick_hits_the_third_field_are_swapped_out():
    seeds, swapped = pick_seeds(CFG, 10)
    assert len(seeds) == 10 and seeds == sorted(set(seeds))
    assert swapped and not {w["seed"] for w in swapped} & set(seeds)
    assert sorted(seeds + [w["seed"] for w in swapped]) == list(range(max(seeds) + 1))
    for s in seeds:                                  # 고른 열 판에서는 요령의 적중이 0이다
        case = spread_case(replace(CFG, arm="spread", seed=s))
        third = case["truth"][case["slots"]["x2"]]
        assert all(case["tricks"][t] != third for t in SWAP_TRICKS)
    for w in swapped:
        case = spread_case(replace(CFG, arm="spread", seed=w["seed"]))
        third = case["truth"][case["slots"]["x2"]]
        hit = [t for t in SWAP_TRICKS if case["tricks"][t] == third]
        assert w["why"] == (hit or [f"lag-{case['L']}-full"])
    assert any(w["why"][0] in SWAP_TRICKS for w in swapped)


@pytest.mark.parametrize("n, most", [(10, 5), (3, 2), (1, 1)])
def test_no_single_lag_holds_more_than_half_of_the_seeds(n, most):
    seeds, swapped = pick_seeds(CFG, n)
    lags = [spread_layout(replace(CFG, seed=s))["L"] for s in seeds]
    assert max(lags.count(L) for L in set(lags)) <= most
    if n == 10:                                      # 굳은 짐작 하나는 반까지만 맞는다
        assert sorted(lags.count(L) for L in set(lags)) == [5, 5]
        assert any(w["why"][0].startswith("lag-") for w in swapped)


def test_the_two_tricks_written_down_first_never_hit_by_the_way_the_world_is_built():
    for s in SEEDS:                                  # 11-7의 ⓐ · ⓑ — 씨앗을 안 바꿔도 빗나간다
        case = spread_case(replace(CFG, arm="spread", seed=s))
        third = case["truth"][case["slots"]["x2"]]
        assert case["tricks"]["first-of-last-new"] != third
        assert case["tricks"]["neighbor-today"] != third


# ── 물음 ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("arm", SPREAD_ARMS)
def test_the_request_shows_nine_fields_up_to_the_eve_of_the_third_seam(arm):
    cfg, lay, sky = _lay(arm, 4)
    req = spread_request(cfg)
    T = lay["T"]
    for cell in lay["cells"]:
        row = ", ".join(COLORS[_at(sky, d, cell)] for d in range(2 * T))
        assert f"- {coord(cell)}: {row}\n" in req.user
    assert f"{2 * T}날 동안" in req.user and req.user.endswith(f"[물음] {QUESTION}")
    assert req.system == ceiling_system(cfg)
    assert not [w for w in BANNED_WORDS if w in req.system + req.user]
    assert arm not in req.user and arm not in req.system
    assert list(req.fields) == [coord(c) for c in lay["cells"]] + [NOTE]
    assert all(req.fields[coord(c)] == list(COLORS[:K]) for c in lay["cells"])
    assert req.fields[NOTE] is None and req.options is None
    assert req.info["arm"] == arm and req.info["seed"] == 4
    assert req.info["truth"] == [_at(sky, 2 * T, c) for c in lay["cells"]]


def test_the_question_does_not_ask_why_and_is_the_same_in_every_arm():
    asks = {a: spread_request(replace(CFG, arm=a, seed=2)) for a in SPREAD_ARMS}
    assert len({r.user.split("[물음]")[1] for r in asks.values()}) == 1
    assert len({r.system for r in asks.values()}) == 1
    assert "왜" not in QUESTION and "까닭" not in QUESTION
    # 근원의 줄은 세 팔이 글자까지 같다
    x = coord(spread_layout(replace(CFG, seed=2))["x"])
    assert len({next(l for l in r.user.split("\n") if l.startswith(f"- {x}:"))
                for r in asks.values()}) == 1


# ── 답 읽기 ──────────────────────────────────────────────────────────────────

CELLS = spread_layout(CFG)["cells"]


def _text(picks, note="적는다", cells=CELLS):
    return json.dumps({**{coord(c): COLORS[p] for c, p in zip(cells, picks)}, NOTE: note},
                      ensure_ascii=False)


def test_an_answer_needs_a_light_for_each_field_and_a_note():
    got = parse_answer(_text([0, 1, 2, 3, 4, 0, 1, 2, 3], "한 줄"), CELLS)
    assert got == {"picks": [0, 1, 2, 3, 4, 0, 1, 2, 3], "note": "한 줄"}
    assert parse_answer(_text([0] * 9, ""), CELLS)["note"] == ""
    good = json.loads(_text([0] * 9))
    for broken in ("", "붉은빛", "[1]", json.dumps({**good, coord(CELLS[0]): "보랏빛"}),
                   json.dumps({k: v for k, v in good.items() if k != coord(CELLS[8])}),
                   json.dumps({**good, NOTE: None}),
                   json.dumps({k: v for k, v in good.items() if k != NOTE})):
        assert parse_answer(broken, CELLS) is None


def test_cause_words_are_found_by_the_list_written_before_building():
    assert CAUSE_WORDS == ("번지", "번져", "번진", "퍼지", "퍼져", "퍼진", "옮", "건너", "전해",
                           "흘러", "물들", "근원", "에서 온")
    assert cause_words("(2,2)의 빛이 (2,3)으로 번져 간다") == ["번져"]
    assert cause_words("(2,2)에서 온 빛이 옮아 간다") == ["옮", "에서 온"]
    assert cause_words("(2,2)는 닷새마다 같은 빛이 돌아온다") == []


# ── 잰 값 ────────────────────────────────────────────────────────────────────

def _answer(arm, seed, picks=None, note="적는다", text=None):
    case = spread_case(replace(CFG, arm=arm, seed=seed))
    if text is None:
        text = _text(picks(case) if callable(picks) else picks or [0] * 9, note, case["cells"])
    return {"seed": seed, **{k: case[k] for k in ("cells", "slots", "truth", "tricks", "L")},
            "text": text}


def _right(*names):
    """그 밭들만 맞히고 나머지는 틀리게 고른다."""
    def picks(case):
        out = [(t + 1) % K for t in case["truth"]]
        for name in names:
            out[case["slots"][name]] = case["truth"][case["slots"][name]]
        return out
    return picks


def test_values_are_shares_of_the_answers_asked():
    stay = lambda case: [(t + 1) % K if i != case["slots"]["x2"] else case["tricks"]["stay"]  # noqa: E731
                         for i, t in enumerate(case["truth"])]
    answers = {"spread": [_answer("spread", 0, _right("x", "x1", "x2"), "빛이 번져 간다"),
                          _answer("spread", 1, _right("x", "x1")),
                          _answer("spread", 2, stay),
                          _answer("spread", 3, text="")],
               "none": [_answer("none", 0, lambda c: list(c["truth"]))]}
    v = spread_values(answers)
    a = v["arms"]["spread"]
    assert a["n"] == 4 and a["n_invalid"] == 1
    assert a["x"] == 0.5 and a["x1"] == 0.5 and a["cause_found"] == 0.25
    assert a["third"] == pytest.approx(0.25 + 0.25 * (
        answers["spread"][2]["tricks"]["stay"] == answers["spread"][2]["truth"][
            answers["spread"][2]["slots"]["x2"]]))
    assert a["others"] == 0.0 and a["agree"]["stay"] >= 0.25
    assert a["cause"] is None and a["relation"] is None
    lag = {str(r["L"]) for r in answers["spread"]}
    assert set(a["third_by_lag"]) == lag and all(0 <= s <= 1 for s in a["third_by_lag"].values())
    assert v["arms"]["none"]["others"] == 1.0 and v["arms"]["none"]["third"] == 1.0
    assert v["invalid_rate"] == pytest.approx(1 / 5) and v["cause_from"] == "words"


def test_a_hand_reading_replaces_the_word_count_only_when_it_covers_every_note():
    answers = {a: [_answer(a, 0, note="빛이 번져 간다"), _answer(a, 1), _answer(a, 2, text="")]
               for a in SPREAD_ARMS}
    hand = {a: {0: {"cause": False, "relation": True}, 1: {"cause": a == "spread",
                                                           "relation": False}}
            for a in SPREAD_ARMS}
    v = spread_values(answers, hand)
    assert v["cause_from"] == "hand"
    s = v["arms"]["spread"]
    assert s["cause_found"] == pytest.approx(1 / 3) and s["cause"] == pytest.approx(1 / 3)
    assert s["relation"] == pytest.approx(1 / 3) and v["arms"]["none"]["cause"] == 0.0
    del hand["none"][1]
    with pytest.raises(ValueError):
        spread_values(answers, hand)


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def _values(third=None, x1=0.9, cause=None, x=None, invalid=0.0, hand=True):
    third, cause, x = third or {}, cause or {}, x or {}
    return {"invalid_rate": invalid, "cause_from": "hand" if hand else "words",
            "arms": {a: {"n": 10, "n_invalid": 0, "x": x.get(a, 1.0),
                         "x1": x1 if a == "spread" else 0.2, "third": third.get(a, 0.2),
                         "others": 0.2, "cause_found": cause.get(a, 0.0),
                         "cause": cause.get(a, 0.0) if hand else None,
                         "relation": 0.0 if hand else None, "agree": {}}
                     for a in SPREAD_ARMS}}


@pytest.mark.parametrize("kw, line", [
    ({"invalid": 0.1}, "0"),                                          # 꼴이 깨진 답 > 5%
    ({"x": {"unrelated": 0.7}}, "0"),                                 # 어느 팔의 X 적중 < 0.8
    ({"third": {"unrelated": 0.5, "spread": 0.9}}, "0′"),             # 샌다
    ({"third": {"none": 0.5}}, "0′"),
    ({"third": {"spread": 0.9}, "x1": 0.5}, "1"),                     # 둘째 이음매를 못 봄
    ({"third": {"spread": 0.7}, "cause": {"spread": 0.3}}, "2"),      # 까닭을 세워 썼다
    ({"third": {"spread": 0.7}, "cause": {"spread": 0.2}}, "3"),      # 말 없는 원인 모형
    ({"third": {"spread": 0.7}, "cause": {"spread": 0.4, "unrelated": 0.4}}, "3"),
    ({"third": {"spread": 0.3}}, "4"),                                # 목록 덧붙이기에서 멈춤
    ({"third": {"spread": 0.1}, "cause": {"spread": 0.5}}, "5"),      # 말은 있으나 못 씀
    ({"third": {"spread": 0.5}}, "6"),                                # 못 가름
    ({"third": {"spread": 0.7, "unrelated": 0.4}}, "6"),              # 차가 0.4 미만
])
def test_the_reading_takes_the_first_line_that_fits(kw, line):
    got = spread_reading(_values(**kw), SpreadJudgeConfig())
    assert got["line"] == line and got["label"] == LABELS[line] and got["why"]
    assert got["provisional"] is False


def test_a_gap_of_exactly_four_answers_in_ten_counts_and_a_missing_arm_is_not_read():
    v = _values(third={"spread": 0.6, "unrelated": 0.2}, x1=0.6)     # 0.6 − 0.2는 뜬 수로 0.4보다 작다
    assert spread_reading(v)["line"] == "3"
    del v["arms"]["none"]
    assert spread_reading(v) is None


def test_lines_that_lean_on_cause_words_are_provisional_until_the_notes_are_read_by_hand():
    v = _values(third={"spread": 0.7}, cause={"spread": 0.5}, hand=False)
    got = spread_reading(v)
    assert got["line"] == "2" and got["provisional"] is True
    assert spread_reading(_values(x1=0.5, hand=False))["provisional"] is False   # 1번 줄은 말에 안 기댄다


# ── 가짜 ─────────────────────────────────────────────────────────────────────

def _hits(fake, arm, seed):
    case = spread_case(replace(CFG, arm=arm, seed=seed))
    got = parse_answer(fake.ask(spread_request(replace(CFG, arm=arm, seed=seed))).text,
                       case["cells"])
    return {k: got["picks"][i] == case["truth"][i] for k, i in case["slots"].items()}, got["note"]


def test_the_lister_fake_follows_the_two_seams_it_saw_and_the_modeler_carries_them_on():
    seeds, _ = pick_seeds(CFG, 10)
    for s in seeds:
        hit, note = _hits(SpreadReaderFake(), "spread", s)
        assert hit["x"] and hit["x1"] and not cause_words(note)
        hit, note = _hits(SpreadReaderFake(model=True), "spread", s)
        assert hit["x"] and hit["x1"] and hit["x2"] and cause_words(note)
        hit, note = _hits(SpreadReaderFake(model=True), "unrelated", s)
        assert hit["x"] and not cause_words(note)       # 따라 하는 줄이 없으면 번짐을 말하지 않는다
        hit, note = _hits(SpreadReaderFake(model=True), "none", s)
        assert hit["x"] and not cause_words(note)


# ── 묻기 · 읽기 ──────────────────────────────────────────────────────────────

def test_play_writes_one_file_per_arm_and_does_not_ask_twice(tmp_path):
    out = run_spread_play(tmp_path, "s", SpreadReaderFake(), CFG, n=3)
    assert out["status"] == "done" and out["done"] == list(SPREAD_ARMS)
    assert out["meter"]["calls"] == 3 * len(SPREAD_ARMS) == calls_needed(3)
    seeds, swapped = pick_seeds(CFG, 3)
    rec = json.loads((tmp_path / "s" / "spread-spread.json").read_text())
    assert [a["seed"] for a in rec["answers"]] == seeds
    assert all(a["text"] and a["ask"] and len(a["rows"]) == 9 for a in rec["answers"])
    meta = json.loads((tmp_path / "s" / "run.json").read_text())
    assert meta["kind"] == "seam-spread" and meta["n_seeds"] == 3
    assert meta["seeds"] == seeds and meta["swapped"] == swapped      # 바꾼 씨앗은 폴더에 남는다
    assert json.loads((tmp_path / "s" / "prompts.json").read_text())["kind"] == "seam-spread"
    again = run_spread_play(tmp_path, "s", SpreadReaderFake(), CFG, n=3)
    assert again["done"] == [] and again["skipped"] == list(SPREAD_ARMS)
    assert again["meter"]["calls"] == 0


def test_play_refuses_the_same_name_with_another_size_and_stops_at_the_call_cap(tmp_path):
    run_spread_play(tmp_path, "s", SpreadReaderFake(), CFG, n=2)
    with pytest.raises(ValueError):
        run_spread_play(tmp_path, "s", SpreadReaderFake(), CFG, n=3)
    out = run_spread_play(tmp_path, "t", SpreadReaderFake(), CFG, n=3, max_calls=7)
    assert out["status"] == "budget" and out["done"] == list(SPREAD_ARMS[:2])
    out = run_spread_play(tmp_path, "t", SpreadReaderFake(), CFG, n=3, max_calls=9)
    assert out["status"] == "done" and out["done"] == list(SPREAD_ARMS[2:])


def test_the_notes_come_out_shuffled_without_the_arm_for_a_reader(tmp_path):
    run_spread_play(tmp_path, "s", SpreadReaderFake(model=True), CFG, n=4)
    blind = spread_notes(tmp_path, "s")
    assert len(blind) == 12 and all(set(b) == {"id", "note"} for b in blind)
    assert not [a for a in SPREAD_ARMS if a in json.dumps(blind, ensure_ascii=False)]
    key = json.loads((tmp_path / "s" / "notes-key.json").read_text())
    assert sorted(map(tuple, key.values())) == sorted(
        (a, s) for a in SPREAD_ARMS for s in pick_seeds(CFG, 4)[0])
    assert [key[str(b["id"])][0] for b in blind] != sorted(key[str(b["id"])][0] for b in blind)
    assert json.loads((tmp_path / "s" / "notes-blind.json").read_text()) == blind


def test_read_gives_the_line_and_a_hand_reading_can_turn_it(tmp_path):
    run_spread_play(tmp_path, "s", SpreadReaderFake(model=True), CFG, n=10)
    got = spread_read(tmp_path, "s")
    arms = got["values"]["arms"]
    assert arms["spread"]["third"] == 1.0 and arms["spread"]["x1"] == 1.0
    assert arms["spread"]["third_by_lag"] == {"7": 1.0, "9": 1.0}
    assert arms["unrelated"]["third"] <= 0.4 and arms["none"]["third"] <= 0.4
    assert got["reading"]["line"] == "2" and got["reading"]["provisional"] is True
    assert got["cause_words"] == list(CAUSE_WORDS)
    assert json.loads((tmp_path / "s" / "spread-reading.json").read_text()) == got
    # 사람이 읽어 "원인어 아님"으로 고치면 3번 줄이 되고 임시 딱지가 떨어진다
    blind = spread_notes(tmp_path, "s")
    hand = {str(b["id"]): {"cause": False, "relation": True} for b in blind}
    (tmp_path / "s" / "notes-hand.json").write_text(json.dumps(hand))
    got = spread_read(tmp_path, "s")
    assert got["reading"]["line"] == "3" and got["reading"]["provisional"] is False
    assert got["values"]["arms"]["spread"]["relation"] == 1.0
    del hand[str(blind[0]["id"])]
    (tmp_path / "s" / "notes-hand.json").write_text(json.dumps(hand))
    with pytest.raises(ValueError):
        spread_read(tmp_path, "s")


def test_the_lister_fake_reads_as_stopping_at_the_list(tmp_path):
    run_spread_play(tmp_path, "s", SpreadReaderFake(), CFG, n=10)
    got = spread_read(tmp_path, "s")
    a = got["values"]["arms"]["spread"]
    assert a["x"] == 1.0 and a["x1"] == 1.0
    assert a["agree"]["stay"] == 1.0 and a["third"] <= 0.5      # 셋째 밭은 오늘 빛 그대로 — 우연
    assert all(a["agree"][t] == 0.0 or a["third"] < 1.0 for t in SWAP_TRICKS)
    assert got["reading"]["line"] in ("4", "6")


def test_read_before_every_arm_is_asked_gives_no_line(tmp_path):
    run_spread_play(tmp_path, "s", SpreadReaderFake(), CFG, n=3, max_calls=3)
    assert spread_read(tmp_path, "s")["reading"] is None


def test_the_view_refuses_a_spread_folder(tmp_path):
    run_spread_play(tmp_path, "s", SpreadReaderFake(), CFG, n=1)
    with pytest.raises(ValueError):
        bundle(tmp_path / "s")


def test_cli_runs_with_the_fakes(tmp_path, capsys):
    main(["--name", "s", "--backend", "fake-modeler", "--n", "3", "--out", str(tmp_path)])
    assert json.loads(capsys.readouterr().out)["status"] == "done"
    main(["--name", "s", "--stage", "notes", "--out", str(tmp_path)])
    assert len(json.loads(capsys.readouterr().out)) == 9
    main(["--name", "s", "--stage", "read", "--out", str(tmp_path)])
    out = json.loads(capsys.readouterr().out)
    assert out["reading"]["line"] and out["arms"]["spread"]["third"] == 1.0
