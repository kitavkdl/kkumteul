"""침입 판: 손 집행자 배선(norm_hand.plant_enforcer)을 진화하는 세계(변이 켬)의 일부 개체에 심고, 그 계통이
지켜지는지를 창마다 태그별로 읽는다. 겨루기 마당(변이 끔 · 새 세계)이 아니라 체크포인트의 세계를 그대로 잇는다.

    태그 1 = 손 집행자(표시 시야 앞 두 칸 → 새 숨은 칸 → 공격 · 회전). 공격 행은 0으로 지우고 손 배선만 남긴다.
    태그 2 = 같은 배선의 쌍둥이(--twin). 마당 설정 norm_block_tag=2로 표시된 대상만 못 친다.
    태그 0 = 나머지(진화한 뇌 그대로).
태그는 자식에게 그대로 간다(kernels._reset_body). 변이가 켜져 있으므로 심은 배선은 그 뒤로 떠돈다 — 몫과 함께
태그별 선택성((표시된 대상에 뇌가 고른 침 ÷ 기회) ÷ (표시 안 된 대상 …))을 읽어 배선이 남았는지를 본다.
창마다 계수표를 지우고 chunk 스텝을 돌린 뒤 한 줄씩 적는다(창값 — 누적값이 아니다). 끝에 체크포인트를 남긴다.

    PYTHONPATH=<코드> python wayfinder/stage2-4/norm_invade.py <체크포인트.npz> --out <폴더>
        [--frac 0.05] [--twin] [--no-turn] [--steps 300000] [--chunk 25000] [--seed 18000] [--set key=value ...]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from kkumteul import checkpoint as ckpt
from kkumteul.measure import GENOME

from norm_hand import N_NEW, plant_enforcer

READ = ("alive_steps", "atk_vol_marked", "opp_marked", "atk_vol_plain", "opp_plain", "rob", "rob_amt", "take",
        "take_gain", "take_dmg_recv", "atk_cost", "lives_done")


def plant_into(world, frac: float, twin: bool, seed: int, turn: bool = True) -> dict:
    """산 개체의 frac을 골라 손 집행자 배선을 심고 태그 1을 붙인다(twin이면 같은 수를 더 골라 태그 2).
    숨은 칸이 모자란 개체는 고르지 않는다. 고른 칸 번호를 돌려준다.
    turn=False면 회전 칸을 심지 않는다(공격 문턱 칸 하나만 — 표시 쪽으로 돌지 않고, 숨은 칸도 하나만 는다)."""
    s, cfg = world.s, world.cfg
    alive = np.flatnonzero(s.alive)
    if (s.tag[alive] != 0).any():
        raise ValueError("이미 태그가 붙은 개체가 있다(태그 0만 있는 세계에 심는다)")
    ok = alive[s.n_hidden[alive] + N_NEW <= s.bh.shape[1]]
    n = int(round(frac * len(alive)))
    groups = 2 if twin else 1
    if n < 1 or groups * n > len(ok):
        raise ValueError(f"심을 수 {n} × {groups}가 맞지 않는다(산 개체 {len(alive)}, 숨은 칸이 남는 개체 {len(ok)})")
    pick = np.random.default_rng(seed).choice(ok, size=groups * n, replace=False)
    out = {}
    for tag in range(1, groups + 1):
        slots = np.sort(pick[(tag - 1) * n: tag * n])
        g = {name: getattr(s, name)[slots].copy() for name in GENOME}
        g, dropped = plant_enforcer(g, cfg, enforcer=True)
        assert dropped == 0
        if not turn:
            # 회전 칸(마지막 칸)을 뗀다: 가중치를 지우고 숨은 칸 수를 하나 줄인다
            rows = np.arange(len(slots))
            kt = g["n_hidden"].astype(np.int64) - 1
            g["Win"][rows, :, kt] = 0.0
            g["Wout"][rows, :, kt] = 0.0
            g["bh"][rows, kt] = 0.0
            g["n_hidden"] = g["n_hidden"] - 1
        for name in GENOME:
            getattr(s, name)[slots] = g[name]
        s.tag[slots] = tag
        out[tag] = slots
    return out


def window(world, tags) -> dict:
    """지금 계수표(창 시작에 지운 것)와 산 개체 수를 태그별로."""
    s = world.s
    live = s.tag[s.alive]
    tab = world.norm_table()
    res = {"step": int(world.step_no), "pop": int(len(live))}
    for t in tags:
        r = {name: tab[t][name] for name in READ}
        r["alive"] = int((live == t).sum())
        am, om, ap, op = r["atk_vol_marked"], r["opp_marked"], r["atk_vol_plain"], r["opp_plain"]
        r["sel"] = (am / om) / (ap / op) if om and op and ap else None
        res[str(t)] = r
    return res


def fmt(res: dict, tags) -> str:
    parts = [f"스텝 {res['step']} 머릿수 {res['pop']}"]
    for t in tags:
        r = res[str(t)]
        al = max(r["alive_steps"], 1.0)
        sel = "  -  " if r["sel"] is None else f"{r['sel']:5.2f}"
        parts.append(f"태그 {t}: 산 {r['alive']:4d}({r['alive'] / max(res['pop'], 1):.3f}) 선택성 {sel} "
                     f"침 {1e3 * (r['atk_vol_marked'] + r['atk_vol_plain']) / al:.3f}e-3 "
                     f"(표시 {r['atk_vol_marked']:.0f}/{r['opp_marked']:.0f} 민 {r['atk_vol_plain']:.0f}/{r['opp_plain']:.0f}) "
                     f"턴 {1e3 * r['rob_amt'] / al:.3f}e-3")
    return " | ".join(parts)


def main() -> int:
    p = argparse.ArgumentParser(description="침입 판: 진화하는 세계에 손 집행자를 심고 창마다 태그별로 읽는다")
    p.add_argument("ckpt", type=Path)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--frac", type=float, default=0.05)
    p.add_argument("--twin", action="store_true", help="같은 배선에 표시된 대상만 못 치는 쌍둥이(태그 2)를 같은 수로 심는다")
    p.add_argument("--no-turn", action="store_true", help="회전 칸 없이 공격 문턱 칸만 심는다")
    p.add_argument("--steps", type=int, default=300000)
    p.add_argument("--chunk", type=int, default=25000)
    p.add_argument("--seed", type=int, default=18000)
    p.add_argument("--set", action="append", default=[], metavar="key=value")
    a = p.parse_args()
    sets = list(a.set) + (["norm_block_tag=2"] if a.twin else [])
    cfg = ckpt.read_config(a.ckpt).with_overrides(sets) if sets else None
    world, _ = ckpt.load(a.ckpt, cfg)
    if not world.cfg.norm_enabled or not world.cfg.mutation_enabled:
        raise ValueError("침입 판은 규범 장치와 변이가 켜진 세계에서 돈다")
    planted = plant_into(world, a.frac, a.twin, a.seed, turn=not a.no_turn)
    tags = [0, *sorted(planted)]
    a.out.mkdir(parents=True, exist_ok=True)
    log = a.out / "windows.jsonl"
    head = {"ckpt": str(a.ckpt.name), "frac": a.frac, "twin": a.twin, "turn": not a.no_turn, "seed": a.seed, "sets": sets,
            "planted": {str(t): int(len(v)) for t, v in planted.items()}, "step0": int(world.step_no),
            "ledger_residual0": world.energy_balance()["residual"]}
    print(json.dumps(head, ensure_ascii=False), flush=True)
    with open(log, "w") as f:
        f.write(json.dumps({"head": head}, ensure_ascii=False) + "\n")
        done = 0
        while done < a.steps:
            n = min(a.chunk, a.steps - done)
            world.reset_norm_tables()
            world.run(n)
            world.drain_events()
            done += n
            res = window(world, tags)
            f.write(json.dumps(res) + "\n")
            f.flush()
            print(fmt(res, tags), flush=True)
    head["ledger_residual1"] = world.energy_balance()["residual"]
    print(f"장부 잔차: 처음 {head['ledger_residual0']:.6g} → 끝 {head['ledger_residual1']:.6g}", flush=True)
    path = ckpt.save(world, a.out / "checkpoints", extra={"invade": head})
    (a.out / "done").write_text(str(path.name) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
