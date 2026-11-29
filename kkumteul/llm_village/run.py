"""기호 판 실행기 — 마을 하나 = 파일 하나. 끝난 마을은 다시 안 돌린다.

    python -m kkumteul.llm_village.run --name <이름> --stage 0 --backend fake-learner

차례(설계 노트 1-5): 0단계 = 혼자 하는 판 + main 한 마을. 그 마을의 끝 성공률이
문턱 아래면 본판(`--stage main`)은 돌지 않는다. 호출 수 · 금액 상한을 넘기 전에 멈춘다.
"""
import argparse
import json
import os
import threading
from dataclasses import asdict, replace
from pathlib import Path

from .config import (N_MAIN, N_PRIOR_LISTEN, N_PRIOR_SPEAK, N_SCRAMBLE, SCRAMBLE_SEED0,
                     JudgeConfig, VillageConfig)
from .game import play_village
from .judge import measure, verdict
from .metrics import (convergence_round, final_success, prior_collision,
                      prior_top_share)
from .probe import ask_resemble, prior_probe, probe_village
from .symbols import make_pool


class BudgetExceeded(RuntimeError):
    pass


class Budgeted:
    """백엔드를 감싸 호출 수 · 금액을 세고, 상한을 넘으면 다음 호출을 거절한다.

    prices = (입력, 출력) 백만 토큰당 달러.
    """

    def __init__(self, backend, max_calls=None, max_usd=None, prices=(0.0, 0.0)):
        self.backend, self.max_calls, self.max_usd, self.prices = \
            backend, max_calls, max_usd, prices
        self.meter = {"calls": 0, "in_tokens": 0, "out_tokens": 0, "usd": 0.0,
                      "in_chars": 0, "out_chars": 0}
        self._lock = threading.Lock()

    def ask(self, req):
        m = self.meter
        with self._lock:
            if self.max_calls is not None and m["calls"] >= self.max_calls:
                raise BudgetExceeded(f"호출 수 상한 {self.max_calls}")
            if self.max_usd is not None and m["usd"] >= self.max_usd:
                raise BudgetExceeded(f"금액 상한 ${self.max_usd}")
            m["calls"] += 1
        rep = self.backend.ask(req)
        with self._lock:
            m["in_tokens"] += rep.in_tokens
            m["out_tokens"] += rep.out_tokens
            m["usd"] += (rep.in_tokens * self.prices[0]
                         + rep.out_tokens * self.prices[1]) / 1e6
            m["in_chars"] += len(req.system) + len(req.user)
            m["out_chars"] += len(rep.text) + len(rep.thinking)
        return rep

    def room_for(self, n_calls):
        """다음 묶음(n_calls번)을 끝까지 돌릴 여유가 있는가 — 지금까지의 호출당 값으로 어림."""
        m = self.meter
        if self.max_calls is not None and m["calls"] + n_calls > self.max_calls:
            return False
        if self.max_usd is not None:
            per = m["usd"] / m["calls"] if m["calls"] else 0.0
            if m["usd"] + per * n_calls > self.max_usd or m["usd"] >= self.max_usd:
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
    values = measure(main, [s["log"] for s in scr], prior["prior"], cfg, jc)
    return {"values": values, "verdict": verdict(values, jc), "backend": desc,
            "usage": _usage(prior["usage"], *[x["usage"] for x in main + scr])}


def run_stage(out_dir, name, stage, backend, cfg=VillageConfig(), jc=JudgeConfig(),
              n_main=N_MAIN, n_scramble=N_SCRAMBLE, pool_seed=0, max_calls=None, max_usd=None,
              prices=(0.0, 0.0), workers=1, describe=None):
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
    bud = Budgeted(backend, max_calls, max_usd, prices)
    out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter, "summary": None}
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
    a = ap.parse_args(argv)
    prices = (0.0, 0.0)
    if a.backend == "anthropic":
        from .anthropic_backend import AnthropicBackend
        if a.max_calls is None or a.max_usd is None or not a.model or not a.effort:
            ap.error("실제 모델은 --model · --effort · --max-calls · --max-usd를 모두 적어야 한다")
        backend = AnthropicBackend(a.model, a.effort)
        prices = backend.prices
    else:
        from . import fake
        backend = getattr(fake, FAKES[a.backend])(seed=0)
    out = run_stage(a.out, a.name, a.stage, backend, max_calls=a.max_calls,
                    max_usd=a.max_usd, prices=prices, workers=a.workers)
    s = out["summary"] or {}
    print(json.dumps({"status": out["status"], "done": out["done"],
                      "skipped": out["skipped"], "meter": out["meter"],
                      "verdict": s.get("verdict"),
                      "stage0": {k: s[k] for k in ("main0_final", "go_on", "prior_top")
                                 if k in s}}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
