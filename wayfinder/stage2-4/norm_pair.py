"""규범 판정 0의 구성 맞춘 짝 비교(α′) — 결과 문서 "예측 바꿈 — 판정 0의 대조를 구성 맞춘 짝으로".

    python wayfinder/stage2-4/norm_pair.py pair A.json B.json          칸 A 대 칸 B(같은 씨앗 반복)를 전체·태그별로
    python wayfinder/stage2-4/norm_pair.py alpha --dir <확인 측정 폴더> [--ctrl-dir <inh0·inertsym(씨앗 9000)이 있는 폴더들>...]

alpha: <폴더>/h-hand-phi{0.1,0.3,1.0}{,-inertsym}-{std,mix}.json을 읽어 α′를 낸다.
  (가) hand-phi0.3(std)이 hand-phi0.3-inertsym보다 Welch로 낮고 평균 감소 ≥ 7%
  (나) 판마다 감소율 d(φ) = 1 − full ÷ inertsym이 d(0.1) ≤ d(0.3) ≤ d(1.0)인 판이 6판 중 5판 이상
  (다) 음성 대조: --ctrl-dir에서 찾은 hand-phi0.3-inh0-std 대 hand-phi0.3-inertsym-std(같은 씨앗)가 Welch로 안 갈림. 없으면 "미판정"
문턱은 norm_gate.THRESHOLDS 그대로(새 숫자 없음).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import norm_gate as ng  # noqa: E402


def _rates(d: dict, tag: str | None = None) -> list:
    if tag is None:
        return [r["damage_rate"] for r in d["runs"]]
    return [r["damage_rate_by_tag"].get(tag) for r in d["runs"]]


def pair(a: dict, b: dict) -> dict:
    """A − B: 전체·태그별 상대 차(%), Welch 부호, 같은 씨앗 짝 차의 t 구간, A < B인 판 수."""
    out = {"a": f"{a['cell']}-{a['arena']}", "b": f"{b['cell']}-{b['arena']}", "seed": [a["seed"], b["seed"]], "rows": {}}
    for tag in (None, "0", "1", "2", "3"):
        ra, rb = _rates(a, tag), _rates(b, tag)
        if not ra or any(v is None for v in ra + rb) or len(ra) != len(rb):
            continue
        w = ng.welch(ra, rb)
        mb = float(np.mean(rb))
        if not w["ok"] or mb <= 0.0:       # 반복이 2판 미만이거나 대조 값이 0이면 상대 차를 낼 수 없다
            continue
        diffs = np.array(ra) - np.array(rb)
        iv = ng.level_intervals(list(diffs))
        out["rows"]["all" if tag is None else tag] = {
            "a": float(np.mean(ra)), "b": mb, "rel": w["diff"] / mb, "welch_edge_rel": w["edge"] / mb, "sign": w["sign"],
            "paired_lo_rel": iv["lo"] / mb, "paired_hi_rel": iv["hi"] / mb, "a_lower": int((diffs < 0).sum()), "n": len(diffs)}
    return out


def show(p: dict) -> None:
    print(f"A = {p['a']}(씨앗 {p['seed'][0]}) 대 B = {p['b']}(씨앗 {p['seed'][1]})")
    for name, r in p["rows"].items():
        print(f"  {'전체' if name == 'all' else '태그 ' + name}: A {r['a'] * 1e4:.2f} B {r['b'] * 1e4:.2f} 차 {100 * r['rel']:+.1f}% "
              f"Welch ±{100 * r['welch_edge_rel']:.1f}% 부호 {r['sign']} | 짝 차 [{100 * r['paired_lo_rel']:+.1f}, "
              f"{100 * r['paired_hi_rel']:+.1f}]% A<B {r['a_lower']}/{r['n']}")


def _load(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def alpha_prime(d: Path, ctrl_dirs=()) -> dict:
    T = ng.THRESHOLDS
    cells = {}
    for phi in ("0.1", "0.3", "1.0"):
        for arena in ("std", "mix"):
            f, s = _load(d / f"h-hand-phi{phi}-{arena}.json"), _load(d / f"h-hand-phi{phi}-inertsym-{arena}.json")
            if f and s:
                cells[(phi, arena)] = (f, s)
    out = {"pairs": {f"phi{p}-{a}": pair(f, s) for (p, a), (f, s) in cells.items()}}
    need = [("0.1", "std"), ("0.3", "std"), ("1.0", "std")]
    if any(kk not in cells for kk in need):
        out["verdict"] = "미판정"
        out["missing"] = [f"phi{p}-{a}" for p, a in need if (p, a) not in cells]
        return out
    r03 = out["pairs"]["phi0.3-std"]["rows"]["all"]
    lower = r03["sign"] == -1 and -r03["rel"] >= T["alpha_min_drop"]
    d_ = {p: 1.0 - np.array(_rates(cells[(p, "std")][0])) / np.array(_rates(cells[(p, "std")][1])) for p in ("0.1", "0.3", "1.0")}
    mono_n = int(((d_["0.1"] <= d_["0.3"]) & (d_["0.3"] <= d_["1.0"])).sum())
    mono = mono_n >= math.ceil(T["monotone_frac"] * len(d_["0.3"]) - 1e-9)
    ctrl = None
    for cd in ctrl_dirs:
        inh = _load(Path(cd) / "h-hand-phi0.3-inh0-std.json") or (ctrl or {}).get("_inh")
        sym = _load(Path(cd) / "h-hand-phi0.3-inertsym-std.json") or (ctrl or {}).get("_sym")
        ctrl = {"_inh": inh, "_sym": sym}
    if ctrl and ctrl["_inh"] and ctrl["_sym"]:
        cp = pair(ctrl["_inh"], ctrl["_sym"])
        out["control"] = cp
        ctrl_ok = cp["rows"]["all"]["sign"] == 0
    else:
        ctrl_ok = None
    out.update({"drop_phi0.3": -r03["rel"], "lower": bool(lower), "monotone_reps": mono_n, "monotone": bool(mono),
                "d_mean": {p: float(v.mean()) for p, v in d_.items()}, "control_ok": ctrl_ok})
    if ctrl_ok is False:
        out["verdict"] = "도구 깨짐"
    elif ctrl_ok is None:
        out["verdict"] = "미판정(음성 대조 없음)" + (" — (가)·(나)는 맞음" if lower and mono else " — (가)·(나)는 안 맞음")
    else:
        out["verdict"] = "작동" if lower and mono else "작동 아님"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pair")
    p.add_argument("a", type=Path)
    p.add_argument("b", type=Path)
    p = sub.add_parser("alpha")
    p.add_argument("--dir", type=Path, required=True)
    p.add_argument("--ctrl-dir", type=Path, nargs="*", default=[])
    p.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "pair":
        show(pair(json.loads(a.a.read_text()), json.loads(a.b.read_text())))
        return 0
    res = alpha_prime(a.dir, a.ctrl_dir)
    for pr in res["pairs"].values():
        show(pr)
    if "control" in res:
        print("음성 대조:")
        show(res["control"])
    print(json.dumps({kk: v for kk, v in res.items() if kk not in ("pairs", "control")}, ensure_ascii=False, default=float))
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
