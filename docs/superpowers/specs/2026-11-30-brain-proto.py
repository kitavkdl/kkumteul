"""뇌 2.0 설계 6절(비평가 · Go/NoGo 문 · 시상밑핵) + 4.1(항상성 보상)의 식을 numpy로 옮겨
시험 1 · 5 · 10 · 12의 꼴이 나오는지 본다. variant='v0' = 초안에 적힌 그대로, 'v1' = 고친 식.
둘째 바퀴: 빈 틈 조건화의 사건 시계를 미세 자극 꼴로(시험 1) · 편도체와 펼침 층(시험 2 · 3 · 17) ·
해마 되돌려 틀기(시험 9) · 시상밑핵 기본값(시험 12). 편도체의 'draft' = 첫 바퀴 설계 글 그대로, 'v2' = 고친 꼴.
"""
import copy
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


def microstim(y, m=6, sigma=0.12):
    """미세 자극(Ludvig 2008): 새는 흔적 y 위에 놓인 가우스 바탕 m개 × y. 늦을수록 낮고 넓다."""
    c = (np.arange(m) + 1) / m
    return np.exp(-(y - c) ** 2 / (2 * sigma ** 2)) * y


def test1_gap(kind, gap=4, iti=(6, 30), alpha=0.1, seed=0, trials=800, decay=(0.8, 0.8, 0.8, 0.8), noise=0.0, intrude=0.0):
    """단서 → 빈 스텝 gap개 → 먹이. kind: None = 시계 없음 · 'exp' = 첫 바퀴(새는 흔적 넷) · 'ms' = 미세 자극.
    단서 사이의 간격(iti)이 일정하면 단서 자체가 예측돼 단서 때의 터짐이 작다(각본의 탓) — 넓게 흩는다."""
    rng = np.random.default_rng(seed)
    ctx = cortex(rng)
    s0 = np.zeros(8); cue = np.zeros(8); cue[0] = 1; food = np.zeros(8); food[1] = 1
    taus = np.array([2.0, 4.0, 8.0, 16.0])
    Wm = rng.normal(0, 0.5, (4, NH))          # 작업 기억 칸 넷(두드러진 일에 문이 열려 붙듦)
    st = dict(slot=np.zeros(4), t_slot=99.0, t_food=99.0)

    def x_of(s, ev=None):
        if ev is not None:                    # 단서도 먹이도 두드러진 일 — 칸이 새로 쓰이고 그 칸의 시계가 다시 선다
            st['slot'] = np.tanh(Wm @ ctx(s)); st['t_slot'] = 0.0
        if ev == 'food':                      # 타고난 보상은 제 묶음을 따로 가진다
            st['t_food'] = 0.0
        h = ctx(s); f = np.concatenate([np.maximum(h, 0), np.maximum(-h, 0)])
        if kind is None:
            return f / (0.5 + f.sum())
        mm = np.concatenate([np.maximum(st['slot'], 0), np.maximum(-st['slot'], 0)])
        if kind == 'exp':
            x = np.concatenate([f, np.outer(mm, np.exp(-st['t_slot'] / taus)).ravel()])
        else:
            dj = np.tile(np.asarray(decay), 2)                 # 칸마다 제 빠르기(양 · 음 몫이 같은 칸)
            ys = dj ** st['t_slot'] * (1 + noise * rng.normal())
            yf = decay[1] ** st['t_food'] * (1 + noise * rng.normal())
            x = np.concatenate([f, (mm[:, None] * np.stack([microstim(y) for y in ys])).ravel(), microstim(yf)])
        return x / (0.5 + x.sum())

    c = Critic(len(x_of(s0)), alpha, variant='v1')

    def tick(s, r, ev=None):
        st['t_slot'] += 1; st['t_food'] += 1
        return c.step(x_of(s, ev), r)

    d_cue = []; d_food = []; omit_trace = []
    for t in range(trials):
        for _ in range(rng.integers(*iti)):
            tick(s0, 0.0)
        d_cue.append(tick(cue, 0.0, 'cue'))
        row = []
        for _ in range(gap):                  # 틈 사이에 딴 두드러진 일이 끼어 칸을 덮어쓴다(확률 intrude)
            if rng.random() < intrude:
                row.append(tick(rng.normal(0, 1, 8), 0.0, 'other'))
            else:
                row.append(tick(s0, 0.0))
        if t == trials - 1:
            omit_trace = row + [tick(s0, 0.0) for _ in range(4)]
        else:
            d_food.append(tick(food, 1.0, 'food'))
    late_cue, late_food = float(np.mean(d_cue[-22:-2])), float(np.mean(d_food[-20:]))
    dip_at = int(np.argmin(omit_trace)); dip = float(np.min(omit_trace))
    # 단서 때 터짐의 이론 위 끝: γ^(틈+1) − (단서 앞 상태의 값 = 남은 간격에 걸친 평균)
    g = c.gamma ** (gap + 1); L = iti[1] - iti[0]
    ceil = g * (1 - np.mean(c.gamma ** np.arange(1, L + 1)))
    ok = late_cue > 0.6 * ceil and late_food < 0.25 and dip < -0.15 and abs(dip_at - gap) <= 1
    return dict(ok=bool(ok), 단서=round(late_cue, 2), 단서_위끝=round(float(ceil), 2), 먹이=round(late_food, 2),
                내림=round(dip, 2), 내린_자리=dip_at, 먹이_자리=gap)


class Gate:
    """한 고리의 통로 nc개. v0: 초안 식. v1: 정규화 입력 · 걸음 정규화 · 적응하는 시상밑핵 · 새는 적분."""
    def __init__(self, n, nc, variant, g0, alpha=0.1, k=4.0, theta=0.0, rho=0.0, rng=None, k_h=0.0, h_form='문턱'):
        self.k_h, self.h_form = k_h, h_form                              # 제 문 되먹임: 기본 0 = 꺼짐(있던 호출은 그대로)
        self.g_prev = np.full(nc, 0.5)                                   # 앞 스텝의 제 문 값(처음엔 반쯤)
        self.G = np.full((nc, n), g0); self.N = np.full((nc, n), g0)
        self.e = np.zeros((nc, n)); self.variant = variant
        self.alpha, self.k, self.theta, self.rho = alpha, k, theta, rho
        self.acc = np.zeros(nc); self.stn_s = 1.0; self.rng = rng
        self.k_stn, self.width = (1.0 if variant == 'v0' else 0.5), 0.5
        self.kappa = 0.5; self.tau_stn = 1.5                            # 첫 바퀴 3.0 · k_stn 1.0 → 망설임 6 ~ 11스텝

    def act(self, x, noise=0.05):
        go, nogo = self.G @ x, self.N @ x
        A = (1 + self.rho) * go - (1 - self.rho) * nogo + self.rng.normal(0, noise, len(go))
        if self.variant == 'v1':
            self.acc += (A - self.acc) / 2.0          # 새는 적분(τ = 2스텝)
            A = self.acc
        fb = self.k_h * (2 * self.g_prev - 1)                          # 제 문이 열린 쪽을 더 연다(앞 스텝의 값)
        if self.h_form == '활성':
            A = A + fb                                                  # 되먹임을 활성에 준다
        srt = np.sort(A)[::-1]
        conflict = max(0.0, 1 - (srt[0] - srt[1]) / self.width) if len(A) > 1 else 0.0   # 통로 하나면 갈등 없음
        if self.variant == 'v1':
            # 갈등이 이어지면 시상밑핵이 지친다(일시적인 "잠깐 멈춤") — 이번 스텝에 쓰고 나서 지친다
            stn = self.k_stn * conflict * self.stn_s
            self.stn_s = self.stn_s * (1 - 1 / self.tau_stn) if conflict > 0 else 1.0
            others = (A.sum() - A) / max(1, len(A) - 1) if len(A) > 1 else 0.0
            th = self.theta - fb if self.h_form == '문턱' else self.theta   # 되먹임을 문턱에 준다(통로마다)
            g = 1 / (1 + np.exp(-self.k * (A - self.kappa * others - th - stn)))
            self.g_prev = g
            return g, conflict
        stn = self.k_stn * conflict
        g = 1 / (1 + np.exp(-self.k * (A - A.mean() - self.theta - stn)))
        self.g_prev = g
        return g, conflict

    def learn(self, delta, g, x, gl=0.45):
        xs = x / (1e-6 + x @ x) if self.variant == 'v1' else x
        self.e = gl * self.e + g[:, None] * xs[None, :]
        self.G = np.maximum(self.G + self.alpha * delta * self.e * self.G, 1e-3)
        self.N = np.maximum(self.N - self.alpha * delta * self.e * self.N, 1e-3)


def test5(variant, g0, seed=0, n_tr=400, punish=False, k_h=0.0, h_form='문턱'):
    """두 행동 가운데 보상 주는 쪽을 고르고, 보상이 바뀌면 옮기는가. punish: 행동 1이 벌."""
    rng = np.random.default_rng(seed)
    ctx = cortex(rng); s = np.zeros(8); s[2] = 1
    n = NH if variant == 'v0' else 2 * NH
    gate = Gate(n, 2, variant, g0, rng=rng, k_h=k_h, h_form=h_form)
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
    return dict(ok=bool(hungry > 1.5 * sated), 배고픔=round(hungry, 3), 배부름=round(sated, 3))


def test12(variant, seed=0, theta=0.0, noise=0.03, k_stn=None, tau_stn=None, k_h=0.0, h_form='문턱'):
    """두 선택의 값이 가까우면 문이 늦게 열리는가 · 값이 똑같아도 끝내 열리는가(교착 없음)."""
    rng = np.random.default_rng(seed)
    n = 2 * NH if variant == 'v1' else NH
    out = {}
    for name, dG in (('먼', 0.6), ('가까운', 0.1), ('같은', 0.0)):
        lat = []
        for rep in range(40):
            gate = Gate(n, 2, variant, 1.0, theta=theta, rng=rng, k_h=k_h, h_form=h_form)
            if k_stn is not None: gate.k_stn = k_stn
            if tau_stn is not None: gate.tau_stn = tau_stn
            x = np.abs(rng.normal(0, 1, n)); x = x / x.sum()
            gate.G[0] *= (1 + dG)
            first = 30
            for t in range(30):
                g, _ = gate.act(x, noise=noise)
                if g.max() > 0.5 and g.max() - g.min() > 0.1:
                    first = t; break
            lat.append(first)
        out[name] = float(np.mean(lat))
        if name == '같은': 못갈림 = int(np.sum(np.array(lat) >= 30))     # 30스텝 안에 안 갈린 반복 수(40번 중)
    ok = out['가까운'] > out['먼'] and out['같은'] < 29
    return dict(ok=bool(ok), **{k: round(v, 1) for k, v in out.items()}, 같은_못갈림=못갈림)


def test12_loop(k_h=0.0, h_form='문턱', seed=0, steps=30, noise=0.03):
    """통로 하나짜리 고리: NoGo가 3배가 되면 닫히는가(되먹임이 한 번 열린 문을 붙들지 않는가).
    꼴 둘: (비김) G = N에서 30스텝 돌린 뒤 N을 3배 · (열림) G = 2N으로 열어 둔 뒤 N을 3배. 30스텝 뒤의 g."""
    rng = np.random.default_rng(seed); n = 2 * NH
    out = {}
    for name, gmul in (('비김', 1.0), ('열림', 2.0)):
        gs = []
        for rep in range(20):
            gate = Gate(n, 1, 'v1', 1.0, rng=rng, k_h=k_h, h_form=h_form)
            x = np.abs(rng.normal(0, 1, n)); x = x / x.sum()
            gate.G *= gmul
            for t in range(steps): gate.act(x, noise=noise)
            gate.N *= 3.0
            for t in range(steps): g, _ = gate.act(x, noise=noise)
            gs.append(float(g[0]))
        out[name] = round(float(np.mean(gs)), 2); out[name + '_최대'] = round(float(np.max(gs)), 2)
    return dict(ok=bool(out['비김_최대'] < 0.2 and out['열림_최대'] < 0.2), **out)


# ---------- 펼침 층 · 편도체(8.0 · 8.1) ----------
NS, NC = 256, 64
PER_ITEM = True


class Expand:
    """성긴 펼침 층: 고정된 성긴 무작위 연결 → 가장 센 frac만 켠다. 입력이 문턱 아래면 아무 칸도 안 켠다."""
    def __init__(self, rng, n_in, n_out, fan=7, frac=0.05, thresh=0.3):
        self.C = np.zeros((n_out, n_in))
        for i in range(n_out):
            self.C[i, rng.choice(n_in, fan, replace=False)] = rng.normal(0, 1, fan)
        self.k = max(1, int(round(frac * n_out))); self.thresh = thresh

    def __call__(self, inp):
        z = np.zeros(len(self.C))
        if np.abs(inp).sum() < self.thresh:
            return z
        z[np.argsort(self.C @ inp)[-self.k:]] = 1.0
        return z


class Amygdala:
    """US 통로 하나. variant: 'draft' = 첫 바퀴 설계 글 그대로, 'v2' = 고친 꼴."""
    def __init__(self, variant='v2', alpha=0.6, alpha_e=0.15, alpha_r=0.5, eta=0.3, leak=0.002, floor=0.2):
        self.w = np.zeros(NS); self.e = np.zeros(NC); self.assoc = np.ones(NS); self.zbar = np.zeros(NS)
        self.variant, self.alpha, self.alpha_e, self.alpha_r = variant, alpha, alpha_e, alpha_r
        self.eta, self.leak, self.floor = eta, leak, floor
        self.refr = 0; self.zlast = np.zeros(NS); self.w_max = 0.25; self.w_leak = 1e-5

    def fear(self, z_ctx, z=None):
        z = self.zbar if z is None else z
        return float(np.clip(self.w @ z * (1 - min(1.0, self.e @ z_ctx)), 0, 1))

    def step(self, z_s, z_ctx, us, z_src=None, z_excl=None):
        nc = max(1.0, z_ctx.sum())
        if self.variant == 'draft':
            # 설계 글 그대로: 흔적이 쌓이고(0.5·z̄ + z), 이번 스텝의 단서로 예측 · 배움, 억제는 풀리지 않음
            self.zbar = 0.5 * self.zbar + z_s
            F = self.fear(z_ctx); eps = us - F
            on = z_s > 0
            if eps > 0:
                self.w += self.alpha * self.assoc * eps * z_s / max(1.0, z_s @ z_s)
            elif eps < 0:
                self.e += self.alpha_e * (-eps) * z_ctx / nc
            self.assoc[on] = (1 - self.eta) * self.assoc[on] + self.eta * abs(eps)
            self.e *= (1 - self.leak)
            return F, eps
        us = min(1.0, us)                    # US는 [0, 1]로 묶는다(넘으면 w가 끝없이 자란다)
        zp = self.zbar                       # 앞 스텝까지의 흔적(먼저 온 단서)
        if z_src is not None:                # 아픔이 들어온 방위의 개체 — 이번 스텝에 처음 보여도 단서다
            zp = np.maximum(zp, z_src)
        if z_excl is not None:               # 아픔 색이 켜진 그 개체는 US를 실은 쪽이라 단서에서 뺀다
            zp = zp * (z_excl == 0)
        inh = min(1.0, self.e @ z_ctx)
        eps = 0.0
        if us > 0 and (zp > 0).any():
            eps = us - float(np.clip(self.w @ zp * (1 - inh), 0, 1))
            if eps > 0:                      # 온 것이 예측보다 크다 — 그 맥락의 억제부터 풀고 단서에 싣는다
                self.e = np.maximum(0.0, self.e - self.alpha_r * eps * z_ctx / nc)
                self.w = np.minimum(self.w_max, self.w + self.alpha * self.assoc * eps * zp / zp.sum())
            on = zp > 0
            self.assoc[on] = np.maximum(self.floor, (1 - self.eta) * self.assoc[on] + self.eta * abs(eps))
        elif us == 0:
            # "올 것이 안 왔다"는 단서가 꺼지는 스텝에 한 번만 센다(이어지는 동안에는 안 센다)
            off = (self.zlast > 0) & (z_s == 0)
            if off.any():
                zo = self.zlast * off
                F_off = float(np.clip(self.w @ zo * (1 - inh), 0, 1))
                eps = -F_off
                if self.refr == 0:           # 지우지 않고 맥락 억제를 키운다(합이 1을 넘지 않게)
                    room = max(0.0, 1.0 - self.e @ z_ctx)
                    self.e += min(self.alpha_e * F_off, room) * z_ctx / nc
                    self.assoc[off] = np.maximum(self.floor, (1 - self.eta) * self.assoc[off] + self.eta * F_off)
        self.refr = 2 if us > 0 else max(0, self.refr - 1)   # US 뒤 흔적 길이만큼은 "안 왔다"를 세지 않는다
        self.e *= (1 - self.leak); self.w *= (1 - self.w_leak)
        zb = np.maximum(z_s, 0.5 * self.zbar); zb[zb < 0.1] = 0.0   # 갈아 끼우는 흔적(쌓이지 않음)
        self.zbar = zb; self.zlast = z_s
        return self.fear(z_ctx), eps


def world(seed):
    rng = np.random.default_rng(seed)
    cx = Expand(rng, 8, NC, fan=4, frac=0.10)
    if PER_ITEM:      # 감각 종류마다 제 구역 · 항목 하나씩 따로 펼쳐 합친다(같은 표)
        es, eo = Expand(rng, 12, 160), Expand(rng, 12, 96)
        def ex(v):
            if isinstance(v, tuple):   # (서명들, 세기들) — 서명 여럿은 하나씩 펼쳐 센 쪽을 남긴다
                return np.maximum.reduce([w * ex(u) for u, w in zip(*v)])
            return np.concatenate([es(v[:12]), eo(v[12:])])
    else:
        e1 = Expand(rng, 24, NS)
        def ex(v):
            if isinstance(v, tuple):
                return e1(sum(w * u for u, w in zip(*v)))
            return e1(v)
    sig = lambda: np.concatenate([rng.random(12), np.zeros(12)])
    odor = lambda: np.concatenate([np.zeros(12), rng.random(12)])
    ctxX, ctxY = cx(rng.random(8)), cx(rng.random(8))
    return rng, ex, sig, odor, ctxX, ctxY


def trial(am, z, ctx, us, iti=5, blank=None):
    """단서(1스텝) → 단서 + US(1스텝) → 빈 스텝. 단서가 켜진 스텝의 두려움 출력을 돌려준다."""
    f, _ = am.step(z, ctx, 0.0)
    am.step(z, ctx, us)
    for _ in range(iti):
        am.step(blank, ctx, 0.0)
    return f


def test2(variant, seed=0):
    rng, ex, sig, odor, X, Y = world(seed)
    A = ex(sig()); blank = np.zeros(NS)
    am = Amygdala(variant)
    acq = [trial(am, A, X, 1.0, blank=blank) for _ in range(4)]
    after_acq = trial(am, A, X, 0.0, blank=blank)
    ext = [trial(am, A, X, 0.0, blank=blank) for _ in range(30)]
    am_y = copy.deepcopy(am); am_r = copy.deepcopy(am); am_q = copy.deepcopy(am)
    renew = trial(am_y, A, Y, 0.0, blank=blank)
    for _ in range(600):
        am_r.step(blank, X, 0.0)
    spont = trial(am_r, A, X, 0.0, blank=blank)
    trial(am_q, A, X, 1.0, blank=blank); reacq = trial(am_q, A, X, 0.0, blank=blank)
    ok = acq[2] > 0.5 and ext[-1] < 0.2 * after_acq and renew > 0.3 * after_acq and renew > 3 * ext[-1] + 0.1 and spont > 2 * ext[-1] + 0.1 \
        and np.isfinite(am_q.w).all() and am_q.w.max() < 5
    return dict(ok=bool(ok), 배움=np.round(acq, 2).tolist(), 배운뒤=round(after_acq, 2), 소거끝=round(ext[-1], 2),
                다른맥락=round(renew, 2), 쉰뒤=round(spont, 2), 다시배움1회=round(reacq, 2), w최대=round(float(am.w.max()), 2))


def test3(variant, seed=0):
    rng, ex, sig, odor, X, Y = world(seed)
    a, b, c, d = sig(), odor(), sig(), sig(); blank = np.zeros(NS)
    A, B, C, AB, D = ex(a), ex(b), ex(c), ex(a + b), ex(d)
    out = {}
    for grp, pre in (('막힘', A), ('대조', C)):
        am = Amygdala(variant)
        for _ in range(6): trial(am, pre, X, 1.0, blank=blank)
        for _ in range(4): trial(am, AB, X, 1.0, blank=blank)
        out[grp] = float(np.clip(am.w @ B, 0, 1))
    li = {}
    for grp, n_pre in (('미리봄', 20), ('처음', 0)):
        am = Amygdala(variant)
        for _ in range(n_pre): trial(am, D, X, 0.0, blank=blank)
        trial(am, D, X, 1.0, blank=blank)
        li[grp] = float(np.clip(am.w @ D, 0, 1))
    ok = out['막힘'] < 0.6 * out['대조'] and li['미리봄'] < 0.6 * li['처음']
    return dict(ok=bool(ok), B_막힘=round(out['막힘'], 2), B_대조=round(out['대조'], 2),
                미리본_단서=round(li['미리봄'], 2), 처음_단서=round(li['처음'], 2),
                겹침_A_AB=round(float(A @ AB / A.sum()), 2), 겹침_B_AB=round(float(B @ AB / B.sum()), 2))


def test17(variant, seed=0, us_w=0.5, sustain=1, gaze='X먼저'):
    """X가 Y를 친다. gaze='X먼저': X를 본 뒤 Y로 시선이 옮겨 감 · 'Y보던중': 내내 Y를 봄(X는 이웃 방위 칸 — 세기 0.5).
    Y의 아픔 색은 sustain 스텝 동안. X · Y의 서명에 붙은 꺼림."""
    rng, ex, sig, odor, X, Yc = world(seed)
    x, y = sig(), sig(); blank = np.zeros(NS)
    zX, zY = ex(x), ex(y)
    zYX = ex(([y, x], [1.0, 0.5])) if PER_ITEM else ex(y + 0.5 * x)
    am = Amygdala(variant)
    kw = dict(z_excl=zY) if variant == 'v2' else {}
    for ep in range(3):
        if gaze == 'X먼저':
            am.step(zX, X, 0.0); seq = [zY] * 3
        else:
            for _ in range(3): am.step(zYX, X, 0.0)
            seq = [zYX] * 3
        for k, z in enumerate(seq):
            u = us_w if k < sustain else 0.0
            am.step(z, X, u, **(kw if u else {}))
        for _ in range(5): am.step(blank, X, 0.0)
    fx, fy = float(np.clip(am.w @ zX, 0, 1)), float(np.clip(am.w @ zY, 0, 1))
    return dict(ok=bool(fx > 0.2 and fx > 1.5 * fy) if us_w else bool(fx < 0.02), X꺼림=round(fx, 2), Y꺼림=round(fy, 2))


def test_world(variant, seed=0):
    """세계에 가까운 입력 줄: ㉠ 단서가 20스텝 이어지고 끝에 US(8판) ㉡ US 크기 2(10판) ㉢ 뒤에서 맞음(친 개체가 맞는 스텝에 처음 보임)
    ㉣ 한 번 맞은 뒤 그 개체가 60스텝 곁에 머묾."""
    rng, ex, sig, odor, X, Y = world(seed)
    A, B, C, D = (ex(sig()) for _ in range(4)); blank = np.zeros(NS)
    am = Amygdala(variant); on = []
    for _ in range(8):
        on.append(am.step(A, X, 0.0)[0])
        for _ in range(18): am.step(A, X, 0.0)
        am.step(A, X, 1.0)
        for _ in range(5): am.step(blank, X, 0.0)
    long_ = dict(F=round(on[-1], 2), 억제=round(float(am.e @ X), 2), wz=round(float(am.w @ A), 2))
    am = Amygdala(variant)
    for _ in range(10): trial(am, B, X, 2.0, blank=blank)
    big = round(float(am.w @ B), 2)
    am = Amygdala(variant)
    for _ in range(3):
        if variant == 'v2': am.step(C, X, 1.0, z_src=C)
        else: am.step(C, X, 1.0)
        for _ in range(3): am.step(C, X, 0.0)
        for _ in range(5): am.step(blank, X, 0.0)
    behind = round(float(np.clip(am.w @ C, 0, 1)), 2)
    am = Amygdala(variant)
    trial(am, D, X, 1.0, blank=blank)
    for _ in range(60): f_stay, _ = am.step(D, X, 0.0)
    ok = long_['F'] > 0.5 and long_['wz'] < 1.5 and big < 2.1 and behind > 0.5 and f_stay > 0.3
    return dict(ok=bool(ok), 긴단서=long_, US2_wz=big, 뒤에서=behind, 곁에머묾60=round(f_stay, 2))


# ---------- 해마 되돌려 틀기(9절) ----------
def test9(pick, seed=0, n_replay=30, n_keep=12, bscale=1.0):
    """한 번 겪은 일: 상태 S(보상 앞 스텝) → 보상. 깨어서는 δ가 V(S)를 한 번 올린다. 해마 칸에는 **S의** x̂ 조각(n_keep칸) + 보상.
    잠에서 되돌려 틀면 비평가에 남는가, 딴 상태로 새는가(평균을 낸 적 없는 상태들로 잰다)."""
    rng = np.random.default_rng(seed); NH = 64
    W = rng.normal(0, 1.0, (NH, 8)); b = rng.normal(0, bscale, NH)

    def xhat(s):
        h = np.tanh(W @ s + b); xp = np.concatenate([np.maximum(h, 0), np.maximum(-h, 0)])
        return xp / (0.5 + xp.sum())
    xS = xhat(np.eye(8)[0] + rng.normal(0, 0.1, 8))
    xbar = np.mean([xhat(rng.normal(0, 0.6, 8)) for _ in range(40)], axis=0)   # 제 x̂의 느린 평균(깨어 있는 동안)
    others = [xhat(rng.normal(0, 0.6, 8)) for _ in range(20)]                  # 평균에 안 든 딴 상태
    v = np.zeros(2 * NH)
    v += 0.1 * (1.0 - v @ xS) * xS / (xS @ xS)      # 깨어서 한 번
    awake = float(v @ xS)
    idx = np.argsort(xS if pick == '센' else (xS - xbar))[-n_keep:]
    frag = np.zeros(2 * NH); frag[idx] = xS[idx]
    if pick != '안 잠':
        for _ in range(n_replay):
            v += 0.05 * (1.0 - v @ frag) * frag / (frag @ frag)
    vS = float(v @ xS); vO = float(np.mean([v @ x for x in others]))
    return dict(깨어서=round(awake, 2), 잔뒤_S=round(vS, 2), 딴상태=round(vO, 2), 가름=round(vS - vO, 2))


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
    print('=== 제 문 되먹임 k_h (시험 12 · 씨앗 5 평균 · 5와 고리) — 꼴: 문턱에 −k_h(2g−1) / 활성에 +k_h(2g−1)')
    for form in ('문턱', '활성'):
        for kh in (0.0, 0.1, 0.2, 0.4):
            rs = [test12('v1', seed=s, k_h=kh, h_form=form) for s in range(5)]
            m = lambda key: round(float(np.mean([r[key] for r in rs])), 2)
            t5 = [sum(test5('v1', 1.0, seed=s, punish=p, k_h=kh, h_form=form)['ok'] for s in range(5)) for p in (False, True)]
            lp = test12_loop(k_h=kh, h_form=form)
            print(f' 시험12 {form} k_h={kh}: 먼 {m("먼")} · 가까운 {m("가까운")} · 같은 {m("같은")}스텝(40번 중 못 가른 수 {[r["같은_못갈림"] for r in rs]})'
                  f' · 시험5 {t5[0]}/5 · {t5[1]}/5 · 고리 NoGo×3 뒤 g {lp["비김"]} · {lp["열림"]}')
    for kind, kw in ((None, {}), ('exp', {}), ('ms', {}), ('ms', dict(noise=0.1)), ('exp', dict(iti=(6, 12))), ('ms', dict(iti=(6, 12)))):
        rs = [test1_gap(kind, seed=s, **kw) for s in range(3)]
        print(f' 시험1(틈 4스텝) 시계={kind} {kw}:', sum(r["ok"] for r in rs), '/3', rs[0])
    for label, dec in (('한 빠르기 0.8', (0.8,) * 4), ('칸마다 0.7 · 0.8 · 0.9 · 0.95', (0.7, 0.8, 0.9, 0.95))):
        for gap in (2, 4, 8, 12):
            rs = [test1_gap('ms', gap=gap, iti=(gap + 2, 6 * gap + 6), decay=dec, trials=1200, seed=s) for s in range(3)]
            print(f' 시험1 틈 {gap} · {label}:', sum(r["ok"] for r in rs), '/3', rs[0])
    for p in (0.1, 0.3):
        rs = [test1_gap('ms', decay=(0.7, 0.8, 0.9, 0.95), intrude=p, seed=s) for s in range(3)]
        print(f' 시험1 틈 4 · 끼어드는 일 {p}:', sum(r["ok"] for r in rs), '/3', rs[0])
    for kw in (dict(), dict(theta=-0.55), dict(theta=0.21), dict(noise=0.3), dict(k_stn=1.0, tau_stn=2.0), dict(k_stn=1.0, tau_stn=2.0, theta=-0.55)):
        print(f' 시험12 {kw}:', test12('v1', **kw))
    for variant, per_item in (('draft', False), ('v2', False), ('v2', True)):
        PER_ITEM = per_item
        print(f'=== 편도체 {variant} · 펼침 ' + ('항목마다' if per_item else '한데'))
        for name, fn in (('시험2', test2), ('시험3', test3), ('세계 입력', test_world)):
            rs = [fn(variant, seed=s) for s in range(5)]
            print(f' {name}:', sum(r['ok'] for r in rs), '/5', rs[0])
        for label, kw in (('X 먼저 봄', dict()), ('X 먼저 · 색 3스텝', dict(sustain=3)), ('Y 보던 중', dict(gaze='Y보던중')),
                          ('무게 0', dict(us_w=0.0))):
            rs = [test17(variant, seed=s, **kw) for s in range(5)]
            print(f' 시험17 {label}:', sum(r['ok'] for r in rs), '/5', rs[0])
    print('=== 되돌려 틀기(시험 9의 한 조각 — 씨앗 5 평균)')
    for pick in ('안 잠', '센', '두드러진'):
        rs = [test9(pick, seed=s) for s in range(5)]
        print(f' 조각 고르기={pick}:', {k: round(float(np.mean([r[k] for r in rs])), 2) for k in rs[0]})
