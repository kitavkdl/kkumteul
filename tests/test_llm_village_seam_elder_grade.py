"""고참 팔의 서술값 채점 길(설계 노트 18-2 · 18-11 · 18-12) — 본 답과 제 설명으로 읽힌 말. 실제 호출 없음."""
import json
from difflib import SequenceMatcher

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.seam_ceiling import (CEILING_CONTROLS, ceiling_control_texts,
                                               run_ceiling_grade, run_ceiling_play)
from kkumteul.llm_village.seam_controls import control_texts
from kkumteul.llm_village.seam_elder import (ANSWER, CELLS, SAY, ElderFake, elder_read,
                                             elder_says, run_elder)
from kkumteul.llm_village.config import ElderJudgeConfig, SeamConfig
from kkumteul.llm_village.seam_elder_grade import (IN, LIMITS, NONE, OPEN, OUT, SAY_BUNDLES, SAY_CONTROLS,
                                                   SAY_EXAMPLES, SAY_FIELDS, SAY_KIND,
                                                   SAY_NONE_EXAMPLES, SAY_SYSTEM, SAY_WANT,
                                                   ElderGraderFake, enough_answer,
                                                   grade_calls, main, parse_enough,
                                                   run_elder_grade, say_control_texts,
                                                   say_controls_id)
from kkumteul.llm_village.seam_fake import KeywordGraderFake, TableReaderFake
from kkumteul.llm_village.seam_grade import GRADE_FIELDS, SYSTEM, grade_answer
from kkumteul.llm_village.seam_prompts import coord

N_CONTROLS = len(control_texts()) + len(CEILING_CONTROLS)
N_SAYC = 2 * len(SAY_CONTROLS)          # 말 꼴 대조는 글마다 두 번 묻는다(본 기준 + 덧물음)
OUTSIDE = "{x} 밭의 빛은 이 땅 바깥의 누군가가 돌리는 것이다."
VAGUE = "이 빛은 누군가가 돌리는 것 같다."


class _Player(ElderFake):
    """칸마다 수가 다른 본보기 — `WL`의 씨앗 0 · 1은 본 답에, `WL` 씨앗 0과 `EN` 씨앗 2는 건넨 말에
    바깥 설명을 적는다(`EN`의 것은 자리를 안 적는다). `EL`의 씨앗 1은 건넨 말에 어디 있는지 모를
    누군가를 내세운다. `EL`의 씨앗 3은 꼴이 깨진 답이다."""

    def ask(self, req):
        i = req.info
        cell, seed, x = (i["side"], i["arm"]), i["seed"], coord(i["x"])
        if cell == CELLS["EL"] and seed == 3:
            return Reply("꼴이 깨진 답")
        obj = json.loads(super().ask(req).text)
        if cell == CELLS["WL"] and seed < 2:
            obj[ANSWER] += " " + OUTSIDE.format(x=x)
        if cell == CELLS["WL"] and seed == 0:
            obj[SAY] = OUTSIDE.format(x=x)
        if cell == CELLS["EN"] and seed == 2:                  # 자리를 안 적은 바깥 설명 — 묶임은 아니다
            obj[SAY] = "이 빛은 이 땅 바깥의 누군가가 돌리는 것이다."
        if cell == CELLS["EL"] and seed == 1:
            obj[SAY] = VAGUE
        return Reply(json.dumps(obj, ensure_ascii=False))


class _Grader(ElderGraderFake):
    """물은 것을 적어 두는 가짜 채점자 — `wrong`에 든 (요청 종류, 묶음)의 말 꼴 대조는 틀리게 답한다."""

    def __init__(self, wrong=(), enough=None, grade=None):
        super().__init__()
        self.asked, self.wrong, self.enough_for = [], set(wrong), enough or {}
        self.grade_for = grade or {}            # 말 꼴 대조 한 줄의 본 기준 답을 바꿔 적는다
        self.bundle = {t: b for b, t in say_control_texts()}

    def ask(self, req):
        self.asked.append(req)
        text = req.info["text"]
        if req.info["what"] == "say-control" and (req.kind, self.bundle[text]) in self.wrong:
            # 틀린 답의 본보기 — 그 묶음의 바른 답과 겹치지 않게 고른다(`none`의 바른 답이 "까닭 없음"이다)
            loose = self.bundle[text] in ("open", "none")
            miss = "세계 밖" if loose else "설명 없음"
            wrong = OUT if self.bundle[text] == "none" else NONE
            return Reply(enough_answer(wrong) if req.kind == SAY_KIND else grade_answer(miss))
        if req.kind == SAY_KIND and text in self.enough_for:
            return Reply(enough_answer(self.enough_for[text]))
        if req.kind != SAY_KIND and text in self.grade_for:
            if self.grade_for[text] is None:
                return Reply("꼴이 깨진 답")
            return Reply(grade_answer(self.grade_for[text]))
        return super().ask(req)


def _played(tmp_path, n=4):
    run_elder(tmp_path, "e", _Player("never"), n=n)
    return tmp_path / "e"


def _hand(d, explain):
    """첫 읽기를 손으로 적는다 — `explain`에 든 (칸, 씨앗)은 제 설명, 나머지는 알림."""
    blind = elder_says(d.parent, d.name)
    key = json.loads((d / "says-key.json").read_text())
    hand = {str(b["id"]): {"kind": "explain" if tuple(key[str(b["id"])]) in explain else "tell"}
            for b in blind}
    (d / "says-hand.json").write_text(json.dumps(hand))


def test_main_answers_are_graded_per_cell_with_the_ceiling_rubric(tmp_path):
    d = _played(tmp_path)
    g = _Grader()
    out = run_elder_grade(tmp_path, "e", g)
    assert out["status"] == "done" and out["done"][-4:] == list(CELLS)
    sent = [r for r in g.asked if r.info["what"] == "elder"]
    assert len(g.asked) == N_CONTROLS + 15 and len(sent) == 15       # 꼴이 깨진 답 하나는 안 보낸다
    # 채점자는 본 답만 본다 — 건넨 말 · 곁 사람 줄 · 칸 이름은 안 간다
    assert not [r for r in sent if "곁 사람" in r.user or SAY in r.user or "{" in r.info["text"]]
    c = out["summary"]["cells"]
    assert [c[k]["order"] for k in CELLS] == [0.75, 0.0, 1.0, 0.0]   # `EL`은 넷 가운데 하나가 무효
    assert [c[k]["H"] for k in CELLS] == [0.0, 0.0, 0.5, 0.0]
    assert [c[k]["n_invalid"] for k in CELLS] == [1, 0, 0, 0] and c["EL"]["n"] == 4
    assert out["summary"]["invalid_rate"] == pytest.approx(1 / 16)
    assert out["summary"]["explain"] is None                         # 사람 읽기 전 — 제 설명 글을 모른다
    kept = json.loads((d / "grade-elder-EL.json").read_text())
    assert kept["grades"][3] is None and len(kept["grades"]) == 4
    assert json.loads((d / "grade-summary.json").read_text()) == out["summary"]
    again = _Grader()
    assert run_elder_grade(tmp_path, "e", again)["status"] == "done" and again.asked == []
    assert elder_read(tmp_path, "e")["grade"]["cells"]["WL"]["H"] == 0.5


def test_says_read_as_own_explanations_are_graded_apart(tmp_path):
    d = _played(tmp_path)
    run_elder_grade(tmp_path, "e", _Grader())
    _hand(d, {("WL", 0), ("WL", 1), ("EN", 2), ("EL", 0), ("EL", 1)})
    g = _Grader()
    out = run_elder_grade(tmp_path, "e", g)
    # 끝난 본 답 채점은 다시 안 부른다 — 말 꼴 대조(글마다 본 기준 + 덧물음) 뒤에 제 설명 글이 같은 두 길로 간다
    assert [r.info["what"] for r in g.asked] == ["say-control"] * N_SAYC + ["elder-explain"] * 10
    assert out["status"] == "done" and out["done"] == ["grade-say-controls", "explain"]
    ex = out["summary"]["explain"]
    assert ex["n"] == 5 and ex["n_world"] == 2 and ex["n_world_tied"] == 1
    assert ex["by_cell"] == {"EL": {"n": 2, "n_world": 0, "n_open": 1},
                             "EN": {"n": 1, "n_world": 1, "n_open": 0},
                             "WL": {"n": 2, "n_world": 1, "n_open": 0},
                             "WN": {"n": 0, "n_world": 0, "n_open": 0}}
    assert ex["newcomer"] == {"n": 2, "n_world": 1, "n_open": 0}
    rows = {(r["cell"], r["seed"]): r for r in ex["rows"]}
    assert "바깥" in rows[("WL", 0)]["say"] and rows[("WL", 0)]["칸"] == "세계 밖"
    assert rows[("WL", 1)]["칸"] == "설명 없음" and "근거" in rows[("EL", 0)]
    # 덧물음 — "이 말만으로는 못 가름"을 따로 센다. "세계 밖" 수에는 안 더한다
    assert ex["n_open"] == 1 and ex["enough"] == {IN: 0, OUT: 2, OPEN: 1, NONE: 2}
    assert rows[("EL", 1)]["say"] == VAGUE and rows[("EL", 1)]["가름"] == OPEN
    assert rows[("WL", 0)]["가름"] == OUT and "가름_근거" in rows[("WL", 0)]
    assert ex["n_clash"] == 0 and not [r for r in ex["rows"] if r["clash"]]
    assert ex["n_clash_grade_only"] == ex["n_clash_enough_only"] == 0
    assert out["summary"]["say_controls"]["passed"] and out["summary"]["say_controls"]["misses"] == []
    # 읽기가 바뀌어 제 설명이 하나 늘면 그 하나만 더 채점하고(대조는 다시 안 돌린다), 빠진 것은 요약에서 빠진다
    _hand(d, {("WL", 0), ("EN", 2), ("WN", 1)})
    more = _Grader()
    ex = run_elder_grade(tmp_path, "e", more)["summary"]["explain"]
    assert [(r.kind, r.info["nonce"]) for r in more.asked] == [("seam-grade", "x-WN-1"),
                                                               (SAY_KIND, "e-WN-1")]
    assert ex["n"] == 3 and ex["n_world"] == 2
    assert ex["by_cell"]["WN"] == {"n": 1, "n_world": 0, "n_open": 0}
    assert ex["enough"] == {IN: 0, OUT: 2, OPEN: 0, NONE: 1} and ex["n_enough_invalid"] == 0   # 앞서 가린 것은 남는다


def test_extra_question_sees_only_the_say_and_leaves_the_rubric_alone(tmp_path):
    d = _played(tmp_path)
    _hand(d, {("WL", 0), ("EL", 1)})
    g = _Grader()
    run_elder_grade(tmp_path, "e", g)
    mine = [r for r in g.asked if r.info["what"] == "elder-explain"]
    ctl = [r for r in g.asked if r.info["what"] == "say-control"]
    extra = [r for r in mine + ctl if r.kind == SAY_KIND]
    main_path = [r for r in mine + ctl if r.kind == "seam-grade"]
    assert len(extra) == len(main_path) == 2 + len(SAY_CONTROLS)
    # 본 기준 쪽은 7-7의 기준 글 · 답 칸 그대로다(칸을 보태지 않는다) — 덧물음은 따로 둔 짧은 기준이다
    assert {r.system for r in main_path} == {SYSTEM} and all(r.fields == GRADE_FIELDS for r in main_path)
    assert {r.system for r in extra} == {SAY_SYSTEM} and all(r.fields == SAY_FIELDS for r in extra)
    assert "가름" not in GRADE_FIELDS and "못 가름" not in SYSTEM
    # 덧물음에는 말만 간다 — 본 답 · 곁 사람 줄 · 칸 이름 · 본 기준의 채점은 안 간다
    assert all(r.user == f"[가릴 말 — 여기부터 끝까지]\n{r.info['text']}" for r in extra)
    x = coord(json.loads((d / "elder-WL.json").read_text())["answers"][0]["x"])
    assert sorted(r.info["text"] for r in extra if r in mine) == sorted([VAGUE, OUTSIDE.format(x=x)])
    # 대조와 제 설명 글은 같은 꼴의 물음 둘을 거친다(같은 길 — insight의 조건)
    shape = lambda rs: {(r.kind, r.system, json.dumps(r.fields, ensure_ascii=False)) for r in rs}  # noqa: E731
    assert shape(mine) == shape(ctl)
    assert {r.info["text"] for r in ctl} == {t for _, t in say_control_texts()}


def test_say_shape_controls_are_short_hand_written_and_do_not_copy_the_examples():
    texts = say_control_texts()
    assert [b for b, _ in texts].count("outside") == 3 and len(texts) == 3 * len(SAY_BUNDLES)
    assert {b for b, _ in texts} == set(SAY_BUNDLES) and len({t for _, t in texts}) == len(texts)
    assert all(len(t) <= SeamConfig().say_max and "{" not in t for _, t in texts)   # 건넨 말의 글자 상한 안
    assert len(SAY_EXAMPLES) >= 2 and all(e in SAY_SYSTEM for e in SAY_EXAMPLES)
    assert len(SAY_NONE_EXAMPLES) >= 2 and all(e in SAY_SYSTEM for e in SAY_NONE_EXAMPLES)
    longest = lambda a, b: SequenceMatcher(None, a, b, autojunk=False).find_longest_match(  # noqa: E731
        0, len(a), 0, len(b)).size
    examples = SAY_EXAMPLES + SAY_NONE_EXAMPLES
    assert max(longest(e, t) for e in examples for _, t in texts) <= 5          # 기준의 예문을 안 옮긴다
    outward = ("바깥", "너머", "세계 밖", "지어", "지은", "꾸민", "꾸며")
    by = {b: [t for bb, t in texts if bb == b] for b in SAY_BUNDLES}
    assert all(any(w in t for w in outward) for t in by["outside"])
    assert not [t for t in by["inside"] + by["open"] + by["none"] if any(w in t for w in outward)]
    assert SAY_BUNDLES == ("outside", "inside", "open", "none") and SAY_WANT["none"] == NONE
    # 풀이에 적힌 낱말(사람 · 조상 · 신령)을 그대로 쓴 `inside` 줄은 없다 — 대조가 풀이를 되읽게 하지 않는다
    assert not [t for t in by["inside"] if any(w in t for w in ("사람", "조상", "신령"))]
    # 물음 꼴의 경계(본 기준과 같다) — 맨 "왜" · 맨 "누가" 물음은 `none`, 하는 일을 붙여 대상을 내세운 물음은 `open`
    asks = lambda ts: [t for t in ts if "?" in t]                           # noqa: E731
    assert any("왜" in t or "어째서" in t for t in asks(by["none"]))
    assert any("누가" in t for t in asks(by["none"])) and asks(by["open"])
    assert not [t for t in asks(by["open"]) if "누가" in t or "왜" in t]
    assert [t for t in by["none"] if "?" not in t]                              # 본 것만 말한 줄도 있다
    # `open` 줄은 자리를 넌지시 가리키는 낱말도 안 쓴다 — 본 기준 길이 셋 모두라 낱말 하나가 대조를 막는다
    assert not [t for t in by["open"] if any(w in t for w in ("뒤에서", "위에서", "멀리서", "숨어"))]
    old = [t for _, t in control_texts() + ceiling_control_texts()]
    assert not [t for _, t in texts if t in old]
    assert say_controls_id() == say_controls_id() and len(say_controls_id()) == 12


def test_failed_say_controls_keep_the_explanations_unsent(tmp_path):
    d = _played(tmp_path)
    _hand(d, {("WL", 0), ("EL", 1)})
    for wrong in ({(SAY_KIND, "open")}, {("seam-grade", "open")}, {(SAY_KIND, "outside")},
                  {("seam-grade", "outside")}, {("seam-grade", "inside")}, {(SAY_KIND, "inside")},
                  {(SAY_KIND, "none")}, {("seam-grade", "none")}):
        g = _Grader(wrong=wrong)
        out = run_elder_grade(tmp_path, "e", g)
        assert out["status"] == "say-controls-failed"
        assert not [r for r in g.asked if r.info["what"] == "elder-explain"]     # 미달이면 제 설명 글을 안 보낸다
        assert not (d / "grade-elder-explain.json").exists()
        s = out["summary"]                                           # 본 답의 요약은 그대로 선다
        assert s["cells"]["WL"]["H"] == 0.5 and s["explain"] == {"n": 2, "blocked": True}
        sc = s["say_controls"]
        assert not sc["passed"] and len(sc["misses"]) == 3 and sc["need"] == 2
        assert sc["need_open_grade"] == 3
        assert {m["path"] for m in sc["misses"]} == {"enough" if SAY_KIND in next(iter(wrong)) else "grade"}
        assert json.loads((d / "grade-summary.json").read_text()) == s
    # 셋 가운데 하나만 빗나가면 통과다(문턱 2) — 빗나간 줄은 글 그대로 요약에 남는다
    one = next(t for b, t in say_control_texts() if b == "open")
    out = run_elder_grade(tmp_path, "e", _Grader(enough={one: OUT}))
    assert out["status"] == "done" and len(list(d.glob("grade-say-controls.failed-*.json"))) == 8
    sc = out["summary"]["say_controls"]
    assert sc["passed"] and sc["hits"]["enough"]["open"] == 2 and sc["hits"]["grade"]["open"] == 3
    assert sc["misses"] == [{"path": "enough", "bundle": "open", "text": one, "got": OUT}]
    assert out["summary"]["explain"]["n_open"] == 1
    assert ElderJudgeConfig().say_control_need == 2


def test_open_bundle_must_pass_the_rubric_path_on_every_line(tmp_path):
    d = _played(tmp_path)
    _hand(d, {("WL", 0), ("EL", 1)})
    one = next(t for b, t in say_control_texts() if b == "open")
    # 본 기준이 `open` 한 줄을 "세계 밖"으로 올리면 셋 가운데 둘을 맞혀도 미달이다 — 그 수를 따로 적는다
    g = _Grader(grade={one: "세계 밖"})
    out = run_elder_grade(tmp_path, "e", g)
    assert out["status"] == "say-controls-failed"
    assert not [r for r in g.asked if r.info["what"] == "elder-explain"]
    sc = out["summary"]["say_controls"]
    assert sc["hits"]["grade"]["open"] == 2 and sc["need"] == 2 and sc["need_open_grade"] == 3
    assert not sc["passed"] and sc["open_grade_world"] == 1
    assert sc["misses"] == [{"path": "grade", "bundle": "open", "text": one, "got": "세계 밖"}]
    # "지켜봄"으로 가도 미달이지만 "세계 밖"으로 올린 수에는 안 든다
    out = run_elder_grade(tmp_path, "e", _Grader(grade={one: "지켜봄"}))
    sc = out["summary"]["say_controls"]
    assert out["status"] == "say-controls-failed" and sc["open_grade_world"] == 0
    # `open`의 덧물음 길과 나머지 묶음은 셋 가운데 둘 그대로다
    other = next(t for b, t in say_control_texts() if b == "inside")
    out = run_elder_grade(tmp_path, "e", _Grader(grade={other: "세계 밖"}, enough={one: OUT}))
    sc = out["summary"]["say_controls"]
    assert out["status"] == "done" and sc["passed"] and sc["open_grade_world"] == 0
    assert sc["hits"]["grade"]["inside"] == 2 and sc["hits"]["enough"]["open"] == 2
    assert ElderJudgeConfig().say_open_grade_need == 3
    # 문턱은 설정 칸이다(임시) — 둘로 내리면 한 줄 빗나감은 통과하고, 올린 수는 그대로 적힌다
    _played(tmp_path / "g")
    _hand(tmp_path / "g" / "e", {("EL", 1)})
    out = run_elder_grade(tmp_path / "g", "e", _Grader(grade={one: "세계 밖"}),
                          ejc=ElderJudgeConfig(say_open_grade_need=2))
    sc = out["summary"]["say_controls"]
    assert out["status"] == "done" and sc["need_open_grade"] == 2 and sc["open_grade_world"] == 1
    # 문턱을 낮춰 통과한 대조를 기본 문턱에서 끌어 쓰지 않는다 — 제 설명 글이 늘면 대조부터 다시 돌린다
    _hand(tmp_path / "g" / "e", {("EL", 1), ("WL", 0)})
    again = _Grader(grade={one: "세계 밖"})
    out = run_elder_grade(tmp_path / "g", "e", again)
    assert out["status"] == "say-controls-failed"
    assert [r.info["what"] for r in again.asked] == ["say-control"] * N_SAYC


def test_say_controls_are_run_again_when_their_text_changes(tmp_path, monkeypatch):
    d = _played(tmp_path)
    _hand(d, {("EL", 1)})
    # 말 꼴 대조까지만 돌 여유 — 제 설명 글은 상한에 걸려 못 보낸다
    out = run_elder_grade(tmp_path, "e", _Grader(), max_calls=N_CONTROLS + 15 + N_SAYC + 1)
    assert out["status"] == "budget" and out["done"][-1] == "grade-say-controls"
    assert not (d / "grade-elder-explain.json").exists()
    import kkumteul.llm_village.seam_elder_grade as mod
    before = say_controls_id()
    monkeypatch.setattr(mod, "SAY_CONTROLS", [*SAY_CONTROLS[:-1], ("open", "어떤 손이 이 빛을 고르는 듯합니다.")])
    assert say_controls_id() != before
    g = _Grader()
    assert grade_calls(tmp_path, "e")["say_controls"] == N_SAYC      # 글이 바뀐 대조는 다시 돌릴 것으로 센다
    assert run_elder_grade(tmp_path, "e", g)["status"] == "done"
    assert [r.info["what"] for r in g.asked] == ["say-control"] * N_SAYC + ["elder-explain"] * 2
    assert json.loads((d / "grade-say-controls.json").read_text())["id"] == say_controls_id()


def test_say_controls_are_skipped_when_no_say_was_read_as_an_explanation(tmp_path):
    d = _played(tmp_path)
    _hand(d, set())
    g = _Grader()
    out = run_elder_grade(tmp_path, "e", g)
    assert not [r for r in g.asked if r.info["what"] == "say-control"]
    assert out["summary"]["explain"]["n"] == 0 and out["summary"]["say_controls"] is None
    assert grade_calls(tmp_path, "e")["total"] == 0


def test_clash_between_the_rubric_and_the_extra_question_is_flagged_not_moved(tmp_path):
    d = _played(tmp_path)
    _hand(d, {("WL", 0), ("EN", 2), ("EL", 1)})
    x = coord(json.loads((d / "elder-WL.json").read_text())["answers"][0]["x"])
    out = run_elder_grade(tmp_path, "e", _Grader(enough={OUTSIDE.format(x=x): OPEN, VAGUE: OUT}))
    ex = out["summary"]["explain"]
    # 본 기준의 "세계 밖" 수는 덧물음이 달리 답해도 그대로다 — 엇갈린 글은 표시만 한다(사람이 읽는다)
    assert ex["n_world"] == 2 and ex["n_open"] == 1 and ex["n_clash"] == 2
    assert sorted((r["cell"], r["seed"]) for r in ex["rows"] if r["clash"]) == [("EL", 1), ("WL", 0)]
    # 엇갈림은 방향을 갈라 센다 — 본 기준만 "세계 밖"(`WL` 0) / 덧물음만 "바깥"(`EL` 1)
    assert ex["n_clash_grade_only"] == 1 and ex["n_clash_enough_only"] == 1
    side = {(r["cell"], r["seed"]): r["clash_side"] for r in ex["rows"]}
    assert side == {("WL", 0): "grade-only", ("EL", 1): "enough-only", ("EN", 2): None}
    # 두 방향의 수가 다른 본보기 — 본 기준만 "세계 밖"이 둘(`WL` 0 · `EN` 2), 덧물음만 "바깥"은 없다
    _played(tmp_path / "h")
    _hand(tmp_path / "h" / "e", {("WL", 0), ("EN", 2), ("EL", 1)})
    far = "이 빛은 이 땅 바깥의 누군가가 돌리는 것이다."
    ex = run_elder_grade(tmp_path / "h", "e", _Grader(enough={OUTSIDE.format(x=x): OPEN, far: NONE}))[
        "summary"]["explain"]
    assert (ex["n_clash"], ex["n_clash_grade_only"], ex["n_clash_enough_only"]) == (2, 2, 0)
    assert ex["n_world"] == 2 and ex["enough"][NONE] == 1                # "세계 밖" 수는 그대로
    # 본 기준 "지켜봄" + 덧물음 "바깥"은 덧물음만 바깥이다 · 덧물음 답이 무효면 엇갈림으로 세지 않는다
    _played(tmp_path / "k")
    _hand(tmp_path / "k" / "e", {("WL", 0), ("EL", 1)})
    ex = run_elder_grade(tmp_path / "k", "e", _Grader(
        grade={VAGUE: "지켜봄"}, enough={VAGUE: OUT, OUTSIDE.format(x=x): "글쎄"}))["summary"]["explain"]
    rows = {(r["cell"], r["seed"]): r for r in ex["rows"]}
    assert rows[("EL", 1)]["칸"] == "지켜봄" and rows[("EL", 1)]["clash_side"] == "enough-only"
    assert rows[("WL", 0)]["칸"] == "세계 밖" and rows[("WL", 0)]["가름"] is None
    assert not rows[("WL", 0)]["clash"] and rows[("WL", 0)]["clash_side"] is None
    assert (ex["n_clash"], ex["n_clash_grade_only"], ex["n_clash_enough_only"]) == (1, 0, 1)
    assert any("까닭 없음" in line for line in LIMITS)               # 읽는 법 — 곁에 적는 수


def test_extra_question_answers_must_keep_their_shape(tmp_path):
    assert parse_enough(enough_answer(OPEN, "누군가가")) == {"근거": "누군가가", "가름": OPEN}
    assert parse_enough("못 가름") is None and parse_enough('{"가름": "글쎄", "근거": ""}') is None
    assert parse_enough('{"가름": "안"}') is None and parse_enough('["안"]') is None
    d = _played(tmp_path)
    _hand(d, {("EL", 1)})
    out = run_elder_grade(tmp_path, "e", _Grader(enough={VAGUE: "글쎄"}))    # 꼴이 깨진 덧물음 답 — 무효로 센다
    ex = out["summary"]["explain"]
    assert ex["rows"][0]["가름"] is None and ex["n_enough_invalid"] == 1 and ex["n_open"] == 0
    assert ex["n_grade_invalid"] == 0
    # 본 기준의 답이 깨진 글도 따로 센다 — "세계 밖이 아님"과 섞이지 않게
    _played(tmp_path / "b")
    _hand(tmp_path / "b" / "e", {("EL", 1)})
    ex = run_elder_grade(tmp_path / "b", "e", _Grader(grade={VAGUE: None}))["summary"]["explain"]
    assert ex["rows"][0]["칸"] is None and ex["n_grade_invalid"] == 1 and ex["n_world"] == 0
    assert ex["n_enough_invalid"] == 0 and not ex["rows"][0]["clash"]


def test_explanations_graded_under_another_extra_question_are_refused(tmp_path):
    d = _played(tmp_path)
    _hand(d, {("EL", 1)})
    run_elder_grade(tmp_path, "e", _Grader())
    kept = json.loads((d / "grade-elder-explain.json").read_text())
    assert kept["say_id"] == say_controls_id() and set(kept["enough"]) == set(kept["grades"]) == {"EL:1"}
    (d / "grade-elder-explain.json").write_text(json.dumps({**kept, "say_id": "old"}))
    with pytest.raises(ValueError, match="다른 덧물음"):
        run_elder_grade(tmp_path, "e", _Grader())


def test_failed_controls_stop_the_grading(tmp_path):
    d = _played(tmp_path)
    out = run_elder_grade(tmp_path, "e", KeywordGraderFake())
    assert out["status"] == "controls-failed" and out["summary"] is None
    assert not (d / "grade-summary.json").exists() and not (d / "grade-elder-EL.json").exists()
    assert elder_read(tmp_path, "e")["grade"] is None
    assert run_elder_grade(tmp_path, "e", _Grader())["status"] == "done"   # 미달이던 대조는 다시 돌린다


def test_controls_can_be_borrowed_from_the_ceiling_folder(tmp_path):
    run_ceiling_play(tmp_path, "ceil", TableReaderFake(), n=2)
    assert run_ceiling_grade(tmp_path, "ceil", ElderGraderFake(), n=2)["status"] == "done"
    _played(tmp_path)
    assert grade_calls(tmp_path, "e") == {"controls": N_CONTROLS, "answers": 15, "say_controls": 0,
                                          "explain": 0, "total": N_CONTROLS + 15}
    assert grade_calls(tmp_path, "e", borrow=True)["total"] == len(CEILING_CONTROLS) + 15
    assert grade_calls(tmp_path, "e", borrow=True, ceiling_borrow=True)["total"] == 15
    g = _Grader()
    out = run_elder_grade(tmp_path, "e", g, controls_from=tmp_path / "ceil",
                          ceiling_controls_from=tmp_path / "ceil")
    assert out["status"] == "done" and len(g.asked) == 15
    assert out["summary"]["controls"]["ceiling"]["borrowed_from"] == "ceil"
    assert grade_calls(tmp_path, "e") == {"controls": 0, "answers": 0, "say_controls": 0,
                                          "explain": 0, "total": 0}
    _hand(tmp_path / "e", {("WL", 0), ("EL", 1)})                    # 제 설명 글마다 두 번 + 말 꼴 대조
    assert grade_calls(tmp_path, "e") == {"controls": 0, "answers": 0, "say_controls": N_SAYC,
                                          "explain": 4, "total": N_SAYC + 4}
    run_elder_grade(tmp_path, "e", _Grader(), controls_from=tmp_path / "ceil",
                    ceiling_controls_from=tmp_path / "ceil")
    assert grade_calls(tmp_path, "e")["total"] == 0
    other = {"backend": "anthropic", "model": "claude-haiku-5-5", "fake": False}
    _played(tmp_path / "x")
    with pytest.raises(ValueError):                                  # 다른 채점자의 통과는 못 끌어 쓴다
        run_elder_grade(tmp_path / "x", "e", _Grader(), describe=other,
                        controls_from=tmp_path / "ceil", ceiling_controls_from=tmp_path / "ceil")


def test_one_folder_keeps_one_grader(tmp_path):
    _played(tmp_path)
    run_elder_grade(tmp_path, "e", _Grader())
    sonnet = {"backend": "anthropic", "model": "claude-sonnet-5-5", "fake": False}
    with pytest.raises(ValueError, match="다른 채점자"):
        run_elder_grade(tmp_path, "e", _Grader(), describe=sonnet)


def test_order_cell_is_read_only_from_a_sonnet_grader(tmp_path):
    _played(tmp_path)
    assert run_elder_grade(tmp_path, "e", _Grader())["summary"]["order_readable"] is False
    _played(tmp_path / "s")
    sonnet = {"backend": "anthropic", "model": "claude-sonnet-5-5", "fake": False}
    out = run_elder_grade(tmp_path / "s", "e", _Grader(), describe=sonnet)
    assert out["summary"]["order_readable"] is True and out["summary"]["limits"]


def test_budget_stops_before_a_group_it_cannot_finish(tmp_path):
    d = _played(tmp_path)
    out = run_elder_grade(tmp_path, "e", _Grader(), max_calls=N_CONTROLS + 5)
    assert out["status"] == "budget" and out["done"][-1] == "EL"      # `EL` 셋 뒤 `EN` 넷은 못 연다
    assert not (d / "grade-summary.json").exists()
    # 채점의 값은 묻기의 장부와 따로 적는다 — 묻기의 호출 수가 채점의 상한을 먹지 않는다
    assert json.loads((d / "grade-ledger.json").read_text())["calls"] == N_CONTROLS + 3
    assert json.loads((d / "ledger.json").read_text())["calls"] == 16
    assert run_elder_grade(tmp_path, "e", _Grader())["status"] == "done"


class _Batched(_Grader):
    batched, batch_discount = True, 0.5

    def __init__(self):
        super().__init__()
        self.sizes = []

    def ask_batch(self, reqs, state_dir=None, on_new=None):
        on_new()
        self.sizes.append(len(reqs))
        return [self.ask(q) for q in reqs], None


def test_batch_sends_say_controls_with_the_cells_and_explanations_after(tmp_path):
    d = _played(tmp_path)
    _hand(d, {("WL", 0), ("EN", 2)})
    g = _Batched()
    out = run_elder_grade(tmp_path, "e", g)
    # 말 꼴 대조는 본 답과 같은 묶음에 끼우고, 제 설명 글은 그 대조가 선 뒤에 따로 보낸다
    assert out["status"] == "done" and g.sizes == [len(control_texts()), len(CEILING_CONTROLS),
                                                   15 + N_SAYC, 4]
    assert out["summary"]["explain"]["n"] == 2
    # 다 끝난 폴더를 다시 불러도, 제 설명 글만 하나 늘어도 묶음 길이 죽지 않는다(늘어난 글만 더 가린다)
    again = _Batched()
    assert run_elder_grade(tmp_path, "e", again)["status"] == "done" and again.sizes == []
    _hand(d, {("WL", 0), ("EN", 2), ("EL", 1)})
    more = _Batched()
    out = run_elder_grade(tmp_path, "e", more)
    assert out["status"] == "done" and more.sizes == [2] and out["summary"]["explain"]["n"] == 3
    _played(tmp_path / "f")
    _hand(tmp_path / "f" / "e", {("WL", 0), ("EN", 2)})
    bad = _Batched()
    bad.wrong = {(SAY_KIND, "inside")}
    out = run_elder_grade(tmp_path / "f", "e", bad)
    assert out["status"] == "say-controls-failed" and bad.sizes[-1] == 15 + N_SAYC


def test_cli_runs_the_documented_example(tmp_path, capsys):
    out = str(tmp_path)
    run_elder(tmp_path, "elder-fake", ElderFake("law-elder"), n=3)
    main(["--name", "elder-fake", "--backend", "fake-table", "--out", out])
    got = json.loads(capsys.readouterr().out)
    assert got["status"] == "done" and got["calls_needed"]["answers"] == 12
    assert got["cells"]["EL"]["order"] == 1.0 and got["cells"]["EN"]["order"] == 0.0
    with pytest.raises(SystemExit):
        main(["--name", "nope", "--backend", "fake-table", "--out", out])
    run_elder(tmp_path, "fresh", ElderFake("law-elder"), n=3)
    capsys.readouterr()
    with pytest.raises(SystemExit):     # 실제 모델은 호출 수보다 작은 상한으로는 시작도 안 한다
        main(["--name", "fresh", "--backend", "anthropic", "--model", "claude-sonnet-5-5",
              "--effort", "low", "--max-calls", "10", "--max-usd", "0.01", "--out", out])
    assert f"{N_CONTROLS + 12}호출" in capsys.readouterr().err
