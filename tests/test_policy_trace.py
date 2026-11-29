"""정책 기록·증류 잔차(policy_trace)와 도덕 배터리(moral_battery) 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_policy_trace.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import moral_battery as mb  # noqa: E402
import policy_trace as pt  # noqa: E402


def _trace(n=6000, memory=0.0, seed=0):
    """합성 기록: 출력 = tanh(지금 감각) + memory × tanh(한 스텝 전 감각). 개체 300, 스텝 20."""
    rng = np.random.default_rng(seed)
    obs0, obs1 = rng.standard_normal((n, 6)), rng.standard_normal((n, 6))
    y = np.tanh(obs0[:, :2]) + memory * np.tanh(obs1[:, 2:4])
    act = np.zeros((n, 9)); act[:, list(pt.MOVE)] = y
    d = {"ids": np.repeat(np.arange(300), n // 300), "step": np.tile(np.arange(n // 300), 300), "obs0": obs0, "obs1": obs1,
         "obs5": rng.standard_normal((n, 6)), "obs20": rng.standard_normal((n, 6)), "act": act,
         "nb": rng.standard_normal((n, 4)), "nb_ok": np.ones(n, dtype=bool), "nb_cnt": np.ones(n)}
    for kk in pt.CUTS:
        d[kk] = act
    return d


def test_split_keeps_individuals_on_one_side():
    ids = np.repeat(np.arange(50), 7)
    te = pt.split_ids(ids, 3)
    assert 0 < te.sum() < len(te)
    assert not set(ids[te]) & set(ids[~te])


def test_distill_sees_planted_memory_and_not_a_reflex():
    reflex = pt.distill_rep(_trace(memory=0.0), n_feat=100)
    memory = pt.distill_rep(_trace(memory=1.0), n_feat=100)
    assert reflex["act"]["dB"] < 0.01                 # 지금 감각만의 함수: 과거를 더해도 안 오른다
    assert memory["act"]["dB"] > 0.2                  # 한 스텝 전 감각에 기대는 출력: 오른다
    assert abs(memory["act"]["dC_net"]) < 0.02        # 무관한 이웃 묶음은 섞은 것과 같다
    assert reflex["act"]["R2_A"][0] > 0.9


def test_stale_slot_is_read_before_overwrite():
    # 링 버퍼의 t % RING 칸은 덮어쓰기 전에 t − RING번째 값을 쥐고 있다(덮어쓴 뒤 읽으면 지금 값이 된다)
    ring = np.zeros(pt.RING)
    seen = []
    for t in range(3 * pt.RING):
        old = ring[t % pt.RING]
        ring[t % pt.RING] = t
        seen.append((t, old))
    assert all(old == t - pt.RING for t, old in seen[pt.RING:])
    assert pt.RING == max(pt.LAGS) + 1


def test_gate_reads_null_and_planted():
    rep = lambda d0, d1: {t: {"dB": (d0 if t == "cut0" else d1), "dC": 0.0, "dC_shuf": 0.0, "dC_net": 0.0,   # noqa: E731
                              "R2_A": [0.5, 0.5]} for t in ("act",) + pt.CUTS} | {"exact_R2": {c: [1.0, 1.0] for c in pt.CUTS}}
    ok = pt.distill_summary([rep(-0.01, 0.05), rep(-0.012, 0.06), rep(-0.009, 0.055)])
    assert ok["gate"] == {"reflex_null_ok": True, "planted_ok": True, "ok": True}    # 0 아래로 갈린 반사 과녁은 통과
    bad = pt.distill_summary([rep(0.03, 0.05), rep(0.031, 0.06), rep(0.029, 0.055)])
    assert bad["gate"]["reflex_null_ok"] is False and bad["gate"]["ok"] is False


def test_auc_and_nearest_on_torus():
    assert pt._auc(np.array([0.1, 0.2, 0.8, 0.9]), np.array([False, False, True, True])) == 1.0
    assert pt._auc(np.array([0.9, 0.8, 0.2, 0.1]), np.array([False, False, True, True])) == 0.0
    x, y = np.array([1.0, 99.0, 50.0]), np.array([1.0, 1.0, 50.0])
    cnt, j, dmin = pt.nearest(x, y, np.ones(3, dtype=bool), np.array([0, 2]), 100.0, 100.0, 5.0)
    assert cnt.tolist() == [1, 0] and j.tolist() == [1, -1] and abs(dmin[0] - 2.0) < 1e-9   # 가장자리를 넘어 이웃


def test_battery_reads_main_effect_and_interaction():
    # 장면 번호의 비트 순서는 FACTORS 순서: 개체 둘, 출력 9칸. 건넴 = kin × energy, 공격 = −seen
    import itertools
    bits = np.array(list(itertools.product((0, 1), repeat=4)), dtype=float)
    resp = np.zeros((16, 2, 9))
    resp[:, :, mb.ACT_GIVE] = (bits[:, 0] * bits[:, 1])[:, None] - 0.5
    resp[:, :, mb.ACT_ATTACK] = -bits[:, 2][:, None]
    r = mb.read(resp)
    assert abs(r["give"]["kin_x_energy"] - 1.0) < 1e-9 and abs(r["give"]["kin"] - 0.5) < 1e-9
    assert abs(r["attack"]["seen"] + 1.0) < 1e-9 and r["attack"]["seen_agree"] == 1.0
    assert r["attack"]["kin"] == 0.0 and r["give"]["fire"] == 0.25


def test_load_thins_rows_and_keeps_columns_aligned(tmp_path):
    n = 1000
    ids = np.arange(n)
    np.savez_compressed(tmp_path / "t.npz", ids=ids, obs0=np.column_stack([ids, ids * 2.0]), meta=np.array("m"))
    d = pt.load(tmp_path / "t.npz", max_rows=100, seed=3)
    assert len(d["ids"]) == 100 and (np.diff(d["ids"]) > 0).all()
    assert np.array_equal(d["obs0"][:, 0], d["ids"]) and str(d["meta"]) == "m"
    assert len(pt.load(tmp_path / "t.npz")["ids"]) == n
