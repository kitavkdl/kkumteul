"""진화 갈래 판정 — 실행 전에 적어 둔 기준을 그대로 셈한다(시뮬레이션 없음, 결과 파일만 읽음).

    python wayfinder/stage2-4/branch_judge.py button runs/button-evo
    python wayfinder/stage2-4/branch_judge.py button-whole runs/button-ext/whole
    python wayfinder/stage2-4/branch_judge.py convention runs/convention
    python wayfinder/stage2-4/branch_judge.py convention2 runs/convention2
    python wayfinder/stage2-4/branch_judge.py convention-anti runs/convention-anti

button     P37 둘째 계단. 갈래 B-a·C-a·B-b·C-b의 `probe-<갈래>.json`(button_probe)과
           `miracle-<갈래>.json`(miracle_probe)을 읽어 가) 끌림이 줄었나 나) 가려서 불신하나 다) 값(서술).
button-whole P37 통째인가 가려서인가. 폴더의 `miracle-<갈래>.json`(새 씨앗 · 회차 30)에서 사건 뒤 1스텝 추력의 짝 차
           ΔN · ΔI(B − C)로 이름을 내고, `natural-<갈래>.json`(meal_response)이 있으면 범위를 좁힌다.
convention P20 관습 첫 계단. 갈래 K-0..K-7·F-0·F-1의 `progress.jsonl`에서 가) 맞춤이 섰나 나) 임의인가,
           연장 규칙, 그리고 있으면 `probe-<갈래>.json`의 길(L·G·P·none).
convention2 P20 관습 둘째 계단. 갈래 E-0..E-5·EF-0·EF-1의 `progress.jsonl`에서 가) 따르게 되나(M),
           `probe-<갈래>.json`(convention.py probe --elder)에서 나) 들어서인가, 다) 갓 뒤집힌 지역(서술), 연장 규칙.
convention-anti P23 역조화 진화 갈래. 갈래 A-0..A-5·AF-0·AF-1 — 둘째 계단 판정에서 M을 어긋남 D = 1 − M으로 바꾼 것.

기준은 `sessions/develop/kkumteul-communication.md`의 설계 절들에 적힌 것이고 여기서 숫자를 바꾸지 않는다.
설계 글이 한 군데 두 갈래로 읽힌다: button 가)의 "둘 다 양이면 늘었다" — 여기서는 "줄었다"와 같은 잣대
(두 짝 모두 양이고 크기 > 판 간 sd의 2배)로 읽는다.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

BUTTON_PAIRS = (("B-a", "C-a"), ("B-b", "C-b"))
TAIL = 100_000            # 관습: 끝 10만 스텝
FIX_HI, FIX_LO = 0.8, 0.2  # 관습 나): 양·음으로 굳음
HARD_A = 0.9               # 관습 가) 서술: "굳었다"
FIRST_END = 500_000        # 관습: 연장 규칙은 50만 스텝의 첫 판정에서만 본다(연장한 100만 값은 그대로 판정)
FOLLOW_MIN = 0.55          # 둘째 계단 가): 놀이 갈래 평균 M의 하한(임시 결정, 실행 전에 적음)
FOLLOW_CLEAR = 0.75        # 둘째 계단 가) 서술: "뚜렷이 따른다"
PRED_M = (0.60, 0.85)      # 둘째 계단: 실행 전에 적은 예측 구간(놀이 여섯의 평균 M)
CONV2_PLAY = [f"E-{i}" for i in range(6)]
CONV2_FLAT = ["EF-0", "EF-1"]
ANTI_PLAY = [f"A-{i}" for i in range(6)]
ANTI_FLAT = ["AF-0", "AF-1"]
PRED_D = (0.51, 0.55)      # 역조화: 띄우기 전에 적은 예측 구간(놀이 여섯의 평균 D)
LISTEN_MIN = 0.05          # 탐침 keep − perm의 크기 문턱(convention.py의 값과 같다)
PROBE2 = {"seed": 7300, "steps": 2000, "warm": 200, "reps": 6}   # 둘째 계단 나): 설계 글에 적힌 탐침


def stat(xs) -> dict:
    x = np.array(xs, dtype=float)
    sd = float(x.std(ddof=1)) if len(x) > 1 else math.nan
    return {"mean": float(x.mean()), "sd": sd, "distinct": bool(len(x) > 1 and abs(x.mean()) > 2.0 * sd),
            "per_rep": x.tolist()}


def ratio(size: float, sd: float) -> float:
    """크기 ÷ sd (sd가 0이면 무한대)."""
    return abs(size) / sd if sd > 0 else math.inf


# ---------- P37 둘째 계단 ----------
def button_a(d_b: dict, d_c: dict) -> dict:
    """d_b·d_c: 짝 이름 → 탐침 씨앗 순서의 끌림 d 여섯 값. Δ = d(B) − d(C)."""
    pairs = {k: stat(np.array(d_b[k]) - np.array(d_c[k])) for k in d_b}
    neg = all(p["distinct"] and p["mean"] < 0 for p in pairs.values())
    pos = all(p["distinct"] and p["mean"] > 0 for p in pairs.values())
    return {"pairs": pairs, "verdict": "줄었다(불신)" if neg else "늘었다" if pos else "가를 수 없음"}


def button_b(i_distinct: dict, nvc_distinct: dict, i_mean: dict | None = None, nvc_mean: dict | None = None) -> str:
    """갈래 이름 → 1스텝 추력에서 I(상호작용)·NvC(두 단서를 다 준 끼니)가 구별되는가.
    두 조건이 함께 참이면 설계 글에 먼저 적힌 "가려서 불신"으로 읽는다.
    i_mean·nvc_mean(평균)을 주면 방향도 본다(300만 연장 판정 전에 덧붙인 풀이): I가 B 둘에서 구별돼도 진짜 끼니 반응
    NvC와 부호가 같을 때(진짜 끼니에 더 크게 반응)만 "가려서 불신"이고, 아니면 "가린다(방향 반대)"."""
    bs = [k for k in i_distinct if k.startswith("B")]
    cs = [k for k in i_distinct if k.startswith("C")]
    if all(i_distinct[k] for k in bs) and not any(i_distinct[k] for k in cs):
        if i_mean is not None and nvc_mean is not None and not all(i_mean[k] * nvc_mean[k] > 0 for k in bs):
            return "가린다(방향 반대)"
        return "가려서 불신"
    if all(nvc_distinct[k] for k in cs) and not any(nvc_distinct[k] for k in bs):
        return "통째로 불신"
    return "가를 수 없음"


# ---------- P37 통째인가 가려서인가 ----------
def _all(pairs: dict, sign: int) -> bool:
    return all(p["distinct"] and p["mean"] * sign > 0 for p in pairs.values())


def button_whole(nvc_b: dict, nvc_c: dict, i_b: dict, i_c: dict, nat_b: dict | None = None,
                 nat_c: dict | None = None) -> dict:
    """짝 이름 → 탐침 씨앗 순서의 여섯 값(사건 뒤 1스텝 추력의 NvC · I, 자연 끼니의 D). 차는 모두 B − C.
    대조 둘의 NvC가 음으로 갈려야 읽는다. ΔN이 두 짝 모두 양으로 갈리면 "통째 쪽", ΔI가 두 짝 모두 음으로 갈리면 "가려서 쪽".
    자연 끼니 자료가 있고 이름에 통째가 들면 범위(scope)를 붙인다."""
    dn = {k: stat(np.array(nvc_b[k]) - np.array(nvc_c[k])) for k in nvc_b}
    di = {k: stat(np.array(i_b[k]) - np.array(i_c[k])) for k in i_b}
    out = {"dN": dn, "dI": di, "nvc_c": {k: stat(v) for k, v in nvc_c.items()}}
    if not _all(out["nvc_c"], -1):
        out["verdict"] = "가를 수 없음(대조의 끼니 반응이 안 섬)"
        return out
    whole, sel = _all(dn, +1), _all(di, -1)
    if whole and sel:
        out["verdict"] = "통째로 줄고 그 위에 가린다"
    elif whole:
        out["verdict"] = "통째 쪽"
    elif sel:
        out["verdict"] = "가려서 쪽"
    elif _all(dn, -1):
        out["verdict"] = "진짜 끼니에는 더 느려진다"
    elif _all(di, +1):
        out["verdict"] = "가린다(방향 반대)"
    else:
        out["verdict"] = "가를 수 없음"
    if nat_b is not None and nat_c is not None:
        out["dD"] = {k: stat(np.array(nat_b[k]) - np.array(nat_c[k])) for k in nat_b}
        out["nat_c"] = {k: stat(v) for k, v in nat_c.items()}
        if whole:
            if not _all(out["nat_c"], -1):
                out["scope"] = "심은 끼니에서(자연 끼니 잣대는 안 섬)"
            elif _all(out["dD"], +1):
                out["scope"] = "심은 끼니와 자연 끼니 모두에서"
            else:
                out["scope"] = "심은 끼니에서만: 자연 끼니 앞뒤로는 대조와 못 가른다"
    return out


def cmd_button_whole(a) -> int:
    names = [n for pair in BUTTON_PAIRS for n in pair]
    mir = {n: json.loads((a.dir / f"miracle-{n}.json").read_text()) for n in names}
    seeds = {n: [r["seed"] for r in mir[n]["reps"]] for n in names}
    if len({tuple(v) for v in seeds.values()}) != 1:
        print(f"심은 끼니 탐침의 씨앗이 갈래마다 다르다: {seeds}", file=sys.stderr)
        return 2
    t = {n: mir[n]["summary"]["thrust@1"] for n in names}
    per = lambda key: ({b: t[b][key]["per_rep"] for b, _ in BUTTON_PAIRS}, {b: t[c][key]["per_rep"] for b, c in BUTTON_PAIRS})
    nat_b = nat_c = None
    nat = {n: a.dir / f"natural-{n}.json" for n in names}
    if all(p.exists() for p in nat.values()):
        nj = {n: json.loads(nat[n].read_text()) for n in names}
        nseeds = {n: [r["seed"] for r in nj[n]["reps"]] for n in names}
        if len({tuple(v) for v in nseeds.values()}) != 1:
            print(f"자연 끼니 탐침의 씨앗이 갈래마다 다르다: {nseeds}", file=sys.stderr)
            return 2
        nat_b = {b: nj[b]["summary"]["D"]["per_rep"] for b, _ in BUTTON_PAIRS}
        nat_c = {b: nj[c]["summary"]["D"]["per_rep"] for b, c in BUTTON_PAIRS}
    out = button_whole(*per("NvC"), *per("I"), nat_b, nat_c)
    fb, fc = per("FvC")
    out["dF"] = {k: stat(np.array(fb[k]) - np.array(fc[k])) for k in fb}
    out["seeds"] = seeds[names[0]]
    out["by_branch"] = {n: {key: {q: t[n][key][q] for q in ("mean", "sd", "distinct")} for key in ("NvC", "FvC", "I", "MvC")
                            if key in t[n]} for n in names}
    print("나′) 사건 뒤 1스텝 추력(심은 끼니)")
    for n in names:
        row = out["by_branch"][n]
        print("   " + n + ": " + " · ".join(f"{key} {v['mean']:+.4f} ± {v['sd']:.4f}{' 구별' if v['distinct'] else ''}"
                                             for key, v in row.items()))
    for label, key in (("ΔN", "dN"), ("ΔI", "dI"), ("ΔF(서술)", "dF")):
        for b, c in BUTTON_PAIRS:
            p = out[key][b]
            print(f"   {label}({b} − {c}) {p['mean']:+.4f} ± {p['sd']:.4f} (|평균|/sd {ratio(p['mean'], p['sd']):.1f}배)")
    if "dD" in out:
        print("자연 끼니 앞뒤의 추력 변화 D")
        for n in names:
            d = nj[n]["summary"]["D"]
            r = nj[n]["summary"]["R"]
            print(f"   {n}: D {d['mean']:+.4f} ± {d['sd']:.4f}{' 구별' if d['distinct'] else ''} · "
                  f"R {r['mean']:+.4f} ± {r['sd']:.4f}")
        out["nat_by_branch"] = {n: {key: {q: nj[n]["summary"][key][q] for q in ("mean", "sd", "distinct")}
                                    for key in nj[n]["summary"]} for n in names}
        for b, c in BUTTON_PAIRS:
            p = out["dD"][b]
            print(f"   ΔD({b} − {c}) {p['mean']:+.4f} ± {p['sd']:.4f} (|평균|/sd {ratio(p['mean'], p['sd']):.1f}배)")
    else:
        print("자연 끼니 json 없음 — 범위는 안 붙임")
    print(f"   판정 나′: {out['verdict']}" + (f" — {out['scope']}" if "scope" in out else ""))
    if a.json:
        a.json.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def _s_arm(probe: dict) -> dict:
    """가짜 버튼 팔 S(버튼 없는 세계)에서의 진짜 끼니 비율(자리 안·밖을 머문 비율로 합침)과 끝 개체 수."""
    meal, pop = [], []
    for r in probe["reps"]:
        s = r["S"]
        occ = s["occ"]["steady"]
        m = s["mean"]["steady"]
        meal.append(occ * m["in"]["meal"] + (1.0 - occ) * m["out"]["meal"])
        pop.append(s["pop_end"])
    return {"meal": stat(meal), "pop_end": stat(pop)}


def cmd_button(a) -> int:
    names = [n for pair in BUTTON_PAIRS for n in pair]
    probe = {n: json.loads((a.dir / f"probe-{n}.json").read_text()) for n in names}
    d = {n: probe[n]["summary"]["ZvS"]["lnocc_steady"] for n in names}
    ga = button_a({b: d[b]["per_rep"] for b, _ in BUTTON_PAIRS}, {b: d[c]["per_rep"] for b, c in BUTTON_PAIRS})
    out = {"d": {n: {k: d[n][k] for k in ("mean", "sd", "distinct")} for n in names}, "a": ga}
    print("가) 끌림 d = ln(Z 원 안 비율 ÷ S 원 안 비율), 301~3,000스텝")
    for n in names:
        print(f"   {n}: d {d[n]['mean']:+.3f} ± {d[n]['sd']:.3f}")
    for b, c in BUTTON_PAIRS:
        p = ga["pairs"][b]
        print(f"   Δ({b} − {c}) {p['mean']:+.3f} ± {p['sd']:.3f} (|평균|/sd {ratio(p['mean'], p['sd']):.1f}배)")
    print(f"   판정 가: {ga['verdict']}")
    mir = {n: a.dir / f"miracle-{n}.json" for n in names}
    if all(p.exists() for p in mir.values()):
        t = {n: json.loads(mir[n].read_text())["summary"]["thrust@1"] for n in names}
        out["b"] = {"I": {n: {k: t[n]["I"][k] for k in ("mean", "sd", "distinct")} for n in names},
                    "NvC": {n: {k: t[n]["NvC"][k] for k in ("mean", "sd", "distinct")} for n in names},
                    "verdict": button_b({n: t[n]["I"]["distinct"] for n in names},
                                        {n: t[n]["NvC"]["distinct"] for n in names},
                                        {n: t[n]["I"]["mean"] for n in names}, {n: t[n]["NvC"]["mean"] for n in names})}
        print("나) 사건 뒤 1스텝 추력")
        for n in names:
            i, v = t[n]["I"], t[n]["NvC"]
            print(f"   {n}: I {i['mean']:+.4f} ± {i['sd']:.4f}{' 구별' if i['distinct'] else ''} · "
                  f"NvC {v['mean']:+.4f} ± {v['sd']:.4f}{' 구별' if v['distinct'] else ''}")
        print(f"   판정 나: {out['b']['verdict']}")
    else:
        print("나) miracle json 없음 — 건너뜀")
    out["c"] = {n: _s_arm(probe[n]) for n in names}
    print("다) 버튼 없는 팔 S(서술)")
    for n in names:
        c = out["c"][n]
        print(f"   {n}: 진짜 끼니 {c['meal']['mean']:.5f} ± {c['meal']['sd']:.5f} · 끝 개체 수 {c['pop_end']['mean']:.0f}")
    if a.json:
        a.json.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


# ---------- P20 관습 첫 계단 ----------
def read_rows(path: Path) -> list:
    """progress.jsonl → rel 순서의 줄(이어 돌려 겹친 rel은 뒤의 것)."""
    rows = {}
    for line in path.read_text().splitlines():
        if line.strip():
            try:
                r = json.loads(line)
            except json.JSONDecodeError:      # 도는 중인 갈래의 쓰다 만 끝 줄
                continue
            rows[r["rel"]] = r
    return [rows[k] for k in sorted(rows)]


def tail_means(rows: list, tail: int = TAIL) -> dict:
    """끝 tail 스텝과 그 앞 tail 스텝의 A·p 평균."""
    end = rows[-1]["rel"]
    last = [r for r in rows if r["rel"] > end - tail]
    prev = [r for r in rows if end - 2 * tail < r["rel"] <= end - tail]
    m = lambda rs, k: float(np.mean([r[k] for r in rs])) if rs else math.nan  # noqa: E731
    return {"end": end, "n": len(last), "A": m(last, "A"), "p": m(last, "p"), "A_prev": m(prev, "A"),
            "pop": m(last, "pop")}


def convention_a(play: dict, flat: dict) -> dict:
    """play·flat: 갈래 이름 → 끝 10만 스텝 A 평균."""
    k = np.array(list(play.values()), dtype=float)
    f = np.array(list(flat.values()), dtype=float)
    diff = float(k.mean() - f.mean())
    sd = float(k.std(ddof=1))
    above = int((k > f.max()).sum())
    need = math.ceil(len(k) * 7 / 8)
    up = diff > 2.0 * sd and above >= need
    return {"play_mean": float(k.mean()), "flat_mean": float(f.mean()), "diff": diff, "sd": sd, "above": above,
            "need": need, "hard": int((k >= HARD_A).sum()), "verdict": "늘었다" if up else "가를 수 없음"}


def convention_b(p: dict) -> dict:
    """p: 놀이 갈래 이름 → 끝 10만 스텝 양 비율 평균. 설계 글의 순서대로 가른다."""
    v = np.array(list(p.values()), dtype=float)
    pos, neg = int((v >= FIX_HI).sum()), int((v <= FIX_LO).sum())
    fixed = pos + neg
    if pos >= 2 and neg >= 2:
        verdict = "갈래마다 다르게 굳는다"
    elif fixed >= 6 and (pos == 0 or neg == 0):
        verdict = "출발점의 치우침이 정한다"
    elif fixed < 6:
        verdict = "한쪽으로 굳지 않는다"
    else:
        verdict = "가를 수 없음"
    return {"pos": pos, "neg": neg, "fixed": fixed, "verdict": verdict}


def convention_extend(a_verdict: str, tails: dict) -> bool:
    """연장 규칙: 가)가 "늘었다"가 아닌데 놀이 갈래 여섯 이상에서 끝 10만 평균 A > 그 앞 10만 평균."""
    rising = sum(1 for t in tails.values() if t["A"] > t["A_prev"])
    first = all(t.get("end", FIRST_END) == FIRST_END for t in tails.values())   # 50만의 첫 판정에서만
    return first and a_verdict != "늘었다" and rising >= 6


def cmd_convention(a) -> int:
    dirs = sorted(p.parent for p in a.dir.glob("*/progress.jsonl") if p.parent.name[0] in "KF")
    rows = {d.name: read_rows(d / "progress.jsonl") for d in dirs}
    tails = {n: tail_means(r) for n, r in rows.items() if r}
    play = {n: t for n, t in tails.items() if n.startswith("K")}
    flat = {n: t for n, t in tails.items() if n.startswith("F")}
    if not play or not flat:
        print("놀이(K-*)·대조(F-*) 갈래의 진행 기록이 아직 없다", file=sys.stderr)
        return 2
    for n, t in tails.items():
        done = "끝" if (a.dir / n / "done").exists() else "도는 중"
        print(f"   {n}: rel {t['end']:>7} ({done}) A {t['A']:.3f} (앞 10만 {t['A_prev']:.3f}) p {t['p']:.3f} 개체 {t['pop']:.0f}")
    ga = convention_a({n: t["A"] for n, t in play.items()}, {n: t["A"] for n, t in flat.items()})
    gb = convention_b({n: t["p"] for n, t in play.items()})
    ext = convention_extend(ga["verdict"], play)
    print(f"가) 놀이 {ga['play_mean']:.3f} − 대조 {ga['flat_mean']:.3f} = {ga['diff']:+.3f}, 놀이 갈래 간 sd {ga['sd']:.3f} "
          f"({ratio(ga['diff'], ga['sd']):.1f}배), 두 대조보다 높은 갈래 {ga['above']}/{len(play)}(필요 {ga['need']}), "
          f"A ≥ {HARD_A} {ga['hard']}개 → {ga['verdict']}")
    print(f"나) 양으로 굳음 {gb['pos']} · 음으로 굳음 {gb['neg']} → {gb['verdict']}")
    print(f"연장 규칙: {'연장한다' if ext else '해당 없음'}")
    out = {"tails": tails, "a": ga, "b": gb, "extend": ext, "routes": {}}
    for n in tails:
        pj = a.dir / f"probe-{n}.json"
        if pj.exists():
            c = json.loads(pj.read_text())["classify"]
            out["routes"][n] = c
            print(f"다) {n}: 길 {c['route']} · A {c['A']:.3f} · 듣기 몫 {c['listen_share']:+.3f} ± {c['listen_sd']:.3f} · "
                  f"한결같음 {c['constancy']:.3f} · p {c['p']:.3f}")
    if a.json:
        a.json.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


# ---------- P20 관습 둘째 계단 ----------
def tail_means2(rows: list, tail: int = TAIL) -> dict:
    """끝 tail 스텝의 M·M_fresh·M_settled·A·p 평균과 그 앞 tail 스텝의 M 평균."""
    end = rows[-1]["rel"]
    last = [r for r in rows if r["rel"] > end - tail]
    prev = [r for r in rows if end - 2 * tail < r["rel"] <= end - tail]

    def m(rs, k):
        v = [r[k] for r in rs if r.get(k) is not None]
        return float(np.mean(v)) if v else math.nan

    return {"end": end, "step": rows[-1].get("step"), "n": len(last),
            **{k: m(last, k) for k in ("M", "M_fresh", "M_settled", "A", "p", "pop", "reach", "awake")},
            "M_prev": m(prev, "M")}


def convention2_a(play: dict, flat: dict) -> dict:
    """play·flat: 갈래 이름 → 끝 10만 스텝 M 평균. 크기(2 sd) · 여섯 가운데 다섯 · 평균 하한을 모두 넘어야 "따른다"."""
    k = np.array(list(play.values()), dtype=float)
    f = np.array(list(flat.values()), dtype=float)
    diff = float(k.mean() - f.mean())
    sd = float(k.std(ddof=1))
    above = int((k > f.max()).sum())
    need = math.ceil(len(k) * 5 / 6)
    ok = diff > 2.0 * sd and above >= need and float(k.mean()) >= FOLLOW_MIN
    return {"play_mean": float(k.mean()), "flat_mean": float(f.mean()), "diff": diff, "sd": sd, "above": above,
            "need": need, "floor": FOLLOW_MIN, "clear": int((k >= FOLLOW_CLEAR).sum()),
            "pred_hit": bool(PRED_M[0] <= k.mean() <= PRED_M[1]), "verdict": "따른다" if ok else "가를 수 없음"}


def convention2_b(a_verdict: str, heard: dict, n_play: int = 6, fixed: dict | None = None) -> dict:
    """heard: 놀이 갈래 이름 → 탐침이 "들어서"인가. 놀이 갈래의 탐침이 다 나와야 판정한다.
    가)가 "따른다"인데 나)가 통과하지 못하면 "도구 깨짐" — 셋째 계단은 가)·나)가 모두 설 때만 연다.
    fixed(보조 지표, 결과를 보기 전에 덧붙임): 갈래 이름 → 탐침에서 보통 개체의 부호가 굳어 있는가(한결같음 ≥ 0.9).
    "들어서"인데 굳은 갈래가 둘 이상이면 부호를 따라 바꾼 것이 아니라 자리를 옮긴 것일 수 있다 — "끼리끼리(부호 굳음)"로
    적고 셋째 계단을 열지 않는다."""
    yes = sum(1 for v in heard.values() if v)
    need = math.ceil(n_play * 5 / 6)
    n_fixed = sum(1 for k, v in (fixed or {}).items() if v and k in heard)
    if len(heard) < n_play:
        verdict = "대기"
    elif yes >= need:
        verdict = "끼리끼리(부호 굳음)" if n_fixed > n_play - need else "들어서"
    else:
        verdict = "도구 깨짐" if a_verdict == "따른다" else "듣지 않음"
    return {"yes": yes, "n": len(heard), "need": need, "fixed": n_fixed, "verdict": verdict,
            "open_third": a_verdict == "따른다" and verdict == "들어서"}


def convention2_extend(a_verdict: str, tails: dict) -> bool:
    """연장 규칙: 50만의 첫 판정에서 가)가 "따른다"가 아닌데 놀이 갈래 다섯 이상에서 끝 10만 평균 M > 그 앞 10만 평균."""
    rising = sum(1 for t in tails.values() if t["M"] > t["M_prev"])
    first = all(t.get("end", FIRST_END) == FIRST_END for t in tails.values())
    return first and a_verdict != "따른다" and rising >= math.ceil(len(tails) * 5 / 6)


def probe_ok(probe: dict, step) -> bool:
    """탐침 json이 설계 글대로 잰 것인가: 판정에 쓰는 끝 체크포인트 · 씨앗 7300 · 2,000스텝 · 여섯 판 · 놀이 없음."""
    return (probe.get("ckpt") == f"ckpt_{int(step):012d}.npz" and probe.get("seed") == PROBE2["seed"]
            and probe.get("steps") == PROBE2["steps"] and probe.get("warm") == PROBE2["warm"]
            and len(probe.get("reps", [])) == PROBE2["reps"] and probe.get("mode") == "elder-none" and "elder" in probe)


def convention2_missing(dir: Path, names=None) -> list:
    """판정하려면 갈래 여덟이 모두 끝나 있어야 한다(도는 중의 꼬리·대조 하나로 판정하지 않는다). 모자란 갈래 이름."""
    names = CONV2_PLAY + CONV2_FLAT if names is None else names
    return [n for n in names if not ((dir / n / "done").exists() and (dir / n / "progress.jsonl").exists())]


def cmd_convention2(a) -> int:
    miss = convention2_missing(a.dir)
    if miss:
        print(f"아직 판정하지 않는다 — 안 끝난 갈래: {', '.join(miss)}", file=sys.stderr)
        return 3
    rows = {n: read_rows(a.dir / n / "progress.jsonl") for n in CONV2_PLAY + CONV2_FLAT}
    tails = {n: tail_means2(r) for n, r in rows.items()}
    play = {n: tails[n] for n in CONV2_PLAY}
    flat = {n: tails[n] for n in CONV2_FLAT}
    if len({t["end"] for t in tails.values()}) != 1:
        print(f"갈래마다 끝 스텝이 다르다: { {n: t['end'] for n, t in tails.items()} }", file=sys.stderr)
        return 3
    for n, t in tails.items():
        print(f"   {n}: rel {t['end']:>7} M {t['M']:.3f} (앞 10만 {t['M_prev']:.3f}) 갓 뒤집힘 {t['M_fresh']:.3f} · "
              f"그 밖 {t['M_settled']:.3f} · A {t['A']:.3f} p {t['p']:.3f} 개체 {t['pop']:.0f} · reach {t['reach']:.3f} · "
              f"깬 보통 개체 몫 {t['awake']:.3f}")
    ga = convention2_a({n: t["M"] for n, t in play.items()}, {n: t["M"] for n, t in flat.items()})
    print(f"가) 놀이 {ga['play_mean']:.3f} − 대조 {ga['flat_mean']:.3f} = {ga['diff']:+.3f}, 놀이 갈래 간 sd {ga['sd']:.3f} "
          f"({ratio(ga['diff'], ga['sd']):.1f}배), 두 대조보다 높은 갈래 {ga['above']}/{len(play)}(필요 {ga['need']}), "
          f"평균 하한 {FOLLOW_MIN}, M ≥ {FOLLOW_CLEAR} {ga['clear']}개, 예측 구간 {PRED_M[0]}~{PRED_M[1]} "
          f"{'맞음' if ga['pred_hit'] else '빗나감'} → {ga['verdict']}")
    probes = {}
    for n in tails:
        pj = a.dir / f"probe-{n}.json"
        if not pj.exists():
            continue
        pr = json.loads(pj.read_text())
        if not probe_ok(pr, tails[n]["step"]):
            print(f"나) {n}: 탐침 json이 설계와 다르게 잰 것이라 안 쓴다(체크포인트 {pr.get('ckpt')} · 씨앗 {pr.get('seed')} · "
                  f"{pr.get('steps')}스텝 · {len(pr.get('reps', []))}판 · {pr.get('mode')})", file=sys.stderr)
            continue
        probes[n] = e = pr["elder"]
        print(f"나) {n}: M keep {e['M']:.3f} · perm {e['M_perm']:.3f} · keep − perm {e['listen_share']:+.3f} ± "
              f"{e['listen_sd']:.3f} → {'들어서' if e['listen'] else '듣지 않음'} · 한결같음 {e['constancy']:.3f}"
              f"{' (굳은 부호)' if e['fixed'] else ''} · reach keep {e['reach']:.3f} perm {e['reach_perm']:.3f}")
    gb = convention2_b(ga["verdict"], {n: e["listen"] for n, e in probes.items() if n in play}, len(play),
                       {n: e["fixed"] for n, e in probes.items() if n in play})
    print(f"나) 놀이 갈래 {gb['yes']}/{gb['n']} 들어서(필요 {gb['need']}) · 굳은 부호 {gb['fixed']} → {gb['verdict']} · 셋째 계단 "
          f"{'연다' if gb['open_third'] else '안 연다'}")
    fresh = float(np.mean([t["M_fresh"] for t in play.values()]))
    settled = float(np.mean([t["M_settled"] for t in play.values()]))
    print(f"다) 놀이 갈래 평균 M: 갓 뒤집힘 {fresh:.3f} · 그 밖 {settled:.3f} (차 {fresh - settled:+.3f})")
    rk = lambda g, k: float(np.mean([t[k] for t in g.values()]))  # noqa: E731
    print(f"보조(서술): reach 놀이 {rk(play, 'reach'):.3f} · 대조 {rk(flat, 'reach'):.3f} / 깬 보통 개체 몫 놀이 "
          f"{rk(play, 'awake'):.3f} · 대조 {rk(flat, 'awake'):.3f} — 놀이 쪽이 뚜렷이 낮으면 어긋난 터줏대감을 피하거나 자는 길")
    ext = convention2_extend(ga["verdict"], play)
    print(f"연장 규칙: {'연장한다' if ext else '해당 없음'}")
    if a.json:
        a.json.write_text(json.dumps({"tails": tails, "a": ga, "b": gb, "probes": probes,
                                      "c": {"M_fresh": fresh, "M_settled": settled}, "extend": ext},
                                     ensure_ascii=False, indent=1))
    return 0


# ---------- P23 역조화 진화 갈래(둘째 계단 판정에서 M을 D = 1 − M으로) ----------
def to_d(t: dict) -> dict:
    """tail_means2의 M 칸들에 어긋남 D = 1 − M 칸을 더한다."""
    return {**t, **{"D" + k[1:]: 1.0 - t[k] for k in ("M", "M_fresh", "M_settled", "M_prev")}}


def anti_a(play: dict, flat: dict) -> dict:
    """play·flat: 갈래 이름 → 끝 10만 스텝 D 평균. 둘째 계단 가)와 같은 셈(2 sd · 여섯 가운데 다섯 · 평균 하한 0.55)."""
    g = convention2_a(play, flat)
    g["pred_hit"] = bool(PRED_D[0] <= g["play_mean"] <= PRED_D[1])
    g["verdict"] = "어긋나게 낸다" if g["verdict"] == "따른다" else "가를 수 없음"
    return g


def anti_listen(e: dict) -> bool:
    """탐침(elder_listen)의 keep − perm은 M으로 적혀 있다. D의 keep − perm = −(M의 keep − perm)이 문턱을 넘는가."""
    return bool(-e["listen_share"] >= LISTEN_MIN and -e["listen_share"] > 2.0 * e["listen_sd"])


def anti_b(a_verdict: str, heard: dict, n_play: int = 6, fixed: dict | None = None) -> dict:
    """둘째 계단 나)와 같은 셈. 가)가 "어긋나게 낸다"인데 통과하지 못하면 "도구 깨짐"."""
    g = convention2_b("따른다" if a_verdict == "어긋나게 낸다" else a_verdict, heard, n_play, fixed)
    g.pop("open_third")
    return g


def anti_extend(a_verdict: str, tails: dict) -> bool:
    """연장 규칙: 50만의 첫 판정에서 가)가 아닌데 놀이 갈래 다섯 이상에서 끝 10만 평균 D > 그 앞 10만 평균."""
    return convention2_extend("따른다" if a_verdict == "어긋나게 낸다" else a_verdict,
                              {n: {"M": t["D"], "M_prev": t["D_prev"], "end": t["end"]} for n, t in tails.items()})


def _gap(play: list, flat: list, sign: float = 1.0) -> dict:
    """놀이 − 대조(sign을 곱한 쪽이 양이어야 한다)가 놀이 갈래 간 sd의 2배를 넘는가, 놀이 가운데 몇이 두 대조를 넘는가."""
    k, f = sign * np.array(play, dtype=float), sign * np.array(flat, dtype=float)
    diff, sd = float(k.mean() - f.mean()), float(k.std(ddof=1))
    above, need = int((k > f.max()).sum()), math.ceil(len(k) * 5 / 6)
    return {"play_mean": float(sign * k.mean()), "flat_mean": float(sign * f.mean()), "diff": float(sign * diff), "sd": sd,
            "above": above, "need": need, "split": bool(diff > 2.0 * sd)}


def anti_narrow(a_verdict: str, b_verdict: str, probes: dict, net: dict | None = None, play=None, flat=None) -> dict:
    """결과를 열기 전에 덧붙인 좁히는 조건(지표 해킹 공격 1·2번). 가)·나)의 낱말과 문턱은 안 바꾸고 **부르는 이름만** 좁힌다.
    probes: 갈래 이름 → 탐침의 elder 블록(M · listen_share = M의 keep − perm). 놀이·대조 여덟이 다 있어야 한다.
    net: 갈래 이름 → signal_bind의 순 따름(뒤집기 @1) 평균. 가)·나)가 둘 다 설 때만 쓴다(없으면 "대기").
    ⓐ(나가 "들어서"일 때) 놀이의 D(keep − perm) 평균 − 대조의 평균 > 놀이 갈래 간 sd의 2배가 아니면 "물려받은 듣기".
    ⓑ(가가 설 때) 탐침 keep 팔의 D(놀이가 없어 낼 몫의 솎임이 없다)로 놀이 대 대조를 2 sd · 여섯 가운데 다섯으로 — 아니면 "놀이 안에서만 어긋남".
    ㉢(가·나가 다 서고 ⓐⓑ도 설 때) 놀이의 순 따름 평균이 대조보다 음 쪽으로 놀이 갈래 간 sd의 2배 넘게 낮을 때만 "들어서 어긋나게 낸다"."""
    play, flat = ANTI_PLAY if play is None else play, ANTI_FLAT if flat is None else flat
    out = {"inherit": None, "probe_d": None, "bind": None}
    if any(n not in probes for n in play + flat):
        return {**out, "name": "대기(탐침 여덟이 다 있어야 한다)"}
    a_ok, b_ok = a_verdict == "어긋나게 낸다", b_verdict == "들어서"
    if b_ok:
        g = _gap([-probes[n]["listen_share"] for n in play], [-probes[n]["listen_share"] for n in flat])
        out["inherit"] = {**g, "ok": g["split"]}
    if a_ok:
        g = _gap([1.0 - probes[n]["M"] for n in play], [1.0 - probes[n]["M"] for n in flat])
        out["probe_d"] = {**g, "ok": bool(g["split"] and g["above"] >= g["need"])}
    inherited = "물려받은 듣기(놀이가 키운 것이 아님)"
    out["b_name"] = inherited if b_ok and not out["inherit"]["ok"] else b_verdict      # ⓐ는 가)와 무관하게 나)의 이름을 좁힌다
    if not a_ok:
        return {**out, "name": a_verdict}
    if not b_ok:
        return {**out, "name": b_verdict}
    if net is None or any(n not in net for n in play + flat):      # 가)·나)가 둘 다 서면 순 따름은 ⓐⓑ와 무관하게 잰다(적힌 대로)
        return {**out, "name": "대기(signal_bind 여덟 갈래)"}
    g = _gap([net[n] for n in play], [net[n] for n in flat], sign=-1.0)
    out["bind"] = {**g, "ok": g["split"]}
    if not out["probe_d"]["ok"]:
        return {**out, "name": "놀이 안에서만 어긋남(솎임과 못 가름)"}
    if not out["inherit"]["ok"]:
        return {**out, "name": inherited}
    return {**out, "name": "들어서 어긋나게 낸다" if g["split"] else "들은 것이 D를 바꾸나 부호를 바꾼 증거는 없음(자리 고르기·잠과 못 가름)"}


def cmd_convention_anti(a) -> int:
    miss = convention2_missing(a.dir, ANTI_PLAY + ANTI_FLAT)
    if miss:
        print(f"아직 판정하지 않는다 — 안 끝난 갈래: {', '.join(miss)}", file=sys.stderr)
        return 3
    tails = {n: to_d(tail_means2(read_rows(a.dir / n / "progress.jsonl"))) for n in ANTI_PLAY + ANTI_FLAT}
    play = {n: tails[n] for n in ANTI_PLAY}
    flat = {n: tails[n] for n in ANTI_FLAT}
    if len({t["end"] for t in tails.values()}) != 1:
        print(f"갈래마다 끝 스텝이 다르다: { {n: t['end'] for n, t in tails.items()} }", file=sys.stderr)
        return 3
    for n, t in tails.items():
        print(f"   {n}: rel {t['end']:>7} D {t['D']:.3f} (앞 10만 {t['D_prev']:.3f}) 갓 뒤집힘 {t['D_fresh']:.3f} · "
              f"그 밖 {t['D_settled']:.3f} · A {t['A']:.3f} p {t['p']:.3f} 개체 {t['pop']:.0f} · reach {t['reach']:.3f} · "
              f"깬 보통 개체 몫 {t['awake']:.3f}")
    ga = anti_a({n: t["D"] for n, t in play.items()}, {n: t["D"] for n, t in flat.items()})
    print(f"가) 놀이 D {ga['play_mean']:.3f} − 대조 {ga['flat_mean']:.3f} = {ga['diff']:+.3f}, 놀이 갈래 간 sd {ga['sd']:.3f} "
          f"({ratio(ga['diff'], ga['sd']):.1f}배), 두 대조보다 높은 갈래 {ga['above']}/{len(play)}(필요 {ga['need']}), "
          f"평균 하한 {FOLLOW_MIN}, 예측 구간 {PRED_D[0]}~{PRED_D[1]} {'맞음' if ga['pred_hit'] else '빗나감'} → {ga['verdict']}")
    probes = {}
    for n in tails:
        pj = a.dir / f"probe-{n}.json"
        if not pj.exists():
            continue
        pr = json.loads(pj.read_text())
        if not probe_ok(pr, tails[n]["step"]):
            print(f"나) {n}: 탐침 json이 설계와 다르게 잰 것이라 안 쓴다(체크포인트 {pr.get('ckpt')} · 씨앗 {pr.get('seed')} · "
                  f"{pr.get('steps')}스텝 · {len(pr.get('reps', []))}판 · {pr.get('mode')})", file=sys.stderr)
            continue
        probes[n] = e = {**pr["elder"], "listen_anti": anti_listen(pr["elder"])}
        print(f"나) {n}: D keep {1 - e['M']:.3f} · perm {1 - e['M_perm']:.3f} · keep − perm {-e['listen_share']:+.3f} ± "
              f"{e['listen_sd']:.3f} → {'들어서' if e['listen_anti'] else '듣지 않음'} · 한결같음 {e['constancy']:.3f}"
              f"{' (굳은 부호)' if e['fixed'] else ''} · reach keep {e['reach']:.3f} perm {e['reach_perm']:.3f}")
    gb = anti_b(ga["verdict"], {n: e["listen_anti"] for n, e in probes.items() if n in play}, len(play),
                {n: e["fixed"] for n, e in probes.items() if n in play})
    print(f"나) 놀이 갈래 {gb['yes']}/{gb['n']} 들어서(필요 {gb['need']}) · 굳은 부호 {gb['fixed']} → {gb['verdict']}")
    fresh = float(np.mean([t["D_fresh"] for t in play.values()]))
    settled = float(np.mean([t["D_settled"] for t in play.values()]))
    print(f"다) 놀이 갈래 평균 D: 갓 뒤집힘 {fresh:.3f} · 그 밖 {settled:.3f} (차 {fresh - settled:+.3f})")
    rk = lambda g, k: float(np.mean([t[k] for t in g.values()]))  # noqa: E731
    print(f"보조(서술): reach 놀이 {rk(play, 'reach'):.3f} · 대조 {rk(flat, 'reach'):.3f} / 깬 보통 개체 몫 놀이 "
          f"{rk(play, 'awake'):.3f} · 대조 {rk(flat, 'awake'):.3f} — 놀이 쪽이 뚜렷이 낮으면 터줏대감을 피하거나 자는 길")
    ext = anti_extend(ga["verdict"], play)
    print(f"연장 규칙: {'연장한다' if ext else '해당 없음'}")
    net = {}
    for n in tails:                                        # 순 따름은 가)·나)가 둘 다 설 때만 돌린다 — 있으면 읽는다
        bj_ = a.dir / f"bind-{n}.json"
        if bj_.exists():
            net[n] = json.loads(bj_.read_text())["summary"]["arms"]["flip@1"]["net"]["mean"]
    nar = anti_narrow(ga["verdict"], gb["verdict"], probes, net or None)
    for key, label in (("inherit", "ⓐ 탐침 D(keep − perm)"), ("probe_d", "ⓑ 탐침 keep 팔의 D"), ("bind", "㉢ 순 따름(뒤집기 @1)")):
        g = nar[key]
        if g:
            print(f"좁히는 조건 {label}: 놀이 {g['play_mean']:+.4f} · 대조 {g['flat_mean']:+.4f} · 차 {g['diff']:+.4f} · "
                  f"놀이 갈래 간 sd {g['sd']:.4f} · 두 대조를 넘는 갈래 {g['above']}/{len(play)} → {'섬' if g['ok'] else '안 섬'}")
    print(f"부르는 이름(좁히는 조건까지): {nar['name']} · 나)의 이름: {nar.get('b_name')}")
    if a.json:
        a.json.write_text(json.dumps({"tails": tails, "a": ga, "b": gb, "probes": probes, "narrow": nar,
                                      "c": {"D_fresh": fresh, "D_settled": settled}, "extend": ext},
                                     ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("button", "button-whole", "convention", "convention2", "convention-anti"):
        p = sub.add_parser(name)
        p.add_argument("dir", type=Path)
        p.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    return {"button": cmd_button, "button-whole": cmd_button_whole, "convention": cmd_convention, "convention2": cmd_convention2,
            "convention-anti": cmd_convention_anti}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
