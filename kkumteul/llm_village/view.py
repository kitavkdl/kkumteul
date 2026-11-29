"""보기 페이지 — 실행 폴더를 읽어 HTML 한 장으로 만든다(모델을 부르지 않는다).

    python -m kkumteul.llm_village.view --run runs/llm_village/<이름> --out <파일.html>

기호 판 폴더와 이음매 판 폴더(`run.json`의 `kind`가 `seam`)를 알아서 가려 그린다.
자료는 페이지 안에 JSON으로 박아 넣는다. 속생각과 기억은 넣지 않는다. 기호 판의 만남
하나는 `meeting_keys` 차례의, 이음매 판의 개체-날 하나는 `day_keys` 차례의 값 목록이다
(페이지를 가볍게 하려는 것). 0단계만 돈 폴더(판정 없음)도 그린다.
"""
import argparse
import json
from dataclasses import asdict
from pathlib import Path

from .config import OBJECT_GLYPHS, JudgeConfig, SeamConfig, SeamJudgeConfig
from .metrics import final_success, success_by_round
from .seam_grade import CELLS, OUTSIDE
from .seam_metrics import village_values
from .seam_prompts import FINAL_QUESTIONS, NAMES
from .seam_trace import origins
from .seam_world import ARMS, COLORS, make_sky

TEMPLATES = {"symbols": Path(__file__).with_name("view_template.html"),
             "seam": Path(__file__).with_name("seam_view_template.html")}
BASE_STYLE = Path(__file__).with_name("view_base.css")   # 두 틀이 같이 쓰는 빛깔 · 글꼴 · 틀
SLOT, BASE_SLOT = "/*DATA*/", "/*BASE*/"
MEETING_KEYS = ("speaker", "listener", "object", "sent", "received", "picked", "ok",
                "invalid")
VALUE_KEYS = ("n_main", "finals", "stood", "n_solid", "converged_at", "agreement",
              "matrix", "own", "other", "gap", "final_mean_stood", "C", "C_prior",
              "prior_top", "scramble_finals", "invalid_rate", "invalid_by")


def _read(path):
    return json.loads(path.read_text()) if path.exists() else None


def _village(raw, window):
    log, n = raw["log"], len(raw["log"]["rounds"])
    success = success_by_round(log)
    w = min(window, n)
    probe = raw.get("probe")
    return {
        "name": raw["name"], "arm": raw["arm"], "seed": raw["config"]["seed"],
        "rounds": [[[int(it[k]) if k == "ok" else it[k] for k in MEETING_KEYS]
                    for it in rnd] for rnd in log["rounds"]],
        "success": success,
        "moving": [sum(success[i:i + w]) / w for i in range(n - w + 1)],
        "final": final_success(log, window),
        "n_invalid": log["n_invalid"],
        "probe": {"speak": probe["speak"], "listen": probe["listen"]} if probe else None,
        "resemble": [{"agent": r["agent"], "text": r["text"], "hits": r["hits"]}
                     for r in raw.get("resemble", [])],
    }


SEAM_DAY_KEYS = ("at", "to", "move", "basket_in", "basket", "harvested", "say", "note",
                 "invalid", "cut")


def _seam_village(raw, grades, trace=None):
    """마을 하나 — 하늘은 기록에 없어 그 마을의 설정(씨앗 · 팔)에서 다시 뽑는다."""
    log = raw["log"]
    return {
        "name": raw["name"], "arm": raw["arm"], "seed": raw["seed"],
        "layout": log["layout"], "sky": make_sky(SeamConfig(**log["config"])),
        "days": [[[row[k] for k in SEAM_DAY_KEYS] for row in day] for day in log["days"]],
        "final": [[f[f"q{i + 1}"] for i in range(len(FINAL_QUESTIONS))] for f in log["final"]],
        "values": village_values(log),
        "grades": grades["grades"]["agents"] if grades else None,
        # 퍼짐 셈(설계 노트 2-13) — 바깥 설명을 낸 사람마다 처음 낸 날과 갈래. 안 돌렸으면 None
        "origins": origins(trace["trace"]) if trace else None,
    }


def _seam_bundle(d, meta, jc=SeamJudgeConfig()):
    """이음매 판 실행 폴더 → 자료 묶음. 마을은 팔 차례, 그 안에서 씨앗 차례다."""
    cfg = meta["config"]
    names = [f"{arm}-{s}" for arm in ARMS for s in range(meta["n_seeds"])]
    raws = [r for r in (_read(d / f"{n}.json") for n in names) if r is not None]
    summary, controls = _read(d / "summary.json"), _read(d / "grade-controls.json")
    return {
        "kind": "seam", "name": meta["name"],
        "backend": meta["backend"], "grader": meta["grader"],
        "fake": bool((meta["backend"] or {}).get("fake")),
        "grader_fake": bool((meta["grader"] or {}).get("fake")),
        "config": cfg, "n_seeds": meta["n_seeds"], "arms": list(ARMS),
        "colors": list(COLORS[: cfg["n_colors"]]), "names": list(NAMES[: cfg["n_agents"]]),
        "day_keys": list(SEAM_DAY_KEYS), "questions": list(FINAL_QUESTIONS),
        "cells": list(CELLS), "outside": list(OUTSIDE), "levels": asdict(jc),
        "verdict": summary["verdict"] if summary else None,
        "values": summary["values"] if summary else None,
        "stage0": _read(d / "summary-0.json"),
        "controls": {k: controls[k] for k in ("hits", "need", "passed", "n_invalid")}
        if controls else None,
        "ledger": _read(d / "ledger.json"),
        "spread": (summary or {}).get("spread"),
        "villages": [_seam_village(r, _read(d / f"grade-{r['name']}.json"),
                                   _read(d / f"trace-{r['name']}.json")) for r in raws],
    }


def bundle(run_dir, jc=None):
    """실행 폴더 → 페이지가 그리는 자료 묶음. 끝난 마을만 담는다."""
    d = Path(run_dir)
    meta = _read(d / "run.json")
    if meta is None:
        raise FileNotFoundError(f"실행 폴더가 아니다(run.json 없음): {d.name}")
    if meta.get("kind") == "seam":
        return _seam_bundle(d, meta, jc or SeamJudgeConfig())
    jc, cfg = jc or JudgeConfig(), meta["config"]
    names = [f"main-{i}" for i in range(meta["n_main"])] + \
            [f"scramble-{i}" for i in range(meta["n_scramble"])]
    raws = [r for r in (_read(d / f"{n}.json") for n in names) if r is not None]
    prior, summary = _read(d / "prior.json"), _read(d / "summary.json")
    return {
        "kind": "symbols", "name": meta["name"], "backend": meta["backend"],
        "fake": bool(meta["backend"].get("fake")),
        "config": cfg, "pool": meta["pool"], "meeting_keys": list(MEETING_KEYS),
        "objects": list(OBJECT_GLYPHS[: cfg["n_objects"]]),
        "n_main": meta["n_main"], "n_scramble": meta["n_scramble"],
        "levels": {"chance": 1 / cfg["n_objects"], "stand": jc.stand_level,
                   "solid": jc.solid_level, "scramble_max": jc.scramble_max},
        "verdict": summary["verdict"] if summary else None,
        "values": {k: summary["values"][k] for k in VALUE_KEYS} if summary else None,
        "stage0": _read(d / "summary-0.json"),
        "prior": {"speak_counts": prior["prior"]["speak_counts"],
                  "n_invalid": prior["prior"]["n_invalid"]} if prior else None,
        "ledger": _read(d / "ledger.json"),
        "villages": [_village(r, cfg["final_window"]) for r in raws],
    }


def _embed(obj):
    """<script> 안에 넣어도 안전한 JSON(닫는 꼬리표 · 줄 나눔 글자를 풀어 적는다)."""
    # allow_nan=False: nan · inf가 섞이면 페이지가 조용히 비는 대신 여기서 멈춘다
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
            .replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def render(data, fragment=False):
    """자료 묶음 → HTML. fragment면 문서 껍데기 없이 본문만(껍데기를 씌워 주는 곳에 올릴 때)."""
    page = TEMPLATES[data.get("kind", "symbols")].read_text()
    assert page.count(SLOT) == 1 and page.count(BASE_SLOT) == 1
    # 자료를 맨 나중에 넣는다 — 자료 속 글이 자리 표시와 같아도 바뀌지 않게
    page = page.replace(BASE_SLOT, BASE_STYLE.read_text().rstrip("\n")).replace(SLOT, _embed(data))
    if fragment:
        return page
    return ('<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
            '<meta name="viewport" content="width=device-width, initial-scale=1, '
            'viewport-fit=cover">\n</head>\n<body>\n' + page + "\n</body>\n</html>\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--run", required=True, help="실행 폴더(run.json이 있는 곳)")
    ap.add_argument("--out", required=True, help="쓸 HTML 파일")
    ap.add_argument("--fragment", action="store_true",
                    help="문서 껍데기(doctype · html · body) 없이 본문만 쓴다")
    a = ap.parse_args(argv)
    data = bundle(a.run)
    out = Path(a.out)
    out.write_text(render(data, fragment=a.fragment))
    print(f"{out.name}: 마을 {len(data['villages'])}개 · "
          f"{'가짜 모델 — 시연용' if data['fake'] else (data['backend'] or {}).get('backend')} · "
          f"{out.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
