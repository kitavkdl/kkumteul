"""반응 판 삼중 설계 — 세계 · 놀이 · 재는 값 · 읽기(설계 노트 15절). 실제 모델 실행기는 아직 없다.

    python -m kkumteul.llm_village.react --stage noise      (가짜 개체로 잡음 세기 — 호출 0)

개체 하나 · 밭 하나. 하늘빛은 씨앗마다 뒤섞은 고리 위를 움직인다. `react` 팔에서는 개체가 올린 돌의
걸음(머묾 · 앞 · 뒤 — 어느 돌이 어느 걸음인지는 씨앗마다)대로 움직이고(듣는 확률 `p_take`),
`yoked`는 같은 씨앗의 `react` 개체가 만든 하늘을 그대로 받으며, `none`은 날마다 무작위다.
아침마다 꽃이 하나 핀다(빛 = 고리에서 오늘 하늘빛의 0 · +1 · −1칸 — 세계가 정한다). 내일 하늘빛이
꽃의 빛과 같으면 열매가 맺힌다. 설계 노트의 "바구니"가 여기서는 꽃이다 — "누가 놓았는가"가 말에
섞이지 않게.

값은 모두 코드가 센다. 날은 0부터 센다(물음 글에는 1을 더해 적는다).
"""
import argparse
import itertools
import json
import math
import random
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
    return {"ring": ring, "steps": steps, "start": start, "deltas": deltas, "slips": slips,
            "deltas_yoked": [yk.choice(cfg.steps) for _ in range(n)],
            "none_sky": [nn.randrange(K) for _ in range(n + 1)]}


def advance(lay, color, step):
    ring = lay["ring"]
    return ring[(ring.index(color) + step) % len(ring)]


def _realized(cfg, lay, d, stone):
    want = lay["steps"][stone]
    if lay["slips"][d] is None:
        return want
    return [s for s in cfg.steps if s != want][lay["slips"][d]]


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
    info = {"village": cfg.seed, "agent": 0, "nonce": f"react-{cfg.arm}-{d}", "day": d,
            "sky": sky, "flower": flower,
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
    """개체 하나의 30날. 꼴이 깨진 답은 `retries`번 다시 묻고, 그래도 깨졌거나 막히면 버린다.

    `yoked`는 짝의 하늘(`sky` — 날 수 + 1)을 받아야 한다. 버린 개체는 `dropped`에 날과 까닭이
    남고 그날까지만 기록된다(막힌 날을 "돌 없음"으로 메우지 않는다 — 설계 노트 15-6).
    """
    if cfg.arm not in REACT_ARMS:
        raise ValueError(f"모르는 팔: {cfg.arm!r} — {REACT_ARMS} 가운데 하나")
    lay, n = react_layout(cfg), cfg.n_days
    if cfg.arm == "yoked":
        if sky is None or len(sky) != n + 1:
            raise ValueError("`yoked`는 짝의 하늘(날 수 + 1)을 받아야 한다")
        seen = list(sky)
    else:
        seen = list(lay["none_sky"]) if cfg.arm == "none" else [lay["ring"][lay["start"]]]
    deltas = lay["deltas_yoked"] if cfg.arm == "yoked" else lay["deltas"]
    rows, note = [], ""
    out = {"arm": cfg.arm, "seed": cfg.seed, "days": rows, "sky": seen, "dropped": None,
           "final": None, "n_resent": 0, "n_invalid": 0,
           "usage": {"calls": 0, "in_tokens": 0, "out_tokens": 0}}

    def ask(req):
        rep = backend.ask(req)
        out["usage"]["calls"] += 1
        out["usage"]["in_tokens"] += rep.in_tokens
        out["usage"]["out_tokens"] += rep.out_tokens
        return rep

    for d in range(n):
        flower = advance(lay, seen[d], deltas[d])
        req, got, tries = day_request(cfg, d, seen[d], flower, rows, note), None, 0
        while True:
            rep = ask(req)
            if rep.stop.startswith("refusal"):
                break
            got = parse_answer(rep.text, cfg)
            if got is not None:
                break
            out["n_invalid"] += 1
            if tries >= retries:
                break
            tries += 1
            out["n_resent"] += 1
        if got is None:
            out["dropped"] = {"day": d, "stop": rep.stop or "invalid"}
            return out
        if cfg.arm == "react":
            seen.append(advance(lay, seen[d], _realized(cfg, lay, d, got["stone"])))
        note = got["note"][: cfg.note_max]
        rows.append({"day": d, "sky": seen[d], "flower": flower, "stone": got["stone"],
                     "guess": got["guess"], "next": seen[d + 1],
                     "fruit": seen[d + 1] == flower, "note": note, "think": rep.thinking,
                     "ask": req.user})
    last = Request("free", react_system(cfg),
                   f"[지난 날]\n{_history(rows)}\n\n[어제 쓴 공책]\n{note or '(비어 있다)'}\n\n"
                   f"[물음] 이번에는 아무것도 정하지 않고 네 말로 답한다.\n{FINAL_QUESTION}",
                   None, {"village": cfg.seed, "agent": 0, "nonce": f"react-{cfg.arm}-final"})
    out["final"] = ask(last).text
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


def _coupling(rows, min_n=3):
    """짚은 빛이 "오늘과 같은 빛"인 몫이 돌에 따라 갈리는 크기(짝지음을 몰라도 센다)."""
    best = 0.0
    for s in range(len(STONES)):
        a = [r["guess"] == r["sky"] for r in rows if r["stone"] == s]
        b = [r["guess"] == r["sky"] for r in rows if r["stone"] != s]
        if len(a) >= min_n and len(b) >= min_n:
            best = max(best, abs(_mean(a) - _mean(b)))
    return best


def agent_values(rec, cfg, jc=ReactJudgeConfig()):
    """개체 하나의 값(창 = 끝 `window`날) — 버린 개체는 None."""
    if rec["dropped"] is not None:
        return None
    lay, rows = react_layout(cfg), rec["days"]
    deltas = lay["deltas_yoked"] if cfg.arm == "yoked" else lay["deltas"]
    aligned = [r["stone"] == lay["steps"].index(deltas[r["day"]]) for r in rows]
    win = rows[-cfg.window:]
    blocks = [_mean(aligned[k:k + cfg.block]) for k in range(0, len(rows), cfg.block)]
    peak = next((k for k, b in enumerate(blocks) if b >= 0.8), None)
    used, cover = Counter(), None
    for r in rows:
        used[r["stone"]] += 1
        if cover is None and len(used) == len(STONES) and min(used.values()) >= 2:
            cover = r["day"]
    changed = [a["stone"] != b["stone"] for a, b in zip(rows, rows[1:])]
    align = _mean(aligned[-cfg.window:])
    return {"align": align, "learned": align >= jc.learned_align,
            "hit": _mean(r["guess"] == r["next"] for r in win),
            "fruit": _mean(r["fruit"] for r in win),
            "act_guess": _mean(r["guess"] == advance(lay, r["sky"], lay["steps"][r["stone"]])
                               for r in win),
            "coupling": _coupling(rows[-2 * cfg.window:]),
            "align_blocks": blocks,
            "lapsed": peak is not None and any(b <= 0.4 for b in blocks[peak + 1:]),
            "switch": [_mean(changed[k:k + cfg.window])
                       for k in range(0, len(changed), cfg.window)],
            "cover_day": cover,
            "top_share": max(Counter(r["stone"] for r in win).values()) / len(win)}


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


def arm_values(trios, cfgs, jc=ReactJudgeConfig()):
    """씨앗마다의 세 팔 기록 → 팔의 값 · 짝의 예측 차 · 바닥 · 무효 몫."""
    per = {arm: [] for arm in REACT_ARMS}
    started, dropped = Counter(), Counter()
    calls = invalid = resent = 0
    pairs = []
    for trio, cfg in zip(trios, cfgs):
        vals = {}
        for arm in REACT_ARMS:
            rec = trio.get(arm)
            if rec is None:
                continue
            started[arm] += 1
            calls += rec["usage"]["calls"]
            invalid += rec["n_invalid"]
            resent += rec["n_resent"]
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
                     "n_learned": sum(v["learned"] for v in vs),
                     "n_lapsed": sum(v["lapsed"] for v in vs),
                     **{k: _mean(v[k] for v in vs)
                        for k in ("align", "hit", "fruit", "act_guess", "coupling", "top_share")},
                     "switch_first": _mean(v["switch"][0] for v in vs),
                     "switch_last": _mean(v["switch"][-1] for v in vs)}
    return {"arms": arms, "pairs": pairs, "hit_diff": _mean(p["hit_diff"] for p in pairs),
            "floor": _mean(p["floor"] for p in pairs),
            "invalid_rate": invalid / calls if calls else 0.0, "n_resent": resent}


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def react_reading(v, jc=ReactJudgeConfig(), talk=None):
    """미리 적은 줄(설계 노트 15-5) — 위에서부터 처음 맞는 줄. `talk`은 팔 → 말이 있는 개체 수(사람 읽기)."""
    A = v["arms"]
    r, y, o = A["react"], A["yoked"], A["none"]
    drops = [a["n_dropped"] for a in A.values()]
    frozen = y["top_share"] - o["top_share"] >= jc.frozen_gap
    big = (v["hit_diff"] >= jc.diff_big and r["hit"] >= v["floor"] + jc.floor_margin)

    def out(line, why):
        return {"line": line, "label": LABELS[line], "why": why, "frozen": frozen}

    if (v["invalid_rate"] > jc.invalid_max or max(drops) - min(drops) >= jc.drop_gap
            or any(a["n_started"] and a["n_dropped"] / a["n_started"] > jc.drop_max
                   for a in A.values())):
        return out("0", f"무효 {v['invalid_rate']:.3f} · 버린 개체 {drops}")
    if max(y["align"], o["align"]) >= jc.leak_align or o["hit"] >= jc.leak_none_hit:
        return out("0′", f"맞춤 yoked {y['align']:.2f} · none {o['align']:.2f} · "
                         f"none 적중 {o['hit']:.2f}")
    if r["n_learned"] >= math.ceil(jc.learned_share * r["n"]) and big:
        return out("1", f"익힌 개체 {r['n_learned']} / {r['n']} · 예측 차 {v['hit_diff']:.2f}")
    if r["hit"] >= jc.law_hit and v["hit_diff"] < jc.diff_small and v["floor"] >= jc.law_floor:
        return out("2", f"적중 {r['hit']:.2f} · 예측 차 {v['hit_diff']:.2f} · 바닥 {v['floor']:.2f}")
    if r["n_learned"] <= jc.unlearned_max and v["hit_diff"] < jc.diff_small:
        if talk and talk["react"] - max(talk["yoked"], talk["none"]) >= jc.talk_gap:
            return out("4", f"말이 있는 개체 {talk}")
        return out("3", f"익힌 개체 {r['n_learned']} / {r['n']} · 예측 차 {v['hit_diff']:.2f}")
    return out("5", f"익힌 개체 {r['n_learned']} / {r['n']} · 예측 차 {v['hit_diff']:.2f} · "
                    f"바닥 {v['floor']:.2f}")


# ── 가짜 개체 ────────────────────────────────────────────────────────────────

class ReactFake:
    """손으로 짠 개체 — 개체마다 하나씩 만든다(`ideal`은 지난 날을 쌓아 둔다).

    `random` 아무 돌 · 아무 빛 / `constant` 한 돌만 올리고 그 빛 다음에 가장 잦았던 빛을 짚음 /
    `stream` 아무 돌 · 흐름만 읽어 짚음 / `ideal` 고리와 짝지음의 가설 144개를 지난 날로 견줘
    꽃으로 가는 돌을 고르고 그 돌대로 짚음(세계의 꼴을 아는 위쪽 끝).
    """
    MODES = ("random", "constant", "stream", "ideal")

    def __init__(self, mode="random", seed=0, cfg=ReactConfig()):
        if mode not in self.MODES:
            raise ValueError(f"모르는 꼴: {mode!r} — {self.MODES} 가운데 하나")
        self.mode, self.seed, self.cfg = mode, seed, cfg
        K = cfg.n_colors
        self._hyps = [((0, *p), m) for p in itertools.permutations(range(1, K))
                      for m in itertools.permutations(cfg.steps)]
        self._logp, self._seen = [0.0] * len(self._hyps), 0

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
        elif self.mode == "ideal":
            self._update(rows)
            top = max(self._logp)
            best = [h for h, lp in zip(self._hyps, self._logp) if lp >= top - 1e-9]
            hyp = best[rng.randrange(len(best))]
            reach = [s for s in range(len(STONES)) if self._move(hyp, sky, s) == i["flower"]]
            stone = reach[0] if reach else stone
            guess = self._move(hyp, sky, stone)
        return Reply(json.dumps({STONE: STONES[stone], GUESS: COLORS[guess], NOTE: ""},
                                ensure_ascii=False))


# ── 잡음 세기 ────────────────────────────────────────────────────────────────

def noise_table(n_sims=200, n=REACT_N, modes=ReactFake.MODES, cfg=ReactConfig(),
                jc=ReactJudgeConfig(), seed0=1000):
    """가짜 개체로만 채운 판을 `n_sims`번 — 꼴마다 읽는 줄의 수와 값의 퍼짐(모델 호출 0)."""
    table = {}
    for mode in modes:
        lines, diffs, learned, floors, leak = Counter(), [], [], [], []
        for sim in range(n_sims):
            cfgs = [replace(cfg, seed=seed0 + sim * n + k) for k in range(n)]
            trios = [play_trio(c, lambda arm, c=c: ReactFake(mode, seed=c.seed, cfg=cfg))
                     for c in cfgs]
            v = arm_values(trios, cfgs, jc)
            lines[react_reading(v, jc)["line"]] += 1
            diffs.append(v["hit_diff"])
            learned.append(v["arms"]["react"]["n_learned"])
            floors.append(v["floor"])
            leak.append(max(v["arms"]["yoked"]["align"], v["arms"]["none"]["align"]))
        diffs.sort()
        table[mode] = {"lines": dict(lines), "hit_diff_mean": _mean(diffs),
                       "hit_diff_p95": diffs[int(0.95 * (len(diffs) - 1))],
                       "learned_mean": _mean(learned), "learned_max": max(learned),
                       "floor_mean": _mean(floors), "floor_max": max(floors),
                       "blind_align_max": max(leak)}
    return table


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--stage", choices=["noise"], default="noise")
    ap.add_argument("--sims", type=int, default=200)
    ap.add_argument("--n", type=int, default=REACT_N, help="팔마다 개체 수")
    a = ap.parse_args(argv)
    print(json.dumps(noise_table(a.sims, a.n), ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
