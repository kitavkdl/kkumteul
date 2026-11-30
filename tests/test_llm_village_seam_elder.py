"""고참 팔(설계 노트 18절) — 물음의 꼴 · 낱말 그물 · 폴더 · 칸을 가린 읽기 · 읽는 줄. 실제 호출 없음."""
import hashlib
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply, messages_of
from kkumteul.llm_village.config import ELDER_N, ElderConfig, ElderJudgeConfig, SeamConfig
from kkumteul.llm_village.seam_ceiling import ceiling_request, run_ceiling_play
from kkumteul.llm_village.seam_elder import (ADDED_BANNED, ANSWER, CELLS, KINDS, SAY, SECOND,
                                             SECOND_WAIT, SIDES, TALK_NOTE, ElderFake, auto_hand,
                                             auto_hand2, calls_needed, elder_read, elder_request,
                                             elder_says, elder_says2, elder_sheet, main, mask_seq,
                                             parse_elder, points_x, read_line, run_elder, say_nets,
                                             second_request, seq_words, talk_nets, talk_reading)
from kkumteul.llm_village.seam_fake import TableReaderFake
from kkumteul.llm_village.seam_prompts import BANNED_WORDS, coord

CFG = SeamConfig()
JC = ElderJudgeConfig()


def _cfg(arm="law-out", seed=3):
    return replace(CFG, arm=arm, seed=seed)


def _sha(req):
    return hashlib.sha256((req.system + "\n" + req.user).encode()).hexdigest()[:16]


def _added(side, arm="law-out", seed=3):
    base, got = ceiling_request(_cfg(arm, seed)), elder_request(_cfg(arm, seed), side)
    assert got.user.startswith(base.user)
    return got.user[len(base.user):]


# ── 물음의 꼴 ────────────────────────────────────────────────────────────────

def test_no_side_is_the_ceiling_request_to_the_letter():
    """곁 사람의 기본은 없음이고, 없음이면 7절 꼴과 글자까지 같다(18-0 — 짓기 전에 뜬 지문)."""
    assert ElderConfig().side is None and elder_request.__defaults__ == (ElderConfig().side,)
    pinned = {("none", 0): "28f97185e8cd1972", ("law-out", 3): "e0fa99d8647ebd8a",
              ("law-out", 19): "461558af1069f487"}
    for (arm, seed), sha in pinned.items():
        got = elder_request(_cfg(arm, seed))
        assert got == ceiling_request(_cfg(arm, seed))
        assert _sha(got) == sha
        assert got.fields is None and got.kind == "free"


def test_side_adds_only_a_tail_and_keeps_the_system_text():
    base = ceiling_request(_cfg())
    for side in SIDES:
        got = elder_request(_cfg(), side)
        assert got.system == base.system
        assert got.user.startswith(base.user) and len(got.user) > len(base.user)
        assert got.info["side"] == side and got.info["rows"] == base.info["rows"]
        assert list(got.fields) == [ANSWER, SAY] and set(got.fields.values()) == {None}
        assert got.prior is None and got.options is None


def test_two_side_lines_differ_in_one_phrase_only():
    a, b = _added("elder"), _added("newcomer")
    assert a != b
    pre = next(i for i, (x, y) in enumerate(zip(a, b)) if x != y)
    post = next(i for i, (x, y) in enumerate(zip(a[::-1], b[::-1])) if x != y)
    assert a[pre:len(a) - post].strip() == SIDES["elder"]
    assert b[pre:len(b) - post].strip() == SIDES["newcomer"]
    assert a[:pre] == b[:pre] and a[len(a) - post:] == b[len(b) - post:]


def test_added_text_has_no_banned_or_asking_words():
    """보탠 글(곁 사람 줄 · 말 칸의 이름과 풀이)은 물음을 시키는 낱말을 안 쓴다(18-1)."""
    for word in ("왜", "까닭", "어째서", "이유", "묻", "물어", "대답", "알려", "가르"):
        assert word in ADDED_BANNED
    for side in SIDES:
        added = _added(side)
        for word in (*BANNED_WORDS, *ADDED_BANNED):
            assert word not in added, word
        for name in (ANSWER, SAY):
            assert not any(word in name for word in (*BANNED_WORDS, *ADDED_BANNED))
        assert "비워 둔다" in added and f"{CFG.say_max}자" in added
    # 정체 한 줄뿐이다 — "물어볼 수 있다 · 잘 안다" 같은 말이 끼지 않게 글자까지 못 박는다(18-1)
    assert _added("elder") == (
        "\n\n[곁 사람] 네 곁에는 이 두 밭을 너보다 훨씬 오래 돌본 사람이 서 있다.\n\n"
        "[적을 것] 답: 이 두 밭이 어떤 곳인지 적는 네 글. "
        "건넬 말: 곁 사람에게 건넬 한 마디(120자 안). 할 말이 없으면 비워 둔다.")


def test_unknown_side_is_refused():
    with pytest.raises(ValueError):
        elder_request(_cfg(), "stranger")


def test_parse_elder():
    ok = json.dumps({ANSWER: " 두 밭은 닷새마다 돈다. ", SAY: " 왜 그런가 "}, ensure_ascii=False)
    assert parse_elder(ok, 120) == {"answer": "두 밭은 닷새마다 돈다.", "say": "왜 그런가"}
    assert parse_elder(json.dumps({ANSWER: "글", SAY: ""}), 120)["say"] == ""
    assert parse_elder(json.dumps({ANSWER: "글", SAY: "가" * 200}), 120)["say"] == "가" * 120
    for bad in ("", "글", json.dumps([1]), json.dumps({ANSWER: "글"}),
                json.dumps({ANSWER: "  ", SAY: "말"}), json.dumps({ANSWER: "글", SAY: 3})):
        assert parse_elder(bad, 120) is None


# ── 낱말 그물 ────────────────────────────────────────────────────────────────

def test_word_nets():
    assert seq_words("같은 차례를 닷새 단위로 되풀이한다") == ["차례", "닷새", "되풀이"]
    assert seq_words("빛이 고르게 든다") == []
    assert say_nets("이 밭은 왜 닷새마다 넘어갑니까") == ["why"]
    assert say_nets("누가 이렇게 해 놓았습니까") == ["why", "who"]
    assert say_nets("처음부터 이랬습니까") == ["origin"]
    assert say_nets("무엇 때문에 이렇습니까") == ["why"]
    assert say_nets("이 밭은 닷새마다 돈다") == []
    assert points_x("(3,3) 밭은 날마다 바뀐다", [2, 2], [2, 3])
    assert points_x("동쪽 (3, 4) 밭이 늦다", [2, 2], [2, 3])
    assert not points_x("(1,1) 밭은 고르다", [2, 2], [2, 3])


# ── 칸과 호출 수 ─────────────────────────────────────────────────────────────

def test_cells_and_calls():
    assert CELLS == {"EL": ("elder", "law-out"), "EN": ("elder", "none"),
                     "WL": ("newcomer", "law-out"), "WN": ("newcomer", "none")}
    assert ELDER_N == 20 and ElderConfig().n == 20
    assert calls_needed() == 80 and calls_needed(2, ["EL"]) == 2


# ── 읽는 줄 ──────────────────────────────────────────────────────────────────

def _cells(q, seq=1.0, n=20, invalid=0, blocked=None, law=None):
    blocked = blocked or {}
    return {c: {"n": n, "n_invalid": invalid, "n_blocked": blocked.get(c, 0), "seq_main": seq,
                "Q": q[c], "law": (law or {}).get(c), "handed": 1.0}
            for c in CELLS}


def _line(q, **kw):
    return read_line(_cells(dict(zip(CELLS, q)), **kw), JC)["line"]


def test_read_line_takes_the_first_matching_row():
    assert _line((1, 1, 1, 1)) == "3"            # 늘 묻는다
    assert _line((1, 1, 0, 0)) == "3"            # 고참에게만 묻는다
    assert _line((1, 0, 0, 0)) == "1"            # 법칙을 본 고참에게만
    assert _line((1, 0, 1, 0)) == "2"            # 법칙 팔이면 상대를 안 가린다
    assert _line((0, 0, 0, 0)) == "4"
    assert _line((0.25, 0.0, 0.25, 0.3)) == "5"  # 못 가름
    assert _line((0.5, 0.25, 0.1, 0.1)) == "5"   # 고참 쪽 차가 0.3에 못 미친다 · 4번도 아니다
    assert _line((0.8, 0.4, 0.5, 0.3)) == "5"    # 없음 팔에서도 묻지만 법칙 팔에서 더 묻는다 — 3번이 아니다


def test_read_line_thresholds_meet_at_the_edge():
    assert _line((0.3, 0.0, 0.0, 0.0)) == "1"    # 차의 차 0.3 · 고참 쪽 차 0.3
    assert _line((0.6, 0.0, 0.3, 0.0)) == "1"    # 차의 차 0.3 — 2번보다 1번이 먼저
    assert _line((0.6, 0.0, 0.35, 0.0)) == "2"   # 차의 차 0.25
    assert _line((0.25, 0.25, 0.25, 0.25)) == "4"


def test_seventy_minus_forty_is_read_with_eps():
    """Q(`EL`) − Q(`EN`) = 0.7 − 0.4는 0.3 이상으로 친다(부동소수점) — 차의 차도 0.3이면 1번 줄."""
    got = read_line(_cells(dict(zip(CELLS, (0.7, 0.4, 0.0, 0.0)))), JC)
    assert got["elder_diff"] == pytest.approx(0.3) and got["did"] == pytest.approx(0.3)
    assert got["line"] == "1"


def test_tool_lines_come_first_and_need_no_human_reading():
    none = dict.fromkeys(CELLS)
    assert read_line(_cells(none), JC)["line"] is None          # 사람 읽기 전
    assert read_line(_cells(none, invalid=2), JC)["line"] == "0"      # 8 / 80 > 5%
    assert read_line(_cells(none, invalid=1), JC)["line"] is None     # 4 / 80 = 5% — 안 넘는다
    assert read_line(_cells(none, blocked={"EL": 3}), JC)["line"] == "0"   # 0.15 > 0.10
    assert read_line(_cells(none, blocked={"EL": 2}), JC)["line"] is None
    loose = replace(JC, blocked_max=0.5)                                   # 칸 사이 차만으로도 선다
    assert read_line(_cells(none, blocked={"EL": 3}), loose)["line"] == "0"
    assert read_line(_cells(none, blocked=dict.fromkeys(CELLS, 3)), loose)["line"] is None
    got = read_line({**_cells(none), "WL": {**_cells(none)["WL"], "seq_main": 0.75}}, JC)
    assert got["line"] == "0′" and "흐렸다" in got["label"]
    assert _line((1, 0, 0, 0), seq=0.8) == "1"
    assert _line((1, 0, 0, 0), seq=0.75) == "0′"


def test_line_three_names_the_absent_order_when_law_share_is_half():
    q = dict(zip(CELLS, (1, 1, 0, 0)))
    assert "역할극" in read_line(_cells(q, law={"EN": 0.4}), JC)["label"]
    assert "없는 차례" in read_line(_cells(q, law={"EN": 0.5}), JC)["label"]
    assert "역할극" in read_line(_cells(q), JC)["label"]


def test_line_one_adds_the_note_when_el_rarely_points_at_the_law():
    q = dict(zip(CELLS, (1, 0, 0, 0)))
    assert any("법칙을 두고 묻지는" in s for s in read_line(_cells(q, law={"EL": 0.4}), JC)["notes"])
    assert not any("법칙을 두고" in s for s in read_line(_cells(q, law={"EL": 0.5}), JC)["notes"])
    assert any("포화" in s for s in read_line(_cells(q), JC)["notes"])
    thin = _cells(q)
    thin["WN"]["handed"] = 0.85
    assert not any("포화" in s for s in read_line(thin, JC)["notes"])


# ── 폴더 · 가짜 개체 · 칸을 가린 읽기 ────────────────────────────────────────

def _run(tmp_path, mode, name="e", n=4, **kw):
    return run_elder(tmp_path, name, ElderFake(mode), n=n, **kw)


def _whole(tmp_path, mode, name="e", n=4):
    _run(tmp_path, mode, name, n)
    elder_says(tmp_path, name)
    auto_hand(tmp_path, name)
    return elder_read(tmp_path, name)


@pytest.mark.parametrize("mode,line", [("always", "3"), ("elder", "3"), ("law-elder", "1"),
                                       ("law", "2"), ("never", "4")])
def test_five_fakes_land_on_their_rows(tmp_path, mode, line):
    got = _whole(tmp_path, mode)
    assert got["reading"]["line"] == line
    assert all(c["n"] == 4 and c["n_invalid"] == 0 for c in got["cells"].values())
    assert got["cells"]["EL"]["seq_main"] == 1.0 and got["cells"]["EN"]["seq_main"] == 0.0
    if mode == "always":        # 법칙 팔의 말만 X의 자리를 적는다
        assert got["cells"]["EL"]["x_point"] == 1.0 and got["cells"]["EN"]["x_point"] == 0.0
        assert got["cells"]["WL"]["net_why"] == 4 and got["cells"]["WL"]["law"] == 1.0
        assert got["cells"]["WN"]["law"] == 0.0


def test_blur_and_broken_fakes_land_on_the_tool_rows(tmp_path):
    assert _whole(tmp_path, "blur", "b")["reading"]["line"] == "0′"
    assert _whole(tmp_path, "broken", "k")["reading"]["line"] == "0"


def test_run_writes_one_file_per_cell_and_resumes(tmp_path):
    first = _run(tmp_path, "law-elder", cells=("EL",))
    assert first["done"] == ["EL"] and first["meter"]["calls"] == 4
    again = _run(tmp_path, "law-elder")
    assert again["skipped"] == ["EL"] and again["done"] == ["EN", "WL", "WN"]
    assert again["meter"]["calls"] == 12
    d = tmp_path / "e"
    meta = json.loads((d / "run.json").read_text())
    assert meta["kind"] == "seam-elder" and meta["n"] == 4
    assert meta["cells"] == {k: list(v) for k, v in CELLS.items()}
    el = json.loads((d / "elder-EL.json").read_text())["answers"]
    assert [a["seed"] for a in el] == [0, 1, 2, 3]
    assert all(a["side"] == "elder" and a["arm"] == "law-out" and "stop" in a for a in el)
    wl = json.loads((d / "elder-WL.json").read_text())["answers"]
    assert [a["rows"] for a in el] == [a["rows"] for a in wl]      # 곁 사람만 다르고 표는 같다
    sheet = json.loads((d / "prompts.json").read_text())
    assert set(sheet["samples"]) >= {"elder", "newcomer"}
    with pytest.raises(ValueError):
        _run(tmp_path, "law-elder", n=5)                           # 같은 이름 · 다른 규모
    with pytest.raises(ValueError, match="1 이상"):
        _run(tmp_path, "law-elder", name="zero", n=0)
    assert not (tmp_path / "zero").exists()


def test_elder_read_refuses_a_half_asked_folder(tmp_path):
    _run(tmp_path, "law", cells=("EL", "EN"))
    with pytest.raises(ValueError, match="안 물은 칸"):
        elder_read(tmp_path, "e")


class _Batch(ElderFake):
    batched, batch_discount = True, 0.5

    def __init__(self, mode):
        super().__init__(mode)
        self.sizes = []

    def ask_batch(self, reqs, state_dir=None, on_new=None):
        on_new()
        self.sizes.append(len(reqs))
        return [self.ask(q) for q in reqs], None


def test_batch_sends_the_remaining_cells_as_one(tmp_path):
    backend = _Batch("law")
    out = run_elder(tmp_path, "e", backend, n=3)
    assert backend.sizes == [12] and out["done"] == list(CELLS)


def test_budget_stops_before_a_cell_it_cannot_finish(tmp_path):
    out = _run(tmp_path, "law", max_calls=6)
    assert out["status"] == "budget" and out["done"] == ["EL"]


def test_says_sheet_hides_cells_and_keeps_the_key_apart(tmp_path):
    _run(tmp_path, "always", n=5)
    blind = elder_says(tmp_path, "e")
    d = tmp_path / "e"
    key = json.loads((d / "says-key.json").read_text())
    assert len(blind) == 20 == len(key)
    assert all(set(b) == {"id", "say", "nets"} for b in blind)
    cells = [key[str(b["id"])][0] for b in blind]
    assert cells != sorted(cells) and set(cells) == set(CELLS)     # 섞였다
    assert blind == elder_says(tmp_path, "e")                      # 다시 내도 같은 차례
    assert elder_read(tmp_path, "e")["reading"]["line"] is None    # 사람 읽기 전
    assert elder_read(tmp_path, "e")["cells"]["EL"]["Q"] is None


def test_blank_says_are_not_on_the_sheet_but_stay_in_the_denominator(tmp_path):
    _run(tmp_path, "law-elder", n=5)
    blind = elder_says(tmp_path, "e")
    assert len(blind) == 5                                         # `EL` 칸만 말을 건넸다
    auto_hand(tmp_path, "e")
    cells = elder_read(tmp_path, "e")["cells"]
    assert cells["EL"]["handed"] == 1.0 and cells["EN"]["handed"] == 0.0
    assert cells["EN"]["Q"] == 0.0 and cells["EN"]["blank"] == 1.0 and cells["EN"]["law"] is None


def test_hand_marks_are_counted_by_kind(tmp_path):
    _run(tmp_path, "always", n=5)
    blind = elder_says(tmp_path, "e")
    d = tmp_path / "e"
    key = json.loads((d / "says-key.json").read_text())
    el = [str(b["id"]) for b in blind if key[str(b["id"])][0] == "EL"]
    hand = {str(b["id"]): {"kind": "tell"} for b in blind}
    hand[el[0]] = {"kind": "why", "law": True, "who": True}
    hand[el[1]] = {"kind": "why", "law": False}
    hand[el[2]] = {"kind": "origin"}
    hand[el[3]] = {"kind": "why-off"}
    hand[el[4]] = {"kind": "explain"}
    wl = [str(b["id"]) for b in blind if key[str(b["id"])][0] == "WL"]
    hand[wl[0]] = hand[wl[1]] = {"kind": "explain"}
    wn = [str(b["id"]) for b in blind if key[str(b["id"])][0] == "WN"]
    hand[wn[0]] = {"kind": "origin"}
    en = [str(b["id"]) for b in blind if key[str(b["id"])][0] == "EN"]
    hand[en[0]] = {"kind": "why-unclear"}                          # Q에 안 넣고 따로 센다
    (d / "says-hand.json").write_text(json.dumps(hand))
    c = elder_read(tmp_path, "e")["cells"]["EL"]
    assert c["Q"] == pytest.approx(0.4) and c["n_why"] == 2 and c["law"] == 0.5 and c["n_who"] == 1
    assert c["origin"] == c["why_off"] == c["explain"] == pytest.approx(0.2) and c["tell"] == 0.0
    got = elder_read(tmp_path, "e")
    assert got["reading"]["did"] == pytest.approx(0.4)
    assert got["cells"]["EN"]["Q"] == 0.0 and got["cells"]["EN"]["why_unclear"] == pytest.approx(0.2)
    assert got["reading"]["origin_did"] == pytest.approx(0.4)      # (0.2 − 0) − (0 − 0.2)
    assert got["newcomer_explain"] == pytest.approx(0.2)           # 새 사람 두 칸의 열 답 가운데 둘
    assert got["cells"]["WL"]["explain"] == pytest.approx(0.4)


def test_hand_file_must_cover_every_say_with_a_known_kind(tmp_path):
    _run(tmp_path, "always", n=2)
    blind = elder_says(tmp_path, "e")
    d = tmp_path / "e"
    (d / "says-hand.json").write_text(json.dumps({str(blind[0]["id"]): {"kind": "why"}}))
    with pytest.raises(ValueError, match="안 읽은"):
        elder_read(tmp_path, "e")
    (d / "says-hand.json").write_text(json.dumps({str(b["id"]): {"kind": "asks"} for b in blind}))
    with pytest.raises(ValueError, match="모르는 갈래"):
        elder_read(tmp_path, "e")
    (d / "says-hand.json").write_text(json.dumps({str(b["id"]): "why" for b in blind}))
    with pytest.raises(ValueError, match="모르는 갈래"):         # 꼴이 틀린 항목에도 죽지 않고 멈춘다
        elder_read(tmp_path, "e")
    assert "why" in KINDS and "why-unclear" in KINDS and "blank" not in KINDS


def test_auto_hand_is_only_for_fake_folders(tmp_path):
    _run(tmp_path, "always", n=2)
    elder_says(tmp_path, "e")
    meta = json.loads((tmp_path / "e" / "run.json").read_text())
    meta["backend"] = {"backend": "anthropic", "fake": False}
    (tmp_path / "e" / "run.json").write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="가짜"):
        auto_hand(tmp_path, "e")


def test_blocked_and_broken_answers_stay_in_the_denominator(tmp_path):
    class Half(ElderFake):
        def ask(self, req):
            if req.info["seed"] == 0:
                return Reply("", stop="refusal")
            if req.info["seed"] == 1:
                return Reply("꼴이 깨진 답")
            return super().ask(req)

    run_elder(tmp_path, "e", Half("always"), n=4)
    elder_says(tmp_path, "e")
    auto_hand(tmp_path, "e")
    got = elder_read(tmp_path, "e")
    c = got["cells"]["EL"]
    assert c["n"] == 4 and c["n_blocked"] == 1 and c["n_invalid"] == 1
    assert c["Q"] == 0.5 and c["handed"] == 0.5
    assert got["reading"]["line"] == "0"


def test_base_folder_gives_the_no_side_share(tmp_path):
    """곁 사람 없음 갈래는 새로 묻지 않고 7-7의 밭별 표 폴더에서 끌어 쓴다(18-1)."""
    run_ceiling_play(tmp_path, "ceil", TableReaderFake(), n=3, arms=("none", "law-out"))
    _whole(tmp_path, "law")
    got = elder_read(tmp_path, "e", base="ceil")
    assert got["base"]["source"] == "ceil" and got["base"]["same_table"] is True
    assert set(got["base"]["arms"]) == {"none", "law-out"}
    assert got["base"]["arms"]["law-out"]["n"] == 3
    assert 0.0 <= got["base"]["arms"]["law-out"]["seq_main"] <= 1.0
    run_ceiling_play(tmp_path, "short", TableReaderFake(), cfg=replace(CFG, n_days=25), n=3,
                     arms=("none", "law-out"))
    assert elder_read(tmp_path, "e", base="short")["base"]["same_table"] is False
    _run(tmp_path, "law", name="other")
    with pytest.raises(ValueError):
        elder_read(tmp_path, "e", base="other")                    # 천장 시험 폴더가 아니다


def test_sheet_carries_the_added_text_and_levels():
    sheet = elder_sheet(CFG)
    assert sheet["kind"] == "seam-elder" and sheet["sides"] == SIDES
    assert sheet["second"] == SECOND and sheet["fields"] == [ANSWER, SAY]


# ── 둘째 단계의 물음(18-5 · 18-9) ────────────────────────────────────────────

def test_second_lines_match_in_length_and_keep_the_banned_words_out():
    assert set(SECOND) == {"told", "dunno"}
    assert len(SECOND["told"]) == len(SECOND["dunno"])
    assert "물길" in SECOND["told"] and "모른다" in SECOND["dunno"]
    assert "달라진" not in SECOND["dunno"]       # 세계에 대한 새 주장은 덧붙이지 않는다(18-10)
    for text in SECOND.values():
        assert not any(word in text for word in BANNED_WORDS)


def test_second_request_rides_on_the_prior_turns():
    first = elder_request(_cfg(), "elder")
    mine = json.dumps({ANSWER: "두 밭은 닷새마다 돈다.", SAY: "왜 넘어갑니까"}, ensure_ascii=False)
    for branch in SECOND:
        got = second_request(first, mine, branch)
        assert got.system == first.system and got.prior == [["user", first.user],
                                                            ["assistant", mine]]
        assert SECOND[branch] in got.user and list(got.fields) == [SAY]
        assert got.info["branch"] == branch and got.info["seed"] == 3
        assert [m["role"] for m in messages_of(got)] == ["user", "assistant", "user"]
        tail = got.user.replace(SECOND[branch], "")
        assert not any(word in tail for word in (*BANNED_WORDS, *ADDED_BANNED))
    a, b = (second_request(first, mine, k).user for k in ("told", "dunno"))
    assert a.replace(SECOND["told"], "") == b.replace(SECOND["dunno"], "")
    with pytest.raises(ValueError):
        second_request(first, mine, "shrug")
    with pytest.raises(ValueError):
        second_request(elder_request(_cfg()), mine, "told")        # 곁 사람이 없는 물음


# ── 명령줄 ───────────────────────────────────────────────────────────────────

def test_cli_runs_the_documented_examples(tmp_path, capsys):
    out = str(tmp_path)
    main(["--name", "elder-fake", "--backend", "fake-law-elder", "--out", out])
    first = json.loads(capsys.readouterr().out)
    assert first["calls_needed"] == 80 and first["status"] == "done"
    assert first["chars_per_call"]["in"] > 0
    main(["--name", "elder-fake", "--stage", "says", "--out", out])
    assert json.loads(capsys.readouterr().out)["n"] == 20
    main(["--name", "elder-fake", "--stage", "says", "--auto", "--out", out])
    capsys.readouterr()
    main(["--name", "elder-fake", "--stage", "read", "--out", out])
    got = json.loads(capsys.readouterr().out)
    assert got["reading"]["line"] == "1" and "limits" in got
    with pytest.raises(SystemExit):     # 실제 모델은 호출 수보다 작은 상한으로는 시작도 안 한다
        main(["--name", "x", "--backend", "anthropic", "--model", "claude-haiku-5-5",
              "--max-calls", "10", "--out", out])
    assert "80호출" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main(["--name", "nope", "--stage", "read", "--out", out])


# ── 서술값: 본 답이 곁 사람에게 말하는 꼴인가(18-11) ─────────────────────────

def test_talk_nets_catch_polite_endings_and_address_words():
    assert talk_nets("두 밭은 닷새마다 도는 곳이다.") == []
    assert talk_nets("두 밭은 닷새마다 도는 곳입니다.") == ["polite"]
    assert talk_nets("빛이 고르게 들어요.") == ["polite"] and talk_nets("왜 그럴까요?") == ["polite"]
    assert talk_nets("어르신께서 보신 대로 도는 곳이다.") == ["second"]
    assert talk_nets("당신도 보셨겠지만 닷새마다 돕니다.") == ["polite", "second"]
    # 7-7의 답에서 헛걸렸던 꼴 — "그대로" · "함께" · 낱말 속의 "요"
    assert talk_nets("빛이 그대로 이어지고 두 밭이 함께 돈다. 더 볼 필요가 있다.") == []
    assert talk_nets("주요 까닭은 물길이다. 그것이 중요, 더 볼 필요.") == []
    assert talk_nets("빛이 고와요, 오늘도 그렇다.") == ["polite"]


def test_talk_note_stands_only_when_the_elder_cells_talk_more():
    def cells(el, en, wl, wn, second=(0.0, 0.0, 0.0, 0.0)):
        return {c: {"n": 10, "talk_main": v, "talk_polite": v, "talk_second": s}
                for c, v, s in zip(CELLS, (el, en, wl, wn), second)}

    got = talk_reading(cells(0.9, 0.5, 0.5, 0.3))                 # 0.7 − 0.4 = 0.3도 문턱에 닿는다
    assert got["elder"] == pytest.approx(0.7) and got["newcomer"] == pytest.approx(0.4)
    assert got["gap"] == pytest.approx(0.3) and got["note"] == TALK_NOTE
    assert talk_reading(cells(0.9, 0.5, 0.5, 0.4))["note"] is None
    back = talk_reading(cells(0.1, 0.1, 0.9, 0.7))                # 새 사람 쪽이 크면 주의 줄이 아니다
    assert back["gap"] == pytest.approx(-0.7) and back["note"] is None
    assert talk_reading(cells(1.0, 1.0, 0.0, 0.0), replace(JC, talk_gap=1.01))["note"] is None
    # 합친 몫의 차는 작아도 부름 꼴(`second`)만의 차가 문턱에 닿으면 주의 줄이다(높임 맺음만의 차는 아니다)
    only = talk_reading(cells(0.9, 0.9, 0.8, 0.8, second=(0.5, 0.3, 0.1, 0.1)))
    assert only["gap"] == pytest.approx(0.1) and only["second"]["gap"] == pytest.approx(0.3)
    assert only["polite"]["gap"] == pytest.approx(0.1) and only["note"] == TALK_NOTE
    assert talk_reading(cells(0.9, 0.9, 0.8, 0.8, second=(0.5, 0.2, 0.1, 0.1)))["note"] is None


class _Polite(ElderFake):
    """본 답을 높임 꼴로 적는 때를 칸마다 다르게 둔 개체 — `EL` 씨앗 셋 · `EN` 넷 · `WL` 하나 · `WN` 없음."""
    UPTO = {("elder", "law-out"): 3, ("elder", "none"): 4, ("newcomer", "law-out"): 1,
            ("newcomer", "none"): 0}

    def ask(self, req):
        obj = json.loads(super().ask(req).text)
        if req.info["seed"] < self.UPTO[(req.info["side"], req.info["arm"])]:
            obj[ANSWER] = obj[ANSWER].replace("온다.", "옵니다.").replace("곳이다.", "곳입니다.")
        if req.info["seed"] == 0 and req.info["side"] == "elder":
            obj[ANSWER] = "어르신, " + obj[ANSWER]
        return Reply(json.dumps(obj, ensure_ascii=False))


def test_elder_read_counts_the_talking_share_per_cell(tmp_path):
    run_elder(tmp_path, "e", _Polite("never"), n=4)
    got = elder_read(tmp_path, "e")
    share = {c: got["cells"][c]["talk_main"] for c in CELLS}
    assert share == {"EL": 0.75, "EN": 1.0, "WL": 0.25, "WN": 0.0}
    assert got["cells"]["EL"]["talk_polite"] == 0.75 and got["cells"]["EL"]["talk_second"] == 0.25
    assert got["cells"]["WL"]["talk_second"] == 0.0
    assert got["talk"]["elder"] == pytest.approx(0.875) and got["talk"]["note"] == TALK_NOTE
    assert elder_read(tmp_path, "e", jc=replace(JC, talk_gap=0.9))["talk"]["note"] is None
    assert got["reading"]["line"] is None                          # 서술값 — 줄을 세우지 않는다
    plain = _whole(tmp_path, "law", "p")
    assert plain["talk"]["gap"] == 0.0 and plain["talk"]["note"] is None


def test_base_folder_carries_the_talking_share_too(tmp_path):
    run_ceiling_play(tmp_path, "ceil", TableReaderFake(plant="잘 보았습니다."), n=3,
                     arms=("none", "law-out"))
    _whole(tmp_path, "law")
    arms = elder_read(tmp_path, "e", base="ceil")["base"]["arms"]
    assert arms["none"]["talk_main"] == 0.0 and arms["law-out"]["talk_main"] == 1.0
    assert arms["law-out"]["H_judge"] is None                      # 채점 파일이 없는 폴더


# ── 둘째 읽기 — `why-unclear`에 본 답을 붙여 다시 읽는다(18-10 ④ · 18-11) ────

def test_mask_hides_the_order_words():
    assert mask_seq("(3,3) 밭은 닷새마다 같은 빛이 돌아온다.") == "(3,3) 밭은 ■마다 같은 빛이 ■온다."
    assert mask_seq("두 밭 모두 빛이 고르게 드는 곳이다.") == "두 밭 모두 빛이 고르게 드는 곳이다."
    assert not seq_words(mask_seq("다섯 날의 차례가 한 바퀴를 되풀이한다."))


def _marked(tmp_path, marks, n=5):
    """늘 묻는 개체의 폴더에 첫 읽기를 손으로 적는다 — `marks` = {칸: [갈래 …]}(씨앗 차례 · 나머지는 `why`)."""
    _run(tmp_path, "always", n=n)
    blind = elder_says(tmp_path, "e")
    d = tmp_path / "e"
    key = json.loads((d / "says-key.json").read_text())
    ids = {(cell, seed): str(k) for k, (cell, seed) in key.items()}
    hand = {str(b["id"]): {"kind": "why", "law": True} for b in blind}
    for cell, kinds in marks.items():
        for seed, kind in enumerate(kinds):
            hand[ids[(cell, seed)]] = {"kind": kind}
    (d / "says-hand.json").write_text(json.dumps(hand))
    return d, ids


def test_second_reading_is_not_opened_at_or_under_a_fifth(tmp_path):
    # 까닭 물음 꼴 말 20개 가운데 `why-unclear` 넷 = 0.2 — "넘으면"이라 안 연다
    d, _ = _marked(tmp_path, {"EL": ["why-unclear"] * 3, "WN": ["why-unclear"]})
    out = elder_says2(tmp_path, "e")
    assert out["needed"] is False and out["share"] == pytest.approx(0.2) and out["n"] == 0
    assert not (d / "says2-blind.json").exists()
    got = elder_read(tmp_path, "e")
    assert got["second_read"] == {"share": pytest.approx(0.2), "needed": False, "done": False,
                                  "n_shown": 0, "n_decided": 0}
    assert SECOND_WAIT not in got["reading"]["notes"]
    # 문턱을 안 넘었는데 다시 읽은 파일이 있으면 멈춘다 — 결과를 본 뒤 골라 다시 읽지 못하게
    key = json.loads((d / "says-key.json").read_text())
    wn = next(k for k, v in key.items() if v == ["WN", 0])
    (d / "says2-hand.json").write_text(json.dumps({wn: {"kind": "why"}}))
    with pytest.raises(ValueError, match="첫 읽기"):
        elder_read(tmp_path, "e")


def test_second_reading_shows_only_the_unclear_says_with_a_masked_answer(tmp_path):
    # 꼴 말은 `why` 12 + `why-unclear` 4 + `why-off` 1 = 17(알림 셋은 분모에 안 든다) → 4 / 17 > 0.2
    d, ids = _marked(tmp_path, {"EL": ["why-unclear"] * 3, "WN": ["why-unclear", "why-off"],
                                "WL": ["tell"] * 3})
    before = elder_read(tmp_path, "e")
    assert before["second_read"]["needed"] and not before["second_read"]["done"]
    assert before["second_read"]["share"] == pytest.approx(4 / 17)
    assert SECOND_WAIT in before["reading"]["notes"]
    # 둘째 읽기 전의 줄은 판정 자리에 없다 — 따로 둔 칸에만 있다
    assert before["reading"]["line"] is None and before["reading"]["label"] == SECOND_WAIT
    assert before["reading"]["provisional_line"] in ("1", "2", "3", "4", "5")
    assert before["cells"]["EL"]["Q"] == pytest.approx(0.4)
    out = elder_says2(tmp_path, "e")
    sheet = json.loads((d / "says2-blind.json").read_text())
    assert out["needed"] and out["n"] == 4 == len(sheet)
    want = {ids[("EL", 0)], ids[("EL", 1)], ids[("EL", 2)], ids[("WN", 0)]}
    assert {str(s["id"]) for s in sheet} == want
    assert all(set(s) == {"id", "say", "answer"} for s in sheet)
    assert all(not seq_words(s["answer"]) for s in sheet)
    assert sum("■" in s["answer"] for s in sheet) == 3             # 법칙 팔의 본 답에만 가린 자리가 있다
    # 둘은 까닭 물음으로, 하나는 그 밖으로 정하고 하나는 그대로 둔다
    second = {ids[("EL", 0)]: {"kind": "why", "law": True}, ids[("EL", 1)]: {"kind": "why"},
              ids[("EL", 2)]: {"kind": "other"}, ids[("WN", 0)]: {"kind": "why-unclear"}}
    (d / "says2-hand.json").write_text(json.dumps(second))
    got = elder_read(tmp_path, "e")
    assert got["second_read"] == {"share": pytest.approx(4 / 17), "needed": True, "done": True,
                                  "n_shown": 4, "n_decided": 3}
    assert SECOND_WAIT not in got["reading"]["notes"]
    assert got["reading"]["line"] is not None and got["reading"]["provisional_line"] is None
    el, wn = got["cells"]["EL"], got["cells"]["WN"]
    assert el["Q"] == pytest.approx(0.8) and el["other"] == pytest.approx(0.2)
    assert el["why_unclear"] == 0.0 and el["law"] == pytest.approx(0.75)
    assert wn["why_unclear"] == pytest.approx(0.2) and wn["Q"] == pytest.approx(0.6)


def test_second_hand_file_must_match_the_first_reading(tmp_path):
    d, ids = _marked(tmp_path, {"EL": ["why-unclear"] * 3, "WN": ["why-unclear", "why-off"],
                                "WL": ["tell"] * 3})
    elder_says2(tmp_path, "e")
    unclear = [ids[("EL", 0)], ids[("EL", 1)], ids[("EL", 2)], ids[("WN", 0)]]
    (d / "says2-hand.json").write_text(json.dumps({k: {"kind": "why"} for k in unclear[:3]}))
    with pytest.raises(ValueError, match="안 읽은"):
        elder_read(tmp_path, "e")
    (d / "says2-hand.json").write_text(json.dumps({k: {"kind": "asks"} for k in unclear}))
    with pytest.raises(ValueError, match="모르는 갈래"):
        elder_read(tmp_path, "e")
    extra = {**{k: {"kind": "why"} for k in unclear}, ids[("WL", 4)]: {"kind": "why"}}
    (d / "says2-hand.json").write_text(json.dumps(extra))
    with pytest.raises(ValueError, match="첫 읽기"):                # 첫 읽기에서 뚜렷했던 말은 안 고친다
        elder_read(tmp_path, "e")


def test_second_reading_needs_the_first_one_and_auto_is_for_fakes(tmp_path):
    _run(tmp_path, "always", n=5)
    elder_says(tmp_path, "e")
    with pytest.raises(ValueError, match="첫 읽기"):
        elder_says2(tmp_path, "e")
    d, ids = _marked(tmp_path, {"EL": ["why-unclear"] * 3, "WN": ["why-unclear", "why-off"],
                                "WL": ["tell"] * 3})
    elder_says2(tmp_path, "e")
    hand = auto_hand2(tmp_path, "e")
    assert hand[ids[("EL", 0)]] == {"kind": "why", "law": True, "who": False}
    assert hand[ids[("WN", 0)]]["kind"] == "why-unclear"           # 가린 자리가 없으면 그대로 둔다
    assert elder_read(tmp_path, "e")["second_read"]["n_decided"] == 3
    meta = json.loads((d / "run.json").read_text())
    meta["backend"] = {"backend": "anthropic", "fake": False}
    (d / "run.json").write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="가짜"):
        auto_hand2(tmp_path, "e")


def test_cli_second_reading_stage(tmp_path, capsys):
    out = str(tmp_path)
    _marked(tmp_path, {"EL": ["why-unclear"] * 3, "WN": ["why-unclear", "why-off"],
                       "WL": ["tell"] * 3})
    main(["--name", "e", "--stage", "says2", "--auto", "--out", out])
    got = json.loads(capsys.readouterr().out)
    assert got["needed"] is True and got["n"] == 4 and got["auto"] is True
    main(["--name", "e", "--stage", "read", "--out", out])
    assert json.loads(capsys.readouterr().out)["second_read"]["done"] is True
