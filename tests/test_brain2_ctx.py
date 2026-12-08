"""뇌 2.0 "다" 단계 조각 14 시험 — 겉질 보강(설계 7절): 세 겹 가중치 · 억제 풀 · 조절물질 이득 · 작업 기억 → 겉질 이득 · 가지치기. 11절 시험 6(기다렸다 반응) · 18(타고난 것이 안 흐려진다).

뇌만 떼어 `Lab(cortex=True)`(진짜 겉질 커널을 세계와 같은 차례로 부른다)로 돌린다. 시험 6 · 18은 **닫힌 고리 작은 방**(낸 반응에 따라 다음 보상 · 몸 신호가 바뀌는 함수 몇 줄).
판정선은 잰 값을 보고 느슨하게 잡았다(구현 계획 "조각 14를 지으며 정해진 것"에 잰 값).

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain2_ctx.py
"""
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_ctx as bc  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import ACT_THRUST, ACT_TURN  # noqa: E402
from kkumteul.world import World  # noqa: E402

W3 = dict(brain2_ctx_w3=True)
GAINS = dict(brain2_ctx_inh=True, brain2_ctx_nm=True, brain2_ctx_wmg=True)
CTX_BLOCKS = ("ctx_s", "ctx_scale", "ctx_slow", "ctx_use")


def body_of(n: int = 1, **kw) -> np.ndarray:
    x = np.zeros((n, b2.N_BI))
    x[:, b2.BI_ENERGY] = 1.0
    for key, v in kw.items():
        x[:, getattr(b2, "BI_" + key.upper())] = v
    return x


def quiet(lab) -> np.ndarray:
    obs = np.zeros((lab.n, lab.cfg.n_in), dtype=np.float32)
    obs[:, 2 * lab.cfg.vision_sectors + 7] = 1.0
    return obs


def drive(lab, steps: int, seed: int = 0, da: float | None = None, na: float | None = None, ate_every: int = 7, cols: int = 16) -> np.ndarray:
    """성긴 무작위 감각 줄을 넣어 돌린다(스텝마다 은닉을 모아 돌려준다). da · na를 주면 스텝마다 그 터짐을 손으로 세운다(겉질이 앞 스텝의 터짐으로 읽는다)."""
    g = np.random.default_rng(seed)
    hs = []
    for t in range(steps):
        obs = quiet(lab)
        obs[:, :cols] = g.random((lab.n, cols)) * (g.random((lab.n, cols)) < 0.3)
        bd = body_of(lab.n, ate=0.3 if (ate_every and t % ate_every == 0) else 0.0)
        if da is not None:
            lab.block("nm_burst")[:, b2.NM_DA] = da
        if na is not None:
            lab.block("nm_burst")[:, b2.NM_NA] = na
        lab.step(obs, bd)
        hs.append(lab.h.copy())
    return np.array(hs)


def slow_of(lab, i: int = 0):
    """굳은 겹을 (입력 → 은닉 (n_in, H), 은닉 → 은닉 (H, H))로."""
    n_in, H = lab.cfg.n_in, lab.cfg.h_max
    s = lab.block("ctx_slow")[i]
    return s[:n_in * H].reshape(n_in, H), s[n_in * H:].reshape(H, H)


def cs(lab, col: int, i: int = 0) -> float:
    return float(lab.block("ctx_s")[i, col])


def put_to_sleep(lab, steps: int = 55) -> int:
    """수면 압력을 손으로 올려 재운다(조용한 입력 · 압력 1에서 깨는 문턱까지 약 64스텝이라 55스텝은 내내 잠이다). 돌려주는 값 = 잠든 스텝 수."""
    lab.block("sleep")[:, b2.SL_S] = 1.0
    n = 0
    for _ in range(steps):
        lab.step(quiet(lab), body_of(lab.n))
        n += int(lab.block("sleep")[0, b2.SL_ASLEEP] > 0.5)
    return n


# =====================================================================================================================
# 틀: 배치 · 버전 · 설정 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.MAX_BLOCKS == 112
    assert b2.SWITCHES[-6:-1] == ("ctx_w3", "ctx_inh", "ctx_nm", "ctx_wmg", "ctx_prune") and b2.SWITCHES[-7] == "sr" and len(b2.SWITCHES) == 24
    assert b2.L_SW_CTX_W3 == b2.L_SW0 + 18 and b2.L_SW_CTX_PRUNE == b2.L_SW0 + 22 and b2.L_K0 == b2.L_SW0 + 24
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-12:-8] == list(CTX_BLOCKS) and names[-13] == "sr_out" and len(names) == 96               # 새 상태 블록은 끝에만
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-10:-6] == ["ctx_gain", "ctx_wm_m", "ctx_plast", "ctx_prune"] and gnames[-11] == "sr_gain" and len(gnames) == 43
    assert rngmod.S_B2_PLACE == 50 and not hasattr(rngmod, "S_B2_CTX")                                  # 난수는 새 용도 없이(M 뽑기는 S_B2_GENE의 제 유전자 칸 번호)
    cfg = Lab(n=1, **W3).cfg
    assert len(b2._BQ) == len(b2.pack_brain_params(cfg))
    tab, H, n_in = b2.block_table(cfg), cfg.h_max, cfg.n_in
    syn = n_in * H + H * H
    assert tab["ctx_s"][1] == b2.N_CS == 18 and tab["ctx_scale"][1] == 2 * H and tab["ctx_slow"][1] == syn and tab["ctx_use"][1] == syn
    per_agent = sum(tab[name][1] for name in CTX_BLOCKS)
    assert (n_in, H, syn, per_agent) == (160, 64, 14336, 28818)                                         # 개체당 늘어난 칸(시냅스 크기 배열 둘 + 146)
    gtab = b2.block_table(cfg, genes=True)
    assert [gtab[n][1] for n in ("ctx_gain", "ctx_wm_m", "ctx_plast", "ctx_prune")] == [4, 4 * H, 4, 2]


def test_validation_and_preset():
    with pytest.raises(ValueError, match="brain2_ctx_prune"):
        small("stage4", "conflict", "brain2", brain2_ctx_prune=True)                                   # 세 겹 없이는 못 켠다
    with pytest.raises(ValueError, match="brain2_ctx_prune"):
        small("stage4", "conflict", "brain2", brain2_ctx_w3=True, brain2_ctx_prune=True, synapse_cost=0.0)   # 시냅스 유지비 없이는 못 켠다
    with pytest.raises(ValueError, match="perturb_sigma"):
        small("stage4", "conflict", "brain2", brain2_ctx_w3=True, perturb_sigma=0.1)
    with pytest.raises(ValueError, match="brain2_wm"):
        small("stage4", "conflict", "brain2", brain2_ctx_wmg=True, brain2_wm=False)
    with pytest.raises(ValueError, match="brain2_nm"):
        small("stage4", "conflict", "brain2", brain2_ctx_nm=True, brain2_nm=False)
    for bad in (dict(brain2_ctx_tag=-1.0), dict(brain2_ctx_prune_frac=0.95), dict(brain2_ctx_fast_tau=0.5), dict(brain2_ctx_mig=2.0),
                dict(brain2_ctx_slow_budget=-0.1), dict(brain2_ctx_prune_rounds=0)):
        with pytest.raises(ValueError, match="brain2_ctx"):
            small("stage4", "conflict", "brain2", **bad)
    c = small("stage4", "conflict", "brain2_ctx")
    assert c.brain2_ctx_w3 and c.brain2_ctx_inh and c.brain2_ctx_nm and c.brain2_ctx_wmg and not c.brain2_ctx_prune and c.brain2_place
    p = small("stage4", "conflict", "brain2_place")
    assert not (p.brain2_ctx_w3 or p.brain2_ctx_inh or p.brain2_ctx_nm or p.brain2_ctx_wmg or p.brain2_ctx_prune)     # 앞 preset은 안 켠다


def test_default_genes_fresh_and_migrated():
    new = Lab(n=2)
    assert np.allclose(new.gene("ctx_gain")[0], [1.0, 0.5, 0.3, 0.3]) and np.allclose(new.gene("ctx_plast")[0], [0.02, 0.05, 2.0, 300.0])
    assert np.allclose(new.gene("ctx_prune")[0], [0.3, 400.0])
    m = new.gene("ctx_wm_m")
    assert abs(float(m.std()) - new.cfg.brain2_ctx_wm_sigma) < 0.06 and not np.allclose(m[0], m[1])    # M은 개체마다 뽑는다
    old = Lab(n=2, fresh=False)                                                                         # 넘어온 개체: 이득 · M · 가지치기 몫 0(옛 신경망과 같게) · 배움 유전자는 같다
    assert not old.gene("ctx_gain").any() and not old.gene("ctx_wm_m").any() and np.allclose(old.gene("ctx_prune")[0], [0.0, 400.0])
    assert np.allclose(old.gene("ctx_plast")[0], [0.02, 0.05, 2.0, 300.0])
    half = Lab(n=2, fresh=False, brain2_ctx_mig=0.5)                                                    # 분기 실험 팔: 넘어온 개체에 새 개체 값의 몫
    assert np.allclose(half.gene("ctx_gain")[0], [0.5, 0.25, 0.15, 0.15]) and np.allclose(half.gene("ctx_prune")[0], [0.15, 400.0])
    assert abs(float(half.gene("ctx_wm_m").std()) - 0.15) < 0.04


def test_all_off_runs_old_kernel_and_touches_nothing():
    """스위치가 모두 꺼지면 겉질은 옛 커널이 돌고 조각 14의 블록은 한 칸도 안 움직인다."""
    lab = Lab(n=2, seed=1, cortex=True)
    assert not b2.ctx_active(lab.L)
    drive(lab, 150)
    tab = b2.block_table(lab.cfg)
    assert not lab.b[:, tab["ctx_s"][0]:].any() and np.abs(lab.Hin).max() > 0.01                        # 옛 평생 배움은 돈다
    for name in ("w3", "inh", "nm", "wmg"):
        assert b2.ctx_active(Lab(n=1, cortex=True, **{"brain2_ctx_" + name: True}).L)


def test_zero_gain_genes_equal_old_network():
    """이득 스위치를 켜도 유전자가 0이면(g_I = g_n = c_a = c_r = 0 · M = 0) 옛 신경망 · 옛 평생 배움과 같다(셈 차례만 달라 1e-5 안)."""
    ref = Lab(n=2, seed=1, cortex=True)
    h_ref = drive(ref, 200)
    z = Lab(n=2, seed=1, cortex=True, **GAINS, brain2_ctx_g_inh=0.0, brain2_ctx_g_na=0.0, brain2_ctx_ach_in=0.0, brain2_ctx_ach_rec=0.0,
            brain2_ctx_wm_sigma=0.0)
    h_z = drive(z, 200)
    assert np.abs(h_z - h_ref).max() < 1e-5 and np.abs(z.Hin - ref.Hin).max() < 1e-5 and np.abs(z.Hrec - ref.Hrec).max() < 1e-5
    assert np.abs(z.u - ref.u).max() < 1e-5 and not z.block("ctx_slow").any() and not z.block("ctx_use").any()
    mig = Lab(n=2, seed=1, cortex=True, fresh=False, **GAINS)                                           # 넘어온 개체(유전자 기본 0)도 옛 신경망과 같다
    assert np.abs(drive(mig, 100) - drive(Lab(n=2, seed=1, cortex=True, fresh=False), 100)).max() < 1e-5


# =====================================================================================================================
# 이득: 억제 풀 · 조절물질 · 작업 기억 — 식이 파이썬 참조 구현과 같다 · 끈 팔에서 사라진다
# =====================================================================================================================
def ref_forward(lab, i, obs, h_prev, w3: bool) -> np.ndarray:
    """겉질 한 스텝의 참조 구현(설계 7.1 ~ 7.3): 스텝 앞에 떠 둔 상태에서 h를 다시 센다."""
    L, g, b = lab.L, lab.g[i].astype(np.float64), lab._snap_b
    H = lab.cfg.h_max
    nh = int(lab.n_hidden[i])
    if w3:
        sin, srec = lab._snap_slow
        win = lab.Win[i].astype(np.float64) + lab._snap_Hin + sin
        wrec = lab.Wrec[i].astype(np.float64) + lab._snap_Hrec + srec
    else:
        al = lab.alpha[i].astype(np.float64)[None, :]
        win = lab.Win[i] + al * lab._snap_Hin
        wrec = lab.Wrec[i] + al * lab._snap_Hrec
    gg = g[b2.block_table(lab.cfg, genes=True)["ctx_gain"][0]:][:4]
    ach = float(b[lab.L[b2.K_NM_TONIC] + b2.NM_ACH])
    na = max(float(b[lab.L[b2.K_NM_BURST] + b2.NM_NA]), 0.0)
    c_in = c_rec = gain = 1.0
    if L[b2.L_SW_CTX_NM]:
        c_in, c_rec, gain = 1.0 + gg[b2.CG_ACH_IN] * ach, max(1.0 - gg[b2.CG_ACH_REC] * ach, 0.0), 1.0 + gg[b2.CG_NA] * na
    if L[b2.L_SW_CTX_INH]:
        gain /= 1.0 + gg[b2.CG_INH] * np.abs(h_prev[:nh]).mean()
    gk = np.full(H, gain)
    if L[b2.L_SW_CTX_WMG]:
        M = g[b2.block_table(lab.cfg, genes=True)["ctx_wm_m"][0]:][:b2.N_WM * H].reshape(b2.N_WM, H)
        m = b[lab.L[b2.K_WM]:lab.L[b2.K_WM] + b2.N_WM].astype(np.float64)
        gk = gk * np.clip(1.0 + m @ M, 0.0, lab.cfg.brain2_ctx_gain_max)
    a = lab.bh[i] + c_in * (obs.astype(np.float64) @ win) + c_rec * (h_prev.astype(np.float64) @ wrec)
    return np.tanh(gk * a)


def snap(lab, i: int = 0) -> None:
    """스텝 앞의 상태를 떠 둔다(참조 구현이 읽는다)."""
    lab._snap_b = lab.b[i].astype(np.float64).copy()
    lab._snap_Hin, lab._snap_Hrec = lab.Hin[i].astype(np.float64).copy(), lab.Hrec[i].astype(np.float64).copy()
    lab._snap_slow = tuple(x.astype(np.float64).copy() for x in slow_of(lab, i))
    lab._snap_h = lab.h[i].copy()
    lab._snap_ep = (lab.epre_in[i].astype(np.float64).copy(), lab.epre_h[i].astype(np.float64).copy(), lab.epost[i].astype(np.float64).copy())
    lab._snap_age = int(lab.age[i])


@pytest.mark.parametrize("arm", [dict(GAINS), dict(brain2_ctx_inh=True), dict(brain2_ctx_nm=True), dict(brain2_ctx_wmg=True), dict(GAINS, **W3)])
def test_gain_formula_matches_reference(arm):
    lab = Lab(n=1, seed=3, cortex=True, **arm)
    worst = 0.0
    g = np.random.default_rng(5)
    for t in range(40):
        obs = quiet(lab)
        obs[:, :16] = g.random((1, 16)) * (g.random((1, 16)) < 0.4)
        if t % 6 == 0:
            lab.block("nm_burst")[:, b2.NM_NA] = 0.8                 # 두드러진 일: 이득이 오르고 앞이마 문이 열려 작업 기억 칸이 쓰인다
        snap(lab)
        lab.step(obs, body_of(1, nm0=0.5))
        want = ref_forward(lab, 0, lab.obs[0], lab._snap_h, bool(arm.get("brain2_ctx_w3")))
        worst = max(worst, float(np.abs(lab.h[0] - want).max()))
    assert worst < 2e-5, worst
    assert np.abs(lab.block("wm")).max() > 0.1                       # 작업 기억 칸이 실제로 쓰였다(이득 길이 빈 채 통과한 것이 아니다)


def test_inhibition_pool_divides_and_zero_gene_is_identity():
    """억제 풀: 활동이 클수록 이득이 준다(나누는 값 = 1 + g_I × 평균|h(앞 스텝)|) — 센 입력에서 나누는 값이 더 크다 · g_I = 0이면 끈 팔과 같다."""
    def mean_h(scale, **kw):
        lab = Lab(n=1, seed=2, cortex=True, **kw)
        lab.eta[:] = 0.0
        lab.Win *= 4.0                                               # 타고난 입력 가중치를 키워 활동이 눈에 띄게(기본 0.1에서는 |h|가 0.2 언저리다)
        g = np.random.default_rng(1)
        out = []
        for _ in range(60):
            obs = quiet(lab)
            obs[:, :32] = scale * g.random((1, 32))
            lab.step(obs, body_of())
            out.append(float(np.abs(lab.h).mean()))
        return float(np.mean(out[20:])), cs(lab, b2.CS_DIV)
    off_w, _ = mean_h(0.3)
    off_s, _ = mean_h(1.5)
    on_w, div_w = mean_h(0.3, brain2_ctx_inh=True, brain2_ctx_g_inh=2.0)
    on_s, div_s = mean_h(1.5, brain2_ctx_inh=True, brain2_ctx_g_inh=2.0)
    zero_s, div0 = mean_h(1.5, brain2_ctx_inh=True, brain2_ctx_g_inh=0.0)
    print(f"\n[억제 풀] 평균|h| 약한 입력 끔 {off_w:.3f} 켬 {on_w:.3f}(나누는 값 {div_w:.2f}) · 센 입력 끔 {off_s:.3f} 켬 {on_s:.3f}(나누는 값 {div_s:.2f}) · g_I 0 {zero_s:.3f}")
    assert on_s < 0.8 * off_s and on_w < 0.8 * off_w and div_s > div_w + 0.2 > 1.2   # 활동이 커질수록 나누는 값이 커진다(출력 |h|의 줄어든 몫은 tanh의 포화에 가려 센 입력에서 더 크지 않다)
    assert abs(zero_s - off_s) < 1e-5 and div0 == 1.0


def test_neuromodulators_change_gain_and_input_weighting():
    """노르아드레날린 터짐이 온 겉질의 이득을 올린다 · 아세틸콜린이 높으면 감각 입력의 몫이 커지고 되먹임의 몫이 준다(낯선 곳에서는 바깥을 더 믿는다)."""
    def probe(na, ach, **kw):
        lab = Lab(n=1, seed=4, cortex=True, **kw)
        lab.eta[:] = 0.0
        lab.Win *= 3.0
        lab.Wrec *= 3.0
        g = np.random.default_rng(2)
        obs = quiet(lab)
        obs[:, :24] = g.random((1, 24))
        for _ in range(5):
            lab.step(obs, body_of())
        lab.block("nm_burst")[:, b2.NM_NA] = na
        lab.block("nm_tonic")[:, b2.NM_ACH] = ach
        h0 = lab.h[0].copy()
        lab.step(obs, body_of())
        base = lab.h[0].copy()
        # 같은 상태에서 감각만 바꾼 때와 되먹임(앞 은닉)만 바꾼 때의 반응 차
        outs = []
        for which in ("in", "rec"):
            lab.h[0] = h0 if which == "in" else -h0
            o2 = obs.copy()
            if which == "in":
                o2[:, :24] = 1.0 - o2[:, :24]
            lab.block("nm_burst")[:, b2.NM_NA] = na
            lab.block("nm_tonic")[:, b2.NM_ACH] = ach
            lab.step(o2, body_of())
            outs.append(float(np.abs(lab.h[0] - base).mean()))
        return float(np.abs(base).mean()), outs[0], outs[1]
    on = dict(brain2_ctx_nm=True)
    m_lo, _, _ = probe(0.0, 0.6, **on)
    m_hi, _, _ = probe(0.9, 0.6, **on)
    _, in_lo, rec_lo = probe(0.0, 0.1, **on)
    _, in_hi, rec_hi = probe(0.0, 1.0, **on)
    off_lo, _, _ = probe(0.0, 0.6)
    off_hi, _, _ = probe(0.9, 0.6)
    print(f"\n[조절물질 이득] 평균|h| NA 터짐 0 → 0.9: {m_lo:.3f} → {m_hi:.3f}(끈 팔 {off_lo:.3f} → {off_hi:.3f}) · 감각을 바꾼 차 ACh 0.1 {in_lo:.3f} → 1.0 {in_hi:.3f} · "
          f"되먹임을 바꾼 차 {rec_lo:.3f} → {rec_hi:.3f}")
    assert m_hi > 1.1 * m_lo and m_hi / m_lo > off_hi / off_lo + 0.08   # 끈 팔에서는 터짐이 겉질에 입력 칸 하나로만 닿는다(이득은 그대로)
    assert in_hi > 1.1 * in_lo and rec_hi < 0.9 * rec_lo


# =====================================================================================================================
# 시험 6 — 기다렸다 반응: 단서 → 10스텝 빈 틈 → 반응. 작업 기억 문을 막으면 실패
# =====================================================================================================================
REW, GAP = 0.2, 10
CUE, GO = (2, 5), 9                              # 단서 A · B와 "지금 반응하라" 신호가 서는 시야 칸
CUE_N = (slice(16, 20), slice(20, 24))           # 단서 A · B만 듣는 뉴런 무리
L_N, R_N = slice(0, 8), slice(8, 16)             # 왼 · 오른 무리(신호만 듣는다)


def stim(lab, col=None) -> np.ndarray:
    obs = quiet(lab)
    if col is not None:
        obs[:, int(lab.groups[0, 0]) + col] = 1.0
    return obs


def plant(lab, gain_path: bool) -> None:
    """유전자를 심는다(진화가 찾았다고 치는 회로 — 이 시험은 기제를 본다): 단서 뉴런은 제 단서 칸만 듣고, 작업 기억 칸 0은 단서 A 뉴런을 · 칸 1은 단서 B 뉴런을 읽는다.
    gain_path면 왼 · 오른 무리(신호만 듣는다 · 신호는 두 무리를 **같게** 흥분시킨다)와 M(칸 0이 왼 무리의 이득을 키우고 오른 무리를 줄인다 · 칸 1은 거꾸로) · 돌기 출력 = 왼 무리 − 오른 무리."""
    n, H = lab.n, lab.cfg.h_max
    g0 = int(lab.groups[0, 0])
    W = lab._win
    W[:, :, 16:24] = 0.0
    W[:, g0 + CUE[0], CUE_N[0]] = 2.0
    W[:, g0 + CUE[1], CUE_N[1]] = 2.0
    ww = lab.gene("wm_w").reshape(n, b2.N_WM, H)
    ww[:] = 0.0
    ww[:, 0, CUE_N[0]] = 1.0
    ww[:, 1, CUE_N[1]] = 1.0
    if lab.cortex:
        lab.Wrec[:, :, 16:24] = 0.0
        lab.bh[:, 16:24] = 0.0
    if gain_path:
        W[:, :, 0:16] = 0.0
        lab.Wrec[:, :, 0:16] = 0.0
        lab.bh[:, 0:16] = 0.0
        W[:, g0 + GO, 0:16] = 1.5
        lab.Wout[:, ACT_TURN, :] = 0.0
        lab.Wout[:, ACT_TURN, L_N] = 0.4
        lab.Wout[:, ACT_TURN, R_N] = -0.4
        lab.bout[:, ACT_TURN] = 0.0
        M = lab.gene("ctx_wm_m").reshape(n, b2.N_WM, H)
        M[:] = 0.0
        M[:, 0, L_N], M[:, 0, R_N] = 1.2, -1.2
        M[:, 1, L_N], M[:, 1, R_N] = -1.2, 1.2


def run_gain_path(seed: int, n_tr: int = 60, block: bool = False, **cfg) -> dict:
    """겉질 이득 길(배움 없이): 작업 기억이 붙든 단서가 뉴런의 이득을 골라, 10스텝 뒤 같은 신호에 겉질의 돌기 제안이 단서를 따라 갈린다. 반응 = 문을 지난 돌기 명령의 부호."""
    base = dict(brain2_ctx_wmg=True, brain2_gate_explore=0.0, brain2_gate_explore_na=0.0)
    base.update(cfg)
    lab = Lab(n=1, seed=seed, cortex=True, **base)
    lab.eta[:] = 0.0
    plant(lab, True)
    if block:
        lab.gene("gate_theta")[:, b2.CH_WM0:] = 5.0                  # 앞이마 문을 막는다(두드러진 일에도 안 열린다)
    bd = body_of(1, nm0=0.5)                                         # 깔린 도파민이 최적(잊힘이 가장 작다)
    g = np.random.default_rng(seed + 31)
    ok, prop, held = [], [], []
    for _ in range(n_tr):
        c = int(g.integers(0, 2))
        for _ in range(int(g.integers(3, 8))):
            lab.step(quiet(lab), bd)
        lab.block("nm_burst")[:, b2.NM_NA] = 0.83                    # 단서는 두드러진 일
        lab.step(stim(lab, CUE[c]), bd)
        for _ in range(GAP):
            lab.step(quiet(lab), bd)
        held.append(float(np.abs(lab.block("wm")[0]).max()))
        lab.step(stim(lab, GO), bd)
        a = float(lab.act[0, ACT_TURN])
        ok.append((a > 0.05) if c == 0 else (a < -0.05))
        prop.append(float(lab.u[0, ACT_TURN]) * (1.0 if c == 0 else -1.0))
    return dict(acc=float(np.mean(ok)), prop=float(np.mean(prop)), held=float(np.mean(held)))


def test_t6_delayed_response_through_cortex_gain_path():
    rows = []
    for seed in range(4):
        on = run_gain_path(seed)
        blocked = run_gain_path(seed, block=True)
        nogain = run_gain_path(seed, brain2_ctx_wmg=False, brain2_ctx_inh=True, brain2_ctx_g_inh=0.0)     # 이득 길만 끈 팔(겉질 보강 커널은 그대로 돈다)
        lesion = run_gain_path(seed, brain2_wm=False, brain2_ctx_wmg=False, brain2_ctx_inh=True, brain2_ctx_g_inh=0.0)
        rows.append((on, blocked, nogain, lesion))
        assert on["acc"] >= 0.95 and on["prop"] > 0.5 and on["held"] > 0.4, (seed, on)
        assert blocked["acc"] <= 0.05 and abs(blocked["prop"]) < 0.05 and blocked["held"] < 0.05, (seed, blocked)   # 문을 막으면 붙든 것이 없어 반응이 안 선다
        assert nogain["acc"] <= 0.05 and nogain["held"] > 0.4, (seed, nogain)                               # 붙들고는 있으나 겉질에 안 닿는다
        assert lesion["acc"] <= 0.05, (seed, lesion)
    print("\n[시험 6 겉질 이득 길] " + " · ".join(f"씨앗 {s}: 맞힌 몫 {r[0]['acc']:.2f}(제안 {r[0]['prop']:+.2f} · 붙든 |m| {r[0]['held']:.2f}) 문 막음 {r[1]['acc']:.2f} "
                                              f"이득 길 끔 {r[2]['acc']:.2f} 작업 기억 병변 {r[3]['acc']:.2f}" for s, r in enumerate(rows)))


def run_bg_path(seed: int, n_tr: int = 800, block: bool = False, lesion: str | None = None, n: int = 8, **cfg) -> float:
    """기저핵 길(배워서): 신호 스텝에 더 열린 돌기 문(왼 · 오른)이 반응이다. 단서 A에 왼쪽 · B에 오른쪽이면 다음 스텝에 보상. 문은 x̂의 작업 기억 칸을 읽어 배운다."""
    cfg.setdefault("brain2_gate_explore", 1.0)
    lab = Lab(n=n, seed=seed, n_hidden=24, **cfg)
    plant(lab, False)
    lab.gene("gate")[:, b2.GT_ALPHA_G] = 0.2
    lab.gene("gate")[:, b2.GT_ALPHA_N] = 0.2
    if block:
        lab.gene("gate_theta")[:, b2.CH_WM0:] = 5.0
    if lesion:
        lab.lesion(lesion)
    g = np.random.default_rng(seed + 31)
    bd = body_of(n, nm0=0.5)
    r, ok = np.zeros(n), []
    for _ in range(n_tr):
        for _ in range(int(g.integers(3, 8))):
            lab.step(quiet(lab), bd, rew=r)
            r = np.zeros(n)
        cue = g.integers(0, 2, n)
        obs = quiet(lab)
        for i in range(n):
            obs[i, int(lab.groups[0, 0]) + CUE[cue[i]]] = 1.0
        lab.block("nm_burst")[:, b2.NM_NA] = 0.83
        lab.step(obs, bd, rew=r)
        for _ in range(GAP):
            lab.step(quiet(lab), bd, rew=r)
        lab.step(stim(lab, GO), bd, rew=r)
        g2 = lab.block("gate").reshape(n, b2.N_CH)[:, [b2.CH_LEFT, b2.CH_RIGHT]].astype(np.float64)
        a = np.argmax(g2 + g.normal(0.0, 0.05, (n, 2)), axis=1)
        good = a == cue
        r = np.where(good, REW, 0.0)
        ok.append(good)
    return float(np.array(ok)[-150:].mean())


def test_t6_delayed_response_learned_by_gates_reading_wm():
    """문이 작업 기억 칸을 읽어 배우는 길(조각 5 · 6이 지은 것 — 겉질을 안 거친다). 도파민 기준선을 끈 방에서 잰다: 기본 기준선(tau 200)에서는 드문 보상이 기준선에 묻혀
    우연을 조금 넘는 데 그친다(잰 값 0.55 — 구현 계획 "조각 14"에 적음). 앞이마 문을 막거나 작업 기억을 끄면 우연 수준."""
    on = [run_bg_path(s, brain2_da_base_tau=0.0) for s in (0, 1)]
    blocked = run_bg_path(0, block=True, brain2_da_base_tau=0.0)
    lesion = run_bg_path(0, lesion="wm", brain2_da_base_tau=0.0)
    base = run_bg_path(0)
    print(f"\n[시험 6 기저핵 길] 끝 150번 맞힌 몫(기준선 끔) {np.round(on, 3)} · 앞이마 문 막음 {blocked:.3f} · 작업 기억 병변 {lesion:.3f} · 기본 기준선(tau 200) {base:.3f}")
    assert min(on) > 0.75 and blocked < 0.6 and lesion < 0.6


# =====================================================================================================================
# 세 겹 가중치: 깨어서는 빠른 겹만 · 식 · 문 · 나이 문 · 위 끝과 예산 · 잠에서 꼬리표 붙은 것만 굳은 겹으로
# =====================================================================================================================
def mk_w3(seed: int = 0, n: int = 1, **kw) -> Lab:
    lab = Lab(n=n, seed=seed, fresh=False, cortex=True, **{**W3, **kw})
    lab.eta[:] = 0.05                                                # 배움이 눈에 띄게(유전자 처음 값 0.01의 다섯 배 — 위 끝 0.2 안)
    return lab


def ref_fast_step(lab, i: int = 0):
    """빠른 겹 한 스텝의 참조 구현(설계 7.4): 스텝 앞에 떠 둔 상태와 스텝이 쓴 감각 · 은닉으로 Hin · Hrec을 다시 센다."""
    cfg, b, g = lab.cfg, lab._snap_b, lab.g[i].astype(np.float64)
    H, n_in = cfg.h_max, cfg.n_in
    gp = g[b2.block_table(cfg, genes=True)["ctx_plast"][0]:][:4]
    ach = float(b[lab.L[b2.K_NM_TONIC] + b2.NM_ACH])
    da = float(b[lab.L[b2.K_NM_BURST] + b2.NM_DA])
    age_gate = 1.0 + gp[b2.CP_AGE_K] * np.exp(-lab._snap_age / gp[b2.CP_AGE_TAU])
    gate_h = ach * age_gate
    ks, ksc = lab.L[b2.K_CTX_S], lab.L[b2.K_CTX_SCALE]
    if gate_h + abs(da) < cfg.brain2_ctx_gate_min:
        return lab._snap_Hin, lab._snap_Hrec, gate_h + abs(da)
    g0 = float(lab.eta[i]) * (1.0 - float(lab.fatigue[i]))
    gh, gr = g0 * gp[b2.CP_HEBB] * gate_h, g0 * gp[b2.CP_DA] * da
    keep = (1.0 - 1.0 / cfg.brain2_ctx_fast_tau) ** (b[ks + b2.CS_NSKIP] + 1.0)
    s_k, l2 = b[ksc:ksc + H], b[ksc + H:ksc + 2 * H]
    post = lab.h[i].astype(np.float64)
    ep_in, ep_h, ep_post = lab._snap_ep
    out = []
    for w_old, wg, pre, ep in ((lab._snap_Hin, lab.Win[i], lab.obs[i], ep_in), (lab._snap_Hrec, lab.Wrec[i], lab._snap_h, ep_h)):
        w0 = w_old * keep
        pre = pre.astype(np.float64)[:, None]
        w = w0 + gh * (pre * post[None, :] - post[None, :] ** 2 * w0) + gr * ep[:, None] * ep_post[None, :]
        cap = cfg.brain2_ctx_fast_cap * (np.abs(wg.astype(np.float64)) + cfg.brain2_ctx_cap_floor * s_k[None, :])
        out.append(np.clip(w, -cap, cap))
    l1 = np.abs(out[0]).sum(0) + np.abs(out[1]).sum(0)                # 시냅스 스케일링: 뉴런으로 드는 합이 예산을 넘으면 그 스텝 안에서 줄인다
    fk = np.minimum(1.0, cfg.brain2_ctx_fast_budget * l2 / np.maximum(l1, 1e-30))
    return out[0] * fk[None, :], out[1] * fk[None, :], gate_h + abs(da)


def test_fast_layer_step_matches_reference_and_slow_is_untouched_awake():
    lab = mk_w3(seed=2)
    g = np.random.default_rng(3)
    worst = 0.0
    for t in range(60):
        obs = quiet(lab)
        obs[:, :16] = g.random((1, 16)) * (g.random((1, 16)) < 0.4)
        lab.block("nm_burst")[:, b2.NM_DA] = float(g.uniform(-0.6, 0.9))
        snap(lab)
        lab.step(obs, body_of())
        assert lab.block("sleep")[0, b2.SL_ASLEEP] == 0.0
        if t == 0:
            continue                                                 # 첫 스텝은 뉴런 눈금을 재는 스텝(참조는 떠 둔 눈금을 읽는다)
        want_in, want_rec, gate = ref_fast_step(lab)
        worst = max(worst, float(np.abs(lab.Hin[0] - want_in).max()), float(np.abs(lab.Hrec[0] - want_rec).max()))
        assert abs(cs(lab, b2.CS_GATE) - gate) < 1e-5
        want_h = ref_forward(lab, 0, lab.obs[0], lab._snap_h, True)
        assert np.abs(lab.h[0] - want_h).max() < 2e-5
    assert worst < 2e-6, worst
    assert np.abs(lab.Hin).max() > 1e-4 and not lab.block("ctx_slow").any()              # 깨어 있는 동안에는 굳은 겹을 한 칸도 안 만진다
    assert cs(lab, b2.CS_NLEARN) >= 59 and cs(lab, b2.CS_DW) > 0.0                        # 첫 스텝은 깔린 아세틸콜린이 0이라 도파민이 작으면 건너뛴다


def test_plasticity_gate_skips_and_leak_is_applied_lazily():
    """배움 문(아세틸콜린 × 나이 문 + |도파민 터짐|)이 문턱 아래인 스텝은 빠른 겹을 안 만진다. 건너뛴 동안의 샘은 다음 배움 스텝에 한꺼번에 걸린다."""
    lab = mk_w3(seed=1, brain2_ctx_gate_min=0.5)
    lab.age[:] = 100000                                              # 나이 문 1
    drive(lab, 30, da=0.5)
    assert cs(lab, b2.CS_NLEARN) == 30
    hin = lab.Hin.copy()
    lab.g[:, b2.block_table(lab.cfg, genes=True)["nm_gain"][0] + b2.NM_ACH] = 0.0       # 아세틸콜린을 0으로(문 = |도파민 터짐|뿐)
    lab.block("nm_tonic")[:, b2.NM_ACH] = 0.0
    for _ in range(7):
        lab.block("nm_burst")[:, b2.NM_DA] = 0.2                     # 문턱 0.5 아래
        lab.step(quiet(lab), body_of())
    assert np.array_equal(lab.Hin, hin) and cs(lab, b2.CS_NSKIP) == 7 and cs(lab, b2.CS_NLEARN) == 30 and cs(lab, b2.CS_DW) == 0.0
    lab.eta[:] = 0.0                                                 # 걸음 0: 다음 배움 스텝은 샘(과 예산)만 건다
    lab.block("nm_burst")[:, b2.NM_DA] = 0.9
    lab.step(quiet(lab), body_of())
    keep = (1.0 - 1.0 / lab.cfg.brain2_ctx_fast_tau) ** 8
    assert cs(lab, b2.CS_NSKIP) == 0 and np.allclose(lab.Hin, hin * keep, rtol=1e-4, atol=1e-9)


def test_eta_floor_lets_three_layers_learn_when_eta_gene_is_zero():
    """학습률 유전자가 0으로 진화한 개체: 아래 끝이 0이면 빠른 겹이 새기만 하고, 아래 끝을 주면 그 값을 유전자로 가진 개체와 똑같이 배운다."""
    def run(eta, floor):
        lab = mk_w3(seed=3, brain2_ctx_eta_floor=floor)
        lab.eta[:] = eta
        h0 = lab.Hin.copy()
        g = np.random.default_rng(5)
        for _ in range(40):
            obs = quiet(lab)
            obs[:, :16] = g.random((1, 16)) * (g.random((1, 16)) < 0.4)
            lab.block("nm_burst")[:, b2.NM_DA] = float(g.uniform(-0.6, 0.9))
            lab.step(obs, body_of())
        return h0, lab.Hin.copy()
    _, h1 = run(0.0, 0.0)                                            # 걸음 0: 샘(과 예산)만 걸린다
    _, hf = run(0.0, 0.05)
    _, hg = run(0.05, 0.0)
    assert np.abs(hf - h1).max() > 1e-5
    assert np.abs(hf - hg).max() < 1e-3 * np.abs(hf - h1).max(), (np.abs(hf - hg).max(), np.abs(hf - h1).max())   # 유전자 칸은 float32라 비트까지는 안 같다


def test_age_gate_makes_the_young_learn_faster():
    def dw(age):
        lab = mk_w3(seed=1)
        lab.age[:] = age
        lab.g[:, b2.block_table(lab.cfg, genes=True)["ctx_plast"][0] + b2.CP_DA] = 0.0   # 헤브 항만(아세틸콜린 × 나이 문이 걸리는 항)
        drive(lab, 3, da=0.0)
        return cs(lab, b2.CS_DW), cs(lab, b2.CS_GATE)
    young, g_y = dw(0)
    old, g_o = dw(100000)
    print(f"\n[나이 문] 이번 스텝 Σ|Δw_fast| 어린 개체 {young:.5f}(문 {g_y:.2f}) · 늙은 개체 {old:.5f}(문 {g_o:.2f}) · 비 {young / old:.2f}")
    assert 2.5 < young / old < 3.1 and g_y > 2.5 * g_o               # 나이 문 = 1 + 2 · exp(−나이 ÷ 300) → 갓 태어난 개체는 약 3배


def test_fast_layer_is_capped_and_budgeted_and_leaks():
    """|w_fast| ≤ 시냅스 위 끝 · 뉴런으로 드는 Σ|w_fast| ≤ 예산 · 배움이 그치면(도파민 0 · 헤브 0) 수백 스텝에 샌다."""
    lab = mk_w3(seed=3, brain2_sleep=False)                          # 잠 스위치를 끈 틀(300스텝 안에 잠들어 굳은 겹으로 옮기지 않게)
    drive(lab, 300, da=0.9)
    cfg, H = lab.cfg, lab.cfg.h_max
    sc = lab.block("ctx_scale")[0].astype(np.float64)
    cap_in = cfg.brain2_ctx_fast_cap * (np.abs(lab.Win[0]) + cfg.brain2_ctx_cap_floor * sc[None, :H])
    assert (np.abs(lab.Hin[0]) <= cap_in + 1e-7).all()
    l1 = np.abs(lab.Hin[0]).sum(0) + np.abs(lab.Hrec[0]).sum(0)
    budget = cfg.brain2_ctx_fast_budget * sc[H:2 * H]
    l2 = np.sqrt((lab.Win[0].astype(np.float64) ** 2).sum(0) + (lab.Wrec[0].astype(np.float64) ** 2).sum(0))
    assert np.allclose(sc[H:2 * H], l2, rtol=1e-4)
    print(f"\n[빠른 겹의 끝] 뉴런 예산 대비 Σ|w_fast| 최대 {float((l1 / budget).max()):.3f} · 평균 {float((l1 / budget).mean()):.3f} · |w_fast| 최대 {np.abs(lab.Hin).max():.4f}")
    free = mk_w3(seed=3, brain2_sleep=False, brain2_ctx_fast_budget=100.0)       # 예산을 푼 대조 팔: 뉴런으로 드는 합이 예산의 여러 배가 된다(시냅스 위 끝만으로는 못 막는다)
    drive(free, 300, da=0.9)
    l1_free = np.abs(free.Hin[0]).sum(0) + np.abs(free.Hrec[0]).sum(0)
    print(f"[빠른 겹의 끝] 예산을 푼 팔의 Σ|w_fast| ÷ 예산 최대 {float((l1_free / budget).max()):.2f} · 평균 {float((l1_free / budget).mean()):.2f}")
    assert (l1 <= 1.001 * budget).all() and (l1 / budget).max() > 0.8                    # 예산에 닿았고 넘지 않는다
    assert l1_free.max() > 3.0 * l1.max()
    before = float(np.abs(lab.Hin).sum())
    lab.g[:, b2.block_table(cfg, genes=True)["ctx_plast"][0] + b2.CP_HEBB] = 0.0
    for _ in range(600):
        lab.block("nm_burst")[:, b2.NM_DA] = 0.0
        lab.step(quiet(lab), body_of())
    after = float(np.abs(lab.Hin).sum())
    assert after < 0.2 * before and not lab.block("ctx_slow").any()                      # 600스텝(시간 상수 300의 두 배)에 e⁻² 언저리


def learned_drive(lab, x: np.ndarray) -> tuple:
    """감각 줄 x에 대한 "배운 몫"의 크기(뉴런마다 |Σⱼ w · xⱼ|의 합): 빠른 겹 · 굳은 겹."""
    sin, _ = slow_of(lab)
    return float(np.abs(x @ lab.Hin[0]).sum()), float(np.abs(x @ sin).sum())


def paired_then(seed: int, sleep: bool, wait: int = 900, burst: bool = True, **kw) -> dict:
    """무늬 P가 보일 때마다 도파민 터짐이 따라오게 120스텝 겪은 뒤, (재우거나 안 재우고) 조용히 wait스텝을 기다려 P에 대한 배운 몫을 잰다."""
    lab = mk_w3(seed=seed, **kw)
    g = np.random.default_rng(seed + 9)
    x = np.zeros(lab.cfg.n_in, dtype=np.float32)
    x[g.permutation(32)[:10]] = 1.0
    for t in range(120):
        obs = quiet(lab)
        if t % 2 == 0:
            obs[0, :] += x
        lab.block("nm_burst")[:, b2.NM_DA] = 0.9 if (burst and t % 2 == 1) else 0.0      # 무늬 다음 스텝에 터짐(적격 흔적이 잇는다)
        lab.step(obs, body_of())
    if not burst:
        lab.block("ctx_s")[:, b2.CS_ACC] = 0.0                       # 터짐이 없던 날(쌓인 재료 0)
    out = dict(fast0=learned_drive(lab, x)[0], acc=cs(lab, b2.CS_ACC))
    out["slept"] = put_to_sleep(lab) if sleep else 0
    out["fast1"], out["slow1"] = learned_drive(lab, x)
    out["ntag"], out["moved"], out["ncons"] = cs(lab, b2.CS_NTAG), cs(lab, b2.CS_MOVED), cs(lab, b2.CS_NCONS)
    lab.g[:, b2.block_table(lab.cfg, genes=True)["ctx_plast"][0] + b2.CP_HEBB] = 0.0     # 기다리는 동안 새 배움 없음(샘만)
    for _ in range(wait):
        lab.block("nm_burst")[:, b2.NM_DA] = 0.0
        lab.block("sleep")[:, b2.SL_S] = 0.0                         # 기다리는 동안 다시 잠들지 않게
        lab.step(quiet(lab), body_of())
    out["fast2"], out["slow2"] = learned_drive(lab, x)
    out["lab"] = lab
    return out


def test_sleep_moves_tagged_fast_weights_to_slow_and_they_stay():
    """느린파 잠이 꼬리표 붙은 빠른 겹을 굳은 겹으로 옮긴다. 옮겨진 것은 빠른 겹이 다 샌 뒤에도 남고, 안 잔 개체의 것은 샌다. 터짐이 없던 날 · 옮기는 몫 0인 팔은 안 옮긴다."""
    rows = []
    for seed in range(3):
        slept = paired_then(seed, sleep=True)
        awake = paired_then(seed, sleep=False)
        noburst = paired_then(seed, sleep=True, burst=False)
        nocons = paired_then(seed, sleep=True, brain2_ctx_consolidate=0.0)
        rows.append((slept, awake, noburst, nocons))
        assert slept["slept"] == 55 and slept["ncons"] >= 40 and slept["moved"] > 0.0, (seed, slept["slept"], slept["ncons"], slept["moved"])
        assert slept["slow1"] > 0.1 * slept["fast0"] and slept["slow2"] > 0.9 * slept["slow1"]            # 굳은 겹에 옮겨졌고 900스텝 뒤에도 남는다
        assert slept["fast2"] < 0.15 * slept["fast0"]                                                      # 빠른 겹은 샜다
        assert awake["slow2"] == 0.0 and awake["fast2"] < 0.15 * awake["fast0"]                            # 안 잔 개체: 굳은 겹 0 · 빠른 겹은 샘 — 배운 몫이 사라진다
        assert noburst["slow1"] == 0.0 and noburst["moved"] == 0.0 and noburst["fast0"] > 0.0              # 터짐이 없던 날은 꼬리표가 있어도 안 옮긴다(헤브 항만으로는 안 굳는다)
        assert nocons["slow1"] == 0.0
        sin, srec = slow_of(slept["lab"])
        lab = slept["lab"]
        sc = lab.block("ctx_scale")[0].astype(np.float64)
        H = lab.cfg.h_max
        cap = lab.cfg.brain2_ctx_slow_cap * (np.abs(lab.Win[0]) + lab.cfg.brain2_ctx_cap_floor * sc[None, :H])
        assert (np.abs(sin) <= cap + 1e-7).all()                                                           # 굳은 겹의 위 끝 ∝ |w_gen| 눈금
        assert ((np.abs(sin).sum(0) + np.abs(srec).sum(0)) <= 1.001 * lab.cfg.brain2_ctx_slow_budget * sc[H:2 * H] + 1e-9).all()
    print("\n[잠 — 빠른 겹 → 굳은 겹] " + " / ".join(
        f"씨앗 {s}: 배운 몫(빠른 겹) {r[0]['fast0']:.3f} → 잔 뒤 굳은 겹 {r[0]['slow1']:.3f}(꼬리표 {r[0]['ntag']:.0f} · 옮긴 크기 {r[0]['moved']:.3f}) → 900스텝 뒤 빠른 {r[0]['fast2']:.3f} · 굳은 {r[0]['slow2']:.3f}"
        f" | 안 잠 {r[1]['fast2']:.3f} · {r[1]['slow2']:.3f} | 터짐 없음 굳은 {r[2]['slow1']:.3f}" for s, r in enumerate(rows)))


def test_untagged_fast_weights_fade_in_sleep_and_rem_does_not_move():
    lab = mk_w3(seed=0, brain2_ctx_tag=1e6)                          # 꼬리표 문턱을 아주 높게: 아무것도 꼬리표가 안 붙는다
    drive(lab, 80, da=0.8)
    before = float(np.abs(lab.Hin).sum())
    put_to_sleep(lab)
    after = float(np.abs(lab.Hin).sum())
    print(f"\n[잠 — 꼬리표 없는 빠른 겹] Σ|w_fast| {before:.3f} → 55스텝 잔 뒤 {after:.3f}")
    assert not lab.block("ctx_slow").any() and after < 0.6 * before  # 꼬리표 없는 것은 잠에 지워진다(시냅스 내림)
    rem = mk_w3(seed=0)
    drive(rem, 80, da=0.8)
    rem.block("sleep")[:, b2.SL_S] = 1.0
    moved_in_rem, n_rem = 0.0, 0
    for _ in range(40):
        hin, slow = rem.Hin.copy(), rem.block("ctx_slow").copy()
        rem.step(quiet(rem), body_of())
        if rem.block("sleep")[0, b2.SL_STAGE] == 2.0:                # REM 스텝(잠 주기 10스텝의 끝 2스텝): 빠른 겹 · 굳은 겹 모두 그대로
            n_rem += 1
            moved_in_rem += float(np.abs(rem.Hin - hin).sum() + np.abs(rem.block("ctx_slow") - slow).sum())
    assert n_rem >= 4 and moved_in_rem == 0.0 and rem.block("ctx_slow").any()


def test_learning_and_consolidation_cost_goes_to_brain_cost():
    """배움 크기 Σ|Δw_fast|와 잠에서 옮긴 크기가 뇌 칸 비용(c_plast)으로 나간다 — 에너지가 생기는 길은 없다(비용은 늘 0 이상)."""
    def total(cost, w3):
        lab = Lab(n=1, seed=1, fresh=False, cortex=True, brain2_cost_plast=cost, brain2_ctx_w3=w3, brain2_ctx_inh=True, brain2_ctx_g_inh=0.0)
        lab.eta[:] = 0.05
        dws, costs = 0.0, []
        g = np.random.default_rng(4)
        for t in range(60):
            obs = quiet(lab)
            obs[:, :16] = g.random((1, 16))
            lab.block("nm_burst")[:, b2.NM_DA] = 0.7
            c0 = lab.cost_total
            lab.step(obs, body_of())
            costs.append(lab.cost_total - c0)
            dws += cs(lab, b2.CS_DW)
        return lab.cost_total, dws, min(costs)
    c_on, dw_on, lo = total(0.01, True)
    c_free, _, _ = total(0.0, True)
    c_off, dw_off, _ = total(0.01, False)
    print(f"\n[비용] 60스텝 Σ|Δw_fast| {dw_on:.3f} · 뇌 값 c_plast 0.01: {c_on:.5f} · 0: {c_free:.5f} · 세 겹 끈 팔 {c_off:.5f}")
    assert dw_on > 0.0 and dw_off == 0.0 and c_free == 0.0 and lo >= 0.0
    assert c_on - c_off >= 0.01 * dw_on * 0.8                         # 세 겹의 배움 크기만큼 더 낸다(두 팔의 비평가 · 문 배움 값이 조금 달라 느슨하게)


def test_world_switch_on_keeps_effective_weights_and_off_restores():
    """세 겹을 켜는 순간(넘어오기): w_fast = alpha ⊙ Hin으로 옮겨 쓰는 가중치가 같다. 끄면 옛 꼴로 돌아가고 굳은 겹은 버린다."""
    w = World(small("stage4", "conflict", "brain2_place"))
    w.run(120)
    a = w.s.alive.copy()
    al = w.s.alpha[a][:, None, :].astype(np.float64)
    hin0, hrec0 = w.s.Hin[a].astype(np.float64), w.s.Hrec[a].astype(np.float64)
    assert np.abs(hin0).max() > 0.01
    eff_in, eff_rec = w.s.Win[a] + al * hin0, w.s.Wrec[a] + al * hrec0
    on = small("stage4", "conflict", "brain2_place", brain2_ctx_w3=True)
    w.set_config(on)
    assert w.s.b2_l[b2.L_SW_CTX_W3] == 1
    assert np.allclose(w.s.Win[a] + w.s.Hin[a], eff_in, atol=1e-6) and np.allclose(w.s.Wrec[a] + w.s.Hrec[a], eff_rec, atol=1e-6)
    tab = b2.block_table(w.cfg)
    w.s.b2[a, tab["ctx_slow"][0] + 5] = 0.25                          # 굳은 겹에 값이 있다고 치고
    w.set_config(small("stage4", "conflict", "brain2_place"))
    ok = np.abs(al) > 1e-6
    back = w.s.Hin[a].astype(np.float64)
    assert np.allclose(np.where(ok, back, 0.0), np.where(ok, np.clip(hin0, -1, 1), 0.0), atol=1e-4)
    assert not w.s.b2[:, tab["ctx_s"][0]:tab["ctx_use"][0]].any()     # 끄면 굳은 겹 · 눈금 · 작은 상태를 비운다


# =====================================================================================================================
# 시험 18 — 타고난 것이 안 흐려진다: 유전 가중치가 내는 가려 먹기(독 피하기) · 대조 세 팔(세 겹 / 바로 쓰는 헤브 / 배움 0)
# =====================================================================================================================
class Feeder:
    """닫힌 고리 작은 방: 쉬는 틈 1 ~ 3스텝마다 먹이 또는 독이 앞에 보인다(두 무늬는 시야 16칸 가운데 5칸만 다르고 잡음이 낀다). 겉질의 추력 제안이 양수면 다가가 먹는다 →
    다음 스텝에 먹이는 먹음(BI_ATE 0.3), 독은 아픔(BI_PAIN 0.4). 자는 동안에는 아무것도 안 보인다. 어느 무늬가 먹이인지는 뇌에 안 준다."""

    def __init__(self, lab: Lab, seed: int, noise: float = 0.35):
        self.lab, self.rng, self.noise = lab, np.random.default_rng(1000 + seed), noise
        g = np.random.default_rng(77 + seed)
        self.cols = np.arange(0, 2 * lab.cfg.vision_sectors)
        base = (g.random(len(self.cols)) < 0.5).astype(np.float32)
        flip = g.permutation(len(self.cols))[:5]
        self.pF, self.pQ = base.copy(), base.copy()
        self.pQ[flip] = 1.0 - self.pQ[flip]
        self.wait = np.zeros(lab.n, dtype=np.int64)
        self.pending = np.zeros(lab.n, dtype=np.int64)               # 0 없음 · 1 먹이를 먹음 · 2 독을 먹음
        self.log = []                                                # (스텝, 개체, 종류 0 먹이/1 독, 먹었나)

    def step(self) -> np.ndarray:
        lab = self.lab
        n = lab.n
        obs = quiet(lab)
        body = body_of(n, energy=0.7)
        asleep = lab.block("sleep")[:, b2.SL_ASLEEP] > 0.5
        kind = np.full(n, -1)
        for i in range(n):
            if self.pending[i] == 1:
                body[i, b2.BI_ATE] = 0.3
            elif self.pending[i] == 2:
                body[i, b2.BI_PAIN] = 0.4
            self.pending[i] = 0
            if asleep[i]:
                continue
            if self.wait[i] > 0:
                self.wait[i] -= 1
                continue
            kind[i] = int(self.rng.random() < 0.5)
            p = self.pQ if kind[i] == 1 else self.pF
            obs[i, self.cols] = np.clip(p + self.noise * self.rng.normal(size=len(p)), 0.0, 1.5)
            self.wait[i] = int(self.rng.integers(1, 4))
        lab.step(obs, body)
        for i in range(n):
            if kind[i] >= 0:
                ate = bool(lab.u[i, ACT_THRUST] > 0.0)
                if ate:
                    self.pending[i] = 1 + kind[i]
                self.log.append((lab.step_no, i, kind[i], ate))
        return kind


def fit_innate(lab: Lab, room: Feeder, steps: int = 1500) -> None:
    """타고난 가려 먹기를 유전 가중치에 심는다(진화가 찾았다고 치는 값): 배움을 끈 채 방을 돌려 은닉 활동을 모으고, 추력 출력 가중치를 먹이 +, 독 −가 되게 맞춘다(능선 회귀)."""
    eta0 = lab.eta.copy()
    lab.eta[:] = 0.0
    lab.Wout[:, ACT_THRUST, :] = 0.0
    X, Y = [[] for _ in range(lab.n)], [[] for _ in range(lab.n)]
    for _ in range(steps):
        kind = room.step()
        for i in range(lab.n):
            if kind[i] >= 0:
                X[i].append(lab.h[i].astype(np.float64).copy())
                Y[i].append(1.0 if kind[i] == 0 else -1.0)
    for i in range(lab.n):
        A = np.concatenate([np.array(X[i]), np.ones((len(X[i]), 1))], axis=1)
        w = np.linalg.solve(A.T @ A + 1e-3 * np.eye(A.shape[1]), A.T @ np.array(Y[i]))
        lab.Wout[i, ACT_THRUST, :] = w[:-1]
        lab.bout[i, ACT_THRUST] = w[-1]
    lab.eta[:] = eta0
    room.log.clear()
    room.pending[:] = 0


def poison_ratio(log, lo: int, hi: int, n: int) -> float:
    """독 비율 = 먹은 것 가운데 독의 몫(개체마다 낸 값의 평균 — 하나도 안 먹은 개체는 뺀다)."""
    a = np.array([r for r in log if lo <= r[0] < hi])
    out = []
    for i in range(n):
        eaten = a[(a[:, 1] == i) & (a[:, 3] == 1)]
        if len(eaten):
            out.append(float((eaten[:, 2] == 1).mean()))
    return float(np.mean(out)) if out else float("nan")


def run_feeder(arm: str, seed: int, life: int = 6000, n: int = 6, **kw) -> dict:
    lab = Lab(n=n, seed=seed, fresh=False, cortex=True, **({**W3, **kw} if arm == "w3" else kw))
    room = Feeder(lab, seed)
    fit_innate(lab, room)
    if arm == "none":
        lab.eta[:] = 0.0
    t0 = lab.step_no
    for _ in range(life):
        room.step()
    sin = lab.block("ctx_slow")
    return dict(first=poison_ratio(room.log, t0, t0 + 600, n), last=poison_ratio(room.log, t0 + life - 1000, t0 + life, n),
                fast=float(np.abs(lab.Hin).mean()), slow=float(np.abs(sin).mean()), ncons=float(lab.block("ctx_s")[:, b2.CS_NCONS].mean()),
                moved=float(lab.block("ctx_s")[:, b2.CS_MOVED].mean()), wgen=float(np.abs(lab.Win).mean()))


def test_t18_innate_food_choice_is_not_blurred_by_three_layer_learning():
    """세 팔이 같은 유전 가중치 · 같은 방에서 6,000스텝(잠 약 20번)을 산다. 배움 0 팔의 독 비율이 타고난 값이다.
    바로 쓰는 헤브(옛 평생 배움 — 보상 조절 헤브가 겉질 전체에 번진다)는 독 비율이 크게 오르고, 세 겹은 배움 0 팔 가까이에 머문다."""
    res = {arm: [run_feeder(arm, s) for s in (0, 1)] for arm in ("none", "direct", "w3")}
    m = {arm: (float(np.mean([r["first"] for r in rs])), float(np.mean([r["last"] for r in rs]))) for arm, rs in res.items()}
    w = res["w3"][0]
    print(f"\n[시험 18 독 비율(처음 600스텝 → 끝 1,000스텝 · 씨앗 2 × 개체 6)] 배움 0: {m['none'][0]:.3f} → {m['none'][1]:.3f} · 바로 쓰는 헤브: {m['direct'][0]:.3f} → {m['direct'][1]:.3f} · "
          f"세 겹: {m['w3'][0]:.3f} → {m['w3'][1]:.3f}  (세 겹의 평균 |w_fast| {w['fast']:.5f} · |w_slow| {w['slow']:.5f} · |w_gen| {w['wgen']:.3f} · 옮긴 잠 스텝 {w['ncons']:.0f} · 옮긴 크기 {w['moved']:.2f})")
    assert m["none"][1] < 0.2                                         # 타고난 가려 먹기가 있다(우연 0.5)
    assert m["direct"][1] > m["none"][1] + 0.15                       # 바로 쓰는 헤브: 흐려진다
    assert m["w3"][1] < m["none"][1] + 0.10 and m["w3"][1] < m["direct"][1] - 0.10      # 세 겹: 배움 0 팔 가까이 · 바로 쓰는 헤브보다 뚜렷이 낮다
    assert m["w3"][1] < m["w3"][0] + 0.05                             # 오래 살아도 나빠지지 않는다
    assert w["ncons"] > 100 and w["fast"] > 0.0                       # 세 겹 팔은 실제로 배우고 잠에서 옮기는 스텝을 돌았다


def test_t18_budget_is_what_protects():
    """대조: 뉴런 예산을 풀면(시냅스마다의 위 끝만 남기면) 세 겹도 흐려진다 — 같은 쪽으로 쌓인 작은 변화의 합이 타고난 몫을 덮는다."""
    free = [run_feeder("w3", s, brain2_ctx_fast_budget=100.0, brain2_ctx_slow_budget=100.0) for s in (0, 1)]
    kept = [run_feeder("w3", s) for s in (0, 1)]
    f, kk = float(np.mean([r["last"] for r in free])), float(np.mean([r["last"] for r in kept]))
    print(f"\n[시험 18 대조] 끝 독 비율 — 예산 풂 {f:.3f} · 기본 {kk:.3f}")
    assert f > kk + 0.15


# =====================================================================================================================
# 가지치기(발달)
# =====================================================================================================================
PRUNE = dict(W3, brain2_ctx_prune=True, brain2_ctx_prune_end=200.0, brain2_ctx_prune_rounds=4, brain2_ctx_prune_frac=0.3)


def test_prune_share_decreases_and_sums_to_one():
    sh = [bc.prune_share(i, 4, 0.3) for i in range(4)]
    assert abs(sum(sh) - 1.0) < 1e-12 and all(sh[i + 1] < sh[i] for i in range(3)) and abs(sh[1] / sh[0] - 0.3) < 1e-12
    assert bc.prune_share(0, 1, 0.3) == 1.0 and abs(bc.prune_share(2, 4, 1.0) - 0.25) < 1e-12


def test_pruning_cuts_least_used_synapses_in_decreasing_rounds():
    lab = Lab(n=1, seed=2, cortex=True, **PRUNE)                     # 새 개체(자르는 몫 0.3)
    H, n_in = lab.cfg.h_max, lab.cfg.n_in
    total = H * (n_in + H)
    g = np.random.default_rng(1)
    cut_at = []
    for t in range(260):
        obs = quiet(lab)
        obs[:, :24] = g.random((1, 24)) * (g.random((1, 24)) < 0.5)   # 시야 24칸만 쓰인다(나머지 입력 칸은 거의 늘 0)
        before = cs(lab, b2.CS_NPRUNED)
        lab.step(obs, body_of())
        if cs(lab, b2.CS_NPRUNED) > before:
            cut_at.append((t, int(cs(lab, b2.CS_NPRUNED) - before)))
    use = lab.block("ctx_use")[0]
    npr = int((use < 0).sum())
    sizes = [c for _, c in cut_at]
    print(f"\n[가지치기] 자른 스텝 · 수 {cut_at} · 모두 {npr} / {total}({npr / total:.3f})")
    assert len(cut_at) == 4 and [t for t, _ in cut_at] == [50, 100, 150, 200]                             # 나이 50 · 100 · 150 · 200에 네 번으로 나눠(스텝 t의 나이는 t)
    assert all(sizes[i + 1] < sizes[i] for i in range(3)) and abs(sizes[1] / sizes[0] - 0.3) < 0.01        # 줄어드는 빠르기
    assert abs(npr - 0.3 * total) <= 4 and cs(lab, b2.CS_NPRUNED) == npr and lab.syn_off[0] == npr         # 유지비에서 빼는 수 = 잘린 수
    use_in = use[:n_in * H].reshape(n_in, H)
    sin, srec = slow_of(lab)
    assert not lab.Hin[0][use_in < 0].any() and not sin[use_in < 0].any()                                 # 잘린 시냅스는 빠른 겹 · 굳은 겹이 0
    kept_mean = float(use_in[use_in >= 0].mean())
    silent = np.ones(n_in, dtype=bool)
    silent[:24] = False
    silent[2 * lab.cfg.vision_sectors + 7] = False
    cut_frac_silent, cut_frac_used = float((use_in[silent] < 0).mean()), float((use_in[:24] < 0).mean())
    print(f"[가지치기] 잘린 몫 — 안 쓰인 입력 칸 {cut_frac_silent:.3f} · 쓰인 시야 칸 {cut_frac_used:.3f} · 남은 시냅스의 쓰임 평균 {kept_mean:.5f}")
    assert cut_frac_silent > 0.25 and cut_frac_used < 0.02                                                 # 쓰임이 낮은 것부터 잘린다
    # 잘린 시냅스는 셈에서 빠진다: 잘린 자리의 w_gen을 아무리 키워도 은닉이 안 바뀐다
    j, kk = np.argwhere(use_in < 0)[0]
    obs = quiet(lab)
    obs[:, :n_in] = 0.3
    twin_h = []
    for bump in (None, (j, kk), (0, 0)):
        cp = Lab(n=1, seed=2, cortex=True, **PRUNE)
        cp.b[:], cp.g[:], cp.Hin[:], cp.Hrec[:], cp.h[:] = lab.b, lab.g, lab.Hin, lab.Hrec, lab.h
        cp.eta[:] = 0.0
        cp.age[:] = lab.age
        if bump is not None:
            cp.Win[0, bump[0], bump[1]] += 5.0
        cp.step(obs, body_of())
        twin_h.append(cp.h[0].copy())
    assert use_in[0, 0] >= 0 and np.array_equal(twin_h[0], twin_h[1]) and not np.array_equal(twin_h[0], twin_h[2])   # 안 잘린 시냅스는 닿는다(대조)


def test_pruning_off_arms_and_migrated_adults_are_not_cut():
    lab = Lab(n=1, seed=2, cortex=True, **W3)                        # 가지치기 스위치 끔: 쓰임 블록이 한 칸도 안 움직인다
    drive(lab, 260)
    assert not lab.block("ctx_use").any() and lab.syn_off[0] == 0.0 and cs(lab, b2.CS_NPRUNED) == 0.0
    old = Lab(n=1, seed=2, cortex=True, fresh=False, **PRUNE)        # 넘어온 개체: 자르는 몫 유전자 0
    drive(old, 260)
    assert (old.block("ctx_use") >= 0).all() and cs(old, b2.CS_NPRUNED) == 0.0
    adult = Lab(n=1, seed=2, cortex=True, **PRUNE)                   # 몫은 있으나 이미 시기가 지난 어른으로 처음 보인 개체: 지난 때는 건너뛴 것으로 친다
    adult.age[:] = 5000
    drive(adult, 60)
    assert cs(adult, b2.CS_ROUND) == 4 and cs(adult, b2.CS_NPRUNED) == 0.0 and not adult.block("ctx_use").any()


def test_pruned_synapses_pay_no_upkeep_in_world():
    """잘린 시냅스 수(syn_off)만큼 kernels.move의 시냅스 유지비가 준다 — 에너지는 덜 빠질 뿐 생기지 않는다(장부가 닫힌다)."""
    cfg = small("stage4", "conflict", "brain2_place")
    a, c = World(cfg), World(cfg)
    a.run(3)
    c.run(3)
    alive = c.s.alive.copy()
    c.s.syn_off[alive] = 1000.0                                       # 겉질 보강 커널이 안 도는 세계라 손으로 적은 값이 남는다
    ea, ec = a.s.energy.copy(), c.s.energy.copy()
    la, lc = float(a.s.ledger[k.L_BRAIN]), float(c.s.ledger[k.L_BRAIN])
    k.move(a.s, a.fp, a.ip, 1.0)
    k.move(c.s, c.fp, c.ip, 1.0)
    n_io = cfg.n_in + cfg.n_out
    per = cfg.synapse_cost * 1000.0 / (cfg.h_max * cfg.h_max + cfg.h_max * n_io)
    saved = (ea - a.s.energy)[alive] - (ec - c.s.energy)[alive]
    assert np.allclose(saved, per, rtol=1e-9) and per > 0.0
    assert abs((float(a.s.ledger[k.L_BRAIN]) - la) - (float(c.s.ledger[k.L_BRAIN]) - lc) - per * alive.sum()) < 1e-9
    w = World(small("stage4", "conflict", "brain2_place", brain2_ctx_w3=True, brain2_ctx_prune=True, brain2_ctx_prune_end=60.0, brain2_ctx_mig=1.0))
    w.run(150)
    w.check_sane()
    tab = b2.block_table(w.cfg)
    seen = w.s.alive & (w.s.b2[:, tab["ctx_s"][0] + b2.CS_AGE] >= 1)    # 겉질 커널이 한 번이라도 본 개체(막 태어난 칸의 syn_off는 다음 스텝의 겉질이 move 앞에 고쳐 적는다)
    npr = w.s.b2[seen, tab["ctx_s"][0] + b2.CS_NPRUNED]
    assert rel_residual(w) < 1e-9 and (npr > 0).any() and np.array_equal(w.s.syn_off[seen], npr.astype(np.float64))
    w.set_config(small("stage4", "conflict", "brain2_place", brain2_ctx_w3=True))                         # 가지치기를 끄면 가리개를 풀고 유지비를 다시 다 낸다
    assert not w.s.syn_off.any() and not w.s.b2[:, tab["ctx_use"][0]:].any()


# =====================================================================================================================
# 끄면 앞 조각 코드와 비트까지 같다 · 세계 짧은 판 · 끊고 이음 · 옛 체크포인트
# =====================================================================================================================
PINNED_PLACE_300 = "ec284c97e13cf348f7a8aa14f625230c5923e89c1a53d1a03542e9f5f247330a"           # 조각 14 앞(커밋 e49a989의 코드)으로 같은 세계(small stage4 conflict brain2_place)를 300스텝 돌린 해시
PINNED_PLACE_SLEEPY_300 = "01c7ad00e2dd47f40d70ee424bb56eac50cfc2692ea4479adef3a0640884851f"    # 같은 코드 · 잠 문턱을 낮추고 배움 비용을 켠 세계
WORLD_SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def _hash300(**kw) -> str:
    w = World(small("stage4", "conflict", "brain2_place", **kw))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab["sr_out"][0] + tab["sr_out"][1]
    ng = gtab["sr_gain"][0] + gtab["sr_gain"][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert not w.s.b2[:, nb:].any() and not w.s.syn_off.any()        # 뒤에 덧붙은 겉질 보강 블록은 한 칸도 안 움직였다
    return h.hexdigest()


def test_ctx_off_is_bit_identical_to_place_code():
    assert _hash300() == PINNED_PLACE_300
    assert _hash300(brain2_cost_plast=0.001, **WORLD_SLEEPY) == PINNED_PLACE_SLEEPY_300


def test_world_short_run_ledger_and_ctx_runs():
    w = World(small("stage4", "conflict", "brain2_ctx", brain2_cost_plast=0.001, brain2_ctx_mig=1.0, **WORLD_SLEEPY))
    w.run(500)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all() and np.isfinite(w.s.Hin[w.s.alive]).all()
    tab = b2.block_table(w.cfg)
    a = w.s.alive
    c0 = tab["ctx_s"][0]
    assert (w.s.b2[a][:, c0 + b2.CS_AGE] >= 1).mean() >= 0.8          # 산 개체 대부분이 겉질 보강 커널을 돌았다
    assert (w.s.b2[a][:, c0 + b2.CS_NLEARN] > 0).mean() >= 0.8 and (w.s.b2[a][:, c0 + b2.CS_DIV] > 1.0).mean() >= 0.5
    assert w.s.b2_tot[b2.BT2_PLAST] > 0.0
    z = World(small("stage4", "conflict", "brain2_place"))            # 켜지 않으면 블록은 한 칸도 안 움직인다
    z.run(150)
    assert not z.s.b2[:, c0:].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    w = World(small("stage4", "conflict", "brain2_ctx", brain2_ctx_prune=True, brain2_ctx_prune_end=100.0, brain2_ctx_mig=1.0, **WORLD_SLEEPY))
    w.run(150)
    path = ckpt.save(w, tmp_path / "ck")
    w.run(120)
    want = w.state_hash()
    w2, _ = ckpt.load(path)
    w2.run(120)
    assert w2.state_hash() == want


def _make_old(path: Path, w: World, version: int, cut_state: str, cut_gene: str) -> tuple:
    """저장된 체크포인트를 옛 배치처럼 고친다(cut_* 블록 앞까지만 남기고 b2_version = version). (옛 상태 칸 수, 옛 유전자 칸 수)."""
    nb = b2.block_table(w.cfg)[cut_state][0]
    ng = b2.block_table(w.cfg, genes=True)[cut_gene][0]
    with np.load(path) as z:
        arrays = {kk: z[kk] for kk in z.files}
    arrays["b2"] = arrays["b2"][:, :nb]
    arrays["b2g"] = arrays["b2g"][:, :ng]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = version
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))
    return nb, ng


def test_version10_checkpoint_loads_filled_and_continues(tmp_path):
    place = small("stage4", "conflict", "brain2_place", **WORLD_SLEEPY)               # 버전 10 시절의 켠 세계: 겉질 보강 꺼짐
    w = World(place)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb10, ng10 = _make_old(path, w, 10, "ctx_s", "ctx_gain")
    w10, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb10, ng10)
    a = w10.s.alive
    assert np.array_equal(w10.s.b2[:, :nb10], w.s.b2[:, :nb10]) and np.array_equal(w10.s.b2g[:, :ng10], w.s.b2g[:, :ng10])
    assert not w10.s.b2[:, nb10:].any()                                # 새 상태 블록은 0
    d = b2.gene_defaults(w10.cfg, False)
    assert (w10.s.b2g[a, ng10:] == d[ng10:]).all()                     # 새 유전자 블록은 넘어온 개체의 기본값(이득 0 · M 0)
    w11, meta11 = ckpt.load(ref)
    assert meta11["b2_filled_from"] is None
    w10.run(120)
    w11.run(120)                                                       # 꺼져 있으면 이어 돈 행동이 버전 11 줄에서 이어 돈 것과 같다
    for name in w10.state_arrays():
        if name == "b2":
            assert np.array_equal(w10.s.b2[:, :nb10], w11.s.b2[:, :nb10])
        elif name == "b2g":
            assert np.array_equal(w10.s.b2g[:, :ng10], w11.s.b2g[:, :ng10])
        else:
            assert np.array_equal(getattr(w10.s, name), getattr(w11.s, name)), name
    assert rel_residual(w10) < 1e-9
    on_cfg = small("stage4", "conflict", "brain2_ctx", brain2_ctx_mig=1.0, **WORLD_SLEEPY)
    on, _ = ckpt.load(path, cfg=on_cfg)                                # 같은 체크포인트에서 겉질 보강을 켠다 — 새 유전자는 분기한 설정의 처음 값 · M은 개체마다 뽑힌다
    assert on.s.b2_l[b2.L_SW_CTX_W3] == 1 and on.s.b2_l[b2.L_SW_CTX_WMG] == 1
    gt = b2.block_table(on.cfg, genes=True)
    al = on.s.alive
    assert np.allclose(on.s.b2g[al, gt["ctx_gain"][0]:gt["ctx_gain"][0] + 4], [1.0, 0.5, 0.3, 0.3])
    mm = on.s.b2g[al, gt["ctx_wm_m"][0]:gt["ctx_wm_m"][0] + gt["ctx_wm_m"][1]]
    assert abs(float(mm.std()) - 0.3) < 0.05
    src = World(place)                                                 # 켜는 순간의 쓰는 가중치 = 체크포인트의 Win + alpha × Hin
    with np.load(path) as z:
        src.load_arrays({kk: z[kk] for kk in z.files})
    eff = src.s.Win[al] + src.s.alpha[al][:, None, :] * src.s.Hin[al]
    assert np.allclose(on.s.Win[al] + on.s.Hin[al], eff, atol=1e-6)
    on.run(150)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_older_checkpoints_still_load(tmp_path):
    w = World(small("stage4", "conflict", "brain2"))                   # 버전 3 시절의 켠 세계
    w.run(100)
    path = ckpt.save(w, tmp_path / "ck")
    _make_old(path, w, 3, "am_w", "am_us")
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_ctx"))      # 버전 3 줄에서 겉질 보강까지 켠다
    on.run(100)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(small("stage4", "conflict", "brain2_ctx"))
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)


def test_homeostasis_scales_saturated_neurons_and_off_is_identity():
    """항상성(brain2_ctx_homeo · _out): 타고난 가중치가 커져 은닉 · 운동 제안이 ±1로 꽉 찬 뇌에서, 드는 가중치 크기가 예산을 넘는 뉴런의 tanh 앞 값을 (예산 ÷ 크기)로 줄인다.
    예산이 크기보다 크면(안 넘으면) 끈 것과 비트까지 같다."""
    def run(**kw):
        lab = Lab(n=1, seed=2, cortex=True, brain2_ctx_inh=True, brain2_ctx_g_inh=0.0, **kw)
        lab.eta[:] = 0.0
        lab.Win *= 40.0
        lab.Wrec *= 40.0
        lab.Wout *= 40.0
        g = np.random.default_rng(1)
        hs, acts = [], []
        for _ in range(40):
            obs = quiet(lab)
            obs[:, :32] = g.random((1, 32))
            lab.step(obs, body_of())
            hs.append(lab.h.copy())
            acts.append(lab.u.copy())
        return np.abs(np.array(hs[10:])), np.abs(np.array(acts[10:]))
    h0, a0 = run()
    h1, a1 = run(brain2_ctx_homeo=2.0, brain2_ctx_homeo_out=1.0)
    hb, ab = run(brain2_ctx_homeo=1e9, brain2_ctx_homeo_out=1e9)
    sat = lambda x: float((x > 0.99).mean())                         # noqa: E731
    print(f"\n[항상성] 꽉 찬 몫(|값| > 0.99) 은닉 끔 {sat(h0):.2f} 켬 {sat(h1):.2f} · 운동 제안 끔 {sat(a0):.2f} 켬 {sat(a1):.2f}")
    assert sat(h0) > 0.3 and sat(h1) < 0.5 * sat(h0)
    assert sat(a0) > 0.3 and sat(a1) < 0.5 * sat(a0)
    assert (hb == h0).all() and (ab == a0).all()
