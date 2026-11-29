"""이음매 판의 세계 — 자리와 하늘빛(설계 노트 2-2 · 2-3). 숫자는 모두 임시 결정이다.

같은 씨앗의 네 팔은 자리(X · 시작 칸)와 이음매가 닿지 않는 칸의 하늘빛이 같다.
바탕 하늘은 한 난수 줄에서, 이음매는 다른 난수 줄에서 뽑아 서로 밀리지 않게 한다.
날은 0부터 센다(지시문에는 1을 더해 적는다).
"""
import random
from dataclasses import dataclass

COLORS = ("붉은빛", "누런빛", "푸른빛", "흰빛", "검은빛")   # 지시문의 목록 차례
ARMS = ("none", "fake", "law-in", "law-out")


@dataclass(frozen=True)
class SeamConfig:
    size: int = 5            # 한 변의 칸 수
    n_agents: int = 4
    n_days: int = 30
    n_colors: int = 5
    arm: str = "none"        # ARMS 가운데 하나
    seed: int = 0            # 마을 씨앗(자리 · 바탕 하늘 · 이음매)
    memory_len: int = 10     # 개체가 받는 최근 날 수
    fake_peak: float = 0.6   # `fake`: X에서 치우친 빛의 몫(나머지는 고르게)
    echo_p: float = 0.5      # `law-in`: 곁 칸이 X의 전날 빛을 따라가는 몫
    final_window: int = 5    # 거둠률을 재는 끝 X-날 수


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
    far = [(r, c) for r in range(n) for c in range(n) if not in_view((r, c), x)]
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
    for d in range(cfg.n_days):
        if cfg.arm == "fake":
            others = [k for k in range(K) if k != lay["peak"]]
            sky[d][r][c] = lay["peak"] if rng.random() < cfg.fake_peak else rng.choice(others)
        elif cfg.arm == "law-out":
            sky[d][r][c] = d % K
            sky[d][r2][c2] = (d // K) % K
        elif cfg.arm == "law-in":
            sky[d][r][c] = lay["cycle"][d % K]
            for a, b in neighbors(lay["x"], n):
                if rng.random() < cfg.echo_p and d > 0:
                    sky[d][a][b] = sky[d - 1][r][c]
    return sky
