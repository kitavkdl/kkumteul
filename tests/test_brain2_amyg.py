"""뇌 2.0 "나" 단계 조각 8 시험 — 펼침 층(서명 구역) + 맥락 층 + 편도체. 설계 8.0 · 8.1 · 11절 시험 2 · 3 · 15 · 17.

뇌만 떼어 `Lab`으로 돌린다(세계 없이 각본으로 몸 쪽 감각을 넣는다). 판정선은 설계 16절 "고친 꼴" 칸의 수치를 느슨하게 잡았다. 씨앗 다섯으로 잰다.

    NUMBA_NUM_THREADS=3 python3 -m pytest -q tests/test_brain2_amyg.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEEDS = range(5)
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
SEC = 3                      # 각본에서 단서를 보이는 방위 칸
CLOSE = 0.8                  # 그 개체의 가까움


def mk(seed: int, n: int = 1, **kw) -> Lab:
    return Lab(n=n, seed=seed, **{**AMYG, **kw})


def sig(rng) -> np.ndarray:
    """서명(8차원): 처음 무리와 같은 크기(body_sig_init 0.5 × 표준 정규)."""
    return rng.normal(0.0, 0.5, 8)


def ctx_cols(lab: Lab) -> np.ndarray:
    return np.concatenate([np.arange(s, s + n) for s, n, _ in lab.groups[2:]])


def set_ctx(lab: Lab, vec: np.ndarray) -> None:
    """깔린 감각(시야가 아닌 감각 묶음)의 날값을 정한다 — 맥락 층이 읽는다."""
    lab._obs_in[:, ctx_cols(lab)] = vec


def ctx_vec(seed: int, scale: float = 0.8) -> np.ndarray:
    return scale * np.random.default_rng(seed).random(sum(int(n) for _, n, _ in Lab(n=1, **AMYG).groups[2:]))


def fear(lab: Lab, i: int = 0) -> float:
    return float(lab.block("am_out")[i, b2.AO_FEAR])


def show(lab: Lab, s, sector: int = SEC, c: float = CLOSE, face: float = 0.0) -> None:
    lab.clear_sens()
    lab.see(0, sector, c, s, face)


def idle(lab: Lab, steps: int = 1) -> None:
    for _ in range(steps):
        lab.clear_sens()
        lab.step()


def trial(lab: Lab, s, us: float = 0.0, iti: int = 6, sector: int = SEC) -> float:
    """단서(1스텝) → 단서 + US(1스텝) → 빈 틈. 돌려주는 값 = 단서가 켜진 첫 스텝의 두려움."""
    show(lab, s, sector)
    lab.step()
    f = fear(lab)
    show(lab, s, sector)
    if us > 0.0:
        lab.hit(0, sector, us)
    lab.step()
    idle(lab, iti)
    return f


def probe(lab: Lab, s, sector: int = SEC, steps: int = 2) -> float:
    """상태를 건드리지 않고 s를 보였을 때의 두려움(상태를 적어 두고 되돌린다)."""
    saved, n0 = lab.b.copy(), lab.step_no
    for _ in range(steps):
        show(lab, s, sector)
        lab.step()
    f = fear(lab)
    lab.b[...] = saved
    lab.step_no = n0
    return f


def wz(lab: Lab, u: int = b2.US_PAIN) -> float:
    return float(lab.block("am_w")[0].reshape(5, b2.N_Z)[u] @ lab.block("am_zbar")[0])


# =====================================================================================================================
# 틀: 배치 · 연결 표 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.SWITCHES[-15:-6] == ("amyg", "hipp", "sc", "replay", "replay_rem", "cb", "soc", "place", "sr")
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    i = names.index("am_w")
    assert names[i:i + 13] == ["am_w", "am_e", "am_assoc", "am_zbar", "am_zs", "am_zlast", "am_zctx", "am_refr", "am_fpain", "am_cslow",
                               "am_clife", "am_cage", "am_out"] and names[i - 1] == "ch_u"            # 새 상태 블록은 끝에만(조각 10의 해마 블록이 그 뒤에 덧붙었다)
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    j = gnames.index("am_us")
    assert gnames[j:j + 5] == ["am_us", "am_scale", "am_alpha", "am_par", "am_out"] and gnames[j - 1] == "gate"
    assert rngmod.S_B2_EXPAND == 48 and rngmod.S_BODY_BLUR == 46                                   # 난수 용도는 끝에 덧붙였다


def test_amyg_needs_body_senses():
    with pytest.raises(ValueError, match="brain2_amyg"):
        small("stage4", "conflict", "brain2", brain2_amyg=True)
    c = small("stage4", "conflict", "brain2_amyg")
    assert c.brain2_amyg and c.body_sig and c.body_dir and c.body_face and c.body_amount and c.brain2_enabled


def test_expand_table_is_fixed_sparse_and_not_saved():
    cfg = Lab(n=1, **AMYG).cfg
    t = b2.expand_table(cfg)
    assert np.array_equal(t, b2.expand_table(cfg)) and not np.array_equal(t, b2.expand_table(Config.from_dict({**cfg.to_dict(), "seed": 7})))
    sig_tab = t[:b2.N_ZS * b2.N_SIG].reshape(b2.N_ZS, b2.N_SIG)
    assert ((sig_tab != 0).sum(1) == cfg.brain2_amyg_fan).all() and (sig_tab > 0).any() and (sig_tab < 0).any()     # 칸마다 입력 6개 · 부호 섞임
    nci = int(b2.sense_groups(cfg)[2:, 1].sum())
    ctx = t[b2.N_ZS * b2.N_SIG:b2.N_ZS * b2.N_SIG + b2.N_CTX * (nci + 1)].reshape(b2.N_CTX, nci + 1)
    assert ((ctx[:, :nci] != 0).sum(1) == cfg.brain2_amyg_ctx_fan).all()
    assert "b2_ex" not in k.SAVED_FIELDS and "b2_ex" in k.OTHER_SCRATCH
    w = World(small("stage4", "conflict", "brain2_amyg"))
    assert np.array_equal(w.s.b2_ex, b2.expand_table(w.cfg))


def test_off_means_untouched_and_fear_zero():
    """스위치가 꺼지면 맞고 보이는 각본을 줘도 편도체 블록 · 두려움이 한 칸도 안 움직인다(앞 단계의 뇌 그대로)."""
    lab = mk(0, brain2_amyg=False)
    s = sig(np.random.default_rng(0))
    for _ in range(3):
        trial(lab, s, us=1.0)
    start, n = b2.block_table(lab.cfg)["am_w"]
    end = b2.block_table(lab.cfg)["am_out"]
    assert not lab.b[:, start:end[0] + end[1]].any()
    assert lab.block("persist")[0, b2.PS_FEAR] == 0.0
    assert lab.block("nm_burst")[0, b2.NM_NA] < 0.05
    assert lab.obs[0, lab.cfg.brain_in0 + b2.BIN2_FEAR] == 0.0


def test_lesion_amyg_zeroes_fear():
    lab = mk(0)
    s = sig(np.random.default_rng(0))
    for _ in range(3):
        trial(lab, s, us=1.0)
    show(lab, s)
    lab.step()
    assert fear(lab) > 0.5
    lab.lesion("amyg")
    show(lab, s)
    lab.step()
    assert lab.block("persist")[0, b2.PS_FEAR] == 0.0 and lab.block("am_out")[0, b2.AO_DW] == 0.0


def test_sens_carries_no_world_ids():
    """뇌가 받는 몸 쪽 감각 묶음에는 see_slot(누가 보이나) · 세계 좌표 · 개체 번호가 없다: 길이 14S + 4 = 가까움 · 서명 · 표정 · 맞음 · 닿음 · 새 통증."""
    w = World(small("stage4", "conflict", "brain2_amyg"))
    w.run(3)
    s = w.s
    S = w.cfg.vision_sectors
    a = b2.body_sens(s)
    assert a.shape == (w.cfg.max_agents, b2.SENS_PER * S + 4)
    slot0 = s.see_slot.copy()
    s.see_slot[...] = np.random.default_rng(0).integers(0, 600, s.see_slot.shape).astype(np.int32)
    assert np.array_equal(a, b2.body_sens(s))
    s.see_slot[...] = slot0
    assert np.array_equal(a[:, :S], s.see_c) and np.array_equal(a[:, 14 * S + 2:], s.pain_new)


# =====================================================================================================================
# 시험 2: 두려움 조건화 · 소거 · 되살아남
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test2_acquire_extinguish_renew_reacquire(seed):
    lab = mk(seed)
    rng = np.random.default_rng(100 + seed)
    s = sig(rng)
    X, Y = ctx_vec(seed), ctx_vec(seed + 50)
    set_ctx(lab, X)
    acq = [trial(lab, s, us=1.0) for _ in range(4)]
    assert acq[0] == 0.0 and acq[1] >= 0.4 and acq[2] >= 0.6 and acq[3] >= 0.8                   # 배운 적 없음 · 한 번에 · 세 번에
    after = trial(lab, s)                                                                        # 단서만(US 없음)
    assert after >= 0.8
    ext = [trial(lab, s) for _ in range(30)]
    assert ext[-1] < 0.2 * after and ext[-1] < ext[0]                                           # 단서만 주면 줄어듦
    snap = lab.b.copy()
    # 다른 맥락에서 되살아남(배운 값의 30% 이상)
    set_ctx(lab, Y)
    idle(lab, 100)
    renew = probe(lab, s)
    assert renew >= 0.3 * after and renew > 3 * ext[-1] + 0.05, (renew, after, ext[-1])
    # 쉰 뒤 되살아남
    lab.b[...] = snap
    set_ctx(lab, X)
    idle(lab, 600)
    spont = probe(lab, s)
    assert spont >= 0.3 * after and spont > 2 * ext[-1] + 0.05, (spont, after, ext[-1])
    # 소거 뒤 한 번에 다시 배움
    lab.b[...] = snap
    trial(lab, s, us=1.0)
    re = trial(lab, s)
    assert re >= 0.4, re


@pytest.mark.parametrize("seed", SEEDS)
def test2_world_like_inputs(seed):
    """세계에 가까운 입력 줄 넷: 20스텝 이어진 단서 끝의 US · US 크기 2 · 뒤에서 맞음 · 한 번 맞은 뒤 곁에 머묾."""
    rng = np.random.default_rng(200 + seed)
    # (1) 20스텝 단서 끝 US × 8(글 그대로는 억제가 쌓여 예측이 0.05로 떨어졌다)
    lab = mk(seed)
    set_ctx(lab, ctx_vec(seed))
    s = sig(rng)
    on = []
    for _ in range(8):
        show(lab, s)
        lab.step()
        on.append(fear(lab))
        for _ in range(18):
            show(lab, s)
            lab.step()
        show(lab, s)
        lab.hit(0, SEC, 1.0)
        lab.step()
        idle(lab, 5)
    show(lab, s)
    lab.step()
    inh = float(lab.block("am_e")[0].reshape(5, b2.N_CTX)[0] @ lab.block("am_zctx")[0])
    assert on[-1] > 0.5 and fear(lab) > 0.5 and wz(lab) < 1.5 and inh < 0.2, (on, inh, wz(lab))
    # (2) US 크기 2 × 10: US는 [0, 1]로 묶여 w · z가 끝없이 자라지 않는다
    lab = mk(seed)
    s = sig(rng)
    for _ in range(10):
        trial(lab, s, us=2.0)
    show(lab, s)
    lab.step()
    assert wz(lab) < 2.1 and fear(lab) <= 1.0 and np.isfinite(lab.b).all()
    # (3) 뒤(시야 밖 방위)에서 맞음: 방위에 아무도 안 보이면 못 배운다
    lab = mk(seed)
    for _ in range(3):
        idle(lab, 3)
        lab.clear_sens()
        lab.hit(0, lab.nsec, 1.0)
        lab.step()
        idle(lab, 5)
    assert not lab.block("am_w").any()
    # (3') 맞은 방위의 개체가 이번 스텝에 처음 보였어도 보이는 방위면 배운다(먼저 온 단서만 쓰면 몇 번을 맞아도 0)
    lab = mk(seed)
    s = sig(rng)
    for _ in range(3):
        idle(lab, 3)
        show(lab, s, sector=1)
        lab.hit(0, 1, 1.0)
        lab.step()
        for _ in range(3):
            show(lab, s, sector=1)
            lab.step()
        idle(lab, 5)
    assert probe(lab, s, sector=1) > 0.5
    # (4) 한 번 맞은 뒤 그 개체가 60스텝 곁에 머묾: 한 스텝씩 "안 왔다"를 세면 두려움이 꺼진다
    lab = mk(seed)
    s = sig(rng)
    trial(lab, s, us=1.0)
    for _ in range(60):
        show(lab, s)
        lab.step()
    assert fear(lab) >= 0.4
    # (4') 같은 일을 멀리 보이는 개체로: 서명에 스텝마다 잡음이 끼어 켜진 칸 몇 개가 바뀌어도(세계의 흐림) 단서가 "꺼진" 것이 아니다
    lab = mk(seed)
    s = sig(rng)
    trial(lab, s, us=1.0)
    for _ in range(60):
        show(lab, s + rng.normal(0.0, 0.15, 8), c=0.5)
        lab.step()
    assert fear(lab) >= 0.3 and float(lab.block("am_e")[0].sum()) < 0.5, (fear(lab), lab.block("am_e")[0].sum())


# =====================================================================================================================
# 시험 3: 막기 · 잠재 억제
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test3_blocking_and_latent_inhibition(seed):
    rng = np.random.default_rng(300 + seed)
    a, bb, c = sig(rng), sig(rng), sig(rng)
    out = {}
    for grp, pre in (("막힘", a), ("대조", c)):
        lab = mk(seed)
        set_ctx(lab, ctx_vec(seed))
        for _ in range(6):
            trial(lab, pre, us=1.0)
        for _ in range(4):                                     # A(주목 · 세기 1) + B(양옆 방위 칸 · 세기 0.5)를 함께 → US
            lab.clear_sens()
            lab.see(0, SEC, CLOSE, a)
            lab.see(0, SEC + 1, CLOSE, bb)
            lab.step()
            lab.clear_sens()
            lab.see(0, SEC, CLOSE, a)
            lab.see(0, SEC + 1, CLOSE, bb)
            lab.hit(0, SEC, 1.0)
            lab.step()
            idle(lab, 6)
        out[grp] = probe(lab, bb)
    assert out["막힘"] < 0.5 * out["대조"] and out["대조"] > 0.05, out
    li = {}
    d = sig(rng)
    for grp, n_pre in (("미리봄", 20), ("처음", 0)):
        lab = mk(seed)
        set_ctx(lab, ctx_vec(seed))
        for _ in range(n_pre):
            trial(lab, d)
        trial(lab, d, us=1.0)
        li[grp] = probe(lab, d)
    assert 0.0 < li["미리봄"] < 0.6 * li["처음"], li


# =====================================================================================================================
# 시험 15: 무늬 바꾸기
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test15_changed_pattern_and_similarity_is_monotone(seed):
    rng = np.random.default_rng(400 + seed)
    lab = mk(seed)
    set_ctx(lab, ctx_vec(seed))
    x = sig(rng)
    for _ in range(4):
        trial(lab, x, us=1.0)
    base = probe(lab, x)
    assert base > 0.8
    dirs = [d / np.linalg.norm(d) for d in rng.normal(size=(16, 8))]
    dist = [0.0, 0.1, 0.25, 0.5, 1.0, 2.0]
    mean = [float(np.mean([probe(lab, x + r * d) for d in dirs])) for r in dist]
    assert all(mean[i + 1] <= mean[i] + 0.02 for i in range(len(mean) - 1)), mean              # 닮을수록 더 헷갈린다(무늬 거리에 따라 단조)
    assert mean[0] > 0.8 and mean[-1] < 0.5 * mean[0] and mean[2] > mean[-1] + 0.1, mean
    other = float(np.mean([probe(lab, sig(rng)) for _ in range(20)]))
    assert other < 0.2 and other < 0.25 * base, (other, base)                                # 친 개체의 무늬를 바꾸면(남남) 꺼림이 거의 사라진다


# =====================================================================================================================
# 시험 17: 본 것으로 배우기
# =====================================================================================================================
def watch(lab: Lab, x, y, gaze: str, sustain: int = 1, eps: int = 3) -> None:
    """X가 Y를 친다. gaze='X먼저': 먼저 X를 보다가(방위 2) 시선이 Y로 옮겨 간다(방위 5) · 'Y보던중': 내내 Y를 보고 X는 이웃 방위 칸."""
    for _ in range(eps):
        if gaze == "X먼저":
            show(lab, x, sector=2)
            lab.step()
            for t in range(3):
                show(lab, y, sector=5, face=0.6 if t < sustain else 0.0)
                lab.step()
        else:
            for _ in range(3):
                lab.clear_sens()
                lab.see(0, 4, 0.9, y)
                lab.see(0, 3, 0.7, x)
                lab.step()
            for t in range(3):
                lab.clear_sens()
                lab.see(0, 4, 0.9, y, face_pain=0.6 if t < sustain else 0.0)
                lab.see(0, 3, 0.7, x)
                lab.step()
        idle(lab, 5)


@pytest.mark.parametrize("gaze,sustain", [("X먼저", 1), ("X먼저", 3), ("Y보던중", 1)])
@pytest.mark.parametrize("seed", SEEDS)
def test17_learn_from_seeing(seed, gaze, sustain):
    rng = np.random.default_rng(500 + seed)
    x, y = sig(rng), sig(rng)
    lab = mk(seed)
    set_ctx(lab, ctx_vec(seed))
    watch(lab, x, y, gaze, sustain)
    fx, fy = probe(lab, x), probe(lab, y)
    assert fx > 0.2 and fx > 1.5 * fy, (fx, fy)                                 # 꺼림이 친 X에 붙고 맞은 Y에는 안 붙는다
    # "남의 아픔" 무게가 0이면(남의 일에 무관심한 개체) 안 생긴다
    lab = mk(seed)
    set_ctx(lab, ctx_vec(seed))
    lab.gene("am_us")[:, b2.US_OTHER] = 0.0
    watch(lab, x, y, gaze, sustain)
    assert probe(lab, x) < 0.02 and probe(lab, y) < 0.02
    # 남의 아픔 통로를 거치지 않는 내 아픔의 통로는 그대로 배운다(대조)
    lab = mk(seed)
    set_ctx(lab, ctx_vec(seed))
    lab.gene("am_us")[:, b2.US_OTHER] = 0.0
    for _ in range(3):
        trial(lab, x, us=1.0)
    assert probe(lab, x) > 0.8


# =====================================================================================================================
# 나가는 곳: 문턱 · 노르아드레날린 · 겉질 입력 · 배움 값
# =====================================================================================================================
def trained(seed: int, **kw) -> tuple[Lab, np.ndarray]:
    lab = mk(seed, **kw)
    s = sig(np.random.default_rng(600 + seed))
    set_ctx(lab, ctx_vec(seed))
    for _ in range(4):
        trial(lab, s, us=1.0)
    return lab, s


def gates(lab: Lab, s=None, steps: int = 3) -> np.ndarray:
    for _ in range(steps):
        if s is None:
            idle(lab)
        else:
            show(lab, s)
            lab.step()
    return lab.block("gate")[0].copy()


def test_fear_raises_walk_and_turn_thresholds_by_gene():
    for seed in range(3):
        lab, s = trained(seed)
        g_calm = gates(lab, None, 12)
        lab2, s2 = trained(seed)
        g_fear = gates(lab2, s2, 12)
        assert lab2.block("am_out")[0, b2.AO_FEAR] > 0.8
        for ch in (b2.CH_FWD, b2.CH_BACK, b2.CH_LEFT, b2.CH_RIGHT):
            assert g_fear[ch] < g_calm[ch] - 0.1, (ch, g_fear[ch], g_calm[ch])               # 두려움 → 앞뒤 · 돌기 문턱을 올림
        # 처음 값에서 치기 · 손 · 입 · 번식 통로는 두려움에 안 움직인다(치기를 삼가라는 식은 없다)
        for ch in (b2.CH_STRIKE, b2.CH_GRIP, b2.CH_GIVE, b2.CH_DEPOSIT, b2.CH_JAW, b2.CH_REPRO):
            assert abs(g_fear[ch] - g_calm[ch]) < 0.1, (ch, g_fear[ch], g_calm[ch])
        # 유전자 amyg_out이 정한다: 치기 칸의 두려움 무게를 올리면 삼가고, 내리면(음수) 먼저 친다
        gene = lambda v: (lambda l: (l.gene("am_out").__setitem__((slice(None), 2 * b2.CH_STRIKE), v), l)[1])(trained(seed)[0])
        lo, hi = gates(gene(2.0), s, 12)[b2.CH_STRIKE], gates(gene(-2.0), s, 12)[b2.CH_STRIKE]
        assert lo < g_fear[b2.CH_STRIKE] - 0.1 and hi > g_fear[b2.CH_STRIKE] + 0.04, (lo, g_fear[b2.CH_STRIKE], hi)


def test_out_strike_config_sets_gene_default_for_strike_only():
    base, on = mk(2), mk(2, brain2_amyg_out_strike=1.5)
    g0, g1 = base.gene("am_out").reshape(len(base.gene("am_out")), b2.N_CH, 2), on.gene("am_out").reshape(len(on.gene("am_out")), b2.N_CH, 2)
    assert np.all(g0[:, b2.CH_STRIKE, 0] == 0.0) and np.all(g1[:, b2.CH_STRIKE, 0] == 1.5)        # 기본은 0(식 없음) · 켜면 치기 칸의 두려움 무게만
    g1[:, b2.CH_STRIKE, 0] = 0.0
    assert np.array_equal(g0, g1)


def test_fear_rise_bursts_noradrenaline_and_feeds_cortex():
    s = sig(np.random.default_rng(1))
    burst = {}
    for name, kw in (("켬", {}), ("끔", dict(brain2_amyg_na=0.0))):
        lab = mk(2, **kw)
        set_ctx(lab, ctx_vec(2))
        trial(lab, s, us=1.0, iti=10)                  # 한 번 맞고 쉰다(몸에는 통증 신호를 주지 않았다 — 두려움만 있다)
        assert fear(lab) == 0.0
        show(lab, s)
        lab.step()                                     # 단서가 다시 보이면 두려움이 0 → 0.6으로 오른다
        burst[name] = float(lab.block("nm_burst")[0, b2.NM_NA])
        if name == "켬":
            i0 = lab.cfg.brain_in0
            f = fear(lab)
            assert f > 0.5 and abs(lab.obs[0, i0 + b2.BIN2_FEAR] - f) < 1e-6                        # 겉질 입력: 두려움
            assert abs(lab.obs[0, i0 + b2.BIN2_ATT_C] - lab.block("am_out")[0, b2.AO_ATT_C]) < 1e-6
            assert 0.0 < np.hypot(lab.obs[0, i0 + b2.BIN2_ATT_C], lab.obs[0, i0 + b2.BIN2_ATT_S]) <= CLOSE + 1e-6    # 주목 칸의 방위 × 가까움
            assert lab.block("am_out")[0, b2.AO_FOCUS] == SEC + 1
    assert burst["켬"] > 0.7 and burst["끔"] < 0.05, burst


def test_learning_value_goes_to_dw_and_cost_only_subtracts():
    """배움 값 Σ|Δ|는 K_DW에 더해진다(c_plast × K_DW가 뇌 값 — 에너지는 빼기만 한다). 편도체는 에너지를 만들지 않는다."""
    lab = mk(0, brain2_cost_plast=0.01)
    s = sig(np.random.default_rng(0))
    set_ctx(lab, ctx_vec(0))
    show(lab, s)
    lab.step()
    c0 = lab.cost_total
    show(lab, s)
    lab.hit(0, SEC, 1.0)
    lab.step()
    c1 = lab.cost_total
    assert c1 - c0 >= 0.01 * 0.5                                  # w가 0.6 배운 값이 담겼다
    assert lab.block("dw")[0, 0] >= 0.5
    idle(lab, 20)
    assert lab.cost_total >= c1 and lab.cost_total - c1 < 0.01


# =====================================================================================================================
# 세계: 짧은 판 · 버전 3 체크포인트 읽기
# =====================================================================================================================
def amyg_cfg(**kw) -> Config:
    return small("stage4", "conflict", "brain2_amyg", **kw)


def test_world_short_run_ledger_and_learning():
    w = World(amyg_cfg())
    w.run(400)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    assert w.s.counters[k.C_BIRTHS] > 0
    wm = np.abs(w.s.b2[w.s.alive][:, b2.block_table(w.cfg)["am_w"][0]:][:, :5 * b2.N_Z]).sum(1)
    assert (wm > 0).any(), "맞거나 먹은 개체가 하나도 배우지 않았다"
    z = World(amyg_cfg(brain2_amyg=False))                       # 켜지 않으면 편도체 블록은 한 칸도 안 움직인다
    z.run(200)
    st, ln = b2.block_table(z.cfg)["am_w"][0], b2.block_table(z.cfg)["am_out"]
    assert not z.s.b2[:, st:ln[0] + ln[1]].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    cfg = amyg_cfg()
    w = World(cfg)
    w.run(120)
    path = ckpt.save(w, tmp_path / "ck")
    w.run(120)
    want = w.state_hash()
    w2, _ = ckpt.load(path)
    w2.run(120)
    assert w2.state_hash() == want


def _make_v3(path: Path, w: World) -> tuple[int, int]:
    """저장된 체크포인트를 버전 3 배치처럼 고친다(새 블록 앞까지만 남기고 b2_version 3). (옛 상태 칸 수, 옛 유전자 칸 수)를 돌려준다."""
    nb3 = b2.block_table(w.cfg)["am_w"][0]
    ng3 = b2.block_table(w.cfg, genes=True)["am_us"][0]
    with np.load(path) as z:
        arrays = {kk: z[kk] for kk in z.files}
    arrays["b2"] = arrays["b2"][:, :nb3]
    arrays["b2g"] = arrays["b2g"][:, :ng3]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = 3
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))
    return nb3, ng3


def test_version3_checkpoint_loads_filled_and_continues(tmp_path):
    cfg = small("stage4", "conflict", "brain2")                  # 버전 3 시절의 켠 세계: 편도체 꺼짐
    w = World(cfg)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")                          # 같은 상태의 버전 4 체크포인트(대조)
    nb3, ng3 = _make_v3(path, w)
    w3, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb3, ng3)
    a = w3.s.alive
    assert np.array_equal(w3.s.b2[:, :nb3], w.s.b2[:, :nb3]) and np.array_equal(w3.s.b2g[:, :ng3], w.s.b2g[:, :ng3])
    assert not w3.s.b2[:, nb3:].any()                             # 새 상태 블록은 0
    d = b2.gene_defaults(w3.cfg, False)
    assert (w3.s.b2g[a, ng3:] == d[ng3:]).all()                   # 새 유전자 블록은 넘어온 개체의 기본값
    w4, meta4 = ckpt.load(ref)
    assert meta4["b2_filled_from"] is None
    w3.run(150)
    w4.run(150)                                                   # 편도체가 꺼져 있으면 이어 돈 행동이 버전 4 줄에서 이어 돈 것과 같다
    for name in w3.state_arrays():
        if name in ("b2", "b2g"):
            assert np.array_equal(w3.s.b2[:, :nb3] if name == "b2" else w3.s.b2g[:, :ng3],
                                  w4.s.b2[:, :nb3] if name == "b2" else w4.s.b2g[:, :ng3]), name
        else:
            assert np.array_equal(getattr(w3.s, name), getattr(w4.s, name)), name
    assert rel_residual(w3) < 1e-9
    # 갈라 켜기: 같은 체크포인트에서 편도체를 켠다(몸 쪽 감각 다섯과 함께) — 새 유전자는 분기한 설정의 처음 값
    on = amyg_cfg(brain2_amyg_us_w_other=0.0)
    w5, _ = ckpt.load(path, cfg=on)
    assert w5.s.b2_l[b2.L_SW_AMYG] == 1
    gi = b2.block_table(w5.cfg, genes=True)["am_us"][0]
    assert (w5.s.b2g[w5.s.alive, gi + b2.US_OTHER] == 0.0).all() and (w5.s.b2g[w5.s.alive, gi + b2.US_PAIN] == 1.0).all()
    w5.run(150)
    w5.check_sane()
    assert rel_residual(w5) < 1e-9 and np.isfinite(w5.s.b2[w5.s.alive]).all()


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(amyg_cfg())
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)
