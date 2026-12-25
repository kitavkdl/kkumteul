"""기호 판 실행기 — 마을 하나 = 파일 하나. 끝난 마을은 다시 안 돌린다.

    python -m kkumteul.llm_village.run --name <이름> --stage 0 --backend fake-learner

차례(설계 노트 1-5): 0단계 = 혼자 하는 판 + main 한 마을. 그 마을의 끝 성공률이
문턱 아래면 본판(`--stage main`)은 돌지 않는다. 호출 수 · 금액 상한을 넘기 전에 멈춘다.
"""
import argparse
import fcntl
import json
import math
import os
import threading
import time
from dataclasses import asdict, replace
from pathlib import Path

from .backend import BatchFailed, BatchMiss, in_chars
from .config import (BATCH_MISS_SYNC_SHARE, MODEL_RETRIES, N_MAIN, N_PRIOR_LISTEN, N_PRIOR_SPEAK, N_SCRAMBLE,
                     RETRY_BACKOFF_MAX_S, RETRY_WAIT_MAX_S, SCRAMBLE_SEED0, SPEND_CAP_USD,
                     JudgeConfig, VillageConfig)
from .game import play_village
from .judge import measure, verdict
from .metrics import (convergence_round, final_success, prior_collision,
                      prior_top_share)
from .probe import ask_resemble, prior_probe, probe_village
from .record import symbol_sheet
from .spend import SpendCapExceeded, SpendLedger, default_path
from .symbols import make_pool


class BudgetExceeded(RuntimeError):
    pass


_KEYS = ("calls", "retries", "in_tokens", "out_tokens", "usd", "usd_unconfirmed",
         "in_chars", "out_chars", "batched")


class Budgeted:
    """백엔드를 감싸 호출 수 · 금액을 세고, 상한을 넘기 전에 다음 호출을 거절한다.

    prices = (입력, 출력) 백만 토큰당 달러. 상한은 `ledger`(실행 폴더의 누적 장부)에
    적힌 것까지 더한 총량에 건다 — 같은 이름으로 다시 돌려도 계량기가 0으로 돌아가지
    않는다. `meter`는 이번 실행분, `total`은 장부의 누적.

    세는 법:
    - 보낸 요청 하나가 호출 하나다. 다시 보낸 것도 센다(다시 보내기는 여기서만 한다 —
      SDK의 자동 재시도는 끈다).
    - 보내기 전에 그 호출의 최악 값(`backend.ceiling_usd`)을 잡아 두고(`pending_usd`),
      답이 오면 실제 값으로 바꾼다. 동시에 떠 있는 호출까지 더해 상한 안이어야 보낸다.
    - 답을 못 받았는데 값이 나갔을 수 있는 호출(시간 초과 · 연결 끊김)은 최악 값을
      쓴 것으로 적는다(`usd_unconfirmed`). 죽은 실행이 남긴 `pending_usd`도 그렇게 친다.
    - 백엔드의 `classify(exc)` = (다시 보낼까, 값이 나갔을 수 있나, 기다릴 초 | None).
    - `spend`(누계 장부, `spend.SpendLedger`)를 주면 시작할 때 이 실행의 금액 상한을 거기
      올린다. 모든 실행을 합친 상한을 넘기면 `SpendCapExceeded`로 멈춘다(호출 0번).
      닫을 때(`close`) 쓴 값을 적는다.
    - 묶음(`ask_many`)은 물음 하나가 호출 하나다(`batched`에도 센다). 값은 백엔드의
      `batch_discount`배. 보내기 전에 묶음 전체의 최악 값을 잡아 두고, 답을 못 받은 채 끝나면
      그 값을 쓴 것으로 적는다. 다시 돌려 그 묶음을 이어받으면 실제 값으로 바로잡는다.
    """

    def __init__(self, backend, max_calls=None, max_usd=None, prices=(0.0, 0.0),
                 ledger=None, retries=0, sleep=time.sleep, spend=None):
        if spend is not None and (ledger is None or max_usd is None):
            raise ValueError("누계 장부에 올리려면 실행 장부(ledger)와 금액 상한(max_usd)이 있어야 한다")
        for cap in (max_calls, max_usd):       # nan · inf는 어떤 비교에도 안 걸린다
            if cap is not None and not (math.isfinite(cap) and cap >= 0):
                raise ValueError(f"상한은 0 이상의 유한한 수여야 한다: {cap}")
        self.backend, self.max_calls, self.max_usd, self.prices = \
            backend, max_calls, max_usd, prices
        self.retries, self._sleep = retries, sleep
        self._ceiling = getattr(backend, "ceiling_usd", None) or (lambda req: 0.0)
        # 모델을 섞은 백엔드는 물음마다 단가가 다르다
        self._prices_for = getattr(backend, "prices_for", None) or (lambda req: self.prices)
        self._classify = getattr(backend, "classify", None) or (lambda exc: (False, False, None))
        self.meter = dict.fromkeys(_KEYS, 0)
        self.meter["usd"] = self.meter["usd_unconfirmed"] = 0.0
        self.total = dict(self.meter)
        self._pending = 0.0
        self._lock = threading.Lock()
        self._path = Path(ledger) if ledger else None
        self._lockfile = self._spend = None
        if self._path:
            self._lockfile = os.open(self._path.parent, os.O_RDONLY)   # 폴더에 잠금
            try:
                fcntl.flock(self._lockfile, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                os.close(self._lockfile)
                raise RuntimeError(f"다른 실행이 이 장부를 쓰고 있다: {self._path}") from None
            try:
                fresh = not self._path.exists()
                if not fresh:
                    old = _read(self._path)
                    self.total.update({k: old[k] for k in _KEYS if k in old})
                    left = old.get("pending_usd", 0.0)   # 죽은 실행이 띄워 둔 호출
                    self.total["usd"] += left
                    self.total["usd_unconfirmed"] += left
                if spend is not None:      # 장부를 쓰기 전에 — 거절된 시도가 빈 장부를 남기지 않게
                    spend.open_run(self._path.parent, max_usd, self.total["usd"],
                                   _describe(backend), fresh=fresh)
                    self._spend = spend
                self._save()
            except BaseException:          # 깨진 장부 · 누계 상한 — 잠금을 놓고 멈춘다
                self.close()
                raise

    def close(self):
        if self._spend is not None:        # 실행 폴더의 잠금을 쥔 채로 누계 장부에 적는다
            spend, self._spend = self._spend, None
            spend.close_run(self._path.parent, self.total["usd"] + self._pending,
                            {k: self.total[k] for k in ("calls", "in_tokens", "out_tokens")})
        if self._lockfile is not None:
            os.close(self._lockfile)
            self._lockfile = None

    def _save(self):
        if self._path:
            _write(self._path, {**self.total, "pending_usd": self._pending})

    def _add(self, **delta):
        for k, v in delta.items():
            self.meter[k] += v
            self.total[k] += v

    def _admit(self, req):
        cap = self._ceiling(req)
        with self._lock:
            t = self.total
            if self.max_calls is not None and t["calls"] >= self.max_calls:
                raise BudgetExceeded(f"호출 수 상한 {self.max_calls}")
            if self.max_usd is not None and (
                    t["usd"] >= self.max_usd
                    or t["usd"] + self._pending + cap > self.max_usd):
                raise BudgetExceeded(f"금액 상한 ${self.max_usd}")
            self._add(calls=1)
            self._pending += cap
            self._save()
        return cap

    def _settle(self, cap, **delta):
        with self._lock:
            self._pending = max(0.0, self._pending - cap)
            self._add(**delta)
            self._save()

    def ask(self, req):
        for attempt in range(self.retries + 1):
            cap = self._admit(req)
            try:
                rep = self.backend.ask(req)
            except BaseException as exc:
                again, charged, wait = self._classify(exc) if isinstance(exc, Exception) \
                    else (False, True, None)
                lost = cap if charged else 0.0
                again = again and attempt < self.retries
                self._settle(cap, usd=lost, usd_unconfirmed=lost, retries=int(again))
                if not again:
                    raise
                self._sleep(min(wait, RETRY_WAIT_MAX_S) if wait is not None
                            else min(2 ** attempt, RETRY_BACKOFF_MAX_S))
                continue
            p_in, p_out = self._prices_for(req)
            self._settle(cap, in_tokens=rep.in_tokens, out_tokens=rep.out_tokens,
                         usd=(rep.in_tokens * p_in + rep.out_tokens * p_out) / 1e6,
                         in_chars=in_chars(req),
                         out_chars=len(rep.text) + len(rep.thinking))
            return rep

    @property
    def batched(self):
        """백엔드가 묶음 길을 켰는가 — `backend.ask_all`이 본다."""
        return bool(getattr(self.backend, "batched", False))

    def ask_many(self, reqs):
        """한 번 묻고 끝나는 물음들을 묶음 하나로 보낸다 → 답들(물음 차례 그대로).

        답을 못 받은 물음(서버 탈 · 기한 넘김)이 조금이면 하나씩 제값으로 다시 묻는다. 꼴이 틀려
        거절됐거나 많이 비었으면 `BatchFailed`로 멈춘다(조용히 제값으로 다 다시 묻지 않는다).
        """
        reqs = list(reqs)
        if not reqs:
            return []
        disc = getattr(self.backend, "batch_discount", 1.0)
        cap, new = sum(self._ceiling(r) for r in reqs) * disc, []

        def on_new():                      # 새 묶음을 보내기 직전 — 이어받을 때는 안 불린다
            with self._lock:
                t = self.total
                if self.max_calls is not None and t["calls"] + len(reqs) > self.max_calls:
                    raise BudgetExceeded(f"호출 수 상한 {self.max_calls}")
                if self.max_usd is not None and (
                        t["usd"] >= self.max_usd
                        or t["usd"] + self._pending + cap > self.max_usd):
                    raise BudgetExceeded(f"금액 상한 ${self.max_usd}")
                self._add(calls=len(reqs), batched=len(reqs))
                self._pending += cap
                self._save()
            new.append(cap)
            return {"reserved_usd": cap}

        try:
            items, old = self.backend.ask_batch(
                reqs, self._path.parent if self._path else None, on_new)
        except BaseException as exc:
            if new:                        # 보냈거나 보내려던 묶음 — 값이 나갔을 수 있으면 최악 값
                charged = self._classify(exc)[1] if isinstance(exc, Exception) else True
                lost = cap if charged else 0.0
                self._settle(cap, usd=lost, usd_unconfirmed=lost)
            raise
        got = [(q, r) for q, r in zip(reqs, items) if not isinstance(r, BatchMiss)]
        usd = sum(r.in_tokens * self.prices[0] + r.out_tokens * self.prices[1]
                  for _, r in got) / 1e6 * disc
        # 이어받은 묶음은 앞 실행이 최악 값으로 적어 두었다 — 그만큼 덜고 실제 값을 적는다
        back = 0.0 if new else min(old.get("reserved_usd", 0.0), self.total["usd_unconfirmed"])
        self._settle(cap if new else 0.0, usd=usd - back, usd_unconfirmed=-back,
                     in_tokens=sum(r.in_tokens for _, r in got),
                     out_tokens=sum(r.out_tokens for _, r in got),
                     in_chars=sum(in_chars(q) for q, _ in got),
                     out_chars=sum(len(r.text) + len(r.thinking) for _, r in got))
        miss = [i for i, r in enumerate(items) if isinstance(r, BatchMiss)]
        bad = [items[i] for i in miss if not items[i].retry]
        if bad:
            raise BatchFailed(f"묶음의 물음 {len(bad)}개가 꼴이 틀려 거절됐다: {bad[0].detail}")
        if len(miss) > max(1, len(reqs) * BATCH_MISS_SYNC_SHARE):
            raise BatchFailed(f"묶음의 물음 {len(reqs)}개 가운데 {len(miss)}개가 답을 못 받았다"
                              f"({items[miss[0]].kind}) — 하나씩 다시 묻지 않고 멈춘다")
        for i in miss:
            items[i] = self.ask(reqs[i])
        return items

    def room_for(self, n_calls):
        """다음 묶음(n_calls번)을 끝까지 돌릴 여유가 있는가 — 지금까지의 호출당 값으로 어림."""
        t = self.total
        if self.max_calls is not None and t["calls"] + n_calls > self.max_calls:
            return False
        if self.max_usd is not None:
            per = t["usd"] / t["calls"] if t["calls"] else 0.0
            if t["usd"] + per * n_calls > self.max_usd or t["usd"] >= self.max_usd:
                return False
        return True


def _village_calls(cfg, arm):
    n, K, W = cfg.n_agents, cfg.n_objects, cfg.n_symbols
    if arm == "prior":
        return K * N_PRIOR_SPEAK + W * N_PRIOR_LISTEN
    return cfg.n_rounds * n + (n * (K + W) if arm == "main" else 0) + n


def _jobs(stage, n_main, n_scramble):
    zero = [("prior", "prior", None), ("main-0", "main", 0)]
    rest = [(f"main-{i}", "main", i) for i in range(1, n_main)] + \
           [(f"scramble-{i}", "scramble", SCRAMBLE_SEED0 + i) for i in range(n_scramble)]
    return {"0": zero, "main": rest, "all": zero + rest}[stage]


def calls_needed(cfg, stage, n_main=N_MAIN, n_scramble=N_SCRAMBLE):
    return sum(_village_calls(cfg, arm) for _, arm, _ in _jobs(stage, n_main, n_scramble))


def _write(path, obj):
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False))
    os.replace(tmp, path)


def _read(path):
    return json.loads(path.read_text())


def keep_sheet(path, sheet):
    """지시문 전문을 실행 폴더에 쓴다. 같은 이름을 다른 지시문으로 다시 쓰지 못한다."""
    if path.exists():
        old = _read(path)["id"]
        if old != sheet["id"]:
            raise ValueError(f"'{path.parent.name}'은 다른 지시문으로 이미 쓰인 이름이다: "
                             f"{old} → {sheet['id']}")
    _write(path, sheet)


def _describe(backend):
    if hasattr(backend, "describe"):
        return backend.describe()
    name = type(backend).__name__
    return {"backend": name, "fake": name.endswith("Fake")}


def _usage(*parts):
    return {k: sum(p[k] for p in parts) for k in ("calls", "in_tokens", "out_tokens")}


def _run_job(job, cfg, pool, backend, workers, desc):
    name, arm, seed = job
    if arm == "prior":
        pr = prior_probe(cfg, backend, pool, N_PRIOR_SPEAK, N_PRIOR_LISTEN, workers)
        return {"name": name, "arm": arm, "config": asdict(cfg), "pool": pool,
                "backend": desc, "prior": pr, "usage": pr["usage"]}
    vcfg = replace(cfg, seed=seed, scramble=arm == "scramble")
    log = play_village(vcfg, backend, pool, workers)
    probe = probe_village(vcfg, backend, pool, log["memories"], workers) \
        if arm == "main" else None
    res = ask_resemble(vcfg, backend, pool, log["memories"], workers)
    res_usage = {"calls": len(res), "in_tokens": sum(r["in_tokens"] for r in res),
                 "out_tokens": sum(r["out_tokens"] for r in res)}
    usage = _usage(log["usage"], res_usage, *([probe["usage"]] if probe else []))
    return {"name": name, "arm": arm, "config": asdict(vcfg), "pool": pool,
            "backend": desc, "log": log, "probe": probe, "resemble": res, "usage": usage}


def _stage0_summary(d, cfg, jc):
    prior, v = _read(d / "prior.json"), _read(d / "main-0.json")
    final = final_success(v["log"], cfg.final_window)
    return {"main0_final": final, "go_on": final >= jc.stand_level,
            "main0_converged_at": convergence_round(v["log"], jc.solid_level,
                                                    cfg.final_window),
            "prior_top": prior_top_share(prior["prior"]["speak_counts"]),
            "C_prior": prior_collision(prior["prior"]["speak_counts"]),
            "usage": _usage(prior["usage"], v["usage"])}


def _full_summary(d, cfg, jc, n_main, n_scramble, desc):
    main = [_read(d / f"main-{i}.json") for i in range(n_main)]
    scr = [_read(d / f"scramble-{i}.json") for i in range(n_scramble)]
    prior = _read(d / "prior.json")
    values = measure(main, [s["log"] for s in scr], prior["prior"], cfg, jc,
                     resemble=[x["resemble"] for x in main + scr])
    return {"values": values, "verdict": verdict(values, jc), "backend": desc,
            "usage": _usage(prior["usage"], *[x["usage"] for x in main + scr])}


def run_stage(out_dir, name, stage, backend, cfg=VillageConfig(), jc=JudgeConfig(),
              n_main=N_MAIN, n_scramble=N_SCRAMBLE, pool_seed=0, max_calls=None, max_usd=None,
              prices=(0.0, 0.0), workers=1, describe=None, retries=0, spend=None):
    d = Path(out_dir) / name
    d.mkdir(parents=True, exist_ok=True)
    desc = describe or _describe(backend)
    pool = make_pool(cfg.n_symbols, pool_seed)
    meta = {"name": name, "config": asdict(cfg), "pool": pool, "backend": desc,
            "n_main": n_main, "n_scramble": n_scramble}
    if (d / "run.json").exists():
        old = _read(d / "run.json")
        if old != meta:
            raise ValueError(f"'{name}'은 다른 설정 · 모델로 이미 쓰인 이름이다: "
                             f"{ {k: old[k] for k in old if old[k] != meta.get(k)} }")
    else:
        _write(d / "run.json", meta)
    keep_sheet(d / "prompts.json", symbol_sheet(cfg, pool, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        return _run_jobs(d, stage, bud, cfg, jc, n_main, n_scramble, pool, workers, desc)
    finally:
        bud.close()


def _run_jobs(d, stage, bud, cfg, jc, n_main, n_scramble, pool, workers, desc):
    out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
           "ledger": bud.total, "summary": None}
    if stage == "main":
        if not ((d / "prior.json").exists() and (d / "main-0.json").exists()):
            out["status"] = "stage0-missing"
            return out
        if not _stage0_summary(d, cfg, jc)["go_on"]:
            out["status"] = "stage0-below"
            return out
    for job in _jobs(stage, n_main, n_scramble):
        path = d / f"{job[0]}.json"
        if path.exists():
            out["skipped"].append(job[0])
            continue
        if stage == "all" and job[0] == "main-1" and \
                not _stage0_summary(d, cfg, jc)["go_on"]:
            out["status"] = "stage0-below"
            break
        if not bud.room_for(_village_calls(cfg, job[1])):
            out["status"] = "budget"
            break
        try:
            _write(path, _run_job(job, cfg, pool, bud, workers, desc))
        except BudgetExceeded:
            out["status"] = "budget"
            break
        out["done"].append(job[0])
    if (d / "prior.json").exists() and (d / "main-0.json").exists():
        s0 = _stage0_summary(d, cfg, jc)
        _write(d / "summary-0.json", s0)
        out["summary"] = s0
    names = [j[0] for j in _jobs("all", n_main, n_scramble)]
    if all((d / f"{n}.json").exists() for n in names):
        out["summary"] = _full_summary(d, cfg, jc, n_main, n_scramble, desc)
        _write(d / "summary.json", out["summary"])
    return out


FAKES = {"fake-learner": "LearnerFake", "fake-prior": "PriorFake",
         "fake-random": "RandomFake"}


def real_backend(ap, a):
    """실제 모델 백엔드와 실행기에 넘길 것 — 값 · 다시 보내기 · 누계 장부(늘 붙는다)."""
    from . import anthropic_backend
    if a.max_calls is None or a.max_usd is None or not a.model or not a.effort:
        ap.error("실제 모델은 --model · --effort · --max-calls · --max-usd를 모두 적어야 한다")
    more = {"max_tokens": a.max_tokens} if getattr(a, "max_tokens", None) else {}
    if getattr(a, "batch", False):         # 한 번 묻는 물음들만 묶음으로(값 절반 · 답이 늦다)
        more["batch"] = True
    backend = anthropic_backend.AnthropicBackend(a.model, a.effort, **more)
    spend = SpendLedger(a.spend_ledger or default_path(), SPEND_CAP_USD)
    return backend, {"prices": backend.prices, "retries": MODEL_RETRIES, "spend": spend}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["0", "main", "all"], default="0")
    ap.add_argument("--backend", choices=[*FAKES, "anthropic"], default="fake-learner")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--batch", action="store_true",
                    help="한 번 묻고 끝나는 물음들(닮은 것 물음 등)을 묶음 호출로 보낸다(실제 모델만 — "
                         "값 절반 · 대개 한 시간 안. 기다리다 끊기면 같은 명령으로 이어받는다)")
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    if a.backend == "anthropic":
        backend, kw = real_backend(ap, a)
    else:
        from . import fake
        backend, kw = getattr(fake, FAKES[a.backend])(seed=0), {}
    try:
        out = run_stage(a.out, a.name, a.stage, backend, max_calls=a.max_calls,
                        max_usd=a.max_usd, workers=a.workers, **kw)
    except SpendCapExceeded as exc:
        raise SystemExit(f"거절: {exc}") from None
    s = out["summary"] or {}
    print(json.dumps({"status": out["status"], "done": out["done"],
                      "skipped": out["skipped"], "meter": out["meter"],
                      "verdict": s.get("verdict"),
                      "stage0": {k: s[k] for k in ("main0_final", "go_on", "prior_top")
                                 if k in s}}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
