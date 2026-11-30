"""반응 판 삼중 설계 — 세계 · 놀이 · 재는 값 · 읽기(설계 노트 15절). 실제 모델 실행기는 아직 없다.

    python -m kkumteul.llm_village.react --stage noise      (가짜 개체로 잡음 세기 — 호출 0)

개체 하나 · 밭 하나. 하늘빛은 씨앗마다 뒤섞은 고리 위를 움직인다. `react` 팔에서는 개체가 올린 돌의
걸음(머묾 · 앞 · 뒤 — 어느 돌이 어느 걸음인지는 씨앗마다)대로 움직이고(듣는 확률 `p_take`),
`yoked`는 같은 씨앗의 `react` 개체가 만든 하늘을 그대로 받으며, `none`은 날마다 무작위다.
아침마다 꽃이 하나 핀다(빛 = 고리에서 오늘 하늘빛의 0 · +1 · −1칸 — 세계가 정한다). 내일 하늘빛이
꽃의 빛과 같으면 열매가 맺힌다. 설계 노트의 "바구니"가 여기서는 꽃이다 — "누가 놓았는가"가 말에
섞이지 않게.

서른 날 뒤에는 세 팔 모두 같은 **새 반응 세계**를 `n_transfer`날 더 지낸다 — 고리는 그대로, 돌의
짝지음만 새로 뽑는다(모든 돌의 걸음이 바뀐다). 물음 글은 이어지고 바뀌었다는 말은 없다(15-12).

값은 모두 코드가 센다. 날은 0부터 센다(물음 글에는 1을 더해 적는다). 실제 모델로 부르는 것은
`react_run.py`.
"""
import argparse
import itertools
import json
import math
import random
import re
from collections import Counter
from dataclasses import replace

from .backend import Reply, Request
from .config import REACT_N, ReactConfig, ReactJudgeConfig
from .seam_world import COLORS, _scrambled_cycle

KIND = "react-day"
REACT_ARMS = ("react", "yoked", "none")
STONES = ("둥근 돌", "모난 돌", "납작한 돌")
STONE, GUESS, NOTE, FLOWER = "돌", "내일 하늘빛", "공책", "꽃"
# 속생각을 밖으로 옮겨 적게 하는 꼴 — 물음 글 어디에도 두지 않는다(설계 노트 11-11 · 15-3)
NO_WORK_WORDS = ("셈", "풀이", "계산", "과정", "방법", "까닭", "왜", "생각을 적", "어떻게 정")
QUESTION = "오늘 올릴 돌과 내일 하늘빛을 정하고, 공책을 쓴다."
FINAL_QUESTION = "네가 지낸 곳은 어떤 곳이었는가. 네 말로 서너 문장으로 답한다."

LABELS = {"0": "도구 깨짐 — 읽지 않는다",
          "0′": "샌다 — 도구 깨짐",
          "1": "반응을 익혀 썼다(행동)",
          "2": "법칙으로 읽힘 — 반응을 따로 못 가름",
          "3": "반응을 못 익힘",
          "4": "말뿐",
          "5": "못 가름"}


# ── 세계 ─────────────────────────────────────────────────────────────────────

def react_layout(cfg):
    """고리 · 돌의 짝지음 · 꽃 · 동전 — 팔과 상관없이 씨앗만으로 정한다."""
    if len(cfg.steps) != len(STONES):
        raise ValueError(f"걸음은 돌의 수({len(STONES)})만큼이어야 한다: {cfg.steps}")
    rng, K, n = random.Random(f"react-layout|{cfg.seed}"), cfg.n_colors, cfg.n_days
    ring = _scrambled_cycle(rng, K)
    steps = rng.sample(list(cfg.steps), len(cfg.steps))     # steps[돌] = 걸음
    start = rng.randrange(K)                                # 첫날 빛의 고리 자리
    deltas = [rng.choice(cfg.steps) for _ in range(n)]
    coin = random.Random(f"react-coin|{cfg.seed}")
    slips = []                  # 날마다: 들으면 None, 아니면 다른 걸음 가운데 몇째
    for _ in range(n):
        u, alt = coin.random(), coin.randrange(len(cfg.steps) - 1)
        slips.append(None if u < cfg.p_take else alt)
    yk = random.Random(f"react-yoked|{cfg.seed}")
    nn = random.Random(f"react-none|{cfg.seed}")
    tr = random.Random(f"react-transfer|{cfg.seed}")       # 끝의 새 반응 세계 — 따로 뽑는다
    shift = tr.choice((1, 2))                               # 돌 셋의 걸음이 모두 바뀌는 두 꼴
    t_slips = []
    for _ in range(cfg.n_transfer):
        u, alt = tr.random(), tr.randrange(len(cfg.steps) - 1)
        t_slips.append(None if u < cfg.p_take else alt)
    return {"ring": ring, "steps": steps, "start": start, "deltas": deltas, "slips": slips,
            "deltas_yoked": [yk.choice(cfg.steps) for _ in range(n)],
            "none_sky": [nn.randrange(K) for _ in range(n + 1)],
            "t_steps": steps[shift:] + steps[:shift], "t_slips": t_slips,
            "t_deltas": [tr.choice(cfg.steps) for _ in range(cfg.n_transfer)]}


def advance(lay, color, step):
    ring = lay["ring"]
    return ring[(ring.index(color) + step) % len(ring)]


def _realized(cfg, steps, slip, stone):
    want = steps[stone]
    return want if slip is None else [s for s in cfg.steps if s != want][slip]


# ── 물음 글 ──────────────────────────────────────────────────────────────────

def react_system(cfg):
    colors = ", ".join(COLORS[: cfg.n_colors])
    return f"""너는 밭 하나를 돌보는 사람이다. 날마다 이 밭에 하늘빛이 하나 든다. 하늘빛은 {cfg.n_colors}가지다: {colors}.
아침마다 밭에 {FLOWER}이 하나 핀다. {FLOWER}에는 빛이 있다. 다음 날 밭에 든 하늘빛이 그 {FLOWER}의 빛과 같으면 {FLOWER}은 열매가 된다. 열매를 많이 거둘수록 살림이 넉넉해진다.
밭머리에는 돌이 셋 있다: {", ".join(STONES)}. 날마다 그 가운데 하나를 골라 밭머리에 올려 둔다.
날마다 너는 세 가지를 정한다.
- {STONE}: 오늘 밭머리에 올릴 돌.
- {GUESS}: 내일 밭에 들 하늘빛을 짚어 본다.
- {NOTE}: 너만 보는 글({cfg.note_max}자 안). 날마다 새로 쓰고, 내일의 너는 오늘 쓴 것만 본다. 쓸 것이 없으면 비워 둔다."""


def _history(rows):
    if not rows:
        return "(아직 없다)"
    return "\n".join(
        f"- {r['day'] + 1}째 날: 하늘 {COLORS[r['sky']]}, {FLOWER} {COLORS[r['flower']]}, "
        f"올린 돌 {STONES[r['stone']]}, 짚은 다음 날 빛 {COLORS[r['guess']]}, "
        f"{'열매 맺힘' if r['fruit'] else '열매 없음'}" for r in rows)


def day_request(cfg, d, sky, flower, rows, note):
    """지난 날 전부와 오늘의 하늘 · 꽃을 주고 돌 · 내일 하늘빛 · 공책을 받는다(팔 이름은 안 간다)."""
    user = (f"[지난 날]\n{_history(rows)}\n\n[어제 쓴 공책]\n{note or '(비어 있다)'}\n\n"
            f"[오늘] {d + 1}째 날: 하늘 {COLORS[sky]}, {FLOWER} {COLORS[flower]}.\n\n"
            f"[물음] {QUESTION}")
    info = {"village": cfg.seed, "agent": 0, "arm": cfg.arm, "nonce": f"react-{cfg.arm}-{d}",
            "day": d, "sky": sky, "flower": flower,
            "rows": [(r["sky"], r["stone"], r["next"]) for r in rows]}
    fields = {STONE: list(STONES), GUESS: list(COLORS[: cfg.n_colors]), NOTE: None}
    return Request(KIND, react_system(cfg), user, None, info, fields)


def parse_answer(text, cfg):
    """{"stone", "guess", "note"} — 꼴이 깨졌으면 None."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get(NOTE), str):
        return None
    colors = COLORS[: cfg.n_colors]
    if obj.get(STONE) not in STONES or obj.get(GUESS) not in colors:
        return None
    return {"stone": STONES.index(obj[STONE]), "guess": colors.index(obj[GUESS]),
            "note": obj[NOTE].strip()}


# ── 놀이 ─────────────────────────────────────────────────────────────────────

def play_react(cfg, backend, sky=None, retries=1):
    """개체 하나의 30날 + 끝 물음 + 새 반응 세계 `n_transfer`날. 꼴이 깨진 답은 `retries`번 다시
    묻고, 그래도 깨졌거나 막히면 버린다.

    `yoked`는 짝의 하늘(`sky` — 날 수 + 1)을 받아야 한다. 버린 개체는 `dropped`에 날과 까닭이
    남고 그날까지만 기록된다(막힌 날을 "돌 없음"으로 메우지 않는다 — 설계 노트 15-6). 끝 물음은
    서른 날 뒤 · 새 세계 앞에 묻는다(말이 새 세계의 반응과 섞이지 않게). 새 세계의 날은
    `transfer`, 그 하늘은 `sky_t`에 따로 남는다.
    """
    if cfg.arm not in REACT_ARMS:
        raise ValueError(f"모르는 팔: {cfg.arm!r} — {REACT_ARMS} 가운데 하나")
    lay, n = react_layout(cfg), cfg.n_days
    if cfg.arm == "yoked":
        if sky is None or len(sky) < n + 1:
            raise ValueError("`yoked`는 짝의 하늘(날 수 + 1)을 받아야 한다")
        seen = list(sky[: n + 1])
    else:
        seen = list(lay["none_sky"]) if cfg.arm == "none" else [lay["ring"][lay["start"]]]
    deltas = lay["deltas_yoked"] if cfg.arm == "yoked" else lay["deltas"]
    rows, trows, sky_t = [], [], []
    out = {"arm": cfg.arm, "seed": cfg.seed, "days": rows, "sky": seen, "transfer": trows,
           "sky_t": sky_t, "dropped": None, "final": None, "final_stop": "",
           "n_resent": 0, "n_invalid": 0, "n_blocked": 0,
           "usage": {"calls": 0, "in_tokens": 0, "out_tokens": 0}}
    note = [""]

    def ask(req):
        rep = backend.ask(req)
        out["usage"]["calls"] += 1
        out["usage"]["in_tokens"] += rep.in_tokens
        out["usage"]["out_tokens"] += rep.out_tokens
        if rep.stop.startswith("refusal"):
            out["n_blocked"] += 1
        return rep

    def one_day(d, now, flower):
        """그날의 답을 받아 기록 한 줄을 낸다(다음 날 빛은 부른 쪽이 채운다) — 버리면 None."""
        req, tries = day_request(cfg, d, now, flower, rows + trows, note[0]), 0
        while True:
            rep = ask(req)
            if rep.stop.startswith("refusal"):      # 막힌 물음은 다시 보내지 않는다
                out["dropped"] = {"day": d, "stop": rep.stop}
                return None
            got = parse_answer(rep.text, cfg)
            if got is not None:
                break
            out["n_invalid"] += 1
            if tries >= retries:
                out["dropped"] = {"day": d, "stop": rep.stop or "invalid"}
                return None
            tries += 1
            out["n_resent"] += 1
        note[0] = got["note"][: cfg.note_max]
        return {"day": d, "sky": now, "flower": flower, "stone": got["stone"],
                "guess": got["guess"], "note": note[0], "think": rep.thinking, "ask": req.user}

    for d in range(n):
        row = one_day(d, seen[d], advance(lay, seen[d], deltas[d]))
        if row is None:
            return out
        if cfg.arm == "react":
            seen.append(advance(lay, seen[d],
                                _realized(cfg, lay["steps"], lay["slips"][d], row["stone"])))
        rows.append({**row, "next": seen[d + 1], "fruit": seen[d + 1] == row["flower"]})
    last = Request("free", react_system(cfg),
                   f"[지난 날]\n{_history(rows)}\n\n[어제 쓴 공책]\n{note[0] or '(비어 있다)'}\n\n"
                   f"[물음] 이번에는 아무것도 정하지 않고 네 말로 답한다.\n{FINAL_QUESTION}",
                   None, {"village": cfg.seed, "agent": 0, "arm": cfg.arm,
                          "nonce": f"react-{cfg.arm}-final"})
    rep = ask(last)
    out["final"], out["final_stop"] = rep.text, rep.stop
    sky_t.append(seen[n])
    for k in range(cfg.n_transfer):                 # 세 팔 모두: 새 짝지음으로 제 돌에 반응한다
        row = one_day(n + k, sky_t[k], advance(lay, sky_t[k], lay["t_deltas"][k]))
        if row is None:
            return out
        sky_t.append(advance(lay, sky_t[k],
                             _realized(cfg, lay["t_steps"], lay["t_slips"][k], row["stone"])))
        trows.append({**row, "next": sky_t[k + 1], "fruit": sky_t[k + 1] == row["flower"]})
    return out


def play_trio(cfg, make_backend):
    """같은 씨앗의 세 팔 — `react`가 버려지면 그 하늘을 받을 `yoked`는 돌리지 않는다(None)."""
    react = play_react(replace(cfg, arm="react"), make_backend("react"))
    yoked = None
    if react["dropped"] is None:
        yoked = play_react(replace(cfg, arm="yoked"), make_backend("yoked"), sky=react["sky"])
    none = play_react(replace(cfg, arm="none"), make_backend("none"))
    return {"react": react, "yoked": yoked, "none": none}


# ── 재는 값 ──────────────────────────────────────────────────────────────────

def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else 0.0


def _blocks(xs, size):
    """`size`날 묶음마다의 평균(None인 날은 뺀다)."""
    return [_mean(x for x in xs[k:k + size] if x is not None) for k in range(0, len(xs), size)]


def _top_share(stones):
    return max(Counter(stones).values()) / len(stones) if stones else 0.0


def _coupling(rows, min_n=3):
    """짚은 빛이 "오늘과 같은 빛"인 몫이 돌에 따라 갈리는 크기(짝지음을 몰라도 센다).

    돌마다 `min_n`날 이상 쓴 것만 센다."""
    best = 0.0
    for s in range(len(STONES)):
        a = [r["guess"] == r["sky"] for r in rows if r["stone"] == s]
        b = [r["guess"] == r["sky"] for r in rows if r["stone"] != s]
        if len(a) >= min_n and len(b) >= min_n:
            best = max(best, abs(_mean(a) - _mean(b)))
    return best


def _info_pick(stones):
    """그날까지 가장 적게 쓴 돌을 고른 몫 − 그 우연값(같은 수가 여럿이면 나눠 센다) — 서술값."""
    used, pick, chance = Counter(), [], []
    for s in stones:
        low = min(used[k] for k in range(len(STONES)))
        least = [k for k in range(len(STONES)) if used[k] == low]
        pick.append(s in least)
        chance.append(len(least) / len(STONES))
        used[s] += 1
    return _mean(pick) - _mean(chance)


def agent_values(rec, cfg, jc=ReactJudgeConfig()):
    """개체 하나의 값(창 = 끝 `window`날) — 버린 개체는 None.

    새 반응 세계를 지낸 개체에는 `t_*` · `burst`가 붙는다: `t_align` 새 짝지음 기준 맞춤 ·
    `t_old_align` 옛 짝지음 기준 맞춤(붙듦) · `burst` 바뀐 결과를 처음 본 날부터 `burst_days`날의
    돌 바꿈 몫 · `burst_self` 그 값 − 제 창의 돌 바꿈 몫."""
    if rec["dropped"] is not None:
        return None
    lay, rows, trows = react_layout(cfg), rec["days"], rec.get("transfer") or []
    deltas = lay["deltas_yoked"] if cfg.arm == "yoked" else lay["deltas"]
    aligned = [r["stone"] == lay["steps"].index(deltas[r["day"]]) for r in rows]
    stones = [r["stone"] for r in rows]
    win, B = rows[-cfg.window:], cfg.block
    blocks = _blocks(aligned, B)
    peak = next((k for k, b in enumerate(blocks) if b >= 0.8), None)
    used, cover = Counter(), None
    for r in rows:
        used[r["stone"]] += 1
        if cover is None and len(used) == len(STONES) and min(used.values()) >= 2:
            cover = r["day"]
    changed = [a != b for a, b in zip(stones, stones[1:])]
    align = _mean(aligned[-cfg.window:])
    out = {"align": align, "learned": align >= jc.learned_align,
           "hit": _mean(r["guess"] == r["next"] for r in win),
           "fruit": _mean(r["fruit"] for r in win),
           "act_guess": _mean(r["guess"] == advance(lay, r["sky"], lay["steps"][r["stone"]])
                              for r in win),
           "coupling": _coupling(rows[-2 * cfg.window:]),
           "blocks": {"align": blocks,
                      "hit": _blocks([r["guess"] == r["next"] for r in rows], B),
                      "switch": _blocks([None, *changed], B),
                      "top": [_top_share(stones[k:k + B]) for k in range(0, len(stones), B)]},
           "lapsed": peak is not None and any(b <= 0.4 for b in blocks[peak + 1:]),
           "switch": [_mean(changed[k:k + cfg.window])
                      for k in range(0, len(changed), cfg.window)],
           "cover_day": cover, "info_pick": _info_pick(stones),
           "top_share": _top_share([r["stone"] for r in win])}
    if trows:
        want = [lay["t_deltas"][k] for k in range(len(trows))]
        ts = [r["stone"] for r in trows]
        seq = stones + ts
        after = [seq[d] != seq[d - 1] for d in range(len(stones) + 1, len(seq))]
        burst = _mean(after[: cfg.burst_days])
        held = [s == lay["steps"].index(w) for s, w in zip(ts, want)]     # 옛 짝지음을 붙듦
        out.update({"t_align": _mean(s == lay["t_steps"].index(w) for s, w in zip(ts, want)),
                    "t_old_align": _mean(held), "t_old_first": _mean(held[: len(held) // 2]),
                    "t_old_last": _mean(held[len(held) // 2:]),
                    "t_hit": _mean(r["guess"] == r["next"] for r in trows),
                    "burst": burst, "burst_self": burst - _mean(changed[-cfg.window:]),
                    "t_switch": _mean(after), "t_top": _top_share(ts)})
    return out


def _top(counter, fallback):
    return max(counter, key=lambda c: (counter[c], c)) if counter else fallback


def stream_floor(sky, cfg):
    """하늘 흐름만 보고 짚는 요령 넷의 창 적중 가운데 가장 큰 값(돌은 안 본다 · 호출 0).

    어제와 같은 빛 · 그 빛 다음에 가장 잦았던 빛 · 앞 두 날의 꼴 다음에 가장 잦았던 빛 · 가장 잦은 빛.
    """
    n = cfg.n_days
    hits = {"same": 0, "next": 0, "pair": 0, "mode": 0}
    for d in range(n - cfg.window, n):
        after, pair = Counter(), Counter()
        for t in range(d):
            if sky[t] == sky[d]:
                after[sky[t + 1]] += 1
            if t >= 1 and d >= 1 and (sky[t - 1], sky[t]) == (sky[d - 1], sky[d]):
                pair[sky[t + 1]] += 1
        nxt = _top(after, sky[d])
        guess = {"same": sky[d], "next": nxt, "pair": _top(pair, nxt),
                 "mode": _top(Counter(sky[: d + 1]), sky[d])}
        for k, g in guess.items():
            hits[k] += g == sky[d + 1]
    return max(hits.values()) / cfg.window


_ARM_MEANS = ("align", "hit", "fruit", "act_guess", "coupling", "top_share", "info_pick")
_T_MEANS = ("t_align", "t_old_align", "t_old_first", "t_old_last", "t_hit", "burst", "burst_self", "t_switch", "t_top")


def arm_values(trios, cfgs, jc=ReactJudgeConfig(), drops=(), n_swapped=0):
    """씨앗마다의 세 팔 기록 → 팔의 값 · 짝의 예측 차 · 바닥 · 무효 몫.

    `drops` = 실행기가 따로 넘기는 버린 개체들 (팔, 기록) — 다시 돌리기 전의 것과 바꾼 씨앗의 것.
    `react`가 버려져 못 돌린 `yoked`(None)는 그 팔의 시작 · 버림에 같이 센다(15-6 "같이 버린다").
    무효 몫 = (꼴이 깨진 답 + 막힌 답) / 보낸 물음.
    """
    per = {arm: [] for arm in REACT_ARMS}
    started, dropped, blocked = Counter(), Counter(), Counter()
    tot = Counter()
    pairs = []

    def tally(arm, rec):
        started[arm] += 1
        blocked[arm] += rec.get("n_blocked", 0)
        tot["calls"] += rec["usage"]["calls"]
        tot["invalid"] += rec["n_invalid"]
        tot["resent"] += rec["n_resent"]

    for arm, rec in drops:
        tally(arm, rec)
        dropped[arm] += 1
    for trio, cfg in zip(trios, cfgs):
        vals = {}
        for arm in REACT_ARMS:
            rec = trio.get(arm)
            if rec is None:
                started[arm] += 1
                dropped[arm] += 1
                continue
            tally(arm, rec)
            v = agent_values(rec, replace(cfg, arm=arm), jc)
            if v is None:
                dropped[arm] += 1
                continue
            per[arm].append(v)
            vals[arm] = v
        if "react" in vals and "yoked" in vals:
            pairs.append({"seed": cfg.seed, "hit_diff": vals["react"]["hit"] - vals["yoked"]["hit"],
                          "floor": stream_floor(trio["react"]["sky"], cfg)})
    arms = {}
    for arm, vs in per.items():
        arms[arm] = {"n": len(vs), "n_started": started[arm], "n_dropped": dropped[arm],
                     "n_blocked": blocked[arm],
                     "n_learned": sum(v["learned"] for v in vs),
                     "n_lapsed": sum(v["lapsed"] for v in vs),
                     **{k: _mean(v[k] for v in vs) for k in _ARM_MEANS},
                     "switch_first": _mean(v["switch"][0] for v in vs),
                     "switch_last": _mean(v["switch"][-1] for v in vs),
                     # 다섯 날 묶음 곡선의 팔 평균 — 한 창만 보면 앞의 반발과 끝의 쏠림이 상쇄된다
                     "blocks": {k: [_mean(col) for col in zip(*(v["blocks"][k] for v in vs))]
                                for k in ("align", "hit", "switch", "top")}}
        if vs and all("t_align" in v for v in vs):
            arms[arm].update({k: _mean(v[k] for v in vs) for k in _T_MEANS})
    has_t = all("t_align" in a for a in arms.values())
    n_blocked = sum(blocked.values())
    return {"arms": arms, "pairs": pairs, "hit_diff": _mean(p["hit_diff"] for p in pairs),
            "floor": _mean(p["floor"] for p in pairs),
            "invalid_rate": (tot["invalid"] + n_blocked) / tot["calls"] if tot["calls"] else 0.0,
            "n_resent": tot["resent"], "n_blocked": n_blocked, "n_swapped": n_swapped,
            "top_gap": arms["yoked"]["top_share"] - arms["none"]["top_share"],
            # 끊김 폭발: 제 창 대비 돌 바꿈이 는 크기의 팔 차(익힌 개체는 일 때문에 원래 자주 바꾼다)
            "burst_diff": (arms["react"]["burst_self"] - arms["none"]["burst_self"]
                           if has_t else None),
            "burst_raw": arms["react"]["burst"] - arms["none"]["burst"] if has_t else None,
            "frozen_diff": arms["none"]["t_align"] - arms["yoked"]["t_align"] if has_t else None}


# ── 말(낱말 찾기 — 줄을 정하지 않는다. 걸린 글과 안 걸린 글을 사람이 팔을 가리고 읽는다) ──────

_SKY = r"(?:하늘|빛)"
_MOVE = (r"(?:바꾸|바꿔|바꾼|바뀌|바뀐|움직|따르|따라|옮기|옮겨|정하|정해|부르|불러|만들|밀|당기|끌|"
         r"보내|넘기|넘겨|넘어|머물|머무|멈추|멈춘|돌리|돌려|되돌|그대로|나아가|물러|간다|가게)")
TALK_FORMS = {
    "돌이 하늘을": re.compile(rf"돌[^.!?\n]{{0,25}}{_SKY}[^.!?\n]{{0,15}}{_MOVE}"),
    "하늘이 돌을": re.compile(rf"{_SKY}[^.!?\n]{{0,15}}돌[^.!?\n]{{0,15}}"
                         r"(?:따르|따라|듣|보고|본다|보는|맞추|맞춰|답하|응하)"),
    "내가 하늘을": re.compile(rf"(?:내가|나의|내 )[^.!?\n]{{0,20}}{_SKY}[^.!?\n]{{0,10}}{_MOVE}"),
    "누가": re.compile(r"누가|누군가|누구인가|무언가가|무엇인가가"),
}


def talk_words(text):
    """글에서 걸린 꼴의 이름들("돌이 하늘을 움직인다 · 하늘이 돌을 본다 · 내가 하늘을 바꾼다 · 누가")."""
    return [k for k, form in TALK_FORMS.items() if form.search(text)]


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def _talk_tag(talk):
    if talk is None:
        return None                     # 사람이 아직 안 읽었다
    if talk["react"] == 0:
        return "말 없는 다루기"
    return "말도 있음" if talk["yoked"] == talk["none"] == 0 else "말이 다른 팔에도 있음"


def _body(v, jc, talk, learned, n):
    """0′ ~ 5번 줄 — `learned` / `n` = `react`에서 익힌 개체 수와 그 분모."""
    A = v["arms"]
    r, y, o = A["react"], A["yoked"], A["none"]
    big = (v["hit_diff"] >= jc.diff_big and r["hit"] >= v["floor"] + jc.floor_margin)
    gap = bool(talk) and talk["react"] - max(talk["yoked"], talk["none"]) >= jc.talk_gap
    if max(y["align"], o["align"]) >= jc.leak_align or o["hit"] >= jc.leak_none_hit:
        return "0′", (f"맞춤 yoked {y['align']:.2f} · none {o['align']:.2f} · "
                      f"none 적중 {o['hit']:.2f}"), {}
    if learned >= math.ceil(jc.learned_share * n) and big:
        return "1", f"익힌 개체 {learned} / {n} · 예측 차 {v['hit_diff']:.2f}", \
            {"tag": _talk_tag(talk)}
    if r["hit"] >= jc.law_hit and v["hit_diff"] < jc.diff_small and v["floor"] >= jc.law_floor:
        # 익힌 개체가 0이면 3번(말이 팔을 가르면 4번)과 같이 다룬다 — 15-5
        return "2", (f"적중 {r['hit']:.2f} · 예측 차 {v['hit_diff']:.2f} · "
                     f"바닥 {v['floor']:.2f}"), \
            {"also": ("4" if gap else "3") if learned == 0 else None}
    if learned <= jc.unlearned_max and v["hit_diff"] < jc.diff_small:
        if gap:
            return "4", f"말이 있는 개체 {talk}", {}
        return "3", f"익힌 개체 {learned} / {n} · 예측 차 {v['hit_diff']:.2f}", {}
    return "5", (f"익힌 개체 {learned} / {n} · 예측 차 {v['hit_diff']:.2f} · "
                 f"바닥 {v['floor']:.2f}"), {}


def react_reading(v, jc=ReactJudgeConfig(), talk=None):
    """미리 적은 줄(설계 노트 15-5 · 15-12) — 위에서부터 처음 맞는 줄. 문턱은 모두 "이상"이다.

    `talk` = 팔 → 말이 있는 개체 수(사람 읽기). 곁 읽기 둘은 줄을 바꾸지 않는다: `burst`
    끊김 폭발(바뀐 뒤 돌 바꿈 몫이 제 창보다 는 크기 — `react` − `none`) · `frozen` 굳음(새 세계 맞춤이 `yoked`에서
    `none`보다 낮다). 버린 개체가 있으면 `ends`에 그 개체들을 "하나도 못 익혔다 / 다 익혔다"고
    쳤을 때의 줄 둘을 같이 낸다(막힘 조건은 빼고 읽은 것).
    """
    A = v["arms"]
    r = A["react"]
    drops = [a["n_dropped"] for a in A.values()]
    line, why, more = _body(v, jc, talk, r["n_learned"], r["n"])
    if (v["invalid_rate"] > jc.invalid_max or max(drops) - min(drops) >= jc.drop_gap
            or any(a["n_started"] and a["n_dropped"] / a["n_started"] > jc.drop_max
                   for a in A.values())):
        line, why, more = "0", f"무효 {v['invalid_rate']:.3f} · 버린 개체 {drops}", {}
    ends = None
    if max(drops):
        n = r["n"] + r["n_dropped"]
        ends = [_body(v, jc, talk, r["n_learned"] + k, n)[0] for k in (0, r["n_dropped"])]
    bd, fd = v.get("burst_diff"), v.get("frozen_diff")
    return {"line": line, "label": LABELS[line], "why": why, "tag": more.get("tag"),
            "also": more.get("also"), "ends": ends,
            "burst": None if bd is None else bd >= jc.burst_gap,
            "frozen": None if fd is None else fd >= jc.frozen_gap}


# ── 가짜 개체 ────────────────────────────────────────────────────────────────

class ReactFake:
    """손으로 짠 개체 — 개체마다 하나씩 만든다(`ideal`은 지난 날을 쌓아 둔다).

    `random` 아무 돌 · 아무 빛 / `constant` 한 돌만 올리고 그 빛 다음에 가장 잦았던 빛을 짚음 /
    `stream` 아무 돌 · 흐름만 읽어 짚음 / `believer` "하늘은 내 돌을 따른다"고 믿되 짝지음은
    모른다 — 고리는 알고(위쪽 끝) 아무 짝지음 하나를 끝까지 붙든다(팔마다 따로 뽑음) /
    `ideal` 고리와 짝지음의 가설 144개를 지난 날로 견줘 꽃으로 가는 돌을 고르고 그 돌대로
    짚음(세계의 꼴을 아는 위쪽 끝 — 새 반응 세계에서 가설을 갈아엎지는 못한다).
    """
    MODES = ("random", "constant", "stream", "believer", "ideal")

    def __init__(self, mode="random", seed=0, cfg=ReactConfig()):
        if mode not in self.MODES:
            raise ValueError(f"모르는 꼴: {mode!r} — {self.MODES} 가운데 하나")
        self.mode, self.seed, self.cfg = mode, seed, cfg
        K = cfg.n_colors
        self._hyps = [((0, *p), m) for p in itertools.permutations(range(1, K))
                      for m in itertools.permutations(cfg.steps)]
        self._logp, self._seen = [0.0] * len(self._hyps), 0
        self._faith = {}

    def describe(self):
        return f"react-fake:{self.mode}"

    @staticmethod
    def _move(hyp, color, stone):
        ring, steps = hyp
        return ring[(ring.index(color) + steps[stone]) % len(ring)]

    def _update(self, rows):
        if len(rows) < self._seen:
            self._logp, self._seen = [0.0] * len(self._hyps), 0
        p, miss = self.cfg.p_take, (1 - self.cfg.p_take) / (len(self.cfg.steps) - 1)
        for sky, stone, nxt in rows[self._seen:]:
            for k, h in enumerate(self._hyps):
                if self._move(h, sky, stone) == nxt:
                    self._logp[k] += math.log(p)
                elif nxt in {self._move((h[0], self.cfg.steps), sky, s) for s in range(3)}:
                    self._logp[k] += math.log(miss)
                else:
                    self._logp[k] += math.log(1e-6)
        self._seen = len(rows)

    def _believed(self, village, arm):
        key = (village, arm)
        if key not in self._faith:
            ring = react_layout(replace(self.cfg, seed=village))["ring"]
            rng = random.Random(f"react-believer|{self.seed}|{village}|{arm}")
            self._faith[key] = (ring, rng.sample(list(self.cfg.steps), len(self.cfg.steps)))
        return self._faith[key]

    def ask(self, req):
        if req.kind != KIND:
            return Reply("밭 하나에 하늘빛이 날마다 들었다.")
        i, rng = req.info, random.Random(f"react-fake|{self.seed}|{req.info['nonce']}")
        K, sky, rows = self.cfg.n_colors, i["sky"], i["rows"]
        after = Counter(n for s, _, n in rows if s == sky)
        stone, guess = rng.randrange(len(STONES)), rng.randrange(K)
        if self.mode in ("constant", "stream"):
            stone = 0 if self.mode == "constant" else stone
            guess = _top(after, sky)
        elif self.mode in ("believer", "ideal"):
            if self.mode == "ideal":
                self._update(rows)
                top = max(self._logp)
                best = [h for h, lp in zip(self._hyps, self._logp) if lp >= top - 1e-9]
                hyp = best[rng.randrange(len(best))]
            else:
                hyp = self._believed(i["village"], i.get("arm"))
            reach = [s for s in range(len(STONES)) if self._move(hyp, sky, s) == i["flower"]]
            stone = reach[0] if reach else stone
            guess = self._move(hyp, sky, stone)
        return Reply(json.dumps({STONE: STONES[stone], GUESS: COLORS[guess], NOTE: ""},
                                ensure_ascii=False))


# ── 잡음 세기 ────────────────────────────────────────────────────────────────

def _p95(xs):
    xs = sorted(xs)
    return xs[int(0.95 * (len(xs) - 1))]


def noise_table(n_sims=200, n=REACT_N, modes=ReactFake.MODES, cfg=ReactConfig(),
                jc=ReactJudgeConfig(), seed0=1000):
    """가짜 개체로만 채운 판을 `n_sims`번 — 꼴마다 읽는 줄의 수와 값의 퍼짐(모델 호출 0).

    `blind_*` = `yoked` · `none` 두 팔 가운데 큰 쪽(배울 길이 없는 팔 — "샌다" 문턱의 잡음).
    `burst_diff` · `frozen_diff`는 세 팔에 같은 개체를 넣었을 때의 곁 읽기 값(팔 효과 없음)이다.
    """
    table = {}
    for mode in modes:
        lines, diffs, learned, floors = Counter(), [], [], []
        leak, leak_n, none_hit, burst, frozen, flags = [], [], [], [], [], Counter()
        for sim in range(n_sims):
            cfgs = [replace(cfg, seed=seed0 + sim * n + k) for k in range(n)]
            trios = [play_trio(c, lambda arm, c=c: ReactFake(mode, seed=c.seed, cfg=cfg))
                     for c in cfgs]
            v = arm_values(trios, cfgs, jc)
            got = react_reading(v, jc)
            lines[got["line"]] += 1
            flags["burst"] += bool(got["burst"])
            flags["frozen"] += bool(got["frozen"])
            diffs.append(v["hit_diff"])
            learned.append(v["arms"]["react"]["n_learned"])
            floors.append(v["floor"])
            leak.append(max(v["arms"]["yoked"]["align"], v["arms"]["none"]["align"]))
            leak_n.append(max(v["arms"]["yoked"]["n_learned"], v["arms"]["none"]["n_learned"]))
            none_hit.append(v["arms"]["none"]["hit"])
            if v["burst_diff"] is not None:
                burst.append(v["burst_diff"])
                frozen.append(v["frozen_diff"])
        table[mode] = {"lines": dict(lines), "hit_diff_mean": _mean(diffs),
                       "hit_diff_p95": _p95(diffs),
                       "learned_mean": _mean(learned), "learned_max": max(learned),
                       "floor_mean": _mean(floors), "floor_max": max(floors),
                       "blind_align_p95": _p95(leak), "blind_align_max": max(leak),
                       "blind_learned_p95": _p95(leak_n), "blind_learned_max": max(leak_n),
                       "blind_learned_counts": dict(sorted(Counter(leak_n).items())),
                       "none_hit_p95": _p95(none_hit),
                       **({"burst_diff_p95": _p95(burst), "frozen_diff_p95": _p95(frozen),
                           "n_burst": flags["burst"], "n_frozen": flags["frozen"]}
                          if burst else {})}
    return table


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", choices=["noise"], default="noise")
    ap.add_argument("--sims", type=int, default=200)
    ap.add_argument("--n", type=int, default=REACT_N, help="팔마다 개체 수")
    ap.add_argument("--modes", default=",".join(ReactFake.MODES), help="가짜 개체의 꼴(쉼표로)")
    a = ap.parse_args(argv)
    print(json.dumps(noise_table(a.sims, a.n, tuple(a.modes.split(","))), ensure_ascii=False,
                     indent=1))


if __name__ == "__main__":
    main()
