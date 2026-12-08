"""먹이사슬 시험: 초식 동물(prey_breed)과 포식자 두 종(predator_enabled). 장부가 닫히는가, 끄면 옛 해시 그대로인가,
체크포인트를 저장 · 불러온 뒤 같은가, 붙잡기 · 구하기 · 쓰러뜨리기 · 굶음 · 나뉨 · 뜯기 · 포식자 감각.

    python3 -m pytest -q tests/test_foodchain.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_harsh import PINNED_EXT_HASH_300, _place  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import animals as an  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import ACT_ATTACK, EXT_PRED  # noqa: E402
from kkumteul.world import World, attack_newly_on  # noqa: E402

FC = dict(prey_enabled=True, prey_breed=True, predator_enabled=True, max_animals=128)


def _fc_world(**kw):
    return World(small("stage4", "ext", "conflict", **{**FC, **kw}))


def _n(s, kind):
    return int((s.an_alive & (s.an_kind == kind)).sum())


# ---- 설정 ----
def test_foodchain_config_validated():
    with pytest.raises(ValueError):
        small("ext", prey_breed=True)                       # 사냥감이 꺼져 있다
    with pytest.raises(ValueError):
        small(predator_enabled=True)                        # 확장 크기가 아니다
    with pytest.raises(ValueError):
        small("ext", predator_enabled=True, passive=True)
    for kw in (dict(pred_eff=0.0), dict(pred_eff=1.5), dict(pred_grab=0), dict(pred_solo_speed=0.0),
               dict(pred_solo_n=-1), dict(prey_breed_split=0.0), dict(pred_strike=-0.1)):
        with pytest.raises(ValueError):
            small("ext", **FC, **kw)
    cfg = small("ext", predator_enabled=True)
    assert cfg.animals_on and cfg.field_cap and cfg.needs_ext


def test_attack_newly_on_keeps_evolved_attack():
    # 공격이 이미 켜진 세계에서 동물을 켜는 것은 처음이 아니다(진화한 공격 편향을 지우지 않는다)
    assert not attack_newly_on(small("ext", "conflict"), small("ext", "conflict", predator_enabled=True))
    assert attack_newly_on(small("ext"), small("ext", predator_enabled=True))


# ---- 장부 · 해시 · 체크포인트 ----
def test_foodchain_ledger_closes_long():
    w = _fc_world()
    w.run(3000)
    w.check_sane()
    s, c = w.s, w.s.counters
    assert rel_residual(w) < 1e-9
    assert c[k.C_FC_INJECT] >= 3                            # 세 종을 들여왔다
    assert c[k.C_FC_GRABS] > 0 and c[k.C_DEATH_PREDATED] + c[k.C_FC_PREY_EATEN] > 0
    assert c[k.C_FC_PREY_BORN] > 0
    assert _n(s, an.ANIMAL_PREY) > 0
    sm = w.summary()
    assert sm["fc_predated"] == c[k.C_DEATH_PREDATED] and "fc_pack_alive" in sm
    # 죽은 동물 칸에는 먹이사슬 상태가 남지 않는다(칸을 다시 쓸 때 해시에 안 섞이게)
    dead = ~s.an_alive
    assert (s.an_tgt[dead] == -1).all() and (s.an_tid[dead] == -1).all()


def test_off_worlds_keep_pinned_hash():
    for presets, h in PINNED_EXT_HASH_300.items():
        w = World(small(*presets)); w.run(300)
        assert w.state_hash() == h


def test_hash_ignores_zero_foodchain_tail():
    w = World(small("harsh", prey_enabled=True)); w.run(80)
    h = w.state_hash()
    w.s = w.s._replace(counters=w.s.counters[:k.N_COUNTERS_HARSH].copy())
    assert w.state_hash() == h                              # 먹이사슬 꼬리가 0이면 먹이사슬 앞 길이 해시와 같다
    w2 = World(small("harsh", prey_enabled=True)); w2.run(80)
    w2.s.counters[k.C_FC_GRABS] = 1
    assert w2.state_hash() != h


def test_foodchain_checkpoint_roundtrip(tmp_path):
    w = _fc_world()
    w.run(500)
    path = ckpt.save(w, tmp_path)
    w2, _ = ckpt.load(path)
    assert w2.state_hash() == w.state_hash()
    assert int(w2.s.an_alive.sum()) == int(w.s.an_alive.sum()) > 0
    w.run(300)
    w2.run(300)
    assert w2.state_hash() == w.state_hash()
    assert rel_residual(w2) < 1e-9


def test_branch_grows_animal_arrays(tmp_path):
    # 동물 칸 64로 저장한 사냥감 세계를 128칸 포식자 설정으로 읽는다: 산 사냥감은 그대로, 뒤는 빈 칸
    w = World(small("harsh", prey_enabled=True)); w.run(300)
    assert w.s.an_alive.any()
    path = ckpt.save(w, tmp_path)
    w2, _ = ckpt.load(path, small("harsh", prey_enabled=True, predator_enabled=True, max_animals=128))
    assert w2.s.an_alive.shape[0] == 128
    assert w2.state_hash() == w.state_hash()                # 산 칸만 해시에 들어간다
    assert (w2.s.an_tgt[64:] == -1).all() and not w2.s.an_alive[64:].any()
    w2.run(200)
    assert rel_residual(w2) < 1e-9


def test_branch_grows_food_arrays(tmp_path):
    # 먹이 알 상한을 올린 설정으로 읽는다(알이 작아지는 갈래): 있던 먹이는 그대로, 뒤는 빈 칸. 줄여 읽기는 여전히 막힌다
    w = World(small("harsh")); w.run(300)
    n0, cap0 = w.s.fx.shape[0], w.cfg.food_cap
    alive0 = int(w.s.f_alive.sum())
    assert alive0 > 0
    path = ckpt.save(w, tmp_path)
    w2, _ = ckpt.load(path, small("harsh", food_cap=cap0 * 3))
    assert w2.cfg.food_cap == cap0 * 3 and w2.s.fx.shape[0] == n0 + cap0 * 2
    assert (w2.s.fx[:n0] == w.s.fx).all() and (w2.s.f_energy[:n0] == w.s.f_energy).all()
    assert int(w2.s.f_alive.sum()) == alive0 and not w2.s.f_alive[n0:].any() and (w2.s.f_holder[n0:] == -1).all()
    w2.run(200)
    assert rel_residual(w2) < 1e-9
    with pytest.raises(ValueError):
        ckpt.load(path, small("harsh", food_cap=cap0 // 2))


def test_old_checkpoint_without_foodchain_fields_loads_exact(tmp_path):
    w = World(small("harsh", prey_enabled=True)); w.run(300)
    path = ckpt.save(w, tmp_path)
    with np.load(path) as z:
        arrays = {n: z[n] for n in z.files}
    del arrays["an_tgt"], arrays["an_tid"]
    arrays["counters"] = arrays["counters"][:k.N_COUNTERS_HARSH].copy()
    np.savez(path, **arrays)
    meta_path = path.with_suffix(".json")
    meta = json.loads(meta_path.read_text())
    meta["npz_sha256"] = ckpt.file_sha256(path)
    meta_path.write_text(json.dumps(meta))
    w2, _ = ckpt.load(path)                                 # 저장 해시 검증을 켠 채로
    assert w2.state_hash() == w.state_hash()


# ---- 손 경기장: 커널을 직접 부른다 ----
def _arena(n, energy=3.0, **kw) -> World:
    """먹이가 나지 않고 동물이 저절로 안 생기는 세계. 개체 n마리는 에너지 energy(장부 L_INJECT로 맞춤)."""
    cfg = small("ext", prey_enabled=True, n_prey=0, predator_enabled=True, pred_solo_n=0, pred_pack_n=0,
                init_agents=n, min_agents=0, food_inflow=0.0, **kw)
    w = World(cfg)
    s = w.s
    a = s.alive
    s.ledger[k.L_INJECT] += float((energy - s.energy[a]).sum())
    s.energy[a] = energy
    return w


def _put_pred(w, x, y, kind=an.ANIMAL_PRED, e=5.0) -> int:
    s, cfg = w.s, w.cfg
    j = int(np.flatnonzero(~s.an_alive)[0])
    hp = cfg.pred_pack_hp if kind == an.ANIMAL_PACK else cfg.pred_solo_hp
    an._new_animal(s, j, kind, x, y, 0.0, hp, e, w.step_no, cfg.prey_rest)
    s.ledger[k.L_INJECT] += e
    return j


def _pred_steps(w, n, idx=(), attackers=()):
    """포식자 커널만 차례로(pred_move → attack_animals → pred_kill) n스텝. 죽인 개체 수 합을 돌려준다."""
    s = w.s
    nd = 0
    for _ in range(n):
        step = w.step_no
        an.pred_move(step, s, w.fa, w.ia)
        for i in idx:
            s.act[i] = 0.0
            s.vx[i] = s.vy[i] = 0.0
        for i in attackers:
            s.act[i, ACT_ATTACK] = 1.0
        an.attack_animals(step, s, w.fa, w.ia)
        nd += an.pred_kill(step, s, w.fa, w.ia)
        w.step_no += 1
    return nd


def test_lone_victim_is_grabbed_and_killed():
    w = _arena(1, energy=6.0)
    s, cfg = w.s, w.cfg
    i = int(np.flatnonzero(s.alive)[0])
    s.x[i], s.y[i] = 100.0, 100.0
    j = _put_pred(w, 104.0, 100.0)                          # 매복 거리(6) 안
    e_pred0 = float(s.an_energy[j])
    n = cfg.pred_grab + 2
    nd = _pred_steps(w, n, idx=[i], attackers=[i])          # 붙잡힌 개체 혼자 쳐도 놓치지 않는다
    assert nd == 1 and not s.alive[i]
    assert s.counters[k.C_DEATH_PREDATED] == 1 and s.counters[k.C_RESCUES] == 0
    assert int(s.dbuf[0, 2]) == k.DEATH_PREDATED
    assert s.an_energy[j] - (e_pred0 - n * cfg.pred_basal) > 1.0     # 몸의 효율 몫을 얻었다
    assert s.an_timer[j] > 0 and s.an_tgt[j] == -1          # 먹으며 쉰다
    assert rel_residual(w) < 1e-9


def test_group_rescues_victim():
    w = _arena(3)
    s, cfg = w.s, w.cfg
    vic, h1, h2 = np.flatnonzero(s.alive)[:3]
    s.x[vic], s.y[vic] = 100.0, 100.0
    s.x[h1], s.y[h1] = 200.0, 200.0                         # 처음엔 멀리(포식자가 고르지 않게)
    s.x[h2], s.y[h2] = 200.0, 220.0
    j = _put_pred(w, 103.5, 100.0)
    _pred_steps(w, 2, idx=[vic, h1, h2])                    # 붙잡는다(아무도 안 친다)
    assert s.an_tgt[j] == vic and s.an_timer[j] > 0
    s.x[h1], s.y[h1] = s.an_x[j], s.an_y[j] + 1.5           # 둘이 달려와 친다 → 놓친다
    s.x[h2], s.y[h2] = s.an_x[j], s.an_y[j] - 1.5
    _pred_steps(w, 1, idx=[vic, h1, h2], attackers=[h1, h2])
    assert s.counters[k.C_RESCUES] == 1 and s.an_tgt[j] == -1 and s.an_timer[j] == cfg.pred_retreat
    assert s.counters[k.C_FC_PRED_HITS] == 2
    assert s.an_hp[j] < cfg.pred_solo_hp
    _pred_steps(w, cfg.pred_grab + 2, idx=[vic, h1, h2])
    assert s.alive[vic] and s.counters[k.C_DEATH_PREDATED] == 0
    assert rel_residual(w) < 1e-9


def test_group_kills_predator_into_meat():
    w = _arena(4)
    s, cfg = w.s, w.cfg
    idx = np.flatnonzero(s.alive)[:4]
    for q, i in enumerate(idx):
        ang = 2.0 * math.pi * q / 4
        s.x[i], s.y[i] = 100.0 + 2.0 * math.cos(ang), 100.0 + 2.0 * math.sin(ang)
    j = _put_pred(w, 100.0, 100.0, e=6.0)
    s.an_timer[j] = 500                                     # 쉬는 중(사냥 안 함)
    s.an_hp[j] = 1.0
    meat0 = int((s.f_alive & (s.f_kind == k.KIND_MEAT)).sum())
    for _ in range(5):
        _pred_steps(w, 1, idx=idx, attackers=idx)
        if not s.an_alive[j]:
            break
    assert not s.an_alive[j] and s.counters[k.C_FC_SOLO_KILLED] == 1
    assert int((s.f_alive & (s.f_kind == k.KIND_MEAT)).sum()) - meat0 == cfg.pred_meat
    assert rel_residual(w) < 1e-9


def test_predators_starve_into_ledger():
    w = _arena(0)
    s = w.s
    j = _put_pred(w, 50.0, 50.0, e=0.01)
    p = _put_pred(w, 150.0, 150.0, kind=an.ANIMAL_PACK, e=0.01)
    _pred_steps(w, 5)
    assert not s.an_alive[j] and not s.an_alive[p]
    assert s.counters[k.C_FC_SOLO_STARVED] == 1 and s.counters[k.C_FC_PACK_STARVED] == 1
    assert rel_residual(w) < 1e-9


def test_predator_splits_at_threshold():
    w = _arena(0)
    s, cfg = w.s, w.cfg
    j = _put_pred(w, 50.0, 50.0, kind=an.ANIMAL_PACK, e=cfg.pred_split + 1.0)
    s.an_born[j] = -10
    an.pred_kill(5, s, w.fa, w.ia)
    assert _n(s, an.ANIMAL_PACK) == 2 and s.counters[k.C_FC_PACK_BORN] == 1
    kids = np.flatnonzero(s.an_alive & (s.an_kind == an.ANIMAL_PACK))
    assert s.an_energy[kids].sum() == pytest.approx(cfg.pred_split + 1.0, rel=1e-12)
    assert rel_residual(w) < 1e-9


def _put_herb(w, x, y, e):
    s = w.s
    a = int(np.flatnonzero(~s.an_alive)[0])
    an._new_animal(s, a, an.ANIMAL_PREY, x, y, 0.0, w.cfg.prey_hp, e, 0, w.cfg.prey_rest)
    s.ledger[k.L_INJECT] += e
    return a


def test_herbivore_grazes_field_food_not_bush_then_splits_and_starves():
    w = _arena(0, prey_breed=True, prey_breed_init=0, prey_breed_flee=0.0)
    s, cfg = w.s, w.cfg
    a = _put_herb(w, 60.0, 60.0, 5.0)
    f = _place(w, e=1.0, x=61.0, y=60.0)
    b = _place(w, e=1.0, x=60.0, y=61.0, kind=k.KIND_MEAT)  # 고기는 안 먹는다
    gw, gh = int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH])
    k.build_grid(s.fx, s.fy, s.f_alive, w.fp[k.P_INV_CELL], gw, gh, s.f_start, s.f_items, s.cursor)
    an.prey_breed_pass(1, s, w.fa, w.ia)
    assert not s.f_alive[f] and s.f_alive[b]
    assert s.an_energy[a] == pytest.approx(5.0 + 1.0 - cfg.prey_breed_basal, rel=1e-12)
    s.an_energy[a] += cfg.prey_breed_split                  # 문턱을 넘긴다(장부에 적는다)
    s.ledger[k.L_INJECT] += cfg.prey_breed_split
    an.prey_breed_pass(2, s, w.fa, w.ia)
    assert _n(s, an.ANIMAL_PREY) == 2 and s.counters[k.C_FC_PREY_BORN] == 1
    assert rel_residual(w) < 1e-9
    w2 = _arena(0, prey_breed=True, prey_breed_init=0, prey_breed_flee=0.0)
    h = _put_herb(w2, 60.0, 60.0, 0.001)
    an.prey_breed_pass(1, w2.s, w2.fa, w2.ia)
    assert not w2.s.an_alive[h] and w2.s.counters[k.C_FC_PREY_STARVED] == 1
    assert rel_residual(w2) < 1e-9


def test_herbivores_injected_and_flee():
    w = _arena(0, prey_breed=True, prey_breed_init=5)
    s = w.s
    an.fc_inject(0, s, w.fa, w.ia)
    assert _n(s, an.ANIMAL_PREY) == 5 and s.counters[k.C_FC_INJECT] == 1
    an.fc_inject(1, s, w.fa, w.ia)                          # 산 것이 있으면 안 들여온다
    assert _n(s, an.ANIMAL_PREY) == 5
    a = int(np.flatnonzero(s.an_alive)[0])
    x0 = float(s.an_x[a])
    _put_pred(w, (x0 + 3.0) % w.cfg.world_w, float(s.an_y[a]))
    gw, gh = int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH])
    k.build_grid(s.fx, s.fy, s.f_alive, w.fp[k.P_INV_CELL], gw, gh, s.f_start, s.f_items, s.cursor)
    an.prey_breed_pass(2, s, w.fa, w.ia)
    assert k._wdiff(s.an_x[a] - x0, w.cfg.world_w) < 0.0     # 포식자 반대쪽으로
    assert rel_residual(w) < 1e-9


def test_predator_sense_writes_ext_pred():
    w = _arena(1)
    s, cfg = w.s, w.cfg
    i = int(np.flatnonzero(s.alive)[0])
    s.x[i], s.y[i], s.heading[i] = 100.0, 100.0, 0.0
    _put_pred(w, 108.0, 100.0, kind=an.ANIMAL_PACK)
    col = cfg.ext_in0 + EXT_PRED
    s.obs[i, col:col + 2] = 9.0
    args = (s.an_alive, s.an_kind, s.an_x, s.an_y, an.ANIMAL_PRED, an.ANIMAL_PACK, cfg.pred_radius,
            cfg.vision_range, cfg.vision_fov, cfg.world_w, cfg.world_h)
    an.sense_animals2(s.alive, s.x, s.y, s.heading, s.obs, col, *args)
    assert s.obs[i, col] == pytest.approx(1.0 - (8.0 - cfg.pred_radius) / cfg.vision_range)
    assert s.obs[i, col + 1] == pytest.approx(0.0, abs=1e-12)
    s.heading[i] = math.pi                                  # 등 뒤면 안 보인다
    an.sense_animals2(s.alive, s.x, s.y, s.heading, s.obs, col, *args)
    assert s.obs[i, col] == 0.0 and s.obs[i, col + 1] == 0.0


# ---- 스위치: 느린 유입 pred_immig_p · 배고플 때만 사람을 겨눔 pred_human_hungry ----
def _immig_world(p):
    return World(small("ext", prey_enabled=True, n_prey=0, predator_enabled=True, pred_solo_n=2, pred_pack_n=0,
                       init_agents=0, min_agents=0, food_inflow=0.0, pred_immig_p=p))


def test_pred_immig_p_slows_reintroduction():
    w = _immig_world(1e-9)                                  # 거의 안 들어온다: 0마리로 남는다
    for t in range(50):
        an.fc_inject(t, w.s, w.fa, w.ia)
    assert _n(w.s, an.ANIMAL_PRED) == 0 and w.s.counters[k.C_FC_INJECT] == 0
    w = _immig_world(1.0)                                   # 1이면 바로
    an.fc_inject(0, w.s, w.fa, w.ia)
    assert _n(w.s, an.ANIMAL_PRED) == 2
    with pytest.raises(ValueError):
        small("ext", pred_immig_p=1.5)


def _hungry_tgt(hungry, herb):
    w = _arena(1, pred_human_hungry=hungry)
    s = w.s
    i = int(np.flatnonzero(s.alive)[0])
    s.x[i], s.y[i] = 100.0, 100.0
    j = _put_pred(w, 104.0, 100.0)                          # 사람은 4 · 사냥감은 5 떨어져 있다
    if herb:
        _put_herb(w, 109.0, 100.0, 3.0)
    an.pred_move(w.step_no, s, w.fa, w.ia)
    return int(s.an_tgt[j])


def test_pred_human_hungry_gates_human_targets():
    assert _hungry_tgt(-1.0, True) == 0                     # 꺼짐: 가까운 사람
    assert _hungry_tgt(1e9, True) == 0                      # 아주 크게(늘 배고픔): 옛과 같다
    assert _hungry_tgt(0.0, True) <= -2                     # 늘 배부름: 사냥감
    assert _hungry_tgt(0.0, False) == -1                    # 사냥감이 없으면 대상 없음
    for hungry, want in ((0.0, -1), (1e9, 0)):              # 무리 종: 동료가 쫓는 사람을 이어받는가
        w = _arena(1, pred_human_hungry=hungry)
        s = w.s
        i = int(np.flatnonzero(s.alive)[0])
        s.x[i], s.y[i] = 100.0, 100.0
        a = _put_pred(w, 104.0, 100.0, kind=an.ANIMAL_PACK)
        b = _put_pred(w, 110.0, 100.0, kind=an.ANIMAL_PACK)
        s.an_tgt[a], s.an_tid[a], s.an_timer[a] = i, s.ids[i], -1
        an.pred_move(w.step_no, s, w.fa, w.ia)
        assert s.an_tgt[b] == want


def test_pred_switches_keep_ledger_closed():
    w = _fc_world(pred_immig_p=0.02, pred_human_hungry=8.0)
    w.run(1500)
    w.check_sane()
    assert rel_residual(w) < 1e-9


def test_grass_feeds_only_herbivores_shared_and_capped_and_ledger_closes():
    w = _arena(0, prey_breed=True, prey_breed_init=0, prey_breed_flee=0.0, prey_grass=0.01, prey_grass_bite=0.008)
    s, cfg = w.s, w.cfg
    a = _put_herb(w, 60.0, 60.0, 5.0)
    an.prey_breed_pass(1, s, w.fa, w.ia)
    assert s.an_energy[a] == pytest.approx(5.0 + 0.008 - cfg.prey_breed_basal, rel=1e-12)     # 혼자면 상한까지
    b = _put_herb(w, 20.0, 20.0, 5.0)
    c = _put_herb(w, 90.0, 90.0, cfg.prey_breed_full + 1.0)                                          # 배부른 것은 안 뜯는다(몫은 그대로 셋으로 나뉜다)
    an.prey_breed_pass(2, s, w.fa, w.ia)
    assert s.an_energy[b] == pytest.approx(5.0 + 0.01 / 3 - cfg.prey_breed_basal, rel=1e-12)
    assert s.ledger[k.L_SPAWN] == pytest.approx(0.008 + 2 * 0.01 / 3, rel=1e-12)                # 배부른 c는 안 뜯었다(그 뒤 나뉘는 것은 옛 동작)
    assert rel_residual(w) < 1e-9


def test_pred_carcass_leaves_uneaten_share():
    """pred_carcass=1: 포식자가 못 먹은 몫(1 − pred_eff)이 주검으로 남고 장부가 닫힌다. 0이면 옛 동작(안 남음)."""
    left = {}
    for on in (0, 1):
        w = _arena(1, energy=6.0, pred_carcass=on)
        s, cfg = w.s, w.cfg
        i = int(np.flatnonzero(s.alive)[0])
        s.x[i], s.y[i] = 100.0, 100.0
        _put_pred(w, 104.0, 100.0)
        assert _pred_steps(w, cfg.pred_grab + 2, idx=[i]) == 1
        m = s.f_alive & (s.f_kind == k.KIND_CORPSE)
        left[on] = float(s.f_energy[m].sum())
        assert rel_residual(w) < 1e-9
    assert left[0] == 0.0 and left[1] > 0.5


def test_pred_throw_release_switch():
    """pred_throw_release=1: 던져 맞은 포식자도 붙잡은 것을 놓는다. 0이면 안 놓는다."""
    for on in (0, 1):
        w = _arena(1, pred_throw_release=on)
        s, cfg = w.s, w.cfg
        vic = int(np.flatnonzero(s.alive)[0])
        s.x[vic], s.y[vic] = 100.0, 100.0
        j = _put_pred(w, 103.5, 100.0)
        _pred_steps(w, 2, idx=[vic])
        assert s.an_tgt[j] == vic and s.an_timer[j] > 0
        s.an_thr_n[j] = 1
        s.an_thr_d[j] = 0.2
        _pred_steps(w, 1, idx=[vic])
        assert (s.an_tgt[j] == -1) == bool(on) and s.counters[k.C_RESCUES] == on


def test_pred_throw_release_2_only_when_someone_else_threw():
    """pred_throw_release=2: 붙잡힌 이가 던져 맞혀도 안 놓고(an_thr_o 0), 다른 이가 던져 맞히면 놓는다(an_thr_o 1). 1은 옛대로 둘 다 놓는다."""
    for mode, thr_o, want_free in ((1, 0, True), (2, 0, False), (2, 1, True), (0, 1, False)):
        w = _arena(1, pred_throw_release=mode)
        s = w.s
        vic = int(np.flatnonzero(s.alive)[0])
        s.x[vic], s.y[vic] = 100.0, 100.0
        j = _put_pred(w, 103.5, 100.0)
        _pred_steps(w, 2, idx=[vic])
        assert s.an_tgt[j] == vic and s.an_timer[j] > 0
        s.an_thr_n[j] = 1
        s.an_thr_o[j] = thr_o
        s.an_thr_d[j] = 0.2
        _pred_steps(w, 1, idx=[vic])
        assert (s.an_tgt[j] == -1) == want_free, (mode, thr_o)
        assert s.an_thr_o[j] == 0 and s.an_thr_n[j] == 0         # 이 스텝에서 비운다
    with pytest.raises(ValueError):
        _arena(1, pred_throw_release=3)


def test_pred_mob_p_drives_off_predator():
    """pred_mob_p: 붙잡은 포식자가 (던진 것에) 계속 맞으면 확률로 놓는다. 0이면 옛 동작(안 놓고 잡아먹는다). 장부는 닫힌다."""
    out = {}
    for p in (0.0, 0.99):
        w = _arena(1, energy=6.0, pred_mob_p=p)
        s, cfg = w.s, w.cfg
        i = int(np.flatnonzero(s.alive)[0])
        s.x[i], s.y[i] = 100.0, 100.0
        j = _put_pred(w, 104.0, 100.0)
        nd = 0
        for _ in range(cfg.pred_grab + 2):
            s.an_thr_n[j] = 1
            s.an_thr_d[j] = 0.01
            nd += _pred_steps(w, 1, idx=[i])
        out[p] = nd
        assert rel_residual(w) < 1e-9
    assert out[0.0] == 1 and out[0.99] == 0
