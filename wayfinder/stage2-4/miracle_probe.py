"""기적 판별 시제품(develop 3바퀴 P40, 최종 목표 ③의 첫 계단): 진화 없이 지금 무리의 "첫 반응"만 잰다.

    PYTHONPATH=. python wayfinder/stage2-4/miracle_probe.py <체크포인트.npz> [--reps 6] [--seed 7000] [--json 결과.json]

이 세계에서 먹이 쪽 사건(사라짐·생김)은 자연 과정(무작위로 남, 남이 먹음)이 똑같은 감각 순서를 이미 만든다. 자연 과정이
흉내 낼 수 없는 법칙은 개체 수준의 보존뿐이다: **에너지는 먹어야 는다.** 그래서 스텝 사이에 두 단서를 따로 심는다(2 × 2, 무작위 배정).

    C  아무것도 안 함
    M  에너지만 +e(끼니 신호 없음) — 기적 ①: 먹지 않았는데 에너지가 생김(명시적 주입, 장부 L_INJECT)
    F  끼니 신호만 1(에너지 그대로) — 기적 ②: 먹었는데 에너지가 안 생김
    N  둘 다 — 감각으로는 자연 끼니와 같다

뇌는 에너지(내부 입력 0)와 끼니 신호(내부 입력 5)를 모두 받고 호르몬(mind_update)도 두 값에서 나오므로 심은 값은 자연 끼니와
같은 길로 들어간다. 다만 자연 끼니와 달리 눈앞의 먹이가 사라지지 않고 맛 기억·끼니 계수는 안 바뀐다(한계).

읽기: 사건 뒤 H스텝 평균 행동(속력·|회전 출력|·순이동 거리)을 팔마다 내고, 판(씨앗)마다
    MvC = M − C                 기적 ①이 감각에 들어오는가
    FvC = F − C                 기적 ②가 감각에 들어오는가
    MvN = M − N                 기적 ①을 자연 끼니와 다르게 대하는가(끼니 신호 주효과가 섞여 있어 뻔할 수 있다)
    I   = (N − M) − (F − C)     상호작용: 두 단서가 "같이 오는지"에 반응이 달린 몫(더하기로 설명 안 되는 몫)
판정(실측 전에 적음, `sessions/develop/kkumteul-communication.md` 3바퀴): 판 평균 차의 크기가 판 간 sd의 2배를 넘으면 "구별함".
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import ACT_REPRO, ACT_THRUST, ACT_TURN  # noqa: E402

ARMS = ("C", "M", "F", "N")
HORIZONS = (1, 5, 20, 50)
MEASURES = ("speed", "absturn", "thrust", "disp", "repro")
PRIMARY = ("speed", "absturn", "disp")      # 판정에 쓰는 셋(적힌 기준의 속도·방향 바꿈·재탐색)
PRIMARY_H = 20


def _wrap(d, size):
    return d - size * np.round(d / size)


def run_rep(path: Path, seed: int, rounds: int = 10, gap: int = 150, e_add: float = 1.0, frac: float = 0.4,
            burn: int = 200) -> dict:
    """한 판: 체크포인트를 씨앗만 바꿔 읽고, gap 스텝마다 깬 개체의 frac을 네 팔로 무작위 배정해 심고 50스텝을 본다."""
    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    rng = np.random.default_rng(seed)
    win = max(HORIZONS)
    assert gap > win
    world.run(burn)
    # 팔 × 지평 × 측정의 합과 개체 수
    tot = {a: {h: {m: 0.0 for m in MEASURES} for h in HORIZONS} for a in ARMS}
    cnt = {a: {h: 0 for h in HORIZONS} for a in ARMS}
    n_events, e_seen = 0, []
    for _ in range(rounds):
        world.run(gap - win)
        cand = np.flatnonzero(s.alive & (s.asleep <= 0.0) & (s.energy > 0.0) & (s.energy + e_add <= cfg.e_max)
                              & (s.ate == 0.0))
        rng.shuffle(cand)
        per = int(len(cand) * frac) // 4
        if per < 5:
            continue
        arms = cand[:4 * per].reshape(4, per)
        ids = s.ids[arms].copy()
        e_seen.append(float(s.energy[arms].mean()))
        for a in (1, 3):                               # M, N: 에너지 주입(명시적 주입 — 장부에 적는다)
            s.energy[arms[a]] += e_add
            s.ledger[k.L_INJECT] += e_add * per
        for a in (2, 3):                               # F, N: 끼니 신호(다음 스텝 감각이 읽고 eat 커널이 지운다)
            s.ate[arms[a]] = 1.0
        n_events += per
        x0, y0 = s.x[arms].copy(), s.y[arms].copy()
        valid = np.ones(arms.shape, dtype=bool)
        acc = {m: np.zeros(arms.shape) for m in MEASURES if m != "disp"}
        for w in range(1, win + 1):
            world.step()
            valid &= s.alive[arms] & (s.ids[arms] == ids)
            acc["speed"] += np.hypot(s.vx[arms], s.vy[arms])
            acc["absturn"] += np.abs(s.act[arms, ACT_TURN])
            acc["thrust"] += s.act[arms, ACT_THRUST]
            acc["repro"] += (s.act[arms, ACT_REPRO] > 0.0)
            if w in HORIZONS:
                disp = np.hypot(_wrap(s.x[arms] - x0, cfg.world_w), _wrap(s.y[arms] - y0, cfg.world_h))
                for ai, a in enumerate(ARMS):
                    v = valid[ai]
                    cnt[a][w] += int(v.sum())
                    for m in MEASURES:
                        val = disp[ai] if m == "disp" else acc[m][ai] / w
                        tot[a][w][m] += float(val[v].sum())
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    mean = {a: {h: {m: (tot[a][h][m] / cnt[a][h] if cnt[a][h] else None) for m in MEASURES} for h in HORIZONS}
            for a in ARMS}
    return {"seed": seed, "events_per_arm": n_events, "energy_mean_at_event": float(np.mean(e_seen)) if e_seen else None,
            "e_add": e_add, "e_max": float(cfg.e_max), "mean": mean, "n": cnt,
            "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0}


def contrasts(rep: dict, h: int, m: str) -> dict:
    v = {a: rep["mean"][a][h][m] for a in ARMS}
    return {"MvC": v["M"] - v["C"], "FvC": v["F"] - v["C"], "NvC": v["N"] - v["C"], "MvN": v["M"] - v["N"],
            "I": (v["N"] - v["M"]) - (v["F"] - v["C"]), "C": v["C"]}


def summarize(reps: list[dict]) -> dict:
    """판 사이 평균·sd와 "크기 > 2 × sd" 판정. C는 대조 팔의 값(크기 가늠용)."""
    out = {}
    for h in HORIZONS:
        for m in MEASURES:
            cs = [contrasts(r, h, m) for r in reps]
            row = {}
            for key in ("MvC", "FvC", "NvC", "MvN", "I", "C"):
                x = np.array([c[key] for c in cs], dtype=float)
                sd = float(x.std(ddof=1)) if len(x) > 1 else math.nan
                row[key] = {"mean": float(x.mean()), "sd": sd,
                            "distinct": bool(len(x) > 1 and abs(x.mean()) > 2.0 * sd), "per_rep": x.tolist()}
            out[f"{m}@{h}"] = row
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7000)
    ap.add_argument("--rounds", type=int, default=10)
    ap.add_argument("--e", type=float, default=1.0, help="심는 에너지(기본 = 먹이 한 알)")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    reps = []
    for r in range(a.reps):
        rep = run_rep(a.ckpt, a.seed + r, rounds=a.rounds, e_add=a.e)
        if rep["events_per_arm"] == 0:      # 깬 개체가 너무 적어 한 번도 못 심은 판(팔 평균이 없다)
            print(f"판 {r}: 심을 개체가 모자라 건너뜀", file=sys.stderr, flush=True)
            continue
        reps.append(rep)
        print(f"판 {r}: 팔당 사건 {rep['events_per_arm']}, 사건 때 평균 에너지 {rep['energy_mean_at_event']:.3f}, "
              f"장부 상대 잔차 {rep['ledger_rel']:.2e}", file=sys.stderr, flush=True)
    summ = summarize(reps)
    out = {"ckpt": str(a.ckpt.name), "reps": reps, "summary": summ, "primary": [f"{m}@{PRIMARY_H}" for m in PRIMARY]}
    text = json.dumps(out, indent=1, ensure_ascii=False, default=float)
    if a.json:
        a.json.write_text(text)
    print(f"{'측정@지평':14s} {'대조 C':>9s} | " + " | ".join(f"{c:>22s}" for c in ("MvC", "FvC", "MvN", "I")))
    for key, row in summ.items():
        mark = "*" if key in out["primary"] else " "
        cells = " | ".join(f"{row[c]['mean']:+.4f} ±sd {row[c]['sd']:.4f} {'구별' if row[c]['distinct'] else '    '}"
                           for c in ("MvC", "FvC", "MvN", "I"))
        print(f"{mark}{key:13s} {row['C']['mean']:9.4f} | {cells}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
