"""아는 쪽 몫 곡선 읽기: `info_value.py --shares 0,f,0,1−f`로 잰 팔들(f = 먹이 아는 쪽의 처음 몫 · 나머지는 가기만 하는 쪽)에서
"아는 개체가 흔해지면 앎의 값이 어떻게 바뀌는가"를 읽는다. 기준 절 "추천 2 — 아는 쪽 몫 곡선"에 미리 적은 셈 그대로.

판별 값(처음 태그를 받은 개체의 섭취 ÷ 그 개체들이 산 개체-스텝 = `intake_rate_f`):
    W_k = 태그 2(먹이 아는 쪽) · W_g = 태그 4(가기만 하는 쪽) · ρ(f) = W_k ÷ W_g − 1
주 값 둘(양 끝 팔 f_lo · f_hi의 같은 판 번호끼리 짝 차 — 태그를 붙이기 전까지 세계가 같다):
    (A) Δρ = ρ(f_hi) − ρ(f_lo)          낱말: 평균 ≥ +0.05이고 > 2 sd → 커진다 / 평균 ≤ −0.05이고 |평균| > 2 sd → 사라진다 / 못 가름
    (B) L = W_k(f_hi) ÷ W_k(f_lo) − 1   낱말: 평균 ≤ −0.02이고 |평균| > 2 sd → 덜 먹는다 / 못 가름
(B)는 총 섭취 = 유입(장부상 제로섬)이면 ρ가 그대로여도 손셈 (1 + f_lo ρ) ÷ (1 + f_hi ρ) − 1로 정해진다 — 서도 새 사실이 아니고
(A)와 같은 말을 하는지의 대조로만 쓴다. 낱말은 굵기 1(주)에만 붙이고 다른 굵기는 같은 값을 서술로만 낸다.
도구 확인(값보다 먼저): 판 수 · 처음 머릿수의 태그 2 몫 = f ± 0.01 · 태그 0 · 1 · 3이 0 · 끼니당 섭취 = 굵기 ± 3% · 장부 잔차 < 10⁻⁶ ·
같은 판의 처음 머릿수 · 시작 스텝이 팔 사이 같다 · 팔 사이 전체 섭취율(총 섭취 ÷ 개체-스텝)의 차 5% 안(넘으면 (B)의 손셈 읽기를 안 쓴다).

    python wayfinder/stage2-4/share_curve.py read <g1-f02.json> … [--json <verdict.json>] [--reps 6]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import grain_ladder as gl  # noqa: E402
import phase_sync as ps  # noqa: E402
import retaliation as rt_  # noqa: E402

K, G = 2, 4                              # 먹이 아는 쪽 · 가기만 하는 쪽의 태그
MAIN_GRAIN = 1.0                         # 낱말을 붙이는 굵기(그 밖은 서술만)
A_MIN, B_MAX = 0.05, -0.02               # (A) · (B)의 낱말 문턱
SHARE_TOL, MEAL_TOL, LEDGER_TOL, INTAKE_TOL = 0.01, 0.03, 1e-6, 0.05
ARMS = (0.02, 0.125, 0.5, 0.95)          # 기준에 적은 팔 넷(Δρ · L은 양 끝 0.02 · 0.95의 짝 차)
RHO_REF = {1.0: 0.082, 4.0: 0.247}       # 손셈에 쓰는 ρ(굵기 사다리에서 잰 값 — 기준 절에 미리 적음)
A_UP, A_DOWN, A_NONE = "아는 쪽이 흔할수록 모르는 손해가 커진다", "아는 쪽이 흔할수록 아는 이득이 사라진다", "기울기를 못 가름"
B_LESS, B_NONE = "아는 쪽이 늘면 아는 쪽이 덜 먹는다", "못 가름"
W_VOID, W_DESC = "셈 없음", "서술만"


def share_of(d: dict) -> float:
    """json의 `--shares`에서 먹이 아는 쪽의 처음 몫 f."""
    sh = d.get("args", {}).get("shares")
    if not sh or len(sh) != 4:
        raise ValueError("--shares로 잰 json이 아니다")
    return float(sh[K - 1])


def _ratio(a, b):
    return None if a is None or b is None or b <= 0 else a / b - 1.0


def _tot(r: dict, name: str) -> float:
    """무리별 율(개체-스텝당) × 개체-스텝의 합 = 그 판의 총량."""
    return float(sum(v * a for v, a in zip(r[name], r["agent_steps"])))


def arm(d: dict, grain: float) -> dict:
    """팔 하나(f 하나): 판별 값과 도구 확인."""
    f, reps = share_of(d), d.get("reps", [])
    rows, bad = [], []
    for r in reps:
        n0, n1, steps = sum(r["pop0"]), sum(r["pop1"]), sum(r["agent_steps"])
        meals, intake = _tot(r, "meal_rate"), _tot(r, "intake_rate")
        row = {"rep": r.get("rep"), "start_step": r.get("start_step"), "pop0": n0, "pop1": n1,
               "wk": r["intake_rate_f"][K], "wg": r["intake_rate_f"][G],
               "rho": _ratio(r["intake_rate_f"][K], r["intake_rate_f"][G]),
               "rho_all": _ratio(r["intake_rate"][K], r["intake_rate"][G]),       # 곁: 새끼까지 넣은 무리 전체 섭취의 비
               "share0": r["pop0"][K] / n0 if n0 else None, "share1": r["pop1"][K] / n1 if n1 else None,
               "share_steps": r["agent_steps"][K] / steps if steps else None,    # 창 안의 실제 몫(태그는 자손이 물려받는다)
               "intake_all": intake / steps if steps else None, "meal_size": intake / meals if meals else None,
               "fsurv_k": r["founder_surv"][K], "fsurv_g": r["founder_surv"][G], "ledger_rel": r.get("ledger_rel")}
        rows.append(row)
        tag = f"판 {row['rep']}"
        if row["share0"] is None or abs(row["share0"] - f) > SHARE_TOL:
            bad.append(f"{tag}: 처음 몫 {row['share0']}이 f {f:g} ± {SHARE_TOL}을 벗어남")
        if any(r["pop0"][g] != 0 for g in (0, 1, 3)):
            bad.append(f"{tag}: 태그 0 · 1 · 3에 개체가 있다 {r['pop0']}")
        if row["meal_size"] is None or abs(row["meal_size"] / grain - 1.0) > MEAL_TOL:
            bad.append(f"{tag}: 끼니당 섭취 {row['meal_size']}이 굵기 {grain:g} ± {MEAL_TOL:.0%}를 벗어남")
        if row["ledger_rel"] is None or row["ledger_rel"] >= LEDGER_TOL:
            bad.append(f"{tag}: 장부 잔차 {row['ledger_rel']}")
    out = {"f": f, "grain": grain, "n": len(rows), "rows": rows, "bad": bad}
    for key in ("rho", "rho_all", "wk", "wg", "share_steps", "share1", "intake_all", "fsurv_k", "fsurv_g"):
        out[key] = ps.msd([row[key] for row in rows], key in ("rho", "rho_all"))
    out["rho"] = rt_.with_t(out["rho"])
    return out


def paired(lo: dict, hi: dict, fn) -> list:
    """같은 판 번호끼리의 값 목록(어느 한쪽이 없거나 못 세면 None)."""
    by = {row["rep"]: row for row in hi["rows"]}
    return [fn(row, by[row["rep"]]) if row["rep"] in by else None for row in lo["rows"]]


def _stats(vals: list) -> dict:
    return rt_.with_t(ps.msd(vals, True))


def _stands_t(s: dict, sign: int, floor: float) -> bool:
    """고친 잣대 꼴(결재 대기 — 나란히 적기만): 문턱 + t 문턱(판 수별) + 부호가 모든 판에서 같다."""
    if s.get("n", 0) < 2 or "t" not in s:
        return False
    same = s["pos"] == s["n"] if sign > 0 else s["pos"] == 0
    return bool(sign * s["mean"] >= floor and sign * s["t"] >= rt_.t_crit(s["n"] - 1) and same)


def word_a(s: dict, reps: int) -> str:
    if s.get("n", 0) < reps:
        return W_VOID
    if s["mean"] >= A_MIN and s["split"]:
        return A_UP
    if s["mean"] <= -A_MIN and s["split"]:
        return A_DOWN
    return A_NONE


def word_b(s: dict, reps: int) -> str:
    if s.get("n", 0) < reps:
        return W_VOID
    return B_LESS if s["mean"] <= B_MAX and s["split"] else B_NONE


def hand_loss(rho: float, f_lo: float, f_hi: float) -> float:
    """총 섭취가 묶여 있고(제로섬) ρ가 f와 무관할 때 아는 쪽 섭취의 변화: (1 + f_lo ρ) ÷ (1 + f_hi ρ) − 1."""
    return (1.0 + f_lo * rho) / (1.0 + f_hi * rho) - 1.0


def order(means: list) -> str:
    """네 팔의 ρ 평균이 f를 따라 한쪽으로 차례대로 가는가."""
    if len(means) < 3 or any(m is None for m in means):
        return "셈 없음"
    d = [b - a for a, b in zip(means, means[1:])]
    return "차례대로 오름" if all(x > 0 for x in d) else "차례대로 내림" if all(x < 0 for x in d) else "차례 아님"


def curve(ds: list, grain: float, reps: int = 6) -> dict:
    """굵기 하나의 곡선: 팔들(f 오름차순) · 도구 확인 · (A) · (B)."""
    arms = sorted((arm(d, grain) for d in ds), key=lambda a: a["f"])
    if len({a["f"] for a in arms}) != len(arms):
        raise ValueError(f"굵기 {grain:g}에 같은 f의 json이 둘 이상이다")
    lo, hi = arms[0], arms[-1]
    bad = [f"f {a['f']:g} {b}" for a in arms for b in a["bad"]]
    bad += [f"f {a['f']:g}: 판 {a['n']}개(기준 {reps})" for a in arms if a["n"] != reps]
    if [a["f"] for a in arms] != list(ARMS):     # 팔이 빠지면 다른 끝점으로 Δρ · L을 내게 된다
        bad.append(f"팔이 기준({' · '.join(format(x, 'g') for x in ARMS)})과 다르다: {[a['f'] for a in arms]}")
    for a in arms[1:]:                      # 같은 판은 태그를 붙이기 전까지 같은 세계여야 짝이 된다
        for x, y in zip(lo["rows"], a["rows"]):
            if (x["rep"], x["start_step"], x["pop0"]) != (y["rep"], y["start_step"], y["pop0"]):
                bad.append(f"f {a['f']:g} 판 {y['rep']}: 처음 머릿수 · 시작 스텝이 f {lo['f']:g} 팔과 다르다")
    rates = [a["intake_all"].get("mean") for a in arms]
    spread = max(rates) / min(rates) - 1.0 if len(arms) > 1 and all(r for r in rates) else None
    intake_ok = spread is not None and spread <= INTAKE_TOL
    main = grain == MAIN_GRAIN
    out = {"grain": grain, "main": main, "arms": arms, "f_lo": lo["f"], "f_hi": hi["f"], "bad": bad, "tool_ok": not bad,
           "intake_spread": spread, "intake_ok": intake_ok, "order": order([a["rho"].get("mean") for a in arms])}
    if len(arms) < 2:
        return {**out, "word_a": W_VOID, "word_b": W_VOID}
    sub = lambda x, y: None if x is None or y is None else y - x  # noqa: E731
    a_s = _stats(paired(lo, hi, lambda x, y: sub(x["rho"], y["rho"])))
    b_s = _stats(paired(lo, hi, lambda x, y: _ratio(y["wk"], x["wk"])))
    a_all = _stats(paired(lo, hi, lambda x, y: sub(x["rho_all"], y["rho_all"])))
    wa, wb = word_a(a_s, reps), word_b(b_s, reps)
    rho_ref = RHO_REF.get(grain)
    hand = None if rho_ref is None else hand_loss(rho_ref, lo["f"], hi["f"])
    r_lo, r_hi = lo["rho"].get("mean"), hi["rho"].get("mean")
    out.update({
        "a": a_s, "b": b_s, "a_all": a_all,
        "word_a": wa if main else W_DESC, "word_b": wb if main else W_DESC,
        "a_t": {"up": _stands_t(a_s, +1, A_MIN), "down": _stands_t(a_s, -1, A_MIN)},
        "b_t": _stands_t(b_s, -1, -B_MAX),
        "hand": hand, "b_minus_hand": None if hand is None or "mean" not in b_s else b_s["mean"] - hand,
        # 잰 두 끝의 ρ를 제로섬 식에 넣은 값(총 섭취가 팔 사이 같을 때만 뜻이 있다): (B)가 (A)와 같은 말을 하는가
        "hand_from_rho": None if r_lo is None or r_hi is None else
        ((1.0 + r_hi) / (1.0 + hi["f"] * r_hi)) / ((1.0 + r_lo) / (1.0 + lo["f"] * r_lo)) - 1.0})
    return out


def judge(ds: list, reps: int = 6, cfgs: list | None = None) -> dict:
    by: dict = {}
    for i, d in enumerate(ds):
        cfg = gl.saved_config(d) if cfgs is None else cfgs[i]
        by.setdefault(gl.grain_of(d, float(cfg.get("food_energy", 1.0))), []).append(d)
    curves = [curve(by[g], g, reps) for g in sorted(by)]
    main = next((c for c in curves if c["main"]), None)
    return {"reps": reps, "curves": curves, "word_a": main["word_a"] if main else W_VOID,
            "word_b": main["word_b"] if main else W_VOID, "tool_ok": all(c["tool_ok"] for c in curves)}


def _pm(v: dict | None, pct: bool = False) -> str:
    if not v or "mean" not in v:
        return "없음"
    k, u = (100.0, "%") if pct else (1.0, "")
    s = f"{v['mean'] * k:+.3f}{u} ± {v['sd'] * k:.3f}{u}(n {v['n']}"
    if "pos" in v:
        s += f" · {v['pos']}/{v['n']} 양"
    if "t" in v:
        s += f" · t {v['t']:.2f} · 95% 구간 {v['ci95'][0] * k:+.3f} ~ {v['ci95'][1] * k:+.3f}{u} · p {v['p']:.3f}"
    return s + ")"


def _l(v: list, nd: int = 3) -> str:
    return "[" + " · ".join("—" if x is None else f"{x:+.{nd}f}" for x in v) + "]"


def print_judge(v: dict, out=None) -> None:
    out = out or sys.stdout
    print(f"낱말 (A): {v['word_a']} · (B): {v['word_b']} · 도구 확인 "
          f"{'통과' if v['tool_ok'] else '걸림 — 낱말을 쓰기 전에 아래 걸림 줄부터 본다'}", file=out)
    for c in v["curves"]:
        print(f"== 굵기 {c['grain']:g}×({'주 — 낱말' if c['main'] else '곁 — 서술만'}) · 도구 확인 "
              f"{'통과' if c['tool_ok'] else '걸림'} · 팔 사이 전체 섭취율 차 "
              f"{'없음' if c['intake_spread'] is None else format(c['intake_spread'], '.2%')}"
              f"({'5% 안' if c['intake_ok'] else '5% 밖 — 머릿수 · 총 섭취가 달라졌다 · (B)의 손셈 읽기를 안 쓴다'}) · ρ 평균 {c['order']}", file=out)
        for b in c["bad"]:
            print(f"  걸림: {b}", file=out)
        for a in c["arms"]:
            print(f"  f {a['f']:g}: ρ {_pm(a['rho'])} · 판별 {_l([r['rho'] for r in a['rows']])}", file=out)
            print(f"    W_k {_pm(a['wk'])} · W_g {_pm(a['wg'])} · 전체 섭취율 {_pm(a['intake_all'])}", file=out)
            print(f"    창 안의 실제 몫(개체-스텝) {_pm(a['share_steps'])} · 끝 머릿수 몫 {_pm(a['share1'])} · "
                  f"처음 개체가 끝까지 산 몫 아는 쪽 {_pm(a['fsurv_k'])} · 가기만 {_pm(a['fsurv_g'])}", file=out)
            print(f"    곁 — 무리 전체(새끼 포함) 섭취의 ρ {_pm(a['rho_all'])} · 판별 {_l([r['rho_all'] for r in a['rows']])}",
                  file=out)
            print(f"    판별 실제 몫(개체-스텝) {_l([r['share_steps'] for r in a['rows']])} · 끝 머릿수 몫 "
                  f"{_l([r['share1'] for r in a['rows']])}", file=out)
        if "a" not in c:
            continue
        # 낱말은 주 굵기에만 붙인다 — 곁 굵기는 숫자만(고친 잣대 꼴의 낱말도 안 찍는다)
        ta = f"(고친 잣대 꼴: {'커진다' if c['a_t']['up'] else '사라진다' if c['a_t']['down'] else '못 가름'})" if c["main"] else ""
        tb = f"(고친 잣대 꼴: {'덜 먹는다' if c['b_t'] else '못 가름'})" if c["main"] else ""
        print(f"  (A) Δρ = ρ({c['f_hi']:g}) − ρ({c['f_lo']:g}): {_pm(c['a'])} → {c['word_a']}{ta}"
              f" · 곁(무리 전체) {_pm(c['a_all'])}", file=out)
        print(f"  (B) L = W_k({c['f_hi']:g}) ÷ W_k({c['f_lo']:g}) − 1: {_pm(c['b'], True)} → {c['word_b']}{tb}", file=out)
        if c["hand"] is not None:
            print(f"      손셈(ρ {RHO_REF[c['grain']]:+.3f}이 f와 무관할 때) {c['hand'] * 100:+.1f}% · 잰 값 − 손셈 "
                  f"{'없음' if c['b_minus_hand'] is None else format(c['b_minus_hand'] * 100, '+.1f') + '%p'} · 잰 두 끝의 ρ를 넣은 손셈 "
                  f"{'없음' if c['hand_from_rho'] is None else format(c['hand_from_rho'] * 100, '+.1f') + '%'}"
                  f"{'' if c['intake_ok'] else ' — 총 섭취가 팔 사이 달라 손셈 읽기를 안 쓴다'}", file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("read")
    rd.add_argument("jsons", type=Path, nargs="+")
    rd.add_argument("--json", type=Path)
    rd.add_argument("--reps", type=int, default=6)
    a = ap.parse_args(argv)
    if a.json and a.json.exists():
        print(f"이미 읽었다(한 번만 읽는다): {a.json}", file=sys.stderr)
        return 1
    v = judge([json.loads(p.read_text()) for p in a.jsons], a.reps)
    v["files"] = [str(p) for p in a.jsons]
    if a.json:
        a.json.write_text(json.dumps(v, ensure_ascii=False, indent=1, default=float))
    print_judge(v)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
