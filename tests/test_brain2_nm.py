"""뇌 2.0 "가" 단계 조각 3(조절물질 핵) 시험 — 터짐 일곱 · 깔린 수치(설계 4.4 · 6.1의 도파민 터짐, 시제품 test11의 원함과 좋아함).

    python3 -m pytest -q tests/test_brain2_nm.py

세계 없이 `Lab`으로 뇌만 돌린다. 기저핵(조각 5)이 아직 없으므로 δ는 `K_DELTA` 칸에 손으로 넣고 `nm_step`을 직접 부른다.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_core as core  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402


def body_of(energy=1.0, pain=0.0, **kw) -> np.ndarray:
    """몸 신호 한 줄 (1, N_BI). 기본은 설정점의 에너지 · 나머지 0. kw는 BI_ 이름(소문자, 예: ate=0.05)."""
    x = np.zeros((1, b2.N_BI))
    x[0, b2.BI_ENERGY] = energy
    x[0, b2.BI_PAIN] = pain
    for k, v in kw.items():
        x[0, getattr(b2, "BI_" + k.upper())] = v
    return x


def quiet_obs(lab) -> np.ndarray:
    return np.zeros((lab.n, lab.cfg.n_in), dtype=np.float32)


def call_nm(lab, i=0):
    """nm_step만 직접 부른다(손으로 넣은 δ · r을 기저핵이 덮어쓰지 않게)."""
    core.nm_step(lab.b[i], lab.g[i], lab.L, lab.P, lab.body[i])


def test_da_burst_is_squashed_delta():
    lab = Lab()
    scale = 0.1
    out = {}
    for dt in (0.8, 2.5, -0.8, -2.5, 0.0):
        lab.block("delta")[0, :] = [dt * scale, dt]                            # (δ, δ̃ = δ ÷ 눈금)
        call_nm(lab)
        out[dt] = float(lab.block("nm_burst")[0, b2.NM_DA])
    print("\n[도파민 터짐] " + " · ".join(f"δ̃ {k:+.1f} -> {v:+.4f}" for k, v in out.items()))
    for dt in (0.8, 2.5):
        assert abs(out[dt] - np.tanh(dt)) < 1e-6
    for dt in (-0.8, -2.5):
        assert abs(out[dt] - 0.5 * np.tanh(dt)) < 1e-6                          # 음수 폭은 κ_neg = 0.5배
    assert out[0.0] == 0.0
    # 도파민 말고 δ에서 나오는 것은 없다
    assert (lab.block("nm_burst")[0, [b2.NM_5HT, b2.NM_OXT, b2.NM_CORT, b2.NM_ACH]] == 0).all()


def test_na_burst_on_pain_rise():
    lab = Lab()
    obs = quiet_obs(lab)
    lab.step(obs, body_of(pain=0.0))
    assert lab.block("nm_burst")[0, b2.NM_NA] == 0.0
    lab.step(obs, body_of(pain=0.6))
    n1 = float(lab.block("nm_burst")[0, b2.NM_NA])
    lab.step(obs, body_of(pain=0.6))                                           # 통증이 머묾
    n2 = float(lab.block("nm_burst")[0, b2.NM_NA])
    print(f"\n[노르아드레날린 터짐] 통증 0 -> 0.6: {n1:.4f} · 머문 다음 스텝: {n2:.4f} (비 {n2 / n1:.3f})")
    assert n1 > 0.3 and 0 <= n2 <= 0.5 * n1
    assert float(lab.block("nm_prev")[0, b2.NM_NA]) == n1                      # 앞 스텝 값이 따로 남는다


def test_opioid_on_eating_and_touch():
    obs_lab = Lab()
    obs = quiet_obs(obs_lab)
    got = {}
    for name, kw in (("none", {}), ("eat", {"ate": 0.05}), ("touch", {"touch": 0.5})):
        lab = Lab()
        lab.step(obs, body_of(**kw))
        got[name] = float(lab.block("nm_burst")[0, b2.NM_OPI])
    print(f"\n[아편계 터짐] 없음 {got['none']:.4f} · 먹기(0.05) {got['eat']:.4f} · 닿음(0.5) {got['touch']:.4f}")
    assert got["none"] == 0.0 and got["eat"] > 0 and got["touch"] > 0
    # 깔린 아편계는 터짐을 느리게 따라간다(깔림 < 터짐, 터짐이 멎으면 서서히 내림)
    lab = Lab()
    lab.step(obs, body_of(ate=0.05))
    t1 = float(lab.block("nm_tonic")[0, b2.NM_OPI])
    assert 0 < t1 < got["eat"]
    for _ in range(3):
        lab.step(obs, body_of())
    assert 0 < float(lab.block("nm_tonic")[0, b2.NM_OPI]) < got["eat"]


def test_tonic_copies_body_levels():
    lab = Lab()
    obs = quiet_obs(lab)
    lv = [0.11, 0.22, 0.33, 0.44, 0.55]
    bd = body_of()
    bd[0, b2.BI_NM0:b2.BI_NM0 + 5] = lv
    lab.step(obs, bd)
    tonic = lab.block("nm_tonic")[0]
    assert np.allclose(tonic[:5], lv, atol=1e-6)
    ach_awake = float(tonic[b2.NM_ACH])
    # 느린파 잠(단계 1)과 REM(단계 2)
    outs = {}
    for stage_count, name in ((0.0, "sws"), (8.0, "rem")):
        lab = Lab()
        lab.block("sleep")[0, b2.SL_S] = 0.6
        lab.block("sleep")[0, b2.SL_ASLEEP] = 1.0
        lab.block("sleep")[0, b2.SL_COUNT] = stage_count
        lab.step(obs, body_of())
        outs[name] = (float(lab.block("sleep")[0, b2.SL_STAGE]), float(lab.block("nm_tonic")[0, b2.NM_ACH]))
    print(f"\n[아세틸콜린 깔림] 깸 {ach_awake:.3f} · 느린파 잠(단계 {outs['sws'][0]:.0f}) {outs['sws'][1]:.3f} · REM(단계 {outs['rem'][0]:.0f}) {outs['rem'][1]:.3f}")
    assert outs["sws"][0] == 1.0 and outs["rem"][0] == 2.0
    assert ach_awake > outs["sws"][1] and outs["rem"][1] > outs["sws"][1]


def test_rbar_tracks_reward_rate():
    lab = Lab()
    for _ in range(500):
        lab.block("rew")[0, b2.R_TOT] = 0.1
        call_nm(lab)
    rb, life = (float(x) for x in lab.block("rbar")[0])
    print(f"\n[보상 빠르기] r = 0.1을 500스텝: r̄ = {rb:.4f} · 평생 평균 = {life:.4f}")
    assert abs(rb - 0.1) < 0.02 and 0 < life < rb
    for _ in range(100):
        lab.block("rew")[0, b2.R_TOT] = 0.0
        call_nm(lab)
    rb2, life2 = (float(x) for x in lab.block("rbar")[0])
    print(f"[보상 빠르기] r = 0으로 100스텝 뒤: r̄ = {rb2:.4f} · 평생 평균 = {life2:.4f}")
    assert rb2 < rb and abs(life2 - life) < abs(rb2 - rb)                     # 평생 평균은 더 느리게 움직인다
    # 깔린 도파민이 평생 평균을 웃돌면 다음 조각의 ρ가 양수가 된다(여기서는 두 값만 낸다)
    assert rb > life


def test_nm_lesion():
    lab = Lab()
    obs = quiet_obs(lab)
    lab.step(obs, body_of(pain=0.0))
    for _ in range(3):
        lab.block("delta")[0, :] = [0.1, 1.0]
        lab.step(obs, body_of(pain=0.8, ate=0.05, touch=0.5))
    assert np.abs(lab.block("nm_burst")[0]).sum() > 0 and lab.block("nm_tonic")[0, b2.NM_ACH] > 0
    lab.lesion("nm")
    lab.block("delta")[0, :] = [0.1, 1.0]
    lab.step(obs, body_of(pain=0.8, ate=0.05, touch=0.5))
    assert (lab.block("nm_burst")[0] == 0).all()
    assert (lab.block("nm_tonic")[0, b2.NM_ACH:] == 0).all()
    assert (lab.block("nm_drive")[0] == 0).all()
    # 입력 칸에서도 사라진다
    lab.step(obs, body_of(pain=0.8, ate=0.05, touch=0.5))
    i0 = int(lab.P[b2.BQ_IN0])
    assert (lab.obs[0, i0 + b2.BIN2_BURST0:i0 + b2.BIN2_BURST0 + 7] == 0).all()


def test_wanting_vs_liking():
    """시험 11: 도파민을 뺀 개체는 원함(도파민 터짐)이 없어지지만 좋아함(r_l)은 같다."""
    rl, burst = {}, {}
    for name, da_gain in (("intact", 1.0), ("no_da", 0.0)):
        lab = Lab()
        lab.gene("nm_gain")[0, b2.NM_DA] = da_gain
        obs = quiet_obs(lab)
        rows = []
        for t in range(8):
            kw = {"ate": 0.05} if t == 4 else {}
            lab.step(obs, body_of(energy=0.5 + (0.05 if t >= 4 else 0.0), **kw))
            rows.append(float(lab.block("rew")[0, b2.R_L]))
        rl[name] = np.array(rows)
        lab.block("delta")[0, :] = [0.1, 1.0]                                  # 같은 예측 오차를 손으로
        call_nm(lab)
        burst[name] = float(lab.block("nm_burst")[0, b2.NM_DA])
    print(f"\n[좋아함] r_l(멀쩡) = {np.round(rl['intact'], 4).tolist()}\n         r_l(도파민 뺌) = {np.round(rl['no_da'], 4).tolist()}"
          f"\n[원함] 같은 δ̃ = 1.0 -> 도파민 터짐 멀쩡 {burst['intact']:.4f} · 도파민 뺌 {burst['no_da']:.4f}")
    assert np.allclose(rl["intact"], rl["no_da"], atol=1e-6)
    assert rl["intact"].max() > 0.05                                           # 먹은 다음 스텝에 좋아함이 실제로 뜬다
    assert burst["intact"] > 0.5 and burst["no_da"] == 0.0


def test_liking_comes_from_opioid_rise_only():
    lab = Lab()
    obs = quiet_obs(lab)
    r_l = []
    for t in range(8):
        lab.step(obs, body_of(ate=0.05) if t in (2, 3, 4) else body_of())
        r_l.append(float(lab.block("rew")[0, b2.R_L]))
    print(f"\n[r_l] 먹기 셋째~다섯째 스텝: {np.round(r_l, 4).tolist()}")
    assert r_l[0] == r_l[1] == r_l[2] == 0.0 and r_l[3] > 0                    # 터짐이 뜬 다음 스텝에 보상이 온다
    assert r_l[4] == 0.0                                                       # 같은 크기가 이어지면 오름이 없다
    rw = lab.block("rew")[0]
    assert abs(rw[b2.R_TOT] - (rw[b2.R_H] + rw[b2.R_L] + rw[b2.R_P])) < 1e-6
    # 무게 w_like = 0이면 좋아함이 사라진다
    lab = Lab()
    lab.gene("rew_w")[0, b2.W_LIKE] = 0.0
    for t in range(8):
        lab.step(obs, body_of(ate=0.05) if t in (2, 3, 4) else body_of())
        assert lab.block("rew")[0, b2.R_L] == 0.0


def test_nm_drive_and_aux():
    lab = Lab()
    obs = quiet_obs(lab)
    for _ in range(50):
        lab.step(obs, body_of(pain=0.4, energy=0.3, touch=0.5))
    d = lab.block("nm_drive")[0]
    print(f"\n[분비 기울임] 도파민 {d[0]:+.4f} · 세로토닌 {d[1]:+.4f} · 노르아드레날린 {d[2]:+.4f} · 옥시토신 {d[3]:+.4f} · 코르티솔 {d[4]:+.4f}")
    assert d[b2.NM_OXT] > 0 and d[b2.NM_CORT] > 0 and d[b2.NM_NA] == 0.0
    calm = Lab()
    for _ in range(50):
        calm.step(obs, body_of())
    dc = calm.block("nm_drive")[0]
    assert dc[b2.NM_CORT] == 0.0 and dc[b2.NM_OXT] == 0.0
    assert dc[b2.NM_5HT] > d[b2.NM_5HT]                                        # 배부르고 아프지 않으면 세로토닌 쪽이 더 크다


def test_input_cells_carry_bursts_and_tonic():
    lab = Lab()
    obs = quiet_obs(lab)
    i0 = int(lab.P[b2.BQ_IN0])
    lab.step(obs, body_of(pain=0.0))
    lab.step(obs, body_of(pain=0.8, ate=0.05))
    burst = lab.block("nm_burst")[0].copy()
    tonic = lab.block("nm_tonic")[0].copy()
    lab.step(obs, body_of(pain=0.8, ate=0.05))                                 # 입력 칸은 앞 스텝에 나온 값을 싣는다
    got = lab.obs[0, i0 + b2.BIN2_BURST0:i0 + b2.BIN2_BURST0 + 7]
    assert np.allclose(got, burst, atol=1e-6) and np.abs(got).sum() > 0
    got_t = lab.obs[0, i0 + b2.BIN2_TONIC0:i0 + b2.BIN2_TONIC0 + 2]
    assert np.allclose(got_t, tonic[b2.NM_ACH:], atol=1e-6)
    assert lab.obs[0, i0 + b2.BIN2_USED:i0 + 40].sum() == 0.0


def test_nm_extreme_inputs():
    for val in (0.0, 1e6, -1e6):
        lab = Lab(n=2)
        obs = np.full((2, lab.cfg.n_in), 1e6 if val else 0.0, dtype=np.float32)
        bd = np.full((2, b2.N_BI), val)
        for _ in range(60):
            lab.block("delta")[:, :] = val
            lab.step(obs, bd)
        for name in ("nm_burst", "nm_tonic", "nm_prev", "rbar", "nm_drive", "nm_aux", "rew"):
            assert np.isfinite(lab.block(name)).all(), (val, name)
        assert (np.abs(lab.block("nm_burst")) <= 3.0).all()


def test_nm_blocks_and_genes_registered():
    cfg = Lab().cfg
    st, ge = b2.block_table(cfg), b2.block_table(cfg, genes=True)
    for name, n in (("nm_burst", 7), ("nm_tonic", 7), ("nm_prev", 7), ("rbar", 2), ("nm_drive", 5), ("delta", 2), ("nm_aux", 2)):
        assert st[name][1] == n, name
    for name in ("nm_bias", "nm_gain"):
        assert ge[name][1] == 7, name
    assert (b2.NM_DA, b2.NM_5HT, b2.NM_NA, b2.NM_OXT, b2.NM_CORT, b2.NM_ACH, b2.NM_OPI) == tuple(range(7))
    g = b2.gene_defaults(cfg, True)
    s0, b0 = ge["nm_gain"][0], ge["nm_bias"][0]
    assert (g[s0:s0 + 7] == 1.0).all() and (g[b0:b0 + 7] == 0.0).all()
    gm = b2.gene_defaults(cfg, False)
    for name in ("nm_bias", "nm_gain"):                                    # 이 부위의 기본값은 새 · 넘어온 개체가 같다(시상 유전자는 다르다)
        s, n = ge[name]
        assert np.array_equal(g[s:s + n], gm[s:s + n])
