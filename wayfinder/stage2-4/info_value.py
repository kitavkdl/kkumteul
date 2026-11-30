"""정보의 값 손셈 관문(P38)과 알릴 까닭 손 송·수신(P09): 감각 밖의 것을 공짜로 아는 손 개체가 얼마나 더 먹는가.

진화 갈래를 열기 전에 "알면 이득인가"부터 본다. 세계는 그대로 두고, 체크포인트의 생물 가운데 무작위 몫(frac)에
태그를 붙여(자손이 물려받는다) **회전 출력만** 손 규칙으로 바꿔치기한다 — 뇌가 낸 출력이 정해진 뒤, 움직이기 직전에.
추력·번식·그 밖의 행동은 원래 뇌 그대로다(go > 0이면 규칙이 걸린 스텝의 추력 하한만 올린다).
규칙이 걸리는 때(when):
    noview  — 먹이 시야 칸(앞 부채꼴)이 전부 0일 때
    nosense — 거기에 냄새 칸(시야 거리 안 사방)도 0일 때: 감각이 먹이에 대해 아무것도 주지 않는 스텝
설계 info(P38) — 태그 1·2·3:
    1 자리 아는 쪽  : 가장 가까운 먹이 자리 중심(앞으로 먹이가 날 곳) 쪽으로 돈다
    2 먹이 아는 쪽  : 가장 가까운 지금 있는 먹이(시야 밖 포함) 쪽으로 돈다
    3 헛 아는 쪽    : 같은 규칙, 과녁만 가짜 — 먹이 자리 중심들을 세계 절반만큼 옮긴 자리(정보 0, 규칙의 몸짓은 같다)
설계 call(P09) — 태그 1·2·3:
    1 아는 송신자   : 위 "자리 아는 쪽"과 같고, 먹이 자리 안(중심에서 σ 안)에서 먹이를 느끼는(냄새 > 0) 동안 "부른다"
    2 듣는 쪽       : 듣기 거리 안에 부르는 송신자가 있으면 가장 가까운 쪽으로 돈다
    3 못 듣는 짝    : 같은 규칙, 부르는 자리를 세계 절반만큼 옮긴 가짜 자리로 듣는다(정보 0)
두 설계 모두 태그 4 = 가기만 하는 쪽: 규칙이 걸리는 때에 추력 하한(go)만 받고 회전은 뇌 그대로(go가 0이면 손 안 댄 쪽과 같다).
    손 안 댄 쪽 대비 이득에는 "쉬던 개체를 움직이게 한 몫"이 섞이므로, 정보 몫은 태그 4 대비(`_vs4`)로 읽는다.
--food-reach R: 먹이 아는 쪽이 R 안의 먹이만 안다(기본은 거리 제한 없음 = 세계 전체를 아는 신탁).
읽는 값: 무리별 끼니율(끼니 / 개체-스텝)·섭취(eaten 증가분 / 개체-스텝)의 비 − 1. 대조는 태그 0(손 안 댄 쪽)·태그 3(정보만 뺀 쪽)·
태그 4(가기만 하는 쪽). `intake_rate_f`·`founder_surv`는 처음 태그를 받은 개체만 센 섭취와 끝까지 산 몫(무리가 불면 새끼가
개체-스텝을 늘려 섭취율을 깎는 것을 뺀다). `turn_abs_when_armed`는 규칙이 걸릴 수 있던 스텝에 뇌가 낸 |회전|, `turn_abs_fired`는
규칙이 걸린 스텝에 손이 낸 |회전|(회전 비용 절약 몫을 어림하는 재료).
판 사이 독립: reseed=False(기본)는 저장된 씨앗 그대로 이어 돌리고 판 r을 burn + r × gap 스텝 뒤에서 시작한다
(씨앗을 바꾸면 먹이 자리가 통째로 옮겨져 무리가 길을 잃은 상태를 재게 된다 — patch_center가 seed로 정해진다).
reseed=True는 그 "모든 자리가 방금 옮겨진" 상태를 일부러 잰다.

한계: 손 규칙은 정보를 쓰는 한 가지 방법일 뿐이라 이득은 그 정보 값의 **하한**이다(더 잘 쓰는 규칙이면 더 클 수 있다).
회전만 바꾸므로 원래 뇌가 안 움직이는 스텝에는 규칙이 걸려도 못 간다.

    PYTHONPATH=<코드> python wayfinder/stage2-4/info_value.py <체크포인트.npz> [--design info|call] [--when nosense|noview]
        [--reps 6 --seed 7600 --steps 3000 --burn 200 --gap 3000 --frac 0.05 --go 0.0 --food-reach R --reseed] [--json <출력.json>]
        [--set 키=값 ...]

--shares a,b,c,d: 태그 1~4의 몫을 따로 준다(--frac 대신 — 아는 쪽 몫 곡선: `--shares 0,0.5,0,0.5`는 먹이 아는 쪽 절반 ·
가기만 하는 쪽 절반 · 손 안 댄 쪽 없음). 몫이 0인 무리의 대비는 None으로 남는다.
--set: 저장된 설정을 덮어쓴 세계에서 잰다(예: `--set food_energy=2` — 먹이 알갱이 굵기 사다리). 그 계통이 맞춰지지 않은
설정이므로 --burn을 넉넉히 준다. 덧 눈금: `meal_gap_mean`·`meal_gap_cv`(같은 개체의 이어진 두 끼 사이 스텝 수의 평균과
sd ÷ 평균 — 무리별), `meal_size`(끼니당 섭취), `food_alive_mean`(스텝 평균 먹이 알 수).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np

GROUPS = {"info": ("손 안 댐", "자리 아는 쪽", "먹이 아는 쪽", "헛 아는 쪽", "가기만 하는 쪽"),
          "call": ("손 안 댐", "아는 송신자", "듣는 쪽", "못 듣는 짝", "가기만 하는 쪽")}
N_TAG = 5


def wrap(d, size: float):
    """토러스 위의 차이(−size/2 ~ size/2)."""
    return (d + 0.5 * size) % size - 0.5 * size


def nearest_delta(x, y, tx, ty, w: float, h: float):
    """점마다 가장 가까운 과녁까지의 (dx, dy, 거리). 과녁이 없으면 거리는 inf, 차이는 0."""
    n = len(x)
    if len(tx) == 0 or n == 0:
        return np.zeros(n), np.zeros(n), np.full(n, np.inf)
    dx = wrap(np.asarray(tx)[None, :] - np.asarray(x)[:, None], w)
    dy = wrap(np.asarray(ty)[None, :] - np.asarray(y)[:, None], h)
    d2 = dx * dx + dy * dy
    j = d2.argmin(axis=1)
    r = np.arange(n)
    return dx[r, j], dy[r, j], np.sqrt(d2[r, j])


def steer(dx, dy, heading, max_turn: float):
    """과녁 쪽으로 도는 회전 출력(−1 ~ 1). kernels.move는 heading += turn × max_turn이다."""
    diff = wrap(np.arctan2(dy, dx) - heading, 2.0 * math.pi)
    return np.clip(diff / max_turn, -1.0, 1.0)


def patch_centers(cfg, step: int):
    from kkumteul import kernels as k
    c = np.array([k.patch_center(cfg.seed, i, step, cfg.n_patches, cfg.patch_life, cfg.world_w, cfg.world_h)
                  for i in range(cfg.n_patches)], dtype=np.float64)
    return c[:, 0], c[:, 1]


def assign_tags(rng, alive: np.ndarray, frac: float, shares=None) -> np.ndarray:
    """산 개체의 frac씩을 태그 1~4로(겹치지 않게), 나머지는 0. 죽은 칸은 0. 태그 1~3은 태그 4가 없던 때와 같은 개체다.
    shares(태그 1~4의 몫 넷)를 주면 frac 대신 그 몫대로 나눈다 — 합이 1이면 마지막으로 몫이 0보다 큰 태그가 남은 개체를 다 받는다."""
    tag = np.zeros(alive.shape[0], dtype=np.int64)
    idx = rng.permutation(np.flatnonzero(alive))
    if shares is None:
        m = int(round(frac * len(idx)))
        for g in range(1, N_TAG):
            tag[idx[(g - 1) * m:g * m]] = g
        return tag
    sh = [float(x) for x in shares]
    if len(sh) != N_TAG - 1 or min(sh) < 0.0 or sum(sh) > 1.0 + 1e-9:
        raise ValueError("shares는 태그 1~4의 몫 넷(0 이상 · 합 1 이하)이어야 한다")
    sizes = [int(round(x * len(idx))) for x in sh]
    if abs(sum(sh) - 1.0) < 1e-9:
        last = max(g for g in range(N_TAG - 1) if sh[g] > 0.0)
        sizes[last] = len(idx) - (sum(sizes) - sizes[last])
    if min(sizes) < 0 or sum(sizes) > len(idx):       # 반올림이 겹쳐 머릿수를 넘으면 조용히 잘리지 않게 멈춘다
        raise ValueError("shares를 반올림한 무리 크기의 합이 산 개체 수를 넘는다")
    start = 0
    for g in range(1, N_TAG):
        tag[idx[start:start + sizes[g - 1]]] = g
        start += sizes[g - 1]
    return tag


class Hand:
    """움직이기 직전에 태그 붙은 개체의 회전을 바꿔치기한다. fired[g]·armed[g]는 규칙이 걸린/걸릴 수 있던 개체-스텝."""

    def __init__(self, world, design: str, when: str, go: float = 0.0, food_reach: float = np.inf):
        from kkumteul.config import ACT_THRUST, ACT_TURN
        self.world, self.design, self.when, self.go, self.food_reach = world, design, when, go, food_reach
        self.a_thrust, self.a_turn = ACT_THRUST, ACT_TURN
        self.fired = np.zeros(N_TAG)
        self.armed = np.zeros(N_TAG)      # when 조건이 참이던 개체-스텝(태그 0 포함 — 손 안 댄 쪽이 얼마나 자주 그 처지인가)
        self.thrust_armed = np.zeros(N_TAG)
        self.turn_armed = np.zeros(N_TAG)   # 걸릴 수 있던 스텝에 뇌가 낸 |회전|(덮어쓰기 전)
        self.turn_fired = np.zeros(N_TAG)   # 걸린 스텝에 손이 낸 |회전|
        self.calls = 0.0

    def cond(self, s, idx):
        cfg = self.world.cfg
        nsec = cfg.vision_sectors
        # 자는 개체는 뺀다: 엔진이 자는 동안 시야 칸을 0으로 지우고 출력도 0으로 두므로, 안 빼면 자면서 걷게 된다
        c = (np.abs(s.obs[idx, :nsec]).max(axis=1) == 0.0) & (s.asleep[idx] <= 0.0)
        if self.when == "nosense":
            c &= s.obs[idx, 2 * nsec + 6] == 0.0
        return c

    def apply(self, s):
        world, cfg = self.world, self.world.cfg
        w, h = float(cfg.world_w), float(cfg.world_h)
        idx = np.flatnonzero(s.alive)
        if len(idx) == 0:
            return
        tag = np.clip(s.tag[idx], 0, N_TAG - 1)
        c = self.cond(s, idx)
        for g in range(N_TAG):
            m = c & (tag == g)
            self.armed[g] += m.sum()
            self.thrust_armed[g] += float(s.act[idx[m], self.a_thrust].sum())
            self.turn_armed[g] += float(np.abs(s.act[idx[m], self.a_turn]).sum())
        px, py = patch_centers(cfg, world.step_no)
        x, y, hd = s.x[idx].astype(np.float64), s.y[idx].astype(np.float64), s.heading[idx].astype(np.float64)
        targets = {}
        if self.design == "info":
            targets[1] = (px, py, np.inf)
            fa = s.f_alive & (s.f_holder < 0)
            targets[2] = (s.fx[fa].astype(np.float64), s.fy[fa].astype(np.float64), float(self.food_reach))
            targets[3] = ((px + 0.5 * w) % w, (py + 0.5 * h) % h, np.inf)
        else:
            targets[1] = (px, py, np.inf)
            snd = tag == 1
            _, _, dc = nearest_delta(x[snd], y[snd], px, py, w, h)
            calling = np.flatnonzero(snd)[(dc < cfg.patch_sigma) & (s.obs[idx[snd], 2 * cfg.vision_sectors + 6] > 0.0)]
            self.calls += len(calling)
            cx, cy = x[calling], y[calling]
            targets[2] = (cx, cy, float(cfg.hear_range))
            targets[3] = ((cx + 0.5 * w) % w, (cy + 0.5 * h) % h, float(cfg.hear_range))
        for g, (tx, ty, reach) in targets.items():
            m = np.flatnonzero(c & (tag == g))
            if len(m) == 0:
                continue
            dx, dy, d = nearest_delta(x[m], y[m], tx, ty, w, h)
            ok = d < reach
            rows = idx[m[ok]]
            s.act[rows, self.a_turn] = steer(dx[ok], dy[ok], hd[m[ok]], float(cfg.max_turn)).astype(s.act.dtype)
            if self.go > 0.0:
                s.act[rows, self.a_thrust] = np.maximum(s.act[rows, self.a_thrust], self.go)
            self.fired[g] += len(rows)
            self.turn_fired[g] += float(np.abs(s.act[rows, self.a_turn]).sum())
        if self.go > 0.0:                   # 태그 4: 가기만 한다(회전은 뇌 그대로)
            rows = idx[c & (tag == N_TAG - 1)]
            s.act[rows, self.a_thrust] = np.maximum(s.act[rows, self.a_thrust], self.go)
            self.fired[N_TAG - 1] += len(rows)
            self.turn_fired[N_TAG - 1] += float(np.abs(s.act[rows, self.a_turn]).sum())


@contextmanager
def patched_move(hand: Hand):
    """world.step이 부르는 kernels.move 앞에 손 규칙을 끼운다(끝나면 원래대로)."""
    from kkumteul import kernels as k
    real = k.move

    def move(s, fp, ip, basal_mult=1.0):
        hand.apply(s)
        return real(s, fp, ip, basal_mult)

    k.move = move
    try:
        yield
    finally:
        k.move = real


class Tally:
    """스텝마다 무리별 개체-스텝·끼니·섭취·출생·사망을 센다."""

    def __init__(self, s):
        self.astep = np.zeros(N_TAG)
        self.meals = np.zeros(N_TAG)
        self.intake = np.zeros(N_TAG)
        self.births = np.zeros(N_TAG)
        self.deaths = np.zeros(N_TAG)
        self.astep_f = np.zeros(N_TAG)      # 처음 태그를 받은 개체만(새끼 제외)
        self.intake_f = np.zeros(N_TAG)
        self.f_alive, self.f_ids = s.alive.copy(), s.ids.copy()
        # 끼니 사이 간격(같은 개체의 이어진 두 끼 사이 스텝 수): 무리별 개수·합·제곱합. 첫 끼 전과 마지막 끼 뒤는 안 센다
        self.t = 0
        self.last_meal = np.full(s.alive.shape[0], -1, dtype=np.int64)
        self.gap_n = np.zeros(N_TAG)
        self.gap_sum = np.zeros(N_TAG)
        self.gap_sq = np.zeros(N_TAG)
        self.remember(s)

    def gap_stats(self):
        """무리별 (끼니 간격 평균, CV = sd ÷ 평균). 간격이 둘 미만이면 nan."""
        n = np.where(self.gap_n >= 2, self.gap_n, np.nan)
        mean = self.gap_sum / n
        var = np.maximum(self.gap_sq / n - mean * mean, 0.0)
        return mean, np.sqrt(var) / mean

    def founders(self, s):
        return s.alive & self.f_alive & (s.ids == self.f_ids)

    def founders_left(self, s):
        tag, f = np.clip(s.tag, 0, N_TAG - 1), self.founders(s)
        return np.array([int((f & (tag == g)).sum()) for g in range(N_TAG)])

    def remember(self, s):
        self.p_alive, self.p_ids = s.alive.copy(), s.ids.copy()
        self.p_eaten, self.p_tag = s.eaten.copy(), np.clip(s.tag, 0, N_TAG - 1).copy()

    def update(self, s):
        alive = s.alive
        tag = np.clip(s.tag, 0, N_TAG - 1)
        same = alive & self.p_alive & (s.ids == self.p_ids)
        new = alive & ~same
        gone = self.p_alive & ~same
        d = np.where(same, s.eaten - self.p_eaten, np.where(new, s.eaten, 0.0))
        f = self.founders(s)
        self.t += 1
        self.last_meal[~same] = -1          # 칸 주인이 바뀌면 앞 주인의 시계를 지운다
        ate = alive & (s.ate > 0.0)
        again = ate & (self.last_meal >= 0)
        gap = (self.t - self.last_meal).astype(np.float64)
        for g in range(N_TAG):
            m = again & (tag == g)
            self.gap_n[g] += m.sum()
            self.gap_sum[g] += float(gap[m].sum())
            self.gap_sq[g] += float((gap[m] ** 2).sum())
        self.last_meal[ate] = self.t
        for g in range(N_TAG):
            m = alive & (tag == g)
            self.astep_f[g] += (m & f).sum()
            self.intake_f[g] += float(d[m & f].sum())
            self.astep[g] += m.sum()
            self.meals[g] += (s.ate[m] > 0.0).sum()
            self.intake[g] += float(d[m].sum())
            self.births[g] += (new & (tag == g)).sum()
            self.deaths[g] += (gone & (self.p_tag == g)).sum()
        self.remember(s)


def run_rep(path: Path, rep: int, seed: int, design: str = "info", when: str = "nosense", steps: int = 3000,
            burn: int = 200, gap: int = 3000, frac: float = 0.05, go: float = 0.0, reseed: bool = False,
            food_reach: float = np.inf, sets=(), shares=None) -> dict:
    from kkumteul import checkpoint as ckpt

    saved = ckpt.read_config(path)
    over = list(sets) + ([f"seed={seed + rep}"] if reseed else [])
    cfg = saved.with_overrides(over) if over else saved      # --set이 없으면 저장된 설정 그대로
    world, _ = ckpt.load(path, cfg)
    s = world.s
    if world.cfg.norm_enabled or world.cfg.teach_enabled:
        raise ValueError("규범·가르침이 켜진 세계는 태그가 장치에 닿는다(막기 태그·계수표 행) — 이 도구로 재지 않는다")
    world.run(burn + (0 if reseed else rep * gap))
    if int(np.abs(s.tag[s.alive]).max(initial=0)) != 0:
        raise ValueError("체크포인트에 이미 태그가 붙어 있다")
    s.tag[:] = assign_tags(np.random.default_rng(seed + rep), s.alive, frac, shares).astype(s.tag.dtype)
    pop0 = np.array([int((s.alive & (s.tag == g)).sum()) for g in range(N_TAG)])
    hand = Hand(world, design, when, go, food_reach)
    tally = Tally(s)
    food_n, ran = 0.0, 0
    with patched_move(hand):
        for _ in range(steps):
            world.step()
            tally.update(s)
            food_n += float(s.f_alive.sum())
            ran += 1
            if not s.alive.any():
                break
    gap_mean, gap_cv = tally.gap_stats()
    nan_none = lambda v: [None if not math.isfinite(x) else float(x) for x in v]  # noqa: E731 — json에 nan을 안 쓴다
    pop1 = np.array([int((s.alive & (np.clip(s.tag, 0, N_TAG - 1) == g)).sum()) for g in range(N_TAG)])
    bal = world.energy_balance()
    den = bal["spawn"] + bal["inject"]
    a = np.maximum(tally.astep, 1.0)
    af = np.maximum(tally.astep_f, 1.0)
    out = {"rep": rep, "seed": seed + rep, "start_step": int(world.step_no - steps), "design": design, "when": when,
           "pop0": pop0.tolist(), "pop1": pop1.tolist(), "agent_steps": tally.astep.tolist(),
           "meal_rate": (tally.meals / a).tolist(), "intake_rate": (tally.intake / a).tolist(),
           "birth_rate": (tally.births / a).tolist(), "death_rate": (tally.deaths / a).tolist(),
           "intake_rate_f": (tally.intake_f / af).tolist(),
           "founder_surv": (tally.founders_left(s) / np.maximum(pop0, 1)).tolist(),
           "turn_abs_when_armed": (hand.turn_armed / np.maximum(hand.armed, 1.0)).tolist(),
           "turn_abs_fired": (hand.turn_fired / np.maximum(hand.fired, 1.0)).tolist(),
           "armed_frac": (hand.armed / a).tolist(), "fired_frac": (hand.fired / a).tolist(),
           "thrust_when_armed": (hand.thrust_armed / np.maximum(hand.armed, 1.0)).tolist(),
           "calls_per_step": hand.calls / steps, "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0,
           "set": list(sets), "food_alive_mean": food_n / max(ran, 1),
           "meal_size": (tally.intake / np.maximum(tally.meals, 1.0)).tolist(),
           "meal_gap_n": tally.gap_n.tolist(), "meal_gap_mean": nan_none(gap_mean), "meal_gap_cv": nan_none(gap_cv)}
    out.update(contrasts(out))
    return out


def contrasts(r: dict) -> dict:
    """한 판의 대비: 무리 g의 값 / 대조 값 − 1(끼니율·섭취·처음 개체 섭취), 처음 개체가 끝까지 산 몫의 차, 머릿수 로그 성장 차.
    대조는 태그 0(손 안 댐)·태그 3(정보만 뺀 쪽)·태그 4(가기만 하는 쪽, 있을 때)."""
    c = {}
    n = len(r["pop0"])
    refs = {0: range(1, n), 3: (1, 2)}
    if n > 4:
        refs[4] = (1, 2, 3)
    for name in ("meal_rate", "intake_rate", "intake_rate_f"):
        v = r.get(name)
        if v is None:
            continue
        for ref, gs in refs.items():
            for g in gs:
                c[f"{name}_g{g}_vs{ref}"] = v[g] / v[ref] - 1.0 if v[ref] > 0 else None
    if r.get("founder_surv") is not None:
        fs = r["founder_surv"]
        for ref, gs in refs.items():
            for g in gs:
                c[f"fsurv_g{g}_vs{ref}"] = fs[g] - fs[ref]
    gr = [math.log((r["pop1"][g] + 0.5) / (r["pop0"][g] + 0.5)) for g in range(n)]
    for ref, gs in refs.items():
        for g in gs:
            c[f"growth_g{g}_vs{ref}"] = gr[g] - gr[ref]
    return c


def mean_skip_none(rows: list):
    """판마다의 값(숫자 또는 무리별 목록)을 칸마다 평균한다. None인 칸은 그 판만 빼고, 모든 판이 None이면 None."""
    a = np.array([[np.nan if x is None else x for x in np.atleast_1d(np.asarray(r, dtype=object))] for r in rows], dtype=float)
    ok = ~np.isnan(a)
    m = np.where(ok.any(axis=0), np.where(ok, a, 0.0).sum(axis=0) / np.maximum(ok.sum(axis=0), 1), np.nan)
    out = [None if np.isnan(x) else float(x) for x in m]
    return out if np.ndim(rows[0]) else out[0]


def summarize(reps: list[dict], gain: float = 0.02) -> dict:
    """판 간 평균 ± sd(표본). split: |평균| > 2 sd(부호 무관). up: split이고 양(P09 관문은 intake_rate_g2_vs3의 up).
    pass: 손 안 댄 쪽·가기만 하는 쪽 대비 섭취(intake_rate*_vs0·_vs4)에만 — 평균 ≥ gain이고 split(P38 관문)."""
    keys = [k for k in reps[0] if "_vs" in k]
    out = {}
    for key in keys:
        v = np.array([r[key] for r in reps if r[key] is not None], dtype=float)
        if len(v) < 2:
            out[key] = {"n": len(v)}
            continue
        mean, sd = float(v.mean()), float(v.std(ddof=1))
        split = bool(abs(mean) > 2.0 * sd)
        out[key] = {"mean": mean, "sd": sd, "n": len(v), "pos": int((v > 0).sum()), "split": split,
                    "up": bool(split and mean > 0)}
        if key.startswith("intake_rate") and key.endswith(("_vs0", "_vs4")):      # P38 관문은 섭취에만
            out[key]["pass"] = bool(split and mean >= gain)
    for name in ("armed_frac", "fired_frac", "thrust_when_armed", "turn_abs_when_armed", "turn_abs_fired", "meal_rate",
                 "intake_rate", "intake_rate_f", "founder_surv", "birth_rate", "death_rate", "pop1",
                 "food_alive_mean", "meal_size", "meal_gap_n", "meal_gap_mean", "meal_gap_cv"):
        if all(name in r for r in reps):
            out[name] = mean_skip_none([r[name] for r in reps])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--design", choices=("info", "call"), default="info")
    ap.add_argument("--when", choices=("nosense", "noview"), default="nosense")
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=7600)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--burn", type=int, default=200)
    ap.add_argument("--gap", type=int, default=3000)
    ap.add_argument("--frac", type=float, default=0.05)
    ap.add_argument("--go", type=float, default=0.0)
    ap.add_argument("--shares", type=lambda t: [float(x) for x in t.split(",")], default=None, metavar="a,b,c,d",
                    help="태그 1~4의 몫 넷(--frac 대신 — 예: 0,0.02,0,0.98 = 먹이 아는 쪽 0.02 · 나머지는 가기만 하는 쪽)")
    ap.add_argument("--food-reach", type=float, default=float("inf"), help="먹이 아는 쪽이 아는 거리(기본: 제한 없음)")
    ap.add_argument("--reseed", action="store_true")
    ap.add_argument("--set", action="append", default=[], metavar="키=값", help="저장된 설정을 덮어쓴다(여러 번 — 예: food_energy=2)")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    reps = []
    for r in range(a.reps):
        rep = run_rep(a.ckpt, r, a.seed, a.design, a.when, a.steps, a.burn, a.gap, a.frac, a.go, a.reseed, a.food_reach,
                      a.set, a.shares)
        reps.append(rep)
        print(f"판 {r}: 끼니율 {['%.4f' % v for v in rep['meal_rate']]} 걸림 {['%.3f' % v for v in rep['fired_frac']]} "
              f"머릿수 {rep['pop0']} → {rep['pop1']}", file=sys.stderr, flush=True)
        res = {"args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()},
               "groups": GROUPS[a.design], "reps": reps, "summary": summarize(reps) if len(reps) > 1 else {}}
        if a.json:
            a.json.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    sm = res["summary"]
    for key, v in sm.items():
        if isinstance(v, dict) and "mean" in v:
            print(f"{key}: {v['mean']:+.4f} ± {v['sd']:.4f} ({v['pos']}/{v['n']} 양) "
                  f"{('양으로 갈림' if v['up'] else '음으로 갈림') if v['split'] else '못 가름'}"
                  f"{' · P38 관문 통과' if v.get('pass') else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
