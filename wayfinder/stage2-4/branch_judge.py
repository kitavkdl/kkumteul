"""진화 갈래 판정 — 실행 전에 적어 둔 기준을 그대로 셈한다(시뮬레이션 없음, 결과 파일만 읽음).

    python wayfinder/stage2-4/branch_judge.py button runs/button-evo
    python wayfinder/stage2-4/branch_judge.py convention runs/convention

button     P37 둘째 계단. 갈래 B-a·C-a·B-b·C-b의 `probe-<갈래>.json`(button_probe)과
           `miracle-<갈래>.json`(miracle_probe)을 읽어 가) 끌림이 줄었나 나) 가려서 불신하나 다) 값(서술).
convention P20 관습 첫 계단. 갈래 K-0..K-7·F-0·F-1의 `progress.jsonl`에서 가) 맞춤이 섰나 나) 임의인가,
           연장 규칙, 그리고 있으면 `probe-<갈래>.json`의 길(L·G·P·none).

기준은 `sessions/develop/kkumteul-communication.md`의 두 설계 절에 적힌 것이고 여기서 숫자를 바꾸지 않는다.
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


def button_b(i_distinct: dict, nvc_distinct: dict) -> str:
    """갈래 이름 → 1스텝 추력에서 I(상호작용)·NvC(두 단서를 다 준 끼니)가 구별되는가.
    두 조건이 함께 참이면 설계 글에 먼저 적힌 "가려서 불신"으로 읽는다."""
    bs = [k for k in i_distinct if k.startswith("B")]
    cs = [k for k in i_distinct if k.startswith("C")]
    if all(i_distinct[k] for k in bs) and not any(i_distinct[k] for k in cs):
        return "가려서 불신"
    if all(nvc_distinct[k] for k in cs) and not any(nvc_distinct[k] for k in bs):
        return "통째로 불신"
    return "가를 수 없음"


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
                                        {n: t[n]["NvC"]["distinct"] for n in names})}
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("button", "convention"):
        p = sub.add_parser(name)
        p.add_argument("dir", type=Path)
        p.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    return cmd_button(a) if a.cmd == "button" else cmd_convention(a)


if __name__ == "__main__":
    sys.exit(main())
