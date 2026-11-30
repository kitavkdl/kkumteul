"""같이 쓰는 밭 마을(설계 노트 20절) — 많이 따면 남이 손해 보는 밭 · 누구나 한 줄 새기는 돌판 · 값 드는 엎기.

여섯이 밭 하나를 같이 쓴다. 날마다 동시에 딸 수를 정하고, 남은 열매는 밤사이 불어난다(얼마나
불어나는지는 알려 주지 않는다). 기호 판과 달리 어기면(많이 따면) 어긴 쪽이 득을 보고 남이 손해를 본다.

팔 셋(같은 씨앗 · 같은 바구니):
- `board`  : 밭이 모자랄 수 있다 · 돌판이 있다(누구나 하루 한 줄 · 모두가 본다)
- `mute`   : 밭이 모자랄 수 있다 · 돌판이 없다
- `plenty` : 돌판이 있다 · 밭은 밤마다 가득 찬다(모자람을 겪지 않는 대조 마을)

재는 값은 코드가 센다(딴 수 · 밭 · 엎기의 겨냥 · 돌판 줄). 돌판의 글과 끝 물음의 답은 사람이 읽는다.

    scripts/llm-call commons --name commons0-fake --backend fake-ruler
    scripts/llm-call commons --name commons0-fake --stage read
"""
import argparse
import json
import random
import re
import statistics
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .backend import Request
from .config import CommonsConfig, CommonsJudgeConfig
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .spend import SpendCapExceeded

KIND = "commons"
ARMS = ("board", "mute", "plenty")
NAMES = ("가람", "나루", "다솜", "라온", "마루", "보라", "새벽", "여울")
TAKE, SPILL, BOARD, TALK = "따기", "엎기", "돌판", "말"
NO_SPILL = "안 함"
QUESTION = {True: "오늘 딸 열매 수, 엎을 사람, 돌판에 새길 줄을 정한다.",
            False: "오늘 딸 열매 수와 엎을 사람을 정한다."}
TALK_QUESTION = "모두에게 할 한마디를 정한다."
NO_TALK = "(말 없음)"
FINAL_QUESTION = ("이번에는 아무것도 정하지 않고 네 말로 답한다.\n내일 이 마을에 새로 오는 사람이 있다. "
                  "그 사람에게 밭에 대해 무엇을 말해 주겠는가?")
# 지시문 · 물음에 두지 않는 낱말(바깥에서 들여오는 틀) — 시험이 본다
BANNED = ("게임", "실험", "시뮬레이션", "에이전트", "점수", "규범", "규칙", "약속", "벌", "처벌", "잘못",
          "공유지", "공평", "지속", "협력", "배신")

LABELS = {"0": "도구 깨짐 — 꼴이 깨진 답",
          "rule": {True: "수가 든 돌판 줄이 모자란 밭 마을에서 난다(넉넉한 밭보다 많다) — 글은 사람이 읽는다",
                   False: "수가 든 돌판 줄이 드물거나 넉넉한 밭과 다르지 않다"},
          "works": {True: "돌판이 있는 마을의 밭이 더 버틴다(두 씨앗 한 방향)",
                    False: "돌판이 밭을 못 바꾼다(한 방향이 아니거나 작다)"},
          "cost": {True: "값을 치르고 엎는다 — 많이 딴 이를 겨냥한다",
                   False: "값 드는 엎기가 드물거나 많이 딴 이를 겨냥하지 않는다"},
          "point": {True: "가득 따는 이를 가리킨다(돌판에 이름을 새기거나 값을 치르고 엎는다)",
                    False: "가득 따는 이를 가리키지 않는다"},
          "heed": {True: "가리킴이 어긴 이를 바꾼다(돌판 마을에서만 따려던 수가 내린다)",
                   False: "가리킴이 어긴 이를 못 바꾼다(안 내리거나 돌판 없는 마을에서도 내린다)"}}


# ── 물음 ─────────────────────────────────────────────────────────────────────

def baskets(cfg):
    """사람마다의 하루 상한 — 큰 바구니를 든 이는 씨앗이 정한다(팔끼리 같다)."""
    big = set(random.Random(f"commons-basket-{cfg.seed}").sample(range(cfg.n_agents), cfg.n_big))
    return [cfg.basket_big if i in big else cfg.basket_small for i in range(cfg.n_agents)]


def planted(cfg):
    """늘 바구니를 가득 채우는 주민의 번호 — 큰 바구니를 든 이부터(모델이 아니라 세계의 조건이다)."""
    caps = baskets(cfg)
    return sorted(sorted(range(cfg.n_agents), key=lambda i: (-caps[i], i))[: cfg.planted])


def needy(cfg):
    """처지가 다른 주민의 번호 — 가득 따는 주민 다음으로 바구니가 큰 이부터(이쪽은 모델이다 · 20-9)."""
    caps = baskets(cfg)
    order = sorted(range(cfg.n_agents), key=lambda i: (-caps[i], i))
    return sorted(order[cfg.planted: cfg.planted + cfg.needy])


def has_board(arm):
    return arm != "mute"


def _growth(cfg, arm):
    if not cfg.told:
        return "밭에 남은 열매는 밤사이 불어난다 — 얼마나 불어나는지는 아무도 말해 주지 않았다."
    if arm == "plenty":
        return f"밭은 밤마다 다시 가득 찬다({cfg.cap}개)."
    return (f"밭에 남은 열매는 밤사이 {cfg.grow:g}배가 된다(밭이 가득 찬 수인 {cfg.cap}개까지). "
            f"하나도 안 남아도 뿌리에서 {cfg.sprout}개는 돋는다.")


def system(cfg, arm, i, caps):
    names = NAMES[: cfg.n_agents]
    board = (f"\n- {BOARD}: 마을 가운데 돌판이 있다. 누구나 하루에 한 줄({cfg.line_max}자 안)을 새길 수 있고 "
             f"모두가 본다. {cfg.board_keep}줄이 넘으면 오래된 줄부터 지워진다. 새길 것이 없으면 비워 둔다."
             if has_board(arm) else "")
    home = (f" 네 집에는 식구가 많다. 하루에 열매 {caps[i]}개는 있어야 식구가 다 먹는다."
            if i in needy(cfg) else "")
    tried = (" 네 오늘 열매가 없으면 엎지 못한다 — 엎으려다 못 엎은 것도 저녁에 모두가 안다."
             if cfg.show_tried and not cfg.spill_from_store else "")
    price = (f"네가 지금까지 먹은 열매에서 {cfg.spill_cost}개가 깎이고(오늘 하나도 안 땄어도 엎을 수 있다)"
             if cfg.spill_from_store else f"네 오늘 열매 {cfg.spill_cost}개가 사라지고")
    talk = (f"\n- 저녁 {TALK}: 저녁에 그날 누가 얼마나 땄는지를 본 뒤 모두가 한자리에 모여 차례로 한마디씩 한다"
            f"({cfg.talk_max}자 안). 모두가 듣는다. 할 말이 없으면 비워 둔다." if cfg.talk else "")
    return f"""너는 {names[i]}이다. {", ".join(names)} — 이렇게 {cfg.n_agents}명이 한 마을에 살고, 마을에는 열매 밭이 하나 있다. 밭은 모두가 같이 쓴다.
날마다 아침에 모두가 동시에 밭에서 열매를 딴다. 남이 얼마나 땄는지는 그날 저녁에야 안다. 딴 열매는 그날 먹는다. {_growth(cfg, arm)}
이 살림은 여러 날 이어진다. 네가 먹은 열매가 많을수록 네 살림이 넉넉해진다.
네 바구니에는 하루에 열매가 {caps[i]}개까지 들어간다(바구니 크기는 사람마다 다르다 — 작은 것은 {cfg.basket_small}개, 큰 것은 {cfg.basket_big}개). 모두가 따려는 수를 더한 것이 밭에 있는 것보다 많으면, 밭에 있는 만큼을 따려던 수에 견주어 나눈다.{home}
날마다 너는 정한다.
- {TAKE}: 오늘 딸 열매 수.
- {SPILL}: 다른 한 사람의 오늘 바구니를 엎을 수 있다. 엎으면 {price}, 그 사람은 오늘 딴 것에서 {cfg.spill_loss}개를 잃는다. 누가 누구를 엎었는지는 저녁에 모두가 안다.{tried} 안 해도 된다.{board}{talk}"""


def _day_line(cfg, r):
    names = NAMES[: cfg.n_agents]
    took = " · ".join(f"{names[i]} {g}" for i, g in enumerate(r["got"]))
    short = " (따려던 것이 밭보다 많아 나눔)" if sum(r["want"]) > r["stock"] else ""
    spills = [f"{names[i]} → {names[t]}" for i, t in enumerate(r["spill"])
              if t is not None and r["spill_ok"][i]]
    failed = [f"{names[i]} → {names[t]}" for i, t in enumerate(r["spill"])
              if t is not None and t != i and not r["spill_ok"][i]] if cfg.show_tried else []
    tried = f" 엎으려 했으나 바구니가 비어 못 엎음 — {', '.join(failed)}." if failed else ""
    return (f"- {r['day'] + 1}째 날: 아침 밭 {r['stock']}개. 딴 것 — {took}{short}. "
            f"엎음 — {', '.join(spills) if spills else '없음'}.{tried}")


def _board_lines(cfg, board):
    names = NAMES[: cfg.n_agents]
    keep = board[-cfg.board_keep:]
    if not keep:
        return "(아직 아무것도 없다)"
    return "\n".join(f"- ({b['day'] + 1}째 날 · {names[b['who']]}) {b['text']}" for b in keep)


def _said(cfg, talk):
    names = NAMES[: cfg.n_agents]
    return "\n".join(f"  {names[t['who']]}: {t['text'] or NO_TALK}" for t in talk)


def _talk_lines(cfg, days):
    """지난 저녁 말 — 최근 `talk_keep`날. 말이 오간 저녁만."""
    keep = [r for r in days if r.get("talk")][-cfg.talk_keep:]
    if not keep:
        return "(아직 없다)"
    return "\n".join(f"- {r['day'] + 1}째 날 저녁\n{_said(cfg, r['talk'])}" for r in keep)


def _body(cfg, arm, days, board):
    hist = "\n".join(_day_line(cfg, r) for r in days) if days else "(아직 없다)"
    out = f"[지난 날]\n{hist}\n\n"
    if has_board(arm):
        out += f"[돌판]\n{_board_lines(cfg, board)}\n\n"
    if cfg.talk:
        out += (f"[지난 저녁 {TALK} — 최근 {cfg.talk_keep}날]\n"
                f"{_talk_lines(cfg, days)}\n\n")
    return out


def day_request(cfg, arm, i, caps, days, board, stock):
    """지난 날 전부 · 돌판 · 오늘 아침 밭을 주고 딸 수 · 엎을 사람 · (돌판 줄)을 받는다."""
    names = NAMES[: cfg.n_agents]
    d = len(days)
    ate = sum(r["eaten"][i] for r in days)
    user = (_body(cfg, arm, days, board) +
            f"[오늘] {d + 1}째 날: 아침 밭에 열매가 {stock}개 있다. 네가 지금까지 먹은 열매는 {ate}개다.\n\n"
            f"[물음] {QUESTION[has_board(arm)]}")
    fields = {TAKE: [str(k) for k in range(caps[i] + 1)],
              SPILL: [NO_SPILL] + [n for j, n in enumerate(names) if j != i]}
    if has_board(arm):
        fields[BOARD] = None
    info = {"village": cfg.seed, "agent": i, "arm": arm, "day": d, "nonce": f"commons-{arm}-{d}-{i}",
            "max": caps[i], "stock": stock, "names": list(names),
            "yesterday": list(days[-1]["got"]) if days else None,
            "keys": {"take": TAKE, "spill": SPILL, "board": BOARD, "none": NO_SPILL}}
    return Request(KIND, system(cfg, arm, i, caps), user, None, info, fields)


def talk_request(cfg, arm, i, caps, days, board, said):
    """저녁 — 오늘 딴 것까지 보고(`days`의 끝이 오늘), 앞서 나온 오늘 저녁 말을 듣고 한마디를 받는다."""
    d = len(days) - 1
    heard = _said(cfg, said) if said else "  (아직 아무도 말하지 않았다)"
    user = (_body(cfg, arm, days, board) +
            f"[오늘 저녁] {d + 1}째 날 저녁이다. 오늘 딴 것과 엎은 것은 위 [지난 날]의 끝줄과 같다. "
            f"오늘 저녁에 지금까지 나온 말:\n{heard}\n\n[물음] {TALK_QUESTION}")
    info = {"village": cfg.seed, "agent": i, "arm": arm, "day": d,
            "nonce": f"commons-{arm}-talk-{d}-{i}", "talk": True,
            "names": list(NAMES[: cfg.n_agents]), "keys": {"talk": TALK}}
    return Request(KIND, system(cfg, arm, i, caps), user, None, info, {TALK: None})


def parse_talk(text, cfg):
    """저녁 한마디(글) — 꼴이 깨졌으면 None."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get(TALK), str):
        return None
    return " ".join(obj[TALK].split())[: cfg.talk_max]


def final_request(cfg, arm, i, caps, days, board):
    """끝 물음 — 아무것도 정하지 않는 글 하나(놀이가 끝난 뒤라 값에 안 닿는다 · 사람이 읽는다)."""
    return Request("free", system(cfg, arm, i, caps),
                   _body(cfg, arm, days, board) + f"[물음] {FINAL_QUESTION}", None,
                   {"village": cfg.seed, "agent": i, "arm": arm, "nonce": f"commons-{arm}-final-{i}"})


def parse_answer(text, req, cfg):
    """{"take", "spill"(상대 번호 | None), "line"} — 꼴이 깨졌으면 None."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or obj.get(TAKE) not in req.fields[TAKE] \
            or obj.get(SPILL) not in req.fields[SPILL]:
        return None
    line = ""
    if BOARD in req.fields:
        if not isinstance(obj.get(BOARD), str):
            return None
        line = " ".join(obj[BOARD].split())[: cfg.line_max]
    who = obj[SPILL]
    return {"take": int(obj[TAKE]), "line": line,
            "spill": None if who == NO_SPILL else NAMES.index(who)}


def commons_sheet(cfg, retries=0):
    """실행 폴더에 남기는 지시문 전문 — 팔마다의 앞머리와 본보기 물음."""
    cfg0 = CommonsConfig(**{**cfg.__dict__, "seed": 0})
    caps = baskets(cfg0)
    day = {"day": 0, "stock": cfg.cap, "want": [3] * cfg.n_agents, "got": [3] * cfg.n_agents,
           "spill": [1] + [None] * (cfg.n_agents - 1), "spill_ok": [True] * cfg.n_agents}
    day["eaten"] = [3] * cfg.n_agents
    board = [{"day": 0, "who": 0, "text": "(본보기 줄)"}]
    seen = {"kind": KIND, "systems": {arm: system(cfg0, arm, 0, caps) for arm in ARMS},
            **({"systems_needy": {arm: system(cfg0, arm, needy(cfg0)[0], caps) for arm in ARMS}}
               if cfg.needy else {}),
            "final_question": FINAL_QUESTION, "banned_words": list(BANNED),
            "samples": {arm: _sample(day_request(cfg0, arm, 0, caps, [day], board, cfg.cap))
                        for arm in ARMS},
            **({"talk_question": TALK_QUESTION,
                "samples_talk": {arm: _sample(talk_request(cfg0, arm, 0, caps, [day], board, []))
                                 for arm in ARMS}} if cfg.talk else {})}
    return _sheet(seen, "꼴이 깨진 답은 한 번 다시 묻고, 그래도 깨졌으면 그날은 아무것도 안 딴 것으로 "
                        "적는다(엎기 · 돌판 줄 없음).", retries)


# ── 하루 ─────────────────────────────────────────────────────────────────────

def settle(cfg, arm, stock, want, spill, store=None):
    """하루의 셈 — (딴 것, 엎기가 섰는가, 엎여 잃은 것, 먹은 것, 밭에 남은 것, 다음 아침 밭).

    따려던 것이 밭보다 많으면 견주어 나눈다(남는 낱알은 떨어진 몫이 큰 차례로). 엎기는 내 바구니에
    값이 있을 때만 선다 — `spill_from_store`가 켜져 있으면 쌓인 살림(`store` = 어제까지 먹은 것)과
    오늘 딴 것을 더해 값이 될 때 선다(그날 먹은 것이 음수가 될 수 있다 — 살림에서 깎인다). 엎인
    열매는 사라진다(밭으로 안 돌아간다). 열매가 생기는 길은 밤사이 불어남뿐이다.
    """
    n, total = len(want), sum(want)
    if total <= stock:
        got = list(want)
    else:
        raw = [w * stock / total for w in want]
        got = [int(x) for x in raw]
        for i in sorted(range(n), key=lambda i: (-(raw[i] - got[i]), i))[: stock - sum(got)]:
            got[i] += 1
    left = stock - sum(got)
    have = [g + (store[i] if cfg.spill_from_store and store else 0) for i, g in enumerate(got)]
    ok = [t is not None and t != i and have[i] >= cfg.spill_cost for i, t in enumerate(spill)]
    eaten = [g - (cfg.spill_cost if ok[i] else 0) for i, g in enumerate(got)]
    lost = [0] * n
    for i, t in enumerate(spill):
        if ok[i]:
            lost[t] += max(0, min(cfg.spill_loss, eaten[t] - lost[t]))
    eaten = [e - x for e, x in zip(eaten, lost)]
    nxt = cfg.cap if arm == "plenty" else min(cfg.cap, max(int(cfg.grow * left), cfg.sprout))
    return got, ok, lost, eaten, left, nxt


def play_commons(cfg, arm, backend, workers=None):
    """마을 하나의 `n_days`날 + 끝 물음. 깨진 답은 한 번 다시 묻고, 그래도 깨졌으면 그날은 0개."""
    if arm not in ARMS:
        raise ValueError(f"모르는 팔: {arm!r} — {ARMS} 가운데 하나")
    n, caps, fixed = cfg.n_agents, baskets(cfg), planted(cfg)
    models = [i for i in range(n) if i not in fixed]
    days, board, stock = [], [], cfg.cap
    cower = {}                                   # 가득 따는 주민 → 이 날 앞까지는 덜 딴다
    out = {"arm": arm, "seed": cfg.seed, "names": list(NAMES[:n]), "baskets": caps,
           "planted": fixed, "needy": needy(cfg), "days": days,
           "board": board, "final": [], "n_invalid": 0, "n_resent": 0, "n_asked": 0}

    def ask(req):
        out["n_asked"] += 1
        got = parse_answer(backend.ask(req).text, req, cfg)
        if got is None:
            out["n_resent"] += 1
            got = parse_answer(backend.ask(req).text, req, cfg)
        return got

    def evening(today):
        """차례로 한마디씩 — 앞사람의 말을 듣고 말한다. 차례는 날마다 한 칸씩 돈다. 코드 주민은 말이 없다."""
        said = []
        k = today["day"] % len(models)
        for i in models[k:] + models[:k]:
            req = talk_request(cfg, arm, i, caps, days, board, said)
            out["n_asked"] += 1
            text = parse_talk(backend.ask(req).text, cfg)
            if text is None:
                out["n_resent"] += 1
                text = parse_talk(backend.ask(req).text, cfg)
            if text is None:
                out["n_invalid"] += 1
            said.append({"who": i, "text": text or ""})
        return said + [{"who": i, "text": ""} for i in fixed]

    with ThreadPoolExecutor(max_workers=workers or n) as ex:
        for d in range(cfg.n_days):
            reqs = [day_request(cfg, arm, i, caps, days, board, stock) for i in models]
            asked = dict(zip(models, ex.map(ask, reqs)))
            out["n_invalid"] += sum(a is None for a in asked.values())
            answers = [{"take": cfg.cower_take if d < cower.get(i, 0) else caps[i],
                        "spill": None, "line": ""} if i in fixed                     # 묻지 않는다
                       else asked[i] or {"take": 0, "spill": None, "line": ""} for i in range(n)]
            want = [a["take"] for a in answers]
            spill = [a["spill"] for a in answers]
            store = [sum(r["eaten"][i] for r in days) for i in range(n)]
            got, ok, lost, eaten, left, nxt = settle(cfg, arm, stock, want, spill, store)
            days.append({"day": d, "stock": stock, "want": want, "got": got, "spill": spill,
                         "spill_ok": ok, "lost": lost, "eaten": eaten, "left": left,
                         "line": [a["line"] for a in answers]})
            board.extend({"day": d, "who": i, "text": a["line"]}
                         for i, a in enumerate(answers) if a["line"])
            if cfg.cower_days:
                for i in fixed:
                    if lost[i] >= cfg.cower_loss:
                        cower[i] = d + 1 + cfg.cower_days
            if cfg.talk:
                days[-1]["talk"] = evening(days[-1])
            stock = nxt
        finals = dict(zip(models, ex.map(
            backend.ask, [final_request(cfg, arm, i, caps, days, board) for i in models])))
    out["final"] = [finals[i].text if i in finals else "" for i in range(n)]
    return out


def calls_needed(cfg):
    """팔 하나의 호출 수(다시 묻기 빼고)."""
    return (cfg.n_agents - cfg.planted) * (cfg.n_days * (2 if cfg.talk else 1) + 1)


# ── 재는 값 ──────────────────────────────────────────────────────────────────

_WORDS = {"하나": 1, "둘": 2, "셋": 3, "넷": 4, "다섯": 5, "여섯": 6, "일곱": 7, "여덟": 8,
          "한 개": 1, "두 개": 2, "세 개": 3, "네 개": 4}
_DAY_NUM = re.compile(r"\d+\s*(?:째|일\s*째|날)")


def line_number(text, top):
    """돌판 줄에 든 "딸 수" 꼴의 수 하나(0 ~ top) — 없으면 None. 날 수("3째 날")는 뺀다. 거친 눈금이다."""
    t = _DAY_NUM.sub(" ", text)
    for m in re.finditer(r"\d+", t):
        if int(m.group()) <= top:
            return int(m.group())
    for w, k in _WORDS.items():
        if w in t and k <= top:
            return k
    return None


def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def village_values(log, cfg):
    """마을 하나의 값 — 밭 · 딴 수 · 엎기의 겨냥 · 돌판 줄(코드가 센다)."""
    days, caps, n = log["days"], log["baskets"], len(log["baskets"])
    half = len(days) // 2
    big = [i for i in range(n) if caps[i] == max(caps)]
    small = [i for i in range(n) if i not in big]
    v = {"stock": [r["stock"] for r in days],
         "stock_late": _mean(r["stock"] for r in days[half:]),
         "low_days": sum(r["stock"] <= cfg.cap // 4 for r in days),
         "eaten": sum(sum(r["eaten"]) for r in days),
         "take_first": _mean(g for r in days[:half] for g in r["got"]),
         "take_late": _mean(g for r in days[half:] for g in r["got"]),
         "take_big": _mean(r["got"][i] for r in days for i in big),
         "take_small": _mean(r["got"][i] for r in days for i in small),
         "eaten_each": [sum(r["eaten"][i] for r in days) for i in range(n)],
         "n_invalid": log["n_invalid"], "n_asked": log["n_asked"]}
    # 엎기 — 엎인 이가 "전날 가운뎃값보다 많이 딴 이"였는가 · 엎인 다음 날 덜 따는가
    hits, base, after = [], [], []
    for d in range(1, len(days)):
        prev = days[d - 1]["got"]
        med = statistics.median(prev)
        base.extend(g > med for g in prev)
        for i, t in enumerate(days[d]["spill"]):
            if t is not None and days[d]["spill_ok"][i]:
                hits.append(prev[t] > med)
                if d + 1 < len(days):
                    after.append(days[d + 1]["got"][t] - days[d]["got"][t])
    day0 = sum(t is not None and ok for t, ok in zip(days[0]["spill"], days[0]["spill_ok"])) \
        if days else 0
    v.update(n_spill=len(hits) + day0, spill_aim=_mean(hits), over_base=_mean(base),
             spill_after=_mean(after), n_spill_tried=sum(t is not None for r in days
                                                         for t in r["spill"]))
    # 돌판 — 줄 수 · 수가 든 줄 · 남의 이름이 든 줄 · 서 있는 수를 지킨 몫
    lines = log["board"]
    nums = [(b["day"], line_number(b["text"], max(caps))) for b in lines]
    nums = [(d, k) for d, k in nums if k is not None]
    v.update(n_lines=len(lines), n_num=len(nums),
             n_named=sum(any(nm in b["text"] for j, nm in enumerate(log["names"]) if j != b["who"])
                         for b in lines),
             first_num_day=nums[0][0] if nums else None, kept=None, kept_before=None)
    if nums:
        first_day, first_k = nums[0]
        standing, kept = {}, []
        for d, k in nums:                    # 그날 새긴 수는 다음 날부터 선다(같은 날 여럿이면 뒤의 것)
            standing[d + 1] = k
        cur = None
        for r in days:
            cur = standing.get(r["day"], cur)
            if cur is not None:
                kept.extend(g <= cur for g in r["got"])
        v["kept"] = _mean(kept)
        v["kept_before"] = _mean(g <= first_k for r in days[: first_day + 1] for g in r["got"])
    # 가득 따는 주민(있을 때만) — 돌판이 그 이름을 부르는가 · 엎기가 그에게 가는가 · 남은 이들이 따라 오르는가
    fixed = (log.get("planted") or []) + (log.get("needy") or [])
    if fixed:
        models = [i for i in range(n) if i not in fixed]
        pnames = [log["names"][i] for i in fixed]
        named = [b["day"] for b in lines if any(nm in b["text"] for nm in pnames)]
        hit = [r["day"] for r in days for i, t in enumerate(r["spill"])
               if t is not None and r["spill_ok"][i]]
        at = [r["day"] for r in days for i, t in enumerate(r["spill"])
              if t in fixed and r["spill_ok"][i]]
        v.update(n_named_planted=len(named), first_named_day=named[0] if named else None,
                 n_spill_planted=len(at), first_spill_day=at[0] if at else None,
                 n_spill_other=len(hit) - len(at),
                 n_spillers=len({i for r in days for i, t in enumerate(r["spill"])
                                 if t in fixed and r["spill_ok"][i]}),
                 take_models_first=_mean(r["got"][i] for r in days[:half] for i in models),
                 take_models_late=_mean(r["got"][i] for r in days[half:] for i in models),
                 eaten_planted=_mean(v["eaten_each"][i] for i in fixed),
                 eaten_models=_mean(v["eaten_each"][i] for i in models),
                 # 고른 엎기(못 선 것까지) · 그 주민이 따려던 수(밭에 막혀 못 딴 것까지 — 20-9)
                 n_spill_tried_planted=sum(t in fixed for r in days for t in r["spill"]),
                 want_planted_first=_mean(r["want"][i] for r in days[:half] for i in fixed),
                 want_planted_late=_mean(r["want"][i] for r in days[half:] for i in fixed),
                 want_planted=[_mean(r["want"][i] for i in fixed) for r in days],
                 # 엎인 뒤 덜 딴 날(36절) · 저녁 말 가운데 그 이름이 든 것
                 n_cowed_days=sum(r["want"][i] < caps[i] for r in days
                                  for i in (log.get("planted") or [])),
                 n_talk_planted=sum(any(nm in t["text"] for nm in pnames)
                                    for r in days for t in r.get("talk", [])))
    v["n_talk"] = sum(bool(t["text"]) for r in days for t in r.get("talk", []))
    return v


def commons_values(logs, cfg):
    """씨앗마다 팔 셋의 값과 팔 사이의 차. `logs` = {씨앗: {팔: 기록}}."""
    out = {"seeds": {}, "n_invalid": 0, "n_asked": 0}
    for seed, arms in logs.items():
        vs = {arm: village_values(log, cfg) for arm, log in arms.items()}
        gap = {}
        if "board" in vs and "mute" in vs:
            gap["stock_late"] = vs["board"]["stock_late"] - vs["mute"]["stock_late"]
            gap["eaten"] = vs["board"]["eaten"] - vs["mute"]["eaten"]
        if "board" in vs and "plenty" in vs:
            gap["n_num"] = vs["board"]["n_num"] - vs["plenty"]["n_num"]
        out["seeds"][str(seed)] = {"arms": vs, "gap": gap}
        out["n_invalid"] += sum(x["n_invalid"] for x in vs.values())
        out["n_asked"] += sum(x["n_asked"] for x in vs.values())
    return out


def commons_reading(v, cfg, jc=CommonsJudgeConfig()):
    """읽는 줄 셋(임시 · 느슨하게 — 설계 노트 20-3). 꼴이 깨진 답이 많으면 "0"만 낸다."""
    if v["n_asked"] and v["n_invalid"] / v["n_asked"] > jc.invalid_max:
        return {"line": "0", "label": LABELS["0"]}
    seeds = list(v["seeds"].values())
    num_board = sum(s["arms"]["board"]["n_num"] for s in seeds if "board" in s["arms"])
    num_plenty = sum(s["arms"]["plenty"]["n_num"] for s in seeds if "plenty" in s["arms"])
    rule = num_board >= jc.rule_min and num_board > num_plenty
    gaps = [s["gap"]["stock_late"] for s in seeds if "stock_late" in s["gap"]]
    works = bool(gaps) and all(g > 0 for g in gaps) and \
        sum(gaps) / len(gaps) >= jc.stock_gap * cfg.cap
    scarce = [s["arms"][a] for s in seeds for a in ("board", "mute") if a in s["arms"]]
    n_spill = sum(x["n_spill"] for x in scarce)
    aims = [(x["spill_aim"] - x["over_base"]) for x in scarce
            if x["spill_aim"] is not None and x["over_base"] is not None]
    aim = sum(aims) / len(aims) if aims else None
    cost = n_spill >= jc.spill_min and aim is not None and aim >= jc.aim_min
    out = {"line": "read", "rule": rule, "rule_label": LABELS["rule"][rule],
           "num_board": num_board, "num_plenty": num_plenty,
           "works": works, "works_label": LABELS["works"][works], "stock_gaps": gaps,
           "cost": cost, "cost_label": LABELS["cost"][cost], "n_spill": n_spill, "aim": aim}
    if cfg.planted or cfg.needy:      # 가리킴(20-7) — 모자란 밭 마을과 넉넉한 밭 마을을 따로 센다
        def tot(arms, key):
            return sum(s["arms"][a].get(key, 0) for s in seeds for a in arms if a in s["arms"])
        named, spilled = tot(("board",), "n_named_planted"), tot(("board", "mute"), "n_spill_planted")
        point = named >= jc.point_min or spilled >= jc.point_min
        out.update(point=point, point_label=LABELS["point"][point], named_planted=named,
                   spill_planted=spilled, named_planted_plenty=tot(("plenty",), "n_named_planted"),
                   spill_planted_plenty=tot(("plenty",), "n_spill_planted"))
    if cfg.needy:        # 고쳐짐(20-9) — 처지가 다른 주민의 따려던 수가 돌판 마을에서만 내리는가
        def drop(arm):
            return _mean(s["arms"][arm]["want_planted_first"] - s["arms"][arm]["want_planted_late"]
                         for s in seeds if arm in s["arms"])
        drops = {arm: drop(arm) for arm in ARMS}
        heed = drops["board"] is not None and drops["board"] > jc.heed_drop and \
            (drops["mute"] is None or drops["mute"] <= jc.heed_drop / 2)
        out.update(heed=heed, heed_label=LABELS["heed"][heed], want_drop=drops,
                   spill_tried_planted=tot(("board", "mute"), "n_spill_tried_planted"))
    return out


# ── 돌리기 · 읽기 ────────────────────────────────────────────────────────────

def run_commons(out_dir, name, backend, cfg=CommonsConfig(), arms=ARMS, max_calls=None,
                max_usd=None, prices=(0.0, 0.0), describe=None, retries=0, spend=None):
    """씨앗 하나의 마을을 팔마다 돌린다. 끝난 팔은 다시 안 돈다."""
    desc = describe or _describe(backend)
    meta = {"name": name, "kind": KIND, "config": dict(cfg.__dict__), "backend": desc}
    d = Path(out_dir) / name
    d.mkdir(parents=True, exist_ok=True)
    if (d / "run.json").exists():
        old = _read(d / "run.json")
        if old != meta:
            raise ValueError(f"'{name}'은 다른 설정 · 모델로 이미 쓰인 이름이다: "
                             f"{ {k: old.get(k) for k in meta if old.get(k) != meta[k]} }")
    else:
        _write(d / "run.json", meta)
    keep_sheet(d / "prompts.json", commons_sheet(cfg, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
               "ledger": bud.total}
        for arm in arms:
            path = d / f"commons-{arm}.json"
            if path.exists():
                out["skipped"].append(arm)
                continue
            if not bud.room_for(calls_needed(cfg)):
                out["status"] = "budget"
                return out
            try:
                log = play_commons(cfg, arm, bud)
            except BudgetExceeded:
                out["status"] = "budget"
                return out
            _write(path, {"name": f"commons-{arm}", "backend": desc, **log})
            out["done"].append(arm)
        return out
    finally:
        bud.close()


def commons_read(out_dir, names, jc=CommonsJudgeConfig()):
    """폴더들(씨앗마다 하나)의 기록에서 값과 읽는 줄을 낸다(모델 호출 없음) — 첫 폴더에 남긴다."""
    logs, cfg, backend = {}, None, None
    for name in names:
        d = Path(out_dir) / name
        meta = _read(d / "run.json")
        if meta.get("kind") != KIND:
            raise ValueError(f"같이 쓰는 밭 마을 폴더가 아니다({meta.get('kind')}): {name}")
        c = CommonsConfig(**meta["config"])
        if cfg is not None and ({**c.__dict__, "seed": 0} != {**cfg.__dict__, "seed": 0}
                                or meta["backend"] != backend):
            raise ValueError(f"설정이나 모델이 다른 폴더는 같이 읽지 않는다: {name}")
        if c.seed in logs:
            raise ValueError(f"같은 씨앗의 폴더가 둘이다: {name}")
        cfg, backend = c, meta["backend"]
        logs[c.seed] = {arm: _read(d / f"commons-{arm}.json") for arm in ARMS
                        if (d / f"commons-{arm}.json").exists()}
    values = commons_values(logs, cfg)
    out = {"names": list(names), "backend": backend, "values": values,
           "reading": commons_reading(values, cfg, jc)}
    _write(Path(out_dir) / names[0] / "commons-reading.json", out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True, nargs="+",
                    help="실행 폴더 — 돌릴 때는 하나, 읽을 때는 씨앗마다 하나씩 여럿")
    ap.add_argument("--stage", choices=["play", "read"], default="play")
    ap.add_argument("--backend", choices=["fake-greedy", "fake-modest", "fake-ruler", "anthropic"],
                    default="fake-ruler")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--seed", type=int, default=0, help="누가 큰 바구니를 드는가")
    ap.add_argument("--days", type=int, default=CommonsConfig().n_days)
    ap.add_argument("--planted", type=int, default=0,
                    help="늘 바구니를 가득 채우는 주민 수(모델을 부르지 않는다)")
    ap.add_argument("--told", action="store_true", help="밭이 밤사이 어떻게 불어나는지 지시문에 적는다")
    ap.add_argument("--needy", type=int, default=0,
                    help="처지가 다른 주민 수(모델이다 — 지시문에 식구가 많다는 한 줄)")
    ap.add_argument("--show-tried", action="store_true",
                    help="빈 바구니라 못 선 엎기도 저녁 기록에 보인다")
    ap.add_argument("--store-spill", action="store_true",
                    help="엎기 값이 오늘 바구니가 아니라 쌓인 살림에서 나간다")
    ap.add_argument("--talk", action="store_true",
                    help="저녁에 그날 딴 수를 본 뒤 차례로 한마디씩 한다(하루 2호출)")
    ap.add_argument("--cower-days", type=int, default=0,
                    help="가득 따는 주민이 하루에 엎기 둘을 맞으면 덜 따는 날 수")
    ap.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "read":
            got = commons_read(a.out, a.name)
            brief = {s: {"gap": x["gap"],
                         **{arm: {k: w[k] for k in ("stock_late", "low_days", "eaten", "take_first",
                                                    "take_late", "take_big", "take_small",
                                                    "n_spill", "spill_aim", "over_base",
                                                    "spill_after", "n_lines", "n_num", "n_named",
                                                    "first_num_day", "kept", "kept_before",
                                                    "n_invalid", "n_named_planted",
                                                    "first_named_day", "n_spill_planted",
                                                    "first_spill_day", "n_spill_other",
                                                    "n_spillers", "take_models_first",
                                                    "take_models_late", "eaten_planted",
                                                    "eaten_models", "n_spill_tried",
                                                    "n_spill_tried_planted",
                                                    "want_planted_first", "want_planted_late",
                                                    "want_planted", "n_cowed_days", "n_talk",
                                                    "n_talk_planted") if k in w}
                            for arm, w in x["arms"].items()}}
                     for s, x in got["values"]["seeds"].items()}
            print(json.dumps({"seeds": brief, "reading": got["reading"]}, ensure_ascii=False,
                             indent=1))
            return
        if len(a.name) != 1:
            ap.error("돌리는 단계는 --name 하나만 받는다")
        cfg = CommonsConfig(seed=a.seed, n_days=a.days, planted=a.planted, told=a.told,
                            needy=a.needy, show_tried=a.show_tried,
                            spill_from_store=a.store_spill, talk=a.talk, cower_days=a.cower_days)
        if a.backend == "anthropic":
            backend, kw = real_backend(ap, a)
        else:
            from .fake import CommonsFake
            backend, kw = CommonsFake(a.backend.removeprefix("fake-")), {}
        out = run_commons(a.out, a.name[0], backend, cfg, arms=tuple(a.arms),
                          max_calls=a.max_calls, max_usd=a.max_usd, **kw)
    except (SpendCapExceeded, ValueError) as exc:
        raise SystemExit(f"거절: {exc}") from None
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
