"""노획물 털이(norm_loot_steps) 시험 — 기본은 꺼짐(옛 동작·옛 해시), 켜면 쳐서 얻은 에너지가 창 안에서 맞을 때 넘어간다.

    python3 -m pytest -q tests/test_norm_loot.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_norm import _pair, nt  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def test_loot_needs_norm_and_nonnegative():
    with pytest.raises(ValueError):
        small("stage4", "conflict", "norm_size", norm_loot_steps=50)        # norm_enabled 없이
    with pytest.raises(ValueError):
        small("stage4", "conflict", "norm", norm_loot_steps=-1)
    assert Config().norm_loot_steps == 0


def test_loot_off_leaves_no_claim():
    w = _pair("norm")
    s = w.s
    s.act[0, cfgmod.ACT_ATTACK] = 1.0
    st.attack(3, s, w.fs, w.isp)
    assert s.loot[0] == 0.0 and s.loot_t[0] == -1


def test_take_becomes_loot_and_punisher_takes_it_back():
    w = _pair("norm", norm_loot_steps=50)
    s, cfg = w.s, w.cfg
    e0, e4 = float(s.energy[0]), float(s.energy[4])
    got = cfg.attack_damage * cfg.attack_gain
    # 0이 4를 가로챈다: 얻은 몫이 0의 노획물로 적힌다(몸의 에너지에는 옛날처럼 바로 들어간다)
    s.act[0, cfgmod.ACT_ATTACK] = 1.0
    st.attack(3, s, w.fs, w.isp)
    assert s.loot[0] == pytest.approx(got) and s.loot_t[0] == 3 and s.mark_t[0] == 3
    assert s.energy[0] == pytest.approx(e0 - cfg.attack_cost + got)
    # 4가 표시된 0을 친다(벌): 벌금에 더해 0의 노획물을 통째로 가져간다. 옮겨 간 것은 장부에 안 잡힌다
    s.act[0, cfgmod.ACT_ATTACK] = 0.0
    s.act[4, cfgmod.ACT_ATTACK] = 1.0
    lost = s.ledger[k.L_LOST]
    tot = float(s.energy[0] + s.energy[4])
    st.attack(4, s, w.fs, w.isp)
    dmg = cfg.attack_damage
    fine = dmg * cfg.norm_pun_return
    assert s.energy[4] == pytest.approx(e4 - dmg - cfg.attack_cost + fine + got)
    assert s.energy[0] == pytest.approx(e0 - cfg.attack_cost + got - dmg - got)
    assert s.ledger[k.L_LOST] == pytest.approx(lost + dmg - fine)
    assert float(s.energy[0] + s.energy[4]) == pytest.approx(tot - cfg.attack_cost - (dmg - fine))
    assert s.loot[0] == 0.0 and s.loot_t[0] == -1
    assert s.loot[4] == pytest.approx(fine + got) and s.loot_t[4] == 4
    assert nt(w, 0, k.NT_ROB) == 1.0 and nt(w, 0, k.NT_ROB_PUN) == 1.0 and nt(w, 0, k.NT_ROB_AMT) == pytest.approx(got)


def test_loot_expires_after_window():
    w = _pair("norm", norm_loot_steps=5, norm_mark_tau=50)
    s, cfg = w.s, w.cfg
    s.act[0, cfgmod.ACT_ATTACK] = 1.0
    st.attack(3, s, w.fs, w.isp)
    s.act[0, cfgmod.ACT_ATTACK] = 0.0
    s.act[4, cfgmod.ACT_ATTACK] = 1.0
    e4 = float(s.energy[4])
    st.attack(8, s, w.fs, w.isp)          # 3 + 5: 창이 지났다 → 벌금만
    fine = cfg.attack_damage * cfg.norm_pun_return
    assert s.energy[4] == pytest.approx(e4 - cfg.attack_cost + fine)
    assert w.s.norm_tab[:, k.NT_ROB].sum() == 0.0 and s.loot[0] == 0.0


def test_loot_capped_by_what_the_holder_has():
    w = _pair("norm", norm_loot_steps=50)
    s, cfg = w.s, w.cfg
    s.loot[0], s.loot_t[0], s.mark_t[0] = 5.0, 2, 2          # 가진 것보다 큰 노획물 장부
    s.energy[0] = 0.5
    s.act[4, cfgmod.ACT_ATTACK] = 1.0
    tot = float(s.energy[0] + s.energy[4])
    lost = s.ledger[k.L_LOST]
    st.attack(3, s, w.fs, w.isp)
    assert s.energy[0] == pytest.approx(0.0) and s.energy[0] >= 0.0
    d_lost = s.ledger[k.L_LOST] - lost
    assert float(s.energy[0] + s.energy[4]) == pytest.approx(tot - cfg.attack_cost - d_lost)


def test_loot_world_lives_and_ledger_closes():
    w = World(small("stage4", "conflict", "norm", norm_impulse=0.015, norm_loot_steps=50))
    w.s.bout[:, cfgmod.ACT_ATTACK] = 0.5
    w.run(1500)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    tab = w.s.norm_tab
    assert tab[:, k.NT_ROB].sum() > 0 and tab[:, k.NT_ROB_AMT].sum() > 0
    assert w.summary()["pop"] > 10


def test_loot_off_hash_equals_plain_norm():
    hs = []
    for kw in (dict(), dict(norm_loot_steps=0)):
        w = World(small("stage4", "conflict", "norm", norm_impulse=0.015, **kw))
        w.s.bout[:, cfgmod.ACT_ATTACK] = 0.5
        w.run(300)
        hs.append(w.state_hash())
    assert hs[0] == hs[1]


def test_loot_resume_matches_straight_run(tmp_path):
    kw = dict(norm_impulse=0.015, norm_loot_steps=50)
    a = World(small("stage4", "conflict", "norm", **kw))
    a.s.bout[:, cfgmod.ACT_ATTACK] = 0.5
    a.run(200)
    assert (a.s.loot[a.s.alive] > 0).any()
    p = ckpt.save(a, tmp_path)
    a.run(200)
    b, _ = ckpt.load(p)
    b.run(200)
    assert a.state_hash() == b.state_hash()
