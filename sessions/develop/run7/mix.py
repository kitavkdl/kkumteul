"""공격을 고르는 갈래가 "섞여 멈추는 중"인가 "퍼지는 중"인가 — 서술(판정 아님 · 토막 여섯). 새 실행 없이
개체별 공격성 진단(aggressor)의 npz(표 + 부모 번호)만 읽는다. 기준은 develop 기록 "차례 1ⓑ′ 덧 — 섞여 멈추는가" 절.

    PYTHONPATH=. python sessions/develop/run7/mix.py <주 npz> [<되풀이 npz>] --json <파일>

낱말
    고르는 개체   표에 든 칸(다 산 칸)을 통틀어 뇌가 고른 공격이 한 번이라도 있었던 개체(aggressor.kin과 같은 규칙).
    토막의 몫 f   그 토막에 다 산 칸이 하나라도 있는 개체 가운데 고르는 개체의 몫.
    자식          첫 다 산 칸이 그 토막에 들고 부모도 표에 있는 개체(aggressor.kin과 같은 짝).
    머리당 비 W   (고르는 부모의 자식 수 ÷ 그 토막의 고르는 개체 수) ÷ (안 고르는 부모의 자식 수 ÷ 안 고르는 개체 수).
    방향          토막 여섯의 f와 W의 스피어만 ρ — 음이면 "섞여 멈추는 쪽", 0 이상이면 "퍼지는 쪽"(서술 낱말).

한계: 토막 여섯 · 한 궤적 · "자식"은 한 칸을 다 산 자식만 · 같은 자리 효과(부모 곁에서 태어난다)를 못 가른다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
import aggressor as ag  # noqa: E402

W_MIX, W_SPREAD, W_VOID = "섞여 멈추는 쪽", "퍼지는 쪽", "셈 없음"


def _rank(v: np.ndarray) -> np.ndarray:
    order = np.argsort(v, kind="stable")
    r = np.empty(len(v))
    r[order] = np.arange(len(v), dtype=float)
    for x in np.unique(v):                                # 같은 값은 평균 순위
        m = v == x
        r[m] = r[m].mean()
    return r


def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if len(x) < 3 or np.ptp(x) == 0 or np.ptp(y) == 0:
        return None
    rx, ry = _rank(x), _rank(y)
    return float(np.corrcoef(rx, ry)[0, 1])


def mix(table: np.ndarray, parent: np.ndarray, per: int) -> dict:
    ja = 2 + ag.KINDS.index("A")
    ids, inv = np.unique(table[:, 1], return_inverse=True)
    if not len(ids):
        return {"n_seg": 0, "segments": [], "rho": None, "word": W_VOID}
    nb = np.bincount(inv, minlength=len(ids))
    chose = np.bincount(inv, weights=table[:, ja].astype(np.float64), minlength=len(ids)) / nb > 0
    first = np.full(len(ids), np.iinfo(np.int64).max, dtype=np.int64)
    np.minimum.at(first, inv, table[:, 0])
    par = np.full(len(ids), -1, dtype=np.int64)
    par[inv] = parent
    pos = np.minimum(np.searchsorted(ids, par), len(ids) - 1)
    child = np.flatnonzero((par >= 0) & (ids[pos] == par))
    mom = pos[child]
    n_seg = (int(table[:, 0].max()) + 1) // per
    segs = []
    for sg in range(n_seg):
        here = np.zeros(len(ids), bool)
        here[inv[table[:, 0] // per == sg]] = True
        n_att, n_non = int((here & chose).sum()), int((here & ~chose).sum())
        m = first[child] // per == sg
        k_att, k_non = int(chose[mom[m]].sum()), int((~chose[mom[m]]).sum())
        ok = min(n_att, n_non, k_non) > 0
        segs.append({"n_att": n_att, "n_non": n_non, "f": n_att / (n_att + n_non) if n_att + n_non else None,
                     "kids_att": k_att, "kids_non": k_non, "raw": k_att / k_non if k_non else None,
                     "w": (k_att / n_att) / (k_non / n_non) if ok else None})
    good = [s for s in segs if s["f"] is not None and s["w"] is not None]
    rho = spearman([s["f"] for s in good], [s["w"] for s in good])
    f = [s["f"] for s in segs if s["f"] is not None]
    return {"n_seg": n_seg, "ids": int(len(ids)), "chose": int(chose.sum()), "segments": segs, "rho": rho,
            "n_used": len(good), "f_first": f[0] if f else None, "f_last": f[-1] if f else None,
            "w_mean": float(np.mean([s["w"] for s in good])) if good else None,
            "w_above_1": int(sum(s["w"] > 1.0 for s in good)),
            "word": W_VOID if rho is None else W_MIX if rho < 0 else W_SPREAD}


def show(name: str, d: dict, out=None) -> None:
    out = out or sys.stdout
    print(f"== {name}: 표의 개체 {d.get('ids')} · 고르는 개체 {d.get('chose')} · 토막 {d['n_seg']}", file=out)
    for i, s in enumerate(d["segments"]):
        x = lambda v, nd=3: "—" if v is None else f"{v:.{nd}f}"  # noqa: E731
        print(f"   토막 {i + 1}: 고르는 {s['n_att']} · 안 고르는 {s['n_non']} · f {x(s['f'], 4)} · 자식 {s['kids_att']} / {s['kids_non']}"
              f" · 그냥 비 {x(s['raw'])} · 머리당 비 W {x(s['w'])}", file=out)
    rho = "—" if d["rho"] is None else f"{d['rho']:+.3f}"
    print(f"   f와 W의 스피어만 ρ {rho}(토막 {d.get('n_used', 0)}) · W 평균 {d.get('w_mean')} · W > 1인 토막 {d.get('w_above_1')}"
          f" · f 처음 → 끝 {d.get('f_first')} → {d.get('f_last')} · 서술 낱말: {d['word']}", file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("npz", type=Path, nargs="+")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if a.json and a.json.exists():
        raise SystemExit(f"이미 읽었다(한 번만 읽는다): {a.json}")
    res = {}
    for p, name in zip(a.npz, ("주 세계", "되풀이 세계", "셋째", "넷째")):
        with np.load(p) as z:
            if "parent" not in z.files:
                raise ValueError(f"부모 번호가 없는 npz: {p}")
            tab, par, per = z["table"], z["parent"], int(z["seg"]) // int(z["bin"])
        res[p.name] = mix(tab, par, per)
        show(f"{name}({p.name})", res[p.name])
    if a.json:
        a.json.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
