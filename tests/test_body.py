"""몸 2.0 물결 1 시험 — 근육 세 칸 식·턱 문·분비샘·반사·통증·온도·평형·시간 감각·도파민으로 배우기. 설계 docs/body2.md.

    python3 -m pytest -q tests/test_body.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import body as bd  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_REPRO, ACT_SLEEP, ACT_SIG0, ACT_THRUST, ACT_TURN, BOUT_JAW, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

BODY_SAVED = ("musc_a", "musc_f", "nm", "reflex", "pain", "hurt", "temp_ref", "bal", "since", "da_avg")


def body_cfg(*presets, **kw) -> Config:
    """몸 2.0을 켠 작은 설정(4단계 + 다툼 + body 크기)."""
    return small("stage4", "conflict", "body", *presets, **kw)


def hand_world(n=2, **kw) -> World:
    """모든 칸이 산 작은 세계(먹이 없음). 개체는 서로 멀리 두고 뇌는 아무것도 안 하게(편향 0, 번식·잠은 막음) 둔다."""
    cfg = body_cfg(max_agents=n, init_agents=n, min_agents=0, food_inflow=0.0, **kw)
    w = World(cfg)
    s = w.s
    assert int(s.alive.sum()) == n
    for q in range(n):
        s.x[q], s.y[q] = 20.0 + 40.0 * q, 30.0
    s.Wout[:] = 0.0
    s.bh[:] = 0.0
    s.bout[:] = 0.0
    s.bout[:, ACT_REPRO] = -5.0
    s.bout[:, ACT_SLEEP] = -5.0
    s.energy[:] = 3.0
    s.asleep[:] = 0
    s.touch[:] = 0
    return w


# ======================= 설정·상수·묶음 =======================
def test_body_config_defaults_and_presets():
    c = Config()
    assert c.body_enabled is False
    for name in ("body_muscle", "body_jaw", "body_gland", "body_reflex", "body_pain", "body_temp", "body_balance",
                 "body_proprio", "body_clock", "body_da_learn"):
        assert getattr(c, name) is True, name
    assert cfgmod.N_BODY_IN == 48 and cfgmod.N_BODY_OUT == 12 and cfgmod.N_MUSCLE == 9 and cfgmod.N_NM == 5
    assert cfgmod.N_REFLEX_IN == 6
    assert (cfgmod.M_LEG_FWD, cfgmod.M_LEG_BACK, cfgmod.M_TURN_L, cfgmod.M_TURN_R, cfgmod.M_JAW, cfgmod.M_STRIKE,
            cfgmod.M_GRIP, cfgmod.M_VOICE0, cfgmod.M_VOICE1) == tuple(range(9))
    assert (cfgmod.NM_DA, cfgmod.NM_5HT, cfgmod.NM_NA, cfgmod.NM_OXT, cfgmod.NM_CORT) == tuple(range(5))
    assert cfgmod.BIN_SINCE_MEAL == 34 and cfgmod.BIN_SINCE_PAIN == 35 and cfgmod.BIN_SPARE == 43
    assert cfgmod.BOUT_JAW == 0 and cfgmod.BOUT_NM == 1
    bs = cfgmod.preset("body_size")
    ns = cfgmod.preset("norm_size")
    assert bs == {**ns, "n_spare_in": ns["n_spare_in"] + 48, "n_spare_out": ns["n_spare_out"] + 12}
    assert cfgmod.preset("body") == {**bs, "body_enabled": True}
    c = small("body_size")
    assert c.n_in == c.body_in0 + 48 and c.n_out == c.body_out0 + 12
    assert c.body_in0 == c.norm_in0 + cfgmod.N_NORM_IN and c.body_out0 == 3 + 6 + 1
    with pytest.raises(ValueError) as e:
        cfgmod.preset("모르는 이름")
    assert "body_size" in str(e.value)


def test_body_config_validation():
    with pytest.raises(ValueError, match="body_size"):
        small("stage4", "norm_size", body_enabled=True)          # 자리가 모자라면 오류
    assert body_cfg().body_enabled
    for bad in (dict(body_cost_jaw=-0.1), dict(body_cost_gland=-1.0), dict(body_arousal_na=-0.1), dict(body_f_leg=1.5),
                dict(body_l_on=-0.1), dict(body_jaw_theta=1.1), dict(body_since_scale=0.0), dict(body_reflex_clip=0.0)):
        with pytest.raises(ValueError):
            body_cfg(**bad)
    # 꺼진 세계는 옛 설정과 같다(기본값 검사만 한다)
    Config().validate()
    small("stage4", "conflict", "norm_size").validate()
    old = {kk: v for kk, v in Config().to_dict().items() if not kk.startswith("body_")}
    Config.from_dict(old).validate()


def test_param_slots_are_untouched_and_body_has_its_own_bundle():
    """P_*·Q_*·F_*·I_*는 칸을 더하지 않는다. 몸의 설정은 body_p에 따로 있다."""
    c = body_cfg()
    fp0, ip0 = k.pack_params(c)
    fs0, isp0 = st.pack_stage_params(c)
    assert k.N_FP == len(fp0) == 80 and k.N_IP == len(ip0) == 37 and st.N_FS == 62 == len(fs0) and st.N_IS == 32 == len(isp0)
    off = small("body_size")
    assert (k.pack_params(off)[0] == fp0).all() and (k.pack_params(off)[1] == ip0).all()
    bp = bd.pack_body_params(c)
    assert len(bp) == bd.N_BP and bp[k.BP_ON] == 1.0 and bp[k.BP_JAW] == 1.0
    assert bp[k.BP_JAW_OUT] == c.body_out0 + BOUT_JAW and bp[k.BP_JAW_BIAS] == 1.5
    refl = bp[k.BP_REFLEX0:k.BP_REFLEX0 + 30].reshape(5, 6)
    want = np.zeros((5, 6))
    want[cfgmod.NM_CORT, cfgmod.RS_PAIN] = 2.0
    want[cfgmod.NM_NA, cfgmod.RS_PAIN] = 2.0
    want[cfgmod.NM_DA, cfgmod.RS_ATE] = 1.5
    want[cfgmod.NM_5HT, cfgmod.RS_ATE] = 0.5
    want[cfgmod.NM_OXT, cfgmod.RS_TOUCH] = 0.3
    assert (refl == want).all()
    assert bd.pack_body_params(small("body_size"))[k.BP_ON] == 0.0
    # 근육 무리별 F / R
    f = bp[bd.BP_F0:bd.BP_F0 + 9]
    r = bp[bd.BP_R0:bd.BP_R0 + 9]
    assert f[cfgmod.M_LEG_FWD] == 0.004 and r[cfgmod.M_LEG_FWD] == 0.002
    assert f[cfgmod.M_JAW] == 0.001 and r[cfgmod.M_JAW] == 0.002
    assert f[cfgmod.M_STRIKE] == 0.05 and r[cfgmod.M_STRIKE] == 0.005
    assert f[cfgmod.M_VOICE0] == 0.004 and r[cfgmod.M_VOICE1] == 0.004


def test_body_fields_registered():
    info = {f[0]: f for f in k.AGENT_FIELDS}
    for name in BODY_SAVED:
        assert info[name][1] is np.float32 and info[name][3] is True, name
        assert name in k.SAVED_FIELDS and k.HASH_DEFAULTS[name] == 0, name
    assert info["musc_a"][2] == ("9",) and info["nm"][2] == ("5",) and info["reflex"][2] == ("5", "6")
    assert info["temp_ref"][2] == ("2",) and info["bal"][2] == ("2",) and info["since"][2] == ("2",)
    assert info["jaw_ok"][1] is np.int8 and info["jaw_ok"][3] is False and k.UNSAVED_DEFAULTS["jaw_ok"] == 1
    assert "jaw_ok" not in k.SAVED_FIELDS
    for name in ("body_p", "body_tot"):
        assert name in k.OTHER_SCRATCH and name not in k.SAVED_FIELDS
    assert rngmod.S_BODY_GENE == 41 and rngmod.S_ENERGY_NOISE == 40


# ======================= 꺼진 세계는 그대로 =======================
def test_body_size_world_keeps_body_fields_default_and_ignores_body_settings():
    a = World(small("stage4", "conflict", "body_size"))
    a.run(250)
    s = a.s
    for name in BODY_SAVED:
        assert (getattr(s, name) == 0).all(), name
    assert (s.jaw_ok == 1).all() and not s.body_tot.any()
    assert s.body_p[k.BP_ON] == 0.0
    assert not any(kk.startswith("body_") for kk in a.summary())
    # 몸 설정은 꺼져 있으면 아무 뜻이 없다: 설정을 바꿔도 해시가 같고, 두 번 돌려도 같다
    b = World(small("stage4", "conflict", "body_size", body_f_leg=0.5, body_jaw_theta=0.9, body_cost_jaw=0.5))
    b.run(250)
    assert a.state_hash() == b.state_hash()
    assert a.s.counters[k.C_BIRTHS] > 0


# ======================= 켠 세계: 장부·이어 돌리기 =======================
def test_body_world_conserves_energy_and_spends_body_costs():
    w = World(body_cfg(season_enabled=True, season_period=120, winter_len=50))
    w.s.bout[:, ACT_ATTACK] = 0.5          # 서로 쳐서 통증·코르티솔·각성의 값도 나오게
    w.run(500)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    sm = w.summary()
    assert sm["pop"] > 20 and sm["births"] > 0
    assert sm["body_cost_muscle"] > 0 and sm["body_cost_hormone"] > 0 and sm["body_cost_arousal"] > 0
    for name in ("da", "5ht", "na", "oxt", "cort"):
        assert 0.0 <= sm[f"body_nm_{name}"] <= 1.0
    assert 0.0 <= sm["body_jaw_shut_frac"] <= 1.0 and sm["body_fatigue_mean"] > 0
    b = w.energy_balance()
    assert abs(b["residual"]) / (b["spawn"] + b["inject"]) < 1e-9


def test_body_world_repeats_and_resume_equals_uncut(tmp_path):
    cfg = body_cfg(season_enabled=True, season_period=120, winter_len=50, huddle_enabled=True)
    w = World(cfg)
    w.s.bout[:, ACT_ATTACK] = 0.5
    w.run(200)
    s = w.s
    assert s.pain[s.alive].any() and s.nm[s.alive].any() and s.musc_a[s.alive].any() and s.temp_ref[s.alive].any()
    arrays = {kk: v.copy() for kk, v in w.state_arrays().items()}
    step0 = w.step_no
    path = ckpt.save(w, tmp_path / "ck")
    w.run(150)
    want = w.state_hash()
    # (1) 배열만 읽어 이어 돌림
    w2 = World(cfg, populate=False)
    w2.step_no = step0
    assert w2.load_arrays(arrays)
    w2.run(150)
    assert w2.state_hash() == want
    # (2) 체크포인트 저장·읽기(저장된 설정으로 세계를 만들고 이어 돌림)
    w3, _ = ckpt.load(path)
    assert w3.s.body_p[k.BP_ON] == 1.0 and w3.state_hash() == json.loads(path.with_suffix(".json").read_text())["state_hash"]
    w3.run(150)
    assert w3.state_hash() == want
    # (3) 같은 설정으로 처음부터 다시 돌려도 같다
    w4 = World(cfg)
    w4.s.bout[:, ACT_ATTACK] = 0.5
    w4.run(350)
    assert w4.state_hash() == want


# ======================= 근육 세 칸 식 =======================
def test_muscle_sags_to_a_third_under_full_effort():
    """온 힘을 계속 쓰면 다리의 일하는 몫이 R ÷ (F + R) = 33%쯤으로 내려앉는다(처음에는 0.7까지 오른다)."""
    w = hand_world()
    s = w.s
    s.energy[:] = 1e6
    first = None
    for t in range(2500):
        s.act[:, ACT_THRUST] = 1.0
        bd.body_act(t, s, w.fp, w.ip, 1.0)
        if first is None:
            first = float(s.act[0, ACT_THRUST])
    force = float(s.act[0, ACT_THRUST])
    assert first == pytest.approx(0.7, abs=1e-6)
    assert force == pytest.approx(0.002 / (0.004 + 0.002), abs=0.03), force
    assert s.musc_a[0, cfgmod.M_LEG_FWD] == pytest.approx(force, abs=1e-6)       # 이득이 없으면(수치 0) 힘 = 일하는 몫
    assert s.musc_f[0, cfgmod.M_LEG_FWD] > 0.6          # 지친 몫이 쌓였다
    assert s.musc_a[0, cfgmod.M_LEG_BACK] == 0.0        # 짝 근육은 안 켜진다
    # 쉬면(명령 0) 지친 몫이 풀려 다시 센 힘을 낸다
    for t in range(1500):
        s.act[:, ACT_THRUST] = 0.0
        bd.body_act(t, s, w.fp, w.ip, 1.0)
    assert s.musc_f[0, cfgmod.M_LEG_FWD] < 0.2
    s.act[:, ACT_THRUST] = 1.0
    bd.body_act(0, s, w.fp, w.ip, 1.0)
    assert float(s.act[0, ACT_THRUST]) > 0.6
    # 상태는 0~1 안에서 A + F ≤ 1
    assert ((s.musc_a >= 0) & (s.musc_f >= 0) & (s.musc_a + s.musc_f <= 1.0 + 1e-6)).all()


def test_strike_muscle_tires_fast_and_antagonists_split_thrust():
    w = hand_world()
    s = w.s
    s.energy[:] = 1e6
    for t in range(400):
        s.act[:, ACT_ATTACK] = 1.0
        s.act[:, ACT_THRUST] = -1.0
        bd.body_act(t, s, w.fp, w.ip, 1.0)
    assert s.musc_a[0, cfgmod.M_STRIKE] == pytest.approx(0.005 / 0.055, abs=0.03)        # 9%
    assert s.musc_a[0, cfgmod.M_LEG_BACK] > 0.2 and s.musc_a[0, cfgmod.M_LEG_FWD] == 0.0
    assert float(s.act[0, ACT_THRUST]) < 0.0                  # 음의 명령 = 뒤 다리의 힘
    assert 0.05 < float(s.act[0, ACT_ATTACK]) < 0.15          # 치는 근육은 9%쯤으로 내려앉는다
    s.musc_a[:] = 0.0
    s.musc_f[:] = 0.0
    s.act[:, ACT_ATTACK] = 0.05                               # 약한 명령은 힘이 문턱(0.05)보다 약해 0
    bd.body_act(0, s, w.fp, w.ip, 1.0)
    assert float(s.act[0, ACT_ATTACK]) == 0.0 and s.musc_a[0, cfgmod.M_STRIKE] > 0.0


def test_muscle_off_leaves_brain_output_as_action():
    w = hand_world(body_muscle=False)
    s = w.s
    rng = np.random.default_rng(3)
    s.act[:] = rng.uniform(-1, 1, s.act.shape).astype(np.float32)
    want = s.act.copy()
    bd.body_act(0, s, w.fp, w.ip, 1.0)
    assert (s.act == want).all() and not s.musc_a.any() and (s.jaw_ok == 1).all()
    assert s.body_p[k.BP_JAW] == 0.0       # 근육이 없으면 턱 문도 없다


# ======================= 턱 =======================
def _jaw_world(**kw):
    w = hand_world(**kw)
    s = w.s
    jo = w.cfg.body_out0 + BOUT_JAW
    s.bout[0, jo] = -5.0          # 턱 명령 0: 닿아도 못 먹는다
    s.bout[1, jo] = 5.0
    for q in range(2):
        assert k._place_food(s, float(s.x[q]), float(s.y[q]), 1.0, k.KIND_A, 0, int(w.cfg.field_cap))
    return w


def test_closed_jaw_cannot_eat_even_when_touching_food():
    w = _jaw_world()
    s = w.s
    w.step()
    assert list(s.jaw_ok) == [0, 1]
    assert s.ate[0] == 0.0 and s.ate[1] == 1.0
    assert s.energy[1] > 3.0 and s.energy[0] < 3.0       # 먹은 쪽만 늘고 닫힌 쪽은 값만 낸다
    assert s.f_alive.sum() == 1 and abs(s.fx[s.f_alive][0] - s.x[0]) < 1e-9
    assert w.summary()["body_jaw_shut_frac"] == 0.5


def test_jaw_gate_can_be_switched_off():
    w = _jaw_world(body_jaw=False)
    w.step()
    assert list(w.s.jaw_ok) == [1, 1] and w.s.ate[0] == 1.0 and w.s.ate[1] == 1.0 and w.s.f_alive.sum() == 0
    w = _jaw_world(body_muscle=False)
    w.step()
    assert w.s.ate[0] == 1.0 and w.s.ate[1] == 1.0


def test_poison_sets_hurt_and_pain_next_step():
    w = hand_world(food_kinds_enabled=True)
    s = w.s
    s.bout[:, w.cfg.body_out0 + BOUT_JAW] = 5.0
    bad = 1 - k.cfg_good_kind(w.cfg, 0)
    assert k._place_food(s, float(s.x[0]), float(s.y[0]), 1.0, bad, 0, int(w.cfg.field_cap))
    w.step()
    assert s.hurt[0] == 1.0 and s.ate[0] == 1.0 and s.hurt[1] == 0.0
    w.step()
    assert s.hurt[0] == 0.0 and s.pain[0] == pytest.approx(0.5)
    assert s.pain[1] == 0.0
    assert s.since[0, 1] == 0.0 and s.since[1, 1] > 0.0


# ======================= 통증·코르티솔 =======================
def test_hit_raises_pain_and_cortisol_and_lowers_strike_force():
    w = hand_world()
    s = w.s
    s.energy[:] = 1e6
    assert not s.nm.any()
    # 한 번 맞는다(다음 스텝 감각에서 통증이 오르고 반사가 코르티솔·노르아드레날린을 올린다)
    s.touch[1] = k.TOUCH_HIT
    bd.body_sense(0, s, w.fp, w.ip)
    in0 = w.cfg.body_in0
    assert s.pain[1] == 1.0 and s.pain[0] == 0.0 and s.obs[1, in0 + cfgmod.BIN_PAIN] == 1.0
    s.touch[1] = 0.0
    bd.body_act(0, s, w.fp, w.ip, 1.0)
    assert s.nm[1, cfgmod.NM_CORT] > 0.015 and s.nm[1, cfgmod.NM_NA] > 0.3 and s.nm[0].sum() == 0.0
    cort_peak = [float(s.nm[1, cfgmod.NM_CORT])]
    for t in range(1, 400):
        bd.body_sense(t, s, w.fp, w.ip)
        bd.body_act(t, s, w.fp, w.ip, 1.0)
        cort_peak.append(float(s.nm[1, cfgmod.NM_CORT]))
    one_hit = max(cort_peak)
    assert 0.08 < one_hit < 0.25, one_hit           # 한 번 맞은 코르티솔의 꼭대기(명세: 약 0.14)
    assert s.pain[1] < 1e-6 and s.nm[1, cfgmod.NM_CORT] < one_hit        # 가라앉는다
    # 여러 번 맞으면 쌓이고, 덜 덤빈다: 같은 명령(치기 1)에서 처음 낸 힘이 맞은 쪽이 작다
    for t in range(6):
        s.touch[1] = k.TOUCH_HIT
        bd.body_sense(1000 + t, s, w.fp, w.ip)
        s.touch[1] = 0.0
        bd.body_act(1000 + t, s, w.fp, w.ip, 1.0)
    assert s.nm[1, cfgmod.NM_CORT] > 0.1 and s.since[1, 1] == 0.0
    s.act[:, ACT_ATTACK] = 0.0
    for t in range(60):                       # 아픔이 가라앉고 노르아드레날린(빠름)은 빠지지만 코르티솔(아주 느림)은 남는다
        bd.body_sense(1100 + t, s, w.fp, w.ip)
        bd.body_act(1100 + t, s, w.fp, w.ip, 1.0)
    assert s.nm[1, cfgmod.NM_NA] < 0.05 and s.nm[1, cfgmod.NM_CORT] > 0.08
    s.musc_a[:] = 0.0
    s.musc_f[:] = 0.0
    s.act[:, ACT_ATTACK] = 1.0
    bd.body_act(2000, s, w.fp, w.ip, 1.0)
    f0, f1 = float(s.act[0, ACT_ATTACK]), float(s.act[1, ACT_ATTACK])
    assert f0 > 0.0 and f1 < f0 * 0.95, (f0, f1)
    # 같은 코르티솔이 번식 명령도 누른다
    s.act[:, ACT_REPRO] = 0.5
    bd.body_act(2001, s, w.fp, w.ip, 1.0)
    assert s.act[0, ACT_REPRO] == pytest.approx(0.5) and s.act[1, ACT_REPRO] < 0.5


def test_pain_and_time_senses_follow_switches():
    w = hand_world(body_pain=False, body_clock=False)
    s = w.s
    s.touch[:] = k.TOUCH_HIT
    bd.body_sense(0, s, w.fp, w.ip)
    in0 = w.cfg.body_in0
    assert s.pain.sum() == 0.0 and s.obs[0, in0 + cfgmod.BIN_PAIN] == 0.0
    assert s.obs[0, in0 + cfgmod.BIN_SINCE_PAIN] == 0.0 and s.since[0, 1] == 0.0       # 시간 감각은 꺼져도 상태는 센다
    w = hand_world()
    s = w.s
    s.ate[0] = 1.0
    for t in range(3):
        bd.body_sense(t, s, w.fp, w.ip)
        s.ate[0] = 0.0
    assert s.since[0, 0] == 2.0 and s.since[1, 0] == 3.0
    assert s.obs[1, w.cfg.body_in0 + cfgmod.BIN_SINCE_MEAL] == pytest.approx(np.tanh(3 / 200.0), abs=1e-6)


def test_balance_and_temperature_inputs():
    w = hand_world()
    s = w.s
    cfg = w.cfg
    in0 = cfg.body_in0
    s.heading[:] = 1.0
    bd.body_sense(5, s, w.fp, w.ip)           # birth_step(0) != 5라 bal은 0에서의 변화로 읽힌다
    assert s.obs[0, in0 + cfgmod.BIN_SPIN] == pytest.approx(1.0 / cfg.max_turn, rel=1e-5)
    s.heading[0] = 1.0 + 0.15
    s.vx[0] = 0.5
    bd.body_sense(6, s, w.fp, w.ip)
    assert s.obs[0, in0 + cfgmod.BIN_SPIN] == pytest.approx(0.15 / cfg.max_turn, rel=1e-3)
    assert s.obs[0, in0 + cfgmod.BIN_ACCEL] == pytest.approx(0.5 / cfg.v_max, rel=1e-5)
    s.heading[0] = 1.15 - 0.2 + 2 * np.pi     # 2π를 넘어 감겨도 −π ~ π로 접는다
    bd.body_sense(7, s, w.fp, w.ip)
    assert s.obs[0, in0 + cfgmod.BIN_SPIN] == pytest.approx(-0.2 / cfg.max_turn, rel=2e-3)
    # 온도: 추위를 적어 두면 다음 스텝에 적응 기준과의 차가 입력으로 나오고 기준이 따라간다
    s.temp_ref[:] = 0.0
    s.temp_ref[0, 1] = 0.5
    bd.body_sense(8, s, w.fp, w.ip)
    assert s.obs[0, in0 + cfgmod.BIN_TEMP] == pytest.approx(0.5) and s.obs[1, in0 + cfgmod.BIN_TEMP] == 0.0
    assert s.temp_ref[0, 0] == pytest.approx(0.005)
    for t in range(9, 600):
        bd.body_sense(t, s, w.fp, w.ip)
    assert s.obs[0, in0 + cfgmod.BIN_TEMP] < 0.01          # 적응한다
    # body_inherit가 이번 스텝의 추위를 적는다(겨울 배수 1.5, 뭉침 0.4면 1.5 × 0.6 − 1)
    s.huddle_cut[0] = 0.4
    bd.body_inherit(3, s, w.fp, w.ip, 1.5)
    assert s.temp_ref[0, 1] == pytest.approx(1.5 * 0.6 - 1.0, abs=1e-6) and s.temp_ref[1, 1] == pytest.approx(0.5)


def test_oxytocin_scales_social_inputs_and_gland_off_keeps_hormones_zero():
    w = hand_world()
    s = w.s
    stage0 = 2 * w.cfg.vision_sectors + cfgmod.N_INTERNAL
    s.nm[0, cfgmod.NM_OXT] = 0.5
    s.obs[:, stage0 + cfgmod.IN_HEAR:stage0 + cfgmod.IN_HEAR + 4] = 0.4
    s.obs[:, stage0 + cfgmod.IN_KIN] = 0.4
    bd.body_sense(1, s, w.fp, w.ip)
    assert s.obs[0, stage0 + cfgmod.IN_KIN] == pytest.approx(0.4 * 1.5) and s.obs[1, stage0 + cfgmod.IN_KIN] == pytest.approx(0.4)
    assert s.obs[0, stage0 + cfgmod.IN_HEAR + 3] == pytest.approx(0.6)
    w = hand_world(body_gland=False)
    s = w.s
    s.touch[:] = k.TOUCH_HIT
    s.act[:, w.cfg.body_out0 + cfgmod.BOUT_NM:w.cfg.body_out0 + cfgmod.BOUT_NM + 5] = 1.0
    for t in range(20):
        bd.body_sense(t, s, w.fp, w.ip)
        bd.body_act(t, s, w.fp, w.ip, 1.0)
    assert not s.nm.any() and s.body_tot[bd.BT_COST_HORMONE] == 0.0 and s.body_tot[bd.BT_COST_AROUSAL] == 0.0


def test_body_gate_replaces_learning_signal_and_has_one_switch():
    w = World(body_cfg())
    s = w.s
    assert w.cfg.body_da_learn
    s.nm[:, cfgmod.NM_DA] = 0.5
    s.da_avg[:] = 0.0
    bd.body_gate(s)
    a = s.alive
    assert np.allclose(s.mod[a], np.tanh(2 * 0.5), atol=1e-6) and np.allclose(s.da_avg[a], 0.01, atol=1e-6)
    # 스위치를 끄면 world.step이 부르지 않는다
    called = []
    orig = bd.body_gate
    bd.body_gate = lambda *a_: (called.append(1), orig(*a_))[1]
    try:
        World(body_cfg(body_da_learn=False)).run(2)
        assert not called
        World(body_cfg()).run(2)
        assert len(called) == 2
    finally:
        bd.body_gate = orig


# ======================= 유전: 반사 =======================
def test_reflex_genes_start_from_defaults_are_inherited_and_mutate():
    w = World(body_cfg())
    s = w.s
    a = s.alive
    bp = s.body_p
    init = bp[k.BP_REFLEX0:k.BP_REFLEX0 + 30].reshape(5, 6).astype(np.float32)
    jo = w.cfg.body_out0 + BOUT_JAW
    assert (s.bout[a, jo] == 1.5).all()                     # 턱 편향
    assert all((s.reflex[q] == init).all() for q in np.flatnonzero(a))
    # 부모 → 자식: 복사는 그대로, 출생 뒤 body_inherit가 변이를 건다
    s.reflex[0, 0, 0] = 3.0
    s.reflex[0, 1, 2] = -0.25
    parent = s.reflex[0].copy()
    step = 5
    j = int(np.flatnonzero(~a)[0])
    k._child(s, 0, j, step, w.fp, w.ip, 1.0, k.BIRTH_NATURAL, 0)
    assert (s.reflex[j] == parent).all() and s.birth_step[j] == step      # 물려받는다(변이 전)
    bd.body_inherit(step, s, w.fp, w.ip, 1.0)
    child = s.reflex[j]
    assert (s.reflex[0] == parent).all()                    # 부모는 안 바뀐다
    diff = (child - parent).ravel()
    assert (diff != 0).sum() >= 28 and np.abs(diff).max() < 0.4 and 0.02 < diff.std() < 0.1
    assert child.max() <= 3.0 and child.min() >= -3.0 and child[0, 0] <= 3.0      # ±3에서 자른다
    # 같은 (씨앗, id, 칸)이면 같은 변이: 다시 같은 부모·같은 id로 하면 같다
    child1 = child.copy()
    s.reflex[j] = parent
    bd.body_inherit(step, s, w.fp, w.ip, 1.0)
    assert (s.reflex[j] == child1).all()
    # 이번 스텝에 안 태어난 개체는 변이하지 않는다
    bd.body_inherit(step + 1, s, w.fp, w.ip, 1.0)
    assert (s.reflex[j] == child1).all()
    # 변이가 꺼져 있으면 그대로
    w = World(body_cfg(mutation_enabled=False))
    s = w.s
    j = int(np.flatnonzero(s.alive)[1])
    before = s.reflex[j].copy()
    bd.body_inherit(0, s, w.fp, w.ip, 1.0)       # 처음 무리도 birth_step == 0
    assert (s.reflex[j] == before).all()


def test_reflex_drifts_in_a_running_world_and_body_off_children_have_none():
    w = World(body_cfg())
    w.run(600)
    s = w.s
    a = s.alive
    init = s.body_p[k.BP_REFLEX0:k.BP_REFLEX0 + 30].reshape(5, 6)
    assert s.counters[k.C_BIRTHS] > 0 and s.gen[a].max() >= 1
    dev = np.abs(s.reflex[a] - init)
    assert dev.max() > 0.05 and dev.mean() < 1.0
    # 몸이 꺼진 세계는 반사가 늘 0
    off = World(small("stage4", "conflict", "body_size"))
    off.run(200)
    assert not off.s.reflex.any()


# ======================= 켜고 끄기(분기) =======================
def test_turning_body_on_and_off_sets_and_clears_state(tmp_path):
    base = small("stage4", "conflict", "body_size")
    w = World(base)
    w.run(60)
    s = w.s
    h_off = w.state_hash()
    on_cfg = Config.from_dict({**base.to_dict(), "body_enabled": True})
    w.set_config(on_cfg)
    a = s.alive
    init = s.body_p[k.BP_REFLEX0:k.BP_REFLEX0 + 30].reshape(5, 6).astype(np.float32)
    assert s.body_p[k.BP_ON] == 1.0
    assert (s.bout[a, on_cfg.body_out0 + BOUT_JAW] == 1.5).all()
    assert all((s.reflex[q] == init).all() for q in np.flatnonzero(a))
    assert np.allclose(s.bal[a, 0], s.heading[a], atol=1e-6) and (s.jaw_ok == 1).all()
    assert w.state_hash() != h_off
    w.s.bout[:, ACT_ATTACK] = 0.5
    w.run(120)
    assert s.musc_a[a].any() and s.nm[s.alive].any()
    assert rel_residual(w) < 1e-9
    # 끈다: 몸 상태와 반사가 지워진다(죽은 칸 포함)
    w.set_config(base)
    for name in BODY_SAVED:
        assert (getattr(w.s, name) == 0).all(), name
    assert (w.s.jaw_ok == 1).all() and w.s.body_p[k.BP_ON] == 0.0
    w.run(30)
    for name in BODY_SAVED:
        assert (getattr(w.s, name) == 0).all(), name
    assert rel_residual(w) < 1e-9
    # 체크포인트에서 갈라 켠다(checkpoint.load가 저장된 설정으로 만든 뒤 set_config를 부른다)
    w0 = World(base)
    w0.run(40)
    path = ckpt.save(w0, tmp_path / "ck")
    wb, _ = ckpt.load(path, on_cfg)
    sb = wb.s
    assert sb.body_p[k.BP_ON] == 1.0 and (sb.bout[sb.alive, on_cfg.body_out0 + BOUT_JAW] == 1.5).all()
    assert all((sb.reflex[q] == init).all() for q in np.flatnonzero(sb.alive))
    wb.run(60)
    assert rel_residual(wb) < 1e-9 and sb.musc_a[sb.alive].any()
    # 같은 체크포인트를 몸 없이 이으면 몸 필드는 그대로 0
    wc, _ = ckpt.load(path, base)
    wc.run(60)
    assert not wc.s.musc_a.any() and not wc.s.reflex.any()
