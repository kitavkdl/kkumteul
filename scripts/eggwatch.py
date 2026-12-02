"""알 단속(egg_steps)을 읽는 도구 — 알이 누구에게 먹히나: 남의 가문 알을 고르나 · 많이 낳은 어미의 알을 고르나 · 몇 마리가 도맡나.

실행 폴더의 사건 기록(events/eggs_*.bin — 알이 먹힐 때마다 한 줄, 칸 뜻은 kkumteul/egg.py 머리말 "사건 기록")과 stats.jsonl(알 누계 egg_laid ·
egg_eaten · egg_hatched), 출생 기록(events/births_*.bin — 알을 낳은 때 · 어미)을 읽기만 한다. 세계를 돌리지 않는다.

    python scripts/eggwatch.py <실행 폴더> [--win 2000] [--median 0.12] [--ckpt <체크포인트.npz>] [--from 스텝] [--to 스텝] [--out 결과.json]

창(--win 스텝)마다:
  ① 낳음 · 먹힘 · 깸(stats.jsonl 누계의 차) · 사건 기록의 먹힘을 제 알(eater == mom)과 남의 알로 갈라.
  ② 가문: 먹은 개체와 어미의 유전 거리(gd_mom — 색 유전자 거리 ÷ √3)를 판 안 무작위 짝 거리의 중앙값과 견준다. 남의 가문(≥ 중앙값) 알 먹음 ÷
     제 가문(< 중앙값) 알 먹음(제 알 · 어미가 죽은 알은 뺀다). 중앙값은 --median, 없으면 실행 폴더의 마지막 체크포인트(또는 --ckpt)에서 산 개체 무작위 짝
     2만 쌍으로 잰다. 판 안 추세 = 창마다 남의 가문 몫의 기울기(창 하나당) · 앞 절반 대 뒤 절반.
  ③ 많이 낳은 어미: 알마다 낳을 때 어미의 자식 수(출생 기록에서 그 어미가 그때까지 낳은 수 — 이 알 포함. 기록이 시작되기 전 자식은 못 센다)를 매기고,
     위 사분위(≥ 75번째 백분위) 어미의 알이 먹힌 율 ÷ 나머지 어미의 알이 먹힌 율. 낳은 창으로 묶는다. 사건 칸 mom_off(먹힐 때 어미의 자식 수)는
     낳은 뒤에도 자라 먹힌 알 쪽으로 치우치므로 견주기에 안 쓰고 참고(mom_off_q75)로만 적는다.
  ④ 쏠림: 먹은 개체별 먹은 알 수 가운데 위 10마리의 몫 · 먹은 개체 수.
알을 켠 판(stats.jsonl에 egg_laid가 처음 나온 스텝부터 — 그 줄 누계가 이미 0이 아니면 한 stats 간격 앞부터)의 자연 출생만 알로 센다
(재주입 · 대조 · 처음 무리는 알을 안 거친다). 첫 줄 누계는 0에서의 차로 센다 — 알이 켜진 체크포인트에서 새 실행 폴더로 갈랐으면 옛 판 몫이 섞인다.
낳음 · 먹힘 · 깸은 stats 간격으로만 알 수 있어 창이 그보다 작으면 간격 끝 스텝이 든 창에 몬다(사건 기록 칸은 스텝마다 정확하다).
"""
import argparse
import json
import math
import re
from pathlib import Path

import numpy as np

# kkumteul/world.py의 EGG_DTYPE · BIRTH_DTYPE과 같아야 한다(시험이 대조한다). 엔진을 불러오지 않으려고 베껴 둔다
EGG_DTYPE = np.dtype([("step", "<i8"), ("eater", "<i8"), ("egg", "<i8"), ("mom", "<i8"),
                      ("gd_mom", "<f4"), ("gd_egg", "<f4"), ("bush", "<i4"), ("d_bush", "<f4"),
                      ("n_mom_bush", "<i4"), ("n_bush", "<i4"), ("n_eater_bush", "<i4"), ("mom_off", "<i4"), ("e", "<f4")])
BIRTH_DTYPE = np.dtype([("id", "<i8"), ("parent", "<i8"), ("step", "<i8"),
                        ("gen", "<i4"), ("n_hidden", "<i4"), ("kind", "<i4")])
BIRTH_NATURAL = 0        # kernels.BIRTH_NATURAL
TOP_K = 10
N_PAIRS = 20000
_SEG = re.compile(r"^(births|eggs)_(\d+)\.bin$")


def read_events(run_dir: Path, kind: str, dtype: np.dtype) -> np.ndarray:
    """events/<kind>_*.bin을 차례로 읽는다(끝이 잘린 레코드는 버린다)."""
    d = Path(run_dir) / "events"
    parts = []
    if d.is_dir():
        segs = sorted((int(m.group(2)), p) for p in d.iterdir() if (m := _SEG.match(p.name)) and m.group(1) == kind)
        for _, p in segs:
            b = p.read_bytes()
            n = len(b) // dtype.itemsize
            if n:
                parts.append(np.frombuffer(b[:n * dtype.itemsize], dtype=dtype))
    return np.concatenate(parts) if parts else np.empty(0, dtype=dtype)


def read_stats(run_dir: Path) -> list:
    """stats.jsonl에서 알 누계가 있는 줄만 (step, laid, eaten, hatched)로."""
    out = []
    p = Path(run_dir) / "stats.jsonl"
    if not p.exists():
        return out
    with open(p, "rb") as f:
        for line in f:
            if b'"egg_laid"' not in line:
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue            # 쓰다 만 끝줄
            out.append((int(r["step"]), int(r["egg_laid"]), int(r["egg_eaten"]), int(r["egg_hatched"])))
    return out


def pair_median(ckpt: Path, n_pairs: int = N_PAIRS, seed: int = 0) -> tuple:
    """체크포인트의 산 개체 무작위 짝(다른 개체끼리)의 색 유전자 거리 ÷ √3 중앙값과 쓴 짝 수."""
    with np.load(ckpt) as z:
        alive = z["alive"]
        color = z["color"][alive].astype(np.float64)
    n = len(color)
    if n < 2:
        return None, 0
    rng = np.random.default_rng(seed)
    i = rng.integers(0, n, n_pairs)
    j = rng.integers(0, n - 1, n_pairs)
    j = j + (j >= i)                    # i와 다른 개체
    d = np.sqrt(((color[i] - color[j]) ** 2).sum(axis=1)) / math.sqrt(3.0)
    return float(np.median(d)), int(n_pairs)


def latest_ckpt(run_dir: Path):
    d = Path(run_dir) / "checkpoints"
    if not d.is_dir():
        return None
    c = sorted(p for p in d.glob("ckpt_*.npz"))
    return c[-1] if c else None


def _slope(xs, ys, ws):
    """가중 최소제곱 기울기(점이 둘 미만이면 None)."""
    xs, ys, ws = np.asarray(xs, float), np.asarray(ys, float), np.asarray(ws, float)
    if len(xs) < 2 or ws.sum() <= 0:
        return None
    mx = (ws * xs).sum() / ws.sum()
    my = (ws * ys).sum() / ws.sum()
    den = (ws * (xs - mx) ** 2).sum()
    return float((ws * (xs - mx) * (ys - my)).sum() / den) if den > 0 else None


def _top_share(eaters: np.ndarray, k: int = TOP_K):
    if len(eaters) == 0:
        return None, 0
    _, cnt = np.unique(eaters, return_counts=True)
    cnt = np.sort(cnt)[::-1]
    return float(cnt[:k].sum() / cnt.sum()), int(len(cnt))


def _r(a, b):
    return a / b if b else None


def analyze(run_dir, win: int = 2000, median=None, ckpt=None, t_from=None, t_to=None) -> dict:
    run_dir = Path(run_dir)
    ev = read_events(run_dir, "eggs", EGG_DTYPE)
    st = read_stats(run_dir)
    br = read_events(run_dir, "births", BIRTH_DTYPE)
    on_from = st[0][0] if st else (int(ev["step"].min()) if len(ev) else 0)
    if st and (st[0][1] or st[0][2] or st[0][3]):
        # 첫 줄 누계가 이미 0이 아니다 = 그 줄 앞(앞 stats 간격 안)에서 켰다. 그 몫은 0에서의 차로 센다
        on_from = st[0][0] - (st[1][0] - st[0][0] if len(st) > 1 else 0)
        st = [(on_from, 0, 0, 0)] + st
    lo = on_from if t_from is None else max(int(t_from), on_from)
    hi = None if t_to is None else int(t_to)

    def keep(steps):
        m = steps >= lo
        if hi is not None:
            m &= steps < hi
        return m

    ev = ev[keep(ev["step"])]
    # ---- 중앙값(남의 가문 기준) ----
    med_src = "--median"
    n_pairs = 0
    if median is None:
        ck = Path(ckpt) if ckpt else latest_ckpt(run_dir)
        if ck is not None and ck.exists():
            median, n_pairs = pair_median(ck)
            med_src = ck.name
    if median is None:
        g = ev["gd_mom"][(ev["gd_mom"] >= 0) & (ev["eater"] != ev["mom"])]
        median = float(np.median(g)) if len(g) else 0.0
        med_src = "사건 안 중앙값(대체 — 체크포인트 없음)"
    # ---- 알(낳은 때 · 어미의 그때 자식 수) ----
    nat = br[br["kind"] == BIRTH_NATURAL]
    nat = nat[np.argsort(nat["step"], kind="stable")]
    rank = np.zeros(len(nat), dtype=np.int64)          # 그 어미가 기록 안에서 이 알까지 낳은 수
    seen = {}
    for q, par in enumerate(nat["parent"].tolist()):
        seen[par] = seen.get(par, 0) + 1
        rank[q] = seen[par]
    laid = keep(nat["step"])
    egg_ids, egg_step, egg_rank = nat["id"][laid], nat["step"][laid], rank[laid]
    q75 = float(np.percentile(egg_rank, 75)) if len(egg_rank) else None
    eaten_set = set(ev["egg"].tolist())
    is_eaten = np.array([e in eaten_set for e in egg_ids.tolist()], dtype=bool)
    high = egg_rank >= q75 if q75 is not None else np.zeros(len(egg_rank), dtype=bool)
    # ---- 창 ----
    own = ev["eater"] == ev["mom"]
    gm = ev["gd_mom"]
    usable = (~own) & (gm >= 0)
    far = usable & (gm >= median)
    near = usable & (gm < median)
    w_ev = ev["step"] // win
    w_st = {}
    for a, b in zip(st, st[1:]):
        if b[0] < lo or (hi is not None and b[0] > hi):
            continue
        dl, de, dh = b[1] - a[1], b[2] - a[2], b[3] - a[3]
        if dl < 0 or de < 0 or dh < 0:
            continue                    # 누계가 줄었다(다시 시작) — 건너뜀
        k = (b[0] - 1) // win           # (a, b] 구간의 끝 스텝이 속한 창
        c = w_st.setdefault(k, [0, 0, 0])
        c[0] += dl; c[1] += de; c[2] += dh
    w_lay = egg_step // win
    keys = sorted(set(w_ev.tolist()) | set(w_st.keys()) | set(w_lay.tolist()))
    rows = []
    for k in keys:
        m = w_ev == k
        ml = w_lay == k
        s3 = w_st.get(k, [None, None, None])
        nf, nn = int((far & m).sum()), int((near & m).sum())
        hl, ol = int((high & ml).sum()), int((~high & ml).sum())
        he, oe = int((high & ml & is_eaten).sum()), int((~high & ml & is_eaten).sum())
        ts, ne = _top_share(ev["eater"][m])
        rh, ro = _r(he, hl), _r(oe, ol)
        rows.append({
            "win": int(k), "step0": int(k * win),
            "laid": s3[0], "eaten": s3[1], "hatched": s3[2],
            "ev_eaten": int(m.sum()), "own": int((own & m).sum()), "other": int((~own & m).sum()),
            "far": nf, "near": nn, "far_near": _r(nf, nn), "far_frac": _r(nf, nf + nn),
            "gd_mom_mean": float(gm[usable & m].mean()) if (usable & m).any() else None,
            "laid_high": hl, "laid_rest": ol, "eaten_high": he, "eaten_rest": oe,
            "rate_high": rh, "rate_rest": ro, "high_rest": (rh / ro) if rh is not None and ro else None,
            "top10": ts, "n_eaters": ne})
    # ---- 판 전체 ----
    nf, nn = int(far.sum()), int(near.sum())
    hl, ol = int(high.sum()), int((~high).sum())
    he, oe = int((high & is_eaten).sum()), int((~high & is_eaten).sum())
    rh, ro = _r(he, hl), _r(oe, ol)
    ts, ne = _top_share(ev["eater"])
    ff = [(r["win"], r["far_frac"], r["far"] + r["near"]) for r in rows if r["far_frac"] is not None]
    half = len(ff) // 2
    first = [x for x in ff[:half]] if half else []
    second = [x for x in ff[half:]] if half else []

    def pooled(lst):
        n = sum(w for _, _, w in lst)
        return sum(f * w for _, f, w in lst) / n if n else None

    mo = ev["mom_off"][ev["mom_off"] >= 0]
    tot = {"laid": sum(r["laid"] or 0 for r in rows), "eaten": sum(r["eaten"] or 0 for r in rows),
           "hatched": sum(r["hatched"] or 0 for r in rows),
           "ev_eaten": int(len(ev)), "own": int(own.sum()), "other": int((~own).sum()), "mom_dead": int(((~own) & (gm < 0)).sum()),
           "far": nf, "near": nn, "far_near": _r(nf, nn), "far_frac": _r(nf, nf + nn),
           "far_frac_slope": _slope([x[0] for x in ff], [x[1] for x in ff], [x[2] for x in ff]),
           "far_frac_first_half": pooled(first), "far_frac_second_half": pooled(second),
           "laid_high": hl, "laid_rest": ol, "eaten_high": he, "eaten_rest": oe,
           "rate_high": rh, "rate_rest": ro, "high_rest": (rh / ro) if rh is not None and ro else None,
           "top10": ts, "n_eaters": ne,
           "mom_off_q75": float(np.percentile(mo, 75)) if len(mo) else None}
    return {"run": run_dir.name, "win": int(win), "from": int(lo), "to": hi, "on_from": int(on_from),
            "median": float(median), "median_src": med_src, "median_pairs": n_pairs,
            "off_q75": q75, "n_births_natural": int(len(egg_ids)), "total": tot, "windows": rows}


def _f(v, d=3):
    return "-" if v is None else f"{v:.{d}f}"


def _i(v):
    return "-" if v is None else str(v)


def table(res) -> str:
    t = res["total"]
    out = [f"알 단속 · {res['run']} · 창 {res['win']}스텝 · 스텝 {res['from']}부터 · 남의 가문 기준 중앙값 {res['median']:.4f}({res['median_src']}) · "
           f"많이 낳은 어미 = 낳을 때 자식 수 ≥ {_f(res['off_q75'], 1)}",
           "창 시작        낳음  먹힘  깸   기록먹힘 제알 남알  남가문/제가문 남가문몫  많이낳은어미율 나머지율  비     위10몫 먹은수"]
    for r in res["windows"]:
        out.append(f"{r['step0']:>12} {_i(r['laid']):>5} {_i(r['eaten']):>5} {_i(r['hatched']):>4} {r['ev_eaten']:>7} {r['own']:>4} {r['other']:>4}  "
                   f"{_f(r['far_near'], 2):>11} {_f(r['far_frac']):>8}  {_f(r['rate_high']):>12} {_f(r['rate_rest']):>8} {_f(r['high_rest'], 2):>5}  "
                   f"{_f(r['top10']):>6} {r['n_eaters']:>5}")
    out.append(f"{'(전체)':>12} {t['laid']:>5} {t['eaten']:>5} {t['hatched']:>4} {t['ev_eaten']:>7} {t['own']:>4} {t['other']:>4}  "
               f"{_f(t['far_near'], 2):>11} {_f(t['far_frac']):>8}  {_f(t['rate_high']):>12} {_f(t['rate_rest']):>8} {_f(t['high_rest'], 2):>5}  "
               f"{_f(t['top10']):>6} {t['n_eaters']:>5}")
    out.append(f"남의 가문 몫 추세: 창당 기울기 {_f(t['far_frac_slope'], 5)} · 앞 절반 {_f(t['far_frac_first_half'])} → 뒤 절반 {_f(t['far_frac_second_half'])} · "
               f"어미가 죽은 알 {t['mom_dead']} · 사건 mom_off 위 사분위(참고) {_f(t['mom_off_q75'], 1)}")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", help="실행 폴더(안에 events/ · stats.jsonl)")
    ap.add_argument("--win", type=int, default=2000)
    ap.add_argument("--median", type=float, default=None, help="남의 가문 기준 거리(없으면 체크포인트에서 잰다)")
    ap.add_argument("--ckpt", default=None, help="중앙값을 잴 체크포인트(없으면 실행 폴더의 마지막)")
    ap.add_argument("--from", dest="t_from", type=int, default=None)
    ap.add_argument("--to", dest="t_to", type=int, default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if not Path(a.run).is_dir():
        raise SystemExit(f"실행 폴더가 아니다: {a.run}")
    res = analyze(a.run, a.win, a.median, a.ckpt, a.t_from, a.t_to)
    print(table(res))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(f"저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
