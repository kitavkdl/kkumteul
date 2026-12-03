"""유전적 부동을 재는 읽기 도구 — 중립 표지 유전자(neutral_n)의 지역별 평균 · 분산, 지역 사이 갈림(F_ST 꼴), 유효 개체 수 어림.

체크포인트(.npz와 옆의 .json)만 읽는다. 세계를 돌리지 않고, 세계의 동작에도 아무것도 더하지 않는다(보정 장치 없음 — 부동이 생기는지 재기만 한다).

    python scripts/driftwatch.py <체크포인트.npz> [<체크포인트.npz> ...] [--json 결과.json]

읽는 법(체크포인트마다 한 줄, 시점이 둘 이상이면 이웃한 쌍마다 한 줄 더):
  지역별 n · 표지 평균 · 표지 분산    지역 = 덤불 지역(bush_regions > 0이면 가장 가까운 지역 중심, bush.region_of) · 꺼져 있으면 지역 하나(전체)
  F_ST                                표지마다 (지역 평균의 분산 ÷ 전체 분산)을 구해 평균. 지역 평균은 개체 수 가중. 0이면 지역 사이가 안 갈렸고,
                                      1이면 지역마다 다른 값으로 굳었다. 개체 수가 적으면 표본 때문에 0보다 커 보인다(지역당 n이 작을수록 어림 1/n)
  유효 개체 수 N_e                    두 시점의 전체 분산 비 R(나중 ÷ 처음)로 어림한다: 한 세대에 분산이 (1 − 1/(2 N_e))배가 된다고 보고
                                      N_e = −g / (2 ln R). g = 두 시점 사이 스텝 ÷ 세대 길이, 세대 길이는 두 시점의 나이 중앙값의 평균으로 어림(거친 값).
                                      R ≥ 1이면(분산이 안 줄었다 — 변이가 부동을 이기거나 시점이 너무 가깝다) 어림하지 않는다.
                                      표지 변이(neutral_sigma)가 분산을 조금 더하므로 N_e는 아래쪽에 치우치지 않는 대신 위쪽으로 조금 크게 나온다
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def load(path: Path) -> dict:
    """체크포인트 하나에서 산 개체의 (표지 · 자리 · 나이)와 설정을 읽는다."""
    from kkumteul.config import Config
    from kkumteul.checkpoint import _min_size
    meta = json.loads(path.with_suffix(".json").read_text())
    cfg = Config.from_dict(_min_size(meta["config"]))
    with np.load(path) as z:
        if "neu" not in z.files or z["neu"].shape[1] <= 1 and cfg.neutral_n == 0:
            raise ValueError(f"{path.name}: 중립 표지(neutral_n)가 없는 체크포인트다")
        alive = z["alive"]
        out = {"path": str(path.name), "step": int(meta.get("step", 0)), "cfg": cfg, "x": z["x"][alive], "y": z["y"][alive],
               "age": z["age"][alive], "neu": z["neu"][alive].astype(np.float64)}
        if "counters" in z.files:
            out["step"] = int(z["counters"][12])        # C_STEP
    return out


def regions(d: dict) -> np.ndarray:
    """개체마다 지역 번호. 지역이 꺼져 있으면 모두 0."""
    cfg = d["cfg"]
    if cfg.bush_regions <= 0:
        return np.zeros(len(d["x"]), dtype=np.int64)
    from kkumteul.bush import region_of
    return region_of(cfg, d["x"], d["y"])


def one(d: dict) -> dict:
    """한 시점의 요약: 전체 · 지역별 표지 평균 · 분산, F_ST."""
    X = d["neu"]
    reg = regions(d)
    n = len(X)
    tot_var = X.var(axis=0)                      # 표지마다 전체 분산
    rows = []
    means, sizes = [], []
    for r in np.unique(reg):
        m = reg == r
        rows.append({"region": int(r), "n": int(m.sum()), "mean": float(X[m].mean()),
                     "var": float(X[m].var(axis=0).mean()) if m.sum() > 1 else None})
        means.append(X[m].mean(axis=0))
        sizes.append(int(m.sum()))
    fst = None
    if len(rows) > 1 and n > 1 and (tot_var > 0).all():
        M = np.array(means)                      # (지역, 표지)
        w = np.array(sizes, dtype=np.float64) / n
        gm = (M * w[:, None]).sum(axis=0)
        between = (w[:, None] * (M - gm) ** 2).sum(axis=0)
        fst = float((between / tot_var).mean())
    return {"file": d["path"], "step": d["step"], "n": n, "markers": int(X.shape[1]), "mean": float(X.mean()),
            "var": float(tot_var.mean()), "age_median": float(np.median(d["age"])), "regions": rows, "fst": fst}


def pair(a: dict, b: dict) -> dict:
    """두 시점(a가 먼저)의 분산 비로 유효 개체 수를 어림한다."""
    dt = b["step"] - a["step"]
    gen = 0.5 * (a["age_median"] + b["age_median"])
    out = {"from": a["step"], "to": b["step"], "dt": dt, "gen_len": gen, "var_ratio": None, "generations": None, "ne": None}
    if dt <= 0 or gen <= 0 or a["var"] <= 0:
        return out
    R = b["var"] / a["var"]
    g = dt / gen
    out.update({"var_ratio": R, "generations": g})
    if R < 1.0:
        out["ne"] = float(-g / (2.0 * np.log(R)))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ckpts", nargs="+", type=Path)
    ap.add_argument("--json", type=Path, default=None, help="결과를 json으로도 쓴다")
    args = ap.parse_args(argv)
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    snaps = sorted((one(load(p)) for p in args.ckpts), key=lambda r: r["step"])
    res = {"snapshots": snaps, "pairs": []}
    for r in snaps:
        regs = " · ".join(f"지역{g['region']}: n {g['n']} 평균 {g['mean']:+.3f} 분산 {g['var'] if g['var'] is None else round(g['var'], 3)}"
                          for g in r["regions"])
        fst = "—" if r["fst"] is None else f"{r['fst']:.4f}"
        print(f"스텝 {r['step']}: n {r['n']} 표지 {r['markers']}칸 평균 {r['mean']:+.3f} 분산 {r['var']:.3f} F_ST {fst} 나이중앙 {r['age_median']:.0f} | {regs}")
    for a, b in zip(snaps, snaps[1:]):
        p = pair(a, b)
        res["pairs"].append(p)
        ne = "어림 못 함(분산이 안 줄었다)" if p["ne"] is None else f"{p['ne']:.0f}"
        vr = "—" if p["var_ratio"] is None else f"{p['var_ratio']:.4f}"
        print(f"스텝 {p['from']} → {p['to']}: 분산 비 {vr} · 세대 약 {0 if p['generations'] is None else p['generations']:.1f} · N_e {ne}")
    if args.json:
        args.json.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
