"""상구로 가는 방위 자극(brain2_sc_sound · brain2_sc_hit_out): 소리의 방위와 시야 밖에서 맞은 쪽.

파생 배열 snd_in (n, S + 4) = [시야 안 소리 S칸 | 시야 밖 소리 왼 · 오른 | 시야 밖 맞음 왼 · 오른] — brain2_pre 앞에 스텝마다 다시 쓴다.
소리는 "새로 커진 몫"만이다: 내는 쪽의 앞 크기를 저장해(say_prev) 늘 나는 소리는 안 들린다(듣는 이가 돌아도 가짜 새 소리가 안 생긴다).
크기 = max(|신호| 평균, 낱말을 냈으면 1). 아픔 소리(body_pain_cry)는 갑작스러운 한 번짜리라 앞 크기에 가려지지 않는다(늘 1).
듣는 쪽 값 = 새 몫 × (1 − 거리 ÷ 반경)의 칸마다 가장 큰 것. 왼쪽 = 방위 각 + (visionmap.sec_bin: 번호가 각과 함께 커진다).
난수는 새로 안 쓴다(아픔 소리의 동전은 body_inherit와 같은 해시를 다시 셈한다). 에너지는 안 만든다.
"""
import math

import numpy as np
from numba import njit, prange

from .body import BP_CRY_P, BP_CRY_RANGE
from .brain2 import K_LANG_S, LS_SAID
from .kernels import P_FOV, P_FOVEA, P_H, P_INV_CELL, P_W, Q_GH, Q_GW, Q_SECTORS, Q_SEED, _wdiff
from .rng import S_BODY_CRY, u01
from .visionmap import sec_bin


@njit(cache=True)
def _emit(step, seed, alive, ids, sig, said, lost, say_prev, hear, cry_p, cry_range, new, rad):
    """내는 쪽: 이번에 새로 커진 몫 new와 들리는 반경 rad를 적고 say_prev를 지금 크기로 덮는다(sig · said · lost는 앞 스텝의 것)."""
    top = 0.0
    for j in range(alive.shape[0]):
        new[j] = 0.0
        rad[j] = hear
        if not alive[j]:
            continue
        loud = 0.5 * (abs(float(sig[j, 0])) + abs(float(sig[j, 1])))
        if said[j] > 0.0 and loud < 1.0:
            loud = 1.0
        loud = float(np.float32(loud))   # say_prev(float32)와 같은 정밀도로 — 안 그러면 JIT를 끈 때 늘 나는 소리가 1e-8짜리 새 소리로 샌다
        up = loud - float(say_prev[j])
        say_prev[j] = loud
        if up > 0.0:
            new[j] = up
        if cry_p > 0.0 and lost[j] > 0.0 and u01(seed, S_BODY_CRY, step - 1, ids[j]) < cry_p:
            new[j] = 1.0
            rad[j] = cry_range
        if new[j] > 0.0 and rad[j] > top:
            top = rad[j]
    return top


@njit(cache=True, parallel=True)
def _listen_par(alive, x, y, heading, new, rad, a_start, a_items, gw, gh, w, hgt, inv_cell, reach, half, nsec, fovea, snd):
    """듣는 쪽(병렬 — 배열을 직접 받고 제 줄만 쓴다): 방위 칸마다 가장 큰 새 소리. 시야 밖은 왼(nsec) · 오른(nsec + 1)."""
    for i in prange(alive.shape[0]):
        if not alive[i]:
            continue
        cx = min(int(x[i] * inv_cell), gw - 1)
        cy = min(int(y[i] * inv_cell), gh - 1)
        for oy in range(-reach, reach + 1):
            yy = (cy + oy) % gh
            for ox in range(-reach, reach + 1):
                c = yy * gw + (cx + ox) % gw
                for p in range(a_start[c], a_start[c + 1]):
                    j = a_items[p]
                    if j == i or new[j] <= 0.0:
                        continue
                    dx = _wdiff(x[j] - x[i], w)
                    dy = _wdiff(y[j] - y[i], hgt)
                    d2 = dx * dx + dy * dy
                    r = rad[j]
                    if d2 <= 0.0 or d2 >= r * r:
                        continue
                    v = new[j] * (1.0 - math.sqrt(d2) / r)
                    th = math.atan2(dy, dx) - heading[i]
                    th -= 2.0 * math.pi * math.floor((th + math.pi) / (2.0 * math.pi))
                    if th < -half or th > half:
                        q = nsec if th > 0.0 else nsec + 1
                    else:
                        q = min(max(sec_bin(th, half, 2.0 * half, nsec, fovea), 0), nsec - 1)
                    if v > snd[i, q]:
                        snd[i, q] = v


@njit(cache=True)
def _hit_out(alive, hit_in, ctc_bear, nsec, snd):
    """시야 밖에서 맞았으면 맞은 쪽(왼 · 오른)에 1. 방위가 없는 맞음은 넘어간다."""
    for i in range(alive.shape[0]):
        if not alive[i] or not hit_in[i, nsec] > 0.0:
            continue
        cs, sn = ctc_bear[i, 2], ctc_bear[i, 3]
        if cs != 0.0 or sn != 0.0:
            snd[i, nsec + (2 if sn >= 0.0 else 3)] = 1.0


@njit(cache=True)
def _hold(alive, hit_in, ctc_bear, pain_new, heading, see_c, hold, held, nsec, half, fovea, near, steps):
    """남은 아픔(brain2_hit_hold): 시야 밖에서 새로 맞으면 맞은 쪽(세계 각)과 아픔을 적는다. 뒤 스텝에 그 쪽이 시야 안이고 그 칸에 누가 보이면
    held에 [아픔, 칸]을 한 번 내고 지운다. 시야 안에서 새로 맞으면 옛 길이 바로 묶으므로 남은 것을 버린다."""
    two_pi = 2.0 * math.pi
    for i in range(alive.shape[0]):
        held[i, 0] = 0.0
        held[i, 1] = 0.0
        if not alive[i]:
            continue
        if pain_new[i, 0] > 0.0:
            hold[i, 0] = 0.0
            cs, sn = ctc_bear[i, 2], ctc_bear[i, 3]
            if hit_in[i, nsec] > 0.0 and (cs != 0.0 or sn != 0.0):
                hold[i, 0] = steps
                hold[i, 1] = (heading[i] + math.atan2(sn, cs)) % two_pi
                hold[i, 2] = pain_new[i, 0]
            continue
        if not hold[i, 0] > 0.0:
            continue
        hold[i, 0] -= 1.0
        th = hold[i, 1] - heading[i]
        th -= two_pi * math.floor((th + math.pi) / two_pi)
        if -half <= th <= half:
            q = min(max(sec_bin(th, half, 2.0 * half, nsec, fovea), 0), nsec - 1)
            if see_c[i, q] > near:
                held[i, 0] = hold[i, 2]
                held[i, 1] = q
                hold[i, 0] = 0.0


def sense_pass(step: int, s, fp, ip, cfg) -> None:
    """감각 뒤 · brain2_pre 앞(격자는 이 스텝 맨 앞에 지은 것). 두 스위치 가운데 켜진 몫만 snd_in에 쓴다."""
    snd = s.snd_in
    snd[...] = 0.0
    nsec = int(ip[Q_SECTORS])
    if cfg.brain2_sc_sound:
        n = s.alive.shape[0]
        said = np.ascontiguousarray(s.b2[:, int(s.b2_l[K_LANG_S]) + LS_SAID]) if cfg.brain2_lang else np.zeros(n, dtype=s.b2.dtype)
        new, rad = np.empty(n), np.empty(n)
        top = _emit(step, ip[Q_SEED], s.alive, s.ids, s.sig, said, s.lost, s.say_prev, float(cfg.hear_range),
                    float(s.body_p[BP_CRY_P]), float(s.body_p[BP_CRY_RANGE]), new, rad)
        if top > 0.0:
            inv = float(fp[P_INV_CELL])
            _listen_par(s.alive, s.x, s.y, s.heading, new, rad, s.a_start, s.a_items, int(ip[Q_GW]), int(ip[Q_GH]), float(fp[P_W]),
                        float(fp[P_H]), inv, int(math.ceil(top * inv)), 0.5 * float(fp[P_FOV]), nsec, float(fp[P_FOVEA]), snd)
    if cfg.brain2_sc_hit_out:
        _hit_out(s.alive, s.hit_in, s.ctc_bear, nsec, snd)
    if cfg.brain2_hit_hold > 0:
        _hold(s.alive, s.hit_in, s.ctc_bear, s.pain_new, s.heading, s.see_c, s.hit_hold, s.held_in, nsec, 0.5 * float(fp[P_FOV]),
              float(fp[P_FOVEA]), float(cfg.brain2_amyg_near), float(cfg.brain2_hit_hold))
