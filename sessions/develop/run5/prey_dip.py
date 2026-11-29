"""P19 첫 관문 뒤 확인 — 사냥감 수가 n_prey 아래로 내려가는 구간의 까닭(수명인가 사냥인가).

관문(`sync_gate.py run_rep`)과 같은 길로 바탕 팔을 굴리며 스텝마다 사냥감 칸을 적는다.
기준 · 예측은 develop 기록 "사냥감 수가 3이 되는 두 판의 까닭" 절(돌리기 전에 적음).
쓰는 법(관문 코드 사본에서): PYTHONPATH=.:wayfinder/stage2-4 python prey_dip.py <시작 상태…> --rep0 0 --json out.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np


def run(path: Path, rep: int, seed: int = 9500, burn: int = 200, steps: int = 4000) -> dict:
    import sync_gate as sg
    from kkumteul import animals as an
    from kkumteul import checkpoint as ckpt
    from kkumteul import kernels as k

    world, _ = ckpt.load(path, ckpt.read_config(path).with_overrides(["sync_prey_enabled=true", "sync_shape=lin"]))
    s, cfg = world.s, world.cfg
    start = int(world.step_no)
    s.tag[:] = sg.split_half(np.random.default_rng(seed + rep), s.alive)
    hand = sg.Hand(world, "base", seed + rep)
    meat_e = cfg.prey_meat * cfg.food_energy
    per_step = cfg.food_inflow * cfg.prey_inflow_frac

    def snap():
        prey = s.an_alive & (s.an_kind == an.ANIMAL_PREY)
        return prey.copy(), s.an_born.copy(), s.an_hp.copy(), int(s.counters[k.C_PREY_KILLED]), float(s.budget[2])

    p_prey, p_born, p_hp, p_kill, p_bud = snap()
    born0 = sorted(int(b) for b in p_born[p_prey])
    events, counts = [], []
    for i in range(burn + steps):
        hand.write()
        world.step()
        t = int(world.step_no)
        prey, born, hp, kill, bud = snap()
        for j in np.flatnonzero(p_prey):
            if not prey[j] or born[j] != p_born[j]:                     # 죽었다(같은 스텝에 같은 칸에 다시 났어도)
                events.append({"t": t, "i": i, "kind": "death", "slot": int(j), "age": t - 1 - int(p_born[j]),
                               "hp_before": float(p_hp[j]), "killed_counter_up": kill - p_kill,
                               "budget_before": p_bud, "counted": i >= burn})
        for j in np.flatnonzero(prey):
            if not p_prey[j] or born[j] != p_born[j]:
                events.append({"t": t, "i": i, "kind": "spawn", "slot": int(j), "budget_after": bud, "counted": i >= burn})
        counts.append(int(prey.sum()))
        p_prey, p_born, p_hp, p_kill, p_bud = prey, born, hp, kill, bud
    c = np.asarray(counts)
    dips, i = [], 0
    while i < len(c):
        if c[i] < cfg.n_prey:
            j = i
            while j < len(c) and c[j] < cfg.n_prey:
                j += 1
            dips.append({"i0": i, "i1": j, "len": j - i, "min": int(c[i:j].min()), "counted": j > burn,
                         "open_at_end": j == len(c)})
            i = j
        else:
            i += 1
    return {"rep": rep, "ckpt": Path(path).name, "start_step": start, "n_prey": int(cfg.n_prey),
            "prey_life": int(cfg.prey_life), "meat_e": meat_e, "prey_inflow_per_step_nominal": per_step,
            "refill_steps_nominal": meat_e / per_step if per_step else None, "born_at_start": born0,
            "min_counted": int(c[burn:].min()), "mean_counted": float(c[burn:].mean()),
            "events": events, "dips": dips}


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("ckpts", nargs="+", type=Path)
    p.add_argument("--rep0", type=int, default=0)
    p.add_argument("--json", type=Path, required=True)
    a = p.parse_args(argv)
    out = []
    for q, path in enumerate(a.ckpts):
        r = run(path, a.rep0 + q)
        out.append(r)
        print(f"판 {r['rep']}: 센 창 최소 {r['min_counted']} · 평균 {r['mean_counted']:.4f} · 사건 {len(r['events'])} · 구간 {len(r['dips'])}",
              file=sys.stderr, flush=True)
    a.json.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
