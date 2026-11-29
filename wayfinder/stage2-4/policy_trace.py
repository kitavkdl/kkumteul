"""정책 기록과 증류 잔차(develop 4바퀴 P41·P47): 세계를 바꾸지 않고 "행동이 지금 감각만의 함수인가"를 잰다.

    PYTHONPATH=. python wayfinder/stage2-4/policy_trace.py record <체크포인트.npz> --seed 7400 --out 기록.npz
    PYTHONPATH=. python wayfinder/stage2-4/policy_trace.py distill 기록0.npz 기록1.npz ... [--json 결과.json]
    PYTHONPATH=. python wayfinder/stage2-4/policy_trace.py readmind 기록0.npz ... [--json 결과.json]

record  체크포인트를 씨앗만 바꿔 읽고 stride 스텝마다 깬 개체의 한 순간을 적는다: 지금 감각과 1·5·20스텝 전 감각,
        스텝 전 은닉, 출력, 가장 가까운 이웃의 스텝 전 상태, 뒤 5스텝의 공격·건넴. 같은 순간에 **가짜 뇌**의 출력도 적는다.
            cut0   스텝 전 은닉을 0으로 둔 출력 — 지금 감각만의 함수(진짜 반사)
            cut1·cut5·cut20   k스텝 전 은닉을 0으로 두고 그 뒤 실제 감각을 다시 먹인 출력 — 기억이 k스텝뿐인 뇌
            stale  스텝 전 은닉 대신 같은 개체의 20스텝 더 낡은 은닉을 넣은 출력 — 낡은 속
        가짜 뇌는 세계를 움직이지 않는다(적기만 한다).
distill 추력·회전 출력을 얕은 모형(무작위 tanh 특징 + 능형 회귀, 판 안에서 개체를 갈라 따로 둔 쪽으로 잼)으로 맞춘다.
            ㄱ 지금 감각 / ㄴ + 1·5·20스텝 전 감각 / ㄷ + 가장 가까운 이웃의 스텝 전 상태(대조: 같은 스텝 안에서 섞은 이웃)
        **도구 관문**: 과녁을 cut0(진짜 반사)으로 바꾸면 ΔR²(ㄴ−ㄱ)가 0과 안 갈려야 하고, cut1(한 스텝 기억을 심은 뇌)로
        바꾸면 0 위여야 한다. 둘 다 같은 줄·같은 입력이라 달라지는 것은 과녁의 기억뿐이다.
        서술(판정 아님): 실제 출력과 가짜 뇌 출력 사이의 R² — 몇 스텝의 기억이면 실제 행동이 되살아나는가.
readmind 속(은닉)이 그 개체의 뒤 5스텝 공격·건넴을 밖으로 보이는 것(신호 둘·속도)보다 얼마나 더 맞히는가(P47 싼 확인).
        여기서 공격·건넴은 **출력이 0을 넘었는가**(하려 함)이다 — 실제로 닿아 일어난 사건이 아니다.
판정(실측 전에 적음, `sessions/develop/kkumteul-communication.md` 4바퀴 C4): 판 평균 차의 크기 > 판 간 sd의 2배.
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
from kkumteul.config import ACT_ATTACK, ACT_GIVE, ACT_SIG0, ACT_THRUST, ACT_TURN  # noqa: E402

LAGS = (1, 5, 20)
RING = max(LAGS) + 1
FUT = 5
MOVE = (ACT_THRUST, ACT_TURN)
CUTS = ("cut0", "cut1", "cut5", "cut20", "stale")


def forward(s, rows, obs, h_prev, mind: bool, Hin=None, Hrec=None):
    """kernels._think_par / stages.think_plastic의 식을 그대로(노드 섭동 잡음 없음). (은닉, 출력)을 돌려준다.
    평생 학습은 생각한 직후 Hin·Hrec을 고치므로, 그 스텝의 생각과 맞추려면 스텝 전에 뜬 사본을 준다."""
    Win = s.Win[rows].astype(np.float64)
    Wrec = s.Wrec[rows].astype(np.float64)
    if mind:
        al = s.alpha[rows][:, None, :].astype(np.float64)
        Win = Win + al * (s.Hin if Hin is None else Hin)[rows]
        Wrec = Wrec + al * (s.Hrec if Hrec is None else Hrec)[rows]
    H = Win.shape[2]
    mask = (np.arange(H)[None, :] < s.n_hidden[rows][:, None]).astype(np.float64)
    pre = s.bh[rows] + np.einsum("ri,rih->rh", obs, Win) + np.einsum("rj,rjh->rh", h_prev * mask, Wrec)
    hid = np.tanh(pre) * mask
    return hid, np.tanh(s.bout[rows] + np.einsum("roh,rh->ro", s.Wout[rows].astype(np.float64), hid))


def nearest(x, y, alive, rows, w: float, h: float, r: float):
    """rows마다 듣는 거리 r 안의 산 이웃 수와 가장 가까운 이웃의 자리 번호(없으면 -1)·거리."""
    cand = np.flatnonzero(alive)
    dx = x[rows][:, None] - x[cand][None, :]
    dy = y[rows][:, None] - y[cand][None, :]
    dx -= w * np.round(dx / w)
    dy -= h * np.round(dy / h)
    d2 = dx * dx + dy * dy
    d2[rows[:, None] == cand[None, :]] = np.inf
    cnt = (d2 <= r * r).sum(1)
    j = d2.argmin(1)
    dmin = np.sqrt(d2[np.arange(len(rows)), j])
    return cnt, np.where(dmin <= r, cand[j], -1), dmin


def record(path: Path, seed: int, steps: int = 3000, stride: int = 20, burn: int = 200,
           overrides: list[str] | None = None) -> dict:
    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"] + list(overrides or [])))
    cfg, s = world.cfg, world.s
    mind = bool(cfg.mind_enabled)
    world.run(burn)
    n, n_in, hm = s.obs.shape[0], s.obs.shape[1], s.h.shape[1]
    ring_obs = np.zeros((RING, n, n_in), dtype=np.float32)
    ring_h = np.zeros((RING, n, hm), dtype=np.float32)      # ring_h[t % RING] = t번째 스텝 **뒤** 은닉
    cont = np.zeros(n, dtype=np.int64)                      # 같은 개체가 이 자리에서 이어 산 스텝 수
    last_ids = s.ids.copy()
    keys = ("ids", "step", "obs0", "obs1", "obs5", "obs20", "h_prev", "h", "act", "nb", "nb_ok", "nb_cnt", "energy", "age",
            "fut_attack", "fut_give", "fut_ok", "sig", "speed") + CUTS
    out = {kk: [] for kk in keys}
    fit_err, pend = [], None
    for t in range(steps):
        sample = t >= RING and t % stride == 0
        if sample:
            h_prev, act_prev = s.h.copy(), s.act.copy()
            e_prev, age_prev, x0, y0 = s.energy.copy(), s.age.copy(), s.x.copy(), s.y.copy()
            alive0 = s.alive.copy()
            hin0, hrec0 = (s.Hin.copy(), s.Hrec.copy()) if mind else (None, None)   # 이 스텝의 생각이 쓴 배운 가중치
        world.step()
        same = s.alive & (s.ids == last_ids)
        cont = np.where(same, cont + 1, 0)
        last_ids = s.ids.copy()
        ring_obs[t % RING] = s.obs
        h_stale = ring_h[t % RING].copy() if sample else None   # 덮어쓰기 전: t−21번째 스텝 뒤 은닉(진짜 스텝 전 은닉보다 20스텝 낡음)
        ring_h[t % RING] = s.h
        if pend is not None:                                # 앞 표본의 뒤 5스텝 공격·건넴
            rows_p, ids_p = pend["rows"], pend["ids"]
            ok = s.alive[rows_p] & (s.ids[rows_p] == ids_p)
            pend["ok"] &= ok
            pend["attack"] |= ok & (s.act[rows_p, ACT_ATTACK] > 0.0) if s.act.shape[1] > ACT_ATTACK else False
            pend["give"] |= ok & (s.act[rows_p, ACT_GIVE] > 0.0)
            pend["left"] -= 1
            if pend["left"] == 0:
                out["fut_attack"].append(pend["attack"]); out["fut_give"].append(pend["give"])
                out["fut_ok"].append(pend["ok"])
                pend = None
        if not sample:
            continue
        rows = np.flatnonzero(same & (cont > RING) & (s.asleep <= 0.0))
        if len(rows) < 10:
            continue
        ob = lambda lag: ring_obs[(t - lag) % RING][rows].astype(np.float64)   # noqa: E731
        obs0 = ob(0)
        hp = h_prev[rows].astype(np.float64)
        fw = lambda o, hh: forward(s, rows, o, hh, mind, hin0, hrec0)   # noqa: E731 (과거 스텝도 이 사본으로 — 어림)
        _, full = fw(obs0, hp)
        fit_err.append(float(np.abs(full - s.act[rows]).max()))
        cuts = {}
        for kcut in (0, 1, 5, 20):
            hid = np.zeros_like(hp)
            for lag in range(kcut, 0, -1):                  # t−k … t−1의 감각을 차례로 먹인다
                hid, _ = fw(ob(lag), hid)
            cuts[f"cut{kcut}"] = fw(obs0, hid)[1]
        cuts["stale"] = fw(obs0, h_stale[rows].astype(np.float64))[1]
        cnt, j, _ = nearest(x0, y0, alive0, rows, cfg.world_w, cfg.world_h, cfg.hear_range)
        okj = j >= 0
        jj = np.where(okj, j, 0)
        nb = np.column_stack([e_prev[jj] / cfg.e_repro, age_prev[jj] / cfg.max_age, act_prev[jj], h_prev[jj]])
        nb[~okj] = 0.0
        out["ids"].append(s.ids[rows].copy()); out["step"].append(np.full(len(rows), t, dtype=np.int32))
        out["obs0"].append(obs0); out["obs1"].append(ob(1)); out["obs5"].append(ob(5)); out["obs20"].append(ob(20))
        out["h_prev"].append(hp); out["h"].append(s.h[rows].copy()); out["act"].append(s.act[rows].copy())
        out["nb"].append(nb); out["nb_ok"].append(okj); out["nb_cnt"].append(cnt)
        out["energy"].append(s.energy[rows] / cfg.e_repro); out["age"].append(s.age[rows] / cfg.max_age)
        out["sig"].append(s.sig[rows].copy()); out["speed"].append(np.hypot(s.vx[rows], s.vy[rows]))
        for kk in CUTS:
            out[kk].append(cuts[kk])
        pend = {"rows": rows, "ids": s.ids[rows].copy(), "ok": np.ones(len(rows), dtype=bool),
                "attack": np.zeros(len(rows), dtype=bool), "give": np.zeros(len(rows), dtype=bool), "left": FUT}
    nfull = len(out["fut_ok"])                              # 뒤 5스텝을 다 본 표본까지만 남긴다
    arr = {}
    for kk in keys:
        v = out[kk][:nfull]
        arr[kk] = np.concatenate(v) if v else np.zeros(0)
        if arr[kk].dtype == np.float64:
            arr[kk] = arr[kk].astype(np.float32)
    arr["meta"] = np.array(json.dumps({"ckpt": path.name, "seed": seed, "steps": steps, "stride": stride,
                                       "forward_check_max_err": max(fit_err) if fit_err else None,
                                       "n_in": int(n_in), "mind": mind, "overrides": list(overrides or []),
                                       "taste_cols": ([int(cfg.taste_in0), int(cfg.taste_in0) + 10]
                                                      if cfg.taste_enabled else None)}))
    return arr


# ---- 얕은 모형: 무작위 tanh 특징 + 능형 회귀 ----
def _std(x_tr, x_te):
    mu, sd = x_tr.mean(0), x_tr.std(0)
    sd = np.where(sd < 1e-6, 1.0, sd)
    return (x_tr - mu) / sd, (x_te - mu) / sd


def features(x_tr, x_te, n_feat: int, seed: int):
    """입력을 표준화해 그대로 + 무작위 tanh 특징 n_feat개. 같은 seed면 같은 특징(겹쳐 쌓는 모형이 앞 모형을 품게)."""
    a, b = _std(x_tr.astype(np.float64), x_te.astype(np.float64))
    rng = np.random.default_rng(seed)
    w = rng.standard_normal((a.shape[1], n_feat)) / math.sqrt(a.shape[1]) * 1.5
    c = rng.standard_normal(n_feat) * 0.5
    return np.column_stack([a, np.tanh(a @ w + c)]), np.column_stack([b, np.tanh(b @ w + c)])


def ridge_r2(z_tr, y_tr, z_te, y_te, lam: float = 1.0) -> np.ndarray:
    """능형 회귀를 따로 둔 쪽에 재어 과녁 열마다 R²."""
    mu = y_tr.mean(0)
    zt = np.column_stack([z_tr, np.ones(len(z_tr))])
    g = zt.T @ zt
    g[np.arange(g.shape[0] - 1), np.arange(g.shape[0] - 1)] += lam * len(z_tr) / 1000.0
    w = np.linalg.solve(g, zt.T @ (y_tr - mu))
    pred = np.column_stack([z_te, np.ones(len(z_te))]) @ w + mu
    return 1.0 - ((y_te - pred) ** 2).sum(0) / ((y_te - y_te.mean(0)) ** 2).sum(0)


def split_ids(ids: np.ndarray, seed: int, test: float = 0.3) -> np.ndarray:
    """개체 단위로 가른다(같은 개체의 줄이 양쪽에 걸치지 않게). True = 따로 둔 쪽."""
    uniq = np.unique(ids)
    rng = np.random.default_rng(seed)
    te = set(rng.permutation(uniq)[: int(round(test * len(uniq)))].tolist())
    return np.fromiter((i in te for i in ids.tolist()), dtype=bool, count=len(ids))


def distill_rep(d: dict, seed: int = 0, n_feat: int = 300, hide: tuple[int, int] | None = None) -> dict:
    """hide=(a, b)면 지금 감각에서 a~b−1 칸을 뺀 모형도 맞춰, 그 칸이 보태는 몫 dHide를 낸다(맛 기억 계통의 양성 대조)."""
    te = split_ids(d["ids"], seed)
    tr = ~te
    rng = np.random.default_rng(seed + 1)
    blocks = {"now": d["obs0"], "past": np.column_stack([d["obs1"], d["obs5"], d["obs20"]]),
              "nb": np.column_stack([d["nb"], d["nb_ok"], d["nb_cnt"]])}
    # 섞은 이웃: 같은 스텝 안에서 다른 줄의 이웃 묶음을 받는다
    perm = np.arange(len(te))
    for t in np.unique(d["step"]):
        m = np.flatnonzero(d["step"] == t)
        perm[m] = rng.permutation(m)
    blocks["nb_shuf"] = blocks["nb"][perm]
    z = {}
    for i, (name, x) in enumerate(blocks.items()):
        z[name] = features(x[tr], x[te], n_feat, 100 + (2 if name == "nb_shuf" else i))
    stack = lambda names: tuple(np.column_stack([z[nm][side] for nm in names]) for side in (0, 1))  # noqa: E731
    models = {"A": stack(["now"]), "B": stack(["now", "past"]), "C": stack(["now", "past", "nb"]),
              "Cs": stack(["now", "past", "nb_shuf"])}
    res = {}
    for target in ("act",) + CUTS:
        y = d[target][:, MOVE].astype(np.float64)
        r2 = {m: ridge_r2(a, y[tr], b, y[te]) for m, (a, b) in models.items()}
        res[target] = {"R2_A": r2["A"].tolist(), "R2_B": r2["B"].tolist(), "R2_C": r2["C"].tolist(),
                       "dB": float((r2["B"] - r2["A"]).mean()), "dC": float((r2["C"] - r2["B"]).mean()),
                       "dC_shuf": float((r2["Cs"] - r2["B"]).mean()),
                       "dC_net": float((r2["C"] - r2["Cs"]).mean())}
    # 서술: 가짜 뇌가 실제 출력을 얼마나 되살리나(개체별 식 그대로 — 모형 없음)
    y = d["act"][:, MOVE].astype(np.float64)
    den = ((y - y.mean(0)) ** 2).sum(0)
    res["exact_R2"] = {kk: (1.0 - ((y - d[kk][:, MOVE]) ** 2).sum(0) / den).tolist() for kk in CUTS}
    if hide:
        keep = np.ones(d["obs0"].shape[1], dtype=bool); keep[hide[0]:hide[1]] = False
        zh = features(d["obs0"][tr][:, keep], d["obs0"][te][:, keep], n_feat, 100)
        rng2 = np.random.default_rng(seed + 3)          # 대조: 그 칸을 줄끼리 섞어 넣은 모형
        shuf = d["obs0"].copy(); shuf[:, hide[0]:hide[1]] = shuf[rng2.permutation(len(shuf)), hide[0]:hide[1]]
        zs = features(shuf[tr], shuf[te], n_feat, 100)
        r_full = ridge_r2(z["now"][0], y[tr], z["now"][1], y[te])
        res["hide"] = {"dHide": float((r_full - ridge_r2(zh[0], y[tr], zh[1], y[te])).mean()),
                       "dShuf": float((r_full - ridge_r2(zs[0], y[tr], zs[1], y[te])).mean())}
    res["rows"] = int(len(te)); res["test_rows"] = int(te.sum()); res["individuals"] = int(len(np.unique(d["ids"])))
    return res


def msd(v) -> dict:
    x = np.asarray(v, dtype=float)
    sd = float(x.std(ddof=1)) if len(x) > 1 else math.nan
    return {"mean": float(x.mean()), "sd": sd, "distinct": bool(len(x) > 1 and abs(x.mean()) > 2.0 * sd),
            "per_rep": x.tolist()}


def distill_summary(reps: list[dict]) -> dict:
    out = {}
    for target in ("act",) + CUTS:
        out[target] = {kk: msd([r[target][kk] for r in reps]) for kk in ("dB", "dC", "dC_shuf", "dC_net")}
        out[target]["R2_A"] = msd([float(np.mean(r[target]["R2_A"])) for r in reps])
    out["exact_R2"] = {kk: msd([float(np.mean(r["exact_R2"][kk])) for r in reps]) for kk in CUTS}
    g0, g1 = out["cut0"]["dB"], out["cut1"]["dB"]
    # 관문: 반사 과녁은 0 **위로** 갈리지 않아야 한다(따로 둔 쪽에서 재므로 쓸모없는 입력을 더하면 0 아래로 갈 수 있다)
    null_ok = not (g0["distinct"] and g0["mean"] > 0)
    planted_ok = bool(g1["distinct"] and g1["mean"] > 0)
    out["gate"] = {"reflex_null_ok": null_ok, "planted_ok": planted_ok, "ok": bool(null_ok and planted_ok)}
    if all("hide" in r for r in reps):
        out["hide"] = {kk: msd([r["hide"][kk] for r in reps]) for kk in ("dHide", "dShuf")}
    return out


# ---- P47 싼 확인: 속이 뒤 5스텝의 공격·건넴을 밖보다 더 맞히나 ----
def _auc(score: np.ndarray, y: np.ndarray) -> float:
    pos, neg = int(y.sum()), int((~y).sum())
    if pos == 0 or neg == 0:
        return math.nan
    order = np.argsort(score, kind="mergesort")
    rank = np.empty(len(score)); rank[order] = np.arange(1, len(score) + 1)
    return float((rank[y].sum() - pos * (pos + 1) / 2) / (pos * neg))


def readmind_rep(d: dict, seed: int = 0, n_feat: int = 200) -> dict:
    ok = d["fut_ok"].astype(bool)
    te = split_ids(d["ids"], seed)
    rng = np.random.default_rng(seed + 2)
    outside = np.column_stack([d["sig"], d["speed"], d["act"][:, [ACT_SIG0, ACT_SIG0 + 1]]])
    inside = d["h"]                                        # 스텝 뒤 은닉 — 밖(신호·속도)과 같은 순간
    perm = np.arange(len(te))
    for t in np.unique(d["step"]):
        m = np.flatnonzero(d["step"] == t)
        perm[m] = rng.permutation(m)
    res = {}
    for name in ("attack", "give"):
        y = d[f"fut_{name}"].astype(bool)
        tr_m, te_m = ok & ~te, ok & te
        res[name] = {"rate": float(y[ok].mean())}
        if y[tr_m].sum() < 20 or y[te_m].sum() < 20 or (~y[te_m]).sum() < 20:
            res[name]["note"] = "사건이 모자라 못 잼"
            continue
        yy = y.astype(np.float64)[:, None]
        zo = features(outside[tr_m], outside[te_m], n_feat, 201)
        zi = features(inside[tr_m], inside[te_m], n_feat, 202)
        zs = features(inside[perm][tr_m], inside[perm][te_m], n_feat, 202)

        def auc(parts):
            a = np.column_stack([p[0] for p in parts]); b = np.column_stack([p[1] for p in parts])
            mu = yy[tr_m].mean(0)
            zt = np.column_stack([a, np.ones(len(a))])
            g = zt.T @ zt
            g[np.arange(g.shape[0] - 1), np.arange(g.shape[0] - 1)] += len(a) / 1000.0
            w = np.linalg.solve(g, zt.T @ (yy[tr_m] - mu))
            return _auc((np.column_stack([b, np.ones(len(b))]) @ w)[:, 0], y[te_m])

        a_out, a_in, a_sh = auc([zo]), auc([zo, zi]), auc([zo, zs])
        res[name].update({"auc_outside": a_out, "auc_with_inside": a_in, "auc_with_shuffled": a_sh,
                          "gain": a_in - a_out, "gain_net": a_in - a_sh})
    return res


def load(path: Path, max_rows: int = 0, seed: int = 0) -> dict:
    """기록 한 판을 읽는다. max_rows > 0이고 줄이 더 많으면 줄을 무작위로 솎는다(순서 유지) — 16만 줄을 통째로 맞추면
    특징 행렬이 수 GB라 메모리 상한을 넘는다."""
    with np.load(path, allow_pickle=False) as f:
        d = {kk: f[kk] for kk in f.files}
    n = len(d["ids"])
    if max_rows and n > max_rows:
        keep = np.sort(np.random.default_rng(seed + 77).choice(n, size=max_rows, replace=False))
        d = {kk: (v[keep] if getattr(v, "ndim", 0) >= 1 and v.shape[0] == n else v) for kk, v in d.items()}
    return d


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("ckpt", type=Path)
    r.add_argument("--seed", type=int, default=7400)
    r.add_argument("--steps", type=int, default=3000)
    r.add_argument("--stride", type=int, default=20)
    r.add_argument("--set", action="append", default=[], dest="overrides")
    r.add_argument("--out", type=Path, required=True)
    for name in ("distill", "readmind"):
        p = sub.add_parser(name)
        p.add_argument("traces", type=Path, nargs="+")
        p.add_argument("--json", type=Path)
        p.add_argument("--max-rows", type=int, default=40000, help="판마다 쓸 줄 수 상한(0 = 전부)")
        if name == "distill":
            p.add_argument("--hide", help="지금 감각에서 뺄 칸 a:b(맛 기억 계통의 맛 블록)")
    a = ap.parse_args(argv)
    if a.cmd == "record":
        arr = record(a.ckpt, a.seed, a.steps, a.stride, overrides=a.overrides)
        a.out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(a.out, **arr)
        print(f"{a.out.name}: 줄 {len(arr['ids'])}, 개체 {len(np.unique(arr['ids']))}, {str(arr['meta'])}", file=sys.stderr)
        return 0
    hide = tuple(int(v) for v in a.hide.split(":")) if getattr(a, "hide", None) else None
    reps = []
    for i, p in enumerate(a.traces):
        d = load(p, a.max_rows, i)
        reps.append(distill_rep(d, seed=i, hide=hide) if a.cmd == "distill" else readmind_rep(d, seed=i))
        del d
        print(f"{p.name} 끝", file=sys.stderr, flush=True)
    if a.cmd == "distill":
        summ = distill_summary(reps)
        f = lambda m: f"{m['mean']:+.4f} ±sd {m['sd']:.4f}{' 구별' if m['distinct'] else ''}"   # noqa: E731
        print(f"{'과녁':7s} {'R²(ㄱ)':>22s} | {'ΔR²(ㄴ−ㄱ)':>24s} | {'ΔR²(ㄷ−ㄴ)':>24s} | {'섞은 이웃':>22s} | {'ㄷ − 섞은':>22s}")
        for target in ("act",) + CUTS:
            row = summ[target]
            print(f"{target:7s} {f(row['R2_A']):>22s} | {f(row['dB']):>24s} | {f(row['dC']):>24s} | "
                  f"{f(row['dC_shuf']):>22s} | {f(row['dC_net']):>22s}")
        print("가짜 뇌가 실제 출력을 되살린 R²: " + " · ".join(f"{kk} {summ['exact_R2'][kk]['mean']:.3f}" for kk in CUTS))
        print(f"도구 관문: {summ['gate']}")
        if "hide" in summ:
            print(f"뺀 칸이 보태는 R²: {f(summ['hide']['dHide'])} · 섞어 넣은 것과의 차: {f(summ['hide']['dShuf'])}")
    else:
        summ = {}
        for name in ("attack", "give"):
            good = [r[name] for r in reps if "gain" in r[name]]
            summ[name] = {"rate": msd([r[name]["rate"] for r in reps]), "measured_reps": len(good)}
            if len(good) > 1:
                for kk in ("auc_outside", "auc_with_inside", "auc_with_shuffled", "gain", "gain_net"):
                    summ[name][kk] = msd([g[kk] for g in good])
            print(name, json.dumps({kk: (round(v["mean"], 4), round(v["sd"], 4), v["distinct"]) if isinstance(v, dict)
                                    else v for kk, v in summ[name].items()}, ensure_ascii=False))
    if a.json:
        a.json.write_text(json.dumps({"reps": reps, "summary": summ}, indent=1, ensure_ascii=False, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
