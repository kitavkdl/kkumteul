"""동물(큰 사냥감 등). 개체·먹이와 따로 고정 크기 배열(an_*)에 두고 순차 커널로 다룬다.

사냥감은 유입의 한 몫(budget[2])에서 태어나고, 다 차 있으면 넘친 몫은 풀 배수를 곱해 풀 몫(budget[0])으로 간다.
먹이 자리(목초지) 둘레를 천천히 맴돌다 다른 먹이 자리로 옮겨 간다. 개체와 부딪치지 않는다.
개체가 치면 다치고(한 스텝 피해는 공격자 prey_sat_n 몫에서 포화) 친 개체들에게 반격을 나눠 주며, 쉬면 아물고, 쓰러지면 고기가 된다.
난수 주소는 (칸, 스텝)으로만 정해 다른 동물·개체의 상태에 기대지 않는다.

먹이사슬(사용자 12/02 19:13 · 19:16 — 우리 생물은 가운데의 잡식). 모두 기본 꺼짐이고 끄면 옛 동작 · 해시 그대로다.
- 초식 동물(prey_breed): 사냥감(ANIMAL_PREY)이 유입 몫에서 생기지 않는다(그 몫은 풀로). 몸 에너지로 대사를 치르고(L_BASAL),
  곁의 들판 먹이 알을 뜯어 먹고(먹이 → 몸, 장부 줄 없음), 문턱을 넘으면 반씩 나뉘고, 바닥나면 굶어 죽는다(음수 잔액 L_LOST).
  포식자가 가까우면 달아난다. 산 것이 0이면 prey_breed_init마리를 들여온다(L_INJECT). 우리 생물이 치고 쓰러뜨리는 길은 그대로다.
- 포식자(predator_enabled) 두 종 — 육식만(먹이 알 · 덤불 · 고기는 안 먹는다). 우리 생물과 초식 동물을 사냥해 몸 에너지의 pred_eff 몫을
  얻고(나머지 L_LOST) 대사 · 나뉨 · 굶어 죽음은 초식 동물과 같은 꼴. 산 것이 0이면 들여온다.
  · 혼자 다니는 빠른 종(ANIMAL_PRED): 시야 안이라도 pred_ambush_r 밖이면 숨어 기다리고, 안에 들면 빠르게 덮친다(짧게).
  · 무리 종(ANIMAL_PACK): 조금 느리고, 쉴 때 같은 종 쪽으로 모이고, 곁의 같은 종이 쫓는 대상을 함께 쫓고, 잡은 몫을 나눠 먹는다.
  · 붙잡기(설계 ⑤): 닿으면 pred_grab스텝 붙잡고(붙잡힌 것은 그 자리에 묶인다) 끝나면 죽인다(DEATH_PREDATED). 그동안 붙잡힌 개체 아닌
    남에게 한 번이라도 맞으면 놓치고 물러난다(C_RESCUES). 우리 생물의 치기는 포식자 체력을 깎고 반격 pred_strike를 친 수로 나눠 받는다.
    체력 0이면 쓰러져 고기가 된다. 혼자서는 당하고, 모여 맞서면 버틴다.
- 상태: an_tgt · an_tid(대상과 신원), an_timer(> 0이고 대상이 있으면 붙잡는 중 · < 0이면 쫓은 스텝 수 · > 0이고 대상이 없으면 쉬는 중).
"""
import math

import numpy as np
from numba import njit

from . import kernels as k
from .config import ACT_ATTACK, SYNC_SHAPES
from .rng import S_ANIMAL_POS, S_FC_MEAT, S_HUM_WORLD_PRED_GROUP, S_MEAT, S_PRED, S_PRED_IMMIG, S_PRED_MOB, S_PREY_BREED, S_WANDER, normal, u01

# ---- 동물 종류 (an_kind) ----
ANIMAL_PREY = 0
ANIMAL_PRED = 1
ANIMAL_SCAV = 2
ANIMAL_PACK = 3      # 먹이사슬의 무리 포식자(ANIMAL_PRED는 혼자 다니는 포식자)

# ---- 실수 설정 칸 ----
(AF_W, AF_H, AF_INFLOW, AF_PREY_FRAC, AF_MEAT_E, AF_HP, AF_REGEN, AF_STRIKE, AF_RADIUS, AF_REACH,
 AF_GRAZE_V, AF_TRAVEL_V, AF_GRAZE_R, AF_ATK_DMG, AF_ATK_COST, AF_WANDER_TURN, AF_BITE, AF_E_MAX,
 AF_SYNC_RANGE, AF_SYNC_BITE, AF_SYNC_FLOOR,
 AF_INV_CELL, AF_VMAX, AF_PB_E0, AF_PB_SPLIT, AF_PB_BASAL, AF_PB_FULL, AF_PB_REACH, AF_PB_SEEK, AF_PB_FLEE,
 AF_PS_SPEED, AF_PS_HP, AF_AMBUSH, AF_PP_SPEED, AF_PP_HP, AF_PACK_R, AF_SHARE_R, AF_PW_SPEED, AF_PVISION, AF_PRADIUS,
 AF_P_E0, AF_P_SPLIT, AF_P_FULL, AF_P_BASAL, AF_P_EFF, AF_P_STRIKE, AF_P_REGEN, AF_P_REACH,
 AF_HW_ARMOR, AF_HW_PRED_P,      # 인간 재료 세계: 큰 사냥감 가죽(스텝당 피해 하한) · 무리 앞에서도 덤비는 확률
 AF_P_IMMIG, AF_P_HHUNGRY,       # 포식자 느린 유입 확률(0 = 0마리면 바로) · 사람을 겨누는 몸 에너지 문턱(음수 = 늘 겨눔)
 AF_PB_GRASS, AF_PB_GBITE,       # 풀(초식 동물만 뜯는다): 세계 전체의 스텝당 생산 · 한 마리가 한 스텝에 뜯는 상한
 AF_P_MOB,                       # 함께 맞서기: 친 이 한 명 몫의 스텝당 물러남 확률(0 = 꺼짐)
 N_FA) = range(56)

# ---- 정수 설정 칸 ----
(AI_SEED, AI_N_PREY, AI_REST, AI_SAT_N, AI_MEAT, AI_LIFE, AI_STAY, AI_CONFLICT, AI_N_PATCH,
 AI_PATCH_LIFE, AI_SYNC_SHAPE,
 AI_GW, AI_GH, AI_FIELD_CAP, AI_PB_ON, AI_PB_INIT, AI_PB_MAX, AI_PRED_ON, AI_PS_N, AI_PS_MAX, AI_PS_CHASE,
 AI_PP_N, AI_PP_MAX, AI_PP_CHASE, AI_P_GRAB, AI_P_EAT, AI_P_RETREAT, AI_P_GIVEUP, AI_P_MEAT, AI_P_LIFE,
 AI_HW_PRED_N, AI_HW_ADULT,      # 인간 재료 세계: 무리 앞에서 물러나는 최소 어른 수(0 = 꺼짐) · 어른 나이
 AI_P_CARCASS, AI_P_THR_REL,     # 포식자가 먹다 남긴 몫을 주검으로 남김 · 던져 맞혀도 붙잡은 것을 놓음(둘 다 0 = 꺼짐)
 N_IA) = range(35)

# ---- 때 맞춤의 누적 칸 (sync_tot) ----
(ST_WANT, ST_ROOM_CUT, ST_BODY_CUT, ST_TAKE) = range(4)


def pack_animal_params(cfg):
    from . import human_world as hw     # 인간 재료 세계 가지: 설정 바꿔치기(꺼져 있으면 cfg 그대로) · 큰 사냥감 가죽 · 무리 앞의 포식자
    cfg0 = cfg
    cfg = hw.eff(cfg)
    fa = np.zeros(N_FA, dtype=np.float64)
    ia = np.zeros(N_IA, dtype=np.int64)
    fa[AF_W] = cfg.world_w
    fa[AF_H] = cfg.world_h
    fa[AF_INFLOW] = cfg.food_inflow
    fa[AF_PREY_FRAC] = cfg.prey_inflow_frac
    fa[AF_MEAT_E] = cfg.prey_meat * cfg.food_energy
    fa[AF_HP] = cfg.prey_hp
    fa[AF_REGEN] = cfg.prey_regen
    fa[AF_STRIKE] = cfg.prey_strike
    fa[AF_RADIUS] = cfg.prey_radius
    fa[AF_REACH] = cfg.prey_radius + cfg.agent_radius + 0.5     # 공격이 닿는 중심 거리(건넴·공격의 닿음 여유 0.5)
    fa[AF_GRAZE_V] = cfg.prey_graze_speed * cfg.v_max
    fa[AF_TRAVEL_V] = cfg.prey_travel_speed * cfg.v_max
    fa[AF_GRAZE_R] = cfg.prey_graze_r
    fa[AF_ATK_DMG] = cfg.attack_damage
    fa[AF_ATK_COST] = cfg.attack_cost
    fa[AF_WANDER_TURN] = cfg.prey_wander_turn
    fa[AF_BITE] = cfg.prey_bite
    fa[AF_E_MAX] = cfg.e_max
    ia[AI_SEED] = cfg.seed
    ia[AI_N_PREY] = cfg.n_prey
    ia[AI_REST] = cfg.prey_rest
    ia[AI_SAT_N] = cfg.prey_sat_n
    ia[AI_MEAT] = cfg.prey_meat
    ia[AI_LIFE] = cfg.prey_life
    ia[AI_STAY] = cfg.prey_stay
    ia[AI_CONFLICT] = int(cfg.conflict_enabled)
    ia[AI_N_PATCH] = cfg.n_patches
    ia[AI_PATCH_LIFE] = cfg.patch_life
    fa[AF_SYNC_RANGE] = cfg.sync_range
    fa[AF_SYNC_BITE] = cfg.sync_bite
    fa[AF_SYNC_FLOOR] = cfg.sync_floor
    ia[AI_SYNC_SHAPE] = SYNC_SHAPES[cfg.sync_shape]
    # 먹이사슬
    fa[AF_INV_CELL] = 1.0 / cfg.cell
    fa[AF_VMAX] = cfg.v_max
    fa[AF_PB_E0] = cfg.prey_breed_e0
    fa[AF_PB_SPLIT] = cfg.prey_breed_split
    fa[AF_PB_BASAL] = cfg.prey_breed_basal
    fa[AF_PB_FULL] = cfg.prey_breed_full
    fa[AF_PB_REACH] = cfg.prey_breed_reach
    fa[AF_PB_SEEK] = cfg.prey_breed_seek
    fa[AF_PB_FLEE] = cfg.prey_breed_flee
    fa[AF_PB_GRASS] = cfg.prey_grass
    fa[AF_PB_GBITE] = cfg.prey_grass_bite
    fa[AF_PS_SPEED] = cfg.pred_solo_speed * cfg.v_max
    fa[AF_PS_HP] = cfg.pred_solo_hp
    fa[AF_AMBUSH] = cfg.pred_ambush_r
    fa[AF_PP_SPEED] = cfg.pred_pack_speed * cfg.v_max
    fa[AF_PP_HP] = cfg.pred_pack_hp
    fa[AF_PACK_R] = cfg.pred_pack_r
    fa[AF_SHARE_R] = cfg.pred_share_r
    fa[AF_PW_SPEED] = cfg.pred_wander_speed * cfg.v_max
    fa[AF_PVISION] = cfg.pred_vision
    fa[AF_PRADIUS] = cfg.pred_radius
    fa[AF_P_E0] = cfg.pred_e0
    fa[AF_P_SPLIT] = cfg.pred_split
    fa[AF_P_FULL] = cfg.pred_full
    fa[AF_P_BASAL] = cfg.pred_basal
    fa[AF_P_EFF] = cfg.pred_eff
    fa[AF_P_STRIKE] = cfg.pred_strike
    fa[AF_P_MOB] = 1.0 - (1.0 - cfg.pred_mob_p) ** (1.0 / cfg.pred_grab)   # 한 번의 맞섬(pred_grab스텝) 확률을 스텝당으로
    fa[AF_P_REGEN] = cfg.pred_regen
    fa[AF_P_REACH] = cfg.pred_radius + cfg.agent_radius + 0.5     # 붙잡기 · 치기가 닿는 중심 거리
    ia[AI_GW] = cfg.grid_w
    ia[AI_GH] = cfg.grid_h
    ia[AI_FIELD_CAP] = int(cfg.field_cap)
    ia[AI_PB_ON] = int(cfg.prey_enabled and cfg.prey_breed)
    ia[AI_PB_INIT] = cfg.prey_breed_init
    ia[AI_PB_MAX] = cfg.prey_breed_max
    ia[AI_PRED_ON] = int(cfg.predator_enabled)
    ia[AI_PS_N] = cfg.pred_solo_n
    ia[AI_PS_MAX] = cfg.pred_solo_max
    ia[AI_PS_CHASE] = cfg.pred_solo_chase
    ia[AI_PP_N] = cfg.pred_pack_n
    ia[AI_PP_MAX] = cfg.pred_pack_max
    ia[AI_PP_CHASE] = cfg.pred_pack_chase
    ia[AI_P_GRAB] = cfg.pred_grab
    ia[AI_P_EAT] = cfg.pred_eat
    ia[AI_P_RETREAT] = cfg.pred_retreat
    ia[AI_P_GIVEUP] = cfg.pred_giveup
    ia[AI_P_MEAT] = cfg.pred_meat
    ia[AI_P_CARCASS] = cfg.pred_carcass
    ia[AI_P_THR_REL] = cfg.pred_throw_release
    ia[AI_P_LIFE] = cfg.pred_life
    fa[AF_P_IMMIG] = cfg.pred_immig_p
    fa[AF_P_HHUNGRY] = cfg.pred_human_hungry
    fa[AF_HW_ARMOR] = hw.game_armor(cfg0)
    me = hw.game_meat_energy(cfg0)
    if me > 0.0:
        fa[AF_MEAT_E] = me
    if hw.pred_group_on(cfg0):
        ia[AI_HW_PRED_N] = cfg0.hum_pred_n
        ia[AI_HW_ADULT] = cfg0.repro_min_age
        fa[AF_HW_PRED_P] = cfg0.hum_pred_p
    return fa, ia


# ---- 유입 나누기와 출생 ----
@njit(cache=True)
def prey_inflow(s, fa, ia, mult):
    """유입의 사냥감 몫을 budget[2]에 쌓는다. 한 마리 몫(meat_e)을 넘친 만큼은 풀 배수 mult를 곱해
    풀 몫(budget[0])으로 보낸다(사냥이 없으면 해 전체 유입이 사냥감 없는 세계와 같게). 순차 커널이다."""
    meat_e = fa[AF_MEAT_E]
    s.budget[2] += fa[AF_INFLOW] * fa[AF_PREY_FRAC]
    if s.budget[2] > meat_e:
        s.budget[0] += (s.budget[2] - meat_e) * mult
        s.budget[2] = meat_e


@njit(cache=True)
def _pick_target(seed, stream, a, b0, x, y, step, fa, ia):
    """다음 목적지. 난수로 먹이 자리 번호 k를 하나 뽑고(b0), 그 중심이 (x, y)에서 2 × graze_r 안이면
    k+1, k+2, …(번호를 돌며) 처음으로 먼 것을 쓴다. 모두 가까우면 k를 쓴다.
    먹이 자리가 없으면 세계 안 균등한 점(b0+1, b0+2)이다. 재시도가 없어 쓰는 난수 주소가 정해져 있다."""
    w = fa[AF_W]
    h = fa[AF_H]
    n = ia[AI_N_PATCH]
    if n == 0:
        return u01(seed, stream, a, b0 + 1) * w, u01(seed, stream, a, b0 + 2) * h
    k0 = int(u01(seed, stream, a, b0) * n)
    near = 2.0 * fa[AF_GRAZE_R]
    for i in range(n):
        kk = (k0 + i) % n
        cx, cy = k.patch_center(seed, kk, step, n, ia[AI_PATCH_LIFE], w, h)
        if math.hypot(k._wdiff(cx - x, w), k._wdiff(cy - y, h)) > near:
            return cx, cy
    return k.patch_center(seed, k0, step, n, ia[AI_PATCH_LIFE], w, h)


@njit(cache=True)
def spawn_prey(step, s, fa, ia):
    """산 사냥감이 n_prey보다 적고 사냥감 몫이 한 마리 몫 이상이고 빈 칸이 있으면 첫 빈 칸에 하나 낳는다.
    몫은 사냥감 몸(an_energy)으로 옮기고 장부의 L_SPAWN에 적는다. 낳은 수(0 또는 1)를 돌려준다."""
    meat_e = fa[AF_MEAT_E]
    if s.budget[2] < meat_e:
        return 0
    n_alive = 0
    slot = -1
    for j in range(s.an_alive.shape[0]):
        if s.an_alive[j]:
            if s.an_kind[j] == ANIMAL_PREY:
                n_alive += 1
        elif slot < 0:
            slot = j
    if n_alive >= ia[AI_N_PREY] or slot < 0:
        return 0
    seed = ia[AI_SEED]
    x = u01(seed, S_ANIMAL_POS, step, 5 * slot) * fa[AF_W]
    y = u01(seed, S_ANIMAL_POS, step, 5 * slot + 1) * fa[AF_H]
    tx, ty = _pick_target(seed, S_ANIMAL_POS, step, 5 * slot + 2, x, y, step, fa, ia)
    s.an_alive[slot] = True
    s.an_kind[slot] = ANIMAL_PREY
    s.an_x[slot] = x
    s.an_y[slot] = y
    s.an_heading[slot] = math.atan2(k._wdiff(ty - y, fa[AF_H]), k._wdiff(tx - x, fa[AF_W]))
    s.an_hp[slot] = fa[AF_HP]
    s.an_energy[slot] = meat_e
    s.an_tx[slot] = tx
    s.an_ty[slot] = ty
    s.an_timer[slot] = 0
    s.an_rest[slot] = ia[AI_REST]
    s.an_born[slot] = step
    s.an_natt[slot] = 0
    s.an_dmg[slot] = 0.0
    s.budget[2] -= meat_e
    s.ledger[k.L_SPAWN] += meat_e
    return 1


# ---- 떠돌기·수명 ----
@njit(cache=True)
def move_animals(step, s, fa, ia):
    """사냥감마다: 수명이 다했으면 없앤다(에너지는 장부의 L_LOST, 고기는 남기지 않는다).
    아니면 떠돈다. 맴도는 중(an_timer > 0)에는 방향을 흔들며 graze 속도로 움직이고, 목적지까지 감긴 거리가
    graze_r보다 크면 그 스텝의 방향은 목적지 쪽(+ 흔들기)이다. 다 맴돌면 다른 먹이 자리를 고른다.
    가는 중(an_timer == 0)에는 목적지 쪽으로 travel 속도로 가고, graze_r 안에 들면 prey_stay스텝 맴돌기 시작한다.
    난수 주소: S_WANDER, a = 칸, 흔들기 b = 4 × step, 새 목적지 b0 = 4 × step + 1. 순차 커널이다."""
    seed = ia[AI_SEED]
    w = fa[AF_W]
    h = fa[AF_H]
    graze_r = fa[AF_GRAZE_R]
    turn = fa[AF_WANDER_TURN]
    for j in range(s.an_alive.shape[0]):
        if not s.an_alive[j] or s.an_kind[j] != ANIMAL_PREY:
            continue
        if step - s.an_born[j] >= ia[AI_LIFE]:
            s.ledger[k.L_LOST] += s.an_energy[j]
            s.an_energy[j] = 0.0
            s.an_alive[j] = False
            continue
        x = s.an_x[j]
        y = s.an_y[j]
        dx = k._wdiff(s.an_tx[j] - x, w)
        dy = k._wdiff(s.an_ty[j] - y, h)
        d = math.hypot(dx, dy)
        if s.an_timer[j] > 0:
            jitter = (2.0 * u01(seed, S_WANDER, j, 4 * step) - 1.0) * turn
            if d > graze_r:
                hd = math.atan2(dy, dx) + jitter     # 가두기: 맴도는 자리를 벗어났으면 목적지 쪽으로
            else:
                hd = s.an_heading[j] + jitter
            v = fa[AF_GRAZE_V]
            nx = x + v * math.cos(hd)
            ny = y + v * math.sin(hd)
            s.an_timer[j] -= 1
            if s.an_timer[j] == 0:
                tx, ty = _pick_target(seed, S_WANDER, j, 4 * step + 1, nx, ny, step, fa, ia)
                s.an_tx[j] = tx
                s.an_ty[j] = ty
        else:
            hd = math.atan2(dy, dx)
            v = fa[AF_TRAVEL_V]
            if d <= v:
                nx = x + dx
                ny = y + dy
            else:
                nx = x + v * math.cos(hd)
                ny = y + v * math.sin(hd)
            if math.hypot(k._wdiff(s.an_tx[j] - nx, w), k._wdiff(s.an_ty[j] - ny, h)) <= graze_r:
                s.an_timer[j] = ia[AI_STAY]
        s.an_heading[j] = math.atan2(math.sin(hd), math.cos(hd))     # -pi~pi로 감는다
        s.an_x[j] = k._wrap(nx, w)
        s.an_y[j] = k._wrap(ny, h)


# ---- 감각 ----
@njit(cache=True)
def sense_animals(alive, x, y, heading, obs, col, an_alive, an_kind, an_x, an_y, kind, radius, vrange, fov, w, h):
    """산 개체마다 kind 종류의 산 동물 가운데 보이는 가장 가까운 것 하나의 방향을 입력 두 칸(col, col+1)에
    가까움 × (cos, sin)으로 쓴다(각도는 머리 기준 -pi~pi). 없으면 0, 0이다.
    보인다 = 틈(감긴 거리 - radius)이 vrange보다 작고, 몸 한쪽 끝이 시야각 안에 든다
    (|각도| - asin(radius / 거리) <= fov / 2, 거리가 radius 이하면 늘 보인다).
    가까움 = 1 - 틈 / vrange(겹치면 틈 0으로 1). 순차 커널이다."""
    half = 0.5 * fov
    for i in range(alive.shape[0]):
        if not alive[i]:
            continue
        best_d = -1.0
        best_a = 0.0
        for j in range(an_alive.shape[0]):
            if not an_alive[j] or an_kind[j] != kind:
                continue
            dx = k._wdiff(an_x[j] - x[i], w)
            dy = k._wdiff(an_y[j] - y[i], h)
            d = math.hypot(dx, dy)
            if d - radius >= vrange:
                continue
            ang = math.atan2(dy, dx) - heading[i]
            ang = ang - 2.0 * math.pi * math.floor((ang + math.pi) / (2.0 * math.pi))
            if d > radius and abs(ang) - math.asin(radius / d) > half:
                continue
            if best_d < 0.0 or d < best_d:
                best_d = d
                best_a = ang
        if best_d < 0.0:
            obs[i, col] = 0.0
            obs[i, col + 1] = 0.0
        else:
            gap = best_d - radius
            if gap < 0.0:
                gap = 0.0
            c = 1.0 - gap / vrange
            obs[i, col] = c * math.cos(best_a)
            obs[i, col + 1] = c * math.sin(best_a)


# ---- 사냥: 상처·회복·반격·고기 ----
@njit(cache=True)
def wound(s, a, dmg):
    """동물 a가 dmg만큼 다친다. 쉰 스텝 수는 0으로 돌아간다. 종류와 무관하다."""
    s.an_hp[a] -= dmg
    s.an_rest[a] = 0


@njit(cache=True)
def heal(s, a, hp_max, regen, rest):
    """맞지 않은 스텝마다 쉰 스텝 수를 하나 늘리고(rest에서 멈춘다), rest스텝을 쉬었으면 regen만큼 아문다(hp_max까지).
    종류와 무관하다."""
    if s.an_rest[a] < rest:
        s.an_rest[a] += 1
    if s.an_rest[a] >= rest:
        hp = s.an_hp[a] + regen
        s.an_hp[a] = hp_max if hp > hp_max else hp


@njit(cache=True)
def _scatter_meat(step, s, fa, ia, a):
    """쓰러진 사냥감 a의 몸 에너지를 고기 prey_meat알로 나눠 사냥감 자리 둘레에 뿌린다.
    자리는 사냥감 자리 + prey_radius × 정규 난수(S_MEAT, a = 늘리기 전 C_PREY_KILLED, b = 2q·2q+1)이고 감는다.
    고기는 들판 아닌 물건이라 저장 칸에 자리가 있어야 놓인다. 놓지 못한 알은 장부의 L_LOST로 간다.
    몸이 0 이하면(다 뜯겼으면) 아무것도 놓지 않는다."""
    if s.an_energy[a] <= 0.0:
        return
    n = ia[AI_MEAT]
    e = s.an_energy[a] / n
    seed = ia[AI_SEED]
    serial = s.counters[k.C_PREY_KILLED]
    r = fa[AF_RADIUS]
    for q in range(n):
        px = k._wrap(s.an_x[a] + r * normal(seed, S_MEAT, serial, 2 * q), fa[AF_W])
        py = k._wrap(s.an_y[a] + r * normal(seed, S_MEAT, serial, 2 * q + 1), fa[AF_H])
        if not (k.store_room(s, 1) and k._place_food(s, px, py, e, k.KIND_MEAT, step, 1)):
            s.ledger[k.L_LOST] += e


@njit(cache=True)
def attack_animals(step, s, fa, ia):
    """공격 출력을 낸 개체가 닿는 가장 가까운 산 동물(종류 무관)을 친다. 쓰러뜨린 사냥감 수를 돌려준다.
    1. 공격 출력 a > 0이고 에너지 > 0이면 비용 attack_cost × a(빗나가도 든다, L_MOVE)를 매긴다. 공격이 켜진 세계에서는
       st.attack이 이미 매겼으므로 여기서는 매기지 않는다. 감긴 중심 거리 AF_REACH 안의 가장 가까운 산 동물을 a_hit에 적는다.
    2. 맞은 사냥감은 그 스텝 피해의 합을 prey_sat_n × attack_damage까지만 입는다(포화).
    2b. 물어뜯기(prey_bite > 0): 입은 피해를 공격자들의 피해 몫대로 나눠, 몫마다 prey_bite × 몫 × (몸/체력)을
       사냥감 몸에서 친 개체에게 옮긴다. 사냥감 몸과 e_max − 개체 에너지를 넘지 않는다(개체 번호 순서).
    3. 사냥감을 친 개체는 반격 prey_strike를 그 사냥감의 공격자 수로 나눠 잃고(L_LOST) 닿음 감각이 TOUCH_HIT가 된다.
       반격은 쓰러지는 스텝에도 든다. 에너지가 바닥나면 process_deaths가 DEATH_KILLED로 센다. 친 개체-스텝을 C_PREY_HITS에 센다.
    4. 체력이 0 이하인 사냥감은 쓰러져 고기가 되고, 그 스텝의 공격자 수를 C_HUNTERS에 더한다.
    5. 이번 스텝에 맞지 않은 산 사냥감은 쉬며 아문다. prey_bite > 0이면 아문 체력만큼 몸도 사냥감 몫(budget[2])에서
       prey_bite × 아문 체력 × (몸/체력)을 채운다(몸 상한까지, 몫이 있는 만큼, L_SPAWN). 순차 커널이다."""
    n_an = s.an_alive.shape[0]
    for j in range(n_an):
        s.an_natt[j] = 0
        s.an_dmg[j] = 0.0
    w = fa[AF_W]
    h = fa[AF_H]
    reach2 = fa[AF_REACH] * fa[AF_REACH]
    preach2 = fa[AF_P_REACH] * fa[AF_P_REACH]
    dmg1 = fa[AF_ATK_DMG]
    pay = ia[AI_CONFLICT] == 0
    n = s.x.shape[0]
    tp = s.tool_p
    for i in range(n):
        s.a_hit[i] = -1
        if not s.alive[i]:
            continue
        act = float(s.act[i, ACT_ATTACK])
        if act <= 0.0 or s.energy[i] <= 0.0:
            continue
        if s.thr[i, 0] >= 0 or s.thr[i, 1] >= 0:
            continue        # 던진 스텝에는 근접 치기를 하지 않는다(치기 비용은 tool.throw_pass가 한 번 냈다)
        tk = k.strike_tool(s, i)    # 든 도구(없으면 −1): 돌 · 막대기는 피해 배수, 막대기는 닿는 거리도 늘린다
        r2_i = reach2
        pr2_i = preach2
        if tk == k.KIND_STICK:
            r2_i = (fa[AF_REACH] + tp[k.TP_REACH]) * (fa[AF_REACH] + tp[k.TP_REACH])
            pr2_i = (fa[AF_P_REACH] + tp[k.TP_REACH]) * (fa[AF_P_REACH] + tp[k.TP_REACH])
        mi = 1.0
        if tk >= 0:
            mi = tp[k.TP_STRIKE]
        if pay:
            cost = fa[AF_ATK_COST] * act
            s.energy[i] -= cost
            s.ledger[k.L_MOVE] += cost
        best = -1
        bd = math.inf
        for j in range(n_an):
            if not s.an_alive[j]:
                continue
            dx = k._wdiff(s.an_x[j] - s.x[i], w)
            dy = k._wdiff(s.an_y[j] - s.y[i], h)
            d2 = dx * dx + dy * dy
            lim = r2_i if s.an_kind[j] == ANIMAL_PREY else pr2_i     # 종류마다 닿는 거리(사냥감만이면 옛 규칙과 같다)
            if d2 < lim and d2 < bd:
                bd = d2
                best = j
        aim = s.aim_p[k.AP_MODE]
        if aim != k.AIM_OFF:
            n_r, near, near_front, pick, _, _ = k.aim_animal(s, i, w, h, r2_i, pr2_i, ANIMAL_PREY)
            k.aim_count(s.aim_tot, k.AIM_ANIMAL, n_r, near, near_front, pick, False)
            if aim == k.AIM_ON:
                best = pick
                if not pay and s.aim_flag[i] != 0:      # 이 치기는 이미 사람에게 갔다(stages.attack). pay면 사람 치기가 없는 세계라 표시를 안 본다
                    if pick >= 0:
                        s.aim_tot[k.AIM_ANIMAL * k.N_AIM_T + k.AM_YIELD] += 1.0
                    best = -1
        if best >= 0:
            s.a_hit[i] = best
            s.an_natt[best] += 1
            s.an_dmg[best] += dmg1 * act * mi
            if tk >= 0:
                s.counters[k.C_TOOL_HITS] += 1
            k.hand_commit(s, i)         # ③ 고른 손으로 맞혔다(꺼져 있으면 아무 일 없음)
    for j in range(n_an):
        if s.an_thr_n[j] > 0:
            s.an_natt[j] += s.an_thr_n[j]      # 던져 맞은 도구(tool.throw_pass)도 이 스텝의 공격으로 합친다: 포화 · 쓰러짐 · 아물기 멈춤이 한 길이다
            s.an_dmg[j] += s.an_thr_d[j]
    cap = ia[AI_SAT_N] * dmg1
    armor = fa[AF_HW_ARMOR]
    for j in range(n_an):
        if s.an_alive[j] and s.an_kind[j] == ANIMAL_PREY and s.an_natt[j] > 0:
            d = s.an_dmg[j]
            d = cap if d > cap else d
            if armor > 0.0:
                d -= armor              # 인간 재료 세계: 큰 사냥감의 가죽 — 한 스텝에 쌓인 피해가 가죽보다 작으면 체력이 안 깎인다(맞은 것으로는 센다)
                if d < 0.0:
                    d = 0.0
            wound(s, j, d)
    bite = fa[AF_BITE]
    per_hp = fa[AF_MEAT_E] / fa[AF_HP]
    if bite > 0.0:
        e_max = fa[AF_E_MAX]
        for i in range(n):
            j = s.a_hit[i]
            if j < 0 or s.an_kind[j] != ANIMAL_PREY:
                continue
            d = s.an_dmg[j]
            applied = cap if d > cap else d
            if armor > 0.0:
                applied = applied - armor if applied > armor else 0.0
            mi = 1.0
            if k.strike_tool(s, i) >= 0:
                mi = tp[k.TP_STRIKE]        # 피해 몫도 도구 배수를 따른다(an_dmg의 합과 같은 몫으로 나눈다)
            share = applied * (dmg1 * float(s.act[i, ACT_ATTACK]) * mi) / d
            take = bite * share * per_hp
            room = e_max * s.hm_cap[i] - s.energy[i]
            if room < 0.0:
                room = 0.0
            if take > room:
                take = room
            if take > s.an_energy[j]:
                take = s.an_energy[j]
            if take > 0.0:
                s.an_energy[j] -= take
                s.energy[i] += take
    strike = fa[AF_STRIKE]
    for i in range(n):
        j = s.a_hit[i]
        if j < 0 or s.an_kind[j] != ANIMAL_PREY:
            continue
        loss = strike / (s.an_natt[j] - s.an_thr_n[j])      # 반격은 가까이서 친 개체들만 나눠 맞는다(던진 쪽은 멀다)
        s.energy[i] -= loss
        s.ledger[k.L_LOST] += loss
        k.note_hit(s, i, step, k._wdiff(s.an_x[j] - s.x[i], w), k._wdiff(s.an_y[j] - s.y[i], h), loss)    # 몸 쪽 감각: 반격이 온 쪽
        s.touch[i] = k.TOUCH_HIT
        s.counters[k.C_PREY_HITS] += 1
    killed = 0
    for j in range(n_an):
        if not s.an_alive[j] or s.an_kind[j] != ANIMAL_PREY:
            continue
        if s.an_hp[j] <= 0.0:
            _scatter_meat(step, s, fa, ia, j)    # 고기 자리의 난수 번호는 늘리기 전 C_PREY_KILLED
            s.counters[k.C_PREY_KILLED] += 1
            s.counters[k.C_HUNTERS] += s.an_natt[j]
            s.an_alive[j] = False
            s.an_energy[j] = 0.0
            killed += 1
        elif s.an_natt[j] == 0:
            hp0 = s.an_hp[j]
            heal(s, j, fa[AF_HP], fa[AF_REGEN], ia[AI_REST])
            if bite > 0.0 and s.an_hp[j] > hp0:
                add = bite * (s.an_hp[j] - hp0) * per_hp
                room = fa[AF_MEAT_E] - s.an_energy[j]
                if add > room:
                    add = room
                if add > s.budget[2]:
                    add = s.budget[2]
                if add > 0.0:
                    s.an_energy[j] += add
                    s.budget[2] -= add
                    s.ledger[k.L_SPAWN] += add
    if ia[AI_PRED_ON]:
        _hit_predators(step, s, fa, ia, cap)
    for j in range(n_an):
        s.an_thr_n[j] = 0        # 던져 맞은 몫은 이 스텝에서 다 썼다
        s.an_thr_d[j] = 0.0
        s.an_thr_o[j] = 0
    return killed


# ---- 때 맞춤이 값을 하는 자리 ----
@njit(cache=True)
def sync_prey(step, s, fa, ia):
    """사냥감 곁에서 울린 개체는 같은 스텝에 같이 울린 곁의 남이 많을수록 사냥감 몸에서 더 얻는다. 값을 얻은 울림 수를 돌려준다.
    1. 곁: 산 개체마다 가장 가까운 산 사냥감이 감긴 거리 sync_range 안이면 그 사냥감의 곁이다(sync_near). 자는 개체도 인원에 든다.
    2. 값: 곁 n명 가운데 k명이 이번 스텝에 울렸을 때(sync_pulse — after_think가 적었다) 울린 개체 하나의 값 v.
       lin (k − 1)/(n − 1) · f75 k ≥ max(2, ⌈0.75n⌉)이면 1 · s50 k ≥ 2일 때 max(0, 2k/n − 1). 바닥 σ가 있으면 σ + (1 − σ)v.
    3. 한 입: 바라는 양 sync_bite × v를 개체의 빈 자리(e_max − 에너지)에 자르고, 한 사냥감에 그 합이 몸을 넘으면 모두 같은
       비율로 줄인다(개체 번호 순서의 치우침 없음). 사냥감 몸 → 개체는 세계 안에서 옮기는 것이라 장부에 줄이 없다.
       체력·끼니 누적(eaten)·"먹음" 감각은 안 건드린다. 얻은 양은 sync_take(이번 스텝)와 sync_tot(누적)에 적는다.
    4. 몸 채우기: 산 사냥감이 n_prey 이상일 때만(새로 낳을 몫을 먼저 지킨다) 덜 찬 몸들을 사냥감 몫(budget[2])에서 모자란
       만큼의 비율대로 채운다(상한까지, L_SPAWN). 순차 커널이고 난수를 안 쓴다."""
    n_an = s.an_alive.shape[0]
    n_alive = 0
    for j in range(n_an):
        s.an_sync_n[j] = 0
        s.an_sync_k[j] = 0
        s.an_sync_dem[j] = 0.0
        if s.an_alive[j] and s.an_kind[j] == ANIMAL_PREY:
            n_alive += 1
    w = fa[AF_W]
    h = fa[AF_H]
    r2 = fa[AF_SYNC_RANGE] * fa[AF_SYNC_RANGE]
    n = s.x.shape[0]
    for i in range(n):
        s.sync_near[i] = -1
        s.sync_want[i] = 0.0
        s.sync_take[i] = 0.0
        s.sync_take_id[i] = -1
        if not s.alive[i]:
            continue
        best = -1
        bd = r2
        for j in range(n_an):
            if not s.an_alive[j] or s.an_kind[j] != ANIMAL_PREY:
                continue
            dx = k._wdiff(s.an_x[j] - s.x[i], w)
            dy = k._wdiff(s.an_y[j] - s.y[i], h)
            d2 = dx * dx + dy * dy
            if d2 <= bd:
                if d2 < bd or best < 0:
                    bd = d2
                    best = j
        if best >= 0:
            s.sync_near[i] = best
            s.an_sync_n[best] += 1
            if s.sync_pulse[i] != 0:
                s.an_sync_k[best] += 1
    bite = fa[AF_SYNC_BITE]
    floor = fa[AF_SYNC_FLOOR]
    shape = ia[AI_SYNC_SHAPE]
    e_max = fa[AF_E_MAX]
    for i in range(n):
        j = s.sync_near[i]
        if j < 0 or s.sync_pulse[i] == 0:
            continue
        nn = s.an_sync_n[j]
        kk = s.an_sync_k[j]
        v = 0.0
        if shape == 0:
            if nn > 1:
                v = (kk - 1) / (nn - 1)
        elif shape == 1:
            need = int(math.ceil(0.75 * nn - 1e-9))
            if need < 2:
                need = 2
            if kk >= need:
                v = 1.0
        else:
            if kk >= 2:
                v = 2.0 * kk / nn - 1.0
                if v < 0.0:
                    v = 0.0
        v = floor + (1.0 - floor) * v
        want = bite * v
        if want <= 0.0:
            continue
        room = e_max * s.hm_cap[i] - s.energy[i]
        if room < 0.0:
            room = 0.0
        d = want if want < room else room
        s.sync_want[i] = want
        s.sync_take[i] = d            # 아직 몸에 맞춰 줄이기 전
        s.an_sync_dem[j] += d
        s.sync_tot[ST_WANT] += want
        s.sync_tot[ST_ROOM_CUT] += want - d
    got = 0
    for i in range(n):
        d = s.sync_take[i]
        if d <= 0.0:
            continue
        j = s.sync_near[i]
        body = s.an_energy[j]
        dem = s.an_sync_dem[j]
        take = d if dem <= body else d * (body / dem)
        s.sync_take[i] = take
        s.sync_tot[ST_BODY_CUT] += d - take
        if take > 0.0:
            s.energy[i] += take
            s.sync_take_id[i] = s.ids[i]
            s.sync_tot[ST_TAKE] += take
            s.counters[k.C_SYNC_BITES] += 1
            got += 1
    meat_e = fa[AF_MEAT_E]
    lack = 0.0
    for j in range(n_an):
        if not s.an_alive[j] or s.an_kind[j] != ANIMAL_PREY:
            continue
        dem = s.an_sync_dem[j]
        if dem > 0.0:
            # 몸에서 나간 양: 요구 합이 몸 이하면 그 합, 넘으면 몸 전부(비율로 줄인 몫들의 합)
            s.an_energy[j] = s.an_energy[j] - dem if dem <= s.an_energy[j] else 0.0
        if s.an_energy[j] < meat_e:
            lack += meat_e - s.an_energy[j]
    if lack > 0.0 and n_alive >= ia[AI_N_PREY] and s.budget[2] > 0.0:
        frac = s.budget[2] / lack
        if frac > 1.0:
            frac = 1.0
        for j in range(n_an):
            if s.an_alive[j] and s.an_kind[j] == ANIMAL_PREY and s.an_energy[j] < meat_e:
                add = (meat_e - s.an_energy[j]) * frac
                s.an_energy[j] += add
                s.budget[2] -= add
                s.ledger[k.L_SPAWN] += add
        if s.budget[2] < 0.0:
            s.budget[2] = 0.0
    return got


@njit(cache=True)
def animal_energy(s):
    """산 동물의 몸에 든 에너지 합(장부에서 세계 안의 에너지로 센다)."""
    e = 0.0
    for j in range(s.an_alive.shape[0]):
        if s.an_alive[j]:
            e += s.an_energy[j]
    return e


# ================= 먹이사슬: 초식 동물(prey_breed) · 포식자 두 종(predator_enabled) =================
@njit(cache=True)
def _is_pred(kind):
    return kind == ANIMAL_PRED or kind == ANIMAL_PACK


@njit(cache=True)
def count_kind(s, kind):
    n = 0
    for j in range(s.an_alive.shape[0]):
        if s.an_alive[j] and s.an_kind[j] == kind:
            n += 1
    return n


@njit(cache=True)
def _free_slot(s):
    for j in range(s.an_alive.shape[0]):
        if not s.an_alive[j]:
            return j
    return -1


@njit(cache=True)
def _kill_slot(s, j):
    """동물 칸 j를 비운다(몸 에너지는 부르는 쪽이 장부에 옮긴 뒤). 먹이사슬 상태도 기본값으로 되돌린다(칸을 다시 쓸 때 해시에 안 남게)."""
    s.an_alive[j] = False
    s.an_energy[j] = 0.0
    s.an_tgt[j] = -1
    s.an_tid[j] = -1
    s.an_timer[j] = 0


@njit(cache=True)
def _new_animal(s, j, kind, x, y, heading, hp, e, step, rest):
    s.an_alive[j] = True
    s.an_kind[j] = kind
    s.an_x[j] = x
    s.an_y[j] = y
    s.an_heading[j] = heading
    s.an_hp[j] = hp
    s.an_energy[j] = e
    s.an_tx[j] = x
    s.an_ty[j] = y
    s.an_timer[j] = 0
    s.an_rest[j] = rest
    s.an_born[j] = step
    s.an_natt[j] = 0
    s.an_dmg[j] = 0.0
    s.an_tgt[j] = -1
    s.an_tid[j] = -1


@njit(cache=True)
def fc_inject(step, s, fa, ia):
    """종마다 산 것이 0이면 들여온다(몸 에너지는 장부의 L_INJECT). 들여온 종 수를 돌려준다. 순차 커널이다.
    초식 동물: prey_breed_init마리를 세계 안 균등한 자리에(S_PREY_BREED, a = 스텝, b = 8 × 칸 + 0·1, 목적지 b0 = 8 × 칸 + 2).
    pred_immig_p > 0이면 포식자 종은 0마리인 스텝마다 그 확률로만 들여온다(S_PRED_IMMIG, a = 스텝, b = 종 0 혼자 · 1 무리).
    혼자 다니는 포식자: pred_solo_n마리를 균등한 자리에(S_PRED, b = 8 × 칸 + 0·1, 머리 + 4).
    무리 포식자: 한 점(S_PRED, b = 8 × 칸 수 + 0·1) 둘레 4 × 정규(b = 8 × 칸 + 2·3)에 pred_pack_n마리. 칸이 모자라면 들어가는 만큼."""
    seed = ia[AI_SEED]
    w = fa[AF_W]
    h = fa[AF_H]
    n_slots = s.an_alive.shape[0]
    done = 0
    if ia[AI_PB_ON] and ia[AI_PB_INIT] > 0 and count_kind(s, ANIMAL_PREY) == 0:
        e = fa[AF_PB_E0]
        for q in range(ia[AI_PB_INIT]):
            j = _free_slot(s)
            if j < 0:
                break
            x = u01(seed, S_PREY_BREED, step, 8 * j) * w
            y = u01(seed, S_PREY_BREED, step, 8 * j + 1) * h
            tx, ty = _pick_target(seed, S_PREY_BREED, step, 8 * j + 2, x, y, step, fa, ia)
            _new_animal(s, j, ANIMAL_PREY, x, y, math.atan2(k._wdiff(ty - y, h), k._wdiff(tx - x, w)),
                        fa[AF_HP], e, step, ia[AI_REST])
            s.an_tx[j] = tx
            s.an_ty[j] = ty
            s.ledger[k.L_INJECT] += e
        done += 1
    if ia[AI_PRED_ON]:
        e = fa[AF_P_E0]
        pim = fa[AF_P_IMMIG]
        if ia[AI_PS_N] > 0 and count_kind(s, ANIMAL_PRED) == 0 and (pim <= 0.0 or u01(seed, S_PRED_IMMIG, step, 0) < pim):
            for q in range(ia[AI_PS_N]):
                j = _free_slot(s)
                if j < 0:
                    break
                x = u01(seed, S_PRED, step, 8 * j) * w
                y = u01(seed, S_PRED, step, 8 * j + 1) * h
                hd = (2.0 * u01(seed, S_PRED, step, 8 * j + 4) - 1.0) * math.pi
                _new_animal(s, j, ANIMAL_PRED, x, y, hd, fa[AF_PS_HP], e, step, ia[AI_REST])
                s.ledger[k.L_INJECT] += e
            done += 1
        if ia[AI_PP_N] > 0 and count_kind(s, ANIMAL_PACK) == 0 and (pim <= 0.0 or u01(seed, S_PRED_IMMIG, step, 1) < pim):
            cx = u01(seed, S_PRED, step, 8 * n_slots) * w
            cy = u01(seed, S_PRED, step, 8 * n_slots + 1) * h
            for q in range(ia[AI_PP_N]):
                j = _free_slot(s)
                if j < 0:
                    break
                x = k._wrap(cx + 4.0 * normal(seed, S_PRED, step, 8 * j + 2), w)
                y = k._wrap(cy + 4.0 * normal(seed, S_PRED, step, 8 * j + 3), h)
                hd = (2.0 * u01(seed, S_PRED, step, 8 * j + 4) - 1.0) * math.pi
                _new_animal(s, j, ANIMAL_PACK, x, y, hd, fa[AF_PP_HP], e, step, ia[AI_REST])
                s.ledger[k.L_INJECT] += e
            done += 1
    s.counters[k.C_FC_INJECT] += done
    return done


@njit(cache=True)
def _nearest_pred(s, x, y, r, w, h):
    """(x, y)에서 감긴 거리 r 안의 가장 가까운 산 포식자 칸(없으면 -1)과 그 거리."""
    best = -1
    bd = r
    for j in range(s.an_alive.shape[0]):
        if not s.an_alive[j] or not _is_pred(s.an_kind[j]):
            continue
        d = math.hypot(k._wdiff(s.an_x[j] - x, w), k._wdiff(s.an_y[j] - y, h))
        if d < bd:
            bd = d
            best = j
    return best, bd


@njit(cache=True)
def prey_breed_pass(step, s, fa, ia):
    """초식 동물 한 스텝(move_animals 뒤 · 개체 먹기 앞). 순차 커널이다. 칸 번호 순서로:
    1. 대사: 몸에서 prey_breed_basal을 뺀다(L_BASAL).
    2. 달아나기: prey_breed_flee 안에 포식자가 있으면 반대쪽으로 travel 속도만큼 더 옮기고 머리를 그쪽으로.
    3. 뜯기: 몸이 prey_breed_full 아래면 prey_breed_seek(없으면 reach) 안의 가장 가까운 들판 먹이 알(덤불 · 사체 · 고기 · 더미 · 든 알 제외)을
       찾아, reach 안이면 그 알을 통째로 먹고(먹이 → 몸, 장부 줄 없음) 아니면 머리를 그쪽으로 돌린다(다음 스텝 맴돌기가 그쪽으로).
    4. 굶음: 몸이 0 이하면 죽는다(음수 잔액은 L_LOST — 개체와 같은 꼴, 고기 없음, C_FC_PREY_STARVED).
    5. 나뉨: 몸이 prey_breed_split 이상이고 산 초식 동물이 prey_breed_max 아래고 빈 칸이 있으면 반씩 나눈다.
       새끼는 어미 자리 + 1.5 × 정규(S_PREY_BREED, a = 스텝, b = 8 × 새끼 칸 + 5·6), 목적지 · 맴돌기 상태는 어미를 잇는다(C_FC_PREY_BORN)."""
    w = fa[AF_W]
    h = fa[AF_H]
    seed = ia[AI_SEED]
    inv_cell = fa[AF_INV_CELL]
    gw = ia[AI_GW]
    gh = ia[AI_GH]
    fcap = ia[AI_FIELD_CAP]
    reach = fa[AF_PB_REACH]
    seek = fa[AF_PB_SEEK] if fa[AF_PB_SEEK] > reach else reach
    span = int(math.ceil(seek * inv_cell))
    if 2 * span + 1 > gw:
        span = (gw - 1) // 2
    full = fa[AF_PB_FULL]
    basal = fa[AF_PB_BASAL]
    flee = fa[AF_PB_FLEE]
    tv = fa[AF_TRAVEL_V]
    n_an = s.an_alive.shape[0]
    # 풀(prey_grass > 0): 이 스텝의 풀 생산을 산 초식 동물이 똑같이 나눠 뜯는다(한 마리 상한 prey_grass_bite · 남은 풀은 세계에 안 들어온다 — 장부 줄 없음).
    # ponytail: 풀이 세계 어디나 고르게 난다고 본 한 덩이 셈 — 무리가 어디에 모이는지가 중요해지면 격자 칸마다 자라는 풀로 바꾼다.
    grass = 0.0
    if fa[AF_PB_GRASS] > 0.0:
        n_prey = count_kind(s, ANIMAL_PREY)
        if n_prey > 0:
            grass = fa[AF_PB_GRASS] / n_prey
            if grass > fa[AF_PB_GBITE]:
                grass = fa[AF_PB_GBITE]
    for j in range(n_an):
        if not s.an_alive[j] or s.an_kind[j] != ANIMAL_PREY:
            continue
        s.an_energy[j] -= basal
        s.ledger[k.L_BASAL] += basal
        if grass > 0.0 and s.an_energy[j] < full:
            s.an_energy[j] += grass             # 풀을 뜯는다: 먹기로 세계에 들어온 에너지(L_SPAWN)
            s.ledger[k.L_SPAWN] += grass
        x = s.an_x[j]
        y = s.an_y[j]
        if flee > 0.0:
            p, d = _nearest_pred(s, x, y, flee, w, h)
            if p >= 0:
                hd = math.atan2(-k._wdiff(s.an_y[p] - y, h), -k._wdiff(s.an_x[p] - x, w))
                x = k._wrap(x + tv * math.cos(hd), w)
                y = k._wrap(y + tv * math.sin(hd), h)
                s.an_x[j] = x
                s.an_y[j] = y
                s.an_heading[j] = hd
        if s.an_energy[j] < full:
            cx = int(x * inv_cell)
            cy = int(y * inv_cell)
            if cx >= gw:
                cx = gw - 1
            if cy >= gh:
                cy = gh - 1
            best = -1
            bd = seek
            bdx = 0.0
            bdy = 0.0
            for oy in range(-span, span + 1):
                yy = (cy + oy) % gh
                for ox in range(-span, span + 1):
                    xx = (cx + ox) % gw
                    c = yy * gw + xx
                    for q in range(s.f_start[c], s.f_start[c + 1]):
                        f = s.f_items[q]
                        if not s.f_alive[f] or s.f_holder[f] >= 0 or k.always_edible(s.f_kind[f]) or k.is_tool(s.f_kind[f]):
                            continue
                        dx = k._wdiff(s.fx[f] - x, w)
                        dy = k._wdiff(s.fy[f] - y, h)
                        d = math.hypot(dx, dy)
                        if d < bd:
                            bd = d
                            best = f
                            bdx = dx
                            bdy = dy
            if best >= 0:
                if bd <= reach:
                    s.an_energy[j] += s.f_energy[best]
                    k._drop_food_slot(s, best, fcap)
                else:
                    s.an_heading[j] = math.atan2(bdy, bdx)
        if s.an_energy[j] <= 0.0:
            s.ledger[k.L_LOST] += s.an_energy[j]
            _kill_slot(s, j)
            s.counters[k.C_FC_PREY_STARVED] += 1
    n_alive = count_kind(s, ANIMAL_PREY)
    split = fa[AF_PB_SPLIT]
    for j in range(n_an):
        if n_alive >= ia[AI_PB_MAX]:
            break
        if not s.an_alive[j] or s.an_kind[j] != ANIMAL_PREY or s.an_born[j] == step or s.an_energy[j] < split:
            continue
        c = _free_slot(s)
        if c < 0:
            break
        half = 0.5 * s.an_energy[j]
        s.an_energy[j] = half
        x = k._wrap(s.an_x[j] + 1.5 * normal(seed, S_PREY_BREED, step, 8 * c + 5), w)
        y = k._wrap(s.an_y[j] + 1.5 * normal(seed, S_PREY_BREED, step, 8 * c + 6), h)
        _new_animal(s, c, ANIMAL_PREY, x, y, s.an_heading[j], fa[AF_HP], half, step, ia[AI_REST])
        s.an_tx[c] = s.an_tx[j]
        s.an_ty[c] = s.an_ty[j]
        s.an_timer[c] = s.an_timer[j]
        s.counters[k.C_FC_PREY_BORN] += 1
        n_alive += 1


@njit(cache=True)
def _tgt_xy(s, tgt, tid):
    """대상이 아직 그 신원으로 살아 있으면 (True, x, y), 아니면 (False, 0, 0)."""
    if tgt >= 0:
        if tgt < s.alive.shape[0] and s.alive[tgt] and s.ids[tgt] == tid:
            return True, s.x[tgt], s.y[tgt]
        return False, 0.0, 0.0
    if tgt <= -2:
        a = -(tgt + 2)
        if a < s.an_alive.shape[0] and s.an_alive[a] and s.an_kind[a] == ANIMAL_PREY and s.an_born[a] == tid:
            return True, s.an_x[a], s.an_y[a]
    return False, 0.0, 0.0


@njit(cache=True)
def _step_toward(s, j, dx, dy, d, v, w, h):
    """동물 j를 (dx, dy) 쪽으로 v만큼(남은 거리 d보다 멀리는 안) 옮기고 머리를 그쪽으로."""
    hyp = math.hypot(dx, dy)
    if hyp <= 0.0:
        return
    s.an_heading[j] = math.atan2(dy, dx)
    if d <= 0.0:
        return
    m = v if v < d else d
    s.an_x[j] = k._wrap(s.an_x[j] + m * dx / hyp, w)
    s.an_y[j] = k._wrap(s.an_y[j] + m * dy / hyp, h)


@njit(cache=True)
def _wander(step, s, j, v, w, h, seed):
    hd = s.an_heading[j] + (2.0 * u01(seed, S_PRED, j, 4 * step) - 1.0) * 0.3
    hd = math.atan2(math.sin(hd), math.cos(hd))
    s.an_heading[j] = hd
    s.an_x[j] = k._wrap(s.an_x[j] + v * math.cos(hd), w)
    s.an_y[j] = k._wrap(s.an_y[j] + v * math.sin(hd), h)


@njit(cache=True)
def _release(s, j, rest, w, h):
    """포식자 j가 대상을 놓고 rest스텝 물러나 쉰다(머리는 대상 반대쪽)."""
    ok, vx, vy = _tgt_xy(s, s.an_tgt[j], s.an_tid[j])
    if ok:
        s.an_heading[j] = math.atan2(-k._wdiff(vy - s.an_y[j], h), -k._wdiff(vx - s.an_x[j], w))
    s.an_tgt[j] = -1
    s.an_tid[j] = -1
    s.an_timer[j] = rest


@njit(cache=True)
def _try_grab(s, j, vx, vy, reach, grab, w, h):
    """쫓는 포식자 j가 대상 자리 (vx, vy)에 닿았으면 붙잡는다(대상을 묶어 둘 자리를 적고 남은 스텝 = grab)."""
    d = math.hypot(k._wdiff(vx - s.an_x[j], w), k._wdiff(vy - s.an_y[j], h))
    if d <= reach:
        s.an_timer[j] = grab
        s.an_tx[j] = vx
        s.an_ty[j] = vy
        s.counters[k.C_FC_GRABS] += 1


@njit(cache=True)
def pred_move(step, s, fa, ia):
    """포식자 한 스텝의 움직임(개체 move · move_animals 뒤, 격자 다시 짓기 · 부딪침 앞). 순차 커널이다. 칸 번호 순서로:
    대사(pred_basal, L_BASAL), 수명(pred_life, 몸은 L_LOST, 붙잡던 것은 풀림, C_FC_AGED).
    - 붙잡는 중(대상 있음, an_timer > 0): 대상이 사라졌으면 놓는다. 아니면 대상을 붙잡은 자리(an_tx, an_ty)에 묶는다(개체는 속도도 0).
    - 쉬는 중(대상 없음, an_timer > 0): 하나 줄이고 천천히 걷는다.
    - 쫓는 중(대상 있음, an_timer ≤ 0): 대상이 사라졌거나 시야 1.25배 밖이거나 최대 쫓기 스텝을 넘었으면 그만두고 pred_giveup 쉰다.
      아니면 종의 속도로 다가가고, 닿으면(pred_radius + agent_radius + 0.5) 붙잡는다(an_timer = pred_grab, C_FC_GRABS).
    - 쉬지도 쫓지도 않음: 배부르면(pred_full) 걷는다. 아니면 무리 종은 pred_pack_r 안의 같은 종이 쫓거나 붙잡은 대상을 함께 쫓고,
      없으면 시야(pred_vision, 사방) 안의 가장 가까운 산 개체 · 초식 동물을 고른다(pred_human_hungry ≥ 0이고 몸이 그 이상이면 개체는 후보가 아니고 이어받기도 안 한다)(무리 종은 초식 동물이 보이면 그쪽 먼저). 혼자 다니는 종은 그것이 pred_ambush_r 안일 때만 덮치고
      밖이면 걷는 속도로 살금살금 다가간다(쫓기 스텝을 안 센다). 대상이 없으면 무리 종은 2 × pred_pack_r 안의 같은 종 무게중심 쪽으로(4보다 멀 때) 가고, 가까우면 그들의 평균 머리 쪽으로 함께 걷는다.
      쫓기 시작은 C_CHASES에 센다. 난수: 걷기 S_PRED (칸, 4 × 스텝)."""
    w = fa[AF_W]
    h = fa[AF_H]
    seed = ia[AI_SEED]
    n_an = s.an_alive.shape[0]
    n = s.alive.shape[0]
    basal = fa[AF_P_BASAL]
    reach = fa[AF_P_REACH]
    vision = fa[AF_PVISION]
    wv = fa[AF_PW_SPEED]
    pack_r = fa[AF_PACK_R]
    grab = ia[AI_P_GRAB]
    hw_n = ia[AI_HW_PRED_N]
    hw_adult = ia[AI_HW_ADULT]
    hw_p = fa[AF_HW_PRED_P]
    for j in range(n_an):
        if not s.an_alive[j] or not _is_pred(s.an_kind[j]):
            continue
        pack = s.an_kind[j] == ANIMAL_PACK
        s.an_energy[j] -= basal
        s.ledger[k.L_BASAL] += basal
        if step - s.an_born[j] >= ia[AI_P_LIFE]:
            s.ledger[k.L_LOST] += s.an_energy[j]
            _kill_slot(s, j)
            s.counters[k.C_FC_AGED] += 1
            continue
        speed = fa[AF_PP_SPEED] if pack else fa[AF_PS_SPEED]
        chase_max = ia[AI_PP_CHASE] if pack else ia[AI_PS_CHASE]
        tgt = s.an_tgt[j]
        x = s.an_x[j]
        y = s.an_y[j]
        if tgt != -1 and s.an_timer[j] > 0:
            ok, vx, vy = _tgt_xy(s, tgt, s.an_tid[j])
            if not ok:
                s.an_tgt[j] = -1
                s.an_tid[j] = -1
                s.an_timer[j] = 0
                continue
            if tgt >= 0:
                s.x[tgt] = s.an_tx[j]
                s.y[tgt] = s.an_ty[j]
                s.vx[tgt] = 0.0
                s.vy[tgt] = 0.0
            else:
                s.an_x[-(tgt + 2)] = s.an_tx[j]
                s.an_y[-(tgt + 2)] = s.an_ty[j]
            continue
        if tgt == -1 and s.an_timer[j] > 0:
            s.an_timer[j] -= 1
            _wander(step, s, j, 0.5 * wv, w, h, seed)
            continue
        if tgt != -1:
            ok, vx, vy = _tgt_xy(s, tgt, s.an_tid[j])
            dx = k._wdiff(vx - x, w)
            dy = k._wdiff(vy - y, h)
            d = math.hypot(dx, dy)
            if not ok or d > 1.25 * vision or -s.an_timer[j] >= chase_max:
                s.an_tgt[j] = -1
                s.an_tid[j] = -1
                s.an_timer[j] = ia[AI_P_GIVEUP]
                continue
            _step_toward(s, j, dx, dy, d - 0.5 * reach, speed, w, h)
            s.an_timer[j] -= 1
            _try_grab(s, j, vx, vy, reach, grab, w, h)
            continue
        # 쉬지도 쫓지도 않는다
        if s.an_energy[j] >= fa[AF_P_FULL]:
            _wander(step, s, j, wv, w, h, seed)
            continue
        no_h = fa[AF_P_HHUNGRY] >= 0.0 and s.an_energy[j] >= fa[AF_P_HHUNGRY]     # 배부르면 사람(개체)은 후보가 아니다
        if pack:
            jt = -1
            jd = pack_r
            for m in range(n_an):
                if m == j or not s.an_alive[m] or s.an_kind[m] != ANIMAL_PACK or s.an_tgt[m] == -1:
                    continue
                d = math.hypot(k._wdiff(s.an_x[m] - x, w), k._wdiff(s.an_y[m] - y, h))
                if d < jd:
                    jd = d
                    jt = m
            if jt >= 0 and not (no_h and s.an_tgt[jt] >= 0):
                ok, vx, vy = _tgt_xy(s, s.an_tgt[jt], s.an_tid[jt])
                if ok:
                    s.an_tgt[j] = s.an_tgt[jt]
                    s.an_tid[j] = s.an_tid[jt]
                    s.an_timer[j] = -1
                    s.counters[k.C_CHASES] += 1
                    dx = k._wdiff(vx - x, w)
                    dy = k._wdiff(vy - y, h)
                    _step_toward(s, j, dx, dy, math.hypot(dx, dy) - 0.5 * reach, speed, w, h)
                    _try_grab(s, j, vx, vy, reach, grab, w, h)
                    continue
        best = -2
        bd = vision
        btid = -1
        for i in range(0 if no_h else n):
            if not s.alive[i]:
                continue
            d = math.hypot(k._wdiff(s.x[i] - x, w), k._wdiff(s.y[i] - y, h))
            if d < bd:
                if hw_n > 0:
                    # 인간 재료 세계: 둘레(자신 포함)에 깨어 있는 어른이 hw_n 이상이면 겨누지 않는다(hw_p의 확률로만 덤빈다). 자는 개체 · 혼자 · 아기는 그대로 겨눠진다
                    grp = s.hw_near[i]
                    if s.asleep[i] <= 0.0 and s.age[i] >= hw_adult:
                        grp += 1.0
                    if grp >= hw_n and (hw_p <= 0.0 or u01(seed, S_HUM_WORLD_PRED_GROUP, j, step * 4096 + i) >= hw_p):
                        continue
                bd = d
                best = i
                btid = s.ids[i]
        hb = -2
        hd_ = vision
        htid = -1
        for a in range(n_an):
            if not s.an_alive[a] or s.an_kind[a] != ANIMAL_PREY:
                continue
            d = math.hypot(k._wdiff(s.an_x[a] - x, w), k._wdiff(s.an_y[a] - y, h))
            if d < hd_:
                hd_ = d
                hb = -(a + 2)
                htid = s.an_born[a]
        if hb != -2 and (pack or hd_ < bd):
            # 무리 종은 시야 안에 초식 동물이 있으면 그쪽을 고른다(큰 먹이 — 나눠 먹어도 남는다). 혼자 다니는 종은 가까운 쪽
            best = hb
            bd = hd_
            btid = htid
        if best != -2:
            if pack or bd <= fa[AF_AMBUSH]:
                s.an_tgt[j] = best
                s.an_tid[j] = btid
                s.an_timer[j] = -1
                s.counters[k.C_CHASES] += 1
                ok, vx, vy = _tgt_xy(s, best, btid)
                dx = k._wdiff(vx - x, w)
                dy = k._wdiff(vy - y, h)
                _step_toward(s, j, dx, dy, math.hypot(dx, dy) - 0.5 * reach, speed, w, h)
                _try_grab(s, j, vx, vy, reach, grab, w, h)
            else:
                # 혼자 다니는 종은 매복 거리 밖이면 걷는 속도로 살금살금 다가간다(쫓기 스텝을 안 센다)
                ok, vx, vy = _tgt_xy(s, best, btid)
                dx = k._wdiff(vx - x, w)
                dy = k._wdiff(vy - y, h)
                _step_toward(s, j, dx, dy, math.hypot(dx, dy) - fa[AF_AMBUSH] + 1.0, wv, w, h)
            continue
        if pack:
            sx = 0.0
            sy = 0.0
            hc = 0.0
            hs = 0.0
            nm = 0
            for m in range(n_an):
                if m == j or not s.an_alive[m] or s.an_kind[m] != ANIMAL_PACK:
                    continue
                dx = k._wdiff(s.an_x[m] - x, w)
                dy = k._wdiff(s.an_y[m] - y, h)
                if math.hypot(dx, dy) < 2.0 * pack_r:
                    sx += dx
                    sy += dy
                    hc += math.cos(s.an_heading[m])
                    hs += math.sin(s.an_heading[m])
                    nm += 1
            if nm > 0:
                sx /= nm
                sy /= nm
                d = math.hypot(sx, sy)
                if d > 4.0:
                    _step_toward(s, j, sx, sy, d, wv, w, h)
                    continue
                if hc * hc + hs * hs > 0.0:
                    s.an_heading[j] = math.atan2(hs, hc)    # 모여 있으면 같은 쪽으로 함께 걷는다(무리가 한 덩이로 돌아다닌다)
        _wander(step, s, j, wv, w, h, seed)


@njit(cache=True)
def _scatter_e(step, s, fa, x, y, e_tot, n, r, stream, serial, seed):
    """에너지 e_tot을 n알 고기로 (x, y) 둘레 r × 정규에 뿌린다(stream, a = serial, b = 2q · 2q+1). 못 놓은 알은 L_LOST."""
    if e_tot <= 0.0:
        return
    e = e_tot / n
    for q in range(n):
        px = k._wrap(x + r * normal(seed, stream, serial, 2 * q), fa[AF_W])
        py = k._wrap(y + r * normal(seed, stream, serial, 2 * q + 1), fa[AF_H])
        if not (k.store_room(s, 1) and k._place_food(s, px, py, e, k.KIND_MEAT, step, 1)):
            s.ledger[k.L_LOST] += e


@njit(cache=True)
def _hit_predators(step, s, fa, ia, cap):
    """attack_animals 끝(사냥감 처리 뒤): 개체의 치기가 닿은 포식자들.
    1. 피해: 그 스텝 피해 합을 prey_sat_n × attack_damage까지(사냥감과 같은 포화).
    2. 놓침: 붙잡힌 개체가 아닌 남이 하나라도 쳤으면 붙잡던 대상을 놓고 pred_retreat 물러난다(C_RESCUES).
    3. 반격: 친 개체마다 pred_strike / 친 수를 잃는다(L_LOST, 닿음 TOUCH_HIT, 맞은 쪽 기록, C_FC_PRED_HITS).
    4. 쓰러짐: 체력 0 이하면 몸을 pred_meat알 고기로 뿌리고(S_FC_MEAT) 죽는다(C_FC_SOLO_KILLED · C_FC_PACK_KILLED). 붙잡던 것은 풀린다(C_RESCUES).
    5. 안 맞은 산 포식자는 쉬며 아문다(prey_rest, pred_regen)."""
    n_an = s.an_alive.shape[0]
    n = s.x.shape[0]
    w = fa[AF_W]
    h = fa[AF_H]
    seed = ia[AI_SEED]
    other = np.zeros(n_an, dtype=np.bool_)
    for i in range(n):
        j = s.a_hit[i]
        if j < 0 or not _is_pred(s.an_kind[j]):
            continue
        if s.an_tgt[j] != i:
            other[j] = True
    for j in range(n_an):
        if not s.an_alive[j] or not _is_pred(s.an_kind[j]) or s.an_natt[j] == 0:
            continue
        if (ia[AI_P_THR_REL] == 1 and s.an_thr_n[j] > 0) or (ia[AI_P_THR_REL] == 2 and s.an_thr_o[j] > 0):
            other[j] = True     # 1 = 던진 이가 누구든(붙잡힌 이가 던져 맞혀도 놓는다 · 옛 동작) · 2 = 붙잡힌 이가 아닌 다른 이가 던져 맞혔을 때만(구하러 온 이)
        d = s.an_dmg[j]
        wound(s, j, cap if d > cap else d)
        if other[j] and s.an_tgt[j] != -1 and s.an_timer[j] > 0:
            _release(s, j, ia[AI_P_RETREAT], w, h)
            s.counters[k.C_RESCUES] += 1
        elif fa[AF_P_MOB] > 0.0 and s.an_tgt[j] != -1:
            # 함께 맞서기(pred_mob_p): 겨누거나 붙잡은 포식자가 맞으면 친 수 ÷ 곁의 같은 무리 수만큼 물러날 확률이 오른다
            # ponytail: 무리형은 수 비율을 지수로만 쓴다(몸 세기 비율 · 문턱 꼴 아님) — 조사 원문의 로지스틱이 필요하면 여기를 바꾼다
            m = 1
            if s.an_kind[j] == ANIMAL_PACK:
                for q in range(n_an):
                    if (q != j and s.an_alive[q] and s.an_kind[q] == ANIMAL_PACK
                            and math.hypot(k._wdiff(s.an_x[q] - s.an_x[j], w), k._wdiff(s.an_y[q] - s.an_y[j], h)) <= fa[AF_SHARE_R]):
                        m += 1
            if u01(seed, S_PRED_MOB, j, step) < 1.0 - (1.0 - fa[AF_P_MOB]) ** (s.an_natt[j] / m):
                if s.an_timer[j] > 0:
                    s.counters[k.C_RESCUES] += 1
                _release(s, j, ia[AI_P_RETREAT], w, h)
    strike = fa[AF_P_STRIKE]
    for i in range(n):
        j = s.a_hit[i]
        if j < 0 or not _is_pred(s.an_kind[j]):
            continue
        loss = strike / (s.an_natt[j] - s.an_thr_n[j])
        s.energy[i] -= loss
        s.ledger[k.L_LOST] += loss
        k.note_hit(s, i, step, k._wdiff(s.an_x[j] - s.x[i], w), k._wdiff(s.an_y[j] - s.y[i], h), loss)
        s.touch[i] = k.TOUCH_HIT
        s.counters[k.C_FC_PRED_HITS] += 1
    for j in range(n_an):
        if not s.an_alive[j] or not _is_pred(s.an_kind[j]):
            continue
        pack = s.an_kind[j] == ANIMAL_PACK
        if s.an_hp[j] <= 0.0:
            if s.an_tgt[j] != -1 and s.an_timer[j] > 0:
                s.counters[k.C_RESCUES] += 1
            serial = s.counters[k.C_FC_SOLO_KILLED] + s.counters[k.C_FC_PACK_KILLED]
            _scatter_e(step, s, fa, s.an_x[j], s.an_y[j], s.an_energy[j], ia[AI_P_MEAT], fa[AF_PRADIUS],
                       S_FC_MEAT, serial, seed)
            if s.an_energy[j] < 0.0:
                s.ledger[k.L_LOST] += s.an_energy[j]
            if pack:
                s.counters[k.C_FC_PACK_KILLED] += 1
            else:
                s.counters[k.C_FC_SOLO_KILLED] += 1
            _kill_slot(s, j)
        elif s.an_natt[j] == 0:
            heal(s, j, fa[AF_PP_HP] if pack else fa[AF_PS_HP], fa[AF_P_REGEN], ia[AI_REST])


@njit(cache=True)
def pred_kill(step, s, fa, ia):
    """포식자 한 스텝의 끝(attack_animals 뒤 · process_deaths 앞). 순차 커널이다. 죽인 개체 수 nd(사망 긁개 dbuf[0:nd])를 돌려준다.
    1. 붙잡는 중인 포식자마다(칸 번호 순서): 대상이 사라졌으면 놓는다. 아니면 개체 대상의 닿음을 TOUCH_HIT로 두고 남은 스텝을 하나 줄여
       0이 되면 죽인다. 얻는 몫 = pred_eff × max(몸, 0). 개체는 그 몫을 뺀 뒤 사체 없이 지운다(나머지는 L_LOST, DEATH_PREDATED,
       C_DEATH_PREDATED — 무리 종이면 C_FC_PACK_PREDATED도). 초식 동물은 나머지를 L_LOST로(C_FC_PREY_EATEN).
       몫은 혼자 다니는 종이면 혼자, 무리 종이면 잡은 자리 pred_share_r 안의 산 같은 종이 똑같이 나눈다. 잡은 포식자와 같은 대상을 쫓던 같은 종은
       pred_eat스텝 먹으며 쉰다.
    2. 굶음: 몸이 0 이하면 죽는다(음수 잔액 L_LOST, C_FC_SOLO_STARVED · C_FC_PACK_STARVED).
    3. 나뉨: 몸이 pred_split 이상이고 그 종이 최대 마릿수 아래고 빈 칸이 있으면 반씩. 새끼 자리 = 어미 + 2 × 정규(S_PRED, a = 스텝,
       b = 8 × 새끼 칸 + 5·6), 머리 + 7(C_FC_SOLO_BORN · C_FC_PACK_BORN)."""
    w = fa[AF_W]
    h = fa[AF_H]
    seed = ia[AI_SEED]
    n_an = s.an_alive.shape[0]
    eff = fa[AF_P_EFF]
    share_r = fa[AF_SHARE_R]
    nd = 0
    for j in range(n_an):
        if not s.an_alive[j] or not _is_pred(s.an_kind[j]):
            continue
        tgt = s.an_tgt[j]
        if tgt == -1 or s.an_timer[j] <= 0:
            continue
        ok, vx, vy = _tgt_xy(s, tgt, s.an_tid[j])
        if not ok:
            s.an_tgt[j] = -1
            s.an_tid[j] = -1
            s.an_timer[j] = 0
            continue
        if tgt >= 0:
            s.touch[tgt] = k.TOUCH_HIT
        s.an_timer[j] -= 1
        if s.an_timer[j] > 0:
            continue
        pack = s.an_kind[j] == ANIMAL_PACK
        old_tid = s.an_tid[j]
        if tgt >= 0:
            e = s.energy[tgt]
            take = eff * e if e > 0.0 else 0.0
            s.energy[tgt] -= take
            k._remove(s, tgt, k.DEATH_PREDATED, step, ia[AI_P_CARCASS] != 0, nd, ia[AI_FIELD_CAP])   # 켜면 못 먹은 몫이 주검으로 남는다
            nd += 1
            s.counters[k.C_DEATH_PREDATED] += 1
            if pack:
                s.counters[k.C_FC_PACK_PREDATED] += 1
        else:
            a = -(tgt + 2)
            e = s.an_energy[a]
            take = eff * e if e > 0.0 else 0.0
            rest = e - take
            if not (ia[AI_P_CARCASS] != 0 and rest > 0.0 and k.store_room(s, 1)
                    and k._place_food(s, s.an_x[a], s.an_y[a], rest, k.KIND_MEAT, step, 1)):
                s.ledger[k.L_LOST] += rest
            _kill_slot(s, a)
            s.counters[k.C_FC_PREY_EATEN] += 1
        if pack:
            nm = 0
            for m in range(n_an):
                if s.an_alive[m] and s.an_kind[m] == ANIMAL_PACK and \
                        math.hypot(k._wdiff(s.an_x[m] - s.an_x[j], w), k._wdiff(s.an_y[m] - s.an_y[j], h)) <= share_r:
                    nm += 1
            part = take / nm
            for m in range(n_an):
                if s.an_alive[m] and s.an_kind[m] == ANIMAL_PACK and \
                        math.hypot(k._wdiff(s.an_x[m] - s.an_x[j], w), k._wdiff(s.an_y[m] - s.an_y[j], h)) <= share_r:
                    s.an_energy[m] += part
                    if s.an_tgt[m] == tgt and s.an_tid[m] == old_tid:
                        s.an_tgt[m] = -1
                        s.an_tid[m] = -1
                        s.an_timer[m] = ia[AI_P_EAT]
        else:
            s.an_energy[j] += take
        s.an_tgt[j] = -1
        s.an_tid[j] = -1
        s.an_timer[j] = ia[AI_P_EAT]
    for j in range(n_an):
        if s.an_alive[j] and _is_pred(s.an_kind[j]) and s.an_energy[j] <= 0.0:
            s.ledger[k.L_LOST] += s.an_energy[j]
            if s.an_kind[j] == ANIMAL_PACK:
                s.counters[k.C_FC_PACK_STARVED] += 1
            else:
                s.counters[k.C_FC_SOLO_STARVED] += 1
            _kill_slot(s, j)
    n_solo = count_kind(s, ANIMAL_PRED)
    n_pack = count_kind(s, ANIMAL_PACK)
    split = fa[AF_P_SPLIT]
    for j in range(n_an):
        if not s.an_alive[j] or not _is_pred(s.an_kind[j]) or s.an_born[j] == step or s.an_energy[j] < split:
            continue
        pack = s.an_kind[j] == ANIMAL_PACK
        if (pack and n_pack >= ia[AI_PP_MAX]) or (not pack and n_solo >= ia[AI_PS_MAX]):
            continue
        c = _free_slot(s)
        if c < 0:
            break
        half = 0.5 * s.an_energy[j]
        s.an_energy[j] = half
        x = k._wrap(s.an_x[j] + 2.0 * normal(seed, S_PRED, step, 8 * c + 5), w)
        y = k._wrap(s.an_y[j] + 2.0 * normal(seed, S_PRED, step, 8 * c + 6), h)
        hd = (2.0 * u01(seed, S_PRED, step, 8 * c + 7) - 1.0) * math.pi
        _new_animal(s, c, s.an_kind[j], x, y, hd, fa[AF_PP_HP] if pack else fa[AF_PS_HP], half, step, ia[AI_REST])
        if pack:
            s.counters[k.C_FC_PACK_BORN] += 1
            n_pack += 1
        else:
            s.counters[k.C_FC_SOLO_BORN] += 1
            n_solo += 1
    return nd


@njit(cache=True)
def sense_animals2(alive, x, y, heading, obs, col, an_alive, an_kind, an_x, an_y, kind, kind2, radius, vrange, fov, w, h):
    """sense_animals와 같되 kind나 kind2 종류 가운데 보이는 가장 가까운 것 하나(포식자 두 종을 한 입력 두 칸으로 본다)."""
    half = 0.5 * fov
    for i in range(alive.shape[0]):
        if not alive[i]:
            continue
        best_d = -1.0
        best_a = 0.0
        for j in range(an_alive.shape[0]):
            if not an_alive[j] or (an_kind[j] != kind and an_kind[j] != kind2):
                continue
            dx = k._wdiff(an_x[j] - x[i], w)
            dy = k._wdiff(an_y[j] - y[i], h)
            d = math.hypot(dx, dy)
            if d - radius >= vrange:
                continue
            ang = math.atan2(dy, dx) - heading[i]
            ang = ang - 2.0 * math.pi * math.floor((ang + math.pi) / (2.0 * math.pi))
            if d > radius and abs(ang) - math.asin(radius / d) > half:
                continue
            if best_d < 0.0 or d < best_d:
                best_d = d
                best_a = ang
        if best_d < 0.0:
            obs[i, col] = 0.0
            obs[i, col + 1] = 0.0
        else:
            gap = best_d - radius
            if gap < 0.0:
                gap = 0.0
            c = 1.0 - gap / vrange
            obs[i, col] = c * math.cos(best_a)
            obs[i, col + 1] = c * math.sin(best_a)
