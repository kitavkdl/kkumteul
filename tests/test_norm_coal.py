"""연합 할인(norm_coal_steps) 시험 — 기본은 꺼짐(옛 동작·옛 해시). 켜면 다른 개체가 창 안에 먼저 친 대상을 맞힌 공격은
비용의 norm_coal_keep배만 내고, 그 공격으로 붙는 표시의 남은 수명도 그만큼만이다.

    python3 -m pytest -q tests/test_norm_coal.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_norm import hand_world, nt, put, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

ATK = cfgmod.ACT_ATTACK


def _trio(*presets, **kw):
    """대상 4를 사이에 두고 0과 2가 양쪽에 닿아 있다. 조준은 nearest(표시된 0을 2가 대신 겨누지 않게)."""
    kw.setdefault("norm_aim", "nearest")
    w = hand_world(*presets, **kw)
    put(w, 0, 100.0, 100.0)
    put(w, 4, 101.5, 100.0)
    put(w, 2, 103.0, 100.0)
    regrid(w)
    return w


def _hit(w, i, step):
    s = w.s
    s.act[:, ATK] = 0.0
    s.act[i, ATK] = 1.0
    st.attack(step, s, w.fs, w.isp)


def _is_marked(w, i, step):
    mt = int(w.s.mark_t[i])
    return mt >= 0 and step - mt <= w.cfg.norm_mark_tau


def test_coal_config_checks():
    c = Config()
    assert (c.norm_coal_steps, c.norm_coal_keep, c.norm_coal_on) == (0, 0.5, "any")
    with pytest.raises(ValueError):
        small("stage4", "conflict", "norm_size", norm_coal_steps=20)        # norm_enabled 없이
    for kw in (dict(norm_coal_steps=-1), dict(norm_coal_keep=1.5), dict(norm_coal_keep=-0.1), dict(norm_coal_on="x")):
        with pytest.raises(ValueError):
            small("stage4", "conflict", "norm", **kw)
    fs, isp = st.pack_stage_params(small("stage4", "conflict", "norm", norm_coal_steps=20, norm_coal_keep=0.25,
                                         norm_coal_on="marked"))
    assert isp[st.I_NORM_COAL] == 20 and isp[st.I_NORM_COAL_ON] == cfgmod.COAL_MARKED and fs[st.F_NORM_COAL_KEEP] == 0.25
    assert st.pack_stage_params(small("stage4", "conflict", "norm"))[1][st.I_NORM_COAL] == 0


def test_second_hitter_pays_keep_and_mark_life_is_keep():
    w = _trio("norm", norm_coal_steps=5, norm_coal_keep=0.5)
    s, cfg = w.s, w.cfg
    cost, got, tau = cfg.attack_cost, cfg.attack_damage * cfg.attack_gain, cfg.norm_mark_tau
    e0, e2 = float(s.energy[0]), float(s.energy[2])
    _hit(w, 0, 100)                                   # 첫 공격: 혼자 침 → 옛날 그대로
    assert s.energy[0] == pytest.approx(e0 - cost + got) and s.mark_t[0] == 100
    assert w.s.norm_tab[:, k.NT_COAL].sum() == 0.0
    move = float(s.ledger[k.L_MOVE])
    lost = float(s.ledger[k.L_LOST])
    tot = float(s.energy[s.alive].sum())
    _hit(w, 2, 102)                                   # 둘째: 0이 2스텝 전에 친 4를 침 → 함께 침
    assert s.energy[2] == pytest.approx(e2 - 0.5 * cost + got)
    assert s.ledger[k.L_MOVE] - move == pytest.approx(0.5 * cost)
    assert nt(w, 0, k.NT_ATK_COST) == pytest.approx(1.5 * cost) and nt(w, 0, k.NT_COAL) == 1.0
    # 에너지는 생기지 않는다: 몸의 합이 준 만큼이 장부(이동 칸 + 사라진 칸)에 있다
    d_led = (s.ledger[k.L_MOVE] - move) + (s.ledger[k.L_LOST] - lost)
    assert tot - float(s.energy[s.alive].sum()) == pytest.approx(d_led)
    # 표시: 붙은 시각을 τ × (1 − keep)만큼 당긴다 → 남은 수명 τ × keep
    assert s.mark_t[2] == 102 - tau // 2
    assert _is_marked(w, 2, 102 + tau // 2) and not _is_marked(w, 2, 102 + tau // 2 + 1)
    assert s.mark_t[0] == 100                         # 먼저 친 쪽의 표시는 그대로


def test_window_and_same_hitter_do_not_count():
    w = _trio("norm", norm_coal_steps=5)
    s, cfg = w.s, w.cfg
    _hit(w, 0, 100)
    e0 = float(s.energy[0])
    _hit(w, 0, 101)                                   # 같은 개체가 또 침 → 함께 침이 아니다
    got = cfg.attack_damage * cfg.attack_gain * (1.0 - cfg.norm_inhibit * float(s.mem[0]))
    assert s.energy[0] == pytest.approx(e0 - cfg.attack_cost + got)
    e2 = float(s.energy[2])
    _hit(w, 2, 106)                                   # 101 + 5: 창이 지났다
    assert s.energy[2] == pytest.approx(e2 - cfg.attack_cost + cfg.attack_damage * cfg.attack_gain)
    assert s.mark_t[2] == 106 and w.s.norm_tab[:, k.NT_COAL].sum() == 0.0


def test_same_step_second_turn_counts_once():
    w = _trio("norm", norm_coal_steps=5)
    s = w.s
    s.act[:, ATK] = 0.0
    s.act[0, ATK] = s.act[2, ATK] = 1.0
    st.attack(100, s, w.fs, w.isp)
    assert w.s.norm_tab[:, k.NT_COAL].sum() == 1.0    # 뒤 차례만 함께 침
    assert sorted((int(s.mark_t[0]), int(s.mark_t[2]))) == [100 - w.cfg.norm_mark_tau // 2, 100]


def test_marked_only_skips_plain_target():
    w = _trio("norm", norm_coal_steps=5, norm_coal_on="marked")
    s, cfg = w.s, w.cfg
    _hit(w, 0, 100)
    e2 = float(s.energy[2])
    _hit(w, 2, 101)                                   # 4는 표시가 없다 → 안 걸린다
    assert s.energy[2] == pytest.approx(e2 - cfg.attack_cost + cfg.attack_damage * cfg.attack_gain)
    assert s.mark_t[2] == 101 and w.s.norm_tab[:, k.NT_COAL].sum() == 0.0
    # 표시된 대상(벌): 둘째 집행자의 비용이 keep배. 집행자는 표시되지 않는다
    w = _trio("norm", norm_coal_steps=5, norm_coal_on="marked")
    s, cfg = w.s, w.cfg
    s.mark_t[4] = 99
    _hit(w, 0, 100)
    e2 = float(s.energy[2])
    _hit(w, 2, 101)
    fine = cfg.attack_damage * cfg.norm_pun_return
    assert s.energy[2] == pytest.approx(e2 - 0.5 * cfg.attack_cost + fine)
    assert nt(w, 0, k.NT_COAL) == 1.0 and nt(w, 0, k.NT_PUN) == 2.0
    assert nt(w, 0, k.NT_PUN_COST) == pytest.approx(1.5 * cfg.attack_cost)
    assert s.mark_t[0] == -1 and s.mark_t[2] == -1


def test_existing_mark_is_neither_extended_nor_cut():
    tau = Config().norm_mark_tau
    for old, want in ((95, 95), (60, 102 - tau // 2)):    # 더 늦은 옛 표시는 그대로 · 더 이른 옛 표시는 할인된 시각으로
        w = _trio("norm", norm_coal_steps=5)
        s = w.s
        _hit(w, 0, 100)
        s.mark_t[2] = old
        _hit(w, 2, 102)
        assert s.mark_t[2] == want


def test_keep_one_is_the_old_world():
    hs = []
    for kw in (dict(), dict(norm_coal_steps=0, norm_coal_keep=0.3), dict(norm_coal_steps=20, norm_coal_keep=1.0)):
        w = World(small("stage4", "conflict", "norm", norm_impulse=0.015, **kw))
        w.s.bout[:, ATK] = 0.5
        w.run(300)
        hs.append(w.state_hash())
    assert hs[0] == hs[1] == hs[2]
    assert w.s.norm_tab[:, k.NT_COAL].sum() > 0       # keep 1: 세기만 하고 동작은 같다


def test_coal_world_lives_and_ledger_closes():
    w = World(small("stage4", "conflict", "norm", norm_impulse=0.015, norm_coal_steps=20))
    w.s.bout[:, ATK] = 0.5
    w.run(1500)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    tab = w.s.norm_tab
    assert tab[:, k.NT_COAL].sum() > 0 and (tab[:, k.NT_ATK_COST] >= 0).all()
    assert w.summary()["pop"] > 10
