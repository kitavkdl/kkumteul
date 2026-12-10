"""에너지 맞바꿈 개입 시험(사본 안에서만 · 저장 · 메인 판은 안 건드림, 12/10).
굶은 어른(에너지 < LOW)을 절반만 에너지 HI로 올리고, 배부른 어른(에너지 ≥ 4)을 절반만 LO로 내려, 이후 N스텝 동안
먹이로 향하기 · 다가감 · 먹은 양 · 덤불 곁 몫 · 걸음이 에너지 상태에 따라 갈리는지 본다. 같은 쪽 나머지 절반이 대조.
쓰기: energy_swap_probe.py <코드 폴더> <체크포인트> <시드> [--steps 100] [--warm 20] [--low 3.0] [--hi 6.0] [--lo 1.0] [--set k=v]…
"""
import argparse
import sys
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("code"); ap.add_argument("ck"); ap.add_argument("seed", type=int)
ap.add_argument("--steps", type=int, default=100); ap.add_argument("--warm", type=int, default=20)
ap.add_argument("--low", type=float, default=3.0); ap.add_argument("--hi", type=float, default=6.0); ap.add_argument("--lo", type=float, default=1.0)
ap.add_argument("--set", action="append", default=[])
a = ap.parse_args()
sys.path.insert(0, a.code)
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.human_body import HU_SPY  # noqa: E402

old = ckpt.read_config(Path(a.ck))
world, cmeta = ckpt.load(Path(a.ck), Config.from_dict(old.with_overrides(a.set + [f"seed={a.seed}"]).to_dict()))
cfg, s = world.cfg, world.s
world.calm_new_outputs(cmeta["enlarged_out"][0])
Y = float(s.hum_p[HU_SPY]) or cfg.max_age / 85.0
VR, BR, WW, HH = cfg.vision_range, cfg.bush_reach, cfg.world_w, cfg.world_h
sdiff = lambda d, L: (d + .5 * L) % L - .5 * L
world.run(a.warm)
rng = np.random.default_rng(a.seed)
ok = s.alive & (s.age >= 15 * Y) & (s.asleep < .5)
low = np.flatnonzero(ok & (s.energy < a.low)); high = np.flatnonzero(ok & (s.energy >= 4.0))
rng.shuffle(low); rng.shuffle(high)
G = {"굶음-올림": low[: len(low) // 2], "굶음-그대로": low[len(low) // 2:], "배부름-내림": high[: len(high) // 2], "배부름-그대로": high[len(high) // 2:]}
ids0 = {k: s.ids[v].copy() for k, v in G.items()}
s.energy[G["굶음-올림"]] = a.hi
s.energy[G["배부름-내림"]] = a.lo
print(f"[seed {a.seed}] 굶음 {len(low)} · 배부름 {len(high)} · 올림 → {a.hi} · 내림 → {a.lo}", flush=True)
keys = list(G)
M = {k: np.zeros(8) for k in keys}      # 칸: n · cos · dmin · dapp · dapp_n · eaten · dist · bush
EN = {k: 0.0 for k in keys}
for t in range(a.steps):
    ids, al = s.ids.copy(), s.alive.copy()
    x0, y0, e0 = s.x.astype(float), s.y.astype(float), s.eaten.copy()
    J = np.flatnonzero(s.f_alive & (s.f_holder < 0))
    kind, fe = s.f_kind[J], s.f_energy[J].astype(float)
    good = ((kind < 5) & (fe >= .3)) | ((kind == 5) & (fe >= .16))
    gi = np.flatnonzero(good)
    fx, fy = s.fx[J].astype(float), s.fy[J].astype(float)
    hd = s.heading.astype(float)
    tg = {}
    for k in keys:
        I = np.array([i for i, d in zip(G[k], ids0[k]) if al[i] and ids[i] == d and s.asleep[i] < .5], int)
        if not len(I) or not len(gi):
            tg[k] = None; continue
        dx, dy = sdiff(fx[gi][None] - x0[I, None], WW), sdiff(fy[gi][None] - y0[I, None], HH)
        d = np.hypot(dx, dy); jn = d.argmin(1); r = np.arange(len(I)); dm = d[r, jn]; vis = dm <= VR
        cs = (dx[r, jn] * np.cos(hd[I]) + dy[r, jn] * np.sin(hd[I])) / np.maximum(dm, 1e-9)
        rb = (np.hypot(sdiff(fx[None] - x0[I, None], WW), sdiff(fy[None] - y0[I, None], HH)) <= BR) & ((kind == 5) & (fe > 0))[None]
        tg[k] = (I, J[gi[jn]], dm, vis, cs, rb.any(1))
    world.run(1)
    for k in keys:
        if tg[k] is None:
            continue
        I, slot, dm, vis, cs, bush = tg[k]
        same = s.alive[I] & (s.ids[I] == ids[I])
        m = same & vis
        dpost = np.hypot(sdiff(s.fx[slot].astype(float) - s.x[I].astype(float), WW), sdiff(s.fy[slot].astype(float) - s.y[I].astype(float), HH))
        stay = m & s.f_alive[slot] & (s.f_holder[slot] < 0)
        M[k] += [same.sum(), cs[m].sum(), dm[m].sum(), (dm - dpost)[stay].sum(), stay.sum(), (s.eaten[I] - e0[I])[same].sum(),
                 np.hypot(sdiff(s.x[I].astype(float) - x0[I], WW), sdiff(s.y[I].astype(float) - y0[I], HH))[same].sum(), bush[same].sum()]
        EN[k] += s.energy[I][same].sum()
print(f"[seed {a.seed}] 칸 n(개체-스텝) · 에너지 · 향하기 cos · 가까운 먹이 거리 · 다가감(스텝당) · 먹은 양(스텝당) · 걸음 · 덤불 곁 몫")
for k in keys:
    n, c, dm, da, dn, ea, di, bu = M[k]
    nv = max(n, 1)
    print(f"{k:10s} {int(n):6d} {EN[k] / nv:6.2f} {c / nv:7.4f} {dm / nv:7.3f} {da / max(dn, 1):8.4f} {ea / nv:8.5f} {di / nv:7.4f} {bu / nv:7.4f}", flush=True)
