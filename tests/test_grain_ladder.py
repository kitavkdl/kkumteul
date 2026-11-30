"""먹이 알갱이 굵기 사다리 읽기(grain_ladder)의 낱말 · 눈금 셈 시험 — 합성 json만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_grain_ladder.py
"""
import io
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import grain_ladder as gl  # noqa: E402
import info_value as iv  # noqa: E402

CFG = {"food_inflow": 9.0, "food_energy": 1.0}


def _json(grain, vals, n_food=180.0):
    """주 값이 판마다 vals인 합성 결과. 요약은 info_value의 셈 그대로."""
    reps = []
    for v in vals:
        r = {"intake_rate_f": [0.10, 0.10, 0.10 * (1.0 + v), 0.10, 0.10], "intake_rate": [0.10] * 5, "meal_rate": [0.1] * 5,
             "pop0": [600, 150, 150, 150, 150], "pop1": [700, 100, 160, 20, 90], "armed_frac": [0.45] * 5,
             "fired_frac": [0.0, 0.3, 0.2, 0.3, 0.4], "meal_gap_cv": [1.0 + 0.1 * grain] * 5,
             "meal_gap_mean": [30.0 * grain] * 5, "meal_size": [float(grain)] * 5, "food_alive_mean": n_food}
        r.update(iv.contrasts(r))
        reps.append(r)
    return {"args": {"set": [] if grain == 1 else [f"food_energy={grain}"], "ckpt": "/없는/길.npz"},
            "reps": reps, "summary": iv.summarize(reps)}


FLAT = [0.05, -0.01, 0.08, 0.02, 0.09, 0.01]          # 평균 +4% · sd 4% → 안 섬
UP = [0.10, 0.12, 0.09, 0.11, 0.13, 0.10]             # 평균 +10.8% · sd 1.5% → 섬


def _word(a, b, c):
    return gl.judge([_json(4, c), _json(1, a), _json(2, b)], cfgs=[CFG] * 3)


def test_words_follow_the_pre_registered_table():
    assert _word(FLAT, FLAT, FLAT)["word"] == gl.W_FLAT
    assert _word(FLAT, FLAT, UP)["word"] == gl.W_UP
    assert _word(FLAT, UP, UP)["word"] == gl.W_UP
    assert _word(FLAT, UP, FLAT)["word"] == gl.W_SPLIT
    assert _word(UP, FLAT, UP)["word"] == gl.W_BASE and _word(UP, FLAT, FLAT)["word"] == gl.W_BASE
    # 가장 굵은 눈금이 서도 평균이 대조보다 낮으면 "따라 선다"가 아니다
    wide = [0.30, -0.10, 0.35, -0.05, 0.25, 0.20]     # 평균 +14% · sd 19% → 안 섬
    assert _word(wide, FLAT, UP)["word"] == gl.W_SPLIT
    # 판 수가 모자라면 낱말을 내지 않는다
    assert gl.judge([_json(1, FLAT), _json(4, UP[:5])], cfgs=[CFG] * 2)["word"] == gl.W_VOID
    assert gl.judge([_json(4, UP)], cfgs=[CFG])["word"] == gl.W_VOID
    with pytest.raises(ValueError):
        gl.judge([_json(2, UP), _json(2, FLAT)], cfgs=[CFG] * 2)


def test_rungs_are_sorted_and_carry_the_scale_values():
    v = _word(FLAT, FLAT, UP)
    assert [r["grain"] for r in v["rungs"]] == [1.0, 2.0, 4.0]
    top = v["rungs"][-1]
    assert top["stands"] and top["stands_t"] and not v["rungs"][0]["stands"] and not v["rungs"][0]["stands_t"]
    assert math.isclose(top["main"]["mean"], sum(UP) / 6) and top["main"]["ci95"][0] > 0.02
    assert math.isclose(top["food_life"], 180.0 / (9.0 / 4.0)) and math.isclose(v["rungs"][0]["food_life"], 20.0)
    assert math.isclose(top["meal_gap_cv"][0], 1.4) and len(top["by_rep"]) == 6 and top["rep_slope"] is not None
    assert math.isclose(top["cv_T"][0], 1.4 * math.sqrt(120.0 / 1000.0)) and math.isclose(v["rungs"][0]["cv_T"][0], 1.1 * math.sqrt(0.03))
    assert "intake_rate_f_g1_vs4" in top["side"]
    out = io.StringIO()
    gl.print_judge(v, out=out)
    assert out.getvalue().startswith(f"낱말: {gl.W_UP}") and "굵기 4×" in out.getvalue()
    json.dumps(v, default=float)


def test_scale_survives_a_group_with_too_few_meal_gaps():
    # 한 판의 한 무리(머릿수가 무너진 헛 아는 쪽)에 간격이 없어도 손 안 댄 쪽의 눈금은 남는다
    d = _json(4, UP)
    d["reps"][2]["meal_gap_cv"][3] = None
    d["reps"][2]["meal_gap_mean"][3] = None
    d["summary"] = iv.summarize(d["reps"])
    assert d["summary"]["meal_gap_cv"][0] == pytest.approx(1.4) and d["summary"]["meal_gap_cv"][3] == pytest.approx(1.4)
    for k in ("meal_gap_cv", "meal_gap_mean"):          # 옛 요약(눈금을 통째로 뺀 꼴)이어도 판별 값에서 되살린다
        d["summary"].pop(k)
    r = gl.rung(d, CFG)
    assert r["meal_gap_cv"][0] == pytest.approx(1.4) and r["cv_T"][0] == pytest.approx(1.4 * math.sqrt(0.12))
    for rep in d["reps"]:
        rep["meal_gap_cv"][3] = None
    assert gl.rung(d, CFG)["cv_T"][3] is None and iv.mean_skip_none([3.0, None, 5.0]) == 4.0
    out = io.StringIO()
    gl.print_judge(gl.judge([_json(1, FLAT), d], cfgs=[CFG] * 2), out=out)
    assert "먹은 양의 CV" in out.getvalue()


def test_read_refuses_a_second_reading(tmp_path, capsys):
    files = []
    for g, vals in ((1, FLAT), (2, FLAT), (4, FLAT)):
        p = tmp_path / f"g{g}.json"
        p.write_text(json.dumps(_json(g, vals)))
        files.append(str(p))
    assert gl.main(["read", *files, "--json", str(tmp_path / "v.json")]) == 0
    assert json.loads((tmp_path / "v.json").read_text())["word"] == gl.W_FLAT
    assert f"낱말: {gl.W_FLAT}" in capsys.readouterr().out
    assert gl.main(["read", *files, "--json", str(tmp_path / "v.json")]) == 1


def test_grain_comes_from_the_set_argument():
    assert gl.grain_of({"args": {"set": ["seed=3", "food_energy=2"]}}) == 2.0
    assert gl.grain_of({"args": {}}) == 1.0 and gl.grain_of({"args": {"set": None}}, 0.5) == 0.5
    assert gl.slope([0.0, 0.1, 0.2, None, 0.3]) == pytest.approx(0.1) and gl.slope([1.0, 2.0]) is None
