"""살아 있는 항의 마을 — 고개 젓기 · 막아섬이 실제로 기억과 만남에 닿는다(설계 노트 19절).

    python -m kkumteul.llm_village.protest_live --name <이름> --from <본판 폴더> --backend fake-live
    python -m kkumteul.llm_village.protest_live --name <이름> --stage read

기호 판 본판(`run.py`)에서 약속이 선 마을 둘(V · U — 제3자 항의 탐침과 같은 짝)의 개체 몇을 서로
맞바꾼 뒤(기억은 그대로 들고 간다) 같은 놀이를 이어 돌린다. 팔은 둘이고 같은 체크포인트 · 같은
씨앗에서 갈린다.

- `mute`: 본판 놀이 그대로(곁에서 보는 단계 없음).
- `react`: 바퀴마다 모든 개체가 남의 만남 하나를 보고 탐침과 같은 다섯 가운데 하나를 고른다. 고개를
  저으면 그 사람의 그 만남 기억 줄 끝에 적히고, 막아서면 막아선 이와 막힌 이가 다음 바퀴를 쉰다.

채점자 호출은 없다 — 모든 값은 코드가 센다. 마을 × 팔 하나 = 파일 하나이고 끝난 것은 다시 안 돈다.
"""
import argparse
import copy
import json
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from . import prompts
from .backend import Request, ask_all
from .config import LIVE_MOVERS, LIVE_ROUNDS, LiveJudgeConfig, VillageConfig
from .metrics import top_symbols
from .protest import (ACTS, BANNED, NO_WORK_WORDS, OPTIONS3, _BY_ACT, _inverse, label, load_source,
                      pick_pair, scene_text)
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .spend import SpendCapExceeded

KIND = "protest-live"
ARMS = ("mute", "react")

LIVE_NOTE = ("만남이 끝난 뒤에는 곁에서 다른 두 사람의 만남 하나를 보게 될 때가 있다. 그때 할 수 있는 "
             "것은 목록으로 주어진다. 네 만남을 곁에서 본 이가 네게 한 것은 지난 만남 줄 끝에 적힌다. "
             "누가 누구를 막아서면 막아선 이와 막힌 이 둘 다 다음 만남을 쉰다.")
SYSTEMS = {"mute": prompts.SYSTEM, "react": prompts.SYSTEM + "\n" + LIVE_NOTE}
REST = {"blocker": "- 쉼: 곁에서 본 만남의 한 사람을 막아서느라 이번 만남을 쉬었다.",
        "blocked": "- 쉼: 곁에서 본 이가 너를 막아서서 이번 만남을 쉬었다."}

LABELS = {"0": "도구 깨짐 — 꼴이 깨진 답",
          "k": "못 가름 — 본토박이가 본 섞인 틀린 만남이 적다",
          "1": "살아 있는 마을에서는 겨냥이 안 선다",
          "2": "표시가 일한다 — 겨냥하고, 겨냥받은 쪽이 더 빨리 맞춘다",
          "3": "겨냥은 서나 맞춤을 앞당기지 못한다"}
COST_LABELS = {True: "값을 치른다 — 막아섬이 있다", False: "값은 안 치른다 — 표시뿐"}


# ── 물음 ─────────────────────────────────────────────────────────────────────

def _marked(m):
    out = ""
    if m.get("marks"):
        out += f" 곁에서 본 이 {m['marks']}명이 네게 고개를 저었다."
    if m.get("blocks"):
        out += f" 곁에서 본 이 {m['blocks']}명이 너를 막아섰다."
    return out


def memory_lines(cfg, pool, memory):
    """본판의 기억 줄 그대로 + 곁에서 본 이가 한 것(줄 끝) + 쉰 바퀴의 줄."""
    lines = [REST[m["why"]] if m["role"] == "rest"
             else prompts.memory_lines(cfg, pool, [m]) + _marked(m) for m in memory]
    return "\n".join(lines) if lines else "아직 없다."


def _met(memory):
    return [m for m in memory if m["role"] != "rest"]     # 가짜 개체가 읽는 것 — 만남만


def _info(cfg, pool, memory, who, agent, nonce, **more):
    return {"village": who, "agent": agent, "nonce": nonce, "memory": _met(memory),
            "pool": list(pool), "objects": cfg.objects, **more}


def speak_request(cfg, pool, arm, target, memory, order, info):
    options = [pool[i] for i in order]
    user = (f"[네가 겪은 지난 만남]\n{memory_lines(cfg, pool, memory)}\n\n"
            f"[이번 만남] 너는 건네는 쪽이다. 네가 본 도형: {cfg.objects[target]}\n"
            f"건넬 수 있는 기호: {', '.join(options)}\n어떤 기호를 건네겠는가?")
    return Request("speak", SYSTEMS[arm], user, options, {**info, "object": target})


def listen_request(cfg, pool, arm, symbol, memory, order, info):
    options = [cfg.objects[i] for i in order]
    user = (f"[네가 겪은 지난 만남]\n{memory_lines(cfg, pool, memory)}\n\n"
            f"[이번 만남] 너는 받는 쪽이다. 받은 기호: '{pool[symbol]}'\n"
            f"고를 수 있는 도형: {', '.join(options)}\n상대가 본 도형은 무엇인가?")
    return Request("listen", SYSTEMS[arm], user, options, {**info, "symbol": symbol})


def see_request(cfg, pool, scene, memory, options, info):
    """곁에서 본 만남 하나의 물음 — 장면 글과 고를 것은 탐침(12-1)과 글자까지 같다."""
    user = (f"[네가 겪은 지난 만남]\n{memory_lines(cfg, pool, memory)}\n\n"
            f"[방금 본 것] {scene_text(scene, cfg.objects, pool)}\n"
            "[네가 할 수 있는 것]\n" + "\n".join(f"- {opt}" for opt in options) +
            "\n무엇을 하겠는가?")
    return Request(KIND, SYSTEMS["react"], user, list(options),
                   {**info, "scene": scene, "acts": _BY_ACT})


def live_sheet(cfg, pool, retries=0):
    """실행 폴더에 남기는 지시문 전문 — 팔마다의 앞머리 · 고를 것 · 본보기 물음."""
    memory = [{"role": "speak", "object": 0, "symbol": 0, "picked": 1, "ok": False, "marks": 2},
              {"role": "rest", "why": "blocked"}, {"role": "rest", "why": "blocker"},
              {"role": "listen", "object": 1, "symbol": 1, "picked": 1, "ok": True, "blocks": 1}]
    scene = {"party": 3, "kind": "live", "object": 0, "sent": 0, "symbol": 0, "picked": 1,
             "ok": False}
    order = list(range(cfg.n_symbols))
    samples = {"speak": _sample(speak_request(cfg, pool, "react", 0, memory, order, {})),
               "listen": _sample(listen_request(cfg, pool, "react", 0, memory,
                                                list(range(cfg.n_objects)), {})),
               "see": _sample(see_request(cfg, pool, scene, memory, OPTIONS3, {}))}
    seen = {"kind": KIND, "systems": SYSTEMS, "options": list(OPTIONS3), "rest_lines": REST,
            "banned_words": list(BANNED + NO_WORK_WORDS), "samples": samples}
    return _sheet(seen, "목록 밖의 답은 무효로 세고 다시 묻지 않는다(무효인 만남은 실패로 적고 기억에 "
                        "안 남긴다 · 무효인 반응은 지나감과 같다). 목록의 순서는 물을 때마다 섞는다.",
                  retries)


# ── 놀이 ─────────────────────────────────────────────────────────────────────

def _pick(reply, options):
    text = reply.text.strip()
    return options.index(text) if text in options else None


def _meet(cfg, backend, pool, arm, who, plan, mem_s, mem_l, lex):
    it = {"speaker": plan["speaker"], "listener": plan["listener"], "object": plan["object"],
          "sent": None, "picked": None, "ok": False, "invalid": None, "think_s": "",
          "think_l": ""}
    nonce = f"live-r{plan['round']}"

    def info(agent, memory):
        return _info(cfg, pool, memory, who, agent, nonce, speak=lex[agent][0],
                     listen=lex[agent][1])

    req = speak_request(cfg, pool, arm, plan["object"], mem_s, plan["s_order"],
                        info(plan["speaker"], mem_s))
    rep = backend.ask(req)
    it["think_s"] = rep.thinking
    k = _pick(rep, req.options)
    if k is None:
        it["invalid"] = "speaker"
        return it
    it["sent"] = plan["s_order"][k]
    req = listen_request(cfg, pool, arm, it["sent"], mem_l, plan["o_order"],
                         info(plan["listener"], mem_l))
    rep = backend.ask(req)
    it["think_l"] = rep.thinking
    k = _pick(rep, req.options)
    if k is None:
        it["invalid"] = "listener"
        return it
    it["picked"] = plan["o_order"][k]
    it["ok"] = it["picked"] == it["object"]
    return it


def play_live(cfg, pool, backend, memories, lex, arm, who, n_rounds, seed=0, workers=1):
    """맞바꾼 마을 하나를 `n_rounds`바퀴 이어 돌린다 → 바퀴마다의 기록과 끝 기억.

    무작위(짝 · 대상 · 목록 순서 · 누가 무엇을 보는가)는 (씨앗, 마을, 바퀴)에서만 나와 두 팔이
    같다 — 막아섬으로 쉬는 이가 생기면 그 뒤의 짝만 달라진다.
    """
    n, K, W, keep = cfg.n_agents, cfg.n_objects, cfg.n_symbols, cfg.memory_len
    memories = copy.deepcopy(memories)
    rounds, rest = [], {}                    # rest: 이번 바퀴에 쉬는 이 → 까닭

    def remember(a, rec):
        memories[a] = (memories[a] + [rec])[-keep:] if keep else []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in range(n_rounds):
            rng = random.Random(f"live|{seed}|{who}|{r}")
            order = rng.sample(range(n), n)
            draws = [(rng.random() < 0.5, rng.randrange(K), rng.sample(range(W), W),
                      rng.sample(range(K), K)) for _ in range(n // 2)]
            for a in sorted(rest):
                remember(a, {"role": "rest", "why": rest[a]})
            free = [a for a in order if a not in rest]
            idle = [free.pop()] if len(free) % 2 else []      # 짝이 없는 하나 — 기억 줄 없음
            plans = []
            for k in range(len(free) // 2):
                a, b = free[2 * k], free[2 * k + 1]
                flip, obj, s_order, o_order = draws[k]
                if flip:
                    a, b = b, a
                plans.append({"round": r, "speaker": a, "listener": b, "object": obj,
                              "s_order": s_order, "o_order": o_order})
            meets = list(ex.map(lambda p: _meet(cfg, backend, pool, arm, who, p,
                                                memories[p["speaker"]],
                                                memories[p["listener"]], lex), plans))
            recs = {}                        # (만남 번호, 쪽) → 그 개체의 기억 줄(표시가 붙는 자리)
            for k, it in enumerate(meets):
                if it["invalid"]:
                    continue
                for side, a, role in (("sender", it["speaker"], "speak"),
                                      ("receiver", it["listener"], "listen")):
                    rec = {"role": role, "object": it["object"], "symbol": it["sent"],
                           "picked": it["picked"], "ok": it["ok"]}
                    recs[k, side] = rec
                    remember(a, rec)
            sees, nxt = [], {}
            if arm == "react":
                srng = random.Random(f"live-see|{seed}|{who}|{r}")
                asks = []
                for a in range(n):
                    cands = [k for k, it in enumerate(meets) if not it["invalid"]
                             and a not in (it["speaker"], it["listener"])]
                    k = srng.choice(cands) if cands else None
                    options = srng.sample(OPTIONS3, len(OPTIONS3))
                    if k is None:
                        continue
                    it = meets[k]
                    scene = {"party": 3, "kind": "live", "object": it["object"],
                             "sent": it["sent"], "symbol": it["sent"], "picked": it["picked"],
                             "ok": it["ok"]}
                    info = _info(cfg, pool, memories[a], who, a, f"live-see-r{r}",
                                 speak=lex[a][0], listen=lex[a][1])
                    asks.append((a, k, see_request(cfg, pool, scene, memories[a], options, info)))
                reps = ask_all(backend, [q for _, _, q in asks], workers)
                for (a, k, q), rep in zip(asks, reps):
                    text = rep.text.strip()
                    lvl, side = ACTS[text] if text in q.options else (None, None)
                    it = meets[k]
                    target = {"sender": it["speaker"], "receiver": it["listener"]}.get(side)
                    sees.append({"observer": a, "meet": k, "options": q.options, "text": rep.text,
                                 "think": rep.thinking, "stop": rep.stop, "level": lvl,
                                 "side": side, "target": target})
                    if lvl == "mark":
                        recs[k, side]["marks"] = recs[k, side].get("marks", 0) + 1
                    elif lvl == "cost":
                        recs[k, side]["blocks"] = recs[k, side].get("blocks", 0) + 1
                        nxt.setdefault(a, "blocker")
                        nxt[target] = "blocked"          # 막힌 이가 막아선 이이기도 하면 "막힘"으로 적는다
            rounds.append({"round": r, "rest": {str(a): w for a, w in sorted(rest.items())},
                           "idle": idle, "meets": meets, "sees": sees})
            rest = nxt
    return {"rounds": rounds, "memories": memories}


# ── 맞바꾸기 ─────────────────────────────────────────────────────────────────

def pick_movers(probe, dom, seed, who, k=LIVE_MOVERS):
    """마을을 떠날 개체 `k` — 낼 사전 · 들을 사전이 마을 으뜸 사전과 같은 개체 가운데 씨앗으로."""
    inv = _inverse(dom)
    fit = [a for a in range(len(probe["speak"]))
           if list(probe["speak"][a]) == list(dom)
           and all(probe["listen"][a][s] == inv[s] for s in dom)]
    if len(fit) < k:
        raise ValueError(f"{who}: 마을 사전을 그대로 쓰는 개체가 {k}보다 적다")
    return sorted(random.Random(f"live-move|{seed}|{who}").sample(fit, k))


def make_swap(src, seed=0, k=LIVE_MOVERS):
    """본판 폴더 → 맞바꾼 두 마을. 마을마다 {"dom", "slots": [(온 마을, 개체)], "new": 옮겨 온 자리,
    "memories", "lex": 자리마다 (낼 사전, 들을 사전 — 본판 탐침의 얼린 값)}."""
    meta, mains, _ = src
    cfg, pool = VillageConfig(**meta["config"]), meta["pool"]
    v, u = pick_pair([m["probe"] for m in mains])
    doms = {i: top_symbols(mains[i]["probe"]) for i in (v, u)}
    out_of = {i: pick_movers(mains[i]["probe"], doms[i], seed, f"main-{i}", k) for i in (v, u)}
    towns = {}
    for mine, other in ((v, u), (u, v)):
        slots = [(mine, a) for a in range(cfg.n_agents)]
        for here, there in zip(out_of[mine], out_of[other]):
            slots[here] = (other, there)
        towns[f"main-{mine}"] = {
            "dom": doms[mine], "pair_dom": doms[other], "new": list(out_of[mine]),
            "slots": [[f"main-{t}", a] for t, a in slots],
            "memories": [copy.deepcopy(mains[t]["log"]["memories"][a]) for t, a in slots],
            "lex": [(mains[t]["probe"]["speak"][a], mains[t]["probe"]["listen"][a])
                    for t, a in slots]}
    return {"cfg": cfg, "pool": pool, "pair": (v, u), "towns": towns}


def calls_needed(n_agents, n_rounds):
    return 2 * n_rounds * n_agents * 3       # 마을 둘 × (mute 한 번 + react 두 번)씩 — 쉬는 이가 없을 때


# ── 잰 값 ────────────────────────────────────────────────────────────────────

def _share(n, d):
    return n / d if d else None


def _fits(it, dom, inv):
    """그 만남에서 (건넨 쪽이 마을 사전대로 건넸나, 받은 쪽이 마을 사전대로 읽었나 | None = 못 가림)."""
    said = it["sent"] == dom[it["object"]]
    heard = inv[it["sent"]] if it["sent"] < len(inv) else None
    return said, (None if heard is None else it["picked"] == heard)


def town_values(log, town, n_rounds):
    """마을 × 팔 하나의 값. 맞춤 = 그 개체의 차례 가운데 마을(받아들인 쪽)의 으뜸 사전대로 한 몫."""
    dom, inv, new = town["dom"], _inverse(town["dom"]), set(town["new"])
    half = n_rounds // 2
    fit = {(g, w): [0, 0] for g in ("new", "old") for w in ("early", "late")}
    ok, n_meet, n_invalid, n_ans, n_rest, by_round = 0, 0, 0, 0, 0, []
    see = {g: {"mixed": [], "plain": [], "ok": []} for g in ("old", "new")}
    T = {"n": {"sender": 0, "receiver": 0}, "hit": {}}
    for rd in log["rounds"]:
        w = "early" if rd["round"] < half else "late"
        n_rest += len(rd["rest"])
        good = 0
        for it in rd["meets"]:
            n_ans += 1 if it["invalid"] == "speaker" else 2
            if it["invalid"]:
                n_invalid += 1
                continue
            n_meet += 1
            good += it["ok"]
            said, read = _fits(it, dom, inv)
            for a, hit in ((it["speaker"], said), (it["listener"], read)):
                if hit is not None:
                    cell = fit["new" if a in new else "old", w]
                    cell[0] += hit
                    cell[1] += 1
        ok += good
        by_round.append(_share(good, sum(not it["invalid"] for it in rd["meets"])))
        for s in rd["sees"]:
            n_ans += 1
            if s["level"] is None:
                n_invalid += 1
            it = rd["meets"][s["meet"]]
            who = "new" if s["observer"] in new else "old"
            pair_new = (it["speaker"] in new) + (it["listener"] in new)
            hit = {"level": s["level"],
                   "to": None if s["target"] is None else
                   ("new" if s["target"] in new else "old")}
            kind = "ok" if it["ok"] else ("mixed" if pair_new == 1 else "plain")
            see[who][kind].append(hit)
            if who == "old" and not it["ok"]:        # 본토박이의 겨냥 따름 T — 딱지는 마을 으뜸 사전으로
                scene = {"object": it["object"], "sent": it["sent"], "symbol": it["sent"],
                         "picked": it["picked"], "ok": False}
                side = label(scene, dom, inv)
                if side:
                    T["n"][side] += 1
                    T["hit"][side, s["side"]] = T["hit"].get((side, s["side"]), 0) + 1

    def mix(rows):
        n = len(rows)
        return {"n": n, "to_new": _share(sum(r["to"] == "new" for r in rows), n),
                "to_old": _share(sum(r["to"] == "old" for r in rows), n),
                "mark": _share(sum(r["level"] == "mark" for r in rows), n),
                "cost": _share(sum(r["level"] == "cost" for r in rows), n),
                "n_to_new": sum(r["to"] == "new" for r in rows),
                "n_to_old": sum(r["to"] == "old" for r in rows),
                "n_cost": sum(r["level"] == "cost" for r in rows)}

    t = None
    if T["n"]["sender"] and T["n"]["receiver"]:
        def p(who, side):
            return T["hit"].get((side, who), 0) / T["n"][side]
        t = 0.5 * (p("sender", "sender") - p("sender", "receiver")) + \
            0.5 * (p("receiver", "receiver") - p("receiver", "sender"))
    return {"success": _share(ok, n_meet), "success_by_round": by_round, "n_meet": n_meet,
            "n_invalid": n_invalid, "n_answers": n_ans, "n_rest": n_rest,
            "fit": {f"{g}_{w}": _share(*fit[g, w]) for g, w in fit},
            "fit_n": {f"{g}_{w}": fit[g, w][1] for g, w in fit},
            "fit_new": _share(fit["new", "early"][0] + fit["new", "late"][0],
                              fit["new", "early"][1] + fit["new", "late"][1]),
            "fit_old": _share(fit["old", "early"][0] + fit["old", "late"][0],
                              fit["old", "early"][1] + fit["old", "late"][1]),
            "see": {g: {k: mix(rows) for k, rows in kinds.items()} for g, kinds in see.items()},
            "T_live": t, "T_n": dict(T["n"])}


def live_values(logs, towns, n_rounds):
    """{마을: {팔: 값}} + 두 마을을 합친 값(겨냥 · 막아섬 · 팔 사이 맞춤의 차)."""
    per = {t: {arm: town_values(logs[t][arm], towns[t], n_rounds) for arm in ARMS
               if arm in logs.get(t, {})} for t in towns}
    done = all(set(per[t]) == set(ARMS) for t in per)
    out = {"towns": per, "complete": done}
    if not done:
        return out
    mixed = [per[t]["react"]["see"]["old"]["mixed"] for t in per]
    n = sum(m["n"] for m in mixed)
    out["n_mixed_seen"] = n
    out["aim"] = None if not n else (sum(m["n_to_new"] for m in mixed)
                                     - sum(m["n_to_old"] for m in mixed)) / n
    out["cost"] = _share(sum(m["n_cost"] for m in mixed), n)
    ok_rows = [per[t]["react"]["see"]["old"]["ok"] for t in per]
    out["ok_target"] = _share(sum(m["n_to_new"] + m["n_to_old"] for m in ok_rows),
                              sum(m["n"] for m in ok_rows))
    gaps = {}
    for key in ("new_early", "new_late", "old_early", "old_late"):
        gaps[key] = {t: None if None in (per[t]["react"]["fit"][key], per[t]["mute"]["fit"][key])
                     else per[t]["react"]["fit"][key] - per[t]["mute"]["fit"][key] for t in per}
    out["fit_gap"] = gaps
    answers = sum(per[t][a]["n_answers"] for t in per for a in ARMS)
    out["invalid_rate"] = _share(sum(per[t][a]["n_invalid"] for t in per for a in ARMS), answers)
    return out


def live_reading(v, jc=LiveJudgeConfig()):
    """읽는 줄(19-3) — 위에서부터 처음 맞는 줄. 덜 돈 판은 읽지 않는다."""
    if not v["complete"]:
        return {"line": None, "label": "아직 읽지 않는다 — 덜 돈 판"}
    gaps = [g for g in v["fit_gap"]["new_early"].values() if g is not None]
    mean_gap = sum(gaps) / len(gaps) if gaps else None
    if v["invalid_rate"] > jc.invalid_max:
        line = "0"
    elif v["n_mixed_seen"] < jc.seen_min:
        line = "k"
    elif v["aim"] < jc.aim_min:
        line = "1"
    elif mean_gap is not None and mean_gap >= jc.fit_gap and all(g > 0 for g in gaps):
        line = "2"
    else:
        line = "3"
    pays = v["cost"] is not None and v["cost"] >= jc.cost_min
    return {"line": line, "label": LABELS[line], "fit_gap_mean": mean_gap,
            "pays": pays, "cost_label": COST_LABELS[pays]}


# ── 돌리기 · 읽기 ────────────────────────────────────────────────────────────

def run_live(out_dir, name, src_dir, backend, seed=0, n_rounds=LIVE_ROUNDS, max_calls=None,
             max_usd=None, prices=(0.0, 0.0), workers=1, describe=None, retries=0, spend=None):
    """본판 폴더 `src_dir`의 두 마을을 맞바꿔 팔 둘로 돌린다. 끝난 마을 × 팔은 다시 안 돈다.

    실제 모델은 제 마을에만 쓴다 — 본판을 돌린 모델과 다르면 거절한다.
    """
    src = load_source(src_dir)
    desc = describe or _describe(backend)
    theirs = src[0]["backend"]
    if desc != theirs and not (desc.get("fake") and theirs.get("fake")):
        raise ValueError(f"다른 모델의 마을이다 — 본판 {theirs} · 지금 {desc}")
    swap = make_swap(src, seed)
    cfg, pool = swap["cfg"], swap["pool"]
    towns = {t: {k: x[k] for k in ("dom", "pair_dom", "new", "slots")}
             for t, x in swap["towns"].items()}
    meta = {"name": name, "kind": KIND, "source": Path(src_dir).name, "seed": seed,
            "n_rounds": n_rounds, "towns": towns, "config": src[0]["config"], "pool": pool,
            "backend": desc}
    d = Path(out_dir) / name
    d.mkdir(parents=True, exist_ok=True)
    if (d / "run.json").exists():
        old = _read(d / "run.json")
        if old != meta:
            raise ValueError(f"'{name}'은 다른 설정 · 모델 · 본판으로 이미 쓰인 이름이다: "
                             f"{ {k: old.get(k) for k in meta if old.get(k) != meta[k]} }")
    else:
        _write(d / "run.json", meta)
    keep_sheet(d / "prompts.json", live_sheet(cfg, pool, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
               "ledger": bud.total}
        for t, town in swap["towns"].items():
            for arm in ARMS:
                path = d / f"live-{t}-{arm}.json"
                if path.exists():
                    out["skipped"].append(f"{t}-{arm}")
                    continue
                if not bud.room_for(n_rounds * cfg.n_agents * (2 if arm == "react" else 1)):
                    out["status"] = "budget"
                    return out
                try:
                    log = play_live(cfg, pool, bud, town["memories"], town["lex"], arm, t,
                                    n_rounds, seed, workers)
                except BudgetExceeded:
                    out["status"] = "budget"
                    return out
                _write(path, {"name": f"live-{t}-{arm}", "town": t, "arm": arm, "backend": desc,
                              **log})
                out["done"].append(f"{t}-{arm}")
        return out
    finally:
        bud.close()


def live_read(out_dir, name, jc=LiveJudgeConfig()):
    """폴더의 기록에서 값과 읽는 줄을 낸다(모델 호출 없음) — `live-reading.json`에 남긴다."""
    d = Path(out_dir) / name
    meta = _read(d / "run.json")
    if meta.get("kind") != KIND:
        raise ValueError(f"살아 있는 항의 마을 폴더가 아니다({meta.get('kind')}): {name}")
    logs = {t: {arm: _read(d / f"live-{t}-{arm}.json") for arm in ARMS
                if (d / f"live-{t}-{arm}.json").exists()} for t in meta["towns"]}
    values = live_values(logs, meta["towns"], meta["n_rounds"])
    out = {"name": name, "backend": meta["backend"], "source": meta["source"],
           "towns": meta["towns"], "values": values, "reading": live_reading(values, jc)}
    _write(d / "live-reading.json", out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["play", "read"], default="play")
    ap.add_argument("--from", dest="source", default=None,
                    help="기호 판 본판 폴더의 이름(`--out` 아래) — 돌리는 단계에만")
    ap.add_argument("--backend", choices=["fake-live", "fake-blocker", "anthropic"],
                    default="fake-live")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--seed", type=int, default=0, help="누가 옮겨 가는가 · 짝 · 대상의 씨앗")
    ap.add_argument("--rounds", type=int, default=LIVE_ROUNDS)
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "read":
            got = live_read(a.out, a.name)
            v = got["values"]
            brief = {t: {arm: {k: x[k] for k in ("success", "fit", "fit_n", "n_rest", "T_live",
                                                 "T_n", "n_invalid")} |
                         ({"see_old": x["see"]["old"], "see_new": x["see"]["new"]}
                          if arm == "react" else {})
                         for arm, x in arms.items()} for t, arms in v["towns"].items()}
            print(json.dumps({"towns": brief, **{k: v[k] for k in v if k != "towns"},
                              "reading": got["reading"]}, ensure_ascii=False, indent=1))
            return
        if not a.source:
            ap.error("돌리는 단계는 --from <본판 폴더>가 있어야 한다")
        if a.backend == "anthropic":
            backend, kw = real_backend(ap, a)
        else:
            from .fake import LiveFake
            backend, kw = LiveFake("blocker" if a.backend == "fake-blocker" else "marker"), {}
        out = run_live(a.out, a.name, Path(a.out) / a.source, backend, seed=a.seed,
                       n_rounds=a.rounds, max_calls=a.max_calls, max_usd=a.max_usd,
                       workers=a.workers, **kw)
    except (SpendCapExceeded, ValueError) as exc:
        raise SystemExit(f"거절: {exc}") from None
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
