"""둘째 창 읽기 — 기준: develop 기록 '차례 1ⓐ 덧 … 둘째 창의 읽는 법'."""
import json
import sys
from pathlib import Path

ROOT, RUNS = Path(sys.argv[1]), Path(sys.argv[2])     # 작업 폴더 · runs/retaliation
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
    return s + (f" t {v['t']:+.2f} p {v['p']:.3f})" if "t" in v else ")")


allv = []
for name in ("meas-b", "meas-a"):
    wins = {}
    for r in ("r1", "r2"):
        j = json.loads((RUNS / r / f"{name}.json").read_text())
        wins[r] = j
        segs, blocks = j["segments"], j["blocks"]
        print(f"\n== {name} {r}: 스텝 {j['start_step'] + j['burn']} ~ {j['end_step']} · 되짚기 비 {j['hit_match']:.4f} · 낱말 {j['verdict']['main'][:16]} / 덧 {j['verdict']['notes']}")
        print("  토막 ep_n/brain_hit/D imp: " + " · ".join(f"{sg['ep_n']}/{sg['brain_hit']:.2f}/{sg['d']['imp']:+.4f}" for sg in segs))
        for label, flt in (("모두", lambda ev: True), ("o 충동 해", lambda ev: not ev[1])):
            for sel in ("imp", "any", "brain", "stay"):
                evs = [ev for b in blocks for ev in b["tri"] if flt(ev)]
                pp = rt.perm_test(evs, SEL[sel])
                per = [rt.event_d([ev for ev in b["tri"] if flt(ev)], SEL[sel])["d"] for b in blocks]
                print(f"  [{label} · v {sel}] 일화 {pp['n']} · D {m(per)} · 순열 p {pp['p']:.4f}(v묶음 {pp['p_v']:.4f}) · 잰 {pp['obs']:.0f} 기대 {pp['exp']:.1f} · k쪽 {pp['ret_k']}")
        n_o = sum(len(b["tri"]) for b in blocks)
        n_k = sum(b["tri_re"]["k_n"] for b in blocks)
        nn_o = sum(b["geo"]["o_tri"]["nn"][0] for b in blocks)
        nn_k = sum(b["geo"]["k_tri"]["nn"][0] for b in blocks)
        sn_o = sum(b["geo"]["o_tri"]["nn"][1] for b in blocks)
        sn_k = sum(b["geo"]["k_tri"]["nn"][1] for b in blocks)
        ro = sum(1 for b in blocks for ev in b["tri"] if ev[2] & SEL["imp"])
        rk = sum(1 for b in blocks for ev in b["tri"] for q in ev[3] if q & SEL["imp"])
        print(f"  ㉰ 짝 o {n_o} k {n_k} · Q 비 {(nn_o / n_o) / (nn_k / n_k):.3f}(살아남기 {(sn_o / n_o) / (sn_k / n_k):.3f}) · 친 짝 o {ro} k {rk}"
              f" · P 비 {(ro / n_o) / (rk / n_k):.3f} · r 비 {(ro / nn_o) / (rk / nn_k):.3f}")
        allv.append((name, r, ro, rk, nn_o, nn_k))
        sm = j["summary"]
        print(f"  서술: Δ_반사 {rt._fmt(sm['reflex_d'])} · L_맞음(100) {rt._fmt(sm['leave_hit']['100'])} · L(100) {rt._fmt(sm['leave']['100'])}"
              f" · D any {rt._fmt(sm['d']['any'])} · 뇌 해 몫 {rt._fmt(sm['brain_hit'], 3)} · 재회 맞받아침 o {j['pooled']['re']['ret_o']} k {j['pooled']['re']['ret_k']}")
    both = [ev for r in wins.values() for b in r["blocks"] for ev in b["tri"]]
    for sel in ("imp", "any"):
        pp = rt.perm_test(both, SEL[sel])
        per = [rt.event_d(b["tri"], SEL[sel])["d"] for r in wins.values() for b in r["blocks"]]
        print(f"  ** {name} 두 창 모음 [v {sel}] 일화 {pp['n']} · 토막 열둘 D {m(per)} · 순열 p {pp['p']:.4f} · 잰 {pp['obs']:.0f} 기대 {pp['exp']:.1f}")
tri = []
segd = {"imp": [], "any": []}
for name in ("meas-b", "meas-a"):
    for r in ("r1", "r2"):
        j = json.loads((RUNS / r / f"{name}.json").read_text())
        tri += [ev for b in j["blocks"] for ev in b["tri"]]
        for sel in segd:
            segd[sel] += [sg["d"][sel] for sg in j["segments"]]
for sel in ("imp", "any"):
    pp = rt.perm_test(tri, SEL[sel])
    pe = rt.event_d(tri, SEL[sel])
    print(f"\n** 창 넷 모음 [v {sel}] 일화 {pp['n']} · 모은 D {pe['d']:+.4f}(R_o {pe['r_o']:.4f} R_k {pe['r_k']:.4f}) · 토막 스물넷 D {m(segd[sel])} · 순열 p {pp['p']:.4f} · 잰 {pp['obs']:.0f} 기대 {pp['exp']:.1f}")
ro, rk, no, nk = (sum(v[i] for v in allv) for i in (2, 3, 4, 5))
print(f"** 창 넷 기회당 침 비 {(ro / no) / (rk / nk):.3f} (o {ro} / {no:.0f} · k {rk} / {nk:.0f})")
