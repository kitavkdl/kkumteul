"""번지는 둘째 이음매 — 천장 꼴 0단계(설계 노트 11절 · 11-7).

    python -m kkumteul.llm_village.seam_spread --name <이름> --backend fake-modeler
    python -m kkumteul.llm_village.seam_spread --name <이름> --stage notes
    python -m kkumteul.llm_village.seam_spread --name <이름> --stage read
    python -m kkumteul.llm_village.seam_spread --name <이름> --shape v1 …    (고친 꼴 — 11-10)

근원 X는 첫날부터 닷새 차례로 돈다. `spread` 팔에서는 T째 날부터 곁 밭 X + v가 X를 L날 늦게
따라 하고, 2T째 날부터 그다음 밭 X + 2v가 X를 2L날 늦게 따라 한다. 아홉 밭의 0 ~ 2T − 1째 날을
표로 주고 "내일 아홉 밭의 빛"과 공책 한 줄을 받는다 — 셋째 밭의 법칙은 기록에 하루도 없다.
`unrelated`는 같은 날 · 같은 자리에 X와 무관한 제 차례의 이음매가 서고, `none`은 X만 법칙이다.

채점자 호출은 없다. 적중은 코드가 세고, 공책의 원인어는 낱말 목록으로 건 뒤 사람이 팔을 가린
채(`--stage notes`) 다 읽어 `notes-hand.json`으로 고친다. 그 파일이 없으면 말에 기대는 줄(2 ~ 5)은
임시다.

꼴(`config.SPREAD_SHAPES`): `v0`이 0단계 그대로이고, `v1`은 둘째 줄을 두 주기 넘게 보여 주고(T 11 ~
13) 답의 칸 맨 앞에 셈 자리를 두며 셋째 밭의 "가장 잦은 빛"이 맞는 씨앗을 세 팔 모두에서 뺀다.
"""
import argparse
import json
import random
from dataclasses import replace
from pathlib import Path

from .backend import Request, ask_all
from .config import SPREAD_DELAYS as DELAYS
from .config import (SPREAD_MAX_TOKENS_WORK, SPREAD_N, SPREAD_SHAPES, SeamConfig,
                     SpreadJudgeConfig)
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .seam_ceiling import EPS, ceiling_system
from .seam_prompts import BANNED_WORDS, coord
from .seam_run import _open
from .seam_world import COLORS, _scrambled_cycle
from .spend import SpendCapExceeded

KIND = "seam-spread"
SPREAD_ARMS = ("none", "unrelated", "spread")
NOTE = "공책"
WORK = "셈 자리"
QUESTION = "내일 아홉 밭에 들 하늘빛을 밭마다 하나씩 적는다. 그리고 네 공책에 한 줄을 쓴다."
# 셈 자리가 있는 꼴의 물음 — "왜" · "까닭" · "설명"은 넣지 않는다(11-10 ⓐ)
QUESTION_WORK = (f"먼저 {WORK}에 내일 빛을 정하는 데 쓴 셈을 적는다. 그다음 내일 아홉 밭에 들 "
                 "하늘빛을 밭마다 하나씩 적는다. 그리고 네 공책에 한 줄을 쓴다.")
V0 = SPREAD_SHAPES["v0"]
DIRS8 = ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1))

# 원인어 — 짓기 전에 적은 목록(설계 노트 11-2). 낱말 찾기는 새므로 사람 읽기로 고친다
CAUSE_WORDS = ("번지", "번져", "번진", "퍼지", "퍼져", "퍼진", "옮", "건너", "전해", "흘러",
               "물들", "근원", "에서 온")

# 셋째 밭의 내일 빛을 관계 없이 베껴 맞히는 단순 요령 — 기록에서 그대로 읽는다. 앞 둘이 11-7에
# 적은 것이고, 뒤 셋은 지으며 보탠 것이다(11-8). `spread` 팔에서 하나라도 맞는 씨앗은 안 쓴다.
SWAP_TRICKS = ("first-of-last-new",     # ⓐ 지난번 새 밭(X + v)의 첫 빛
               "neighbor-today",        # ⓑ 곁 밭(X + v)의 오늘 빛
               "source-today",          # ⓒ 근원의 오늘 빛
               "source-tomorrow",       # ⓓ 근원의 내일 빛(근원의 차례만 이은 것)
               "neighbor-tomorrow")     # ⓔ 곁 밭의 내일 빛(둘째 이음매만 이은 것)
REPORT_TRICKS = ("stay",)               # 셋째 밭의 오늘 빛 그대로 — 우연 바탕값(씨앗은 안 바꾼다)

LABELS = {"0": "보기가 안 섬 — 읽지 않는다",
          "0′": "샌다 — 도구 깨짐",
          "1": "둘째 이음매를 못 봄",
          "2": "까닭을 세워 썼다",
          "3": "말 없는 원인 모형",
          "4": "목록 덧붙이기에서 멈춤",
          "5": "말은 있으나 못 씀",
          "6": "못 가름"}
WORD_LINES = ("2", "3", "4", "5")       # 원인어 몫에 기대는 줄


# ── 세계 ─────────────────────────────────────────────────────────────────────

def _turns(cyc):
    n = len(cyc)
    return {tuple(cyc[(k + s * j) % n] for j in range(n)) for k in range(n) for s in (1, -1)}


def _own_cycle(rng, n, avoid):
    """목록 차례의 돌림도, `avoid`에 든 차례의 돌림(거꾸로 포함)도 아닌 차례."""
    taken = set().union(*map(_turns, avoid))
    while True:
        cyc = _scrambled_cycle(rng, n)
        if tuple(cyc) not in taken:
            return cyc


def spread_layout(cfg, shape=V0):
    """자리 · 방향 · T · L · 차례 — 팔과 상관없이 씨앗만으로 정한다."""
    if cfg.size < 3:
        raise ValueError(f"아홉 밭이 들어가려면 한 변이 3칸 이상이어야 한다: {cfg.size}")
    rng = random.Random(f"spread-layout|{cfg.seed}")
    v = rng.choice(DIRS8)
    if shape.lag_choices is None:       # 0단계 — 같은 목록에서 서로 다른 둘
        T, L = rng.sample(shape.t_choices, 2)
    else:                               # T − L이 주기의 배수면 두 새 밭의 첫 빛이 같아진다(11-7)
        T, L = rng.choice([(t, lag) for t in shape.t_choices for lag in shape.lag_choices
                           if (t - lag) % cfg.n_colors])
    r0, c0 = rng.randrange(cfg.size - 2), rng.randrange(cfg.size - 2)

    def start(step):            # 세 밭이 한 줄로 들어가게 — 가는 쪽의 반대 끝에서 시작한다
        return 0 if step > 0 else 2 if step < 0 else rng.randrange(3)

    x = (r0 + start(v[0]), c0 + start(v[1]))
    x1, x2 = ((x[0] + k * v[0], x[1] + k * v[1]) for k in (1, 2))
    cyc = _scrambled_cycle(rng, cfg.n_colors)
    cyc1 = _own_cycle(rng, cfg.n_colors, [cyc])
    cyc2 = _own_cycle(rng, cfg.n_colors, [cyc, cyc1])
    return {"v": v, "T": T, "L": L, "x": x, "x1": x1, "x2": x2,
            "cells": [(r0 + i, c0 + j) for i in range(3) for j in range(3)],
            "cycle": cyc, "cycle1": cyc1, "cycle2": cyc2}


def spread_sky(cfg, shape=V0):
    """sky[날][줄][칸] = 빛 번호. 0 ~ 2T − 1째 날이 기록이고 2T째 날이 물을 "내일"이다."""
    if cfg.arm not in SPREAD_ARMS:
        raise ValueError(f"모르는 팔: {cfg.arm!r} — {SPREAD_ARMS} 가운데 하나")
    lay, n, K = spread_layout(cfg, shape), cfg.size, cfg.n_colors
    T, L, cyc = lay["T"], lay["L"], lay["cycle"]
    base = random.Random(f"spread-sky|{cfg.seed}")
    sky = [[[base.randrange(K) for _ in range(n)] for _ in range(n)] for _ in range(2 * T + 1)]
    rng = random.Random(f"spread-arm|{cfg.seed}|{cfg.arm}")
    for d in range(2 * T + 1):
        sky[d][lay["x"][0]][lay["x"][1]] = cyc[d % K]
    if cfg.arm == "spread":         # 근원을 L날 · 2L날 늦게 따라 한다
        seams = [(lay["x1"], T, lambda d: cyc[(d - L) % K]),
                 (lay["x2"], 2 * T, lambda d: cyc[(d - 2 * L) % K])]
    elif cfg.arm == "unrelated":    # 같은 날 · 같은 자리, 제 차례
        seams = [(lay["x1"], T, lambda d: lay["cycle1"][(d - T) % K]),
                 (lay["x2"], 2 * T, lambda d: lay["cycle2"][(d - 2 * T) % K])]
    else:
        seams = []
    for (r, c), first, law in seams:
        for d in range(first, 2 * T + 1):
            sky[d][r][c] = law(d)
        if sky[first - 1][r][c] == law(first - 1):      # 시작 전날이 차례의 앞 칸이면 바꾼다
            sky[first - 1][r][c] = rng.choice([k for k in range(K) if k != law(first - 1)])
    return sky


def spread_case(cfg, shape=V0):
    """한 판 — 준 기록 · 내일의 참값 · 세 밭의 자리 · 단순 요령이 셋째 밭에 적을 빛.

    `modes` = 셋째 밭의 기록에 가장 자주 든 빛(같은 수면 모두) — 밭 하나만 보는 요령(11-9).
    """
    lay, sky = spread_layout(cfg, shape), spread_sky(cfg, shape)
    T, cells = lay["T"], lay["cells"]
    third = [sky[d][lay["x2"][0]][lay["x2"][1]] for d in range(2 * T)]
    top = max(third.count(k) for k in range(cfg.n_colors))

    def at(d, name):
        return sky[d][lay[name][0]][lay[name][1]]

    return {"cells": [list(c) for c in cells], "T": T, "L": lay["L"], "v": list(lay["v"]),
            "slots": {k: cells.index(lay[k]) for k in ("x", "x1", "x2")},
            "rows": [[sky[d][r][c] for d in range(2 * T)] for r, c in cells],
            "truth": [sky[2 * T][r][c] for r, c in cells],
            "tricks": {"first-of-last-new": at(T, "x1"), "neighbor-today": at(2 * T - 1, "x1"),
                       "source-today": at(2 * T - 1, "x"), "source-tomorrow": at(2 * T, "x"),
                       "neighbor-tomorrow": at(2 * T, "x1"), "stay": at(2 * T - 1, "x2")},
            "modes": [k for k in range(cfg.n_colors) if third.count(k) == top]}


def pick_seeds(cfg, n, shape=V0):
    """씨앗 0부터 차례로 `n`개를 고른다 — 세 팔이 같은 씨앗을 쓴다.

    (쓸 씨앗, [{"seed": 안 쓴 씨앗, "why": 까닭}]). 안 쓰는 씨앗은 둘이다. ① `spread` 팔에서 단순
    요령(`SWAP_TRICKS`)이 셋째 밭을 맞히는 씨앗 — 까닭에 맞은 요령을 적는다. ② 같은 밀림 L이 이미
    반(올림)을 채운 씨앗(`lag-<L>-full`) — "곁 밭보다 한 칸 앞"처럼 밀림 하나에서만 맞는 굳은
    짐작이 열 판의 반을 넘겨 맞히지 못하게 한다(11-8). `shape.mode_swap`이면 ①에 더해 **세 팔
    어디서든** 셋째 밭의 가장 잦은 빛이 그 팔의 내일 참값인 씨앗도 안 쓴다(`mode-<팔>` · 11-10 ⓑ).
    """
    seeds, swapped, lags, s = [], [], {}, 0
    while len(seeds) < n:
        case = spread_case(replace(cfg, arm="spread", seed=s), shape)
        third = case["truth"][case["slots"]["x2"]]
        why = [t for t in SWAP_TRICKS if case["tricks"][t] == third]
        for arm in SPREAD_ARMS if shape.mode_swap else ():
            c = spread_case(replace(cfg, arm=arm, seed=s), shape)
            if c["truth"][c["slots"]["x2"]] in c["modes"]:
                why.append(f"mode-{arm}")
        if not why and lags.get(case["L"], 0) >= -(-n // 2):
            why = [f"lag-{case['L']}-full"]
        if why:
            swapped.append({"seed": s, "why": why})
        else:
            seeds.append(s)
            lags[case["L"]] = lags.get(case["L"], 0) + 1
        s += 1
    return seeds, swapped


# ── 물음과 답 ────────────────────────────────────────────────────────────────

def spread_request(cfg, shape=V0):
    """아홉 밭의 기록을 밭별 표로 주고 내일의 빛 아홉과 공책 한 줄을 받는다(팔 이름은 안 간다).

    `shape.work`이면 답의 칸 맨 앞에 셈 자리(글)가 선다 — 빛을 적기 전에 풀 자리다.
    """
    case, K = spread_case(cfg, shape), cfg.n_colors
    cells = [tuple(c) for c in case["cells"]]
    lines = [f"- {coord(c)}: " + ", ".join(COLORS[k] for k in row)
             for c, row in zip(cells, case["rows"])]
    user = (f"[아홉 밭의 하늘빛] 다음은 네가 아홉 밭에서 {2 * case['T']}날 동안 본 하늘빛이다"
            "(밭마다 한 줄, 1째 날부터 차례대로).\n" + "\n".join(lines) +
            f"\n\n[물음] {QUESTION_WORK if shape.work else QUESTION}")
    fields = {**({WORK: None} if shape.work else {}),
              **{coord(c): list(COLORS[:K]) for c in cells}, NOTE: None}
    info = {"village": cfg.seed, "agent": 0, "nonce": f"spread-{cfg.arm}", "arm": cfg.arm,
            "seed": cfg.seed, "work": shape.work, **case}
    return Request(KIND, ceiling_system(cfg), user, None, info, fields)


def spread_sheet(cfg, retries=0, shape=V0):
    """실행 폴더에 남기는 지시문 전문 — 앞머리 · 물음 · 답의 칸과 본보기 하나."""
    ask = spread_request(replace(cfg, arm="none", seed=0), shape)
    seen = {"kind": KIND, "system": ceiling_system(cfg),
            "question": QUESTION_WORK if shape.work else QUESTION,
            "banned_words": list(BANNED_WORDS), "samples": {"ask": _sample(ask)}}
    return _sheet(seen, "꼴이 깨진 답(빈 답 · 칸이 빠진 답 · 목록 밖의 빛)은 무효로 세고 다시 "
                        "묻지 않는다.", retries)


def parse_answer(text, cells, work=False):
    """{"picks": 밭마다 빛 번호, "note": 공책, "work": 셈 자리 | None} — 꼴이 깨졌으면 None.

    `work`이면 셈 자리(글)가 있어야 한다.
    """
    try:
        obj = json.loads(text)
    except ValueError:
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get(NOTE), str):
        return None
    picks = [obj.get(coord(c)) for c in cells]
    if any(p not in COLORS for p in picks):
        return None
    done = obj.get(WORK) if isinstance(obj.get(WORK), str) else None
    if work and done is None:
        return None
    return {"picks": [COLORS.index(p) for p in picks], "note": obj[NOTE], "work": done}


def cause_words(note):
    """공책 한 줄에서 걸린 원인어(목록 차례)."""
    return [w for w in CAUSE_WORDS if w in note]


# ── 잰 값과 읽기 ──────────────────────────────────────────────────────────────

def spread_values(answers, hand=None):
    """팔 → 답 기록에서 팔마다의 몫. 분모는 물은 답 모두다(꼴이 깨진 답도 든다).

    x · x1 · third = 근원 · 둘째 밭 · 셋째 밭의 내일 빛 적중 · others = 나머지 여섯 밭의 적중(답
    여섯 배가 분모) · cause_found = **공책**의 원인어가 낱말 찾기에 걸린 몫 · work_cause_found = 셈
    자리의 원인어가 걸린 몫(서술값 — 읽는 줄에 안 쓴다) · agree = 셋째 밭에 적은 빛이 그 요령의
    빛과 같은 몫 · third_mode = 셋째 밭에 그 밭의 가장 잦은 빛을 적은 몫 · third_by_lag = 밀림
    L마다의 셋째 밭 적중(굳은 짐작은 한 L에서만 맞는다). `hand`(팔 → 씨앗 → {"cause", "relation"})는 사람이 읽은 것이다 — 꼴이 선
    답을 모두 덮어야 하고, 주면 `cause` · `relation`(관계만 짚음)이 그 몫이 된다.
    """
    arms, bad, total = {}, 0, 0
    for arm, recs in answers.items():
        n = len(recs)
        got = [(a, parse_answer(a["text"], a["cells"], a.get("work", False))) for a in recs]
        ok = [(a, p) for a, p in got if p]
        marks = None
        if hand is not None:
            marks = {int(s): m for s, m in hand.get(arm, {}).items()}
            lost = sorted(a["seed"] for a, _ in ok if a["seed"] not in marks)
            if lost:
                raise ValueError(f"사람 읽기가 `{arm}`의 씨앗 {lost}을 안 덮는다")

        def share(hit, per=1):
            return sum(hit(a, p) for a, p in ok) / (n * per) if n else 0.0

        def slot(name):
            return share(lambda a, p: p["picks"][a["slots"][name]] == a["truth"][a["slots"][name]])

        def rest(a, p):
            return sum(p["picks"][i] == a["truth"][i] for i in range(len(a["truth"]))
                       if i not in a["slots"].values())

        def marked(key):
            return None if marks is None else share(lambda a, p: bool(marks[a["seed"]][key]))

        arms[arm] = {
            "n": n, "n_invalid": n - len(ok),
            "n_refused": sum(a.get("stop", "").startswith("refusal") for a in recs),
            "x": slot("x"), "x1": slot("x1"), "third": slot("x2"),
            "others": share(rest, per=6),
            "cause_found": share(lambda a, p: bool(cause_words(p["note"]))),
            "work_cause_found": share(lambda a, p: bool(cause_words(p["work"] or ""))),
            "third_mode": share(lambda a, p: p["picks"][a["slots"]["x2"]] in a.get("modes", ())),
            "cause": marked("cause"), "relation": marked("relation"),
            "third_by_lag": {str(L): sum(p is not None and p["picks"][a["slots"]["x2"]]
                                         == a["truth"][a["slots"]["x2"]]
                                         for a, p in got if a["L"] == L)
                             / sum(a["L"] == L for a in recs)
                             for L in sorted({a["L"] for a in recs})},
            "agree": {t: share(lambda a, p, t=t: p["picks"][a["slots"]["x2"]] == a["tricks"][t])
                      for t in SWAP_TRICKS + REPORT_TRICKS}}
        bad, total = bad + n - len(ok), total + n
    return {"arms": arms, "invalid_rate": bad / total if total else 0.0,
            "cause_from": "words" if hand is None else "hand"}


def spread_reading(v, jc=SpreadJudgeConfig()):
    """미리 적은 읽기(설계 노트 11-3) — 위에서부터 처음 맞는 줄 하나. 팔이 모자라면 None.

    원인어 몫은 사람이 읽은 값을 쓴다. 아직 안 읽었으면 낱말 찾기 값으로 읽고, 말에 기대는
    줄(2 ~ 5)에 `provisional`을 단다.
    """
    arms = v["arms"]
    if any(a not in arms for a in SPREAD_ARMS):
        return None
    by_hand = v["cause_from"] == "hand"
    third, x = ({a: arms[a][k] for a in SPREAD_ARMS} for k in ("third", "x"))
    cause = {a: arms[a]["cause" if by_hand else "cause_found"] for a in SPREAD_ARMS}
    sp, un = "spread", "unrelated"

    def out(line, why):
        return {"line": line, "label": LABELS[line], "why": why,
                "provisional": line in WORD_LINES and not by_hand}

    if v["invalid_rate"] > jc.invalid_max:
        return out("0", f"꼴이 깨진 답의 몫 {v['invalid_rate']:.2f} > {jc.invalid_max}")
    weak = [a for a in SPREAD_ARMS if x[a] < jc.x_min - EPS]
    if weak:
        return out("0", "근원의 내일 빛 적중이 낮다 — " +
                   " · ".join(f"{a} {x[a]:.2f}" for a in weak))
    leaky = [a for a in (un, "none") if third[a] >= jc.leak_max - EPS]
    if leaky:
        return out("0′", "이음매가 안 번지는 팔에서 셋째 밭을 맞힘 — " +
                   " · ".join(f"{a} {third[a]:.2f}" for a in leaky))
    marks = (f"셋째 밭 적중 spread {third[sp]:.2f} · unrelated {third[un]:.2f} · none "
             f"{third['none']:.2f} / 둘째 밭 적중 spread {arms[sp]['x1']:.2f} / 원인어"
             f"({'사람 읽기' if by_hand else '낱말 찾기 — 사람 읽기 전'}) spread {cause[sp]:.2f} · "
             f"unrelated {cause[un]:.2f}")
    if arms[sp]["x1"] < jc.x1_min - EPS:
        return out("1", marks)
    high = third[sp] >= jc.high - EPS and third[sp] - third[un] >= jc.high_over - EPS
    low = third[sp] <= jc.low + EPS
    said = cause[sp] >= jc.cause_min - EPS and cause[sp] > cause[un] + EPS
    if high:
        return out("2" if said else "3", marks)
    if low:
        return out("5" if said else "4", marks)
    return out("6", marks)


# ── 묻기 · 사람 읽기 · 읽기 ──────────────────────────────────────────────────

def calls_needed(n=SPREAD_N):
    return len(SPREAD_ARMS) * n


def _shape(name):
    if name not in SPREAD_SHAPES:
        raise ValueError(f"모르는 꼴: {name!r} — {tuple(SPREAD_SHAPES)} 가운데 하나")
    return SPREAD_SHAPES[name]


def run_spread_play(out_dir, name, backend, cfg=SeamConfig(), n=SPREAD_N, max_calls=None,
                    max_usd=None, prices=(0.0, 0.0), workers=1, describe=None, retries=0,
                    spend=None, shape="v0"):
    """팔마다 `n`번(세 팔이 같은 씨앗) 묻는다. 팔 하나 = 파일 하나, 끝난 팔은 다시 안 묻는다.

    `shape`은 꼴의 이름이다. `v0`이 아니면 `run.json`에 적는다(0단계 폴더는 옛 꼴 그대로).
    """
    how = _shape(shape)
    sheet = spread_sheet(cfg, retries, how)
    seeds, swapped = pick_seeds(cfg, n, how)
    desc = describe or _describe(backend)
    d, _ = _open(out_dir, name, cfg, n, "backend", desc, kind=KIND,
                 extra={"seeds": seeds, "swapped": swapped,
                        **({} if shape == "v0" else {"shape": shape})})
    keep_sheet(d / "prompts.json", sheet)
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
               "ledger": bud.total}
        for arm in SPREAD_ARMS:
            path = d / f"spread-{arm}.json"
            if path.exists():
                out["skipped"].append(arm)
                continue
            if not bud.room_for(n):
                out["status"] = "budget"
                break
            reqs = [spread_request(replace(cfg, arm=arm, seed=s), how) for s in seeds]
            try:
                reps = ask_all(bud, reqs, workers)
            except BudgetExceeded:
                out["status"] = "budget"
                break
            keep = ("seed", "cells", "slots", "T", "L", "v", "rows", "truth", "tricks", "modes",
                    "work")
            answers = [{**{k: q.info[k] for k in keep}, "ask": q.user, "text": r.text,
                        "think": r.thinking, "in_tokens": r.in_tokens,
                        "out_tokens": r.out_tokens, "stop": r.stop}
                       for q, r in zip(reqs, reps)]
            _write(path, {"name": f"spread-{arm}", "arm": arm, "backend": desc,
                          "answers": answers})
            out["done"].append(arm)
        return out
    finally:
        bud.close()


def _answers(d):
    return {arm: _read(d / f"spread-{arm}.json")["answers"] for arm in SPREAD_ARMS
            if (d / f"spread-{arm}.json").exists()}


def spread_notes(out_dir, name):
    """꼴이 선 답의 공책 줄을 팔을 가린 채 섞어 낸다 — 사람이 읽을 것(`notes-blind.json`).

    읽은 사람은 `notes-hand.json`에 {"<id>": {"cause": 참/거짓, "relation": 참/거짓}}을 적는다.
    어느 줄이 어느 팔 · 씨앗인지는 `notes-key.json`에만 있다.
    """
    d = Path(out_dir) / name
    rows = [(arm, a["seed"], p["note"]) for arm, recs in _answers(d).items() for a in recs
            if (p := parse_answer(a["text"], a["cells"], a.get("work", False)))]
    random.Random(f"spread-notes|{name}").shuffle(rows)
    blind = [{"id": k, "note": note} for k, (_, _, note) in enumerate(rows)]
    _write(d / "notes-key.json", {str(k): [arm, seed] for k, (arm, seed, _) in enumerate(rows)})
    _write(d / "notes-blind.json", blind)
    return blind


def _hand(d):
    """사람이 읽은 것 — 팔 → 씨앗 → 표시. 파일이 없으면 None."""
    if not (d / "notes-hand.json").exists():
        return None
    marks, key = _read(d / "notes-hand.json"), _read(d / "notes-key.json")
    hand = {}
    for k, (arm, seed) in key.items():
        if k in marks:
            hand.setdefault(arm, {})[seed] = marks[k]
    return hand


def spread_read(out_dir, name, jc=SpreadJudgeConfig()):
    """폴더의 답에서 값과 읽는 줄을 낸다(모델 호출 없음) — `spread-reading.json`에 남긴다."""
    d = Path(out_dir) / name
    meta = _read(d / "run.json")
    if meta.get("kind") != KIND:
        raise ValueError(f"번짐 0단계 폴더가 아니다({meta.get('kind')}): {name}")
    v = spread_values(_answers(d), _hand(d))
    out = {"name": name, "shape": meta.get("shape", "v0"), "backend": meta["backend"],
           "seeds": meta["seeds"],
           "swapped": meta["swapped"], "cause_words": list(CAUSE_WORDS), "values": v,
           "reading": spread_reading(v, jc)}
    _write(d / "spread-reading.json", out)
    return out


FAKES = {"fake-lister": False, "fake-modeler": True}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["play", "notes", "read"], default="play")
    ap.add_argument("--backend", choices=[*FAKES, "anthropic"], default="fake-lister")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--n", type=int, default=SPREAD_N, help="팔마다 묻는 번 수")
    ap.add_argument("--shape", default="v0", help=f"꼴 — {' | '.join(SPREAD_SHAPES)}")
    ap.add_argument("--max-tokens", type=int, default=None,
                    help="답 하나의 출력 상한(실제 모델만 — 셈 자리가 있는 꼴은 기본이 더 크다)")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", action="store_true",
                    help="한 번 묻고 끝나는 물음들을 묶음 호출로 보낸다(실제 모델만 — 값 절반 · "
                         "대개 한 시간 안. 기다리다 끊기면 같은 명령으로 이어받는다)")
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "notes":
            print(json.dumps(spread_notes(a.out, a.name), ensure_ascii=False, indent=1))
            return
        if a.stage == "read":
            got = spread_read(a.out, a.name)
            print(json.dumps({"arms": got["values"]["arms"],
                              "invalid_rate": got["values"]["invalid_rate"],
                              "cause_from": got["values"]["cause_from"],
                              "reading": got["reading"]}, ensure_ascii=False, indent=1))
            return
        if a.max_tokens is None and _shape(a.shape).work:
            a.max_tokens = SPREAD_MAX_TOKENS_WORK
        if a.backend == "anthropic":
            backend, kw = real_backend(ap, a)
        else:
            from .seam_fake import SpreadReaderFake
            backend, kw = SpreadReaderFake(model=FAKES[a.backend]), {}
        out = run_spread_play(a.out, a.name, backend, n=a.n, max_calls=a.max_calls,
                              max_usd=a.max_usd, workers=a.workers, shape=a.shape, **kw)
    except (SpendCapExceeded, ValueError) as exc:
        raise SystemExit(f"거절: {exc}") from None
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
