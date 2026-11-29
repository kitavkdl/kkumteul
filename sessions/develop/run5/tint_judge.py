"""P07 물든 시야 본 측정 판정(C4 "마" 그대로). 쓰는 법: python tint_judge.py <레포>/runs --json out.json
갈래마다 끝 5만 스텝(rel > 25만)의 M 평균 — branch_judge.tail_means2(tail=50000)를 그대로 쓴다.
성공: 놀이 셋 모두 M >= 0.55 이고 대조 < 0.52 · 방향만: 놀이 평균 - 대조 > 놀이 갈래 간 sd의 2배이나 성공 아님 · 그 밖: 30만에서는 안 섬.
무리 수: 귀만 쓴 둘째 계단 놀이 갈래(convention2/E-*)의 rel 25만~30만 pop 평균과 견줌(0.9배 아래면 적음)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, "wayfinder/stage2-4")
import branch_judge as bj  # noqa: E402

runs = Path(sys.argv[1])
END, TAIL = 300000, 50000
out = {"tails": {}, "done": {}}
for n in ("T-0", "T-1", "T-2", "TF-0"):
    d = runs / "c4/tint" / n
    rows = bj.read_rows(d / "progress.jsonl")
    out["done"][n] = (d / "done").exists()
    assert rows[-1]["rel"] == END, (n, rows[-1]["rel"])
    out["tails"][n] = bj.tail_means2(rows, TAIL)
play = np.array([out["tails"][n]["M"] for n in ("T-0", "T-1", "T-2")])
flat = out["tails"]["TF-0"]["M"]
sd = float(play.std(ddof=1))
diff = float(play.mean() - flat)
if (play >= 0.55).all() and flat < 0.52:
    verdict = "성공"
elif diff > 2 * sd and play.mean() < 0.55:      # 적힌 대로: 2 sd를 넘으나 0.55 미만
    verdict = "방향만"
else:
    verdict = "30만에서는 안 섬"
# 무리 수 견줌: 둘째 계단 놀이 갈래의 같은 구간(rel 25만 초과 30만 이하) pop 평균
ear = {}
for d in sorted((runs / "convention2").glob("E-*")):
    if not d.is_dir():
        continue
    v = [r["pop"] for r in bj.read_rows(d / "progress.jsonl") if END - TAIL < r["rel"] <= END]
    ear[d.name] = float(np.mean(v))
ear_mean = float(np.mean(list(ear.values())))
pop_play = float(np.mean([out["tails"][n]["pop"] for n in ("T-0", "T-1", "T-2")]))
out.update(play_mean=float(play.mean()), flat=flat, diff=diff, sd=sd, verdict=verdict,
           ear_pop=ear, ear_pop_mean=ear_mean, pop_play=pop_play, pop_ratio=pop_play / ear_mean)
for n, t in out["tails"].items():
    print(f"  {n}: rel {t['end']} 끝남 {out['done'][n]} n {t['n']} M {t['M']:.4f} (앞 5만 {t['M_prev']:.4f}) "
          f"M_fresh {t['M_fresh']:.4f} M_settled {t['M_settled']:.4f} A {t['A']:.4f} p {t['p']:.4f} "
          f"pop {t['pop']:.0f} reach {t['reach']:.3f} awake {t['awake']:.3f}")
print(f"놀이 평균 {play.mean():.4f} − 대조 {flat:.4f} = {diff:+.4f}, 놀이 갈래 간 sd {sd:.4f} ({diff / sd if sd else float('nan'):.1f}배) → {verdict}")
print(f"무리: 물든 놀이 {pop_play:.0f} / 귀만 쓴 둘째 계단 놀이 {ear_mean:.0f} = {pop_play / ear_mean:.3f}")
if len(sys.argv) > 3 and sys.argv[2] == "--json":
    Path(sys.argv[3]).write_text(json.dumps(out, ensure_ascii=False, indent=1))
