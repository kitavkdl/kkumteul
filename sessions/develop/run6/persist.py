"""1ⓑ 앞 셈 "가해자가 끈질긴가"를 읽는다(한 번만) — 기준은 develop 기록 "차례 1ⓑ 앞 셈" 절.

    python sessions/develop/run6/persist.py <runs/retaliation>

r3(같은 체크포인트 · burn 3000 · 토막 12)의 json만 읽는다. 옛 칸이 창 넷(r1 · r2)의 json과 한 칸도 안 다른지 먼저 본다.
"""
import json
import sys
from pathlib import Path

U_OK, U_NONE = 0.01, 0.002
LAG_NAMES = ("1", "2", "3", "4", "5~10", "11~50", "51~")


def pct(v, nd=2):
    if not v or v.get("mean") is None:
        return "—"
    s = f"{100 * v['mean']:.{nd}f}% ± {100 * v.get('sd', 0.0):.{nd}f}%"
    if "t" in v:
        s += f"(t {v['t']:+.2f}" + (f" · {v['pos']}/{v['n']} 양)" if "pos" in v else ")")
    return s


def num(v, nd=3):
    return "—" if not v or v.get("mean") is None else f"{v['mean']:.{nd}f} ± {v.get('sd', 0.0):.{nd}f}"


def same_old_cells(new: dict, olds: list) -> tuple:
    """r3의 토막 1 ~ 6 · 7 ~ 12가 r1 · r2의 토막과 옛 칸에서 같은가 → (같은 토막 수, 견준 토막 수, 처음 다른 칸)."""
    same, n, first = 0, 0, None
    for w, old in enumerate(olds):
        for i, ob in enumerate(old["blocks"]):
            nb = new["blocks"][6 * w + i]
            bad = [k for k in ob if nb.get(k) != ob[k]]
            n += 1
            same += int(not bad)
            if bad and first is None:
                first = f"창 {w + 1} 토막 {i + 1}: {bad[0]}"
    return same, n, first


def word(u: float, u_all: float, broken: bool) -> str:
    if broken:
        return "도구 깨짐"
    if u >= U_OK:
        return "끈질기다 — 위쪽 끝이 충분"
    if u < U_NONE:
        return "끈질기지 않다 — 감각이 선택될 까닭이 없다" + (" · 덧: 끈질김은 피할 틈이 없는 첫 두 스텝뿐" if u_all >= U_OK else "")
    return "어중간"


def main(root: Path) -> int:
    words = {}
    for w, name in (("a", "주 세계"), ("b", "되풀이 세계")):
        d = json.loads((root / "r3" / f"meas-{w}.json").read_text())
        olds = [json.loads((root / r / f"meas-{w}.json").read_text()) for r in ("r1", "r2")]
        same, n, first = same_old_cells(d, olds)
        hm = d["hit_match"]
        broken = same != n or not (0.95 <= hm <= 1.05)
        p = d["summary"]["persist"]
        seg = [s["persist"] for s in d["segments"]]
        win = [[sum(s[k] for s in seg[i:i + 6]) / 6 for i in (0, 6)] for k in ("u", "u_all")]
        print(f"== {name}(meas-{w}) · 옛 칸이 같은 토막 {same}/{n}" + (f"(처음 다른 칸 — {first})" if first else "")
              + f" · 되짚기 비 {hm:.4f} · 토막 {len(seg)}")
        print(f"  U(3 ~ 50스텝 · 깬 v) {pct(p['u'])} · 구경꾼 값을 안 뺀 꼴 {pct(p['u_raw'])} · 창마다 {100 * win[0][0]:.2f}% · {100 * win[0][1]:.2f}%")
        print(f"  U_모두(1 ~ 50 · 잠든 v 포함) {pct(p['u_all'])} · 안 뺀 꼴 {pct(p['u_all_raw'])} · 창마다 {100 * win[1][0]:.2f}% · {100 * win[1][1]:.2f}%")
        print(f"  51스텝 뒤 {pct(p['u_late'])} · 해 전체 ÷ 수입 {pct(p['harm_share'])} · 토막 수입 {num(p['income'], 0)}"
              f" · 개체-스텝당 끼니 {num(p['eaten_per_step'], 4)}")
        print(f"  일화당 다시 침(1 ~ 50) {num(p['rehit_per_ep'], 2)} · 같은 충동 구간의 몫 {num(p['same_share'])} · 깬 v의 몫 {num(p['awake_share'])}")
        print("  늦음 칸의 몫(1 ~ 50 안): " + " · ".join(f"{nm} {num(v)}" for nm, v in zip(LAG_NAMES, p["lag_share"])))
        print("  늦음 칸마다 수입 대비: " + " · ".join(f"{nm} {pct(v)}" for nm, v in zip(LAG_NAMES, p["lag_u"])))
        print(f"  구경꾼이 있던 일화: U {pct(p['u_withk'])} · 깬 v 3 ~ 50의 몫 {num(p['withk_share'])}")
        print(f"  세 개체 일화 짝당 출력(1 ~ 50) o {num(p['tri_o'])} 대 겨눈 구경꾼 {num(p['tri_k'])} · (3 ~ 50 · 깬 v) o {num(p['tri_o_mv'])}"
              f" 대 {num(p['tri_k_mv'])} · 대조 짝 {num(p['ctrl'])}")
        words[w] = word(p["u"]["mean"], p["u_all"]["mean"], broken)
        print(f"  낱말: {words[w]}")
    print("== 두 세계: " + ("같은 낱말 — " + words["a"] if words["a"] == words["b"] else f"낱말이 갈림 — 주 세계 '{words['a']}' · 되풀이 세계 '{words['b']}'"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1])))
