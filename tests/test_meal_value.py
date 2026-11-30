"""끼니 신호 값 관문(meal_value) 시험 — 팔 · 세계 · 손대기 · 셈 · 판정은 합성 자료로, 판 하나는 작은 세계로.

    python3 -m pytest -q tests/test_meal_value.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import meal_value as mv  # noqa: E402
from test_stages import small  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul.world import World  # noqa: E402

K, T = mv.KEEP, mv.TREAT


# ---------------------------------------------------------------- 팔과 세계
def test_arms_are_the_seven_written_in_the_criteria():
    assert mv.ARMS == ("lab", "mute", "fake-0.25", "fake-1", "fake-4", "fake-16", "fake-64")
    assert mv.arm_spec("lab") == {"kind": "lab", "ratio": None}
    assert mv.arm_spec("mute") == {"kind": "mute", "ratio": None}
    assert mv.arm_spec("fake-0.25") == {"kind": "fake", "ratio": 0.25}
    assert mv.arm_spec("fake-64") == {"kind": "fake", "ratio": 64.0}
    for bad in ("fake", "fake-2", "fake-1.0", "base", "mute-1"):
        with pytest.raises(ValueError):
            mv.arm_spec(bad)


def test_worlds_are_listed_from_the_least_changed():
    assert mv.WORLD_ORDER == ("W0", "W1", "W2", "W3", "W4", "W5")
    assert mv.world_overrides("W0") == []
    assert mv.world_overrides("W1") == ["vision_range=8.0"]
    assert mv.world_overrides("W2") == ["patch_sigma=9.0", "food_uniform_frac=0.0"]
    assert mv.world_overrides("W3") == mv.world_overrides("W1") + mv.world_overrides("W2")
    assert mv.world_overrides("W4") == mv.world_overrides("W3") + ["smell_gain=0.0"]
    assert mv.world_overrides("W5") == ["thrust_cost=0.012"]
    with pytest.raises(ValueError):
        mv.world_overrides("W9")


# ---------------------------------------------------------------- 이름표와 손대기
def test_split_half_labels_the_living_half_and_half_and_is_seeded():
    alive = np.ones(101, dtype=bool)
    alive[:10] = False
    a = mv.split_half(np.random.default_rng(5), alive)
    assert (a[:10] == 0).all() and (a == K).sum() == 45 and (a == T).sum() == 45 and (a[alive] == 0).sum() == 1
    assert np.array_equal(a, mv.split_half(np.random.default_rng(5), alive))
    assert not np.array_equal(a, mv.split_half(np.random.default_rng(6), alive))


def _ate_field(n=4000, seed=1):
    rng = np.random.default_rng(seed)
    alive = rng.random(n) < 0.8
    tag = np.where(rng.random(n) < 0.5, K, T).astype(np.int32)
    ate = (rng.random(n) < 0.3).astype(np.float32)
    return alive, tag, ate


def test_label_arm_touches_nothing():
    alive, tag, ate = _ate_field()
    before = ate.copy()
    assert mv.treat(ate, alive, tag, "lab", 0.5, np.random.default_rng(0)) == 0
    assert np.array_equal(ate, before)


def test_mute_wipes_the_meal_signal_of_the_living_treated_only():
    alive, tag, ate = _ate_field()
    before = ate.copy()
    assert mv.treat(ate, alive, tag, "mute", 0.0, np.random.default_rng(0)) == 0
    m = alive & (tag == T)
    assert (ate[m] == 0.0).all() and np.array_equal(ate[~m], before[~m])


def test_fake_sets_the_signal_on_a_share_of_the_living_treated_and_keeps_true_meals():
    alive, tag, ate = _ate_field()
    before = ate.copy()
    n_fake = mv.treat(ate, alive, tag, "fake", 0.25, np.random.default_rng(0))
    m = alive & (tag == T)
    assert np.array_equal(ate[~m], before[~m])               # 안 건드린 쪽 · 죽은 칸은 그대로
    assert (ate[m & (before > 0)] == 1.0).all()              # 진짜 끼니는 안 지운다
    assert n_fake / m.sum() == pytest.approx(0.25, abs=0.04)  # 던진 가짜의 몫(진짜와 겹친 것도 센다)
    assert ((ate[m] > 0) & (before[m] == 0)).sum() <= n_fake
    full = before.copy()
    assert mv.treat(full, alive, tag, "fake", 3.0, np.random.default_rng(0)) == m.sum()   # 확률은 1에서 막힌다
    assert (full[m] == 1.0).all()
    with pytest.raises(ValueError):
        mv.treat(ate, alive, tag, "wipe", 0.1, np.random.default_rng(0))


# ---------------------------------------------------------------- 셈
def test_tally_counts_meals_steps_births_and_halves_by_label():
    t = mv.Tally(steps=4)
    ids = np.array([1, 2, 3, 4, 5])
    tag = np.array([K, K, T, T, 0], dtype=np.int32)
    alive = np.array([True, True, True, True, True])
    thrust = np.array([1.0, 0.0, 0.5, 0.5, 9.0])
    speed = np.array([2.0, 2.0, 1.0, 3.0, 9.0])
    t.remember(alive, ids)
    t.update(alive, ids, tag, np.array([1, 0, 0, 0, 1], dtype=np.float32), thrust, speed)
    t.update(alive, ids, tag, np.array([0, 0, 1, 0, 0], dtype=np.float32), thrust, speed)
    # 셋째 스텝: 3번 칸의 개체가 죽고 그 칸에 처치 쪽 새끼(9)가 났다
    ids2 = np.array([1, 2, 3, 9, 5])
    t.update(alive, ids2, tag, np.array([1, 1, 0, 0, 0], dtype=np.float32), thrust, speed)
    t.update(np.array([True, False, True, True, True]), ids2, tag, np.array([0, 0, 1, 1, 0], dtype=np.float32), thrust, speed)
    assert t.astep.tolist() == [4, 7, 8] and t.meal.tolist() == [1, 3, 3]
    assert t.births.tolist() == [0, 0, 1]
    assert t.astep_h.tolist() == [[2, 4, 4], [2, 3, 4]] and t.meal_h.tolist() == [[1, 1, 1], [0, 2, 2]]
    assert t.thrust.tolist() == [36.0, 4.0, 4.0] and t.speed.tolist() == [36.0, 14.0, 16.0]
    assert t.steps == 4


def test_rep_values_give_the_meal_rate_gap_and_the_side_readings():
    v = mv.rep_values({"astep": [0, 1000, 2000], "meal": [0, 10, 15], "births": [0, 4, 4],
                       "thrust": [0, 500.0, 800.0], "speed": [0, 100.0, 300.0],
                       "astep_h": [[0, 500, 1000], [0, 500, 1000]], "meal_h": [[0, 4, 6], [0, 6, 9]]})
    assert v["rate"] == [None, pytest.approx(0.010), pytest.approx(0.0075)]
    assert v["D"] == pytest.approx(-0.25)
    assert v["D_birth"] == pytest.approx(-0.5)
    assert v["d_thrust"] == pytest.approx(0.4 - 0.5) and v["d_speed"] == pytest.approx(0.15 - 0.10)
    assert v["half_ratio"] == pytest.approx((15 / 1500) / (10 / 1500))
    empty = mv.rep_values({"astep": [0, 0, 5], "meal": [0, 0, 1], "births": [0, 0, 0], "thrust": [0, 0, 0],
                           "speed": [0, 0, 0], "astep_h": [[0, 0, 5], [0, 0, 0]], "meal_h": [[0, 0, 1], [0, 0, 0]]})
    assert empty["D"] is None and empty["half_ratio"] is None


def test_patch_moves_counts_the_staggered_moves_inside_the_window():
    # 덩이 k는 (스텝 + k × 주기 ÷ 덩이 수)가 주기의 배수를 넘을 때 옮긴다(kernels.patch_center)
    assert mv.patch_moves(0, 20000, 16, 20000) == 16
    assert mv.patch_moves(100, 1250, 16, 20000) == 1
    assert mv.patch_moves(100, 1000, 16, 20000) == 0
    assert mv.patch_moves(89_613_957, 8000, 16, 20000) == 6


# ---------------------------------------------------------------- 판 하나(작은 세계)
@pytest.fixture(scope="module")
def seedbed(tmp_path_factory):
    w = World(small("stage4"))
    w.run(400)
    return ckpt.save(w, tmp_path_factory.mktemp("mv"))


def test_label_rep_runs_the_world_exactly_like_a_plain_run(seedbed):
    r = mv.run_rep(seedbed, 3, "W0", "lab", seed=9700, burn=60, steps=100, r0_win=40)
    plain, _ = ckpt.load(seedbed, ckpt.read_config(seedbed).with_overrides(["seed=9703"]))
    plain.run(60)
    assert r["burn_hash"] == plain.state_hash()
    plain.s.tag[:] = mv.split_half(np.random.default_rng(9703), plain.s.alive)
    plain.run(100)
    assert r["state_hash"] == plain.state_hash()
    assert r["world"] == "W0" and r["arm"] == "lab" and r["rep"] == 3 and r["seed"] == 9703
    assert r["start_step"] == 400 and r["burn"] == 60 and r["steps"] == 100
    assert r["pop0"][K] == r["pop0"][T] > 10 and r["pop0"][0] <= 1
    assert r["ledger_rel"] < 1e-7 and r["fakes"] == 0 and r["q_abs"] is None
    assert r["r0"] > 0 and sum(r["meal"]) > 0
    assert sum(r["astep_h"][0]) + sum(r["astep_h"][1]) == sum(r["astep"])


def test_arms_of_one_rep_share_the_burn_the_treated_and_the_base_rate(seedbed):
    lab = mv.run_rep(seedbed, 1, "W0", "lab", burn=60, steps=120, r0_win=40)
    mute = mv.run_rep(seedbed, 1, "W0", "mute", burn=60, steps=120, r0_win=40)
    fake = mv.run_rep(seedbed, 1, "W0", "fake-16", burn=60, steps=120, r0_win=40)
    for other in (mute, fake):
        assert other["burn_hash"] == lab["burn_hash"] and other["treated_hash"] == lab["treated_hash"]
        assert other["r0"] == lab["r0"] and other["pop0"] == lab["pop0"]
        assert other["state_hash"] != lab["state_hash"]       # 손댄 세계는 다르게 흘러간다
        assert other["ledger_rel"] < 1e-7                      # 신호만 건드린다 — 에너지는 안 생긴다
    assert fake["q_abs"] == pytest.approx(16.0 * lab["r0"])
    assert fake["fakes"] > 0 and fake["fake_rate"] == pytest.approx(fake["q_abs"], rel=0.35)
    assert mute["fakes"] == 0
    other_rep = mv.run_rep(seedbed, 2, "W0", "lab", burn=60, steps=20, r0_win=40)
    assert other_rep["burn_hash"] != lab["burn_hash"]


def test_world_overrides_reach_the_engine_and_bad_inputs_are_refused(seedbed, tmp_path):
    r = mv.run_rep(seedbed, 0, "W4", "lab", burn=20, steps=20, r0_win=10)
    assert r["config"] == {"vision_range": 8.0, "patch_sigma": 9.0, "food_uniform_frac": 0.0, "smell_gain": 0.0,
                           "thrust_cost": 0.006}
    with pytest.raises(ValueError):
        mv.run_rep(seedbed, 0, "W0", "fake-2", burn=5, steps=5, r0_win=5)
    with pytest.raises(ValueError):
        mv.run_rep(seedbed, 0, "W0", "lab", burn=5, steps=5, r0_win=9)       # 바탕 끼니율 창이 예열보다 길다
    w, _ = ckpt.load(seedbed)
    w.s.tag[w.s.alive] = 1
    with pytest.raises(ValueError):
        mv.run_rep(ckpt.save(w, tmp_path), 0, "W0", "lab", burn=5, steps=5, r0_win=5)


# ---------------------------------------------------------------- 판정(합성)
def _rep(world, arm, rep, D, **kw):
    base = {"world": world, "arm": arm, "rep": rep, "D": D, "ledger_rel": 1e-9, "pop0": [0, 600, 600], "pop1": [0, 600, 600],
            "half_ratio": 1.0, "r0": 0.007, "burn_hash": f"{world}-{rep}", "treated_hash": f"t-{world}-{rep}",
            "D_birth": 0.0, "d_thrust": 0.0, "d_speed": 0.0, "fake_rate": None, "q_abs": None, "patch_moves": 6}
    return {**base, **kw}


def _arm(world, arm, mean, wig=0.004, n=6, **kw):
    return [_rep(world, arm, r, mean + wig * (r - (n - 1) / 2) / n, **kw) for r in range(n)]


def _first_line(mute=None):
    """세계 여섯의 lab(0) · mute. mute: {세계: 평균 D}(없으면 0)."""
    mute = mute or {}
    return {w: {"lab": _arm(w, "lab", 0.0), "mute": _arm(w, "mute", mute.get(w, 0.0))} for w in mv.WORLD_ORDER}


def _add_fakes(tree, world, means):
    for ratio, mean in zip(("0.25", "1", "4", "16", "64"), means):
        tree[world][f"fake-{ratio}"] = _arm(world, f"fake-{ratio}", mean)


def test_verdict_setting_alone_does_not_stand_when_no_world_loses_five_percent():
    vd = mv.verdict(_first_line({"W3": -0.03, "W4": -0.04}))
    assert vd["tool"] == "섬" and vd["first"] == "설정만으로는 안 섬" and vd["word"] == "설정만으로는 안 섬"
    assert vd["w_star"] is None and "second" not in vd["values"]
    assert vd["values"]["first"]["W4"]["d_mute"]["mean"] == pytest.approx(-0.04)


def test_verdict_picks_the_least_changed_world_that_stands_and_waits_for_the_second_line():
    vd = mv.verdict(_first_line({"W2": -0.03, "W3": -0.08, "W4": -0.12}))
    assert vd["first"] == "값이 선다" and vd["w_star"] == "W3"
    assert vd["word"].startswith("값이 선다(W3) — 둘째 줄 미완")


def test_verdict_noisy_loss_does_not_stand():
    tree = _first_line()
    tree["W3"]["mute"] = _arm("W3", "mute", -0.08, wig=0.4)
    assert mv.verdict(tree)["first"] == "설정만으로는 안 섬"


def test_verdict_the_trap_stands_and_the_boundary_is_inside_the_ladder():
    tree = _first_line({"W3": -0.08})
    _add_fakes(tree, "W3", (-0.001, -0.004, -0.03, -0.10, -0.25))
    _add_fakes(tree, "W0", (-0.001, -0.002, -0.01, -0.04, -0.12))
    vd = mv.verdict(tree)
    assert vd["second"] == "덫도 선다" and vd["word"].startswith("덫도 선다 — 진화 갈래를 연다")
    assert vd["q_star"] == {"W3": 16.0, "W0": 0.25}          # W0은 버리는 손해가 0이라 첫 눈금부터 넘는다
    assert vd["values"]["second"]["W3"]["fake-4"]["d_fake"]["split"] is True
    assert any("위쪽 어림" in note for note in vd["notes"])


def test_verdict_shallow_trap_closes():
    tree = _first_line({"W3": -0.08})
    _add_fakes(tree, "W3", (0.0, -0.001, -0.004, -0.008, -0.015))
    _add_fakes(tree, "W0", (0.0, 0.0, -0.001, -0.004, -0.01))
    vd = mv.verdict(tree)
    assert vd["second"] == "덫이 얕다" and vd["word"] == "덫이 얕다"


def test_verdict_boundary_outside_the_ladder_does_not_open_the_branches():
    tree = _first_line({"W3": -0.30})
    _add_fakes(tree, "W3", (-0.001, -0.004, -0.03, -0.06, -0.12))      # 덫은 서지만 64배에서도 버리는 손해 아래
    _add_fakes(tree, "W0", (0.0, -0.002, -0.01, -0.04, -0.12))
    vd = mv.verdict(tree)
    assert vd["second"] == "덫도 선다" and vd["word"] == "경계가 사다리 밖"
    assert vd["q_star"]["W3"] is None
    low = _first_line({"W3": -0.06})
    _add_fakes(low, "W3", (-0.07, -0.08, -0.09, -0.10, -0.25))        # 가장 낮은 눈금부터 버리는 손해 위
    _add_fakes(low, "W0", (0.0, -0.002, -0.01, -0.04, -0.12))
    assert mv.verdict(low)["word"] == "경계가 사다리 밖"


def test_verdict_tool_breaks_on_the_ledger_a_moving_label_arm_or_mismatched_arms():
    leak = _first_line({"W3": -0.08})
    leak["W1"]["mute"][2]["ledger_rel"] = 1e-4
    vd = mv.verdict(leak)
    assert vd["word"].startswith("도구 깨짐") and "first" not in vd["values"]
    moved = _first_line({"W3": -0.08})
    moved["W2"]["lab"] = _arm("W2", "lab", 0.05)
    assert mv.verdict(moved)["word"].startswith("도구 깨짐")
    mixed = _first_line({"W3": -0.08})
    mixed["W3"]["mute"][4]["treated_hash"] = "other"
    assert mv.verdict(mixed)["word"].startswith("도구 깨짐")


def test_verdict_skips_worlds_that_cannot_hold_or_have_not_settled():
    tree = _first_line({"W3": -0.08, "W4": -0.10})
    tree["W3"]["lab"] = _arm("W3", "lab", 0.0, pop1=[0, 100, 120])
    vd = mv.verdict(tree)
    assert vd["worlds"]["W3"] == "무리가 못 버팀" and vd["w_star"] == "W4"
    tree = _first_line({"W3": -0.08, "W4": -0.10})
    tree["W3"]["lab"] = _arm("W3", "lab", 0.0, half_ratio=0.7)
    vd = mv.verdict(tree)
    assert vd["worlds"]["W3"] == "아직 안 섬" and vd["w_star"] == "W4"
    assert "d_mute" not in vd["values"]["first"]["W3"]          # 건너뛴 세계의 차는 안 읽는다
    for arm in ("lab", "mute"):                                 # D가 안 나오는 판이 있는 세계는 도구 탓이 아니라 "값 없음"
        tree = _first_line({"W3": -0.08, "W4": -0.10})
        tree["W3"][arm][2]["D"] = None
        vd = mv.verdict(tree)
        assert vd["tool"] == "섬" and vd["worlds"]["W3"] == "값 없음" and vd["w_star"] == "W4"


def test_verdict_is_unfinished_on_missing_worlds_or_reps():
    tree = _first_line({"W3": -0.08})
    del tree["W5"]
    assert mv.verdict(tree)["word"] == "미완"
    tree = _first_line({"W3": -0.08})
    tree["W1"]["mute"] = tree["W1"]["mute"][:5]
    assert mv.verdict(tree)["word"] == "미완"


def test_verdict_notes_a_reflex_that_pays_to_drop():
    vd = mv.verdict(_first_line({"W0": +0.06}))
    assert vd["first"] == "설정만으로는 안 섬"
    assert any("버릴수록 이득" in note for note in vd["notes"])


def test_verdict_pairs_the_arms_by_the_rep_number():
    tree = _first_line()
    lab = [_rep("W3", "lab", r, 0.1 * r) for r in range(6)]
    mute = [_rep("W3", "mute", r, 0.1 * r - 0.08) for r in reversed(range(6))]
    tree["W3"] = {"lab": lab, "mute": mute}
    vd = mv.verdict(tree)
    assert vd["values"]["first"]["W3"]["d_mute"]["mean"] == pytest.approx(-0.08)
    assert vd["values"]["first"]["W3"]["d_mute"]["sd"] == pytest.approx(0.0, abs=1e-12)


# ---------------------------------------------------------------- 명령줄
def test_run_command_is_blind_and_judge_prints_only_what_it_read(seedbed, tmp_path, capsys):
    out = tmp_path / "o"
    assert mv.main(["run", str(seedbed), "--worlds", "W0,W1", "--arms", "lab,mute", "--reps", "2", "--burn", "30",
                    "--steps", "40", "--r0-win", "20", "--blind", "--json-dir", str(out)]) == 0
    err = capsys.readouterr().err
    assert "[W1 · mute] 판 1" in err and "D " not in err
    files = sorted(out.glob("*/*.json"))
    assert [f.parent.name + "/" + f.name for f in files] == ["W0/lab.json", "W0/mute.json", "W1/lab.json", "W1/mute.json"]
    d = json.loads(files[0].read_text())
    assert d["world"] == "W0" and d["arm"] == "lab" and len(d["reps"]) == 2
    assert mv.main(["judge", *[str(f) for f in files], "--n", "2", "--json", str(tmp_path / "v.json")]) == 0
    text = capsys.readouterr().out
    assert "word: 미완" in text
    assert json.loads((tmp_path / "v.json").read_text())["verdict"]["word"] == "미완"
