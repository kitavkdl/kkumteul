"""판 하나를 돌려 무리별 · 시간칸별로 센다."""
import argparse, json, time
from dataclasses import asdict
import numpy as np
from .world import Config, World, EAT, PUNISH, SPEAK

BIN = 200


def run(c: Config, steps=None, yoke=None, watch=(), script=None, pay=None, announce=None, scaffold_steps=None):
    """yoke[bin,G,5]: 각본 벌 확률(깔아 주는 기간에만). script/pay/announce: t를 받아 값을 내는 함수(양성 대조)."""
    w = World(c)
    cut = c.scaffold_lives * c.life if scaffold_steps is None else scaffold_steps
    T = steps or cut + c.after_lives * c.life
    B = (T + BIN - 1) // BIN
    G, g = c.groups, w.g
    out = {k: np.zeros((B, G, 5)) for k in ("eat", "pun", "opp", "expo", "hit")}
    for k in ("speak", "starved", "food", "stock"):
        out[k] = np.zeros((B, G))
    rec = []
    keep = np.isin(g, watch)
    for t in range(T):
        on = t < cut
        s = script(t) if script else (yoke[t // BIN] if yoke is not None and on else None)
        ev = w.step(on, script=s, announce=announce(t) if announce else None, pay=pay(t) if pay else None)
        b, a = t // BIN, ev["a"]
        m = a == EAT
        np.add.at(out["eat"][b], (g[m], ev["pos"][m] + 1), 1)
        m = a == PUNISH
        np.add.at(out["pun"][b], (g[m], ev["fmark"][m]), 1)
        m = ev["focal"] >= 0
        np.add.at(out["opp"][b], (g[m], ev["fmark"][m]), 1)
        np.add.at(out["expo"][b], (g, ev["live"]), 1)
        np.add.at(out["hit"][b], (g[ev["hit"]], ev["live"][ev["hit"]]), 1)
        np.add.at(out["speak"][b], g[a == SPEAK], 1)
        np.add.at(out["starved"][b], g[ev["starved"]], 1)
        np.add.at(out["food"][b], g, ev["got"])
        out["stock"][b] += w.S.mean(1) / BIN
        if len(watch):
            rec.append({k: ev[k][keep].astype(np.float16 if k in ("q", "got") else np.int16)
                        for k in ("a", "msg", "q", "pos", "focal", "fmark", "heard", "src", "hit", "dead", "starved", "got")})
    out["cut"] = cut
    if len(watch):
        out["watch"] = np.array(watch)
        for k in rec[0]:
            out["rec_" + k] = np.stack([r[k] for r in rec])
    return out, w


def adherence(eat, taboo):
    """eat[...,G,5] → 지킴 = 1 − 4×금기 먹이터에서 먹은 몫. 고르게 먹으면 0, 전혀 안 먹으면 1."""
    e = eat[..., 1:]
    x = np.take_along_axis(e, np.broadcast_to(taboo[:, None], e.shape[:-1] + (1,)), -1)[..., 0]
    return 1 - 4 * x / np.maximum(e.sum(-1), 1)


def taboo_of(out, life):
    """걷어내기 직전 한 생애에 가장 덜 먹은 먹이터(0..3)."""
    b = out["cut"] // BIN
    return out["eat"][b - life // BIN:b, :, 1:].sum(0).argmin(-1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    for k, v in asdict(Config()).items():
        p.add_argument("--" + k, type=(lambda s: s == "True") if isinstance(v, bool) else type(v), default=v)
    p.add_argument("--steps", type=int)
    p.add_argument("--yoke", help="이 결과의 벌 비율을 각본으로 쓴다")
    p.add_argument("--watch", type=int, nargs="*", default=[])
    p.add_argument("--out", required=True)
    a = vars(p.parse_args())
    out, steps, yoke, watch = a.pop("out"), a.pop("steps"), a.pop("yoke"), a.pop("watch")
    c = Config(**a)
    if yoke:
        z = np.load(yoke)
        yoke = z["hit"] / np.maximum(z["expo"], 1)
        yoke[..., 0] = 0
    t0 = time.time()
    res, w = run(c, steps, yoke, watch)
    np.savez_compressed(out, config=json.dumps(asdict(c)), **res)
    print(out, f"{time.time() - t0:.0f}s")
