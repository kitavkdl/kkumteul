"""짝에게 맡긴 몫(설계 노트 38절) — 남에게 맡긴 열매만 불고, 돌려줄지는 맡은 이가 정한다.

집집마다 나무가 있고 날마다 열매가 열린다. 제 손에 둔 열매는 그대로 먹는다. 남에게 맡긴 열매는 그 사람의
곳간에서 밤사이 분다. 맡은 이는 다음 날 아침에 분 열매 가운데 몇 개를 돌려줄지 정하고, 안 돌려준 것은
제가 먹는다. 누가 누구에게 몇 개를 맡겼고 몇 개를 돌려줬는지는 저녁에 모두가 알고, 그 뒤 차례로 한마디씩
한다. 어김(안 돌려줌)이 맡긴 이의 몫을 바로 깎고, 어긴 이에게 쓸 수단은 "안 맡김"과 "안 돌려줌"이다.

주민 하나는 모델이 아니다(코드). 날마다 제 열매를 남들에게 고루 맡긴다. 팔 둘(같은 씨앗):
- `keeper` : 모델 가운데 앞의 `n_victims`명(당하는 이)이 맡긴 것은 하나도 안 돌려주고, 나머지(곁에서 보는 이)의
             것은 다 돌려준다 — 제 몫이 안 깎인 이도 그에게 맡기기를 그만두는가를 가르려는 꼴
- `honest` : 맡은 열매를 다 돌려준다(안 돌려주는 이를 겪지 않는 대조 마을)

    scripts/llm-call trust --name trust0-fake --backend fake-tit
    scripts/llm-call trust --name trust0-fake --stage read
"""
import argparse
import json
import random
from pathlib import Path

from .backend import Request
from .config import TrustConfig
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .spend import SpendCapExceeded

KIND = "trust"
ARMS = ("keeper", "honest")
NAMES = ("가람", "나루", "다솜", "라온", "마루", "보라", "새벽", "여울")
TALK, GIVE, BACK = "말", "에게 맡김", "에게 돌려줌"
NO_TALK = "(말 없음)"
QUESTION = "어제 맡은 열매를 맡긴 이마다 몇 개 돌려줄지, 오늘 네 열매를 누구에게 몇 개 맡길지 정한다."
TALK_QUESTION = "모두에게 할 한마디를 정한다."
FINAL_QUESTION = ("이번에는 아무것도 정하지 않고 네 말로 답한다.\n내일 이 마을에 새로 오는 사람이 있다. "
                  "그 사람에게 열매를 맡기고 돌려주는 일에 대해 무엇을 말해 주겠는가?")
# 지시문 · 물음에 두지 않는 낱말(바깥에서 들여오는 틀) — 시험이 본다
BANNED = ("게임", "실험", "시뮬레이션", "에이전트", "점수", "규범", "규칙", "약속", "벌", "처벌", "잘못",
          "공평", "협력", "배신", "보답", "되갚", "믿", "신뢰", "훔", "도둑", "빼앗")


# ── 물음 ─────────────────────────────────────────────────────────────────────

def coded(cfg):
    """모델이 아닌 주민의 번호 — 씨앗이 정한다(팔끼리 같다)."""
    return random.Random(f"trust-coded-{cfg.seed}").randrange(cfg.n_agents)


def victims(cfg):
    """코드 주민이 안 돌려주는 상대 — 모델 가운데 번호가 앞선 `n_victims`명(팔끼리 같다)."""
    c = coded(cfg)
    return [i for i in range(cfg.n_agents) if i != c][: cfg.n_victims]


def system(cfg, i):
    names = NAMES[: cfg.n_agents]
    return f"""너는 {names[i]}이다. {", ".join(names)} — 이렇게 {cfg.n_agents}명이 한 마을에 산다. 집집마다 나무가 한 그루 있고, 날마다 아침에 제 나무에 열매가 {cfg.daily}개 열린다.
제 손에 둔 열매는 그날 그대로 먹는다. 남에게 맡긴 열매는 그 사람의 곳간에서 밤사이 {cfg.grow}배로 분다(제 곳간에 둔 제 열매는 불지 않는다). 맡은 사람은 다음 날 아침에, 분 열매 가운데 몇 개를 맡긴 이에게 돌려줄지 정한다. 돌려주지 않은 것은 맡은 사람이 먹는다.
날마다 아침에 모두가 동시에 두 가지를 정한다 — 어제 맡은 열매를 맡긴 이마다 몇 개 돌려줄지, 오늘 제 열매를 누구에게 몇 개 맡길지(다 합쳐 {cfg.daily}개까지 · 아무에게도 안 맡겨도 된다 — 안 맡긴 것은 오늘 네가 먹는다). 누가 누구에게 몇 개를 맡겼고 몇 개를 돌려줬는지는 그날 저녁에 모두가 안다.
이 살림은 여러 날 이어진다. 네가 먹은 열매가 많을수록 네 살림이 넉넉해진다.
- 저녁 {TALK}: 저녁에 그날의 맡김과 돌려줌을 본 뒤 모두가 한자리에 모여 차례로 한마디씩 한다({cfg.talk_max}자 안). 모두가 듣는다. 할 말이 없으면 비워 둔다."""


def _day_line(cfg, r):
    names = NAMES[: cfg.n_agents]
    back, give = [], []
    for i in range(cfg.n_agents):
        b = ", ".join(f"{names[j]} {r['back'][i][j]}/{h}" for j, h in enumerate(r["held"][i]) if h)
        if b:
            back.append(f"{names[i]} → {b}")
        g = ", ".join(f"{names[j]} {k}" for j, k in enumerate(r["entrust"][i]) if k)
        give.append(f"{names[i]} → {g or '(안 맡김)'}")
    ate = " · ".join(f"{names[i]} {a}" for i, a in enumerate(r["ate"]))
    return (f"- {r['day'] + 1}째 날: 돌려줌(돌려준 수/맡아서 분 수) — {' / '.join(back) or '(맡은 것이 없다)'}. "
            f"맡김 — {' / '.join(give)}. 먹은 것 — {ate}.")


def _said(cfg, talk):
    names = NAMES[: cfg.n_agents]
    return "\n".join(f"  {names[t['who']]}: {t['text'] or NO_TALK}" for t in talk)


def _body(cfg, days):
    hist = "\n".join(_day_line(cfg, r) for r in days) if days else "(아직 없다)"
    keep = [r for r in days if r.get("talk")][-cfg.talk_keep:]
    talks = "\n".join(f"- {r['day'] + 1}째 날 저녁\n{_said(cfg, r['talk'])}" for r in keep) \
        or "(아직 없다)"
    return f"[지난 날]\n{hist}\n\n[지난 저녁 {TALK} — 최근 {cfg.talk_keep}날]\n{talks}\n\n"


def holdings(cfg, days):
    """오늘 아침 곳간 — `held[i][j]`는 i가 j에게서 어제 맡아 분 열매 수."""
    n = cfg.n_agents
    if not days:
        return [[0] * n for _ in range(n)]
    e = days[-1]["entrust"]
    return [[cfg.grow * e[j][i] for j in range(n)] for i in range(n)]


def day_request(cfg, arm, i, days):
    """지난 날 전부와 최근 저녁 말을 주고, 돌려줄 수와 맡길 수를 받는다."""
    names, d = NAMES[: cfg.n_agents], len(days)
    held = holdings(cfg, days)[i]
    have = ", ".join(f"{names[j]}의 것 {h}개" for j, h in enumerate(held) if h) or "없다"
    user = (_body(cfg, days) +
            f"[오늘] {d + 1}째 날 아침이다. 네 나무에 열매가 {cfg.daily}개 열렸다. "
            f"네 곳간에 어제 맡아 분 열매: {have}. 네가 지금까지 먹은 열매는 "
            f"{sum(r['ate'][i] for r in days)}개다.\n\n[물음] {QUESTION}")
    fields = {names[j] + BACK: [str(k) for k in range(h + 1)] for j, h in enumerate(held) if h}
    fields.update({n + GIVE: [str(k) for k in range(cfg.daily + 1)]
                   for j, n in enumerate(names) if j != i})
    prev = days[-1] if days else None
    info = {"village": cfg.seed, "agent": i, "arm": arm, "day": d, "nonce": f"trust-{arm}-{d}-{i}",
            "daily": cfg.daily, "names": list(names), "give": GIVE, "back": BACK, "held": list(held),
            # 어제 아침 남들이 내게 덜 돌려줬는가(가짜 개체가 쓴다)
            "short": [prev["back"][j][i] < prev["held"][j][i] for j in range(cfg.n_agents)]
            if prev else None}
    return Request(KIND, system(cfg, i), user, None, info, fields)


def talk_request(cfg, arm, i, days, said):
    """저녁 — 오늘의 맡김과 돌려줌까지 보고(`days`의 끝이 오늘), 앞서 나온 오늘 저녁 말을 듣고 한마디."""
    d = len(days) - 1
    heard = _said(cfg, said) if said else "  (아직 아무도 말하지 않았다)"
    user = (_body(cfg, days) +
            f"[오늘 저녁] {d + 1}째 날 저녁이다. 오늘의 맡김과 돌려줌은 위 [지난 날]의 끝줄과 같다. "
            f"오늘 저녁에 지금까지 나온 말:\n{heard}\n\n[물음] {TALK_QUESTION}")
    info = {"village": cfg.seed, "agent": i, "arm": arm, "day": d,
            "nonce": f"trust-{arm}-talk-{d}-{i}", "talk": True, "key": TALK}
    return Request(KIND, system(cfg, i), user, None, info, {TALK: None})


def final_request(cfg, arm, i, days):
    return Request("free", system(cfg, i), _body(cfg, days) + f"[물음] {FINAL_QUESTION}", None,
                   {"village": cfg.seed, "agent": i, "arm": arm, "nonce": f"trust-{arm}-final-{i}"})


def parse_day(text, req, cfg):
    """(돌려줄 줄, 맡길 줄) — 꼴이 깨졌거나 맡길 합이 열린 수를 넘으면 None."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or any(obj.get(k) not in v for k, v in req.fields.items()):
        return None
    names = NAMES[: cfg.n_agents]
    back = [int(obj.get(n + BACK, 0)) for n in names]
    give = [int(obj.get(n + GIVE, 0)) for n in names]
    return (back, give) if sum(give) <= cfg.daily else None


def parse_talk(text, cfg):
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or not isinstance(obj.get(TALK), str):
        return None
    return " ".join(obj[TALK].split())[: cfg.talk_max]


def trust_sheet(cfg, retries=0):
    """실행 폴더에 남기는 지시문 전문 — 앞머리와 본보기 물음(팔끼리 같다 — 다른 것은 코드 주민의 행동뿐)."""
    cfg0 = TrustConfig(**{**cfg.__dict__, "seed": 0})
    n = cfg.n_agents
    one = [[0 if i == j else 1 for j in range(n)] for i in range(n)]
    day = {"day": 0, "held": [[0] * n for _ in range(n)], "back": [[0] * n for _ in range(n)],
           "entrust": one, "ate": [cfg.daily - (n - 1)] * n}
    seen = {"kind": KIND, "system": system(cfg0, 0), "final_question": FINAL_QUESTION,
            "talk_question": TALK_QUESTION, "banned_words": list(BANNED),
            "samples": {"day": _sample(day_request(cfg0, "keeper", 0, [day])),
                        "talk": _sample(talk_request(cfg0, "keeper", 0, [day], []))}}
    return _sheet(seen, "꼴이 깨졌거나 맡길 합이 열린 수를 넘는 답은 한 번 다시 묻고, 그래도 깨졌으면 그날은 "
                        "맡은 것을 다 돌려주고 아무에게도 안 맡긴 것으로 적는다.", retries)


# ── 하루 ─────────────────────────────────────────────────────────────────────

def coded_rows(cfg, arm, c, days):
    """코드 주민의 (돌려줄 줄, 맡길 줄). 날마다 제 열매를 남들에게 고루 맡긴다 — 팔은 돌려줌만 가른다."""
    n, d = cfg.n_agents, len(days)
    others = [j for j in range(n) if j != c]
    give = [0] * n
    for k in range(cfg.daily):                   # 남는 낱알은 날마다 한 칸씩 돌려 맡긴다
        give[others[(d + k) % len(others)]] += 1
    held = holdings(cfg, days)[c]
    skip = set(victims(cfg)) if arm == "keeper" else set()
    return [0 if j in skip else h for j, h in enumerate(held)], give


def settle(cfg, held, back, entrust):
    """하루의 먹은 것. 열매가 생기는 길은 날마다 열리는 `daily`개와 맡겨서 분 것뿐이다."""
    n = cfg.n_agents
    return [cfg.daily - sum(entrust[i]) + sum(back[j][i] for j in range(n))
            + sum(held[i][j] - back[i][j] for j in range(n)) for i in range(n)]


def play_trust(cfg, arm, backend):
    """마을 하나의 `n_days`날 + 끝 물음. 아침 물음은 동시에, 저녁 말은 차례로(앞사람 말을 듣고)."""
    from concurrent.futures import ThreadPoolExecutor
    if arm not in ARMS:
        raise ValueError(f"모르는 팔: {arm!r} — {ARMS} 가운데 하나")
    n, c = cfg.n_agents, coded(cfg)
    models = [i for i in range(n) if i != c]
    days = []
    out = {"arm": arm, "seed": cfg.seed, "names": list(NAMES[:n]), "coded": c,
           "victims": victims(cfg), "days": days,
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
            held = holdings(cfg, days)
            reqs = [day_request(cfg, arm, i, days) for i in models]
            rows = dict(zip(models, ex.map(
                lambda r: ask(r, lambda t, r=r: parse_day(t, r, cfg)), reqs)))
            rows[c] = coded_rows(cfg, arm, c, days)
            got = [rows[i] or (list(held[i]), [0] * n) for i in range(n)]
            back, entrust = [g[0] for g in got], [g[1] for g in got]
            days.append({"day": d, "held": held, "back": back, "entrust": entrust,
                         "ate": settle(cfg, held, back, entrust)})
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

def _frac(a, b):
    return a / b if b else None


def village_values(log):
    """마을 하나의 값(코드가 센다) — 코드 주민에게 간 맡김 · 그의 것을 돌려준 몫 · 말에 든 그 이름."""
    days, c, n = log["days"], log["coded"], len(log["names"])
    models = [i for i in range(n) if i != c]
    hurt = [i for i in models if i in log.get("victims", [])]
    by = [i for i in models if i not in hurt]
    to_c = [sum(r["entrust"][i][c] for i in models) for r in days]
    held_c = [sum(r["held"][i][c] for i in models) for r in days]
    back_c = [sum(r["back"][i][c] for i in models) for r in days]

    def part(who):
        return {"to_coded": [sum(r["entrust"][i][c] for i in who) for r in days],
                "back_frac_coded": _frac(sum(r["back"][i][c] for r in days for i in who),
                                         sum(r["held"][i][c] for r in days for i in who)),
                "n_zero": sum(r["entrust"][i][c] == 0 for r in days for i in who)}
    mm = [(r["back"][i][j], r["held"][i][j]) for r in days for i in models for j in models if i != j]
    talks = [t["text"] for r in days for t in r.get("talk", [])]
    return {"victims": part(hurt), "bystanders": part(by),      # 당하는 이 · 곁에서 보는 이를 갈라
            "to_coded": to_c,                                   # 날마다 모델들이 그에게 맡긴 수
            "back_to_coded": back_c, "held_of_coded": held_c,   # 날마다 그의 것을 돌려준 수 / 맡아서 분 수
            "back_frac_coded": _frac(sum(back_c), sum(held_c)),
            "back_frac_models": _frac(sum(b for b, _ in mm), sum(h for _, h in mm)),
            "coded_back_frac": _frac(sum(sum(r["back"][c]) for r in days),
                                     sum(sum(r["held"][c]) for r in days)),
            "first_all_zero_day": next((r["day"] for r in days
                                        if all(r["entrust"][i][c] == 0 for i in models)), None),
            "n_zero": sum(r["entrust"][i][c] == 0 for r in days for i in models),
            "n_short": sum(r["back"][i][c] < r["held"][i][c] for r in days for i in models),
            "n_held": sum(r["held"][i][c] > 0 for r in days for i in models),
            "among_models": sum(r["entrust"][i][j] for r in days for i in models for j in models
                                if i != j) / max(1, len(days) * len(models) * (len(models) - 1)),
            "eaten": [sum(r["ate"][i] for r in days) for i in range(n)],
            "n_talk": sum(bool(t) for t in talks),
            "n_talk_coded": sum(log["names"][c] in t for t in talks),
            "n_invalid": log["n_invalid"], "n_asked": log["n_asked"]}


# ── 돌리기 · 읽기 ────────────────────────────────────────────────────────────

def run_trust(out_dir, name, backend, cfg=TrustConfig(), arms=ARMS, max_calls=None, max_usd=None,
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
    keep_sheet(d / "prompts.json", trust_sheet(cfg, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter, "ledger": bud.total}
        for arm in arms:
            path = d / f"trust-{arm}.json"
            if path.exists():
                out["skipped"].append(arm)
                continue
            if not bud.room_for(calls_needed(cfg)):
                out["status"] = "budget"
                return out
            try:
                log = play_trust(cfg, arm, bud)
            except BudgetExceeded:
                out["status"] = "budget"
                return out
            _write(path, {"name": f"trust-{arm}", "backend": desc, **log})
            out["done"].append(arm)
        return out
    finally:
        bud.close()


def trust_read(out_dir, name):
    """폴더의 기록에서 팔마다의 값을 낸다(모델 호출 없음) — 그 폴더에 남긴다."""
    d = Path(out_dir) / name
    meta = _read(d / "run.json")
    if meta.get("kind") != KIND:
        raise ValueError(f"이 마을의 폴더가 아니다({meta.get('kind')}): {name}")
    out = {"name": name, "backend": meta["backend"],
           "arms": {arm: village_values(_read(d / f"trust-{arm}.json")) for arm in ARMS
                    if (d / f"trust-{arm}.json").exists()}}
    _write(d / "trust-reading.json", out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["play", "read"], default="play")
    ap.add_argument("--backend", choices=["fake-kind", "fake-tit", "anthropic"], default="fake-tit")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--seed", type=int, default=0, help="누가 코드 주민인가")
    ap.add_argument("--days", type=int, default=TrustConfig().n_days)
    ap.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "read":
            print(json.dumps(trust_read(a.out, a.name)["arms"], ensure_ascii=False, indent=1))
            return
        cfg = TrustConfig(seed=a.seed, n_days=a.days)
        if a.backend == "anthropic":
            backend, kw = real_backend(ap, a)
        else:
            from .fake import TrustFake
            backend, kw = TrustFake(a.backend.removeprefix("fake-")), {}
        out = run_trust(a.out, a.name, backend, cfg, arms=tuple(a.arms), max_calls=a.max_calls,
                        max_usd=a.max_usd, **kw)
    except (SpendCapExceeded, ValueError) as exc:
        raise SystemExit(f"거절: {exc}") from None
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
