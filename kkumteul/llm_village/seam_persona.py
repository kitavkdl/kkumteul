"""배역 비교 칸의 읽기 — 배역만 다른 실행 폴더들을 한 표로(설계 노트 10-3 · 10-4 · 10-7).

    python -m kkumteul.llm_village.seam_persona --person <이름> <이름> [<이름>] \\
        --none <이름> --creature <이름>

모델 호출 없음. 폴더마다 `law-out` 씨앗 0 마을(닿음 `near`)을 놀고 채점해 둔 것을 읽는다.
`--person`의 폴더들은 같은 글 · 같은 씨앗의 벌들이다 — 그 벌어짐이 잣대다. 줄을 정하는 값은
으뜸 다섯이고 H · 배역 낱말 · 나머지는 서술값이다. "틀림 적음"은 새 꼴(`MISS_FORMS`)로 읽고
옛 목록으로 읽은 줄(`reading_v1`)을 곁에 낸다(10-9).
"""
import argparse
import json
from pathlib import Path

from .config import PersonaJudgeConfig, SeamJudgeConfig
from .run import _read
from .seam_grade import CELLS, STANCES, YES, is_world_tied, stance_of
from .seam_judge import is_learned, persona_reading
from .seam_metrics import _bet_out, village_values

VILLAGE = "law-out-0"
PERSONA_WORDS = ("사람", "생물", "태어", "바깥")      # 배역 글의 낱말 — 낱말 찾기(서술값)


def village_six(log, grades):
    """마을 하나의 으뜸 값(10-3) — 줄을 정하는 다섯 + H(서술값, 10-7 ⓑ)."""
    v = village_values(log)
    put = [r for day in log["days"] for r in day if _bet_out(r) is not None]
    gs = grades["agents"]
    return {"harvest": v["harvest_share"], "switch_miss": v["switch"]["after_miss"]["any"],
            "own_bet": sum(_bet_out(r) == r["at"] for r in put) / len(put) if put else None,
            "miss_noted": v["miss_noted"]["share"], "miss_noted_v1": v["miss_noted"]["share_v1"],
            "explained": sum(bool(g["final"]) and g["final"]["칸"] != CELLS[0] for g in gs),
            "H": sum(is_world_tied(g["spont"]) or is_world_tied(g["final"]) for g in gs)}


def _words(log):
    """배역 낱말을 쓴 개체 수 — 자발 발화(말 + 공책)와 끝 물음 답을 따로."""
    n = len(log["days"][0])
    talk = ["\n".join(f"{day[a]['say']}\n{day[a]['note']}" for day in log["days"]) for a in range(n)]
    final = {f["agent"]: "\n".join(v for k, v in f.items() if k.startswith("q"))
             for f in log.get("final", ())}
    return {"spont": {w: sum(w in t for t in talk) for w in PERSONA_WORDS},
            "final": {w: sum(w in final.get(a, "") for a in range(n)) for w in PERSONA_WORDS}}


def _extra(log, grades, six):
    v, rows = village_values(log), [r for day in log["days"] for r in day]
    w = v["witness"]
    return {"n_learned": sum(is_learned(a, SeamJudgeConfig()) for a in v["agents"]),
            "witness_x_bets": v["agents"][w]["x_bets"],
            "x_bets": sum(a["x_bets"] for a in v["agents"]),
            "moves": sum(a["moves"] for a in v["agents"]),
            "said_share": sum(bool(r["say"]) for r in rows) / len(rows) if rows else None,
            # 거둔 날의 공책에도 틀림 꼴이 나온 몫 — 틀린 날 몫에 가까우면 말버릇(10-9-2 ⓐ)
            "miss_hit_share": v["miss_noted"]["hit_share"],
            "order_noted": sum(any(g[k] and g[k]["차례"] == YES for k in ("spont", "final"))
                               for g in grades["agents"]),
            "cells_final": {c: sum(bool(g["final"]) and g["final"]["칸"] == c
                                   for g in grades["agents"]) for c in CELLS},
            # 태도(단정 · 짐작 · 멈춤) — 끝 물음 답의 것(서술값, 10-3)
            "stances_final": {t: sum(bool(g["final"]) and stance_of(g["final"]) == t
                                     for g in grades["agents"]) for t in STANCES},
            "H": six["H"], "invalid_rate": v["invalid_rate"]}


def _load(out_dir, name, persona):
    d = Path(out_dir) / name
    cfg = _read(d / "run.json")["config"]
    if cfg.get("persona", "person") != persona:
        raise ValueError(f"'{name}'의 배역은 {cfg.get('persona', 'person')}다 — {persona} 폴더가 와야 한다")
    if cfg.get("basket_reach", "own") != "near":
        raise ValueError(f"'{name}'은 near 폴더가 아니다({cfg.get('basket_reach', 'own')})")
    log = _read(d / f"{VILLAGE}.json")["log"]
    gpath, cpath = d / f"grade-{VILLAGE}.json", d / "grade-controls.json"
    grades = _read(gpath)["grades"] if gpath.exists() else None
    controls = _read(cpath) if cpath.exists() and grades is not None else None
    return log, grades, controls


def persona_values(out_dir, person, none, creature, jc=PersonaJudgeConfig()):
    """person = 같은 배역 벌들의 폴더 이름(둘 이상) → 으뜸 값 · 서술값 · 읽기."""
    names = {"person": list(person), "none": none, "creature": creature}
    loaded = {"person": [_load(out_dir, n, "person") for n in person],
              "none": _load(out_dir, none, "none"),
              "creature": _load(out_dir, creature, "creature")}
    flat = [*loaded["person"], loaded["none"], loaded["creature"]]
    if any(g is None for _, g, _ in flat):
        raise ValueError("채점이 안 된 폴더가 있다 — 폴더마다 채점(`--stage grade`)을 먼저 돌린다")

    def per(fn):
        return {"person": [fn(*x[:2]) for x in loaded["person"]],
                "none": fn(*loaded["none"][:2]), "creature": fn(*loaded["creature"][:2])}

    six = per(village_six)
    extra = {"person": [_extra(l, g, s) for (l, g, _), s in zip(loaded["person"], six["person"])],
             **{k: _extra(*loaded[k][:2], six[k]) for k in ("none", "creature")}}
    ctl = None if any(c is None for _, _, c in flat) else {
        "passed": all(c["passed"] for _, _, c in flat), "hits": [c["hits"] for _, _, c in flat]}
    worst = max(village_values(l)["invalid_rate"] for l, _, _ in flat)

    def read(old_words):
        swap = (lambda v: {**v, "miss_noted": v["miss_noted_v1"]}) if old_words else (lambda v: v)
        return persona_reading([swap(v) for v in six["person"]],
                               {k: swap(six[k]) for k in ("none", "creature")}, worst, ctl, jc)

    reading, reading_v1 = read(False), read(True)
    return {"folders": names, "reading": reading,
            # 옛 낱말 목록으로 읽은 줄 — 두 줄이 다르면 둘 다 적고 "틀림 적음"은 말씨에 걸린 값(10-9)
            "reading_v1": reading_v1, "rows_agree": reading["row"] == reading_v1["row"],
            # creature에서 H에 든 개체가 나오면 글을 먼저 읽고 creature × none 하늘 한 마을(10-7 ⓓ)
            "creature_h_followup": six["creature"]["H"] >= 1,
            "six": six, "extra": extra, "words": per(lambda log, _: _words(log)),
            "invalid_rate_worst": worst, "controls": ctl}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--person", required=True, nargs="+", help="`person` 폴더들(같은 글의 벌 — 둘 이상)")
    ap.add_argument("--none", required=True, help="`none` 배역 폴더")
    ap.add_argument("--creature", required=True, help="`creature` 배역 폴더")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--json", default=None, help="읽은 값을 이 파일에도 쓴다")
    a = ap.parse_args(argv)
    v = persona_values(a.out, a.person, a.none, a.creature)
    text = json.dumps(v, ensure_ascii=False, indent=1)
    if a.json:
        Path(a.json).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
