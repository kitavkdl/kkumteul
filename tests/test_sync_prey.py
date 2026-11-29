"""때 맞춤이 값을 하는 자리(sync_prey_enabled)와 손 신호 칸(sig_hand_enabled)의 시험.

설계: docs/superpowers/specs/2026-11-29-sync-prey-design.md. 꺼진 세계의 해시는 test_stages·test_prey의 박아 둔 해시가 지킨다.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_prey import _hunt_arena, _meat_e, _n_prey, _put_prey  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import animals as an  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_SIG0  # noqa: E402
from kkumteul.world import World  # noqa: E402


def _arena(n, energy=2.0, **kw) -> World:
    """먹이도 유입도 없고 사냥감이 저절로 나지 않는 세계에 개체 n마리(에너지는 e_max 아래 energy). 옵션은 켜 둔다."""
    w = _hunt_arena(n, social_enabled=True, sync_prey_enabled=True, **kw)
    s = w.s
    a = s.alive
    s.ledger[k.L_INJECT] += float((energy - s.energy[a]).sum())
    s.energy[a] = energy
    return w


def _near(w, idx, x, y, pulse) -> None:
    """idx 개체들을 (x, y)의 곁(거리 1~4)에 놓고 이번 스텝의 울림 표시를 pulse대로 둔다."""
    s = w.s
    for q, i in enumerate(idx):
        s.x[i] = (x + 1.0 + 0.5 * q) % w.cfg.world_w
        s.y[i] = y
        s.sync_pulse[i] = pulse[q]


def _set_body(w, j, body) -> None:
    s = w.s
    s.ledger[k.L_SPAWN] -= s.an_energy[j] - body
    s.an_energy[j] = body


def test_sync_config_is_checked():
    with pytest.raises(ValueError):
        small("ext", prey_enabled=True, sync_prey_enabled=True)          # 사회 장치가 꺼져 있다(신호가 기록되지 않는다)
    with pytest.raises(ValueError):
        small("stage3", "ext", sync_prey_enabled=True)                   # 사냥감이 없다
    for bad in (dict(sync_channel=2), dict(sync_range=0.0), dict(sync_bite=-0.1), dict(sync_floor=1.5),
                dict(sync_shape="x")):
        with pytest.raises(ValueError):
            small("stage3", "ext", prey_enabled=True, sync_prey_enabled=True, **bad)
    cfg = small("stage3", "ext", prey_enabled=True, sync_prey_enabled=True)
    assert (cfg.sync_channel, cfg.sync_range, cfg.sync_bite, cfg.sync_shape, cfg.sync_floor) == (0, 16.0, 0.15, "lin", 0.0)


def test_lin_value_is_the_share_of_others_pulsing_together():
    w = _arena(4)
    s, cfg = w.s, w.cfg
    j = _put_prey(w, 100.0, 100.0)
    idx = np.flatnonzero(s.alive)
    _near(w, idx[:3], 100.0, 100.0, [1, 1, 0])
    s.x[idx[3]], s.y[idx[3]] = 200.0, 200.0
    s.sync_pulse[idx[3]] = 1                                # 곁 밖에서 울린 것은 값이 없다
    e0, eaten0 = s.energy[idx].copy(), s.eaten[idx].copy()
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    g = cfg.sync_bite * (2 - 1) / (3 - 1)
    assert s.energy[idx] - e0 == pytest.approx([g, g, 0.0, 0.0], abs=1e-12)
    assert s.an_energy[j] == pytest.approx(_meat_e(cfg) - 2 * g, rel=1e-12)
    assert (s.eaten[idx] == eaten0).all()                   # 끼니 누적에는 안 더한다
    assert s.sync_take[idx] == pytest.approx([g, g, 0.0, 0.0], abs=1e-12)
    assert s.sync_want[idx] == pytest.approx([g, g, 0.0, 0.0], abs=1e-12)
    assert list(s.sync_take_id[idx]) == [s.ids[idx[0]], s.ids[idx[1]], -1, -1]
    assert s.counters[k.C_SYNC_BITES] == 2
    assert s.sync_tot[an.ST_TAKE] == pytest.approx(2 * g, rel=1e-12)
    assert rel_residual(w) < 1e-9


def test_sleeping_agent_counts_in_the_headcount():
    w = _arena(3)
    s, cfg = w.s, w.cfg
    _put_prey(w, 100.0, 100.0)
    idx = np.flatnonzero(s.alive)
    _near(w, idx, 100.0, 100.0, [1, 1, 0])
    s.asleep[idx[2]] = 1.0                                  # 자는 개체도 곁 인원에 든다(빠지면 값이 1/2가 아니라 1)
    e0 = s.energy[idx].copy()
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    g = cfg.sync_bite * (2 - 1) / (3 - 1)
    assert s.energy[idx] - e0 == pytest.approx([g, g, 0.0], abs=1e-12)


@pytest.mark.parametrize("floor, share", [(0.0, 0.0), (0.2, 0.2)])
def test_lone_pulse_gets_only_the_floor(floor, share):
    w = _arena(2, sync_floor=floor)
    s, cfg = w.s, w.cfg
    _put_prey(w, 100.0, 100.0)
    idx = np.flatnonzero(s.alive)
    _near(w, idx, 100.0, 100.0, [1, 0])
    e0 = s.energy[idx].copy()
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    assert s.energy[idx] - e0 == pytest.approx([cfg.sync_bite * share, 0.0], abs=1e-12)
    assert s.counters[k.C_SYNC_BITES] == (1 if share > 0 else 0)


@pytest.mark.parametrize("shape, pulse, value", [
    ("lin", [1, 1, 1, 0], 2 / 3), ("lin", [1, 1, 0, 0], 1 / 3),
    ("f75", [1, 1, 1, 0], 1.0), ("f75", [1, 1, 0, 0], 0.0),
    ("s50", [1, 1, 1, 0], 0.5), ("s50", [1, 1, 0, 0], 0.0),
])
def test_value_shapes(shape, pulse, value):
    w = _arena(4, sync_shape=shape)
    s, cfg = w.s, w.cfg
    _put_prey(w, 100.0, 100.0)
    idx = np.flatnonzero(s.alive)
    _near(w, idx, 100.0, 100.0, pulse)
    e0 = s.energy[idx].copy()
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    assert s.energy[idx] - e0 == pytest.approx(cfg.sync_bite * value * np.array(pulse), abs=1e-12)


def test_agent_belongs_to_the_nearest_prey_within_range_across_the_wrap():
    w = _arena(6)
    s, cfg = w.s, w.cfg
    ja = _put_prey(w, 2.0, 100.0)
    jb = _put_prey(w, 14.0, 100.0)
    idx = np.flatnonzero(s.alive)
    xs = [cfg.world_w - 2.0, 9.0, 10.0, 14.0 + cfg.sync_range + 0.5, 150.0, 151.0]   # 첫째만 ja 곁(감긴 거리 4), 둘은 jb 곁
    for i, x in zip(idx, xs):
        s.x[i], s.y[i] = x, 100.0
        s.sync_pulse[i] = 1
    s.sync_pulse[idx[3]] = 0            # 거리 밖의 안 울린 개체: 곁 인원에 안 든다(들면 jb 곁의 값이 1/2로 준다)
    e0 = s.energy[idx].copy()
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    b = cfg.sync_bite
    assert s.energy[idx] - e0 == pytest.approx([0.0, b, b, 0.0, 0.0, 0.0], abs=1e-12)
    assert s.an_energy[ja] == _meat_e(cfg) and s.an_energy[jb] == pytest.approx(_meat_e(cfg) - 2 * b, rel=1e-12)
    assert list(s.sync_near[idx[:4]]) == [ja, jb, jb, -1]


def test_bite_respects_room_and_shrinks_all_alike_when_the_body_is_short():
    w = _arena(3, sync_bite=1.0)
    s, cfg = w.s, w.cfg
    j = _put_prey(w, 100.0, 100.0)
    idx = np.flatnonzero(s.alive)
    _near(w, idx, 100.0, 100.0, [1, 1, 1])                  # 셋 다 울림: 값 1씩, 바라는 양 1.0씩
    s.ledger[k.L_INJECT] += cfg.e_max - 0.1 - s.energy[idx[0]]
    s.energy[idx[0]] = cfg.e_max - 0.1                      # 첫째의 빈 자리는 0.1
    _set_body(w, j, 0.6)                                    # 몸에는 0.6뿐: 요구 합 2.1을 같은 비율로 줄인다
    e0 = s.energy[idx].copy()
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    got = np.array([0.1, 1.0, 1.0]) * (0.6 / 2.1)
    assert s.energy[idx] - e0 == pytest.approx(got, abs=1e-12)
    assert s.an_energy[j] == pytest.approx(0.0, abs=1e-12) and s.an_energy[j] >= 0.0
    assert s.an_alive[j] and s.an_hp[j] == cfg.prey_hp      # 울림은 체력을 안 건드린다
    assert s.sync_want[idx] == pytest.approx([1.0, 1.0, 1.0])
    tot = s.sync_tot
    assert tot[an.ST_WANT] == pytest.approx(3.0) and tot[an.ST_ROOM_CUT] == pytest.approx(0.9)
    assert tot[an.ST_BODY_CUT] == pytest.approx(1.5) and tot[an.ST_TAKE] == pytest.approx(0.6)
    assert rel_residual(w) < 1e-9


def test_body_refills_from_the_prey_share_in_proportion_but_a_missing_prey_comes_first():
    w = _arena(1)
    s, cfg = w.s, w.cfg
    ja, jb = _put_prey(w, 50.0, 50.0), _put_prey(w, 150.0, 150.0)
    full = _meat_e(cfg)
    _set_body(w, ja, full - 1.0)
    _set_body(w, jb, full - 3.0)
    w.ia[an.AI_N_PREY] = 3                                  # 상한 셋에 둘만 산다: 새로 낳을 몫을 지킨다
    s.budget[2] = 2.0
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    assert s.budget[2] == 2.0 and s.an_energy[ja] == full - 1.0
    w.ia[an.AI_N_PREY] = 2                                  # 다 살아 있다: 모자란 만큼의 비율대로 나눠 채운다
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    assert s.an_energy[ja] == pytest.approx(full - 0.5, rel=1e-12)
    assert s.an_energy[jb] == pytest.approx(full - 1.5, rel=1e-12)
    assert s.budget[2] == pytest.approx(0.0, abs=1e-12)
    assert rel_residual(w) < 1e-9
    s.budget[2] = 10.0                                      # 넉넉하면 상한까지만
    an.sync_prey(w.step_no, s, w.fa, w.ia)
    assert s.an_energy[ja] == pytest.approx(full) and s.an_energy[jb] == pytest.approx(full)
    assert s.budget[2] == pytest.approx(8.0, rel=1e-12)
    assert rel_residual(w) < 1e-9


def test_pulse_reads_own_last_signal_not_the_heard_array():
    w = _arena(3)
    s, ch = w.s, w.cfg.sync_channel
    idx = np.flatnonzero(s.alive)

    def emit(vals):
        s.act[idx] = 0.0
        s.act[idx, ACT_SIG0 + ch] = vals
        st.after_think(s, w.fs, w.isp)
        return list(s.sync_pulse[idx])

    assert emit([-1.0, 1.0, 1.0]) == [0, 1, 1]              # 지난 신호 0 → 양: 울림
    s.sig[idx, ch] = [1.0, -1.0, -1.0]                      # 도구가 들을 값을 섞어도
    assert emit([1.0, 1.0, 1.0]) == [1, 0, 0]               # 울림은 제가 낸 값으로 판정한다
    s.ids[idx[2]] += 1000                                   # 자리의 개체가 바뀌면 지난 신호는 0으로 본다
    assert emit([1.0, 1.0, 1.0]) == [0, 0, 1]
    assert rel_residual(w) < 1e-9


def test_hand_signal_overrides_the_output_before_it_is_recorded():
    w = _arena(3, sig_hand_enabled=True)
    s, cfg = w.s, w.cfg
    ch = cfg.sync_channel
    idx = np.flatnonzero(s.alive)
    assert np.isnan(s.hand_sig).all()                       # 빈 칸(NaN)은 뇌 출력 그대로
    s.act[idx] = 0.0
    s.act[idx, ACT_SIG0 + ch] = 0.5
    s.hand_sig[idx[0], ch] = -1.0
    s.hand_sig[idx[2], ch] = 1.0
    s.asleep[idx[2]] = 1.0                                  # 자는 개체는 안 덮어쓴다
    e0 = s.energy[idx].copy()
    st.after_think(s, w.fs, w.isp)
    assert list(s.sig[idx, ch]) == [-1.0, 0.5, 0.5]
    assert s.act[idx[0], ACT_SIG0 + ch] == -1.0
    assert e0 - s.energy[idx] == pytest.approx(cfg.signal_cost * np.array([1.0, 0.5, 0.5]), rel=1e-6)   # 비용도 손 값으로
    assert list(s.sync_pulse[idx]) == [0, 1, 1]

    off = _arena(1)
    i = int(np.flatnonzero(off.s.alive)[0])
    off.s.act[i] = 0.0
    off.s.hand_sig[i, ch] = 1.0                             # 고리가 꺼져 있으면 칸을 안 읽는다
    st.after_think(off.s, off.fs, off.isp)
    assert off.s.sig[i, ch] == 0.0


def test_hand_signal_leaves_the_empty_channel_to_the_brain():
    w = _arena(2, sig_hand_enabled=True)
    s = w.s
    idx = np.flatnonzero(s.alive)
    s.act[idx] = 0.0
    s.act[idx, ACT_SIG0] = 0.5
    s.act[idx, ACT_SIG0 + 1] = 0.25
    s.hand_sig[idx[0], 0] = -1.0                            # 첫째는 0번 채널만, 둘째는 1번 채널만 손 값
    s.hand_sig[idx[1], 1] = 1.0
    st.after_think(s, w.fs, w.isp)
    assert list(s.sig[idx[0]]) == [-1.0, 0.25]              # NaN인 채널은 뇌 출력 그대로
    assert list(s.sig[idx[1]]) == [0.5, 1.0]


def test_hand_signal_world_with_nothing_written_matches_the_off_world():
    kw = dict(prey_enabled=True)
    a = World(small("harsh", "stage4", "ext", **kw))
    b = World(small("harsh", "stage4", "ext", sig_hand_enabled=True, **kw))
    a.run(300)
    b.run(300)
    assert np.isnan(b.s.hand_sig).all()
    assert a.state_hash() == b.state_hash()


def test_loaded_world_takes_own_signal_from_the_saved_signal(tmp_path):
    w = World(small("stage3", "ext", prey_enabled=True, sync_prey_enabled=True, sync_floor=1.0))
    w.run(400)                                              # 사냥감이 나고 곁에서 울림이 날 만큼
    w2, _ = ckpt.load(ckpt.save(w, tmp_path))
    a = w2.s.alive
    assert (w2.s.own_sig[a] == w2.s.sig[a]).all() and (w2.s.own_sig_id[a] == w2.s.ids[a]).all()
    w.run(200)
    w2.run(200)
    assert w.s.counters[k.C_SYNC_BITES] > 0
    assert w.state_hash() == w2.state_hash()                # 이어 돌려도 울림 판정이 같다


def test_sync_world_ledger_closes_and_prey_come_back():
    w = World(small("harsh", "stage4", "ext", prey_enabled=True, sync_prey_enabled=True, sync_floor=1.0,
                    sync_bite=0.5, prey_life=300))
    w.run(1400)
    w.check_sane()
    s = w.s
    assert s.counters[k.C_SYNC_BITES] > 0 and s.sync_tot[an.ST_TAKE] > 0.0
    assert _n_prey(s) >= 1                                  # 채우기가 낳을 몫을 비워 사냥감이 다시 못 나는 일이 없다
    assert rel_residual(w) < 1e-9
    out = w.summary()
    assert out["sync_bites"] == int(s.counters[k.C_SYNC_BITES])
    assert out["sync_take"] == pytest.approx(float(s.sync_tot[an.ST_TAKE]))


def test_sync_world_with_zero_bite_matches_the_off_world():
    kw = dict(prey_enabled=True)
    a = World(small("harsh", "stage4", "ext", **kw))
    b = World(small("harsh", "stage4", "ext", sync_prey_enabled=True, sync_bite=0.0, **kw))
    a.run(300)
    b.run(300)
    assert a.state_hash() == b.state_hash()
