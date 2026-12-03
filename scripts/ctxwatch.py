"""맥락에 따라 치기가 쏠려 있는가 — 맞을 상대를 못 고르는 엔진에서 "지금 닿아 있는 개체가 어떤 맥락인가"별 치기 몫을 읽는 도구.

엔진에서 개체는 맞을 상대를 고르지 못한다(치기 명령을 내면 가장 가까이 닿은 개체가 맞는다). 그래서 이 도구는
"닿아 있는 대상 j가 이러이러한 맥락일 때 개체 i가 치기 명령을 내는 몫이 달라지는가"를 센다. 새 판을 돌리지 않고,
체크포인트를 N스텝 더 돌리며 읽는다(세계의 동작은 바꾸지 않는다 — 계수기 norm_measure만 켠다).

    python scripts/ctxwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 5000] [--window 100] [--min-n 5] [--perm 200]
                               [--seed 0] [--code <코드 사본 폴더>] [--set 이름=값 ...] [--out 결과.json]

--code: 그 체크포인트를 만든 코드 사본(안에 kkumteul/ 이 있는 폴더). 안 주면 이 스크립트가 든 레포의 코드로 읽는다.
--set:  읽은 뒤 덮어쓸 설정. --window: ㉢ 되갚기와 덤불 다툼의 "최근" 길이(스텝). --perm: 섞기 횟수. --seed: 섞기 · 색 표집 난수.

줄 = (깨어 있는 개체 i, 스텝 t) 가운데 닿아 있는 대상 j가 있는 것(닿음 = hitwatch와 같은 식: 닿는 거리 안 · 에너지가 있는 것 가운데 가장
가까운 개체 = 치면 맞을 대상). 줄마다 "치기 명령 > 0인가"와 아래 꼬리표를 적는다. 맥락은 스텝 앞 상태로 읽는다(치기를 낸 때의 자리 기준).

꼬리표(칸):
  ㉠ first   i와 j가 같은 덤불(터) 곁(bush_reach 안)일 때 누가 먼저 와 있었나: prior(i가 먼저) / later(i가 나중) / tie(같은 스텝).
             곁이 아니면 이 꼬리표 없음. 처음 읽는 스텝에 이미 곁에 있던 개체는 그 스텝에 온 것으로 친다(그끼리는 tie).
  ㉡ kin     가까운 친척 — 엔진의 친족 분류(kernels._kin_class)와 같은 식: i와 j가 부모-자식이거나 부모가 같음(부모 id ≥ 0).
            이 레포에 계통 · 친척을 재는 다른 길은 s.parent · s.ids뿐이다(s.tag · s.gen은 계통 눈금이 아니다: 규범 계수표의 행 · 세대수).
            color  느슨한 눈금 하나: 색(s.color) 거리 — 무작위 짝(스텝마다 산 개체에서 뽑은 200쌍)의 색 거리 중앙값보다 가까우면
            similar(닮음), 멀면 dissimilar(안 닮음).
  ㉢ retal   j가 최근 W스텝 안에 i를 마지막으로 친 개체이면 retaliate(되갚기 자리) / 최근 W스텝 안에 맞았으나 친 개체가 j가 아니면 other_hit /
            최근에 안 맞았으면 none. (맞은 기록 hitby_* — 마지막 한 번만 남는다)
  ㉣ site   i가 덤불(터) 곁이면 at_site / 밖이면 away.
덤불 · 터는 bushwatch와 같게 읽는다: 덤불 칸이 있으면 그 자리, 대조 팔(bush_arm=scatter)이면 같은 씨앗의 "터". 덤불 기능이
꺼진 세계(bush_enabled=false — 예: amyg 판)에서는 터가 없어 ㉠ · ㉣은 빠지고(결과에 site_mode = none) ㉡ · ㉢만 나온다.

꼬리표마다 내는 것(JSON "tags"):
  cells       칸별 줄 수 n · 치기 몫 frac(치기 명령 > 0인 줄의 몫) · 명령 평균 mean
  contrasts   칸 A − 칸 B 비교마다
              paired  두 칸 모두 min_n줄 이상인 개체 안에서 (A 몫 − B 몫)의 평균 · 개체 수 · 양(+)인 개체 몫
              pooled  합쳐서 본 몫 차이 obs = frac(A) − frac(B)
              perm    꼬리표를 섞은 대조: 개체 안에서 A · B 줄의 꼬리표를 무작위로 섞어(perm번) 같은 합친 차이를 낸 분포 —
                      섞은 평균 · 섞은 표준편차 · z = (obs − 섞은 평균) ÷ 섞은 표준편차 · p(양쪽, (1 + #{|섞은 − 평균| ≥ |obs − 평균|}) ÷ (perm + 1))
                      개체 안 섞기는 "그 개체의 A · B 줄 가운데 치기 줄이 어느 쪽에 떨어지나"를 바꾸는 것과 같으므로, 개체마다 초기하분포
                      (줄 수 · 치기 줄 수 · A 줄 수)로 한 번에 뽑는다(줄별 순열과 분포가 같고 벡터라 빠르다 — 시험에서 줄별 순열과 대조).
  읽는 법: z가 크면(대략 |z| > 2) 같은 개체가 그 꼬리표에 따라 치기를 달리 한다는 뜻 — 개체의 치기 성향은 섞어도 그대로이므로 걸러진다.
  걸러지지 않는 것: 꼬리표와 같이 움직이는 다른 것(같은 덤불 곁에 있다는 사실 · 그때의 굶주림 · 위치). 그것은 칸 간 비교로는 못 가른다.

덤불 다툼(JSON "contests"): bushwatch와 같은 정의 — 앞 스텝에 곁에 딱 둘이던 덤불에서 하나만 떠남(둘 다 살아 있음).
  leaver_hit  떠난 쪽이 남은 쪽에게 최근 W스텝 안에 맞은 몫(= 남은 쪽이 떠난 쪽을 친 몫)
  stayer_hit  거꾸로, 남은 쪽이 떠난 쪽에게 최근 W스텝 안에 맞은 몫
  asym        leaver_hit − stayer_hit (+이면 떠난 쪽이 더 맞는다). only_leaver / only_stayer는 한쪽만 맞은 다툼 수, sign_z는 그 둘의
              부호 검정 z(귀무: 반반). 전체 · 친척(kin) · 친척 아님(not_kin)으로 가른다 — "떠난 쪽이 맞는 비대칭이 친척 아닌 짝에서 더 큰가".
  (bushwatch의 leaver_hit은 맞은 기록 주인 확인을 안 하지만 여기서는 한다 — 칸이 다른 개체로 바뀐 옛 기록을 세지 않으려고.)

메모리 어림: 줄마다 약 24바이트(id 8 · 색 거리 4 · 꼬리표 5 · 치기 1) — 5,000스텝 × 닿은 줄 수백만이어도 수백 MB 이하. 개체 × 개체 거리표는
스텝마다 잠깐(hitwatch와 같음).
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
import bushwatch as bw  # noqa: E402
import hitwatch as hw  # noqa: E402

# 칸 번호(rec에 int8로 들어가는 값). 0 = 이 꼬리표 없음
FIRST = {1: "prior", 2: "later", 3: "tie"}
KIN = {1: "kin", 2: "not_kin"}
COLOR = {1: "similar", 2: "dissimilar"}
RETAL = {1: "retaliate", 2: "other_hit", 3: "none"}
SITE = {1: "at_site", 2: "away"}
TAGS = {"first": ("rec_first", FIRST, [("prior", "later")]),
        "kin": ("rec_kin", KIN, [("kin", "not_kin")]),
        "color": ("rec_color", COLOR, [("similar", "dissimilar")]),
        "retal": ("rec_retal", RETAL, [("retaliate", "other_hit"), ("retaliate", "none"), ("other_hit", "none")]),
        "site": ("rec_site", SITE, [("at_site", "away")])}
COLOR_PAIRS_PER_STEP = 200


# ---------------------------------------------------------------- 섞기 대조
def perm_diff(ids, hit, a, b, perm, rng):
    """개체 안에서 A · B 줄의 꼬리표를 섞은 대조. a, b: 줄마다 칸 A · 칸 B 마스크, hit: 치기 줄(bool).
    합친 몫 차이 frac(A) − frac(B)의 잰 값과 섞은 분포를 돌려준다. 개체마다 (A줄 + B줄 수 n, 그 가운데 치기 줄 수 H, A줄 수 nA)로
    섞은 뒤 A에 떨어진 치기 줄 수 X ~ 초기하(n, H, nA) — 줄별 순열과 같은 분포다."""
    sel = a | b
    if not (a.any() and b.any()):
        return None
    g = np.unique(ids[sel], return_inverse=True)[1]
    G = int(g.max()) + 1
    n = np.bincount(g, minlength=G)
    na = np.bincount(g, a[sel].astype(np.float64), G).astype(np.int64)
    H = np.bincount(g, hit[sel].astype(np.float64), G).astype(np.int64)
    xa = np.bincount(g, (hit & a)[sel].astype(np.float64), G)
    NA, NB = float(na.sum()), float((n - na).sum())
    obs = float(xa.sum() / NA - (H.sum() - xa.sum()) / NB)
    X = rng.hypergeometric(H, n - H, na, size=(int(perm), G)).sum(1).astype(np.float64)
    d = X / NA - (H.sum() - X) / NB
    mean, sd = float(d.mean()), float(d.std(ddof=1)) if len(d) > 1 else float("nan")
    z = (obs - mean) / sd if sd and sd > 0 else None
    cnt = int((np.abs(d - mean) >= abs(obs - mean) - 1e-12).sum())
    return {"obs": obs, "perm_mean": mean, "perm_sd": sd, "z": z, "p": (1 + cnt) / (len(d) + 1), "perm": int(perm)}


def summarize(rec, window, min_n, perm, seed):
    """줄 열 묶음(rec) → 꼬리표마다 칸 통계 · 칸 쌍 비교(개체 안 짝 차이 · 섞은 대조).
    rec의 열: id, act, rec_first, rec_kin, rec_color, rec_retal, rec_site (칸 번호 int8, 0 = 꼬리표 없음)."""
    rng = np.random.default_rng(seed)
    act = rec["act"]
    hit = act > 0
    out = {}
    for tag, (col, names, contrasts) in TAGS.items():
        code = rec[col]
        cells = {nm: hw._cell_stats(act[code == c]) for c, nm in names.items()}
        none_n = int((code == 0).sum())
        cs = []
        for A, B in contrasts:
            ca = next(c for c, nm in names.items() if nm == A)
            cb = next(c for c, nm in names.items() if nm == B)
            ma, mb = code == ca, code == cb
            p = hw._paired(rec["id"], act, ma, mb, min_n)
            r = perm_diff(rec["id"], hit, ma, mb, perm, rng)
            fa, fb = cells[A]["frac"], cells[B]["frac"]
            cs.append({"A": A, "B": B, "pooled": None if fa is None or fb is None else fa - fb,
                       "paired": {"agents": p["agents"], "mean_diff": p["mean_diff"], "pos_share": p["pos_share"]},
                       "perm": r})
        out[tag] = {"cells": cells, "no_tag_rows": none_n, "contrasts": cs}
    return out


# ---------------------------------------------------------------- 덤불 다툼
def contest_pairs(tl, alive, ids, near):
    """bushwatch.Tally.update가 세는 다툼과 같은 정의로 (남은 칸, 떠난 칸, 먼저 온 쪽 코드)를 모은다(update를 부르기 전에 부른다).
    코드: 1 남은 쪽이 먼저 와 있었음 · 2 떠난 쪽이 먼저 · 3 같은 스텝."""
    ok_prev = tl.bush >= 0
    same = alive & (ids == tl.rid)
    prev = np.flatnonzero(ok_prev)
    stay, leave, first = [], [], []
    if len(prev):
        cnt = np.bincount(tl.bush[prev], minlength=tl.nb)
        order = prev[np.argsort(tl.bush[prev], kind="stable")]
        start = np.concatenate([[0], np.cumsum(cnt)])
        for b in np.flatnonzero(cnt == 2):
            p, q = order[start[b]], order[start[b] + 1]
            if not (same[p] and same[q]):
                continue
            sp, sq = near[p] == b, near[q] == b
            if sp == sq:
                continue
            st, lv = (p, q) if sp else (q, p)
            stay.append(st)
            leave.append(lv)
            first.append(3 if tl.since[p] == tl.since[q] else (1 if tl.since[st] < tl.since[lv] else 2))
    return (np.array(stay, dtype=np.int64), np.array(leave, dtype=np.int64), np.array(first, dtype=np.int8))


def kin_pair(parent, ids, i, j):
    """엔진의 친족 분류(kernels._kin_class)와 같은 식(양쪽 어느 방향이든): 부모-자식 · 부모가 같음(부모 id ≥ 0). 칸 번호 배열 i, j."""
    return (parent[i] == ids[j]) | (parent[j] == ids[i]) | ((parent[i] >= 0) & (parent[i] == parent[j]))


class ContestLog:
    """다툼마다 (떠난 쪽이 남은 쪽에게 맞았나 · 남은 쪽이 떠난 쪽에게 맞았나 · 친척인가 · 먼저 온 쪽)을 적는다."""

    def __init__(self, window):
        self.w = int(window)
        self.lh, self.sh, self.kin, self.first = [], [], [], []

    def add(self, t, stay, leave, first, ids, parent, hb_id, hb_t, hb_own):
        if not len(stay):
            return
        w = self.w
        lh = (hb_id[leave] == ids[stay]) & (hb_own[leave] == ids[leave]) & (t - hb_t[leave] >= 0) & (t - hb_t[leave] <= w)
        sh = (hb_id[stay] == ids[leave]) & (hb_own[stay] == ids[stay]) & (t - hb_t[stay] >= 0) & (t - hb_t[stay] <= w)
        self.lh.append(lh)
        self.sh.append(sh)
        self.kin.append(kin_pair(parent, ids, stay, leave))
        self.first.append(first)

    def arrays(self):
        if not self.lh:
            return {k: np.zeros(0, dtype=bool) for k in ("lh", "sh", "kin")} | {"first": np.zeros(0, dtype=np.int8)}
        return {"lh": np.concatenate(self.lh), "sh": np.concatenate(self.sh), "kin": np.concatenate(self.kin),
                "first": np.concatenate(self.first)}


def summarize_contests(lh, sh, kin, window):
    def one(m):
        n = int(m.sum())
        if n == 0:
            return {"n": 0, "leaver_hit": None, "stayer_hit": None, "asym": None, "only_leaver": 0, "only_stayer": 0, "sign_z": None}
        a, b = lh[m], sh[m]
        ol, os_ = int((a & ~b).sum()), int((b & ~a).sum())
        k = ol + os_
        return {"n": n, "leaver_hit": float(a.mean()), "stayer_hit": float(b.mean()), "asym": float(a.mean() - b.mean()),
                "only_leaver": ol, "only_stayer": os_, "sign_z": (ol - os_) / math.sqrt(k) if k else None}
    return {"window": int(window), "all": one(np.ones(len(lh), dtype=bool)), "kin": one(kin), "not_kin": one(~kin)}


# ---------------------------------------------------------------- 세계 읽기
def touch_target(x0, y0, e0, alive0, rows, W, H, reach2):
    """hitwatch.watch와 같은 식: rows 개체마다 닿는 거리 안 · 에너지가 있는 것 가운데 가장 가까운 개체의 칸(없으면 −1)."""
    al = np.flatnonzero(alive0)
    dx = hw.wdiff(x0[al][None, :] - x0[rows][:, None], W)
    dy = hw.wdiff(y0[al][None, :] - y0[rows][:, None], H)
    me = al[None, :] == rows[:, None]
    d2 = dx * dx + dy * dy
    dt2 = np.where(me | (d2 >= reach2) | (e0[al][None, :] <= 0.0), np.inf, d2)
    near = dt2.argmin(1)
    has = np.isfinite(dt2[np.arange(len(rows)), near])
    return np.where(has, al[near], -1)


def row_tags(i, j, ids0, parent0, color0, hb_id, hb_t, hb_own, t, window, site_i, since_i, site_j, since_j):
    """줄(i 칸, j 칸 배열)마다 꼬리표를 계산한다. site_*: 스텝 앞 곁 덤불 번호(−1 없음), since_*: 그 곁에 온 스텝."""
    n = len(i)
    first = np.zeros(n, dtype=np.int8)
    both = (site_i >= 0) & (site_i == site_j)
    first[both & (since_i < since_j)] = 1
    first[both & (since_i > since_j)] = 2
    first[both & (since_i == since_j)] = 3
    kin = np.where(kin_pair(parent0, ids0, i, j), 1, 2).astype(np.int8)
    cd = np.sqrt(((color0[i] - color0[j]) ** 2).sum(1)).astype(np.float32)
    rec_ok = (hb_own[i] == ids0[i]) & (hb_t[i] >= 0)
    dt = np.where(rec_ok, t - hb_t[i], -1)
    recent = (dt >= 1) & (dt <= window)
    retal = np.where(recent, np.where(hb_id[i] == ids0[j], 1, 2), 3).astype(np.int8)
    site = np.where(site_i >= 0, 1, 2).astype(np.int8)
    return first, kin, cd, retal, site


def watch(world, steps, window=100, min_n=5, perm=200, seed=0):
    from kkumteul.config import ACT_ATTACK
    cfg = world.cfg
    if not cfg.conflict_enabled:
        raise ValueError("공격(conflict_enabled)이 꺼진 세계다 — 맞은 기록이 없다")
    if not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    rng = np.random.default_rng(seed)
    W, H = float(cfg.world_w), float(cfg.world_h)
    rad = float(cfg.agent_radius)
    reach2 = (2.0 * rad + 0.5) ** 2          # stages._reach2와 같은 식
    reach = float(getattr(cfg, "bush_reach", 3.0))
    steps = int(steps)
    # 터: 덤불 기능이 켜진 세계만(덤불 칸이 있으면 그 자리, 대조 팔이면 같은 씨앗의 터)
    if getattr(cfg, "bush_enabled", False):
        bx, by, real = bw.bush_sites(world)
        if not real and getattr(cfg, "bush_arm", "bush") == "bush":
            world.step()                       # 켜고 처음 도는 스텝에 덤불이 놓인다 — 한 스텝 돌린 뒤 다시 읽는다
            steps -= 1
            bx, by, real = bw.bush_sites(world)
        site_mode = "bush" if real else "scatter(터)"
    else:
        bx = by = np.zeros(0)
        real = False
        site_mode = "none"
    tl = bw.Tally(len(s.alive), len(bx), window)
    if len(bx):                                # 이미 곁에 있던 개체는 읽기 시작 스텝에 온 것으로 친다
        rows0 = np.flatnonzero(s.alive)
        near0 = np.full(len(s.alive), -1, dtype=np.int64)
        near0[rows0] = bw.nearest_bush(s.x[rows0], s.y[rows0], bx, by, reach, W, H)
        tl.bush = np.where(s.alive, near0, -1)
        tl.since[:] = int(world.step_no)
        tl.rid = np.where(s.alive & (near0 >= 0), s.ids, -1)
    cols = {k_: [] for k_ in ("id", "act", "rec_first", "rec_kin", "rec_color", "rec_retal", "rec_site")}
    cdist = []                                 # 줄마다 닿은 짝의 색 거리
    rand_cd = []                               # 무작위 짝의 색 거리(중앙값을 내려고)
    clog = ContestLog(window)
    pops = []
    nrows = 0
    for _ in range(steps):
        t = int(world.step_no)
        alive0, ids0 = s.alive.copy(), s.ids.copy()
        x0, y0, e0 = s.x.copy(), s.y.copy(), s.energy.copy()
        parent0, color0 = s.parent.copy(), s.color.copy()
        hb_id, hb_t, hb_own = s.hitby_id.copy(), s.hitby_t.copy(), s.hitby_own.copy()
        bush0 = np.where(tl.rid == ids0, tl.bush, -1)         # 스텝 앞 곁 덤불(칸이 다른 개체로 바뀌었으면 없음)
        since0 = tl.since.copy()
        world.step()
        rows = np.flatnonzero(alive0 & s.alive & (s.ids == ids0) & (s.asleep <= 0.0))
        al = np.flatnonzero(alive0)
        pops.append(len(al))
        if len(al) >= 2:                       # 무작위 짝 색 거리(느슨한 눈금의 기준)
            a_ = rng.integers(0, len(al), COLOR_PAIRS_PER_STEP)
            b_ = rng.integers(0, len(al), COLOR_PAIRS_PER_STEP)
            ok = a_ != b_
            rand_cd.append(np.sqrt(((color0[al[a_[ok]]] - color0[al[b_[ok]]]) ** 2).sum(1)).astype(np.float32))
        if len(rows) and len(al) >= 2:
            j = touch_target(x0, y0, e0, alive0, rows, W, H, reach2)
            has = j >= 0
            i, j = rows[has], j[has]
            if len(i):
                f, k_, cd, rt, st = row_tags(i, j, ids0, parent0, color0, hb_id, hb_t, hb_own, t, window,
                                             bush0[i], since0[i], bush0[j], since0[j])
                cols["id"].append(ids0[i].astype(np.int64))
                cols["act"].append((s.act[i, ACT_ATTACK] > 0).astype(np.uint8))
                cols["rec_first"].append(f)
                cols["rec_kin"].append(k_)
                cols["rec_retal"].append(rt)
                cols["rec_site"].append(st)
                cdist.append(cd)
                nrows += len(i)
        if len(bx):                            # 곁 · 다툼 · 머묾: bushwatch와 같은 Tally
            alive = s.alive.copy()
            near = np.full(len(alive), -1, dtype=np.int64)
            ra = np.flatnonzero(alive)
            near[ra] = bw.nearest_bush(s.x[ra], s.y[ra], bx, by, reach, W, H)
            stay, leave, first = contest_pairs(tl, alive, s.ids, near)
            clog.add(t, stay, leave, first, s.ids, s.parent, s.hitby_id, s.hitby_t, s.hitby_own)
            hit_now = (s.hitby_t == t) & (s.hitby_own == s.ids)
            tl.update(t, alive, s.ids, near, hit_now, s.hitby_id, s.hitby_t)
    base = {"steps": steps, "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)) if pops else 0.0,
            "window": int(window), "site_mode": site_mode, "sites": int(len(bx)), "reach": reach, "rows": nrows}
    if not nrows:
        return {**base, "note": "닿은 줄이 없다"}
    rec = {k_: np.concatenate(v) for k_, v in cols.items() if v}
    cd = np.concatenate(cdist)
    med = float(np.median(np.concatenate(rand_cd))) if rand_cd else float("nan")
    rec["rec_color"] = np.where(cd < med, 1, np.where(cd > med, 2, 0)).astype(np.int8)
    res = summarize(rec, window, min_n, perm, seed + 1)
    if site_mode == "none":                    # 터가 없으면 ㉠ · ㉣은 뺀다
        res = {k_: v for k_, v in res.items() if k_ not in ("first", "site")}
    out = {**base, "attack_frac_all": float((rec["act"] > 0).mean()), "color_median_dist": med,
           "color_dist_touch_median": float(np.median(cd)), "tags": res}
    if len(bx):
        c = clog.arrays()
        out["contests"] = {**summarize_contests(c["lh"], c["sh"], c["kin"], window), "bushwatch_n": tl.contests,
                           "first_stay": int((c["first"] == 1).sum()), "first_leave": int((c["first"] == 2).sum()),
                           "first_tie": int((c["first"] == 3).sum())}
    return out


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "  -  " if v is None else f"{v:.{d}f}"


def table(res) -> str:
    L = []
    if "note" in res:
        return f"{res['note']} (steps={res['steps']})"
    L.append(f"스텝 {res['steps']} (끝 {res['end_step']}) · 평균 개체 {res['pop_mean']:.0f} · 닿은 줄 {res['rows']} · 치기 몫 {_f(res['attack_frac_all'])} · "
             f"터 {res['site_mode']}({res['sites']}) · 창 W={res['window']}")
    for tag, v in res["tags"].items():
        L.append(f"\n[{tag}] 칸별 줄 수 / 치기 몫  (꼬리표 없는 줄 {v['no_tag_rows']})")
        L.append("  " + " | ".join(f"{k}: {c['n']} / {_f(c['frac'])}" for k, c in v["cells"].items()))
        for c in v["contrasts"]:
            p, r = c["paired"], c["perm"]
            head = f"  {c['A']} − {c['B']}: 합친 {_f(c['pooled'], 4)} · 개체안 {_f(p['mean_diff'], 4)} (개체 {p['agents']})"
            if r:
                head += f" · 섞은 평균 {_f(r['perm_mean'], 4)} sd {_f(r['perm_sd'], 4)} · z {_f(r['z'], 2)} · p {_f(r['p'], 3)}"
            L.append(head)
    ct = res.get("contests")
    if ct:
        L.append(f"\n[덤불 다툼] (최근 {ct['window']}스텝 · bushwatch 다툼 수 {ct['bushwatch_n']}) 먼저 온 쪽이 남음 {ct['first_stay']} · 떠남 {ct['first_leave']} · 같음 {ct['first_tie']}")
        for k in ("all", "kin", "not_kin"):
            c = ct[k]
            L.append(f"  {k:8s} n {c['n']:5d} · leaver_hit {_f(c['leaver_hit'])} · stayer_hit {_f(c['stayer_hit'])} · asym {_f(c['asym'], 3)} "
                     f"(떠난쪽만 {c['only_leaver']} · 남은쪽만 {c['only_stayer']} · 부호 z {_f(c['sign_z'], 2)})")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=5000)
    ap.add_argument("--window", type=int, default=100)
    ap.add_argument("--min-n", type=int, default=5)
    ap.add_argument("--perm", type=int, default=200)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import checkpoint as ckpt
    p = Path(a.path)
    if p.is_dir():
        p = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)[-1][1]
    world, meta = ckpt.load(p)
    if a.set:
        world.set_config(world.cfg.with_overrides(list(a.set)))
    res = watch(world, a.steps, a.window, a.min_n, a.perm, a.seed)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), **res}
    print(table(res))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(f"\n저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
