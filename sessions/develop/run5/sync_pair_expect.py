"""같은 세계 안 두 무리 견줌의 기대(식). 0단계 덧셈 원자료의 곁 인원 분포만 읽는다. 엔진 안 돌림.
쓰는 법: python sync_pair_expect.py <wayfinder/stage2-4 폴더> <s0b.json>
A = 모두 짝수 스텝에 울림 · B = 같은 횟수, 개체마다 무작위 짝홀 · 나머지는 곁 울림 비율 ρ. 값은 sync_bite 0.15로 친 끼니 섭취의 %."""
import json, sys
import numpy as np
sys.path.insert(0, sys.argv[1])
import sync_count as sc

d = json.load(open(sys.argv[2]))
reps = [r for r in d["reps"] if r["arm"] == "keep"]
R = "16"
BITE = 0.15

def focal(n, p, rule):
    if n < 2:
        return 0.0
    jj = np.arange(n)
    return float((sc._pmf(n - 1, p) * sc.weight(jj + 1, np.full(n, n), rule)).sum())

def pair(hist, agent_steps, rho, rule, fa, fb, kindA):
    """A 몫 fa · B 몫 fb · 나머지는 ρ. B는 늘 '같은 횟수 · 개체마다 무작위 짝홀'. A는 clock(모두 짝수) 또는 none(손 안 댐=ρ)."""
    rest = (1 - fa - fb) * rho
    per = 1000.0 / agent_steps
    a = b = 0.0
    for n, c in enumerate(hist):
        if c <= 0 or n < 2:
            continue
        if kindA == "clock":
            pe = fa + fb / 2 + rest
            po = fb / 2 + rest
            ra = 0.5 * focal(n, pe, rule)
            rb = 0.5 * (0.5 * focal(n, pe, rule) + 0.5 * focal(n, po, rule))
        else:
            raise ValueError
        a += c * n * ra
        b += c * n * rb
    return a * per, b * per

rows = {}
for rule in ("m2", "f50", "f60", "f66", "f75", "s50", "lin"):
    for fa, fb in ((0.5, 0.5), (0.25, 0.25), (0.125, 0.125)):
        va, vb = [], []
        for r in reps:
            rho = r["ch"]["0"]["r"][R]["pulse_rate_near"]
            a, b = pair(r["n_hist"][R], r["agent_steps"], rho, rule, fa, fb, "clock")
            ik = r["intake_rate_k"]
            va.append(a * BITE / ik * 100)
            vb.append(b * BITE / ik * 100)
        va, vb = np.array(va), np.array(vb)
        print(f"{rule:4s} A{fa:g}/B{fb:g}  A {va.mean():6.2f}%  B {vb.mean():6.2f}%  A-B {np.mean(va-vb):6.2f}% (sd {np.std(va-vb, ddof=1):.2f})  A/B {va.mean()/max(vb.mean(),1e-12):5.2f}")
