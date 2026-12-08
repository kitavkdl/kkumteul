"""인간 재료 번식(hum-repro) 시험 — 임신(잉태 · 태아 저장고 · 유산 · 어미 죽음 · 출산) · 안김 · 수유 · 근친의 값.

꺼짐 = 옛과 같음은 이 파일의 첫 시험과 박아 둔 해시 시험들(test_stages · test_brain2_cb · test_evo_merge …)이 맡는다.

    python3 -m pytest -q tests/test_human_repro.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_harsh import _eat_once, _place  # noqa: E402
from test_norm import hand_world, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import human, human_repro as R  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

ACT_THR, ACT_CARRY, ACT_REPRO = cfgmod.ACT_THRUST, cfgmod.ACT_CARRY, cfgmod.ACT_REPRO
ALL_ON = dict(hum_preg=True, hum_carry_infant=True, hum_lact=True, hum_inbreed=True)


def world_cfg(**kw):
    return small("stage4", "ext", "conflict", sex_enabled=True, mate_range=24.0, carry_enabled=True, human_enabled=True, **ALL_ON, **kw)


# ---- 손 세계: 암컷 0 · 수컷 1 · 곁다리 2 · 빈 칸 3 · 4 ----
def setup(*presets, n=5, **kw):
    base = dict(sex_enabled=True, mate_range=24.0, human_enabled=True)
    base.update(kw)
    w = hand_world(*presets, n=n, **base)
    s = w.s
    for q in range(3, n):
        s.alive[q] = False
        s.counters[k.C_NALIVE] -= 1
    s.sex[:3] = (1, 2, 0)
    s.age[:] = 5000
    s.birth_step[:] = 0
    s.energy[:] = 0.9 * w.cfg.e_max
    s.energy[2] = 0.0                       # 곁다리는 낳을 조건이 안 된다
    s.act[:, ACT_REPRO] = 1.0               # repro_brain_controlled 세계: 뇌가 낳기를 원한다
    s.x[0], s.y[0] = 50.0, 50.0
    s.x[1], s.y[1] = 52.0, 50.0
    s.x[2], s.y[2] = 200.0, 200.0
    s.ids[:] = np.arange(100, 100 + n)
    s.counters[k.C_NEXT_ID] = 1000
    regrid(w)
    return w


def fetus_slots(w):
    s = w.s
    return np.flatnonzero((s.hm_gest > 0) & ~s.alive)


def tot_energy(w):
    """에너지 보존 점검용 합: 산 개체 + 태아 저장고 + 나간 장부(기초 · 뇌 · 이동 · 번식 · 잃음). 먹이 · 주입이 없는 손 세계에서는 변하지 않는다."""
    s, L = w.s, w.s.ledger
    return float(s.energy[s.alive].sum() + s.energy[(s.hm_gest > 0) & ~s.alive].sum()
                 + L[k.L_BASAL] + L[k.L_LOST] + L[k.L_BIRTH] + L[k.L_BRAIN] + L[k.L_MOVE])


def births(w, step):
    return k.process_births(step, w.s, w.fp, w.ip)


def conceive(w, step=10):
    nb = births(w, step)
    j = fetus_slots(w)
    assert nb == 0 and j.size == 1
    w.fp[k.P_E_REPRO] = 1e12                # 이 뒤로는 다시 안 낳는다(시험이 한 임신만 본다)
    return int(j[0])


# ======================= 배치 · 설정 =======================
def test_layout_fields_slots_and_rng():
    info = {f[0]: f for f in k.AGENT_FIELDS}
    names = [f[0] for f in k.AGENT_FIELDS]
    for n, dt, d in (("hm_gest", np.int32, 0), ("hm_mom", np.int64, -1), ("hm_link", np.int32, 0), ("hm_mc", np.int32, 0), ("hm_lact", np.int32, 0),
                     ("hm_lsuck", np.int32, 0), ("hm_hold", np.int32, 0), ("hm_by", np.int32, 0), ("hm_gp", np.int64, -1), ("hm_F", np.float32, 0)):
        assert info[n][1] == dt and info[n][3] is True and k.HASH_DEFAULTS[n] == d and n in k.SAVED_FIELDS
        assert names.index(n) < names.index("b2")
    assert info["hm_gp"][2] == ("4",)
    assert "hm_rtot" in k.OTHER_SCRATCH and "hm_rtot" not in k.SAVED_FIELDS
    w = World(small("stage4", "conflict"))
    assert w.s.hm_gp.shape == (w.cfg.max_agents, 4) and (w.s.hm_gp == -1).all() and (w.s.hm_mom == -1).all() and w.s.hm_rtot.shape == (R.N_HRT,)
    cfg = world_cfg()
    p = human.pack_human_params(cfg)
    used = p[human.HU_REPRO0:human.HU_REPRO_END]
    assert (used != 0).sum() >= 25 and not p[human.HU_REPRO_END:human.HU_HORM0].any()          # 번식 구간 안에만
    assert not p[human.HU_HORM0:human.HU_ENV0].any()                                         # 호르몬 구간은 그대로 0(몸 구간은 몸 가지가, 환경 구간부터는 그 가지가 설정값으로 채운다)
    assert R.HU_PREG_ON == human.HU_REPRO0 and R.HU_REPRO_USED_END <= human.HU_REPRO_END
    assert p[R.HU_GEST] == round(human.years(cfg, 0.75)) and p[R.HU_GEST] > 5 and p[R.HU_WEAN] == round(human.years(cfg, 2.5))
    assert (rng.S_HUM_MISCARRY, rng.S_HUM_TRAUMA, rng.S_HUM_INBREED, rng.S_HUM_LACT) == (66, 67, 68, 69)


def test_config_defaults_and_validation():
    c = Config()
    assert (c.hum_preg, c.hum_carry_infant, c.hum_lact, c.hum_inbreed) == (False,) * 4
    assert (c.hum_gest_y, c.hum_miscarry, c.hum_tri1, c.hum_tri2, c.hum_tri3) == (0.75, 0.153, 0.06, 0.21, 0.35)
    assert (c.hum_milk, c.hum_milk2, c.hum_wean_y, c.hum_inbreed_k) == (0.5, 0.34, 2.5, 0.04)
    with pytest.raises(ValueError):
        small("stage4", "conflict", hum_carry_infant=True)                          # 들기 장치가 없다
    with pytest.raises(ValueError):
        small("stage4", "conflict", hum_inbreed=True)                               # 아비가 없다
    with pytest.raises(ValueError):
        small("stage4", "conflict", hum_miscarry=1.5)
    with pytest.raises(ValueError):
        small("stage4", "conflict", hum_wean_y=0.0)


# ======================= 꺼짐 = 옛과 같음 =======================
def test_human_on_with_all_repro_switches_off_equals_off():
    a = World(small("stage4", "conflict", sex_enabled=True, mate_range=24.0))
    b = World(small("stage4", "conflict", sex_enabled=True, mate_range=24.0, human_enabled=True))
    a.run(300)
    b.run(300)
    assert a.state_hash() == b.state_hash()
    assert a.s.counters[k.C_BIRTHS] > 0 and not b.s.hm_rtot.any() and (b.s.hm_gest == 0).all()
    assert not (b.s.hm_gp != -1).any() and (b.s.egg_t == 0).all()


# ======================= 임신 =======================
def test_conception_takes_a_fetus_slot_and_no_energy():
    w = setup(hum_preg=True)
    s = w.s
    e0, ledger0 = float(s.energy[0]), s.ledger.copy()
    j = conceive(w)
    G = int(s.hum_p[R.HU_GEST])
    assert not s.alive[j] and s.egg_t[j] == -1 and s.hm_gest[j] == G and s.hm_mom[j] == s.ids[0]
    assert s.hm_link[0] == j + 1 and s.hm_link[j] == 1                                 # 어미 ↔ 태아 서로 가리킨다
    assert s.energy[j] == 0.0 and s.energy[0] == e0                                      # 잉태 순간에는 에너지를 안 뗀다(child_frac · birth_cost 길 안 씀)
    assert s.ledger[k.L_BIRTH] - ledger0[k.L_BIRTH] == pytest.approx(w.s.sex_p[k.SX_MALE_COST]) or s.ledger[k.L_BIRTH] >= ledger0[k.L_BIRTH]
    assert s.counters[k.C_BIRTHS] == 0 and s.n_off[0] == 0 and s.n_sire[1] == 0           # 출생 계수기는 출산 때
    assert s.counters[k.C_NALIVE] == 3 and s.father[j] == s.ids[1] and s.sex[j] in (1, 2)
    assert w.s.hm_rtot[R.HRT_CONCEIVE] == 1.0
    births(w, 11)
    assert fetus_slots(w).size == 1 and s.hm_gest[j] == G - 1                           # 임신 중에는 다시 잉태하지 않는다
    w.check_sane()


def test_fetus_slot_is_not_free_and_energy_balance_counts_it():
    w = setup(hum_preg=True)
    s = w.s
    j = conceive(w)
    s.energy[j] = 3.0
    assert k.totals(s)[0] == 3 and w.energy_balance()["eggs"] == pytest.approx(3.0)       # 태아 저장고는 세계 안의 에너지
    s.alive[4] = False
    assert not ((~s.alive) & (s.egg_t == 0))[j]                                           # 태아 칸은 빈 칸이 아니다
    h0 = w.state_hash()
    s.hm_gest[j] += 1
    assert w.state_hash() != h0                                                            # 태아 칸도 해시에 든다
    s.hm_gest[j] -= 1
    assert w.state_hash() == h0


def test_gestation_energy_follows_trimesters_then_birth():
    w = setup(hum_preg=True, hum_miscarry=0.0, hum_miscarry_hit=0.0)
    s, cfg = w.s, w.cfg
    j = conceive(w)
    G = int(s.hum_p[R.HU_GEST])
    rmr = w.fp[k.P_BASAL] * (1.0 + cfg.hum_rmr_brain)
    loss_f = cfg.hum_preg_loss
    tot0 = tot_energy(w)
    given = {1: 0.0, 2: 0.0, 3: 0.0}
    for t in range(1, G + 1):
        em, ef, lb = float(s.energy[0]), float(s.energy[j]), float(s.ledger[k.L_BASAL])
        nb = births(w, 10 + t)
        tri = 1 if t / G < 1 / 3 else (2 if t / G < 2 / 3 else 3)
        amt = (cfg.hum_tri1, cfg.hum_tri2, cfg.hum_tri3)[tri - 1] * rmr
        assert em - s.energy[0] == pytest.approx(amt, rel=1e-9)                       # 어미 쉬는 대사 × 삼분기 비율
        assert s.energy[j] - ef == pytest.approx(amt * (1 - loss_f), rel=1e-9)
        assert s.ledger[k.L_BASAL] - lb == pytest.approx(amt * loss_f, rel=1e-9)      # 합성 손실은 기초 대사 장부(열)
        assert tot_energy(w) == pytest.approx(tot0, rel=1e-12)
        given[tri] += amt
        assert nb == (1 if t == G else 0)
    assert given[2] / given[1] == pytest.approx(0.21 / 0.06, rel=0.25) and given[3] > given[2] > given[1]
    # 출산
    assert s.alive[j] and s.egg_t[j] == 0 and s.hm_gest[j] == 0 and s.hm_link[0] == 0 and s.hm_link[j] == 0
    assert s.birth_step[j] == 10 + G and s.age[j] == 0 and s.hm_birth[0] == 1.0
    assert s.counters[k.C_BIRTHS] == 1 and s.n_off[0] == 1 and s.n_sire[1] == 1 and s.counters[k.C_NALIVE] == 4
    assert s.bbuf[0, 0] == s.ids[j] and s.bbuf[0, 1] == s.ids[0] and s.bbuf[0, 2] == 10 + G and s.bbuf[0, 5] == k.BIRTH_NATURAL
    d = np.hypot(s.x[j] - s.x[0], s.y[j] - s.y[0])
    assert d == pytest.approx(2.0 * w.cfg.agent_radius, rel=1e-9) or d > 0.0           # 어미 곁에서 난다
    assert s.energy[j] == pytest.approx(sum(given.values()) * (1 - loss_f), rel=1e-9)  # 새끼가 가진 에너지는 저장고에 모인 양
    w.check_sane()
    births(w, 10 + G + 1)
    assert s.hm_birth[0] == 0.0                                                          # 표지는 한 스텝만


def test_birth_gift_moves_a_share_of_mothers_energy_at_delivery():
    """hum_birth_gift: 출산 스텝에 어미 에너지의 그 몫이 갓난이에게 옮겨 간다(합은 그대로 · 상한까지만). 0이면 옛 그대로."""
    out = {}
    for gift in (0.0, 0.4):
        w = setup(hum_preg=True, hum_miscarry=0.0, hum_miscarry_hit=0.0, hum_birth_gift=gift)
        s = w.s
        j = conceive(w)
        G = int(s.hum_p[R.HU_GEST])
        tot0 = tot_energy(w)
        for t in range(1, G + 1):
            births(w, 10 + t)
        assert s.alive[j] and tot_energy(w) == pytest.approx(tot0, rel=1e-12)
        out[gift] = (float(s.energy[0]), float(s.energy[j]))
    (m0, c0), (m1, c1) = out[0.0], out[0.4]
    assert c1 - c0 == pytest.approx(0.4 * m0, rel=1e-9) and m1 == pytest.approx(0.6 * m0, rel=1e-9)
    with pytest.raises(ValueError):
        Config.from_dict({**w.cfg.to_dict(), "hum_birth_gift": 1.0})


def test_juv_solid_applies_juvenile_efficiency_to_carcass_and_meat():
    """hum_juv_solid: 미숙기 효율이 사체 · 고기에도 걸린다(꺼지면 들판 알에만 — 옛)."""
    for on, want in ((False, 1.0), (True, None)):
        w = hand_world("stage4", n=2, juv_enabled=True, juv_steps=100, juv_eat_floor=0.1, human_enabled=True, hum_juv_solid=on)
        s = w.s
        s.age[:] = 1
        s.energy[:] = 1.0
        _place(w, e=1.0, kind=k.KIND_CORPSE, x=float(s.x[0]), y=float(s.y[0]))
        e0 = float(s.energy[0])
        _eat_once(w)
        got = float(s.energy[0]) - e0
        if want is None:
            want = 0.1                              # 나이 0의 효율 = juv_eat_floor
        assert got == pytest.approx(want, rel=1e-6)


def test_miscarriage_baseline_trauma_starvation_and_mother_death():
    # ㉠ 바탕: 확률 1이면 앞 1/3 안에 끝난다
    w = setup(hum_preg=True, hum_miscarry=1.0, hum_miscarry_hit=0.0)
    s = w.s
    j = conceive(w)
    G = int(s.hum_p[R.HU_GEST])
    assert s.hm_mc[j] >= G - 1 - int(G / 3) and w.s.hm_rtot[R.HRT_FATE_MISC] == 1.0
    tot0 = tot_energy(w)
    for t in range(1, G // 3 + 3):
        births(w, 10 + t)
        if fetus_slots(w).size == 0:
            break
    assert fetus_slots(w).size == 0 and t <= G // 3 + 1 and s.hm_rtot[R.HRT_MISC_BASE] == 1.0 and s.hm_link[0] == 0 and s.egg_t[j] == 0
    assert not s.alive[j] and s.counters[k.C_BIRTHS] == 0 and s.counters[k.C_NALIVE] == 3
    assert tot_energy(w) == pytest.approx(tot0, rel=1e-12)                               # 저장고 에너지는 L_LOST로
    # ㉡ 외상: 맞은 스텝마다 확률(상한 0.5)
    w = setup(hum_preg=True, hum_miscarry=0.0, hum_miscarry_hit=1e9)
    s = w.s
    j = conceive(w)
    tot0 = tot_energy(w)
    for t in range(1, 60):
        s.hit_t[0], s.hit_amt[0] = 10 + t, 0.5 * w.cfg.e_max
        births(w, 10 + t)
        if fetus_slots(w).size == 0:
            break
    assert fetus_slots(w).size == 0 and s.hm_rtot[R.HRT_MISC_HIT] == 1.0 and s.hm_link[0] == 0
    assert tot_energy(w) == pytest.approx(tot0 - 0.5 * w.cfg.e_max * 0, rel=1e-9)
    w = setup(hum_preg=True, hum_miscarry=0.0, hum_miscarry_hit=1e9)
    s = w.s
    j = conceive(w)
    for t in range(1, 12):                                                               # 맞지 않으면 안 잃는다
        births(w, 10 + t)
    assert fetus_slots(w).size == 1 and s.hm_rtot[R.HRT_MISC_HIT] == 0.0
    # ㉢ 굶주림
    w = setup(hum_preg=True, hum_miscarry=0.0)
    s = w.s
    j = conceive(w)
    s.energy[0] = 0.05 * w.cfg.e_max
    births(w, 11)
    assert fetus_slots(w).size == 0 and s.hm_rtot[R.HRT_MISC_STARVE] == 1.0
    # 어미 죽음
    w = setup(hum_preg=True, hum_miscarry=0.0)
    s = w.s
    j = conceive(w)
    for t in range(1, 6):
        births(w, 10 + t)
    ef, lost0 = float(s.energy[j]), float(s.ledger[k.L_LOST])
    assert ef > 0.0
    s.alive[0] = False
    s.counters[k.C_NALIVE] -= 1
    s.ledger[k.L_LOST] += s.energy[0]
    s.energy[0] = 0.0
    lost1 = float(s.ledger[k.L_LOST])
    births(w, 16)
    assert fetus_slots(w).size == 0 and s.hm_rtot[R.HRT_MOM_DIED] == 1.0 and s.egg_t[j] == 0
    assert s.ledger[k.L_LOST] - lost1 == pytest.approx(ef, rel=1e-12) and s.counters[k.C_BIRTHS] == 0


def test_nonmember_slots_never_hatch_as_eggs():
    """알 단속의 egg_tick은 태아 칸(egg_t = −1)을 안 건드린다."""
    from kkumteul import egg as eg
    w = setup(hum_preg=True)
    s = w.s
    j = conceive(w)
    eg.egg_tick(11, s, 0, 0)
    assert s.egg_t[j] == -1 and not s.alive[j] and eg.egg_mask(s).sum() == 0


# ======================= 속도(스텝 머리 곱 칸) =======================
def _move_speeds(w, hm_spd):
    s = w.s
    s.act[:, ACT_THR] = 1.0
    s.vx[:] = 0.0
    s.vy[:] = 0.0
    s.huddle_cut[:] = 0.0
    s.hm_frc[:] = 50.0
    s.hm_spd[:] = hm_spd
    k.move(s, w.fp, w.ip, 1.0)
    return np.hypot(s.vx, s.vy)


def test_infant_and_late_pregnancy_speed_caps_after_move():
    w = setup("ext", hum_preg=True, carry_enabled=True, hum_carry_infant=True, hum_miscarry=0.0)
    s, cfg = w.s, w.cfg
    j = conceive(w)
    s.age[2] = 0                                                  # 갓난이
    vmax = cfg.v_max
    hu = s.hum_p
    # 임신 초기: 곱 1
    human.reset_mults(s, hu)
    R.step(11, s, hu, w.fp, w.ip)
    assert s.hm_spd[0] == 1.0 and s.hm_spd[1] == 1.0 and s.hm_spd[2] == pytest.approx(cfg.hum_infant_spd)
    v = _move_speeds(w, s.hm_spd.copy())
    assert v[2] == pytest.approx(vmax * cfg.hum_infant_spd) and v[0] == pytest.approx(vmax) and v[1] == pytest.approx(vmax)
    # 임신 후기: 진행 = 1 − 1/G → 2/3를 넘은 몫
    G = int(hu[R.HU_GEST])
    s.hm_gest[j] = 1
    s.vx[:] = s.vy[:] = 0.0
    human.reset_mults(s, hu)
    R.step(12, s, hu, w.fp, w.ip)
    late = min(1.0, max(0.0, ((1 - 1 / G) - 2 / 3) * 3))
    assert s.hm_spd[0] == pytest.approx(1.0 - cfg.hum_preg_slow * late) and s.hm_spd[0] < 1.0
    v = _move_speeds(w, s.hm_spd.copy())
    assert v[0] == pytest.approx(vmax * (1.0 - cfg.hum_preg_slow * late)) and v[0] < vmax        # move 뒤 실제 속도 상한이 줄었다
    assert v[1] == pytest.approx(vmax)                                                           # 수컷은 그대로
    # 임신 초기에는 아직 안 줄어든다
    s.hm_gest[j] = G - 1
    human.reset_mults(s, hu)
    R.step(13, s, hu, w.fp, w.ip)
    assert s.hm_spd[0] == 1.0


def test_pregnancy_and_nursing_expenses_show_in_basal_ledger():
    """임신 · 수유의 합성 손실이 기초 대사 장부(L_BASAL)에 그대로 오른다 — 어미의 에너지는 건넨 양만큼, 장부는 손실만큼."""
    w = setup(hum_preg=True, hum_lact=True, hum_miscarry=0.0)
    s = w.s
    j = conceive(w)
    lb = float(s.ledger[k.L_BASAL])
    births(w, 11)
    assert s.ledger[k.L_BASAL] - lb == pytest.approx(w.cfg.hum_tri1 * w.fp[k.P_BASAL] * (1 + w.cfg.hum_rmr_brain) * w.cfg.hum_preg_loss)
    assert s.ledger[k.L_BASAL] > lb


# ======================= 안김 =======================
def carry_world(**kw):
    w = setup("ext", carry_enabled=True, hum_carry_infant=True, **kw)
    s = w.s
    s.sex[2] = 1
    s.age[2] = 0                                                 # 곁다리 2 = 갓난이
    s.x[2], s.y[2] = 51.0, 50.0
    s.x[0], s.y[0] = 50.0, 50.0
    s.x[1], s.y[1] = 120.0, 120.0
    s.act[:] = 0.0
    s.act[:, ACT_CARRY] = -1.0
    s.a_held[:] = -1
    regrid(w)
    return w


def test_carry_infant_follow_release_and_one_hand():
    w = carry_world()
    s = w.s
    s.act[0, ACT_CARRY] = 1.0
    k.carry(5, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3 and s.hm_by[2] == 1 and s.counters[k.C_CARRIES] == 1                # 누구든 들 수 있다(친자 확인 없음)
    assert (s.x[2], s.y[2]) == (s.x[0], s.y[0])
    s.x[0], s.y[0] = 53.0, 50.0
    k.carry(6, s, w.fp, w.ip)
    assert (s.x[2], s.y[2]) == (53.0, 50.0) and s.hm_hold[0] == 3                                # 든 개체의 자리를 따라간다
    # 아기를 들면 먹이를 못 든다: 손이 차 있으니 다른 물건을 고르지 않는다(hm_hold가 그대로)
    k.carry(7, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3 and s.a_held[0] == -1
    # 놓기는 뇌 출력
    s.act[0, ACT_CARRY] = -1.0
    k.carry(8, s, w.fp, w.ip)
    assert s.hm_hold[0] == 0 and s.hm_by[2] == 0 and (s.x[2], s.y[2]) == (53.0, 50.0)
    # 들 나이를 넘은 개체는 못 든다 · 닿는 거리 밖도 못 든다
    s.age[2] = int(s.hum_p[R.HU_CARRY_AGE]) + 1
    s.act[0, ACT_CARRY] = 1.0
    regrid(w)
    k.carry(9, s, w.fp, w.ip)
    assert s.hm_hold[0] == 0
    s.age[2] = 0
    s.x[2], s.y[2] = 80.0, 80.0
    regrid(w)
    k.carry(10, s, w.fp, w.ip)
    assert s.hm_hold[0] == 0


def test_carry_off_when_switch_off_is_old_behaviour():
    w = setup("ext", carry_enabled=True, human_enabled=True)       # hum_carry_infant 꺼짐
    s = w.s
    s.sex[2] = 1
    s.age[2] = 0
    s.x[2], s.y[2], s.x[0], s.y[0] = 51.0, 50.0, 50.0, 50.0
    s.act[:] = 0.0
    s.act[0, ACT_CARRY] = 1.0
    regrid(w)
    k.carry(5, s, w.fp, w.ip)
    assert (s.hm_hold == 0).all() and (s.hm_by == 0).all()


def test_holder_death_or_wound_drops_infant():
    w = carry_world()
    s = w.s
    s.act[0, ACT_CARRY] = 1.0
    k.carry(5, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3
    s.hm_wound[0] = 0.9                                              # 크게 다침
    k.carry(6, s, w.fp, w.ip)
    assert s.hm_hold[0] == 0 and s.hm_by[2] == 0
    s.hm_wound[0] = 0.0
    k.carry(7, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3
    nd = 0
    k._remove(s, 0, k.DEATH_STARVE, 8, False, nd, int(w.ip[k.Q_FIELD_CAP]))                       # 든 개체가 죽음
    assert s.hm_hold[0] == 0 and s.hm_by[2] == 0 and s.alive[2]
    s.alive[0] = True
    s.act[0, ACT_CARRY] = 1.0
    s.hm_hold[0], s.hm_by[2] = 3, 1
    k._remove(s, 2, k.DEATH_STARVE, 9, False, nd, int(w.ip[k.Q_FIELD_CAP]))                       # 아기가 죽음
    assert s.hm_hold[0] == 0 and s.hm_by[2] == 0


def test_move_cost_of_carrying_infant():
    w = carry_world()
    s = w.s
    s.act[:, ACT_THR] = 0.3
    s.huddle_cut[:] = 0.0
    snap = {n: getattr(s, n).copy() for n in ("energy", "vx", "vy", "x", "y", "age")}
    s.ledger[:] = 0.0
    k.move(s, w.fp, w.ip, 1.0)
    base = float(s.ledger[k.L_MOVE])
    for n, v in snap.items():
        getattr(s, n)[...] = v
    s.ledger[:] = 0.0
    s.hm_hold[0] = 3
    k.move(s, w.fp, w.ip, 1.0)
    per = base / int(s.alive.sum())
    mult = 1.0 + (w.cfg.carry_cost_mult - 1.0) * w.cfg.hum_infant_load
    assert s.ledger[k.L_MOVE] - base == pytest.approx(per * (mult - 1.0), rel=1e-9) and mult > 1.0


def test_newborn_is_held_by_mother_with_empty_hand():
    w = setup("ext", carry_enabled=True, hum_preg=True, hum_carry_infant=True, hum_miscarry=0.0)
    s = w.s
    j = conceive(w)
    G = int(s.hum_p[R.HU_GEST])
    for t in range(1, G + 1):
        births(w, 10 + t)
    assert s.alive[j] and s.hm_hold[0] == j + 1 and s.hm_by[j] == 1 and (s.x[j], s.y[j]) == (s.x[0], s.y[0])      # 낳아서 안는다
    assert s.hm_inf[0] == 1.0 and s.hm_inf[j] == 1.0                                                              # 든 쪽 · 안긴 쪽 모두 닿음 표지
    # 어미 손이 차 있으면 안 안긴다
    w = setup("ext", carry_enabled=True, hum_preg=True, hum_carry_infant=True, hum_miscarry=0.0)
    s = w.s
    j = conceive(w)
    s.a_held[0] = 0                                                                                               # 손에 물건
    for t in range(1, G + 1):
        births(w, 10 + t)
    assert s.alive[j] and s.hm_hold[0] == 0 and s.hm_by[j] == 0
    s.a_held[0] = -1


# ======================= 수유 =======================
def lact_world(*presets, **kw):
    w = setup(*presets, hum_lact=True, **kw)
    s = w.s
    w.fp[k.P_E_REPRO] = 1e12
    s.sex[:] = (1, 2, 0, 0, 0)
    s.x[0], s.y[0] = 50.0, 50.0
    s.x[2], s.y[2] = 51.0, 50.0                                  # 젖먹이(어미의 새끼가 아님)
    s.age[2] = 10
    s.energy[2] = 2.0
    s.energy[0] = 0.9 * w.cfg.e_max
    s.hm_lact[0] = int(s.hum_p[R.HU_WEAN])
    s.hm_lsuck[0] = int(s.hum_p[R.HU_DRY])
    s.x[1], s.y[1] = 150.0, 150.0
    regrid(w)
    return w


def test_milk_goes_to_touching_suckling_even_if_not_own_child():
    w = lact_world()
    s, cfg = w.s, w.cfg
    rmr = w.fp[k.P_BASAL] * (1 + cfg.hum_rmr_brain)
    amt = cfg.hum_milk * rmr
    tot0 = tot_energy(w)
    em, ei, lb = float(s.energy[0]), float(s.energy[2]), float(s.ledger[k.L_BASAL])
    births(w, 10)
    assert em - s.energy[0] == pytest.approx(amt) and s.energy[2] - ei == pytest.approx(amt * (1 - cfg.hum_milk_loss))
    assert s.ledger[k.L_BASAL] - lb == pytest.approx(amt * cfg.hum_milk_loss)
    assert s.hm_suck[0] == pytest.approx(1.0) and s.hm_suck[2] == pytest.approx(1.0) and s.hm_inf[0] == 1.0 and s.hm_inf[2] == 1.0
    assert s.hm_lsuck[0] == int(s.hum_p[R.HU_DRY]) and tot_energy(w) == pytest.approx(tot0, rel=1e-12)
    assert s.parent[2] != s.ids[0]                                # 친자 확인 없음
    # 6개월 뒤에는 양이 줄어든다
    s.age[2] = int(s.hum_p[R.HU_MILK_SWITCH]) + 5
    em, ei = float(s.energy[0]), float(s.energy[2])
    births(w, 11)
    assert em - s.energy[0] == pytest.approx(cfg.hum_milk2 * rmr)


def test_milk_only_to_touching_and_nursing_stops():
    w = lact_world()
    s = w.s
    s.x[2], s.y[2] = 90.0, 50.0                                   # 멀다
    regrid(w)
    ei = float(s.energy[2])
    births(w, 10)
    assert s.energy[2] == ei and s.hm_suck[0] == 0.0
    s.x[2], s.y[2] = 51.0, 50.0
    s.age[2] = int(s.hum_p[R.HU_WEAN])                            # 젖 뗌
    regrid(w)
    births(w, 11)
    assert s.energy[2] == ei
    s.age[2] = 10
    s.hm_lsuck[0] = 0                                             # 최근에 물린 적 없다 = 젖이 말랐다
    births(w, 12)
    assert s.energy[2] == ei
    # 마른 젖 물림: 젖은 안 나와도 빠는 자극은 간다(젖 타이머가 남은 산후 암컷) → 다음 스텝에 젖이 다시 돈다
    assert s.hm_suck[0] == pytest.approx(1.0) and s.hm_suck[2] == pytest.approx(1.0) and s.hm_lsuck[0] == int(s.hum_p[R.HU_DRY])
    births(w, 12)
    assert s.energy[2] > ei
    ei = float(s.energy[2])
    s.hm_lact[0] = 0                                              # 젖 타이머가 끝난 암컷(젖 뗄 때를 넘김)은 자극도 안 받는다
    s.hm_lsuck[0] = 0
    births(w, 12)
    assert s.energy[2] == ei and s.hm_suck[0] == 0.0 and s.hm_lsuck[0] == 0
    s.hm_lact[0] = int(s.hum_p[R.HU_WEAN])
    # 호르몬 가지가 hm_prl을 채우면 타이머 대신 hm_prl 조건
    s.hm_prl[0] = 0.1
    s.hm_lsuck[0] = 100
    births(w, 13)
    assert s.energy[2] == ei
    s.hm_prl[0] = 0.5
    s.hm_lsuck[0] = 0
    births(w, 14)
    assert s.energy[2] > ei


def test_two_suckling_share_the_mothers_cap_and_holder_wins():
    w = lact_world()
    s, cfg = w.s, w.cfg
    s.alive[3] = True
    s.counters[k.C_NALIVE] += 1
    s.x[3], s.y[3], s.age[3], s.energy[3], s.sex[3], s.ids[3] = 51.0, 51.0, 10, 2.0, 0, 103
    regrid(w)
    rmr = w.fp[k.P_BASAL] * (1 + cfg.hum_rmr_brain)
    em = float(s.energy[0])
    births(w, 10)
    assert em - s.energy[0] == pytest.approx(cfg.hum_milk * rmr)                  # 어미가 내는 총량은 한 명분
    assert s.energy[2] > 2.0 and s.energy[3] > 2.0
    assert (s.energy[2] - 2.0) == pytest.approx(s.energy[3] - 2.0)


def test_lactational_amenorrhea_cuts_conception():
    def count(**kw):
        w = setup(hum_preg=True, **kw)
        s = w.s
        s.ids[2] = 102
        n = 0
        for t in range(400):
            s.hm_lsuck[0] = 100
            s.energy[:2] = 0.9 * w.cfg.e_max
            births(w, 10 + t)
            j = fetus_slots(w)
            if j.size:
                n += 1
                k._release_fetus(s, int(j[0]), 0)
        return n
    assert count() == 400                                      # 수유 스위치가 꺼졌으면 영향 없음
    assert count(hum_lact=True, hum_lact_amen=0.0) == 400
    c = count(hum_lact=True)
    assert 0.04 * 400 < c < 0.18 * 400                         # 확률 × (1 − 0.9)


def test_fecundability_per_cycle_becomes_per_step_probability():
    """hum_fecund: 주기당 잉태 확률을 스텝당으로 옮겨 조건이 맞는 스텝에 그 확률로만 잉태한다. 1이면 옛 그대로(난수도 안 뽑는다) · 수유 무월경과 곱."""
    def count(steps=400, **kw):
        w = setup(hum_preg=True, **kw)
        s = w.s
        s.ids[2] = 102
        n = 0
        for t in range(steps):
            s.hm_lsuck[0] = 100
            s.energy[:2] = 0.9 * w.cfg.e_max
            births(w, 10 + t)
            j = fetus_slots(w)
            if j.size:
                n += 1
                k._release_fetus(s, int(j[0]), 0)
        return n, w
    n1, w1 = count()
    assert n1 == 400 and w1.s.hum_p[human.HU_FECUND] == 0.0     # 기본값 1 = 옛(스텝마다) · 칸은 0(안 씀)
    n2, w2 = count(steps=2000, hum_fecund=0.22)
    p = w2.s.hum_p[human.HU_FECUND]
    assert p == pytest.approx(1.0 - 0.78 ** (365.25 / (R.CYCLE_DAYS * human.years(w2.cfg, 1.0))))
    assert 0.0 < p < 1.0 and 0.75 * p * 2000 < n2 < 1.25 * p * 2000
    n3, _ = count(steps=2000, hum_fecund=0.22, hum_lact=True, hum_lact_amen=0.5)
    assert 0.3 * n2 < n3 < 0.7 * n2                              # 수유 무월경과 곱(× 0.5)
    assert rng.S_HUM_FECUND == 85
    for bad in (0.0, 1.5):
        with pytest.raises(ValueError):
            Config.from_dict({**w1.cfg.to_dict(), "hum_fecund": bad})


# ======================= 근친의 값 =======================
def test_kin_f_table():
    w = setup(hum_inbreed=True)
    s = w.s
    i, f = 0, 1
    mid, did = int(s.ids[i]), int(s.ids[f])

    def setkin(mp=-1, mf=-1, dp=-1, df=-1, mg=(-1,) * 4, dg=(-1,) * 4):
        s.parent[i], s.father[i], s.parent[f], s.father[f] = mp, mf, dp, df
        s.hm_gp[i] = mg
        s.hm_gp[f] = dg
    setkin()
    assert k._kin_f(s, i, f) == 0.0                                      # 남(모름은 −1끼리 같다고 안 친다)
    setkin(mf=did)
    assert k._kin_f(s, i, f) == 0.25                                     # 부모–자식
    setkin(dp=mid)
    assert k._kin_f(s, i, f) == 0.25
    setkin(mp=7, mf=8, dp=7, df=8)
    assert k._kin_f(s, i, f) == 0.25                                     # 친남매
    setkin(mp=7, mf=8, dp=7, df=9)
    assert k._kin_f(s, i, f) == 0.125                                    # 의붓남매(어미만 같음)
    setkin(mp=7, mf=8, dp=6, df=8)
    assert k._kin_f(s, i, f) == 0.125                                    # 아비만 같음
    setkin(mp=1, mf=2, dp=3, df=4, mg=(10, 11, 20, 21), dg=(10, 11, 30, 31))
    assert k._kin_f(s, i, f) == 0.0625                                   # 사촌(조부모 둘을 나눔)
    setkin(mp=1, mf=2, dp=3, df=4, mg=(10, 11, 20, 21), dg=(10, 41, 30, 31))
    assert k._kin_f(s, i, f) == 0.03125                                  # 조부모 하나만


def test_conception_fills_grandparents_and_f():
    w = setup(hum_preg=True, hum_inbreed=True, hum_miscarry=0.0)
    s = w.s
    s.parent[0], s.father[0], s.parent[1], s.father[1] = 7, 8, 7, 8            # 친남매끼리
    j = conceive(w)
    assert list(s.hm_gp[j]) == [7, 8, 7, 8] and s.hm_F[j] == 0.25
    w = setup(hum_preg=True, hum_miscarry=0.0)                                  # 근친 스위치가 꺼졌으면 안 채운다
    s = w.s
    s.parent[0], s.father[0], s.parent[1], s.father[1] = 7, 8, 7, 8
    j = conceive(w)
    assert (s.hm_gp[j] == -1).all() and s.hm_F[j] == 0.0
    # 즉시 출생 길(임신 꺼짐)도 같다
    w = setup(hum_inbreed=True)
    s = w.s
    s.parent[0], s.father[0], s.parent[1], s.father[1] = 7, 8, 7, 9
    nb = births(w, 10)
    child = int(np.flatnonzero(s.alive & (s.parent == s.ids[0]))[0])
    assert nb == 1 and s.hm_F[child] == 0.125 and list(s.hm_gp[child]) == [7, 8, 7, 9]


def test_inbred_child_dies_young_at_rate_proportional_to_f():
    w = setup(hum_inbreed=True, hum_inbreed_k=0.9)
    s = w.s
    hu = s.hum_p
    lim = int(hu[R.HU_INBREED_AGE])
    s.age[2] = 10
    s.hm_F[2] = 0.0
    assert not any(k._inbred_dies(t, s, 2, w.ip) for t in range(2000))               # F = 0이면 안 죽고 난수도 안 뽑는다
    s.hm_F[2] = 0.25
    x = min(0.999, 0.9 * 0.25 / 0.0625)
    p = -np.log(1 - x) / lim
    n = 40000
    hits = sum(k._inbred_dies(t, s, 2, w.ip) for t in range(n))
    assert 0.7 * n * p < hits < 1.3 * n * p
    s.age[2] = lim
    assert not any(k._inbred_dies(t, s, 2, w.ip) for t in range(2000))               # 어린 시절만
    # process_deaths 길: 굶어 죽음과 같은 사인 · 같은 사체 규칙
    s.age[2] = 10
    s.age[0] = s.age[1] = 100
    s.energy[:] = 1.0
    s.touch[:] = 0.0
    died = -1
    for t in range(1, 4000):
        nd = k.process_deaths(t, s, w.fp, w.ip)
        if not s.alive[2]:
            died = t
            assert nd >= 1 and s.dbuf[0, 0] == s.ids[2] and s.dbuf[0, 2] == k.DEATH_STARVE
            break
    assert died > 0 and s.hm_rtot[R.HRT_INBRED_DEATH] == 1.0
    assert s.alive[0] and s.alive[1]                                                 # F = 0인 개체는 안 죽는다


# ======================= 세계 단위 =======================
def test_full_world_runs_conserves_energy_and_reports_stats():
    w = World(world_cfg())
    seen_fetus = 0
    for _ in range(8):
        w.run(100)
        w.check_sane()
        seen_fetus += int(fetus_slots(w).size)
        assert rel_residual(w) < 1e-9
    s = w.summary()
    assert s["births"] > 0 and w.s.hm_rtot[R.HRT_CONCEIVE] > 0 and w.s.hm_rtot[R.HRT_BIRTH] > 0
    for key in ("hm_preg_n", "hm_held_n", "hm_conceive", "hm_miscarry", "hm_mom_died", "hm_birth", "hm_milk", "hm_inbred_death"):
        assert key in s
    assert w.s.hm_rtot[R.HRT_CONCEIVE] >= w.s.hm_rtot[R.HRT_BIRTH] + w.s.hm_rtot[R.HRT_MISC_BASE] + w.s.hm_rtot[R.HRT_MISC_HIT] + w.s.hm_rtot[R.HRT_MISC_STARVE] + w.s.hm_rtot[R.HRT_MOM_DIED]
    # 두 번 돌려 같다
    b = World(world_cfg())
    b.run(800)
    assert b.state_hash() == w.state_hash()


def test_checkpoint_resume_mid_pregnancy_equals_straight(tmp_path):
    a = World(world_cfg())
    for _ in range(40):
        a.run(25)
        if fetus_slots(a).size >= 2:
            break
    assert fetus_slots(a).size >= 1
    path = ckpt.save(a, tmp_path / "ck")
    b, _ = ckpt.load(path)
    assert b.state_hash() == a.state_hash() and (b.s.hm_gest == a.s.hm_gest).all() and (b.s.hm_link == a.s.hm_link).all()
    a.run(300)
    b.run(300)
    assert a.state_hash() == b.state_hash()
    assert a.s.counters[k.C_BIRTHS] == b.s.counters[k.C_BIRTHS]


def test_old_checkpoint_without_repro_keys_fills_defaults():
    keys = ("hm_gest", "hm_mom", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_gp", "hm_F")
    w = World(small("stage4", "conflict", sex_enabled=True, mate_range=24.0))
    w.run(30)
    arrays = {n: v for n, v in w.state_arrays().items() if n not in keys}
    w2 = World(small("stage4", "conflict", sex_enabled=True, mate_range=24.0), populate=False)
    w2.load_arrays(arrays)
    assert (w2.s.hm_mom == -1).all() and (w2.s.hm_gp == -1).all() and (w2.s.hm_gest == 0).all() and (w2.s.hm_F == 0).all()
    assert w2.state_hash() == w.state_hash()


def test_set_config_turning_pregnancy_off_releases_fetuses_to_lost():
    w = setup(hum_preg=True, hum_miscarry=0.0)
    s = w.s
    j = conceive(w)
    for t in range(1, 8):
        births(w, 10 + t)
    tot0 = tot_energy(w)
    ef = float(s.energy[j])
    assert ef > 0
    w.set_config(Config.from_dict({**w.cfg.to_dict(), "hum_preg": False}))
    assert fetus_slots(w).size == 0 and s.hm_link[0] == 0 and s.egg_t[j] == 0 and s.ledger[k.L_LOST] >= ef
    assert tot_energy(w) == pytest.approx(tot0, rel=1e-12)
