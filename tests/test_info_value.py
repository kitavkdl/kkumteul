"""정보의 값 손셈 관문(info_value)의 과녁·회전·무리 나누기·셈 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_info_value.py
"""
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import info_value as iv  # noqa: E402


def test_nearest_delta_goes_the_short_way_round_the_torus():
    dx, dy, d = iv.nearest_delta(np.array([98.0, 50.0]), np.array([50.0, 50.0]),
                                 np.array([2.0, 60.0]), np.array([50.0, 50.0]), 100.0, 100.0)
    assert np.allclose(dx, [4.0, 10.0]) and np.allclose(dy, [0.0, 0.0]) and np.allclose(d, [4.0, 10.0])
    _, _, d0 = iv.nearest_delta(np.array([1.0]), np.array([1.0]), np.array([]), np.array([]), 100.0, 100.0)
    assert np.isinf(d0[0])


def test_steer_turns_toward_the_target_and_saturates():
    # 과녁이 왼쪽 위(각 +)면 회전 +, 오른쪽이면 −, 한 번에 못 도는 각은 ±1로 잘린다
    t = iv.steer(np.array([1.0, 1.0, -1.0]), np.array([0.1, -0.1, 0.0]), np.array([0.0, 0.0, 0.0]), 0.3)
    assert 0.0 < t[0] < 1.0 and -1.0 < t[1] < 0.0 and abs(t[2]) == 1.0
    # heading이 2π 근처여도 짧은 쪽으로 돈다
    t2 = iv.steer(np.array([1.0]), np.array([0.05]), np.array([2.0 * math.pi - 0.05]), 0.3)
    assert 0.0 < t2[0] < 1.0


def test_assign_tags_are_disjoint_and_seeded():
    alive = np.zeros(1000, dtype=bool)
    alive[:800] = True
    a = iv.assign_tags(np.random.default_rng(5), alive, 0.05)
    b = iv.assign_tags(np.random.default_rng(5), alive, 0.05)
    assert np.array_equal(a, b)
    assert [(a == g).sum() for g in (1, 2, 3, 4)] == [40, 40, 40, 40]
    assert (a[~alive] == 0).all()


def test_assign_tags_with_shares_fills_the_given_groups_only():
    alive = np.zeros(1000, dtype=bool)
    alive[:803] = True
    a = iv.assign_tags(np.random.default_rng(5), alive, 0.05, shares=[0.0, 0.02, 0.0, 0.98])
    assert [(a[alive] == g).sum() for g in range(5)] == [0, 0, 16, 0, 787]      # 합이 1이면 남는 개체가 없다
    assert (a[~alive] == 0).all()
    b = iv.assign_tags(np.random.default_rng(5), alive, 0.05, shares=[0.0, 0.5, 0.0, 0.25])
    assert [(b[alive] == g).sum() for g in range(5)] == [200, 0, 402, 0, 201]   # 합이 1 아래면 나머지는 손 안 댄 쪽
    # 몫을 안 주면 옛 동작 그대로(같은 씨앗 · 같은 개체)
    assert np.array_equal(iv.assign_tags(np.random.default_rng(5), alive, 0.05),
                          iv.assign_tags(np.random.default_rng(5), alive, 0.05, shares=None))
    for bad in ([0.5, 0.6, 0.0, 0.0], [0.1, 0.1, 0.1], [-0.1, 0.5, 0.0, 0.0]):
        try:
            iv.assign_tags(np.random.default_rng(5), alive, 0.05, shares=bad)
        except ValueError:
            continue
        raise AssertionError(bad)
    few = np.ones(5, dtype=bool)                      # 반올림 합(2 + 2 + 2 + 0)이 다섯 마리를 넘는다
    try:
        iv.assign_tags(np.random.default_rng(5), few, 0.05, shares=[0.3, 0.3, 0.3, 0.09])
    except ValueError:
        pass
    else:
        raise AssertionError("머릿수를 넘는 몫이 조용히 지나갔다")


def test_contrasts_leave_empty_groups_as_none():
    r = {"pop0": [0, 0, 20, 0, 980], "pop1": [0, 0, 30, 0, 970], "meal_rate": [0.0, 0.0, 0.008, 0.0, 0.007],
         "intake_rate": [0.0, 0.0, 0.008, 0.0, 0.007], "intake_rate_f": [0.0, 0.0, 0.0081, 0.0, 0.0072],
         "founder_surv": [0.0, 0.0, 0.1, 0.0, 0.1]}
    c = iv.contrasts(r)
    assert abs(c["intake_rate_f_g2_vs4"] - (0.0081 / 0.0072 - 1.0)) < 1e-12
    assert c["intake_rate_g2_vs0"] is None and c["intake_rate_g1_vs3"] is None
    sm = iv.summarize([dict(r, **c), dict(r, **c)])
    assert sm["intake_rate_g2_vs0"] == {"n": 0} and sm["intake_rate_f_g2_vs4"]["n"] == 2


def test_tally_counts_meals_intake_births_and_deaths_by_group():
    s = SimpleNamespace(alive=np.array([True, True, True, False]), ids=np.array([1, 2, 3, 0]),
                        eaten=np.array([1.0, 2.0, 0.0, 0.0]), tag=np.array([0, 1, 1, 0]),
                        ate=np.array([0.0, 0.0, 0.0, 0.0]))
    t = iv.Tally(s)
    # 0번이 한 끼(+1), 1번이 죽고 그 칸에 태그 1 새끼(id 9, eaten 0.5), 3번 칸에 태그 0 새끼
    s.alive = np.array([True, True, True, True])
    s.ids = np.array([1, 9, 3, 10])
    s.eaten = np.array([2.0, 0.5, 0.0, 0.0])
    s.ate = np.array([1.0, 1.0, 0.0, 0.0])
    t.update(s)
    assert t.astep.tolist() == [2, 2, 0, 0, 0]
    assert t.meals.tolist() == [1, 1, 0, 0, 0]
    assert t.intake.tolist() == [1.0, 0.5, 0.0, 0.0, 0.0]      # 새 id의 칸은 eaten 전체가 증가분(옛 주인의 2.0을 빼지 않는다)
    assert t.births.tolist() == [1, 1, 0, 0, 0] and t.deaths.tolist() == [0, 1, 0, 0, 0]
    # 처음 태그를 받은 개체만: 0번(태그 0)과 2번(태그 1)만 남았다 — 새끼(id 9·10)의 개체-스텝·섭취는 안 센다
    assert t.astep_f.tolist() == [1, 1, 0, 0, 0] and t.intake_f.tolist() == [1.0, 0.0, 0.0, 0.0, 0.0]
    assert t.founders_left(s).tolist() == [1, 1, 0, 0, 0]


def _rep(meal, pop1):
    r = {"meal_rate": meal, "intake_rate": meal, "pop0": [100, 10, 10, 10], "pop1": pop1}
    r.update(iv.contrasts(r))
    return r


def test_contrasts_and_gate():
    r = _rep([0.10, 0.11, 0.12, 0.10], [100, 12, 10, 10])
    assert math.isclose(r["meal_rate_g1_vs0"], 0.10) and math.isclose(r["meal_rate_g2_vs3"], 0.20)
    assert r["growth_g1_vs0"] > 0 and math.isclose(r["growth_g2_vs0"], 0.0)
    reps = [_rep([0.10, 0.11 + e, 0.10 + 5 * e, 0.10], [100, 10, 10, 10]) for e in (-0.002, 0.0, 0.002, 0.001, -0.001, 0.0)]
    sm = iv.summarize(reps)
    assert sm["meal_rate_g1_vs0"]["up"] and sm["meal_rate_g1_vs0"]["split"]         # +10% ± 1.4%
    assert not sm["meal_rate_g2_vs0"]["split"] and not sm["intake_rate_g2_vs0"]["pass"]  # 0 ± 7%
    assert not sm["intake_rate_g3_vs0"]["pass"] and not sm["intake_rate_g3_vs0"]["up"]   # 정확히 0
    assert sm["intake_rate_g1_vs0"]["pass"] and "pass" not in sm["meal_rate_g1_vs0"] and "pass" not in sm["intake_rate_g1_vs3"]
    assert sm["intake_rate_g1_vs3"]["up"]


def _fake_world():
    cfg = SimpleNamespace(world_w=100.0, world_h=100.0, vision_sectors=2, n_patches=0, patch_life=1, seed=1,
                          patch_sigma=5.0, hear_range=24.0, max_turn=0.3)
    n = 4
    obs = np.zeros((n, 2 * 2 + 8), dtype=np.float32)
    s = SimpleNamespace(alive=np.ones(n, dtype=bool), tag=np.array([0, 2, 2, 3]), obs=obs,
                        act=np.zeros((n, 3), dtype=np.float32), x=np.array([10.0, 10.0, 10.0, 10.0], dtype=np.float32),
                        y=np.array([10.0, 10.0, 10.0, 10.0], dtype=np.float32), heading=np.zeros(n, dtype=np.float32),
                        fx=np.array([10.0], dtype=np.float32), fy=np.array([40.0], dtype=np.float32),
                        f_alive=np.array([True]), f_holder=np.array([-1]), asleep=np.zeros(n, dtype=np.float32))
    return SimpleNamespace(cfg=cfg, s=s, step_no=0)


def test_hand_overrides_only_tagged_rows_when_the_condition_holds(monkeypatch):
    world = _fake_world()
    monkeypatch.setattr(iv, "patch_centers", lambda cfg, step: (np.array([60.0]), np.array([90.0])))
    s = world.s
    s.obs[2, 0] = 0.5                      # 2번은 먹이가 보인다 → 규칙이 안 걸린다
    hand = iv.Hand(world, "info", "noview")
    hand.apply(s)
    # 1번(먹이 아는 쪽): 먹이가 +y 쪽(각 π/2) → 회전 +1. 3번(헛 아는 쪽): 가짜 자리 (10, 40) → +y 쪽 → +1. 0번·2번은 그대로
    assert s.act[:, 1].tolist() == [0.0, 1.0, 0.0, 1.0]
    assert hand.fired.tolist() == [0, 0, 1, 1, 0] and hand.armed.tolist() == [1, 0, 1, 1, 0]
    # nosense: 냄새가 있으면 안 걸린다
    s.act[:] = 0.0
    s.obs[1, 2 * 2 + 6] = 0.3
    hand2 = iv.Hand(world, "info", "nosense")
    hand2.apply(s)
    assert s.act[:, 1].tolist() == [0.0, 0.0, 0.0, 1.0]


def test_call_design_receiver_hears_only_within_range(monkeypatch):
    world = _fake_world()
    monkeypatch.setattr(iv, "patch_centers", lambda cfg, step: (np.array([12.0]), np.array([10.0])))
    s = world.s
    s.tag = np.array([1, 2, 2, 3])
    s.x = np.array([12.0, 12.0, 60.0, 62.0], dtype=np.float32)
    s.y = np.array([10.0, 30.0, 10.0, 60.0], dtype=np.float32)
    s.obs[0, 2 * 2 + 6] = 0.4              # 송신자는 자리 안에서 먹이를 느낀다 → 부른다
    hand = iv.Hand(world, "call", "noview")
    hand.apply(s)
    # 1번(듣는 쪽, 거리 20): 송신자가 −y 쪽 → 회전 −1. 2번(듣는 쪽, 거리 48): 듣기 거리 밖 → 그대로.
    # 3번(못 듣는 짝): 가짜 자리 (62, 60)와 거리 0 → 걸리지만 방향은 0각 → 회전 0
    assert hand.calls == 1
    assert s.act[1, 1] == -1.0 and s.act[2, 1] == 0.0
    assert hand.fired.tolist() == [0, 1, 1, 1, 0]      # 송신자도 먹이가 안 보이면 자리 중심 쪽으로 돈다(아는 쪽)


def test_sleeping_rows_are_never_steered(monkeypatch):
    world = _fake_world()
    monkeypatch.setattr(iv, "patch_centers", lambda cfg, step: (np.array([60.0]), np.array([90.0])))
    s = world.s
    s.asleep[1] = 1.0                      # 1번(먹이 아는 쪽)이 잔다: 시야가 0이어도 규칙이 안 걸린다
    hand = iv.Hand(world, "info", "noview", go=0.5)
    hand.apply(s)
    assert s.act[1].tolist() == [0.0, 0.0, 0.0] and s.act[3, 0] == 0.5
    assert hand.fired.tolist() == [0, 0, 1, 1, 0] and hand.armed.tolist() == [1, 0, 1, 1, 0]


def test_go_only_group_keeps_its_own_turn_and_food_reach_limits_the_food_knower(monkeypatch):
    world = _fake_world()
    monkeypatch.setattr(iv, "patch_centers", lambda cfg, step: (np.array([60.0]), np.array([90.0])))
    s = world.s
    s.tag = np.array([0, 2, 4, 4])
    s.act[:, 1] = 0.25                     # 뇌가 낸 회전
    s.obs[3, 0] = 0.5                      # 3번은 먹이가 보인다 → 규칙이 안 걸린다
    hand = iv.Hand(world, "info", "noview", go=0.5, food_reach=20.0)
    hand.apply(s)
    # 1번(먹이 아는 쪽): 먹이까지 30 > 닿는 거리 20 → 그대로. 2번(가기만 하는 쪽): 회전은 뇌 그대로, 추력 하한만
    assert s.act[:, 1].tolist() == [0.25, 0.25, 0.25, 0.25]
    assert s.act[:, 0].tolist() == [0.0, 0.0, 0.5, 0.0]
    assert hand.fired.tolist() == [0, 0, 0, 0, 1] and hand.armed.tolist() == [1, 0, 1, 0, 1]
    assert np.allclose(hand.turn_armed, [0.25, 0.0, 0.25, 0.0, 0.25])     # 걸릴 수 있던 스텝에 뇌가 낸 |회전|
    # 닿는 거리를 넓히면 걸리고, 걸린 뒤의 |회전|이 따로 적힌다
    hand2 = iv.Hand(world, "info", "noview", go=0.5, food_reach=40.0)
    hand2.apply(s)
    assert s.act[1, 1] == 1.0 and hand2.fired[2] == 1 and hand2.turn_fired[2] == 1.0


def test_contrasts_against_the_go_only_group():
    r = {"meal_rate": [0.10, 0.11, 0.12, 0.09, 0.10], "intake_rate": [0.10, 0.11, 0.12, 0.09, 0.08],
         "intake_rate_f": [0.10, 0.12, 0.12, 0.09, 0.10], "founder_surv": [0.5, 0.6, 0.5, 0.2, 0.3],
         "pop0": [100, 10, 10, 10, 10], "pop1": [100, 12, 10, 10, 5]}
    c = iv.contrasts(r)
    assert math.isclose(c["intake_rate_g2_vs4"], 0.5) and math.isclose(c["intake_rate_g4_vs0"], -0.2)
    assert math.isclose(c["intake_rate_f_g1_vs4"], 0.2) and math.isclose(c["fsurv_g1_vs4"], 0.3)
    assert c["growth_g1_vs4"] > 0 and "meal_rate_g4_vs4" not in c
    reps = []
    for e in (-0.002, 0.0, 0.002, 0.001, -0.001, 0.0):
        q = dict(r, intake_rate=[0.10, 0.11, 0.12 + e, 0.09, 0.08])
        q.update(iv.contrasts(q))
        reps.append(q)
    sm = iv.summarize(reps)
    assert sm["intake_rate_g2_vs4"]["pass"] and "pass" not in sm["growth_g1_vs4"]


def test_tally_meal_gaps_count_only_between_two_meals_of_the_same_owner():
    n = 3
    s = SimpleNamespace(alive=np.ones(n, dtype=bool), ids=np.array([1, 2, 3]), eaten=np.zeros(n),
                        tag=np.array([0, 0, 1]), ate=np.zeros(n))
    t = iv.Tally(s)
    # 0번: 2 · 4 · 10스텝째에 먹는다(간격 2 · 6) / 1번: 3스텝째에 먹고 5스텝째에 칸 주인이 바뀐 뒤 6 · 9스텝째(간격 3 하나뿐)
    # 2번(태그 1): 한 번만 먹는다(간격 없음)
    meals = {0: (2, 4, 10), 1: (3, 6, 9), 2: (7,)}
    for step in range(1, 11):
        if step == 5:
            s.ids = np.array([1, 20, 3])
        s.ate = np.array([float(step in meals[i]) for i in range(n)])
        t.update(s)
    assert t.gap_n.tolist() == [3, 0, 0, 0, 0] and t.gap_sum.tolist() == [11, 0, 0, 0, 0]
    mean, cv = t.gap_stats()
    assert math.isclose(mean[0], 11 / 3) and math.isclose(cv[0], math.sqrt((4 + 36 + 9) / 3 - (11 / 3) ** 2) / (11 / 3))
    assert np.isnan(mean[1]) and np.isnan(cv[1])


def test_set_argument_measures_under_the_overridden_config(tmp_path):
    import json

    from kkumteul import checkpoint as ckpt
    from kkumteul.world import World

    sys.path.insert(0, str(ROOT / "tests"))
    from test_stages import small

    w = World(small("ext"))
    w.run(200)
    cp = ckpt.save(w, tmp_path / "c")
    args = [str(cp), "--reps", "2", "--steps", "150", "--burn", "50", "--gap", "50", "--frac", "0.1", "--go", "0.5"]
    assert iv.main(args + ["--json", str(tmp_path / "a.json")]) == 0
    assert iv.main(args + ["--json", str(tmp_path / "b.json"), "--set", "food_energy=2"]) == 0
    a, b = (json.loads((tmp_path / f"{k}.json").read_text()) for k in "ab")
    ra, rb = a["reps"][0], b["reps"][0]
    assert ra["set"] == [] and rb["set"] == ["food_energy=2"]
    assert ra["ledger_rel"] < 1e-5 and rb["ledger_rel"] < 1e-5          # 덮어써도 에너지 장부가 맞는다
    # 알이 굵어지면 끼니 하나가 커진다(예열 뒤에도 옛 알이 남아 정확히 두 배는 아니다)
    assert rb["meal_size"][0] > 1.2 * ra["meal_size"][0] > 0
    assert ra["food_alive_mean"] > 0 and ra["meal_gap_n"][0] > 0 and ra["meal_gap_cv"][0] is not None
    assert "meal_gap_cv" in a["summary"] and "food_alive_mean" in a["summary"]
    with np.testing.assert_raises(ValueError):
        iv.run_rep(cp, 0, 1, steps=5, burn=0, sets=["no_such_key=1"])
