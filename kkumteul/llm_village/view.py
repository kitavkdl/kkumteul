"""기호 판 보기 페이지 — 실행 폴더를 읽어 HTML 한 장으로 만든다(모델을 부르지 않는다).

    python -m kkumteul.llm_village.view --run runs/llm_village/<이름> --out <파일.html>

자료는 페이지 안에 JSON으로 박아 넣는다. 속생각과 기억은 넣지 않는다. 만남 하나는
`meeting_keys` 차례의 값 목록이다(페이지를 가볍게 하려는 것).
0단계만 돈 폴더(마을 하나, 판정 없음)도 그린다.
"""
import argparse
import json
from pathlib import Path

from .config import OBJECT_GLYPHS, JudgeConfig
from .metrics import final_success, success_by_round

TEMPLATE = Path(__file__).with_name("view_template.html")
SLOT = "/*DATA*/"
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


def bundle(run_dir, jc=JudgeConfig()):
    """실행 폴더 → 페이지가 그리는 자료 묶음. 끝난 마을만 담는다."""
    d = Path(run_dir)
    meta = _read(d / "run.json")
    if meta is None:
        raise FileNotFoundError(f"실행 폴더가 아니다(run.json 없음): {d.name}")
    cfg = meta["config"]
    names = [f"main-{i}" for i in range(meta["n_main"])] + \
            [f"scramble-{i}" for i in range(meta["n_scramble"])]
    raws = [r for r in (_read(d / f"{n}.json") for n in names) if r is not None]
    prior, summary = _read(d / "prior.json"), _read(d / "summary.json")
    return {
        "name": meta["name"], "backend": meta["backend"],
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
    page = TEMPLATE.read_text()
    assert page.count(SLOT) == 1
    page = page.replace(SLOT, _embed(data))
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
          f"{'가짜 모델 — 시연용' if data['fake'] else data['backend'].get('backend')} · "
          f"{out.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
