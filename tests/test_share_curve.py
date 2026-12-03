"""아는 쪽 몫 곡선 읽기(share_curve)의 낱말 · 도구 확인 · 손셈 시험 — 합성 json만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_share_curve.py
"""
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import info_value as iv  # noqa: E402
import share_curve as sc  # noqa: E402

CFG = {"food_inflow": 9.0, "food_energy": 1.0}
N, AVG = 1350, 0.0065                      # 처음 머릿수 · 개체-스텝당 평균 섭취(제로섬: 유입 ÷ 머릿수)
NOISE = [0.004, -0.003, 0.001, -0.005, 0.002, 0.003]


def _rep(i, f, rho, grain=1.0, avg=AVG):
    """총 섭취가 묶인 세계의 한 판: 아는 쪽 = 평균 × (1 + ρ) ÷ (1 + fρ), 가기만 하는 쪽 = 평균 ÷ (1 + fρ)."""
    nk = int(round(f * N))
    wg = avg / (1.0 + f * rho)
    wk = wg * (1.0 + rho)
    rate = [0.0, 0.0, wk, 0.0, wg]
    r = {"rep": i, "seed": 9900 + i, "start_step": 3000 + 3000 * i, "pop0": [0, 0, nk, 0, N - nk],
         "pop1": [0, 0, nk + 5, 0, N - nk - 5], "agent_steps": [0.0, 0.0, 3000.0 * nk, 0.0, 3000.0 * (N - nk)],
         "intake_rate": rate, "intake_rate_f": rate, "meal_rate": [x / grain for x in rate],
         "founder_surv": [0.0, 0.0, 0.42, 0.0, 0.40], "ledger_rel": 1e-12}
    r.update(iv.contrasts(r))
    return r


def _json(f, rhos, grain=1.0, avg=AVG):
    reps = [_rep(i, f, rho, grain, avg) for i, rho in enumerate(rhos)]
    return {"args": {"shares": [0.0, f, 0.0, 1.0 - f], "set": [f"food_energy={grain:g}"], "ckpt": "/없는/길.npz"},
            "reps": reps, "summary": iv.summarize(reps)}


def _arms(rho_lo, rho_hi, grain=1.0, mid=0.08):
    """팔 넷(0.02 · 0.125 · 0.5 · 0.95) — 양 끝의 판별 ρ를 준다."""
    return [_json(0.5, [mid + e for e in NOISE], grain), _json(0.02, rho_lo, grain),
            _json(0.95, rho_hi, grain), _json(0.125, [mid + e for e in NOISE], grain)]


def _flat(v):
    return [v + e for e in NOISE]


def _judge(rho_lo, rho_hi, **kw):
    ds = _arms(rho_lo, rho_hi, **kw)
    return sc.judge(ds, cfgs=[CFG] * len(ds))


def test_word_a_follows_the_pre_registered_thresholds():
    assert _judge(_flat(0.08), _flat(0.20))["word_a"] == sc.A_UP
    assert _judge(_flat(0.20), _flat(0.08))["word_a"] == sc.A_DOWN
    assert _judge(_flat(0.08), _flat(0.08))["word_a"] == sc.A_NONE
    # 차이가 작으면(문턱 0.05 아래) 흩어짐이 작아도 못 가른다
    lo = _flat(0.08)
    assert _judge(lo, [x + 0.03 for x in lo])["word_a"] == sc.A_NONE
    # 평균이 문턱을 넘어도 판 간 흩어짐이 크면 못 가른다
    wide = [0.30, -0.10, 0.35, -0.05, 0.25, 0.20]
    v = _judge([0.08] * 6, [0.08 + x for x in wide])
    assert v["word_a"] == sc.A_NONE and v["curves"][0]["a"]["mean"] == pytest.approx(sum(wide) / 6)
    # 판 수가 모자라면 낱말을 내지 않는다
    ds = [_json(0.02, _flat(0.08)), _json(0.95, _flat(0.20)[:5])]
    v = sc.judge(ds, cfgs=[CFG] * 2)
    assert v["word_a"] == sc.W_VOID and v["word_b"] == sc.W_VOID and not v["tool_ok"]


def test_arms_are_sorted_paired_and_described():
    lo = _flat(0.08)
    hi = [x + 0.12 for x in lo]
    c = _judge(lo, hi)["curves"][0]
    assert [a["f"] for a in c["arms"]] == [0.02, 0.125, 0.5, 0.95] and (c["f_lo"], c["f_hi"]) == (0.02, 0.95)
    assert c["tool_ok"] and c["bad"] == [] and c["intake_ok"] and c["intake_spread"] == pytest.approx(0.0, abs=1e-3)   # 머릿수 반올림만큼
    a = c["a"]
    assert a["n"] == 6 and a["pos"] == 6 and a["mean"] == pytest.approx(0.12) and a["sd"] == pytest.approx(0.0, abs=1e-9)
    assert c["arms"][0]["rho"]["mean"] == pytest.approx(sum(lo) / 6) and c["arms"][0]["rows"][3]["rho"] == pytest.approx(lo[3])
    assert c["arms"][0]["share_steps"]["mean"] == pytest.approx(27 / 1350)
    assert c["order"] == "차례 아님"                      # 가운데 두 팔의 ρ가 같다
    assert sc.order([0.01, 0.02, 0.05, 0.09]) == "차례대로 오름" and sc.order([0.3, 0.2, 0.1, 0.0]) == "차례대로 내림"
    assert sc.order([0.1, None, 0.2]) == "셈 없음"


def test_b_matches_the_ledger_hand_count_when_rho_is_flat():
    # ρ가 f와 무관하게 +0.082면 아는 쪽의 섭취는 0.02 → 0.95에서 −7.1%로 정해진다(제로섬 장부)
    assert sc.hand_loss(0.082, 0.02, 0.95) == pytest.approx(-0.0707, abs=5e-4)
    assert sc.hand_loss(0.247, 0.02, 0.95) == pytest.approx(-0.186, abs=1e-3)
    c = _judge(_flat(0.082), _flat(0.082))["curves"][0]
    assert c["word_a"] == sc.A_NONE and c["word_b"] == sc.B_LESS and c["b_t"]
    assert c["b"]["mean"] == pytest.approx(-0.0707, abs=2e-3) and c["b_minus_hand"] == pytest.approx(0.0, abs=2e-3)
    assert c["hand_from_rho"] == pytest.approx(c["b"]["mean"], abs=1e-3)
    # 앎의 값이 사라지는 세계: (B)가 손셈보다 더 깊이 내려간다 — (A)와 같은 말
    c = _judge(_flat(0.20), [0.02 + e for e in reversed(NOISE)])["curves"][0]
    assert c["word_a"] == sc.A_DOWN and c["a_t"]["down"] and not c["a_t"]["up"] and c["b_minus_hand"] < -0.05


def test_tool_checks_catch_a_broken_arm():
    def bad_of(mut):
        ds = _arms(_flat(0.08), _flat(0.08))
        mut(ds)
        return sc.judge(ds, cfgs=[CFG] * 4)

    def shift_share(ds):
        ds[1]["reps"][2]["pop0"] = [0, 0, 60, 0, N - 60]
    v = bad_of(shift_share)
    assert not v["tool_ok"] and any("처음 몫" in b for b in v["curves"][0]["bad"])

    def other_tag(ds):
        ds[0]["reps"][0]["pop0"] = [3, 0, 672, 0, 675]
    assert any("태그 0 · 1 · 3" in b for b in bad_of(other_tag)["curves"][0]["bad"])

    def meal(ds):
        ds[2]["reps"][1]["meal_rate"] = [x / 2 for x in ds[2]["reps"][1]["meal_rate"]]
    assert any("끼니당 섭취" in b for b in bad_of(meal)["curves"][0]["bad"])

    def ledger(ds):
        ds[3]["reps"][4]["ledger_rel"] = 1e-3
    assert any("장부 잔차" in b for b in bad_of(ledger)["curves"][0]["bad"])

    def unpaired(ds):
        ds[2]["reps"][5]["start_step"] += 1
    assert any("시작 스텝" in b for b in bad_of(unpaired)["curves"][0]["bad"])
    # 총 섭취가 팔 사이 5% 넘게 다르면 (B)의 손셈 읽기를 안 쓴다(도구 확인과는 따로 적는다)
    ds = [_json(0.02, _flat(0.08)), _json(0.95, _flat(0.08), avg=AVG * 1.08)]
    c = sc.judge(ds, cfgs=[CFG] * 2)["curves"][0]
    assert not c["intake_ok"] and c["intake_spread"] == pytest.approx(0.08, abs=1e-3)
    out = io.StringIO()
    sc.print_judge({"word_a": c["word_a"], "word_b": c["word_b"], "tool_ok": c["tool_ok"], "curves": [c]}, out=out)
    assert "손셈 읽기를 안 쓴다" in out.getvalue()
    with pytest.raises(ValueError):
        sc.judge([_json(0.02, _flat(0.08)), _json(0.02, _flat(0.08))], cfgs=[CFG] * 2)
    with pytest.raises(ValueError):
        sc.share_of({"args": {"shares": None}})


def test_side_grain_gets_numbers_but_no_word():
    ds = _arms(_flat(0.08), _flat(0.08)) + _arms(_flat(0.25), _flat(0.50), grain=4.0)
    v = sc.judge(ds, cfgs=[CFG] * 8)
    assert [c["grain"] for c in v["curves"]] == [1.0, 4.0] and v["tool_ok"]
    side = v["curves"][1]
    assert side["word_a"] == sc.W_DESC and side["word_b"] == sc.W_DESC and side["a"]["mean"] == pytest.approx(0.25)
    assert v["word_a"] == sc.A_NONE and side["hand"] == pytest.approx(-0.186, abs=1e-3)
    out = io.StringIO()
    sc.print_judge(v, out=out)
    assert out.getvalue().startswith(f"낱말 (A): {sc.A_NONE}") and "굵기 4×(곁 — 서술만)" in out.getvalue()
    assert sc.A_UP not in out.getvalue()               # 곁 굵기에는 낱말을 안 찍는다(셈이 "커진다" 꼴이어도)
    # 팔이 빠지면 다른 끝점으로 Δρ를 내게 되므로 도구 확인에 걸린다
    v3 = sc.judge(_arms(_flat(0.08), _flat(0.20))[:3], cfgs=[CFG] * 3)
    assert not v3["tool_ok"] and any("팔이 기준" in b for b in v3["curves"][0]["bad"])
    json.dumps(v, default=float)
    # 주 굵기가 없으면 낱말을 내지 않는다
    assert sc.judge(_arms(_flat(0.25), _flat(0.50), grain=4.0), cfgs=[CFG] * 4)["word_a"] == sc.W_VOID


def test_read_refuses_a_second_reading(tmp_path, capsys):
    files = []
    for d in _arms(_flat(0.08), _flat(0.20)):
        p = tmp_path / f"g1-f{int(sc.share_of(d) * 100):02d}.json"
        p.write_text(json.dumps(d))
        files.append(str(p))
    assert sc.main(["read", *files, "--json", str(tmp_path / "v.json")]) == 0
    assert json.loads((tmp_path / "v.json").read_text())["word_a"] == sc.A_UP
    assert f"낱말 (A): {sc.A_UP}" in capsys.readouterr().out
    assert sc.main(["read", *files, "--json", str(tmp_path / "v.json")]) == 1
