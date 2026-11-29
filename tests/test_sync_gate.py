"""때 맞춤 손 팔 관문(sync_gate) 시험 — 해시 · 손 규칙 · 박자 일치 · 판정은 합성 자료로, 듣기 · 손 신호 · 셈은 작은 세계로.

    python3 -m pytest -q tests/test_sync_gate.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import sync_gate as sg  # noqa: E402
from test_prey import _hunt_arena, _put_prey  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import animals as an  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import IN_HEAR, IN_SAWEAT  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.world import World  # noqa: E402


# ---------------------------------------------------------------- 해시(새 난수 없음)
def test_beat_bit_is_fixed_per_id_and_splits_about_half():
    ids = np.arange(1, 20001)
    b = sg.beat_bit(ids)
    assert set(np.unique(b)) == {0, 1}
    assert 0.48 < b.mean() < 0.52
    assert (sg.beat_bit(ids[::-1])[::-1] == b).all()        # 차례와 무관하게 번호만으로 정해진다
    assert 0.45 < (b[:-1] == b[1:]).mean() < 0.55           # 이웃한 번호끼리 쏠리지 않는다


def test_coin_is_half_and_changes_with_the_step():
    ids = np.arange(1, 20001)
    c0, c1 = sg.coin(ids, 100), sg.coin(ids, 101)
    assert c0.dtype == bool and 0.48 < c0.mean() < 0.52
    assert 0.45 < (c0 == c1).mean() < 0.55                   # 스텝이 바뀌면 다시 던진다
    assert (sg.coin(ids, 100) == c0).all()
    assert 0.45 < (c0 == (sg.beat_bit(ids) == 1)).mean() < 0.55   # 박자 비트와 따로 논다


def test_lag_bit_is_fixed_per_id_about_half_and_apart_from_the_beat_bit():
    ids = np.arange(1, 20001)
    g = sg.lag_bit(ids)
    assert g.dtype == bool and 0.48 < g.mean() < 0.52
    assert (sg.lag_bit(ids[::-1])[::-1] == g).all()
    assert 0.45 < (g == (sg.beat_bit(ids) == 1)).mean() < 0.55      # 박자 비트와 따로 논다
    assert 0.45 < (g == sg.coin(ids, 100)).mean() < 0.55


def test_lagged_picks_the_step_before_only_for_the_lagged():
    H, prev = np.array([0.5, 0.5, -0.2]), np.array([-0.3, 0.0, 0.9])
    assert list(sg.lagged(H, prev, np.array([False, True, True]))) == [0.5, 0.0, 0.9]


def test_ear_shift_is_a_quarter_to_three_quarters_of_the_world_on_each_axis():
    ids = np.arange(1, 5001)
    dx, dy = sg.ear_shift(ids, 512.0, 256.0)
    assert dx.min() >= 128.0 and dx.max() <= 384.0
    assert dy.min() >= 64.0 and dy.max() <= 192.0
    assert dx.std() > 50.0 and len(np.unique(np.round(dx, 3))) > 4000   # 개체마다 다른 자리
    assert abs(np.corrcoef(dx, dy)[0, 1]) < 0.05


def test_split_half_tags_the_living_half_and_half():
    alive = np.zeros(101, bool)
    alive[:80] = True
    tag = sg.split_half(np.random.default_rng(1), alive)
    assert (tag[~alive] == 0).all()
    assert (tag[alive] == sg.A).sum() == 40 and (tag[alive] == sg.B).sum() == 40
    assert (sg.split_half(np.random.default_rng(1), alive) == tag).all()


# ---------------------------------------------------------------- 손 규칙(합성)
def test_emit_is_plus_one_on_the_on_step_and_minus_one_otherwise():
    p = np.array([0, 1, 0, 1])
    assert list(sg.emit_value(10, p)) == [1.0, -1.0, 1.0, -1.0]
    assert list(sg.emit_value(11, p)) == [-1.0, 1.0, -1.0, 1.0]


def test_listen_fix_moves_the_beat_to_ring_one_step_after_a_heard_rise():
    t = 10                                                   # t에 오름을 들으면 t+1에 울린다: p = (t + 1) % 2 = 1
    p = np.array([0, 0, 0, 0, 1, 0])
    H = np.array([0.5, 0.05, -0.9, 0.5, 0.5, 0.5])
    awake = np.array([True, True, True, False, True, True])
    flip = np.array([True, True, True, True, True, False])
    p2, armed, fixed = sg.listen_fix(p, t, H, awake, flip, thr=0.1)
    assert list(p2) == [1, 0, 0, 0, 1, 0]                    # 문턱 아래 · 음의 값 · 자는 개체 · 동전 뒷면은 그대로
    assert list(armed) == [True, False, False, False, True, True]
    assert list(fixed) == [True, False, False, False, False, False]   # 이미 그 박자면 고침으로 안 센다
    assert list(sg.emit_value(t, p2[:1])) == [-1.0] and list(sg.emit_value(t + 1, p2[:1])) == [1.0]
    assert list(p) == [0, 0, 0, 0, 1, 0]                     # 받은 배열은 안 건드린다


def test_cue_fix_rings_on_the_very_step_of_the_event():
    t = 7
    p = np.array([0, 0, 1, 0])
    event = np.array([True, False, True, True])
    awake = np.array([True, True, True, False])
    p2, fixed = sg.cue_fix(p, t, event, awake)
    assert list(p2) == [1, 0, 1, 0]
    assert list(fixed) == [True, False, False, False]
    assert list(sg.emit_value(t, p2[:1])) == [1.0]


def test_season_index_follows_the_year():
    cfg = small("harsh2")
    assert (cfg.season_period, cfg.winter_len, cfg.autumn_len) == (4000, 1200, 800)
    assert [sg.season_of(cfg, t) for t in (0, 1999, 2000, 2799, 2800, 3999, 4000)] == [0, 0, 1, 1, 2, 2, 0]
    assert sg.season_of(small("stage3"), 3000) == 0          # 계절이 꺼진 세계는 늘 0


# ---------------------------------------------------------------- 박자 일치(합성)
def test_pair_agreement_counts_same_beat_pairs_within_each_prey():
    near = np.array([0, 0, 0, 0, 1, 1, -1, 1])
    on = np.array([1, 1, 1, 0, 1, 0, 1, 1], bool)
    mask = np.array([1, 1, 1, 1, 1, 1, 1, 0], bool)          # 마지막은 무리 밖
    same, tot = sg.pair_agreement(near, on, mask, 4)
    assert (same, tot) == (3 + 0, 6 + 1)                     # 사냥감 0: 켬 셋 · 끔 하나 → 같은 짝 3/6, 사냥감 1: 0/1
    assert sg.pair_agreement(near, on, np.zeros(8, bool), 4) == (0, 0)


def test_cross_agreement_counts_pairs_across_two_groups():
    near = np.array([0, 0, 0, 0, 1, 1])
    on = np.array([1, 0, 1, 1, 0, 0], bool)
    a = np.array([1, 1, 0, 0, 1, 0], bool)
    b = ~a
    same, tot = sg.cross_agreement(near, on, a, b, 2)
    assert (same, tot) == (2 + 1, 4 + 1)                     # 사냥감 0: A(켬 · 끔) × B(켬 · 켬) → 2/4, 사냥감 1: 끔 × 끔 1/1


# ---------------------------------------------------------------- 듣기(작은 세계)
def _social_world(steps=60, **kw) -> World:
    w = World(small("stage3", "ext", prey_enabled=True, **kw))
    w.run(steps)
    return w


def test_hear_matches_what_the_engine_feeds_the_brain_next_step():
    w = _social_world()
    s = w.s
    for ch in (0, 1):
        ids0, alive0 = s.ids.copy(), s.alive.copy()
        H, saw = sg.hear(w, ch)
        w.step()
        m = alive0 & s.alive & (s.ids == ids0)
        base = int(w.isp[st.I_STAGE_IN])
        eng = s.obs[:, base + IN_HEAR + 2 * ch] + s.obs[:, base + IN_HEAR + 2 * ch + 1]
        assert m.sum() > 50 and np.abs(eng[m]).max() > 0.0
        assert H[m] == pytest.approx(eng[m], abs=1e-6)
        assert saw[m] == pytest.approx(s.obs[m, base + IN_SAWEAT], abs=1e-6)


def test_hear_leaves_the_world_untouched():
    a, b = _social_world(), _social_world()
    n = a.s.x.shape[0]
    for _ in range(30):
        sg.hear(a, 0)
        sg.hear(a, 0, shift=(np.full(n, 100.0), np.full(n, 70.0)))
        a.step()
        b.step()
    assert a.state_hash() == b.state_hash()


def test_shifted_ears_hear_the_far_place_and_not_the_near_one():
    w = _hunt_arena(3, social_enabled=True)
    s, cfg = w.s, w.cfg
    i, near, far = np.flatnonzero(s.alive)
    s.x[i], s.y[i], s.heading[i] = 50.0, 50.0, 0.0
    s.x[near], s.y[near] = 55.0, 50.0                        # 곁에서 +1
    s.x[far], s.y[far] = 150.0, 120.0                        # 옮긴 자리(+100, +70) 곁에서 −1
    s.sig[:] = 0.0
    s.sig[near, 0], s.sig[far, 0] = 1.0, -1.0
    n = s.x.shape[0]
    own, _ = sg.hear(w, 0)
    moved, _ = sg.hear(w, 0, shift=(np.full(n, 97.0), np.full(n, 70.0)))
    assert own[i] == pytest.approx(np.tanh(1.0 - 5.0 / cfg.hear_range), abs=1e-6)
    assert moved[i] == pytest.approx(np.tanh(-(1.0 - 3.0 / cfg.hear_range)), abs=1e-6)
    wrap, _ = sg.hear(w, 0, shift=(np.full(n, 97.0 - cfg.world_w), np.full(n, 70.0 + cfg.world_h)))
    assert wrap[i] == pytest.approx(moved[i], abs=1e-6)      # 세계를 감아도 같은 자리


# ---------------------------------------------------------------- 손 신호가 엔진에 닿는가
def _gate_arena(n=8, arm="clock", **kw):
    """먹이 없는 세계에 사냥감 하나와 그 곁의 개체 n마리(반반 태그). (세계, 손)을 돌려준다."""
    w = _hunt_arena(n, social_enabled=True, sync_prey_enabled=True, sig_hand_enabled=(arm != "base"), **kw)
    s = w.s
    idx = np.flatnonzero(s.alive)
    s.ledger[k.L_INJECT] += float((3.0 - s.energy[idx]).sum())
    s.energy[idx] = 3.0                                      # e_max 아래(한 입이 들어갈 빈 자리) · 번식 문턱 아래
    _put_prey(w, 100.0, 100.0)
    for q, i in enumerate(idx):
        s.x[i], s.y[i] = 96.0 + q, 100.0
        s.tag[i] = sg.A if q % 2 == 0 else sg.B
    return w, sg.Hand(w, arm)


def _hold(w) -> None:
    """개체와 사냥감을 제자리에 붙여 둔다(스텝마다 조금씩 움직이므로)."""
    s = w.s
    idx = np.flatnonzero(s.alive)
    s.x[idx], s.y[idx] = 96.0 + np.arange(len(idx)), 100.0
    j = np.flatnonzero(s.an_alive)
    s.an_x[j], s.an_y[j] = 100.0, 100.0


def test_clock_arm_writes_the_clock_beat_for_a_and_the_hashed_beat_for_b():
    w, hand = _gate_arena()
    s, ch = w.s, w.cfg.sync_channel
    idx = np.flatnonzero(s.alive)
    a, b = idx[s.tag[idx] == sg.A], idx[s.tag[idx] == sg.B]
    hand.write()
    assert abs(s.hand_sig[b[0], ch]) == 1.0
    s.tag[b[0]] = 0                                          # 태그 없는 개체(다시 뿌려진 것)는 뇌 그대로 — 낡은 값도 덮는다
    for _ in range(4):
        t = w.step_no
        hand.write()
        assert np.isnan(s.hand_sig[b[0], ch]) and np.isnan(s.hand_sig[~s.alive, ch]).all()
        assert np.isnan(s.hand_sig[:, 1 - ch]).all()         # 다른 채널은 안 건드린다
        w.step()
        assert list(s.sig[a, ch]) == list(sg.emit_value(t, np.zeros(len(a), int)))
        assert list(s.sig[b[1:], ch]) == list(sg.emit_value(t, sg.beat_bit(s.ids[b[1:]])))
        assert abs(s.sig[b[0], ch]) != 1.0
    assert s.sync_pulse[a].sum() in (0, len(a))              # A는 모두 같은 스텝에 울린다


def test_hand_is_rejected_when_the_engine_hook_is_off():
    w = _hunt_arena(2, social_enabled=True, sync_prey_enabled=True)
    with pytest.raises(ValueError):
        sg.Hand(w, "clock")
    sg.Hand(w, "base").write()                               # 바탕 팔은 아무것도 안 적는다
    assert np.isnan(w.s.hand_sig).all()


def test_listen_arm_brings_two_neighbours_onto_one_beat_but_shifted_ears_do_not():
    for arm, agree in (("listen", True), ("listen-far", False)):
        w, hand = _gate_arena(2, arm)
        s = w.s
        idx = np.flatnonzero(s.alive)
        s.tag[idx] = sg.A
        hand.write()                                         # 박자 칸을 번호 해시로 채운다
        hand.p[idx] = [0, 1]                                 # 엇박에서 시작
        for _ in range(60):
            s.x[idx], s.y[idx] = [98.0, 101.0], 100.0        # 곁에 붙여 둔다(먼 자리에는 아무도 없다)
            hand.write()
            w.step()
        assert (hand.p[idx[0]] == hand.p[idx[1]]) == agree
        assert (hand.stats["fixes"] > 0) == agree
        assert hand.stats["armed"] > 0 if agree else hand.stats["armed"] == 0


def test_lag_arm_turns_the_beat_of_the_lagged_half_upside_down():
    """제자리 · 늦춤 반반 대조: 늦게 듣는 A는 곁의 고정 박자(B)와 엇박으로, 제때 듣는 A는 같은 박자로 굳는다."""
    for late in (False, True):
        w, hand = _gate_arena(2, "listen-lag")
        s = w.s
        a, b = np.flatnonzero(s.alive)
        s.tag[a], s.tag[b] = sg.A, sg.B
        hand.write()
        hand.lag[a] = late
        pb = int(hand.p[b])
        hand.p[a] = pb if late else 1 - pb                   # 굳을 곳의 반대에서 시작
        for _ in range(60):
            s.x[[a, b]], s.y[[a, b]] = [98.0, 101.0], 100.0
            hand.write()
            w.step()
        assert hand.p[b] == pb                               # B는 고정
        assert (hand.p[a] == pb) == (not late)
        assert hand.stats["armed"] > 10 and hand.stats["fixes"] >= 1


def test_lag_arm_forgets_what_the_slot_heard_when_its_owner_changes():
    w, hand = _gate_arena(2, "listen-lag")
    s = w.s
    a, b = np.flatnonzero(s.alive)
    s.tag[[a, b]] = sg.A
    for _ in range(12):
        s.x[[a, b]], s.y[[a, b]] = [98.0, 101.0], 100.0
        hand.write()
        w.step()
        if hand.h_prev[a] > sg.THR:
            break
    assert hand.h_prev[a] > sg.THR                           # 앞 주인이 문턱을 넘는 값을 들어 두었다
    top = int(s.ids.max())
    s.ids[a] = next(i for i in range(top + 1, top + 80) if sg.lag_bit(np.array([i]))[0])   # 늦게 듣는 새 주인
    s.sig[:] = 0.0                                           # 이번 스텝에 들리는 것은 없다
    hand.lag[b] = False
    armed0 = hand.stats["armed"]
    hand.write()
    assert hand.lag[a]                                       # 늦춤 비트는 새 번호로 다시
    assert hand.stats["armed"] == armed0                     # 앞 주인이 들은 값으로 걸리지 않는다


def test_ring_count_counts_other_ringers_within_reach_across_the_edge():
    x, y = np.array([1.0, 255.0, 30.0, 1.0, 2.0]), np.array([5.0, 5.0, 5.0, 5.0, 5.0])
    listeners = np.array([True, False, False, True, False])
    ringers = np.array([True, True, True, False, True])
    tot, n = sg.ring_count(x, y, 256.0, 256.0, listeners, ringers, 24.0)
    assert n == 2
    assert tot == 2 + 3        # 0번: 1번(세계를 감아 2 떨어짐) · 4번 — 저 자신은 안 센다 / 3번: 0 · 1 · 4번


def test_tally_splits_a_pairs_by_the_lag_bit(tmp_path):
    w, hand = _gate_arena(7, "listen")                       # 홀수라 두 비트의 인원이 다르다
    s = w.s
    idx = np.flatnonzero(s.alive)
    s.tag[idx] = sg.A
    n1 = int(sg.lag_bit(s.ids[idx]).sum())
    assert 0 < n1 < 7
    tally = sg.Tally(w)
    for _ in range(12):
        _hold(w)
        hand.write()
        w.step()
        tally.update()
    assert tally.lag_tot.sum() == tally.pair_tot[sg.A] == 12 * 21   # 같은 비트 짝 + 다른 비트 짝 = A끼리 모든 짝
    assert tally.lag_same.sum() == tally.pair_same[sg.A]
    assert tally.lag_tot[1] == 12 * n1 * (7 - n1)            # 다른 비트 짝


def test_arms_without_lag_never_use_the_step_before():
    w, hand = _gate_arena(2, "listen")
    assert not sg.ARMS["listen"].get("lag") and not sg.ARMS["listen-far"].get("lag")
    assert sg.ARMS["listen-lag"]["lag"] and sg.ARMS["listen-lag"]["ear"] == "own"
    hand.write()
    assert not hand.lag.any()


def test_listen_perm_arm_shuffles_what_is_heard_but_not_the_pulse_record():
    w, hand = _gate_arena(8, "listen-perm")
    s, ch = w.s, w.cfg.sync_channel
    idx = np.flatnonzero(s.alive)
    for _ in range(6):
        hand.write()
        w.step()
    own = s.own_sig[idx, ch].copy()
    hand.write()
    assert sorted(s.sig[idx, ch]) == sorted(own)             # 섞기는 값의 모음을 지킨다
    assert (s.own_sig[idx, ch] == own).all()                 # 울림 판정이 읽는 칸은 그대로
    moved = []
    for _ in range(6):
        w.step()
        hand.write()
        moved.append(tuple(s.sig[idx, ch]) != tuple(s.own_sig[idx, ch]))
    assert any(moved)                                        # 실제로 뒤바뀐다


def test_cue_arm_locks_onto_the_step_a_neighbour_is_seen_eating():
    w, hand = _gate_arena(4, "cue")
    s = w.s
    idx = np.flatnonzero(s.alive)
    s.tag[idx] = sg.A
    hand.write()
    hand.p[idx] = [0, 1, 0, 1]
    s.ate[:] = 0.0
    w.step()
    s.ate[:] = 0.0
    s.ate[idx[0]] = 1.0                                      # 첫째가 방금 먹었다: 본 셋과 먹은 저 모두 이번 스텝에 울리게
    t = w.step_no
    hand.write()
    assert list(hand.p[idx]) == [t % 2] * 4
    assert hand.stats["fixes"] == 2
    hand.write()                                             # 같은 끼니가 이어지면 사건이 아니다(0 → 양만)
    assert hand.stats["events"] == 4


# ---------------------------------------------------------------- 셈
def test_tally_attributes_bites_and_meals_to_the_groups():
    w, hand = _gate_arena(8, "clock", sync_bite=0.01)
    s = w.s
    tally = sg.Tally(w)
    take0 = float(s.sync_tot[an.ST_TAKE])
    for _ in range(40):
        _hold(w)
        hand.write()
        w.step()
        tally.update(count=True)
    assert tally.bite.sum() == pytest.approx(float(s.sync_tot[an.ST_TAKE]) - take0, rel=1e-9)
    assert tally.bite.sum() > 0.0 and tally.bite_unmatched == 0.0
    assert tally.astep.sum() == 40 * 8 and tally.astep_f.sum() == 40 * 8
    assert tally.pair_same[sg.A] == tally.pair_tot[sg.A] > 0       # 시계 팔의 A끼리는 늘 같은 박자
    assert tally.world_same[sg.A] == tally.world_tot[sg.A] == 40 * 6     # 곁과 무관하게 온 세계의 깬 A 짝(넷 → 여섯 짝)
    assert tally.world_tot[sg.B] == 40 * 6 and tally.world_same[sg.B] <= tally.world_tot[sg.B]
    assert tally.near.sum() == 40 * 8
    assert rel_residual(w) < 1e-9


def test_tally_does_not_count_during_the_burn_but_keeps_its_memory():
    w, hand = _gate_arena(8, "clock", sync_bite=0.01)
    tally = sg.Tally(w)
    for i in range(20):
        _hold(w)
        hand.write()
        w.step()
        tally.update(count=i >= 10)
    assert tally.astep.sum() == 10 * 8
    assert tally.steps == 10


def test_rep_values_give_d_and_the_bite_gap():
    t = dict(astep_f=[0.0, 1000.0, 1000.0], meal_f=[0.0, 100.0, 100.0], bite_f=[0.0, 12.0, 6.0],
             astep=[0.0, 2000.0, 2000.0], meal=[0.0, 200.0, 200.0], bite=[0.0, 20.0, 10.0])
    v = sg.rep_values(t)
    assert v["D"] == pytest.approx(112.0 / 106.0 - 1.0)
    assert v["D_all"] == pytest.approx(220.0 / 210.0 - 1.0)
    assert v["d"] == pytest.approx((0.012 - 0.006) / 0.1)
    assert v["bite_share"] == pytest.approx(30.0 / 400.0)
    assert sg.rep_values(dict(t, astep_f=[0.0, 0.0, 1000.0]))["D"] is None


def test_base_arm_runs_the_world_exactly_like_a_plain_run(tmp_path):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(300)
    p = ckpt.save(w, tmp_path)
    r = sg.run_rep(p, 0, "base", seed=9500, burn=20, steps=80)
    plain, _ = ckpt.load(p, ckpt.read_config(p).with_overrides(["sync_prey_enabled=true"]))
    plain.s.tag[:] = sg.split_half(np.random.default_rng(9500), plain.s.alive)
    plain.run(100)
    assert r["state_hash"] == plain.state_hash()
    assert r["arm"] == "base" and r["steps"] == 80 and r["start_step"] == 300
    assert r["ledger_rel"] < 1e-7


def test_run_rep_reports_the_gate_readings(tmp_path):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(300)
    p = ckpt.save(w, tmp_path)
    r = sg.run_rep(p, 1, "clock-f75", seed=9500, burn=20, steps=120)
    assert r["seed"] == 9501 and r["shape"] == "f75"
    assert r["pop0"][sg.A] == r["pop0"][sg.B] > 10
    for key in ("D", "D_all", "d", "M_A", "M_B", "M_AB", "M_A_world", "M_B_world", "bite_share", "season", "pulse_rate", "near_share",
                "room_cut_share", "body_cut_step_share", "prey_n_mean", "prey_n_min", "prey_body_mean",
                "founder_surv", "a_share_end", "hand", "ledger_rel", "take_engine"):
        assert key in r, key
    assert r["pulse_rate"][sg.A] == pytest.approx(0.5, abs=0.06)     # 두 스텝에 한 번(잠에서 깰 때만 어긋난다)
    assert r["pulse_rate"][sg.B] == pytest.approx(0.5, abs=0.06)
    if r["pairs_A"] > 0:
        assert r["M_A"] == 1.0
    assert set(r["season"]) == {"rest", "autumn", "winter"}
    assert r["ledger_rel"] < 1e-7


def test_run_rep_refuses_a_world_that_already_has_tags(tmp_path):
    w = World(small("harsh", "stage4", "ext", prey_enabled=True))
    w.run(50)
    w.s.tag[w.s.alive] = 1
    p = ckpt.save(w, tmp_path)
    with pytest.raises(ValueError):
        sg.run_rep(p, 0, "base", burn=1, steps=2)


# ---------------------------------------------------------------- 판정(합성)
def _ms(mean, sd, n=6):
    return {"mean": mean, "sd": sd, "n": n, "split": abs(mean) > 2 * sd, "pos": n if mean > 0 else 0}


def _arm(D=(0.05, 0.01), d=(0.05, 0.01), M=(1.0, 0.0), n=6, **kw):
    out = {"n": n, "D": _ms(*D, n), "d": _ms(*d, n), "M_A": {"mean": M[0], "sd": M[1], "n": n},
           "M_A_off": _ms(M[0] - 0.5, M[1], n), "armed": {"mean": 1000.0}, "fixes": {"mean": 5.0}, "bite_share": {"mean": 0.001},
           "ring_n": {"mean": 6.0}, "M_A_world": {"mean": 0.5},
           "prey_n_min": {"mean": 4.0}, "ledger_rel": {"mean": 1e-8}, "n_prey": 4}
    out.update(kw)
    return out


def _lag(M=(0.50, 0.01), same=(0.78, 0.03), cross=(0.24, 0.03), **kw):
    """제자리 · 늦춤 반반 팔: 섞은 M · 같은 비트 M · 다른 비트 M."""
    return _arm(M=M, M_A_same={"mean": same[0], "sd": same[1]}, M_A_same_off=_ms(same[0] - 0.5, same[1]),
                M_A_cross={"mean": cross[0], "sd": cross[1]}, M_A_cross_off=_ms(cross[0] - 0.5, cross[1]), **kw)


def _all(**over):
    arms = {"base": _arm(), "clock": _arm(), "listen": _arm(M=(0.85, 0.02)), "listen-far": _arm(M=(0.50, 0.01)),
            "listen-lag": _lag(), "listen-perm": _arm(M=(0.50, 0.01)), "cue": _arm(M=(0.80, 0.02))}
    arms.update(over)
    return arms


def test_verdict_passes_when_value_hearing_and_the_negative_control_all_stand():
    v = sg.verdict(_all())
    assert v["base"] == "맞음" and v["pair1"] == "선다" and v["pair2"] == "박자가 듣기로 맞고 값도 선다"
    assert v["control"] == "내려옴 — 지문까지 섬" and v["perm"] == "지금 섞기 그대로"
    assert v["pair3"] == "공통 단서로 박자를 거는 길이 있다"
    assert v["word"] == "통과"


def test_verdict_beat_only_when_agreement_stands_but_intake_does_not():
    v = sg.verdict(_all(listen=_arm(D=(0.01, 0.02), M=(0.85, 0.02))))
    assert v["pair2"] == "들어서 맞추나 값은 B와 못 가른다" and v["word"] == "박자만 통과"


def test_verdict_not_reached_when_agreement_stays_at_chance():
    v = sg.verdict(_all(listen=_arm(M=(0.52, 0.02))))
    assert v["pair2"] == "들어서는 못 닿음" and v["word"] == "들어서는 못 닿음"
    v = sg.verdict(_all(listen=_arm(M=(0.62, 0.08))))        # 0.60은 넘지만 0.5에서 못 가름
    assert v["word"] == "들어서는 못 닿음"


def test_verdict_not_hearing_when_the_lag_arm_stays_up():
    v = sg.verdict(_all(**{"listen-lag": _lag(M=(0.70, 0.02))}))
    assert v["control"] == "안 내려옴" and v["word"] == "듣기가 아님"


def test_verdict_wants_the_fingerprint_before_it_counts_the_control():
    for same, cross in (((0.55, 0.02), (0.24, 0.03)),        # 같은 비트가 0.60에 못 미침
                        ((0.78, 0.03), (0.48, 0.01)),        # 다른 비트가 0.45보다 높음
                        ((0.78, 0.20), (0.24, 0.03)),        # 같은 비트가 0.5에서 못 가름
                        ((0.78, 0.03), (0.40, 0.08))):       # 다른 비트가 0.5에서 못 가름
        v = sg.verdict(_all(**{"listen-lag": _lag(same=same, cross=cross)}))
        assert v["control"] == "내려옴, 지문 없음" and v["word"] == "음성 대조 지문 없음"


def test_verdict_voids_the_control_when_far_fewer_neighbours_ring_around_it():
    v = sg.verdict(_all(**{"listen-lag": _lag(ring_n={"mean": 2.9})}))
    assert v["control"] == "무효 — 곁에서 울린 개체 수가 짝 2의 절반 아래"
    assert v["word"] == "음성 대조 무효"
    v = sg.verdict(_all(**{"listen-lag": _lag(armed={"mean": 300.0})}))   # 걸림이 준 것은 무효가 아니다(서술)
    assert v["word"] == "통과"


def test_verdict_shifted_ears_are_a_description_and_never_change_the_word():
    v = sg.verdict(_all(**{"listen-far": _arm(M=(0.70, 0.02))}))
    assert v["word"] == "통과" and "지역마다" in v["far"]
    v = sg.verdict(_all(listen=_arm(M=(0.85, 0.02), M_A_world={"mean": 0.81})))
    assert v["word"] == "통과" and "온 세계로 모임" in v["far"]
    arms = _all()
    del arms["listen-far"]
    v = sg.verdict(arms)
    assert v["word"] == "통과" and v["far"] is None
    del arms["listen-lag"]
    assert sg.verdict(arms)["word"] == "미완 — 팔 없음: listen-lag"


def test_verdict_pair1_asks_for_six_more_then_calls_the_tool_broken():
    weak = _arm(D=(0.03, 0.02), d=(0.05, 0.01))              # d는 서고 D는 양이나 2 sd에 못 미침
    v = sg.verdict(_all(clock=weak))
    assert v["pair1"] == "판 여섯 더" and v["word"] == "판 여섯 더(짝 1)"
    assert v["pair2"] is None                                # 짝 1이 선 뒤에만 읽는다
    v = sg.verdict(_all(clock=dict(weak, n=12)))
    assert v["pair1"] == "도구 깨짐 — 값은 가나 섭취의 흩어짐에 묻힌다" and v["word"] == "도구 깨짐"
    v = sg.verdict(_all(clock=_arm(D=(0.03, 0.02), d=(0.01, 0.01))))
    assert v["pair1"] == "도구 깨짐 — 값이 안 간다" and v["word"] == "도구 깨짐"
    v = sg.verdict(_all(clock=_arm(D=(0.015, 0.002), d=(0.05, 0.01))))   # D가 갈리나 +2% 아래: 더할 조건이 아니다
    assert v["pair1"] == "도구 깨짐 — 값은 가나 섭취의 흩어짐에 묻힌다"
    assert "2%" in v["notes"][0]


def test_verdict_flags_a_base_arm_outside_the_expected_bite_share():
    v = sg.verdict(_all(base=_arm(bite_share={"mean": 0.004})))
    assert v["base"].startswith("벗어남")
    v = sg.verdict(_all(base=_arm(prey_n_min={"mean": 3.5})))
    assert v["base"].startswith("벗어남")


def test_verdict_perm_and_cue_descriptions():
    v = sg.verdict(_all(**{"listen-perm": _arm(M=(0.66, 0.02)), "cue": _arm(M=(0.55, 0.02))}))
    assert v["perm"] == "소리 마당을 섞는 대조는 '들어서'를 거짓으로 기각할 수 있다 — 갈래의 섞기를 귀 옮김 꼴로"
    assert v["pair3"] == "이 단서로는 안 선다"
    assert v["word"] == "통과"                               # 서술 팔은 닫는 낱말을 안 바꾼다


def test_summarize_reads_the_reps_into_means_and_splits():
    reps = [{"D": 0.04 + 0.01 * i, "d": 0.05, "M_A": 0.8, "M_B": 0.5, "M_AB": 0.5, "D_all": 0.03, "bite_share": 0.001,
             "prey_n_min": 4, "ledger_rel": 1e-8, "n_prey": 4, "hand": {"fixes": 10 * i, "armed": 5, "events": 0},
             "season": {"rest": {"D": 0.01, "d": 0.02}, "autumn": {"D": None, "d": 0.03},
                        "winter": {"D": 0.05, "d": 0.06}}} for i in range(6)]
    sm = sg.summarize(reps)
    assert sm["n"] == 6 and sm["D"]["mean"] == pytest.approx(0.065) and sm["D"]["split"]
    assert sm["M_A_off"]["mean"] == pytest.approx(0.3)
    assert sm["fixes"]["mean"] == pytest.approx(25.0)
    assert sm["season"]["winter"]["d"]["mean"] == pytest.approx(0.06)
    assert sm["season"]["autumn"]["D"]["n"] == 0
