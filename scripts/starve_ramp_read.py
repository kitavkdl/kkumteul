"""굶음 기간 줄이기 판(runs/wk/starve-1208)의 기록만 읽는다(새 판 없음 · 읽기 전용).

    NUMBA_DISABLE_JIT=1 python scripts/starve_ramp_read.py <판 폴더 starve-1208> [--base-step 91940000]

① 4년 단계 평평 구간(3,000스텝 뒤)의 줄임(ramp-s1) 대 대조(ctl): 한 생애 먹은 에너지 · 스텝당 먹는 양 · 배움 켬 끔별 굶음 몫 ·
   끝 저장의 에너지 바닥 몫(상한 대비).
② 2년 단계(ramp-s2) 무너짐: 500스텝 창별 출생 · 임신 · 유산 · 젖 · 죽음 원인 · 나이 칸.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from kkumteul import events
from kkumteul import kernels as k
from kkumteul.rng import S_LEARN_OFF, u01

STEP_YEAR = 12000 / 85.0     # max_age / LIFE_YEARS
BUCKETS = [(0, 1, "0~1세"), (1, 15, "1~15세"), (15, 45, "15~45세"), (45, 999, "45세~")]
CAUSES = {k.DEATH_STARVE: "굶음"}


def stats(run: Path) -> list[dict]:
    return [json.loads(l) for l in open(run / "stats.jsonl") if l.strip()]


def deaths(run: Path, seed: int, frac: float) -> np.ndarray:
    cfg = json.loads((run / "config.json").read_text())
    d = events.load(run, "deaths", cfg.get("event_segment_steps", 2000000), 0, 1 << 30)
    off = np.array([u01(seed, S_LEARN_OFF, int(i), 0) < frac for i in d["id"]], dtype=bool)
    out = np.zeros(len(d), dtype=[("step", "<i8"), ("cause", "<i4"), ("age", "<i4"), ("eaten", "<f4"), ("off", "?")])
    out["step"], out["cause"], out["age"], out["eaten"], out["off"] = d["step"], d["cause"], d["age"], d["eaten"], off
    return out


def window(d: np.ndarray, lo: int, hi: int) -> np.ndarray:
    return d[(d["step"] > lo) & (d["step"] <= hi)]


def life_table(d: np.ndarray, label: str) -> None:
    n = len(d)
    if n == 0:
        print(f"{label}: 죽음 0")
        return
    starve = d["cause"] == k.DEATH_STARVE
    print(f"{label}: 죽음 {n} · 굶음 몫 {starve.mean():.3f} · 평균 나이 {d['age'].mean():.0f}스텝 · 한 생애 먹은 에너지 {d['eaten'].mean():.2f}"
          f" · 스텝당 {d['eaten'].sum() / max(d['age'].sum(), 1):.5f}")
    for lab, m in (("배움 켬", ~d["off"]), ("배움 끔", d["off"])):
        x = d[m]
        if len(x):
            s = x["cause"] == k.DEATH_STARVE
            print(f"   {lab}: 죽음 {len(x)} · 굶음 몫 {s.mean():.3f} · 먹은 에너지 {x['eaten'].mean():.2f} · 스텝당 {x['eaten'].sum() / max(x['age'].sum(), 1):.5f} · 평균 나이 {x['age'].mean():.0f}")
    for lo, hi, lab in BUCKETS:
        x = d[(d["age"] >= lo * STEP_YEAR) & (d["age"] < hi * STEP_YEAR)]
        if len(x):
            print(f"   {lab}: 죽음 {len(x)} · 굶음 {int((x['cause'] == k.DEATH_STARVE).sum())}")


def floor_share(run: Path, ckpt: str, emax: float) -> None:
    z = np.load(run / "checkpoints" / ckpt)
    alive = z["alive"].astype(bool) & (z["egg_t"] == 0)
    e, age = z["energy"][alive], z["age"][alive]
    ad = age >= 15 * STEP_YEAR
    print(f"   {run.name} {ckpt[5:17]}: 산 개체 {alive.sum()} (어른 {int(ad.sum())}) · 에너지 중앙 {np.median(e):.2f}({np.median(e) / emax:.2f}×상한)"
          f" · 상한의 10% 아래 {np.mean(e < 0.1 * emax):.3f} · 25% 아래 {np.mean(e < 0.25 * emax):.3f}"
          f" · 어른 10% 아래 {np.mean(e[ad] < 0.1 * emax):.3f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--base-step", type=int, default=91940000)
    a = ap.parse_args()
    D, B = a.dir, a.base_step
    seed = json.loads((D / "ctl" / "config.json").read_text())["seed"]
    frac = json.loads((D / "ctl" / "config.json").read_text())["learn_off_frac"]
    print("== ① 4년 단계 평평 구간(스텝 4,000 ~ 10,000) 줄임 대 대조")
    for name in ("ramp-s1", "ctl"):
        life_table(window(deaths(D / name, seed, frac), B + 4000, B + 10000), name)
    print("   창 안 출생 수 · 머릿수(500스텝 창 평균):")
    for name in ("ramp-s1", "ctl"):
        st = [r for r in stats(D / name) if B + 4000 < r["step"] <= B + 10000]
        print(f"   {name}: 출생/250스텝 {np.mean([r['w_births'] for r in st]):.1f} · 머릿수 {np.mean([r['pop'] for r in st]):.0f}"
              f" · 평균 에너지 {np.mean([r['energy_mean'] for r in st]):.2f} · 굶음 몫 {np.mean([r['dshare_starve'] for r in st]):.3f}")
    print("   에너지 바닥 몫(끝 저장 · 상한 대비). 상한: 줄임 3.106(4년) · 대조 8.0")
    floor_share(D / "ramp-s1", "ckpt_000091950000.npz", 3.1059)
    floor_share(D / "ctl", "ckpt_000091950000.npz", 8.0)

    print("== ② 2년 단계(ramp-s2) 500스텝 창별")
    d2 = deaths(D / "ramp-s2", seed, frac)
    st = stats(D / "ramp-s2")
    b0 = B + 10000
    for lo in range(0, 3500, 500):
        hi = min(lo + 500, 3500)
        rows = [r for r in st if b0 + lo < r["step"] <= b0 + hi]
        dw = window(d2, b0 + lo, b0 + hi)
        ad = (dw["age"] >= 15 * STEP_YEAR)
        print(f"   {lo:>4}~{hi:<4} 머릿수 {rows[-1]['pop']:>3} · 출생 {sum(r['w_births'] for r in rows):>3} · 임신 시작 {sum(r['hm_conceive'] for r in rows):>3}"
              f" · 유산 {sum(r['hm_miscarry'] for r in rows):>2} · 출산 {sum(r['hm_birth'] for r in rows):>3} · 출산 어미 사망 {sum(r['hm_mom_died'] for r in rows)}"
              f" · 죽음 {len(dw):>3}(굶음 {int((dw['cause'] == k.DEATH_STARVE).sum())} · 어른 {int(ad.sum())} · 어른 굶음 {int((ad & (dw['cause'] == k.DEATH_STARVE)).sum())}"
              f" · 0~1세 {int((dw['age'] < STEP_YEAR).sum())}) · 평균 에너지 {np.mean([r['energy_mean'] for r in rows]):.2f}")
    print("   (참고) 4년 단계 평평 구간 250스텝당 평균:")
    rows = [r for r in stats(D / "ramp-s1") if B + 4000 < r["step"] <= B + 10000]
    print(f"   출생 {np.mean([r['w_births'] for r in rows]):.1f} · 임신 시작 {np.mean([r['hm_conceive'] for r in rows]):.1f} · 유산 {np.mean([r['hm_miscarry'] for r in rows]):.1f}"
          f" · 출산 {np.mean([r['hm_birth'] for r in rows]):.1f}")
    life_table(window(d2, b0 + 2000, b0 + 3500), "ramp-s2 후반(2,000~3,500)")
    floor_share(D / "ramp-s2", "ckpt_000091953706.npz", 1.5529)


if __name__ == "__main__":
    main()
