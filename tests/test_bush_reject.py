"""짝 거절 시험(bush_twokey_open · bush_twokey_first · body_see_hit): 꺼짐 = 옛 동작(비트 같음), '연다'(쥐기 출력)를 낸 개체만 열쇠 ·
안 연 곁 개체는 열쇠도 몫도 없음, 먼저 뜯는 쪽 몫, 최근 침 흔적 · 보이는 침 감각 칸, 에너지 장부, 옛 체크포인트를 켠 설정으로 갈라 읽기.

    python3 -m pytest -q tests/test_bush_reject.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kkumteul import body as bd  # noqa: E402
from kkumteul import bush as bl  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import ACT_CARRY, BIN_SEE_HIT, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402
from test_body import _grid, _place, body_cfg, hand_world  # noqa: E402
from test_bush import _near, by_k, rel_residual, small, stage  # noqa: E402

# 장치를 넣기 전 코드(5f7c320)에서 떠 둔 300스텝 상태 해시. 꺼짐이면 같아야 한다
H_OFF_TK = "f59e248ce56f56f655f66bbb1244fe755f7041fc02a8cfd5fbda63464d478e33"
H_OFF_BODY = "f2462b07b3e954c10ddb313f1766ce38ce4da75fa65faa5afb50bc789e20dc60"


def _tk_cfg():
    return small("stage3", "conflict", bush_enabled=True, bush_single=True, bush_n=24, bush_twokey_steps=8)


def _body_tk_cfg(**kw):
    return Config.from_dict({**body_cfg("body_sense").to_dict(), "conflict_enabled": True, "bush_enabled": True,
                             "bush_n": 24, "bush_twokey_steps": 6, **kw})


def test_off_is_bit_identical_to_before():
    for cfg, h in ((_tk_cfg(), H_OFF_TK), (_body_tk_cfg(), H_OFF_BODY)):
        w = World(cfg)
        w.run(300)
        assert w.state_hash() == h
        assert w.s.bush_tot.shape[0] == k.N_BUSH_T and "bush_open_frac" not in w.summary()
        assert not w.s.hit_tr.any()


def _open_world(w_steps=5, first=0.5, stock=2.0):
    w = stage("stage3", "conflict", "ext", bush_twokey_steps=w_steps, bush_twokey_open=True, bush_twokey_first=first)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = stock
    s.f_ax[j] = 0.0
    s.f_ay[j] = 0.0
    return w, jj, np.flatnonzero(s.alive)


def _bite(w, jj, step, who, grip):
    """who의 개체만 덤불 곁에서 배고프게 하고 쥐기 출력을 grip으로 두고 step에 한 번 뜯게 한다. (덤불 감소량, 에너지 증가 목록)."""
    s = w.s
    s.energy[s.alive] = w.cfg.e_max
    s.act[:, ACT_CARRY] = -1.0
    e0 = float(s.f_energy[jj])
    for n, (i, g) in enumerate(zip(who, grip)):
        s.energy[i] = 1.0
        s.act[i, ACT_CARRY] = g
        _near(w, jj, i, 0.5 * n)
    bl.bush_eat(step, s, w.fp, w.ip)
    return e0 - float(s.f_energy[jj]), [float(s.energy[i]) - 1.0 for i in who]


def test_config_validation_and_lengths():
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_twokey_open=True)                        # 두 열쇠 없이
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_twokey_steps=5, bush_twokey_first=0.7)  # '연다' 없이 몫만
    with pytest.raises(ValueError):
        small("ext", bush_enabled=True, bush_twokey_steps=5, bush_twokey_open=True, carry_enabled=True)
    with pytest.raises(ValueError):
        small("ext", bush_enabled=True, bush_twokey_steps=5, bush_twokey_open=True, bush_twokey_first=1.0)
    with pytest.raises(ValueError):
        small(body_see_hit=True)                                               # 몸 · 다툼 없이
    w = World(small("ext", bush_enabled=True, bush_twokey_steps=5, bush_twokey_open=True))
    assert w.s.bush_tot.shape[0] == k.N_BUSH_T_OPEN and len(w.s.bush_p) == bl.N_BSP and len(w.s.body_p) == bd.N_BP


def test_near_without_opening_is_not_a_key_and_gets_nothing():
    w, jj, ids = _open_world()
    a, b = int(ids[0]), int(ids[1])
    st0 = bl.bush_stats(w.s)                                   # 첫 스텝(stage)의 계수를 뺀다
    d, gains = _bite(w, jj, 10, [a, b], [0.5, -1.0])          # b는 곁에 있지만 안 연다 → a 혼자 → 안 열림
    assert d == 0.0 and gains == [0.0, 0.0]
    st = bl.bush_stats(w.s)
    assert st["tk_near"] - st0["tk_near"] == 2.0 and st["tk_opened"] - st0["tk_opened"] == 1.0
    assert st["tk_solo"] - st0["tk_solo"] == 1.0
    d, gains = _bite(w, jj, 30, [a, b], [-1.0, -1.0])         # 둘 다 안 연다 → 아무도 안 연 덤불-스텝
    assert d == 0.0 and bl.bush_stats(w.s)["tk_none"] - st["tk_none"] == 1.0


def test_two_openers_open_and_share_equally_at_half():
    w, jj, ids = _open_world()
    a, b, c = int(ids[0]), int(ids[1]), int(ids[2])
    bite = w.cfg.bush_bite
    st0 = bl.bush_stats(w.s)
    d, gains = _bite(w, jj, 10, [a, b, c], [0.3, 0.9, -1.0])  # c는 곁이지만 안 열어 몫이 없다
    assert d == pytest.approx(bite, rel=1e-12)
    assert gains[0] == pytest.approx(bite / 2, rel=1e-12) and gains[1] == pytest.approx(bite / 2, rel=1e-12) and gains[2] == 0.0
    st = bl.bush_stats(w.s)
    assert st["open2"] - st0["open2"] == 1.0 and st["first_n"] - st0["first_n"] == 1.0
    assert st["first_amt"] - st0["first_amt"] == pytest.approx(bite / 2, rel=1e-12)
    assert st["tk_near"] - st0["tk_near"] == 3.0 and st["tk_opened"] - st0["tk_opened"] == 2.0


def test_opener_within_w_steps_opens_for_a_lone_opener():
    w, jj, ids = _open_world(w_steps=5)
    a, b = int(ids[0]), int(ids[1])
    bite = w.cfg.bush_bite
    assert _bite(w, jj, 10, [a], [0.5])[0] == 0.0
    d, gains = _bite(w, jj, 12, [b, a], [0.5, -1.0])            # a는 곁에 있지만 이번엔 안 연다 · 2스텝 전에 열었다 → b 혼자 다 받는다
    assert d == pytest.approx(bite, rel=1e-12) and gains[0] == pytest.approx(bite, rel=1e-12) and gains[1] == 0.0
    assert _bite(w, jj, 20, [b], [0.5])[0] == 0.0                # a의 연 기록은 W 밖


def test_first_biter_share_strongest_grip_and_ties():
    w, jj, ids = _open_world(first=0.7)
    a, b, c = int(ids[0]), int(ids[1]), int(ids[2])
    bite = w.cfg.bush_bite
    st0 = bl.bush_stats(w.s)
    d, gains = _bite(w, jj, 10, [a, b], [0.3, 0.9])
    assert d == pytest.approx(bite, rel=1e-12)
    assert gains[1] == pytest.approx(0.7 * bite, rel=1e-12) and gains[0] == pytest.approx(0.3 * bite, rel=1e-12)
    d, gains = _bite(w, jj, 11, [a, b, c], [0.9, 0.2, 0.4])
    assert gains[0] == pytest.approx(0.7 * bite, rel=1e-12)
    assert gains[1] == pytest.approx(0.15 * bite, rel=1e-12) and gains[2] == pytest.approx(0.15 * bite, rel=1e-12)
    lo, hi = min(a, b), max(a, b)
    d, gains = _bite(w, jj, 12, [hi, lo], [0.5, 0.5])          # 같은 힘이면 낮은 칸이 먼저
    assert gains[1] == pytest.approx(0.7 * bite, rel=1e-12)
    st = bl.bush_stats(w.s)
    assert st["first_n"] - st0["first_n"] == 3.0 and st["first_hit"] - st0["first_hit"] == 0.0
    assert st["first_amt"] - st0["first_amt"] == pytest.approx(2.1 * bite, rel=1e-12)
    w.s.hit_tr[lo] = 1.0                                         # 먼저 뜯는 쪽이 최근에 남을 친 개체였다
    _bite(w, jj, 13, [hi, lo], [0.5, 0.6])
    assert bl.bush_stats(w.s)["first_hit"] - st["first_hit"] == 1.0


def test_hit_trace_rises_on_hit_and_decays():
    w = hand_world(2, body_see_hit=True, body_see_hit_decay=0.1)
    s = w.s
    assert s.body_p[bd.BP_HITTR] == 1.0 and s.body_p[bd.BP_SEE_HIT] == 1.0
    s.hit_tr[0] = 1.0
    from kkumteul import stages as st
    st.attack(5, s, w.fs, w.isp)                                 # 아무도 안 친다: 줄기만
    assert s.hit_tr[0] == pytest.approx(0.9, rel=1e-6) and s.hit_tr[1] == 0.0
    # 닿게 두고 0번이 친다 → 0번 흔적이 1
    _place(w, 0, 50.0, 50.0)
    _place(w, 1, 51.5, 50.0)
    _grid(w)
    s.act[:, :] = 0.0
    from kkumteul.config import ACT_ATTACK
    s.act[0, ACT_ATTACK] = 1.0
    st.attack(6, s, w.fs, w.isp)
    assert s.hit_tr[0] == 1.0 and s.hit_tr[1] == 0.0


def test_see_hit_input_is_max_trace_times_closeness_and_off_stays_zero():
    w = hand_world(3, body_see_hit=True)
    s = w.s
    in0 = w.cfg.body_in0
    _place(w, 0, 100.0, 100.0, 0.0)
    _place(w, 1, 105.0, 100.0, np.pi)                            # 0번 바로 앞
    _place(w, 2, 108.0, 103.0, np.pi)                            # 0번 앞쪽 조금 멀리
    s.hit_tr[1] = 0.4
    s.hit_tr[2] = 0.9
    _grid(w)
    s.obs[:] = 0.0
    bd.body_sense(1, s, w.fp, w.ip)
    want = 0.0
    for sec in range(w.cfg.vision_sectors):
        j = int(s.see_slot[0, sec])
        if j >= 0:
            want = max(want, float(s.hit_tr[j]) * float(s.see_c[0, sec]))
    assert want > 0.0 and float(s.obs[0, in0 + BIN_SEE_HIT]) == pytest.approx(want, rel=1e-6)
    # 끄면 칸은 0, 흔적도 지운다
    w.set_config(Config.from_dict({**w.cfg.to_dict(), "body_see_hit": False}))
    assert not w.s.hit_tr.any()
    w.s.obs[:] = 0.0
    bd.body_sense(2, w.s, w.fp, w.ip)
    assert not w.s.obs[:, in0 + BIN_SEE_HIT].any()


def test_world_run_ledger_and_stats_with_everything_on():
    w = World(_body_tk_cfg(bush_twokey_open=True, bush_twokey_first=0.7, body_see_hit=True))
    w.run(300)
    sm = w.summary()
    assert "bush_open_frac" in sm and sm["bush_tk_near"] >= sm["bush_tk_opened"]
    assert sm["bush_in"] - sm["bush_eaten"] - sm["bush_lost"] == pytest.approx(sm["bush_stock"], abs=1e-9)
    assert rel_residual(w) < 1e-9


def test_old_checkpoint_branches_with_open_settings(tmp_path):
    old = World(_body_tk_cfg())
    old.run(60)
    path = ckpt.save(old, tmp_path / "ck")
    cfg_on = _body_tk_cfg(bush_twokey_open=True, bush_twokey_first=0.7, body_see_hit=True)
    w, meta = ckpt.load(path, cfg_on)
    assert w.cfg.bush_twokey_open and w.cfg.body_see_hit
    assert w.s.bush_tot.shape[0] == k.N_BUSH_T_OPEN and not w.s.bush_tot[k.N_BUSH_T:].any()
    assert w.s.bush_tot[k.BT_OPEN2] == old.s.bush_tot[k.BT_OPEN2]
    w.run(60)
    assert rel_residual(w) < 1e-9
    assert w.s.bush_tot[k.BT_TK_NEAR] > 0
    # 켠 세계를 저장해 다시 읽어도 같은 상태, 켠 체크포인트를 끈 설정으로도 읽힌다
    p2 = ckpt.save(w, tmp_path / "ck2")
    w2, _ = ckpt.load(p2)
    assert w2.state_hash() == w.state_hash()
    w3, _ = ckpt.load(p2, _body_tk_cfg())
    assert not w3.s.hit_tr.any()
    w3.run(5)
