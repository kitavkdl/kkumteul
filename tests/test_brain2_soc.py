"""뇌 2.0 "나" 단계 조각 13 시험 — 사회 예측(남의 다음을 예측 · 기대 위반). 설계 8.4 · 11절 시험 19.

뇌만 떼어 Lab으로 돌린다(세계 없이 각본으로 이웃의 위치 · 표정을 정해 보인다). 판정선은 잰 값을 보고 느슨하게 잡았다(구현 계획 "조각 13을 지으며 정해진 것"에 잰 값). 씨앗 여럿.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain2_soc.py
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
from kkumteul.config import NM_NA  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEEDS = range(4)
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
SOC = dict(AMYG, brain2_soc=True)
C = 0.6                       # 이웃의 가까움(각본)
SWAY = [3, 4]                 # 이웃 ㄱ: 방위 칸 3 · 4를 오간다
PA, PB = [3, 5], [3, 3, 5, 5]  # 개체 가리기: A는 3 · 5를 번갈아 / B는 3 · 3 · 5 · 5 — 같은 자리 · 같은 직전 움직임에서 다음이 다르다
SOO = b2.SOO_VIOL


def mk(seed: int, **kw) -> Lab:
    return Lab(n=1, seed=seed, **{**SOC, **kw})


def sig_of(seed: int, k: int) -> np.ndarray:
    """k = 1: 이웃 A의 서명 · k = 2: 이웃 B의 서명(A의 서명을 뒤집은 것 — 서명 부호가 겹치지 않는 가장 먼 무늬)."""
    y = np.random.default_rng(100 * seed + 1).normal(0.0, 0.5, 8)
    return y if k == 1 else -y


def so(lab: Lab) -> np.ndarray:
    return lab.block("soc_out")[0].copy()


def stepx(lab: Lab, sector, c: float = C, sig=None, face: float = 0.0, noise: float = 0.0, rng=None) -> np.ndarray:
    """한 스텝: 이웃을 방위 칸 sector · 가까움 c · 서명 sig · 표정(통증 색) face로 보이고(sector가 None이면 아무도 안 보임) 읽는 자리를 돌려준다."""
    lab.clear_sens()
    if sector is not None:
        s = np.asarray(sig, dtype=np.float64)
        if noise > 0.0:
            s = s + noise * rng.standard_normal(8)
        lab.see(0, sector, c, s, face)
    lab.step()
    return so(lab)


def run_pat(lab: Lab, pat, sig, n: int, **kw) -> np.ndarray:
    return np.array([stepx(lab, pat[t % len(pat)], sig=sig, **kw) for t in range(n)])


def restore(lab: Lab, saved) -> None:
    lab.b[...] = saved[0]
    lab.step_no = saved[1]


def snap(lab: Lab):
    return lab.b.copy(), lab.step_no


def gap(lab: Lab, n: int = 2) -> None:
    for _ in range(n):
        stepx(lab, None)


# =====================================================================================================================
# 틀: 배치 · 버전 · 설정 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.MAX_BLOCKS == 112
    assert b2.SWITCHES[-9] == "soc" and b2.SWITCHES[-10] == "cb" and len(b2.SWITCHES) == 24
    assert b2.L_SW_SOC == b2.L_SW0 + 15 and b2.L_K0 == b2.L_SW0 + 24
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-25:-18] == ["soc_w", "soc_z", "soc_zs", "soc_yhat", "soc_rs", "soc_prev", "soc_out"] and names[-26] == "cb_out"       # 새 상태 블록은 끝에만
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-13:-11] == ["soc_out", "soc_assoc"] and gnames[-14] == "cb_use"
    assert rngmod.S_B2_EXPAND == 48 and rngmod.S_BUSH == 49                                                  # 이 조각은 난수를 안 쓴다 — 용도 번호 그대로
    cfg = Lab(n=1, **SOC).cfg
    assert len(b2._BQ) == len(b2.pack_brain_params(cfg))
    tab = b2.block_table(cfg)
    assert tab["soc_w"][1] == b2.N_SOCG * b2.N_SOCY == 192 * 6 and tab["soc_z"][1] == b2.N_SOCG and tab["soc_zs"][1] == b2.N_ZS
    assert tab["soc_yhat"][1] == tab["soc_rs"][1] == b2.N_SOCY and tab["soc_out"][1] == b2.N_SOO == 24 and tab["soc_prev"][1] == 5
    per_agent = sum(n for k, (_, n) in tab.items() if k.startswith("soc_"))
    assert per_agent == 1545                                                                                  # 개체당 늘어난 칸(설계 어림 1,500)
    gt = b2.block_table(cfg, genes=True)
    assert gt["soc_out"][1] == b2.N_CH and gt["soc_assoc"][1] == 1


def test_soc_needs_amyg_and_preset():
    with pytest.raises(ValueError, match="brain2_soc"):
        small("stage4", "conflict", "brain2", brain2_soc=True)                       # 편도체가 없다
    with pytest.raises(ValueError, match="brain2_soc_fan"):
        small("stage4", "conflict", "brain2_cb", brain2_soc=True, brain2_soc_fan=14)
    with pytest.raises(ValueError, match="brain2_soc_fan"):
        small("stage4", "conflict", "brain2_cb", brain2_soc=True, brain2_soc_fan_sig=25)
    with pytest.raises(ValueError, match="brain2_soc"):
        small("stage4", "conflict", "brain2_cb", brain2_soc=True, brain2_soc_eta=1.5)
    c = small("stage4", "conflict", "brain2_soc")
    assert c.brain2_soc and c.brain2_cb and c.brain2_replay and c.brain2_amyg and c.brain2_sc
    assert not small("stage4", "conflict", "brain2_cb").brain2_soc


def test_default_genes_follow_config():
    lab = mk(0, brain2_soc_out_strike=-0.7, brain2_soc_out_fwd=0.4, brain2_soc_assoc=0.3)
    go = lab.gene("soc_out")[0]
    assert go[b2.CH_STRIKE] == pytest.approx(-0.7) and go[b2.CH_FWD] == pytest.approx(0.4)
    assert np.count_nonzero(go) == 2                                                  # 다른 통로는 0
    assert lab.gene("soc_assoc")[0, 0] == pytest.approx(0.3)
    d = mk(0)
    assert not d.gene("soc_out").any() and d.gene("soc_assoc")[0, 0] == 0.0           # 처음 값 0 — 남이 평소와 달라도 무심


def test_off_means_untouched():
    """스위치가 꺼지면 이웃이 아무리 움직여도 사회 예측 블록이 한 칸도 안 움직인다."""
    lab = mk(0, brain2_soc=False)
    run_pat(lab, SWAY, sig_of(0, 1), 40)
    tab = b2.block_table(lab.cfg)
    assert not lab.b[:, tab["soc_w"][0]:].any()


# =====================================================================================================================
# 시험 19: 평소와 다른 이웃
# =====================================================================================================================
def measure19(seed: int, **kw) -> dict:
    """이웃 A가 방위 칸 3 · 4를 오가는 꼴(ㄱ)을 60스텝 겪은 뒤: 같은 꼴이 이어질 때 / 갑자기 달라질 때(가까움 0.9 · 방위 칸 6으로 건너뜀) / 낯선 개체의 첫 스텝들의 기대 위반."""
    lab = mk(seed, **kw)
    a = sig_of(seed, 1)
    first = run_pat(lab, SWAY, a, 8)                                    # 이 개체를 처음 보는 스텝들(배우기 전)
    run_pat(lab, SWAY, a, 52)
    saved = snap(lab)
    steady = run_pat(lab, SWAY, a, 8)
    restore(lab, saved)
    dev = stepx(lab, 6, c=0.9, sig=a)                                   # 갑자기 다른 움직임
    dev2 = stepx(lab, 6, c=0.9, sig=a)                                  # 그 방위에 그대로 머묾(이제 그것이 새 꼴이다)
    restore(lab, saved)
    stranger = run_pat(lab, SWAY, sig_of(seed, 2), 8)                   # 같은 꼴로 움직이는 낯선 개체의 첫 스텝들(예측은 A로 배운 것)
    return {"first": first[1:, SOO].mean(), "steady": steady[:, SOO].mean(), "steady_max": steady[:, SOO].max(), "dev": float(dev[SOO]),
            "dev_excess": float(dev[b2.SOO_EXCESS]), "dev_gate": float(dev[b2.SOO_GATE]), "dev2": float(dev2[SOO]), "stranger": stranger[1:, SOO].mean(),
            "same_run": float(steady[:, b2.SOO_SAME].mean())}


@pytest.mark.parametrize("seed", SEEDS)
def test19_expectation_violation_rises_when_a_habitual_neighbor_changes(seed):
    m = measure19(seed)
    assert m["same_run"] == 1.0                                                      # 같은 개체가 이어진 스텝은 모두 오차를 센다
    assert m["steady"] < 0.3 and m["steady_max"] < 0.6                               # 같은 꼴이 이어지면 내려가 있다
    assert m["dev"] > 2.0 and m["dev"] > 8.0 * m["steady"]                           # 갑자기 달라지면 오른다
    assert m["dev_excess"] > 0.5 and m["dev_gate"] > 0.15                            # 문턱 위 몫이 서고 행동에 잇는 신호가 선다
    assert m["first"] > 3.0 * m["steady"]                                            # 처음 보는 이웃의 첫 스텝들은 배운 이웃의 같은 꼴보다 크다(낯선 꼴)
    assert m["dev"] > m["first"]


def test19_the_drop_comes_from_learning_and_the_fall_back_is_quick():
    off = measure19(0, brain2_soc_eta=0.0)                                           # 대조: 배움을 끄면 같은 꼴이 되풀이돼도 내려가지 않는다
    on = measure19(0)
    assert off["steady"] > 0.5 and on["steady"] < 0.3 and off["steady"] > 3.0 * on["steady"]
    assert on["dev2"] < 0.5 * on["dev"]                                              # 새 꼴에 머물면 곧 내려간다(기대 위반은 한 스텝짜리 신호)


@pytest.mark.parametrize("seed", range(3))
def test19_face_change_is_a_violation_too(seed):
    """움직임은 늘 같은데 표정(통증 색)이 갑자기 오르면 기대 위반이 선다."""
    lab = mk(seed)
    a = sig_of(seed, 1)
    run_pat(lab, SWAY, a, 60)
    saved = snap(lab)
    calm = stepx(lab, 3, sig=a)
    restore(lab, saved)
    pain = stepx(lab, 3, sig=a, face=0.8)
    assert pain[SOO] > 1.5 and pain[SOO] > 5.0 * max(calm[SOO], 0.1)


# =====================================================================================================================
# 개체를 가리는가 — 서명 부호가 예측에 쓰인다는 증거
# =====================================================================================================================
def train_two(lab: Lab, sa, sb, rounds: int = 8, bout: int = 24) -> None:
    for _ in range(rounds):
        run_pat(lab, PA, sa, bout)
        gap(lab)
        run_pat(lab, PB, sb, bout)
        gap(lab)


def probe(lab: Lab, pat, sig, n: int = 12, skip: int = 2) -> float:
    saved = snap(lab)
    o = run_pat(lab, pat, sig, n)
    restore(lab, saved)
    return float(o[skip:, SOO].mean())


def measure_ident(seed: int, **kw) -> dict:
    """A는 늘 꼴 ㄱ(3 · 5 번갈아), B는 늘 꼴 ㄴ(3 · 3 · 5 · 5)으로 움직이게 배운 뒤 — 같은 방위 · 같은 직전 움직임에서 A는 가고 B는 머문다 — A가 ㄴ으로 / B가 ㄱ으로 움직인다."""
    lab = mk(seed, **kw)
    sa, sb = sig_of(seed, 1), sig_of(seed, 2)
    train_two(lab, sa, sb)
    return {"AA": probe(lab, PA, sa), "A_does_B": probe(lab, PB, sa), "BB": probe(lab, PB, sb), "B_does_A": probe(lab, PA, sb)}


@pytest.mark.parametrize("seed", SEEDS)
def test_individuals_are_told_apart_by_the_signature_code(seed):
    m = measure_ident(seed)
    assert m["AA"] < 0.15 and m["A_does_B"] > 0.5 and m["A_does_B"] > 5.0 * m["AA"]                  # 같은 이웃이 제 꼴대로 하면 낮고 남의 꼴을 하면 오른다


def test_individuals_are_told_apart_both_ways_on_average():
    r = [measure_ident(s) for s in SEEDS]
    bb, ba = np.mean([m["BB"] for m in r]), np.mean([m["B_does_A"] for m in r])
    assert ba > 0.4 and ba > 2.0 * bb                                                                # 둘째 꼴(느린 4스텝 꼴)은 씨앗 하나가 덜 배워(BB 0.49) 평균으로 본다


def test_without_the_signature_the_two_cannot_be_told_apart():
    """대조: 서명 부호를 예측에 안 쓰면(sig_gain 0) 같은 상태에서 A와 B의 다음이 갈리는 것을 못 배워 A가 ㄴ으로 해도 오르지 않는다."""
    blind = [measure_ident(s, brain2_soc_sig_gain=0.0) for s in range(3)]
    for m in blind:
        assert m["A_does_B"] - m["AA"] < 0.3 and m["B_does_A"] - m["BB"] < 0.3                  # 가려내는 몫이 사라진다(서명 없이는 두 꼴이 한 덩이로 섞여 어느 쪽도 크게 안 빗나간다)
    on = measure_ident(0)
    assert on["A_does_B"] - on["AA"] > 0.6


# =====================================================================================================================
# 주목 대상이 바뀌면 오차를 세지 않는다 · 같은 개체 가림
# =====================================================================================================================
def test_error_is_not_counted_when_the_target_changes_or_vanishes():
    lab = mk(0, brain2_soc_leak=0.0)                                                  # (샘이 있으면 W가 대상 없이도 조금씩 준다 — 따로 시험)
    a, b = sig_of(0, 1), sig_of(0, 2)
    run_pat(lab, SWAY, a, 30)
    w0 = lab.block("soc_w")[0].copy()
    o = stepx(lab, 3, sig=b)                                                         # 다른 개체가 주목 칸에 들어옴
    assert o[b2.SOO_HAS] == 1 and o[b2.SOO_SAME] == 0 and o[SOO] == 0.0 and o[b2.SOO_DW] == 0.0 and o[b2.SOO_OVERLAP] < 0.5
    assert np.array_equal(lab.block("soc_w")[0], w0)                                 # 이 스텝엔 배우지도 않는다
    o = stepx(lab, None)                                                             # 대상 없음
    assert o[b2.SOO_HAS] == 0 and o[b2.SOO_SAME] == 0 and o[SOO] == 0.0 and o[b2.SOO_RUN] == 0 and o[b2.SOO_N_GONE] >= 1
    o = stepx(lab, 3, sig=a)                                                         # 놓쳤다가 다시 보여도 "이어진" 것이 아니다(앞 스텝에 대상이 없었다)
    assert o[b2.SOO_SAME] == 0 and o[SOO] == 0.0
    o = stepx(lab, 4, sig=a)                                                         # 이제 이어짐
    assert o[b2.SOO_SAME] == 1 and o[b2.SOO_DW] > 0.0
    for t in range(10):                                                              # 시선이 매 스텝 다른 개체로 옮겨 다니면 한 번도 안 센다
        o = stepx(lab, 3, sig=[b, a][t % 2])
        assert o[b2.SOO_SAME] == 0 and o[SOO] == 0.0


def test_same_individual_survives_signature_noise_but_not_a_different_one():
    """멀리 보이면 서명에 잡음이 끼어도(켜진 칸 몇 개가 바뀐다) 같은 개체로 알아본다. 다른 개체는 아니다."""
    rng = np.random.default_rng(5)
    lab = mk(0)
    a = sig_of(0, 1)
    o = np.array([stepx(lab, 3 + (t % 2), sig=a, noise=0.1, rng=rng) for t in range(60)])
    assert o[1:, b2.SOO_SAME].mean() > 0.9 and o[1:, b2.SOO_OVERLAP].mean() > 0.7
    assert stepx(lab, 3, sig=sig_of(0, 2))[b2.SOO_SAME] == 0


def test_a_still_neighbor_seen_across_two_sectors_is_not_moving():
    """같은 개체가 방위 칸 둘에 걸쳐 보이고 시선(주목 칸)이 그 사이를 오가면, 개체는 가만있는데 방위가 바뀐 "가짜 움직임"이 선다. 위치를 같은 개체가 걸친 칸의 평균으로 재면(track) 안 선다."""
    errs = {}
    for track in (True, False):
        lab = mk(0, brain2_soc_track=track)
        a = sig_of(0, 1)
        tail = []
        for t in range(14):
            lab.clear_sens()
            lab.see(0, 3, 0.61 if t % 2 == 0 else 0.60, a)             # 가까움이 아주 조금 더 큰 칸이 주목 칸이 된다(임시 대역) — 시선이 3 · 4를 오간다
            lab.see(0, 4, 0.60 if t % 2 == 0 else 0.61, a)
            lab.step()
            tail.append(so(lab)[b2.SOO_ERR])
        errs[track] = float(np.mean(tail[3:]))
    assert errs[True] < 0.002 and errs[False] > 0.005 and errs[False] > 10.0 * errs[True]                     # 잰 값: 가운데 평균 0.0002 대 주목 칸 방위 0.013(오가는 꼴이라 몇 스텝 안에 배워 낮아진 뒤의 값)


def test_world_style_run_counts_and_reads_out():
    lab = mk(0)
    a = sig_of(0, 1)
    o = run_pat(lab, SWAY, a, 20)
    last = o[-1]
    assert last[b2.SOO_N_HAS] == 20 and last[b2.SOO_N_SAME] == 19 and last[b2.SOO_N_NEW] == 1 and last[b2.SOO_RUN] == 20 and last[b2.SOO_AGE] == 20
    assert last[b2.SOO_NACT] == round(0.1 * b2.N_SOCG)
    assert np.isfinite(lab.b).all()


def test_with_sc_on_the_target_is_the_superior_colliculus_focus():
    """상구를 켜면 주목 대상은 상구가 고른 칸이다(꺼져 있으면 임시 대역) — 이웃 하나만 보이면 둘이 같다."""
    r = []
    for sc in (False, True):
        lab = mk(1, brain2_sc=sc)
        a = sig_of(1, 1)
        run_pat(lab, SWAY, a, 40)
        saved = snap(lab)
        dev = stepx(lab, 6, c=0.9, sig=a)
        r.append((dev[SOO], dev[b2.SOO_SAME]))
        restore(lab, saved)
    assert r[0][1] == r[1][1] == 1.0 and r[0][0] > 2.0 and r[1][0] > 2.0


# =====================================================================================================================
# 나가는 곳: 노르아드레날린 터짐 · 문턱(유전자 무게) · 편도체 연합 가능성
# =====================================================================================================================
def _violation_lab(seed: int, **kw):
    lab = mk(seed, **kw)
    a = sig_of(seed, 1)
    run_pat(lab, SWAY, a, 60)
    return lab, a


def _gates(lab: Lab) -> np.ndarray:
    return lab.block("gate")[0].copy()


@pytest.mark.parametrize("seed", range(2))
def test_violation_makes_a_norepinephrine_burst_and_the_link_can_be_closed(seed):
    out = []
    for na in (0.5, 0.0):
        lab, a = _violation_lab(seed, brain2_soc_na=na)
        steady = stepx(lab, 3, sig=a)
        na_steady = float(lab.block("nm_burst")[0, NM_NA])
        saved = snap(lab)
        restore(lab, saved)
        stepx(lab, 6, c=0.9, sig=a)
        out.append((na_steady, float(lab.block("nm_burst")[0, NM_NA])))
    assert out[0][1] > 0.3 and out[0][0] < 0.05 and out[1][1] < 0.05                  # 달라진 이웃에는 터지고 평소 이웃에는 안 터진다 · 연결을 끊으면 안 터진다


def _same_script_gates(seed: int, **kw):
    """같은 각본(같은 이웃 · 같은 꼴 · 마지막에 갑자기 달라짐)의 스텝마다 문 값 · 명령. 팔끼리 유전자 · 스위치만 다르다."""
    lab = mk(seed, **kw)
    a = sig_of(seed, 1)
    rows = []
    for t in range(60):
        stepx(lab, SWAY[t % 2], sig=a)
        rows.append((_gates(lab), lab.act[0].copy()))
    stepx(lab, 6, c=0.9, sig=a)
    rows.append((_gates(lab), lab.act[0].copy()))
    for t in range(4):
        stepx(lab, SWAY[t % 2], sig=a)
        rows.append((_gates(lab), lab.act[0].copy()))
    return rows


def test_zero_weight_means_the_doors_ignore_the_violation():
    """유전자 무게가 0이면(노르아드레날린 연결도 끊으면) 문 값 · 명령이 스위치를 끈 팔과 비트까지 같다 — 남이 평소와 달라도 무심하다."""
    off = _same_script_gates(0, brain2_soc=False, brain2_soc_na=0.0)
    on = _same_script_gates(0, brain2_soc=True, brain2_soc_na=0.0)
    for (g0, a0), (g1, a1) in zip(off, on):
        assert np.array_equal(g0, g1) and np.array_equal(a0, a1)


@pytest.mark.parametrize("channel,gene", [(b2.CH_STRIKE, "brain2_soc_out_strike"), (b2.CH_FWD, "brain2_soc_out_fwd")])
def test_out_gene_moves_the_door_on_the_violation_step(channel, gene):
    base = _same_script_gates(0, brain2_soc_na=0.0)
    plus = _same_script_gates(0, brain2_soc_na=0.0, **{gene: 2.0})
    minus = _same_script_gates(0, brain2_soc_na=0.0, **{gene: -2.0})
    for k in range(60):                                                              # 기대 위반이 서기 전에는 문 값이 같다
        assert np.array_equal(base[k][0], plus[k][0]) and np.array_equal(base[k][0], minus[k][0])
    g0, gp, gm = base[60][0][channel], plus[60][0][channel], minus[60][0][channel]    # 갑자기 달라진 스텝
    assert gp < g0 - 0.5 and gm > g0 + 0.03                                           # 양수면 문턱이 올라 닫히고(0.95 → 0.06) 음수면 내려가 더 열린다
    assert plus[64][0][channel] > plus[61][0][channel] + 0.1                          # 신호가 가라앉으면(`brain2_soc_trace`) 문이 도로 열린다
    other = [c for c in range(b2.N_CH) if c not in (b2.CH_STRIKE, b2.CH_FWD) and c < b2.CH_WM0]
    assert np.allclose(base[60][0][other], plus[60][0][other], atol=1e-6)              # 다른 통로 문은 안 움직인다


def test_associability_rises_with_violation_only_through_the_gene():
    out = []
    for w in (0.0, 1.0):
        lab, a = _violation_lab(0, brain2_soc_assoc=w, brain2_soc_na=0.0)
        lab.block("am_assoc")[:, :] = 0.8                                            # 연합 가능성이 바닥(0.2)까지 내려가 있는 익숙한 단서(블록은 1 − 연합 가능성)
        stepx(lab, 3, sig=a)
        steady = float(np.mean(1.0 - lab.block("am_assoc")[0][lab.block("am_zs")[0] > 0]))
        stepx(lab, 6, c=0.9, sig=a)
        cue = lab.block("am_zs")[0] > 0
        out.append((steady, float(np.mean(1.0 - lab.block("am_assoc")[0][cue]))))
    assert out[0][0] == pytest.approx(0.2, abs=1e-6) and out[1][0] == pytest.approx(0.2, abs=1e-6)       # 기대 위반이 없는 스텝에서는 안 오른다
    assert out[0][1] == pytest.approx(0.2, abs=1e-6) and out[1][1] > 0.25                                  # 무게 0이면 위반이 서도 안 오른다 / 무게 1이면 오른다


# =====================================================================================================================
# 배움 · 샘 · 비용 · 장부
# =====================================================================================================================
def test_learned_prediction_leaks_by_itself():
    """배운 W가 스텝마다 샌다: 같은 것을 배운 두 개체 가운데 샘이 큰 쪽만, 한참 아무도 안 보인 뒤에 그 이웃의 예측이 사라진다."""
    pred = {}
    for leak in (0.0, 0.02):
        lab = mk(0, brain2_soc_leak=leak)
        a = sig_of(0, 1)
        run_pat(lab, SWAY, a, 60)
        for _ in range(300):
            stepx(lab, None)
        o = run_pat(lab, SWAY, a, 3)
        pred[leak] = float(np.abs(o[-1, b2.SOO_PRED0:b2.SOO_PRED0 + 3]).sum())
    assert pred[0.0] > 0.1 and pred[0.02] < 0.03


def test_learning_is_paid_for_not_free():
    """배움 값은 K_DW에 더해져 뇌 값(에너지 비용)으로 나간다 — 켠 팔이 끈 팔보다 배움 값이 크다(c_plast > 0)."""
    cost, dws = [], []
    for plast in (0.0, 0.01):
        lab = mk(0, brain2_cost_plast=plast)
        o = run_pat(lab, SWAY, sig_of(0, 1), 30)
        cost.append(lab.cost_total)
        dws.append(float(o[:, b2.SOO_DW].sum()))
    assert dws[0] == pytest.approx(dws[1]) and dws[1] > 0.1 and np.isfinite(cost).all()
    assert cost[1] - cost[0] >= 0.01 * dws[1] * 0.999


# =====================================================================================================================
# 끄면 앞 조각 코드와 비트까지 같다 · 세계 짧은 판 · 끊고 이음 · 옛 체크포인트
# =====================================================================================================================
PINNED_CB_300 = "b6a23a41f254fcb868c36cd2cbf1342d0a8e0a26383ca40d1bd29551aeea7730"           # 조각 13 앞(커밋 fdec557 위 HEAD의 코드)으로 같은 세계(small stage4 conflict brain2_cb)를 300스텝 돌린 해시
PINNED_CB_SLEEPY_300 = "5bd9dd0504a666248abbb7b4d412524cd5c5f546a7e743286b5e91a9ce45e4a0"    # 같은 코드 · 잠 문턱을 낮추고 배움 비용을 켠 세계
WORLD_SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def _hash300(**kw) -> str:
    w = World(small("stage4", "conflict", "brain2_cb", **kw))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab["cb_out"][0] + tab["cb_out"][1]
    ng = gtab["cb_use"][0] + gtab["cb_use"][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert not w.s.b2[:, nb:].any()                                    # 뒤에 덧붙은 사회 예측 블록은 한 칸도 안 움직였다
    return h.hexdigest()


def test_soc_off_is_bit_identical_to_cb_code():
    assert _hash300() == PINNED_CB_300
    assert _hash300(brain2_cost_plast=0.001, **WORLD_SLEEPY) == PINNED_CB_SLEEPY_300


def test_world_short_run_ledger_and_soc_runs():
    w = World(small("stage4", "conflict", "brain2_soc", brain2_cost_plast=0.001))
    w.run(500)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    tab = b2.block_table(w.cfg)
    a = w.s.alive
    assert (w.s.b2[a][:, tab["soc_out"][0] + b2.SOO_AGE] >= 1).mean() >= 0.8       # 산 개체 대부분이 돌았다(이번 스텝에 막 태어난 개체는 아직 0)
    ws, wn = tab["soc_w"]
    assert (w.s.b2[a][:, ws:ws + wn] != 0).any(axis=1).mean() >= 0.3     # 이웃을 이어서 본 적이 있는 개체의 W가 움직였다(시선이 한 칸에 오래 안 머물러 적다)
    assert w.s.b2[a][:, tab["soc_out"][0] + b2.SOO_N_SAME].max() > 0
    z = World(small("stage4", "conflict", "brain2_cb"))                 # 켜지 않으면 사회 예측 블록은 한 칸도 안 움직인다
    z.run(150)
    assert not z.s.b2[:, tab["soc_w"][0]:].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    w = World(small("stage4", "conflict", "brain2_soc", **WORLD_SLEEPY))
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


def test_version8_checkpoint_loads_filled_and_continues(tmp_path):
    cb = small("stage4", "conflict", "brain2_cb", **WORLD_SLEEPY)                   # 버전 8 시절의 켠 세계: 사회 예측 꺼짐
    w = World(cb)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb8, ng8 = _make_old(path, w, 8, "soc_w", "soc_out")
    w8, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb8, ng8)
    a = w8.s.alive
    assert np.array_equal(w8.s.b2[:, :nb8], w.s.b2[:, :nb8]) and np.array_equal(w8.s.b2g[:, :ng8], w.s.b2g[:, :ng8])
    assert not w8.s.b2[:, nb8:].any()                                  # 새 상태 블록은 0
    d = b2.gene_defaults(w8.cfg, False)
    assert (w8.s.b2g[a, ng8:] == d[ng8:]).all()                        # 새 유전자 블록은 넘어온 개체의 기본값
    w9, meta9 = ckpt.load(ref)
    assert meta9["b2_filled_from"] is None
    w8.run(120)
    w9.run(120)                                                        # 꺼져 있으면 이어 돈 행동이 버전 9 줄에서 이어 돈 것과 같다
    for name in w8.state_arrays():
        if name == "b2":
            assert np.array_equal(w8.s.b2[:, :nb8], w9.s.b2[:, :nb8])
        elif name == "b2g":
            assert np.array_equal(w8.s.b2g[:, :ng8], w9.s.b2g[:, :ng8])
        else:
            assert np.array_equal(getattr(w8.s, name), getattr(w9.s, name)), name
    assert rel_residual(w8) < 1e-9
    on_cfg = small("stage4", "conflict", "brain2_soc", brain2_soc_out_strike=0.7, brain2_soc_out_fwd=-0.3, brain2_soc_assoc=0.4, **WORLD_SLEEPY)
    on, _ = ckpt.load(path, cfg=on_cfg)                                # 같은 체크포인트에서 사회 예측을 켠다 — 새 유전자는 분기한 설정의 처음 값
    assert on.s.b2_l[b2.L_SW_SOC] == 1
    gt = b2.block_table(on.cfg, genes=True)
    live = on.s.alive
    assert np.allclose(on.s.b2g[live, gt["soc_out"][0] + b2.CH_STRIKE], 0.7) and np.allclose(on.s.b2g[live, gt["soc_out"][0] + b2.CH_FWD], -0.3)
    assert np.allclose(on.s.b2g[live, gt["soc_assoc"][0]], 0.4)
    on.run(150)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_older_checkpoints_still_load(tmp_path):
    w = World(small("stage4", "conflict", "brain2"))                   # 버전 3 시절의 켠 세계
    w.run(100)
    path = ckpt.save(w, tmp_path / "ck")
    _make_old(path, w, 3, "am_w", "am_us")
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_soc"))      # 버전 3 줄에서 사회 예측까지 켠다
    on.run(100)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(small("stage4", "conflict", "brain2_soc"))
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)
