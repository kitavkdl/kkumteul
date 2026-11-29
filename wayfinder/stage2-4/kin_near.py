"""사냥감 곁의 친척 셈(재는 도구 — 엔진을 안 고친다): 같은 사냥감 곁에서 만나는 깬 짝 가운데 가까운 조상을 나눠 가진 짝의 몫.
설계 `docs/superpowers/specs/2026-11-29-sync-prey-design.md`의 "ㅁ) 곁의 친척".

    PYTHONPATH=. python wayfinder/stage2-4/kin_near.py <체크포인트.npz> --json <파일> \\
        [--save-dir <폴더> --save-offsets 0,4000,8000,12000,16000,20000]

체크포인트를 **저장된 설정 · 씨앗 그대로** 읽어 이어 돌린다(세계에 아무것도 안 쓴다 — 시험이 상태 해시로 지킨다).
처음 burn 스텝은 태어남(번호 → 어미 번호)만 적는 예열, 그 뒤 seg 스텝짜리 토막 segs개를 every 스텝마다 본다.
--save-dir를 주면 시작에서 --save-offsets 스텝 뒤의 상태를 체크포인트로 떠 둔다(손 팔 관문의 시작 상태).

낱말
    계보         이 세계의 번식은 혼자 한다(새끼 = 어미의 유전체 + 돌연변이). 개체의 줄 = (저, 어미, 할미, 증조) — 모르면 −1.
                 이 실행에서 태어난 것만 어미를 안다(처음부터 있던 개체 · 다시 뿌린 개체는 −1).
    짝의 대      두 줄이 처음 만나는 자리까지의 대 수 가운데 큰 쪽. 형제 1 · 어미와 새끼 1(한쪽이 다른 쪽의 조상인 것 포함) ·
                 사촌 · 할미와 손주 · 이모와 조카 2 · 증조를 나눠 가지면 3.
    r_g          같은 스텝 · 같은 사냥감 곁(거리 near) 깬 짝 가운데 대가 g 이하인 짝의 몫(토막 안의 짝을 모두 모아 나눈다), g = 1 · 2 · 3.
    대조         사냥감 모두에서 far보다 먼 깬 개체를 중심으로 한 같은 크기(near) 원 안의 깬 짝. 스텝마다 중심을 사냥감 수 ×
                 ctrl_mult개까지 도구 난수로 뽑는다(세계 난수는 안 쓴다). 중심 개체는 제 원에 든다.
    known_g      본 개체(곁 · 대조 원의 구성원) 가운데 g대 위 조상의 번호를 아는 몫 — 계보가 덜 찬 만큼 r_g는 아래로 치우친다.

갈림길(주 값 r_2, 토막 간 평균 ± 표본 sd — develop 기록 "곁의 친척 셈(ㅁ)" 절에 돌리기 전에 적은 대로)
    r_2 ≥ 0.10(가름)        → "넘을 수 있다"  — L의 예측을 '횟수 구간은 넘을 수 있다'로 바꾼다
    0.05 ≤ r_2 < 0.10       → "턱걸이"        — '안 오름' 그대로 두되 확신을 낮춘다
    r_2 < 0.05              → "안 오름 그대로"
    "가름"은 앞 절들의 잣대 그대로 |평균| > 2 sd(0에서 갈림)로 읽는다. 평균이 0.10 이상인데 못 가르면 "턱걸이"로 내린다
    (돌리기 전에 정한 해석). 평균 − 2 sd(r2_floor)가 0.10을 넘는지도 곁에 적는다(서술).
    사냥감 곁 − 대조(토막마다 짝지은 차)가 양으로 갈리면 "사냥감 곁에 친척이 더 모인다"를 덧붙인다.

한계: 친척이 나눠 가지는 것은 배선이지 박자가 아니다 · 한 계통의 여섯 해 · r_g는 갓 난 돌연변이에게는 위쪽 어림 ·
깬 개체만 센다 · 한 개체가 사냥감 둘의 곁이면 둘에서 다 센다 · 대조 원끼리는 겹칠 수 있다(같은 짝이 여러 원에서 세어진다).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase_sync as ps  # noqa: E402

G = 3                       # 보는 대 수(어미 · 할미 · 증조)
R2_HI, R2_LO = 0.10, 0.05   # 갈림길의 문턱(임시 결정 — develop 기록)


# ---------------------------------------------------------------- 계보(합성 자료로 시험한다)
class Lineage:
    """번호 → 줄 (저, 어미, …, depth대 위). 태어남을 난 차례대로 넣는다(어미가 먼저 들어와 있어야 그 위를 안다)."""

    def __init__(self, depth: int = G):
        self.depth = depth
        self._chain: dict[int, tuple] = {}

    def add(self, ids, parents) -> None:
        for i, p in zip(np.asarray(ids).tolist(), np.asarray(parents).tolist()):
            if p < 0:
                continue                                      # 어미 없음 — chain()이 −1로 채운다
            up = self._chain.get(p)
            up = up[:self.depth] if up is not None else (p,) + (-1,) * (self.depth - 1)
            self._chain[i] = (i,) + up

    def chain(self, i: int) -> tuple:
        c = self._chain.get(int(i))
        return c if c is not None else (int(i),) + (-1,) * self.depth

    def chains(self, ids) -> np.ndarray:
        ids = np.asarray(ids)
        if len(ids) == 0:
            return np.empty((0, self.depth + 1), np.int64)
        return np.array([self.chain(i) for i in ids.tolist()], np.int64)


def pair_depth(C: np.ndarray) -> np.ndarray:
    """줄 (n, L) → (n, n) 짝의 대. 나눠 가진 조상이 없으면 L(= 보는 대 수 + 1). 모르는 칸(−1)끼리는 안 맞는다."""
    n, L = C.shape
    lev = np.maximum.outer(np.arange(L), np.arange(L)).astype(np.int8)
    a = C[:, None, :, None]
    eq = (a == C[None, :, None, :]) & (a >= 0)
    return np.where(eq, lev[None, None], np.int8(L)).min(axis=(2, 3))


def count_group(C: np.ndarray) -> tuple[int, list, list]:
    """한 원의 줄 → (짝 수, 대 g 이하인 짝 수 [g = 1..], g대 위를 아는 개체 수 [g = 1..])."""
    n, L = C.shape
    known = [int((C[:, g] >= 0).sum()) for g in range(1, L)]
    if n < 2:
        return 0, [0] * (L - 1), known
    d = pair_depth(C)[np.triu_indices(n, 1)]
    return int(len(d)), [int((d <= g).sum()) for g in range(1, L)], known


# ---------------------------------------------------------------- 곁과 대조 원
def torus_dist(x, y, cx: float, cy: float, w: float, h: float) -> np.ndarray:
    dx = np.abs(np.asarray(x, dtype=np.float64) - cx)
    dy = np.abs(np.asarray(y, dtype=np.float64) - cy)
    return np.hypot(np.minimum(dx, w - dx), np.minimum(dy, h - dy))


def pick_centers(x, y, awake, prey_xy, w: float, h: float, far: float, n: int, rng) -> np.ndarray:
    """사냥감 모두에서 far보다 먼 깬 개체 가운데 n개(모자라면 있는 대로)의 자리 번호."""
    ok = np.asarray(awake, bool).copy()
    for px, py in np.asarray(prey_xy, dtype=np.float64).reshape(-1, 2):
        ok &= torus_dist(x, y, px, py, w, h) > far
    cand = np.flatnonzero(ok)
    if len(cand) <= n:
        return cand
    return np.sort(rng.choice(cand, size=n, replace=False))


def empty_counts(depth: int = G) -> dict:
    return {"groups": 0, "members": 0, "pairs": 0, "rel": [0] * depth, "known": [0] * depth}


def add_counts(acc: dict, c: dict) -> None:
    for key in ("groups", "members", "pairs"):
        acc[key] += c[key]
    for key in ("rel", "known"):
        acc[key] = [a + b for a, b in zip(acc[key], c[key])]


def _circle(acc: dict, x, y, ids, awake, cx, cy, w, h, near, lin: Lineage) -> None:
    m = awake & (torus_dist(x, y, cx, cy, w, h) <= near)
    n, rel, known = count_group(lin.chains(ids[m]))
    add_counts(acc, {"groups": 1, "members": int(m.sum()), "pairs": n, "rel": rel, "known": known})


def snapshot(x, y, ids, awake, prey_xy, w: float, h: float, lin: Lineage, rng, near: float = 16.0, far: float = 40.0,
             ctrl_mult: int = 4) -> dict:
    """한 스텝의 자리 → {"prey": 셈, "ctrl": 셈}. 사냥감 원은 비어 있어도 groups에 센다."""
    x, y, ids = np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64), np.asarray(ids)
    awake = np.asarray(awake, bool)
    prey_xy = np.asarray(prey_xy, dtype=np.float64).reshape(-1, 2)
    out = {"prey": empty_counts(lin.depth), "ctrl": empty_counts(lin.depth)}
    for px, py in prey_xy:
        _circle(out["prey"], x, y, ids, awake, px, py, w, h, near, lin)
    n_ctrl = ctrl_mult * len(prey_xy)
    if n_ctrl > 0:
        for c in pick_centers(x, y, awake, prey_xy, w, h, far, n_ctrl, rng):
            _circle(out["ctrl"], x, y, ids, awake, float(x[c]), float(y[c]), w, h, near, lin)
    return out


def ratios(c: dict) -> dict:
    p, m, g = c["pairs"], c["members"], c["groups"]
    return {"groups": g, "members": m, "pairs": p,
            "r": [(v / p if p else None) for v in c["rel"]],
            "known": [(v / m if m else None) for v in c["known"]],
            "size_mean": (m / g if g else None)}


# ---------------------------------------------------------------- 요약과 갈림길
def build_summary(segs: list) -> dict:
    out = {"prey": {}, "ctrl": {}, "diff": {}}
    for g in range(G):
        key = f"r{g + 1}"
        p = [sg["prey"]["r"][g] for sg in segs]
        c = [sg["ctrl"]["r"][g] for sg in segs]
        out["prey"][key] = ps.msd(p, True)
        out["ctrl"][key] = ps.msd(c, True)
        out["diff"][key] = ps.msd([a - b for a, b in zip(p, c) if a is not None and b is not None], True)
    for side in ("prey", "ctrl"):
        for key in ("pairs", "size_mean"):
            v = [sg[side].get(key) for sg in segs]
            if any(x is not None for x in v):
                out[side][key] = ps.msd(v)
        kn_ = [sg[side].get("known") for sg in segs]
        if all(k is not None for k in kn_):
            for g in range(G):
                out[side][f"known{g + 1}"] = ps.msd([k[g] for k in kn_])
    return out


def verdict(sm: dict) -> dict:
    r2 = sm["prey"]["r2"]
    mean, sd, split = r2.get("mean"), r2.get("sd", 0.0), bool(r2.get("split", False))
    if mean is None:
        return {"branch": "셈 없음", "r2_mean": None, "r2_sd": None, "r2_split": False, "r2_floor": None,
                "more_near_prey": False}
    if mean >= R2_HI and split:
        branch = "넘을 수 있다"
    elif mean >= R2_LO:
        branch = "턱걸이"
    else:
        branch = "안 오름 그대로"
    d = sm["diff"]["r2"]
    return {"branch": branch, "r2_mean": mean, "r2_sd": sd, "r2_split": split, "r2_floor": mean - 2.0 * sd,
            "more_near_prey": bool(d.get("split", False) and d.get("mean", 0.0) > 0.0)}


# ---------------------------------------------------------------- 세계를 굴리며 센다
def measure(world, burn: int = 4000, seg: int = 4000, n_seg: int = 6, every: int = 10, seed: int = 9700,
            near: float = 16.0, far: float = 40.0, ctrl_mult: int = 4, save_dir: Path | None = None, save_offsets=(),
            log=None) -> dict:
    from kkumteul import animals as an
    from kkumteul import checkpoint as ckpt

    cfg, s = world.cfg, world.s
    if not cfg.prey_enabled:
        raise ValueError("사냥감(prey)이 켜진 세계여야 한다")
    w, h = float(cfg.world_w), float(cfg.world_h)
    lin = Lineage()
    rng = np.random.default_rng([seed, 4242])            # 대조 원의 중심 뽑기만 — 세계 난수와 무관
    start = int(world.step_no)
    offs = set(int(o) for o in save_offsets)
    saved: list[int] = []

    def maybe_save(off: int) -> None:
        if save_dir is not None and off in offs:
            ckpt.save(world, Path(save_dir), extra={"kin_near_offset": off, "kin_near_start": start})
            saved.append(int(world.step_no))

    t0 = time.time()
    world.drain_events()                                  # 앞서 쌓인 사건은 버린다(계보는 지금부터)
    maybe_save(0)
    segs, births_seen = [], 0
    cur = None
    for i in range(burn + seg * n_seg):
        world.step()
        b, _ = world.drain_events()
        if len(b):
            lin.add(b["id"], b["parent"])
            births_seen += int(len(b))
        done = i + 1
        j = done - burn
        if j > 0:
            if (j - 1) % seg == 0:
                cur = {"start_step": int(world.step_no) - 1, "snaps": 0, "pop": 0, "awake": 0, "prey_n": 0,
                       "prey": empty_counts(), "ctrl": empty_counts()}
            if j % every == 0:
                alive = s.alive
                idx = np.flatnonzero(alive & (s.asleep <= 0.0))
                pj = np.flatnonzero(s.an_alive & (s.an_kind == an.ANIMAL_PREY))
                snap = snapshot(s.x[idx], s.y[idx], s.ids[idx], np.ones(len(idx), bool),
                                np.stack([s.an_x[pj], s.an_y[pj]], axis=1), w, h, lin, rng, near, far, ctrl_mult)
                add_counts(cur["prey"], snap["prey"])
                add_counts(cur["ctrl"], snap["ctrl"])
                cur["snaps"] += 1
                cur["pop"] += int(alive.sum())
                cur["awake"] += int(len(idx))
                cur["prey_n"] += int(len(pj))
            if j % seg == 0:
                n = max(1, cur["snaps"])
                segs.append({"start_step": cur["start_step"], "snaps": cur["snaps"], "pop_mean": cur["pop"] / n,
                             "awake_share": cur["awake"] / max(1, cur["pop"]), "prey_n_mean": cur["prey_n"] / n,
                             "prey": ratios(cur["prey"]), "ctrl": ratios(cur["ctrl"])})
                if log is not None:
                    sg = segs[-1]
                    print(f"토막 {len(segs)}/{n_seg}: 스텝 {world.step_no} · 개체 {sg['pop_mean']:.0f} · 곁 짝 {sg['prey']['pairs']}"
                          f" · 대조 짝 {sg['ctrl']['pairs']} · {time.time() - t0:.0f}s", file=log, flush=True)
        maybe_save(done)
    return {"start_step": start, "end_step": int(world.step_no), "births_seen": births_seen, "saved": saved,
            "segments": segs, "t_total_s": time.time() - t0}


def _fmt(v: dict | None) -> str:
    if not v or v.get("mean") is None:
        return "—"
    s_ = f"{v['mean']:.4f} ± {v.get('sd', 0.0):.4f}"
    if "split" in v:
        s_ += f"({'가름' if v['split'] else '못 가름'}, {v['pos']}/{v['n']} 양)"
    return s_


def print_summary(sm: dict, vd: dict, out=None) -> None:
    out = out or sys.stdout
    for side, name in (("prey", "사냥감 곁"), ("ctrl", "대조 원")):
        a = sm[side]
        print(f"[{name}] 원 인원 {_fmt(a.get('size_mean'))} · 토막당 짝 {_fmt(a.get('pairs'))} · "
              + " · ".join(f"r_{g} {_fmt(a.get(f'r{g}'))}" for g in range(1, G + 1))
              + " · 조상을 아는 몫 " + " · ".join(_fmt(a.get(f"known{g}")) for g in range(1, G + 1)), file=out)
    print("[곁 − 대조] " + " · ".join(f"r_{g} {_fmt(sm['diff'].get(f'r{g}'))}" for g in range(1, G + 1)), file=out)
    print(f"[갈림길] {vd['branch']} (r_2 {vd['r2_mean']} ± {vd['r2_sd']} · 가름 {vd['r2_split']} · 평균 − 2 sd {vd['r2_floor']}"
          f" · 사냥감 곁에 더 모임 {vd['more_near_prey']})", file=out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ckpt", type=Path)
    ap.add_argument("--burn", type=int, default=4000)
    ap.add_argument("--seg", type=int, default=4000)
    ap.add_argument("--segs", type=int, default=6)
    ap.add_argument("--every", type=int, default=10)
    ap.add_argument("--seed", type=int, default=9700)
    ap.add_argument("--near", type=float, default=16.0)
    ap.add_argument("--far", type=float, default=40.0)
    ap.add_argument("--ctrl-mult", type=int, default=4)
    ap.add_argument("--save-dir", type=Path)
    ap.add_argument("--save-offsets", default="")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args(argv)
    from kkumteul import checkpoint as ckpt

    world, _ = ckpt.load(a.ckpt)                          # 저장된 설정 · 씨앗 그대로
    offs = [int(x) for x in a.save_offsets.split(",") if x]
    res = measure(world, a.burn, a.seg, a.segs, a.every, a.seed, a.near, a.far, a.ctrl_mult, a.save_dir, offs,
                  log=sys.stderr)
    sm = build_summary(res["segments"])
    vd = verdict(sm)
    out = {"ckpt": a.ckpt.name, "args": {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(a).items()},
           **res, "summary": sm, "verdict": vd}
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    print_summary(sm, vd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
