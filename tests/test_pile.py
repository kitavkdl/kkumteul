"""더미 장치 시험: 꺼짐 = 옛 세계, 켜면 더미가 남고 썩음, 남이 먹을 수 있음, 통계 넷의 합, 장부 잔차 0, 대조 팔 셋.

    python3 -m pytest -q tests/test_pile.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import kernels as k  # noqa: E402
from kkumteul import pile as pl  # noqa: E402
from kkumteul import rng  # noqa: E402
from kkumteul.config import ACT_DEPOSIT, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def small(*presets, **kw) -> Config:
    base = dict(world_w=128.0, world_h=128.0, max_agents=300, init_agents=80, food_cap=300, food_inflow=1.5,
                n_patches=3, min_agents=20, stats_every=100, frame_every=50, clip_every=300, clip_len=20,
                ckpt_every=400, keyframe_every=200, event_segment_steps=700)
    cfg = Config.from_dict({**Config().to_dict(), **base}).with_overrides([f"preset={p}" for p in presets])
    return Config.from_dict({**cfg.to_dict(), **kw}) if kw else cfg


def push_deposit(w: World, v: float = 5.0) -> None:
    """모든 개체(와 앞으로 복제되는 새끼)의 쌓기 출력 편향을 올려 쌓게 한다."""
    w.s.bout[:, ACT_DEPOSIT] = v


def run_pile(steps=150, **kw) -> World:
    w = World(small(pile_enabled=True, **kw))
    push_deposit(w)
    w.run(steps)
    return w


def staged(n_dep=6, presets=(), **kw) -> World:
    """더미 여섯쯤이 놓인 세계(결정적으로): 몇 개체가 제자리에서 20번 쌓은 뒤 더 안 쌓게 하고, 모두 한쪽 구석에 모아 둔다.
    (더미는 쌓은 자리에 남는다 — 쌓은 이가 곁에 서 있으면 다음 스텝에 제 더미를 도로 먹으므로 스텝 시험은 개체를 치워 둔다.)"""
    w = World(small(*presets, pile_enabled=True, **kw))
    s = w.s
    dep = np.flatnonzero(s.alive)[:n_dep]
    s.act[:, ACT_DEPOSIT] = 0.0
    s.act[dep, ACT_DEPOSIT] = 1.0
    s.energy[dep] = 6.0
    pl.pile_pass(s, w.fp, w.ip)
    for _ in range(20):
        pl.pile_deposit(0, s, w.fp, w.ip)
    s.act[:, ACT_DEPOSIT] = 0.0
    push_deposit(w, -5.0)
    j = piles(w)
    assert len(j) >= 2
    s.x[:] = 1.0
    s.y[:] = 1.0
    s.energy[s.alive] = w.cfg.e_max
    d = np.hypot(np.minimum(np.abs(s.fx[j] - 1.0), 128 - np.abs(s.fx[j] - 1.0)), np.minimum(np.abs(s.fy[j] - 1.0), 128 - np.abs(s.fy[j] - 1.0)))
    assert d.min() > 4.0, "구석에 더미가 있다(시험 배치를 바꾼다)"
    return w


def rel_residual(w: World) -> float:
    b = w.energy_balance()
    return abs(b["residual"]) / (b["spawn"] + b["inject"])


def piles(w: World) -> np.ndarray:
    return np.flatnonzero(w.s.f_alive & (w.s.f_kind == k.KIND_PILE))


# ---------------------------------------------------------------- 꺼짐 = 옛 세계
def test_off_world_has_no_pile_state():
    w = World(small())
    push_deposit(w)
    w.run(120)
    s = w.s
    assert not (s.f_kind == k.KIND_PILE).any() and not s.pile_tot.any()
    assert (s.f_owner[s.f_alive] == -1).all() and (s.f_otag[s.f_alive] == -1).all()
    assert "pile_deposited" not in w.summary()


def test_on_with_zero_rate_is_bit_identical_to_off():
    """켜도 쌓는 양이 0이면 세계가 꺼진 것과 비트 단위로 같다(더미 장치가 다른 길에 손대지 않는다)."""
    a = World(small())
    b = World(small(pile_enabled=True, pile_rate=0.0))
    for w in (a, b):
        push_deposit(w)
        w.run(150)
    assert a.state_hash() == b.state_hash()


def test_new_arrays_do_not_enter_hash_when_default():
    """새 먹이 칸 · 누계가 모두 기본값이면 해시에 안 든다 — 옛 체크포인트(필드가 없는 것)를 읽어도 같은 해시."""
    w = World(small())
    w.run(60)
    h = w.state_hash()
    arrays = {n: v for n, v in w.state_arrays().items() if n not in ("f_owner", "f_otag", "f_ax", "f_ay", "pile_tot")}
    w2 = World(small(), populate=False)
    assert w2.load_arrays(arrays)
    assert w2.state_hash() == h
    for name in ("f_owner", "f_otag", "f_ax", "f_ay", "pile_tot"):
        assert name in k.SAVED_FIELDS and name in k.HASH_DEFAULTS
    assert k.HASH_DEFAULTS["f_owner"] == -1 and k.HASH_DEFAULTS["f_otag"] == -1


def test_rng_stream_appended_at_end():
    assert rng.S_BODY_GENE == 41 and rng.S_BODY_BLUR == 46 and rng.S_PILE == 47


def test_fixed_slot_counts_untouched():
    from kkumteul import stages as st
    assert k.N_FP == 90 and k.N_IP == 38 and st.N_FS == 64 and st.N_IS == 33
    assert k.N_LEDGER == 8 and k.N_COUNTERS_BASE == 24 and k.N_BUDGET_BASE == 2


# ---------------------------------------------------------------- 켜면 더미가 남고 썩는다
def test_deposit_leaves_piles_that_rot():
    w = run_pile(150)
    st = w.summary()
    assert st["pile_deposited"] > 1.0 and st["pile_n_piles"] > 0
    assert st["pile_rot"] > 0.0 and st["pile_in_piles"] > 0.0
    j = piles(w)
    assert (w.s.f_owner[j] >= 0).all() and (w.s.f_otag[j] == w.s.f_owner[j]).all()      # 기본은 쌓은 개체가 주인
    # 한 번 쌓은 더미만으로도 한 개체의 한 스텝 수입(약 0.01)의 10%를 넘는다
    assert w.s.f_energy[j].max() > 0.1 * w.cfg.food_inflow / w.cfg.init_agents * 0.5


def test_same_owner_deposits_merge_into_one_pile_that_grows():
    """내가 쌓은 더미가 닿는 거리 안에 있으면 거기에 보탠다 — 먹히지 않고 놓여 있으면 먹이 한 알(1.0)에 가깝게 자란다."""
    w = World(small(pile_enabled=True))
    s = w.s
    a, b = [int(i) for i in np.flatnonzero(s.alive)[:2]]
    s.act[:, ACT_DEPOSIT] = 0.0
    s.act[a, ACT_DEPOSIT] = 1.0
    s.energy[a] = 6.0
    pl.pile_pass(s, w.fp, w.ip)
    for _ in range(20):
        pl.pile_deposit(0, s, w.fp, w.ip)
    j = piles(w)
    assert len(j) == 1 and s.f_owner[j[0]] == s.ids[a]
    per = w.cfg.pile_rate * (1.0 - w.cfg.pile_loss)
    assert s.f_energy[j[0]] == pytest.approx(20 * per, rel=1e-12)
    assert s.f_energy[j[0]] > 0.1 * 20 * w.cfg.food_inflow / w.cfg.init_agents * 0.5 and s.f_energy[j[0]] > 0.5
    assert s.energy[a] == pytest.approx(6.0 - 20 * w.cfg.pile_rate, rel=1e-12)
    assert w.summary()["pile_deposited"] == pytest.approx(20 * per, rel=1e-12)
    # 다른 개체가 같은 자리에 쌓으면 따로 더미(보태기는 쌓은 개체 몫이다)
    s.x[b], s.y[b] = s.x[a], s.y[a]
    s.act[b, ACT_DEPOSIT] = 1.0
    s.energy[b] = 6.0
    pl.pile_deposit(0, s, w.fp, w.ip)
    j = piles(w)
    assert len(j) == 2 and set(int(v) for v in s.f_owner[j]) == {int(s.ids[a]), int(s.ids[b])}


def test_pile_decays_by_rate_and_vanishes_below_floor():
    w = staged()
    s = w.s
    j = piles(w)
    before = s.f_energy[j].copy()
    rot0 = float(s.pile_tot[k.PT_ROT])
    w.step()
    still = s.f_alive[j] & (s.f_kind[j] == k.KIND_PILE)
    assert still.all()
    assert np.allclose(s.f_energy[j], before * (1.0 - w.cfg.pile_decay), rtol=1e-12)
    assert float(s.pile_tot[k.PT_ROT]) - rot0 == pytest.approx(float((before * w.cfg.pile_decay).sum()), rel=1e-9)
    # 하한 아래면 통째로 지운다: 한 더미를 하한 바로 위로 깎아 한 스텝 돌리면 사라지고, 남은 몫은 썩은 양에 든다
    jj = int(j[0])
    floor = w.cfg.pile_min_frac * w.cfg.food_energy
    s.f_energy[jj] = floor * 1.0005
    rot1 = float(s.pile_tot[k.PT_ROT])
    w.step()
    assert not (s.f_alive[jj] and s.f_kind[jj] == k.KIND_PILE)
    assert float(s.pile_tot[k.PT_ROT]) - rot1 >= floor * 1.0005 - 1e-12


def test_energy_ledger_closes_and_statistics_sum():
    w = run_pile(300)
    assert rel_residual(w) < 1e-9
    ps = w.summary()
    assert ps["pile_deposited"] > 1.0 and ps["pile_other_ate"] + ps["pile_owner_ate"] > 0.0
    assert ps["pile_failed"] == 0.0
    assert abs(ps["pile_other"]) < 1e-9     # 쌓은 양 = 주인이 먹은 양 + 남이 먹은 양 + 썩은 양 + 지금 더미에 든 양
    b = w.energy_balance()
    assert b["food"] >= ps["pile_in_piles"]  # 더미는 먹이 칸에 든다 — 장부 잔차에 이미 잡힌다


def test_niche_world_pile_replaces_soil_deposit():
    w = World(small("stage4", pile_enabled=True))
    push_deposit(w)
    w.run(150)
    assert float(w.s.soil.sum()) == 0.0 and w.summary()["pile_deposited"] > 0.0
    assert rel_residual(w) < 1e-9
    off = World(small("stage4"))
    push_deposit(off)
    off.run(150)
    assert float(off.s.soil.sum()) > 0.0        # 꺼진 세계는 옛 거름 쌓기 그대로


# ---------------------------------------------------------------- 누구나 먹는다
def _settled(**kw) -> World:
    return staged(**kw)


def test_anyone_can_eat_a_pile_and_owner_tag_is_not_in_the_brain():
    w = _settled()
    s = w.s
    j = piles(w)
    assert len(j) > 0
    jj = int(j[np.argmax(s.f_energy[j])])
    owner_id = int(s.f_owner[jj])
    others = [i for i in np.flatnonzero(s.alive) if s.ids[i] != owner_id]
    assert others
    b = others[0]
    # 남(b)을 더미 위에 세우고 배고프게 해서 한 스텝: 그냥 먹힌다
    s.x[b], s.y[b] = s.fx[jj], s.fy[jj]
    s.vx[b] = s.vy[b] = 0.0
    s.energy[b] = 1.0
    e_before = float(s.f_energy[jj])
    other0 = float(s.pile_tot[k.PT_OTHER_ATE])
    owner0 = float(s.pile_tot[k.PT_OWNER_ATE])
    w.step()
    assert not (s.f_alive[jj] and s.f_kind[jj] == k.KIND_PILE), "더미가 먹히지 않았다"
    gained = float(s.pile_tot[k.PT_OTHER_ATE]) - other0
    assert gained == pytest.approx(e_before * (1 - w.cfg.pile_decay), rel=1e-9) and float(s.pile_tot[k.PT_OWNER_ATE]) == owner0
    assert s.energy[b] > 1.0 + 0.8 * e_before        # 남이 먹은 몫이 그 개체의 에너지로 들어갔다


def test_owner_eating_own_pile_counts_as_owner_ate():
    w = _settled()
    s = w.s
    j = np.array([q for q in piles(w) if (s.alive & (s.ids == s.f_otag[q])).any()])
    assert len(j) > 0
    jj = int(j[np.argmax(s.f_energy[j])])
    owner_slot = int(np.flatnonzero(s.alive & (s.ids == s.f_otag[jj]))[0])
    s.x[owner_slot], s.y[owner_slot] = s.fx[jj], s.fy[jj]
    s.vx[owner_slot] = s.vy[owner_slot] = 0.0
    s.energy[owner_slot] = 1.0
    o0 = float(s.pile_tot[k.PT_OWNER_ATE])
    w.step()
    assert float(s.pile_tot[k.PT_OWNER_ATE]) > o0


def test_pile_looks_like_ordinary_food_to_the_senses():
    """더미는 보통 먹이와 같은 시야 부호(+1)를 낸다 — 새 감각 칸 없이 기존 먹이 감각을 탄다."""
    w = _settled()
    s = w.s
    j = piles(w)
    jj = int(j[0])
    assert s.f_kind[jj] == k.KIND_PILE and k.always_edible(int(s.f_kind[jj])) and s.f_kind[jj] != k.KIND_B
    assert w.cfg.n_in == 2 * w.cfg.vision_sectors + 8 + w.cfg.n_spare_in      # 관측 칸 수는 그대로


# ---------------------------------------------------------------- 대조 팔 셋
def test_arm_scatter_returns_energy_as_ordinary_food_not_piles():
    w = run_pile(300, pile_arm="scatter")
    s = w.s
    ps = w.summary()
    assert len(piles(w)) == 0 and ps["pile_deposited"] > 1.0
    assert ps["pile_owner_ate"] == 0.0 and ps["pile_other_ate"] == 0.0 and ps["pile_rot"] == 0.0
    assert 0.0 <= ps["pile_buffer"] < w.cfg.food_energy
    assert rel_residual(w) < 1e-9
    # 같은 총에너지가 먹이로 돌아왔다: 본 장치 팔과 쌓은 양이 같은 규모
    main = run_pile(300)
    assert 0.3 < ps["pile_deposited"] / main.summary()["pile_deposited"] < 3.0


def test_arm_move_puts_piles_away_from_where_they_were_stacked():
    w = run_pile(200, pile_arm="move")
    s = w.s
    j = piles(w)
    assert len(j) > 0
    cw = w.cfg.world_w
    dx = np.abs(s.fx[j] - s.f_ax[j])
    dx = np.minimum(dx, cw - dx)
    dy = np.abs(s.fy[j] - s.f_ay[j])
    dy = np.minimum(dy, w.cfg.world_h - dy)
    assert np.hypot(dx, dy).mean() > 10.0              # 닻(쌓은 자리)과 더미 자리가 이어져 있지 않다
    main = run_pile(200)
    jm = piles(main)
    assert np.allclose(main.s.fx[jm], main.s.f_ax[jm]) and np.allclose(main.s.fy[jm], main.s.f_ay[jm])
    assert rel_residual(w) < 1e-9
    assert abs(w.summary()["pile_other"]) < 1e-9


def test_arm_owner_random_changes_only_the_measurement_tag():
    a = run_pile(200)
    b = run_pile(200, pile_owner_random=True)
    sa, sb = a.s, b.s
    # 세계의 움직임은 같다: 개체 · 먹이 자리 · 에너지 · 장부 · 더미 에너지가 비트 단위로 같다
    for name in ("x", "y", "energy", "alive", "ids", "fx", "fy", "f_alive", "f_energy", "f_kind", "f_owner", "f_ax", "f_ay"):
        assert np.array_equal(getattr(sa, name), getattr(sb, name)), name
    assert np.array_equal(sa.ledger, sb.ledger) and np.array_equal(sa.counters, sb.counters)
    j = piles(b)
    assert len(j) > 0
    assert (sb.f_otag[j] != sb.f_owner[j]).all()          # 꼬리표는 쌓은 개체가 아니다
    alive_ids = set(int(v) for v in sb.ids[sb.alive])
    assert all(int(v) >= 0 for v in sb.f_otag[j])
    assert b.summary()["pile_deposited"] == pytest.approx(a.summary()["pile_deposited"], rel=1e-12)
    # 먹은 양의 합은 같고(세계가 같다) 주인 몫만 달라진다
    ta, tb = a.summary(), b.summary()
    assert ta["pile_owner_ate"] + ta["pile_other_ate"] == pytest.approx(tb["pile_owner_ate"] + tb["pile_other_ate"], rel=1e-9)
    assert alive_ids


# ---------------------------------------------------------------- 저장 · 이어 읽기 · 켜고 끄기
def test_resume_from_saved_arrays_matches_continuous_run():
    cfg = small(pile_enabled=True)
    w = World(cfg)
    push_deposit(w)
    w.run(120)
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(cfg, populate=False)
    assert w2.load_arrays(arrays)
    assert w2.state_hash() == w.state_hash()
    w.run(60)
    w2.run(60)
    assert w2.state_hash() == w.state_hash()
    assert np.array_equal(w.s.pile_tot, w2.s.pile_tot)


def test_switch_on_and_off_mid_run_keeps_the_ledger_closed():
    w = World(small())
    push_deposit(w)
    w.run(60)
    w.set_config(small(pile_enabled=True))
    w.run(100)
    assert w.summary()["pile_deposited"] > 0.0 and rel_residual(w) < 1e-9
    n_before = len(piles(w))
    w.set_config(small(pile_enabled=False))
    assert len(piles(w)) == 0 and n_before > 0
    assert (w.s.f_kind[w.s.f_alive] == k.KIND_CORPSE).sum() >= n_before
    w.run(40)
    assert rel_residual(w) < 1e-9


def test_scatter_buffer_is_flushed_when_switched_off():
    w = run_pile(120, pile_arm="scatter", pile_rate=0.011)      # 한 알이 안 차는 쌓인 몫이 남게
    w.set_config(small(pile_enabled=False, pile_arm="scatter"))
    assert float(w.s.pile_tot[k.PT_BUF]) == 0.0 and rel_residual(w) < 1e-9


def test_spoil_does_not_touch_piles():
    w = staged(presets=("ext",), spoil_enabled=True, spoil_after=0, spoil_rate=0.3)
    j = piles(w)
    s = w.s
    jj = int(j[0])
    e0 = float(s.f_energy[jj])
    s.f_born[jj] = -10 ** 6
    k.spoil_food(w.step_no, s, w.fp, w.ip, 1.0)
    assert s.f_alive[jj] and float(s.f_energy[jj]) == e0


# ---------------------------------------------------------------- 설정 검사
def test_config_validation():
    with pytest.raises(ValueError):
        small(pile_arm="nope")
    with pytest.raises(ValueError):
        small(pile_loss=1.5)
    with pytest.raises(ValueError):
        small(pile_rate=-0.1)
    cfg = small().with_overrides(["pile_enabled=1", "pile_arm=move", "pile_owner_random=true"])
    assert cfg.pile_enabled and cfg.pile_arm == "move" and cfg.pile_owner_random
    p = pl.pack_pile_params(cfg)
    assert p[pl.PP_ON] == 1.0 and int(p[pl.PP_ARM]) == pl.ARM_MOVE and p[pl.PP_RANDOM_OWNER] == 1.0
