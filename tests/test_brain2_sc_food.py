"""상구가 먹이도 본다(brain2_sc_food) · 허기 이득(brain2_sc_hunger_gain) 시험.

먹이가 그 방위에서 가장 가까운 것인 칸이 상구 후보가 되고, 이기면 향하기 반사가 그 방위로 돈다(추력은 안 건드린다).
뇌만 떼어 `Lab`으로 먹이 시야(obs 채널 0)를 각본으로 넣는다. 짠 뒤 아직 돌려 보지 않았다.

    NUMBA_NUM_THREADS=3 python3 -m pytest -q tests/test_brain2_sc_food.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import ACT_THRUST, ACT_TURN, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

S = 8
AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
SC = dict(AMYG, brain2_sc=True)
W_NAMES = ("near", "move", "hurt", "touch", "face", "amyg", "hipp", "nov", "cortex")


def mk(seed: int = 0, **kw) -> Lab:
    return Lab(n=1, seed=seed, **{**SC, **kw})


def only_near(lab: Lab, orient: float = 0.0) -> None:
    """두드러짐 무게는 가까움만 1 · 감점 0 · 향하기는 주어진 값(깨끗한 겨루기만 본다)."""
    vec = np.zeros(b2.N_SCW)
    vec[W_NAMES.index("near")] = 1.0
    lab.gene("sc_w")[:, :] = vec
    lab.gene("sc_inh")[:, b2.SCI_PEN] = 0.0
    lab.gene("sc_orient")[:, :] = orient


def food_obs(lab: Lab, **sector_c) -> np.ndarray:
    """먹이 시야 채널 0에 {s<칸>: 가까움}을 넣은 obs(음수면 독 쪽 — 절댓값을 읽는다)."""
    obs = np.zeros((1, lab.obs.shape[1]), dtype=np.float32)
    for k, c in sector_c.items():
        obs[0, int(k[1:])] = c
    return obs


def run(lab: Lab, obs, steps: int = 1, **kw) -> np.ndarray:
    lab.u_fixed = np.zeros((1, lab.act.shape[1]), dtype=np.float32)      # 겉질의 제안 0 — 돌기 명령은 반사만
    out = None
    for _ in range(steps):
        out = lab.step(obs=obs, **kw)
    return out


def scout(lab: Lab) -> np.ndarray:
    return lab.block("sc_out")[0]


def test_defaults_off_and_slots_appended_at_the_end():
    cfg = Config()
    assert cfg.brain2_sc_food is False and cfg.brain2_sc_hunger_gain == 0.0
    assert b2._BQ[-3:] == ["brain2_sc_food", "brain2_sc_hunger_gain", "brain2_sc_orient_mix"] and b2.BQ_SC_FOOD == len(b2._BQ) - 3
    assert cfg.brain2_sc_orient_mix is False
    assert len(b2.pack_brain_params(mk().cfg)) == len(b2._BQ)
    assert b2.SCO_FWIN == 14 < b2.N_SCO                                  # 상태 블록 크기는 그대로(14번 칸은 늘 자리만이었다)
    with pytest.raises(ValueError, match="brain2_sc_hunger_gain"):
        Config.from_dict({**Config().to_dict(), "brain2_sc_hunger_gain": -0.1})


def test_off_ignores_food_even_with_hunger_gain():
    base = mk()
    ref = mk()
    gained = mk(brain2_sc_hunger_gain=5.0)                               # 켜짐 스위치가 꺼져 있으면 허기 이득은 아무 일도 안 한다
    for lab in (base, ref, gained):
        only_near(lab)
    body = np.zeros((1, b2.N_BI))
    body[0, b2.BI_ENERGY] = 0.1
    for _ in range(3):
        run(base, food_obs(base, s2=0.9, s5=0.7), body=body)
        run(ref, food_obs(ref), body=body)
        run(gained, food_obs(gained, s2=0.9, s5=0.7), body=body)
        assert np.array_equal(scout(base), scout(ref)) and np.array_equal(scout(gained), scout(ref))
        assert scout(base)[b2.SCO_WIN] == 0.0 and scout(base)[b2.SCO_FWIN] == 0.0
        assert np.array_equal(base.block("sc_sal"), ref.block("sc_sal"))


def test_on_food_only_sector_wins_and_orienting_turns_toward_it():
    off, on = mk(), mk(brain2_sc_food=True)
    only_near(off, 0.3)
    only_near(on, 0.3)
    nci = int(on.groups[2:, 1].sum())
    for sector in (0, 7):
        run(off, food_obs(off, **{f"s{sector}": 0.8}))
        out = run(on, food_obs(on, **{f"s{sector}": 0.8}))
        assert off.act[0, ACT_TURN] == 0.0 and scout(off)[b2.SCO_FWIN] == 0.0
        so = scout(on)
        assert so[b2.SCO_FWIN] == sector + 1.0 and so[b2.SCO_WIN] == 0.0   # 먹이 칸이 이겼다 · 개체를 읽는 쪽은 주목 없음
        th = float(on.ex[b2.N_ZS * b2.N_SIG + b2.N_CTX * (nci + 1) + S + sector])
        assert np.sign(out[0, ACT_TURN]) == np.sign(th) != 0
        assert abs(out[0, ACT_TURN]) == pytest.approx(0.3 * abs(th) * min(1.0, so[b2.SCO_PRE]), rel=1e-4)
        assert out[0, ACT_THRUST] == 0.0                                 # 추력에는 안 닿는다(제안 0 그대로)
    assert run(on, food_obs(on, s7=0.8))[0, ACT_TURN] > 0.0 > run(on, food_obs(on, s0=0.8))[0, ACT_TURN]


def test_on_food_competes_with_agent_by_closeness_on_the_same_scale():
    on = mk(brain2_sc_food=True)
    only_near(on)
    rng = np.random.default_rng(3)
    on.clear_sens()
    on.see(0, 2, 0.5, rng.normal(0, 0.5, 8))                             # 칸 2에 개체(가까움 0.5)
    run(on, food_obs(on, s5=0.9))                                        # 칸 5에 더 가까운 먹이 → 먹이 칸이 이긴다
    assert scout(on)[b2.SCO_FWIN] == 6.0 and scout(on)[b2.SCO_WIN] == 0.0
    run(on, food_obs(on, s5=0.3))                                        # 먹이가 더 멀면 개체 칸이 이긴다
    assert scout(on)[b2.SCO_WIN] == 3.0 and scout(on)[b2.SCO_FWIN] == 0.0
    on.clear_sens()
    on.see(0, 5, 0.4, rng.normal(0, 0.5, 8))                             # 같은 칸에서 개체가 먹이보다 가까우면 개체 칸 그대로
    run(on, food_obs(on, s5=0.2))
    assert scout(on)[b2.SCO_WIN] == 6.0 and scout(on)[b2.SCO_FWIN] == 0.0
    on.clear_sens()
    run(on, food_obs(on, s4=0.05))                                       # 문턱(brain2_amyg_near 0.1) 아래 먹이는 후보가 못 된다
    assert scout(on)[b2.SCO_FWIN] == 0.0 and scout(on)[b2.SCO_WIN] == 0.0


def test_food_win_gets_inhibition_of_return_like_an_agent():
    on = mk(brain2_sc_food=True)
    only_near(on)
    on.gene("sc_inh")[:, b2.SCI_PEN] = 0.5
    run(on, food_obs(on, s3=0.8, s4=0.78))
    assert scout(on)[b2.SCO_FWIN] == 4.0                                 # 첫 스텝: 더 센 칸 3
    run(on, food_obs(on, s3=0.8, s4=0.78))
    assert scout(on)[b2.SCO_FWIN] == 5.0 and scout(on)[b2.SCO_SHIFT] == 1.0   # 방금 본 칸은 감점 → 시선이 칸 4로 옮겨 간다(개체 칸과 같은 규칙)


def test_hunger_gain_scales_food_salience_only_when_hungry():
    k = 3.0
    lab0, lab1 = mk(brain2_sc_food=True), mk(brain2_sc_food=True, brain2_sc_hunger_gain=k)
    for lab in (lab0, lab1):
        only_near(lab)
    setpoint = float(lab1.gene("setpoint")[0, 0])
    for energy in (setpoint, 0.25):                                      # 배부름(허기 0)과 배고픔
        body = np.zeros((1, b2.N_BI))
        body[0, b2.BI_ENERGY] = energy
        run(lab0, food_obs(lab0, s1=0.6), body=body)
        run(lab1, food_obs(lab1, s1=0.6), body=body)
        hunger = max(setpoint - energy, 0.0)
        assert scout(lab0)[b2.SCO_PRE] == pytest.approx(0.6, rel=1e-5)
        assert scout(lab1)[b2.SCO_PRE] == pytest.approx(0.6 * (1.0 + k * hunger), rel=1e-5)
    assert scout(lab1)[b2.SCO_PRE] > scout(lab0)[b2.SCO_PRE]
    lab1.clear_sens()                                                    # 개체 칸 두드러짐에는 허기 이득이 안 닿는다
    lab1.see(0, 1, 0.6, np.random.default_rng(1).normal(0, 0.5, 8))
    run(lab1, food_obs(lab1), body=body)
    assert scout(lab1)[b2.SCO_PRE] == pytest.approx(0.6, rel=1e-5) and scout(lab1)[b2.SCO_WIN] == 2.0


def _world(**kw) -> World:
    return World(small("stage4", "conflict", "brain2_sc", brain2_hipp_oxt_floor=0.3, brain2_cost_plast=0.001, **kw))


def test_world_off_is_identical_and_on_closes_energy_ledger():
    a, b = _world(), _world(brain2_sc_hunger_gain=3.0)                   # 켜짐 스위치가 꺼져 있으면 허기 이득을 줘도 같은 세계
    a.run(60)
    b.run(60)
    assert a.state_hash() == b.state_hash()
    on = _world(brain2_sc_food=True, brain2_sc_hunger_gain=1.0)
    seen = False
    fw = b2.block_table(on.cfg)["sc_out"][0] + b2.SCO_FWIN
    for _ in range(10):
        on.run(30)
        al = on.s.alive
        seen = seen or bool((on.s.b2[al][:, fw] > 0.0).any())
    on.check_sane()
    assert seen, "먹이 칸이 한 번도 안 이겼다"
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all()


def test_orient_mix_overrides_a_saturated_turn_command():
    """섞기(brain2_sc_orient_mix): 겉질 제안이 오른쪽 끝(−1)으로 꽉 차 있어도 반사 몫 w가 0.5를 넘으면 왼쪽 먹이 쪽으로 돈다. 더하기(옛 꼴)에서는 못 바꾼다.
    돌기 = (1 − w) × 명령 + w × sin(방위) · w = 유전자 × min(1, 두드러짐). 유전자 0이면 섞기도 명령 그대로."""
    outs = {}
    for name, kw, orient in (("add", {}, 0.8), ("mix", dict(brain2_sc_orient_mix=True), 0.8), ("mix0", dict(brain2_sc_orient_mix=True), 0.0)):
        lab = mk(brain2_sc_food=True, **kw)
        only_near(lab, orient=orient)
        lab.gene("sc_w")[:, W_NAMES.index("near")] = 2.0                 # 두드러짐 2 × 0.9 ≥ 1 → w = 유전자
        lab.u_fixed = np.zeros((1, lab.act.shape[1]), dtype=np.float32)
        lab.u_fixed[0, ACT_TURN] = -1.0
        out = None
        for _ in range(3):
            out = lab.step(obs=food_obs(lab, s7=0.9))
        sc = scout(lab)
        assert sc[b2.SCO_FWIN] == 8.0 and sc[b2.SCO_SIN] > 0.5           # 맨 왼쪽 칸의 먹이
        outs[name] = (float(out[0, ACT_TURN]), float(sc[b2.SCO_SIN]), float(sc[b2.SCO_TURN]))
    cmd = outs["mix0"][0]
    assert cmd < -0.5 and outs["mix0"][2] == 0.0                         # 유전자 0: 겉질 명령 그대로(오른쪽)
    assert outs["add"][0] < 0.0                                          # 더하기: 방향 못 바꿈
    t, sin_, tilt = outs["mix"]
    assert t > 0.0                                                       # 섞기: 왼쪽으로
    assert abs(t - (0.2 * cmd + 0.8 * sin_)) < 1e-5 and abs(tilt - (t - cmd)) < 1e-5
