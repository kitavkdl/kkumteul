"""더미: 쌓기(ACT_DEPOSIT)로 내놓은 에너지가 그 자리에 먹이 더미로 남고 천천히 썩는다. 읽는 법 docs/pile.md.

- 더미는 먹이 칸 하나(KIND_PILE)다. 시야 · 냄새는 보통 먹이와 같게 보이고(양수), 먹기 커널(kernels.eat)이 그대로 먹는다:
  그 자리에 온 아무 개체나 먹는다. 주인 꼬리표(f_otag)는 측정 전용이다 — 뇌 · 감각 · 먹기 판정 어디서도 읽지 않는다.
- 쌓기: 켜진 세계에서는 stages.after_move의 거름 쌓기를 이 장치가 대신한다(pile_deposit). 같은 개체가 닿는 거리 안에 쌓은 더미가 있으면
  거기에 보태고, 없으면 새 더미를 놓는다(주인 = 쌓은 개체).
- 썩기: pile_pass가 스텝 앞에서 더미마다 pile_decay 비율을 깎고, 하한(pile_min_frac × food_energy) 아래면 통째로 지운다.
- 장부: 쌓다 잃는 몫 · 썩는 몫 · 자리가 없어 못 놓은 몫은 L_LOST로 간다(새 칸 없음). 더미의 에너지는 먹이 칸(f_energy)에 있으므로
  장부 잔차의 "food"에 이미 든다. 흩어 돌려주는 팔의 쌓인 몫(PT_BUF)은 energy_balance가 따로 더한다.
- 난수는 rng.S_PILE(맨 뒤에 덧붙인 번호)만 쓴다.

대조 팔(pile_arm):
  pile    본 장치.
  scatter ㉠ 더미 끔: 쌓은 에너지가 더미로 모이지 않고, 한 알(food_energy)이 찰 때마다 무작위 자리의 보통 먹이로 돌아간다.
  move    ㉡ 더미가 무작위 칸으로 옮겨진다: 쌓은 자리(닻)와 더미가 놓이는 자리의 연결을 끊는다(쌓는 쪽의 보태기 판단은 본 장치와 같다).
pile_owner_random(㉢): 측정용 주인 꼬리표를 쌓은 개체가 아닌 아무 산 개체로 적는다(세계의 움직임은 같다 — 꼬리표는 측정에만 쓴다).
"""
from __future__ import annotations

import numpy as np
from numba import njit

from .config import ACT_DEPOSIT
from .kernels import (C_FOOD_CURSOR, C_NALIVE, KIND_A, KIND_CORPSE, KIND_PILE, L_LOST, P_A_RAD, P_E_FOOD, P_F_RAD, P_H,
                      P_INV_CELL, P_KIND_RATIO, P_W, PT_BUF, PT_DEPOSITED, PT_FAILED, PT_ROT, PT_SERIAL, PT_OWNER_ATE,
                      PT_OTHER_ATE, Q_FIELD_CAP, Q_FOOD_CAP, Q_CAP_REPLACE, Q_GH, Q_GW, Q_KINDS, Q_SEED, _drop_food_slot,
                      _nth_alive, _place_food, _wdiff, make_room, pick_kind, store_room)
from .rng import S_PILE, u01

ARMS = {"pile": 0, "scatter": 1, "move": 2}
ARM_PILE, ARM_SCATTER, ARM_MOVE = 0, 1, 2

# 더미 설정 묶음 pile_p(저장 안 하는 세계 배열) 칸. kernels의 P_* · Q_*, stages의 F_* · I_* 칸 수는 시험이 고정하므로 따로 둔다
(PP_ON, PP_ARM, PP_RATE, PP_LOSS, PP_DECAY, PP_FLOOR, PP_RANDOM_OWNER, PP_REACH2, PP_GIVE_MIN, N_PP) = range(10)

# 흩어 돌려주는 먹이의 종류를 뽑는 난수의 a 인자 밑(보통 먹이 일련번호와 겹치지 않게)
KIND_RNG_PILE = 7000003


def pack_pile_params(cfg) -> np.ndarray:
    from .human_world import eff as _hw_eff     # 인간 재료 세계 가지의 설정 바꿔치기(꺼져 있으면 cfg 그대로)
    cfg = _hw_eff(cfg)
    p = np.zeros(N_PP, dtype=np.float64)
    p[PP_ON] = 1.0 if cfg.pile_enabled else 0.0
    p[PP_ARM] = float(ARMS[cfg.pile_arm])
    p[PP_RATE] = cfg.pile_rate
    p[PP_LOSS] = cfg.pile_loss
    p[PP_DECAY] = cfg.pile_decay
    p[PP_FLOOR] = cfg.pile_min_frac * cfg.food_energy
    p[PP_RANDOM_OWNER] = 1.0 if cfg.pile_owner_random else 0.0
    reach = cfg.agent_radius + cfg.food_radius       # eat가 먹이를 먹는 거리(중심 거리)
    p[PP_REACH2] = reach * reach
    p[PP_GIVE_MIN] = cfg.give_min_energy
    return p


@njit(cache=True, inline="always")
def _cell(x, y, inv_cell, gw, gh):
    cx = int(x * inv_cell)
    cy = int(y * inv_cell)
    if cx >= gw:
        cx = gw - 1
    if cy >= gh:
        cy = gh - 1
    return cx, cy


@njit(cache=True)
def pile_pass(s, fp, ip):
    """스텝 앞(부패 뒤 · 격자 짓기 앞): 더미를 pile_decay 비율로 썩히고 하한 아래면 지운 뒤, 남은 더미의 칸 목록을 다시 짓는다.
    목록(pile_head · pile_next)은 닻(f_ax, f_ay)의 칸 기준이고 저장하지 않는다 — 읽기만 하는 도우미라 이어 읽어도 같다."""
    pp = s.pile_p
    nf = s.fx.shape[0]
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    inv_cell = fp[P_INV_CELL]
    field_cap = ip[Q_FIELD_CAP]
    decay = pp[PP_DECAY]
    floor = pp[PP_FLOOR]
    for c in range(s.pile_head.shape[0]):
        s.pile_head[c] = -1
    for j in range(nf):
        s.pile_next[j] = -1
        if not s.f_alive[j] or s.f_kind[j] != KIND_PILE:
            continue
        e = s.f_energy[j]
        lost = e * decay
        e -= lost
        s.f_energy[j] = e
        s.ledger[L_LOST] += lost
        s.pile_tot[PT_ROT] += lost
        if e < floor:
            s.ledger[L_LOST] += e
            s.pile_tot[PT_ROT] += e
            _drop_food_slot(s, j, field_cap)
            continue
        if s.f_holder[j] >= 0:
            continue        # 누가 든 더미는 보태는 목록에 안 넣는다(든 채로 썩기만 한다)
        cx, cy = _cell(s.f_ax[j], s.f_ay[j], inv_cell, gw, gh)
        c = cy * gw + cx
        s.pile_next[j] = s.pile_head[c]
        s.pile_head[c] = j


@njit(cache=True)
def _scatter_flush(t, s, fp, ip):
    """흩어 돌려주는 팔: 쌓인 몫이 한 알(food_energy)이 될 때마다 무작위 자리에 보통 먹이 한 알로 돌려준다.
    에너지는 이미 세계 안에 있으므로 L_SPAWN을 쓰지 않는다. 놓을 자리가 없으면 그 한 알은 L_LOST로 간다."""
    e_food = fp[P_E_FOOD]
    seed = ip[Q_SEED]
    field_cap = ip[Q_FIELD_CAP]
    while s.pile_tot[PT_BUF] >= e_food:
        serial = int(s.pile_tot[PT_SERIAL])
        s.pile_tot[PT_SERIAL] += 1.0
        px = u01(seed, S_PILE, serial, 3) * fp[P_W]
        py = u01(seed, S_PILE, serial, 4) * fp[P_H]
        kind = KIND_A
        if ip[Q_KINDS] != 0:
            kind = pick_kind(seed, KIND_RNG_PILE + serial, 0, fp[P_KIND_RATIO])
        s.pile_tot[PT_BUF] -= e_food
        if not (make_room(s, ip[Q_FOOD_CAP], ip[Q_CAP_REPLACE], field_cap)
                and _place_food(s, px, py, e_food, kind, t, field_cap)):
            s.ledger[L_LOST] += e_food
            s.pile_tot[PT_FAILED] += e_food


@njit(cache=True)
def _into_pile(t, s, fp, ip, i, kept):
    """개체 i가 쌓은 kept를 더미에 넣는다: 닿는 거리 안에 i가 쌓은 더미가 있으면 보태고, 없으면 새 더미를 놓는다."""
    pp = s.pile_p
    gw = ip[Q_GW]
    gh = ip[Q_GH]
    w = fp[P_W]
    hgt = fp[P_H]
    inv_cell = fp[P_INV_CELL]
    nf = s.fx.shape[0]
    xi = s.x[i]
    yi = s.y[i]
    oid = s.ids[i]
    reach2 = pp[PP_REACH2]
    cx, cy = _cell(xi, yi, inv_cell, gw, gh)
    for oy in range(-1, 2):
        yy = (cy + oy) % gh
        for ox in range(-1, 2):
            xx = (cx + ox) % gw
            j = s.pile_head[yy * gw + xx]
            guard = 0
            while j >= 0 and guard < nf:
                guard += 1
                # 목록 칸은 낡을 수 있다(다른 곳에서 먹이 칸을 밀어내고 다시 썼을 때). 살아 있는 내 더미인지 다시 본다
                if s.f_alive[j] and s.f_kind[j] == KIND_PILE and s.f_owner[j] == oid and s.f_holder[j] < 0:
                    ddx = _wdiff(s.f_ax[j] - xi, w)
                    ddy = _wdiff(s.f_ay[j] - yi, hgt)
                    if ddx * ddx + ddy * ddy <= reach2:
                        s.f_energy[j] += kept
                        s.pile_tot[PT_DEPOSITED] += kept
                        return
                j = s.pile_next[j]
    # 새 더미
    seed = ip[Q_SEED]
    serial = int(s.pile_tot[PT_SERIAL])
    s.pile_tot[PT_SERIAL] += 1.0
    px = xi
    py = yi
    if int(pp[PP_ARM]) == ARM_MOVE:
        px = u01(seed, S_PILE, serial, 0) * w
        py = u01(seed, S_PILE, serial, 1) * hgt
    tag = oid
    if pp[PP_RANDOM_OWNER] != 0.0:
        na = int(s.counters[C_NALIVE])
        if na > 1:
            r = int(u01(seed, S_PILE, serial, 2) * na)
            jj = _nth_alive(s, r)
            if jj == i:
                jj = _nth_alive(s, (r + 1) % na)
            tag = s.ids[jj]
    field_cap = ip[Q_FIELD_CAP]
    # 사체와 같은 길: 들판 알만 세는 세계에서는 저장 칸에 자리가 있어야 남는다. 못 놓으면 L_LOST
    if (field_cap == 0 or store_room(s, field_cap)) and _place_food(s, px, py, kept, KIND_PILE, t, field_cap):
        j = s.counters[C_FOOD_CURSOR] - 1
        s.f_owner[j] = oid
        s.f_otag[j] = tag
        s.f_ax[j] = xi
        s.f_ay[j] = yi
        c = cy * gw + cx
        s.pile_next[j] = s.pile_head[c]
        s.pile_head[c] = j
        s.pile_tot[PT_DEPOSITED] += kept
    else:
        s.ledger[L_LOST] += kept
        s.pile_tot[PT_FAILED] += kept


@njit(cache=True)
def pile_deposit(t, s, fp, ip):
    """stages.after_move 바로 뒤: 쌓기 출력이 0보다 큰 개체가 에너지를 내놓는다(거름 쌓기와 같은 문턱 · 같은 순서).
    내놓은 amt는 개체에게서 빠지고, 쌓다 잃는 몫(pile_loss)은 L_LOST, 나머지는 더미(또는 scatter 팔의 쌓인 몫)로 간다."""
    pp = s.pile_p
    arm = int(pp[PP_ARM])
    n = s.x.shape[0]
    for i in range(n):
        if not s.alive[i]:
            continue
        dep = float(s.act[i, ACT_DEPOSIT])
        if dep <= 0.0 or s.energy[i] <= pp[PP_GIVE_MIN]:
            continue
        amt = pp[PP_RATE] * dep
        kept = amt * (1.0 - pp[PP_LOSS])
        s.energy[i] -= amt
        s.ledger[L_LOST] += amt - kept
        if kept <= 0.0:
            continue
        if arm == ARM_SCATTER:
            s.pile_tot[PT_BUF] += kept
            s.pile_tot[PT_DEPOSITED] += kept
            _scatter_flush(t, s, fp, ip)
        else:
            _into_pile(t, s, fp, ip, i, kept)


def pile_off(s) -> None:
    """더미 장치를 끌 때(World.set_config): 남은 더미는 사체로 바꾸고(에너지는 그대로 세계 안), 흩어 돌려줄 쌓인 몫은 L_LOST로 보낸다."""
    m = s.f_alive & (s.f_kind == KIND_PILE)
    s.f_kind[m] = KIND_CORPSE
    s.f_owner[m] = -1
    s.f_otag[m] = -1
    s.f_ax[m] = 0.0
    s.f_ay[m] = 0.0
    s.ledger[L_LOST] += s.pile_tot[PT_BUF]
    s.pile_tot[PT_BUF] = 0.0


def pile_stats(s) -> dict:
    """더미 통계. 통계 칸 넷은 deposited · owner_ate · other_ate · rot(에너지 양, 누계 — 이어 읽어도 이어진다).
    잔여 칸: in_piles(지금 더미에 든 양) · buffer(scatter 팔의 쌓인 몫) · failed(자리가 없어 잃은 양, 장부 L_LOST) ·
    other = deposited − owner_ate − other_ate − rot − in_piles − buffer(밀려나거나 재난으로 사라진 더미의 몫 — 보통 0)."""
    t = s.pile_tot
    m = s.f_alive & (s.f_kind == KIND_PILE)
    in_piles = float(s.f_energy[m].sum())
    out = {
        "deposited": float(t[PT_DEPOSITED]), "owner_ate": float(t[PT_OWNER_ATE]), "other_ate": float(t[PT_OTHER_ATE]),
        "rot": float(t[PT_ROT]), "failed": float(t[PT_FAILED]), "buffer": float(t[PT_BUF]),
        "in_piles": in_piles, "n_piles": int(m.sum()),
    }
    out["other"] = out["deposited"] - out["owner_ate"] - out["other_ate"] - out["rot"] - in_piles - out["buffer"]
    return out
