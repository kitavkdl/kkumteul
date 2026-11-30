"""P20 첫 계단 다시 읽기 — 경계 밀도와 뭉침 F (기준: develop 기록 "P20 첫 계단 다시 읽기").

    python sessions/develop/run5/p20_boundary.py <runs/convention 폴더> [--json 결과.json]

갈래마다 progress.jsonl의 줄에서 b = 1 − A, h = 2p(1 − p), F = 1 − b ÷ h를 내고, 굳는 창(처음부터 p가 0.1 아래나
0.9 위로 처음 나간 줄의 앞 줄까지)의 F 최댓값으로 읽는 줄을 정한다. 엔진은 돌리지 않는다.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

GAME = [f"K-{i}" for i in range(8)]
CTRL = ["F-0", "F-1"]
F_COARSE = 0.30          # 읽는 줄 1의 문턱(임시)
NEED = 6                 # 여덟 가운데 이 수 이상


def rows(path: Path) -> list[dict]:
    out = []
    for line in path.read_text().splitlines():
        r = json.loads(line)
        a, p = r["A"], r["p"]
        b, h = 1.0 - a, 2.0 * p * (1.0 - p)
        out.append({"rel": r["rel"], "p": p, "b": b, "h": h, "F": 1.0 - b / h if h > 0 else None})
    return out


def window(rs: list[dict]) -> list[dict]:
    """굳는 창: p가 0.1 아래(0.9 위)로 처음 나간 줄의 앞 줄까지."""
    for i, r in enumerate(rs):
        if r["p"] <= 0.1 or r["p"] >= 0.9:
            return rs[:i]
    return rs


def slope(rs: list[dict]):
    """log b 대 log t의 최소제곱 기울기. 줄이 다섯 미만이면 None."""
    pts = [(math.log(r["rel"]), math.log(r["b"])) for r in rs if r["b"] > 0]
    if len(pts) < 5:
        return None
    mx = sum(x for x, _ in pts) / len(pts)
    my = sum(y for _, y in pts) / len(pts)
    sxx = sum((x - mx) ** 2 for x, _ in pts)
    return sum((x - mx) * (y - my) for x, y in pts) / sxx if sxx > 0 else None


def msd(v: list[float]) -> dict:
    m = sum(v) / len(v)
    return {"mean": m, "sd": math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1)) if len(v) > 1 else 0.0,
            "max": max(v), "min": min(v), "n": len(v)}


def read(root: Path) -> dict:
    ctrl_f = [r["F"] for name in CTRL for r in rows(root / name / "progress.jsonl") if r["F"] is not None]
    ctrl = msd(ctrl_f)
    branches = {}
    for name in GAME:
        rs = rows(root / name / "progress.jsonl")
        win = window(rs)
        top = max(win, key=lambda r: r["F"]) if win else None
        tail = [r["F"] for r in rs[-10:] if r["F"] is not None]
        branches[name] = {
            "window_lines": len(win),
            "F_first": win[0]["F"] if win else None,
            "F_max": top["F"] if top else None,
            "F_max_rel": top["rel"] if top else None,
            "F_max_p": top["p"] if top else None,
            "slope_log_b": slope(win),
            "F_tail": sum(tail) / len(tail) if tail else None,
            "track": [{"rel": r["rel"], "p": round(r["p"], 4), "b": round(r["b"], 4), "F": round(r["F"], 4)} for r in win],
        }
    tops = [v["F_max"] for v in branches.values() if v["F_max"] is not None]
    n_coarse = sum(1 for f in tops if f >= F_COARSE and f > ctrl["max"])
    n_sweep = sum(1 for f in tops if f <= ctrl["max"])
    if n_coarse >= NEED:
        line = "조대화 — 지역 차가 생겼다가 먹힘"
    elif n_sweep >= NEED:
        line = "지역 차 없이 한쪽으로 쓸림"
    else:
        line = "못 가름 — 뭉침이 조금 늘다 만 꼴"
    return {"control_F": ctrl, "branches": branches, "n_coarse": n_coarse, "n_sweep": n_sweep, "line": line,
            "F_max": msd(tops)}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("root", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    res = read(a.root)
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    c = res["control_F"]
    print(f"대조 F: 평균 {c['mean']:.3f} ± {c['sd']:.3f} · 최대 {c['max']:.3f} · 최소 {c['min']:.3f} (줄 {c['n']})", file=sys.stderr)
    for name, v in res["branches"].items():
        if not v["window_lines"]:                      # 첫 줄부터 굳어 있는 갈래 — 낼 값이 없다
            print(f"{name}: 창 0줄(첫 줄부터 p가 0.1 아래나 0.9 위)", file=sys.stderr)
            continue
        sl = "—" if v["slope_log_b"] is None else f"{v['slope_log_b']:+.2f}"
        print(f"{name}: 창 {v['window_lines']}줄 · F 처음 {v['F_first']:.3f} · 최대 {v['F_max']:.3f}"
              f"(rel {v['F_max_rel']} · p {v['F_max_p']:.3f}) · 기울기 {sl} · 끝 10줄 F {v['F_tail']:+.3f}", file=sys.stderr)
    print(f"조대화 쪽 {res['n_coarse']}/8 · 쓸림 쪽 {res['n_sweep']}/8 → {res['line']}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
