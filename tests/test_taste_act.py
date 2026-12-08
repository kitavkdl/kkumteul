"""맛 기억 → 행동의 타고난 길(조건 맛 혐오): 상구 두드러짐 · 턱 문 · 독 끼니의 좋아함. 셋 다 기본 꺼짐."""
import numpy as np
import pytest

from kkumteul import brain2 as b2
from kkumteul import brain2_core as core
from kkumteul import kernels as k
from kkumteul.brain2_lab import Lab
from kkumteul.config import M_JAW
from kkumteul.world import World
from test_stages import small

PRESETS = ("stage4", "conflict", "brain2")
BASE = ["food_kinds_enabled=true", "taste_enabled=true", "body_jaw_reflex=0.9"]


def _meal(sets, mem, energy=0.5, jaw=0.5, kind=k.KIND_A, learn_off=0):
    """kind 먹이 하나를 발밑에 놓고 eat만 부른다. energy = 저장 상한의 몫. (먹었는가, ate_bad)를 돌려준다."""
    cfg = small(*PRESETS).with_overrides(BASE + sets)
    w = World(cfg)
    s = w.s
    i = int(np.flatnonzero(s.alive)[0])
    s.alive[:] = False
    s.alive[i] = True
    s.energy[i] = energy * cfg.e_max
    s.taste_m[i] = mem
    s.learn_off[i] = learn_off
    s.musc_a[i, M_JAW] = jaw
    s.jaw_ok[i] = 1
    s.asleep[i] = 0.0
    s.act[i, int(s.body_p[k.BP_JAW_OUT])] = 0.5
    s.f_alive[:] = False
    s.f_alive[0], s.f_kind[0], s.f_holder[0], s.f_energy[0] = True, kind, -1, 1.0
    s.fx[0], s.fy[0] = s.x[i], s.y[i]
    gw, gh, inv = int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), w.fp[k.P_INV_CELL]
    k.build_grid(s.x, s.y, s.alive, inv, gw, gh, s.a_start, s.a_items, s.cursor)
    k.build_grid(s.fx, s.fy, s.f_alive, inv, gw, gh, s.f_start, s.f_items, s.cursor)
    k.eat(w.step_no, s, w.fp, w.ip)
    return (not s.f_alive[0]), float(s.ate_bad[i])


def test_jaw_rejects_bad_memory_food_unless_hungry_or_strong_bite():
    on = ["taste_act_jaw=0.7"]
    bad = (-1.0, 0.0)
    assert _meal([], bad)[0]                              # 꺼짐: 나쁜 기억이어도 먹는다
    assert not _meal(on, bad)[0]                          # 켬: 배가 어느 정도 차 있으면 안 문다
    assert _meal(on, bad, energy=0.1)[0]                  # 굶주림이 이긴다(반사 문턱 0.9 × 0.3 = 0.27 아래)
    assert _meal(on, bad, jaw=0.9)[0]                     # 센 턱 명령이 이긴다(문턱 0.3 + 0.7 × 0.7 = 0.79)
    assert _meal(on, (0.0, 0.0))[0] and _meal(on, (1.0, 0.0))[0]
    assert _meal(on, bad, kind=k.KIND_B)[0]               # 다른 모양의 기억은 그대로
    assert _meal(on, bad, learn_off=1)[0]                 # 배움 끈 개체는 맛 기억 0으로 읽는다


def test_ate_bad_only_on_poison_and_only_when_on():
    on = ["taste_act_nolike=1.0"]
    res = {kind: _meal(on, (0.0, 0.0), kind=kind) for kind in (k.KIND_A, k.KIND_B)}
    assert sorted(res.values()) == [(True, 0.0), (True, 1.0)]          # 둘 중 독인 쪽만
    poison = k.KIND_A if res[k.KIND_A][1] > 0 else k.KIND_B
    assert _meal([], (0.0, 0.0), kind=poison) == (True, 0.0)


def test_dislike_removes_eating_liking_only():
    def opi(dislike, ate=0.05):
        lab = Lab()
        lab.body[0, :] = 0.0
        lab.body[0, b2.BI_ENERGY] = 1.0
        lab.body[0, b2.BI_ATE] = ate
        lab.body[0, b2.BI_DISLIKE] = dislike
        core.nm_step(lab.b[0], lab.g[0], lab.L, lab.P, lab.body[0])
        return float(lab.block("nm_burst")[0, b2.NM_OPI])

    assert opi(0.0) > 0.0
    assert opi(1.0) == 0.0
    assert 0.0 < opi(0.5) < opi(0.0)


def test_food_salience_drops_only_where_memory_is_bad():
    obs = np.zeros(20, dtype=np.float32)
    obs[10:14] = (-0.6, 0.6, 0.0, -2.0)
    food = np.array([0.8, 0.8, 0.8, 0.5])
    b2.taste_food(food, obs, 10, 0.5)
    assert np.allclose(food, [0.5, 0.8, 0.8, 0.0])
    same = np.array([0.8, 0.8, 0.8, 0.5])
    b2.taste_food(same, obs, 10, 0.0)
    b2.taste_food(same, obs, -1, 0.5)
    assert np.array_equal(same, [0.8, 0.8, 0.8, 0.5])


def test_params_reach_kernels_and_need_taste():
    w = World(small(*PRESETS).with_overrides(BASE + ["brain2_sc_food=true", "taste_act_sc=0.7", "taste_act_jaw=0.7"]))
    assert w.s.b2_p[b2.BQ_TASTE_VIS0] == w.ip[k.Q_TASTE_IN0] >= 0
    assert w.s.b2_p[b2.BQ_TASTE_SC] == 0.7 and w.s.body_p[k.BP_TASTE_JAW] == 0.7
    w.run(5)
    with pytest.raises(ValueError):
        small(*PRESETS).with_overrides(["taste_act_jaw=0.7"]).validate()
