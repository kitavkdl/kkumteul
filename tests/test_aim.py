"""손을 뻗는 행동의 대상 고르기(aim_mode)와 안은 아기의 손 감각(hand_feels_infant) 시험 — 기본은 꺼짐(옛 해시).

    python3 -m pytest -q tests/test_aim.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_attack_team import PINNED_FORCED, PINNED_LANG, _lang  # noqa: E402
from test_human_repro import carry_world  # noqa: E402
from test_norm import hand_world, put, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import animals as an  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_CARRY, ACT_GIVE, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def _col(w, kind, name):
    return int(w.s.aim_tot[kind * k.N_AIM_T + k.AIM_COLS.index(name)])


def _line(mode="on", *presets, **kw):
    """0이 +x를 본다. 1은 등 뒤 가까이(−1.2), 2는 앞 조금 멀리(+1.8)."""
    w = hand_world(*presets, social_enabled=True, aim_mode=mode, **kw)
    s = w.s
    put(w, 0, 100.0, 100.0)
    put(w, 1, 98.8, 100.0)
    put(w, 2, 101.8, 100.0)
    s.heading[:] = 0.0
    s.energy[:] = 0.8 * w.cfg.e_max
    regrid(w)
    return w


def _gave_to(w):
    e = w.s.energy.copy()
    w.s.act[0, ACT_GIVE] = 1.0
    st.give(w.s, w.fs, w.isp)
    return [int(j) for j in np.flatnonzero(w.s.energy > e)]


def _struck(w, step=0):
    e = w.s.energy.copy()
    w.s.act[0, ACT_ATTACK] = 1.0
    st.attack(step, w.s, w.fs, w.isp)
    return [int(j) for j in np.flatnonzero(w.s.energy < e) if j != 0]


def test_config_defaults_and_checks():
    c = Config()
    assert (c.aim_mode, c.aim_fov, c.hand_feels_infant) == ("off", 3.49, False)
    for kw in (dict(aim_mode="yes"), dict(aim_fov=0.0), dict(aim_fov=7.0)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", **kw)


@pytest.mark.parametrize("mode", ["off", "measure"])
def test_off_and_measure_keep_old_hash(mode):
    w = World(small("stage4", "conflict", aim_mode=mode))
    w.s.bout[:, ACT_ATTACK] = 3.0
    w.run(300)
    assert w.state_hash() == PINNED_FORCED
    assert (_col(w, k.AIM_ATTACK, "n") > 0) == (mode == "measure")


def test_off_keeps_old_hash_lang_world():
    w = World(_lang())
    w.run(300)
    assert w.state_hash() == PINNED_LANG


@pytest.mark.parametrize("mode,target", [("off", 1), ("measure", 1), ("on", 2)])
def test_give_and_attack_do_not_reach_behind(mode, target):
    assert _gave_to(_line(mode)) == [target]
    assert _struck(_line(mode)) == [target]


def test_nobody_in_front_means_no_target():
    w = _line()
    put(w, 2, 200.0, 200.0)
    regrid(w)
    assert _gave_to(w) == [] and _struck(w) == []
    assert _col(w, k.AIM_GIVE, "none") == 1 and _col(w, k.AIM_GIVE, "back") == 1
    assert _col(w, k.AIM_ATTACK, "none") == 1


def test_attended_individual_beats_smaller_angle_and_distance():
    w = _line()
    s = w.s
    put(w, 1, 101.0, 100.0)             # 1: 정면 가까이 · 2: 비스듬히(약 56°) 조금 멀리
    put(w, 2, 101.0, 101.5)
    regrid(w)
    assert _gave_to(w) == [1]           # 상구가 없으면 머리 방향에 가장 가까운 이
    s.aim_p[k.AP_SC] = 0
    s.b2[0, 0] = 3.0                    # 상구가 3번 칸(1부터)을 골랐고 그 칸의 개체가 2
    s.see_slot[0, 2] = 2
    assert _gave_to(w) == [2] and _struck(w) == [2]
    assert _col(w, k.AIM_GIVE, "sc") == 1 and _col(w, k.AIM_GIVE, "far") == 1
    s.see_slot[0, 2] = 5                # 주목한 개체가 닿지 않으면 각 규칙
    assert _gave_to(w) == [1]


def test_sc_column_follows_brain_layout():
    assert small("stage4", "conflict").aim_mode == "off"
    assert World(small("stage4", "conflict")).s.aim_p[k.AP_SC] == -1
    w = World(small("stage4", "conflict", "brain2", brain2_amyg=True, brain2_sc=True, body_enabled=True, body_sig=True,
                    body_dir=True, body_face=True, body_amount=True))
    col = int(w.s.aim_p[k.AP_SC])
    assert 0 <= col < w.s.b2.shape[1]
    w.run(200)
    assert (w.s.b2[w.s.alive, col] >= 0).all() and w.s.b2[w.s.alive, col].max() >= 1    # 그 열이 상구의 이긴 칸(1부터)이다


@pytest.mark.parametrize("prey_at,hit_person,hit_prey", [((101.5, 100.0), False, True), ((101.0, 101.4), True, False)])
@pytest.mark.parametrize("mode", ["off", "on"])
def test_one_strike_hits_person_or_animal(mode, prey_at, hit_person, hit_prey):
    w = _line(mode, "ext", prey_enabled=True)
    s = w.s
    put(w, 1, 200.0, 200.0)
    if hit_prey:
        put(w, 2, 101.0, 101.4)         # 사람은 비스듬히, 사냥감이 정면
    regrid(w)
    s.an_alive[:] = False
    s.an_alive[0] = True
    s.an_kind[0] = an.ANIMAL_PREY
    s.an_x[0], s.an_y[0] = prey_at
    s.an_hp[0] = 100.0
    person = _struck(w) == [2]
    an.attack_animals(0, s, w.fa, w.ia)
    prey = s.a_hit[0] == 0
    if mode == "off":
        assert person and prey          # 옛 동작: 한 번에 둘 다
    else:
        assert (person, prey) == (hit_person, hit_prey)


def _item(w, x, y):
    s = w.s
    assert k._place_food(s, x, y, 0.1, k.KIND_A, 0, 1)
    k.build_grid(s.fx, s.fy, s.f_alive, 1.0 / w.cfg.cell, w.cfg.grid_w, w.cfg.grid_h, s.f_start, s.f_items, s.cursor)
    return int(np.flatnonzero(s.f_alive)[-1])


@pytest.mark.parametrize("mode", ["off", "on"])
def test_carry_does_not_pick_behind(mode):
    w = hand_world("ext", carry_enabled=True, aim_mode=mode)
    s = w.s
    put(w, 0, 100.0, 100.0)
    s.heading[0] = 0.0
    s.a_held[:] = -1
    s.act[:, ACT_CARRY] = -1.0
    s.act[0, ACT_CARRY] = 1.0
    s.f_alive[:] = False
    j = _item(w, 100.0 - 0.5 * w.cfg.agent_radius, 100.0)      # 등 뒤
    k.carry(1, s, w.fp, w.ip)
    assert s.a_held[0] == (j if mode == "off" else -1)


@pytest.mark.parametrize("mode", ["off", "on"])
def test_infant_behind_is_not_picked_up(mode):
    w = carry_world(aim_mode=mode)
    s = w.s
    s.heading[0] = math.pi              # 아기(+x)를 등진다
    s.act[0, ACT_CARRY] = 1.0
    k.carry(5, s, w.fp, w.ip)
    assert s.hm_hold[0] == (3 if mode == "off" else 0)
    s.heading[0] = 0.0
    k.carry(6, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3


@pytest.mark.parametrize("on", [False, True])
def test_hand_feels_held_infant(on):
    w = carry_world(hand_feels_infant=on)
    s = w.s
    s.act[0, ACT_CARRY] = 1.0
    k.carry(5, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3
    col = w.cfg.ext_in0 + cfgmod.EXT_CARRY
    w.step()                            # 감각은 스텝 머리: 안은 상태 그대로를 읽는다
    assert s.obs[0, col] == (-1.0 if on else 0.0)


def test_aim_on_runs_keeps_ledger_and_counts():
    w = World(small("stage4", "ext", "conflict", carry_enabled=True, social_enabled=True, prey_enabled=True, aim_mode="on",
                    hand_feels_infant=True))
    w.s.bout[:, ACT_ATTACK] = 1.0
    w.s.bout[:, ACT_GIVE] = 1.0
    w.s.bout[:, ACT_CARRY] = 1.0
    w.run(600)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    sm = w.summary()
    assert sm["aim_attack_n"] > 0 and sm["aim_give_n"] > 0 and sm["aim_item_n"] > 0
