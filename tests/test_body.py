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
    assert cfgmod.BIN_SINCE_MEAL == 34 and cfgmod.BIN_SINCE_PAIN == 35 and cfgmod.BIN_SEE_HIT == 43 and cfgmod.BIN_SPARE == 44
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
    assert k.N_FP == len(fp0) == 90 and k.N_IP == len(ip0) == 38 and st.N_FS == 64 == len(fs0) and st.N_IS == 33 == len(isp0)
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


def test_jaw_reflex_opens_gate_for_the_hungry_only():
    """뇌줄기 섭식 반사(body_jaw_reflex): 에너지가 이 값 × 저장 상한 아래인 깬 개체는 뇌의 턱 명령이 0이어도 닿은 먹이를 먹는다.
    0(기본) = 옛과 같다 · 문턱 위(배부른 쪽)면 반사가 없다 · 뇌가 닫기 명령(턱 출력 음수)을 내면 반사는 눌린다(앞뇌의 거부권)."""
    def world(**kw):
        w = _jaw_world(**kw)
        w.s.bout[0, w.cfg.body_out0 + BOUT_JAW] = 0.0       # 턱 명령 없음(음수 아님): 턱 힘은 문턱 아래
        return w
    w = world()                                             # 기본 0: 닫힌 쪽은 못 먹는다
    w.step()
    assert Config().body_jaw_reflex == 0.0 and list(w.s.jaw_ok) == [0, 1] and w.s.ate[0] == 0.0
    w = world(body_jaw_reflex=0.5)                          # 에너지 3 < 0.5 × 8: 반사로 먹는다
    e0 = float(w.s.energy[0])
    assert e0 < 0.5 * w.cfg.e_max
    w.step()
    assert list(w.s.jaw_ok) == [1, 1] and w.s.ate[0] == 1.0 and w.s.ate[1] == 1.0 and w.s.f_alive.sum() == 0
    w = world(body_jaw_reflex=0.2)                          # 에너지 3 > 0.2 × 8: 반사 없음
    w.step()
    assert list(w.s.jaw_ok) == [0, 1] and w.s.ate[0] == 0.0
    w = _jaw_world(body_jaw_reflex=0.5)                     # 뇌의 닫기 명령(턱 출력 −5): 배고파도 반사가 안 열린다
    w.step()
    assert list(w.s.jaw_ok) == [0, 1] and w.s.ate[0] == 0.0
    for bad in (-0.1, 1.5):
        with pytest.raises(ValueError):
            body_cfg(body_jaw_reflex=bad)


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


# ======================= 물결 1.5: 몸 쪽 감각 다섯 =======================
SENSE_SW = ("body_sig", "body_dir", "body_face", "body_amount", "body_own")
SENSE_SAVED = ("sig_g", "sig_ng", "bsig", "see_slot", "see_c", "see_sig", "see_face", "face", "lost", "hit_in", "touch_in",
               "ctc_bear", "pain_new", "e_last", "held_last", "own")


def _all_default(s) -> bool:
    for name in SENSE_SAVED:
        v = getattr(s, name)
        if not (v == k.HASH_DEFAULTS[name]).all():
            return False
    return True


def _grid(w):
    """개체 격자를 지금 위치로 다시 짓는다(스텝 밖에서 body_sense · k.sense를 부를 때)."""
    s = w.s
    k.build_grid(s.x, s.y, s.alive, w.fp[k.P_INV_CELL], int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)


def _place(w, q, x, y, hd=0.0):
    w.s.x[q], w.s.y[q], w.s.heading[q] = x, y, hd


def _bin(theta, fov, nsec):
    """제 몸 기준 방위 θ의 시야 칸(시야 밖이면 nsec)."""
    theta = (theta + np.pi) % (2 * np.pi) - np.pi
    if abs(theta) > fov / 2:
        return nsec
    return min(nsec - 1, max(0, int(np.floor((theta + fov / 2) / fov * nsec))))


def test_sense_defaults_preset_and_field_registration():
    c = Config()
    for name in SENSE_SW:
        assert getattr(c, name) is False, name
    assert cfgmod.N_SIG == 8 and cfgmod.N_FACE == 3 and (cfgmod.FACE_PAIN, cfgmod.FACE_FEAR, cfgmod.FACE_ANGER) == (0, 1, 2)
    p = cfgmod.preset("body_sense")
    assert p == {**cfgmod.preset("body"), **{name: True for name in SENSE_SW}}
    c = small("body_sense")
    assert c.body_enabled and all(getattr(c, name) for name in SENSE_SW) and c.n_in == small("body").n_in
    with pytest.raises(ValueError) as e:
        cfgmod.preset("모르는 이름")
    assert "body_sense" in str(e.value)
    info = {f[0]: f for f in k.AGENT_FIELDS}
    for name in SENSE_SAVED:
        assert info[name][3] is True and name in k.SAVED_FIELDS and name in k.HASH_DEFAULTS, name
    assert k.HASH_DEFAULTS["see_slot"] == -1 and all(k.HASH_DEFAULTS[n] == 0 for n in SENSE_SAVED if n != "see_slot")
    for name in ("hit_t", "hit_amt", "hit_dx", "hit_dy"):
        assert info[name][3] is False and name not in k.SAVED_FIELDS
    assert k.UNSAVED_DEFAULTS["hit_t"] == -1
    assert rngmod.S_BODY_SIG == 45 and rngmod.S_BODY_BLUR == 46 and rngmod.S_B2_CLOCK == 44
    # 칸 수를 안 늘린 것: 머리와 P · Q · F · I 칸
    assert k.N_BP_HEAD == 34 and k.N_FP == 90 and k.N_IP == 38
    for bad in (dict(body_pain_ref=0.0), dict(body_sig_blur=-0.1), dict(body_face_up=1.5), dict(body_sig_noise0=0.9),
                dict(body_sig_init=2.0), dict(body_face_cort=-1.0)):
        with pytest.raises(ValueError):
            body_cfg(**bad)
    # 몸이 꺼져 있으면 스위치가 켜져 있어도 뜻이 없다(오류도 없다)
    off = small("body_size", body_sig=True, body_dir=True, body_face=True, body_amount=True, body_own=True)
    off.validate()
    assert bd.pack_body_params(off)[bd.BP_SIG] == 0.0 and bd.pack_body_params(small("body_sense"))[bd.BP_SIG] == 1.0


def test_sense_switches_off_keep_new_fields_default_and_noted_hits_stay_in_scratch():
    w = World(body_cfg())
    w.s.bout[:, ACT_ATTACK] = 0.5          # 서로 쳐서 맞은 기록 긁개가 쓰이게
    w.run(200)
    s = w.s
    assert s.counters[k.C_ATTACKS] > 0 and (s.hit_t >= 0).any()      # 긁개는 쓰였고
    assert _all_default(s)                                            # 저장 필드는 그대로
    assert not any(kk.startswith(("body_sig", "body_face")) for kk in w.summary())
    # 같은 세계를 몸 쪽 감각 설정 숫자만 바꿔 돌려도 해시가 같다(스위치가 꺼져 있으면 숫자는 뜻이 없다)
    w2 = World(body_cfg(body_sig_blur=0.9, body_pain_ref=0.05, body_face_up=0.1))
    w2.s.bout[:, ACT_ATTACK] = 0.5
    w2.run(200)
    assert w.state_hash() == w2.state_hash()


# ---- 서명 ----
def test_signature_is_drawn_per_agent_reproducible_and_bounded():
    w = World(body_cfg(body_sig=True))
    w.step()                                             # 처음 무리: 첫 스텝 끝의 body_inherit가 서명을 뽑는다
    s = w.s
    a = np.flatnonzero(s.alive)
    sg, sv = s.sig_g[a], s.bsig[a]
    assert sg.shape[1] == 8 and (np.abs(sg) <= 1).all() and (np.abs(sv) <= 1).all()
    assert (np.abs(sg).sum(axis=1) > 0).all() and (s.sig_ng[a] == np.float32(w.cfg.body_sig_noise0)).all()
    assert sg.std(axis=0).min() > 0.3 and sv.std(axis=0).min() > 0.3          # 개체마다 다르다(0.5 × 정규 ≈ σ 0.5)
    d = np.linalg.norm(sv[:, None, :] - sv[None, :, :], axis=2)
    assert d[np.triu_indices(len(a), 1)].min() > 0.0
    assert not np.allclose(sg, sv)                                            # 발생 잡음이 더해졌다
    assert w.summary()["body_sig_spread"] == pytest.approx(float(sv.std(axis=0).mean()), rel=1e-6) and w.summary()["body_sig_spread"] > 0.3
    w2 = World(body_cfg(body_sig=True))
    w2.step()
    assert (w2.s.bsig == s.bsig).all() and (w2.s.sig_g == s.sig_g).all()      # 같은 씨앗이면 같다
    w3 = World(body_cfg(body_sig=True, seed=w.cfg.seed + 1))
    w3.step()
    assert not (w3.s.bsig == s.bsig).all()


def test_signature_is_inherited_with_mutation_and_siblings_differ():
    w = World(body_cfg(body_sig=True))
    w.step()
    s = w.s
    step = w.step_no
    free = np.flatnonzero(~s.alive)
    assert len(free) >= 3
    others = [q for q in np.flatnonzero(s.alive) if q != 0]
    parent_g = s.sig_g[0].copy()
    parent_ng = float(s.sig_ng[0])
    kids = [int(free[0]), int(free[1]), int(free[2])]
    for nb, j in enumerate(kids):
        k._child(s, 0, j, step, w.fp, w.ip, 1.0, k.BIRTH_NATURAL, nb)
        assert (s.sig_g[j] == parent_g).all() and s.sig_ng[j] == np.float32(parent_ng) and s.bsig[j].sum() == 0.0   # 변이 전: 그대로 베낀다
    bd.body_inherit(step, s, w.fp, w.ip, 1.0)
    assert (s.sig_g[0] == parent_g).all()                                   # 부모는 안 바뀐다
    dev = [float(np.linalg.norm(s.sig_g[j] - parent_g)) for j in kids]
    strangers = [float(np.linalg.norm(s.sig_g[q] - parent_g)) for q in others]
    assert 0.0 < max(dev) < 0.3 and np.mean(strangers) > 5 * np.mean(dev) and max(dev) < np.percentile(strangers, 5)   # 부모와 가깝고 남보다 훨씬 가깝다
    kg = np.array([s.sig_g[j] for j in kids])
    assert not (kg[0] == kg[1]).all()                                       # 형제의 유전자도 변이가 다르다
    sv = np.array([s.bsig[j] for j in kids])
    sib = [float(np.linalg.norm(sv[0] - sv[1])), float(np.linalg.norm(sv[0] - sv[2])), float(np.linalg.norm(sv[1] - sv[2]))]
    assert min(sib) > 0.05                                                  # 형제의 드러난 서명은 서로 다르다(발생 잡음)
    for j in kids:                                                          # 발생 잡음의 크기도 유전되고 [0, max] 안
        assert abs(float(s.sig_ng[j]) - parent_ng) < 0.12 and 0.0 <= s.sig_ng[j] <= w.cfg.body_sig_noise_max
        assert (np.abs(s.bsig[j]) <= 1.0).all() and (np.abs(s.sig_g[j]) <= 1.0).all()
    ng = np.array([s.sig_ng[j] for j in kids])
    assert len(set(ng.tolist())) == 3
    # 변이가 꺼져 있으면 유전자는 그대로(발생 잡음만 드러남)
    w = World(body_cfg(body_sig=True, mutation_enabled=False))
    w.step()
    s = w.s
    j = int(np.flatnonzero(~s.alive)[0])
    k._child(s, 0, j, w.step_no, w.fp, w.ip, 1.0, k.BIRTH_NATURAL, 0)
    bd.body_inherit(w.step_no, s, w.fp, w.ip, 1.0)
    assert (s.sig_g[j] == s.sig_g[0]).all() and s.sig_ng[j] == s.sig_ng[0] and not (s.bsig[j] == s.bsig[0]).all()


def test_signature_drifts_in_a_running_world_and_stays_valid():
    w = World(body_cfg(body_sig=True))
    w.run(500)
    s = w.s
    a = s.alive
    assert s.counters[k.C_BIRTHS] > 0 and s.gen[a].max() >= 1
    assert (np.abs(s.bsig[a]) <= 1).all() and (s.sig_ng[a] >= 0).all() and (s.sig_ng[a] <= w.cfg.body_sig_noise_max).all()
    assert (np.abs(s.sig_g[a]).sum(axis=1) > 0).all()


# ---- 보이는 서명 ----
def _see_world(**kw):
    w = hand_world(3, body_sig=True, body_face=True, **kw)
    bd.body_init_sig(w.s, w.ip)
    return w


def test_visible_signature_nearest_per_sector_and_blur_with_distance():
    w = _see_world()
    s = w.s
    cfg = w.cfg
    nsec = cfg.vision_sectors
    vr = float(cfg.vision_range)
    # B가 A의 바로 앞 가까이: 중앙 칸들에 B만 보이고 서명이 거의 그대로 보인다
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, 105.0, 100.0, np.pi)         # B는 A를 마주 본다
    _place(w, 2, 20.0, 200.0)
    _grid(w)
    bd.body_sense(1, s, w.fp, w.ip)
    lit = np.flatnonzero(s.see_slot[0] == 1)
    assert len(lit) >= 1 and set(lit) <= {3, 4} and (s.see_slot[0][[q for q in range(nsec) if q not in lit]] == -1).all()
    c_near = 1.0 - (5.0 - 1.0) / vr
    assert (s.see_c[0][lit] == pytest.approx(c_near, abs=1e-6)) and s.see_c[0][[q for q in range(nsec) if q not in lit]].sum() == 0.0
    near_err = np.abs(s.see_sig[0][lit[0]] - s.bsig[1]).mean()
    assert near_err < 0.15
    assert s.see_slot[1].tolist().count(0) >= 1 and s.see_slot[2].max() == -1       # 서로 보이고, 먼 개체 C는 아무도 못 본다
    # 멀리 두면 오차가 더 크다(여러 스텝의 평균)
    def mean_err(dist):
        _place(w, 1, 100.0 + dist, 100.0)
        _grid(w)
        errs = []
        for t in range(2, 42):
            bd.body_sense(t, s, w.fp, w.ip)
            q = int(np.flatnonzero(s.see_slot[0] == 1)[0])
            errs.append(np.abs(s.see_sig[0][q] - s.bsig[1]).mean())
        return float(np.mean(errs))
    e_near, e_far = mean_err(3.0), mean_err(0.85 * vr)
    assert e_near < 0.06 and e_far > 3.0 * e_near and e_far > 0.1, (e_near, e_far)
    # 같은 스텝이면 같은 값(상태 없는 난수)
    bd.body_sense(50, s, w.fp, w.ip)
    v1 = s.see_sig.copy()
    bd.body_sense(50, s, w.fp, w.ip)
    assert (s.see_sig == v1).all()
    # 흐림 0이면 정확히 그 서명
    w.s.body_p[bd.BP_SIG_BLUR] = 0.0
    bd.body_sense(51, s, w.fp, w.ip)
    q = int(np.flatnonzero(s.see_slot[0] == 1)[0])
    assert (s.see_sig[0][q] == s.bsig[1]).all()


def test_visible_signature_behind_and_occlusion_by_nearer_agent():
    w = _see_world()
    s = w.s
    # 등 뒤는 어느 칸에도 안 보인다
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, 92.0, 100.0)
    _place(w, 2, 20.0, 200.0)
    _grid(w)
    bd.body_sense(1, s, w.fp, w.ip)
    assert (s.see_slot[0] == -1).all() and s.see_c[0].sum() == 0.0 and not s.see_sig[0].any()
    assert s.see_slot[1].tolist().count(0) >= 1            # B(방향 0)는 앞쪽의 A를 본다 — 보임은 서로 따로다
    # 같은 방향에 둘: 가까운 쪽만
    _place(w, 1, 108.0, 100.0)
    _place(w, 2, 118.0, 100.0)
    _grid(w)
    bd.body_sense(2, s, w.fp, w.ip)
    seen = set(s.see_slot[0].tolist()) - {-1}
    assert seen == {1}
    # 비스듬히 둘이 갈라 있으면 둘 다 보인다(다른 칸)
    _place(w, 1, 108.0, 106.0)
    _place(w, 2, 108.0, 94.0)
    _grid(w)
    bd.body_sense(3, s, w.fp, w.ip)
    assert set(s.see_slot[0].tolist()) - {-1} == {1, 2}
    # 시야 안 가까움이 같은 칸에서는 더 가까운 쪽이 이긴다
    assert (s.see_c[0] >= 0).all() and ((s.see_slot[0] >= 0) == (s.see_c[0] > 0)).all()


def test_visible_signature_lights_the_same_sectors_as_the_agent_vision_channel():
    w = _see_world()
    s = w.s
    nsec = w.cfg.vision_sectors
    rng = np.random.default_rng(5)
    for trial in range(4):
        for q in range(3):
            _place(w, q, float(rng.uniform(90, 125)), float(rng.uniform(90, 125)), float(rng.uniform(-np.pi, np.pi)))
        _grid(w)
        k.sense(trial, s, w.fp, w.ip)
        bd.body_sense(trial + 1, s, w.fp, w.ip)
        for q in range(3):
            obs_lit = s.obs[q, nsec:2 * nsec] > 0
            assert (obs_lit == (s.see_c[q] > 0)).all(), (trial, q)
            assert np.allclose(s.obs[q, nsec:2 * nsec][obs_lit], s.see_c[q][obs_lit], atol=1e-6)


# ---- 맞은 방위와 통증의 양 ----
def _hit_world(**kw):
    """A(0)를 B(1)가 치는 세계. 구경꾼 C(2)는 멀리 둔다."""
    w = hand_world(3, body_sig=True, body_dir=True, body_face=True, body_amount=True, **kw)
    s = w.s
    bd.body_init_sig(s, w.ip)
    s.bout[1, ACT_ATTACK] = 5.0
    _place(w, 2, 20.0, 200.0)
    w.step()                      # 처음 무리의 첫 스텝은 "태어난" 스텝이라 맞은 기록을 안 옮긴다 — 아무도 안 닿은 채 한 스텝 보낸다
    return w


def _setup_hit(w, theta_deg):
    r = 2.3
    th = np.deg2rad(theta_deg)
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, 100.0 + r * np.cos(th), 100.0 + r * np.sin(th), th + np.pi)
    return th


def test_hit_direction_amount_and_bearing_front_left_and_behind():
    for theta_deg, behind in ((40.0, False), (180.0, True)):
        w = _hit_world()
        s = w.s
        nsec = w.cfg.vision_sectors
        fov = float(w.cfg.vision_fov)
        th = _setup_hit(w, theta_deg)
        e0 = float(s.energy[0])
        w.step()
        assert s.counters[k.C_ATTACKS] >= 1 and s.touch[0] == k.TOUCH_HIT
        dmg = w.cfg.attack_damage * float(s.act[1, ACT_ATTACK])
        assert 0.05 < dmg < 0.2
        assert s.lost[0] == pytest.approx(dmg, rel=1e-4)
        assert s.lost[1] == 0.0 and s.lost[2] == 0.0 and s.hit_in[1].sum() == 0.0
        hin = s.hit_in[0]
        assert hin.sum() == pytest.approx(float(s.lost[0]), rel=1e-5)
        lit = np.flatnonzero(hin > 0)
        assert len(lit) == 1
        want = _bin(th - float(s.heading[0]), fov, nsec)
        assert int(lit[0]) == want == (nsec if behind else 6)
        # 켜진 칸이 A가 B를 보는 시야 칸에 든다(등 뒤면 시야 밖 칸)
        seen_b = np.flatnonzero(s.see_slot[0] == 1)
        if behind:
            assert len(seen_b) == 0 and hin[nsec] > 0
        else:
            assert int(lit[0]) in set(seen_b.tolist())
        # 닿음: 맞기만 했으면 맞은 방위와 같은 칸
        assert s.touch_in[0].sum() == 1.0 and s.touch_in[0][want] == 1.0 and s.touch_in[1].sum() == 0.0
        # 방위 벡터: 제 몸 기준 맞은 쪽의 단위 벡터
        bear = s.ctc_bear[0]
        rel = th - float(s.heading[0])
        assert bear[2] == pytest.approx(np.cos(rel), abs=1e-4) and bear[3] == pytest.approx(np.sin(rel), abs=1e-4)
        assert bear[0] == pytest.approx(bear[2], abs=1e-6) and bear[1] == pytest.approx(bear[3], abs=1e-6)
        assert abs(float(s.energy[0]) - (e0 - dmg)) < 0.05          # 잃은 에너지(기초 대사 등 다른 값은 작다)
        # 다음 스텝: 통증의 양이 잃은 양에 비례해 오른다
        pain0 = float(s.pain[0])
        w.s.bout[1, ACT_ATTACK] = -5.0
        w.step()
        want_pain = w.cfg.body_pain_hit * min(1.0, dmg / w.cfg.body_pain_ref)
        assert s.pain_new[0, 0] == pytest.approx(want_pain * (1.0 - pain0 * (1 - w.cfg.body_pain_decay)), rel=1e-3)
        assert s.pain_new[0, 1] == 0.0 and s.pain_new[1].sum() == 0.0
        assert s.lost[0] == pytest.approx(w.cfg.attack_damage * float(s.act[1, ACT_ATTACK]), rel=1e-4)   # 근육이 천천히 풀려 이번에도 맞았다


def test_pain_amount_scales_with_loss_and_default_stays_flat():
    w = hand_world(2, body_amount=True)
    s = w.s
    for lost, want in ((0.2, 1.0), (0.05, 0.25), (0.4, 1.0), (0.0, 0.0)):
        s.pain[:] = 0.0
        s.lost[:] = 0.0
        s.lost[0] = lost
        s.touch[0] = k.TOUCH_HIT
        bd.body_sense(1, s, w.fp, w.ip)
        assert s.pain_new[0, 0] == pytest.approx(want, abs=1e-6) and s.pain[0] == pytest.approx(want, abs=1e-6), lost
    # 이미 아프면 (1 − 통증)만큼만, 독 몫은 따로
    s.pain[:] = 0.5
    s.lost[0] = 0.1
    s.hurt[0] = 1.0
    s.touch[0] = k.TOUCH_HIT
    bd.body_sense(2, s, w.fp, w.ip)
    p = 0.5 * 0.9
    hitp = 0.5 * (1 - p)
    assert s.pain_new[0, 0] == pytest.approx(hitp, abs=1e-6)
    assert s.pain_new[0, 1] == pytest.approx(0.5 * (1 - p - hitp), abs=1e-6)
    assert s.pain[0] == pytest.approx(p + hitp + s.pain_new[0, 1], abs=1e-6)
    # 스위치가 꺼져 있으면 꼬리표 그대로(맞으면 1 − 통증만큼 오름)이고 pain_new는 안 쓴다
    w = hand_world(2)
    s = w.s
    s.lost[0] = 0.05
    s.touch[0] = k.TOUCH_HIT
    bd.body_sense(1, s, w.fp, w.ip)
    assert s.pain[0] == 1.0 and not s.pain_new.any()
    # 통증 스위치가 꺼져 있으면 pain_new도 0
    w = hand_world(2, body_amount=True, body_pain=False)
    s = w.s
    s.lost[0] = 0.3
    s.touch[0] = k.TOUCH_HIT
    bd.body_sense(1, s, w.fp, w.ip)
    assert not s.pain_new.any() and s.pain[0] == 0.0


def test_orient_hit_turns_to_face_a_striker_outside_the_view():
    """향하기 반사(body_orient_hit): 시야 밖(옆 · 뒤)에서 맞으면 스텝 끝에 맞은 쪽으로 돌아봐 맞은 방위가 시야 가운데 칸에 적히고 다음 스텝에 때린 개체가
    그 칸에 보인다. 시야 안에서 맞으면 안 돈다(꺼진 세계와 같다). body_dir 없이는 못 켠다."""
    with pytest.raises(ValueError, match="body_orient_hit"):
        hand_world(2, body_orient_hit=True)
    for theta_deg, behind in ((40.0, False), (180.0, True), (-100.0, True), (75.0, True)):
        ws = []
        for sw in (False, True):
            w = _hit_world(body_orient_hit=sw)
            th = _setup_hit(w, theta_deg)
            w.step()
            ws.append(w)
        off, on = ws[0].s, ws[1].s
        nsec = ws[1].cfg.vision_sectors
        fov = float(ws[1].cfg.vision_fov)
        assert on.lost[0] > 0 and on.lost[0] == off.lost[0]
        if not behind:                                            # 시야 안: 아무것도 안 바뀐다
            assert on.heading[0] == off.heading[0] and (on.hit_in == off.hit_in).all() and (on.ctc_bear == off.ctc_bear).all()
            continue
        mid = nsec // 2
        assert off.hit_in[0][nsec] > 0 and on.hit_in[0][nsec] == 0.0
        assert on.hit_in[0][mid] == pytest.approx(float(on.lost[0]), rel=1e-5) and on.hit_in[0].sum() == pytest.approx(float(on.lost[0]), rel=1e-5)
        assert on.touch_in[0][mid] == 1.0 and on.touch_in[0].sum() == 1.0
        want = fov / 2 / nsec                                     # 가운데 칸의 한가운데
        rel = th - float(on.heading[0])
        rel = (rel + np.pi) % (2 * np.pi) - np.pi
        assert rel == pytest.approx(want, abs=0.05) and _bin(rel, fov, nsec) == mid
        assert on.ctc_bear[0][2] == pytest.approx(np.cos(want), abs=1e-5) and on.ctc_bear[0][3] == pytest.approx(np.sin(want), abs=1e-5)
        assert on.heading[1] == off.heading[1] and (on.x == off.x).all() and (on.energy == off.energy).all()    # 돈 것은 맞은 개체의 방향뿐
        on.bout[1, ACT_ATTACK] = 0.0
        ws[1].step()                                              # 다음 스텝: 때린 개체가 가운데 칸에 보인다
        assert mid in set(np.flatnonzero(on.see_slot[0] == 1).tolist())


def test_pain_cry_turns_a_bystander_outside_the_view_toward_the_cry():
    """아픔 소리(body_pain_cry) + 소리 쪽 향하기 반사(body_orient_cry): 맞은 개체가 확률 p로 소리를 내고, 반경 안에서 그 소리가 시야 밖이던 구경꾼은
    스텝 끝에 소리 쪽으로 돌아봐 다음 스텝에 맞은 개체를 시야 가운데 칸에서 본다. 시야 안 · 반경 밖 · p = 0 · 스위치 꺼짐은 안 돈다(꺼진 세계와 같다)."""
    with pytest.raises(ValueError, match="body_orient_cry"):
        hand_world(2, body_orient_cry=True)
    with pytest.raises(ValueError, match="body_pain_cry"):
        hand_world(2, body_pain_cry=1.5)

    def run(cx, cy, chd, **kw):
        w = _hit_world(**kw)
        _setup_hit(w, 0.0)                       # A(0)는 (100, 100)에서 오른쪽을 보고, B(1)가 앞에서 친다(A는 시야 안에서 맞아 안 돈다)
        _place(w, 2, cx, cy, chd)                # 구경꾼 C(2)
        w.step()
        return w

    base = run(100.0, 110.0, np.pi / 2)                                              # C는 A의 위쪽 10에서 위를 본다 — A는 등 뒤
    on = run(100.0, 110.0, np.pi / 2, body_pain_cry=1.0, body_orient_cry=True)
    nsec, fov = on.cfg.vision_sectors, float(on.cfg.vision_fov)
    mid = nsec // 2
    assert on.s.lost[0] > 0 and on.s.lost[0] == base.s.lost[0]
    assert base.s.heading[2] == pytest.approx(np.pi / 2)
    rel = (-np.pi / 2 - float(on.s.heading[2]) + np.pi) % (2 * np.pi) - np.pi        # C에서 본 A의 방위(A는 C의 바로 아래)
    assert rel == pytest.approx(fov / 2 / nsec, abs=1e-6) and _bin(rel, fov, nsec) == mid
    for name in ("x", "y", "energy", "lost", "hit_in", "touch_in", "ctc_bear", "pain"):    # 바뀐 것은 C의 방향뿐
        assert (getattr(on.s, name) == getattr(base.s, name)).all(), name
    assert on.s.heading[0] == base.s.heading[0] and on.s.heading[1] == base.s.heading[1]   # 맞은 개체 · 때린 개체는 그대로
    on.s.bout[1, ACT_ATTACK] = 0.0
    on.step()                                                                        # 다음 스텝: 맞은 개체가 C의 가운데 칸에 보인다
    assert mid in set(np.flatnonzero(on.s.see_slot[2] == 0).tolist())

    def same(w):
        return w.s.heading[2] == base.s.heading[2]
    assert same(run(100.0, 110.0, np.pi / 2, body_pain_cry=1.0))                          # 소리만 나고 반사는 꺼짐
    assert same(run(100.0, 110.0, np.pi / 2, body_pain_cry=1e-12, body_orient_cry=True))  # 동전이 안 나오면 소리가 없다
    w = run(100.0, 110.0, -np.pi / 2 + 0.3, body_pain_cry=1.0, body_orient_cry=True)      # 소리가 시야 안: 안 돈다
    assert float(w.s.heading[2]) % (2 * np.pi) == pytest.approx((-np.pi / 2 + 0.3) % (2 * np.pi), abs=1e-12)
    far = run(100.0, 130.0, np.pi / 2, body_pain_cry=1.0, body_orient_cry=True)           # 반경(hear_range 24) 밖: 안 돈다
    assert far.s.heading[2] == pytest.approx(np.pi / 2)
    far = run(100.0, 130.0, np.pi / 2, body_pain_cry=1.0, body_orient_cry=True, body_cry_range=40.0)
    assert abs(float(far.s.heading[2]) - np.pi / 2) > 1.0                                 # 반경을 넓히면 돈다
    # 확률: 동전은 (스텝, 맞은 개체 id)의 상태 없는 해시 — 같은 값을 밖에서 다시 셀 수 있다
    w = _hit_world(body_pain_cry=0.65, body_orient_cry=True)
    seed = int(w.ip[k.Q_SEED])
    turned = 0
    for _ in range(40):
        w.s.energy[:] = 3.0
        _setup_hit(w, 0.0)
        _place(w, 2, 100.0, 110.0, np.pi / 2)
        t = w.step_no
        w.step()
        assert w.s.lost[0] > 0
        coin = rngmod.u01(seed, rngmod.S_BODY_CRY, t, int(w.s.ids[0])) < 0.65
        did = abs(float(w.s.heading[2]) - np.pi / 2) > 1.0
        assert did == coin
        turned += did
    assert 0 < turned < 40


def test_dir_without_amount_and_amount_without_dir_each_write_their_own_fields():
    w = hand_world(2, body_dir=True)
    s = w.s
    s.bout[1, ACT_ATTACK] = 5.0
    w.step()
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, 102.3, 100.0, np.pi)
    w.step()
    assert s.lost[0] > 0 and s.hit_in[0].sum() == pytest.approx(float(s.lost[0]), rel=1e-5) and not s.pain_new.any()
    assert s.hit_in[0][4] > 0 or s.hit_in[0][3] > 0        # 정면
    w = hand_world(2, body_amount=True)
    s = w.s
    s.bout[1, ACT_ATTACK] = 5.0
    w.step()
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, 102.3, 100.0, np.pi)
    w.step()
    assert s.lost[0] > 0 and not s.hit_in.any() and not s.touch_in.any() and not s.ctc_bear.any()


def test_plain_touch_without_hit_points_away_from_the_push():
    w = hand_world(2, body_dir=True)
    s = w.s
    w.step()
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, 101.5, 100.0, 0.0)              # 겹쳐서 밀린다(B가 A의 정면)
    w.step()
    assert s.touch[0] == 1.0 and s.lost[0] == 0.0 and not s.hit_in.any()
    assert s.touch_in[0].sum() == 1.0 and s.touch_in[0][3] + s.touch_in[0][4] == 1.0        # 정면 가운데 칸
    assert s.ctc_bear[0][0] > 0.9 and abs(s.ctc_bear[0][1]) < 0.3 and s.ctc_bear[0][2] == 0.0 and s.ctc_bear[0][3] == 0.0
    assert s.touch_in[1].sum() == 1.0 and s.touch_in[1][w.cfg.vision_sectors] == 1.0     # B는 등으로 닿았다(시야 밖)
    # 닿지 않은 개체는 0
    w.s.x[1] = 150.0
    w.step()
    assert not s.touch_in.any()


# ---- 표정 ----
def test_face_rises_when_hit_decays_slowly_and_bystander_sees_it():
    w = hand_world(3, body_sig=True, body_dir=True, body_face=True, body_amount=True)
    s = w.s
    bd.body_init_sig(s, w.ip)
    s.bout[1, ACT_ATTACK] = 5.0
    w.step()
    # A(0)를 B(1)가 치고, 구경꾼 C(2)는 둘을 비스듬히 바라본다(A와 B가 다른 칸에 보인다)
    _place(w, 0, 100.0, 100.0, 0.0)
    th = np.deg2rad(40.0)
    _place(w, 1, 100.0 + 2.3 * np.cos(th), 100.0 + 2.3 * np.sin(th), th + np.pi)
    mid = np.array([100.0 + 1.15 * np.cos(th), 100.0 + 1.15 * np.sin(th)])
    nvec = np.array([-np.sin(th), np.cos(th)])
    c_pos = mid + 7.0 * nvec
    _place(w, 2, float(c_pos[0]), float(c_pos[1]), float(np.arctan2(*(-nvec[::-1]))))
    w.step()
    face_b = s.face[1].copy()
    assert s.face[0][cfgmod.FACE_PAIN] == 0.0                       # A는 이번 스텝에 맞았고 통증은 다음 스텝 감각에서 오른다
    assert face_b[cfgmod.FACE_ANGER] > 0.4 and face_b[cfgmod.FACE_PAIN] == 0.0   # 치는 B의 공격 각성(근육이 켜지는 만큼 오른다)
    s.bout[1, ACT_ATTACK] = -5.0                                    # B가 그친다
    w.step()
    pain_a = [float(s.face[0][cfgmod.FACE_PAIN])]
    assert pain_a[0] > 0.3
    assert s.face[2].max() < 0.05                                    # 구경꾼은 맞지도 치지도 않았다
    # 구경꾼 C의 시야에 A와 B의 표정이 그대로 보인다(같은 스텝 끝의 값이 아니라 body_sense 시점 = 직전 스텝 끝의 값)
    before = s.face.copy()
    w.step()
    sa = np.flatnonzero(s.see_slot[2] == 0)
    sb = np.flatnonzero(s.see_slot[2] == 1)
    assert len(sa) >= 1 and len(sb) >= 1
    for q in sa:
        assert np.allclose(s.see_face[2, q], before[0], atol=1e-6)
    for q in sb:
        assert np.allclose(s.see_face[2, q], before[1], atol=1e-6)
    assert before[0][cfgmod.FACE_PAIN] > 0.1 and s.see_face[2, sa[0], cfgmod.FACE_PAIN] > 0.1
    # 통증 표정은 천천히 내려간다(여러 스텝에 걸쳐 단조로 줄고, 첫 스텝에 다 사라지지 않는다)
    series = [float(s.face[0][cfgmod.FACE_PAIN])]
    for t in range(40):
        w.step()
        series.append(float(s.face[0][cfgmod.FACE_PAIN]))
    peak = max(series[:3])
    drop = series[3:]
    assert all(b <= a + 1e-6 for a, b in zip(drop, drop[1:]))
    assert drop[0] > 0.5 * peak and drop[-1] < 0.1 * peak and sum(1 for v in drop if v > 0.5 * peak) >= 2


def test_face_targets_and_switches():
    w = hand_world(2, body_face=True)
    s = w.s
    cfg = w.cfg
    # 두려움 = 노르아드레날린 · 코르티솔, 공격 각성 = 치기 근육의 일하는 몫, 통증 = 통증 수치
    s.nm[0, cfgmod.NM_NA] = 0.4
    s.nm[0, cfgmod.NM_CORT] = 0.2
    s.pain[0] = 0.6
    s.musc_a[0, cfgmod.M_STRIKE] = 0.0
    for t in range(60):
        s.nm[0, cfgmod.NM_NA] = 0.4
        s.nm[0, cfgmod.NM_CORT] = 0.2
        s.pain[0] = 0.6
        bd.body_act(t, s, w.fp, w.ip, 1.0)         # 분비 갱신이 수치를 조금 움직인다 — 목표는 갱신 뒤의 수치로 잰다
    assert s.face[0][cfgmod.FACE_PAIN] == pytest.approx(0.6, abs=1e-3)
    want_fear = min(1.0, 1.0 * float(s.nm[0, cfgmod.NM_NA]) + 0.5 * float(s.nm[0, cfgmod.NM_CORT]))
    assert s.face[0][cfgmod.FACE_FEAR] == pytest.approx(want_fear, abs=1e-3) and want_fear > 0.4
    assert s.face[1].sum() < 0.05
    # 오름은 빠르고(0.7) 내림은 느리다(0.2)
    s.face[:] = 0.0
    s.pain[:] = 1.0
    bd.body_act(0, s, w.fp, w.ip, 1.0)
    assert s.face[0][cfgmod.FACE_PAIN] == pytest.approx(0.7, abs=1e-6)
    s.pain[:] = 0.0
    bd.body_act(1, s, w.fp, w.ip, 1.0)
    assert s.face[0][cfgmod.FACE_PAIN] == pytest.approx(0.7 * 0.8, abs=1e-6)
    # 근육이 꺼져 있으면 공격 각성은 뇌의 공격 출력(양의 몫)
    w = hand_world(2, body_face=True, body_muscle=False)
    s = w.s
    s.act[0, ACT_ATTACK] = 0.5
    s.act[1, ACT_ATTACK] = -0.5
    bd.body_act(0, s, w.fp, w.ip, 1.0)
    assert s.face[0][cfgmod.FACE_ANGER] == pytest.approx(0.35, abs=1e-6) and s.face[1][cfgmod.FACE_ANGER] == 0.0
    # 통증 · 분비 스위치가 꺼져 있으면 그 칸의 목표는 0
    w = hand_world(2, body_face=True, body_pain=False, body_gland=False)
    s = w.s
    s.pain[:] = 0.9
    s.nm[:] = 0.9
    bd.body_act(0, s, w.fp, w.ip, 1.0)
    assert s.face[0][cfgmod.FACE_PAIN] == 0.0 and s.face[0][cfgmod.FACE_FEAR] == 0.0
    # 스위치가 꺼져 있으면 아무것도 안 쓴다
    w = hand_world(2)
    w.s.pain[:] = 1.0
    bd.body_act(0, w.s, w.fp, w.ip, 1.0)
    assert not w.s.face.any()


# ---- 든 것 · 에너지 변화 ----
def test_own_energy_change_and_held_value():
    w = hand_world(2, body_own=True)
    s = w.s
    bd.body_sense(0, s, w.fp, w.ip)                       # 처음 무리의 첫 감각: 변화 0
    assert (s.own[:, 0] == 0.0).all() and (s.own[:, 2] == 0.0).all() and (s.e_last == 3.0).all()
    s.energy[0] = 2.5
    s.energy[1] = 3.25
    bd.body_sense(1, s, w.fp, w.ip)
    assert s.own[0, 0] == pytest.approx(-0.5, abs=1e-6) and s.own[1, 0] == pytest.approx(0.25, abs=1e-6)
    assert (s.own[:, 1] == 0.0).all() and (s.own[:, 2] == 0.0).all()
    bd.body_sense(2, s, w.fp, w.ip)                       # 아무 일도 없으면 변화 0
    assert (s.own[:, 0] == 0.0).all()
    # 먹이를 든다: 든 것의 값 = 먹이의 에너지, 변화 = 지난 감각과의 차
    assert k._place_food(s, float(s.x[0]), float(s.y[0]), 1.7, k.KIND_A, 0, int(w.cfg.field_cap))
    j = int(np.flatnonzero(s.f_alive)[0])
    s.a_held[0] = j
    s.f_holder[j] = 0
    bd.body_sense(3, s, w.fp, w.ip)
    assert s.own[0, 1] == pytest.approx(1.7, abs=1e-6) and s.own[0, 2] == pytest.approx(1.7, abs=1e-6) and s.own[1, 1] == 0.0
    bd.body_sense(4, s, w.fp, w.ip)
    assert s.own[0, 1] == pytest.approx(1.7, abs=1e-6) and s.own[0, 2] == pytest.approx(0.0, abs=1e-6)
    # 먹이가 사라졌거나 다른 개체가 들고 있으면 빈손으로 본다
    s.f_alive[j] = False
    bd.body_sense(5, s, w.fp, w.ip)
    assert s.own[0, 1] == 0.0 and s.own[0, 2] == pytest.approx(-1.7, abs=1e-6)
    # 새로 태어난 개체는 변화 0으로 시작
    s.f_alive[j] = False
    s.a_held[0] = -1
    w2 = World(body_cfg(body_own=True))
    w2.step()
    s2 = w2.s
    jj = int(np.flatnonzero(~s2.alive)[0])
    k._child(s2, 0, jj, w2.step_no, w2.fp, w2.ip, 1.0, k.BIRTH_NATURAL, 0)
    s2.energy[jj] = 1.1
    bd.body_inherit(w2.step_no, s2, w2.fp, w2.ip, 1.0)
    assert s2.e_last[jj] == pytest.approx(1.1) and s2.held_last[jj] == 0.0
    w2.step()
    assert s2.own[jj, 0] == pytest.approx(float(s2.energy[jj]) - 1.1 + 0.0, abs=2.0) and abs(s2.own[jj, 0]) < 0.5
    # 스위치가 꺼져 있으면 안 쓴다
    w = hand_world(2)
    w.s.energy[0] = 1.0
    bd.body_sense(1, w.s, w.fp, w.ip)
    assert not w.s.own.any() and not w.s.e_last.any()


# ---- 전부 켠 세계 ----
def test_full_sense_world_conserves_energy_and_resume_equals_uncut(tmp_path):
    cfg = body_cfg("body_sense", season_enabled=True, season_period=120, winter_len=50, huddle_enabled=True)
    w = World(cfg)
    w.s.bout[:, ACT_ATTACK] = 0.5
    w.run(200)
    s = w.s
    a = s.alive
    assert s.bsig[a].any() and s.face[a].any() and s.hit_in[a].any() and s.own[a].any() and s.see_c[a].any() and s.pain_new[a].any()
    assert s.see_sig[a].any() and s.see_face[a].any() and s.touch_in[a].any() and s.ctc_bear[a].any() and s.lost[a].any()
    arrays = {kk: v.copy() for kk, v in w.state_arrays().items()}
    step0 = w.step_no
    path = ckpt.save(w, tmp_path / "ck")
    w.run(120)
    want = w.state_hash()
    w.check_sane()
    assert rel_residual(w) < 1e-9
    sm = w.summary()
    assert sm["pop"] > 10 and "body_sig_spread" in sm and 0.0 <= sm["body_face_mean_pain"] <= 1.0
    assert 0.0 <= sm["body_face_mean_fear"] <= 1.0 and 0.0 <= sm["body_face_mean_anger"] <= 1.0
    bal = w.energy_balance()
    assert abs(bal["residual"]) / (bal["spawn"] + bal["inject"]) < 1e-9
    w2 = World(cfg, populate=False)
    w2.step_no = step0
    assert w2.load_arrays(arrays)
    w2.run(120)
    assert w2.state_hash() == want
    w3, _ = ckpt.load(path)
    assert w3.s.body_p[bd.BP_SIG] == 1.0
    w3.run(120)
    assert w3.state_hash() == want
    w4 = World(cfg)
    w4.s.bout[:, ACT_ATTACK] = 0.5
    w4.run(320)
    assert w4.state_hash() == want


def test_sense_switches_do_not_change_the_world_dynamics():
    """서명 · 방위 · 표정 · 든 것은 뇌 입력에 안 들어가고 비용도 없으니 켜도 개체 수 · 에너지 · 위치가 같다(저장 필드만 늘어난다).
    통증의 양(body_amount)은 통증 수치를 바꿔 호르몬을 거쳐 행동에 닿으므로 여기서 뺀다."""
    base = World(body_cfg(season_enabled=True, season_period=120, winter_len=50))
    sens = World(body_cfg(season_enabled=True, season_period=120, winter_len=50, body_sig=True, body_dir=True, body_face=True,
                          body_own=True))
    for w in (base, sens):
        w.s.bout[:, ACT_ATTACK] = 0.5
        w.run(150)
    a, b = base.s, sens.s
    assert (a.alive == b.alive).all() and (a.ids == b.ids).all()
    assert np.array_equal(a.energy, b.energy) and np.array_equal(a.x, b.x) and np.array_equal(a.pain[a.alive], b.pain[b.alive])
    assert (a.counters[:k.N_COUNTERS_BASE] == b.counters[:k.N_COUNTERS_BASE]).all() and (a.ledger == b.ledger).all()


# ---- 갈라 켜기 · 끄기 ----
def test_turning_senses_on_midway_and_off_again():
    base = body_cfg()
    w = World(base)
    w.s.bout[:, ACT_ATTACK] = 0.5
    w.run(60)
    s = w.s
    assert _all_default(s)
    on = Config.from_dict({**base.to_dict(), **{name: True for name in SENSE_SW}})
    w.set_config(on)
    a = np.flatnonzero(s.alive)
    sv = s.bsig[a]
    assert (np.abs(sv).sum(axis=1) > 0).all() and (np.abs(s.sig_g[a]).sum(axis=1) > 0).all()
    assert (s.sig_ng[a] == np.float32(on.body_sig_noise0)).all()
    d = np.linalg.norm(sv[:, None, :] - sv[None, :, :], axis=2)
    assert d[np.triu_indices(len(a), 1)].min() > 0.0                    # 서로 다른 서명
    assert (s.e_last[a] == s.energy[a]).all() and (s.held_last[a] == 0.0).all()
    assert (np.abs(sv) <= 1).all()
    w.run(120)
    assert s.face[s.alive].any() and s.hit_in[s.alive].any() and s.own[s.alive].any()
    assert rel_residual(w) < 1e-9
    # 하나만 끈다: 그 감각의 필드만 지워진다
    w.set_config(Config.from_dict({**on.to_dict(), "body_face": False}))
    assert not w.s.face.any() and not w.s.see_face.any() and w.s.bsig[w.s.alive].any()
    w.run(20)
    assert not w.s.face.any() and w.s.see_c[w.s.alive].any()
    # 다 끈다(몸은 켠 채): 모든 새 필드가 기본값
    w.set_config(base)
    assert _all_default(w.s)
    w.run(30)
    assert _all_default(w.s) and rel_residual(w) < 1e-9
    # 몸을 통째로 껐다 켜도 같다
    w.set_config(on)
    assert w.s.bsig[w.s.alive].any()
    w.set_config(small("stage4", "conflict", "body_size"))
    assert _all_default(w.s)
