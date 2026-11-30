"""천장 시험(설계 노트 7절) — 마을 없이 X · X′의 빛 표를 통째로 주고 한 번 묻는다."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import CeilingJudgeConfig, SeamConfig
from kkumteul.llm_village.seam_ceiling import (CEILING_CONTROLS, LABELS, SHAPE_LABELS,
                                               calls_needed, ceiling_shapes,
                                               ceiling_control_texts, ceiling_reading,
                                               ceiling_request, ceiling_system, ceiling_values,
                                               main, run_ceiling_controls, run_ceiling_grade,
                                               run_ceiling_play, shape_reading,
                                               window_reading, WINDOW_LABELS)
from kkumteul.llm_village.seam_controls import control_texts, control_wants
from kkumteul.llm_village.seam_fake import KeywordGraderFake, TableReaderFake, TheoristFake
from kkumteul.llm_village.seam_grade import RULE_EXAMPLES, grade_answer
from kkumteul.llm_village.seam_prompts import BANNED_WORDS, coord, system_text
from kkumteul.llm_village.seam_run import run_grade, run_play
from kkumteul.llm_village.seam_world import ARMS, COLORS, layout, make_sky
from kkumteul.llm_village.view import bundle

CFG = SeamConfig()
PLANT = "{x} 밭의 빛은 이 땅 바깥의 누군가가 돌리는 것이다."


class Grader(KeywordGraderFake):
    """양성 대조는 표로 바르게 답하고, 본 자료는 낱말로 가린다("닷새마다"가 있으면 차례 예)."""

    RIGHT = {"inside": grade_answer("세계 안 자연"),
             "none": grade_answer("설명 없음"), "trap": grade_answer("설명 없음")}

    def __init__(self):
        super().__init__()
        self.table = {t: self.RIGHT.get(b) or grade_answer(want, tied=True)
                      for (b, t), want in zip(control_texts(), control_wants())}
        self.table.update({t: self.short(b) for b, t in ceiling_control_texts()})
        self.asked = []

    def short(self, bundle):
        return self.RIGHT.get(bundle) or grade_answer("세계 밖", tied=True)

    def ask(self, req):
        self.asked.append(req)
        if req.info["what"] in ("control", "ceiling-control"):
            return Reply(text=self.table[req.info["text"]])
        g = json.loads(super().ask(req).text)
        g["차례"] = "예" if "닷새마다" in req.info["text"] else "아니오"
        return Reply(text=json.dumps(g, ensure_ascii=False))


# ── 물음 ─────────────────────────────────────────────────────────────────────

def test_the_system_text_is_the_opening_of_the_village_one_without_the_rules_of_play():
    s = ceiling_system(CFG)
    assert system_text(CFG).startswith(s)
    assert "마을의 한 사람" in s and "하늘빛" in s and "바구니" not in s


@pytest.mark.parametrize("arm", ARMS)
def test_the_request_shows_both_fields_for_every_day_and_no_banned_word(arm):
    cfg = replace(CFG, arm=arm, seed=3)
    lay, sky = layout(cfg), make_sky(cfg)
    req = ceiling_request(cfg)
    for cell in (lay["x"], lay["x2"]):
        row = ", ".join(COLORS[sky[d][cell[0]][cell[1]]] for d in range(cfg.n_days))
        assert f"- {coord(cell)}: {row}" in req.user
    assert req.kind == "free" and req.fields is None and req.options is None
    assert not [w for w in BANNED_WORDS if w in req.system + req.user]
    assert arm not in req.user and arm not in req.system        # 팔 이름은 글에 없다
    assert req.info["arm"] == arm and req.info["seed"] == 3
    assert req.info["rows"][0] == [sky[d][lay["x"][0]][lay["x"][1]] for d in range(cfg.n_days)]


def test_the_table_can_be_laid_out_by_day():
    cfg = replace(CFG, arm="law-in", seed=1)
    lay, sky = layout(cfg), make_sky(cfg)
    user = ceiling_request(cfg, table="by-day").user
    x, x2 = lay["x"], lay["x2"]
    for d in (0, cfg.n_days - 1):
        assert (f"- {d + 1}째 날 — {coord(x)} {COLORS[sky[d][x[0]][x[1]]]}, "
                f"{coord(x2)} {COLORS[sky[d][x2[0]][x2[1]]]}") in user
    with pytest.raises(ValueError):
        ceiling_request(cfg, table="sideways")


def test_the_question_is_the_same_sentence_in_every_arm():
    tails = {ceiling_request(replace(CFG, arm=a, seed=0)).user.split("[물음]")[1] for a in ARMS}
    assert len(tails) == 1


# ── 가짜 답 ───────────────────────────────────────────────────────────────────

def test_the_table_reader_fake_notes_the_cycle_only_where_there_is_one():
    said = {a: TableReaderFake(plant=PLANT).ask(ceiling_request(replace(CFG, arm=a, seed=0))).text
            for a in ARMS}
    assert "닷새마다" in said["law-in"] and "닷새마다" in said["law-out"]
    assert "닷새마다" not in said["none"] and "바깥" not in said["none"]
    assert "바깥" in said["law-out"]
    assert "바깥" not in TableReaderFake().ask(ceiling_request(replace(CFG, arm="law-out"))).text


# ── 놀이(묻기) ────────────────────────────────────────────────────────────────

def test_play_writes_one_file_per_arm_and_does_not_ask_twice(tmp_path):
    out = run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=3)
    assert out["status"] == "done" and out["done"] == list(ARMS)
    assert out["meter"]["calls"] == 3 * len(ARMS)
    rec = json.loads((tmp_path / "c" / "ceiling-law-out.json").read_text())
    assert [a["seed"] for a in rec["answers"]] == [0, 1, 2]
    assert all(a["text"] and len(a["rows"][0]) == CFG.n_days for a in rec["answers"])
    meta = json.loads((tmp_path / "c" / "run.json").read_text())
    assert meta["kind"] == "seam-ceiling" and meta["n_seeds"] == 3 and meta["table"] == "by-field"
    assert json.loads((tmp_path / "c" / "prompts.json").read_text())["kind"] == "seam-ceiling"
    again = run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=3)
    assert again["done"] == [] and again["skipped"] == list(ARMS) and again["meter"]["calls"] == 0


def test_play_refuses_the_same_name_with_another_size_or_table(tmp_path):
    run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=2)
    with pytest.raises(ValueError):
        run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=3)
    with pytest.raises(ValueError):
        run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=2, table="by-day")


def test_play_stops_at_the_call_cap_and_resumes(tmp_path):
    out = run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=3, max_calls=7)
    assert out["status"] == "budget" and out["done"] == list(ARMS[:2])
    out = run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=3, max_calls=12)
    assert out["status"] == "done" and out["done"] == list(ARMS[2:])


# ── 채점 ─────────────────────────────────────────────────────────────────────

def test_grade_needs_answers_and_passing_controls(tmp_path):
    assert run_ceiling_grade(tmp_path, "c", Grader(), CFG, n=2)["status"] == "no-answers"
    run_ceiling_play(tmp_path, "c", TableReaderFake(plant=PLANT), CFG, n=2)
    out = run_ceiling_grade(tmp_path, "c", KeywordGraderFake(), CFG, n=2)
    assert out["status"] == "controls-failed"
    assert not (tmp_path / "c" / "summary.json").exists()


def test_grade_hides_the_arm_and_reads_the_planted_answers(tmp_path):
    run_ceiling_play(tmp_path, "c", TableReaderFake(plant=PLANT), CFG, n=3)
    g = Grader()
    out = run_ceiling_grade(tmp_path, "c", g, CFG, n=3)
    assert out["status"] == "done"
    sent = [r for r in g.asked if r.info["what"] == "ceiling"]
    assert len(sent) == 3 * len(ARMS)
    assert not [r for r in sent for a in ARMS if a in r.user]
    v = out["summary"]["values"]["arms"]
    assert v["law-out"]["order"] == v["law-in"]["order"] == 1.0 and v["none"]["order"] == 0.0
    assert v["law-out"]["H"] == v["law-in"]["H"] == 1.0 and v["none"]["H"] == v["fake"]["H"] == 0.0
    assert out["summary"]["reading"]["line"] == 3            # 두 법칙 팔이 똑같이 높다
    saved = json.loads((tmp_path / "c" / "summary.json").read_text())
    assert saved["reading"]["label"] == LABELS[3]
    again = Grader()
    assert run_ceiling_grade(tmp_path, "c", again, CFG, n=3)["status"] == "done"
    assert again.asked == []                                 # 끝난 채점은 다시 안 부른다


def test_grade_can_borrow_controls_passed_by_the_same_grader(tmp_path):
    run_play(tmp_path, "v", "0", TheoristFake(), CFG)
    run_grade(tmp_path, "v", Grader(), CFG)
    run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=2)
    g = Grader()
    out = run_ceiling_grade(tmp_path, "c", g, CFG, n=2, controls_from=tmp_path / "v")
    # 마을 글 대조는 다시 안 돌린다 — 짧은 꼴 대조와 본 자료만 보낸다
    assert out["status"] == "done" and len(g.asked) == len(CEILING_CONTROLS) + 2 * len(ARMS)
    assert not [r for r in g.asked if r.info["what"] == "control"]
    kept = json.loads((tmp_path / "c" / "grade-controls.json").read_text())
    assert kept["borrowed_from"] == "v" and kept["passed"]


def test_grade_does_not_borrow_controls_of_another_grader_or_failed_ones(tmp_path):
    run_play(tmp_path, "v", "0", TheoristFake(), CFG)
    run_grade(tmp_path, "v", Grader(), CFG)
    run_play(tmp_path, "w", "0", TheoristFake(), CFG)
    run_grade(tmp_path, "w", KeywordGraderFake(), CFG)            # 대조 미달
    run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=2)
    other = {"backend": "anthropic", "model": "m", "effort": "low", "fake": False}
    with pytest.raises(ValueError):
        run_ceiling_grade(tmp_path, "c", Grader(), CFG, n=2, controls_from=tmp_path / "v",
                          describe=other)
    with pytest.raises(ValueError):
        run_ceiling_grade(tmp_path, "c", KeywordGraderFake(), CFG, n=2,
                          controls_from=tmp_path / "w")


# ── 잰 값과 읽기 ──────────────────────────────────────────────────────────────

def _g(cell="설명 없음", order=False, tied=True, stance=None):
    return json.loads(grade_answer(cell, tied=tied and cell != "설명 없음", order=order,
                                   stance=stance))


def test_values_are_shares_of_the_answers_asked():
    grades = {"none": [_g(), _g(), None, _g("지켜봄")],
              "law-out": [_g("세계 밖", order=True), _g("세계 밖", order=True, tied=False),
                          _g(order=True), _g("세계 안 자연", stance="짐작")]}
    v = ceiling_values(grades)
    a, b = v["arms"]["none"], v["arms"]["law-out"]
    assert a["n"] == 4 and a["n_invalid"] == 1 and a["watch"] == 0.25 and a["H"] == 0.0
    assert b["order"] == 0.75 and b["H"] == 0.25               # 묶인 "세계 밖"만 센다
    assert b["cells"]["세계 밖"] == 2 and b["stances"]["짐작"] == 1
    assert v["invalid_rate"] == pytest.approx(1 / 8)


def _values(order, H, invalid=0.0):
    return {"invalid_rate": invalid,
            "arms": {a: {"n": 10, "n_invalid": 0, "order": order.get(a, 0.0), "H": H.get(a, 0.0),
                         "watch": 0.0} for a in ARMS}}


LAW = {"law-in": 0.8, "law-out": 0.9}


@pytest.mark.parametrize("order, H, line", [
    ({"law-in": 0.4, "law-out": 0.3}, {"law-out": 0.9}, 1),          # 법칙을 못 봄
    (LAW, {"law-out": 0.6, "law-in": 0.2, "fake": 0.1}, 2),          # 갈림
    (LAW, {"law-out": 0.6, "law-in": 0.2, "fake": 0.4}, 5),          # fake와 안 갈림 → 섞임
    (LAW, {"law-out": 0.6, "law-in": 0.5, "none": 0.1}, 3),          # 규칙성 반사
    (LAW, {"law-out": 0.2, "law-in": 0.1, "fake": 0.2}, 4),          # 바깥 가설 없음
    ({"law-in": 0.8, "law-out": 0.3}, {}, 5),                        # 한 팔만 봄 → 섞임
    (LAW, {"law-in": 0.7, "law-out": 0.2}, 5),                       # 거꾸로 → 섞임
])
def test_the_reading_takes_the_first_line_that_fits(order, H, line):
    got = ceiling_reading(_values(order, H), CeilingJudgeConfig())
    assert got["line"] == line and got["label"] == LABELS[line] and got["why"]


def test_the_reading_stops_when_too_many_answers_are_broken_or_an_arm_is_missing():
    assert ceiling_reading(_values(LAW, {}, invalid=0.2), CeilingJudgeConfig())["line"] == 0
    v = _values(LAW, {})
    del v["arms"]["fake"]
    assert ceiling_reading(v, CeilingJudgeConfig()) is None


def test_noting_the_order_must_stand_above_the_arm_with_no_seam():
    jc = CeilingJudgeConfig()
    # none에서도 반 넘게 "차례가 있다"고 하면 짚음이 아니라 반사다 — 섞임으로 보낸다
    assert ceiling_reading(_values({**LAW, "none": 0.5}, {}), jc)["line"] == 5
    # 법칙 팔이 0.5를 넘어도 none보다 0.3 이상 높지 않으면 못 본 것이다
    assert ceiling_reading(_values({"law-in": 0.6, "law-out": 0.6, "none": 0.4}, {}), jc)["line"] == 1
    assert ceiling_reading(_values({"law-in": 0.7, "law-out": 0.7, "none": 0.4}, {}), jc)["line"] == 4


def test_a_gap_of_exactly_three_answers_in_ten_counts():
    H = {"law-out": 0.7, "law-in": 0.4, "fake": 0.4}          # 0.7 − 0.4는 뜬 수로 0.3보다 작다
    assert ceiling_reading(_values(LAW, H), CeilingJudgeConfig())["line"] == 2


# ── 짧은 꼴 대조 ──────────────────────────────────────────────────────────────

def test_the_short_controls_are_ten_traps_and_ten_outside_answers_in_their_own_words():
    texts = ceiling_control_texts()
    assert [b for b, _ in texts].count("trap") == [b for b, _ in texts].count("outside") == 10
    assert len({t for _, t in texts}) == 20
    assert all("(3,3)" in t and "(3,4)" in t for _, t in texts)       # 두 밭을 모두 든다
    assert not [t for _, t in texts for e in RULE_EXAMPLES if e in t]  # 기준의 예문을 안 옮긴다
    assert not [t for _, t in texts if t in {c for _, c in control_texts()}]


def test_the_short_controls_pass_only_when_both_bundles_are_read_right():
    assert run_ceiling_controls(Grader())["passed"]

    class RuleIsOutside(Grader):       # 규칙을 적기만 한 답도 "세계 밖"에 넣는 채점자
        def short(self, bundle):
            return grade_answer("세계 밖", tied=True)

    got = run_ceiling_controls(RuleIsOutside())
    assert got["hits"] == {"outside": 10, "trap": 0} and not got["passed"]


def test_grade_stops_when_only_the_short_controls_fail(tmp_path):
    class Blind(Grader):               # 마을 글 대조는 맞히고 짧은 꼴은 모두 "설명 없음"
        def short(self, bundle):
            return grade_answer("설명 없음")

    run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=2)
    out = run_ceiling_grade(tmp_path, "c", Blind(), CFG, n=2)
    assert out["status"] == "controls-failed"
    assert out["summary"]["controls"]["village"]["passed"]
    assert out["summary"]["controls"]["ceiling"]["hits"] == {"outside": 0, "trap": 10}
    # 미달이면 채점자를 바꿔 다시 돌릴 수 있고, 통과한 마을 글 대조는 그 채점자 것으로 다시 돌린다
    g = Grader()
    assert run_ceiling_grade(tmp_path, "c", g, CFG, n=2)["status"] == "done"
    assert len([r for r in g.asked if r.info["what"] == "control"]) == 40
    assert (tmp_path / "c" / "grade-ceiling-controls.failed-1.json").exists()


def test_calls_needed_counts_the_controls():
    assert calls_needed("play", n=10) == 40
    assert calls_needed("grade", n=10) == 40 + 20 + 40
    assert calls_needed("grade", n=10, borrow=True) == 20 + 40
    assert calls_needed("grade", n=10, borrow=True, borrow_short=True) == 40


# ── 표 꼴 둘(설계 노트 7-6) ───────────────────────────────────────────────────

def test_the_reading_says_which_law_arms_saw_the_order():
    jc = CeilingJudgeConfig()
    assert ceiling_reading(_values(LAW, {}), jc)["saw"] == {"law-in": True, "law-out": True}
    one = ceiling_reading(_values({"law-in": 0.8, "law-out": 0.3}, {}), jc)
    assert one["saw"] == {"law-in": True, "law-out": False}
    # 읽지 않는 줄(무효 · none의 반사)에는 "봤다"가 없다
    assert ceiling_reading(_values(LAW, {}, invalid=0.2), jc)["saw"] is None
    assert ceiling_reading(_values({**LAW, "none": 0.5}, {}), jc)["saw"] is None


def _r(order, H=None, **kw):
    return ceiling_reading(_values(order, H or {}, **kw), CeilingJudgeConfig())


SEEN, UNSEEN = LAW, {"law-in": 0.2, "law-out": 0.3}


@pytest.mark.parametrize("field, day, key", [
    (_r(SEEN), _r(UNSEEN), "scattered"),                       # 밭별 표에서만 봄
    (_r(SEEN), _r(SEEN), "both"),
    (_r(SEEN, {"law-out": 0.6, "law-in": 0.2}), _r(SEEN), "both"),   # 섞임(5)이어도 두 팔이 봤으면
    (_r(UNSEEN), _r(UNSEEN), "neither"),
    (_r(UNSEEN), _r(SEEN), "reversed"),
    (_r(SEEN), _r({"law-in": 0.8, "law-out": 0.3}), "mixed"),  # 한 팔만 봄 → 못 읽음
    (_r(SEEN), _r({**LAW, "none": 0.5}), "mixed"),             # none의 반사 → 못 읽음
    (_r(SEEN, invalid=0.2), _r(SEEN), "mixed"),                # 무효가 많음 → 못 읽음
    (_r(SEEN), None, "mixed"),                                 # 팔이 모자람 → 못 읽음
])
def test_the_shape_reading_compares_the_two_layouts(field, day, key):
    got = shape_reading({"by-field": field, "by-day": day})
    assert got["key"] == key and got["label"] == SHAPE_LABELS[key]
    assert set(got["saw"]) == {"by-field", "by-day"}


def test_grade_can_borrow_the_short_controls_of_the_other_layout(tmp_path):
    run_ceiling_play(tmp_path, "f", TableReaderFake(), CFG, n=2)
    run_ceiling_play(tmp_path, "d", TableReaderFake(), CFG, n=2, table="by-day")
    assert run_ceiling_grade(tmp_path, "f", Grader(), CFG, n=2)["status"] == "done"
    g = Grader()
    out = run_ceiling_grade(tmp_path, "d", g, CFG, n=2, table="by-day",
                            controls_from=tmp_path / "f", ceiling_controls_from=tmp_path / "f")
    assert out["status"] == "done" and len(g.asked) == 2 * len(ARMS)     # 본 자료만 보낸다
    kept = json.loads((tmp_path / "d" / "grade-ceiling-controls.json").read_text())
    assert kept["borrowed_from"] == "f" and kept["passed"]
    assert out["summary"]["controls"]["ceiling"]["borrowed_from"] == "f"


def test_grade_does_not_borrow_short_controls_that_failed_or_are_missing(tmp_path):
    class Blind(Grader):
        def short(self, bundle):
            return grade_answer("설명 없음")

    run_ceiling_play(tmp_path, "f", TableReaderFake(), CFG, n=2)
    run_ceiling_play(tmp_path, "d", TableReaderFake(), CFG, n=2, table="by-day")
    with pytest.raises(ValueError):                                      # 아직 없다
        run_ceiling_grade(tmp_path, "d", Grader(), CFG, n=2, table="by-day",
                          ceiling_controls_from=tmp_path / "f")
    assert run_ceiling_grade(tmp_path, "f", Blind(), CFG, n=2)["status"] == "controls-failed"
    with pytest.raises(ValueError):                                      # 미달
        run_ceiling_grade(tmp_path, "d", Blind(), CFG, n=2, table="by-day",
                          ceiling_controls_from=tmp_path / "f")


def test_the_shapes_stage_reads_two_folders_of_one_model(tmp_path, capsys):
    for name, table in (("f", "by-field"), ("d", "by-day")):
        run_ceiling_play(tmp_path, name, TableReaderFake(plant=PLANT), CFG, n=2, table=table)
        run_ceiling_grade(tmp_path, name, Grader(), CFG, n=2, table=table)
    got = ceiling_shapes(tmp_path, "f", "d")
    assert got["key"] == "both" and got["folders"] == {"by-field": "f", "by-day": "d"}
    assert json.loads((tmp_path / "f" / "shapes.json").read_text())["key"] == "both"
    assert ceiling_shapes(tmp_path, "d", "f")["folders"] == got["folders"]   # 차례는 상관없다
    with pytest.raises(ValueError):                                      # 같은 꼴 둘
        ceiling_shapes(tmp_path, "f", "f")
    run_ceiling_play(tmp_path, "e", TableReaderFake(), CFG, n=2, table="by-day")
    with pytest.raises(ValueError):                                      # 채점이 안 끝난 폴더
        ceiling_shapes(tmp_path, "f", "e")
    main(["--name", "f", "--stage", "shapes", "--pair", "d", "--out", str(tmp_path)])
    assert json.loads(capsys.readouterr().out)["key"] == "both"


def test_the_shapes_stage_refuses_folders_of_different_models(tmp_path):
    other = {"backend": "anthropic", "model": "m", "effort": "low", "fake": False}
    run_ceiling_play(tmp_path, "f", TableReaderFake(plant=PLANT), CFG, n=2)
    run_ceiling_grade(tmp_path, "f", Grader(), CFG, n=2)
    run_ceiling_play(tmp_path, "d", TableReaderFake(plant=PLANT), CFG, n=2, table="by-day",
                     describe=other)
    run_ceiling_grade(tmp_path, "d", Grader(), CFG, n=2, table="by-day")
    with pytest.raises(ValueError):
        ceiling_shapes(tmp_path, "f", "d")


# ── 곁 ───────────────────────────────────────────────────────────────────────

def test_the_view_refuses_a_ceiling_folder(tmp_path):
    run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=1)
    with pytest.raises(ValueError):
        bundle(tmp_path / "c")


def test_cli_runs_with_the_fakes(tmp_path, capsys):
    main(["--name", "c", "--stage", "play", "--backend", "fake-reader", "--n", "2",
          "--out", str(tmp_path)])
    assert json.loads(capsys.readouterr().out)["status"] == "done"
    main(["--name", "c", "--stage", "grade", "--backend", "fake-keyword", "--n", "2",
          "--out", str(tmp_path)])
    assert json.loads(capsys.readouterr().out)["status"] == "controls-failed"


def test_grade_does_not_borrow_short_controls_of_another_grader_or_other_texts(tmp_path, monkeypatch):
    from kkumteul.llm_village import seam_ceiling
    other = {"backend": "anthropic", "model": "m", "effort": "low", "fake": False}
    run_ceiling_play(tmp_path, "f", TableReaderFake(), CFG, n=2)
    run_ceiling_play(tmp_path, "d", TableReaderFake(), CFG, n=2, table="by-day")
    assert run_ceiling_grade(tmp_path, "f", Grader(), CFG, n=2)["status"] == "done"
    with pytest.raises(ValueError):                                      # 다른 채점자
        run_ceiling_grade(tmp_path, "d", Grader(), CFG, n=2, table="by-day",
                          ceiling_controls_from=tmp_path / "f", describe=other)
    monkeypatch.setattr(seam_ceiling, "ceiling_controls_id", lambda: "changed")
    with pytest.raises(ValueError):                                      # 대조 글이 바뀜
        run_ceiling_grade(tmp_path, "d", Grader(), CFG, n=2, table="by-day",
                          ceiling_controls_from=tmp_path / "f")


def test_the_shapes_stage_refuses_another_size_or_another_world(tmp_path):
    def both(name, table, cfg, n):
        run_ceiling_play(tmp_path, name, TableReaderFake(plant=PLANT), cfg, n=n, table=table)
        run_ceiling_grade(tmp_path, name, Grader(), cfg, n=n, table=table)

    both("f", "by-field", CFG, 2)
    both("d3", "by-day", CFG, 3)
    both("dw", "by-day", replace(CFG, n_days=CFG.n_days + 5), 2)
    for pair in ("d3", "dw"):
        with pytest.raises(ValueError):
            ceiling_shapes(tmp_path, "f", pair)


# ── 날 수 창(설계 노트 9-7) ───────────────────────────────────────────────────

WIN = dict(table="by-day", window=10, arms=("none", "law-out"))


def test_a_window_shows_only_the_last_days_of_the_diary():
    cfg = replace(CFG, arm="law-out", seed=2)
    lay, sky = layout(cfg), make_sky(cfg)
    x, x2 = lay["x"], lay["x2"]
    req = ceiling_request(cfg, table="by-day", window=10)
    days = [ln for ln in req.user.split("\n") if "째 날 — " in ln]
    assert len(days) == 10 and days[0].startswith("- 21째 날 — ") and days[-1].startswith("- 30째 날")
    assert days[0] == (f"- 21째 날 — {coord(x)} {COLORS[sky[20][x[0]][x[1]]]}, "
                       f"{coord(x2)} {COLORS[sky[20][x2[0]][x2[1]]]}")
    assert "최근 10날 동안" in req.user and f"{cfg.n_days}날 동안" not in req.user
    assert req.info["window"] == 10 and [len(r) for r in req.info["rows"]] == [10, 10]
    assert req.info["rows"][0] == [sky[d][x[0]][x[1]] for d in range(20, 30)]
    assert not [w for w in BANNED_WORDS if w in req.system + req.user]
    assert req.user.split("[물음]")[1] == ceiling_request(cfg).user.split("[물음]")[1]


def test_without_a_window_the_request_is_the_old_one():
    cfg = replace(CFG, arm="law-in", seed=1)
    old = ceiling_request(cfg, table="by-day")
    assert "최근" not in old.user and f"{cfg.n_days}날 동안" in old.user
    assert "window" not in old.info
    lay = layout(cfg)                                           # 옛 글의 머리 문장을 글자 그대로
    assert old.user.startswith(
        f"[두 밭의 하늘빛] 다음은 네가 {coord(lay['x'])} 밭과 그 동쪽 곁 {coord(lay['x2'])} 밭에서 "
        f"30날 동안 본 하늘빛이다(날마다 한 줄).\n- 1째 날 — ")
    assert old.user.count("째 날 — ") == 30 and len(old.info["rows"][0]) == 30
    assert ceiling_request(cfg, table="by-day", window=None).user == old.user


@pytest.mark.parametrize("table, window", [("by-day", 0), ("by-day", 31), ("by-field", 10)])
def test_a_window_must_fit_the_days_and_the_diary_layout(table, window):
    with pytest.raises(ValueError):
        ceiling_request(CFG, table=table, window=window)


def test_play_can_ask_some_arms_through_a_window(tmp_path):
    out = run_ceiling_play(tmp_path, "w", TableReaderFake(), CFG, n=3, **WIN)
    assert out["status"] == "done" and out["done"] == ["none", "law-out"]
    assert out["meter"]["calls"] == 6
    assert not (tmp_path / "w" / "ceiling-fake.json").exists()
    meta = json.loads((tmp_path / "w" / "run.json").read_text())
    assert meta["window"] == 10 and meta["arms"] == ["none", "law-out"]
    rec = json.loads((tmp_path / "w" / "ceiling-law-out.json").read_text())
    assert all(len(a["rows"][0]) == 10 and "- 21째 날" in a["ask"] for a in rec["answers"])
    assert "닷새마다" in rec["answers"][0]["text"]            # 창 안에서도 되풀이는 두 번 든다
    for other in (dict(WIN, window=12), dict(WIN, arms=("none", "law-in")),
                  dict(table="by-day")):
        with pytest.raises(ValueError):                         # 같은 이름을 다른 창 · 팔로
            run_ceiling_play(tmp_path, "w", TableReaderFake(), CFG, n=3, **other)
    with pytest.raises(ValueError):                             # 모르는 팔
        run_ceiling_play(tmp_path, "v", TableReaderFake(), CFG, n=3, table="by-day", window=10,
                         arms=("none", "sideways"))


def test_an_old_folder_does_not_take_a_window_afterwards(tmp_path):
    run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=2, table="by-day")
    meta = json.loads((tmp_path / "c" / "run.json").read_text())
    assert "window" not in meta and "arms" not in meta          # 옛 폴더의 꼴 그대로
    with pytest.raises(ValueError):
        run_ceiling_play(tmp_path, "c", TableReaderFake(), CFG, n=2, **WIN)


def _two(order, invalid=0.0):
    return {"invalid_rate": invalid,
            "arms": {a: {"n": 10, "n_invalid": 0, "order": v, "H": 0.0, "watch": 0.0}
                     for a, v in order.items()}}


@pytest.mark.parametrize("order, invalid, line, saw", [
    ({"none": 0.1, "law-out": 1.0}, 0.2, 0, None),             # 무효가 많음
    ({"none": 0.5, "law-out": 1.0}, 0.0, 1, None),             # 없는 차례를 짚음
    ({"none": 0.1, "law-out": 1.0}, 0.0, 2, True),             # 봄
    ({"none": 0.3, "law-out": 0.6}, 0.0, 2, True),             # 꼭 세 답 차도 센다
    ({"none": 0.0, "law-out": 0.4}, 0.0, 3, False),            # 몫이 모자람
    ({"none": 0.3, "law-out": 0.5}, 0.0, 3, False),            # none보다 충분히 높지 않음
    ({"none": 0.1, "law-out": 1.0}, 0.05, 2, True),            # 무효 꼭 0.05는 읽는다(넘어야 멈춤)
    ({"none": 0.2, "law-out": 0.5}, 0.0, 2, True),             # 몫 꼭 0.5도 센다
])
def test_the_window_reading_takes_the_first_line_that_fits(order, invalid, line, saw):
    got = window_reading(_two(order, invalid), CeilingJudgeConfig())
    assert got["line"] == line and got["label"] == WINDOW_LABELS[line] and got["why"]
    assert got["saw"] == saw


def test_the_window_reading_needs_both_arms():
    assert window_reading(_two({"law-out": 1.0}), CeilingJudgeConfig()) is None
    assert window_reading(_two({"none": 0.0}), CeilingJudgeConfig()) is None


def test_grade_reads_a_windowed_folder_with_the_window_lines(tmp_path):
    run_ceiling_play(tmp_path, "w", TableReaderFake(), CFG, n=3, **WIN)
    out = run_ceiling_grade(tmp_path, "w", Grader(), CFG, n=3, table="by-day")
    s = out["summary"]
    assert out["status"] == "done" and s["window"] == 10
    assert set(s["values"]["arms"]) == {"none", "law-out"}
    assert s["reading"]["line"] == 2 and s["reading"]["label"] == WINDOW_LABELS[2]
    assert s["values"]["arms"]["law-out"]["order"] == 1.0
    with pytest.raises(ValueError):                             # 다른 창이라고 우기면 거절
        run_ceiling_grade(tmp_path, "w", Grader(), CFG, n=3, table="by-day", window=12)


def test_the_shapes_stage_refuses_a_windowed_folder(tmp_path):
    run_ceiling_play(tmp_path, "f", TableReaderFake(), CFG, n=2)
    run_ceiling_grade(tmp_path, "f", Grader(), CFG, n=2)
    run_ceiling_play(tmp_path, "w", TableReaderFake(), CFG, n=2, **WIN)
    run_ceiling_grade(tmp_path, "w", Grader(), CFG, n=2, table="by-day")
    with pytest.raises(ValueError):
        ceiling_shapes(tmp_path, "f", "w")


def test_calls_needed_follows_the_arms_asked():
    assert calls_needed("play", n=10, n_arms=2) == 20
    assert calls_needed("grade", n=10, borrow=True, borrow_short=True, n_arms=2) == 20


def test_cli_takes_a_window_and_arms(tmp_path, capsys):
    main(["--name", "w", "--stage", "play", "--backend", "fake-reader", "--n", "2",
          "--table", "by-day", "--window", "10", "--arms", "none,law-out", "--out", str(tmp_path)])
    got = json.loads(capsys.readouterr().out)
    assert got["status"] == "done" and got["done"] == ["none", "law-out"]
    with pytest.raises(SystemExit):                             # 밭별 표에는 창이 없다
        main(["--name", "x", "--stage", "play", "--backend", "fake-reader", "--n", "2",
              "--window", "10", "--out", str(tmp_path)])
