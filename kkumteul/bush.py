"""붙박이 열매 덤불: 생물이 쌓지 않아도 세계가 "지킬 것"(오래 남고 막을 수 있는 고정 자원 터)을 준다. 읽는 법 docs/bush.md.

- 덤불은 먹이 칸 하나(KIND_BUSH)다. 자리는 씨앗이 정하고(bush_xy) 판 내내 안 바뀐다. 칸은 절대 사라지지 않는다:
  통째로 먹히지 않고(kernels.eat가 건너뛴다), 안 썩고(spoil_food가 건너뛴다), 들 수 없고(carry가 건너뛴다),
  먹이 상한 · 가장 오래된 것 밀어내기에 안 걸리고, 운석(strike)에도 칸은 남는다(든 양만 0으로, 장부 L_LOST). f_energy가 지금 든 양이다.
  덤불이 몇 번째 k인지는 먹이 칸의 f_owner(더미 전용 칸을 빌린다)에 적는다.
- 다시 자람(bush_pass, 스텝 앞 · spawn_food 앞): 덤불마다 bush_regrow가 들어온다. bush_cap을 넘는 몫은 흩어진 보통 먹이의 유입 예산
  (budget[0])으로 넘긴다 — 그래서 이 장치가 세계에 넣는 총에너지는 스텝마다 늘 bush_n × bush_regrow다. 덤불에 들어가는 몫은 세계에
  들어오는 순간 L_SPAWN에 적는다(보통 먹이 유입과 같은 뜻). 넘긴 몫은 나중에 spawn_food가 먹이로 놓을 때 L_SPAWN에 적힌다.
  스텝 앞에서 "덤불 칸이 bush_n개보다 적으면 빠진 k를 든 양 0으로 놓는다"로 지어, 새 세계에서도 옛(꺼진) 체크포인트에서 켜 갈라 돌릴 때도 된다.
- 뜯기(bush_eat, kernels.eat 바로 뒤): 덤불 중심에서 bush_reach 안에 있고 · 살아 있고 · 깨어 있고 · 에너지가 e_max 아래이고 · 턱 문이 열린
  개체가 n마리면 각자 min(bush_bite, 든 양) / n까지만 뜯는다(몸의 남은 자리 e_max − energy까지). 뜯은 것은 개체 쪽에서 보통 먹기와 똑같이
  적힌다(먹은 양 · 먹은 알 수 · 맛 기억 · 끼니 기록 · 먹었음 감각).
- 저마다 뜯기(bush_pick > 0 · bush_single · 두 열쇠와 함께 못 켠다): 위의 "/ n" 대신 각자 bush_pick × 몸 크기 곱(자람이 꺼져 있으면 1)까지 뜯는다
  (몸의 남은 자리까지). 합이 든 양을 넘으면 그 스텝에는 원하는 양에 비례해 나눈다(칸 번호와 무관). 먼저 온 개체 · 오래 있는 개체가 더 먹는 것은
  시간에서만 생긴다. 사람 기준 어른 값 ≈ 0.032(임시 결정): 하드자의 열매 채집 터 안 빠르기 약 1,000 ~ 2,700 kcal/시(Blurton Jones · Hawkes · 검색 요약으로만 확인 · 원문 미확인) 가운데
  2,000 × 하루 채집 4시간(가정) ÷ 하루 기초대사 1,400 kcal(가정) ≈ 기초대사의 5.7배 × (basal_cost + brain_cost ≈ 0.0056). 범위는 약 0.008 ~ 0.1.
  장이 이어 흡수하는 상한(기초대사 2.5배 · Thurber 2019 ≈ 0.014)은 뜯는 빠르기가 아니라 참고로만 둔다. 흩어진 보통 먹이 · 사체에는 상한이 없다.
- 한 마리만 뜯기(bush_single): 덤불 칸의 f_otag에 차지한 개체(주인)의 id를 적는다(−1 = 없음). 주인이 뜯을 수 있는 동안은 주인만 뜯는다
  (min(bush_bite, 든 양)을 통째로). 주인이 못 뜯게 되면(자거나 · 떠나거나 · 배부르거나 · 턱을 닫거나 · 죽거나) 뜯을 수 있는 개체 가운데 중심에 가장
  가까운 개체가 새 주인이 된다. 스텝 앞(bush_pass)에서 주인의 닿음 감각이 맞음(TOUCH_HIT — 지난 스텝의 공격)이면 자리를 잃고 그 스텝에는
  그 덤불을 못 뜯는다(f_ax = 막힌 개체의 id · f_ay = 막힌 스텝 + 1). 덤불이 주는 총량은 나눠 뜯기와 같다. 난수를 안 쓴다.
- 오래 지킬수록 자리값(bush_tenure_steps > 0 · bush_single과 함께): 덤불에 다시 자라는 양이 주인이 이어 지킨 스텝 수에 따라
  bush_regrow × bush_tenure_lo(주인 없음 · 갓 차지함)에서 bush_regrow(bush_tenure_steps를 채움)까지 곧게 오른다. 주인이 바뀌면 처음부터.
  덜 들어간 몫은 상한을 넘은 몫과 같은 길(흩어진 보통 먹이 유입)로 가므로 세계에 들어오는 총에너지는 그대로다. 주인이 된 스텝은 덤불 칸의 f_born에 적는다.
- 공유지(bush_commons_knee > 0): 덤불에 다시 자라는 양이 그 덤불에 남은 양에 따라 bush_regrow × bush_commons_lo(바닥남)에서
  bush_regrow(남은 양 ≥ bush_commons_knee)까지 곧게 오른다 — 바닥까지 뜯으면 덜 자란다. 덜 들어간 몫은 흩어진 보통 먹이 유입으로(총에너지 같음).
  bush_single 없이도 되고, 자리값과 함께 켜면 두 배수를 곱한다.
- 덤불 돌림(bush_rotate > 0): bush_rotate 스텝을 한 마디로 치고, 마디마다 덤불 bush_n곳 가운데 bush_rotate_open곳만 "열려" 다시 자람이 들어간다.
  닫힌 덤불은 그 마디 동안 다시 자람이 0이다(이미 든 양은 그대로 두고 뜯을 수 있다). 안 들어간 몫은 상한 · 자리값 · 공유지로 덜 들어간 몫과 같은 길
  (흩어진 보통 먹이 유입)로 가므로 세계에 들어오는 총에너지는 그대로다. 열릴 덤불은 (seed, 마디 번호 = step // bush_rotate)만으로 정해진다:
  덤불마다 해시 rng.hash_u64(seed, S_BUSH_ROT, 마디, k)를 내어 작은 쪽부터 bush_rotate_open곳. 상태가 없고 엔진 난수 흐름을 안 쓰므로 체크포인트에서
  이어 돌려도 같고 rng 호출 순서도 안 건드린다. 자리값 · 공유지와 같이 켜면 배수를 곱하는 꼴이다(열림은 0 또는 1배).
- 두 열쇠 덤불(bush_twokey_steps = W > 0): 덤불마다 이번 스텝을 포함한 W스텝 안에 뜯을 자격이 있던(_can_bite) 서로 다른 개체가 둘 이상 있었어야 열린다.
  열리면 이번 스텝의 자격자(=열쇠를 채운 개체)끼리만 나눠 뜯는다 — 곁에 있어도 자격이 없으면(배부름 · 잠 · 턱 닫힘 · 거리 밖) 못 받는다.
  bush_single이 같이 켜져 있어도 주인 규칙은 안 쓰고 나눔 꼴이다. 안 열리면 아무도 못 뜯고 든 양은 그대로다(장부 그대로).
  기록은 덤불 칸의 f_born · f_ax · f_ay 3칸(가장 최근 자격자 id · 그 스텝 + 0.25 표지 · 그 개체 아닌 개체의 마지막 자격 스텝)에 적고 먹이 칸 배열째 저장된다(이어 돌려도 이어진다).
  f_otag(주인 꼬리표)는 뇌 입력("내 것")이 읽으므로 안 쓴다. 통계 open2(열린 덤불-스텝) · tk_solo(한 마리뿐이라 못 연 덤불-스텝) · open_n(열린 덤불-스텝마다 연 개체 수의 합) ·
  quorum(평균 정족수). 난수를 안 쓴다. 자리값(bush_tenure_steps)과는 같이 못 쓴다.
  생물학 근거: 큰까마귀가 텃세 쌍이 지키는 사체에 무리를 불러 함께 밀어냄(Heinrich 1988) · 사슴 사냥처럼 둘이 협동해야 얻는 먹이.
- 짝 거절(bush_twokey_open · 두 열쇠와 함께만): 열쇠 자격이 "곁에 있음"이 아니라 '연다' 출력을 낸 개체다 — 뜯을 수 있고(_can_bite) 이번 스텝 쥐기 출력
  act[ACT_CARRY] > 0(쥐기 통로 CH_GRIP은 기저핵 문을 거치고, 근육이 켜져 있으면 쥐기 힘이 문턱 이상일 때만 0보다 크다). 상대는 안 고른다.
  기록 · 정족수 규칙은 두 열쇠 그대로(W스텝 안에 연 서로 다른 개체 둘)이고, 열리면 이번 스텝에 연 개체끼리만 뜯는다. 따라서 곁의 누군가가 특정 개체와
  함께 있을 때 안 열면(거절) 그 개체는 못 먹는다 — 값싼 벌(2자 따돌림)의 자리다.
  먼저 뜯는 쪽(bush_twokey_first): 둘 이상이 뜯으면 이번 스텝 쥐기 힘이 가장 센 개체(같으면 낮은 칸)가 min(bite, 든 양) × first를, 나머지가 남은 몫을
  똑같이 나눠 받는다(몸의 남은 자리에서 잘린 몫은 덤불에 남는다). first = 0.5면 옛 나눔(모두 똑같이)과 같다 — 어길 거리(더 세게 쥐어 더 가져감)를 만든다.
  통계 tk_near(곁 · 뜯을 수 있음 개체-스텝) · tk_opened(그 가운데 연 것) · open_frac · tk_none(아무도 안 열어 못 연 덤불-스텝) · open_share(정족수로 열린 몫
  = open2 ÷ (open2 + tk_solo + tk_none)) · first_n · first_amt · first_hit(먼저 뜯는 쪽이 최근에 남을 친 개체 — 침 흔적 ≥ 0.5 — 였던 수).
  생물학 근거: 청소놀래기 손님의 갈아타기 · 생물 시장의 짝 고르기, 사람 실험의 짝 바꾸기(Rand 2011 · Sasaki & Uchida 2013).
- 떨어진 여러 지역(bush_regions = K > 0): 덤불 k는 지역 k % K(지역 중심 = kernels.region_center — 세계를 고른 격자로 나눈 칸 가운데)의
  반지름 bush_region_r 원 안, (seed, k)만으로 정한 자리에 놓인다(S_BUSH의 b = 2 · 3 해시 — 상태 · 난수 흐름 없음). 지역 사이는 덤불이 없는 빈 땅이다.
  bush_region_food면 흩어진 보통 먹이(spawn_food)도 지역 안에서만 난다(지역 고르게 · 원 안 고르게). 옛 체크포인트에서 켜면(World.set_config)
  bush_relocate가 한 번, 덤불 칸을 새 자리로 옮기고 각 개체(알 포함)를 가장 가까운 덤불이 옮긴 만큼 같이 옮긴다(에너지는 안 건드린다).
  "옮겼음"은 덤불 칸의 자리 자체가 기록이다: 덤불이 이미 제자리에 있으면 아무것도 안 옮기므로 체크포인트를 다시 열어도 또 안 일어난다.
- 난수는 rng.S_BUSH(자리만, 상태 없이)만 쓴다. 스텝 중에는 난수를 안 부른다(덤불 돌림의 해시는 상태가 없는 함수다).

대조 팔(bush_arm): bush = 본 장치 / scatter = 덤불 칸을 안 놓고 bush_n × bush_regrow를 스텝마다 전부 흩어진 보통 먹이 유입으로 넣는다.
"""
from __future__ import annotations

import math

import numpy as np
from numba import njit

from .config import ACT_CARRY
from .kernels import (BSP_REG_FOOD, BSP_REG_K, BSP_REG_R, region_center, region_point, BP_JAW, BP_ON, BT_EATEN, BT_FIRST_AMT, BT_FIRST_HIT, BT_FIRST_N, BT_IN, BT_LOST, BT_OPEN2, BT_OPENN, BT_OVER, BT_SHARED,
                      BT_SLOTS, BT_SOLO, BT_TK_NEAR, BT_TK_NONE, BT_TK_OPENED, BT_TKSOLO, C_EATEN, C_FOOD_CURSOR,
                      KIND_BUSH, KIND_CORPSE, L_SPAWN, P_E_MAX, P_H, P_TASTE_RATE, P_W, Q_FIELD_CAP, Q_JUV_COUNT, Q_JUV_STEPS, Q_SEED,
                      Q_SOC, Q_TASTE_FIELD, Q_TASTE_GENE, Q_TASTE_IN0, TOUCH_HIT, _note_know, _place_food, _poison_slot, _wdiff, C_NFOOD)
from .human_body import size_mult as _hum_size
from .human_eat import nut_fill as _hum_nut_fill
from .rng import S_BUSH, S_BUSH_ROT, hash_u64, u01

ARMS = {"bush": 0, "scatter": 1}
ARM_BUSH, ARM_SCATTER = 0, 1

# 덤불 설정 묶음 bush_p(저장 안 하는 세계 배열) 칸. kernels의 P_* · Q_*, stages의 F_* · I_* 칸 수는 시험이 고정하므로 따로 둔다
(BP_ENABLED, BP_ARM, BP_N, BP_REGROW, BP_CAP, BP_REACH2, BP_BITE, BP_SINGLE, BP_TEN_T, BP_TEN_LO, BP_COM_KNEE, BP_COM_LO, BP_ROT, BP_ROT_OPEN, BP_TWOKEY,
 BP_TK_OPEN, BP_TK_FIRST) = range(17)
BP_REG_K, BP_REG_R, BP_REG_FOOD = BSP_REG_K, BSP_REG_R, BSP_REG_FOOD     # 지역 칸(spawn_food도 읽어 kernels에 둔다)
BP_PICK = BSP_REG_FOOD + 1     # 저마다 뜯기(bush_pick): 어른 한 마리의 스텝 상한(0 = 끔 — 곁의 n마리가 bush_bite / n씩)
N_BSP = 21


def pack_bush_params(cfg) -> np.ndarray:
    p = np.zeros(N_BSP, dtype=np.float64)
    p[BP_ENABLED] = 1.0 if cfg.bush_enabled else 0.0
    p[BP_ARM] = float(ARMS[cfg.bush_arm])
    p[BP_N] = float(cfg.bush_n)
    p[BP_REGROW] = cfg.bush_regrow
    p[BP_CAP] = cfg.bush_cap
    p[BP_REACH2] = cfg.bush_reach * cfg.bush_reach
    p[BP_BITE] = cfg.bush_bite
    p[BP_PICK] = cfg.bush_pick
    p[BP_TWOKEY] = float(cfg.bush_twokey_steps)
    p[BP_SINGLE] = 1.0 if (cfg.bush_single and cfg.bush_twokey_steps <= 0) else 0.0     # 두 열쇠가 켜지면 주인 규칙은 안 쓴다(나눔 꼴)
    p[BP_TEN_T] = float(cfg.bush_tenure_steps) if (cfg.bush_single and cfg.bush_twokey_steps <= 0) else 0.0
    p[BP_TEN_LO] = cfg.bush_tenure_lo
    p[BP_COM_KNEE] = cfg.bush_commons_knee
    p[BP_COM_LO] = cfg.bush_commons_lo
    p[BP_ROT] = float(cfg.bush_rotate)
    p[BP_ROT_OPEN] = float(cfg.bush_rotate_open) if cfg.bush_rotate > 0 else 0.0
    p[BP_TK_OPEN] = 1.0 if (cfg.bush_twokey_open and cfg.bush_twokey_steps > 0) else 0.0
    p[BP_TK_FIRST] = cfg.bush_twokey_first
    p[BP_REG_K] = float(cfg.bush_regions)
    p[BP_REG_R] = cfg.bush_region_r
    p[BP_REG_FOOD] = 1.0 if (cfg.bush_regions > 0 and cfg.bush_region_food) else 0.0
    return p


@njit(cache=True)
def bush_target(seed, kk, w, hgt, n_reg, rr):
    """덤불 k의 자리. 지역이 꺼져 있으면(n_reg = 0) 옛 자리(세계 아무 데나) 그대로, 켜져 있으면 지역 k % n_reg의 원 안."""
    if n_reg <= 0:
        return u01(seed, S_BUSH, kk, 0) * w, u01(seed, S_BUSH, kk, 1) * hgt
    cx, cy = region_center(kk % n_reg, n_reg, w, hgt)
    return region_point(cx, cy, rr, u01(seed, S_BUSH, kk, 2), u01(seed, S_BUSH, kk, 3), w, hgt)


def region_centers(cfg) -> np.ndarray:
    """지역 중심 (K, 2). 지역이 꺼져 있으면 빈 배열."""
    K = int(cfg.bush_regions)
    out = np.zeros((K, 2), dtype=np.float64)
    for r in range(K):
        out[r] = region_center(r, K, float(cfg.world_w), float(cfg.world_h))
    return out


def region_of(cfg, x: np.ndarray, y: np.ndarray) -> np.ndarray:
    """자리마다 가장 가까운 지역 중심의 번호(토러스 거리)."""
    c = region_centers(cfg)
    w, h = float(cfg.world_w), float(cfg.world_h)
    dx = (x[:, None] - c[None, :, 0] + 0.5 * w) % w - 0.5 * w
    dy = (y[:, None] - c[None, :, 1] + 0.5 * h) % h - 0.5 * h
    return np.argmin(dx * dx + dy * dy, axis=1)


def bush_xy(cfg) -> tuple[np.ndarray, np.ndarray]:
    """그 설정(seed · bush_n · world_w · world_h)이 정하는 덤불 자리 전부(길이 bush_n, float64). 커널이 덤불 칸을 놓는 자리와
    비트 단위로 같고, 덤불 칸이 없는 대조 팔(scatter)에서도 같은 자리를 돌려준다."""
    n = int(cfg.bush_n)
    seed = int(cfg.seed)
    xs = np.empty(n, dtype=np.float64)
    ys = np.empty(n, dtype=np.float64)
    for k in range(n):
        xs[k], ys[k] = bush_target(np.int64(seed), np.int64(k), float(cfg.world_w), float(cfg.world_h),
                                   np.int64(cfg.bush_regions), float(cfg.bush_region_r))
    return xs, ys


def bush_relocate(s, cfg) -> dict:
    """덤불 칸을 그 설정이 정하는 자리(bush_xy)로 옮긴다 — 지역을 켜거나 끄는 갈래에서 한 번(World.set_config).
    옮기는 덤불이 있으면 산 개체와 알을 모두 가장 가까운 덤불(옮기기 전 자리, 토러스 거리 · 같으면 낮은 칸)이 옮긴 만큼 같이 옮긴다
    (덤불 곁 가문이 깨지지 않게). 에너지 · 속도 · 방향은 안 건드리고 난수도 안 쓴다. 덤불이 이미 제자리면 아무것도 안 한다
    (그래서 같은 설정으로 체크포인트를 다시 열어도 또 안 옮긴다). 돌려주는 값: 옮긴 덤불 수 · 개체(알 포함) 수."""
    out = {"bushes": 0, "agents": 0}
    if not cfg.bush_enabled or cfg.bush_arm != "bush":
        return out
    js = np.flatnonzero(s.f_alive & (s.f_kind == KIND_BUSH))
    kk = s.f_owner[js].astype(np.int64)
    ok = (kk >= 0) & (kk < cfg.bush_n)
    js, kk = js[ok], kk[ok]
    if js.size == 0:
        return out
    tx, ty = bush_xy(cfg)
    w, h = float(cfg.world_w), float(cfg.world_h)
    ox, oy = s.fx[js].copy(), s.fy[js].copy()
    dx = (tx[kk] - ox + 0.5 * w) % w - 0.5 * w
    dy = (ty[kk] - oy + 0.5 * h) % h - 0.5 * h
    moved = (np.abs(dx) > 1e-9) | (np.abs(dy) > 1e-9)
    if not moved.any():
        return out
    am = np.flatnonzero(s.alive | (s.egg_t > 0))
    near = np.empty(am.size, dtype=np.int64)
    for a0 in range(0, am.size, 512):          # 가장 가까운 덤불(옮기기 전 자리)
        ii = am[a0:a0 + 512]
        ddx = (s.x[ii][:, None] - ox[None, :] + 0.5 * w) % w - 0.5 * w
        ddy = (s.y[ii][:, None] - oy[None, :] + 0.5 * h) % h - 0.5 * h
        near[a0:a0 + 512] = np.argmin(ddx * ddx + ddy * ddy, axis=1)
    go = moved[near]
    ii = am[go]
    for arr, d, size in ((s.x, dx, w), (s.y, dy, h)):
        v = np.mod(arr[ii] + d[near[go]], size)
        v[v >= size] = 0.0
        arr[ii] = v
    s.fx[js[moved]] = tx[kk[moved]]
    s.fy[js[moved]] = ty[kk[moved]]
    out["bushes"] = int(moved.sum())
    out["agents"] = int(ii.size)
    return out


@njit(cache=True)
def rotate_open(seed, node, n, n_open, is_open):
    """덤불 돌림: 마디 node에서 열린 덤불을 is_open[0:n](bool)에 적는다. 덤불마다 해시 hash_u64(seed, S_BUSH_ROT, node, k)를 내어
    작은 쪽부터 n_open곳(같은 값이면 낮은 k). (seed, node)만의 함수라 상태 · 난수 흐름을 안 쓴다."""
    h = np.empty(n, dtype=np.uint64)
    for kk in range(n):
        h[kk] = hash_u64(seed, S_BUSH_ROT, node, kk)
    order = np.argsort(h, kind="mergesort")
    for kk in range(n):
        is_open[kk] = False
    m = min(n_open, n)
    for r in range(m):
        is_open[order[r]] = True


def open_bushes(seed: int, node: int, n: int, n_open: int) -> np.ndarray:
    """rotate_open의 파이썬 쪽 얼굴(시험 · 읽기 도구용): 길이 n의 bool 배열."""
    out = np.zeros(n, dtype=np.bool_)
    rotate_open(np.int64(seed), np.int64(node), n, n_open, out)
    return out


@njit(cache=True)
def bush_pass(t, s, fp, ip):
    """스텝 앞(spawn_food 앞): 빠진 덤불 칸을 놓고, 덤불마다 bush_regrow를 넣고, 상한을 넘는 몫은 흩어진 먹이 유입으로 넘긴다."""
    bp = s.bush_p
    n = int(bp[BP_N])
    regrow = bp[BP_REGROW]
    if int(bp[BP_ARM]) == ARM_SCATTER or n == 0:
        total = n * regrow
        s.budget[0] += total
        s.bush_tot[BT_OVER] += total
        s.bush_tot[BT_SLOTS] = 0.0
        return
    seed = ip[Q_SEED]
    w = fp[P_W]
    hgt = fp[P_H]
    field_cap = ip[Q_FIELD_CAP]
    cap = bp[BP_CAP]
    nf = s.fx.shape[0]
    slot = np.full(n, -1, dtype=np.int64)
    for j in range(nf):
        if s.f_alive[j] and s.f_kind[j] == KIND_BUSH:
            kk = s.f_owner[j]
            if kk >= 0 and kk < n and slot[kk] < 0:
                slot[kk] = j
    n_reg = int(bp[BP_REG_K])
    reg_r = bp[BP_REG_R]
    for kk in range(n):
        if slot[kk] < 0:
            px, py = bush_target(seed, kk, w, hgt, n_reg, reg_r)
            if _place_food(s, px, py, 0.0, KIND_BUSH, t, field_cap):
                j = s.counters[C_FOOD_CURSOR] - 1
                s.f_owner[j] = kk
                slot[kk] = j
    placed = 0
    for kk in range(n):
        if slot[kk] >= 0:
            placed += 1
    s.bush_tot[BT_SLOTS] = float(placed)     # 상한 셈에서 빼는 수(make_room · store_room)
    if bp[BP_SINGLE] != 0.0:
        # 한 마리만 뜯기: 지난 스텝에 맞은 주인은 자리를 잃고 이번 스텝에 이 덤불을 못 뜯는다(닿음 감각은 collide가 지우기 전이라 지난 스텝의 것)
        na = s.x.shape[0]
        for kk in range(n):
            j = slot[kk]
            if j < 0:
                continue
            o = s.f_otag[j]
            if o < 0:
                continue
            for i in range(na):
                if s.alive[i] and s.ids[i] == o:
                    if s.touch[i] >= TOUCH_HIT:
                        s.f_otag[j] = -1
                        s.f_ax[j] = float(o)
                        s.f_ay[j] = float(t) + 1.0
                    break
    ten_t = bp[BP_TEN_T]
    ten_lo = bp[BP_TEN_LO]
    com_knee = bp[BP_COM_KNEE]
    com_lo = bp[BP_COM_LO]
    rot = int(bp[BP_ROT])
    is_open = np.ones(n, dtype=np.bool_)
    if rot > 0:
        rotate_open(seed, t // rot, n, int(bp[BP_ROT_OPEN]), is_open)
    for kk in range(n):
        j = slot[kk]
        add = 0.0
        if j >= 0:
            want = regrow
            if ten_t > 0.0:
                # 오래 지킬수록 자리값: 주인이 이어 지킨 스텝 수(f_born = 주인이 된 스텝)에 따라 ten_lo배 → 1배. 덜 들어간 몫은 아래에서 흩어진 먹이 유입으로
                f = ten_lo
                if s.f_otag[j] >= 0:
                    held = float(t - s.f_born[j])
                    if held >= ten_t:
                        f = 1.0
                    elif held > 0.0:
                        f = ten_lo + (1.0 - ten_lo) * held / ten_t
                want = regrow * f
            if com_knee > 0.0:
                # 공유지: 남은 양(지난 스텝에 뜯긴 뒤)이 적을수록 덜 자란다 — com_lo배(바닥남) → 1배(com_knee 이상). 덜 들어간 몫은 아래에서 흩어진 먹이 유입으로
                left = s.f_energy[j]
                if left < com_knee:
                    want = want * (com_lo + (1.0 - com_lo) * left / com_knee)
            if not is_open[kk]:
                want = 0.0     # 덤불 돌림: 닫힌 마디의 덤불은 다시 자람이 0(든 양은 그대로). 안 들어간 몫은 아래에서 흩어진 먹이 유입으로
            room = cap - s.f_energy[j]
            if room >= want:
                add = want
            elif room > 0.0:
                add = room
            s.f_energy[j] += add
            s.ledger[L_SPAWN] += add
            s.bush_tot[BT_IN] += add
        over = regrow - add
        if over > 0.0:
            s.budget[0] += over
            s.bush_tot[BT_OVER] += over


@njit(cache=True, inline="always")
def _can_bite(alive, asleep, jaw_ok, energy, x, y, i, xc, yc, reach2, w, hgt, e_max, jaw_gate, hm_cap, stun):
    # 배열을 직접 받는다: 상태 묶음(s.xxx)을 고리 안에서 꺼내면 꺼낼 때마다 참조 셈이 붙어 덤불 × 개체 칸 고리가 스텝 시간의 83%를 먹었다(12/03 측정)
    if not alive[i] or asleep[i] > 0.0 or stun[i] != 0:      # stun = hit_stops_eat: 맞은 다음 스텝
        return False
    if jaw_gate and jaw_ok[i] == 0:
        return False                 # 몸 2.0: 턱 문이 닫혀 있으면 못 뜯는다(보통 먹기와 같다)
    if energy[i] >= e_max * hm_cap[i]:      # 인간 재료: 저장 상한 곱(꺼져 있으면 1.0)
        return False
    ddx = _wdiff(x[i] - xc, w)
    ddy = _wdiff(y[i] - yc, hgt)
    return ddx * ddx + ddy * ddy <= reach2


@njit(cache=True)
def bush_eat(step, s, fp, ip):
    """kernels.eat 바로 뒤: 덤불마다 곁의 n마리가 각자 min(bush_bite, 든 양) / n까지만 뜯는다. 먹은 양은 개체 쪽에서 보통 먹기와 같은 꼴로 적힌다
    (독 아님 · 미숙기 효율 1 — 사체와 같다). 칸 번호 오름차순으로 덤불을 돌고, 한 덤불의 몫은 먼저 정해 두므로 개체 순서에 안 기댄다."""
    bp = s.bush_p
    reach2 = bp[BP_REACH2]
    bite = bp[BP_BITE]
    n = s.x.shape[0]
    w = fp[P_W]
    hgt = fp[P_H]
    e_max = fp[P_E_MAX]
    taste = ip[Q_TASTE_IN0] >= 0 and ip[Q_TASTE_FIELD] == 0     # taste_field_only: 덤불 끼니는 맛 기억 · 끼니 기록에 안 적는다
    rate0 = fp[P_TASTE_RATE]
    gene = taste and ip[Q_TASTE_GENE] != 0
    soc = taste and ip[Q_SOC] != 0
    juv_count = ip[Q_JUV_COUNT] != 0
    juv_steps = ip[Q_JUV_STEPS]
    kp = _poison_slot(step, ip)
    body_p = s.body_p
    jaw_gate = body_p[BP_ON] != 0.0 and body_p[BP_JAW] != 0.0
    single = bp[BP_SINGLE] != 0.0
    pick = bp[BP_PICK]          # 저마다 뜯기: 설정 검사가 주인 규칙 · 두 열쇠와 함께 켜는 것을 막는다
    hum_p = s.hum_p
    age = s.age
    twokey = int(bp[BP_TWOKEY])
    tk_open = bp[BP_TK_OPEN] != 0.0 and s.bush_tot.shape[0] > BT_FIRST_HIT     # 짝 거절: 자격 = 뜯을 수 있음 + '연다'(쥐기 출력 > 0)
    first_frac = bp[BP_TK_FIRST]
    use_first = tk_open and first_frac != 0.5                                   # 0.5면 옛 나눔 그대로(모두 똑같이)
    alive = s.alive
    asleep = s.asleep
    jaw_ok = s.jaw_ok
    energy = s.energy
    hm_cap = s.hm_cap
    stun = s.bite_stun
    ax = s.x
    ay = s.y
    ids = s.ids
    act = s.act
    for j in range(s.fx.shape[0]):
        if not s.f_alive[j] or s.f_kind[j] != KIND_BUSH or s.f_energy[j] <= 0.0 or (bite <= 0.0 and pick <= 0.0):
            continue
        xc = s.fx[j]
        yc = s.fy[j]
        nc = 0
        eater = -1
        if single:
            # 한 마리만 뜯기: 주인이 뜯을 수 있으면 주인, 아니면 중심에 가장 가까운 개체가 새 주인(같은 거리면 낮은 칸). 이번 스텝에 막힌 개체는 뺀다
            o = s.f_otag[j]
            barred = -1
            if s.f_ay[j] == float(step) + 1.0:
                barred = int(s.f_ax[j])
            best = -1.0
            for i in range(n):
                if not _can_bite(alive, asleep, jaw_ok, energy, ax, ay, i, xc, yc, reach2, w, hgt, e_max, jaw_gate, hm_cap, stun) or ids[i] == barred:
                    continue
                if ids[i] == o:
                    eater = i
                    break
                ddx = _wdiff(ax[i] - xc, w)
                ddy = _wdiff(ay[i] - yc, hgt)
                d2 = ddx * ddx + ddy * ddy
                if best < 0.0 or d2 < best:
                    best = d2
                    eater = i
            if eater < 0:
                s.f_otag[j] = -1
                continue
            if s.ids[eater] != o:
                s.f_born[j] = step       # 주인이 바뀐 스텝(덤불 칸은 f_born을 다른 데 안 쓴다 — 자리 지킨 길이를 여기서 센다)
            s.f_otag[j] = s.ids[eater]
            nc = 1
        else:
            first = -1
            near = 0
            top = -1                 # 짝 거절: 이번 스텝 쥐기 힘이 가장 센 연 개체(먼저 뜯는 쪽)
            gtop = 0.0
            for i in range(n):
                if _can_bite(alive, asleep, jaw_ok, energy, ax, ay, i, xc, yc, reach2, w, hgt, e_max, jaw_gate, hm_cap, stun):
                    if tk_open:
                        near += 1
                        gv = act[i, ACT_CARRY]
                        if gv <= 0.0:
                            continue             # 곁에 있어도 안 열면 열쇠가 아니다(거절)
                        if top < 0 or gv > gtop:
                            top = i
                            gtop = gv
                    nc += 1
                    if first < 0:
                        first = i
            if tk_open and near > 0:
                s.bush_tot[BT_TK_NEAR] += float(near)
                s.bush_tot[BT_TK_OPENED] += float(nc)
                if nc == 0:
                    s.bush_tot[BT_TK_NONE] += 1.0
            if twokey > 0 and nc > 0:
                # 두 열쇠: 이번 스텝 자격자가 둘 이상이거나, 자격자 한 마리 말고 다른 개체가 W스텝 안에 자격이 있었어야 열린다.
                # 기록(덤불 칸에 적는다): f_born = 가장 최근 자격자 A의 id · f_ax = A의 마지막 자격 스텝 + 0.25(소수 .25가 "기록 있음" 표지 — 낡은 값을 안 읽게) ·
                # f_ay = A가 아닌 개체가 마지막으로 자격이 있던 스텝. 둘째 개체의 id는 안 들어도 된다(A 아니면 곧 다른 개체다).
                # f_otag(주인 꼬리표)는 뇌 입력(brain2_lang의 "내 것")이 읽으므로 안 쓴다. 체크포인트에는 먹이 칸 배열째 저장된다
                has = (s.f_ax[j] - math.floor(s.f_ax[j])) == 0.25
                ida = s.f_born[j]
                ta = math.floor(s.f_ax[j])
                tb = s.f_ay[j]
                fw = float(twokey)
                fs = float(step)
                if nc >= 2:
                    opened = True
                else:
                    x = s.ids[first]
                    if not has:
                        opened = False
                    elif ida != x:
                        opened = fs - ta < fw
                    else:
                        opened = fs - tb < fw
                if nc >= 2 or not has:
                    nb = fs if nc >= 2 else -1.0e18
                elif ida != s.ids[first]:
                    nb = ta
                else:
                    nb = tb
                s.f_born[j] = s.ids[first]
                s.f_ax[j] = fs + 0.25
                s.f_ay[j] = nb
                if opened:
                    s.bush_tot[BT_OPEN2] += 1.0
                    s.bush_tot[BT_OPENN] += float(nc)     # 정족수: 이번 스텝의 자격자 수(= 나눠 받는 개체 수)
                else:
                    s.bush_tot[BT_TKSOLO] += 1.0
                    continue
        if nc == 0:
            continue
        avail = s.f_energy[j]
        if bite < avail:
            avail = bite
        share = avail / nc
        scale = 1.0
        if pick > 0.0:
            # 저마다 뜯기: 각자 제 빠르기(어른 상한 × 몸 크기)만큼, 몸의 남은 자리까지. 합이 든 양을 넘는 스텝에는 원하는 양에 비례해 줄인다
            # — 몫을 먼저 다 센 뒤 나누므로 칸 번호가 앞선 개체가 이기지 않는다
            want = 0.0
            for i in range(n):
                if _can_bite(alive, asleep, jaw_ok, energy, ax, ay, i, xc, yc, reach2, w, hgt, e_max, jaw_gate, hm_cap, stun):
                    want += max(0.0, min(pick * _hum_size(age[i], hum_p), e_max * hm_cap[i] - energy[i]))
            if want > s.f_energy[j]:
                scale = s.f_energy[j] / want
        took = 0.0
        for i in range(n):
            if single:
                if i != eater:
                    continue
            elif not _can_bite(alive, asleep, jaw_ok, energy, ax, ay, i, xc, yc, reach2, w, hgt, e_max, jaw_gate, hm_cap, stun):
                continue
            elif tk_open and act[i, ACT_CARRY] <= 0.0:
                continue
            gain = share
            if use_first and nc >= 2:
                gain = avail * first_frac if i == top else avail * (1.0 - first_frac) / (nc - 1)
            room = e_max * hm_cap[i] - s.energy[i]
            if pick > 0.0:
                gain = max(0.0, min(pick * _hum_size(age[i], hum_p), room)) * scale
            elif room < gain:
                gain = room
            if gain <= 0.0:
                continue
            took += gain
            if tk_open and nc >= 2 and i == top:
                s.bush_tot[BT_FIRST_AMT] += gain
            # 보통 먹기(kernels.eat)의 독 아닌 길과 같은 장부
            s.counters[C_EATEN] += 1
            s.n_meal[i] += 1
            if taste:
                rate = rate0
                if gene:
                    rate = rate0 + s.taste_g[i]
                    if rate < 0.0:
                        rate = 0.0
                    elif rate > 1.0:
                        rate = 1.0
                s.taste_m[i, 0] += rate * (1.0 - s.taste_m[i, 0])
                if juv_count and s.age[i] <= juv_steps:
                    _note_know(s, i, kp, 1, fp)
                if soc and s.meal_o[i] != -1.0:
                    s.meal_k[i] = 0
                    s.meal_o[i] = 1.0
            s.energy[i] += gain
            s.eaten[i] += gain
            s.ate[i] = 1.0
            _hum_nut_fill(s.hum_p, s.hm_nut, i, gain, KIND_BUSH)       # 인간 재료 환경: 영양소 저장고(꺼져 있으면 바로 돌아온다)
            if nc == 1:
                s.bush_tot[BT_SOLO] += 1.0
            else:
                s.bush_tot[BT_SHARED] += 1.0
        s.f_energy[j] -= took
        if s.f_energy[j] < 0.0:
            s.f_energy[j] = 0.0        # 비례로 나눈 끝자리 오차
        s.bush_tot[BT_EATEN] += took
        if tk_open and nc >= 2 and not single:
            s.bush_tot[BT_FIRST_N] += 1.0
            if s.hit_tr[top] >= 0.5:
                s.bush_tot[BT_FIRST_HIT] += 1.0


def bush_single_off(s) -> None:
    """한 마리만 뜯기를 끌 때(World.set_config): 덤불 칸에 적어 둔 주인 · 막힌 개체 표지를 기본값으로 되돌린다."""
    m = s.f_alive & (s.f_kind == KIND_BUSH)
    s.f_otag[m] = -1
    s.f_ax[m] = 0.0
    s.f_ay[m] = 0.0


def bush_off(s) -> None:
    """덤불 장치를 끌 때(World.set_config): 든 양이 있는 덤불 칸은 사체로 바꾸고(에너지는 그대로 세계 안), 빈 칸은 비운다."""
    m = s.f_alive & (s.f_kind == KIND_BUSH)
    full = m & (s.f_energy > 0.0)
    empty = m & ~full
    s.bush_tot[BT_LOST] += float(s.f_energy[full].sum())    # 덤불에서 떠난 양(사체로 간다. 장부에는 안 적는다)
    s.f_kind[full] = KIND_CORPSE
    s.f_owner[full] = -1
    s.f_alive[empty] = False
    s.f_energy[empty] = 0.0
    s.f_owner[empty] = -1
    s.counters[C_NFOOD] -= int(empty.sum())
    s.bush_tot[BT_SLOTS] = 0.0


def bush_stats(s) -> dict:
    """덤불 통계. bush_in(덤불에 들어간 양) · bush_over(상한을 넘어 흩어진 먹이 유입으로 넘긴 양) · bush_eaten(뜯어 먹힌 양) ·
    bush_solo · bush_shared(혼자 / 나눠 뜯은 개체-덤불-스텝 수) · bush_stock(지금 덤불들에 든 양, 누계가 아니라 현재값).
    잔여 칸: lost(운석 · 끄기로 잃은 양), n_bushes(지금 놓인 덤불 수). 항등식: in − eaten − lost = stock.
    두 열쇠 덤불(bush_twokey_steps > 0)로 만든 세계(누계 칸이 있다)에서는 open2(열린 덤불-스텝 수) · tk_solo(한 마리뿐이고 W스텝 안에 다른 개체가 없어 못 연 덤불-스텝 수) · open_n · quorum이 더해진다."""
    t = s.bush_tot
    m = s.f_alive & (s.f_kind == KIND_BUSH)
    out = {
        "in": float(t[BT_IN]), "over": float(t[BT_OVER]), "eaten": float(t[BT_EATEN]),
        "solo": float(t[BT_SOLO]), "shared": float(t[BT_SHARED]), "stock": float(s.f_energy[m].sum()),
        "lost": float(t[BT_LOST]), "n_bushes": int(m.sum()),
    }
    if t.shape[0] > BT_OPENN and (t[BT_OPEN2] != 0.0 or t[BT_TKSOLO] != 0.0 or float(s.bush_p[BP_TWOKEY]) > 0.0):
        out["open2"] = float(t[BT_OPEN2])
        out["tk_solo"] = float(t[BT_TKSOLO])
        out["open_n"] = float(t[BT_OPENN])                                   # 열린 덤불-스텝마다 연 개체 수의 합
        out["quorum"] = float(t[BT_OPENN] / t[BT_OPEN2]) if t[BT_OPEN2] > 0.0 else 0.0     # 열린 덤불-스텝의 평균 정족수
    if t.shape[0] > BT_FIRST_HIT and (t[BT_TK_NEAR:BT_FIRST_HIT + 1].any() or float(s.bush_p[BP_TK_OPEN]) > 0.0):
        # 짝 거절(bush_twokey_open): '연다' 낸 몫 · 정족수로 열린 몫 · 먼저 뜯은 쪽
        out["tk_near"] = float(t[BT_TK_NEAR])
        out["tk_opened"] = float(t[BT_TK_OPENED])
        out["open_frac"] = float(t[BT_TK_OPENED] / t[BT_TK_NEAR]) if t[BT_TK_NEAR] > 0.0 else 0.0
        out["tk_none"] = float(t[BT_TK_NONE])
        tried = t[BT_OPEN2] + t[BT_TKSOLO] + t[BT_TK_NONE]
        out["open_share"] = float(t[BT_OPEN2] / tried) if tried > 0.0 else 0.0
        out["first_n"] = float(t[BT_FIRST_N])
        out["first_amt"] = float(t[BT_FIRST_AMT])
        out["first_hit"] = float(t[BT_FIRST_HIT])
        out["first_hit_frac"] = float(t[BT_FIRST_HIT] / t[BT_FIRST_N]) if t[BT_FIRST_N] > 0.0 else 0.0
    return out
