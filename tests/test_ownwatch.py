"""ownwatch(덤불 주인을 친 개체를 제3자가 더 치는가)의 순수 함수 시험 — 팔 가르기 · 침 기록 짧은 창 · 추적기의 사건 고르기(ev_ok)."""
import importlib.util
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("ownwatch", ROOT / "scripts" / "ownwatch.py")
ow = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ow)
ww = ow.ww


def test_bush_flags_and_classify_split_hits_by_victim_ownership():
    # 덤불 둘: (10, 10) 주인 id 100 · (90, 90)는 스텝 앞엔 비었고 뒤에 id 300이 차지(둥근 세계 100 × 100, 곁 3)
    x = np.array([11.0, 12.0, 50.0, 99.5, 10.0, 91.0])
    y = np.array([10.0, 10.0, 50.0, 90.0, 12.0, 90.0])
    ids = np.array([100, 200, 201, 300, 202, 203])
    alive = np.array([True, True, True, True, True, False])
    near, owner = ow.bush_flags(x, y, ids, alive, [10.0, 90.0], [10.0, 90.0], [100, -1], [100, 300], 100.0, 100.0, 3.0)
    assert near.tolist() == [True, True, False, False, True, False]            # 칸 3은 x로 9.5 떨어짐 · 칸 5는 죽음
    assert owner.tolist() == [True, False, False, False, False, False]
    x[3] = 92.0                                                                  # 이제 둘째 덤불 곁 → 스텝 뒤 주인(300)도 주인으로 센다
    near, owner = ow.bush_flags(x, y, ids, alive, [10.0, 90.0], [10.0, 90.0], [100, -1], [100, 300], 100.0, 100.0, 3.0)
    assert near[3] and owner[3]
    #          남 → 주인   주인 → 곁의 남   곁의 남 → 곁의 남   곁의 남 → 덤불 밖
    arm = ow.classify(near, owner, [1, 0, 4, 1], [0, 1, 1, 2])
    assert arm.tolist() == [ow.OWN, ow.NON_AO, ow.NON_AN, ow.ELSE]


def test_hitlog_stats_counts_return_and_third_party_hits_in_short_windows():
    # 사건 t = 100: 1 → 2 (own). 뒤에 2가 1을 되침(t = 103), 제3자 3이 1을 침(t = 110 · 150), 앞에 3이 1을 침(t = 95)
    # 사건 t = 300: 5 → 6 (non_an). 뒤 · 앞 아무 일 없음.  읽기 [0, 500]
    t = [95, 100, 103, 110, 150, 300]
    a = [3, 1, 2, 3, 3, 5]
    b = [1, 2, 1, 1, 1, 6]
    arm = [ow.ELSE, ow.OWN, ow.ELSE, ow.ELSE, ow.ELSE, ow.NON_AN]
    r = ow.hitlog_stats(t, a, b, arm, 0, 500)
    assert r["own"]["events"] == 1 and r["non"]["events"] == 1 and r["non_an"]["events"] == 1 and r["non_ao"]["events"] == 0
    assert r["own"]["ret"]["5"]["post"] == 1 and r["own"]["ret"]["5"]["pre"] == 0 and r["own"]["ret"]["20"]["post_frac"] == 1.0
    assert r["own"]["third"]["20"]["post"] == 1 and r["own"]["third"]["20"]["pre"] == 1          # 되침(2 → 1)은 제3자 침이 아니다
    assert r["own"]["third"]["100"]["post"] == 2 and r["own"]["third"]["100"]["post_over_pre"] == 2.0
    assert r["non"]["ret"]["20"]["post"] == 0 and r["non"]["third"]["100"]["post"] == 0 and r["non"]["third"]["100"]["post_over_pre"] is None
    # 창이 읽기 밖으로 나가는 사건은 그 k에서 빠진다
    r = ow.hitlog_stats(t, a, b, arm, 90, 500)
    assert r["own"]["ret"]["5"]["n"] == 1 and r["own"]["ret"]["20"]["n"] == 0 and r["own"]["third"]["100"]["n"] == 0


def test_tracker_ev_ok_keeps_unselected_hits_out_of_events_but_in_attacker_memory():
    view = [(3, 1, 1.0), (3, 2, 1.0), (3, 4, 1.0), (3, 5, 4.0)]

    def run(ev_ok):
        tr = ww.WitnessTracker(window=3, max_ctrl=4, t_first=0)
        for t in range(12):
            hits = [(1, 2), (4, 2)] if t == 5 else []
            n = len(hits)
            tr.update(t, [1, 2, 3, 4, 5], [True] * 5, [v[0] for v in view], [v[1] for v in view], [v[2] for v in view], [], [], [], [], [], [], [], [],
                      [h[0] for h in hits], [h[1] for h in hits], [False] * n, ev_ok=None if (ev_ok is None or not n) else ev_ok)
        tr.finish()
        return tr.cnt
    c = run(None)
    assert c["hits_sp"] == 2 and c["events_kept"] == 2
    c = run([True, False])                                   # 4 → 2는 사건이 아니지만 4는 '친 개체'라 대조 D로 못 쓴다(남는 D는 5뿐)
    assert c["hits_sp"] == 2 and c["events_kept"] == 1 and c["pairs_A"] == 1 and c["pairs_D"] == 1


def test_pick_bush_prefers_the_hitting_owners_bush_then_nearest():
    assert ow.pick_bush([True, True, False], [4.0, 1.0, 0.5], [True, False, False]) == 0      # 친 주인의 덤불이 멀어도 그것
    assert ow.pick_bush([True, True, False], [4.0, 1.0, 0.5], [False, False, True]) == 1      # 주인의 덤불이 곁이 아니면 가장 가까운 곁 덤불
    assert ow.pick_bush([False, False], [9.0, 9.0], [True, False]) == -1


def test_return_tracker_counts_back_and_stay_in_windows_for_survivors_only():
    # 덤불 자리 (10, 10) · 곁 3 · 둥근 세계 100. 창 [1, 3] · [4, 8]. 사건 t = 0: 맞은 B = 1, 바탕 D = 2 · 3
    tr = ow.ReturnTracker(100.0, 100.0, 3.0, bins=((1, 3), (4, 8)))
    tr.add_event(0, 1, 10.0, 10.0, [2, 3])
    for t in range(1, 12):
        ids, x, y = [1, 2], [50.0, 11.0], [50.0, 10.0]      # B는 떠나 있고 D 2는 곁에 머문다
        if t == 6:
            x[0] = 99.0 + 12.0                               # 111 → 둥근 세계에서 11: 뒤 창에 한 스텝 돌아옴
            y[0] = 10.0
        if t <= 5:
            ids, x, y = ids + [3], x + [10.0], y + [10.0]    # D 3은 스텝 5까지만 산다(뒤 창 끝 전에 죽음)
        tr.update(t, ids, x, y)
    r = tr.result(11)
    early, late = r["bins"]["1-3"], r["bins"]["4-8"]
    assert r["events"] == 1
    assert early["B"]["alive_end"] == 1 and early["B"]["back"] == 0 and early["B"]["back_frac"] == 0.0
    assert early["D"]["alive_end"] == 2 and early["D"]["back"] == 2 and early["D"]["stay_frac"] == 1.0 and early["B_over_D"] == 0.0
    assert late["B"]["back"] == 1 and late["B"]["back_frac"] == 1.0 and abs(late["B"]["stay_frac"] - 0.2) < 1e-9
    assert late["D"]["rows"] == 2 and late["D"]["alive_end"] == 1 and late["D"]["died_frac"] == 0.5 and late["D"]["back_frac"] == 1.0
    assert late["B_over_D"] == 1.0
    # 창이 읽기 밖으로 나가는 줄은 빠진다
    r = tr.result(5)
    assert r["bins"]["1-3"]["B"]["rows"] == 1 and r["bins"]["4-8"]["B"]["rows"] == 0 and r["bins"]["4-8"]["B_over_D"] is None


def test_return_tracker_counts_steps_near_a_different_bush():
    # 덤불 둘: 사건 덤불 (10, 10) · 다른 덤불 (40, 10). B(1)는 스텝 2 ~ 3에 다른 덤불 곁으로 가고, D(2)는 사건 덤불 곁에 머문다
    tr = ow.ReturnTracker(100.0, 100.0, 3.0, bins=((1, 4),))
    tr.add_event(0, 1, 10.0, 10.0, [2])
    for t in range(1, 6):
        xb = 41.0 if t in (2, 3) else 60.0
        tr.update(t, [1, 2], [xb, 11.0], [10.0, 10.0], [10.0, 40.0], [10.0, 10.0])
    g = tr.result(5)["bins"]["1-4"]
    assert g["B"]["other"] == 1 and g["B"]["other_frac"] == 1.0 and g["B"]["other_stay_frac"] == 0.5 and g["B"]["back"] == 0
    assert g["D"]["other"] == 0 and g["D"]["other_frac"] == 0.0 and g["D"]["back"] == 1          # 사건 덤불 곁은 '다른 덤불'이 아니다
    assert g["other_B_over_D"] is None
    # 덤불 자리를 안 주면 다른 덤불 값은 0으로 남는다(옛 부름과 같다)
    tr = ow.ReturnTracker(100.0, 100.0, 3.0, bins=((1, 4),))
    tr.add_event(0, 1, 10.0, 10.0, [])
    for t in range(1, 6):
        tr.update(t, [1], [41.0], [10.0])
    assert tr.result(5)["bins"]["1-4"]["B"]["other"] == 0
