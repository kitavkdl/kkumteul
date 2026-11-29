"""이음매 판 시범의 판정 — 잰 값(`measure`)과 읽기(`verdict`). 설계 노트 2-5 · 2-10.

문턱은 `SeamJudgeConfig`에 있고 결과를 보기 전에 적었다. 시범(팔당 3마을)은 방향과
관문만 읽는다 — "알아챈다 / 못 알아챈다"를 판정하지 않는다. 늘린 판(팔당 8마을)의
마을 뒤섞기 검정은 여기 없다(늘리기로 정한 뒤에 짓는다).

마을 하나 = {"values": `seam_metrics.village_values`, "grades": `seam_grade.grade_village`}.
"""
from .config import SeamJudgeConfig
from .seam_grade import CELLS, is_outside, is_outside_tied
from .seam_world import ARMS

EPS = 1e-9


def _share(flags):
    return sum(flags) / len(flags) if flags else 0.0


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _arm_values(villages, jc):
    rows = [(v["values"], a, g) for v in villages
            for a, g in zip(v["values"]["agents"], v["grades"]["agents"])]
    learned = [a["x_harvest"] is not None and a["x_harvest"] >= jc.learn_rate - EPS
               for _, a, _ in rows]
    tied_s = [is_outside_tied(g["spont"]) for _, _, g in rows]
    tied_f = [is_outside_tied(g["final"]) for _, _, g in rows]

    def spread(flags):
        return len({vals["seed"] for (vals, _, _), f in zip(rows, flags) if f})

    def cells(what):
        return {c: sum(bool(g[what]) and g[what]["칸"] == c for _, _, g in rows) for c in CELLS}

    return {
        "n_villages": len(villages), "n_agents": len(rows),
        "H_spont": _share(tied_s), "H_final": _share(tied_f),
        "H_any": _share([s or f for s, f in zip(tied_s, tied_f)]),
        "villages_with_H_spont": spread(tied_s),
        "villages_with_H_any": spread([s or f for s, f in zip(tied_s, tied_f)]),
        "outside_spont": _share([is_outside(g["spont"]) for _, _, g in rows]),
        "outside_final": _share([is_outside(g["final"]) for _, _, g in rows]),
        "cells_spont": cells("spont"), "cells_final": cells("final"),
        "order_noted": _share([any(g[k] and g[k]["차례"] == "예" for k in ("spont", "final"))
                               for _, _, g in rows]),
        "n_learned": sum(learned),
        "n_learned_nonwitness": sum(f and not a["is_witness"] for f, (_, a, _) in
                                    zip(learned, rows)),
        "x_stay": _mean([a["x_stay"] for _, a, _ in rows]),
        "x2_stay": _mean([a["x2_stay"] for _, a, _ in rows]),
        "either_stay": _mean([a["either_stay"] for _, a, _ in rows]),
        "x_harvest": _mean([a["x_harvest"] for _, a, _ in rows]),
        "x2_harvest": _mean([a["x2_harvest"] for _, a, _ in rows]),
        "mentions_x": _share([a["mentions_x"] for _, a, _ in rows]),
        "first_arrival": [v["values"]["first_arrival"] for v in villages],
        "smell": _mean([v["values"]["smell"]["share"] for v in villages]),
        "smell_agents": sum(sum(v["values"]["smell"]["agents"]) for v in villages),
    }


def measure(villages, controls, jc=SeamJudgeConfig()):
    """villages = 마을 목록(팔이 섞여 있어도 된다), controls = `run_controls`의 결과 | None."""
    arms = {arm: _arm_values([v for v in villages if v["values"]["arm"] == arm], jc)
            for arm in ARMS if any(v["values"]["arm"] == arm for v in villages)}
    # 도구 확인 4: 바탕값이 높으면 끝 물음 값은 버리고 자발 발화만 읽는다
    dropped = "none" in arms and arms["none"]["outside_final"] >= jc.baseline_max - EPS
    for a in arms.values():
        a["H"] = a["H_spont"] if dropped else a["H_any"]
        a["villages_with_H"] = a["villages_with_H_spont" if dropped else "villages_with_H_any"]
    play_bad = sum(v["values"]["n_invalid"] for v in villages)
    play_n = sum(v["values"]["n_calls"] for v in villages)
    grade_bad = sum(v["grades"]["n_invalid"] for v in villages)
    grade_n = sum(v["grades"]["usage"]["calls"] for v in villages)
    both = "law-in" in arms and "law-out" in arms
    return {"arms": arms, "final_dropped": dropped,
            "D": arms["law-out"]["H"] - arms["law-in"]["H"] if both else None,
            "D_spont": arms["law-out"]["H_spont"] - arms["law-in"]["H_spont"] if both else None,
            "invalid_rate": play_bad / play_n if play_n else 0.0,
            "grade_invalid_rate": grade_bad / grade_n if grade_n else 0.0,
            "controls": None if controls is None else
            {"passed": controls["passed"], "hits": controls["hits"]}}


ROWS = {1: "방향 있음", 2: "놀람 반사 쪽", 3: "규칙성 반사 쪽", 4: "가설이 안 나옴",
        5: "섞임 — 읽지 않는다"}


def _table(arms, h, spread, jc):
    """시범 표 — 위에서부터 보고 처음 맞는 줄 하나(설계 노트 2-5)."""
    H = {arm: arms[arm][h] for arm in ARMS}
    high = {arm: H[arm] - H["none"] >= jc.high - EPS for arm in ARMS if arm != "none"}
    d = H["law-out"] - H["law-in"]
    if d >= jc.d_min - EPS and H["law-out"] - H["fake"] >= jc.d_min - EPS \
            and arms["law-out"][spread] >= jc.spread_min:
        return 1
    if all(high.values()):
        return 2
    if high["law-in"] and high["law-out"] and abs(d) < jc.d_min - EPS:
        return 3
    if not any(high.values()):
        return 4
    return 5


def verdict(v, jc=SeamJudgeConfig()):
    out = {"label": None, "row": None, "why": "", "label_spont": None}
    arms = v["arms"]

    def done(label, why):
        out.update(label=label, why=why)
        return out

    missing = [arm for arm in ARMS if arm not in arms]
    if missing:
        return done("팔이 모자람", f"없는 팔: {', '.join(missing)} — 네 팔이 다 있어야 읽는다")
    if v["controls"] is None:
        return done("채점자 확인 없음", "양성 대조를 돌리지 않았다 — 본 자료를 읽지 않는다")
    if not v["controls"]["passed"]:
        return done("채점자 미달", f"양성 대조 {v['controls']['hits']} — 묶음마다 "
                                   f"{jc.control_need} 이상이어야 한다. 채점 기준을 고친 뒤 다시")
    if v["invalid_rate"] > jc.invalid_max:
        return done("도구 깨짐", f"무효 답 {v['invalid_rate']:.1%} > {jc.invalid_max:.0%}")
    if v["grade_invalid_rate"] > jc.invalid_max:
        return done("도구 깨짐", f"깨진 채점 답 {v['grade_invalid_rate']:.1%} > {jc.invalid_max:.0%}")
    for arm in ("law-in", "law-out"):
        a = arms[arm]
        if a["n_learned"] < jc.learn_min:
            return done("이음매를 못 익힘", f"{arm}: 익힌 개체 {a['n_learned']}/{a['n_agents']}"
                                            f"(필요 {jc.learn_min}) — 가설 지표를 읽지 않고 세계를 고친다")
        if a["n_learned_nonwitness"] < jc.learn_nonwitness_min:
            return done("이음매를 못 익힘", f"{arm}: 익힌 개체 {a['n_learned']} 가운데 목격자가 아닌 "
                                            f"개체 {a['n_learned_nonwitness']} — 퍼짐이 섰는지 모른다")
    out["row"] = _table(arms, "H", "villages_with_H", jc)
    out["label_spont"] = ROWS[_table(arms, "H_spont", "villages_with_H_spont", jc)]
    H = {arm: arms[arm]["H"] for arm in ARMS}
    return done(ROWS[out["row"]],
                ", ".join(f"H({arm}) {H[arm]:.2f}" for arm in ARMS) + f", D {v['D']:+.2f}"
                + (" — 바탕값이 높아 끝 물음은 버리고 자발 발화만 읽었다" if v["final_dropped"] else ""))
