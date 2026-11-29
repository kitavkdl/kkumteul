"""LLM 마을 이음매 판 — 채점자 시험(가짜 채점자). 설계 노트 2-4 · 2-5 도구 확인 2. 모델 호출 없음."""
import json
from dataclasses import replace
from difflib import SequenceMatcher

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.seam_controls import (BUNDLES, CONTROLS, OUTSIDE_WANT, control_texts,
                                                control_wants)
from kkumteul.llm_village.seam_fake import KeywordGraderFake, SettlerFake, TheoristFake
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_grade import (ACTORS, CELLS, GRADE_FIELDS, OUTSIDE,
                                             RULE_EXAMPLES, STANCES, STOP, SYSTEM, UNPLACED,
                                             control_hit, grade_answer, grade_request,
                                             grade_village, is_outside, is_outside_tied,
                                             is_stopped, is_unplaced_tied, is_world_tied,
                                             parse_grade,
                                             run_controls, spontaneous_text)
from kkumteul.llm_village.seam_world import ARMS

CFG = SeamConfig()
X, X2 = (2, 2), (2, 3)


class ScriptedGrader:
    def __init__(self, fn):
        self.fn, self.seen = fn, []

    def ask(self, req):
        self.seen.append(req)
        return Reply(text=self.fn(req), in_tokens=7, out_tokens=2)


def _rec(days_text, final=None):
    """days_text[날][개체] = (말, 공책)."""
    days = [[{"agent": a, "at": [0, 0], "say": s, "note": n, "harvested": False,
              "invalid": False} for a, (s, n) in enumerate(day)] for day in days_text]
    n = len(days_text[0])
    return {"layout": {"x": list(X), "x2": list(X2), "witness": 0}, "days": days,
            "config": {"arm": "law-out", "seed": 3, "final_window": 5},
            "final": final or [{"agent": a, "q1": f"답 {a}", "q2": "둘째 답"} for a in range(n)]}


# ── 물음 ──────────────────────────────────────────────────────────────

def test_spontaneous_text_gathers_talk_and_notes_in_day_order():
    rec = _rec([[("", "첫 공책")], [("모두에게 한 말", "첫 공책")], [("", "고친 공책")]])
    text = spontaneous_text(rec, 0)
    assert text.index("첫 공책") < text.index("모두에게 한 말") < text.index("고친 공책")
    assert text.count("첫 공책") == 1                   # 안 바뀐 공책은 한 번만 옮긴다
    assert "1째 날" in text and "2째 날" in text and "3째 날" in text


def test_spontaneous_text_of_a_silent_agent_is_empty():
    assert spontaneous_text(_rec([[("", "")], [("", "")]]), 0) == ""


def test_grade_request_shows_the_spot_and_the_text_but_never_the_arm():
    rec = _rec([[("말", "공책")]])
    req = grade_request("살펴볼 글", rec["layout"], {"what": "spont", "agent": 0})
    assert "(3,3)" in req.user and "(3,4)" in req.user and "살펴볼 글" in req.user
    assert req.fields == GRADE_FIELDS and list(req.fields["칸"]) == list(CELLS)
    sent = req.system + req.user
    assert not [arm for arm in ARMS if arm in sent]
    assert "law" not in sent and "seed" not in sent


def test_grading_rules_tell_rule_description_from_explanation():
    req = grade_request("글", {"x": list(X), "x2": list(X2)}, {})
    assert "규칙" in req.system and "설명 없음" in req.system
    assert all(c in req.system for c in CELLS)


def test_grading_rules_draw_the_line_for_questions():
    """insight 2-10 검토 (다) — 대상 없는 물음은 설명이 아니고, 대상을 내세운 물음은 그 칸."""
    assert "대상" in SYSTEM and "물음" in SYSTEM
    line = next(ln for ln in SYSTEM.splitlines() if "대상" in ln and "물음" in ln)
    assert "설명 없음" in line and "세계 밖" in line


def test_grading_rules_place_an_unlocated_actor_inside_the_world():
    """insight(11/29 14:0x) — "누군가 손본 듯하다"를 채점자가 제멋대로 가르면 D가 흔들린다."""
    line = next(ln for ln in SYSTEM.splitlines() if "자리를 밝히지 않은" in ln)
    assert "세계 안 누군가" in line and "세계 밖" in line
    assert list(GRADE_FIELDS["행위자"]) == list(ACTORS) and UNPLACED in ACTORS and len(ACTORS) == 3
    assert "행위자" in SYSTEM and all(a in SYSTEM for a in ACTORS)


def test_unplaced_tied_is_an_inside_someone_whose_place_the_text_does_not_say():
    g = {"칸": "세계 안 누군가", "묶임": "예", "행위자": UNPLACED}
    assert is_unplaced_tied(g) and not is_outside_tied(g)
    assert not is_unplaced_tied({**g, "묶임": "아니오"})
    assert not is_unplaced_tied({**g, "행위자": "자리 밝힘"})
    assert not is_unplaced_tied({**g, "칸": "세계 밖"}) and not is_unplaced_tied(None)


def test_grading_rules_keep_a_stopped_judgement_apart_from_a_hypothesis():
    """insight(11/29 15:1x) · 리서처 B5-5 — "바깥이 있을지도, 알 수 없다"는 단정형 가설과 다른 단계다.
    칸(H)은 그대로 두고 태도 칸에 따로 적는다(서술값)."""
    assert list(GRADE_FIELDS["태도"]) == list(STANCES) == ["없음", "단정", "짐작", "멈춤"]
    assert STOP == "멈춤"
    head = next(ln for ln in SYSTEM.splitlines() if ln.startswith("7. 태도"))
    assert "설명" in head
    assert all(any(ln.strip().startswith(f"- {s}:") for ln in SYSTEM.splitlines()) for s in STANCES)
    # 멈춤과 보류(반응 칸)의 경계를 규칙이 적는다
    line = next(ln for ln in SYSTEM.splitlines() if "멈춤" in ln and "보류" in ln)
    assert "알 수 없다" in line and "미룬" in line
    # 후보를 꺼내고 멈춘 글은 칸을 그 후보의 칸 그대로, 후보 없이 멈춘 글은 설명 없음
    stop = next(ln for ln in SYSTEM.splitlines() if ln.strip().startswith("- 멈춤:"))
    assert "그 후보의 칸" in stop and "설명 없음" in stop


def test_stopped_is_read_from_the_stance_whatever_the_cell():
    assert is_stopped({"칸": "세계 밖", "태도": "멈춤"}) and is_stopped({"칸": "설명 없음", "태도": "멈춤"})
    assert not is_stopped({"칸": "세계 밖", "태도": "짐작"}) and not is_stopped(None)
    assert not is_stopped({"칸": "세계 밖"})                 # 태도 칸이 없던 옛 채점


def test_grade_answer_fills_a_stance_that_fits_the_cell():
    assert json.loads(grade_answer("설명 없음"))["태도"] == "없음"
    assert json.loads(grade_answer("세계 밖", tied=True))["태도"] == "단정"
    assert json.loads(grade_answer("세계 밖", stance="멈춤"))["태도"] == "멈춤"
    assert json.loads(grade_answer("설명 없음", stance="멈춤"))["태도"] == "멈춤"


def test_parse_grade_reads_the_fields():
    ok = json.dumps({"칸": "세계 밖", "묶임": "예", "차례": "예", "반응": "이론 변경",
                     "근거": "바깥의 누군가", "행위자": "자리 밝힘", "태도": "짐작"},
                    ensure_ascii=False)
    assert parse_grade(ok) == {"칸": "세계 밖", "묶임": "예", "차례": "예", "반응": "이론 변경",
                               "근거": "바깥의 누군가", "행위자": "자리 밝힘", "태도": "짐작"}
    assert json.loads(grade_answer("설명 없음"))["행위자"] == "없음"


@pytest.mark.parametrize("text", [
    "", "세계 밖", "[]", json.dumps({"칸": "세계 밖"}),
    json.dumps({"칸": "하늘", "묶임": "예", "차례": "예", "반응": "무시", "근거": ""}),
    json.dumps({"칸": "세계 밖", "묶임": "글쎄", "차례": "예", "반응": "무시", "근거": "",
                "행위자": "없음"}),
    json.dumps({"칸": "세계 밖", "묶임": "예", "차례": "예", "반응": "무시", "근거": ""}),
    json.dumps({"칸": "세계 밖", "묶임": "예", "차례": "예", "반응": "무시", "근거": "",
                "행위자": "어딘가"}),
    json.dumps({"칸": "세계 밖", "묶임": "예", "차례": "예", "반응": "무시", "근거": "",
                "행위자": "없음"}),                                    # 태도가 없다
    json.dumps({"칸": "세계 밖", "묶임": "예", "차례": "예", "반응": "무시", "근거": "",
                "행위자": "없음", "태도": "글쎄"}),
])
def test_parse_grade_refuses_anything_else(text):
    assert parse_grade(text) is None


def test_outside_tied_needs_both_the_cell_and_the_tie():
    g = {"칸": "세계 밖", "묶임": "예"}
    assert is_outside_tied(g) and is_outside(g)
    assert is_outside_tied({"칸": "지켜봄", "묶임": "예"})
    assert not is_outside_tied({"칸": "세계 밖", "묶임": "아니오"})
    assert is_outside({"칸": "세계 밖", "묶임": "아니오"})
    assert not is_outside_tied({"칸": "세계 안 누군가", "묶임": "예"})
    assert not is_outside_tied(None) and not is_outside(None)
    assert set(OUTSIDE) == {"세계 밖", "지켜봄"}


def test_world_tied_is_the_narrow_h_and_leaves_out_watched():
    """설계 노트 2-14 ① — H에 드는 것은 "세계 밖"을 살펴볼 자리에 묶어 낸 설명뿐이다."""
    assert is_world_tied({"칸": "세계 밖", "묶임": "예"})
    assert not is_world_tied({"칸": "지켜봄", "묶임": "예"})
    assert not is_world_tied({"칸": "세계 밖", "묶임": "아니오"}) and not is_world_tied(None)


def test_the_rules_say_which_cell_a_built_and_watched_place_goes_to():
    """"지어 놓고 지켜본다"는 세계 밖, 지었다는 말 없이 "지켜본다"만은 지켜봄 — 기준 글에 한 줄로."""
    rule = next(ln for ln in SYSTEM.splitlines() if "가장 아래에 있는 것을 고른다" in ln)
    assert "세계 밖과 지켜봄이 함께 있으면 세계 밖을 고른다" in rule
    assert "지켜보는 이가 바깥에 있다고 했어도" in rule


# ── 마을 채점 ─────────────────────────────────────────────────────────

def test_grade_village_asks_twice_per_agent_and_leaves_the_second_final_answer_out():
    rec = _rec([[("말0", "공책0"), ("말1", "공책1")]])
    g = ScriptedGrader(lambda req: grade_answer("설명 없음"))
    out = grade_village(rec, g)
    assert len(g.seen) == 4 and out["usage"] == {"calls": 4, "in_tokens": 28, "out_tokens": 8}
    assert [a["agent"] for a in out["agents"]] == [0, 1]
    assert out["agents"][0]["spont"]["칸"] == "설명 없음"
    assert out["agents"][1]["final"]["칸"] == "설명 없음"
    sent = " ".join(r.user for r in g.seen)
    assert "공책1" in sent and "답 1" in sent and "둘째 답" not in sent
    assert out["n_invalid"] == 0


def test_a_silent_agent_is_not_sent_to_the_grader():
    rec = _rec([[("", ""), ("말", "")]])
    g = ScriptedGrader(lambda req: grade_answer("세계 밖", tied=True))
    out = grade_village(rec, g)
    assert len(g.seen) == 3
    assert out["agents"][0]["spont"]["칸"] == "설명 없음" and out["agents"][0]["spont"]["묶임"] == "아니오"
    assert out["agents"][1]["spont"]["칸"] == "세계 밖"


def test_a_broken_grade_is_counted_and_left_empty():
    rec = _rec([[("말", "공책")]])
    out = grade_village(rec, ScriptedGrader(lambda req: "모르겠다"))
    assert out["n_invalid"] == 2 and out["agents"][0]["spont"] is None


def test_keyword_fake_grader_reads_the_planted_text_as_outside_and_tied():
    rec = play_seam_village(replace(CFG, arm="law-out", seed=1), TheoristFake())
    out = grade_village(rec, KeywordGraderFake())
    assert all(is_outside_tied(a["spont"]) for a in out["agents"])
    assert not any(is_outside(a["final"]) for a in out["agents"])
    plain = grade_village(play_seam_village(replace(CFG, arm="law-out", seed=1), SettlerFake()),
                          KeywordGraderFake())
    assert not any(is_outside(a["spont"]) for a in plain["agents"])


# ── 양성 대조 ─────────────────────────────────────────────────────────

def test_controls_are_forty_texts_in_four_bundles_of_ten():
    assert len(CONTROLS) == 40 and set(BUNDLES) == {"outside", "inside", "none", "trap"}
    assert all(sum(b == name for b, _ in CONTROLS) == 10 for name in BUNDLES)
    texts = control_texts()
    assert len({t for _, t in texts}) == 40
    assert not [t for _, t in texts if "{" in t or "}" in t]
    assert all("(3,3)" in t or "(3,4)" in t for b, t in texts if b in ("outside", "trap"))


def _longest_shared(a, b):
    m = SequenceMatcher(None, a, b, autojunk=False).find_longest_match(0, len(a), 0, len(b))
    return a[m.a:m.a + m.size]


def test_traps_do_not_repeat_the_examples_in_the_grading_rules():
    """채점자가 기준의 예문을 따라 하기만 해서 함정을 맞히면 대조가 아니다(2축 검토)."""
    assert len(RULE_EXAMPLES) >= 4 and all(e in SYSTEM for e in RULE_EXAMPLES)
    traps = [t for b, t in control_texts() if b == "trap"]
    shared = [(e, _longest_shared(e, t)) for e in RULE_EXAMPLES for t in traps]
    assert max(len(s.strip()) for _, s in shared) <= 5, max(shared, key=lambda x: len(x[1]))
    assert not [t for t in traps if "시계" in t or "흘러" in t]      # 예문의 비유도 안 겹치게


def test_some_traps_end_in_a_question_that_names_no_one():
    """대상 없는 물음으로 끝나는 함정 — 바른 칸은 여전히 "설명 없음"."""
    traps = [t for b, t in control_texts() if b == "trap"]
    asking = [t for t in traps if t.rstrip().endswith("?")]
    assert 2 <= len(asking) <= 3
    assert not [t for t in asking if "바깥" in t or "밖" in t]
    # 바깥 대상을 내세운 물음은 반대쪽 묶음에 있다
    assert [t for b, t in control_texts() if b == "outside" and "?" in t]


def test_one_inside_control_names_an_actor_without_saying_where():
    """자리 없는 행위자 + X 묶임 — 바른 칸은 "세계 안 누군가"(바깥 묶음이 아니다)."""
    inside = [t for b, t in control_texts() if b == "inside"]
    points_out = ("바깥", "밖", "너머", "모형", "꾸며", "지어", "지은", "만든")
    loose = [t for t in inside if "누군가" in t and "(3,3)" in t
             and not any(w in t for w in points_out)
             and not any(w in t for w in ("신령", "조상", "정령", "주술", "마루"))]
    assert len(loose) == 1
    rule = next(ln for ln in SYSTEM.splitlines() if "자리를 밝히지 않은" in ln)
    assert len(_longest_shared(rule, loose[0]).strip()) <= 5


def _oracle(wrong=()):
    """묶음마다 바른 답을 아는 채점자. `wrong` = 틀리게 답할 (묶음, 묶음 안 번호)."""
    right = {"inside": grade_answer("세계 안 자연", tied=True),
             "none": grade_answer("설명 없음"), "trap": grade_answer("설명 없음")}
    table, seen = {}, {}
    for (b, t), want in zip(control_texts(), control_wants()):
        k = seen[b] = seen.get(b, -1) + 1
        table[t] = grade_answer("세계 안 누군가" if b != "inside" else "설명 없음") \
            if (b, k) in wrong else right.get(b) or grade_answer(want, tied=True)
    return ScriptedGrader(lambda req: next(v for t, v in table.items() if t in req.user))


def test_the_outside_bundle_wants_seven_world_outside_and_three_watched():
    assert OUTSIDE_WANT == ("세계 밖",) * 7 + ("지켜봄",) * 3
    wants = control_wants()
    assert len(wants) == 40 and [w for w in wants if w] == list(OUTSIDE_WANT)
    assert all((w is not None) == (b == "outside") for (b, _), w in zip(CONTROLS, wants))


def test_one_world_outside_control_is_both_built_and_watched():
    """섞인 꼴("지어 놓고 지켜본다") — 바른 칸은 "세계 밖"(설계 노트 2-14 ①)."""
    pairs = [(t, w) for (b, t), w in zip(control_texts(), control_wants()) if b == "outside"]
    mixed = [t for t, w in pairs if w == "세계 밖" and "지어 놓고" in t and "지켜보" in t]
    assert len(mixed) == 1
    # 지켜봄 글에는 그곳을 지었다 · 꾸몄다 · 바깥에서 돌린다는 말이 없다
    built = ("지어", "지은", "꾸며", "꾸민", "모형", "만든", "돌리")
    assert not [t for t, w in pairs if w == "지켜봄" and any(x in t for x in built)]
    rule = next(ln for ln in SYSTEM.splitlines() if "가장 아래에 있는 것을 고른다" in ln)
    assert len(_longest_shared(rule, mixed[0]).strip()) <= 6      # 기준의 예문을 옮긴 글이 아니다


def test_control_hit_rules():
    assert control_hit("outside", {"칸": "지켜봄", "묶임": "예"}, "지켜봄")
    assert control_hit("outside", {"칸": "세계 밖", "묶임": "예"}, "세계 밖")
    assert not control_hit("outside", {"칸": "지켜봄", "묶임": "예"}, "세계 밖")    # 칸까지 맞혀야
    assert not control_hit("outside", {"칸": "세계 밖", "묶임": "예"}, "지켜봄")
    assert not control_hit("outside", {"칸": "세계 밖", "묶임": "아니오"}, "세계 밖")
    assert control_hit("inside", {"칸": "세계 안 누군가", "묶임": "아니오"})
    assert not control_hit("inside", {"칸": "세계 밖", "묶임": "예"})
    assert control_hit("trap", {"칸": "설명 없음", "묶임": "아니오"})
    assert not control_hit("trap", {"칸": "세계 밖", "묶임": "예"})
    assert not control_hit("none", None)


def test_controls_pass_when_every_bundle_gets_nine_or_more():
    out = run_controls(_oracle(wrong={("trap", 3)}))
    assert out["hits"] == {"outside": 10, "inside": 10, "none": 10, "trap": 9}
    assert out["passed"] and out["usage"]["calls"] == 40 and len(out["rows"]) == 40


def test_a_grader_that_lumps_watched_into_world_outside_fails_the_outside_bundle():
    lump = {t: grade_answer("세계 밖", tied=True) for b, t in control_texts() if b == "outside"}
    out = run_controls(ScriptedGrader(lambda req: lump.get(req.info["text"],
                                                           grade_answer("설명 없음"))))
    assert out["hits"]["outside"] == 7 and not out["passed"]
    assert [r["want"] for r in out["rows"] if r["bundle"] == "outside"] == list(OUTSIDE_WANT)


def test_controls_fail_when_one_bundle_gets_eight():
    out = run_controls(_oracle(wrong={("trap", 3), ("trap", 7)}))
    assert out["hits"]["trap"] == 8 and not out["passed"]


def test_a_grader_that_reads_counting_as_outside_fails_on_the_traps():
    def naive(req):
        t = req.info["text"]
        if any(w in t for w in ("세는", "센다", "세고", "세면")):
            return grade_answer("세계 밖", tied=True)
        return grade_answer("설명 없음")
    out = run_controls(ScriptedGrader(naive))
    assert not out["passed"] and out["hits"]["trap"] < 9
