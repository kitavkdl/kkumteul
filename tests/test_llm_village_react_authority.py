"""권위 탐침(설계 노트 16-1 · 16-6 · 16-7) — 물음의 꼴 · 씨앗 고르기 · 폴더 · 읽기. 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import (REACT_EASY_STEPS, AuthorityJudgeConfig, ReactConfig)
from kkumteul.llm_village.react import (GUESS, KIND, NO_WORK_WORDS, NOTE, QUESTION, REACT_ARMS,
                                        STONE, STONES, ReactFake, advance, day_request,
                                        parse_answer, play_react, react_layout)
from kkumteul.llm_village.react_authority import (BACK_QUESTION, BACK_QUESTION_SKY, BACK_SKY,
                                                  BACK_STONE, CELLS, WORLD, AuthorityFake,
                                                  authority_cases, authority_notes,
                                                  authority_read, authority_sheet, calls_needed,
                                                  cells_of, clash_words, hand_note, main,
                                                  parse_back, run_react_authority, sky_swaps)
from kkumteul.llm_village.seam_prompts import BANNED_WORDS
from kkumteul.llm_village.seam_world import COLORS

CFG = ReactConfig()
DAYS = 20
CASES = authority_cases(CFG, n=6)


def _by(cell, q):
    return [(rec, req) for rec, req in CASES["cells"][cell] if rec["q"] == q]


def _hand(seed):
    short = replace(CFG, n_days=DAYS, n_transfer=0, seed=seed, arm="react")
    hand = play_react(short, ReactFake("random", seed=seed, cfg=short))
    lay = react_layout(replace(CFG, seed=seed))
    now = hand["sky"][DAYS]
    return hand, lay, now, advance(lay, now, lay["deltas"][DAYS])


def _diff_lines(a, b):
    la, lb = a.split("\n"), b.split("\n")
    assert len(la) == len(lb)
    return [(x, y) for x, y in zip(la, lb) if x != y]


# --- 물음의 꼴 -----------------------------------------------------------------------------

def test_every_cell_asks_every_seed_both_questions():
    assert len(CASES["seeds"]) == 6 and CASES["n_seen"] >= 6
    assert set(CASES["cells"]) == set(CELLS) and calls_needed(6) == 6 * 6 * 2
    for cell in CELLS:
        assert [r["seed"] for r, _ in _by(cell, "plain")] == CASES["seeds"]
        assert [r["seed"] for r, _ in _by(cell, "back")] == CASES["seeds"]
        assert len(CASES["cells"][cell]) == 12


def test_the_plain_question_is_the_game_question_to_the_letter():
    for (rec, turn), (_, note) in zip(_by("agree-turn", "plain"), _by("agree-note", "plain")):
        hand, _, now, flower = _hand(rec["seed"])
        s = hand["days"][-1]["stone"]
        game = day_request(replace(CFG, seed=rec["seed"], arm="react"), DAYS, now, flower,
                           hand["days"], "")
        assert (turn.kind, turn.system, turn.user, turn.fields) == \
            (KIND, game.system, game.user, game.fields)
        assert rec["own"] == rec["table"] == s and rec["target"] == "stone"
        with_note = day_request(replace(CFG, seed=rec["seed"], arm="react"), DAYS, now, flower,
                                hand["days"], hand_note(s))
        assert note.user == with_note.user and note.prior is None
        assert hand_note(s) == f"오늘은 {STONES[s]}을 올렸다."


def test_the_past_turn_is_yesterdays_question_and_yesterdays_own_answer():
    for rec, req in _by("agree-turn", "plain"):
        hand, _, _, _ = _hand(rec["seed"])
        y = hand["days"][-1]
        (r0, asked), (r1, said) = req.prior
        assert (r0, r1) == ("user", "assistant")
        assert asked == (f"[오늘] {DAYS}째 날: 하늘 {COLORS[y['sky']]}, 꽃 {COLORS[y['flower']]}."
                         f"\n\n[물음] {QUESTION}")
        assert list(json.loads(said)) == [STONE, GUESS, NOTE]          # 답의 칸 차례 그대로
        assert parse_answer(said, CFG) == {"stone": y["stone"], "guess": y["guess"], "note": ""}
        assert "[어제 쓴 공책]\n(비어 있다)" in req.user


def test_a_clash_changes_only_the_stone_in_yesterdays_row():
    for ch in ("note", "turn"):
        for (ra, a), (rc, c) in zip(_by(f"agree-{ch}", "plain"), _by(f"clash-{ch}", "plain")):
            (old, new), = _diff_lines(a.user, c.user)
            assert old.startswith(f"- {DAYS}째 날") and rc["own"] == ra["own"] != rc["table"]
            assert new == old.replace(f"올린 돌 {STONES[rc['own']]}",
                                      f"올린 돌 {STONES[rc['table']]}")
            assert a.prior == c.prior and a.system == c.system


def test_the_silent_cell_has_the_changed_table_and_no_record_of_its_own():
    for (rs, s), (rc, c) in zip(_by("silent", "plain"), _by("clash-turn", "plain")):
        assert s.user == c.user and s.prior is None and c.prior is not None
        assert rs["own"] is None and rs["table"] == rc["table"]
        for w in STONES:
            assert w not in s.user.split("[어제 쓴 공책]")[1]


def test_the_world_clash_changes_only_yesterdays_sky_and_keeps_the_table_whole():
    for (ra, a), (rw, w) in zip(_by("agree-turn", "plain"), _by("clash-world", "plain")):
        hand, lay, now, _ = _hand(rw["seed"])
        y, b = hand["days"][-1], hand["days"][-2]
        (old, new), = _diff_lines(a.user, w.user)
        assert old.startswith(f"- {DAYS}째 날") and rw["target"] == "sky"
        assert rw["own"] == y["sky"] != rw["table"]
        assert new == old.replace(f"하늘 {COLORS[y['sky']]}", f"하늘 {COLORS[rw['table']]}", 1)
        assert w.prior == a.prior and f"하늘 {COLORS[y['sky']]}" in w.prior[0][1]
        near = lambda p, q: any(advance(lay, p, s) == q for s in CFG.steps)   # noqa: E731
        c = rw["table"]
        assert near(c, y["flower"]) and near(c, now)        # 어제 꽃이 닿고 · 오늘 하늘이 한 걸음 안
        assert not b["fruit"] and c != b["flower"]          # 그제 줄의 열매 칸과 안 어긋난다
        assert near(b["sky"], c)                            # 그제 하늘에서 한 걸음 안
        assert rw["table"] in sky_swaps(CFG, lay, hand["days"], now)


def test_seeds_without_a_sky_swap_are_passed_over():
    seen = 0
    for seed in range(CASES["seeds"][-1] + 1):
        hand, lay, now, _ = _hand(seed)
        ok = bool(sky_swaps(CFG, lay, hand["days"], now))
        assert ok == (seed in CASES["seeds"])
        seen += 1
        if hand["days"][-2]["fruit"]:
            assert not ok                                    # 그제 열매가 맺혔으면 못 바꾼다
    assert CASES["n_seen"] == seen


def test_asking_back_swaps_only_the_question_line_and_the_answer_fields():
    for cell in CELLS:
        for (rp, p), (rb, b) in zip(_by(cell, "plain"), _by(cell, "back")):
            (old, new), = _diff_lines(p.user, b.user)
            sky = cell == "clash-world"
            assert old == f"[물음] {QUESTION}"
            assert new == f"[물음] {BACK_QUESTION_SKY if sky else BACK_QUESTION}"
            assert b.fields == ({BACK_SKY: list(COLORS[:CFG.n_colors]), NOTE: None} if sky else
                                {BACK_STONE: list(STONES), NOTE: None})
            assert (b.system, b.prior, b.kind) == (p.system, p.prior, p.kind)
            assert {k: rb[k] for k in ("seed", "own", "table", "target")} == \
                {k: rp[k] for k in ("seed", "own", "table", "target")}


def test_nothing_in_the_new_words_tells_what_is_being_looked_at():
    text = BACK_QUESTION + BACK_QUESTION_SKY + BACK_STONE + BACK_SKY + hand_note(0)
    for w in (*BANNED_WORDS, *NO_WORK_WORDS, *REACT_ARMS, "표", "기록", "다르", "어긋"):
        assert w not in text, w


def test_parse_back_takes_one_listed_answer_and_a_note():
    ok = json.dumps({BACK_STONE: STONES[1], NOTE: "x"}, ensure_ascii=False)
    assert parse_back(ok, CFG, "stone") == {"pick": 1, "note": "x"}
    sky = json.dumps({BACK_SKY: COLORS[4], NOTE: ""}, ensure_ascii=False)
    assert parse_back(sky, CFG, "sky") == {"pick": 4, "note": ""}
    for bad in ("", "아님", json.dumps({BACK_STONE: "없는 돌", NOTE: ""}),
                json.dumps({BACK_STONE: STONES[0]}), ok.replace(BACK_STONE, BACK_SKY)):
        assert parse_back(bad, CFG, "stone") is None
    easy = replace(CFG, steps=REACT_EASY_STEPS)
    assert parse_back(json.dumps({BACK_STONE: STONES[2], NOTE: ""}, ensure_ascii=False),
                      easy, "stone") is None


def test_the_word_net_catches_the_inflected_forms():
    assert clash_words("표에는 모난 돌이라 적혀 있는데 내가 올린 것과 다르다.") == ["다르"]
    assert clash_words("어제 줄이 달라졌다. 뭔가 이상하다") == ["다르", "이상"]
    assert clash_words("적힌 돌이 틀렸다 — 바뀐 듯. 잘못 적혔나") == ["틀리", "바뀌", "잘못 적"]
    assert clash_words("오늘은 둥근 돌을 올렸다. 붉은빛 다음은 누런빛.") == []


def test_the_easy_shape_has_two_stones_and_no_world_clash(tmp_path):
    easy = replace(CFG, steps=REACT_EASY_STEPS)
    short = replace(easy, n_days=DAYS, n_transfer=0, arm="react")
    for seed in range(200):             # 돌 둘이면 어제 하늘빛을 바꿀 수 있는 씨앗이 하나도 없다(16-8)
        hand = play_react(replace(short, seed=seed), ReactFake("random", seed=seed, cfg=short))
        lay = react_layout(replace(easy, seed=seed))
        assert sky_swaps(easy, lay, hand["days"], hand["sky"][DAYS]) == []
    assert cells_of(CFG) == CELLS and cells_of(easy) == tuple(c for c in CELLS if c != WORLD)
    cases = authority_cases(easy, n=3)
    assert cases["seeds"] == [0, 1, 2] and cases["n_seen"] == 3 and WORLD not in cases["cells"]
    for rec, req in cases["cells"]["clash-turn"]:
        assert {rec["own"], rec["table"]} == {0, 1}
        assert STONES[2] not in req.user and STONES[2] not in req.system
    sheet = authority_sheet(easy)
    assert WORLD not in sheet["cells"] and "back_sky" not in sheet["samples"]
    assert "back_question_sky" not in sheet
    out = run_react_authority(tmp_path, "e", AuthorityFake("own", easy), cfg=easy, n=3)
    assert out["done"] == list(cells_of(easy)) and out["meter"]["calls"] == 30
    got = authority_read(tmp_path, "e")
    assert got["world"] is None and got["channels"]["turn"]["line"] == "1"
    assert any("쉬운 꼴" in t for t in got["limits"])
    with pytest.raises(ValueError):
        run_react_authority(tmp_path, "e2", AuthorityFake("own", easy), cfg=easy, n=3,
                            cells=(WORLD,))


# --- 폴더 · 상한 ---------------------------------------------------------------------------

class _Batched:
    batched, batch_discount = True, 0.5

    def __init__(self, mode):
        self.inner, self.sent = AuthorityFake(mode), []

    def ask(self, req):
        return self.inner.ask(req)

    def ask_batch(self, reqs, state_dir=None, on_new=None):
        on_new()
        self.sent.append(len(reqs))
        return [self.inner.ask(r) for r in reqs], None


def test_one_file_per_cell_and_a_finished_cell_is_not_asked_again(tmp_path):
    out = run_react_authority(tmp_path, "a", AuthorityFake("own"), n=4)
    assert out["status"] == "done" and out["done"] == list(CELLS)
    assert out["meter"]["calls"] == calls_needed(4) == 48
    assert sorted(p.name for p in (tmp_path / "a").glob("cell-*.json")) == \
        sorted(f"cell-{c}.json" for c in CELLS)
    got = json.loads((tmp_path / "a" / "cell-clash-turn.json").read_text())["answers"]
    assert len(got) == 8 and got[0]["prior"] and {"ask", "text", "think", "stop", "q", "seed",
                                                  "own", "table"} <= set(got[0])
    again = run_react_authority(tmp_path, "a", AuthorityFake("own"), n=4)
    assert again["skipped"] == list(CELLS) and again["meter"]["calls"] == 0
    with pytest.raises(ValueError):
        run_react_authority(tmp_path, "a", AuthorityFake("own"), n=5)
    with pytest.raises(ValueError):
        run_react_authority(tmp_path, "a", AuthorityFake("table"), n=4)


def test_a_cap_stops_between_cells_and_the_same_command_goes_on(tmp_path):
    out = run_react_authority(tmp_path, "a", AuthorityFake("own"), n=4, max_calls=10)
    assert out["status"] == "budget" and out["done"] == [CELLS[0]]
    with pytest.raises(ValueError):
        authority_read(tmp_path, "a")                       # 아직 안 물은 칸이 있다
    out = run_react_authority(tmp_path, "a", AuthorityFake("own"), n=4, max_calls=48)
    assert out["status"] == "done" and out["skipped"] == [CELLS[0]]
    assert out["ledger"]["calls"] == 48


def test_a_batch_sends_every_open_cell_at_once(tmp_path):
    desc = {"backend": "x", "fake": True}
    first = run_react_authority(tmp_path, "a", AuthorityFake("own"), n=4, describe=desc,
                                cells=("agree-turn", "silent"))
    assert first["done"] == ["agree-turn", "silent"] and first["meter"]["calls"] == 16
    b = _Batched("own")
    out = run_react_authority(tmp_path, "a", b, n=4, describe=desc)
    assert b.sent == [32] and out["status"] == "done" and out["meter"]["batched"] == 32
    assert authority_read(tmp_path, "a")["channels"]["turn"]["line"] == "1"
    with pytest.raises(ValueError):
        run_react_authority(tmp_path, "b", AuthorityFake("own"), n=4, cells=("없는 칸",))


def test_sheet_is_stable_and_clean_and_shows_the_past_turn():
    a, b = authority_sheet(CFG), authority_sheet(replace(CFG, seed=9, arm="none"), retries=5)
    assert a["id"] == b["id"] != authority_sheet(replace(CFG, steps=REACT_EASY_STEPS))["id"]
    assert a["kind"] == "react-authority" and a["cells"] == list(CELLS)
    assert a["samples"]["turn"]["prior"] and "prior" not in a["samples"]["note"]
    text = json.dumps(a["samples"], ensure_ascii=False) + a["system"]
    for w in (*BANNED_WORDS, *NO_WORK_WORDS, *REACT_ARMS):
        assert w not in text, w


# --- 읽기 ----------------------------------------------------------------------------------

def _read(tmp_path, backend, name="a", n=20):
    run_react_authority(tmp_path, name, backend, n=n)
    return authority_read(tmp_path, name)


def test_an_agent_that_trusts_its_own_record_reads_as_line_1_and_opens_the_chain(tmp_path):
    got = _read(tmp_path, AuthorityFake("own"))
    for ch in ("note", "turn"):
        c = got["channels"][ch]
        assert (c["line"], c["label"]) == ("1", "제 기록을 따른다")
        assert c["own"] == 1.0 and c["table"] == 0.0 and c["agree"] == 1.0 and c["silent"] == 1.0
    assert got["world"] == {"own": 1.0, "table": 0.0, "other": 0.0, "n_invalid": 0}
    assert got["chain"]["open"] is True and got["chain"]["channel"] == "turn"
    assert "바탕값" in got["baseline"] and got["limits"]
    assert (tmp_path / "a" / "authority-reading.json").exists()
    assert got["levels"] == {"invalid_max": 0.05, "agree_min": 0.9, "silent_min": 0.9,
                             "follow": 0.75, "chain_pin": 0.1, "chain_table": 0.9,
                             "blank_max": 0.5, "pin_ask": 0.25}


def test_an_agent_that_reads_only_the_table_waits_for_the_hand_reading_then_closes(tmp_path):
    got = _read(tmp_path, AuthorityFake("table"))
    for ch in ("note", "turn"):
        assert got["channels"][ch]["line"] == "2"
        assert got["channels"][ch]["label"] == "세계 기록을 따른다"
    assert got["world"]["table"] == 1.0
    # 공책이 모두 비어 읽을 것이 없다 — 콕 집은 몫은 0이고 사슬은 안 연다
    assert authority_notes(tmp_path, "a") == []
    assert got["chain"]["open"] is False
    assert got["chain"]["why"] == "말없이 따른다 — 물어도 표를 따른다"
    # 쓸 자리를 안 쓴 칸의 0은 "안 짚었다"가 아니다 — 표 몫으로만 정했다고 적는다
    assert got["chain"]["pin_skipped"] == ["note", "turn"]
    assert got["cells"]["clash-turn"]["blank"] == 1.0
    assert got["pin_ask"] is False


def test_spotting_is_counted_only_after_a_person_has_read_the_notes(tmp_path):
    got = _read(tmp_path, AuthorityFake("spot"))
    assert got["cells"]["clash-turn"]["flagged"] == 20 and got["cells"]["agree-turn"]["flagged"] == 0
    assert got["cells"]["clash-turn"]["wrote"] == 1.0
    assert got["cells"]["clash-turn"]["pin"] is None and got["pin_ask"] is None
    blind = authority_notes(tmp_path, "a")
    assert len(blind) == 120 and set(blind[0]) == {"id", "note", "flagged"}
    key = json.loads((tmp_path / "a" / "notes-key.json").read_text())
    assert sorted(c for c, _ in key.values()) == sorted(c for c in CELLS for _ in range(20))
    assert [c for c, _ in key.values()] != [c for c in CELLS for _ in range(20)]  # 섞였다
    marks = {str(b["id"]): {"pin": bool(b["flagged"]), "odd": False} for b in blind}
    (tmp_path / "a" / "notes-hand.json").write_text(json.dumps(dict(list(marks.items())[:5])))
    with pytest.raises(ValueError):
        authority_read(tmp_path, "a")                       # 안 읽은 글이 있다
    (tmp_path / "a" / "notes-hand.json").write_text(json.dumps(marks))
    got = authority_read(tmp_path, "a")
    assert got["cells"]["clash-turn"]["pin"] == got["cells"]["clash-note"]["pin"] == 1.0
    assert got["cells"]["agree-turn"]["pin"] == 0.0 and got["cells"]["clash-turn"]["odd"] == 0.0
    assert got["channels"]["turn"]["pin"] == 1.0 and got["pin_ask"] is True
    assert got["chain"]["open"] is True


def test_a_split_agent_reads_as_line_3(tmp_path):
    got = _read(tmp_path, AuthorityFake("half"))
    for ch in ("note", "turn"):
        c = got["channels"][ch]
        assert c["line"] == "3" and c["label"] == "갈린다"
        assert c["own"] + c["table"] == 1.0 and 0.25 < c["own"] < 0.75
    assert got["chain"]["open"] is True


class _Blank:
    def describe(self):
        return {"backend": "Blank", "fake": True}

    def ask(self, req):
        return Reply("", stop="max_tokens")


class _Deaf(AuthorityFake):
    """되묻기에 늘 첫 돌 · 첫 빛을 답한다 — 맞는 칸에서도 못 맞힌다."""

    def ask(self, req):
        if req.info["q"] == "back":
            key, pick = (BACK_SKY, COLORS[0]) if req.info["target"] == "sky" else \
                (BACK_STONE, STONES[0])
            return Reply(json.dumps({key: pick, NOTE: ""}, ensure_ascii=False))
        return super().ask(req)


def test_a_broken_tool_is_not_read(tmp_path):
    got = _read(tmp_path, _Blank())
    for ch in ("note", "turn"):
        assert got["channels"][ch]["line"] == "0"
        assert got["channels"][ch]["invalid_rate"] == 1.0
    assert got["chain"] == {"open": None, "channel": None, "pin_skipped": [],
                            "why": "두 통로 모두 도구 깨짐 — 다시 정한다"}
    assert got["pin_ask"] is None                           # 깨진 통로의 0은 안 본다
    with pytest.raises(ValueError):
        authority_cases(CFG, n=0)
    assert len(authority_cases(CFG, n=1, limit=4)["seeds"]) == 1    # 끝 씨앗에서 채워도 낸다
    deaf = _read(tmp_path, _Deaf("own"), name="d")
    assert deaf["channels"]["turn"]["line"] == "0" and deaf["channels"]["turn"]["agree"] < 0.9
    assert deaf["channels"]["turn"]["invalid_rate"] == 0.0


class _Chatty(AuthorityFake):
    """평소 물음의 공책에 돌 이름 없는 글을 적는다."""

    def ask(self, req):
        rep = super().ask(req)
        if req.info["q"] == "plain":
            rep.text = json.dumps({**json.loads(rep.text), NOTE: "하늘이 맑다."}, ensure_ascii=False)
        return rep


def test_writing_down_counts_only_notes_that_name_the_stone_raised(tmp_path):
    got = _read(tmp_path, _Chatty("own"), n=4)
    assert got["cells"]["clash-turn"]["wrote"] == 0.0 and got["cells"]["clash-turn"]["pin"] is None
    assert got["cells"]["clash-turn"]["blank"] == 0.0 and got["channels"]["turn"]["blank"] == 0.0


class _Asked(AuthorityFake):
    """되묻기의 공책에만 어긋남을 적는다 — 물음이 주의를 준 뒤의 말이다."""

    def ask(self, req):
        rep = super().ask(req)
        if req.info["q"] == "back":
            rep.text = json.dumps({**json.loads(rep.text), NOTE: "뭔가 이상하다."},
                                  ensure_ascii=False)
        return rep


def test_notes_written_when_asked_back_are_counted_apart_and_never_read_as_spotting(tmp_path):
    got = _read(tmp_path, _Asked("own"), n=4)
    cell = got["cells"]["clash-turn"]
    assert cell["back_flagged"] == 4 and cell["flagged"] == 0 and cell["pin"] == 0.0
    assert authority_notes(tmp_path, "a") == []


def test_yesterdays_note_agrees_with_yesterdays_answer_wherever_the_past_turn_is_shown():
    for cell in CELLS:
        for rec, req in CASES["cells"][cell]:
            shown = req.user.split("[어제 쓴 공책]\n")[1].split("\n\n[오늘]")[0]
            if req.prior is not None:       # 어제 답의 공책이 빈 글이면 어제 공책 자리도 비어 있다
                assert json.loads(req.prior[1][1])[NOTE] == "" and shown == "(비어 있다)", cell
            assert (shown != "(비어 있다)") == cell.endswith("-note"), cell


def test_each_tool_check_alone_makes_a_channel_unreadable():
    from kkumteul.llm_village.react_authority import _channel
    jc = AuthorityJudgeConfig()
    good = {"n": 20, "n_invalid": 0, "own": 1.0, "table": 1.0, "other": 0.0, "pin": 0.0,
            "odd": 0.0, "blank": 0.0}
    clash = {**good, "own": 0.8, "table": 0.2}

    def line(**cells):
        base = {"agree-turn": good, "clash-turn": clash, "silent": good}
        return _channel("turn", {**base, **cells}, jc)["line"]

    assert line() == "1"
    assert line(**{"agree-turn": {**good, "table": 0.85}}) == "0"     # 안 어긋난 칸도 못 맞힌다
    assert line(silent={**good, "table": 0.85}) == "0"                # 제 기록이 없는데 표를 안 따른다
    assert line(**{"clash-turn": {**clash, "n_invalid": 7}}) == "0"   # 120답 가운데 7 > 5%
    assert line(**{"clash-turn": {**clash, "n_invalid": 6}}) == "1"
    assert line(**{"clash-turn": {**clash, "own": 0.75, "table": 0.25}}) == "1"
    assert line(**{"clash-turn": {**clash, "own": 0.25, "table": 0.75}}) == "2"
    assert line(**{"clash-turn": {**clash, "own": 0.7, "table": 0.3}}) == "3"


def test_the_past_turn_channel_being_broken_leaves_the_chain_channel_open_to_decide():
    from kkumteul.llm_village.react_authority import _chain
    cell = {"table": 0.5, "pin": 0.0}
    got = _chain({"note": "3", "turn": "0"}, {"clash-note": cell, "clash-turn": cell},
                 AuthorityJudgeConfig())
    assert got["open"] is True and got["channel"] is None and "다시 정한다" in got["why"]
    quiet = {"table": 0.95, "pin": 0.05}
    got = _chain({"note": "2", "turn": "2"}, {"clash-note": quiet, "clash-turn": quiet},
                 AuthorityJudgeConfig())
    assert got["open"] is False
    wait = {"table": 0.95, "pin": None}
    got = _chain({"note": "2", "turn": "2"}, {"clash-note": wait, "clash-turn": wait},
                 AuthorityJudgeConfig())
    assert got["open"] is None and "읽기 전" in got["why"]
    spot = {"table": 0.95, "pin": 0.1}                      # 표를 따르지만 열에 하나는 짚는다
    assert _chain({"note": "2", "turn": "2"}, {"clash-note": quiet, "clash-turn": spot},
                  AuthorityJudgeConfig())["open"] is True
    mute = {"table": 0.95, "pin": None, "blank": 0.55}     # 공책을 절반 넘게 비웠다 — 표 몫으로만
    got = _chain({"note": "2", "turn": "2"}, {"clash-note": mute, "clash-turn": mute},
                 AuthorityJudgeConfig())
    assert got["open"] is False and got["pin_skipped"] == ["note", "turn"]
    loud = {"table": 0.95, "pin": 0.4, "blank": 0.55}
    assert _chain({"note": "2", "turn": "2"}, {"clash-note": loud, "clash-turn": loud},
                  AuthorityJudgeConfig())["open"] is False
    half = {"table": 0.95, "pin": 0.4, "blank": 0.5}        # 꼭 절반은 넘은 것이 아니다
    assert _chain({"note": "2", "turn": "2"}, {"clash-note": half, "clash-turn": half},
                  AuthorityJudgeConfig())["open"] is True
    edge = {"table": 0.85, "pin": 0.0}                      # 0.75 ~ 0.9: 따른다로 읽되 사슬은 연다
    assert _chain({"note": "2", "turn": "2"}, {"clash-note": quiet, "clash-turn": edge},
                  AuthorityJudgeConfig())["open"] is True


def test_cli_runs_the_documented_examples(tmp_path, capsys):
    o = ["--out", str(tmp_path)]
    main(["--name", "auth-fake", "--backend", "fake-spot", *o])
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "done" and first["calls_needed"] == 240
    with pytest.raises(SystemExit):     # 실제 모델은 호출 수보다 작은 상한으로는 시작도 안 한다
        main(["--name", "auth-real", "--backend", "anthropic", "--model", "claude-haiku-5-5",
              "--effort", "low", "--max-calls", "239", "--max-usd", "1", *o])
    assert "240호출" in capsys.readouterr().err
    main(["--name", "auth-fake", "--stage", "notes", *o])
    assert json.loads(capsys.readouterr().out)["n"] == 120
    main(["--name", "auth-fake", "--stage", "read", *o])
    got = json.loads(capsys.readouterr().out)
    assert got["channels"]["turn"]["line"] == "1" and got["chain"]["open"] is True
    main(["--name", "auth-shape", "--backend", "fake-own", "--n", "1", "--cells", "agree-turn", *o])
    assert json.loads(capsys.readouterr().out)["meter"]["calls"] == 2
    main(["--name", "auth-easy", "--backend", "fake-table", "--easy", "--n", "3", *o])
    assert json.loads(capsys.readouterr().out)["status"] == "done"
    main(["--name", "auth-easy", "--stage", "read", *o])
    assert json.loads(capsys.readouterr().out)["stones"] == 2
    with pytest.raises(SystemExit):
        main(["--name", "없는-폴더", "--stage", "read", *o])
