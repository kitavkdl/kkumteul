"""hum_patchy 재기: 먹이 자리를 드물고 작고 자주 옮겨 가게 했을 때 개체가 "하루"(window 스텝) 동안 먹는 양의 들쭉날쭉(변동 계수)이 커지는가.
같은 평균 공급(food_inflow)에서 두 팔(바탕 먹이 자리 대 hum_patchy)을 같은 씨앗으로 돌려 창마다 개체별 먹은 양(eaten 증가분)의 변동 계수 · 0을 먹은 몫을 낸다.
세계 크기 · 머릿수는 작게(시험용) — 실제 판에서는 --steps · --set으로 키운다. 쓰기 전용 도구(체크포인트 · 실행 폴더를 안 건드린다).

    PYTHONPATH=. python scripts/hum_patchy_cv.py --steps 4000 --window 400
"""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))

from test_stages import small  # noqa: E402
from kkumteul.world import World  # noqa: E402


def run_arm(patchy: bool, steps: int, window: int, seed: int, extra: dict) -> dict:
    kw = dict(seed=seed, human_enabled=True, hum_patchy=patchy, n_patches=16, patch_sigma=18.0, food_uniform_frac=0.15, patch_life=20000, **extra)
    w = World(small("stage4", "conflict", **kw))
    s = w.s
    cvs, zeros, means = [], [], []
    ids0 = s.ids.copy()
    eaten0 = s.eaten.copy()
    alive0 = s.alive.copy()
    for t in range(steps):
        w.step()
        if (t + 1) % window == 0:
            keep = alive0 & s.alive & (s.ids == ids0)                  # 창 내내 산 개체만
            d = (s.eaten - eaten0)[keep].astype(np.float64)
            if len(d) > 10 and d.mean() > 0:
                cvs.append(float(d.std() / d.mean()))
                zeros.append(float((d <= 0).mean()))
                means.append(float(d.mean()))
            ids0, eaten0, alive0 = s.ids.copy(), s.eaten.copy(), s.alive.copy()
    return {"cv": float(np.mean(cvs)) if cvs else float("nan"), "zero_frac": float(np.mean(zeros)) if zeros else float("nan"),
            "mean_intake": float(np.mean(means)) if means else float("nan"), "windows": len(cvs), "pop_end": int(s.alive.sum())}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--window", type=int, default=400)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--set", nargs="*", default=[], help="key=value (정수 · 실수) — Config 필드를 더 바꾼다")
    a = ap.parse_args()
    extra = {}
    for kv in a.set:
        key, v = kv.split("=")
        extra[key] = float(v) if "." in v else int(v)
    for patchy in (False, True):
        r = run_arm(patchy, a.steps, a.window, a.seed, extra)
        print(("patchy" if patchy else "base  "), " ".join(f"{k}={v:.3f}" if isinstance(v, float) else f"{k}={v}" for k, v in r.items()))


if __name__ == "__main__":
    main()
