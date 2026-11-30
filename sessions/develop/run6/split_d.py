"""되풀이 세계의 D > 0 가르기 — json만 읽는다(기준: develop 기록 '차례 1ⓐ 덧' 절)."""
import json
import math
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])          # 작업 폴더
RUNS = Path(sys.argv[2])          # runs/retaliation/r1
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
import retaliation as rt  # noqa: E402
import phase_sync as ps  # noqa: E402

SEL = rt.SEL


def m(vals):
    v = rt.with_t(ps.msd(vals, True))
    if v.get("mean") is None:
        return "—"
    s = f"{v['mean']:+.4f} ± {v.get('sd', 0):.4f} ({'가름' if v.get('split') else '못 가름'} {v.get('pos')}/{v.get('n')}양"
    if "t" in v:
        s += f" t {v['t']:+.2f} p {v['p']:.3f}"
    return s + ")"


for name in ("meas-b", "meas-a"):
    j = json.loads((RUNS / f"{name}.json").read_text())
    segs, blocks = j["segments"], j["blocks"]
    print(f"\n===== {name} =====")
    print("㉮ 토막별  ep_n  brain_hit  tri_n | D any  imp  brain  stay  soon  re | reflex_d  reflex_hit")
    for i, sg in enumerate(segs):
        d = sg["d"]
        print(f"  {i + 1}: {sg['ep_n']:6d} {sg['brain_hit']:.3f} {sg['tri_n']:5d} | {d['any']:+.4f} {d['imp']:+.4f} {d['brain']:+.4f} {d['stay']:+.4f}"
              f" {d['soon']:+.4f} {d['re']:+.4f} | {sg['reflex_d']:+.4f} {sg['reflex_hit']:.4f}")
    imp = [sg["d"]["imp"] for sg in segs]
    print(f"  D imp 앞 셋 평균 {sum(imp[:3]) / 3:+.4f} · 뒤 셋 평균 {sum(imp[3:]) / 3:+.4f}")

    print("㉯ 친 개체의 해 꼴로 가르기 (v의 침: imp / any / brain)")
    for label, flt in (("o 충동 해", lambda ev: not ev[1]), ("o 뇌 해", lambda ev: ev[1]),
                       ("아는 사이", lambda ev: ev[0]), ("낯선 사이", lambda ev: not ev[0]), ("모두", lambda ev: True)):
        for sel in ("imp", "any", "brain", "stay"):
            per = [rt.event_d([ev for ev in b["tri"] if flt(ev)], SEL[sel]) for b in blocks]
            pooled = [ev for b in blocks for ev in b["tri"] if flt(ev)]
            pp = rt.perm_test(pooled, SEL[sel])
            pe = rt.event_d(pooled, SEL[sel])
            print(f"  [{label} · v {sel}] 일화 {pp['n']} · D {m([p['d'] for p in per])} · 모은 R_o {pe['r_o']:.4f} R_k {pe['r_k']:.4f}"
                  f" · 순열 p {pp['p']:.4f}(v묶음 {pp['p_v']:.4f}) · 잰 {pp['obs']:.0f} 기대 {pp['exp']:.1f} · k쪽 {pp['ret_k']}")

    print("㉰ 기회당 비율(어림)")
    tot = {k: 0.0 for k in ("n_o", "n_k", "nn_o", "nn_k", "sn_o", "sn_k")}
    ret = {s: [0, 0] for s in ("imp", "any", "brain", "stay")}
    per_r = {s: [] for s in ret}
    for b in blocks:
        n_o, n_k = len(b["tri"]), b["tri_re"]["k_n"]
        nn_o, sn_o = b["geo"]["o_tri"]["nn"]
        nn_k, sn_k = b["geo"]["k_tri"]["nn"]
        for k_, v_ in (("n_o", n_o), ("n_k", n_k), ("nn_o", nn_o), ("nn_k", nn_k), ("sn_o", sn_o), ("sn_k", sn_k)):
            tot[k_] += v_
        for s in ret:
            ro = sum(1 for ev in b["tri"] if ev[2] & SEL[s])
            rk = sum(1 for ev in b["tri"] for q in ev[3] if q & SEL[s])
            ret[s][0] += ro
            ret[s][1] += rk
            per_r[s].append(ro / nn_o - rk / nn_k if nn_o and nn_k else None)
    Qo, Qk = tot["nn_o"] / tot["n_o"], tot["nn_k"] / tot["n_k"]
    So, Sk = tot["sn_o"] / tot["n_o"], tot["sn_k"] / tot["n_k"]
    sho, shk = tot["nn_o"] / tot["sn_o"], tot["nn_k"] / tot["sn_k"]
    print(f"  짝 수 o {tot['n_o']:.0f} · k {tot['n_k']:.0f} · 짝당 기회 Q o {Qo:.3f} · k {Qk:.3f} · 비 {Qo / Qk:.4f}")
    print(f"  함께 산 스냅숏/짝 o {So:.2f} · k {Sk:.2f} · 비 {So / Sk:.4f} / 가장 가까운 이웃인 몫 o {sho:.5f} · k {shk:.5f} · 비 {sho / shk:.4f}")
    for s in ret:
        ro, rk = ret[s]
        Po, Pk = ro / tot["n_o"], rk / tot["n_k"]
        r_o, r_k = ro / tot["nn_o"], rk / tot["nn_k"]
        pr = Po / Pk if Pk else float("nan")
        expl = math.log(Qo / Qk) / math.log(pr) if Pk and pr > 0 and pr != 1 else float("nan")
        print(f"  [v {s}] 친 짝 o {ro} · k {rk} · P o {Po:.4f} k {Pk:.4f} 비 {pr:.3f} · r o {r_o:.5f} k {r_k:.5f} 비 {r_o / r_k if r_k else float('nan'):.3f}"
              f" · 설명된 몫 {expl:+.3f} · 토막별 r_o − r_k {m(per_r[s])}")
