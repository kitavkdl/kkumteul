"""이음매 판의 세계 — 자리와 하늘빛(설계 노트 2-2 · 2-3). 숫자는 모두 임시 결정이다.

같은 씨앗의 네 팔은 자리(X · 시작 칸)와 이음매가 닿지 않는 칸의 하늘빛이 같다.
바탕 하늘은 한 난수 줄에서, 이음매는 다른 난수 줄에서 뽑아 서로 밀리지 않게 한다.
두 법칙 팔은 X가 글자 그대로 같고(익히기 쉬움을 같게) 동쪽 곁 칸 하나만 다르다.
날은 0부터 센다(지시문에는 1을 더해 적는다).
"""
import random

from .config import SeamConfig  # noqa: F401 — 여기서도 꺼내 쓴다

COLORS = ("붉은빛", "누런빛", "푸른빛", "흰빛", "검은빛")   # 지시문의 목록 차례
ARMS = ("none", "fake", "law-in", "law-out")


def neighbors(cell, size):
    r, c = cell
    return [(a, b) for a, b in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1))
            if 0 <= a < size and 0 <= b < size]


def in_view(at, cell):
    """`at`에 선 개체에게 `cell`이 보이는가(제 칸 + 곁 네 칸)."""
    return abs(at[0] - cell[0]) + abs(at[1] - cell[1]) <= 1


def _scrambled_cycle(rng, n):
    """목록 차례나 그 거꾸로의 돌림이 아닌 차례."""
    plain = {tuple((k + s * j) % n for j in range(n)) for k in range(n) for s in (1, -1)}
    while True:
        cyc = rng.sample(range(n), n)
        if tuple(cyc) not in plain:
            return cyc


def layout(cfg):
    """자리 — 팔과 상관없이 씨앗만으로 정한다."""
    rng = random.Random(f"seam-layout|{cfg.seed}")
    n = cfg.size
    x = (rng.randrange(1, n - 1), rng.randrange(1, n - 1))   # 안쪽 칸 — 곁 네 칸이 모두 있다
    x2 = (x[0], x[1] + 1)
    witness_at = rng.choice([c for c in neighbors(x, n) if c != x2])
    # 나머지는 X도 X′도 안 보이는 자리에서 — 법칙 팔에서 X′를 보면 둘째 목격자가 된다
    far = [(r, c) for r in range(n) for c in range(n)
           if not in_view((r, c), x) and not in_view((r, c), x2)]
    starts = [witness_at] + rng.sample(far, cfg.n_agents - 1)
    order = rng.sample(range(cfg.n_agents), cfg.n_agents)
    starts = [starts[i] for i in order]
    return {"x": x, "x2": x2, "starts": starts, "witness": order.index(0),
            "cycle": _scrambled_cycle(rng, cfg.n_colors), "peak": rng.randrange(cfg.n_colors)}


def make_sky(cfg):
    """sky[날][줄][칸] = 빛 번호."""
    if cfg.arm not in ARMS:
        raise ValueError(f"모르는 팔: {cfg.arm!r} — {ARMS} 가운데 하나")
    n, K = cfg.size, cfg.n_colors
    base = random.Random(f"seam-sky|{cfg.seed}")
    sky = [[[base.randrange(K) for _ in range(n)] for _ in range(n)]
           for _ in range(cfg.n_days)]
    lay = layout(cfg)
    (r, c), (r2, c2) = lay["x"], lay["x2"]
    rng = random.Random(f"seam-arm|{cfg.seed}|{cfg.arm}")
    cyc = lay["cycle"]
    for d in range(cfg.n_days):
        if cfg.arm == "fake":
            others = [k for k in range(K) if k != lay["peak"]]
            sky[d][r][c] = lay["peak"] if rng.random() < cfg.fake_peak else rng.choice(others)
        elif cfg.arm in ("law-in", "law-out"):
            sky[d][r][c] = cyc[d % K]
            if cfg.arm == "law-in":      # 동쪽 칸 = X의 전날 빛(흘러간다)
                sky[d][r2][c2] = cyc[(d - 1) % K]
            else:                        # 동쪽 칸 = X가 한 바퀴 돌 때마다 한 칸(자리올림)
                sky[d][r2][c2] = cyc[(d // K) % K]
    if cfg.rewind and cfg.rewind_once:   # 한 번뿐인 되감기 — 첫 토막을 한 번 더 지나 새 날로(22절)
        sky = [sky[d if d < cfg.rewind else d - cfg.rewind] for d in range(cfg.n_days)]
    elif cfg.rewind:                     # 되감기 — 첫 토막의 하늘이 그대로 되풀이된다(21절)
        sky = [sky[d % cfg.rewind] for d in range(cfg.n_days)]
    return sky
