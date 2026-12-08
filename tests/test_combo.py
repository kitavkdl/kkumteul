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
from kkumteul import brain2_sc as sc  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_CARRY, ACT_GIVE, ACT_THRUST, BOUT_SPARE, Config  # noqa: E402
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


# ---------------- 배치 20: ④ 방금 그 상대 · ③ 손 고르기 · 건네기 · 붙잡기 ----------------
def _two2(**kw):
    w = _two(**kw)
    c0, n = b2m.block_table(w.cfg, genes=True)["combo2"]
    w.s.b2g[:, c0:c0 + n] = 0.0
    return w


def _g2(w):
    return b2m.block_table(w.cfg, genes=True)["combo2"][0]


def _b2(w):
    return b2m.block_table(w.cfg)["combo2"][0]


def _item(w, who, kind, slot=0, hand=1):
    s = w.s
    s.f_alive[slot] = True
    s.f_kind[slot] = kind
    s.f_energy[slot] = 5.0
    s.f_holder[slot] = who
    (s.a_held if hand == 1 else s.a_held2)[who] = slot


def test_batch20_defaults_offsets_and_checks():
    c = Config()
    assert c.aim_last is False and c.aim_hand is False and c.aim_grab is False
    for q in ("aim_last", "aim_hand", "aim_grab"):
        with pytest.raises(ValueError):
            small("stage4", "conflict", "brain2", **{**ON, "aim_combo": False, q: True})
    assert (k.K2_DW, k.K2_E, k.K2_SIG, k.K2_HAS) == (b2m.C2_DW, b2m.C2_E, b2m.C2_SIG, b2m.C2_HAS)
    assert (k.K2_LAST, k.K2_HAND, k.K2_GRAB) == (b2m.C2_LAST, b2m.C2_HAND, b2m.C2_GRAB)
    assert (k.K2G_LAST0, k.K2G_LASTM, k.K2G_HAND, k.K2G_GRAB0, k.K2G_GRABM) == (
        b2m.G2_LAST0, b2m.G2_LASTM, b2m.G2_HAND, b2m.G2_GRAB0, b2m.G2_GRABM)
    w = _two()
    assert b2m.block_table(w.cfg)["combo2"][1] == b2m.C2_HAS + 1
    assert b2m.block_table(w.cfg, genes=True)["combo2"][1] == b2m.N_G_COMBO2


def test_last_partner_is_a_ninth_feature_and_is_dropped_out_of_reach():
    w = _two2(aim_last=True)
    s = w.s
    s.see_slot[0, 2], s.see_slot[0, 3] = 1, 2
    s.see_sig[0, 2] = [1, 0, 0, 0, 0, 0, 0, 0]
    s.see_sig[0, 3] = [0, 1, 0, 0, 0, 0, 0, 0]
    s.b2g[0, _g(w) + 0] = -1.0                          # 처음에는 먼 이(2)
    assert _gave_to(w) == [2]
    assert s.b2[0, _b2(w) + b2m.C2_HAS] == 1.0 and s.b2[0, _b2(w) + b2m.C2_SIG + 1] == 1.0
    s.b2g[0, _g(w) + 0] = 0.1                           # 가까움은 1을 가리키지만
    s.b2g[0, _g2(w) + b2m.G2_LAST0] = 1.0               # "방금 그 이" 무게가 더 크다
    assert _gave_to(w) == [2]
    assert s.aim_tot[k.CT0 + k.CT_LAST] == 1
    assert s.b2[0, _b2(w) + b2m.C2_E + b2m.C2_LAST] > 0.0
    s.see_slot[0, 3] = -1                               # 그 이가 안 보인다 → 비우고 1에게
    assert _gave_to(w) == [1]
    assert s.b2[0, _b2(w) + b2m.C2_SIG] == 1.0          # 이제 붙든 것은 1


def test_working_memory_can_drop_the_last_partner():
    w = _two2(aim_last=True)
    s = w.s
    n = s.see_slot.shape[1]
    sens = np.zeros(16 * n, dtype=np.float32)
    sens[n + 0] = 0.3                                   # 0번 방위의 서명(흐려도 닮음은 같다)
    b = s.b2[0]
    b[_b2(w) + b2m.C2_HAS] = 1.0
    b[_b2(w) + b2m.C2_SIG] = 1.0
    sc._last_keep(b, s.b2g[0], s.b2_l, s.b2_p, sens, n, n)
    assert b[_b2(w) + b2m.C2_HAS] == 1.0
    s.b2g[0, _g2(w) + b2m.G2_HOLDM] = -2.0
    b[s.b2_l[b2m.K_WM]] = 1.0
    sc._last_keep(b, s.b2g[0], s.b2_l, s.b2_p, sens, n, n)
    assert b[_b2(w) + b2m.C2_HAS] == 0.0 and not b[_b2(w) + b2m.C2_SIG:_b2(w) + b2m.C2_SIG + 8].any()


def test_hand_choice_gives_item_or_energy_and_sets_tool():
    w = _two2(aim_hand=True, carry_enabled=True, tool_enabled=True)
    s = w.s
    _item(w, 0, k.KIND_STONE)
    s.b2g[0, _g(w) + 0] = 1.0                           # 주기: 가까운 이(1)
    s.b2g[0, _g2(w) + b2m.G2_HAND + 0] = 1.0            # 빈손이 더 좋다
    assert k.strike_tool(s, 0) == -1 and k.held_tool(s, 0) == k.KIND_STONE
    assert _gave_to(w) == [1]                           # 에너지 주기 그대로
    assert s.a_held[0] == 0
    assert s.b2[0, _b2(w) + b2m.C2_E + b2m.C2_HAND] == 0.5 and s.b2[0, _b2(w) + b2m.C2_E + b2m.C2_HAND + 2] == -0.5
    s.b2g[0, _g2(w) + b2m.G2_HAND + 2] = 2.0            # 돌이 더 좋다 → 건네기
    assert k.strike_tool(s, 0) == k.KIND_STONE
    e = s.energy.copy()
    assert _gave_to(w) == []
    assert s.a_held[0] == -1 and s.a_held[1] == 0 and s.f_holder[0] == 1
    assert s.fx[0] == s.x[1] and (s.energy == e).all()
    assert s.aim_tot[k.CT0 + k.CT_OVER] == 1


def test_grab_binds_costs_energy_and_can_be_shaken_off():
    w = _two2(aim_grab=True)
    s = w.s
    col = int(s.aim_p[k.AP_GRAB_COL])
    s.act[:] = 0.0
    s.act[0, col] = 1.0
    s.b2g[0, _g2(w) + b2m.G2_GRAB0] = 1.0               # 잡기: 가까운 이
    st.grab_new(0, s, w.fs, w.isp)
    assert s.gr_hold[0] == 2 and s.gr_by[1] == 1 and s.aim_tot[k.CT0 + k.CT_GRAB] == 1
    s.x[1] = 110.0
    e, led = s.energy[0], s.ledger[k.L_MOVE]
    st.grab_hold(s, w.fs, w.isp)
    assert abs(s.x[1] - s.x[0]) < 3.0
    assert s.energy[0] == pytest.approx(e - w.cfg.aim_grab_cost) and s.ledger[k.L_MOVE] == pytest.approx(led + w.cfg.aim_grab_cost)
    s.act[1, ACT_THRUST] = 1.0                          # 힘껏 뿌리친다
    st.grab_hold(s, w.fs, w.isp)
    assert s.gr_by[1] == 0 and s.gr_hold[0] == -1 and s.aim_tot[k.CT0 + k.CT_FREE] == 1
    st.grab_new(1, s, w.fs, w.isp)
    assert s.gr_hold[0] == 0                            # 그 스텝에는 다시 못 잡는다


def test_batch20_run_keeps_ledger():
    w = World(small("stage4", "ext", "conflict", "brain2", brain2_hipp=True, carry_enabled=True, tool_enabled=True,
                    aim_last=True, aim_hand=True, aim_grab=True, **ON))
    w.s.bout[:, ACT_ATTACK] = 1.0
    w.s.bout[:, ACT_GIVE] = 1.0
    w.s.bout[:, ACT_CARRY] = 1.0
    w.s.bout[:, int(w.s.aim_p[k.AP_GRAB_COL])] = 1.0
    w.run(600)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    sm = w.summary()
    assert sm["combo_grab"] > 0 and "combo_hand_over" in sm and "combo_last_pick" in sm
    s = w.s
    for i in np.flatnonzero(s.gr_hold > 0):
        q = s.gr_hold[i] - 1
        assert s.alive[i] and s.alive[q] and s.gr_by[q] == i + 1
    for q in np.flatnonzero(s.gr_by > 0):
        assert s.gr_hold[s.gr_by[q] - 1] == q + 1
    held = np.concatenate([s.a_held[s.a_held >= 0], s.a_held2[s.a_held2 >= 0]])
    assert len(held) == len(np.unique(held))


def test_switching_grab_on_redraws_only_the_grab_row_once(tmp_path):
    base = ("stage4", "conflict", "brain2")
    off, on = small(*base, **ON), small(*base, **ON, aim_grab=True)
    w = World(off)
    s = w.s
    o = on.body_out0 + BOUT_SPARE + 1
    a = np.flatnonzero(s.alive)
    egg = int(np.flatnonzero(~s.alive)[0])
    slots = np.append(a, egg)
    s.bout[slots, o], s.Wout[slots, o] = 9.0, 5.0
    h0 = w.state_hash()
    w.set_config(off)                                # 끈 설정: 아무것도 안 바뀐다
    assert w.state_hash() == h0
    s.egg_t[egg], s.ids[egg] = 3, 10 ** 6
    other = [q for q in range(on.n_out) if q != o]
    W0, b0 = s.Wout[:, other].copy(), s.bout[:, other].copy()
    w.set_config(on)
    assert np.array_equal(s.Wout[:, other], W0) and np.array_equal(s.bout[:, other], b0)
    assert (s.bout[slots, o] == -1.0).all()          # 알 · 태아 칸도 새 개체처럼 놓은 쪽
    assert abs(float(s.Wout[slots, o].std()) / on.init_w_out - 1.0) < 0.1
    s.egg_t[egg] = 0
    s.Wout[a, o] = 2.0                               # 켠 뒤에 달라진 값은 다시 안 뽑는다
    w.set_config(on)
    assert (s.Wout[a, o] == 2.0).all()
    path = ckpt.save(w, tmp_path / "ck")
    for cfg in (None, on):                           # 이어 돌리기 · 같은 설정으로 갈라 읽기
        w2, _ = ckpt.load(path, cfg)
        assert (w2.s.Wout[a, o] == 2.0).all()
