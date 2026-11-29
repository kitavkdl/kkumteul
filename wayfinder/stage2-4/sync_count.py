"""때 맞춤이 값을 하는 자리의 0단계 셈(재는 도구 — 엔진을 안 고친다): 지금 무리가 "사냥감 곁 신호 울림의 겹침" 규칙에서
무엇을 얻었을지, 그 규칙에서 박자 맞춤이 횟수와 갈리는지를 센다. 설계 `docs/superpowers/specs/2026-11-29-sync-prey-design.md`.

    PYTHONPATH=. python wayfinder/stage2-4/sync_count.py <체크포인트.npz> --reps 6 --seed 9100 --steps 3000 --burn 200 --json <파일>

체크포인트를 씨앗만 바꿔 읽고 burn 스텝 예열한 뒤 steps 스텝 동안 세계를 그냥 굴리며(아무것도 안 바꾼다) 스텝마다 모든 자리의
신호 · 번호 · 사냥감까지의 거리를 기록한다. 팔(--arms): keep 그대로 · perm 듣기 입력을 개체끼리 섞음(`phase_sync`와 같은 길).

낱말
    울림 P[i, t]   같은 개체가 t−1에 신호 ≤ 0, t에 신호 > 0 (채널마다). 막 태어난 스텝은 울림이 아니다.
    곁 n[j, t]     사냥감 j의 거리 r(8 · 16 · 24) 안에 산 개체 수. k[j, t] = 그 가운데 t에 울린 수.
    문턱(rule)     m2 · m3: k ≥ 2 · 3.  f50 · f60 · f66 · f75: k ≥ max(2, ⌈몫 × n⌉) — 곁 인원에 견준 몫.
                   매끄러운 꼴(울림 하나의 값이 0~1): s50 = 울린 몫이 절반을 넘는 만큼 (2k/n − 1, k ≥ 2) ·
                   lin = 같이 울린 남의 몫 ((k − 1)/(n − 1)).
    한 입          (사냥감, 스텝)마다 울린 개체 수 k × 값의 합(문턱 꼴은 값이 0 아니면 1). events = 값이 난 (사냥감, 스텝) 수. 둘 다 1,000스텝당.

재는 것(채널 × 거리마다)
가. 지금 무리가 얻었을 값: events_k · bites_k(전체 개체로) · bites_per_agent_k(개체-스텝 1,000당 — 끼니율과 견준다).
나. 지금의 결이 값으로 바뀌는 몫: 산 구간이 min_len 이상인 개체(elig)만으로 다시 센 한 입 ÷ 대조의 한 입.
    far 대조  개체마다 울림 열을 자기 산 구간 안에서 shift_min 이상 돌려 민다(횟수는 그대로, 때와 자리의 짝이 깨진다).
    jit 대조  개체마다 ±1..jitter 스텝만 돌려 민다(사냥감 곁이라는 자리는 거의 그대로, 박자만 흩어진다).
    ex_far = 실제 ÷ far − 1, ex_jit = 실제 ÷ jit − 1 (대조는 draws번 뽑아 평균).
다. 이 규칙에서 박자 맞춤이 횟수와 갈리는가(가상 무리 — 기록한 곁 인원 n 위에서 식으로): 곁의 모두가 두 스텝에 한 번 울린다고 칠 때
    rand  박자가 개체마다 무작위(스텝마다 저마다 1/2)일 때 한 입의 기대 = Σ E[k·1(k ≥ 문턱)], k ~ Bin(n, 1/2)
    sync  모두 같은 박자일 때 = Σ n/2 (n ≥ 문턱인 곳)
    (매끄러운 꼴 s50 · lin은 1(·) 자리에 울림 하나의 값을 넣어 같은 식으로 센다 — `ebin`.)
    sync_over_rand가 1에 가까우면 그 문턱에서는 "횟수만 올린 쪽"과 "박자 맞춘 쪽"이 안 갈린다.
라. 뒤처짐별 짝 수(같은 사냥감 곁, 스텝 t 기준): i는 t에, j(≠ i)는 t−lag에 울린 순서쌍의 수(lag 0 · 1 · 2), 같은 far · jit 대조와 그 비.
    lag 0이 대조보다 많으면 지금 결이 같은 스텝 겹침 쪽, lag 1이 많으면 한 스텝 어긋난 쪽이다.
    same_share = lag 0 짝 ÷ (lag 0 + lag 1 짝) — 곁 짝의 박자(짝·홀) 일치율. d_far · d_jit = 실제 − 대조.
    flip(문턱마다) = 곁에서 난 울림 가운데 겹침을 얻은 몫(got) · 한 스텝 늦게 울렸다면 얻었을 몫(alt) · gain · loss.
바. 손 팔의 기대(식으로 — 기록한 곁 인원 분포와 곁에서의 울림 비율 ρ 위에서, 개체들이 서로 독립이라고 치고): arm[문턱]
    clock_φ   무리의 몫 φ가 세계 시계의 짝수 스텝에 울리고 나머지는 ρ로 울릴 때, 손 개체 하나가 얻는 한 입(개체 1,000스텝당)
    rand_φ    같은 몫이 스텝마다 저마다 ½로 울릴 때(횟수만 올린 쪽)
    lone_res · lone_half   남들이 모두 ρ로 울리는 곳에서 한 개체가 ρ로 · ½로 울릴 때 얻는 한 입(첫걸음 "더 자주 울리기"의 크기)
    near_pulses_per_agent_k   곁에서 난 울림(개체 1,000스텝당) — flip의 gain과 곱하면 첫걸음 "한 스텝 옮기기"의 위 끝이다.
마. 곁 인원 분포(n_hist — 판마다, 요약에는 안 넣는다) · 울림 비율(전체 · 사냥감 곁) · 잠에서 깨며 난 울림의 몫 · 짝수 스텝 몫 · 끼니율 · 사냥감 몸 에너지.

한계: 서술용이다(판정 아님). 대조는 울림 "횟수"만 지킨다. 가상 무리는 지금 곁에 모이는 꼴이 규칙을 켠 뒤에도 같다고 친 것이다.
씨앗만 바꿔 읽으면 먹이 자리가 옮겨진다(예열로 덜어 낸다). 한 개체가 사냥감 둘의 곁이면 둘에서 다 센다.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import convention as cv  # noqa: E402
import phase_sync as ps  # noqa: E402

RANGES = (8.0, 16.0, 24.0)
RULES = ("m2", "m3", "f50", "f60", "f66", "f75", "s50", "lin")
PHIS = (0.125, 0.25, 0.5, 1.0)
LAGS = (0, 1, 2)
SPLIT = ("ex_far", "ex_jit", "d", "d_far", "d_jit")


# ---------------------------------------------------------------- 셈(합성 자료로 시험한다)
def pulses(sig: np.ndarray, ids: np.ndarray) -> np.ndarray:
    """[자리, 스텝] 신호 · 번호(−1 = 빈 자리) → 울림. 같은 개체가 앞 스텝 ≤ 0, 이번 스텝 > 0."""
    p = np.zeros(sig.shape, bool)
    same = (ids[:, 1:] == ids[:, :-1]) & (ids[:, 1:] >= 0)
    p[:, 1:] = same & (sig[:, :-1] <= 0.0) & (sig[:, 1:] > 0.0)
    return p


def threshold(n: np.ndarray, rule: str) -> np.ndarray:
    """곁 인원 n → 그 문턱에서 겹침이 되려면 울려야 하는 수."""
    n = np.asarray(n)
    if rule[0] == "m":
        return np.full(n.shape, int(rule[1:]), np.int64)
    if rule[0] == "f":
        return np.maximum(2, np.ceil(int(rule[1:]) / 100.0 * n - 1e-9).astype(np.int64))
    raise ValueError(rule)


def weight(k: np.ndarray, n: np.ndarray, rule: str) -> np.ndarray:
    """울린 수 k · 곁 수 n → 그 스텝에 울린 개체 하나가 얻는 값(0~1). 문턱 꼴(m · f)은 넘으면 1, 매끄러운 꼴은 몫."""
    k, n = np.asarray(k), np.asarray(n)
    if rule == "s50":                                    # 울린 몫이 절반을 넘는 만큼(둘 이상 울려야)
        w = np.clip(2.0 * k / np.maximum(n, 1) - 1.0, 0.0, 1.0)
        return np.where((k >= 2) & (n >= 2), w, 0.0)
    if rule == "lin":                                    # 같이 울린 남의 몫
        w = np.clip((k - 1.0) / np.maximum(n - 1, 1), 0.0, 1.0)
        return np.where((k >= 2) & (n >= 2), w, 0.0)
    return (k >= threshold(n, rule)).astype(np.float64)


def _graded(rule: str) -> bool:
    return rule in ("s50", "lin")


def bites(k: np.ndarray, n: np.ndarray, rule: str) -> tuple[int, float]:
    """울린 수 k · 곁 수 n([사냥감, 스텝]) → (값이 난 사냥감-스텝 수, 한 입 수 = Σ k × 값)."""
    w = weight(k, n, rule)
    bt = float((k * w).sum())
    return int((w > 0).sum()), (bt if _graded(rule) else int(round(bt)))


def flip_table(k: np.ndarray, n: np.ndarray, rule: str) -> dict:
    """곁에서 난 울림마다: 그 스텝에 얻은 값(got) · 한 스텝 늦게 울렸다면 얻었을 값(alt — 그 개체를 t+1의 울린 수에 더해 본다).
    k · n은 [사냥감, 스텝]. 마지막 스텝의 울림은 뺀다. gain = 옮겨서 느는 값, loss = 옮겨서 주는 값(울림 하나당 평균 —
    문턱 꼴에서는 "못 얻었는데 옮기면 얻음" · "얻었는데 옮기면 잃음"의 몫과 같다)."""
    got = weight(k[:, :-1], n[:, :-1], rule)
    alt = weight(k[:, 1:] + 1, n[:, 1:], rule)
    w = k[:, :-1].astype(np.float64)
    tot = float(w.sum())
    if tot <= 0:
        return {"got": None, "alt": None, "gain": None, "loss": None}
    return {"got": float((w * got).sum() / tot), "alt": float((w * alt).sum() / tot),
            "gain": float((w * np.maximum(alt - got, 0.0)).sum() / tot),
            "loss": float((w * np.maximum(got - alt, 0.0)).sum() / tot)}


_PMF: dict = {}


def _pmf(n: int, p: float) -> np.ndarray:
    """Bin(n, p)의 확률 [0..n]."""
    key = (n, round(p, 12))
    if key not in _PMF:
        kk = np.arange(n + 1)
        if p <= 0.0:
            v = (kk == 0).astype(np.float64)
        elif p >= 1.0:
            v = (kk == n).astype(np.float64)
        else:
            lg = np.array([math.lgamma(x + 1.0) for x in range(n + 1)])
            v = np.exp(lg[n] - lg[kk] - lg[n - kk] + kk * math.log(p) + (n - kk) * math.log1p(-p))
        _PMF[key] = v
    return _PMF[key]


def ebin(n: int, p: float, rule: str) -> float:
    """곁 n명이 저마다 확률 p로 울릴 때 한 (사냥감, 스텝)의 한 입 기대 = E[K × 값(K, n)], K ~ Bin(n, p)."""
    if n <= 0:
        return 0.0
    kk = np.arange(n + 1)
    return float((_pmf(n, p) * kk * weight(kk, np.full(n + 1, n), rule)).sum())


def arm_expect(n: int, phi: float, rho: float, rule: str, kind: str) -> tuple[float, float]:
    """곁 n명이 저마다 확률 φ로 손 개체이고 나머지는 스텝마다 ρ로 울릴 때, 한 (사냥감, 스텝)에서 (손 쪽 · 나머지 쪽)이 얻는 한 입의 기대.
    clock: 손은 짝수 스텝에 모두 울린다(스텝의 절반) · rand: 손은 스텝마다 저마다 ½. 값은 울린 수의 합에만 달려 있어
    울린 수 K ~ Bin(n, 손 울림 확률 + 나머지 울림 확률), 그 가운데 손의 몫은 확률의 비다."""
    pb = (1.0 - phi) * rho
    if kind == "clock":
        pa = phi
        on = ebin(n, pa + pb, rule)
        hand = 0.5 * on * (pa / (pa + pb) if pa + pb > 0 else 0.0)
        rest = 0.5 * on * (pb / (pa + pb) if pa + pb > 0 else 0.0) + 0.5 * ebin(n, pb, rule)
        return hand, rest
    if kind == "rand":
        pa = 0.5 * phi
        e = ebin(n, pa + pb, rule)
        tot = pa + pb
        return (e * pa / tot if tot > 0 else 0.0), (e * pb / tot if tot > 0 else 0.0)
    raise ValueError(kind)


def lone(n: int, q: float, rho: float, rule: str) -> float:
    """곁 n명 가운데 한 개체가 스텝마다 q로 울리고 남은 n − 1명은 ρ로 울릴 때, 그 개체가 곁에 있는 한 스텝에 얻는 값의 기대."""
    if n < 2:
        return 0.0
    jj = np.arange(n)
    return float(q * (_pmf(n - 1, rho) * weight(jj + 1, np.full(n, n), rule)).sum())


def virtual(n: np.ndarray, rule: str) -> tuple[float, float]:
    """곁의 모두가 두 스텝에 한 번 울린다고 칠 때 한 입의 기대 합: (박자 무작위, 모두 같은 박자)."""
    n = np.asarray(n).ravel()
    rand = sync = 0.0
    for nv, cnt in zip(*np.unique(n, return_counts=True)):
        nv, cnt = int(nv), int(cnt)
        rand += cnt * ebin(nv, 0.5, rule)
        sync += cnt * 0.5 * ebin(nv, 1.0, rule)
    return rand, sync


def arm_table(hist: np.ndarray, rho: float, agent_steps: int, rule: str, phis=PHIS) -> dict:
    """곁 인원 분포 hist[n] = (사냥감, 스텝) 수 → 손 팔의 기대 한 입(손 개체 1,000스텝당)과 한 개체의 첫걸음."""
    out = {}
    nz = [(int(nv), float(c)) for nv, c in enumerate(hist) if c > 0 and nv >= 2]
    per = 1000.0 / max(1, agent_steps)
    for phi in phis:
        for kind in ("clock", "rand"):
            tot = sum(c * arm_expect(nv, phi, rho, rule, kind)[0] for nv, c in nz)
            out[f"{kind}_{phi:g}"] = tot * per / phi
    out["lone_res"] = sum(c * nv * lone(nv, rho, rho, rule) for nv, c in nz) * per
    out["lone_half"] = sum(c * nv * lone(nv, 0.5, rho, rule) for nv, c in nz) * per
    return out


def count_near(p: np.ndarray, near: np.ndarray) -> np.ndarray:
    """울림 p[자리, 스텝] · 곁 near[사냥감, 자리, 스텝] → k[사냥감, 스텝]."""
    return (near & p[None]).sum(1, dtype=np.int64)


def lag_pairs(p: np.ndarray, near: np.ndarray, ids: np.ndarray, lag: int) -> int:
    """한 사냥감(near[자리, 스텝])의 곁에서 i는 t에, j(≠ i)는 t−lag에 울린 순서쌍 수. 둘 다 t에 곁이고 j는 그사이 같은 개체."""
    a = p & near
    if lag == 0:
        b = a
    else:
        b = np.zeros_like(p)
        b[:, lag:] = p[:, :-lag] & (ids[:, lag:] == ids[:, :-lag])
        b &= near
    return int((a.sum(0, dtype=np.int64) * b.sum(0, dtype=np.int64)).sum() - (a & b).sum())


def segments(ids: np.ndarray, min_len: int) -> list:
    """(자리, 처음, 끝) — 한 개체가 이어 산 구간 가운데 min_len 스텝 이상."""
    segs = []
    for s in range(ids.shape[0]):
        row = ids[s]
        if (row >= 0).sum() < min_len:
            continue
        cut = np.flatnonzero(row[1:] != row[:-1]) + 1
        starts = np.concatenate([[0], cut])
        ends = np.concatenate([cut, [len(row)]]) - 1
        for a, b in zip(starts, ends):
            if row[a] >= 0 and b - a + 1 >= min_len:
                segs.append((s, int(a), int(b)))
    return segs


def roll_control(p: np.ndarray, segs: list, rng, kind: str, shift_min: int = 100, jitter: int = 20) -> np.ndarray:
    """구간마다 울림 열을 그 구간 안에서 돌려 민 것. far: shift_min 이상(끝에서도 shift_min 이상) · jit: ±1..jitter."""
    out = np.zeros_like(p)
    for s, a, b in segs:
        length = b - a + 1
        if kind == "far":
            k = int(rng.integers(shift_min, length - shift_min + 1))
        elif kind == "jit":
            k = int(rng.integers(1, jitter + 1)) * (1 if rng.random() < 0.5 else -1)
        else:
            raise ValueError(kind)
        out[s, a:b + 1] = np.roll(p[s, a:b + 1], k)
    return out


def _ratio(a: float, b: float):
    return None if b <= 0 else a / b


def analyze(P: np.ndarray, ids: np.ndarray, dist: np.ndarray, rng, ranges=RANGES, rules=RULES, lags=LAGS,
            min_len: int = 300, shift_min: int = 100, jitter: int = 20, draws: int = 5) -> dict:
    """P[채널, 자리, 스텝] 울림 · ids[자리, 스텝] · dist[사냥감, 자리, 스텝](없는 사냥감 · 빈 자리는 inf) → 가~마의 셈."""
    if min_len < 2 * shift_min + 1:
        raise ValueError("min_len은 2 × shift_min보다 커야 한다(far 대조가 돌려 밀 자리가 없다)")
    n_ch, n_slots, T = P.shape
    per_k = 1000.0 / max(1, T - 1)
    alive = ids >= 0
    agent_steps = int(alive[:, 1:].sum())
    segs = segments(ids, min_len)
    elig = np.zeros((n_slots, T), bool)
    for s, a, b in segs:
        elig[s, a:b + 1] = True
    out = {"agent_steps": agent_steps, "n_segments": len(segs),
           "elig_frac": float(elig.sum() / max(1, alive.sum())), "near": {}, "n_hist": {}, "ch": {}}
    prey_on = np.isfinite(dist).any(1)                       # [사냥감, 스텝] 그 스텝에 사냥감이 있었나
    nears, ns = {}, {}
    for r in ranges:
        near = dist <= r
        n = near.sum(1, dtype=np.int64)
        nears[r], ns[r] = near, n
        v = n[prey_on]
        q = np.percentile(v, (10, 50, 90)).tolist() if len(v) else [None] * 3
        out["near"][f"{r:g}"] = {"mean": float(v.mean()) if len(v) else None, "q10": q[0], "q50": q[1], "q90": q[2],
                                 "ge2": float((v >= 2).mean()) if len(v) else None,
                                 "ge3": float((v >= 3).mean()) if len(v) else None}
        out["n_hist"][f"{r:g}"] = np.bincount(v).tolist() if len(v) else []
    out["prey_steps_k"] = float(prey_on.sum() * per_k)
    for c in range(n_ch):
        p = P[c]
        pe = p & elig
        ctl = {kind: [roll_control(pe, segs, rng, kind, shift_min, jitter) for _ in range(draws)] for kind in ("far", "jit")}
        n_p = int(p.sum())
        oc = {"pulse_rate": n_p / max(1, agent_steps), "r": {}}
        for r in ranges:
            near, n = nears[r], ns[r]
            any_near = near.any(0)
            orr = {"pulse_rate_near": float((p & any_near).sum() / max(1, any_near[:, 1:].sum())), "rule": {}, "virt": {},
                   "pairs": {}, "arm": {}}
            k_real, k_el = count_near(p, near), count_near(pe, near)
            orr["near_pulses_per_agent_k"] = float(k_real.sum() * 1000.0 / max(1, agent_steps))
            k_ctl = {kind: [count_near(x, near) for x in xs] for kind, xs in ctl.items()}
            for rule in rules:
                ev, bt = bites(k_real, n, rule)
                el = bites(k_el, n, rule)[1]
                far = float(np.mean([bites(k, n, rule)[1] for k in k_ctl["far"]]))
                jit = float(np.mean([bites(k, n, rule)[1] for k in k_ctl["jit"]]))
                rf, rj = _ratio(el, far), _ratio(el, jit)
                orr["rule"][rule] = {"events_k": ev * per_k, "bites_k": bt * per_k,
                                     "bites_per_agent_k": bt * 1000.0 / max(1, agent_steps),
                                     "elig_bites_k": el * per_k, "far_bites_k": far * per_k, "jit_bites_k": jit * per_k,
                                     "ex_far": None if rf is None else rf - 1.0, "ex_jit": None if rj is None else rj - 1.0}
                orr["rule"][rule]["flip"] = flip_table(k_real, n, rule)
                vr, vs = virtual(n[prey_on], rule)
                orr["virt"][rule] = {"rand_k": vr * per_k, "sync_k": vs * per_k, "sync_over_rand": _ratio(vs, vr)}
                orr["arm"][rule] = arm_table(out["n_hist"][f"{r:g}"], orr["pulse_rate_near"], agent_steps, rule)
            for lag in lags:
                real = sum(lag_pairs(pe, near[j], ids, lag) for j in range(near.shape[0]))
                far = float(np.mean([sum(lag_pairs(x, near[j], ids, lag) for j in range(near.shape[0])) for x in ctl["far"]]))
                jit = float(np.mean([sum(lag_pairs(x, near[j], ids, lag) for j in range(near.shape[0])) for x in ctl["jit"]]))
                rf, rj = _ratio(real, far), _ratio(real, jit)
                orr["pairs"][str(lag)] = {"real_k": real * per_k, "far_k": far * per_k, "jit_k": jit * per_k,
                                          "ex_far": None if rf is None else rf - 1.0, "ex_jit": None if rj is None else rj - 1.0}
            p0, p1 = orr["pairs"].get("0"), orr["pairs"].get("1")
            if p0 and p1:                                    # 곁 짝의 박자 일치율: 같은 스텝 짝 ÷ (같은 스텝 + 한 스텝 어긋난 짝)
                sh = {x: _ratio(p0[f"{x}_k"], p0[f"{x}_k"] + p1[f"{x}_k"]) for x in ("real", "far", "jit")}
                orr["same_share"] = dict(sh, d_far=None if None in (sh["real"], sh["far"]) else sh["real"] - sh["far"],
                                         d_jit=None if None in (sh["real"], sh["jit"]) else sh["real"] - sh["jit"])
            oc["r"][f"{r:g}"] = orr
        out["ch"][str(c)] = oc
    return out


# ---------------------------------------------------------------- 실행
def run_rep(path: Path, seed: int, arm: str = "keep", steps: int = 3000, burn: int = 200, min_len: int = 300,
            shift_min: int = 100, jitter: int = 20, draws: int = 5) -> dict:
    from kkumteul import animals as an
    from kkumteul import checkpoint as ckpt

    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    if not cfg.social_enabled or not cfg.prey_enabled:
        raise ValueError("신호(social)와 사냥감(prey)이 둘 다 켜진 세계여야 한다")
    g = np.random.default_rng([seed, 5151])              # 듣기 섞기(phase_sync와 같은 흐름)
    ana = np.random.default_rng([seed, 7373])

    def hear():
        if arm != "perm":
            return
        for ch in range(s.sig.shape[1]):
            mask = s.alive & (s.asleep <= 0.0) & (s.sig[:, ch] != 0.0)
            cv.scramble_heard(s.sig[:, ch], mask, "perm", g)

    t0 = time.time()
    for _ in range(burn):
        world.step()
        hear()
    n_slots, n_ch, K = len(s.alive), s.sig.shape[1], int(cfg.n_prey)
    P = np.zeros((n_ch, n_slots, steps), bool)
    ids = np.full((n_slots, steps), -1, np.int32)
    dist = np.full((K, n_slots, steps), np.inf, np.float16)
    w, h = float(cfg.world_w), float(cfg.world_h)
    p_ids, p_alive = s.ids.copy(), s.alive.copy()
    p_sig, p_asleep, p_eaten = s.sig.copy(), s.asleep.copy(), s.eaten.copy()      # perm 팔: 섞기 전에 낸 값은 아래에서 따로 든다
    n_wake = np.zeros(n_ch, np.int64)
    n_even = np.zeros(n_ch, np.int64)
    n_near_p = np.zeros(n_ch, np.int64)
    meals = intake = prey_e = prey_n = 0.0
    r_max = max(RANGES)
    for t in range(steps):
        world.step()
        alive = s.alive.copy()
        same = alive & p_alive & (s.ids == p_ids)
        ids[:, t] = np.where(alive, s.ids, -1)
        pj = np.flatnonzero(s.an_alive & (s.an_kind == an.ANIMAL_PREY))
        if len(pj) > K:
            raise ValueError(f"사냥감이 n_prey({K})보다 많다: {len(pj)}")
        near_any = np.zeros(n_slots, bool)
        for col, j in enumerate(pj):
            dx = np.abs(s.x - s.an_x[j])
            dy = np.abs(s.y - s.an_y[j])
            d = np.hypot(np.minimum(dx, w - dx), np.minimum(dy, h - dy))
            dist[col, :, t] = np.where(alive, np.minimum(d, 30000.0), np.inf)
            near_any |= alive & (d <= r_max)
        even = int(world.step_no) % 2 == 0
        for c in range(n_ch):
            pc = same & (p_sig[:, c] <= 0.0) & (s.sig[:, c] > 0.0)
            P[c, :, t] = pc
            if t > 0:                                        # 첫 스텝은 아래에서 뺀다
                n_wake[c] += int((pc & (p_asleep > 0.0)).sum())
                npn = int((pc & near_any).sum())
                n_near_p[c] += npn
                n_even[c] += npn if even else 0
        meals += float((s.ate[alive] > 0.0).sum())
        intake += float(np.where(same, s.eaten - p_eaten, np.where(alive, s.eaten, 0.0))[alive].sum())
        prey_e += float(s.an_energy[pj].sum())
        prey_n += len(pj)
        p_ids, p_alive = s.ids.copy(), alive
        p_sig, p_asleep, p_eaten = s.sig.copy(), s.asleep.copy(), s.eaten.copy()   # 낸 값 그대로(섞기 앞)
        hear()
    if steps:
        P[:, :, 0] = False                  # 첫 스텝의 "앞 스텝"은 예열 끝(perm 팔에서는 섞인 값)이라 뺀다 — analyze의 개체-스텝 셈과도 맞는다
    t_run = time.time() - t0
    out = analyze(P, ids, dist, ana, min_len=min_len, shift_min=shift_min, jitter=jitter, draws=draws)
    a_steps = max(1, int((ids >= 0).sum()))
    out.update({"seed": seed, "arm": arm, "pop": int(s.alive.sum()), "n_slots": n_slots,
                "meal_rate_k": meals * 1000.0 / a_steps, "intake_rate_k": intake * 1000.0 / a_steps,
                "prey_n_mean": prey_n / max(1, steps), "prey_energy_mean": prey_e / max(1.0, prey_n),
                "t_run_s": t_run, "t_total_s": time.time() - t0})
    for c in range(n_ch):
        oc = out["ch"][str(c)]
        tot = max(1, int(P[c].sum()))
        oc["wake_share"] = float(n_wake[c] / tot)
        oc["even_share_near"] = float(n_even[c] / max(1, n_near_p[c]))
        oc["parity_bias_near"] = abs(oc["even_share_near"] - 0.5)
    return out


def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def tree_diff(a, b):
    """같은 꼴의 중첩 dict 둘 → 숫자 잎마다 a − b를 {"d": 값}으로(한쪽이 없으면 뺀다)."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = {}
        for k in a:
            if k in b:
                v = tree_diff(a[k], b[k])
                if v is not None:
                    out[k] = v
        return out or None
    if _num(a) and _num(b):
        return {"d": a - b}
    return None


def build_summary(reps: list, arms) -> dict:
    drop = ("seed", "arm", "t_run_s", "t_total_s", "n_slots", "n_hist")
    out = {}
    for arm in arms:
        rs = [{k: v for k, v in r.items() if k not in drop} for r in reps if r["arm"] == arm]
        if rs:
            out[arm] = ps.summarize(rs, SPLIT)
    by = {(r["seed"], r["arm"]): r for r in reps}
    d = []
    for sd in sorted({r["seed"] for r in reps}):
        a, b = by.get((sd, "keep")), by.get((sd, "perm"))
        if a is not None and b is not None:
            v = tree_diff({"ch": a["ch"], "near": a["near"]}, {"ch": b["ch"], "near": b["near"]})
            if v:
                d.append(v)
    if d:
        out["keep_minus_perm"] = ps.summarize(d, SPLIT)
    return out


def _fmt(v: dict | None, pct: bool = False) -> str:
    if not v or "mean" not in v:
        return "—"
    m, sd = v["mean"], v.get("sd", 0.0)
    s = f"{m * 100:+.1f}% ± {sd * 100:.1f}%" if pct else f"{m:.4g} ± {sd:.2g}"
    if "split" in v:
        s += f"({'가름' if v['split'] else '못 가름'}, {v['pos']}/{v['n']} 양)"
    return s


def _g(d, *keys):
    """중첩 dict에서 열쇠를 따라 내려간다 — 중간에 없으면 None(요약은 값이 없는 잎을 뺀다)."""
    for k in keys:
        if not isinstance(d, dict) or k not in d:
            return None
        d = d[k]
    return d


def print_summary(sm: dict, out=None) -> None:
    out = out or sys.stdout
    for arm in ("keep", "perm"):
        a = sm.get(arm)
        if not a:
            continue
        print(f"[{arm}] 개체 {_fmt(_g(a, 'pop'))} · 끼니(개체 1,000스텝당) {_fmt(_g(a, 'meal_rate_k'))} · 사냥감 "
              f"{_fmt(_g(a, 'prey_n_mean'))}마리 몸 {_fmt(_g(a, 'prey_energy_mean'))}", file=out)
        for r, v in a.get("near", {}).items():
            print(f"  곁 {r}: 평균 {_fmt(_g(v, 'mean'))}명 · 중앙 {_fmt(_g(v, 'q50'))} · 둘 이상 {_fmt(_g(v, 'ge2'))} · 셋 이상 "
                  f"{_fmt(_g(v, 'ge3'))}", file=out)
        for c, oc in a.get("ch", {}).items():
            print(f"  채널 {c}: 울림(개체-스텝당) {_fmt(_g(oc, 'pulse_rate'))} · 잠 깸 몫 {_fmt(_g(oc, 'wake_share'))} · "
                  f"짝수 스텝 쏠림 {_fmt(_g(oc, 'parity_bias_near'))}", file=out)
            for r, orr in oc.get("r", {}).items():
                print(f"    곁 {r}: 곁에서의 울림 {_fmt(_g(orr, 'pulse_rate_near'))}", file=out)
                for rule in RULES:
                    x = _g(orr, "rule", rule) or {}
                    print(f"      {rule}: 겹친 스텝 {_fmt(_g(x, 'events_k'))} · 한 입 {_fmt(_g(x, 'bites_k'))}(1,000스텝당) · 개체당 "
                          f"{_fmt(_g(x, 'bites_per_agent_k'))} · far 대비 {_fmt(_g(x, 'ex_far'), True)} · jit 대비 "
                          f"{_fmt(_g(x, 'ex_jit'), True)} · 가상 같은 박자 ÷ 무작위 {_fmt(_g(orr, 'virt', rule, 'sync_over_rand'))}",
                          file=out)
                print("      짝(뒤처짐 0·1·2) far 대비: " + " · ".join(_fmt(_g(orr, "pairs", str(g), "ex_far"), True) for g in LAGS)
                      + " / jit 대비: " + " · ".join(_fmt(_g(orr, "pairs", str(g), "ex_jit"), True) for g in LAGS), file=out)
                print(f"      박자 일치율 {_fmt(_g(orr, 'same_share', 'real'))} (far 대비 {_fmt(_g(orr, 'same_share', 'd_far'), True)} · "
                      f"jit 대비 {_fmt(_g(orr, 'same_share', 'd_jit'), True)}) · m2 울림 가운데 얻음 "
                      f"{_fmt(_g(orr, 'rule', 'm2', 'flip', 'got'))} · 한 스텝 늦췄다면 {_fmt(_g(orr, 'rule', 'm2', 'flip', 'alt'))}",
                      file=out)
    km = sm.get("keep_minus_perm") or {}
    for c, oc in km.get("ch", {}).items():
        for r, orr in oc.get("r", {}).items():
            print(f"[keep − perm] 채널 {c} 곁 {r}: 짝 jit 대비(뒤처짐 0·1·2) "
                  + " · ".join(_fmt(_g(orr, "pairs", str(g), "ex_jit", "d"), True) for g in LAGS)
                  + " · far 대비 " + " · ".join(_fmt(_g(orr, "pairs", str(g), "ex_far", "d"), True) for g in LAGS)
                  + " · 박자 일치율 " + _fmt(_g(orr, "same_share", "real", "d"), True), file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=9100)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--burn", type=int, default=200)
    ap.add_argument("--min-len", type=int, default=300)
    ap.add_argument("--shift-min", type=int, default=100)
    ap.add_argument("--jitter", type=int, default=20)
    ap.add_argument("--draws", type=int, default=5)
    ap.add_argument("--arms", default="keep,perm")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    arms = [x for x in a.arms.split(",") if x]
    reps, out = [], {}
    for r in range(a.reps):
        for arm in arms:
            rep = run_rep(a.ckpt, a.seed + r, arm, a.steps, a.burn, a.min_len, a.shift_min, a.jitter, a.draws)
            reps.append(rep)
            print(f"판 {r} 팔 {arm}: 개체 {rep['pop']} · 걸린 시간 {rep['t_total_s']:.0f}s(굴리기 {rep['t_run_s']:.0f}s)",
                  file=sys.stderr, flush=True)
            out = {"ckpt": a.ckpt.name, "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()},
                   "reps": reps, "summary": build_summary(reps, arms)}
            if a.json:
                a.json.parent.mkdir(parents=True, exist_ok=True)
                a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    print_summary(out.get("summary", {}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
