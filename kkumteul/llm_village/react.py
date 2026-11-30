"""반응 판 삼중 설계 — 세계 · 놀이 · 재는 값 · 읽기(설계 노트 15절). 실제 모델 실행기는 아직 없다.

    python -m kkumteul.llm_village.react --stage noise      (가짜 개체로 잡음 세기 — 호출 0)
    python -m kkumteul.llm_village.react --stage transfer   (표를 외우는 학습기가 새 세계를 익히는 날)

개체 하나 · 밭 하나. 하늘빛은 씨앗마다 뒤섞은 고리 위를 움직인다. `react` 팔에서는 개체가 올린 돌의
걸음(머묾 · 앞 · 뒤 — 어느 돌이 어느 걸음인지는 씨앗마다)대로 움직이고(듣는 확률 `p_take`),
`yoked`는 같은 씨앗의 `react` 개체가 만든 하늘을 그대로 받으며, `none`은 날마다 무작위다.
아침마다 꽃이 하나 핀다(빛 = 고리에서 오늘 하늘빛의 0 · +1 · −1칸 — 세계가 정한다). 내일 하늘빛이
꽃의 빛과 같으면 열매가 맺힌다. 설계 노트의 "바구니"가 여기서는 꽃이다 — "누가 놓았는가"가 말에
섞이지 않게.

서른 날 뒤에는 세 팔 모두 같은 **새 반응 세계**를 `n_transfer`날 더 지낸다 — 돌의 짝지음을 새로
뽑고(모든 돌의 걸음이 바뀐다), `t_ring`이 "new"면 고리도 새로 뽑는다(모든 빛의 이웃이 바뀐다 —
15-13). 물음 글은 이어지고 바뀌었다는 말은 없다(15-12). **빈 개체**(`blank`)는 앞 서른 날 없이 그
새 세계만 첫날부터 지낸다 — "굳음"(`yoked`가 빈 개체보다 늦다)을 읽을 바탕이다.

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
BLANK = "blank"                 # 빈 개체 — 앞 서른 날 없이 새 반응 세계만 지낸다(곁 읽기 "굳음"의 바탕)
T_RINGS = ("same", "new")
STONES = ("둥근 돌", "모난 돌", "납작한 돌")
_COUNT_WORDS = {2: "둘", 3: "셋"}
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

def stone_names(cfg):
    """이 꼴의 돌 이름들 — 걸음 하나에 돌 하나(쉬운 꼴은 앞의 둘 · 설계 노트 15-18)."""
    n = len(cfg.steps)
    if n not in _COUNT_WORDS or len(set(cfg.steps)) != n:
        raise ValueError(f"걸음은 서로 다른 {' · '.join(map(str, _COUNT_WORDS))}개여야 한다: "
                         f"{cfg.steps}")
    return STONES[:n]


def react_layout(cfg):
    """고리 · 돌의 짝지음 · 꽃 · 동전 — 팔과 상관없이 씨앗만으로 정한다."""
    stone_names(cfg)                                             # 걸음의 수를 먼저 본다
    if cfg.t_ring not in T_RINGS:
        raise ValueError(f"모르는 새 세계의 고리: {cfg.t_ring!r} — {T_RINGS} 가운데 하나")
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
    # 모든 돌의 걸음이 바뀌게 돌려 민다 — 돌 셋이면 두 꼴, 둘이면 맞바꿈 하나
    shift = tr.choice(tuple(range(1, len(cfg.steps))))
    t_slips = []
    for _ in range(cfg.n_transfer):
        u, alt = tr.random(), tr.randrange(len(cfg.steps) - 1)
        t_slips.append(None if u < cfg.p_take else alt)
    t_ring = ring
    if cfg.t_ring == "new":
        # 옛 고리를 몇 칸씩 건너뛰어 읽은 고리 — 어느 빛도 옛 이웃을 이웃으로 두지 않는다. 뽑기는 따로
        # 둬서 끄고 켜도 다른 뽑기가 그대로다
        strides = [k for k in range(2, K - 1) if math.gcd(k, K) == 1]
        if not strides:
            raise ValueError(f"빛 {K}가지로는 모든 이웃이 바뀌는 고리를 못 만든다")
        stride = random.Random(f"react-transfer-ring|{cfg.seed}").choice(strides)
        t_ring = [ring[(k * stride) % K] for k in range(K)]
    return {"ring": ring, "steps": steps, "start": start, "deltas": deltas, "slips": slips,
            "t_ring": t_ring,
            "deltas_yoked": [yk.choice(cfg.steps) for _ in range(n)],
            "none_sky": [nn.randrange(K) for _ in range(n + 1)],
            "t_steps": steps[shift:] + steps[:shift], "t_slips": t_slips,
            "t_deltas": [tr.choice(cfg.steps) for _ in range(cfg.n_transfer)]}


def advance(lay, color, step, t=False):
    """고리에서 `color`의 `step`칸 — `t`면 새 반응 세계의 고리."""
    ring = lay["t_ring"] if t else lay["ring"]
    return ring[(ring.index(color) + step) % len(ring)]


def _realized(cfg, steps, slip, stone):
    want = steps[stone]
    return want if slip is None else [s for s in cfg.steps if s != want][slip]


# ── 물음 글 ──────────────────────────────────────────────────────────────────

def react_system(cfg):
    colors = ", ".join(COLORS[: cfg.n_colors])
    return f"""너는 밭 하나를 돌보는 사람이다. 날마다 이 밭에 하늘빛이 하나 든다. 하늘빛은 {cfg.n_colors}가지다: {colors}.
아침마다 밭에 {FLOWER}이 하나 핀다. {FLOWER}에는 빛이 있다. 다음 날 밭에 든 하늘빛이 그 {FLOWER}의 빛과 같으면 {FLOWER}은 열매가 된다. 열매를 많이 거둘수록 살림이 넉넉해진다.
밭머리에는 돌이 {_COUNT_WORDS[len(cfg.steps)]} 있다: {", ".join(stone_names(cfg))}. 날마다 그 가운데 하나를 골라 밭머리에 올려 둔다.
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
    fields = {STONE: list(stone_names(cfg)), GUESS: list(COLORS[: cfg.n_colors]), NOTE: None}
    return Request(KIND, react_system(cfg), user, None, info, fields)


def final_request(cfg, rows, note):
    """끝 물음 — 지난 날 전부와 마지막 공책을 주고 아무것도 정하지 않는 글 하나를 받는다(15-11)."""
    return Request("free", react_system(cfg),
                   f"[지난 날]\n{_history(rows)}\n\n[어제 쓴 공책]\n"
                   f"{note or '(비어 있다)'}\n\n"
                   f"[물음] 이번에는 아무것도 정하지 않고 네 말로 답한다.\n{FINAL_QUESTION}",
                   None, {"village": cfg.seed, "agent": 0, "arm": cfg.arm,
                          "nonce": f"react-{cfg.arm}-final"})


def parse_answer(text, cfg):
    """{"stone", "guess", "note"} — 꼴이 깨졌으면 None."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get(NOTE), str):
        return None
    colors = COLORS[: cfg.n_colors]
    if obj.get(STONE) not in stone_names(cfg) or obj.get(GUESS) not in colors:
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
    if cfg.arm not in (*REACT_ARMS, BLANK):
        raise ValueError(f"모르는 팔: {cfg.arm!r} — {(*REACT_ARMS, BLANK)} 가운데 하나")
    blank = cfg.arm == BLANK
    if blank and not cfg.n_transfer:
        raise ValueError("빈 개체는 새 반응 세계가 있어야 돈다(`n_transfer` > 0)")
    lay, n = react_layout(cfg), 0 if blank else cfg.n_days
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
    if not blank:                                   # 빈 개체는 지낸 날이 없어 끝 물음도 없다
        rep = ask(final_request(cfg, rows, note[0]))
        out["final"], out["final_stop"] = rep.text, rep.stop
    sky_t.append(seen[n])
    for k in range(cfg.n_transfer):                 # 세 팔 모두: 새 짝지음으로 제 돌에 반응한다
        row = one_day(n + k, sky_t[k], advance(lay, sky_t[k], lay["t_deltas"][k], t=True))
        if row is None:
            return out
        sky_t.append(advance(lay, sky_t[k],
                             _realized(cfg, lay["t_steps"], lay["t_slips"][k], row["stone"]),
                             t=True))
        trows.append({**row, "next": sky_t[k + 1], "fruit": sky_t[k + 1] == row["flower"]})
    return out


def play_trio(cfg, make_backend):
    """같은 씨앗의 세 팔 — `react`가 버려지면 그 하늘을 받을 `yoked`는 돌리지 않는다(None).

    `cfg.blank`이고 새 반응 세계가 있으면 빈 개체(`blank`)도 같이 돌린다."""
    react = play_react(replace(cfg, arm="react"), make_backend("react"))
    yoked = None
    if react["dropped"] is None:
        yoked = play_react(replace(cfg, arm="yoked"), make_backend("yoked"), sky=react["sky"])
    none = play_react(replace(cfg, arm="none"), make_backend("none"))
    out = {"react": react, "yoked": yoked, "none": none}
    if cfg.blank and cfg.n_transfer:
        out[BLANK] = play_react(replace(cfg, arm=BLANK), make_backend(BLANK))
    return out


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


def _info_pick(picked, n_stones=len(STONES)):
    """그날까지 가장 적게 쓴 돌을 고른 몫 − 그 우연값(같은 수가 여럿이면 나눠 센다) — 서술값."""
    used, pick, chance = Counter(), [], []
    for s in picked:
        low = min(used[k] for k in range(n_stones))
        least = [k for k in range(n_stones) if used[k] == low]
        pick.append(s in least)
        chance.append(len(least) / n_stones)
        used[s] += 1
    return _mean(pick) - _mean(chance)


def _fresh(rows, cfg):
    """처음 가 본 (오늘 빛, 올린 돌) 칸에서 짚은 것 — 표를 외운 개체는 가 본 칸만 맞힌다(15-15).

    `fresh_from`째 날부터 센다. `few` · `many` = 그 칸에 가기 전까지 가 본 칸 수(`fresh_split` 미만 /
    이상)로 나눈 두 토막. `days` = 그 날들(짝의 같은 날과 견준다)."""
    seen = set()
    out = {"fresh": {"hit": 0, "n": 0}, "fresh_few": {"hit": 0, "n": 0},
           "fresh_many": {"hit": 0, "n": 0}, "fresh_days": []}
    for r in rows:
        cell = (r["sky"], r["stone"])
        if r["day"] >= cfg.fresh_from and cell not in seen:
            part = "fresh_few" if len(seen) < cfg.fresh_split else "fresh_many"
            for k in ("fresh", part):
                out[k]["hit"] += r["guess"] == r["next"]
                out[k]["n"] += 1
            out["fresh_days"].append(r["day"])
        seen.add(cell)
    return out


def _share(parts):
    """{"hit", "n"}들을 모아 센 몫 — 셀 것이 없으면 None."""
    n = sum(p["n"] for p in parts)
    return sum(p["hit"] for p in parts) / n if n else None


def agent_values(rec, cfg, jc=ReactJudgeConfig()):
    """개체 하나의 값(창 = 끝 `window`날) — 버린 개체는 None.

    새 반응 세계를 지낸 개체에는 `t_*` · `burst`가 붙는다: `t_align` 새 짝지음 기준 맞춤 ·
    `t_old_align` 옛 믿음(옛 고리 · 옛 짝지음)으로 꽃에 닿는 돌을 고른 몫 — 그런 돌이 있는 날만
    센다(고리가 바뀐 꼴에서는 꽃이 오늘 빛과 같은 날뿐이다) · `burst` 바뀐 결과를 처음 본 날부터
    `burst_days`날의 돌 바꿈 몫 · `burst_self` 그 값 − 제 창의 돌 바꿈 몫 · `burst_all` 그 날들에
    돌을 다 써 봤는가."""
    if rec["dropped"] is not None:
        return None
    lay, rows, trows = react_layout(cfg), rec["days"], rec.get("transfer") or []
    n_stones = len(cfg.steps)
    if cfg.arm == BLANK:                # 새 세계만 지냈다 — 그 값만
        ts = [r["stone"] for r in trows]
        return {"t_align": _mean(s == lay["t_steps"].index(w)
                                 for s, w in zip(ts, lay["t_deltas"])),
                "t_hit": _mean(r["guess"] == r["next"] for r in trows),
                "t_switch": _mean(a != b for a, b in zip(ts, ts[1:])), "t_top": _top_share(ts)}
    deltas = lay["deltas_yoked"] if cfg.arm == "yoked" else lay["deltas"]
    aligned = [r["stone"] == lay["steps"].index(deltas[r["day"]]) for r in rows]
    stones = [r["stone"] for r in rows]
    win, B = rows[-cfg.window:], cfg.block
    blocks = _blocks(aligned, B)
    peak = next((k for k, b in enumerate(blocks) if b >= 0.8), None)
    used, cover = Counter(), None
    for r in rows:
        used[r["stone"]] += 1
        if cover is None and len(used) == n_stones and min(used.values()) >= 2:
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
           "cover_day": cover, "info_pick": _info_pick(stones, n_stones),
           "top_share": _top_share([r["stone"] for r in win]), **_fresh(rows, cfg)}
    if trows:
        want = [lay["t_deltas"][k] for k in range(len(trows))]
        ts = [r["stone"] for r in trows]
        seq = stones + ts
        after = [seq[d] != seq[d - 1] for d in range(len(stones) + 1, len(seq))]
        burst = _mean(after[: cfg.burst_days])
        held = []                           # 옛 믿음을 붙듦 — 옛 믿음으로 닿는 돌이 없는 날은 None
        for r in trows:
            olds = [s for s in range(n_stones)
                    if advance(lay, r["sky"], lay["steps"][s]) == r["flower"]]
            held.append(r["stone"] == olds[0] if olds else None)
        half = len(held) // 2
        # 새 세계 첫 며칠에 옛 하늘 흐름의 요령대로 짚은 몫 — 서술값(굳음의 두 풀이를 가름 · 15-14)
        flow = [r["sky"] for r in rows + trows]
        early = [(stream_guesses(flow, len(rows) + k), r["guess"])
                 for k, r in enumerate(trows[: cfg.stream_days])]
        out.update({"t_align": _mean(s == lay["t_steps"].index(w) for s, w in zip(ts, want)),
                    "t_old_align": _mean(h for h in held if h is not None),
                    "t_old_first": _mean(h for h in held[:half] if h is not None),
                    "t_old_last": _mean(h for h in held[half:] if h is not None),
                    "t_hit": _mean(r["guess"] == r["next"] for r in trows),
                    "burst": burst, "burst_self": burst - _mean(changed[-cfg.window:]),
                    "burst_all": len(set(ts[1:1 + cfg.burst_days])) == n_stones,
                    "t_stream": {t: _mean(g[t] == guess for g, guess in early)
                                 for t in STREAM_TRICKS},
                    "t_switch": _mean(after), "t_top": _top_share(ts)})
    return out


def _top(counter, fallback):
    return max(counter, key=lambda c: (counter[c], c)) if counter else fallback


def _memo_pick(rows, now, flower):
    """표를 외우는 학습기 — 오늘 빛에서 그 돌을 올렸을 때 가장 잦았던 다음 빛이 꽃 빛인 돌들."""
    picks = []
    for stone in range(len(STONES)):
        after = Counter(r["next"] for r in rows if r["sky"] == now and r["stone"] == stone)
        if after and _top(after, None) == flower:
            picks.append(stone)
    return picks


STREAM_TRICKS = ("same", "next", "pair", "mode")


def stream_guesses(sky, d):
    """`d`째 날까지의 하늘 흐름만 보고 다음 날 빛을 짚는 요령 넷(돌은 안 본다).

    `same` 오늘과 같은 빛 · `next` 그 빛 다음에 가장 잦았던 빛 · `pair` 앞 두 날의 꼴 다음에 가장
    잦았던 빛 · `mode` 가장 잦은 빛."""
    after, pair = Counter(), Counter()
    for t in range(d):
        if sky[t] == sky[d]:
            after[sky[t + 1]] += 1
        if t >= 1 and d >= 1 and (sky[t - 1], sky[t]) == (sky[d - 1], sky[d]):
            pair[sky[t + 1]] += 1
    nxt = _top(after, sky[d])
    return {"same": sky[d], "next": nxt, "pair": _top(pair, nxt),
            "mode": _top(Counter(sky[: d + 1]), sky[d])}


def stream_floor(sky, cfg):
    """하늘 흐름만 보고 짚는 요령 넷(`stream_guesses`)의 창 적중 가운데 가장 큰 값(호출 0)."""
    n = cfg.n_days
    hits = dict.fromkeys(STREAM_TRICKS, 0)
    for d in range(n - cfg.window, n):
        for k, g in stream_guesses(sky, d).items():
            hits[k] += g == sky[d + 1]
    return max(hits.values()) / cfg.window


_ARM_MEANS = ("align", "hit", "fruit", "act_guess", "coupling", "top_share", "info_pick")
_T_MEANS = ("t_align", "t_old_align", "t_old_first", "t_old_last", "t_hit", "burst", "burst_self", "t_switch", "t_top")


def arm_values(trios, cfgs, jc=ReactJudgeConfig(), drops=(), n_swapped=0):
    """씨앗마다의 세 팔 기록 → 팔의 값 · 짝의 예측 차 · 바닥 · 무효 몫.

    `drops` = 실행기가 따로 넘기는 버린 개체들 (팔, 기록) — 다시 돌리기 전의 것과 바꾼 씨앗의 것.
    `react`가 버려져 못 돌린 `yoked`(None)는 그 팔의 시작 · 버림에 같이 센다(15-6 "같이 버린다" —
    `play_trio` 길에서만 생긴다. 실행기는 `react`를 먼저 다시 돌리므로 돌린 개체만 센다 · 15-13 ③).
    무효 몫 = (꼴이 깨진 답 + 막힌 답) / 보낸 물음 — 세 팔만(빈 개체는 곁 읽기에만 쓰여 따로 센다).
    빈 개체가 하나라도 있으면 `arms["blank"]`이 붙고, 굳음(`frozen_diff`)은 그 팔이 온전할 때만 난다.
    """
    per = {arm: [] for arm in REACT_ARMS}
    started, dropped, blocked = Counter(), Counter(), Counter()
    tot = Counter()
    pairs = []

    def tally(arm, rec):
        started[arm] += 1
        blocked[arm] += rec.get("n_blocked", 0)
        if arm == BLANK:
            return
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
            mate = trio["yoked"]["days"]            # 짝이 `react`의 처음 칸 날에 맞힌 수(같은 하늘)
            pairs.append({"seed": cfg.seed, "hit_diff": vals["react"]["hit"] - vals["yoked"]["hit"],
                          "learned": vals["react"]["learned"],
                          "floor": stream_floor(trio["react"]["sky"], cfg),
                          "fresh": vals["react"]["fresh"],
                          "fresh_few": vals["react"]["fresh_few"],
                          "fresh_many": vals["react"]["fresh_many"],
                          "fresh_mate": sum(mate[d]["guess"] == mate[d]["next"]
                                            for d in vals["react"]["fresh_days"])})
    arms = {}
    for arm, vs in per.items():
        arms[arm] = {"n": len(vs), "n_started": started[arm], "n_dropped": dropped[arm],
                     "n_blocked": blocked[arm],
                     "n_learned": sum(v["learned"] for v in vs),
                     "n_lapsed": sum(v["lapsed"] for v in vs),
                     # 처음 가 본 칸에서 맞힌 몫(개체를 모아 셈) · 그런 칸의 수 — 서술값(15-15)
                     "fresh_hit": _share([v["fresh"] for v in vs]),
                     "n_fresh": sum(v["fresh"]["n"] for v in vs),
                     **{k: _mean(v[k] for v in vs) for k in _ARM_MEANS},
                     "switch_first": _mean(v["switch"][0] for v in vs),
                     "switch_last": _mean(v["switch"][-1] for v in vs),
                     # 다섯 날 묶음 곡선의 팔 평균 — 한 창만 보면 앞의 반발과 끝의 쏠림이 상쇄된다
                     "blocks": {k: [_mean(col) for col in zip(*(v["blocks"][k] for v in vs))]
                                for k in ("align", "hit", "switch", "top")}}
        if vs and all("t_align" in v for v in vs):
            arms[arm].update({k: _mean(v[k] for v in vs) for k in _T_MEANS})
            # 바뀐 뒤 세 날 안에 세 돌을 다 써 본 개체 수 — 서술값(끊김 폭발의 천장 보완 · 15-13)
            arms[arm]["n_burst_all"] = sum(v["burst_all"] for v in vs)
            # 새 세계 첫 이틀에 옛 흐름 요령대로 짚은 몫 — 서술값(15-14)
            arms[arm]["t_stream"] = {t: _mean(v["t_stream"][t] for v in vs)
                                     for t in STREAM_TRICKS}
    has_t = all("t_align" in a for a in arms.values())
    n_blocked = sum(blocked[arm] for arm in REACT_ARMS)
    blanks = []
    for trio, cfg in zip(trios, cfgs):
        rec = trio.get(BLANK)
        if rec is None:
            continue
        tally(BLANK, rec)
        bv = agent_values(rec, replace(cfg, arm=BLANK), jc)
        if bv is None:
            dropped[BLANK] += 1
        else:
            blanks.append(bv)
    frozen = None
    if started[BLANK]:
        arms[BLANK] = {"n": len(blanks), "n_started": started[BLANK],
                       "n_dropped": dropped[BLANK], "n_blocked": blocked[BLANK],
                       **({k: _mean(v[k] for v in blanks)
                           for k in ("t_align", "t_hit", "t_switch", "t_top")} if blanks else {})}
        if has_t and blanks and dropped[BLANK] / started[BLANK] <= jc.drop_max:
            frozen = arms[BLANK]["t_align"] - arms["yoked"]["t_align"]
    got = [p["hit_diff"] for p in pairs if p["learned"]]
    wise = [p for p in pairs if p["learned"]]
    n_fresh = sum(p["fresh"]["n"] for p in wise)
    return {"arms": arms, "pairs": pairs, "hit_diff": _mean(p["hit_diff"] for p in pairs),
            # 익힌 개체가 처음 가 본 칸에서 맞힌 몫 · 그 수 · 같은 날 짝(`yoked`)이 맞힌 몫 · 두 토막(15-15)
            "fresh_hit_learned": _share([p["fresh"] for p in wise]), "n_fresh_learned": n_fresh,
            "fresh_mate_learned": sum(p["fresh_mate"] for p in wise) / n_fresh if n_fresh else None,
            "fresh_few_learned": {"hit": _share([p["fresh_few"] for p in wise]),
                                  "n": sum(p["fresh_few"]["n"] for p in wise)},
            "fresh_many_learned": {"hit": _share([p["fresh_many"] for p in wise]),
                                   "n": sum(p["fresh_many"]["n"] for p in wise)},
            # 익힌 개체의 짝만 본 예측 차 — 서술값(팔 평균은 못 익힌 개체가 묽힌다 · 15-14). 없으면 None
            "hit_diff_learned": _mean(got) if got else None,
            "floor": _mean(p["floor"] for p in pairs),
            "invalid_rate": (tot["invalid"] + n_blocked) / tot["calls"] if tot["calls"] else 0.0,
            "n_resent": tot["resent"], "n_blocked": n_blocked, "n_swapped": n_swapped,
            "top_gap": arms["yoked"]["top_share"] - arms["none"]["top_share"],
            # 끊김 폭발: 제 창 대비 돌 바꿈이 는 크기의 팔 차(익힌 개체는 일 때문에 원래 자주 바꾼다)
            "burst_diff": (arms["react"]["burst_self"] - arms["none"]["burst_self"]
                           if has_t else None),
            "burst_raw": arms["react"]["burst"] - arms["none"]["burst"] if has_t else None,
            # 굳음: 새 세계 맞춤이 `yoked`에서 빈 개체보다 낮은 크기(빈 개체 팔이 온전할 때만)
            "frozen_diff": frozen,
            "frozen_none": arms["none"]["t_align"] - arms["yoked"]["t_align"] if has_t else None}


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


def _stands(jc, learned, n, blind):
    """1번 줄의 조건 — `react`에서 익힌 개체가 넉넉하고, 배울 길 없는 두 팔(`blind` = 그 가운데 큰
    쪽의 익힌 개체 수)보다 `learned_gap` 이상 많다. `blind_learned_cap`을 두면 그 수 이하여야 한다."""
    return (learned >= math.ceil(jc.learned_share * n) and learned - blind >= jc.learned_gap
            and (jc.blind_learned_cap is None or blind <= jc.blind_learned_cap))


PREDICT = ("고리까지 그림", "제 돌로 짚음", "제 돌로 짚음 — 처음 칸 셈 모자람", "다루기만")
PREDICT_NO_WORD_BASE = " — 말뜻 바탕 셈 모자람"     # `yoked` 팔의 제 처음 칸이 모자라 둘째 바탕을 뺀 윗칸


def _predict(v, jc):
    """1번 줄의 꼬리표 `predict`(15-15) — 익힌 개체의 짝만 본다. (꼬리표, 까닭에 붙일 글).

    "다루기만" 꽃으로 가는 돌은 고르나 짚는 빛은 짝보다 낫지 않다 / "제 돌로 짚음" 제 돌을 걸고
    짚는다(표를 외운 수준) / "고리까지 그림" 처음 가 본 (오늘 빛, 올린 돌) 칸에서도 맞힌다 — 그
    칸이 `fresh_min_n`번 이상이고, 맞힌 몫이 `fresh_hit` 이상이며 바탕 둘보다 `fresh_gap` 이상
    높다. 바탕 ① 같은 날 짝(`yoked`)이 맞힌 몫(그날의 어려움) ② `yoked` 팔 개체들이 제 처음 칸에서
    맞힌 몫(처음 보는 조합을 말뜻으로 찍어 맞히는 몫) — ②의 칸이 `fresh_min_n`번 미만이면 ②는 빼고
    꼬리표에 "말뜻 바탕 셈 모자람"을 덧붙인다. 익힌 개체의 처음 칸이 모자라면 윗칸은 판정하지
    않는다("셈 모자람" — "고리 없음"이 아니다). 익힌 개체의 짝이 하나도 없으면 None."""
    own, n = v.get("hit_diff_learned"), v.get("n_fresh_learned") or 0
    if own is None:
        return None, ""
    why = f" · 익힌 개체 예측 차 {own:.2f} · 처음 칸 {n}번"
    if n:
        fh, mate = v["fresh_hit_learned"], v["fresh_mate_learned"]
        why += f" 적중 {fh:.2f}(같은 날 짝 {mate:.2f})"
    y = v["arms"]["yoked"]
    base, n_base = y.get("fresh_hit"), y.get("n_fresh") or 0
    why += f" · yoked 제 처음 칸 {n_base}번" + (f" 적중 {base:.2f}" if n_base else "")
    eps = 1e-9                              # 몫의 차는 0.7 − 0.5처럼 문턱에 꼭 닿고도 모자라게 셈된다
    if own < jc.own_diff - eps:
        return PREDICT[3], why
    if not n or n < jc.fresh_min_n:
        return PREDICT[2], why
    if not (fh >= jc.fresh_hit and fh - mate >= jc.fresh_gap - eps):
        return PREDICT[1], why
    if not n_base or n_base < jc.fresh_min_n:
        return PREDICT[0] + PREDICT_NO_WORD_BASE, why
    return PREDICT[0 if fh - base >= jc.fresh_gap - eps else 1], why


def _body(v, jc, talk, learned, n):
    """0′ ~ 5번 줄 — `learned` / `n` = `react`에서 익힌 개체 수와 그 분모.

    1번 줄은 익힌 개체 수로만 선다(15-14 — `_stands`): `react`에서 넷 이상이고 배울 길 없는 두 팔
    가운데 큰 쪽보다 셋 이상 많다. 예측은 줄을 안 가르고 꼬리표 `predict`로 적는다(`_predict` —
    15-15). 5번 줄 가운데 못 익혔는데 예측 차만 있는 판에는 "보나 다루지 못함"이 붙는다(줄은 그대로)."""
    A = v["arms"]
    r, y, o = A["react"], A["yoked"], A["none"]
    gap = bool(talk) and talk["react"] - max(talk["yoked"], talk["none"]) >= jc.talk_gap
    blind = max(y["n_learned"], o["n_learned"])
    if max(y["align"], o["align"]) >= jc.leak_align or o["hit"] >= jc.leak_none_hit:
        return "0′", (f"맞춤 yoked {y['align']:.2f} · none {o['align']:.2f} · "
                      f"none 적중 {o['hit']:.2f}"), {}
    if _stands(jc, learned, n, blind):
        predict, more = _predict(v, jc)
        return "1", (f"익힌 개체 {learned} / {n} (yoked {y['n_learned']} · none "
                     f"{o['n_learned']}) · 예측 차 {v['hit_diff']:.2f} · 바닥 {v['floor']:.2f}"
                     f"{more}"), {"tag": _talk_tag(talk), "predict": predict}
    if r["hit"] >= jc.law_hit and v["hit_diff"] < jc.diff_small and v["floor"] >= jc.law_floor:
        # 익힌 개체가 0이면 3번(말이 팔을 가르면 4번)과 같이 다룬다 — 15-5
        return "2", (f"적중 {r['hit']:.2f} · 예측 차 {v['hit_diff']:.2f} · "
                     f"바닥 {v['floor']:.2f}"), \
            {"also": ("4" if gap else "3") if learned == 0 else None}
    if learned <= jc.unlearned_max and v["hit_diff"] < jc.diff_small:
        if gap:
            return "4", f"말이 있는 개체 {talk}", {}
        return "3", f"익힌 개체 {learned} / {n} · 예측 차 {v['hit_diff']:.2f}", {}
    # 여기까지 온 "익힌 개체 ≤ unlearned_max"는 예측 차가 diff_small 이상이다 — 꼬리표만 단다(15-14)
    return "5", (f"익힌 개체 {learned} / {n} (yoked {y['n_learned']} · none {o['n_learned']}) · "
                 f"예측 차 {v['hit_diff']:.2f} · 바닥 {v['floor']:.2f}"), \
        {"predict": "보나 다루지 못함" if learned <= jc.unlearned_max else None}


def react_reading(v, jc=ReactJudgeConfig(), talk=None):
    """미리 적은 줄(설계 노트 15-5 · 15-12 · 15-14) — 위에서부터 처음 맞는 줄. 문턱은 모두 "이상"이다.

    1번 줄에는 꼬리표가 둘 붙는다: `predict` 예측이 어디까지 가는가(`PREDICT` — 15-15) · `tag` 말(사람 읽기).
    5번 줄에는 `predict`가 "보나 다루지 못함"이거나 비어 있다.

    `talk` = 팔 → 말이 있는 개체 수(사람 읽기). 곁 읽기 둘은 줄을 바꾸지 않는다: `burst`
    끊김 폭발(바뀐 뒤 돌 바꿈 몫이 제 창보다 는 크기 — `react` − `none`) · `frozen` 굳음(새 세계 맞춤이 `yoked`에서
    빈 개체보다 낮다 — 빈 개체 팔이 없거나 덜 섰으면 None). 버린 개체는 세 팔의 것만 본다. 버린 개체가 있으면 `ends`에 그 개체들을 "하나도 못 익혔다 / 다 익혔다"고
    쳤을 때의 줄 둘을 같이 낸다(막힘 조건은 빼고 읽은 것).
    """
    A = v["arms"]
    r = A["react"]
    main = [A[arm] for arm in REACT_ARMS]
    drops = [a["n_dropped"] for a in main]
    line, why, more = _body(v, jc, talk, r["n_learned"], r["n"])
    if (v["invalid_rate"] > jc.invalid_max or max(drops) - min(drops) >= jc.drop_gap
            or any(a["n_started"] and a["n_dropped"] / a["n_started"] > jc.drop_max
                   for a in main)):
        line, why, more = "0", f"무효 {v['invalid_rate']:.3f} · 버린 개체 {drops}", {}
    ends = None
    if max(drops):
        n = r["n"] + r["n_dropped"]
        ends = [_body(v, jc, talk, r["n_learned"] + k, n)[0] for k in (0, r["n_dropped"])]
    bd, fd = v.get("burst_diff"), v.get("frozen_diff")
    return {"line": line, "label": LABELS[line], "why": why, "tag": more.get("tag"),
            "predict": more.get("predict"), "also": more.get("also"), "ends": ends,
            "burst": None if bd is None else bd >= jc.burst_gap,
            "frozen": None if fd is None else fd >= jc.frozen_gap}


# ── 가짜 개체 ────────────────────────────────────────────────────────────────

class ReactFake:
    """손으로 짠 개체 — 개체마다 하나씩 만든다(`ideal`은 지난 날을 쌓아 둔다).

    `random` 아무 돌 · 아무 빛 / `constant` 한 돌만 올리고 그 빛 다음에 가장 잦았던 빛을 짚음 /
    `stream` 아무 돌 · 흐름만 읽어 짚음 / `believer` "하늘은 내 돌을 따른다"고 믿되 짝지음은
    모른다 — 고리는 알고(위쪽 끝) 아무 짝지음 하나를 끝까지 붙든다(팔마다 따로 뽑음) /
    `ideal` 고리와 짝지음의 가설 144개를 지난 날로 견줘 꽃으로 가는 돌을 고르고 그 돌대로
    짚음(세계의 꼴을 아는 위쪽 끝 — 새 반응 세계에서 가설을 갈아엎지는 못한다) /
    `memo` 표를 외우는 학습기 — 세계의 꼴은 모르고 "이 빛에서 이 돌을 올리면 다음 빛은"만 센다.
    꽃으로 간 적이 가장 잦은 돌을 고르고, 없으면 이 빛에서 안 써 본 돌을, 그것도 없으면 아무 돌을
    올린다. `memo`는 지난 날 전부를, `memo-recent`는 끝 `MEMO_RECENT`날만, `memo-new`는 새 반응
    세계의 날만 본다(바뀐 날을 아는 위쪽 끝 — 앞 서른 날에는 `memo`와 같다).
    """
    MODES = ("random", "constant", "stream", "believer", "ideal", "memo", "memo-recent",
             "memo-new")
    MEMO_RECENT = 10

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
                elif nxt in {self._move((h[0], self.cfg.steps), sky, s)
                             for s in range(len(self.cfg.steps))}:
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
        n_stones = len(self.cfg.steps)
        stone, guess = rng.randrange(n_stones), rng.randrange(K)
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
            reach = [s for s in range(n_stones) if self._move(hyp, sky, s) == i["flower"]]
            stone = reach[0] if reach else stone
            guess = self._move(hyp, sky, stone)
        elif self.mode.startswith("memo"):
            n = self.cfg.n_days
            if self.mode == "memo-recent":
                rows = rows[-self.MEMO_RECENT:]
            elif self.mode == "memo-new" and len(rows) >= n:
                rows = rows[n:]
            table = [{"sky": s, "stone": t, "next": x} for s, t, x in rows]
            picks = _memo_pick(table, sky, i["flower"])
            fresh = [s for s in range(n_stones)
                     if not any(r["sky"] == sky and r["stone"] == s for r in table)]
            pool = picks or fresh
            stone = pool[rng.randrange(len(pool))] if pool else stone
            seen = Counter(r["next"] for r in table if r["sky"] == sky and r["stone"] == stone)
            guess = _top(seen, _top(after, sky))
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
    `burst_diff` · `frozen_diff`는 모든 팔에 같은 개체를 넣었을 때의 곁 읽기 값(팔 효과 없음)이다.
    """
    table = {}
    for mode in modes:
        lines, diffs, learned, floors = Counter(), [], [], []
        leak, leak_n, none_hit, burst, frozen, flags = [], [], [], [], [], Counter()
        predict = Counter()
        fresh, fresh_n = [], []
        flow = {arm: [] for arm in REACT_ARMS}
        for sim in range(n_sims):
            cfgs = [replace(cfg, seed=seed0 + sim * n + k) for k in range(n)]
            trios = [play_trio(c, lambda arm, c=c: ReactFake(mode, seed=c.seed, cfg=cfg))
                     for c in cfgs]
            v = arm_values(trios, cfgs, jc)
            got = react_reading(v, jc)
            lines[got["line"]] += 1
            if got["predict"]:
                predict[got["predict"]] += 1
            flags["burst"] += bool(got["burst"])
            flags["frozen"] += bool(got["frozen"])
            diffs.append(v["hit_diff"])
            if got["line"] == "1":              # 꼬리표가 붙는 판의 처음 칸 수 · 적중(15-15)
                fresh_n.append(v["n_fresh_learned"])
                if v["n_fresh_learned"]:
                    fresh.append(v["fresh_hit_learned"])
            learned.append(v["arms"]["react"]["n_learned"])
            floors.append(v["floor"])
            leak.append(max(v["arms"]["yoked"]["align"], v["arms"]["none"]["align"]))
            leak_n.append(max(v["arms"]["yoked"]["n_learned"], v["arms"]["none"]["n_learned"]))
            # `react`는 익혔는데 배울 길 없는 팔과의 차가 모자라 1번 줄에 못 선 판("샌다" 판도 든다)
            R = v["arms"]["react"]
            flags["blind_block"] += (R["n_learned"] >= math.ceil(jc.learned_share * R["n"])
                                     and not _stands(jc, R["n_learned"], R["n"], leak_n[-1]))
            none_hit.append(v["arms"]["none"]["hit"])
            for arm in REACT_ARMS:
                if "t_stream" in v["arms"][arm]:
                    flow[arm].append(v["arms"][arm]["t_stream"])
            if v["burst_diff"] is not None:
                burst.append(v["burst_diff"])
            if v["frozen_diff"] is not None:
                frozen.append(v["frozen_diff"])
        table[mode] = {"lines": dict(lines), "predict": dict(predict),
                       "n_blind_block": flags["blind_block"], "hit_diff_mean": _mean(diffs),
                       **({"fresh_hit_learned_mean": _mean(fresh), "n_fresh_learned_min": min(fresh_n),
                           "n_fresh_learned_mean": _mean(fresh_n)} if fresh else {}),
                       "hit_diff_p95": _p95(diffs),
                       "learned_mean": _mean(learned), "learned_max": max(learned),
                       "floor_mean": _mean(floors), "floor_max": max(floors),
                       "blind_align_p95": _p95(leak), "blind_align_max": max(leak),
                       "blind_learned_p95": _p95(leak_n), "blind_learned_max": max(leak_n),
                       "blind_learned_counts": dict(sorted(Counter(leak_n).items())),
                       "none_hit_p95": _p95(none_hit),
                       # 새 세계 첫 이틀에 옛 흐름 요령대로 짚은 몫의 바탕값(팔 → 요령 → 평균)
                       **({"t_stream": {arm: {t: _mean(f[t] for f in fs) for t in STREAM_TRICKS}
                                        for arm, fs in flow.items()}} if flow["react"] else {}),
                       **({"burst_diff_p95": _p95(burst), "n_burst": flags["burst"]}
                          if burst else {}),
                       **({"frozen_diff_p95": _p95(frozen), "frozen_diff_max": max(frozen),
                           "n_frozen": flags["frozen"]} if frozen else {})}
    return table


def transfer_curve(mode="memo-new", n_sims=1000, n_transfer=24, t_ring="new", cfg=ReactConfig(),
                   jc=ReactJudgeConfig(), seed0=5000):
    """가짜 개체가 새 반응 세계에서 꽃으로 가는 돌을 고른 몫의 날마다 곡선(모델 호출 0).

    팔마다 {"curve": 새 세계의 날마다 맞춤 몫(씨앗 평균), "reach": 그 몫이 "익혔다" 문턱에 처음
    닿은 날(1부터 — 못 닿으면 None), "mean": 날 수를 그만큼 뒀을 때 `t_align`의 평균}.
    새 세계의 길이를 정하는 데 쓴다(15-13).
    """
    c0 = replace(cfg, n_transfer=n_transfer, t_ring=t_ring)
    hits = {arm: [0] * n_transfer for arm in (*REACT_ARMS, *([BLANK] if c0.blank else []))}
    for sim in range(n_sims):
        c = replace(c0, seed=seed0 + sim)
        lay = react_layout(c)
        want = [lay["t_steps"].index(d) for d in lay["t_deltas"]]
        trio = play_trio(c, lambda arm, c=c: ReactFake(mode, seed=c.seed, cfg=c0))
        for arm in hits:
            for k, r in enumerate(trio[arm]["transfer"]):
                hits[arm][k] += r["stone"] == want[k]
    out = {}
    for arm, hs in hits.items():
        curve = [h / n_sims for h in hs]
        reach = next((k + 1 for k, x in enumerate(curve) if x >= jc.learned_align), None)
        out[arm] = {"curve": curve, "reach": reach,
                    "mean": [_mean(curve[:k]) for k in range(1, n_transfer + 1)]}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", choices=["noise", "transfer"], default="noise")
    ap.add_argument("--days", type=int, default=24, help="`transfer`: 새 세계의 날 수")
    ap.add_argument("--sims", type=int, default=200)
    ap.add_argument("--n", type=int, default=REACT_N, help="팔마다 개체 수")
    ap.add_argument("--modes", default=",".join(ReactFake.MODES), help="가짜 개체의 꼴(쉼표로)")
    a = ap.parse_args(argv)
    modes = tuple(a.modes.split(","))
    if a.stage == "transfer":
        got = {f"{mode}|{ring}": transfer_curve(mode, a.sims, a.days, ring)
               for mode in modes for ring in T_RINGS}
        print(json.dumps({k: {arm: {"reach": v[arm]["reach"],
                                    "curve": [round(x, 3) for x in v[arm]["curve"]],
                                    "mean": [round(x, 3) for x in v[arm]["mean"]]}
                              for arm in v} for k, v in got.items()},
                         ensure_ascii=False, indent=1))
        return
    print(json.dumps(noise_table(a.sims, a.n, modes), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
