"""붙박이 열매 덤불 시험: 꺼짐 = 옛 세계, 자리는 씨앗이 정하고 안 사라짐, 다시 자람과 상한 넘김, 혼자면 통째로 · 둘이면 반씩,
통계 항등식, 장부 잔차 0, 대조 팔(scatter), 저장 · 이어 읽기 · 꺼진 체크포인트에서 켜기.

    python3 -m pytest -q tests/test_bush.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import bush as bl  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import rng  # noqa: E402
from kkumteul.config import ACT_CARRY, ACT_DEPOSIT, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def small(*presets, **kw) -> Config:
    base = dict(world_w=128.0, world_h=128.0, max_agents=300, init_agents=80, food_cap=300, food_inflow=1.5,
                n_patches=3, min_agents=20, stats_every=100, frame_every=50, clip_every=300, clip_len=20,
                ckpt_every=400, keyframe_every=200, event_segment_steps=700)
    cfg = Config.from_dict({**Config().to_dict(), **base}).with_overrides([f"preset={p}" for p in presets])
    return Config.from_dict({**cfg.to_dict(), **kw}) if kw else cfg


def bushes(w: World) -> np.ndarray:
    return np.flatnonzero(w.s.f_alive & (w.s.f_kind == k.KIND_BUSH))


def by_k(w: World) -> np.ndarray:
    """덤불 번호 k 순서의 먹이 칸 번호."""
    j = bushes(w)
    return j[np.argsort(w.s.f_owner[j])]


def rel_residual(w: World) -> float:
    b = w.energy_balance()
    return abs(b["residual"]) / (b["spawn"] + b["inject"])


def quiet(w: World) -> None:
    """모든 개체를 배부르게 해 두어 아무도 뜯지 않게 한다(스텝 시험이 덤불만 보게)."""
    w.s.energy[w.s.alive] = w.cfg.e_max


def stage(*presets, **kw) -> World:
    """덤불이 놓인 세계(첫 스텝을 돌려 칸이 놓이게 한다). 모든 개체는 배부르게."""
    w = World(small(*presets, bush_enabled=True, **kw))
    w.run(1)
    quiet(w)
    return w


# ---------------------------------------------------------------- 꺼짐 = 옛 세계
def test_off_world_has_no_bush_state():
    w = World(small())
    w.run(120)
    s = w.s
    assert not (s.f_kind == k.KIND_BUSH).any() and not s.bush_tot.any()
    assert "bush_in" not in w.summary()


def test_on_with_no_bush_is_bit_identical_to_off():
    """켜도 덤불이 0개면(bush_n=0) 세계가 꺼진 것과 비트 단위로 같다(난수 호출도 0)."""
    a = World(small())
    b = World(small(bush_enabled=True, bush_n=0))
    for w in (a, b):
        w.run(150)
    assert a.state_hash() == b.state_hash()


def test_new_arrays_do_not_enter_hash_when_default():
    w = World(small())
    w.run(60)
    h = w.state_hash()
    arrays = {n: v for n, v in w.state_arrays().items() if n != "bush_tot"}
    w2 = World(small(), populate=False)
    assert w2.load_arrays(arrays)
    assert w2.state_hash() == h
    assert "bush_tot" in k.SAVED_FIELDS and k.HASH_DEFAULTS["bush_tot"] == 0


def test_rng_stream_appended_at_end():
    assert rng.S_PILE == 47 and rng.S_BUSH == 49


def test_fixed_slot_counts_untouched():
    from kkumteul import stages as st
    assert k.N_FP == 93 and k.N_IP == 38 and st.N_FS == 65 and st.N_IS == 34
    assert k.N_LEDGER == 8 and k.N_COUNTERS_BASE == 24 and k.N_BUDGET_BASE == 2
    w = World(small())
    assert w.cfg.n_in == 2 * w.cfg.vision_sectors + 8 + w.cfg.n_spare_in      # 관측 칸 수는 그대로


# ---------------------------------------------------------------- 자리는 씨앗이 정하고 안 사라진다
def test_bushes_sit_at_seed_positions_and_never_move_or_vanish():
    w = World(small(bush_enabled=True))
    xs, ys = bl.bush_xy(w.cfg)
    assert len(xs) == len(ys) == 32 and xs.dtype == np.float64
    w.run(1)
    for _ in range(4):
        j = by_k(w)
        assert len(j) == 32 and (w.s.f_owner[j] == np.arange(32)).all()
        assert np.array_equal(w.s.fx[j], xs) and np.array_equal(w.s.fy[j], ys)       # 커널이 놓은 자리 = bush_xy(비트 단위)
        w.run(40)
    assert (w.s.f_holder[by_k(w)] == -1).all()
    assert w.summary()["bush_n_bushes"] == 32


def test_bush_positions_depend_on_seed_only():
    a = bl.bush_xy(small(seed=1))
    b = bl.bush_xy(small(seed=2))
    c = bl.bush_xy(small(seed=1, bush_n=8))
    assert not np.array_equal(a[0], b[0])
    assert np.array_equal(a[0][:8], c[0]) and np.array_equal(a[1][:8], c[1])


def test_scatter_arm_returns_same_positions_without_bush_cells():
    w = World(small(bush_enabled=True, bush_arm="scatter"))
    w.run(30)
    assert len(bushes(w)) == 0
    xs, ys = bl.bush_xy(w.cfg)
    x2, y2 = bl.bush_xy(small(bush_enabled=True))
    assert np.array_equal(xs, x2) and np.array_equal(ys, y2)


# ---------------------------------------------------------------- 다시 자람 · 상한 넘김 · 총주입
def test_regrow_cap_overflow_and_total_injection():
    steps = 60
    cfg = small(bush_enabled=True, bush_cap=0.1, bush_bite=0.0)       # 곧 차고, 아무도 안 뜯는다
    w = World(cfg)
    quiet(w)
    w.run(steps)
    s = w.s
    st = w.summary()
    total = cfg.bush_n * cfg.bush_regrow * steps
    assert st["bush_in"] + st["bush_over"] == pytest.approx(total, rel=1e-9)         # 총주입 = bush_n × bush_regrow × 스텝
    assert st["bush_over"] > 0.0
    j = by_k(w)
    assert (s.f_energy[j] <= cfg.bush_cap + 1e-12).all() and s.f_energy[j].max() == pytest.approx(cfg.bush_cap)
    assert st["bush_stock"] == pytest.approx(st["bush_in"], rel=1e-9)
    assert st["bush_eaten"] == 0.0 and st["bush_lost"] == 0.0     # (quiet가 에너지를 손으로 올렸으므로 장부 잔차는 여기서 안 본다)
    # 상한이 높으면(안 넘으면) 전부 덤불로 간다
    w2 = World(small(bush_enabled=True, bush_bite=0.0))
    quiet(w2)
    w2.run(steps)
    assert w2.summary()["bush_over"] == 0.0 and w2.summary()["bush_in"] == pytest.approx(total, rel=1e-9)


def test_overflow_goes_into_ordinary_food_inflow_budget():
    w = stage(bush_cap=0.0, bush_bite=0.0)
    s = w.s
    j = by_k(w)
    assert (s.f_energy[j] == 0.0).all()
    b0 = float(s.budget[0])
    over0 = float(s.bush_tot[k.BT_OVER])
    bl.bush_pass(w.step_no, s, w.fp, w.ip)
    assert float(s.bush_tot[k.BT_OVER]) - over0 == pytest.approx(32 * w.cfg.bush_regrow, rel=1e-12)
    assert float(s.budget[0]) - b0 == pytest.approx(32 * w.cfg.bush_regrow, rel=1e-12)


def test_scatter_arm_puts_the_same_total_into_ordinary_food():
    steps = 80
    w = World(small(bush_enabled=True, bush_arm="scatter"))
    w.run(steps)
    st = w.summary()
    assert st["bush_in"] == 0.0 and st["bush_stock"] == 0.0 and st["bush_n_bushes"] == 0
    assert st["bush_over"] == pytest.approx(w.cfg.bush_n * w.cfg.bush_regrow * steps, rel=1e-9)
    assert rel_residual(w) < 1e-9


# ---------------------------------------------------------------- 뜯기: 혼자면 통째로 · 둘이면 반씩
def _near(w, j, i, dx=0.0):
    w.s.x[i] = (w.s.fx[j] + dx) % w.cfg.world_w
    w.s.y[i] = w.s.fy[j]
    w.s.vx[i] = w.s.vy[i] = 0.0


def _bite_world(stock=2.0):
    w = stage()
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = stock
    others = np.flatnonzero(s.alive)
    return w, jj, others


def test_solo_takes_full_bite_two_share_half():
    w, jj, ids = _bite_world()
    s = w.s
    a, b, c = (int(v) for v in ids[:3])
    bite = w.cfg.bush_bite
    solo0, shared0 = float(s.bush_tot[k.BT_SOLO]), float(s.bush_tot[k.BT_SHARED])     # 첫 스텝에 자연히 뜯은 몫
    s.energy[a] = 1.0
    _near(w, jj, a)
    e0 = float(s.f_energy[jj])
    n0 = int(s.n_meal[a])
    c0 = int(s.counters[k.C_EATEN])
    eaten0 = float(s.eaten[a])
    bl.bush_eat(0, s, w.fp, w.ip)
    assert s.energy[a] == pytest.approx(1.0 + bite, rel=1e-12)
    assert e0 - float(s.f_energy[jj]) == pytest.approx(bite, rel=1e-12)
    # 개체 쪽 기록은 보통 먹기와 같다
    assert int(s.n_meal[a]) == n0 + 1 and float(s.eaten[a]) - eaten0 == pytest.approx(bite) and s.ate[a] == 1.0
    assert int(s.counters[k.C_EATEN]) == c0 + 1
    st = bl.bush_stats(s)
    assert st["solo"] == solo0 + 1.0 and st["shared"] == shared0
    # 둘이면 반씩
    s.energy[a] = 1.0
    s.energy[b] = 1.0
    _near(w, jj, b, 1.0)
    e1 = float(s.f_energy[jj])
    bl.bush_eat(1, s, w.fp, w.ip)
    assert s.energy[a] == pytest.approx(1.0 + bite / 2, rel=1e-12) and s.energy[b] == pytest.approx(1.0 + bite / 2, rel=1e-12)
    assert e1 - float(s.f_energy[jj]) == pytest.approx(bite, rel=1e-12)
    st = bl.bush_stats(s)
    assert st["solo"] == solo0 + 1.0 and st["shared"] == shared0 + 2.0
    # 셋이면 삼분의 일
    s.energy[[a, b, c]] = 1.0
    _near(w, jj, c, -1.0)
    bl.bush_eat(2, s, w.fp, w.ip)
    assert s.energy[c] == pytest.approx(1.0 + bite / 3, rel=1e-12)
    assert bl.bush_stats(s)["shared"] == shared0 + 5.0


def test_short_stock_is_split_and_far_or_full_or_asleep_do_not_bite():
    w, jj, ids = _bite_world(stock=0.01)
    s = w.s
    a, b, far, full, asleep = (int(v) for v in ids[:5])
    for i in (a, b, far, asleep):
        s.energy[i] = 1.0
    _near(w, jj, a)
    _near(w, jj, b, 1.0)
    _near(w, jj, asleep, 0.5)
    s.asleep[asleep] = 1.0
    _near(w, jj, full, 0.5)
    s.energy[full] = w.cfg.e_max                 # e_max에 닿은 몸은 안 먹는다
    s.x[far] = (s.fx[jj] + w.cfg.bush_reach + 0.5) % w.cfg.world_w
    s.y[far] = s.fy[jj]
    e_full = float(s.energy[full])
    bl.bush_eat(0, s, w.fp, w.ip)
    assert s.energy[a] == pytest.approx(1.005, rel=1e-12) and s.energy[b] == pytest.approx(1.005, rel=1e-12)
    assert s.f_energy[jj] == pytest.approx(0.0, abs=1e-15)
    assert s.energy[far] == 1.0 and s.energy[asleep] == 1.0 and s.energy[full] == e_full


def _single_world(stock=2.0):
    w = stage(bush_single=True)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = stock
    s.f_otag[j] = -1
    return w, jj, np.flatnonzero(s.alive)


def test_single_one_eater_nearest_claims_and_owner_keeps():
    w, jj, ids = _single_world()
    s = w.s
    a, b, c = (int(v) for v in ids[:3])
    bite = w.cfg.bush_bite
    s.energy[[a, b, c]] = 1.0
    _near(w, jj, a, 1.5)
    _near(w, jj, b, 0.5)                          # b가 가장 가깝다
    _near(w, jj, c, -1.0)
    e0 = float(s.f_energy[jj])
    solo0 = float(s.bush_tot[k.BT_SOLO])
    bl.bush_eat(5, s, w.fp, w.ip)
    assert s.energy[b] == pytest.approx(1.0 + bite, rel=1e-12) and s.energy[a] == 1.0 and s.energy[c] == 1.0
    assert e0 - float(s.f_energy[jj]) == pytest.approx(bite, rel=1e-12)          # 덤불이 주는 총량은 나눠 뜯기와 같다
    assert int(s.f_otag[jj]) == int(s.ids[b]) and s.bush_tot[k.BT_SOLO] == solo0 + 1.0
    # 주인은 더 가까운 개체가 와도 자리를 지킨다
    _near(w, jj, a, 0.1)
    bl.bush_eat(6, s, w.fp, w.ip)
    assert s.energy[b] == pytest.approx(1.0 + 2 * bite, rel=1e-12) and s.energy[a] == 1.0
    assert int(s.f_otag[jj]) == int(s.ids[b])
    # 주인이 잠들면 가장 가까운 개체가 새 주인
    s.asleep[b] = 1.0
    bl.bush_eat(7, s, w.fp, w.ip)
    assert s.energy[a] == pytest.approx(1.0 + bite, rel=1e-12) and int(s.f_otag[jj]) == int(s.ids[a])
    # 깨어나도 자리는 새 주인의 것
    s.asleep[b] = 0.0
    bl.bush_eat(8, s, w.fp, w.ip)
    assert s.energy[a] == pytest.approx(1.0 + 2 * bite, rel=1e-12) and int(s.f_otag[jj]) == int(s.ids[a])
    # 아무도 못 뜯으면 주인이 없어진다
    s.energy[[a, b, c]] = w.cfg.e_max
    bl.bush_eat(9, s, w.fp, w.ip)
    assert int(s.f_otag[jj]) == -1


def test_single_owner_hit_last_step_loses_the_bush_for_one_step():
    w, jj, ids = _single_world()
    s = w.s
    a, b = (int(v) for v in ids[:2])
    bite = w.cfg.bush_bite
    s.energy[[a, b]] = 1.0
    _near(w, jj, a, 0.2)
    _near(w, jj, b, 1.0)
    bl.bush_eat(5, s, w.fp, w.ip)
    assert int(s.f_otag[jj]) == int(s.ids[a])
    s.touch[a] = k.TOUCH_HIT                      # 지난 스텝의 공격에 맞았다
    stock = s.f_energy.copy()
    bl.bush_pass(6, s, w.fp, w.ip)
    assert int(s.f_otag[jj]) == -1 and s.f_ax[jj] == float(s.ids[a]) and s.f_ay[jj] == 7.0
    s.f_energy[:] = stock
    ea, eb = float(s.energy[a]), float(s.energy[b])
    bl.bush_eat(6, s, w.fp, w.ip)                 # 맞은 개체는 더 가까워도 이 스텝에 못 뜯는다 — 곁의 개체가 차지한다
    assert s.energy[a] == ea and s.energy[b] == pytest.approx(eb + bite, rel=1e-12)
    assert int(s.f_otag[jj]) == int(s.ids[b])
    s.touch[a] = 0.0
    bl.bush_pass(7, s, w.fp, w.ip)
    s.f_energy[:] = stock
    bl.bush_eat(7, s, w.fp, w.ip)                 # 다음 스텝에는 막힘이 풀리지만 자리는 새 주인의 것
    assert s.energy[a] == ea and int(s.f_otag[jj]) == int(s.ids[b])
    # 그냥 닿기만 한 주인은 자리를 안 잃는다
    s.touch[b] = 1.0
    bl.bush_pass(8, s, w.fp, w.ip)
    assert int(s.f_otag[jj]) == int(s.ids[b])


def test_single_world_run_ledger_resume_and_switch_off():
    cfg = small(bush_enabled=True, bush_single=True, bush_n=64, bush_regrow=0.05, conflict_enabled=True)
    w = World(cfg)
    w.run(200)
    st = w.summary()
    assert st["bush_eaten"] > 0.0 and st["bush_shared"] == 0.0 and st["bush_solo"] > 0.0
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-9)
    assert rel_residual(w) < 1e-9
    assert (w.s.f_otag[bushes(w)] >= 0).any()
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(cfg, populate=False)
    assert w2.load_arrays(arrays)
    w.run(60)
    w2.run(60)
    assert w2.state_hash() == w.state_hash()
    w.set_config(Config.from_dict({**cfg.to_dict(), "bush_single": False}))
    j = bushes(w)
    assert (w.s.f_otag[j] == -1).all() and not w.s.f_ax[j].any() and not w.s.f_ay[j].any()
    w.run(30)
    assert w.summary()["bush_shared"] > 0.0 and rel_residual(w) < 1e-9


def test_tenure_regrow_rises_with_held_steps_and_total_inflow_is_the_same():
    w = stage(bush_single=True, bush_tenure_steps=40, bush_tenure_lo=0.25)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    s.f_otag[j] = -1
    jj = int(j[0])
    ids = np.flatnonzero(s.alive)
    a, b = int(ids[0]), int(ids[1])
    reg = w.cfg.bush_regrow
    n = len(j)

    def regrow_at(t):
        e0 = float(s.f_energy[jj]); in0 = float(s.bush_tot[k.BT_IN]); ov0 = float(s.bush_tot[k.BT_OVER]); b0 = float(s.budget[0])
        bl.bush_pass(t, s, w.fp, w.ip)
        got = float(s.f_energy[jj]) - e0
        # 덤불에 들어간 몫 + 흩어진 먹이 유입으로 넘긴 몫 = 늘 bush_n × bush_regrow
        d_in = float(s.bush_tot[k.BT_IN]) - in0; d_ov = float(s.bush_tot[k.BT_OVER]) - ov0
        assert d_in + d_ov == pytest.approx(n * reg, rel=1e-12) and float(s.budget[0]) - b0 == pytest.approx(d_ov, rel=1e-12)
        s.f_energy[j] = 0.0
        return got

    assert regrow_at(10) == pytest.approx(0.25 * reg, rel=1e-12)          # 주인 없음: 아래 끝
    s.energy[[a, b]] = 1.0
    _near(w, jj, a, 0.2)
    _near(w, jj, b, 1.0)
    s.f_energy[jj] = 1.0
    bl.bush_eat(10, s, w.fp, w.ip)
    assert int(s.f_otag[jj]) == int(s.ids[a]) and int(s.f_born[jj]) == 10
    assert regrow_at(11) == pytest.approx(reg * (0.25 + 0.75 * 1 / 40), rel=1e-12)
    assert regrow_at(30) == pytest.approx(reg * (0.25 + 0.75 * 20 / 40), rel=1e-12)
    assert regrow_at(50) == pytest.approx(reg, rel=1e-12) and regrow_at(500) == pytest.approx(reg, rel=1e-12)
    # 주인이 그대로 뜯으면 지킨 길이는 이어진다
    s.f_energy[jj] = 1.0
    bl.bush_eat(60, s, w.fp, w.ip)
    assert int(s.f_born[jj]) == 10
    # 맞아서 쫓겨나면 그 스텝부터 아래 끝, 새 주인은 처음부터
    s.touch[a] = k.TOUCH_HIT
    assert regrow_at(61) == pytest.approx(0.25 * reg, rel=1e-12) and int(s.f_otag[jj]) == -1
    s.f_energy[jj] = 1.0
    bl.bush_eat(61, s, w.fp, w.ip)
    assert int(s.f_otag[jj]) == int(s.ids[b]) and int(s.f_born[jj]) == 61
    assert regrow_at(71) == pytest.approx(reg * (0.25 + 0.75 * 10 / 40), rel=1e-12)


def test_tenure_world_run_ledger_resume_and_config_checks():
    cfg = small(bush_enabled=True, bush_single=True, bush_tenure_steps=30, bush_n=64, bush_regrow=0.05, conflict_enabled=True)
    w = World(cfg)
    w.run(200)
    st = w.summary()
    assert st["bush_eaten"] > 0.0 and st["bush_over"] > 0.0
    assert st["bush_in"] + st["bush_over"] == pytest.approx(200 * 64 * 0.05, rel=1e-9)
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-9)
    assert rel_residual(w) < 1e-9
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(cfg, populate=False)
    assert w2.load_arrays(arrays)
    w.run(60)
    w2.run(60)
    assert w2.state_hash() == w.state_hash()
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_tenure_steps=30)                 # bush_single 없이는 못 켠다
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_single=True, bush_tenure_lo=1.5)


def test_commons_regrow_follows_stock_and_total_inflow_is_the_same():
    """공유지: 남은 양이 적을수록 덜 자란다(lo배 → 1배) · 덜 들어간 몫은 흩어진 먹이 유입으로 — 총주입은 늘 bush_n × bush_regrow."""
    w = stage(bush_commons_knee=0.5, bush_commons_lo=0.25)
    s = w.s
    j = by_k(w)
    jj = int(j[0])
    reg = w.cfg.bush_regrow
    n = len(j)

    def regrow_with(stock, t):
        s.f_energy[j] = stock
        in0 = float(s.bush_tot[k.BT_IN]); ov0 = float(s.bush_tot[k.BT_OVER]); b0 = float(s.budget[0])
        bl.bush_pass(t, s, w.fp, w.ip)
        d_in = float(s.bush_tot[k.BT_IN]) - in0; d_ov = float(s.bush_tot[k.BT_OVER]) - ov0
        assert d_in + d_ov == pytest.approx(n * reg, rel=1e-12) and float(s.budget[0]) - b0 == pytest.approx(d_ov, rel=1e-12)
        return float(s.f_energy[jj]) - stock

    assert regrow_with(0.0, 10) == pytest.approx(0.25 * reg, rel=1e-12)
    assert regrow_with(0.25, 11) == pytest.approx(reg * (0.25 + 0.75 * 0.5), rel=1e-9)
    assert regrow_with(0.5, 12) == pytest.approx(reg, rel=1e-9) and regrow_with(2.0, 13) == pytest.approx(reg, rel=1e-9)
    # 세계에서 돌려도 장부가 맞고, 꺼 둔 세계(knee 0)와는 다르게 흐른다
    cfg = small(bush_enabled=True, bush_n=64, bush_regrow=0.05, bush_commons_knee=0.5)
    w2 = World(cfg)
    w2.run(200)
    st = w2.summary()
    assert st["bush_over"] > 0.0 and st["bush_in"] + st["bush_over"] == pytest.approx(200 * 64 * 0.05, rel=1e-9)
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-9)
    assert rel_residual(w2) < 1e-9
    with pytest.raises(ValueError):
        small(bush_enabled=True, bush_commons_lo=1.5)


def test_body_room_limits_the_bite_and_empty_bush_gives_nothing():
    w, jj, ids = _bite_world()
    s = w.s
    a, b = int(ids[0]), int(ids[1])
    s.energy[a] = w.cfg.e_max - 0.004
    s.energy[b] = 1.0
    _near(w, jj, a)
    _near(w, jj, b, 1.0)
    bl.bush_eat(0, s, w.fp, w.ip)
    assert s.energy[a] == pytest.approx(w.cfg.e_max, rel=1e-12)                 # 남은 자리 0.004까지만
    assert s.energy[b] == pytest.approx(1.0 + w.cfg.bush_bite / 2, rel=1e-12)  # 몫은 둘로 나눈 그대로(남는 몫은 덤불에 남는다)
    s.f_energy[jj] = 0.0
    e = float(s.energy[b])
    bl.bush_eat(1, s, w.fp, w.ip)
    assert s.energy[b] == e


def test_bush_bite_is_recorded_in_taste_memory():
    w = World(small("stage2", "taste", bush_enabled=True))
    w.run(1)
    quiet(w)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = 2.0
    a = int(np.flatnonzero(s.alive)[0])
    s.energy[a] = 1.0
    _near(w, jj, a)
    m0 = float(s.taste_m[a, 0])
    bl.bush_eat(0, s, w.fp, w.ip)
    assert float(s.taste_m[a, 0]) > m0          # 먹은 모양(+)의 기억이 결과(+1) 쪽으로 움직인다


def test_ordinary_eat_skips_bush_cells():
    w, jj, ids = _bite_world()
    s = w.s
    a = int(ids[0])
    s.energy[a] = 1.0
    _near(w, jj, a)
    k.eat(0, s, w.fp, w.ip)
    assert s.f_alive[jj] and s.f_kind[jj] == k.KIND_BUSH and s.f_energy[jj] == 2.0 and s.energy[a] == 1.0


# ---------------------------------------------------------------- 장부 · 통계 항등식
def test_ledger_closes_and_statistics_identity_holds():
    w = World(small(bush_enabled=True, bush_n=64, bush_regrow=0.05))
    w.run(300)
    st = w.summary()
    assert st["bush_eaten"] > 0.0 and st["bush_in"] > 0.0
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-9)
    assert st["bush_solo"] + st["bush_shared"] > 0.0
    assert rel_residual(w) < 1e-9
    assert w.s.counters[k.C_NFOOD] == int(w.s.f_alive.sum())


def test_meteor_leaves_bush_cells_but_empties_them():
    w = stage(bush_bite=0.0)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 1.0
    jj = int(j[0])
    x, y = float(s.fx[jj]), float(s.fy[jj])
    inside = [int(q) for q in j if np.hypot(*(np.minimum(abs(s.fx[q] - x), 128 - abs(s.fx[q] - x)),
                                                np.minimum(abs(s.fy[q] - y), 128 - abs(s.fy[q] - y)))) <= 20.0]
    assert jj in inside
    lost0 = float(s.ledger[k.L_LOST])
    w.strike(x, y, 20.0, kill=0.0, burn_food=True)
    assert len(bushes(w)) == 32 and (s.f_energy[inside] == 0.0).all()
    assert float(s.ledger[k.L_LOST]) - lost0 >= len(inside) * 1.0 - 1e-12
    assert w.summary()["bush_lost"] == pytest.approx(len(inside) * 1.0, rel=1e-12)
    w.run(5)        # (칸의 든 양을 손으로 올렸으므로 항등식 · 장부 잔차는 여기서 안 본다)
    assert len(bushes(w)) == 32


# ---------------------------------------------------------------- 사라지지 않는다: 썩기 · 들기 · 상한 · 밀어내기
def test_spoil_carry_and_eviction_never_touch_bushes():
    w = stage("ext", carry_enabled=True, spoil_enabled=True, spoil_after=0, spoil_rate=0.3, pile_enabled=True,
              food_cap_replace=True, bush_bite=0.0)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 1.0
    s.f_born[j] = -10 ** 6
    k.spoil_food(w.step_no, s, w.fp, w.ip, 1.0)
    assert (s.f_energy[j] == 1.0).all() and len(bushes(w)) == 32                     # 안 썩는다
    # 들 수 없다: 개체를 덤불 위에 세우고 들기 출력을 켠다
    jj = int(j[0])
    a = int(np.flatnonzero(s.alive)[0])
    s.act[:, ACT_CARRY] = 1.0
    _near(w, jj, a)
    s.a_held[:] = -1
    k.build_grid(s.fx, s.fy, s.f_alive, 1.0 / w.cfg.cell, int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.f_start, s.f_items, s.cursor)
    k.carry(w.step_no, s, w.fp, w.ip)
    assert (s.f_holder[j] == -1).all()
    # 가장 오래된 것 밀어내기 · 저장 칸 밀어내기: 덤불만 있으면 치울 것이 없다
    keep = s.f_alive & (s.f_kind == k.KIND_BUSH)
    s.f_alive[:] = keep
    for field_cap in (0, 1):
        assert not k._evict_oldest(s, field_cap) and not k.evict_stored(s, field_cap)
    assert len(bushes(w)) == 32
    # 덤불 칸은 먹이 상한 셈에 안 든다
    assert int(s.bush_tot[k.BT_SLOTS]) == 32


def test_bush_cells_do_not_eat_into_the_food_cap():
    cap = 60
    w = World(small(bush_enabled=True, food_cap=cap, food_inflow=20.0, bush_bite=0.0))
    quiet(w)
    w.run(40)
    s = w.s
    ordinary = int((s.f_alive & (s.f_kind != k.KIND_BUSH)).sum())
    assert ordinary >= cap - 10 and len(bushes(w)) == 32       # 보통 먹이는 덤불 32칸을 뺀 자리가 아니라 상한 전부를 쓴다
    assert s.counters[k.C_NFOOD] == int(s.f_alive.sum())


def test_bush_and_pile_and_deposit_together_keep_ledger_closed():
    w = World(small(bush_enabled=True, pile_enabled=True, bush_regrow=0.05))
    w.s.bout[:, ACT_DEPOSIT] = 5.0
    w.run(250)
    assert rel_residual(w) < 1e-9 and len(bushes(w)) == 32
    st = w.summary()
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-9)
    assert st["pile_deposited"] > 0.0


# ---------------------------------------------------------------- 저장 · 이어 읽기 · 켜고 끄기
def test_resume_from_saved_arrays_matches_continuous_run():
    cfg = small(bush_enabled=True, bush_regrow=0.05)
    w = World(cfg)
    w.run(120)
    arrays = {n: v.copy() for n, v in w.state_arrays().items()}
    w2 = World(cfg, populate=False)
    assert w2.load_arrays(arrays)
    assert w2.state_hash() == w.state_hash()
    w.run(60)
    w2.run(60)
    assert w2.state_hash() == w.state_hash()
    assert np.array_equal(w.s.bush_tot, w2.s.bush_tot)


def test_switching_on_from_an_old_off_checkpoint_places_bushes():
    old = World(small())
    old.run(80)
    arrays = {n: v.copy() for n, v in old.state_arrays().items()}
    # 꺼진 체크포인트를 읽어 덤불을 켜고 갈라 돌린다
    w = World(small(bush_enabled=True), populate=False)
    assert w.load_arrays(arrays)
    w.run(40)
    xs, ys = bl.bush_xy(w.cfg)
    j = by_k(w)
    assert len(j) == 32 and np.array_equal(w.s.fx[j], xs) and np.array_equal(w.s.fy[j], ys)
    assert rel_residual(w) < 1e-9
    # 같은 일을 실행 중 set_config로도
    v = World(small())
    v.run(60)
    v.set_config(small(bush_enabled=True))
    v.run(40)
    assert len(bushes(v)) == 32 and rel_residual(v) < 1e-9
    # 꺼진 채 이어 돈 것과 켠 갈래는 같은 체크포인트에서 갈라진다(꺼진 쪽은 덤불이 없다)
    c = World(small(), populate=False)
    assert c.load_arrays(arrays)
    c.run(40)
    assert len(bushes(c)) == 0


def test_switch_off_turns_stocked_bushes_into_corpses_and_drops_empty_ones():
    w = stage(bush_bite=0.0)
    s = w.s
    j = by_k(w)
    s.f_energy[j[:10]] = 0.5
    s.f_energy[j[10:]] = 0.0
    w.set_config(small(bush_enabled=False))
    assert len(bushes(w)) == 0
    assert int((s.f_alive & (s.f_kind == k.KIND_CORPSE)).sum()) >= 10
    assert s.counters[k.C_NFOOD] == int(s.f_alive.sum())
    w.run(30)
    assert s.counters[k.C_NFOOD] == int(s.f_alive.sum())
    with pytest.raises(ValueError):
        w2 = World(small(bush_enabled=True))
        w2.set_config(small(bush_enabled=True, bush_n=16))


def test_bush_n_grows_in_place():
    """켠 채로 bush_n을 늘리면 옛 덤불(자리 · 든 양)은 그대로 있고 새 k만 든 양 0으로 놓인다. 총주입 = 새 bush_n × bush_regrow."""
    w = World(small(bush_enabled=True, bush_n=8, seed=3))
    w.run(20)
    s = w.s
    old = {int(s.f_owner[j]): (float(s.fx[j]), float(s.fy[j])) for j in bushes(w)}
    assert len(old) == 8
    w.set_config(small(bush_enabled=True, bush_n=16, bush_regrow=0.006, seed=3))
    before = w.summary()
    w.run(10)
    new = {int(s.f_owner[j]): (float(s.fx[j]), float(s.fy[j])) for j in bushes(w)}
    assert len(new) == 16 and all(new[kk] == old[kk] for kk in old)
    xs, ys = bl.bush_xy(w.cfg)
    assert all(new[kk] == (xs[kk], ys[kk]) for kk in range(16))
    st = w.summary()
    got = (st["bush_in"] + st["bush_over"]) - (before["bush_in"] + before["bush_over"])
    assert got == pytest.approx(16 * 0.006 * 10, rel=1e-9)


# ---------------------------------------------------------------- 설정 검사
def test_config_validation():
    with pytest.raises(ValueError):
        small(bush_arm="nope")
    with pytest.raises(ValueError):
        small(bush_n=-1)
    with pytest.raises(ValueError):
        small(bush_bite=-0.1)
    cfg = small().with_overrides(["bush_enabled=1", "bush_arm=scatter", "bush_n=8"])
    assert cfg.bush_enabled and cfg.bush_arm == "scatter" and cfg.bush_n == 8
    p = bl.pack_bush_params(cfg)
    assert p[bl.BP_ENABLED] == 1.0 and int(p[bl.BP_ARM]) == bl.ARM_SCATTER and p[bl.BP_N] == 8.0
    d = Config()
    assert (d.bush_enabled, d.bush_arm, d.bush_n, d.bush_regrow, d.bush_cap, d.bush_reach, d.bush_bite) == (
        False, "bush", 32, 0.012, 4.0, 3.0, 0.03)


# ---------------------------------------------------------------- 저마다 뜯기(bush_pick)
def test_pick_each_takes_own_rate_and_crowding_does_not_cut_it():
    w = stage(bush_pick=0.02)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = 2.0
    a, b, c = (int(v) for v in np.flatnonzero(s.alive)[:3])
    for i, dx in ((a, 0.0), (b, 1.0), (c, -1.0)):
        s.energy[i] = 1.0
        _near(w, jj, i, dx)
    e0 = float(s.f_energy[jj])
    bl.bush_eat(0, s, w.fp, w.ip)
    assert [float(s.energy[i]) for i in (a, b, c)] == pytest.approx([1.02] * 3, rel=1e-12)
    assert e0 - float(s.f_energy[jj]) == pytest.approx(0.06, rel=1e-6)


def test_pick_short_stock_split_does_not_favor_low_slots_and_room_is_kept():
    w = stage(bush_pick=0.02)
    s = w.s
    j = by_k(w)
    s.f_energy[j] = 0.0
    jj = int(j[0])
    s.f_energy[jj] = 0.03
    a, b, c = (int(v) for v in np.flatnonzero(s.alive)[:3])
    for i, dx in ((a, 0.0), (b, 1.0), (c, -1.0)):
        _near(w, jj, i, dx)
    s.energy[a] = s.energy[b] = 1.0
    s.energy[c] = w.cfg.e_max - 0.01          # 남은 자리 0.01 → 원하는 양 0.01
    bl.bush_eat(0, s, w.fp, w.ip)
    # 원하는 양 0.02 · 0.02 · 0.01, 든 양 0.03 → 0.6배씩
    assert float(s.energy[a]) - 1.0 == pytest.approx(0.012, rel=1e-5)
    assert float(s.energy[b]) - 1.0 == pytest.approx(0.012, rel=1e-5)
    assert float(s.energy[c]) - (w.cfg.e_max - 0.01) == pytest.approx(0.006, rel=1e-5)
    assert 0.0 <= float(s.f_energy[jj]) < 1e-6


def test_pick_world_run_keeps_ledger_closed_and_rejects_owner_rules():
    w = World(small(bush_enabled=True, bush_n=64, bush_regrow=0.05, bush_pick=0.03))
    w.run(300)
    st = w.summary()
    assert st["bush_eaten"] > 0.0
    assert st["bush_in"] - st["bush_eaten"] - st["bush_lost"] == pytest.approx(st["bush_stock"], abs=1e-6)
    assert rel_residual(w) < 1e-9
    for bad in (dict(bush_single=True), dict(bush_twokey_steps=5)):
        with pytest.raises(ValueError):
            small(bush_enabled=True, bush_pick=0.02, **bad)
