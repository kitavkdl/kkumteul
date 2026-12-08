"""뇌 2.0 "나" 단계 조각 12나 시험 — 해마의 위치 어림(경로 적분)과 이어짐 지도(후속 표상). 설계 8.2 · 11절 시험 7(집 찾기) · 20(보상 옮기기 대 길 막기).

뇌만 떼어 `Lab`으로 돌린다. 시험 7 · 20은 **닫힌 고리 작은 방**(낸 명령에 따라 몸이 움직이고 다음 감각 · 보상이 바뀌는 함수 몇 줄 — 세계 좌표는 이 시험 틀만 알고 뇌에는 안 준다).
판정선은 잰 값을 보고 느슨하게 잡았다(구현 계획 "조각 12나를 지으며 정해진 것"에 잰 값). 씨앗 여럿.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain2_place.py
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_place as bp  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import rng as rngmod  # noqa: E402
from kkumteul.brain2_amyg import _sig_code  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import ACT_THRUST, ACT_TURN  # noqa: E402
from kkumteul.world import World  # noqa: E402

SEEDS = range(4)
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
HIPP = dict(AMYG, brain2_hipp=True, brain2_hipp_w_cortex=0.0, brain2_hipp_theta=0.3)        # 겉질 열쇠를 안 쓴다 — 방 · 표지를 서명 부호가 가른다(Lab의 겉질은 대역이다). 처음 보는 표지가 쓰기 문을 여는 문턱 0.3
PLACE = dict(HIPP, brain2_place=True)
SR = dict(HIPP, brain2_sr=True)
THETA = b2.HPP_THETA


def wrap(a: float) -> float:
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def distinct_sigs(seed: int, k: int, max_overlap: int = 0) -> list:
    """서명 부호가 서로 (거의) 겹치지 않는 서명 k개(펼침 층 표가 씨앗마다 다르므로 부호로 확인한다 — 겹친 칸이 max_overlap 이하)."""
    lab = Lab(n=1, seed=seed, **HIPP)
    g = np.random.default_rng(500 + seed)
    out, codes = [], []
    for _ in range(4000):
        y = g.normal(0.0, 0.5, 8)
        lab.clear_sens()
        lab.see(0, 3, 0.9, y)
        c = np.zeros(b2.N_ZS)
        _sig_code(lab.ex, lab.sens[0].astype(np.float64), lab.nsec, 3, 8, c)
        if all((c * o).sum() <= max_overlap for o in codes):
            out.append(y)
            codes.append(c)
            if len(out) == k:
                return out
    raise AssertionError("겹치지 않는 서명을 못 찾았다")


# =====================================================================================================================
# 닫힌 고리 작은 방 ① 집 찾기(시험 7): 몸이 평면을 돌아다닌다. 세계 좌표 · 방향은 이 틀만 알고 뇌에는 안 준다(뇌가 받는 것은 표지의 서명 · 가까움과 제 명령의 사본뿐).
# =====================================================================================================================
class Yard:
    SLIP_D, SLIP_T = 0.9, 0.97          # 몸이 실제로 움직이는 거리 · 도는 각은 뇌의 어림보다 조금 작다(뇌는 모른다 — 오차가 쌓이는 까닭)
    R_VIS = 3.0                         # 표지가 보이는 거리

    def __init__(self, seed: int, markers: dict, **kw):
        self.lab = Lab(n=1, seed=seed, **{**PLACE, **kw})
        self.markers = markers          # 이름 → ((x, y), 서명)
        self.x = self.y = self.phi = 0.0
        self.lab.u_fixed = np.zeros((1, self.lab.cfg.n_out), dtype=np.float32)
        self.lab.body[:, b2.BI_ENERGY] = 0.5      # 배고프다 — 먹으면 항상성 보상이 선다

    def step(self, thrust: float, turn: float, ate: float = 0.0) -> None:
        lab = self.lab
        lab.clear_sens()
        best, bd = None, 1e9
        for name, (pos, sig) in self.markers.items():
            d = math.hypot(pos[0] - self.x, pos[1] - self.y)
            if d < self.R_VIS and d < bd:
                best, bd = (name, sig), d
        if best:
            lab.see(0, 3, 0.95 - 0.3 * bd / self.R_VIS, best[1])
        lab.u_fixed[0, ACT_THRUST] = thrust
        lab.u_fixed[0, ACT_TURN] = turn
        lab.gene("hp_par")[:, THETA] = -1.0 if ate > 0 else 0.3         # 먹은 스텝에는 쓰기 문이 열린다(보상이 사건 칸에 적히게)
        lab.body[:, b2.BI_ATE] = ate
        if ate > 0:
            lab.body[:, b2.BI_ENERGY] = 1.0
        act = lab.step()[0]
        th, tu = float(act[ACT_THRUST]), float(act[ACT_TURN])
        self.phi = wrap(self.phi + self.SLIP_T * 0.3 * tu)              # 몸의 실제 움직임(뇌가 받지 않는 값)
        self.x += self.SLIP_D * th * math.cos(self.phi)
        self.y += self.SLIP_D * th * math.sin(self.phi)

    def goto(self, tx: float, ty: float, maxsteps: int = 400, tol: float = 1.5) -> None:
        """시험 틀의 자동 조종: 참 좌표로 목표를 향해 간다(겉질 대역의 대신 — 뇌는 제 명령의 사본으로만 위치를 어림한다)."""
        n = 0
        while n < maxsteps and math.hypot(tx - self.x, ty - self.y) > tol:
            err = wrap(math.atan2(ty - self.y, tx - self.x) - self.phi)
            self.step(0.9 if abs(err) < 1.0 else 0.1, float(np.clip(2.0 * err, -1, 1)))
            n += 1

    def stand(self, n: int = 1) -> None:
        for _ in range(n):
            self.step(0.0, 0.0)

    def out(self) -> np.ndarray:
        return self.lab.block("pl_out")[0].copy()

    def err(self) -> float:
        o = self.out()
        return math.hypot(o[b2.PLO_X] - self.x, o[b2.PLO_Y] - self.y)

    def home_dist(self) -> float:
        return math.hypot(self.x, self.y)

    def bearing_err(self, tx: float = 0.0, ty: float = 0.0):
        """뇌가 읽는 "좋았던 곳" 방향(제 머리 방향 기준)과 참 방향의 각 차이(rad). 좋았던 곳이 없으면 None."""
        o = self.out()
        if o[b2.PLO_HAS] < 0.5:
            return None
        est = math.atan2(o[b2.PLO_SIN], o[b2.PLO_COS])
        true = wrap(math.atan2(ty - self.y, tx - self.x) - self.phi)
        return abs(wrap(est - true))

    def home_by_readout(self, maxsteps: int = 200, tol: float = 2.0) -> int:
        """읽는 자리의 "좋았던 곳" 방향만 보고 간다(참 좌표는 안 본다). 읽는 자리가 비면 가만히 있는다."""
        n = 0
        while n < maxsteps and self.home_dist() > tol:
            o = self.out()
            if o[b2.PLO_HAS] < 0.5:
                self.step(0.0, 0.0)
            else:
                ego = math.atan2(o[b2.PLO_SIN], o[b2.PLO_COS])
                self.step(0.9 if abs(ego) < 1.0 else 0.1, float(np.clip(2.0 * ego, -1, 1)))
            n += 1
        return n


def yard_markers(seed: int) -> dict:
    h, m = distinct_sigs(seed, 2)
    return {"H": ((0.0, 0.0), h), "M": ((12.0, 0.0), m)}


def start_yard(seed: int, **kw) -> Yard:
    """집(0, 0)에서 표지 H를 보며 먹는다(먹이 = 보상) → 표지 M(12, 0)까지 가서 본다."""
    y = Yard(seed, yard_markers(seed), **kw)
    y.stand(3)
    y.step(0.0, 0.0, ate=0.6)
    y.stand(3)
    y.goto(12.0, 0.0)
    y.stand(4)
    return y


TOUR = [(40.0, 25.0), (-30.0, 35.0), (-40.0, -20.0)]


# =====================================================================================================================
# 틀: 배치 · 버전 · 설정 · 끄기
# =====================================================================================================================
def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.MAX_BLOCKS == 112
    assert b2.SWITCHES[-8:-6] == ("place", "sr") and b2.SWITCHES[-9] == "soc" and len(b2.SWITCHES) == 24
    assert b2.L_SW_PLACE == b2.L_SW0 + 16 and b2.L_SW_SR == b2.L_SW0 + 17 and b2.L_K0 == b2.L_SW0 + 24
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-18:-12] == ["pl_s", "pl_ev", "pl_out", "sr_m", "sr_s", "sr_out"] and names[-19] == "soc_out" and len(names) == 96      # 새 상태 블록은 끝에만
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-11] == "sr_gain" and gnames[-12] == "soc_assoc" and len(gnames) == 43
    assert rngmod.S_BUSH == 49 and rngmod.S_B2_PLACE == 50                                                    # 새 난수 용도는 맨 뒤에 덧붙였다
    cfg = Lab(n=1, **PLACE).cfg
    assert len(b2._BQ) == len(b2.pack_brain_params(cfg))
    tab = b2.block_table(cfg)
    assert tab["pl_s"][1] == 6 and tab["pl_ev"][1] == b2.N_HEV * b2.PL_EW == 24 and tab["pl_out"][1] == b2.N_PLO == 16
    assert tab["sr_m"][1] == b2.N_HEV * b2.N_HEV == 64 and tab["sr_s"][1] == 6 and tab["sr_out"][1] == b2.N_SRO == 12
    per_agent = sum(tab[k][1] for k in ("pl_s", "pl_ev", "pl_out", "sr_m", "sr_s", "sr_out"))
    assert per_agent == 128                                                                                   # 개체당 늘어난 칸(설계 어림 이어짐 지도 576 — 사건 칸이 8이라 64)
    assert b2.block_table(cfg, genes=True)["sr_gain"][1] == 1


def test_needs_hipp_and_ranges_and_preset():
    with pytest.raises(ValueError, match="brain2_hipp"):
        small("stage4", "conflict", "brain2", brain2_place=True)
    with pytest.raises(ValueError, match="brain2_hipp"):
        small("stage4", "conflict", "brain2_amyg", brain2_sr=True)
    for bad in (dict(brain2_place_pull=1.5), dict(brain2_sr_alpha=-0.1), dict(brain2_sr_min=2.0), dict(brain2_place_noise_dist=-1.0)):
        with pytest.raises(ValueError, match="brain2_"):
            small("stage4", "conflict", "brain2_hipp", **bad)
    c = small("stage4", "conflict", "brain2_place")
    assert c.brain2_place and c.brain2_sr and c.brain2_soc and c.brain2_cb and c.brain2_hipp
    s = small("stage4", "conflict", "brain2_soc")
    assert not s.brain2_place and not s.brain2_sr                                                             # 앞 preset은 안 켠다


def test_default_genes_follow_config_and_critic_is_blind_by_default():
    assert Lab(n=1, **SR).gene("sr_gain")[0, 0] == 0.0                                                         # 처음 값 0 — 이어짐 지도가 값을 떠올려도 비평가는 모른다
    lab = Lab(n=2, **SR, brain2_sr_gain=0.7)
    assert np.allclose(lab.gene("sr_gain"), 0.7)
    old = Lab(n=1, fresh=False, **SR, brain2_sr_gain=0.7)
    assert old.gene("sr_gain")[0, 0] == pytest.approx(0.7)                                                     # 넘어온 개체도 분기 설정의 처음 값


def run_script(lab: Lab, steps: int = 40, thrust: float = 0.8, turn: float = 0.3, sigs=None) -> None:
    lab.u_fixed = np.zeros((lab.n, lab.cfg.n_out), dtype=np.float32)
    lab.u_fixed[:, ACT_THRUST] = thrust
    lab.u_fixed[:, ACT_TURN] = turn
    for t in range(steps):
        lab.clear_sens()
        if sigs is not None and (t // 5) % 2 == 0:
            lab.see(0, 3, 0.9, sigs[(t // 10) % len(sigs)])
        lab.step()


def test_off_means_untouched():
    """스위치가 꺼지면 걷고 이웃을 봐도 위치 어림 · 이어짐 지도 블록이 한 칸도 안 움직인다(앞 조각 블록은 켜진 채)."""
    s = distinct_sigs(0, 3)
    lab = Lab(n=1, seed=0, **HIPP)
    run_script(lab, 60, sigs=s)
    tab = b2.block_table(lab.cfg)
    assert not lab.b[:, tab["pl_s"][0]:].any() and lab.block("hp_ev").any()
    one = Lab(n=1, seed=0, **HIPP, brain2_place=True)                    # 위치 어림만 켜면 이어짐 지도 블록은 그대로 0
    run_script(one, 60, sigs=s)
    assert one.block("pl_s").any() and not one.block("sr_m").any() and not one.block("sr_s").any() and not one.block("sr_out").any()
    two = Lab(n=1, seed=0, **HIPP, brain2_sr=True)                       # 이어짐 지도만 켜면 위치 어림 블록은 그대로 0
    run_script(two, 60, sigs=s)
    assert two.block("sr_s").any() and not two.block("pl_s").any() and not two.block("pl_ev").any() and not two.block("pl_out").any()


# =====================================================================================================================
# 위치 어림: 경로 적분 · 잡음 · 사건 칸에 담기 · 표지
# =====================================================================================================================
def test_path_integration_follows_command_copy():
    """난수를 끄면(잡음 0) 위치 어림은 문을 지난 명령(act)의 사본을 정확히 적분한 값이다."""
    lab = Lab(n=1, seed=1, **PLACE, brain2_place_noise_dist=0.0, brain2_place_noise_turn=0.0)
    lab.u_fixed = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
    P = lab.cfg
    x = y = th = 0.0
    rng = np.random.default_rng(3)
    for t in range(60):
        lab.u_fixed[0, ACT_THRUST] = rng.uniform(-0.2, 1.0)
        lab.u_fixed[0, ACT_TURN] = rng.uniform(-1.0, 1.0)
        act = lab.step()[0]
        thrust, turn = float(np.clip(act[ACT_THRUST], -1, 1)), float(np.clip(act[ACT_TURN], -1, 1))
        if turn != 0.0:
            th = wrap(th + P.brain2_place_turn * turn)
        x += P.brain2_place_step * thrust * math.cos(th)
        y += P.brain2_place_step * thrust * math.sin(th)
    s = lab.block("pl_s")[0]
    assert s[b2.PLS_X] == pytest.approx(x, abs=2e-3) and s[b2.PLS_Y] == pytest.approx(y, abs=2e-3) and s[b2.PLS_TH] == pytest.approx(th, abs=2e-3)
    assert s[b2.PLS_AGE] == 60 and s[b2.PLS_PATH] > 5.0


def test_noise_scales_with_command_and_is_deterministic():
    def final(seed, noise, thrust, agent=0, n=2):
        lab = Lab(n=n, seed=seed, **PLACE, brain2_place_noise_dist=noise, brain2_place_noise_turn=0.0)
        lab.u_fixed = np.zeros((n, lab.cfg.n_out), dtype=np.float32)
        lab.u_fixed[:, ACT_THRUST] = thrust
        for _ in range(40):
            lab.step()
        return lab.block("pl_s")[agent, :2].copy(), lab.block("pl_s")[agent, b2.PLS_PATH]
    p1, _ = final(0, 0.3, 0.8)
    p2, _ = final(0, 0.3, 0.8)
    assert np.array_equal(p1, p2)                                              # 같은 씨앗 · 같은 개체 → 같은 잡음
    p3, _ = final(0, 0.3, 0.8, agent=1)
    assert not np.allclose(p1, p3)                                             # 개체마다 다른 잡음
    clean, path = final(0, 0.0, 0.8)
    assert np.hypot(*(p1 - clean)) > 0.5                                       # 잡음이 있으면 어림이 참(잡음 0) 경로에서 벗어난다
    z = Lab(n=1, seed=0, **PLACE, brain2_place_noise_dist=5.0, brain2_place_noise_turn=5.0)
    z.u_fixed = np.zeros((1, z.cfg.n_out), dtype=np.float32)
    for _ in range(30):
        z.step()
    assert not z.block("pl_s")[0, :3].any()                                    # 명령이 0이면 잡음도 0 — 가만있으면 어림이 그대로(잡음 크기가 명령 크기에 비례)


def mk_place(seed=0, **kw) -> Lab:
    lab = Lab(n=1, seed=seed, **{**PLACE, **kw})
    lab.u_fixed = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
    lab.body[:, b2.BI_ENERGY] = 0.5
    return lab


def look(lab: Lab, sig, steps: int = 1, ate: bool = False, thrust: float = 0.0, turn: float = 0.0, c: float = 0.9) -> None:
    for t in range(steps):
        lab.clear_sens()
        if sig is not None:
            lab.see(0, 3, c, sig)
        lab.u_fixed[0, ACT_THRUST] = thrust
        lab.u_fixed[0, ACT_TURN] = turn
        first = ate and t == 0
        lab.gene("hp_par")[:, THETA] = -1.0 if first else 0.3
        lab.body[:, b2.BI_ATE] = 0.6 if first else 0.0
        lab.body[:, b2.BI_ENERGY] = 1.0 if first else 0.5
        lab.step()
    lab.body[:, b2.BI_ENERGY] = 0.5


def ev_place(lab: Lab) -> np.ndarray:
    return lab.block("pl_ev")[0].reshape(b2.N_HEV, b2.PL_EW).copy()


def test_new_event_carries_place_and_merge_keeps_anchor():
    a, = distinct_sigs(0, 1)
    lab = mk_place()
    look(lab, None, 6, thrust=0.8)                                      # 걸어서 위치 어림을 옮겨 둔다
    p_before = lab.block("pl_s")[0, :2].copy()
    assert np.hypot(*p_before) > 3.0
    look(lab, a, 1)                                                      # 표지를 처음 본 스텝 — 낯설어서 사건 칸이 쓰인다(해마가 쓰는 때의 위치 어림 = 앞 스텝 끝의 값)
    pe = ev_place(lab)
    slot = [e for e in range(b2.N_HEV) if pe[e, 0] > 0.5 and lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)[e, :b2.HEV_ZS_N].any()]
    assert len(slot) == 1
    assert np.allclose(pe[slot[0], 1:], p_before, atol=1e-5)
    look(lab, None, 12, thrust=0.8)                                      # 표지에서 멀어진다 — 어림은 옮겨 간다
    look(lab, a, 1, ate=True)                                            # 표지를 다시 보며 먹는다: 쓰기 문이 열려 같은 사건 칸을 덮는다(merged)
    assert np.hypot(*(lab.block("pl_s")[0, :2] - p_before)) > 3.0
    assert np.allclose(ev_place(lab)[slot[0], 1:], p_before, atol=1e-5)  # 먼저 담긴 위치(표지의 닻)는 그대로


def test_overwritten_slot_takes_new_place_and_clears_map_row():
    """사건 칸 8개가 다 차고 아홉째 일이 오면 가장 약한 칸을 덮는다 — 그 칸의 위치 내용은 새 일의 것이고 이어짐 지도의 그 행 · 열은 비워진다."""
    sigs = distinct_sigs(1, 9, max_overlap=1)
    lab = mk_place(seed=1, brain2_sr=True)
    for i, s in enumerate(sigs[:8]):
        look(lab, None, 4, thrust=0.8)
        look(lab, s, 3, ate=(i == 0))
    assert (ev_place(lab)[:, 0] > 0.5).all()
    assert (lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)[:, b2.HEV_STR] > b2.HP_STR_MIN).all()
    m0 = lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV).copy()
    assert m0.sum() > 0.3
    look(lab, None, 4, thrust=0.8)
    old_pe = ev_place(lab)
    n_clr = lab.block("sr_s")[0, b2.SRS_NCLR]
    p_now = lab.block("pl_s")[0, :2].copy()
    look(lab, sigs[8], 1)
    pe = ev_place(lab)
    changed = [e for e in range(b2.N_HEV) if not np.allclose(pe[e], old_pe[e])]
    assert len(changed) == 1
    e = changed[0]
    assert pe[e, 0] > 0.5 and np.hypot(*(pe[e, 1:] - p_now)) < 1.5                      # 덮은 칸의 위치 = 아홉째 일을 처음 본 자리(어림)
    assert lab.block("sr_s")[0, b2.SRS_NCLR] == n_clr + 1
    m1 = lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV)
    assert not m1[e].any()                                                                # 덮인 칸의 행은 빔
    other = [i for i in range(b2.N_HEV) if i != e]
    assert (m1[other, e] > 0).sum() <= 1                                                  # 열도 비었다(방금 앞 칸 → 새 칸이 한 줄 이어진 것만 남을 수 있다)


def test_slot_cleared_by_leak_clears_place_and_map():
    sigs = distinct_sigs(2, 2)
    lab = mk_place(seed=2, brain2_sr=True, brain2_hipp_ev_tau=20.0)
    for i, s in enumerate(sigs):
        look(lab, None, 3, thrust=0.8)
        look(lab, s, 3, ate=(i == 0))
    assert (ev_place(lab)[:, 0] > 0.5).sum() >= 2 and lab.block("sr_m").any()
    look(lab, None, 400)                                                                  # 세기가 새어 사건 칸이 비워지고 아무 일 없는 장면 칸만 새로 선다
    live = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)[:, b2.HEV_STR] > b2.HP_STR_MIN
    pe = ev_place(lab)
    assert (pe[~live] == 0).all()                                                         # 비워진 칸의 위치 내용은 비었다
    m = lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV)
    assert not m[~live].any() and not m[:, ~live].any()


def test_marker_pulls_estimate_toward_event_place():
    """시험 7의 뒷부분: 표지를 보면 위치 어림의 오차가 줄어든다(끈 팔 pull 0은 안 줄고 · 개체가 안 보이는 때의 맥락만 닮은 사건은 안 당긴다)."""
    drop = []
    for seed in SEEDS:
        y = start_yard(seed)
        for wp in TOUR:
            y.goto(*wp)
        e_far = y.err()
        n_fix0 = y.out()[b2.PLO_N_FIX]
        y.goto(12.0, 0.0, tol=1.0)
        y.stand(6)                                                       # 표지 M 곁에서 6스텝
        assert y.out()[b2.PLO_N_FIX] > n_fix0
        drop.append((e_far, y.err()))
        y0 = start_yard(seed, brain2_place_pull=0.0)                     # 대조: 당김 0
        for wp in TOUR:
            y0.goto(*wp)
        e0 = y0.err()
        y0.goto(12.0, 0.0, tol=1.0)
        e1 = y0.err()
        y0.stand(6)
        assert y0.out()[b2.PLO_N_FIX] == 0 and y0.err() == pytest.approx(e1, abs=1e-4) and e0 > 5.0       # 당기지 않으면 가만히 서 있는 동안 오차가 그대로
    assert np.mean([a for a, _ in drop]) > 15.0
    assert all(b < 0.55 * a for a, b in drop), drop                      # 표지를 보면 오차가 반 아래로 줄어든다


def test_sig_only_blocks_context_only_pull():
    """개체(표지)가 안 보이는 때의 "아무 일 없음" 사건은 어디서나 닮는다 — sig_only가 켜져 있으면 그 사건이 위치 어림을 끌어당기지 않는다(끄면 걷는 내내 당긴다)."""
    a, = distinct_sigs(3, 1)
    res = {}
    for sig_only in (True, False):
        lab = mk_place(seed=3, brain2_place_sig_only=sig_only)
        look(lab, None, 2)
        look(lab, a, 2)                                                  # 표지 + 앞 두 스텝의 "아무것도 안 보임" 사건(위치 0)
        look(lab, None, 40, thrust=0.8)
        res[sig_only] = (lab.block("pl_out")[0, b2.PLO_N_FIX], lab.block("pl_s")[0, b2.PLS_X])
    assert res[True][0] == 0 and res[True][1] > 20.0
    assert res[False][0] > 20 and res[False][1] < 0.5 * res[True][1]


def test_good_place_direction_is_computed_from_own_estimate():
    """"좋았던 곳의 방향"은 제 위치 · 머리 방향 어림에서 셈한다: 먹은 곳에서 곧장 걸어 나오면 뒤쪽 · 왼쪽으로 돌면 그곳은 왼쪽."""
    a, = distinct_sigs(0, 1)
    lab = mk_place(brain2_place_noise_dist=0.0, brain2_place_noise_turn=0.0)
    look(lab, a, 3)
    look(lab, a, 1, ate=True)
    o = lab.block("pl_out")[0]
    assert o[b2.PLO_HAS] == 1.0 and o[b2.PLO_DIST] < 1e-3 and o[b2.PLO_R] > 0.05 and o[b2.PLO_SLOT] >= 0
    look(lab, None, 12, thrust=0.8)
    o = lab.block("pl_out")[0]
    assert o[b2.PLO_DIST] > 5.0 and o[b2.PLO_COS] < -0.99                # 곧장 걸어 나왔으니 집은 뒤쪽
    s = lab.block("pl_s")[0]
    assert o[b2.PLO_GX] == pytest.approx(-s[b2.PLS_X], abs=1e-3) and o[b2.PLO_GY] == pytest.approx(-s[b2.PLS_Y], abs=1e-3)
    th0 = s[b2.PLS_TH]
    look(lab, None, 6, turn=1.0)                                         # 왼쪽(+)으로 돈다
    o2 = lab.block("pl_out")[0]
    th1 = lab.block("pl_s")[0, b2.PLS_TH]
    assert th1 > th0 + 0.5
    ego = math.atan2(o2[b2.PLO_SIN], o2[b2.PLO_COS])
    assert ego == pytest.approx(wrap(math.atan2(o2[b2.PLO_GY], o2[b2.PLO_GX]) - th1), abs=1e-3)
    assert abs(o2[b2.PLO_SIN]) > 0.2                                     # 돌았으니 집이 옆으로 돌아갔다(뒤쪽 = sin 0 이었다)
    none = mk_place()                                                    # 좋았던 곳이 없으면(먹은 적 없음) 읽는 자리는 비었다
    look(none, None, 10, thrust=0.8)
    assert none.block("pl_out")[0, b2.PLO_HAS] == 0.0 and none.block("pl_out")[0, b2.PLO_DIST] == 0.0


def test_context_feed_is_off_by_default_and_follows_place_when_on():
    """위치 어림이 맥락 층에 얹히는 길(설계 8.1): 세기 0이면 맥락 부호가 끈 팔과 같고, 켜면 멀리 걸은 뒤 맥락 부호가 바뀐다."""
    def zctx(ctx, place=True, steps=30):
        kw = dict(PLACE) if place else dict(HIPP)
        lab = Lab(n=1, seed=0, **{**kw, "brain2_place_ctx": ctx})
        lab.u_fixed = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
        lab.u_fixed[0, ACT_THRUST] = 0.8
        out = []
        for _ in range(steps):
            lab.step()
            out.append(lab.block("am_zctx")[0].copy())
        return np.array(out)
    off = zctx(0.0, place=False)
    assert np.array_equal(zctx(0.0), off)                                # 위치 어림이 켜져도 맥락 세기가 0이면 맥락 부호는 그대로
    on = zctx(3.0)
    assert not np.array_equal(on, off) and not np.array_equal(on[0], on[-1])
    far = np.array([(on[t] * off[t]).sum() / max(on[t].sum(), 1) for t in range(len(on))])
    assert far[-1] < 0.95                                                # 멀리 걸은 뒤에는 위치 어림이 맥락을 바꾼 몫이 있다


# =====================================================================================================================
# 이어짐 지도: 식 그대로 · 칸 지우기 · 비평가 · 비용
# =====================================================================================================================
def ref_sr(seq, R, alpha, gamma, hold, valid=None):
    """파이썬으로 다시 쓴 이어짐 지도(설계 8.2): 가장 닮은 칸 s가 바뀌면 M[앞] += α(한 칸 표시 + γ M[s] − M[앞]) · 떠올린 값 = Σⱼ M[s, j] R_j · 칸을 못 알아본 스텝이 hold 넘게 이어지면 끊는다."""
    n = len(R)
    M = np.zeros((n, n))
    prev, gap, v = -1, 0, 0.0
    outs = []
    for s in seq:
        if s >= 0:
            if prev >= 0 and prev != s:
                for j in range(n):
                    tgt = gamma * M[s, j] + (1.0 if j == s else 0.0)
                    M[prev, j] = max(M[prev, j] + alpha * (tgt - M[prev, j]), 0.0)
            prev, gap = s, 0
            v = sum(M[s, j] * R[j] for j in range(n) if (valid is None or valid[j]))
        else:
            gap += 1
            if gap > hold:
                prev, v = -1, 0.0
        outs.append(v)
    return M, outs


def test_sr_update_matches_reference_formula():
    rng = np.random.default_rng(7)
    R = rng.uniform(-1.0, 1.0, b2.N_HEV)
    for alpha, gamma, hold in ((0.2, 0.9, 8), (0.5, 0.7, 0), (0.1, 0.95, 3)):
        lab = Lab(n=1, seed=0, **SR, brain2_sr_alpha=alpha, brain2_sr_gamma=gamma, brain2_sr_hold=hold)
        ev = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)
        ev[:, b2.HEV_STR] = 1.0
        ev[:, b2.HEV_R] = R
        seq = list(rng.integers(-1, b2.N_HEV, 200))
        M, outs = ref_sr(seq, R, alpha, gamma, hold)
        got = []
        for s in seq:
            bp.sr_step(lab.b[0], lab.g[0], lab.L, lab.P, int(s))
            got.append(float(lab.block("sr_out")[0, b2.SRO_V]))
        assert np.allclose(lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV), M, atol=2e-4)
        assert np.allclose(got, outs, atol=2e-3)


def test_sr_two_state_chain_value_grows_toward_discounted_sum():
    """칸 0 → 1 → 2 → 0 …을 되풀이하면 M[0, 1] → 1 · M[0, 2] → γ(후속 표상의 고정점). 떠올린 값 = 이어질 보상의 할인된 합."""
    lab = Lab(n=1, seed=0, **SR, brain2_sr_alpha=0.3, brain2_sr_gamma=0.8)
    ev = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)
    ev[:, b2.HEV_STR] = 1.0
    ev[2, b2.HEV_R] = 1.0
    for _ in range(80):
        for s in (0, 1, 2):
            bp.sr_step(lab.b[0], lab.g[0], lab.L, lab.P, s)
    M = lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV)
    assert M[0, 1] == pytest.approx(1.0 / (1.0 - 0.8 ** 3), abs=0.05)       # 세 칸 고리: 칸 1은 한 칸 뒤 · 네 칸 뒤 · …에 온다 → Σ γ^(3k)
    assert M[0, 2] == pytest.approx(0.8 / (1.0 - 0.8 ** 3), abs=0.05) and M[1, 2] == pytest.approx(1.0 / (1.0 - 0.8 ** 3), abs=0.05)
    bp.sr_step(lab.b[0], lab.g[0], lab.L, lab.P, 0)
    assert lab.block("sr_out")[0, b2.SRO_V] == pytest.approx(M[0, 2] * 1.0, abs=1e-4)


def test_sr_hold_and_clear_edge_cases():
    lab = Lab(n=1, seed=0, **SR, brain2_sr_hold=2)
    ev = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)
    ev[:, b2.HEV_STR] = 1.0
    sr = lambda s: bp.sr_step(lab.b[0], lab.g[0], lab.L, lab.P, s)
    sr(0)
    sr(-1)
    sr(-1)
    sr(1)                                                                # 놓친 스텝이 hold(2) 이하라 앞 칸(0)에서 이어졌다
    assert lab.block("sr_m")[0, 0 * b2.N_HEV + 1] > 0
    sr(0)
    sr(-1)
    sr(-1)
    sr(-1)
    sr(2)                                                                # hold를 넘겨 끊겼다 — 0 → 2는 이어짐이 아니다
    assert lab.block("sr_m")[0, 0 * b2.N_HEV + 2] == 0 and lab.block("sr_s")[0, b2.SRS_PREV] == 3
    sr(2)                                                                # 같은 칸에 머무르면 표를 안 고친다
    before = lab.block("sr_m")[0].copy()
    sr(2)
    assert np.array_equal(before, lab.block("sr_m")[0])
    bp.sr_clear(lab.b[0], lab.L, 1)
    m = lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV)
    assert not m[1].any() and not m[:, 1].any()
    ev[2, b2.HEV_STR] = 0.0                                              # 세기가 없는 칸의 보상은 값에 안 든다
    ev[2, b2.HEV_R] = 5.0
    lab.block("sr_m")[0, 1 * b2.N_HEV + 2] = 1.0
    sr(1)
    assert lab.block("sr_out")[0, b2.SRO_V] == 0.0


def test_critic_reads_sr_value_only_with_gene_weight():
    """유전 무게가 0이면 비평가는 이어짐 지도를 모르고(V · δ가 같다), 무게가 있으면 V에 무게 × 떠올린 값이 더해진다."""
    a, b_ = distinct_sigs(0, 2)
    lab = Lab(n=1, seed=0, **SR, brain2_hipp_refr=0)
    lab.body[:, b2.BI_ENERGY] = 0.5
    for _ in range(6):
        for s in (a, b_):
            for t in range(3):
                lab.clear_sens()
                lab.see(0, 3, 0.9, s)
                lab.step()
    lab.clear_sens()
    lab.see(0, 3, 0.9, a)
    snap = (lab.b.copy(), lab.g.copy(), lab.step_no)
    ev = lab.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)
    ev[:, b2.HEV_R] = np.where(ev[:, b2.HEV_STR] > b2.HP_STR_MIN, 0.6, 0.0)
    snap = (lab.b.copy(), lab.g.copy(), lab.step_no)

    def one(gain):
        lab.b[...], lab.g[...], lab.step_no = snap[0], snap[1], snap[2]
        lab.gene("sr_gain")[:, 0] = gain
        lab.clear_sens()
        lab.see(0, 3, 0.9, b_)
        lab.step()
        return float(lab.block("v_prev")[0, 0]), float(lab.block("delta")[0, b2.DE_RAW]), float(lab.block("sr_s")[0, b2.SRS_V])
    v0, d0, s0 = one(0.0)
    v1, d1, s1 = one(1.5)
    assert s0 == pytest.approx(s1) and abs(s1) > 0.05                    # 같은 상태에서 떠올린 값은 같다
    assert v1 - v0 == pytest.approx(1.5 * s1, abs=1e-5)                  # V에 무게 × 떠올린 값
    assert d1 != d0                                                       # δ도 달라진다(앞 스텝 값과의 차)
    # 무게 0은 이어짐 지도를 끈 팔과 V · δ가 같다
    off = Lab(n=1, seed=0, **HIPP, brain2_hipp_refr=0)
    off.body[:, b2.BI_ENERGY] = 0.5
    for _ in range(6):
        for s in (a, b_):
            for t in range(3):
                off.clear_sens()
                off.see(0, 3, 0.9, s)
                off.step()
    off.clear_sens()
    off.see(0, 3, 0.9, a)
    off.block("hp_ev")[0].reshape(b2.N_HEV, b2.HEV_W)[:, b2.HEV_R] = ev[:, b2.HEV_R]
    off.clear_sens()
    off.see(0, 3, 0.9, b_)
    off.step()
    assert float(off.block("v_prev")[0, 0]) == pytest.approx(v0, abs=1e-6)


def test_sr_learning_value_goes_to_cost():
    a, b_ = distinct_sigs(1, 2)
    dws, costs = [], []
    for plast in (0.0, 0.01):
        lab = Lab(n=1, seed=1, **SR, brain2_cost_plast=plast, brain2_hipp_refr=0)
        lab.body[:, b2.BI_ENERGY] = 0.5
        sr_dw = 0.0
        hp_dw = 0.0
        for _ in range(10):
            for s in (a, b_):
                for t in range(3):
                    lab.clear_sens()
                    lab.see(0, 3, 0.9, s)
                    lab.step()
                    sr_dw += float(lab.block("sr_out")[0, b2.SRO_DW])
                    hp_dw += float(lab.block("hp_out")[0, b2.HO_DW])
        dws.append((sr_dw, hp_dw))
        costs.append(lab.cost_total)
    assert dws[0][0] == pytest.approx(dws[1][0]) and dws[1][0] > 0.5 and dws[1][1] >= dws[1][0]       # 이어짐 지도의 고친 크기가 해마의 배움 값에 든다
    assert costs[1] - costs[0] >= 0.01 * dws[1][0] * 0.999                                              # 비용으로 나간다 — 에너지가 생기는 길은 없다


def test_blocks_stay_finite_and_bounded():
    s = distinct_sigs(2, 4)
    lab = Lab(n=1, seed=2, **{**PLACE, "brain2_sr": True})
    run_script(lab, 400, thrust=0.9, turn=0.4, sigs=s)
    assert np.isfinite(lab.b).all() and np.isfinite(lab.g).all()
    m = lab.block("sr_m")[0]
    assert m.min() >= 0.0 and m.max() <= 50.0


# =====================================================================================================================
# 시험 7: 집 찾기 — 먹이 자리를 떠나 돌아다닌 뒤 그쪽으로 향한다 · 오차가 돌아다닌 거리에 따라 커지고 · 표지를 보면 줄어든다
# =====================================================================================================================
def test_t7_error_grows_with_distance_walked():
    near, far = [], []
    for seed in SEEDS:
        y = Yard(seed, yard_markers(seed))
        y.stand(3)
        y.step(0.0, 0.0, ate=0.6)
        y.stand(3)
        y.goto(12.0, 0.0)
        y.stand(1)
        pts = []
        for wp in TOUR:
            y.goto(*wp)
            pts.append((y.out()[b2.PLO_PATH], y.err()))
        near.append(pts[0])
        far.append(pts[-1])
        assert pts[0][1] < pts[1][1] < pts[2][1] + 15.0 and pts[0][0] < pts[1][0] < pts[2][0]           # 걸은 거리가 늘면 오차도 는다(마지막 구간은 방향이 돌아 조금 줄 수 있다)
    assert np.mean([e for _, e in far]) > 3.0 * np.mean([e for _, e in near]) and np.mean([e for _, e in near]) < 8.0
    assert np.mean([p for p, _ in far]) > 3.0 * np.mean([p for p, _ in near])


def test_t7_heads_home_by_own_estimate_and_off_arm_does_not():
    ratios, offs, ends = [], [], []
    for seed in SEEDS:
        y = start_yard(seed)
        for wp in TOUR:
            y.goto(*wp)
        d0 = y.home_dist()
        assert d0 > 35.0 and y.bearing_err() is not None and y.bearing_err() < 0.8       # 돌아다닌 뒤에도 좋았던 곳 방향은 대체로 맞다(제 어림에서 셈)
        n = y.home_by_readout()
        ratios.append(y.home_dist() / d0)
        ends.append(y.home_dist())
        o = Yard(seed, yard_markers(seed), brain2_place=False)                            # 끈 팔: 위치 어림 없음 → 읽는 자리가 비어 방향을 못 낸다
        o.stand(3)
        o.step(0.0, 0.0, ate=0.6)
        o.stand(3)
        o.goto(12.0, 0.0)
        o.stand(4)
        for wp in TOUR:
            o.goto(*wp)
        assert not o.lab.block("pl_out").any()
        d1 = o.home_dist()
        o.home_by_readout(maxsteps=60)
        offs.append(o.home_dist() / d1)
    assert max(ratios) < 0.5 and np.mean(ratios) < 0.4, ratios                          # 읽는 방향만 보고 가서 출발 거리의 반 아래까지 왔다
    assert min(offs) > 0.97                                                              # 끈 팔은 그대로(가만히)


def test_t7_marker_resets_error_and_pull_zero_does_not_matter_here():
    """표지 M에서 6스텝: 오차가 반 아래로(위 시험 `test_marker_pulls_estimate_toward_event_place`와 같은 각본의 다른 읽기 — 표지를 본 스텝 수 · 당긴 횟수)."""
    for seed in SEEDS[:2]:
        y = start_yard(seed)
        for wp in TOUR:
            y.goto(*wp)
        e0 = y.err()
        y.goto(12.0, 0.0, tol=1.0)
        n0 = y.out()[b2.PLO_N_FIX]
        y.stand(6)
        n1 = y.out()[b2.PLO_N_FIX]
        assert n1 - n0 >= 4 and y.err() < 0.5 * e0 and y.out()[b2.PLO_PATH] < 3.0     # 표지를 본 스텝마다 당겼고 · 마지막 표지 뒤 걸은 거리 어림은 0 가까이로 돌아갔다


# =====================================================================================================================
# 시험 20: 보상 옮기기 대 길 막기 — 닫힌 고리 작은 방(방 사이를 옮겨 다니며 방마다 표지가 보인다 · 방 하나에 먹이)
#   S → L1 → L2 → S → R1 → R2 → S … (왼쪽 · 오른쪽 길을 번갈아). 먹이는 L2.
# =====================================================================================================================
ROOMS = ["S", "L1", "L2", "R1", "R2", "W"]


class Rooms:
    def __init__(self, seed: int, **kw):
        self.lab = Lab(n=1, seed=seed, **{**SR, **kw})
        self.sig = dict(zip(ROOMS, distinct_sigs(seed, len(ROOMS))))
        self.lab.body[:, b2.BI_ENERGY] = 0.5

    def visit(self, room: str, n: int = 3, ate: bool = False, looked: bool = False) -> None:
        """방 room의 표지를 n스텝 본다(ate = 첫 스텝에 먹음 · looked = 먹지는 않았지만 첫 스텝에 쓰기 문이 열려 "먹이가 없다"가 사건 칸에 적힘)."""
        lab = self.lab
        for t in range(n):
            lab.clear_sens()
            lab.see(0, 3, 0.9, self.sig[room])
            first = t == 0
            lab.gene("hp_par")[:, THETA] = -1.0 if (first and (ate or looked)) else 0.3
            lab.body[:, b2.BI_ATE] = 0.6 if (first and ate) else 0.0
            lab.body[:, b2.BI_ENERGY] = 1.0 if (first and ate) else 0.5
            lab.step()
        lab.body[:, b2.BI_ENERGY] = 0.5

    def gap(self, n: int = 12) -> None:
        for _ in range(n):
            self.lab.clear_sens()
            self.lab.step()

    def v(self) -> float:
        return float(self.lab.block("sr_out")[0, b2.SRO_V])

    def probe(self, room: str, slot: bool = False):
        """그 방을 보여 떠올린 값을 읽는다(앞서 gap으로 이어짐을 끊고, 읽은 뒤 상태를 되돌려 표를 안 건드린다). slot이면 (값, 그 방의 사건 칸 번호, 사건 칸이 떠올린 보상 rec_r)."""
        saved = (self.lab.b.copy(), self.lab.step_no)
        self.gap()
        self.visit(room, n=2)
        out = (self.v(), int(self.lab.block("sr_out")[0, b2.SRO_S]), float(self.lab.block("hp_out")[0, b2.HO_REC_R])) if slot else self.v()
        self.lab.b[...] = saved[0]
        self.lab.step_no = saved[1]
        return out

    def lap(self, arm: str, food=None) -> None:
        for room in ("S", arm + "1", arm + "2"):
            self.visit(room, ate=(food == room))

    def trained(self, laps: int = 10) -> "Rooms":
        self.lap("L", food="L2")
        for _ in range(laps):
            self.lap("L")
            self.lap("R")
        self.gap()
        return self


def test_t20_reward_moves_at_one_look_without_rewalking():
    out = []
    for seed in SEEDS:
        w = Rooms(seed).trained()
        (l0, sl, rec_l), (r0, sr_, rec_r) = w.probe("L1", slot=True), w.probe("R1", slot=True)
        m = w.lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV).copy()
        # 먹이가 오른쪽 끝으로 옮겨졌다 — 걸어 보지 않고 끝 방만 한 번씩 본다(오른쪽 끝에서 먹고 · 왼쪽 끝에서 먹이가 없음을 봄)
        w.gap()
        w.visit("R2", ate=True)
        w.gap()
        w.visit("L2", looked=True)
        w.gap()
        l1, r1 = w.probe("L1"), w.probe("R1")
        m2 = w.lab.block("sr_m")[0].reshape(b2.N_HEV, b2.N_HEV)
        out.append((l0, r0, l1, r1))
        assert l0 > 0.3 and r0 < 0.1 and l0 > 5 * r0                                     # 먹이가 왼쪽에 있을 때 왼쪽 길 어귀의 값이 높다
        assert l1 < 0.1 and r1 > 0.3 and r1 > 5 * l1                                     # 한 번 보고 나니 뒤집혔다 — L1 · R1에서 L2 · R2까지 다시 걸은 적이 없다
        assert np.array_equal(m2[[sl, sr_]], m[[sl, sr_]])                               # 길 어귀 L1 · R1 줄의 지도 M은 한 칸도 안 바뀌었다(바뀐 것은 보상 쪽 — "지도와 보상이 따로")
        assert abs(rec_l) < 0.01 and abs(rec_r) < 0.01                                   # 사건 칸 떠올리기(rec_r)는 L1 · R1의 값을 못 알려 준다(그 방에는 먹이가 없다) — 이어짐 지도가 새로 보탠 것


def test_t20_blocked_path_needs_reexperience():
    fr1, fr3, fr15 = [], [], []
    for seed in SEEDS:
        w = Rooms(seed).trained()
        v0 = w.probe("L1")
        assert v0 > 0.3
        vs = {}
        for k in range(1, 16):
            for room in ("S", "L1", "W"):                                                # 길이 막혔다 — L1 다음에 L2 대신 벽 W를 겪는다
                w.visit(room)
            w.gap()
            if k in (1, 3, 15):
                vs[k] = w.probe("L1")
        fr1.append((v0 - vs[1]) / v0)
        fr3.append((v0 - vs[3]) / v0)
        fr15.append((v0 - vs[15]) / v0)
    assert max(fr1) < 0.35 and np.mean(fr1) < 0.3, fr1                                   # 한 번 겪어서는 값이 조금만 준다(α_M 만큼)
    assert min(fr3) > np.mean(fr1) + 0.15 and min(fr15) > 0.6, (fr3, fr15)              # 되풀이해 겪어야 따라간다


def test_t20_reward_move_is_faster_than_path_block():
    """같은 "한 번 본다"에서 보상이 옮겨진 쪽은 거의 다 바뀌고(≥ 0.9) 길이 막힌 쪽은 일부만 바뀐다(< 0.35) — 사람이 보상 바꾸기를 길 바꾸기보다 잘 따라가는 꼴."""
    w = Rooms(0).trained()
    l0 = w.probe("L1")
    w.gap()
    w.visit("R2", ate=True)
    w.gap()
    w.visit("L2", looked=True)
    w.gap()
    frac_reward = (l0 - w.probe("L1")) / l0
    b = Rooms(0).trained()
    for room in ("S", "L1", "W"):
        b.visit(room)
    b.gap()
    frac_block = (l0 - b.probe("L1")) / l0
    assert frac_reward > 0.9 and frac_block < 0.35 and frac_reward > 2.5 * frac_block


def test_t20_off_and_zero_alpha_arms_lose_the_shape():
    off = Rooms(0, brain2_sr=False).trained()
    assert not off.lab.block("sr_m").any() and not off.lab.block("sr_out").any() and off.probe("L1") == 0.0     # 이어짐 지도를 끄면 값이 안 떠오른다
    z = Rooms(0, brain2_sr_alpha=0.0).trained()
    assert not z.lab.block("sr_m").any() and z.probe("L1") == 0.0 and z.probe("R1") == 0.0                      # 지도를 못 배우면 먹이를 옮겨도 길 어귀의 값은 없다
    z.gap()
    z.visit("R2", ate=True)
    z.gap()
    assert z.probe("R1") == 0.0
    # 사건 칸의 보상(rec_r)만 가진 팔은 "그 방 자체"의 값만 안다 — L1 · R1에서는 0이다(보상이 있는 방이 아니라서)
    a = Rooms(0).trained()
    a.visit("L2", n=2)
    assert float(a.lab.block("hp_out")[0, b2.HO_REC_R]) > 0.05                                                   # 보상이 있는 방에서는 사건 칸이 보상을 알려 준다
    a.gap()
    a.visit("L1", n=2)
    assert abs(float(a.lab.block("hp_out")[0, b2.HO_REC_R])) < 0.01 and a.v() > 0.3                              # L1에서 사건 칸은 0 가까이 · 이어짐 지도는 높은 값


# =====================================================================================================================
# 끄면 앞 조각 코드와 비트까지 같다 · 세계 짧은 판 · 끊고 이음 · 옛 체크포인트
# =====================================================================================================================
PINNED_SOC_300 = "ba7da2a400ec4aee9d6090e70094e7f3d7dedc34f25b46845760c8db7cc358c3"           # 조각 12나 앞(커밋 e8d890b의 코드)으로 같은 세계(small stage4 conflict brain2_soc)를 300스텝 돌린 해시
PINNED_SOC_SLEEPY_300 = "85aa241b55306a57a116f00462f10e52426e5c470181c0c08266cf71cd6c7c5c"    # 같은 코드 · 잠 문턱을 낮추고 배움 비용을 켠 세계
WORLD_SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def _hash300(**kw) -> str:
    w = World(small("stage4", "conflict", "brain2_soc", **kw))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab["soc_out"][0] + tab["soc_out"][1]
    ng = gtab["soc_assoc"][0] + gtab["soc_assoc"][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert not w.s.b2[:, nb:].any()                                    # 뒤에 덧붙은 위치 어림 · 이어짐 지도 블록은 한 칸도 안 움직였다
    return h.hexdigest()


def test_place_sr_off_is_bit_identical_to_soc_code():
    assert _hash300() == PINNED_SOC_300
    assert _hash300(brain2_cost_plast=0.001, **WORLD_SLEEPY) == PINNED_SOC_SLEEPY_300


def test_world_short_run_ledger_and_place_sr_run():
    w = World(small("stage4", "conflict", "brain2_place", brain2_cost_plast=0.001))
    w.run(500)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    tab = b2.block_table(w.cfg)
    a = w.s.alive
    assert (w.s.b2[a][:, tab["pl_out"][0] + b2.PLO_AGE] >= 1).mean() >= 0.8       # 산 개체 대부분이 돌았다(이번 스텝에 막 태어난 개체는 아직 0)
    assert (w.s.b2[a][:, tab["pl_s"][0] + b2.PLS_PATH] > 0).mean() >= 0.5         # 걸은 개체는 위치 어림이 움직였다
    assert (w.s.b2[a][:, tab["pl_ev"][0]:tab["pl_ev"][0] + tab["pl_ev"][1]] != 0).any(axis=1).mean() >= 0.3     # 사건 칸에 위치가 적힌 개체
    z = World(small("stage4", "conflict", "brain2_soc"))                          # 켜지 않으면 두 블록은 한 칸도 안 움직인다
    z.run(150)
    assert not z.s.b2[:, tab["pl_s"][0]:].any() and rel_residual(z) < 1e-9


def test_resume_equals_uninterrupted(tmp_path):
    w = World(small("stage4", "conflict", "brain2_place", **WORLD_SLEEPY))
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


def test_version9_checkpoint_loads_filled_and_continues(tmp_path):
    soc = small("stage4", "conflict", "brain2_soc", **WORLD_SLEEPY)                  # 버전 9 시절의 켠 세계: 위치 어림 · 이어짐 지도 꺼짐
    w = World(soc)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb9, ng9 = _make_old(path, w, 9, "pl_s", "sr_gain")
    w9, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb9, ng9)
    a = w9.s.alive
    assert np.array_equal(w9.s.b2[:, :nb9], w.s.b2[:, :nb9]) and np.array_equal(w9.s.b2g[:, :ng9], w.s.b2g[:, :ng9])
    assert not w9.s.b2[:, nb9:].any()                                  # 새 상태 블록은 0
    d = b2.gene_defaults(w9.cfg, False)
    assert (w9.s.b2g[a, ng9:] == d[ng9:]).all()                        # 새 유전자 블록은 넘어온 개체의 기본값
    w10, meta10 = ckpt.load(ref)
    assert meta10["b2_filled_from"] is None
    w9.run(120)
    w10.run(120)                                                       # 꺼져 있으면 이어 돈 행동이 버전 10 줄에서 이어 돈 것과 같다
    for name in w9.state_arrays():
        if name == "b2":
            assert np.array_equal(w9.s.b2[:, :nb9], w10.s.b2[:, :nb9])
        elif name == "b2g":
            assert np.array_equal(w9.s.b2g[:, :ng9], w10.s.b2g[:, :ng9])
        else:
            assert np.array_equal(getattr(w9.s, name), getattr(w10.s, name)), name
    assert rel_residual(w9) < 1e-9
    on_cfg = small("stage4", "conflict", "brain2_place", brain2_sr_gain=0.4, **WORLD_SLEEPY)
    on, _ = ckpt.load(path, cfg=on_cfg)                                # 같은 체크포인트에서 둘을 켠다 — 새 유전자는 분기한 설정의 처음 값
    assert on.s.b2_l[b2.L_SW_PLACE] == 1 and on.s.b2_l[b2.L_SW_SR] == 1
    gt = b2.block_table(on.cfg, genes=True)
    assert np.allclose(on.s.b2g[on.s.alive, gt["sr_gain"][0]], 0.4)
    on.run(150)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_older_checkpoints_still_load(tmp_path):
    w = World(small("stage4", "conflict", "brain2"))                   # 버전 3 시절의 켠 세계
    w.run(100)
    path = ckpt.save(w, tmp_path / "ck")
    _make_old(path, w, 3, "am_w", "am_us")
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_place"))      # 버전 3 줄에서 위치 어림 · 이어짐 지도까지 켠다
    on.run(100)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(small("stage4", "conflict", "brain2_place"))
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)


def test_place_value_adds_to_recalled_value_only_when_on():
    """조건 장소 선호(brain2_place_val): 좋았던 곳에 가까울수록 떠올린 값이 세기 × 보상 × exp(−거리 ÷ 폭)만큼 오르고, 0이면 옛 값과 비트까지 같다. 타고난 보상은 안 바뀐다."""
    (a,) = distinct_sigs(0, 1)

    def one(val, dist, has=1.0):
        lab = Lab(n=1, seed=0, **SR, brain2_place=True, brain2_hipp_refr=0, brain2_place_val=val)
        lab.body[:, b2.BI_ENERGY] = 0.5
        for _ in range(4):
            lab.clear_sens()
            lab.see(0, 3, 0.9, a)
            lab.step()
        o = lab.block("pl_out")[0]
        o[b2.PLO_HAS], o[b2.PLO_R], o[b2.PLO_DIST] = has, 0.6, dist
        lab.clear_sens()
        lab.see(0, 3, 0.9, a)
        lab.step()
        return float(lab.block("sr_s")[0, b2.SRS_V]), float(lab.block("rew")[0, b2.R_TOT])
    s_off, r_off = one(0.0, 5.0)
    s_near, r_near = one(1.0, 5.0)
    s_far, _ = one(1.0, 80.0)
    s_none, _ = one(1.0, 5.0, has=0.0)
    assert s_near - s_off == pytest.approx(0.6 * np.exp(-5.0 / 27.0), abs=1e-6)
    assert s_off < s_far < s_near                       # 멀수록 작다
    assert s_none == s_off and r_near == r_off          # 좋았던 곳이 없으면 그대로 · 타고난 보상은 안 닿는다
