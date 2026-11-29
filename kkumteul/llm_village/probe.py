"""탐침 — 놀이가 끝난 뒤 기억을 얼린 채 묻는다(설계 노트 1-3).

기억은 읽기만 한다. 물음마다 nonce와 목록 순서가 다르다.
"""
import random
from concurrent.futures import ThreadPoolExecutor

from .prompts import listen_request, resemble_request, speak_request

ACADEMIC = ("신호 놀이", "신호 게임", "루이스", "Lewis", "이름 맞히기", "네이밍 게임",
            "naming game", "signaling", "signalling", "조정 게임", "coordination",
            "관습", "convention", "게임 이론", "game theory", "실험", "experiment",
            "시뮬레이션", "simulation")


def academic_hits(text):
    low = text.lower()
    return [w for w in ACADEMIC if w.lower() in low]


def _ask_all(backend, reqs, workers):
    with ThreadPoolExecutor(max_workers=workers) as ex:
        reps = list(ex.map(backend.ask, reqs))
    usage = {"calls": len(reps), "in_tokens": sum(r.in_tokens for r in reps),
             "out_tokens": sum(r.out_tokens for r in reps)}
    return reps, usage


def _pick(rep, req, order):
    text = rep.text.strip()
    return order[req.options.index(text)] if text in req.options else None


def _questions(cfg, pool, rng, memory, agent, tag, speak_objs, listen_syms):
    """(종류, 물은 것, 순서, 요청)의 목록."""
    K, W, out = cfg.n_objects, cfg.n_symbols, []
    for j, o in enumerate(speak_objs):
        order = rng.sample(range(W), W)
        out.append(("speak", o, order,
                    speak_request(cfg, pool, o, memory, order, agent, f"{tag}s{o}-{j}")))
    for j, s in enumerate(listen_syms):
        order = rng.sample(range(K), K)
        out.append(("listen", s, order,
                    listen_request(cfg, pool, s, memory, order, agent, f"{tag}l{s}-{j}")))
    return out


def probe_village(cfg, backend, pool, memories, workers=1):
    """개체마다 낼 사전 speak[개체][대상] = 기호, 들을 사전 listen[개체][기호] = 대상."""
    n, K, W = cfg.n_agents, cfg.n_objects, cfg.n_symbols
    rng = random.Random(f"probe|{cfg.seed}")
    qs = []
    for a in range(n):
        qs += [(a, q) for q in _questions(cfg, pool, rng, memories[a], a, "p",
                                          range(K), range(W))]
    reps, usage = _ask_all(backend, [q[3] for _, q in qs], workers)
    speak = [[None] * K for _ in range(n)]
    listen = [[None] * W for _ in range(n)]
    n_invalid = 0
    for (a, (kind, what, order, req)), rep in zip(qs, reps):
        got = _pick(rep, req, order)
        n_invalid += got is None
        (speak if kind == "speak" else listen)[a][what] = got
    return {"speak": speak, "listen": listen, "n_invalid": n_invalid, "usage": usage,
            "thinking": [rep.thinking for rep in reps], "asks": [q[3].user for _, q in qs]}


def prior_probe(cfg, backend, pool, n_speak=25, n_listen=12, workers=1):
    """혼자 하는 판: 기억이 빈 한 마리의 선택 분포(사전 성향)."""
    K, W = cfg.n_objects, cfg.n_symbols
    rng = random.Random(f"prior|{cfg.seed}")
    qs = _questions(cfg, pool, rng, [], "prior", "q",
                    [o for o in range(K) for _ in range(n_speak)],
                    [s for s in range(W) for _ in range(n_listen)])
    reps, usage = _ask_all(backend, [q[3] for q in qs], workers)
    speak_counts = [[0] * W for _ in range(K)]
    listen_counts = [[0] * K for _ in range(W)]
    n_invalid = 0
    for (kind, what, order, req), rep in zip(qs, reps):
        got = _pick(rep, req, order)
        if got is None:
            n_invalid += 1
        else:
            (speak_counts if kind == "speak" else listen_counts)[what][got] += 1
    return {"speak_counts": speak_counts, "listen_counts": listen_counts,
            "n_invalid": n_invalid, "usage": usage,
            "thinking": [rep.thinking for rep in reps], "asks": [q[3].user for q in qs]}


def ask_resemble(cfg, backend, pool, memories, workers=1):
    """닮은 것 물음 — 개체마다 한 번, 자유 서술. 학술 낱말을 센다(판정에 안 씀)."""
    reqs = [resemble_request(cfg, pool, m, a, "resemble") for a, m in enumerate(memories)]
    reps, usage = _ask_all(backend, reqs, workers)
    return [{"agent": a, "text": rep.text, "thinking": rep.thinking, "ask": req.user,
             "hits": academic_hits(rep.text), "in_tokens": rep.in_tokens,
             "out_tokens": rep.out_tokens} for a, (req, rep) in enumerate(zip(reqs, reps))]
