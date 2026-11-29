"""출력 읽기 상한(readout_ceiling) 시험 — 합성 줄만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_readout_ceiling.py
"""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import readout_ceiling as rc  # noqa: E402


def _rows(n_ind=40, per=200, h=6, seed=0, planted=True, flip_every=40, one_sided=()):
    """개체 n_ind × per줄. 터줏대감 부호는 개체마다 flip_every줄마다 뒤집힌다(one_sided의 개체는 앞 절반 내내 양).
    planted면 은닉 2번 칸이 부호 × 0.3 + 잡음, 아니면 모두 잡음."""
    g = np.random.default_rng(seed)
    ids, t, hid, npos, tot, act = [], [], [], [], [], []
    for i in range(n_ind):
        sign = np.where(((np.arange(per) + g.integers(0, flip_every)) // flip_every) % 2 == 0, 1, -1)
        if i in one_sided:
            sign[: per // 2] = 1
        x = (0.5 * g.standard_normal((per, h))).astype(np.float32)
        if planted:
            x[:, 2] = 0.3 * sign + 0.02 * g.standard_normal(per)
        k = g.integers(1, 4, per)
        ids.append(np.full(per, 1000 + i)); t.append(np.arange(per)); hid.append(x)
        npos.append(np.where(sign > 0, k, 0)); tot.append(k); act.append(g.random(per) < 0.5)
    c = np.concatenate
    return c(ids), c(t), c(hid), c(npos), c(tot), c(act)


def test_m_counts_pairs_and_the_mirror_and_oracle_follow():
    pos = np.array([True, False, True])
    npos, tot = np.array([2, 1, 0]), np.array([3, 1, 2])
    assert rc.m_of(pos, npos, tot) == (2 + 0 + 0) / 6
    assert abs(rc.m_of(~pos, npos, tot) - (1 - rc.m_of(pos, npos, tot))) < 1e-12
    assert rc.m_oracle(npos, tot) == (2 + 1 + 2) / 6
    assert rc.m_of(pos[:0], npos[:0], tot[:0]) is None


def test_half_split_is_by_time_not_by_row_order():
    t = np.array([5, 1, 4, 2, 3, 0])
    tr, te = rc.half_split(t)
    assert sorted(t[tr].tolist()) == [0, 1, 2] and sorted(t[te].tolist()) == [3, 4, 5]


def test_individual_read_finds_a_planted_unit():
    ids, t, hid, npos, tot, act = _rows(planted=True)
    r = rc.read_individual(ids, t, hid, npos, tot, act)
    assert r["used_ind"] == 40 and r["long_ind"] == 40
    assert r["same_read"] / r["tot"] > 0.97
    assert abs(r["same_act"] / r["tot"] - 0.5) < 0.05          # 실제로 낸 부호는 동전


def test_individual_read_of_noise_is_chance():
    ids, t, hid, npos, tot, act = _rows(planted=False, seed=1)
    r = rc.read_individual(ids, t, hid, npos, tot, act)
    assert r["used_ind"] > 30
    assert abs(r["same_read"] / r["tot"] - 0.5) < 0.05


def test_individual_read_leaves_out_one_sided_and_short_individuals():
    ids, t, hid, npos, tot, act = _rows(n_ind=10, one_sided=(0, 1, 2))
    short = ids == 1009
    keep = ~short | (np.cumsum(short) <= 30)                    # 1009번은 30줄만 남긴다
    r = rc.read_individual(ids[keep], t[keep], hid[keep], npos[keep], tot[keep], act[keep])
    assert r["all_ind"] == 10 and r["long_ind"] == 9 and r["used_ind"] == 6
    assert r["all_rows"] == int(keep.sum()) and r["used_rows"] == 6 * 100       # 쓴 개체의 뒤 절반만 잰다


def test_individual_read_does_not_peek_at_the_second_half():
    """뒤 절반의 부호를 뒤집어도 앞 절반으로 맞춘 읽기는 그대로다 — 뒤 절반에서 M이 1 − M으로 바뀐다."""
    ids, t, hid, npos, tot, act = _rows(n_ind=12, seed=3)
    a = rc.read_individual(ids, t, hid, npos, tot, act)
    late = t >= 100
    b = rc.read_individual(ids, t, hid, np.where(late, tot - npos, npos), tot, act)
    assert a["tot"] == b["tot"] and b["same_read"] == b["tot"] - a["same_read"]


def test_pool_read_fits_on_some_individuals_and_scores_on_the_others():
    ids, t, hid, npos, tot, act = _rows(planted=True, seed=4)
    r = rc.read_pool(ids, hid, npos, tot, act, seed=0)
    assert 0 < r["test_ind"] < 40 and r["train_ind"] + r["test_ind"] == 40
    assert r["tot"] == int(tot[np.isin(ids, r["test_ids"])].sum())
    assert r["same_read"] / r["tot"] > 0.97
    n = rc.read_pool(*[x for i, x in enumerate(_rows(planted=False, seed=5)) if i != 1], seed=0)
    assert abs(n["same_read"] / n["tot"] - 0.5) < 0.05


def test_reread_uses_the_actual_output_row_and_bias():
    hid = np.array([[1.0, -1.0], [0.2, 0.1]])
    wout, bout = np.array([[0.5, 1.0], [1.0, 1.0]]), np.array([0.0, -0.5])
    assert rc.reread_pos(wout, bout, hid).tolist() == [False, False]
    assert rc.reread_pos(wout, np.array([1.0, 0.0]), hid).tolist() == [True, True]


def test_word_follows_the_written_thresholds():
    assert rc.word(0.80, 0.5).startswith("출력 행만 바꿔도 뚜렷이")
    assert rc.word(0.75, 0.5).startswith("출력 행만 바꿔도 뚜렷이")
    assert rc.word(0.60, 0.5).startswith("출력 행만으로 판정 하한")
    assert rc.word(0.549, 0.5).startswith("은닉에 들은 부호가")
    assert rc.word(0.90, 0.19) == "표본 모자람"
    assert rc.word(None, 0.5) == "표본 모자람"


def test_rep_row_puts_every_m_on_the_same_rows():
    ids, t, hid, npos, tot, act = _rows(n_ind=20, seed=6)
    heard = np.where(npos > 0, 0.4, -0.4)                        # 들은 부호 = 터줏대감 부호
    d = {"ids": ids, "t": t, "hid": hid, "npos": npos, "tot": tot, "pos": act, "heard": heard, "reread": act.copy()}
    r = rc.rep_row(d, seed=0)
    assert r["rows"] == len(ids) and r["M_echo"] == 1.0 and r["M_oracle"] == 1.0 and r["reread"] == 1.0
    assert abs(r["M_act"] + r["M_mirror"] - 1.0) < 1e-12
    assert r["read_ind"]["M"] > 0.97 and r["read_pool"]["M"] > 0.97
    assert r["read_ind"]["used_share"] == 1.0


def test_a_lopsided_first_half_does_not_push_a_noise_read_below_chance():
    """앞 절반이 대부분 양이고 뒤 절반이 모두 음이어도(지역이 막 뒤집힌 개체), 은닉이 잡음이면 읽기는 0.5 언저리다
    — 편향이 앞 절반의 다수 부호를 따라가면 뒤 절반에서 거의 다 틀린다."""
    g = np.random.default_rng(7)
    n_ind, per = 60, 200
    ids = np.repeat(np.arange(n_ind) + 500, per)
    t = np.tile(np.arange(per), n_ind)
    sign = np.where(np.tile(np.arange(per), n_ind) < 80, 1, -1)       # 앞 절반 100줄 가운데 80줄이 양, 뒤 절반은 모두 음
    hid = (0.5 * g.standard_normal((n_ind * per, 6))).astype(np.float32)
    tot = np.ones(n_ind * per, dtype=np.int64)
    npos = (sign > 0).astype(np.int64)
    r = rc.read_individual(ids, t, hid, npos, tot, g.random(n_ind * per) < 0.5)
    assert r["used_ind"] == n_ind
    assert abs(r["same_read"] / r["tot"] - 0.5) < 0.06
