"""신호 묶임 읽기(signal_bind) 시험 — 손으로 만든 뇌만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_signal_bind.py
"""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import signal_bind as sb  # noqa: E402
from kkumteul import knockout  # noqa: E402
from kkumteul.config import Config  # noqa: E402

CFG = SimpleNamespace(vision_sectors=1)
COLS = sb.hear2_cols(CFG)          # [16, 17]
N_IN, H, N_OUT = 24, 3, 10


def _brains(kinds):
    """kinds마다 뇌 하나: follow(들은 부호를 그대로) · anti(반대로) · pos · neg(편향만) · weak(듣지만 편향에 눌림)."""
    n = len(kinds)
    s = SimpleNamespace(Win=np.zeros((n, N_IN, H), dtype=np.float32), Wrec=np.zeros((n, H, H), dtype=np.float32),
                        bh=np.zeros((n, H)), Wout=np.zeros((n, N_OUT, H), dtype=np.float32), bout=np.zeros((n, N_OUT)),
                        n_hidden=np.full(n, H))
    for i, kind in enumerate(kinds):
        if kind in ("follow", "anti", "weak"):
            s.Win[i, COLS, 0] = 2.0
            s.Wout[i, sb.OUT, 0] = {"follow": 2.0, "anti": -2.0, "weak": 0.5}[kind]
        s.bout[i, sb.OUT] = {"pos": 1.5, "neg": -1.5, "weak": 1.5}.get(kind, 0.0)
    return s


def _obs(n, heard, seed=0):
    o = np.random.default_rng(seed).standard_normal((n, N_IN)) * 0.3
    o[:, COLS] = np.asarray(heard)[:, None]
    return o


def test_hear2_cols_match_the_knockout_table():
    cfg = Config()
    assert sb.hear2_cols(cfg) == knockout.columns(cfg, "hear")[2:]


def test_swap_changes_only_the_heard_columns_and_copies():
    o = _obs(4, [0.3, -0.2, 0.0, 0.5])
    f = sb.swap(o, COLS, "flip")
    assert np.array_equal(f[:, COLS], -o[:, COLS]) and o[0, COLS[0]] == 0.3
    v = sb.swap(o, COLS, -0.4)
    assert np.all(v[:, COLS] == -0.4)
    rest = [c for c in range(N_IN) if c not in COLS]
    assert np.array_equal(f[:, rest], o[:, rest]) and np.array_equal(v[:, rest], o[:, rest])
    assert sb.swap(o, COLS, "keep") is o


def test_hand_brains_read_as_follow_anti_and_fixed():
    kinds = ["follow", "anti", "pos", "neg", "weak"]
    s = _brains(kinds)
    rows = np.arange(len(kinds))
    seq = [_obs(len(kinds), [0.2] * len(kinds))]
    hid0 = np.zeros((len(kinds), H))
    brain = sb.Brain(s, rows, False)
    zp, _ = sb.replay(brain, seq, hid0, COLS, 0.4)
    zn, _ = sb.replay(brain, seq, hid0, COLS, -0.4)
    up, dn = zp > 0, zn > 0
    assert (up[0], dn[0]) == (True, False)             # 따름
    assert (up[1], dn[1]) == (False, True)             # 거꾸로
    assert (up[2], dn[2]) == (True, True) and (up[3], dn[3]) == (False, False)   # 굳음
    assert (up[4], dn[4]) == (True, True) and zp[4] > zn[4]                      # 듣지만 편향에 눌림: 기울기는 양, 부호는 그대로
    c = sb.bind_counts(zp, zn)
    assert c == {"n": 5, "follow": 1, "anti": 1, "fixed_pos": 2, "fixed_neg": 1}


def test_replay_without_swap_equals_the_plain_forward_and_holds_k_steps():
    s = _brains(["follow", "pos"])
    s.Wrec[0, 0, 0] = 1.5                               # 속이 한 스텝 남는 뇌
    rows = np.arange(2)
    seq = [_obs(2, [0.5, 0.5], seed=1), _obs(2, [0.0, 0.0], seed=2)]   # 한 스텝 전에 양을 들었고 지금은 조용하다
    hid0 = np.zeros((2, H))
    brain = sb.Brain(s, rows, False)
    z_keep, o_keep = sb.replay(brain, seq, hid0, COLS, "keep")
    h1, _ = sb.pt.forward(s, rows, seq[0], hid0, False)
    _, full = sb.pt.forward(s, rows, seq[1], h1, False)
    assert np.allclose(o_keep, full[:, sb.OUT])         # 엔진 식을 옮긴 policy_trace.forward와 같다
    assert z_keep[0] > 0                                # 남은 속이 양을 붙든다
    z_flip, _ = sb.replay(brain, seq, hid0, COLS, "flip")
    assert z_flip[0] < 0                                # 두 스텝 내내 뒤집으면 따라 뒤집힌다
    z_last, _ = sb.replay(brain, seq[-1:], h1, COLS, "flip")
    assert z_last[0] > 0                                # 지금 한 스텝만 뒤집으면(0이라 그대로) 안 뒤집힌다


def test_brain_with_learned_weights_equals_the_plain_forward():
    s = _brains(["follow", "weak", "pos"])
    rng = np.random.default_rng(5)
    s.Wrec[:] = rng.standard_normal(s.Wrec.shape) * 0.5
    s.alpha = rng.random((3, H)).astype(np.float32)
    s.Hin = rng.standard_normal(s.Win.shape).astype(np.float32) * 0.3
    s.Hrec = rng.standard_normal(s.Wrec.shape).astype(np.float32) * 0.3
    s.n_hidden = np.array([3, 2, 1])
    rows = np.array([2, 0])
    obs, hid0 = _obs(2, [0.3, -0.6], seed=7), rng.standard_normal((2, H))
    _, full = sb.pt.forward(s, rows, obs, hid0, True)
    _, o = sb.replay(sb.Brain(s, rows, True), [obs], hid0, COLS, "keep")
    assert np.allclose(o, full[:, sb.OUT])
    hin2 = s.Hin * 0.0
    _, full2 = sb.pt.forward(s, rows, obs, hid0, True, hin2, s.Hrec)
    _, o2 = sb.replay(sb.Brain(s, rows, True, hin2, s.Hrec), [obs], hid0, COLS, "keep")
    assert np.allclose(o2, full2[:, sb.OUT]) and not np.allclose(o, o2)


def test_arm_row_shares_and_per_individual_slopes():
    arm = sb.Arm()
    # 개체 1: 늘 따름(기울기 +1) · 개체 2: 늘 굳음(기울기 +0.1) · 개체 3: 거꾸로(기울기 −1)
    zp = np.array([1.0, 1.0, 2.1, 2.1, -1.0])
    zn = np.array([-1.0, -1.0, 1.9, 1.9, 1.0])
    arm.add(zp, zn, np.array([1, 1, 2, 2, 3]))
    r = arm.row()
    assert r["n"] == 5 and r["n_ind"] == 3
    assert abs(r["follow"] - 0.4) < 1e-12 and abs(r["anti"] - 0.2) < 1e-12 and abs(r["net"] - 0.2) < 1e-12
    assert abs(r["fixed"] - 0.4) < 1e-12 and abs(r["fixed_pos"] - 0.4) < 1e-12
    assert abs(r["swing_mean"] - 0.64) < 1e-9 and abs(r["ind_q50"] - 0.1) < 1e-9 and abs(r["ind_pos"] - 2 / 3) < 1e-12
    assert sb.Arm().row() == {"n": 0}


def test_weight_ratio_reads_only_active_hidden():
    s = _brains(["follow", "pos"])
    s.n_hidden = np.array([1, 3])
    w = sb.weight_ratio(s, np.arange(2), COLS)
    # 쓰는 은닉 4칸(1 + 3) 가운데 듣기 2번 가중치 2.0이 한 칸(개체 0의 은닉 0)
    assert abs(w["w_hear2"] - 2.0 * 2 / (4 * 2)) < 1e-9 and w["w_other"] == 0.0
