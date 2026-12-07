"""몸이 가리는 각만큼만 가리기(vision_body_occ) · 상구 먹이에서 돌 · 빈 덤불 빼기(brain2_sc_food_edible) 시험.

    NUMBA_NUM_THREADS=3 python3 -m pytest -q tests/test_vision_occ.py
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_body import _place, hand_world  # noqa: E402
from test_brain2_sc_food import food_obs, mk, only_near, run, scout  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import body as bd  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

EYE = dict(vision_fov=3.49, body_sig=True)     # 200도 · 같은 폭(칸 하나 25도) — 가운데 오른쪽 칸 4번이 0 ~ 25도


def _at(deg, dist):
    t = math.radians(deg)
    return 100.0 + dist * math.cos(t), 100.0 + dist * math.sin(t)


def _look(w, foods=()):
    """0번이 (100, 100)에서 +x를 본다. foods = (각도, 거리, 종류, 든 양). 감각만 한 번 돌린다."""
    s = w.s
    s.f_alive[:] = False
    for j, (deg, dist, kind, e) in enumerate(foods):
        s.fx[j], s.fy[j] = _at(deg, dist)
        s.f_alive[j], s.f_kind[j], s.f_holder[j], s.f_energy[j] = True, kind, -1, e
    inv, gw, gh = w.fp[k.P_INV_CELL], w.ip[k.Q_GW], w.ip[k.Q_GH]
    k.build_grid(s.x, s.y, s.alive, inv, gw, gh, s.a_start, s.a_items, s.cursor)
    k.build_grid(s.fx, s.fy, s.f_alive, inv, gw, gh, s.f_start, s.f_items, s.cursor)
    k.sense(0, s, w.fp, w.ip)
    return s.obs[0, :8].copy(), s.obs[0, 8:16].copy()


def _pair(**kw):
    w = hand_world(2, **{**EYE, **kw})
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, *_at(20.0, 6.0))
    return w


def test_defaults_are_off():
    cfg = Config()
    assert cfg.vision_body_occ is False and cfg.brain2_sc_food_edible is False


def test_a_body_hides_only_what_is_behind_it():
    beside = [(3.0, 12.0, k.KIND_A, 1.0)]     # 같은 칸이지만 몸 옆(몸은 10 ~ 30도)
    behind = [(20.0, 12.0, k.KIND_A, 1.0)]    # 몸 바로 뒤
    food, you = _look(_pair(), beside)
    assert food[4] == 0.0 and you[4] > 0.0                       # 옛 눈: 몸이 칸 전체를 가린다
    food, you = _look(_pair(vision_body_occ=True), beside)
    assert food[4] > 0.0 and you[4] > food[4]                    # 새 눈: 둘 다 남는다
    for occ in (False, True):
        food, _ = _look(_pair(vision_body_occ=occ), behind)
        assert not food.any()


def test_things_do_not_hide_bodies_when_on():
    near_food = [(20.0, 3.0, k.KIND_A, 1.0)]
    _, you = _look(_pair(), near_food)
    assert you[4] == 0.0
    food, you = _look(_pair(vision_body_occ=True), near_food)
    assert food[4] > 0.0 and you[4] > 0.0


def test_carried_infant_does_not_fill_the_eye():
    for occ in (False, True):
        w = hand_world(2, body_face=True, vision_body_occ=occ, **EYE)
        _place(w, 0, 100.0, 100.0, 0.0)
        _place(w, 1, 100.0, 100.0, 0.0)
        w.s.hm_by[1] = 1                                          # 0번이 1번을 안았다
        food, you = _look(w, [(-40.0, 8.0, k.KIND_A, 1.0)])
        bd.body_sense(0, w.s, w.fp, w.ip)
        if occ:
            assert food.any() and (you > 0.0).sum() == 1
            assert (w.s.see_slot[0] == 1).sum() == 1
        else:
            assert not food.any() and (you > 0.0).all()
            assert (w.s.see_slot[0] == 1).all()


def test_edible_line_leaves_out_stones_sticks_and_empty_bushes():
    things = [(-70.0, 8.0, k.KIND_STONE, 1.0), (-45.0, 8.0, k.KIND_STICK, 1.0), (-20.0, 8.0, k.KIND_BUSH, 0.0),
              (20.0, 8.0, k.KIND_BUSH, 2.0), (45.0, 8.0, k.KIND_A, 1.0)]
    for occ in (False, True):
        w = hand_world(2, brain2_sc_food_edible=True, vision_body_occ=occ, **EYE)
        _place(w, 0, 100.0, 100.0, 0.0)
        _place(w, 1, 20.0, 20.0)
        food, _ = _look(w, things)
        seen = np.abs(food) > 0.0
        line = w.s.see_food[0] > 0.0
        assert seen.sum() == 5                                    # 겉질이 보는 시야는 그대로 다 보인다
        assert list(np.flatnonzero(line)) == [4, 5]               # 찬 덤불 · 알만


def test_colliculus_weighs_food_and_body_in_one_sector_when_on():
    body = np.zeros((1, b2.N_BI))
    body[0, b2.BI_ENERGY] = 0.1
    won = {}
    for occ, gain in ((False, 5.0), (True, 5.0), (True, 0.0)):
        lab = mk(brain2_sc_food=True, brain2_sc_hunger_gain=gain, vision_body_occ=occ)
        only_near(lab)
        lab.see(0, 3, 0.9, np.ones(8) * 0.5)
        run(lab, food_obs(lab, s3=0.8), body=body)
        o = scout(lab)
        won[(occ, gain)] = (int(o[b2.SCO_WIN]), int(o[b2.SCO_FWIN]))
    assert won[(False, 5.0)] == (4, 0)                            # 옛: 더 가까운 개체가 있으면 먹이는 후보도 아니다
    assert won[(True, 5.0)] == (0, 4)                             # 새: 배고프면 같은 칸의 먹이가 이길 수 있다
    assert won[(True, 0.0)] == (4, 0)                             # 새: 허기 이득이 없으면 더 가까운 개체가 이긴다


def test_world_with_both_switches_runs_and_conserves_energy():
    w = World(small("stage4", "conflict", "brain2_lang", vision_body_occ=True, brain2_sc_food=True,
                    brain2_sc_food_edible=True, brain2_sc=True, brain2_amyg=True, body_face=True,
                    body_dir=True, body_amount=True))
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and w.summary()["pop"] > 20
