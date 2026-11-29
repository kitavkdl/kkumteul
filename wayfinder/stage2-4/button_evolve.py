"""쾌락 버튼 둘째 계단(develop 3바퀴 P37): 버튼이 깔린 세계에서 길게 진화시킨 갈래를 만든다(엔진 안 고침).

    PYTHONPATH=. python wayfinder/stage2-4/button_evolve.py <체크포인트.npz> --out <갈래 폴더> --seed 8100 --button
    PYTHONPATH=. python wayfinder/stage2-4/button_evolve.py <체크포인트.npz> --out <갈래 폴더> --seed 8100          # 대조

버튼 자리는 한 변 cell의 체크무늬(넓이 50%)이고 move 스텝마다 무늬를 무작위로 밀어 옮긴다. --button이면 스텝마다 무늬 안에
있는 산 개체의 끼니 신호를 1로 둔다(에너지는 안 준다 — 장부 그대로). 대조는 같은 무늬를 계산만 하고 안 심는다.
log 스텝마다 그 끝 win 스텝 동안의 무늬 안 비율·속력·추력 출력·진짜 끼니 비율을 progress.jsonl에 한 줄씩 남긴다.
save 스텝마다, 그리고 끝에 체크포인트를 남긴다. 같은 --out으로 다시 부르면 마지막 체크포인트에서 이어 돈다
(무늬는 씨앗과 스텝만으로 정해져 이어 돌려도 같다).

판정은 끝 체크포인트에 `button_probe.py`·`miracle_probe.py`를 돌려서 한다(설계: `sessions/develop/kkumteul-communication.md`
3바퀴 "P37 둘째 계단").
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def pattern_offset(seed: int, epoch: int, cell: float):
    """epoch번째 무늬의 밀림(ox, oy). 씨앗과 epoch만으로 정해진다."""
    g = np.random.default_rng([int(seed), int(epoch)])
    return float(g.uniform(0, 2 * cell)), float(g.uniform(0, 2 * cell))


def checker_zone(x, y, ox: float, oy: float, cell: float):
    """체크무늬의 켜진 칸에 있는가. 세계 크기가 2 × cell의 배수면 둥근 세계에서 이음매가 없다."""
    ix = np.floor((np.asarray(x) + ox) / cell).astype(np.int64)
    iy = np.floor((np.asarray(y) + oy) / cell).astype(np.int64)
    return ((ix + iy) % 2) == 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--button", action="store_true", help="켜면 무늬 안 개체에 끼니 신호를 심는다(끄면 대조)")
    ap.add_argument("--steps", type=int, default=1_000_000)
    ap.add_argument("--cell", type=float, default=64.0)
    ap.add_argument("--move", type=int, default=5000)
    ap.add_argument("--save", type=int, default=250_000)
    ap.add_argument("--log", type=int, default=10_000)
    ap.add_argument("--win", type=int, default=1000)
    a = ap.parse_args(argv)

    from kkumteul import checkpoint as ckpt
    from kkumteul.config import ACT_THRUST

    cdir = a.out / "checkpoints"
    meta_p = a.out / "button.json"
    a.out.mkdir(parents=True, exist_ok=True)
    params = {"seed": a.seed, "button": bool(a.button), "steps": a.steps, "cell": a.cell, "move": a.move}
    last = ckpt.latest(cdir) if cdir.exists() else None
    if last is not None:
        meta = json.loads(meta_p.read_text())
        if {k: meta[k] for k in params} != params:
            print(f"이 폴더는 다른 설정으로 시작됐다: {meta}", file=sys.stderr)
            return 2
        world, _ = ckpt.load(last)
    else:
        saved = ckpt.read_config(a.ckpt)
        world, _ = ckpt.load(a.ckpt, saved.with_overrides([f"seed={a.seed}"]))
        meta = {**params, "parent": a.ckpt.name, "parent_step": int(world.step_no)}
        meta_p.write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    cfg, s = world.cfg, world.s
    if (cfg.world_w / (2 * a.cell)) % 1 or (cfg.world_h / (2 * a.cell)) % 1:
        print(f"세계 크기 {cfg.world_w}x{cfg.world_h}가 2 × cell({a.cell})의 배수가 아니다", file=sys.stderr)
        return 2
    t0 = int(meta["parent_step"])
    end = t0 + a.steps
    fields = ("speed", "thrust", "meal")
    acc = {side: {f: 0.0 for f in fields} for side in ("in", "out")}
    occ, nwin, gens, births = 0.0, 0, [], 0
    epoch, ox, oy = -1, 0.0, 0.0
    with open(a.out / "progress.jsonl", "a") as prog:
        while world.step_no < end:
            rel = world.step_no - t0
            if rel // a.move != epoch:
                epoch = rel // a.move
                ox, oy = pattern_offset(a.seed, epoch, a.cell)
            alive = s.alive
            if a.button:
                inz = np.zeros(alive.shape, dtype=bool)
                inz[alive] = checker_zone(s.x[alive], s.y[alive], ox, oy, a.cell)
                s.ate[inz] = 1.0                    # 다음 스텝의 감각·보상이 읽고 eat 커널이 지운다
            world.step()
            rel += 1
            if (rel - 1) % a.log >= a.log - a.win:  # 창: log 구간의 끝 win 스텝(무늬는 이 스텝에 심은 것과 같은 것으로 본다)
                alive = s.alive
                inz = np.zeros(alive.shape, dtype=bool)
                inz[alive] = checker_zone(s.x[alive], s.y[alive], ox, oy, a.cell)
                out_m = alive & ~inz
                n_alive, n_in = int(alive.sum()), int(inz.sum())
                if n_alive and n_in and n_in < n_alive:
                    occ += n_in / n_alive
                    nwin += 1
                    vals = {"speed": np.hypot(s.vx, s.vy), "thrust": s.act[:, ACT_THRUST], "meal": (s.ate > 0.0)}
                    for side, m in (("in", inz), ("out", out_m)):
                        for f in fields:
                            acc[side][f] += float(vals[f][m].mean())
            if rel % 1000 == 0:
                b, d = world.drain_events()
                births += len(b)
                if len(d):
                    gens.append(float(d["gen"].mean()))
            if rel % a.log == 0:
                world.check_sane()
                bal = world.energy_balance()
                den = bal["spawn"] + bal["inject"]
                row = {"step": int(world.step_no), "rel": rel, "pop": int(s.alive.sum()),
                       "occ": occ / nwin if nwin else None, "gen": float(np.mean(gens)) if gens else None,
                       "births": births, "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0}
                for side in ("in", "out"):
                    for f in fields:
                        row[f"{f}_{side}"] = acc[side][f] / nwin if nwin else None
                prog.write(json.dumps(row) + "\n")
                prog.flush()
                acc = {side: {f: 0.0 for f in fields} for side in ("in", "out")}
                occ, nwin, gens, births = 0.0, 0, [], 0
            if rel % a.save == 0 or world.step_no == end:
                ckpt.save(world, cdir, {"button": meta})
    (a.out / "done").write_text(f"{world.step_no}\n")
    print(f"끝: step {world.step_no}, 개체 {int(s.alive.sum())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
