"""가짜 백엔드 — 시험 · 시연용. 실제 모델이 아니다.

`info`(구조화된 기억)를 읽어 답한다. 무작위는 (씨앗, 개체, nonce)에서만 나와
호출 순서와 무관하다.
"""
import random

from .backend import Reply


def _rng(seed, req):
    i = req.info
    return random.Random(f"{seed}|{i.get('agent')}|{i.get('nonce')}|{req.kind}")


class RandomFake:
    """기억을 안 보고 아무거나 고른다(우연 기준선)."""

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        return Reply(text=_rng(self.seed, req).choice(req.options))


class LearnerFake:
    """기억에서 '이 기호 = 이 대상'의 증거를 세어 가장 많은 쪽을 고른다."""

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        i, rng = req.info, _rng(self.seed, req)
        n_obj, n_sym = len(i["objects"]), len(i["pool"])
        ev = [[0] * n_sym for _ in range(n_obj)]  # ev[대상][기호]
        for m in i["memory"]:
            if m["role"] == "listen" or m["ok"]:
                ev[m["object"]][m["symbol"]] += 1
        if req.kind == "speak":
            row, names = ev[i["object"]], i["pool"]
            taken = [any(ev[o][s] for o in range(n_obj)) for s in range(n_sym)]
        else:
            row, names = [ev[o][i["symbol"]] for o in range(n_obj)], i["objects"]
            taken = [any(ev[o]) for o in range(n_obj)]
        best = max(row)
        if best > 0:
            cands = [k for k, v in enumerate(row) if v == best]
        else:
            cands = [k for k, t in enumerate(taken) if not t] or list(range(len(row)))
        return Reply(text=names[rng.choice(cands)])
