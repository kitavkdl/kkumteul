"""알 단속 시험(egg_steps): 꺼짐 = 옛 동작(비트 같음), 알은 안 움직이고 · 안 늙고 · 에너지가 그대로고 N스텝 뒤 깬다, 몸 시야에 표정 −1 · 어미의 서명으로
보인다, 치기 출력을 낸 곁 개체만 먹고 에너지는 옮겨질 뿐이다, 사건 기록 칸, 에너지 장부, 체크포인트 · 옛 체크포인트를 켠 설정으로 갈라 돌리기, 끄면 모두 깸.

    python3 -m pytest -q tests/test_egg.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kkumteul import egg as eg  # noqa: E402
from kkumteul import events  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import ACT_ATTACK, Config  # noqa: E402
from kkumteul.world import EGG_DTYPE, World  # noqa: E402
from test_bush import rel_residual, small  # noqa: E402

BUSH = dict(bush_enabled=True, bush_n=24, bush_single=True, bush_twokey_steps=10)
# 장치를 넣기 전 코드(5f7c320)에서 떠 둔 상태 해시. 꺼짐이면 같아야 한다
H_OFF_BODY = "b1d71ea688d882aa239256960ba174cf9d061ef0a24e4c40f71c9109fd7033ed"      # body_sense 세계 300스텝
H_OFF_BRAIN2 = "19a1ca966d36968846cbf0e369b7f8bda9ff0a316f241c3f45c33bb6a72b3f6d"    # brain2_amyg 세계 120스텝


def cfg_on(n=20, **kw):
    return small("stage4", "conflict", "body_sense", egg_steps=n, **{**BUSH, **kw})


def cfg_off(**kw):
    return small("stage4", "conflict", "body_sense", **{**BUSH, **kw})


def run_until_egg(w, limit=600):
    while not eg.egg_mask(w.s).any():
        w.step()
        assert w.step_no < limit, "알이 안 생겼다"
    return np.flatnonzero(eg.egg_mask(w.s))


def test_off_is_bit_identical_to_before():
    w = World(cfg_off())
    w.run(300)
    assert w.state_hash() == H_OFF_BODY
    assert "egg_now" not in w.summary() and not w.s.egg_tot.any() and not w.s.egg_t.any()
    w = World(small("stage4", "conflict", "brain2_amyg", bush_enabled=True, bush_n=24, bush_single=True, max_agents=200, init_agents=60))
    w.run(120)
    assert w.state_hash() == H_OFF_BRAIN2


def test_world_run_lays_hatches_and_keeps_ledger():
    w = World(cfg_on(20))
    for _ in range(8):
        w.run(50)
        w.check_sane()
        assert not (w.s.alive & (w.s.egg_t > 0)).any()
    st = w.summary()
    assert st["egg_laid"] > 0 and st["egg_hatched"] > 0
    assert st["egg_laid"] - st["egg_eaten"] - st["egg_hatched"] - st["egg_freed"] == st["egg_now"]
    assert st["pop"] == int(w.s.counters[k.C_NALIVE])
    assert rel_residual(w) < 1e-9


def test_egg_is_inert_and_hatches_after_n_steps():
    n = 7
    w = World(cfg_on(n))
    eggs = run_until_egg(w)
    s = w.s
    j = int(eggs[0])
    assert s.egg_t[j] == n and not s.alive[j]
    e0, x0, y0, own = float(s.energy[j]), float(s.x[j]), float(s.y[j]), s.egg_sig[j].copy()
    assert (s.face[j] == eg.EGG_FACE).all()
    for t in range(n - 1):
        w.step()
        if s.egg_t[j] == 0 and not s.alive[j]:
            pytest.skip("알이 먹혔다(이 씨앗에서는 드묾)")
        assert s.egg_t[j] == n - 1 - t and not s.alive[j]
        assert float(s.energy[j]) == e0 and float(s.x[j]) == x0 and float(s.y[j]) == y0 and s.age[j] == 0
    w.step()
    if not s.alive[j]:
        pytest.skip("알이 먹혔다(이 씨앗에서는 드묾)")
    assert s.egg_t[j] == 0 and s.age[j] == 0 and float(s.energy[j]) == e0
    assert (s.bsig[j] == own).all() and not s.egg_sig[j].any() and (s.face[j] == 0.0).all()


def test_egg_seen_with_egg_face_and_mothers_signature():
    w = World(cfg_on(30, body_sig_blur=0.0))
    eggs = run_until_egg(w)
    s = w.s
    j = int(eggs[0])
    mom = np.flatnonzero(s.alive & (s.ids == s.parent[j]))
    if len(mom):
        assert (s.bsig[j] == s.bsig[int(mom[0])]).all()        # 알의 bsig 칸에는 어미의 서명
    # 산 개체 하나를 알 앞 3만큼에 알을 바라보게 두고 한 스텝: 그 개체의 몸 시야에 알이 맺힌다
    alive = np.flatnonzero(s.alive)
    v = int(alive[0])
    for i in alive[1:]:        # 가릴 수 있는 다른 개체는 멀리
        s.x[i] = (s.x[j] + 60.0) % w.cfg.world_w
    s.heading[v] = 0.0
    s.x[v] = (s.x[j] - 3.0) % w.cfg.world_w
    s.y[v] = s.y[j]
    w.step()
    sec = np.flatnonzero(s.see_slot[v] == j)
    assert len(sec) > 0
    assert (s.see_face[v, sec] == eg.EGG_FACE).all()
    assert np.allclose(s.see_sig[v, sec], s.bsig[j][None, :])


def _eat_world():
    w = World(cfg_on(50))
    eggs = run_until_egg(w)
    s = w.s
    j = int(eggs[0])
    s.act[:, ACT_ATTACK] = 0.0
    s.asleep[:] = 0.0
    alive = np.flatnonzero(s.alive)
    for i in alive:            # 다른 개체 · 다른 알은 멀리
        s.x[i] = (s.x[j] + 40.0) % w.cfg.world_w
    for e in eggs[1:]:
        s.x[e] = (s.x[j] + 70.0) % w.cfg.world_w
    return w, j, alive


def test_only_striking_neighbour_eats_and_energy_moves():
    w, j, alive = _eat_world()
    s = w.s
    a, b = int(alive[0]), int(alive[1])
    s.x[a], s.y[a] = (s.x[j] + 1.5) % w.cfg.world_w, s.y[j]        # 닿음(2 × 1 + 0.5 = 2.5 안)
    s.x[b], s.y[b] = (s.x[j] - 1.0) % w.cfg.world_w, s.y[j]        # 더 가깝지만 치지 않음
    s.act[a, ACT_ATTACK] = 0.5
    tot0 = float(s.energy[s.alive].sum() + s.energy[eg.egg_mask(s)].sum())
    ea, eb, ej = float(s.energy[a]), float(s.energy[b]), float(s.energy[j])
    egg_id, mom = int(s.ids[j]), int(s.parent[j])
    ne = eg.egg_eat(w.step_no, s, w.fp, w.ip, w.egg_buf)
    assert ne == 1
    assert float(s.energy[a]) == ea + ej and float(s.energy[b]) == eb
    assert s.egg_t[j] == 0 and float(s.energy[j]) == 0.0 and not s.alive[j]
    assert float(s.energy[s.alive].sum() + s.energy[eg.egg_mask(s)].sum()) == pytest.approx(tot0, abs=1e-12)
    assert s.dbuf[0, 0] == egg_id and s.dbuf[0, 2] == k.DEATH_EGG
    w._take_eggs(ne)
    ev = w.drain_eggs()
    assert ev.dtype == EGG_DTYPE and len(ev) == 1
    r = ev[0]
    assert r["eater"] == s.ids[a] and r["egg"] == egg_id and r["mom"] == mom and r["e"] == np.float32(ej)
    gd = math.sqrt(float(((s.color[a] - s.color[j]) ** 2).sum())) / math.sqrt(3.0)
    assert r["gd_egg"] == pytest.approx(gd, abs=1e-6)
    assert r["bush"] >= 0 and r["d_bush"] >= 0.0 and r["n_bush"] >= 1 and r["n_mom_bush"] >= 1
    m = np.flatnonzero(s.alive & (s.ids == mom))
    assert (r["gd_mom"] >= 0.0) == bool(len(m)) and (r["mom_off"] >= 0) == bool(len(m))
    assert w.s.egg_tot[k.EG_EATEN] == 1.0


def test_out_of_reach_or_asleep_does_not_eat():
    w, j, alive = _eat_world()
    s = w.s
    a = int(alive[0])
    s.x[a], s.y[a] = (s.x[j] + 2.6) % w.cfg.world_w, s.y[j]        # 닿는 거리 2.5 밖
    s.act[a, ACT_ATTACK] = 1.0
    assert eg.egg_eat(w.step_no, s, w.fp, w.ip, w.egg_buf) == 0
    s.x[a] = (s.x[j] + 2.0) % w.cfg.world_w
    s.asleep[a] = 1.0
    assert eg.egg_eat(w.step_no, s, w.fp, w.ip, w.egg_buf) == 0
    s.asleep[a] = 0.0
    assert eg.egg_eat(w.step_no, s, w.fp, w.ip, w.egg_buf) == 1


def test_checkpoint_roundtrip_and_resume_same():
    w = World(cfg_on(20))
    w.run(250)
    assert eg.egg_mask(w.s).any() or w.s.egg_tot[k.EG_LAID] > 0
    h = w.state_hash()
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(w.cfg, populate=False)
    assert w2.load_arrays(arrays) and w2.state_hash() == h
    w.run(60)
    w2.run(60)
    assert w.state_hash() == w2.state_hash()


def test_branch_old_checkpoint_with_eggs_on():
    """장치가 생기기 전 체크포인트(알 칸이 없다)를 켠 설정으로 갈라 돌린다: 해시는 읽은 그대로, 갈라 돌리면 알이 생긴다."""
    w = World(cfg_off())
    w.run(150)
    h = w.state_hash()
    old = {n: v.copy() for n, v in w.state_arrays().items() if n not in ("egg_t", "egg_sig", "egg_tot")}
    w2 = World(cfg_off(), populate=False)
    assert w2.load_arrays(old) and w2.state_hash() == h
    w2.set_config(cfg_on(20))
    assert w2.state_hash() == h
    w2.run(250)
    w2.check_sane()
    st = w2.summary()
    assert st["egg_laid"] > 0 and rel_residual(w2) < 1e-9


def test_turn_off_hatches_all_and_validation():
    w = World(cfg_on(80))
    run_until_egg(w)
    n_eggs = int(eg.egg_mask(w.s).sum())
    pop = int(w.s.alive.sum())
    w.set_config(cfg_off())
    assert not eg.egg_mask(w.s).any() and int(w.s.alive.sum()) == pop + n_eggs
    assert w.s.egg_tot[k.EG_FREED] == n_eggs
    w.check_sane()
    w.run(20)
    assert rel_residual(w) < 1e-9
    for bad in (dict(body_face=False), dict(conflict_enabled=False), dict(body_sig=False)):
        with pytest.raises(ValueError):
            cfg_on(10, **bad)          # from_dict가 설정 검사를 돈다
    with pytest.raises(ValueError):
        cfg_on(-1)


def test_egg_events_file_roundtrip(tmp_path):
    rec = np.zeros(3, dtype=EGG_DTYPE)
    rec["step"] = [5, 6, 900]
    rec["eater"] = [1, 2, 3]
    events.append(tmp_path, "eggs", rec, 700)
    got = events.load(tmp_path, "eggs", 700)
    assert (got["step"] == rec["step"]).all() and (got["eater"] == rec["eater"]).all()
    assert [s for s, _ in events.segments(tmp_path, "eggs")] == [0, 1]
