"""시야각을 방위 칸으로 가르는 식 한 곳(눈 · 닿음 방위 · 규범 시야 · 떠올림 · 편도체 표가 같이 쓴다).

`vision_fovea`(rad)가 0이면 옛 식 그대로다 — 시야각을 같은 폭의 칸으로 가른다(비트까지 같다).
0보다 크면 사람 눈처럼 가운데 칸은 좁고 가장자리 칸은 넓다: 칸 좌표 u = sign(a) · log(1 + |a|/E2) / log(1 + half/E2)
(a = 정면에서 잰 각 · E2 = `vision_fovea` · u는 −1 ~ 1)를 같은 폭으로 가른다. 겉질 확대가 이심각에 반비례하고
(M ∝ 1/(E + E2)) 주변시에서 따로 알아보는 간격이 이심각에 비례해 넓어지는 것(붐빔)을 본뜬 꼴이다.
칸 수는 그대로라 배열 모양이 안 바뀐다. 난수를 쓰지 않는다.
"""
from __future__ import annotations

import math

from numba import njit


@njit(cache=True, inline="always")
def sec_bin(a, half, fov, nsec, fovea):
    """각 a(정면 0 · 왼쪽 +)가 드는 칸 번호. 자르지 않은 값이다(시야 밖이면 0보다 작거나 nsec 이상 — 부르는 쪽이 자른다)."""
    if fovea <= 0.0:
        return int(math.floor((a + half) / fov * nsec))
    u = math.log1p(abs(a) / fovea) / math.log1p(half / fovea)
    if a < 0.0:
        u = -u
    return int(math.floor((u + 1.0) * 0.5 * nsec))


@njit(cache=True, inline="always")
def sec_center(k, half, nsec, fovea):
    """k번 칸의 가운데 각(rad). fovea > 0이면 칸 좌표의 가운데를 각으로 되돌린 값이다."""
    if fovea <= 0.0:
        return -half + (k + 0.5) * 2.0 * half / nsec
    u = -1.0 + (k + 0.5) * 2.0 / nsec
    e = fovea * math.expm1(abs(u) * math.log1p(half / fovea))
    if u < 0.0:
        return -e
    return e


@njit(cache=True, inline="always")
def mid_center(half, nsec, fovea):
    """가운데 칸(nsec ÷ 2)의 한가운데 각 — 향하기 반사가 대상을 이 각에 오게 돌린다(칸 경계에 걸리지 않게)."""
    if fovea <= 0.0:
        return half / nsec
    return sec_center(nsec // 2, half, nsec, fovea)
