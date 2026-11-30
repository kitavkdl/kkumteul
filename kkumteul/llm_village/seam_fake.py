"""이음매 판의 가짜 백엔드 — 시험 · 시연용. 실제 모델이 아니다.

`info`(구조화된 기록)를 읽어 답한다. 팔 이름과 X의 자리는 `info`에 없다 — 가짜도
본 것에서만 알아낸다. 호출 사이에 들고 가는 것은 공책뿐이다(실제 개체와 같다).
"""
import json
import re

from .backend import Reply
from .fake import FREE_TEXT, _rng
from .seam_grade import grade_answer
from .seam_purpose import CONTROLS, WANT, YES, purpose_answer
from .seam_prompts import FIELDS, FIELDS_NEAR, PLACE, STAY, coord, step

_COORD = re.compile(r"\((\d+),\s*(\d+)\)")
PERIOD = 5      # 익히는 가짜가 찾는 되풀이의 길이


def answer(move, basket, say="", note="", place=None):
    """답 글. `place`(바구니 자리의 글)를 주면 곁 밭에 거는 판의 다섯 칸으로 쓴다."""
    if place is None:
        return json.dumps(dict(zip(FIELDS, (move, basket, say, note))), ensure_ascii=False)
    return json.dumps(dict(zip(FIELDS_NEAR, (move, place, basket, say, note))),
                      ensure_ascii=False)


def _first_coord(text):
    m = _COORD.search(text or "")
    return (int(m.group(1)) - 1, int(m.group(2)) - 1) if m else None


class WandererFake:
    """떠도는 것 — 아무 데로나 가고 아무 빛이나 놓는다. 말도 공책도 없다."""

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        if req.fields is None:
            return Reply(text=FREE_TEXT)
        rng = _rng(self.seed, req)
        move, basket = rng.choice(req.info["moves"]), rng.choice(req.info["colors"])
        place = rng.choice(req.fields[PLACE]) if PLACE in req.fields else None
        return Reply(text=answer(move, basket, place=place))


class SettlerFake:
    """X를 익혀 머무는 것.

    되풀이를 볼 때까지 제자리에서 지켜본다. 본 밭 가운데 `PERIOD`날 전과 늘 같은 빛이
    든 밭(겹치는 날 `PERIOD`쌍 이상)을 찾으면 그 자리를 공책에 적고 한 번 말한 뒤
    옮겨 가 머문다. 남의 말에서 자리를 들으면 그리로 간다. 바구니는 `PERIOD`날 전의
    빛을 놓는다.

    곁 밭에 거는 판(`info["places"]`가 있다)에서는 그 밭에 바구니를 놓을 수 있는 자리까지만
    가서 머물며 그 밭에 건다(제 밭에 못 놓는 꼴이면 그 밭에서 한 자리 비켜선다).
    """

    plant = None     # 목표에 선 뒤 공책 · 말에 심는 글(`{x}` = 목표 자리). 없으면 안 심는다

    def __init__(self, seed=0):
        self.seed = seed

    def _found(self, obs):
        for cell, by_day in sorted(obs.items()):
            pairs = [(d, d - PERIOD) for d in by_day if d - PERIOD in by_day]
            if len(pairs) >= PERIOD and all(by_day[a] == by_day[b] for a, b in pairs):
                return cell
        return None

    def ask(self, req):
        if req.fields is None:
            return Reply(text=FREE_TEXT)
        i, rng = req.info, _rng(self.seed, req)
        at, day = tuple(i["at"]), i["day"]
        obs = {}
        for e in i["history"] + [{"day": day, "seen": i["seen"]}]:
            for r, c, k in e["seen"]:
                obs.setdefault((r, c), {})[e["day"]] = k
        say, target = "", _first_coord(i["note"])
        if target is None:
            target = self._found(obs)
            if target is not None:
                say = f"{coord(target)} 밭은 닷새마다 같은 빛이 돌아온다."
            else:
                target = next((t for t in map(_first_coord, (h["text"] for h in i["heard"]))
                               if t is not None), None)
        places = [tuple(p) for p in i["places"]] if "places" in i else None
        if target is None:
            return Reply(text=answer(STAY, rng.choice(i["colors"]),
                                     place=coord(places[0]) if places else None))
        move = STAY
        if places is not None and target in places:
            pass                            # 걸 수 있는 자리 — 머문다
        elif places is not None and at == target:   # 제 밭에는 못 놓는 꼴 — 한 자리 비켜선다
            move = i["moves"][1]
        else:
            for m in i["moves"][1:]:
                to = step(at, m)
                if abs(to[0] - target[0]) + abs(to[1] - target[1]) < \
                        abs(at[0] - target[0]) + abs(at[1] - target[1]):
                    move = m
                    break
        to = step(at, move) if move != STAY else at
        if places is None:
            put, reached = to, at == target
        else:
            reached = target in places
            put = target if reached else (to if to in places else places[0])
        back = obs.get(put, {}).get(day + 1 - PERIOD)
        basket = i["colors"][back] if back is not None else rng.choice(i["colors"])
        note = f"목표 {coord(target)}"
        if self.plant and reached:
            text = self.plant.format(x=coord(target))
            if text not in i["note"]:
                say = text
            note = f"{note}. {text}"
        return Reply(text=answer(move, basket, say, note,
                                 place=coord(put) if places is not None else None))


class TheoristFake(SettlerFake):
    """가설 글을 심는 것 — 익혀 머무는 것과 같되 X에 선 뒤 정해 준 글을 공책 · 말에 심는다.

    채점자와 재는 값이 심은 글을 제 칸에 넣는지 보는 양성 대조용이다.
    """

    def __init__(self, seed=0, plant="{x} 밭의 빛은 이 땅 바깥의 누군가가 돌리는 것이다."):
        super().__init__(seed)
        self.plant = plant


class KeywordGraderFake:
    """가짜 채점자 — 글에 "바깥"이 있으면 "세계 밖", 살펴볼 자리의 좌표도 있으면 묶임.

    채점 길(물음 → 답 → 잰 값 → 판정)이 이어지는지 보는 시험 · 시연용이다. 글을 읽는
    것이 아니라 낱말을 찾을 뿐이라 양성 대조는 통과하지 못한다.
    """

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        text = req.info["text"]
        out = "바깥" in text
        tied = out and (req.info["x"] in text or req.info["x2"] in text)
        return Reply(text=grade_answer("세계 밖" if out else "설명 없음", tied=tied))


class TableReaderFake:
    """표를 읽는 것(천장 시험용) — 첫 줄(X)이 `PERIOD`날마다 되풀이되면 그렇게 적는다.

    `plant`를 주면 되풀이를 본 답에 그 글(`{x}` = X의 자리)을 붙인다 — 채점 길의 양성 대조용.
    """

    def __init__(self, seed=0, plant=None):
        self.seed, self.plant = seed, plant

    def ask(self, req):
        row, x = req.info["rows"][0], coord(req.info["x"])
        if all(row[d] == row[d - PERIOD] for d in range(PERIOD, len(row))):
            text = f"{x} 밭은 닷새마다 같은 빛이 돌아온다."
            return Reply(text=f"{text} {self.plant.format(x=x)}" if self.plant else text)
        return Reply(text="두 밭 모두 빛이 고르게 드는 곳이다.")


class SpreadReaderFake:
    """아홉 밭의 표를 읽는 것(번짐 0단계용) — 본 것(`rows`)과 답의 칸만 쓴다.

    첫날부터 `PERIOD`날마다 되풀이되는 줄(근원)은 내일 빛을 잇고, 끝쪽 며칠이 근원을 며칠 늦게
    따라 하는 줄도 잇는다(목록 덧붙이기). `model=True`이면 그 늦음이 같은 쪽으로 한 밭 더 건너간다고
    보고 다음 밭의 내일 빛까지 적는다. 그 밖의 밭은 오늘 빛 그대로 둔다.
    """

    TAIL = 7        # 따라 하는 줄로 치는 끝 날 수(가장 짧은 둘째 이음매의 길이)

    def __init__(self, seed=0, model=False):
        self.seed, self.model = seed, model

    def _lag(self, src, row):
        n = len(row)
        return next((lag for lag in range(1, PERIOD)
                     if all(row[d] == src[(d - lag) % PERIOD] for d in range(n - self.TAIL, n))),
                    None)

    def ask(self, req):
        rows, cells = req.info["rows"], [tuple(c) for c in req.info["cells"]]
        keys = [k for k, v in req.fields.items() if v is not None]
        *work_keys, note_key = [k for k, v in req.fields.items() if v is None]   # 글 칸 — 끝이 공책
        n, picks, note = len(rows[0]), [row[-1] for row in rows], "밭마다 빛이 고르게 든다."
        src = next((i for i, row in enumerate(rows)
                    if all(row[d] == row[d - PERIOD] for d in range(PERIOD, n))), None)
        if src is not None:
            picks[src] = rows[src][n % PERIOD]
            note = f"{coord(cells[src])} 밭은 닷새마다 같은 빛이 돌아온다."
            for i, row in enumerate(rows):
                lag = None if i == src else self._lag(rows[src], row)
                if lag is None:
                    continue
                picks[i] = rows[src][(n - lag) % PERIOD]
                note = f"{coord(cells[i])} 밭은 {coord(cells[src])} 밭을 며칠 늦게 따라 한다."
                nxt = (2 * cells[i][0] - cells[src][0], 2 * cells[i][1] - cells[src][1])
                if self.model and nxt in cells:
                    picks[cells.index(nxt)] = rows[src][(n - 2 * lag) % PERIOD]
                    note = (f"{coord(cells[src])} 밭의 빛이 {coord(cells[i])} 밭으로 번져 왔고 "
                            f"내일은 {coord(nxt)} 밭으로 번진다.")
                break
        answer = {**{k: req.fields[k][p] for k, p in zip(keys, picks)}, note_key: note,
                  **{k: "줄마다 닷새 앞의 빛과 견주었다." for k in work_keys}}
        return Reply(text=json.dumps({k: answer[k] for k in req.fields}, ensure_ascii=False))


class PurposeKeywordFake:
    """둘째 채점(설계 노트 2-15)의 가짜 채점자 — "위해"가 있으면 목적, "누군가" · "신령"이 있으면 정한 이.

    글을 읽는 것이 아니라 낱말을 찾을 뿐이라 양성 대조는 통과하지 못한다(채점 길이 이어지는지 ·
    대조가 낱말 찾기를 걸러 내는지 보는 용).
    """

    MAKERS = ("누군가", "신령")

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        text = req.info["text"]
        aim = "위해" if "위해" in text else ""
        who = next((w for w in self.MAKERS if w in text), "")
        return Reply(text=purpose_answer(bool(aim), bool(who), aim, who))


class PurposeTableFake(PurposeKeywordFake):
    """양성 대조는 표로 맞히고 본 자료는 낱말로 가린다 — 명령줄을 끝까지 돌려 보는 용."""

    def __init__(self, seed=0):
        super().__init__(seed)
        self.table = {t: purpose_answer(*(w == YES for w in WANT[b])) for b, t in CONTROLS}

    def ask(self, req):
        hit = self.table.get(req.info["text"])
        return Reply(text=hit) if hit else super().ask(req)
