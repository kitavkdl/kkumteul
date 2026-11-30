"""차례 1ⓑ′ 둘째 걸음(충동 0.003)의 판정을 낸다(한 번만) — 기준은 develop 기록 "차례 1ⓑ′ 둘째 걸음" 절.

    python sessions/develop/run7/step2.py <runs/retaliation/r4> <runs/aggressor/a2/verdict.json> [--json <final.json>]

판정 규칙: 표시만의 몫(`persist.u_withk` — 구경꾼이 있던 일화만의 U · 토막 평균) ≥ 2%가 두 세계 다이고 H의 낱말이
"이어지는 차이가 있다"가 두 세계 다일 때만 "1ⓑ 진화 갈래의 근거가 선다". 그 밖은 "1ⓑ 장치를 짓지 않는다".
"""
import argparse
import json
import sys
from pathlib import Path

SHARE_MIN = 0.02
BEFORE = {"a": 0.0023, "b": 0.0029}       # 충동 0.015에서 잰 표시만의 몫(r3)
W_LAST = "이어지는 차이가 있다"
NAMES = {"a": "주 세계", "b": "되풀이 세계"}


def judge(shares: dict, words: dict) -> dict:
    share_ok = all(shares[w] is not None and shares[w] >= SHARE_MIN for w in ("a", "b"))
    word_ok = all(words[w] == W_LAST for w in ("a", "b"))
    if share_ok and word_ok:
        out = "1ⓑ 진화 갈래의 근거가 선다 → insight와 정한다"
    elif not share_ok:
        out = "1ⓑ 장치를 짓지 않는다(표시만의 몫이 2% 아래 — 우리 잣대로 못 가린다)"
    else:
        out = "1ⓑ 장치를 짓지 않는다(이어지는 차이가 두 세계 다 서지 않았다)"
    return {"share_ok": share_ok, "word_ok": word_ok, "final": out}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("r4", type=Path)
    ap.add_argument("verdict", type=Path)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    if a.json and a.json.exists():
        print(f"이미 읽었다(한 번만 읽는다): {a.json}", file=sys.stderr)
        return 1
    vd = json.loads(a.verdict.read_text())
    shares, words, rows = {}, {}, {}
    for w in ("a", "b"):
        d = json.loads((a.r4 / f"meas-{w}.json").read_text())
        p = d["summary"]["persist"]
        seg = [s["persist"]["u_withk"] for s in d["segments"]]
        u = p["u_withk"]
        shares[w], words[w] = u.get("mean"), vd[w]["main"]
        hm = d["hit_match"]
        rows[w] = {"set": d.get("set"), "hit_match": hm, "hits_found": d["hits_found"], "u_withk": u, "u_withk_by_seg": seg,
                   "u": p["u"], "u_all": p["u_all"], "harm_share": p["harm_share"], "withk_share": p["withk_share"],
                   "times_before": (u["mean"] / BEFORE[w] if u.get("mean") is not None else None)}
        ok = d.get("set", {}).get("norm_impulse") == 0.003 and hm is not None and 0.95 <= hm <= 1.05
        print(f"== {NAMES[w]}(meas-{w}) · 덮어쓴 설정 {d.get('set')} · 맞힘 {d['hits_found']} · 되짚기 비 "
              f"{'—' if hm is None else format(hm, '.4f')} · 토막 {len(seg)} → 도구 확인 {'통과' if ok else '깨짐'}")
        print(f"  표시만의 몫(구경꾼이 있던 일화만의 U) {100 * u['mean']:.3f}% ± {100 * u.get('sd', 0.0):.3f}% · 토막마다 "
              + " · ".join(f"{100 * x:.3f}%" for x in seg) + f" · 충동 0.015 때({100 * BEFORE[w]:.2f}%)의 {rows[w]['times_before']:.2f}배")
        print(f"  U(3 ~ 50 · 깬 v) {100 * p['u']['mean']:.3f}% ± {100 * p['u'].get('sd', 0.0):.3f}% · U_모두 {100 * p['u_all']['mean']:.3f}%"
              f" · 해 전체 ÷ 수입 {100 * p['harm_share']['mean']:.3f}% · 구경꾼 일화의 몫 {p['withk_share']['mean']:.3f}")
        print(f"  H의 낱말: {words[w]}(고친 잣대 꼴: {vd[w]['main_t']}) · 꼬리표: {' / '.join(vd[w]['tags']) or '없음'}")
        rows[w]["tool_ok"] = ok
    fin = judge(shares, words)
    if not all(rows[w]["tool_ok"] for w in rows):
        fin["final"] = "도구 깨짐 — 판정 안 함"
    print(f"== 판정: 표시만의 몫 ≥ 2%(두 세계 다) {'예' if fin['share_ok'] else '아니오'} · 이어지는 차이(두 세계 다) "
          f"{'예' if fin['word_ok'] else '아니오'} → {fin['final']}")
    if a.json:
        a.json.write_text(json.dumps({"worlds": rows, **fin}, indent=1, ensure_ascii=False, default=float))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
