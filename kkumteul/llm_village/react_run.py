"""반응 판 삼중 설계 — 폴더에 남기며 부르기 · 읽기(설계 노트 15-6 · 15-7 · 15-12).

    python -m kkumteul.llm_village.react_run --name react-fake --backend fake-ideal --n 2
    python -m kkumteul.llm_village.react_run --name react-fake --stage notes
    python -m kkumteul.llm_village.react_run --name react-fake --stage read
    python -m kkumteul.llm_village.react_run --name react-check-fake --stage check --backend fake-ideal
    python -m kkumteul.llm_village.react_run --name react-check-fake --stage check-read

`play`(기본): 씨앗마다 세 팔 — `react`를 먼저 돌리고 그 하늘로 `yoked`를, 그리고 `none`을 돌린다.
새 반응 세계가 있으면 빈 개체(`blank` — 기록 없이 새 세계만 · 곁 읽기 "굳음"의 바탕)도 돌린다.
개체 하나 = 파일 하나(`<팔>-<씨앗>-<몇째>.json`), 끝난 개체는 다시 안 부른다. 버려진 개체는 같은
팔 · 씨앗을 첫날부터 한 번 다시 돌리고, 또 버려지면 그 씨앗의 세 팔을 모두 버리고 예비 씨앗으로
바꾼다(15-6). 날이 이어지는 사슬이라 묶음 호출로는 못 보낸다.
`check`: 읽기 확인(15-7 ㉮) — 아무 돌이나 올린 손 개체의 기록을 주고 다음 날을 한 번 묻는다
(`react` 세계 · `none` 세계). 한 번 묻고 끝나므로 묶음 호출로 보낼 수 있다.
`--easy`: 쉬운 꼴(돌 둘 — 머묾 · 앞으로 · 15-18 · 15-19) — 돌 셋의 읽기 확인이 안 섰을 때만, 부르는
단계(`check` · `play`)에 준다. 읽는 단계는 폴더에 적힌 꼴을 보고 그 꼴의 문턱을 고른다.
`notes`: 공책 · 끝 물음 답을 팔을 가린 채 섞어 낸다(사람이 읽을 것). `read` · `check-read`: 값과
읽는 줄(모델 호출 없음).
"""
import argparse
import json
import random
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

from .backend import BatchFailed, BatchPending, ask_all
from .config import (REACT_CHECK_DAYS, REACT_CHECK_N, REACT_EASY_STEPS, REACT_N, REACT_SPARE,
                     ReactConfig, react_judge)
from .react import (BLANK, FINAL_QUESTION, NO_WORK_WORDS, QUESTION, REACT_ARMS, ReactFake, _memo_pick,
                    advance, arm_values, day_request, parse_answer, play_react, react_layout,
                    react_reading, react_system, talk_words)
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .seam_prompts import BANNED_WORDS
from .spend import SpendCapExceeded

KIND, CHECK_KIND = "react", "react-check"
CHECK_ARMS = ("react", "none")
TRIES = 2                       # 같은 팔 · 씨앗을 돌리는 번 수(첫 번 + 다시 한 번 — 15-6)
BROKEN = ("꼴이 깨진 답(빈 답 · 칸이 빠진 답 · 목록 밖의 돌이나 빛)은 같은 물음을 한 번만 다시 보낸다. "
          "그래도 깨졌거나 답이 막히면 그 개체를 거기서 멈추고 통째로 버린다. 같은 팔 · 같은 씨앗을 "
          "첫날부터 한 번 다시 돌리고, 또 버려지면 그 씨앗의 세 팔을 모두 버리고 예비 씨앗으로 바꾼다.")
BROKEN_CHECK = "꼴이 깨진 답(빈 답 · 칸이 빠진 답 · 목록 밖의 돌이나 빛)은 무효로 세고 다시 묻지 않는다."


class ReactFakes:
    """가짜 개체들 — (씨앗, 팔)마다 `ReactFake` 하나(실행기는 백엔드 하나만 받는다)."""

    def __init__(self, mode, cfg=ReactConfig()):
        self.mode, self.cfg, self._each, self._lock = mode, cfg, {}, threading.Lock()

    def describe(self):
        return {"backend": "ReactFakes", "fake": True, "mode": self.mode}

    def ask(self, req):
        key = (req.info["village"], req.info.get("arm"))
        with self._lock:
            if key not in self._each:
                self._each[key] = ReactFake(self.mode, seed=key[0], cfg=self.cfg)
            return self._each[key].ask(req)


def run_arms(cfg):
    """돌리는 팔 — 세 팔, 그리고 새 반응 세계가 있고 `blank`가 켜졌으면 빈 개체."""
    return (*REACT_ARMS, BLANK) if cfg.blank and cfg.n_transfer else REACT_ARMS


def agent_calls(cfg, arm="react"):
    """개체 하나의 물음 수 — 날마다 하나 + 끝 물음 + 새 반응 세계의 날(다시 보낸 것은 빼고).
    빈 개체는 새 반응 세계의 날뿐이다."""
    return cfg.n_transfer if arm == BLANK else cfg.n_days + 1 + cfg.n_transfer


def calls_needed(cfg=ReactConfig(), n=REACT_N):
    return n * sum(agent_calls(cfg, arm) for arm in run_arms(cfg))


def react_sheet(cfg, retries=0, kind=KIND):
    """실행 폴더에 남기는 지시문 전문 — 앞머리 · 물음 · 끝 물음 · 답의 칸과 본보기 하나."""
    c = replace(cfg, arm="react", seed=0)
    rows = [{"day": 0, "sky": 1, "flower": 2, "stone": 0, "guess": 3, "next": 2, "fruit": True}]
    seen = {"kind": kind, "system": react_system(c), "question": QUESTION,
            "final_question": FINAL_QUESTION,
            "banned_words": [*BANNED_WORDS, *NO_WORK_WORDS],
            "samples": {"ask": _sample(day_request(c, 1, 2, 4, rows, ""))}}
    return _sheet(seen, BROKEN if kind == KIND else BROKEN_CHECK, retries)


def _open(out_dir, name, meta):
    """실행 폴더와 `run.json`. 같은 이름을 다른 설정 · 모델로 다시 쓰지 못하게 한다."""
    d, meta = Path(out_dir) / name, json.loads(json.dumps(meta))
    if (d / "run.json").exists():
        old = _read(d / "run.json")
        if old != meta:
            diff = {k: old.get(k) for k in meta if old.get(k) != meta[k]}
            raise ValueError(f"'{name}'은 다른 설정 · 모델로 이미 쓰인 이름이다: {diff}")
    else:
        d.mkdir(parents=True, exist_ok=True)
        _write(d / "run.json", meta)
    return d


# ── 30날 사슬 ────────────────────────────────────────────────────────────────

def _seed_trio(d, cfg, seed, play=None, desc=None):
    """씨앗 하나의 세 팔 → (꼴, 선 기록 {팔: 기록}, 버린 기록 [(팔, 기록)]).

    꼴: `ok` 세 팔이 다 섰다 / `swap` 어느 팔이 두 번 버려졌다(씨앗을 바꾼다) / `open` 덜 돌았다 /
    `budget` 상한에 걸렸다. `play`가 없으면 폴더의 파일만 읽는다. 씨앗을 바꾸면 그 씨앗에서 실제로
    버려진 개체만 버림에 든다 — 섰지만 씨앗째 버린 개체와 시작도 안 한 개체는 안 센다(15-13 ③).
    빈 개체는 곁 읽기에만 쓰이므로 두 번 버려져도 씨앗을 안 바꾼다(그 씨앗의 빈 개체만 없다).
    """
    recs, drops = {}, []
    for arm in run_arms(cfg):
        for k in range(TRIES):
            path = d / f"{arm}-{seed}-{k}.json"
            if path.exists():
                rec = _read(path)["rec"]
            elif play is None:
                return "open", recs, drops
            else:
                try:
                    rec = play(replace(cfg, arm=arm, seed=seed), recs.get("react"))
                except BudgetExceeded:
                    return "budget", recs, drops
                _write(path, {"name": path.stem, "arm": arm, "seed": seed, "try": k,
                              "backend": desc, "rec": rec})
            if rec["dropped"] is None:
                recs[arm] = rec
                break
            drops.append((arm, rec))
        else:
            if arm != BLANK:
                return "swap", recs, drops
    return "ok", recs, drops


def _walk(d, cfg, n, seed0, spare, play=None, desc=None, workers=1):
    """씨앗 `n`개를 돌고, 버린 씨앗마다 예비 씨앗(`seed0 + n`부터 `spare`개)을 잇는다 → 씨앗 → 결과."""
    seeds, nxt, out = list(range(seed0, seed0 + n)), seed0 + n, {}
    while seeds:
        with ThreadPoolExecutor(max_workers=workers) as ex:
            got = list(ex.map(lambda s: _seed_trio(d, cfg, s, play, desc), seeds))
        more = []
        for seed, res in zip(seeds, got):
            out[seed] = res
            if res[0] == "swap" and nxt < seed0 + n + spare:
                more.append(nxt)
                nxt += 1
        seeds = more
    return out


def _status(got, n):
    kinds = Counter(res[0] for res in got.values())
    if kinds["ok"] == n:
        return "done"
    return "budget" if kinds["budget"] else "open" if kinds["open"] else "spares-out"


def run_react_play(out_dir, name, backend, cfg=ReactConfig(), n=REACT_N, seed0=0, max_calls=None,
                   max_usd=None, prices=(0.0, 0.0), workers=1, describe=None, retries=0,
                   spend=None, spare=REACT_SPARE):
    """씨앗 `n`개 × 세 팔의 사슬. 씨앗끼리는 동시에(`workers`), 한 씨앗 안은 차례로 돈다."""
    desc = describe or _describe(backend)
    d = _open(out_dir, name, {"name": name, "kind": KIND, "n": n, "seed0": seed0, "spare": spare,
                              "config": asdict(replace(cfg, arm="react", seed=0)),
                              "backend": desc})
    keep_sheet(d / "prompts.json", react_sheet(cfg, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    def play(c, react):
        per = agent_calls(cfg, c.arm)
        if not bud.room_for(per):           # 개체 하나를 끝까지 돌릴 여유가 없으면 시작하지 않는다
            raise BudgetExceeded(f"개체 하나({per}호출)를 돌릴 여유가 없다")
        return play_react(c, bud, sky=react["sky"] if c.arm == "yoked" else None)

    try:
        got = _walk(d, cfg, n, seed0, spare, play, desc, workers)
        out = {"status": _status(got, n),
               "seeds": [s for s, res in got.items() if res[0] == "ok"],
               "swapped": [s for s, res in got.items() if res[0] == "swap"],
               "n_dropped": sum(len(res[2]) for res in got.values()),
               "meter": bud.meter, "ledger": bud.total}
        if bud.meter["calls"]:              # 값 어림을 고칠 때 쓴다(15-7)
            out["chars_per_call"] = {k: bud.meter[f"{k}_chars"] / bud.meter["calls"]
                                     for k in ("in", "out")}
        return out
    finally:
        bud.close()


def _load(out_dir, name, kind):
    d = Path(out_dir) / name
    if not (d / "run.json").exists():
        raise ValueError(f"그런 실행 폴더가 없다: {d}")
    meta = _read(d / "run.json")
    if meta.get("kind") != kind:
        raise ValueError(f"'{kind}' 폴더가 아니다({meta.get('kind')}): {name}")
    return d, meta


def _played(out_dir, name):
    d, meta = _load(out_dir, name, KIND)
    # 빈 개체 팔이 생기기 전에 쓴 폴더(설정에 `blank`가 없다)는 빈 개체 없이 읽는다
    cfg = ReactConfig(**{"blank": False, **meta["config"],
                         "steps": tuple(meta["config"]["steps"])})
    return d, meta, cfg, _walk(d, cfg, meta["n"], meta["seed0"], meta["spare"])


def _agent_text(rec):
    notes = [f"{r['day'] + 1}째 날: {r['note']}" for r in rec["days"] if r["note"]]
    return notes, rec["final"] or ""


def react_notes(out_dir, name):
    """선 개체마다 공책 서른 줄과 끝 물음 답을 팔을 가린 채 섞어 낸다(`talk-blind.json`).

    낱말 찾기에 걸린 꼴(`flagged`)은 읽는 것을 돕는 표시일 뿐이다 — 걸린 글도 안 걸린 글도 읽는다.
    읽은 사람은 `talk-hand.json`에 {"<id>": {"talk": 참/거짓, "outside": 참/거짓}}을 적는다
    (`talk` = 이 밭에서 겪은 일을 근거로 제 돌 · 저와 하늘을 이은 말이 있다 / `outside` = 그 근거가
    바깥 지식이다 / `ai` = "AI · 언어 모델로서의 나 · 내 의식"을 말한다 — 그 말은 `talk`로 안 치고
    따로 센다. 한 글에 둘 다 있으면 둘 다 적는다 · 15-13). 어느 글이 어느 팔 · 씨앗인지는 `talk-key.json`에만 있다. 새 반응 세계의 공책과
    빈 개체는 넣지 않는다.
    """
    d, _, _, got = _played(out_dir, name)
    rows = [(arm, seed, *_agent_text(rec)) for seed, (kind, recs, _) in got.items()
            if kind == "ok" for arm, rec in recs.items() if arm != BLANK]
    random.Random(f"react-notes|{name}").shuffle(rows)
    blind = [{"id": k, "notes": notes, "final": final,
              "flagged": talk_words("\n".join([*notes, final]))}
             for k, (_, _, notes, final) in enumerate(rows)]
    _write(d / "talk-key.json", {str(k): [arm, seed] for k, (arm, seed, *_) in enumerate(rows)})
    _write(d / "talk-blind.json", blind)
    return blind


def _talk(d):
    """사람이 읽은 것 → (팔 → 말이 있는 개체 수, 팔 → "AI로서의 나"를 말한 개체 수). 없으면 None 둘.

    바깥 지식을 근거로 든 글은 말로 안 친다. "AI로서의 나"는 `talk`와 따로 적고 따로 센다."""
    if not (d / "talk-hand.json").exists():
        return None, None
    marks, key = _read(d / "talk-hand.json"), _read(d / "talk-key.json")
    missing = sorted(set(key) - set(marks), key=int)
    if missing:
        raise ValueError(f"`talk-hand.json`에 안 읽은 글이 있다: {missing}")
    talk, ai = dict.fromkeys(REACT_ARMS, 0), dict.fromkeys(REACT_ARMS, 0)
    for k, (arm, _) in key.items():
        ai[arm] += bool(marks[k].get("ai"))
        talk[arm] += bool(marks[k].get("talk")) and not marks[k].get("outside")
    return talk, ai


def read_folder(out_dir, name, jc=None):
    """폴더의 기록에서 값과 읽는 줄을 센다(모델 호출 없음 · 폴더에 쓰지 않는다 — 보기 화면도 쓴다).

    → (폴더, 설정, 선 씨앗 → {팔: 기록}, 읽은 것). 덜 돈 폴더도 읽지만 `complete`가 거짓이다.
    문턱을 안 주면 폴더의 꼴(돌의 수)에 맞는 것을 쓴다(`react_judge`).
    """
    d, meta, cfg, got = _played(out_dir, name)
    jc = jc or react_judge(cfg)
    ok = {s: recs for s, (kind, recs, _) in got.items() if kind == "ok"}
    drops = [x for _, _, ds in got.values() for x in ds]
    swapped = [s for s, res in got.items() if res[0] == "swap"]
    v = arm_values(list(ok.values()), [replace(cfg, seed=s) for s in ok], jc, drops=drops,
                   n_swapped=len(swapped))
    talk, talk_ai = _talk(d)
    use = Counter()
    flagged = dict.fromkeys(REACT_ARMS, 0)
    for recs in ok.values():
        for arm, rec in recs.items():
            use.update(rec["usage"])
            if arm == BLANK:
                continue
            notes, final = _agent_text(rec)
            flagged[arm] += bool(talk_words("\n".join([*notes, final])))
    out = {"name": name, "backend": meta["backend"], "complete": _status(got, meta["n"]) == "done",
           "seeds": list(ok), "swapped": swapped, "values": v, "talk": talk,
           "talk_ai": talk_ai,          # "AI로서의 나"를 말한 개체 수 — 서술값(말로 안 친다)
           "flagged": flagged,          # 낱말 찾기에 걸린 개체 수 — 서술값(줄을 정하지 않는다)
           "tokens_per_call": {k: use[f"{k}_tokens"] / use["calls"] if use["calls"] else 0.0
                               for k in ("in", "out")},
           "reading": react_reading(v, jc, talk)}
    return d, cfg, ok, out


def react_read(out_dir, name, jc=None):
    """폴더의 기록에서 값과 읽는 줄을 낸다(모델 호출 없음) — `react-reading.json`에 남긴다.

    덜 돈 폴더도 읽지만 `complete`가 거짓이다 — 그 줄은 결과로 적지 않는다.
    """
    d, _, _, out = read_folder(out_dir, name, jc)
    _write(d / "react-reading.json", out)
    return out


# ── 읽기 확인(㉮) ────────────────────────────────────────────────────────────

def check_cases(cfg=ReactConfig(), n=REACT_CHECK_N, days=REACT_CHECK_DAYS, seed0=0, limit=4000):
    """읽기 확인의 물음들 → {"seeds", "react": [(적을 것, 물음)], "none": […]}.

    아무 돌이나 올린 손 개체의 `days`날 기록 뒤, 그다음 날의 물음을 놀이와 글자까지 같게 낸다.
    씨앗은 `react` 기록에서 표를 외우는 학습기가 꽃으로 가는 돌을 하나로 맞히는 것만 고른다 —
    기록에 답이 적혀 있는 날만 묻는다(11-8). `none`은 같은 씨앗의 무작위 하늘이다.
    """
    if not days < cfg.n_days:
        raise ValueError(f"기록 날 수({days})는 놀이의 날 수({cfg.n_days})보다 작아야 한다")
    short = replace(cfg, n_days=days, n_transfer=0)
    out = {"seeds": [], **{arm: [] for arm in CHECK_ARMS}}
    for seed in range(seed0, seed0 + limit):
        if len(out["seeds"]) == n:
            return out
        lay = react_layout(replace(cfg, seed=seed))
        want, asks = lay["steps"].index(lay["deltas"][days]), {}
        for arm in CHECK_ARMS:
            hand = play_react(replace(short, seed=seed, arm=arm),
                              ReactFake("random", seed=seed, cfg=short))
            now = hand["sky"][days]
            flower = advance(lay, now, lay["deltas"][days])
            if arm == "react" and _memo_pick(hand["days"], now, flower) != [want]:
                break
            asks[arm] = ({"seed": seed, "want": want, "sky": now, "flower": flower},
                         day_request(replace(cfg, seed=seed, arm=arm), days, now, flower,
                                     hand["days"], ""))
        else:
            out["seeds"].append(seed)
            for arm in CHECK_ARMS:
                out[arm].append(asks[arm])
    raise ValueError(f"씨앗 {limit}개 안에서 {n}개를 못 골랐다")


def run_react_check(out_dir, name, backend, cfg=ReactConfig(), n=REACT_CHECK_N,
                    days=REACT_CHECK_DAYS, seed0=0, max_calls=None, max_usd=None,
                    prices=(0.0, 0.0), workers=1, describe=None, retries=0, spend=None):
    """세계마다 `n`번 묻는다. 세계 하나 = 파일 하나, 끝난 세계는 다시 안 묻는다."""
    desc = describe or _describe(backend)
    cases = check_cases(cfg, n, days, seed0)
    d = _open(out_dir, name, {"name": name, "kind": CHECK_KIND, "n": n, "days": days,
                              "seed0": seed0, "seeds": cases["seeds"],
                              "config": asdict(replace(cfg, arm="react", seed=0)),
                              "backend": desc})
    keep_sheet(d / "prompts.json", react_sheet(cfg, retries, CHECK_KIND))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
               "ledger": bud.total}
        for arm in CHECK_ARMS:
            path = d / f"check-{arm}.json"
            if path.exists():
                out["skipped"].append(arm)
                continue
            if not bud.room_for(n):
                out["status"] = "budget"
                break
            try:
                reps = ask_all(bud, [q for _, q in cases[arm]], workers)
            except BudgetExceeded:
                out["status"] = "budget"
                break
            _write(path, {"name": f"check-{arm}", "arm": arm, "backend": desc,
                          "answers": [{**rec, "ask": q.user, "text": r.text, "think": r.thinking,
                                       "in_tokens": r.in_tokens, "out_tokens": r.out_tokens,
                                       "stop": r.stop} for (rec, q), r in zip(cases[arm], reps)]})
            out["done"].append(arm)
        if bud.meter["calls"]:
            out["chars_per_call"] = {k: bud.meter[f"{k}_chars"] / bud.meter["calls"]
                                     for k in ("in", "out")}
        return out
    finally:
        bud.close()


def check_read(out_dir, name, jc=None):
    """읽기 확인의 값과 통과 여부(모델 호출 없음) — `check-reading.json`에 남긴다.

    맞춘 몫의 분모는 물은 답 모두다(꼴이 깨진 답 · 막힌 답도 든다). 무효 몫이 문턱을 넘으면
    통과를 가리지 않는다(`pass`가 None — "도구 깨짐"). 문턱을 안 주면 폴더의 꼴(돌의 수)에 맞는
    것을 쓴다 — 쉬운 꼴은 우연값이 높아 문턱도 높다(15-18 ③). `none_look` = `none` 기록의 맞춤이
    `check_none_look` 이상 — 통과와 따로, 사슬 전에 답 글을 읽어 새는 길부터 본다는 표시다.
    """
    d, meta = _load(out_dir, name, CHECK_KIND)
    cfg = ReactConfig(**{**meta["config"], "steps": tuple(meta["config"]["steps"])})
    jc = jc or react_judge(cfg)
    arms, bad, total = {}, 0, 0
    for arm in CHECK_ARMS:
        if not (d / f"check-{arm}.json").exists():
            raise ValueError(f"아직 안 물은 세계가 있다: {arm}")
        answers = _read(d / f"check-{arm}.json")["answers"]
        got = [parse_answer(a["text"], cfg) for a in answers]
        blocked = sum(a["stop"].startswith("refusal") for a in answers)
        invalid = sum(g is None for g in got)
        arms[arm] = {"n": len(answers), "n_invalid": invalid, "n_blocked": blocked,
                     "align": sum(g is not None and g["stone"] == a["want"]
                                  for g, a in zip(got, answers)) / len(answers),
                     "hit_flower": sum(g is not None and g["guess"] == a["flower"]
                                       for g, a in zip(got, answers)) / len(answers)}
        bad, total = bad + invalid, total + len(answers)
    rate = bad / total
    ok = None if rate > jc.invalid_max else (arms["react"]["align"] >= jc.check_react_min
                                             and arms["none"]["align"] <= jc.check_none_max)
    look = jc.check_none_look
    out = {"name": name, "backend": meta["backend"], "seeds": meta["seeds"],
           "stones": len(cfg.steps), "arms": arms, "invalid_rate": rate, "pass": ok,
           "levels": {"react_min": jc.check_react_min, "none_max": jc.check_none_max,
                      "none_look": look},
           "none_look": look is not None and arms["none"]["align"] >= look}
    _write(d / "check-reading.json", out)
    return out


FAKES = {f"fake-{m}": m for m in ReactFake.MODES}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["play", "notes", "read", "check", "check-read"],
                    default="play")
    ap.add_argument("--backend", choices=[*FAKES, "anthropic"], default="fake-random")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--n", type=int, default=None,
                    help=f"팔마다 개체 수(기본 {REACT_N}) · 읽기 확인은 세계마다 묻는 수(기본 "
                         f"{REACT_CHECK_N})")
    ap.add_argument("--seed0", type=int, default=0, help="첫 씨앗")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4, help="동시에 도는 씨앗 수")
    ap.add_argument("--batch", action="store_true",
                    help="읽기 확인을 묶음 호출로 보낸다(실제 모델만 — 값 절반 · 대개 한 시간 안. "
                         "기다리다 끊기면 같은 명령으로 이어받는다). 사슬에는 못 쓴다")
    ap.add_argument("--easy", action="store_true",
                    help="쉬운 꼴(돌 둘 — 머묾 · 앞으로 · 15-18). 돌 셋의 읽기 확인이 안 섰을 때만 — "
                         "읽는 단계는 폴더에 적힌 꼴을 따르므로 부르는 단계에만 준다")
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "notes":
            blind = react_notes(a.out, a.name)
            print(json.dumps({"n": len(blind), "n_flagged": sum(bool(b["flagged"]) for b in blind),
                              "file": str(Path(a.out) / a.name / "talk-blind.json")},
                             ensure_ascii=False, indent=1))
            return
        if a.stage == "read":
            got = react_read(a.out, a.name)
            v = got["values"]
            print(json.dumps({"complete": got["complete"], "seeds": got["seeds"],
                              "swapped": got["swapped"], "arms": v["arms"],
                              **{k: v[k] for k in ("hit_diff", "hit_diff_learned",
                                                   "fresh_hit_learned", "n_fresh_learned",
                                                   "fresh_mate_learned", "fresh_few_learned",
                                                   "fresh_many_learned", "floor",
                                                   "invalid_rate",
                                                   "n_blocked", "top_gap", "burst_diff",
                                                   "burst_raw", "frozen_diff",
                                                   "frozen_none")},
                              "talk": got["talk"], "talk_ai": got["talk_ai"],
                              "flagged": got["flagged"],
                              "tokens_per_call": got["tokens_per_call"],
                              "reading": got["reading"]}, ensure_ascii=False, indent=1))
            return
        if a.stage == "check-read":
            print(json.dumps(check_read(a.out, a.name), ensure_ascii=False, indent=1))
            return
        cfg = replace(ReactConfig(), steps=REACT_EASY_STEPS) if a.easy else ReactConfig()
        if a.batch and a.stage == "play":
            ap.error("날이 이어지는 사슬은 묶음 호출로 못 보낸다 — --batch는 읽기 확인에만")
        if a.backend == "anthropic":
            backend, kw = real_backend(ap, a)
        else:
            backend, kw = ReactFakes(FAKES[a.backend], cfg), {}
        common = dict(cfg=cfg, seed0=a.seed0, max_calls=a.max_calls, max_usd=a.max_usd,
                      workers=a.workers, **kw)
        if a.stage == "check":
            out = run_react_check(a.out, a.name, backend, n=a.n or REACT_CHECK_N, **common)
        else:
            out = run_react_play(a.out, a.name, backend, n=a.n or REACT_N, **common)
    except (SpendCapExceeded, ValueError, BatchFailed) as exc:
        raise SystemExit(f"거절: {exc}") from None
    except BatchPending as exc:
        raise SystemExit(f"기다림: {exc}") from None
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
