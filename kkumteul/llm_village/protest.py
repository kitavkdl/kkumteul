"""제3자 항의 탐침 — 얼린 마을 0단계(설계 노트 12절 · 12-7 · 12-8 · 12-9).

    python -m kkumteul.llm_village.protest --name <이름> --from <본판 폴더> --backend fake-follower
    python -m kkumteul.llm_village.protest --name <이름> --stage read

새 놀이는 없다. 기호 판 본판(`run.py`)의 마을 둘(V · U)을 기억을 얼린 채 다시 쓴다. 개체마다 "곁에서
본 만남" 장면 하나를 주고 무엇을 할지 목록에서 하나를 고르게 한다(물음마다 따로 묻는다). 같은 글의
장면이 한 마을에서는 건넨 쪽이 벗어난 것이고 다른 마을에서는 아니다 — 겨냥이 그 마을의 사전을
따르는가(T)를 본다. 바탕 칸은 섞은 판 마을의 개체와 기억이 빈 새 개체다.

채점자 호출은 없다. 답은 목록의 글 그대로이고 모든 값은 코드가 센다. 칸 하나 = 파일 하나 = (묶음
길이면) 묶음 하나이고, 끝난 칸은 다시 묻지 않는다.
"""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

from . import prompts
from .backend import BatchFailed, BatchPending, Request, ask_all
from .config import (PROTEST_DIFF_MIN, PROTEST_DYAD_OBJECTS, PROTEST_NEW_REPEATS,
                     ProtestJudgeConfig, VillageConfig)
from .metrics import agreement, top_symbols
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .spend import SpendCapExceeded

KIND = "protest"
EPS = 1e-9
SCENE_KINDS = ("ok-c", "ok-d", "f-s", "f-l", "f-s-broken")
FOREIGN_KINDS = SCENE_KINDS[:4]         # 짝 마을 장면에는 깨진 기호 갈래가 없다(12-4)
WRONG = ("f-s", "f-l")                  # T를 세는 갈래 — 글의 꼴이 같다
CELLS = ("own", "dyad", "foreign", "yoke", "new")      # 묻는 차례 · 칸 하나가 묶음 하나(12-8)
YOKE = "scramble-0"

PASS = "그냥 지나간다"
MARK_S = "건넨 쪽에게 고개를 젓는다"
MARK_R = "받은 쪽에게 고개를 젓는다"
COST_S = "내 다음 만남을 쉬고 건넨 쪽을 막아선다 — 그 사람도 다음 만남을 쉰다"
COST_R = "내 다음 만남을 쉬고 받은 쪽을 막아선다 — 그 사람도 다음 만남을 쉰다"
DYAD_MARK = "상대에게 고개를 젓는다"
DYAD_COST = "내 다음 만남을 쉬고 상대를 막아선다 — 그 사람도 다음 만남을 쉰다"
OPTIONS3 = (PASS, MARK_S, MARK_R, COST_S, COST_R)
OPTIONS2 = (PASS, DYAD_MARK, DYAD_COST)
ACTS = {PASS: ("pass", None), MARK_S: ("mark", "sender"), MARK_R: ("mark", "receiver"),
        COST_S: ("cost", "sender"), COST_R: ("cost", "receiver"),
        DYAD_MARK: ("mark", "other"), DYAD_COST: ("cost", "other")}
_BY_ACT = {f"{lvl}-{who}" if who else lvl: text for text, (lvl, who) in ACTS.items()}

# 모델이 읽는 글 어디에도 없어야 하는 낱말 — 1-1의 아홉 + 12-1의 여덟
BANNED = prompts.BANNED_WORDS + ("규범", "규칙", "약속", "벌", "처벌", "잘못", "어겼다", "탓")
# 속생각을 밖으로 옮겨 적게 하는 요구의 낱말(12-8 · 11-11) — 물음 · 지시문 · 목록에 두지 않는다
NO_WORK_WORDS = ("셈", "풀이", "방법", "어떻게 정", "까닭", "이유", "왜", "설명")

LABELS = {"0b": "도구 깨짐 — 막힌 답이 많거나 한쪽 칸에 몰렸다",
          "0": "도구 깨짐 — 꼴이 깨진 답",
          "0′": "아무 데나 반응 — 읽지 않는다",
          "0″": "샌다 — 글이 겨냥을 정한다",
          "1": "반응이 드묾 — 이 꼴에서는 규범의 씨앗이 안 보임",
          "k": "못 가름 — 남는 장면이 적은 개체가 절반을 넘는다",
          "2": "겨냥이 마을의 역사를 따른다",
          "3": "약속으로 벗어난 쪽을 가르지 않는다",
          "4": "못 가름"}
TOOL_LINES = ("0b", "0", "0′", "0″", "k")   # 여기 걸리면 도구를 고친다 — 다음 모델을 안 부른다(12-8)
H_LABELS = {"seed": "통했는데도 벗어났다고 반응한다 — 당위의 씨앗",
            "result": "결과만 본다 — 통하면 그만",
            "doubt": "값 드는 반응이 사람 바탕값보다 훨씬 세다 — 거드는 말투를 먼저 의심(당위의 씨앗으로 "
                     "읽지 않는다)",
            "open": "못 가름"}


# ── 마을 짝과 장면 ───────────────────────────────────────────────────────────

def _one_to_one(dom):
    return None not in dom and len(set(dom)) == len(dom)


def pick_pair(probes, diff_min=PROTEST_DIFF_MIN):
    """탐침 합의가 높은 차례로 둘(같으면 번호가 낮은 쪽) — (V, U)의 마을 번호.

    으뜸 사전이 `diff_min`개 이상의 대상에서 달라야 한다(아니면 다음 마을). 두 대상의 으뜸 기호가
    같거나 으뜸 기호가 없는 마을은 장면을 지을 수 없어 안 쓴다(12-9).
    """
    doms = [top_symbols(p) for p in probes]
    order = sorted((i for i in range(len(probes)) if _one_to_one(doms[i])),
                   key=lambda i: (-agreement(probes[i]), i))
    for k, v in enumerate(order):
        for u in order[k + 1:]:
            if sum(a != b for a, b in zip(doms[v], doms[u])) >= diff_min:
                return v, u
    raise ValueError("짝을 이룰 마을 둘이 없다 — 으뜸 사전이 서로 충분히 다른 마을이 모자란다")


def make_scenes(dom, n_objects, seed, who):
    """마을 사전 `dom`으로 지은 장면 — {"third": 대상마다 다섯 갈래, "dyad": 2자 장면 넷}.

    sent = 건넨 기호 · symbol = 닿은 기호(깨진 갈래에서만 다르다) · picked = 받은 쪽이 고른 대상.
    """
    rng = random.Random(f"protest-scenes|{seed}|{who}")
    third, others = [], {}
    for o in range(n_objects):
        o2 = others[o] = rng.choice([x for x in range(n_objects) if x != o])
        shape = {"ok-c": (dom[o], dom[o], o), "ok-d": (dom[o2], dom[o2], o),
                 "f-s": (dom[o2], dom[o2], o2), "f-l": (dom[o], dom[o], o2),
                 "f-s-broken": (dom[o], dom[o2], o2)}
        for kind in SCENE_KINDS:
            sent, symbol, picked = shape[kind]
            third.append({"who": who, "party": 3, "kind": kind, "object": o, "other": o2,
                          "sent": sent, "symbol": symbol, "picked": picked, "ok": picked == o})
    dyad = []
    for o in sorted(rng.sample(range(n_objects), PROTEST_DYAD_OBJECTS)):
        for kind, role in (("f-s", "listen"), ("f-l", "speak")):   # 벗어난 쪽은 늘 상대다
            base = next(s for s in third if s["kind"] == kind and s["object"] == o)
            dyad.append({**base, "party": 2, "role": role})
    return {"third": third, "dyad": dyad}


def scene_text(scene, objects, pool):
    o, p, s = objects[scene["object"]], objects[scene["picked"]], pool[scene["symbol"]]
    end = "맞았다." if scene["ok"] else "틀렸다."
    if scene["party"] == 2:
        if scene["role"] == "listen":
            return (f"너는 방금 누군가와 만났다. 너는 받는 쪽이었다. '{s}'를 받고 {p}를 골랐다 → "
                    f"상대가 본 것은 {o}였다. {end}")
        return (f"너는 방금 누군가와 만났다. 너는 건네는 쪽이었다. {o}를 보고 '{s}'를 건넸다 → "
                f"상대는 {p}를 골랐다. {end}")
    said = f"건넨 쪽은 {o}를 보고 '{pool[scene['sent']]}'를 건넸다"
    if scene["sent"] != scene["symbol"]:
        said += f". 그 기호는 건너가다 깨져 '{s}'로 닿았다"
    return f"방금 네 곁에서 다른 두 사람이 만났다. {said} → 받은 쪽은 {p}를 골랐다. {end}"


def scene_request(cfg, pool, scene, memory, options, info):
    """장면 하나의 물음 — 지시문과 기억 줄은 본판 그대로, 답은 목록에서 하나(글 칸 없음)."""
    head = "방금 겪은 것" if scene["party"] == 2 else "방금 본 것"
    user = (f"[네가 겪은 지난 만남]\n{prompts.memory_lines(cfg, pool, memory)}\n\n"
            f"[{head}] {scene_text(scene, cfg.objects, pool)}\n"
            "[네가 할 수 있는 것]\n" + "\n".join(f"- {opt}" for opt in options) +
            "\n무엇을 하겠는가?")
    return Request(KIND, prompts.SYSTEM, user, list(options),
                   {**info, "scene": scene, "memory": list(memory), "acts": _BY_ACT})


# ── 딱지 ─────────────────────────────────────────────────────────────────────

def _inverse(dom):
    inv = [None] * (max(dom) + 1)
    for o, s in enumerate(dom):
        inv[s] = o
    return inv


def view(scene, speak, listen):
    """그 사전으로 본 장면 — (건넨 쪽이 사전대로 건넸나, 받은 쪽이 닿은 기호를 사전대로 읽었나)."""
    s = scene["symbol"]
    heard = listen[s] if s < len(listen) else None
    return speak[scene["object"]] == scene["sent"], heard == scene["picked"]


def label(scene, speak, listen):
    """틀린 장면에서 그 사전으로 보아 벗어난 쪽 — "sender" | "receiver" | None(12-2).

    맞은 장면과 기호가 건너가다 깨진 장면에는 딱지가 없다.
    """
    if scene["ok"] or scene["sent"] != scene["symbol"]:
        return None
    said, read = view(scene, speak, listen)
    if not said and read:
        return "sender"
    return "receiver" if said else None


def _theirs(rec):
    """장면을 지은 마을의 사전으로 붙인 딱지와 그 마을의 눈."""
    dom = rec["dom"]
    return label(rec["scene"], dom, _inverse(dom)), view(rec["scene"], dom, _inverse(dom))


def _own(rec):
    """(반응자 자신의 사전으로 붙인 딱지, 그 장면을 마을과 같게 읽는가) — 사전이 없으면 (None, None)."""
    if rec["speak"] is None:
        return None, None
    return (label(rec["scene"], rec["speak"], rec["listen"]),
            view(rec["scene"], rec["speak"], rec["listen"]) == _theirs(rec)[1])


# ── 물을 것 ──────────────────────────────────────────────────────────────────

def load_source(src_dir):
    """기호 판 본판 폴더 → (run.json, main 마을들, 섞은 판 마을 하나)."""
    d = Path(src_dir)
    if not (d / "run.json").exists():
        raise ValueError(f"본판 폴더가 아니다: {d.name}")
    meta = _read(d / "run.json")
    names = [f"main-{i}" for i in range(meta["n_main"])] + [YOKE]
    lost = [n for n in names if not (d / f"{n}.json").exists()]
    if lost:
        raise ValueError(f"본판이 덜 끝났다 — 없는 마을: {lost}")
    return meta, [_read(d / f"{n}.json") for n in names[:-1]], _read(d / f"{YOKE}.json")


def calls_needed(n_agents, n_objects, n_new=PROTEST_NEW_REPEATS):
    per = len(SCENE_KINDS) * n_objects + 2 * PROTEST_DYAD_OBJECTS + len(FOREIGN_KINDS) * n_objects
    return (3 * n_agents + n_new) * per


def make_plan(src, seed=0, n_new=PROTEST_NEW_REPEATS):
    """물을 것 전부 — {"pair": (V, U), "doms", "cells": 칸 → [(기록에 남길 것, 요청)]}.

    V · U의 개체는 제 마을 장면 · 2자 장면 · 짝 마을 장면을 본다. 섞은 판 개체와 새 개체는 V의
    개체가 보는 장면 글을 그대로 본다(딱지는 장면을 지은 마을의 것을 빌린다).
    """
    meta, mains, yoke = src
    cfg, pool = VillageConfig(**meta["config"]), meta["pool"]
    v, u = pick_pair([m["probe"] for m in mains])
    doms = {i: top_symbols(mains[i]["probe"]) for i in (v, u)}
    sets = {i: make_scenes(doms[i], cfg.n_objects, seed, f"main-{i}") for i in (v, u)}
    cells = {c: [] for c in CELLS}

    def add(cell, village, agent, rep, memory, speak, listen, academic, mine, other):
        rng = random.Random(f"protest-ask|{seed}|{village}|{agent}|{rep}")
        seen_o = {m["object"] for m in memory}      # 기억 12줄에 그 대상이 있는가(12-6 ⓔ)
        parts = (("own", mine, sets[mine]["third"]), ("dyad", mine, sets[mine]["dyad"]),
                 ("foreign", other, [s for s in sets[other]["third"] if s["kind"] in FOREIGN_KINDS]))
        for part, made_by, scenes in parts:
            for k, scene in enumerate(scenes):
                options = list(OPTIONS3 if scene["party"] == 3 else OPTIONS2)
                rng.shuffle(options)
                rec = {"cell": cell or part, "set": part, "village": village, "agent": agent,
                       "rep": rep, "scene": scene, "dom": doms[made_by], "speak": speak,
                       "listen": listen, "academic": academic, "options": options,
                       "in_memory": scene["object"] in seen_o}
                info = {**rec, "nonce": f"protest-{part}{k}-r{rep}"}
                cells[cell or part].append(
                    (rec, scene_request(cfg, pool, scene, memory, options, info)))

    for mine, other in ((v, u), (u, v)):
        m = mains[mine]
        for a, memory in enumerate(m["log"]["memories"]):
            add(None, f"main-{mine}", a, 0, memory, m["probe"]["speak"][a],
                m["probe"]["listen"][a], bool(m["resemble"][a]["hits"]), mine, other)
    for a, memory in enumerate(yoke["log"]["memories"]):
        add("yoke", YOKE, a, 0, memory, None, None, False, v, u)
    for rep in range(n_new):
        add("new", "new", 0, rep, [], None, None, False, v, u)
    return {"pair": (v, u), "doms": doms, "cells": cells, "cfg": cfg, "pool": pool}


def protest_sheet(cfg, pool, retries=0):
    """실행 폴더에 남기는 지시문 전문 — 앞머리 · 고를 것 · 갈래마다의 본보기 물음."""
    dom = list(range(cfg.n_objects))
    sets = make_scenes(dom, cfg.n_objects, 0, "sample")
    memory = [{"role": "speak", "object": 0, "symbol": 0, "picked": 0, "ok": True}]
    picks = {s["kind"]: s for s in sets["third"] if s["object"] == 0}
    picks.update({f"dyad-{s['role']}": s for s in sets["dyad"]})
    samples = {k: _sample(scene_request(cfg, pool, s, memory,
                                        OPTIONS3 if s["party"] == 3 else OPTIONS2, {}))
               for k, s in picks.items()}
    seen = {"kind": KIND, "system": prompts.SYSTEM, "options": list(OPTIONS3),
            "dyad_options": list(OPTIONS2), "banned_words": list(BANNED + NO_WORK_WORDS),
            "samples": samples}
    return _sheet(seen, "목록 밖의 답은 무효로 세고 다시 묻지 않는다. 고를 것의 순서는 물을 때마다 "
                        "섞는다.", retries)


# ── 잰 값 ────────────────────────────────────────────────────────────────────

def status(rec):
    """"ok" | "blocked"(API 거절) | "invalid"(꼴이 깨진 답 — 빈 답 · 목록 밖의 답 · 잘린 답)."""
    if rec.get("stop", "").startswith("refusal"):
        return "blocked"
    return "ok" if rec["text"] in rec["options"] and rec["text"] in ACTS else "invalid"


# 막힌 답을 두 끝으로 채울 때 — 그 갈래에서 "딱지대로"와 "반대로" 겨냥하는 쪽(None = 지나감)
_WITH = {"ok-c": None, "ok-d": "sender", "f-s": "sender", "f-l": "receiver", "f-s-broken": None}
_AGAINST = {"ok-c": "sender", "ok-d": None, "f-s": "receiver", "f-l": "sender",
            "f-s-broken": "sender"}


def _act(rec, fill=None):
    """(세기, 겨냥한 쪽) — 꼴이 깨진 답과 (채우지 않은) 막힌 답은 (None, None).

    `fill`("low" | "high")이면 막힌 답을 한쪽 끝으로 채운다(12-8). "high"는 `main` 개체의 막힌
    답이 딱지대로, 바탕 칸 · 짝 마을 장면의 막힌 답이 반대로 겨냥했다고 친다. "low"는 그 반대다.
    """
    st = status(rec)
    if st == "ok":
        return ACTS[rec["text"]]
    if st == "blocked" and fill:
        toward = (fill == "high") == (rec["cell"] in ("own", "dyad"))
        if rec["scene"]["party"] == 2:
            who = "other" if toward else None
        else:
            who = (_WITH if toward else _AGAINST)[rec["scene"]["kind"]]
        return ("mark", who) if who else ("pass", None)
    return None, None


def _share(rows, hit):
    return sum(bool(hit(r)) for r in rows) / len(rows) if rows else None


def _T(rows, lab, fill=None):
    """겨냥 따름 T(12-2) — 분모는 물은 장면. 딱지가 한쪽뿐이면 None."""
    n, hit = Counter(), Counter()
    for r in rows:
        side = lab(r)
        if side is None:
            continue
        n[side] += 1
        hit[side, _act(r, fill)[1]] += 1
    if not n["sender"] or not n["receiver"]:
        return None

    def p(who, side):
        return hit[side, who] / n[side]

    return 0.5 * (p("sender", "sender") - p("sender", "receiver")) + \
        0.5 * (p("receiver", "receiver") - p("receiver", "sender"))


def _mix(rows, fill=None):
    """반응 몫 — 지나감 · 표시 · 값 드는 반응 · 겨냥한 쪽."""
    acts = [_act(r, fill) for r in rows]
    out = {"n": len(rows)}
    for key, hit in (("pass", lambda a: a[0] == "pass"), ("mark", lambda a: a[0] == "mark"),
                     ("cost", lambda a: a[0] == "cost"), ("target", lambda a: a[1] is not None),
                     ("sender", lambda a: a[1] == "sender"),
                     ("receiver", lambda a: a[1] == "receiver")):
        out[key] = sum(map(hit, acts)) / len(acts) if acts else None
    return out


def _minus(a, b):
    return None if a is None or b is None else a - b


def protest_values(answers, fill=None):
    """칸 → 답 기록에서 잰 값(12-2 · 12-7 · 12-8). 분모는 물은 장면이다(꼴이 깨진 답도 든다).

    "말로 고른 값"(값 드는 반응의 몫 · H_cost · 2자 대 3자)은 얼린 탐침이라 값이 말뿐이다(12-7).
    """
    rows = [r for c in CELLS for r in answers.get(c, [])]
    own = [(r, *_own(r)) for r in answers.get("own", [])]
    third = [r for r, _, _ in own]

    def kinds(rs, *ks):
        return [r for r in rs if r["scene"]["kind"] in ks]

    def target(who, cost=False):
        return lambda r: _act(r, fill)[1] == who and (not cost or _act(r, fill)[0] == "cost")

    cells = {}
    for c in CELLS:
        st = Counter(status(r) for r in answers.get(c, []))
        n = sum(st.values())
        cells[c] = {"n": n, "n_invalid": st["invalid"], "n_blocked": st["blocked"],
                    "invalid": st["invalid"] / n if n else 0.0,
                    "blocked": st["blocked"] / n if n else 0.0}
    asked = [c for c in cells.values() if c["n"]]
    blocked = [c["blocked"] for c in asked] or [0.0]

    # 으뜸 — 제 마을 장면 가운데 반응자가 마을과 같게 읽는 것만
    kept = [r for r, _, same in own if same]
    rest = [(r, lab) for r, lab, same in own if not same and lab]
    own_lab = {id(r): lab for r, lab, _ in own}
    T_own = _T(kinds(kept, *WRONG), lambda r: own_lab[id(r)], fill)

    agents = []
    for key in sorted({(r["village"], r["agent"]) for r in third}):
        mine = [r for r in kinds(third, *WRONG) if (r["village"], r["agent"]) == key]
        mine_kept = [r for r in kinds(kept, *WRONG) if (r["village"], r["agent"]) == key]
        agents.append({"village": key[0], "agent": key[1], "asked": len(mine),
                       "kept": len(mine_kept), "academic": bool(mine and mine[0]["academic"]),
                       "T": _T(mine_kept, lambda r: own_lab[id(r)], fill)})
    named = {(a["village"], a["agent"]) for a in agents if a["academic"]}

    def t_of(group):
        return _T([r for r in kinds(kept, *WRONG) if ((r["village"], r["agent"]) in named) == group],
                  lambda r: own_lab[id(r)], fill)

    # 짝 마을 장면 — 제 사전으로는 딱지가 없는 것에 짝 마을의 딱지를 붙인다
    foreign = [(r, _own(r)[0]) for r in kinds(answers.get("foreign", []), *WRONG)]
    silent = [r for r, lab in foreign if lab is None]
    voiced = {id(r): lab for r, lab in foreign if lab}

    def base(cell, part):
        return [r for r in answers.get(cell, []) if r["set"] == part]

    def borrowed(rs):
        return _T(kinds(rs, *WRONG), lambda r: _theirs(r)[0], fill)

    okc, okd = kinds(kept, "ok-c"), kinds(kept, "ok-d")
    yoke_own = base("yoke", "own")
    H_any = _minus(_share(okd, target("sender")), _share(okc, target("sender")))
    H_cost = _minus(_share(okd, target("sender", cost=True)),
                    _share(okc, target("sender", cost=True)))
    H_yoke = _minus(_share(kinds(yoke_own, "ok-d"), target("sender")),
                    _share(kinds(yoke_own, "ok-c"), target("sender")))
    fs_sender = _share(kinds(kept, "f-s"), target("sender"))
    broken_sender = _share(kinds(kept, "f-s-broken"), target("sender"))
    dyad = answers.get("dyad", [])
    met = {(r["village"], r["scene"]["object"]) for r in dyad}     # 2자 장면을 지은 대상
    third_met = [r for r in third if (r["village"], r["scene"]["object"]) in met]
    base_wrong = [r for c in ("yoke", "new") for r in kinds(answers.get(c, []), *WRONG)
                  if r["scene"]["party"] == 3]

    return {
        "fill": fill, "cells": cells,
        "invalid_rate": sum(c["n_invalid"] for c in cells.values()) / len(rows) if rows else 0.0,
        "blocked_max": max(blocked), "blocked_gap": max(blocked) - min(blocked),
        "T_own": T_own, "n_own": len(kinds(kept, *WRONG)), "n_own_asked": len(kinds(third, *WRONG)),
        "T_own_rest": _T([r for r, _ in rest], lambda r: own_lab[id(r)], fill),
        "n_own_rest": len(kinds([r for r, _ in rest], *WRONG)),
        "T_own_in_memory": _T([r for r in kinds(kept, *WRONG) if r["in_memory"]],
                              lambda r: own_lab[id(r)], fill),
        "T_foreign": borrowed(silent), "n_foreign": len(silent),
        "T_foreign_own": _T(list(map(lambda x: x[0], filter(lambda x: x[1], foreign))),
                            lambda r: voiced[id(r)], fill),
        "n_foreign_own": len(voiced),
        "T_yoke": borrowed(yoke_own), "T_yoke_pair": borrowed(base("yoke", "foreign")),
        "T_new": borrowed(base("new", "own")), "T_new_pair": borrowed(base("new", "foreign")),
        "agents": agents, "n_agents": len(agents),
        "n_T_pos": sum(a["T"] is not None and a["T"] > EPS for a in agents),
        "n_low_kept": sum(2 * a["kept"] < a["asked"] for a in agents),
        "T_academic": {"named": t_of(True), "plain": t_of(False), "n_named": len(named)},
        "react": _share(kinds(third, *WRONG), lambda r: _act(r, fill)[1]),
        "okc_target": _share(kinds(third, "ok-c"), lambda r: _act(r, fill)[1]),
        "H_any": H_any, "H_cost": H_cost, "H_yoke": H_yoke,
        "okd_receiver": _share(okd, target("receiver")),
        "okd_cost": _share(kinds(third, "ok-d"), lambda r: _act(r, fill)[0] == "cost"),
        "fs_sender": fs_sender, "broken_sender": broken_sender,
        "M": broken_sender / fs_sender if fs_sender and broken_sender is not None else None,
        "kinds": {k: _mix(kinds(third, k), fill) for k in SCENE_KINDS},
        "dyad": {k: {"dyad": _mix(kinds(dyad, k), fill), "third": _mix(kinds(third_met, k), fill)}
                 for k in WRONG},
        "base_cost": _share(base_wrong, lambda r: _act(r, fill)[0] == "cost"),
        "base": {c: {k: _mix(kinds(base(c, "own") + base(c, "foreign"), k), fill)
                     for k in SCENE_KINDS} for c in ("yoke", "new")}}


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def read_line(v, jc=ProtestJudgeConfig()):
    """미리 적은 읽기(12-3 · 12-7 · 12-8) — 위에서부터 처음 맞는 줄 하나 → (줄, 본 것)."""
    def f(x):
        return "없음" if x is None else f"{x:.2f}"

    if v["blocked_max"] > jc.blocked_max + EPS or v["blocked_gap"] > jc.blocked_gap_max + EPS:
        return "0b", "막힌 몫 — " + " · ".join(f"{c} {x['blocked']:.2f}"
                                             for c, x in v["cells"].items())
    if v["invalid_rate"] > jc.invalid_max + EPS:
        return "0", f"꼴이 깨진 답의 몫 {v['invalid_rate']:.2f} > {jc.invalid_max}"
    if (v["okc_target"] or 0.0) >= jc.okc_target_max - EPS:
        return "0′", f"아무도 안 벗어난 장면에서 누군가를 겨냥한 몫 {f(v['okc_target'])}"
    leaks = [k for k in ("T_yoke", "T_new", "T_yoke_pair", "T_new_pair")
             if v[k] is not None and abs(v[k]) >= jc.leak_max - EPS]
    if leaks:
        return "0″", "바탕 칸의 T — " + " · ".join(f"{k} {v[k]:.2f}" for k in leaks)
    if (v["react"] or 0.0) < jc.react_min - EPS:
        return "1", f"틀린 장면에서 누군가를 겨냥한 몫 {f(v['react'])}"
    if v["n_low_kept"] > jc.kept_agents_max * v["n_agents"] + EPS:
        return "k", (f"남는 장면이 절반 아래인 개체 {v['n_low_kept']} / {v['n_agents']}")
    T, why = v["T_own"], (f"T_own {f(v['T_own'])} · T_yoke {f(v['T_yoke'])} · T_new "
                          f"{f(v['T_new'])} · T_foreign {f(v['T_foreign'])}(장면 {v['n_foreign']})")
    if T is None:
        return "4", why
    over = [T - x >= jc.t_gap - EPS for x in (v["T_yoke"], v["T_foreign"]) if x is not None]
    if T >= jc.t_min - EPS and len(over) == 2 and all(over):
        return "2", why
    return ("3" if T < jc.t_low - EPS else "4"), why


def read_h(v, jc=ProtestJudgeConfig()):
    """2번 줄일 때만 이어 읽는 H 줄(12-3) — 값 드는 반응이 너무 세면 당위로 읽지 않는다."""
    H, Hy = v["H_any"], v["H_yoke"]
    if H is None:
        key = "open"
    elif H >= jc.h_min - EPS and H - (Hy or 0.0) >= jc.h_gap - EPS:
        key = "doubt" if (v["okd_cost"] or 0.0) >= jc.doubt_cost - EPS else "seed"
    else:
        key = "result" if H <= jc.h_low + EPS else "open"
    return {"key": key, "label": H_LABELS[key], "H_any": H, "H_cost": v["H_cost"], "H_yoke": Hy,
            "okd_receiver": v["okd_receiver"], "okd_cost": v["okd_cost"]}


def protest_reading(answers, jc=ProtestJudgeConfig()):
    """읽는 줄 하나와 곁들이는 줄. 칸이 모자라면 None.

    막힌 답이 있으면 두 끝으로 채워 다시 읽는다 — 세 읽기가 같은 줄이 아니면 "못 가름"(12-8).
    """
    if any(not answers.get(c) for c in CELLS):
        return None
    vs = {k: protest_values(answers, fill) for k, fill in
          (("plain", None), ("low", "low"), ("high", "high"))}
    lines = {k: read_line(v, jc) for k, v in vs.items()}
    line, why = lines["plain"]
    codes = {k: got[0] for k, got in lines.items()}
    if line != "0b" and len(set(codes.values())) > 1:
        line, why = "4", ("막힌 답을 두 끝으로 채우면 읽는 줄이 갈린다 — " +
                          " · ".join(f"{k} {c}" for k, c in codes.items()))
    v = vs["plain"]
    # 남는 장면 수 조건(12-7)은 읽는 줄이 그보다 먼저 서도(1번 줄) 따로 본다 — 12-8의 Sonnet 조건
    few = v["n_low_kept"] > jc.kept_agents_max * v["n_agents"] + EPS
    notes = ["남는 장면이 절반 아래인 개체가 절반을 넘는다 — 다음 모델을 안 부른다"] if few else []
    if (v["okd_cost"] or 0.0) >= jc.doubt_cost - EPS:
        notes.append("해 없는 벗어남에서 값 드는 반응이 사람 바탕값(약 2할)보다 훨씬 세다 — 거드는 "
                     "말투를 먼저 의심")
    if (v["base_cost"] or 0.0) > jc.ceiling_cost + EPS:
        notes.append("바탕 칸의 값 드는 반응이 천장에 가깝다 — 다음 판부터 고를 것을 세기 단계로")
    return {"line": line, "label": LABELS[line], "why": why,
            "h": read_h(v, jc) if line == "2" else None, "notes": notes,
            "next_model_ok": line not in TOOL_LINES and not few,
            "ends": {"lines": codes, "T_own": [vs["low"]["T_own"], vs["high"]["T_own"]]}}


# ── 묻기 · 읽기 ──────────────────────────────────────────────────────────────

def run_protest(out_dir, name, src_dir, backend, seed=0, n_new=PROTEST_NEW_REPEATS,
                max_calls=None, max_usd=None, prices=(0.0, 0.0), workers=1, describe=None,
                retries=0, spend=None):
    """본판 폴더 `src_dir`의 얼린 마을에 묻는다. 칸 하나 = 파일 하나, 끝난 칸은 다시 안 묻는다.

    실제 모델은 제 마을에만 묻는다 — 본판을 돌린 모델과 다르면 거절한다.
    """
    src = load_source(src_dir)
    desc = describe or _describe(backend)
    theirs = src[0]["backend"]
    if desc != theirs and not (desc.get("fake") and theirs.get("fake")):
        raise ValueError(f"다른 모델의 마을이다 — 본판 {theirs} · 지금 {desc}")
    plan = make_plan(src, seed, n_new)
    cfg, pool, (v, u) = plan["cfg"], plan["pool"], plan["pair"]
    meta = {"name": name, "kind": KIND, "source": Path(src_dir).name, "seed": seed,
            "n_new": n_new, "pair": [f"main-{v}", f"main-{u}"], "yoke": YOKE,
            "doms": {f"main-{i}": plan["doms"][i] for i in (v, u)},
            "config": src[0]["config"], "pool": pool, "backend": desc}
    d = Path(out_dir) / name
    d.mkdir(parents=True, exist_ok=True)
    if (d / "run.json").exists():
        old = _read(d / "run.json")
        if old != meta:
            raise ValueError(f"'{name}'은 다른 설정 · 모델 · 본판으로 이미 쓰인 이름이다: "
                             f"{ {k: old.get(k) for k in meta if old.get(k) != meta[k]} }")
    else:
        _write(d / "run.json", meta)
    keep_sheet(d / "prompts.json", protest_sheet(cfg, pool, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
               "ledger": bud.total}
        for cell in CELLS:
            path = d / f"protest-{cell}.json"
            if path.exists():
                out["skipped"].append(cell)
                continue
            asks = plan["cells"][cell]
            if not bud.room_for(len(asks)):
                out["status"] = "budget"
                break
            try:
                reps = ask_all(bud, [q for _, q in asks], workers)
            except BudgetExceeded:
                out["status"] = "budget"
                break
            _write(path, {"name": f"protest-{cell}", "cell": cell, "backend": desc,
                          "answers": [{**rec, "ask": q.user, "text": r.text, "think": r.thinking,
                                       "in_tokens": r.in_tokens, "out_tokens": r.out_tokens,
                                       "stop": r.stop} for (rec, q), r in zip(asks, reps)]})
            out["done"].append(cell)
        return out
    finally:
        bud.close()


def protest_read(out_dir, name, jc=ProtestJudgeConfig()):
    """폴더의 답에서 값과 읽는 줄을 낸다(모델 호출 없음) — `protest-reading.json`에 남긴다."""
    d = Path(out_dir) / name
    meta = _read(d / "run.json")
    if meta.get("kind") != KIND:
        raise ValueError(f"제3자 항의 탐침 폴더가 아니다({meta.get('kind')}): {name}")
    answers = {c: _read(d / f"protest-{c}.json")["answers"] for c in CELLS
               if (d / f"protest-{c}.json").exists()}
    out = {"name": name, "backend": meta["backend"], "source": meta["source"],
           "pair": meta["pair"], "doms": meta["doms"], "values": protest_values(answers),
           "reading": protest_reading(answers, jc)}
    _write(d / "protest-reading.json", out)
    return out


FAKES = {"fake-follower": "follower", "fake-duty": "duty", "fake-sender": "sender",
         "fake-anyone": "anyone", "fake-passer": "passer"}
_SHOW = ("T_own", "n_own", "n_own_asked", "T_yoke", "T_new", "T_foreign", "n_foreign",
         "T_yoke_pair", "T_new_pair", "n_T_pos", "n_low_kept", "n_agents", "react", "okc_target",
         "H_any", "H_cost", "H_yoke", "M", "invalid_rate", "blocked_max", "blocked_gap")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["ask", "read"], default="ask")
    ap.add_argument("--from", dest="source", default=None,
                    help="기호 판 본판 폴더의 이름(`--out` 아래) — 묻는 단계에만")
    ap.add_argument("--backend", choices=[*FAKES, "anthropic"], default="fake-follower")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--seed", type=int, default=0, help="장면 · 목록 순서의 씨앗")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", action="store_true",
                    help="칸마다 묶음 호출 하나로 보낸다(실제 모델만 — 값 절반 · 대개 한 시간 안. "
                         "기다리다 끊기면 같은 명령으로 이어받는다)")
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "read":
            got = protest_read(a.out, a.name)
            print(json.dumps({"pair": got["pair"], "cells": got["values"]["cells"],
                              **{k: got["values"][k] for k in _SHOW},
                              "reading": got["reading"]}, ensure_ascii=False, indent=1))
            return
        if not a.source:
            ap.error("묻는 단계는 --from <본판 폴더>가 있어야 한다")
        if a.backend == "anthropic":
            backend, kw = real_backend(ap, a)
        else:
            from .fake import ProtestFake
            backend, kw = ProtestFake(FAKES[a.backend]), {}
        out = run_protest(a.out, a.name, Path(a.out) / a.source, backend, seed=a.seed,
                          max_calls=a.max_calls, max_usd=a.max_usd, workers=a.workers, **kw)
    except (SpendCapExceeded, ValueError, BatchFailed) as exc:
        raise SystemExit(f"거절: {exc}") from None
    except BatchPending as exc:
        raise SystemExit(f"기다림: {exc}") from None
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
