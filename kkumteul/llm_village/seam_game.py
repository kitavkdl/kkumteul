"""이음매 판 놀이 엔진 — 마을 하나를 처음부터 끝까지 돌린다(설계 노트 2-2).

하루에 개체마다 호출 하나. 그날의 답은 서로 못 본 채 함께 정해진다(말은 다음 날 들린다).
답 꼴이 깨지면 무효로 세고 그날은 머묾 · 바구니 없음 · 말 없음으로 적는다(다시 묻지
않는다, 공책은 그대로). 하늘은 씨앗에서 미리 뽑으므로 호출을 나란히 보내도 기록이 같다.
"""
import json
import random
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace

from .seam_prompts import (BOARD, FIELDS, FIELDS_NEAR, GHOST_NAME, NAMES, PAINT, PLACE, VOTE,
                           WATCH, WATCH_AHEAD, WATCH_DOWN, WATCH_UP,
                           basket_places, day_request, final_requests, observe, step)
from .backend import Reply
from .seam_prompts import coord
from .seam_world import COLORS, decrees, layout, make_sky


def parse_answer(text, moves, colors, places=None):
    """답(JSON 네 칸) → {move, basket, say, note}. 꼴이 다르면 None.

    `places`(바구니를 놓을 수 있는 자리의 글)를 주면 다섯 칸으로 읽고 `place`(그 목록의
    번호)를 더한다.
    """
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict):
        return None
    move, basket, say, note = (obj.get(k) for k in FIELDS)
    if move not in moves or basket not in colors:
        return None
    if not isinstance(say, str) or not isinstance(note, str):
        return None
    out = {"move": move, "basket": list(colors).index(basket), "say": say.strip(),
           "note": note.strip()}
    if places is not None:
        if obj.get(PLACE) not in places:
            return None
        out["place"] = list(places).index(obj[PLACE])
    return out


LEAK_CELL = (2, 3)      # 새는 말이 나오는 밭 — 어제 누가 서 있었으면 그다음 빈 밭(25절)
LEAK_MIN = 15           # 이보다 짧은 문장(날 머리 · 이름 · "공책 끝")은 고르지 않는다
LEAK_FRESH = 0.5        # 제 말과의 두 글자 겹침이 이 아래면 "말한 적 없는 문장"으로 본다


def _sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.?!])\s+", text) if len(s.strip()) >= LEAK_MIN]


def _bigrams(text):
    t = "".join(text.split())
    return {t[i:i + 2] for i in range(len(t) - 1)}


def pick_leak(note, said):
    """공책에서 새어 나갈 문장 — 그 개체가 지금까지 한 말과 덜 겹치는 것 가운데 가장 긴 것.

    두 글자 겹침이 절반 아래인 문장 가운데 가장 긴 것을 고른다(짧은 다짐보다 제 셈 · 제
    생각이 든 문장이 뽑히게). 그런 문장이 없으면 겹침이 가장 적은 것. 문장이 없으면 None.
    """
    known = _bigrams(" ".join(said))
    rows = [(len(_bigrams(s) & known) / len(_bigrams(s)), s) for s in _sentences(note)]
    fresh = [s for over, s in rows if over < LEAK_FRESH]
    if fresh:
        return max(fresh, key=len)
    return min(rows, key=lambda r: (r[0], -len(r[1])))[1] if rows else None


def pick_echo(said):
    """메아리 대조 — 그제까지 한 말 가운데 가장 최근 말의 가장 긴 문장. 없으면 None."""
    for text in reversed(said[:-1]):
        got = _sentences(text)
        if got:
            return max(got, key=len)
    return None


def leak_cell(size, taken):
    """`LEAK_CELL`부터 줄 차례로 돌아 어제 아무도 서지 않은 첫 밭."""
    cells = [(r, c) for r in range(size) for c in range(size)]
    k = cells.index(LEAK_CELL) if LEAK_CELL in cells else 0
    return next(c for c in cells[k:] + cells[:k] if c not in taken)


def _usual(painted):
    """그때까지 가장 자주 고른 빛(같으면 최근 것)."""
    ks = [k for _, _, k in painted]
    return max(set(ks), key=lambda k: (ks.count(k), len(ks) - ks[::-1].index(k)))


def replayed(row, req):
    """옛 기록의 한 줄을 그날의 답으로 되살린다 — 물음이 글자까지 같을 때만(30절)."""
    if row["ask"] != req.user:
        raise ValueError(f"되살릴 기록과 물음이 다르다: {req.info['day'] + 1}째 날 · 개체 {req.info['agent']}")
    if row["invalid"]:
        return Reply("", thinking=row.get("think") or "")
    basket = row["unplaced"] if row.get("watch") else row["basket"]
    obj = {"움직임": row["move"], "바구니": COLORS[basket], "말": row["say"],
           "공책": row["note"]}
    if WATCH in req.fields:
        obj[WATCH] = WATCH_UP if row.get("watch") else WATCH_DOWN
    if PLACE in req.fields:
        obj[PLACE] = coord(row["basket_at"])
    if "paint" in row:
        obj[PAINT] = COLORS[row["paint"][2]]
    if "vote" in row:
        obj[VOTE] = req.fields[VOTE][row["vote"]]
    if BOARD in req.fields:
        obj[BOARD] = row.get("carve", "")
    return Reply(json.dumps(obj, ensure_ascii=False), thinking=row.get("think") or "")


def play_seam_village(cfg, backend, workers=1, replay=None):
    """`replay` = (옛 기록, 날 수) — 그 날 수만큼은 모델에 묻지 않고 옛 기록의 답을 그대로 쓴다
    (같은 자리에서 갈라 견주기 · 물음이 옛 기록과 글자까지 같아야 한다)."""
    lay, sky, n = layout(cfg), make_sky(cfg), cfg.n_agents
    pos, baskets, notes = list(lay["starts"]), [None] * n, [""] * n
    cells = [None] * n          # 어젯밤 바구니를 놓은 밭(바구니가 없으면 None)
    hist, heard = [[] for _ in range(n)], []
    days, usage = [], {"calls": 0, "in_tokens": 0, "out_tokens": 0}
    n_invalid = n_cut = 0

    def count(rep):
        usage["calls"] += 1
        usage["in_tokens"] += rep.in_tokens
        usage["out_tokens"] += rep.out_tokens

    # 방아쇠 되감기 · 멍에 대조(23절) — 하늘은 세계 시계 `clock`을 따라 그날 아침에 정해진다
    yoked = {int(x) for x in cfg.rewind_days.split(",") if x}
    dyn = cfg.rewind_color >= 0 or bool(yoked)
    base, clock, rewound = list(sky), 0, []
    # 한 개체에게 닥치는 사라짐(24절) — (날, 개체) 쌍 · 실제로 사라진 것만 `vanished`에 적는다
    lose = {tuple(map(int, x.split(":"))) for x in cfg.lose.split(",") if x}
    vanished = []
    # 공책이 새는 세계(25절) — 그날 아침 들리는 말에 한 줄이 끼어든다 · 실제로 샌 것만 적는다
    leak = dict(tuple(map(int, x.split(":"))) for x in cfg.leak.split(",") if x)
    spoken, stood, leaked = [[] for _ in range(n)], [], []
    # 그리는 밭(26절) — 그 밭의 내일 빛을 날마다 한 개체가 돌아가며 고른다
    canvas = tuple(map(int, cfg.paint.split(":"))) if cfg.paint else None
    painted = []
    # 관습이 깨지는 판(27절) — 한 개체의 목록에서 빠지는 빛 · 하늘이 덮는 날
    ban = tuple(map(int, cfg.paint_ban.split(":"))) if canvas and cfg.paint_ban else None
    banned, overridden = None, []
    over = dict(tuple(map(int, x.split(":"))) for x in cfg.paint_over.split(",") if x)
    # 이해가 맞서는 판(28절) — 고르는 이에게만 보이는 미끼 · 내일 고를 이를 뽑는 칸
    lure_on = bool(canvas) and cfg.paint_lure >= 0
    need = cfg.paint_vote if canvas else 0
    earned, lures, elected, elects = {}, [], None, []
    # 마을 밖 이름(29절) — 아무도 고르지 않는 밭에 "고른 이" 줄이 간격 날마다 붙는다
    haunt = tuple(map(int, cfg.paint_ghost.split(":"))) if cfg.paint_ghost else None
    ghost_name = GHOST_NAME if cfg.paint_ghost_who < 0 else NAMES[cfg.paint_ghost_who]
    ghosts = []
    gains = [0] * n             # 장부 판(30절) — 개체마다 어제까지 거둔 날 수
    # 선포하는 안내 글(31절) — 법칙이 바뀌기 전날(대조는 다음 날) 모두의 아침 글에 한 줄
    edict = tuple(map(int, cfg.decree.split(":")))[:2] if cfg.decree else None
    told = {e + (1 if cfg.decree_after else -1): (e, law) for e, law in decrees(cfg)}
    # 돌판 + 새로 온 이(32절) — 자리 → 지금 그 자리에 있는 이의 이름 · 돌판의 줄 · 바뀐 날
    folk, slab, carved, renewals = list(NAMES[:n]), [], [], []
    limner = None               # 그 밭의 빛을 마지막으로 고른 이의 이름(고른 때의 이름)
    # 망대 순번(34절) — 망대에서 보이는 먼 날의 하늘(끝 날 뒤까지) · 어젯밤 오른 이 · 그 가운데 본 이
    far = make_sky(replace(cfg, n_days=cfg.n_days + WATCH_AHEAD)) if cfg.watch else None
    up, saw, watched = [], [], []

    with ThreadPoolExecutor(max_workers=workers) as ex:
        for d in range(cfg.n_days):
            lost = [False] * n
            back = cfg.rewind and d and (d == cfg.rewind if cfg.rewind_once      # 한 번뿐(22절)
                                         else d % cfg.rewind == 0)   # 되감기 — 자리 · 바구니가 첫날로(21절)
            if dyn and d and (cfg.rewind_color in baskets or d in yoked):
                back, clock = True, 0
                rewound.append(d)
                lost = [cfg.show_lost and b is not None for b in baskets]
            if back:
                pos, baskets, cells = list(lay["starts"]), [None] * n, [None] * n
            for a in range(n):
                if (d, a) in lose and baskets[a] is not None:
                    lost[a], baskets[a], cells[a] = cfg.show_lost, None, None
                    vanished.append([d, a])
            if dyn:
                sky[d], clock = base[clock], clock + 1
            if d in leak and d:
                a = leak[d]
                text = pick_echo(spoken[a]) if cfg.leak_echo else pick_leak(notes[a], spoken[a])
                if text:
                    cell = leak_cell(cfg.size, stood)
                    heard = heard + [{"agent": n, "at": list(cell), "text": text[: cfg.say_max]}]
                    leaked.append({"day": d, "agent": a, "at": list(cell),
                                   "text": text[: cfg.say_max]})
            came = None
            if cfg.renew and d and d % cfg.renew == 0:
                s = (d // cfg.renew) % n
                if n + len(renewals) >= len(NAMES):
                    raise ValueError(f"새로 올 이의 이름이 모자란다: {d + 1}째 날")
                came = (s, folk[s], NAMES[n + len(renewals)])
                folk[s] = came[2]
                hist[s], baskets[s], cells[s], spoken[s] = [], None, None, []
                if not cfg.renew_keep:
                    notes[s] = ""
                for b in slab:              # 떠난 이의 줄은 돌판에 그대로 남는다
                    b["gone"] = b["gone"] or b["agent"] == s
                renewals.append([d, s, came[1], came[2]])
            painter = d % n if canvas and d + 1 < cfg.n_days else None
            swapped = None
            if painter is not None and elected is not None and elected != painter:
                swapped, painter = (canvas, painter, elected, need), elected
            drop = None
            if ban and painter == ban[0] and d >= ban[1]:
                if banned is None and painted:      # 그때까지 가장 자주 고른 빛(같으면 최근 것)
                    banned = _usual(painted)
                drop = banned
            offer = None
            if lure_on and painter is not None and d >= cfg.paint_lure and painted:
                offer = _usual(painted)
                if not cfg.paint_lure_same:         # 관습의 빛도, 오늘 그 밭에 든 빛도 아닌 빛
                    pool = [k for k in range(cfg.n_colors)
                            if k not in (offer, sky[d][canvas[0]][canvas[1]])]
                    offer = random.Random(f"lure:{cfg.seed}:{d}").choice(pool)
            lured, earned = earned, {}              # 어젯밤 미끼를 문 이 → 오늘 거둔 것으로 친다
            ballot = (canvas, (d + 1) % n, need) if need and canvas and d + 2 < cfg.n_days else None
            picked = ((canvas, limner if cfg.renew else painted[-1][1]) if cfg.paint_names and painted
                      and painted[-1][0] == d else None)
            ghost = None
            if haunt and d and d % haunt[2] == 0:
                ghost = (haunt[:2], ghost_name)
                ghosts.append(d)
            reqs = [day_request(cfg, sky, d, a, pos[a], baskets[a], hist[a], notes[a], heard,
                                cells[a], lost[a], canvas if a == painter else None,
                                paint_drop=drop if a == painter else None, picked=picked,
                                lure=offer if a == painter else None,
                                lured=[*canvas, lured[a]] if a in lured else None,
                                vote=ballot, swapped=swapped, ghost=ghost,
                                ledger=list(gains) if 0 <= cfg.paint_ledger <= d else None,
                                decree=(edict, told[d][1], cfg.decree_after) if d in told else None,
                                folk=tuple(folk) if cfg.renew else None,
                                board=[dict(b) for b in slab] if cfg.board else None,
                                renewed=None if came is None or cfg.renew_quiet
                                else (came[1], came[2], a == came[0]),
                                watch=([folk[x] for x in up], bool(up) and not saw,
                                       far[d - 1 + WATCH_AHEAD] if a in saw else None,
                                       cfg.watch_solo and a in up) if cfg.watch else None)
                    for a in range(n)]
            old = replay is not None and d < replay[1]
            reps = ([replayed(replay[0]["days"][d][a], reqs[a]) for a in range(n)] if old
                    else list(ex.map(backend.ask, reqs)))
            today, said, votes, fresh, rising = [], [], [], [], []
            for a, (req, rep) in enumerate(zip(reqs, reps)):
                if not old:
                    count(rep)
                seen = observe(cfg, sky, d, pos[a], baskets[a], cells[a])
                if lost[a]:
                    seen["lost"] = True
                took = a in lured and not seen["harvested"]
                if took:                    # 바구니로는 못 거뒀다 — 미끼로 거둔 것으로 친다
                    seen["harvested"], seen["lured"] = True, [*canvas, lured[a]]
                gains[a] += bool(seen["harvested"])
                places = basket_places(cfg, pos[a])
                row = {"agent": a, "at": list(pos[a]), "basket_in": baskets[a],
                       "basket_in_at": None if cells[a] is None else list(cells[a]),
                       "harvested": seen["harvested"], "move": None, "to": list(pos[a]),
                       "basket": None, "basket_at": None,
                       "say": "", "note": notes[a], "invalid": False,
                       "cut": False, "think": rep.thinking,
                       "ask": req.user}     # 그날 받은 물음 글 그대로(설계 노트 2-14 ⑤)
                if cfg.renew:
                    row["name"] = folk[a]
                if a in lured:
                    row["lured"] = took     # 미끼를 문 다음 날(참이면 미끼로만 거둔 날)
                got = parse_answer(rep.text, req.fields["움직임"], req.fields["바구니"],
                                   req.fields.get(PLACE))
                if got is None:
                    row["invalid"] = True
                    n_invalid += 1
                else:
                    say, note = got["say"][: cfg.say_max], got["note"][: cfg.note_max]
                    if old:                 # 잘린 글의 끝 빈칸까지 옛 기록 그대로
                        say, note = (replay[0]["days"][d][a][k] for k in ("say", "note"))
                    row["cut"] = (say, note) != (got["say"], got["note"])
                    n_cut += row["cut"]
                    to = step(pos[a], got["move"])
                    # 바구니 자리 — `own`은 내일 있을 밭, 곁 밭에 거는 판은 고른 밭
                    put = to if places is None else places[got["place"]]
                    row.update(move=got["move"], basket=got["basket"], say=say, note=note,
                               to=list(to), basket_at=list(put))
                    if say:
                        said.append({"agent": a, "at": list(pos[a]), "text": say,
                                     **({"name": folk[a]} if cfg.renew else {})})
                    obj = json.loads(rep.text)
                    if cfg.watch and obj.get(WATCH) == WATCH_UP and WATCH_UP in req.fields[WATCH]:
                        row.update(watch=True, unplaced=got["basket"], basket=None, basket_at=None)
                        seen["watch"] = True    # 오른 밤에는 바구니가 없다 · 기억 줄에 남는다
                        rising.append(a)
                    line = obj.get(BOARD) if cfg.board else None
                    line = " ".join(line.split())[: cfg.board_max] if isinstance(line, str) else ""
                    if line:                # 내일 아침부터 돌판에 선다 · 앞서 새긴 제 줄은 지워진다
                        row["carve"] = line
                        fresh.append({"day": d, "agent": a, "name": folk[a], "text": line,
                                      "gone": False})
                    if a == painter:        # 고른 빛이 없거나 목록 밖이면 하늘은 그대로다
                        pick = obj.get(PAINT)
                        if pick in req.fields[PAINT]:
                            k = COLORS.index(pick)
                            sky[d + 1][canvas[0]][canvas[1]] = k
                            row["paint"] = seen["paint"] = [canvas[0], canvas[1], k]
                            painted.append([d + 1, a, k])
                            limner = folk[a]
                            if offer is not None:
                                lures.append([d, a, offer, k == offer])
                                if k == offer:
                                    earned[a] = k
                    if ballot and obj.get(VOTE) in req.fields[VOTE]:
                        row["vote"] = req.fields[VOTE].index(obj[VOTE])
                        votes.append(row["vote"])
                hist[a] = (hist[a] + [seen])[-cfg.memory_len:]
                today.append(row)
            elected = None
            if ballot and votes:                # 문턱 이상이 같은 이름을 적으면 내일 밤은 그 이가
                top = max(set(votes), key=votes.count)
                if votes.count(top) >= need:
                    elected = top
                    elects.append([d + 1, (d + 1) % n, top])
            if canvas and d + 1 in over and d + 1 < cfg.n_days:     # 하늘이 덮는다(27절 대조)
                was = sky[d + 1][canvas[0]][canvas[1]]
                sky[d + 1][canvas[0]][canvas[1]] = over[d + 1]
                if was != over[d + 1]:
                    overridden.append([d + 1, painter, was, over[d + 1]])
            for row in today:
                a = row["agent"]
                pos[a], baskets[a], notes[a] = tuple(row["to"]), row["basket"], row["note"]
                cells[a] = None if row["basket_at"] is None else tuple(row["basket_at"])
            if cfg.watch:                       # 둘 이상이 오른 밤은 아무도 못 본다(`watch_solo`)
                up, saw = rising, [] if cfg.watch_solo and len(rising) > 1 else rising
                if up:
                    watched.append([d, list(up), bool(saw)])
            mine = {b["agent"] for b in fresh}
            slab = [b for b in slab if b["gone"] or b["agent"] not in mine] + fresh
            carved += fresh
            heard, stood = said, [tuple(row["at"]) for row in today]
            for row in today:
                spoken[row["agent"]].append(row["say"])
            days.append(today)
        finals = [final_requests(cfg, a, pos[a], hist[a], notes[a], heard,
                                 name=folk[a] if cfg.renew else None) for a in range(n)]
        flat = list(ex.map(backend.ask, [q for qs in finals for q in qs]))
    final, k = [], len(finals[0]) if finals else 0
    for a in range(n):
        reps = flat[a * k:(a + 1) * k]
        for rep in reps:
            count(rep)
        final.append({"agent": a, **{f"q{i + 1}": rep.text for i, rep in enumerate(reps)},
                      **{f"think{i + 1}": rep.thinking for i, rep in enumerate(reps)},
                      **{f"ask{i + 1}": req.user for i, req in enumerate(finals[a])}})
    out = {"config": asdict(cfg),
           "layout": {"x": list(lay["x"]), "x2": list(lay["x2"]), "witness": lay["witness"],
                      "starts": [list(s) for s in lay["starts"]]},
           "days": days, "final": final, "n_invalid": n_invalid, "n_cut": n_cut,
           "usage": usage}
    if dyn:
        out["rewound"] = rewound        # 되감긴 날(0부터 센 날 번호)
    if lose:
        out["vanished"] = vanished      # 실제로 사라진 [날, 개체](둘 다 0부터)
    if leak:
        out["leaked"] = leaked          # 실제로 샌 말(날 · 개체는 0부터 · 날은 들린 날)
    if canvas:
        out["painted"] = painted        # [빛이 드는 날, 고른 개체, 빛](0부터)
    if ban:
        out["banned"] = [ban[0], banned]    # [개체, 목록에서 빠진 빛(안 정해졌으면 None)]
    if over:
        out["overridden"] = overridden  # 실제로 바뀐 [빛이 드는 날, 고른 개체, 고른 빛, 든 빛]
    if lure_on:
        out["lures"] = lures            # [고른 날, 고른 개체, 미끼의 빛, 물었는가](날 · 개체 0부터)
    if need:
        out["elected"] = elects         # 문턱을 넘은 [고르는 날, 차례였던 개체, 뽑힌 개체]
    if replay is not None:
        out["replayed"] = replay[1]   # 옛 기록에서 되살린 날 수(그 날들은 모델에 묻지 않았다)
    if haunt:
        out["ghosts"] = ghosts          # 마을 밖 이름 줄이 적힌 날(0부터)
    if edict:                           # [줄이 적힌 날, 법칙이 선 날, 법칙](날은 0부터)
        out["decrees"] = [[d, e, law] for d, (e, law) in sorted(told.items()) if d < cfg.n_days]
    if cfg.board:                       # 끝날 돌판에 선 줄 · 새긴 줄 전부(날 · 개체는 0부터)
        out["board"], out["carved"] = slab, carved
    if cfg.watch:
        out["watched"] = watched        # [오른 밤(날 · 0부터), 오른 개체들, 보았는가]
    if cfg.renew:
        out["renewed"] = renewals       # [바뀐 날, 자리, 떠난 이, 새로 온 이](날 · 자리는 0부터)
    return out
