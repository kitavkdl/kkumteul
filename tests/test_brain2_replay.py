"""뇌 2.0 "나" 단계 조각 11 시험 — 되돌려 틀기(잠). 설계 9 · 11절 시험 9.

뇌만 떼어 Lab으로 돌린다(세계 없이 각본으로 겪은 일 · 잠을 넣는다). 판정선은 잰 값을 보고 느슨하게 잡았다(구현 계획 "조각 11을 지으며 정해진 것"에 잰 값). 씨앗 여럿.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain2_replay.py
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
from kkumteul.config import ACT_ATTACK, ACT_THRUST, ACT_TURN, NM_OXT  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEEDS = range(4)
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
HIPP = dict(AMYG, brain2_hipp=True)
RP = dict(HIPP, brain2_replay=True)
SEC = 3                      # 개체를 보이는 방위 칸
CLOSE = 0.8                  # 그 개체의 가까움
OXT = b2.BI_NM0 + NM_OXT
WAIT = 500                   # 겪은 일 뒤 기다리는 스텝(사건 칸 세기의 샘 시간 상수 60 — 칸이 새어 없어질 만큼)


def mk(seed: int, n: int = 1, **kw) -> Lab:
    lab = Lab(n=n, seed=seed, **{**RP, **kw})
    lab.body[:, OXT] = 1.0
    return lab


def sig(seed: int) -> np.ndarray:
    return np.random.default_rng(1000 + seed).normal(0.0, 0.5, 8)


def rp(lab: Lab, i: int = 0) -> np.ndarray:
    return lab.block("rp_out")[i]


def show(lab: Lab, s) -> None:
    lab.clear_sens()
    lab.see(0, SEC, CLOSE, s)


def put_to_sleep(lab: Lab) -> None:
    lab.block("sleep")[:, b2.SL_S] = 0.95
    lab.block("sleep")[:, b2.SL_ASLEEP] = 1.0


def slots(lab: Lab, i: int = 0) -> np.ndarray:
    return lab.block("hp_ev")[i].reshape(b2.N_HEV, b2.HEV_W)


def live_through_a_hit(lab: Lab, s) -> None:
    """낯익은 개체를 한동안 보다가 한 번 맞는다(몸의 통증 0.8 — 보상 r_p가 음수로 선다)."""
    for _ in range(12):
        show(lab, s)
        lab.step()
    show(lab, s)
    lab.hit(0, SEC, 1.0)
    lab.body[:, b2.BI_PAIN] = 0.8
    lab.step()
    lab.body[:, b2.BI_PAIN] = 0.0


# =====================================================================================================================
# 틀: 배치 · 버전 · 설정 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21)
    assert b2.SWITCHES[-14:-10] == ("hipp", "sc", "replay", "replay_rem") and len(b2.SWITCHES) == 24 and b2.SWITCHES[-10:-8] == ("cb", "soc")
    assert b2.L_SW_REPLAY == b2.L_SW0 + 12 and b2.L_SW_REPLAY_REM == b2.L_SW0 + 13 and b2.L_K0 == b2.L_SW0 + 24
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-34:-32] == ["rp_credit", "rp_out"] and names[-35] == "sc_out"                                  # 새 상태 블록은 끝에만
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-15] == "rp_par" and gnames[-16] == "sc_orient"
    assert rngmod.S_B2_EXPAND == 48 and rngmod.S_BUSH == 49                                              # 이 조각은 난수를 안 쓴다 — 용도 번호 그대로
    cfg = Lab(n=1, **RP).cfg
    assert len(b2._BQ) == len(b2.pack_brain_params(cfg))
    tab = b2.block_table(cfg)
    assert tab["rp_credit"][1] == b2.N_HEV and tab["rp_out"][1] == b2.N_RPO == 12
    assert b2.block_table(cfg, genes=True)["rp_par"][1] == 2


def test_replay_needs_hipp_sleep_and_preset():
    with pytest.raises(ValueError, match="brain2_replay"):
        small("stage4", "conflict", "brain2_amyg", brain2_replay=True)                  # 해마가 없다
    with pytest.raises(ValueError, match="brain2_replay"):
        small("stage4", "conflict", "brain2_hipp", brain2_replay=True, brain2_sleep=False)    # 잠이 없다
    with pytest.raises(ValueError, match="brain2_replay_rem"):
        small("stage4", "conflict", "brain2_sc", brain2_replay_rem=True)               # 되돌려 틀기가 꺼져 있다
    with pytest.raises(ValueError, match="brain2_replay"):
        small("stage4", "conflict", "brain2_sc", brain2_replay=True, brain2_replay_drain=1.5)
    c = small("stage4", "conflict", "brain2_replay")
    assert c.brain2_replay and c.brain2_sc and c.brain2_hipp and c.brain2_sleep and not c.brain2_replay_rem
    assert not small("stage4", "conflict", "brain2_sc").brain2_replay


def test_default_genes_follow_config():
    lab = mk(0, brain2_replay_alpha_c=0.07, brain2_replay_alpha_g=0.4)
    assert lab.gene("rp_par")[0, b2.RPP_ALPHA_C] == pytest.approx(0.07) and lab.gene("rp_par")[0, b2.RPP_ALPHA_G] == pytest.approx(0.4)
    lab0 = Lab(n=1, **RP)
    assert lab0.gene("rp_par")[0, 0] < lab0.cfg.brain2_critic_alpha        # 깬 때보다 작다


@pytest.mark.parametrize("sw", [False, True])
def test_off_means_untouched(sw):
    """스위치가 꺼지면 잠들어 사건 칸이 있어도 되돌려 틀기 블록이 한 칸도 안 움직인다(켜져 있어도 깨어 있으면 한 칸도 안 움직인다)."""
    lab = mk(0, brain2_replay=sw)
    live_through_a_hit(lab, sig(0))
    lab.lesion("sleep")                                                      # 깨어 있다(잠 스위치 병변)
    for _ in range(40):
        lab.clear_sens()
        lab.step()
    assert not lab.block("rp_credit").any() and not lab.block("rp_out").any()


def test_replay_awake_is_bit_identical_to_off():
    """켜 두어도 잠이 없으면(느린파가 없으면) 모든 상태가 끈 것과 비트까지 같다 — 되돌려 틀기는 잠에서만 일한다."""
    labs = [mk(1, brain2_replay=sw) for sw in (False, True)]
    for lab in labs:
        live_through_a_hit(lab, sig(1))
        lab.lesion("sleep")
        for _ in range(60):
            lab.clear_sens()
            lab.step()
    assert np.array_equal(labs[0].b, labs[1].b) and np.array_equal(labs[0].g, labs[1].g)
    assert labs[0].cost_total == labs[1].cost_total


# =====================================================================================================================
# 시험 9 — 한 번 겪은 일을 칸이 새어 없어질 만큼 기다린 뒤에 물으면
# =====================================================================================================================
def experience_and_wait(seed: int, arm: str, wait: int = WAIT, **kw) -> dict:
    """같은 각본(낯익은 개체를 보다가 한 번 맞는다)을 겪고 wait 스텝을 기다린다. arm: "sleep"(잔다 + 되돌려 틀기) · "block"(잠을 막는다 — 잠 스위치 병변) ·
    "off"(잔다 · 되돌려 틀기만 끈다 — 스위치 병변). 돌려주는 값: 겪은 상태(맞기 바로 앞 스텝의 x̂)에서의 비평가 값 · 문의 NoGo − Go 이동 · 단서를 다시 보였을 때 두려움."""
    lab = mk(seed, brain2_hipp_ev_tau=60.0, **kw)
    s = sig(seed)
    for _ in range(12):
        show(lab, s)
        lab.step()
    show(lab, s)
    lab.step()
    x_cue = lab.block("x")[0].copy()                                   # 맞은 스텝에 사건 칸이 담는 x̂ = 앞 스텝의 것
    nc, nx = int(lab.L[b2.L_NC]), int(lab.L[b2.L_NX])
    go0 = lab.block("go")[0].copy().reshape(nc, nx)
    nogo0 = lab.block("nogo")[0].copy().reshape(nc, nx)
    show(lab, s)
    lab.hit(0, SEC, 1.0)
    lab.body[:, b2.BI_PAIN] = 0.8
    lab.step()
    lab.body[:, b2.BI_PAIN] = 0.0
    row = slots(lab)[slots(lab)[:, b2.HEV_STR].argmax()]
    assert lab.block("hp_out")[0, b2.HO_WROTE] == 1.0 and row[b2.HEV_PAIN] > 0.5          # 한 번에 사건 칸에 쓰였다
    chs = [int(c) - 1 for c in row[b2.HEV_CH:b2.HEV_CH + b2.N_HEV_CH] if c > 0]
    if arm == "block":
        lab.lesion("sleep")
    elif arm == "off":
        lab.lesion("replay")
    if arm != "block":
        put_to_sleep(lab)
    for _ in range(wait):
        lab.clear_sens()
        lab.step()
    sl = slots(lab)
    gone = not ((sl[:, b2.HEV_PAIN] > 0.5) & (sl[:, b2.HEV_STR] > b2.HP_STR_MIN)).any()   # 겪은 일의 칸이 새어 없어졌다
    v = float(lab.block("v_w")[0][:nx] @ x_cue)
    go, nogo = lab.block("go")[0].reshape(nc, nx), lab.block("nogo")[0].reshape(nc, nx)
    shift = max(float(x_cue @ ((nogo - go)[c] - (nogo0 - go0)[c])) for c in chs)
    saved, n0 = lab.b.copy(), lab.step_no                                # 단서를 다시 보였을 때 두려움(상태는 되돌린다)
    for _ in range(2):
        show(lab, s)
        lab.step()
    fear = float(lab.block("am_out")[0, b2.AO_FEAR])
    lab.b[...] = saved
    lab.step_no = n0
    return dict(v=v, shift=shift, fear=fear, gone=gone, n=float(rp(lab)[b2.RPO_N]), slow=float(rp(lab)[b2.RPO_STEPS]))


@pytest.mark.parametrize("seed", SEEDS)
def test9_sleep_keeps_what_was_lived_once(seed):
    sl = experience_and_wait(seed, "sleep")
    blk = experience_and_wait(seed, "block")
    off = experience_and_wait(seed, "off")
    print("시험 9 씨앗", seed, "V(잔/막은/끈)", round(sl["v"], 3), round(blk["v"], 3), round(off["v"], 3),
          "문 이동", round(sl["shift"], 3), round(blk["shift"], 3), round(off["shift"], 3),
          "두려움", round(sl["fear"], 3), round(blk["fear"], 3), round(off["fear"], 3), "튼 횟수", sl["n"])
    assert sl["gone"] and blk["gone"] and off["gone"]                                    # 물을 때 해마 칸에는 그 일이 없다
    assert sl["n"] >= 20 and blk["n"] == 0 and off["n"] == 0 and sl["slow"] >= 40        # 잔 개체만 되돌려 틀었다
    # ① 잔 개체는 비평가에 남아 있다(목표 −1 — 값은 − 쪽) ② 잠을 막은 개체 ③ 되돌려 틀기만 끈 개체는 남은 몫이 준다
    assert -sl["v"] > 0.35 and -blk["v"] < 0.2 and -off["v"] < 0.2
    assert sl["v"] < 3.0 * blk["v"] and sl["v"] < 3.0 * off["v"]                         # 음수라서 "잔 쪽이 3배 이상 더 −"
    assert sl["shift"] > 1.5 * max(blk["shift"], off["shift"], 1e-6)   # 문도 마찬가지(NoGo가 Go보다 더 오른 몫 — 깬 때 한 번에 배운 몫 위에 더 얹힌다)
    # ④ 편도체로 배운 두려움은 잠과 무관하게 남는다(대조)
    assert min(sl["fear"], blk["fear"], off["fear"]) > 0.2
    assert max(sl["fear"], blk["fear"], off["fear"]) - min(sl["fear"], blk["fear"], off["fear"]) < 0.05


def test9_replayed_slot_loses_strength():
    """튼 칸은 세기가 준다(해마 → 겉질). 세기의 샘이 거의 없게(ev_tau 크게) 두고 한 번 튼 칸의 세기가 (1 − drain)배가 된다."""
    lab = mk(2, brain2_hipp_ev_tau=1e6, brain2_replay_drain=0.1)
    live_through_a_hit(lab, sig(2))
    put_to_sleep(lab)
    seen = 0
    for _ in range(60):
        before_all = slots(lab)[:, b2.HEV_STR].copy()
        lab.clear_sens()
        lab.step()
        if rp(lab)[b2.RPO_SLOT] > 0:
            e = int(rp(lab)[b2.RPO_SLOT]) - 1
            before = float(before_all[e])
            assert rp(lab)[b2.RPO_STR] == pytest.approx(before, rel=1e-3)                       # 틀기 전 세기
            after = float(slots(lab)[e, b2.HEV_STR])
            assert after == pytest.approx(0.9 * before, rel=2e-3) or after == 0.0
            seen += 1
    assert seen >= 10 and rp(lab)[b2.RPO_DRAIN] > 0.5


def fill_slots(lab: Lab, strengths, rewards, pains=None, seed: int = 0) -> None:
    """사건 칸 몇 개를 손으로 채운다(x̂ 조각은 칸마다 다른 12칸)."""
    ev = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)
    nx = int(lab.L[b2.L_NX])
    rng = np.random.default_rng(seed)
    for e, (st, r) in enumerate(zip(strengths, rewards)):
        ev[e, b2.HEV_STR] = st
        ev[e, b2.HEV_R] = r
        ev[e, b2.HEV_PAIN] = 0.0 if pains is None else pains[e]
        for q in range(b2.N_HEV_X):
            ev[e, b2.HEV_X + q] = 1 + int(rng.integers(0, nx))
            ev[e, b2.HEV_XV + q] = 0.1
        ev[e, b2.HEV_CH] = 1 + b2.CH_STRIKE
    start = b2.block_table(lab.cfg)["hp_ev"][0]
    lab.b[0, start:start + ev.size] = ev.reshape(-1)


def pick_counts(seed: int, strengths, rewards, steps: int = 400, **kw) -> np.ndarray:
    """사건 칸 몇 개를 손으로 채우고(쓰기 문턱을 높여 새로 안 쓰이게) 잠을 붙들어 둔 채 어느 칸이 몇 번 골라지는지 센다."""
    lab = mk(seed, brain2_hipp_theta=99.0, brain2_hipp_ev_tau=1e9, brain2_replay_drain=0.0, **kw)
    fill_slots(lab, strengths, rewards, seed=seed)
    cnt = np.zeros(b2.N_HEV)
    for _ in range(steps):
        put_to_sleep(lab)
        lab.clear_sens()
        lab.step()
        if rp(lab)[b2.RPO_SLOT] > 0:
            cnt[int(rp(lab)[b2.RPO_SLOT]) - 1] += 1
    return cnt


@pytest.mark.parametrize("seed", [0, 1])
def test9_choice_is_proportional_to_strength_times_value_over_all_slots(seed):
    cnt = pick_counts(seed, [0.8, 0.4, 0.2, 0.9, 0.0], [-1.0, -1.0, 0.5, 0.0, -1.0])
    assert cnt[3] == 0 and cnt[4] == 0                                   # 값 0 · 빈 칸은 안 튼다
    w = np.array([0.8 * 1.0, 0.4 * 1.0, 0.2 * 0.5])
    got = cnt[:3] / cnt[:3].sum()
    assert cnt.sum() >= 250 and np.abs(got - w / w.sum()).max() < 0.03   # 세기 × |값|에 비례하고 새 칸 · 옛 칸 모두 돈다(가장 약한 칸도 여러 번)
    assert cnt[2] >= 10


def test9_value_uses_pain_when_reward_is_silent():
    """값 = min(보상, −아픔): 보상이 0이어도 아픔이 있는 칸은 튼다 · 먹이(+보상)만 있는 칸도 튼다."""
    lab = mk(0, brain2_hipp_theta=99.0, brain2_hipp_ev_tau=1e9, brain2_replay_drain=0.0)
    fill_slots(lab, [0.8, 0.8], [0.0, 0.7], pains=[0.9, 0.0])
    seen = {}
    for _ in range(40):
        put_to_sleep(lab)
        lab.clear_sens()
        lab.step()
        if rp(lab)[b2.RPO_SLOT] > 0:
            seen[int(rp(lab)[b2.RPO_SLOT]) - 1] = float(rp(lab)[b2.RPO_VAL])
    assert seen[0] == pytest.approx(-0.9) and seen[1] == pytest.approx(0.7)


def test9_rem_with_no_memory_only_counts():
    """아팠던 사건이 없으면 REM 스위치는 REM 스텝 수만 센다(켜지 않으면 안 센다) · 비평가 · 문 · 편도체는 안 바뀐다. 아팠던 사건이 있을 때는 test_brain2_blur.py."""
    outs = []
    for rem in (False, True):
        lab = mk(0, brain2_replay_rem=rem, brain2_hipp_theta=99.0)
        for _ in range(60):
            put_to_sleep(lab)
            lab.clear_sens()
            lab.step()
        outs.append(lab)
    assert rp(outs[0])[b2.RPO_REM] == 0 and rp(outs[1])[b2.RPO_REM] > 5 and rp(outs[1])[b2.RPO_N] == 0
    for name in ("v_w", "go", "nogo", "am_w", "am_e"):
        assert np.array_equal(outs[0].block(name), outs[1].block(name)), name


def test9_nothing_to_replay_and_critic_lesion():
    lab = mk(0, brain2_hipp_theta=99.0)
    for _ in range(40):
        put_to_sleep(lab)
        lab.clear_sens()
        lab.step()
    assert rp(lab)[b2.RPO_N] == 0 and rp(lab)[b2.RPO_STEPS] > 20 and rp(lab)[b2.RPO_IDLE] == rp(lab)[b2.RPO_STEPS]
    lab2 = mk(0, brain2_hipp_ev_tau=60.0)
    lab2.lesion("critic")                                                  # 비평가가 없으면 틀 곳이 없다
    live_through_a_hit(lab2, sig(0))
    for _ in range(30):
        put_to_sleep(lab2)
        lab2.clear_sens()
        lab2.step()
    assert rp(lab2)[b2.RPO_N] == 0


# =====================================================================================================================
# 자는 동안 운동 명령 0
# =====================================================================================================================
@pytest.mark.parametrize("sw", [True, False])
def test_sleeping_closes_motor_channels_only_when_replay_is_on(sw):
    lab = mk(0, brain2_replay=sw)
    lab.u_fixed = np.full((1, lab.cfg.n_out), 0.8, dtype=np.float32)
    acts = []
    for _ in range(12):
        put_to_sleep(lab)
        lab.clear_sens()
        acts.append(lab.step()[0].copy())
        assert lab.block("sleep")[0, b2.SL_ASLEEP] == 1.0
    moving = np.abs(np.array(acts)[:, [ACT_THRUST, ACT_TURN, ACT_ATTACK]]).max()
    assert (moving == 0.0) == sw


def test_awake_motor_channels_are_open_with_replay_on():
    lab = mk(0)
    lab.u_fixed = np.full((1, lab.cfg.n_out), 0.8, dtype=np.float32)       # 깨어 있으면 명령이 나간다(되돌려 틀기가 켜져 있어도)
    lab.lesion("sleep")
    got = np.abs(np.array([lab.step()[0, [ACT_THRUST, ACT_TURN, ACT_ATTACK]] for _ in range(6)])).max()
    assert got > 0.01


def test_replay_learning_is_paid_for_not_free():
    """배움 값은 K_DW에 더해져 뇌 값(에너지 비용)으로 나간다 — 켠 팔이 끈 팔보다 배움 값이 크다(c_plast > 0) · 에너지가 생기지 않는다."""
    costs = []
    for sw in (False, True):
        lab = mk(0, brain2_replay=sw, brain2_cost_plast=0.01, brain2_hipp_ev_tau=60.0)
        live_through_a_hit(lab, sig(0))
        c0 = lab.cost_total
        for _ in range(80):
            put_to_sleep(lab)
            lab.clear_sens()
            lab.step()
        costs.append(lab.cost_total - c0)
    assert costs[1] > costs[0] + 0.01 and np.isfinite(costs).all()


# =====================================================================================================================
# 끄면 앞 조각 코드와 비트까지 같다 · 세계 짧은 판 · 끊고 이음 · 옛 체크포인트
# =====================================================================================================================
PINNED_AMYG_300 = "fe36b1dd1c4511da9187b114e1d896af6415525b425530770677f7f7a27f48c2"    # 조각 9 · 10 시험과 같은 값
PINNED_HIPP_300 = "192c5944fd6fb0c9e6c9cc1b249962708075b0faa43b1f41739958cbfcc03712"
PINNED_SC_300 = "95bcd3e565ee37098adb1eb43d4cf7894c747075dd587b8d2d51b65458d1a293"      # 조각 11 앞(상구까지 — 커밋 d090fc6의 코드)으로 같은 세계(small stage4 conflict brain2_sc)를 300스텝 돌린 해시


def _hash300(preset: str, last_state: str, last_gene: str) -> str:
    w = World(small("stage4", "conflict", preset))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab[last_state][0] + tab[last_state][1]
    ng = gtab[last_gene][0] + gtab[last_gene][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert not w.s.b2[:, nb:].any()                                    # 뒤에 덧붙은 블록은 한 칸도 안 움직였다
    return h.hexdigest()


def test_replay_off_is_bit_identical_to_sc_hipp_and_amyg_only_code():
    assert _hash300("brain2_amyg", "am_out", "am_out") == PINNED_AMYG_300
    assert _hash300("brain2_hipp", "hp_out", "hp_out") == PINNED_HIPP_300
    assert _hash300("brain2_sc", "sc_out", "sc_orient") == PINNED_SC_300


WORLD_SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def test_world_short_run_ledger_and_replay_runs():
    w = World(small("stage4", "conflict", "brain2_replay", brain2_cost_plast=0.001, **WORLD_SLEEPY))
    w.run(500)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    tab = b2.block_table(w.cfg)
    ro = tab["rp_out"][0]
    a = w.s.alive
    assert w.s.b2[a][:, ro + b2.RPO_STEPS].sum() > 0, "한 마리도 느린파 잠을 안 잤다(시험의 설정이 잠을 못 부른다)"
    z = World(small("stage4", "conflict", "brain2_sc"))                # 켜지 않으면 되돌려 틀기 블록은 한 칸도 안 움직인다
    z.run(150)
    assert not z.s.b2[:, tab["rp_credit"][0]:].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    w = World(small("stage4", "conflict", "brain2_replay", **WORLD_SLEEPY))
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


def test_version6_checkpoint_loads_filled_and_continues(tmp_path):
    sc = small("stage4", "conflict", "brain2_sc", brain2_hipp_oxt_floor=0.3)         # 버전 6 시절의 켠 세계: 되돌려 틀기 꺼짐
    w = World(sc)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb6, ng6 = _make_old(path, w, 6, "rp_credit", "rp_par")
    w6, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb6, ng6)
    a = w6.s.alive
    assert np.array_equal(w6.s.b2[:, :nb6], w.s.b2[:, :nb6]) and np.array_equal(w6.s.b2g[:, :ng6], w.s.b2g[:, :ng6])
    assert not w6.s.b2[:, nb6:].any()                                  # 새 상태 블록은 0
    d = b2.gene_defaults(w6.cfg, False)
    assert (w6.s.b2g[a, ng6:] == d[ng6:]).all()                        # 새 유전자 블록은 넘어온 개체의 기본값
    w7, meta7 = ckpt.load(ref)
    assert meta7["b2_filled_from"] is None
    w6.run(120)
    w7.run(120)                                                        # 꺼져 있으면 이어 돈 행동이 버전 7 줄에서 이어 돈 것과 같다
    for name in w6.state_arrays():
        if name == "b2":
            assert np.array_equal(w6.s.b2[:, :nb6], w7.s.b2[:, :nb6])
        elif name == "b2g":
            assert np.array_equal(w6.s.b2g[:, :ng6], w7.s.b2g[:, :ng6])
        else:
            assert np.array_equal(getattr(w6.s, name), getattr(w7.s, name)), name
    assert rel_residual(w6) < 1e-9
    on_cfg = small("stage4", "conflict", "brain2_replay", brain2_replay_alpha_c=0.07, brain2_replay_alpha_g=0.4, **WORLD_SLEEPY)
    on, _ = ckpt.load(path, cfg=on_cfg)                                # 같은 체크포인트에서 되돌려 틀기를 켠다 — 새 유전자는 분기한 설정의 처음 값
    assert on.s.b2_l[b2.L_SW_REPLAY] == 1
    gt = b2.block_table(on.cfg, genes=True)
    assert np.allclose(on.s.b2g[on.s.alive, gt["rp_par"][0]], 0.07) and np.allclose(on.s.b2g[on.s.alive, gt["rp_par"][0] + 1], 0.4)
    on.run(150)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_older_checkpoints_still_load(tmp_path):
    w = World(small("stage4", "conflict", "brain2"))                   # 버전 3 시절의 켠 세계
    w.run(100)
    path = ckpt.save(w, tmp_path / "ck")
    _make_old(path, w, 3, "am_w", "am_us")
    w3, meta = ckpt.load(path)
    assert meta["b2_filled_from"] is not None
    w3.run(60)
    assert rel_residual(w3) < 1e-9
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_replay"))      # 버전 3 줄에서 되돌려 틀기까지 켠다
    on.run(100)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(small("stage4", "conflict", "brain2_replay"))
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)


def test_replay_n_plays_more_slots_per_slow_wave_step():
    """brain2_replay_n: 느린파 잠 한 스텝에 그만큼 튼다(같은 각본 · 같은 스텝 수에서 튼 횟수가 n = 1보다 많고 스텝당 n을 안 넘는다). n = 1은 기본값이라 옛 꼴."""
    out = {}
    for n in (1, 4):
        lab = mk(2, brain2_hipp_ev_tau=1e6, brain2_replay_drain=0.1, brain2_replay_n=n)
        live_through_a_hit(lab, sig(2))
        put_to_sleep(lab)
        for _ in range(30):
            lab.clear_sens()
            lab.step()
        out[n] = (float(rp(lab)[b2.RPO_N]), float(rp(lab)[b2.RPO_STEPS]))
    assert out[1][1] == out[4][1] > 0
    assert out[1][0] <= out[1][1] and out[1][0] < out[4][0] <= 4 * out[4][1]


def test_replay_pe_weights_surprise():
    """brain2_replay_pe: 값 크기가 같은 두 칸 가운데 비평가가 이미 맞히는 칸보다 못 맞히는 칸을 더 자주 튼다. 0이면 반반(옛 꼴)."""
    out = {}
    for pe in (0.0, 4.0):
        lab = mk(3, brain2_hipp_theta=99.0, brain2_hipp_ev_tau=1e9, brain2_replay_drain=0.0, brain2_replay_alpha_c=0.0, brain2_replay_pe=pe)
        fill_slots(lab, [1.0, 1.0], [1.0, 1.0], seed=3)
        ev = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)
        codes = [int(c) - 1 for c in ev[0, b2.HEV_X:b2.HEV_X + b2.N_HEV_X]]
        other = {int(c) - 1 for c in ev[1, b2.HEV_X:b2.HEV_X + b2.N_HEV_X]}
        v0 = b2.block_table(lab.cfg)["v_w"][0]
        for c in codes:                                              # 칸 0의 값 1.0을 비평가가 이미 맞히게: V(x̂₀) = 1(칸 1과 겹치지 않는 자리에만 싣는다)
            lab.b[0, v0 + c] = 0.0
        free = [c for c in codes if c not in other]
        lab.b[0, v0 + free[0]] = 1.0 / (0.1 * codes.count(free[0]))
        cnt = [0, 0]
        for _ in range(80):
            put_to_sleep(lab)
            lab.clear_sens()
            lab.step()
            e = int(rp(lab)[b2.RPO_SLOT]) - 1
            if 0 <= e < 2:
                cnt[e] += 1
        out[pe] = cnt
    assert abs(out[0.0][0] - out[0.0][1]) <= 2 and out[4.0][1] > 2 * out[4.0][0] > 0
