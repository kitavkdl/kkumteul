"""기호 판 놀이 엔진 — 마을 하나를 처음부터 끝까지 돌린다.

개체 사이를 건너가는 것은 목록 안의 기호 하나뿐이다. 목록 밖의 답은 무효로
세고 그 만남은 실패로 적는다(다시 묻지 않는다, 기억에도 안 남긴다).
무작위 결정은 바퀴마다 미리 뽑으므로 호출을 나란히 보내도 기록이 같다.
"""
import random
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict

from .prompts import listen_request, speak_request


def _pick(reply, options):
    text = reply.text.strip()
    return options.index(text) if text in options else None


def _meet(cfg, backend, pool, plan, mem_s, mem_l):
    it = {"round": plan["round"], "speaker": plan["speaker"], "listener": plan["listener"],
          "object": plan["object"], "sent": None, "received": None, "picked": None,
          "ok": False, "invalid": None, "think_s": "", "think_l": "",
          "ask_s": None, "ask_l": None}     # 받은 물음 글 그대로(설계 노트 2-14 ⑤)
    nonce, replies = f"r{plan['round']}", []
    req = speak_request(cfg, pool, plan["object"], mem_s, plan["s_order"],
                        plan["speaker"], nonce)
    it["ask_s"] = req.user
    rep = backend.ask(req)
    replies.append(rep)
    it["think_s"] = rep.thinking
    k = _pick(rep, req.options)
    if k is None:
        it["invalid"] = "speaker"
        return it, replies
    it["sent"] = plan["s_order"][k]
    it["received"] = plan["noise"] if cfg.scramble else it["sent"]
    req = listen_request(cfg, pool, it["received"], mem_l, plan["o_order"],
                         plan["listener"], nonce)
    it["ask_l"] = req.user
    rep = backend.ask(req)
    replies.append(rep)
    it["think_l"] = rep.thinking
    k = _pick(rep, req.options)
    if k is None:
        it["invalid"] = "listener"
        return it, replies
    it["picked"] = plan["o_order"][k]
    it["ok"] = it["picked"] == it["object"]
    return it, replies


def play_village(cfg, backend, pool, workers=1):
    n, K, W = cfg.n_agents, cfg.n_objects, cfg.n_symbols
    assert n % 2 == 0 and len(pool) == W
    rng = random.Random(f"village|{cfg.seed}")
    memories = [[] for _ in range(n)]
    rounds, usage, n_invalid = [], {"calls": 0, "in_tokens": 0, "out_tokens": 0}, 0
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for r in range(cfg.n_rounds):
            order = rng.sample(range(n), n)
            plans = []
            for k in range(n // 2):
                a, b = order[2 * k], order[2 * k + 1]
                if rng.random() < 0.5:
                    a, b = b, a
                plans.append({"round": r, "speaker": a, "listener": b,
                              "object": rng.randrange(K),
                              "s_order": rng.sample(range(W), W),
                              "o_order": rng.sample(range(K), K),
                              "noise": rng.randrange(W)})
            done = list(ex.map(lambda p: _meet(cfg, backend, pool, p,
                                               memories[p["speaker"]],
                                               memories[p["listener"]]), plans))
            for it, replies in done:
                for rep in replies:
                    usage["calls"] += 1
                    usage["in_tokens"] += rep.in_tokens
                    usage["out_tokens"] += rep.out_tokens
                if it["invalid"]:
                    n_invalid += 1
                    continue
                for who, role, sym in ((it["speaker"], "speak", it["sent"]),
                                       (it["listener"], "listen", it["received"])):
                    rec = {"role": role, "object": it["object"], "symbol": sym,
                           "picked": it["picked"], "ok": it["ok"]}
                    keep = cfg.memory_len
                    memories[who] = (memories[who] + [rec])[-keep:] if keep else []
            rounds.append([it for it, _ in done])
    return {"config": asdict(cfg), "pool": list(pool), "objects": cfg.objects,
            "rounds": rounds, "memories": memories, "n_invalid": n_invalid,
            "usage": usage}
