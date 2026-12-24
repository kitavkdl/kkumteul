"""판정. 기준은 docs/norm-fallow-1224.md "고정 값" 절 그대로이며 결과를 본 뒤 바꾸지 않는다."""
import json, sys
from pathlib import Path
import numpy as np
from .run import BIN, adherence, taboo_of

FORMED, HALF, WIN = 0.5, 0.5, 1000


def load(d, arm, seeds):
    zs = [np.load(Path(d) / f"{arm}-{s}.npz") for s in seeds]
    o = {k: np.concatenate([z[k] for z in zs], 1) for k in ("eat", "pun", "opp", "hit", "speak", "starved", "stock")}
    o["cut"], o["life"] = int(zs[0]["cut"]), json.loads(str(zs[0]["config"]))["life"]
    return o


def select(o, sl, tb):
    """금기 표식을 본 때의 벌률 − 다른 표식을 본 때의 벌률"""
    r = o["pun"][sl].sum(0) / np.maximum(o["opp"][sl].sum(0), 1)
    t = r[np.arange(len(tb)), tb + 1]
    return t - (r[:, 1:].sum(1) - t) / 3


def measure(o, tb=None):
    L, c = o["life"] // BIN, o["cut"] // BIN
    tb = taboo_of(o, o["life"]) if tb is None else tb
    lives = [slice(c + k * L, c + (k + 1) * L) for k in range(-1, 5)]
    K = np.array([adherence(o["eat"][s].sum(0), tb) for s in lives])       # [직전, 1..5번째 생애]
    P = np.array([select(o, s, tb) for s in lives])
    n = WIN // BIN
    dur = np.zeros(len(tb))
    alive = np.ones(len(tb), bool)
    for b in range(c, len(o["eat"]), n):
        alive &= adherence(o["eat"][b:b + n].sum(0), tb) >= HALF * K[0]
        dur += alive * WIN
    return dict(tb=tb, K=K, P=P, dur=dur, formed=K[0] >= FORMED)


def judge(d, seeds=(1001, 1002, 1003, 1004), main="main"):
    m = measure(load(d, main, seeds))
    f = m["formed"]
    y = measure(load(d, "yoke" if main == "main" else main + "-yoke", seeds), m["tb"])
    q, b = (measure(load(d, a, seeds)) for a in ("nopunish", "bare"))
    left = (m["K"][5] >= HALF * m["K"][0]) & (m["P"][5] >= HALF * m["P"][0])
    fy = f & y["formed"]
    kinds = np.bincount(m["tb"][f], minlength=4)
    e5 = load(d, main, seeds)
    s5 = slice(-(e5["life"] // BIN), None)
    diff = []
    for g in np.nonzero(f)[0]:
        h = [x for x in np.nonzero(f)[0] if m["tb"][x] != m["tb"][g]]
        if h:
            foster = adherence(e5["eat"][s5].sum(0), m["tb"])[g]
            birth = np.mean([adherence(e5["eat"][s5].sum(0), np.full(len(f), m["tb"][x]))[g] for x in h])
            diff.append(foster - birth)
    res = dict(
        무리=len(f), 선_무리=int(f.sum()), 금기_분포=kinds.tolist(),
        지킴_생애별=np.median(m["K"][:, f], 1).round(2).tolist(),
        벌_가림_생애별=np.median(m["P"][:, f], 1).round(2).tolist(),
        남은_무리=int((left & f).sum()),
        지속_스텝=float(np.median(m["dur"][f])) if f.any() else 0,
        기준선_선_무리=int(fy.sum()), 기준선_지속=float(np.median(y["dur"][fy])) if fy.any() else 0,
        기준선_지킴=np.median(y["K"][:, fy], 1).round(2).tolist() if fy.any() else [],
        벌막음_지킴=np.median(q["K"], 1).round(2).tolist(), 벌막음_섬=int(q["formed"].sum()),
        안깖_지킴=np.median(b["K"], 1).round(2).tolist(), 안깖_섬=int(b["formed"].sum()),
        안깖_남음=int((b["formed"] & (b["K"][5] >= HALF * b["K"][0]) & (b["P"][5] >= HALF * b["P"][0]) & (b["P"][0] >= 0.1)).sum()),
        옮겨키움_차=round(float(np.median(diff)), 2) if diff else None)
    share = res["남은_무리"] / max(f.sum(), 1)
    ok = [share >= 2 / 3 and res["지속_스텝"] >= 2 * res["기준선_지속"],
          f.any() and np.median(m["K"][5][f]) - np.median(q["K"][5]) >= 0.2,
          f.any() and (kinds > 0).sum() >= 2 and kinds.max() / f.sum() <= 2 / 3,
          bool(diff) and res["옮겨키움_차"] >= 0.35]
    res["네_조건"] = [bool(x) for x in ok]
    if f.sum() < len(f) / 2:
        v = "판정 불가(깔아 준 동안 금기가 절반도 안 섬)"
    elif res["안깖_남음"] >= max(res["남은_무리"], 1):
        v = "판정 불가(깔지 않아도 똑같이 생김)"
    elif all(ok):
        v = "성공"
    elif 1 / 3 <= share < 2 / 3:
        v = "판정 불가(일부에서만 남음)"
    else:
        v = "실패"
    res["판정"] = v
    return res


if __name__ == "__main__":
    print(json.dumps(judge(sys.argv[1], main=(sys.argv[2:] or ["main"])[0]), ensure_ascii=False, indent=1))
