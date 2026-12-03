"""인간 재료 가지 사이의 이음(합칠 때 이은 자리) 시험.

- 쥐기 반사(호르몬 M) × 안김(번식): 갓난이는 든 쪽이 놓거나 크게 다쳐도 r = 1 − 나이 ÷ 반사 스텝의 확률로 붙어 있다. 호르몬 장치가 꺼져 있으면 옛과 같다(난수 없음).
- 면역(호르몬 L) × 전염(환경 Q): 받는 쪽 약함 weak가 옮을 확률에 곱해진다. 호르몬 장치가 켜지면 weak = 2 − immune_factor.
- 뇌 값 곱 hm_brn이 배움 값(taste_gene · soc)에도 닿고 뇌 몫 재기(hm_tot)에 든다.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_human_repro import ACT_CARRY, carry_world, setup  # noqa: E402
from test_norm import regrid  # noqa: E402
from kkumteul import human, human_env as E, human_horm as H  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng  # noqa: E402


def _hold(w, step=5):
    s = w.s
    s.act[0, ACT_CARRY] = 1.0
    k.carry(step, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3 and s.hm_by[2] == 1


def test_grasp_slot_matches_and_rng_name():
    assert H.HU_GRASP_STEPS == human.HU_GRASP_K
    assert rng.S_HUM_GRASP == 70


def test_newborn_clings_when_released_and_reflex_fades_with_age():
    w = carry_world(hum_horm_enabled=True)
    s = w.s
    g = float(s.hum_p[human.HU_GRASP_K])
    assert g > 1.0
    _hold(w)
    # 갓 태어난 아기(나이 0 → r = 1): 든 쪽이 놓아도 늘 붙어 있다
    s.act[0, ACT_CARRY] = -1.0
    for t in range(6, 16):
        k.carry(t, s, w.fp, w.ip)
        assert s.hm_hold[0] == 3 and s.hm_by[2] == 1
    # 반사 나이를 넘으면(r = 0) 곧바로 떨어진다
    s.age[2] = int(g) + 1
    k.carry(16, s, w.fp, w.ip)
    assert s.hm_hold[0] == 0 and s.hm_by[2] == 0
    # 가운데 나이(r ≈ 0.5): 놓는 스텝의 절반쯤에서 붙어 있다
    s.age[2] = int(g / 2)
    held = 0
    for t in range(100, 500):
        s.act[0, ACT_CARRY] = 1.0
        regrid(w)
        k.carry(t, s, w.fp, w.ip)
        if s.hm_hold[0] != 3:
            k.carry(t, s, w.fp, w.ip)
        assert s.hm_hold[0] == 3
        s.act[0, ACT_CARRY] = -1.0
        k.carry(t + 1000, s, w.fp, w.ip)
        held += int(s.hm_hold[0] == 3)
    assert 140 < held < 260


def test_wounded_holder_drop_is_delayed_by_grasp_only_for_newborn():
    w = carry_world(hum_horm_enabled=True)
    s = w.s
    _hold(w)
    s.hm_wound[0] = 0.9
    k.carry(6, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3                 # 나이 0: 쥐기 반사로 붙어 있다
    s.age[2] = int(s.hum_p[human.HU_GRASP_K]) + 1
    k.carry(7, s, w.fp, w.ip)
    assert s.hm_hold[0] == 0 and s.hm_by[2] == 0


def test_grasp_off_without_hormone_switch():
    w = carry_world()                        # 호르몬 장치 꺼짐: 옛과 같다 — 놓으면 떨어진다
    s = w.s
    assert s.hum_p[human.HU_HORM0] == 0.0
    _hold(w)
    s.act[0, ACT_CARRY] = -1.0
    k.carry(6, s, w.fp, w.ip)
    assert s.hm_hold[0] == 0 and s.hm_by[2] == 0


def _contact_rate(w, weak, steps=400):
    s = w.s
    n = s.x.shape[0]
    sick = np.zeros(n, dtype=np.float32)
    imm = np.zeros(n, dtype=np.float32)
    sick[0] = 1.0                            # 0이 앓는다 · 1이 곁에 있다
    hit = 0
    for t in range(steps):
        new = np.zeros(n, dtype=np.bool_)
        E._contact(t, int(w.ip[k.Q_SEED]), s.hum_p, w.fp, w.ip, s.alive, s.ids, s.x, s.y, s.energy, sick, imm, s.a_start, s.a_items, new, weak)
        hit += int(new[1])
        assert not new[2]                    # 멀리 있는 개체는 안 옮는다
    return hit / steps


def test_contact_infection_scales_with_weakness():
    w = setup("ext", hum_disease=True, hum_beta=0.2, hum_hunger_weak=0.0)
    s = w.s
    s.x[1], s.y[1] = 50.5, 50.0
    regrid(w)
    n = s.x.shape[0]
    r1 = _contact_rate(w, np.ones(n))
    r2 = _contact_rate(w, np.full(n, 2.0))
    assert 0.12 < r1 < 0.28 and 0.30 < r2 < 0.50 and r2 > 1.5 * r1


def test_immune_weakness_comes_from_slow_stress_when_hormones_on():
    w = setup("ext", hum_horm_enabled=True, hum_cort_immune=0.3)
    s = w.s
    f = H.immune_factor(s, s.hum_p)
    st = H.slow_stress(s)
    assert np.allclose(2.0 - f, 1.0 + 0.3 * st) and ((2.0 - f) >= 1.0).all()
