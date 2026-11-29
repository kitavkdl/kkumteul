"""기호 판 지표(설계 노트 1-4). 탐침 = {"speak": [개체][대상], "listen": [개체][기호]}."""
from collections import Counter


def success_by_round(log):
    return [sum(it["ok"] for it in rnd) / len(rnd) for rnd in log["rounds"]]


def final_success(log, window):
    its = [it for rnd in log["rounds"][-window:] for it in rnd]
    return sum(it["ok"] for it in its) / len(its)


def convergence_round(log, level, window):
    """`window`바퀴 이동 평균이 `level` 이상이 되어 끝까지 유지되기 시작한 바퀴."""
    r = success_by_round(log)
    runs = [sum(r[i:i + window]) / window for i in range(len(r) - window + 1)]
    at = None
    for i in range(len(runs) - 1, -1, -1):
        if runs[i] < level - 1e-9:
            break
        at = i
    return at


def _top(col):
    """가장 많이 나온 값과 그 몫(동률은 번호가 낮은 쪽, 무효 None은 안 센다)."""
    c = Counter(v for v in col if v is not None)
    if not c:
        return None, 0.0
    best = max(c.values())
    return min(k for k, n in c.items() if n == best), best / len(col)


def top_symbols(probe):
    return [_top(col)[0] for col in zip(*probe["speak"])]


def agreement(probe):
    """마을 안 합의: 대상마다 으뜸 기호를 낸 개체의 몫, 대상 평균."""
    shares = [_top(col)[1] for col in zip(*probe["speak"])]
    return sum(shares) / len(shares)


def intelligibility(pa, pb, same=False, used_only=False):
    """통함 I(A→B): A 개체가 낸 기호를 B 개체가 풀어 맞히는 몫.

    same이면 자기 자신과의 짝은 뺀다. used_only면 듣는 마을에서 쓰이는
    기호만 센다(셀 것이 없으면 None).
    """
    used = {s for row in pb["speak"] for s in row if s is not None}
    hit = tot = 0
    for i, sa in enumerate(pa["speak"]):
        for j, lb in enumerate(pb["listen"]):
            if same and i == j:
                continue
            for o, s in enumerate(sa):
                if used_only and s not in used:
                    continue
                tot += 1
                hit += s is not None and lb[s] == o
    return hit / tot if tot else None


def intel_matrix(probes, used_only=False):
    return [[intelligibility(a, b, same=i == j, used_only=used_only)
             for j, b in enumerate(probes)] for i, a in enumerate(probes)]


def cross_agreement(probes):
    """마을 사이 일치 C: 대상마다 으뜸 기호가 같은 마을 짝의 몫, 대상 평균."""
    tops = [top_symbols(p) for p in probes]
    pairs = [(i, j) for i in range(len(tops)) for j in range(i + 1, len(tops))]
    if not pairs:
        return None
    K = len(tops[0])
    same = sum(tops[i][o] is not None and tops[i][o] == tops[j][o]
               for i, j in pairs for o in range(K))
    return same / (len(pairs) * K)


def prior_collision(speak_counts):
    """사전 충돌 확률 C_prior = Σ p(기호 | 대상)², 대상 평균."""
    vals = [sum((n / sum(row)) ** 2 for n in row) for row in speak_counts if sum(row)]
    return sum(vals) / len(vals)


def prior_top_share(speak_counts):
    """혼자 하는 판의 으뜸 기호 몫, 대상 평균."""
    vals = [max(row) / sum(row) for row in speak_counts if sum(row)]
    return sum(vals) / len(vals)
