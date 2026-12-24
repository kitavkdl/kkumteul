import numpy as np
from fallow.world import Config, World, SPEAK, PUNISH
from fallow.run import run, adherence
from fallow.judge import measure

S = dict(groups=4, n=8, life=200, scaffold_lives=2, after_lives=5, seed=3)


def test_energy_only_from_eating():
    w = World(Config(**S))
    for t in range(500):
        w.step(t < 300)
    L = w.ledger
    assert abs(L["born"] + L["eaten"] - L["spent"] - L["lost"] - w.energy.sum()) < 1e-6
    assert L["eaten"] > 0


def test_newborn_is_blank_and_all_replaced():
    w = World(Config(**S))
    for _ in range(150):
        w.step()
    w._rebirth(np.array([5]))
    assert not w.w[5].any() and not w.e[5].any() and np.allclose(w.crowd[5], .25)
    g0 = w.gen.copy()
    for _ in range(S["life"]):
        w.step()
    assert (w.gen > g0).all()


def test_voice_only_within_radius():
    w = World(Config(**S))
    n = 0
    for _ in range(300):
        ev = w.step()
        i = np.nonzero(ev["src"] >= 0)[0]
        j = w.g[i] * w.N + ev["src"][i]
        d = np.abs(ev["pos"][i] - ev["pos"][j])
        assert (np.minimum(d, 4 - d) <= 1).all() and (ev["a"][j] == SPEAK).all() and (i != j).all()
        n += len(i)
    assert n > 0


def test_after_removal_only_witnessed_marks():
    w = World(Config(**S))
    for _ in range(100):
        w.step()
    w.seen_t[:] = -10**6
    w.observe(True); assert w.fmark.any()
    w.observe(False); assert not w.fmark.any()


def test_arms_and_commons():
    o, _ = run(Config(**S, can_punish=False, voice="off"), 400)
    assert o["pun"].sum() == 0 and o["speak"].sum() == 0
    def food(patches):          # 넷을 다 뜯을 때와 하나 쉬게 둘 때
        c = Config(); s = np.full(4, .8); tot = 0
        for _ in range(3000):
            k = np.zeros(4); k[:patches] = 10 / patches
            tot += (s * k).sum(); s *= (1 - c.bite) ** k
            s += (c.r_lo + (c.r_hi - c.r_lo) / (1 + np.exp(-(s.max() - c.seed_at) / .03))) * (1 - s)
        return tot
    assert food(3) > 2 * food(4)


def test_judge_reads_planted_taboo():
    L, B = 4000, 45 * 4
    e = np.ones((B, 3, 5)); e[..., 0] = 0
    e[:, 0, 2] = 0                       # 끝까지 지킴
    e[:80, 1, 3] = 0                     # 걷어내면 바로 꺼짐
    z = np.ones((B, 3, 5))
    m = measure(dict(eat=e, pun=z * 0, opp=z, cut=16000, life=L))
    assert m["tb"][0] == 1 and m["tb"][1] == 2
    assert m["dur"].tolist()[:2] == [20000, 0] and m["formed"].tolist() == [True, True, False]
