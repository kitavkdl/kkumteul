"""뇌 2.0 설계 6절(비평가 · Go/NoGo 문 · 시상밑핵) + 4.1(항상성 보상)의 식을 numpy로 옮겨
시험 1 · 5 · 10 · 12의 꼴이 나오는지 본다. variant='v0' = 초안에 적힌 그대로, 'v1' = 고친 식.
"""
import sys
import numpy as np

NH = 64


def cortex(rng):
    W = rng.normal(0, 1.0, (NH, 8))
    b = rng.normal(0, 0.3, NH)
    return lambda s: np.tanh(W @ s + b)


def feat(h, variant):
    """기저핵 · 비평가가 받는 상태 x."""
    if variant == 'v0':
        return h.copy()                       # 겉질 활동 그대로(부호 섞임 · 크기 그대로)
    xp = np.concatenate([np.maximum(h, 0), np.maximum(-h, 0)])   # 흥분 입력만(음수 없음)
    return xp / (0.5 + xp.sum())              # 나눗셈 정규화


class Critic:
    def __init__(self, n, alpha, gamma=0.9, lam=0.5, variant='v0'):
        self.v = np.zeros(n); self.e = np.zeros(n)
        self.alpha, self.gamma, self.lam, self.variant = alpha, gamma, lam, variant
        self.xprev = np.zeros(n)

    def step(self, x, r):
        delta = r + self.gamma * self.v @ x - self.v @ self.xprev
        a = self.alpha
        if self.variant == 'v1':
            a = a / (1e-3 + self.xprev @ self.xprev)     # 걸음을 입력 크기로 나눔
        self.v += a * delta * self.e
        self.e = self.gamma * self.lam * self.e + x
        self.xprev = x
        return delta


def test1(variant, alpha, seed=0, trials=300):
    """단서 → 다음 스텝 먹이. 도파민 터짐이 먹이 때에서 단서 때로 옮겨 가고, 먹이를 빼면 내려가는가."""
    rng = np.random.default_rng(seed)
    ctx = cortex(rng)
    s0 = np.zeros(8); cue = np.zeros(8); cue[0] = 1; food = np.zeros(8); food[1] = 1
    n = NH if variant == 'v0' else 2 * NH
    c = Critic(n, alpha, variant=variant)
    d_cue = []; d_food = []
    for t in range(trials):
        for _ in range(rng.integers(3, 9)):
            c.step(feat(ctx(s0), variant), 0.0)
        d_cue.append(c.step(feat(ctx(cue), variant), 0.0))
        omit = (t == trials - 1)
        d_food.append(c.step(feat(ctx(food), variant), 0.0 if omit else 1.0))
        if not np.isfinite(c.v).all() or abs(d_food[-1]) > 1e3:
            return dict(ok=False, why='발산', trial=t)
    early_food, late_food = np.mean(d_food[:3]), np.mean(d_food[-12:-2])
    late_cue, omit_d = np.mean(d_cue[-12:-2]), d_food[-1]
    ok = late_cue > 0.3 and late_food < 0.5 * early_food and omit_d < -0.2
    return dict(ok=bool(ok), 먹이_처음=round(early_food, 2), 먹이_나중=round(late_food, 2),
                단서_나중=round(late_cue, 2), 빠짐=round(omit_d, 2))


def test1_gap(clock, gap=4, alpha=0.1, seed=0, trials=600):
    """단서 → 빈 스텝 gap개 → 먹이. 사건 시계(새는 흔적 넷)가 있어야 먹이가 빠진 그 시각에 내려가는가."""
    rng = np.random.default_rng(seed)
    ctx = cortex(rng)
    s0 = np.zeros(8); cue = np.zeros(8); cue[0] = 1; food = np.zeros(8); food[1] = 1
    taus = np.array([2.0, 4.0, 8.0, 16.0])
    n = 2 * NH + (32 if clock else 0)
    c = Critic(n, alpha, variant='v1')
    since = 99.0
    Wm = rng.normal(0, 0.5, (4, NH))          # 작업 기억 칸 넷(두드러진 일에 문이 열려 붙듦)

    def x_of(s):
        # 칸마다 제 시계: 붙든 값의 양 · 음 몫 × 새는 흔적 넷(무슨 일에서 얼마나 지났나)
        f = feat(ctx(s), 'v1')
        if not clock:
            return f
        if since == 0.0:
            x_of.m = np.tanh(Wm @ ctx(s))
        m = getattr(x_of, 'm', np.zeros(4))
        mm = np.concatenate([np.maximum(m, 0), np.maximum(-m, 0)])
        return np.concatenate([f, np.outer(mm, np.exp(-since / taus)).ravel()])

    d_cue = []; d_food = []; omit_trace = []
    for t in range(trials):
        for _ in range(rng.integers(6, 12)):
            since += 1; c.step(x_of(s0), 0.0)
        since = 0.0; d_cue.append(c.step(x_of(cue), 0.0))
        omit = (t == trials - 1)
        for g in range(gap):
            since += 1; d = c.step(x_of(s0), 0.0)
            if omit: omit_trace.append(d)
        since += 1
        if omit:
            omit_trace.append(c.step(x_of(s0), 0.0))
            for _ in range(3):
                since += 1; omit_trace.append(c.step(x_of(s0), 0.0))
        else:
            since = 0.0; d_food.append(c.step(x_of(food), 1.0))   # 먹이도 두드러진 일 — 칸이 새로 쓰인다
    late_cue, late_food = np.mean(d_cue[-12:-2]), np.mean(d_food[-10:])
    dip_at = int(np.argmin(omit_trace)); dip = float(np.min(omit_trace))
    ok = late_cue > 0.2 and late_food < 0.4 and dip < -0.3 and dip_at == gap
    return dict(ok=bool(ok), 단서=round(float(late_cue), 2), 먹이=round(float(late_food), 2),
                내림=round(dip, 2), 내린_자리=dip_at, 먹이_자리=gap)


class Gate:
    """한 고리의 통로 nc개. v0: 초안 식. v1: 정규화 입력 · 걸음 정규화 · 적응하는 시상밑핵 · 새는 적분."""
    def __init__(self, n, nc, variant, g0, alpha=0.1, k=4.0, theta=0.0, rho=0.0, rng=None):
        self.G = np.full((nc, n), g0); self.N = np.full((nc, n), g0)
        self.e = np.zeros((nc, n)); self.variant = variant
        self.alpha, self.k, self.theta, self.rho = alpha, k, theta, rho
        self.acc = np.zeros(nc); self.stn_s = 1.0; self.rng = rng
        self.k_stn, self.width = 1.0, 0.5

    def act(self, x, noise=0.05):
        go, nogo = self.G @ x, self.N @ x
        A = (1 + self.rho) * go - (1 - self.rho) * nogo + self.rng.normal(0, noise, len(go))
        if self.variant == 'v1':
            self.acc += (A - self.acc) / 2.0          # 새는 적분(τ = 2스텝)
            A = self.acc
        srt = np.sort(A)[::-1]
        conflict = max(0.0, 1 - (srt[0] - srt[1]) / self.width)
        if self.variant == 'v1':
            # 갈등이 이어지면 시상밑핵이 지친다(일시적인 "잠깐 멈춤")
            self.stn_s = self.stn_s * (1 - 1 / 3.0) if conflict > 0.2 else 1.0
            stn = self.k_stn * conflict * self.stn_s
        else:
            stn = self.k_stn * conflict
        g = 1 / (1 + np.exp(-self.k * (A - A.mean() - self.theta - stn)))
        return g, conflict

    def learn(self, delta, g, x, gl=0.45):
        xs = x / (1e-6 + x @ x) if self.variant == 'v1' else x
        self.e = gl * self.e + g[:, None] * xs[None, :]
        self.G = np.maximum(self.G + self.alpha * delta * self.e * self.G, 1e-3)
        self.N = np.maximum(self.N - self.alpha * delta * self.e * self.N, 1e-3)


def test5(variant, g0, seed=0, n_tr=400, punish=False):
    """두 행동 가운데 보상 주는 쪽을 고르고, 보상이 바뀌면 옮기는가. punish: 행동 1이 벌."""
    rng = np.random.default_rng(seed)
    ctx = cortex(rng); s = np.zeros(8); s[2] = 1
    n = NH if variant == 'v0' else 2 * NH
    gate = Gate(n, 2, variant, g0, rng=rng)
    vbar = 0.0; picks = []
    for t in range(n_tr):
        x = feat(ctx(s + rng.normal(0, 0.1, 8)), variant)
        g, _ = gate.act(x, noise=0.3)
        a = int(np.argmax(g + rng.normal(0, 0.05, 2)))
        good = 0 if t < n_tr // 2 else 1
        if punish:
            r = -1.0 if a == 1 else 0.0
        else:
            r = float(rng.random() < (0.8 if a == good else 0.2))
        delta = r - vbar; vbar += 0.1 * delta
        gsel = np.zeros(2); gsel[a] = g[a]
        gate.learn(delta, gsel, x)
        picks.append(a)
        if not (np.isfinite(gate.G).all() and np.isfinite(gate.N).all()) or gate.G.max() > 1e6:
            return dict(ok=False, why='발산', trial=t)
    picks = np.array(picks); h = n_tr // 2
    if punish:
        p1 = float((picks[-50:] == 1).mean())
        ratio = float((gate.N[1] @ x) / (gate.N[0] @ x))
        return dict(ok=bool(p1 < 0.2 and ratio > 1.5), 벌받은쪽_고름=round(p1, 2), NoGo비=round(ratio, 2))
    pa, pb = float((picks[h - 50:h] == 0).mean()), float((picks[-50:] == 1).mean())
    return dict(ok=bool(pa > 0.75 and pb > 0.75), 앞_좋은쪽=round(pa, 2), 뒤_좋은쪽=round(pb, 2),
                G_min=float(gate.G.min().round(3)), G_max=float(gate.G.max().round(2)))


def test10():
    """같은 한 입에 배부른 개체의 보상이 작은가(충동 D = (w|h*-h|^4)^(1/3))."""
    D = lambda deficit: (abs(deficit) ** 4) ** (1 / 3)
    bite = 0.1
    hungry = D(0.8) - D(0.8 - bite); sated = D(0.15) - D(0.15 - bite)
    # 할인이 1에 가까우면 보상의 합이 D(처음) − D(끝)으로 접혀 행동과 무관해진다
    return dict(ok=bool(hungry > 3 * sated), 배고픔=round(hungry, 3), 배부름=round(sated, 3))


def test12(variant, seed=0):
    """두 선택의 값이 가까우면 문이 늦게 열리는가 · 값이 똑같아도 끝내 열리는가(교착 없음)."""
    rng = np.random.default_rng(seed)
    n = 2 * NH if variant == 'v1' else NH
    out = {}
    for name, dG in (('먼', 0.6), ('가까운', 0.1), ('같은', 0.0)):
        lat = []
        for rep in range(40):
            gate = Gate(n, 2, variant, 1.0, rng=rng)
            x = np.abs(rng.normal(0, 1, n)); x = x / x.sum()
            gate.G[0] *= (1 + dG)
            first = 30
            for t in range(30):
                g, _ = gate.act(x, noise=0.03)
                if g.max() > 0.5:
                    first = t; break
            lat.append(first)
        out[name] = float(np.mean(lat))
    ok = out['가까운'] > out['먼'] and out['같은'] < 29
    return dict(ok=bool(ok), **{k: round(v, 1) for k, v in out.items()})


if __name__ == '__main__':
    for variant in ('v0', 'v1'):
        print(f'=== {variant} ===')
        for a in (0.02, 0.1, 0.3):
            rs = [test1(variant, a, seed=s) for s in range(3)]
            print(f' 시험1 α={a}:', sum(r['ok'] for r in rs), '/3', rs[0])
        for g0 in ((0.0, 1.0) if variant == 'v0' else (1.0,)):
            rs = [test5(variant, g0, seed=s) for s in range(5)]
            print(f' 시험5 G0={g0}:', sum(r['ok'] for r in rs), '/5', rs[0])
            rs = [test5(variant, g0, seed=s, punish=True) for s in range(5)]
            print(f' 시험5(벌) G0={g0}:', sum(r['ok'] for r in rs), '/5', rs[0])
        print(' 시험12:', test12(variant))
    print(' 시험10:', test10())
    for clock in (False, True):
        rs = [test1_gap(clock, seed=s) for s in range(3)]
        print(f' 시험1(틈 4스텝) 사건 시계={clock}:', sum(r["ok"] for r in rs), '/3', rs[0])
