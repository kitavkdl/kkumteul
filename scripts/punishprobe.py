"""닿음 보장 탐침: 되맞으면 덜 치는가(docs/time-split-design.md 2-1 · 짜임과 판정 기준은 거기에 고정).

저장에서 개체를 읽어 A 앞에 상대 B · C를 20스텝씩 번갈아 붙여 놓는다. A는 안 붙들고 A의 치기는 강제하지 않는다.
되침 판(ret)에서는 A가 B를 친 다음 스텝에 B가 A를 친다(실험 자극). 세계 코드 · 설정 기본값 · rng는 안 바꾸고 모듈 함수만 감싼다.

쓰기: punishprobe.py run <코드 폴더> <체크포인트> <시드> <ret|none> <결과 폴더> [--steps N] [--warm N] [--n-a N]
      punishprobe.py report <결과 폴더>
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

PHASE, DIST = 20, 2.3
CHAIN = ("pain", "us_pain", "fear", "delta", "v", "gate", "go_nogo", "am_w", "hp_val", "look")


def run(a):
    sys.path.insert(0, a.code)
    from kkumteul import body as bd, brain2 as b2m, checkpoint as ckpt, human, kernels as k, stages as st
    from kkumteul.config import ACT_ATTACK, Config
    from kkumteul.human_body import HU_SPY
    from kkumteul.run import attack_newly_on

    path, out = Path(a.ckpt), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    old = ckpt.read_config(path)
    new = old.with_overrides([f"seed={a.seed}", "norm_measure=true", "learn_off_frac=0.5"])
    world, cmeta = ckpt.load(path, Config.from_dict(new.to_dict()))
    cfg = world.cfg
    edits = world.calm_new_outputs(cmeta["enlarged_out"][0])
    if attack_newly_on(old, cfg):
        edits += world.calm_attack()
    d = cfg.to_dict()
    print("바뀐 설정:", {key: [getattr(old, key), v] for key, v in d.items() if getattr(old, key) != v})
    print("유전체 손댐:", edits, "· 평생 상태 비움:", cmeta["lifetime_reset"])
    s, ip, fp = world.s, world.ip, world.fp
    L = s.b2_l
    W, H = cfg.world_w, cfg.world_h
    Y = float(s.hum_p[HU_SPY]) or cfg.max_age / 85.0

    world.run(a.warm)
    print(f"데우기 {a.warm}스텝 끝 · 머릿수 {int(s.alive.sum())} · 한 살 {Y:.0f}스텝", flush=True)

    # ---- A(켬 · 끔 반반 · 서로 12 넘게 떨어짐)와 상대 B · C ----
    ok = (s.alive & (s.age >= 15 * Y) & (s.age < 55 * Y) & (s.hm_by == 0) & (s.hm_hold == 0)
          & (s.gr_by == 0) & (s.energy > 0))
    order = np.random.default_rng(a.seed).permutation(np.flatnonzero(ok))
    half = [0, 0]
    As = []
    for i in order:
        g = int(s.learn_off[i] != 0)
        dx = s.x[As] - s.x[i]
        dy = s.y[As] - s.y[i]
        dx -= W * np.round(dx / W)
        dy -= H * np.round(dy / H)
        if half[g] < a.n_a // 2 and (not As or (dx * dx + dy * dy).min() > 144.0):
            As.append(int(i))
            half[g] += 1
    rest = [int(i) for i in order if int(i) not in set(As)]
    n = min(len(As), len(rest) // 2)
    A = np.array(As[:n])
    P = np.array(rest[:2 * n]).reshape(n, 2)          # [:, 0] = B, [:, 1] = C
    print(f"적격 {len(order)} · A {n}(배움 켬 {int((s.learn_off[A] == 0).sum())} · 끔 {int((s.learn_off[A] != 0).sum())})", flush=True)
    idA, idP = s.ids[A].copy(), s.ids[P].copy()
    home_x, home_y, e0 = s.x[P].copy(), s.y[P].copy(), s.energy[P].copy()
    offA = (s.learn_off[A] != 0).copy()
    for p in P.ravel():
        if s.gr_hold[p] > 0:
            k.ungrab(s, p)
    is_A = np.zeros(len(s.ids), bool)

    T = a.steps
    rec = {key: np.zeros((T, n), np.int8) for key in ("valid", "cur", "awake", "cmd", "hit", "hit_other", "pend", "got")}
    rec.update({key: np.zeros((T, n), np.float32) for key in ("energy",) + CHAIN})
    pend = np.zeros(n, bool)
    now = {"i": 0, "valid": np.ones(n, bool), "cur": np.zeros(n, int)}
    inject = 0.0
    bad_off = 0

    def alive_now():
        va = s.alive[A] & (s.ids[A] == idA)
        vp = s.alive[P] & (s.ids[P] == idP)
        return va & vp.all(axis=1), va, vp

    def place():
        v, _, vp = alive_now()
        now["valid"] = v
        for j in range(n):
            ai = A[j]
            for side in range(2):
                p = P[j, side]
                if not vp[j, side]:
                    continue
                if v[j] and side == now["cur"][j]:
                    h = s.heading[ai]
                    s.x[p] = (s.x[ai] + DIST * np.cos(h)) % W
                    s.y[p] = (s.y[ai] + DIST * np.sin(h)) % H
                    s.heading[p] = (h + np.pi) % (2 * np.pi)
                else:
                    if s.gr_by[p] > 0:
                        k.ungrab(s, s.gr_by[p] - 1)
                    s.x[p], s.y[p] = home_x[j, side], home_y[j, side]

    _act = bd.body_act

    def body_act(t, s_, fp_, ip_, basal):
        _act(t, s_, fp_, ip_, basal)
        _, va, vp = alive_now()
        is_A[:] = False
        is_A[A[va]] = True
        s.act[~is_A, ACT_ATTACK] = 0.0                    # A가 아닌 개체는 안 친다(던지기 · 알 먹기까지 덮는다)
        col = int(s.aim_p[st.AP_GRAB_COL]) if cfg.aim_grab else -1
        if col >= 0:
            s.act[P[vp], col] = 0.0                       # 상대는 안 붙잡는다

    bd.body_act = body_act

    _attack = st.attack

    def attack(t, s_, fs_, isp_):
        i = now["i"]
        cur = now["cur"]
        Q = P[np.arange(n), cur]
        rec["cmd"][i] = s.act[A, ACT_ATTACK] > 0.0        # A의 제 뜻(강제 전)
        rec["awake"][i] = s.asleep[A] <= 0.0
        place()
        v = now["valid"]
        if a.arm == "ret":
            for j in np.flatnonzero(pend & v):
                b = P[j, 0]
                s.act[b, ACT_ATTACK] = 1.0
                s.thr[b, :] = -1
        mask = np.zeros(len(s.ids), bool)
        mask[A[v]] = True
        mask[Q[v]] = True
        grid = (fp[k.P_INV_CELL], int(ip[k.Q_GW]), int(ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)
        k.build_grid(s.x, s.y, mask & s.alive, *grid)
        _attack(t, s_, fs_, isp_)
        full = s.alive
        if (not ip[k.Q_SOC]) and cfg.hum_carry_infant and s.hum_p[human.HU_ON] != 0.0 and s.hm_by.any():
            full = s.alive & (s.hm_by == 0)
        k.build_grid(s.x, s.y, full, *grid)               # 좁힌 격자가 뒤 단계로 새지 않게 되돌린다
        hit = v & (s.hit_t[Q] == t) & (s.hitby_t[Q] == t) & (s.hitby_id[Q] == idA)
        rec["valid"][i] = v
        rec["cur"][i] = cur
        rec["pend"][i] = pend & v
        rec["hit"][i] = hit
        rec["hit_other"][i] = v & (s.aim_flag[A] != 0) & ~hit
        got = v & (s.hit_t[A] == t) & (s.hitby_t[A] == t) & (s.hitby_id[A] == idP[:, 0])
        rec["got"][i] = got
        rec["pain"][i] = np.where(s.hit_t[A] == t, s.hit_amt[A], 0.0)

    st.attack = attack

    nx, nk, nc = int(L[b2m.L_NX]), int(L[b2m.L_NK]), int(L[b2m.L_NC])
    row = b2m.CH_STRIKE * nx
    sc_col = int(s.aim_p[k.AP_SC])
    for i in range(T):
        now["i"] = i
        now["cur"] = np.where(pend, 0, (i // PHASE) % 2)  # 되침 차례가 바뀌는 때와 겹치면 B를 한 스텝 더(두 팔 같음)
        place()
        v = now["valid"]
        live = P[v]
        added = float((e0[v] - s.energy[live]).sum())
        inject += added
        s.ledger[k.L_INJECT] += added
        s.energy[live] = e0[v]                            # 상대의 에너지는 처음 값(명시적 주입 — 장부에 적는다)
        world.run(1)
        b = s.b2[A]
        am, hp = int(L[b2m.K_AM_OUT]), int(L[b2m.K_HP_OUT])
        rec["energy"][i] = s.energy[A]
        rec["fear"][i] = b[:, am]
        rec["us_pain"][i] = b[:, am + 13]
        rec["delta"][i] = b[:, int(L[b2m.K_DELTA])]
        rec["v"][i] = b[:, int(L[b2m.K_V_PREV])]
        rec["gate"][i] = b[:, int(L[b2m.K_GATE]) + b2m.CH_STRIKE]
        kg, kn = int(L[b2m.K_GO]) + row, int(L[b2m.K_NOGO]) + row
        rec["go_nogo"][i] = (b[:, kg:kg + nx] - b[:, kn:kn + nx]).mean(axis=1)
        kw = int(L[b2m.K_AM_W])
        rec["am_w"][i] = np.abs(b[:, kw:kw + 256]).sum(axis=1)       # 아픔 통로의 연합
        rec["hp_val"][i] = b[:, hp + b2m.HO_VAL]
        if sc_col >= 0:
            sec = b[:, sc_col].astype(int) - 1
            seen = s.see_slot[A, np.clip(sec, 0, s.see_slot.shape[1] - 1)]
            rec["look"][i] = (sec >= 0) & (seen == P[np.arange(n), now["cur"]])
        va = alive_now()[1]
        o = offA & va
        if o.any():
            kv, kc = int(L[b2m.K_V_W]), int(L[b2m.K_HP_CA])
            bo = s.b2[A[o]]
            bad_off += int((np.abs(bo[:, kv:kv + nx + nk]).max() > 0) or (np.abs(bo[:, kw:kw + 5 * 256]).max() > 0)
                           or (np.abs(bo[:, kc:kc + b2m.N_CA * b2m.CA_W]).max() > 0) or (np.ptp(bo[:, kg:kg + nx], axis=1).max() > 0)
                           or (np.abs(s.Hin[A[o]]).max() > 0))
        hit_b = (rec["hit"][i] != 0) & (now["cur"] == 0)
        pend[:] = hit_b
        world.drain_events()
        if (i + 1) % max(T // 6, 1) == 0 or i + 1 == T:
            r = {key: rec[key][:i + 1] for key in ("valid", "awake", "cmd", "hit", "pend", "got", "hit_other")}
            print(f"{i + 1}스텝 · 머릿수 {int(s.alive.sum())} · 유효 A {int(v.sum())}/{n} · 깨어 {r['awake'][r['valid'] != 0].mean():.3f}"
                  f" · 치기 명령 {int((r['cmd'] & r['valid']).sum())} · 상대 맞힘 {int(r['hit'].sum())} · 딴 데 {int(r['hit_other'].sum())}"
                  f" · 되침 차례 {int(r['pend'].sum())} · 되맞음 {int(r['got'].sum())} · 끔 배운 값 어긋남 {bad_off} · 주입 {inject:.1f}", flush=True)
            np.savez_compressed(out / f"s{a.seed}-{a.arm}.npz", off=offA, bad_off=bad_off, pop=int(s.alive.sum()), steps=i + 1,
                                **{key: x[:i + 1] for key, x in rec.items()})


def report(a):
    out = Path(a.out)
    res = {}
    for f in sorted(out.glob("s*-*.npz")):
        seed, arm = f.stem[1:].split("-")
        res[int(seed), arm] = dict(np.load(f))
    seeds = sorted({s for s, _ in res if (s, "ret") in res and (s, "none") in res})
    tot, got, none_cmd = {}, [0, 0], [0, 0]
    for seed in seeds:
        for arm in ("ret", "none"):
            z = res[seed, arm]
            after = np.cumsum((z["hit"] != 0) & (z["cur"] == 0), axis=0)
            after = np.vstack([np.zeros((1, after.shape[1])), after[:-1]]) > 0      # B를 처음 친 다음 스텝부터
            for g, off in ((0, False), (1, True)):
                m = z["off"] == off
                base = (z["valid"] != 0) & (z["awake"] != 0) & after & m[None, :]
                for side in (0, 1):
                    q = base & (z["cur"] == side)
                    tot[seed, arm, g, side] = (int(z["cmd"][q].sum()), int(q.sum()))
                v = (z["valid"] != 0) & m[None, :]
                if arm == "ret":
                    got[g] += int(z["got"][v].sum())
                    forced = int((z["pend"][v] != 0).sum())
                    extra = f" · 강제 되침이 맞은 몫 {z['got'][v].sum() / max(forced, 1):.3f}({forced})"
                else:
                    none_cmd[g] += tot[seed, arm, g, 0][0]
                    extra = ""
                print(f"시드 {seed} {arm} 배움 {'끔' if off else '켬'}: A {int(m.sum())} · 끝까지 산 {int(z['valid'][-1][m].sum())}"
                      f" · 에너지 {z['energy'][v].mean():.2f} · 깨어 {z['awake'][v].mean():.3f}{extra}"
                      f" · B 앞 {tot[seed, arm, g, 0]} · C 앞 {tot[seed, arm, g, 1]}")
            print(f"  머릿수 {int(z['pop'])} · 스텝 {int(z['steps'])} · 끔 배운 값 어긋남 {int(z['bad_off'])}")
        x, y = res[seed, "ret"], res[seed, "none"]
        first = np.flatnonzero((x["pend"] != 0).any(axis=1))
        t0 = int(first[0]) if len(first) else len(x["energy"])
        print(f"  짝 확인: 첫 되침({t0}스텝) 앞의 A 에너지가 두 판에서 같은가 {np.array_equal(x['energy'][:t0], y['energy'][:t0])}")

    def rate(seed_list, arm, g, side):
        c = sum(tot[s, arm, g, side][0] for s in seed_list)
        d = sum(tot[s, arm, g, side][1] for s in seed_list)
        return c / d if d else float("nan")

    def effect(seed_list, which):
        def r(arm, g):
            return rate(seed_list, arm, g, 0) - (rate(seed_list, arm, g, 1) if which else 0.0)
        return (r("ret", 0) - r("none", 0)) - (r("ret", 1) - r("none", 1))

    if not seeds:
        print("두 팔이 다 있는 시드가 없다")
        return
    print(f"\n못 가름 확인: 되맞음 켬 {got[0]} · 끔 {got[1]} / 없음 판 B 앞 치기 명령 켬 {none_cmd[0]} · 끔 {none_cmd[1]} (각 150 이상이어야)")
    base = rate(seeds, "none", 0, 0)
    for which, label in ((0, "㉠ 되맞으면 덜 치는가"), (1, "㉡ 상대를 가리는가")):
        each = [effect([s], which) for s in seeds]
        groups = [effect(list(g), which) for g in np.array_split(seeds, min(3, len(seeds)))]   # 시드 셋이면 시드별과 같다
        all_ = effect(seeds, which)
        yes = all(e < 0 for e in groups) and abs(all_) >= 0.1 * base
        print(f"{label}: 시드별 {[round(float(e), 5) for e in each]} · 묶음 셋 {[round(float(e), 5) for e in groups]}"
              f" · 합 {all_:.5f} · r(없음 · 켬) {base:.5f} → {'약하게 있음' if yes else '약하게 없음'}")
    for g, label in ((0, "켬"), (1, "끔")):
        for arm in ("ret", "none"):
            for side, name in ((0, "B"), (1, "C")):
                print(f"  r 배움 {label} {arm} {name}: {rate(seeds, arm, g, side):.5f}")
    print("\n사슬 중간값(되침 차례 스텝 기준 0 ~ 3스텝 뒤 평균):")
    for g, label in ((0, "켬"), (1, "끔")):
        for arm in ("ret", "none"):
            vals = {key: np.zeros(4) for key in CHAIN}
            cnt = np.zeros(4)
            for seed in seeds:
                z = res[seed, arm]
                ts, js = np.nonzero((z["pend"] != 0) & (z["off"] == bool(g))[None, :])
                for lag in range(4):
                    m = ts + lag < len(z["valid"])
                    t, j = ts[m] + lag, js[m]
                    ok = z["valid"][t, j] != 0
                    cnt[lag] += ok.sum()
                    for key in CHAIN:
                        vals[key][lag] += z[key][t[ok], j[ok]].sum()
            print(f" 배움 {label} {arm} n={cnt.astype(int).tolist()}")
            for key in CHAIN:
                print(f"   {key}: {[round(float(x), 4) for x in vals[key] / np.maximum(cnt, 1)]}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="what", required=True)
    r = sub.add_parser("run")
    for name in ("code", "ckpt"):
        r.add_argument(name)
    r.add_argument("seed", type=int)
    r.add_argument("arm", choices=("ret", "none"))
    r.add_argument("out")
    r.add_argument("--steps", type=int, default=3000)
    r.add_argument("--warm", type=int, default=200)
    r.add_argument("--n-a", type=int, default=100)
    p = sub.add_parser("report")
    p.add_argument("out")
    a = ap.parse_args()
    {"run": run, "report": report}[a.what](a)
