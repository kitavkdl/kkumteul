"""뇌 2.0 "가" 단계 조각 1(틀) 시험 — 설정 · 배치표 · 상태 필드 · 시험 틀(Lab). 설계 docs/superpowers/specs/2026-11-30-brain-design.md.

    python3 -m pytest -q tests/test_brain2_frame.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import PINNED_HASH_300, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def b2_cfg(**kw) -> Config:
    """뇌 2.0을 켠 작은 설정(4단계 + 다툼 + 몸 + 뇌 블록 크기)."""
    return small("stage4", "conflict", "brain2", **kw)


# 시험 안에서만 쓰는 가짜 블록(진짜 블록은 뒤 조각이 덧붙인다 — 틀의 식 · 길이 · 기본값 차림을 미리 시험한다)
FAKE_STATE = [("a", "NX"), ("c", "NC*NX"), ("d", "NX + NK"), ("e", "NS*(NK+7)"), ("f", "7")]
FAKE_GENES = [("thal", "NS*2", "brain2_thal_kappa", "brain2_thal_kappa_mig", 0.05, 0.0, 1.0),
              ("theta", "NC", "brain2_gate_theta", "brain2_gate_theta_mig", 0.1, -2.0, 2.0),
              ("pair", "3", 0.5, 0.25, 0.0, 0.0, 1.0),
              ("fn", "2", lambda c: [0.1, 0.2], lambda c: 0.3, 0.02, 0.0, 1.0)]


# ======================= 배치표 =======================
def test_layout_blocks_do_not_overlap(monkeypatch):
    cfg = b2_cfg()
    L, nb, ng = b2.brain_layout(cfg)
    assert L.dtype == np.int64 and L[b2.L_VERSION] == b2.B2_VERSION == 21
    assert nb >= 1 and ng >= 1 and L[b2.L_NB] == nb and L[b2.L_NG] == ng      # 빈 목록에서도 배열이 0칸이 되지 않는다
    dims = b2.brain_dims(cfg)
    assert dims["H"] == cfg.h_max and dims["NC"] == 16 and dims["NWM"] == 4 and dims["NM"] == 7 and dims["NK"] == 4
    assert dims["NX"] == 2 * cfg.h_max + 2 * 4 + 2 + 72 and dims["NCLK"] == 72 and dims["NS"] == len(b2.sense_groups(cfg))
    for i, key in enumerate(b2.L_DIMS):
        assert L[b2.L_H + i] == dims[key], key
    # 진짜 블록(지금은 비어 있을 수 있다): 시작 칸이 이어 붙고 마지막 끝이 NB
    for genes, n_all in ((False, nb), (True, ng)):
        tab = b2.block_table(cfg, genes=genes)
        end = 0
        for name, (start, n) in tab.items():
            assert start == end and n >= 0, name
            end = start + n
        assert max(end, 1) == n_all
    # 가짜 블록: 식 읽기와 이어 붙이기
    monkeypatch.setattr(b2, "STATE_BLOCKS", list(FAKE_STATE))
    monkeypatch.setattr(b2, "GENE_BLOCKS", list(FAKE_GENES))
    L, nb, ng = b2.brain_layout(cfg)
    nx, nc, nk, ns = dims["NX"], dims["NC"], dims["NK"], dims["NS"]
    want = [nx, nc * nx, nx + nk, ns * (nk + 7), 7]
    starts = np.concatenate([[0], np.cumsum(want)])[:-1]
    assert (L[b2.L_K0:b2.L_K0 + 5] == starts).all() and nb == sum(want) and L[b2.L_NB] == nb
    tab = b2.block_table(cfg)
    assert [tab[n][1] for n, _ in FAKE_STATE] == want and tab["f"][0] + 7 == nb
    gw = [ns * 2, nc, 3, 2]
    assert (L[b2.L_G0:b2.L_G0 + 4] == np.concatenate([[0], np.cumsum(gw)])[:-1]).all() and ng == sum(gw)
    with pytest.raises(KeyError):
        b2._eval_len("NOPE*2", dims)
    with pytest.raises(ValueError):
        b2._eval_len("NC-1", dims)


def test_layout_head_and_switches():
    on = b2.brain_layout(b2_cfg())[0]
    assert (on[b2.L_SW0:b2.L_SW0 + 9] == 1).all() and len(b2.SWITCHES) == 24 and b2.L_SW_AMYG == b2.L_SW0 + 9 and b2.L_SW_HIPP == b2.L_SW0 + 10 and b2.L_SW_SC == b2.L_SW0 + 11 and b2.L_SW_REPLAY == b2.L_SW0 + 12 and b2.L_SW_REPLAY_REM == b2.L_SW0 + 13 and b2.L_SW_CB == b2.L_SW0 + 14 and b2.L_SW_SOC == b2.L_SW0 + 15 and b2.L_SW_PLACE == b2.L_SW0 + 16 and b2.L_SW_SR == b2.L_SW0 + 17
    assert b2.L_SW_STEM == b2.L_SW0 and b2.L_SW_SLEEP == b2.L_SW0 + 8
    part = b2.brain_layout(b2_cfg(brain2_gate=False, brain2_stn=False))[0]
    assert part[b2.L_SW_GATE] == 0 and part[b2.L_SW_STN] == 0 and part[b2.L_SW_STEM] == 1
    off = b2.brain_layout(small("stage4", "brain2_size"))[0]            # 꺼진 세계: 스위치가 모두 0
    assert (off[b2.L_SW0:b2.L_SW0 + 9] == 0).all()
    assert b2.L_K0 + b2.MAX_BLOCKS == b2.L_G0 and b2.N_L == b2.L_G0 + b2.MAX_BLOCKS


def test_block_registration_appends_in_order(monkeypatch):
    monkeypatch.setattr(b2, "STATE_BLOCKS", [])
    monkeypatch.setattr(b2, "GENE_BLOCKS", [])
    i = b2._state_block("x", "3")
    j = b2._state_block("y", "NX")
    assert (i, j) == (b2.L_K0, b2.L_K0 + 1) and [n for n, _ in b2.STATE_BLOCKS] == ["x", "y"]
    with pytest.raises(AssertionError):
        b2._state_block("x", "1")                                     # 이름이 겹치면 안 된다
    gi = b2._gene_block("w", "2", 0.1, 0.2, 0.0, 0.0, 1.0)
    assert gi == b2.L_G0 and b2.GENE_BLOCKS[0][0] == "w"


# ======================= 상태 필드 · 꺼진 세계 =======================
def test_off_world_has_tiny_fields():
    for presets in (("stage4", "conflict", "body_size"), ("stage4", "brain2_size")):
        w = World(small(*presets))
        s = w.s
        assert s.b2.shape == (w.cfg.max_agents, 1) and s.b2g.shape == (w.cfg.max_agents, 1), presets
        assert not s.b2.any() and not s.b2g.any()
        assert s.b2_p[b2.BQ_ON] == 0.0 and s.b2_l[b2.L_VERSION] == b2.B2_VERSION and not s.b2_tot.any()
    info = {f[0]: f for f in k.AGENT_FIELDS}
    for name, ex in (("b2", ("B2",)), ("b2g", ("B2G",))):
        assert info[name][1] is np.float32 and info[name][2] == ex and info[name][3] is True, name
        assert name in k.SAVED_FIELDS and k.HASH_DEFAULTS[name] == 0
    assert [f[0] for f in k.AGENT_FIELDS][-2:] == ["b2", "b2g"]          # 새 저장 필드는 맨 뒤
    for name in ("b2_p", "b2_l", "b2_tot"):
        assert name in k.OTHER_SCRATCH and name not in k.SAVED_FIELDS
    assert b2.N_BT2 == 3 and (b2.BT2_REST, b2.BT2_ACT, b2.BT2_PLAST) == (0, 1, 2)


def test_on_world_has_full_fields_and_checkpoint_roundtrip(tmp_path):
    cfg = b2_cfg()
    w = World(cfg)
    L, nb, ng = b2.brain_layout(cfg)
    s = w.s
    assert s.b2.shape == (cfg.max_agents, nb) and s.b2g.shape == (cfg.max_agents, ng) and s.b2.dtype == np.float32
    assert s.b2_p[b2.BQ_ON] == 1.0 and (s.b2_l == L).all() and len(s.b2_p) == len(b2._BQ)
    w.run(40)
    path = ckpt.save(w, tmp_path / "ck")
    w2, _ = ckpt.load(path)
    assert w2.s.b2.shape == s.b2.shape and w2.state_hash() == w.state_hash()
    w.run(30)
    w2.run(30)
    assert w.state_hash() == w2.state_hash()


def test_param_slots_are_untouched():
    """P_*·Q_*·F_*·I_*는 칸을 더하지 않는다. 뇌 2.0의 설정은 b2_p에 따로 있다."""
    c = b2_cfg()
    fp0, ip0 = k.pack_params(c)
    fs0, isp0 = st.pack_stage_params(c)
    assert k.N_FP == len(fp0) == 94 and k.N_IP == len(ip0) == 39 and st.N_FS == 65 == len(fs0) and st.N_IS == 34 == len(isp0)
    off = small("stage4", "body_size")
    assert k.N_FP == len(k.pack_params(off)[0]) and k.N_IP == len(k.pack_params(off)[1])


def test_off_world_hash_unchanged():
    """꺼진 세계의 상태 해시는 뇌 2.0이 생기기 전과 같다(고정 300스텝 해시)."""
    for presets, want in PINNED_HASH_300.items():
        w = World(small(*presets))
        w.run(300)
        assert w.state_hash() == want, presets
    # 꺼져 있으면 뇌 2.0 설정은 아무 뜻이 없다
    w = World(small("stage4", brain2_stem=False, brain2_gate_theta=0.9, brain2_cost_rest=0.5, brain2_k_h=0.3))
    w.run(300)
    assert w.state_hash() == PINNED_HASH_300[("stage4",)]


# ======================= 설정 =======================
def test_brain2_config_defaults_and_presets():
    c = Config()
    assert c.brain2_enabled is False and c.brain2_k_h == 0.4
    for name in b2.SWITCHES:
        assert getattr(c, "brain2_" + name) is (name not in ("amyg", "hipp", "sc", "replay", "replay_rem", "cb", "soc", "place", "sr", "ctx_w3", "ctx_inh", "ctx_nm", "ctx_wmg", "ctx_prune", "lang")), name         # 부위 아홉은 켜짐 · 조각 8 · 10 · 9 · 11 · 12가 · 13의 스위치(편도체 · 해마 · 상구 · 되돌려 틀기 둘 · 소뇌 · 사회 예측)만 기본 꺼짐
    assert cfgmod.N_BRAIN_IN == 40
    bs, bo = cfgmod.preset("body_size"), cfgmod.preset("brain2_size")
    assert bo == {**bs, "n_spare_in": bs["n_spare_in"] + 40}
    assert cfgmod.preset("brain2") == {**bo, "body_enabled": True, "brain2_enabled": True}
    c = small("stage4", "brain2_size")
    assert c.n_in == c.brain_in0 + 40 and c.brain_in0 == c.body_in0 + cfgmod.N_BODY_IN and c.n_out == c.body_out0 + 12
    assert c.brain2_enabled is False
    on = b2_cfg()
    assert on.brain2_enabled and on.body_enabled and on.mind_enabled
    with pytest.raises(ValueError) as e:
        cfgmod.preset("모르는 이름")
    assert "brain2" in str(e.value)
    # 기본값 표의 몇 값
    assert (c.brain2_thal_bias, c.brain2_thal_bias_mig, c.brain2_gate_theta, c.brain2_gate_theta_mig) == (2.2, 6.0, -0.55, -0.55)
    assert (c.brain2_critic_gamma, c.brain2_critic_gamma_max, c.brain2_sleep_tau_w, c.brain2_clk_bases) == (0.9, 0.98, 200.0, 6)
    assert c.brain2_cost_rest == c.brain2_cost_act == c.brain2_cost_plast == 0.0


def test_enable_requires_mind_and_body():
    with pytest.raises(ValueError, match="body_enabled"):
        small("stage4", "brain2_size", brain2_enabled=True)             # 몸이 안 켜짐
    with pytest.raises(ValueError, match="mind_enabled"):
        small("stage2", "brain2", mind_enabled=False)                   # 마음이 안 켜짐
    with pytest.raises(ValueError, match="brain2_size"):
        small("stage4", "body", brain2_enabled=True)                    # 입력 자리가 모자람
    with pytest.raises(ValueError, match="0.98"):
        small("stage4", "brain2", brain2_critic_gamma_max=0.99)
    with pytest.raises(ValueError, match="brain2_sleep_off"):
        small("stage4", "brain2", brain2_sleep_off=0.9)


def test_params_pack():
    c = b2_cfg(brain2_gate_explore=0.07)
    p = b2.pack_brain_params(c)
    assert p.dtype == np.float64 and len(p) == len(b2._BQ) and p[b2.BQ_ON] == 1.0
    assert p[b2.BQ_SEED] == c.seed and p[b2.BQ_IN0] == c.brain_in0 and p[b2.BQ_EXPLORE] == 0.07
    assert p[b2.BQ_DRIVE_N] == 4.0 and p[b2.BQ_DRIVE_M] == 3.0 and p[b2.BQ_GAMMA_MAX] == 0.98
    assert b2.pack_brain_params(small("stage4", "brain2_size"))[b2.BQ_ON] == 0.0
    assert len(set(range(len(b2._BQ)))) == len(b2._BQ) and b2.BQ_ON == 0


def test_gene_defaults_fresh_vs_migrated(monkeypatch):
    cfg = b2_cfg()
    # 진짜 목록(비어 있어도 된다): 한 칸짜리 0이고, 블록이 있으면 모두 범위 안
    for fresh in (True, False):
        d = b2.gene_defaults(cfg, fresh)
        assert d.dtype == np.float32 and d.shape == (b2.brain_layout(cfg)[2],)
        sig, lo, hi = b2.gene_bounds(cfg)
        assert sig.shape == lo.shape == hi.shape == d.shape
        assert ((d >= lo) & (d <= hi)).all()
    # 가짜 블록: 새 개체와 넘어온 개체의 기본값이 갈리고, 모두 범위 안
    monkeypatch.setattr(b2, "GENE_BLOCKS", list(FAKE_GENES))
    ns = len(b2.sense_groups(cfg))
    fresh, mig = b2.gene_defaults(cfg, True), b2.gene_defaults(cfg, False)
    assert fresh.shape == mig.shape == (ns * 2 + 16 + 3 + 2,) and not np.array_equal(fresh, mig)
    sig, lo, hi = b2.gene_bounds(cfg)
    assert ((fresh >= lo) & (fresh <= hi)).all() and ((mig >= lo) & (mig <= hi)).all()
    assert (fresh[:ns * 2] == 0.7).all() and (mig[:ns * 2] == 0.0).all()                     # 설정 이름으로 읽음
    assert (fresh[ns * 2:ns * 2 + 16] == np.float32(-0.55)).all() and (mig[ns * 2:ns * 2 + 16] == np.float32(-0.55)).all()
    assert (fresh[-5:-2] == 0.5).all() and (mig[-5:-2] == 0.25).all()                         # 숫자
    assert np.allclose(fresh[-2:], [0.1, 0.2]) and np.allclose(mig[-2:], 0.3)                 # 함수
    assert sig[0] == np.float32(0.05) and sig[-1] == np.float32(0.02) and lo[ns * 2] == -2.0


# ======================= 통로 · 감각 묶음 · 몸 신호 =======================
def test_channels_loops_and_out_map():
    assert b2.N_CH == 16 == len(b2.LOOP_OF) and b2.N_LOOPS == 6
    names = ("FWD", "BACK", "LEFT", "RIGHT", "STRIKE", "GRIP", "GIVE", "DEPOSIT", "JAW", "VOICE0", "VOICE1", "REPRO",
             "WM0", "WM1", "WM2", "WM3")
    assert [getattr(b2, "CH_" + n) for n in names] == list(range(16))
    lo = b2.LOOP_OF
    assert lo[b2.CH_FWD] == lo[b2.CH_BACK] != lo[b2.CH_LEFT] == lo[b2.CH_RIGHT]
    assert len({lo[b2.CH_STRIKE], lo[b2.CH_GRIP], lo[b2.CH_GIVE], lo[b2.CH_DEPOSIT]}) == 1
    assert len({lo[b2.CH_JAW], lo[b2.CH_VOICE0], lo[b2.CH_VOICE1]}) == 1
    assert len({lo[b2.CH_WM0], lo[b2.CH_WM1], lo[b2.CH_WM2], lo[b2.CH_WM3]}) == 1
    assert sorted(set(lo.tolist())) == list(range(6)) and lo[b2.CH_REPRO] == 4
    cfg = b2_cfg()
    m = b2.out_map_of(cfg)
    assert m.shape == (16, 2) and m.dtype == np.int64
    assert tuple(m[b2.CH_FWD]) == (cfgmod.ACT_THRUST, 1) and tuple(m[b2.CH_BACK]) == (cfgmod.ACT_THRUST, -1)
    assert tuple(m[b2.CH_LEFT]) == (cfgmod.ACT_TURN, 1) and tuple(m[b2.CH_RIGHT]) == (cfgmod.ACT_TURN, -1)
    assert tuple(m[b2.CH_JAW]) == (cfg.body_out0 + cfgmod.BOUT_JAW, 1) and tuple(m[b2.CH_REPRO]) == (cfgmod.ACT_REPRO, 1)
    assert (m[b2.CH_WM0:, 1] == 0).all()                                # 앞이마 통로는 출력이 없다
    assert (m[:b2.CH_WM0, 0] < cfg.n_out).all()


def test_body_signal_slots():
    assert (b2.BI_ENERGY, b2.BI_FATIGUE, b2.BI_TEMP, b2.BI_HURT, b2.BI_PAIN, b2.BI_ATE, b2.BI_TOUCH, b2.BI_LOST) == tuple(range(8))
    assert b2.BI_NM0 == 8 and b2.BI_AGE == b2.BI_NM0 + 5 and (b2.BI_RFX_C, b2.BI_RFX_S, b2.BI_CARE) == (b2.BI_AGE + 1, b2.BI_AGE + 2, b2.BI_AGE + 3) and b2.BI_ORX == b2.BI_AGE + 4 and b2.BI_DISLIKE == b2.BI_ORX + 1 and b2.N_BI == b2.BI_DISLIKE + 1


def test_sense_groups_are_disjoint_and_skip_old_blocks():
    cfg = b2_cfg()
    g = b2.sense_groups(cfg)
    assert g.dtype == np.int64 and g.shape == (len(g), 3) and len(g) >= 8
    assert set(g[:, 2].tolist()) <= {0, 1, 2} and 1 in g[:, 2] and 2 in g[:, 2]
    cells = []
    for start, n, kind in g:
        assert n >= 1
        cells.extend(range(start, start + n))
    assert len(cells) == len(set(cells)) and min(cells) >= 0 and max(cells) < cfg.brain_in0      # 겹치지 않고 뇌 블록 앞에서 끝남
    base = 2 * cfg.vision_sectors
    for banned in list(range(base, base + 4)) + [base + 7]:           # 에너지 · 나이 · 속도 둘 · 상수 칸은 시상을 안 거친다
        assert banned not in cells
    assert not set(range(cfg.norm_in0, cfg.body_in0)) & set(cells)    # 규범 블록
    assert not set(range(cfg.brain_in0, cfg.n_in)) & set(cells)       # 뇌 블록


# ======================= 시험 틀 =======================
def test_lab_runs_with_all_parts_off():
    off = {"brain2_" + name: False for name in b2.SWITCHES}
    lab = Lab(n=3, seed=1, **off)
    assert (lab.L[b2.L_SW0:b2.L_SW0 + 9] == 0).all()
    gen = np.random.default_rng(0)
    b0 = lab.b.copy()
    for _ in range(50):
        act = lab.step(gen.random((3, lab.cfg.n_in)).astype(np.float32), None)
        assert np.array_equal(act, lab.u)                              # 문을 안 지난 명령 == 겉질의 제안 그대로
    assert np.abs(lab.u).sum() > 0 and np.array_equal(lab.b, b0) and lab.cost_total == 0.0 and lab.step_no == 50
    assert lab.act.shape == (3, lab.cfg.n_out) and lab.body.shape == (3, b2.N_BI) and lab.g.shape == (3, b2.brain_layout(lab.cfg)[2])
    # u_fixed: 겉질의 제안을 덮는다
    lab.u_fixed = np.full((3, lab.cfg.n_out), 0.25, dtype=np.float32)
    assert (lab.step() == 0.25).all()


def test_lab_defaults_and_lesion():
    lab = Lab()
    assert lab.n == 1 and lab.cfg.brain2_enabled and (lab.L[b2.L_SW0:b2.L_SW0 + 9] == 1).all()
    assert lab.obs.shape == (1, lab.cfg.n_in) and lab.h.shape == (1, lab.cfg.h_max) and lab.body[0, b2.BI_ENERGY] == 1.0
    lab.step()
    for i, part in enumerate(b2.SWITCHES[:9]):
        lab.lesion(part)
        assert lab.L[b2.L_SW0 + i] == 0 and lab.L[b2.L_SW0:b2.L_SW0 + 9].sum() == 8 - i
    with pytest.raises(ValueError):
        lab.lesion("cortex")
    # 같은 씨앗은 같은 대역 겉질, 씨앗이 다르면 다름
    a, b, c = Lab(n=2, seed=3), Lab(n=2, seed=3), Lab(n=2, seed=4)
    x = np.random.default_rng(5).random((2, a.cfg.n_in)).astype(np.float32)
    assert np.array_equal(a.step(x), b.step(x)) and not np.array_equal(a.step(x), c.step(x))


def test_lab_small_hidden_and_block_views(monkeypatch):
    lab = Lab(n=2, n_hidden=16)
    assert (lab.n_hidden == 16).all()
    lab.step(np.ones((2, lab.cfg.n_in), dtype=np.float32))
    assert not lab.h[:, 16:].any() and lab.h[:, :16].any()              # 안 쓰는 은닉 칸은 0
    assert lab.cfg.h_max > 16
    monkeypatch.setattr(b2, "STATE_BLOCKS", [("a", "3"), ("c", "NK")])
    monkeypatch.setattr(b2, "GENE_BLOCKS", [("w", "2", 0.5, 0.25, 0.0, 0.0, 1.0)])
    lab = Lab(n=2, fresh=False)
    assert lab.b.shape == (2, 3 + 4) and lab.g.shape == (2, 2) and (lab.g == 0.25).all()
    lab.block("c")[:] = 1.0                                             # 보기(view)라 쓰면 b에 반영된다
    assert lab.b[:, 3:].sum() == 8 and lab.b[:, :3].sum() == 0
    lab.gene("w")[0] = 0.75
    assert lab.g[0].tolist() == [0.75, 0.75] and lab.g[1].tolist() == [0.25, 0.25]
    with pytest.raises(KeyError):
        lab.block("없는 블록")


def test_rng_uses_appended():
    assert rngmod.S_B2_GENE == 42 and rngmod.S_B2_EXPLORE == 43 and rngmod.S_B2_CLOCK == 44
    assert rngmod.S_BODY_GENE == 41 and rngmod.S_ENERGY_NOISE == 40 and rngmod.S_NORM_BLIND == 39
