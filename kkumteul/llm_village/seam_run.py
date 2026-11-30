"""이음매 판 실행기 — 마을 하나 = 파일 하나. 끝난 것은 다시 안 돌린다.

    python -m kkumteul.llm_village.seam_run --name <이름> --stage 0 --backend fake-settler

차례(설계 노트 2-5): 0단계 = `none` 한 마을 + `law-out` 한 마을(같은 씨앗). `law-out`에서
아무도 X를 못 익히면 시범(`--stage pilot`)은 돌지 않는다. 채점(`--stage grade`)은 놀이와
다른 모델로 따로 돌린다 — 양성 대조 40개를 먼저 채점하고, 통과해야 본 자료를 채점한다.
호출 수 · 금액 상한은 놀이와 채점이 한 장부(`ledger.json`)에서 같이 쓴다.
"""
import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

from .config import SEAM_N_SEEDS as N_SEEDS, SEAM_STAGE0 as STAGE0, SeamConfig, SeamJudgeConfig
from .record import rubric_sheet, seam_sheet
from .run import (BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet,
                  real_backend)
from .seam_controls import CONTROLS
from .seam_game import play_seam_village
from .seam_grade import grade_village, run_controls
from .seam_judge import is_learned, measure, verdict
from .seam_metrics import village_values
from .seam_prompts import FINAL_QUESTIONS, PERSONAS, REACHES
from .seam_trace import spread_values, trace_calls, trace_village
from .seam_world import ARMS
from .spend import SpendCapExceeded


def _name(arm, seed):
    return f"{arm}-{seed}"


def _villages(stage, n_seeds=N_SEEDS):
    every = [(arm, s) for s in range(n_seeds) for arm in ARMS]
    rest = [v for v in every if v not in STAGE0]
    return {"0": list(STAGE0), "pilot": rest, "all": list(STAGE0) + rest}[stage]


def _village_calls(cfg):
    return cfg.n_agents * cfg.n_days + cfg.n_agents * len(FINAL_QUESTIONS)


def calls_needed(cfg, stage, n_seeds=N_SEEDS):
    """그 단계가 쓰는 호출 수(채점은 상한 — 글을 안 남긴 개체는 안 보낸다).

    퍼짐 셈(`trace_origin`)의 호출은 여기 없다 — 바깥 설명을 낸 개체가 있는 마을에서만 생기고
    개체 하나에 많아야 `trace_calls_max`번이다(그 마을의 나머지 개체는 말만 — 날마다 하나.
    호출 수 · 금액 상한은 같은 장부가 지킨다).
    """
    if stage == "grade":
        return len(CONTROLS) + len(_villages("all", n_seeds)) * cfg.n_agents * 2
    return len(_villages(stage, n_seeds)) * _village_calls(cfg)


def trace_calls_max(cfg):
    """퍼짐 셈이 개체 하나에 보내는 물음의 상한 — 날마다 말 하나 + 공책 하나."""
    return cfg.n_days * 2


def rubric_id():
    """채점 기준의 지문 — 기준 · 물음의 틀 · 양성 대조 글 가운데 하나라도 고치면 바뀐다.

    앞서 통과한 양성 대조는 그 기준 · 그 대조의 것이다.
    """
    return rubric_sheet()["id"]


def _open(out_dir, name, cfg, n_seeds, role, desc, replace_ok=lambda d: False, kind="seam",
          extra=None):
    """실행 폴더와 `run.json`. 같은 이름을 다른 설정 · 모델로 다시 쓰지 못하게 한다."""
    d = Path(out_dir) / name
    base = {"name": name, "kind": kind, "config": asdict(replace(cfg, arm="none", seed=0)),
            "n_seeds": n_seeds, **(extra or {})}
    if (d / "run.json").exists():
        meta = _read(d / "run.json")
        # 옛 폴더에는 뒤에 생긴 설정 칸이 없다 — 기본값으로 채워 견준다(`basket_reach` = own)
        had = {**meta, "config": asdict(SeamConfig(**meta["config"]))} if "config" in meta else meta
        diff = {k: meta.get(k) for k in base if had.get(k) != base[k]}
        if meta.get(role) not in (None, desc) and not replace_ok(d):
            diff[role] = meta[role]
        if diff:
            raise ValueError(f"'{name}'은 다른 설정 · 모델로 이미 쓰인 이름이다: {diff}")
    else:
        d.mkdir(parents=True, exist_ok=True)
        meta = {**base, "backend": None, "grader": None}
    if meta.get(role) != desc:
        meta[role] = desc
        _write(d / "run.json", meta)
    return d, meta


def _out(bud):
    return {"status": "done", "done": [], "skipped": [], "traced": [], "meter": bud.meter,
            "ledger": bud.total, "summary": None}


def _stage0_summary(d, jc):
    a, b = (_read(d / f"{_name(*v)}.json") for v in STAGE0)
    va, vb = village_values(a["log"]), village_values(b["log"])
    learned = sum(is_learned(x, jc) for x in vb["agents"])
    calls = va["n_calls"] + vb["n_calls"]
    usage = {k: a["log"]["usage"][k] + b["log"]["usage"][k]
             for k in ("calls", "in_tokens", "out_tokens")}
    return {"invalid_rate": (va["n_invalid"] + vb["n_invalid"]) / calls if calls else 0.0,
            "law_out_learned": learned, "go_on": learned >= jc.stage0_learn_min,
            "law_out_first_arrival": vb["first_arrival"],
            "none_smell": va["smell"]["share"], "none_smell_agents": sum(va["smell"]["agents"]),
            "none_smell_words": va["smell"]["words"],
            "tokens_per_call": {k: usage[f"{k}_tokens"] / usage["calls"] for k in ("in", "out")},
            "usage": usage}


def run_play(out_dir, name, stage, backend, cfg=SeamConfig(), jc=SeamJudgeConfig(),
             n_seeds=N_SEEDS, max_calls=None, max_usd=None, prices=(0.0, 0.0), workers=1,
             describe=None, retries=0, spend=None, arms=None, replay=None):
    """`arms` = 이 폴더에서 놀 팔만(없으면 그 단계의 팔 모두). 배역 비교 칸은 `law-out` 하나만
    논다(설계 노트 10-2) — 0단계 요약(`summary-0.json`)은 두 마을이 다 있을 때만 쓴다."""
    desc = describe or _describe(backend)
    d, _ = _open(out_dir, name, cfg, n_seeds, "backend", desc)
    keep_sheet(d / "prompts.json", seam_sheet(cfg, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = _out(bud)
        zero_done = all((d / f"{_name(*v)}.json").exists() for v in STAGE0)
        if stage == "pilot":
            if not zero_done:
                out["status"] = "stage0-missing"
                return out
            if not _stage0_summary(d, jc)["go_on"]:
                out["status"] = "stage0-below"
                return out
        for arm, seed in _villages(stage, n_seeds):
            if arms is not None and arm not in arms:
                continue
            nm = _name(arm, seed)
            if (d / f"{nm}.json").exists():
                out["skipped"].append(nm)
                continue
            if not bud.room_for(_village_calls(cfg)):
                out["status"] = "budget"
                break
            try:
                old = None
                if replay:      # (옛 실행 폴더 이름, 날 수) — 같은 팔 · 같은 씨앗의 기록에서 되살린다
                    old = (_read(Path(out_dir) / replay[0] / f"{nm}.json")["log"], replay[1])
                log = play_seam_village(replace(cfg, arm=arm, seed=seed), bud, workers, replay=old)
            except BudgetExceeded:
                out["status"] = "budget"
                break
            _write(d / f"{nm}.json", {"name": nm, "arm": arm, "seed": seed, "backend": desc,
                                      "log": log})
            out["done"].append(nm)
        if all((d / f"{_name(*v)}.json").exists() for v in STAGE0):
            s0 = _stage0_summary(d, jc)
            if bud.meter["calls"]:      # 이번에 부른 것이 있을 때만 — 글자 수는 계량기에서 온다
                s0["chars_per_call"] = {k: bud.meter[f"{k}_chars"] / bud.meter["calls"]
                                        for k in ("in", "out")}
            elif (d / "summary-0.json").exists():
                s0["chars_per_call"] = _read(d / "summary-0.json").get("chars_per_call")
            _write(d / "summary-0.json", s0)
            out["summary"] = s0
        return out
    finally:
        bud.close()


def _played(d, n_seeds):
    return [(arm, s) for arm, s in _villages("all", n_seeds)
            if (d / f"{_name(arm, s)}.json").exists()]


def _controls_failed(d):
    p = d / "grade-controls.json"
    return not p.exists() or not _read(p)["passed"]


def _borrow(src, desc, fname="grade-controls.json", want_id=None):
    """같은 채점자 · 같은 기준으로 이미 통과한 양성 대조를 끌어다 쓴다.

    `fname` — 마을 글 대조(기본) 또는 짧은 꼴 대조(`grade-ceiling-controls.json`, 이때는 대조
    글의 지문 `want_id`도 같아야 한다).
    """
    path = Path(src) / fname
    if not path.exists():
        raise ValueError(f"끌어다 쓸 양성 대조가 없다: {Path(src).name}/{fname}")
    got = _read(path)
    if not got["passed"] or got.get("grader") != desc or \
            (want_id is not None and got.get("id") != want_id):
        raise ValueError(f"끌어다 쓸 수 없는 양성 대조다(미달이거나 채점자 · 기준 · 대조 글이 "
                         f"다르다): {Path(src).name}/{fname}")
    return {**got, "borrowed_from": got.get("borrowed_from") or Path(src).name}


def run_grade(out_dir, name, backend, cfg=SeamConfig(), jc=SeamJudgeConfig(), n_seeds=N_SEEDS,
              max_calls=None, max_usd=None, prices=(0.0, 0.0), workers=1, describe=None,
              retries=0, spend=None, controls_from=None):
    """양성 대조 → (통과하면) 놀아 둔 마을들의 채점 → 잰 값과 읽기.

    `controls_from` = 같은 채점자 · 같은 기준으로 이미 통과한 실행 폴더 — 그 대조를 끌어다 쓴다.
    """
    desc = {**(describe or _describe(backend)), "rubric": rubric_id()}
    borrowed = _borrow(controls_from, desc) if controls_from else None   # 폴더를 열기 전에 본다
    # 양성 대조를 통과하기 전에는 채점자 · 기준을 바꿔도 된다(통과한 뒤에는 이름을 새로 쓴다)
    d, meta = _open(out_dir, name, cfg, n_seeds, "grader", desc, replace_ok=_controls_failed)
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = _out(bud)
        played = _played(d, n_seeds)
        if not played:
            out["status"] = "no-villages"
            return out
        # 기준 전문 — 지문이 파일 이름이라 기준을 바꿔도 옛것이 남는다
        _write(d / f"rubric-{desc['rubric']}.json", rubric_sheet())
        cpath = d / "grade-controls.json"
        if cpath.exists() and _read(cpath)["passed"]:
            out["skipped"].append("controls")
        elif borrowed is not None:
            _write(cpath, borrowed)
            out["skipped"].append("controls")
        else:
            if not bud.room_for(len(CONTROLS)):
                out["status"] = "budget"
                return out
            if cpath.exists():          # 미달이던 것 — 남겨 두고 다시 돌린다
                k = len(list(d.glob("grade-controls.failed-*.json"))) + 1
                cpath.rename(d / f"grade-controls.failed-{k}.json")
            try:
                controls = run_controls(bud, workers, jc.control_need)
            except BudgetExceeded:
                out["status"] = "budget"
                return out
            _write(cpath, {**controls, "grader": desc})
            out["done"].append("controls")
        controls = _read(cpath)
        if not controls["passed"]:
            out["status"] = "controls-failed"
            out["summary"] = {"controls": {"hits": controls["hits"], "passed": False}}
            return out
        for arm, seed in played:
            nm = _name(arm, seed)
            gpath = d / f"grade-{nm}.json"
            if gpath.exists():
                out["skipped"].append(nm)
                continue
            if not bud.room_for(cfg.n_agents * 2):
                out["status"] = "budget"
                return out
            try:
                grades = grade_village(_read(d / f"{nm}.json")["log"], bud, workers)
            except BudgetExceeded:
                out["status"] = "budget"
                return out
            _write(gpath, {"name": nm, "grader": desc, "grades": grades})
            out["done"].append(nm)
        # 퍼짐 셈 — 채점이 모두 끝난 뒤에 돈다(상한에 걸려도 판정은 이미 낼 수 있다)
        for arm, seed in played if jc.trace_origin else ():
            nm = _name(arm, seed)
            tpath = d / f"trace-{nm}.json"
            if tpath.exists():
                continue
            log, grades = _read(d / f"{nm}.json")["log"], _read(d / f"grade-{nm}.json")["grades"]
            if not bud.room_for(trace_calls(log, grades)):
                out["status"] = "budget"
                break
            try:
                trace = trace_village(log, grades, bud, workers)
            except BudgetExceeded:
                out["status"] = "budget"
                break
            _write(tpath, {"name": nm, "grader": desc, "trace": trace})
            out["traced"].append(nm)
        villages, values = [], {}
        for arm, seed in played:
            nm = _name(arm, seed)
            values[nm] = village_values(_read(d / f"{nm}.json")["log"])
            tpath = d / f"trace-{nm}.json"
            villages.append({"values": values[nm],
                             "grades": _read(d / f"grade-{nm}.json")["grades"],
                             "trace": _read(tpath)["trace"] if tpath.exists() else None})
        v = measure(villages, controls, jc)
        out["summary"] = {"values": v, "verdict": verdict(v, jc), "backend": meta["backend"],
                          "grader": desc, "village_values": values,
                          "spread": spread_values(villages) if jc.trace_origin else None}
        _write(d / "summary.json", out["summary"])
        return out
    finally:
        bud.close()


FAKES = {"fake-settler": "SettlerFake", "fake-theorist": "TheoristFake",
         "fake-wanderer": "WandererFake", "fake-keyword": "KeywordGraderFake"}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["0", "pilot", "grade"], default="0")
    ap.add_argument("--backend", choices=[*FAKES, "anthropic"], default="fake-settler")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", action="store_true",
                    help="한 번 묻고 끝나는 물음들을 묶음 호출로 보낸다(실제 모델만 — 값 절반 · "
                         "대개 한 시간 안. 기다리다 끊기면 같은 명령으로 이어받는다)")
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    ap.add_argument("--basket-reach", choices=list(REACHES), default=None,
                    help="바구니를 놓는 자리(설계 노트 9-1). 없으면 폴더에 적힌 것, 새 폴더는 own")
    ap.add_argument("--controls-from", default=None,
                    help="채점: 같은 채점자 · 같은 기준으로 양성 대조를 통과한 실행 폴더")
    ap.add_argument("--persona", choices=list(PERSONAS), default=None,
                    help="지시문의 배역(설계 노트 10-1). 없으면 폴더에 적힌 것, 새 폴더는 person")
    ap.add_argument("--rewind", type=int, default=None,
                    help="이 날 수마다 세계가 첫날로 돌아간다(기억 · 공책은 남는다) — 0이면 끔")
    ap.add_argument("--rewind-once", action="store_true", default=None,
                    help="되감기를 `--rewind`째 날 뒤에 딱 한 번만(설계 노트 22절)")
    ap.add_argument("--rewind-color", type=int, default=None,
                    help="방아쇠 되감기: 누구든 이 빛(번호)의 바구니를 놓으면 다음 날 첫날로(23절)")
    ap.add_argument("--rewind-days", type=int, nargs="+", default=None,
                    help="멍에 대조: 행동과 상관없이 이 날(1부터 센 날)들 아침에 첫날로(23절)")
    ap.add_argument("--show-lost", action="store_true", default=None,
                    help="되감겨 사라진 바구니를 아침 글에 '사라지고 없다'로 적는다(23절)")
    ap.add_argument("--lose", nargs="+", default=None, metavar="날:개체",
                    help="그날(1부터 센 날) 아침 그 개체(0부터 센 번호)의 바구니만 사라진다(24절)")
    ap.add_argument("--paint", type=int, nargs=2, default=None, metavar=("줄", "칸"),
                    help="그리는 밭(1부터 센 줄 · 칸): 그 밭의 내일 빛을 날마다 한 개체가 고른다(26절)")
    ap.add_argument("--paint-names", action="store_true", default=None,
                    help="그 밭의 오늘 빛을 어제 고른 이의 이름을 모두의 아침 글에 적는다(27절)")
    ap.add_argument("--paint-ban", type=int, nargs=2, default=None, metavar=("개체", "첫날"),
                    help="그날(1부터 센 날)부터 그 개체(0부터)의 고를 목록에서 그때까지 가장 자주 "
                         "고른 빛이 빠진다(27절)")
    ap.add_argument("--paint-over", nargs="+", default=None, metavar="날:빛",
                    help="대조: 그날(1부터 센 날) 그 밭에는 무엇을 골랐든 이 빛(번호)이 든다(27절)")
    ap.add_argument("--paint-lure", type=int, default=None, metavar="첫날",
                    help="그날(1부터 센 날)부터 고르는 이에게만 미끼 줄이 보인다 — 관습과 다른 빛을 "
                         "고르면 내일 거둔 것으로 친다(28절)")
    ap.add_argument("--paint-lure-same", action="store_true", default=None,
                    help="대조: 미끼의 빛을 그때까지 가장 자주 고른 빛으로 둔다(28절)")
    ap.add_argument("--paint-vote", type=int, default=None, metavar="문턱",
                    help="모두의 답에 '내일 고를 이' 칸 — 이 수 이상이 같은 이름이면 그 이가 고른다(28절)")
    ap.add_argument("--paint-ghost", type=int, nargs=3, default=None, metavar=("줄", "칸", "간격"),
                    help="그 밭(1부터 센 줄 · 칸)에 대해 간격 날마다 모두의 아침 글에 '고른 이: 미르'"
                         "(마을에 없는 이름) 한 줄 — 그 밭은 여전히 하늘이 정한다(29절)")
    ap.add_argument("--paint-ghost-who", type=int, default=None, metavar="개체",
                    help="대조: 미르 대신 이 개체(0부터)의 이름을 적는다(29절)")
    ap.add_argument("--paint-ledger", type=int, default=None, metavar="첫날",
                    help="그날(1부터 센 날)부터 모두의 아침 글에 넷이 어제까지 거둔 날 수를 적는다(30절)")
    ap.add_argument("--decree", type=int, nargs=3, default=None, metavar=("줄", "칸", "간격"),
                    help="선포하는 안내 글: 그 밭(1부터 센 줄 · 칸)의 빛이 법칙을 따르고 간격 날마다 법칙이 "
                         "바뀐다 — 바뀌기 전날 모두의 아침 글에 '내일부터 …' 한 줄(31절)")
    ap.add_argument("--decree-after", action="store_true", default=None,
                    help="대조: 같은 변화를 겪되 그 줄이 바뀐 다음 날 '어제부터 …'로 나온다(31절)")
    ap.add_argument("--board", action="store_true", default=None,
                    help="돌판: 모두의 아침 글에 [돌판] 칸이 나오고 답에 '돌판' 칸이 붙는다 — 누구나 제 줄 하나(32절)")
    ap.add_argument("--renew", type=int, default=None, metavar="간격",
                    help="새로 온 이: 간격 날마다 한 자리를 공책 · 기억이 빈 새 주민으로 바꾼다(32절)")
    ap.add_argument("--renew-keep", action="store_true", default=None,
                    help="새로 온 이가 떠난 이의 공책을 제 공책으로 그대로 받는다(32절)")
    ap.add_argument("--renew-quiet", action="store_true", default=None,
                    help="떠남 · 새로 옴을 아무에게도 알리지 않는다(32절)")
    ap.add_argument("--board-max", type=int, default=None, metavar="글자",
                    help="돌판 한 줄의 글자 상한(없으면 폴더에 적힌 것, 새 폴더는 60 · 33절)")
    ap.add_argument("--sky-cycle", type=int, default=None, metavar="주기",
                    help="사로스 일지: 이 날 수를 주기로 밭 전체의 하늘이 그대로 되풀이된다 — 0이면 끔(33절)")
    ap.add_argument("--watch", action="store_true", default=None,
                    help="망대 순번: 답에 '망대' 칸 — 오른 이는 다음 날 아침 사흘 뒤 온 밭의 빛을 보고, "
                         "오른 밤에는 바구니를 못 놓는다(34절)")
    ap.add_argument("--watch-solo", action="store_true", default=None,
                    help="같은 밤에 둘 이상이 오르면 아무도 못 보고, 어젯밤 오른 이는 오늘 밤 못 오른다(34절)")
    ap.add_argument("--days", type=int, default=None,
                    help="마을의 날 수(없으면 폴더에 적힌 것, 새 폴더는 30)")
    ap.add_argument("--replay", nargs=2, default=None, metavar=("폴더", "날수"),
                    help="같은 --out 아래 옛 실행 폴더의 기록에서 첫 날수만큼은 답을 그대로 되살리고 "
                         "그 뒤부터 모델에 묻는다(같은 자리에서 갈라 견주기 · 30절)")
    ap.add_argument("--leak", nargs="+", default=None, metavar="날:개체",
                    help="그날(1부터 센 날) 아침 그 개체(0부터)의 어제 공책 문장 하나가 마을에 없는 "
                         "이름의 말로 들린다(25절)")
    ap.add_argument("--leak-echo", action="store_true", default=None,
                    help="대조: 같은 날 · 같은 꼴로 들리되 내용은 그 개체가 이미 한 말(25절)")
    ap.add_argument("--arms", nargs="+", choices=list(ARMS), default=None,
                    help="놀이: 이 팔만 논다(없으면 그 단계의 팔 모두)")
    a = ap.parse_args(argv)
    meta_path = Path(a.out) / a.name / "run.json"
    had = _read(meta_path)["config"] if meta_path.exists() else {}
    cfg = SeamConfig(basket_reach=a.basket_reach or had.get("basket_reach", "own"),
                     persona=a.persona or had.get("persona", "person"),
                     rewind=had.get("rewind", 0) if a.rewind is None else a.rewind,
                     rewind_once=had.get("rewind_once", False) if a.rewind_once is None
                     else a.rewind_once,
                     rewind_color=had.get("rewind_color", -1) if a.rewind_color is None
                     else a.rewind_color,
                     rewind_days=had.get("rewind_days", "") if a.rewind_days is None
                     else ",".join(str(d - 1) for d in a.rewind_days),
                     show_lost=had.get("show_lost", False) if a.show_lost is None
                     else a.show_lost,
                     lose=had.get("lose", "") if a.lose is None
                     else ",".join(f"{int(x.split(':')[0]) - 1}:{int(x.split(':')[1])}"
                                   for x in a.lose),
                     leak=had.get("leak", "") if a.leak is None
                     else ",".join(f"{int(x.split(':')[0]) - 1}:{int(x.split(':')[1])}"
                                   for x in a.leak),
                     leak_echo=had.get("leak_echo", False) if a.leak_echo is None
                     else a.leak_echo,
                     paint=had.get("paint", "") if a.paint is None
                     else f"{a.paint[0] - 1}:{a.paint[1] - 1}",
                     paint_names=had.get("paint_names", False) if a.paint_names is None
                     else a.paint_names,
                     paint_ban=had.get("paint_ban", "") if a.paint_ban is None
                     else f"{a.paint_ban[0]}:{a.paint_ban[1] - 1}",
                     paint_over=had.get("paint_over", "") if a.paint_over is None
                     else ",".join(f"{int(x.split(':')[0]) - 1}:{int(x.split(':')[1])}"
                                   for x in a.paint_over),
                     paint_lure=had.get("paint_lure", -1) if a.paint_lure is None
                     else a.paint_lure - 1,
                     paint_lure_same=had.get("paint_lure_same", False)
                     if a.paint_lure_same is None else a.paint_lure_same,
                     paint_vote=had.get("paint_vote", 0) if a.paint_vote is None
                     else a.paint_vote,
                     paint_ghost=had.get("paint_ghost", "") if a.paint_ghost is None
                     else f"{a.paint_ghost[0] - 1}:{a.paint_ghost[1] - 1}:{a.paint_ghost[2]}",
                     paint_ghost_who=had.get("paint_ghost_who", -1) if a.paint_ghost_who is None
                     else a.paint_ghost_who,
                     paint_ledger=had.get("paint_ledger", -1) if a.paint_ledger is None
                     else a.paint_ledger - 1,
                     decree=had.get("decree", "") if a.decree is None
                     else f"{a.decree[0] - 1}:{a.decree[1] - 1}:{a.decree[2]}",
                     decree_after=had.get("decree_after", False) if a.decree_after is None
                     else a.decree_after,
                     board=had.get("board", False) if a.board is None else a.board,
                     renew=had.get("renew", 0) if a.renew is None else a.renew,
                     renew_keep=had.get("renew_keep", False) if a.renew_keep is None
                     else a.renew_keep,
                     renew_quiet=had.get("renew_quiet", False) if a.renew_quiet is None
                     else a.renew_quiet,
                     board_max=had.get("board_max", 60) if a.board_max is None else a.board_max,
                     sky_cycle=had.get("sky_cycle", 0) if a.sky_cycle is None else a.sky_cycle,
                     watch=had.get("watch", False) if a.watch is None else a.watch,
                     watch_solo=had.get("watch_solo", False) if a.watch_solo is None
                     else a.watch_solo,
                     n_days=had.get("n_days", 30) if a.days is None else a.days)
    if a.backend == "anthropic":
        backend, kw = real_backend(ap, a)
    else:
        from . import seam_fake
        backend, kw = getattr(seam_fake, FAKES[a.backend])(seed=0), {}
    kw.update(max_calls=a.max_calls, max_usd=a.max_usd, workers=a.workers)
    replay = (a.replay[0], int(a.replay[1])) if a.replay else None
    try:
        if a.stage == "grade":
            out = run_grade(a.out, a.name, backend, cfg, controls_from=a.controls_from, **kw)
        else:
            out = run_play(a.out, a.name, a.stage, backend, cfg, arms=a.arms, replay=replay, **kw)
    except SpendCapExceeded as exc:
        raise SystemExit(f"거절: {exc}") from None
    s = out["summary"] or {}
    keys = ("go_on", "law_out_learned", "invalid_rate", "none_smell", "tokens_per_call",
            "chars_per_call")
    spread = {arm: {k: v[k] for k in ("n_outside", "origin", "origin_tied", "sway", "n_day_only")}
              for arm, v in (s.get("spread") or {}).items()}
    print(json.dumps({"status": out["status"], "done": out["done"], "skipped": out["skipped"],
                      "traced": out["traced"], "spread": spread or None,
                      "meter": out["meter"], "verdict": s.get("verdict"),
                      "controls": (s.get("controls") or (s.get("values") or {}).get("controls")),
                      "stage0": {k: s[k] for k in keys if k in s}},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
