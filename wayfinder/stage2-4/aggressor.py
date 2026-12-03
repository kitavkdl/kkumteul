"""개체마다 공격성 차이 진단(재는 도구 — 엔진을 안 고친다): 알아볼 대상이 있는가. 기준은 develop 기록
"차례 1ⓑ′ — 알아볼 대상이 있는가" 절(돌리기 전에 적음 · insight 검토 줄이 본문보다 앞선다).

    PYTHONPATH=. python wayfinder/stage2-4/retaliation.py <체크포인트.npz> --json <되갚기 json> --who <이 도구의 json>
    PYTHONPATH=. python wayfinder/stage2-4/aggressor.py read <주 세계 json> <되풀이 세계 json>

되갚기 도구(retaliation.measure)의 곁 받개 `Who`로 붙는다 — 세계에 아무것도 안 쓰고 되갚기 도구의 옛 칸도 안 건드린다
(시험이 결과 · 상태 해시로 지킨다).

낱말
    칸 · 토막    칸 = bin(250)스텝 · 토막 = seg(5,000)스텝 = 스무 칸. 값은 토막마다 내고 토막의 평균 ± 표본 sd로 읽는다.
    값 셋        개체 × 칸마다 — H = 누군가를 맞힌 스텝 수(모든 침) · Hi = 그 가운데 뇌가 안 고른 침(충동만 — 충동 구간은
                 개체 번호 · 구간 번호의 난수라 설계상 개체 차이가 없다 · 차이가 나면 자리 탓) · A = 공격 출력 > 0인 스텝 수.
    r(k)         k칸 떨어진 두 칸의 값의 상관. 두 칸(과 그 사이)을 다 산 개체만 · 토막 안의 칸 짝을 모아 피어슨 r.
                 rs = 스피어만 · rc = 칸 짝마다 평균을 빼고 모은 피어슨(칸 사이 수준 차를 뺀 꼴 — 서술).
                 r(4) = 시작이 1,000스텝 떨어진 두 칸 = 재회 간격.
    센 몫        첫 칸을 다 산 개체 가운데 둘째 칸 끝까지 산 몫(살아남은 쪽 치우침의 크기).
    다시 칠 비   새로 친 개체(앞 horizon(50)스텝에 친 적 없음)가 그 충동 구간이 끝난 뒤부터 50스텝째까지 누구든 칠 몫 ÷
                 같은 스텝에 뽑은 대조 개체(그 스텝에 안 친 산 개체 가운데 고르게 하나 · 도구 난수)의 같은 몫.
                 touch = 닿는 이웃이 있던 안 친 개체만으로 뽑은 대조(기회를 맞춘 꼴) · all = 1 ~ 50스텝 꼴.
                 quiet = 대조도 앞 50스텝에 친 적 없는 개체에서 뽑은 꼴(조건을 맞춘 대조 — 위 꼴은 새로 친 쪽에만 "조용하던"
                 조건이 걸려, 이어지는 차이가 클수록 비가 1 아래로 기운다 · 읽는 값은 이쪽).

한계: H는 "맞힌" 스텝이라 기회(닿는 이웃)가 섞인다 · 값이 0에 몰린 셈(피어슨이 낮게 나온다) · 두 칸을 다 산 개체만
센다 · 다시 칠 비는 죽은 개체를 안 가린다 · 문턱 0.2 · 칸 250 · 떨어짐 1,000은 손으로 고른 눈금.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import deque
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase_sync as ps  # noqa: E402
import retaliation as rt_  # noqa: E402

BIN, SEG, HORIZON = 250, 5000, 50
LAGS = (1, 2, 4, 8)
KINDS = ("H", "Hi", "A")
KIND_NAMES = {"H": "H(모든 침)", "Hi": "H_충동(충동만의 침)", "A": "A(공격 출력 켬)"}
ROLES = ("new", "ctrl", "ctrl_touch", "ctrl_quiet")
QUIET_TRIES = (4, 8)                # 조용하던 대조 뽑기: 여덟 후보씩 네 번까지(없으면 그 일화의 그 칸은 빈다)
R_MIN = 0.2                         # 손으로 고른 문턱(develop 기록)
SEED = 20261131                     # 도구의 제 난수(대조 뽑기) — 세계 난수와 무관
NEVER = -(1 << 60)
W_LAST, W_SHORT, W_NONE, W_VOID = "이어지는 차이가 있다", "차이가 짧다(재회 간격을 못 건넌다)", "차이가 없다", "셈 없음"
TAG_PLACE, TAG_TRAIT = "자리 탓", "성향은 이어진다"


class Who:
    """받개: 누가 쳤나 · 누가 공격 출력을 켰나를 개체 번호로 적는다. 세계 배열을 읽기만 한다."""

    def __init__(self, bin_: int = BIN, seg: int = SEG, horizon: int = HORIZON, imp_len: int = 5, seed: int = SEED):
        if seg % bin_:
            raise ValueError("토막 길이는 칸 길이의 배수여야 한다")
        self.bin, self.seg, self.hz, self.L = int(bin_), int(seg), int(horizon), max(1, int(imp_len))
        self.rng = np.random.default_rng(seed)
        self.t0 = None                                  # 세기 시작 스텝(첫 칸 끝)
        self.edges: list = []                           # 칸 끝마다 산 개체 번호(정렬)
        self.state: list = []                           # 칸 끝마다 (에너지, 부모 번호) — 번호 순 · 안 받았으면 None
        self.bins: list = []                          # 닫힌 칸마다 {값: {번호: 스텝 수}}
        self.cur = None
        self.last = {k: {} for k in KINDS}              # 값마다 번호 → 마지막 스텝
        self.pend: deque = deque()                      # (스텝, 값, 번호, 대조 번호, 닿던 대조 번호, 조용하던 대조 번호)
        self.re: list = []                              # 토막마다 {값: {역할: [수, 구간 뒤 ~ 50에 다시, 1 ~ 50에 다시]}}
        self.n_hit = 0                                  # 세는 동안 받은 맞힘 짝 수(되갚기 도구의 hits_found와 같아야 한다)

    # ---- 받는 쪽 ----
    def edge(self, t: int, ids, energy=None, parent=None) -> None:
        """칸의 끝(= 다음 칸의 처음)에 산 개체 번호(와 그때의 에너지 · 부모 번호 — 서술용). 첫 부름이 세기 시작이다."""
        if self.t0 is None:
            self.t0 = int(t)
        else:
            self.bins.append(self.cur)
        ids = np.asarray(ids, dtype=np.int64)
        o = np.argsort(ids, kind="stable")
        self.edges.append(ids[o])
        self.state.append(None if energy is None else (
            np.asarray(energy, dtype=np.float64)[o],
            np.asarray(parent, dtype=np.int64)[o] if parent is not None else np.full(len(ids), -1, dtype=np.int64)))
        self.cur = {k: {} for k in KINDS}

    def _mark(self, t: int, kind: str, who: list, pool, pool_touch) -> None:
        last, cur = self.last[kind], (self.cur[kind] if self.cur is not None else None)
        new = []
        for x in who:
            if last.get(x, NEVER) < t - self.hz:
                new.append(x)
            last[x] = t
            if cur is not None:
                cur[x] = cur.get(x, 0) + 1
        if new and self.t0 is not None:
            c1 = self.rng.choice(pool, len(new)).tolist() if len(pool) else [-1] * len(new)
            c2 = self.rng.choice(pool_touch, len(new)).tolist() if len(pool_touch) else [-1] * len(new)
            c3 = [self._quiet(pool, t, last) for _ in new]
            self.pend.extend((t, kind, x, a, b, c) for x, a, b, c in zip(new, c1, c2, c3))

    def _quiet(self, pool, t: int, last: dict) -> int:
        """후보 가운데 앞 hz스텝에 그 값의 일이 없던 개체 하나(고르게 뽑아 처음 맞는 것). 없으면 −1."""
        if not len(pool):
            return -1
        for _ in range(QUIET_TRIES[0]):
            for c in self.rng.choice(pool, QUIET_TRIES[1]).tolist():
                if last.get(c, NEVER) < t - self.hz:
                    return c
        return -1

    def acts(self, t: int, ids, on, touch) -> None:
        """스텝 t에 산 개체의 번호 · 공격 출력 > 0 · 닿는 이웃이 있었나."""
        ids, on, touch = np.asarray(ids, dtype=np.int64), np.asarray(on, bool), np.asarray(touch, bool)
        self._mark(int(t), "A", ids[on].tolist(), ids[~on], ids[~on & touch])

    def hits(self, t: int, ids, pairs: list, brain, touch, alive=None) -> None:
        """스텝 t의 맞힘 — ids = 공격 때 있던 개체의 번호 · pairs = [(가해 칸, 피해 칸)] · brain = 뇌가 고른 침인가."""
        ids, touch = np.asarray(ids, dtype=np.int64), np.asarray(touch, bool)
        att = sorted({int(a) for a, _ in pairs})
        free = np.ones(len(ids), bool)
        free[att] = False
        if alive is not None:
            free &= np.asarray(alive, bool)
        pool, pool_touch = ids[free], ids[free & touch]
        if self.t0 is not None:
            self.n_hit += len(pairs)
        self._mark(int(t), "H", [int(ids[a]) for a in att], pool, pool_touch)
        self._mark(int(t), "Hi", [int(ids[a]) for a in att if not brain[a]], pool, pool_touch)

    def close(self, t: int) -> None:
        """스텝 t가 끝났다 — 50스텝이 찬 일화를 닫는다(51스텝째는 안 본다 · 끝을 넘는 일화는 안 닫혀 빠진다)."""
        while self.pend and self.pend[0][0] + self.hz <= t:
            te, kind, x, c, ct, cq = self.pend.popleft()
            after = (te // self.L + 1) * self.L             # 그 충동 구간이 끝난 다음 스텝(구간 경계는 모든 개체가 같다)
            sg = (te - self.t0) // self.seg
            while len(self.re) <= sg:
                self.re.append({k: {r: [0, 0, 0] for r in ROLES} for k in KINDS})
            row, last = self.re[sg][kind], self.last[kind]
            for role, y in zip(ROLES, (x, c, ct, cq)):
                if y < 0:
                    continue
                at = last.get(y, NEVER)
                row[role][0] += 1
                row[role][1] += int(at >= after)
                row[role][2] += int(at > te)

    # ---- 셈 ----
    def dump(self, path: Path) -> None:
        """칸을 다 산 개체 × 칸의 값 셋(다시 셈할 때 쓰는 원자료). 에너지를 받았으면 같은 줄 차례로
        `extra`(칸 처음 · 칸 끝의 에너지)와 `parent`(부모 번호 · 없으면 −1)를 곁에 남긴다 — `table`의 꼴은 그대로다."""
        rows, ex, par = [], [], []
        more = len(self.state) == len(self.edges) and all(st is not None for st in self.state)
        for k, cell in enumerate(self.bins):
            ids = np.intersect1d(self.edges[k], self.edges[k + 1], assume_unique=True)
            rows.append(np.stack([np.full(len(ids), k, dtype=np.int64), ids] + [_vals(cell[kd], ids).astype(np.int64)
                                                                                    for kd in KINDS], axis=1))
            if more:
                p0, p1 = np.searchsorted(self.edges[k], ids), np.searchsorted(self.edges[k + 1], ids)
                ex.append(np.stack([self.state[k][0][p0], self.state[k + 1][0][p1]], axis=1))
                par.append(self.state[k][1][p0])
        tab = np.concatenate(rows) if rows else np.zeros((0, 5), dtype=np.int64)
        kw = {}
        if more:
            kw = {"extra": np.concatenate(ex) if ex else np.zeros((0, 2)), "extra_cols": np.array(["e_start", "e_end"]),
                  "parent": np.concatenate(par) if par else np.zeros(0, dtype=np.int64)}
        np.savez_compressed(path, table=tab, cols=np.array(["bin", "id", *KINDS]), bin=self.bin, seg=self.seg, t0=self.t0, **kw)


def _vals(cell: dict, ids: np.ndarray) -> np.ndarray:
    return np.fromiter((cell.get(i, 0) for i in ids.tolist()), dtype=np.float64, count=len(ids))


def _pearson(x: np.ndarray, y: np.ndarray):
    if len(x) < 3:
        return None
    x, y = x - x.mean(), y - y.mean()
    den = float(np.sqrt((x * x).sum() * (y * y).sum()))
    return float((x * y).sum() / den) if den > 0.0 else None


def _rank(x: np.ndarray) -> np.ndarray:
    """같은 값은 평균 순위."""
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    top = np.cumsum(cnt).astype(np.float64)
    return (top - (cnt - 1) / 2.0)[inv]


def seg_stats(who: Who, sg: int, lags=LAGS) -> dict:
    """토막 sg의 r · 센 수 · 값의 수준."""
    per = who.seg // who.bin
    lo = sg * per
    out = {"r": {k: {} for k in KINDS}, "n": {}, "level": {}}
    for lag in lags:
        xs, ys, xc, yc = ({k: [] for k in KINDS} for _ in range(4))
        n = base = 0
        for b in range(lo, lo + per - lag):
            ids = np.intersect1d(who.edges[b], who.edges[b + lag + 1], assume_unique=True)
            base += len(np.intersect1d(who.edges[b], who.edges[b + 1], assume_unique=True))
            n += len(ids)
            for k in KINDS:
                x, y = _vals(who.bins[b][k], ids), _vals(who.bins[b + lag][k], ids)
                xs[k].append(x)
                ys[k].append(y)
                if len(ids):
                    xc[k].append(x - x.mean())
                    yc[k].append(y - y.mean())
        out["n"][str(lag)] = {"n": n, "base": base, "share": (n / base if base else None)}
        for k in KINDS:
            x, y = (np.concatenate(v[k]) if v[k] else np.zeros(0) for v in (xs, ys))
            cx, cy = (np.concatenate(v[k]) if v[k] else np.zeros(0) for v in (xc, yc))
            out["r"][k][str(lag)] = {"r": _pearson(x, y), "rs": _pearson(_rank(x), _rank(y)) if len(x) >= 3 else None,
                                     "rc": _pearson(cx, cy)}
            if lag == lags[0]:
                tot = float(x.sum())
                top = np.sort(x)[::-1][:max(1, len(x) // 10)] if len(x) else x
                out["level"][k] = {"mean": float(x.mean()) if len(x) else None, "zero": float((x == 0).mean()) if len(x) else None,
                                   "top10": (float(top.sum()) / tot if tot > 0 else None)}
    return out


def _rate(c: list, i: int):
    return c[i] / c[0] if c[0] else None


def _ratio(a, b):
    return a / b if a is not None and b else None


def rehit_stats(row: dict) -> dict:
    """한 토막 · 한 값의 다시 칠 비. after = 충동 구간 뒤 ~ 50스텝 · all = 1 ~ 50스텝."""
    out = {"n": row["new"][0]}
    for name, i in (("after", 1), ("all", 2)):
        new = _rate(row["new"], i)
        out[name] = {"new": new, "ctrl": _rate(row["ctrl"], i), "touch": _rate(row["ctrl_touch"], i),
                     "quiet": _rate(row["ctrl_quiet"], i), "ratio": _ratio(new, _rate(row["ctrl"], i)),
                     "ratio_touch": _ratio(new, _rate(row["ctrl_touch"], i)),
                     "ratio_quiet": _ratio(new, _rate(row["ctrl_quiet"], i))}
    out["n_quiet"] = row["ctrl_quiet"][0]
    return out


def summarize(who: Who, lags=LAGS) -> dict:
    per = who.seg // who.bin
    n_seg = len(who.bins) // per
    segs = []
    for sg in range(n_seg):
        d = seg_stats(who, sg, lags)
        d["rehit"] = {k: rehit_stats(who.re[sg][k]) if sg < len(who.re) else None for k in KINDS}
        segs.append(d)
    sm = {"r": {}, "n": {}, "level": {}, "rehit": {}}
    for k in KINDS:
        sm["r"][k] = {str(g): {f: rt_.with_t(ps.msd([s["r"][k][str(g)][f] for s in segs], True)) for f in ("r", "rs", "rc")}
                      for g in lags}
        sm["level"][k] = {f: ps.msd([s["level"][k][f] for s in segs]) for f in ("mean", "zero", "top10")}
        rh = [s["rehit"][k] for s in segs]
        sm["rehit"][k] = {"n": ps.msd([r_["n"] if r_ else None for r_ in rh]),
                          "n_quiet": ps.msd([r_["n_quiet"] if r_ else None for r_ in rh])}
        for w in ("after", "all"):
            sm["rehit"][k][w] = {f: ps.msd([r_[w][f] if r_ else None for r_ in rh])
                                 for f in ("new", "ctrl", "touch", "quiet", "ratio", "ratio_touch", "ratio_quiet")}
    sm["n"] = {str(g): {f: ps.msd([s["n"][str(g)][f] for s in segs]) for f in ("n", "base", "share")} for g in lags}
    return {"bin": who.bin, "seg": who.seg, "horizon": who.hz, "imp_len": who.L, "t0": who.t0, "n_bins": len(who.bins),
            "n_seg": n_seg, "lags": list(lags), "hits_seen": who.n_hit, "segments": segs, "summary": sm,
            "words": words(sm, n_seg)}


# ---------------------------------------------------------------- 합친 창(횟수 자료의 바닥을 보는 서술 — 낱말 아님)
def merged_r(table: np.ndarray, per: int, width: int = 2, gap: int = 3) -> dict:
    """남긴 표(칸 · 개체 번호 · 값 셋)로 이웃한 칸 width개를 합친 창 둘의 r을 다시 센다.

    앞 창 = 칸 b ~ b + width − 1, 뒤 창 = 그 뒤로 칸 gap개를 비운 다음 width개. 창 둘의 칸을 다 산 개체만, 토막(칸 per개) 안에서만.
    width 1 · gap 3은 summarize의 r(4)와 같은 셈이다(칸 b와 b + 4 — 사이 칸 셋). 칸당 평균 횟수가 작아 r이 바닥에 붙는지 본다."""
    cells = {}
    for k in np.unique(table[:, 0]).tolist():
        rows = table[table[:, 0] == k]
        o = np.argsort(rows[:, 1])
        cells[int(k)] = (rows[o, 1], rows[o, 2:].astype(np.float64))
    n_seg = (max(cells) + 1) // per if cells else 0
    span = 2 * width + gap
    segs = []
    for sg in range(n_seg):
        lo = sg * per
        xs, ys, n = [], [], 0
        for b in range(lo, lo + per - span + 1):
            need = [*range(b, b + width), *range(b + width + gap, b + span)]
            if any(k not in cells for k in need):
                continue
            ids = cells[need[0]][0]
            for k in need[1:]:
                ids = np.intersect1d(ids, cells[k][0], assume_unique=True)
            if not len(ids):
                continue
            tot = [sum(cells[k][1][np.searchsorted(cells[k][0], ids)] for k in part) for part in (need[:width], need[width:])]
            xs.append(tot[0])
            ys.append(tot[1])
            n += len(ids)
        x, y = (np.concatenate(v) if v else np.zeros((0, len(KINDS))) for v in (xs, ys))
        segs.append({"n": n, "level": {kd: (float(x[:, j].mean()) if n else None) for j, kd in enumerate(KINDS)},
                     "r": {kd: _pearson(x[:, j], y[:, j]) for j, kd in enumerate(KINDS)},
                     "rs": {kd: (_pearson(_rank(x[:, j]), _rank(y[:, j])) if n >= 3 else None) for j, kd in enumerate(KINDS)}})
    sm = {"n": ps.msd([s["n"] for s in segs])}
    for kd in KINDS:
        sm[kd] = {"r": rt_.with_t(ps.msd([s["r"][kd] for s in segs], True)), "rs": rt_.with_t(ps.msd([s["rs"][kd] for s in segs], True)),
                  "level": ps.msd([s["level"][kd] for s in segs])}
    return {"width": width, "gap": gap, "n_seg": n_seg, "segments": segs, "summary": sm}


# ---------------------------------------------------------------- 쪼갠 r · 에너지를 뺀 r · 부모와 자식(서술 — 낱말 아님)
ZERO_NEAR = 0.1                     # "A = 0인 줄만의 H r이 0 언저리" = 토막 평균이 이 값 아래(문턱 0.2의 절반 · develop 기록)
KEEP_MIN = 0.5                      # 에너지를 뺀 r이 안 뺀 r의 이만큼 이상이면 "상태를 빼도 남는다"


def _resid(v: np.ndarray, z: np.ndarray) -> np.ndarray:
    """v를 [1 · z의 열들]에 최소제곱으로 맞춘 나머지."""
    zz = np.column_stack([np.ones(len(v)), z])
    return v - zz @ np.linalg.lstsq(zz, v, rcond=None)[0]


def _partial(x: np.ndarray, y: np.ndarray, z: np.ndarray):
    """x · y를 같은 공변량 z에 맞춘 나머지끼리의 피어슨 r."""
    if len(x) < z.shape[1] + 4:
        return None
    return _pearson(_resid(x, z), _resid(y, z))


def _fifths(e: np.ndarray) -> np.ndarray:
    """다섯 등분한 칸의 표시 열 넷(가장 낮은 칸이 바탕)."""
    q = np.searchsorted(np.quantile(e, (0.2, 0.4, 0.6, 0.8)), e, side="right")
    return np.stack([(q == j).astype(np.float64) for j in range(1, 5)], axis=1)


def split_r(table: np.ndarray, per: int, lag: int = 4, extra: np.ndarray | None = None) -> dict:
    """남긴 표로 r(lag)의 칸 짝 줄(개체 × 칸 짝 — 칸 b와 b + lag를 다 산 개체 · 토막 안에서만)을 다시 모아 서술을 낸다.

    ㉠ 공격을 고르는 개체 수: 두 칸 모두 A > 0인 줄 수 · 그 줄의 서로 다른 개체 수 · 한 칸이라도 A > 0인 개체 수.
    ㉡ H를 둘로 쪼갠 r: 두 칸 모두 A = 0인 줄만 · 한 칸이라도 A > 0인 줄만.
    ㉢ (extra가 있으면) 에너지를 뺀 r: 앞 칸 값 x · 뒤 칸 값 y를 [1 · e_x · e_y]에 맞춘 나머지끼리의 r —
       start = 칸 처음의 에너지(읽는 값 · 칸 끝 에너지에는 그 칸에 쳐서 얻은 몫이 섞인다) · end = 칸 끝 · fifths = 처음
       에너지를 다섯 등분한 칸으로 뺀 꼴. e_r = 처음 에너지 자체의 r(lag) · x_e = 그 칸의 값과 처음 에너지의 상관."""
    ja = KINDS.index("A")
    cells = {}
    for k in np.unique(table[:, 0]).tolist():
        m = table[:, 0] == k
        rows = table[m]
        o = np.argsort(rows[:, 1])
        cells[int(k)] = (rows[o, 1], rows[o, 2:].astype(np.float64), None if extra is None else extra[m][o].astype(np.float64))
    n_seg = (max(cells) + 1) // per if cells else 0
    segs = []
    for sg in range(n_seg):
        lo = sg * per
        xs, ys, ex, ey, who = [], [], [], [], []
        for b in range(lo, lo + per - lag):
            if b not in cells or b + lag not in cells:
                continue
            ids = np.intersect1d(cells[b][0], cells[b + lag][0], assume_unique=True)
            if not len(ids):
                continue
            pa, pb = np.searchsorted(cells[b][0], ids), np.searchsorted(cells[b + lag][0], ids)
            xs.append(cells[b][1][pa])
            ys.append(cells[b + lag][1][pb])
            who.append(ids)
            if extra is not None:
                ex.append(cells[b][2][pa])
                ey.append(cells[b + lag][2][pb])
        nk = len(KINDS)
        x, y = (np.concatenate(v) if v else np.zeros((0, nk)) for v in (xs, ys))
        ids = np.concatenate(who) if who else np.zeros(0, dtype=np.int64)
        both, any_ = (x[:, ja] > 0) & (y[:, ja] > 0), (x[:, ja] > 0) | (y[:, ja] > 0)
        jh = KINDS.index("H")
        d = {"n": int(len(ids)), "ids": int(len(np.unique(ids))), "rows_both": int(both.sum()),
             "ids_both": int(len(np.unique(ids[both]))), "ids_any": int(len(np.unique(ids[any_]))),
             "h_zero": {"r": _pearson(x[~any_, jh], y[~any_, jh]), "n": int((~any_).sum())},
             "h_any": {"r": _pearson(x[any_, jh], y[any_, jh]), "n": int(any_.sum())},
             "raw": {kd: _pearson(x[:, j], y[:, j]) for j, kd in enumerate(KINDS)}}
        if extra is not None and len(ids):
            e0, e1 = np.concatenate(ex), np.concatenate(ey)
            z_start, z_end = np.stack([e0[:, 0], e1[:, 0]], axis=1), np.stack([e0[:, 1], e1[:, 1]], axis=1)
            z_fifth = np.concatenate([_fifths(e0[:, 0]), _fifths(e1[:, 0])], axis=1)
            d["e_r"] = _pearson(e0[:, 0], e1[:, 0])
            for name, z in (("start", z_start), ("end", z_end), ("fifths", z_fifth)):
                d[name] = {kd: _partial(x[:, j], y[:, j], z) for j, kd in enumerate(KINDS)}
            d["x_e"] = {kd: _pearson(x[:, j], e0[:, 0]) for j, kd in enumerate(KINDS)}
        segs.append(d)
    sm = {f: ps.msd([s[f] for s in segs]) for f in ("n", "ids", "rows_both", "ids_both", "ids_any")}
    for f in ("rows_both", "ids_both", "ids_any"):
        sm[f]["cv"] = sm[f]["sd"] / sm[f]["mean"] if sm[f].get("mean") else None
    for f in ("h_zero", "h_any"):
        sm[f] = {"r": rt_.with_t(ps.msd([s[f]["r"] for s in segs], True)), "n": ps.msd([s[f]["n"] for s in segs])}
    sm["h_zero"]["near_zero"] = bool(sm["h_zero"]["r"].get("mean") is not None and sm["h_zero"]["r"]["mean"] < ZERO_NEAR)
    for name in ("raw", "start", "end", "fifths", "x_e"):
        if all(name in s for s in segs) and segs:
            sm[name] = {kd: rt_.with_t(ps.msd([s[name][kd] for s in segs], True)) for kd in KINDS}
    if segs and all("e_r" in s for s in segs):
        sm["e_r"] = rt_.with_t(ps.msd([s["e_r"] for s in segs], True))
        sm["keep"] = {kd: (sm["start"][kd]["mean"] / sm["raw"][kd]["mean"]
                           if sm["start"][kd].get("mean") is not None and sm["raw"][kd].get("mean") else None) for kd in KINDS}
    return {"lag": lag, "n_seg": n_seg, "segments": segs, "summary": sm}


def kin(table: np.ndarray, parent: np.ndarray, per: int) -> dict:
    """부모와 자식이 둘 다 표에 있는 짝: 자식이 공격을 고를(다 산 칸 가운데 한 번이라도 A > 0) 몫을 부모가 고른 쪽 대
    안 고른 쪽으로. 자식의 첫 칸이 든 토막으로 묶는다. 타고남과 같은 자리 · 같은 때는 이 값으로 못 가른다."""
    ja = 2 + KINDS.index("A")
    ids, inv = np.unique(table[:, 1], return_inverse=True)
    if not len(ids):
        return {"n_seg": 0, "segments": [], "summary": {}}
    nb = np.bincount(inv, minlength=len(ids))
    a_mean = np.bincount(inv, weights=table[:, ja].astype(np.float64), minlength=len(ids)) / nb
    chose = a_mean > 0
    first = np.full(len(ids), np.iinfo(np.int64).max, dtype=np.int64)
    np.minimum.at(first, inv, table[:, 0])
    par = np.full(len(ids), -1, dtype=np.int64)
    par[inv] = parent
    pos = np.minimum(np.searchsorted(ids, par), len(ids) - 1)
    child = np.flatnonzero((par >= 0) & (ids[pos] == par))
    mom = pos[child]
    n_seg = (int(table[:, 0].max()) + 1) // per
    segs = []
    for sg in range(n_seg):
        m = first[child] // per == sg
        c, p = chose[child[m]], chose[mom[m]]
        p1 = float(c[p].mean()) if p.any() else None
        p0 = float(c[~p].mean()) if (~p).any() else None
        segs.append({"pairs": int(m.sum()), "parent_chose": int(p.sum()), "p_if_parent": p1, "p_if_not": p0,
                     "ratio": _ratio(p1, p0), "r_mean": _pearson(a_mean[child[m]], a_mean[mom[m]])})
    sm = {f: ps.msd([s[f] for s in segs]) for f in ("pairs", "parent_chose", "p_if_parent", "p_if_not")}
    sm["ratio"] = rt_.with_t(ps.msd([s["ratio"] for s in segs], True))
    sm["r_mean"] = rt_.with_t(ps.msd([s["r_mean"] for s in segs], True))
    return {"n_seg": n_seg, "ids": int(len(ids)), "chose": int(chose.sum()), "segments": segs, "summary": sm}


def print_split(name: str, d: dict, kn: dict | None = None, out=None) -> None:
    out = out or sys.stdout
    sm = d["summary"]
    cv = lambda v: "—" if v.get("cv") is None else format(v["cv"], ".2f")  # noqa: E731
    print(f"== {name} · r({d['lag']})의 칸 짝 줄 · 토막 {d['n_seg']} · 토막당 줄 {_g(sm['n'], 0)} · 개체 {_g(sm['ids'], 0)}", file=out)
    print(f"  ① 공격을 고르는 개체: 두 칸 모두 A > 0인 줄 {_g(sm['rows_both'], 0)}(sd ÷ 평균 {cv(sm['rows_both'])}) · 그 개체 수 "
          f"{_g(sm['ids_both'], 0)}(sd ÷ 평균 {cv(sm['ids_both'])}) · 한 칸이라도 A > 0인 개체 {_g(sm['ids_any'], 0)}"
          f"(sd ÷ 평균 {cv(sm['ids_any'])})", file=out)
    print("     토막마다 두 칸 모두 A > 0인 개체 수: " + " · ".join(str(s["ids_both"]) for s in d["segments"]), file=out)
    print(f"  ② H의 r: 두 칸 모두 A = 0인 줄만 {_f(sm['h_zero']['r'])}(줄 {_g(sm['h_zero']['n'], 0)}) → "
          f"{'0 언저리' if sm['h_zero']['near_zero'] else '0 언저리가 아니다'}(< {ZERO_NEAR}) · 한 칸이라도 A > 0인 줄만 "
          f"{_f(sm['h_any']['r'])}(줄 {_g(sm['h_any']['n'], 0)})", file=out)
    if "e_r" in sm:
        print(f"  ③ 에너지: 칸 처음 에너지 자체의 r({d['lag']}) {_f(sm['e_r'])}", file=out)
        for kd in KINDS:
            kp = sm["keep"][kd]
            print(f"     [{KIND_NAMES[kd]}] 안 뺀 r {_f(sm['raw'][kd])} · 처음 에너지를 뺀 r {_f(sm['start'][kd])}(남는 몫 "
                  f"{'—' if kp is None else format(kp, '.2f')} → "
                  f"{'—' if kp is None else '상태를 빼도 남는다' if kp >= KEEP_MIN else '상태 이어짐 쪽'}) · 칸 끝 에너지로 "
                  f"{_f(sm['end'][kd])} · 다섯 등분 꼴 {_f(sm['fifths'][kd])} · 값과 처음 에너지의 상관 {_f(sm['x_e'][kd])}", file=out)
    if kn and kn.get("summary"):
        ks = kn["summary"]
        print(f"  ④ 부모와 자식(둘 다 표에 있는 짝 — 토막당 {_g(ks['pairs'], 0)} · 부모가 고른 짝 {_g(ks['parent_chose'], 0)} · 표의 개체 "
              f"{kn['ids']} 가운데 고른 개체 {kn['chose']}): 자식이 고를 몫 — 부모가 고른 쪽 {_g(ks['p_if_parent'])} 대 안 고른 쪽 "
              f"{_g(ks['p_if_not'])} · 비 {_f(ks['ratio'], 2)} · A 평균끼리의 r {_f(ks['r_mean'])}", file=out)


# ---------------------------------------------------------------- 낱말
def _stands(v: dict, n_seg: int) -> bool:
    return v.get("n", 0) >= n_seg and bool(v.get("split")) and v["mean"] >= R_MIN


def _stands_t(v: dict, n_seg: int) -> bool:
    """고친 잣대 안(판 수별 t 문턱 + 모든 토막의 부호)으로 같은 문턱."""
    return (v.get("n", 0) >= n_seg and "t" in v and v["mean"] >= R_MIN and v["t"] >= rt_.t_crit(v["n"] - 1)
            and v.get("pos") == v["n"])


def words(sm: dict, n_seg: int, far: str = "4", near: str = "1") -> dict:
    """주 값 = H의 r(far). 꼬리표 '자리 탓'은 낱말이 선 간격에서 따진다 — '이어지는 차이가 있다'면 r(far) · '차이가 짧다'면
    r(near)에서 H_충동이 H의 절반 이상인가. '차이가 없다'에는 안 단다(탓할 차이가 없다 — 비는 place_share에 적는다)."""
    h_far, h_near = sm["r"]["H"][far]["r"], sm["r"]["H"][near]["r"]
    a_far = sm["r"]["A"][far]["r"]

    def main(ok) -> str:
        if min(h_far.get("n", 0), h_near.get("n", 0)) < n_seg:
            return W_VOID
        return W_LAST if ok(h_far, n_seg) else W_SHORT if ok(h_near, n_seg) else W_NONE

    word, tags = main(_stands), []
    share = {g: (sm["r"]["Hi"][g]["r"]["mean"] / sm["r"]["H"][g]["r"]["mean"]
                 if sm["r"]["Hi"][g]["r"].get("mean") is not None and sm["r"]["H"][g]["r"].get("mean") else None)
             for g in (near, far)}
    at = far if word == W_LAST else near if word == W_SHORT else None
    if at is not None and share[at] is not None and share[at] >= 0.5:
        tags.append(TAG_PLACE)
    if _stands(a_far, n_seg):
        tags.append(TAG_TRAIT)
    return {"main": word, "main_t": main(_stands_t), "tags": tags, "place_share": share}


def both(wa: dict, wb: dict) -> dict:
    """두 세계의 낱말 → 선 낱말과 다음 길(둘 다 '차이가 없다'면 둘째 걸음을 안 돌린다 — insight 검토 ㉮)."""
    same = wa["main"] == wb["main"]
    if W_VOID in (wa["main"], wb["main"]):
        nxt = "도구 확인부터 다시(셈 없음)"
    elif same and wa["main"] == W_NONE:
        nxt = "둘째 걸음을 안 돌린다 — 1ⓑ 장치를 짓지 않는다(알아볼 대상이 없다)"
    else:
        nxt = "둘째 걸음을 돌린다(충동 0.003 · 표시만의 몫이 2%에 닿는가)"
    return {"same": same, "word": wa["main"] if same else None, "next": nxt}


# ---------------------------------------------------------------- 찍기
def _f(v: dict | None, nd: int = 3) -> str:
    if not v or v.get("mean") is None:
        return "—"
    s = f"{v['mean']:+.{nd}f} ± {v.get('sd', 0.0):.{nd}f}"
    if "split" in v:
        s += f"({'가름' if v['split'] else '못 가름'} · {v['pos']}/{v['n']} 양" + (f" · t {v['t']:+.1f}" if "t" in v else "") + ")"
    return s


def _g(v: dict | None, nd: int = 3) -> str:
    return "—" if not v or v.get("mean") is None else f"{v['mean']:.{nd}f} ± {v.get('sd', 0.0):.{nd}f}"


def print_who(d: dict, name: str = "", out=None) -> None:
    out = out or sys.stdout
    sm, w = d["summary"], d["words"]
    print(f"== {name} · 토막 {d['n_seg']} · 칸 {d['bin']}스텝 × {d['n_bins']} · 받은 맞힘 {d['hits_seen']}"
          + (f"(되갚기 도구 {d['hits_found']})" if "hits_found" in d else ""), file=out)
    for k in KINDS:
        lv = sm["level"][k]
        print(f"  [{KIND_NAMES[k]}] 개체-칸 평균 {_g(lv['mean'], 2)} · 0인 몫 {_g(lv['zero'])} · 위 10%의 몫 {_g(lv['top10'])}", file=out)
        for g in d["lags"]:
            c = sm["r"][k][str(g)]
            print(f"      r({g}) {_f(c['r'])} · 스피어만 {_f(c['rs'])} · 칸 평균 뺀 꼴 {_f(c['rc'])}", file=out)
        rh = sm["rehit"][k]
        print(f"      다시 칠 비(구간 뒤 ~ 50) 조용하던 대조로 {_g(rh['after']['ratio_quiet'], 2)} · 처음 적은 꼴(아무 대조) {_g(rh['after']['ratio'], 2)}"
              f" · 닿던 대조로 {_g(rh['after']['ratio_touch'], 2)} / 1 ~ 50 꼴: {_g(rh['all']['ratio_quiet'], 2)} · {_g(rh['all']['ratio'], 2)}"
              f" · {_g(rh['all']['ratio_touch'], 2)}", file=out)
        print(f"      몫(구간 뒤 ~ 50): 새로 친 개체 {_g(rh['after']['new'])} · 조용하던 대조 {_g(rh['after']['quiet'])} · 아무 대조 {_g(rh['after']['ctrl'])}"
              f" · 닿던 대조 {_g(rh['after']['touch'])} · 토막당 새 일화 {_g(rh['n'], 0)}(조용하던 대조를 뽑은 {_g(rh['n_quiet'], 0)})", file=out)
    print("  [센 수] " + " · ".join(f"r({g}): {_g(sm['n'][str(g)]['n'], 0)}(첫 칸을 산 개체의 {_g(sm['n'][str(g)]['share'])})"
                                  for g in d["lags"]), file=out)
    ps_ = w.get("place_share") or {}
    print(f"  낱말: {w['main']}" + (f" · 꼬리표: {' / '.join(w['tags'])}" if w["tags"] else " · 꼬리표 없음")
          + f" · 고친 잣대 안으로는: {w['main_t']} · H_충동 r ÷ H r: "
          + " · ".join(f"r({g}) {'—' if v is None else format(v, '.2f')}" for g, v in ps_.items()), file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    rd = sub.add_parser("read", help="두 세계의 json을 읽어 낱말을 낸다")
    rd.add_argument("a", type=Path, help="주 세계")
    rd.add_argument("b", type=Path, help="되풀이 세계")
    rd.add_argument("--json", type=Path)
    mg = sub.add_parser("merged", help="남긴 npz로 칸을 합친 창의 r을 낸다(서술 — 낱말 아님)")
    mg.add_argument("npz", type=Path, nargs="+")
    mg.add_argument("--json", type=Path)
    sp = sub.add_parser("split", help="남긴 npz로 쪼갠 r · 에너지를 뺀 r · 부모와 자식을 낸다(서술 — 낱말 아님)")
    sp.add_argument("npz", type=Path, nargs="+")
    sp.add_argument("--lag", type=int, default=4)
    sp.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "split":
        res = {}
        for p in a.npz:
            with np.load(p) as z:
                tab, per = z["table"], int(z["seg"]) // int(z["bin"])
                extra = z["extra"] if "extra" in z.files else None
                par = z["parent"] if "parent" in z.files else None
            d = split_r(tab, per, a.lag, extra)
            kn = kin(tab, par, per) if par is not None else None
            res[p.name] = {"split": d, "kin": kn}
            print_split(p.name, d, kn)
        if a.json:
            a.json.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
        return 0
    if a.cmd == "merged":
        res = {}
        for p in a.npz:
            with np.load(p) as z:
                tab, per = z["table"], int(z["seg"]) // int(z["bin"])
            res[p.name] = {}
            # 폭 1 · 사이 3 = json의 r(4)(도구 확인) / 폭 2 · 사이 3 = 빈 시간을 맞춘 꼴(읽는 값) / 폭 2 · 사이 2 = 시작 간격을 맞춘 꼴
            for name, (w, g) in {"w1g3": (1, 3), "w2g3": (2, 3), "w2g2": (2, 2)}.items():
                d = merged_r(tab, per, w, g)
                res[p.name][name] = d
                print(f"{p.name} 폭 {w} · 사이 {g}칸: 센 개체-창 {_f(d['summary']['n'], 0)} · " + " · ".join(
                    f"{kd} r {_f(d['summary'][kd]['r'])} 스피어만 {_f(d['summary'][kd]['rs'])} 창 평균 횟수 {_g(d['summary'][kd]['level'])}"
                    for kd in KINDS))
        if a.json:
            a.json.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=float))
        return 0
    da, db = (json.loads(p.read_text()) for p in (a.a, a.b))
    print_who(da, f"주 세계({a.a.name})")
    print_who(db, f"되풀이 세계({a.b.name})")
    bt = both(da["words"], db["words"])
    print("== 두 세계: " + (f"같은 낱말 — {bt['word']}" if bt["same"] else
                           f"낱말이 갈림 — 주 세계 '{da['words']['main']}' · 되풀이 세계 '{db['words']['main']}'") + f" → {bt['next']}")
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps({"a": da["words"], "b": db["words"], "both": bt}, indent=1, ensure_ascii=False, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
