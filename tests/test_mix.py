"""공격 갈래가 섞여 멈추는가 서술(sessions/develop/run7/mix.py) 시험 — 손으로 만든 표로 토막마다의 수를 맞댄다.

    python3 -m pytest -q tests/test_mix.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "sessions" / "develop" / "run7"))

import mix as mx  # noqa: E402


def test_segments_from_a_hand_made_table():
    rows, par = [], []
    def add(i, bins, a_at=(), parent=-1):                     # 표의 줄 꼴: 칸 · 번호 · H · Hi · A
        for b in bins:
            rows.append([b, i, 0, 0, int(b in a_at)])
            par.append(parent)
    add(1, range(4), a_at=(0,))                                # 고르는 개체
    add(2, range(4))
    add(3, range(4))
    add(4, (1, 2, 3), parent=1)                                # 토막 1에 난 고르는 부모의 자식
    add(5, (2, 3), parent=2)                                   # 토막 2 · 안 고르는 부모의 자식
    add(6, (2, 3), a_at=(3,), parent=1)                        # 토막 2 · 고르는 부모의 자식(저도 고른다)
    add(7, (3,), parent=99)                                    # 부모가 표에 없다 — 자식으로 안 센다
    d = mx.mix(np.array(rows), np.array(par), per=2)
    s0, s1 = d["segments"]
    assert d["n_seg"] == 2 and d["ids"] == 7 and d["chose"] == 2
    assert (s0["n_att"], s0["n_non"], s0["kids_att"], s0["kids_non"], s0["w"], s0["raw"]) == (1, 3, 1, 0, None, None)
    assert (s1["n_att"], s1["n_non"], s1["kids_att"], s1["kids_non"], s1["raw"]) == (2, 5, 1, 1, 1.0)
    assert abs(s1["w"] - 2.5) < 1e-12 and abs(s1["f"] - 2 / 7) < 1e-12
    assert d["rho"] is None and d["word"] == mx.W_VOID and d["n_used"] == 1
    mx.show("손 표", d, out=open("/dev/null", "w"))


def test_spearman_and_words():
    assert mx.spearman([1, 2, 3, 4], [9, 7, 5, 1]) == -1.0
    assert abs(mx.spearman([1, 2, 3, 4], [1, 3, 2, 4]) - 0.8) < 1e-12
    assert mx.spearman([1, 1, 1], [1, 2, 3]) is None and mx.spearman([1, 2], [2, 1]) is None
