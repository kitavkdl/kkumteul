"""먹이 알갱이 굵기 사다리 읽기: `info_value.py --set food_energy=<굵기>`로 잰 json들에서 낱말 하나를 낸다.

총 유입은 그대로 두고 알만 굵고 드물게 한 세계마다, 먹이 아는 쪽의 가기만 하는 쪽 대비 처음 개체 섭취
(`intake_rate_f_g2_vs4`)가 서는가(평균 ≥ 2%이고 > 2 × 판 간 표본 sd — info_value 요약의 `pass` 그대로)를 본다.
낱말(기준 절 "차례 7 — 먹이 알갱이 굵기 사다리"에 미리 적은 것):
    바탕에서도 선다    — 가장 가는 눈금(대조)이 섬
    굵기를 따라 선다   — 가장 굵은 눈금이 서고 대조는 안 서고 굵은 쪽 평균 > 대조 평균
    갈린다            — 대조 밖의 눈금 하나라도 서지만 위 꼴은 아님
    평평하다          — 어느 눈금도 안 섬
    셈 없음           — 눈금이 둘 미만이거나 판 수가 모자란 눈금이 있음
눈금 이름은 손 안 댄 쪽의 "정해진 T스텝 동안 먹은 양의 CV"(cv_T ≈ 끼니 간격 CV × √(간격 평균 ÷ T) — 끼니 간격 CV는
마구잡이로 만나면 굵기와 무관하게 1 언저리라 서술로만). 알의 평균 수명 = 평균 알 수 ÷ (food_inflow ÷ food_energy).

    python wayfinder/stage2-4/grain_ladder.py read <g1.json> <g2.json> <g4.json> [--json <verdict.json>] [--reps 6]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import info_value as iv  # noqa: E402
import retaliation as rt_  # noqa: E402

KEY = "intake_rate_f_g2_vs4"
SIDE = ("intake_rate_f_g1_vs4", "intake_rate_f_g3_vs4", "intake_rate_f_g4_vs0", "intake_rate_g2_vs4", "growth_g2_vs4")
T_WINDOW = 1000.0                    # 먹은 양의 흩어짐(cv_T)을 어림하는 창 — 한 세대쯤(스텝)
W_BASE, W_UP, W_SPLIT, W_FLAT, W_VOID ="바탕에서도 선다", "굵기를 따라 선다", "갈린다", "평평하다", "셈 없음"


def grain_of(d: dict, default: float = 1.0) -> float:
    """json의 `--set`에서 food_energy를 읽는다(없으면 저장된 값 = default)."""
    g = default
    for kv in d.get("args", {}).get("set") or []:
        k, _, v = kv.partition("=")
        if k.strip() == "food_energy":
            g = float(v)
    return g


def saved_config(d: dict) -> dict:
    """측정에 쓴 체크포인트의 저장된 설정(곁 json). 못 읽으면 빈 dict."""
    try:
        return json.loads(Path(d["args"]["ckpt"]).with_suffix(".json").read_text())["config"]
    except (OSError, KeyError, ValueError):
        return {}


def slope(v: list) -> float | None:
    """판 차례(0, 1, …)에 따른 값의 기울기(판당)."""
    y = np.array([x for x in v if x is not None], dtype=float)
    if len(y) < 3:
        return None
    return float(np.polyfit(np.arange(len(y)), y, 1)[0])


def rung(d: dict, cfg: dict | None = None) -> dict:
    cfg = saved_config(d) if cfg is None else cfg
    g = grain_of(d, float(cfg.get("food_energy", 1.0)))
    sm = d.get("summary", {})
    main = rt_.with_t(dict(sm.get(KEY, {"n": 0})))
    out = {"grain": g, "n": int(main.get("n", 0)), "main": main, "stands": bool(main.get("pass", False)),
           "stands_t": bool(main.get("n", 0) >= 2 and "t" in main and main["mean"] >= 0.02
                            and main["t"] >= rt_.t_crit(main["n"] - 1) and main.get("pos") == main["n"]),
           "by_rep": [r.get(KEY) for r in d.get("reps", [])],
           "side": {k: sm[k] for k in SIDE if k in sm}}
    out["rep_slope"] = slope(out["by_rep"])
    for name in ("meal_gap_cv", "meal_gap_mean", "meal_size", "armed_frac", "fired_frac", "pop1", "food_alive_mean"):
        if name in sm:
            out[name] = sm[name]
        elif d.get("reps") and all(name in r for r in d["reps"]):
            # 요약에 없으면(옛 요약은 한 무리라도 간격이 모자라면 눈금을 통째로 뺐다) 판별 값에서 빈 칸만 빼고 평균한다
            out[name] = iv.mean_skip_none([r[name] for r in d["reps"]])
    if out.get("meal_gap_cv") and out.get("meal_gap_mean"):
        # 정해진 T스텝 동안 먹은 끼니 수의 CV(갱신 과정 어림): 간격 CV × √(간격 평균 ÷ T). 눈금 사이의 비는 T와 무관하다
        out["cv_T"] = [None if c is None or m is None else c * (m / T_WINDOW) ** 0.5
                       for c, m in zip(out["meal_gap_cv"], out["meal_gap_mean"])]
    inflow = cfg.get("food_inflow")
    if inflow and "food_alive_mean" in sm:
        out["food_life"] = float(sm["food_alive_mean"]) / (float(inflow) / g)
    return out


def word(rungs: list, reps: int = 6) -> str:
    """rungs는 굵기 오름차순. 맨 앞이 대조(가장 가는 눈금)."""
    if len(rungs) < 2 or any(r["n"] < reps for r in rungs):
        return W_VOID
    base, top = rungs[0], rungs[-1]
    if base["stands"]:
        return W_BASE
    if top["stands"] and top["main"]["mean"] > base["main"]["mean"]:
        return W_UP
    if any(r["stands"] for r in rungs[1:]):
        return W_SPLIT
    return W_FLAT


def judge(ds: list, reps: int = 6, cfgs: list | None = None) -> dict:
    rungs = sorted((rung(d, None if cfgs is None else cfgs[i]) for i, d in enumerate(ds)), key=lambda r: r["grain"])
    if len({r["grain"] for r in rungs}) != len(rungs):
        raise ValueError("같은 굵기의 json이 둘 이상이다")
    return {"key": KEY, "reps": reps, "rungs": rungs, "word": word(rungs, reps)}


def _pm(v: dict | None) -> str:
    if not v or "mean" not in v:
        return "없음"
    s = f"{v['mean'] * 100:+.1f}% ± {v['sd'] * 100:.1f}%({v.get('pos', '?')}/{v['n']} 양"
    if "t" in v:
        s += f" · t {v['t']:.2f} · 95% 구간 {v['ci95'][0] * 100:+.1f} ~ {v['ci95'][1] * 100:+.1f}% · p {v['p']:.3f}"
    return s + ")"


def _l(v, nd: int = 3) -> str:
    return "없음" if v is None else "[" + " · ".join("—" if x is None else f"{x:.{nd}f}" for x in v) + "]"


def print_judge(v: dict, out=None) -> None:
    out = out or sys.stdout
    print(f"낱말: {v['word']}", file=out)
    for r in v["rungs"]:
        print(f"굵기 {r['grain']:g}× — 주 값(먹이 아는 쪽 대 가기만 하는 쪽 · 처음 개체 섭취) {_pm(r['main'])} → "
              f"{'선다' if r['stands'] else '안 선다'}(고친 잣대 꼴: {'선다' if r['stands_t'] else '안 선다'})", file=out)
        cv, gm, ms = r.get("meal_gap_cv"), r.get("meal_gap_mean"), r.get("meal_size")
        if cv and cv[0] is not None and gm and gm[0] is not None:
            print(f"  눈금: 손 안 댄 쪽 {T_WINDOW:.0f}스텝 동안 먹은 양의 CV(어림) {r['cv_T'][0]:.3f} · 끼니 간격 CV {cv[0]:.3f} · "
                  f"평균 {gm[0]:.1f}스텝 · 끼니 크기 {ms[0]:.3f}"
                  + (f" · 평균 알 수 {r['food_alive_mean']:.0f} · 알 수명 {r['food_life']:.1f}스텝" if "food_life" in r else ""),
                  file=out)
        print(f"  걸릴 수 있던 몫 {_l(r.get('armed_frac'))} · 걸린 몫 {_l(r.get('fired_frac'))} · 끝 머릿수 {_l(r.get('pop1'), 0)}",
              file=out)
        print(f"  판별 주 값 {_l(r['by_rep'])} · 판 차례 기울기 "
              f"{'없음' if r['rep_slope'] is None else format(r['rep_slope'], '+.4f')}", file=out)
        for k, s in r["side"].items():
            print(f"  {k}: {_pm(s)}", file=out)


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
