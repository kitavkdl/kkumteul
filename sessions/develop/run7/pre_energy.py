"""차례 4 곁 서술(읽은 뒤): 맞기 직전 v 에너지(= 스텝 끝 에너지 + 해 값 × 첫 침의 출력)의 일화 / 대조 차와,
그 에너지로 층을 나눈 Δ(v 죽음). 판정에 안 쓴다."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(sys.argv[1]) / "wayfinder" / "stage2-4"))
import respond as rs  # noqa: E402

D = Path(sys.argv[2])


def msd(v):
    v = np.asarray(v, float)
    return f"{v.mean():+.4f} ± {v.std(ddof=1):.4f}({int((v > 0).sum())}/{len(v)} 양)"


for w in "ab":
    z = np.load(D / f"meas-{w}.npz")
    ret = json.loads((D / f"ret-{w}.json").read_text())
    dmg = float(ret["blocks"][0]["tot"]["dmg"])
    tab, n_seg = z["table"], int(z["n_seg"])
    C = rs.C
    resp = rs.classify(tab, float(z["near"]))
    kind, ekind, blk = tab[:, C["kind"]], tab[:, C["ekind"]], tab[:, C["blk"]].astype(int)
    ep = kind == rs.K_IMP
    ct = (kind == rs.K_CTRL) & (ekind == rs.K_IMP)
    e0 = tab[:, C["e_v"]] + np.where(ep, dmg * tab[:, C["amt0"]], 0.0)
    dead = resp == rs.R_DEAD_V
    print(f"== meas-{w} · dmg {dmg} · 일화 {int(ep.sum())} · 대조 {int(ct.sum())} · 첫 침 출력 평균 {tab[ep, C['amt0']].mean():.3f}")
    print(f"  맞기 직전 v 에너지(어림): 일화 {e0[ep].mean():.3f} / 대조 {e0[ct].mean():.3f} · 토막 차 "
          + msd([e0[ep & (blk == b)].mean() - e0[ct & (blk == b)].mean() for b in range(n_seg)]))
    print(f"  가운데값: 일화 {np.median(e0[ep]):.3f} / 대조 {np.median(e0[ct]):.3f}")
    q = np.quantile(e0[ep | ct], [0.25, 0.5, 0.75])
    lay = np.digitize(e0, q)
    tot = []
    for b in range(n_seg):
        acc, wsum = 0.0, 0.0
        for k in range(4):
            me, mc = ep & (blk == b) & (lay == k), ct & (blk == b) & (lay == k)
            if me.sum() and mc.sum():
                acc += me.sum() * (dead[me].mean() - dead[mc].mean())
                wsum += me.sum()
        tot.append(acc / wsum if wsum else float("nan"))      # 맞는 층이 하나도 없는 토막은 값 없음
    print(f"  에너지 사분위 금 {np.round(q, 3)} · 층을 맞춘 Δ(v 죽음)(일화 분포로 가중): " + msd(tot))
    for k in range(4):
        me, mc = ep & (lay == k), ct & (lay == k)
        d = [dead[me & (blk == b)].mean() - dead[mc & (blk == b)].mean() for b in range(n_seg)]
        print(f"   층 {k}: 일화 {int(me.sum())} · 대조 {int(mc.sum())} · v 죽음 {dead[me].mean():.3f} / {dead[mc].mean():.3f} · 차 " + msd(d))
    lost = dmg * (tab[:, C["amt0"]] + tab[:, C["fwd_amt"]])
    print(f"  (일화만) 잃은 에너지 ÷ 맞기 직전 에너지의 가운데값 {np.median(lost[ep] / np.maximum(e0[ep], 1e-9)):.3f}"
          f" · 죽은 v의 맞기 직전 에너지 평균 {e0[ep & dead].mean():.3f} · 안 죽은 v {e0[ep & ~dead].mean():.3f}")
