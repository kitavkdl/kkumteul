"""인간 재료 — 호르몬(hum-horm) 시험: 테스토스테론 곡선 · 돌봄 호르몬 계기 · 보상이 운동 출력을 안 바꿈 · 울음 · 신생아 반사(어미 냄새 쪽 돌기) ·
친족 단서 · 면역 함수 · 통계 칸 · 꺼짐 = 옛과 같음 · 이어 돌리기 · 에너지 장부.

    python3 -m pytest -q tests/test_human_horm.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_norm import hand_world, put, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import human, human_horm as hh  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

ON = dict(human_enabled=True, hum_horm_enabled=True)


def hw(**kw):
    """호르몬이 켜진 손 세계(8마리 · 서로 25 간격 · 먹이 없음)."""
    return hand_world(**{**ON, **kw})


def stepn(w, n=1):
    for t in range(n):
        regrid(w)
        hh.step(t, w.s, w.s.hum_p, w.fp, w.ip)


def yrs(w, y):
    return human.years(w.cfg, y)


# ---- 설정 · 배치 ----
def test_config_pack_and_validation():
    c = Config()
    assert c.hum_horm_enabled is False
    cfg = small("stage4", "conflict", **ON)
    p = human.pack_human_params(cfg)
    assert p[hh.HU_HORM_ON] == 1.0 and p[hh.HU_T_PUB] == pytest.approx(human.years(cfg, 14.0))
    assert p[hh.HU_T_TAU] == pytest.approx(human.years(cfg, 2.0)) and p[hh.HU_HEAR_R] == cfg.hear_range
    assert hh.HU_HORM_ON >= human.HU_HORM0 and hh.HU_HEAR_R < human.HU_HORM_END               # 호르몬 구간 70 ~ 99 안
    assert not human.pack_human_params(small("stage4", "conflict", human_enabled=True))[human.HU_HORM0:human.HU_HORM_END].any()   # 꺼짐 = 칸이 0
    for bad in (dict(hum_T_male=1.5), dict(hum_cry_ch=2), dict(hum_cry_hunger=0.0), dict(hum_wean_y=0.0), dict(hum_oxt_suck=-0.1)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", **ON, **bad)
    with pytest.raises(ValueError):
        small("stage4", "conflict", hum_horm_enabled=True)                                     # human_enabled 없이는 못 켠다


def test_layout_and_rng_untouched():
    info = {f[0]: f for f in k.AGENT_FIELDS}
    names = [f[0] for f in k.AGENT_FIELDS]
    assert info["hm_imprint"][1] == np.float32 and info["hm_imprint"][3] is True and k.HASH_DEFAULTS["hm_imprint"] == 0
    for n in ("hm_out", "hm_sns"):
        assert info[n][1] == np.float64 and info[n][3] is False
    assert names.index("hm_win") < names.index("hm_imprint") < names.index("b2")
    assert (cfgmod.BIN_GONAD, cfgmod.BIN_KIN, cfgmod.BIN_MOM_C, cfgmod.BIN_MOM_S) == (42, 44, 45, 46) and cfgmod.N_BODY_IN == 48
    assert b2.N_BI == b2.BI_DISLIKE + 1 and b2.BI_DISLIKE == b2.BI_ORX + 1 and b2.BI_ORX == b2.BI_CARE + 1 and b2.BI_RFX_C == b2.BI_AGE + 1


# ---- 꺼짐 = 옛과 같음 ----
def test_off_equals_old_with_brain2():
    a = World(small("stage4", "conflict", "brain2", sex_enabled=True))
    b = World(small("stage4", "conflict", "brain2", sex_enabled=True, human_enabled=True))     # 호르몬 스위치는 꺼짐
    a.run(150)
    b.run(150)
    assert a.state_hash() == b.state_hash()
    assert not b.s.hm_imprint.any() and not b.s.hm_out.any() and not b.s.hm_sns.any()
    assert "hm_T_f" not in b.summary() and "cry_n" not in b.summary()


# ---- J. 테스토스테론 ----
def test_T_curve_by_age_and_sex():
    w = hw()
    s = w.s
    cfg = w.cfg
    ages = [0, int(yrs(w, 20)), int(yrs(w, 20)), int(yrs(w, 20))]
    sexes = [1, 2, 1, 0]
    for q in range(4):
        s.age[q], s.sex[q] = ages[q], sexes[q]
    s.alive[4:] = False
    stepn(w, 1500)
    T = s.hm_T.astype(float)
    assert T[0] == pytest.approx(cfg.hum_T_pre, rel=1e-4)                                      # 사춘기 앞
    assert T[1] == pytest.approx(cfg.hum_T_male, rel=1e-4)                                     # 어른 수컷
    assert T[2] == pytest.approx(cfg.hum_T_female, rel=1e-4) and T[3] == pytest.approx(cfg.hum_T_female, rel=1e-4)   # 암컷 · 무성
    assert T[1] / T[2] == pytest.approx(15.0, rel=1e-3)
    assert (T[:4] > 0).all() and (T <= 1.0).all()


def test_T_rises_on_age_crossing_slowly():
    w = hw()
    s = w.s
    s.alive[1:] = False
    s.sex[0] = 2
    s.age[0] = int(yrs(w, 14)) - 2
    stepn(w, 10)
    t0 = float(s.hm_T[0])
    s.age[0] = int(yrs(w, 14)) + 5
    stepn(w, 40)
    t1 = float(s.hm_T[0])
    assert t1 > t0 + 0.02 and t1 < 0.5 * w.cfg.hum_T_male                                      # 갑자기 뛰지 않고 hum_T_tau_y에 걸쳐 오른다


def test_T_win_loss_bump_and_clears():
    w = hw()
    s = w.s
    s.alive[3:] = False
    for q in range(3):
        s.sex[q], s.age[q] = 2, int(yrs(w, 20))
    stepn(w, 1500)
    base = float(s.hm_T[0])
    s.hm_win[:3] = (1.0, -1.0, 0.0)
    stepn(w, 1)
    T = s.hm_T.astype(float)
    assert T[0] == pytest.approx(base * (1 + w.cfg.hum_T_win), rel=1e-3) and T[1] == pytest.approx(base * (1 - w.cfg.hum_T_win), rel=1e-3)
    assert T[2] == pytest.approx(base, rel=1e-4) and (s.hm_win[:3] == 0.0).all()                # 읽고 0으로
    stepn(w, 1500)
    assert s.hm_T[0] == pytest.approx(base, rel=1e-3)                                           # 잠깐 — 바탕으로 돌아온다


def test_T_infant_sick_stress_lower_it():
    w = hw()
    s = w.s
    s.alive[4:] = False
    for q in range(4):
        s.sex[q], s.age[q] = 2, int(yrs(w, 20))
    s.hm_inf[1] = 1.0
    s.hm_sick[2] = 1.0
    s.nm[3, cfgmod.NM_CORT] = 1.0
    stepn(w, 2500)
    T = s.hm_T.astype(float)
    cfg = w.cfg
    assert T[1] == pytest.approx(T[0] * (1 - cfg.hum_T_infant), rel=1e-3)                       # 아기와 오래 닿음: −30%
    assert T[2] == pytest.approx(T[0] * (1 - cfg.hum_T_sick), rel=1e-3)
    assert T[3] == pytest.approx(T[0] * (1 - cfg.hum_T_cort), rel=1e-3)


def test_attack_writes_win_loss_only_when_on():
    for on, exp in ((True, (1.0, -1.0)), (False, (0.0, 0.0))):
        w = hand_world(**(ON if on else dict(human_enabled=True)))
        put(w, 0, 100.0, 100.0)
        put(w, 4, 101.5, 100.0)
        regrid(w)
        w.s.energy[:] = 1.0
        w.s.act[:] = 0.0
        w.s.act[0, cfgmod.ACT_ATTACK] = 1.0
        st.attack(1, w.s, w.fs, w.isp)
        assert float(w.s.energy[4]) < 1.0
        assert (float(w.s.hm_win[0]), float(w.s.hm_win[4])) == exp


# ---- K. 돌봄 호르몬 ----
def test_oxytocin_triggers_and_prolactin():
    w = hw()
    s = w.s
    s.alive[4:] = False
    for q in range(4):
        s.age[q] = int(yrs(w, 25))
    s.age[3] = 5                                                                                # 미숙 개체
    s.hm_birth[0] = 1.0
    s.hm_suck[1] = 0.5
    s.hm_inf[2] = 1.0
    s.hm_birth[3] = 1.0
    s.hm_suck[3] = 1.0
    stepn(w, 1)
    cfg = w.cfg
    o = s.hm_out[:, 3]
    assert o[0] == pytest.approx(cfg.hum_oxt_birth) and o[1] == pytest.approx(cfg.hum_oxt_suck * 0.5) and o[2] == pytest.approx(cfg.hum_oxt_infant)
    assert o[3] == pytest.approx(cfg.hum_oxt_birth + cfg.hum_oxt_suck)                          # 빠는 쪽도 옥시토신(암수 · 미숙 모두)
    assert s.hm_prl[0] >= cfg.hum_prl_birth - 1e-6                                              # 출산 때 프로락틴 바닥
    assert s.hm_prl[1] == pytest.approx(cfg.hum_prl_up * 0.5, rel=0.1) and s.hm_prl[2] == 0.0 and s.hm_prl[3] == 0.0   # 미숙은 0
    assert not s.hm_out[:4, [1, 4]].any()                                                       # 세로토닌 · 코르티솔 항은 안 건드린다(옥시토신 길로만)
    s.hm_birth[:] = 0.0
    s.hm_suck[:] = 0.0
    p0 = float(s.hm_prl[0])
    stepn(w, int(yrs(w, 0.1)) * 3)
    assert 0.0 < float(s.hm_prl[0]) < 0.2 * p0                                                  # 내림
    s.hm_suck[1] = 1.0
    stepn(w, 200)
    tau = max(human.years(cfg, cfg.hum_prl_tau_y), 1.0)
    assert float(s.hm_prl[1]) == pytest.approx(cfg.hum_prl_up / (cfg.hum_prl_up + 1.0 / tau), rel=1e-3)   # 젖을 계속 물리면 오른 채 머문다(평형)


def test_care_reward_signal():
    w = hw()
    s = w.s
    s.alive[3:] = False
    for q in range(3):
        s.age[q] = int(yrs(w, 25))
    s.nm[:3, cfgmod.NM_OXT] = 0.5
    s.hm_prl[:3] = 0.5
    s.hm_inf[0] = 1.0                                                                           # 닿음
    s.hm_suck[1] = 1.0                                                                          # 젖 물림
    stepn(w, 1)
    cfg = w.cfg
    care = s.hm_out[:3, 5]
    assert care[0] > 0 and care[1] > 0 and care[2] == 0.0                                       # 닿지 않으면 보상 없음
    assert s.hm_out[0, 0] == care[0] and s.hm_out[0, hh.HO_CARE] == care[0]                     # 도파민 항 · 아편계 항 둘 다
    assert care[0] == pytest.approx(cfg.hum_care_reward * (0.5 + float(s.hm_prl[0])) * 1.0, rel=1e-3)
    assert not s.hm_out[:3, [hh.HO_RFX_C, hh.HO_RFX_S]].any()                                   # 운동 쪽 충동은 이 값이 아니다


# ---- L. 면역 · 스트레스 ----
def test_immune_factor():
    w = hw()
    s = w.s
    s.nm[:, cfgmod.NM_CORT] = 0.0
    s.nm[1, cfgmod.NM_CORT] = 1.0
    f = hh.immune_factor(s, s.hum_p)
    assert f[0] == 1.0 and f[1] == pytest.approx(1.0 - w.cfg.hum_cort_immune)
    assert hh.slow_stress(s)[1] == 1.0


# ---- M. 울음 ----
def test_cry_by_age_and_listener_arousal_only():
    w = hw()
    s = w.s
    s.alive[3:] = False
    s.energy[:] = 8.0
    for q in range(3):
        s.age[q] = 0
    s.energy[0] = 0.0                                                                           # 굶주린 아기
    put(w, 0, 100.0, 100.0)
    put(w, 1, 108.0, 100.0)                                                                     # 듣는 개체(배부름 · 어른)
    put(w, 2, 180.0, 180.0)                                                                     # 멀리
    s.age[1] = int(yrs(w, 30))
    s.age[2] = int(yrs(w, 30))
    stepn(w, 1)
    ch = w.cfg.hum_cry_ch
    assert s.sig[0, ch] == pytest.approx(1.0) and s.sig[0, 1 - ch] == 0.0 and s.sig[1, ch] == 0.0
    assert s.hm_out[1, 2] > 0.0 and s.hm_out[2, 2] == 0.0 and s.hm_out[0, 2] == 0.0             # 곁 개체의 노르아드레날린 항만
    assert not s.hm_out[1, [0, 1, 3, 4]].any() and not s.hm_out[1, [hh.HO_RFX_C, hh.HO_RFX_S]].any()   # 행동 쪽은 안 건드림
    # 나이에 곧게 줄어 hum_cry_y에 0
    steps = human.years(w.cfg, w.cfg.hum_cry_y)
    lv = []
    for a in (0, int(steps / 2), int(steps) + 1, int(steps * 3)):
        s.age[0] = a
        lv.append(float(hh.cry_level(s, s.hum_p, w.fp)[0]))
    assert lv[0] == pytest.approx(1.0) and lv[1] == pytest.approx(0.5, abs=0.01) and lv[2] == 0.0 and lv[3] == 0.0
    s.age[0] = 0
    s.energy[0] = 8.0
    s.pain[0] = 0.6                                                                             # 통증도 샌다
    assert hh.cry_level(s, s.hum_p, w.fp)[0] == pytest.approx(0.6)
    s.pain[0] = 0.0
    assert hh.cry_level(s, s.hum_p, w.fp)[0] == 0.0                                             # 배부르고 안 아프면 안 운다


# ---- M. 신생아 반사 · N. 친족 단서 ----
def _mother_baby(w, mx, my, heading=0.0, baby_age=0):
    s = w.s
    s.alive[3:] = False
    s.bsig[:] = 0.0
    rng = np.random.default_rng(3)
    sig_m = rng.normal(0, 0.5, 8).astype(np.float32)
    s.bsig[0] = sig_m
    s.bsig[1] = sig_m + 0.05                                                                    # 아기(어미와 닮음)
    s.bsig[2] = (sig_m + 3.0).astype(np.float32)                                                # 남
    s.parent[1] = s.ids[0]
    s.age[0] = int(yrs(w, 30))
    s.age[1] = baby_age
    s.age[2] = int(yrs(w, 30))
    s.energy[:] = 8.0
    put(w, 1, 100.0, 100.0)
    put(w, 0, mx, my)
    put(w, 2, 1000.0 % 256, 200.0)
    s.heading[:] = heading
    s.hm_imprint[:] = 0.0


def test_imprint_and_bearing_toward_mother():
    w = hw()
    s = w.s
    _mother_baby(w, 104.0, 100.0)                                                               # 어미가 정면 4 앞
    stepn(w, 1)
    assert np.allclose(s.hm_imprint[1], s.bsig[0]) and not s.hm_imprint[0].any()                # 태어날 때 한 번 각인
    cfg = w.cfg
    wgt = 1.0 - 4.0 / cfg.hum_smell_r
    assert s.hm_sns[1, 1] == pytest.approx(wgt, rel=1e-6) and s.hm_sns[1, 2] == pytest.approx(0.0, abs=1e-9)   # 방위 cos · sin(감각)
    assert s.hm_out[1, hh.HO_RFX_C] == pytest.approx(cfg.hum_reflex_gain * wgt, rel=1e-6) and abs(s.hm_out[1, hh.HO_RFX_S]) < 1e-9
    assert s.hm_out[0, hh.HO_RFX_C] == 0.0                                                      # 어른은 반사가 없다
    # 어미가 왼쪽(+y)이면 sin 성분
    _mother_baby(w, 100.0, 104.0)
    stepn(w, 1)
    assert s.hm_out[1, hh.HO_RFX_S] > 0.5 * wgt and abs(s.hm_out[1, hh.HO_RFX_C]) < 1e-9
    # 어미가 냄새 거리 밖이면 없음 · 닮지 않은 개체(남)는 어미로 안 친다
    _mother_baby(w, 100.0 + cfg.hum_smell_r + 1.0, 100.0)
    put(w, 2, 103.0, 100.0)
    stepn(w, 1)
    assert s.hm_out[1, hh.HO_RFX_C] == 0.0 and s.hm_sns[1, 1] == 0.0
    # 이미 각인한 개체는 다시 안 덮는다(어미가 죽어 없어져도 서명은 남는다)
    _mother_baby(w, 104.0, 100.0)
    stepn(w, 1)
    keep = s.hm_imprint[1].copy()
    s.bsig[0] += 5.0
    stepn(w, 1)
    assert np.array_equal(s.hm_imprint[1], keep)


def test_reflex_gain_fades_with_age_and_grasp_function():
    w = hw()
    s = w.s
    cfg = w.cfg
    wean = human.years(cfg, cfg.hum_wean_y)
    gains = []
    for a in (0, int(wean / 2), int(wean) + 1):
        _mother_baby(w, 104.0, 100.0, baby_age=a)
        s.hm_imprint[1] = s.bsig[0]
        stepn(w, 1)
        gains.append(float(s.hm_out[1, hh.HO_RFX_C]))
    assert gains[0] > gains[1] > 0.0 and gains[1] == pytest.approx(0.5 * gains[0], rel=0.01) and gains[2] == 0.0
    assert s.hm_sns[1, 1] > 0.0                                                                 # 감각(방위)은 나이에 안 줄어든다
    hu = s.hum_p
    gs = human.years(cfg, cfg.hum_reflex_y)
    assert hh.grasp_reflex(0, hu) == 1.0 and hh.grasp_reflex(gs, hu) == 0.0 and hh.grasp_reflex(gs / 2, hu) == pytest.approx(0.5)
    assert hh.grasp_reflex(np.array([0, 10 * gs]), hu).tolist() == [1.0, 0.0]


def test_kin_cue_is_similarity_only():
    w = hw()
    s = w.s
    s.alive[3:] = False
    s.bsig[:] = 0.0
    s.bsig[2] = 3.0
    put(w, 0, 100.0, 100.0)
    put(w, 1, 103.0, 100.0)                                                                     # 닮은(같은 서명) 이웃
    put(w, 2, 200.0, 200.0)
    stepn(w, 1)
    assert s.hm_sns[0, 0] == pytest.approx(1.0) and s.hm_sns[1, 0] == pytest.approx(1.0) and s.hm_sns[2, 0] == 0.0   # 곁에 아무도 없으면 0
    put(w, 2, 100.0, 104.0)                                                                     # 남(서명 거리 3√8 ≫ 기준)이 가장 가까운 이웃
    put(w, 1, 150.0, 150.0)
    stepn(w, 1)
    assert s.hm_sns[0, 0] == 0.0 and s.hm_sns[2, 0] == 0.0                                      # 닮음만 준다(좋고 싫음 값은 없다)
    s.bsig[2] = 1.0                                                                             # 서명 거리 √8 ≈ 2.83 → 1 − 2.83 ÷ 2 < 0
    s.bsig[2] = 0.3
    stepn(w, 1)
    assert 0.0 < s.hm_sns[0, 0] < 1.0 and s.hm_sns[0, 0] == pytest.approx(1.0 - 0.3 * np.sqrt(8) / w.cfg.hum_kin_ref)


# ---- 뇌 2.0: 보상은 아편계로만 · 어미 냄새 충동은 문 문턱으로만 ----
def _lab_step(care=0.0, rfx_c=0.0, rfx_s=0.0, orx=0.0):
    lab = Lab(n=1)
    obs = np.zeros((1, lab.cfg.n_in), dtype=np.float32)
    bd = np.zeros((1, b2.N_BI))
    bd[0, b2.BI_ENERGY] = 1.0
    bd[0, b2.BI_CARE], bd[0, b2.BI_RFX_C], bd[0, b2.BI_RFX_S], bd[0, b2.BI_ORX] = care, rfx_c, rfx_s, orx
    act = lab.step(obs, bd)
    return lab, act


def test_care_reward_only_moves_opioid_burst_not_first_motor_output():
    l0, a0 = _lab_step(0.0)
    l1, a1 = _lab_step(1.0)
    assert l1.block("nm_burst")[0, b2.NM_OPI] > l0.block("nm_burst")[0, b2.NM_OPI]
    assert np.array_equal(a0, a1)                                                                # 같은 뇌 입력 → 같은 운동 출력(보상 신호는 뇌를 거쳐서만 닿는다)
    others = [b2.NM_DA, b2.NM_5HT, b2.NM_NA, b2.NM_OXT, b2.NM_CORT]
    assert np.array_equal(l0.block("nm_burst")[0, others], l1.block("nm_burst")[0, others])
    lx, _ = _lab_step(-5.0)                                                                      # 음수는 0으로 자른다
    assert lx.block("nm_burst")[0, b2.NM_OPI] == l0.block("nm_burst")[0, b2.NM_OPI]


def test_reflex_push_goes_through_gate_threshold_and_can_lose():
    l0, _ = _lab_step()
    lf, _ = _lab_step(rfx_c=1.0)
    g0, gf = l0.block("gate")[0], lf.block("gate")[0]
    assert gf[b2.CH_FWD] > g0[b2.CH_FWD] and gf[b2.CH_BACK] < g0[b2.CH_BACK]                     # 정면 어미 → 앞 문 열림 · 뒤 문 닫힘
    ls, _ = _lab_step(rfx_s=1.0)
    gs = ls.block("gate")[0]
    assert gs[b2.CH_LEFT] > g0[b2.CH_LEFT] and gs[b2.CH_RIGHT] < g0[b2.CH_RIGHT]
    # 같은 길: 문턱 유전자를 1 낮춘 것과 같다(운동 출력 배열을 직접 안 건드린다)
    lg = Lab(n=1)
    lg.g[0, lg.L[b2.G_THETA] + b2.CH_FWD] -= 1.0
    obs = np.zeros((1, lg.cfg.n_in), dtype=np.float32)
    bd = np.zeros((1, b2.N_BI))
    bd[0, b2.BI_ENERGY] = 1.0
    lg.step(obs, bd)
    assert lg.block("gate")[0, b2.CH_FWD] == pytest.approx(gf[b2.CH_FWD], rel=1e-5)
    # 다른 충동이 이길 수 있다: 반대 쪽 문턱이 더 크게 밀리면 문이 닫힌다
    lw = Lab(n=1)
    lw.g[0, lw.L[b2.G_THETA] + b2.CH_FWD] += 3.0
    lw.step(obs, np.where(np.arange(b2.N_BI) == b2.BI_RFX_C, 1.0, bd))
    assert lw.block("gate")[0, b2.CH_FWD] < g0[b2.CH_FWD]


# ---- 굶주림 각성(오렉신 → 걷기 중추): 깨어 있고 배고플 때만 · 앞 통로 문턱으로만 ----
def test_orexin_scales_with_hunger_and_is_zero_asleep_or_off():
    from kkumteul.kernels import P_E_REPRO
    w = hw(hum_orexin=0.8)
    s = w.s
    er = float(w.fp[P_E_REPRO])
    s.age[:] = int(yrs(w, 30))
    s.energy[:] = 2.0 * er                                                                      # 배부름
    s.energy[0] = 0.25 * er                                                                     # 굶주림 0.75 · 깨어 있음
    s.energy[1] = 0.25 * er                                                                     # 굶주림 0.75 · 잠
    s.asleep[1] = 1.0
    s.energy[2] = 0.0                                                                           # 바닥
    stepn(w, 1)
    o = s.hm_out[:, hh.HO_ORX]
    assert o[0] == pytest.approx(0.8 * 0.75, rel=1e-6) and o[1] == 0.0 and o[2] == pytest.approx(0.8) and not o[3:].any()
    assert not s.hm_out[:3, [hh.HO_RFX_C, hh.HO_RFX_S]].any()                                   # 어미 냄새 충동과 다른 칸
    w0 = hw()                                                                                   # 기본값(0)이면 없음
    w0.s.energy[:] = 0.0
    stepn(w0, 1)
    assert Config().hum_orexin == 0.0 and not w0.s.hm_out[:, hh.HO_ORX].any()
    with pytest.raises(ValueError):
        small("stage4", "conflict", **ON, hum_orexin=-0.1)


def test_orexin_push_lowers_only_forward_threshold():
    l0, a0 = _lab_step()
    lo, ao = _lab_step(orx=1.0)
    g0, go = l0.block("gate")[0], lo.block("gate")[0]
    assert go[b2.CH_FWD] > g0[b2.CH_FWD]                                                        # 앞 문이 열린다
    rest = [c for c in range(b2.N_CH) if c != b2.CH_FWD]
    assert np.array_equal(go[rest], g0[rest])                                                   # 다른 통로의 문은 그대로(뒤 · 돌기 · 치기 · 턱)
    lg = Lab(n=1)                                                                               # 같은 길: 앞 문턱 유전자를 1 낮춘 것과 같다(근육 직결이 아니다)
    lg.g[0, lg.L[b2.G_THETA] + b2.CH_FWD] -= 1.0
    obs = np.zeros((1, lg.cfg.n_in), dtype=np.float32)
    bd = np.zeros((1, b2.N_BI))
    bd[0, b2.BI_ENERGY] = 1.0
    lg.step(obs, bd)
    assert lg.block("gate")[0, b2.CH_FWD] == pytest.approx(go[b2.CH_FWD], rel=1e-5)
    ln, _ = _lab_step(orx=-3.0)                                                                 # 음수는 0으로 자른다(닫는 쪽으로는 안 쓴다)
    assert np.array_equal(ln.block("gate")[0], g0)


# ---- 세계에 끼운 모습 ----
BRAIN = ("stage4", "conflict", "brain2")


def cfg_on(**kw):
    return small(*BRAIN, sex_enabled=True, mate_range=24.0, body_sig=True, **{**ON, **kw})


def test_world_runs_conserves_energy_and_writes_inputs():
    w = World(cfg_on())
    w.run(200)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    s = w.s
    a = s.alive
    assert (s.hm_T[a] > 0).all() and (s.hm_T[a] <= 1.0).all() and np.isfinite(s.hm_out).all()
    in0 = w.cfg.body_in0
    assert np.allclose(s.obs[a, in0 + cfgmod.BIN_GONAD], s.hm_T[a])                              # 생식 수치가 뇌 입력 빈칸에 실렸다
    sm = w.summary()
    for key in ("hm_T_f", "hm_T_m", "hm_prl_mean", "oxt_mean", "cry_n"):
        assert key in sm and np.isfinite(sm[key])


def test_contact_raises_oxytocin_level_and_still_conserves():
    a = World(cfg_on())
    b = World(cfg_on())
    a.run(20)
    b.run(20)
    b.s.hm_inf[b.s.alive] = 1.0
    for _ in range(40):
        b.s.hm_inf[b.s.alive] = 1.0
        b.step()
        a.step()
    assert b.summary()["oxt_mean"] > a.summary()["oxt_mean"]
    assert rel_residual(b) < 1e-9


def test_checkpoint_resume_equals_straight(tmp_path):
    a = World(cfg_on())
    a.run(120)
    idx = np.flatnonzero(a.s.alive)[:5]
    a.s.hm_inf[idx] = 1.0
    a.s.hm_suck[idx[:2]] = 0.5
    a.s.hm_win[idx[:2]] = 1.0
    path = ckpt.save(a, tmp_path / "ck")
    b, _ = ckpt.load(path)
    assert b.state_hash() == a.state_hash()
    assert b.s.hum_p[hh.HU_HORM_ON] == 1.0 and (b.s.hm_win[idx[:2]] == 1.0).all()
    a.run(120)
    b.run(120)
    assert a.state_hash() == b.state_hash()


def test_old_checkpoint_without_imprint_key_reads_as_zero():
    w = World(small(*BRAIN))
    w.run(20)
    arrays = {n: v for n, v in w.state_arrays().items() if n != "hm_imprint"}
    w2 = World(small(*BRAIN), populate=False)
    w2.load_arrays(arrays)
    assert not w2.s.hm_imprint.any() and w2.state_hash() == w.state_hash()
