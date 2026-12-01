"""공유지 덤불(bush_commons_knee)에서 덤불이 남는가, 참아서 남는가 — 덤불마다 남은 양 · 곁 머릿수 · 주인이 안 뜯은 스텝 · 바닥난 덤불을 뜯은 개체가 맞는 율을 읽는 도구.

체크포인트를 열어 N스텝 더 돌리며 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(맞음 기록 hitby_*가 안 적히는 세계면 계수기 norm_measure만 켠다).
공유지를 안 켠 대조 판에도 똑같이 돌린다 — 그때 "턱"(knee)은 --knee로 준 값(기본 0.5)으로 줄만 가른다.

    python scripts/commonswatch.py <체크포인트.npz 또는 실행 폴더> [--steps 3000] [--knee 0.5] [--hit-window 20] [--far 10]
                                   [--code <코드 사본 폴더>] [--set 이름=값 ...] [--out 결과.json]

읽는 것(덤불 · 스텝마다)
  ① 남은 양: 스텝 앞에 덤불에 든 양(공유지 규칙이 보는 값)의 평균 · 그 값이 턱 이상이던 스텝 몫 · 덤불로 들어간 몫(다시 자란 양 ÷ bush_regrow).
  ② 머릿수: 덤불 닿는 거리(bush_reach) 안 · --far 안의 산 개체 수. 남은 덤불(턱 이상 스텝 몫 > 0.5)과 바닥난 덤불로 갈라 견준다 — 참아서 남았나 버려져 남았나.
  ③ 참음: 스텝 앞의 주인이 스텝 뒤에도 그 덤불 곁에 있는데 그 스텝에 안 뜯은 몫과 까닭(턱 문 닫음 · 잠 · 배부름 · 맞아서 막힘 · 그 밖).
     곁의 깨어 있고 배 안 찬 개체 모두의 턱 닫음 몫도 같이. 덤불에 든 양이 턱 아래 / 이상일 때로 가른다.
  ④ 벌: 든 양이 턱 아래일 때 뜯은 개체 · 턱 이상일 때 뜯은 개체 · 같은 스텝 그 덤불 곁의 안 뜯은 개체가 뒤 --hit-window 스텝에 맞는 율.
"""
import argparse
import json
import resource
import sys
import time
from pathlib import Path

import numpy as np

KIND_BUSH = 5
CLS = ("eat_lo", "eat_hi", "by_lo", "by_hi")
CLS_TEXT = {"eat_lo": "턱 아래에서 뜯음", "eat_hi": "턱 이상에서 뜯음", "by_lo": "턱 아래 곁 · 안 뜯음", "by_hi": "턱 이상 곁 · 안 뜯음"}
WHY = ("jaw", "asleep", "full", "barred", "other")
WHY_TEXT = {"jaw": "턱 닫음", "asleep": "잠", "full": "배부름", "barred": "맞아서 막힘", "other": "그 밖"}


def wdiff(d, size):
    """둥근 세계에서 가장 짧은 차이."""
    return d - size * np.round(d / size)


# ---------------------------------------------------------------- 순수 함수(시험할 수 있게)
def commons_add(left, regrow, cap, knee, lo):
    """엔진(bush.bush_pass)과 같은 식: 덤불에 든 양 left에 이번 스텝에 다시 자라 들어가는 양. 자리값(bush_tenure_steps)은 안 다룬다."""
    left = np.asarray(left, dtype=np.float64)
    want = np.full(left.shape, float(regrow))
    if knee > 0.0:
        low = left < knee
        want[low] = regrow * (lo + (1.0 - lo) * left[low] / knee)
    room = cap - left
    return np.where(room >= want, want, np.clip(room, 0.0, None))


class BiteLog:
    """(스텝 · 개체 · 갈래) 줄마다 그 뒤 window 스텝 (t, t + window]에 그 개체가 맞았는가를 센다. 갈래는 CLS의 번호."""

    def __init__(self, window):
        self.w = int(window)
        self.t, self.cls, self.hits = [], [], []
        self.recent = {}                                    # id → 아직 창이 열려 있는 줄 번호들

    def add(self, t, ids, cls):
        for u, c in zip(np.asarray(ids).tolist(), np.asarray(cls).tolist()):
            self.recent.setdefault(u, []).append(len(self.t))
            self.t.append(int(t)), self.cls.append(int(c)), self.hits.append(0)

    def hit(self, t, ids):
        """스텝 t에 맞은 개체들. 같은 스텝의 줄에는 안 센다(뒤 스텝만)."""
        for u in np.asarray(ids).tolist():
            rows = self.recent.get(u)
            if not rows:
                continue
            rows[:] = [r for r in rows if t - self.t[r] <= self.w]
            for r in rows:
                if self.t[r] < t:
                    self.hits[r] += 1

    def prune(self, t):
        for u in [u for u, rows in self.recent.items() if not rows or t - self.t[rows[-1]] > self.w]:
            del self.recent[u]

    def result(self, t_last):
        t, cls, hits = (np.asarray(v, dtype=np.int64) for v in (self.t, self.cls, self.hits))
        full = t + self.w <= t_last
        out = {}
        for c, name in enumerate(CLS):
            m = full & (cls == c)
            n = int(m.sum())
            out[name] = {"rows": n, "hit_rows": int((hits[m] > 0).sum()), "hit_frac": float((hits[m] > 0).mean()) if n else None,
                         "hits_per_row": float(hits[m].mean()) if n else None}
        return out


def bush_split(frac_hi, values, cut=0.5):
    """덤불을 '남은 덤불'(턱 이상 스텝 몫 > cut)과 '바닥난 덤불'로 갈라 값의 평균을 낸다."""
    frac_hi, values = np.asarray(frac_hi, dtype=float), np.asarray(values, dtype=float)
    hi = frac_hi > cut
    return {"kept_n": int(hi.sum()), "kept_mean": float(values[hi].mean()) if hi.any() else None,
            "bare_n": int((~hi).sum()), "bare_mean": float(values[~hi].mean()) if (~hi).any() else None}


# ---------------------------------------------------------------- 읽기
def watch(world, steps, knee=None, hit_window=20, far=10.0):
    cfg = world.cfg
    if not getattr(cfg, "bush_enabled", False) or getattr(cfg, "bush_arm", "bush") != "bush":
        raise ValueError("덤불 장치(bush_enabled · bush_arm=bush)가 꺼진 세계다")
    if int(getattr(cfg, "bush_tenure_steps", 0)) > 0:
        raise ValueError("자리값(bush_tenure_steps)이 켜진 세계는 다시 자란 양을 못 맞춘다 — 이 도구는 안 다룬다")
    if cfg.conflict_enabled and not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    W, H = float(cfg.world_w), float(cfg.world_h)
    reach2, far2 = float(cfg.bush_reach) ** 2, float(far) ** 2
    regrow, cap, bite, e_max = float(cfg.bush_regrow), float(cfg.bush_cap), float(cfg.bush_bite), float(cfg.e_max)
    c_knee, c_lo = float(getattr(cfg, "bush_commons_knee", 0.0)), float(getattr(cfg, "bush_commons_lo", 0.25))
    knee = float(knee) if knee is not None else (c_knee if c_knee > 0.0 else 0.5)
    single = bool(getattr(cfg, "bush_single", False))
    jaw_gate = bool(getattr(s, "body_p", None) is not None and hasattr(s, "jaw_ok") and getattr(cfg, "body2_enabled", True))
    steps = int(steps)
    bj = np.flatnonzero(s.f_alive & (s.f_kind == KIND_BUSH))
    if not len(bj):
        world.step()                                         # 켜고 처음 도는 스텝에 덤불이 놓인다
        steps -= 1
        bj = np.flatnonzero(s.f_alive & (s.f_kind == KIND_BUSH))
    bj = bj[np.argsort(s.f_owner[bj], kind="stable")]         # 덤불 번호 k 순
    nb = len(bj)
    bx, by = np.array(s.fx[bj], dtype=float), np.array(s.fy[bj], dtype=float)
    acc = {k: np.zeros(nb) for k in ("left", "hi", "add", "took", "n3", "n10", "eat_steps", "hit_near")}
    own = {c: {"near": 0, "bit": 0, **{w: 0 for w in WHY}} for c in ("lo", "hi")}
    jaw = {c: {"able": 0, "shut": 0} for c in ("lo", "hi")}
    log = BiteLog(hit_window)
    bad_in = bad_eat = 0
    pops = []
    t0 = int(world.step_no)
    for _ in range(steps):
        t = int(world.step_no)
        e_pre = np.array(s.f_energy[bj], dtype=np.float64)
        ot_pre = np.array(s.f_otag[bj], dtype=np.int64)
        tot0 = np.array(s.bush_tot, dtype=np.float64)
        world.step()
        if not np.array_equal(np.flatnonzero(s.f_alive & (s.f_kind == KIND_BUSH)), np.sort(bj)):
            raise RuntimeError("덤불 칸이 읽는 동안 바뀌었다")
        e_post = np.array(s.f_energy[bj], dtype=np.float64)
        ot_post = np.array(s.f_otag[bj], dtype=np.int64)
        add = commons_add(e_pre, regrow, cap, c_knee, c_lo)
        took = np.clip(e_pre + add - e_post, 0.0, None)
        d_tot = np.array(s.bush_tot, dtype=np.float64) - tot0
        bad_in += int(abs(add.sum() - d_tot[0]) > 1e-9)
        bad_eat += int(abs(took.sum() - d_tot[2]) > 1e-9)
        a = np.flatnonzero(s.alive)
        pops.append(len(a))
        ids = np.array(s.ids[a], dtype=np.int64)
        d2 = wdiff(np.array(s.x[a])[:, None] - bx[None, :], W) ** 2 + wdiff(np.array(s.y[a])[:, None] - by[None, :], H) ** 2
        near = d2 <= reach2
        hi = e_pre >= knee
        ate = took > 1e-12
        hit_now = (np.array(s.hitby_t[a]) == t) & (np.array(s.hitby_own[a]) == ids)
        acc["left"] += e_pre
        acc["hi"] += hi
        acc["add"] += add
        acc["took"] += took
        acc["n3"] += near.sum(0)
        acc["n10"] += (d2 <= far2).sum(0)
        acc["eat_steps"] += ate
        acc["hit_near"] += (near & hit_now[:, None]).sum(0)
        # ④ 뒤 창의 맞음: 먼저 이번 스텝의 맞음을 앞 줄들에 세고, 그다음 이번 스텝의 줄을 더한다
        log.hit(t, ids[hit_now])
        awake = np.array(s.asleep[a]) <= 0.0
        room = np.array(s.energy[a]) < e_max
        shut = (np.array(s.jaw_ok[a]) == 0) if jaw_gate else np.zeros(len(a), dtype=bool)
        r, c = np.nonzero(near)
        if len(r):
            is_eater = ate[c] & (ids[r] == ot_post[c]) if single else np.zeros(len(r), dtype=bool)
            cls = np.where(is_eater, np.where(hi[c], 1, 0), np.where(hi[c], 3, 2))
            if not single:                                    # 나눠 뜯기: 누가 뜯었는지 덤불 칸으로는 모른다 — 뜯을 수 있던 개체를 뜯은 것으로 친다
                could = awake[r] & room[r] & ~shut[r] & ate[c]
                cls = np.where(could, np.where(hi[c], 1, 0), cls)
            log.add(t, ids[r], cls)
            able = awake[r] & room[r]
            for name, m in (("lo", ~hi[c]), ("hi", hi[c])):
                jaw[name]["able"] += int((able & m).sum())
                jaw[name]["shut"] += int((able & m & shut[r]).sum())
        # ③ 스텝 앞의 주인이 스텝 뒤에도 곁에 있는가 · 뜯었는가
        if single:
            for k in np.flatnonzero(ot_pre >= 0).tolist():
                q = np.flatnonzero((ids == ot_pre[k]) & near[:, k])
                if not len(q):
                    continue
                q = int(q[0])
                o = own["hi" if hi[k] else "lo"]
                o["near"] += 1
                if ate[k] and ot_post[k] == ot_pre[k]:
                    o["bit"] += 1
                elif float(s.f_ay[bj[k]]) == float(t) + 1.0 and int(s.f_ax[bj[k]]) == int(ot_pre[k]):
                    o["barred"] += 1
                elif not awake[q]:
                    o["asleep"] += 1
                elif shut[q]:
                    o["jaw"] += 1
                elif not room[q]:
                    o["full"] += 1
                else:
                    o["other"] += 1
        if t % 200 == 0:
            log.prune(t)
    t_last = int(world.step_no) - 1
    n = max(steps, 1)
    per = [{"k": int(s.f_owner[bj[k]]), "x": float(bx[k]), "y": float(by[k]), "left_mean": float(acc["left"][k] / n), "hi_frac": float(acc["hi"][k] / n),
            "in_share": float(acc["add"][k] / (n * regrow)), "eaten_per_step": float(acc["took"][k] / n), "eat_step_frac": float(acc["eat_steps"][k] / n),
            "n_reach": float(acc["n3"][k] / n), "n_far": float(acc["n10"][k] / n), "hits_near_per_step": float(acc["hit_near"][k] / n)} for k in range(nb)]
    hf = np.array([p["hi_frac"] for p in per])
    res = {"steps": steps, "start_step": t0, "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)) if pops else 0.0,
           "params": {"knee_read": knee, "commons_knee": c_knee, "commons_lo": c_lo, "regrow": regrow, "bite": bite, "cap": cap, "reach": float(cfg.bush_reach),
                      "far": float(far), "hit_window": int(hit_window), "single": single, "jaw_gate": jaw_gate, "bushes": nb},
           "check": {"steps": steps, "bad_in_steps": bad_in, "bad_eaten_steps": bad_eat},
           "bush": {"left_mean": float(np.mean([p["left_mean"] for p in per])), "hi_frac": float(hf.mean()), "in_share": float(np.mean([p["in_share"] for p in per])),
                    "eaten_per_step": float(np.mean([p["eaten_per_step"] for p in per])), "eat_step_frac": float(np.mean([p["eat_step_frac"] for p in per])),
                    "kept_bushes": int((hf > 0.5).sum())},
           "heads": {"n_reach": bush_split(hf, [p["n_reach"] for p in per]), "n_far": bush_split(hf, [p["n_far"] for p in per]),
                     "eat_step_frac": bush_split(hf, [p["eat_step_frac"] for p in per]), "hits_near_per_step": bush_split(hf, [p["hits_near_per_step"] for p in per]),
                     "n_reach_all": float(np.mean([p["n_reach"] for p in per])), "n_far_all": float(np.mean([p["n_far"] for p in per]))},
           "owner": own, "jaw": jaw, "punish": log.result(t_last), "per_bush": per,
           "peak_rss_mb": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024.0}
    res["caveats"] = [
        f"다시 자란 양은 엔진 식을 다시 셈해 얻고 덤불 누계(bush_tot)와 스텝마다 대조했다: 어긋난 스텝 들어감 {bad_in} · 뜯김 {bad_eat} / {steps} (0이어야 한다).",
        f"'턱 아래 / 이상'은 스텝 앞에 덤불에 든 양(공유지 규칙이 보는 값)을 {knee}로 가른 것이다. 공유지를 안 켠 판(commons_knee 0)에서는 줄을 가르는 눈금일 뿐이다.",
        "③의 잠 · 배부름 · 턱은 스텝 뒤 상태로 읽는다(뜯기 순간의 값과 한 스텝 안에서 어긋날 수 있다 — '그 밖'에 섞인다). 주인이 스텝 뒤 곁에 없으면(떠남 · 죽음) 줄에 안 든다.",
        "④의 맞음은 hitby_*(개체마다 마지막으로 맞은 한 번)로 센다 — 한 스텝에 둘에게 맞아도 한 번이다. 뜯는 줄은 스텝마다 한 줄이라 이어 뜯는 주인의 줄이 겹쳐 든다.",
        "④는 벌인지 자리 다툼인지 안 가른다: 바닥난 덤불은 본디 붐비는 덤불일 수 있다 — 같은 덤불 곁의 안 뜯은 개체 줄 · 대조 판의 같은 줄과 견준다."]
    return res


# ---------------------------------------------------------------- 표
def _f(v, d=3):
    return "  -  " if v is None else f"{v:.{d}f}"


def _div(a, b):
    return None if (a is None or b is None or not b) else a / b


def table(res) -> str:
    pm, b, h = res["params"], res["bush"], res["heads"]
    L = [f"스텝 {res['steps']} ({res['start_step']} → {res['end_step']}) · 평균 개체 {res['pop_mean']:.0f} · 덤불 {pm['bushes']} · 공유지 턱 {pm['commons_knee']} (바닥 {pm['commons_lo']}배) · 읽는 턱 {pm['knee_read']}"
         f" · 다시 자람 {pm['regrow']} · 한 입 {pm['bite']} · 한 마리만 {int(pm['single'])} · 최대 메모리 {res['peak_rss_mb']:.0f}MB",
         f"[검증] 어긋난 스텝: 들어감 {res['check']['bad_in_steps']} · 뜯김 {res['check']['bad_eaten_steps']} / {res['check']['steps']}",
         f"\n[① 남은 양]  덤불에 든 양 평균 {_f(b['left_mean'])} · 턱 이상이던 스텝 몫 {_f(b['hi_frac'])} · 덤불로 들어간 몫 {_f(b['in_share'])} · 스텝당 뜯긴 양 {_f(b['eaten_per_step'], 4)}"
         f" · 뜯긴 스텝 몫 {_f(b['eat_step_frac'])} · 남은 덤불(턱 이상 스텝 몫 > 0.5) {b['kept_bushes']}/{pm['bushes']}",
         f"\n[② 머릿수 — 덤불당 · 스텝 평균]  닿는 거리 {pm['reach']} 안 {_f(h['n_reach_all'], 2)} · {pm['far']} 안 {_f(h['n_far_all'], 2)}"]
    for key, lab, d in (("n_reach", f"닿는 거리 {pm['reach']} 안 머릿수", 2), ("n_far", f"{pm['far']} 안 머릿수", 2), ("eat_step_frac", "뜯긴 스텝 몫", 3), ("hits_near_per_step", "곁에서 맞은 횟수(스텝당)", 4)):
        v = h[key]
        L.append(f"  {lab:22s} 남은 덤불 {v['kept_n']:2d}곳 {_f(v['kept_mean'], d)} · 바닥난 덤불 {v['bare_n']:2d}곳 {_f(v['bare_mean'], d)}")
    L.append("\n[③ 참음 — 스텝 앞의 주인이 스텝 뒤에도 곁에 있던 덤불 · 스텝]  안 뜯은 몫과 까닭")
    for c, lab in (("lo", "든 양이 턱 아래"), ("hi", "든 양이 턱 이상")):
        o, j = res["owner"][c], res["jaw"][c]
        n = o["near"]
        why = " · ".join(f"{WHY_TEXT[w]} {_f(_div(o[w], n))}" for w in WHY)
        L.append(f"  {lab}: 줄 {n:7d} · 뜯음 {_f(_div(o['bit'], n))} · 안 뜯음 {_f(_div(n - o['bit'], n))} = {why}")
        L.append(f"  {'':14s} 곁의 깨어 있고 배 안 찬 개체 {j['able']:7d} 가운데 턱 닫음 {_f(_div(j['shut'], j['able']))}")
    L.append(f"\n[④ 벌 — 뒤 {pm['hit_window']}스텝에 맞은 줄의 몫 · 줄당 맞은 횟수]")
    p = res["punish"]
    for name in CLS:
        g = p[name]
        L.append(f"  {CLS_TEXT[name]:16s} 줄 {g['rows']:8d} · 맞은 줄 몫 {_f(g['hit_frac'], 4)} · 줄당 {_f(g['hits_per_row'], 4)}")
    L.append(f"  견줌(맞은 줄 몫): 뜯음 턱 아래 ÷ 턱 이상 {_f(_div(p['eat_lo']['hit_frac'], p['eat_hi']['hit_frac']), 2)}"
             f" · 곁(안 뜯음) 턱 아래 ÷ 턱 이상 {_f(_div(p['by_lo']['hit_frac'], p['by_hi']['hit_frac']), 2)}"
             f" · 턱 아래에서 뜯음 ÷ 곁 {_f(_div(p['eat_lo']['hit_frac'], p['by_lo']['hit_frac']), 2)} · 턱 이상에서 뜯음 ÷ 곁 {_f(_div(p['eat_hi']['hit_frac'], p['by_hi']['hit_frac']), 2)}")
    L.append("\n[덤불마다]  번호 · 든 양 평균 · 턱 이상 스텝 몫 · 들어간 몫 · 뜯긴 스텝 몫 · 곁 머릿수 · 먼 곁 머릿수 · 곁에서 맞음(스텝당)")
    for q in sorted(res["per_bush"], key=lambda q: -q["hi_frac"]):
        L.append(f"  {q['k']:3d} · {q['left_mean']:6.3f} · {q['hi_frac']:.3f} · {q['in_share']:.3f} · {q['eat_step_frac']:.3f} · {q['n_reach']:5.2f} · {q['n_far']:5.2f} · {q['hits_near_per_step']:.4f}")
    return "\n".join(L)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--knee", type=float, default=None, help="줄을 가를 든 양(기본: 설정의 bush_commons_knee, 0이면 0.5)")
    ap.add_argument("--hit-window", type=int, default=20)
    ap.add_argument("--far", type=float, default=10.0, help="먼 곁으로 칠 거리")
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
    res = watch(world, a.steps, a.knee, a.hit_window, a.far)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 (체크포인트 열기 제외) · 스텝당 {res['seconds'] / max(res['steps'], 1):.3f}초")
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
