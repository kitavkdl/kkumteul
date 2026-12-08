"""유성생식 · 성선택 · 중립 표지(evo-sex) 시험. 꺼져 있으면 옛 비트(박아 둔 해시 시험이 지킨다), 켜면 장부 · 섞기 · 짝짓기 · 겨루기 잠금.

    python3 -m pytest -q tests/test_sex.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import PINNED_HASH_300, rel_residual, small  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEX = dict(sex_enabled=True, mate_range=24.0)


def sex_cfg(*extra, **kw) -> Config:
    return small("stage4", "conflict", "brain2", *extra, **{**SEX, **kw})


def setup_parents(w: World, mom_val: float, dad_val: float):
    """두 부모 칸(0 · 1)을 살리고 b2g · 옛 유전체를 서로 반대 값으로 채운다. 빈 칸 번호를 돌려준다."""
    s = w.s
    s.alive[:] = False
    s.alive[0] = s.alive[1] = True
    s.n_hidden[0] = s.n_hidden[1] = w.cfg.h_init
    s.sigma[:2] = 0.1
    for name in ("b2g", "Win", "Wrec", "Wout", "bh", "alpha"):
        arr = getattr(s, name)
        arr[0] = mom_val
        arr[1] = dad_val
    s.ids[0], s.ids[1] = 1000, 1001
    return 2


# ======================= 섞기 =======================
def test_cross_b2g_blocks_are_chromosomes():
    """부모 전부 +1 대 전부 −1: 자식 칸이 모두 ±1이고 마스크와 맞고, 블록 안 부모 바뀜 횟수가 cross_rate와 맞는다."""
    w = World(sex_cfg(cross_rate=0.01, mutation_enabled=False))
    j = setup_parents(w, 1.0, -1.0)
    cuts = w.s.b2_cuts
    tot_flips = tot_edges = 0
    starts = []
    for cid in range(2000, 2040):
        k.copy_genome(w.s, 0, j, cid, w.fp, w.ip, 1)
        g = w.s.b2g[j]
        mask = w.s.b2_xmask[j]
        assert np.all(np.abs(g) == 1.0)
        assert np.array_equal(g == -1.0, mask == 1)         # 0 어미(+1) · 1 아비(−1)
        for b in range(len(cuts) - 1):
            seg = mask[cuts[b]:cuts[b + 1]]
            if len(seg) == 0:
                continue
            starts.append(int(seg[0]))
            tot_flips += int((seg[1:] != seg[:-1]).sum())
            tot_edges += len(seg) - 1
    rate = tot_flips / tot_edges
    assert 0.007 < rate < 0.014, rate                       # cross_rate 0.01
    assert 0.35 < np.mean(starts) < 0.65                    # 블록마다 시작 부모는 반반(독립 분리)


def test_cross_b2g_same_key_repeats_and_asexual_clears_mask():
    w = World(sex_cfg(mutation_enabled=False))
    j = setup_parents(w, 1.0, -1.0)
    k.copy_genome(w.s, 0, j, 3000, w.fp, w.ip, 1)
    a = w.s.b2g[j].copy()
    k.copy_genome(w.s, 0, j, 3000, w.fp, w.ip, 1)
    assert np.array_equal(a, w.s.b2g[j])                    # 난수 키 = (새끼 id, 칸): 같은 키는 같은 결과
    k.copy_genome(w.s, 0, j, 3001, w.fp, w.ip, -1)          # 무성 출생: 어미 줄 그대로 · 마스크 전부 0
    assert np.all(w.s.b2g[j] == 1.0) and not w.s.b2_xmask[j].any()


def test_cross_old_genome_is_neuron_level():
    """옛 유전체: 은닉 뉴런마다 Win · Wrec 열 · bh · Wout 열 · alpha가 한 부모에게서 통째로 온다."""
    w = World(sex_cfg(mutation_enabled=False))
    j = setup_parents(w, 1.0, -1.0)
    seen = set()
    s = w.s
    for cid in range(4000, 4030):
        k.copy_genome(s, 0, j, cid, w.fp, w.ip, 1)
        for kk in range(s.Win.shape[2]):
            cols = {float(v) for v in np.concatenate([s.Win[j, :, kk], s.Wrec[j, :, kk], s.Wout[j, :, kk], [s.bh[j, kk], s.alpha[j, kk]]])}
            assert len(cols) == 1 and cols <= {1.0, -1.0}, (cid, kk, cols)
            seen |= cols
    assert seen == {1.0, -1.0}


def test_cross_unequal_hidden_takes_larger_and_keeps_owner():
    w = World(sex_cfg(mutation_enabled=False))
    j = setup_parents(w, 1.0, -1.0)
    s = w.s
    s.n_hidden[0], s.n_hidden[1] = 3, 5
    for cid in range(5000, 5010):
        k.copy_genome(s, 0, j, cid, w.fp, w.ip, 1)
        assert s.n_hidden[j] == 5
        assert np.all(s.Win[j, :, 3:5] == -1.0)             # 아비에게만 있는 뉴런은 아비에게서


def test_cross_hidden_inherit_picks_one_parent_unbiased():
    """hidden_inherit = 1: 새끼의 뇌 크기는 한쪽 부모의 것(반반) — 큰 쪽으로 밀리지 않는다."""
    w = World(sex_cfg(mutation_enabled=False, hidden_inherit=1))
    j = setup_parents(w, 1.0, -1.0)
    s = w.s
    s.n_hidden[0], s.n_hidden[1] = 3, 5
    got = []
    for cid in range(5000, 5400):
        k.copy_genome(s, 0, j, cid, w.fp, w.ip, 1)
        got.append(int(s.n_hidden[j]))
    assert set(got) == {3, 5}
    assert 0.4 < got.count(5) / len(got) < 0.6


# ======================= 켜진 세계 =======================
def test_sex_world_lives_conserves_energy_and_repeats():
    cfg = sex_cfg(orn_enabled=True, mate_choice=1, contest_enabled=True, neutral_n=8)
    a = World(cfg)
    a.run(1200)
    a.check_sane()
    s = a.s
    assert rel_residual(a) < 1e-9
    st = a.sex_stats()
    assert st["matings"] > 0 and st["sex_f"] > 0 and st["sex_m"] > 0
    assert s.ledger[k.L_BIRTH] > 0
    b = World(cfg)
    b.run(1200)
    assert a.state_hash() == b.state_hash()
    kids = s.alive & (s.father >= 0)
    assert kids.any()
    assert np.all(s.sex[kids] > 0)
    assert np.all(s.father_age[kids] >= 0)


def test_sex_world_without_ext_has_room_for_mating_counter():
    # 암수는 확장 크기 없이도 켤 수 있다. 번식 커널이 counters[C_MATINGS]에 쓰니 계수기는 그만큼 길어야 한다(짧으면 배열 밖 힙을 덮어쓴다)
    w = World(small("stage4", "conflict", **SEX))
    assert not w.cfg.ext_size and len(w.s.counters) > k.C_MATINGS
    assert len(World(small("stage4", "conflict")).s.counters) == k.N_COUNTERS_BASE      # 암수가 꺼진 기본 크기 세계는 그대로


def test_mothers_are_female_and_fathers_exist():
    w = World(sex_cfg())
    w.run(800)
    s = w.s
    sex_of = {int(i): int(sx) for i, sx in zip(s.ids[s.alive], s.sex[s.alive])}
    kids = np.flatnonzero(s.alive & (s.father >= 0) & (s.parent >= 0))
    assert len(kids) > 0
    for c in kids:
        if int(s.parent[c]) in sex_of:
            assert sex_of[int(s.parent[c])] == 1            # 어미는 암컷


def test_mate_candidates_respect_range_energy_lockout():
    w = World(sex_cfg(contest_enabled=True, mate_range=16.0, mate_n=3))
    w.run(60)
    s, cfg = w.s, w.cfg
    k.build_grid(s.x, s.y, s.alive, w.fp[k.P_INV_CELL], cfg.grid_w, cfg.grid_h, s.a_start, s.a_items, s.cursor)
    mated = np.zeros(cfg.max_agents, dtype=np.bool_)
    cand = np.empty(16, dtype=np.int64)
    cd = np.empty(16, dtype=np.float64)
    step = w.step_no + 5
    found = 0
    for i in np.flatnonzero(s.alive & (s.sex == 1)):
        i = int(i)
        m = k._find_mates(s, i, step, w.fp, w.ip, mated, cand, cd)
        for r in range(m):
            q = cand[r]
            assert s.sex[q] == 2 and s.alive[q]
            dx = (s.x[q] - s.x[i] + 128) % 256 - 128
            dy = (s.y[q] - s.y[i] + 128) % 256 - 128
            assert dx * dx + dy * dy <= 16.0 ** 2 + 1e-9
            assert r == 0 or cd[r - 1] <= cd[r]
        if not m:
            continue
        found += 1
        q = int(cand[0])
        s.sex_tot[:] = 0
        s.hit_step[q] = step - 1                            # 겨루기 잠금: 맞은 수컷은 빠진다
        m2 = k._find_mates(s, i, step, w.fp, w.ip, mated, cand, cd)
        assert q not in cand[:m2] and s.sex_tot[k.ST_LOCKED] >= 1
        s.hit_step[q] = step - 1 - w.cfg.contest_lockout    # 잠금이 풀린 뒤에는 돌아온다
        m2 = k._find_mates(s, i, step, w.fp, w.ip, mated, cand, cd)
        assert q in cand[:m2]
        s.hit_step[q] = -1
        mated[q] = True                                     # 이 스텝에 이미 짝지은 수컷도 빠진다
        m3 = k._find_mates(s, i, step, w.fp, w.ip, mated, cand, cd)
        assert q not in cand[:m3]
        mated[q] = False
        e0 = s.energy[q]
        s.energy[q] = 0.0                                   # 에너지가 모자란 수컷도 빠진다
        m4 = k._find_mates(s, i, step, w.fp, w.ip, mated, cand, cd)
        assert q not in cand[:m4]
        s.energy[q] = e0
        break
    assert found > 0


def test_choice_softmax_prefers_high_ornament():
    """선호가 양수이면 점수가 높은(보이는 장식이 큰) 후보를 더 자주 고른다. 선호 0이면 균등."""
    w = World(sex_cfg(orn_enabled=True, mate_choice=1))
    w.run(5)
    s = w.s
    f = int(np.flatnonzero(s.alive & (s.sex == 1))[0])
    males = np.flatnonzero(s.alive & (s.sex == 2))[:3]
    assert len(males) == 3
    s.orn[males] = [0.0, 0.5, 2.0]
    s.voice_tr[males] = 0.0
    cand = np.array(males, dtype=np.int64)
    counts = np.zeros(3)
    for trial in range(600):
        s.ids[f] = 10_000 + trial               # 난수 키 (스텝, 어미 id)
        s.pref_orn[f] = 2.0
        pk, _ = k._choose_mate(s, f, 77, w.fp, w.ip, cand, 3)
        counts[pk] += 1
    assert counts[2] > counts[1] > counts[0]
    flat = np.zeros(3)
    for trial in range(600):
        s.ids[f] = 20_000 + trial
        s.pref_orn[f] = 0.0
        pk, top = k._choose_mate(s, f, 77, w.fp, w.ip, cand, 3)
        flat[pk] += 1
        assert top
    assert flat.min() > 140


def test_orn_visible_is_gene_unless_condition_on():
    w = World(sex_cfg(orn_enabled=True))
    s = w.s
    j = int(np.flatnonzero(s.alive)[0])
    s.orn[j] = 0.8
    s.eaten[j] = 0.0
    assert abs(k._visible_orn(s, j, s.sex_p) - 0.8) < 1e-6          # 기본: 조건과 상관없는 장식
    w2 = World(sex_cfg(orn_enabled=True, orn_condition=True, orn_ref=0.01))
    s2 = w2.s
    s2.orn[j] = 0.8
    s2.eaten[j] = 0.0
    assert k._visible_orn(s2, j, s2.sex_p) == 0.0                   # 켜면 × clip(실력/orn_ref)
    s2.age[j] = 1000
    s2.eaten[j] = 5.0                                               # 실력 0.005 → 0.5
    assert abs(k._visible_orn(s2, j, s2.sex_p) - 0.4) < 1e-6


def test_orn_cost_goes_to_basal_ledger_and_males_only():
    w = World(sex_cfg(orn_enabled=True, orn_cost=0.01))
    s = w.s
    w.run(2)
    s.orn[:] = 1.0
    before_e = s.energy.copy()
    lb = float(s.ledger[k.L_BASAL])
    k.sex_pass(s, -1)
    m = s.alive & (s.sex == 2)
    f = s.alive & (s.sex == 1)
    assert np.allclose(before_e[m] - s.energy[m], 0.01)
    assert np.array_equal(before_e[f], s.energy[f])
    assert abs((float(s.ledger[k.L_BASAL]) - lb) - 0.01 * int(m.sum())) < 1e-9


def test_voice_trace_decays_and_follows_output():
    w = World(sex_cfg(voice_halflife=100.0))
    s = w.s
    w.run(2)
    s.voice_tr[:] = 0.0
    s.act[:, 4] = 1.0
    s.act[:, 5] = 0.0
    for _ in range(100):
        k.sex_pass(s, -1)
    v = float(s.voice_tr[s.alive][0])
    assert abs(v - 0.5 * 0.5) < 0.01                        # 목표 0.5의 반감 100스텝 뒤 절반


# ======================= 중립 표지 · 갈래 켜기 · 끄면 같음 =======================
def test_neutral_marker_init_and_inherit():
    w = World(small("stage4", "conflict", "brain2", neutral_n=16))
    assert w.s.neu.shape[1] == 16
    v = w.s.neu[w.s.alive]
    assert abs(v.mean()) < 0.2 and 0.7 < v.std() < 1.3
    w.run(400)
    s = w.s
    assert s.counters[k.C_BIRTHS] > 0
    kids = s.alive & (s.parent >= 0)
    assert kids.any() and np.isfinite(s.neu[kids]).all()
    assert w.sex_stats()["neu_var"] > 0


def test_neutral_off_has_no_array_width_and_same_hash():
    a = World(small("stage4"))
    assert a.s.neu.shape[1] == 1
    a.run(300)
    assert a.state_hash() == PINNED_HASH_300[("stage4",)]


def test_branch_turn_on_assigns_sexes_and_runs():
    w = World(small("stage4", "conflict", "brain2"))
    w.run(150)
    cfg = Config.from_dict({**w.cfg.to_dict(), **SEX, "orn_enabled": True, "mate_choice": 1, "neutral_n": 4})
    w.set_config(cfg)
    s = w.s
    a = s.alive
    f, m = int((a & (s.sex == 1)).sum()), int((a & (s.sex == 2)).sum())
    assert f > 0 and m > 0 and abs(f - m) <= 0.3 * (f + m)
    assert (s.orn[a] > 0).all() and s.pref_orn[a].std() > 0
    assert s.neu.shape[1] == 4 and s.neu[a].std() > 0.5
    assert s.b2_xmask.shape == (cfg.max_agents, s.b2g.shape[1])
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    cfg2 = Config.from_dict({**cfg.to_dict(), "sex_enabled": False, "orn_enabled": False, "mate_choice": 0})
    w.set_config(cfg2)
    assert not w.s.sex.any()
    w.run(50)
    assert w.s.b2_xmask.shape == (1, 1)


def test_sex_off_default_is_old_bits():
    """꺼진 기본값: 새 필드는 모두 기본값이고 상태 해시가 박아 둔 값과 같다."""
    w = World(small("stage4", "conflict", "kinds"))
    w.run(300)
    assert w.state_hash() == PINNED_HASH_300[("stage4", "conflict", "kinds")]
    s = w.s
    assert not s.sex.any() and (s.father == -1).all() and (s.hit_step == -1).all() and not s.sex_tot.any()


def test_config_validation():
    with pytest.raises(ValueError):
        sex_cfg(sex_enabled=False, orn_enabled=True).validate()
    with pytest.raises(ValueError):
        sex_cfg(contest_enabled=True, conflict_enabled=False).validate()
    with pytest.raises(ValueError):
        sex_cfg(orn_condition=True).validate()


def test_reseed_in_sex_world_clones_with_random_sex():
    """머릿수가 min_agents 아래면 지금처럼 산 개체의 변이 복제본을 넣되 성은 무작위(아비 없음). 횟수는 reseeds 계수에 센다."""
    w = World(sex_cfg())
    w.run(3)
    s = w.s
    n0 = int(s.alive.sum())
    r0 = int(s.counters[k.C_RESEED])
    w.ip[k.Q_MIN_AGENTS] = n0 + 30
    added = k.reseed(w.step_no, s, w.fp, w.ip, 0)
    assert added == 30 and int(s.counters[k.C_RESEED]) - r0 == 30
    new = np.flatnonzero(s.alive & (s.birth_step == w.step_no) & (s.parent >= 0))
    assert len(new) >= 30
    assert np.all(s.father[new] == -1) and set(np.unique(s.sex[new])) == {1, 2}


# ======================= driftwatch (npz만 읽는 도구) =======================
def test_driftwatch_fst_and_ne():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import driftwatch as dw
    cfg = Config.from_dict({**Config().to_dict(), "bush_regions": 4, "bush_enabled": True})
    rng = np.random.default_rng(1)
    n = 800
    cx = np.array([128.0, 384.0, 128.0, 384.0])
    cy = np.array([128.0, 128.0, 384.0, 384.0])
    r = rng.integers(0, 4, n)
    x = cx[r] + rng.normal(0, 20, n)
    y = cy[r] + rng.normal(0, 20, n)
    age = np.full(n, 500)
    mixed = rng.normal(0, 1, (n, 8))
    split = mixed * 0.1 + np.array([-2.0, -0.7, 0.7, 2.0])[r][:, None]
    a = dw.one({"path": "a", "step": 0, "cfg": cfg, "x": x, "y": y, "age": age, "neu": mixed})
    b = dw.one({"path": "b", "step": 0, "cfg": cfg, "x": x, "y": y, "age": age, "neu": split})
    assert len(a["regions"]) == 4 and a["fst"] < 0.03 and b["fst"] > 0.9
    c = dw.one({"path": "c", "step": 5000, "cfg": cfg, "x": x, "y": y, "age": age, "neu": mixed * np.sqrt(0.9)})
    p = dw.pair(a, c)
    assert 0.85 < p["var_ratio"] < 0.95 and p["ne"] is not None and p["ne"] > 0
    assert dw.pair(c, a)["ne"] is None            # 분산이 늘었으면 어림하지 않는다
