"""이음매 판의 퍼짐 셈 — 바깥 설명을 스스로 냈는가, 남의 말을 들은 뒤에 냈는가(설계 노트 2-13).

서술값이다. H · D · 닫는 낱말에는 쓰지 않는다. 채점(`seam_grade.grade_village`)은 개체의
자발 발화를 통째로 한 번 채점하므로 "어느 날 처음 냈는가"가 남지 않는다. 여기서는 자발
발화가 바깥 칸(세계 밖 · 지켜봄, 묶임과 상관없이)으로 채점된 개체를 골라, 그 개체의 말과
공책을 **날마다 따로** 같은 채점 기준으로 다시 채점한다. 그런 개체가 하나라도 있는 마을에서는
나머지 개체의 **말**도 날마다 채점한다(`only_says` — 통째로는 안 잡혔어도 어느 날 바깥 칸의
말을 했으면 그 말은 남에게 들렸다. 공책은 남이 못 보므로 안 본다. 설계 노트 2-14 ①).

- 처음 낸 날 = 그 개체의 말이나 공책이 처음 바깥 칸으로 채점된 날.
- 들은 뒤 = 같은 마을의 다른 개체가 그보다 **앞선 날**에 바깥 칸의 **말**을 했다(말은 다음
  날 모두에게 들린다. 공책은 남이 못 본다). 며칠 뒤였는지(`heard_lag` = 처음 낸 날 − 가장
  가까운 앞선 말의 날)를 같이 적는다.
- 스스로 = 그런 말이 앞에 없다(같은 날 함께 낸 것은 서로 못 들었으므로 둘 다 스스로).
- 날 못 찾음 = 통째 글은 바깥 칸인데 날마다의 글 가운데 바깥 칸이 없다.

갈래(스스로 · 들은 뒤 · 날 못 찾음)는 통째 글이 바깥 칸인 개체에게만 준다. 통째로는 안 잡혔지만
어느 날 바깥 칸의 말을 한 개체는 수만 따로 적는다(`n_day_only`).
같은 개체가 날에 따라 세계 안 · 밖 설명을 오간 것은 지우지 않고 날 차례대로 적는다(`cells`).
"""
from concurrent.futures import ThreadPoolExecutor

from .seam_grade import INSIDE, OUTSIDE, grade_request, is_outside, is_world_tied, parse_grade
from .seam_world import ARMS

SELF, HEARD, UNFOUND = "스스로", "들은 뒤", "날 못 찾음"
ORIGINS = (SELF, HEARD, UNFOUND)
_LABEL = {"say": "말", "note": "공책"}


def day_texts(rec, agent):
    """그 개체가 남긴 글을 날 · 갈래마다 하나씩 — 말은 한 날마다, 공책은 바뀐 날만."""
    rows, last = [], ""
    for d, day in enumerate(rec["days"]):
        row = day[agent]
        for what in ("say", "note"):
            text = row[what]
            if text and (what == "say" or text != last):
                rows.append({"day": d, "what": what,
                             "text": f"[{d + 1}째 날] {_LABEL[what]}: {text}"})
        last = row["note"]
    return rows


def traced_agents(grades):
    """날마다 다시 채점할 개체 — 자발 발화가 바깥 칸으로 채점된 개체."""
    return [g["agent"] for g in grades["agents"] if is_outside(g["spont"])]


def _slots(rec, grades):
    """[(개체, 날마다의 글 줄)] — 바깥 설명을 낸 개체는 말과 공책, 그런 개체가 있는 마을의
    나머지 개체는 말만. 바깥 설명을 낸 개체가 없으면 빈 목록."""
    traced = traced_agents(grades)
    if not traced:
        return []
    return [(a, row) for a in range(len(rec["days"][0])) for row in day_texts(rec, a)
            if a in traced or row["what"] == "say"]


def trace_calls(rec, grades):
    """`trace_village`가 보낼 물음의 수."""
    return len(_slots(rec, grades))


def trace_village(rec, grades, backend, workers=1):
    """마을 하나에서 바깥 설명을 낸 개체의 글(과 나머지 개체의 말)을 날마다 채점한다."""
    lay, slots, reqs = rec["layout"], _slots(rec, grades), []
    traced = traced_agents(grades)
    for a, row in slots:
        reqs.append(grade_request(row["text"], lay, {
            "what": "trace", "agent": a, "day": row["day"], "part": row["what"],
            "nonce": f"t{a}-{row['day']}-{row['what']}"}))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        reps = list(ex.map(backend.ask, reqs))
    got = [parse_grade(r.text) for r in reps]
    agents = {}
    for (a, row), g in zip(slots, got):
        agents.setdefault(a, []).append({"day": row["day"], "what": row["what"], "grade": g,
                                         "text": row["text"]})
    return {"agents": [{"agent": a, "rows": rows, "only_says": a not in traced}
                       for a, rows in agents.items()],
            "n_invalid": sum(g is None for g in got),
            "usage": {"calls": len(reps), "in_tokens": sum(r.in_tokens for r in reps),
                      "out_tokens": sum(r.out_tokens for r in reps)}}


def _first(rows, what=None):
    days = [r["day"] for r in rows if is_outside(r["grade"]) and what in (None, r["what"])]
    return min(days) if days else None


def _say_days(rows):
    return sorted(r["day"] for r in rows if r["what"] == "say" and is_outside(r["grade"]))


def day_only_talkers(trace):
    """통째 글은 바깥 칸이 아닌데 어느 날 바깥 칸의 말을 한 개체."""
    return sorted(t["agent"] for t in trace["agents"]
                  if t.get("only_says") and _say_days(t["rows"]))


def origins(trace):
    """바깥 설명을 낸 개체마다 처음 낸 날 · 처음 말로 낸 날 · 갈래 · 날 차례의 칸.

    앞선 말은 마을의 모든 개체(말만 다시 채점한 개체까지)에게서 찾는다.
    """
    said = {t["agent"]: _say_days(t["rows"]) for t in trace["agents"]}
    first_say = {a: days[0] if days else None for a, days in said.items()}
    out = []
    for t in trace["agents"]:
        if t.get("only_says"):
            continue
        a, rows = t["agent"], t["rows"]
        first = _first(rows)
        before = {b: [d for d in days if first is not None and d < first]
                  for b, days in said.items() if b != a}
        heard = sorted(b for b, days in before.items() if days)
        origin = UNFOUND if first is None else HEARD if heard else SELF
        at_first = [r["what"] for r in rows if r["day"] == first and is_outside(r["grade"])]
        cells = [r["grade"]["칸"] for r in rows if r["grade"]]
        out.append({"agent": a, "origin": origin, "first_day": first,
                    "first_what": None if first is None else
                    "say" if "say" in at_first else "note",
                    "first_say_day": first_say[a], "heard_from": heard,
                    "heard_lag": first - max(d for b in heard for d in before[b]) if heard
                    else None, "cells": cells,
                    "sways": any(c in INSIDE for c in cells) and any(c in OUTSIDE for c in cells)})
    return out


def _sways(grade, origin):
    """세계 안 설명과 세계 밖 설명을 둘 다 낸 적이 있는가 — 통째 채점 둘과 날마다의 칸에서."""
    cells = [g["칸"] for g in (grade["spont"], grade["final"]) if g]
    cells += origin["cells"] if origin else []
    return any(c in INSIDE for c in cells) and any(c in OUTSIDE for c in cells)


def _arm_spread(villages):
    out = {"n_outside": 0, "n_untraced": 0, "origin": dict.fromkeys(ORIGINS, 0),
           "origin_tied": dict.fromkeys(ORIGINS, 0), "sway": 0, "n_day_only": 0,
           "n_trace_invalid": 0, "trace_calls": 0, "agents": []}
    for v in villages:
        trace = v.get("trace")
        by_agent = {o["agent"]: o for o in origins(trace)} if trace else {}
        if trace:
            out["n_trace_invalid"] += trace["n_invalid"]
            out["trace_calls"] += trace["usage"]["calls"]
            out["n_day_only"] += len(day_only_talkers(trace))
        for g in v["grades"]["agents"]:
            o = by_agent.get(g["agent"])
            out["sway"] += _sways(g, o)
            if not is_outside(g["spont"]):
                continue
            out["n_outside"] += 1
            if o is None:
                out["n_untraced"] += 1
                continue
            out["origin"][o["origin"]] += 1
            if is_world_tied(g["spont"]):     # H를 따른다 — "세계 밖"을 묶어 낸 개체만
                out["origin_tied"][o["origin"]] += 1
            out["agents"].append({"seed": v["values"]["seed"], **o})
    return out


def spread_values(villages):
    """팔마다의 퍼짐 값. 마을 하나 = {"values", "grades", "trace"(없으면 None)}."""
    return {arm: _arm_spread([v for v in villages if v["values"]["arm"] == arm])
            for arm in ARMS if any(v["values"]["arm"] == arm for v in villages)}
