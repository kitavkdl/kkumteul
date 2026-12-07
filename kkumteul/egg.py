"""알 단속(egg policing): 벌이 번식에 닿는 세계. 몫을 어긴 개체(많이 낳은 어미)의 알을 남이 골라 먹는 규칙이 스스로 서는지 본다.

켜기: Config.egg_steps = N > 0(기본 0 = 끔 — 옛 동작과 비트까지 같다). 숫자는 임시 결정이다.

- 알: 자연 출생(process_births)한 새끼는 곧바로 움직이지 않고 알로 N스텝 지낸다. 재주입 · 대조(passive) · 처음 무리는 알을 안 거친다.
  알은 개체 칸을 그대로 쓰되 alive = False · egg_t = 남은 스텝(> 0)으로 둔다 — 그래서 감각 · 뇌 · 행동 · 이동 · 충돌 · 먹기 · 대사 · 나이 먹기 ·
  늙어 죽음을 도는 모든 커널이 알을 저절로 건너뛴다(알은 감각 · 행동이 없고 늙지 않으며 에너지를 안 쓴다). 빈 칸을 찾는 곳(출생 · 재주입 ·
  대조 · 주입 · 이주)은 egg_t > 0인 칸을 빈 칸으로 안 본다. 살아 있는 수(C_NALIVE)에는 안 센다.
- 자리: 낳은 자리 그대로(어미 곁, 어미 중심에서 2 × agent_radius). 가장 가까운 덤불 곁으로 옮기는 쪽보다 가볍다 — 출생 자리 셈 · 난수를
  안 건드리고, 어미가 덤불 곁에서 낳으면 알도 그 덤불 곁이다(덤불 골짜기에서는 대개 그렇다).
- 에너지: 어미가 새끼에게 주던 몫(child_frac)이 그대로 알에 든다. 알로 있는 동안 늘지도 줄지도 않는다. 장부 점검(World.energy_balance)은 알의 에너지를
  세계 안의 에너지로 센다.
- 깨기: N스텝 뒤(낳은 스텝 끝에서 N번째 스텝 끝) alive = True가 되어 보통 개체로 산다. 몸 · 뇌의 처음 상태는 낳은 스텝 끝(body_inherit ·
  brain2_inherit)에 이미 정해졌다. birth_step은 낳은 스텝 그대로, 나이(age)는 0에서 센다.
- 먹기(치기 경로): 이번 스텝에 치기 출력(act[ACT_ATTACK] > 0 — 몸 2.0이면 때리는 근육의 힘)을 낸 깨어 있는 개체가 닿는 거리
  (2 × agent_radius + 0.5 — 공격 · 건네기와 같다) 안의 가장 가까운 알 하나를 먹는다. 알은 죽고 그 에너지가 통째로 먹은 개체로 옮겨진다
  (손실 없음 · 새로 생기지 않음 — 장부 칸이 없다). 치기 비용은 stages.attack이 이미 냈다(빗나가도 든다). 같은 스텝에 개체도 맞혔으면 둘 다 일어난다.
  보통 먹기(턱이 열리면 곁의 것을 저절로 먹음)를 안 쓴 까닭: 그러면 어미가 낳자마자 곁의 제 알을 먹고, 고르는 결정이 없다.
  차례는 스텝마다 바뀐다(rng.S_EGG 해시 — 상태 없는 함수라 다른 난수 흐름을 안 건드린다). 한 개체는 한 스텝에 알 하나까지.
- 보이는 꼴(몸 쪽 감각 body_sig · body_face가 켜져 있어야 한다 — 설정 검사가 요구한다): 알은 몸 시야(body._body_see_par)에 개체로 맺힌다
  (World.step이 알이 있을 때만 그 감각 앞에 알을 넣은 격자를 짓고 뒤에 되돌린다). 알의 표정 칸은 EGG_FACE(세 칸 모두 −1 — 산 개체의 표정은
  0 이상이라 겹치지 않는다)로 "알"임을 알리고, 서명 칸에는 **어미의 서명**이 보인다(누가 낳은 알인지 — 단속의 재료). 알 자신의 드러난 서명은
  egg_sig에 맡겨 두었다가 깰 때 되돌린다. 옛 개체 시야 칸(kernels.sense의 obs)에는 알이 안 보인다.
- 무리 몫: 알에서 깬 새끼는 낳은 자리(대개 어미가 뜯던 덤불 곁)에서 자라 그 덤불을 뜯는다. 덤불은 곁의 자격자가 나눠 뜯으므로(두 열쇠 · 나눔 꼴은
  bush_bite / n) 남의 알이 깨면 제 새끼의 몫이 준다 — 압력은 실제로 있지만 깬 뒤에야 닿는다(알 자체는 안 먹는다). 몫을 알 수로 나누는 따로 장치는 안 넣었다.
- 운석(strike)은 알을 안 건드린다(살아 있는 개체만 친다).
- 사건 기록(World.eggs → events/eggs_*.bin, world.EGG_DTYPE): 알이 먹힐 때마다 스텝 · 먹은 개체 id · 알 id · 어미 id · 먹은 개체와 어미의 유전 거리
  (색 유전자 거리 ÷ √3 — 혈연 알아보기 · 규범 계수기가 쓰는 닮음 = 1 − 이 값. 어미가 죽었으면 −1) · 먹은 개체와 알의 유전 거리 · 알에 가장 가까운
  덤불 번호(덤불이 없으면 −1) · 그 덤불까지 거리 · 그 어미가 그 덤불 곁에 낳아 아직 남은 알 수(이 알 포함 — 최근 N스텝 안에 낳은 몫) · 그 덤불 곁 알 총수 ·
  먹은 개체가 그 덤불 곁에 낳아 남은 알 수 · 어미의 자식 수(n_off, 어미가 죽었으면 −1) · 알의 에너지. "덤불 곁"은 가장 가까운 덤불로 가른다(거리 칸으로
  걸러 읽는다). 수는 이번 스텝에 먹히기 전의 알로 센다.
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit

from .config import ACT_ATTACK
from .kernels import (BIRTH_NATURAL, C_NALIVE, DEATH_EGG, EG_E_EATEN, EG_E_LAID, EG_EATEN, EG_FREED, EG_HATCHED, EG_LAID,
                      KIND_BUSH, P_A_RAD, P_H, P_W, Q_SEED, _wdiff)
from .rng import S_EGG, u01

EGG_FACE = -1.0      # 알의 표정 칸 값(세 칸 모두). 산 개체의 표정은 0 이상이다

# 사건 긁개(World.egg_buf, float64) 칸. World가 EGG_DTYPE으로 옮긴다
(EV_STEP, EV_EATER, EV_EGG, EV_MOM, EV_GD_MOM, EV_GD_EGG, EV_BUSH, EV_D_BUSH, EV_N_MOM_BUSH, EV_N_BUSH, EV_N_EATER_BUSH,
 EV_MOM_OFF, EV_E, N_EV) = range(14)


@njit(cache=True, inline="always")
def _gdist(color, i, j):
    """색 유전자 거리 ÷ √3(0 = 같음 · 1 = 가장 멂). stages._color_sim의 1 − 닮음과 같은 값."""
    dc = 0.0
    for c3 in range(3):
        t = color[i, c3] - color[j, c3]
        dc += t * t
    return math.sqrt(dc) / 1.7320508075688772


@njit(cache=True)
def _hatch(s, j):
    s.alive[j] = True
    s.counters[C_NALIVE] += 1
    s.egg_t[j] = 0
    for d in range(s.bsig.shape[1]):
        s.bsig[j, d] = s.egg_sig[j, d]
        s.egg_sig[j, d] = 0.0
    for d in range(s.face.shape[1]):
        s.face[j, d] = 0.0


@njit(cache=True)
def egg_tick(step, s, nb, n_steps):
    """스텝 끝(body_inherit · brain2_inherit 뒤): 알마다 남은 스텝을 하나 줄이고 0이 되면 깨운다. 그다음 이번 스텝의 자연 출생(bbuf[:nb])을 알로 바꾼다."""
    n = s.x.shape[0]
    for j in range(n):
        if s.egg_t[j] > 0 and not s.alive[j]:
            s.egg_t[j] -= 1
            if s.egg_t[j] <= 0:
                _hatch(s, j)
                s.egg_tot[EG_HATCHED] += 1.0
    if n_steps <= 0:
        return
    for r in range(nb):
        if s.bbuf[r, 5] != BIRTH_NATURAL:
            continue
        cid = s.bbuf[r, 0]
        mom = s.bbuf[r, 1]
        j = -1
        m = -1
        for q in range(n):
            if s.alive[q]:
                if s.ids[q] == cid:
                    j = q
                elif s.ids[q] == mom:
                    m = q
        if j < 0:
            continue
        for d in range(s.bsig.shape[1]):
            s.egg_sig[j, d] = s.bsig[j, d]
            s.bsig[j, d] = s.bsig[m, d] if m >= 0 else 0.0
        for d in range(s.face.shape[1]):
            s.face[j, d] = EGG_FACE
        s.alive[j] = False
        s.counters[C_NALIVE] -= 1
        s.egg_t[j] = n_steps
        s.egg_tot[EG_LAID] += 1.0
        s.egg_tot[EG_E_LAID] += s.energy[j]


@njit(cache=True)
def egg_hatch_all(s):
    """장치를 끌 때(World.set_config): 남은 알을 모두 곧바로 깨운다(에너지 그대로)."""
    for j in range(s.x.shape[0]):
        if s.egg_t[j] > 0 and not s.alive[j]:
            _hatch(s, j)
            s.egg_tot[EG_FREED] += 1.0


@njit(cache=True)
def egg_eat(step, s, fp, ip, ev):
    """치기 출력을 낸 깨어 있는 개체가 닿는 가장 가까운 알 하나를 먹는다. 먹힌 알은 사망 기록 긁개 dbuf[0:ne](사인 DEATH_EGG)와
    사건 긁개 ev[0:ne]에 적는다. ne를 돌려준다(World가 곧바로 옮긴다 — process_deaths가 같은 긁개를 0부터 다시 쓴다)."""
    n = s.x.shape[0]
    ne_all = 0
    for j in range(n):
        if s.egg_t[j] > 0 and not s.alive[j]:
            ne_all += 1
    if ne_all == 0:
        return 0
    eggs = np.empty(ne_all, dtype=np.int64)
    c = 0
    for j in range(n):
        if s.egg_t[j] > 0 and not s.alive[j]:
            eggs[c] = j
            c += 1
    w = fp[P_W]
    hgt = fp[P_H]
    reach = 2.0 * fp[P_A_RAD] + 0.5
    reach2 = reach * reach
    taken = np.full(ne_all, -1, dtype=np.int64)     # 알마다 먹은 개체 칸
    start = int(u01(ip[Q_SEED], S_EGG, step, 0) * n)
    ne = 0
    for q in range(n):
        i = start + q
        if i >= n:
            i -= n
        if not s.alive[i] or s.asleep[i] > 0.0 or s.act[i, ACT_ATTACK] <= 0.0 or s.bite_stun[i] != 0:     # bite_stun = hit_stops_eat
            continue
        best = -1
        bd = reach2
        for r in range(ne_all):
            if taken[r] >= 0:
                continue
            e = eggs[r]
            ddx = _wdiff(s.x[e] - s.x[i], w)
            ddy = _wdiff(s.y[e] - s.y[i], hgt)
            d2 = ddx * ddx + ddy * ddy
            if d2 <= bd and (best < 0 or d2 < bd):
                bd = d2
                best = r
        if best >= 0:
            taken[best] = i
            ne += 1
    if ne == 0:
        return 0
    # 덤불 자리(먹힘이 있을 때만): 덤불 칸을 한 번 훑어 번호 · 자리를 모은다
    nf = s.fx.shape[0]
    nbush = 0
    for j in range(nf):
        if s.f_alive[j] and s.f_kind[j] == KIND_BUSH:
            nbush += 1
    bk = np.empty(nbush, dtype=np.int64)
    bx = np.empty(nbush, dtype=np.float64)
    by = np.empty(nbush, dtype=np.float64)
    c = 0
    for j in range(nf):
        if s.f_alive[j] and s.f_kind[j] == KIND_BUSH:
            bk[c] = s.f_owner[j]
            bx[c] = s.fx[j]
            by[c] = s.fy[j]
            c += 1
    ebush = np.full(ne_all, -1, dtype=np.int64)     # 알마다 가장 가까운 덤불 번호(같은 거리면 앞 칸)
    edist = np.full(ne_all, -1.0, dtype=np.float64)
    for r in range(ne_all):
        e = eggs[r]
        b = -1
        bd2 = 0.0
        for u in range(nbush):
            ddx = _wdiff(bx[u] - s.x[e], w)
            ddy = _wdiff(by[u] - s.y[e], hgt)
            d2 = ddx * ddx + ddy * ddy
            if b < 0 or d2 < bd2:
                b = u
                bd2 = d2
        if b >= 0:
            ebush[r] = bk[b]
            edist[r] = math.sqrt(bd2)
    k = 0
    for r in range(ne_all):
        i = taken[r]
        if i < 0:
            continue
        e = eggs[r]
        mom = s.parent[e]
        m = -1
        for q in range(n):
            if s.alive[q] and s.ids[q] == mom:
                m = q
                break
        n_mom = 0
        n_bush = 0
        n_eater = 0
        if ebush[r] >= 0:
            for u in range(ne_all):
                if ebush[u] == ebush[r]:
                    n_bush += 1
                    if s.parent[eggs[u]] == mom:
                        n_mom += 1
                    if s.parent[eggs[u]] == s.ids[i]:
                        n_eater += 1
        amt = s.energy[e]
        ev[k, EV_STEP] = step
        ev[k, EV_EATER] = s.ids[i]
        ev[k, EV_EGG] = s.ids[e]
        ev[k, EV_MOM] = mom
        ev[k, EV_GD_MOM] = _gdist(s.color, i, m) if m >= 0 else -1.0
        ev[k, EV_GD_EGG] = _gdist(s.color, i, e)
        ev[k, EV_BUSH] = ebush[r]
        ev[k, EV_D_BUSH] = edist[r]
        ev[k, EV_N_MOM_BUSH] = n_mom
        ev[k, EV_N_BUSH] = n_bush
        ev[k, EV_N_EATER_BUSH] = n_eater
        ev[k, EV_MOM_OFF] = s.n_off[m] if m >= 0 else -1
        ev[k, EV_E] = amt
        # 옮기기: 알의 에너지가 통째로 먹은 개체로(장부 칸 없음). 먹었음 감각 · 먹은 양에도 든다(덤불 뜯기와 같다)
        s.energy[i] += amt
        s.eaten[i] += amt
        s.ate[i] = 1.0
        s.energy[e] = 0.0
        s.egg_t[e] = 0
        for d in range(s.egg_sig.shape[1]):
            s.egg_sig[e, d] = 0.0
        s.dbuf[k, 0] = s.ids[e]
        s.dbuf[k, 1] = step
        s.dbuf[k, 2] = DEATH_EGG
        s.dbuf[k, 3] = 0
        s.dbuf[k, 4] = 0
        s.dbuf[k, 5] = s.gen[e]
        s.dbuf[k, 6] = s.n_hidden[e]
        s.dbuf_f[k] = 0.0
        s.egg_tot[EG_EATEN] += 1.0
        s.egg_tot[EG_E_EATEN] += amt
        k += 1
    return k


def egg_mask(s) -> np.ndarray:
    """지금 알인 칸(bool)."""
    return (s.egg_t > 0) & ~s.alive


def egg_stats(s) -> dict:
    """알 통계: now(지금 알 수) · e_now(지금 알에 든 에너지) · laid · eaten · hatched(누계) · freed(장치를 끌 때 곧바로 깨운 수) ·
    e_laid · e_eaten(알에 든 · 먹힌 에너지 누계). 항등식: laid − eaten − hatched − freed = now(장치를 켠 판 안에서)."""
    m = egg_mask(s)
    t = s.egg_tot
    return {"now": int(m.sum()), "e_now": float(s.energy[m].sum()), "laid": int(t[EG_LAID]), "eaten": int(t[EG_EATEN]),
            "hatched": int(t[EG_HATCHED]), "freed": int(t[EG_FREED]), "e_laid": float(t[EG_E_LAID]), "e_eaten": float(t[EG_E_EATEN])}
