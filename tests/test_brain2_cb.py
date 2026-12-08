"""뇌 2.0 "나" 단계 조각 12가 시험 — 소뇌(내 움직임의 결과를 예측 · 남이 만든 감각 · 뺏김). 설계 8.3 · 11절 시험 8 · 16.

뇌만 떼어 Lab으로 돌린다(세계 없이 각본으로 명령 · 몸 쪽 감각 · 에너지를 넣는다). 판정선은 잰 값을 보고 느슨하게 잡았다(구현 계획 "조각 12가를 지으며 정해진 것"에 잰 값). 씨앗 여럿.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain2_cb.py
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
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import ACT_THRUST, NM_NA, NM_OXT  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEEDS = range(4)
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
HIPP = dict(AMYG, brain2_hipp=True)
CB = dict(HIPP, brain2_cb=True)
SEC = 3                      # 개체(장애물)를 보이는 방위 칸 — 나아가는 쪽
ROUNDS = 25                  # 같은 일을 되풀이해 겪는 횟수(과립 부호가 안정되고 W가 따라잡는 데 모자라지 않게)
OXT = b2.BI_NM0 + NM_OXT
E0 = 1.0                     # 에너지 신호의 기본(÷ 번식 문턱)
DROP = 0.05                  # 맞은 공격 한 번의 에너지 줄어듦(÷ 번식 문턱) — brain2_cb_lost_gain 20 곱하면 눈금 1


def mk(seed: int, n: int = 1, **kw) -> Lab:
    lab = Lab(n=n, seed=seed, **{**CB, **kw})
    lab.body[:, OXT] = 1.0
    return lab


def rig(lab: Lab):
    """제 명령이 없는 줄 U와 앞으로 가는 명령 Uc(u_fixed로 겉질의 제안을 덮는다)."""
    u = np.zeros((lab.n, lab.cfg.n_out), dtype=np.float32)
    uc = u.copy()
    uc[:, ACT_THRUST] = 1.0
    return u, uc


def sig_of(seed: int, k: int) -> np.ndarray:
    """k = 1: 개체 Y의 서명 · k = 2: 처음 보는 개체 X의 서명(Y의 서명을 뒤집은 것 — 해마의 개체 칸이 Y의 칸과 섞이지 않도록 가장 먼 무늬)."""
    y = np.random.default_rng(100 * seed + 1).normal(0.0, 0.5, 8)
    return y if k == 1 else -y


def cbo(lab: Lab, i: int = 0) -> np.ndarray:
    return lab.block("cb_out")[i].copy()


def stepf(lab: Lab, cmd: bool, sig=None, c: float = 0.8, hit=None, touch: bool = False, e: float = E0, ate: float = 0.0) -> np.ndarray:
    """한 스텝: 명령 · 보이는 개체 · 맞음 · 닿음 · 에너지를 정해 돌리고 소뇌 읽는 자리를 돌려준다."""
    u, uc = rig(lab)
    lab.clear_sens()
    if sig is not None:
        lab.see(0, SEC, c, sig)
    if hit is not None:
        lab.hit(0, SEC, hit)
    if touch:
        lab.touch(0, SEC)
    lab.body[:, b2.BI_ENERGY] = e
    lab.body[:, b2.BI_ATE] = ate
    lab.u_fixed = uc if cmd else u
    lab.step()
    return cbo(lab)


def idle(lab: Lab, n: int = 2) -> None:
    for _ in range(n):
        stepf(lab, False)


def train_touch(lab: Lab, sig, rounds: int = ROUNDS, hit=None, drop: float = 0.0, tally=None) -> None:
    """같은 명령 뒤에 늘 닿음(hit을 주면 맞음 · drop을 주면 에너지 줄어듦도)이 오는 일(A)과, 명령 없이 개체만 보이고 아무 일 없는 일(B)을 번갈아 겪는다.
    A: (명령 · 개체 가까움 0.8) → (닿음 · 개체 0.9) → 쉼. 에너지가 줄면 다음 스텝에 되오르는 것은 "먹은 것"으로 알린다(오름 − 먹음 = 0)."""
    def go(*a, **k):
        o = stepf(lab, *a, **k)
        if tally is not None:
            tally.append(float(o[b2.CBO_DW]))
        return o

    for _ in range(rounds):
        go(True, sig=sig)
        go(False, sig=sig, c=0.9, hit=hit, touch=hit is None, e=E0 - drop)
        if drop > 0.0:
            go(False, e=E0, ate=drop)
        for _ in range(2):
            go(False)
        go(False, sig=sig)
        go(False, sig=sig, c=0.9)
        for _ in range(2):
            go(False)


def restore(lab: Lab, saved, n0: int) -> None:
    lab.b[...] = saved
    lab.step_no = n0


def hp_val(lab: Lab, s) -> float:
    """개체 s를 보였을 때 해마가 읽는 개체 칸 값(주목 개체의 값 × 세기). 상태는 되돌린다."""
    saved, n0 = lab.b.copy(), lab.step_no
    for _ in range(2):
        stepf(lab, False, sig=s)
    v = float(lab.block("hp_out")[0, b2.HO_VAL])
    restore(lab, saved, n0)
    return v


def fear_of(lab: Lab, s) -> float:
    """개체 s를 보였을 때의 편도체 두려움(상태는 되돌린다)."""
    saved, n0 = lab.b.copy(), lab.step_no
    for _ in range(2):
        stepf(lab, False, sig=s)
    f = float(lab.block("am_out")[0, b2.AO_FEAR])
    restore(lab, saved, n0)
    return f


# =====================================================================================================================
# 틀: 배치 · 버전 · 설정 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.MAX_BLOCKS == 112
    assert b2.SWITCHES[-10] == "cb" and len(b2.SWITCHES) == 24 and b2.L_SW_CB == b2.L_SW0 + 14 and b2.L_K0 == b2.L_SW0 + 24
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-32:-25] == ["cb_w", "cb_z", "cb_yhat", "cb_rs", "cb_sin", "cb_prev", "cb_out"] and names[-33] == "rp_out"       # 새 상태 블록은 끝에만(조각 13의 사회 예측 · 조각 12나의 위치 어림 · 이어짐 지도 블록이 그 뒤에 덧붙었다)
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-14] == "cb_use" and gnames[-15] == "rp_par"
    assert rngmod.S_B2_EXPAND == 48 and rngmod.S_BUSH == 49                                                  # 이 조각은 난수를 안 쓴다 — 용도 번호 그대로
    cfg = Lab(n=1, **CB).cfg
    assert len(b2._BQ) == len(b2.pack_brain_params(cfg))
    S = cfg.vision_sectors
    tab = b2.block_table(cfg)
    assert tab["cb_w"][1] == b2.N_CBG * (b2.N_CBY_FIXED + S) and tab["cb_z"][1] == b2.N_CBG and tab["cb_out"][1] == b2.N_CBO == 20
    assert tab["cb_yhat"][1] == tab["cb_rs"][1] == b2.N_CBY_FIXED + S and tab["cb_sin"][1] == 2 * S + 12 and tab["cb_prev"][1] == S + 3
    assert tab["cb_yhat"][0] + tab["cb_yhat"][1] == tab["cb_rs"][0]                                          # cb_post가 예측 칸 수를 이웃 블록의 거리로 센다
    assert b2.block_table(cfg, genes=True)["cb_use"][1] == 2


def test_cb_needs_amyg_and_preset():
    with pytest.raises(ValueError, match="brain2_cb"):
        small("stage4", "conflict", "brain2", brain2_cb=True)                       # 편도체가 없다
    with pytest.raises(ValueError, match="brain2_cb_fan"):
        small("stage4", "conflict", "brain2_replay", brain2_cb=True, brain2_cb_fan=17)
    with pytest.raises(ValueError, match="brain2_cb"):
        small("stage4", "conflict", "brain2_replay", brain2_cb=True, brain2_cb_eta=1.5)
    c = small("stage4", "conflict", "brain2_cb")
    assert c.brain2_cb and c.brain2_replay and c.brain2_amyg
    assert not small("stage4", "conflict", "brain2_replay").brain2_cb


def test_default_genes_follow_config():
    lab = mk(0, brain2_cb_use_pain=0.7, brain2_cb_use_touch=0.4)
    assert lab.gene("cb_use")[0, b2.CBP_USE_PAIN] == pytest.approx(0.7) and lab.gene("cb_use")[0, b2.CBP_USE_TOUCH] == pytest.approx(0.4)


def test_off_means_untouched():
    """스위치가 꺼지면 닿음 · 아픔 · 에너지 줄어듦을 겪어도 소뇌 블록이 한 칸도 안 움직인다."""
    lab = mk(0, brain2_cb=False)
    train_touch(lab, sig_of(0, 1), rounds=3, hit=0.8, drop=DROP)
    tab = b2.block_table(lab.cfg)
    assert not lab.b[:, tab["cb_w"][0]:].any()


# =====================================================================================================================
# 시험 8: 내가 한 것과 남이 한 것
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test8_own_touch_is_predicted_and_outside_touch_is_not(seed):
    lab = mk(seed)
    s = sig_of(seed, 1)
    first = None
    for k in range(ROUNDS):
        stepf(lab, True, sig=s)
        o = stepf(lab, False, sig=s, c=0.9, touch=True)
        if first is None:
            first = o
        stepf(lab, False)
        stepf(lab, False)
        stepf(lab, False, sig=s)
        stepf(lab, False, sig=s, c=0.9)
        idle(lab)
    assert first[b2.CBO_OTHER_TOUCH] == pytest.approx(1.0) and first[b2.CBO_SURP] > 3.0         # 처음 겪은 닿음은 아무 예측도 없다 — 온전히 남이 만든 닿음 · 놀람
    saved, n0 = lab.b.copy(), lab.step_no
    stepf(lab, True, sig=s)                                                                      # 제 명령 뒤에 온 닿음
    own = stepf(lab, False, sig=s, c=0.9, touch=True)
    na_own = float(lab.block("nm_burst")[0, NM_NA])
    restore(lab, saved, n0)
    stepf(lab, False, sig=s)                                                                     # 같은 닿음이 명령 없이 온 것(개체만 보이던 때에 바깥에서)
    out = stepf(lab, False, sig=s, c=0.9, touch=True)
    na_out = float(lab.block("nm_burst")[0, NM_NA])
    restore(lab, saved, n0)
    stepf(lab, False)                                                                            # 아무것도 안 보이던 때의 바깥 닿음
    quiet = stepf(lab, False, touch=True)
    assert own[b2.CBO_OTHER_TOUCH] < 0.2 and out[b2.CBO_OTHER_TOUCH] > 0.7 and quiet[b2.CBO_OTHER_TOUCH] > 0.7
    assert own[b2.CBO_SURP] < 1.0 and out[b2.CBO_SURP] > 1.5 and quiet[b2.CBO_SURP] > 1.5 and out[b2.CBO_SURP] > 4.0 * own[b2.CBO_SURP]
    assert na_out > 0.2 > na_own + 0.15 and na_own < 0.05                                       # 놀람이 노르아드레날린 터짐으로 간다(제 닿음에는 안 터진다)
    assert own[b2.CBO_TOUCH_SHARE] < 0.3 and out[b2.CBO_TOUCH_SHARE] > 0.7                        # 편도체의 닿음 US에 곱하는 몫
    assert own[b2.CBO_P_TOUCH] > 0.7 > out[b2.CBO_P_TOUCH]


def test8_surprise_burst_is_off_with_the_link_closed():
    """놀람 → 노르아드레날린 연결(brain2_cb_na)을 0으로 하면 같은 바깥 닿음에도 터짐이 안 선다."""
    bursts = []
    for na in (0.5, 0.0):
        lab = mk(0, brain2_cb_na=na)
        s = sig_of(0, 1)
        train_touch(lab, s)
        stepf(lab, False, sig=s)
        stepf(lab, False, sig=s, c=0.9, touch=True)
        bursts.append(float(lab.block("nm_burst")[0, NM_NA]))
    assert bursts[0] > 0.2 and bursts[1] < 0.05


def test8_cold_start_and_empty_sens_and_lesion():
    lab = mk(0)
    o = stepf(lab, False)
    assert o[b2.CBO_AGE] == 1 and not o[b2.CBO_SURP] and o[b2.CBO_TOUCH_SHARE] == 1.0       # 첫 스텝: 예측이 없어 날것 그대로
    tab = b2.block_table(lab.cfg)
    cb_w0, cb_out0 = tab["cb_w"][0], tab["cb_out"][0]                                       # (소뇌 블록은 읽는 자리 앞까지 — 뒤에 사회 예측 블록이 덧붙었다)
    cb_before = lab.b[:, cb_w0:cb_out0].copy()
    lab.lesion("cb")
    train_touch(lab, sig_of(0, 1), rounds=2, hit=0.5)
    assert cbo(lab)[b2.CBO_AGE] == 1 and np.array_equal(lab.b[:, cb_w0:cb_out0], cb_before)    # 스위치를 끄면 그때부터 소뇌 상태가 안 움직인다(읽는 자리만 0으로 둔다)


# =====================================================================================================================
# 시험 16: 내가 부딪힌 것
# =====================================================================================================================
def _pain_arm(seed: int, arm: str, **kw):
    """다른 개체 Y에서 "제 명령 뒤에 늘 아픔이 오는 일"을 겪어 소뇌를 키운 뒤, 처음 보는 개체 X에서 한 번 맞는다.
    arm 'self': 제 명령으로 가서 부딪힌 아픔 · 'other': 명령 없이 X가 쳐서 생긴 같은 크기의 아픔."""
    lab = mk(seed, **kw)
    train_touch(lab, sig_of(seed, 1), hit=0.8)
    idle(lab, 10)
    x = sig_of(seed, 2)
    stepf(lab, arm == "self", sig=x)
    stepf(lab, False, sig=x, c=0.9, hit=0.8)
    idle(lab, 6)
    return lab, x


@pytest.mark.parametrize("seed", range(3))
def test16_pain_from_my_own_bump_makes_no_fear_but_the_same_pain_from_another_does(seed):
    me, x = _pain_arm(seed, "self")
    other, x2 = _pain_arm(seed, "other")
    f_me, f_other = fear_of(me, x), fear_of(other, x2)
    v_me, v_other = hp_val(me, x), hp_val(other, x2)
    assert f_me < 0.05 and f_other > 0.15 and f_me < 0.3 * f_other                              # 상대에 대한 두려움(편도체)
    assert v_me > -0.02 and v_other < -0.1 and v_me > 0.3 * v_other                              # 개체 칸의 − 값(해마)
    off, x3 = _pain_arm(seed, "self", brain2_cb_use_pain=0.0)                                    # 대조: 예측된 몫을 안 빼는 유전자면 제가 부딪힌 아픔도 두려움이 된다(소뇌 몫이다)
    assert fear_of(off, x3) > 0.15


def test16_pain_is_predicted_from_the_command_and_the_closeness_ahead():
    lab = mk(0)
    s = sig_of(0, 1)
    train_touch(lab, s, hit=0.8)
    stepf(lab, True, sig=s)
    own = stepf(lab, False, sig=s, c=0.9, hit=0.8)
    stepf(lab, False)
    stepf(lab, False)
    stepf(lab, False, sig=s)
    quiet_cmd = stepf(lab, False, sig=s, c=0.9, hit=0.8)                                         # 같은 개체가 보이던 때에 명령 없이 맞음
    assert own[b2.CBO_P_PAIN] > 0.6 and own[b2.CBO_OTHER_PAIN] < 0.2 and own[b2.CBO_PAIN_EFF] < 0.2
    assert quiet_cmd[b2.CBO_P_PAIN] < 0.2 and quiet_cmd[b2.CBO_OTHER_PAIN] > 0.6 and quiet_cmd[b2.CBO_PAIN_EFF] > 0.6


# =====================================================================================================================
# 뺏김: 남이 만든 닿음과 같은 스텝에 온, 예측 못 한 에너지 줄어듦
# =====================================================================================================================
def _lost_lab(seed: int, **kw):
    lab = mk(seed, **kw)
    lab.gene("am_us")[:, b2.US_PAIN] = 0.0               # 아픔 통로를 닫아 뺏김만 본다(아픔 US · 해마의 아픔 부호 모두 0)
    lab.gene("hp_us")[:, b2.US_PAIN] = 0.0
    train_touch(lab, sig_of(seed, 1), hit=0.8, drop=DROP)    # 제 명령 뒤에 늘 맞음 + 에너지 줄어듦이 온다(예측된 것)
    idle(lab, 10)
    return lab, sig_of(seed, 2)


def _trial(lab: Lab, x, cmd: bool, hit, e: float, touch: bool = False):
    """X를 보다가(명령은 cmd) 맞고(hit) 에너지가 e로 준다. 돌려주는 값: 그 스텝의 소뇌 읽는 자리 · 편도체 읽는 자리 · 이번 일로 늘어난 뺏김 통로 가중치(L1)."""
    w0 = lab.block("am_w")[0].reshape(5, b2.N_Z)[b2.US_LOST].copy()
    stepf(lab, cmd, sig=x)
    o = stepf(lab, False, sig=x, c=0.9, hit=hit, touch=touch, e=e)
    am = lab.block("am_out")[0].copy()
    stepf(lab, False, e=E0, ate=max(E0 - e, 0.0))
    idle(lab, 6)
    w_lost = float(np.abs(lab.block("am_w")[0].reshape(5, b2.N_Z)[b2.US_LOST] - w0).sum())
    return o, am, w_lost


@pytest.mark.parametrize("seed", range(3))
def test_lost_stands_for_unpredicted_drop_with_others_touch_only(seed):
    lab, x = _lost_lab(seed)
    saved, n0 = lab.b.copy(), lab.step_no
    mine, am_mine, w_mine = _trial(lab, x, True, 0.8, E0 - DROP)                                 # 제 명령 값으로 줄고 닿음도 예측된 것
    restore(lab, saved, n0)
    other, am_other, w_other = _trial(lab, x, False, 0.8, E0 - DROP)                             # 남이 쳐서 닿고 에너지가 줄어듦
    restore(lab, saved, n0)
    no_touch, am_nt, w_nt = _trial(lab, x, False, None, E0 - DROP)                               # 닿음 없이 줄어듦
    restore(lab, saved, n0)
    no_drop, am_nd, w_nd = _trial(lab, x, False, 0.8, E0)                                        # 닿음만 있고 줄어들지 않음
    assert mine[b2.CBO_LOST] == 0.0 and am_mine[b2.AO_US0 + b2.US_LOST] == 0.0 and w_mine < 1e-3
    assert other[b2.CBO_LOST] > 0.6 and am_other[b2.AO_US0 + b2.US_LOST] > 0.6 and w_other > 0.1       # 뺏김 US가 서고 편도체의 뺏김 통로가 쓰인다
    assert no_touch[b2.CBO_LOST] == 0.0 and am_nt[b2.AO_US0 + b2.US_LOST] == 0.0 and w_nt < 1e-3
    assert no_drop[b2.CBO_LOST] == 0.0 and am_nd[b2.AO_US0 + b2.US_LOST] == 0.0 and w_nd < 1e-3


@pytest.mark.parametrize("seed", range(2))
def test_lost_reaches_the_hippocampus_individual_slot(seed):
    lab, x = _lost_lab(seed)
    saved, n0 = lab.b.copy(), lab.step_no
    _trial(lab, x, True, 0.8, E0 - DROP)
    v_mine = hp_val(lab, x)
    restore(lab, saved, n0)
    _trial(lab, x, False, 0.8, E0 - DROP)
    v_other = hp_val(lab, x)
    assert v_mine > -0.02 and v_other < -0.1                                                      # 개체 칸의 뺏김 부호(−): 남이 빼앗은 개체에만 쌓인다


def test_lost_can_require_the_hit_pain_and_can_be_closed():
    """brain2_cb_lost_pain > 0이면 맞은 아픔이 따르는 닿음에서만 뺏김이 선다(서로 몸을 밀치는 닿음 + 에너지 줄어듦은 안 읽힌다). lost_min을 크게 하면 뺏김 원천만 꺼진다."""
    lab, x = _lost_lab(0, brain2_cb_lost_pain=0.1)
    saved, n0 = lab.b.copy(), lab.step_no
    bump, am_bump, _ = _trial(lab, x, False, None, E0 - DROP, touch=True)          # 닿음만(맞지 않음) + 예측 못 한 에너지 줄어듦
    restore(lab, saved, n0)
    hit, am_hit, w_hit = _trial(lab, x, False, 0.8, E0 - DROP)                       # 맞음 + 에너지 줄어듦
    assert bump[b2.CBO_OTHER_TOUCH] > 0.9 and bump[b2.CBO_LOST] == 0.0 and am_bump[b2.AO_US0 + b2.US_LOST] == 0.0
    assert hit[b2.CBO_LOST] > 0.6 and am_hit[b2.AO_US0 + b2.US_LOST] > 0.6 and w_hit > 0.1
    lab0, x0 = _lost_lab(0)                                                           # 기본(0)이면 닿음만으로도 선다 — 설계 글 그대로
    bump0, am_bump0, _ = _trial(lab0, x0, False, None, E0 - DROP, touch=True)
    assert bump0[b2.CBO_LOST] > 0.6 and am_bump0[b2.AO_US0 + b2.US_LOST] > 0.6
    closed, x1 = _lost_lab(0, brain2_cb_lost_min=100.0)
    o, am, _ = _trial(closed, x1, False, 0.8, E0 - DROP)
    assert o[b2.CBO_LOST] == 0.0 and am[b2.AO_US0 + b2.US_LOST] == 0.0 and o[b2.CBO_OTHER_TOUCH] > 0.9


def test_lost_unit_is_one_attack_and_counts():
    lab, x = _lost_lab(0)
    _trial(lab, x, False, 0.8, E0 - DROP)
    o = cbo(lab)
    assert o[b2.CBO_N_LOST] >= 1 and o[b2.CBO_N_OTHER] >= o[b2.CBO_N_LOST]


# =====================================================================================================================
# 배움 · 샘 · 비용 · 장부
# =====================================================================================================================
def test_learned_prediction_leaks_by_itself():
    """배운 W가 스텝마다 샌다: 같은 것을 배운 두 개체 가운데 샘이 큰 쪽만, 한참 아무 일도 없던 뒤에 그 일의 예측이 사라진다."""
    pred = {}
    for leak in (0.0, 0.02):
        lab = mk(0, brain2_cb_leak=leak)
        s = sig_of(0, 1)
        train_touch(lab, s)
        for _ in range(400):
            stepf(lab, False)
        stepf(lab, True, sig=s)
        pred[leak] = float(stepf(lab, False, sig=s, c=0.9, touch=True)[b2.CBO_P_TOUCH])
    assert pred[0.0] > 0.6 and pred[0.02] < 0.15


def test_learning_is_paid_for_not_free():
    """배움 값은 K_DW에 더해져 뇌 값(에너지 비용)으로 나간다 — 켠 팔이 끈 팔보다 배움 값이 크다(c_plast > 0)."""
    cost, dws = [], []
    for plast in (0.0, 0.01):
        lab = mk(0, brain2_cost_plast=plast)
        tally = []
        train_touch(lab, sig_of(0, 1), rounds=5, hit=0.8, drop=DROP, tally=tally)       # 같은 일을 같은 차례로(비용은 되먹이지 않는다 — Lab은 에너지를 안 뺀다)
        cost.append(lab.cost_total)
        dws.append(sum(tally))
    assert dws[0] == pytest.approx(dws[1]) and dws[1] > 0.5 and np.isfinite(cost).all()
    assert cost[1] - cost[0] >= 0.01 * dws[1] * 0.999                       # 소뇌의 배움 값 Σ|ΔW|이 K_DW로 들어가 뇌 값에 곱해졌다(다른 부위의 배움도 함께 든다 — 그래서 이상)


def test_nothing_changes_the_other_amyg_paths_when_nothing_is_learned():
    """소뇌가 아직 아무것도 못 배운 처음(예측 0)에는 편도체가 끈 팔과 같은 아픔 US를 읽는다(날것 그대로)."""
    us = []
    for sw in (False, True):
        lab = mk(0, brain2_cb=sw)
        stepf(lab, False, sig=sig_of(0, 1))
        stepf(lab, False, sig=sig_of(0, 1), c=0.9, hit=0.8)
        us.append(float(lab.block("am_out")[0, b2.AO_US0 + b2.US_PAIN]))
    assert us[0] == pytest.approx(us[1])


# =====================================================================================================================
# 끄면 앞 조각 코드와 비트까지 같다 · 세계 짧은 판 · 끊고 이음 · 옛 체크포인트
# =====================================================================================================================
PINNED_REPLAY_300 = "d94b4bf1cdff987fe4a942956b9d2a5c8b91395d7ce135a5a903a8076399a1d1"           # 조각 12가 앞(커밋 703183e 위 HEAD의 코드)으로 같은 세계(small stage4 conflict brain2_replay)를 300스텝 돌린 해시
PINNED_REPLAY_SLEEPY_300 = "e33d94336b3399a1683de7ae095ee3e501ba845d6d7afab6d0fa56f442afaf67"    # 같은 코드 · 잠 문턱을 낮춰 되돌려 틀기가 실제로 돈 세계(느린파 잠 스텝 70)
WORLD_SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def _hash300(**kw) -> str:
    w = World(small("stage4", "conflict", "brain2_replay", **kw))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab["rp_out"][0] + tab["rp_out"][1]
    ng = gtab["rp_par"][0] + gtab["rp_par"][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert not w.s.b2[:, nb:].any()                                    # 뒤에 덧붙은 소뇌 블록은 한 칸도 안 움직였다
    return h.hexdigest()


def test_cb_off_is_bit_identical_to_replay_code():
    assert _hash300() == PINNED_REPLAY_300
    assert _hash300(brain2_cost_plast=0.001, **WORLD_SLEEPY) == PINNED_REPLAY_SLEEPY_300


def test_world_short_run_ledger_and_cb_runs():
    w = World(small("stage4", "conflict", "brain2_cb", brain2_cost_plast=0.001))
    w.run(500)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    tab = b2.block_table(w.cfg)
    a = w.s.alive
    assert w.s.b2[a][:, tab["cb_out"][0] + b2.CBO_AGE].min() >= 1
    ws, wn = tab["cb_w"]
    assert (w.s.b2[a][:, ws:ws + wn] != 0).any(axis=1).mean() >= 0.8    # 산 개체 대부분의 W가 움직였다(고유감각 · 시야의 흐름이 늘 있다 — 이번 스텝에 막 태어난 개체는 아직 0)
    assert w.s.b2[a][:, tab["cb_out"][0] + b2.CBO_DW].max() > 0
    z = World(small("stage4", "conflict", "brain2_replay"))             # 켜지 않으면 소뇌 블록은 한 칸도 안 움직인다
    z.run(150)
    assert not z.s.b2[:, tab["cb_w"][0]:].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    w = World(small("stage4", "conflict", "brain2_cb", **WORLD_SLEEPY))
    w.run(120)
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


def test_version7_checkpoint_loads_filled_and_continues(tmp_path):
    rp = small("stage4", "conflict", "brain2_replay", **WORLD_SLEEPY)               # 버전 7 시절의 켠 세계: 소뇌 꺼짐
    w = World(rp)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb7, ng7 = _make_old(path, w, 7, "cb_w", "cb_use")
    w7, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb7, ng7)
    a = w7.s.alive
    assert np.array_equal(w7.s.b2[:, :nb7], w.s.b2[:, :nb7]) and np.array_equal(w7.s.b2g[:, :ng7], w.s.b2g[:, :ng7])
    assert not w7.s.b2[:, nb7:].any()                                  # 새 상태 블록은 0
    d = b2.gene_defaults(w7.cfg, False)
    assert (w7.s.b2g[a, ng7:] == d[ng7:]).all()                        # 새 유전자 블록은 넘어온 개체의 기본값
    w8, meta8 = ckpt.load(ref)
    assert meta8["b2_filled_from"] is None
    w7.run(120)
    w8.run(120)                                                        # 꺼져 있으면 이어 돈 행동이 버전 8 줄에서 이어 돈 것과 같다
    for name in w7.state_arrays():
        if name == "b2":
            assert np.array_equal(w7.s.b2[:, :nb7], w8.s.b2[:, :nb7])
        elif name == "b2g":
            assert np.array_equal(w7.s.b2g[:, :ng7], w8.s.b2g[:, :ng7])
        else:
            assert np.array_equal(getattr(w7.s, name), getattr(w8.s, name)), name
    assert rel_residual(w7) < 1e-9
    on_cfg = small("stage4", "conflict", "brain2_cb", brain2_cb_use_pain=0.6, brain2_cb_use_touch=0.3, **WORLD_SLEEPY)
    on, _ = ckpt.load(path, cfg=on_cfg)                                # 같은 체크포인트에서 소뇌를 켠다 — 새 유전자는 분기한 설정의 처음 값
    assert on.s.b2_l[b2.L_SW_CB] == 1
    gt = b2.block_table(on.cfg, genes=True)
    assert np.allclose(on.s.b2g[on.s.alive, gt["cb_use"][0]], 0.6) and np.allclose(on.s.b2g[on.s.alive, gt["cb_use"][0] + 1], 0.3)
    on.run(150)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_older_checkpoints_still_load(tmp_path):
    w = World(small("stage4", "conflict", "brain2"))                   # 버전 3 시절의 켠 세계
    w.run(100)
    path = ckpt.save(w, tmp_path / "ck")
    _make_old(path, w, 3, "am_w", "am_us")
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_cb"))      # 버전 3 줄에서 소뇌까지 켠다
    on.run(100)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(small("stage4", "conflict", "brain2_cb"))
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)
