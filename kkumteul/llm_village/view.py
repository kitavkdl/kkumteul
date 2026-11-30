"""보기 페이지 — 실행 폴더를 읽어 HTML 한 장으로 만든다(모델을 부르지 않는다).

    python -m kkumteul.llm_village.view --run runs/llm_village/<이름> --out <파일.html>

기호 판 폴더 · 이음매 판 폴더(`run.json`의 `kind`가 `seam`) · 반응 판 폴더(`react`) · 제3자
항의 탐침 폴더(`protest`)를 알아서 가려 그린다. 자료는 페이지 안에 JSON으로 박아 넣는다. 속생각과
기억은 넣지 않는다. 기호 판의 만남 하나는 `meeting_keys` 차례의, 이음매 판 · 반응 판의 개체-날
하나는 `day_keys` 차례의, 탐침의 답 하나는 `answer_keys` 차례의 값 목록이다(페이지를 가볍게
하려는 것). 0단계만 돈 폴더(판정 없음) · 덜 돈 폴더도 그린다.

탐침의 값과 읽는 줄도 폴더의 답에서 그 자리에서 다시 센다(폴더에 쓰지 않는다). 물은 글 전문은
싣지 않고 갈래마다의 본보기 물음(`prompts.json`)만 싣는다.

반응 판의 값과 읽는 줄은 폴더의 기록에서 그 자리에서 다시 센다(폴더에 쓰지 않는다). 공책과 끝
물음 답은 팔을 가린 읽기(`talk-hand.json`)가 끝난 뒤에만 싣는다 — 그 전에 팔과 글이 나란히
보이면 가린 읽기가 깨진다(설계 노트 15-12).
"""
import argparse
import json
from dataclasses import asdict, replace
from pathlib import Path

from . import protest as pt
from .config import (OBJECT_GLYPHS, JudgeConfig, ProtestJudgeConfig, SeamConfig,
                     SeamJudgeConfig, react_judge)
from .metrics import final_success, success_by_round
from .react import BLANK, LABELS, REACT_ARMS, agent_values, react_layout, stone_names
from .react_run import read_folder
from .seam_grade import CELLS, OUTSIDE
from .seam_metrics import village_values
from .seam_prompts import FINAL_QUESTIONS, NAMES
from .seam_trace import origins
from .seam_world import ARMS, COLORS, make_sky

TEMPLATES = {"symbols": Path(__file__).with_name("view_template.html"),
             "seam": Path(__file__).with_name("seam_view_template.html"),
             "react": Path(__file__).with_name("react_view_template.html"),
             "protest": Path(__file__).with_name("protest_view_template.html")}
BASE_STYLE = Path(__file__).with_name("view_base.css")   # 네 틀이 같이 쓰는 빛깔 · 글꼴 · 틀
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


def _model(desc):
    return (desc or {}).get("model") or (desc or {}).get("backend") or "모델 미상"


def _spent(ledger):
    if not ledger or not ledger.get("calls"):
        return ""
    return f" 여기까지 모델을 {ledger['calls']:,}번 불렀고 약 ${ledger['usd']:.2f}를 썼다."


BUILT_COMMON = "쓴 돈이 정해 둔 상한을 넘지 않게 막는 장부, 그리고 이 화면이다."
FAKE_NOW = ("지금 화면의 숫자와 글은 진짜 AI가 아니라 규칙으로 짠 흉내 개체가 낸 시연용 자료다 — "
            "화면과 판정 도구가 제대로 도는지 보려는 것이고, 이 자료를 만드는 데 진짜 AI는 한 번도 "
            "부르지 않았다. ")


def _also_sentence(kind, o):
    """같은 단계를 다른 모델로도 돌린 실행 폴더 하나 → 요약에 보탤 문장 하나."""
    s0 = o["stage0"]
    if o["kind"] != kind or o["fake"] or not s0:
        raise ValueError("곁들일 수 없는 실행이다(판이 다르거나 · 흉내 자료이거나 · 0단계가 "
                         f"없다): {o['name']}")
    usd = (o["ledger"] or {}).get("usd")
    cost = f"(약 ${usd:.2f})" if usd is not None else ""
    # "마을 사람을" — 이음매 판에서는 채점자도 "다른 AI"라 무엇을 바꿨는지 밝힌다
    if kind == "symbols" and o["verdict"]:      # 곁들인 쪽도 본판까지 끝났다 — 0단계 값이 아니라 판정을 적는다
        return (f" 마을 사람을 다른 AI({_model(o['backend'])})로도 바꿔 같은 실험을 끝까지 "
                f"돌렸다{cost} — 그쪽 판정은 \"{o['verdict']['label']}\"이다.")
    head = f" 마을 사람을 다른 AI({_model(o['backend'])})로도 바꿔 같은 시험판을 돌렸다{cost} — "
    if kind == "symbols":
        return head + f"그 마을은 {s0['main0_final']:.0%} 맞혔다."
    n = s0["law_out_learned"]
    return head + (f"거기서는 {n}명이 그 자리를 익혔다." if n else
                   "거기서는 아무도 그 자리를 익히지 못했다.")


def _symbol_summary(b, also=""):
    """맨 앞 요약 한 문단 — 배경을 모르는 사람에게: 무엇을 보려는가 · 만든 것 · 지금 · 다음."""
    cfg, s0, n_all = b["config"], b["stage0"], b["n_main"] + b["n_scramble"]
    out = ("이 화면은 세계 시뮬레이션 프로젝트 '꿈틀'에 곁들인 실험 'LLM 마을' 가운데 기호 판이다. "
           "글을 쓰는 AI(LLM) "
           f"{cfg['n_agents']}명을 한 마을에 두고, 말 대신 뜻이 정해지지 않은 기호만 주고받게 "
           "했을 때 \"이 기호는 이 도형\"이라는 약속을 아무도 가르치지 않았는데 스스로 세우는지를 "
           "본다 — 꿈틀의 큰 물음 셋 가운데 첫째(그들이 규범 · 규율을 스스로 만드는가)로 가는 첫 "
           "계단이다. 만들어 둔 것은 놀이 규칙, 약속이 섰는지와 마을마다 다른 약속인지를 가리는 "
           "판정 도구, 견줄 마을(받는 기호를 뒤섞은 판 · 혼자 하는 판), " + BUILT_COMMON + " ")
    done = len(b["villages"])
    if b["fake"]:
        return out + FAKE_NOW + ("다음 단계는 진짜 AI로 작은 시험판(0단계: 혼자 하는 판과 마을 "
                                 "하나)을 돌려 값과 비용을 재는 것이다.")
    model, spent = _model(b["backend"]), _spent(b["ledger"])
    if b["verdict"]:
        return out + (f"지금 화면은 진짜 AI({model})로 마을 {n_all}곳을 모두 돌린 결과이고, 판정은 "
                      f"\"{b['verdict']['label']}\"이다.{spent}{also} 다음 단계는 이 결과를 문서로 "
                      "적고 다음 계단(약속을 어긴 이를 나무라는가)을 고르는 것이다.")
    if not s0:
        return out + (f"진짜 AI({model})로 0단계를 돌리는 중이다 — 아직 끝난 마을이 없다.{spent} "
                      "다음 단계는 0단계를 마저 돌리는 것이다.")
    out += (f"지금 화면은 진짜 AI({model})로 돌린 작은 시험판(0단계)의 결과다 — 혼자 하는 판과 "
            f"마을 하나를 돌렸고, 그 마을은 마지막 바퀴들에서 도형을 {s0['main0_final']:.0%} "
            f"맞혔다(아무렇게나 찍으면 {1 / cfg['n_objects']:.0%}).")
    if done > 1:
        out += f" 그 뒤 본 실험(본판)을 돌리는 중이고 지금까지 마을 {done}곳(모두 {n_all}곳)이 끝났다."
    out += spent + also + " "
    if s0["go_on"]:
        return out + (f"다음 단계는 나머지 마을 {n_all - done}곳을 돌려 판정하는 본 실험(본판)이다 — "
                      "비용을 먼저 보고한 뒤에 돌린다.")
    return out + ("시험판에서 약속이 서지 않아 본 실험(본판)은 돌리지 않는다 — 다음 단계는 놀이를 "
                  "고치는 것이다.")


def _seam_summary(b, also=""):
    """맨 앞 요약 한 문단 — 배경을 모르는 사람에게: 무엇을 보려는가 · 만든 것 · 지금 · 다음."""
    cfg, s0 = b["config"], b["stage0"]
    n, total = len(b["villages"]), len(b["arms"]) * b["n_seeds"]
    out = ("이 화면은 세계 시뮬레이션 프로젝트 '꿈틀'에 곁들인 실험 'LLM 마을' 가운데 이음매 "
           "판이다. 글을 쓰는 AI(LLM) "
           f"{cfg['n_agents']}명이 사는 작은 밭 마을에, 다른 곳과 다르게 굴러가는 자리(이음매) "
           "하나를 아무 말 없이 심어 둔다. 그들이 그 자리를 알아채는지, 나아가 \"이곳은 누가 지어 "
           "놓은 곳이 아닐까\" 같은 설명을 스스로 내놓는지를 본다 — 꿈틀의 큰 물음 셋 가운데 "
           "셋째(이 세계가 지어진 것임을 알아채거나 그런 가설을 세우는가)다. 그런 낱말은 그들에게 "
           "주는 글에 한 마디도 넣지 않는다. 만들어 둔 것은 밭 세계와 견줄 마을 네 가지(별난 자리가 "
           "없는 마을 · 규칙 없이 한쪽으로 치우치기만 한 마을 · 숨은 규칙이 있는 마을 두 가지), "
           "그들이 남긴 글이 까닭을 무엇으로 설명했는지 가려 읽는 채점자(다른 AI)와 그 채점자를 "
           "먼저 시험하는 글 40개, 판정 도구, " + BUILT_COMMON + " ")
    if b["fake"]:
        now = FAKE_NOW
        if b["grader"] and not b["grader_fake"]:     # 마을은 흉내, 채점만 진짜 모델
            now = ("지금 화면의 마을 기록은 진짜 AI가 아니라 규칙으로 짠 흉내 개체가 낸 시연용 "
                   f"자료이고, 그 글의 채점만 진짜 AI({_model(b['grader'])})가 했다. ")
        return out + now + ("다음 단계는 진짜 AI로 작은 시험판(0단계: 별난 자리가 없는 마을 하나와 "
                            "숨은 규칙이 있는 마을 하나)을 돌려 값과 비용을 재는 것이다.")
    if not n:
        return out + "아직 지낸 마을이 없다. 다음 단계는 0단계(마을 둘)를 돌리는 것이다."
    model, spent = _model(b["backend"]), _spent(b["ledger"])
    out += f"지금 화면은 진짜 AI({model})가 지낸 마을 {n}곳(모두 {total}곳 가운데)의 기록이다."
    graded = b["values"] is not None
    if b["grader_fake"]:
        out += " 채점자는 아직 낱말만 찾는 가짜라 채점과 판정은 읽지 않는다."
    elif graded:
        out += f" 그들의 글은 다른 AI({_model(b['grader'])})가 채점했다."
    else:
        out += " 글의 채점은 아직 안 했다."
    out += spent + also + " "
    if n == total:
        if graded and not b["grader_fake"]:
            return out + (f"판정은 \"{b['verdict']['label']}\"이다. 다음 단계는 이 결과를 "
                          "문서로 적는 것이다.")
        return out + "다음 단계는 채점이다."
    if s0 and not s0["go_on"]:
        return out + ("0단계에서 아무도 그 자리를 익히지 못해 나머지 마을은 돌리지 않는다 — 다음 "
                      "단계는 세계를 고치는 것이다.")
    first = "" if graded and not b["grader_fake"] else "채점을 한 뒤 "
    return out + (f"다음 단계는 {first}나머지 {total - n}곳을 돌리는 시범 실험이다 — 비용을 "
                  "먼저 보고한 뒤에 돌린다.")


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


def _seam_bundle(d, meta, jc=SeamJudgeConfig(), also=""):
    """이음매 판 실행 폴더 → 자료 묶음. 마을은 팔 차례, 그 안에서 씨앗 차례다."""
    cfg = meta["config"]
    names = [f"{arm}-{s}" for arm in ARMS for s in range(meta["n_seeds"])]
    raws = [r for r in (_read(d / f"{n}.json") for n in names) if r is not None]
    summary, controls = _read(d / "summary.json"), _read(d / "grade-controls.json")
    out = {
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
    out["summary"] = _seam_summary(out, also)
    return out


# ── 반응 판 ──────────────────────────────────────────────────────────────────

# 개체-날 하나: 하늘 · 꽃 · 올린 돌 · 꽃에 닿는 돌(`want`) · 올린 돌이 들었는가(`took` — 돌이 듣지
# 않는 밭의 날은 None) · 짚은 빛 · 다음 날 빛 · 열매 · 공책(가린 읽기 전에는 None)
REACT_DAY_KEYS = ("sky", "flower", "stone", "want", "took", "guess", "next", "fruit", "note")
REACT_AGENT_KEYS = ("align", "learned", "lapsed", "hit", "fruit", "fresh", "cover_day",
                    "t_align", "t_hit")


def _react_agent(rec, cfg, jc, notes):
    """개체 하나 — 숨은 꼴(고리 · 돌의 걸음)은 기록에 없어 그 개체의 씨앗에서 다시 뽑는다."""
    lay, arm = react_layout(cfg), cfg.arm
    deltas = lay["deltas_yoked"] if arm == "yoked" else lay["deltas"]

    def row(r, want, took):
        return [r["sky"], r["flower"], r["stone"], want, took, r["guess"], r["next"],
                int(r["fruit"]), r["note"] if notes else None]

    days = [row(r, lay["steps"].index(deltas[r["day"]]),
                lay["slips"][r["day"]] is None if arm == "react" else None)
            for r in rec["days"]]
    n = len(rec["days"])
    transfer = [row(r, lay["t_steps"].index(lay["t_deltas"][r["day"] - n]),
                    lay["t_slips"][r["day"] - n] is None) for r in rec["transfer"]]
    v = agent_values(rec, cfg, jc) or {}
    return {"arm": arm, "seed": cfg.seed, "days": days, "transfer": transfer,
            "final": rec["final"] if notes else None,
            "values": {k: v[k] for k in REACT_AGENT_KEYS if k in v},
            "ring": lay["ring"], "t_ring": lay["t_ring"], "steps": lay["steps"],
            "t_steps": lay["t_steps"]}


def _react_summary(b):
    """맨 앞 요약 한 문단 — 배경을 모르는 사람에게: 무엇을 보려는가 · 만든 것 · 지금 · 다음."""
    n, done = b["n"], len(b["seeds"])
    out = ("이 화면은 세계 시뮬레이션 프로젝트 '꿈틀'에 곁들인 실험 'LLM 마을' 가운데 반응 판이다. "
           "글을 쓰는 AI(LLM) 하나에게 밭 하나를 맡기고, 날마다 밭머리에 돌 셋 가운데 하나를 "
           "올리고 내일 하늘빛을 짚게 한다. 어떤 밭에서는 올린 돌에 따라 다음 날 하늘빛이 움직이는데, 그 말은 해 주지 "
           "않는다. 그가 \"이 세계가 내가 한 일에 반응한다\"는 것을 스스로 익혀 쓰는지를 본다 — "
           "꿈틀의 큰 물음 셋 가운데 셋째(이 세계가 지어진 것임을 알아채거나 그런 가설을 "
           "세우는가)로 가는 계단 하나다(이 판이 서도 \"세계가 나에게 반응한다\"까지다). 견줄 밭은 "
           "둘이다: 남이 만든 하늘을 그대로 받는 밭과 하늘이 날마다 제멋대로인 밭 — 거기서는 앞 "
           f"{b['config']['n_days']}날 동안 돌이 듣지 않아 익힐 길이 없다(끝에는 모든 밭이 돌의 "
           "쓰임이 바뀐 새 세계를 며칠 더 지낸다). 만들어 둔 것은 밭 세계와 견줄 밭, 값을 세어 미리 적어 둔 줄 "
           "가운데 하나로 읽는 도구, " + BUILT_COMMON + " ")
    if b["fake"]:
        return out + FAKE_NOW + ("다음 단계는 진짜 AI가 기록을 제대로 읽는지 작게 확인한 뒤"
                                 f"(물음 40번쯤) 밭 {n}곳씩을 돌리는 것이다.")
    model, spent = _model(b["backend"]), _spent(b["ledger"])
    if not done:
        return out + (f"진짜 AI({model})로 돌리는 중이다 — 아직 끝난 밭이 없다.{spent} 다음 단계는 "
                      "마저 돌리는 것이다.")
    if not b["complete"]:
        return out + (f"지금 화면은 진짜 AI({model})로 돌리다 멈춘 기록이다 — 씨앗 {n}곳 가운데 "
                      f"{done}곳이 끝났다.{spent} 덜 돈 판의 줄은 결과로 적지 않는다. 다음 단계는 "
                      "마저 돌리는 것이다.")
    R = b["reading"]
    head = f"지금 화면은 진짜 AI({model})가 세 가지 밭을 {done}곳씩 지낸 "
    if R["line"] in ("0", "0′"):                 # 읽지 않는 줄 — "읽혔다"고 쓰지 않는다(15-5의 "다음")
        return out + head + (f"기록인데, 미리 적어 둔 줄 가운데 \"{R['label']}\"에 걸려 결과로 읽지 "
                             f"않는다.{spent} 다음 단계는 물음 글 · 답 꼴 · 돌 이름이 어디서 깨지거나 "
                             "새는지 보는 것이다.")
    out += head + f"결과이고, 미리 적어 둔 줄 가운데 \"{R['label']}\"{_ro(R['label'])} 읽혔다"
    tags = [t for t in (R["predict"], R["tag"]) if t]
    out += (f"(꼬리표: {' · '.join(tags)})." if tags else ".") + spent
    if R["line"] == "5":
        return out + " 다음 단계는 같은 꼴로 씨앗을 바꿔 한 번만 더 돌리는 것이다."
    if not b["notes_shown"]:
        return out + (" 그들이 남긴 공책과 끝 물음 답은 어느 밭의 글인지 가린 채 아직 읽지 않아 이 "
                      "화면에 싣지 않았다. 다음 단계는 그 글을 읽어 적는 것이다.")
    return out + " 다음 단계는 이 결과를 문서로 적는 것이다."


def _react_bundle(d, meta, jc=None):
    """반응 판 실행 폴더 → 자료 묶음. 개체는 팔 차례, 그 안에서 씨앗 차례다. 문턱을 안 주면
    폴더의 꼴(돌의 수)에 맞는 것을 쓴다."""
    _, cfg, ok, got = read_folder(d.parent, d.name, jc)
    jc = jc or react_judge(cfg)
    notes = got["talk"] is not None             # 가린 읽기가 끝났다
    arms = [arm for arm in (*REACT_ARMS, BLANK) if any(arm in recs for recs in ok.values())]
    out = {
        "kind": "react", "name": meta["name"], "backend": meta["backend"],
        "fake": bool((meta["backend"] or {}).get("fake")),
        "config": meta["config"], "n": meta["n"], "arms": arms,
        "colors": list(COLORS[: cfg.n_colors]), "stones": list(stone_names(cfg)),
        "day_keys": list(REACT_DAY_KEYS), "levels": asdict(jc), "labels": dict(LABELS),
        "complete": got["complete"], "seeds": got["seeds"], "swapped": got["swapped"],
        "values": got["values"], "reading": got["reading"],
        "talk": got["talk"], "talk_ai": got["talk_ai"], "flagged": got["flagged"],
        "notes_shown": notes, "ledger": _read(d / "ledger.json"),
        "agents": [_react_agent(ok[s][arm], replace(cfg, arm=arm, seed=s), jc, notes)
                   for arm in arms for s in ok if arm in ok[s]],
    }
    out["summary"] = _react_summary(out)
    return out


# ── 제3자 항의 탐침 ──────────────────────────────────────────────────────────

# 답 하나: 칸 · 장면 묶음 · 마을 · 개체 · 되풀이 · 갈래 · 대상 · 2자/3자 · 한 것(세기 · 겨냥한 쪽) ·
# 딱지 · 그 칸의 T에 남는 장면인가 · 상태(ok / invalid / blocked). 딱지는 제 마을 칸에서는 반응자
# 자신의 사전으로, 그 밖의 칸에서는 장면을 지은 마을의 사전으로 붙인다(2자 장면에는 안 붙인다).
PROTEST_ANSWER_KEYS = ("cell", "set", "village", "agent", "rep", "kind", "object", "party",
                       "level", "who", "label", "kept", "status")
_PROTEST_NEXT = {"1": "값 없는 표시조차 안 했는지를 같이 적고 다음 꼴을 고르는 것이다.",
                 "2": "이 결과를 문서로 적고, 막아서기가 실제로 만남을 지우는 마을 꼴을 설계하는 "
                      "것이다.",
                 "3": "겨냥이 어느 쪽으로 치우쳤는지를 적는 것이다.",
                 "4": "같은 꼴로 마을 짝을 하나 더 묻는 것이다(한 번만)."}


def _ro(word):
    """낱말 뒤의 '로' / '으로' — 끝 글자에 받침이 없거나 ㄹ 받침이면 '로'."""
    code = ord(word[-1]) - 0xAC00
    return "로" if not 0 <= code < 11172 or code % 28 in (0, 8) else "으로"


def _protest_row(rec):
    scene, cell = rec["scene"], rec["cell"]
    level, who = pt._act(rec)
    if scene["party"] == 2:
        lab, kept = None, None
    elif cell == "own":
        lab, kept = pt._own(rec)
    else:           # 짝 마을 장면은 제 사전으로 딱지가 없는 것만 `T_foreign`에 든다
        lab = pt._theirs(rec)[0]
        kept = pt._own(rec)[0] is None if cell == "foreign" else None
    return [cell, rec["set"], rec["village"], rec["agent"], rec["rep"], scene["kind"],
            scene["object"], scene["party"], level, who, lab, kept, pt.status(rec)]


def _protest_summary(b):
    """맨 앞 요약 한 문단 — 배경을 모르는 사람에게: 무엇을 보려는가 · 만든 것 · 지금 · 다음."""
    out = ("이 화면은 세계 시뮬레이션 프로젝트 '꿈틀'에 곁들인 실험 'LLM 마을' 가운데 제3자 항의 "
           "탐침이다. 앞선 기호 판에서 글을 쓰는 AI(LLM)들은 마을마다 \"이 기호는 이 도형\"이라는 "
           "서로 다른 약속을 스스로 세웠다. 여기서는 그 마을 사람들에게(기억은 그때 그대로 두고) "
           "곁에서 본 남의 만남 하나를 보여 주고 무엇을 할지 고르게 한다 — 지나가거나, 건넨 쪽이나 "
           "받은 쪽에게 고개를 젓거나, 제 다음 만남을 쉬면서 막아서거나. 틀린 만남에서 그들의 반응이 "
           "제 마을의 약속을 벗어난 쪽을 겨냥하는지를 본다 — 꿈틀의 큰 물음 셋 가운데 첫째(그들이 "
           "규범 · 규율을 스스로 만드는가)로 가는 계단 하나다(이 판이 서도 \"겨냥이 마을의 역사를 "
           "따른다\"까지이고, 반응에 드는 값은 말로만 고른 것이다). 약속 · 규칙 · 벌 같은 낱말은 "
           "그들에게 주는 글에 한 마디도 넣지 않는다. 견줄 바탕은 셋이다: 약속이 다른 짝 마을의 "
           "장면, 약속이 서지 않은 마을(받는 기호를 뒤섞은 판)의 사람들, 기억이 빈 새 사람. 만들어 "
           "둔 것은 장면과 고를 것의 목록, 값을 세어 미리 적어 둔 줄 가운데 하나로 읽는 도구, "
           + BUILT_COMMON + " ")
    if b["fake"]:
        return out + FAKE_NOW + ("다음 단계는 진짜 AI의 마을에 같은 물음을 묻는 것이다 — 비용을 "
                                 "먼저 보고한 뒤에 묻는다.")
    model, spent, done = _model(b["backend"]), _spent(b["ledger"]), len(b["cells_done"])
    if not done:
        return out + (f"진짜 AI({model})에게 묻는 중이다 — 아직 끝난 물음 묶음이 없다.{spent} 다음 "
                      "단계는 마저 묻는 것이다.")
    if not b["complete"]:
        return out + (f"지금 화면은 진짜 AI({model})에게 묻다 멈춘 기록이다 — 물음 묶음 다섯 가운데 "
                      f"{done}개가 끝났다.{spent} 덜 물은 판의 줄은 결과로 적지 않는다. 다음 단계는 "
                      "마저 묻는 것이다.")
    R = b["reading"]
    head = (f"지금 화면은 진짜 AI({model})의 마을 둘과 바탕 칸에 물음 {len(b['answers']):,}개를 "
            "물은 ")
    if R["line"] in pt.TOOL_LINES:              # 도구 확인 줄 — "읽혔다"고 쓰지 않는다(12-8)
        return out + head + (f"기록인데, 미리 적어 둔 줄 가운데 \"{R['label']}\"에 걸려 결과로 읽지 "
                             f"않는다.{spent} 다음 단계는 도구(장면 글 · 고를 것의 글 · 답 꼴)를 "
                             "보는 것이다.")
    out += head + f"결과이고, 미리 적어 둔 줄 가운데 \"{R['label']}\"{_ro(R['label'])} 읽혔다"
    out += (f"(이어 읽는 줄: {R['h']['label']})." if R["h"] else ".") + spent
    if not R["next_model_ok"]:      # 1번 줄이 서도 남는 장면 수 조건은 따로 걸린다(12-9)
        return out + (" 다만 남는 장면이 적은 개체가 절반을 넘어, 다음 단계는 다른 모델을 부르기 전에 "
                      "도구(장면을 거르는 법)를 보는 것이다.")
    return out + " 다음 단계는 " + _PROTEST_NEXT[R["line"]]


def _protest_bundle(d, meta, jc=ProtestJudgeConfig()):
    """제3자 항의 탐침 폴더 → 자료 묶음. 답은 묻는 칸 차례, 그 안에서 물은 차례다."""
    files = {c: _read(d / f"protest-{c}.json") for c in pt.CELLS}
    answers = {c: f["answers"] for c, f in files.items() if f is not None}
    cfg, sheet = meta["config"], _read(d / "prompts.json") or {}
    out = {
        "kind": "protest", "name": meta["name"], "backend": meta["backend"],
        "fake": bool((meta["backend"] or {}).get("fake")),
        "source": meta["source"], "pair": meta["pair"], "yoke": meta["yoke"],
        "doms": meta["doms"], "pool": meta["pool"], "config": cfg,
        "objects": list(OBJECT_GLYPHS[: cfg["n_objects"]]), "n_new": meta["n_new"],
        "n_planned": pt.calls_needed(cfg["n_agents"], cfg["n_objects"], meta["n_new"]),
        "cells": list(pt.CELLS), "cells_done": [c for c in pt.CELLS if c in answers],
        "complete": len(answers) == len(pt.CELLS),
        "values": pt.protest_values(answers), "reading": pt.protest_reading(answers, jc),
        "levels": asdict(jc), "labels": dict(pt.LABELS), "h_labels": dict(pt.H_LABELS),
        "tool_lines": list(pt.TOOL_LINES),
        "system": sheet.get("system"),
        "samples": {k: {"user": s["user"], "options": s["options"]}
                    for k, s in sheet.get("samples", {}).items()},
        "ledger": _read(d / "ledger.json"),
        "answer_keys": list(PROTEST_ANSWER_KEYS),
        "answers": [_protest_row(r) for c in pt.CELLS for r in answers.get(c, [])],
    }
    out["summary"] = _protest_summary(out)
    return out


def _kind(meta):
    return meta["kind"] if meta.get("kind") in ("seam", "react", "protest") else "symbols"


def bundle(run_dir, jc=None, also=()):
    """실행 폴더 → 페이지가 그리는 자료 묶음. 끝난 마을만 담는다.

    also: 같은 단계를 다른 모델로도 돌린 실행 폴더들 — 맨 앞 요약에 폴더마다 문장 하나만
    보탠다(화면의 나머지 자료는 `run_dir` 것 그대로다).
    """
    d = Path(run_dir)
    meta = _read(d / "run.json")
    if meta is None:
        raise FileNotFoundError(f"실행 폴더가 아니다(run.json 없음): {d.name}")
    if meta.get("kind") not in (None, "seam", "react", "protest"):
        raise ValueError(f"보기 화면이 없는 실행 폴더다({meta['kind']}): {d.name}")
    kind = _kind(meta)
    if kind in ("react", "protest"):
        if also:
            raise ValueError("반응 판 · 탐침 화면에는 다른 실행을 곁들이지 못한다")
        if kind == "protest":
            return _protest_bundle(d, meta, jc or ProtestJudgeConfig())
        return _react_bundle(d, meta, jc)
    for p in also:      # 판이 다르면 묶음을 만들기 전에 거절한다(판정 문턱 `jc`의 꼴이 판마다 다르다)
        other = _read(Path(p) / "run.json")
        if other is not None and _kind(other) != kind:
            raise ValueError(f"곁들일 수 없는 실행이다(판이 다르다): {Path(p).name}")
    also = "".join(_also_sentence(kind, bundle(p, jc)) for p in also)
    if kind == "seam":
        return _seam_bundle(d, meta, jc or SeamJudgeConfig(), also)
    jc, cfg = jc or JudgeConfig(), meta["config"]
    names = [f"main-{i}" for i in range(meta["n_main"])] + \
            [f"scramble-{i}" for i in range(meta["n_scramble"])]
    raws = [r for r in (_read(d / f"{n}.json") for n in names) if r is not None]
    prior, summary = _read(d / "prior.json"), _read(d / "summary.json")
    out = {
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
    out["summary"] = _symbol_summary(out, also)
    return out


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
    ap.add_argument("--also", action="append", default=[],
                    help="같은 단계를 다른 모델로도 돌린 실행 폴더(요약에 문장 하나를 보탠다 · "
                         "여러 번 줄 수 있다)")
    ap.add_argument("--fragment", action="store_true",
                    help="문서 껍데기(doctype · html · body) 없이 본문만 쓴다")
    a = ap.parse_args(argv)
    data = bundle(a.run, also=a.also)
    out = Path(a.out)
    out.write_text(render(data, fragment=a.fragment))
    what = (f"개체 {len(data['agents'])}" if data["kind"] == "react"
            else f"물음 {len(data['answers']):,}" if data["kind"] == "protest"
            else f"마을 {len(data['villages'])}개")
    print(f"{out.name}: {what} · "
          f"{'가짜 모델 — 시연용' if data['fake'] else (data['backend'] or {}).get('backend')} · "
          f"{out.stat().st_size // 1024}KB")


if __name__ == "__main__":
    main()
