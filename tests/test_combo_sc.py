"""조합 행동 남은 조각 셋: 겉질 → 상구(brain2_sc_w_cortex) · 시선 → 상구(brain2_sc_gaze) · 걷기 빠르기(body_walk_gain). 기본은 모두 꺼짐.

    python3 -m pytest -q tests/test_combo_sc.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_combo import BRAIN, ON, _b, _two  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2m  # noqa: E402
from kkumteul import brain2_sc as sc  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_THRUST, ACT_TURN, BOUT_GAZE, BOUT_WALK, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def _top(w, i=0):
    s = w.s
    return s.b2[i, s.b2_l[b2m.K_SC_TOP]:s.b2_l[b2m.K_SC_OUT]]


def _write(w, i=0):
    s = w.s
    sc.sc_top_write(s.b2[i], s.b2g[i], s.b2_l, s.b2_p, s.act[i])


def test_defaults_and_checks():
    c = Config()
    assert c.brain2_sc_w_cortex == 0.0 and c.brain2_sc_gaze == 0.0 and c.body_walk_gain == 0.0
    ok = ("stage4", "conflict", "brain2")
    for bad in (dict(BRAIN, brain2_sc_w_cortex=1.0),                      # aim_combo 없이
                dict(BRAIN, brain2_sc_gaze=-0.1), dict(BRAIN, brain2_sc=False, brain2_sc_gaze=1.0),
                dict(BRAIN, body_walk_gain=0.6), dict(BRAIN, body_walk_gain=-0.1),
                dict(body_enabled=False, body_walk_gain=0.2)):
        with pytest.raises(ValueError):
            small(*ok, **bad)


def test_gaze_points_at_one_side_and_does_not_pile_up():
    w = _two(brain2_sc_gaze=2.0)
    col = w.cfg.body_out0 + BOUT_GAZE
    S = w.cfg.vision_sectors
    w.s.act[0, col] = 1.0               # +1 = 왼쪽 끝 칸
    _write(w)
    _write(w)
    want = np.zeros(S)
    want[S - 1] = 2.0
    assert np.allclose(_top(w), want)
    w.s.act[0, col] = -5.0              # 잘라서 −1 = 오른쪽 끝 칸
    _write(w)
    assert np.allclose(_top(w), want[::-1])
    w.s.act[0, col] = 0.0               # 가운데: 두 칸 사이면 삼각 모양으로 나뉜다
    _write(w)
    assert _top(w).sum() == pytest.approx(2.0)
    assert np.allclose(_top(w), _top(w)[::-1])


def test_cortex_follows_working_memory():
    w = _two(brain2_sc_w_cortex=2.0)
    s = w.s
    c0 = b2m.block_table(w.cfg, genes=True)["combo"][0]
    s.b2g[0, c0 + b2m.CG_M + 4] = 1.0                      # 주기 · 작업 기억 칸 0 · 특징 4
    s.b2[0, _b(w) + b2m.CB_FEAT + 3 * b2m.N_CF + 4] = 0.5  # 3번 방위 칸의 특징 4
    _write(w)
    assert not _top(w).any()                                # 작업 기억이 비면 0
    s.b2[0, s.b2_l[b2m.K_WM]] = 1.0
    _write(w)
    gene = max(float(s.b2g[0, s.b2_l[b2m.G_SC_W] + b2m.SCW_CORTEX]), 0.0)
    assert _top(w)[3] == pytest.approx((gene + 2.0) * 0.25, rel=1e-5)     # 두 동작 평균 0.5 × 1.0 × 0.5
    assert not np.delete(_top(w), 3).any()
    s.b2[0, s.b2_l[b2m.K_WM]] = 100.0                       # ±1로 자른다
    _write(w)
    assert _top(w)[3] == pytest.approx(gene + 2.0, rel=1e-5)


def test_off_writes_nothing_and_switching_off_clears():
    w = _two()
    _top(w)[:] = 7.0
    _write(w)
    assert (_top(w) == 7.0).all()
    on = small("stage4", "conflict", "brain2", **{**ON, "brain2_sc_gaze": 1.0})
    w = World(on)
    w.run(3)
    a = np.flatnonzero(w.s.alive)
    assert any(_top(w, i).any() for i in a)
    w.set_config(small("stage4", "conflict", "brain2", **ON))
    assert not any(_top(w, i).any() for i in a)


def _mover(gain, walk, thrust=1.0):
    """개체 0만 한 스텝 움직여 (속력, 이동에 쓴 에너지)를 돌려준다."""
    w = _two(body_walk_gain=gain)
    s = w.s
    s.act[:] = 0.0
    s.act[0, ACT_THRUST] = thrust
    s.act[0, ACT_TURN] = 0.0
    s.act[0, w.cfg.body_out0 + BOUT_WALK] = walk
    s.vx[:] = 0.0
    s.vy[:] = 0.0
    before = float(s.ledger[k.L_MOVE])
    k.move(s, w.fp, w.ip)
    return float(np.hypot(s.vx[0], s.vy[0])), float(s.ledger[k.L_MOVE]) - before, w


def test_walk_speed_costs_the_square():
    sp0, c0, w = _mover(0.0, 1.0)
    assert k.walk_mult(w.s, 0) == 1.0
    sp_up, c_up, w = _mover(0.5, 1.0)
    assert k.walk_mult(w.s, 0) == pytest.approx(1.5)
    sp_dn, c_dn, _ = _mover(0.5, -1.0)
    assert sp_dn < sp0 < sp_up
    _, c_idle, _ = _mover(0.0, 1.0, thrust=0.0)        # 가만있는 몫(다른 개체 것 포함)
    assert (c_up - c_idle) == pytest.approx((c0 - c_idle) * 2.25, rel=1e-4)
    assert (c_dn - c_idle) == pytest.approx((c0 - c_idle) * 0.25, rel=1e-4)


@pytest.mark.parametrize("gain", [0.0, 0.5])
def test_walk_path_refund_keeps_ledger(gain):
    """niche(닦인 길 환급) + 몸. 환급에도 m²를 곱해야 장부가 닫힌다."""
    w = World(small("stage4", "conflict", "brain2", **{**BRAIN, "body_walk_gain": gain}))
    assert w.cfg.niche_enabled
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9


def test_walk_path_refund_never_exceeds_thrust_cost():
    """다 닦인 길 위에서도 환급이 낸 추력 값을 넘지 않는다(m이 작을 때 에너지가 생기지 않는다)."""
    for walk in (-1.0, 1.0):
        _, cost, w = _mover(0.5, walk)
        _, idle, _ = _mover(0.5, walk, thrust=0.0)
        s = w.s
        s.trail[:] = 1e6
        before = float(s.ledger[k.L_MOVE])
        st.after_move(s, w.fs, w.isp)
        back = before - float(s.ledger[k.L_MOVE])
        assert 0.0 < back <= (cost - idle) * (1.0 + 1e-6)
        assert back == pytest.approx((cost - idle) * w.cfg.path_bonus, rel=1e-4)


def test_all_three_on_runs_and_keeps_ledger():
    w = World(small("stage4", "ext", "conflict", "brain2", brain2_hipp=True,
                    **{**ON, "brain2_sc_w_cortex": 1.0, "brain2_sc_gaze": 0.5, "body_walk_gain": 0.3}))
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    a = np.flatnonzero(w.s.alive)
    assert any(_top(w, i).any() for i in a)
    assert all(np.isfinite(_top(w, i)).all() for i in a)


def test_switching_gaze_walk_on_redraws_only_those_rows_once(tmp_path):
    base = ("stage4", "conflict", "brain2")
    off = small(*base, **ON)
    on = small(*base, **{**ON, "brain2_sc_gaze": 0.25, "body_walk_gain": 0.2})
    w = World(off)
    s = w.s
    cols = [on.body_out0 + BOUT_GAZE, on.body_out0 + BOUT_WALK]
    a = np.flatnonzero(s.alive)
    egg = int(np.flatnonzero(~s.alive)[0])
    slots = np.append(a, egg)
    for o in cols:
        s.bout[slots, o] = 9.0
        s.Wout[slots, o] = 5.0
    h0 = w.state_hash()
    w.set_config(off)                                # 끈 설정: 아무것도 안 바뀐다
    assert w.state_hash() == h0
    s.egg_t[egg], s.ids[egg] = 3, 10 ** 6            # 알 · 태아 칸의 줄도 새로 뽑힌다
    W0, b0 = s.Wout.copy(), s.bout.copy()
    w.set_config(on)
    other = [o for o in range(on.n_out) if o not in cols]
    assert np.array_equal(s.Wout[:, other], W0[:, other]) and np.array_equal(s.bout[:, other], b0[:, other])
    for o in cols:
        assert (s.bout[slots, o] == 0.0).all()
        assert abs(float(s.Wout[slots, o].std()) / on.init_w_out - 1.0) < 0.1
    assert not np.array_equal(s.Wout[a[0], cols[0]], s.Wout[a[1], cols[0]])
    assert not np.array_equal(s.Wout[a[0], cols[0]], s.Wout[a[0], cols[1]])
    s.egg_t[egg] = 0
    for o in cols:                                   # 켠 뒤에 달라진 값(돌연변이 · 선택)은 다시 안 뽑는다
        s.Wout[a, o] = 2.0
    w.set_config(on)
    assert (s.Wout[a][:, cols] == 2.0).all()
    path = ckpt.save(w, tmp_path / "ck")
    for cfg in (None, on):                           # 이어 돌리기 · 같은 설정으로 갈라 읽기
        w2, _ = ckpt.load(path, cfg)
        assert (w2.s.Wout[a][:, cols] == 2.0).all()
