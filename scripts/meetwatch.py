"""같은 짝이 거듭 만날수록 덜 치는가 — 짝(A, B)의 닿음 만남을 차례로 번호 매기고 만남 번호별 치기를 읽는 도구.

체크포인트를 열어 N스텝 더 돌리며 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(계수기 norm_measure만 켠다 — stealwatch · ctxwatch와 같다).

    python scripts/meetwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 20000] [--code <코드 사본 폴더>] [--set 이름=값 ...]
                                [--out 결과.json] [--gap 20] [--retreat 5] [--min-hits 3] [--seed 0] [--age-bins 100,300,600,1000,1500]

--code: 그 체크포인트를 만든 코드 사본(안에 kkumteul/ 이 있는 폴더). 안 주면 이 스크립트가 든 레포의 코드로 읽는다.
--set:  읽은 뒤 덮어쓸 설정.   --seed: 방향 쏠림의 동전 던지기 모의(기대값은 정확한 이항 계산이고, 모의는 맞는지 보는 확인용)에만 쓴다.
--age-bins: ㉤ 나이 칸 경계(쉼표로 구분, 기본 100,300,600,1000,1500 → <100 · 100~299 · … · 1500+).

정의
  닿음   한 스텝에 A와 B가 모두 살아 있고(공격 단계 직전 상태) 에너지 > 0이며 닿는 거리 안(엔진의 치기가 닿는 거리와 같은 식 —
         hitwatch.wdiff로 둥근 세계를 감안한 거리² < reach2, reach2 = (2 · 몸 반지름 + 0.5)²)인 것. **가장 가까운 하나만이 아니라 닿은 짝 전부**를 센다
         (격자로 후보를 모은 뒤 엔진과 같은 식으로 거른다). 침이 이 집합 밖에서 나오면 json "touch.hit_untouched"에 센다(0이어야 한다).
  만남   한 짝의 닿음이 이어진 덩어리. 닿음이 끊겨도 끊긴 스텝이 --gap 이하이면 같은 만남(끊긴 스텝 수 = 다시 닿은 스텝 − 마지막 닿은 스텝 − 1).
         짝마다 읽기 창 안에서 1번째 · 2번째 … 번호. 짝은 한 쪽이 죽으면 끝난다(id는 다시 안 쓰인다).
  줄     방향 있는 닿음 줄 = (A가 깨어 있고 B와 닿은 스텝) 하나. 한 스텝에 닿은 짝은 줄이 둘까지(A → B · B → A).
  침     stealwatch.replay_attack의 다시 셈이 낸 실제 침(A → B). 자발 = 충동 구간이 아닌 개체의 침(stealwatch의 hit_imp 꼴), 충동 = 강제 충동 구간의 침.
         둘을 따로 센다. 명령 몫 = 'A의 닿는 대상(ctxwatch.touch_target)이 B인 줄' 가운데 A의 치기 명령(뇌 출력 > 0)인 몫.
  물러남 만남이 시작 뒤 --retreat스텝 안에 끊기고(마지막 닿은 스텝 − 시작 < retreat) 그 안에 침(자발 · 충동)이 없던 만남.
         읽기 첫 스텝에 이미 닿아 있던 만남(왼쪽 끊김)과 읽기 끝에 아직 이어질 수 있는 만남(오른쪽 끊김)은 분모에서 뺀다.
  참 처음 만남  창 안에서 태어난 개체(읽기 첫 스텝에 없던 id)가 낀 짝 — 그 개체는 창 앞의 만남이 없으므로 창 안의 1번째가 참 1번째다.
         group "born"으로 같은 표를 따로 낸다. (group: all 전부 · born 참 처음 · kin 가까운 친척 짝 · nonkin 아닌 짝)

낼 것(json · 표)
  dist        만남 횟수의 분포(짝 수를 1 · 2 · 3~5 · 6~19 · 20+로 · 최다 횟수 · 20+ 짝의 수 · 그들의 만남 · 줄의 몫 · 만남 길이(줄 수) 중앙값 · 평균)
  bins        ㉠ 만남 번호 칸(1 · 2~5 · 6~19 · 20+)별 만남 수 · 길이 · 만남당 · 줄당 치기율(자발 · 충동) · 명령 몫 · ㉢ 물러난 몫, 그리고 1~5 대 20+ 비
  friend      ㉡ 친한 적 비 = 만남 번호 ≥ 4의 치기율 ÷ 번호 1의 치기율(만남당 · 줄당) · 같은 짝 안: 4번 이상 만난 짝만 1번째 만남 대 4번째 이후
  direction   ㉣ 침 ≥ --min-hits인 짝의 방향 쏠림(많이 친 쪽의 몫 평균 · 동전 던지기 기대값 · 한쪽만 친 짝의 몫)
  age         ㉤ 나이 칸 안에서 다시 센 만남 번호별 자발 줄당 치기율. 거듭 만날수록 개체가 늙고 늙은 개체가 본디 덜 칠 수 있어, 위 ㉡의 비가 나이와 섞였는지 가른다.
              나이 = 치는 쪽(방향별)의 **만남 시작 때** 나이, 칸 = --age-bins. 줄 · 자발 침을 방향별로 쌓아 만남이 닫힐 때 (치는 쪽 나이 칸, 만남 번호)에 더한다
              (충동 침은 뺀다). by_age(나이 칸 × 번호 칸) · friend_by_age(칸마다 번호 ≥ 4 ÷ 번호 1) · standardized(직접 표준화: 번호 1 만남의 줄이 나이 칸에
              든 몫을 가중으로 번호 칸마다 Σ w_a · 줄당 치기율(a) — 줄이 0인 나이 칸은 빼고 가중을 다시 1로 맞춤, 뺀 몫은 dropped_weight; 표준화 비 · 가공 안 한 비) ·
              age_line_share(번호 칸별 줄의 나이 분포). 나이를 못 읽는 옛 코드면 이 절은 없다.

메모리: 줄을 쌓지 않는다. 짝별 누적(한 번이라도 닿은 짝이 살아 있는 동안 — 한 쪽이 죽으면 합쳐 비운다) · 만남 번호 칸별 합계 · 나이 칸 × 번호 칸 합계뿐이다.
"""
import argparse
import json
import math
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
import ctxwatch as cw  # noqa: E402
import hitwatch as hw  # noqa: E402
import stealwatch as sw  # noqa: E402

NUM_CAP = 20                      # 만남 번호 칸: 1 ~ 19는 그대로, 20 이상은 한 칸(20)
NUM_BINS = (("1", 1, 1), ("2~5", 2, 5), ("6~19", 6, 19), ("20+", 20, NUM_CAP))
DIST_BINS = (("1", 1, 1), ("2", 2, 2), ("3~5", 3, 5), ("6~19", 6, 19), ("20+", 20, 10 ** 9))
GROUPS = ("all", "born", "kin", "nonkin")
KINDS = ("sp", "im")             # 자발 · 충동
KIND_TEXT = {"sp": "자발", "im": "충동"}
QTY = ("N", "lines", "tgtl", "cmd", "hs", "hi", "mhs", "mhi", "wd_den", "wd_num")
INT_COLS = ("nm", "last", "start", "cur_lines", "cur_tl", "cur_cmd", "cur_sp", "cur_im", "pair_lines", "tot_sp0", "tot_sp1", "tot_im0",
            "tot_im1", "first_lines", "first_sp", "first_im", "first_mhs", "first_mhi", "late_lines", "late_sp", "late_im", "late_n",
            "late_mhs", "late_mhi", "cur_ln0", "cur_ln1", "cur_sp0", "cur_sp1", "age_lo", "age_hi")
BOOL_COLS = ("born", "kin", "open", "leftc")
KEY_SHIFT = 32
AGE_EDGES = (100, 300, 600, 1000, 1500)
AGE_MIN_LINES = 2000                          # 같은 받침 표준화: 번호 1 · 번호 ≥ 4 줄이 둘 다 이만큼은 있어야 그 나이 칸을 쓴다
AGE_QTY = ("N", "lines", "hs", "mhs")         # 나이 칸 합계: 방향 수 · 줄 · 자발 침 · 자발 침이 있던 방향 수


# ---------------------------------------------------------------- 닿는 짝 모으기
def touch_pairs(x, y, ok, W, H, reach2):
    """ok인 칸들 가운데 닿는 거리 안(엔진의 공격 단계와 같은 식: hitwatch.wdiff 거리² < reach2)인 모든 짝의 칸 번호 (i, j), i < j.
    격자(칸 크기 ≥ 닿는 거리)로 후보를 모은 뒤 같은 식으로 거른다 — 둥근 세계 감안."""
    idx = np.flatnonzero(ok)
    n = len(idx)
    empty = np.zeros(0, dtype=np.int64)
    if n < 2:
        return empty, empty
    reach = math.sqrt(float(reach2))
    nx, ny = max(int(W // reach), 1), max(int(H // reach), 1)
    cx = np.minimum((np.mod(x[idx], W) / (W / nx)).astype(np.int64), nx - 1)
    cy = np.minimum((np.mod(y[idx], H) / (H / ny)).astype(np.int64), ny - 1)
    cell = cx * ny + cy
    order = np.argsort(cell, kind="stable")
    start = np.searchsorted(cell[order], np.arange(nx * ny + 1))
    cnt = np.diff(start)
    aa, bb = [], []
    for ox in (-1, 0, 1):
        for oy in (-1, 0, 1):
            nc = ((cx + ox) % nx) * ny + (cy + oy) % ny
            c_n = cnt[nc]
            tot = int(c_n.sum())
            if tot == 0:
                continue
            a = np.repeat(np.arange(n), c_n)
            pos = np.arange(tot) + np.repeat(start[nc] - (np.cumsum(c_n) - c_n), c_n)
            b = order[pos]
            keep = a < b
            aa.append(a[keep])
            bb.append(b[keep])
    if not aa:
        return empty, empty
    a, b = np.concatenate(aa), np.concatenate(bb)
    if nx < 3 or ny < 3:                      # 칸이 모자라면 이웃 칸이 겹쳐 같은 짝이 여러 번 나온다
        u = np.unique(a * n + b)
        a, b = u // n, u % n
    i, j = idx[a], idx[b]
    dx = hw.wdiff(x[j] - x[i], W)
    dy = hw.wdiff(y[j] - y[i], H)
    m = (dx * dx + dy * dy) < reach2
    return i[m], j[m]


# ---------------------------------------------------------------- 짝별 만남 추적
class MeetTracker:
    """닿은 짝마다 만남을 번호 매기며 센다. update()로 한 스텝의 닿은 짝 · 줄 · 침을 넣고, sweep()으로 가끔 끝난 만남 · 죽은 짝을 비우고,
    finish()로 읽기 끝에 남은 것을 닫는다. 만남이 끝나면 번호 칸별 합계(acc)에 더하고, 짝이 끝나면 분포 · 방향 · 같은 짝 안 비교에 더한다."""

    def __init__(self, gap=20, retreat=5, t_first=0, initial_ids=(), cap=4096, age_edges=AGE_EDGES):
        self.gap, self.retreat, self.t_first = int(gap), int(retreat), int(t_first)
        self.age_edges = tuple(int(e) for e in age_edges)
        self.age_seen = False                                              # update()가 나이를 받은 적이 있는가
        self.age_acc = {q: np.zeros((len(self.age_edges) + 1, NUM_CAP + 1)) for q in AGE_QTY}   # [나이 칸][만남 번호] — 치는 쪽 방향별
        self.initial = np.unique(np.asarray(list(initial_ids), dtype=np.int64))
        self.n, self.cap = 0, int(cap)
        self.lo = np.zeros(cap, dtype=np.int64)
        self.hi = np.zeros(cap, dtype=np.int64)
        self.c = {k_: np.zeros(cap, dtype=np.int32) for k_ in INT_COLS}
        self.c.update({k_: np.zeros(cap, dtype=bool) for k_ in BOOL_COLS})
        self.index = {}
        self.acc = {g: {q: np.zeros(NUM_CAP + 1) for q in QTY} for g in GROUPS}
        self.length = {g: Counter() for g in GROUPS}                       # 만남 길이(줄 수) 분포
        self.pairs_nm = {g: Counter() for g in GROUPS}                     # 만남 횟수 → 짝 수
        self.pairs_lines = {g: Counter() for g in GROUPS}                  # 만남 횟수 → 그 짝들의 줄 합
        self.direction = Counter()                                         # (종류, 침 수, 많이 친 쪽 침 수) → 짝 수
        self.same = {"all": [], "born": []}                                # 4번 이상 만난 짝의 1번째 · 4번째 이후 열 묶음
        self.hit_orphan = 0
        self.hit_total = {k_: 0 for k_ in KINDS}
        self.pair_steps = 0
        self.line_steps = 0
        self.peak_pairs = 0

    # -- 칸 관리
    def _grow(self, need):
        while self.cap < need:
            self.cap *= 2
        for nm in ("lo", "hi"):
            v = getattr(self, nm)
            setattr(self, nm, np.concatenate([v, np.zeros(self.cap - len(v), dtype=v.dtype)]))
        for k_, v in self.c.items():
            self.c[k_] = np.concatenate([v, np.zeros(self.cap - len(v), dtype=v.dtype)])

    @staticmethod
    def _key(a, b):
        return (np.minimum(a, b).astype(np.int64) << KEY_SHIFT) | np.maximum(a, b).astype(np.int64)

    # -- 한 스텝
    def update(self, t, id_i, id_j, line_i, line_j, tl_i, tl_j, cmd_i, cmd_j, kin, hit_att=(), hit_vic=(), hit_imp=(), age_i=None, age_j=None):
        """t: 스텝. 닿은 짝(중복 없음)마다: id_i · id_j(개체 id) · line_*(그쪽이 깨어 있어 줄이 생김) · tl_*(그 줄에서 닿는 대상이 상대) ·
        cmd_*(그 줄 가운데 치기 명령 > 0) · kin(가까운 친척). 침: hit_att → hit_vic(id) · hit_imp(충동 구간 침).
        age_i · age_j(선택): 닿은 짝마다 그 스텝의 두 개체 나이. 주면 방향별 줄 · 자발 침을 치는 쪽의 만남 시작 때 나이 칸으로 쌓는다."""
        t = int(t)
        if age_i is not None:
            self.age_seen = True
        id_i, id_j = np.asarray(id_i, dtype=np.int64), np.asarray(id_j, dtype=np.int64)
        line_i, line_j, tl_i, tl_j, cmd_i, cmd_j = (np.asarray(v, dtype=bool) for v in (line_i, line_j, tl_i, tl_j, cmd_i, cmd_j))
        m = len(id_i)
        if m:
            swap = id_i > id_j
            lo, hi = np.where(swap, id_j, id_i), np.where(swap, id_i, id_j)
            keys = (lo << KEY_SHIFT) | hi
            rows = np.empty(m, dtype=np.int64)
            new_pos = []
            get, nn = self.index.get, self.n
            for p, k_ in enumerate(keys.tolist()):
                r = get(k_)
                if r is None:
                    r = nn + len(new_pos)
                    self.index[k_] = r
                    new_pos.append(p)
                rows[p] = r
            if new_pos:
                if nn + len(new_pos) > self.cap:
                    self._grow(nn + len(new_pos))
                npos = np.array(new_pos, dtype=np.int64)
                rr = rows[npos]
                self.lo[rr], self.hi[rr] = lo[npos], hi[npos]
                self.c["kin"][rr] = np.asarray(kin, dtype=bool)[npos]
                if len(self.initial):
                    self.c["born"][rr] = ~(np.isin(lo[npos], self.initial) & np.isin(hi[npos], self.initial))
                else:
                    self.c["born"][rr] = True
                self.n = nn + len(new_pos)
                self.peak_pairs = max(self.peak_pairs, self.n)
            c = self.c
            # 줄 · 대상 · 명령은 lo 쪽 + hi 쪽의 합만 만남에 쌓는다(방향별 합은 침에만 둔다)
            ln = line_i.astype(np.int32) + line_j
            ln_lo, ln_hi = np.where(swap, line_j, line_i), np.where(swap, line_i, line_j)       # 방향별 줄(나이 표용)
            tl = tl_i.astype(np.int32) + tl_j
            cm = cmd_i.astype(np.int32) + cmd_j
            opened, last = c["open"][rows], c["last"][rows]
            newm = (~opened) | (t - last - 1 > self.gap)
            end_old = rows[newm & opened]
            if len(end_old):
                self._finalize_meetings(end_old)
            nr = rows[newm]
            if len(nr):
                c["nm"][nr] += 1
                c["open"][nr] = True
                c["start"][nr] = t
                c["leftc"][nr] = (t == self.t_first)
                for q in ("cur_lines", "cur_tl", "cur_cmd", "cur_sp", "cur_im", "cur_ln0", "cur_ln1", "cur_sp0", "cur_sp1"):
                    c[q][nr] = 0
                if age_i is not None:                                      # 만남 시작 때 lo 쪽 · hi 쪽 나이
                    ai, aj = np.asarray(age_i), np.asarray(age_j)
                    c["age_lo"][nr] = np.where(swap, aj, ai)[newm]
                    c["age_hi"][nr] = np.where(swap, ai, aj)[newm]
            c["last"][rows] = t
            c["cur_lines"][rows] += ln
            c["cur_ln0"][rows] += ln_lo
            c["cur_ln1"][rows] += ln_hi
            c["pair_lines"][rows] += ln
            c["cur_tl"][rows] += tl
            c["cur_cmd"][rows] += cm
            self.pair_steps += m
            self.line_steps += int(ln.sum())
        ha, hv = np.asarray(hit_att, dtype=np.int64), np.asarray(hit_vic, dtype=np.int64)
        if len(ha):
            hk = self._key(ha, hv)
            rr = np.array([self.index.get(k_, -1) for k_ in hk.tolist()], dtype=np.int64)
            imp = np.asarray(hit_imp, dtype=bool)
            ok = rr >= 0
            self.hit_orphan += int((~ok).sum())
            fwd = ha < hv                                                  # 0: lo → hi
            for kind, sel in (("sp", ok & ~imp), ("im", ok & imp)):
                self.hit_total[kind] += int(sel.sum())
                np.add.at(self.c["cur_" + kind], rr[sel], 1)
                np.add.at(self.c["tot_" + kind + "0"], rr[sel & fwd], 1)
                np.add.at(self.c["tot_" + kind + "1"], rr[sel & ~fwd], 1)
                if kind == "sp":                                           # 나이 표용 방향별 자발 침(충동은 뺀다)
                    np.add.at(self.c["cur_sp0"], rr[sel & fwd], 1)
                    np.add.at(self.c["cur_sp1"], rr[sel & ~fwd], 1)

    # -- 만남 · 짝 마무리
    def _group_masks(self, r):
        born, kin = self.c["born"][r], self.c["kin"][r]
        return {"all": np.ones(len(r), dtype=bool), "born": born, "kin": kin, "nonkin": ~kin}

    def _finalize_meetings(self, r, t_end=None):
        """행 r(중복 없음)의 열린 만남 하나씩을 번호 칸별 합계에 더한다. t_end: 읽기 끝(그 만남이 더 이어질 수 있으면 오른쪽 끊김)."""
        c = self.c
        if not len(r):
            return
        num = np.minimum(c["nm"][r], NUM_CAP).astype(np.int64)
        lines, tl, cmd = c["cur_lines"][r], c["cur_tl"][r], c["cur_cmd"][r]
        sp, im = c["cur_sp"][r], c["cur_im"][r]
        okc = ~c["leftc"][r]
        if t_end is not None:
            okc = okc & ~((int(t_end) - c["last"][r] - 1) <= self.gap)
        wd_num = okc & ((c["last"][r] - c["start"][r]) < self.retreat) & (sp + im == 0)
        vals = {"N": np.ones(len(r)), "lines": lines, "tgtl": tl, "cmd": cmd, "hs": sp, "hi": im, "mhs": sp > 0, "mhi": im > 0,
                "wd_den": okc, "wd_num": wd_num}
        for g, mk in self._group_masks(r).items():
            if not mk.any():
                continue
            for q, v in vals.items():
                self.acc[g][q] += np.bincount(num[mk], weights=np.asarray(v, dtype=np.float64)[mk], minlength=NUM_CAP + 1)
            u, cu = np.unique(lines[mk], return_counts=True)
            self.length[g].update(dict(zip(u.tolist(), cu.tolist())))
        if self.age_seen:                                                  # 치는 쪽 방향마다 (나이 칸, 번호)에 더한다
            for d in (0, 1):
                ab = np.searchsorted(self.age_edges, c["age_hi" if d else "age_lo"][r], side="right")
                ln_d, hs_d = c["cur_ln%d" % d][r], c["cur_sp%d" % d][r]
                for q, v in (("N", ln_d > 0), ("lines", ln_d), ("hs", hs_d), ("mhs", hs_d > 0)):
                    np.add.at(self.age_acc[q], (ab, num), np.asarray(v, dtype=np.float64))
        m = c["nm"][r]
        f = r[m == 1]
        if len(f):
            for dst, src in (("first_lines", "cur_lines"), ("first_sp", "cur_sp"), ("first_im", "cur_im")):
                c[dst][f] = c[src][f]
            c["first_mhs"][f], c["first_mhi"][f] = c["cur_sp"][f] > 0, c["cur_im"][f] > 0
        lt = r[m >= 4]
        if len(lt):
            for dst, src in (("late_lines", "cur_lines"), ("late_sp", "cur_sp"), ("late_im", "cur_im")):
                c[dst][lt] += c[src][lt]
            c["late_n"][lt] += 1
            c["late_mhs"][lt] += c["cur_sp"][lt] > 0
            c["late_mhi"][lt] += c["cur_im"][lt] > 0
        c["open"][r] = False

    def _finalize_pairs(self, r):
        """행 r의 짝을 닫는다(열린 만남은 먼저 닫혀 있어야 한다): 만남 횟수 분포 · 방향 · 같은 짝 안 비교."""
        c = self.c
        if not len(r):
            return
        nm = c["nm"][r].astype(np.int64)
        pl = c["pair_lines"][r].astype(np.int64)
        for g, mk in self._group_masks(r).items():
            if not mk.any():
                continue
            u, inv = np.unique(nm[mk], return_inverse=True)
            cnt = np.bincount(inv)
            ls = np.bincount(inv, weights=pl[mk])
            for a, b, d in zip(u.tolist(), cnt.tolist(), ls.tolist()):
                self.pairs_nm[g][a] += b
                self.pairs_lines[g][a] += int(d)
        for kind in KINDS:
            a0, a1 = c["tot_" + kind + "0"][r].astype(np.int64), c["tot_" + kind + "1"][r].astype(np.int64)
            tot, mx = a0 + a1, np.maximum(a0, a1)
            sel = tot > 0
            if sel.any():
                self.direction.update(Counter(zip([kind] * int(sel.sum()), tot[sel].tolist(), mx[sel].tolist())))
        lt = nm >= 4
        if lt.any():
            cols = ("first_lines", "first_sp", "first_im", "first_mhs", "first_mhi", "late_lines", "late_sp", "late_im", "late_n",
                    "late_mhs", "late_mhi")
            block = np.stack([c[k_][r][lt].astype(np.int64) for k_ in cols], axis=1)
            self.same["all"].append(block)
            bm = c["born"][r][lt]
            if bm.any():
                self.same["born"].append(block[bm])

    def sweep(self, t, alive_ids):
        """끊긴 지 gap스텝이 넘은 만남을 닫고, 한 쪽이 죽은 짝을 닫아 비운다."""
        n, c, t = self.n, self.c, int(t)
        if not n:
            return
        closed = np.flatnonzero(c["open"][:n] & (t - c["last"][:n] - 1 > self.gap))
        self._finalize_meetings(closed)
        al = np.unique(np.asarray(alive_ids, dtype=np.int64))
        dead = np.flatnonzero(~(np.isin(self.lo[:n], al) & np.isin(self.hi[:n], al)))
        if not len(dead):
            return
        self._finalize_meetings(dead[c["open"][dead]])
        self._finalize_pairs(dead)
        self._compact(np.setdiff1d(np.arange(n), dead, assume_unique=True))

    def _compact(self, keep):
        n = self.n
        for nm in ("lo", "hi"):
            v = getattr(self, nm)
            v[:len(keep)] = v[keep]
            v[len(keep):n] = 0
        for v in self.c.values():
            v[:len(keep)] = v[keep]
            v[len(keep):n] = 0
        self.n = len(keep)
        self.index = dict(zip(((self.lo[:self.n] << KEY_SHIFT) | self.hi[:self.n]).tolist(), range(self.n)))

    def finish(self, t_end):
        """읽기 끝: 남은 열린 만남 · 짝을 모두 닫는다. t_end = 읽은 마지막 스텝."""
        n = self.n
        if not n:
            return
        r = np.flatnonzero(self.c["open"][:n])
        self._finalize_meetings(r, t_end=t_end)
        self._finalize_pairs(np.arange(n))
        self._compact(np.zeros(0, dtype=np.int64))

    # -- 요약
    def result(self, min_hits=3, seed=0):
        out = {"pairs_alive_peak": int(self.peak_pairs)}
        out["dist"] = {g: dist_summary(self.pairs_nm[g], self.pairs_lines[g], self.length[g]) for g in GROUPS}
        out["bins"] = {g: bin_summary(self.acc[g]) for g in GROUPS}
        out["friend"] = {g: friend_summary(self.acc[g]) for g in GROUPS}
        out["same_pair"] = {g: same_summary(self.same[g]) for g in ("all", "born")}
        out["direction"] = direction_summary(self.direction, min_hits, seed)
        if self.age_seen:
            out["age"] = age_summary(self.age_acc, self.age_edges)
        return out


# ---------------------------------------------------------------- 요약 함수
def _div(a, b):
    return float(a) / float(b) if b else None


def _rng_sum(arr, lo, hi):
    return float(arr[lo:hi + 1].sum())


def rates(acc, lo, hi):
    """만남 번호 lo ~ hi(20은 20 이상) 칸의 합계에서 율을 낸다."""
    s = {q: _rng_sum(acc[q], lo, hi) for q in QTY}
    r = {"meetings": int(s["N"]), "lines": int(s["lines"]), "lines_per_meeting": _div(s["lines"], s["N"]),
         "cmd_share": _div(s["cmd"], s["tgtl"]), "withdraw": _div(s["wd_num"], s["wd_den"]), "withdraw_den": int(s["wd_den"]),
         "withdraw_num": int(s["wd_num"])}
    for kind, h, mh in (("sp", "hs", "mhs"), ("im", "hi", "mhi")):
        r[kind] = {"hits": int(s[h]), "per_meeting": _div(s[mh], s["N"]), "per_line": _div(s[h], s["lines"])}
    return r


def bin_summary(acc):
    out = {name: rates(acc, lo, hi) for name, lo, hi in NUM_BINS}
    out["first5"], out["from20"] = rates(acc, 1, 5), rates(acc, 20, NUM_CAP)
    ratio = {}
    for kind in KINDS:
        a, b = out["first5"][kind], out["from20"][kind]
        ratio[kind] = {"per_meeting": _div(b["per_meeting"], a["per_meeting"]) if a["per_meeting"] and b["per_meeting"] is not None else None,
                       "per_line": _div(b["per_line"], a["per_line"]) if a["per_line"] and b["per_line"] is not None else None}
    out["from20_over_first5"] = ratio
    return out


def friend_summary(acc):
    """㉡ 친한 적 비 = (만남 번호 ≥ 4의 치기율) ÷ (번호 1의 치기율)."""
    one, late = rates(acc, 1, 1), rates(acc, 4, NUM_CAP)
    out = {"first": one, "late": late}
    for kind in KINDS:
        a, b = one[kind], late[kind]
        out[kind] = {k_: (b[k_] / a[k_] if a[k_] and b[k_] is not None else None) for k_ in ("per_meeting", "per_line")}
    return out


def dist_summary(pairs_nm, pairs_lines, length):
    n_pairs = sum(pairs_nm.values())
    out = {"pairs": int(n_pairs)}
    if not n_pairs:
        return out
    meetings = sum(k_ * v for k_, v in pairs_nm.items())
    lines = sum(pairs_lines.values())
    out["max_meetings"] = int(max(pairs_nm))
    out["meetings"], out["lines"] = int(meetings), int(lines)
    out["bins"] = {}
    for name, lo, hi in DIST_BINS:
        ks = [k_ for k_ in pairs_nm if lo <= k_ <= hi]
        out["bins"][name] = {"pairs": int(sum(pairs_nm[k_] for k_ in ks)), "meetings": int(sum(k_ * pairs_nm[k_] for k_ in ks)),
                             "lines": int(sum(pairs_lines[k_] for k_ in ks))}
    big = out["bins"]["20+"]
    out["big20"] = {"pairs": big["pairs"], "meetings": big["meetings"], "meetings_share": _div(big["meetings"], meetings),
                    "lines": big["lines"], "lines_share": _div(big["lines"], lines)}
    tot_len = sum(length.values())
    if tot_len:
        ks = sorted(length)
        cum, med = 0, ks[-1]
        for k_ in ks:
            cum += length[k_]
            if cum * 2 >= tot_len:
                med = k_
                break
        out["length"] = {"median": float(med), "mean": float(sum(k_ * v for k_, v in length.items()) / tot_len), "meetings": int(tot_len)}
    return out


def same_summary(blocks):
    """4번 이상 만난 짝만: 1번째 만남 대 4번째 이후(자발 · 충동). 열: first_lines/sp/im/mhs/mhi, late_lines/sp/im/n/mhs/mhi."""
    if not blocks:
        return {"pairs": 0}
    b = np.concatenate(blocks, axis=0).astype(np.float64)
    fl, fs, fi, fms, fmi, ll, ls, li, ln, lms, lmi = b.T
    out = {"pairs": int(len(b)), "first_lines": int(fl.sum()), "late_lines": int(ll.sum()), "late_meetings": int(ln.sum())}
    for kind, f, la, fm, lm in (("sp", fs, ls, fms, lms), ("im", fi, li, fmi, lmi)):
        e1, e2 = fl > 0, ll > 0
        both = e1 & e2
        pm1, pm4 = (f[both] / fl[both]), (la[both] / ll[both])
        out[kind] = {"first_per_line": _div(f.sum(), fl.sum()), "late_per_line": _div(la.sum(), ll.sum()),
                     "first_per_meeting": float(fm.mean()), "late_per_meeting": _div(lm.sum(), ln.sum()),
                     "pair_mean_first": float(pm1.mean()) if both.any() else None, "pair_mean_late": float(pm4.mean()) if both.any() else None,
                     "pairs_with_lines": int(both.sum()),
                     "pairs_late_lower": int((pm4 < pm1).sum()) if both.any() else 0, "pairs_late_higher": int((pm4 > pm1).sum()) if both.any() else 0}
    return out


def age_names(edges):
    """나이 칸 이름: <100 · 100~299 · … · 1500+."""
    e = list(edges)
    return [f"<{e[0]}"] + [f"{e[k_]}~{e[k_ + 1] - 1}" for k_ in range(len(e) - 1)] + [f"{e[-1]}+"]


def age_summary(age_acc, edges):
    """㉤ 나이 칸(치는 쪽의 만남 시작 때 나이) 안에서 다시 센 만남 번호별 자발 줄당 치기율 · 직접 표준화.
    age_acc[q][나이 칸][번호]: q = N(줄이 있던 방향 수) · lines · hs(자발 침) · mhs(자발 침이 있던 방향 수)."""
    names = age_names(edges)
    na = len(names)

    def cell(a, lo, hi):
        s = {q: float(age_acc[q][a, lo:hi + 1].sum()) for q in AGE_QTY}
        return {"dirs": int(s["N"]), "lines": int(s["lines"]), "hits": int(s["hs"]), "per_line": _div(s["hs"], s["lines"]),
                "per_dir": _div(s["mhs"], s["N"])}
    out = {"edges": [int(e) for e in edges], "names": names}
    out["by_age"] = {names[a]: {nm: cell(a, lo, hi) for nm, lo, hi in NUM_BINS} for a in range(na)}
    fb = {}
    for a in range(na):
        f, la = cell(a, 1, 1), cell(a, 4, NUM_CAP)
        fb[names[a]] = {"first": f["per_line"], "late": la["per_line"],
                        "ratio": (la["per_line"] / f["per_line"]) if f["per_line"] and la["per_line"] is not None else None,
                        "first_lines": f["lines"], "late_lines": la["lines"]}
    out["friend_by_age"] = fb
    first_lines = np.array([cell(a, 1, 1)["lines"] for a in range(na)], dtype=np.float64)
    w = first_lines / first_lines.sum() if first_lines.sum() > 0 else None
    out["weights"] = None if w is None else {names[a]: float(w[a]) for a in range(na)}

    def std(lo, hi):
        """번호 lo ~ hi 칸의 표준화 치기율: 줄이 0인 나이 칸은 빼고 가중을 다시 1로 맞춘다."""
        if w is None:
            return {"per_line": None, "dropped_weight": None}
        cs = [cell(a, lo, hi) for a in range(na)]
        use = np.array([c_["lines"] > 0 for c_ in cs])
        wu = float(w[use].sum())
        if wu <= 0:
            return {"per_line": None, "dropped_weight": float(w[~use].sum())}
        rate = sum(float(w[a]) * cs[a]["per_line"] for a in range(na) if use[a]) / wu
        return {"per_line": float(rate), "dropped_weight": float(w[~use].sum())}
    st_ = {"by_num": {nm: std(lo, hi) for nm, lo, hi in NUM_BINS}, "late": std(4, NUM_CAP)}
    f1, fl = st_["by_num"]["1"]["per_line"], st_["late"]["per_line"]
    st_["late_over_first"] = (fl / f1) if f1 and fl is not None else None
    raw = {}
    for key, lo, hi in (("first", 1, 1), ("late", 4, NUM_CAP)):
        lines = float(age_acc["lines"][:, lo:hi + 1].sum())
        raw[key] = _div(float(age_acc["hs"][:, lo:hi + 1].sum()), lines)
    st_["raw_late_over_first"] = (raw["late"] / raw["first"]) if raw["first"] and raw["late"] is not None else None
    st_["raw"] = raw
    # 같은 받침: 번호 1 · 번호 ≥ 4 줄이 둘 다 AGE_MIN_LINES 이상인 나이 칸만으로 다시 표준화한다(줄 몇십 개짜리 칸이 큰 가중을 받아 비를 흔드는 것을 막는다)
    fc, lc = [cell(a, 1, 1) for a in range(na)], [cell(a, 4, NUM_CAP) for a in range(na)]
    ok = [a for a in range(na) if fc[a]["lines"] >= AGE_MIN_LINES and lc[a]["lines"] >= AGE_MIN_LINES]
    wc = sum(fc[a]["lines"] for a in ok)
    com = {"min_lines": AGE_MIN_LINES, "ages": [names[a] for a in ok], "first": None, "late": None, "late_over_first": None,
           "weight_share": _div(wc, float(first_lines.sum()))}
    if wc > 0:
        com["first"] = sum(fc[a]["lines"] * fc[a]["per_line"] for a in ok) / wc
        com["late"] = sum(fc[a]["lines"] * lc[a]["per_line"] for a in ok) / wc
        com["late_over_first"] = (com["late"] / com["first"]) if com["first"] else None
    st_["common"] = com
    out["standardized"] = st_
    out["age_line_share"] = {}
    for nm, lo, hi in NUM_BINS:
        ls = np.array([cell(a, lo, hi)["lines"] for a in range(na)], dtype=np.float64)
        out["age_line_share"][nm] = {names[a]: (float(ls[a] / ls.sum()) if ls.sum() > 0 else None) for a in range(na)}
    return out


def _coin_expect(n):
    """침 n번의 방향을 동전으로 정했을 때 많이 친 쪽의 몫(max ÷ n)의 기대값(정확한 이항)."""
    p = [math.comb(n, k_) / (1 << n) for k_ in range(n + 1)]
    return sum(p[k_] * max(k_, n - k_) / n for k_ in range(n + 1))


def direction_summary(cnt, min_hits, seed):
    """㉣ 침 ≥ min_hits인 짝의 방향 쏠림. cnt: (종류, 침 수, 많이 친 쪽 침 수) → 짝 수."""
    rng = np.random.default_rng(seed)
    out = {"min_hits": int(min_hits)}
    for kind in KINDS:
        items = [(n, mx, v) for (kd, n, mx), v in cnt.items() if kd == kind and n >= min_hits]
        pairs = sum(v for _, _, v in items)
        if not pairs:
            out[kind] = {"pairs": 0}
            continue
        obs = sum(mx / n * v for n, mx, v in items) / pairs
        exp = sum(_coin_expect(n) * v for n, _, v in items) / pairs
        one = sum(v for n, mx, v in items if mx == n)
        sim = 0.0
        for n, _, v in items:
            x_ = rng.binomial(n, 0.5, v)
            sim += float(np.maximum(x_, n - x_).sum()) / n
        sim /= pairs
        exp_one = sum(2.0 * 0.5 ** n * v for n, _, v in items) / pairs
        out[kind] = {"pairs": int(pairs), "hits": int(sum(n * v for n, _, v in items)), "share_mean": float(obs), "coin_expected": float(exp),
                     "coin_simulated": float(sim), "one_sided": _div(one, pairs), "one_sided_expected": float(exp_one)}
    return out


# ---------------------------------------------------------------- 세계 읽기
def watch(world, steps, gap=20, retreat=5, min_hits=3, seed=0, sweep_every=250, age_edges=AGE_EDGES, zero_cols=()):
    from kkumteul import stages as st
    cfg = world.cfg
    if not cfg.conflict_enabled:
        raise ValueError("공격(conflict_enabled)이 꺼진 세계다 — 칠 일이 없다")
    if cfg.passive:
        raise ValueError("대조 실행(passive)은 죽음 · 출생이 따로 정해져 읽지 않는다")
    if not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    steps = int(steps)
    n_slots = len(s.alive)
    t0 = int(world.step_no)
    tr = MeetTracker(gap, retreat, t0, s.ids[s.alive].tolist(), age_edges=age_edges)
    box = []
    orig = sw._install(st, box)
    pops, bad, seen, rows_all, imp_cmd, asleep_hits = [], 0, 0, 0, 0, 0
    max_err = 0.0
    try:
        for _ in range(steps):
            t = int(world.step_no)
            if len(zero_cols):
                world.s.b2g[:, list(zero_cols)] = 0.0    # --zero-gene: 스텝마다 다시 누른다(새끼가 변이로 0에서 벗어나지 않게)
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
            rows_all += int(awake.sum())
            i, j = touch_pairs(sn["x"], sn["y"], alive & (sn["energy"] > 0.0), P["W"], P["H"], P["reach2"])
            ha, hv, himp = rp["hit_att"], rp["hit_vic"], rp["hit_imp"]
            if len(ha):
                imp_cmd += int((himp & (sn["act"][ha] > 0.0)).sum())
                asleep_hits += int((~awake[ha]).sum())
            if len(i):
                att = np.unique(np.concatenate([i[awake[i]], j[awake[j]]]))
                tgt = np.full(n_slots, -1, dtype=np.int64)
                if len(att):
                    tgt[att] = cw.touch_target(sn["x"], sn["y"], sn["energy"], alive, att, P["W"], P["H"], P["reach2"])
                li, lj = awake[i], awake[j]
                ti, tj = li & (tgt[i] == j), lj & (tgt[j] == i)
                ci, cj = ti & (sn["act"][i] > 0.0), tj & (sn["act"][j] > 0.0)
                ag = sn.get("age")                       # 나이를 못 읽는 옛 코드면 None — 나이 표만 건너뛴다
                tr.update(t, ids[i], ids[j], li, lj, ti, tj, ci, cj, cw.kin_pair(sn["parent"], ids, i, j), ids[ha], ids[hv], himp,
                          age_i=None if ag is None else ag[i], age_j=None if ag is None else ag[j])
            else:
                ag = sn.get("age")
                tr.update(t, [], [], [], [], [], [], [], [], [], ids[ha], ids[hv], himp,
                          age_i=None if ag is None else [], age_j=None if ag is None else [])
            if (t - t0) % sweep_every == sweep_every - 1:
                tr.sweep(t, ids[alive])
    finally:
        st.attack = orig
    end_t = int(world.step_no) - 1
    base = {"steps": steps, "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)) if pops else 0.0, "rows": rows_all}
    if not pops:
        return {**base, "note": "읽은 스텝이 없다"}
    tr.finish(end_t)
    res = {**base, "params": {"gap": int(gap), "retreat": int(retreat), "min_hits": int(min_hits)}}
    res["replay"] = {"steps": seen, "bad_steps": bad, "max_energy_err": max_err}
    res["touch"] = {"pair_steps": tr.pair_steps, "line_steps": tr.line_steps, "hits_sp": tr.hit_total["sp"], "hits_imp": tr.hit_total["im"],
                    "hit_untouched": tr.hit_orphan, "imp_hits_with_cmd": imp_cmd, "hits_by_sleeper": asleep_hits}
    res.update(tr.result(min_hits, seed))
    res["caveats"] = _caveats(res)
    return res


def _caveats(res):
    r, tc, pm = res["replay"], res["touch"], res["params"]
    c = [f"침은 stealwatch의 공격 단계 다시 셈이 낸 것이고 엔진 상태와 스텝마다 대조했다: 어긋난 스텝 {r['bad_steps']}/{r['steps']} (0이어야 한다). "
         f"침이 닿음 집합 밖에서 나온 수 {tc['hit_untouched']} (0이면 이 도구의 닿음 식이 엔진의 치기 거리와 같음)."]
    c.append("닿음 = 공격 단계 직전 상태에서 둘 다 살아 있고 에너지 > 0이며 거리² < reach2(엔진 식). 닿은 짝 전부를 센다. 깨어 있지 않은(자는) 개체는 줄이 안 생기지만 "
             f"닿음 · 만남에는 든다(자는 개체가 친 침 {tc['hits_by_sleeper']}번은 줄 없이 침만 센다 — 줄당 치기율이 그만큼 부풀 수 있다).")
    c.append("자발 · 충동 분류는 stealwatch의 hit_imp(충동 구간 개체의 침 = 충동). 충동 구간이어도 치기 명령이 이미 > 0이던 침 "
             f"{tc['imp_hits_with_cmd']}번은 충동 쪽에 든다. 명령 몫 = 닿는 대상(ctxwatch.touch_target)이 상대인 줄 가운데 명령 > 0인 몫(자발 · 충동을 가르지 않은 줄 단위 값).")
    c.append("'처음 만남'은 창 안의 처음이다(창 앞의 만남은 모른다) — 오래 알던 짝이 1번으로 센다. 그래서 창 안에서 태어난 개체가 낀 짝(group born)만의 표를 같이 냈다: "
             "그 개체는 창 앞에 없었으므로 1번째가 참 1번째다. 단 born 짝은 어린 개체 위주라 어른과 같은 조건이 아니다.")
    c.append(f"만남 = 끊긴 스텝 ≤ gap({pm['gap']})이면 이어진 한 덩어리. 한 쪽이 죽으면 그 짝의 만남은 거기서 끝난다. 창 끝에 열린 만남은 마지막 닿은 스텝이 "
             "끊긴 지 gap이 안 됐으면 더 이어질 수 있어 물러남 분모에서 뺀다. 만남 횟수 분포의 큰 횟수는 창 길이 · 개체 수명에 막혀 잘린다(오른쪽 끊김).")
    c.append(f"물러남 = 시작 뒤 {pm['retreat']}스텝 안에 닿음이 끊기고(마지막 닿은 스텝 − 시작 < retreat) 침이 없던 만남. 닿음이 끊긴 이유가 '내가 물러남'인지 '상대가 도망"
             "(또는 흩어짐)'인지는 가르지 않는다 — 걸어 다니다 스치는 만남도 모두 든다. 물러남이 '치지 않기로 함'인 근거는 이 도구에 없다.")
    c.append("같은 짝 안 비교(friend 칸의 same_pair)는 4번 이상 만난 짝만 골라 1번째 대 4번째 이후를 견주므로, 오래 만나는 짝이 본디 덜 치는 짝이라는 고름은 걸러진다. "
             "하지만 같은 짝도 1번째 만남 때는 둘 다 더 어리거나 굶주렸을 수 있다 — "
             + ("에너지 · 위치는 안 가른다(나이는 ㉤ 표에서 치는 쪽 나이 칸으로 따로 갈랐다). " if "age" in res else "나이 · 에너지 · 위치는 안 가른다. ")
             + "치기율은 설명 변수 없이 센 몫이다.")
    if "age" in res:
        c.append("㉤ 나이는 만남 시작 때 치는 쪽(방향별)의 나이이고, 칸은 --age-bins다. 나이 칸 안에서도 에너지 · 위치 · 붐빔은 여전히 안 가른다. 만남이 길어 한 만남 안에서 "
                 "나이가 칸을 넘는 것은 시작 때 칸으로 센다. 표준화는 번호 1 만남의 줄의 나이 구성을 가중으로 쓴 직접 표준화다(그 번호 칸에 줄이 0인 나이 칸은 빼고 가중을 "
                 "다시 맞췄고 뺀 몫을 dropped_weight로 낸다). 줄이 적은 나이 칸이 큰 가중을 받으면 그 비가 흔들리므로, 번호 1 · 번호 ≥ 4 줄이 둘 다 넉넉한 나이 칸만 쓴 같은 받침 표준화(common)를 먼저 읽는다. 자발 침만 센다(충동은 뺀다). 자는 개체의 침은 줄 없이 침만 세는 점이 여기도 같다.")
    c.append("방향 쏠림의 기대값은 침 수를 그대로 두고 방향만 동전으로 정한 정확한 이항 기대값이다(coin_simulated는 같은 분포를 --seed로 모의한 확인값). "
             "침 수가 작은 짝에서는 기대값 자체가 1에 가깝다 — 같은 침 수끼리의 차이로 읽는다.")
    c.append("방향의 침 수는 짝이 살아 있는 동안의 모든 침(만남 번호 무관)이다. 한 스텝에 닿은 짝은 줄이 둘까지이고, 줄당 치기율의 분모 줄은 '깨어 있는 A가 B와 닿은 스텝'이다.")
    return c


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "  -  " if v is None else f"{v:.{d}f}"


def table(res) -> str:
    if "note" in res:
        return f"{res['note']} (steps={res['steps']})"
    L = []
    pm, r, tc = res["params"], res["replay"], res["touch"]
    L.append(f"스텝 {res['steps']} (끝 {res['end_step']}) · 평균 개체 {res['pop_mean']:.0f} · gap {pm['gap']} · 물러남 {pm['retreat']}스텝 · 방향 min-hits {pm['min_hits']}")
    L.append(f"[검증] 어긋난 스텝 {r['bad_steps']}/{r['steps']} · 닿음 밖 침 {tc['hit_untouched']} · 침 자발 {tc['hits_sp']} 충동 {tc['hits_imp']} "
             f"(충동 중 명령>0 {tc['imp_hits_with_cmd']}) · 닿은 짝-스텝 {tc['pair_steps']} · 줄 {tc['line_steps']} · 살아 있는 짝 최대 {res['pairs_alive_peak']}")
    d = res["dist"]
    L.append("\n[0 만남 횟수 분포] 짝 수 (한 쪽이 죽거나 읽기 끝까지 센 횟수)")
    L.append(f"  {'무리':8s}" + "".join(f"{nm:>9s}" for nm, _, _ in DIST_BINS) + f"{'최다':>7s}{'20+ 만남몫':>11s}{'20+ 줄몫':>9s}{'길이 중앙':>9s}{'평균':>7s}")
    for g, nm in (("all", "전부"), ("kin", "친척 짝"), ("nonkin", "아닌 짝"), ("born", "참 처음")):
        x = d[g]
        if not x["pairs"]:
            L.append(f"  {nm:8s}  짝 0")
            continue
        ln = x.get("length", {})
        L.append(f"  {nm:8s}" + "".join(f"{x['bins'][b]['pairs']:9d}" for b, _, _ in DIST_BINS) + f"{x['max_meetings']:7d}"
                 f"{_f(x['big20']['meetings_share'], 3):>11s}{_f(x['big20']['lines_share'], 3):>9s}{_f(ln.get('median'), 1):>9s}{_f(ln.get('mean'), 1):>7s}")
    for g, title in (("all", "㉠ ㉢ 만남 번호 칸별(전부)"), ("born", "㉠ ㉢ 참 처음 만남 — 창 안에서 태어난 개체가 낀 짝만")):
        b = res["bins"][g]
        L.append(f"\n[{title}]  만남당 = 침이 한 번이라도 있던 만남의 몫 · 줄당 = 침 ÷ 줄")
        L.append(f"  {'번호':6s}{'만남':>8s}{'줄/만남':>8s}{'자발 만남당':>11s}{'줄당':>7s}{'충동 만남당':>11s}{'줄당':>7s}{'명령몫':>7s}{'물러남':>7s}{'(분모)':>8s}")
        for nm, _, _ in NUM_BINS:
            x = b[nm]
            L.append(f"  {nm:6s}{x['meetings']:8d}{_f(x['lines_per_meeting'], 1):>8s}{_f(x['sp']['per_meeting']):>11s}{_f(x['sp']['per_line'], 4):>7s}"
                     f"{_f(x['im']['per_meeting']):>11s}{_f(x['im']['per_line'], 4):>7s}{_f(x['cmd_share']):>7s}{_f(x['withdraw']):>7s}{x['withdraw_den']:8d}")
        rt = b["from20_over_first5"]
        L.append(f"  20+ ÷ (1~5): 자발 만남당 {_f(rt['sp']['per_meeting'], 2)} 줄당 {_f(rt['sp']['per_line'], 2)} · 충동 만남당 {_f(rt['im']['per_meeting'], 2)} 줄당 {_f(rt['im']['per_line'], 2)}")
    L.append("\n[㉡ 친한 적 비] (번호 ≥ 4) ÷ (번호 1)  — 1보다 작으면 거듭 만난 상대를 덜 침")
    for g, nm in (("all", "전부"), ("born", "참 처음")):
        f = res["friend"][g]
        L.append(f"  {nm:8s}자발 만남당 {_f(f['sp']['per_meeting'], 2)} 줄당 {_f(f['sp']['per_line'], 2)} · 충동 만남당 {_f(f['im']['per_meeting'], 2)} 줄당 {_f(f['im']['per_line'], 2)}"
                 f" (번호≥4 만남 {f['late']['meetings']} · 번호1 {f['first']['meetings']})")
    for g, nm in (("all", "전부"), ("born", "참 처음")):
        x = res["same_pair"][g]
        if not x["pairs"]:
            L.append(f"  같은 짝 안({nm}): 4번 이상 만난 짝 0")
            continue
        s_ = x["sp"]
        L.append(f"  같은 짝 안({nm}): 4번+ 만난 짝 {x['pairs']} · 자발 줄당 1번째 {_f(s_['first_per_line'], 4)} → 4번째+ {_f(s_['late_per_line'], 4)} · 만남당 {_f(s_['first_per_meeting'])} → {_f(s_['late_per_meeting'])}"
                 f" · 짝별 낮아짐 {s_['pairs_late_lower']} 높아짐 {s_['pairs_late_higher']} · 충동 줄당 {_f(x['im']['first_per_line'], 4)} → {_f(x['im']['late_per_line'], 4)}")
    dr = res["direction"]
    L.append(f"\n[㉣ 짝별 치기 방향 쏠림] 침 ≥ {dr['min_hits']}인 짝: 많이 친 쪽의 몫 평균 — 관측 · 동전 기대 · 모의 / 한쪽만 친 짝 관측 · 기대")
    for kind in KINDS:
        x = dr[kind]
        if not x.get("pairs"):
            L.append(f"  {KIND_TEXT[kind]}: 짝 0")
            continue
        L.append(f"  {KIND_TEXT[kind]}: 짝 {x['pairs']} (침 {x['hits']}) · {_f(x['share_mean'], 3)} · {_f(x['coin_expected'], 3)} · {_f(x['coin_simulated'], 3)} / {_f(x['one_sided'], 3)} · {_f(x['one_sided_expected'], 3)}")
    if "age" in res:
        L.extend(_age_table(res["age"]))
    return "\n".join(L)


def _age_table(ag):
    names = ag["names"]
    L = ["\n[㉤ 나이 칸 안에서 — 치는 쪽의 만남 시작 때 나이]  자발 줄당 치기율 (줄 수) · 번호 칸 = 만남 번호 · 오른쪽 = 그 나이 칸의 친한 적 비(번호 ≥ 4 ÷ 번호 1)"]
    L.append(f"  {'나이':10s}" + "".join(f"{nm:>14s}" for nm, _, _ in NUM_BINS) + f"{'친한 적 비':>12s}")
    for a in names:
        row = ag["by_age"][a]
        if not sum(row[nm]["lines"] for nm, _, _ in NUM_BINS):
            continue
        L.append(f"  {a:10s}" + "".join(f"{_f(row[nm]['per_line'], 4)} ({row[nm]['lines']})".rjust(14) for nm, _, _ in NUM_BINS)
                 + f"{_f(ag['friend_by_age'][a]['ratio'], 2):>12s}")
    sd = ag["standardized"]
    L.append(f"  {'표준화':8s}" + "".join(f"{_f(sd['by_num'][nm]['per_line'], 4):>14s}" for nm, _, _ in NUM_BINS)
             + f"{_f(sd['late_over_first'], 2):>12s}   (번호≥4 표준화 {_f(sd['late']['per_line'], 4)} · 가공 안 한 비 {_f(sd['raw_late_over_first'], 2)}"
             + f" · 뺀 가중 {_f(sd['late']['dropped_weight'], 3)})")
    cm = sd["common"]
    L.append(f"  같은 받침 표준화(번호 1 · 번호≥4 줄이 둘 다 {cm['min_lines']} 이상인 나이 칸 {' · '.join(cm['ages']) or '없음'} — 번호 1 줄의 {_f(cm['weight_share'], 2)}): "
             f"1번째 {_f(cm['first'], 4)} → 4번째+ {_f(cm['late'], 4)} · 비 {_f(cm['late_over_first'], 2)}")
    L.append("  줄의 나이 분포(번호 칸별 몫): " + " ".join(f"{a}" for a in names))
    for nm, _, _ in NUM_BINS:
        L.append(f"    {nm:6s}" + "".join(f"{_f(ag['age_line_share'][nm][a], 3):>10s}" for a in names))
    return L


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=20000)
    ap.add_argument("--gap", type=int, default=20)
    ap.add_argument("--retreat", type=int, default=5)
    ap.add_argument("--min-hits", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--age-bins", default=",".join(str(e) for e in AGE_EDGES), help="㉤ 나이 칸 경계(쉼표로 구분, 오름차순)")
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--zero-gene", nargs="*", default=[], help="읽는 동안 0으로 누를 유전자 칸 블록이름:칸 (witnesswatch와 같다 — 유전자의 처음 값인 설정은 --set으로 안 꺼진다)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    try:
        edges = tuple(int(x_) for x_ in a.age_bins.split(",") if x_.strip())
    except ValueError:
        raise SystemExit(f"--age-bins는 쉼표로 구분한 정수여야 한다: {a.age_bins}")
    if not edges or list(edges) != sorted(set(edges)):
        raise SystemExit(f"--age-bins는 겹치지 않는 오름차순이어야 한다: {a.age_bins}")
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
    zero_cols = ()
    if a.zero_gene:
        import witnesswatch as ww    # 여기서만 쓴다(witnesswatch가 이 모듈을 가져다 쓰므로 머리에서 가져오면 돈다)
        zero_cols = ww.gene_cols(world.cfg, a.zero_gene)
    res = watch(world, a.steps, a.gap, a.retreat, a.min_hits, a.seed, age_edges=edges, zero_cols=zero_cols)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "zero_gene": list(a.zero_gene), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 (체크포인트 열기 제외)")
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
