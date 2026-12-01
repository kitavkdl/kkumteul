"""뇌 2.0 "가" 단계 조각 7 시험 — 세계에 끼우기: 갈고리 · 출생과 변이 · 넘어오기 · 장부 · 끊고 잇기. 설계 10절.

    python3 -m pytest -q tests/test_brain2_world.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import PINNED_HASH_300, rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

OFF_ALL = {"brain2_" + name: False for name in b2.SWITCHES}
NOT_COMPARED = ("b2", "b2g")


def b2_cfg(*presets, **kw) -> Config:
    return small("stage4", "conflict", "brain2", *presets, **kw)


def block(w: World, name: str, genes: bool = False):
    """(시작 칸, 길이) — 켠 세계의 배치표."""
    return b2.block_table(w.cfg, genes=genes)[name]


def rows(w: World, name: str) -> np.ndarray:
    """산 개체들의 상태 블록 (n_alive, 길이)."""
    start, n = block(w, name)
    return w.s.b2[w.s.alive][:, start:start + n]


# ======================= 꺼진 부위 = 몸 세계 =======================
def test_all_parts_off_equals_body_world():
    """스위치 아홉을 모두 끄면 행동이 같다: b2 · b2g 말고 저장 필드가 모두 같다(입력 크기는 둘 다 brain2_size)."""
    a = World(b2_cfg(**OFF_ALL))
    b = World(small("stage4", "conflict", "brain2_size", body_enabled=True))
    assert a.cfg.brain2_enabled and not b.cfg.brain2_enabled
    a.run(300)
    b.run(300)
    xa, xb = a.state_arrays(), b.state_arrays()
    assert set(xa) == set(xb)
    for name in xa:
        if name in NOT_COMPARED:
            continue
        assert np.array_equal(xa[name], xb[name]), name
    assert a.s.counters[k.C_BIRTHS] > 0 and a.state_hash() != b.state_hash()     # b2 · b2g는 켠 쪽에만 있다
    assert not a.s.b2_tot.any()


def test_off_world_hash_pinned():
    w = World(small("stage4"))
    w.run(300)
    assert w.state_hash() == PINNED_HASH_300[("stage4",)]


# ======================= 에너지 장부 =======================
def test_ledger_residual_zero():
    """시험 14: 뇌 값이 있는 세계에서 에너지는 새지도 생기지도 않는다. 세 갈래가 장부의 뇌 칸에 오른다."""
    w = World(b2_cfg(brain2_cost_rest=0.001, brain2_cost_act=0.001, brain2_cost_plast=0.001))
    agent_steps = 0
    for _ in range(300):
        agent_steps += int(w.s.alive.sum())
        w.step()
    w.check_sane()
    assert rel_residual(w) < 1e-9
    tot = w.s.b2_tot
    assert abs(tot[b2.BT2_REST] - 0.001 * agent_steps) < 1e-6 * agent_steps
    assert tot[b2.BT2_ACT] > 0 and tot[b2.BT2_PLAST] > 0
    sm = w.summary()
    assert sm["b2_cost"] == pytest.approx(float(tot.sum())) and sm["b2_cost"] > 0
    # 같은 세계에서 계수가 0이면 뇌 값이 하나도 안 든다
    z = World(b2_cfg())
    z.run(100)
    assert not z.s.b2_tot.any() and z.summary()["b2_cost"] == 0.0 and rel_residual(z) < 1e-9


# ======================= 끊고 잇기 =======================
def test_resume_equals_uninterrupted(tmp_path):
    cfg = b2_cfg(season_enabled=True, season_period=120, winter_len=50, huddle_enabled=True)
    w = World(cfg)
    w.run(150)
    s = w.s
    a = s.alive
    assert s.b2[a].any() and s.b2g[a].any() and (rows(w, "go") != 1.0).any()      # 배운 흔적이 있다
    arrays = {kk: v.copy() for kk, v in w.state_arrays().items()}
    step0 = w.step_no
    path = ckpt.save(w, tmp_path / "ck")
    w.run(150)
    want = w.state_hash()
    # (1) 배열만 읽어 이어 돌림
    w2 = World(cfg, populate=False)
    w2.step_no = step0
    assert w2.load_arrays(arrays)
    w2.run(150)
    assert w2.state_hash() == want
    # (2) 체크포인트 저장 · 읽기
    w3, _ = ckpt.load(path)
    assert w3.s.b2_p[b2.BQ_ON] == 1.0 and w3.state_hash() == json.loads(path.with_suffix(".json").read_text())["state_hash"]
    w3.run(150)
    assert w3.state_hash() == want
    # (3) 같은 설정으로 처음부터 다시 돌려도 같다
    w4 = World(cfg)
    w4.run(300)
    assert w4.state_hash() == want


def test_checkpoint_refuses_other_layout_version(tmp_path):
    w = World(b2_cfg())
    w.run(10)
    path = ckpt.save(w, tmp_path / "ck")
    meta_path = path.with_suffix(".json")
    meta = json.loads(meta_path.read_text())
    assert meta["b2_version"] == b2.B2_VERSION
    meta["b2_version"] = b2.B2_VERSION + 1
    meta_path.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="뇌 2.0"):
        ckpt.load(path)


# ======================= 켜고 끄기 =======================
def test_switch_on_from_old_checkpoint(tmp_path):
    """꺼진 세계의 체크포인트를 brain2로 읽는다: 넘어온 개체는 옛 뇌와 같게(문이 거의 열림 · G = N = 1 · 비평가 0 · 시상이 거의 안 바꿈)."""
    base = small("stage4", "conflict", "brain2_size")
    w0 = World(base)
    w0.run(120)
    path = ckpt.save(w0, tmp_path / "ck")
    on_cfg = Config.from_dict({**base.to_dict(), "body_enabled": True, "brain2_enabled": True})
    # 켜기 전 한 스텝을 더 돌려 obs를 채운다(저장하지 않는 칸이라 읽은 직후는 0이다)
    w, _ = ckpt.load(path)
    assert w.s.b2.shape == (base.max_agents, 1)
    w.run(1)
    obs_in = w.s.obs.copy()
    w.set_config(on_cfg)
    s = w.s
    a = s.alive
    assert s.b2.shape[0] == base.max_agents and s.b2.shape[1] == w.s.b2_l[b2.L_NB] > 1 and s.b2g.shape[1] == w.s.b2_l[b2.L_NG]
    assert s.b2_p[b2.BQ_ON] == 1.0 and (s.b2_l[b2.L_SW0:b2.L_SW0 + 9] == 1).all()
    assert (rows(w, "go") == 1.0).all() and (rows(w, "nogo") == 1.0).all()            # G == N == 1
    assert not rows(w, "v_w").any() and not rows(w, "v_e").any() and not rows(w, "delta").any()   # 비평가는 0에서
    assert (rows(w, "stn") == 1.0).all()
    assert not s.b2[~a].any() and not s.b2g[~a].any()                                   # 죽은 칸은 비어 있다
    # 넘어온 개체의 유전자는 넘어온 꼴 기본값이고 작업 기억 읽기 무게는 0
    gd = b2.gene_defaults(on_cfg, fresh=False)
    assert np.array_equal(s.b2g[a], np.tile(gd, (int(a.sum()), 1)))
    gs, gn = block(w, "wm_w", genes=True)
    assert not s.b2g[a][:, gs:gs + gn].any()
    # 시상을 지난 obs가 안 지난 것과 0.2% 안(편향 6의 문)
    body = b2.body_signals(s, w.fp, w.ip)
    groups = b2.sense_groups(on_cfg)
    idx = np.flatnonzero(a)
    worst = 0.0
    for i in idx:
        o = obs_in[i].copy()
        before = o.copy()
        bb, gg = s.b2[i].copy(), s.b2g[i].copy()
        b2.agent_pre(bb, gg, s.b2_l, s.b2_p, o, body[i], groups, int(s.ids[i]), w.step_no)
        i0 = on_cfg.brain_in0
        o[i0:] = before[i0:]            # 뇌 블록 입력은 새로 쓰는 칸
        worst = max(worst, float(np.abs(o - before).max() / max(1.0, np.abs(before).max())))
    assert worst < 3e-3, worst
    # 첫 스텝은 시상밑핵이 한 번 멈칫하게 하고(같은 고리의 통로가 모두 같아 갈등 1) 열두 스텝 안에 풀린다 → 열두 스텝 뒤 문이 0.85 ~ 0.95(g ≈ 0.9)
    kg, _ = block(w, "gate")
    w.run(1)
    first = float(w.s.b2[w.s.alive][:, kg:kg + 12].mean())
    w.run(11)
    g = w.s.b2[w.s.alive][:, kg:kg + 12]
    print(f"\n[넘어온 개체의 문] 첫 스텝 {first:.3f} · 열두 스텝 뒤 {float(g.mean()):.3f} · 시상 어긋남 {worst:.2e}")
    assert 0.85 < float(g.mean()) < 0.95, float(g.mean())
    w.run(60)
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()


def test_switch_off_clears(tmp_path):
    """켠 체크포인트를 꺼서 읽는다: 뇌 상태가 지워지고(모양 (n, 1)) 오류 없이 돈다."""
    on = b2_cfg()
    w0 = World(on)
    w0.run(80)
    assert w0.s.b2.shape[1] > 1
    path = ckpt.save(w0, tmp_path / "ck")
    off = Config.from_dict({**on.to_dict(), "brain2_enabled": False})
    w, _ = ckpt.load(path, off)
    assert w.s.b2.shape == (on.max_agents, 1) and w.s.b2g.shape == (on.max_agents, 1)
    assert not w.s.b2.any() and not w.s.b2g.any() and w.s.b2_p[b2.BQ_ON] == 0.0
    w.run(40)
    assert rel_residual(w) < 1e-9 and not w.s.b2.any() and not any(kk.startswith("b2_") for kk in w.summary())
    # 같은 세계를 켰다 껐다 해도 꺼진 동안의 상태는 지워진 채로
    w1 = World(on)
    w1.run(30)
    w1.set_config(off)
    assert w1.s.b2.shape == (on.max_agents, 1) and w1.s.b2_l[b2.L_SW0] == 0
    w1.set_config(on)
    assert w1.s.b2.shape[1] > 1 and (rows(w1, "go") == 1.0).all()
    w1.run(30)
    assert rel_residual(w1) < 1e-9


def test_set_config_refreshes_switches_and_params():
    w = World(b2_cfg())
    w.run(5)
    assert (w.s.b2_l[b2.L_SW0:b2.L_SW0 + 9] == 1).all()
    w.set_config(Config.from_dict({**w.cfg.to_dict(), "brain2_gate": False, "brain2_gate_explore": 0.07}))
    assert w.s.b2_l[b2.L_SW_GATE] == 0 and w.s.b2_l[b2.L_SW_STEM] == 1 and w.s.b2_p[b2.BQ_EXPLORE] == 0.07
    assert w.s.b2.shape[1] > 1 and w.s.b2.any()           # 켠 채로 바꾼 것이라 상태는 그대로
    w.run(20)
    assert rel_residual(w) < 1e-9


# ======================= 출생 · 변이 =======================
def _newborn_row(w: World, j: int, parent_slot: int) -> None:
    """빈 칸 j에 parent_slot의 새끼를 태운다(kernels._child와 같은 길)."""
    s = w.s
    s.alive[j] = False
    k._child(s, parent_slot, j, w.step_no, w.fp, w.ip, 1.0, k.BIRTH_NATURAL, 0)


def test_reused_slot_is_fresh():
    """죽은 개체의 칸에 새 개체가 태어나면 앞 개체의 평생 상태가 한 칸도 안 남는다. 유전자는 부모의 것 ± 변이."""
    w = World(b2_cfg(mutation_enabled=True))
    w.run(120)
    s = w.s
    idx = np.flatnonzero(s.alive)
    parent, j = int(idx[0]), int(idx[1])
    assert s.b2[j].any()
    pg = s.b2g[parent].copy()
    s.b2[j] = 123.0                 # 앞 개체가 남긴 쓰레기
    s.b2g[j] = 456.0
    step = w.step_no
    _newborn_row(w, j, parent)
    assert s.birth_step[j] == step and s.alive[j] and not s.b2[j].any()          # 평생 상태 비움
    b2.brain2_inherit(step, s, w.fp, w.ip)
    want = np.zeros(s.b2.shape[1], dtype=np.float32)
    gd = b2.gene_defaults(w.cfg, True)
    sig, lo, hi = b2.gene_bounds(w.cfg)
    # 평생 상태 == init_agent가 주는 값(문 G · N = 유전자 처음 값 · 시상밑핵 1 · 나머지 0)
    ref_b, ref_g = np.zeros_like(want), s.b2g[j].copy()
    b2.init_agent(ref_b, ref_g, s.b2_l, s.b2_p, ref_g.copy(), int(s.ids[j]), False)
    assert np.array_equal(s.b2[j][:], ref_b) and (s.b2[j] != 123.0).all()
    # 유전자: 부모 ± 변이(범위 안 · 부모와 다름 · 변이가 작음)
    cg = s.b2g[j]
    assert not np.array_equal(cg, pg) and ((cg >= lo) & (cg <= hi)).all() and (cg != 456.0).all()
    moved = np.abs(cg - pg)
    scale = np.maximum(np.abs(pg), 0.1)
    assert (moved <= 8.0 * sig * scale + 1e-4 * np.maximum(1.0, np.abs(pg))).all()
    # 변이가 꺼져 있으면 그대로 베낀다
    w2 = World(b2_cfg(mutation_enabled=False))
    w2.run(30)
    s2 = w2.s
    i2 = np.flatnonzero(s2.alive)
    p2, j2 = int(i2[0]), int(i2[1])
    _newborn_row(w2, j2, p2)
    b2.brain2_inherit(w2.step_no, s2, w2.fp, w2.ip)
    assert np.array_equal(s2.b2g[j2], s2.b2g[p2])


def test_random_genome_birth_uses_fresh_defaults_and_draws_wm_weights():
    """부모 없이 태어난 개체(처음 무리 · 전멸 뒤 재투입)는 새 개체 기본값 + 개체마다 뽑은 작업 기억 읽기 무게."""
    w = World(b2_cfg())
    s = w.s
    a = np.flatnonzero(s.alive)
    gd = b2.gene_defaults(w.cfg, True)
    gs, gn = block(w, "wm_w", genes=True)
    ms, mn = block(w, "ctx_wm_m", genes=True)                    # 조각 14: 작업 기억 → 겉질 이득의 무게 M도 개체마다 뽑는다
    for i in a[:5]:
        row = s.b2g[i].copy()
        want = gd.copy()
        want[gs:gs + gn] = 0.0
        row_wo = row.copy()
        row_wo[gs:gs + gn] = 0.0
        row_wo[ms:ms + mn] = 0.0
        assert np.array_equal(row_wo, want) and row[ms:ms + mn].std() > 0.2
        wm = row[gs:gs + gn]
        assert wm.std() > 0.3 and abs(wm.mean()) < 0.2           # N(0, 0.5)
    assert not np.array_equal(s.b2g[a[0]][gs:gs + gn], s.b2g[a[1]][gs:gs + gn])    # 개체마다 다르다
    # 전멸 뒤 재투입도 같다(무리 전체가 죽은 칸에서 무작위 유전체가 새로 들어온다)
    w.s.energy[:] = -1.0
    w.s.b2g[:] = 77.0
    w.step()
    w.step()
    s = w.s
    alive = np.flatnonzero(s.alive)
    assert len(alive) > 0
    assert np.isfinite(s.b2g[alive]).all() and (s.b2g[alive] != 77.0).all()


def test_gene_mutation_bounded_and_relative():
    """200세대 흉내(brain2_inherit만 되풀이): 모든 유전자가 범위 안 · σ가 0인 칸은 그대로 · 큰 값은 값에 비례해서, 0인 칸도 움직인다."""
    w = World(b2_cfg(mutation_enabled=True))
    w.run(5)
    s = w.s
    i = int(np.flatnonzero(s.alive)[0])
    sig, lo, hi = b2.gene_bounds(w.cfg)
    frozen = np.array([block(w, "setpoint", True)[0], block(w, "go0", True)[0] + 3])
    s.b2_gt[1, frozen] = 0.0                                    # 이 칸들은 변이 σ = 0
    g0 = s.b2g[i].copy()
    tau_w = block(w, "sleep", True)[0]                           # G_SLEEP의 τ_w(수백) — 절대 변이면 안 움직이는 눈금
    first = s.b2g[i].copy()
    for gen in range(200):
        s.birth_step[i] = w.step_no
        s.parent[i] = 0
        s.ids[i] += 1                                           # 새 세대 = 새 id(난수 열쇠)
        b2.brain2_inherit(w.step_no, s, w.fp, w.ip)
        cur = s.b2g[i]
        assert ((cur >= lo) & (cur <= hi)).all(), gen
        if gen == 0:
            first = cur.copy()
    assert (s.b2g[i][frozen] == g0[frozen]).all()
    # 상대 변이: 200이던 τ_w가 한 세대에 σ × 200 안팎(≥ 0.3)으로 움직인다 · 문턱(0.7)은 그만큼 못 움직인다
    assert abs(first[tau_w] - g0[tau_w]) > 0.1 and abs(first[tau_w] - g0[tau_w]) < 40.0
    assert abs(first[tau_w + b2.GS_THETA_ON] - g0[tau_w + b2.GS_THETA_ON]) < 0.2
    # 0인 칸(이득 행렬 · 치우침)도 0에서 떠난다
    gz = block(w, "nm_bias", True)[0]
    assert (s.b2g[i][gz:gz + 7] != 0.0).any()
    # 변이를 한 세대 돌릴 때마다 모든 칸이 같은 난수 열쇠로 같은 결과를 낸다(재현성)
    w2 = World(b2_cfg(mutation_enabled=True))
    w2.run(5)
    s2 = w2.s
    s2.b2_gt[1, frozen] = 0.0
    s2.birth_step[i] = w2.step_no
    s2.parent[i] = 0
    s2.ids[i] += 1
    b2.brain2_inherit(w2.step_no, s2, w2.fp, w2.ip)
    assert np.array_equal(s2.b2g[i], first)


def test_rng_numbers_untouched():
    assert rngmod.S_B2_GENE == 42 and rngmod.S_B2_EXPLORE == 43 and rngmod.S_B2_CLOCK == 44 and rngmod.S_BODY_GENE == 41


# ======================= 갈고리 · 몸 신호 =======================
def test_mod_follows_dopamine_burst_and_body_gate_returns_when_nm_off():
    w = World(b2_cfg())
    w.run(60)
    s = w.s
    # 갈고리를 손으로 한 번: 학습 조절 신호가 앞 스텝의 도파민 터짐으로 덮인다
    kb, _ = block(w, "nm_burst")
    da_burst = s.b2[:, kb + b2.NM_DA].copy()
    b2.brain2_pre(w.step_no, s, w.fp, w.ip)
    a = s.alive
    assert np.allclose(s.mod[a], da_burst[a], atol=1e-6) and np.abs(s.mod[a]).max() > 0
    # nm 스위치를 끄면 임시 도파민 문(body_gate)이 다시 맡는다(몸 세계와 같게)
    off = World(b2_cfg(brain2_nm=False))
    off.run(40)
    assert (off.s.da_avg[off.s.alive] != 0).any()


def test_body_signals_from_world_state():
    w = World(b2_cfg())
    w.run(40)
    s = w.s
    i = int(np.flatnonzero(s.alive)[3])
    s.energy[i] = 2.5 * w.cfg.e_repro
    s.musc_f[i] = np.arange(9) / 9.0
    s.pain[i] = 0.4
    s.touch[i] = 2.0
    s.ate[i] = 1.0
    s.nm[i] = [0.1, 0.2, 0.3, 0.4, 0.5]
    s.age[i] = 100
    body = b2.body_signals(s, w.fp, w.ip)
    assert body.shape == (s.alive.shape[0], b2.N_BI) and body.dtype == np.float64
    assert body[i, b2.BI_ENERGY] == pytest.approx(2.5)
    assert body[i, b2.BI_FATIGUE] == pytest.approx(np.mean(np.arange(9) / 9.0))
    assert body[i, b2.BI_PAIN] == pytest.approx(0.4, abs=1e-6)
    assert body[i, b2.BI_TOUCH] == pytest.approx(1.0)                  # 맞은 닿음(2.0)도 1로 묶는다 — 몸의 반사와 같은 눈금
    assert body[i, b2.BI_ATE] == pytest.approx(1.0 / w.cfg.e_repro)
    assert np.allclose(body[i, b2.BI_NM0:b2.BI_NM0 + 5], [0.1, 0.2, 0.3, 0.4, 0.5], atol=1e-6)
    assert body[i, b2.BI_AGE] == pytest.approx(100 / w.cfg.max_age) and body[i, b2.BI_LOST] == 0.0
    dead = int(np.flatnonzero(~s.alive)[0])
    assert not body[dead].any()                                          # 죽은 칸은 0


def test_hurt_is_stashed_at_step_end_for_next_step():
    """독 아픔(hurt)은 body_sense가 같은 스텝 안에서 지우므로, 스텝 끝 갈고리가 적어 뒀다가 다음 스텝의 몸 신호로 쓴다."""
    w = World(b2_cfg())
    w.run(30)
    s = w.s
    i = int(np.flatnonzero(s.alive)[0])
    s.hurt[i] = 0.7
    b2.brain2_inherit(w.step_no, s, w.fp, w.ip)
    assert b2.body_signals(s, w.fp, w.ip)[i, b2.BI_HURT] == pytest.approx(0.7, abs=1e-6)


# ======================= 도구는 아직 못 읽는다 =======================
def test_tools_refuse_brain2(tmp_path):
    from kkumteul import knockout, measure, pack
    w = World(b2_cfg())
    w.run(10)
    path = ckpt.save(w, tmp_path / "ck")
    with pytest.raises(NotImplementedError, match="뇌 2.0"):
        measure.extract_genomes(w)
    with pytest.raises(NotImplementedError, match="뇌 2.0"):
        measure.arena_config(w.cfg, 1, 10)
    with pytest.raises(NotImplementedError, match="뇌 2.0"):
        with knockout.knockout(w.cfg, "vision"):
            pass
    with pytest.raises(NotImplementedError, match="뇌 2.0"):
        knockout.describe(path)
    with pytest.raises(NotImplementedError, match="뇌 2.0"):
        pack.export(path, tmp_path / "out.npz")
    # 꺼진 세계는 그대로 읽는다
    off = World(small("stage4", "conflict", "brain2_size"))
    off.run(5)
    assert len(measure.extract_genomes(off)["n_hidden"]) > 0


# ======================= 세계에서 =======================
def _survival(cfg_kw: dict) -> tuple:
    a = World(b2_cfg(**cfg_kw))
    a.run(5000)
    b = World(small("stage4", "conflict", "body"))
    b.run(5000)
    a.check_sane()
    sa, sb = a.summary(), b.summary()
    assert rel_residual(a) < 1e-9
    print(f"\n[5000스텝 {cfg_kw}] 끝 개체 수 brain2 {sa['pop']} 대 body {sb['pop']} · " + " · ".join(
        f"{kk} {sa[kk]:.4g}" for kk in sa if kk.startswith("b2_")))
    for key in ("b2_da_burst_mean", "b2_gate_mean", "b2_asleep_frac", "b2_nogo_mean", "b2_cost"):
        assert key in sa and np.isfinite(sa[key]), key
    assert 0.0 <= sa["b2_gate_mean"] <= 1.0 and 0.0 <= sa["b2_asleep_frac"] <= 1.0
    return sa["pop"], sb["pop"]


@pytest.mark.slow
def test_population_survives_5000():
    """작은 세계 5,000스텝: 끝 개체 수 ≥ 같은 씨앗 몸 세계의 50%(기본값)."""
    pop, ref = _survival({})
    assert pop >= 0.5 * ref, (pop, ref)


@pytest.mark.slow
def test_population_survives_5000_with_open_gates_and_slow_nogo():
    """기준선 없이(tau 0) NoGo 배움만 0.02로 낮춘 설정에서도 통과한다(문이 닫히는 속도가 개체 수를 정한다는 증거 — 기준선이 없던 때의 살아남는 설정)."""
    pop, ref = _survival({"brain2_da_base_tau": 0.0, "brain2_gate_alpha_n": 0.02})
    assert pop >= 0.5 * ref, (pop, ref)
