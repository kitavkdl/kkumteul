"""인간 재료 가지 사이의 이음(합칠 때 이은 자리) 시험.

- 쥐기 반사(호르몬 M) × 안김(번식): 갓난이는 든 쪽이 놓거나 크게 다쳐도 r = 1 − 나이 ÷ 반사 스텝의 확률로 붙어 있다. 호르몬 장치가 꺼져 있으면 옛과 같다(난수 없음).
- 면역(호르몬 L) × 전염(환경 Q): 받는 쪽 약함 weak가 옮을 확률에 곱해진다. 호르몬 장치가 켜지면 weak = 2 − immune_factor.
- 뇌 값 곱 hm_brn이 배움 값(taste_gene · soc)에도 닿고 뇌 몫 재기(hm_tot)에 든다.
- 노화(몸 D) × 전염(환경 Q): 받는 쪽 약함 × (2 − sen(나이)). 노화 스위치가 꺼져 있으면 그대로.
- 영양(환경 I) × 상처 낫기(몸 H): 낫는 속도 × (1 − 영양 모자람 정도) — 바닥나면 멈춘다.
- 사망 원인 몫(세계): 병 · 영양 바닥으로 죽은 수를 굶음 칸에서 덜어 dshare_sick · dshare_nutri로.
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
        E._contact(t, int(w.ip[k.Q_SEED]), s.hum_p, w.fp, w.ip, s.alive, s.ids, s.x, s.y, s.energy, sick, imm, s.a_start, s.a_items, new, weak, s.age)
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


# ---- 몸 가지를 합친 뒤의 이음 셋 ----
def test_old_age_raises_contact_weakness_only_when_senescence_on():
    from kkumteul import human_body as B
    w = setup("ext", hum_senesce=True)
    s = w.s
    spy = w.cfg.max_age / 85.0
    s.age[0], s.age[1] = int(30 * spy), int(60 * spy)
    weak = np.ones(s.x.shape[0])
    B.weaken_by_age(s.alive, s.age, s.hum_p, weak)
    sen = B.senescence(s.age[1], s.hum_p)
    assert weak[0] == 1.0 and 0.5 < sen < 0.9 and abs(weak[1] - (2.0 - sen)) < 1e-12        # 40세 앞은 그대로 · 60세는 2 − sen
    assert weak[3] == 1.0                                                                  # 죽은 칸은 안 건드린다
    w2 = setup("ext")                                                                      # 노화 스위치 꺼짐 → 그대로
    w2.s.age[1] = int(60 * spy)
    weak2 = np.ones(w2.s.x.shape[0])
    B.weaken_by_age(w2.s.alive, w2.s.age, w2.s.hum_p, weak2)
    assert (weak2 == 1.0).all()


def test_old_age_weakness_reaches_contact_step():
    """환경 단계가 실제로 곱하는지: 노화가 켜진 세계에서 늙은 받는 쪽이 젊은 받는 쪽보다 자주 옮는다(같은 자리 · 같은 난수 줄기)."""
    def rate(age_y, **kw):
        w = setup("ext", hum_disease=True, hum_beta=0.2, hum_hunger_weak=0.0, hum_reservoir=0.0, **kw)
        s = w.s
        spy = w.cfg.max_age / 85.0
        s.x[1], s.y[1] = 50.5, 50.0
        s.age[1] = int(age_y * spy)
        regrid(w)
        hit = 0
        for t in range(400):
            s.hm_sick[:] = 0.0
            s.hm_imm[:] = 0.0
            s.hm_sick[0] = 1.0
            E.step(t, s, s.hum_p, w.fp, w.ip)
            hit += int(s.hm_sick[1] > 0.0)
        return hit / 400.0
    young, old, old_off = rate(30, hum_senesce=True), rate(80, hum_senesce=True), rate(80)
    assert old > 1.3 * young and abs(old_off - young) < 0.08, (young, old, old_off)


def test_nutrient_shortage_slows_and_stops_wound_healing():
    from test_human_body import cfg_of, spy as spy_of
    from kkumteul import human_body as B
    from kkumteul.world import World
    w = World(cfg_of(human_enabled=True, hum_wound=True, hum_nutri=True))
    s = w.s
    a = np.flatnonzero(s.alive)[:3]
    low = float(s.hum_p[E.HU_NUT_LOW])
    s.hit_t[:] = -1
    s.energy[:] = w.cfg.e_max
    s.hm_sick[:] = 0.0
    s.hm_wound[a] = 0.5
    s.hm_nut[:] = 0.0                                   # 가득
    s.hm_nut[a[1], 1] = -1.0                            # 한쪽이 바닥 → 안 낫는다
    s.hm_nut[a[2], 0] = -1.0 + 0.5 * low                # 문턱의 절반 → 모자람 0.5 → 절반 속도
    B.tail(5, s, s.hum_p, w.fp, w.ip)
    heal = 1.0 / (w.cfg.hum_wound_heal_y * spy_of(w.cfg))
    assert abs(float(s.hm_wound[a[0]]) - (0.5 - heal)) < 1e-6
    assert float(s.hm_wound[a[1]]) == 0.5
    assert abs(float(s.hm_wound[a[2]]) - (0.5 - 0.5 * heal)) < 1e-6
    # 영양소 장치가 꺼진 세계는 저장고 값이 어떻든 옛 속도
    w2 = World(cfg_of(human_enabled=True, hum_wound=True))
    s2 = w2.s
    b = np.flatnonzero(s2.alive)[:1]
    s2.hit_t[:] = -1
    s2.energy[:] = w2.cfg.e_max
    s2.hm_wound[b] = 0.5
    s2.hm_nut[b] = -1.0
    B.tail(5, s2, s2.hum_p, w2.fp, w2.ip)
    assert abs(float(s2.hm_wound[b[0]]) - (0.5 - heal)) < 1e-6


def test_death_shares_split_sick_and_nutrient_from_starve():
    from test_human_body import cfg_of
    from kkumteul import human_world as HW
    from kkumteul.human_eat import DN_NUT_DEATH, DN_SICK_DEATH
    from kkumteul.world import World
    w = World(cfg_of(human_enabled=True, hum_life_stat=True, hum_disease=True, hum_nutri=True))
    HW.life_stats(w)                                    # 창을 끊는다
    c = w.s.counters
    c[k.C_DEATH_STARVE] += 10
    c[k.C_DEATH_AGE] += 10
    w.s.hm_dn[DN_SICK_DEATH] += 3.0
    w.s.hm_dn[DN_NUT_DEATH] += 2.0
    out = HW.life_stats(w)
    assert abs(out["dshare_sick"] - 0.15) < 1e-12 and abs(out["dshare_nutri"] - 0.10) < 1e-12
    assert abs(out["dshare_starve"] - 0.25) < 1e-12 and abs(out["dshare_age"] - 0.5) < 1e-12
    assert abs(sum(v for kk, v in out.items() if kk.startswith("dshare_")) - 1.0) < 1e-12
    assert "dshare_sick" not in HW.life_stats(w)        # 새 죽음이 없는 창은 몫을 안 낸다
