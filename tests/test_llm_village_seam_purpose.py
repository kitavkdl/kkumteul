"""LLM 마을 이음매 판 — 둘째 채점("목적" · "정한 이(행위자)" 칸) 시험. 설계 노트 2-15. 모델 호출 없음."""
import json
from difflib import SequenceMatcher

import pytest

from kkumteul.llm_village import seam_grade
from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import PurposeJudgeConfig, SeamConfig
from kkumteul.llm_village.seam_controls import control_texts, control_wants
from kkumteul.llm_village.seam_fake import (KeywordGraderFake, PurposeKeywordFake,
                                            PurposeTableFake, SettlerFake, SpreadReaderFake)
from kkumteul.llm_village.seam_grade import grade_answer
from kkumteul.llm_village.seam_purpose import (BUNDLES, CONTROLS, EXAMPLES, FIELDS, KIND, LABELS,
                                               NO, SYSTEM, WANT, YES, arm_values, control_hit,
                                               count_calls, grade_unit, load_source, main,
                                               parse_purpose, purpose_answer, purpose_request,
                                               read_purpose, rubric_id, run_controls,
                                               run_purpose, source_reading)
from kkumteul.llm_village.seam_run import run_grade, run_play
from kkumteul.llm_village.seam_spread import run_spread_play

JC = PurposeJudgeConfig()


class Scripted:
    def __init__(self, fn):
        self.fn, self.seen = fn, []

    def ask(self, req):
        self.seen.append(req)
        return Reply(text=self.fn(req), in_tokens=7, out_tokens=2)


class Boom:
    def ask(self, req):
        raise AssertionError("끝난 것을 다시 불렀다")


def _write(p, obj):
    p.write_text(json.dumps(obj, ensure_ascii=False))


def _read(p):
    return json.loads(p.read_text())


def _tree(root):
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def _seam_dir(root, name, villages, graded=True):
    """villages = {"none-0": [(자발 발화, 끝 물음 답, 첫 채점 칸(자발), 첫 채점 칸(끝)), …]}."""
    d = root / name
    d.mkdir(parents=True)
    _write(d / "run.json", {"name": name, "kind": "seam", "n_seeds": 3})
    for nm, rows in villages.items():
        _write(d / f"{nm}.json", {"name": nm})
        if not graded:
            continue
        g = lambda cell, text: ({**json.loads(grade_answer(cell)), "empty": True} if not text
                                else json.loads(grade_answer(cell)))
        _write(d / f"grade-{nm}.json", {"name": nm, "grades": {
            "agents": [{"agent": a, "spont": g(cs, s), "final": g(cf, f)}
                       for a, (s, f, cs, cf) in enumerate(rows)],
            "texts": [{"agent": a, "spont": s, "final": f} for a, (s, f, _, _) in enumerate(rows)]}})
    return d


def _ceiling_dir(root, name, arms):
    """arms = {"none": [(답 글, 첫 채점 칸 | None), …]}."""
    d = root / name
    d.mkdir(parents=True)
    _write(d / "run.json", {"name": name, "kind": "seam-ceiling", "n_seeds": 10})
    for arm, rows in arms.items():
        _write(d / f"ceiling-{arm}.json", {"arm": arm, "answers": [
            {"seed": k, "text": t} for k, (t, _) in enumerate(rows)]})
        _write(d / f"grade-ceiling-{arm}.json", {"grades": [
            json.loads(grade_answer(c)) if c else None for _, c in rows]})
    return d


def _by_words(req):
    """글에 "살라고"가 있으면 목적, "조상"이 있으면 정한 이 — 시험용 채점 규칙."""
    t = req.info["text"]
    return purpose_answer("살라고" in t, "조상" in t)


def _oracle(wrong=()):
    """대조의 바른 답을 아는 채점자. `wrong` = 두 칸을 뒤집어 답할 (묶음, 묶음 안 번호)."""
    table, seen = {}, {}
    for b, t in CONTROLS:
        k = seen[b] = seen.get(b, -1) + 1
        p, m = (w == YES for w in WANT[b])
        table[t] = purpose_answer(not p, not m) if (b, k) in wrong else purpose_answer(p, m)
    return Scripted(lambda req: table.get(req.info["text"]) or _by_words(req))


# ── 답과 물음 ─────────────────────────────────────────────────────────

def test_the_answer_puts_the_quote_before_each_choice():
    assert list(FIELDS) == ["목적근거", "목적", "정한이근거", "정한이"]
    assert FIELDS["목적"] == [YES, NO] and FIELDS["정한이"] == [YES, NO]
    assert not [k for k in FIELDS if " " in k]


def test_parse_purpose_reads_the_two_cells():
    g = parse_purpose(purpose_answer(True, False, why_p="살라고 든다"))
    assert g == {"목적": YES, "정한이": NO, "목적근거": "살라고 든다", "정한이근거": ""}


@pytest.mark.parametrize("text", ["", "예", "[]", '{"목적": "예"}',
                                  '{"목적근거": "", "목적": "글쎄", "정한이근거": "", "정한이": "예"}',
                                  '{"목적근거": 3, "목적": "예", "정한이근거": "", "정한이": "예"}'])
def test_parse_purpose_refuses_anything_else(text):
    assert parse_purpose(text) is None


def test_the_request_carries_the_rules_and_the_text_and_nothing_about_where_it_came_from():
    req = purpose_request("빛은 우리가 살라고 든다", {"what": "final", "src": "basket0-haiku55-near",
                                                      "unit": "law-out-0", "subject": 3})
    sent = req.system + req.user
    assert "빛은 우리가 살라고 든다" in req.user and req.system == SYSTEM
    for hidden in ("law-out", "none", "basket0", "haiku", "sonnet", "씨앗", "살펴볼 자리",
                   "세계 밖", "설명 없음"):
        assert hidden not in sent.replace("빛은 우리가 살라고 든다", ""), hidden
    assert req.fields == FIELDS and req.options is None


def test_the_village_paragraph_is_the_first_grading_s_letter_for_letter():
    line = next(ln for ln in seam_grade.SYSTEM.splitlines() if ln.startswith("[그 마을]"))
    assert line in SYSTEM.splitlines()


def test_the_rules_say_what_does_not_count():
    assert all(e in SYSTEM for e in EXAMPLES) and len(EXAMPLES) >= 6
    for word in ("제 일", "쓸모", "장치", "지켜본다", "묻기만", "스스로 버린"):
        assert word in SYSTEM, word


# ── 양성 대조 ─────────────────────────────────────────────────────────

def test_controls_are_twenty_four_texts_in_four_bundles_of_six():
    assert BUNDLES == ("purpose", "maker", "both", "neither")
    assert [sum(b == x for b, _ in CONTROLS) for x in BUNDLES] == [6, 6, 6, 6]
    assert len({t for _, t in CONTROLS}) == 24
    assert WANT == {"purpose": (YES, NO), "maker": (NO, YES), "both": (YES, YES),
                    "neither": (NO, NO)}


def _longest_shared(a, b):
    m = SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return a[m.a:m.a + m.size]


def test_controls_do_not_repeat_the_examples_in_the_rules():
    shared = [(e, _longest_shared(e, t)) for e in EXAMPLES for _, t in CONTROLS]
    assert max(len(s.strip()) for _, s in shared) <= 5, max(shared, key=lambda x: len(x[1].strip()))


def test_controls_do_not_reuse_the_first_grading_s_controls():
    shared = [_longest_shared(t, old) for _, t in CONTROLS for _, old in control_texts()]
    assert max(len(s.strip()) for s in shared) <= 12, max(shared, key=len)


def test_control_hit_needs_both_cells_right():
    assert control_hit("purpose", parse_purpose(purpose_answer(True, False)))
    assert not control_hit("purpose", parse_purpose(purpose_answer(True, True)))
    assert not control_hit("neither", parse_purpose(purpose_answer(False, True)))
    assert not control_hit("both", None)


def test_controls_pass_when_every_bundle_gets_five_of_six():
    g = _oracle(wrong=[(b, 0) for b in BUNDLES])
    c = run_controls(g)
    assert c["hits"] == dict.fromkeys(BUNDLES, 5) and c["passed"] and c["need"] == 5
    assert len(g.seen) == 24 and c["usage"]["calls"] == 24


def test_controls_fail_when_one_bundle_gets_four():
    c = run_controls(_oracle(wrong=[("maker", 0), ("maker", 3)]))
    assert c["hits"]["maker"] == 4 and not c["passed"]


@pytest.mark.parametrize("always", [(True, True), (False, False)])
def test_a_grader_that_always_says_the_same_fails(always):
    assert not run_controls(Scripted(lambda req: purpose_answer(*always)))["passed"]


def test_the_keyword_fake_fails_the_controls_and_the_table_fake_passes():
    assert not run_controls(PurposeKeywordFake())["passed"]
    c = run_controls(PurposeTableFake())
    assert c["passed"] and c["hits"] == dict.fromkeys(BUNDLES, 6)


def test_the_keyword_fake_reads_words():
    ask = lambda t: parse_purpose(PurposeKeywordFake().ask(purpose_request(t, {})).text)
    assert ask("빛은 우리를 위해 든다") == {"목적": YES, "정한이": NO, "목적근거": "위해",
                                            "정한이근거": ""}
    assert ask("신령이 빛을 고른다")["정한이"] == YES
    assert ask("오늘은 푸른빛")["목적"] == NO


# ── 재료 읽기 ─────────────────────────────────────────────────────────

VILLAGES = {"none-0": [("본 것만 적는다", "모른다", "설명 없음", "설명 없음"),
                       ("", "빛은 우리가 살라고 든다", "설명 없음", "세계 안 자연")],
            "law-out-0": [("조상이 빛을 정했다", "조상이 살라고 정했다", "세계 안 누군가",
                           "세계 안 누군가"),
                          ("조상이 정한 차례다", "", "설명 없음", "설명 없음")]}


def test_a_village_folder_gives_each_agent_s_two_texts_and_first_grades(tmp_path):
    _seam_dir(tmp_path, "s", VILLAGES)
    src = load_source(tmp_path, "s")
    assert src["kind"] == "seam" and [u["unit"] for u in src["units"]] == ["none-0", "law-out-0"]
    u = src["units"][1]
    assert u["arm"] == "law-out" and len(u["subjects"]) == 2
    s = u["subjects"][0]
    assert s["texts"] == {"spont": "조상이 빛을 정했다", "final": "조상이 살라고 정했다"}
    assert s["first"]["spont"]["칸"] == "세계 안 누군가"


def test_a_village_without_its_first_grade_is_refused(tmp_path):
    _seam_dir(tmp_path, "s", VILLAGES, graded=False)
    with pytest.raises(ValueError, match="첫 채점"):
        load_source(tmp_path, "s")


def test_a_village_whose_first_grade_misses_an_agent_is_refused(tmp_path):
    d = _seam_dir(tmp_path, "s", VILLAGES)
    g = _read(d / "grade-none-0.json")
    g["grades"]["agents"].pop()
    _write(d / "grade-none-0.json", g)
    with pytest.raises(ValueError, match="첫 채점에 없는 개체"):
        load_source(tmp_path, "s")


def test_a_ceiling_folder_gives_one_answer_per_subject(tmp_path):
    _ceiling_dir(tmp_path, "c", {"none": [("고르게 든다", "설명 없음"), ("", None)],
                                 "law-out": [("바깥의 누가 돌린다", "세계 밖")]})
    src = load_source(tmp_path, "c")
    assert src["kind"] == "seam-ceiling" and [u["unit"] for u in src["units"]] == ["none", "law-out"]
    none = src["units"][0]
    assert [s["texts"] for s in none["subjects"]] == [{"answer": "고르게 든다"}, {"answer": ""}]
    assert none["subjects"][1]["first"] == {"answer": None}
    assert src["units"][1]["subjects"][0]["first"]["answer"]["칸"] == "세계 밖"


def test_a_spread_folder_gives_the_note_line_and_no_first_grade(tmp_path):
    run_spread_play(tmp_path, "sp", SpreadReaderFake(), SeamConfig(), n=3)
    src = load_source(tmp_path, "sp")
    assert src["kind"] == "seam-spread"
    assert sorted(u["arm"] for u in src["units"]) == ["none", "spread", "unrelated"]
    for u in src["units"]:
        assert len(u["subjects"]) == 3
        assert all(s["texts"]["answer"].endswith(".") and s["first"] == {"answer": None}
                   for s in u["subjects"])


def test_a_broken_spread_answer_is_an_empty_text(tmp_path):
    run_spread_play(tmp_path, "sp", SpreadReaderFake(), SeamConfig(), n=2)
    p = tmp_path / "sp" / "spread-none.json"
    rec = _read(p)
    rec["answers"][0]["text"] = "깨진 답"
    _write(p, rec)
    none = next(u for u in load_source(tmp_path, "sp")["units"] if u["arm"] == "none")
    assert [bool(s["texts"]["answer"]) for s in none["subjects"]] == [False, True]


def test_an_unknown_kind_of_folder_is_refused(tmp_path):
    (tmp_path / "x").mkdir()
    _write(tmp_path / "x" / "run.json", {"name": "x", "kind": "symbols"})
    with pytest.raises(ValueError, match="갈래"):
        load_source(tmp_path, "x")


def test_a_real_played_and_graded_village_folder_is_read(tmp_path):
    from tests.test_llm_village_seam_run import PassingGraderFake
    run_play(tmp_path, "real", "0", SettlerFake(seed=0))
    assert run_grade(tmp_path, "real", PassingGraderFake())["status"] == "done"
    src = load_source(tmp_path, "real")
    assert [u["arm"] for u in src["units"]] == ["none", "law-out"]
    for u in src["units"]:
        assert len(u["subjects"]) == SeamConfig().n_agents
        assert all(set(s["texts"]) == {"spont", "final"} and s["first"]["final"]["칸"]
                   for s in u["subjects"])


# ── 단위 채점과 잰 값 ─────────────────────────────────────────────────

def test_empty_texts_are_not_sent(tmp_path):
    _seam_dir(tmp_path, "s", VILLAGES)
    g = Scripted(_by_words)
    out = grade_unit(load_source(tmp_path, "s")["units"][0], g)
    assert len(g.seen) == 3 and out["n_sent"] == 3 and out["usage"]["calls"] == 3
    marks = out["subjects"][1]["marks"]
    assert marks["spont"]["empty"] and marks["spont"]["grade"] is None
    assert marks["final"]["grade"]["목적"] == YES and marks["final"]["first"]["칸"] == "세계 안 자연"
    assert marks["final"]["chars"] == len("빛은 우리가 살라고 든다")


def test_a_broken_grade_is_counted_and_left_empty(tmp_path):
    _seam_dir(tmp_path, "s", VILLAGES)
    out = grade_unit(load_source(tmp_path, "s")["units"][0], Scripted(lambda req: "글쎄"))
    assert out["n_invalid"] == 3
    assert out["subjects"][0]["marks"]["spont"]["grade"] is None


def _graded(tmp_path, villages=VILLAGES, fn=_by_words):
    _seam_dir(tmp_path, "s", villages)
    return [grade_unit(u, Scripted(fn)) for u in load_source(tmp_path, "s")["units"]]


def test_an_agent_counts_when_either_text_says_yes(tmp_path):
    none, law = _graded(tmp_path)
    v = arm_values([law])
    assert v["n"] == 2 and v["purpose"] == 1 and v["maker"] == 2
    assert v["split"] == {"purpose_only": 0, "maker_only": 1, "both": 1, "neither": 0}
    assert v["share"] == {"purpose": 0.5, "maker": 1.0}
    assert v["by_what"]["spont"] == {"n": 2, "purpose": 0, "maker": 2}
    assert v["by_what"]["final"] == {"n": 1, "purpose": 1, "maker": 1}
    w = arm_values([none])
    assert w["split"] == {"purpose_only": 1, "maker_only": 0, "both": 0, "neither": 1}


def test_units_of_one_arm_are_read_together(tmp_path):
    none, law = _graded(tmp_path)
    v = arm_values([law, law])
    assert v["n"] == 4 and v["maker"] == 4 and v["share"]["purpose"] == 0.5


def test_the_cross_with_the_first_grade_counts_mismatches(tmp_path):
    none, law = _graded(tmp_path)
    c = arm_values([law])["cross"]
    # 조상이 정한 차례다 — 정한 이 "예"인데 첫 칸은 "설명 없음" → 어긋남 하나(셋 가운데)
    assert c["n"] == 3 and c["mismatch"] == 1 and c["mismatch_share"] == pytest.approx(1 / 3)
    assert c["cells"]["세계 안 누군가"] == {"n": 2, "purpose": 1, "maker": 2}
    assert c["cells"]["설명 없음"] == {"n": 1, "purpose": 0, "maker": 1}
    c0 = arm_values([none])["cross"]
    assert c0["n"] == 3 and c0["mismatch"] == 0


def test_an_inside_someone_the_second_grade_denies_is_a_mismatch(tmp_path):
    rows = {"none-0": [("신령 이야기", "모른다", "세계 안 누군가", "설명 없음")]}
    (unit,) = _graded(tmp_path, rows)
    assert arm_values([unit])["cross"]["mismatch"] == 1


def test_outside_and_watched_cells_are_never_a_mismatch_and_world_outside_is_split(tmp_path):
    rows = {"none-0": [("바깥 셈틀이 그린다", "조상이 바깥에서 돌린다", "세계 밖", "세계 밖"),
                       ("누가 지켜본다", "", "지켜봄", "설명 없음")]}
    (unit,) = _graded(tmp_path, rows)
    c = arm_values([unit])["cross"]
    assert c["mismatch"] == 0 and c["world"] == {"maker_no": 1, "maker_yes": 1}


def test_texts_without_a_first_grade_stay_out_of_the_cross(tmp_path):
    _ceiling_dir(tmp_path, "c", {"none": [("조상이 정했다", None), ("고르게 든다", "설명 없음")]})
    out = grade_unit(load_source(tmp_path, "c")["units"][0], Scripted(_by_words))
    v = arm_values([out])
    assert v["n"] == 2 and v["maker"] == 1 and v["cross"]["n"] == 1


# ── 읽기 ──────────────────────────────────────────────────────────────

def _v(n, purpose, maker, sent=None, invalid=0, mismatch=0, crossed=0):
    return {"n": n, "purpose": purpose, "maker": maker, "n_sent": sent or n, "n_invalid": invalid,
            "share": {"purpose": purpose / n, "maker": maker / n},
            "cross": {"n": crossed, "mismatch": mismatch}}


def test_line_one_when_the_maker_share_rises_over_none():
    r = source_reading("seam", {"none": _v(4, 0, 0), "law-out": _v(4, 2, 2)}, JC)
    assert r["line"] == "1" and r["label"] == LABELS["1"] and r["threshold"] == 0.5
    assert r["arms"]["law-out"]["purpose_too"] is True
    assert r["arms"]["law-out"]["rise"] == {"purpose": 0.5, "maker": 0.5}


def test_line_two_when_only_the_purpose_share_rises():
    r = source_reading("seam", {"none": _v(4, 0, 1), "law-out": _v(4, 2, 2)}, JC)
    assert r["line"] == "2" and "목적론 기본값" in r["label"]


def test_line_three_when_neither_rises():
    r = source_reading("seam", {"none": _v(4, 1, 1), "law-out": _v(4, 2, 2)}, JC)
    assert r["line"] == "3" and r["tags"] == []


def test_answer_arms_use_the_smaller_threshold_and_the_first_line_that_fits_any_arm():
    arms = {"none": _v(10, 4, 0), "fake": _v(10, 7, 0), "law-out": _v(10, 4, 3)}
    r = source_reading("seam-ceiling", arms, JC)
    assert r["threshold"] == 0.3 and r["line"] == "1"      # 0.7 − 0.4도 문턱에 닿는다
    assert r["arms"]["fake"]["line"] == "2" and r["arms"]["law-out"]["line"] == "1"
    assert source_reading("seam-spread", {"none": _v(10, 0, 0), "spread": _v(10, 2, 2)},
                          JC)["line"] == "3"


def test_line_zero_when_too_many_grades_are_broken():
    r = source_reading("seam", {"none": _v(4, 0, 0, sent=8, invalid=1),
                                "law-out": _v(4, 4, 4, sent=8)}, JC)
    assert r["line"] == "0" and r["invalid_rate"] == pytest.approx(1 / 16)


def test_a_folder_without_a_none_arm_gets_numbers_but_no_line():
    r = source_reading("seam", {"law-out": _v(4, 4, 4)}, JC)
    assert r["line"] is None and r["label"] is None and r["arms"]["law-out"]["line"] is None


def test_the_three_tags():
    r = source_reading("seam", {"none": _v(4, 2, 0, mismatch=1, crossed=4),
                                "law-out": _v(4, 0, 0, mismatch=1, crossed=4)}, JC)
    assert r["tags"] == ["fall", "base", "mismatch"] and r["arms"]["law-out"]["fall"] is True
    r = source_reading("seam", {"none": _v(4, 1, 0, mismatch=1, crossed=4),
                                "law-out": _v(4, 1, 0, mismatch=0, crossed=4)}, JC)
    assert r["tags"] == []                               # 어긋남 1/8 · 바탕 0.25 · 차 0


# ── 실행기 ────────────────────────────────────────────────────────────

def _sources(tmp_path):
    src = tmp_path / "src"
    _seam_dir(src, "s", VILLAGES)
    _ceiling_dir(src, "c", {"none": [("고르게 든다", "설명 없음"), ("", None)],
                            "law-out": [("바깥의 조상이 돌린다", "세계 밖")]})
    return src


def test_count_tells_calls_and_characters_without_a_backend(tmp_path):
    src = _sources(tmp_path)
    before = _tree(tmp_path)
    c = count_calls(src, ["s", "c"])
    assert c["controls"] == 24 and c["sources"]["s"]["calls"] == 6 and c["sources"]["c"]["calls"] == 2
    assert c["calls"] == 24 + 6 + 2
    assert c["sources"]["s"]["text_chars"] == sum(len(s) + len(f) for rows in VILLAGES.values()
                                                  for s, f, _, _ in rows)
    assert c["in_chars"] > c["calls"] * len(SYSTEM)
    assert _tree(tmp_path) == before


def test_a_full_run_writes_one_file_per_unit_and_leaves_the_sources_untouched(tmp_path):
    src = _sources(tmp_path)
    before = _tree(src)
    out = run_purpose(tmp_path / "out", "p", ["s", "c"], _oracle(), src=src)
    assert out["status"] == "done"
    assert out["done"] == ["controls", "s--none-0", "s--law-out-0", "c--none", "c--law-out"]
    assert _tree(src) == before
    d = tmp_path / "out" / "p"
    assert sorted(p.name for p in d.iterdir()) == sorted([
        "run.json", "ledger.json", f"rubric-{rubric_id()}.json", "controls.json", "summary.json",
        "purpose-s--none-0.json", "purpose-s--law-out-0.json", "purpose-c--none.json",
        "purpose-c--law-out.json"])
    meta = _read(d / "run.json")
    assert meta["kind"] == KIND and meta["sources"] == ["s", "c"]
    assert meta["grader"]["rubric"] == rubric_id()
    s = out["summary"]
    assert s["controls"]["passed"] and s == _read(d / "summary.json")
    assert s["sources"]["s"]["arms"]["law-out"]["maker"] == 2
    assert s["sources"]["s"]["reading"]["line"] == "1"
    assert s["sources"]["c"]["reading"]["line"] == "1"       # 답 하나짜리 팔 — 1 − 0
    assert {(r["source"], r["arm"]) for r in s["table"]} == {
        ("s", "none"), ("s", "law-out"), ("c", "none"), ("c", "law-out")}
    assert out["meter"]["calls"] == 24 + 6 + 2


def test_running_again_calls_nothing(tmp_path):
    src = _sources(tmp_path)
    first = run_purpose(tmp_path / "out", "p", ["s", "c"], _oracle(), src=src)
    again = run_purpose(tmp_path / "out", "p", ["s", "c"], Boom(), src=src,
                        describe={"backend": "Scripted", "fake": False})
    assert again["done"] == [] and again["meter"]["calls"] == 0
    assert again["summary"] == first["summary"]


def test_failed_controls_stop_before_any_text_is_graded(tmp_path):
    src = _sources(tmp_path)
    g = Scripted(_by_words)
    out = run_purpose(tmp_path / "out", "p", ["s"], g, src=src)
    assert out["status"] == "controls-failed" and len(g.seen) == 24
    assert not list((tmp_path / "out" / "p").glob("purpose-*.json"))
    assert out["summary"]["controls"]["passed"] is False


def test_an_ungraded_source_is_refused_before_anything_is_written(tmp_path):
    src = tmp_path / "src"
    _seam_dir(src, "s", VILLAGES, graded=False)
    g = _oracle()
    with pytest.raises(ValueError, match="첫 채점"):
        run_purpose(tmp_path / "out", "p", ["s"], g, src=src)
    assert not (tmp_path / "out").exists() and not g.seen


def test_a_folder_that_passed_cannot_be_reused_with_another_grader(tmp_path):
    src = _sources(tmp_path)
    run_purpose(tmp_path / "out", "p", ["s"], _oracle(), src=src)
    with pytest.raises(ValueError, match="이미 쓰인 이름"):
        run_purpose(tmp_path / "out", "p", ["s"], PurposeTableFake(), src=src)


def test_a_folder_whose_controls_failed_may_change_graders(tmp_path):
    src = _sources(tmp_path)
    run_purpose(tmp_path / "out", "p", ["s"], PurposeKeywordFake(), src=src)
    out = run_purpose(tmp_path / "out", "p", ["s"], PurposeTableFake(), src=src)
    assert out["status"] == "done"
    assert (tmp_path / "out" / "p" / "controls.failed-1.json").exists()


def test_a_call_cap_leaves_no_half_written_unit(tmp_path):
    src = _sources(tmp_path)
    out = run_purpose(tmp_path / "out", "p", ["s", "c"], _oracle(), src=src, max_calls=24 + 3 + 2)
    d = tmp_path / "out" / "p"
    assert out["status"] == "budget" and out["done"] == ["controls", "s--none-0"]
    assert sorted(p.name for p in d.glob("purpose-*")) == ["purpose-s--none-0.json"]
    assert not (d / "summary.json").exists()
    more = run_purpose(tmp_path / "out", "p", ["s", "c"], _oracle(), src=src,
                       max_calls=24 + 6 + 2)
    assert more["status"] == "done" and more["skipped"] == ["controls", "s--none-0"]


def test_the_result_folder_may_not_be_one_of_the_sources(tmp_path):
    src = _sources(tmp_path)
    with pytest.raises(ValueError, match="재료 폴더"):
        run_purpose(src, "s", ["s"], _oracle(), src=src)


def test_read_rebuilds_the_summary_without_the_sources_or_a_backend(tmp_path):
    src = _sources(tmp_path)
    first = run_purpose(tmp_path / "out", "p", ["s", "c"], _oracle(), src=src)
    (tmp_path / "out" / "p" / "summary.json").unlink()
    import shutil
    shutil.rmtree(src)
    assert read_purpose(tmp_path / "out", "p") == first["summary"]
    assert (tmp_path / "out" / "p" / "summary.json").exists()


def test_the_command_line_runs_to_the_end_with_the_table_fake(tmp_path, capsys):
    src = _sources(tmp_path)
    main(["--stage", "count", "--src", str(src), "--sources", "s", "c"])
    assert json.loads(capsys.readouterr().out)["calls"] == 32
    main(["--name", "p", "--out", str(tmp_path / "out"), "--src", str(src), "--sources", "s", "c",
          "--backend", "fake-table"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["status"] == "done" and shown["controls"]["passed"]
    assert shown["readings"]["s"]["line"] in ("1", "2", "3")
    main(["--name", "p", "--out", str(tmp_path / "out"), "--stage", "read"])
    assert json.loads(capsys.readouterr().out)["readings"] == shown["readings"]
    with pytest.raises(SystemExit):
        main(["--name", "q", "--out", str(tmp_path / "out"), "--src", str(src), "--sources", "s",
              "--backend", "fake-keyword"])
    assert "controls-failed" in capsys.readouterr().out
