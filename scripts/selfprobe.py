"""개체의 뇌 은닉 활동이 제 다음 에너지 · 상태를 담고 있는가 — 선형 probe · 버티기 · 에너지에 따른 행동을 읽는 도구.

체크포인트를 열어 N스텝 더 돌리며 기록하고 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(읽기만). 옛 뇌(작은 순환 신경망) 판만 읽는다.

    python scripts/selfprobe.py <체크포인트.npz 또는 실행 폴더> [--steps 3000] [--warmup 100] [--every 5] [--horizons 20,100]
                                [--code <코드 사본 폴더>] [--set 이름=값 ...] [--seed 0] [--out 결과.json]

읽는 것
  ① 선형 probe: 은닉 → 제 다음 에너지(e_k · 출산 없는 표본만 e_k_nb · 변화 de_k_nb) · 먹음 · 굶어 죽음. 릿지 · 개체 id 단위 나눔 5번 · 시험 쪽 R²(이진은 AUC도).
     특징 묶음 hid(주 값) · ein(제 에너지 감각 칸) · obs · obs+hid · hid_shuf(은닉을 표본 사이에 섞은 대조 — 0이어야 한다).
  ② 버티기: 시조의 생존 · 머릿수 · 출생 · 죽음 · 끼니 · 에너지 변화.
  ③ 에너지에 따른 행동: 에너지 삼분위별 추력 · 회전 · 뒤 20스텝 먹음.

스텝 번호 약속: 기록 줄 r(1~T)은 r번째 world.step() 뒤 상태, 줄 0은 읽기 시작 전 상태. 표본은 줄 r에서 산 개체 가운데 줄 r-1에도 산 개체(갓 난 개체는 입력 · 출력이 낡아 뺀다).
"""
import argparse
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

REPS = 5
TRAIN_FRAC = 0.7
LAM_SCALE = 1e-3                 # 릿지 λ = LAM_SCALE × 표본 수(특징은 표준화돼 있다)
MIN_PER_INDIVIDUAL = 150
FEATURE_SETS = ("hid", "ein", "obs", "obs+hid", "hid_shuf")
TERCILES = ("낮음", "가운데", "높음")


# ---------------------------------------------------------------- 순수 함수(시험할 수 있게)
def split_ids(ids, frac, rng):
    """개체 id 단위 나눔: 같은 id의 표본은 모두 한쪽에 간다. 돌려주는 값은 학습 쪽 불리언."""
    ids = np.asarray(ids)
    uniq, inv = np.unique(ids, return_inverse=True)
    n_train = int(round(len(uniq) * frac))
    n_train = min(max(n_train, 1), max(len(uniq) - 1, 1))
    pick = np.zeros(len(uniq), dtype=bool)
    pick[rng.permutation(len(uniq))[:n_train]] = True
    return pick[inv]


def _standardize(Xtr):
    mu = Xtr.mean(0, dtype=np.float64)
    sd = Xtr.std(0, dtype=np.float64)
    sd[sd < 1e-12] = 1.0                      # 늘 같은 칸은 0으로 눕는다
    return mu, sd


def ridge_fit(Xtr, ytr, lam_scale=LAM_SCALE, chunk=200_000):
    """특징 표준화 · 절편 · λ = lam_scale × n 인 릿지. (mu, sd, w, y평균)을 돌려준다. 고유한 큰 행렬을 한꺼번에 float64로 올리지 않는다."""
    n, d = Xtr.shape
    mu, sd = _standardize(Xtr)
    ybar = float(np.mean(ytr, dtype=np.float64))
    g = np.zeros((d, d))
    b = np.zeros(d)
    for a in range(0, n, chunk):
        z = (Xtr[a:a + chunk].astype(np.float64) - mu) / sd
        g += z.T @ z
        b += z.T @ (np.asarray(ytr[a:a + chunk], dtype=np.float64) - ybar)
    w = np.linalg.solve(g + lam_scale * n * np.eye(d), b)
    return mu, sd, w, ybar


def ridge_predict(model, X, chunk=200_000):
    mu, sd, w, ybar = model
    out = np.empty(len(X))
    for a in range(0, len(X), chunk):
        out[a:a + chunk] = ((X[a:a + chunk].astype(np.float64) - mu) / sd) @ w + ybar
    return out


def r2_score(y, pred):
    """시험 쪽 평균을 기준으로 한 R². y가 상수면 None."""
    y = np.asarray(y, dtype=np.float64)
    sst = float(((y - y.mean()) ** 2).sum())
    if len(y) < 2 or sst <= 1e-12:
        return None
    return 1.0 - float(((y - pred) ** 2).sum()) / sst


def auc_score(y, score):
    """순위 식(Mann-Whitney) AUC. 같은 점수는 평균 순위. 한쪽 부류가 없으면 None."""
    y = np.asarray(y, dtype=bool)
    score = np.asarray(score, dtype=np.float64)
    n1 = int(y.sum())
    n0 = len(y) - n1
    if n1 == 0 or n0 == 0:
        return None
    _, inv, counts = np.unique(score, return_inverse=True, return_counts=True)
    avg_rank = np.cumsum(counts) - (counts - 1) / 2.0
    r = avg_rank[inv]
    return float((r[y].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def _musd(vals):
    v = [x for x in vals if x is not None]
    if not v:
        return {"mean": None, "sd": None, "n_ok": 0}
    return {"mean": float(np.mean(v)), "sd": float(np.std(v)), "n_ok": len(v)}


def probe_cv(X, y, ids, binary=False, reps=REPS, seed=0, min_pos=10):
    """개체 id 단위 70/30 나눔을 reps번(서로 다른 무작위) → 시험 쪽 R²(이진이면 AUC도)의 평균 · 표준편차."""
    X, y = np.asarray(X), np.asarray(y)
    r2s, aucs = [], []
    if binary:
        pos = int(np.asarray(y, dtype=bool).sum())
        if pos < min_pos or len(y) - pos < min_pos:
            return {"n": int(len(y)), "r2": _musd([]), "auc": _musd([])}
    for r in range(reps):
        tr = split_ids(ids, TRAIN_FRAC, np.random.default_rng(seed * 1000 + r))
        if tr.all() or not tr.any():
            continue
        model = ridge_fit(X[tr], y[tr])
        pred = ridge_predict(model, X[~tr])
        r2s.append(r2_score(y[~tr], pred))
        if binary:
            aucs.append(auc_score(np.asarray(y[~tr], dtype=bool), pred))
    return {"n": int(len(y)), "r2": _musd(r2s), "auc": _musd(aucs) if binary else None}


def within_individual(hid, y, ids, min_n=MIN_PER_INDIVIDUAL, frac=TRAIN_FRAC):
    """표본이 min_n개 이상인 개체마다: 시간 앞 70%로 맞추고 뒤 30%로 R². 표본은 시간 순으로 들어 있다고 본다. 개체 중앙값 · 사분위 · 개체 수."""
    order = np.argsort(ids, kind="stable")             # 같은 id 안의 시간 순서는 그대로
    ids_s = np.asarray(ids)[order]
    cut = np.flatnonzero(np.diff(ids_s)) + 1
    r2s, base = [], []
    for grp in np.split(order, cut):
        if len(grp) < min_n:
            continue
        k = int(len(grp) * frac)
        model = ridge_fit(hid[grp[:k]], y[grp[:k]])
        r = r2_score(y[grp[k:]], ridge_predict(model, hid[grp[k:]]))
        if r is not None:
            r2s.append(r)
            base.append(r2_score(y[grp[k:]], np.full(len(grp) - k, float(np.mean(y[grp[:k]])))))    # 눈금: 앞 70%의 평균만 내는 예측
    if not r2s:
        return {"n_ind": 0, "median": None, "q1": None, "q3": None, "baseline_median": None}
    q = np.percentile(r2s, [25, 50, 75])
    return {"n_ind": len(r2s), "median": float(q[1]), "q1": float(q[0]), "q3": float(q[2]), "baseline_median": float(np.median(base))}


def alive_run(rec, rows, slots, uids, kmax):
    """표본마다 기록이 끝나기 전까지 같은 id가 이어서 산 스텝 수(최대 kmax). 같은 칸에 같은 id가 산 줄만 센다(id는 다시 안 쓰인다)."""
    T = rec["alive"].shape[0] - 1
    d = np.zeros(len(rows), dtype=np.int32)
    ok = np.ones(len(rows), dtype=bool)
    for k in range(1, int(kmax) + 1):
        rr = rows + k
        inb = rr <= T
        rc = np.minimum(rr, T)
        ok &= inb & rec["alive"][rc, slots] & (rec["ids"][rc, slots] == uids)
        d += ok
    return d


def window_targets(rec, rows, slots, age_now, d, k, max_age):
    """지평 k 창 (t, t+k]의 목표들. d는 alive_run 결과. 갈래:
    valid = 창이 기록 안에 다 든다 · surv = t+k까지 같은 id가 삶 · born = 창 안에 새끼를 낳음(살아 있는 동안) · ate = 창 안에 먹음(살아 있는 동안)
    died = 창 안에 사라짐 · die_ok = 늙어 죽을 수 없는 표본(나이 + k < max_age — 사라짐이 굶어 죽음이다)."""
    T = rec["alive"].shape[0] - 1
    valid = rows + k <= T
    surv = valid & (d >= k)
    last = rows + np.minimum(d, k)
    e_k = rec["energy"][np.minimum(rows + k, T), slots].astype(np.float64)
    born = (rec["n_off"][last, slots] - rec["n_off"][rows, slots]) > 0
    meals = (rec["meals"][last, slots] - rec["meals"][rows, slots]).astype(np.int64)
    pois = (rec["poison"][last, slots] - rec["poison"][rows, slots]).astype(np.int64)
    return {"valid": valid, "surv": surv, "e_k": e_k, "born": born, "ate": meals > 0, "meals": meals, "poison": pois,
            "died": valid & (d < k), "die_ok": valid & (age_now + k < max_age)}


def tercile_groups(e):
    """에너지 삼분위: 낮음(≤1/3 분위수) · 높음(>2/3 분위수) · 가운데."""
    q1, q2 = np.quantile(e, [1 / 3, 2 / 3])
    low = e <= q1
    high = (e > q2) & ~low
    return [low, ~(low | high), high]


def survival_counts(rec, founder_ids_slots, ns):
    """시조(줄 0에 산 개체 가운데 고른 것)의 n스텝 뒤 생존 수. 줄 n이 기록 안에 없으면 None."""
    slots, uids = founder_ids_slots
    T = rec["alive"].shape[0] - 1
    out = {}
    for n in ns:
        if n > T:
            out[n] = None
        else:
            out[n] = int((rec["alive"][n, slots] & (rec["ids"][n, slots] == uids)).sum())
    return out


def window_flows(rec, max_age):
    """줄 1..T 전체의 출생 · 굶어(또는 맞아) 죽음 · 늙어 죽음 수와 개체-스텝당 지표. 출생 = 줄 r에 산 칸이 줄 r-1과 다른 개체(재주입도 든다)."""
    alive, ids = rec["alive"], rec["ids"]
    T = alive.shape[0] - 1
    births = deaths_old = deaths_other = ind_steps = meal_n = poison_n = 0
    de_sum = 0.0
    nonpos = 0
    alive_steps = 0
    for r in range(1, T + 1):
        same = alive[r] & alive[r - 1] & (ids[r] == ids[r - 1])
        births += int((alive[r] & ~same).sum())
        gone = alive[r - 1] & ~(alive[r] & (ids[r] == ids[r - 1]))
        old = gone & (rec["age"][r - 1] + 1 >= max_age)
        deaths_old += int(old.sum())
        deaths_other += int((gone & ~old).sum())
        ind_steps += int(same.sum())
        dm = (rec["meals"][r] - rec["meals"][r - 1]).astype(np.int64)
        dp = (rec["poison"][r] - rec["poison"][r - 1]).astype(np.int64)
        meal_n += int(dm[same & (dm > 0)].sum())
        poison_n += int(dp[same & (dp > 0)].sum())
        de_sum += float((rec["energy"][r].astype(np.float64) - rec["energy"][r - 1])[same].sum())
        nonpos += int((alive[r] & (rec["energy"][r] <= 0.0)).sum())
        alive_steps += int(alive[r].sum())
    d = max(ind_steps, 1)
    return {"steps": T, "births": births, "deaths_starve_or_killed": deaths_other, "deaths_old": deaths_old, "ind_steps": ind_steps,
            "meals_per_ind_step": meal_n / d, "poison_share": (poison_n / meal_n) if meal_n else None,
            "de_per_ind_step": de_sum / d, "nonpos_share": nonpos / max(alive_steps, 1), "meals": meal_n, "poison_meals": poison_n}


# ---------------------------------------------------------------- 기록
class Recorder:
    """스텝마다 칸별 alive · ids · energy · 끼니 · 독 끼니 · 새끼 수 · 나이를 줄로 쌓는다(줄 0 = 읽기 전 상태)."""

    def __init__(self, s, steps):
        n = s.alive.shape[0]
        T = int(steps)
        self.a = {"alive": np.zeros((T + 1, n), dtype=bool), "ids": np.zeros((T + 1, n), dtype=np.int64),
                  "energy": np.zeros((T + 1, n), dtype=np.float32), "meals": np.zeros((T + 1, n), dtype=np.int32),
                  "poison": np.zeros((T + 1, n), dtype=np.int32), "n_off": np.zeros((T + 1, n), dtype=np.int32),
                  "age": np.zeros((T + 1, n), dtype=np.int32)}
        self.put(0, s)

    def put(self, r, s):
        a = self.a
        a["alive"][r] = s.alive
        a["ids"][r] = s.ids
        a["energy"][r] = s.energy
        a["meals"][r] = s.n_meal
        a["poison"][r] = s.n_poison
        a["n_off"][r] = s.n_off
        a["age"][r] = s.age


def collect(world, steps, warmup, every, e_col):
    """steps스텝을 돌며 기록하고 표본을 모은다. 돌려주는 값: (기록, 표본 dict, 시조 칸 · id, 읽기 전 나이)."""
    s = world.s
    rec = Recorder(s, steps)
    r0 = rec.a
    max_age = int(world.cfg.max_age)
    founders = np.flatnonzero(s.alive & (s.age < max_age - 1000))
    founder = (founders.copy(), np.array(s.ids[founders], dtype=np.int64))
    hc = int(s.h.shape[1])
    keep = {k: [] for k in ("rows", "slots", "ids", "age", "nh", "hid", "obs", "act", "energy", "e_in")}
    e_err = 0.0
    e_repro = float(world.cfg.e_repro)
    for r in range(1, int(steps) + 1):
        world.step()
        rec.put(r, s)
        j = r - 1 - warmup
        if j < 0 or j % every:
            continue
        a = np.flatnonzero(s.alive & r0["alive"][r - 1] & (r0["ids"][r - 1] == s.ids))
        if not len(a):
            continue
        nh = np.array(s.n_hidden[a], dtype=np.int32)
        h = np.array(s.h[a][:, :hc], dtype=np.float32)
        h[np.arange(hc)[None, :] >= nh[:, None]] = 0.0
        keep["rows"].append(np.full(len(a), r, dtype=np.int32))
        keep["slots"].append(a.astype(np.int32))
        keep["ids"].append(np.array(s.ids[a], dtype=np.int64))
        keep["age"].append(np.array(s.age[a], dtype=np.int32))
        keep["nh"].append(nh)
        keep["hid"].append(h)
        keep["obs"].append(np.array(s.obs[a], dtype=np.float32))
        keep["act"].append(np.array(s.act[a], dtype=np.float32))
        keep["energy"].append(np.array(s.energy[a], dtype=np.float32))
        keep["e_in"].append(r0["energy"][r - 1][a].astype(np.float32))
    smp = {k: (np.concatenate(v) if v else np.zeros(0)) for k, v in keep.items()}
    if len(smp["rows"]):
        want = np.minimum(smp["e_in"] / e_repro, 2.0)
        e_err = float(np.abs(smp["obs"][:, e_col] - want).max())
    return rec.a, smp, founder, e_err


# ---------------------------------------------------------------- 읽기
def build_targets(rec, smp, ks, max_age):
    """표본마다 목표와 표본 마스크. 돌려주는 값: 순서 있는 [(이름, y, 마스크, 이진 여부)], 창 표."""
    rows, slots = smp["rows"].astype(np.int64), smp["slots"].astype(np.int64)
    uids, age = smp["ids"], smp["age"].astype(np.int64)
    kmax = max(max(ks), 20)
    d = alive_run(rec, rows, slots, uids, kmax) if len(rows) else np.zeros(0, dtype=np.int32)
    allm = np.ones(len(rows), dtype=bool)
    out = [("e_now", smp["energy"].astype(np.float64), allm, False), ("e_in", smp["e_in"].astype(np.float64), allm, False)]
    wins = {}
    for k in sorted(set(ks) | {20}):
        w = window_targets(rec, rows, slots, age, d, k, max_age)
        wins[k] = w
        if k not in ks:
            continue
        nb = w["surv"] & ~w["born"]
        out += [(f"e_{k}", w["e_k"], w["surv"], False), (f"e_{k}_nb", w["e_k"], nb, False),
                (f"de_{k}_nb", w["e_k"] - smp["energy"].astype(np.float64), nb, False),
                (f"ate_{k}", w["ate"].astype(np.float64), w["valid"], True), (f"die_{k}", w["died"].astype(np.float64), w["die_ok"], True)]
    return out, wins, d


def run_probe(smp, targets, e_col, seed):
    """목표 × 특징 묶음. 특징 묶음은 한 번만 짓고 목표마다 마스크로 자른다."""
    rng = np.random.default_rng(seed + 777)
    hid, obs = smp["hid"], smp["obs"]
    nh_cols = int(smp["nh"].max()) if len(smp["nh"]) else 0
    hid = hid[:, :max(nh_cols, 1)]
    feats = {"hid": hid, "ein": obs[:, [e_col]], "obs": obs, "obs+hid": np.concatenate([obs, hid], axis=1), "hid_shuf": hid[rng.permutation(len(hid))]}
    res = {}
    for name, y, mask, binary in targets:
        idx = np.flatnonzero(mask)
        row = {}
        for fname in FEATURE_SETS:
            if len(idx) < 50:
                row[fname] = {"n": int(len(idx)), "r2": _musd([]), "auc": _musd([]) if binary else None}
            else:
                row[fname] = probe_cv(feats[fname][idx], y[idx], smp["ids"][idx], binary=binary, seed=seed)
        res[name] = row
    within = {}
    for name, y, mask, binary in targets:
        if binary or not (name.startswith("e_") and name.endswith("_nb") or name.startswith("de_")):
            continue
        idx = np.flatnonzero(mask)
        within[name] = within_individual(hid[idx], y[idx], smp["ids"][idx])
    return res, within, nh_cols


def behavior(smp, wins, act_names):
    """③ 에너지 삼분위별 행동."""
    e = smp["energy"].astype(np.float64)
    act = smp["act"].astype(np.float64)
    thrust, turn = act[:, 0], np.abs(act[:, 1])
    w = wins[20]
    groups = tercile_groups(e)
    rows = []
    for gi, g in enumerate(groups):
        v = g & w["valid"]
        meals, pois = int(w["meals"][v].sum()), int(w["poison"][v].sum())
        rows.append({"group": TERCILES[gi], "n": int(g.sum()), "e_mean": float(e[g].mean()) if g.any() else None,
                     "thrust": float(thrust[g].mean()) if g.any() else None, "abs_turn": float(turn[g].mean()) if g.any() else None,
                     "ate20": float(w["ate"][v].mean()) if v.any() else None, "n20": int(v.sum()),
                     "poison_share20": (pois / meals) if meals else None})
    def corr(a, b):
        return None if a.std() < 1e-12 or b.std() < 1e-12 else float(np.corrcoef(a, b)[0, 1])
    others = []
    for j in range(2, act.shape[1]):
        if act[:, j].var() > 1e-12:
            others.append({"col": j, "name": act_names.get(j, f"act{j}"), "mean": float(act[:, j].mean()), "sd": float(act[:, j].std()),
                           "terciles": [float(act[g, j].mean()) if g.any() else None for g in groups]})
    return {"terciles": rows, "corr_e_thrust": corr(e, thrust), "corr_e_absturn": corr(e, turn), "other_acts": others}


def read(world, steps=3000, warmup=100, every=5, horizons=(20, 100), seed=0, act_names=None):
    cfg = world.cfg
    if getattr(cfg, "brain2_enabled", False):
        raise ValueError("옛 뇌 판만 읽는다(brain2_enabled가 켜진 세계다)")
    e_col = 2 * int(cfg.vision_sectors)
    max_age = int(cfg.max_age)
    t0 = int(world.step_no)
    ks = sorted(set(int(k) for k in horizons))
    rec, smp, founder, e_err = collect(world, steps, warmup, every, e_col)
    n = len(smp["rows"])
    if n < 100:
        raise ValueError(f"표본이 {n}개뿐이다 — 스텝 · warmup · every를 조정하라")
    targets, wins, _ = build_targets(rec, smp, ks, max_age)
    probe, within, nh_cols = run_probe(smp, targets, e_col, seed)
    pops = rec["alive"].sum(1)
    flows = window_flows(rec, max_age)
    surv = survival_counts(rec, founder, (500, 1000))
    pop_at = {int(r): int(pops[r]) for r in range(500, int(steps) + 1, 500)}
    res = {"start_step": t0, "end_step": int(world.step_no), "steps": int(steps), "warmup": int(warmup), "every": int(every), "horizons": ks, "seed": int(seed),
           "pop_mean": float(pops[1:].mean()), "pop_start": int(pops[0]), "n_samples": n, "n_individuals": int(len(np.unique(smp["ids"]))),
           "hidden_mean": float(smp["nh"].mean()), "hidden_cols": nh_cols, "n_obs": int(smp["obs"].shape[1]), "e_col": e_col,
           "starve_off": bool(getattr(cfg, "starve_off", False)), "max_age": max_age, "probe": probe, "within": within,
           "persist": {"founders": int(len(founder[0])), "alive_after": surv, "pop_at": pop_at, "flows": flows},
           "behavior": behavior(smp, wins, act_names or {}), "check": {"e_col_max_abs_err": e_err}}
    res["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    res["caveats"] = [
        "은닉 h에는 그 스텝의 입력이 이미 들어 있다 — 뇌가 읽은 제 에너지(스텝 앞 값, e_in)는 은닉이 그냥 들고 있을 수 있다. 그래서 '다음 에너지'보다 변화 de_k_nb가 더 엄한 눈금이다.",
        "e_now · e_k는 스텝 뒤의 에너지다. ein 묶음은 입력의 에너지 감각 칸 하나(스텝 앞 값 ÷ 번식 문턱, 2에서 자름 — 읽은 칸과 대조한 최대 어긋남 "
        f"{e_err:.2g})라 e_in과는 거의 같고 e_now와는 한 스텝 어긋난다.",
        "모은 probe다: 개체마다 뉴런의 뜻이 같다고 가정하고 한 선형 모양을 맞춘다. 개체 안 probe는 그 가정이 필요 없는 보조다(시간 앞 70%로 맞추고 뒤 30%로 쟀다).",
        "n_hidden이 다른 개체는 뒤 칸을 0으로 채웠다. 표준화는 학습 쪽 기준이다.",
        "표본은 같은 개체의 이어진 스텝이라 서로 닮았다 — 나눔을 개체 id 단위로 해 새어 들어감은 막았지만 표본 수가 곧 독립 표본 수는 아니다.",
        "die_k는 늙어 죽을 수 없는 표본(나이 + k < max_age)만 쓴다 — 창 안 사라짐은 굶어 죽음(또는 맞아 바닥난 죽음)이다. 굶어도 안 죽는 몸(starve_off)이면 양성이 없어 AUC가 비어 있다.",
        "ate_k는 창 안에서 살아 있던 동안 먹었는가다(죽은 스텝의 끼니는 기록에 없다). 먹음은 살아남은 정도와 얽혀 있다.",
        "출생 = 줄마다 칸의 id가 바뀐 산 칸(재주입도 든다). 죽음의 '굶어 죽음'에는 맞아서 바닥난 죽음도 섞인다. 끼니 수는 읽기 전 0에서 센 개체별 계수(n_meal · n_poison)의 변화다.",
        "e_k_nb · de_k_nb는 창 안에 출산이 없던 표본만 쓴다 — 번식으로 에너지를 쓰는 길은 빠지지만 '출산 없음'이 그 자체로 에너지 · 행동과 얽혀 있어 표본이 쏠릴 수 있다.",
        "개체 안 probe는 시간 앞 70%에서 뒤 30%로 건너가는 시험이라 에너지가 시간에 따라 흘러가면 평균이 어긋나 R²가 크게 음수가 된다 — 같은 줄의 '눈금'(앞 70% 평균만 내는 예측)과 견준다."]
    return res


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "  -  " if v is None else f"{v:.{d}f}"


def _cell(c):
    m = c["r2"]
    if m["mean"] is None:
        s = "     -     "
    else:
        s = f"{m['mean']:6.3f}±{m['sd']:.3f}"
    a = c.get("auc")
    if a is not None and a["mean"] is not None:
        s += f" (AUC {a['mean']:.2f})"
    return s


def table(res) -> str:
    ks = res["horizons"]
    k0 = 20 if 20 in ks else ks[0]
    p = res["probe"]

    def main_val(name):
        c = p.get(name, {}).get("hid")
        return None if c is None else c["r2"]["mean"]
    L = [f"스텝 {res['steps']} ({res['start_step']} → {res['end_step']}) · warmup {res['warmup']} · 표본 간격 {res['every']} · 평균 개체 {res['pop_mean']:.0f}"
         f" · 표본 {res['n_samples']} (개체 {res['n_individuals']}) · 은닉 평균 {res['hidden_mean']:.2f}(칸 {res['hidden_cols']}) · 입력 {res['n_obs']}칸 · 굶어도 안 죽음 {int(res['starve_off'])}"
         f" · 최대 메모리 {res['peak_rss_mb']:.0f}MB",
         f"\n[주 값] hid → e_{k0}_nb 의 R² {_f(main_val(f'e_{k0}_nb'))}  ·  hid → de_{k0}_nb 의 R² {_f(main_val(f'de_{k0}_nb'))}",
         "\n[① 선형 probe — 개체 id 단위 70/30 · 5번 · 시험 쪽 R² ± sd]   (표본 수는 맨 오른쪽)"]
    L.append(f"  {'목표':10s} " + " ".join(f"{f:^24s}" for f in FEATURE_SETS) + "    표본")
    for name, row in p.items():
        n = row["hid"]["n"]
        L.append(f"  {name:10s} " + " ".join(f"{_cell(row[f]):^24s}" for f in FEATURE_SETS) + f"  {n:7d}")
    L.append("\n[개체 안 probe(보조) — hid → 목표, 시간 앞 70%로 맞추고 뒤 30%로 R², 표본 150 이상인 개체]")
    for name, w in res["within"].items():
        L.append(f"  {name:10s} 개체 {w['n_ind']:4d} · R² 중앙값 {_f(w['median'])} · 사분위 [{_f(w['q1'])}, {_f(w['q3'])}] · 눈금(앞 70% 평균만 예측) 중앙값 {_f(w['baseline_median'])}")
    pe = res["persist"]
    fl = pe["flows"]
    def _sv(v):
        return "-" if v is None else f"{v} ({v / max(pe['founders'], 1):.3f})"
    L.append(f"\n[② 버티기]  시조(나이 < max_age−1000) {pe['founders']}마리: " + " · ".join(f"{n}스텝 뒤 {_sv(v)}" for n, v in pe["alive_after"].items()))
    L.append("  머릿수: " + " · ".join(f"{r}스텝 {v}" for r, v in pe["pop_at"].items()) + f" (시작 {res['pop_start']})")
    L.append(f"  창 안: 출생 {fl['births']} · 굶어(맞아) 죽음 {fl['deaths_starve_or_killed']} · 늙어 죽음 {fl['deaths_old']}")
    L.append(f"  개체-스텝당 끼니 {_f(fl['meals_per_ind_step'], 4)} · 독 끼니 몫 {_f(fl['poison_share'])} · 에너지 변화 평균 {_f(fl['de_per_ind_step'], 4)}"
             f" · 에너지 ≤ 0 이던 개체-스텝 몫 {_f(fl['nonpos_share'], 4)}")
    b = res["behavior"]
    L.append("\n[③ 에너지에 따른 행동 — 표본을 e(t) 삼분위로]   추력 · |회전| · 뒤 20스텝 안에 먹은 몫 · 그 끼니 가운데 독 몫")
    for g in b["terciles"]:
        L.append(f"  {g['group']:4s} 표본 {g['n']:7d} · e 평균 {_f(g['e_mean'])} · 추력 {_f(g['thrust'])} · |회전| {_f(g['abs_turn'])}"
                 f" · 먹음 {_f(g['ate20'])} (표본 {g['n20']}) · 독 몫 {_f(g['poison_share20'])}")
    L.append(f"  corr(e, 추력) {_f(b['corr_e_thrust'])} · corr(e, |회전|) {_f(b['corr_e_absturn'])}")
    for o in b["other_acts"]:
        L.append(f"  다른 출력 칸 {o['col']}({o['name']}): 평균 {_f(o['mean'])} sd {_f(o['sd'])} · 삼분위(낮음 · 가운데 · 높음) " + " · ".join(_f(v) for v in o["terciles"]))
    if not b["other_acts"]:
        L.append("  (추력 · 회전 밖에 분산이 있는 출력 칸 없음)")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--warmup", type=int, default=100)
    ap.add_argument("--every", type=int, default=5)
    ap.add_argument("--horizons", default="20,100", help="쉼표로 나눈 지평(스텝)")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽는 동안만 덮어쓸 설정 이름=값")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    ks = [int(x) for x in a.horizons.split(",") if x.strip()]
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import checkpoint as ckpt
    from kkumteul import config as kcfg
    p = Path(a.path)
    if p.is_dir():
        p = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)[-1][1]
    world, meta = ckpt.load(p)
    if a.set:
        world.set_config(world.cfg.with_overrides(list(a.set)))
    if getattr(world.cfg, "brain2_enabled", False):
        print("옛 뇌 판만 읽는다 — 이 세계는 brain2_enabled가 켜져 있다.")
        return 2
    act_names = {getattr(kcfg, n): n[4:].lower() for n in dir(kcfg) if n.startswith("ACT_")}
    t_start = time.time()
    res = read(world, a.steps, a.warmup, a.every, ks, a.seed, act_names)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 (체크포인트 열기 제외) · 스텝당 {res['seconds'] / max(res['steps'], 1):.3f}초 · 최대 메모리 {res['peak_rss_mb']:.0f}MB")
    print("\n[주의 · 근사]")
    for c in res["caveats"]:
        print("  - " + c)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(f"\n저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
