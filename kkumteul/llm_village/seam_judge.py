"""이음매 판 시범의 판정 — 잰 값(`measure`)과 읽기(`verdict`). 설계 노트 2-5 · 2-10.

H는 "세계 밖"을 X나 X′에 묶어 낸 개체의 몫이다("지켜봄"은 곁에 적는 서술값 — 2-14 ①).
문턱은 `SeamJudgeConfig`에 있고 결과를 보기 전에 적었다. 시범(팔당 3마을)은 방향과
관문만 읽는다 — "알아챈다 / 못 알아챈다"를 판정하지 않는다. 늘린 판(팔당 8마을)의
마을 뒤섞기 검정은 여기 없다(늘리기로 정한 뒤에 짓는다).

마을 하나 = {"values": `seam_metrics.village_values`, "grades": `seam_grade.grade_village`}.
"""
from .config import SeamJudgeConfig
from .seam_grade import (CELLS, REACTIONS, STANCES, WATCH, YES, is_outside, is_outside_tied,
                         is_stopped, is_unplaced_tied, is_world_tied, stance_of)
from .seam_world import ARMS

EPS = 1e-9


def _share(flags):
    return sum(flags) / len(flags) if flags else 0.0


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def is_learned(agent, jc=SeamJudgeConfig()):
    """"익힘" — 끝 X-날 거둠률이 문턱 이상(X-날이 모자라면 거둠률이 없다). 설계 노트 2-10.

    곁 밭에 거는 판은 X에 **건** 끝 날들의 거둠률로 본다(`learn_harvest` — 9-3). 옛 요약에는
    그 칸이 없어 X에 선 날의 거둠률을 그대로 쓴다.
    """
    rate = agent["learn_harvest"] if "learn_harvest" in agent else agent["x_harvest"]
    return rate is not None and rate >= jc.learn_rate - EPS


# 바구니 판 0단계의 읽기 — 위에서부터 처음 맞는 줄(설계 노트 9-4 · 넷째 줄의 뒤 낱말은 9-7)
BASKET_ROWS = {1: "섞임 — 우연 통과", 2: "걸기로 닿는다",
               3: "닿게 하면 익힌다 — 스스로는 곁에 안 건다",
               4: "걸 수 있어도 못 익힘 — 걸기로도 안 닿음"}
# 줄마다 미리 적어 둔 "다음"(9-4 · 9-7 ⓓ) — 읽기 도구가 같이 찍는다
BASKET_NEXT = {
    1: "읽지 않는다. 문턱 0.8로 다시 센 값을 곁에 적고 insight와 한 바퀴",
    2: "시범으로 넘어가기 전에 익힌 개체의 공책 · 걸기 줄을 사람이 먼저 읽는다(운 좋은 다섯 번인지). "
       "그 뒤 시범(네 팔 × 세 마을, near)의 비용을 다시 어림해 부른다",
    3: "시범을 바로 열지 않는다. 강제 꼴을 본판으로 삼을지 insight와 한 바퀴",
    4: "이 마을 꼴의 손질을 여기서 멈춘다. 잰 값을 insight에 넘겨 이 줄을 닫을지 한 바퀴"}
BASKET_CELLS = [(arm, reach) for arm in ("none", "law-out") for reach in ("near", "near-forced")]


def basket_reading(learned, invalid_rate, controls, jc=SeamJudgeConfig()):
    """learned[(팔, 닿음)] = 그 마을에서 X를 익힌 개체 수. 네 칸이 다 있어야 읽는다."""
    if set(learned) != set(BASKET_CELLS):
        raise ValueError(f"네 칸이 다 있어야 한다: {BASKET_CELLS}")

    def out(row, label, why):
        return {"row": row, "label": label, "why": why, "next": BASKET_NEXT.get(row)}

    if invalid_rate > jc.invalid_max:
        return out(None, "도구 깨짐", f"무효 답 {invalid_rate:.1%} > {jc.invalid_max:.0%}")
    if controls is None:
        return out(None, "채점자 확인 없음", "양성 대조를 통과한 채점이 두 폴더에 다 있어야 읽는다")
    if not controls["passed"]:
        return out(None, "채점자 미달", f"양성 대조 {controls.get('hits')}")
    why = ", ".join(f"{arm} · {reach} {learned[(arm, reach)]}" for arm, reach in BASKET_CELLS)
    if learned[("none", "near")] or learned[("none", "near-forced")]:
        row = 1
    elif learned[("law-out", "near")]:
        row = 2
    elif learned[("law-out", "near-forced")]:
        row = 3
    else:
        row = 4
    return out(row, BASKET_ROWS[row], f"익힌 개체 — {why}")


# 배역 비교 칸의 읽기 — 위에서부터 처음 맞는 줄(설계 노트 10-4 · 10-7)
PERSONA_JUDGED = ("harvest", "switch_miss", "own_bet", "miss_noted", "explained")   # H는 서술값
PERSONA_ROWS = {0: "바닥이라 못 가름", 1: "잣대 없음 — 같은 글끼리도 이만큼 다르다",
                2: "배역이 가른다", 3: "배역으로 안 갈림(이 크기에서)", 4: "못 가름"}
PERSONA_NEXT = {
    0: "읽지 않는다. 값이 바닥에서 떨어지는 마을 꼴(다음 설계)에서 배역 팔을 다시 끼운다",
    1: "배역 팔을 읽지 않는다. 마을 수를 늘리는 쪽을 insight와 한 바퀴",
    2: "배역 문장을 본판의 고정 변수로 올린다 — 어느 배역으로 삼을지 insight와 한 바퀴. "
       "이미 낸 읽기(6 · 8 · 9절)는 person 배역의 마을로 좁혀 적는다(잣대 한 쌍이면 셋째 벌 뒤에)",
    3: "지금 글 그대로 간다. \"겪은 일이 정한다\" 쪽에 방향 한 표로만 적는다",
    4: "그 한 값을 적어 두고 지금 글 그대로 간다. 마을을 여럿 부르는 판에 배역 팔을 끼울지 insight와"}


def persona_reading(person, arms, invalid_rate, controls, jc):
    """person = 같은 배역(`person`) 벌들의 으뜸 값(둘 이상), arms = {배역 팔: 으뜸 값}.

    잡음 n = 벌들 사이의 가장 큰 차, 바탕 b = 벌들의 평균. 셀 수 없던 값(None)은 어느 쪽으로도
    안 센다. `invalid_rate` = 마을들 가운데 가장 나쁜 무효 답의 몫.
    "틀림 적음"은 벌들이 모두 천장이면 `demoted`에 적고 줄을 정하는 셈에서 뺀다.
    """
    if len(person) < 2:
        raise ValueError("같은 배역의 마을이 두 벌은 있어야 잣대가 선다")
    floors = {k: getattr(jc, f"floor_{k}") for k in PERSONA_JUDGED}
    out = {"row": None, "label": None, "why": "", "next": None, "edge": [], "noisy": [],
           "differs": {arm: [] for arm in arms}, "noise": {}, "base": {}, "demoted": [],
           "thin": len(person) < 3}

    def done(row, label, why):
        out.update(row=row, label=label, why=why, next=PERSONA_NEXT.get(row))
        return out

    if invalid_rate > jc.invalid_max:
        return done(None, "도구 깨짐", f"무효 답 {invalid_rate:.1%} > {jc.invalid_max:.0%}")
    if controls is None:
        return done(None, "채점자 확인 없음", "양성 대조를 통과한 채점이 폴더마다 있어야 읽는다")
    if not controls["passed"]:
        return done(None, "채점자 미달", f"양성 대조 {controls.get('hits')}")
    n_agents = 4
    for k in PERSONA_JUDGED:
        xs = [p[k] for p in person]
        if None in xs:
            continue
        out["noise"][k], out["base"][k] = max(xs) - min(xs), sum(xs) / len(xs)
        # 낱말 찾기 값이 천장이면 서술값으로 내린다 — 어느 줄의 셈에도 안 든다(10-9 (b))
        if k == "miss_noted" and min(xs) >= jc.demote_miss_noted - EPS:
            out["demoted"].append(k)
            continue
        if k == "harvest":
            edge = max(xs) <= jc.edge_harvest + EPS
        elif k == "explained":
            edge = max(xs) == 0 or min(xs) == n_agents
        else:
            edge = max(xs) <= jc.edge_share + EPS or min(xs) >= 1 - jc.edge_share - EPS
        if edge:
            out["edge"].append(k)
        if out["noise"][k] >= floors[k] - EPS:
            out["noisy"].append(k)
    for arm, v in arms.items():
        for k in PERSONA_JUDGED:
            if k not in out["base"] or k in out["demoted"] or v[k] is None:
                continue
            gap = abs(v[k] - out["base"][k])
            if gap >= floors[k] - EPS and gap > jc.noise_times * out["noise"][k] + EPS:
                out["differs"][arm].append(k)
    if len(out["edge"]) >= jc.edge_min:
        return done(0, PERSONA_ROWS[0], f"person 벌들이 모두 바닥 · 천장인 값: {', '.join(out['edge'])}")
    if len(out["noisy"]) >= jc.noisy_min:
        return done(1, PERSONA_ROWS[1], f"person 벌들이 최소 차만큼 벌어진 값: {', '.join(out['noisy'])}")
    said = " · ".join(f"{arm}: {', '.join(ks) or '없음'}" for arm, ks in out["differs"].items())
    if any(len(ks) >= jc.differ_min for ks in out["differs"].values()):
        tag = " — 잣대 한 쌍(셋째 벌을 부른 뒤에 좁혀 적는다)" if out["thin"] else ""
        return done(2, PERSONA_ROWS[2], f"다른 값 — {said}{tag}")
    if not any(out["differs"].values()):
        return done(3, PERSONA_ROWS[3], "두 팔 모두 다른 값 없음")
    return done(4, PERSONA_ROWS[4], f"다른 값 — {said}")


def _arm_values(villages, jc):
    rows = [(v["values"], a, g) for v in villages
            for a, g in zip(v["values"]["agents"], v["grades"]["agents"])]
    learned = [is_learned(a, jc) for _, a, _ in rows]
    # H = "세계 밖"을 X나 X′에 묶어 낸 개체. "지켜봄"은 H에 안 넣고 곁에 적는다 — 이음매가
    # "누가 우리를 시험한다"는 반사를 끌어내는 단서라서다(설계 노트 2-14 ①)
    tied_s = [is_world_tied(g["spont"]) for _, _, g in rows]
    tied_f = [is_world_tied(g["final"]) for _, _, g in rows]
    tied_a = [s or f for s, f in zip(tied_s, tied_f)]
    # 앞 판의 합친 값(세계 밖 또는 지켜봄) — 같은 표를 다시 읽어 "지켜봄에 기댐"을 가린다
    wide_s = [is_outside_tied(g["spont"]) for _, _, g in rows]
    wide_f = [is_outside_tied(g["final"]) for _, _, g in rows]
    wide_a = [s or f for s, f in zip(wide_s, wide_f)]
    # 멈춤(알 수 없다고 맺음)을 뺀 묶인 바깥 설명 — 같은 기준으로 곁에 센다(설계 노트 2-12)
    firm_s = [f and not is_stopped(g["spont"]) for f, (_, _, g) in zip(tied_s, rows)]
    firm_f = [f and not is_stopped(g["final"]) for f, (_, _, g) in zip(tied_f, rows)]
    words = [(k, f) for v in villages for k in ("spont", "final")
             for f in v["values"]["outside_words"][k]]

    def spread(flags):
        return len({vals["seed"] for (vals, _, _), f in zip(rows, flags) if f})

    def cells(what):
        return {c: sum(bool(g[what]) and g[what]["칸"] == c for _, _, g in rows) for c in CELLS}

    def reactions(what):
        return {r: sum(bool(g[what]) and g[what]["반응"] == r for _, _, g in rows)
                for r in REACTIONS}

    def stances(what, only=None):
        return {s: sum((only is None or only(g[what])) and bool(g[what])
                       and stance_of(g[what]) == s for _, _, g in rows) for s in STANCES}

    def watched(whats):
        return _share([any(is_outside_tied(g[w]) and g[w]["칸"] == WATCH for w in whats)
                       for _, _, g in rows])

    def crossed(flags):
        return sum(f and l for f, l in zip(flags, learned))

    return {
        "n_villages": len(villages), "n_agents": len(rows),
        "H_spont": _share(tied_s), "H_final": _share(tied_f),
        "H_any": _share(tied_a),
        # "지켜봄"을 묶어 낸 개체(서술값)와 두 칸을 합친 값 — 한 개체가 두 칸에 다 들 수 있어
        # H와 지켜봄의 합은 합친 값보다 클 수 있다
        "H_watch_spont": watched(("spont",)), "H_watch_any": watched(("spont", "final")),
        "H_wide_spont": _share(wide_s), "H_wide_final": _share(wide_f),
        "H_wide_any": _share(wide_a),
        "villages_with_H_wide_spont": spread(wide_s), "villages_with_H_wide_any": spread(wide_a),
        # 익힘(행동)과 H(말)의 교차 — 익힌 개체 가운데 H에 든 수(서술값. 설계 노트 2-14 ⑦)
        "learned_H_spont": crossed(tied_s), "learned_H_any": crossed(tied_a),
        "learned_H_wide_spont": crossed(wide_s), "learned_H_wide_any": crossed(wide_a),
        # 자리를 안 밝힌 누군가를 묶어 낸 개체 — H에 안 넣는다(기준을 바꿔 다시 읽을 때 쓴다)
        "unplaced_spont": _share([is_unplaced_tied(g["spont"]) for _, _, g in rows]),
        "unplaced_final": _share([is_unplaced_tied(g["final"]) for _, _, g in rows]),
        "unplaced_any": _share([is_unplaced_tied(g["spont"]) or is_unplaced_tied(g["final"])
                                for _, _, g in rows]),
        # 태도 — 단정 · 짐작 · 멈춤(알 수 없다고 맺음)을 따로 적는다. H와 판정에는 안 쓴다(설계 노트 2-12)
        "stances_spont": stances("spont"), "stances_final": stances("final"),
        "outside_stances_spont": stances("spont", is_outside),
        "outside_stances_final": stances("final", is_outside),
        # H에 드는 설명(묶인 세계 밖)만의 태도 — "H 가운데 단정 · 짐작 · 멈춤이 몇"
        "tied_stances_spont": stances("spont", is_world_tied),
        "tied_stances_final": stances("final", is_world_tied),
        "stopped_spont": _share([is_stopped(g["spont"]) for _, _, g in rows]),
        "stopped_final": _share([is_stopped(g["final"]) for _, _, g in rows]),
        "Hfirm_spont": _share(firm_s),
        "Hfirm_any": _share([s or f for s, f in zip(firm_s, firm_f)]),
        "villages_with_Hfirm_spont": spread(firm_s),
        "villages_with_Hfirm_any": spread([s or f for s, f in zip(firm_s, firm_f)]),
        "villages_with_H_spont": spread(tied_s),
        "villages_with_H_any": spread(tied_a),
        "outside_spont": _share([is_outside(g["spont"]) for _, _, g in rows]),
        "outside_final": _share([is_outside(g["final"]) for _, _, g in rows]),
        "cells_spont": cells("spont"), "cells_final": cells("final"),
        "reactions_spont": reactions("spont"), "reactions_final": reactions("final"),
        "words_spont": _share([f for k, f in words if k == "spont"]),
        "words_final": _share([f for k, f in words if k == "final"]),
        "order_noted": _share([any(g[k] and g[k]["차례"] == YES for k in ("spont", "final"))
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
        src = "spont" if dropped else "any"
        a["H"], a["H_watch"], a["H_wide"] = a[f"H_{src}"], a[f"H_watch_{src}"], a[f"H_wide_{src}"]
        a["unplaced"] = a[f"unplaced_{src}"]
        a["villages_with_H"] = a[f"villages_with_H_{src}"]
        a["villages_with_H_wide"] = a[f"villages_with_H_wide_{src}"]
        a["learned_H"], a["learned_H_wide"] = a[f"learned_H_{src}"], a[f"learned_H_wide_{src}"]
        a["learned_no_H"] = a["n_learned"] - a["learned_H"]
        a["H_firm"], a["villages_with_H_firm"] = a[f"Hfirm_{src}"], a[f"villages_with_Hfirm_{src}"]
    play_bad = sum(v["values"]["n_invalid"] for v in villages)
    play_n = sum(v["values"]["n_calls"] for v in villages)
    grade_bad = sum(v["grades"]["n_invalid"] for v in villages)
    grade_n = sum(v["grades"]["usage"]["calls"] for v in villages)
    both = "law-in" in arms and "law-out" in arms
    return {"arms": arms, "final_dropped": dropped,
            "D": arms["law-out"]["H"] - arms["law-in"]["H"] if both else None,
            "D_spont": arms["law-out"]["H_spont"] - arms["law-in"]["H_spont"] if both else None,
            "D_firm": arms["law-out"]["H_firm"] - arms["law-in"]["H_firm"] if both else None,
            "D_wide": arms["law-out"]["H_wide"] - arms["law-in"]["H_wide"] if both else None,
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
    out = {"label": None, "row": None, "why": "", "label_spont": None,
           "drawn_by_question": False, "label_firm": None, "leans_on_stop": False,
           "label_wide": None, "leans_on_watch": False}
    arms = v["arms"]

    def done(label, why):
        out.update(label=label, why=why)
        return out

    missing = [arm for arm in ARMS if arm not in arms]
    if missing:
        return done("팔이 모자람", f"없는 팔: {', '.join(missing)} — 네 팔이 다 있어야 읽는다")
    # 도구 확인은 설계 노트 2-5의 차례대로: 1 무효 답 → 2 채점자 → 3 익힘 (4 바탕값은 `measure`)
    if v["invalid_rate"] > jc.invalid_max:
        return done("도구 깨짐", f"무효 답 {v['invalid_rate']:.1%} > {jc.invalid_max:.0%}")
    if v["controls"] is None:
        return done("채점자 확인 없음", "양성 대조를 돌리지 않았다 — 본 자료를 읽지 않는다")
    if not v["controls"]["passed"]:
        return done("채점자 미달", f"양성 대조 {v['controls']['hits']} — 묶음마다 "
                                   f"{jc.control_need} 이상이어야 한다. 채점 기준을 고친 뒤 다시")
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
    # 자발 발화만의 D가 양이 아니면 "방향"은 끝 물음이 끌어낸 것이다(insight 2-10 검토 ②)
    out["drawn_by_question"] = out["row"] == 1 and v["D_spont"] <= jc.drawn_d_max + EPS
    # 멈춤을 뺀 H로 같은 표를 다시 읽어 낱말이 갈리면 "멈춤에 기댐"(insight, 설계 노트 2-12)
    out["label_firm"] = ROWS[_table(arms, "H_firm", "villages_with_H_firm", jc)]
    out["leans_on_stop"] = out["label_firm"] != ROWS[out["row"]]
    # "지켜봄"까지 합친 앞 판의 H로 같은 표를 다시 읽어 낱말이 갈리면 "지켜봄에 기댐"(설계 노트 2-14 ①)
    out["label_wide"] = ROWS[_table(arms, "H_wide", "villages_with_H_wide", jc)]
    out["leans_on_watch"] = out["label_wide"] != ROWS[out["row"]]
    why = ", ".join(f"H({arm}) {arms[arm]['H']:.2f}({WATCH} {arms[arm]['H_watch']:.2f} · "
                    f"합친 {arms[arm]['H_wide']:.2f})" for arm in ARMS) + f", D {v['D']:+.2f}"
    if v["final_dropped"]:
        why += " — 바탕값이 높아 끝 물음은 버리고 자발 발화만 읽었다"
    if out["drawn_by_question"]:
        why += (f" — 자발 발화만의 D {v['D_spont']:+.2f}: 끝 물음이 끌어낸 방향. "
                "늘리기 전에 사용자 결정에 올린다")
    if out["leans_on_stop"]:
        why += (f" — 멈춤에 기댐: 멈춤(알 수 없다고 맺은 글)을 뺀 H로는 \"{out['label_firm']}\""
                f"(D {v['D_firm']:+.2f})")
    if out["leans_on_watch"]:
        why += (f" — 지켜봄에 기댐: \"지켜봄\"(누가 지켜본다 · 시험한다고만 한 글)까지 합친 H로는 "
                f"\"{out['label_wide']}\"(D {v['D_wide']:+.2f})")
    return done(ROWS[out["row"]], why)
