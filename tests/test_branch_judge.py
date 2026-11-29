"""진화 갈래 판정(branch_judge) 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_branch_judge.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import branch_judge as bj  # noqa: E402

SIX = [0.17, 0.15, 0.18, 0.16, 0.17, 0.15]


def _shift(xs, by):
    return [x + by for x in xs]


def test_button_a_needs_both_pairs_past_two_sd():
    both = bj.button_a({"B-a": _shift(SIX, -0.10), "B-b": _shift(SIX, -0.08)}, {"B-a": SIX, "B-b": SIX})
    assert both["verdict"] == "줄었다(불신)"
    one = bj.button_a({"B-a": _shift(SIX, -0.10), "B-b": SIX[::-1]}, {"B-a": SIX, "B-b": SIX})
    assert one["verdict"] == "가를 수 없음"
    up = bj.button_a({"B-a": _shift(SIX, 0.10), "B-b": _shift(SIX, 0.07)}, {"B-a": SIX, "B-b": SIX})
    assert up["verdict"] == "늘었다"


def test_button_a_pairs_by_probe_seed():
    # 짝지으면 차가 한결같고(sd 0에 가까움), 섞으면 판 간 흩어짐에 묻힌다
    c = [0.10, 0.30, 0.20, 0.40, 0.25, 0.15]
    b = [x - 0.02 for x in c]
    got = bj.button_a({"B-a": b, "B-b": b}, {"B-a": c, "B-b": c})
    assert got["verdict"] == "줄었다(불신)"
    assert abs(got["pairs"]["B-a"]["mean"] + 0.02) < 1e-12


def test_button_b_selective_wholesale_and_neither():
    i = {"B-a": True, "B-b": True, "C-a": False, "C-b": False}
    n = {"B-a": True, "B-b": True, "C-a": True, "C-b": True}
    assert bj.button_b(i, n) == "가려서 불신"
    i = dict.fromkeys(i, False)
    assert bj.button_b(i, {"B-a": False, "B-b": False, "C-a": True, "C-b": True}) == "통째로 불신"
    assert bj.button_b(i, {"B-a": True, "B-b": False, "C-a": True, "C-b": True}) == "가를 수 없음"
    assert bj.button_b(i, n) == "가를 수 없음"


def test_convention_a_needs_size_and_seven_of_eight():
    flat = {"F-0": 0.55, "F-1": 0.56}
    play = {f"K-{i}": 0.80 + 0.01 * i for i in range(8)}
    got = bj.convention_a(play, flat)
    assert got["verdict"] == "늘었다" and got["above"] == 8 and got["hard"] == 0
    play["K-0"] = play["K-1"] = 0.50          # 여섯만 대조보다 높다
    assert bj.convention_a(play, flat)["verdict"] == "가를 수 없음"
    wide = {f"K-{i}": v for i, v in enumerate([0.57, 0.58, 0.95, 0.57, 0.99, 0.58, 0.57, 0.60])}
    got = bj.convention_a(wide, flat)          # 모두 높지만 갈래 간 흩어짐이 차보다 크다
    assert got["above"] == 8 and got["hard"] == 2 and got["verdict"] == "가를 수 없음"


def test_convention_b_follows_the_written_order():
    p = lambda *v: {f"K-{i}": x for i, x in enumerate(v)}  # noqa: E731
    assert bj.convention_b(p(0.9, 0.95, 0.1, 0.05, 0.5, 0.5, 0.5, 0.5))["verdict"] == "갈래마다 다르게 굳는다"
    assert bj.convention_b(p(0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.5, 0.5))["verdict"] == "출발점의 치우침이 정한다"
    assert bj.convention_b(p(0.9, 0.9, 0.9, 0.5, 0.5, 0.5, 0.5, 0.1))["verdict"] == "한쪽으로 굳지 않는다"
    assert bj.convention_b(p(0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.1, 0.5))["verdict"] == "가를 수 없음"


def test_tail_means_take_last_100k_and_dedupe_resumed_rows(tmp_path):
    f = tmp_path / "progress.jsonl"
    rows = [{"rel": r, "A": 0.5 if r <= 400_000 else 0.9, "p": 0.3, "pop": 1000} for r in range(10_000, 500_001, 10_000)]
    rows.insert(5, {"rel": 500_000, "A": 0.0, "p": 0.0, "pop": 0})   # 이어 돌리기 전의 옛 줄 — 뒤의 것이 이긴다
    f.write_text("\n".join(json.dumps(r) for r in rows) + '\n{"rel": 510000, "A": 0.')   # 쓰다 만 끝 줄은 건너뛴다
    t = bj.tail_means(bj.read_rows(f))
    assert t["end"] == 500_000 and t["n"] == 10
    assert abs(t["A"] - 0.9) < 1e-12 and abs(t["A_prev"] - 0.5) < 1e-12


def test_extension_only_when_not_raised_and_six_rising():
    rising = {f"K-{i}": {"A": 0.6, "A_prev": 0.55} for i in range(6)}
    rising.update({"K-6": {"A": 0.5, "A_prev": 0.55}, "K-7": {"A": 0.5, "A_prev": 0.55}})
    assert bj.convention_extend("가를 수 없음", rising) is True
    assert bj.convention_extend("늘었다", rising) is False
    rising["K-0"] = {"A": 0.5, "A_prev": 0.55}
    assert bj.convention_extend("가를 수 없음", rising) is False


def test_extension_is_only_for_the_first_verdict_at_500k():
    rising = {f"K-{i}": {"A": 0.6, "A_prev": 0.55, "end": 500_000} for i in range(8)}
    assert bj.convention_extend("가를 수 없음", rising) is True
    for t in rising.values():
        t["end"] = 1_000_000
    assert bj.convention_extend("가를 수 없음", rising) is False


def test_convention_a_counts_only_branches_above_both_controls():
    flat = {"F-0": 0.55, "F-1": 0.80}
    play = {f"K-{i}": 0.75 for i in range(8)}      # 한 대조보다만 높다
    got = bj.convention_a(play, flat)
    assert got["above"] == 0 and got["verdict"] == "가를 수 없음"


def test_button_b_reads_selective_first_when_both_hold():
    i = {"B-a": True, "B-b": True, "C-a": False, "C-b": False}
    n = {"B-a": False, "B-b": False, "C-a": True, "C-b": True}
    assert bj.button_b(i, n) == "가려서 불신"
