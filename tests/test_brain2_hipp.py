"""뇌 2.0 "나" 단계 조각 10 시험 — 해마(개체 칸 CA2 · 사건 칸 · 낯섦 → 아세틸콜린). 설계 8.2 · 11절 시험 13.

뇌만 떼어 `Lab`으로 돌린다(세계 없이 각본으로 몸 쪽 감각 · 옥시토신을 넣는다). 판정선은 잰 값을 보고 느슨하게 잡았다(구현 계획 "조각 10을 지으며 정해진 것"에 잰 값). 씨앗 여럿.

    NUMBA_NUM_THREADS=3 python3 -m pytest -q tests/test_brain2_hipp.py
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
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import NM_OXT  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEEDS = range(4)
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
HIPP = dict(AMYG, brain2_hipp=True)
SEC = 3                      # 개체를 보이는 방위 칸
CLOSE = 0.8                  # 그 개체의 가까움
OXT = b2.BI_NM0 + NM_OXT     # 몸 신호 묶음에서 옥시토신 칸


def mk(seed: int, n: int = 1, oxt: float = 1.0, **kw) -> Lab:
    lab = Lab(n=n, seed=seed, **{**HIPP, **kw})
    lab.body[:, OXT] = oxt
    return lab


def sig(seed: int) -> np.ndarray:
    return np.random.default_rng(1000 + seed).normal(0.0, 0.5, 8)


def two_sigs(seed: int) -> tuple:
    """서명 부호가 겹치지 않는 두 서명(펼침 층 표가 씨앗마다 다르므로 부호로 확인한다)."""
    lab = mk(seed)
    from kkumteul.brain2_amyg import _sig_code
    for j in range(40):
        a, b = sig(100 * seed + j), sig(100 * seed + j + 500)
        ca, cb = np.zeros(b2.N_ZS), np.zeros(b2.N_ZS)
        for s_, c_ in ((a, ca), (b, cb)):
            lab.clear_sens()
            lab.see(0, SEC, CLOSE, s_)
            _sig_code(lab.ex, lab.sens[0].astype(np.float64), lab.nsec, SEC, 8, c_)
        if (ca * cb).sum() == 0:
            return a, b
    raise AssertionError("겹치지 않는 서명 둘을 못 찾았다")


def hp(lab: Lab, i: int = 0) -> np.ndarray:
    return lab.block("hp_out")[i]


def fear(lab: Lab, i: int = 0) -> float:
    return float(lab.block("am_out")[i, b2.AO_FEAR])


def show(lab: Lab, s, sector: int = SEC, c: float = CLOSE) -> None:
    lab.clear_sens()
    lab.see(0, sector, c, s)


def idle(lab: Lab, steps: int = 1) -> None:
    for _ in range(steps):
        lab.clear_sens()
        lab.step()


def meet(lab: Lab, s, steps: int = 10, ate: float = 0.0) -> None:
    """개체 s를 steps 스텝 곁에서 본다(ate > 0이면 첫 스텝에 먹이 US — 곁에서 먹었다)."""
    for t in range(steps):
        show(lab, s)
        lab.body[:, b2.BI_ATE] = ate if t == 0 else 0.0
        lab.step()
    lab.body[:, b2.BI_ATE] = 0.0


def trial(lab: Lab, s, us: float = 1.0, iti: int = 6) -> None:
    """개체를 1스텝 보이고(단서) → 1스텝 보이며 맞고(US) → 빈 틈."""
    show(lab, s)
    lab.step()
    show(lab, s)
    lab.hit(0, SEC, us)
    lab.step()
    idle(lab, iti)


def probe(lab: Lab, s, steps: int = 2) -> np.ndarray:
    """상태를 건드리지 않고 s를 보였을 때의 읽는 자리(hp_out)와 두려움. 상태를 적어 두고 되돌린다."""
    saved, n0 = lab.b.copy(), lab.step_no
    for _ in range(steps):
        show(lab, s)
        lab.step()
    out = np.concatenate([hp(lab).copy(), [fear(lab)], [lab.block("nm_tonic")[0, b2.NM_ACH]]])
    lab.b[...] = saved
    lab.step_no = n0
    return out


F_VAL, F_FAM, F_NOV, F_FEAR, F_ACH = b2.HO_VAL, b2.HO_FAM, b2.HO_NOV, b2.N_HO, b2.N_HO + 1


# =====================================================================================================================
# 틀: 배치 · 버전 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.SWITCHES[-14] == "hipp" and b2.SWITCHES[-15] == "amyg"
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-44:-39] == ["hp_ca", "hp_ev", "hp_ckey", "hp_xbar", "hp_out"] and names[-45] == "am_out"      # 새 상태 블록은 끝에만(조각 9의 상구 · 조각 11의 되돌려 틀기 · 조각 12가의 소뇌 · 조각 13의 사회 예측 · 조각 12나의 위치 어림 · 이어짐 지도 블록이 그 뒤에 덧붙었다)
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-21:-18] == ["hp_par", "hp_us", "hp_out"] and gnames[-22] == "am_out"
    from kkumteul import rng as rngmod
    assert rngmod.S_B2_EXPAND == 48 and rngmod.S_BUSH == 49                                                    # 이 조각은 난수를 안 쓴다 — 용도 번호 그대로
    assert len(b2._BQ) == len(b2.pack_brain_params(Lab(n=1, **HIPP).cfg))


def test_extra_cells_per_agent():
    """개체당 늘어난 칸 수(조각 8의 +2,782와 견준다)."""
    cfg = Lab(n=1, **HIPP).cfg
    tab = b2.block_table(cfg)
    extra = sum(n for name, (s, n) in tab.items() if name.startswith("hp_"))
    gextra = sum(n for name, (s, n) in b2.block_table(cfg, genes=True).items() if name.startswith("hp_"))
    assert extra == tab["hp_out"][0] + 20 - tab["hp_ca"][0] and 800 < extra < 2500
    assert gextra == 4 + 5 + 48


def test_hipp_needs_amyg_and_preset():
    with pytest.raises(ValueError, match="brain2_hipp"):
        small("stage4", "conflict", "brain2_amyg", brain2_amyg=False, brain2_hipp=True)
    c = small("stage4", "conflict", "brain2_hipp")
    assert c.brain2_hipp and c.brain2_amyg and c.brain2_enabled and c.body_sig


def test_off_means_untouched():
    """해마가 꺼져 있으면 해마 블록은 한 칸도 안 움직이고, 편도체까지의 모든 칸이 편도체만 켠 틀과 비트까지 같다."""
    s = sig(1)
    off, base = mk(0, brain2_hipp=False), Lab(n=1, seed=0, **AMYG)
    off.body[:, OXT] = 1.0
    base.body[:, OXT] = 1.0
    for lab in (off, base):
        for _ in range(3):
            trial(lab, s)
        meet(lab, s, 8)
    st = b2.block_table(off.cfg)["hp_ca"][0]
    assert not off.b[:, st:].any()
    nb = b2.block_table(base.cfg)["hp_ca"][0]
    assert np.array_equal(off.b[:, :nb], base.b[:, :nb])
    assert np.array_equal(off.obs, base.obs) and not off.obs[0, off.cfg.brain_in0 + b2.BIN2_HP_VAL:off.cfg.brain_in0 + 40].any()


# =====================================================================================================================
# 시험 13 ① 나를 친 서명에 두려움(편도체) — 옥시토신이 0이어도 그대로
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test13_fear_for_hitter_independent_of_oxytocin(seed):
    s = sig(seed)
    a = mk(seed, oxt=0.0)
    ref = Lab(n=1, seed=seed, **AMYG)
    ref.body[:, OXT] = 0.0
    for _ in range(3):
        trial(a, s)
        trial(ref, s)
    f = probe(a, s)[F_FEAR]
    assert f > 0.5
    assert np.array_equal(a.block("am_out"), ref.block("am_out")) and np.array_equal(a.block("am_w"), ref.block("am_w"))   # 해마가 편도체를 안 건드린다(옥시토신 0)


# =====================================================================================================================
# 시험 13 ② 여러 번 만난 서명은 낯익고 처음 보는 서명은 낯설다 → 아세틸콜린
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test13_familiarity_and_novelty_to_acetylcholine(seed):
    a, c = two_sigs(seed)
    lab = mk(seed, brain2_hipp_nov_tau=2.0)
    for _ in range(3):                                    # 세 번 만남(만남마다 10스텝 · 사이에 빈 틈)
        meet(lab, a, 10)
        idle(lab, 15)
    known, novel = probe(lab, a), probe(lab, c, steps=1)
    assert known[F_FAM] > 0.6 and novel[F_FAM] == 0.0                 # 여러 번 만난 개체는 낯익고, 처음 보는 개체는 낯익음이 0
    assert novel[F_NOV] - known[F_NOV] > 0.4 and known[F_NOV] < 0.2   # 처음 보는 서명은 낯섦이 높다
    assert novel[F_ACH] - known[F_ACH] > 0.1                          # → 아세틸콜린이 오른다(깔림에 낯섦의 느린 평균 × 세기가 더해진다)
    off = mk(seed, brain2_hipp_nov_tau=2.0, brain2_hipp_ach_nov=0.0)  # 세기 0이면 둘이 같다(대조)
    for _ in range(3):
        meet(off, a, 10)
        idle(off, 15)
    assert abs(probe(off, c, steps=1)[F_ACH] - probe(off, a)[F_ACH]) < 0.02


@pytest.mark.parametrize("seed", SEEDS)
def test13_oxytocin_presses_fear_by_familiarity(seed):
    """옥시토신 × 낯익음이 두려움을 누른다: 같은 두려움 상태에서 옥시토신 1 · 낯익음 쌓인 개체 앞의 두려움이 옥시토신 0일 때보다 낮다."""
    s = sig(seed)
    lab = mk(seed)
    for _ in range(3):
        trial(lab, s)
    meet(lab, s, 12)
    hi = probe(lab, s)
    lab.body[:, OXT] = 0.0
    lo = probe(lab, s)
    assert hi[b2.HO_PRESS] < 0.8 and lo[b2.HO_PRESS] == 1.0
    assert hi[F_FEAR] < lo[F_FEAR] - 0.1 and lo[F_FEAR] > 0.5


# =====================================================================================================================
# 시험 13 ③ 준 서명에는 값 + · 친 서명에는 값 −
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test13_value_signs_for_giver_and_hitter(seed):
    giver, hitter = two_sigs(seed)
    lab = mk(seed)
    for _ in range(2):
        meet(lab, giver, 4, ate=0.2)                      # 곁에서 먹었다(먹이 US)
        idle(lab, 10)
    for _ in range(2):
        trial(lab, hitter)
        idle(lab, 8)
    g, h = probe(lab, giver), probe(lab, hitter)
    assert g[F_VAL] > 0.4 and h[F_VAL] < -0.4
    assert lab.block("hp_out")[0, b2.HO_NCA] == 2                  # 개체 칸에 둘
    off = mk(seed, brain2_hipp_us_food=0.0, brain2_hipp_us_pain=0.0)    # US 부호 유전자가 0이면 값은 안 쌓인다(낯익음만)
    meet(off, giver, 6, ate=0.2)
    trial(off, hitter)
    assert abs(probe(off, giver)[F_VAL]) < 1e-6 and abs(probe(off, hitter)[F_VAL]) < 1e-6 and probe(off, giver)[F_FAM] > 0.2


# =====================================================================================================================
# 시험 13 ④ 옥시토신 0이면 ② · ③이 안 쌓인다
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test13_oxytocin_zero_writes_nothing(seed):
    giver, hitter = two_sigs(seed)
    lab = mk(seed, oxt=0.0)
    for _ in range(2):
        meet(lab, giver, 6, ate=0.2)
        trial(lab, hitter)
    ca = lab.block("hp_ca")[0]
    assert not ca.any() and hp(lab)[b2.HO_NCA] == 0
    g, h = probe(lab, giver), probe(lab, hitter)
    assert g[F_FAM] == 0.0 and g[F_VAL] == 0.0 and h[F_FAM] == 0.0 and h[F_VAL] == 0.0
    assert h[F_FEAR] > 0.3                                   # 편도체의 두려움은 그대로
    low = mk(seed, oxt=0.0, brain2_hipp_oxt_floor=0.4)       # 바닥(유전자)이 있으면 옥시토신 0에서도 그만큼은 쓴다
    meet(low, giver, 6, ate=0.2)
    assert low.block("hp_ca")[0].any() and hp(low)[b2.HO_MW] == pytest.approx(0.4)


# =====================================================================================================================
# 꺼림 쪽 쓰기는 옥시토신 곱을 안 받는다(brain2_hipp_aver_free)
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test_aver_free_writes_the_hitter_without_oxytocin(seed):
    """켜면 개체 칸 값의 −쪽 몫과 맞은 개체 칸의 세기가 옥시토신 곱 없이(곱 1) 적힌다. +쪽 몫 · 낯익음은 그대로 옥시토신 곱이고,
    옥시토신 1에서는 꺼진 것과 비트까지 같다."""
    giver, hitter = two_sigs(seed)

    def run(oxt, sw):
        lab = mk(seed, oxt=oxt, brain2_hipp_aver_free=sw)
        for _ in range(2):
            meet(lab, giver, 6, ate=0.2)
            idle(lab, 8)
            trial(lab, hitter)
            idle(lab, 8)
        return lab

    on0, off0 = run(0.0, True), run(0.0, False)             # 옥시토신 0 · 바닥 0: 켜면 친 개체만 적힌다(값 −) · 준 개체는 안 적힌다 · 끄면 아무것도 안 적힌다
    assert not off0.block("hp_ca")[0].any()
    g, h = probe(on0, giver), probe(on0, hitter)
    assert hp(on0)[b2.HO_NCA] == 1 and h[F_VAL] < -0.4 and h[F_FAM] == 0.0
    assert g[F_VAL] == 0.0 and g[F_FAM] == 0.0
    on3, off3 = run(0.3, True), run(0.3, False)             # 옥시토신 0.3: 친 개체의 값이 꺼진 쪽보다 더 − · 준 개체의 값은 같다
    h_on, h_off = probe(on3, hitter)[F_VAL], probe(off3, hitter)[F_VAL]
    assert h_off < 0.0 and h_on < h_off - 0.1
    g_on, g_off = probe(on3, giver)[F_VAL], probe(off3, giver)[F_VAL]
    assert g_on > 0.0 and g_on == pytest.approx(g_off, abs=0.05)
    on1, off1 = run(1.0, True), run(1.0, False)             # 옥시토신 1: 곱이 이미 1이라 비트까지 같다
    assert np.array_equal(on1.b, off1.b)


# =====================================================================================================================
# 시험 13 ⑤ 시야에서 사라졌다 돌아와도 값 · 낯익음이 남아 있다
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test13_memory_survives_absence(seed):
    a, other = two_sigs(seed)
    lab = mk(seed)
    meet(lab, a, 6)
    for _ in range(3):
        trial(lab, a)
        meet(lab, a, 6)
    before = probe(lab, a, steps=1)
    assert before[F_VAL] < -0.4 and before[F_FAM] > 0.5
    for t in range(600):                                     # 600스텝 시야에서 사라진다(그 사이 딴 개체를 잠깐 본다)
        if 100 <= t < 130:
            show(lab, other)
        else:
            lab.clear_sens()
        lab.step()
    after = probe(lab, a, steps=1)
    assert after[F_VAL] < before[F_VAL] * 0.7 and after[F_FAM] > before[F_FAM] * 0.7        # 샘의 시간 상수(4000스텝) 안에서 남는다(≥ 70%)
    assert after[F_VAL] > before[F_VAL] * 1.0 - 0.3                                           # 늘 수는 없다(− 쪽 값이 더 −가 되지 않는다)
    assert after[b2.HO_CASIM] >= 0.5                                                           # 같은 개체로 알아봤다
    fresh = probe(mk(seed), a, steps=1)                                                                 # 대조: 겪은 적 없는 개체는 0
    assert fresh[F_VAL] == 0.0 and fresh[F_FAM] == 0.0


# =====================================================================================================================
# 시험 13 ⑥ 해마를 끄면 ② ~ ⑤가 사라진다
# =====================================================================================================================
def test13_hipp_off_removes_all():
    a, c = two_sigs(0)
    lab = mk(0)
    for _ in range(2):
        trial(lab, a)
        meet(lab, a, 8)
    assert probe(lab, a)[F_VAL] < -0.3
    lab.lesion("hipp")
    out = probe(lab, a)
    assert out[F_VAL] == 0.0 and out[F_FAM] == 0.0 and out[F_NOV] == 0.0 and not out[:b2.N_HO].any()
    assert out[F_FEAR] > 0.3                                  # 편도체의 두려움은 그대로
    assert lab.obs[0, lab.cfg.brain_in0 + b2.BIN2_HP_VAL] == 0.0


# =====================================================================================================================
# 시험 13 ⑦ 사건 칸: 놀란 일이 한 번에 쓰이고 같은 단서에서 떠올려진다 · 닮지 않은 단서에서는 낯섦
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test13_event_slot_written_once_and_recalled(seed):
    a, other = two_sigs(seed)
    lab = mk(seed)
    meet(lab, a, 12)                                          # 같은 단서를 한동안 봐 낯섦이 가라앉게
    n0 = int(hp(lab)[b2.HO_NEV])
    show(lab, a)
    lab.hit(0, SEC, 1.0)
    lab.step()
    assert hp(lab)[b2.HO_WROTE] == 1.0 and hp(lab)[b2.HO_GATE] > 0.5            # 놀란 일(편도체 놀람)이 한 번에 쓰인다
    ev = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)
    row = ev[ev[:, b2.HEV_STR].argmax()]
    assert row[b2.HEV_PAIN] > 0.5 and (row[:b2.HEV_ZS_N] > 0).sum() >= 8
    assert (row[b2.HEV_X:b2.HEV_X + b2.N_HEV_X] > 0).sum() == b2.N_HEV_X and (row[b2.HEV_SIG:b2.HEV_SIG + 8] > 0).sum() == 8    # 되돌려 틀기 재료(x̂ 12칸 · 상대 서명)
    idle(lab, 20)
    same = probe(lab, a)                                      # 같은 단서 → 그 일이 떠오른다
    diff = probe(lab, other, steps=1)                         # 닮지 않은 단서(처음 보는 서명) → 떠오르지 않고 낯설다
    assert same[b2.HO_REC_P] > 0.3 and same[F_NOV] < 0.3
    assert diff[b2.HO_REC_P] < 0.15 and diff[F_NOV] - same[F_NOV] > 0.3


def test13_event_gate_needs_surprise_or_novelty():
    """낯익은 일만 되풀이되면 쓰기 문이 닫혀 칸이 늘지 않는다. 놀람이 오면 한 번에 열린다(칸이 하나 늘거나 같은 칸을 덮는다)."""
    a, _ = two_sigs(1)
    lab = mk(1)
    meet(lab, a, 30)
    n1 = int(hp(lab)[b2.HO_NEV])
    wrote = 0.0
    for _ in range(30):
        show(lab, a)
        lab.step()
        wrote += hp(lab)[b2.HO_WROTE]
    assert wrote <= 2 and int(hp(lab)[b2.HO_NEV]) <= n1 + 1
    show(lab, a)
    lab.hit(0, SEC, 1.0)
    lab.step()
    assert hp(lab)[b2.HO_WROTE] == 1.0


# =====================================================================================================================
# 나가는 곳: 뇌 입력 · 문턱 유전자 · 읽는 자리
# =====================================================================================================================
@pytest.mark.parametrize("seed", [0, 1])
def test_outputs_reach_cortex_inputs(seed):
    a, _ = two_sigs(seed)
    lab = mk(seed)
    for _ in range(2):
        trial(lab, a)
        meet(lab, a, 6)
    show(lab, a)
    lab.step()
    i0 = lab.cfg.brain_in0
    o = hp(lab)
    assert lab.obs[0, i0 + b2.BIN2_HP_VAL] == pytest.approx(o[b2.HO_VAL]) and o[b2.HO_VAL] < -0.4
    assert lab.obs[0, i0 + b2.BIN2_HP_FAM] == pytest.approx(o[b2.HO_FAM]) and o[b2.HO_FAM] > 0.3
    assert lab.obs[0, i0 + b2.BIN2_HP_NOV] == pytest.approx(o[b2.HO_NOV])
    assert lab.obs[0, i0 + b2.BIN2_HP_REC_P] == pytest.approx(o[b2.HO_REC_P])
    assert not lab.obs[0, i0 + b2.BIN2_USED:i0 + 40].any()


def test_value_to_threshold_gene_splits_arms():
    """값이 −인 개체 앞에서 치기 문턱: hp_out 유전자(처음 값은 설정)가 +면 문이 닫히고 0이면 그대로다."""
    a, _ = two_sigs(0)
    gates = []
    for strike in (0.0, 2.0, -2.0):
        lab = mk(0, brain2_hipp_out_strike=strike)
        assert (lab.gene("hp_out")[0] == 0.0).sum() == 16 * 3 - (1 if strike != 0.0 else 0)
        for _ in range(2):
            trial(lab, a)
            meet(lab, a, 6)
        show(lab, a)
        lab.step()
        gates.append(float(lab.block("gate")[0, b2.CH_STRIKE]))
    assert gates[1] < gates[0] - 0.05 and gates[2] > gates[0] - 1e-9
    off = mk(0, brain2_hipp_out_strike=2.0, oxt=0.0)         # 값이 안 쌓이면(옥시토신 0) 같은 유전자도 문턱을 못 올린다
    for _ in range(2):
        trial(off, a)
    show(off, a)
    off.step()
    assert hp(off)[b2.HO_VAL] == 0.0


def test_novelty_reward_gene():
    """낯섦 보상 r_n = w_nov × 낯섦(유전자 w_nov 기본 0 — 켜면 타고난 보상에 더해진다)."""
    a, _ = two_sigs(0)
    plain, on = mk(0), mk(0, brain2_w_nov=1.0)
    for lab in (plain, on):
        show(lab, a)
        lab.step()
        show(lab, a)
        lab.step()
    r0, r1 = plain.block("rew")[0, b2.R_TOT], on.block("rew")[0, b2.R_TOT]
    assert r1 - r0 == pytest.approx(1.0, abs=0.05)                  # 둘째 스텝: 앞 스텝의 낯섦(= 1 — 사건 칸이 빔)이 w_nov(1.0)만큼 더해진다
    assert plain.gene("rew_w")[0, b2.W_NOV] == 0.0


# =====================================================================================================================
# 세계 · 체크포인트
# =====================================================================================================================
def hipp_cfg(**kw):
    return small("stage4", "conflict", "brain2_hipp", **kw)


# 조각 9 앞(편도체까지)의 코드로 같은 세계(small stage4 conflict brain2_amyg)를 300스텝 돌려 얻은 상태 해시: 모든 상태 배열 + 뇌 줄은 해마 블록 앞까지(b2 · b2g의 뒤는 해마 칸이라 뺀다).
# 해마가 꺼져 있으면 앞 조각의 결과가 비트까지 같다는 증거다(상수 이름이 겹쳐 EV_PAIN을 덮어쓴 실수를 이 시험이 잡았다).
PINNED_AMYG_300 = "fe36b1dd1c4511da9187b114e1d896af6415525b425530770677f7f7a27f48c2"


def test_hipp_off_is_bit_identical_to_amyg_only_code():
    import hashlib
    w = World(small("stage4", "conflict", "brain2_amyg"))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab["am_out"][0] + tab["am_out"][1]
    ng = gtab["am_out"][0] + gtab["am_out"][1]
    assert nb == tab["hp_ca"][0] and ng == gtab["hp_par"][0]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert h.hexdigest() == PINNED_AMYG_300
    assert not w.s.b2[:, nb:].any()


def test_world_short_run_ledger():
    w = World(hipp_cfg(brain2_hipp_oxt_floor=0.3, brain2_cost_plast=0.001))
    w.run(400)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    st = b2.block_table(w.cfg)["hp_out"][0]
    ca = b2.block_table(w.cfg)["hp_ca"][0]
    assert (w.s.b2[w.s.alive][:, st + b2.HO_NEV] > 0).any(), "사건을 쓴 개체가 하나도 없다"
    assert (w.s.b2[w.s.alive][:, ca:ca + b2.N_CA * b2.CA_W] != 0).any(), "개체를 알아본 개체가 하나도 없다"
    z = World(hipp_cfg(brain2_hipp=False))                    # 켜지 않으면 해마 블록은 한 칸도 안 움직인다
    z.run(200)
    assert not z.s.b2[:, ca:].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    w = World(hipp_cfg(brain2_hipp_oxt_floor=0.3))
    w.run(120)
    path = ckpt.save(w, tmp_path / "ck")
    w.run(120)
    want = w.state_hash()
    w2, _ = ckpt.load(path)
    w2.run(120)
    assert w2.state_hash() == want


def _make_v4(path: Path, w: World) -> tuple:
    """저장된 체크포인트를 버전 4 배치처럼 고친다(해마 블록 앞까지만 남기고 b2_version 4). (옛 상태 칸 수, 옛 유전자 칸 수)."""
    nb4 = b2.block_table(w.cfg)["hp_ca"][0]
    ng4 = b2.block_table(w.cfg, genes=True)["hp_par"][0]
    with np.load(path) as z:
        arrays = {kk: z[kk] for kk in z.files}
    arrays["b2"] = arrays["b2"][:, :nb4]
    arrays["b2g"] = arrays["b2g"][:, :ng4]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = 4
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))
    return nb4, ng4


def test_version4_checkpoint_loads_filled_and_continues(tmp_path):
    amyg = small("stage4", "conflict", "brain2_amyg")                 # 버전 4 시절의 켠 세계: 해마 꺼짐
    w = World(amyg)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb4, ng4 = _make_v4(path, w)
    w4, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb4, ng4)
    a = w4.s.alive
    assert np.array_equal(w4.s.b2[:, :nb4], w.s.b2[:, :nb4]) and np.array_equal(w4.s.b2g[:, :ng4], w.s.b2g[:, :ng4])
    assert not w4.s.b2[:, nb4:].any()                                 # 새 상태 블록은 0
    d = b2.gene_defaults(w4.cfg, False)
    assert (w4.s.b2g[a, ng4:] == d[ng4:]).all()                       # 새 유전자 블록은 넘어온 개체의 기본값
    w5, meta5 = ckpt.load(ref)
    assert meta5["b2_filled_from"] is None
    w4.run(120)
    w5.run(120)                                                       # 해마가 꺼져 있으면 이어 돈 행동이 버전 5 줄에서 이어 돈 것과 같다
    for name in w4.state_arrays():
        if name == "b2":
            assert np.array_equal(w4.s.b2[:, :nb4], w5.s.b2[:, :nb4])
        elif name == "b2g":
            assert np.array_equal(w4.s.b2g[:, :ng4], w5.s.b2g[:, :ng4])
        else:
            assert np.array_equal(getattr(w4.s, name), getattr(w5.s, name)), name
    assert rel_residual(w4) < 1e-9
    on, _ = ckpt.load(path, cfg=hipp_cfg(brain2_hipp_out_strike=0.7))      # 같은 체크포인트에서 해마를 켠다 — 새 유전자는 분기한 설정의 처음 값
    assert on.s.b2_l[b2.L_SW_HIPP] == 1
    gi = b2.block_table(on.cfg, genes=True)["hp_out"][0]
    assert np.allclose(on.s.b2g[on.s.alive, gi + 3 * b2.CH_STRIKE], 0.7)
    on.run(120)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()
    assert np.array_equal(on.s.b2[:, :nb4].shape, w.s.b2[:, :nb4].shape)


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(hipp_cfg())
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)
