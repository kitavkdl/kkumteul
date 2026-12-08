"""인간 재료 — 환경(hum-env) 시험: 낮밤 · 체온 · 질병 · 영양소.

꺼짐 = 옛과 같음 · 장치마다 식대로(빛 주기 · 기온 → hm_met · 전염 · 면역 · 영양 바닥) · 에너지 장부 잔차 · 이어 돌리기 · 옛 체크포인트.
박아 둔 해시 시험(test_stages · test_brain2_* …)이 꺼짐 = 옛과 같음을 따로 맡는다.

    python3 -m pytest -q tests/test_human_env.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_harsh import _place  # noqa: E402
from test_norm import hand_world, put, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2m  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import human, human_eat, human_env, rng  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

DEVICES = dict(hum_day=True, hum_temp=True, hum_disease=True, hum_nutri=True)
ZERO_T = dict(hum_T_lat=0.0, hum_T_night=0.0, hum_T_season=0.0)       # 기온 시험: 위도 · 밤 · 계절 항을 끈다


def henv(*presets, n=8, **kw):
    """손 세계(모든 칸이 산 작은 세계 · 먹이 없음) + 인간 재료 켬. kw로 장치를 고른다."""
    return hand_world(*presets, n=n, human_enabled=True, **kw)


def step_env(w, t=None):
    """world.step 없이 환경 단계만: 곱 칸을 되돌리고 격자를 새로 짓고 human_env.step."""
    s = w.s
    regrid(w)
    human.reset_mults(s, s.hum_p)
    human_env.step(w.step_no if t is None else t, s, s.hum_p, w.fp, w.ip)


def grid_food(w):
    s, c = w.s, w.cfg
    k.build_grid(s.fx, s.fy, s.f_alive, 1.0 / c.cell, c.grid_w, c.grid_h, s.f_start, s.f_items, s.cursor)


# ---- 배치 ----
def test_layout_slots_rng_and_fields():
    slots = [getattr(human_eat, n) for n in human_eat._NAMES]
    assert len(set(slots)) == len(slots) == human_eat.N_ENV_SLOTS
    assert all(100 <= v < 125 or 140 <= v < 160 for v in slots)                    # 환경 가지 몫(125 ~ 139는 세계 가지 몫)
    assert human.N_HU == 190 and (human.HU_ENV0, human.HU_ENV_END, human.HU_ENV2_0, human.HU_ENV2_END) == (100, 140, 140, 160)
    assert (rng.S_PATHOGEN, rng.S_RESERVOIR, rng.S_HUM_ENV_DEATH, rng.S_HUM_ENV_SPOIL) == (28, 29, 75, 76)
    assert rng.S_HUM_ENV_EACH == 77 and rng.S_HUM_ENV_SPARE_2 == 78 and rng.S_HUM_ENV_SPARE_3 == 79
    info = {f[0]: f for f in k.AGENT_FIELDS}
    assert info["hm_imm"][1] == np.float32 and info["hm_imm"][2] == () and info["hm_imm"][3] is True
    assert info["hm_nut"][1] == np.float32 and info["hm_nut"][2] == ("2",) and info["hm_nut"][3] is True
    for n in ("hm_imm", "hm_nut"):
        assert k.HASH_DEFAULTS[n] == 0 and n in k.SAVED_FIELDS
    names = [f[0] for f in k.AGENT_FIELDS]
    assert names.index("hm_win") < names.index("hm_imm") < names.index("b2")
    assert "hm_dn" in k.OTHER_SCRATCH and "hm_dn" not in k.SAVED_FIELDS
    assert (human_eat._KIND_CORPSE, human_eat._KIND_MEAT, human_eat._KIND_PILE, human_eat._KIND_BUSH) == (k.KIND_CORPSE, k.KIND_MEAT, k.KIND_PILE, k.KIND_BUSH)
    w = World(small("stage4", "conflict"))
    assert w.s.hm_imm.shape == (w.cfg.max_agents,) and w.s.hm_nut.shape == (w.cfg.max_agents, 2) and w.s.hm_dn.shape == (human_eat.N_DN,)
    assert (w.s.hm_imm == 0).all() and (w.s.hm_nut == 0).all()


def test_config_defaults_pack_and_checks():
    c = Config()
    assert not (c.hum_day or c.hum_temp or c.hum_disease or c.hum_nutri)
    assert (c.hum_night_frac, c.hum_night_vis, c.hum_circadian) == (0.4, 0.7, 0.3)
    assert (c.hum_tnz, c.hum_shiver, c.hum_heat) == (1.0, 1.0, 0.2)
    off = human.pack_human_params(small("stage4", "conflict", **DEVICES))
    on = human.pack_human_params(small("stage4", "conflict", human_enabled=True, **DEVICES))
    for n in ("HU_DAY_ON", "HU_TEMP_ON", "HU_DIS_ON", "HU_NUT_ON"):
        assert off[getattr(human_eat, n)] == 0.0 and on[getattr(human_eat, n)] == 1.0
    cfg = small("stage4", "conflict", human_enabled=True, **DEVICES)
    assert on[human_eat.HU_SICK_STEPS] == pytest.approx(human.years(cfg, 0.1)) and on[human_eat.HU_NUT_C_STEPS] == pytest.approx(human.years(cfg, 1.0))
    assert on[human_eat.HU_CONTACT_R2] == pytest.approx((2 * cfg.agent_radius + 0.5) ** 2)
    assert not on[human.HU_REPRO0:human.HU_ENV0].any()                             # 번식 · 호르몬 칸을 안 건드린다(몸 구간은 몸 가지가 설정값으로 채운다)
    for bad in (dict(hum_night_frac=1.0), dict(hum_night_vis=0.0), dict(hum_beta=1.5), dict(hum_sick_y=0.0), dict(hum_nut_low=0.0),
                dict(hum_sick_cfr=1.0), dict(hum_heat_spd=1.0), dict(hum_tnz=-1.0), dict(hum_nut_ref=0.0)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", **bad)


# ---- 꺼짐 = 옛과 같음 ----
@pytest.mark.parametrize("with_b2", [False, True])
def test_off_and_on_without_devices_equal_old(with_b2):
    pre = ("stage4", "conflict", "brain2") if with_b2 else ("stage4", "conflict")
    plain = World(small(*pre))
    dev_but_off = World(small(*pre, **DEVICES))                       # 장치 스위치만 켜고 human_enabled는 꺼짐
    on_no_dev = World(small(*pre, human_enabled=True))                # human_enabled만 켜고 장치는 꺼짐
    for w in (plain, dev_but_off, on_no_dev):
        w.run(200)
    h = plain.state_hash()
    assert dev_but_off.state_hash() == h and on_no_dev.state_hash() == h
    assert not on_no_dev.s.hm_dn[:5].any() and (dev_but_off.s.hm_dn == 0).all()


# ---- O. 낮밤 ----
def test_light_function_periodic_and_night_share():
    hu = human.pack_human_params(small("stage4", "conflict", human_enabled=True, hum_day=True))
    P = int(hu[human_eat.HU_DAY_PERIOD])
    L = np.array([human_env.light_at(t, hu) for t in range(P)])
    assert L[0] == 1.0 and np.allclose(L, [human_env.light_at(t + P, hu) for t in range(P)])
    assert ((0.0 <= L) & (L <= 1.0)).all() and L.min() == pytest.approx(0.0, abs=1e-6)
    assert abs((L < 0.5).mean() - 0.4) < 0.03                                   # 밤 몫 hum_night_frac
    t_dark = int(np.flatnonzero(L < 0.01)[0])
    assert human_env.melatonin_at(t_dark, hu) < 0.5 and human_env.melatonin_at(t_dark + P // 10, hu) > 0.9   # 빛이 꺼진 뒤 조금 늦게 오른다


def test_night_vision_and_light_signal():
    w = henv(hum_day=True)
    hu = w.s.hum_p
    P = int(hu[human_eat.HU_DAY_PERIOD])
    base = float(w.cfg.vision_range)
    step_env(w, t=0)
    assert w.s.hm_env[human.HE_LIGHT] == 1.0 and w.fp[k.P_VRANGE] == pytest.approx(base)
    tn = int(np.argmin([human_env.light_at(t, hu) for t in range(P)]))
    step_env(w, t=tn)                                                           # 한밤
    assert w.s.hm_env[human.HE_LIGHT] < 0.01 and w.fp[k.P_VRANGE] == pytest.approx(base * w.cfg.hum_night_vis, rel=0.01)
    w2 = henv()                                                                 # 낮밤이 꺼지면 보는 거리를 안 건드린다
    step_env(w2, t=tn)
    assert w2.fp[k.P_VRANGE] == base and w2.s.hm_env[human.HE_LIGHT] == 1.0


def test_circadian_entrains_sleep_clock_to_light():
    w = World(small("stage4", "conflict", "brain2", human_enabled=True, hum_day=True))
    gsl = int(w.s.b2_l[b2m.G_SLEEP])
    assert (w.s.b2g[w.s.alive, gsl + b2m.GS_A_C] == 0).all()                    # 기본 a_c = 0
    w.step()
    a = w.s.alive
    assert np.allclose(w.s.b2g[a, gsl + b2m.GS_A_C], w.cfg.hum_circadian)
    off = World(small("stage4", "conflict", "brain2", human_enabled=True, hum_day=True, hum_circadian=0.0))
    off.step()
    assert (off.s.b2g[off.s.alive, gsl + b2m.GS_A_C] == 0).all()                # 0이면 잠 시계를 안 건드린다


# ---- P. 체온 ----
def test_t_world_formula_season_night_anomaly():
    cfg = small("stage4", "conflict", "ext", human_enabled=True, hum_temp=True, season_enabled=True, hum_T_season=1.5, hum_T_night=0.5)
    hu = human.pack_human_params(cfg)
    P, W = cfg.season_period, cfg.winter_len
    mid_winter = P - W // 2
    assert human_env.t_world(mid_winter, hu, 1.0) == pytest.approx(-1.5, abs=0.05)   # 겨울 한가운데 가장 춥다
    assert human_env.t_world(mid_winter, hu, 0.0) == pytest.approx(human_env.t_world(mid_winter, hu, 1.0) - 0.5)   # 밤은 −hum_T_night
    assert human_env.t_world(mid_winter - P // 2, hu, 1.0) > human_env.t_world(mid_winter, hu, 1.0) + 2.5
    flat = human.pack_human_params(small("stage4", "conflict", human_enabled=True, hum_temp=True))
    assert human_env.t_world(1234, flat, 1.0) == 0.0
    y = np.array([0.0, 128.0, 256.0])
    assert np.allclose(human_env.t_agents(0.0, y, hu, 256.0), [0.5, 0.0, -0.5])           # 세로 기울기: y 큰 쪽이 춥다


@pytest.mark.parametrize("tbase,met,spd", [(-3.0, 3.0, 1.0), (-10.0, 5.0, 1.0), (0.5, 1.0, 1.0), (3.0, 1.4, 0.8)])
def test_temp_multipliers(tbase, met, spd):
    w = henv(hum_temp=True, hum_T_base=tbase, **ZERO_T)
    step_env(w)
    s = w.s
    assert np.allclose(s.hm_met[s.alive], met) and np.allclose(s.hm_spd[s.alive], spd) and (s.hm_frc == 1.0).all()
    assert s.hm_env[human.HE_TEMP] == pytest.approx(tbase)


def test_temp_replaces_winter_basal():
    kw = dict(season_enabled=True)
    plain = hand_world("ext", **kw)
    hum = henv("ext", hum_temp=True, **ZERO_T, **kw)
    cold = henv("ext", hum_temp=True, hum_T_base=-3.0, **ZERO_T, **kw)
    t0 = plain.cfg.season_period - 1                                            # 겨울 안
    for w in (plain, hum, cold):
        w.step_no = t0
        w.step()
    assert plain.s.ledger[k.L_BASAL] == pytest.approx(plain.cfg.winter_basal_mult * hum.s.ledger[k.L_BASAL], rel=1e-9)   # 사람 쪽은 열중립 곱 1
    assert cold.s.ledger[k.L_BASAL] == pytest.approx(3.0 * hum.s.ledger[k.L_BASAL], rel=1e-9)


def test_cold_tail_and_huddle_follow_temperature():
    w = henv("ext", hum_temp=True, hum_T_base=-3.0, huddle_enabled=True, season_enabled=True, **ZERO_T)
    s, hu = w.s, w.s.hum_p
    step_env(w)
    s.huddle_cut[:] = 0.2
    human_env.cold_tail(0, s, hu, w.fp, w.ip)
    assert np.allclose(s.temp_ref[:, 1], 3.0 * 0.8 - 1.0)                       # 떨림 곱 × (1 − 뭉침) − 1
    assert human_env.huddle_on(0, s, hu, w.fp, False) is True                   # 추우면 겨울 달력과 상관없이 뭉친다
    warm = henv("ext", hum_temp=True, hum_T_base=3.0, huddle_enabled=True, season_enabled=True, **ZERO_T)
    step_env(warm)
    assert human_env.huddle_on(0, warm.s, warm.s.hum_p, warm.fp, True) is False  # 더우면 겨울 달력이어도 안 뭉친다
    warm.s.huddle_cut[:] = 0.3
    human_env.huddle_fix(0, warm.s, warm.s.hum_p, warm.fp)
    assert (warm.s.huddle_cut == 0.0).all()


# ---- Q. 질병 ----
def test_contact_transmission_immunity_and_distance():
    w = henv(hum_disease=True, hum_beta=1.0)
    s = w.s
    put(w, 1, float(s.x[0]) + 1.5, float(s.y[0]))                               # 닿는 거리(2.5) 안
    put(w, 3, float(s.x[0]), float(s.y[0]) + 1.5)
    put(w, 4, float(s.x[0]) + 8.0, float(s.y[0]))                               # 닿지 않는 거리
    s.hm_sick[0] = 1.0
    s.hm_imm[3] = 1.0                                                           # 면역
    step_env(w, t=7)
    assert s.hm_sick[1] > 0.9 and s.hm_sick[3] == 0.0 and s.hm_sick[4] == 0.0 and s.hm_sick[2] == 0.0
    assert s.hm_dn[human_eat.DN_CONTACT] == 1.0
    w2 = henv(hum_disease=True, hum_beta=0.0)                                    # β = 0이면 안 옮는다
    put(w2, 1, float(w2.s.x[0]) + 1.5, float(w2.s.y[0]))
    w2.s.hm_sick[0] = 1.0
    step_env(w2, t=7)
    assert w2.s.hm_sick[1] == 0.0


def test_disease_course_recovery_immunity_and_multipliers():
    w = henv(hum_disease=True, hum_beta=0.0)
    s, hu = w.s, w.s.hum_p
    steps = hu[human_eat.HU_SICK_STEPS]
    s.hm_sick[0] = 1.0
    s.hm_sick[1] = 0.1 / steps                                                  # 한 걸음이면 나을 만큼
    step_env(w)
    assert s.hm_sick[0] == pytest.approx(1.0 - 1.0 / steps, abs=1e-5) and s.hm_sick[1] == 0.0 and s.hm_imm[1] == 1.0
    sk = float(s.hm_sick[0])
    step_env(w)                                                                  # 곱은 스텝 머리에 저장 칸에서 다시 셈한다
    sk = float(s.hm_sick[0])
    assert s.hm_met[0] > 1.0 and s.hm_frc[0] < 1.0 and s.hm_spd[0] == pytest.approx(s.hm_frc[0], rel=1e-6)
    assert s.hm_met[2] == 1.0 and s.hm_frc[2] == 1.0 and s.hm_brn[0] == 1.0
    tau = hu[human_eat.HU_IMM_TAU]
    assert s.hm_imm[1] == pytest.approx(np.exp(-1.0 / tau), rel=1e-4)           # 면역은 천천히 내려간다
    for _ in range(int(steps) + 2):
        step_env(w)
    assert s.hm_sick[0] == 0.0 and s.hm_imm[0] > 0.9                            # 나으면 면역 1에서 시작


def test_reservoir_seeds_one_case_and_off_draws_nothing():
    w = henv(hum_disease=True, hum_beta=0.0, hum_reservoir=1.0)
    step_env(w, t=3)
    assert int((w.s.hm_sick > 0).sum()) == 1 and w.s.hm_dn[human_eat.DN_RESERVOIR] == 1.0
    w0 = henv(hum_disease=True, hum_beta=0.0, hum_reservoir=0.0)
    for t in range(50):
        step_env(w0, t=t)
    assert not (w0.s.hm_sick > 0).any()


def test_env_each_infects_many_per_step_and_respects_immunity():
    """환경에서 오는 병(hum_env_inf_y): 개체마다 따로 뽑아 한 스텝에 여럿 · 면역 1이면 안 걸림 · 0이면 뽑지 않음(옛 저장소만)."""
    kw = dict(hum_disease=True, hum_beta=0.0, hum_reservoir=0.0)
    w = henv(n=64, hum_env_inf_y=1e9, hum_imm_tau_y=1e12, **kw)  # 스텝당 확률이 1을 넘는다 → 면역 0인 개체는 모두(면역이 스텝 머리에 내려가지 않게 시간 상수를 아주 길게)
    w.s.hm_imm[:8] = 1.0
    step_env(w, t=3)
    assert not (w.s.hm_sick[:8] > 0).any() and (w.s.hm_sick[8:64] > 0).all()
    assert w.s.hm_dn[human_eat.DN_ENV_EACH] == 56.0 and w.s.hm_dn[human_eat.DN_RESERVOIR] == 0.0
    cfg = w.cfg
    assert w.s.hum_p[human_eat.HU_ENV_EACH] == pytest.approx(1e9 / human.years(cfg, 1.0))
    # 비율: 한 해 2건 → 스텝당 2 ÷ 한 해 스텝 수(면역 0 · 배부름)
    w1 = henv(n=64, hum_env_inf_y=2.0, **kw)
    w1.s.energy[:] = w1.cfg.e_repro
    spy = human.years(w1.cfg, 1.0)
    got = 0
    for t in range(200):
        w1.s.hm_sick[:] = 0.0
        w1.s.hm_imm[:] = 0.0
        step_env(w1, t=t)
        got += int((w1.s.hm_sick > 0).sum())
    exp = 64 * 200 * 2.0 / spy
    assert 0.7 * exp < got < 1.3 * exp
    # 끔: 같은 스텝들에 옛 저장소만 켠 세계와 끝자리까지 같다(새 난수를 뽑지 않는다)
    a = henv(n=64, hum_disease=True, hum_reservoir=0.01)
    b = henv(n=64, hum_disease=True, hum_reservoir=0.01, hum_env_inf_y=0.0)
    for t in range(60):
        step_env(a, t=t)
        step_env(b, t=t)
    assert np.array_equal(a.s.hm_sick, b.s.hm_sick) and np.array_equal(a.s.hm_imm, b.s.hm_imm) and (a.s.hm_sick > 0).any()


def test_infant_cfr_multiplier_and_age_band_counts():
    """갓난이 치명률 배수 1 + hum_sick_inf_mult × exp(−나이 ÷ τ): 갓난이만 더 죽고 어른은 그대로 · 병 사망을 나이 띠로 센다."""
    kw = dict(hum_disease=True, hum_sick_cfr=0.02, hum_sick_y=0.001, hum_sick_mult=1.0)
    out = {}
    for m in (0.0, 30.0):
        w = henv(n=64, hum_sick_inf_mult=m, **kw)
        s = w.s
        s.age[:32] = 0
        s.age[32:48] = int(human.years(w.cfg, 5.0))
        s.age[48:] = int(human.years(w.cfg, 30.0))
        dead = np.zeros(64)
        for t in range(300):
            s.hm_sick[:] = 0.5
            s.energy[:] = 1.0
            human_env.reap(t, s, w.fp, w.ip, s.hum_p)
            dead += (s.energy == 0.0)
        out[m] = (dead[:32].sum(), dead[32:48].sum(), dead[48:].sum(), s.hm_dn.copy())
    b0, j0, a0, _ = out[0.0]
    b1, j1, a1, dn = out[30.0]
    assert a1 == a0 and b1 > 8 * max(b0, 1.0)                    # 어른은 같은 난수 · 같은 위험 / 갓난이는 약 31배
    assert abs(j1 - j0) <= 0.2 * max(j0, 5.0)                     # 5세는 배수가 거의 사라졌다(exp(−5 ÷ 0.884) ≈ 0.004)
    assert (dn[human_eat.DN_SICK_D_Y0], dn[human_eat.DN_SICK_D_JUV], dn[human_eat.DN_SICK_D_AD]) == (b1, j1, a1)
    assert dn[human_eat.DN_SICK_DEATH] == b1 + j1 + a1
    # 굶주림의 치명률 곱 1 + k × 굶주림²: 에너지가 바닥에 가까운 쪽만 더 죽는다(배부른 쪽은 같은 난수 · 같은 위험)
    res = {}
    for hk in (0.0, 8.7):
        w = henv(n=64, hum_sick_hunger=hk, **kw)
        s = w.s
        s.age[:] = int(human.years(w.cfg, 30.0))
        dead = np.zeros(64)
        for t in range(300):
            s.hm_sick[:] = 0.5
            s.energy[:32] = 0.05 * w.cfg.e_repro
            s.energy[32:] = 1.5 * w.cfg.e_repro
            human_env.reap(t, s, w.fp, w.ip, s.hum_p)
            dead += (s.energy == 0.0)
        res[hk] = (dead[:32].sum(), dead[32:].sum())
    assert res[8.7][1] == res[0.0][1] and res[8.7][0] > 4 * max(res[0.0][0], 1.0)
    c = Config()
    assert c.hum_sick_hunger == 0.0
    assert (c.hum_env_inf_y, c.hum_sick_inf_mult) == (0.0, 0.0) and c.hum_sick_inf_tau_y == pytest.approx(1 / 1.131, abs=1e-3)
    for bad in (dict(hum_env_inf_y=-1.0), dict(hum_sick_inf_mult=-1.0), dict(hum_sick_inf_tau_y=0.0), dict(hum_sick_hunger=-1.0)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", **bad)


def _eat_once(w, **place):
    w.s.energy[:] = 1.0
    _place(w, **place)
    grid_food(w)
    k.eat(w.step_no, w.s, w.fp, w.ip)


SPOIL = dict(spoil_enabled=True, spoil_rate=0.5, meat_spoil_mult=1.0)


def test_spoiled_food_makes_eater_sick_fresh_does_not():
    kw = dict(hum_disease=True, hum_spoil_sick=1.0, hum_beta=0.0, **SPOIL)
    w = henv("ext", **kw)
    s = w.s
    w.step_no = 2000
    _eat_once(w, born=0, x=float(s.x[0]), y=float(s.y[0]))                      # 오래돼 다 상함
    assert s.ate[0] == 1.0 and s.hm_sick[0] == 1.0 and s.hm_dn[human_eat.DN_SPOIL] == 1.0
    w1 = henv("ext", **kw)
    w1.step_no = 2000
    _eat_once(w1, born=1999, x=float(w1.s.x[1]), y=float(w1.s.y[1]))            # 갓 난 것(spoil_after 안)
    assert w1.s.ate[1] == 1.0 and w1.s.hm_sick[1] == 0.0
    w2 = henv("ext", **kw)
    w2.step_no = 2000
    w2.s.hm_imm[0] = 1.0                                                        # 면역이면 먹어도 안 앓는다
    _eat_once(w2, born=0, x=float(w2.s.x[0]), y=float(w2.s.y[0]))
    assert w2.s.ate[0] == 1.0 and w2.s.hm_sick[0] == 0.0
    off = henv("ext", **SPOIL)                                                  # 질병이 꺼지면 같은 먹이를 먹어도 안 앓는다
    off.step_no = 2000
    _eat_once(off, born=0, x=float(off.s.x[0]), y=float(off.s.y[0]))
    assert off.s.hm_sick[0] == 0.0 and off.s.ate[0] == 1.0


def test_reap_kills_sick_and_moves_energy_to_lost():
    w = henv(hum_disease=True, hum_sick_cfr=0.99, hum_sick_y=0.001)             # 앓는 기간 1스텝 · 치명률 99% → 스텝 위험 ≈ 0.99
    s = w.s
    s.hm_sick[:6] = 0.5
    s.energy[:] = 1.5
    lost0 = float(s.ledger[k.L_LOST])
    human_env.reap(5, s, w.fp, w.ip, s.hum_p)
    dead = np.flatnonzero(s.energy == 0.0)
    assert len(dead) >= 4 and (dead < 6).all() and (s.energy[6:] == 1.5).all()
    assert s.ledger[k.L_LOST] - lost0 == pytest.approx(1.5 * len(dead)) and s.hm_dn[human_eat.DN_SICK_DEATH] == len(dead)
    w2 = henv(hum_disease=True, hum_sick_cfr=0.1, hum_sick_y=0.001, hum_sick_mult=5.0)    # 어린 · 늙은 나이는 치명률 배수
    w2.s.hm_sick[:] = 0.5
    w2.s.age[:4] = 10
    w2.s.age[4:] = int(human.years(w2.cfg, 30.0))
    deaths = np.zeros(8)
    for t in range(400):
        w2.s.energy[:] = 1.0
        human_env.reap(t, w2.s, w2.fp, w2.ip, w2.s.hum_p)
        deaths += (w2.s.energy == 0.0)
    assert deaths[:4].sum() > deaths[4:].sum() * 2


# ---- R. 영양소 ----
def test_nutrient_fill_by_kind_and_drain():
    w = henv("ext", hum_nutri=True)
    s, hu = w.s, w.s.hum_p
    s.hm_nut[:] = -1.0                                                          # 바닥
    s.energy[:] = 1.0
    ref = hu[human_eat.HU_NUT_REF]
    _place(w, kind=k.KIND_A, x=float(s.x[0]), y=float(s.y[0]))                  # 풀
    _place(w, kind=k.KIND_CORPSE, x=float(s.x[1]), y=float(s.y[1]))             # 사체
    grid_food(w)
    k.eat(w.step_no, s, w.fp, w.ip)
    assert (s.hm_nut[0] > -1.0).any() and (s.hm_nut[1] > -1.0).any() and (s.hm_nut[2:] == -1.0).all()
    assert s.hm_nut[0, 0] == pytest.approx(-1.0 + human_eat.CP_PLANT / ref, abs=1e-5)           # 풀: 식물성 칸이 찬다
    assert s.hm_nut[1, 1] == pytest.approx(-1.0 + human_eat.CC_MEAT / ref, abs=1e-5)            # 사체: 동물성 칸이 찬다
    before = s.hm_nut.copy()
    step_env(w)
    assert (s.hm_nut[0] < before[0]).any() and (s.hm_nut[2:] == -1.0).all()    # 스텝마다 줄고 바닥은 −1에서 멈춘다
    off = henv("ext")                                                           # 꺼지면 안 찬다
    _eat_once(off, kind=k.KIND_A, x=float(off.s.x[0]), y=float(off.s.y[0]))
    assert (off.s.hm_nut == 0.0).all()


def test_nutrient_floor_lowers_force_and_signals():
    w = henv(hum_nutri=True)
    s, hu = w.s, w.s.hum_p
    s.hm_nut[0] = -1.0                                                          # 둘 다 바닥
    s.hm_nut[1, 1] = -1.0                                                       # 하나만 바닥
    s.hm_nut[2, 0] = -0.5                                                       # 반쯤(low 0.1 위)
    step_env(w)
    assert s.hm_frc[0] == pytest.approx(w.cfg.hum_nut_frc, abs=0.01) and s.hm_frc[1] == pytest.approx(w.cfg.hum_nut_frc, abs=0.01)
    assert s.hm_frc[2] == 1.0 and s.hm_frc[3] == 1.0
    assert human_env.nutri_ok(s, 3) and not human_env.nutri_ok(s, 0)
    d = human_env.deficiency(s, hu)
    assert d[0].min() > 0.9 and d[2].max() == 0.0 and d[3].max() == 0.0
    human_env.fill_nutrients(s, np.array([0]), 0.5)
    assert (s.hm_nut[0] > -1.0).all()


# ---- 뇌 입력 · 장부 · 이어 돌리기 ----
def test_brain_input_slots_written_after_sense():
    w = World(small("stage4", "conflict", "brain2", human_enabled=True, **DEVICES))
    s = w.s
    in0 = int(w.s.hum_p[human_eat.HU_BIN0])
    assert in0 >= 0
    s.hm_sick[0] = 1.0
    s.hm_nut[1, 1] = -1.0
    w.step()
    a = np.flatnonzero(s.alive)
    assert (s.obs[a, in0 + cfgmod.BIN_LIGHT] == 1.0).all()                      # t = 0 한낮
    assert s.obs[0, in0 + cfgmod.BIN_SICK] > 0.5 and s.obs[2, in0 + cfgmod.BIN_SICK] == 0.0
    assert s.obs[1, in0 + human_env.BIN_NUT_C] > 0.5 and s.obs[2, in0 + human_env.BIN_NUT_C] == 0.0
    off = World(small("stage4", "conflict", "brain2", human_enabled=True))       # 장치가 꺼지면 빈칸은 0 그대로
    off.s.hm_sick[0] = 0.6
    off.step()
    assert (off.s.obs[:, in0 + cfgmod.BIN_SICK] == 0).all() and (off.s.obs[:, in0 + cfgmod.BIN_LIGHT] == 0).all()


STRONG = dict(hum_reservoir=2e-3, hum_sick_cfr=0.2, hum_nutP_y=0.3, hum_nutC_y=0.3, hum_nut_death=2e-3)


def test_all_devices_run_conserves_energy_and_reports():
    c = small("stage4", "conflict", "ext", human_enabled=True, spoil_enabled=True, season_enabled=True, huddle_enabled=True, **DEVICES, **STRONG)
    w = World(c)
    w.run(700)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    sm = w.summary()
    for key in ("hm_light", "hm_temp_world", "hm_cold_frac", "sick_frac", "imm_mean", "nut_low_p", "nut_low_c", "deaths_sick", "deaths_nut"):
        assert key in sm
    dn = w.s.hm_dn
    assert dn[human_eat.DN_SICK_DEATH] + dn[human_eat.DN_NUT_DEATH] > 0         # 일부러 센 값 — 사망 길이 실제로 돈다
    assert dn[human_eat.DN_CONTACT] + dn[human_eat.DN_RESERVOIR] > 0
    d = c.to_dict()
    d["human_enabled"] = False
    ref = World(Config.from_dict(d))
    ref.run(700)
    assert ref.state_hash() != w.state_hash()                                   # 켜면 실제로 다른 세계다


def test_checkpoint_resume_equals_straight_and_old_checkpoint(tmp_path):
    c = small("stage4", "conflict", "ext", "brain2", human_enabled=True, spoil_enabled=True, season_enabled=True, **DEVICES, **STRONG)
    a = World(c)
    a.run(160)
    path = ckpt.save(a, tmp_path / "ck")
    b, meta = ckpt.load(path)
    assert b.state_hash() == a.state_hash() and b.s.hum_p[human_eat.HU_NUT_ON] == 1.0
    a.run(160)
    b.run(160)
    assert a.state_hash() == b.state_hash()                                     # 끊고 이어 돌린 것 = 안 끊은 것
    assert np.array_equal(a.s.hm_imm, b.s.hm_imm) and np.array_equal(a.s.hm_nut, b.s.hm_nut)
    w = World(small("stage4", "conflict"))
    w.run(30)
    keep = [n for n in w.state_arrays() if n not in ("hm_imm", "hm_nut")]       # 옛 체크포인트: 새 칸 둘이 없다
    arrays = dict((n, w.state_arrays()[n]) for n in keep)
    w2 = World(small("stage4", "conflict"), populate=False)
    w2.load_arrays(arrays)
    assert (w2.s.hm_imm == 0).all() and (w2.s.hm_nut == 0).all() and w2.state_hash() == w.state_hash()
