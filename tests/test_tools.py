"""도구(돌 · 막대기) 시험: 꺼짐 = 옛 세계, 먹이 규칙에서 빠짐(안 먹힘 · 안 썩음 · 안 치워짐 · 수 보존), 들기 출력으로 집고 놓음 · 손 감각 · 시야 값,
도구 든 치기의 피해 배수(사람 · 동물), 막대기의 닿는 거리, 장부, 저장 · 이어 읽기, 도구 없는 옛 체크포인트에서 켜기.

    python3 -m pytest -q tests/test_tools.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_human_repro import regrid, setup as hum_setup  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import animals as an  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul import tool as tl  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_CARRY, ACT_REPRO, BIN_HELD2, BOUT_SPARE, EXT_CARRY  # noqa: E402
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



# =============================================================== 도구 2단계: 둘째 손 · 던지기
H2 = dict(carry_enabled=True, tool_enabled=True, tool_stone_n=0, tool_stick_n=0, hand2_enabled=True, body_muscle=False, body_gland=False)


def cfg2(**kw):
    """둘째 손을 켠 작은 몸 세계(근육을 꺼서 출력 = tanh(편향) · 먹이 · 도구 없음 · 개체 둘). 던지기는 kw로 켠다."""
    base = dict(prey_enabled=True, init_agents=2, min_agents=0, food_inflow=0.0, **H2)
    return small("stage4", "conflict", "body", **{**base, **kw})


def col2(w):
    return w.cfg.body_out0 + BOUT_SPARE


def hold2(w, i, j):
    w.s.a_held2[i], w.s.f_holder[j] = j, i


def fix_out2(w, i, carry, grip2, attack=-5.0):
    """개체 i의 출력을 편향으로만 정한다(첫째 · 둘째 손 쥐기 · 치기). 번식은 끄고 멈춰 세운다."""
    fix_out(w, i, carry)
    w.s.bout[i, col2(w)] = grip2
    w.s.bout[i, ACT_ATTACK] = attack


def carries(w, step=None):
    """한 스텝의 들기 순서만 따로 돌린다(carry → carry2 → 던지기 표시)."""
    s = w.s
    t = w.step_no if step is None else step
    grid(w)
    k.carry(t, s, w.fp, w.ip)
    k.carry2(t, s, w.fp, w.ip)


# ---------------------------------------------------------------- ① 꺼짐 · 설정 검사
def test_hand2_throw_off_is_old_world():
    w = World(cfg_of(init_agents=20, food_cap=100))
    w.run(60)
    s = w.s
    assert w.s.tool_p[k.TP_H2_COL] == -1.0 and w.s.tool_p[k.TP_THROW] == 0.0
    assert (s.a_held2 == -1).all() and (s.thr == -1).all() and (s.an_thr_n == 0).all()
    assert len(s.counters) == k.N_COUNTERS_EXT and not s.counters[k.C_THROWS:].any()
    summ = w.summary(window=False)
    assert "hand2_held" not in summ and "tool_throws" not in summ and "tool_throw_hits" not in summ
    assert w.state_hash() == w.state_hash()
    # 둘째 손이 비어 있으면(기본값) 저장 필드는 해시에 안 든다: 손으로 켠 값만 해시를 바꾼다
    h0 = w.state_hash()
    s.a_held2[0] = 3
    assert w.state_hash() != h0
    s.a_held2[0] = -1
    assert w.state_hash() == h0


def test_hand2_throw_config_checks():
    with pytest.raises(ValueError, match="carry_enabled"):
        small("stage4", "conflict", "body", hand2_enabled=True)
    with pytest.raises(ValueError, match="body_enabled"):
        small("stage3", "conflict", "ext", carry_enabled=True, hand2_enabled=True)
    with pytest.raises(ValueError, match="tool_enabled"):
        small("stage3", "conflict", "ext", carry_enabled=True, throw_enabled=True)
    with pytest.raises(ValueError, match="throw_hit"):
        cfg2(throw_enabled=True, throw_hit_near=0.1, throw_hit_far=0.3)
    with pytest.raises(ValueError, match="hum_nutri"):
        cfg2(human_enabled=True, hum_nutri=True)
    cfg2(throw_enabled=True)                                      # 켠 설정은 통과


# ---------------------------------------------------------------- ② 둘째 손: 집고 놓기 · 감각 · 아기 + 돌
def test_hand2_pick_drop_and_sense_by_spare_output():
    w = World(cfg2())
    s = w.s
    i, _ = pair(w, 50.0)
    stone = put(w, k.KIND_STONE, 100.4, 100.0)
    s.energy[i] = w.cfg.e_max + 1.0
    fix_out2(w, i, -5.0, 5.0)                                     # 첫째 손은 놓고 둘째 손만 쥔다
    assert s.bout[i, col2(w)] == 5.0 and w.s.tool_p[k.TP_H2_COL] == col2(w)
    w.step()
    assert s.a_held2[i] == stone and s.f_holder[stone] == i and s.a_held[i] == -1          # f_holder는 든 개체 칸 그대로
    assert s.f_dropped[stone] == 0 and s.counters[k.C_CARRIES] == 1
    w.step()
    assert s.obs[i, w.cfg.body_in0 + BIN_HELD2] == 0.5 and s.obs[i, w.cfg.ext_in0 + EXT_CARRY] == 0.0     # 둘째 손 감각 = 돌 0.5 · 첫째 손은 빈손 0
    assert (s.fx[stone], s.fy[stone]) == (s.x[i], s.y[i]) and s.a_held2[i] == stone
    s.bout[i, col2(w)] = -5.0
    w.step()
    assert s.a_held2[i] == -1 and s.f_holder[stone] == -1 and (s.fx[stone], s.fy[stone]) == (s.x[i], s.y[i])
    for kind, want in ((k.KIND_STICK, -0.5), (k.KIND_A, 1.0)):    # 값 규칙: 먹이 1 · 돌 0.5 · 막대기 −0.5 · 빈손 0
        j = put(w, kind, 100.0, 100.0)
        hold2(w, i, j)
        k.write_held2(s.alive, s.a_held2, s.f_kind, s.obs, w.cfg.body_in0 + BIN_HELD2)
        assert s.obs[i, w.cfg.body_in0 + BIN_HELD2] == want
        s.a_held2[i], s.f_holder[j] = -1, -1
    k.write_held2(s.alive, s.a_held2, s.f_kind, s.obs, w.cfg.body_in0 + BIN_HELD2)
    assert s.obs[i, w.cfg.body_in0 + BIN_HELD2] == 0.0
    s.asleep[i] = 1.0                                             # 자는 개체는 든 채로(출력이 놓으라고 해도)
    hold2(w, i, stone)
    s.act[i, col2(w)] = -1.0
    carries(w)
    assert s.a_held2[i] == stone


def test_two_hands_never_take_the_same_item():
    w = World(cfg2())
    s = w.s
    i, _ = pair(w, 50.0)
    stone = put(w, k.KIND_STONE, 100.3, 100.0)
    s.act[i, ACT_CARRY] = 1.0
    s.act[i, col2(w)] = 1.0
    carries(w)
    assert s.a_held[i] == stone and s.a_held2[i] == -1             # 한 물건 — 첫째 손이 먼저(둘째 손은 빈손으로 남는다)
    stick = put(w, k.KIND_STICK, 100.9, 100.0)
    carries(w)
    assert s.a_held[i] == stone and s.a_held2[i] == stick and s.f_holder[stick] == i      # 다른 물건은 둘째 손으로


def test_hand2_holds_stone_while_hand1_carries_infant():
    w = hum_setup("ext", "body", carry_enabled=True, hum_carry_infant=True, hand2_enabled=True, tool_enabled=True, tool_stone_n=0, tool_stick_n=0)
    s = w.s
    s.sex[2] = 1
    s.age[2] = 0
    s.x[2], s.y[2], s.x[0], s.y[0], s.x[1], s.y[1] = 51.0, 50.0, 50.0, 50.0, 120.0, 120.0
    s.act[:] = 0.0
    s.act[:, ACT_CARRY] = -1.0
    s.act[:, col2(w)] = -1.0
    s.a_held[:] = -1
    regrid(w)
    s.act[0, ACT_CARRY] = 1.0
    k.carry(5, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3 and s.hm_by[2] == 1                   # 첫째 손: 아기
    stone = put(w, k.KIND_STONE, 50.0, 50.0)
    s.act[0, col2(w)] = 1.0
    grid(w)
    regrid(w)
    k.carry(6, s, w.fp, w.ip)
    k.carry2(6, s, w.fp, w.ip)
    assert s.hm_hold[0] == 3 and s.a_held[0] == -1 and s.a_held2[0] == stone and s.f_holder[stone] == 0     # 한 손에 아기, 다른 손에 돌
    s.x[0], s.y[0] = 53.0, 50.0
    k.carry(7, s, w.fp, w.ip)
    k.carry2(7, s, w.fp, w.ip)
    assert (s.x[2], s.y[2]) == (53.0, 50.0) and (s.fx[stone], s.fy[stone]) == (53.0, 50.0)     # 둘 다 든 개체를 따라간다
    s.act[0, col2(w)] = -1.0
    k.carry2(8, s, w.fp, w.ip)
    assert s.a_held2[0] == -1 and s.hm_hold[0] == 3 and s.f_holder[stone] == -1                 # 돌만 놓는다


# ---------------------------------------------------------------- ③ 이동 비용: 손마다 짐 몫의 초과분을 더한다
def test_move_cost_two_hands_adds_excess():
    cost = {}
    cases = {"bare": (None, None), "food2": (None, k.KIND_A), "stone2": (None, k.KIND_STONE),
             "food_stone": (k.KIND_A, k.KIND_STONE), "stone_stone": (k.KIND_STONE, k.KIND_STONE), "food_food": (k.KIND_A, k.KIND_A)}
    for name, (k1, k2) in cases.items():
        w = World(cfg2(init_agents=1))
        s = w.s
        i = int(np.flatnonzero(s.alive)[0])
        fix_out2(w, i, -5.0, -5.0)
        s.bout[i, 0] = 3.0
        if k1 is not None:
            hold(w, i, put(w, k1, s.x[i], s.y[i]))
        if k2 is not None:
            hold2(w, i, put(w, k2, s.x[i], s.y[i]))
        m0 = s.ledger[k.L_MOVE]
        w.step()
        cost[name] = s.ledger[k.L_MOVE] - m0
    cm, load = w.cfg.carry_cost_mult, w.cfg.tool_load
    e_food, e_stone = cm - 1.0, (cm - 1.0) * load
    b = cost["bare"]
    assert b > 0.0
    for name, ex in (("food2", e_food), ("stone2", e_stone), ("food_stone", e_food + e_stone), ("stone_stone", 2 * e_stone), ("food_food", 2 * e_food)):
        assert cost[name] == pytest.approx(b * (1.0 + ex)), name        # 곱하지 않고 초과분을 더한다(먹이 둘은 1.6배 — 1.69배가 아니다)


# ---------------------------------------------------------------- ④ 죽으면 두 손 물건이 다 떨어진다
def test_dead_holder_drops_both_hands():
    w = World(cfg2())
    s = w.s
    i, _ = pair(w, 50.0)
    t1, t2 = put(w, k.KIND_STONE, 1.0, 1.0), put(w, k.KIND_STICK, 2.0, 2.0)
    s.x[i], s.y[i] = 50.0, 60.0
    hold(w, i, t1)
    hold2(w, i, t2)
    k._remove(s, i, k.DEATH_STARVE, w.step_no, False, 0, int(w.ip[k.Q_FIELD_CAP]))
    assert s.a_held[i] == -1 and s.a_held2[i] == -1 and s.f_holder[t1] == -1 and s.f_holder[t2] == -1
    assert (s.fx[t1], s.fy[t1]) == (50.0, 60.0) and (s.fx[t2], s.fy[t2]) == (50.0, 60.0) and s.f_alive[t1] and s.f_alive[t2]
    j = put(w, k.KIND_A, 3.0, 3.0)                                  # 먹이 칸을 없애는 길도 손을 푼다(둘째 손만 든 칸)
    k_i = int(np.flatnonzero(s.alive)[0])
    hold2(w, k_i, j)
    k._drop_food_slot(s, j, int(w.ip[k.Q_FIELD_CAP]))
    assert s.a_held2[k_i] == -1 and s.f_holder[j] == -1
    w.release_all()
    assert (s.a_held2 == -1).all()


# ---------------------------------------------------------------- ⑤ 피해 배수: 두 손에 쥐어도 한 번만 · 막대기는 어느 손이든
def hit2(w, i, j, kinds, dist):
    """i가 j를 한 번 친다. kinds = (첫째 손, 둘째 손) 도구 종류(없으면 None). j가 잃은 에너지를 돌려준다."""
    s = w.s
    s.x[j] = s.x[i] + dist
    s.energy[i], s.energy[j] = 3.0, 3.0
    s.act[:] = 0
    s.act[i, ACT_ATTACK] = 1.0
    made = []
    for hand, kind in enumerate(kinds):
        if kind is not None:
            tq = put(w, kind, s.x[i], s.y[i])
            (hold if hand == 0 else hold2)(w, i, tq)
            made.append(tq)
    grid(w)
    st.attack(w.step_no, s, w.fs, w.isp)
    for tq in made:
        k._drop_food_slot(s, tq, int(w.ip[k.Q_FIELD_CAP]))
    return 3.0 - s.energy[j]


def test_two_hands_strike_multiplier_once_and_stick_reach():
    w = World(cfg2(tool_stick_reach=1.0))
    cfg = w.cfg
    w.run(1)
    i, j = pair(w, 1.5)
    dmg = cfg.attack_damage
    m = cfg.tool_strike_mult
    assert hit2(w, i, j, (None, k.KIND_STONE), 1.5) == pytest.approx(dmg * m)
    assert hit2(w, i, j, (k.KIND_STONE, k.KIND_STICK), 1.5) == pytest.approx(dmg * m)           # 두 손에 다 쥐어도 한 번만
    assert hit2(w, i, j, (k.KIND_STONE, k.KIND_STONE), 1.5) == pytest.approx(dmg * m)
    assert hit2(w, i, j, (k.KIND_A, None), 1.5) == pytest.approx(dmg)                          # 먹이 알은 도구가 아니다
    assert hit2(w, i, j, (None, None), 3.0) == 0.0                                              # 맨손은 3.0에 안 닿는다
    assert hit2(w, i, j, (None, k.KIND_STONE), 3.0) == 0.0                                      # 돌은 닿는 거리를 안 늘린다
    assert hit2(w, i, j, (None, k.KIND_STICK), 3.0) == pytest.approx(dmg * m)                   # 막대기는 둘째 손이어도 닿는다
    assert hit2(w, i, j, (k.KIND_STONE, k.KIND_STICK), 3.0) == pytest.approx(dmg * m)
    assert k.held_tool(w.s, i) == -1


# ---------------------------------------------------------------- ⑥ 던지기
def thrower(w, dist=None, heading=0.0):
    """개체 i를 (100, 100)에서 heading 쪽으로 세우고 j는 dist 앞(없으면 멀리 치워 둔다)에 둔다. 돌 한 칸을 만들어 (i, j, 돌)을 돌려준다."""
    s = w.s
    i, j = pair(w, 50.0)
    s.heading[i] = heading
    if dist is not None:
        s.x[j], s.y[j] = 100.0 + dist * np.cos(heading), 100.0 + dist * np.sin(heading)
    s.an_alive[:] = False
    stone = put(w, k.KIND_STONE, 100.0, 100.0)
    return i, j, stone


def throw_once(w, i, stone, a, hand=0, t=None):
    """돌을 막 놓은 꼴(thr 표시 · 치기 출력 a)로 두고 던지기를 한 번 돌린다."""
    s = w.s
    s.thr[:] = -1
    s.thr[i, hand] = stone
    s.act[i, ACT_ATTACK] = a
    s.fx[stone], s.fy[stone] = s.x[i], s.y[i]
    k_t = w.step_no if t is None else t
    tl.throw_pass(k_t, s, w.fp, w.ip, w.fa, w.ia)


def test_carry_marks_throw_only_with_attack_output():
    w = World(cfg2(throw_enabled=True))
    s = w.s
    i, _, stone = thrower(w)
    for att, want in ((1.0, True), (0.0, False), (-1.0, False)):
        hold(w, i, stone)
        s.act[:] = 0
        s.act[i, ACT_CARRY] = -1.0
        s.act[i, ACT_ATTACK] = att
        carries(w)
        assert s.a_held[i] == -1 and s.f_holder[stone] == -1                       # 어느 쪽이든 손에서 놓였다
        assert (s.thr[i, 0] == stone) == want and s.thr[i, 1] == -1
    hold2(w, i, stone)                                                              # 둘째 손도 같은 규칙
    s.act[:] = 0
    s.act[i, col2(w)] = -1.0
    s.act[i, ACT_ATTACK] = 0.7
    carries(w)
    assert s.a_held2[i] == -1 and s.thr[i, 1] == stone and s.thr[i, 0] == -1
    food = put(w, k.KIND_A, 100.0, 100.0)                                           # 먹이 알은 안 던진다
    hold(w, i, food)
    s.act[i, ACT_CARRY] = -1.0
    carries(w)
    assert s.a_held[i] == -1 and s.thr[i, 0] == -1


def test_throw_flies_range_times_output_or_drops_in_place():
    w = World(cfg2(throw_enabled=True))
    s = w.s
    cfg = w.cfg
    i, j, stone = thrower(w)                                                        # 후보 없음(j는 50 옆)
    for a, d in ((1.0, cfg.throw_range), (0.5, 0.5 * cfg.throw_range), (3.0, cfg.throw_range)):    # 출력이 1을 넘어도 거리는 range까지
        e0, m0 = s.energy[i], s.ledger[k.L_MOVE]
        throw_once(w, i, stone, a)
        assert (s.fx[stone], s.fy[stone]) == pytest.approx((100.0 + d, 100.0))
        assert s.energy[i] == pytest.approx(e0 - cfg.attack_cost * a) and s.ledger[k.L_MOVE] - m0 == pytest.approx(cfg.attack_cost * a)    # 치기 비용 한 번
    assert s.counters[k.C_THROWS] == 3 and s.counters[k.C_THROW_HITS] == 0
    s2, hd = w.s, np.pi / 2                                                         # 머리 방향 = 위(+y)
    s2.heading[i] = hd
    throw_once(w, i, stone, 1.0)
    assert (s2.fx[stone], s2.fy[stone]) == pytest.approx((100.0, 100.0 + cfg.throw_range))
    s2.heading[i] = 0.0
    s2.x[i] = cfg.world_w - 5.0                                                     # 세계는 감긴다
    throw_once(w, i, stone, 1.0)
    assert s2.fx[stone] == pytest.approx((cfg.world_w - 5.0 + cfg.throw_range) % cfg.world_w)


def test_throw_hit_probability_falls_with_distance_and_hits_only_along_the_line():
    w = World(cfg2(throw_enabled=True))
    s = w.s
    cfg = w.cfg
    rate = {}
    for dist in (3.0, 10.0, 18.0):
        i, j, stone = thrower(w, dist)
        n = 600
        h0 = int(s.counters[k.C_THROW_HITS])
        for t in range(n):
            s.energy[j] = 3.0
            throw_once(w, i, stone, 1.0, t=t)
        rate[dist] = (int(s.counters[k.C_THROW_HITS]) - h0) / n
    near, far, rng_ = cfg.throw_hit_near, cfg.throw_hit_far, cfg.throw_range
    for dist, x_ in ((3.0, 0.0), (10.0, (10.0 - rng_ / 4) / (0.75 * rng_)), (18.0, (18.0 - rng_ / 4) / (0.75 * rng_))):
        assert rate[dist] == pytest.approx(near + (far - near) * x_, abs=0.07), dist
    assert rate[3.0] > rate[10.0] > rate[18.0]
    # 옆으로 반지름(agent_radius)을 벗어나면 안 맞는다 · 뒤쪽도 안 맞는다 · 사거리 밖도 안 맞는다
    h0 = int(s.counters[k.C_THROW_HITS])
    for (ox, oy) in ((5.0, cfg.agent_radius + 0.5), (-5.0, 0.0), (cfg.throw_range + cfg.agent_radius + 2.0, 0.0)):
        s.x[j], s.y[j] = 100.0 + ox, 100.0 + oy
        for t in range(100):
            throw_once(w, i, stone, 1.0, t=t)
    assert int(s.counters[k.C_THROW_HITS]) == h0
    s.x[j], s.y[j] = 105.0, 100.0 + cfg.agent_radius - 0.1                         # 반지름 안이면 후보다
    n_hit = 0
    for t in range(100):
        h1 = int(s.counters[k.C_THROW_HITS])
        throw_once(w, i, stone, 1.0, t=t)
        n_hit += int(s.counters[k.C_THROW_HITS]) - h1
    assert n_hit > 20


def test_throw_hit_damage_landing_and_no_gain_ledger_closed():
    w = World(cfg2(throw_enabled=True))
    s = w.s
    cfg = w.cfg
    i, j, stone = thrower(w, 3.0)
    a = 0.5
    t_hit = None
    for t in range(200):                                                           # 맞는 스텝(난수는 상태 없는 해시라 같은 t는 같은 결과)
        s.energy[i], s.energy[j] = 3.0, 3.0
        h0 = int(s.counters[k.C_THROW_HITS])
        lost0, move0 = s.ledger[k.L_LOST], s.ledger[k.L_MOVE]
        throw_once(w, i, stone, a, t=t)
        if int(s.counters[k.C_THROW_HITS]) > h0:
            t_hit = t
            break
    assert t_hit is not None
    dmg = cfg.attack_damage * cfg.tool_strike_mult * a
    assert (s.fx[stone], s.fy[stone]) == (s.x[j], s.y[j])                           # 도구는 맞은 대상 자리에 떨어진다
    assert s.energy[j] == pytest.approx(3.0 - dmg)
    assert s.energy[i] == pytest.approx(3.0 - cfg.attack_cost * a)                  # 던진 쪽은 에너지를 안 얻는다(비용만)
    assert s.ledger[k.L_LOST] - lost0 == pytest.approx(dmg) and s.ledger[k.L_MOVE] - move0 == pytest.approx(cfg.attack_cost * a)
    assert s.touch[j] == k.TOUCH_HIT and s.hit_t[j] == t_hit and s.hit_amt[j] == pytest.approx(dmg)     # 맞은 표시 · 닿음 · 몸 쪽 맞은 기록
    assert s.counters[k.C_THROWS] >= 1
    # 맞은 쪽 에너지가 모자라면 가진 것까지만
    s.energy[j] = 0.05
    throw_once(w, i, stone, a, t=t_hit)
    assert s.energy[j] == pytest.approx(0.0)
    # 가진 에너지 · 장부: 사람이 맞아 죽으면 DEATH_KILLED 길(닿음 TOUCH_HIT 표지)을 탄다
    s.energy[j] = 0.05
    s.touch[j] = 0.0
    throw_once(w, i, stone, a, t=t_hit)
    assert s.touch[j] == k.TOUCH_HIT and s.energy[j] <= 0.0


def test_throw_hits_animal_through_an_dmg_and_skips_melee_that_step():
    w = World(cfg2(throw_enabled=True))
    s, cfg = w.s, w.cfg
    w.run(1)
    i, _, stone = thrower(w)
    s.an_alive[:] = False
    j = 0
    s.an_alive[j], s.an_kind[j], s.an_heading[j] = True, an.ANIMAL_PREY, 0.0
    s.an_x[j], s.an_y[j] = 104.0, 100.0
    s.an_hp[j], s.an_energy[j], s.an_tx[j], s.an_ty[j] = cfg.prey_hp, 0.0, 104.0, 100.0
    s.an_rest[j] = cfg.prey_rest
    a = 1.0
    for t in range(200):
        h0 = int(s.counters[k.C_THROW_HITS])
        throw_once(w, i, stone, a, t=t)
        if int(s.counters[k.C_THROW_HITS]) > h0:
            break
    assert s.an_thr_n[j] == 1 and s.an_thr_d[j] == pytest.approx(cfg.attack_damage * cfg.tool_strike_mult)
    assert s.an_thr_o[j] == 1                                                         # 던진 이(i)는 이 동물의 붙잡은 대상(an_tgt)이 아니다
    assert (s.fx[stone], s.fy[stone]) == (104.0, 100.0)
    e0 = s.energy[i]
    an.attack_animals(w.step_no, s, w.fa, w.ia)                                     # 던진 쪽은 근접 치기를 안 한다 · 던져 맞은 피해는 an_dmg 길로
    assert s.a_hit[i] == -1 and s.energy[i] == e0 and s.counters[k.C_PREY_HITS] == 0      # 반격도 없다(멀다)
    assert s.an_hp[j] == pytest.approx(cfg.prey_hp - cfg.attack_damage * cfg.tool_strike_mult)
    assert s.an_thr_n[j] == 0 and s.an_thr_d[j] == 0.0 and s.an_thr_o[j] == 0 and s.an_rest[j] == 0
    # 던진 표시가 없으면(같은 거리에서 근접 치기) 옛 길 그대로
    s.thr[:] = -1
    s.an_x[j] = 101.0
    s.an_hp[j] = cfg.prey_hp
    s.act[:] = 0
    s.act[i, ACT_ATTACK] = 1.0
    an.attack_animals(w.step_no, s, w.fa, w.ia)
    assert s.a_hit[i] == j and s.an_hp[j] == pytest.approx(cfg.prey_hp - cfg.attack_damage)
    # 던진 스텝의 사람 대 사람 근접 치기도 건너뛴다
    s.an_alive[:] = False
    s.thr[i, 0] = stone
    o = int(np.flatnonzero(s.alive)[1])
    s.x[o] = s.x[i] + 1.5
    s.energy[i], s.energy[o] = 3.0, 3.0
    s.act[i, ACT_ATTACK] = 1.0
    grid(w)
    att0 = int(s.counters[k.C_ATTACKS])
    st.attack(w.step_no, s, w.fs, w.isp)
    assert s.energy[o] == 3.0 and s.energy[i] == 3.0 and s.counters[k.C_ATTACKS] == att0


def alt_run(w, steps, grip_hand1=None):
    """짧은 판: 짝수 스텝에 쥐고 홀수 스텝에 놓으며(둘째 손은 반대 박자) 치기 출력을 낸다 — 놓는 스텝에 치기 > 0이면 던져진다."""
    s = w.s
    a = np.flatnonzero(s.alive)
    c2 = col2(w)
    for q in range(steps):
        on = q % 2 == 0
        s.bout[a, ACT_CARRY] = 3.0 if on else -3.0
        s.bout[a, c2] = -3.0 if on else 3.0
        s.bout[a, ACT_ATTACK] = 2.0
        w.step()


def test_ledger_closes_with_two_hands_and_throws():
    cfg = cfg2(init_agents=40, min_agents=10, food_inflow=1.5, food_cap=120, food_cap_replace=True, tool_stone_n=3, tool_stick_n=3, throw_enabled=True)
    w = World(cfg)
    s = w.s
    w.run(1)
    j = tools(s)
    a = np.flatnonzero(s.alive)
    for q, tq in enumerate(j):                                                     # 도구마다 개체 둘을 얹어 놓아 집고 던지게 한다
        for r in (0, 1):
            ag = int(a[(2 * q + r) % len(a)])
            s.x[ag], s.y[ag] = s.fx[tq] + 0.3 * r, s.fy[tq]
    alt_run(w, 200)
    w.check_sane()
    assert int(w.s.counters[k.C_THROWS]) > 0 and len(tools(w.s)) == 6 and w.s.counters[k.C_NTOOL] == 6
    assert rel_residual(w) < 1e-9
    summ = w.summary(window=False)
    assert summ["tool_throws"] == int(w.s.counters[k.C_THROWS]) and summ["tool_throw_hits"] == int(w.s.counters[k.C_THROW_HITS])
    assert summ["hand2_held"] == int((w.s.a_held2[w.s.alive] >= 0).sum())
    held = np.concatenate([w.s.a_held[w.s.alive], w.s.a_held2[w.s.alive]])
    held = held[held >= 0]
    assert len(held) == len(set(held.tolist()))                                    # 두 손이 같은 물건을 든 일이 없다
    assert (w.s.f_holder[held] >= 0).all() and w.s.f_alive[held].all()
    assert summ["tool_held_stone"] + summ["tool_held_stick"] == int(k.tool_mask(w.s.f_kind[held]).sum())    # 도구 통계는 두 손 합


# ---------------------------------------------------------------- ⑦ 저장 · 이어 읽기
def seeded_h2_world(**kw):
    cfg = cfg2(init_agents=30, min_agents=5, food_inflow=1.5, food_cap=120, tool_stone_n=3, tool_stick_n=3, throw_enabled=True, **kw)
    w = World(cfg)
    w.run(1)
    s = w.s
    a = np.flatnonzero(s.alive)
    rng = np.random.default_rng(7)
    for col in (ACT_CARRY, col2(w), ACT_ATTACK):
        s.bout[a, col] = rng.uniform(-2.0, 2.0, len(a))
    for q, tq in enumerate(tools(s)):
        for r in (0, 1):
            ag = int(a[(2 * q + r) % len(a)])
            s.x[ag], s.y[ag] = s.fx[tq] + 0.3 * r, s.fy[tq]
    return w


def test_checkpoint_resume_hash_equals_straight_run_two_hands_and_throws(tmp_path):
    w = seeded_h2_world()
    w.run(60)
    path = ckpt.save(w, tmp_path)
    w.run(60)
    straight = w.state_hash()
    assert int(w.s.counters[k.C_CARRIES]) > 0
    w2, _ = ckpt.load(path)
    w2.run(60)
    assert w2.state_hash() == straight


# ---------------------------------------------------------------- ⑧ a_held2 없는 옛 체크포인트에서 켜기
def test_old_checkpoint_without_hand2_continues_with_hand2(tmp_path):
    base = cfg2(init_agents=30, min_agents=5, food_inflow=1.5, food_cap=120, tool_stone_n=3, tool_stick_n=3, hand2_enabled=False)
    w = World(base)
    w.run(40)
    path = ckpt.save(w, tmp_path)
    with np.load(path) as z:
        arrays = {n: z[n] for n in z.files}
    del arrays["a_held2"]                                                           # 둘째 손 이전의 체크포인트: a_held2도 던지기 계수 꼬리도 없다
    arrays["counters"] = arrays["counters"][:k.N_COUNTERS_EXT_OLD].copy()
    np.savez(path, **arrays)
    meta_path = path.with_suffix(".json")
    meta = json.loads(meta_path.read_text())
    meta["npz_sha256"] = ckpt.file_sha256(path)
    meta_path.write_text(json.dumps(meta))
    w1, _ = ckpt.load(path)                                                         # 저장 해시 검증을 켠 채로 읽힌다(꺼진 세계의 해시는 옛 그대로)
    assert (w1.s.a_held2 == -1).all() and len(w1.s.counters) == k.N_COUNTERS_EXT and w1.state_hash() == w.state_hash()
    on = cfg2(init_agents=30, min_agents=5, food_inflow=1.5, food_cap=120, tool_stone_n=3, tool_stick_n=3, throw_enabled=True)
    w2, _ = ckpt.load(path, on)
    assert w2.cfg.hand2_enabled and (w2.s.a_held2 == -1).all() and w2.s.tool_p[k.TP_H2_COL] == col2(w2)
    assert (w2.s.bout[w2.s.alive, col2(w2)] == -1.0).all()                          # 새로 켠 둘째 손의 쥐기 명령은 놓은 쪽에서 출발
    a = np.flatnonzero(w2.s.alive)
    w2.s.bout[a, ACT_CARRY] = 1.0
    w2.s.bout[a, col2(w2)] = 1.0
    alt_run(w2, 30)
    assert int(w2.s.counters[k.C_CARRIES]) > 0 and rel_residual(w2) < 1e-6
    w2.check_sane()


def test_hand2_reaches_brain2_by_borrowed_channel_and_brain_block_slot():
    """뇌 2.0: 둘째 손 쥐기 = 쌓기 통로(CH_DEPOSIT)가 몸 출력 빈칸으로, 감각 = 뇌 블록 빈칸(hum_nutri의 47과 안 겹친다)."""
    from kkumteul import brain2 as b2
    from kkumteul.config import ACT_DEPOSIT, BIN2_HELD2
    base = dict(body_enabled=True, brain2_enabled=True, prey_enabled=True, init_agents=2, min_agents=0, food_inflow=0.0)
    off = small("stage4", "conflict", "brain2_size", **base)
    on = small("stage4", "conflict", "brain2_size", **{**base, **H2})
    assert BIN2_HELD2 == b2.BIN2_USED < 40 and on.hand2_in == on.brain_in0 + BIN2_HELD2
    assert tuple(b2.out_map_of(off)[b2.CH_DEPOSIT]) == (ACT_DEPOSIT, 1)
    assert tuple(b2.out_map_of(on)[b2.CH_DEPOSIT]) == (on.body_out0 + BOUT_SPARE, 1)
    with pytest.raises(ValueError):
        small("stage4", "conflict", "brain2_size", **{**base, **H2, "pile_enabled": True, "niche_enabled": False})
    w = World(on)
    i, _ = pair(w, 50.0)
    stone = put(w, k.KIND_STONE, 100.4, 100.0)
    hold2(w, i, stone)
    w.step()
    assert w.s.obs[i, on.hand2_in] == 0.5 and w.s.obs[i, on.body_in0 + BIN_HELD2] == 0.0
