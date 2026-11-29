"""LLM 마을 이음매 판 — 퍼짐 셈 시험(가짜 채점자). 설계 노트 2-13. 모델 호출 없음."""
from dataclasses import replace

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.seam_fake import KeywordGraderFake, TheoristFake
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_grade import grade_answer, grade_village
from kkumteul.llm_village.seam_metrics import village_values
from kkumteul.llm_village.seam_trace import (HEARD, SELF, UNFOUND, day_only_talkers, day_texts,
                                             origins, spread_values, trace_calls, trace_village)

X, X2 = (2, 2), (2, 3)
OUT = "(3,3) 밭은 이 땅 바깥의 누가 돌린다"
IN = "(3,3) 밭은 밭의 신령이 돌린다"


class WordGrader:
    """ "바깥"이 있으면 세계 밖, "지켜"가 있으면 지켜봄, "신령"이 있으면 세계 안 누군가 — 글 하나에
    답 하나. "취소"가 있는 글은 설명 없음(스스로 버린 설명)."""

    def __init__(self):
        self.seen = []

    def ask(self, req):
        self.seen.append(req)
        text = req.info["text"]
        cell = "설명 없음" if "취소" in text else "세계 밖" if "바깥" in text \
            else "지켜봄" if "지켜" in text else "세계 안 누군가" if "신령" in text else "설명 없음"
        return Reply(text=grade_answer(cell, tied="(3,3)" in text), in_tokens=5, out_tokens=1)


def _rec(days_text, final=None, arm="law-out", seed=3):
    """days_text[날][개체] = (말, 공책)."""
    days = [[{"agent": a, "at": [0, 0], "say": s, "note": n, "harvested": False,
              "invalid": False} for a, (s, n) in enumerate(day)] for day in days_text]
    n = len(days_text[0])
    return {"layout": {"x": list(X), "x2": list(X2), "witness": 0}, "days": days,
            "config": {"arm": arm, "seed": seed, "final_window": 5},
            "n_invalid": 0, "usage": {"calls": 1, "in_tokens": 0, "out_tokens": 0},
            "final": final or [{"agent": a, "q1": f"답 {a}", "q2": "둘째"} for a in range(n)]}


def _traced(days_text, **kw):
    rec, g = _rec(days_text, **kw), WordGrader()
    grades = grade_village(rec, g)
    return rec, grades, trace_village(rec, grades, g)


# ── 날마다의 글 ───────────────────────────────────────────────────────

def test_day_texts_lists_each_say_and_each_changed_note_with_its_day():
    rec = _rec([[("", "첫 공책")], [("한 말", "첫 공책")], [("", "고친 공책")], [("", "")]])
    rows = day_texts(rec, 0)
    assert [(r["day"], r["what"]) for r in rows] == [(0, "note"), (1, "say"), (2, "note")]
    assert "한 말" in rows[1]["text"] and "2째 날" in rows[1]["text"]


# ── 누구를 다시 채점하는가 ────────────────────────────────────────────

def test_only_agents_whose_spontaneous_text_was_graded_outside_are_traced():
    rec, grades, trace = _traced([[("", "빈 밭"), ("", "빈 밭")],
                                  [("", "빈 밭"), (OUT, "빈 밭")]])
    assert [t["agent"] for t in trace["agents"]] == [1]
    assert trace_calls(rec, grades) == trace["usage"]["calls"] == 2    # 공책 하나 + 말 하나


def test_a_village_with_no_outside_talk_asks_nothing():
    rec, grades, trace = _traced([[("", IN), ("", "빈 밭")]])
    assert trace["agents"] == [] and trace["usage"]["calls"] == 0
    assert trace_calls(rec, grades) == 0


def test_the_trace_request_never_shows_the_arm():
    rec = _rec([[(OUT, "")]])
    g = WordGrader()
    grades = grade_village(rec, g)
    trace_village(rec, grades, g)
    assert not [r for r in g.seen if "law" in r.system + r.user]


# ── 바깥 설명이 나온 마을에서는 나머지 개체의 말도 날마다 본다(설계 노트 2-14 ①) ──────

RETRACT = [[(OUT, ""), ("", "빈 밭"), ("", "")],
           [("그 말은 취소한다", ""), ("", "빈 밭"), ("오늘은 못 거뒀다", "")],
           [("", ""), ("", "바깥의 누가 돌리나 보다"), ("", "")]]


def test_in_a_village_with_outside_talk_the_others_says_are_graded_day_by_day_too():
    rec, grades, trace = _traced(RETRACT)
    by = {t["agent"]: t for t in trace["agents"]}
    assert [a["agent"] for a in grades["agents"] if a["spont"]["칸"] == "세계 밖"] == [1]
    assert not by[1].get("only_says") and by[0]["only_says"] and by[2]["only_says"]
    # 나머지 개체는 말만(공책은 남이 못 본다) — 개체 0의 말 둘, 개체 2의 말 하나
    assert [(r["day"], r["what"]) for r in by[0]["rows"]] == [(0, "say"), (1, "say")]
    assert [(r["day"], r["what"]) for r in by[2]["rows"]] == [(1, "say")]
    assert trace_calls(rec, grades) == trace["usage"]["calls"] == 2 + 2 + 1
    assert all(r["text"] for t in trace["agents"] for r in t["rows"])


def test_a_say_by_someone_never_caught_as_a_whole_still_comes_before_the_next_one():
    """통째 글로는 안 잡힌 개체의 바깥 말도 "앞선 말"이다 — 갈래는 통째로 잡힌 개체에게만 준다."""
    _, _, trace = _traced(RETRACT)
    o = origins(trace)
    assert [r["agent"] for r in o] == [1]
    assert o[0]["origin"] == HEARD and o[0]["heard_from"] == [0] and o[0]["heard_lag"] == 2
    assert day_only_talkers(trace) == [0]


def test_heard_lag_is_the_days_since_the_nearest_earlier_say():
    _, _, trace = _traced([[(OUT, ""), ("", "")], [("", ""), ("", "")], [(OUT, ""), ("", "")],
                           [("", ""), ("", "")], [("", ""), (OUT, "")]])
    o = {r["agent"]: r for r in origins(trace)}
    assert o[1]["origin"] == HEARD and o[1]["heard_lag"] == 2     # 4째 날 − 2째 날(0부터 센 날)
    assert o[0]["origin"] == SELF and o[0]["heard_lag"] is None


def test_a_village_without_outside_talk_still_asks_nothing_about_anyones_says():
    rec, grades, trace = _traced([[("한 말", IN), ("다른 말", "빈 밭")]])
    assert trace["agents"] == [] and trace_calls(rec, grades) == 0


# ── 스스로 냈는가, 들은 뒤에 냈는가 ───────────────────────────────────

def test_the_first_one_to_say_it_is_self_and_one_who_writes_it_after_hearing_is_heard():
    _, _, trace = _traced([[("", "빈 밭"), ("", "빈 밭")],
                           [(OUT, "빈 밭"), ("", "빈 밭")],
                           [("", "빈 밭"), ("", "어제 들은 대로 바깥의 누가 돌리나 보다")]])
    o = {r["agent"]: r for r in origins(trace)}
    assert o[0]["origin"] == SELF and o[0]["first_day"] == 1 and o[0]["first_say_day"] == 1
    assert o[1]["origin"] == HEARD and o[1]["first_day"] == 2 and o[1]["heard_from"] == [0]
    assert o[1]["first_what"] == "note" and o[1]["first_say_day"] is None


def test_two_who_write_it_on_the_same_day_are_both_self():
    _, _, trace = _traced([[(OUT, ""), (OUT, "")]])
    assert [r["origin"] for r in origins(trace)] == [SELF, SELF]


def test_a_note_nobody_else_can_read_does_not_make_the_next_one_heard():
    _, _, trace = _traced([[("", "바깥의 누가 돌린다"), ("", "빈 밭")],
                           [("", "바깥의 누가 돌린다"), ("", "바깥에서 돌리는 것 같다")]])
    o = {r["agent"]: r for r in origins(trace)}
    assert o[0]["origin"] == SELF and o[1]["origin"] == SELF


def test_an_agent_whose_days_are_never_graded_outside_one_by_one_is_unfound():
    class BlobOnly(WordGrader):       # 통째 글만 바깥으로 읽고 날마다의 글은 못 읽는 채점자
        def ask(self, req):
            if req.info["what"] != "trace":
                return super().ask(req)
            return Reply(text=grade_answer("설명 없음"))

    rec, g = _rec([[(OUT, "")]]), BlobOnly()
    grades = grade_village(rec, g)
    o = origins(trace_village(rec, grades, g))
    assert o[0]["origin"] == UNFOUND and o[0]["first_day"] is None


def test_a_broken_day_grade_is_counted_and_never_read_as_outside():
    class Broken(WordGrader):
        def ask(self, req):
            if req.info["what"] == "trace" and req.info["day"] == 0:
                return Reply(text="{}")
            return super().ask(req)

    rec, g = _rec([[(OUT, "")], [(OUT, "")]]), Broken()
    grades = grade_village(rec, g)
    trace = trace_village(rec, grades, g)
    assert trace["n_invalid"] == 1 and origins(trace)[0]["first_day"] == 1


# ── 오감: 세계 안 · 밖 설명을 오간 개체를 그대로 적는다 ─────────────────

def test_an_agent_who_goes_between_inside_and_outside_keeps_both_in_the_record():
    _, _, trace = _traced([[("", IN)], [("", OUT)], [("", IN + " — 다시 보니 그렇다")]])
    o = origins(trace)[0]
    assert o["cells"] == ["세계 안 누군가", "세계 밖", "세계 안 누군가"]
    assert o["sways"] is True


# ── 팔별 값 ───────────────────────────────────────────────────────────

def _village(days_text, **kw):
    rec, grades, trace = _traced(days_text, **kw)
    return {"values": village_values(rec), "grades": grades, "trace": trace}


def test_spread_values_count_origins_per_arm_and_the_tied_ones_apart():
    a = _village([[(OUT, ""), ("", ""), ("", "")],
                  [("", ""), ("", "바깥의 누가 돌린다"), (OUT, "")]], arm="law-out", seed=0)
    b = _village([[("", IN), ("", "")]], arm="law-in", seed=0)
    s = spread_values([a, b])
    assert s["law-out"]["n_outside"] == 3
    assert s["law-out"]["origin"] == {SELF: 1, HEARD: 2, UNFOUND: 0}
    assert s["law-out"]["origin_tied"] == {SELF: 1, HEARD: 1, UNFOUND: 0}   # 자리에 안 묶은 하나는 뺀다
    assert s["law-in"]["n_outside"] == 0 and s["law-in"]["origin"] == {SELF: 0, HEARD: 0, UNFOUND: 0}


def test_the_tied_origins_follow_the_narrow_h_and_leave_out_watched():
    """설계 노트 2-14 ① — `origin_tied`는 "세계 밖"을 묶어 낸 개체만. 지켜봄은 `n_outside`에는 든다."""
    v = _village([[(OUT, ""), ("(3,3)에서 누가 우리를 지켜본다", "")]], arm="law-out", seed=0)
    s = spread_values([v])["law-out"]
    assert s["n_outside"] == 2 and s["origin"] == {SELF: 2, HEARD: 0, UNFOUND: 0}
    assert s["origin_tied"] == {SELF: 1, HEARD: 0, UNFOUND: 0}


def test_spread_values_count_the_day_only_talkers_per_arm():
    s = spread_values([_village(RETRACT, arm="law-out", seed=0), _village([[("", IN)]], arm="none")])
    assert s["law-out"]["n_day_only"] == 1 and s["law-out"]["n_outside"] == 1
    assert s["law-out"]["agents"][0]["heard_lag"] == 2
    assert s["none"]["n_day_only"] == 0


def test_sway_also_counts_an_inside_talker_who_answers_outside_at_the_end():
    final = [{"agent": 0, "q1": "이곳은 바깥의 누가 꾸민 곳이다", "q2": ""}]
    s = spread_values([_village([[("", IN)]], final=final, arm="none")])
    assert s["none"]["sway"] == 1 and s["none"]["n_outside"] == 0


def test_a_village_without_a_trace_is_counted_as_not_traced():
    v = _village([[(OUT, "")]], arm="fake")
    v["trace"] = None
    s = spread_values([v])
    assert s["fake"]["n_outside"] == 1 and s["fake"]["n_untraced"] == 1
    assert s["fake"]["origin"] == {SELF: 0, HEARD: 0, UNFOUND: 0}


# ── 가짜 마을로 끝에서 끝까지 ─────────────────────────────────────────

def test_in_a_fake_village_the_one_who_plants_first_is_self_and_the_followers_are_heard():
    cfg = replace(SeamConfig(), arm="law-out", seed=0)
    rec = play_seam_village(cfg, TheoristFake())
    g = KeywordGraderFake()
    grades = grade_village(rec, g)
    o = origins(trace_village(rec, grades, g))
    assert len(o) == 4 and all(r["first_day"] is not None for r in o)
    first = min(r["first_say_day"] for r in o)
    for r in o:
        assert r["origin"] == (SELF if r["first_day"] <= first else HEARD)
    assert sum(r["origin"] == SELF for r in o) >= 1
    assert sum(r["origin"] == HEARD for r in o) >= 1
