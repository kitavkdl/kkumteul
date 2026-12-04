"""치기에 판돈을 건 판 읽기 도구 — ㉠ 치는 쪽이 이득을 보는가(개체별 장부) · ㉡ 맞선 피해자를 덜 치는가(짝별).

체크포인트를 열어 N스텝 더 돌리며 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(계수기 norm_measure만 켠다 — ctxwatch와 같다).

    python scripts/stealwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 5000] [--code <코드 사본 폴더>] [--set 이름=값 ...]
                                 [--out 결과.json] [--min-rows 200] [--back 20] [--after 500] [--min-touch 3] [--top 0.03]
                                 [--seed 0] [--perm 200] [--lookback 50] [--narrow 100]

--code: 그 체크포인트를 만든 코드 사본(안에 kkumteul/ 이 있는 폴더). 안 주면 이 스크립트가 든 레포의 코드로 읽는다.
--set:  읽은 뒤 덮어쓸 설정.

어떻게 센다 — 공격 단계를 그대로 다시 셈한다
  엔진의 공격(stages.attack)은 개체를 한 칸씩 차례로 돌며 에너지를 바로 옮긴다(차례는 스텝마다 정한 시작 칸부터, 맞은 쪽 에너지는
  차례 사이에 줄어든다). 스텝 앞뒤 상태만으로는 누가 누구에게 얼마를 얻었는지 못 가른다(맞은 쪽 hitby_*에는 마지막 한 마리만
  남고, 노획물 털이·맞은 쪽 에너지 상한 때문에 쳐서 얻은 몫도 차례에 따라 달라진다). 그래서 이 도구는 공격 단계 호출만 한 겹
  감싸 "단계 들어가기 직전 상태"와 "나온 직후 상태"를 복사해 두고(세계 상태는 안 건드린다), 같은 식을 파이썬으로 다시 돌려
  개체별 값을 낸다. 다시 돌린 결과는 스텝마다 엔진이 남긴 상태(모든 개체의 에너지 · 맞은 양 hit_amt · 마지막으로 친 개체
  hitby_*)와 대조해 어긋난 스텝 수를 json "replay"에 남긴다(0이어야 한다).
  다시 셈하는 식(엔진과 같음): 깨어 있고 에너지 > 0인 개체의 출력 a(충동 구간이면 max(a, 1)) > 0이면 값 attack_cost × a를 치르고(빗나가도
  든다) 닿는 이웃 가운데 에너지 > 0인 것 중 가장 가까운 것(norm이 켜졌고 자발이면 표시된 이웃이 있을 때 그쪽)을 쳐서
  min(attack_damage × a, 그쪽 에너지)만큼 깎고 attack_gain 몫을 얻는다. 노획물 털이가 켜져 있으면 맞은 쪽의 노획물이 통째로 친 쪽에게
  간다(맞아 잃은 것에 들고, 얻은 것에도 든다). 지원하지 않는 설정(norm_mode=full의 벌 · 연합 할인 · 맞공격 추가 손실 · 벌주기 막기)이
  켜져 있으면 멈춘다.

㉠ 개체별 장부 — 창 안에 본 개체(id)마다
  rows(깨어 있는 줄) · cmd(치기 명령 줄: 뇌 출력 s.act[:, ACT_ATTACK] > 0) · imp(충동으로 강제된 줄) · 치기 몫 = cmd ÷ rows
  gain_hit(쳐서 얻은 attack_gain 몫) · gain_loot(털어 온 노획물) · cost(attack_cost × a — 빗나가도) · loss(맞아 잃은 에너지 — 노획물 털림 포함)
  순 = gain_hit + gain_loot − cost − loss · eaten(먹어서 얻은 양: s.eaten의 증가분) · kids(창 안에 낳은 새끼 — 자연 출생만)
  died(창 안에 죽음) · killed(맞아 죽음 = 엔진의 DEATH_KILLED: 공격을 맞은 스텝에 에너지가 바닥나 죽음)
  rows ≥ --min-rows인 개체를 치기 몫으로 줄 세워 위 --top 대 나머지, 그리고 사다리 칸(치기 0 / 0 초과 ~ 90분위 / 90 ~ 97분위 / 위 3%)별로
  개체 수 · 치기 몫 평균 · 1,000줄당 얻음 · 값 · 잃음 · 순 · 먹음 · 새끼 · 죽음 몫 · 죽은 것 가운데 맞아 죽은 몫을 낸다. 치기 몫과
  [순 ÷ rows · 새끼 ÷ rows]의 스피어만 상관(전체 · 치는 개체만).

㉡ 짝별 — 일화 = A가 B를 실제로 친 침 가운데 그 앞 --lookback스텝 안에 A → B 침이 없던 것(읽기 첫 --lookback스텝에 시작한 일화는 뺀다)
  되받아친 짝: 시작 t 뒤 --back스텝 안(t+1 ~ t+back)에 B가 A를 실제로 침 / 아니면 안 받아친 짝
  결과: (t+back, t+after] 동안 A · B가 둘 다 살아 있고 A의 닿는 대상(치면 맞을 개체 — ctxwatch의 touch_target과 같은 식)이 B인 줄 가운데
  A의 치기 명령 > 0인 몫. 짝별로 구해 짝 평균(닿은 줄 ≥ --min-touch인 짝만)과 줄을 다 합친 몫. 덧붙여: 다시 닿기(한 줄이라도) · A가 B를 실제로 다시 친
  몫 · B가 그 창 안에 죽은 몫. 싸움의 이어짐과 가르려고 결과 창을 (t+--narrow, t+after]로 좁힌 꼴도 같이 낸다. t+after가 읽기 끝을 넘는 일화는 뺀다.
  되받아친 − 안 받아친 차이에는 A마다 꼬리표를 섞은 대조(z · p, ctxwatch의 perm_diff 꼴)를 붙인다: 같은 A의 일화끼리 되받아침 꼬리표를
  섞으므로 A의 치기 성향은 걸러진다.

메모리: 줄을 쌓지 않는다 — 개체별 누적(개체 수 + 읽는 동안 태어난 수) · 일화 목록(일화당 수십 바이트) · 한 스텝의 복사본뿐이다.
"""
import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
import ctxwatch as cw  # noqa: E402
import hitwatch as hw  # noqa: E402

LADDER = {0: "zero", 1: "low", 2: "p90_97", 3: "top"}
LADDER_TEXT = {"zero": "치기 0", "low": "0 초과~90분위", "p90_97": "90~97분위", "top": "위 3%"}


# ---------------------------------------------------------------- 공격 단계를 다시 셈
def replay_attack(sn: dict) -> dict:
    """공격 단계(stages.attack)를 파이썬으로 다시 돈다. sn의 열(모두 칸 번호로 색인한 배열):
    alive, energy, x, y, act(치기 출력), imp(충동 구간 bool), mark_t, loot, loot_t, start(차례 시작 칸), step, P(설정 묶음).
    P: W, H, reach2, dmg, gain, cost, on(norm 켜짐), aim_marked, mark_take, sym, tau, loot_n.
    돌려주는 것: 차례를 치른 개체(turn_*) · 맞힌 일(hit_*: 친 칸 · 맞은 칸 · 깎은 양 · 얻은 양 · 털어 온 노획물 · 가장 가까이 닿았던 칸) · 끝 에너지."""
    P = sn["P"]
    alive, step = sn["alive"], int(sn["step"])
    n = len(alive)
    a = np.where(sn["imp"] & (sn["act"] < 1.0), 1.0, sn["act"].astype(np.float64))
    en0 = sn["energy"]
    en = en0.astype(np.float64).copy()
    loot = sn["loot"].astype(np.float64).copy()
    lt = sn["loot_t"].astype(np.int64).copy()
    mk = sn["mark_t"].astype(np.int64).copy()
    imp = sn["imp"]
    frc = sn.get("frc")                     # 힘 곱 hm_frc(친 개체 것) — 엔진 stages.attack: dmg = attack_damage × a × hm_frc[i]
    cand = np.flatnonzero(alive & (a > 0.0) & (en0 > 0.0))
    out = {"turn_slot": [], "turn_a": [], "turn_cost": [], "turn_imp": [], "hit_att": [], "hit_vic": [], "hit_dmg": [], "hit_got": [],
           "hit_rob": [], "hit_nb": [], "hit_imp": []}
    if len(cand):
        order = cand[np.argsort((cand - int(sn["start"])) % n, kind="stable")]
        # 엔진의 이웃 훑기는 격자(a_items)만 본다. 안긴 아기(hum_carry_infant · hm_by != 0)는 충돌 격자에서 빠져 있어 공격에도 안 보인다
        ig = sn.get("in_grid")
        al = np.flatnonzero(alive & (en0 > 0.0) & (True if ig is None else ig))
        dx = hw.wdiff(sn["x"][al][None, :] - sn["x"][cand][:, None], P["W"])
        dy = hw.wdiff(sn["y"][al][None, :] - sn["y"][cand][:, None], P["H"])
        d2 = dx * dx + dy * dy
        ok = (d2 < P["reach2"]) & (al[None, :] != cand[:, None])
        nbrs = {}
        for r, i in enumerate(cand):
            m = np.flatnonzero(ok[r])
            nbrs[int(i)] = al[m[np.argsort(d2[r, m], kind="stable")]].tolist()
        on, tau, loot_n = P["on"], P["tau"], P["loot_n"]
        for i in order.tolist():
            if en[i] <= 0.0:
                continue
            ai = float(a[i])
            cost = P["cost"] * ai
            en[i] -= cost
            out["turn_slot"].append(i), out["turn_a"].append(ai), out["turn_cost"].append(cost), out["turn_imp"].append(bool(imp[i]))
            nb = nm = -1
            for j in nbrs[i]:
                if en[j] <= 0.0:
                    continue
                if nb < 0:
                    nb = j
                if nm < 0 and on and mk[j] >= 0 and step - mk[j] <= tau:
                    nm = j
                if nb >= 0 and (nm >= 0 or not on):
                    break
            best = nb
            if on and not imp[i] and P["aim_marked"] and nm >= 0:
                best = nm
            if best < 0:
                continue
            marked_t = bool(on and mk[best] >= 0 and step - mk[best] <= tau)
            dmg = P["dmg"] * ai * (1.0 if frc is None else float(frc[i]))
            if dmg > en[best]:
                dmg = en[best]
            got = dmg * P["gain"]
            en[best] -= dmg
            en[i] += got
            rob = 0.0
            if loot_n > 0:
                if loot[best] > 0.0 and step - lt[best] < loot_n:
                    rob = float(loot[best])
                    if rob > en[best]:
                        rob = float(en[best])
                    if rob > 0.0:
                        en[best] -= rob
                        en[i] += rob
                    else:
                        rob = 0.0
                loot[best] = 0.0
                lt[best] = -1
                if loot[i] <= 0.0 or step - lt[i] >= loot_n:
                    loot[i] = 0.0
                    lt[i] = step
                loot[i] += got + rob
            if P["mark_take"] and not (P["sym"] and marked_t and not imp[i]):
                mk[i] = step
            out["hit_att"].append(i), out["hit_vic"].append(best), out["hit_dmg"].append(dmg), out["hit_got"].append(got)
            out["hit_rob"].append(rob), out["hit_nb"].append(nb), out["hit_imp"].append(bool(imp[i]))
    res = {k_: np.array(v, dtype=np.int64 if k_ in ("turn_slot", "hit_att", "hit_vic", "hit_nb") else
                        (bool if k_ in ("turn_imp", "hit_imp") else np.float64)) for k_, v in out.items()}
    res["energy_end"] = en
    return res


def check_replay(sn: dict, rp: dict, tol: float = 1e-7) -> dict:
    """다시 셈한 결과를 엔진이 남긴 상태와 견준다: 끝 에너지(모든 개체) · 맞은 양 hit_amt · 마지막으로 친 개체 hitby_*."""
    en_err = float(np.abs(rp["energy_end"] - sn["post_energy"])[sn["alive"]].max(initial=0.0))
    loss = np.zeros(len(sn["alive"]))
    np.add.at(loss, rp["hit_vic"], rp["hit_dmg"] + rp["hit_rob"])
    got = np.where(sn["hit_t"] == sn["step"], sn["hit_amt"], 0.0)
    amt_err = float(np.abs(loss - got)[sn["alive"]].max(initial=0.0))
    hb_bad = 0
    if sn.get("hitby_id") is not None and len(rp["hit_vic"]):
        last = {}
        for att, vic in zip(rp["hit_att"].tolist(), rp["hit_vic"].tolist()):
            last[vic] = att                     # 차례 순서로 돌았으니 마지막이 남는다
        for vic, att in last.items():
            if not (sn["hitby_id"][vic] == sn["ids"][att] and sn["hitby_t"][vic] == sn["step"] and sn["hitby_own"][vic] == sn["ids"][vic]):
                hb_bad += 1
    return {"ok": bool(en_err <= tol * (1.0 + float(np.abs(sn["post_energy"]).max(initial=0.0))) and amt_err <= tol * 100 and hb_bad == 0),
            "energy_err": en_err, "amt_err": amt_err, "hitby_bad": hb_bad}


# ---------------------------------------------------------------- 개체별 장부
class Ledger:
    """개체(compact 번호)마다 누적. 칸이 다른 개체로 바뀌어도 id마다 따로 쌓는다."""
    INT = ("rows", "cmd", "imp", "turns", "hits", "hit_recv", "kids", "alive_steps", "died", "killed")
    FLT = ("gain_hit", "gain_loot", "cost", "loss", "eaten")

    def __init__(self, cap=2048):
        self.n, self.cap = 0, cap
        self.id = np.full(cap, -1, dtype=np.int64)
        self.col = {k_: np.zeros(cap, dtype=np.int64) for k_ in self.INT}
        self.col.update({k_: np.zeros(cap, dtype=np.float64) for k_ in self.FLT})

    def new(self, ident: int) -> int:
        if self.n == self.cap:
            self.cap *= 2
            self.id = np.concatenate([self.id, np.full(self.n, -1, dtype=np.int64)])
            for k_, v in self.col.items():
                self.col[k_] = np.concatenate([v, np.zeros(self.n, dtype=v.dtype)])
        self.id[self.n] = ident
        self.n += 1
        return self.n - 1

    def __getitem__(self, k_):
        return self.col[k_]

    def view(self, k_):
        return self.col[k_][:self.n]


def _rank(x):
    """평균 순위(동률은 평균)."""
    u, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    cs = np.cumsum(cnt)
    return ((cs - (cnt - 1) / 2.0))[inv]


def spearman(x, y):
    if len(x) < 3:
        return None
    rx, ry = _rank(np.asarray(x, dtype=np.float64)), _rank(np.asarray(y, dtype=np.float64))
    if rx.std() == 0 or ry.std() == 0:
        return None
    return float(np.corrcoef(rx, ry)[0, 1])


def ladder_bins(share, top=0.03, upper=0.90):
    """치기 몫 → 사다리 칸 번호(0 치기 0 / 1 0 초과~90분위 / 2 90~97분위 / 3 위 top). 순위는 몫 오름차순(동률은 입력 순서)."""
    N = len(share)
    rank = np.empty(N, dtype=np.int64)
    rank[np.argsort(share, kind="stable")] = np.arange(N)
    k_top = int(math.ceil(top * N))
    pos = share > 0
    code = np.where(pos, 1, 0)
    code[pos & (rank >= int(math.floor(upper * N))) & (rank < N - k_top)] = 2
    code[pos & (rank >= N - k_top)] = 3
    return code


def group_stats(L: Ledger, idx) -> dict:
    n = int(len(idx))
    if n == 0:
        return {"n": 0}
    rows = float(L.view("rows")[idx].sum())
    k_ = 1000.0 / rows
    cmd = L.view("cmd")[idx]
    r = L.view("rows")[idx]
    gh, gl = float(L.view("gain_hit")[idx].sum()), float(L.view("gain_loot")[idx].sum())
    cost, loss, eaten = float(L.view("cost")[idx].sum()), float(L.view("loss")[idx].sum()), float(L.view("eaten")[idx].sum())
    died, killed = int(L.view("died")[idx].sum()), int(L.view("killed")[idx].sum())
    net = gh + gl - cost - loss
    return {"n": n, "rows": int(rows), "share_mean": float((cmd / np.maximum(r, 1)).mean()), "share_pooled": float(cmd.sum() / rows),
            "imp_per1000": float(L.view("imp")[idx].sum() * k_),
            "gain_per1000": (gh + gl) * k_, "gain_hit_per1000": gh * k_, "gain_loot_per1000": gl * k_,
            "cost_per1000": cost * k_, "loss_per1000": loss * k_, "net_per1000": net * k_, "eaten_per1000": eaten * k_,
            "net_over_eaten": net / eaten if eaten > 0 else None,
            "kids_per1000": float(L.view("kids")[idx].sum() * k_),
            "died_share": died / n, "killed_share": killed / n, "killed_of_died": killed / died if died else None,
            "died": died, "killed": killed}


def summarize_ledger(L: Ledger, min_rows: int, top: float) -> dict:
    rows = L.view("rows")
    elig = np.flatnonzero(rows >= int(min_rows))
    out = {"agents_seen": int(L.n), "agents_eligible": int(len(elig)), "min_rows": int(min_rows),
           "all": group_stats(L, np.arange(L.n)) if L.n else {"n": 0}}
    if len(elig) < 4:
        return {**out, "note": "줄 수 기준을 넘는 개체가 너무 적다"}
    share = L.view("cmd")[elig] / rows[elig]
    code = ladder_bins(share, top)
    ladder = {LADDER[c]: group_stats(L, elig[code == c]) for c in LADDER}
    out["ladder"] = ladder
    out["top_vs_rest"] = {"top": ladder["top"], "rest": group_stats(L, elig[code != 3])}
    # 치기 0이 대부분이면 0 초과 칸이 비므로, 치는 개체(몫 > 0)만으로 같은 사다리를 한 번 더 낸다(90 · 97분위를 치는 개체 안에서)
    pos_i = elig[share > 0]
    if len(pos_i) >= 4:
        cp = ladder_bins(share[share > 0], top)
        out["ladder_hitters"] = {LADDER[c]: group_stats(L, pos_i[cp == c]) for c in (1, 2, 3)}
    r_el = rows[elig].astype(np.float64)
    net_r = (L.view("gain_hit")[elig] + L.view("gain_loot")[elig] - L.view("cost")[elig] - L.view("loss")[elig]) / r_el
    kid_r = L.view("kids")[elig] / r_el
    pos = share > 0
    out["spearman"] = {"all": {"n": int(len(elig)), "net_per_row": spearman(share, net_r), "kids_per_row": spearman(share, kid_r)},
                       "hitters": {"n": int(pos.sum()), "net_per_row": spearman(share[pos], net_r[pos]),
                                   "kids_per_row": spearman(share[pos], kid_r[pos])}}
    return out


# ---------------------------------------------------------------- ㉡ 일화 · 짝
class PairTracker:
    """A가 B를 실제로 친 일화를 모으며 되받아침 · 결과 줄을 센다. 시작은 hits(), 줄은 observe()로 넣는다.
    창 두 개(w = 0: (t+back, t+after], w = 1: (t+narrow, t+after]) 별로 줄 · 치기 줄 · 다시 침 · B의 죽음을 센다."""

    def __init__(self, back=20, after=500, lookback=50, narrow=100, first_ok=0):
        self.back, self.after, self.lookback = int(back), int(after), int(lookback)
        self.los = (int(back), max(int(back), int(narrow)))
        self.first_ok = int(first_ok)
        self.n, self.cap = 0, 1024
        self.A = np.zeros(self.cap, dtype=np.int64)
        self.B = np.zeros(self.cap, dtype=np.int64)
        self.t = np.zeros(self.cap, dtype=np.int64)
        self.counter = np.zeros(self.cap, dtype=np.int8)
        self.rows = np.zeros((self.cap, 2), dtype=np.int32)
        self.acts = np.zeros((self.cap, 2), dtype=np.int32)
        self.rehit = np.zeros((self.cap, 2), dtype=np.int8)
        self.bdead = np.zeros((self.cap, 2), dtype=np.int8)
        self.last = {}
        self.by_pair = {}
        self.hits_seen = 0

    def _grow(self):
        self.cap *= 2
        for nm in ("A", "B", "t", "counter", "rows", "acts", "rehit", "bdead"):
            v = getattr(self, nm)
            setattr(self, nm, np.concatenate([v, np.zeros_like(v)]))

    def hits(self, u, att_ids, vic_ids):
        """스텝 u에 일어난 침(친 id · 맞은 id)을 넣는다."""
        pairs = list(zip(np.asarray(att_ids).tolist(), np.asarray(vic_ids).tolist()))
        for x, y in pairs:
            for e in self.by_pair.get((y, x), ()):                # y가 A, x가 B인 일화: x(B)가 y(A)를 되받아침
                if self.t[e] < u <= self.t[e] + self.back:
                    self.counter[e] = 1
            for e in self.by_pair.get((x, y), ()):                # x가 A, y가 B인 일화: A가 B를 다시 침
                for w, lo in enumerate(self.los):
                    if self.t[e] + lo < u <= self.t[e] + self.after:
                        self.rehit[e, w] = 1
        for x, y in pairs:
            p = self.last.get((x, y))
            if (p is None or u - p > self.lookback) and u >= self.first_ok:
                if self.n == self.cap:
                    self._grow()
                e = self.n
                self.n += 1
                self.A[e], self.B[e], self.t[e] = x, y, u
                self.by_pair.setdefault((x, y), []).append(e)
            self.last[(x, y)] = u
        self.hits_seen += len(pairs)
        if u % 200 == 0:
            self._prune(u)

    def _prune(self, u):
        self.last = {k_: v for k_, v in self.last.items() if u - v <= self.lookback}
        keep = {}
        for k_, lst in self.by_pair.items():
            lst = [e for e in lst if self.t[e] + self.after >= u]
            if lst:
                keep[k_] = lst
        self.by_pair = keep

    def active_A(self, u):
        """스텝 u에 결과 창 안에 있는 일화의 A id들(그 개체의 닿는 대상만 구하려고)."""
        ne = self.n
        if not ne:
            return np.zeros(0, dtype=np.int64)
        t = self.t[:ne]
        return np.unique(self.A[:ne][(t + self.back < u) & (u <= t + self.after)])

    @staticmethod
    def slots_of(ids, alive, query):
        al = np.flatnonzero(alive)
        if not len(al):
            return np.full(len(query), -1, dtype=np.int64)
        sid = ids[al]
        o = np.argsort(sid, kind="stable")
        ss = sid[o]
        q = np.clip(np.searchsorted(ss, query), 0, len(ss) - 1)
        return np.where(ss[q] == query, al[o[q]], -1)

    def observe(self, u, ids, alive, awake, act, tgt, died_ids):
        """스텝 u의 줄을 넣는다. ids/alive/awake/act: 칸별 · tgt: 칸별 닿는 대상 칸(없으면 −1) · died_ids: 이 스텝에 죽은 id들."""
        ne = self.n
        if not ne:
            return
        t = self.t[:ne]
        ix = np.flatnonzero((t + self.back < u) & (u <= t + self.after))
        if not len(ix):
            return
        sa = self.slots_of(ids, alive, self.A[ix])
        sb = self.slots_of(ids, alive, self.B[ix])
        ok = (sa >= 0) & (sb >= 0)
        sa_c = np.maximum(sa, 0)
        touch = ok & awake[sa_c] & (tgt[sa_c] == sb)
        hit = touch & (act[sa_c] > 0)
        dead_b = np.isin(self.B[ix], died_ids) if len(died_ids) else np.zeros(len(ix), dtype=bool)
        for w, lo in enumerate(self.los):
            m = t[ix] + lo < u
            self.rows[ix[m & touch], w] += 1
            self.acts[ix[m & hit], w] += 1
            self.bdead[ix[m & dead_b], w] = 1

    def episodes(self, end_t):
        """끝까지 결과 창을 다 본 일화(t + after ≤ end_t)의 열 묶음."""
        ne = self.n
        m = self.t[:ne] + self.after <= int(end_t)
        return {"A": self.A[:ne][m], "B": self.B[:ne][m], "t": self.t[:ne][m], "counter": self.counter[:ne][m].astype(bool),
                "rows": self.rows[:ne][m].astype(np.int64), "acts": self.acts[:ne][m].astype(np.int64),
                "rehit": self.rehit[:ne][m].astype(bool), "bdead": self.bdead[:ne][m].astype(bool),
                "dropped_late": int((~m).sum())}


def perm_pairs(grp, label, num, den, perm, rng):
    """같은 A(grp)의 일화끼리 label을 섞은 대조. 통계 = Σnum[label] ÷ Σden[label] − Σnum[~label] ÷ Σden[~label].
    ctxwatch.perm_diff와 같은 꼴(obs · 섞은 평균 · sd · z · p)."""
    label = np.asarray(label, dtype=bool)
    if len(label) == 0 or not (label.any() and (~label).any()):
        return None
    o = np.argsort(grp, kind="stable")
    g, lab = np.asarray(grp)[o], label[o]
    nu, de = np.asarray(num, dtype=np.float64)[o], np.asarray(den, dtype=np.float64)[o]

    def stat(lb):
        s1, d1 = float((nu * lb).sum()), float((de * lb).sum())
        s0, d0 = float(nu.sum()) - s1, float(de.sum()) - d1
        return s1 / d1 - s0 / d0 if d1 > 0 and d0 > 0 else float("nan")

    obs = stat(lab)
    if not math.isfinite(obs):
        return None
    ds = []
    for _ in range(int(perm)):
        idx = np.lexsort((rng.random(len(g)), g))        # g는 이미 정렬 — 칸 안에서만 무작위로 섞인다
        ds.append(stat(lab[idx]))
    d = np.array([v for v in ds if math.isfinite(v)])
    if len(d) < 2:
        return {"obs": obs, "perm_mean": None, "perm_sd": None, "z": None, "p": None, "perm": int(perm)}
    mean, sd = float(d.mean()), float(d.std(ddof=1))
    z = (obs - mean) / sd if sd > 0 else None
    cnt = int((np.abs(d - mean) >= abs(obs - mean) - 1e-12).sum())
    return {"obs": obs, "perm_mean": mean, "perm_sd": sd, "z": z, "p": (1 + cnt) / (len(d) + 1), "perm": int(perm)}


def _pair_group(rows, acts, rehit, bdead, min_touch):
    n = int(len(rows))
    if n == 0:
        return {"n": 0}
    el = rows >= int(min_touch)
    return {"n": n, "rows": int(rows.sum()), "acts": int(acts.sum()),
            "pooled": float(acts.sum() / rows.sum()) if rows.sum() else None,
            "pair_mean": float((acts[el] / rows[el]).mean()) if el.any() else None, "pairs_eligible": int(el.sum()),
            "retouch": float((rows > 0).mean()), "rehit": float(rehit.mean()), "b_died": float(bdead.mean())}


def summarize_pairs(ep: dict, min_touch: int, perm: int, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    out = {"episodes": int(len(ep["A"])), "counter": int(ep["counter"].sum()), "no_counter": int((~ep["counter"]).sum()),
           "dropped_late": ep["dropped_late"]}
    for w, name in enumerate(("main", "narrow")):
        rows, acts, rehit, bdead = ep["rows"][:, w], ep["acts"][:, w], ep["rehit"][:, w], ep["bdead"][:, w]
        c = ep["counter"]
        res = {"counter": _pair_group(rows[c], acts[c], rehit[c], bdead[c], min_touch),
               "no_counter": _pair_group(rows[~c], acts[~c], rehit[~c], bdead[~c], min_touch)}
        el = rows >= int(min_touch)
        one = np.ones(len(rows))
        diffs = {"pair_mean": perm_pairs(ep["A"][el], c[el], acts[el] / np.maximum(rows[el], 1), one[el], perm, rng),
                 "pooled": perm_pairs(ep["A"], c, acts, rows, perm, rng),
                 "retouch": perm_pairs(ep["A"], c, (rows > 0).astype(float), one, perm, rng),
                 "rehit": perm_pairs(ep["A"], c, rehit.astype(float), one, perm, rng),
                 "b_died": perm_pairs(ep["A"], c, bdead.astype(float), one, perm, rng)}
        res["diff"] = diffs        # 되받아친 − 안 받아친(+이면 되받아친 짝에서 더 많음)
        out[name] = res
    return out


# ---------------------------------------------------------------- 세계 읽기
def _params(st, fs, isp):
    """공격 단계가 읽는 설정 묶음. 지원하지 않는 설정이 켜져 있으면 ValueError."""
    from kkumteul.config import NORM_FULL, NORM_INERT_SYM, SRC_TAKE, AIM_MARKED
    on = bool(isp[st.I_NORM_ON] != 0)
    if on and isp[st.I_NORM_MODE] == NORM_FULL:
        raise ValueError("norm_mode=full(표시된 대상을 친 자발 공격은 벌)은 다시 셈하지 못한다")
    if isp[st.I_NORM_COAL] > 0:
        raise ValueError("norm_coal_steps(연합 할인)는 다시 셈하지 못한다")
    if fs[st.F_FIGHT_EXTRA] > 0.0:
        raise ValueError("fight_extra(맞공격 추가 손실)는 다시 셈하지 못한다")
    if on and (isp[st.I_NORM_BLOCK] >= 0 or isp[st.I_NORM_BLOCK3] >= 0):
        raise ValueError("norm_block_tag(벌주기 막기)는 다시 셈하지 못한다")
    if getattr(st, "I_ATK_TEAM", None) is not None and isp[st.I_ATK_TEAM] > 0:
        raise ValueError("attack_team_steps(함께 쳐야 먹히는 치기)는 다시 셈하지 못한다")
    reach = 2.0 * float(fs[st.F_A_RAD]) + 0.5            # stages._reach2와 같은 식
    return {"W": float(fs[st.F_W]), "H": float(fs[st.F_H]), "reach2": reach * reach, "dmg": float(fs[st.F_ATK_DMG]),
            "gain": float(fs[st.F_ATK_GAIN]), "cost": float(fs[st.F_ATK_COST]), "on": on,
            "aim_marked": bool(isp[st.I_NORM_AIM] == AIM_MARKED), "mark_take": bool(on and isp[st.I_NORM_SRC] == SRC_TAKE),
            "sym": bool(isp[st.I_NORM_MODE] == NORM_INERT_SYM), "tau": int(fs[st.F_NORM_TAU]), "loot_n": int(isp[st.I_NORM_LOOT]),
            "imp_p": float(fs[st.F_NORM_IMPULSE]), "imp_len": int(isp[st.I_NORM_IMP_LEN]), "seed": int(isp[st.I_SEED])}


def _fear_col(s):
    """뇌 2.0의 두려움 칸(K_PERSIST의 PS_FEAR)을 개체마다 복사한다. 못 읽으면(옛 코드 · 뇌 2.0 꺼짐) None. 세계 상태는 안 건드린다."""
    try:
        from kkumteul import brain2 as b2m
        col = int(s.b2_l[b2m.K_PERSIST]) + int(b2m.PS_FEAR)
        if s.b2.ndim == 2 and 0 < col < s.b2.shape[1]:
            return s.b2[:, col].copy()
    except (ImportError, AttributeError, IndexError, KeyError, TypeError):
        pass
    return None


def _grid_members(s):
    """격자(a_start · a_items)에 든 칸의 bool 배열. 못 읽으면 None(옛 코드)."""
    try:
        m = np.zeros(len(s.alive), dtype=bool)
        m[s.a_items[:int(s.a_start[-1])]] = True
        return m
    except (AttributeError, IndexError, TypeError):
        return None


def _install(st, box):
    """공격 단계를 한 겹 감싼다: 들어가기 직전 · 나온 직후 상태를 box에 복사해 둔다. 세계 상태는 안 건드린다."""
    from kkumteul.config import ACT_ATTACK
    from kkumteul.rng import u01
    orig = st.attack

    def wrapped(step, s, fs, isp):
        P = _params(st, fs, isp)
        n = len(s.alive)
        imp = np.zeros(n, dtype=bool)
        if P["imp_p"] > 0.0:                      # 충동 구간(떨리는 손): 깨어 있는 개체만, 엔진과 같은 상태 없는 난수
            aw = np.flatnonzero(s.alive & (s.asleep <= 0.0))
            imp[aw] = [bool(st._impulse_on(P["seed"], int(step), int(i_), P["imp_len"], P["imp_p"])) for i_ in s.ids[aw].tolist()]
        sn = {"step": int(step), "P": P, "imp": imp, "alive": s.alive.copy(), "ids": s.ids.copy(), "asleep": s.asleep.copy(),
              "act": s.act[:, ACT_ATTACK].astype(np.float64), "energy": s.energy.copy(), "x": s.x.copy(), "y": s.y.copy(),
              "mark_t": s.mark_t.copy(), "loot": s.loot.copy(), "loot_t": s.loot_t.copy(), "eaten": s.eaten.copy(),
              "parent": s.parent.copy(),               # 친척 분류용(meetwatch)
              "age": (None if getattr(s, "age", None) is None else s.age.copy()),   # 나이 칸 분류용(meetwatch) — 복사만, 옛 코드에 없으면 None
              "fear": _fear_col(s),                    # 두려움 칸(PS_FEAR) 복사(witnesswatch) — 공격 단계 직전 값, 옛 코드 · 뇌 2.0이 없으면 None
              "in_grid": _grid_members(s),             # 공격 단계가 보는 격자에 든 칸(안긴 아기는 빠진다) — 공격 단계 직전 값
              "frc": s.hm_frc.astype(np.float64),     # 힘 곱(인간 재료 · 꺼져 있으면 모두 1.0) — 공격 단계 직전 값
              "start": int(u01(isp[st.I_SEED], st.S_ATTACK_ORDER, step, 0) * n)}
        orig(step, s, fs, isp)
        sn.update(post_energy=s.energy.copy(), hit_t=s.hit_t.copy(), hit_amt=s.hit_amt.copy(), hitby_id=s.hitby_id.copy(),
                  hitby_t=s.hitby_t.copy(), hitby_own=s.hitby_own.copy())
        box.append(sn)

    st.attack = wrapped
    return orig


def watch(world, steps, min_rows=200, back=20, after=500, min_touch=3, top=0.03, seed=0, perm=200, lookback=50, narrow=100):
    from kkumteul import kernels as k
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
    L = Ledger()
    slot_c = np.full(n_slots, -1, dtype=np.int64)
    slot_id = np.full(n_slots, -1, dtype=np.int64)
    id2c = {}
    t0 = int(world.step_no)
    tr = PairTracker(back, after, lookback, narrow, first_ok=t0 + lookback)
    box = []
    orig = _install(st, box)
    pops, bad, nsteps_seen = [], 0, 0
    agg = {"hits": 0, "victims": 0, "multi_victims": 0, "voluntary_hits": 0, "voluntary_nearest": 0, "bad_energy": 0, "bad_hitby": 0,
           "bad_amt": 0, "max_energy_err": 0.0, "turns": 0, "births_natural": 0, "births_other": 0, "rows": 0}
    reach2 = None
    try:
        for _ in range(steps):
            t = int(world.step_no)
            nb0 = len(world.births)
            eaten0 = s.eaten.copy()
            world.step()
            if not box:
                raise RuntimeError("공격 단계가 안 돌았다")
            sn = box.pop()
            sn["eaten0"] = eaten0
            reach2 = sn["P"]["reach2"]
            rp = replay_attack(sn)
            chk = check_replay(sn, rp)
            nsteps_seen += 1
            if not chk["ok"]:
                bad += 1
                agg["bad_energy"] += int(chk["energy_err"] > 1e-7 * (1.0 + float(np.abs(sn["post_energy"]).max(initial=0.0))))
                agg["bad_hitby"] += int(chk["hitby_bad"] > 0)
                agg["bad_amt"] += int(chk["amt_err"] > 1e-5)
            agg["max_energy_err"] = max(agg["max_energy_err"], chk["energy_err"])
            ids, alive = sn["ids"], sn["alive"]
            pops.append(int(alive.sum()))
            # 칸 → 개체 번호
            need = alive & (slot_id != ids)
            for sl in np.flatnonzero(need).tolist():
                ci = L.new(int(ids[sl]))
                slot_c[sl], slot_id[sl] = ci, ids[sl]
                id2c[int(ids[sl])] = ci
            c = slot_c
            awake = alive & (sn["asleep"] <= 0.0)
            sl = np.flatnonzero(awake)
            L["rows"][c[sl]] += 1
            L["cmd"][c[sl]] += (sn["act"][sl] > 0.0)
            L["imp"][c[np.flatnonzero(sn["imp"] & awake)]] += 1
            ala = np.flatnonzero(alive)
            L["alive_steps"][c[ala]] += 1
            L["eaten"][c[ala]] += (sn["eaten"] - eaten0)[ala]
            ts = rp["turn_slot"]
            L["turns"][c[ts]] += 1
            L["cost"][c[ts]] += rp["turn_cost"]
            ha, hv = rp["hit_att"], rp["hit_vic"]
            if len(ha):
                np.add.at(L["hits"], c[ha], 1)
                np.add.at(L["hit_recv"], c[hv], 1)
                np.add.at(L["gain_hit"], c[ha], rp["hit_got"])
                np.add.at(L["gain_loot"], c[ha], rp["hit_rob"])
                np.add.at(L["loss"], c[hv], rp["hit_dmg"] + rp["hit_rob"])
                vu = np.unique(hv)
                agg["victims"] += len(vu)
                agg["multi_victims"] += int((np.bincount(hv, minlength=n_slots)[vu] > 1).sum())
                vol = ~rp["hit_imp"]
                agg["voluntary_hits"] += int(vol.sum())
                agg["voluntary_nearest"] += int((vol & (rp["hit_nb"] == hv)).sum())
            agg["hits"] += len(ha)
            agg["turns"] += len(ts)
            agg["rows"] += len(sl)
            died = alive & ((~s.alive) | (s.ids != ids))
            L["died"][c[np.flatnonzero(died)]] = 1
            if len(hv):
                kv = vu[(sn["post_energy"][vu] <= 0.0) & died[vu]]
                L["killed"][c[kv]] = 1
            for rec in world.births[nb0:]:
                nat = rec["kind"] == k.BIRTH_NATURAL
                agg["births_natural"] += int(nat.sum())
                agg["births_other"] += int((~nat).sum())
                for p in rec["parent"][nat].tolist():
                    ci = id2c.get(int(p))
                    if ci is not None:
                        L["kids"][ci] += 1
            # ㉡ 일화 · 줄
            tr.hits(t, ids[ha], ids[hv])
            act_a = tr.active_A(t)
            tgt = np.full(n_slots, -1, dtype=np.int64)
            if len(act_a):
                sa = tr.slots_of(ids, alive, act_a)
                sa = sa[(sa >= 0)]
                sa = sa[awake[sa]]
                if len(sa):
                    tgt[sa] = cw.touch_target(sn["x"], sn["y"], sn["energy"], alive, sa, sn["P"]["W"], sn["P"]["H"], reach2)
            tr.observe(t, ids, alive, awake, sn["act"], tgt, ids[np.flatnonzero(died)])
    finally:
        st.attack = orig
    end_t = int(world.step_no) - 1
    base = {"steps": steps, "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)) if pops else 0.0, "rows": agg["rows"]}
    if not pops:
        return {**base, "note": "읽은 스텝이 없다"}
    tot = {k_: float(L.view(k_).sum()) for k_ in ("gain_hit", "gain_loot", "cost", "loss", "eaten")}
    replay = {"steps": nsteps_seen, "bad_steps": bad, "bad_energy": agg["bad_energy"], "bad_hitby": agg["bad_hitby"], "bad_amt": agg["bad_amt"],
              "max_energy_err": agg["max_energy_err"], "hits": agg["hits"], "turns": agg["turns"], "victims": agg["victims"],
              "multi_victims": agg["multi_victims"], "hitby_missed_hits": agg["hits"] - agg["victims"],
              "voluntary_hits": agg["voluntary_hits"], "touch_is_target_share":
              agg["voluntary_nearest"] / agg["voluntary_hits"] if agg["voluntary_hits"] else None,
              "births_natural": agg["births_natural"], "births_other": agg["births_other"]}
    P = _params(st, world.fs, world.isp)
    res = {**base, "config": {k_: P[k_] for k_ in ("dmg", "gain", "cost", "on", "aim_marked", "mark_take", "loot_n", "imp_p", "imp_len")},
           "replay": replay, "totals": tot, "ledger": summarize_ledger(L, min_rows, top)}
    ep = tr.episodes(end_t)
    res["pairs"] = {**summarize_pairs(ep, min_touch, perm, seed), "hits_seen": tr.hits_seen,
                    "params": {"back": int(back), "after": int(after), "lookback": int(lookback), "narrow": int(narrow), "min_touch": int(min_touch)}}
    res["caveats"] = _caveats(replay, res["pairs"], P, nsteps_seen)
    return res


def _caveats(replay, pairs, P, steps):
    c = []
    c.append("개체별 값은 공격 단계의 식을 다시 돌려 낸 것이고 엔진 상태와 스텝마다 대조했다: 어긋난 스텝 "
             f"{replay['bad_steps']}/{replay['steps']} (0이면 모든 개체의 에너지 · 맞은 양 · 마지막으로 친 개체가 엔진과 같음).")
    c.append(f"hitby_*에는 맞은 개체마다 마지막으로 친 하나만 남는다: 읽는 동안 맞힌 {replay['hits']}번 가운데 한 스텝에 여럿에게 맞은 개체의 "
             f"앞선 침 {replay['hitby_missed_hits']}번({replay['multi_victims']}마리 · 스텝)은 hitby로만 셌다면 빠졌다. "
             "이 도구는 다시 돈 차례로 모두 센다 — 일화 · 얻음 · 잃음에 빠지는 것 없음.")
    c.append("치기 명령 = 뇌 출력 s.act[:, ACT_ATTACK] > 0(spec). 충동 구간(norm_impulse)으로 강제된 치기는 명령 줄에 안 들지만 값 · 얻음 · 잃음 · "
             "'실제로 침'에는 든다(엔진이 그렇게 친다). imp 칸에 그 줄 수를 따로 남긴다.")
    c.append("'닿는 대상'(㉡ 결과 줄) = 가장 가까이 닿은 에너지 > 0 개체(ctxwatch와 같은 식, 공격 직전 위치 · 에너지로 구한다). 엔진의 자발 공격은 "
             "norm_aim=marked면 표시된 이웃이 닿아 있을 때 그쪽을 친다 — 실제 자발 침의 대상이 이 식의 대상과 같았던 몫: "
             f"{_f(replay['touch_is_target_share'], 4)} (1에 가까울수록 ㉡의 '닿는 대상'이 실제 대상과 같다).")
    c.append("맞아 죽음 = 엔진의 DEATH_KILLED 정의: 공격 단계에서 맞았고 그 스텝 끝(process_deaths)에 에너지가 0 이하로 죽음(맞은 뒤 제 값으로 바닥난 "
             "드문 경우도 든다). 죽은 것 가운데 몫은 거름(줄 ≥ min_rows) 안에서의 몫이라 일찍 죽은 개체가 빠진다 — 개체 전체의 죽음 · 맞아 죽음 수는 "
             "ledger.all에 있다.")
    c.append("새끼 수 = 읽는 동안의 자연 출생 기록(world.births, kind=자연)의 부모. 재주입(reseed) · 처음 무리는 안 센다"
             f"(읽는 동안 자연 {replay['births_natural']} · 그 밖 {replay['births_other']}). s.parent로 새 id를 세면 재주입 복제가 끼어든다.")
    c.append("먹은 양 = s.eaten의 스텝당 증가분(먹이 · 덤불 · 사체를 먹어 얻은 몫). 쳐서 얻은 에너지는 안 든다. 근사: 읽기 시작 전에 먹은 양 · 읽기 끝 뒤는 없다.")
    c.append("일화는 읽기 첫 lookback스텝에 시작한 것을 뺀다(앞 침을 모르므로). t+after가 읽기 끝을 넘는 일화는 뺐다"
             f"({pairs['dropped_late']}개). '되받아침'은 A가 B에게 맞은 뒤 B의 침만 본다(t+1~t+back) — 같은 스텝의 맞공격은 안 든다.")
    c.append("근사: 일화 결과 줄의 분모는 모든 일화(A나 B가 결과 창 전에 죽은 일화는 줄 0으로 든다). B가 죽은 몫은 창 안 죽음만 센다.")
    if P["loot_n"] > 0:
        c.append("노획물 털이가 켜진 판이라 '얻음'은 attack_gain 몫(gain_hit)과 털어 온 노획물(gain_loot)의 합이고 '잃음'은 노획물 털림을 포함한다"
                 "(털린 것은 앞서 그 개체가 얻은 몫의 일부 — 개체 사이를 옮길 뿐이라 전체 합에서는 상쇄된다).")
    return c


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "  -  " if v is None else f"{v:.{d}f}"


def table(res) -> str:
    if "note" in res:
        return f"{res['note']} (steps={res['steps']})"
    L = []
    cf = res["config"]
    L.append(f"스텝 {res['steps']} (끝 {res['end_step']}) · 평균 개체 {res['pop_mean']:.0f} · 깨어 있는 줄 {res['rows']} · 판: 피해 {cf['dmg']} · 얻는 몫 {cf['gain']} · 값 {cf['cost']}"
             f" · norm {'켜짐' if cf['on'] else '꺼짐'} · 노획물 {cf['loot_n']} · 충동 {cf['imp_p']}")
    r = res["replay"]
    L.append(f"[다시 셈 검증] 어긋난 스텝 {r['bad_steps']}/{r['steps']} (에너지 {r['bad_energy']} · 맞은 양 {r['bad_amt']} · 마지막 친 개체 {r['bad_hitby']}) · 침 {r['hits']} "
             f"(여럿에게 맞은 {r['multi_victims']} · hitby로 빠졌을 {r['hitby_missed_hits']}) · 자발 침 대상 = 가장 가까운 닿음 {_f(r['touch_is_target_share'], 4)}")
    t = res["totals"]
    L.append(f"총: 얻음(몫) {t['gain_hit']:.1f} + 노획물 {t['gain_loot']:.1f} − 값 {t['cost']:.1f} − 잃음 {t['loss']:.1f} · 먹음 {t['eaten']:.1f}")
    lg = res["ledger"]
    L.append(f"\n[㉠ 개체별 장부] 본 개체 {lg['agents_seen']} · 줄 ≥ {lg['min_rows']}인 개체 {lg['agents_eligible']}")
    if "ladder" in lg:
        hdr = f"  {'무리':14s}{'n':>5s}{'몫':>8s}{'얻음':>8s}{'값':>7s}{'잃음':>8s}{'순':>8s}{'먹음':>8s}{'새끼':>7s}{'죽음몫':>8s}{'맞아죽음/죽음':>14s}   (얻음 · 값 · 잃음 · 순 · 먹음 · 새끼는 1,000줄당)"
        L.append(hdr)

        def line(name, g):
            if not g.get("n"):
                return f"  {name:14s}{0:5d}"
            return (f"  {name:14s}{g['n']:5d}{_f(g['share_mean'], 4):>8s}{_f(g['gain_per1000'], 2):>8s}{_f(g['cost_per1000'], 2):>7s}{_f(g['loss_per1000'], 2):>8s}"
                    f"{_f(g['net_per1000'], 2):>8s}{_f(g['eaten_per1000'], 1):>8s}{_f(g['kids_per1000'], 2):>7s}{_f(g['died_share'], 3):>8s}{_f(g['killed_of_died'], 3):>14s}")
        L.append(line("위 3%", lg["top_vs_rest"]["top"]))
        L.append(line("나머지", lg["top_vs_rest"]["rest"]))
        for key in ("zero", "low", "p90_97", "top"):
            L.append(line(LADDER_TEXT[key], lg["ladder"][key]))
        if "ladder_hitters" in lg:
            L.append("  -- 치는 개체(몫 > 0)만으로 90 · 97분위를 다시 자른 사다리 --")
            for key in ("low", "p90_97", "top"):
                L.append(line(LADDER_TEXT[key].replace("0 초과~90분위", "치는 쪽 하위 90%").replace("위 3%", "치는 쪽 위 3%").replace("90~97분위", "치는 쪽 90~97분위"), lg["ladder_hitters"][key]))
        sp = lg["spearman"]
        L.append(f"  스피어만(치기 몫 ~ 순/줄 · 새끼/줄): 전체(n {sp['all']['n']}) {_f(sp['all']['net_per_row'], 3)} · {_f(sp['all']['kids_per_row'], 3)}"
                 f" / 치는 개체만(n {sp['hitters']['n']}) {_f(sp['hitters']['net_per_row'], 3)} · {_f(sp['hitters']['kids_per_row'], 3)}")
    else:
        L.append(f"  {lg.get('note', '')}")
    pr = res["pairs"]
    pm = pr["params"]
    L.append(f"\n[㉡ 짝별] 일화 {pr['episodes']} (되받아침 {pr['counter']} · 안 받아침 {pr['no_counter']} · 읽기 끝을 넘어 뺀 {pr['dropped_late']}) · "
             f"되받아침 t+1~t+{pm['back']} · 결과 창 (t+{pm['back']}, t+{pm['after']}] · 좁힌 창 (t+{max(pm['back'], pm['narrow'])}, t+{pm['after']}] · 앞 {pm['lookback']}스텝 침 없음")
    for key, title in (("main", f"결과 창 (t+{pm['back']}, t+{pm['after']}]"), ("narrow", f"좁힌 창 (t+{max(pm['back'], pm['narrow'])}, t+{pm['after']}]")):
        w = pr[key]
        L.append(f"  [{title}]")
        for nm, g in (("되받아친", w["counter"]), ("안 받아친", w["no_counter"])):
            if not g.get("n"):
                L.append(f"    {nm}: 일화 0")
                continue
            L.append(f"    {nm}: 일화 {g['n']} · 짝 평균 {_f(g['pair_mean'], 3)} (줄 ≥ {pm['min_touch']}인 짝 {g['pairs_eligible']}) · 줄 합친 {_f(g['pooled'], 3)} ({g['acts']}/{g['rows']}) · "
                     f"다시 닿음 {_f(g['retouch'], 3)} · 다시 침 {_f(g['rehit'], 3)} · B 죽음 {_f(g['b_died'], 3)}")
        for nm, label in (("pair_mean", "짝 평균"), ("pooled", "줄 합친"), ("retouch", "다시 닿음"), ("rehit", "다시 침"), ("b_died", "B 죽음")):
            d = w["diff"].get(nm)
            if d is None:
                L.append(f"    차이(되받아친 − 안 받아친) {label}:   -")
            else:
                L.append(f"    차이(되받아친 − 안 받아친) {label}: {_f(d['obs'], 4)} · 섞은 평균 {_f(d['perm_mean'], 4)} sd {_f(d['perm_sd'], 4)} · z {_f(d['z'], 2)} · p {_f(d['p'], 3)}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=5000)
    ap.add_argument("--min-rows", type=int, default=200)
    ap.add_argument("--back", type=int, default=20)
    ap.add_argument("--after", type=int, default=500)
    ap.add_argument("--min-touch", type=int, default=3)
    ap.add_argument("--top", type=float, default=0.03)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--perm", type=int, default=200)
    ap.add_argument("--lookback", type=int, default=50)
    ap.add_argument("--narrow", type=int, default=100)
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
    t_start = time.time()
    res = watch(world, a.steps, a.min_rows, a.back, a.after, a.min_touch, a.top, a.seed, a.perm, a.lookback, a.narrow)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "seconds": round(time.time() - t_start, 1), **res}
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
