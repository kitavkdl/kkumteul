"""뇌 회로를 처음부터 작동하는 값으로 켜는 장치들의 시험(갈래 때 유전자 덮임 고침 · 유전자 써 넣기 · 두려움 방향 · 문 자격 흔적 여러 스텝 · 새끼 먹이기 처음 값).

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain_innate.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul.world import World  # noqa: E402

SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def _cut(path: Path, nb: int | None, ng: int | None, version: int = 15) -> None:
    """저장된 체크포인트의 뇌 줄을 앞 nb · ng칸만 남겨 옛 배치처럼 고친다(None이면 그 줄은 그대로)."""
    with np.load(path) as z:
        arrays = {kk: z[kk] for kk in z.files}
    if nb is not None:
        arrays["b2"] = arrays["b2"][:, :nb]
    if ng is not None:
        arrays["b2g"] = arrays["b2g"][:, :ng]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = version
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))


def _evolved_world(**kw) -> World:
    w = World(small("stage4", "conflict", "brain2_ctx", **{**SLEEPY, **kw}))
    w.run(60)
    a = w.s.alive
    rng = np.random.default_rng(5)
    w.s.b2g[a] += rng.normal(0, 0.01, size=w.s.b2g[a].shape).astype(np.float32)    # 개체마다 다른 "진화한" 유전자
    return w


def test_branch_keeps_genes_when_only_state_row_grew(tmp_path):
    """상태 줄만 늘고 유전자 줄 길이는 같은 버전 올림: 읽어도 산 개체의 b2g가 비트까지 그대로(옛 버그: 0번 칸부터 전부 기본값으로 덮임)."""
    w = _evolved_world()
    path = ckpt.save(w, tmp_path / "ck")
    nb = b2.block_table(w.cfg)["ctx_s"][0]
    _cut(path, nb, None)
    # 겉질 이동 유전자(ctx_mig)를 켠 설정으로 갈래를 따도 산 개체의 칸을 다시 뽑지 않는다
    w2, meta = ckpt.load(path, cfg=w.cfg.with_overrides(["brain2_ctx_mig=1.0"]))
    a = w.s.alive
    assert meta["b2_filled_from"] == (nb, w.s.b2g.shape[1])
    assert np.array_equal(w2.s.b2g[a], w.s.b2g[a])
    assert not w2.s.b2[:, nb:].any()


def test_branch_fills_only_new_gene_tail_when_gene_row_grew(tmp_path):
    """유전자 줄이 늘어난 경우: 옛 칸은 그대로, 뒤쪽 새 칸만 기본값."""
    w = _evolved_world()
    path = ckpt.save(w, tmp_path / "ck")
    ng = b2.block_table(w.cfg, genes=True)["ctx_gain"][0]
    nb = b2.block_table(w.cfg)["ctx_s"][0]
    _cut(path, nb, ng)
    w2, meta = ckpt.load(path)
    a = w.s.alive
    assert meta["b2_filled_from"] == (nb, ng)
    assert np.array_equal(w2.s.b2g[a, :ng], w.s.b2g[a, :ng])
    d = b2.gene_defaults(w2.cfg, False)
    assert (w2.s.b2g[a, ng:] == d[ng:]).all()


# =====================================================================================================================
# 산 개체의 유전자에 값을 써 넣는 길(--b2g-set)
# =====================================================================================================================
def test_set_b2g_writes_named_cells_only():
    w = _evolved_world()
    a = np.flatnonzero(w.s.alive)
    dead = np.flatnonzero(~w.s.alive)
    before = w.s.b2g.copy()
    edits = w.set_b2g(["am_out.strike.fear=2.0", "am_out.fwd.attract=0.3", "hp_out.strike.aver=2.0", "hp_out.fwd.fam=0.7", "soc_out.strike=0.4"])
    gt = b2.block_table(w.cfg, genes=True)
    N = b2.N_CH
    cells = {gt["am_out"][0] + 2 * b2.CH_STRIKE: 2.0, gt["am_out"][0] + 2 * b2.CH_FWD + 1: 0.3,
             gt["hp_out"][0] + 3 * b2.CH_STRIKE: 2.0, gt["hp_out"][0] + 3 * b2.CH_FWD + 2: 0.7,
             gt["soc_out"][0] + b2.CH_STRIKE: 0.4}
    assert len(edits) == 5 and all(e.startswith("b2g_set:") for e in edits)
    for col, v in cells.items():
        assert (w.s.b2g[a, col] == np.float32(v)).all(), col
    other = np.ones(w.s.b2g.shape[1], dtype=bool)
    other[list(cells)] = False
    assert np.array_equal(w.s.b2g[:, other], before[:, other])               # 다른 칸은 비트까지 그대로
    if len(dead):
        assert np.array_equal(w.s.b2g[dead], before[dead])                   # 죽은 칸은 안 건드린다
    assert gt["am_out"][1] == 2 * N and gt["hp_out"][1] == 3 * N and gt["soc_out"][1] == N
    for bad in ("am_out.strike.fear=9", "am_out.strike=1", "am_out.nope.fear=1", "nope.x=1", "soc_out.strike.fear=1", "am_out.strike.fear"):
        with pytest.raises(ValueError):
            w.set_b2g([bad])


def test_set_b2g_reaches_unborn_slots():
    """태아(egg_t = −1) · 알(egg_t > 0) 칸은 alive가 False지만 유전자를 지녔다 — 갈래 때 빼먹으면 태어나서 옛 값을 퍼뜨린다(12/04 끔 팔 맛보기에서 2 ~ 5%)."""
    w = _evolved_world()
    s = w.s
    a = np.flatnonzero(s.alive)
    free = np.flatnonzero(~s.alive & (s.egg_t == 0))
    assert len(a) >= 2 and len(free) >= 3
    fetus, egg, dead = int(free[0]), int(free[1]), int(free[2])
    for j in (fetus, egg, dead):
        s.b2g[j] = s.b2g[a[0]]                          # 유전자를 지닌 칸으로 만든다(죽은 칸은 견줄 대조)
    s.egg_t[fetus], s.egg_t[egg] = -1, 5
    before = s.b2g.copy()
    edits = w.set_b2g(["hp_out.strike.aver=1.5"])
    col = b2.block_table(w.cfg, genes=True)["hp_out"][0] + 3 * b2.CH_STRIKE
    assert s.b2g[fetus, col] == np.float32(1.5) and s.b2g[egg, col] == np.float32(1.5)
    assert (s.b2g[a, col] == np.float32(1.5)).all()
    assert np.array_equal(s.b2g[dead], before[dead])                       # 빈(죽은) 칸은 그대로
    assert "태아 · 알 2칸" in edits[0]
    s.egg_t[fetus], s.egg_t[egg] = 0, 0


def test_set_b2g_ctx_draw_and_feed_g():
    w = _evolved_world(brain2_ctx_mig=1.0, juv_enabled=True, feed_enabled=True)
    gt = b2.block_table(w.cfg, genes=True)
    c0, n = gt["ctx_wm_m"]
    a = np.flatnonzero(w.s.alive)
    w.s.b2g[a, c0:c0 + n] = 0.0
    edits = w.set_b2g(["ctx_wm_m=draw", "feed_g=0.3"])
    m = w.s.b2g[a, c0:c0 + n]
    assert m.any() and np.unique(m[0]).size > 1 and not np.array_equal(m[0], m[1])      # 개체마다 다르게 뽑혔다
    assert (w.s.feed_g[a] == np.float32(0.3)).all() and len(edits) == 2
    d = w.set_b2g(["ctx_gain=default"])                 # 새 개체의 처음 값(겉질 이득 · 넘어온 개체는 0이었다)
    g0, gn = gt["ctx_gain"]
    assert len(d) == 1 and (w.s.b2g[a, g0:g0 + gn] == b2.gene_defaults(w.cfg, True)[g0:g0 + gn]).all() and w.s.b2g[a, g0:g0 + gn].any()
    w0 = _evolved_world()           # ctx_mig = 0이면 뽑지 않는다
    with pytest.raises(ValueError):
        w0.set_b2g(["ctx_wm_m=draw"])


# =====================================================================================================================
# 두려움 방향(물러나기) · 문 자격 흔적 · 놀람 되살림 · 새끼 먹이기 처음 값
# =====================================================================================================================
from test_brain2_amyg import ctx_vec, mk, probe, set_ctx, sig, trial  # noqa: E402
from kkumteul import brain2_core as core  # noqa: E402


def _gates(lab, flee: float, att_c: float, att_s: float, fear: float = 1.0) -> np.ndarray:
    """같은 뇌 상태(부르기 전에 lab.step()으로 한 번 데운다)에서 위협 방위 · 두려움을 정해 놓고 기저핵 한 스텝(bg_step)만 돌린 문 값. 부른 뒤 상태는 되돌린다."""
    saved = lab.b.copy()
    lab.gene("am_flee")[:] = flee
    lab.block("persist")[0, b2.PS_FEAR] = fear
    lab.block("am_out")[0, b2.AO_ATT_C] = att_c
    lab.block("am_out")[0, b2.AO_ATT_S] = att_s
    core.bg_step(lab.b[0], lab.g[0], lab.L, lab.P, lab.h[0], int(lab.n_hidden[0]), 0, 5)
    out = lab.block("gate")[0].copy()
    lab.b[...] = saved
    return out


def test_fear_dir_closes_threat_side_and_opens_the_other():
    lab = mk(0, brain2_fear_dir=True)
    lab.step()
    off = _gates(lab, 0.0, 1.0, 0.0)
    ahead = _gates(lab, 1.0, 1.0, 0.0)           # 위협이 앞
    assert ahead[b2.CH_FWD] < off[b2.CH_FWD] and ahead[b2.CH_BACK] > off[b2.CH_BACK]
    assert ahead[b2.CH_LEFT] == off[b2.CH_LEFT] and ahead[b2.CH_RIGHT] == off[b2.CH_RIGHT]
    left = _gates(lab, 1.0, 0.0, 1.0)            # 위협이 왼쪽
    assert left[b2.CH_LEFT] < off[b2.CH_LEFT] and left[b2.CH_RIGHT] > off[b2.CH_RIGHT]
    assert left[b2.CH_FWD] == off[b2.CH_FWD] and left[b2.CH_BACK] == off[b2.CH_BACK]
    behind = _gates(lab, 1.0, -1.0, 0.0)         # 위협이 뒤: 앞으로 달아나게 열고 뒤를 닫는다
    assert behind[b2.CH_FWD] > off[b2.CH_FWD] and behind[b2.CH_BACK] < off[b2.CH_BACK]
    quiet = _gates(lab, 1.0, 1.0, 0.0, fear=0.0)  # 두렵지 않으면 방향 항도 없다
    assert np.array_equal(quiet, _gates(lab, 0.0, 1.0, 0.0, fear=0.0))


def test_fear_dir_off_has_no_gene_and_no_effect():
    lab = mk(0)                                   # 꺼짐: 유전자 처음 값 0 · 문 값은 유전자가 얼마든 같다
    lab.step()
    assert (lab.gene("am_flee") == 0.0).all()
    assert np.array_equal(_gates(lab, 0.0, 1.0, 0.0), _gates(lab, 1.0, 1.0, 0.0))
    on = mk(0, brain2_fear_dir=True, brain2_fear_flee=1.5)
    assert (on.gene("am_flee") == 1.5).all()


def test_gate_elig_trace_credits_earlier_input():
    """λ > 0: 한 스텝 전에 낸 입력(칸 A)도 지금의 도파민 터짐을 받는다. λ = 0(옛 꼴)은 지금 입력(칸 B)만."""
    def run(lam: float):
        lab = mk(0, brain2_gate_elig_lambda=lam)
        nx = int(lab.L[b2.L_NX])
        lab.block("gate")[0, :] = 1.0
        go = lab.block("go")
        go[0, :] = 1.0
        a_cells, b_cells = np.arange(0, 4), np.arange(10, 14)
        lab.block("x_prev")[0, :] = 0.0
        lab.block("x_prev")[0, a_cells] = 1.0
        core.gate_learn(lab.b[0], lab.g[0], lab.L, lab.P, 0.0)       # 도파민 0: 흔적만 쌓는다
        lab.block("x_prev")[0, :] = 0.0
        lab.block("x_prev")[0, b_cells] = 1.0
        core.gate_learn(lab.b[0], lab.g[0], lab.L, lab.P, 1.0)       # 터짐
        g = lab.block("go")[0].reshape(b2.N_CH, nx)
        return g[b2.CH_STRIKE, a_cells], g[b2.CH_STRIKE, b_cells]
    a0, b0 = run(0.0)
    a8, b8 = run(0.8)
    assert (a0 == 1.0).all() and (b0 > 1.0).all()                     # 옛 꼴: 지금 입력만
    assert (a8 > 1.0).all() and (b8 > 1.0).all()                      # 흔적: 앞 입력도
    assert (a8 < b8).all()                                            # 오래된 입력일수록 몫이 작다


def test_gate_elig_off_is_old_path():
    """λ = 0이면 gate_learn이 옛 꼴: 흔적 블록을 안 건드린다."""
    lab = mk(0)
    lab.block("gate")[0, :] = 1.0
    lab.block("x_prev")[0, 3:9] = 1.0
    core.gate_learn(lab.b[0], lab.g[0], lab.L, lab.P, 0.7)
    assert not lab.block("gate_e").any()
    assert lab.block("go")[0].max() > 1.0


def test_amyg_ph_now_lets_a_familiar_cue_be_learned_on_first_surprise():
    def li(ph: float, n_pre: int) -> float:
        rng = np.random.default_rng(1)
        d = sig(rng)
        lab = mk(0, brain2_amyg_ph_now=ph)
        set_ctx(lab, ctx_vec(0))
        for _ in range(n_pre):
            trial(lab, d)
        trial(lab, d, us=1.0)
        return probe(lab, d)
    l0_pre, l0_new = li(0.0, 20), li(0.0, 0)
    assert l0_pre < 0.6 * l0_new                           # 옛 꼴: 잠재 억제(미리 본 단서는 첫 침을 덜 배운다)
    assert li(0.5, 20) > 1.3 * l0_pre                      # 놀람 되살림: 첫 침이 더 크게 배워진다
    assert li(0.5, 0) == l0_new                            # 처음 보는 단서는 그대로(연합 가능성 1이 이미 최대)


def test_feed_g_init_only_when_feed_enabled():
    on = World(small("stage3", juv_enabled=True, feed_enabled=True, feed_g_init=0.3))
    assert (on.s.feed_g[on.s.alive] == np.float32(0.3)).all()
    off = World(small("stage3", juv_enabled=True, feed_enabled=True))
    assert (off.s.feed_g[off.s.alive] == 0.0).all()
    nofeed = World(small("stage3", feed_g_init=0.3))               # 장치가 꺼져 있으면 안 들어간다
    assert (nofeed.s.feed_g[nofeed.s.alive] == 0.0).all()
