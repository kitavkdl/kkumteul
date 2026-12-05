"""도구(돌 · 막대기) 시험: 꺼짐 = 옛 세계, 먹이 규칙에서 빠짐(안 먹힘 · 안 썩음 · 안 치워짐 · 수 보존), 들기 출력으로 집고 놓음 · 손 감각 · 시야 값,
도구 든 치기의 피해 배수(사람 · 동물), 막대기의 닿는 거리, 장부, 저장 · 이어 읽기, 도구 없는 옛 체크포인트에서 켜기.

    python3 -m pytest -q tests/test_tools.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import animals as an  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul import tool as tl  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_CARRY, ACT_REPRO, EXT_CARRY  # noqa: E402
from kkumteul.world import World  # noqa: E402

TOOL = dict(carry_enabled=True, tool_enabled=True, tool_stone_n=3, tool_stick_n=3)


def cfg_of(**kw):
    """돌 3 · 막대기 3이 놓이는 작은 세계(먹이 · 사냥감 유입 없음 · 개체 둘)."""
    base = dict(prey_enabled=True, init_agents=2, min_agents=0, food_inflow=0.0, **TOOL)
    return small("stage3", "conflict", "ext", **{**base, **kw})


def tools(s):
    return np.flatnonzero(s.f_alive & k.tool_mask(s.f_kind))


def put(w, kind, x, y):
    """도구(또는 먹이) 한 칸을 손으로 놓고 칸 번호를 돌려준다(에너지 0이라 장부는 그대로)."""
    before = w.s.f_alive.copy()
    assert k._place_food(w.s, x, y, 0.0, kind, w.step_no, int(w.cfg.field_cap))
    return int(np.flatnonzero(w.s.f_alive & ~before)[0])


def hold(w, i, j):
    w.s.a_held[i], w.s.f_holder[j] = j, i


def fix_out(w, i, carry):
    """개체 i의 출력을 편향으로만 정한다(마음이 꺼져 있으면 출력 = tanh(편향)). 번식은 끄고 멈춰 세운다."""
    s = w.s
    s.Wout[i] = 0.0
    s.bout[i] = 0.0
    s.bout[i, ACT_REPRO] = -5.0
    s.bout[i, ACT_CARRY] = carry
    s.vx[i] = s.vy[i] = 0.0


def grid(w):
    s, fp, ip = w.s, w.fp, w.ip
    gw, gh, inv = int(ip[k.Q_GW]), int(ip[k.Q_GH]), fp[k.P_INV_CELL]
    k.build_grid(s.x, s.y, s.alive, inv, gw, gh, s.a_start, s.a_items, s.cursor)
    k.build_grid(s.fx, s.fy, s.f_alive, inv, gw, gh, s.f_start, s.f_items, s.cursor)


def pair(w, dist):
    """산 개체 둘을 dist 떨어뜨려 놓는다(둘 다 에너지 3, 아무 출력 없음)."""
    s = w.s
    i, j = (int(q) for q in np.flatnonzero(s.alive)[:2])
    s.x[i], s.y[i], s.x[j], s.y[j] = 100.0, 100.0, 100.0 + dist, 100.0
    for q in (i, j):
        s.energy[q] = 3.0
    s.act[:] = 0
    return i, j


# ---------------------------------------------------------------- ① 꺼짐 = 옛 세계
def test_off_world_has_no_tools():
    w = World(small("stage3", "conflict", "ext", carry_enabled=True, init_agents=20, food_cap=100))
    w.run(60)
    assert not w.cfg.tool_enabled and len(tools(w.s)) == 0
    assert w.s.counters[k.C_NTOOL] == 0 and w.s.counters[k.C_TOOL_HITS] == 0
    assert not w.s.tool_p[k.TP_ON] and w.s.tool_p[k.TP_STRIKE] == 1.0 and w.s.tool_p[k.TP_REACH] == 0.0
    assert "tool_hits" not in w.summary(window=False)               # 꺼진 세계의 통계 줄은 그대로
    assert w.cfg.food_slots == w.cfg.food_cap + w.cfg.max_agents      # 꺼짐 = 옛 먹이 배열 크기(못 박힌 해시 시험이 나머지를 지킨다)


def test_config_checks():
    with pytest.raises(ValueError, match="carry_enabled"):
        small("stage3", "conflict", "ext", tool_enabled=True)
    with pytest.raises(ValueError, match="cell"):
        cfg_of(tool_stick_reach=6.0)                                  # 2 + 0.5 + 6 > cell 8: 이웃 격자 3 × 3칸이 놓친다
    assert cfg_of().food_slots == small("ext").food_slots + 6


# ---------------------------------------------------------------- ② 먹이 규칙에서 빠짐
def test_tools_placed_by_seed_and_never_eaten_spoiled_or_evicted():
    cfg = cfg_of(init_agents=30, min_agents=5, food_inflow=3.0, food_cap=40, food_cap_replace=True, spoil_enabled=True, spoil_after=5,
                 spoil_rate=0.05, spoil_min_frac=0.96, e_start=0.2)
    w = World(cfg)
    w.run(1)
    j = tools(w.s)
    assert len(j) == 6 and w.s.counters[k.C_NTOOL] == 6
    assert sorted(w.s.f_owner[j]) == list(range(6))
    assert (w.s.f_kind[j][np.argsort(w.s.f_owner[j])] == [k.KIND_STONE] * 3 + [k.KIND_STICK] * 3).all()
    for q in j:                                                       # 자리는 (seed, 번호)만으로 정해진다
        kk = int(w.s.f_owner[q])
        assert (w.s.fx[q], w.s.fy[q]) == tuple(float(v) for v in tl.tool_target(np.int64(cfg.seed), np.int64(kk), cfg.world_w, cfg.world_h))
    pos0 = (w.s.fx[j].copy(), w.s.fy[j].copy())
    for q in j:                                                       # 굶은 개체들을 도구 위에 세워 먹이려 든다
        a = int(np.flatnonzero(w.s.alive)[q % 20])
        w.s.x[a], w.s.y[a] = w.s.fx[q], w.s.fy[q]
        w.s.energy[a] = 0.1
    w.run(300)
    j2 = tools(w.s)
    assert sorted(j2) == sorted(j) and w.s.counters[k.C_NTOOL] == 6          # 수 보존: 안 먹히고 · 안 썩고 · 안 치워지고 · 다시 놓이지도 않았다
    assert (w.s.f_energy[j2] == 0.0).all() and (w.s.f_born[j2] == w.s.f_born[j]).all()
    assert (w.s.fx[j2] == pos0[0]).all() and (w.s.fy[j2] == pos0[1]).all()  # 안 든 도구는 그 자리 그대로
    assert w.s.counters[k.C_SPOILED] > 0                                    # 부패는 실제로 일어났다(먹이 쪽 — 도구만 건너뛴다)
    s = w.s
    assert s.counters[k.C_NFIELD] == int((s.f_alive & (s.f_dropped == 0) & ~k.always_edible_mask(s.f_kind) & ~k.tool_mask(s.f_kind)).sum())
    assert s.counters[k.C_NFOOD] == int(s.f_alive.sum())


def test_strike_meteor_leaves_tools_and_dead_holder_drops_tool():
    w = World(cfg_of())
    w.run(1)
    s = w.s
    j = tools(s)
    k.strike(w.step_no, s, w.fp, w.ip, float(s.fx[j[0]]), float(s.fy[j[0]]), 5.0, 0.0, True, 1, 0)    # 운석: 먹이를 태운다
    assert len(tools(s)) == 6 and s.counters[k.C_NTOOL] == 6
    i = int(np.flatnonzero(s.alive)[0])
    t = int(j[1])
    s.x[i], s.y[i] = 50.0, 60.0
    hold(w, i, t)
    k._remove(s, i, k.DEATH_STARVE, w.step_no, False, 0, int(w.ip[k.Q_FIELD_CAP]))
    assert s.a_held[i] == -1 and s.f_holder[t] == -1 and s.f_alive[t] and (s.fx[t], s.fy[t]) == (50.0, 60.0)


# ---------------------------------------------------------------- ③ 들기 · 손 감각 · 시야
def test_pick_drop_by_carry_output_and_held_sense():
    w = World(cfg_of(tool_stone_n=0, tool_stick_n=0))
    s = w.s
    i, _ = pair(w, 50.0)
    stone = put(w, k.KIND_STONE, 100.4, 100.0)
    stick = put(w, k.KIND_STICK, 100.0, 100.9)
    s.energy[i] = w.cfg.e_max + 1.0
    fix_out(w, i, 5.0)
    w.step()
    assert s.a_held[i] == stone and s.f_holder[stone] == i and s.f_holder[stick] == -1      # 가까운 것(돌)을 쥔다
    assert s.f_dropped[stone] == 0 and s.counters[k.C_NFIELD] == 0 and s.counters[k.C_CARRIES] == 1    # 도구는 들판 알이 아니라 수를 안 건드린다
    w.step()
    assert s.obs[i, w.cfg.ext_in0 + EXT_CARRY] == 0.5                  # 손 감각: 돌 0.5
    assert s.a_held[i] == stone                                        # 한 손: 든 채로 둘째 도구를 안 든다
    s.bout[i, ACT_CARRY] = -5.0
    w.step()
    assert s.a_held[i] == -1 and s.f_alive[stone] and (s.fx[stone], s.fy[stone]) == (s.x[i], s.y[i])
    assert len(tools(s)) == 2 and s.counters[k.C_NTOOL] == 2
    # 막대기 −0.5, 먹이 1.0, 빈손 0
    for kind, want in ((k.KIND_STICK, -0.5), (k.KIND_A, 1.0)):
        j = stick if kind == k.KIND_STICK else put(w, k.KIND_A, 100.0, 100.0)
        s.fx[j], s.fy[j] = s.x[i], s.y[i]
        hold(w, i, j)
        k.write_held(s.alive, s.a_held, s.f_kind, s.obs, w.cfg.ext_in0 + EXT_CARRY)
        assert s.obs[i, w.cfg.ext_in0 + EXT_CARRY] == want
        s.a_held[i], s.f_holder[j] = -1, -1
    k.write_held(s.alive, s.a_held, s.f_kind, s.obs, w.cfg.ext_in0 + EXT_CARRY)
    assert s.obs[i, w.cfg.ext_in0 + EXT_CARRY] == 0.0


def test_vision_values_differ_from_food():
    w = World(cfg_of(tool_stone_n=0, tool_stick_n=0))
    s = w.s
    a, _ = pair(w, 50.0)
    s.x[a], s.y[a], s.heading[a] = 100.0, 100.0, 0.0
    nsec = w.cfg.vision_sectors
    seen = {}
    for kind in (k.KIND_A, k.KIND_B, k.KIND_STONE, k.KIND_STICK):
        j = put(w, kind, 106.0, 100.0)
        grid(w)
        k.sense(w.step_no, s, w.fp, w.ip)
        v = s.obs[a, :nsec]
        seen[kind] = v[np.abs(v).argmax()]
        smell = float(s.obs[a, 2 * nsec + 6])                           # 냄새 칸(도구는 냄새가 없다)
        seen[("smell", kind)] = smell
        k._drop_food_slot(s, j, int(w.ip[k.Q_FIELD_CAP]))
    assert seen[k.KIND_A] > 0 and seen[k.KIND_B] == -seen[k.KIND_A]
    assert seen[k.KIND_STONE] == pytest.approx(0.5 * seen[k.KIND_A]) and seen[k.KIND_STICK] == pytest.approx(-0.5 * seen[k.KIND_A])
    assert seen[("smell", k.KIND_A)] > 0 and seen[("smell", k.KIND_STONE)] == 0.0 and seen[("smell", k.KIND_STICK)] == 0.0


# ---------------------------------------------------------------- ④ 피해 배수
def human_hit(w, i, j, held_kind=None, dist=1.5):
    """i가 j를 한 번 친다. 돌려주는 값: (j가 잃은 에너지, i의 에너지 변화, 장부 L_LOST 변화)."""
    s = w.s
    s.x[j] = s.x[i] + dist
    s.energy[i], s.energy[j] = 3.0, 3.0
    s.act[:] = 0
    s.act[i, ACT_ATTACK] = 1.0
    if held_kind is not None:
        t = put(w, held_kind, s.x[i], s.y[i])
        hold(w, i, t)
    grid(w)
    lost0 = s.ledger[k.L_LOST]
    st.attack(w.step_no, s, w.fs, w.isp)
    out = (3.0 - s.energy[j], s.energy[i] - 3.0, s.ledger[k.L_LOST] - lost0)
    if held_kind is not None:
        s.a_held[i], s.f_holder[t] = -1, -1
        k._drop_food_slot(s, t, int(w.ip[k.Q_FIELD_CAP]))
    return out


def test_human_strike_multiplier_and_ledger():
    w = World(cfg_of())
    cfg = w.cfg
    w.run(1)
    i, j = pair(w, 1.5)
    bare = human_hit(w, i, j)
    assert bare[0] == pytest.approx(cfg.attack_damage) and w.s.counters[k.C_TOOL_HITS] == 0
    for kind in (k.KIND_STONE, k.KIND_STICK):
        h0 = int(w.s.counters[k.C_TOOL_HITS])
        dmg, di, lost = human_hit(w, i, j, kind)
        assert dmg == pytest.approx(cfg.attack_damage * cfg.tool_strike_mult)
        assert di == pytest.approx(-cfg.attack_cost + dmg * cfg.attack_gain)          # 얻는 몫은 실제로 깎인 피해에 비례
        assert lost == pytest.approx(dmg * (1 - cfg.attack_gain))                      # 나머지는 장부 L_LOST: 에너지가 새로 안 생긴다
        assert w.s.counters[k.C_TOOL_HITS] == h0 + 1
    # 맞은 쪽 에너지가 모자라면 가진 것까지만(배수가 빼앗는 에너지를 만들지 않는다)
    w.s.act[:] = 0
    w.s.act[i, ACT_ATTACK] = 1.0
    t = put(w, k.KIND_STONE, w.s.x[i], w.s.y[i])
    hold(w, i, t)
    w.s.energy[j] = 0.05
    grid(w)
    st.attack(w.step_no, w.s, w.fs, w.isp)
    assert w.s.energy[j] == pytest.approx(0.0)


def test_animal_strike_multiplier():
    w = World(cfg_of())
    cfg, s = w.cfg, w.s
    w.run(1)
    i, _ = pair(w, 50.0)
    s.an_alive[:] = False

    def prey_at(dx):
        j = int(np.flatnonzero(~s.an_alive)[0])
        s.an_alive[j], s.an_kind[j] = True, an.ANIMAL_PREY
        s.an_x[j], s.an_y[j], s.an_heading[j] = s.x[i] + dx, s.y[i], 0.0
        s.an_hp[j], s.an_energy[j], s.an_tx[j], s.an_ty[j] = cfg.prey_hp, 0.0, s.an_x[j], s.an_y[j]
        s.an_rest[j] = cfg.prey_rest
        return j

    def hit(j, kind):
        s.act[:] = 0
        s.act[i, ACT_ATTACK] = 1.0
        t = None
        if kind is not None:
            t = put(w, kind, s.x[i], s.y[i])
            hold(w, i, t)
        hp0 = s.an_hp[j]
        an.attack_animals(w.step_no, s, w.fa, w.ia)
        hit_slot = int(s.a_hit[i])
        if t is not None:
            s.a_hit[i] = -1
            s.a_held[i], s.f_holder[t] = -1, -1
            k._drop_food_slot(s, t, int(w.ip[k.Q_FIELD_CAP]))
        return hp0 - s.an_hp[j], hit_slot

    j = prey_at(1.0)
    d0, _ = hit(j, None)
    assert d0 == pytest.approx(cfg.attack_damage)
    h0 = int(s.counters[k.C_TOOL_HITS])
    d1, _ = hit(j, k.KIND_STONE)
    assert d1 == pytest.approx(cfg.attack_damage * cfg.tool_strike_mult) and s.counters[k.C_TOOL_HITS] == h0 + 1
    s.an_alive[j] = False
    # 막대기의 닿는 거리: 맨손으로 안 닿는 거리에서 막대기는 닿는다(사냥감 · 포식자 둘 다 같은 몫을 더한다)
    reach = float(w.fa[an.AF_REACH])
    j = prey_at(reach + 0.5)
    d2, slot = hit(j, None)
    assert d2 == 0.0 and slot == -1
    d3, slot = hit(j, k.KIND_STONE)
    assert d3 == 0.0 and slot == -1                                    # 돌은 닿는 거리를 안 늘린다
    d4, slot = hit(j, k.KIND_STICK)
    assert slot == j and d4 == pytest.approx(cfg.attack_damage * cfg.tool_strike_mult)


# ---------------------------------------------------------------- ⑤ 막대기의 닿는 거리(사람 대 사람)
def test_stick_reach_human():
    w = World(cfg_of())
    cfg = w.cfg
    w.run(1)
    i, j = pair(w, 3.0)                                                # 닿는 거리 2 · 1 + 0.5 = 2.5 < 3.0 < 3.5
    assert human_hit(w, i, j, None, 3.0)[0] == 0.0
    assert human_hit(w, i, j, k.KIND_STONE, 3.0)[0] == 0.0
    assert human_hit(w, i, j, k.KIND_STICK, 3.0)[0] == pytest.approx(cfg.attack_damage * cfg.tool_strike_mult)
    assert human_hit(w, i, j, k.KIND_STICK, 3.6)[0] == 0.0             # 막대기도 끝이 있다(+1.0)
    # 건네기의 닿는 거리는 그대로: 막대기를 쥐어도 3.0에서는 안 건네진다
    t = put(w, k.KIND_STICK, w.s.x[i], w.s.y[i])
    hold(w, i, t)
    w.s.x[j] = w.s.x[i] + 3.0
    grid(w)
    assert st._nearest_touching(w.s, w.fs, w.isp, i, False) == -1


# ---------------------------------------------------------------- 이동 비용
def test_move_cost_tool_load():
    cost = {}
    for name, kind in (("bare", None), ("food", k.KIND_A), ("stone", k.KIND_STONE)):
        w = World(cfg_of(tool_stone_n=0, tool_stick_n=0, init_agents=1))
        s = w.s
        i = int(np.flatnonzero(s.alive)[0])
        fix_out(w, i, -5.0)
        s.bout[i, 0] = 3.0
        if kind is not None:
            hold(w, i, put(w, kind, s.x[i], s.y[i]))
        m0 = s.ledger[k.L_MOVE]
        w.step()
        cost[name] = s.ledger[k.L_MOVE] - m0
    cm, load = w.cfg.carry_cost_mult, w.cfg.tool_load
    assert cost["bare"] > 0.0
    assert cost["food"] == pytest.approx(cost["bare"] * cm) and cm > 1.0
    assert cost["stone"] == pytest.approx(cost["bare"] * (1.0 + (cm - 1.0) * load))     # 도구는 먹이를 들 때의 통째가 아니다


# ---------------------------------------------------------------- ⑥ 장부
def test_ledger_closes_with_tools_and_fights():
    w = World(cfg_of(init_agents=40, min_agents=10, food_inflow=1.5, food_cap=120, food_cap_replace=True))
    s = w.s
    a = np.flatnonzero(s.alive)
    s.bout[a[::2], ACT_CARRY] = 3.0
    s.bout[a, ACT_ATTACK] = 2.0
    for _ in range(200):
        w.step()
    w.check_sane()
    assert w.s.counters[k.C_TOOL_HITS] >= 0 and len(tools(w.s)) == 6 and w.s.counters[k.C_NTOOL] == 6
    assert rel_residual(w) < 1e-9
    summ = w.summary(window=False)
    assert summ["tool_held_stone"] + summ["tool_held_stick"] <= int(s.alive.sum()) and summ["tool_hits"] == int(s.counters[k.C_TOOL_HITS])


# ---------------------------------------------------------------- ⑦ 저장 · 이어 읽기
def test_checkpoint_resume_hash_equals_straight_run(tmp_path):
    cfg = cfg_of(init_agents=30, min_agents=5, food_inflow=1.5, food_cap=120)
    w = World(cfg)
    a = np.flatnonzero(w.s.alive)
    w.s.bout[a[::2], ACT_CARRY] = 3.0
    w.s.bout[a, ACT_ATTACK] = 2.0
    w.run(60)
    path = ckpt.save(w, tmp_path)
    w.run(60)
    straight = w.state_hash()
    w2, _ = ckpt.load(path)
    assert w2.s.counters[k.C_NTOOL] == 6 and len(tools(w2.s)) == 6
    w2.run(60)
    assert w2.state_hash() == straight


# ---------------------------------------------------------------- ⑧ 도구 없는 옛 체크포인트에서 켜기
def test_enable_from_checkpoint_without_tools(tmp_path):
    base = cfg_of(init_agents=30, min_agents=5, food_inflow=1.5, food_cap=120, tool_enabled=False, tool_stone_n=0, tool_stick_n=0)
    w = World(base)
    w.run(40)
    assert len(tools(w.s)) == 0
    path = ckpt.save(w, tmp_path)
    on = cfg_of(init_agents=30, min_agents=5, food_inflow=1.5, food_cap=120)
    w2, _ = ckpt.load(path, on)
    assert len(w2.s.fx) == on.food_slots and w2.cfg.tool_enabled
    w2.run(2)
    j = tools(w2.s)
    assert len(j) == 6 and w2.s.counters[k.C_NTOOL] == 6
    assert sorted(w2.s.f_owner[j]) == list(range(6))
    for q in j:
        kk = int(w2.s.f_owner[q])
        assert (w2.s.fx[q], w2.s.fy[q]) == tuple(float(v) for v in tl.tool_target(np.int64(on.seed), np.int64(kk), on.world_w, on.world_h))
    w2.run(30)
    assert len(tools(w2.s)) == 6 and rel_residual(w2) < 1e-6
