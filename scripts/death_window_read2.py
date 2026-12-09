"""어른 굶음 직전 구간 둘째 읽기(새 판 없음): 덤불 대 들판 먹은 양 · 근육 빠짐 문턱 · 에너지 맞춘 대조.

    python scripts/death_window_read2.py <death-1209/out> s12 s13 s14
창은 죽기 전 100스텝(5칸) 단위(창 0 = 죽기 직전). 근육 문턱 = hum_musc_starve(0.15) × e_max(8.0) = 에너지 1.2.
"""
import sys
from pathlib import Path

import numpy as np

out = Path(sys.argv[1]); names = sys.argv[2:]
NW, PER, MUSC_E = 15, 5, 0.15 * 8.0
D, DR, S, SR = [], [], [], []
for n in names:
    z = np.load(out / f"{n}.npz"); FEAT = list(z["feat"]); T = int(z["t"])
    d, sn = z["dead"], z["snap"]
    last = {int(r["id"]): int(r["t"]) for r in d}
    keep = np.array([(int(r["id"]) not in last or last[int(r["id"])] > r["t"] + 1500) and r["t"] + 1500 <= T for r in sn], bool)
    D.append(d); DR.append(z["dead_ring"]); S.append(sn[keep]); SR.append(z["snap_ring"][keep])
dead, dring, snap, sring = map(np.concatenate, (D, DR, S, SR))
ix = {f: i for i, f in enumerate(FEAT)}
starve = (~dead["sickdeath"]) & (dead["cause"] == 0) & (~dead["birthdeath"])
ring = dring[starve]
def per(r, key):
    x = r[:, -75:, ix[key]]; st = r[:, -75:, ix["steps"]]
    x = x[:, ::-1].reshape(len(r), NW, PER).sum(2); st = st[:, ::-1].reshape(len(r), NW, PER).sum(2)  # 창 0 = 죽기 직전
    return x, st
def mean_w(r, key, w=None):
    x, st = per(r, key); ok = st > 0
    return np.where(ok, x / np.maximum(st, 1), np.nan)
import warnings; warnings.filterwarnings("ignore")
age = dead["age"][starve]
# 대조(같은 성 · 나이 칸 가중은 read.py와 같게 하지 않고 이 읽기에서는 성별만 맞춘 단순 평균 — 판정에는 차의 방향만 씀)
cm = ((snap["e"] > 0)); cring = sring[cm]
print(f"굶음 어른 {int(starve.sum())} · 대조 {int(cm.sum())} (성·나이 가중 없음 — 방향만)")
print("창(죽기 전 스텝)  " + " ".join(f"{c:>6d}" for c in range(1400, -1, -100)))
for lab, key in (("덤불 먹음", "bl.bush_eat"), ("들판 먹음", "k.eat"), ("먹은 양", "eaten"), ("걸음", "dist")):
    a = np.nanmean(mean_w(ring, key), 0)[::-1]; b = np.nanmean(mean_w(cring, key), 0)[::-1]
    print(f"{lab:8s} 굶음 " + " ".join(f"{v:6.4f}" for v in a) + f"\n         대조 " + " ".join(f"{v:6.4f}" for v in b) + f"\n         비   " + " ".join(f"{(x/y if y else np.nan):6.2f}" for x, y in zip(a, b)))
# 근육 문턱: 창 평균 에너지 < 1.2인 굶음 어른 몫
en_w = np.where(per(ring, "en")[1] > 0, per(ring, "en")[0] / np.maximum(per(ring, "en")[1], 1), np.nan)
print("근육 문턱(창 평균 에너지 < %.1f) 아래 몫  " % MUSC_E + " ".join(f"{np.nanmean(en_w[:, w] < MUSC_E):6.2f}" for w in range(NW - 1, -1, -1)))
# 에너지 맞춘 대조: 창 에너지 구간(0.5 칸)에서 굶음 쪽 먹은 양 / 대조 먹은 양
cen = np.where(per(cring, "en")[1] > 0, per(cring, "en")[0] / np.maximum(per(cring, "en")[1], 1), np.nan)
ce = mean_w(cring, "eaten"); se = mean_w(ring, "eaten")
print("에너지 칸 맞춘 먹은 양 비(굶음 ÷ 같은 에너지 칸 대조) — 창별")
res = []
for w in range(NW - 1, -1, -1):
    r_ = []
    for lo in np.arange(2.0, 8.0, 0.5):
        a = (en_w[:, w] >= lo) & (en_w[:, w] < lo + .5); b = (cen[:, w] >= lo) & (cen[:, w] < lo + .5)
        if a.sum() >= 15 and b.sum() >= 15:
            r_.append((a.sum(), np.nanmean(se[a, w]) / np.nanmean(ce[b, w])))
    res.append(np.average([x[1] for x in r_], weights=[x[0] for x in r_]) if r_ else np.nan)
print("                 " + " ".join(f"{v:6.2f}" for v in res))
