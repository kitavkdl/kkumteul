"""뇌 2.0 "나" 단계 조각 9 시험 — 상구(두드러짐 · 겨루기 · 되돌아오기 억제 · 향하기 반사). 설계 5.2 · 11절 시험 17(시선이 섞인 판).

뇌만 떼어 `Lab`으로 돌린다(세계 없이 각본으로 몸 쪽 감각을 넣는다). 판정선은 잰 값을 보고 느슨하게 잡았다(구현 계획 "조각 9를 지으며 정해진 것"에 잰 값). 씨앗 여럿.

    NUMBA_NUM_THREADS=3 python3 -m pytest -q tests/test_brain2_sc.py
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
from kkumteul.config import ACT_ATTACK, ACT_THRUST, ACT_TURN, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEEDS = range(4)
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
SC = dict(AMYG, brain2_sc=True)
S = 8                        # 시야 칸 수
W_NAMES = ("near", "move", "hurt", "touch", "face", "amyg", "hipp", "nov", "cortex")


def mk(seed: int, n: int = 1, **kw) -> Lab:
    return Lab(n=n, seed=seed, **{**SC, **kw})


def only(lab: Lab, **w) -> None:
    """두드러짐 무게를 모두 0으로 두고 주어진 것만 켠다. 감점은 0 · 향하기는 0(깨끗한 겨루기만 본다)."""
    vec = np.zeros(b2.N_SCW)
    for name, v in w.items():
        vec[W_NAMES.index(name)] = v
    lab.gene("sc_w")[:, :] = vec
    lab.gene("sc_inh")[:, b2.SCI_PEN] = 0.0
    lab.gene("sc_orient")[:, :] = 0.0


def scout(lab: Lab, i: int = 0) -> np.ndarray:
    return lab.block("sc_out")[i]


def win(lab: Lab, i: int = 0) -> int:
    """이긴 방위 칸(없으면 −1)."""
    return int(scout(lab, i)[b2.SCO_WIN]) - 1


def sig(rng) -> np.ndarray:
    return rng.normal(0.0, 0.5, 8)


def show2(lab: Lab, a, b, ca: float = 0.6, cb: float = 0.6, **kw) -> None:
    """방위 칸 a · b에 개체 하나씩(서명은 칸 번호로 정한 고정 무늬)."""
    lab.clear_sens()
    lab.see(0, a, ca, np.random.default_rng(100 + a).normal(0, 0.5, 8), **kw)
    lab.see(0, b, cb, np.random.default_rng(100 + b).normal(0, 0.5, 8))


# =====================================================================================================================
# 틀: 배치 · 버전 · 설정 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.SWITCHES[-15:-12] == ("amyg", "hipp", "sc")
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-39:-34] == ["sc_cprev", "sc_inh", "sc_sal", "sc_top", "sc_out"] and names[-40] == "hp_out"      # 새 상태 블록은 끝에만(조각 11의 되돌려 틀기 · 조각 12가의 소뇌 · 조각 13의 사회 예측 · 조각 12나의 위치 어림 · 이어짐 지도 블록이 그 뒤에 덧붙었다)
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-18:-15] == ["sc_w", "sc_inh", "sc_orient"] and gnames[-19] == "hp_out"
    assert rngmod.S_B2_EXPAND == 48 and rngmod.S_BUSH == 49                                                 # 이 조각은 난수를 안 쓴다 — 용도 번호 그대로
    assert len(b2._BQ) == len(b2.pack_brain_params(Lab(n=1, **SC).cfg))
    cfg = Lab(n=1, **SC).cfg
    tab = b2.block_table(cfg)
    extra = sum(n for name, (s, n) in tab.items() if name.startswith("sc_"))
    gextra = sum(n for name, (s, n) in b2.block_table(cfg, genes=True).items() if name.startswith("sc_"))
    assert extra == 4 * S + b2.N_SCO and gextra == b2.N_SCW + 2 + 1


def test_sc_needs_amyg_and_preset():
    with pytest.raises(ValueError, match="brain2_sc"):
        small("stage4", "conflict", "brain2", brain2_sc=True)
    c = small("stage4", "conflict", "brain2_sc")
    assert c.brain2_sc and c.brain2_hipp and c.brain2_amyg and c.brain2_enabled
    assert not small("stage4", "conflict", "brain2_hipp").brain2_sc


def test_default_genes_follow_config():
    lab = mk(0, brain2_sc_w_near=2.0, brain2_sc_inh_pen=0.7, brain2_sc_orient=0.4)
    assert lab.gene("sc_w")[0, b2.SCW_NEAR] == 2.0 and lab.gene("sc_inh")[0, b2.SCI_PEN] == pytest.approx(0.7)
    assert lab.gene("sc_orient")[0, 0] == pytest.approx(0.4)
    assert lab.gene("sc_w")[0, b2.SCW_CORTEX] == 0.0                     # 겉질의 내림은 자리만


def test_off_means_untouched():
    """스위치가 꺼지면 맞고 보이는 각본을 줘도 상구 블록이 한 칸도 안 움직인다(조각 8의 대역 그대로)."""
    lab = mk(0, brain2_sc=False)
    for t in range(30):
        show2(lab, 2, 5, 0.5 + 0.1 * (t % 2), 0.7)
        if t % 7 == 3:
            lab.hit(0, 5, 0.5)
        lab.step()
    for name in ("sc_cprev", "sc_inh", "sc_sal", "sc_top", "sc_out"):
        assert not lab.block(name).any(), name
    assert lab.block("am_out")[0, b2.AO_FOCUS] > 0                      # 대역은 그대로 일한다
    lab2 = mk(0)
    lab2.lesion("sc")
    for t in range(5):
        show2(lab2, 2, 5)
        lab2.step()
    assert not lab2.block("sc_out").any()


# =====================================================================================================================
# 시험 ① 가까운 것 · 움직이는 것 · 아픔이 온 방위가 이긴다(무게마다)
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test1_nearest_wins_by_near_weight(seed):
    lab = mk(seed)
    only(lab, near=1.0)
    for _ in range(4):
        show2(lab, 6, 1, 0.4, 0.8)
        lab.step()
        assert win(lab) == 1 and scout(lab)[b2.SCO_NCAND] == 2
    assert scout(lab)[b2.SCO_GAP] == pytest.approx(0.4, abs=1e-5) and scout(lab)[b2.SCO_SAL] == pytest.approx(0.8, abs=1e-5)
    lab0 = mk(seed)
    only(lab0, near=0.0)                                                # 무게 0이면 가까움이 겨루기에 안 든다(같은 점수 → 앞 칸)
    for _ in range(4):
        show2(lab0, 6, 1, 0.4, 0.8)
        lab0.step()
    assert win(lab0) == 1                                               # 앞 칸이 이김(둘 다 0점) — 가까운 쪽이라서 이긴 것이 아니다
    show2(lab0, 1, 6, 0.8, 0.4)
    lab0.step()
    assert win(lab0) == 1
    show2(lab0, 6, 1, 0.8, 0.4)
    lab0.step()
    assert win(lab0) == 1                                               # 가까운 쪽이 6이어도 앞 칸(1)이 이긴다 = 가까움이 안 쓰인다


@pytest.mark.parametrize("seed", SEEDS)
def test1_mover_wins_by_move_weight(seed):
    lab = mk(seed)
    only(lab, move=1.0)
    ws = []
    for t in range(8):
        show2(lab, 1, 5, 0.5, 0.4 + 0.3 * (t % 2))                      # 칸 1은 가만히 · 칸 5는 가까워졌다 멀어졌다
        lab.step()
        ws.append(win(lab))
    assert ws[2:] == [5] * 6, ws                                        # 첫 스텝 뒤로는 움직이는 쪽이 이긴다
    assert scout(lab)[b2.SCO_GAP] == pytest.approx(0.3, abs=1e-5)
    lab0 = mk(seed)
    only(lab0, move=0.0)
    for t in range(8):
        show2(lab0, 1, 5, 0.5, 0.4 + 0.3 * (t % 2))
        lab0.step()
    assert win(lab0) == 1                                               # 무게 0이면 움직임이 안 쓰인다


@pytest.mark.parametrize("seed", SEEDS)
@pytest.mark.parametrize("kind", ["hurt", "touch"])
def test1_hurt_or_touch_direction_wins(seed, kind):
    lab = mk(seed)
    only(lab, **{kind: 1.0})
    for _ in range(3):
        show2(lab, 1, 6)
        lab.step()
    assert win(lab) == 1                                                # 점수가 같으면 앞 칸
    show2(lab, 1, 6)
    (lab.hit(0, 6, 0.3) if kind == "hurt" else lab.touch(0, 6))
    lab.step()
    assert win(lab) == 6 and scout(lab)[b2.SCO_SAL] >= 1.0 - 1e-6       # 아픔 · 닿음이 들어온 방위가 이긴다
    # 방위에 아무도 안 보여도(뒤 · 가림) 맞은 방위가 후보다
    lab.clear_sens()
    lab.hit(0, 3, 0.3) if kind == "hurt" else lab.touch(0, 3)
    lab.step()
    assert win(lab) == 3 and scout(lab)[b2.SCO_NCAND] == 1
    # 무게 0이면 안 쓰인다(점수 0 — 다른 칸과 같아 앞 칸이 이김)
    lab0 = mk(seed)
    only(lab0, **{kind: 0.0})
    show2(lab0, 1, 6)
    (lab0.hit(0, 6, 0.3) if kind == "hurt" else lab0.touch(0, 6))
    lab0.step()
    assert win(lab0) == 1


@pytest.mark.parametrize("seed", SEEDS)
def test1_pain_face_of_other_wins_by_face_weight(seed):
    lab = mk(seed)
    only(lab, face=1.0)
    for _ in range(3):
        show2(lab, 2, 5, face_pain=0.0)
        lab.step()
    assert win(lab) == 2
    show2(lab, 5, 2, face_pain=0.0)                                     # 칸 5에 아파 보이는 개체
    lab.clear_sens()
    lab.see(0, 2, 0.6, np.random.default_rng(1).normal(0, 0.5, 8))
    lab.see(0, 5, 0.6, np.random.default_rng(2).normal(0, 0.5, 8), face_pain=0.7)
    lab.step()
    assert win(lab) == 5 and scout(lab)[b2.SCO_SAL] == pytest.approx(0.7, abs=1e-5)


def test1_default_weights_order():
    """기본 무게로: 맞은 방위 > 아파 보이는 이웃 · 움직이는 것 > 가만히 먼 것."""
    lab = mk(0)
    lab.gene("sc_inh")[:, b2.SCI_PEN] = 0.0
    for _ in range(3):
        show2(lab, 2, 5, 0.5, 0.5)
        lab.step()
    show2(lab, 2, 5, 0.5, 0.5)
    lab.hit(0, 2, 0.4)
    lab.step()
    assert win(lab) == 2
    lab.clear_sens()
    lab.see(0, 1, 0.5, np.random.default_rng(1).normal(0, 0.5, 8))
    lab.see(0, 6, 0.5, np.random.default_rng(2).normal(0, 0.5, 8), face_pain=0.6)
    lab.step()
    lab.step()
    assert win(lab) == 6


# =====================================================================================================================
# 시험 ② ③ 되돌아오기 억제
# =====================================================================================================================
@pytest.mark.parametrize("seed", SEEDS)
def test2_inhibition_of_return_makes_gaze_alternate(seed):
    lab = mk(seed)
    only(lab, near=1.0)
    lab.gene("sc_inh")[:, b2.SCI_PEN] = 0.3
    ws, sh = [], []
    for _ in range(14):
        show2(lab, 2, 5, 0.6, 0.6)                                      # 똑같이 두드러진 둘
        lab.step()
        ws.append(win(lab))
        sh.append(scout(lab)[b2.SCO_SHIFT])
    assert set(ws) == {2, 5} and sum(sh) >= 10, (ws, sh)               # 시선이 오간다
    assert min(np.diff(np.flatnonzero(np.diff(ws) != 0))) <= 2          # 오가는 것이 고르다(한 칸에 오래 안 머문다)
    lab0 = mk(seed)
    only(lab0, near=1.0)                                                # 감점 0이면 한 칸에 머문다
    ws0 = []
    for _ in range(14):
        show2(lab0, 2, 5, 0.6, 0.6)
        lab0.step()
        ws0.append(win(lab0))
    assert set(ws0) == {2} and scout(lab0)[b2.SCO_HOLD] == 14


@pytest.mark.parametrize("seed", SEEDS)
def test2_inhibition_decays_with_time_and_lone_target_survives(seed):
    lab = mk(seed)
    only(lab, near=1.0)
    lab.gene("sc_inh")[:, :] = [2.0, 4.0]                              # 큰 감점 · 가라앉는 시간 4스텝
    lab.clear_sens()
    lab.see(0, 4, 0.6, np.random.default_rng(1).normal(0, 0.5, 8))
    for _ in range(3):
        lab.step()
        assert win(lab) == 4                                           # 후보가 하나뿐이면 감점이 있어도 그 칸이 이긴다(볼 것을 없애지 않는다)
    inh = [lab.block("sc_inh")[0, 4]]
    lab.clear_sens()
    for _ in range(6):
        lab.step()
        inh.append(lab.block("sc_inh")[0, 4])
    assert win(lab) == -1 and all(a > c for a, c in zip(inh, inh[1:])) and inh[-1] < 0.5 * inh[0]     # 아무도 안 보이면 주목 없음 · 감점은 가라앉는다


@pytest.mark.parametrize("seed", SEEDS)
def test3_hurt_direction_breaks_through_inhibition(seed):
    """칸 5가 막 이겨 큰 감점이 걸린 뒤에 그 칸에 맞아도(아픔 무게 0 — 감점을 뚫는 몫만 본다) 그 칸이 이기고, 안 맞으면 감점이 이겨 다른 칸이 이긴다."""
    def build():
        lab = mk(seed)
        only(lab, near=1.0)
        lab.gene("sc_inh")[:, :] = [2.0, 1000.0]
        show2(lab, 2, 5, 0.9, 0.5)
        lab.step()
        assert win(lab) == 2
        lab.step()                                                      # 칸 2에 감점 2.0 → 칸 5가 이긴다
        assert win(lab) == 5 and lab.block("sc_inh")[0, 2] > 1.9 and lab.block("sc_inh")[0, 5] > 1.9
        return lab
    ctrl = build()
    show2(ctrl, 2, 5, 0.9, 0.5)
    ctrl.step()
    assert win(ctrl) == 2                                               # 둘 다 감점 2.0이면 가까운 쪽(점수 0.9 − 2.0 > 0.5 − 2.0)
    for kind in ("hit", "touch"):
        lab = build()
        show2(lab, 2, 5, 0.9, 0.5)
        (lab.hit(0, 5, 0.3) if kind == "hit" else lab.touch(0, 5))
        lab.step()
        assert win(lab) == 5 and scout(lab)[b2.SCO_INH] == 0.0          # 맞은 방위는 감점을 뚫는다(점수 0.5 대 0.9 − 2.0)


# =====================================================================================================================
# 시험 ④ 편도체 값이 선 서명의 칸이 같은 가까움의 낯선 칸을 이긴다
# =====================================================================================================================
def ctx_vec(seed: int, scale: float = 0.8) -> np.ndarray:
    return scale * np.random.default_rng(seed).random(sum(int(n) for _, n, _ in Lab(n=1, **AMYG).groups[2:]))


def set_ctx(lab: Lab, vec: np.ndarray) -> None:
    cols = np.concatenate([np.arange(s, s + n) for s, n, _ in lab.groups[2:]])
    lab._obs_in[:, cols] = vec


def fear(lab: Lab, i: int = 0) -> float:
    return float(lab.block("am_out")[i, b2.AO_FEAR])


def trial(lab: Lab, s, us: float = 0.0, iti: int = 6, sector: int = 3) -> None:
    lab.clear_sens()
    lab.see(0, sector, 0.8, s)
    lab.step()
    lab.clear_sens()
    lab.see(0, sector, 0.8, s)
    if us > 0.0:
        lab.hit(0, sector, us)
    lab.step()
    for _ in range(iti):
        lab.clear_sens()
        lab.step()


@pytest.mark.parametrize("seed", SEEDS)
def test4_amygdala_value_pulls_the_gaze(seed):
    rng = np.random.default_rng(300 + seed)
    x, y = sig(rng), sig(rng)

    def scene(lab):
        lab.clear_sens()
        lab.see(0, 2, 0.6, y)                                          # 낯선 개체가 앞 칸 · 두려운 개체가 뒤 칸 — 같은 가까움
        lab.see(0, 5, 0.6, x)
        lab.step()

    lab = mk(seed)
    only(lab, amyg=1.0)
    set_ctx(lab, ctx_vec(seed))
    for _ in range(3):
        trial(lab, x, us=1.0)                                          # X가 나를 친다
    scene(lab)
    assert win(lab) == 5 and scout(lab)[b2.SCO_AMYG] > 0.3 and scout(lab)[b2.SCO_GAP] > 0.3
    naive = mk(seed)                                                   # 겪은 적 없으면 같은 점수 → 앞 칸
    only(naive, amyg=1.0)
    set_ctx(naive, ctx_vec(seed))
    scene(naive)
    assert win(naive) == 2 and scout(naive)[b2.SCO_AMYG] == 0.0
    lab2 = mk(seed)                                                    # 같은 겪음 · 편도체 무게 0이면 안 끌린다
    only(lab2, amyg=0.0, near=1.0)
    set_ctx(lab2, ctx_vec(seed))
    for _ in range(3):
        trial(lab2, x, us=1.0)
    scene(lab2)
    assert win(lab2) == 2


@pytest.mark.parametrize("seed", SEEDS)
def test4_amygdala_attraction_pulls_too(seed):
    """먹이를 준 개체(끌림)도 눈에 띈다 — 두려움만이 아니라 값의 크기다."""
    rng = np.random.default_rng(400 + seed)
    x, y = sig(rng), sig(rng)
    lab = mk(seed)
    only(lab, amyg=1.0)
    set_ctx(lab, ctx_vec(seed))
    for _ in range(4):
        lab.clear_sens()
        lab.see(0, 3, 0.8, x)
        lab.body[:, b2.BI_ATE] = 0.0
        lab.step()
        lab.clear_sens()
        lab.see(0, 3, 0.8, x)
        lab.body[:, b2.BI_ATE] = 0.3
        lab.step()
        lab.body[:, b2.BI_ATE] = 0.0
        for _ in range(6):
            lab.clear_sens()
            lab.step()
    lab.clear_sens()
    lab.see(0, 2, 0.6, y)
    lab.see(0, 5, 0.6, x)
    lab.step()
    assert win(lab) == 5 and scout(lab)[b2.SCO_AMYG] > 0.1


# =====================================================================================================================
# 시험 ⑤ 시험 17을 시선이 섞인 판으로
# =====================================================================================================================
def idle(lab: Lab, steps: int = 1) -> None:
    for _ in range(steps):
        lab.clear_sens()
        lab.step()


def probe(lab: Lab, s, sector: int = 3, steps: int = 2) -> float:
    saved, n0 = lab.b.copy(), lab.step_no
    for _ in range(steps):
        lab.clear_sens()
        lab.see(0, sector, 0.8, s)
        lab.step()
    f = fear(lab)
    lab.b[...] = saved
    lab.step_no = n0
    return f


def watch(lab: Lab, x, y, gaze: str, sustain: int = 1, eps: int = 3) -> list:
    """X가 Y를 친다. 'X먼저': 먼저 X를 보다가(방위 2) 시선이 Y로 옮겨 간다(방위 5) · 'Y보던중': 내내 Y를 보고 X는 이웃 방위 칸(4 · 3) ·
    '오감': X(방위 1)와 Y(방위 6)가 늘 함께 보이고 상구가 시선을 오가게 한다 — 시선이 X에 있던 스텝 바로 뒤에 Y의 얼굴이 아파진다(X는 Y의 이웃 칸이 아니다).
    돌려주는 값 = 아픈 얼굴이 나타난 스텝마다 그 바로 앞 스텝의 이긴 칸(오감 판에서 시선이 X였는지 본다)."""
    before = []
    for _ in range(eps):
        if gaze == "X먼저":
            lab.clear_sens()
            lab.see(0, 2, 0.8, x)
            lab.step()
            for t in range(3):
                lab.clear_sens()
                lab.see(0, 5, 0.8, y, face_pain=0.6 if t < sustain else 0.0)
                lab.step()
        elif gaze == "Y보던중":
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
        else:
            for _ in range(6):                                          # 같은 가까움으로 함께 보인다 — 감점이 시선을 오가게 한다. 시선이 X인 스텝 다음에 Y의 얼굴이 아파진다
                lab.clear_sens()
                lab.see(0, 1, 0.8, x)
                lab.see(0, 6, 0.8, y)
                lab.step()
                if win(lab) == 1:
                    break
            before.append(win(lab))
            for t in range(3):
                lab.clear_sens()
                lab.see(0, 1, 0.8, x)
                lab.see(0, 6, 0.8, y, face_pain=0.6 if t < sustain else 0.0)
                lab.step()
        idle(lab, 5)
    return before


@pytest.mark.parametrize("gaze", ["X먼저", "Y보던중", "오감"])
@pytest.mark.parametrize("seed", SEEDS)
def test17_learn_from_seeing_with_wandering_gaze(seed, gaze):
    rng = np.random.default_rng(500 + seed)
    x, y = sig(rng), sig(rng)
    lab = mk(seed)
    set_ctx(lab, ctx_vec(seed))
    before = watch(lab, x, y, gaze)
    if gaze == "오감":
        assert before and all(w == 1 for w in before)                  # 시선이 X에 있다가 Y의 아픔으로 넘어갔다
    fx, fy = probe(lab, x), probe(lab, y)
    assert fx > 0.2 and fx > 1.5 * fy, (fx, fy)                        # 꺼림이 친 X에 붙고 맞은 Y에는 안 붙는다
    lab = mk(seed)                                                     # "남의 아픔" 무게가 0이면(남의 일에 무관심한 개체) 안 생긴다
    set_ctx(lab, ctx_vec(seed))
    lab.gene("am_us")[:, b2.US_OTHER] = 0.0
    watch(lab, x, y, gaze)
    assert probe(lab, x) < 0.02 and probe(lab, y) < 0.02
    lab = mk(seed)                                                     # 내 아픔 통로는 그대로 배운다(대조)
    set_ctx(lab, ctx_vec(seed))
    lab.gene("am_us")[:, b2.US_OTHER] = 0.0
    for _ in range(3):
        trial(lab, x, us=1.0)
    assert probe(lab, x) > 0.8


# =====================================================================================================================
# 시험 ⑥ 향하기 반사
# =====================================================================================================================
def turn_cmd(lab: Lab, sector: int, steps: int = 3, c: float = 0.8) -> float:
    """겉질의 제안을 0으로 고정하고(문 뒤 명령 = 0) 개체를 한 방위 칸에 보였을 때의 돌기 명령."""
    lab.u_fixed = np.zeros((lab.n, lab.act.shape[1]), dtype=np.float32)
    out = 0.0
    for _ in range(steps):
        lab.clear_sens()
        lab.see(0, sector, c, np.random.default_rng(7).normal(0, 0.5, 8))
        out = lab.step()[0, ACT_TURN]
    return float(out)


@pytest.mark.parametrize("seed", SEEDS)
def test6_orienting_reflex_turns_toward_the_winner(seed):
    off = mk(seed, brain2_sc_orient=0.0)
    on = mk(seed, brain2_sc_orient=0.3)
    for sector in range(S):
        t0 = turn_cmd(off, sector)
        t1 = turn_cmd(on, sector)
        assert t0 == 0.0                                               # 세기 0이면 돌기 명령은 그대로(겉질 제안 0 → 0)
        nci = int(on.groups[2:, 1].sum())
        th = float(on.ex[b2.N_ZS * b2.N_SIG + b2.N_CTX * (nci + 1) + S + sector])
        assert np.sign(t1) == np.sign(th) and t1 != 0.0                # 이긴 칸 쪽으로 돈다(왼쪽 칸 = +)
        assert abs(t1) == pytest.approx(0.3 * abs(th) * min(1.0, on.block("sc_out")[0, b2.SCO_PRE]), rel=1e-4)
        assert on.block("sc_out")[0, b2.SCO_TURN] == pytest.approx(t1, rel=1e-4) and off.block("sc_out")[0, b2.SCO_TURN] == 0.0
    assert turn_cmd(on, 7) > 0.0 > turn_cmd(on, 0)                     # 왼쪽 끝 칸은 왼쪽 · 오른쪽 끝 칸은 오른쪽


@pytest.mark.parametrize("seed", SEEDS)
def test6_reflex_only_moves_turn_and_follows_strength(seed):
    cols = {}
    for orient in (0.0, 0.1, 0.4):
        lab = mk(seed, brain2_sc_orient=orient)
        t = turn_cmd(lab, 6)
        cols[orient] = (t, lab.act[0].copy())
    assert cols[0.0][0] == 0.0 and 0.0 < cols[0.1][0] < cols[0.4][0]  # 세기가 클수록 더 돈다
    a, b = cols[0.0][1].copy(), cols[0.4][1].copy()
    a[ACT_TURN] = b[ACT_TURN] = 0.0
    assert np.array_equal(a, b)                                       # 다른 명령 칸은 안 건드린다(근육을 직접 움직이지 않는다)
    assert abs(cols[0.4][0]) <= 1.0
    lab = mk(seed, brain2_sc_orient=0.4)                              # 아무도 안 보이면 반사 없음
    lab.u_fixed = np.zeros((1, lab.act.shape[1]), dtype=np.float32)
    lab.clear_sens()
    assert lab.step()[0, ACT_TURN] == 0.0


def test6_reflex_is_off_with_sc_off_and_clipped():
    lab = mk(0, brain2_sc=False, brain2_sc_orient=0.5)
    assert turn_cmd(lab, 7) == 0.0
    lab = mk(0, brain2_sc_orient=1.0)
    lab.u_fixed = np.full((1, lab.act.shape[1]), 1.0, dtype=np.float32)
    for _ in range(3):
        lab.clear_sens()
        lab.see(0, 7, 0.9, np.random.default_rng(7).normal(0, 0.5, 8))
        out = lab.step()[0, ACT_TURN]
        assert -1.0 <= out <= 1.0


# =====================================================================================================================
# 시험 ⑦ 스위치를 끄면 조각 8 대역과 같음 · 상구 무게로 대역을 되살릴 수 있다
# =====================================================================================================================
def test7_stand_in_weights_reproduce_the_old_focus():
    """무게 [가까움 1 · 맞은 방위 1 · 닿은 방위 0 · 나머지 0] · 감점 0 · 향하기 0이면 상구가 조각 8 대역과 같은 칸을 고른다(편도체 · 해마 칸 전부 같다)."""
    off = Lab(n=1, seed=3, **AMYG, brain2_sc=False)
    on = Lab(n=1, seed=3, **SC)
    only(on, near=1.0, hurt=1.0)
    rng = np.random.default_rng(9)
    for t in range(240):
        for lab in (off, on):
            lab.clear_sens()
        k = rng.random()
        for sec in rng.choice(S, size=int(rng.integers(0, 4)), replace=False):
            s_ = np.random.default_rng(50 + int(sec)).normal(0, 0.5, 8)
            c = float(rng.uniform(0.05, 1.0))
            fp = float(rng.uniform(0.0, 0.5)) if rng.random() < 0.2 else 0.0      # 두 틀에 같은 감각을 주려면 난수를 틀마다 따로 뽑지 않는다
            for lab in (off, on):
                lab.see(0, int(sec), c, s_, face_pain=fp)
        if k < 0.15:
            sec = int(rng.integers(0, S + 1))
            for lab in (off, on):
                lab.hit(0, sec, 0.4)
        off.step()
        on.step()
        assert off.block("am_out")[0, b2.AO_FOCUS] == on.block("am_out")[0, b2.AO_FOCUS], t
    n_am = b2.block_table(on.cfg)["am_out"]
    s0 = b2.block_table(on.cfg)["am_w"][0]
    assert np.array_equal(off.b[:, s0:n_am[0] + n_am[1]], on.b[:, s0:n_am[0] + n_am[1]])


PINNED_AMYG_300 = "fe36b1dd1c4511da9187b114e1d896af6415525b425530770677f7f7a27f48c2"    # 조각 10 시험과 같은 값: 편도체만 켠 세계 300스텝(해마 블록 앞까지)
PINNED_HIPP_300 = "192c5944fd6fb0c9e6c9cc1b249962708075b0faa43b1f41739958cbfcc03712"    # 조각 9 앞(해마까지)의 코드로 같은 세계(small stage4 conflict brain2_hipp)를 300스텝 돌린 해시(해마 블록 끝까지)


def _hash300(preset: str, last: str) -> str:
    w = World(small("stage4", "conflict", preset))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab[last][0] + tab[last][1]
    ng = gtab[last][0] + gtab[last][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert not w.s.b2[:, nb:].any()                                    # 상구 블록은 한 칸도 안 움직였다
    return h.hexdigest()


def test7_sc_off_is_bit_identical_to_hipp_and_amyg_only_code():
    assert _hash300("brain2_amyg", "am_out") == PINNED_AMYG_300
    assert _hash300("brain2_hipp", "hp_out") == PINNED_HIPP_300


def test7_world_short_run_ledger_and_reflex_moves_heading():  # noqa: C901
    def cfg(**kw):
        return small("stage4", "conflict", "brain2_sc", brain2_hipp_oxt_floor=0.3, brain2_cost_plast=0.001, **kw)
    w = World(cfg())
    w.run(400)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    tab = b2.block_table(w.cfg)
    si = tab["sc_inh"][0]
    a = w.s.alive
    assert (w.s.b2[a][:, si:si + S] > 0).any(), "상구가 한 번도 시선을 고르지 않았다"
    w0 = World(cfg(brain2_sc_orient=0.0))                              # 향하기 반사가 몸의 방향을 바꾼다(세기 0이면 안 바뀐다 — 같은 씨앗의 두 세계)
    w0.run(400)
    assert rel_residual(w0) < 1e-9 and not np.array_equal(w.s.heading, w0.s.heading)
    z = World(small("stage4", "conflict", "brain2_hipp"))              # 켜지 않으면 상구 블록은 한 칸도 안 움직인다
    z.run(150)
    assert not z.s.b2[:, tab["sc_cprev"][0]:].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    w = World(small("stage4", "conflict", "brain2_sc", brain2_hipp_oxt_floor=0.3))
    w.run(120)
    path = ckpt.save(w, tmp_path / "ck")
    w.run(120)
    want = w.state_hash()
    w2, _ = ckpt.load(path)
    w2.run(120)
    assert w2.state_hash() == want


# =====================================================================================================================
# 시험 ⑧ 버전 5 체크포인트 읽기
# =====================================================================================================================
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


def test_version5_checkpoint_loads_filled_and_continues(tmp_path):
    hipp = small("stage4", "conflict", "brain2_hipp", brain2_hipp_oxt_floor=0.3)       # 버전 5 시절의 켠 세계: 상구 꺼짐
    w = World(hipp)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb5, ng5 = _make_old(path, w, 5, "sc_cprev", "sc_w")
    w5, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb5, ng5)
    a = w5.s.alive
    assert np.array_equal(w5.s.b2[:, :nb5], w.s.b2[:, :nb5]) and np.array_equal(w5.s.b2g[:, :ng5], w.s.b2g[:, :ng5])
    assert not w5.s.b2[:, nb5:].any()                                  # 새 상태 블록은 0
    d = b2.gene_defaults(w5.cfg, False)
    assert (w5.s.b2g[a, ng5:] == d[ng5:]).all()                        # 새 유전자 블록은 넘어온 개체의 기본값
    w6, meta6 = ckpt.load(ref)
    assert meta6["b2_filled_from"] is None
    w5.run(120)
    w6.run(120)                                                        # 상구가 꺼져 있으면 이어 돈 행동이 버전 6 줄에서 이어 돈 것과 같다
    for name in w5.state_arrays():
        if name == "b2":
            assert np.array_equal(w5.s.b2[:, :nb5], w6.s.b2[:, :nb5])
        elif name == "b2g":
            assert np.array_equal(w5.s.b2g[:, :ng5], w6.s.b2g[:, :ng5])
        else:
            assert np.array_equal(getattr(w5.s, name), getattr(w6.s, name)), name
    assert rel_residual(w5) < 1e-9
    on_cfg = small("stage4", "conflict", "brain2_sc", brain2_hipp_oxt_floor=0.3, brain2_sc_orient=0.35, brain2_sc_inh_pen=0.9)
    on, _ = ckpt.load(path, cfg=on_cfg)                                # 같은 체크포인트에서 상구를 켠다 — 새 유전자는 분기한 설정의 처음 값
    assert on.s.b2_l[b2.L_SW_SC] == 1
    gt = b2.block_table(on.cfg, genes=True)
    assert np.allclose(on.s.b2g[on.s.alive, gt["sc_orient"][0]], 0.35) and np.allclose(on.s.b2g[on.s.alive, gt["sc_inh"][0]], 0.9)
    on.run(150)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_version3_and_4_checkpoints_still_load(tmp_path):
    base = small("stage4", "conflict", "brain2")                       # 버전 3 시절의 켠 세계
    w = World(base)
    w.run(100)
    path = ckpt.save(w, tmp_path / "ck")
    _make_old(path, w, 3, "am_w", "am_us")
    w3, meta = ckpt.load(path)
    assert meta["b2_filled_from"] is not None
    w3.run(60)
    assert rel_residual(w3) < 1e-9
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_sc"))        # 버전 3 줄에서 상구까지 켠다
    on.run(100)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(small("stage4", "conflict", "brain2_sc"))
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)
