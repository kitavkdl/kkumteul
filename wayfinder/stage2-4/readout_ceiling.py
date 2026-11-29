"""출력 읽기 상한(P20 둘째 계단의 곁 읽기 — 서술용, 판정 아님): 움직임을 안 건드리고 신호 2번 출력 행만 바꿔
닿을 수 있는 따름(M)은 얼마인가. 신호 2번 출력은 은닉 값의 선형 읽기(Wout 한 행 + 편향)이므로, 그 상한은
"은닉 값에서 곁 터줏대감의 부호를 선형으로 얼마나 읽어 낼 수 있나"와 같다.

    PYTHONPATH=. python wayfinder/stage2-4/readout_ceiling.py <체크포인트.npz> --reps 6 --seed 7800 --json <파일>

체크포인트를 씨앗만 바꿔 읽고 둘째 계단과 같은 터줏대감을 얹어(놀이 없음, elder-none) 돌리면서 stride 스텝마다
깨어 신호를 냈고 곁(듣는 거리)에 터줏대감이 있는 보통 개체의 줄을 모은다(세계는 안 바뀐다).

재는 것(모두 같은 줄에서, 쌍 기준 — 판정의 M과 같은 셈)
    M_act     실제로 낸 부호 · M_mirror = 1 − M_act(출력 행과 편향을 통째로 뒤집은 값)
    read_ind  개체별 읽기: 개체마다 자기 줄의 앞 절반(시간순)으로 은닉 → 터줏대감 부호의 능선 회귀(편향 포함, 앞 절반의
              평균·표준편차로 맞춤)를 맞추고 뒤 절반에서 잰다. 앞 절반에 두 부호가 각각 min_class줄 이상, 뒤 절반이
              min_test줄 이상인 개체만 쓴다. 맞출 때는 두 부호를 같은 줄 수로 맞춘다(많은 쪽에서 무작위로 덜어 냄 —
              안 맞추면 잡음 은닉의 읽기가 우연 아래로 치우친다). used_share = 쓴 개체 ÷ 줄이 min_rows 이상인 개체.
    read_pool 무리 공통 읽기: 개체의 70%(번호로 가름)의 줄로 한 벌을 맞추고 나머지 개체에서 잰다.
    M_echo    방금 들은 신호 2번(앞 + 뒤)의 부호를 그대로 낸다면 · M_oracle 곁 터줏대감의 다수 부호를 늘 낸다면
    reread    실제 가중치(Wout 행 + 편향)로 은닉을 되읽은 부호가 실제로 낸 부호와 같은 줄의 몫(도구 확인, 1 언저리)

설계·읽는 기준·예측: `sessions/develop/kkumteul-communication.md` "출력 읽기 상한".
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
from signal_bind import OUT, hear2_cols  # noqa: E402

WIDE, FLOOR = 0.75, 0.55     # 읽는 낱말의 문턱(FLOOR는 둘째 계단 판정 가)의 평균 M 하한 — 견줄 눈금)
USED_MIN = 0.2               # 쓴 개체의 몫이 이 아래면 낱말을 안 낸다
LAM = 1.0


def pairs_same(pos, npos, tot):
    """부호 pos(양이면 True)를 냈을 때 곁 터줏대감과 맞은 쌍의 수(줄마다)."""
    return np.where(pos, npos, tot - npos)


def m_of(pos, npos, tot):
    n = int(np.sum(tot))
    return float(pairs_same(pos, npos, tot).sum() / n) if n else None


def m_oracle(npos, tot):
    n = int(np.sum(tot))
    return float(np.maximum(npos, tot - npos).sum() / n) if n else None


def half_split(t):
    """시간순으로 앞 절반·뒤 절반의 줄 번호."""
    order = np.argsort(t, kind="stable")
    k = len(order) // 2
    return order[:k], order[k:]


def fit_read(x, npos, tot, lam: float = LAM):
    """은닉 x → 터줏대감 부호((양 − 음) ÷ 전체, 무게 = 전체)의 능선 회귀. 점수 함수를 돌려준다(양이면 양을 낸다)."""
    x = np.asarray(x, dtype=np.float64)
    use = np.flatnonzero(x.std(0) > 1e-9)
    mu, sd = x[:, use].mean(0), x[:, use].std(0)
    z = np.concatenate([(x[:, use] - mu) / sd, np.ones((len(x), 1))], axis=1)
    w = np.asarray(tot, dtype=np.float64)
    y = (2.0 * np.asarray(npos, dtype=np.float64) - w) / w
    # 두 부호의 무게를 같게 맞춘다 — 안 맞추면 편향이 맞춘 줄의 다수 부호를 따라가, 지역이 막 뒤집힌 개체의
    # 뒤 절반에서 우연보다 한참 아래로 틀린다(연기 시험에서 드러남). 반반인 줄(y = 0)은 무게 0.
    w = w.copy()
    for cls in (y > 0.0, y < 0.0):
        if w[cls].sum() > 0.0:
            w[cls] /= w[cls].sum()
    w[y == 0.0] = 0.0
    w *= len(w) / w.sum()
    reg = lam * np.eye(z.shape[1])
    reg[-1, -1] = 0.0                                           # 편향은 안 누른다
    coef = np.linalg.solve(z.T @ (z * w[:, None]) + reg, z.T @ (w * y))

    def score(q):
        q = np.asarray(q, dtype=np.float64)
        return ((q[:, use] - mu) / sd) @ coef[:-1] + coef[-1]

    return score


def read_individual(ids, t, hid, npos, tot, pos, lam: float = LAM, min_class: int = 15, min_test: int = 20,
                    min_rows: int = 60) -> dict:
    order = np.argsort(ids, kind="stable")
    cuts = np.flatnonzero(np.diff(ids[order])) + 1
    out = {"same_read": 0, "same_act": 0, "tot": 0, "used_ind": 0, "long_ind": 0, "all_ind": 0, "used_rows": 0,
           "all_rows": int(len(ids))}
    for rows in np.split(order, cuts):
        if len(rows) == 0:
            continue
        out["all_ind"] += 1
        out["long_ind"] += int(len(rows) >= min_rows)
        a, b = half_split(t[rows])
        tr, te = rows[a], rows[b]
        lean = 2 * npos[tr] - tot[tr]
        up, dn = tr[lean > 0], tr[lean < 0]
        k = min(len(up), len(dn))
        if k < min_class or len(te) < min_test:
            continue
        # 두 부호를 같은 줄 수로 맞춘다(많은 쪽에서 무작위로 k줄) — 줄 수가 다르면 적은 쪽의 평균이 더 흔들려
        # 읽기가 많은 쪽 부호로 치우친다(잡음 은닉에서 0.43). 같은 수면 대칭이라 잡음의 읽기는 0.5다.
        g = np.random.default_rng([int(ids[rows[0]]), 4711])
        tr = np.concatenate([g.permutation(up)[:k], g.permutation(dn)[:k]])
        guess = fit_read(hid[tr], npos[tr], tot[tr], lam)(hid[te]) > 0.0
        out["same_read"] += int(pairs_same(guess, npos[te], tot[te]).sum())
        out["same_act"] += int(pairs_same(pos[te], npos[te], tot[te]).sum())
        out["tot"] += int(tot[te].sum())
        out["used_ind"] += 1
        out["used_rows"] += int(len(te))
    return out


def read_pool(ids, hid, npos, tot, pos, seed: int = 0, test: float = 0.3, lam: float = LAM) -> dict:
    uniq = np.unique(ids)
    perm = np.random.default_rng([int(seed), 9090]).permutation(uniq)
    test_ids = np.sort(perm[: max(1, int(round(test * len(uniq))))])
    te = np.isin(ids, test_ids)
    guess = fit_read(hid[~te], npos[~te], tot[~te], lam)(hid[te]) > 0.0
    return {"same_read": int(pairs_same(guess, npos[te], tot[te]).sum()),
            "same_act": int(pairs_same(pos[te], npos[te], tot[te]).sum()), "tot": int(tot[te].sum()),
            "train_ind": int(len(uniq) - len(test_ids)), "test_ind": int(len(test_ids)), "test_ids": test_ids}


def reread_pos(wout_row, bout, hid):
    """실제 출력 행·편향으로 은닉을 되읽은 신호 2번의 부호(양이면 True)."""
    return (np.asarray(bout, dtype=np.float64) + np.einsum("rh,rh->r", np.asarray(wout_row, dtype=np.float64),
                                                          np.asarray(hid, dtype=np.float64))) > 0.0


def word(m_read, used_share) -> str:
    if m_read is None or used_share is None or used_share < USED_MIN:
        return "표본 모자람"
    if m_read >= WIDE:
        return "출력 행만 바꿔도 뚜렷이 따를 수 있다 — 움직임을 안 건드리는 길이 넓다"
    if m_read >= FLOOR:
        return "출력 행만으로 판정 하한에는 닿는다"
    return "은닉에 들은 부호가 (선형으로는) 안 남아 있다 — 입력 쪽을 바꿔야 하고, 그 길은 움직임과 얽힌다"


def rep_row(d: dict, seed: int = 0) -> dict:
    """모은 줄 d(ids · t · hid · npos · tot · pos · heard · reread) → 한 판의 값."""
    ids, t, hid, npos, tot, pos = d["ids"], d["t"], d["hid"], d["npos"], d["tot"], d["pos"]
    div = lambda a, b: a / b if b else None                    # noqa: E731
    ind = read_individual(ids, t, hid, npos, tot, pos)
    pool = read_pool(ids, hid, npos, tot, pos, seed)
    m_act = m_of(pos, npos, tot)
    return {"rows": int(len(ids)), "M_act": m_act, "M_mirror": None if m_act is None else 1.0 - m_act,
            "M_echo": m_of(d["heard"] > 0.0, npos, tot), "M_oracle": m_oracle(npos, tot),
            "heard_zero": float(np.mean(d["heard"] == 0.0)), "reread": float(np.mean(d["reread"] == pos)),
            "read_ind": {"M": div(ind["same_read"], ind["tot"]), "M_act": div(ind["same_act"], ind["tot"]),
                         "used_share": div(ind["used_ind"], ind["long_ind"]),
                         "rows_share": div(ind["used_rows"], ind["all_rows"]),
                         **{k: ind[k] for k in ("used_ind", "long_ind", "all_ind", "used_rows")}},
            "read_pool": {"M": div(pool["same_read"], pool["tot"]), "M_act": div(pool["same_act"], pool["tot"]),
                          "train_ind": pool["train_ind"], "test_ind": pool["test_ind"]}}


def collect(path: Path, seed: int, steps: int, stride: int, burn: int) -> tuple[dict, dict]:
    from kkumteul import checkpoint as ckpt

    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    cols = hear2_cols(cfg)
    regions = cv.Regions(seed, cfg.world_w, cfg.world_h)
    acc = {k: [] for k in ("ids", "t", "hid", "npos", "tot", "pos", "heard", "reread")}
    width = 0
    for t in range(1, burn + steps + 1):
        world.step()
        pos, mask = cv.play_elder(world, "elder-none", 0.0, regions, t)   # 터줏대감의 신호만 얹는다(다음 스텝에 들린다)
        if t <= burn or t % stride:
            continue
        elders = cv.elder_mask(s.ids)
        free, eld = mask & ~elders, mask & elders
        up = pos.copy()
        up[free] = True                                         # 보통 개체를 모두 양으로 두면 same = 곁의 양인 터줏대감 수
        npos, tot = cv.elder_counts(s.x, s.y, up, free, eld, cfg.world_w, cfg.world_h, cfg.hear_range)
        rows = np.flatnonzero(free & (tot > 0))
        if len(rows) == 0:
            continue
        w = int(s.n_hidden[rows].max())
        width = max(width, w)
        hid = s.h[rows, :w].astype(np.float32)
        acc["ids"].append(s.ids[rows].astype(np.int64)); acc["t"].append(np.full(len(rows), t, dtype=np.int32))
        acc["hid"].append(hid); acc["npos"].append(npos[rows].astype(np.int32)); acc["tot"].append(tot[rows].astype(np.int32))
        acc["pos"].append(pos[rows].copy()); acc["heard"].append(s.obs[rows][:, cols].sum(1).astype(np.float32))
        acc["reread"].append(reread_pos(s.Wout[rows, OUT, :w], np.asarray(s.bout)[rows, OUT], hid))
    hid = np.zeros((sum(len(x) for x in acc["ids"]), width), dtype=np.float32)
    at = 0
    for x in acc["hid"]:
        hid[at:at + len(x), :x.shape[1]] = x
        at += len(x)
    d = {k: (hid if k == "hid" else np.concatenate(v)) for k, v in acc.items()}
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    return d, {"seed": seed, "pop": int(s.alive.sum()), "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0}


def _msd(v) -> dict:
    v = np.asarray([x for x in v if x is not None], dtype=float)
    if len(v) == 0:
        return {"n": 0}
    return {"mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0, "n": int(len(v))}


def summarize(reps: list[dict]) -> dict:
    out = {k: _msd([r[k] for r in reps]) for k in ("M_act", "M_mirror", "M_echo", "M_oracle", "reread", "heard_zero")}
    for grp, keys in (("read_ind", ("M", "M_act", "used_share", "rows_share")), ("read_pool", ("M", "M_act"))):
        out[grp] = {k: _msd([r[grp][k] for r in reps]) for k in keys}
    out["word"] = word(out["read_ind"]["M"].get("mean"), out["read_ind"]["used_share"].get("mean"))
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7800)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--stride", type=int, default=2)
    ap.add_argument("--burn", type=int, default=200)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    reps = []
    for r in range(a.reps):
        d, meta = collect(a.ckpt, a.seed + r, a.steps, a.stride, a.burn)
        rep = {**meta, **rep_row(d, a.seed + r)}
        reps.append(rep)
        ri, rp = rep["read_ind"], rep["read_pool"]
        f = lambda x: "없음" if x is None else f"{x:.4f}"         # noqa: E731
        print(f"판 {r}: 줄 {rep['rows']} M 실제 {f(rep['M_act'])} 메아리 {f(rep['M_echo'])} 신탁 {f(rep['M_oracle'])} "
              f"개체별 읽기 {f(ri['M'])}(쓴 개체 {ri['used_ind']}/{ri['long_ind']}, 같은 줄 실제 {f(ri['M_act'])}) "
              f"공통 읽기 {f(rp['M'])} 되읽기 {rep['reread']:.4f}", file=sys.stderr, flush=True)
        out = {"ckpt": a.ckpt.name, "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()},
               "reps": reps, "summary": summarize(reps)}
        if a.json:
            a.json.parent.mkdir(parents=True, exist_ok=True)
            a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    sm = out["summary"]
    g = lambda q: f"{q['mean']:.4f} ± {q['sd']:.4f}" if q.get("n") else "없음"     # noqa: E731
    print(f"M 실제 {g(sm['M_act'])} · 거울 {g(sm['M_mirror'])} · 메아리 {g(sm['M_echo'])} · 신탁 {g(sm['M_oracle'])} · "
          f"되읽기 {g(sm['reread'])}")
    print(f"개체별 읽기 {g(sm['read_ind']['M'])}(같은 줄 실제 {g(sm['read_ind']['M_act'])}, 쓴 개체 몫 "
          f"{g(sm['read_ind']['used_share'])}, 줄 몫 {g(sm['read_ind']['rows_share'])}) · 공통 읽기 {g(sm['read_pool']['M'])}"
          f"(같은 줄 실제 {g(sm['read_pool']['M_act'])})")
    print(sm["word"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
