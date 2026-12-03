"""체크포인트의 뇌 2.0 유전자가 변이로 "닳는지"를 읽는다(세계는 안 돌리고 npz만 읽는다).

    python3 scripts/mutwatch.py <체크포인트.npz>... [--hot-frac 0.02] [--min-agents 20]

블록마다 한 줄:
  sd     개체 사이 표준편차(칸마다 계산해 그 중앙값) — 변이가 퍼뜨린 폭
  mean/d 칸 평균 ÷ 설계 기본값의 중앙값(기본값이 0에 가까운 칸은 뺀다). 1에서 한쪽으로 가면 쏠림, 0 쪽이면 닳는 중
  |v|/d  칸 평균 |값| ÷ |설계 기본값|의 중앙값(부호가 섞여도 크기가 닳는지)
  hot/n  뜨거운 칸 대 보통 칸의 개체 사이 분산 비(칸마다 변이 눈금 s_c²로 나눈 분산의 평균끼리). 변이 편향 ⓐ(뜨거운 자리)가 먹혔다면 1보다 크다.
         단 체크포인트의 분산이 옛 역사(수백만 스텝의 떠돌기 · 선택)에 지배되면 뜨거운 칸의 몫이 묻힌다 — 변이가 분산을 처음부터 쌓은 판(모두 같은 유전자에서 갈라 시작)을
         24시간 돌린 뒤에 읽는 것이 가장 맑다
뜨거운 칸은 칸 번호의 해시로 고정된 것(brain2.hot_flags — 세계 씨앗 · 설정과 무관하게 같은 칸). 끝 줄은 σ > 0인 블록 전체.
24시간 같은 긴 판 앞뒤의 체크포인트 둘을 나란히 주면 두 줄씩 읽을 수 있다."""
import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402


def read(path: Path):
    cfg = ckpt.read_config(path)
    with np.load(path) as z:
        alive = z["alive"].astype(bool)
        g = z["b2g"][alive].astype(np.float64)
        step = int(z["counters"][k.C_STEP]) if "counters" in z.files else -1
    return cfg, g, step


def block_stats(g, dflt, hot, sl, scale):
    x = g[:, sl]
    d = dflt[sl]
    h = hot[sl] != 0.0
    sd = x.std(axis=0)
    mean = x.mean(axis=0)
    ok = np.abs(d) > 0.01
    mean_d = np.median(mean[ok] / d[ok]) if ok.any() else float("nan")
    abs_d = np.median(np.abs(x).mean(axis=0)[ok] / np.abs(d[ok])) if ok.any() else float("nan")
    var = x.var(axis=0) / np.maximum(scale[sl], 1e-9) ** 2
    hv = var[h].mean() if h.any() else float("nan")
    nv = var[~h].mean() if (~h).any() else float("nan")
    ratio = hv / nv if (h.any() and (~h).any() and nv > 0.0) else float("nan")
    return float(np.median(sd)), mean_d, abs_d, int(h.sum()), ratio, float(hv) if h.any() else float("nan"), float(nv)


def fmt(v, spec="{:.4g}"):
    return "   -   " if v is None or (isinstance(v, float) and np.isnan(v)) else spec.format(v)


def report(path: Path, hot_frac: float, min_agents: int) -> None:
    cfg, g, step = read(path)
    print(f"== {path.name} · step {step} · 개체 {len(g)} · 유전자 칸 {g.shape[1]} · mut_model {cfg.mut_model} · 뜨거운 칸 몫 {hot_frac}")
    if len(g) < min_agents:
        print(f"   (개체 {len(g)} < {min_agents} — 개체 사이 통계가 거칠다)")
    ng = g.shape[1]
    dflt = b2.gene_defaults(cfg, True).astype(np.float64)
    if len(dflt) != ng:
        print(f"   주의: 설정에서 얻은 유전자 칸 수 {len(dflt)} != 체크포인트 {ng} — 배치가 다르다(앞 {min(ng, len(dflt))}칸만 읽는다)")
        m = min(ng, len(dflt))
        g, dflt, ng = g[:, :m], dflt[:m], m
    hot = b2.hot_flags(ng, hot_frac)
    sig, _, _ = b2.gene_bounds(cfg)
    scale = b2.brain_tables(cfg)[0][5].astype(np.float64)[:ng]
    print(f"{'블록':<12}{'칸':>5}{'σ':>6}{'sd':>10}{'mean/d':>9}{'|v|/d':>9}{'뜨거운':>6}{'hot/n':>9}")
    mut_cols = np.zeros(ng, dtype=bool)
    for name, (c0, n) in b2.block_table(cfg, genes=True).items():
        sl = slice(c0, c0 + n)
        s_blk = float(sig[c0]) if c0 < len(sig) else 0.0
        sd, md, ad, nh, ratio, _, _ = block_stats(g, dflt, hot, sl, scale)
        if s_blk > 0.0:
            mut_cols[sl] = True
        print(f"{name:<12}{n:>5}{s_blk:>6.2f}{fmt(sd):>10}{fmt(md, '{:.3f}'):>9}{fmt(ad, '{:.3f}'):>9}{nh:>6}{fmt(ratio, '{:.2f}'):>9}")
    sl = np.flatnonzero(mut_cols)
    if len(sl):
        x = g[:, sl]
        d = dflt[sl]
        h = hot[sl] != 0.0
        var = x.var(axis=0) / np.maximum(scale[sl], 1e-9) ** 2
        ok = np.abs(d) > 0.01
        ratio = var[h].mean() / var[~h].mean() if h.any() and (~h).any() and var[~h].mean() > 0 else float("nan")
        print(f"{'(σ>0 전체)':<12}{len(sl):>5}{'':>6}{fmt(float(np.median(x.std(axis=0)))):>10}"
              f"{fmt(float(np.median(x.mean(axis=0)[ok] / d[ok])) if ok.any() else float('nan'), '{:.3f}'):>9}"
              f"{fmt(float(np.median(np.abs(x).mean(axis=0)[ok] / np.abs(d[ok]))) if ok.any() else float('nan'), '{:.3f}'):>9}"
              f"{int(h.sum()):>6}{fmt(ratio, '{:.2f}'):>9}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("paths", nargs="+", type=Path, help="체크포인트 npz(옆에 같은 이름의 .json 설정이 있어야 한다)")
    ap.add_argument("--hot-frac", type=float, default=0.02, help="뜨거운 칸 몫(해시 고정 — 기본 0.02, 변이 설정과 무관하게 같은 칸)")
    ap.add_argument("--min-agents", type=int, default=20)
    args = ap.parse_args(argv)
    for p in args.paths:
        report(p, args.hot_frac, args.min_agents)
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
