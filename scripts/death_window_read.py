"""어른 굶음 직전 구간 판독(death_window_meas.py의 npz를 읽는다 · 새 판 없음).

    python scripts/death_window_read.py <결과 폴더 death-1209/out> s12 s13 s14 [--list-funcs]

죽은 어른(15살+) 가운데 굶음(병 아님 · 출산 중 어미 사망 아님)을 "굶음 어른", reap이 에너지를 0으로 만든 것을 "병 죽음"으로 가른다.
대조 = 같은 판에서 500스텝마다 찍은 산 어른 가운데 뒤 1,500스텝을 더 산 개체(같은 성 · 나이 칸이 굶음 어른과 같게 가중).
창 = 죽기 전 100스텝(= 5칸) 단위, 창 0이 죽기 직전. 값은 모두 스텝당(창 안 스텝 수로 나눔).
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np

out = Path(sys.argv[1])
names = [a for a in sys.argv[2:] if not a.startswith("--")]
LISTF = "--list-funcs" in sys.argv
NW, PER = 15, 5          # 창 15개 × 5칸(20스텝) = 1,500스텝

FEAT = None
D_, DR, S_, SR = [], [], [], []
for n in names:
    z = np.load(out / f"{n}.npz")
    FEAT = list(z["feat"])
    Y = float(z["spy"])
    T = int(z["t"])
    d, dr, sn, sr = z["dead"], z["dead_ring"], z["snap"], z["snap_ring"]
    # 대조: 찍은 뒤 1,500스텝 안에 죽은 기록이 없고 판이 그만큼 더 돌았다
    last = {}
    for r in d:
        last[int(r["id"])] = int(r["t"])
    keep = np.array([(int(r["id"]) not in last or last[int(r["id"])] > r["t"] + 1500) and r["t"] + 1500 <= T for r in sn], dtype=bool) if len(sn) else np.zeros(0, bool)
    D_.append(d); DR.append(dr); S_.append(sn[keep]); SR.append(sr[keep])
    print(f"[{n}] 판 {T}스텝 · 죽은 어른 {len(d)} · 대조 후보 찍기 {len(sn)} → 대조 {int(keep.sum())}")
dead = np.concatenate(D_); dring = np.concatenate(DR)
snap = np.concatenate(S_); sring = np.concatenate(SR)
ix = {f: i for i, f in enumerate(FEAT)}

if LISTF:
    tot = dring[:, :, 10:].sum(axis=(0, 1))
    for f, v in sorted(zip(FEAT[10:], tot), key=lambda x: x[1]):
        print(f"  {f:40s} {v:12.3f}")
    sys.exit(0)

# ---- 지출 갈래(함수 이름으로 가름 · 에너지 차의 부호를 뒤집어 "쓴 양"으로) ----
FUNC = FEAT[10:]


def pick(*pats):
    return [f for f in FUNC if any(re.search(p, f) for p in pats)]


CAT = {
    "걷기": ["move"],                                       # k.move − 기초 − 뇌 (특수 칸)
    "기초+뇌": ["basal", "brain"],
    "치기": pick(r"attack"),
    "건넴": pick(r"st\.give$"),
    "젖·돌봄": pick(r"juv_pass", r"teach_pass", r"feed_pass"),
    "몸": pick(r"human_body\.", r"human_env\."),
    "배움·생각": pick(r"\.think$", r"think_plastic", r"after_think", r"mind_update"),
    "출산": pick(r"process_births"),
}
used = {f for fs in CAT.values() for f in fs if f in FEAT}


def cols(ring, feats):
    """링(N, 80, F)에서 feats의 합(칸마다) → (N, 80). 특수 이름은 특성 그대로, 함수는 에너지 차의 부호를 뒤집음."""
    tot = np.zeros(ring.shape[:2], np.float64)
    for f in feats:
        sign = 1.0 if f in ("move", "basal", "brain") else -1.0
        tot += sign * ring[:, :, ix[f]]
    return tot


def windows(ring):
    """링(N, 80, F) → 창별 합 (N, NW, F) · 창 0이 죽기 직전."""
    r = ring[:, -NW * PER:, :].reshape(len(ring), NW, PER, -1)[:, ::-1]      # 창 0 = 마지막 5칸
    return r.sum(2)


def per_step(w, feats_or_idx):
    pass


def table(ring, label, wts=None):
    w = windows(ring)
    steps = w[:, :, ix["steps"]]
    cov = steps >= 80                                             # 창 100스텝 가운데 80 이상 기록된 창만
    out_ = {"cov": cov.mean(0)}
    def rate(vals):
        v = np.where(cov, vals / np.maximum(steps, 1), np.nan)
        if wts is None:
            return np.nanmean(v, 0)
        m = ~np.isnan(v)
        return (np.where(m, v, 0) * wts[:, None]).sum(0) / np.maximum((m * wts[:, None]).sum(0), 1e-9)
    out_["먹은 양"] = rate(w[:, :, ix["eaten"]])
    out_["걸음"] = rate(w[:, :, ix["dist"]])
    out_["잠 몫"] = rate(w[:, :, ix["asleep"]])
    out_["병 몫"] = rate(w[:, :, ix["sick"]])
    out_["에너지"] = rate(w[:, :, ix["en"]])
    out_["dE"] = rate(w[:, :, ix["dE"]])
    sp = 0
    for c, fs in CAT.items():
        v = np.zeros((len(ring), NW))
        for f in fs:
            sign = 1.0 if f in ("move", "basal", "brain") else -1.0
            v += sign * w[:, :, ix[f]]
        out_[c] = rate(v)
        sp = sp + out_[c]
    out_["쓴 합(갈래)"] = sp
    return out_, w, steps, cov


# 나이 · 성 층(층별 가중): 성 × 나이 칸(15~25 · 25~35 · 35~45 · 45~)
def stratum(sex, age):
    b = np.digitize(age / Y, [25, 35, 45])
    return sex * 10 + b


kinds = {
    "굶음 어른": (dead["cause"] == 0) & ~dead["sickdeath"] & ~dead["birthdeath"],
    "병 죽음": dead["sickdeath"] & ~dead["birthdeath"],
}
st_snap = stratum(snap["sex"], snap["age"]) if len(snap) else np.zeros(0, int)
print(f"\n굶음 어른 {int(kinds['굶음 어른'].sum())} · 병 죽음 {int(kinds['병 죽음'].sum())} · 출산 중 어미 사망(뺌) {int(dead['birthdeath'].sum())} · 그 밖 사인 {int((~kinds['굶음 어른'] & ~kinds['병 죽음'] & ~dead['birthdeath']).sum())}")
print(f"지출 갈래에 든 함수: " + " · ".join(f"{c} {len(fs)}" for c, fs in CAT.items()) + f" (안 든 함수는 '그 밖' = 먹은 양 − 에너지 변화 − 갈래 합)")

res = {}
for kname, m in kinds.items():
    if m.sum() < 5:
        continue
    r = dring[m]
    d_ = dead[m]
    st = stratum(d_["sex"], d_["age"])
    # 대조 가중: 굶음 어른의 층 몫에 맞춘다
    wts = np.zeros(len(snap))
    for u in np.unique(st):
        share = (st == u).mean()
        mm = st_snap == u
        if mm.sum():
            wts[mm] = share / mm.sum()
    tb, w, steps, cov = table(r, kname)
    tc, wc, stc, covc = table(sring, "대조", wts=wts)
    res[kname] = (tb, tc, w, steps, cov, d_)
    print(f"\n== {kname}(n={len(d_)} · 죽을 때 나이 중앙 {np.median(d_['age']) / Y:.1f}살 · 암 {int((d_['sex'] == 1).sum())} 수 {int((d_['sex'] == 2).sum())} · 임신 중 {int(d_['pregnant'].sum())} · 젖 {int(d_['lact'].sum())} · 죽기 직전 에너지 중앙 {np.median(d_['e_pre']):.2f}) 대 대조(가중 n={int((wts > 0).sum())})")
    print("   창(죽기 전 스텝)   " + " ".join(f"{k_ * 100:>6d}" for k_ in range(NW - 1, -1, -1)))
    for key in ("먹은 양", "쓴 합(갈래)", "dE", "걸음", "잠 몫", "병 몫", "에너지") + tuple(CAT):
        a = np.array(tb[key])[::-1]
        b = np.array(tc[key])[::-1]
        fmt = "{:6.4f}" if key not in ("걸음", "에너지") else "{:6.3f}"
        print(f"   {key:<8s} 굶음 " + " ".join(fmt.format(v) for v in a))
        print(f"   {'':<8s} 대조 " + " ".join(fmt.format(v) for v in b))

    # ---- ㉠ 먹은 양이 0 근처인 긴 창이 반복 ----
    ctl_eat = np.nanmean(np.array(tc["먹은 양"]))
    low = np.where(cov, w[:, :, ix["eaten"]] / np.maximum(steps, 1) < 0.1 * ctl_eat, False)      # 대조 평균의 10% 미만
    # 창 0이 가장 가까운 죽음. 창 k = 죽기 전 (k+1)×100 스텝
    run = np.zeros(len(low), int)
    for i in range(len(low)):
        c = best = 0
        for k_ in range(NW):
            c = c + 1 if low[i, k_] else 0
            best = max(best, c)
        run[i] = best
    n_ = len(low)
    print(f"   ㉠ 먹은 양이 대조 평균({ctl_eat:.4f})의 10% 미만인 창이 이어진 길이(100스텝 단위) — 1 이상 {np.mean(run >= 1):.2f} · 2 이상 {np.mean(run >= 2):.2f} · 3 이상 {np.mean(run >= 3):.2f} · 5 이상 {np.mean(run >= 5):.2f} (굶음 어른 {n_}명 가운데 몫)")
    long = run >= 3
    if long.any():
        ws = w[long][:, :, :]
        lowm = low[long]
        s_ = steps[long]
        def inlow(f):
            v = (ws[:, :, ix[f]] * lowm).sum() / max((s_ * lowm).sum(), 1)
            return v
        print(f"      그 창들(먹은 양 거의 0, 3창 이상 이어진 {int(long.sum())}명)에서 스텝당: 걸음 {inlow('dist'):.3f} · 잠 {inlow('asleep'):.3f} · 병 {inlow('sick'):.3f}"
              f" · dE {inlow('dE'):.4f}")
    # ---- ㉡ 병 · 큰 소모 창 ----
    sick_hi = np.where(cov, w[:, :, ix["sick"]] / np.maximum(steps, 1) > 0.5, False)
    sp_tot = np.zeros((n_, NW))
    for c, fs in CAT.items():
        if c in ("기초+뇌", "걷기"):
            continue
        for f in fs:
            sign = 1.0 if f in ("move", "basal", "brain") else -1.0
            sp_tot += sign * w[:, :, ix[f]]
    sp_rate = np.where(cov, sp_tot / np.maximum(steps, 1), np.nan)
    c_sp = np.zeros(NW)
    sc = windows(sring)
    spc = np.zeros((len(sc), NW))
    for c, fs in CAT.items():
        if c in ("기초+뇌", "걷기"):
            continue
        for f in fs:
            sign = 1.0 if f in ("move", "basal", "brain") else -1.0
            spc += sign * sc[:, :, ix[f]]
    spc_rate = spc / np.maximum(sc[:, :, ix["steps"]], 1)
    thr = np.nanpercentile(spc_rate[sc[:, :, ix["steps"]] >= 80], 95)
    big = np.where(~np.isnan(sp_rate), sp_rate > thr, False)
    print(f"   ㉡ 병인 창(병 몫 > 0.5) 있는 몫 {np.mean(sick_hi.any(1)):.2f} · 죽기 전 300스텝 안 {np.mean(sick_hi[:, :3].any(1)):.2f} / 기초·걷기 뺀 쓰는 양이 대조 95백분위({thr:.4f}) 넘는 창 있는 몫 {np.mean(big.any(1)):.2f} · 죽기 전 300스텝 안 {np.mean(big[:, :3].any(1)):.2f}")
    # ---- ㉢ 늘 조금씩 적자: 먹은 양이 못 따라가는가 ----
    en_c = np.array(tc["먹은 양"]); sp_c = np.array(tc["쓴 합(갈래)"])
    eat_i = np.where(cov, w[:, :, ix["eaten"]] / np.maximum(steps, 1), np.nan)
    spend_i = np.zeros((n_, NW))
    for c, fs in CAT.items():
        for f in fs:
            sign = 1.0 if f in ("move", "basal", "brain") else -1.0
            spend_i += sign * w[:, :, ix[f]]
    spend_i = np.where(cov, spend_i / np.maximum(steps, 1), np.nan)
    miss = np.nanmean(np.maximum(0.0, en_c[None, :] - eat_i), 1)          # 먹은 양이 대조보다 모자란 만큼(창 평균)
    over = np.nanmean(np.maximum(0.0, spend_i - sp_c[None, :]), 1)        # 쓴 양이 대조보다 많은 만큼
    ok = ~(np.isnan(miss) | np.isnan(over))
    lab = np.where(miss[ok] > over[ok], "미섭식", "과소비")
    print(f"   ㉢ 죽기 전 1,500스텝 평균, 대조 대비 모자란 먹은 양 {np.nanmean(miss):.4f} 대 더 쓴 양 {np.nanmean(over):.4f} → 미섭식 쪽 {np.mean(lab == '미섭식'):.2f} · 과소비 쪽 {np.mean(lab == '과소비'):.2f}")
    far = np.nanmean(np.where(np.arange(NW) >= 5, eat_i - en_c[None, :], np.nan), 1)
    print(f"      먹은 양 − 대조: 죽기 전 500스텝 안 {np.nanmean(eat_i[:, :5] - en_c[None, :5]):.4f} · 600~1,500스텝 전 {np.nanmean(far):.4f} / 쓴 양 − 대조: 500스텝 안 {np.nanmean(spend_i[:, :5] - sp_c[None, :5]):.4f} · 600~1,500스텝 전 {np.nanmean(np.where(np.arange(NW) >= 5, spend_i - sp_c[None, :], np.nan)):.4f}")
