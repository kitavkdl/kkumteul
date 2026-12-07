"""몸무게 밀치기(collide_mass) · 맞은 다음 스텝 못 먹기(hit_stops_eat) · 시야 밖 맞음의 아픔 남기기(brain2_hit_hold) 시험.

    python3 -m pytest -q tests/test_push_stun_hold.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_bush import _near, by_k, rel_residual, small, stage  # noqa: E402
from test_brain2_amyg import SEC, mk, probe, show, sig, trial  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_sound as snd  # noqa: E402
from kkumteul import bush as bl  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.world import World  # noqa: E402


# ---------------------------------------------------------------- 밀치기
def _push(on: bool, age_a: int, age_b: int, gap: float = 1.6):
    """두 개체만 겹쳐 놓고 collide를 한 번 부른다. 돌려주는 값 = (몸무게 둘, 밀린 거리 둘)."""
    w = World(small(human_enabled=True, hum_growth=True, collide_mass=on))
    s = w.s
    a, b = (int(v) for v in np.flatnonzero(s.alive)[:2])
    s.alive[:] = False
    s.alive[[a, b]] = True
    s.age[a], s.age[b] = age_a, age_b
    s.x[a], s.y[a] = 50.0, 50.0
    s.x[b], s.y[b] = 50.0 + gap, 50.0
    k.build_grid(s.x, s.y, s.alive, w.fp[k.P_INV_CELL], int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)
    k.collide(s, w.fp, w.ip)
    return (k._hum_size(age_a, s.hum_p), k._hum_size(age_b, s.hum_p)), (50.0 - s.x[a], s.x[b] - (50.0 + gap)), w


def test_heavier_body_moves_less_and_mass_times_distance_matches():
    adult = 10 ** 6
    (ma, mb), (da, db), w = _push(True, adult, 300)
    assert ma > mb
    assert 0.0 < da < db
    assert ma * da == pytest.approx(mb * db, rel=1e-9)
    assert da + db == pytest.approx(2.0 * w.fp[k.P_A_RAD] - 1.6, rel=1e-9)     # 겹친 거리만큼은 그대로 벌어진다


def test_newborn_push_stays_under_the_cap():
    _, (d_adult, d_baby), w = _push(True, 10 ** 6, 0, gap=0.1)
    assert d_baby == pytest.approx(w.cfg.collide_max_push)                     # 상한을 넘지 않는다(옛 꼴도 같은 상한)
    assert d_adult < 0.2


def test_equal_mass_and_off_split_in_half():
    _, (da, db), _ = _push(False, 10 ** 6, 0)
    assert da == pytest.approx(db, rel=1e-12)
    _, (ea, eb), _ = _push(True, 10 ** 6, 10 ** 6)
    assert ea == da and eb == db


# ---------------------------------------------------------------- 맞은 다음 스텝 못 먹기
def test_stun_mark_only_after_a_hit_and_only_when_on():
    alive = np.array([True, True, True, False])
    touch = np.array([k.TOUCH_HIT, 1.0, 0.0, k.TOUCH_HIT], dtype=np.float32)
    stun = np.full(4, 7, dtype=np.uint8)
    k.mark_bite_stun(alive, touch, stun, True)
    assert stun.tolist() == [1, 0, 0, 0]
    k.mark_bite_stun(alive, touch, stun, False)
    assert stun.tolist() == [0, 0, 0, 0]


def test_stunned_one_takes_nothing_from_bush_and_the_other_gets_the_whole_bite():
    w = stage()
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = 2.0
    a, b = (int(v) for v in np.flatnonzero(s.alive)[:2])
    for i, dx in ((a, 0.0), (b, 1.0)):
        s.energy[i] = 1.0
        _near(w, jj, i, dx)
    s.bite_stun[a] = 1
    bl.bush_eat(0, s, w.fp, w.ip)
    assert float(s.energy[a]) == 1.0
    assert float(s.energy[b]) - 1.0 == pytest.approx(w.cfg.bush_bite, rel=1e-6)


def test_stunned_one_does_not_eat_scattered_food():
    w = World(small())
    s = w.s
    w.run(5)
    j = int(np.flatnonzero(s.f_alive)[0])
    a = int(np.flatnonzero(s.alive)[0])
    s.energy[a] = 1.0
    s.x[a], s.y[a] = s.fx[j], s.fy[j]
    s.bite_stun[:] = 0
    s.bite_stun[a] = 1
    inv, gw, gh = w.fp[k.P_INV_CELL], int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH])
    k.build_grid(s.fx, s.fy, s.f_alive, inv, gw, gh, s.f_start, s.f_items, s.cursor)
    k.eat(5, s, w.fp, w.ip)
    assert s.f_alive[j] and s.ate[a] == 0.0
    s.bite_stun[a] = 0
    k.eat(5, s, w.fp, w.ip)
    assert not s.f_alive[j] and s.ate[a] == 1.0


def test_both_switches_world_run_keeps_ledger_closed():
    w = World(small(bush_enabled=True, bush_n=64, bush_regrow=0.05, bush_pick=0.032, hit_stops_eat=True,
                    collide_mass=True, human_enabled=True, hum_growth=True))
    w.run(300)
    assert rel_residual(w) < 1e-9


# ---------------------------------------------------------------- 남은 아픔
NSEC, HALF = 8, math.pi / 3


def _hold_arrays():
    d = dict(alive=np.array([True]), hit_in=np.zeros((1, NSEC + 1), np.float32), ctc_bear=np.zeros((1, 4), np.float32),
             pain_new=np.zeros((1, 2), np.float32), heading=np.zeros(1), see_c=np.zeros((1, NSEC), np.float32),
             hold=np.zeros((1, 3), np.float32), held=np.zeros((1, 2), np.float32))
    return d


def _run_hold(d, steps=2.0):
    snd._hold(d["alive"], d["hit_in"], d["ctc_bear"], d["pain_new"], d["heading"], d["see_c"], d["hold"], d["held"],
              NSEC, HALF, 0.0, 0.1, steps)


def _hit_from_behind(d):
    d["pain_new"][0, 0] = 0.4
    d["hit_in"][0, NSEC] = 0.1
    d["ctc_bear"][0, 2:] = (-1.0, 0.0)          # 바로 뒤
    _run_hold(d)
    d["pain_new"][:] = 0.0
    d["hit_in"][:] = 0.0


def test_hold_binds_once_when_the_hit_side_comes_into_view():
    d = _hold_arrays()
    _hit_from_behind(d)
    assert d["held"][0, 0] == 0.0 and d["hold"][0, 0] == 2.0
    d["see_c"][0, :] = 0.8
    d["heading"][0] = math.pi                   # 돌아봤다
    _run_hold(d)
    assert d["held"][0, 0] == pytest.approx(0.4) and 0 <= d["held"][0, 1] < NSEC
    _run_hold(d)
    assert d["held"][0, 0] == 0.0               # 한 번만


def test_hold_expires_and_needs_someone_there():
    d = _hold_arrays()
    _hit_from_behind(d)
    d["heading"][0] = math.pi
    _run_hold(d)                                # 1스텝: 아무도 없음
    assert d["held"][0, 0] == 0.0
    _run_hold(d)                                # 2스텝: 아무도 없음 → 끝
    d["see_c"][0, :] = 0.8
    _run_hold(d)
    assert d["held"][0, 0] == 0.0


def test_held_pain_goes_only_to_the_one_seen_not_to_earlier_cues():
    """남은 아픔은 지금 돌아봐 보인 개체에만 실린다: 앞서 보고 사라진 개체(흔적)의 두려움은 남은 아픔이 없을 때와 같다."""
    rng = np.random.default_rng(0)
    bystander, hitter = sig(rng), sig(rng)
    out = []
    for pain in (0.0, 1.0):
        lab = mk(0)
        lab.sens = np.zeros((1, lab.sens.shape[1] + 2), dtype=np.float32)
        for _ in range(6):
            show(lab, bystander)
            lab.step()
            show(lab, hitter)
            lab.sens[0, -2:] = (pain, SEC)
            lab.step()
        out.append((probe(lab, hitter), probe(lab, bystander)))
    (h0, b0), (h1, b1) = out
    assert h1 > h0 + 0.1
    assert h1 - h0 > 3.0 * abs(b1 - b0)


def test_config_checks():
    with pytest.raises(ValueError):
        small(brain2_hit_hold=2)
    with pytest.raises(ValueError):
        small(brain2_hit_hold=-1)


def test_world_run_with_all_three_on_keeps_ledger_closed():
    """세계 길(감각 묶음에 두 칸이 덧붙어 편도체까지)이 도는지."""
    from test_stages import rel_residual as res, small as ssmall
    w = World(ssmall("stage4", "conflict", "brain2", body_sig=True, body_dir=True, body_face=True, body_amount=True,
                     brain2_amyg=True, brain2_sc=True, brain2_sc_hit_out=True, brain2_sc_orient_mix=True, brain2_hit_hold=2,
                     collide_mass=True, hit_stops_eat=True, human_enabled=True, hum_growth=True))
    w.run(200)
    assert res(w) < 1e-9
