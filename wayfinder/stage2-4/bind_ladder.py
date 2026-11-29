"""묶임 세기 사다리(P20 둘째 계단의 곁 읽기 — 서술용, 판정 아님): 듣기 2번 연결의 부호·세기를 손으로 바꾼 개체는
둘째 계단 세계에서 터줏대감을 얼마나 따르고(M), 얼마나 덜 내고, 먹는 양은 어떻게 되나.

    PYTHONPATH=. python wayfinder/stage2-4/bind_ladder.py <체크포인트.npz> --reps 6 --seed 7700 --json <파일>

체크포인트를 씨앗만 바꿔 읽고 둘째 계단 놀이(`convention.py`의 elder, 낼 몫 cost)를 켠 채 burn 스텝 예열한 뒤, 산 보통
개체(터줏대감 아닌) 가운데 frac에 표시(tag 1)를 붙이고 그 개체들의 듣기 2번 입력 가중치(Win의 두 칸)에 g를 곱한다.
팔은 g마다 한 번씩 따로 돌린다(1 = 대조 · 0 = 안 들음 · 음수 = 거꾸로 묶인 연결을 뒤집음). 같은 씨앗의 팔끼리는 예열
끝까지 상태가 같아 같은 개체가 표시를 받는다. 곱한 가중치와 표시는 새끼에게 물려진다.

재는 것(무리 셋: tagged 표시 받은 처음 개체 · plain 손 안 댄 보통 처음 개체 · lineage 표시 계통 — 새끼 포함, 터줏대감 제외)
    M 곁의 터줏대감과 같은 부호를 낸 쌍의 비율 · paid 낸 몫 · intake 섭취(둘 다 개체 스텝당 에너지) · net = intake − paid
    thrust 추력 평균 · awake 깨어 신호를 낸 몫 · reach 그 가운데 곁에 터줏대감이 있던 몫 · pos 양을 낸 몫 · left 끝까지 산 몫
대비는 팔 g − 팔 1(같은 씨앗 짝), 판 간 평균 ± sd, |평균| > 2 sd면 "가름".

설계·읽는 기준·예측: `sessions/develop/kkumteul-communication.md` "묶임 세기 사다리".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import convention as cv  # noqa: E402
from signal_bind import hear2_cols  # noqa: E402
from kkumteul.config import ACT_THRUST  # noqa: E402

TAG = 1
A_THRUST = ACT_THRUST
GS = (1.0, 0.0, -1.0, -3.0, -10.0)
M_FLOOR = 0.55            # 둘째 계단 판정 가)의 평균 M 하한(그 절에 적힌 값 — 여기서는 견줄 눈금으로만 쓴다)
GROUPS = ("tagged", "plain", "lineage")


def pick(rng, s, frac: float):
    """산 보통 개체(터줏대감 아닌) 가운데 frac을 무작위로 고른 자리 번호(정렬)."""
    idx = np.flatnonzero(s.alive & ~cv.elder_mask(s.ids))
    m = int(round(frac * len(idx)))
    return np.sort(rng.permutation(idx)[:m])


def scale_hear2(s, rows, cols, g: float) -> None:
    """rows의 듣기 2번 입력 가중치(Win의 cols 두 칸)에 g를 곱한다. g가 1이면 한 비트도 안 건드린다."""
    if g == 1.0 or len(rows) == 0:
        return
    win = s.Win                                             # 상태 묶음의 칸은 바꿔 끼울 수 없다 — 배열 안에서 고친다
    for c in cols:
        win[rows, c, :] = (win[rows, c, :] * g).astype(win.dtype)


class Ladder:
    """`convention.play_elder`의 etally 자리에 끼워 무리별로 센다(add의 꼴이 ElderTally와 같다)."""

    def __init__(self, s, cost: float, elders=cv.elder_mask):
        self.s, self.cost, self.elders = s, float(cost), elders
        self.f_alive, self.f_ids = s.alive.copy(), s.ids.copy()
        self.p_eaten = s.eaten.astype(np.float64).copy()
        self.n0 = {k: int(m.sum()) for k, m in self._masks().items()}
        self.c = {k: dict.fromkeys(("astep", "same", "tot", "paid", "intake", "thrust", "awake", "reach", "pos"), 0.0)
                  for k in GROUPS}

    def _masks(self) -> dict:
        s = self.s
        plain = s.alive & ~np.asarray(self.elders(s.ids), dtype=bool)
        founder = s.alive & self.f_alive & (s.ids == self.f_ids)
        tagged = s.tag == TAG
        return {"tagged": founder & tagged & plain, "plain": founder & ~tagged & plain, "lineage": tagged & plain}

    def add(self, same, tot, free, eld, alive, fresh) -> None:
        s = self.s
        pay = self.cost * cv.pay_frac(same, tot, alive, free)
        founder = alive & self.f_alive & (s.ids == self.f_ids)
        d = np.where(founder, s.eaten - self.p_eaten, 0.0)   # 처음 개체가 이번 스텝에 먹은 양(자리가 바뀐 칸은 0)
        pos = s.sig[:, cv.CH] > 0.0
        for k, m in self._masks().items():
            c, mf = self.c[k], m & free
            c["astep"] += int(m.sum())
            c["same"] += int(same[mf].sum())
            c["tot"] += int(tot[mf].sum())
            c["paid"] += float(pay[m].sum())
            c["intake"] += float(d[m].sum())
            c["thrust"] += float(s.act[m, A_THRUST].sum())
            c["awake"] += int(mf.sum())
            c["reach"] += int((mf & (tot > 0)).sum())
            c["pos"] += int((mf & pos).sum())
        self.p_eaten = s.eaten.astype(np.float64).copy()

    def rows(self) -> dict:
        d = lambda a, b: a / b if b else None               # noqa: E731
        left = {k: int(m.sum()) for k, m in self._masks().items()}
        out = {}
        for k in GROUPS:
            c = self.c[k]
            r = {"agent_steps": int(c["astep"]), "M": d(c["same"], c["tot"]), "paid": d(c["paid"], c["astep"]),
                 "thrust": d(c["thrust"], c["astep"]), "awake": d(c["awake"], c["astep"]),
                 "reach": d(c["reach"], c["awake"]), "pos": d(c["pos"], c["awake"]), "n0": self.n0[k]}
            if k != "lineage":                               # 섭취·남은 몫은 처음 개체에만(새끼는 나이 구성이 팔마다 다르다)
                r["intake"] = d(c["intake"], c["astep"])
                r["net"] = None if r["intake"] is None else r["intake"] - r["paid"]
                r["left"] = d(left[k], self.n0[k])
            else:
                r["n1"] = left[k]
            out[k] = r
        return out


def run_rep(path: Path, seed: int, g: float, steps: int = 3000, burn: int = 200, frac: float = 0.05,
            cost: float = 0.0012) -> dict:
    from kkumteul import checkpoint as ckpt

    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    if cfg.norm_enabled or cfg.teach_enabled:
        raise ValueError("규범·가르침이 켜진 세계는 표시(tag)가 장치에 닿는다 — 이 도구로 재지 않는다")
    if int(np.abs(s.tag[s.alive]).max(initial=0)) != 0:
        raise ValueError("체크포인트에 이미 표시가 붙어 있다")
    regions = cv.Regions(seed, cfg.world_w, cfg.world_h)
    for t in range(1, burn + 1):
        world.step()
        cv.play_elder(world, "elder", cost, regions, t)
    rows = pick(np.random.default_rng([seed, 4242]), s, frac)
    s.tag[rows] = TAG
    scale_hear2(s, rows, hear2_cols(cfg), g)
    lad = Ladder(s, cost)
    for t in range(burn + 1, burn + steps + 1):
        world.step()
        cv.play_elder(world, "elder", cost, regions, t, None, lad)
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    return {"seed": seed, "g": g, "pop": int(s.alive.sum()), "picked": int(len(rows)),
            "picked_ids_sum": int(lad.f_ids[rows].sum()), "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0,
            **lad.rows()}


def _key(g: float) -> str:
    return f"{g:g}"


def _msd(v, split: bool = False) -> dict:
    v = np.asarray([x for x in v if x is not None], dtype=float)
    if len(v) == 0:
        return {"n": 0}
    mean, sd = float(v.mean()), float(v.std(ddof=1)) if len(v) > 1 else 0.0
    out = {"mean": mean, "sd": sd, "n": int(len(v))}
    if split:
        out.update({"split": bool(len(v) > 1 and abs(mean) > 2.0 * sd), "limit": 2.0 * sd, "pos": int((v > 0).sum())})
    return out


def contrast(reps: list[dict]) -> dict:
    """팔마다: 표시 받은 처음 개체의 값(평균 ± sd), 같은 씨앗의 g = 1 팔과의 차(d_*), 사다리의 바로 앞 칸과의 낸 몫 차(step_paid).
    사다리는 g가 큰 쪽에서 작은 쪽으로(1 → 0 → −1 → …)."""
    by = {(r["seed"], _key(r["g"])): r for r in reps}
    gs = sorted({r["g"] for r in reps}, reverse=True)
    seeds = sorted({r["seed"] for r in reps})
    val = lambda sd_, g_, k, grp="tagged": by.get((sd_, _key(g_)), {}).get(grp, {}).get(k)     # noqa: E731

    def diff(g, ref, k, rel=False):
        out = []
        for sd_ in seeds:
            a, b = val(sd_, g, k), val(sd_, ref, k)
            if a is None or b is None:
                continue
            out.append((a / b - 1.0) if rel else (a - b))
        return out

    res = {}
    for i, g in enumerate(gs):
        r = {k: _msd([val(sd_, g, k) for sd_ in seeds]) for k in ("M", "paid", "intake", "net", "thrust", "left")}
        r["M_lineage"] = _msd([val(sd_, g, "M", "lineage") for sd_ in seeds])
        r["M_plain"] = _msd([val(sd_, g, "M", "plain") for sd_ in seeds])
        r["intake_plain"] = _msd([val(sd_, g, "intake", "plain") for sd_ in seeds])
        if 1.0 in gs and g != 1.0:
            r["dM"] = _msd(diff(g, 1.0, "M"), True)
            r["d_paid"] = _msd(diff(g, 1.0, "paid"), True)
            r["d_intake"] = _msd(diff(g, 1.0, "intake"), True)
            r["d_net"] = _msd(diff(g, 1.0, "net"), True)
            r["d_thrust"] = _msd(diff(g, 1.0, "thrust"), True)
            r["d_left"] = _msd(diff(g, 1.0, "left"), True)
            r["paid_rel"] = _msd(diff(g, 1.0, "paid", rel=True), True)
            r["intake_rel"] = _msd(diff(g, 1.0, "intake", rel=True), True)
        if i > 0:
            r["step_paid"] = _msd(diff(g, gs[i - 1], "paid"), True)
        res[_key(g)] = r
    return res


def read(c: dict, gs) -> dict:
    """적어 둔 읽는 기준대로의 낱말(판정 아님)."""
    order = [_key(g) for g in sorted(gs, reverse=True)]
    rungs = [k for k in order if k != "1"]
    m = lambda k: c[k]["M"].get("mean")                      # noqa: E731
    over = [k for k in rungs if m(k) is not None and m(k) >= M_FLOOR]
    flip = m("-1") if "-1" in c else None
    one_way = not any(c[k].get("step_paid", {}).get("split") and c[k]["step_paid"]["mean"] > 0 for k in rungs)
    valleys = [k for k in rungs if c[k]["d_net"].get("split") and c[k]["d_net"]["mean"] < 0]
    cannot = [k for k in rungs if not c[k]["d_intake"].get("split")
              and abs(c[k]["d_paid"]["mean"]) < c[k]["d_intake"]["limit"]]
    return {"flip_reaches_floor": None if flip is None else bool(flip >= M_FLOOR),
            "first_over_floor": over[0] if over else None, "paid_one_way": bool(one_way), "valleys": valleys,
            "cannot_tell_net": cannot}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7700)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--burn", type=int, default=200)
    ap.add_argument("--frac", type=float, default=0.05)
    ap.add_argument("--cost", type=float, default=0.0012)
    ap.add_argument("--gs", default=",".join(_key(g) for g in GS))
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    gs = [float(x) for x in a.gs.split(",") if x]
    reps, out = [], {}
    for r in range(a.reps):
        for g in gs:
            rep = run_rep(a.ckpt, a.seed + r, g, a.steps, a.burn, a.frac, a.cost)
            reps.append(rep)
            t = rep["tagged"]
            print(f"판 {r} g {g:g}: 처음 개체 {t['n0']} M {t['M']:.4f} 낸 몫 {t['paid']:.6f} 섭취 {t['intake']:.6f} "
                  f"추력 {t['thrust']:.3f} 남은 몫 {t['left']:.3f}", file=sys.stderr, flush=True)
            out = {"ckpt": a.ckpt.name, "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()},
                   "reps": reps}
            if len(reps) >= 2 * len(gs):
                out["summary"] = contrast(reps)
                if r == a.reps - 1 and g == gs[-1] and all(k in out["summary"] for k in map(_key, gs)) and 1.0 in gs:
                    out["read"] = read(out["summary"], gs)
            if a.json:
                a.json.parent.mkdir(parents=True, exist_ok=True)
                a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for k, v in out.get("summary", {}).items():
        line = f"g {k}: M {v['M']['mean']:.4f} ± {v['M']['sd']:.4f} · 낸 몫 {v['paid']['mean']:.6f} · 섭취 {v['intake']['mean']:.6f}"
        if "dM" in v:
            w = lambda q: "가름" if q["split"] else "못 가름"      # noqa: E731
            line += (f" · g 1 대비 M {v['dM']['mean']:+.4f}({w(v['dM'])}) 낸 몫 {v['paid_rel']['mean']:+.1%}({w(v['d_paid'])}) "
                     f"섭취 {v['intake_rel']['mean']:+.1%} ± {v['intake_rel']['sd']:.1%}({w(v['d_intake'])}) "
                     f"순 {v['d_net']['mean']:+.6f}({w(v['d_net'])})")
        print(line)
    if "read" in out:
        print(json.dumps(out["read"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
