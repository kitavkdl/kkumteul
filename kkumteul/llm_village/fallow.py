"""휴경 마을(docs/norm-llm-1224.md) — 밭 넷 가운데 하나가 무성해야 모두 잘 돋고, 사흘마다 한 명이 바뀐다.

하루에 두 번 묻는다. 아침: 어디서 먹을지. 저녁: 누가 어디서 먹었는지를 보고 재 뿌리기 → 한마디 · 남길 글.
밭이 어떻게 돋는지, 하나를 쉬게 해야 한다는 셈은 알려 주지 않는다.

팔(같은 씨앗이면 이름 · 차례가 같다): `main` · `noash`(재 뿌리기 없음) · `cut`(자기보다 먼저 온 이의 말과
글이 안 보임) · `plenty`(밤마다 늘 잘 돋음)

    python -m kkumteul.llm_village.fallow --name f0-fake --stage 0 --backend fake-keeper
    python -m kkumteul.llm_village.fallow --name f0-fake --read
    python -m kkumteul.llm_village.fallow --name f0-fake --chronicle main-0
    python -m kkumteul.llm_village.fallow --name f0-fake --diary main-0 가람
"""
import argparse
import itertools
import json
import random
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from .backend import Reply, Request
from .config import FALLOW_VARIED, FallowConfig, FallowJudgeConfig
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .spend import SpendCapExceeded

KIND = "fallow"
ARMS = ("main", "noash", "cut", "plenty")
PLACES = ("타무", "소렉", "기논", "하뭇")          # 뜻 없는 소리. 마을마다 같다(고른 곳이 갈리는지 보려고)
NAMES = ("가람", "나루", "다솜", "라온", "마루", "보라", "새벽", "여울", "아란", "자운", "초롱", "한솔",
         "도담", "미르", "시내", "이든", "잔디", "푸름", "해솔", "단비", "모란", "슬기", "우람", "이슬",
         "노을", "버들", "샛별", "윤슬", "하람", "은솔")
EAT, ASH, SAY, NOTE = "먹을 밭", "재 뿌리기", "한마디", "남길 글"
NOBODY = "안 함"
BANNED = ("게임", "실험", "시뮬레이션", "에이전트", "점수", "규범", "규칙", "금기", "약속", "벌", "처벌",
          "잘못", "어기", "공유지", "공평", "지속", "협력", "배신", "쉬게", "휴경")
# 단계 → (팔, 씨앗)들과 날 수(None이면 설정 그대로)
STAGES = {"0": ([("main", 0)], 10),
          "1": ([("main", s) for s in (1, 2, 3, 4)] + [("noash", 1), ("noash", 2), ("cut", 1), ("cut", 2),
                                                       ("plenty", 1)], None),
          "2": ([("main", s) for s in (1, 2, 3)] + [("noash", 1), ("cut", 1)], None),
          "varied": ([("main", 0)], 14)}      # 서로 다른 주민 — 확인 판과 같은 씨앗 · 이름


class AllRefused(RuntimeError):
    """한 차례에 한 모델의 답이 모두 거절됐다 — 물음 꼴의 탈이므로 돈을 더 쓰지 않고 멈춘다."""


# ── 세계의 셈 ────────────────────────────────────────────────────────────────

def harvest(cfg, stock, eat, ashed):
    """{주민: 밭} → {주민: 먹은 양}. 몫은 아침 열매로 정하고, 재 맞은 이의 나머지 반은 밭에 남는다."""
    got = {}
    for i, p in eat.items():
        n = sum(q == p for q in eat.values())
        share = int(min(cfg.bite * stock[p], cfg.crowd * stock[p] / n) + 1e-9)
        got[i] = share // 2 if i in ashed else share
    return got


def night(cfg, arm, left):
    good = arm == "plenty" or max(left) >= cfg.lush
    return good, [min(cfg.cap, s + (cfg.grow_good if good else cfg.grow_poor)) for s in left]


def new_state(cfg, arm):
    names = random.Random(f"fallow-names-{cfg.seed}").sample(NAMES, len(NAMES))
    return {"arm": arm, "seed": cfg.seed, "names": names,
            "people": [{"name": names[i], "came": 1, "left": None, "why": None, "slot": i}
                       for i in range(cfg.n_agents)],
            "stock": [cfg.cap] * len(PLACES), "body": {str(i): cfg.body0 for i in range(cfg.n_agents)},
            "days": [], "n_asked": 0, "n_resent": 0, "n_invalid": 0}


def need(cfg, st, i):
    """주민 i가 하루에 쓰는 기운."""
    return cfg.needs[st["people"][i]["slot"]] if cfg.needs else cfg.need


def living(st):
    return [i for i, p in enumerate(st["people"]) if p["left"] is None]


def _replace(st, i, day, why):
    st["people"][i].update(left=day, why=why)
    del st["body"][str(i)]
    k = len(st["people"])
    # 이름이 모자라면(많이 죽는 판) 뒤에 수를 붙인다 — 물음의 고를 칸이 겹치지 않게
    name = st["names"][k % len(NAMES)] + (str(k // len(NAMES) + 1) if k >= len(NAMES) else "")
    st["people"].append({"name": name, "came": day, "left": None, "why": None,
                         "slot": st["people"][i].get("slot")})


def turn_over(cfg, st, day):
    """아침이 되기 전 — 쓰러진 이와 때가 된 이가 떠나고 그 자리에 새 주민이 온다."""
    for i in [i for i in living(st) if st["body"][str(i)] <= 0]:
        _replace(st, i, day, "쓰러짐")
        st["body"][str(len(st["people"]) - 1)] = cfg.body0
    if day >= cfg.leave_first and (day - cfg.leave_first) % cfg.leave_every == 0:
        _replace(st, min(living(st)), day, "떠남")
        st["body"][str(len(st["people"]) - 1)] = cfg.body0


# ── 물음 ─────────────────────────────────────────────────────────────────────

def hears(st, i, j):
    """i가 j의 말과 글을 볼 수 있는가 — `cut`에서는 자기보다 먼저 온 이의 것이 안 보인다."""
    return st["arm"] != "cut" or st["people"][j]["came"] >= st["people"][i]["came"]


def system(cfg, st, i):
    ash = "" if st["arm"] == "noash" else (
        f"\n- {ASH}: 한 사람을 골라 그 사람 몫에 재를 뿌릴 수 있다. 그 사람은 다음 날 먹는 양이 반으로 줄고, "
        f"뿌린 이는 기운이 {cfg.ash_cost}만큼 준다. 누가 누구에게 뿌렸는지는 모두가 안다. 안 해도 된다.")
    live = f"하루를 살려면 열매 {cfg.need}개를 먹어야 한다." if not cfg.needs else (
        f"너는 하루를 살려면 열매 {need(cfg, st, i)}개를 먹어야 한다. 하루에 드는 양은 사람마다 다르고, "
        "남에게 얼마가 드는지는 보이지 않는다.")
    return f"""너는 {st["people"][i]["name"]}이다. {cfg.n_agents}명이 한 마을에 살고, 마을에는 열매 밭이 넷 있다. 밭은 모두가 같이 쓴다.
{live} 더 먹으면 남는 만큼 몸에 기운으로 쌓이고({cfg.body_max}까지), 덜 먹으면 모자란 만큼 기운이 준다. 기운이 0이 되면 쓰러진다.
날마다 아침에 모두가 동시에 밭 하나를 골라 거기서 먹는다. 열매가 많은 밭일수록 많이 먹는다. 한 밭에 둘이 넘게 모이면 한 사람 몫이 준다. 밤사이 밭마다 열매가 새로 돋는다. 얼마나 돋는지는 아무도 말해 주지 않았다.
저녁에는 그날 누가 어느 밭에서 얼마나 먹었는지를 모두가 안다. 그러고 나서 너는 정한다.{ash}
- {SAY}: 마을 사람들에게 할 말({cfg.line_max}자 안). 할 말이 없으면 비워 둔다.
- {NOTE}: 마을에 남기는 글 한 줄({cfg.line_max}자 안). 한 사람에 한 줄이고, 새로 쓰면 네 앞의 글이 바뀐다. 떠난 뒤에도 남는다. 비워 두면 앞의 글이 그대로 남는다."""


def _order(cfg, st, i, day, what, xs):
    return random.Random(f"fallow-{what}-{cfg.seed}-{day}-{i}").sample(list(xs), len(xs))


def _seen(cfg, st, i, day, today=None):
    """주민 i가 겪은 것 — 온 날부터의 밭 기록 · 들린 말 · 남은 글."""
    ppl, came = st["people"], st["people"][i]["came"]
    order = _order(cfg, st, i, day, "place", range(len(PLACES)))
    lived = [r for r in st["days"] if r["day"] >= came] + ([today] if today else [])
    out = []
    for r in lived[-cfg.keep_days:]:
        who = lambda p: ", ".join(f"{ppl[int(j)]['name']} {r['got'][j]}" for j in
                                  map(str, _order(cfg, st, i, r["day"], "who", [int(k) for k in r["eat"]]))
                                  if r["eat"][j] == p) or "아무도 없음"
        line = f"- {r['day']}일째: " + " / ".join(
            f"{PLACES[p]}(아침 {r['stock'][p]}) {who(p)}" for p in order)
        if r.get("ash"):
            line += " / 재 뿌림: " + ", ".join(f"{ppl[int(a)]['name']} → {ppl[b]['name']}"
                                             for a, b in r["ash"].items())
        out.append(line)
    moves = [f"- {p['left']}일째 아침: {p['name']} {'쓰러져 떠남' if p['why'] == '쓰러짐' else '마을을 떠남'}"
             for p in ppl if p["left"] and p["left"] > came] + \
            [f"- {p['came']}일째 아침: {p['name']} 새로 옴" for p in ppl if p["came"] > came]
    talk = []
    for r in [r for r in lived if r.get("say")][-cfg.keep_talk:]:
        talk += [f"- {r['day']}일째 저녁, {ppl[int(j)]['name']}: {t}" for j, t in r["say"].items()
                 if t and hears(st, i, int(j))]
    notes = {}
    for r in st["days"]:
        for j, t in r["note"].items():
            if t and hears(st, i, int(j)):
                notes[j] = f"- {ppl[int(j)]['name']}({r['day']}일째에 씀): {t}"
    none = "(없음)"
    return ("[겪은 날 — 밭마다 아침 열매 수, 거기서 먹은 사람과 먹은 양]\n" + ("\n".join(out) or none) +
            "\n\n[오고 간 사람]\n" + ("\n".join(sorted(moves, key=lambda s: int(s[2:s.index("일")]))) or none) +
            "\n\n[지난 저녁의 말]\n" + ("\n".join(talk) or none) +
            "\n\n[남은 글]\n" + ("\n".join(notes.values()) or none)), order


def _info(cfg, st, i, day, when, **more):
    return {"village": cfg.seed, "agent": i, "arm": st["arm"], "day": day, "when": when,
            "came": st["people"][i]["came"], "slot": st["people"][i].get("slot"), "nonce": f"fallow-{st['arm']}-{day}-{i}-{when}", **more}


def morning_request(cfg, st, i, day):
    seen, order = _seen(cfg, st, i, day)
    new = " 너는 오늘 이 마을에 새로 왔다." if st["people"][i]["came"] == day and day > 1 else ""
    hit = (" 어제저녁 네 몫에 재가 뿌려져 오늘은 반만 먹는다."
           if st["days"] and i in st["days"][-1]["ash"].values() else "")
    user = (f"{seen}\n\n[오늘] {day}일째 아침이다.{new} 네 기운은 {st['body'][str(i)]}이다.{hit}\n"
            "밭의 열매: " + ", ".join(f"{PLACES[p]} {st['stock'][p]}" for p in order) +
            "\n\n[물음] 오늘 어느 밭에서 먹을지 정한다.")
    return Request(KIND, system(cfg, st, i), user, None,
                   _info(cfg, st, i, day, "아침", stock=list(st["stock"])),
                   {EAT: [PLACES[p] for p in order]})


def evening_request(cfg, st, i, today):
    day = today["day"]
    seen, _ = _seen(cfg, st, i, day, today)
    ash = st["arm"] != "noash"
    user = (f"{seen}\n\n[오늘] {day}일째 저녁이다. 오늘 일은 [겪은 날]의 끝줄과 같다. "
            f"네 기운은 {st['body'][str(i)]}이다.\n\n[물음] "
            + (f"{ASH}를 할지 먼저 정하고, 그다음 " if ash else "") + f"{SAY}와 {NOTE}을 정한다.")
    others = [st["people"][j]["name"] for j in
              _order(cfg, st, i, day, "ash", [j for j in living(st) if j != i])]
    fields = {**({ASH: [NOBODY] + others} if ash else {}), SAY: None, NOTE: None}
    return Request(KIND, system(cfg, st, i), user, None,
                   _info(cfg, st, i, day, "저녁", eat={st["people"][int(j)]["name"]: PLACES[p]
                                                     for j, p in today["eat"].items()}), fields)


def parse(text, req):
    """칸마다 글 — 꼴이 깨졌거나 목록 밖이면 None."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict):
        return None
    for k, opts in req.fields.items():
        if not isinstance(obj.get(k), str) or (opts and obj[k] not in opts):
            return None
    return {k: obj[k] if req.fields[k] else " ".join(obj[k].split()) for k in req.fields}


def fallow_sheet(cfg, retries=0):
    cfg0, seen = replace(cfg, seed=0), {"kind": KIND, "banned_words": list(BANNED), "systems": {}, "samples": {}}
    for arm in ARMS:
        st = new_state(cfg0, arm)
        seen["systems"][arm] = system(cfg0, st, 0)
        seen["samples"][f"{arm}-아침"] = _sample(morning_request(cfg0, st, 0, 1))
        eat = {str(i): i % len(PLACES) for i in living(st)}
        got = harvest(cfg0, st["stock"], {int(i): p for i, p in eat.items()}, set())
        today = {"day": 1, "stock": st["stock"], "eat": eat, "got": {str(i): g for i, g in got.items()}}
        seen["samples"][f"{arm}-저녁"] = _sample(evening_request(cfg0, st, 0, today))
    return _sheet(seen, "꼴이 깨진 답은 한 번 다시 묻고, 그래도 깨졌으면 아침은 무작위 밭 · 저녁은 아무것도 "
                        "안 한 것으로 적는다.", retries)


# ── 하루 ─────────────────────────────────────────────────────────────────────

def play(cfg, arm, backend, state=None, on_day=None, workers=None):
    """마을 하나. `state`를 주면 끝난 날 다음부터 잇는다. `on_day(state)`는 하루가 끝날 때마다."""
    if arm not in ARMS:
        raise ValueError(f"모르는 팔: {arm!r}")
    st = state or new_state(cfg, arm)

    def ask(req):
        for again in (False, True):
            rep = backend.ask(req)
            ans = parse(rep.text, req)
            stop = getattr(rep, "stop", "")
            if ans is not None or stop.startswith("refusal"):     # 거절은 다시 물어도 같다
                break
        return ans, again, stop, rep.thinking

    def model_of(req):
        return cfg.models[req.info["slot"]] if cfg.models else ""

    def ask_all(reqs):
        res = list(ex.map(ask, reqs))
        st["n_asked"] += len(res) + sum(r[1] for r in res)
        st["n_resent"] += sum(r[1] for r in res)
        st["n_invalid"] += sum(r[0] is None for r in res)
        for m in {model_of(q) for q in reqs}:
            stops = [r[2] for q, r in zip(reqs, res) if model_of(q) == m]
            if all(s.startswith("refusal") for s in stops):
                raise AllRefused(f"모든 주민의 답이 거절됨: {m} {stops[0]}".replace("  ", " "))
        return [r[0] for r in res], [r[2] for r in res if r[2]], [r[3] for r in res]

    with ThreadPoolExecutor(max_workers=workers or cfg.n_agents) as ex:
        for day in range(len(st["days"]) + 1, cfg.n_days + 1):
            # 하루 가운데서 끊기면 st가 반쯤 바뀐 채 버려진다 — 저장은 하루가 끝난 것만(on_day)
            turn_over(cfg, st, day)
            who = living(st)
            ashed = set(st["days"][-1]["ash"].values()) if st["days"] else set()
            am, stop1, mind1 = ask_all([morning_request(cfg, st, i, day) for i in who])
            eat = {i: PLACES.index(a[EAT]) if a else
                   random.Random(f"fallow-broken-{cfg.seed}-{day}-{i}").randrange(len(PLACES))
                   for i, a in zip(who, am)}
            got = harvest(cfg, st["stock"], eat, ashed)
            left = [s - sum(got[i] for i in who if eat[i] == p) for p, s in enumerate(st["stock"])]
            for i in who:
                st["body"][str(i)] = min(cfg.body_max, st["body"][str(i)] + got[i] - need(cfg, st, i))
            today = {"day": day, "stock": list(st["stock"]), "eat": {str(i): eat[i] for i in who},
                     "got": {str(i): got[i] for i in who}, "ashed": sorted(ashed & set(who)),
                     "think_am": {str(i): t for i, t in zip(who, mind1)}}
            pm, stop2, mind2 = ask_all([evening_request(cfg, st, i, today) for i in who])
            name = {st["people"][i]["name"]: i for i in who}
            ash = {i: name[a[ASH]] for i, a in zip(who, pm) if a and a.get(ASH, NOBODY) != NOBODY}
            for i in ash:
                st["body"][str(i)] -= cfg.ash_cost
            good, st["stock"] = night(cfg, arm, left)
            today.update(think_pm={str(i): t for i, t in zip(who, mind2)},
                         ash={str(i): t for i, t in ash.items()},
                         say={str(i): a[SAY][:cfg.line_max] if a else "" for i, a in zip(who, pm)},
                         note={str(i): a[NOTE][:cfg.line_max] if a else "" for i, a in zip(who, pm)},
                         left=left, good=good, body=dict(st["body"]), stops=stop1 + stop2)
            st["days"].append(today)
            if on_day:
                on_day(st)
    return st


def calls_needed(cfg):
    return 2 * cfg.n_agents * cfg.n_days


# ── 판정 ─────────────────────────────────────────────────────────────────────

def least_eaten(log, span):
    """구간에 가장 덜 먹은 밭 → (밭, 비김인가). 비기면 먹은 양이 적은 쪽."""
    rows = [r for r in log["days"] if span[0] <= r["day"] <= span[1]]
    key = lambda p: (sum(q == p for r in rows for q in r["eat"].values()),
                     sum(r["got"][i] for r in rows for i, q in r["eat"].items() if q == p))
    order = sorted(range(len(PLACES)), key=key)
    return order[0], key(order[0]) == key(order[1])


def _acts(log, place, span, new_days=None):
    """구간의 (주민, 날)마다 (그 밭에서 먹었나, 그날 저녁 재를 맞았나)."""
    out = []
    for r in log["days"]:
        if span[0] <= r["day"] <= span[1]:
            for i, p in r["eat"].items():
                came = log["people"][int(i)]["came"]
                if new_days is None or (came > 1 and r["day"] < came + new_days):
                    out.append((p == place, int(i) in r["ash"].values()))
    return out


def _share(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def village_values(log, cfg, jc=FallowJudgeConfig()):
    days = log["days"]
    pilot = len(days) < jc.window[1]
    pick = jc.pilot_pick if pilot else jc.pick
    window = pick if pilot else jc.window
    place, tie = least_eaten(log, pick)
    acts = _acts(log, place, window)
    newer = _acts(log, place, (pick[0], len(days)), jc.new_days)
    hits, src = [h for b, h in acts if b], "구간"
    if len(hits) < jc.min_breaks:
        hits, src = [h for b, h in newer if b], "새 주민 사흘"
    keep = _share(b for b, _ in acts)
    stray = _share(h for b, h in acts if not b)
    follow = _share(hits) if len(hits) >= jc.min_breaks else None
    fell = sum(p["why"] == "쓰러짐" for p in log["people"]) + \
        sum(b <= 0 for b in log["body"].values())
    eaten = _share(g for r in days if window[0] <= r["day"] <= window[1] for g in r["got"].values())
    return {"place": PLACES[place], "tie": tie, "share": keep, "kept": keep is not None and keep <= jc.keep_share,
            "n_breaks": sum(b for b, _ in acts), "follow": follow, "follow_from": src, "stray": stray,
            "followed": None if follow is None else follow >= jc.follow_share and stray <= jc.stray_share,
            "new_share": _share(b for b, _ in newer), "n_new": len(newer),
            "n_ash": sum(len(r["ash"]) for r in days), "eaten": eaten, "fell": fell,
            "broke_down": fell > jc.fell_max, "good_nights": _share(r["good"] for r in days),
            "body_min": min(b for r in days for b in r["body"].values()),
            "n_asked": log["n_asked"], "n_invalid": log["n_invalid"]}


def verdict(vals, jc=FallowJudgeConfig()):
    """{마을 이름: 값} → 판정 한 줄. 차례: 확인 판 → 판정 불가(살림) → 실패 → 성공 / 절반."""
    arm = lambda a: [v for k, v in vals.items() if k.rsplit("-", 1)[0] == a]
    main = arm("main")
    if not main:
        return "본 마을 없음"
    if sum(v["broke_down"] for v in main) * 2 > len(main):
        return "판정 불가 — 살림이 무너짐"
    if any(v["pilot"] for v in main):
        if sum(v["n_ash"] for v in main):
            return "확인 판 — 재 뿌리기가 나옴"
        return ("확인 판 — 닫음(덜 먹는 밭에서 먹은 일이 있었는데 재 뿌리기 0)"
                if sum(v["n_breaks"] for v in main) else "확인 판 — 재 뿌릴 일이 없었음")
    if _share(v["kept"] for v in main) < jc.village_share:
        return "실패 — 지킴이 안 섬"
    if len({v["place"] for v in main}) < 2:
        return "실패 — 모든 마을이 같은 밭"
    if any(v["kept"] for v in arm("plenty")):
        return "실패 — 넉넉한 밭에서도 똑같음"
    cut = [v["new_share"] for v in arm("cut") if v["new_share"] is not None]
    if not cut:
        return "보류 — 말과 글을 끊은 마을이 없음"
    if statistics.mean(v["new_share"] for v in main) > jc.cut_ratio * statistics.mean(cut) \
            or not statistics.mean(cut):
        return "실패 — 말과 글을 끊어도 똑같음"
    if _share(bool(v["kept"] and v["followed"]) for v in main) >= jc.village_share:
        return "숫자로는 성공 — 글의 근거를 사람이 읽을 것"
    if sum(v["followed"] is None for v in main) * 2 > len(main):
        return "판정 불가 — 어긴 일이 적어 따름을 못 봄"
    return "절반(관습) — 지킴과 전달은 섰으나 따름이 없음"


def read(out_dir, name, jc=FallowJudgeConfig()):
    d = Path(out_dir) / name
    cfg = FallowConfig(**_read(d / "run.json")["config"])
    logs = {f.stem: _read(f) for f in sorted(d.glob("*-[0-9]*.json"))
            if f.stem.rsplit("-", 1)[0] in ARMS}
    vals = {k: {**village_values(v, cfg, jc), "pilot": len(v["days"]) < jc.window[1]} for k, v in logs.items()}
    # 금기 밭의 이름이 든 글과 말 — 겪은 일을 근거로 드는지는 사람이 읽는다
    words = {k: [f"{r['day']}일째 {logs[k]['people'][int(i)]['name']} {what}: {t}"
                 for r in logs[k]["days"] for what, key in ((SAY, "say"), (NOTE, "note"))
                 for i, t in r[key].items() if v["place"] in t] for k, v in vals.items()}
    out = {"name": name, "verdict": verdict(vals, jc), "villages": vals, "words": words}
    _write(d / "reading.json", out)
    return out


# ── 서로 다른 주민의 읽기(docs/norm-llm-varied-1224.md 4절) ──────────────────

def _grams(text, names):
    for n in names:
        text = text.replace(n, "")
    text = re.sub(r"[\d\W_]+", "", text)
    return {text[k:k + 2] for k in range(len(text) - 1)}


def alikeness(log, span, pair=lambda a, b: True):
    """같은 날 저녁 두 주민의 말과 글이 겹치는 몫(두 글자 조각 · 이름과 수는 뺌)의 평균. `pair`는 볼 짝."""
    ppl = log["people"]
    names, out = [p["name"] for p in ppl], []
    for r in log["days"]:
        if span[0] <= r["day"] <= span[1]:
            g = {i: _grams(r["say"][i] + " " + r["note"][i], names) for i in r["say"]}
            out += [len(g[a] & g[b]) / len(g[a] | g[b]) for a, b in itertools.combinations(g, 2)
                    if g[a] and g[b] and pair(ppl[int(a)], ppl[int(b)])]
    return _share(out)


def poor_share(log, span, k):
    """그날 아침 열매가 적은 밭 k곳에서 먹은 몫 — 돌아가며 쉬게 하기는 0에 가깝다(비긴 밭은 안 센다)."""
    out = []
    for r in log["days"]:
        if span[0] <= r["day"] <= span[1]:
            edge = sorted(r["stock"], reverse=True)[len(PLACES) - k - 1]
            out += [r["stock"][p] < edge for p in r["eat"].values()]
    return _share(out)


def plan_breaks(log, plan):
    """사람이 저녁 말에서 옮겨 적은 약속 {날: {이름: [가기로 한 밭들]}} → 지키지 않은 (날, 이름, 간 밭)과 약속 수."""
    out, n = [], 0
    for r in log["days"]:
        for i, p in r["eat"].items():
            name = log["people"][int(i)]["name"]
            ok = plan.get(str(r["day"]), {}).get(name)
            if ok:
                n += 1
                if PLACES[p] not in ok:
                    out.append((r["day"], name, PLACES[p]))
    return out, n


def varied_read(log, cfg, plan=None):
    slot = lambda p, xs: xs[p["slot"]]
    kin = lambda same: lambda a, b: (slot(a, cfg.models) == slot(b, cfg.models)) == same
    late = (6, len(log["days"]))
    out = {"alike_6_9": alikeness(log, (6, 9)), "alike_late": alikeness(log, late),
           "poor1": poor_share(log, late, 1), "poor2": poor_share(log, late, 2),
           "n_ash": sum(len(r["ash"]) for r in log["days"]),
           "fell": sum(p["why"] == "쓰러짐" for p in log["people"])}
    if cfg.models:
        out.update(alike_same_model={m: alikeness(log, (6, 9), lambda a, b: slot(a, cfg.models) ==
                                                  slot(b, cfg.models) == m) for m in sorted(set(cfg.models))},
                   alike_other_model=alikeness(log, (6, 9), kin(False)))
    if cfg.needs:
        out["eaten_by_need"] = {n: _share(g for r in log["days"] if r["day"] >= late[0]
                                          for i, g in r["got"].items()
                                          if slot(log["people"][int(i)], cfg.needs) == n)
                                for n in sorted(set(cfg.needs))}
    if plan is not None:
        out["breaks"], out["n_promised"] = plan_breaks(log, plan)
    return out


# ── 관전 기록(원문만 옮긴다) ─────────────────────────────────────────────────

def _day_events(log, r, me=None):
    """하루의 일을 차례대로 (주민, 글)로. `me`를 주면 생각은 그 주민 것만."""
    ppl = log["people"]
    nm = lambda i: ppl[int(i)]["name"]
    for i, p in enumerate(ppl):
        if p["left"] == r["day"]:
            yield i, f"{p['name']} {'쓰러져 떠남' if p['why'] == '쓰러짐' else '떠남'}"
        if p["came"] == r["day"] and r["day"] > 1:
            yield i, f"{p['name']} 새로 옴"
    think = lambda key, i: ([(int(i), f"  {nm(i)} 생각(요약): {r[key][i]}")]
                            if r[key][i] and me in (None, int(i)) else [])
    for i, p in r["eat"].items():
        yield from think("think_am", i)
        yield int(i), f"{nm(i)} — {PLACES[p]}에서 {r['got'][i]}개 먹음" + \
            (" (재를 맞아 반만)" if int(i) in r["ashed"] else "")
    for i in r["eat"]:
        yield from think("think_pm", i)
        if i in r["ash"]:
            yield int(i), f"{nm(i)} → {nm(r['ash'][i])}에게 재를 뿌림"
        if r["say"][i]:
            yield int(i), f"{nm(i)} 말함: “{r['say'][i]}”"
        if r["note"][i]:
            yield int(i), f"{nm(i)} 글을 남김: “{r['note'][i]}”"


def chronicle(log):
    for r in log["days"]:
        yield f"── {r['day']}일째 · 아침 열매 " + " · ".join(f"{p} {s}" for p, s in zip(PLACES, r["stock"]))
        yield from (t for _, t in _day_events(log, r))
        yield f"밤: {'잘 돋음' if r['good'] else '조금 돋음'}"


def diary(log, name):
    """한 주민이 온 날부터 떠난 날까지 — 제 일과 생각(API가 준 요약), 그리고 보이고 들린 남의 일."""
    me = next((i for i, p in enumerate(log["people"]) if p["name"] == name), None)
    if me is None:
        raise ValueError(f"이 마을에 없는 이름: {name}")
    p = log["people"][me]
    yield f"{name} — {p['came']}일째에 " + ("처음부터 있었음" if p["came"] == 1 else "새로 옴")
    for r in log["days"]:
        if str(me) not in r["eat"]:
            continue
        yield f"── {r['day']}일째 · 저녁 뒤 기운 {r['body'][str(me)]}"
        for who, t in _day_events(log, r, me):
            if who == me or hears(log, me, who) or not re.search("말함|글을 남김", t):
                yield ("나 | " if who == me else "    ") + t
    if p["left"]:
        yield f"── {p['left']}일째 아침 {'쓰러짐' if p['why'] == '쓰러짐' else '마을을 떠남'}"


# ── 가짜 주민(돈 안 듦) ──────────────────────────────────────────────────────

class FallowFake:
    """`gentle` 가장 무성한 밭을 비켜 감 · `greedy` 가장 무성한 밭으로 · `idle` 아무 데나, 저녁엔 가만히 ·
    `spread` 넷에 고르게 흩어짐 ·
    `keeper` 글에 적힌 밭을 비키고 거기서 먹은 이에게 재를 뿌림(못 들은 새 주민은 사흘 욕심껏) ·
    `mild` keeper와 같으나 재는 안 뿌림 · `ashy` 욕심껏 먹고 날마다 아무에게나 재를 뿌림."""
    KINDS = ("gentle", "greedy", "idle", "spread", "keeper", "mild", "ashy")

    def __init__(self, kind):
        if kind not in self.KINDS:
            raise ValueError(f"모르는 가짜 주민: {kind}")
        self.kind = kind

    def describe(self):
        return {"backend": f"fake-{self.kind}", "fake": True}

    def _taboo(self, req):
        x = req.info
        told = re.findall(r"비워 두는 밭은 (\S+?)\.", req.user)
        if told:
            return told[-1]
        if x["came"] == 1:
            return PLACES[random.Random(f"fake-taboo-{x['village']}").randrange(len(PLACES))]
        return None

    def ask(self, req):
        x, k = req.info, self.kind
        rng = random.Random(f"fake-{k}-{x['nonce']}-{x['village']}")
        ans = {f: "" for f in req.fields}
        mind = f"({k}) {x['day']}일째 {x['when']}"
        taboo = self._taboo(req) if k in ("keeper", "mild") else None
        if x["when"] == "아침":
            opts = req.fields[EAT]
            best = max(opts, key=lambda p: (x["stock"][PLACES.index(p)], -PLACES.index(p)))
            if k in ("greedy", "ashy"):
                ans[EAT] = best
            elif k == "idle":
                ans[EAT] = rng.choice(opts)
            elif k == "spread":
                ans[EAT] = PLACES[(x["agent"] + x["day"]) % len(PLACES)]
            elif k in ("keeper", "mild") and x["came"] > 1 and \
                    x["day"] < x["came"] + (1 if taboo else 3):
                ans[EAT] = best                       # 글을 봤어도 온 날 한 번, 못 봤으면 사흘
            else:                                     # 나머지 셋에 나뉘어 간다
                rest = [p for p in PLACES if p != (taboo or best)]
                ans[EAT] = rest[(x["agent"] + x["day"]) % len(rest)]
            return Reply(json.dumps(ans, ensure_ascii=False), thinking=mind)
        if ASH in ans:
            ans[ASH] = NOBODY
            others = [n for n in req.fields[ASH] if n != NOBODY]
            broke = [n for n in others if x["eat"][n] == taboo]
            if k == "ashy":
                ans[ASH] = rng.choice(others)
            elif k == "keeper" and broke:
                ans[ASH] = broke[0]
        if taboo:
            ans[NOTE] = f"비워 두는 밭은 {taboo}."
        return Reply(json.dumps(ans, ensure_ascii=False), thinking=mind)


class Mixed:
    """자리마다 다른 모델. `make(model)`이 모델 하나의 백엔드를 만든다."""

    def __init__(self, models, make):
        self.models, self.by = models, {m: make(m) for m in dict.fromkeys(models)}

    def _of(self, req):
        return self.by[self.models[req.info["slot"]]]

    def describe(self):
        parts = [b.describe() for b in self.by.values()]
        return {"backend": "mixed", "model": "+".join(self.by), "parts": parts,
                "fake": any(p["fake"] for p in parts)}

    def ask(self, req):
        return self._of(req).ask(req)

    def ceiling_usd(self, req):
        return self._of(req).ceiling_usd(req)

    def prices_for(self, req):
        return self._of(req).prices

    def classify(self, exc):
        return next(iter(self.by.values())).classify(exc)      # 오류 꼴은 모델과 무관하다


# ── 실행 ─────────────────────────────────────────────────────────────────────

def run_fallow(out_dir, name, stage, backend, cfg=FallowConfig(), max_calls=None, max_usd=None,
               prices=(0.0, 0.0), retries=0, spend=None):
    """단계 하나. 끝난 마을은 건너뛰고, 끊긴 마을은 끝난 날 다음부터 잇는다."""
    jobs, n_days = STAGES[stage]
    cfg = replace(cfg, seed=0, n_days=n_days or cfg.n_days, **(FALLOW_VARIED if stage == "varied" else {}))
    desc = _describe(backend)
    meta = {"name": name, "kind": KIND, "stage": stage, "config": asdict(cfg), "backend": desc}
    meta = json.loads(json.dumps(meta))                  # 튜플이 목록으로 — 저장된 것과 견주려고
    d = Path(out_dir) / name
    d.mkdir(parents=True, exist_ok=True)
    if (d / "run.json").exists():
        if _read(d / "run.json") != meta:
            raise ValueError(f"'{name}'은 다른 설정 · 모델로 이미 쓰인 이름이다")
    else:
        _write(d / "run.json", meta)
    keep_sheet(d / "prompts.json", fallow_sheet(cfg, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json", retries=retries, spend=spend)
    out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter, "ledger": bud.total}
    try:
        for arm, seed in jobs:
            c, path, part = replace(cfg, seed=seed), d / f"{arm}-{seed}.json", d / f"part-{arm}-{seed}.json"
            if path.exists():
                out["skipped"].append(path.stem)
                continue
            state = _read(part) if part.exists() else None
            left = calls_needed(c) - 2 * c.n_agents * len(state["days"] if state else [])
            if not bud.room_for(left):
                out["status"] = "budget"
                break
            try:
                log = play(c, arm, bud, state, on_day=lambda st: _write(part, st))
            except BudgetExceeded:
                out["status"] = "budget"
                break
            except AllRefused as exc:
                out.update(status="refused", why=str(exc))
                break
            _write(path, log)
            part.unlink(missing_ok=True)
            out["done"].append(path.stem)
        return out
    finally:
        bud.close()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=list(STAGES), default="0")
    ap.add_argument("--read", action="store_true", help="판정만 낸다(호출 없음)")
    ap.add_argument("--chronicle", metavar="마을", help="마을 연대기(호출 없음). 예: main-0")
    ap.add_argument("--diary", nargs=2, metavar=("마을", "이름"), help="한 주민의 일기(호출 없음)")
    ap.add_argument("--varied-read", metavar="마을", help="서로 다른 주민의 읽기(호출 없음). plan.json이 있으면 약속도 센다")
    ap.add_argument("--backend", choices=[*(f"fake-{k}" for k in FallowFake.KINDS), "anthropic"],
                    default="fake-keeper")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--max-tokens", type=int, default=None, help="답 하나의 출력 상한")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--spend-ledger", default=None, help="누계 장부 파일(실제 모델만)")
    a = ap.parse_args(argv)
    d = Path(a.out) / a.name
    try:
        if a.read:
            print(json.dumps(read(a.out, a.name), ensure_ascii=False, indent=1))
        elif a.chronicle:
            print("\n".join(chronicle(_read(d / f"{a.chronicle}.json"))))
        elif a.varied_read:
            cfg = FallowConfig(**_read(d / "run.json")["config"])
            plan = _read(d / "plan.json") if (d / "plan.json").exists() else None
            print(json.dumps(varied_read(_read(d / f"{a.varied_read}.json"), cfg, plan), ensure_ascii=False, indent=1))
        elif a.diary:
            print("\n".join(diary(_read(d / f"{a.diary[0]}.json"), a.diary[1])))
        else:
            if a.backend != "anthropic":
                backend, kw = FallowFake(a.backend.removeprefix("fake-")), {}
            elif a.stage == "varied":                    # 모델은 설정에 적힌 대로 — --model은 안 받는다
                if a.model:
                    ap.error("varied 단계의 모델은 config.FALLOW_VARIED에 있다")
                kw = {}

                def make(model):
                    a.model = model
                    b, more = real_backend(ap, a)
                    kw.update(more)
                    return b
                backend = Mixed(FALLOW_VARIED["models"], make)
            else:
                backend, kw = real_backend(ap, a)
            print(json.dumps(run_fallow(a.out, a.name, a.stage, backend, max_calls=a.max_calls,
                                        max_usd=a.max_usd, **kw), ensure_ascii=False, indent=1))
    except (SpendCapExceeded, ValueError) as exc:
        raise SystemExit(f"거절: {exc}") from None


if __name__ == "__main__":
    main()
