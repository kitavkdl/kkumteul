"""인간 재료 — 몸(hum-body) 시험: 자람 · 번식 창 · 노화 · 근육 · 부상 · 저장 상한 · 뇌 입력 · 통계.

꺼짐 = 옛과 같음은 박아 둔 해시 시험들이 맡는다. 여기서는 켠 장치가 식대로 움직이는지 · 장부 · 이어 돌리기를 본다.

    python3 -m pytest -q tests/test_human_body.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_harsh import _place  # noqa: E402
from test_norm import hand_world  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import body as bd  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import human, human_body as hb  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng  # noqa: E402
from kkumteul.world import World  # noqa: E402

ALL = dict(human_enabled=True, hum_growth=True, hum_growth_store=True, hum_fertile=True, hum_senesce=True, hum_muscle=True, hum_wound=True)


def cfg_of(*pre, **kw):
    return small("stage4", "conflict", *pre, **kw)


def hu_of(**kw):
    """hum_p만 필요한 시험용(켠 상태)."""
    return human.pack_human_params(cfg_of(**{"human_enabled": True, **kw}))


def spy(cfg=None):
    return (cfg or cfg_of()).max_age / 85.0


# ---- 배치 · 설정 ----
def test_layout_config_rng():
    names = [f[0] for f in k.AGENT_FIELDS]
    info = {f[0]: f for f in k.AGENT_FIELDS}
    assert info["hm_scar"][1] == np.float32 and info["hm_scar"][3] is True and k.HASH_DEFAULTS["hm_scar"] == 0 and "hm_scar" in k.SAVED_FIELDS
    assert info["hm_cap"][1] == np.float64 and info["hm_cap"][3] is False and k.UNSAVED_DEFAULTS["hm_cap"] == 1.0
    assert names.index("hm_scar") < names.index("b2") and names.index("hm_cap") < names.index("b2g")
    assert "hm_btot" in k.OTHER_SCRATCH
    w = World(cfg_of())
    assert (w.s.hm_cap == 1.0).all() and (w.s.hm_scar == 0).all() and w.s.hm_btot.shape == (hb.N_BTOT,)
    # 구간: 몸 10 ~ 39 안에서만
    assert hb.HU_SW == human.HU_BODY0 and max(hb.HU_SEN_DOUBLING_Y, hb.HU_SEN_FLOOR) < human.HU_BODY_END
    assert (rng.S_HUM_FERT, rng.S_HUM_SEN, rng.S_HUM_BODY_SPARE_1, rng.S_HUM_BODY_SPARE_2) == (62, 63, 64, 65)
    # 기본은 모두 꺼짐 · 켜도 hum_p의 몸 구간 밖은 안 건드린다
    c = cfg_of()
    assert not any((c.hum_growth, c.hum_growth_store, c.hum_fertile, c.hum_senesce, c.hum_muscle, c.hum_wound)) and c.hum_sen_h0 == 0.0
    p = hu_of(**{k_: v for k_, v in ALL.items() if k_ != "human_enabled"})
    assert int(p[hb.HU_SW]) == 63 and p[hb.HU_SPY] == pytest.approx(spy())
    assert not p[human.HU_REPRO0:human.HU_ENV0].any() and not p[6:human.HU_WALK_EXP].any()      # 번식 · 호르몬 구간은 그대로 0(환경 구간부터는 그 가지가 설정값으로 채운다)
    assert human.HU_WALK_EXP == human.HU_BODY0 - 1 and p[human.HU_WALK_EXP] == 1.0             # 뼈대 예비 칸 9 = 걷는 힘 지수(기본 1 = 옛 식)


def test_config_checks():
    for kw in (dict(hum_m0=0.0), dict(hum_brn_peak_y=20.0), dict(hum_puberty_y=40.0), dict(hum_sen_h0=-1.0), dict(hum_growth_store=True),
               dict(hum_wound_spd=1.5), dict(hum_sen_floor=0.0), dict(hum_musc_T_half=0.0), dict(hum_menopause_y=30.0)):
        with pytest.raises(ValueError):
            cfg_of(**kw)
    cfg_of(hum_growth=True, hum_growth_store=True)


# ---- 순수 함수 ----
def test_body_size_and_brain_curve_and_share():
    hu = hu_of(hum_growth=True)
    y = spy()
    assert hb.body_size(0.0, hu) == pytest.approx(0.06)
    assert hb.body_size(9.0 * y, hu) == pytest.approx(0.06 + 0.94 * 0.5)
    assert hb.body_size(18.0 * y, hu) == 1.0 and hb.body_size(60.0 * y, hu) == 1.0
    assert hb.brain_curve(0.0, hu) == pytest.approx(0.3) and hb.brain_curve(4.5 * y, hu) == pytest.approx(1.87)
    assert hb.brain_curve(18.0 * y, hu) == pytest.approx(1.0) and hb.brain_curve(40.0 * y, hu) == 1.0
    assert 0.3 < hb.brain_curve(2.0 * y, hu) < 1.87
    # 어른 뇌 몫 20%(뇌 = 0.25 × 어른 뇌 뺀 대사)일 때: 4.5년 60 ~ 70% · 갓난 50 ~ 60% (Kuzawa 2014)
    def share(age):
        brain = 0.25 * hb.brain_curve(age, hu)
        rest = 1.0 * hb.body_size(age, hu) ** 1.0
        return brain / (brain + rest)
    assert share(40.0 * y) == pytest.approx(0.2)
    assert 0.60 <= share(4.5 * y) <= 0.70 and 0.50 <= share(0.0) <= 0.60


def test_senescence_and_fertility_curves():
    hu = hu_of(hum_senesce=True, hum_fertile=True)
    y = spy()
    assert hb.senescence(39.0 * y, hu) == 1.0 and hb.senescence(40.0 * y, hu) == 1.0
    assert hb.senescence(50.0 * y, hu) == pytest.approx(0.875) and hb.senescence(70.0 * y, hu) == pytest.approx(0.625)
    assert hb.senescence(80.0 * y, hu) == pytest.approx(0.325) and hb.senescence(85.0 * y, hu) == pytest.approx(0.2)    # 바닥
    assert hb.senescence(10.0 * y, hu_of()) == 1.0 and hb.senescence(80.0 * y, hu_of(hum_fertile=True)) == 1.0           # 꺼짐 = 1
    assert hb.fertility(13.9 * y, 1, hu) == 0.0 and hb.fertility(14.0 * y, 1, hu) == 1.0 and hb.fertility(32.0 * y, 0, hu) == 1.0
    assert hb.fertility(39.5 * y, 1, hu) == pytest.approx(7.5 / 15.0) and hb.fertility(47.0 * y, 1, hu) == 0.0 and hb.fertility(70.0 * y, 0, hu) == 0.0
    assert hb.fertility(13.0 * y, 2, hu) == 0.0 and hb.fertility(14.0 * y, 2, hu) == 1.0 and hb.fertility(80.0 * y, 2, hu) == 1.0     # 수컷은 평생
    assert hb.fertility(0.0, 1, hu_of()) == 1.0                                                                          # 꺼짐 = 1(옛 동작)
    off = hu_of(hum_fertile=True)
    off[human.HU_ON] = 0.0
    assert hb.fertility(0.0, 1, off) == 1.0                                                                              # human_enabled가 꺼져도 1
    # 사춘기 불임기(hum_subfec_y > 0): 초경 뒤 그 기간에 lo → 1로 곧게 · 수컷은 그대로 · 0이면 계단(위)
    sub = hu_of(hum_fertile=True, hum_subfec_y=5.0, hum_subfec_lo=0.15)
    assert (hb.HU_SUBFEC_Y, hb.HU_SUBFEC_LO) == (160, 161) and hu[hb.HU_SUBFEC_Y] == 0.0
    assert hb.fertility(13.9 * y, 1, sub) == 0.0 and hb.fertility(14.0 * y, 1, sub) == pytest.approx(0.15)
    assert hb.fertility(16.5 * y, 1, sub) == pytest.approx(0.575) and hb.fertility(19.0 * y, 0, sub) == 1.0 and hb.fertility(25.0 * y, 1, sub) == 1.0
    assert hb.fertility(14.0 * y, 2, sub) == 1.0 and hb.fertility(39.5 * y, 1, sub) == pytest.approx(0.5)
    with pytest.raises(ValueError):
        cfg_of(hum_subfec_y=-1.0)
    with pytest.raises(ValueError):
        cfg_of(hum_subfec_lo=0.0)


# ---- 스텝 머리: 곱 칸 ----
def _head(w, **kw):
    s = w.s
    human.reset_mults(s, s.hum_p)
    hb.step(0, s, s.hum_p, w.fp, w.ip)


def test_head_growth_mults_by_age_and_store():
    w = World(cfg_of(human_enabled=True, hum_growth=True, hum_growth_store=True))
    s = w.s
    a = np.flatnonzero(s.alive)[:6]
    y = spy(w.cfg)
    s.age[a] = (np.array([0.0, 2.0, 4.5, 9.0, 18.0, 30.0]) * y).astype(np.int32)
    _head(w)
    m = np.array([hb.body_size(float(s.age[i]), s.hum_p) for i in a])
    g = np.array([hb.brain_curve(float(s.age[i]), s.hum_p) for i in a])
    assert np.allclose(s.hm_met[a], m) and np.allclose(s.hm_frc[a], m) and np.allclose(s.hm_brn[a], g)
    assert (s.hm_spd[a] == 1.0).all()                                                    # 속도는 건드리지 않는다
    assert np.allclose(s.hm_cap[a], np.maximum(m, 0.15))
    assert s.hm_met[a][-1] == 1.0 and s.hm_brn[a][-1] == 1.0                             # 어른은 1
    # 저장 상한을 끄면 1로 되돌아온다
    w.set_config(cfg_of(human_enabled=True, hum_growth=True))
    assert (s.hm_cap == 1.0).all()
    _head(w)
    assert (s.hm_cap == 1.0).all()


def test_move_cost_follows_force_mult():
    """이동 값은 몸 크기에 비례한다: 갓난이(몸 크기 0.06)는 같은 추력 명령에 어른의 6%만 낸다. 근육 · 노화 · 상처는 값을 안 줄인다. 자람이 꺼져 있으면 곱이 1."""
    w = hand_world(human_enabled=True, hum_growth=True, hum_wound=True, hum_senesce=True)
    w.s.hm_wound[5] = 0.8                                           # 다친 어른도 이동 값은 그대로
    s = w.s
    ages = (np.array([0.0, 0.5, 2.0, 9.0, 30.0, 30.0, 30.0, 30.0]) * spy(w.cfg)).astype(np.int32)

    def spend(thrust):
        s.age[:] = ages
        s.energy[:] = 1.0
        s.vx[:] = 0.0
        s.vy[:] = 0.0
        s.act[:] = 0
        s.act[:, cfgmod.ACT_THRUST] = thrust
        _head(w)
        e0 = s.energy.astype(np.float64).copy()
        k.move(s, w.fp, w.ip)
        return e0 - s.energy.astype(np.float64)

    d = spend(1.0) - spend(0.0)
    m = np.array([hb.body_size(float(a), s.hum_p) for a in ages])
    assert np.allclose(d, w.cfg.thrust_cost * m, rtol=1e-3, atol=2e-6)
    assert d[0] < 0.1 * d[-1] and d[-1] == pytest.approx(w.cfg.thrust_cost, rel=1e-3) and d[5] == pytest.approx(d[-1], rel=1e-3)
    assert s.hm_frc[5] < 0.7 * s.hm_frc[-1]                         # 힘은 상처로 줄었다
    w2 = hand_world()                                               # 인간 재료 끔: 옛 값 그대로
    w2.s.age[:] = 0
    w2.s.act[:, cfgmod.ACT_THRUST] = 1.0
    e0 = w2.s.energy.astype(np.float64).copy()
    k.move(w2.s, w2.fp, w2.ip)
    w3 = hand_world()
    w3.s.age[:] = 0
    e1 = w3.s.energy.astype(np.float64).copy()
    k.move(w3.s, w3.fp, w3.ip)
    assert np.allclose((e0 - w2.s.energy) - (e1 - w3.s.energy), w2.cfg.thrust_cost, rtol=1e-3, atol=2e-6)


def test_head_musc_wound_senesce_mults():
    w = World(cfg_of(human_enabled=True, hum_senesce=True, hum_muscle=True, hum_wound=True))
    s = w.s
    a = np.flatnonzero(s.alive)[:4]
    y = spy(w.cfg)
    s.age[a] = int(60 * y)
    s.hm_musc[a] = np.array([0.0, 0.8, 1.0, 1.5], dtype=np.float32)
    s.hm_wound[a] = np.array([0.0, 0.0, 0.5, 1.0], dtype=np.float32)
    _head(w)
    sen = hb.senescence(float(s.age[a[0]]), s.hum_p)
    assert s.hm_musc[a[0]] == 1.0                                                        # 0 = 아직 안 정함 → 1.0
    mu = np.array([1.0, 0.8, 1.0, 1.5])
    wd = np.array([0.0, 0.0, 0.5, 1.0])
    assert np.allclose(s.hm_frc[a], mu * sen * (1.0 - 0.5 * wd), rtol=1e-6)
    assert np.allclose(s.hm_met[a], (1.0 + 0.25 * (mu - 1.0)) * (1.0 + 0.2 * wd), rtol=1e-6)
    assert np.allclose(s.hm_spd[a], 1.0 - 0.5 * wd, rtol=1e-6)
    assert (s.hm_brn[a] == 1.0).all()


# ---- 스텝 끝: 근육 ----
def _tail(w, t=0):
    hb.tail(t, w.s, w.s.hum_p, w.fp, w.ip)


def test_musc_equilibrium_male_female_ratio_and_starve():
    w = World(cfg_of(human_enabled=True, hum_muscle=True, init_agents=40, max_agents=60))
    s = w.s
    a = np.flatnonzero(s.alive)
    m, f, st = a[:10], a[10:20], a[20:30]
    s.hm_T[m] = 1.0
    s.hm_T[f] = 0.07
    s.hm_T[st] = 0.07
    s.energy[:] = w.cfg.e_max
    s.energy[st] = 0.1 * w.cfg.e_max                                                     # 굶음(< 0.15 e_max)
    s.act[:, cfgmod.ACT_THRUST] = 0.4
    s.act[:, cfgmod.ACT_ATTACK] = 0.0
    s.hit_t[:] = -1
    for t in range(1500):
        _tail(w, t)
        s.energy[st] = 0.1 * w.cfg.e_max
    ratio = float(s.hm_musc[m].mean() / s.hm_musc[f].mean())
    assert 1.45 <= ratio <= 1.65                                                         # 근육량 남/여 1.57배(Janssen 2000)
    assert float(s.hm_musc[st].mean()) == pytest.approx(0.7 * float(s.hm_musc[f].mean()), rel=1e-3)
    # 쓰임이 많을수록 평형이 높다(암컷 T 0.07 · 쓰임 1 → 목표 (0.8 + 0.5) × (1 + 0.7 sat))
    s.act[:, cfgmod.ACT_THRUST] = 1.0
    s.act[:, cfgmod.ACT_ATTACK] = 1.0
    s.energy[:] = w.cfg.e_max
    low = float(s.hm_musc[f].mean())
    for t in range(1500):
        _tail(w, t)
    assert float(s.hm_musc[f].mean()) > 1.2 * low


def test_musc_follows_target_with_time_constant():
    w = World(cfg_of(human_enabled=True, hum_muscle=True))
    s = w.s
    a = np.flatnonzero(s.alive)[:2]
    s.hm_musc[a] = 1.0
    s.hm_T[a] = 0.0
    s.act[:, cfgmod.ACT_THRUST] = 0.0
    s.act[:, cfgmod.ACT_ATTACK] = 0.0
    s.energy[:] = w.cfg.e_max
    _tail(w)
    tau = 0.5 * spy(w.cfg)
    assert float(s.hm_musc[a[0]]) == pytest.approx(1.0 + (0.8 - 1.0) / tau, rel=1e-5)   # 목표 = lo = 0.8(쓰임 0 · T 0)


# ---- 스텝 끝: 상처 ----
def test_wound_gain_heal_scar_and_effects():
    w = World(cfg_of(human_enabled=True, hum_wound=True))
    s = w.s
    a = np.flatnonzero(s.alive)[:3]
    emax = w.cfg.e_max
    t = 5
    s.hit_t[:] = -1
    s.hit_t[a[0]] = t
    s.hit_amt[a[0]] = 0.1 * emax                                                        # 0.2 쌓임
    s.hit_t[a[1]] = t - 1                                                               # 지난 스텝 일 — 안 센다
    s.hit_amt[a[1]] = emax
    s.hit_t[a[2]] = t
    s.hit_amt[a[2]] = 0.4 * emax                                                        # 0.8 쌓임 → 큰 상처(0.5 넘음)
    s.energy[:] = emax
    _tail(w, t)
    heal = 1.0 / (0.25 * spy(w.cfg))
    assert float(s.hm_wound[a[0]]) == pytest.approx(0.2 - heal, rel=1e-5)
    assert float(s.hm_wound[a[1]]) == 0.0
    assert float(s.hm_scar[a[2]]) == pytest.approx(0.1 * 0.8, rel=1e-5) and float(s.hm_wound[a[2]]) == pytest.approx(0.8 - heal, rel=1e-5)
    assert float(s.hm_scar[a[0]]) == 0.0
    # 오래 두면 작은 상처는 0, 큰 상처는 흉터 바닥에서 멈춘다
    s.hit_t[:] = -1
    for i in range(400):
        _tail(w, t + 1 + i)
    assert float(s.hm_wound[a[0]]) == 0.0 and float(s.hm_wound[a[2]]) == pytest.approx(0.08, rel=1e-5)
    # 앓는 동안은 낫는 속도 절반 · 한 번에 1 넘게는 안 쌓임
    s.hm_wound[a[0]] = 0.5
    s.hm_scar[a[0]] = 0.0
    s.hm_sick[a[0]] = 1.0
    s.hm_wound[a[1]] = 0.5
    _tail(w, 1000)
    assert float(s.hm_wound[a[0]]) == pytest.approx(0.5 - heal / 2, rel=1e-5) and float(s.hm_wound[a[1]]) == pytest.approx(0.5 - heal, rel=1e-5)
    s.hit_t[a[1]] = 1001
    s.hit_amt[a[1]] = 10.0 * emax
    _tail(w, 1001)
    assert float(s.hm_wound[a[1]]) <= 1.0


# ---- 노화: 직접 사망(스위치) ----
def test_senescence_direct_death_is_off_by_default_and_counts():
    n = 400
    off = World(cfg_of(human_enabled=True, hum_senesce=True, init_agents=n, max_agents=n + 20))
    y = spy(off.cfg)
    off.s.age[:] = int(45 * y)
    before = off.s.age.copy()
    _tail(off)
    assert (off.s.age == before).all() and off.s.hm_btot[hb.BT_SEN_KILL] == 0
    on = World(cfg_of(human_enabled=True, hum_senesce=True, hum_sen_h0=0.05, init_agents=n, max_agents=n + 20))
    on.s.age[:] = int(40 * y)                                                           # h = h0 × 2^0 = 0.05
    _tail(on, 3)
    killed = int((on.s.age >= on.cfg.max_age).sum())
    assert killed == int(on.s.hm_btot[hb.BT_SEN_KILL])
    assert abs(killed - 0.05 * n) <= 4.0 * np.sqrt(0.05 * 0.95 * n)                      # 이항 4σ
    on2 = World(cfg_of(human_enabled=True, hum_senesce=True, hum_sen_h0=0.05, init_agents=n, max_agents=n + 20))
    on2.s.age[:] = int(40 * y)
    _tail(on2, 3)
    assert (on.s.age == on2.s.age).all()                                                # 상태 없는 난수 — 같은 입력 같은 결과
    # 나이가 8.1년 들 때마다 위험 두 배
    on3 = World(cfg_of(human_enabled=True, hum_senesce=True, hum_sen_h0=0.05, init_agents=n, max_agents=n + 20))
    on3.s.age[:] = int((40 + 8.1) * y)
    _tail(on3, 3)
    assert int(on3.s.hm_btot[hb.BT_SEN_KILL]) > killed
    # 스텝 안에서 실제로 죽는다(늙어 죽음 기록)
    w = World(cfg_of(human_enabled=True, hum_senesce=True, hum_sen_h0=1.0, init_agents=60, max_agents=80))
    w.s.age[:] = int(40 * y)
    d0 = int(w.s.counters[k.C_DEATH_AGE])
    w.step()
    assert int(w.s.counters[k.C_DEATH_AGE]) - d0 == int(w.s.hm_btot[hb.BT_SEN_KILL]) > 0


# ---- 번식 창 ----
def _eligible_world(**kw):
    w = World(cfg_of(human_enabled=True, hum_fertile=True, repro_min_age=10, init_agents=100, max_agents=400, **kw))
    s = w.s
    s.energy[:] = w.cfg.e_max
    s.birth_step[:] = -1
    s.act[:, cfgmod.ACT_REPRO] = 1.0                                                     # 뇌가 번식 출력을 낸다
    return w


def _births_at(age_y, **kw):
    w = _eligible_world(**kw)
    w.s.age[:] = int(age_y * spy(w.cfg))
    return k.process_births(5, w.s, w.fp, w.ip)


def test_fertile_window_gates_births():
    assert _births_at(5.0) == 0 and _births_at(13.0) == 0                                # 사춘기 앞
    assert _births_at(20.0) > 80                                                         # 한창(전부 번식 문턱)
    assert _births_at(48.0) == 0 and _births_at(70.0) == 0                               # 폐경 뒤
    mid = _births_at(39.5)                                                               # f = 0.5
    assert 25 < mid < 75
    w = World(cfg_of(repro_min_age=10, init_agents=100, max_agents=400))                 # 꺼짐: 옛 동작
    w.s.energy[:] = w.cfg.e_max
    w.s.birth_step[:] = -1
    w.s.act[:, cfgmod.ACT_REPRO] = 1.0
    w.s.age[:] = int(5 * spy(w.cfg))
    assert k.process_births(5, w.s, w.fp, w.ip) > 80


def test_sex_males_before_puberty_cannot_sire_and_females_by_sex():
    def run(fertile):
        w = World(cfg_of("brain2", sex_enabled=True, human_enabled=fertile, hum_fertile=fertile, repro_min_age=10, init_agents=100, max_agents=400,
                         mate_range=90.0))
        s = w.s
        s.energy[:] = w.cfg.e_max
        s.birth_step[:] = -1
        s.act[:, cfgmod.ACT_REPRO] = 1.0
        y = spy(w.cfg)
        fem = s.sex == 1
        s.age[fem] = int(20 * y)
        s.age[~fem] = int(5 * y)                                                         # 수컷은 사춘기 앞
        regrid = k.build_grid
        regrid(s.x, s.y, s.alive, 1.0 / w.cfg.cell, w.cfg.grid_w, w.cfg.grid_h, s.a_start, s.a_items, s.cursor)
        return k.process_births(5, s, w.fp, w.ip)
    assert run(False) > 0 and run(True) == 0


# ---- 월드: 장부 · 이어 돌리기 ----
@pytest.mark.parametrize("pre", [(), ("brain2",)])
def test_all_on_world_runs_conserves_energy_and_resumes(pre, tmp_path):
    kw = dict(ALL, repro_min_age=int(14 * 3000 / 85), hum_sen_h0=1e-4)
    a = World(cfg_of(*pre, **kw))
    a.run(150)
    a.check_sane()
    assert rel_residual(a) < 1e-9
    assert a.s.hm_wound.any() or a.s.hm_musc.any()                                       # 장치가 실제로 상태를 남겼다
    path = ckpt.save(a, tmp_path / "ck")
    b, _ = ckpt.load(path)
    assert b.state_hash() == a.state_hash()
    a.run(100)
    b.run(100)
    assert a.state_hash() == b.state_hash() and rel_residual(a) < 1e-9
    d = a.summary()
    assert "hm_wound_mean" in d and ("hm_musc_mean" in d) and "hm_sen_deaths" in d


def test_old_checkpoint_without_scar_key():
    w = World(cfg_of())
    w.run(20)
    arrays = {n: v for n, v in w.state_arrays().items() if n != "hm_scar"}
    w2 = World(cfg_of(), populate=False)
    w2.load_arrays(arrays)
    assert (w2.s.hm_scar == 0).all() and w2.state_hash() == w.state_hash()


def test_switches_off_equal_plain_and_flags_alone_do_nothing():
    plain = World(cfg_of())
    plain.run(120)
    empty_on = World(cfg_of(human_enabled=True))                                        # 켠 빈 몸 = 꺼짐
    empty_on.run(120)
    flags_only = World(cfg_of(hum_growth=True, hum_growth_store=True, hum_fertile=True, hum_senesce=True, hum_muscle=True, hum_wound=True,
                              hum_sen_h0=0.5))                                          # human_enabled가 꺼져 있으면 하위 스위치는 아무 일도 안 한다
    flags_only.run(120)
    assert plain.state_hash() == empty_on.state_hash() == flags_only.state_hash()
    assert plain.summary().keys() == empty_on.summary().keys()


def test_stats_sex_split():
    w = World(cfg_of("brain2", sex_enabled=True, human_enabled=True, hum_muscle=True, hum_wound=True, hum_senesce=True))
    w.run(30)
    d = w.summary()
    assert "hm_musc_f" in d and "hm_musc_m" in d and "hm_wound_mean" in d and d["hm_sen_deaths"] == 0 and "hm_musc_mean" not in d


# ---- 저장 상한 ----
def test_store_cap_stops_eating_in_eat_and_bush():
    w = World(small("stage4", "conflict", human_enabled=True, init_agents=1, min_agents=0, food_inflow=0.0))
    s, cfg = w.s, w.cfg
    for cap, eaten in ((1.0, True), (0.25, False)):
        s.f_alive[:] = False
        s.energy[0] = 3.0                                                               # e_max 8 → 상한 곱 0.25이면 2.0 < 3.0
        s.hm_cap[0] = cap
        j = _place(w, e=1.0, x=float(s.x[0]), y=float(s.y[0]))
        k.build_grid(s.fx, s.fy, s.f_alive, 1.0 / cfg.cell, cfg.grid_w, cfg.grid_h, s.f_start, s.f_items, s.cursor)
        k.eat(w.step_no, s, w.fp, w.ip)
        assert bool(s.f_alive[j]) is (not eaten)
        assert (float(s.energy[0]) > 3.0) is eaten


# ---- 뇌 입력 빈칸 ----
def test_injury_input_filled_in_body_block():
    w = World(small("stage4", "conflict", "brain2", human_enabled=True, hum_wound=True))
    s = w.s
    in0 = int(s.body_p[bd.BP_IN0])
    a = np.flatnonzero(s.alive)[:5]
    s.hm_wound[a] = np.array([0.1, 0.3, 0.5, 0.8, 1.0], dtype=np.float32)
    keep = s.hm_wound.copy()
    w.step()
    assert np.allclose(s.obs[a, in0 + cfgmod.BIN_INJURY], keep[a], atol=1e-6)
    off = World(small("stage4", "conflict", "brain2", human_enabled=True))               # 상처 장치가 꺼져 있으면 빈칸 그대로 0
    off.s.hm_wound[np.flatnonzero(off.s.alive)[:5]] = 0.7
    off.step()
    assert (off.s.obs[:, in0 + cfgmod.BIN_INJURY] == 0.0).all()
    assert s.obs.shape == off.s.obs.shape


# ---- 맞음 → 상처(공격 커널 → 스텝 끝) ----
def test_attack_hit_becomes_wound_at_step_end():
    from test_norm import put, regrid
    from kkumteul import stages as st
    w = hand_world(human_enabled=True, hum_wound=True, hum_wound_gain=20.0)
    put(w, 0, 100.0, 100.0)
    put(w, 4, 101.5, 100.0)
    regrid(w)
    w.s.energy[:] = 1.0
    w.s.act[:] = 0
    w.s.act[0, cfgmod.ACT_ATTACK] = 1.0
    st.attack(1, w.s, w.fs, w.isp)
    lost = 1.0 - float(w.s.energy[4])
    assert lost > 0.0 and w.s.hit_t[4] == 1
    w.s.energy[:] = 4.0                                                                  # 굶는 몸이 아니게(낫는 속도 절반 규칙을 피한다)
    hb.tail(1, w.s, w.s.hum_p, w.fp, w.ip)
    heal = 1.0 / (0.25 * spy(w.cfg))
    assert float(w.s.hm_wound[4]) == pytest.approx(min(1.0, 20.0 * lost / w.cfg.e_max) - heal, rel=1e-4)
    assert float(w.s.hm_wound[0]) == 0.0


def test_walk_exp_softens_thrust_only():
    """걷는 힘 지수(hum_walk_exp): 추력 = 명령 × 힘 곱^지수. 1(기본) = 옛 식과 비트까지 같다 · 1/6이면 힘 곱이 작은 아이도 어른에 가깝게 걷는다.
    힘 곱 자체(치기 피해가 읽는 값)와 이동 값은 그대로다."""
    def go(**kw):
        w = hand_world(human_enabled=True, hum_growth=True, hum_wound=True, **kw)
        s = w.s
        s.hm_wound[5] = 0.8
        s.age[:] = (np.array([0.5, 2.0, 5.0, 9.0, 30.0, 30.0, 30.0, 30.0]) * spy(w.cfg)).astype(np.int32)
        s.energy[:] = 1.0
        s.vx[:] = 0.0
        s.vy[:] = 0.0
        s.act[:] = 0
        s.act[:, cfgmod.ACT_THRUST] = 0.1
        _head(w)
        e0 = s.energy.astype(np.float64).copy()
        k.move(s, w.fp, w.ip)
        return np.hypot(s.vx, s.vy).astype(np.float64), s.hm_frc.astype(np.float64).copy(), e0 - s.energy.astype(np.float64)

    v1, f1, d1 = go()
    v0, f0, d0 = go(hum_walk_exp=1.0)
    assert Config_default_walk_exp() == 1.0 and np.array_equal(v1, v0) and np.array_equal(d1, d0)
    assert np.allclose(v1 / v1[-1], f1 / f1[-1], rtol=1e-4)                     # 옛 식: 걷는 빠르기 ∝ 힘 곱
    x = 1.0 / 6.0
    v6, f6, d6 = go(hum_walk_exp=x)
    assert np.array_equal(f6, f1) and np.array_equal(d6, d1)                    # 힘 곱 · 이동 값은 그대로
    assert np.allclose(v6 / v6[-1], (f1 / f1[-1]) ** x, rtol=1e-4)              # 걷는 빠르기 ∝ 힘 곱^(1/6)
    assert v6[2] / v6[-1] > 0.75 > v1[2] / v1[-1]                               # 5세: 어른의 0.8배쯤(사람 0.82 — Voss 2020) · 옛 식은 그 아래
    assert v6[5] / v6[-1] > 0.85 > v1[5] / v1[-1]                               # 다친 어른도 조금만 느리다
    for bad in (0.0, -0.5, 1.5):
        with pytest.raises(ValueError):
            cfg_of(human_enabled=True, hum_walk_exp=bad)


def Config_default_walk_exp():
    return cfgmod.Config().hum_walk_exp
