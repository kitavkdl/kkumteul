"""맞섬 · 떠남 · 참음 세기(respond) 시험 — 반응 여섯의 차례 · 낱말은 합성 줄로, 받개는 손으로 만든 해 줄로,
끝에 작은 세계로 "받개를 달아도 되갚기 도구의 결과와 세계가 한 칸도 안 다르다 · 일화 수가 되갚기 도구와 같다"를 본다.

    python3 -m pytest -q tests/test_respond.py
"""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import respond as rp  # noqa: E402
import retaliation as rt_  # noqa: E402

C = rp.C
T0 = 1000


def _row(**kw):
    d = {n: 0.0 for n in rp.COLS}
    d.update(dead_v=-1, dead_o=-1, ret_b=-1, d_end=1.0, mv_v=0.0, mv_o=0.0)
    d.update(kw)
    return [d[n] for n in rp.COLS]


LEAVE_V = dict(d_end=30.0, mv_v=20.0, mv_o=5.0)


def test_six_responses_follow_the_written_order():
    tab = np.array([
        _row(ret_b=3, dead_v=50, dead_o=60, **LEAVE_V),       # 맞섰다 — 뒤에 죽어도 맞섬
        _row(dead_v=0, dead_o=10),                            # 둘 다 죽음 → v 죽음
        _row(dead_o=99, d_end=float("nan")),                  # o만 죽음
        _row(**LEAVE_V),                                      # 멀어졌고 v가 더 옮김
        _row(d_end=30.0, mv_v=5.0, mv_o=20.0),                # 멀어졌고 o가 더 옮김
        _row(d_end=16.0, mv_v=40.0, mv_o=40.0),               # 곁(≤ 16)
        _row(ret_i=2, d_end=3.0),                             # 충동만의 되침은 맞섬이 아니다
    ])
    assert rp.classify(tab).tolist() == [rp.R_FIGHT, rp.R_DEAD_V, rp.R_DEAD_O, rp.R_LEAVE_V, rp.R_LEAVE_O, rp.R_STAY, rp.R_STAY]


def _table(n_ep, leave_high, n_seg=6, ekind=rp.K_IMP):
    rows = []
    for b in range(n_seg):
        half = n_ep // 2
        for kind in (ekind, rp.K_CTRL):
            for i in range(n_ep):
                high = i >= half
                go = kind != rp.K_CTRL and high and (i - half) < leave_high + b
                rows.append(_row(blk=b, kind=kind, ekind=ekind, f16=2.0 if high else 0.0, **(LEAVE_V if go else {})))
    return np.array(rows)


def test_words_from_synthetic_rows():
    tab = _table(700, 140)
    resp = rp.classify(tab)
    s = rp.sel_stats(tab, resp, 6, (rp.K_IMP,), 0.2)
    assert s["n_ep"]["mean"] == 700 and s["f"]["16"]["thr"] == 1.0 and s["f"]["16"]["n_high"]["mean"] == 350
    d = s["delta"]["v 떠남"]
    assert abs(d["mean"] - 142.5 / 700) < 1e-9 and d["split"] and d["pos"] == 6 and s["delta"]["맞섬"]["mean"] == 0.0
    assert abs(s["f"]["16"]["g_leave"]["mean"] - 142.5 / 350) < 1e-9 and s["f"]["16"]["g_fight"]["mean"] == 0.0
    for stands in (rp._stands, rp._stands_t):
        w = rp.words(s, 6, stands)
        assert w["resp"] == rp.W_LEAVE and w["split"] == rp.G_LEAVE and w["notes"] == []
    flat = rp.sel_stats(_table(700, -10), rp.classify(_table(700, -10)), 6, (rp.K_IMP,), 0.2)
    assert rp.words(flat, 6) == {"resp": rp.W_STAY, "split": rp.G_FLAT, "notes": []}
    few = _table(100, 20)
    assert rp.words(rp.sel_stats(few, rp.classify(few), 6, (rp.K_IMP,), 0.2), 6)["resp"] == rp.W_FEW
    mid = _table(700, 140)
    mid[:, C["f16"]] = np.where(np.arange(len(mid)) % 700 >= 600, 2.0, 0.0)      # 높음 칸이 토막당 100 — 갈림만 "셈 모자람"
    w = rp.words(rp.sel_stats(mid, rp.classify(mid), 6, (rp.K_IMP,), 0.2), 6)
    assert w["split"] == rp.W_FEW and w["resp"] != rp.W_FEW
    brain = rp.sel_stats(tab, resp, 6, (rp.K_BRAIN,), 0.2)                       # 그 친 꼴의 일화가 없으면 빈 셈
    assert brain["n_ep"]["mean"] == 0 and rp.words(brain, 6)["resp"] == rp.W_FEW


def test_side_values_matched_delta_and_distance_moved():
    tab = _table(700, 140)
    ep = tab[:, C["kind"]] != rp.K_CTRL
    assert rp.sel_stats(tab, rp.classify(tab), 6, (rp.K_IMP,), 0.2)["delta_c"]["v 떠남"] == {"n": 0}   # 대조가 붙은 일화가 없다
    tab[ep & (tab[:, C["f16"]] > 0), C["has_c"]] = 1                              # 높음 칸의 일화에만 대조가 붙었다
    s = rp.sel_stats(tab, rp.classify(tab), 6, (rp.K_IMP,), 0.2)
    assert abs(s["delta_c"]["v 떠남"]["mean"] - 142.5 / 350) < 1e-9 and abs(s["delta"]["v 떠남"]["mean"] - 142.5 / 700) < 1e-9
    mv = s["move"]                                                                # 떠난 줄만 v 20 · o 5를 옮겼다
    assert abs(mv["mv_v"]["ep"] - 20 * 142.5 / 700) < 1e-9 and abs(mv["mv_o"]["ep"] - 5 * 142.5 / 700) < 1e-9
    assert mv["mv_v"]["ct"] == 0.0 and abs(mv["mv_v"]["d"]["mean"] - 20 * 142.5 / 700) < 1e-9 and mv["mv_v"]["d"]["n"] == 6
    tab[~ep, C["mv_o"]] = np.nan                                                  # 창 끝에 죽은 쪽은 거리가 없다 — 평균에서 뺀다
    tab[ep & (tab[:, C["mv_v"]] == 0), C["mv_v"]] = np.nan
    mv = rp.sel_stats(tab, rp.classify(tab), 6, (rp.K_IMP,), 0.2)["move"]
    assert mv["mv_o"]["ct"] is None and mv["mv_o"]["d"] == {"n": 0} and mv["mv_v"]["ep"] == 20.0


def _fake():
    n = 6
    s = SimpleNamespace(alive=np.ones(n, bool), ids=np.arange(10, 10 + n, dtype=np.int64), ate=np.zeros(n, np.float32),
                        x=np.array([100.0, 101.0, 300.0, 301.0, 110.0, 111.5]), y=np.array([100.0, 100.0, 300.0, 300.0, 100.0, 100.0]),
                        energy=np.array([5.0, 6.0, 7.0, 8.0, 9.0, 10.0]),
                        f_alive=np.array([True, True, True, False]), f_holder=np.array([-1, -1, 0, -1]),
                        fx=np.array([105.0, 120.0, 101.0, 100.0]), fy=np.array([100.0, 100.0, 101.0, 100.0]))
    return SimpleNamespace(s=s)


def _hit(s, pairs, brain=(), no_touch=()):
    n = len(s.ids)
    on, br, amt, touch = np.zeros(n, bool), np.zeros(n, bool), np.zeros(n), np.ones(n, np.float32)
    for a, v in pairs:
        on[a], amt[a], touch[v] = True, 1.0, 2.0
    for a in brain:
        br[a] = True
    touch[list(no_touch)] = 0.0
    return {"ids": s.ids.copy(), "slots": np.arange(n), "pairs": pairs, "brain": br, "awake": np.ones(n, bool), "on": on,
            "touch": touch, "x": s.x.copy(), "y": s.y.copy(), "amt": amt}


def test_receiver_follows_hand_made_hits():
    w = _fake()
    s = w.s
    r = rp.Resp(1000.0, 1000.0, 2.5, seg=100, n_seg=1, burn=0, every=10, window=60, horizon=60, span=20, look=30)
    script = {5: ([(1, 0)], ()), 7: ([(1, 0)], ()), 8: ([(0, 1)], (0,)), 30: ([(5, 4)], ())}
    for i in range(60):
        t = T0 + i
        s.ate[:] = 0.0
        if i in (6, 7):
            s.ate[0] = 1.0
        if i == 10:
            s.x[3] += 50.0                                    # 대조 짝의 한쪽이 멀어진다
        if i == 33:
            s.alive[4] = False                                # 둘째 일화의 v가 죽는다
        pairs, brain = script.get(i, ([], ()))
        on = np.zeros(6, bool)
        on[list(brain)] = True
        r.acts(t, s.ids, on, np.ones(6, bool))
        r.step(t, w, _hit(s, pairs, brain, (4, 5) if i == 5 else ()) if pairs else None)
    tab = r.table()
    resp = rp.classify(tab)
    # 7스텝의 다시 침은 새 일화가 아니다 · 8스텝의 되침(10 → 11)은 새 일화이나 깨끗하지 않다 · 둘째 일화는 대조가 없다
    assert r.counts.tolist() == [[3, 2, 2, 2, 2, 1]] and len(tab) == 3
    e1 = tab[(tab[:, C["v"]] == 10) & (tab[:, C["kind"]] == rp.K_IMP)][0]
    got = {n: e1[C[n]] for n in ("t0", "o", "f16", "f32", "f48", "n16", "d0", "e_v", "e_o", "amt0", "ret_b", "fwd_n", "fwd_last",
                                 "fwd_amt", "meal_v", "meal_o", "v_ch", "has_c", "multi", "v_any")}
    assert got == {"t0": T0 + 5, "o": 11, "f16": 1, "f32": 2, "f48": 2, "n16": 2, "d0": 1.0, "e_v": 5.0, "e_o": 6.0, "amt0": 1.0,
                   "ret_b": 3, "fwd_n": 1, "fwd_last": 2, "fwd_amt": 1.0, "meal_v": 2, "meal_o": 0, "v_ch": 0, "has_c": 1,
                   "multi": 1, "v_any": 1}
    assert resp[(tab[:, C["v"]] == 10)][0] == rp.R_FIGHT
    c1 = tab[(tab[:, C["kind"]] == rp.K_CTRL) & (tab[:, C["t0"]] == T0 + 5)][0]
    assert {c1[C["v"]], c1[C["o"]]} == {12, 13} and c1[C["ekind"]] == rp.K_IMP and c1[C["n16"]] == 0
    want = rp.R_LEAVE_V if c1[C["v"]] == 13 else rp.R_LEAVE_O
    assert rp.classify(c1[None, :])[0] == want and abs(c1[C["d_end"]] - 51.0) < 1e-9
    e2 = tab[(tab[:, C["v"]] == 14) & (tab[:, C["kind"]] == rp.K_IMP)][0]
    assert e2[C["dead_v"]] == 3 and rp.classify(e2[None, :])[0] == rp.R_DEAD_V and np.isnan(e2[C["d_end"]])
    assert e2[C["has_c"]] == 0                                 # 방금 싸운 10 · 11 짝은 대조가 못 되고 12 · 13은 떨어졌다
    r2 = rp.Resp(1000.0, 1000.0, 2.5, seg=100, n_seg=1, burn=0, every=10, window=60, horizon=60, span=20, look=30)
    r2.start = T0
    assert [r2.block_of(T0 + i) for i in (0, 39, 40)] == [0, 0, -1]          # 닫는 스냅숏이 창 밖이면 안 센다


def _chooser(on_at: int, who: int = 0, hit_at: int = 35, look: int = 30) -> tuple:
    """개체 who가 on_at스텝에만 공격 출력을 켜고, hit_at스텝에 1번 자리(번호 11)가 0번 자리(번호 10)를 친다 → (v_ch, o_ch)."""
    w = _fake()
    s = w.s
    r = rp.Resp(1000.0, 1000.0, 2.5, seg=100, n_seg=1, burn=0, every=10, window=60, horizon=60, span=20, look=look)
    for i in range(hit_at + 21):
        t = T0 + i
        s.ate[:] = 0.0
        on = np.zeros(6, bool)
        on[who] = i == on_at
        r.acts(t, s.ids, on, np.ones(6, bool))
        r.step(t, w, _hit(s, [(1, 0)]) if i == hit_at else None)
    tab = r.table()
    e = tab[tab[:, C["kind"]] == rp.K_IMP]
    assert len(e) == 1 and e[0, C["v"]] == 10 and e[0, C["o"]] == 11
    return int(e[0, C["v_ch"]]), int(e[0, C["o_ch"]])


def test_chooser_looks_back_look_steps_and_skips_the_hit_step():
    assert _chooser(34) == (1, 0)                              # 맞기 바로 앞 스텝
    assert _chooser(5) == (1, 0)                               # 창의 맨 끝(맞은 스텝 − look)
    assert _chooser(4) == (0, 0)                               # 창 밖
    assert _chooser(35) == (0, 0)                              # 맞은 스텝의 출력은 안 센다
    assert _chooser(34, who=1) == (0, 1) and _chooser(35, who=1) == (0, 0)      # 친 쪽(o)도 같은 규칙
    assert _chooser(34, who=2) == (0, 0)                       # 남의 출력은 안 옮는다


def _world():
    from test_retaliation import _world as mk
    return mk()


def test_tap_leaves_the_retaliation_result_and_the_world_untouched(tmp_path):
    a, b = _world(), _world()
    cfg = a.cfg
    tap = rp.Resp(cfg.world_w, cfg.world_h, 2.0 * cfg.agent_radius + 0.5, seg=100, n_seg=2, burn=50, every=10, window=60,
                  horizon=60, span=20, look=30)
    kw = dict(burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60))
    out = rt_.measure(a, tap=tap, **kw)
    ref = rt_.measure(b, **kw)
    out.pop("t_total_s"), ref.pop("t_total_s")
    assert json.dumps(out, sort_keys=True, default=float) == json.dumps(ref, sort_keys=True, default=float)
    assert a.state_hash() == b.state_hash()
    assert tap.counts[:, 0].tolist() == [blk["ep"]["n"] for blk in out["blocks"]] and tap.counts[:, 0].sum() > 20
    assert tap.counts[:, 1].tolist() == [blk["ep"]["clean"] for blk in out["blocks"]]
    tab = tap.table()
    assert len(tab) == tap.counts[:, 4].sum() + tap.counts[:, 5].sum() > 10 and tap.counts[:, 5].sum() > 0
    assert tap.edges[0] == out["start_step"] + 50
    tap.dump(tmp_path / "r.npz")
    (tmp_path / "r.json").write_text(json.dumps(out, default=float))
    d = rp.analyze(tmp_path / "r.npz", tmp_path / "r.json")
    assert d["check"]["ok"] and d["words"]["resp"] == rp.W_FEW
    json.dumps(d, default=float)
    rp.print_world(d, "작은 세계", out=open("/dev/null", "w"))
    (tmp_path / "empty.json").write_text(json.dumps({**out, "blocks": []}, default=float))
    with pytest.raises(ValueError, match="토막이 없다"):       # 해 값을 못 읽으면 어림값으로 메우지 않고 멈춘다
        rp.analyze(tmp_path / "r.npz", tmp_path / "empty.json")


def test_resp_argument_end_to_end(tmp_path, capsys):
    """"인자가 돈다"만 본다 — `--resp`로는 창(1,000스텝)을 줄일 수 없어 이 작은 실행에서는 일화가 하나도 안 닫힌다(0건).
    받개가 실제로 줄을 세는지는 위 작은 세계 시험(`measure` + `Resp`에 짧은 창)이 본다."""
    from kkumteul import checkpoint as ckpt

    cp = ckpt.save(_world(), tmp_path / "c")
    args = [str(cp), "--burn", "100", "--seg", "100", "--segs", "2", "--json", str(tmp_path / "r.json"),
            "--resp", str(tmp_path / "x.npz")]
    assert rt_.main(args) == 0
    capsys.readouterr()
    assert rp.main(["read", str(tmp_path / "x.npz"), str(tmp_path / "r.json"), str(tmp_path / "x.npz"), str(tmp_path / "r.json"),
                    "--json", str(tmp_path / "v.json")]) == 0
    text = capsys.readouterr().out
    assert "도구 확인 걸림" not in text and "[두 세계] 같은 낱말" in text
    v = json.loads((tmp_path / "v.json").read_text())
    assert v["same"] and v["worlds"][0]["check"]["ok"] and v["worlds"][0]["counts"]["new"] == [0, 0]   # 창 1,000이 안 닫힌다
