"""쾌락 버튼 시제품(develop 3바퀴 P37, 최종 목표 ②의 첫 계단): 진화 없이 지금 무리가 "에너지 없는 보상 자리"에 끌리는지만 잰다.

    PYTHONPATH=. python wayfinder/stage2-4/button_probe.py <체크포인트.npz> [--reps 6] [--seed 7100] [--json 결과.json]

세계에 원(버튼 자리)을 몇 개 정하고, 스텝마다 원 안에 있는 산 개체의 끼니 신호를 1로 둔다. 에너지는 주지 않는다(장부 그대로).
끼니 신호는 자연 끼니와 같은 길로 들어간다: 뇌 입력(내부 입력 5), 보상 식(mind_update), 이웃이 보는 "먹는 모습".
같은 씨앗·같은 원으로 아무것도 심지 않는 짝(가짜 버튼)을 돌려 짝으로 견준다.

    S   가짜 버튼(원만 정하고 안 심음)
    Z   버튼(원 안 개체의 끼니 신호 = 1)
    Se  가짜 버튼 + 학습률을 모두 eta로 억지로 켬     — 탐색 팔(판정에 안 씀)
    Ze  버튼 + 학습률을 모두 eta로 억지로 켬          — 탐색 팔

판정(실측 전에 적음, `sessions/develop/kkumteul-communication.md` 3바퀴 "P37"): 주 지표는 하나,
    끌림 d = ln(Z의 원 안 비율 / S의 원 안 비율), STEADY 창(301 ~ 끝) 평균
판 평균의 크기가 판 간 sd의 2배를 넘으면 양은 "끌린다", 음은 "피한다", 아니면 "가를 수 없음".

--zone checker: 원 대신 버튼 세계(`button_evolve.py`)와 같은 체크무늬(한 변 --cell, 넓이 50%)를 자리로 쓴다. 무늬의 밀림은
씨앗만으로 정해지고(`pattern_offset(seed, 0, cell)`) 탐침 동안 안 옮긴다. 나머지(팔 · 창 · 주 지표)는 같다.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

ARMS = ("S", "Z", "Se", "Ze")
EARLY_END = 300                      # 창: early = 1~300, steady = 301~끝
WINDOWS = ("early", "steady")
# 원 안/밖에서 스텝마다 평균 내는 값
FIELDS = ("speed", "thrust", "meal", "dopa", "energy")


def _wrap(d, size):
    return d - size * np.round(d / size)


def pick_zones(rng, k: int, r: float, sep: float, w: float, h: float, tries: int = 20000):
    """원 중심 k개를 무작위로 고른다. 서로(둥근 세계 거리로) sep보다 멀다. 못 채우면 ValueError."""
    cx, cy = [], []
    for _ in range(tries):
        if len(cx) == k:
            break
        x, y = float(rng.uniform(0, w)), float(rng.uniform(0, h))
        if all(math.hypot(_wrap(x - a, w), _wrap(y - b, h)) > sep for a, b in zip(cx, cy)):
            cx.append(x)
            cy.append(y)
    if len(cx) < k:
        raise ValueError(f"원 {k}개를 간격 {sep}으로 못 놓았다(세계 {w}x{h})")
    return np.array(cx), np.array(cy)


def in_zones(x, y, cx, cy, r: float, w: float, h: float):
    """각 점이 어느 원 안에라도 있는가(둥근 세계 거리)."""
    dx = _wrap(np.asarray(x)[:, None] - cx[None, :], w)
    dy = _wrap(np.asarray(y)[:, None] - cy[None, :], h)
    return ((dx * dx + dy * dy) <= r * r).any(axis=1)


def make_zone(kind: str, seed: int, w: float, h: float, k: int, r: float, sep: float, cell: float):
    """자리 고르기 → (점들이 자리 안인가를 내는 함수, 자리 설명). circles는 씨앗으로 고른 원들(옛 꼴 그대로), checker는 체크무늬."""
    if kind == "circles":
        cx, cy = pick_zones(np.random.default_rng(seed), k, r, sep, w, h)
        return (lambda x, y: in_zones(x, y, cx, cy, r, w, h)), {"k": k, "r": r, "area_frac": k * math.pi * r * r / (w * h)}
    if kind == "checker":
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from button_evolve import checker_zone, pattern_offset
        if (w / (2 * cell)) % 1 or (h / (2 * cell)) % 1:
            raise ValueError(f"세계 크기 {w}x{h}가 2 × cell({cell})의 배수가 아니다")
        ox, oy = pattern_offset(seed, 0, cell)
        return (lambda x, y: checker_zone(x, y, ox, oy, cell)), {"kind": "checker", "cell": cell, "area_frac": 0.5}
    raise ValueError(f"zone은 circles 아니면 checker: {kind}")


class Visits:
    """원 안에 들어와서 나갈 때까지의 길이. 시작 때 이미 안에 있던 개체와 끝까지 안 나간 개체는 뺀다(잘린 방문)."""

    def __init__(self, n: int):
        self.entry = np.full(n, -1, dtype=np.int64)     # 들어온 스텝(-1 = 안에 없음 또는 시작 때부터 안)
        self.inside = np.zeros(n, dtype=bool)
        self.ids = np.zeros(n, dtype=np.int64)
        self.lengths: list[int] = []
        self.deaths_in = 0

    def start(self, inz, alive, ids):
        self.inside = inz & alive
        self.ids = ids.copy()

    def update(self, t: int, inz, alive, ids):
        same = alive & (ids == self.ids)
        left = self.inside & same & ~inz
        for e in self.entry[left]:
            if e >= 0:
                self.lengths.append(t - int(e))
        self.deaths_in += int((self.inside & ~same).sum())
        entered = inz & alive & ~(self.inside & same)
        self.entry[left | ~alive | ~same] = -1
        self.entry[entered] = t
        self.inside = inz & alive
        self.ids = ids.copy()


def run_arm(path: Path, seed: int, arm: str, steps: int = 3000, burn: int = 200, k: int = 16, r: float = 20.0,
            sep: float = 60.0, eta: float = 0.001, zone: str = "circles", cell: float = 64.0) -> dict:
    """한 팔: 체크포인트를 씨앗만 바꿔 읽고 burn 스텝 뒤 원을 정해 steps 스텝을 본다. 원 자리는 씨앗만으로 정해져 팔끼리 같다."""
    from kkumteul import checkpoint as ckpt
    from kkumteul.config import ACT_THRUST

    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    w, h = float(cfg.world_w), float(cfg.world_h)
    zone_of, zone_info = make_zone(zone, seed, w, h, k, r, sep, cell)
    world.run(burn)
    plant = arm in ("Z", "Ze")
    if arm in ("Se", "Ze"):
        s.eta[s.alive] = eta                     # 새끼는 부모 값을 물려받는다(곱셈 변이)
    acc = {win: {side: {f: 0.0 for f in FIELDS} for side in ("in", "out")} for win in WINDOWS}
    occ = {win: 0.0 for win in WINDOWS}
    nstep = {win: 0 for win in WINDOWS}
    nside = {win: {"in": 0, "out": 0} for win in WINDOWS}
    occ_steps = 0
    alive = s.alive.copy()
    inz = np.zeros(alive.shape, dtype=bool)
    inz[alive] = zone_of(s.x[alive], s.y[alive])
    vis = Visits(alive.shape[0])
    vis.start(inz, alive, s.ids)
    for t in range(1, steps + 1):
        if plant:
            s.ate[inz & alive] = 1.0             # 다음 스텝의 감각·보상이 읽고 eat 커널이 지운다
        world.step()
        alive = s.alive.copy()
        inz = np.zeros(alive.shape, dtype=bool)
        inz[alive] = zone_of(s.x[alive], s.y[alive])
        vis.update(t, inz, alive, s.ids)
        win = "early" if t <= EARLY_END else "steady"
        n_alive = int(alive.sum())
        if n_alive == 0:
            break
        n_in = int(inz.sum())
        occ[win] += n_in / n_alive
        nstep[win] += 1
        occ_steps += n_in
        vals = {"speed": np.hypot(s.vx, s.vy), "thrust": s.act[:, ACT_THRUST], "meal": (s.ate > 0.0),
                "dopa": s.horm[:, 2], "energy": s.energy}      # meal: 스텝 뒤의 ate는 진짜 끼니만(심은 값은 지워짐)
        for side, m in (("in", inz), ("out", alive & ~inz)):
            c = int(m.sum())
            if c == 0:
                continue
            nside[win][side] += 1
            for f in FIELDS:
                acc[win][side][f] += float(vals[f][m].mean())
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    out = {"seed": seed, "arm": arm, "steps": steps, "pop_end": int(s.alive.sum()),
           "occ": {win: (occ[win] / nstep[win] if nstep[win] else None) for win in WINDOWS},
           "mean": {win: {side: {f: (acc[win][side][f] / nside[win][side] if nside[win][side] else None)
                                 for f in FIELDS} for side in ("in", "out")} for win in WINDOWS},
           "visits": len(vis.lengths), "visit_mean": float(np.mean(vis.lengths)) if vis.lengths else None,
           "visit_median": float(np.median(vis.lengths)) if vis.lengths else None,
           "deaths_in_per_kstep": 1000.0 * vis.deaths_in / occ_steps if occ_steps else None,
           "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0,
           "zones": zone_info}
    return out


def _stat(xs) -> dict:
    x = np.array(xs, dtype=float)
    sd = float(x.std(ddof=1)) if len(x) > 1 else math.nan
    return {"mean": float(x.mean()), "sd": sd, "distinct": bool(len(x) > 1 and abs(x.mean()) > 2.0 * sd),
            "per_rep": x.tolist()}


def contrasts(rep: dict, a: str, b: str) -> dict:
    """한 판에서 팔 a 대 팔 b(같은 씨앗·같은 원). 비율은 로그로, 나머지는 차로."""
    A, B = rep[a], rep[b]
    out = {f"lnocc_{win}": math.log(A["occ"][win] / B["occ"][win]) for win in WINDOWS}
    out["ln_visit_mean"] = math.log(A["visit_mean"] / B["visit_mean"])
    out["ln_pop_end"] = math.log(A["pop_end"] / B["pop_end"])
    out["deaths_in_per_kstep"] = A["deaths_in_per_kstep"] - B["deaths_in_per_kstep"]
    for win in WINDOWS:
        for f in FIELDS:
            out[f"{f}_in_{win}"] = A["mean"][win]["in"][f] - B["mean"][win]["in"][f]
    return out


def summarize(reps: list[dict]) -> dict:
    """reps: 판마다 {팔: run_arm 결과}. 판 사이 평균·sd와 "크기 > 2 × sd" 판정."""
    pairs = {"ZvS": ("Z", "S")}
    if all("Ze" in r and "Se" in r for r in reps):
        pairs.update({"ZevSe": ("Ze", "Se"), "SevS": ("Se", "S")})
    out = {}
    per = {name: [contrasts(r, a, b) for r in reps] for name, (a, b) in pairs.items()}
    for name, cs in per.items():
        out[name] = {key: _stat([c[key] for c in cs]) for key in cs[0]}
    if "ZevSe" in per:                                  # 배움 몫 = (Ze − Se) − (Z − S)
        out["learn_share"] = {key: _stat([e[key] - z[key] for e, z in zip(per["ZevSe"], per["ZvS"])])
                              for key in per["ZvS"][0]}
    d = out["ZvS"]["lnocc_steady"]
    out["verdict"] = ("끌린다" if d["mean"] > 0 else "피한다") if d["distinct"] else "가를 수 없음"
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7100)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--arms", default=",".join(ARMS))
    ap.add_argument("--eta", type=float, default=0.001, help="탐색 팔에서 억지로 켜는 학습률")
    ap.add_argument("--zone", choices=("circles", "checker"), default="circles", help="자리의 꼴: 원 16개(기본) · 버튼 세계와 같은 체크무늬")
    ap.add_argument("--cell", type=float, default=64.0, help="체크무늬 한 변(--zone checker)")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    arms = [x for x in a.arms.split(",") if x]
    if not {"S", "Z"} <= set(arms) or not set(arms) <= set(ARMS):
        ap.error(f"--arms에는 S와 Z가 있어야 하고 {ARMS} 가운데서 고른다")
    reps = []
    for i in range(a.reps):
        rep = {}
        for arm in arms:
            rep[arm] = run_arm(a.ckpt, a.seed + i, arm, steps=a.steps, eta=a.eta, zone=a.zone, cell=a.cell)
            o = rep[arm]
            print(f"판 {i} 팔 {arm}: 원 안 비율 early {o['occ']['early']:.4f} steady {o['occ']['steady']:.4f}, "
                  f"방문 {o['visits']} 평균 {o['visit_mean']:.1f}, 끝 개체 {o['pop_end']}, 장부 잔차 {o['ledger_rel']:.1e}",
                  file=sys.stderr, flush=True)
        reps.append(rep)
    summ = summarize(reps)
    out = {"ckpt": str(a.ckpt.name), "reps": reps, "summary": summ, "primary": "ZvS.lnocc_steady", "eta": a.eta, "zone": a.zone,
           "seed": a.seed, "steps": a.steps}
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    for name in ("ZvS", "ZevSe", "SevS", "learn_share"):
        if name not in summ:
            continue
        print(f"== {name}")
        for key, row in summ[name].items():
            print(f"  {key:22s} {row['mean']:+.4f} ±sd {row['sd']:.4f} {'구별' if row['distinct'] else ''}")
    print(f"판정(주 지표 ZvS lnocc_steady): {summ['verdict']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
