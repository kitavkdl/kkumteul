"""신호의 시간 결 읽기(재는 도구 — 서술용, 판정 아님): 개체의 신호가 시간으로 뛰는가, 이웃끼리 뛰는 때가 맞는가.

    PYTHONPATH=. python wayfinder/stage2-4/phase_sync.py <체크포인트.npz> --reps 6 --seed 8700 --steps 3000 --burn 200 --json <파일>

체크포인트를 씨앗만 바꿔 읽고(`bind_ladder.run_rep`와 같은 길) burn 스텝 예열한 뒤 steps 스텝 동안 세계를 그냥 굴리며(아무것도
안 바꾼다) 스텝마다 모든 자리의 신호 채널 값 · 번호 · 자리 · 잠 여부를 기록한다. 자리(slot)는 개체가 사는 동안 안 바뀐다.
팔(--arms): keep 그대로 · perm 듣기 입력을 개체끼리 섞음(`convention.scramble_heard`, 깬 개체 가운데 그 채널이 0이 아닌 개체끼리 채널마다,
스텝마다 기록한 *뒤* 섞으므로 기록은 낸 값 그대로). perm 팔은 예열 때부터 섞는다.

가. 개체 안의 시간 결(채널마다) — 산 구간이 min_len 스텝 이상인 개체(최대 max_agents, 무작위 표본)의 값 시계열 x
    acf(k)   = Σ_t (x_t − x̄)(x_{t+k} − x̄) / Σ_t (x_t − x̄)²        k = 1·2·5·10·20·50 (분산 0이면 뺀다 = n_const)
    flips    = 0이 아닌 값만 이어 본 부호가 바뀐 횟수 ÷ (L − 1) × 1000      (0은 부호를 넘기지 않고 건너뛴다)
    peak     = max_{f>0} P_f / Σ_{f>0} P_f,  P = |rfft(x − x̄)|²              주기 세기(0 주파수 제외)
    같은 시계열을 시간 순서로 무작위 섞은 것(개체마다 한 번)의 같은 값 shuf, 차 = 개체별 (실제 − shuf)의 평균과 사분위(10·50·90%).
나. 이웃 사이 때 맞춤(채널마다) — 듣는 거리(cfg.hear_range, 둥근 세계) 안에 함께 있던 쌍(쌍 해시로 솎아 표본 추출,
    함께 있던 스텝 ≥ min_pair, 최대 max_pairs)의 변화량 Δ_t = sig_t − sig_{t−1}(같은 개체가 이어 산 구간 안만)
    r(τ) = Pearson( Δa[t], Δb[t+τ] )  — t와 t+τ 둘 다 함께 있던 스텝만, 표본 20 미만이나 분산 0이면 뺀다. τ = 0·±1·±2·±5.
    real  실제 쌍 · shift(대조 1) b의 산 구간 시계열을 그 안에서 shift_min(100) 이상 무작위로 돌려 민 것(a는 그대로) ·
    far(대조 2) 곁에 한 번도 안 있던(겹친 구간 내내 거리 > hear_range) 무작위 쌍. --far-window match(기본): 곁 쌍마다 그 쌍의
        "함께 있던 스텝" 가림을 통째로 옮겨(스텝 수와 틈의 꼴 그대로) 먼 쌍 하나의 겹친 구간 안 무작위 자리에 놓고 잰다 — 곁 쌍과
        같은 길이의 창. overlap: 겹친 구간 전부(2026-11-29 08:4x ET 이전 결과는 이 꼴 — 먼 쌍만 창이 길어 흩어짐이 작게 잡혔다).
        index_minus_far = index − far(0) (판마다).
    때 맞춤 지수 index = mean_쌍[ r_real(0) − r_shift(0) ]  (두 값이 다 있는 쌍). 판 여섯의 평균 ± sd, |평균| > 2 sd면 split.
    level은 같은 상관을 변화량 대신 신호 값 자체로(서술).
다. 들어서 맞는가(서술) — 팔 perm의 지수와 keep의 지수의 차(판마다 keep − perm, 평균 ± sd, split).
라. 사냥감 장치(cfg.prey_enabled)가 켜졌으면: 사냥감을 친 스텝(s.a_hit이 산 사냥감 칸) 가운데 그 개체가 20스텝 안에 친 적 없는 "친 무리의 첫
    스텝"을 사건으로, 사건 시각 t 기준 offset −20..+20의 평균 |Δsig| 곡선(event)과, 같은 개체의 공격과 무관한(앞뒤 20스텝에 친 적 없는)
    무작위 시각 기준 곡선(base). conc = (|offset| ≤ 5 평균) ÷ (|offset| ≥ 10 평균). d = conc_event − conc_base.

한계: 잠든 개체의 값은 엔진이 0으로 만든 것 그대로 시계열에 들어간다(awake_frac를 같이 낸다). 쌍은 해시로 솎아 뽑는다(전체 쌍이 아니다).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import convention as cv  # noqa: E402

warnings.filterwarnings("ignore", message="Mean of empty slice")
ACF_LAGS = (1, 2, 5, 10, 20, 50)
PAIR_LAGS = (0, -1, 1, -2, 2, -5, 5)
HUNT_W = 20
Q_LEVELS = (10, 50, 90)


# ---------------------------------------------------------------- 요약 셈
def msd(v, split: bool = False) -> dict:
    """평균 ± 표본 sd(ddof 1)와 n. split이면 |평균| > 2 sd(판이 둘 이상일 때)도 낸다. None·NaN은 뺀다."""
    a = np.asarray([x for x in v if x is not None and not (isinstance(x, float) and math.isnan(x))], dtype=float)
    if len(a) == 0:
        return {"n": 0}
    mean, sd = float(a.mean()), (float(a.std(ddof=1)) if len(a) > 1 else 0.0)
    out = {"mean": mean, "sd": sd, "n": int(len(a))}
    if split:
        out.update({"split": bool(len(a) > 1 and abs(mean) > 2.0 * sd), "limit": 2.0 * sd, "pos": int((a > 0).sum())})
    return out


def summarize(trees: list, split_keys=("index", "d_index", "d", "index_minus_far")) -> dict:
    """판마다 같은 꼴의 중첩 dict → 잎(숫자)마다 msd. 숫자 목록은 칸마다. 키 이름이 split_keys면 split도 낸다."""
    t0 = trees[0]
    if isinstance(t0, dict):
        out = {}
        for k in t0:
            sub = [t[k] for t in trees if isinstance(t, dict) and k in t and t[k] is not None]
            if sub:
                out[k] = summarize(sub, split_keys) if not (k in split_keys and not isinstance(sub[0], (dict, list))) \
                    else msd(sub, True)
        return out
    if isinstance(t0, str):                          # 글자 값(far_window 등)은 첫 판의 것 그대로
        return t0
    if isinstance(t0, (list, tuple)):
        n = len(t0)
        cols = [msd([t[i] for t in trees if i < len(t)]) for i in range(n)]
        return {"mean": [c.get("mean") for c in cols], "sd": [c.get("sd") for c in cols], "n": [c["n"] for c in cols]}
    return msd(trees)


# ---------------------------------------------------------------- 가. 개체 안의 시간 결
def acf(x: np.ndarray, lags=ACF_LAGS) -> np.ndarray:
    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean()
    den = float(x @ x)
    if den <= 1e-12:
        return np.full(len(lags), np.nan)
    return np.array([float(x[:-k] @ x[k:]) / den if k < len(x) else np.nan for k in lags])


def sign_flips(x: np.ndarray) -> float:
    """0이 아닌 값만 이어 본 부호가 바뀐 횟수 ÷ (L − 1) × 1000."""
    sg = np.sign(np.asarray(x, dtype=np.float64))
    nz = sg[sg != 0.0]
    if len(x) < 2 or len(nz) < 2:
        return 0.0
    return float(np.count_nonzero(nz[1:] != nz[:-1])) / (len(x) - 1) * 1000.0


def peak_share(x: np.ndarray) -> float:
    y = np.asarray(x, dtype=np.float64)
    y = y - y.mean()
    p = np.abs(np.fft.rfft(y)) ** 2
    p = p[1:]
    tot = float(p.sum())
    if len(p) == 0 or tot <= 1e-18:
        return float("nan")
    return float(p.max()) / tot


def series_stats(x: np.ndarray) -> dict:
    a = acf(x)
    return {**{f"acf{k}": float(v) for k, v in zip(ACF_LAGS, a)}, "flips": sign_flips(x), "peak": peak_share(x)}


STAT_KEYS = tuple(f"acf{k}" for k in ACF_LAGS) + ("flips", "peak")


def within_stats(series: list, rng) -> dict:
    """series: 개체별 값 시계열 목록. 실제와 시간 순서를 섞은 것의 같은 값."""
    real, shuf = [], []
    for x in series:
        real.append(series_stats(x))
        shuf.append(series_stats(x[rng.permutation(len(x))]))
    out = {"n_agents": len(series), "n_const": int(sum(1 for r in real if math.isnan(r["acf1"])))}
    for k in STAT_KEYS:
        r = np.array([d[k] for d in real], dtype=float)
        s = np.array([d[k] for d in shuf], dtype=float)
        ok = np.isfinite(r) & np.isfinite(s)
        if not ok.any():
            out[k] = {}
            continue
        d = r[ok] - s[ok]
        q = np.percentile(d, Q_LEVELS)
        out[k] = {"real": float(r[ok].mean()), "shuf": float(s[ok].mean()), "diff": float(d.mean()),
                  "q10": float(q[0]), "q50": float(q[1]), "q90": float(q[2])}
    return out


# ---------------------------------------------------------------- 나. 이웃 사이 때 맞춤
def delta_of(level: np.ndarray) -> np.ndarray:
    """Δ_t = x_t − x_{t−1}. 값이 없는(NaN) 칸이 낀 곳은 NaN."""
    d = np.full(len(level), np.nan)
    d[1:] = level[1:] - level[:-1]
    return d


def roll_within(x: np.ndarray, k: int) -> np.ndarray:
    """x의 유한한 구간 안에서 k칸 돌려 민다(구간 밖은 그대로 NaN)."""
    f = np.flatnonzero(np.isfinite(x))
    out = np.full(len(x), np.nan)
    if len(f) == 0:
        return out
    lo, hi = int(f[0]), int(f[-1])
    out[lo:hi + 1] = np.roll(x[lo:hi + 1], int(k))
    return out


def lagged_corr(a: np.ndarray, b: np.ndarray, m: np.ndarray, lag: int, min_n: int = 20) -> float:
    """Pearson(a[t], b[t+lag]) — m[t]와 m[t+lag]가 둘 다 참인 t만."""
    n = len(a)
    if abs(lag) >= n:
        return float("nan")
    if lag >= 0:
        ta, tb = slice(0, n - lag), slice(lag, n)
    else:
        ta, tb = slice(-lag, n), slice(0, n + lag)
    mm = m[ta] & m[tb]
    x, y = a[ta][mm], b[tb][mm]
    ok = np.isfinite(x) & np.isfinite(y)
    if int(ok.sum()) < min_n:
        return float("nan")
    x, y = x[ok], y[ok]
    x = x - x.mean()
    y = y - y.mean()
    den = math.sqrt(float(x @ x) * float(y @ y))
    if den <= 1e-12:
        return float("nan")
    return float(x @ y) / den


def shift_range(life: int, shift_min: int) -> tuple[int, int]:
    """돌려 미는 칸 수의 범위. 산 구간이 짧으면 shift_min을 구간의 1/4로 줄인다."""
    lo = min(int(shift_min), life // 4)
    return max(lo, 1), max(life - lo, lo + 1)


def pair_corrs(la: np.ndarray, lb: np.ndarray, m: np.ndarray, rng, shift_min: int = 100, lags=PAIR_LAGS,
               with_shift: bool = True) -> dict:
    """한 쌍의 값 시계열(la, lb: 산 구간 밖 NaN, 길이 T)과 함께 있던 스텝 m → {delta·level: {real, shift}: 뒤처짐별 r}."""
    da, db = delta_of(la), delta_of(lb)
    out = {"delta": {"real": [lagged_corr(da, db, m, g) for g in lags]},
           "level": {"real": [lagged_corr(la, lb, m, g) for g in lags]}}
    if with_shift:
        f = np.flatnonzero(np.isfinite(lb))
        life = int(f[-1] - f[0] + 1) if len(f) else 0
        lo, hi = shift_range(life, shift_min)
        k = int(rng.integers(lo, hi + 1))
        out["delta"]["shift"] = [lagged_corr(da, roll_within(db, k), m, g) for g in lags]
        out["level"]["shift"] = [lagged_corr(la, roll_within(lb, k), m, g) for g in lags]
    return out


def pair_block(rows: dict, far_rows: list | None, lags=PAIR_LAGS) -> dict:
    """채널 하나의 쌍들 → 지수와 뒤처짐별 평균. rows[kind][which] = (쌍 × 뒤처짐) 배열."""
    out = {"lags": list(lags)}
    for kind in ("delta", "level"):
        real, shift = rows[kind]["real"], rows[kind]["shift"]
        b = {"real": np.nanmean(real, 0).tolist() if len(real) else [], "shift": np.nanmean(shift, 0).tolist() if len(shift) else []}
        both = np.isfinite(real) & np.isfinite(shift)
        diff = np.where(both, real - shift, np.nan)
        b["index_all"] = np.nanmean(diff, 0).tolist() if len(diff) else []
        i0 = int(lags.index(0))
        b["index"] = float(np.nanmean(diff[:, i0])) if len(diff) and both[:, i0].any() else None
        b["n_both"] = int(both[:, i0].sum()) if len(diff) else 0
        if far_rows is not None and len(far_rows[kind]):
            b["far"] = np.nanmean(far_rows[kind], 0).tolist()
            b["n_far"] = int(np.isfinite(far_rows[kind][:, i0]).sum())
            if b["index"] is not None and b["n_far"] > 0:
                b["index_minus_far"] = b["index"] - b["far"][i0]
        out[kind] = b
    return out


# ---------------------------------------------------------------- 이웃 쌍 찾기(둥근 세계, 격자)
@njit(cache=True)
def _pair_hash(a, b):
    lo, hi = (a, b) if a < b else (b, a)
    h = (np.uint64(lo) * np.uint64(0x9E3779B97F4A7C15)) ^ (np.uint64(hi) * np.uint64(0xC2B2AE3D27D4EB4F))
    h ^= h >> np.uint64(29)
    h *= np.uint64(0xBF58476D1CE4E5B9)
    h ^= h >> np.uint64(32)
    return h


@njit(cache=True)
def _find_pairs(x, y, ids, idx, w, h, r2, cell_w, cell_h, gw, gh, keep_mod, out_i, out_j, cap):
    """idx(산 개체 자리)끼리 거리² ≤ r2인 쌍을 (작은 자리, 큰 자리)로 out에 쓴다(해시 % keep_mod == 0인 쌍만).
    gw·gh < 3이면 격자 없이 모든 쌍. 쓴 수가 cap을 넘어도 센다 — 돌려주는 값은 센 수."""
    n = idx.shape[0]
    cnt = 0
    if gw < 3 or gh < 3:
        for a in range(n):
            i = idx[a]
            for b in range(a + 1, n):
                j = idx[b]
                dx = abs(x[i] - x[j])
                if dx > w - dx:
                    dx = w - dx
                dy = abs(y[i] - y[j])
                if dy > h - dy:
                    dy = h - dy
                if dx * dx + dy * dy > r2:
                    continue
                if keep_mod > 1 and _pair_hash(ids[i], ids[j]) % np.uint64(keep_mod) != np.uint64(0):
                    continue
                if cnt < cap:
                    out_i[cnt] = min(i, j)
                    out_j[cnt] = max(i, j)
                cnt += 1
        return cnt
    ncell = gw * gh
    head = np.full(ncell, -1, np.int64)
    nxt = np.full(x.shape[0], -1, np.int64)
    cxs = np.zeros(x.shape[0], np.int64)
    cys = np.zeros(x.shape[0], np.int64)
    for a in range(n):
        i = idx[a]
        cx = int(x[i] / cell_w) % gw
        cy = int(y[i] / cell_h) % gh
        cxs[i] = cx
        cys[i] = cy
        c = cy * gw + cx
        nxt[i] = head[c]
        head[c] = i
    for a in range(n):
        i = idx[a]
        for oy in range(-1, 2):
            for ox in range(-1, 2):
                c = ((cys[i] + oy) % gh) * gw + (cxs[i] + ox) % gw
                j = head[c]
                while j >= 0:
                    if j > i:
                        dx = abs(x[i] - x[j])
                        if dx > w - dx:
                            dx = w - dx
                        dy = abs(y[i] - y[j])
                        if dy > h - dy:
                            dy = h - dy
                        if dx * dx + dy * dy <= r2:
                            if keep_mod <= 1 or _pair_hash(ids[i], ids[j]) % np.uint64(keep_mod) == np.uint64(0):
                                if cnt < cap:
                                    out_i[cnt] = i
                                    out_j[cnt] = j
                                cnt += 1
                    j = nxt[j]
    return cnt


class PairFinder:
    """산 개체끼리 듣는 거리 안 쌍. keep_mod > 1이면 쌍 해시로 솎는다(같은 쌍은 늘 같이 남거나 빠진다)."""

    def __init__(self, w: float, h: float, r: float):
        self.w, self.h, self.r = float(w), float(h), float(r)
        self.gw, self.gh = max(1, int(self.w // self.r)), max(1, int(self.h // self.r))
        self.cap = 1 << 16
        self.oi = np.zeros(self.cap, np.int64)
        self.oj = np.zeros(self.cap, np.int64)

    def find(self, x, y, ids, alive, keep_mod: int = 1, count_only: bool = False):
        idx = np.flatnonzero(alive).astype(np.int64)
        xx, yy = np.ascontiguousarray(x, dtype=np.float64), np.ascontiguousarray(y, dtype=np.float64)
        ii = np.ascontiguousarray(ids, dtype=np.int64)
        args = (xx, yy, ii, idx, self.w, self.h, self.r * self.r, self.w / self.gw, self.h / self.gh, self.gw, self.gh,
                int(keep_mod))
        if count_only:
            return int(_find_pairs(*args, self.oi, self.oj, 0))
        n = int(_find_pairs(*args, self.oi, self.oj, self.cap))
        if n > self.cap:
            self.cap = int(n * 1.5) + 1024
            self.oi, self.oj = np.zeros(self.cap, np.int64), np.zeros(self.cap, np.int64)
            n = int(_find_pairs(*args, self.oi, self.oj, self.cap))
        return self.oi[:n].copy(), self.oj[:n].copy()


# ---------------------------------------------------------------- 기록
class Recorder:
    """[자리, 스텝] 꼴 기록. ids −1 = 그 스텝에 안 산 자리. 이웃 쌍은 (스텝, 자리 i, 자리 j)로만 쌓는다."""

    def __init__(self, n_slots: int, n_ch: int, steps: int, prey: bool):
        self.T = steps
        self.t = 0
        self.sig = np.zeros((n_ch, n_slots, steps), np.float32)
        self.x = np.zeros((n_slots, steps), np.float32)
        self.y = np.zeros((n_slots, steps), np.float32)
        self.ids = np.full((n_slots, steps), -1, np.int32)
        self.asleep = np.zeros((n_slots, steps), bool)
        self.hit = np.zeros((n_slots, steps), bool) if prey else None
        self.pt, self.pi, self.pj = [], [], []
        self.keep_mod = 1

    def nbytes(self) -> int:
        return int(sum(a.nbytes for a in (self.sig, self.x, self.y, self.ids, self.asleep) if a is not None)
                   + (self.hit.nbytes if self.hit is not None else 0))

    def add(self, s, finder: PairFinder | None, prey_kind: int | None = None) -> None:
        t = self.t
        alive = s.alive
        if alive.any() and int(s.ids[alive].max()) >= 2 ** 31 - 1:
            raise ValueError("개체 번호가 int32를 넘는다")
        self.ids[:, t] = np.where(alive, s.ids, -1)
        for c in range(self.sig.shape[0]):
            self.sig[c, :, t] = np.where(alive, s.sig[:, c], 0.0)
        self.x[:, t], self.y[:, t] = s.x, s.y
        self.asleep[:, t] = s.asleep > 0.0
        if self.hit is not None:
            ah = np.asarray(s.a_hit)
            kind = s.an_kind[np.clip(ah, 0, None)]
            self.hit[:, t] = alive & (ah >= 0) & (kind == prey_kind) & s.an_alive[np.clip(ah, 0, None)]
        if finder is not None:
            pi, pj = finder.find(s.x, s.y, s.ids, alive, self.keep_mod)
            if len(pi):
                self.pt.append(np.full(len(pi), t, np.int32))
                self.pi.append(pi.astype(np.int32))
                self.pj.append(pj.astype(np.int32))
        self.t += 1

    def pair_records(self):
        if not self.pt:
            z = np.zeros(0, np.int32)
            return z, z, z
        return np.concatenate(self.pt), np.concatenate(self.pi), np.concatenate(self.pj)


def agent_span(ids_row: np.ndarray, agent_id: int) -> tuple[int, int]:
    f = np.flatnonzero(ids_row == agent_id)
    return int(f[0]), int(f[-1])


AWAKE_ONLY = False          # --awake-only: 잠든 스텝의 값을 뺀다(같이 잠드는 것만으로 지수가 서는 구멍 — 지표 해킹 공격 5번)


def level_series(rec: Recorder, c: int, slot: int, agent_id: int) -> np.ndarray:
    out = np.full(rec.T, np.nan)
    lo, hi = agent_span(rec.ids[slot], agent_id)
    out[lo:hi + 1] = rec.sig[c, slot, lo:hi + 1]
    if AWAKE_ONLY:                                  # 잠든 스텝은 NaN → Δ는 깬 스텝과 그 앞 스텝이 둘 다 깬 때만 남는다
        out[lo:hi + 1][rec.asleep[slot, lo:hi + 1]] = np.nan
    return out


def agent_segments(rec: Recorder, min_len: int):
    """(자리, 처음, 끝, 번호) — 한 개체가 이어 산 구간 가운데 min_len 스텝 이상."""
    segs = []
    for n in range(rec.ids.shape[0]):
        row = rec.ids[n]
        if (row >= 0).sum() < min_len:
            continue
        cut = np.flatnonzero(row[1:] != row[:-1]) + 1
        starts = np.concatenate([[0], cut])
        ends = np.concatenate([cut, [len(row)]]) - 1
        for a, b in zip(starts, ends):
            if row[a] >= 0 and b - a + 1 >= min_len:
                segs.append((n, int(a), int(b), int(row[a])))
    return segs


def measure_within(rec: Recorder, segs, rng, max_agents: int) -> dict:
    pick = segs if len(segs) <= max_agents else [segs[i] for i in np.sort(rng.permutation(len(segs))[:max_agents])]
    out = {}
    for c in range(rec.sig.shape[0]):
        series = [rec.sig[c, n, a:b + 1].astype(np.float64) for n, a, b, _ in pick]
        out[str(c)] = within_stats(series, rng)
    out["n_segments"] = len(segs)
    out["awake_frac"] = float(1.0 - np.mean([rec.asleep[n, a:b + 1].mean() for n, a, b, _ in pick])) if pick else None
    return out


def borrow_mask(m_near: np.ndarray, lo: int, hi: int, rng):
    """곁 쌍의 가림을 통째로 옮겨 [lo, hi] 안 무작위 자리에 놓는다(스텝 수와 틈의 꼴 그대로). 폭이 안 들어가면 None."""
    f = np.flatnonzero(m_near)
    room = (hi - lo + 1) - int(f[-1] - f[0] + 1)
    if room < 0:
        return None
    m = np.zeros(len(m_near), bool)
    m[f - f[0] + lo + int(rng.integers(0, room + 1))] = True
    return m


def _far_candidate(rec: Recorder, segs, need: int, r: float, w: float, h: float, rng, forbid: set):
    """무작위 두 구간 → (자리 a, 번호 a, 자리 b, 번호 b, 겹침 처음, 끝). 겹침이 need 미만이거나 곁에 있은 적이 있으면 None."""
    i, j = rng.integers(0, len(segs), 2)
    if i == j:
        return None
    (na, a0, a1, ida), (nb, b0, b1, idb) = segs[i], segs[j]
    lo, hi = max(a0, b0), min(a1, b1)
    if hi - lo + 1 < need or na == nb:
        return None
    if (min(ida, idb), max(ida, idb)) in forbid:
        return None
    dx = np.abs(rec.x[na, lo:hi + 1].astype(np.float64) - rec.x[nb, lo:hi + 1])
    dy = np.abs(rec.y[na, lo:hi + 1].astype(np.float64) - rec.y[nb, lo:hi + 1])
    dx, dy = np.minimum(dx, w - dx), np.minimum(dy, h - dy)
    if (dx * dx + dy * dy <= r * r).any():
        return None
    return na, ida, nb, idb, lo, hi


def far_pairs(rec: Recorder, segs, n_want: int, min_pair: int, r: float, w: float, h: float, rng, forbid: set,
              tries_mult: int = 60, near_masks: list | None = None):
    """곁에 한 번도 안 있던 무작위 쌍: (자리 a, 번호 a, 자리 b, 번호 b, 가림).
    near_masks가 없으면 가림은 겹친 구간 전부(옛 꼴). 있으면 곁 쌍의 가림 하나에 먼 쌍 하나씩 — 그 가림을 겹친 구간 안으로
    옮겨 쓴다(`borrow_mask`). 가림마다 tries_mult번까지 후보를 뽑고, 들어갈 먼 쌍이 없으면 그 가림은 건너뛴다."""
    out, tries = [], 0
    if len(segs) < 2:
        return out
    if near_masks is None:
        while len(out) < n_want and tries < n_want * tries_mult:
            tries += 1
            c = _far_candidate(rec, segs, min_pair, r, w, h, rng, forbid)
            if c is None:
                continue
            m = np.zeros(rec.T, bool)
            m[c[4]:c[5] + 1] = True
            out.append((*c[:4], m))
        return out
    for mk in near_masks[:n_want]:
        f = np.flatnonzero(mk)
        if len(f) == 0:
            continue
        need = max(int(min_pair), int(f[-1] - f[0] + 1))
        for _ in range(tries_mult):
            c = _far_candidate(rec, segs, need, r, w, h, rng, forbid)
            if c is None:
                continue
            out.append((*c[:4], borrow_mask(mk, c[4], c[5], rng)))
            break
    return out


def measure_pairs(rec: Recorder, segs, cfg, rng, min_pair: int, max_pairs: int, shift_min: int,
                  far_window: str = "match") -> dict:
    if far_window not in ("match", "overlap"):
        raise ValueError(f"far_window는 match 아니면 overlap: {far_window}")
    pt, pi, pj = rec.pair_records()
    n_ch = rec.sig.shape[0]
    res = {"keep_mod": rec.keep_mod, "n_records": int(len(pt))}
    if len(pt) == 0:
        res["n_pairs_all"] = res["n_pairs"] = 0
        return res
    ia, ib = rec.ids[pi, pt].astype(np.int64), rec.ids[pj, pt].astype(np.int64)
    key = (np.minimum(ia, ib) << 32) | np.maximum(ia, ib)
    order = np.lexsort((pt, key))
    key, pt, pi, pj = key[order], pt[order], pi[order], pj[order]
    cut = np.flatnonzero(key[1:] != key[:-1]) + 1
    starts, ends = np.concatenate([[0], cut]), np.concatenate([cut, [len(key)]])
    good = np.flatnonzero((ends - starts) >= min_pair)
    res["n_pairs_all"] = int(len(starts))
    res["n_pairs_ok"] = int(len(good))
    if len(good) > max_pairs:
        good = np.sort(rng.permutation(good)[:max_pairs])
    res["n_pairs"] = int(len(good))
    res["co_steps_mean"] = float(np.mean(ends[good] - starts[good])) if len(good) else None
    forbid = {(int(key[s0] >> 32), int(key[s0] & 0xFFFFFFFF)) for s0 in starts}   # 표본에 든 모든 곁 쌍(해시로 솎은 것 포함)
    rows = [{k: {"real": [], "shift": []} for k in ("delta", "level")} for _ in range(n_ch)]
    near_masks = []
    for g in good:
        s0, e0 = starts[g], ends[g]
        m = np.zeros(rec.T, bool)
        m[pt[s0:e0]] = True
        near_masks.append(m)
        sa, sb = int(pi[s0]), int(pj[s0])
        ida, idb = int(rec.ids[sa, pt[s0]]), int(rec.ids[sb, pt[s0]])
        for c in range(n_ch):
            la, lb = level_series(rec, c, sa, ida), level_series(rec, c, sb, idb)
            pc = pair_corrs(la, lb, m, rng, shift_min)
            for kind in ("delta", "level"):
                rows[c][kind]["real"].append(pc[kind]["real"])
                rows[c][kind]["shift"].append(pc[kind]["shift"])
    far = far_pairs(rec, segs, len(good), min_pair, cfg.hear_range, cfg.world_w, cfg.world_h, rng, forbid,
                    near_masks=near_masks if far_window == "match" else None)
    far_rows = [{"delta": [], "level": []} for _ in range(n_ch)]
    for na, ida, nb, idb, m in far:
        for c in range(n_ch):
            pc = pair_corrs(level_series(rec, c, na, ida), level_series(rec, c, nb, idb), m, rng, shift_min, with_shift=False)
            for kind in ("delta", "level"):
                far_rows[c][kind].append(pc[kind]["real"])
    res["n_far"] = len(far)
    res["far_window"] = far_window
    res["far_steps_mean"] = float(np.mean([int(m.sum()) for *_, m in far])) if far else None
    for c in range(n_ch):
        rr = {k: {w_: np.asarray(v, dtype=float).reshape(-1, len(PAIR_LAGS)) for w_, v in d.items()} for k, d in rows[c].items()}
        fr = {k: np.asarray(v, dtype=float).reshape(-1, len(PAIR_LAGS)) for k, v in far_rows[c].items()}
        res[str(c)] = pair_block(rr, fr)
    return res


# ---------------------------------------------------------------- 라. 사냥감을 친 때
def hunt_events(hit: np.ndarray, ids: np.ndarray, w: int = HUNT_W, max_events: int = 20000, rng=None):
    """사건 = (자리, 스텝): 그 스텝에 쳤고 앞 w스텝엔 친 적 없는 첫 스텝. 앞뒤 w스텝(+Δ에 앞 1스텝)이 같은 개체의 산 구간 안인 것만."""
    ev = []
    for n in np.flatnonzero(hit.any(1)):
        row, hr = ids[n], hit[n]
        for t in np.flatnonzero(hr):
            if t - w - 1 < 0 or t + w >= len(row):
                continue
            if hr[t - w:t].any():
                continue
            if (row[t - w - 1:t + w + 1] == row[t]).all() and row[t] >= 0:
                ev.append((int(n), int(t)))
    if rng is not None and len(ev) > max_events:
        ev = [ev[i] for i in np.sort(rng.permutation(len(ev))[:max_events])]
    return ev


def abs_delta_window(sig_row: np.ndarray, t: int, w: int = HUNT_W) -> np.ndarray:
    """|sig[t'] − sig[t'−1]|, t' = t−w .. t+w (길이 2w+1)."""
    seg = sig_row[t - w - 1:t + w + 1].astype(np.float64)
    return np.abs(np.diff(seg))


def concentration(curve: np.ndarray, w: int = HUNT_W, near: int = 5, far: int = 10) -> float:
    off = np.abs(np.arange(-w, w + 1))
    f = curve[off >= far].mean()
    return float(curve[off <= near].mean() / f) if f > 1e-12 else float("nan")


def measure_hunt(rec: Recorder, rng, max_events: int = 20000, w: int = HUNT_W) -> dict:
    ev = hunt_events(rec.hit, rec.ids, w, max_events, rng)
    res = {"n_hit_steps": int(rec.hit.sum()), "n_events": len(ev), "offsets": list(range(-w, w + 1))}
    if not ev:
        return res
    n_ch = rec.sig.shape[0]
    base = []                                            # 같은 개체의 공격과 무관한 무작위 시각(앞뒤 w스텝에 친 적 없는)
    for n, t in ev:
        row, hr = rec.ids[n], rec.hit[n]
        lo, hi = agent_span(row, int(row[t]))
        cand = np.arange(lo + w + 1, hi - w + 1)
        if len(cand) == 0:
            base.append(None)
            continue
        cs = np.cumsum(np.concatenate([[0], hr.astype(np.int64)]))
        free = (cs[cand + w + 1] - cs[cand - w]) == 0
        cand = cand[free]
        base.append(int(rng.choice(cand)) if len(cand) else None)
    use = [(e, b) for e, b in zip(ev, base) if b is not None]
    res["n_matched"] = len(use)
    if not use:
        return res
    for c in range(n_ch):
        e = np.mean([abs_delta_window(rec.sig[c, n, :], t, w) for (n, t), _ in use], 0)
        b = np.mean([abs_delta_window(rec.sig[c, n, :], tb, w) for (n, _), tb in use], 0)
        ce, cb = concentration(e, w), concentration(b, w)
        res[str(c)] = {"event": e.tolist(), "base": b.tolist(), "conc": {"event": ce, "base": cb, "d": ce - cb}}
    return res


# ---------------------------------------------------------------- 판 하나
def run_rep(path: Path, seed: int, arm: str = "keep", steps: int = 3000, burn: int = 200, min_len: int = 300,
            min_pair: int = 100, max_agents: int = 3000, max_pairs: int = 3000, max_records: int = 4_000_000,
            shift_min: int = 100, far_window: str = "match") -> dict:
    from kkumteul import checkpoint as ckpt
    from kkumteul import animals as an

    saved = ckpt.read_config(path)
    world, _ = ckpt.load(path, saved.with_overrides([f"seed={seed}"]))
    cfg, s = world.cfg, world.s
    if not cfg.social_enabled:
        raise ValueError("신호(social)가 꺼진 세계 — 신호가 기록되지 않는다")
    g = np.random.default_rng([seed, 5151])
    ana = np.random.default_rng([seed, 6262])

    def hear(arm_):
        if arm_ != "perm":
            return
        for ch in range(s.sig.shape[1]):
            mask = s.alive & (s.asleep <= 0.0) & (s.sig[:, ch] != 0.0)
            cv.scramble_heard(s.sig[:, ch], mask, "perm", g)

    t0 = time.time()
    for _ in range(burn):
        world.step()
        hear(arm)
    rec = Recorder(len(s.alive), s.sig.shape[1], steps, bool(cfg.prey_enabled))
    finder = PairFinder(cfg.world_w, cfg.world_h, cfg.hear_range)
    n0 = finder.find(s.x, s.y, s.ids, s.alive, 1, count_only=True)
    rec.keep_mod = max(1, int(math.ceil(n0 * steps / float(max_records))))
    for _ in range(steps):
        world.step()
        rec.add(s, finder, an.ANIMAL_PREY)
        hear(arm)
    t_run = time.time() - t0
    segs = agent_segments(rec, min_len)
    out = {"seed": seed, "arm": arm, "pop": int(s.alive.sum()), "n_slots": int(len(s.alive)), "pairs_step0": n0,
           "rec_mb": rec.nbytes() / 2 ** 20, "t_run_s": t_run}
    out["within"] = measure_within(rec, segs, ana, max_agents)
    segs_pair = agent_segments(rec, min_pair)
    out["pairs"] = measure_pairs(rec, segs_pair, cfg, ana, min_pair, max_pairs, shift_min, far_window)
    if cfg.prey_enabled:
        out["hunt"] = measure_hunt(rec, ana)
    else:
        out["hunt"] = None
    out["t_total_s"] = time.time() - t0
    return out


def build_summary(reps: list, arms) -> dict:
    out = {}
    for arm in arms:
        rs = [r for r in reps if r["arm"] == arm]
        if not rs:
            continue
        keep = {"within": [r["within"] for r in rs], "pairs": [r["pairs"] for r in rs]}
        out[arm] = {"within": summarize(keep["within"]), "pairs": summarize(keep["pairs"])}
        hs = [r["hunt"] for r in rs if r.get("hunt") and r["hunt"].get("0")]
        if hs:
            out[arm]["hunt"] = summarize(hs)
    if "keep" in out and "perm" in out:
        by = {(r["seed"], r["arm"]): r for r in reps}
        d = []
        for sd in sorted({r["seed"] for r in reps}):
            a, b = by.get((sd, "keep")), by.get((sd, "perm"))
            if a is None or b is None:
                continue
            row = {}
            for c in ("0", "1"):
                row[c] = {}
                for kind in ("delta", "level"):
                    ia = a["pairs"].get(c, {}).get(kind, {}).get("index")
                    ib = b["pairs"].get(c, {}).get(kind, {}).get("index")
                    row[c][kind] = {"d_index": None if ia is None or ib is None else ia - ib}
                    la = a["pairs"].get(c, {}).get(kind, {}).get("index_all") or []
                    lb = b["pairs"].get(c, {}).get(kind, {}).get("index_all") or []
                    if len(la) == len(PAIR_LAGS) == len(lb):          # 뒤처짐마다의 keep − perm(서술 · 다시 재기용)
                        row[c][kind]["by_lag"] = {str(g): {"d_index": la[i] - lb[i]} for i, g in enumerate(PAIR_LAGS)}
            d.append(row)
        if d:
            out["listen_keep_minus_perm"] = summarize(d)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--reps", type=int, default=6)
    ap.add_argument("--seed", type=int, default=8700)
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--burn", type=int, default=200)
    ap.add_argument("--min-len", type=int, default=300)
    ap.add_argument("--min-pair", type=int, default=100)
    ap.add_argument("--max-agents", type=int, default=3000)
    ap.add_argument("--max-pairs", type=int, default=3000)
    ap.add_argument("--max-records", type=int, default=8_000_000, help="이웃 쌍 기록(스텝·자리 둘) 수의 상한 — 넘을 듯하면 쌍을 해시로 솎는다")
    ap.add_argument("--shift-min", type=int, default=100)
    ap.add_argument("--arms", default="keep,perm")
    ap.add_argument("--awake-only", action="store_true", help="잠든 스텝을 빼고 센다(둘 다 깬 스텝과 그 앞 스텝만)")
    ap.add_argument("--far-window", choices=("match", "overlap"), default="match",
                    help="먼 쌍을 재는 창: match 곁 쌍의 가림을 빌려 같은 길이로(기본) · overlap 겹친 구간 전부(옛 꼴)")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    global AWAKE_ONLY
    AWAKE_ONLY = bool(a.awake_only)
    arms = [x for x in a.arms.split(",") if x]
    reps, out = [], {}
    for r in range(a.reps):
        for arm in arms:
            rep = run_rep(a.ckpt, a.seed + r, arm, a.steps, a.burn, a.min_len, a.min_pair, a.max_agents, a.max_pairs,
                          a.max_records, a.shift_min, a.far_window)
            reps.append(rep)
            w0, p0 = rep["within"].get("0", {}), rep["pairs"].get("0", {})
            print(f"판 {r} 팔 {arm}: 개체 {rep['pop']} 기록 {rep['rec_mb']:.0f}MB 걸린 시간 {rep['t_total_s']:.0f}s · "
                  f"산 구간 {rep['within']['n_segments']} · 곁 쌍 {rep['pairs'].get('n_pairs')}/{rep['pairs'].get('n_pairs_all')} "
                  f"· 채널0 acf1 차 {w0.get('acf1', {}).get('diff', float('nan')):+.3f} "
                  f"지수 {p0.get('delta', {}).get('index')}", file=sys.stderr, flush=True)
            out = {"ckpt": a.ckpt.name, "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()},
                   "reps": reps, "summary": build_summary(reps, arms)}
            if a.json:
                a.json.parent.mkdir(parents=True, exist_ok=True)
                a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    for arm, sm in out.get("summary", {}).items():
        if arm == "listen_keep_minus_perm":
            for c, v in sm.items():
                d = v["delta"]["d_index"]
                print(f"듣기 keep − perm 채널 {c}: Δ 지수 차 {d['mean']:+.4f} ± {d['sd']:.4f} "
                      f"({'가름' if d['split'] else '못 가름'})")
            continue
        for c in ("0", "1"):
            w, p = sm["within"].get(c, {}), sm["pairs"].get(c, {})
            line = f"[{arm}] 채널 {c}:"
            if "acf1" in w and "diff" in w["acf1"]:
                line += (f" acf1 차 {w['acf1']['diff']['mean']:+.3f} flips 차 {w['flips']['diff']['mean']:+.1f} "
                         f"peak 차 {w['peak']['diff']['mean']:+.4f}")
            ix = p.get("delta", {}).get("index", {})
            if "mean" in ix:
                line += f" · 때 맞춤 지수(Δ) {ix['mean']:+.4f} ± {ix['sd']:.4f} ({'가름' if ix['split'] else '못 가름'})"
            mf = p.get("delta", {}).get("index_minus_far", {})
            if "mean" in mf:
                line += f" · 지수 − 먼 쌍 {mf['mean']:+.4f} ± {mf['sd']:.4f} ({'가름' if mf['split'] else '못 가름'}, {mf['pos']}/{mf['n']} 양)"
            print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
