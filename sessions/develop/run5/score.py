"""심사 두 개의 출력(서브에이전트 기록의 마지막 보고)을 뽑아 평균·남김·경계를 낸다.

쓰는 법: python score.py <opus 기록.jsonl> <fable 기록.jsonl> <내보낼 폴더>
남김: 평균 U>=4 전부 + (평균 N<=2 이고 평균 U>=3), U 높은 순 최대 12(동점은 N 낮은 쪽).
경계: 평균으로는 안 남는데 한 심사의 점수만으로는 남는 것.
"""
import json
import re
import sys
from pathlib import Path


def last_report(path):
    hb = tx = None

    def walk(o):
        nonlocal hb, tx
        if isinstance(o, dict):
            if o.get("type") == "tool_use" and "andback" in str(o.get("name", "")):
                v = o.get("input")
                hb = max((str(x) for x in v.values()), key=len) if isinstance(v, dict) else str(v)
            if o.get("type") == "text" and isinstance(o.get("text"), str):
                tx = o["text"]
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)

    for line in open(path, encoding="utf-8"):
        try:
            o = json.loads(line)
        except Exception:
            continue
        if o.get("type") != "assistant" and o.get("message", {}).get("role") != "assistant":
            continue
        walk(o)
    return hb or tx or ""


def parse(text):
    return {m[0]: (int(m[1]), int(m[2])) for m in re.findall(r"(P\d\d)\s+N=(\d)\s+U=(\d)", text)}


def keep(n, u):
    return u >= 4 or (n <= 2 and u >= 3)


def main():
    a_txt, b_txt = last_report(sys.argv[1]), last_report(sys.argv[2])
    out = Path(sys.argv[3])
    (out / "judge-opus.txt").write_text(a_txt.strip() + "\n", encoding="utf-8")
    (out / "judge-fable.txt").write_text(b_txt.strip() + "\n", encoding="utf-8")
    a, b = parse(a_txt), parse(b_txt)
    key = json.load(open(out / "pool_key.json", encoding="utf-8"))
    rows = []
    for pid in sorted(key):
        if pid not in a or pid not in b:
            print("빠짐", pid, pid in a, pid in b)
            continue
        n, u = (a[pid][0] + b[pid][0]) / 2, (a[pid][1] + b[pid][1]) / 2
        rows.append({"id": pid, "name": key[pid]["name"], "src": key[pid]["src"], "opus": a[pid], "fable": b[pid], "N": n, "U": u})
    kept = sorted([r for r in rows if keep(r["N"], r["U"])], key=lambda r: (-r["U"], r["N"]))[:12]
    kid = {r["id"] for r in kept}
    edge = [r for r in rows if r["id"] not in kid and (keep(*r["opus"]) or keep(*r["fable"]))]
    json.dump({"rows": rows, "kept": [r["id"] for r in kept], "edge": [r["id"] for r in edge]},
              open(out / "scores.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"채점 {len(rows)} · 남김 {len(kept)} · 경계 {len(edge)}")
    for tag, rs in (("남김", kept), ("경계", edge)):
        for r in rs:
            print(f"{tag} {r['id']} {r['name']} N{r['N']}/U{r['U']} (o{r['opus'][0]}/{r['opus'][1]} f{r['fable'][0]}/{r['fable'][1]}) [{r['src']}]")
    rest = sorted([r for r in rows if r["id"] not in kid and r not in edge], key=lambda r: -r["U"])
    print("그 밖:", " · ".join(f"{r['id']} {r['name']} {r['N']}/{r['U']}" for r in rest))


if __name__ == "__main__":
    main()
