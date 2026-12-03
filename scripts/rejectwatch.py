"""친 개체가 덤불 곁에 오면 남들이 피하는가(따돌림의 싹) — 짝 거절을 짓기 전에 있는 판에서 먼저 읽는 도구.

체크포인트를 열어 N스텝 더 돌리며 스텝마다 개체별로 "어느 덤불 곁(bush_reach 안)에 있나 · 이번 스텝에 먹은 양 · 마지막으로 남을 친 스텝"을 모은다.
세계의 동작은 바꾸지 않는다(누가 쳤나 hitby_*는 계수가 켜져야 적히므로 꺼진 세계면 norm_measure만 켠다).

    python scripts/rejectwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 4000] [--recent 50] [--horizon 10]
                                  [--code <코드 사본 폴더>] [--set 이름=값 ...] [--boot 2000] [--out 결과.json]

물음 둘:
  ⓐ 도착 사건 = 개체 i가 덤불 k 곁에 새로 들어옴(앞 스텝에는 k 곁이 아니었음). 앞 스텝에 k 곁에 있던 다른 개체들(곁 무리)이
     H스텝 뒤에 k 곁을 떠나 있는 몫 · H스텝 동안 먹은 양을, i가 최근 R스텝 안에 남을 친 개체(친 개체)일 때와 아닐 때로 가른다.
     같은 덤불끼리 견주려고 두 갈래 도착이 모두 있는 덤불만 쓴다. 비 = 친 개체 도착 ÷ 안 친 개체 도착, 구간은 사건 부트스트랩(2.5 ~ 97.5%).
  ⓑ 친 개체가 끼니를 잃는가: 개체-스텝마다 "덤불 곁에서 먹은 양"(덤불 곁에 있던 스텝의 먹은 양 — 곁의 보통 먹이도 섞인다)을
     최근 R스텝 안에 친 창 대 안 친 창으로 가른다. 두 창에 모두 min_n스텝 이상 있는 개체만(개체 안 짝 비교) · 부트스트랩은 개체 단위.
덧: 덤불 곁 · 뜯을 수 있는 개체-스텝 가운데 쥐기 출력(act[ACT_CARRY] > 0)을 낸 몫 — '연다'로 쓸 통로의 바탕값.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def wdiff(d, size):
    return d - size * np.round(d / size)


def nearest_bush(x, y, bx, by, reach2, W, H):
    """개체마다 곁(reach 안)의 덤불 번호(가장 가까운 것, 없으면 −1)."""
    dx = wdiff(x[:, None] - bx[None, :], W)
    dy = wdiff(y[:, None] - by[None, :], H)
    d2 = dx * dx + dy * dy
    k = d2.argmin(1)
    ok = d2[np.arange(len(x)), k] <= reach2
    return np.where(ok, k, -1).astype(np.int16)


def collect(world, steps: int) -> dict:
    """steps만큼 돌리며 스텝마다 산 개체의 (id, 덤불, 먹은 양, 이번 스텝 친 여부, 뜯을 수 있음, 쥐기 출력)을 모은다."""
    from kkumteul.bush import bush_xy
    from kkumteul.config import ACT_CARRY
    cfg = world.cfg
    if not cfg.bush_enabled:
        raise ValueError("덤불(bush_enabled)이 꺼진 세계다")
    if not cfg.norm_measure and not getattr(cfg, "norm_enabled", False) and getattr(cfg, "attack_team_steps", 0) <= 0:
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    W, H = float(cfg.world_w), float(cfg.world_h)
    bx, by = bush_xy(cfg)
    reach2 = float(cfg.bush_reach) ** 2
    e_max = float(cfg.e_max)
    has_carry = s.act.shape[1] > ACT_CARRY
    per = []
    for _ in range(int(steps)):
        t = int(world.step_no)
        eaten0 = s.eaten.copy()
        ids0 = s.ids.copy()
        alive0 = s.alive.copy()
        world.step()
        s = world.s
        rows = np.flatnonzero(alive0 & s.alive & (s.ids == ids0))
        k = nearest_bush(s.x[rows], s.y[rows], bx, by, reach2, W, H)
        ate = (s.eaten[rows] - eaten0[rows]).astype(np.float32)
        # 이번 스텝에 맞은 개체의 기록에서 친 개체 id를 뽑는다(한 스텝에 여럿이 같은 개체를 치면 마지막 하나만 남는다)
        v = (s.hitby_t == t) & (s.hitby_own == s.ids) & s.alive
        hitters = np.unique(s.hitby_id[v])
        hit = np.isin(s.ids[rows], hitters)
        can = (s.asleep[rows] <= 0.0) & (s.energy[rows] < e_max)
        grip = s.act[rows, ACT_CARRY].astype(np.float32) if has_carry else np.zeros(len(rows), np.float32)
        per.append((t, s.ids[rows].copy(), k, ate, hit, can, grip))
    return {"per": per, "n_bush": len(bx)}


def _ratio_boot(a_num, a_den, b_num, b_den, boot, rng):
    """(Σa_num/Σa_den) ÷ (Σb_num/Σb_den)와 사건 부트스트랩 구간."""
    def r(an, ad, bn, bd):
        ra = an.sum() / max(ad.sum(), 1e-12)
        rb = bn.sum() / max(bd.sum(), 1e-12)
        return (ra / rb if rb > 0 else float("nan")), ra, rb
    est, ra, rb = r(a_num, a_den, b_num, b_den)
    vals = []
    na, nb = len(a_num), len(b_num)
    if na and nb:
        for _ in range(boot):
            ia = rng.integers(0, na, na)
            ib = rng.integers(0, nb, nb)
            vals.append(r(a_num[ia], a_den[ia], b_num[ib], b_den[ib])[0])
    vals = np.array([x for x in vals if np.isfinite(x)])
    ci = [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))] if len(vals) else [None, None]
    return {"ratio": float(est), "hit_rate": float(ra), "plain_rate": float(rb), "ci95": ci}


def analyze(data: dict, recent: int = 50, horizon: int = 10, min_n: int = 20, boot: int = 2000, seed: int = 0) -> dict:
    per = data["per"]
    T = len(per)
    rng = np.random.default_rng(seed)
    last_hit = {}      # id → 마지막으로 친 스텝(스텝 순서대로 갱신하므로 스텝 t에서 읽으면 t 앞까지의 것)
    maps = []          # 스텝마다 id → 덤불
    ate_maps = []      # 스텝마다 id → 먹은 양
    recent_hit = []    # 스텝마다 행별 "t 앞 recent스텝 안에 친"
    for (t, ids, k, ate, hit, can, grip) in per:
        rh = np.array([(t - last_hit.get(int(i), -10**9)) <= recent for i in ids], dtype=bool)
        recent_hit.append(rh)
        for i in ids[hit]:
            last_hit[int(i)] = t
        maps.append(dict(zip(ids.tolist(), k.tolist())))
        ate_maps.append(dict(zip(ids.tolist(), ate.tolist())))
    # ⓐ 도착 사건
    ev = []   # (덤불, 친 개체 도착?, 곁 무리 수, H 뒤 떠난 수, 곁 무리가 H 동안 먹은 양, 곁 무리가 앞 H 동안 먹은 양)
    for q in range(1, T - horizon):
        t, ids, k, ate, hit, can, grip = per[q]
        prev = maps[q - 1]
        rh = recent_hit[q]
        for r in np.flatnonzero(k >= 0):
            i = int(ids[r])
            kk = int(k[r])
            if i not in prev or prev[i] == kk:
                continue                       # 이미 곁에 있었거나 앞 스텝에 없던 개체(갓 남)
            others = [j for j, kj in prev.items() if kj == kk and j != i]
            if not others:
                continue
            fut = maps[q + horizon]
            left = sum(1 for j in others if fut.get(j, -1) != kk)
            eat_after = sum(sum(ate_maps[q + h].get(j, 0.0) for j in others) for h in range(1, horizon + 1))
            eat_before = sum(sum(ate_maps[q - h].get(j, 0.0) for j in others) for h in range(1, min(horizon, q) + 1))
            ev.append((kk, bool(rh[r]), len(others), left, eat_after, eat_before))
    out = {"steps": T, "recent": recent, "horizon": horizon, "arrivals": len(ev)}
    if ev:
        E = np.array(ev, dtype=np.float64)
        kcol, hcol = E[:, 0].astype(int), E[:, 1] > 0.5
        both = [kk for kk in np.unique(kcol) if (hcol & (kcol == kk)).any() and (~hcol & (kcol == kk)).any()]
        m = np.isin(kcol, both)
        A, B = E[m & hcol], E[m & ~hcol]
        out["a"] = {
            "bushes_both": len(both), "n_hit_arrivals": int(len(A)), "n_plain_arrivals": int(len(B)),
            "n_hit_others": int(A[:, 2].sum()) if len(A) else 0, "n_plain_others": int(B[:, 2].sum()) if len(B) else 0,
        }
        if len(A) and len(B):
            out["a"]["leave"] = _ratio_boot(A[:, 3], A[:, 2], B[:, 3], B[:, 2], boot, rng)
            out["a"]["eat_after_per_other"] = _ratio_boot(A[:, 4], A[:, 2], B[:, 4], B[:, 2], boot, rng)
            out["a"]["eat_before_per_other"] = _ratio_boot(A[:, 5], A[:, 2], B[:, 5], B[:, 2], boot, rng)
            diffs = []     # 덤불 안 짝: 두 갈래가 모두 있는 덤불마다 떠난 몫의 차(친 − 안 친)
            for kk in both:
                a_ = E[(kcol == kk) & hcol]
                b_ = E[(kcol == kk) & ~hcol]
                diffs.append(a_[:, 3].sum() / a_[:, 2].sum() - b_[:, 3].sum() / b_[:, 2].sum())
            d = np.array(diffs)
            out["a"]["per_bush_leave_diff"] = {"mean": float(d.mean()), "pos_share": float((d > 0).mean()), "n": int(len(d))}
    # ⓑ 친 창 대 안 친 창: 덤불 곁에서 먹은 양(스텝당) · 덤불 곁에 있던 몫 · 모든 먹은 양
    ids_all = np.concatenate([p[1] for p in per])
    k_all = np.concatenate([p[2] for p in per])
    ate_all = np.concatenate([p[3] for p in per]).astype(np.float64)
    rh_all = np.concatenate(recent_hit)
    near = k_all >= 0
    bush_ate = np.where(near, ate_all, 0.0)
    uid, inv = np.unique(ids_all, return_inverse=True)
    nu = len(uid)
    n_h = np.bincount(inv, rh_all.astype(float), nu)
    n_p = np.bincount(inv, (~rh_all).astype(float), nu)
    ok = (n_h >= min_n) & (n_p >= min_n)
    res_b = {"agents": int(ok.sum()), "rows_hit": int(rh_all.sum()), "rows_plain": int((~rh_all).sum())}
    if ok.any():
        for name, val in (("bush_ate_per_step", bush_ate), ("near_frac", near.astype(float)), ("ate_per_step", ate_all)):
            sh = np.bincount(inv, val * rh_all, nu)[ok] / n_h[ok]
            sp = np.bincount(inv, val * ~rh_all, nu)[ok] / n_p[ok]
            est = sh.mean() / sp.mean() if sp.mean() > 0 else float("nan")
            bs = []
            na = len(sh)
            for _ in range(boot):
                ii = rng.integers(0, na, na)
                if sp[ii].mean() > 0:
                    bs.append(sh[ii].mean() / sp[ii].mean())
            res_b[name] = {"hit_win": float(sh.mean()), "plain_win": float(sp.mean()), "ratio": float(est),
                           "ci95": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))] if bs else [None, None],
                           "pos_share": float((sh > sp).mean())}
    out["b"] = res_b
    # 덧: '연다'로 쓸 쥐기 출력의 바탕값
    can_all = np.concatenate([p[5] for p in per])
    grip_all = np.concatenate([p[6] for p in per])
    nb = near & can_all
    out["grip_near_frac"] = float((grip_all[nb] > 0).mean()) if nb.any() else None
    out["grip_all_frac"] = float((grip_all > 0).mean())
    out["near_can_rows"] = int(nb.sum())
    out["hit_rows_frac"] = float(np.concatenate([p[4] for p in per]).mean())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=4000)
    ap.add_argument("--recent", type=int, default=50, help="'최근 친' 창(스텝)")
    ap.add_argument("--horizon", type=int, default=10, help="도착 뒤 몇 스텝을 볼지")
    ap.add_argument("--min-n", type=int, default=20)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--dump", default=None, help="모은 줄을 pickle로 남긴다(다시 셀 때 돌리지 않게)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import checkpoint as ckpt
    p = Path(a.path)
    if p.is_dir():
        p = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)[-1][1]
    world, meta = ckpt.load(p)
    if a.set:
        world.set_config(world.cfg.with_overrides(list(a.set)))
    data = collect(world, a.steps)
    if a.dump:
        import pickle
        Path(a.dump).write_bytes(pickle.dumps(data))
    res = analyze(data, a.recent, a.horizon, a.min_n, a.boot)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), **res}
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
