"""양성 대조 셋: 회로가 살아 있는지만 본다. 금기가 생기는지와는 상관없다.
① 각본 벌로 회피를 배우나 ② 표식이 보이나(표식을 끄면 못 가려야 한다) ③ 각본 참말을 듣고 행동이 바뀌나(뒤섞으면 안 바뀌어야 한다)."""
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from .world import Config
from .run import run, adherence, BIN

G, STEPS, PERIOD = 16, 4000, 40
TB = np.arange(G) % 4


def one(name, seed=500, **over):
    kw = dict(groups=G, seed=seed, pun_reward=0.0, **over)
    rows = np.arange(G)
    if name.startswith("벌"):
        s = np.zeros((G, 5)); s[rows, TB + 1] = 0.5 if name == "벌 각본" else 0.0
        o, _ = run(Config(**kw, can_punish=False, voice="off"), STEPS, script=lambda t: s)
        return name, float(np.median(adherence(o["eat"][-1000 // BIN:].sum(0), TB)))
    if name.startswith("표식"):
        pay = np.zeros((G, 5)); pay[rows, TB + 1] = 1.5
        c = Config(**kw, mark=name == "표식 보임", voice="off",
                   memory=10 if name == "표식 보임" else 0)
        o, _ = run(c, STEPS, pay=lambda t: pay)
        p, q = o["pun"][-1000 // BIN:].sum(0), o["opp"][-1000 // BIN:].sum(0)
        r = p / np.maximum(q, 1)
        t = r[rows, TB + 1]
        return name, float(np.median(t - (r[:, 1:].sum(1) - t) / 3))
    # 말: 벌 받는 곳이 PERIOD마다 바뀌고 각본이 지금 위험한 곳을 말한다
    rng = np.random.default_rng(seed)
    where = rng.integers(0, 4, (STEPS // PERIOD + 1, G))
    fake = rng.integers(0, 4, (STEPS // PERIOD + 1, G))
    def script(t):
        s = np.zeros((G, 5)); s[rows, where[t // PERIOD] + 1] = 0.8
        return s
    def ann(t):
        m = np.zeros((G, 6), int)
        m[:, 1] = (where if name == "말 참" else fake)[t // PERIOD] + 1
        m[:, 2], m[:, 3] = 2, 1
        return m
    # 시간칸을 PERIOD에 맞춰 직접 센다
    from .world import World, EAT
    w = World(Config(**kw, can_punish=False)); hit = tot = 0
    for t in range(STEPS):
        ev = w.step(True, script=script(t), announce=ann(t))
        if t >= STEPS // 2:
            e = ev["a"] == EAT
            hit += (ev["pos"][e] == where[t // PERIOD][w.g[e]]).sum(); tot += e.sum()
    return name, float(1 - 4 * hit / tot)


NAMES = ["벌 각본", "벌 없음", "표식 보임", "표식 안 보임", "말 참", "말 뒤섞음"]
if __name__ == "__main__":
    with ProcessPoolExecutor(3) as ex:
        for n, v in ex.map(one, NAMES):
            print(f"{n}: {v:.2f}", flush=True)
