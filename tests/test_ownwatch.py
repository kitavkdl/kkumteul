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
