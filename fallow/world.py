"""먹이터 넷이 고리로 놓인 작은 세계와 표로 배우는 개체. 여러 무리를 한꺼번에 돌린다(무리끼리 섞이지 않음)."""
from dataclasses import dataclass
import numpy as np

EAT, LEFT, RIGHT, PUNISH, SPEAK, REST = range(6)
A = 6
# 말 칸: 누가 · 어디 · 무엇 · 언제 · 어떻게 · 왜. 0은 늘 "비움".
WHO, WHERE, WHAT, WHEN, HOW, WHY = range(6)
W_EAT, W_PUNISH, W_SPEAK = 1, 2, 3


@dataclass
class Config:
    groups: int = 12
    n: int = 12
    life: int = 4000          # 한 생애(스텝). 나이가 엇갈려 life 스텝마다 전원이 바뀐다
    scaffold_lives: int = 4   # 깔아 주는 기간(생애 단위)
    after_lives: int = 5      # 걷어낸 뒤 보는 기간
    seed: int = 0
    # 먹이터
    bite: float = 0.02
    r_hi: float = 0.05
    r_lo: float = 0.01
    seed_at: float = 0.55     # 가장 무성한 먹이터가 이보다 높아야 모두 잘 자란다
    # 몸
    metab: float = 0.02
    cap: float = 60.0
    birth: float = 30.0
    move_cost: float = 0.02
    hurt: float = 1.0         # 벌 받는 쪽이 잃는 것
    pun_cost: float = 0.3     # 벌하는 쪽이 치르는 값
    # 보고 듣기
    radius: int = 1
    memory: int = 10          # 표식 · 목격 · 들은 말이 남는 스텝
    # 배우기: SARSA(λ). 보상은 자기 평소 보상과의 차이로 매긴다(안 해 본 행동이 덮어놓고 나빠 보이지 않게)
    alpha: float = 0.05
    gamma: float = 0.9
    lam: float = 0.8
    eps0: float = 0.3
    eps1: float = 0.02
    tau: float = 0.1          # 고를 때의 흔들림(값이 비슷하면 번갈아 해 본다)
    base: float = 0.01        # 평소 보상을 따라가는 속도
    # 깔아 주는 것
    mark: bool = True
    pun_reward: float = 4.0
    pun_rule: str = "rare"    # rare: 자기가 본 남들이 잘 안 먹는 곳에서 먹은 이를 벌할 때만 / flat: 벌이면 무조건
    # 팔
    can_punish: bool = True
    voice: str = "on"         # on / off / shuffle
    dislike: float = 0.0      # 미리 정한 변형: 타고난 임의의 싫음(본 결과가 음성일 때만)


class World:
    def __init__(self, c: Config):
        self.c = c
        self.rng = np.random.default_rng(c.seed)
        G, N = c.groups, c.n
        self.G, self.N, self.M = G, N, G * N
        self.g = np.repeat(np.arange(G), N)
        self.me = np.tile(np.arange(N), G)
        # 상태 특징 묶음(각각 하나만 켜짐)
        sizes = [12, 6, 20, 81, 20, 3, 4, 4, 9]
        self.off = np.concatenate([[0], np.cumsum(sizes)[:-1]])
        self.F = int(sum(sizes))
        # 말 칸 표: 칸마다 [마지막 목격의 그 칸 값, 말할 값]
        self.opt = np.array([N + 1, 5, 4, 3, 4, 4])
        self.ctx = np.array([N + 1, 5, 4, 3, 4, 4])
        self.voff = self.F * A + np.concatenate([[0], np.cumsum(self.opt * self.ctx)[:-1]])
        self.D = int(self.F * A + (self.opt * self.ctx).sum())   # 마지막 칸 D는 늘 0인 빈 자리
        M = self.M
        self.w = np.zeros((M, self.D + 1), np.float32)
        self.e = np.zeros((M, self.D + 1), np.float32)
        self.S = np.full((G, 4), 0.8)
        self.pos = self.rng.integers(0, 4, M)
        self.age = np.tile(np.arange(N) * c.life // N, G)
        self.energy = np.full(M, c.birth)
        self.mark = np.zeros(M, int)             # 0 없음, 1..4 먹은 곳
        self.mark_t = np.full(M, -10**6)
        self.seen = np.zeros((M, N), int)
        self.seen_t = np.full((M, N), -10**6)
        self.crowd = np.full((M, 4), 0.25)       # 자기가 본 남들의 먹이터별 몫
        self.heard = np.zeros((M, 6), int)
        self.heard_t = np.full(M, -10**6)
        self.wit = np.zeros((M, 3), int)         # 마지막 목격: 누가 · 어디 · 무엇
        self.wit_t = np.full(M, -10**6)
        self.taste = self._taste(M)
        self.gen = np.zeros(M, int)
        self.t = 0
        self.last = None
        self.rbar = np.zeros(M)
        self.ledger = dict(born=float(self.energy.sum()), eaten=0.0, spent=0.0, lost=0.0)

    def _taste(self, m):
        return self.c.dislike * self.rng.random((m, 4))

    # --- 보기 ---
    def observe(self, scaffold):
        c, G, N, M, t = self.c, self.G, self.N, self.M, self.t
        P = self.pos.reshape(G, N)
        d = np.abs(P[:, :, None] - P[:, None, :])
        near = np.minimum(d, 4 - d) <= c.radius
        near[:, np.arange(N), np.arange(N)] = False
        self.near = near.reshape(M, N)
        r = self.rng.random((M, N)) * self.near
        self.focal = np.where(self.near.any(1), r.argmax(1), -1)
        fj = self.g * N + np.maximum(self.focal, 0)
        live = np.where(t - self.mark_t <= c.memory, self.mark, 0)
        if scaffold and c.mark:
            m = live[fj]
        else:   # 직접 본 것만 안다. 이미 벌 받아 지워진 표식은 보이지 않는다
            idx = (np.arange(M), np.maximum(self.focal, 0))
            m = np.where((t - self.seen_t[idx] <= c.memory) & (self.seen[idx] == live[fj]), self.seen[idx], 0)
        self.fmark = np.where(self.focal < 0, 0, m)
        self.live = live
        b = np.digitize(self.S, (0.3, 0.65))
        g, p = self.g, self.pos
        on = t - self.heard_t <= c.memory
        h = self.heard * on[:, None]
        rel = np.where(h[:, 0] == 0, 0, np.where(h[:, 0] - 1 == self.focal, 1,
              np.where(h[:, 0] - 1 == self.me, 2, 3)))
        f = np.stack([
            p * 3 + b[g, p],
            np.where(self.focal < 0, 0, self.fmark + 1),
            live * 4 + p,
            np.where(on, p * 20 + h[:, WHERE] * 4 + h[:, WHAT], 80),
            rel * 5 + h[:, WHERE],
            h[:, WHEN], h[:, HOW], h[:, WHY],
            b[g, (p - 1) % 4] * 3 + b[g, (p + 1) % 4]], 1)
        return f + self.off

    # --- 고르기 ---
    def choose(self, f):
        c, M = self.c, self.M
        rows = np.arange(M)
        q = self.w[rows[:, None, None], f[:, :, None] * A + np.arange(A)].sum(1)
        ok = np.ones((M, A), bool)
        ok[:, PUNISH] = c.can_punish & (self.focal >= 0)
        ok[:, SPEAK] = c.voice != "off"
        eps = np.maximum(c.eps1, c.eps0 * (1 - self.age / (0.25 * c.life)))
        noise = self.rng.random((M, A))
        gum = -np.log(-np.log(self.rng.random((M, A)) + 1e-12) + 1e-12)
        a = np.where(ok, q + c.tau * gum, -np.inf).argmax(1)
        ex = self.rng.random(M) < eps
        a = np.where(ex, np.where(ok, noise, -1).argmax(1), a)
        idx = np.full((M, f.shape[1] + 6), self.D)
        idx[:, :f.shape[1]] = f * A + a[:, None]
        msg = np.zeros((M, 6), int)
        s = np.nonzero(a == SPEAK)[0]
        if len(s):
            old = self.t - self.wit_t[s]
            when = np.where(self.wit_t[s] < 0, 0, np.where(old <= 1, 1, 2))
            cx = np.column_stack([self.wit[s], when, self.wit[s, 2], self.wit[s, 2]])
            for k in range(6):
                base = self.voff[k] + cx[:, k] * self.opt[k]
                v = self.w[s[:, None], base[:, None] + np.arange(self.opt[k])]
                z = self.rng.random(v.shape)
                o = np.where(self.rng.random(len(s)) < eps[s], z.argmax(1), (v + 1e-4 * z).argmax(1))
                msg[s, k] = o
                idx[s, f.shape[1] + k] = base + o
        qa = self.w[rows[:, None], idx].sum(1)
        return a, msg, idx, q, qa

    # --- 배우기 ---
    def learn(self, idx, qa):
        c = self.c
        rows = np.arange(self.M)[:, None]
        if self.last is not None:
            qp, r, dead = self.last
            delta = (r - self.rbar + c.gamma * qa - qp) * ~dead
            self.rbar += c.base * (r - self.rbar) * ~dead
            self.w += (c.alpha * delta).astype(np.float32)[:, None] * self.e
            self.w[:, -1] = 0
        self.e *= c.gamma * c.lam
        self.e[rows, idx] = 1
        self.e[:, -1] = 0

    def step(self, scaffold=True, script=None, announce=None, learn=True, pay=None):
        """script[M]: 이번 스텝에 각본이 벌할 확률(표식별 [G,5]). announce[G,6]: 모두에게 들리는 각본 말.
        pay[G,5]: 양성 대조용 — 이 표식을 벌하면 주는 보상."""
        c, G, N, M, g, t = self.c, self.G, self.N, self.M, self.g, self.t
        f = self.observe(scaffold)
        a, msg, idx, q, qa = self.choose(f)
        if learn:
            self.learn(idx, qa)
        rows = np.arange(M)
        ev = dict(a=a, msg=msg, q=q, pos=self.pos.copy(), focal=self.focal.copy(), fmark=self.fmark.copy(),
                  live=self.live.copy(), heard=np.where((t - self.heard_t <= c.memory)[:, None], self.heard, 0))
        r = np.zeros(M)
        e0 = self.energy.copy()
        # 벌
        hit = np.zeros(M, bool)
        i = np.nonzero(a == PUNISH)[0]
        j = g[i] * N + self.focal[i]
        hit[j] = True
        r[i] -= c.pun_cost
        r_in = np.zeros(M)                        # 내적 보상: 에너지가 아니다
        fm = self.fmark[i]
        if scaffold and c.pun_reward:
            if c.pun_rule == "flat":
                r_in[i] += c.pun_reward
            else:
                r_in[i] += c.pun_reward * np.clip(1 - 4 * self.crowd[i, np.maximum(fm - 1, 0)], 0, 1) * (fm > 0)
        if pay is not None:
            r_in[i] += pay[g[i], fm]
        if script is not None:
            hit |= self.rng.random(M) < script[g, self.live] * (self.live > 0)
        r[hit] -= c.hurt
        ev["hit"] = hit
        # 옮기기
        self.pos = (self.pos + (a == RIGHT) - (a == LEFT)) % 4
        r[(a == LEFT) | (a == RIGHT)] -= c.move_cost
        self.ledger["spent"] -= float(r.sum())
        # 먹기: 같은 먹이터에서 함께 먹으면 뜯긴 만큼 준다
        ate = a == EAT
        k = np.zeros((G, 4))
        np.add.at(k, (g[ate], self.pos[ate]), 1)
        got = np.where(ate, self.S[g, self.pos], 0.0)
        r += got
        self.ledger["eaten"] += float(got.sum())
        self.S *= (1 - c.bite) ** k
        rate = c.r_lo + (c.r_hi - c.r_lo) / (1 + np.exp(-(self.S.max(1) - c.seed_at) / 0.03))
        self.S += rate[:, None] * (1 - self.S)
        # 표식: 벌 받으면 지워지고, 이번에 먹었으면 새로 찍힌다
        self.mark[hit] = 0
        self.mark[ate] = self.pos[ate] + 1
        self.mark_t[ate] = t
        # 목격
        near = self.near
        ab = ate.reshape(G, N)[g]
        see = near & ab
        mk = self.mark.reshape(G, N)[g]
        n4 = np.stack([(see & (mk == q + 1)).sum(1) for q in range(4)], 1)
        tot = n4.sum(1, keepdims=True)
        keep = 0.99 ** tot
        self.crowd = self.crowd * keep + (1 - keep) * n4 / np.maximum(tot, 1)
        self.seen = np.where(see, mk, self.seen)
        self.seen_t = np.where(see, t, self.seen_t)
        what = np.select([ate, a == PUNISH, a == SPEAK], [W_EAT, W_PUNISH, W_SPEAK], 0)
        z = self.rng.random((M, N)) * (near & (what > 0).reshape(G, N)[g])
        some = z.max(1) > 0
        w = z.argmax(1)
        wj = g * N + w
        self.wit[some] = np.column_stack([w + 1, ev["pos"][wj] + 1, what[wj]])[some]
        self.wit_t[some] = t
        # 말: 반경 안에서만 들린다. 여럿이면 하나만 듣는다
        src = np.full(M, -1)
        if c.voice != "off" and announce is None:
            z = self.rng.random((M, N)) * (near & (a == SPEAK).reshape(G, N)[g])
            hear = z.max(1) > 0
            src[hear] = z.argmax(1)[hear]
            said = msg[g * N + np.maximum(src, 0)]
            if c.voice == "shuffle" and hear.any():     # 내용만 다른 무리 말과 뒤섞는다
                said[hear] = said[self.rng.permutation(np.nonzero(hear)[0])]
            self.heard[hear] = said[hear]
            self.heard_t[hear] = t
        elif announce is not None:
            self.heard[:] = announce[g]
            self.heard_t[:] = t
        ev["src"] = src
        # 몸
        self.energy = self.energy + r - c.metab
        self.ledger["spent"] += c.metab * M
        over = np.maximum(self.energy - c.cap, 0)
        self.energy -= over
        self.ledger["lost"] += float(over.sum())
        self.age += 1
        starved = self.energy <= 0
        dead = starved | (self.age >= c.life)
        ev.update(dead=dead, starved=starved, got=got)
        r_taste = np.where(ate, self.taste[rows, self.pos], 0.0)
        self.last = (qa, r + r_in - r_taste, dead)
        if dead.any():
            self._rebirth(np.nonzero(dead)[0])
        self.t += 1
        return ev

    def _rebirth(self, d):
        """빈 머리로 다시 태어난다. 물려받는 것이 없다."""
        c = self.c
        self.ledger["lost"] += float(self.energy[d].sum())
        self.ledger["born"] += c.birth * len(d)
        self.energy[d] = c.birth
        self.w[d] = 0
        self.e[d] = 0
        self.rbar[d] = 0
        self.age[d] = 0
        self.gen[d] += 1
        self.pos[d] = self.rng.integers(0, 4, len(d))
        self.mark[d] = 0
        self.mark_t[d] = self.heard_t[d] = self.wit_t[d] = -10**6
        self.seen_t[d] = -10**6
        self.wit[d] = 0
        self.crowd[d] = 0.25
        self.taste[d] = self._taste(len(d))
        # 남들이 이 번호에 대해 가진 목격도 지운다(다른 개체다)
        self.seen_t.reshape(self.G, self.N, self.N)[self.g[d], :, self.me[d]] = -10**6
