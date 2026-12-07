"""무뎌짐(습관화): 동작(brain2_hab_act) · 좋아함(brain2_hab_like) · 시상 감각의 아래 끝(brain2_thal_kappa_floor). 모두 기본 꺼짐."""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_core as core  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402


def _lab(**kw):
    return Lab(seed=1, brain2_gate_explore=0.0, brain2_gate_explore_na=0.0, **kw)


def _do(lab, c, n):
    """통로 c를 n스텝 낸다(문 1 · 제안 1). c가 None이면 아무것도 안 한다."""
    for _ in range(n):
        lab.block("gate")[0, :] = 1.0
        lab.act[0] = 0.0
        if c is not None:
            lab.act[0, lab.out_map[c, 0]] = lab.out_map[c, 1]
        core.motor_step(lab.b[0], lab.g[0], lab.L, lab.P, lab.act[0], lab.out_map)


def test_repeat_dulls_and_rest_restores():
    lab = _lab(brain2_hab_act=0.5)
    h = lab.block("hab")[0]
    _do(lab, b2.CH_JAW, 40)
    assert h[b2.CH_JAW] > 0.7 and h[b2.CH_FWD] == 0.0               # 동작마다 따로
    _do(lab, None, 200)
    assert h[b2.CH_JAW] < 0.05                                       # 쉬면 돌아온다
    _do(lab, b2.CH_JAW, 40)
    lab.b[0, lab.L[b2.K_NM_BURST] + b2.NM_NA] = 1.0                  # 놀람(NA 터짐)이 푼다
    _do(lab, b2.CH_JAW, 1)
    assert h[b2.CH_JAW] == 0.0


def test_threshold_rises_less_when_body_lacks():
    lab = _lab(brain2_hab_act=0.5)
    nc = int(lab.L[b2.L_NC])
    lab.block("hab")[0, b2.CH_FWD] = 1.0

    def gate(hab, drive):
        b = lab.b[0].copy()
        if not hab:
            b[lab.L[b2.K_HAB] + b2.CH_FWD] = 0.0
        b[lab.L[b2.K_DRIVE] + b2.DR_NOW] = drive
        core._gate_loop(b, lab.g[0], lab.L, lab.P, 0, 0, 0, np.zeros(nc), np.zeros(nc))
        return b[lab.L[b2.K_GATE] + b2.CH_FWD]

    fresh, dull, half, starved = gate(False, 0.0), gate(True, 0.0), gate(True, 0.5), gate(True, 1.5)
    assert dull < half < starved == fresh


def test_like_dulls_with_repeats():
    def run(k):
        lab = _lab(brain2_hab_like=k)
        lab.gene("rew_w")[0, b2.W_LIKE] = 1.0
        out = []
        for _ in range(5):
            lab.b[0, lab.L[b2.K_NM_BURST] + b2.NM_OPI] = 0.5
            lab.b[0, lab.L[b2.K_NM_PREV] + b2.NM_OPI] = 0.0
            core.stem_step(lab.b[0], lab.g[0], lab.L, lab.P, lab.body[0])
            out.append(float(lab.block("rew")[0, b2.R_L]))
        return out
    off, on = run(0.0), run(0.5)
    assert off[0] == off[-1] > 0.0
    assert on[0] == off[0] and on[-1] < 0.8 * on[0]


def test_thal_floor_habituates_but_not_pain():
    def run(floor):
        lab = _lab(brain2_thal_kappa_floor=floor)
        lab.gene("thal")[0].reshape(-1, b2.N_TH)[:, b2.TH_KAPPA] = 0.0      # 진화가 κ를 0으로 보낸 개체
        obs = np.zeros(lab.cfg.n_in, dtype=np.float32)
        for start, n, _ in lab.groups:
            obs[start:start + n] = 1.0
        for _ in range(100):
            o = obs.copy()
            core.thal_step(lab.b[0], lab.g[0], lab.L, lab.P, o, lab.groups)
        return o, lab.groups
    off, groups = run(0.0)
    on, _ = run(0.7)
    for start, n, kind in groups:
        a, b = off[start:start + n], on[start:start + n]
        if kind == 1:
            assert (a == b).all()
        else:
            assert (b < a).all()


def test_noise_tv_does_not_hold_one_action():
    """지지직 TV: 늘 바뀌는 잡음 앞에서 같은 제안이 이어져도 가장 많이 쓴 동작의 문이 무뎌짐 쪽에서 덜 열린다."""
    def run(k):
        lab = _lab(brain2_hab_act=k)
        rng = np.random.default_rng(3)
        start, n, _ = lab.groups[0]
        obs = np.zeros((1, lab.cfg.n_in), dtype=np.float32)
        u = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
        u[0, lab.out_map[b2.CH_JAW, 0]] = 1.0
        lab.u_fixed = u
        use = []
        for _ in range(400):
            obs[0, start:start + n] = rng.random(n)
            lab.step(obs)
            use.append(float(lab.block("gate")[0, b2.CH_JAW]))
        return float(np.mean(use[100:]))
    off, on = run(0.0), run(0.5)
    print(f"\n[지지직 TV] 문 평균 끔 {off:.3f} · 켬 {on:.3f}")
    assert on < off


def test_off_leaves_state_untouched():
    lab = _lab()
    for _ in range(50):
        lab.step()
    assert not lab.block("hab").any()
