"""뇌 2.0 "가" 단계 조각 2(뇌간 · 시상하부) 시험 — 충동 · 타고난 보상 · 공격 각성 · 잠 스위치(설계 4.1 · 4.3 · 4.5, 시제품 test10).

    python3 -m pytest -q tests/test_brain2_stem.py

세계 없이 `Lab`으로 뇌만 돌린다. 몸 신호는 각본으로 넣는다(BI_* 칸).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import brain2 as b2  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402


def body_of(energy=1.0, pain=0.0, **kw) -> np.ndarray:
    """몸 신호 한 줄 (1, N_BI). 기본은 설정점의 에너지 · 나머지 0. kw는 BI_ 이름(소문자, 예: fatigue=0.3)."""
    x = np.zeros((1, b2.N_BI))
    x[0, b2.BI_ENERGY] = energy
    x[0, b2.BI_PAIN] = pain
    for k, v in kw.items():
        x[0, getattr(b2, "BI_" + k.upper())] = v
    return x


def quiet_obs(lab) -> np.ndarray:
    return np.zeros((lab.n, lab.cfg.n_in), dtype=np.float32)


def run(lab, bodies):
    """몸 신호를 스텝마다 하나씩 넣고 (D, r, r_h, r_p, A, S, 잠, 단계) 기록을 돌려준다."""
    rows = []
    obs = quiet_obs(lab)
    for bd in bodies:
        lab.step(obs, bd)
        rows.append(snap(lab))
    return np.array(rows)


def snap(lab):
    d, rw, ps, sl = lab.block("drive")[0], lab.block("rew")[0], lab.block("persist")[0], lab.block("sleep")[0]
    return [d[b2.DR_NOW], rw[b2.R_TOT], rw[b2.R_H], rw[b2.R_P], ps[b2.PS_A], sl[b2.SL_S], sl[b2.SL_ASLEEP], sl[b2.SL_STAGE]]


def test_drive_formula():
    lab = Lab()
    lab.step(quiet_obs(lab), body_of(energy=0.2))
    d = float(lab.block("drive")[0, b2.DR_NOW])
    print(f"\n[충동] 에너지 0.2 -> D = {d:.6f} (식 {(0.8 ** 4) ** (1 / 3):.6f})")
    assert abs(d - (0.8 ** 4) ** (1 / 3)) < 1e-5
    # 설정점에 있으면 0, 다른 충동(피로)도 더해진다: w_fatigue 0.3 × 0.5^4 → ((0.3 × 0.0625)) ^ (1/3)
    lab2 = Lab()
    lab2.step(quiet_obs(lab2), body_of(energy=1.0, fatigue=0.5))
    assert abs(float(lab2.block("drive")[0, b2.DR_NOW]) - (0.3 * 0.5 ** 4) ** (1 / 3)) < 1e-5
    # 뇌 블록 입력 칸에 D · S · A가 실린다(r은 앞 스텝의 것)
    i0 = int(lab.P[b2.BQ_IN0])
    assert abs(float(lab.obs[0, i0 + b2.BIN2_D]) - d) < 1e-6 and lab.obs[0, i0 + b2.BIN2_R] == 0.0


def test_input_cells_carry_previous_r():
    lab = Lab()
    i0 = int(lab.P[b2.BQ_IN0])
    lab.step(quiet_obs(lab), body_of(energy=0.2))
    lab.step(quiet_obs(lab), body_of(energy=0.25))
    r2 = float(lab.block("rew")[0, b2.R_TOT])
    assert r2 > 0
    lab.step(quiet_obs(lab), body_of(energy=0.25))                       # 셋째 스텝의 입력 r = 둘째 스텝의 r
    assert abs(float(lab.obs[0, i0 + b2.BIN2_R]) - r2) < 1e-6
    assert lab.obs[0, i0 + b2.BIN2_USED:i0 + 40].sum() == 0.0              # 안 쓰는 칸은 0


def _bite_reward(deficit: float) -> float:
    lab = Lab()
    lab.step(quiet_obs(lab), body_of(energy=1.0 - deficit))
    lab.step(quiet_obs(lab), body_of(energy=1.0 - deficit + 0.05))        # 같은 한 입
    return float(lab.block("rew")[0, b2.R_H])


def test_satiety_reward_ratio():
    hungry, sated = _bite_reward(0.8), _bite_reward(0.15)
    print(f"\n[포만 보상] r_h(모자람 0.8) = {hungry:.4f} · r_h(모자람 0.15) = {sated:.4f} · 비 = {hungry / sated:.2f}")
    assert hungry > 0 and sated > 0 and hungry / sated > 1.5


def test_overeating_is_punished():
    lab = Lab()
    lab.step(quiet_obs(lab), body_of(energy=1.0))                          # 설정점에 서 있음(D = 0)
    assert lab.block("rew")[0, b2.R_H] == 0.0                              # 앞 스텝이 없는 첫 스텝은 r_h 0
    lab.step(quiet_obs(lab), body_of(energy=1.05))                         # 한 입 더
    rh = float(lab.block("rew")[0, b2.R_H])
    print(f"\n[과식] 설정점에서 한 입 더 -> r_h = {rh:.4f}")
    assert rh < 0


def test_pain_reward():
    lab = Lab()
    lab.step(quiet_obs(lab), body_of(pain=0.0))
    lab.step(quiet_obs(lab), body_of(pain=0.5))
    r1 = float(lab.block("rew")[0, b2.R_P])
    lab.step(quiet_obs(lab), body_of(pain=0.5))
    r2 = float(lab.block("rew")[0, b2.R_P])
    print(f"\n[통증 보상] 0 -> 0.5: r_p = {r1:.4f} (식 {-(1.0 * 0.5 + 0.1 * 0.5):.4f}) · 0.5에 머묾: r_p = {r2:.4f} (식 {-0.1 * 0.5:.4f})")
    assert abs(r1 + (1.0 * 0.5 + 0.1 * 0.5)) < 1e-6 and abs(r2 + 0.1 * 0.5) < 1e-6
    # 총 보상은 r_h + r_l + r_p(r_l은 조각 3 전에는 0)
    rw = lab.block("rew")[0]
    assert abs(rw[b2.R_TOT] - (rw[b2.R_H] + rw[b2.R_L] + rw[b2.R_P])) < 1e-6 and rw[b2.R_L] == 0.0


def test_sleep_pressure_and_switch():
    lab = Lab()
    rows = run(lab, [body_of()] * 600)
    S, asleep = rows[:, 5], rows[:, 6]
    on = int(np.argmax(asleep > 0.5))
    assert asleep[:on].sum() == 0 and on > 0
    assert (np.diff(S[:on + 1]) > 0).all(), "깬 동안 S는 단조로 오른다"
    assert S[on] > 0.7 and S[on - 1] <= 0.7 + 1e-6                          # θ_on을 넘은 스텝에 잠듦
    off = on + int(np.argmax(asleep[on:] < 0.5))
    assert off > on
    assert (np.diff(S[on:off]) < 0).all(), "잠든 동안 S는 내린다"
    assert S[off] < 0.2 <= S[off - 1] + 1e-6                                # θ_off 아래에서 깸
    length = off - on
    print(f"\n[잠] 잠든 스텝 = {on} · 깬 스텝 = {off} · 잠든 길이 = {length} · 잠들 때 S = {S[on]:.3f} · 깰 때 S = {S[off]:.3f}")
    assert length > 5


def test_pain_wakes_immediately():
    lab = Lab()
    obs = quiet_obs(lab)
    lab.block("sleep")[0, b2.SL_S] = 0.6
    lab.block("sleep")[0, b2.SL_ASLEEP] = 1.0
    lab.step(obs, body_of())
    assert lab.block("sleep")[0, b2.SL_ASLEEP] == 1.0                      # 통증이 없으면 계속 잠
    lab.step(obs, body_of(pain=0.8))
    sl = lab.block("sleep")[0]
    print(f"\n[통증 깸] 통증 0.8 -> 잠들었는가 = {sl[b2.SL_ASLEEP]:.0f} · 단계 = {sl[b2.SL_STAGE]:.0f}")
    assert sl[b2.SL_ASLEEP] == 0.0 and sl[b2.SL_STAGE] == 0.0
    # 통증이 이어지는 동안은 다시 잠들지 않는다(S가 문턱 위여도)
    lab.block("sleep")[0, b2.SL_S] = 0.95
    for _ in range(5):
        lab.step(obs, body_of(pain=0.8))
        assert lab.block("sleep")[0, b2.SL_ASLEEP] == 0.0


def test_sleep_stages_cycle():
    lab = Lab()
    obs = quiet_obs(lab)
    stages = []
    for _ in range(400):
        lab.step(obs, body_of())
        sl = lab.block("sleep")[0]
        if sl[b2.SL_ASLEEP] > 0.5:
            stages.append(int(sl[b2.SL_STAGE]))
        elif stages:
            break
    assert len(stages) >= 30
    print(f"\n[잠의 단계] 처음 30스텝: {stages[:30]}")
    assert stages[:30] == ([1] * 8 + [2] * 2) * 3
    # 깬 스텝의 단계는 0
    assert lab.block("sleep")[0, b2.SL_STAGE] == 0.0 and lab.block("sleep")[0, b2.SL_COUNT] == 0.0


def test_hunger_wakes_sleeper():
    """굶주리면 깬다(오렉신): 같은 S에서 에너지가 바닥이면 Z가 깨는 문턱 아래로 내려간다."""
    a, c = Lab(), Lab()
    for lab in (a, c):
        lab.block("sleep")[0, b2.SL_S] = 0.6
        lab.block("sleep")[0, b2.SL_ASLEEP] = 1.0
    a.step(quiet_obs(a), body_of(energy=1.0))
    c.step(quiet_obs(c), body_of(energy=0.0))
    assert a.block("sleep")[0, b2.SL_ASLEEP] == 1.0 and c.block("sleep")[0, b2.SL_ASLEEP] == 0.0


def test_arousal_integrates_and_leaks():
    lab = Lab()
    obs = quiet_obs(lab)
    lab.step(obs, body_of(pain=0.0))
    lab.step(obs, body_of(pain=1.0))                                       # 통증 오름 한 번
    a1 = float(lab.block("persist")[0, b2.PS_A])
    assert abs(a1 - 0.5) < 1e-6                                            # k_A = 0.5 × 오름 1.0
    for _ in range(50):
        lab.step(obs, body_of(pain=0.0))
    a51 = float(lab.block("persist")[0, b2.PS_A])
    print(f"\n[공격 각성] 오름 직후 A = {a1:.4f} · 50스텝 뒤 A = {a51:.4f} · 비 = {a51 / a1:.3f}")
    assert 0.30 <= a51 / a1 <= 0.42
    # 통증이 그대로 머물면(오름 0) A는 오르지 않고 샌다
    lab2 = Lab()
    lab2.step(obs, body_of(pain=0.4))
    top = float(lab2.block("persist")[0, b2.PS_A])
    lab2.step(obs, body_of(pain=0.4))
    assert float(lab2.block("persist")[0, b2.PS_A]) < top


def test_stem_lesion():
    lab = Lab()
    obs = quiet_obs(lab)
    for _ in range(5):
        lab.step(obs, body_of(energy=0.2, pain=1.0))
    assert lab.block("drive")[0, 0] > 0 and lab.block("persist")[0, 0] > 0
    lab.lesion("stem")
    lab.step(obs, body_of(energy=0.2, pain=1.0))
    rw = lab.block("rew")[0]
    assert (rw == 0).all() and lab.block("drive")[0, b2.DR_NOW] == 0 and lab.block("persist")[0, b2.PS_A] == 0
    assert lab.block("pain_prev")[0, 0] == 0
    # 잠은 따로 끈다
    lab = Lab()
    lab.block("sleep")[0, b2.SL_S] = 0.95
    lab.lesion("sleep")
    for _ in range(20):
        lab.step(obs, body_of())
        sl = lab.block("sleep")[0]
        assert sl[b2.SL_ASLEEP] == 0.0 and sl[b2.SL_STAGE] == 0.0
    ctl = Lab()
    ctl.block("sleep")[0, b2.SL_S] = 0.95
    ctl.step(obs, body_of())
    assert ctl.block("sleep")[0, b2.SL_ASLEEP] == 1.0                      # 대조: 병변이 없으면 잠든다


def test_stem_extreme_inputs():
    """모두 0인 입력 · 터무니없이 큰 입력: NaN · inf가 없고 S는 [0, 1]."""
    for val in (0.0, 1e6, -1e6):
        lab = Lab(n=2)
        obs = np.full((2, lab.cfg.n_in), 1e6 if val else 0.0, dtype=np.float32)
        bd = np.full((2, b2.N_BI), val)
        for _ in range(60):
            lab.step(obs, bd)
        for name in ("drive", "rew", "pain_prev", "persist", "sleep"):
            assert np.isfinite(lab.block(name)).all(), (val, name)
        sl = lab.block("sleep")
        assert (sl[:, b2.SL_S] >= 0).all() and (sl[:, b2.SL_S] <= 1).all()
        assert (lab.block("persist")[:, b2.PS_A] >= 0).all()
    lab = Lab()
    lab.step(quiet_obs(lab), body_of(energy=0.0))
    assert np.isfinite(lab.block("drive")).all() and lab.block("drive")[0, 0] > 0


def test_stem_blocks_and_genes_registered():
    cfg = Lab().cfg
    st, ge = b2.block_table(cfg), b2.block_table(cfg, genes=True)
    for name, n in (("drive", 2), ("rew", 4), ("pain_prev", 1), ("persist", 2), ("sleep", 5), ("sleep_bias", 1)):
        assert st[name][1] == n, name
    for name, n in (("setpoint", 4), ("drive_w", 4), ("rew_w", 4), ("sleep", 10), ("persist", 3)):
        assert ge[name][1] == n, name
    g = b2.gene_defaults(cfg, True)
    s0 = ge["setpoint"][0]
    assert g[s0] == 1.0 and (g[s0 + 1:s0 + 4] == 0).all()
    gm = b2.gene_defaults(cfg, False)
    for name, _ in (("setpoint", 4), ("drive_w", 4), ("rew_w", 4), ("sleep", 10), ("persist", 3)):   # 이 부위의 기본값은 새 · 넘어온 개체가 같다(시상 유전자는 다르다)
        s, n = ge[name]
        assert np.array_equal(g[s:s + n], gm[s:s + n])
