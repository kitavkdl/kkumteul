"""meetwatch(같은 짝이 거듭 만날수록 덜 치는가) 시험: 세계를 안 바꿈 · 닿음 집합이 엔진의 침을 모두 덮음, 만남 가르기(gap 경계) · 번호 매기기,
번호 칸별 율 · 친한 적 비 · 물러남, 방향 쏠림과 기대값 — 손으로 만든 닿음 줄로.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_meetwatch.py
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK  # noqa: E402
from kkumteul.world import World  # noqa: E402
from test_stages import small  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("meetwatch", ROOT / "scripts" / "meetwatch.py")
mw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mw)


def _touch(tr, t, a, b, hits=(), line=(1, 1), tl=(0, 0), cmd=(0, 0), kin=0):
    """스텝 t에 짝 (a, b)가 닿음. hits: (친 id, 맞은 id, 충동인가) 목록. line · tl · cmd: (a 쪽, b 쪽)."""
    ha = [h[0] for h in hits]
    hv = [h[1] for h in hits]
    hi = [h[2] for h in hits]
    tr.update(t, [a], [b], [line[0]], [line[1]], [tl[0]], [tl[1]], [cmd[0]], [cmd[1]], [kin], ha, hv, hi)


# ---------------------------------------------------------------- ① 세계를 안 바꿈 · 닿음 집합이 침을 덮음
@pytest.mark.parametrize("kind", ["plain", "norm"])
def test_watch_leaves_world_unchanged_and_touch_covers_every_hit(kind):
    def mk():
        if kind == "plain":
            cfg = small("stage4", "conflict", world_w=96.0, world_h=96.0, max_agents=300, init_agents=150, seed=4)
        else:
            cfg = small("stage4", "conflict", "norm", norm_mode="inert", norm_impulse=0.03, norm_loot_steps=50, world_w=96.0,
                        world_h=96.0, max_agents=300, init_agents=150, seed=4)
        w = World(cfg)
        w.s.bout[:, ACT_ATTACK] = 1.0
        return w
    a, b = mk(), mk()
    a.run(150)
    n0 = int(b.s.counters[k.C_ATTACKS])
    res = mw.watch(b, 150, gap=5, retreat=3, min_hits=2, sweep_every=40)
    assert b.state_hash() == a.state_hash()                          # 재는 것이 세계를 바꾸지 않는다
    assert hasattr(st.attack, "py_func")                             # 감싼 공격 단계를 되돌려 놓았다
    tc = res["touch"]
    assert res["replay"]["bad_steps"] == 0
    assert tc["hit_untouched"] == 0                                  # 침은 전부 닿음 집합 안에서 나왔다(닿음 식 = 엔진의 치기 거리)
    assert tc["hits_sp"] + tc["hits_imp"] == int(b.s.counters[k.C_ATTACKS]) - n0 > 100
    assert (tc["hits_imp"] > 0) == (kind == "norm")                  # 충동이 켜진 판에서만 충동 침이 있다
    d = res["dist"]["all"]
    assert d["pairs"] > 0 and d["meetings"] >= d["pairs"] and res["bins"]["all"]["1"]["meetings"] > 0
    assert res["dist"]["kin"]["pairs"] + res["dist"]["nonkin"]["pairs"] == d["pairs"]
    assert json.loads(json.dumps(res, ensure_ascii=False))["steps"] == 150
    assert "[0 만남 횟수 분포]" in mw.table(res) and len(mw.table(res).splitlines()) <= 60


def test_touch_pairs_grid_matches_brute_force_with_wrap_and_small_world():
    rng = np.random.default_rng(5)
    for W, H, n in ((20.0, 20.0, 300), (3.0, 2.8, 40), (50.0, 7.0, 200)):             # 칸이 3 미만인 둥근 세계도
        x = rng.uniform(-3.0, W + 3.0, n).astype(np.float32)                      # 경계 밖 값도(둥글게 접힘)
        y = rng.uniform(-3.0, H + 3.0, n).astype(np.float32)
        ok = rng.random(n) < 0.8
        reach2 = 2.25
        i, j = mw.touch_pairs(x, y, ok, W, H, reach2)
        got = set(zip(i.tolist(), j.tolist()))
        assert len(got) == len(i)                                                  # 같은 짝이 두 번 나오지 않는다
        want = set()
        for p in np.flatnonzero(ok):
            for q in np.flatnonzero(ok):
                if p < q:
                    dx, dy = mw.hw.wdiff(x[q] - x[p], W), mw.hw.wdiff(y[q] - y[p], H)
                    if dx * dx + dy * dy < reach2:
                        want.add((int(p), int(q)))
        assert got == want and (len(want) > 0 or W == 3.0)


# ---------------------------------------------------------------- ② 만남 가르기 · 번호
def test_meeting_split_at_gap_boundary_and_numbering():
    tr = mw.MeetTracker(gap=2, retreat=5, t_first=-1, initial_ids=[1, 2])
    for t in (0, 1, 4):               # 끊긴 스텝 2 · 3(= gap 2 이하)은 같은 만남
        _touch(tr, t, 2, 1)           # id 순서를 뒤집어 넣어도 같은 짝
    for t in (8, 9):                  # 끊긴 스텝 5 · 6 · 7(= 3 > gap): 새 만남 = 2번째
        _touch(tr, t, 1, 2)
    for t in (12,):                   # 끊긴 스텝 10 · 11(= 2): 같은 만남 — 앞 쪽에서 안 닫혀야 한다
        _touch(tr, t, 1, 2)
    _touch(tr, 16, 1, 2)              # 끊긴 스텝 13 · 14 · 15(= 3): 3번째 만남
    assert tr.n == 1 and int(tr.c["nm"][0]) == 3 and tr.index == {(1 << 32) | 2: 0}
    tr.sweep(40, [1, 2])              # 끊긴 지 gap이 넘은 만남을 닫는다(짝은 둘 다 살아 있어 남는다)
    a = tr.acc["all"]
    assert a["N"][1:4].tolist() == [1, 1, 1] and a["N"].sum() == 3 and tr.n == 1
    assert a["lines"][1:4].tolist() == [6, 6, 2]                 # 만남 1: 스텝 0 · 1 · 4 × 줄 둘 / 만남 2: 8 · 9 · 12 / 만남 3: 16
    assert tr.length["all"] == {6: 2, 2: 1}
    tr.sweep(60, [1])                 # 한 쪽(id 2)이 죽으면 짝을 닫아 비운다
    assert tr.n == 0 and tr.index == {} and dict(tr.pairs_nm["all"]) == {3: 1} and dict(tr.pairs_lines["all"]) == {3: 14}
    assert tr.pairs_nm["nonkin"] == {3: 1} and not tr.pairs_nm["kin"] and not tr.pairs_nm["born"]     # 둘 다 처음부터 있던 개체
    # 번호는 짝마다 따로, 만남 번호 20 이상은 한 칸. 친척 · 창 안에서 태어난 개체가 낀 짝은 따로 센다
    tr2 = mw.MeetTracker(gap=1, retreat=5, t_first=-1, initial_ids=[1, 2, 3])
    for m in range(25):
        _touch(tr2, 10 * m, 1, 3, kin=1)         # 25번 만난 친척 짝
    _touch(tr2, 0, 1, 2)                         # 다른 짝의 1번
    _touch(tr2, 0, 1, 9)                         # 9는 창 안에서 태어남
    tr2.finish(1000)
    assert tr2.acc["all"]["N"][1] == 3 and tr2.acc["all"]["N"][19] == 1 and tr2.acc["all"]["N"][20] == 6      # 20 이상 칸: 20 · 21 … 25번
    assert tr2.acc["kin"]["N"].sum() == 25 and tr2.acc["born"]["N"].sum() == 1 and tr2.acc["nonkin"]["N"].sum() == 2
    d = tr2.result()["dist"]["all"]
    assert d["pairs"] == 3 and d["max_meetings"] == 25 and d["bins"]["1"]["pairs"] == 2 and d["bins"]["20+"]["pairs"] == 1
    assert d["big20"]["meetings_share"] == pytest.approx(25 / 27) and d["length"]["median"] == 2.0


# ---------------------------------------------------------------- ③ 번호 칸별 율 · 친한 적 비 · 물러남
def test_rates_by_meeting_number_friend_ratio_and_withdrawal():
    tr = mw.MeetTracker(gap=2, retreat=5, t_first=-1, initial_ids=[])
    # 짝 (1, 2): 6번 만남(한 스텝씩, 줄 둘). 1번째 · 4번째에 자발 침 1(1 → 2). 1번째는 대상 줄 둘 · 명령 하나
    for m in range(1, 7):
        hit = [(1, 2, False)] if m in (1, 4) else []
        _touch(tr, 10 * m, 1, 2, hits=hit, tl=(1, 1), cmd=(1, 0) if m == 1 else (0, 0))
    # 짝 (3, 4): 4번 만남. 1번째에 충동 침 1(3 → 4)
    for m in range(1, 5):
        _touch(tr, 10 * m, 3, 4, hits=[(3, 4, True)] if m == 1 else [], tl=(1, 1))
    tr.finish(1000)
    b = tr.result()["bins"]["all"]
    assert [b[n]["meetings"] for n in ("1", "2~5", "6~19", "20+")] == [2, 7, 1, 0]
    assert b["1"]["sp"]["per_meeting"] == 0.5 and b["1"]["sp"]["per_line"] == pytest.approx(1 / 4)
    assert b["1"]["im"]["per_meeting"] == 0.5 and b["2~5"]["im"]["per_meeting"] == 0.0
    assert b["2~5"]["sp"]["per_meeting"] == pytest.approx(1 / 7) and b["2~5"]["sp"]["per_line"] == pytest.approx(1 / 14)
    assert b["1"]["cmd_share"] == pytest.approx(1 / 4) and b["2~5"]["cmd_share"] == 0.0
    assert b["1"]["withdraw"] == 0.0 and b["2~5"]["withdraw"] == pytest.approx(6 / 7) and b["2~5"]["withdraw_den"] == 7
    assert b["20+"]["sp"]["per_line"] is None and b["20+"]["withdraw"] is None
    assert b["from20_over_first5"]["sp"]["per_meeting"] is None
    # 친한 적 비 = (번호 ≥ 4) ÷ (번호 1): 번호 ≥ 4는 만남 4 · 5 · 6(짝 1)과 4(짝 2) → 자발 침 1 / 4만남 · 8줄 · 번호 1은 1 / 2만남 · 4줄
    f = tr.result()["friend"]["all"]
    assert f["sp"]["per_meeting"] == pytest.approx(0.25 / 0.5) and f["sp"]["per_line"] == pytest.approx((1 / 8) / (1 / 4))
    assert f["im"]["per_meeting"] == 0.0 and f["im"]["per_line"] == 0.0
    # 같은 짝 안: 4번 이상 만난 짝만(둘 다) — 1번째 대 4번째 이후
    sp = tr.result()["same_pair"]["all"]
    assert sp["pairs"] == 2 and sp["sp"]["first_per_line"] == pytest.approx(1 / 4) and sp["sp"]["late_per_line"] == pytest.approx(1 / 8)
    assert sp["sp"]["pair_mean_first"] == pytest.approx(0.25) and sp["sp"]["pair_mean_late"] == pytest.approx(1 / 12)
    assert sp["sp"]["pairs_late_lower"] == 1 and sp["sp"]["pairs_late_higher"] == 0
    assert sp["im"]["first_per_line"] == pytest.approx(1 / 4) and sp["im"]["late_per_line"] == 0.0
    assert sp["sp"]["first_per_meeting"] == 0.5 and sp["sp"]["late_per_meeting"] == pytest.approx(1 / 4)
    # 물러남 분모: 읽기 첫 스텝에 이미 닿은 만남(왼쪽 끊김) · 읽기 끝에 이어질 수 있는 만남(오른쪽 끊김)은 뺀다. 5스텝 이상 이어지면 물러남이 아니다
    tr2 = mw.MeetTracker(gap=2, retreat=5, t_first=0, initial_ids=[])
    _touch(tr2, 0, 1, 2)                                   # 왼쪽 끊김(한 스텝 만남이지만 분모에서 뺌)
    for t in range(0, 6):
        _touch(tr2, t + 100, 3, 4)                         # 6스텝 이어진 만남: 마지막 − 시작 = 5 ≥ retreat → 물러남 아님
    _touch(tr2, 200, 5, 6)                                 # 한 스텝 만남, 침 없음 → 물러남
    _touch(tr2, 210, 7, 8, hits=[(7, 8, False)])           # 한 스텝 만남이지만 침 있음 → 물러남 아님
    _touch(tr2, 299, 9, 10)                                # 읽기 끝(300) 직전 → 오른쪽 끊김: 분모에서 뺀다
    tr2.finish(300)
    w = tr2.result()["bins"]["all"]["1"]
    assert w["meetings"] == 5 and w["withdraw_den"] == 3 and w["withdraw_num"] == 1


# ---------------------------------------------------------------- ④ 방향 쏠림 · 기대값
def test_direction_skew_and_coin_expectation():
    tr = mw.MeetTracker(gap=50, retreat=5, t_first=-1, initial_ids=[])
    for t in range(3):
        _touch(tr, t, 1, 2, hits=[(1, 2, False)])                      # 짝 a: 1 → 2 세 번 — 한쪽만
    for t, (x, y) in enumerate(((3, 4), (4, 3), (3, 4))):
        _touch(tr, t, 3, 4, hits=[(x, y, False)])                      # 짝 b: 3 → 4 두 번 · 4 → 3 한 번
    _touch(tr, 0, 5, 6, hits=[(5, 6, False)])                          # 짝 c: 침 1 < min_hits라 안 든다
    _touch(tr, 0, 7, 8, hits=[(7, 8, True), (8, 7, True)])             # 충동 침 둘: 짝 d(충동 2, 반반)
    _touch(tr, 1, 7, 8, hits=[(7, 8, True)])                           # 충동 3번째(7 → 8 두 번 · 8 → 7 한 번)
    tr.finish(1000)
    dr = tr.result(min_hits=3, seed=1)["direction"]
    sp, im = dr["sp"], dr["im"]
    assert sp["pairs"] == 2 and sp["hits"] == 6
    assert sp["share_mean"] == pytest.approx((1.0 + 2 / 3) / 2) and sp["one_sided"] == 0.5
    assert mw._coin_expect(3) == pytest.approx(0.75) and mw._coin_expect(1) == 1.0 and mw._coin_expect(4) == pytest.approx((4 * 2 + 3 * 8 + 2 * 6) / 16 / 4)
    assert sp["coin_expected"] == pytest.approx(0.75) and sp["one_sided_expected"] == pytest.approx(0.25)
    assert abs(sp["coin_simulated"] - 0.75) < 0.3
    assert im["pairs"] == 1 and im["share_mean"] == pytest.approx(2 / 3) and im["one_sided"] == 0.0
    assert tr.hit_total == {"sp": 7, "im": 3} and tr.hit_orphan == 0
    assert mw.direction_summary(tr.direction, min_hits=9, seed=0)["sp"] == {"pairs": 0}
    # 닿음 집합 밖에서 나온 침은 센다(0이어야 하는 값)
    tr.update(5, [], [], [], [], [], [], [], [], [], [20], [21], [False])
    assert tr.hit_orphan == 1


# ---------------------------------------------------------------- ⑤ 나이 칸 안에서(㉤)
def _touch_age(tr, t, a, b, age_a, age_b, hits=(), line=(1, 1)):
    """스텝 t에 짝 (a, b)가 닿음 — 두 개체의 그 스텝 나이를 같이 준다. hits: (친 id, 맞은 id, 충동인가)."""
    ha, hv, hi = [h[0] for h in hits], [h[1] for h in hits], [h[2] for h in hits]
    tr.update(t, [a], [b], [line[0]], [line[1]], [0], [0], [0], [0], [0], ha, hv, hi, age_i=[age_a], age_j=[age_b])


def test_age_direction_goes_to_striker_start_age_bin_and_meeting_number():
    tr = mw.MeetTracker(gap=2, retreat=5, t_first=-1, initial_ids=[], age_edges=(100, 300, 600))     # 칸: <100 · 100~299 · 300~599 · 600+
    # 짝 (1, 2): id가 큰 쪽(2)이 id_i로 들어온다(swap). lo = 1, hi = 2.
    # 만남 1: 시작 때 나이 (id 2 = 50, id 1 = 400). 2 → 1 자발 침 1(hi → lo) · 1 → 2 충동 침 1(빠져야 함)
    _touch_age(tr, 0, 2, 1, 50, 400, hits=[(2, 1, False), (1, 2, True)])
    _touch_age(tr, 1, 2, 1, 51, 401)
    # 만남 2(번호 2): 시작 때 나이 (60, 410), 이어서 나이가 칸을 넘어도(700 · 900) 시작 때 칸으로 센다. 1 → 2 자발 침 둘(lo → hi)
    _touch_age(tr, 10, 2, 1, 60, 410)
    _touch_age(tr, 11, 2, 1, 700, 900, hits=[(1, 2, False), (1, 2, False)])
    # 짝 (3, 4): 3이 줄이 있고(4는 줄 없음) 3 → 4 자발 침 1. 3의 나이 120(칸 1), 4의 나이 1600(칸 3)
    tr.update(20, [3], [4], [1], [0], [0], [0], [0], [0], [0], [3], [4], [False], age_i=[120], age_j=[1600])
    tr.finish(1000)
    a = tr.age_acc
    # 만남 1: lo(1, 나이 400 → 칸 2) 줄 2 · 침 0 · hi(2, 나이 50 → 칸 0) 줄 2 · 자발 침 1(충동은 빠짐)
    assert a["lines"][2, 1] == 2 and a["hs"][2, 1] == 0 and a["N"][2, 1] == 1 and a["mhs"][2, 1] == 0
    assert a["lines"][0, 1] == 2 and a["hs"][0, 1] == 1 and a["N"][0, 1] == 1 and a["mhs"][0, 1] == 1
    # 만남 2: lo(나이 410 → 칸 2) 줄 2 · 자발 침 2 · hi(나이 60 → 칸 0) 줄 2 · 침 0
    assert a["lines"][2, 2] == 2 and a["hs"][2, 2] == 2 and a["N"][2, 2] == 1 and a["mhs"][2, 2] == 1
    assert a["lines"][0, 2] == 2 and a["hs"][0, 2] == 0 and a["mhs"][0, 2] == 0
    # 짝 (3, 4): lo(3, 나이 120 → 칸 1) 줄 1 · 침 1 / hi(4)는 줄이 없어 방향 수에 안 든다
    assert a["lines"][1, 1] == 1 and a["hs"][1, 1] == 1 and a["N"][1, 1] == 1
    assert a["lines"][3].sum() == 0 and a["N"][3].sum() == 0
    # 나이 칸별 줄 합 = 전체 줄 합, 자발 침 합 = hits_sp(충동 침 둘은 안 든다)
    assert a["lines"].sum() == tr.line_steps == 9 and a["hs"].sum() == tr.hit_total["sp"] == 4 and tr.hit_total["im"] == 1
    ag = tr.result()["age"]
    assert ag["names"] == ["<100", "100~299", "300~599", "600+"] and ag["edges"] == [100, 300, 600]
    assert ag["by_age"]["300~599"]["1"] == {"dirs": 1, "lines": 2, "hits": 0, "per_line": 0.0, "per_dir": 0.0}
    assert ag["by_age"]["<100"]["1"]["per_line"] == pytest.approx(0.5) and ag["by_age"]["<100"]["1"]["per_dir"] == 1.0
    assert ag["by_age"]["300~599"]["2~5"]["per_line"] == pytest.approx(1.0)
    assert ag["by_age"]["600+"]["1"]["per_line"] is None
    assert json.loads(json.dumps(ag, ensure_ascii=False))["by_age"]["<100"]["1"]["dirs"] == 1
    # 방향별 합 = 만남별 합: 기존 합 열과 어긋나지 않는다
    assert tr.acc["all"]["lines"].sum() == 9 and tr.acc["all"]["hs"].sum() == 4


def test_age_standardization_removes_age_mix_but_raw_ratio_does_not():
    """나이 칸마다 번호와 무관하게 치기율이 같고(A 0.1 · B 0.4) 나이 구성만 번호에 따라 다른 가짜 자료."""
    tr = mw.MeetTracker(gap=2, retreat=5, t_first=-1, initial_ids=[], age_edges=(100,))
    t = [0]

    def meet(lo, age, lines, hits):
        """lo가 줄 lines개(한 스텝에 하나씩) · 자발 침 hits개(첫 스텝들)를 가진 만남 하나. 짝은 (lo, lo + 1000)."""
        t[0] += 100                                       # 앞 만남과 gap보다 멀리
        for s in range(lines):
            _touch_age(tr, t[0] + s, lo, lo + 1000, age, 5, hits=[(lo, lo + 1000, False)] if s < hits else [], line=(1, 0))
    for p in range(8):                                    # 나이 A(50) 짝 8쌍은 한 번만 만난다: 줄 10 · 침 1 (0.1)
        meet(100 + p, 50, 10, 1)
    for m in range(4):                                    # A 짝 하나와 B(500) 짝 둘은 네 번 만난다
        meet(120, 50, 10, 1)                              # 모든 번호에서 A 줄당 0.1
        for q in (200, 201):
            meet(q, 500, 5, 2)                            # 모든 번호에서 B 줄당 0.4
    tr.finish(10 ** 6)
    ag = tr.result()["age"]
    sd = ag["standardized"]
    assert ag["names"] == ["<100", "100+"] and ag["by_age"]["<100"]["1"]["per_line"] == pytest.approx(0.1)
    assert ag["by_age"]["100+"]["1"]["per_line"] == pytest.approx(0.4) and ag["by_age"]["100+"]["2~5"]["per_line"] == pytest.approx(0.4)
    assert ag["by_age"]["<100"]["2~5"]["per_line"] == pytest.approx(0.1)
    # 번호 1: A 9쌍 · B 2쌍 → 줄 A 90 · B 10, 번호 4: A 1쌍 · B 2쌍 → 줄 A 10 · B 10. 가공 안 한 비는 (5/20) ÷ (13/100) ≈ 1.92
    assert sd["raw"]["first"] == pytest.approx(13 / 100) and sd["raw"]["late"] == pytest.approx(5 / 20)
    assert sd["raw_late_over_first"] == pytest.approx((5 / 20) / (13 / 100)) and abs(sd["raw_late_over_first"] - 1) > 0.5
    assert sd["by_num"]["1"]["per_line"] == pytest.approx(0.9 * 0.1 + 0.1 * 0.4)
    assert sd["late"]["per_line"] == pytest.approx(0.13) and sd["late"]["dropped_weight"] == 0.0
    assert sd["late_over_first"] == pytest.approx(1.0, abs=1e-9)                # 나이 구성을 맞추면 거듭 만남 효과가 없다
    sh = ag["age_line_share"]
    assert sh["1"]["<100"] == pytest.approx(0.9) and sh["2~5"]["<100"] == pytest.approx(0.5)
    fb = ag["friend_by_age"]
    assert fb["<100"]["ratio"] == pytest.approx(1.0) and fb["100+"]["ratio"] == pytest.approx(1.0)
    assert fb["<100"]["first_lines"] == 90 and fb["100+"]["late_lines"] == 10
    # 줄이 0인 나이 칸은 빼고 가중을 다시 맞춘다: B 줄이 없는 번호 칸(번호 6~19)은 비어서 None, 모자란 칸이 있으면 뺀 몫이 나온다
    assert sd["by_num"]["6~19"]["per_line"] is None
    tr2 = mw.MeetTracker(gap=2, retreat=5, t_first=-1, initial_ids=[], age_edges=(100,))
    _touch_age(tr2, 0, 1, 2000, 50, 5, hits=[(1, 2000, False)], line=(1, 0))         # 번호 1: A 줄 1 · 침 1
    _touch_age(tr2, 0, 2, 2001, 500, 5, line=(1, 0))                                  # 번호 1: B 줄 1 · 침 0
    for t_ in (100, 200, 300):                                                        # A 짝만 4번까지: B는 번호 ≥ 4에 줄이 없다
        _touch_age(tr2, t_, 1, 2000, 50, 5, line=(1, 0))
    tr2.finish(10 ** 6)
    s2 = tr2.result()["age"]["standardized"]
    assert s2["by_num"]["1"]["per_line"] == pytest.approx(0.5) and s2["by_num"]["1"]["dropped_weight"] == 0.0
    assert s2["late"]["per_line"] == 0.0 and s2["late"]["dropped_weight"] == pytest.approx(0.5)       # B 가중 0.5를 빼고 A만


def test_without_age_no_age_key_and_other_values_unchanged():
    def run(with_age):
        tr = mw.MeetTracker(gap=2, retreat=5, t_first=-1, initial_ids=[])
        for m in range(6):
            hit = [(1, 2, False)] if m in (1, 4) else []
            ha, hv, hi = [h[0] for h in hit], [h[1] for h in hit], [h[2] for h in hit]
            kw = dict(age_i=[50 + m], age_j=[300]) if with_age else {}
            tr.update(10 * m, [1], [2], [1], [1], [1], [1], [0], [0], [0], ha, hv, hi, **kw)
        tr.finish(1000)
        return tr.result()
    a, b = run(False), run(True)
    assert "age" not in a and "age" in b
    assert {k_: v for k_, v in b.items() if k_ != "age"} == a                                # 나이를 줘도 다른 값은 그대로
    assert mw.MeetTracker().age_seen is False


def test_watch_age_table_matches_totals_and_leaves_world_unchanged():
    def mk():
        cfg = small("stage4", "conflict", world_w=96.0, world_h=96.0, max_agents=300, init_agents=150, seed=4)
        w = World(cfg)
        w.s.bout[:, ACT_ATTACK] = 1.0
        return w
    a, b = mk(), mk()
    a.run(150)
    res = mw.watch(b, 150, gap=5, retreat=3, min_hits=2, sweep_every=40, age_edges=(30, 80))
    assert b.state_hash() == a.state_hash()                          # 스냅샷에 나이를 더해도 세계는 그대로
    ag, tc = res["age"], res["touch"]
    assert ag["names"] == ["<30", "30~79", "80+"]
    assert sum(c_["lines"] for row in ag["by_age"].values() for nm, c_ in row.items()) == tc["line_steps"] > 0
    assert sum(c_["hits"] for row in ag["by_age"].values() for c_ in row.values()) == tc["hits_sp"] > 0
    tb = mw.table(res)
    assert "[㉤ 나이 칸 안에서" in tb and "표준화" in tb and "줄의 나이 분포" in tb
    assert any("㉤ 나이는 만남 시작 때" in c_ for c_ in res["caveats"]) and not any("나이 · 에너지 · 위치는 안 가른다" in c_ for c_ in res["caveats"])
    assert json.loads(json.dumps(res, ensure_ascii=False))["age"]["edges"] == [30, 80]


def test_age_common_support_drops_thin_age_cells():
    # 나이 칸 0: 번호 1 줄 5000 · 침 50, 번호 4 줄 10 · 침 5(줄이 모자란 칸 — 빼야 한다). 나이 칸 1: 번호 1 줄 4000 · 침 40, 번호 4 줄 4000 · 침 10
    acc = {q: np.zeros((3, mw.NUM_CAP + 1)) for q in mw.AGE_QTY}
    acc["lines"][0, 1], acc["hs"][0, 1], acc["lines"][0, 4], acc["hs"][0, 4] = 5000, 50, 10, 5
    acc["lines"][1, 1], acc["hs"][1, 1], acc["lines"][1, 4], acc["hs"][1, 4] = 4000, 40, 4000, 10
    out = mw.age_summary(acc, (100, 300))
    com = out["standardized"]["common"]
    assert com["ages"] == ["100~299"]
    assert abs(com["late_over_first"] - 0.25) < 1e-12
    assert abs(com["weight_share"] - 4000 / 9000) < 1e-12
    assert out["standardized"]["late_over_first"] > 10          # 줄 10개짜리 칸이 가중 0.56을 받아 터지는 값 — common이 이를 막는다
