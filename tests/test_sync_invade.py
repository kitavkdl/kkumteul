"""침입 시험(sync_invade) 시험 — 팔 이름 · 심기 · 판정은 합성 자료로, 손 규칙 · 셈 · 판 하나는 작은 세계로.

    python3 -m pytest -q tests/test_sync_invade.py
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

import sync_gate as sg  # noqa: E402
import sync_invade as si  # noqa: E402
from test_stages import small  # noqa: E402
from test_sync_gate import _gate_arena, _hold  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul.world import World  # noqa: E402

A, B = sg.A, sg.B


# ---------------------------------------------------------------- 팔 이름
def test_arm_names_are_the_seventeen_written_in_the_criteria():
    assert len(si.LAB) == 6 and len(si.INV) == 11 and si.OFF == ("off-s10-b", "off-s10-a") and len(set(si.ARMS)) == 19
    assert si.arm_spec("lab-s10") == {"beat": "label", "plant": "scatter", "f": 0.10, "minor": B, "off": False}
    assert si.arm_spec("inv-c25-a") == {"beat": "shift", "plant": "clump", "f": 0.25, "minor": A, "off": False}
    assert si.arm_spec("inv-s50") == {"beat": "shift", "plant": "scatter", "f": 0.50, "minor": B, "off": False}
    assert si.arm_spec("off-s10-a") == {"beat": "shift", "plant": "scatter", "f": 0.10, "minor": A, "off": True}
    assert si.arm_spec("inv-s05-b")["minor"] == B


def test_arm_names_outside_the_list_are_refused():
    for bad in ("inv-s10", "lab-s10-a", "inv-s40-b", "clock", "inv-c05-b", "lab-c50", "off-s25-b", "off-s10"):
        with pytest.raises(ValueError):
            si.arm_spec(bad)


# ---------------------------------------------------------------- 심기
def _field(n=200, dead=20, seed=3):
    rng = np.random.default_rng(seed)
    alive = np.ones(n, dtype=bool)
    alive[rng.choice(n, dead, replace=False)] = False
    return alive, rng.uniform(0, 100, n), rng.uniform(0, 100, n)


def test_scatter_tags_every_living_one_and_the_minority_is_the_share():
    alive, x, y = _field()
    tag = si.plant(np.random.default_rng(7), alive, 0.10, "scatter", B)
    assert (tag[~alive] == 0).all() and set(np.unique(tag[alive])) == {A, B}
    assert (tag == B).sum() == 18 and (tag == A).sum() == 162
    again = si.plant(np.random.default_rng(7), alive, 0.10, "scatter", B)
    assert (again == tag).all()
    other = si.plant(np.random.default_rng(8), alive, 0.10, "scatter", B)
    assert (other != tag).any()


def test_the_mirror_arm_makes_the_very_same_individuals_the_minority():
    alive, x, y = _field()
    prey = np.array([[10.0, 10.0], [60.0, 70.0]])
    for mode in ("scatter", "clump"):
        tb = si.plant(np.random.default_rng(7), alive, 0.25, mode, B, x, y, prey, 100.0, 100.0)
        ta = si.plant(np.random.default_rng(7), alive, 0.25, mode, A, x, y, prey, 100.0, 100.0)
        assert ((tb == B) == (ta == A)).all() and ((tb == A) == (ta == B)).all()
        assert (tb == B).sum() == 45


def test_clump_takes_the_nearest_to_one_prey_across_the_edge():
    alive = np.ones(6, dtype=bool)
    alive[5] = False
    x = np.array([1.0, 99.0, 50.0, 3.0, 60.0, 0.5])
    y = np.array([1.0, 99.5, 50.0, 97.0, 40.0, 0.5])
    prey = np.array([[0.0, 0.0]])
    tag = si.plant(np.random.default_rng(1), alive, 0.6, "clump", B, x, y, prey, 100.0, 100.0)
    assert list(tag) == [B, B, A, B, A, 0]                   # 감긴 거리로 가까운 셋(죽은 칸은 가장 가까워도 뺀다)


def test_clump_needs_a_living_prey_and_positions():
    alive, x, y = _field()
    with pytest.raises(ValueError):
        si.plant(np.random.default_rng(1), alive, 0.1, "clump", B, x, y, np.zeros((0, 2)), 100.0, 100.0)
    with pytest.raises(ValueError):
        si.plant(np.random.default_rng(1), alive, 0.1, "bunch", B)


# ---------------------------------------------------------------- 손 규칙(작은 세계)
def _arena(beat):
    w, _ = _gate_arena(8, "clock", sync_bite=0.01)
    return w, sg.Hand(w, "inv", spec=si.HAND[beat])


def test_shifted_clock_rings_on_the_other_step():
    w, hand = _arena("shift")
    s, ch = w.s, w.cfg.sync_channel
    idx = np.flatnonzero(s.alive)
    a, b = idx[s.tag[idx] == A], idx[s.tag[idx] == B]
    for _ in range(6):
        _hold(w)
        t = w.step_no
        hand.write()
        w.step()
        assert list(s.sig[a, ch]) == list(sg.emit_value(t, np.zeros(len(a), int)))
        assert list(s.sig[b, ch]) == list(sg.emit_value(t, np.ones(len(b), int)))
        assert (s.sig[a, ch] == -s.sig[b[0], ch]).all()


def test_label_only_arm_puts_both_groups_on_one_beat():
    w, hand = _arena("label")
    s, ch = w.s, w.cfg.sync_channel
    idx = np.flatnonzero(s.alive)
    for _ in range(4):
        _hold(w)
        t = w.step_no
        hand.write()
        w.step()
        assert list(s.sig[idx, ch]) == list(sg.emit_value(t, np.zeros(len(idx), int)))


def test_old_arms_keep_the_hashed_beat_for_b():
    w, hand = _gate_arena(8, "clock")
    s, ch = w.s, w.cfg.sync_channel
    b = np.flatnonzero(s.alive & (s.tag == B))
    t = w.step_no
    hand.write()
    w.step()
    assert list(s.sig[b, ch]) == list(sg.emit_value(t, sg.beat_bit(s.ids[b])))


def test_agreement_is_one_within_and_zero_across_in_the_shifted_arm():
    w, hand = _arena("shift")
    tally = sg.Tally(w)
    for _ in range(30):
        _hold(w)
        hand.write()
        w.step()
        tally.update(count=True)
    assert tally.pair_same[A] == tally.pair_tot[A] > 0 and tally.pair_same[B] == tally.pair_tot[B] > 0
    assert tally.cross_same == 0 and tally.cross_tot > 0


# ---------------------------------------------------------------- 셈: 출생 · 사망 · 자취
def test_run_world_keeps_a_trace_and_the_birth_death_book_balances(tmp_path):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(300)
    p = ckpt.save(w, tmp_path)
    r = si.run_rep(p, 20, "inv-s25-b", burn=20, steps=200, trace_every=50)
    assert [row[0] for row in r["trace"]] == [0, 50, 100, 150, 200]
    assert r["trace"][-1][1:] == [r["pop1"][A], r["pop1"][B]]
    for g in (A, B):
        assert r["births"][g] >= 0 and r["deaths"][g] >= 0
        assert r["trace"][0][g] + r["births"][g] - r["deaths"][g] == r["pop1"][g]
    assert sum(r["births"][1:]) > 0


def test_run_rep_reports_the_minority_share_and_its_change(tmp_path):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(300)
    p = ckpt.save(w, tmp_path)
    rb = si.run_rep(p, 21, "inv-s25-b", burn=20, steps=120, trace_every=40)
    ra = si.run_rep(p, 21, "inv-s25-a", burn=20, steps=120, trace_every=40)
    assert rb["seed"] == 9621 and rb["f"] == 0.25 and rb["plant"] == "scatter" and rb["beat"] == "shift"
    assert rb["minor"] == B and ra["minor"] == A
    assert rb["pop0"][0] == 0 and rb["pop0"][B] == ra["pop0"][A] and rb["pop0"][A] == ra["pop0"][B]
    n0 = rb["pop0"][A] + rb["pop0"][B]
    assert rb["pop0"][B] == int(round(0.25 * n0))
    assert rb["share0"] == pytest.approx(rb["pop0"][B] / n0)
    assert rb["share_end"] == pytest.approx(rb["pop1"][B] / (rb["pop1"][A] + rb["pop1"][B]))
    assert ra["share_end"] == pytest.approx(ra["pop1"][A] / (ra["pop1"][A] + ra["pop1"][B]))
    assert rb["m"] == pytest.approx(rb["share_end"] - rb["share0"])
    assert rb["share_mid"] is None                           # 한 해 시점(4,000)이 창 안에 없다
    assert rb["pulse_rate"][A] == pytest.approx(0.5, abs=0.06) and rb["pulse_rate"][B] == pytest.approx(0.5, abs=0.06)
    if rb["pairs_AB"] > 0:
        assert rb["M_AB"] == 0.0
    assert rb["ledger_rel"] < 1e-7 and rb["sync_bite"] == 0.15 and rb["take_engine"] > 0.0
    off = si.run_rep(p, 21, "off-s10-b", burn=20, steps=120, trace_every=40, extra=["sync_bite=0.0375"])
    assert off["sync_bite"] == 0.0 and off["take_engine"] == 0.0 and off["beat"] == "shift"


def test_label_only_rep_runs_one_beat_and_reads_the_year_mark(tmp_path):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(300)
    p = ckpt.save(w, tmp_path)
    r = si.run_rep(p, 20, "lab-s10", burn=10, steps=120, trace_every=40, extra=["sync_bite=0.0375"], mid=80)
    assert r["beat"] == "label" and r["sync_bite"] == 0.0375
    if r["pairs_AB"] > 0:
        assert r["M_AB"] == 1.0
    row = [x for x in r["trace"] if x[0] == 80][0]
    assert r["share_mid"] == pytest.approx(row[B] / (row[A] + row[B]))


def test_run_rep_refuses_unknown_arms_tagged_worlds_and_arm_overrides(tmp_path):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(50)
    w.s.tag[w.s.alive] = 1
    p = ckpt.save(w, tmp_path)
    with pytest.raises(ValueError):
        si.run_rep(p, 0, "inv-s10-b", burn=1, steps=2)
    with pytest.raises(ValueError):
        si.run_rep(p, 0, "clock", burn=1, steps=2)
    with pytest.raises(ValueError):
        si.run_rep(p, 0, "inv-s10-b", burn=1, steps=2, extra=["sync_shape=f75"])


# ---------------------------------------------------------------- 세기 고르기(합성)
def _rung(bite, cut, share, arm="lab-s10", n=6):
    return [{"arm": arm, "rep": 20 + r, "sync_bite": bite, "body_cut_step_share": cut, "bite_share": share,
             "prey_n_mean": 4.0, "prey_n_min": 4, "prey_killed": 0, "prey_body_mean": 30.0, "room_cut_share": 0.1,
             "ledger_rel": 1e-9, "m": 0.5, "share_end": 0.9} for r in range(n)]


def test_select_reads_the_label_arm_on_its_own_ladder():
    reps = _rung(0.0375, 0.08, 0.18) + _rung(0.0265, 0.02, 0.12) + _rung(0.01875, 0.0, 0.07)
    out = si.select(reps)
    assert out["chosen"] == 0.0265 and out["word"] == "고름"
    assert '"m"' not in json.dumps(out) and "share_end" not in json.dumps(out)
    none = si.select(_rung(0.0375, 0.08, 0.18) + _rung(0.0265, 0.06, 0.12) + _rung(0.01875, 0.0, 0.04))
    assert none["chosen"] is None and none["word"].startswith("세기 없음")
    wrong = si.select(_rung(0.0375, 0.0, 0.1, arm="inv-s10-b") + _rung(0.0265, 0.0, 0.1) + _rung(0.01875, 0.0, 0.1))
    assert wrong["chosen"] is None and wrong["word"].startswith("미완")


def test_gate_select_still_reads_the_clock_ladder():
    reps = [dict(r, arm="clock", rep=i % 6) for bite, (cut, share) in
            {0.075: (0.2, 0.25), 0.0375: (0.01, 0.12), 0.01875: (0.0, 0.06), 0.009375: (0.0, 0.03)}.items()
            for i, r in enumerate(_rung(bite, cut, share))]
    assert sg.select(reps)["chosen"] == 0.0375


# ---------------------------------------------------------------- 판정(합성)
NOISY = [0.06, -0.05, 0.04, -0.03, 0.05, -0.04]              # 평균이 2 sd에 못 미친다
DOWN = [-0.060, -0.070, -0.050, -0.065, -0.055, -0.060]      # 갈린다(음)


def _at(x, i):
    return x[i] if isinstance(x, (list, tuple)) else x


def _reps(arm, m=0.0, n=6, **kw):
    """판 20~25. m은 한 값이면 여섯 판 모두 같고 목록이면 판마다."""
    spec = si.arm_spec(arm)
    f, minor = spec["f"], spec["minor"]
    major = A if minor == B else B
    out = []
    for i in range(n):
        end = f + _at(m, i)
        pop0, pop1 = [0, 0, 0], [0, 0, 0]
        pop0[minor], pop0[major] = int(round(1000 * f)), 1000 - int(round(1000 * f))
        pop1[minor], pop1[major] = int(round(1000 * end)), 1000 - int(round(1000 * end))
        r = {"arm": arm, "rep": 20 + i, "sync_bite": 0.0 if spec["off"] else 0.0375, "f": f, "minor": minor, "plant": spec["plant"],
             "beat": spec["beat"], "share0": f, "share_end": end, "share_mid": f + _at(m, i) / 2, "m": _at(m, i),
             "pop0": pop0, "pop1": pop1, "ledger_rel": 1e-9, "prey_killed": 0, "prey_n_mean": 4.0, "n_prey": 4,
             "M_A": 1.0, "M_B": 1.0, "M_AB": 0.0 if spec["beat"] == "shift" else 1.0, "body_cut_step_share": 0.0,
             "bite_share": 0.1, "birth_rate": [None, 0.01, 0.01], "death_rate": [None, 0.01, 0.01], "d": 0.0,
             "D": 0.0, "near_share": [None, 0.05, 0.05], "trace": [[0, pop0[A], pop0[B]], [8000, pop1[A], pop1[B]]]}
        r.update({k_: _at(v, i) for k_, v in kw.items()})
        out.append(r)
    return out


def _world(**over) -> dict:
    arms = {arm: _reps(arm, NOISY) for arm in si.LAB}
    arms.update({arm: _reps(arm, NOISY) for arm in si.INV + si.OFF})
    arms.update({"inv-s10-b": _reps("inv-s10-b", DOWN), "inv-s10-a": _reps("inv-s10-a", DOWN)})
    arms.update({name.replace("_", "-"): reps for name, reps in over.items()})
    return arms


def test_verdict_rare_declines_when_both_mirror_arms_fall():
    vd = si.verdict(_world())
    assert vd["base"] == "맞음" and vd["strength"] == "맞음" and vd["off"] == "안 갈림"
    assert vd["labels"] == "안 갈림" and vd["half"] == "안 갈림"
    assert vd["word"] == "드물면 준다 — 맞춤 보상이 번식 몫까지 닿는다(임의의 두 박자 사이 자기 강화 균형의 실측)"
    assert vd["values"]["desc"]["D_minor"]["mean"] == pytest.approx(0.0)
    assert vd["values"]["main"]["drift_sd"] == pytest.approx(float(np.std(NOISY, ddof=1)))   # 이름표뿐 · 흩어 0.10의 흩어짐
    assert vd["values"]["main"]["M"]["mean"] == pytest.approx(-0.06) and vd["values"]["main"]["M"]["split"]
    assert vd["values"]["main"]["b"]["mean"] == pytest.approx(0.0)
    assert vd["values"]["main"]["threshold"] == pytest.approx(-0.03)


def test_verdict_cannot_tell_when_the_mirror_mean_is_inside_the_noise():
    vd = si.verdict(_world(inv_s10_b=_reps("inv-s10-b", NOISY), inv_s10_a=_reps("inv-s10-a", NOISY)))
    assert vd["word"] == "못 가름"
    small_ = [-0.010, -0.012, -0.008, -0.011, -0.009, -0.010]          # 갈리지만 문턱(−0.03)에 못 미친다
    vd = si.verdict(_world(inv_s10_b=_reps("inv-s10-b", small_), inv_s10_a=_reps("inv-s10-a", small_)))
    assert vd["word"] == "못 가름"


def test_verdict_frequency_free_when_one_label_wins_either_way():
    up = [-x for x in DOWN]
    vd = si.verdict(_world(inv_s10_b=_reps("inv-s10-b", up), inv_s10_a=_reps("inv-s10-a", DOWN)))
    assert vd["word"] == "빈도와 무관 — 박자 자체의 득실"
    assert vd["values"]["main"]["b"]["mean"] == pytest.approx(0.06) and vd["values"]["main"]["b"]["split"]


def test_verdict_does_not_call_it_a_decline_when_only_one_mirror_arm_falls():
    big = [-0.090, -0.095, -0.085, -0.092, -0.088, -0.090]
    rise = [0.02, 0.03, 0.01, 0.025, 0.015, 0.02]
    vd = si.verdict(_world(inv_s10_b=_reps("inv-s10-b", big), inv_s10_a=_reps("inv-s10-a", rise)))
    assert vd["values"]["main"]["M"]["mean"] <= -0.03 and vd["values"]["main"]["M"]["split"]
    assert vd["word"] == "빈도와 무관 — 박자 자체의 득실"


def test_description_turns_the_intake_ratio_to_the_minority_side():
    vd = si.verdict(_world(inv_s10_b=_reps("inv-s10-b", DOWN, D=0.25), inv_s10_a=_reps("inv-s10-a", DOWN, D=-0.2)))
    assert vd["values"]["desc"]["D_minor"]["mean"] == pytest.approx(-0.2)     # 소수가 B면 1 ÷ 1.25 − 1 · 소수가 A면 그대로


def test_verdict_rare_grows_is_its_own_word():
    up = [-x for x in DOWN]
    vd = si.verdict(_world(inv_s10_b=_reps("inv-s10-b", up), inv_s10_a=_reps("inv-s10-a", up)))
    assert vd["word"] == "드물면 는다"


def test_verdict_notes_a_beat_bias_next_to_a_decline():
    b_ = [-0.08, -0.09, -0.07, -0.085, -0.075, -0.08]
    a_ = [-0.02, -0.02, -0.02, -0.02, -0.02, -0.02]
    vd = si.verdict(_world(inv_s10_b=_reps("inv-s10-b", b_), inv_s10_a=_reps("inv-s10-a", a_)))
    assert vd["word"].startswith("드물면 준다") and any("박자 치우침" in x for x in vd["notes"])


def test_verdict_stops_when_a_label_only_arm_moves():
    vd = si.verdict(_world(lab_c25=_reps("lab-c25", DOWN)))
    assert vd["labels"].startswith("갈림") and vd["word"] == "도구 깨짐 — 이름표만으로 몫이 움직인다"
    assert vd["main"] is None and "main" not in vd["values"] and "half" not in vd["values"]


def test_verdict_stops_when_the_beat_moves_the_share_with_the_reward_off():
    vd = si.verdict(_world(off_s10_b=_reps("off-s10-b", DOWN), off_s10_a=_reps("off-s10-a", DOWN)))
    assert vd["off"].startswith("갈림") and vd["word"] == "박자 어긋남의 다른 몫"
    assert vd["labels"] is None and "labels" not in vd["values"] and "main" not in vd["values"]
    assert vd["values"]["off"]["M"]["mean"] == pytest.approx(-0.06)


def test_reward_off_arms_carry_no_bite_and_are_left_out_of_the_strength_checks():
    vd = si.verdict(_world(off_s10_b=_reps("off-s10-b", NOISY, body_cut_step_share=0.5)))
    assert vd["strength"] == "맞음" and vd["word"].startswith("드물면 준다")
    vd = si.verdict(_world(off_s10_b=_reps("off-s10-b", NOISY, sync_bite=0.0375)))
    assert vd["word"].startswith("미완")


def test_verdict_half_arm_only_adds_a_note():
    vd = si.verdict(_world(inv_s50=_reps("inv-s50", DOWN)))
    assert vd["half"] == "갈림" and vd["word"].startswith("드물면 준다") and any("박자 치우침" in x for x in vd["notes"])


def test_verdict_base_checks_ledger_prey_and_the_beat_agreement():
    for bad in (dict(ledger_rel=1e-4), dict(prey_killed=1), dict(prey_n_mean=3.9), dict(M_AB=0.4), dict(M_A=0.9)):
        vd = si.verdict(_world(inv_s25_a=_reps("inv-s25-a", NOISY, **bad)))
        assert vd["base"].startswith("벗어남") and vd["word"] == "바탕 벗어남", bad
        assert "labels" not in vd["values"] and "main" not in vd["values"]
    vd = si.verdict(_world(lab_s25=_reps("lab-s25", NOISY, M_AB=0.0)))
    assert vd["word"] == "바탕 벗어남"                        # 이름표뿐인 팔에서 A와 B가 엇박이면 도구가 틀렸다
    vd = si.verdict(_world(inv_s25_a=_reps("inv-s25-a", NOISY, prey_killed=1)), base_reason="수명 교대와 겹친 한 마리")
    assert vd["word"].startswith("드물면 준다") and any("수명 교대와 겹친 한 마리" in x for x in vd["notes"])


def test_verdict_agreement_may_be_empty_when_no_pair_ever_met():
    vd = si.verdict(_world(inv_s05_a=_reps("inv-s05-a", NOISY, M_A=None, M_AB=None)))
    assert vd["base"] == "맞음"


def test_verdict_closes_when_the_body_binds_in_a_beat_arm():
    vd = si.verdict(_world(inv_s50=_reps("inv-s50", NOISY, body_cut_step_share=0.2)))
    assert vd["strength"].startswith("깨짐") and vd["word"] == "세기 깨짐"
    assert "labels" not in vd["values"]
    vd = si.verdict(_world(inv_s50=_reps("inv-s50", NOISY, body_cut_step_share=0.07)))
    assert vd["word"].startswith("드물면 준다") and any("0.05" in x for x in vd["notes"])


def test_verdict_is_unfinished_on_missing_arms_reps_or_mixed_strengths():
    w = _world()
    del w["inv-c25-a"]
    assert si.verdict(w)["word"].startswith("미완")
    assert si.verdict(_world(inv_s10_a=_reps("inv-s10-a", DOWN, n=5)))["word"].startswith("미완")
    assert si.verdict(_world(inv_s10_a=_reps("inv-s10-a", DOWN, sync_bite=0.0265)))["word"].startswith("미완")
    shifted = [dict(r, rep=r["rep"] + 1) for r in _reps("inv-s10-a", DOWN)]
    assert si.verdict(_world(inv_s10_a=shifted))["word"].startswith("미완")


def test_verdict_pairs_the_mirror_by_the_rep_number():
    b_ = [-0.10, -0.02, -0.10, -0.02, -0.10, -0.02]
    a_ = [-0.02, -0.10, -0.02, -0.10, -0.02, -0.10]
    arms = _world(inv_s10_b=_reps("inv-s10-b", b_), inv_s10_a=list(reversed(_reps("inv-s10-a", a_))))
    vd = si.verdict(arms)
    assert vd["values"]["main"]["M"]["sd"] == pytest.approx(0.0, abs=1e-12) and vd["word"].startswith("드물면 준다")


def test_ladder_and_clump_are_descriptions_and_never_change_the_word():
    deep = [-0.20, -0.21, -0.19, -0.205, -0.195, -0.20]
    vd = si.verdict(_world(inv_s25_b=_reps("inv-s25-b", deep), inv_s25_a=_reps("inv-s25-a", deep),
                           inv_s10_b=_reps("inv-s10-b", NOISY), inv_s10_a=_reps("inv-s10-a", NOISY)))
    assert vd["word"] == "못 가름"
    assert vd["values"]["ladder"]["0.25"]["over"] is True and vd["values"]["ladder"]["0.05"]["over"] is False
    assert vd["values"]["ladder"]["0.25"]["threshold"] == pytest.approx(-0.075)


def test_clump_words():
    hold = [0.001, -0.001, 0.002, -0.002, 0.001, -0.001]
    vd = si.verdict(_world(inv_c10_b=_reps("inv-c10-b", hold), inv_c10_a=_reps("inv-c10-a", hold)))
    assert vd["clump"]["0.10"] == "덩어리가 지킨다"              # 흩어 −0.06 · 덩어리 0 → C +0.06
    vd = si.verdict(_world(inv_c10_b=_reps("inv-c10-b", DOWN), inv_c10_a=_reps("inv-c10-a", DOWN)))
    assert vd["clump"]["0.10"] == "덩어리도 못 지킨다"
    assert vd["clump"]["0.25"] == "못 가름"
    assert vd["values"]["clump"]["0.10"]["C"]["mean"] == pytest.approx(0.0, abs=1e-12)


def test_description_counts_the_runs_where_the_minority_died_out():
    gone = _reps("inv-s05-b", -0.04)
    for r in gone[:4]:
        r["trace"] = [[0, 950, 50], [4000, 990, 10], [6500, 1000, 0], [8000, 1000, 0]]
    vd = si.verdict(_world(inv_s05_b=gone, inv_s05_a=_reps("inv-s05-a", -0.04)))
    assert vd["values"]["ladder"]["0.05"]["extinct"] == 4
    assert vd["values"]["ladder"]["0.05"]["extinct_steps"] == [6500] * 4


# ---------------------------------------------------------------- 명령줄
def test_run_command_is_blind_and_judge_prints_only_what_it_read(tmp_path, capsys):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(300)
    p = ckpt.save(w, tmp_path)
    out = tmp_path / "o"
    assert si.main(["run", str(p), "--arms", "lab-s10,inv-s10-b", "--json-dir", str(out), "--burn", "5", "--steps", "30",
                    "--rep0", "20", "--set", "sync_bite=0.0375", "--blind"]) == 0
    d = json.loads((out / "inv-s10-b.json").read_text())
    assert d["arm"] == "inv-s10-b" and d["reps"][0]["rep"] == 20 and d["args"]["set"] == ["sync_bite=0.0375"]
    err = capsys.readouterr().err
    assert "[inv-s10-b] 판 20" in err and "share" not in err and " m " not in err
    for arm, reps in _world(lab_s05=_reps("lab-s05", DOWN)).items():
        (out / f"{arm}.json").write_text(json.dumps({"arm": arm, "reps": reps}))
    assert si.main(["judge", *[str(x) for x in sorted(out.glob("*.json"))], "--json", str(tmp_path / "v.json")]) == 0
    text = capsys.readouterr().out
    assert "도구 깨짐" in text and "[main]" not in text and "[labels]" in text
    assert json.loads((tmp_path / "v.json").read_text())["verdict"]["word"].startswith("도구 깨짐")
