"""인간 재료 — 세계(hum-world) 시험: 몸 저장고(T) · 큰 사냥감은 여럿이(U) · 들쭉날쭉(V) · 포식자는 무리 앞에서 물러남(W) · 혼자 대 무리 수명 통계.

꺼짐 = 옛과 같음 · 장치마다 식대로 · 에너지 장부 잔차 < 1e-9 · 이어 돌리기 = 끊지 않고 돌린 것 · 옛 체크포인트(hm_soc 없음).

    python3 -m pytest -q tests/test_human_world.py
"""
import dataclasses
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import animals as an  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import human, human_world as hw, rng  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

BASE = ("stage4", "conflict")


def cfg_of(*pre, **kw):
    return small(*(pre or BASE), **kw)


# ---- 배치 · 설정 ----
def test_layout_defaults_and_rng():
    info = {f[0]: f for f in k.AGENT_FIELDS}
    assert info["hm_soc"][1] == np.float32 and info["hm_soc"][3] is True and k.HASH_DEFAULTS["hm_soc"] == 0 and "hm_soc" in k.SAVED_FIELDS
    assert info["hw_near"][3] is False and "hw_near" not in k.SAVED_FIELDS
    names = [f[0] for f in k.AGENT_FIELDS]
    assert names.index("hm_soc") < names.index("b2") and names.index("hw_near") < names.index("b2g")
    c = Config()
    for n in ("hum_store", "hum_biggame", "hum_patchy", "hum_pred_group", "hum_life_stat"):
        assert getattr(c, n) is False
    assert (hw.HW_NEAR_ON, hw.HW_NEAR_R, hw.HW_STAT_ON, hw.HW_END) == (125, 126, 127, 140) and hw.HW_NEAR_ON >= human.HU_ENV0 + 25
    assert rng.S_HUM_WORLD_PRED_GROUP == 80 and rng.S_HUM_WORLD_SPARE_4 == 84
    assert k.N_FP == 91 and k.N_LEDGER == 8
    # 켜진 장치 없음 = 세계 구간은 0(뼈대 시험의 "장치 칸 없음"과 같은 모양)
    p = human.pack_human_params(cfg_of(human_enabled=True))
    assert not p[hw.HW_NEAR_ON:hw.HW_END].any() and not p[human.HU_REPRO0:human.HU_ENV0].any()   # 몸 · 환경 구간은 그 가지가 설정값으로 채운다
    p = human.pack_human_params(cfg_of(human_enabled=True, hum_life_stat=True))
    assert p[hw.HW_NEAR_ON] == 1.0 and p[hw.HW_STAT_ON] == 1.0 and p[hw.HW_NEAR_R] == c.hum_pred_r


def test_config_validated():
    for kw in (dict(hum_starve_y=0.0), dict(hum_repro_frac=1.0), dict(hum_start_frac=0.0), dict(hum_food_frac=1.0), dict(hum_birth_frac=0.0),
               dict(hum_game_ttk=0.0), dict(hum_pred_p=1.5), dict(hum_pred_n=0), dict(hum_game_n=0), dict(hum_rest_ref=-1.0),
               dict(hum_pred_r=0.0), dict(hum_patch_n=-1), dict(hum_patch_life=0)):
        with pytest.raises(ValueError):
            cfg_of(**kw)
    with pytest.raises(ValueError, match="prey_enabled"):
        cfg_of(human_enabled=True, hum_biggame=True)
    with pytest.raises(ValueError, match="predator_enabled"):
        cfg_of(human_enabled=True, hum_pred_group=True)
    with pytest.raises(ValueError, match="prey_sat_n"):
        small("ext", human_enabled=True, hum_biggame=True, prey_enabled=True, hum_game_n=5)
    cfg_of(hum_biggame=True)        # human_enabled가 꺼져 있으면 제 스위치만 켜도 검사하지 않는다(안 돈다)


# ---- 꺼짐 = 옛과 같음 ----
def test_eff_returns_same_object_when_off():
    c = cfg_of()
    assert hw.eff(c) is c
    c = cfg_of(human_enabled=True)
    assert hw.eff(c) is c                                              # 켠 빈 세계 가지
    c = cfg_of(hum_store=True, hum_patchy=True, hum_life_stat=True)    # 제 스위치만 켜고 human_enabled는 꺼짐
    assert hw.eff(c) is c and not hw.store_on(c) and not hw.stat_on(c)


def test_switches_alone_without_human_enabled_equal_off():
    a = World(cfg_of())
    b = World(cfg_of(hum_store=True, hum_patchy=True, hum_life_stat=True, hum_pred_group=True))
    a.run(200)
    b.run(200)
    assert a.state_hash() == b.state_hash()
    c = World(cfg_of(human_enabled=True))
    c.run(200)
    assert c.state_hash() == a.state_hash()                            # 켠 빈 세계 가지도 같다(hm_soc는 0 그대로)


# ---- T 몸 저장고 ----
def test_store_eff_values_and_pack():
    c = cfg_of(human_enabled=True, hum_store=True, max_age=12000)
    cap = hw.rest_ref(c) * c.hum_starve_y * c.max_age / 85.0
    assert hw.store_cap(c) == cap == pytest.approx(0.006 * 12000 / 85.0)
    assert cap / hw.rest_ref(c) == pytest.approx(human.years(c, 1.0))     # 가득 찬 어른이 굶어 버티는 시간 = 1년 = max_age ÷ 85 스텝
    e = hw.eff(c)
    q = cap / c.e_max
    assert e.e_max == cap and e.e_repro == pytest.approx(0.5 * cap) and e.e_start == pytest.approx(0.25 * cap)
    assert e.food_energy == pytest.approx(0.125 * cap) and e.birth_cost == pytest.approx(0.0375 * cap)
    # 옛 설정의 비율: e_repro ÷ e_max = 0.5 · e_start ÷ e_max = 0.25 · 먹이 ÷ e_max = 0.125 · birth_cost ÷ e_max = 0.0375
    assert (c.e_repro / c.e_max, c.e_start / c.e_max, c.food_energy / c.e_max, c.birth_cost / c.e_max) == (0.5, 0.25, 0.125, 0.0375)
    for name in hw.Q_SCALED:
        assert getattr(e, name) == pytest.approx(getattr(c, name) * q), name
    assert c.e_max == 8.0 and c.attack_damage == 0.2                   # 원래 설정은 그대로(체크포인트에 이것이 실린다)
    assert Config.from_dict(c.to_dict()).e_max == 8.0
    fp, ip = k.pack_params(c)
    assert fp[k.P_E_MAX] == cap and fp[k.P_E_REPRO] == pytest.approx(0.5 * cap) and fp[k.P_E_FOOD] == pytest.approx(0.125 * cap)
    assert fp[k.P_E_START] == pytest.approx(0.25 * cap) and fp[k.P_BIRTH_COST] == pytest.approx(0.0375 * cap)
    assert fp[k.P_SPOIL_MIN] == pytest.approx(c.spoil_min_frac * 0.125 * cap)
    fs, isp = st.pack_stage_params(c)
    assert fs[st.F_E_REPRO] == pytest.approx(0.5 * cap) and fs[st.F_E_FOOD] == pytest.approx(0.125 * cap) and fs[st.F_ATK_DMG] == pytest.approx(0.2 * q)
    fa, ia = an.pack_animal_params(c)
    assert fa[an.AF_E_MAX] == cap and fa[an.AF_ATK_DMG] == pytest.approx(0.2 * q)
    # 꺼진 쪽은 옛 값 그대로
    fp0, _ = k.pack_params(cfg_of(max_age=12000))
    assert fp0[k.P_E_MAX] == 8.0 and fp0[k.P_E_REPRO] == 4.0 and fp0[k.P_E_FOOD] == 1.0


def test_store_world_conserves_energy_and_caps_stores():
    c = cfg_of(human_enabled=True, hum_store=True, max_age=12000)
    w = World(c)
    cap = hw.store_cap(c)
    assert w.s.energy[w.s.alive].max() == pytest.approx(0.25 * cap, rel=1e-5)        # 처음 개체는 e_start(상한의 1/4)
    w.run(700)
    w.check_sane()
    s = w.s
    assert s.counters[k.C_BIRTHS] > 0 or s.counters[k.C_EATEN] > 0
    assert rel_residual(w) < 1e-9
    egg = hw.eff(c).food_energy
    assert s.energy[s.alive].max() <= cap + egg + 1e-6                               # 상한을 넘으면 더 안 먹는다(마지막 한 알만큼만 넘을 수 있다)
    assert w.fp[k.P_E_MAX] == cap


def test_store_checkpoint_resume_equals_straight(tmp_path):
    c = cfg_of(human_enabled=True, hum_store=True, max_age=12000, hum_life_stat=True)
    a = World(c)
    a.run(150)
    path = ckpt.save(a, tmp_path / "ck")
    b, _ = ckpt.load(path)
    assert b.cfg.e_max == 8.0 and b.fp[k.P_E_MAX] == hw.store_cap(c)                 # 이어 읽어도 같은 eff가 다시 나온다
    a.run(100)
    b.run(100)
    assert a.state_hash() == b.state_hash()


# ---- U 큰 사냥감 ----
def _hunt_arena(n, **kw):
    """먹이가 안 나고 사냥감이 저절로 안 생기는 세계(테스트 prey 손 경기장). 개체는 에너지 30(장부 L_INJECT로 맞춤)."""
    w = World(small("ext", prey_enabled=True, n_prey=0, init_agents=n, min_agents=0, food_inflow=0.0, human_enabled=True, **kw))
    s = w.s
    a = s.alive
    s.ledger[k.L_INJECT] += float((30.0 - s.energy[a]).sum())
    s.energy[a] = 30.0
    return w


def _put_prey(w, x, y):
    s = w.s
    j = int(np.flatnonzero(~s.an_alive)[0])
    meat_e = w.fa[an.AF_MEAT_E]
    s.an_alive[j] = True
    s.an_kind[j] = an.ANIMAL_PREY
    s.an_x[j], s.an_y[j], s.an_heading[j] = x, y, 0.0
    s.an_hp[j] = w.fa[an.AF_HP]
    s.an_energy[j] = meat_e
    s.an_tx[j], s.an_ty[j] = x, y
    s.an_timer[j] = 0
    s.an_rest[j] = w.ia[an.AI_REST]
    s.an_born[j] = w.step_no
    s.ledger[k.L_SPAWN] += meat_e
    return j


def _ring(w, n, cx, cy, r=2.5):
    s, cfg = w.s, w.cfg
    idx = np.flatnonzero(s.alive)[:n]
    for q, i in enumerate(idx):
        ang = 2.0 * math.pi * q / n
        s.x[i] = (cx + r * math.cos(ang)) % cfg.world_w
        s.y[i] = (cy + r * math.sin(ang)) % cfg.world_h
        s.act[i] = 0.0
        s.act[i, ACT_ATTACK] = 1.0
    return idx


def _hunt(w, a, max_steps):
    """사냥감 a가 쓰러질 때까지 attack_animals만 부른다. 쓰러진 스텝 수(안 쓰러지면 None)."""
    for t in range(max_steps):
        an.attack_animals(w.step_no + t, w.s, w.fa, w.ia)
        if not w.s.an_alive[a]:
            return t + 1
    return None


def test_biggame_eff_and_off_is_old_rule():
    c = small("ext", prey_enabled=True, human_enabled=True, hum_biggame=True)
    e = hw.eff(c)
    assert e.prey_hp == pytest.approx(30.0 * 0.5 * c.attack_damage) and e.prey_regen == pytest.approx(c.prey_regen * e.prey_hp / c.prey_hp)
    assert hw.game_armor(c) == pytest.approx(2.5 * c.attack_damage)
    fa, _ = an.pack_animal_params(c)
    assert fa[an.AF_HW_ARMOR] == pytest.approx(0.5) and fa[an.AF_HP] == pytest.approx(3.0)
    fa0, _ = an.pack_animal_params(small("ext", prey_enabled=True))
    assert fa0[an.AF_HW_ARMOR] == 0.0 and fa0[an.AF_HP] == 20.0
    # 켜지 않으면 옛 규칙: 혼자 100스텝에 쓰러진다(test_prey의 곡선)
    w = _hunt_arena(1)
    a = _put_prey(w, 100.0, 100.0)
    _ring(w, 1, 100.0, 100.0)
    assert abs(_hunt(w, a, 200) - 100) <= 1


def test_biggame_solo_and_pair_cannot_kill_three_can():
    c = dict(hum_biggame=True, hum_game_n=3, hum_game_ttk=30.0)
    for n in (1, 2):
        w = _hunt_arena(n, **c)
        a = _put_prey(w, 100.0, 100.0)
        _ring(w, n, 100.0, 100.0)
        hp0 = float(w.s.an_hp[a])
        assert _hunt(w, a, 150) is None                                # 오래 쳐도 못 쓰러뜨린다(혼자 옛 규칙은 100스텝이면 쓰러졌다)
        assert w.s.an_hp[a] == hp0 and w.s.an_alive[a]                 # 생채기도 못 낸다
        assert w.s.counters[k.C_PREY_HITS] == n * 150                  # 쳤고(반격도 받았고) 소용없었다
        assert (w.s.energy[w.s.alive] < 30.0).all()                    # 반격만 받는다
        assert rel_residual(w) < 1e-9
    steps = {}
    for n in (3, 4, 6):
        w = _hunt_arena(n, **c)
        a = _put_prey(w, 100.0, 100.0)
        _ring(w, n, 100.0, 100.0)
        steps[n] = _hunt(w, a, 400)
        assert w.s.counters[k.C_PREY_KILLED] == 1 and w.s.counters[k.C_HUNTERS] == n
        assert rel_residual(w) < 1e-9
    assert abs(steps[3] - 30) <= 1                                     # 정확히 hum_game_n마리가 칠 때 hum_game_ttk스텝
    assert steps[4] < steps[3] and steps[6] == steps[4]                # 더 많이 치면 빨리(넷에서 포화)


def test_biggame_gives_no_bonus_energy_for_teamwork():
    out = {}
    for n in (3, 4):
        w = _hunt_arena(n, hum_biggame=True)
        a = _put_prey(w, 100.0, 100.0)
        _ring(w, n, 100.0, 100.0)
        body = float(w.s.an_energy[a])
        _hunt(w, a, 400)
        s = w.s
        meat = s.f_alive & (s.f_kind == k.KIND_MEAT)
        out[n] = float(s.f_energy[meat].sum())
        assert out[n] == pytest.approx(body, rel=1e-9)                 # 고기는 사냥감 몸에서 나온 것뿐 — 여럿이 쳤다고 더 생기지 않는다
    assert out[3] == pytest.approx(out[4], rel=1e-9)


def test_biggame_meals_sets_meat_total():
    c = small("ext", prey_enabled=True, human_enabled=True, hum_biggame=True, hum_game_meals=30.0)
    fa, _ = an.pack_animal_params(c)
    assert fa[an.AF_MEAT_E] == pytest.approx(30.0 * c.e_max)
    c = small("ext", prey_enabled=True, human_enabled=True, hum_biggame=True, hum_game_meals=30.0, hum_store=True, max_age=12000)
    fa, _ = an.pack_animal_params(c)
    assert fa[an.AF_MEAT_E] == pytest.approx(30.0 * hw.store_cap(c))
    assert fa[an.AF_MEAT_E] > 20 * hw.store_cap(c)                     # 한 개체 저장 상한의 여러 배


def test_biggame_world_runs_and_conserves():
    c = small("stage4", "ext", "conflict", prey_enabled=True, human_enabled=True, hum_biggame=True, hum_store=True, max_age=12000)
    w = World(c)
    w.run(500)
    w.check_sane()
    assert rel_residual(w) < 1e-9


# ---- V 들쭉날쭉 ----
def test_patchy_swaps_patch_settings_only():
    c = cfg_of(human_enabled=True, hum_patchy=True)
    e = hw.eff(c)
    assert (e.n_patches, e.patch_sigma, e.food_uniform_frac, e.patch_life) == (c.hum_patch_n, c.hum_patch_sigma, c.hum_patch_uniform, c.hum_patch_life)
    assert e.food_inflow == c.food_inflow and e.food_energy == c.food_energy        # 평균 공급은 그대로
    fp, ip = k.pack_params(c)
    assert ip[k.Q_N_PATCH] == c.hum_patch_n and ip[k.Q_PATCH_LIFE] == c.hum_patch_life
    assert fp[k.P_PATCH_SIGMA] == c.hum_patch_sigma and fp[k.P_UNIFORM] == c.hum_patch_uniform
    fp0, ip0 = k.pack_params(cfg_of())
    assert ip0[k.Q_N_PATCH] == 4 and fp0[k.P_UNIFORM] == 0.15                        # small()의 옛 값
    w = World(c)
    w.run(300)
    assert rel_residual(w) < 1e-9


# ---- W 포식자는 무리 앞에서 물러남 ----
def _pred_arena(n, **kw):
    cfg = small("ext", prey_enabled=True, n_prey=0, predator_enabled=True, pred_solo_n=0, pred_pack_n=0, init_agents=n, min_agents=0,
                food_inflow=0.0, human_enabled=True, hum_pred_group=True, **kw)
    w = World(cfg)
    s = w.s
    s.ledger[k.L_INJECT] += float((3.0 - s.energy[s.alive]).sum())
    s.energy[s.alive] = 3.0
    s.age[s.alive] = cfg.repro_min_age + 10
    s.asleep[:] = 0.0
    return w


def _put_pred(w, x, y):
    s, cfg = w.s, w.cfg
    j = int(np.flatnonzero(~s.an_alive)[0])
    an._new_animal(s, j, an.ANIMAL_PRED, x, y, 0.0, cfg.pred_solo_hp, 5.0, w.step_no, cfg.prey_rest)
    s.ledger[k.L_INJECT] += 5.0
    return j


def _near_and_move(w):
    s = w.s
    inv = w.fp[k.P_INV_CELL]
    k.build_grid(s.x, s.y, s.alive, inv, int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)
    hw.step(w.step_no, s, s.hum_p, w.fp, w.ip)
    an.pred_move(w.step_no, s, w.fa, w.ia)


def test_pred_group_flags_pack():
    c = small("ext", prey_enabled=True, predator_enabled=True, human_enabled=True, hum_pred_group=True, hum_pred_n=4, hum_pred_p=0.3)
    fa, ia = an.pack_animal_params(c)
    assert ia[an.AI_HW_PRED_N] == 4 and ia[an.AI_HW_ADULT] == c.repro_min_age and fa[an.AF_HW_PRED_P] == 0.3
    fa, ia = an.pack_animal_params(small("ext", prey_enabled=True, predator_enabled=True))
    assert ia[an.AI_HW_PRED_N] == 0


def test_pred_skips_group_but_takes_lone_sleeping_and_baby():
    # 셋이 모여 있으면(깨어 있는 어른 셋) 포식자는 덤비지 않는다
    w = _pred_arena(3)
    s = w.s
    for i, (x, y) in enumerate(((100.0, 100.0), (102.0, 100.0), (101.0, 102.0))):
        s.x[i], s.y[i] = x, y
    j = _put_pred(w, 104.0, 101.0)                                     # 셋 모두 매복 거리(6) 안
    _near_and_move(w)
    assert (s.hw_near[:3] == 2.0).all()
    assert s.an_tgt[j] == -1 and w.s.counters[k.C_CHASES] == 0
    # 혼자면 덤빈다
    w = _pred_arena(3)
    s = w.s
    s.x[:3], s.y[:3] = (100.0, 200.0, 300.0), (100.0, 100.0, 100.0)
    j = _put_pred(w, 104.0, 100.0)
    _near_and_move(w)
    assert s.an_tgt[j] == 0 and s.counters[k.C_CHASES] == 1
    # 곁의 둘이 자고 있으면 무리가 아니다(깨어 있는 어른만 센다) — 자는 개체 · 혼자는 먼저 겨눠진다
    w = _pred_arena(3)
    s = w.s
    for i, (x, y) in enumerate(((100.0, 100.0), (102.0, 100.0), (101.0, 102.0))):
        s.x[i], s.y[i] = x, y
    s.asleep[1] = s.asleep[2] = 1.0
    j = _put_pred(w, 104.0, 101.0)
    _near_and_move(w)
    assert s.hw_near[0] == 0.0 and s.hw_near[1] == 1.0     # 자는 곁은 세지 않는다
    assert s.an_tgt[j] != -1                               # 그래서 겨눠진다(가장 가까운 자는 개체)
    # 아기(어른이 아님)만 모여 있으면 무리가 아니다
    w = _pred_arena(3)
    s = w.s
    s.age[:3] = 5
    for i, (x, y) in enumerate(((100.0, 100.0), (102.0, 100.0), (101.0, 102.0))):
        s.x[i], s.y[i] = x, y
    j = _put_pred(w, 104.0, 101.0)
    _near_and_move(w)
    assert (s.hw_near[:3] == 0.0).all() and s.an_tgt[j] != -1


def test_pred_group_p_is_a_coin_not_a_bonus():
    # p = 1이면 무리 앞에서도 늘 덤빈다(규칙이 없는 것과 같다) · 0 < p < 1이면 동전으로 갈린다 · 같은 (칸, 스텝)이면 같은 결과
    def trial(p):
        w = _pred_arena(3, hum_pred_p=p)
        s = w.s
        for i, (x, y) in enumerate(((100.0, 100.0), (102.0, 100.0), (101.0, 102.0))):
            s.x[i], s.y[i] = x, y
        j = _put_pred(w, 104.0, 101.0)
        _near_and_move(w)
        return s.an_tgt[j] != -1
    assert bool(trial(1.0)) is True and bool(trial(0.0)) is False
    hits = 0
    for step0 in range(40):
        w = _pred_arena(3, hum_pred_p=0.5)
        s = w.s
        for i, (x, y) in enumerate(((100.0, 100.0), (102.0, 100.0), (101.0, 102.0))):
            s.x[i], s.y[i] = x, y
        j = _put_pred(w, 104.0, 101.0)
        w.step_no = step0
        _near_and_move(w)
        hits += int(s.an_tgt[j] != -1)
    assert 5 <= hits <= 35


def test_pred_group_world_runs_and_conserves():
    c = small("stage4", "ext", "conflict", prey_enabled=True, prey_breed=True, predator_enabled=True, max_animals=128,
              human_enabled=True, hum_pred_group=True, hum_life_stat=True)
    w = World(c)
    w.run(600)
    w.check_sane()
    assert rel_residual(w) < 1e-9
    assert w.s.hw_near[w.s.alive].max() >= 0


# ---- 혼자 대 무리 속 수명 통계 ----
def test_near_adults_counts_awake_adults_only():
    w = _pred_arena(4)
    s = w.s
    cfg = w.cfg
    for i, (x, y) in enumerate(((100.0, 100.0), (110.0, 100.0), (100.0, 115.0), (300.0, 300.0))):
        s.x[i], s.y[i] = x, y
    s.asleep[2] = 1.0
    s.age[1] = 3                                                       # 아기
    inv = w.fp[k.P_INV_CELL]
    k.build_grid(s.x, s.y, s.alive, inv, int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)
    hw.near_adults(s.x, s.y, s.alive, s.asleep, s.age, s.a_start, s.a_items, cfg.world_w, cfg.world_h, inv, int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]),
                   16.0, float(cfg.repro_min_age), s.hw_near)
    assert s.hw_near[0] == 0.0           # 곁의 둘은 아기 · 자는 개체
    assert s.hw_near[1] == 1.0 and s.hw_near[2] == 1.0 and s.hw_near[3] == 0.0
    # 세계 가장자리를 감아 센다
    s.x[3], s.y[3] = cfg.world_w - 3.0, 100.0
    s.x[0], s.y[0] = 4.0, 100.0
    s.age[1] = cfg.repro_min_age + 5
    k.build_grid(s.x, s.y, s.alive, inv, int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)
    hw.near_adults(s.x, s.y, s.alive, s.asleep, s.age, s.a_start, s.a_items, cfg.world_w, cfg.world_h, inv, int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]),
                   16.0, float(cfg.repro_min_age), s.hw_near)
    assert s.hw_near[0] >= 1.0 and s.hw_near[3] >= 1.0


def test_life_stat_does_not_change_the_world_and_reports():
    pre = dict(max_age=500)
    a = World(cfg_of(human_enabled=True, **pre))
    b = World(cfg_of(human_enabled=True, hum_life_stat=True, **pre))
    a.run(900)
    b.run(900)
    for n in ("x", "y", "energy", "ids", "age", "alive"):
        assert np.array_equal(getattr(a.s, n), getattr(b.s, n)), n      # 재기만 하고 세계는 안 바꾼다
    assert rel_residual(b) < 1e-9
    sm = b.summary(window=False)
    assert sm["hw_deaths_n"] > 6 and "life_solo" in sm and "life_group" in sm
    assert 0.0 <= sm["hw_soc_lo"] <= sm["hw_soc_hi"] <= 1.0
    ds = sum(v for key, v in sm.items() if key.startswith("dshare_") and key not in ("dshare_sick", "dshare_nutri"))
    assert ds == pytest.approx(1.0)
    assert sm["life_solo"] > 0 and sm["life_group"] > 0
    al = b.s.alive
    assert (b.s.hm_soc[al] >= 0.0).all() and (b.s.hm_soc[al] <= 1.0).all()
    # 창: window=True가 끊고, 다음 줄은 그 뒤의 죽음만 본다
    n1 = b.summary()["hw_deaths_n"]
    assert n1 == sm["hw_deaths_n"]
    assert b.summary()["hw_deaths_n"] == 0
    assert "life_solo" not in a.summary()


def test_life_stat_soc_is_lifetime_mean():
    w = World(cfg_of(human_enabled=True, hum_life_stat=True))
    s = w.s
    i, j = (int(q) for q in np.flatnonzero(s.alive)[:2])
    s.age[s.alive] = 0                                   # 나머지는 아기(어른이 아니라 곁으로 안 센다)
    s.x[j], s.y[j] = s.x[i] + 3.0, s.y[i]
    s.age[j] = w.cfg.repro_min_age + 50                  # 곁의 어른 하나
    assert float(s.hm_soc[i]) == 0.0
    for t in range(4):                                   # 나이 t의 스텝마다 갱신: 곁이 있는 스텝 둘 · 없는 스텝 둘 → 평생 평균 0.5
        s.age[i] = t
        if t == 2:
            s.x[j], s.y[j] = (s.x[i] + 100.0) % w.cfg.world_w, s.y[i]
        k.build_grid(s.x, s.y, s.alive, w.fp[k.P_INV_CELL], int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)
        hw.step(0, s, s.hum_p, w.fp, w.ip)
        assert float(s.hm_soc[i]) == pytest.approx([1.0, 1.0, 2 / 3, 0.5][t])


def test_life_stat_checkpoint_resume_and_old_checkpoint(tmp_path):
    c = cfg_of(human_enabled=True, hum_life_stat=True, max_age=500)
    a = World(c)
    a.run(150)
    path = ckpt.save(a, tmp_path / "ck")
    b, _ = ckpt.load(path)
    assert np.array_equal(a.s.hm_soc, b.s.hm_soc)
    a.run(120)
    b.run(120)
    assert a.state_hash() == b.state_hash()
    # 옛 체크포인트: hm_soc 키가 없으면 0으로 채워 읽는다
    w = World(cfg_of())
    w.run(30)
    arrays = {n: v for n, v in w.state_arrays().items() if n != "hm_soc"}
    w2 = World(cfg_of(), populate=False)
    w2.load_arrays(arrays)
    assert (w2.s.hm_soc == 0).all()
    assert w2.state_hash() == w.state_hash()


def test_set_config_repacks_world_switches():
    w = World(cfg_of(human_enabled=True))
    assert w.s.hum_p[hw.HW_STAT_ON] == 0.0 and w.fp[k.P_E_MAX] == 8.0
    w.set_config(dataclasses.replace(w.cfg, hum_life_stat=True, hum_store=True, max_age=w.cfg.max_age))
    assert w.s.hum_p[hw.HW_STAT_ON] == 1.0 and w.s.hum_p[hw.HW_NEAR_ON] == 1.0
    assert w.fp[k.P_E_MAX] == pytest.approx(hw.store_cap(w.cfg))                     # 갈래에서 켜면 저장 상한이 바로 줄어든다
    assert w.fa[an.AF_E_MAX] == w.fp[k.P_E_MAX]
