"""두 열쇠 덤불 시험(bush_twokey_steps): 꺼짐 = 옛 동작(비트 같음), 혼자면 못 뜯고 양 그대로, 같은 스텝에 둘이면 나눠 뜯음,
W스텝 안에 다른 개체가 있었으면 혼자여도 열림 · 밖이면 안 열림, 자격 없는 곁 개체는 못 받음, 에너지 장부, 체크포인트.

    python3 -m pytest -q tests/test_bush_twokey.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kkumteul import bush as bl  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402
from test_bush import _near, by_k, rel_residual, small, stage  # noqa: E402

# 장치를 넣기 전 코드(7b90cbe)에서 떠 둔 300스텝 상태 해시. 꺼짐이면 같아야 한다
H_OFF_BUSH = "1763bcd8622631a2eb2dcadddbfcff0a1aa8bc8bcbab1a8f7608e29762d076c1"
H_OFF_SINGLE = "4dc9d9758cc962a7cb47776bf4d9d9c8872424814243188a4985e77003f21d81"


def test_off_is_bit_identical_to_before():
    for kw, h in ((dict(bush_enabled=True, bush_n=24), H_OFF_BUSH),
                  (dict(bush_enabled=True, bush_single=True, bush_n=24), H_OFF_SINGLE)):
        w = World(small(**kw))
        w.run(300)
        assert w.state_hash() == h
        assert "bush_open2" not in w.summary()


def _tk_world(w_steps=5, stock=2.0, **kw):
    w = stage(bush_twokey_steps=w_steps, bush_single=True, **kw)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = stock
    s.f_ax[j] = 0.0
    s.f_ay[j] = 0.0
    return w, jj, np.flatnonzero(s.alive)


def _bite(w, jj, step, who):
    """who에 든 개체만 덤불 곁에서 배고프게 하고 step에 한 번 뜯게 한다. (덤불 감소량, 그 개체들의 에너지 증가)를 돌려준다."""
    s = w.s
    s.energy[s.alive] = w.cfg.e_max
    e0 = float(s.f_energy[jj])
    for n, i in enumerate(who):
        s.energy[i] = 1.0
        _near(w, jj, i, 0.5 * n)
    bl.bush_eat(step, s, w.fp, w.ip)
    return e0 - float(s.f_energy[jj]), [float(s.energy[i]) - 1.0 for i in who]


def test_lone_eater_cannot_open_and_stock_stays():
    w, jj, ids = _tk_world()
    a = int(ids[0])
    solo0, open0 = float(w.s.bush_tot[k.BT_TKSOLO]), float(w.s.bush_tot[k.BT_OPEN2])
    d, gains = _bite(w, jj, 10, [a])
    assert d == 0.0 and gains == [0.0]
    assert float(w.s.f_energy[jj]) == 2.0
    assert w.s.bush_tot[k.BT_TKSOLO] == solo0 + 1.0 and w.s.bush_tot[k.BT_OPEN2] == open0
    assert int(w.s.f_otag[jj]) == -1            # 뇌 입력("내 것")이 읽는 칸을 안 건드린다
    for t in (11, 12, 13, 14, 15, 16):          # 같은 개체가 W스텝 안에 또 와도(자기 자신뿐) 안 열린다
        d, gains = _bite(w, jj, t, [a])
        assert d == 0.0
    assert float(w.s.f_energy[jj]) == 2.0


def test_two_at_the_same_step_open_and_share_the_bite():
    w, jj, ids = _tk_world()
    a, b, c = int(ids[0]), int(ids[1]), int(ids[2])
    bite = w.cfg.bush_bite
    open0, n0 = float(w.s.bush_tot[k.BT_OPEN2]), float(w.s.bush_tot[k.BT_OPENN])
    d, gains = _bite(w, jj, 10, [a, b])
    assert d == pytest.approx(bite, rel=1e-12)
    assert gains[0] == pytest.approx(bite / 2, rel=1e-12) and gains[1] == pytest.approx(bite / 2, rel=1e-12)
    assert w.s.bush_tot[k.BT_OPEN2] == open0 + 1.0 and w.s.bush_tot[k.BT_OPENN] == n0 + 2.0
    d, gains = _bite(w, jj, 11, [a, b, c])
    assert d == pytest.approx(bite, rel=1e-12) and gains[2] == pytest.approx(bite / 3, rel=1e-12)
    st = bl.bush_stats(w.s)
    assert st["open2"] == open0 + 2.0 and st["quorum"] == pytest.approx((n0 + 5.0) / (open0 + 2.0))


def test_ineligible_neighbour_gets_nothing():
    """곁에 있어도 자격(배부름 · 잠)이 없는 개체는 열쇠도 못 되고 몫도 못 받는다."""
    w, jj, ids = _tk_world()
    s = w.s
    a, b, full, asleep = (int(v) for v in ids[:4])
    s.energy[s.alive] = w.cfg.e_max
    s.energy[[a, b]] = 1.0
    _near(w, jj, a)
    _near(w, jj, b, 0.5)
    _near(w, jj, full, 0.2)
    _near(w, jj, asleep, 0.3)
    s.asleep[asleep] = 1.0
    s.energy[asleep] = 1.0
    ef, ea = float(s.energy[full]), float(s.energy[asleep])
    bl.bush_eat(10, s, w.fp, w.ip)
    bite = w.cfg.bush_bite
    assert s.energy[a] == pytest.approx(1.0 + bite / 2, rel=1e-12) and s.energy[b] == pytest.approx(1.0 + bite / 2, rel=1e-12)
    assert s.energy[full] == ef and s.energy[asleep] == ea
    # 잠든 개체와 혼자 깨어 있는 개체: 열쇠가 하나라(기록은 W 밖) 안 열린다
    s.asleep[asleep] = 1.0
    d, _ = _bite(w, jj, 30, [a])
    assert d == 0.0


def test_other_individual_within_w_steps_opens_lone_eater_outside_does_not():
    w, jj, ids = _tk_world(w_steps=5)
    a, b = int(ids[0]), int(ids[1])
    bite = w.cfg.bush_bite
    assert _bite(w, jj, 10, [a])[0] == 0.0                       # 첫 기록(A = a)
    d, gains = _bite(w, jj, 12, [b])                              # b 혼자지만 a가 2스텝 전(< 5)에 있었다 -> 열림
    assert d == pytest.approx(bite, rel=1e-12) and gains == [pytest.approx(bite, rel=1e-12)]
    d, _ = _bite(w, jj, 14, [b])                                  # 이제 A = b. 그래도 a가 4스텝 전(10)에 있었다 -> 열림
    assert d == pytest.approx(bite, rel=1e-12)
    d, _ = _bite(w, jj, 16, [b])                                  # a는 6스텝 전 -> 밖. b 혼자 -> 안 열림
    assert d == 0.0
    d, _ = _bite(w, jj, 17, [a])                                  # a가 돌아옴: b가 1스텝 전 -> 열림
    assert d == pytest.approx(bite, rel=1e-12)
    d, _ = _bite(w, jj, 40, [a])                                  # 오래 뒤(b는 23스텝 전) -> 안 열림
    assert d == 0.0


def test_w_equals_one_means_same_step_only():
    w, jj, ids = _tk_world(w_steps=1)
    a, b = int(ids[0]), int(ids[1])
    assert _bite(w, jj, 10, [a])[0] == 0.0
    assert _bite(w, jj, 11, [b])[0] == 0.0                        # 한 스텝 앞 기록은 W=1 밖
    assert _bite(w, jj, 12, [a, b])[0] > 0.0                      # 같은 스텝이면 열림


def test_each_bush_keeps_its_own_record():
    w, jj, ids = _tk_world(w_steps=5)
    j2 = int(by_k(w)[1])
    w.s.f_energy[j2] = 2.0
    a, b = int(ids[0]), int(ids[1])
    assert _bite(w, jj, 10, [a])[0] == 0.0
    s = w.s                                                       # a의 기록은 jj에만 있다: 다른 덤불 곁의 b 혼자는 안 열린다
    s.energy[s.alive] = w.cfg.e_max
    s.energy[b] = 1.0
    _near(w, j2, b)
    e0 = float(s.f_energy[j2])
    bl.bush_eat(12, s, w.fp, w.ip)
    assert float(s.f_energy[j2]) == e0


def test_world_run_ledger_and_stats_identity():
    w = World(small(bush_enabled=True, bush_single=True, bush_n=24, bush_twokey_steps=8))
    w.run(400)
    st = w.summary()
    assert st["bush_open2"] + st["bush_tk_solo"] > 0
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-9)
    assert rel_residual(w) < 1e-9


def test_checkpoint_roundtrip_keeps_records_and_old_length_bush_tot_loads():
    w = World(small(bush_enabled=True, bush_single=True, bush_n=24, bush_twokey_steps=8))
    w.run(200)
    h = w.state_hash()
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(w.cfg, populate=False)
    assert w2.load_arrays(arrays)
    assert w2.state_hash() == h
    # 두 열쇠가 생기기 전 길이(8)의 bush_tot도 읽힌다(0 꼬리)
    w3 = World(small(bush_enabled=True, bush_single=True, bush_n=24), populate=False)
    old = {n: v.copy() for n, v in World(small(bush_enabled=True, bush_single=True, bush_n=24)).state_arrays().items()}
    assert old["bush_tot"].shape[0] == k.N_BUSH_T_BASE                # 꺼진 세계의 배열 길이는 옛날 그대로
    assert w3.load_arrays(old)
    # 두 열쇠 세계의 체크포인트를 두 열쇠 없이 이어 읽는다(꼬리 계수는 버린다) · 반대로 옛 길이를 두 열쇠 세계가 읽는다
    w4 = World(small(bush_enabled=True, bush_single=True, bush_n=24), populate=False)
    w4.load_arrays(arrays)                                             # 읽히기만 하면 된다(저장 때 해시와는 못 견준다: exact=False)
    assert w4.s.bush_tot.shape[0] == k.N_BUSH_T_BASE
    w5 = World(w.cfg, populate=False)
    assert w5.load_arrays(old) and w5.s.bush_tot.shape[0] == k.N_BUSH_T


def test_set_config_toggle_clears_stale_marks_and_validation():
    cfg = small(bush_enabled=True, bush_single=True, bush_n=24)
    w = World(cfg)
    w.run(60)
    w.set_config(Config.from_dict({**cfg.to_dict(), "bush_twokey_steps": 5}))   # 갈래에서 새로 켠다: 계수 칸이 0 꼬리로 는다
    assert w.s.bush_tot.shape[0] == k.N_BUSH_T and not w.s.bush_tot[k.N_BUSH_T_BASE:].any()
    w.run(40)
    assert w.s.bush_tot[k.BT_OPEN2] + w.s.bush_tot[k.BT_TKSOLO] > 0     # 켠 뒤 두 열쇠 계수가 돈다
    cfg2 = Config.from_dict({**cfg.to_dict(), "bush_twokey_steps": 5})
    w = World(cfg2)
    w.run(80)
    j = by_k(w)
    assert (w.s.f_ax[j] != 0.0).any()                                 # 열쇠 기록이 쌓였다
    w.set_config(cfg)                                                 # 끄면 덤불 칸의 기록을 비운다
    assert (w.s.f_otag[j] == -1).all() and (w.s.f_ax[j] == 0.0).all() and (w.s.f_ay[j] == 0.0).all()
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_single=True, bush_tenure_steps=10, bush_twokey_steps=5)
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_twokey_steps=-1)
