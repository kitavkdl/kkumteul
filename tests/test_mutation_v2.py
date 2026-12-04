"""새 변이 모형(mut_model) 시험 — 쏠림 없음 · 편향 셋(뜨거운 자리 · 부모 나이 · 기능 상실) · 옛 유전체 · 끄면 옛 동작.

    python3 -m pytest -q tests/test_mutation_v2.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul.world import World  # noqa: E402

N = 2000                 # 합성 유전자 줄의 칸 수(칸마다 독립 난수)


def cfg_of(**kw):
    return small("stage4", "conflict", "brain2", mut_model=1, **kw)


def synth(cfg, start=1.0, lo=-100.0, hi=100.0, sigma=0.1, scale=1.0, n=N):
    """합성 유전자 표 (6, n): 처음 값 start · σ · 끝 · 뜨거운 표지 0 · 눈금 scale."""
    gt = np.zeros((6, n), dtype=np.float32)
    gt[0] = start
    gt[1] = sigma
    gt[2] = lo
    gt[3] = hi
    gt[5] = scale
    return gt, b2.pack_brain_params(cfg)


def run_gens(fn, g, gens, key0=1000):
    for t in range(gens):
        fn(g, key0 + t)
    return g


def test_rng_numbers_appended():
    assert rngmod.S_MUT_B2 == 56 and rngmod.S_MUT_OLD == 57
    assert rngmod.S_FC_MEAT == 55 and rngmod.S_B2_GENE == 42       # 앞 번호는 그대로


def test_no_drift_vs_old_rule_10000_generations():
    """선택 없이 mutate만 10,000번: 옛 식은 값 중앙값이 0 쪽으로 줄고(곱셈 떠돌기) 새 식은 처음 값에서 한쪽으로 안 끌린다. 같은 시험에서 둘을 견준다."""
    cfg = cfg_of()
    gt, P = synth(cfg, start=1.0)
    src = np.zeros(N, dtype=np.uint8)
    g_old = np.full(N, 1.0, dtype=np.float32)
    g_new = np.full(N, 1.0, dtype=np.float32)
    run_gens(lambda g, key: b2.mutate_genes(g, gt[:4], 7, key), g_old, 10000)
    run_gens(lambda g, key: b2.mutate_genes_v2(g, gt, 7, key, P, src, 0, -1), g_new, 10000)
    assert np.median(g_old) < 0.5 * 1.0           # 옛 식: 중앙값이 처음 값의 절반 아래로(0 근처의 덫으로) 닳는다
    assert abs(np.median(g_new) - 1.0) < 0.3      # 새 식: 중앙값이 처음 값 근처(표본 오차 ~0.09 · 한쪽으로 안 끌림)
    assert abs(np.mean(g_new) - 1.0) < 0.5        # 평균 변화 0 근처
    assert np.median(np.abs(g_new)) > 0.5         # 크기도 안 닳는다
    assert ((g_new >= -100.0) & (g_new <= 100.0)).all()


def test_clipped_only_at_bounds_and_sigma_zero_cells_frozen():
    cfg = cfg_of()
    gt, P = synth(cfg, start=1.0, lo=0.0, hi=2.0, sigma=0.1, scale=1.0)
    gt[1, :10] = 0.0                                # σ = 0인 칸은 그대로
    src = np.zeros(N, dtype=np.uint8)
    g = np.full(N, 1.0, dtype=np.float32)
    run_gens(lambda gg, key: b2.mutate_genes_v2(gg, gt, 3, key, P, src, 0, -1), g, 3000)
    assert (g[:10] == 1.0).all()
    assert ((g >= 0.0) & (g <= 2.0)).all()
    assert (g[10:] != 1.0).any() and ((g[10:] == 0.0).any() or (g[10:] == 2.0).any())   # 끝에서 잘린다


def test_scale_is_fixed_grid_not_current_value():
    """변이 크기는 지금 값이 아니라 고정 눈금: 값이 큰 칸과 0인 칸이 같은 크기로 움직인다(옛 식은 값에 비례)."""
    cfg = cfg_of()
    gt, P = synth(cfg, start=0.0, scale=1.0, sigma=0.1)
    P[b2.BQ_MUT_RATE] = 1.0
    src = np.zeros(N, dtype=np.uint8)
    small_v = np.zeros(N, dtype=np.float32)
    big_v = np.full(N, 50.0, dtype=np.float32)
    b2.mutate_genes_v2(small_v, gt, 5, 1, P, src, 0, -1)
    b2.mutate_genes_v2(big_v, gt, 5, 1, P, src, 0, -1)
    assert np.allclose(small_v, big_v - 50.0, atol=1e-4)              # 같은 난수 · 같은 눈금 = 같은 걸음
    # 세대당 분산 = μ · 2 · (mut_size · σ비율 · 눈금)² (μ = 1 · 비율 1 · 눈금 1)
    want = 2.0 * cfg.mut_size ** 2
    assert abs(np.var(small_v) - want) < 0.3 * want


def test_scales_symmetric_bounds_use_B_over_3():
    cfg = cfg_of()
    gt, _, _ = b2.brain_tables(cfg)
    assert gt.shape[0] == 6
    for name in ("am_out", "hp_out", "soc_out"):
        c0, n = b2.block_table(cfg, genes=True)[name]
        assert np.allclose(gt[5, c0:c0 + n], 1.0), name                  # ±3 → s = 1 (기본값 0이어도 두려움 출력과 같은 눈금)
    c0, n = b2.block_table(cfg, genes=True)["setpoint"]
    assert np.allclose(gt[5, c0:c0 + n], np.maximum(np.abs(gt[0, c0:c0 + n]), b2.MUT_FLOOR))   # 한쪽만 막힌 칸은 max(|기본값|, 바닥)


def test_hot_cells_fixed_by_index_hash():
    h1 = b2.hot_flags(5000, 0.02)
    h2 = b2.hot_flags(3000, 0.02)
    assert np.array_equal(h1[:3000], h2)                                  # 칸 번호의 해시 — 길이와 무관
    assert 0.01 < h1.mean() < 0.03                                        # 약 2%
    assert b2.hot_flags(100, 0.0).sum() == 0
    cfg = cfg_of(mut_hot_frac=0.02)
    hot = b2.hot_cells(cfg)
    gt, _, _ = b2.brain_tables(cfg)
    assert np.array_equal(hot, np.flatnonzero(gt[4] != 0.0)) and len(hot) > 10
    cfg2 = cfg_of(mut_hot_frac=0.02, seed=cfg.seed + 5)                   # 세계 씨앗과 무관
    assert np.array_equal(b2.hot_cells(cfg2), hot)


def event_rate(P, gt, src, age_m=0, age_f=-1, gens=300):
    """칸마다 변이가 일어난 비율(값이 바뀐 칸 몫) — 처음 값 0인 합성 줄."""
    cnt = np.zeros(gt.shape[1])
    for t in range(gens):
        g = np.zeros(gt.shape[1], dtype=np.float32)
        b2.mutate_genes_v2(g, gt, 11, 500 + t, P, src, age_m, age_f)
        cnt += (g != 0.0)
    return cnt / gens


def test_hot_cells_mutate_ten_times_more():
    cfg = cfg_of(mut_rate=0.02)
    gt, P = synth(cfg, start=0.0)
    gt[4, :200] = 1.0                                        # 앞 200칸이 뜨거운 칸
    src = np.zeros(N, dtype=np.uint8)
    r = event_rate(P, gt, src)
    assert abs(r[:200].mean() / r[200:].mean() - 10.0) < 2.0
    assert abs(r[200:].mean() - 0.02) < 0.004


def test_parent_age_and_sex_base_rates():
    """부모 나이 배율 = 1 + 기울기 × (나이 − 번식 시작)/번식 시작, 어미 · 아비 바탕 배율은 칸마다 제 부모의 것."""
    cfg = cfg_of(mut_rate=0.02, mut_base_m=1.0, mut_base_f=3.0, mut_age_slope=0.6, mut_age_slope_f=0.9, repro_min_age=200)
    gt, P = synth(cfg, start=0.0)
    src0 = np.zeros(N, dtype=np.uint8)
    base = event_rate(P, gt, src0, age_m=100).mean()                         # 번식 시작 나이 아래 = 배율 1
    assert abs(base - 0.02) < 0.004
    old = event_rate(P, gt, src0, age_m=400).mean()                          # 나이 200 위 → 1 + 0.6 × 1 = 1.6배
    assert abs(old / base - 1.6) < 0.25
    half = np.zeros(N, dtype=np.uint8)
    half[N // 2:] = 1                                                        # 뒤 절반은 아비에게서
    r = event_rate(P, gt, half, age_m=100, age_f=200)                        # 아비 나이 = 번식 시작 → 배율 3.0
    assert abs(r[N // 2:].mean() / r[:N // 2].mean() - 3.0) < 0.6
    r = event_rate(P, gt, half, age_m=100, age_f=400)                        # 아비 3.0 × (1 + 0.9 × 1) = 5.7
    assert abs(r[N // 2:].mean() / r[:N // 2].mean() - 5.7) < 1.1


def test_lof_bias_shrinks_mean_abs_value():
    cfg = cfg_of()
    gt, P = synth(cfg, start=1.0)
    src = np.zeros(N, dtype=np.uint8)
    base = np.full(N, 1.0, dtype=np.float32)
    lof = np.full(N, 1.0, dtype=np.float32)
    P0 = P.copy()
    P0[b2.BQ_MUT_LOF] = 0.0
    P2 = P.copy()
    P2[b2.BQ_MUT_LOF] = 0.2
    for t in range(2000):
        b2.mutate_genes_v2(base, gt, 9, 800 + t, P0, src, 0, -1)
        b2.mutate_genes_v2(lof, gt, 9, 800 + t, P2, src, 0, -1)
    assert abs(np.abs(base).mean() - 1.0) < 0.3                              # 끄면 평균 |v|가 한쪽으로 안 끌린다(걸음의 흩어짐 안)
    assert np.abs(lof).mean() < np.abs(base).mean() - 0.1                    # p = 0.2면 줄어든다


def test_world_off_hash_ignores_page_m_and_on_records_parent_age():
    """mut_model = 0이면 해시가 page_m을 안 넣고(옛 해시와 같음) 켜면 낳은 부모 나이가 적히고 장부가 맞는다."""
    off = World(small("stage4", "conflict", "brain2"))
    on = World(small("stage4", "conflict", "brain2", mut_model=1))
    off.run(400)
    on.run(400)
    assert off.s.counters[k.C_BIRTHS] > 0 and on.s.counters[k.C_BIRTHS] > 0
    born = on.s.alive & (on.s.parent >= 0)
    assert born.any() and (on.s.page_m[born] > 0).any()                      # 낳은 부모의 나이
    h = off.state_hash()
    off.s.page_m[:] = 7                                                      # 꺼진 세계는 이 칸이 해시에 안 든다
    assert off.state_hash() == h
    assert off.state_hash() != on.state_hash()
    eb = on.energy_balance()
    assert abs(eb["residual"]) < 1e-6 * max(1.0, eb["spawn"])


def test_old_genome_new_rule_only_mu_cells_change_and_variance_matches():
    """옛 유전체 가중치(Win)는 칸마다 확률 μ로만 변이하고 세대당 분산은 옛 "모든 칸 N(0, sig)"에 나이 배율을 곱한 것과 같다."""
    wo = World(small("stage4", "conflict", mut_model=0))
    wn = World(small("stage4", "conflict", mut_model=1))
    for w in (wo, wn):
        w.run(2)

    def one_birth(w, cid):
        s = w.s
        i = int(np.flatnonzero(s.alive)[0])
        j = int(np.flatnonzero(~s.alive)[0])
        k._reset_body(s, j, cid, s.ids[i], 1, 0, w.step_no, 1.0, 1.0, 0.0, 1.0)
        k.copy_genome(s, i, j, cid, w.fp, w.ip)
        d = (s.Win[j] - s.Win[i]).astype(np.float64)
        s.alive[j] = False
        s.counters[k.C_NALIVE] -= 1
        return d

    chg, vo, vn = [], [], []
    for t in range(40):
        do = one_birth(wo, 9000 + t)
        dn = one_birth(wn, 9000 + t)
        vo.append(np.var(do))
        vn.append(np.var(dn))
        chg.append((dn != 0.0).mean())
    i0 = int(np.flatnonzero(wn.s.alive)[0])
    mult = float(k.mut_age_mult(wn.fp, wn.ip, wn.s.age[i0]))
    mu = min(1.0, wn.cfg.mut_rate * mult)
    assert abs(np.mean(chg) - mu) < 0.3 * mu                                 # 칸 몫이 μ 안팎만 변이
    assert abs(np.mean(vn) / np.mean(vo) - mult) < 0.35 * mult               # 분산 = 나이 배율 × 옛 분산


def test_hipp_out_lock_freezes_only_hp_out_cells():
    """brain2_hipp_out_lock: 해마 출력 유전자(hp_out) 칸만 σ 0 — 변이 뒤에도 처음 값 그대로이고, 다른 칸은 끈 세계와 비트까지 같다(두 변이 모형 모두)."""
    off = small("stage4", "conflict", "brain2_hipp", mut_model=1)
    on = small("stage4", "conflict", "brain2_hipp", mut_model=1, brain2_hipp_out_lock=True)
    names = [e[0] for e in b2.GENE_BLOCKS]
    cuts = b2.gene_cuts(off)
    a, z = int(cuts[names.index("hp_out")]), int(cuts[names.index("hp_out") + 1])
    assert z > a and (b2.gene_cuts(on) == cuts).all()
    gt_off, gt_on = b2.brain_tables(off)[0], b2.brain_tables(on)[0]
    hp = np.zeros(gt_off.shape[1], dtype=bool)
    hp[a:z] = True
    assert (gt_off[1, hp] == np.float32(0.1)).all() and (gt_on[1, hp] == 0.0).all()
    assert np.array_equal(gt_off[:, ~hp], gt_on[:, ~hp]) and np.array_equal(gt_off[[0, 2, 3, 4, 5]], gt_on[[0, 2, 3, 4, 5]])
    P = b2.pack_brain_params(on)
    assert np.array_equal(P, b2.pack_brain_params(off))
    src = np.zeros(gt_on.shape[1], dtype=np.uint8)
    for fn in (lambda gg, gt, key: b2.mutate_genes_v2(gg, gt, 3, key, P, src, 0, -1), lambda gg, gt, key: b2.mutate_genes(gg, gt, 3, key)):
        g_off, g_on = gt_off[0].copy(), gt_on[0].copy()
        g_off[hp] = g_on[hp] = 0.7                       # 써 넣은 값(--b2g-set)도 그대로 대물림되는가
        for t in range(400):
            fn(g_off, gt_off, 5000 + t)
            fn(g_on, gt_on, 5000 + t)
        assert (g_on[hp] == np.float32(0.7)).all() and (g_off[hp] != np.float32(0.7)).any()
        assert np.array_equal(g_on[~hp], g_off[~hp]) and (g_on[~hp] != gt_on[0][~hp]).any()
