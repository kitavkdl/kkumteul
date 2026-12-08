"""잉태 확률 유전 형질(hum_fecund_gene) 시험 — 뇌 2.0 유전자 블록 "fecund"(주기당 잉태 확률)를 번식 루프가 암컷마다 읽는다.

    python3 -m pytest -q tests/test_fecund_gene.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_human_repro import ACT_REPRO, births, conceive, fetus_slots, tot_energy  # noqa: E402
from test_human_repro import setup as hsetup  # noqa: E402
from test_norm import hand_world, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import human, human_repro as R  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import preflight as pf  # noqa: E402
from kkumteul import rng  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

GENE = dict(hum_fecund=0.22, hum_fecund_gene=True)
BASE = ("brain2_ctx",)


def col_of(cfg):
    return b2.block_table(cfg, genes=True)["fecund"][0]


# ---- 손 세계: 암컷 0 · 수컷 1 · 곁다리 2 (test_human_repro.setup과 같은 꼴 · 뇌 2.0 켜짐 · 변이 거의 없음) ----
def setup(n=5, **kw):
    base = dict(sex_enabled=True, mate_range=24.0, human_enabled=True, hum_preg=True, mut_model=1, mut_rate=1e-12)
    base.update(kw)
    w = hand_world(*BASE, n=n, **base)
    s = w.s
    for q in range(3, n):
        s.alive[q] = False
        s.counters[k.C_NALIVE] -= 1
    s.sex[:3] = (1, 2, 0)
    s.age[:] = 5000
    s.birth_step[:] = 0
    s.energy[:] = 0.9 * w.cfg.e_max
    s.energy[2] = 0.0
    s.act[:, ACT_REPRO] = 1.0
    s.x[0], s.y[0] = 50.0, 50.0
    s.x[1], s.y[1] = 52.0, 50.0
    s.x[2], s.y[2] = 200.0, 200.0
    s.ids[:] = np.arange(100, 100 + n)
    s.counters[k.C_NEXT_ID] = 1000
    regrid(w)
    return w


def test_off_is_old_layout_and_gene_column_is_zero():
    """꺼짐: 유전자 칸은 0 · σ 0 · hum_p 칸 0(옛 고정 확률 길) · 켜면 처음 값 = hum_fecund · σ 0.1 · 범위 안쪽."""
    off = setup(hum_fecund=0.22)
    c = col_of(off.cfg)
    assert not off.s.b2g[:, c].any() and off.s.hum_p[R.HU_FECUND_GENE] == 0.0
    assert b2.B2_VERSION == 21 and 21 in b2.B2_READABLE and b2.GENE_BLOCKS[-1][0] == "fecund"
    assert b2.brain_tables(off.cfg)[0][1, c] == 0.0
    on = setup(**GENE)
    gt = b2.brain_tables(on.cfg)[0]
    assert gt[0, c] == np.float32(0.22) and gt[1, c] == np.float32(0.1) and 0.0 < gt[2, c] < gt[3, c] < 1.0
    assert on.s.hum_p[R.HU_FECUND_GENE] == c + 1
    assert on.s.hum_p[R.HU_FECUND_EXP] == pytest.approx(365.25 / (R.CYCLE_DAYS * human.years(on.cfg, 1.0)))


def test_start_value_is_hum_fecund_for_every_living_agent():
    w = setup(**GENE)
    assert (w.s.b2g[w.s.alive, col_of(w.cfg)] == np.float32(0.22)).all()


def test_config_validation():
    d = small("stage4", "conflict", *BASE, human_enabled=True, hum_fecund=0.22).to_dict()
    for upd in ({"hum_fecund_gene": True, "hum_fecund": 1.0}, {"hum_fecund_gene": True, "human_enabled": False},
                {"hum_fecund_gene": True, "brain2_enabled": False}):
        with pytest.raises(ValueError):
            Config.from_dict({**d, **upd})


def test_fetus_takes_a_parent_gene_value():
    """섞기에서 블록 하나 = 염색체 하나: 새끼의 잉태 확률 유전자는 어미 · 아비 값 가운데 하나(변이는 출생 뒤라 잉태 때는 그대로)."""
    w = setup(**GENE)
    s, c = w.s, col_of(w.cfg)
    s.b2g[1, c] = np.float32(0.3)
    seen = set()
    for t in range(60):
        s.energy[:2] = 0.9 * w.cfg.e_max
        s.b2g[0, c] = np.float32(0.9)                    # 어미를 잘 잉태하는 값에 묶는다
        births(w, 10 + t)
        for j in fetus_slots(w):
            seen.add(float(s.b2g[j, c]))
            k._release_fetus(s, int(j), 0)
    assert seen and seen <= {float(np.float32(0.9)), float(np.float32(0.3))}


def _count(g, steps, **kw):
    w = setup(**{**GENE, **kw})
    s, c = w.s, col_of(w.cfg)
    if g is not None:
        s.b2g[0, c] = np.float32(g)
    n = 0
    for t in range(steps):
        s.energy[:2] = 0.9 * w.cfg.e_max
        births(w, 10 + t)
        j = fetus_slots(w)
        if j.size:
            n += 1
            k._release_fetus(s, int(j[0]), 0)
    return n, float(w.s.hum_p[R.HU_FECUND_EXP])


def test_gene_0p9_conceives_far_more_than_0p1():
    """같은 난수 용도로 개체 값만 다르다: 스텝당 확률 1 − (1 − g)^지수 · 0.9 쪽이 0.1 쪽보다 크게 많다."""
    hi, ex = _count(0.9, 3000)
    lo, _ = _count(0.1, 3000)
    p_hi, p_lo = 1.0 - 0.1 ** ex, 1.0 - 0.9 ** ex
    assert 0.7 * p_hi * 3000 < hi < 1.3 * p_hi * 3000
    assert 0.4 * p_lo * 3000 < lo < 1.6 * p_lo * 3000
    assert hi > 4 * lo


def test_gene_equal_to_fixed_matches_fixed_probability():
    """모두 0.22인 유전자 세계의 잉태 빈도 ≈ 고정 hum_fecund = 0.22 세계(옛 길)."""
    a, _ = _count(None, 3000, hum_fecund_gene=False)
    b, _ = _count(None, 3000)
    assert 0.75 * a < b < 1.25 * a


def test_energy_balance_with_gene_on():
    w = setup(**GENE)
    e0 = tot_energy(w)
    births(w, 10)
    assert tot_energy(w) == pytest.approx(e0)
    w2 = World(small("stage4", "ext", "conflict", *BASE, sex_enabled=True, mate_range=24.0, carry_enabled=True, human_enabled=True,
                     hum_preg=True, hum_lact=True, **GENE))
    for _ in range(4):
        w2.run(100)
        w2.check_sane()
        assert rel_residual(w2) < 1e-9


def test_stats_columns_only_when_on():
    w = setup(**GENE)
    out = R.stats(w.s, w.s.hum_p)
    assert out["hm_fecund_mean"] == pytest.approx(0.22, abs=1e-6) and out["hm_fecund_sd"] == pytest.approx(0.0, abs=1e-6)
    off = setup(hum_fecund=0.22)
    assert "hm_fecund_mean" not in R.stats(off.s, off.s.hum_p)


def test_state_hash_ignores_zero_gene_tail_only():
    """꺼진 세계: 맨 끝 두 칸(fecund · am_flee)이 0이면 해시에서 빠진다(칸을 0으로 다시 써도 같다). 켠 세계는 칸 값이 해시에 든다."""
    off = setup(hum_fecund=0.22)
    h0 = off.state_hash()
    off.s.b2g[:, col_of(off.cfg)] = 0.0
    assert off.state_hash() == h0
    on = setup(**GENE)
    h1 = on.state_hash()
    on.s.b2g[0, col_of(on.cfg)] = np.float32(0.5)
    assert on.state_hash() != h1


def test_toggling_gene_on_in_a_live_world_fills_zero_cells_only():
    off = setup(hum_fecund=0.22)
    c = col_of(off.cfg)
    off.s.b2g[1, c] = np.float32(0.4)                 # 이미 진화한 값은 건드리지 않는다
    off.s.egg_t[3] = -1                               # 태아 칸
    off.set_config(Config.from_dict({**off.cfg.to_dict(), "hum_fecund_gene": True}))
    assert off.s.b2g[0, c] == np.float32(0.22) and off.s.b2g[1, c] == np.float32(0.4) and off.s.b2g[3, c] == np.float32(0.22)
    off.s.egg_t[3] = 0


def test_preflight_checks_gene_mean_instead_of_fixed_value():
    w = setup(**GENE)
    assert not [m for m in pf.check_config(w.cfg, "on") if "hum_fecund" in m]          # 고정 0.22 검사는 건너뛴다
    assert not [m for m in pf.check_genes(w, "on") if "fecund" in m]                    # 평균 0.22 = 통과
    w.s.b2g[w.s.alive, col_of(w.cfg)] = 0.0
    assert [m for m in pf.check_genes(w, "on") if "fecund" in m]                        # 0이면 걸린다
    off_cfg = Config.from_dict({**w.cfg.to_dict(), "hum_fecund_gene": False, "hum_fecund": 0.5})
    assert any("hum_fecund" in m for m in pf.check_config(off_cfg, "on"))               # 꺼진 팔은 옛 검사 그대로


# ======================= 출산 때 어미 사망(hum_birth_death) =======================
def _deliver_all(**kw):
    w = hsetup(hum_preg=True, hum_miscarry=0.0, hum_miscarry_hit=0.0, **kw)
    j = conceive(w)
    G = int(w.s.hum_p[R.HU_GEST])
    tot0 = tot_energy(w)
    for t in range(1, G + 1):
        births(w, 10 + t)
    return w, j, G, tot0


def test_birth_death_zero_is_old_and_draws_nothing():
    w, j, G, tot0 = _deliver_all()
    s = w.s
    assert s.hum_p[R.HU_BIRTH_DEATH] == 0.0 and s.hm_rtot[R.HRT_BIRTH_DEATH] == 0.0
    assert s.alive[0] and s.alive[j] and s.energy[0] > 0.0 and tot_energy(w) == pytest.approx(tot0, rel=1e-12)


def test_birth_death_one_kills_the_mother_at_every_birth_but_the_baby_lives():
    w, j, G, tot0 = _deliver_all(hum_birth_death=1.0)
    s = w.s
    assert s.hum_p[R.HU_BIRTH_DEATH] == 1.0 and s.hm_rtot[R.HRT_BIRTH_DEATH] == 1.0
    assert s.alive[j] and s.energy[j] > 0.0 and s.birth_step[j] == 10 + G         # 갓난이는 살아서 태어난다
    assert s.energy[0] == 0.0 and s.alive[0]                                       # 어미는 에너지 0 — 죽음은 process_deaths가
    assert tot_energy(w) == pytest.approx(tot0, rel=1e-12)                         # 어미 에너지는 L_LOST 장부로(새로 생기거나 사라지지 않는다)
    mom_id = int(s.ids[0])
    nd = k.process_deaths(10 + G + 1, s, w.fp, w.ip)
    row = [r for r in range(nd) if int(s.dbuf[r, 0]) == mom_id]       # 손 세계의 곁 개체(에너지 0 · 늙음)도 같은 스텝에 죽을 수 있어 어미 줄을 id로 찾는다
    assert nd >= 1 and not s.alive[0] and s.alive[j] and len(row) == 1 and s.dbuf[row[0], 2] == k.DEATH_STARVE      # 굶어 죽음과 같은 길(원인 칸 · 계수기)
    w.check_sane()


def test_birth_death_validation_and_rng_slot():
    d = small("stage4", "conflict", human_enabled=True).to_dict()
    for upd in ({"hum_birth_death": 0.01}, {"hum_preg": True, "hum_birth_death": 1.5}, {"hum_preg": True, "hum_birth_death": -0.1}):
        with pytest.raises(ValueError):
            Config.from_dict({**d, **upd})
    Config.from_dict({**d, "hum_preg": True, "hum_birth_death": 0.015})
    assert rng.S_HUM_BIRTH_DEATH == 92
