"""조합 행동 ① 누구 × ② 동작(aim_combo) 시험 — 기본은 꺼짐(옛 해시는 test_aim · test_attack_team이 지킨다).

    python3 -m pytest -q tests/test_combo.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_aim import _gave_to, _struck  # noqa: E402
from test_norm import hand_world, put, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2m  # noqa: E402
from kkumteul import brain2_core as core  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_GIVE, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

BRAIN = dict(brain2_amyg=True, brain2_sc=True, body_enabled=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
ON = dict(BRAIN, aim_mode="on", aim_combo=True, social_enabled=True)


def _two(**kw):
    """0이 +x를 본다. 1은 정면 가까이, 2는 비스듬히 조금 멀리(둘 다 앞)."""
    w = hand_world("brain2", **{**ON, **kw})
    s = w.s
    put(w, 0, 100.0, 100.0)
    put(w, 1, 101.0, 100.0)
    put(w, 2, 101.0, 101.5)
    s.heading[:] = 0.0
    s.energy[:] = 0.8 * w.cfg.e_max
    s.see_slot[:] = -1
    s.b2[:] = 0.0
    c0, n = b2m.block_table(w.cfg, genes=True)["combo"]
    s.b2g[:, c0:c0 + n] = 0.0
    regrid(w)
    return w


def _g(w):
    return b2m.block_table(w.cfg, genes=True)["combo"][0]


def _b(w):
    return b2m.block_table(w.cfg)["combo"][0]


def test_config_defaults_and_checks():
    assert Config().aim_combo is False
    with pytest.raises(ValueError):
        small("stage4", "conflict", "brain2", **{**ON, "aim_mode": "measure"})
    with pytest.raises(ValueError):
        small("stage4", "conflict", "brain2", **{**ON, "brain2_sc": False})


def test_give_and_attack_can_pick_different_targets():
    w = _two()
    w.s.b2g[0, _g(w) + 0] = 1.0         # 주기: 가까운 이
    w.s.b2g[0, _g(w) + 8] = -1.0        # 치기: 먼 이
    assert _gave_to(w) == [1]
    assert _struck(w) == [2]
    t = w.s.aim_tot
    assert t[k.CT0 + k.CT_N] == 2 and t[k.CT0 + k.CT_ACT] == 2 and t[k.CT0 + k.CT_RULE] == 1


def test_seen_features_choose_and_unseen_have_none():
    w = _two()
    w.s.b2g[0, _g(w) + 4] = 1.0                       # 주기: 두려운 이
    w.s.see_slot[0, 3] = 2
    w.s.b2[0, _b(w) + b2m.CB_FEAT + 3 * 8 + 4] = 0.7   # 3번 칸에 맺힌 2가 두렵다
    assert _gave_to(w) == [2]
    w.s.see_slot[0, 3] = -1
    assert _gave_to(w) == [1]                          # 시야에 없으면 점수가 같다 → 옛 규칙(머리 방향)


def test_working_memory_changes_the_weight():
    w = _two()
    w.s.b2g[0, _g(w) + 0] = 0.5
    w.s.b2g[0, _g(w) + b2m.CG_M + 0] = -2.0           # 주기 · 작업 기억 칸 0 · 가까움
    assert _gave_to(w) == [1]
    w.s.b2[0, w.s.b2_l[b2m.K_WM]] = 1.0
    assert _gave_to(w) == [2]


def test_trace_and_learning():
    w = _two()
    w.s.b2g[0, _g(w) + 0] = 1.0
    e = _b(w) + b2m.CB_E
    assert _gave_to(w) == [1]
    assert w.s.b2[0, e] > 0.0 and not w.s.b2[0, e + 8:e + 16].any()     # 주기 흔적만
    core._combo_learn(w.s.b2[0], w.s.b2_l, w.s.b2_p, 1.0)
    assert w.s.b2[0, _b(w) + b2m.CB_DW] > 0.0                            # 좋았으면 고른 쪽 특징의 무게가 오른다


def test_single_candidate_leaves_no_trace():
    w = _two()
    put(w, 2, 200.0, 200.0)
    regrid(w)
    assert _gave_to(w) == [1]
    assert not w.s.b2[0, _b(w) + b2m.CB_E:_b(w) + b2m.CB_E + 16].any()


def test_switching_on_draws_innate_weights():
    off = small("stage4", "conflict", "brain2", **{**ON, "aim_combo": False})
    w = World(off)
    c0, n = b2m.block_table(w.cfg, genes=True)["combo"]
    assert not w.s.b2g[:, c0:c0 + n].any()
    w.set_config(small("stage4", "conflict", "brain2", **ON))
    a = np.flatnonzero(w.s.alive)
    assert (np.abs(w.s.b2g[a, c0:c0 + n]).sum(axis=1) > 0).all()
    assert len(np.unique(w.s.b2g[a, c0])) > 1


def test_combo_run_keeps_ledger_and_counts():
    w = World(small("stage4", "ext", "conflict", "brain2", brain2_hipp=True, **ON))
    w.s.bout[:, ACT_ATTACK] = 1.0
    w.s.bout[:, ACT_GIVE] = 1.0
    w.run(600)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    sm = w.summary()
    assert sm["combo_multi"] > 0
    feat = w.s.b2[w.s.alive, _b(w) + b2m.CB_FEAT:]
    assert np.isfinite(feat).all() and feat.any()
