"""인간 재료 뼈대(hum-base) 시험 — 스위치 human_enabled · 설정 묶음 hum_p · 곱 칸 넷(hm_met · hm_spd · hm_frc · hm_brn) ·
신호 칸 아홉 · 환경 신호 hm_env · 뇌 몫 재기(hm_tot) · 통계 칸.

꺼짐 = 옛과 같음은 박아 둔 해시 시험들(test_stages · test_brain2_cb · test_evo_merge · test_attack_team …)이 맡는다. 여기서는 켜 둔 빈 뼈대가 꺼진 세계와 같은지만 본다.

    python3 -m pytest -q tests/test_human_base.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_norm import hand_world, put, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import human, human_body  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

ACT_ATK, ACT_THR = cfgmod.ACT_ATTACK, cfgmod.ACT_THRUST
SIGNALS = ("hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win")
MULTS = ("hm_met", "hm_spd", "hm_frc", "hm_brn")


def cfg_of(**kw):
    return small("stage4", "conflict", **kw)


# ---- 배치 ----
def test_layout_fields_and_blocks():
    info = {f[0]: f for f in k.AGENT_FIELDS}
    names = [f[0] for f in k.AGENT_FIELDS]
    for n in SIGNALS:
        assert info[n][1] == np.float32 and info[n][2] == () and info[n][3] is True      # 저장 · float32
        assert k.HASH_DEFAULTS[n] == 0                                                   # 기본값뿐이면 해시에 안 든다
        assert n in k.SAVED_FIELDS
    for n in MULTS:
        assert info[n][1] == np.float64 and info[n][3] is False and k.UNSAVED_DEFAULTS[n] == 1.0
        assert n not in k.SAVED_FIELDS
    assert names.index("hm_musc") < names.index("b2") and names.index("hm_brn") < names.index("b2g")   # b2 앞
    for n in ("hum_p", "hm_tot", "hm_env"):
        assert n in k.OTHER_SCRATCH and n not in k.SAVED_FIELDS
    w = World(cfg_of())
    assert w.s.hum_p.shape == (human.N_HU,) == (170,) and w.s.hum_p.dtype == np.float64
    assert w.s.hm_tot.shape == (human.N_HT,) and w.s.hm_env.shape == (human.N_HE,) == (8,)
    assert w.s.hm_env[human.HE_LIGHT] == 1.0 and w.s.hm_env[human.HE_TEMP] == 0.0
    for n in MULTS:
        assert (getattr(w.s, n) == 1.0).all() and getattr(w.s, n).dtype == np.float64
    for n in SIGNALS:
        assert (getattr(w.s, n) == 0).all() and getattr(w.s, n).dtype == np.float32
    assert k.N_FP == 91 and k.N_LEDGER == 8                                              # 칸 수를 안 늘렸다
    assert (human.HU_BODY0, human.HU_REPRO0, human.HU_HORM0, human.HU_ENV0, human.N_HU) == (10, 40, 70, 100, 170)
    assert max(human.HU_TEST_MET, human.HU_TEST_SPD, human.HU_TEST_FRC, human.HU_TEST_BRN, human.HU_ADULT_AGE) < human.HU_BODY0


def test_config_defaults_and_pack():
    c = Config()
    assert c.human_enabled is False and (c.hum_test_met, c.hum_test_spd, c.hum_test_frc, c.hum_test_brn) == (1.0, 1.0, 1.0, 1.0)
    p = human.pack_human_params(cfg_of(human_enabled=True, hum_test_met=2.0, hum_test_brn=0.5))
    assert p[human.HU_ON] == 1.0 and p[human.HU_TEST_MET] == 2.0 and p[human.HU_TEST_BRN] == 0.5 and p[human.HU_ADULT_AGE] == c.repro_min_age
    assert not p[human.HU_REPRO0:human.HU_ENV0].any()                                       # 뼈대는 번식 · 호르몬 칸을 안 채운다(몸 구간은 hum-body가, 환경 칸은 환경 가지가 설정값으로 채운다)
    assert human.pack_human_params(cfg_of())[human.HU_ON] == 0.0
    with pytest.raises(ValueError):
        cfg_of(hum_test_frc=0.0)
    cfg = cfg_of()
    assert human.years(cfg, 85.0) == pytest.approx(cfg.max_age) and human.years(cfg, 1.0) == pytest.approx(cfg.max_age / 85.0)


# ---- 켠 빈 뼈대 = 꺼진 세계 ----
@pytest.mark.parametrize("with_b2", [False, True])
def test_on_with_empty_stages_equals_off(with_b2):
    pre = ("stage4", "conflict", "brain2") if with_b2 else ("stage4", "conflict")
    a = World(small(*pre))
    b = World(small(*pre, human_enabled=True))
    a.run(300)
    b.run(300)
    assert a.state_hash() == b.state_hash()
    assert (b.s.hm_met == 1.0).all() and (b.s.hm_brn == 1.0).all()
    assert rel_residual(b) < 1e-9
    # 뇌 몫 재기는 켜짐과 무관하게 늘 세고 같은 값이다
    assert a.s.hm_tot.any() and (a.s.hm_tot == b.s.hm_tot).all()
    if with_b2:
        assert a.s.hm_tot[human.HT_BRAIN_AD] + a.s.hm_tot[human.HT_BRAIN_JUV] > 0


# ---- 곱 칸이 커널에 닿는다 ----
SNAP_NAMES = ("x", "y", "vx", "vy", "heading", "energy", "age") + ("ledger", "hm_tot")


def _snap(s):
    return {n: getattr(s, n).copy() for n in SNAP_NAMES}


def _rewind(s, d):
    for n, v in d.items():
        getattr(s, n)[...] = v


def _move_once(w, **mult):
    s = w.s
    base = _snap(s)
    for n in MULTS:
        getattr(s, n)[:] = mult.get(n, 1.0)
    k.move(s, w.fp, w.ip, 1.0)
    out = (s.ledger.copy(), s.energy.copy(), np.hypot(s.vx, s.vy).copy(), s.hm_tot.copy())
    _rewind(s, base)
    for n in MULTS:
        getattr(s, n)[:] = 1.0
    return out


def _ready(**kw):
    w = hand_world(**kw)
    w.s.act[:, ACT_THR] = 0.3
    w.s.vx[:] = 0.0
    w.s.vy[:] = 0.0
    w.s.huddle_cut[:] = 0.0
    w.s.ledger[:] = 0.0
    w.s.hm_tot[:] = 0.0
    return w


def test_move_met_scales_basal_and_ledger():
    w = _ready()
    L1, E1, _, T1 = _move_once(w)
    L2, E2, _, T2 = _move_once(w, hm_met=2.0)
    assert L2[k.L_BASAL] == 2.0 * L1[k.L_BASAL] > 0.0                                    # 기초 대사 장부가 그 배율
    assert L2[k.L_BRAIN] == L1[k.L_BRAIN] and L2[k.L_MOVE] == L1[k.L_MOVE]
    assert np.allclose(E1 - E2, L1[k.L_BASAL] / w.cfg.init_agents)                       # 개체마다 같은 만큼 더 빠졌다(에너지 = 장부)
    assert T2[human.HT_BASAL_JUV] + T2[human.HT_BASAL_AD] == pytest.approx(L2[k.L_BASAL])  # 재는 장치는 곱한 뒤의 값


def test_move_brn_scales_brain_cost():
    w = _ready()
    L1, _, _, T1 = _move_once(w)
    L2, _, _, T2 = _move_once(w, hm_brn=3.0)
    assert L1[k.L_BRAIN] > 0.0 and L2[k.L_BRAIN] == pytest.approx(3.0 * L1[k.L_BRAIN], rel=1e-12)
    assert L2[k.L_BASAL] == L1[k.L_BASAL]
    assert (T2[human.HT_BRAIN_AD] + T2[human.HT_BRAIN_JUV]) == pytest.approx(L2[k.L_BRAIN], rel=1e-12)


def test_move_spd_caps_and_frc_scales_thrust():
    w = _ready()
    _, _, v1, _ = _move_once(w)
    _, _, vf, _ = _move_once(w, hm_frc=2.0)
    assert v1.max() > 0.0 and w.cfg.v_max > 2.0 * v1.max()                               # 상한에 안 걸리는 크기에서 본다
    assert np.allclose(vf, 2.0 * v1, rtol=1e-12)                                         # 추력 곱이 속도에 그대로
    _, _, vs, _ = _move_once(w, hm_frc=50.0, hm_spd=0.5)
    vm = w.cfg.v_max * 0.5
    a = w.s.alive
    assert (vs[a] <= vm * (1 + 1e-12)).all() and np.allclose(vs[a], vm)                  # 상한이 그 배율
    _, _, vn, _ = _move_once(w, hm_frc=50.0)
    assert np.allclose(vn[a], w.cfg.v_max)


def test_attack_damage_scales_with_attacker_frc():
    out = []
    for frc in (1.0, 2.0):
        w = hand_world()
        put(w, 0, 100.0, 100.0)
        put(w, 4, 101.5, 100.0)
        regrid(w)
        w.s.energy[:] = 1.0
        w.s.hm_frc[:] = 1.0
        w.s.hm_frc[0] = frc
        w.s.hm_frc[4] = 9.0                                                              # 맞는 쪽의 힘 곱은 피해에 안 든다
        w.s.act[:, ACT_ATK] = 0.0
        w.s.act[0, ACT_ATK] = 1.0
        st.attack(1, w.s, w.fs, w.isp)
        out.append(1.0 - float(w.s.energy[4]))
    assert out[0] > 0.0 and out[1] == pytest.approx(2.0 * out[0], rel=1e-12)


# ---- 월드 한 스텝 안의 연결 ----
def test_reset_and_stage_order_and_monkeypatch(monkeypatch):
    calls = []
    from kkumteul import human_env, human_horm
    for mod, tag in ((human_env, "env"), (human_horm, "horm"), (human_body, "body")):
        monkeypatch.setattr(mod, "step", (lambda tag_: (lambda t, s, hu, fp, ip: calls.append((tag_, t))))(tag))
    w = World(cfg_of(human_enabled=True))
    w.s.hm_met[:] = 7.0                                                                  # 쓰레기를 넣어도 스텝 머리에서 1로 돌아온다
    w.s.hm_env[:] = 5.0
    w.step()
    assert [c[0] for c in calls] == ["env", "horm", "body"] and calls[0][1] == 0
    assert (w.s.hm_met == 1.0).all() and w.s.hm_env[human.HE_LIGHT] == 1.0
    w2 = World(cfg_of())                                                                 # 꺼짐은 단계 함수를 안 부른다
    calls.clear()
    w2.step()
    assert not calls


def test_stage_function_can_set_mult_and_ledger_follows(monkeypatch):
    """단계 함수(몸)가 곱 칸을 바꾸면 한 스텝 뒤 기초 대사 장부가 그 배율이고, 오래 돌려도 에너지 장부가 맞다."""
    a = World(cfg_of())
    b = World(cfg_of(human_enabled=True))
    a.step()
    monkeypatch.setattr(human_body, "step", lambda t, s, hu, fp, ip: s.hm_met.__imul__(2.0))
    b.step()
    assert b.s.ledger[k.L_BASAL] == pytest.approx(2.0 * a.s.ledger[k.L_BASAL], rel=1e-12)
    monkeypatch.setattr(human_body, "step", lambda t, s, hu, fp, ip: (s.hm_met.__imul__(1.5), s.hm_brn.__imul__(0.5),
                                                                       s.hm_spd.__imul__(0.8), s.hm_frc.__imul__(1.2)))
    b.run(250)
    b.check_sane()
    assert rel_residual(b) < 1e-9


def test_test_cfg_values_apply_and_conserve():
    c = cfg_of(human_enabled=True, hum_test_met=1.5, hum_test_spd=0.7, hum_test_frc=1.3, hum_test_brn=0.6)
    w = World(c)
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and (w.s.hm_spd == 0.7).all() and (w.s.hm_brn == 0.6).all()
    off = World(cfg_of(hum_test_met=1.5, hum_test_spd=0.7, hum_test_frc=1.3, hum_test_brn=0.6))   # 꺼진 세계에서는 시험 칸이 아무 일도 안 한다
    ref = World(cfg_of())
    off.run(300)
    ref.run(300)
    assert off.state_hash() == ref.state_hash()


def test_set_config_turns_on_midway():
    w = World(cfg_of())
    w.run(20)
    assert w.s.hum_p[human.HU_ON] == 0.0
    w.set_config(cfg_of(human_enabled=True, hum_test_met=2.0))
    assert w.s.hum_p[human.HU_ON] == 1.0 and w.s.hum_p[human.HU_TEST_MET] == 2.0
    w.run(5)
    assert (w.s.hm_met == 2.0).all()


# ---- 이어 돌리기 ----
def test_checkpoint_resume_equals_straight(tmp_path):
    c = small("stage4", "conflict", "brain2", human_enabled=True, hum_test_met=1.25, hum_test_brn=0.8)
    a = World(c)
    a.run(150)
    # 신호 칸(저장 칸)에 값을 써 두면 이어 읽어도 남는지 본다 — 빈 뼈대는 이 칸을 안 바꾸므로 같은 값이 이어져야 한다
    idx = np.flatnonzero(a.s.alive)[:5]
    a.s.hm_T[idx] = 0.5
    a.s.hm_musc[idx] = 1.25
    path = ckpt.save(a, tmp_path / "ck")
    b, meta = ckpt.load(path)
    assert b.state_hash() == a.state_hash()
    assert (b.s.hm_T[idx] == 0.5).all() and (b.s.hm_musc[idx] == 1.25).all()
    assert b.s.hum_p[human.HU_ON] == 1.0
    a.run(150)
    b.run(150)
    assert a.state_hash() == b.state_hash()


def test_old_checkpoint_without_keys_fills_defaults():
    w = World(small("stage4", "conflict"))
    w.run(30)
    arrays = {n: v for n, v in w.state_arrays().items() if n not in SIGNALS}              # 옛 체크포인트: 이 키가 없다
    w2 = World(small("stage4", "conflict"), populate=False)
    w2.load_arrays(arrays)
    for n in SIGNALS:
        assert (getattr(w2.s, n) == 0).all()
    assert w2.state_hash() == w.state_hash()


# ---- 통계 ----
def test_summary_brain_frac_window_and_sex_medians():
    w = World(small("stage4", "conflict", "brain2", sex_enabled=True, mate_range=24.0))
    w.run(120)
    s1 = w.summary()
    assert "brain_frac_adult" in s1 or "brain_frac_juv" in s1
    for key in ("brain_frac_adult", "brain_frac_juv"):
        if key in s1:
            assert 0.0 < s1[key] < 1.0
    for key in ("age_med_f", "age_med_m", "e_med_f", "e_med_m"):
        assert key in s1 and np.isfinite(s1[key])
    a = w.s.alive
    assert s1["age_med_f"] == float(np.median(w.s.age[a & (w.s.sex == 1)]))
    assert s1["e_med_m"] == float(np.median(w.s.energy[a & (w.s.sex == 2)]))
    # 창: 곁다리 호출(window=False)은 창을 안 끊고, 다음 줄은 지난 줄 이후만 본다
    w.run(60)
    d = w.s.hm_tot - w.hm_prev
    s2 = w.summary(window=False)
    s3 = w.summary()
    assert s2.get("brain_frac_adult") == s3.get("brain_frac_adult")
    if "brain_frac_adult" in s3:
        assert s3["brain_frac_adult"] == pytest.approx(d[human.HT_BRAIN_AD] / (d[human.HT_BASAL_AD] + d[human.HT_BRAIN_AD]))
    nosex = World(small("stage4", "conflict")).summary()
    assert "age_med_f" not in nosex
