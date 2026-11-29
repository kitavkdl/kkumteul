"""신호 묶임 읽기(P20 둘째 계단의 닫는 읽기 — 서술용, 판정 아님): 낸 신호 2번의 부호가 들은 신호 2번에 얼마나 묶여 있나.

    PYTHONPATH=. python wayfinder/stage2-4/signal_bind.py <체크포인트.npz> --reps 6 --seed 7500 --json <파일>

체크포인트를 씨앗만 바꿔 읽고 둘째 계단과 같은 터줏대감을 얹어(놀이 없음, elder-none) 돌리면서, stride 스텝마다 깬 보통
개체의 뇌를 **따로 떼어** 다시 계산한다(세계는 안 바뀐다). 들은 신호 2번 두 칸(앞·뒤)만 바꿔 끼운다.
    flip   실제로 들은 값의 부호만 반대로(크기는 실제 그대로)
    v<값>  두 칸을 +값과 −값으로(예: v0.4 — 터줏대감 두셋만 들릴 때 어림, v1.0 — 상한)
바꿔 끼운 값은 k스텝(1·5·20) 동안 붙든다. 그 사이 다른 감각은 실제 그대로, 속(은닉)은 k스텝 전 실제 값에서 다시 굴린다.

재는 것(팔 × k마다)
    follow 들은 부호 쪽으로 낸 부호가 바뀐 몫 · anti 반대쪽으로 바뀐 몫 · fixed 안 바뀐 몫 · net = follow − anti
    swing  두 값 사이에서 출력의 tanh 앞 값이 움직인 크기의 절반(중앙값) · margin 실제 tanh 앞 값의 크기(중앙값)
    ind_*  개체별 평균 기울기(부호 있는 swing)의 분위수 — 선택이 집을 변이가 있나
그리고 듣기 2번 입력 가중치의 크기 대 다른 입력(w_hear2 ÷ w_other).

설계·예측: `sessions/develop/kkumteul-communication.md` "신호 묶임 읽기".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import convention as cv  # noqa: E402
import policy_trace as pt  # noqa: E402
from kkumteul.config import ACT_SIG0, IN_HEAR, N_INTERNAL  # noqa: E402

OUT = ACT_SIG0 + 1          # 신호 2번 출력
KS = (1, 5, 20)
RING = max(KS) + 1
MATCH_TOL = 1e-3            # 바꿔 끼우지 않고 되돌린 출력이 실제와 이만큼 안에서 같아야 그 줄을 쓴다


def hear2_cols(cfg) -> list[int]:
    """들은 신호 2번(앞·뒤)의 입력 칸 번호."""
    b = 2 * cfg.vision_sectors + N_INTERNAL
    return [b + IN_HEAR + 2, b + IN_HEAR + 3]


def swap(obs, cols, how):
    """들은 신호 2번 칸만 바꾼 사본. how: "keep" · "flip" · 실수(두 칸을 그 값으로)."""
    if how == "keep":
        return obs
    o = obs.copy()
    if how == "flip":
        o[:, cols] = -o[:, cols]
    else:
        o[:, cols] = float(how)
    return o


class Brain:
    """rows의 뇌를 한 번만 떠 둔 것(`policy_trace.forward`와 같은 식 — 표본마다 가중치를 다시 뜨지 않으려고)."""

    def __init__(self, s, rows, mind: bool, hin=None, hrec=None):
        win, wrec = s.Win[rows].astype(np.float64), s.Wrec[rows].astype(np.float64)
        if mind:
            al = s.alpha[rows][:, None, :].astype(np.float64)
            win = win + al * (s.Hin if hin is None else hin)[rows]
            wrec = wrec + al * (s.Hrec if hrec is None else hrec)[rows]
        self.win, self.wrec = win, wrec
        self.mask = (np.arange(win.shape[2])[None, :] < s.n_hidden[rows][:, None]).astype(np.float64)
        self.bh = np.asarray(s.bh[rows], dtype=np.float64)
        self.wout = s.Wout[rows][:, OUT, :].astype(np.float64)
        self.bout = np.asarray(s.bout[rows], dtype=np.float64)[:, OUT]

    def step(self, obs, hid):
        pre = self.bh + np.einsum("ri,rih->rh", obs, self.win) + np.einsum("rj,rjh->rh", hid * self.mask, self.wrec)
        return np.tanh(pre) * self.mask

    def z(self, hid):
        return self.bout + np.einsum("rh,rh->r", self.wout, hid)


def replay(brain: Brain, obs_seq, hid0, cols, how):
    """hid0에서 시작해 obs_seq(오래된 것부터)를 차례로 먹인 끝 스텝의 신호 2번 (tanh 앞 값, 출력)."""
    hid = hid0
    for o in obs_seq:
        hid = brain.step(swap(o, cols, how), hid)
    z = brain.z(hid)
    return z, np.tanh(z)


def bind_counts(z_pos, z_neg) -> dict:
    """들은 값이 양일 때(z_pos)와 음일 때(z_neg)의 tanh 앞 값 → 따름·거꾸로·굳음의 수."""
    up, dn = z_pos > 0.0, z_neg > 0.0
    return {"n": int(len(z_pos)), "follow": int((up & ~dn).sum()), "anti": int((~up & dn).sum()),
            "fixed_pos": int((up & dn).sum()), "fixed_neg": int((~up & ~dn).sum())}


class Arm:
    """한 팔 × 한 k의 누적."""

    def __init__(self):
        self.c = {k: 0 for k in ("n", "follow", "anti", "fixed_pos", "fixed_neg")}
        self.half, self.ids = [], []

    def add(self, z_pos, z_neg, ids) -> None:
        for k, v in bind_counts(z_pos, z_neg).items():
            self.c[k] += v
        self.half.append((z_pos - z_neg) / 2.0)
        self.ids.append(ids)

    def row(self) -> dict:
        n = self.c["n"]
        if n == 0:
            return {"n": 0}
        half, ids = np.concatenate(self.half), np.concatenate(self.ids)
        _, inv = np.unique(ids, return_inverse=True)
        ind = np.bincount(inv, weights=half) / np.bincount(inv)          # 개체별 평균 기울기(부호 있음)
        q = np.quantile(ind, [0.1, 0.5, 0.9])
        f, a = self.c["follow"] / n, self.c["anti"] / n
        return {"n": n, "follow": f, "anti": a, "net": f - a, "fixed": 1.0 - f - a,
                "fixed_pos": self.c["fixed_pos"] / n, "fixed_neg": self.c["fixed_neg"] / n,
                "swing": float(np.median(np.abs(half))), "swing_mean": float(np.abs(half).mean()),
                "slope_mean": float(half.mean()),
                "ind_q10": float(q[0]), "ind_q50": float(q[1]), "ind_q90": float(q[2]),
                "ind_pos": float((ind > 0.0).mean()), "n_ind": int(len(ind))}


def weight_ratio(s, rows, cols) -> dict:
    """듣기 2번 입력 가중치의 평균 크기 대 나머지 입력(쓰는 은닉만)."""
    win = np.abs(s.Win[rows].astype(np.float64))
    mask = np.arange(win.shape[2])[None, :] < s.n_hidden[rows][:, None]
    cnt = mask.sum()
    if cnt == 0:
        return {"w_hear2": 0.0, "w_other": 0.0}
    other = [c for c in range(win.shape[1]) if c not in cols]
    return {"w_hear2": float((win[:, cols, :] * mask[:, None, :]).sum() / (cnt * len(cols))),
            "w_other": float((win[:, other, :] * mask[:, None, :]).sum() / (cnt * len(other)))}


def run_rep(path: Path, seed: int, steps: int, stride: int, burn: int, levels: list[float]) -> dict:
    from kkumteul import checkpoint as ckpt

    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    mind = bool(cfg.mind_enabled)
    cols = hear2_cols(cfg)
    regions = cv.Regions(seed, cfg.world_w, cfg.world_h)
    n, n_in, hm = s.obs.shape[0], s.obs.shape[1], s.h.shape[1]
    ring_obs = np.zeros((RING, n, n_in), dtype=np.float32)
    ring_h = np.zeros((RING, n, hm), dtype=np.float32)      # ring_h[t % RING] = t번째 스텝 뒤 은닉
    cont = np.zeros(n, dtype=np.int64)
    last_ids = s.ids.copy()
    names = ["flip"] + [f"v{v:g}" for v in levels]
    arms = {(a, k): Arm() for a in names for k in KS}
    kept = {k: [0, 0] for k in KS}
    margin, heard, wr, n_rows = [], [], [], 0
    for t in range(1, burn + steps + 1):
        sample = t > burn + RING and t % stride == 0
        hin0, hrec0 = (s.Hin.copy(), s.Hrec.copy()) if (sample and mind) else (None, None)
        world.step()
        same = s.alive & (s.ids == last_ids)
        cont = np.where(same, cont + 1, 0)
        last_ids = s.ids.copy()
        ring_obs[t % RING] = s.obs
        ring_h[t % RING] = s.h
        if sample:
            rows = np.flatnonzero(same & (cont > RING) & (s.asleep <= 0.0) & ~cv.elder_mask(s.ids))
            if len(rows) >= 10:
                act = s.act[rows, OUT].astype(np.float64)
                brain = Brain(s, rows, mind, hin0, hrec0)
                for k in KS:
                    seq = [ring_obs[(t - lag) % RING][rows].astype(np.float64) for lag in range(k - 1, -1, -1)]
                    hid0 = ring_h[(t - k) % RING][rows].astype(np.float64)
                    rp = lambda how, q=seq, h0=hid0: replay(brain, q, h0, cols, how)   # noqa: E731
                    z_keep, o_keep = rp("keep")
                    ok = np.abs(o_keep - act) < MATCH_TOL          # 그 사이 잠든 개체 등은 되돌린 값이 안 맞는다
                    kept[k][0] += int(ok.sum()); kept[k][1] += len(rows)
                    if ok.sum() < 5:
                        continue
                    ids = s.ids[rows][ok]
                    if k == 1:
                        margin.append(np.abs(z_keep[ok]))
                        heard.append(np.abs(seq[-1][ok][:, cols]).max(1))
                        wr.append(weight_ratio(s, rows[ok], cols)); n_rows += int(ok.sum())
                    g = seq[-1][:, cols].sum(1)                     # 지금 들은 신호 2번의 순 부호(앞 + 뒤)
                    z_flip, _ = rp("flip")
                    has = ok & (g != 0.0)
                    zp = np.where(g > 0.0, z_keep, z_flip)          # 들은 값이 양인 쪽
                    zn = np.where(g > 0.0, z_flip, z_keep)
                    arms[("flip", k)].add(zp[has], zn[has], s.ids[rows][has])
                    for v in levels:
                        zp, _ = rp(v)
                        zn, _ = rp(-v)
                        arms[(f"v{v:g}", k)].add(zp[ok], zn[ok], ids)
        cv.play_elder(world, "elder-none", 0.0, regions, t)        # 터줏대감의 신호만 얹는다(다음 스텝에 들린다)
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    out = {"seed": seed, "pop": int(s.alive.sum()), "rows_k1": n_rows,
           "margin": float(np.median(np.concatenate(margin))) if margin else None,
           "heard_abs": float(np.median(np.concatenate(heard))) if heard else None,
           "w_hear2": float(np.mean([w["w_hear2"] for w in wr])) if wr else None,
           "w_other": float(np.mean([w["w_other"] for w in wr])) if wr else None,
           "kept": {str(k): (kept[k][0] / kept[k][1] if kept[k][1] else None) for k in KS},
           "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0,
           "arms": {f"{a}@{k}": arms[(a, k)].row() for a in names for k in KS}}
    return out


def summarize(reps: list[dict]) -> dict:
    msd = lambda v: {"mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0}   # noqa: E731
    out = {k: msd([r[k] for r in reps]) for k in ("margin", "heard_abs", "w_hear2", "w_other")}
    out["kept"] = {k: msd([r["kept"][k] for r in reps]) for k in reps[0]["kept"]}
    out["arms"] = {}
    for name in reps[0]["arms"]:
        keys = [k for k in reps[0]["arms"][name] if k not in ("n", "n_ind")]
        out["arms"][name] = {k: msd([r["arms"][name][k] for r in reps]) for k in keys}
        out["arms"][name]["n"] = int(sum(r["arms"][name]["n"] for r in reps))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7500)
    ap.add_argument("--steps", type=int, default=1500)
    ap.add_argument("--stride", type=int, default=20)
    ap.add_argument("--burn", type=int, default=200)
    ap.add_argument("--levels", default="0.4,1.0")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    levels = [float(x) for x in a.levels.split(",") if x]
    reps = []
    for r in range(a.reps):
        rep = run_rep(a.ckpt, a.seed + r, a.steps, a.stride, a.burn, levels)
        reps.append(rep)
        f1 = rep["arms"]["flip@1"]
        print(f"판 {r}: 줄 {rep['rows_k1']} 여유 {rep['margin']:.3f} flip@1 순 따름 {f1['net']:+.4f} 굳음 {f1['fixed']:.3f} "
              f"흔들림 {f1['swing']:.4f} 남긴 몫 {rep['kept']}", file=sys.stderr, flush=True)
    out = {"ckpt": a.ckpt.name, "seed": a.seed, "steps": a.steps, "stride": a.stride, "burn": a.burn, "levels": levels,
           "reps": reps, "summary": summarize(reps)}
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    sm = out["summary"]
    print(f"여유 {sm['margin']['mean']:.3f} · 들은 크기 {sm['heard_abs']['mean']:.3f} · "
          f"가중치 듣기2 {sm['w_hear2']['mean']:.4f} 대 나머지 {sm['w_other']['mean']:.4f}")
    for name, v in sm["arms"].items():
        print(f"{name}: 따름 {v['follow']['mean']:.4f} 거꾸로 {v['anti']['mean']:.4f} 순 {v['net']['mean']:+.4f} ± {v['net']['sd']:.4f} "
              f"굳음 {v['fixed']['mean']:.3f} 흔들림 {v['swing']['mean']:.4f}(평균 {v['swing_mean']['mean']:.3f}) "
              f"개체 기울기 {v['ind_q10']['mean']:+.3f}/{v['ind_q50']['mean']:+.3f}/{v['ind_q90']['mean']:+.3f} "
              f"양인 개체 {v['ind_pos']['mean']:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
