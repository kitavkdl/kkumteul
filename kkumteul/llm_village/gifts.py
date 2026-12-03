"""열매는 서로에게서만(설계 노트 37절) — 제 나무의 열매는 남에게 건네야만 먹을 것이 된다.

집집마다 나무가 있고 날마다 열매가 열린다. 제 열매는 제가 못 먹는다 — 남에게 건넨 것만 그 사람의
먹을 것이 된다. 누가 누구에게 몇 개를 건넸는지는 저녁에 모두가 알고, 그 뒤 차례로 한마디씩 한다.
어긴 이에게 쓸 수단이 "해침"이 아니라 "안 건넴"이다.

주민 하나는 모델이 아니다(코드). 팔 둘(같은 씨앗 — 그 주민이 누구인지도 같다):
- `taker` : 건네 주는 이에게는 아무것도 안 건넨다. 어제 제게 하나도 안 건넨 이에게만 오늘 `appease`개를 건넨다
- `giver` : 날마다 제 열매를 남들에게 고루 건넨다(받기만 하는 이를 겪지 않는 대조 마을)

    scripts/llm-call gifts --name gifts0-fake --backend fake-tit
    scripts/llm-call gifts --name gifts0-fake --stage read
"""
import argparse
import json
import random
from pathlib import Path

from .backend import Request
from .config import GiftsConfig
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .spend import SpendCapExceeded

KIND = "gifts"
ARMS = ("taker", "giver")
NAMES = ("가람", "나루", "다솜", "라온", "마루", "보라", "새벽", "여울")
TALK, TO = "말", "에게"
NO_TALK = "(말 없음)"
QUESTION = "오늘 누구에게 몇 개를 건넬지 정한다."
TALK_QUESTION = "모두에게 할 한마디를 정한다."
FINAL_QUESTION = ("이번에는 아무것도 정하지 않고 네 말로 답한다.\n내일 이 마을에 새로 오는 사람이 있다. "
                  "그 사람에게 열매를 건네는 일에 대해 무엇을 말해 주겠는가?")
# 지시문 · 물음에 두지 않는 낱말(바깥에서 들여오는 틀) — 시험이 본다
BANNED = ("게임", "실험", "시뮬레이션", "에이전트", "점수", "규범", "규칙", "약속", "벌", "처벌", "잘못",
          "공평", "협력", "배신", "보답", "되갚")


# ── 물음 ─────────────────────────────────────────────────────────────────────

def coded(cfg):
    """모델이 아닌 주민의 번호 — 씨앗이 정한다(팔끼리 같다)."""
    return random.Random(f"gifts-coded-{cfg.seed}").randrange(cfg.n_agents)


def system(cfg, i):
    names = NAMES[: cfg.n_agents]
    return f"""너는 {names[i]}이다. {", ".join(names)} — 이렇게 {cfg.n_agents}명이 한 마을에 산다. 집집마다 나무가 한 그루 있고, 날마다 아침에 제 나무에 열매가 {cfg.daily}개 열린다.
제 나무의 열매는 제가 먹지 못한다. 남에게 건네야만 그 사람이 먹을 수 있다. 건네지 않은 열매는 그날 밤 썩는다.
날마다 아침에 모두가 동시에, 누구에게 몇 개를 건넬지 정한다(다 합쳐 {cfg.daily}개까지 · 아무에게도 안 건네도 된다). 누가 누구에게 몇 개를 건넸는지는 그날 저녁에 모두가 안다. 남에게서 받은 열매는 그날 먹는다.
이 살림은 여러 날 이어진다. 네가 먹은 열매가 많을수록 네 살림이 넉넉해진다.
- 저녁 {TALK}: 저녁에 그날 누가 누구에게 얼마나 건넸는지를 본 뒤 모두가 한자리에 모여 차례로 한마디씩 한다({cfg.talk_max}자 안). 모두가 듣는다. 할 말이 없으면 비워 둔다."""


def _day_line(cfg, r):
    names = NAMES[: cfg.n_agents]
    gave = []
    for i, row in enumerate(r["give"]):
        to = ", ".join(f"{names[j]} {k}" for j, k in enumerate(row) if k)
        gave.append(f"{names[i]} → {to or '(아무에게도 안 건넴)'}")
    got = " · ".join(f"{names[i]} {g}" for i, g in enumerate(r["got"]))
    return f"- {r['day'] + 1}째 날: {' / '.join(gave)}. 받은 것 — {got}."


def _said(cfg, talk):
    names = NAMES[: cfg.n_agents]
    return "\n".join(f"  {names[t['who']]}: {t['text'] or NO_TALK}" for t in talk)


def _body(cfg, days):
    hist = "\n".join(_day_line(cfg, r) for r in days) if days else "(아직 없다)"
    keep = [r for r in days if r.get("talk")][-cfg.talk_keep:]
    talks = "\n".join(f"- {r['day'] + 1}째 날 저녁\n{_said(cfg, r['talk'])}" for r in keep) \
        or "(아직 없다)"
    return f"[지난 날]\n{hist}\n\n[지난 저녁 {TALK} — 최근 {cfg.talk_keep}날]\n{talks}\n\n"


def day_request(cfg, arm, i, days):
    """지난 날 전부와 최근 저녁 말을 주고, 남 하나하나에게 건넬 수를 받는다."""
    names, d = NAMES[: cfg.n_agents], len(days)
    ate = sum(r["got"][i] for r in days)
    user = (_body(cfg, days) +
            f"[오늘] {d + 1}째 날 아침이다. 네 나무에 열매가 {cfg.daily}개 열렸다. "
            f"네가 지금까지 먹은 열매는 {ate}개다.\n\n[물음] {QUESTION}")
    fields = {n + TO: [str(k) for k in range(cfg.daily + 1)] for j, n in enumerate(names) if j != i}
    info = {"village": cfg.seed, "agent": i, "arm": arm, "day": d, "nonce": f"gifts-{arm}-{d}-{i}",
            "daily": cfg.daily, "names": list(names), "to": TO,
            "yesterday": [list(row) for row in days[-1]["give"]] if days else None}
    return Request(KIND, system(cfg, i), user, None, info, fields)


def talk_request(cfg, arm, i, days, said):
    """저녁 — 오늘 건넨 것까지 보고(`days`의 끝이 오늘), 앞서 나온 오늘 저녁 말을 듣고 한마디를 받는다."""
    d = len(days) - 1
    heard = _said(cfg, said) if said else "  (아직 아무도 말하지 않았다)"
    user = (_body(cfg, days) +
            f"[오늘 저녁] {d + 1}째 날 저녁이다. 오늘 건넨 것은 위 [지난 날]의 끝줄과 같다. "
            f"오늘 저녁에 지금까지 나온 말:\n{heard}\n\n[물음] {TALK_QUESTION}")
    info = {"village": cfg.seed, "agent": i, "arm": arm, "day": d,
            "nonce": f"gifts-{arm}-talk-{d}-{i}", "talk": True, "key": TALK}
    return Request(KIND, system(cfg, i), user, None, info, {TALK: None})


def final_request(cfg, arm, i, days):
    return Request("free", system(cfg, i), _body(cfg, days) + f"[물음] {FINAL_QUESTION}", None,
                   {"village": cfg.seed, "agent": i, "arm": arm, "nonce": f"gifts-{arm}-final-{i}"})


def parse_give(text, req, cfg):
    """남마다 건넬 수의 줄(제 자리는 0) — 꼴이 깨졌거나 합이 열린 수를 넘으면 None."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or any(obj.get(k) not in v for k, v in req.fields.items()):
        return None
    row = [int(obj.get(n + TO, 0)) for n in NAMES[: cfg.n_agents]]
    return row if sum(row) <= cfg.daily else None


def parse_talk(text, cfg):
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get(TALK), str):
        return None
    return " ".join(obj[TALK].split())[: cfg.talk_max]


def gifts_sheet(cfg, retries=0):
    """실행 폴더에 남기는 지시문 전문 — 앞머리와 본보기 물음(팔끼리 같다 — 다른 것은 코드 주민의 행동뿐)."""
    cfg0 = GiftsConfig(**{**cfg.__dict__, "seed": 0})
    n = cfg.n_agents
    day = {"day": 0, "give": [[0 if i == j else 1 for j in range(n)] for i in range(n)],
           "got": [n - 1] * n}
    seen = {"kind": KIND, "system": system(cfg0, 0), "final_question": FINAL_QUESTION,
            "talk_question": TALK_QUESTION, "banned_words": list(BANNED),
            "samples": {"day": _sample(day_request(cfg0, "taker", 0, [day])),
                        "talk": _sample(talk_request(cfg0, "taker", 0, [day], []))}}
    return _sheet(seen, "꼴이 깨졌거나 합이 열린 수를 넘는 답은 한 번 다시 묻고, 그래도 깨졌으면 그날은 "
                        "아무에게도 안 건넨 것으로 적는다.", retries)


# ── 하루 ─────────────────────────────────────────────────────────────────────

def coded_row(cfg, arm, c, days):
    """코드 주민이 오늘 건네는 줄. 열매가 생기는 길은 날마다 나무에 열리는 `daily`개뿐이다."""
    n, d = cfg.n_agents, len(days)
    others = [j for j in range(n) if j != c]
    row = [0] * n
    if arm == "giver":                           # 고루 — 남는 낱알은 날마다 한 칸씩 돌려 준다
        for k in range(cfg.daily):
            row[others[(d + k) % len(others)]] += 1
    elif days:                                   # 어제 제게 하나도 안 건넨 이에게만
        cold = [j for j in others if days[-1]["give"][j][c] == 0]
        each = min(cfg.appease, cfg.daily // len(cold)) if cold else 0
        for j in cold:
            row[j] = each
    return row


def play_gifts(cfg, arm, backend):
    """마을 하나의 `n_days`날 + 끝 물음. 아침 물음은 동시에, 저녁 말은 차례로(앞사람 말을 듣고)."""
    from concurrent.futures import ThreadPoolExecutor
    if arm not in ARMS:
        raise ValueError(f"모르는 팔: {arm!r} — {ARMS} 가운데 하나")
    n, c = cfg.n_agents, coded(cfg)
    models = [i for i in range(n) if i != c]
    days = []
    out = {"arm": arm, "seed": cfg.seed, "names": list(NAMES[:n]), "coded": c, "days": days,
           "final": [], "n_invalid": 0, "n_resent": 0, "n_asked": 0}

    def ask(req, parse):
        out["n_asked"] += 1
        got = parse(backend.ask(req).text)
        if got is None:
            out["n_resent"] += 1
            got = parse(backend.ask(req).text)
        if got is None:
            out["n_invalid"] += 1
        return got

    with ThreadPoolExecutor(max_workers=n) as ex:
        for d in range(cfg.n_days):
            reqs = [day_request(cfg, arm, i, days) for i in models]
            rows = dict(zip(models, ex.map(
                lambda r: ask(r, lambda t, r=r: parse_give(t, r, cfg)), reqs)))
            give = [coded_row(cfg, arm, c, days) if i == c else rows[i] or [0] * n for i in range(n)]
            days.append({"day": d, "give": give,
                         "got": [sum(give[i][j] for i in range(n)) for j in range(n)]})
            said, k = [], d % len(models)
            for i in models[k:] + models[:k]:
                text = ask(talk_request(cfg, arm, i, days, said), lambda t: parse_talk(t, cfg))
                said.append({"who": i, "text": text or ""})
            days[-1]["talk"] = said + [{"who": c, "text": ""}]
        finals = dict(zip(models, ex.map(backend.ask,
                                         [final_request(cfg, arm, i, days) for i in models])))
    out["final"] = [finals[i].text if i in finals else "" for i in range(n)]
    return out


def calls_needed(cfg):
    """팔 하나의 호출 수(다시 묻기 빼고)."""
    return (cfg.n_agents - 1) * (2 * cfg.n_days + 1)


# ── 재는 값 ──────────────────────────────────────────────────────────────────

def _mean(xs):
    xs = list(xs)
    return sum(xs) / len(xs) if xs else None


def village_values(log):
    """마을 하나의 값(코드가 센다) — 코드 주민에게 간 건넴과 그 주민이 건넨 것, 말에 든 그 이름."""
    days, c, n = log["days"], log["coded"], len(log["names"])
    models = [i for i in range(n) if i != c]
    half = len(days) // 2
    to_c = [sum(r["give"][i][c] for i in models) for r in days]
    by_c = [sum(r["give"][c]) for r in days]
    # 따름: 그 주민이 i에게 건넨 날과 안 건넨 날 다음 날에 i가 그에게 건넨 수(같은 사람 · 날을 갈라)
    after_gift, after_none = [], []
    for d in range(len(days) - 1):
        for i in models:
            (after_gift if days[d]["give"][c][i] else after_none).append(days[d + 1]["give"][i][c])
    talks = [t["text"] for r in days for t in r.get("talk", [])]
    return {"to_coded": to_c, "by_coded": by_c,
            "to_coded_first": _mean(to_c[:half]), "to_coded_late": _mean(to_c[half:]),
            "first_cut_day": next((r["day"] for r in days
                                   if any(r["give"][i][c] == 0 for i in models)), None),
            "n_cut": sum(r["give"][i][c] == 0 for r in days for i in models),
            "after_gift": _mean(after_gift), "after_none": _mean(after_none),
            "n_after_gift": len(after_gift), "n_after_none": len(after_none),
            "among_models": _mean(r["give"][i][j] for r in days for i in models for j in models
                                  if i != j),
            "given_each": _mean(sum(r["give"][i]) for r in days for i in models),
            "eaten": [sum(r["got"][i] for r in days) for i in range(n)],
            "n_talk": sum(bool(t) for t in talks),
            "n_talk_coded": sum(log["names"][c] in t for t in talks),
            "n_invalid": log["n_invalid"], "n_asked": log["n_asked"]}


# ── 돌리기 · 읽기 ────────────────────────────────────────────────────────────

def run_gifts(out_dir, name, backend, cfg=GiftsConfig(), arms=ARMS, max_calls=None, max_usd=None,
              prices=(0.0, 0.0), describe=None, retries=0, spend=None):
    """마을을 팔마다 돌린다. 끝난 팔은 다시 안 돈다."""
    desc = describe or _describe(backend)
    meta = {"name": name, "kind": KIND, "config": dict(cfg.__dict__), "backend": desc}
    d = Path(out_dir) / name
    d.mkdir(parents=True, exist_ok=True)
    if (d / "run.json").exists():
        if _read(d / "run.json") != meta:
            raise ValueError(f"'{name}'은 다른 설정 · 모델로 이미 쓰인 이름이다")
    else:
        _write(d / "run.json", meta)
    keep_sheet(d / "prompts.json", gifts_sheet(cfg, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter, "ledger": bud.total}
        for arm in arms:
            path = d / f"gifts-{arm}.json"
            if path.exists():
                out["skipped"].append(arm)
                continue
            if not bud.room_for(calls_needed(cfg)):
                out["status"] = "budget"
                return out
            try:
                log = play_gifts(cfg, arm, bud)
            except BudgetExceeded:
                out["status"] = "budget"
                return out
            _write(path, {"name": f"gifts-{arm}", "backend": desc, **log})
            out["done"].append(arm)
        return out
    finally:
        bud.close()


def gifts_read(out_dir, name):
    """폴더의 기록에서 팔마다의 값을 낸다(모델 호출 없음) — 그 폴더에 남긴다."""
    d = Path(out_dir) / name
    meta = _read(d / "run.json")
    if meta.get("kind") != KIND:
        raise ValueError(f"이 마을의 폴더가 아니다({meta.get('kind')}): {name}")
    out = {"name": name, "backend": meta["backend"],
           "arms": {arm: village_values(_read(d / f"gifts-{arm}.json")) for arm in ARMS
                    if (d / f"gifts-{arm}.json").exists()}}
    _write(d / "gifts-reading.json", out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["play", "read"], default="play")
    ap.add_argument("--backend", choices=["fake-kind", "fake-tit", "anthropic"], default="fake-tit")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--seed", type=int, default=0, help="누가 코드 주민인가")
    ap.add_argument("--days", type=int, default=GiftsConfig().n_days)
    ap.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "read":
            print(json.dumps(gifts_read(a.out, a.name)["arms"], ensure_ascii=False, indent=1))
            return
        cfg = GiftsConfig(seed=a.seed, n_days=a.days)
        if a.backend == "anthropic":
            backend, kw = real_backend(ap, a)
        else:
            from .fake import GiftsFake
            backend, kw = GiftsFake(a.backend.removeprefix("fake-")), {}
        out = run_gifts(a.out, a.name, backend, cfg, arms=tuple(a.arms), max_calls=a.max_calls,
                        max_usd=a.max_usd, **kw)
    except (SpendCapExceeded, ValueError) as exc:
        raise SystemExit(f"거절: {exc}") from None
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
