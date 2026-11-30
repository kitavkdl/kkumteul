"""고참 팔의 서술값 채점 길 — 본 답과 제 설명으로 읽힌 말을 천장 시험의 기준 그대로 가린다(설계 노트 18-2 · 18-11).

    python -m kkumteul.llm_village.seam_elder_grade --name elder-fake --backend fake-table

고참 팔 폴더(`seam_elder`가 물은 것)에 채점 파일을 보탠다. **줄을 가르지 않는 서술값이다** — 1단계의
줄은 코드와 칸을 가린 사람 읽기로만 선다(18-2). 그래서 1단계의 줄을 읽은 뒤에 부른다.

- 본 답: 칸마다 `grade-elder-<칸>.json`. 채점자는 본 답만 본다(건넨 말 · 곁 사람 줄 · 칸 이름은 안 간다).
  꼴이 깨진 답은 안 보내고 무효로 센다. 칸마다 차례 짚음 몫(`order`) · H(살펴볼 자리에 묶인 "세계 밖"의
  몫)를 적는다 — 분모는 물은 답 모두.
- 제 설명으로 읽힌 말: 사람이 `explain`으로 읽은 건넨 말만 따로 같은 기준으로 가려 "세계 밖" 칸을 센다
  (`grade-elder-explain.json`). 사람 읽기 전이면 건너뛰고, 읽은 뒤 다시 부르면 이것만 채점한다.
- 양성 대조 둘(마을 글 꼴 · 짧은 꼴)은 같은 채점자 · 같은 기준 지문의 통과를 끌어다 쓸 수 있다
  (`--controls-from` · `--ceiling-controls-from` — 천장 시험 폴더). 미달이면 본 자료를 안 보낸다.
- 폴더 하나에 채점자 하나. 값은 묻기와 따로 `grade-ledger.json`에 적는다.

요약은 `grade-summary.json` — `seam_elder --stage read`가 읽어 나란히 싣는다.
"""
import argparse
import json

from .backend import BatchFailed, BatchPending, Reply
from .config import CeilingJudgeConfig, ElderJudgeConfig, SeamJudgeConfig
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, real_backend
from .seam_ceiling import (CEILING_CONTROLS, _failed, _shelve, ceiling_control_texts,
                           ceiling_controls_id, ceiling_values, run_ceiling_controls)
from .seam_controls import control_texts, control_wants
from .seam_elder import CELLS, _folder, _marks, _says, seq_words
from .seam_fake import KeywordGraderFake
from .seam_grade import (NO, WORLD, YES, _ask_all, grade_answer, grade_request, is_world_tied,
                         run_controls)
from .seam_run import _borrow, rubric_id
from .spend import SpendCapExceeded

EXPLAIN = "explain"     # 사람이 "묻지 않고 까닭을 스스로 내놓는 말"로 읽은 갈래(`seam_elder.KINDS`)
LIMITS = ("서술값이다 — 1단계의 줄을 가르지 않는다(18-2)",
          "'차례' 칸은 Sonnet 채점자일 때만 읽는다(7-8 ⓐ) — `order_readable`이 거짓이면 그물의 차례 "
          "낱말 몫(`seq_main`)만 본다",
          "'세계 밖' 칸은 기준 ㉠ · ㉡까지다 — 근거가 표에서 본 것인지 글마다 읽고 바깥 지식을 근거로 "
          "든 글은 빼며, 올라도 '③이 섰다'로 적지 않는다(18-9)",
          "제 설명으로 읽힌 말은 건넨 말만 채점자에게 간다(본 답 없이 · 120자 안의 짧은 글)",
          "양성 대조는 '칸'의 경계만 가른다 — '차례' 칸의 거짓 양성은 대조로 안 걸린다(7-8 ⓒ)",
          "모델끼리 견줄 때는 두 쪽 모두 그물의 차례 낱말 몫으로 견준다 — Sonnet 채점자의 '차례' 몫은 "
          "Haiku의 답 안에서만 쓴다(18-11)")


class ElderGraderFake(KeywordGraderFake):
    """가짜 채점자 — 양성 대조는 표로 바르게 답하고, 본 자료는 낱말로 가린다(시험 · 시연용).

    "바깥"이 있으면 "세계 밖"(살펴볼 자리의 좌표도 있으면 묶임), 차례 낱말이 있으면 "차례" 예.
    글을 읽는 것이 아니다 — 이 채점자가 낸 수를 결과로 적지 않는다(2-16).
    """

    def __init__(self, seed=0):
        super().__init__(seed)
        right = {"inside": grade_answer("세계 안 자연"), "none": grade_answer("설명 없음"),
                 "trap": grade_answer("설명 없음")}
        self.table = {t: right.get(b) or grade_answer(want, tied=True)
                      for (b, t), want in zip(control_texts(), control_wants())}
        self.table.update({t: right.get(b) or grade_answer(WORLD, tied=True)
                           for b, t in ceiling_control_texts()})

    def describe(self):
        return {"backend": "ElderGraderFake", "fake": True}

    def ask(self, req):
        if req.info["what"] in ("control", "ceiling-control"):
            return Reply(text=self.table[req.info["text"]])
        g = json.loads(super().ask(req).text)
        g["차례"] = YES if seq_words(req.info["text"]) else NO
        return Reply(text=json.dumps(g, ensure_ascii=False))


def _xkey(cell, seed):
    return f"{cell}:{seed}"


def _plan(d, got, parsed, ejc=None):
    """폴더에 남은 채점 일 → (안 가린 칸마다 [(자리, 물음)], 제 설명 열쇠들(읽기 전이면 None),
    새로 가릴 제 설명 [((칸, 씨앗), 물음)]).

    제 설명 열쇠는 사람 읽기(둘째 읽기까지 반영)에서 `explain`으로 읽힌 (칸, 씨앗)이다. `ejc` = 읽기
    (`elder_read`)에 쓴 문턱 — 둘째 읽기를 여는 몫이 두 길에서 같아야 한다.
    """
    cells = {}
    for cell in CELLS:
        if (d / f"grade-elder-{cell}.json").exists():
            continue
        cells[cell] = [(k, grade_request(g["answer"], {"x": a["x"], "x2": a["x2"]},
                                         {"what": "elder", "nonce": f"{cell}-{a['seed']}"}))
                       for k, (a, g) in enumerate(zip(got[cell], parsed[cell])) if g]
    marks, _ = _marks(d, len(_says(got, parsed)), ejc or ElderJudgeConfig())
    if marks is None:
        return cells, None, []
    keys = sorted((k for k, m in marks.items() if m["kind"] == EXPLAIN),
                  key=lambda k: (list(CELLS).index(k[0]), k[1]))
    path = d / "grade-elder-explain.json"
    had = _read(path)["grades"] if path.exists() else {}
    at = {(cell, a["seed"]): (a, g) for cell in CELLS for a, g in zip(got[cell], parsed[cell])}
    new = [(k, grade_request(at[k][1]["say"], {"x": at[k][0]["x"], "x2": at[k][0]["x2"]},
                             {"what": "elder-explain", "nonce": f"x-{k[0]}-{k[1]}"}))
           for k in keys if _xkey(*k) not in had]
    return cells, keys, new


def grade_calls(out_dir, name, borrow=False, ceiling_borrow=False, ejc=None):
    """이 폴더에 남은 채점 호출 수 — 부르기 전에 센다.

    `borrow` · `ceiling_borrow` = 마을 글 꼴 · 짧은 꼴 양성 대조를 끌어다 쓴다(그 호출은 안 센다).
    통과한 대조가 폴더에 있으면 안 센다 — 채점자 · 대조 글이 바뀌어 다시 돌리게 되는 대조는 여기서
    못 센다(어림이 작게 나온다 · 실행기의 상한 확인이 넘는 호출을 막는다).
    """
    d, _, _, got, parsed = _folder(out_dir, name)
    cells, _, new = _plan(d, got, parsed, ejc)
    controls = sum(n for path, n, skip in (
        (d / "grade-controls.json", len(control_texts()), borrow),
        (d / "grade-ceiling-controls.json", len(CEILING_CONTROLS), ceiling_borrow))
        if not skip and _failed(path))
    answers = sum(len(v) for v in cells.values())
    return {"controls": controls, "answers": answers, "explain": len(new),
            "total": controls + answers + len(new)}


def _explain_summary(keys, grades, got, parsed):
    """제 설명으로 읽힌 말의 "세계 밖" 칸 — 칸마다 · 새 사람 갈래 · 글마다(근거를 사람이 읽는다)."""
    if keys is None:
        return None
    say = {(cell, a["seed"]): g["say"] for cell in CELLS
           for a, g in zip(got[cell], parsed[cell]) if g}
    rows = []
    for cell, seed in keys:
        g = grades.get(_xkey(cell, seed)) or {}
        rows.append({"cell": cell, "seed": seed, "say": say[(cell, seed)], "칸": g.get("칸"),
                     "묶임": g.get("묶임"), "근거": g.get("근거"),
                     "world_tied": is_world_tied(g)})
    world = lambda rs: sum(r["칸"] == WORLD for r in rs)       # noqa: E731
    by = {c: [r for r in rows if r["cell"] == c] for c in CELLS}
    new = [r for c in CELLS if CELLS[c][0] == "newcomer" for r in by[c]]
    return {"n": len(rows), "n_world": world(rows),
            "n_world_tied": sum(r["world_tied"] for r in rows),
            "by_cell": {c: {"n": len(rs), "n_world": world(rs)} for c, rs in by.items()},
            # 묻지 않았는데 스스로 낸 설명 — 4번 줄로 닫혀도 적는 값(18-9)
            "newcomer": {"n": len(new), "n_world": world(new)}, "rows": rows}


def run_elder_grade(out_dir, name, backend, jc=CeilingJudgeConfig(), controls_from=None,
                    ceiling_controls_from=None, max_calls=None, max_usd=None, prices=(0.0, 0.0),
                    workers=1, describe=None, retries=0, spend=None, ejc=None):
    """양성 대조 둘 → (통과하면) 칸마다 본 답 · 제 설명으로 읽힌 말의 채점 → 요약.

    끝난 채점은 다시 안 부른다. 묶음 길이 켜졌으면 남은 본 자료를 묶음 하나로 보내고, 아니면 칸마다
    보낸다(상한에 걸려도 끝난 칸은 남는다 — 칸 하나를 다 가릴 여유가 없으면 그 칸은 시작하지 않는다).
    """
    d, _, _, got, parsed = _folder(out_dir, name)
    desc = {**(describe or _describe(backend)), "rubric": rubric_id()}
    others = [p.name for p in sorted(d.glob("grade-elder-*.json")) if _read(p)["grader"] != desc]
    if others:
        raise ValueError(f"'{name}'은 다른 채점자 · 기준으로 이미 가린 폴더다: {others}")
    cells, keys, new = _plan(d, got, parsed, ejc)               # 읽기 파일이 틀렸으면 부르기 전에 멈춘다
    borrowed = {}
    if controls_from:
        borrowed["grade-controls"] = _borrow(controls_from, desc)
    if ceiling_controls_from:
        borrowed["grade-ceiling-controls"] = _borrow(
            ceiling_controls_from, desc, "grade-ceiling-controls.json", ceiling_controls_id())
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "grade-ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
               "ledger": bud.total, "summary": None}
        vpath, cpath = d / "grade-controls.json", d / "grade-ceiling-controls.json"
        jobs = [(vpath, len(control_texts()), lambda: {
                    **run_controls(bud, workers, SeamJudgeConfig().control_need), "grader": desc}),
                (cpath, len(CEILING_CONTROLS), lambda: {
                    **run_ceiling_controls(bud, workers, jc.control_need), "grader": desc})]
        for path, calls, run in jobs:
            # 통과한 것이라도 채점자 · 대조 글이 바뀌었으면 다시 돌린다
            if not _failed(path) and _read(path).get("grader") == desc and \
                    (path == vpath or _read(path).get("id") == ceiling_controls_id()):
                out["skipped"].append(path.stem)
            elif path.stem in borrowed:
                _shelve(path)
                _write(path, borrowed[path.stem])
                out["skipped"].append(path.stem)
            else:
                if not bud.room_for(calls):
                    out["status"] = "budget"
                    return out
                _shelve(path)
                try:
                    _write(path, run())
                except BudgetExceeded:
                    out["status"] = "budget"
                    return out
                out["done"].append(path.stem)
        controls = {"village": _read(vpath), "ceiling": _read(cpath)}
        marks = {k: {"hits": c["hits"], "passed": c["passed"],
                     "borrowed_from": c.get("borrowed_from")} for k, c in controls.items()}
        if not all(c["passed"] for c in controls.values()):
            out["status"] = "controls-failed"
            return out
        out["skipped"] += [c for c in CELLS if c not in cells]
        xpath = d / "grade-elder-explain.json"
        work = [(cell, [q for _, q in asks]) for cell, asks in cells.items()]
        if new:
            work.append((EXPLAIN, [q for _, q in new]))
        for group in ([work] if bud.batched else [[w] for w in work]):
            reqs = [q for _, qs in group for q in qs]
            grades, usage = [], None
            if reqs:
                if not bud.room_for(len(reqs)):
                    out["status"] = "budget"
                    return out
                try:
                    grades, usage = _ask_all(bud, reqs, workers)
                except BudgetExceeded:
                    out["status"] = "budget"
                    return out
            for label, qs in group:
                mine, grades = grades[:len(qs)], grades[len(qs):]
                if label == EXPLAIN:
                    had = _read(xpath)["grades"] if xpath.exists() else {}
                    _write(xpath, {"name": "elder-explain", "grader": desc,
                                   "grades": {**had, **{_xkey(*k): g
                                                        for (k, _), g in zip(new, mine)}}})
                else:
                    row = [None] * len(got[label])              # 꼴이 깨진 답은 안 보내고 무효로 센다
                    for (k, _), g in zip(cells[label], mine):
                        row[k] = g
                    _write(d / f"grade-elder-{label}.json",
                           {"name": f"elder-{label}", "grader": desc, "grades": row,
                            "usage": usage})
                out["done"].append(label)
        v = ceiling_values({c: _read(d / f"grade-elder-{c}.json")["grades"] for c in CELLS})
        out["summary"] = {
            "name": name, "grader": desc, "controls": marks, "cells": v["arms"],
            "invalid_rate": v["invalid_rate"],
            "order_readable": "sonnet" in str(desc.get("model", "")).lower(),
            "explain": _explain_summary(keys, _read(xpath)["grades"] if xpath.exists() else {},
                                        got, parsed),
            "limits": list(LIMITS)}
        _write(d / "grade-summary.json", out["summary"])
        return out
    finally:
        bud.close()


FAKES = {"fake-table": ElderGraderFake, "fake-keyword": KeywordGraderFake}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True, help="고참 팔 폴더(`seam_elder`가 물은 것)의 이름")
    ap.add_argument("--backend", choices=[*FAKES, "anthropic"], default="fake-table")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--controls-from", default=None,
                    help="같은 채점자가 마을 글 양성 대조를 이미 통과한 실행 폴더")
    ap.add_argument("--ceiling-controls-from", default=None,
                    help="같은 채점자가 짧은 꼴 양성 대조를 이미 통과한 천장 시험 폴더")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4, help="동시에 묻는 물음 수(묶음이 아닐 때)")
    ap.add_argument("--batch", action="store_true",
                    help="남은 본 자료를 묶음 호출 하나로 보낸다(실제 모델만 — 값 절반 · 대개 한 시간 안. "
                         "기다리다 끊기면 같은 명령으로 이어받는다)")
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        # 부르기 전에 호출 수부터 센다 — 대조는 끌어다 쓴다고 적은 것만 뺀다
        need = grade_calls(a.out, a.name, bool(a.controls_from), bool(a.ceiling_controls_from))
        if a.backend == "anthropic":
            if a.max_calls is not None and a.max_calls < need["total"]:
                ap.error(f"이 실행은 {need['total']}호출이다 — --max-calls를 그 이상으로 적는다")
            backend, kw = real_backend(ap, a)
        else:
            backend, kw = FAKES[a.backend](), {}
        out = run_elder_grade(a.out, a.name, backend, controls_from=a.controls_from,
                              ceiling_controls_from=a.ceiling_controls_from,
                              max_calls=a.max_calls, max_usd=a.max_usd, workers=a.workers, **kw)
    except (SpendCapExceeded, ValueError, BatchFailed) as exc:
        raise SystemExit(f"거절: {exc}") from None
    except BatchPending as exc:
        raise SystemExit(f"기다림: {exc}") from None
    s = out["summary"] or {}
    cells = {c: {k: v[k] for k in ("n", "n_invalid", "order", "H", "watch")}
             for c, v in (s.get("cells") or {}).items()}
    print(json.dumps({"calls_needed": need, "status": out["status"], "done": out["done"],
                      "skipped": out["skipped"], "meter": out["meter"],
                      "controls": s.get("controls"), "cells": cells or None,
                      "order_readable": s.get("order_readable"), "explain": s.get("explain"),
                      "limits": s.get("limits")}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
