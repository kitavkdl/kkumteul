"""말 부위(brain2_lang)에서 들은 낱말 뒤 듣는 쪽 행동이 바뀌는가 — 낱말마다 듣는 쪽이 말한 쪽에게 다가가나 · 치나 · 먹나 · 되받아 말하나를 읽는 도구.

체크포인트를 열어 N스텝 더 돌리며 읽는다. 세계의 동작 · 난수는 바꾸지 않는다(누가 쳤나 hitby_*가 안 적히는 세계면 계수기 norm_measure만 켠다).
듣기 커널(_hear_par)을 감싸 "누가 누구에게서 무슨 낱말을 들었나"를 스텝마다 그대로 받아 적는다(엔진의 듣기와 같은 값 — 다시 계산하지 않는다).
떠올림을 끈 대조 판(lang_hear_tie=0)에도 똑같이 돌려 견준다 — 낱말의 효과는 켬 판 − 대조 판의 차로 읽는다.

    python scripts/hearwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 3000] [--code <코드 사본 폴더>] [--set 이름=값 ...] [--out 결과.json]

읽는 것(들음 한 번 = 듣는 개체 L이 스텝 t에 말한 개체 S의 낱말 w를 들음)
  ① 거리: L–S 거리의 바뀜(t+5 · t+20 − 들을 때) · 다가간 몫(줄어든 몫). 둘 다 살아 있을 때만.
  ② 치기: L이 S를 (t, t+20]에 친 몫 · S가 L을 친 몫. "그 전 20스텝에 L이 S를 쳤다"(S가 맞은 쪽 — 맞은 쪽이 한 말)로 가른 줄도.
  ③ 먹기: L이 (t, t+5]에 먹은 몫.
  ④ 되받음: L이 다음 스텝에 낸 낱말(같은 낱말 되풀이 몫 · 위 셋).
"""
import argparse
import collections
import json
import sys
import time
from pathlib import Path

import numpy as np

HZ = (5, 20)          # 거리를 보는 지평
HIT_W = 20            # 치기를 보는 창
EAT_W = 5
PRIOR_W = 20          # "그 전에 쳤다"를 보는 창


def wdiff(d, size):
    """둥근 세계에서 가장 짧은 차이."""
    return d - size * np.round(d / size)


class Acc:
    """낱말 하나(또는 묶음)의 누계."""

    def __init__(self):
        self.n = 0
        self.dd = {k: [0, 0.0, 0] for k in HZ}      # 센 수 · Δd 합 · 다가간 수
        self.hit_ls = self.hit_sl = self.ate = 0
        self.n_hit = self.n_ate = 0
        self.echo = 0
        self.n_reply = 0
        self.reply = collections.Counter()

    def out(self, words):
        r = {"n": self.n}
        for k in HZ:
            c, s, a = self.dd[k]
            r[f"dd{k}"] = s / c if c else None
            r[f"near{k}"] = a / c if c else None
            r[f"n_dd{k}"] = c
        r["n_hit"] = self.n_hit
        r["hit_ls"] = self.hit_ls / self.n_hit if self.n_hit else None
        r["hit_sl"] = self.hit_sl / self.n_hit if self.n_hit else None
        r["ate5"] = self.ate / self.n_ate if self.n_ate else None
        r["reply_frac"] = self.n_reply / self.n if self.n else None
        r["echo"] = self.echo / self.n_reply if self.n_reply else None
        r["reply_top"] = [(words[w], c / self.n_reply) for w, c in self.reply.most_common(3)] if self.n_reply else []
        return r


def watch(world, steps, lg, words):
    cfg = world.cfg
    if not getattr(cfg, "brain2_lang", False):
        raise ValueError("말 부위(brain2_lang)가 꺼진 세계다")
    if cfg.conflict_enabled and not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    W, H = float(cfg.world_w), float(cfg.world_h)
    cap = {}
    orig = lg._hear_par

    def wrap(*a):
        orig(*a)
        ids, said, hf, hd = a[4], a[6], a[-2], a[-1]
        li = np.flatnonzero(hf >= 0)
        cap["L"] = np.array(ids[li], dtype=np.int64)
        cap["S"] = np.array(ids[hf[li]], dtype=np.int64)
        cap["w"] = np.array(said[hf[li]], dtype=np.int64) - 1
        cap["d"] = np.sqrt(np.array(hd[li], dtype=np.float64))

    lg._hear_par = wrap
    ks = int(s.b2_l[lg.K_LANG_S])
    has_ate = hasattr(s, "ate")
    hits = {}            # t → {(때린 id,맞은 id)}
    ate = {}             # t → {먹은 id}
    said_by = {}         # t → {id: 낱말}
    events = {}          # t → (L, S, w, d0, prior)
    acc = collections.defaultdict(Acc)
    pops = []
    t0 = int(world.step_no)
    try:
        for _ in range(int(steps)):
            tb = int(world.step_no)
            cap.clear()
            world.step()
            t = tb
            a = s.alive
            ids = np.asarray(s.ids)
            pops.append(int(a.sum()))
            m = a & (s.hitby_t >= tb) & (s.hitby_own == ids)
            hits[t] = set(zip(s.hitby_id[m].tolist(), ids[m].tolist()))
            if has_ate:
                ate[t] = set(ids[a & (np.asarray(s.ate) > 0)].tolist())
            sw = np.asarray(s.b2[:, ks + lg.LS_SAID])
            sm = a & (sw > 0)
            said_by[t] = dict(zip(ids[sm].tolist(), (sw[sm].astype(np.int64) - 1).tolist()))
            # 들음(이 스텝의 듣기 — 지난 스텝에 낸 말)
            if "L" in cap and len(cap["L"]):
                L, S = cap["L"], cap["S"]
                prior = np.array([any((l, s_) in hits.get(u, ()) for u in range(t - PRIOR_W, t)) for l, s_ in zip(L.tolist(), S.tolist())], dtype=bool)
                events[t] = (L, S, cap["w"], cap["d"], prior)
            # 지평에 닿은 들음 읽기
            order = np.argsort(ids[a])
            sid = ids[a][order]
            sx, sy = np.asarray(s.x)[a][order], np.asarray(s.y)[a][order]

            def pos(q):
                j = np.searchsorted(sid, q)
                j = np.minimum(j, len(sid) - 1)
                ok = sid[j] == q
                return ok, sx[j], sy[j]

            for k in HZ:
                ev = events.get(t - k)
                if ev is None:
                    continue
                L, S, w, d0, prior = ev
                okl, lx, ly = pos(L)
                oks, qx, qy = pos(S)
                ok = okl & oks
                d1 = np.hypot(wdiff(lx - qx, W), wdiff(ly - qy, H))
                dd = d1 - d0
                for i in np.flatnonzero(ok):
                    for key in (int(w[i]), -1):
                        c = acc[key].dd[k]
                        c[0] += 1; c[1] += dd[i]; c[2] += dd[i] < 0
            # 되받음(한 스텝 뒤)
            ev = events.get(t - 1)
            if ev is not None:
                L, S, w, d0, prior = ev
                sb = said_by[t]
                for l, wi in zip(L.tolist(), w.tolist()):
                    for key in (wi, -1):
                        A = acc[key]
                        A.n += 1
                        r = sb.get(l)
                        if r is not None:
                            A.n_reply += 1; A.reply[r] += 1; A.echo += r == wi
            ev = events.get(t - EAT_W)
            if ev is not None and has_ate:
                L, S, w, d0, prior = ev
                for l, wi in zip(L.tolist(), w.tolist()):
                    e = any(l in ate.get(u, ()) for u in range(t - EAT_W + 1, t + 1))
                    for key in (wi, -1):
                        acc[key].n_ate += 1; acc[key].ate += e
            ev = events.get(t - HIT_W)
            if ev is not None:
                L, S, w, d0, prior = ev
                rng_u = range(t - HIT_W + 1, t + 1)
                for l, s_, wi, pr in zip(L.tolist(), S.tolist(), w.tolist(), prior.tolist()):
                    hls = any((l, s_) in hits.get(u, ()) for u in rng_u)
                    hsl = any((s_, l) in hits.get(u, ()) for u in rng_u)
                    keys = (wi, -1, ("pr", wi), ("pr", -1)) if pr else (wi, -1)
                    for key in keys:
                        A = acc[key]
                        A.n_hit += 1; A.hit_ls += hls; A.hit_sl += hsl
            # 지난 기록 버리기
            for dct in (hits, ate, said_by, events):
                for u in [u for u in dct if u < t - 2 * HIT_W - PRIOR_W]:
                    del dct[u]
    finally:
        lg._hear_par = orig
    names = list(words) + ["(전부)"]

    def nm(key):
        if isinstance(key, tuple):
            return "맞은쪽:" + nm(key[1])
        return names[key] if key >= 0 else "(전부)"

    res = {"steps": int(steps), "t0": t0, "pop_mean": float(np.mean(pops)), "has_ate": has_ate,
           "words": {nm(k): v.out(words) for k, v in acc.items()}}
    return res


def _f(v, d=3):
    return "-" if v is None else f"{v:.{d}f}"


def table(res) -> str:
    out = [f"스텝 {res['steps']} · 평균 머릿수 {res['pop_mean']:.0f}",
           "낱말        들음(맞은쪽 줄은 침 창 수)",
           "낱말        들음   Δd5    Δd20   다가감20  L→S침20  S→L침20  먹음5   되받음  같은말  되받은 위 셋"]
    rows = sorted(res["words"].items(), key=lambda kv: -kv[1]["n"])
    for name, r in rows:
        if r["n"] < 30 and not name.startswith("맞은쪽"):
            continue
        n_show = r["n"] if r["n"] else r["n_hit"]
        out.append(f"{name:<10} {n_show:6d} {_f(r['dd5'], 2):>6} {_f(r['dd20'], 2):>6} {_f(r['near20']):>8} {_f(r['hit_ls'], 4):>8} {_f(r['hit_sl'], 4):>8} "
                   f"{_f(r['ate5']):>6} {_f(r['reply_frac']):>7} {_f(r['echo']):>6}  " + " ".join(f"{w} {c:.2f}" for w, c in r["reply_top"]))
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=3000)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import brain2_lang as lg
    from kkumteul import checkpoint as ckpt
    from kkumteul.lexicon import WORDS
    p = Path(a.path)
    if p.is_dir():
        p = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)[-1][1]
    world, meta = ckpt.load(p)
    if a.set:
        world.set_config(world.cfg.with_overrides(list(a.set)))
    t_start = time.time()
    res = watch(world, a.steps, lg, WORDS)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), "seconds": round(time.time() - t_start, 1), **res}
    print(table(res))
    print(f"\n읽기 걸린 시간 {res['seconds']}초 · 스텝당 {res['seconds'] / max(res['steps'], 1):.3f}초")
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
        print(f"저장: {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
