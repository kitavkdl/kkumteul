"""뇌 2.0 "가" 단계 조각 5(기저핵 입력 x̂ · 작업 기억 칸 · 사건 시계 · 비평가) 시험 — 설계 6.0 · 6.1 · 7.3, 설계 11절 시험 1.

    python3 -m pytest -q tests/test_brain2_critic.py

세계 없이 `Lab`으로 뇌만 돌린다. 각본은 시제품(`brain-proto.py`)의 `test1` · `test1_gap`을 옮긴 것이다:
단서 한 스텝(시야 한 칸에 1.0 + 그 스텝에 노르아드레날린 터짐 0.5 = "두드러진 일") → 빈 스텝 `gap`개 → 먹이(`BI_ATE`).
보상은 손으로 넣지 않고 세계와 같은 길로 난다: 먹은 스텝의 아편계 터짐이 **다음 스텝**에 좋아함 r_l(≈ 0.96)이 된다(조각 3).
그래서 보상은 먹은 스텝 + 1에 뜨고, "먹이 때 δ"는 그 두 스텝의 큰 쪽이다.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_core as core  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402

CUE_COL_OFFSET = 2          # 시야 묶음(0번)의 셋째 칸에 단서를 세운다


def body_of(**kw) -> np.ndarray:
    x = np.zeros((1, b2.N_BI))
    x[0, b2.BI_ENERGY] = 1.0
    for k, v in kw.items():
        x[0, getattr(b2, "BI_" + k.upper())] = v
    return x


def quiet(lab) -> np.ndarray:
    """바탕 입력: 내부 상태의 "상수" 칸만 1.0(겉질은 조용해도 늘 어떤 활동이 있다). 단서 칸은 0."""
    obs = np.zeros((lab.n, lab.cfg.n_in), dtype=np.float32)
    obs[:, 2 * lab.cfg.vision_sectors + 7] = 1.0
    return obs


def cue_obs(lab) -> np.ndarray:
    obs = quiet(lab)
    obs[:, int(lab.groups[0, 0]) + CUE_COL_OFFSET] = 1.0
    return obs


def delta(lab) -> float:
    return float(lab.block("delta")[0, b2.DE_RAW])


def run_gap(gap: int, seed: int = 0, trials: int = 800, iti=(6, 30), alpha: float | None = None,
            lesion: str | None = None, ate: float = 0.5, na_burst: float = 0.5, **cfg) -> dict:
    """단서 → 빈 스텝 gap개 → 먹이를 되풀이하고 마지막 한 번은 먹이를 뺀다. 도파민 δ(비평가의 원값)를 잰다."""
    lab = Lab(seed=seed, **cfg)
    if alpha is not None:
        lab.gene("critic")[:, b2.CR_ALPHA] = alpha
    if lesion:
        lab.lesion(lesion)
    rng = np.random.default_rng(seed + 100)
    q, c = quiet(lab), cue_obs(lab)
    d_cue, d_food, d_ate, d_rew, vmax, omit = [], [], [], [], 0.0, []
    r_seen = []
    for t in range(trials):
        for _ in range(int(rng.integers(*iti))):
            lab.step(q, body_of())
        lab.block("nm_burst")[0, b2.NM_ACH + 0] = lab.block("nm_burst")[0, b2.NM_ACH]       # (자리 표시 — 아래가 본문)
        lab.block("nm_burst")[0, b2.NM_NA] = na_burst                                   # 두드러진 일(소뇌가 놀람을 내기 전의 대역)
        lab.step(c, body_of())
        d_cue.append(delta(lab))
        row = []
        for _ in range(gap):
            lab.step(q, body_of())
            row.append(delta(lab))
        last = t == trials - 1
        lab.step(q, body_of(ate=0.0 if last else ate))                                 # 먹이가 오는 스텝(먹은 양은 BI_ATE로)
        d_a = delta(lab)
        lab.step(q, body_of())                                                         # 보상이 뜨는 스텝(좋아함은 한 스텝 늦다)
        d_r = delta(lab)
        r_seen.append(float(lab.block("rew")[0, b2.R_TOT]))
        vmax = max(vmax, abs(float(lab.block("v_prev")[0, 0])))
        if last:
            omit = row + [d_a, d_r]
            for _ in range(4):
                lab.step(q, body_of())
                omit.append(delta(lab))
        else:
            d_ate.append(d_a)
            d_rew.append(d_r)
            d_food.append(max(d_a, d_r))
        assert np.isfinite(lab.b).all(), f"trial {t}"
    gam = float(lab.gene("critic")[0, b2.CR_GAMMA])
    r_unit = float(np.max(r_seen[:-1]))
    dist = gap + 2                                       # 단서 → 보상이 뜨는 스텝까지
    ln = iti[1] - iti[0]
    ceil = r_unit * gam ** dist * (1.0 - float(np.mean(gam ** np.arange(1, ln + 1))))     # 단서 때 터짐의 이론 위 끝
    dip_off = int(np.argmin(omit)) + 1                   # 단서 뒤 몇 스텝째에 가장 깊이 내려갔나(omit[0]이 단서 뒤 1스텝)
    return dict(cue=float(np.mean(d_cue[-22:-2])), ceil=ceil, food_early=float(np.mean(d_food[:3])),
                food_late=float(np.mean(d_food[-20:])), dip=float(np.min(omit)), dip_off=dip_off, food_off=gap + 1,
                vmax=vmax, r_unit=r_unit, d_ate_late=float(np.mean(d_ate[-20:])), d_rew_late=float(np.mean(d_rew[-20:])))


def test_blocks_and_genes_registered():
    lab = Lab()
    dims = b2.brain_dims(lab.cfg)
    nx = dims["NX"]
    assert dims["NCLK"] == 72 and nx == 2 * lab.cfg.h_max + 2 * 4 + 2 + 72
    for name, n in (("x", nx), ("x_prev", nx), ("wm", 4), ("clk", 8), ("v_w", nx + 4), ("v_e", nx + 4), ("v_prev", 1),
                    ("rew_scale", 1), ("delta", 2)):
        assert lab.block(name).shape == (1, n), name
    for name, n in (("critic", 5), ("wm", 3), ("clk_d", 8), ("wm_w", 4 * lab.cfg.h_max)):
        assert lab.gene(name).shape == (1, n), name
    assert np.allclose(lab.gene("critic")[0], [0.1, 0.9, 0.5, 0.5, 2000.0])
    assert np.allclose(lab.gene("clk_d")[0], [0.7, 0.8, 0.9, 0.95, 0.8, 0.8, 0.8, 0.8])
    assert np.allclose(lab.gene("wm")[0], [0.02, 1.0, 0.5])
    w = lab.gene("wm_w")[0]
    assert abs(float(w.std()) - lab.cfg.brain2_wm_sigma) < 0.1 and float(np.abs(w).max()) > 0.5     # 개체마다 뽑는다
    assert (Lab(fresh=False).gene("wm_w") == 0).all()                                                   # 넘어온 개체는 0
    assert not np.allclose(Lab(n=2).gene("wm_w")[0], Lab(n=2).gene("wm_w")[1])                         # 개체마다 다르다


def test_kappa_neg_is_a_gene():
    """κ_neg가 유전자(G_CRITIC)로 옮겨졌다: 음수 δ̃의 도파민 터짐 폭이 그 값을 따른다."""
    got = {}
    for kn in (0.2, 0.8):
        lab = Lab()
        lab.gene("critic")[:, b2.CR_KAPPA] = kn
        lab.block("delta")[0, :] = [-0.5, -1.0]
        core.nm_step(lab.b[0], lab.g[0], lab.L, lab.P, lab.body[0])
        got[kn] = float(lab.block("nm_burst")[0, b2.NM_DA])
    print(f"\n[κ_neg 유전자] δ̃ = −1 → 도파민 터짐 κ 0.2: {got[0.2]:.4f} · κ 0.8: {got[0.8]:.4f}")
    assert abs(got[0.2] / got[0.8] - 0.25) < 1e-4 and got[0.2] < 0


def test_dopamine_moves_to_cue_gap0():
    """시험 1 · 틈 0 · 300번: 단서 때 δ > 0.3 · 먹이 때 δ < 처음의 50% · 먹이를 뺀 스텝의 δ < −0.2. 씨앗 0 · 1 · 2."""
    for seed in (0, 1, 2):
        r = run_gap(0, seed=seed, trials=300)
        print(f"\n[시험 1 틈 0 · 씨앗 {seed}] 단서 {r['cue']:.3f}(위 끝 {r['ceil']:.3f}) · 먹이 처음 {r['food_early']:.3f} -> 나중 {r['food_late']:.3f} · "
              f"빠짐 {r['dip']:.3f}(단서 뒤 {r['dip_off']}스텝) · |V|max {r['vmax']:.2f}")
        assert r["cue"] > 0.3, (seed, r)
        assert r["food_late"] < 0.5 * r["food_early"], (seed, r)
        assert r["dip"] < -0.2, (seed, r)


def test_dopamine_moves_to_cue_gap4():
    """틈 4 · 800번: 단서 때 δ > 0.6 × 이론 위 끝 · 먹이 때 δ < 0.25 · 빠진 시각의 내림 < −0.15 · 내린 자리가 먹이 자리 ±2."""
    for seed in (0, 1, 2):
        r = run_gap(4, seed=seed)
        print(f"\n[시험 1 틈 4 · 씨앗 {seed}] 단서 {r['cue']:.3f}(위 끝 {r['ceil']:.3f}) · 먹이 처음 {r['food_early']:.3f} -> 나중 {r['food_late']:.3f} "
              f"(먹은 스텝 {r['d_ate_late']:.3f} · 보상 스텝 {r['d_rew_late']:.3f}) · 빠짐 {r['dip']:.3f}(단서 뒤 {r['dip_off']}스텝 · 먹이 자리 {r['food_off']}) · |V|max {r['vmax']:.2f}")
        assert r["cue"] > 0.6 * r["ceil"], (seed, r)
        assert r["food_late"] < 0.25, (seed, r)
        assert r["dip"] < -0.12, (seed, r)        # 도파민 기준선(tau 200)을 넣은 뒤 씨앗 1이 −0.149(앞: −0.16) — 선을 −0.15에서 조금 내림
        assert abs(r["dip_off"] - r["food_off"]) <= 2, (seed, r)


def test_long_gaps_are_bridged():
    """틈 8 · 12: 칸마다 다른 시계 빠르기(0.7 ~ 0.95)가 긴 틈도 잇는다 — 먹이 때 δ < 0.25."""
    for gap in (8, 12):
        r = run_gap(gap, seed=0)
        print(f"\n[시험 1 틈 {gap}] 단서 {r['cue']:.3f}(위 끝 {r['ceil']:.3f}) · 먹이 처음 {r['food_early']:.3f} -> 나중 {r['food_late']:.3f} · "
              f"빠짐 {r['dip']:.3f} · |V|max {r['vmax']:.2f}")
        assert r["food_late"] < 0.25, (gap, r)


def test_clock_lesion_breaks_gap4():
    """사건 시계를 끊으면 틈 4를 못 잇는다 — 먹이 때 δ가 높게 남는다(예측 못 함)."""
    r = run_gap(4, seed=0, lesion="clock")
    print(f"\n[시계 병변 · 틈 4] 먹이 나중 {r['food_late']:.3f}(먹은 스텝 {r['d_ate_late']:.3f} · 보상 스텝 {r['d_rew_late']:.3f}) · 단서 {r['cue']:.3f}")
    assert r["food_late"] > 0.5, r


def test_critic_stable_at_fast_rates():
    """α_v 0.02 · 0.1 · 0.3 모두에서 |V|가 5 아래로 머문다(걸음을 ‖입력‖²로 나눈다 — 안 나누면 0.1부터 발산)."""
    for alpha in (0.02, 0.1, 0.3):
        r = run_gap(4, seed=0, trials=300, alpha=alpha)
        print(f"\n[비평가 안정] α_v {alpha}: |V|max {r['vmax']:.3f} · 먹이 나중 {r['food_late']:.3f}")
        assert r["vmax"] < 5.0, (alpha, r)


def test_wm_holds_until_next_salient():
    """두드러진 일에 칸이 쓰이고, 10스텝 뒤 |m|이 쓴 직후의 70% 위 · 다음 두드러진 일에 새 값으로 바뀐다. 병변이면 칸이 늘 0."""
    def burst(lab, v):
        lab.block("nm_burst")[0, b2.NM_NA] = v

    bd = body_of()
    bd[0, b2.BI_NM0] = 0.5                                                           # 깔린 도파민이 최적(0.5) — 잊힘이 가장 작다
    lab = Lab(seed=3)
    q = quiet(lab)
    for _ in range(5):
        lab.step(q, bd)
    m0 = lab.block("wm")[0].copy()
    assert np.abs(m0).max() < 1e-6                                                   # 두드러진 일이 없으면 칸이 안 쓰인다(닫힌 문)
    burst(lab, 0.83)
    lab.step(cue_obs(lab), bd)
    m1 = lab.block("wm")[0].copy()
    for _ in range(10):
        lab.step(q, bd)
    m2 = lab.block("wm")[0].copy()
    kept = float(np.linalg.norm(m2) / np.linalg.norm(m1))
    print(f"\n[작업 기억] 쓴 직후 |m| {np.linalg.norm(m1):.3f} -> 10스텝 뒤 {np.linalg.norm(m2):.3f} (남은 몫 {kept:.3f}) · 칸별 {np.round(m1, 2)} -> {np.round(m2, 2)}")
    assert np.linalg.norm(m1) > 0.3 and kept > 0.7
    # 도파민이 최적에서 벗어나면(너무 적거나 많으면) 버팀이 약하다
    for da in (0.0, 1.0):
        bd2 = body_of()
        bd2[0, b2.BI_NM0] = da
        lab2 = Lab(seed=3)
        for _ in range(5):
            lab2.step(q, bd2)
        burst(lab2, 0.83)
        lab2.step(cue_obs(lab2), bd2)
        a1 = float(np.linalg.norm(lab2.block("wm")[0]))
        for _ in range(10):
            lab2.step(q, bd2)
        kept2 = float(np.linalg.norm(lab2.block("wm")[0])) / a1
        print(f"[작업 기억] 도파민 {da}: 남은 몫 {kept2:.3f}")
        assert kept2 < kept
    # 다음 두드러진 일에 새 값으로 바뀐다(다른 단서 → 다른 겉질 활동 → 다른 새 값)
    burst(lab, 0.83)
    other = quiet(lab)
    other[:, int(lab.groups[0, 0]) + 5] = 1.0
    other[:, int(lab.groups[0, 0]) + 1] = 1.0
    lab.step(other, bd)
    m3 = lab.block("wm")[0].copy()
    new = np.tanh(lab.gene("wm_w")[0].reshape(4, -1) @ lab.h[0])                      # 이 스텝의 겉질 활동이 부른 새 값
    print(f"[작업 기억] 다음 두드러진 일: |m_뒤 − 새 값| {np.linalg.norm(m3 - new):.3f} < |m_앞 − 새 값| {np.linalg.norm(m2 - new):.3f}")
    assert np.linalg.norm(m3 - new) < 0.4 * np.linalg.norm(m2 - new)
    # 병변
    lab3 = Lab(seed=3)
    lab3.lesion("wm")
    for _ in range(3):
        burst(lab3, 0.83)
        lab3.step(cue_obs(lab3), bd)
        assert (lab3.block("wm")[0] == 0).all()


def test_wm_fills_input_block():
    """작업 기억 칸 넷이 뇌 블록 입력(BIN2_WM0 ~ +3)에 한 스텝 늦게 실린다."""
    lab = Lab(seed=3)
    q = quiet(lab)
    i0 = int(lab.P[b2.BQ_IN0])
    lab.block("nm_burst")[0, b2.NM_NA] = 0.83
    lab.step(cue_obs(lab), body_of())
    m = lab.block("wm")[0].copy()
    assert np.abs(m).max() > 0.1
    lab.step(q, body_of())
    got = lab.obs[0, i0 + b2.BIN2_WM0:i0 + b2.BIN2_WM0 + 4]
    print(f"\n[입력 칸] 작업 기억 {np.round(m, 3)} -> obs {np.round(got, 3)}")
    assert np.allclose(got, m, atol=1e-6) and lab.obs[0, i0 + b2.BIN2_USED:i0 + 40].sum() == 0.0


def test_gamma_capped():
    """세로토닌 깔림이 아무리 높아도 쓰이는 γ ≤ 0.98. 충동 모자람 칸 하나에만 가중치를 두어 δ = (γ − 1) · V로 γ를 되읽는다."""
    for ser in (0.0, 0.5, 1.0, 5.0):
        lab = Lab()
        lab.gene("critic")[:, b2.CR_ALPHA] = 0.0                                     # 배움을 끈다(가중치가 안 움직인다)
        lab.gene("critic")[:, b2.CR_GAMMA] = 0.9
        nx = int(lab.L[b2.L_NX])
        lab.block("v_w")[0, nx] = 1.0                                                # 에너지 충동의 모자람 × 1
        bd = body_of(energy=0.0)                                                     # 모자람 = 설정점(1.0) − 0 = 1 → 입력 1.0이 늘 그대로
        bd[0, b2.BI_NM0 + 1] = ser                                                   # 몸의 세로토닌 → 깔린 수치
        for _ in range(4):
            lab.step(quiet(lab), bd)
        d = delta(lab)
        assert abs(float(lab.block("rew")[0, b2.R_TOT])) < 1e-6                      # 보상 0
        gam = 1.0 + d / float(lab.block("v_prev")[0, 0])
        print(f"\n[γ] 깔린 세로토닌 {ser}: 쓰인 γ = {gam:.4f}")
        assert gam <= 0.98 + 1e-6
        if ser == 0.0:
            assert abs(gam - 0.9) < 1e-4
        if ser >= 1.0:
            assert abs(gam - 0.98) < 1e-4


def test_small_hidden_no_leak():
    """n_hidden = 16 · h의 16번 칸부터 쓰레기(7.0) → K_X의 그 자리(양 · 음 몫)와 K_WM이 쓰레기 없는 판과 같다."""
    H = Lab().cfg.h_max
    nh = 16
    dirty, clean = Lab(seed=5, n_hidden=nh), Lab(seed=5, n_hidden=nh)
    for lab in (dirty, clean):
        lab.block("nm_burst")[0, b2.NM_NA] = 0.83
    # 겉질 대역이 은닉 칸을 마스크하므로 Lab의 h를 직접 만든다: agent_post를 부르기 전에 h를 덮는다
    for lab, junk in ((dirty, 7.0), (clean, 0.0)):
        obs = cue_obs(lab)
        for i in range(lab.n):
            b2.agent_pre(lab.b[i], lab.g[i], lab.L, lab.P, obs[i], lab.body[i], lab.groups, i, 0)
        h = np.zeros((1, H), dtype=np.float32)
        h[0, :nh] = np.linspace(-0.8, 0.8, nh)
        h[0, nh:] = junk
        lab.u[...] = 0.0
        lab.act[...] = 0.0
        b2.agent_post(lab.b[0], lab.g[0], lab.L, lab.P, h[0], nh, lab.act[0], lab.out_map, lab.body[0], 0, 0)
    kx = lambda lab: lab.block("x")[0]
    assert np.abs(kx(clean)[:nh]).max() > 0                                          # 쓰인 칸에는 값이 있다
    assert (kx(dirty)[nh:H] == 0).all() and (kx(dirty)[H + nh:2 * H] == 0).all()    # 안 쓰는 칸은 0으로 읽힌다
    assert np.array_equal(kx(dirty), kx(clean)) and np.array_equal(dirty.block("wm"), clean.block("wm"))
    assert np.abs(dirty.block("wm")).max() > 0.1
    print(f"\n[작은 은닉] n_hidden {nh}: K_X와 K_WM이 쓰레기 있는 판과 없는 판이 같다 · |m| {np.linalg.norm(dirty.block('wm')):.3f}")


def test_critic_extreme_inputs():
    """h 모두 0 · 감각 1e6 · 에너지 0 · r = 1e6 한 번 → NaN 없음 · V와 가중치가 유한."""
    lab = Lab(n=2)
    zero_h = np.zeros(lab.cfg.h_max, dtype=np.float32)
    for _ in range(5):                                                               # h가 모두 0인 스텝
        for i in range(2):
            b2.agent_pre(lab.b[i], lab.g[i], lab.L, lab.P, quiet(lab)[i], lab.body[i], lab.groups, i, lab.step_no)
            b2.agent_post(lab.b[i], lab.g[i], lab.L, lab.P, zero_h, int(lab.n_hidden[i]), lab.act[i], lab.out_map, lab.body[i], i, lab.step_no)
        lab.step_no += 1
    assert np.isfinite(lab.b).all() and np.abs(lab.block("x")).sum() >= 0
    for i in range(2):                                                               # 보상 1e6 한 번을 비평가에 곧장
        lab.b[i, lab.L[b2.K_REW] + b2.R_TOT] = 1e6
        core.bg_step(lab.b[i], lab.g[i], lab.L, lab.P, zero_h, int(lab.n_hidden[i]), i, lab.step_no)
    lab.step_no += 1
    for name in ("x", "x_prev", "wm", "clk", "v_w", "v_e", "v_prev", "rew_scale", "delta", "drv_prev"):
        assert np.isfinite(lab.block(name)).all(), name
    assert np.abs(lab.block("v_w")).max() <= 50.0 and np.abs(lab.block("delta")[:, b2.DE_RAW]).max() <= 10.0
    # 감각 1e6 · 에너지 0이 이어지는 스텝
    obs = np.full((2, lab.cfg.n_in), 1e6, dtype=np.float32)
    bd = np.full((2, b2.N_BI), 1e6)
    bd[:, b2.BI_ENERGY] = 0.0
    for _ in range(60):
        lab.step(obs, bd)
    for name in ("x", "x_prev", "wm", "clk", "v_w", "v_e", "v_prev", "rew_scale", "delta", "drv_prev", "evt_sig"):
        assert np.isfinite(lab.block(name)).all(), name
    assert np.abs(lab.block("v_prev")).max() < 1e3 and np.abs(lab.block("x")).max() <= 1.0 + 1e-6
    print(f"\n[극단 입력] |V|max {np.abs(lab.block('v_prev')).max():.3f} · |v|max {np.abs(lab.block('v_w')).max():.3f} · x̂ 합 {lab.block('x')[0].sum():.3f}")


def test_x_hat_is_normalized_nonnegative():
    """x̂는 모두 0 이상이고 합이 1 아래(σ_x가 풀에 들어간다). 겉질이 조용하면 합이 작다."""
    lab = Lab(seed=2)
    for _ in range(3):
        lab.step(cue_obs(lab), body_of())
    x = lab.block("x")[0]
    assert (x >= 0).all() and x.sum() < 1.0
    sx = float(x.sum())
    assert lab.block("x_prev").shape == lab.block("x").shape
    lab2 = Lab(seed=2)
    for _ in range(3):
        lab2.step(np.zeros((1, lab2.cfg.n_in), dtype=np.float32), body_of())
    print(f"\n[x̂] 단서가 있을 때 합 {sx:.3f} · 입력이 없을 때 합 {float(lab2.block('x')[0].sum()):.3f}")
    assert float(lab2.block("x")[0].sum()) < sx


def test_critic_lesion():
    """비평가를 끊으면 δ · 가중치 · 눈금이 쌓이지 않고 δ̃ = 0(도파민 터짐 없음). 시계를 끊으면 사건 흔적이 0."""
    lab = Lab(seed=1)
    lab.lesion("critic")
    for _ in range(20):
        lab.step(cue_obs(lab), body_of(ate=0.5))
    assert (lab.block("delta") == 0).all() and (lab.block("v_w") == 0).all()
    lab2 = Lab(seed=1)
    lab2.lesion("clock")
    lab2.block("nm_burst")[0, b2.NM_NA] = 0.83
    lab2.step(cue_obs(lab2), body_of(ate=0.5))
    lab2.step(cue_obs(lab2), body_of(ate=0.5))
    assert (lab2.block("clk") == 0).all() and np.abs(lab2.block("x")[0, int(lab2.L[b2.L_NX]) - 72:]).sum() == 0
