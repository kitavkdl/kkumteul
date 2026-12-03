"""남이 친 것을 본 제3자가 그 개체를 달리 대하는가 — 침 사건마다 구경꾼 C가 때린 쪽 A · 맞은 쪽 B · 아무도 안 친 대조 D를 앞 창과 뒤 창에서 어떻게 대했는지 읽는 도구.

체크포인트를 열어 N스텝 더 돌리며 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(계수기 norm_measure만 켠다 — stealwatch · meetwatch와 같다).

    python scripts/witnesswatch.py <체크포인트.npz 또는 실행 폴더> [--steps 10000] [--window 500] [--code <코드 사본 폴더>] [--set 이름=값 ...]
                                   [--out 결과.json] [--max-ctrl 4] [--seed 0] [--gap 20] [--retreat 5] [--clean-gap 1000] [--boot 200]

--code: 그 체크포인트를 만든 코드 사본(안에 kkumteul/ 이 있는 폴더). 안 주면 이 스크립트가 든 레포의 코드로 읽는다.
--set:  읽은 뒤 덮어쓸 설정(유전자의 처음 값인 설정은 이미 사는 개체에 안 먹는다 — 그런 것은 --zero-gene 블록이름:칸 으로 읽는 동안 유전자 칸을 0으로 누른다).
--seed: 부트스트랩 다시 뽑기.   --clean-gap: 깨끗한 사건 간격(기본 2 × window — 아래).

정의
  침 사건   stealwatch.replay_attack의 다시 셈이 낸 실제 침 A → B(스텝 t). 자발 침(충동 구간이 아닌 개체의 침)만 사건으로 쓴다(충동 침은 수만 센다).
  구경꾼 C  스텝 t에 살아 있고 깨어 있으며 A · B가 아니고, A와 B **둘 다** 시야 반지름(cfg.vision_range) 안(hitwatch.wdiff로 둥근 세계 감안, 엔진처럼 d ≤ 반지름)에 둔 개체.
            시야각 · 가림은 안 쓴다(반지름만).
  대조 D    같은 C · 같은 사건에서 스텝 t에 C의 시야 안에 있던 다른 개체(A · B · C 아님, 살아 있음) 가운데 [t − W, t] 동안 아무도 안 친(자발 · 충동 모두) 개체.
            C에 가까운 순으로 --max-ctrl개. 한 (C, 사건)의 D가 k개면 D 쪽 합에 줄마다 1/k를 곱해 넣는다(A 쪽 한 줄과 같은 무게).
  깨끗한 사건 (C, A) 짝이 앞서 이미 사건으로 잡힌 뒤 --clean-gap스텝(기본 2W) 안이면 새 사건으로 안 센다. 앞 창 [t − W, t − 1]이 앞 사건의 뒤 창 [t' + 1, t' + W]와
            겹치지 않으려면 t − t' > 2W여야 해서 W 대신 2W를 기본으로 한다(--clean-gap W로 낮출 수 있다). 같은 원칙으로 (C, D)가 앞 사건의 A 쪽 짝으로 쓰인 지
            clean-gap스텝 안이면 그 D는 대조로 안 쓴다. 구경꾼 C에게 쓸 D가 하나도 없으면 그 (C, 사건)은 통째로 뺀다(A · B · D 쪽을 같은 사건 몫으로 맞춘다).
  창        앞 창 [t − W, t − 1] · 뒤 창 [t + 1, t + W](t 자신은 어느 창에도 안 든다). 읽기 첫 W스텝 안의 사건(앞 창 모자람) · 읽기 끝에 뒤 창을 다 못 채운 사건은 뺀다.
  노출      그 창에서 C · X가 둘 다 살아 있던 스텝 수.
  줄        ㉠ 닿은 줄 = C가 깨어 있고 X와 닿는 거리 안(meetwatch의 닿음 식) · 시야 줄 = C가 깨어 있고 X가 C의 시야 안.
            ㉡ 치기 명령 몫 = 닿은 줄 가운데 C의 닿는 대상(ctxwatch.touch_target)이 X인 줄(분모) 중 치기 명령 > 0인 몫 · 침 ÷ 닿은 줄(실제 침 C → X, 자발) ·
            물러남 = 그 창 안에서 시작한 C → X 닿은 줄 덩어리(끊김 ≤ --gap이면 이어짐) 가운데 시작 뒤 --retreat스텝 안에 끊기고 C → X 침이 없던 몫
            (창 첫 스텝에 이미 닿아 있던 덩어리와 창 끝에 더 이어질 수 있는 덩어리는 분모에서 뺀다).
            ㉢ 두려움 = X가 C의 시야 안인 줄에서 C의 PS_FEAR 값의 평균(공격 단계 직전 값).

낼 것: 쪽(A · D · B)마다 값별 (앞 분자 · 분모 · 율 / 뒤 분자 · 분모 · 율 / 뒤 ÷ 앞)과 이중 비 = (A 쪽 뒤 ÷ 앞) ÷ (D 쪽 뒤 ÷ 앞)(B ÷ D도 덤으로),
  구경꾼 C 단위로 묶어 다시 뽑은 부트스트랩(--boot번) 5 ~ 95% 구간.

메모리: 최근 2W + 1스텝의 스텝별 열쇠(시야 줄 · 닿은 줄 · 치기 대상 줄 · 치기 명령 줄 · 침)만 굴리는 버퍼로 두고, 사건은 t + W스텝에 그 버퍼 한 번으로 앞 · 뒤 창을 같이 센다
(스텝 × 짝 행렬 · 줄 전체를 쌓지 않는다). 사건 합은 구경꾼 C별 합으로 줄여 쌓는다.
"""
import argparse
import json
import math
import resource
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
import ctxwatch as cw  # noqa: E402
import hitwatch as hw  # noqa: E402
import meetwatch as mw  # noqa: E402
import stealwatch as sw  # noqa: E402

KEY_SHIFT = 32
QN = ("expo", "touch", "view", "tgt", "cmd", "hit", "wd_num", "wd_den", "fear_sum", "fear_n", "clump_n", "clump_len")
QI = {q: i for i, q in enumerate(QN)}
ROLES = ("A", "B", "D")                        # 0 때린 쪽 · 1 맞은 쪽 · 2 대조
ROLE_TEXT = {"A": "A 때린 쪽", "B": "B 맞은 쪽", "D": "D 대조"}
SIDE_ORDER = ("A", "D", "B")
METRICS = (("touch", "㉠ 닿은 줄 ÷ 노출", "touch", "expo"),
           ("view", "㉠ 시야 줄 ÷ 노출", "view", "expo"),
           ("cmd", "㉡ 치기 명령 몫(대상 X인 줄)", "cmd", "tgt"),
           ("hit", "㉡ 침 ÷ 닿은 줄", "hit", "touch"),
           ("wd", "㉡ 물러남 몫(닿음 덩어리)", "wd_num", "wd_den"),
           ("fear", "㉢ 두려움 평균(시야 줄)", "fear_sum", "fear_n"))
CI_METRICS = ("touch", "fear")
CHUNK = 4000                                   # 한 번에 행렬로 세는 (C, X) 짝 수 상한


def _key(a, b):
    return (np.asarray(a, dtype=np.int64) << KEY_SHIFT) | np.asarray(b, dtype=np.int64)


def _sorted(k_):
    return np.sort(k_, kind="stable")


# ---------------------------------------------------------------- 시야 짝 · 닿음 덩어리
def view_pairs(x, y, ok, W, H, vr):
    """ok인 칸들 가운데 시야 반지름 vr 안(d ≤ vr, 둥근 세계)인 모든 짝의 칸 번호 (i, j), i < j 와 거리². meetwatch.touch_pairs와 같은 격자를 쓴다."""
    r2 = float(np.nextafter(np.float64(vr) * np.float64(vr), np.inf))        # d² < r2  ⇔  d² ≤ vr²
    i, j = mw.touch_pairs(x, y, ok, W, H, r2)
    if not len(i):
        return i, j, np.zeros(0, dtype=np.float64)
    dx = hw.wdiff(x[j] - x[i], W).astype(np.float64)
    dy = hw.wdiff(y[j] - y[i], H).astype(np.float64)
    return i, j, dx * dx + dy * dy


def _clumps(T, H, gap, retreat):
    """T · H: (스텝, 짝) bool(닿은 줄 · C → X 침). 짝마다 닿은 스텝을 끊김 ≤ gap으로 이은 덩어리를 세어 (물러남 수, 분모, 덩어리 수, 길이 합)를 짝별로 낸다.
    분모 = 창 첫 스텝에서 시작하지 않았고(왼쪽 끊김 아님) 창 끝에 더 이어질 수 있지 않은(끊긴 스텝 > gap) 덩어리."""
    n, q = T.shape
    z = np.zeros(q)
    cc, rr = np.nonzero(T.T)                     # 짝 번호 · 스텝 순
    if not len(cc):
        return z, z.copy(), z.copy(), z.copy()
    new = np.ones(len(cc), dtype=bool)
    new[1:] = (cc[1:] != cc[:-1]) | (rr[1:] - rr[:-1] - 1 > gap)
    st = np.flatnonzero(new)
    en = np.append(st[1:] - 1, len(cc) - 1)
    col, a, b = cc[st], rr[st], rr[en]
    elig = (a > 0) & ((n - b - 1) > gap)
    Hc = np.cumsum(H, axis=0, dtype=np.int32)
    h_in = Hc[b, col] - np.where(a > 0, Hc[np.maximum(a - 1, 0), col], 0)
    wd = elig & ((b - a) < retreat) & (h_in == 0)
    ln = np.where(elig, b - a + 1, 0).astype(np.float64)
    return (np.bincount(col, weights=wd.astype(np.float64), minlength=q), np.bincount(col, weights=elig.astype(np.float64), minlength=q),
            np.bincount(col, weights=elig.astype(np.float64), minlength=q), np.bincount(col, weights=ln, minlength=q))


# ---------------------------------------------------------------- 추적기
class WitnessTracker:
    """침 사건마다 구경꾼 · 대조를 고르고 앞 · 뒤 창 값을 센다. update()로 한 스텝(연속)을 넣고, finish()로 읽기 끝을 닫는다.
    세계 없이 시험할 수 있게 id · 줄 · 침만 받는다. 사건은 t + W스텝에 버퍼(최근 2W + 1스텝)로 한 번에 센다."""

    def __init__(self, window=500, max_ctrl=4, t_first=0, gap=20, retreat=5, clean_gap=None, keep_rows=False):
        self.W, self.max_ctrl, self.t_first = int(window), int(max_ctrl), int(t_first)
        self.gap, self.retreat = int(gap), int(retreat)
        self.clean_gap = 2 * self.W if clean_gap is None else int(clean_gap)
        if self.W < 1:
            raise ValueError("window는 1 이상이어야 한다")
        self.buf = deque()
        self.pending = deque()
        self.last_att = {}                       # id → 마지막으로 친 스텝(자발 · 충동 모두)
        self.last_use = {}                       # (C, A) 열쇠 → 사건으로 잡힌 마지막 스텝
        self.units = {}                          # 구경꾼 C id → (역할 3, 창 2, 값 12) 합(D는 무게 1/k)
        self.keep_rows = bool(keep_rows)
        self.row_log = []
        self.t_last = None
        self.steps = 0
        self.cnt = {"hits_sp": 0, "hits_imp": 0, "hit_not_in_touch": 0, "skip_front": 0, "skip_back": 0, "skip_no_witness": 0,
                    "skip_clean": 0, "skip_ctrl_clean": 0, "skip_no_ctrl": 0, "events_kept": 0, "pairs_A_kept": 0,
                    "pairs_A": 0, "pairs_D": 0, "events_eval": 0, "view_lines": 0, "touch_lines": 0}
        self.buf_keys = 0
        self.buf_keys_peak = 0

    # -- 한 스텝
    def update(self, t, alive_ids, awake, view_i, view_j, view_d2, touch_i, touch_j, line_i, line_j, tl_i, tl_j, cmd_i, cmd_j,
               hit_att=(), hit_vic=(), hit_imp=(), fear=None, ev_ok=None):
        """ev_ok: 침마다 사건으로 쓸지(bool · 없으면 자발 침 전부) — 안 쓰는 침도 '누가 쳤나' · 침 줄에는 그대로 든다(ownwatch가 덤불 곁 침만 고를 때 쓴다).
        t: 스텝(연속). alive_ids: 산 개체 id · awake: 그 개체가 깨어 있는가 · fear: 그 개체의 두려움(없으면 None).
        view_*: 시야 반지름 안인 산 짝(무방향, id) · view_d2: 거리². touch_*: 닿은 짝(무방향, id) · line_*: 그쪽이 깨어 있어 닿은 줄이 생김 ·
        tl_*: 그 줄에서 닿는 대상이 상대(줄이 있어야 함) · cmd_*: 그 가운데 치기 명령 > 0. 침: hit_att → hit_vic(id) · hit_imp(충동 구간 침)."""
        t = int(t)
        if self.t_last is not None and t != self.t_last + 1:
            raise ValueError(f"스텝이 이어지지 않는다: {self.t_last} 다음 {t}")
        self.t_last = t
        self.steps += 1
        ids = np.asarray(alive_ids, dtype=np.int64)
        order = np.argsort(ids, kind="stable")
        al = ids[order]
        aw = np.asarray(awake, dtype=bool)[order]
        fr = None if fear is None else np.asarray(fear, dtype=np.float32)[order]
        vi, vj = np.asarray(view_i, dtype=np.int64), np.asarray(view_j, dtype=np.int64)
        vd = np.asarray(view_d2, dtype=np.float64)
        pi, pj = np.searchsorted(al, vi), np.searchsorted(al, vj)
        mi, mj = aw[pi], aw[pj]
        vk = np.concatenate([_key(vi[mi], vj[mi]), _key(vj[mj], vi[mj])])
        o = np.argsort(vk, kind="stable")
        vk = vk[o]
        vf = None if fr is None else np.concatenate([fr[pi[mi]], fr[pj[mj]]])[o]
        ti, tj = np.asarray(touch_i, dtype=np.int64), np.asarray(touch_j, dtype=np.int64)
        fw, bw = _key(ti, tj), _key(tj, ti)
        li, lj, tli, tlj, ci, cj = (np.asarray(v, dtype=bool) for v in (line_i, line_j, tl_i, tl_j, cmd_i, cmd_j))
        tk = _sorted(np.concatenate([fw[li], bw[lj]]))
        gk = _sorted(np.concatenate([fw[tli], bw[tlj]]))
        ck = _sorted(np.concatenate([fw[ci], bw[cj]]))
        ha, hv, himp = np.asarray(hit_att, dtype=np.int64), np.asarray(hit_vic, dtype=np.int64), np.asarray(hit_imp, dtype=bool)
        sp = ~himp
        hk = _sorted(_key(ha[sp], hv[sp]))
        self.cnt["hits_sp"] += int(sp.sum())
        self.cnt["hits_imp"] += int(himp.sum())
        self.cnt["view_lines"] += len(vk)
        self.cnt["touch_lines"] += len(tk)
        if len(hk):
            ix = np.minimum(np.searchsorted(tk, hk), max(len(tk) - 1, 0))
            self.cnt["hit_not_in_touch"] += int((~(tk[ix] == hk)).sum()) if len(tk) else len(hk)
        for a_ in ha.tolist():
            self.last_att[a_] = t
        ent = {"t": t, "alive": al, "view": vk, "vfear": vf, "touch": tk, "tgt": gk, "cmd": ck, "hit": hk}
        sz = len(al) + len(vk) * (1 if vf is None else 2) + len(tk) + len(gk) + len(ck) + len(hk)
        ent["size"] = sz
        self.buf.append(ent)
        self.buf_keys += sz
        if len(self.buf) > 2 * self.W + 1:
            self.buf_keys -= self.buf.popleft()["size"]
        self.buf_keys_peak = max(self.buf_keys_peak, self.buf_keys)
        while self.pending and self.pending[0]["due"] <= t:
            self._evaluate(self.pending.popleft())
        ev = sp if ev_ok is None else sp & np.asarray(ev_ok, dtype=bool)
        if ev.any():
            self._detect(t, al, aw, vi, vj, vd, ha[ev], hv[ev])
        if t % 1000 == 0:
            self.last_use = {k_: v for k_, v in self.last_use.items() if t - v <= self.clean_gap}
            self.last_att = {k_: v for k_, v in self.last_att.items() if t - v <= self.W}

    # -- 사건 · 구경꾼 · 대조 고르기
    def _detect(self, t, al, aw, vi, vj, vd, att, vic):
        W = self.W
        src, dst, dd = np.concatenate([vi, vj]), np.concatenate([vj, vi]), np.concatenate([vd, vd])
        o = np.argsort(src, kind="stable")
        src, dst, dd = src[o], dst[o], dd[o]

        def neigh(i_):
            lo, hi = np.searchsorted(src, i_, side="left"), np.searchsorted(src, i_, side="right")
            return dst[lo:hi], dd[lo:hi]
        rows_c, rows_x, rows_r, rows_w, rows_e = [], [], [], [], []
        for ev, (a, b) in enumerate(zip(att.tolist(), vic.tolist())):
            if t - W < self.t_first:
                self.cnt["skip_front"] += 1
                continue
            cands = np.intersect1d(neigh(a)[0], neigh(b)[0])
            if len(cands):
                pos = np.minimum(np.searchsorted(al, cands), len(al) - 1)
                cands = cands[(al[pos] == cands) & aw[pos]]
            cands = cands[(cands != a) & (cands != b)]
            if not len(cands):
                self.cnt["skip_no_witness"] += 1
                continue
            kept = 0
            for c in cands.tolist():
                if t - self.last_use.get((c << KEY_SHIFT) | a, -(10 ** 9)) <= self.clean_gap:
                    self.cnt["skip_clean"] += 1
                    continue
                nid, nd = neigh(c)
                ok = (nid != a) & (nid != b) & (nid != c)
                ds = []
                for x_, d_ in zip(nid[ok].tolist(), nd[ok].tolist()):
                    if self.last_att.get(x_, -(10 ** 9)) >= t - W:        # [t − W, t]에 누군가를 친 개체
                        continue
                    if t - self.last_use.get((c << KEY_SHIFT) | x_, -(10 ** 9)) <= self.clean_gap:    # 앞 사건의 A 쪽 창에 걸림
                        self.cnt["skip_ctrl_clean"] += 1
                        continue
                    ds.append((d_, x_))
                if not ds:
                    self.cnt["skip_no_ctrl"] += 1
                    continue
                ds.sort()
                ds = [x_ for _, x_ in ds[:self.max_ctrl]]
                self.last_use[(c << KEY_SHIFT) | a] = t
                for x_, r_, w_ in [(a, 0, 1.0), (b, 1, 1.0)] + [(d_, 2, 1.0 / len(ds)) for d_ in ds]:
                    rows_c.append(c), rows_x.append(x_), rows_r.append(r_), rows_w.append(w_), rows_e.append(ev)
                kept += 1
            if kept:
                self.cnt["events_kept"] += 1
                self.cnt["pairs_A_kept"] += kept
        if rows_c:
            self.pending.append({"due": t + W, "t": t, "c": np.array(rows_c, dtype=np.int64), "x": np.array(rows_x, dtype=np.int64),
                                 "r": np.array(rows_r, dtype=np.int64), "w": np.array(rows_w, dtype=np.float64),
                                 "ev": np.array(rows_e, dtype=np.int64)})

    # -- 사건 세기(버퍼 한 번)
    def _evaluate(self, item):
        W = self.W
        buf = list(self.buf)
        if len(buf) != 2 * W + 1 or buf[0]["t"] != item["t"] - W:
            raise RuntimeError("버퍼가 사건의 앞 · 뒤 창을 덮지 못한다")
        c, x, r, w = item["c"], item["x"], item["r"], item["w"]
        self.cnt["events_eval"] += len(np.unique(item["ev"]))
        self.cnt["pairs_A"] += int((r == 0).sum())
        self.cnt["pairs_D"] += int((r == 2).sum())
        for lo in range(0, len(c), CHUNK):
            sl = slice(lo, lo + CHUNK)
            Z = self._count(buf, c[sl], x[sl])
            cs, rs, ws = c[sl], r[sl], w[sl]
            if self.keep_rows:
                self.row_log.append((cs.copy(), x[sl].copy(), rs.copy(), ws.copy(), Z.copy()))
            u, inv = np.unique(cs, return_inverse=True)
            S = np.zeros((len(u), 3, 2, len(QN)))
            np.add.at(S, (inv, rs), ws[:, None, None] * Z)
            for k_, cid in enumerate(u.tolist()):
                if cid in self.units:
                    self.units[cid] += S[k_]
                else:
                    self.units[cid] = S[k_].copy()

    def _count(self, buf, c, x):
        """(C, X) 짝 q개의 앞 · 뒤 창 값: (q, 2, 값 12). 행 = 스텝 t − W … t + W(가운데 t는 안 센다)."""
        W = self.W
        S, q = len(buf), len(c)
        Q = _key(c, x)
        T, V, G, Cm, Hh = (np.zeros((S, q), dtype=bool) for _ in range(5))
        F = np.zeros((S, q), dtype=np.float32)
        Vn = np.zeros((S, q), dtype=bool)
        U, inv = np.unique(np.concatenate([c, x]), return_inverse=True)
        ci_, xi_ = inv[:q], inv[q:]
        AL = np.zeros((S, len(U)), dtype=bool)

        def hit(arr):
            ix = np.minimum(np.searchsorted(arr, Q), len(arr) - 1)
            return arr[ix] == Q, ix
        for s, b in enumerate(buf):
            p = np.minimum(np.searchsorted(b["alive"], U), max(len(b["alive"]) - 1, 0))
            if len(b["alive"]):
                AL[s] = b["alive"][p] == U
            if s == W:
                continue
            if len(b["touch"]):
                m, _ = hit(b["touch"])
                T[s] = m
                if m.any():
                    for arr, M_ in ((b["tgt"], G), (b["cmd"], Cm), (b["hit"], Hh)):
                        if len(arr):
                            M_[s] = hit(arr)[0] & m
            if len(b["view"]):
                m, ix = hit(b["view"])
                V[s] = m
                if b["vfear"] is not None:
                    Vn[s] = m
                    F[s] = np.where(m, b["vfear"][ix], 0.0)
        both = AL[:, ci_] & AL[:, xi_]
        Z = np.zeros((q, 2, len(QN)))
        for k_, sl in enumerate((slice(0, W), slice(W + 1, 2 * W + 1))):
            wn, wd, cn, cl = _clumps(T[sl], Hh[sl], self.gap, self.retreat)
            for name, v in (("expo", both[sl].sum(0)), ("touch", T[sl].sum(0)), ("view", V[sl].sum(0)), ("tgt", G[sl].sum(0)),
                            ("cmd", Cm[sl].sum(0)), ("hit", Hh[sl].sum(0)), ("wd_num", wn), ("wd_den", wd),
                            ("fear_sum", F[sl].sum(0, dtype=np.float64)), ("fear_n", Vn[sl].sum(0)), ("clump_n", cn), ("clump_len", cl)):
                Z[:, k_, QI[name]] = v
        return Z

    def finish(self):
        """읽기 끝: 뒤 창을 다 못 채운 사건을 뺀다(수만 센다)."""
        for it in self.pending:
            self.cnt["skip_back"] += len(np.unique(it["ev"]))
        self.pending.clear()

    # -- 요약
    def result(self, boot=200, seed=0):
        keys = sorted(self.units)
        U = np.array([self.units[k_] for k_ in keys]) if keys else np.zeros((0, 3, 2, len(QN)))
        out = {"counts": {k_: int(v) for k_, v in self.cnt.items()}, "clean_gap": self.clean_gap, "window": self.W,
               "witness_units": int(len(keys)), "buffer_keys_peak": int(self.buf_keys_peak)}
        if not len(keys):
            return out
        tot = U.sum(0)
        out["fear_available"] = bool(tot[:, :, QI["fear_n"]].sum() > 0)
        out["metrics"] = {}
        rng = np.random.default_rng(seed)
        idx = rng.integers(0, len(keys), size=(int(boot), len(keys))) if boot > 0 else None
        Ub = None
        if idx is not None:
            cnt = np.zeros((int(boot), len(keys)))
            for b_ in range(int(boot)):
                cnt[b_] = np.bincount(idx[b_], minlength=len(keys))
            Ub = (cnt @ U.reshape(len(keys), -1)).reshape(int(boot), 3, 2, len(QN))
        for name, label, num, den in METRICS:
            m = {"label": label, "num": num, "den": den}
            rates = _rate(tot, num, den)                                   # (3, 2)
            for ri, role in enumerate(ROLES):
                m[role] = {"pre_num": float(tot[ri, 0, QI[num]]), "pre_den": float(tot[ri, 0, QI[den]]), "pre_rate": _nn(rates[ri, 0]),
                           "post_num": float(tot[ri, 1, QI[num]]), "post_den": float(tot[ri, 1, QI[den]]), "post_rate": _nn(rates[ri, 1]),
                           "post_over_pre": _nn(_post_pre(tot, num, den)[ri])}
            pp = _post_pre(tot, num, den)
            m["double"] = _nn(pp[0] / pp[2]) if _ok(pp[0], pp[2]) else None
            m["double_B"] = _nn(pp[1] / pp[2]) if _ok(pp[1], pp[2]) else None
            if Ub is not None:
                pb = _post_pre(Ub, num, den)                               # (boot, 3)
                with np.errstate(all="ignore"):
                    d = pb[:, 0] / pb[:, 2]
                d = d[np.isfinite(d)]
                m["double_ci"] = [float(np.percentile(d, 5)), float(np.percentile(d, 95))] if len(d) >= 10 else None
                m["double_ci_n"] = int(len(d))
            out["metrics"][name] = m
        out["clumps"] = {role: {win: {"n": float(tot[ri, wi, QI["clump_n"]]),
                                      "mean_len": _nn(tot[ri, wi, QI["clump_len"]] / tot[ri, wi, QI["clump_n"]]) if tot[ri, wi, QI["clump_n"]] > 0 else None}
                                for wi, win in enumerate(("pre", "post"))} for ri, role in enumerate(ROLES)}
        return out


def _nn(v):
    v = float(v)
    return v if math.isfinite(v) else None


def _ok(a, b):
    return bool(np.isfinite(a) and np.isfinite(b) and b != 0)


def _rate(S, num, den):
    n, d = S[..., QI[num]], S[..., QI[den]]
    with np.errstate(all="ignore"):
        return np.where(d > 0, n / np.where(d > 0, d, 1.0), np.nan)


def _post_pre(S, num, den):
    r = _rate(S, num, den)                                                 # (..., 3, 2)
    with np.errstate(all="ignore"):
        return r[..., 1] / r[..., 0]


# ---------------------------------------------------------------- 세계 읽기
def gene_cols(cfg, specs):
    """'블록이름:칸' 목록 → 유전자 줄(b2g)의 열 번호 목록. 예: am_us:4 = 편도체 US 통로 무게의 다섯째(남의 아픔)."""
    if not specs:
        return []
    from kkumteul import brain2
    tab = brain2.block_table(cfg, genes=True)
    cols = []
    for sp in specs:
        name, _, idx = str(sp).partition(":")
        if name not in tab:
            raise ValueError(f"유전자 블록이 없다: {name} (있는 것: {', '.join(tab)})")
        start, n = tab[name]
        k = int(idx) if idx else 0
        if not (0 <= k < n):
            raise ValueError(f"{name}의 칸은 0 ~ {n - 1}이다: {k}")
        cols.append(start + k)
    return cols


def watch(world, steps, window=500, max_ctrl=4, seed=0, gap=20, retreat=5, clean_gap=None, boot=200, zero_genes=()):
    from kkumteul import stages as st
    cfg = world.cfg
    if not cfg.conflict_enabled:
        raise ValueError("공격(conflict_enabled)이 꺼진 세계다 — 칠 일이 없다")
    if cfg.passive:
        raise ValueError("대조 실행(passive)은 죽음 · 출생이 따로 정해져 읽지 않는다")
    if not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    vr = float(cfg.vision_range)
    s = world.s
    zcols = gene_cols(cfg, zero_genes)
    steps = int(steps)
    t0 = int(world.step_no)
    tr = WitnessTracker(window, max_ctrl, t0, gap, retreat, clean_gap)
    box = []
    orig = sw._install(st, box)
    pops, bad, seen, fear_seen = [], 0, 0, 0
    max_err = 0.0
    e0 = np.zeros(0, dtype=np.int64)
    eb = np.zeros(0, dtype=bool)
    try:
        for _ in range(steps):
            t = int(world.step_no)
            if zcols:
                world.s.b2g[:, zcols] = 0.0    # 스텝마다 다시 누른다(새끼가 물려받으며 변이로 0에서 벗어나지 않게)
            world.step()
            if not box:
                raise RuntimeError("공격 단계가 안 돌았다")
            sn = box.pop()
            rp = sw.replay_attack(sn)
            chk = sw.check_replay(sn, rp)
            seen += 1
            bad += int(not chk["ok"])
            max_err = max(max_err, chk["energy_err"])
            ids, alive, P = sn["ids"], sn["alive"], sn["P"]
            if len(ids) and int(ids.max()) >= (1 << 31):
                raise ValueError("id가 2^31 이상이라 짝 열쇠가 모자라다")
            pops.append(int(alive.sum()))
            awake = alive & (sn["asleep"] <= 0.0)
            ai = np.flatnonzero(alive)
            vi, vj, vd = view_pairs(sn["x"], sn["y"], alive, P["W"], P["H"], vr)
            i, j = mw.touch_pairs(sn["x"], sn["y"], alive & (sn["energy"] > 0.0), P["W"], P["H"], P["reach2"])
            ha, hv, himp = rp["hit_att"], rp["hit_vic"], rp["hit_imp"]
            if len(i):
                att = np.unique(np.concatenate([i[awake[i]], j[awake[j]]]))
                tgt = np.full(len(alive), -1, dtype=np.int64)
                if len(att):
                    tgt[att] = cw.touch_target(sn["x"], sn["y"], sn["energy"], alive, att, P["W"], P["H"], P["reach2"])
                li, lj = awake[i], awake[j]
                ti, tj = li & (tgt[i] == j), lj & (tgt[j] == i)
                ci, cj = ti & (sn["act"][i] > 0.0), tj & (sn["act"][j] > 0.0)
                targs = (ids[i], ids[j], li, lj, ti, tj, ci, cj)
            else:
                targs = (e0, e0, eb, eb, eb, eb, eb, eb)
            fe = sn.get("fear")
            fear_seen += int(fe is not None)
            tr.update(t, ids[ai], awake[ai], ids[vi], ids[vj], vd, *targs, ids[ha], ids[hv], himp, fear=None if fe is None else fe[ai])
    finally:
        st.attack = orig
    end_t = int(world.step_no) - 1
    base = {"steps": steps, "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)) if pops else 0.0}
    if not pops:
        return {**base, "note": "읽은 스텝이 없다"}
    tr.finish()
    res = {**base, "params": {"window": int(window), "max_ctrl": int(max_ctrl), "gap": int(gap), "retreat": int(retreat),
                              "clean_gap": tr.clean_gap, "vision_range": vr, "vision_fov": float(getattr(cfg, "vision_fov", float("nan"))),
                              "boot": int(boot)}}
    res["replay"] = {"steps": seen, "bad_steps": bad, "max_energy_err": max_err}
    res["fear_steps"] = fear_seen
    res["view"] = {"lines_per_step": tr.cnt["view_lines"] / max(seen, 1), "touch_lines_per_step": tr.cnt["touch_lines"] / max(seen, 1)}
    res["peak_rss_mb"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0
    res.update(tr.result(boot, seed))
    res["caveats"] = _caveats(res)
    return res


def _caveats(res):
    r, pm, cn = res["replay"], res["params"], res["counts"]
    c = [f"침은 stealwatch의 공격 단계 다시 셈이 낸 것이고 엔진 상태와 스텝마다 대조했다: 어긋난 스텝 {r['bad_steps']}/{r['steps']} (0이어야 한다). 사건은 자발 침만이고 "
         f"충동 침 {cn['hits_imp']}번은 사건이 아니다(대조 D를 가르는 '아무도 안 침'에는 충동 침도 든다). 침이 닿은 줄 밖에서 나온 수 {cn['hit_not_in_touch']} "
         f"(자는 개체의 침은 닿은 줄이 없어 여기 든다 — 0이 아니면 '침 ÷ 닿은 줄'이 그만큼 어긋난다)."]
    c.append(f"구경꾼은 '시야 반지름({pm['vision_range']}) 안'일 뿐이다 — 시야각({pm['vision_fov']:.3f} rad) · 가림은 안 썼고, 실제로 그 침에 주목했는지는 모른다. "
             "그래서 시야 반지름 안의 모두가 본 것으로 센다(뒤를 보고 있던 개체도 든다).")
    c.append("A는 싸움 한가운데 있던 개체라 대조 D와 처지가 다르다: 침 직후 A 곁은 붐비고 가깝고 소란하다(그 개체는 B에게 계속 닿아 있다). D는 C에게 가까운 순으로 골랐고 "
             "A · D 모두 사건 스텝에 C의 시야 안이라 가까움 · 붐빔은 일부만 걸러진다. 이중 비는 그 차이를 뺀 몫이 아니다.")
    c.append("앞 · 뒤 견줌에 나이 듦이 낀다: C · X 모두 뒤 창에서 더 늙고(본디 덜 치는 쪽으로) 에너지 · 위치도 변한다. D가 같은 C의 같은 창을 쓰므로 이 몫은 걸러지지만 "
             "A와 D의 나이 · 상태 차이까지는 안 가른다.")
    c.append(f"D = 사건 스텝에 C의 시야 안에 있었고 [t − W, t]에 아무도 안 친 개체(맞은 개체는 걸러지지 않는다 — D가 따로 맞았을 수 있다), 가까운 순 {pm['max_ctrl']}개. "
             "(C, 사건)의 D가 k개면 D 쪽 합에 줄마다 1/k를 곱했다(A 쪽과 같은 무게). 쓸 D가 없는 (C, 사건)은 통째로 뺐다.")
    c.append(f"깨끗한 사건 간격 {pm['clean_gap']}스텝: (C, A) 짝은 앞 사건 뒤 {pm['clean_gap']}스텝 안이면 새 사건이 아니다(앞 창이 앞 사건의 뒤 창과 겹치지 않으려면 2W가 필요하다). "
             "앞 사건의 A 쪽 짝이던 (C, D)는 같은 간격 안이면 대조로 안 쓴다. 단 앞서 D로 쓰인 짝이 뒤 사건의 A 쪽이 되는 것은 막지 않는다. "
             "사건 사이 간격 말고도 같은 개체가 여러 사건의 A · B · C로 거듭 나오므로 부트스트랩은 구경꾼 C 단위로 묶어 뽑았다(A나 D 쪽 겹침은 반영 못 함).")
    c.append(f"물러남 = C → X 닿은 줄 덩어리(끊김 ≤ {pm['gap']}스텝은 이어짐)가 시작 뒤 {pm['retreat']}스텝 안에 끊기고 C → X 침이 없던 몫. 창 첫 스텝에 이미 닿아 있던 덩어리 · "
             "창 끝에 더 이어질 수 있는 덩어리는 분모에서 뺀다. 닿음이 끊긴 이유가 C의 물러남인지 X의 도망인지는 가르지 않는다.")
    fear_txt = ("두려움은 공격 단계 직전의 s.b2 persist 열(PS_FEAR)을 복사한 것이다 — 그 스텝 뇌 단계(편도체)가 쓴 값이고 앞 스텝 감각으로 계산됐으며, 그 값이 가리킨 대상이 "
                "X인지는 모른다(C가 시야의 누구를 보고 두려워했는지가 아니라 시야 줄마다 C의 두려움 값을 그대로 합쳤다).") if res.get("fear_available") else \
        "두려움 열을 못 읽어(옛 코드이거나 뇌 2.0이 꺼진 판) ㉢은 비었다."
    c.append(fear_txt)
    c.append("노출 · 줄은 스텝 단위다. 한 스텝에 닿은 짝은 줄이 둘까지이고 줄 분모는 '깨어 있는 C가 X와 닿은 스텝'이다. 앞 · 뒤 창 사이에 C나 X가 죽으면 노출이 거기서 끝난다(id는 다시 안 쓰인다).")
    return c


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "  -  " if v is None else f"{v:.{d}f}"


def table(res) -> str:
    if "note" in res:
        return f"{res['note']} (steps={res['steps']})"
    L = []
    pm, r, cn = res["params"], res["replay"], res["counts"]
    L.append(f"스텝 {res['steps']} (끝 {res['end_step']}) · 평균 개체 {res['pop_mean']:.0f} · 창 W {pm['window']} · 시야 반지름 {pm['vision_range']} · 대조 최대 {pm['max_ctrl']}"
             f" · 깨끗한 간격 {pm['clean_gap']} · 부트스트랩 {pm['boot']}")
    L.append(f"[검증] 어긋난 스텝 {r['bad_steps']}/{r['steps']} · 자발 침 사건 {cn['hits_sp']} · 충동 침 {cn['hits_imp']} (사건 아님) · 닿은 줄 밖 침 {cn['hit_not_in_touch']}"
             f" · 시야 줄/스텝 {res['view']['lines_per_step']:.0f} · 닿은 줄/스텝 {res['view']['touch_lines_per_step']:.0f} · 버퍼 열쇠 최대 {res['buffer_keys_peak']}"
             f" · 최대 메모리 {res['peak_rss_mb']:.0f}MB")
    L.append(f"[사건] 구경꾼 있는 사건 {cn['events_eval']} · 구경꾼-사건 짝 (C, A) {cn['pairs_A']} · 대조 짝 (C, D) {cn['pairs_D']} · 구경꾼 C(묶음 단위) {res['witness_units']}")
    L.append(f"[건너뜀] 앞 창 모자람 {cn['skip_front']} · 뒤 창 모자람 {cn['skip_back']} · 구경꾼 없음 {cn['skip_no_witness']} · 깨끗하지 않은 (C, A) {cn['skip_clean']}"
             f" · 깨끗하지 않은 D 후보 {cn['skip_ctrl_clean']} · 쓸 D 없는 (C, 사건) {cn['skip_no_ctrl']}")
    if "metrics" not in res:
        L.append("(센 사건이 없다)")
        return "\n".join(L)
    L.append(f"\n[값별] 쪽 · 앞 (분자 / 분모 = 율) · 뒤 (분자 / 분모 = 율) · 뒤 ÷ 앞.  이중 비 = (A 쪽 뒤 ÷ 앞) ÷ (D 쪽 뒤 ÷ 앞) — 1보다 작으면 A를 덜 대함")
    for name, label, _, _ in METRICS:
        m = res["metrics"][name]
        L.append(f"  {label}")
        for role in SIDE_ORDER:
            x = m[role]
            L.append(f"    {ROLE_TEXT[role]:10s} 앞 {x['pre_num']:10.1f} / {x['pre_den']:10.1f} = {_f(x['pre_rate'], 4):>7s}   뒤 {x['post_num']:10.1f} / {x['post_den']:10.1f}"
                     f" = {_f(x['post_rate'], 4):>7s}   뒤÷앞 {_f(x['post_over_pre'], 3):>6s}")
        ci = m.get("double_ci")
        ci_t = f"  5~95% {ci[0]:.3f} ~ {ci[1]:.3f}" if ci and name in CI_METRICS else ""
        L.append(f"    이중 비 A÷D {_f(m['double'], 3)}{ci_t}   (B÷D {_f(m['double_B'], 3)})")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=10000)
    ap.add_argument("--window", type=int, default=500)
    ap.add_argument("--max-ctrl", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--gap", type=int, default=20)
    ap.add_argument("--retreat", type=int, default=5)
    ap.add_argument("--clean-gap", type=int, default=None, help="깨끗한 사건 간격(기본 2 × window)")
    ap.add_argument("--boot", type=int, default=200)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--zero-gene", nargs="*", default=[], help="읽는 동안 0으로 누를 유전자 칸 블록이름:칸 (예: am_us:4 — --set으로는 이미 사는 개체의 유전자가 안 바뀐다)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if a.window < 1 or a.max_ctrl < 1:
        raise SystemExit("--window와 --max-ctrl은 1 이상이어야 한다")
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
    t_start = time.time()
    res = watch(world, a.steps, a.window, a.max_ctrl, a.seed, a.gap, a.retreat, a.clean_gap, a.boot, a.zero_gene)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "zero_gene": list(a.zero_gene), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 (체크포인트 열기 제외) · 스텝당 {res['seconds'] / max(res['steps'], 1):.3f}초")
    if "caveats" in res:
        print("\n[주의 · 근사]")
        for c in res["caveats"]:
            print("  - " + c)
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(f"\n저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
