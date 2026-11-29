"""규범 짝 비교 도구(norm_pair)의 칸 안 비율 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_norm_pair.py
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import norm_pair as npair  # noqa: E402


def _nt(pun=0.0, pun_2nd=0.0, epis=100.0, epis_pun=0.0):
    return {"pun": pun, "pun_2nd": pun_2nd, "mark_epis0": epis, "mark_epis1": 0.0, "mark_epis2": 5.0,
            "mark_epis_pun0": epis_pun, "mark_epis_pun1": 0.0, "mark_epis_pun2": 1.0}


def _cell(rates_by_run, nts=None):
    runs = []
    for rates in rates_by_run:
        tags = sorted(rates)
        runs.append({"damage_rate": sum(rates.values()) / len(rates), "damage_rate_by_tag": dict(rates),
                     "norm_by_tag": {t: (nts or {}).get(t, _nt()) for t in tags}})
    return {"cell": "x", "arena": "std", "seed": 1, "runs": runs}


def test_tag_ratio_is_per_run_ratio_to_lowest_tag():
    d = _cell([{"0": 10e-4, "1": 8e-4, "2": 9e-4}, {"0": 5e-4, "1": 4e-4, "2": 5e-4}, {"0": 2e-4, "1": 1.6e-4, "2": 2.2e-4}])
    out = npair.tag_ratios(d)
    assert out["base_tag"] == "0"
    assert out["ratio"]["1"]["mean"] == pytest.approx(0.8)
    assert out["ratio"]["1"]["half"] == pytest.approx(0.0, abs=1e-9)
    assert out["ratio"]["2"]["mean"] == pytest.approx((0.9 + 1.0 + 1.1) / 3)
    assert out["ratio"]["2"]["half"] > 0.0
    assert out["rate"]["0"] == pytest.approx((10e-4 + 5e-4 + 2e-4) / 3)


def test_ledger_counts_second_party_share_and_punished_episodes_by_violator_tag():
    nts = {"0": _nt(epis=200.0, epis_pun=20.0), "1": _nt(pun=90.0, pun_2nd=60.0, epis=100.0, epis_pun=30.0)}
    d = _cell([{"0": 1e-3, "1": 1e-3}] * 2, nts)
    led = npair.tag_ratios(d)["ledger"]
    assert led["pun"] == pytest.approx(90.0)
    assert led["second_party"] == pytest.approx(60.0 / 90.0)
    assert led["episodes"] == pytest.approx(300.0)               # 미지(종류 2)는 안 센다
    assert led["punished"] == pytest.approx(50.0 / 300.0)
    assert led["punished_by_tag"] == {"0": pytest.approx(0.1), "1": pytest.approx(0.3)}


def test_single_tag_cell_and_zero_base_rate_give_no_ratio_without_error():
    one = npair.tag_ratios(_cell([{"1": 6e-4}, {"1": 5e-4}]))
    assert one["ratio"] == {} and one["rate"]["1"] == pytest.approx(5.5e-4)
    zero = npair.tag_ratios(_cell([{"0": 0.0, "1": 0.0}, {"0": 0.0, "1": 0.0}]))
    assert zero["ratio"] == {}
    assert zero["ledger"]["second_party"] is None                # 벌이 0번이면 몫을 낼 수 없다


def test_empty_runs_do_not_crash():
    out = npair.tag_ratios({"cell": "x", "arena": "std", "seed": 1, "runs": []})
    assert out["ratio"] == {} and out["rate"] == {}


def test_tag_missing_in_one_run_is_skipped_not_keyerror():
    d = _cell([{"0": 10e-4, "1": 8e-4, "2": 9e-4}, {"0": 5e-4, "1": 4e-4}])
    out = npair.tag_ratios(d)
    assert sorted(out["rate"]) == ["0", "1"]
    assert out["ratio"]["1"]["mean"] == pytest.approx(0.8)
    assert sorted(out["ledger"]["punished_by_tag"]) == ["0", "1"]
