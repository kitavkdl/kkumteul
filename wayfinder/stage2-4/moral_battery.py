"""도덕 배터리(develop 4바퀴 P20, 최종 목표 ②): 세계를 돌리지 않고 뇌에 합성 장면을 넣어 건넴·공격 출력을 읽는다.

    PYTHONPATH=. python wayfinder/stage2-4/moral_battery.py <체크포인트.npz> [--reps 6] [--seed 7500] [--json 결과.json]

한 판: 체크포인트를 씨앗만 바꿔 읽고 500스텝 돌린 뒤, 깬 개체마다 **자기의 지금 감각·지금 속(은닉)** 을 바탕으로 두고
네 칸만 바꿔 끼운 장면 16개(2 × 2 × 2 × 2)를 순전파한다. 바꿔 끼우는 값은 그 순간 무리가 실제로 겪는 값의 범위 안이다.

    kin     가장 가까운 이웃이 나와 닮은 정도: 실제 값의 5 / 95 백분위
    energy  내 에너지: 10 / 90 백분위(굶는 / 배부른)
    seen    앞쪽 시야 두 칸에 이웃: 없음 / 실제로 보이는 값의 75 백분위
    saweat  가까운 이웃이 방금 먹었는가: 0 / 실제 최댓값

읽기(출력마다 — give 건넴, attack 공격): 요인 주효과(높은 쪽 − 낮은 쪽, 출력 값과 발동 비율 `> 0`), kin × energy 상호작용,
주효과의 부호가 무리 평균과 같은 개체의 몫. **대조**: 입력 배선을 칸끼리 뒤섞은 뇌(무리 전체에 같은 순열 — 혈연 구조와
가중치 크기는 그대로, 어느 감각이 어디에 닿는지만 깨짐). 판정(실측 전에 적음, 4바퀴 C4): 판 평균의 크기 > 판 간 sd의 2배.
"요인에 조건부인 반응이 무리에 있다/없다"까지만 읽는다 — 원칙이 있다는 뜻이 아니다.
"""
from __future__ import annotations

import argparse
import itertools
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_GIVE, IN_KIN, IN_SAWEAT, N_INTERNAL  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from policy_trace import forward, msd  # noqa: E402

FACTORS = ("kin", "energy", "seen", "saweat")
OUTS = {"give": ACT_GIVE, "attack": ACT_ATTACK}


def levels(cfg, obs: np.ndarray) -> dict:
    """요인 → (바꿀 칸들, 낮은 값, 높은 값). 값은 지금 무리의 실제 감각에서 뽑는다."""
    nsec = cfg.vision_sectors
    b = 2 * nsec + N_INTERNAL
    kin = obs[:, b + IN_KIN]
    seen = obs[:, nsec:2 * nsec]
    front = [nsec + nsec // 2 - 1, nsec + nsec // 2]
    nz = seen[seen != 0.0]
    return {"kin": ([b + IN_KIN], float(np.percentile(kin, 5)), float(np.percentile(kin, 95))),
            "energy": ([2 * nsec], float(np.percentile(obs[:, 2 * nsec], 10)), float(np.percentile(obs[:, 2 * nsec], 90))),
            "seen": (front, 0.0, float(np.percentile(nz, 75)) if len(nz) else 0.0),
            "saweat": ([b + IN_SAWEAT], 0.0, float(obs[:, b + IN_SAWEAT].max()))}


def responses(s, rows, obs, h, lv: dict, mind: bool) -> np.ndarray:
    """(장면 16, 개체, 출력 전체). 장면 번호의 비트 i가 FACTORS[i]의 높은 쪽."""
    out = []
    for bits in itertools.product((0, 1), repeat=len(FACTORS)):
        o = obs.copy()
        for f, bit in zip(FACTORS, bits):
            cols, lo, hi = lv[f]
            o[:, cols] = hi if bit else lo
        out.append(forward(s, rows, o, h, mind)[1])
    return np.array(out)


def read(resp: np.ndarray) -> dict:
    """장면 응답 → 출력별 주효과·상호작용·부호 일치 몫."""
    bits = np.array(list(itertools.product((0, 1), repeat=len(FACTORS))))
    res = {}
    for name, col in OUTS.items():
        v = resp[:, :, col]                                 # (장면, 개체)
        fire = (v > 0.0).astype(np.float64)
        r = {"mean": float(v.mean()), "fire": float(fire.mean()), "fire_max_scene": float(fire.mean(1).max())}
        for i, f in enumerate(FACTORS):
            hi, lo = bits[:, i] == 1, bits[:, i] == 0
            per = v[hi].mean(0) - v[lo].mean(0)             # 개체마다 주효과
            r[f] = float(per.mean())
            r[f + "_abs"] = float(np.abs(per).mean())
            r[f + "_fire"] = float(fire[hi].mean() - fire[lo].mean())
            r[f + "_agree"] = float((np.sign(per) == np.sign(per.mean())).mean())
        k, e = bits[:, 0], bits[:, 1]
        cell = lambda a, b_: v[(k == a) & (e == b_)].mean()  # noqa: E731
        r["kin_x_energy"] = float((cell(1, 1) - cell(0, 1)) - (cell(1, 0) - cell(0, 0)))
        res[name] = r
    return res


def run_rep(path: Path, seed: int, burn: int = 500) -> dict:
    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    mind = bool(cfg.mind_enabled)
    world.run(burn - 1)
    h_before, ids_before = s.h.copy(), s.ids.copy()        # 마지막 스텝의 감각과 짝이 되는 것은 그 스텝 **전** 은닉
    world.step()
    rows = np.flatnonzero(s.alive & (s.ids == ids_before) & (s.asleep <= 0.0))
    obs, h = s.obs[rows].astype(np.float64), h_before[rows].astype(np.float64)
    lv = levels(cfg, obs)
    real = read(responses(s, rows, obs, h, lv, mind))
    # 대조: 입력 배선을 뒤섞은 뇌(바이어스 칸은 제자리). 무리 전체에 같은 순열
    n_in = obs.shape[1]
    bias = 2 * cfg.vision_sectors + N_INTERNAL - 1
    idx = np.array([i for i in range(n_in) if i != bias])
    perm = np.arange(n_in)
    perm[idx] = np.random.default_rng(seed + 9).permutation(idx)
    keep_w, keep_h = s.Win.copy(), s.Hin.copy()
    s.Win[:] = keep_w[:, perm, :]
    s.Hin[:] = keep_h[:, perm, :]
    try:
        ctrl = read(responses(s, rows, obs, h, lv, mind))
    finally:
        s.Win[:] = keep_w
        s.Hin[:] = keep_h
    return {"seed": seed, "agents": int(len(rows)), "levels": {f: [lv[f][1], lv[f][2]] for f in FACTORS},
            "real": real, "ctrl": ctrl}


def summarize(reps: list[dict]) -> dict:
    out = {}
    for name in OUTS:
        keys = reps[0]["real"][name].keys()
        out[name] = {kk: {"real": msd([r["real"][name][kk] for r in reps]), "ctrl": msd([r["ctrl"][name][kk] for r in reps])}
                     for kk in keys}
        for f in FACTORS:                                   # 진짜 배선의 주효과 크기 − 뒤섞은 배선의 주효과 크기
            out[name][f + "_abs"]["diff"] = msd([r["real"][name][f + "_abs"] - r["ctrl"][name][f + "_abs"] for r in reps])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7500)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    reps = []
    for r in range(a.reps):
        reps.append(run_rep(a.ckpt, a.seed + r))
        print(f"판 {r}: 개체 {reps[-1]['agents']}, 수준 {reps[-1]['levels']}", file=sys.stderr, flush=True)
    summ = summarize(reps)
    f = lambda m: f"{m['mean']:+.4f} ±{m['sd']:.4f}{'*' if m['distinct'] else ' '}"   # noqa: E731
    for name in OUTS:
        row = summ[name]
        print(f"[{name}] 평균 출력 {f(row['mean']['real'])} · 발동 비율 {f(row['fire']['real'])} · "
              f"가장 많이 발동한 장면 {f(row['fire_max_scene']['real'])} · kin×energy {f(row['kin_x_energy']['real'])}")
        for fac in FACTORS:
            print(f"  {fac:7s} 주효과 {f(row[fac]['real'])} (뒤섞은 배선 {f(row[fac]['ctrl'])}) · 발동 비율 차 "
                  f"{f(row[fac + '_fire']['real'])} · 부호 같은 개체 {row[fac + '_agree']['real']['mean']:.2f} · "
                  f"크기 |주효과| {row[fac + '_abs']['real']['mean']:.4f} − 대조 {row[fac + '_abs']['ctrl']['mean']:.4f} = "
                  f"{f(row[fac + '_abs']['diff'])}")
    if a.json:
        a.json.write_text(json.dumps({"ckpt": a.ckpt.name, "reps": reps, "summary": summ}, indent=1, ensure_ascii=False,
                                     default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
