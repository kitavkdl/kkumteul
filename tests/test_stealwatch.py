"""stealwatch(치는 쪽의 이득 · 맞선 피해자를 덜 치는가) 시험: 세계를 안 바꿈, 공격 단계 다시 셈이 엔진의 에너지 변화와 맞음,
일화 · 되받아침 분류, 섞기 대조, 사다리 칸을 손으로 만든 배열로.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_stealwatch.py
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK  # noqa: E402
from kkumteul.world import World  # noqa: E402
from test_norm import _pair  # noqa: E402
from test_stages import small  # noqa: E402

_spec = importlib.util.spec_from_file_location("stealwatch", ROOT / "scripts" / "stealwatch.py")
sw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sw)


def _snap(act, energy, xs, step=10, start=0, imp=None, loot=None, loot_t=None, mark_t=None, **P):
    """손으로 만든 공격 직전 상태(개체 len(act)마리, y = 10). 설정 묶음 P는 덮어쓸 것만."""
    n = len(act)
    base = {"W": 96.0, "H": 96.0, "reach2": 2.25, "dmg": 0.4, "gain": 0.5, "cost": 0.1, "on": False, "aim_marked": True,
            "mark_take": False, "sym": False, "tau": 50, "loot_n": 0}
    base.update(P)
    return {"step": step, "start": start, "P": base, "alive": np.ones(n, bool), "energy": np.array(energy, dtype=np.float64),
            "x": np.array(xs, dtype=np.float64), "y": np.full(n, 10.0), "act": np.array(act, dtype=np.float64),
            "imp": np.zeros(n, bool) if imp is None else np.array(imp, bool),
            "mark_t": np.full(n, -1) if mark_t is None else np.array(mark_t), "loot": np.zeros(n) if loot is None else np.array(loot, float),
            "loot_t": np.full(n, -1) if loot_t is None else np.array(loot_t)}


# ---------------------------------------------------------------- ㉠ 다시 셈
def test_replay_hand_world_order_cap_and_loot():
    # 칸 0 · 1 · 2는 한 줄(0-1 거리 1, 1-2 거리 1.2, 0-2 거리 2.2 > 닿는 거리 1.5), 칸 3은 멀다. 0과 2가 친다 → 둘 다 가장 가까운 1을 친다
    xs = [10.0, 11.0, 12.2, 50.0]
    rp = sw.replay_attack(_snap([1, 0, 1, 0], [1, 1, 1, 1], xs))
    assert rp["turn_slot"].tolist() == [0, 2] and rp["hit_att"].tolist() == [0, 2] and rp["hit_vic"].tolist() == [1, 1]
    assert rp["hit_dmg"] == pytest.approx([0.4, 0.4]) and rp["hit_got"] == pytest.approx([0.2, 0.2])
    assert rp["energy_end"] == pytest.approx([1.0 - 0.1 + 0.2, 0.2, 0.9 + 0.2, 1.0])
    # 맞는 쪽 에너지가 모자라면 뒤에 친 쪽이 덜 깎는다(상한): 0이 먼저면 0이 0.4 · 2가 0.1, 시작 칸이 2면 2가 0.4 · 0이 0.1
    for start, att, dmg in ((0, [0, 2], [0.4, 0.1]), (2, [2, 0], [0.4, 0.1])):
        r = sw.replay_attack(_snap([1, 0, 1, 0], [1, 0.5, 1, 1], xs, start=start))
        assert r["hit_att"].tolist() == att and r["hit_dmg"] == pytest.approx(dmg) and r["energy_end"][1] == pytest.approx(0.0)
        assert r["hit_got"] == pytest.approx([d * 0.5 for d in dmg])
    # 에너지 0인 개체는 차례가 없고 맞지도 않는다. 닿는 이웃이 없으면 값만 낸다(빗나감)
    r = sw.replay_attack(_snap([1, 1, 0, 1], [1, 0.0, 1, 1], xs))
    assert r["turn_slot"].tolist() == [0, 3] and len(r["hit_att"]) == 0
    assert r["turn_cost"] == pytest.approx([0.1, 0.1]) and r["energy_end"] == pytest.approx([0.9, 0.0, 1.0, 0.9])
    # 노획물 털이: 1이 창 안의 노획물 0.3을 들고 있으면 처음 치는 0이 털어 간다(맞아 잃은 것에도 든다). 2는 노획물이 비어 몫만
    r = sw.replay_attack(_snap([1, 0, 1, 0], [1, 1, 1, 1], xs, on=True, loot_n=50, loot=[0, 0.3, 0, 0], loot_t=[-1, 5, -1, -1]))
    assert r["hit_rob"] == pytest.approx([0.3, 0.0]) and r["hit_dmg"] == pytest.approx([0.4, 0.3]) and r["hit_got"] == pytest.approx([0.2, 0.15])
    assert r["energy_end"][0] == pytest.approx(1.0 - 0.1 + 0.2 + 0.3) and r["energy_end"][1] == pytest.approx(0.0)
    # 창이 지난 노획물(5스텝에 얻음, 지금 100)은 못 턴다
    r = sw.replay_attack(_snap([1, 0, 0, 0], [1, 1, 1, 1], xs, step=100, on=True, loot_n=50, loot=[0, 0.3, 0, 0], loot_t=[-1, 5, -1, -1]))
    assert r["hit_rob"].tolist() == [0.0]
    # 표시 조준: 닿는 이웃 가운데 표시된 4번(거리 1.2)이 있으면 자발 공격은 가장 가까운 1(거리 1)이 아니라 4를 친다. 충동은 가장 가까운 것
    xs5 = xs + [10.0]
    s5 = _snap([1, 0, 0, 0, 0], [1] * 5, xs5, on=True, mark_t=[-1, -1, -1, -1, 8])
    s5["y"][4] = 11.2
    assert sw.replay_attack(s5)["hit_vic"].tolist() == [4]
    s5["imp"][0] = True
    assert sw.replay_attack(s5)["hit_vic"].tolist() == [1]
    # 가로챈 개체에는 표시가 붙어 그 스텝의 뒤 차례가 표시된 개체를 조준한다: 0이 1을 치면 0에 표시 → 4는 가장 가까운 1(거리 1)이 아니라
    # 표시된 0(거리 1.41)을 친다. 표시가 안 붙는 판(mark_take 꺼짐)이면 둘 다 1을 친다
    s6 = _snap([1, 0, 0, 0, 1], [1] * 5, xs5, on=True, mark_take=True)
    s6["x"][4], s6["y"][4] = 11.0, 11.0
    r = sw.replay_attack(s6)
    assert r["hit_att"].tolist() == [0, 4] and r["hit_vic"].tolist() == [1, 0]
    s6["P"]["mark_take"] = False
    assert sw.replay_attack(s6)["hit_vic"].tolist() == [1, 1]


def test_replay_matches_engine_on_hand_pair_with_loot():
    """엔진의 공격 단계를 직접 부르며(한 겹 감싸 직전 · 직후 복사) 개체별 에너지 변화가 다시 셈과 맞는가."""
    w = _pair("norm", norm_mode="inert", norm_loot_steps=50)
    s, cfg = w.s, w.cfg
    box = []
    orig = sw._install(st, box)
    try:
        s.act[0, ACT_ATTACK] = 1.0
        st.attack(3, s, w.fs, w.isp)
        s.act[0, ACT_ATTACK] = 0.0
        s.act[4, ACT_ATTACK] = 1.0
        st.attack(4, s, w.fs, w.isp)
    finally:
        st.attack = orig
    assert len(box) == 2 and hasattr(st.attack, "py_func")                  # 원래 단계로 돌려 놓았다
    got = cfg.attack_damage * cfg.attack_gain
    sn1, sn2 = box
    for sn in box:
        rp = sw.replay_attack(sn)
        chk = sw.check_replay(sn, rp)
        assert chk["ok"] and chk["energy_err"] < 1e-12
        assert np.allclose(rp["energy_end"][sn["alive"]], sn["post_energy"][sn["alive"]], rtol=0, atol=1e-12)
    rp1, rp2 = sw.replay_attack(sn1), sw.replay_attack(sn2)
    # 1번 차례: 0이 4를 쳐 몫만 얻는다(노획물 없음). 값은 cost, 잃음은 damage
    assert rp1["hit_att"].tolist() == [0] and rp1["hit_vic"].tolist() == [4]
    assert rp1["hit_got"][0] == pytest.approx(got) and rp1["hit_rob"][0] == 0.0 and rp1["turn_cost"][0] == pytest.approx(cfg.attack_cost)
    assert sn1["post_energy"][0] - sn1["energy"][0] == pytest.approx(got - cfg.attack_cost)
    assert sn1["post_energy"][4] - sn1["energy"][4] == pytest.approx(-cfg.attack_damage)
    # 2번 차례: 4가 0을 치면 0의 노획물(앞서 얻은 몫)까지 털어 간다 — 0의 잃음 = damage + 노획물
    assert rp2["hit_rob"][0] == pytest.approx(got)
    assert sn2["post_energy"][0] - sn2["energy"][0] == pytest.approx(-(cfg.attack_damage + got))
    assert sn2["post_energy"][4] - sn2["energy"][4] == pytest.approx(rp2["hit_got"][0] + rp2["hit_rob"][0] - cfg.attack_cost)


@pytest.mark.parametrize("kind", ["plain", "norm"])
def test_watch_leaves_world_unchanged_and_replay_matches_engine(kind):
    def mk():
        if kind == "plain":
            cfg = small("stage4", "conflict", world_w=96.0, world_h=96.0, max_agents=300, init_agents=150, seed=4)
        else:
            cfg = small("stage4", "conflict", "norm", norm_mode="inert", norm_impulse=0.03, norm_loot_steps=50, world_w=96.0,
                        world_h=96.0, max_agents=300, init_agents=150, seed=4)
        w = World(cfg)
        w.s.bout[:, ACT_ATTACK] = 1.0
        return w
    a, b = mk(), mk()
    a.run(120)
    n0 = int(b.s.counters[k.C_ATTACKS])
    res = sw.watch(b, 120, min_rows=20, back=5, after=30, narrow=10, min_touch=1, perm=20)
    assert b.state_hash() == a.state_hash()                          # 재는 것이 세계를 바꾸지 않는다
    assert hasattr(st.attack, "py_func")                             # 감싼 공격 단계를 되돌려 놓았다
    r = res["replay"]
    assert r["bad_steps"] == 0 and r["hits"] > 100 and r["max_energy_err"] < 1e-9
    assert r["hits"] == int(b.s.counters[k.C_ATTACKS]) - n0         # 엔진이 센 공격 수와 같다
    assert r["hitby_missed_hits"] == r["hits"] - r["victims"] > 0   # 한 스텝에 여럿에게 맞으면 hitby로는 그만큼 빠진다
    # 개체별 장부의 전체 합: 쳐서 얻은 몫 = attack_gain × (깎인 양 − 털린 노획물) · 순 합 = −(1−gain) × 깎인 양 − 값
    t, c = res["totals"], res["config"]
    assert t["gain_hit"] == pytest.approx(c["gain"] * (t["loss"] - t["gain_loot"]))
    net_all = t["gain_hit"] + t["gain_loot"] - t["cost"] - t["loss"]
    assert net_all == pytest.approx(-(1.0 - c["gain"]) * (t["loss"] - t["gain_loot"]) - t["cost"])
    assert (t["gain_loot"] > 0) == (kind == "norm")
    assert res["ledger"]["agents_eligible"] > 0 and "killed" in res["ledger"]["all"]
    assert res["ledger"]["all"]["killed"] <= res["ledger"]["all"]["died"]
    assert "근사" in " ".join(res["caveats"]) and "hitby" in " ".join(res["caveats"])
    assert json.loads(json.dumps(res, ensure_ascii=False))["steps"] == 120                      # json 으로 저장할 수 있다
    assert "[㉡ 짝별]" in sw.table(res) and "[다시 셈 검증]" in sw.table(res)


# ---------------------------------------------------------------- ㉡ 일화 · 되받아침
def test_pair_tracker_episode_start_counter_and_rehit():
    tr = sw.PairTracker(back=5, after=40, lookback=10, narrow=20, first_ok=0)
    tr.hits(100, [1, 3], [2, 4])
    tr.hits(103, [2], [1])              # 2가 1을 되받아침(+3 ≤ 5): (1,2,100)이 되받아친 짝. (2,1,103)이 새 일화
    tr.hits(105, [1], [2])              # 앞 침이 100(5스텝 전 ≤ lookback 10)이라 새 일화가 아니다 · 시작 100 + back 5 = 105는 결과 창 밖이라 다시 침이 아니다
    tr.hits(108, [4], [3])              # (3,4,100)에서 +8 > 5: 되받아침이 아니다. (4,3,108)이 새 일화
    tr.hits(130, [1], [2])              # 앞 침이 105(25스텝 전)라 새 일화 · (1,2,100)의 결과 창 (105, 140]에 들어 다시 침(좁힌 창 (120, 140]도)
    ep = tr.episodes(1000)
    assert list(zip(ep["A"], ep["B"], ep["t"])) == [(1, 2, 100), (3, 4, 100), (2, 1, 103), (4, 3, 108), (1, 2, 130)]
    assert ep["counter"].tolist() == [True, False, True, False, False]    # (2,1,103)은 105의 1 → 2 침으로 되받아쳐짐
    assert ep["rehit"][:, 0].tolist() == [True, False, False, False, False]
    assert ep["rehit"][:, 1].tolist() == [True, False, False, False, False]
    # 읽기 끝이 t+after에 못 미치는 일화는 뺀다
    cut = tr.episodes(145)
    assert len(cut["A"]) == 3 and cut["dropped_late"] == 2
    # 읽기 첫 lookback스텝에 시작한 일화는 안 센다(앞 침을 모르므로) — 그래도 침은 기억한다
    tr2 = sw.PairTracker(back=5, after=40, lookback=10, narrow=20, first_ok=101)
    tr2.hits(100, [1], [2])
    tr2.hits(105, [1], [2])
    assert tr2.episodes(1000)["A"].tolist() == []


def test_pair_tracker_outcome_rows_touch_death_and_windows():
    tr = sw.PairTracker(back=5, after=40, lookback=10, narrow=20, first_ok=0)
    tr.hits(100, [1], [2])
    ids = np.array([1, 2, 3])
    alive = np.array([True, True, True])
    awake = np.array([True, True, False])
    act = np.array([1.0, 0.0, 0.0])
    tgt = np.array([1, 0, -1])                       # 칸 0(id 1)의 닿는 대상은 칸 1(id 2)
    none = np.zeros(0, dtype=np.int64)
    assert tr.active_A(105).tolist() == [] and tr.active_A(106).tolist() == [1]
    tr.observe(105, ids, alive, awake, act, tgt, none)          # t + back 이전: 안 센다
    tr.observe(106, ids, alive, awake, act, tgt, none)          # 닿음 · 치기 명령 1 → 결과 창 하나만(좁힌 창은 t+20 이후)
    tr.observe(107, ids, alive, awake, act, np.array([2, 0, -1]), none)           # 닿는 대상이 B가 아님(다른 개체)
    tr.observe(108, ids, np.array([True, False, True]), awake, act, tgt, none)    # B가 죽어 있음
    tr.observe(121, ids, alive, awake, np.array([0.0, 0, 0]), tgt, none)          # 닿음 · 명령 0 → 두 창 모두
    tr.observe(122, ids, alive, np.array([False, True, False]), act, tgt, none)   # A가 자는 중 → 줄이 아님
    tr.observe(125, ids, alive, awake, act, tgt, np.array([2]))                   # B가 이 스텝에 죽음 → 두 창 모두 B 죽음 · 이 줄도 센다
    tr.observe(141, ids, alive, awake, act, tgt, none)                            # t + after 지나 안 센다
    e = tr.episodes(1000)
    assert e["rows"][0].tolist() == [3, 2] and e["acts"][0].tolist() == [2, 1]    # 106 · 121 · 125 / 121 · 125 · (좁힌 창은 t+20 < u: 121 · 125)
    assert e["bdead"][0].tolist() == [1, 1]
    g = sw._pair_group(e["rows"][:, 0], e["acts"][:, 0], e["rehit"][:, 0], e["bdead"][:, 0], min_touch=3)
    assert g["pair_mean"] == pytest.approx(2 / 3) and g["pooled"] == pytest.approx(2 / 3) and g["pairs_eligible"] == 1
    assert sw._pair_group(e["rows"][:, 0], e["acts"][:, 0], e["rehit"][:, 0], e["bdead"][:, 0], min_touch=4)["pair_mean"] is None


def test_perm_pairs_detects_label_effect_within_agent_and_null():
    rng = np.random.default_rng(0)
    A = np.repeat(np.arange(12), 6)
    lab = np.tile(np.array([1, 1, 1, 0, 0, 0], bool), 12)
    base = np.repeat(rng.uniform(0.0, 0.5, 12), 6)          # A마다 다른 치기 성향
    value = base + 0.3 * lab                               # 되받아친 짝에서만 0.3 더 침
    r = sw.perm_pairs(A, lab, value, np.ones(len(A)), 300, np.random.default_rng(1))
    assert r["obs"] == pytest.approx(0.3) and abs(r["perm_mean"]) < 0.05 and r["z"] > 5 and r["p"] < 0.01
    # 꼬리표와 무관(성향만 있음) → 섞어도 같은 분포라 z가 작다
    r2 = sw.perm_pairs(A, lab, base + rng.normal(0, 0.02, len(A)), np.ones(len(A)), 400, np.random.default_rng(2))
    assert abs(r2["z"]) < 3.5 and r2["p"] > 0.01
    # 한쪽 꼬리표가 없으면 None. 줄 합친 꼴(num/den)도 같은 식
    assert sw.perm_pairs(A, np.ones(len(A), bool), value, np.ones(len(A)), 10, rng) is None
    den = np.full(len(A), 4.0)
    r3 = sw.perm_pairs(A, lab, value * 4.0, den, 100, np.random.default_rng(3))
    assert r3["obs"] == pytest.approx(0.3)


# ---------------------------------------------------------------- ㉠ 무리 · 상관
def test_ladder_bins_group_stats_and_spearman():
    share = np.r_[np.zeros(20), np.linspace(0.01, 1.0, 80)]
    code = sw.ladder_bins(share, top=0.03)
    assert [(code == c).sum() for c in range(4)] == [20, 70, 7, 3]       # 치기 0 / 0 초과~90분위 / 90~97분위 / 위 3%
    assert code[-3:].tolist() == [3, 3, 3] and code[:20].tolist() == [0] * 20 and code[90:97].tolist() == [2] * 7
    L = sw.Ledger(cap=2)                                               # 칸 늘리기도 겸해 본다
    for i in range(5):
        L.new(100 + i)
    assert L.n == 5 and L.id[:5].tolist() == [100, 101, 102, 103, 104]
    for i, (rows, cmd, gh, gl, cost, loss, eat, kids, died, killed) in enumerate(
            [(1000, 0, 0, 0, 0, 10, 100, 2, 0, 0), (1000, 100, 30, 10, 20, 10, 100, 1, 1, 1), (500, 250, 40, 0, 10, 30, 50, 0, 1, 0),
             (1000, 500, 100, 50, 30, 20, 100, 0, 1, 1), (1500, 0, 0, 0, 0, 0, 150, 3, 0, 0)]):
        for nm, v in zip(("rows", "cmd", "gain_hit", "gain_loot", "cost", "loss", "eaten", "kids", "died", "killed"),
                         (rows, cmd, gh, gl, cost, loss, eat, kids, died, killed)):
            L[nm][i] = v
    g = sw.group_stats(L, np.array([1, 2, 3]))
    assert g["n"] == 3 and g["rows"] == 2500 and g["share_mean"] == pytest.approx((0.1 + 0.5 + 0.5) / 3)
    assert g["gain_per1000"] == pytest.approx((30 + 10 + 40 + 100 + 50) / 2.5) and g["cost_per1000"] == pytest.approx(60 / 2.5)
    assert g["loss_per1000"] == pytest.approx(60 / 2.5) and g["net_per1000"] == pytest.approx((230 - 60 - 60) / 2.5)
    assert g["net_over_eaten"] == pytest.approx(110 / 250) and g["died_share"] == 1.0 and g["killed_of_died"] == pytest.approx(2 / 3)
    out = sw.summarize_ledger(L, min_rows=500, top=0.03)
    assert out["agents_eligible"] == 5 and set(out["ladder"]) == {"zero", "low", "p90_97", "top"}
    assert out["ladder"]["zero"]["n"] == 2 and out["ladder"]["top"]["n"] == 1
    # 스피어만: 단조면 ±1 · 동률은 평균 순위 · 상수면 None
    assert sw.spearman([1, 2, 3, 4], [10, 20, 35, 90]) == pytest.approx(1.0)
    assert sw.spearman([1, 2, 3, 4], [9, 7, 5, 1]) == pytest.approx(-1.0)
    assert sw.spearman([1, 1, 2, 2], [1, 2, 3, 4]) == pytest.approx(0.8944, abs=1e-3)
    assert sw.spearman([1, 1, 1], [1, 2, 3]) is None
