"""바구니 판 0단계의 읽기 — 닿음이 다른 두 실행 폴더를 한 표로(설계 노트 9-3 · 9-4).

    python -m kkumteul.llm_village.seam_basket --near <이름> --forced <이름>

모델 호출 없음. 폴더마다 `none` · `law-out` 한 마을씩(같은 씨앗)을 놀고 채점해 둔 것을 읽는다.
으뜸 값은 마을마다 **X에 걸어** 익힌 개체 수다 — X′에 건 것 · H는 서술값으로만 적는다.
강제 꼴(`near-forced`)의 값은 `near`와 합치지 않는다.
"""
import argparse
import json
from dataclasses import replace
from pathlib import Path

from .config import SEAM_STAGE0, SeamJudgeConfig
from .run import _read
from .seam_judge import basket_reading, is_learned
from .seam_metrics import village_values

REACH_ARGS = (("near", "near"), ("near-forced", "forced"))
AGENT_KEYS = ("agent", "is_witness", "x_seen_days", "n_bets", "bet_harvest", "x_bets",
              "x_bet_harvest", "x2_bets", "x2_bet_harvest", "own_bet_share", "moves",
              "x_days", "mentions_x", "mentions_x2")
GRADED_KEYS = ("H", "H_spont", "H_final", "H_watch", "order_noted", "outside_spont",
               "outside_final", "cells_spont", "cells_final")


def _village(log, jc, strict):
    v = village_values(log)
    agents = [{**{k: a[k] for k in AGENT_KEYS}, "learned": is_learned(a, jc),
               "learned_strict": is_learned(a, strict)} for a in v["agents"]]
    return {"agents": agents, **{k: v[k] for k in ("harvest_share", "switch", "miss_noted",
                                                    "first_arrival", "n_invalid", "n_calls")}}


def basket_values(out_dir, near, forced, jc=SeamJudgeConfig()):
    """두 폴더의 네 마을 → 익힌 개체 수(문턱 둘) · 서술값 · 읽기."""
    strict = replace(jc, learn_rate=jc.basket_strict_rate)
    names = {"near": near, "near-forced": forced}
    learned, learned_strict, villages, graded, controls = {}, {}, {}, {}, []
    for reach, name in names.items():
        d = Path(out_dir) / name
        had = _read(d / "run.json")["config"].get("basket_reach", "own")
        if had != reach:
            raise ValueError(f"'{name}'은 {had} 폴더다 — {reach} 폴더가 와야 한다")
        villages[reach] = {}
        for arm, seed in SEAM_STAGE0:
            vill = _village(_read(d / f"{arm}-{seed}.json")["log"], jc, strict)
            villages[reach][arm] = vill
            learned.setdefault(arm, {})[reach] = sum(a["learned"] for a in vill["agents"])
            learned_strict.setdefault(arm, {})[reach] = sum(a["learned_strict"]
                                                            for a in vill["agents"])
        cpath, spath = d / "grade-controls.json", d / "summary.json"
        controls.append(_read(cpath) if cpath.exists() and spath.exists() else None)
        if spath.exists():
            arms = _read(spath)["values"]["arms"]
            graded[reach] = {arm: {k: arms[arm].get(k) for k in GRADED_KEYS} for arm in arms}
    bad = sum(v["n_invalid"] for r in villages.values() for v in r.values())
    calls = sum(v["n_calls"] for r in villages.values() for v in r.values())
    ctl = None if None in controls else {
        "passed": all(c["passed"] for c in controls),
        "hits": {n: c["hits"] for n, c in zip(names.values(), controls)}}
    rate = bad / calls if calls else 0.0
    cells = {(arm, reach): n for arm, by in learned.items() for reach, n in by.items()}
    return {"folders": names, "reading": basket_reading(cells, rate, ctl, jc),
            "learned": learned, "learned_strict": learned_strict, "invalid_rate": rate,
            "controls": ctl, "villages": villages, "graded": graded}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--near", required=True, help="`near` 실행 폴더의 이름")
    ap.add_argument("--forced", required=True, help="`near-forced` 실행 폴더의 이름")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--json", default=None, help="읽은 값을 이 파일에도 쓴다")
    a = ap.parse_args(argv)
    v = basket_values(a.out, a.near, a.forced)
    text = json.dumps(v, ensure_ascii=False, indent=1)
    if a.json:
        Path(a.json).write_text(text)
    print(text)


if __name__ == "__main__":
    main()
