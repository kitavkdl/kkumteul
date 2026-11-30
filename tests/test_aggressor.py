"""개체마다 공격성 차이 진단(aggressor) 시험 — 칸 값 · r · 센 수 · 다시 칠 비의 창 끝 · 낱말은 합성 자료로,
끝에 작은 세계로 "받개를 달아도 되갚기 도구의 결과와 세계가 한 칸도 안 다르다"와 `--set` · `--who`를 본다.

    python3 -m pytest -q tests/test_aggressor.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import aggressor as ag  # noqa: E402
import retaliation as rt_  # noqa: E402

T0 = 1000


class _First:
    """대조 뽑기를 정해 둔다 — 늘 후보의 첫 개체."""

    def choice(self, pool, n):
        return np.repeat(np.asarray(pool)[:1], n)


def _drive(who, steps, alive, hits, on=lambda t: (), lead=0, touch=lambda t, ids: np.ones(len(ids), bool)):
    """alive(t) → 산 번호들 · hits(t) → [(친 번호, 뇌가 골랐나)] · on(t) → 공격 출력을 켠 번호들. lead = 세기 앞의 스텝 수."""
    for i in range(-lead, steps):
        t = T0 + i
        ids = np.array(sorted(alive(t)), dtype=np.int64)
        if i >= 0 and i % who.bin == 0:
            who.edge(t, ids)
        tc = touch(t, ids)
        who.acts(t, ids, np.isin(ids, list(on(t))), tc)
        hs = hits(t)
        if hs:
            at = {x: q for q, x in enumerate(ids.tolist())}
            brain = np.zeros(len(ids), bool)
            for x, b in hs:
                brain[at[x]] = b
            who.hits(t, ids, [(at[x], (at[x] + 1) % len(ids)) for x, _ in hs], brain, tc)
        who.close(t)
    who.edge(T0 + steps, np.array(sorted(alive(T0 + steps)), dtype=np.int64))
    return who


def test_stable_hitters_give_r_one_and_levels():
    who = _drive(ag.Who(bin_=10, seg=100, horizon=5), 200, lambda t: range(1, 21),
                 lambda t: [(1, False), (2, False), (3, True)], on=lambda t: (3, 4) if t % 2 else (3,))
    d = ag.summarize(who)
    assert d["n_seg"] == 2 and d["n_bins"] == 20 and d["hits_seen"] == 600 and d["t0"] == T0
    for lag in ("1", "4", "8"):
        assert d["summary"]["r"]["H"][lag]["r"]["mean"] == pytest.approx(1.0)
        assert d["summary"]["r"]["H"][lag]["rs"]["mean"] == pytest.approx(1.0)
        assert d["summary"]["r"]["Hi"][lag]["rc"]["mean"] == pytest.approx(1.0)
        assert d["summary"]["r"]["A"][lag]["r"]["mean"] == pytest.approx(1.0)       # 3은 열 스텝 · 4는 다섯 스텝 · 나머지 0
    lv = d["summary"]["level"]
    assert lv["H"]["mean"]["mean"] == pytest.approx(1.5) and lv["H"]["zero"]["mean"] == pytest.approx(17 / 20)
    assert lv["H"]["top10"]["mean"] == pytest.approx(18 / 27) and lv["Hi"]["mean"]["mean"] == pytest.approx(1.0)
    assert lv["A"]["mean"]["mean"] == pytest.approx(15 / 20)
    n = d["summary"]["n"]
    assert n["1"]["n"]["mean"] == 9 * 20 and n["4"]["n"]["mean"] == 6 * 20 and n["8"]["share"]["mean"] == 1.0
    assert d["words"]["main"] == ag.W_LAST and d["words"]["tags"] == [ag.TAG_PLACE, ag.TAG_TRAIT]
    json.dumps(d, default=float)
    ag.print_who(d, "시험", out=open("/dev/null", "w"))


def test_hitters_redrawn_each_bin_give_r_near_zero():
    rng = np.random.default_rng(3)
    picks = [set(rng.choice(np.arange(1, 41), 5, replace=False).tolist()) for _ in range(41)]
    who = _drive(ag.Who(bin_=10, seg=100, horizon=5), 400, lambda t: range(1, 41),
                 lambda t: [(x, False) for x in sorted(picks[(t - T0) // 10])])
    d = ag.summarize(who)
    for lag in ("1", "4"):
        assert abs(d["summary"]["r"]["H"][lag]["r"]["mean"]) < 0.15
    assert d["words"]["main"] == ag.W_NONE and d["words"]["main_t"] == ag.W_NONE and d["words"]["tags"] == []


def test_only_individuals_alive_through_both_bins_are_counted(tmp_path):
    def alive(t):                                         # 20은 셋째 칸 안에서 죽고 21이 그때 태어난다
        return list(range(1, 20)) + ([20] if t < T0 + 25 else [21])

    who = _drive(ag.Who(bin_=10, seg=100, horizon=5), 100, alive,
                 lambda t: [(1, False)] + ([(20, False)] if t < T0 + 25 else []))
    s = ag.seg_stats(who, 0)
    assert s["n"]["1"] == {"n": 178, "base": 179, "share": 178 / 179}
    assert s["n"]["2"]["n"] == 19 * 8 + 5 and s["n"]["8"]["n"] == 19 + 19     # 21은 넷째 칸부터 · 20은 첫 칸 짝에도 못 든다
    assert sum(who.bins[2]["H"].values()) == 10 + 5       # 죽기 앞의 다섯 스텝은 칸에 적히되
    who.dump(tmp_path / "w.npz")
    z = np.load(tmp_path / "w.npz")
    tab = z["table"]
    assert z["cols"].tolist() == ["bin", "id", "H", "Hi", "A"] and tab.shape == (19 * 10 + 2 + 7, 5)
    third = tab[tab[:, 0] == 2]
    assert 20 not in third[:, 1] and 21 not in third[:, 1] and third[third[:, 1] == 1, 2].tolist() == [10]   # 다 산 개체만 남는다


def test_rehit_window_edges_and_controls():
    # 충동 구간 5스텝: 1000 ~ 1004 · 1005 ~ 1009 …  x = 1 · y = 2 · z = 3 · 대조 = 5(세기 앞 990에 한 번 쳤다)
    plan = {990: [(5, False)], 1002: [(1, False), (2, False), (3, False)], 1003: [(1, False)], 1004: [(1, False)],
            1005: [(2, True)], 1010: [(5, False)], 1053: [(3, False)], 1490: [(1, False)]}
    who = ag.Who(bin_=250, seg=500, horizon=50, imp_len=5)
    who.rng = _First()
    _drive(who, 500, lambda t: (1, 2, 3, 5), lambda t: plan.get(t, []), lead=20)
    h, hi = who.re[0]["H"], who.re[0]["Hi"]
    # 1002의 x: 같은 구간(1003 · 1004)만 → 구간 뒤 0 · 1 ~ 50 꼴 1 / y: 1005 → 1 · 1 / z: 51스텝째(1053)는 안 센다 → 0 · 0
    # 1053의 z는 새 일화(0 · 0) · 1010의 5는 990에 쳤으니 새 일화가 아니다 · 1490의 x는 끝을 넘어 빠진다
    assert h["new"] == [4, 1, 2] and h["ctrl"] == [4, 3, 3] and h["ctrl_touch"] == [4, 3, 3]
    assert h["ctrl_quiet"] == [0, 0, 0]                   # 후보(5 · 1)가 앞 50스텝에 쳤다 → 조용하던 대조는 못 뽑는다
    assert hi["new"] == [4, 0, 1] and hi["ctrl"] == [4, 3, 3]            # y의 1005는 뇌가 고른 침 → 충동만의 값에는 없다
    assert who.re[0]["A"]["new"] == [0, 0, 0] and who.n_hit == 9 and len(who.pend) == 2      # 1490의 H · Hi 일화는 안 닫힌다
    st = ag.rehit_stats(h)
    assert st["n"] == 4 and st["after"]["ratio"] == pytest.approx(1 / 3) and st["all"]["ratio_touch"] == pytest.approx(2 / 3)
    # 닿는 이웃이 없으면 닿던 대조는 못 뽑는다(그 칸만 빈다)
    who = ag.Who(bin_=250, seg=500, horizon=50, imp_len=5)
    who.rng = _First()
    _drive(who, 500, lambda t: (1, 2, 3, 5), lambda t: plan.get(t, []), touch=lambda t, ids: np.zeros(len(ids), bool))
    assert who.re[0]["H"]["ctrl_touch"] == [0, 0, 0] and who.re[0]["H"]["ctrl"][0] == 5
    assert ag.rehit_stats(who.re[0]["H"])["after"]["ratio_touch"] is None
    # 세기 앞의 침이 없으면 1002의 세 일화는 조용하던 5를 대조로 얻는다(5는 1010에 친다) · 1010 · 1053의 후보 1은 1004에 쳤다
    assert who.re[0]["H"]["new"] == [5, 1, 2] and who.re[0]["H"]["ctrl_quiet"] == [3, 3, 3]
    st = ag.rehit_stats(who.re[0]["H"])
    assert st["n_quiet"] == 3 and st["after"]["ratio_quiet"] == pytest.approx(0.2) and st["all"]["quiet"] == 1.0
    # 공격 출력 쪽도 같은 창: 1은 1002 · 1007에 켠다(다음 구간) · 5는 안 켠다
    who = ag.Who(bin_=250, seg=500, horizon=50, imp_len=5)
    who.rng = _First()
    _drive(who, 500, lambda t: (1, 5), lambda t: [], on=lambda t: (1,) if t in (1002, 1007) else ())
    assert who.re[0]["A"]["new"] == [1, 1, 1] and who.re[0]["A"]["ctrl"] == [1, 0, 0] and who.re[0]["A"]["ctrl_quiet"] == [1, 0, 0]


def test_quiet_control_is_drawn_only_from_recently_quiet_individuals():
    who = ag.Who(bin_=250, seg=500, horizon=50, imp_len=5)
    last = {1: 960, 2: 949, 3: 950}                       # t = 1000: 950부터가 "앞 50스텝"
    assert {who._quiet(np.array([1, 2, 3, 4]), 1000, last) for _ in range(200)} == {2, 4}
    assert who._quiet(np.array([1, 3]), 1000, last) == -1 and who._quiet(np.array([], dtype=np.int64), 1000, last) == -1


def _v(mean, sd, n=12, pos=None):
    return rt_.with_t({"mean": mean, "sd": sd, "n": n, "split": abs(mean) > 2 * sd,
                       "pos": (n if mean > 0 else 0) if pos is None else pos})


def _sm(h1, h4, hi4=(0.0, 0.1), a4=(0.0, 0.1), hi1=(0.0, 0.1), **kw):
    z = _v(0.0, 0.1)
    return {"r": {"H": {"1": {"r": _v(*h1, **kw)}, "4": {"r": _v(*h4, **kw)}}, "Hi": {"1": {"r": _v(*hi1)}, "4": {"r": _v(*hi4)}},
                  "A": {"1": {"r": z}, "4": {"r": _v(*a4)}}}}


def test_words_and_tags():
    w = ag.words(_sm((0.5, 0.05), (0.3, 0.05)), 12)
    assert w["main"] == ag.W_LAST and w["main_t"] == ag.W_LAST and w["tags"] == []
    assert ag.words(_sm((0.4, 0.1), (0.1, 0.02)), 12)["main"] == ag.W_SHORT          # 가르지만 0.2 아래
    assert ag.words(_sm((0.4, 0.1), (0.3, 0.2)), 12)["main"] == ag.W_SHORT           # 0.2 위지만 못 가름
    assert ag.words(_sm((0.15, 0.01), (0.3, 0.2)), 12)["main"] == ag.W_NONE
    assert ag.words(_sm((0.2, 0.01), (0.2, 0.01)), 12)["main"] == ag.W_LAST          # 문턱은 "이상"
    assert ag.words(_sm((0.5, 0.05), (0.3, 0.05), n=11), 12)["main"] == ag.W_VOID
    w = ag.words(_sm((0.1, 0.1), (0.25, 0.12), pos=11), 12)                          # 지금 잣대로는 서고 고친 잣대(부호)로는 안 선다
    assert w["main"] == ag.W_LAST and w["main_t"] == ag.W_NONE
    assert ag.words(_sm((0.5, 0.05), (0.3, 0.05), hi4=(0.15, 0.1)), 12)["tags"] == [ag.TAG_PLACE]
    assert ag.words(_sm((0.5, 0.05), (0.3, 0.05), hi4=(0.14, 0.1)), 12)["tags"] == []
    w = ag.words(_sm((0.5, 0.05), (0.1, 0.05), hi4=(0.3, 0.1)), 12)                    # '짧다'면 r(1)에서 따진다
    assert w["main"] == ag.W_SHORT and w["tags"] == []
    assert ag.words(_sm((0.5, 0.05), (0.1, 0.05), hi1=(0.25, 0.1)), 12)["tags"] == [ag.TAG_PLACE]
    w = ag.words(_sm((0.1, 0.1), (0.05, 0.1), hi4=(0.04, 0.1), a4=(0.3, 0.05)), 12)   # '없다'에는 '자리 탓'을 안 단다
    assert w["main"] == ag.W_NONE and w["tags"] == [ag.TAG_TRAIT] and w["place_share"]["4"] == pytest.approx(0.8)
    assert w["place_share"]["1"] == 0.0
    assert ag.words(_sm((0.1, 0.1), (0.05, 0.1), a4=(0.3, 0.2)), 12)["tags"] == []


def test_both_worlds_next_step():
    none, short, last, void = ({"main": m} for m in (ag.W_NONE, ag.W_SHORT, ag.W_LAST, ag.W_VOID))
    b = ag.both(none, none)
    assert b["same"] and b["word"] == ag.W_NONE and b["next"].startswith("둘째 걸음을 안 돌린다")
    assert ag.both(none, short)["next"].startswith("둘째 걸음을 돌린다") and not ag.both(none, short)["same"]
    assert ag.both(last, last)["next"].startswith("둘째 걸음을 돌린다") and ag.both(short, short)["word"] == ag.W_SHORT
    assert ag.both(void, none)["next"].startswith("도구 확인부터")


def test_seg_must_be_a_multiple_of_bin():
    with pytest.raises(ValueError):
        ag.Who(bin_=30, seg=100)


def _world():
    from test_retaliation import _world as mk
    return mk()


def test_tap_leaves_the_retaliation_result_and_the_world_untouched(tmp_path):
    a, b = _world(), _world()
    who = ag.Who(bin_=10, seg=100, horizon=20, imp_len=5)
    kw = dict(burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    start = int(a.step_no)
    out = rt_.measure(a, tap=who, **kw)
    ref = rt_.measure(b, **kw)
    out.pop("t_total_s"), ref.pop("t_total_s")
    assert json.dumps(out, sort_keys=True, default=float) == json.dumps(ref, sort_keys=True, default=float)
    assert a.state_hash() == b.state_hash()
    assert who.t0 == start + 50 and len(who.bins) == 20 and len(who.edges) == 21
    assert who.n_hit == out["hits_found"] > 50
    h = sum(sum(c["H"].values()) for c in who.bins)
    hi = sum(sum(c["Hi"].values()) for c in who.bins)
    assert h == out["hits_found"] and 0 < hi < h           # 가해자마다 한 스텝에 한 짝 · 뇌가 고른 침과 충동이 섞인 세계
    assert sum(sum(c["A"].values()) for c in who.bins) > 0
    d = ag.summarize(who)
    assert d["n_seg"] == 2 and d["hits_seen"] == out["hits_found"]
    assert sum(sum(r_["H"][role][0] for role in ("new", "ctrl")) for r_ in who.re) > 5
    json.dumps(d, default=float)
    ag.print_who(d, "작은 세계", out=open("/dev/null", "w"))


def test_set_and_who_arguments_end_to_end(tmp_path, capsys):
    from kkumteul import checkpoint as ckpt
    from kkumteul import stages as st

    w = _world()
    assert rt_.apply_sets(w, []) == {} and w.cfg.norm_impulse == 0.2
    over = rt_.apply_sets(w, ["norm_impulse=0.003", "norm_impulse_len=3", "norm_measure=false"])
    assert over == {"norm_impulse": 0.003, "norm_impulse_len": 3, "norm_measure": False}
    assert w.cfg.norm_impulse == 0.003 and w.fs[st.F_NORM_IMPULSE] == 0.003 and w.isp[st.I_NORM_IMP_LEN] == 3
    for bad in ("no_such_key=1", "norm_impulse", "norm_measure=maybe"):
        with pytest.raises(ValueError):
            rt_.apply_sets(w, [bad])
    cp = ckpt.save(_world(), tmp_path / "c")
    args = [str(cp), "--burn", "250", "--seg", "250", "--segs", "2", "--json", str(tmp_path / "r.json")]
    assert rt_.main(args + ["--who", str(tmp_path / "who.json"), "--set", "norm_impulse=0.05"]) == 0
    r, d = json.loads((tmp_path / "r.json").read_text()), json.loads((tmp_path / "who.json").read_text())
    assert r["set"] == {"norm_impulse": 0.05} and d["set"] == r["set"] and d["hits_found"] == d["hits_seen"] == r["hits_found"] > 0
    assert d["n_seg"] == 2 and d["n_bins"] == 2 and d["imp_len"] == 5 and d["words"]["main"] in (ag.W_NONE, ag.W_VOID)
    assert np.load(tmp_path / "who.npz")["table"].shape[1] == 5
    assert rt_.main(args[:-1] + [str(tmp_path / "r0.json")]) == 0                     # 인자 둘이 없으면 옛 꼴 그대로
    r0 = json.loads((tmp_path / "r0.json").read_text())
    assert r0["set"] == {} and r0["hits_engine"] != r["hits_engine"]                 # 충동 0.2 대 0.05 — 설정이 세계에 닿았다
    capsys.readouterr()
    assert ag.main(["read", str(tmp_path / "who.json"), str(tmp_path / "who.json"), "--json", str(tmp_path / "v.json")]) == 0
    assert "두 세계: 같은 낱말" in capsys.readouterr().out and json.loads((tmp_path / "v.json").read_text())["both"]["same"]


def _counts(n_bins, ids, draw):
    """합성 표: 칸마다 draw(k)가 낸 H, H_충동 · A는 0."""
    zero = np.zeros(len(ids), dtype=np.int64)
    return np.concatenate([np.stack([np.full(len(ids), k), ids, draw(k), zero, zero], axis=1) for k in range(n_bins)])


def test_merged_windows_reproduce_r4_and_lift_the_floor_of_sparse_counts(tmp_path, capsys):
    # ㉠ 폭 1 · 사이 3은 summarize의 r(4)와 같은 셈이다(죽고 태어나는 개체가 섞여도)
    rng = np.random.default_rng(11)
    rate = rng.gamma(1.0, 0.03, 60)                       # 개체마다 고정된 성향(스텝당 칠 확률)

    def alive(t):                                         # 60번은 중간에 죽고 61번이 태어난다
        return list(range(1, 60)) + ([60] if t < T0 + 730 else [61])

    hits = {t: [(i, False) for i in alive(t) if i <= 60 and rng.random() < rate[i - 1]] for t in range(T0, T0 + 2000)}
    who = _drive(ag.Who(bin_=50, seg=1000, horizon=5), 2000, alive, lambda t: hits[t])
    d = ag.summarize(who)
    who.dump(tmp_path / "w.npz")
    with np.load(tmp_path / "w.npz") as z:
        tab, per = z["table"], int(z["seg"]) // int(z["bin"])
    m1 = ag.merged_r(tab, per, 1, 3)
    assert per == 20 and m1["n_seg"] == 2
    for sg in range(2):
        assert m1["segments"][sg]["r"]["H"] == pytest.approx(d["segments"][sg]["r"]["H"]["4"]["r"])
        assert m1["segments"][sg]["n"] == d["segments"][sg]["n"]["4"]["n"]
    # ㉡ 드문 횟수(칸당 평균 0.2 안팎): 성향이 고정돼 있어도 좁은 칸의 r은 낮고, 칸을 합치면 오른다
    ids = np.arange(1, 801)
    lam = np.random.default_rng(5).gamma(2.0, 0.1, len(ids))
    sparse = _counts(40, ids, lambda k: np.random.default_rng(100 + k).poisson(lam))
    n1, n2 = ag.merged_r(sparse, 20, 1, 3), ag.merged_r(sparse, 20, 2, 3)
    r1, r2 = n1["summary"]["H"]["r"]["mean"], n2["summary"]["H"]["r"]["mean"]
    assert 0.02 < r1 < 0.2 and r2 > 1.3 * r1
    assert n2["summary"]["H"]["level"]["mean"] == pytest.approx(2 * n1["summary"]["H"]["level"]["mean"], rel=0.05)
    assert n2["segments"][0]["n"] == 800 * 14 and n1["segments"][0]["n"] == 800 * 16     # 토막 스무 칸에 창 짝 열넷 · 열여섯
    assert n2["segments"][0]["r"]["Hi"] is None                                          # 값이 다 같으면 r이 없다
    # ㉢ 칸마다 새로 뽑으면 합쳐도 0 근처
    redraw = _counts(40, ids, lambda k: np.random.default_rng(200 + k).poisson(0.2, len(ids)))
    assert abs(ag.merged_r(redraw, 20, 2, 3)["summary"]["H"]["r"]["mean"]) < 0.05
    # ㉣ 명령 줄
    assert ag.main(["merged", str(tmp_path / "w.npz"), "--json", str(tmp_path / "m.json")]) == 0
    out = json.loads((tmp_path / "m.json").read_text())["w.npz"]
    assert set(out) == {"w1g3", "w2g3", "w2g2"} and "폭 2 · 사이 3칸" in capsys.readouterr().out


def test_edge_energy_and_parent_ride_along_in_the_dump(tmp_path):
    def alive(t):                                         # 20은 셋째 칸 안에서 죽고 21이 그때 태어난다
        return list(range(1, 20)) + ([20] if t < T0 + 25 else [21])

    who = ag.Who(bin_=10, seg=100, horizon=5)
    for i in range(0, 101, 10):                           # 번호를 거꾸로 줘도 번호 순으로 맞춰 적는다
        ids = np.array(sorted(alive(T0 + i), reverse=True), dtype=np.int64)
        who.edge(T0 + i, ids, energy=ids * 0.5 + i, parent=np.where(ids > 10, ids - 10, -1))
    who.dump(tmp_path / "w.npz")
    z = np.load(tmp_path / "w.npz")
    tab, ex, par = z["table"], z["extra"], z["parent"]
    assert z["extra_cols"].tolist() == ["e_start", "e_end"] and ex.shape == (len(tab), 2) and par.shape == (len(tab),)
    assert np.allclose(ex[:, 0], tab[:, 1] * 0.5 + tab[:, 0] * 10) and np.allclose(ex[:, 1], ex[:, 0] + 10)
    assert np.array_equal(par, np.where(tab[:, 1] > 10, tab[:, 1] - 10, -1))
    old = ag.Who(bin_=10, seg=100, horizon=5)             # 에너지를 안 주면 옛 꼴 그대로
    for i in range(0, 101, 10):
        old.edge(T0 + i, np.arange(1, 6))
    old.dump(tmp_path / "o.npz")
    assert "extra" not in np.load(tmp_path / "o.npz").files


def _table(n_bins, ids, cols):
    """합성 표: cols(k) → (H, Hi, A) 열 셋."""
    return np.concatenate([np.stack([np.full(len(ids), float(k)), ids.astype(float), *cols(k)], axis=1) for k in range(n_bins)])


def test_split_r_counts_choosers_and_splits_h_by_whether_attack_was_chosen():
    ids = np.arange(1, 201)
    hot = ids <= 10                                       # 열 개체만 공격을 고르고(A > 0) 그 침은 개체마다 고정이다

    def cols(k):
        rng = np.random.default_rng(50 + k)
        h = np.where(hot, 3.0 + ids % 3, rng.poisson(0.5, len(ids)))      # 나머지의 침은 칸마다 새로 뽑는다(충동)
        return h, np.where(hot, 0.0, h), np.where(hot, 5.0, 0.0)

    tab = _table(40, ids, cols)
    d = ag.split_r(tab, 20)
    assert d["n_seg"] == 2 and "e_r" not in d["summary"]
    for s in d["segments"]:
        assert s["n"] == 200 * 16 and s["ids"] == 200 and s["rows_both"] == 10 * 16 and s["ids_both"] == 10 and s["ids_any"] == 10
        assert s["h_zero"]["n"] == 190 * 16 and abs(s["h_zero"]["r"]) < 0.1 and s["h_any"]["r"] == pytest.approx(1.0)
    sm = d["summary"]
    assert sm["h_zero"]["near_zero"] and sm["ids_both"]["cv"] == 0.0
    m = ag.merged_r(tab.astype(np.int64), 20, 1, 3)       # 안 쪼갠 r은 합친 창 셈의 폭 1과 같다
    assert sm["raw"]["H"]["mean"] == pytest.approx(m["summary"]["H"]["r"]["mean"])
    hot_gone = _table(40, ids, lambda k: (cols(k)[0], cols(k)[1], np.where(hot & (k % 8 < 4), 5.0, 0.0)))
    g = ag.split_r(hot_gone, 20)["segments"][0]           # 한 칸에서만 켠 짝은 "두 칸 모두"에 안 들고 "한 칸이라도"에 든다
    assert g["rows_both"] == 0 and g["ids_both"] == 0 and g["ids_any"] == 10 and g["h_any"]["n"] == 10 * 16
    ag.print_split("시험", d, out=open("/dev/null", "w"))


def test_energy_partial_r_tells_carried_state_from_fixed_trait():
    ids, n_bins = np.arange(1, 601), 40
    rng = np.random.default_rng(8)
    base, trait = rng.normal(4.0, 1.0, len(ids)), rng.normal(3.0, 1.0, len(ids))
    e_state = [base + rng.normal(0.0, 0.3, len(ids)) for _ in range(n_bins + 1)]      # 에너지가 개체마다 이어진다
    e_free = [rng.normal(4.0, 1.0, len(ids)) for _ in range(n_bins + 1)]               # 에너지가 칸마다 새로 뽑힌다
    zero = np.zeros(len(ids))

    def ex(es):
        return np.concatenate([np.stack([es[k], es[k + 1]], axis=1) for k in range(n_bins)])

    # ㉠ 값이 그 칸 처음의 에너지에서만 온다 — 안 뺀 r은 높고 에너지를 빼면 사라진다
    st = ag.split_r(_table(n_bins, ids, lambda k: (2.0 * e_state[k] + rng.normal(0.0, 0.5, len(ids)), zero, zero)), 20, extra=ex(e_state))
    sm = st["summary"]
    assert sm["raw"]["H"]["mean"] > 0.6 and abs(sm["start"]["H"]["mean"]) < 0.05 and sm["fifths"]["H"]["mean"] < 0.5
    # (다섯 등분 꼴은 칸 안의 에너지 차이를 못 빼 덜 깎인다 — 곧은 줄이 아닐 때의 곁 값일 뿐이다)
    assert sm["keep"]["H"] < 0.1 < ag.KEEP_MIN and sm["e_r"]["mean"] > 0.8 and sm["x_e"]["H"]["mean"] > 0.8
    # ㉡ 값이 타고난 성향에서만 온다 — 에너지를 빼도 그대로다
    tr = ag.split_r(_table(n_bins, ids, lambda k: (trait + rng.normal(0.0, 0.5, len(ids)), zero, zero)), 20, extra=ex(e_free))
    sm = tr["summary"]
    assert sm["raw"]["H"]["mean"] > 0.6 and sm["keep"]["H"] == pytest.approx(1.0, abs=0.03) and abs(sm["e_r"]["mean"]) < 0.05
    assert sm["end"]["H"]["mean"] == pytest.approx(sm["raw"]["H"]["mean"], abs=0.03)
    ag.print_split("시험", tr, out=open("/dev/null", "w"))


def test_kin_compares_children_of_choosers_with_children_of_the_rest():
    # 번호 · 부모 · A(다 산 칸마다) · 첫 칸: 1 · 2는 부모(1만 고른다), 자식 11 · 12(부모 1) · 21 · 22(부모 2), 30의 부모는 표에 없다
    rows = [(0, 1, 4), (1, 1, 0), (0, 2, 0), (1, 2, 0), (0, 11, 0), (1, 11, 2), (1, 12, 1), (0, 21, 0), (1, 22, 3), (0, 30, 9),
            (2, 41, 0), (3, 42, 5)]                       # 둘째 토막: 41(부모 1) · 42(부모 2)
    parent = {1: -1, 2: -1, 11: 1, 12: 1, 21: 2, 22: 2, 30: 99, 41: 1, 42: 2}
    tab = np.array([(b, i, 0, 0, a) for b, i, a in rows], dtype=np.int64)
    d = ag.kin(tab, np.array([parent[i] for _, i, _ in rows], dtype=np.int64), 2)
    assert d["n_seg"] == 2 and d["ids"] == 9 and d["chose"] == 6
    s0, s1 = d["segments"]
    assert s0 == {"pairs": 4, "parent_chose": 2, "p_if_parent": 1.0, "p_if_not": 0.5, "ratio": 2.0, "r_mean": s0["r_mean"]}
    assert s1["pairs"] == 2 and s1["p_if_parent"] == 0.0 and s1["p_if_not"] == 1.0 and s1["ratio"] == 0.0
    assert d["summary"]["ratio"]["mean"] == pytest.approx(1.0) and d["summary"]["pairs"]["mean"] == 3.0
    ag.print_split("시험", ag.split_r(tab, 2, lag=1), d, out=open("/dev/null", "w"))


def test_tap_records_energy_and_parent_from_a_small_world_and_split_reads_them(tmp_path, capsys):
    w = _world()
    who = ag.Who(bin_=25, seg=250, horizon=20, imp_len=5)
    rt_.measure(w, tap=who, burn=50, seg=250, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    assert len(who.state) == len(who.edges) == 21 and all(s is not None for s in who.state)
    who.dump(tmp_path / "w.npz")
    z = np.load(tmp_path / "w.npz")
    assert z["extra"].shape == (len(z["table"]), 2) and np.isfinite(z["extra"]).all() and (z["extra"] >= 0).all()
    assert len(z["parent"]) == len(z["table"])
    assert ag.main(["split", str(tmp_path / "w.npz"), "--lag", "2", "--json", str(tmp_path / "s.json")]) == 0
    out = json.loads((tmp_path / "s.json").read_text())["w.npz"]
    assert out["split"]["n_seg"] == 2 and "e_r" in out["split"]["summary"] and out["kin"]["n_seg"] == 2
    assert "에너지" in capsys.readouterr().out
