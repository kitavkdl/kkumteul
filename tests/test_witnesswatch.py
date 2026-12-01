"""witnesswatch(남이 친 것을 본 제3자가 그 개체를 달리 대하는가) 시험: 세계를 안 바꿈 · 구경꾼 · 대조 고르기 · 앞 · 뒤 창 경계 · 죽으면 노출이 끊김 ·
깨끗한 사건 규칙 · 창이 모자란 사건 제외 · 가짜 자료의 이중 비 — 손으로 만든 스텝 열로.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_witnesswatch.py
"""
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK  # noqa: E402
from kkumteul.world import World  # noqa: E402
from test_stages import small  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("witnesswatch", ROOT / "scripts" / "witnesswatch.py")
ww = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ww)
QI = ww.QI


def feed(tr, t, alive, asleep=(), view=(), touch=(), tgt=(), cmd=(), hits=(), fear=None):
    """스텝 t 하나를 넣는다. alive: 산 id · asleep: 자는 id · view: (i, j, d²) 무방향 · touch: 닿은 줄 (C, X) 방향 있음 ·
    tgt: 그 줄 가운데 닿는 대상이 X인 (C, X) · cmd: 그 가운데 치기 명령 (C, X) · hits: (친 id, 맞은 id, 충동인가)."""
    alive = list(alive)
    awake = [i not in asleep for i in alive]
    vi, vj, vd = ([v[k_] for v in view] for k_ in range(3)) if view else ([], [], [])
    ti = [c for c, _ in touch]
    tj = [x for _, x in touch]
    n = len(touch)
    line_i, line_j = [True] * n, [False] * n
    tl_i = [(c, x) in set(tgt) for c, x in touch]
    cm_i = [(c, x) in set(cmd) for c, x in touch]
    tr.update(t, alive, awake, vi, vj, vd, ti, tj, line_i, line_j, tl_i, [False] * n, cm_i, [False] * n,
              [h[0] for h in hits], [h[1] for h in hits], [h[2] for h in hits], fear=fear)


# ---------------------------------------------------------------- ① 구경꾼 판정 · 대조 고르기
def test_witness_needs_both_in_view_awake_and_control_excludes_attackers_and_caps():
    tr = ww.WitnessTracker(window=3, max_ctrl=2, t_first=0)
    alive = range(1, 10)
    for t in range(3):
        feed(tr, t, alive, hits=[(7, 8, True)] if t == 2 else [])        # 7은 스텝 2에 충동으로 침(충동 침은 사건이 아니지만 '친 이력'이다)
    view = [(3, 1, 1.0), (3, 2, 1.0),                                    # 3: 둘 다 봄 → 구경꾼
            (4, 1, 1.0),                                                 # 4: A만 봄 → 아님
            (5, 1, 1.0), (5, 2, 1.0),                                    # 5: 둘 다 보지만 잠 → 아님
            (6, 1, 1.0), (6, 2, 1.0), (6, 4, 1.0),                       # 6: 구경꾼, 대조 후보는 4뿐(A · B 빼고)
            (3, 4, 1.0), (3, 7, 4.0), (3, 8, 9.0), (3, 9, 16.0)]         # 3의 대조 후보: 4 · 7(침 이력) · 8 · 9 — 가까운 둘 = 4, 8
    feed(tr, 3, alive, asleep=[5], view=view, hits=[(1, 2, False)])
    assert tr.cnt["hits_sp"] == 1 and tr.cnt["hits_imp"] == 1 and tr.cnt["skip_front"] == 0
    (it,) = list(tr.pending)
    assert it["due"] == 6 and it["t"] == 3
    rows = sorted(zip(it["c"].tolist(), it["x"].tolist(), it["r"].tolist(), it["w"].tolist()))
    assert rows == [(3, 1, 0, 1.0), (3, 2, 1, 1.0), (3, 4, 2, 0.5), (3, 8, 2, 0.5), (6, 1, 0, 1.0), (6, 2, 1, 1.0), (6, 4, 2, 1.0)]
    assert tr.cnt["events_kept"] == 1 and tr.cnt["pairs_A_kept"] == 2


# ---------------------------------------------------------------- ② 앞 · 뒤 창 경계 · 죽으면 노출이 끊김 · t 자신은 안 센다
def test_window_edges_exact_and_death_ends_exposure():
    W = 3
    tr = ww.WitnessTracker(window=W, max_ctrl=4, t_first=0, keep_rows=True)
    touch_a = {0, 3, 6}                                   # 0 = t − W(앞 창 첫 스텝) · 3 = t(어느 창에도 안 듦) · 6 = t + W(뒤 창 끝)
    touch_d = {1, 2, 4}
    for t in range(2 * W + 1):
        alive = [1, 2, 3] + ([4] if t <= 4 else [])       # D(4)는 스텝 5부터 죽어 있다
        view = [(3, 1, 1.0), (3, 2, 1.0)] + ([(3, 4, 1.0)] if 4 in alive else [])
        touch = ([(3, 1)] if t in touch_a else []) + ([(3, 4)] if t in touch_d else [])
        feed(tr, t, alive, view=view, touch=touch, tgt=[(3, 4)] if t in (1, 4) else [], cmd=[(3, 4)] if t == 1 else [],
             hits=[(1, 2, False)] if t == W else [])
    tr.finish()
    assert tr.cnt["events_eval"] == 1 and tr.cnt["pairs_A"] == 1 and tr.cnt["pairs_D"] == 1 and tr.cnt["skip_back"] == 0
    (c, x, r, w, Z), = tr.row_log
    z = {int(rr): Z[k_] for k_, rr in enumerate(r.tolist())}
    for role, pre, post in ((0, dict(expo=3, touch=1, view=3), dict(expo=3, touch=1, view=3)),
                            (2, dict(expo=3, touch=2, view=3, tgt=1, cmd=1), dict(expo=1, touch=1, view=1, tgt=1, cmd=0))):
        for win, want in ((0, pre), (1, post)):
            for q, v in want.items():
                assert z[role][win][QI[q]] == v, (role, win, q)
    assert z[0][0][QI["touch"]] + z[0][1][QI["touch"]] == 2          # 스텝 3(= t)의 닿음은 어느 창에도 안 들었다
    assert 3 in tr.units and tr.units[3].shape == (3, 2, len(ww.QN))


# ---------------------------------------------------------------- ③ 깨끗한 사건 규칙
def test_clean_event_rule_skips_pair_inside_gap():
    view = [(3, 1, 1.0), (3, 2, 1.0), (3, 4, 1.0)]

    def run(hit_steps, n, **kw):
        tr = ww.WitnessTracker(window=3, max_ctrl=4, t_first=0, **kw)
        for t in range(n):
            feed(tr, t, [1, 2, 3, 4], view=view, hits=[(1, 2, False)] if t in hit_steps else [])
        tr.finish()
        return tr.cnt
    c = run((3, 4, 9, 10), 14)                                        # clean_gap = 2W = 6
    assert c["hits_sp"] == 4 and c["events_kept"] == 2 and c["skip_clean"] == 2        # 3(잡힘) · 4(1 안) · 9(6 안) · 10(7 > 6 → 잡힘)
    assert c["skip_back"] == 0 and c["events_eval"] == 2
    c = run((3, 4, 8), 12)
    assert c["events_kept"] == 1 and c["skip_clean"] == 2                              # 8도 5 ≤ 6이라 건너뜀
    c = run((3, 4, 8), 12, clean_gap=3)                                                # --clean-gap W로 낮추면 W 안의 두 번째만 건너뜀
    assert c["events_kept"] == 2 and c["skip_clean"] == 1


def test_control_clean_rule_picks_other_control_for_second_event():
    tr = ww.WitnessTracker(window=3, max_ctrl=4, t_first=0, keep_rows=True)
    view = [(3, 1, 1.0), (3, 2, 1.0), (3, 4, 1.0), (3, 5, 1.0)]
    for t in range(12):
        feed(tr, t, [1, 2, 3, 4, 5], view=view, hits=[(1, 2, False)] if t == 3 else ([(5, 2, False)] if t == 8 else []))
    tr.finish()
    xs = [sorted(zip(c.tolist(), x.tolist(), r.tolist())) for c, x, r, _, _ in tr.row_log]
    assert xs[0] == [(3, 1, 0), (3, 2, 1), (3, 4, 2), (3, 5, 2)]          # 첫 사건: A = 1, 대조 4 · 5
    assert xs[1] == [(3, 2, 1), (3, 4, 2), (3, 5, 0)]                      # 둘째 사건(A = 5): 앞 사건의 A 쪽이던 1은 대조로 안 씀
    assert tr.cnt["skip_ctrl_clean"] == 1 and tr.cnt["events_kept"] == 2


# ---------------------------------------------------------------- ④ 창이 모자란 사건 제외
def test_events_without_full_windows_are_excluded_and_counted():
    tr = ww.WitnessTracker(window=3, max_ctrl=4, t_first=10)
    view = [(3, 1, 1.0), (3, 2, 1.0), (3, 4, 1.0)]
    for t in range(10, 16):
        feed(tr, t, [1, 2, 3, 4], view=view, hits=[(1, 2, False)] if t in (12, 13) else [])      # 12: 앞 창 모자람(12 − 3 < 10) · 13: 뒤 창 모자람(끝 15 < 16)
    tr.finish()
    assert tr.cnt["skip_front"] == 1 and tr.cnt["skip_back"] == 1 and tr.cnt["events_eval"] == 0 and not tr.units
    assert "metrics" not in tr.result()
    with pytest.raises(ValueError):                                         # 스텝은 이어져야 한다
        feed(tr, 20, [1, 2, 3, 4])


# ---------------------------------------------------------------- ⑤ 가짜 자료의 이중 비
def _fake(post_a, n_trio=200, W=30, seed=1):
    rng = np.random.default_rng(seed)
    tr = ww.WitnessTracker(window=W, max_ctrl=4, t_first=0)
    ids = np.arange(1, 4 * n_trio + 1)
    A, B, C, D = ids[0::4], ids[1::4], ids[2::4], ids[3::4]
    vi = np.concatenate([C, C, C])
    vj = np.concatenate([A, B, D])
    vd = np.ones(len(vi))
    for t in range(2 * W + 1):
        p_a = 0.6 if t < W else post_a
        ta = rng.random(n_trio) < (p_a if t != W else 0.0)
        td = rng.random(n_trio) < (0.6 if t != W else 0.0)
        ti = np.concatenate([C[ta], C[td]])
        tj = np.concatenate([A[ta], D[td]])
        n = len(ti)
        tr.update(t, ids, np.ones(len(ids), dtype=bool), vi, vj, vd, ti, tj, np.ones(n, dtype=bool), np.zeros(n, dtype=bool),
                  np.zeros(n, dtype=bool), np.zeros(n, dtype=bool), np.zeros(n, dtype=bool), np.zeros(n, dtype=bool),
                  A if t == W else [], B if t == W else [], np.zeros(n_trio if t == W else 0, dtype=bool))
    tr.finish()
    return tr.result(boot=200, seed=0)


def test_fake_double_ratio_half_when_c_avoids_a_and_one_when_no_difference():
    res = _fake(post_a=0.3)
    m = res["metrics"]["touch"]
    assert res["counts"]["pairs_A"] == 200 and res["counts"]["pairs_D"] == 200
    assert m["double"] == pytest.approx(0.5, abs=0.05)
    assert m["D"]["post_over_pre"] == pytest.approx(1.0, abs=0.06) and m["A"]["post_over_pre"] == pytest.approx(0.5, abs=0.05)
    lo, hi = m["double_ci"]
    assert lo < m["double"] < hi and hi - lo < 0.2
    assert res["metrics"]["view"]["double"] == pytest.approx(1.0, abs=1e-9)             # 시야 줄은 늘 있다
    assert res["metrics"]["fear"]["double"] is None and not res["fear_available"]       # 두려움 자료가 없으면 비어 있다
    same = _fake(post_a=0.6, seed=2)["metrics"]["touch"]
    assert same["double"] == pytest.approx(1.0, abs=0.07)


def test_fear_mean_over_view_lines_only_when_given():
    tr = ww.WitnessTracker(window=2, max_ctrl=4, t_first=0, keep_rows=True)
    view = [(3, 1, 1.0), (3, 2, 1.0), (3, 4, 1.0)]
    for t in range(5):
        fe = np.array([0.0, 0.0, 0.5 if t < 2 else 0.25, 0.0])        # id 1 · 2 · 3 · 4 순(C = 3의 두려움)
        feed(tr, t, [1, 2, 3, 4], view=view, hits=[(1, 2, False)] if t == 2 else [], fear=fe if t != 3 else None)
    tr.finish()
    (c, x, r, w, Z), = tr.row_log
    a = Z[list(r).index(0)]
    assert a[0][QI["fear_sum"]] == pytest.approx(1.0) and a[0][QI["fear_n"]] == 2        # 앞 창: 0.5 × 2스텝
    assert a[1][QI["fear_sum"]] == pytest.approx(0.25) and a[1][QI["fear_n"]] == 1       # 뒤 창: 스텝 3은 두려움 값이 없다 → 스텝 4만
    assert a[1][QI["view"]] == 2                                                         # 시야 줄 수는 두려움 값과 무관


# ---------------------------------------------------------------- ⑥ 닿음 덩어리(물러남)
def test_clumps_withdraw_and_censoring():
    T = np.zeros((80, 3), dtype=bool)
    H = np.zeros((80, 3), dtype=bool)
    T[10:12, 0] = True                                  # 짝 0: 시작 10, 끝 11 → 물러남(길이 2 < 5)
    T[40:50, 0] = True                                  # 짝 0: 길이 10 → 안 물러남(끊김 28 > 20이라 다른 덩어리)
    T[0:3, 1] = True                                    # 짝 1: 첫 스텝에서 시작 → 왼쪽 끊김(분모 제외)
    T[40:42, 1] = True
    H[41, 1] = True                                     # 짝 1: 이 덩어리에 침 → 짧아도 물러남 아님
    T[5, 2] = True
    T[15, 2] = True                                     # 짝 2: 5와 15는 끊김 9 ≤ 20 → 한 덩어리(길이 11)
    T[78:80, 2] = True                                  # 짝 2: 창 끝(더 이어질 수 있음) → 분모 제외
    wn, wd, cn, cl = ww._clumps(T, H, gap=20, retreat=5)
    assert wn.tolist() == [1.0, 0.0, 0.0] and wd.tolist() == [2.0, 1.0, 1.0] and cn.tolist() == wd.tolist()
    assert cl.tolist() == [12.0, 2.0, 11.0]
    assert [v.tolist() for v in ww._clumps(np.zeros((5, 2), dtype=bool), np.zeros((5, 2), dtype=bool), 20, 5)] == [[0.0, 0.0]] * 4


# ---------------------------------------------------------------- ⑦ 시야 짝 · 두려움 칸
def test_view_pairs_match_brute_force_with_wrap():
    rng = np.random.default_rng(3)
    for W, H, n, vr in ((60.0, 60.0, 200, 16.0), (20.0, 18.0, 60, 16.0)):
        x = rng.uniform(-3.0, W + 3.0, n).astype(np.float32)
        y = rng.uniform(-3.0, H + 3.0, n).astype(np.float32)
        ok = rng.random(n) < 0.9
        i, j, d2 = ww.view_pairs(x, y, ok, W, H, vr)
        got = {(int(a), int(b)) for a, b in zip(i, j)}
        want = set()
        for p in np.flatnonzero(ok):
            for q in np.flatnonzero(ok):
                if p < q:
                    dx, dy = ww.hw.wdiff(x[q] - x[p], W), ww.hw.wdiff(y[q] - y[p], H)
                    if dx * dx + dy * dy <= vr * vr:
                        want.add((int(p), int(q)))
        assert got == want and len(got) == len(i) and (len(want) > 0)
        assert np.allclose(d2, [ww.hw.wdiff(x[b] - x[a], W) ** 2 + ww.hw.wdiff(y[b] - y[a], H) ** 2 for a, b in zip(i, j)], rtol=1e-4)


def test_fear_col_returns_none_without_brain2_and_copies_column_with_it():
    assert ww.sw._fear_col(SimpleNamespace()) is None                       # 옛 코드: b2_l도 b2도 없다
    from kkumteul import brain2 as b2m
    L = np.zeros(b2m.N_L, dtype=np.int64)
    b = np.arange(15, dtype=np.float32).reshape(5, 3)
    L[b2m.K_PERSIST] = 1
    s = SimpleNamespace(b2=b, b2_l=L)
    f = ww.sw._fear_col(s)
    assert f.tolist() == b[:, 2].tolist() and f is not b                    # K_PERSIST 시작 1 + PS_FEAR 1
    f2 = ww.sw._fear_col(SimpleNamespace(b2=np.zeros((5, 1), dtype=np.float32), b2_l=np.zeros(b2m.N_L, dtype=np.int64)))
    assert f2 is None                                                       # 뇌 2.0이 꺼진 판(열이 하나)


# ---------------------------------------------------------------- ⑧ 실제 세계 읽기: 세계를 안 바꿈 · 어긋난 스텝 0
def test_watch_leaves_world_unchanged_and_replay_matches():
    def mk():
        cfg = small("stage4", "conflict", world_w=96.0, world_h=96.0, max_agents=300, init_agents=150, seed=4)
        w = World(cfg)
        w.s.bout[:, ACT_ATTACK] = 1.0
        return w
    a, b = mk(), mk()
    a.run(150)
    res = ww.watch(b, 150, window=20, max_ctrl=3, seed=0, boot=50)
    assert b.state_hash() == a.state_hash()                          # 재는 것이 세계를 바꾸지 않는다
    assert hasattr(st.attack, "py_func")                             # 감싼 공격 단계를 되돌려 놓았다
    assert res["replay"]["bad_steps"] == 0 and res["counts"]["hits_sp"] > 100
    assert res["counts"]["hit_not_in_touch"] == 0
    assert res["fear_steps"] in (0, 150)
    assert res["view"]["lines_per_step"] > 0
    tx = ww.table(res)
    assert "[검증]" in tx and "[건너뜀]" in tx and len(tx.splitlines()) <= 45
    assert json.loads(json.dumps(res, ensure_ascii=False))["steps"] == 150
    assert "metrics" in res and res["counts"]["pairs_A"] > 0 and res["counts"]["pairs_D"] > 0
    assert res["caveats"] and any("시야각" in c for c in res["caveats"])


# ---------------------------------------------------------------- ⑨ --zero-gene: 유전자 칸 번호
def test_gene_cols_maps_block_and_index_and_rejects_unknown():
    from kkumteul import brain2 as b2m
    cfg = small("stage4", "conflict")
    tab = b2m.block_table(cfg, genes=True)
    assert ww.gene_cols(cfg, []) == []
    name = next(iter(tab))
    start, n = tab[name]
    assert ww.gene_cols(cfg, [name]) == [start] and ww.gene_cols(cfg, [f"{name}:{n - 1}"]) == [start + n - 1]
    with pytest.raises(ValueError):
        ww.gene_cols(cfg, ["no_such_block:0"])
    with pytest.raises(ValueError):
        ww.gene_cols(cfg, [f"{name}:{n}"])
