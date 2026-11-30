"""이음매 판 놀이 엔진 — 마을 하나를 처음부터 끝까지 돌린다(설계 노트 2-2).

하루에 개체마다 호출 하나. 그날의 답은 서로 못 본 채 함께 정해진다(말은 다음 날 들린다).
답 꼴이 깨지면 무효로 세고 그날은 머묾 · 바구니 없음 · 말 없음으로 적는다(다시 묻지
않는다, 공책은 그대로). 하늘은 씨앗에서 미리 뽑으므로 호출을 나란히 보내도 기록이 같다.
"""
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

from .seam_prompts import (FIELDS, FIELDS_NEAR, PLACE, basket_places, day_request,
                           final_requests, observe, step)
from .seam_world import layout, make_sky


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


def play_seam_village(cfg, backend, workers=1):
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
            reqs = [day_request(cfg, sky, d, a, pos[a], baskets[a], hist[a], notes[a], heard,
                                cells[a], lost[a]) for a in range(n)]
            reps = list(ex.map(backend.ask, reqs))
            today, said = [], []
            for a, (req, rep) in enumerate(zip(reqs, reps)):
                count(rep)
                seen = observe(cfg, sky, d, pos[a], baskets[a], cells[a])
                if lost[a]:
                    seen["lost"] = True
                places = basket_places(cfg, pos[a])
                row = {"agent": a, "at": list(pos[a]), "basket_in": baskets[a],
                       "basket_in_at": None if cells[a] is None else list(cells[a]),
                       "harvested": seen["harvested"], "move": None, "to": list(pos[a]),
                       "basket": None, "basket_at": None,
                       "say": "", "note": notes[a], "invalid": False,
                       "cut": False, "think": rep.thinking,
                       "ask": req.user}     # 그날 받은 물음 글 그대로(설계 노트 2-14 ⑤)
                got = parse_answer(rep.text, req.fields["움직임"], req.fields["바구니"],
                                   req.fields.get(PLACE))
                if got is None:
                    row["invalid"] = True
                    n_invalid += 1
                else:
                    say, note = got["say"][: cfg.say_max], got["note"][: cfg.note_max]
                    row["cut"] = (say, note) != (got["say"], got["note"])
                    n_cut += row["cut"]
                    to = step(pos[a], got["move"])
                    # 바구니 자리 — `own`은 내일 있을 밭, 곁 밭에 거는 판은 고른 밭
                    put = to if places is None else places[got["place"]]
                    row.update(move=got["move"], basket=got["basket"], say=say, note=note,
                               to=list(to), basket_at=list(put))
                    if say:
                        said.append({"agent": a, "at": list(pos[a]), "text": say})
                hist[a] = (hist[a] + [seen])[-cfg.memory_len:]
                today.append(row)
            for row in today:
                a = row["agent"]
                pos[a], baskets[a], notes[a] = tuple(row["to"]), row["basket"], row["note"]
                cells[a] = None if row["basket_at"] is None else tuple(row["basket_at"])
            heard = said
            days.append(today)
        finals = [final_requests(cfg, a, pos[a], hist[a], notes[a], heard) for a in range(n)]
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
    return out
