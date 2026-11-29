"""자연 끼니 앞뒤의 추력 변화(P37 "통째인가 가려서인가"의 좁히는 조건): 아무것도 안 심고 진짜로 먹은 개체만 본다.

    PYTHONPATH=. python wayfinder/stage2-4/meal_response.py <체크포인트.npz> [--reps 6] [--seed 9800] [--steps 3000] [--json 결과.json]

`miracle_probe.py`의 N 팔(끼니 신호 + 에너지를 심음)은 무작위 배정이지만 눈앞의 먹이가 사라지지 않는다. 여기서는 거꾸로
**진짜 끼니**를 그대로 쓴다: 앞 스텝에 안 먹은 깬 개체 가운데 이번 스텝에 먹은 개체(먹은 쪽)와 안 먹은 개체(안 먹은 쪽)의
추력 출력을 그 스텝(0 — 끼니 신호를 아직 못 읽은 출력)과 다음 스텝(1 — 끼니 신호를 읽은 첫 출력)에 읽는다.

    R = 먹은 쪽 1 − 안 먹은 쪽 1
    D = (먹은 쪽 1 − 먹은 쪽 0) − (안 먹은 쪽 1 − 안 먹은 쪽 0)      주 지표

무작위 배정이 아니다: 먹은 개체는 먹이 곁에 있던 개체이고, 먹으면 눈앞의 먹이가 사라진다. D는 "끼니 신호의 효과"가 아니라
"자연 끼니 앞뒤의 추력 변화"다. 갈래끼리의 차(B − C)로만 읽는다. 판정은 "평균의 크기 > 판 간 sd의 2배".
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

KEYS = ("eat0", "eat1", "ctl0", "ctl1", "R", "D")


def pick(alive, asleep, energy, ate, ate_prev, ids, ids_prev):
    """이번 스텝의 (먹은 쪽, 안 먹은 쪽). 둘 다 살아 있고 깨어 있고 에너지가 남았고, 앞 스텝에도 같은 개체였고 그때는 안 먹었다."""
    base = alive & (asleep <= 0.0) & (energy > 0.0) & (ids == ids_prev) & ~(ate_prev > 0.0)
    eat = base & (ate > 0.0)
    return eat, base & ~eat


class Tally:
    """먹은 쪽·안 먹은 쪽의 추력 합(스텝 0·1)과 개체 수. 다음 스텝에 죽었거나 자리가 다른 개체로 바뀐 것은 뺀다."""

    def __init__(self):
        self.sum = {k: 0.0 for k in ("eat0", "eat1", "ctl0", "ctl1")}
        self.n = {"eat": 0, "ctl": 0}

    def add(self, eat, ctl, thr0, ids0, alive1, ids1, thr1):
        same = alive1 & (ids1 == ids0)
        for name, m in (("eat", eat & same), ("ctl", ctl & same)):
            self.n[name] += int(m.sum())
            self.sum[name + "0"] += float(thr0[m].sum())
            self.sum[name + "1"] += float(thr1[m].sum())

    def result(self) -> dict:
        out = {"n_eat": self.n["eat"], "n_ctl": self.n["ctl"]}
        for name in ("eat", "ctl"):
            for t in ("0", "1"):
                out[name + t] = self.sum[name + t] / self.n[name] if self.n[name] else None
        ok = self.n["eat"] > 0 and self.n["ctl"] > 0
        out["R"] = out["eat1"] - out["ctl1"] if ok else None
        out["D"] = (out["eat1"] - out["eat0"]) - (out["ctl1"] - out["ctl0"]) if ok else None
        return out


def run_rep(path: Path, seed: int, steps: int = 3000, burn: int = 200) -> dict:
    """한 판: 체크포인트를 씨앗만 바꿔 읽고 burn 스텝 뒤 steps 스텝을 그대로 돌리며 센다(세계에 손대지 않는다)."""
    from kkumteul import checkpoint as ckpt
    from kkumteul.config import ACT_THRUST

    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    s = world.s
    world.run(burn)
    tally = Tally()
    ate_prev, ids_prev = s.ate.copy(), s.ids.copy()
    pend = None
    for _ in range(steps):
        world.step()
        thr = s.act[:, ACT_THRUST].copy()
        ids = s.ids.copy()
        if pend is not None:
            tally.add(pend[0], pend[1], pend[2], pend[3], s.alive, ids, thr)
        eat, ctl = pick(s.alive, s.asleep, s.energy, s.ate, ate_prev, ids, ids_prev)
        pend = (eat, ctl, thr, ids)
        ate_prev, ids_prev = s.ate.copy(), ids
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    out = tally.result()
    out.update({"seed": seed, "steps": steps, "pop_end": int(s.alive.sum()),
                "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0})
    return out


def _stat(xs) -> dict:
    x = np.array(xs, dtype=float)
    sd = float(x.std(ddof=1)) if len(x) > 1 else math.nan
    return {"mean": float(x.mean()), "sd": sd, "distinct": bool(len(x) > 1 and abs(x.mean()) > 2.0 * sd),
            "per_rep": x.tolist()}


def summarize(reps: list[dict]) -> dict:
    """판 사이 평균·sd와 "크기 > 2 × sd"."""
    return {k: _stat([r[k] for r in reps]) for k in KEYS}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=9800)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    reps = []
    for i in range(a.reps):
        rep = run_rep(a.ckpt, a.seed + i, steps=a.steps)
        if rep["D"] is None:
            print(f"판 {i}: 끼니가 한 번도 안 잡혀 건너뜀", file=sys.stderr, flush=True)
            continue
        reps.append(rep)
        print(f"판 {i}: 먹은 쪽 {rep['n_eat']} · 안 먹은 쪽 {rep['n_ctl']}, 끝 개체 {rep['pop_end']}, "
              f"장부 상대 잔차 {rep['ledger_rel']:.2e}", file=sys.stderr, flush=True)
    summ = summarize(reps)
    out = {"ckpt": str(a.ckpt.name), "seed": a.seed, "steps": a.steps, "reps": reps, "summary": summ, "primary": "D"}
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    for key in KEYS:
        row = summ[key]
        print(f"{key:5s} {row['mean']:+.4f} ±sd {row['sd']:.4f} {'구별' if row['distinct'] else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
