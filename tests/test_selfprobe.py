"""selfprobe(은닉 probe 읽기)의 순수 함수 시험 — 릿지 R² · id 단위 나눔 · AUC · 목표 만들기. 엔진을 안 돌린다."""
import importlib.util
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("selfprobe", ROOT / "scripts" / "selfprobe.py")
sp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sp)


def test_ridge_recovers_planted_linear_and_shuffled_is_zero():
    rng = np.random.default_rng(1)
    n = 4000
    X = rng.normal(size=(n, 5)).astype(np.float32)
    X[:, 4] = 3.0                                    # 늘 같은 칸이 섞여도 깨지지 않는다
    y = 2.0 * X[:, 0] - 1.5 * X[:, 1] + 0.5 * X[:, 2] + 0.3 * rng.normal(size=n) + 7.0
    ids = np.repeat(np.arange(n // 4), 4)
    good = sp.probe_cv(X, y, ids, seed=0)
    assert good["r2"]["mean"] > 0.9 and good["r2"]["n_ok"] == sp.REPS
    bad = sp.probe_cv(X[rng.permutation(n)], y, ids, seed=0)
    assert abs(bad["r2"]["mean"]) < 0.05


def test_split_by_id_never_shares_an_individual():
    ids = np.repeat(np.arange(50), 7)
    for seed in range(5):
        tr = sp.split_ids(ids, 0.7, np.random.default_rng(seed))
        assert not (set(ids[tr]) & set(ids[~tr]))
        assert len(set(ids[tr])) == 35 and len(set(ids[~tr])) == 15
    a = sp.split_ids(ids, 0.7, np.random.default_rng(0))
    b = sp.split_ids(ids, 0.7, np.random.default_rng(1))
    assert not np.array_equal(a, b)                  # 서로 다른 무작위 나눔


def test_auc_known_values():
    assert sp.auc_score([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == 1.0
    assert sp.auc_score([1, 1, 0, 0], [0.1, 0.2, 0.8, 0.9]) == 0.0
    assert sp.auc_score([0, 0, 1, 1], [0.1, 0.4, 0.35, 0.8]) == 0.75          # 알려진 예(4쌍 가운데 3쌍 맞음)
    assert sp.auc_score([0, 1, 0, 1], [0.5, 0.5, 0.5, 0.5]) == 0.5            # 모두 같은 점수 = 0.5
    assert sp.auc_score([1, 1, 1], [0.1, 0.2, 0.3]) is None                   # 한쪽 부류만 있으면 없음


def _fake_rec():
    """칸 3개 · 줄 0~6. 칸 0: id 10이 줄 0~6 내내 삶, 줄 3에 새끼(n_off 0→1), 줄 2와 줄 5에 끼니(독은 줄 5).
    칸 1: id 11이 줄 0~3에 삶, 줄 4에 사라짐(나이 100 < max_age 1000 → 굶어 죽음). 칸 2: id 12가 줄 0~6, 줄 6에 늙어 죽을 나이(나이 999)."""
    T, N = 6, 3
    r = {k: np.zeros((T + 1, N), dtype=dt) for k, dt in (("alive", bool), ("ids", np.int64), ("energy", np.float32), ("meals", np.int32),
                                                          ("poison", np.int32), ("n_off", np.int32), ("age", np.int32))}
    r["alive"][:, 0] = True
    r["ids"][:, 0] = 10
    r["energy"][:, 0] = [4.0, 3.0, 5.0, 2.0, 1.0, 6.0, 7.0]
    r["n_off"][3:, 0] = 1
    r["meals"][2:, 0] = 1
    r["meals"][5:, 0] = 2
    r["poison"][5:, 0] = 1
    r["alive"][:4, 1] = True
    r["ids"][:4, 1] = 11
    r["energy"][:4, 1] = [2.0, 1.5, 1.0, 0.5]
    r["age"][:4, 1] = [97, 98, 99, 100]
    r["alive"][:, 2] = True
    r["ids"][:, 2] = 12
    r["energy"][:, 2] = 5.0
    r["age"][:, 2] = [993, 994, 995, 996, 997, 998, 999]
    return r


def test_window_targets_match_hand_count():
    rec = _fake_rec()
    rows = np.array([1, 1, 1, 3])
    slots = np.array([0, 1, 2, 0])
    uids = np.array([10, 11, 12, 10])
    age = np.array([0, 98, 994, 0])
    d = sp.alive_run(rec, rows, slots, uids, 4)
    assert d.tolist() == [4, 2, 4, 3]                 # 줄 1에서 칸 1은 줄 3까지(2스텝) 삶 · 줄 3에서 칸 0은 기록 끝(줄 6)까지 3스텝
    w = sp.window_targets(rec, rows, slots, age, d, 3, 1000)
    assert w["valid"].tolist() == [True, True, True, True]
    assert w["surv"].tolist() == [True, False, True, True]
    assert w["e_k"][0] == 1.0 and w["e_k"][2] == 5.0 and w["e_k"][3] == 7.0     # e(t+3) = 줄 4 · 줄 4 · 줄 6
    assert w["born"].tolist() == [True, False, False, False]                     # 칸 0: 줄 3에 새끼가 줄 1~4 창에 든다 · 줄 3부터의 창엔 안 든다
    assert w["ate"].tolist() == [True, False, False, True]                       # 칸 0의 줄 1~4 창엔 줄 2의 끼니 · 줄 3~6 창엔 줄 5의 끼니
    assert w["poison"].tolist() == [0, 0, 0, 1]
    assert w["died"].tolist() == [False, True, False, False]                     # 칸 1은 줄 4에 사라짐 = 줄 1~4 창 안 굶어 죽음
    assert w["die_ok"].tolist() == [True, True, True, True]                      # 나이 994 + 3 < 1000
    # 늙어 죽을 수 있는 표본(나이 + k ≥ max_age)은 die_k에서 뺀다
    w2 = sp.window_targets(rec, rows, slots, age, d, 3, 996)
    assert w2["die_ok"].tolist() == [True, True, False, True]
    # 기록 밖으로 나가는 창은 valid가 아니다
    w3 = sp.window_targets(rec, rows, slots, age, d, 5, 1000)
    assert w3["valid"].tolist() == [True, True, True, False]


def test_flows_and_terciles_and_within():
    rec = _fake_rec()
    f = sp.window_flows(rec, 1000)
    assert f["births"] == 0                           # 새 id가 안 생긴 가짜 기록
    assert f["deaths_starve_or_killed"] == 1 and f["deaths_old"] == 0     # 칸 1(나이 100)이 줄 4에 사라짐
    g = sp.tercile_groups(np.arange(9.0))
    assert [int(x.sum()) for x in g] == [3, 3, 3]
    assert np.logical_xor.reduce(np.stack(g)).all()   # 세 무리가 겹치지 않고 모두를 덮는다
    # 개체 안 probe: 개체마다 심은 선형 관계가 시간 뒤 30%에서도 R² ~ 1
    rng = np.random.default_rng(3)
    ids = np.repeat(np.arange(4), 200)
    hid = rng.normal(size=(800, 3)).astype(np.float32)
    y = hid[:, 0] * 2.0 + hid[:, 1] + 0.05 * rng.normal(size=800)
    w = sp.within_individual(hid, y, ids)
    assert w["n_ind"] == 4 and w["median"] > 0.9
