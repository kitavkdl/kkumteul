"""가지 셋(brain-innate · evo-mutation · evo-sex)을 합친 자리의 시험 — 아비 쪽 변이 배율이 아비에게서 온 칸에만 걸리는가 ·
성선택 유전자 · 중립 표지도 새 변이 모형을 따르는가 · 전부 켠 세계가 살고 장부가 맞는가 · 전부 끄면 출생이 낀 길이에서도 옛 비트인가.

    python3 -m pytest -q tests/test_evo_merge.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul.world import World  # noqa: E402

NEU = 256


def cfg_of(**kw):
    base = dict(sex_enabled=True, mate_range=24.0, mut_model=1, neutral_n=NEU, cross_rate=0.01)
    return small("stage4", "conflict", "brain2", **{**base, **kw})


def parents(w, age_m=0, age_f=0):
    """부모 칸 0(어미) · 1(아비)을 살리고 유전자를 서로 다른 값으로. 빈 칸 번호를 돌려준다."""
    s = w.s
    s.alive[:] = False
    s.alive[0] = s.alive[1] = True
    s.n_hidden[0] = s.n_hidden[1] = w.cfg.h_init
    s.sigma[:2] = 0.1
    for name in ("b2g", "Win", "Wrec", "Wout", "bh", "alpha", "neu"):
        arr = getattr(s, name)
        arr[0] = 1.0
        arr[1] = -1.0
    s.ids[0], s.ids[1] = 1000, 1001
    s.sex[0], s.sex[1] = 1, 2
    s.age[0], s.age[1] = age_m, age_f
    return 2


def neu_rates(w, age_m=0, age_f=0, kids=60):
    """중립 표지에서 (어미에게서 온 칸의 변이 몫, 아비에게서 온 칸의 변이 몫)."""
    j = parents(w, age_m, age_f)
    seed = int(w.ip[k.Q_SEED])
    hit = np.zeros(2)
    tot = np.zeros(2)
    for cid in range(5000, 5000 + kids):
        k.copy_genome(w.s, 0, j, cid, w.fp, w.ip, 1)
        for c in range(NEU):
            src = 1 if k._pick(seed, cid, 2000 + c, 0, 1) == 1 else 0
            v = float(w.s.neu[j, c])
            tot[src] += 1
            hit[src] += v != (-1.0 if src else 1.0)
    return hit / tot


def test_fp_slots_and_rng_numbers_do_not_collide():
    names = [n for n in dir(k) if n.startswith("P_") and isinstance(getattr(k, n), int)]
    vals = [getattr(k, n) for n in names]
    assert len(set(vals)) == len(vals) and max(vals) == k.N_FP - 1          # 실수 설정 칸 번호가 겹치지 않는다(가지 셋이 저마다 끝에 덧붙였다)
    assert k.P_FEED_G_INIT != k.P_MUT_MODEL and k.P_MUT_BASE_F == 85 and k.P_FOVEA == 87 == k.N_FP - 4 and k.P_HID_INHERIT == 89
    streams = [getattr(rngmod, n) for n in dir(rngmod) if n.startswith("S_") and isinstance(getattr(rngmod, n), int)]
    assert len(set(streams)) == len(streams)
    w = World(cfg_of())
    bq = [getattr(b2, n) for n in dir(b2) if n.startswith("BQ_") and isinstance(getattr(b2, n), int)]
    assert len(set(bq)) == len(bq) and max(bq) < len(w.s.b2_p)
    assert w.cfg.n_out + 1100 <= 1200                                       # _pick 동전 번호 1100 + 출력이 색(1200)과 안 겹친다


def test_father_cells_mutate_three_times_as_often_in_neutral_markers():
    w = World(cfg_of())
    rm, rf = neu_rates(w)
    mu = w.cfg.mut_rate
    assert abs(rm - mu) < 0.012 and abs(rf - 3.0 * mu) < 0.02               # 어미 μ · 아비 3μ(나이는 둘 다 번식 시작 앞)


def test_father_age_only_moves_father_cells():
    w = World(cfg_of())
    rmin = w.cfg.repro_min_age
    rm0, rf0 = neu_rates(w, age_m=rmin, age_f=rmin)
    rm1, rf1 = neu_rates(w, age_m=rmin, age_f=3 * rmin)                     # 아비 나이만 3배 → 아비 배율 1 + 0.9 × 2 = 2.8배
    assert rm0 == rm1                                                       # 같은 동전 · 같은 μ
    assert 2.2 < rf1 / rf0 < 3.4


def test_old_genome_and_b2_genes_use_father_multiplier():
    w = World(cfg_of(mut_hot_frac=0.0))
    j = parents(w)
    s = w.s
    hit = np.zeros(2)
    tot = np.zeros(2)
    hb = np.zeros(2)
    tb = np.zeros(2)
    gt = s.b2_gt
    live = gt[1] > 0.0
    for cid in range(7000, 7040):
        k.copy_genome(s, 0, j, cid, w.fp, w.ip, 1)
        nh = w.cfg.h_init
        win = s.Win[j][:, :nh]
        for col in range(nh):
            v = win[:, col]
            src = 1 if np.sum(np.abs(v + 1.0) < 0.5) > np.sum(np.abs(v - 1.0) < 0.5) else 0    # 뉴런 통째로 한 부모(변이는 작다)
            tot[src] += len(v)
            hit[src] += np.sum(v != (-1.0 if src else 1.0))
        g = s.b2g[j].copy()
        mask = s.b2_xmask[j].copy()
        g0 = g.copy()
        b2.mutate_genes_v2(g, gt, int(w.ip[k.Q_SEED]), cid, s.b2_p, mask, 0, 0)
        for src in (0, 1):
            sel = live & (mask == src)
            tb[src] += sel.sum()
            hb[src] += np.sum(g[sel] != g0[sel])
    mu = w.cfg.mut_rate
    assert abs(hit[0] / tot[0] - mu) < 0.015 and abs(hit[1] / tot[1] - 3 * mu) < 0.03
    assert 2.4 < (hb[1] / tb[1]) / (hb[0] / tb[0]) < 3.6


def test_sex_genes_follow_new_model_and_old_model_always_moves():
    for mm, lo, hi in ((0, 0.999, 1.001), (1, 0.03, 0.13)):                 # 옛 식 = 출생마다 반드시 · 새 식 = 확률 μ(어미) ~ 3μ(아비) 사이
        w = World(cfg_of(mut_model=mm, orn_enabled=True, mate_choice=1))
        j = parents(w)
        s = w.s
        s.orn[0] = s.orn[1] = 0.5
        s.pref_orn[0] = s.pref_orn[1] = 0.25
        moved = 0
        n = 400
        for cid in range(9000, 9000 + n):
            k.copy_genome(s, 0, j, cid, w.fp, w.ip, 1)
            moved += (float(s.orn[j]) != 0.5) + (float(s.pref_orn[j]) != 0.25)
        assert lo <= moved / (2 * n) <= hi, (mm, moved / (2 * n))


def test_scale_rule_is_wide_only_for_output_weights():
    cfg = cfg_of()
    gt, _, _ = b2.brain_tables(cfg)
    wide = b2.mut_wide_mask(cfg)
    assert wide.sum() > 0 and np.allclose(gt[5, wide], 1.0)                 # ±3 → 1
    rest = ~wide
    tab = b2.block_table(cfg, genes=True)
    if "ctx_wm_m" in tab and tab["ctx_wm_m"][1] > 0:                        # 개체마다 뽑는 블록은 눈금 = 뽑는 폭
        c0, n = tab["ctx_wm_m"]
        assert np.allclose(gt[5, c0:c0 + n], max(cfg.brain2_ctx_wm_sigma, b2.MUT_FLOOR))
        rest[c0:c0 + n] = False
    assert np.allclose(gt[5, rest], np.maximum(np.abs(gt[0, rest]), b2.MUT_FLOOR))


def test_everything_on_world_lives_conserves_energy_and_has_births():
    w = World(small("stage4", "conflict", "brain2_ctx", sex_enabled=True, mate_range=24.0, mut_model=1, neutral_n=16, orn_enabled=True,
                    mate_choice=1, contest_enabled=True, brain2_fear_dir=1, brain2_gate_elig_lambda=0.8, brain2_amyg_ph_now=0.5))
    w.run(1500)
    assert int(w.s.alive.sum()) > 0 and rel_residual(w) < 1e-9
    assert w.s.counters[k.C_BIRTHS] > 0 and w.s.counters[k.C_MATINGS] > 0
    born = w.s.alive & (w.s.father >= 0)
    assert born.any() and (w.s.page_m[born] >= w.cfg.repro_min_age).all()


def test_everything_off_matches_asexual_old_formula_through_births():
    """전부 끈 세계와 '스위치는 있으나 0'인 세계의 해시가 출생이 여러 번 낀 길이에서 같다(새 필드 · 새 난수가 끈 길에 안 샌다)."""
    a = World(small("stage4", "conflict", "brain2"))
    b = World(small("stage4", "conflict", "brain2", mut_model=0, sex_enabled=False, neutral_n=0, brain2_fear_dir=0,
                    brain2_gate_elig_lambda=0.0, brain2_amyg_ph_now=0.0, feed_g_init=0.0, mut_base_f=7.0, mut_age_slope_f=5.0))
    a.run(1200)
    b.run(1200)
    assert a.s.counters[k.C_BIRTHS] > 20
    assert a.state_hash() == b.state_hash()
