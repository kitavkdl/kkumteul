"""맞은 뒤 덜 치는가 — 특이(때린 개체 곁에서만)와 일반(누구 곁에서든)을 따로 세는 읽기 도구.

체크포인트를 열어 N스텝 더 돌리며 스텝마다 "누가 나를 마지막으로 쳤나(hitby_*)", "그 개체가 지금 보이나 · 닿아 있나",
"이번 스텝의 치기 명령(s.act[:, ACT_ATTACK])"을 대조한다. 세계의 동작은 바꾸지 않는다(계수기 norm_measure만 켠다).

    python scripts/hitwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 2000] [--windows 20,100]
                               [--code <코드 사본 폴더>] [--set 이름=값 ...] [--out 결과.json]

--code: 그 체크포인트를 만든 코드 사본(안에 kkumteul/ 이 있는 폴더). 안 주면 이 스크립트가 든 레포의 코드로 읽는다.
--set:  읽은 뒤 덮어쓸 설정(예: body_sig=true body_face=true — see_slot을 채워 "보임"을 엔진의 시야 칸으로 읽게 한다).

칸(개체 · 스텝 하나가 한 줄, 깨어 있는 개체만):
  보임 층 — base: 최근 W스텝 안에 안 맞음 + 누군가 보임 / other: 맞음 + 때린 개체는 안 보이고 남이 보임 /
            attacker: 맞음 + 때린 개체가 보임 / dead: 맞음 + 때린 개체가 죽고 없음 + 누군가 보임
  닿음 층 — 같은 넷을 "가장 가까이 닿은 개체(= 치면 맞을 대상)가 누구인가"로 가른다
읽는 법: 일반 = base − other(맞은 뒤 누구 곁에서든 덜 치면 +) · 특이 = other − attacker(때린 개체 곁에서 더 덜 치면 +).
frac은 치기 명령 > 0인 줄의 몫, mean은 명령의 평균. paired는 두 칸에 모두 min_n줄 이상 있는 개체 안에서의 차이 평균이다.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

CELLS = ("base", "other", "attacker", "dead")


def wdiff(d, size):
    """둥근 세계에서 가장 짧은 차이."""
    return d - size * np.round(d / size)


def in_view(dx, dy, heading, vrange, fov, rad):
    """엔진의 개체 시야 식(body._body_see_par)과 같은 범위 · 시야각 판정. 가림은 무시한다.
    dx, dy: (m, n) — 보는 개체에서 본 상대 자리. heading: (m,). 돌려주는 것은 (m, n) bool."""
    d = np.sqrt(dx * dx + dy * dy)
    ang = np.arctan2(dy, dx) - heading[:, None]
    ang = ang - 2.0 * math.pi * np.floor((ang + math.pi) / (2.0 * math.pi))
    with np.errstate(divide="ignore", invalid="ignore"):
        delta = np.where(d <= rad, math.pi, np.arcsin(np.minimum(1.0, rad / np.maximum(d, 1e-12))))
    half = 0.5 * fov
    return (d <= vrange) & ~((ang + delta < -half) | (ang - delta > half))


def _cell_stats(act):
    n = int(len(act))
    if n == 0:
        return {"n": 0, "frac": None, "mean": None}
    return {"n": n, "frac": float((act > 0).mean()), "mean": float(act.mean())}


def _paired(ids, act, a, b, min_n):
    """두 칸 a, b에 모두 min_n줄 이상 있는 개체 안에서 frac(a) − frac(b)의 평균."""
    if not a.any() or not b.any():
        return {"agents": 0, "mean_diff": None, "pos_share": None}
    uid, inv = np.unique(ids, return_inverse=True)
    hit = (act > 0).astype(np.float64)
    na = np.bincount(inv, a.astype(np.float64), len(uid))
    nb = np.bincount(inv, b.astype(np.float64), len(uid))
    ok = (na >= min_n) & (nb >= min_n)
    if not ok.any():
        return {"agents": 0, "mean_diff": None, "pos_share": None}
    fa = np.bincount(inv, hit * a, len(uid))[ok] / na[ok]
    fb = np.bincount(inv, hit * b, len(uid))[ok] / nb[ok]
    d = fa - fb
    return {"agents": int(ok.sum()), "mean_diff": float(d.mean()), "pos_share": float((d > 0).mean()),
            "neg_share": float((d < 0).mean())}


def summarize(rec: dict, window: int, min_n: int = 5) -> dict:
    """모은 줄을 창 W로 갈라 칸마다 센다. rec의 열: id, dt(맞은 뒤 지난 스텝, 없으면 −1), atk_alive, any_view, atk_view,
    touch(0 = 닿은 개체 없음, 1 = 가장 가까이 닿은 것이 남, 2 = 때린 개체), act."""
    ids, dt, act = rec["id"], rec["dt"], rec["act"]
    hit = (dt >= 1) & (dt <= window)
    alive, anyv, atkv, tk = rec["atk_alive"], rec["any_view"], rec["atk_view"], rec["touch"]
    layers = {
        "view": {"base": ~hit & anyv, "other": hit & alive & ~atkv & anyv, "attacker": hit & alive & atkv,
                 "dead": hit & ~alive & anyv},
        "touch": {"base": ~hit & (tk > 0), "other": hit & alive & (tk == 1), "attacker": hit & alive & (tk == 2),
                  "dead": hit & ~alive & (tk == 1)},
    }
    out = {"window": int(window)}
    for name, cells in layers.items():
        st = {c: _cell_stats(act[m]) for c, m in cells.items()}
        f = {c: st[c]["frac"] for c in CELLS}
        mn = {c: st[c]["mean"] for c in CELLS}
        ok_g = f["base"] is not None and f["other"] is not None
        ok_s = f["other"] is not None and f["attacker"] is not None
        out[name] = {
            "cells": st,
            "general_frac": f["base"] - f["other"] if ok_g else None,
            "specific_frac": f["other"] - f["attacker"] if ok_s else None,
            "general_mean": mn["base"] - mn["other"] if ok_g else None,
            "specific_mean": mn["other"] - mn["attacker"] if ok_s else None,
            "paired_general": _paired(ids, act, cells["base"], cells["other"], min_n),
            "paired_specific": _paired(ids, act, cells["other"], cells["attacker"], min_n),
        }
    return out


def watch(world, steps: int, windows=(20, 100), min_n: int = 5) -> dict:
    """세계를 steps만큼 돌리며 줄을 모아 창마다 요약한다. 세계의 동작은 그대로다(norm_measure는 계수기만 켠다)."""
    from kkumteul.config import ACT_ATTACK
    cfg = world.cfg
    if not cfg.conflict_enabled:
        raise ValueError("공격(conflict_enabled)이 꺼진 세계다 — 맞은 기록이 없다")
    if not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    W, H = float(cfg.world_w), float(cfg.world_h)
    rad = float(cfg.agent_radius)
    reach2 = (2.0 * rad + 0.5) ** 2          # stages._reach2와 같은 식
    vrange, fov = float(cfg.vision_range), float(cfg.vision_fov)
    # see_slot이 채워지는 세계인가(몸이 켜져 있고 서명이나 표정 감각이 켜져 있을 때만 채워진다)
    see_mode = bool(getattr(cfg, "body_enabled", False) and (getattr(cfg, "body_sig", False) or getattr(cfg, "body_face", False)))
    cols = {k_: [] for k_ in ("id", "dt", "atk_alive", "any_view", "atk_view", "touch", "act")}
    hits = 0
    pops = []
    for _ in range(int(steps)):
        t = int(world.step_no)
        alive0, ids0 = s.alive.copy(), s.ids.copy()
        x0, y0, h0, e0 = s.x.copy(), s.y.copy(), s.heading.copy(), s.energy.copy()
        hb_id, hb_t, hb_own = s.hitby_id.copy(), s.hitby_t.copy(), s.hitby_own.copy()
        world.step()
        hits += int(((s.hitby_t == t) & (s.hitby_own == s.ids) & s.alive).sum())
        rows = np.flatnonzero(alive0 & s.alive & (s.ids == ids0) & (s.asleep <= 0.0))
        al = np.flatnonzero(alive0)
        pops.append(len(al))
        if len(rows) == 0 or len(al) < 2:
            continue
        dx = wdiff(x0[al][None, :] - x0[rows][:, None], W)
        dy = wdiff(y0[al][None, :] - y0[rows][:, None], H)
        me = al[None, :] == rows[:, None]
        d2 = dx * dx + dy * dy
        # 닿음: 치기가 고르는 대상과 같은 규칙(닿는 거리 안 · 에너지가 있는 것 가운데 가장 가까운 것)
        dt2 = np.where(me | (d2 >= reach2) | (e0[al][None, :] <= 0.0), np.inf, d2)
        near = dt2.argmin(1)
        has_touch = np.isfinite(dt2[np.arange(len(rows)), near])
        # 보임
        if see_mode:
            vis = np.zeros((len(rows), len(al)), dtype=bool)
            pos = np.full(len(alive0), -1, dtype=np.int64)
            pos[al] = np.arange(len(al))
            sl = s.see_slot[rows]                       # 이번 스텝 감각 때 방위 칸마다 가장 가까웠던 개체의 칸
            for c in range(sl.shape[1]):
                j = sl[:, c]
                okc = j >= 0
                p = np.where(okc, pos[np.clip(j, 0, len(pos) - 1)], -1)
                okc &= p >= 0
                vis[np.flatnonzero(okc), p[okc]] = True
        else:
            vis = in_view(dx, dy, h0[rows], vrange, fov, rad) & ~me
        # 때린 개체의 자리(스텝 앞 기준)
        rec_ok = (hb_own[rows] == ids0[rows]) & (hb_t[rows] >= 0)
        order = np.argsort(ids0[al], kind="stable")
        sid = ids0[al][order]
        q = np.clip(np.searchsorted(sid, hb_id[rows]), 0, len(sid) - 1)
        atk_alive = rec_ok & (sid[q] == hb_id[rows])
        atk_col = np.where(atk_alive, order[q], -1)
        ar = np.arange(len(rows))
        atk_view = atk_alive & vis[ar, np.maximum(atk_col, 0)]
        touch = np.where(has_touch, np.where(atk_alive & (near == atk_col), 2, 1), 0)
        cols["id"].append(ids0[rows].astype(np.int64))
        cols["dt"].append(np.where(rec_ok, t - hb_t[rows], -1).astype(np.int32))
        cols["atk_alive"].append(atk_alive)
        cols["any_view"].append(vis.any(1))
        cols["atk_view"].append(atk_view)
        cols["touch"].append(touch.astype(np.int8))
        cols["act"].append(s.act[rows, ACT_ATTACK].astype(np.float32))
    if not cols["id"]:
        return {"note": "산 개체가 없어 줄이 없다", "steps": int(steps)}
    rec = {k_: np.concatenate(v) for k_, v in cols.items()}
    return {
        "steps": int(steps), "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)), "rows": int(len(rec["id"])),
        "hits": hits, "view_mode": "see_slot(엔진 시야 칸 · 가림 반영)" if see_mode else "범위 · 시야각(가림 무시)",
        "attack_frac_all": float((rec["act"] > 0).mean()),
        "windows": [summarize(rec, int(w_), min_n) for w_ in windows],
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=2000)
    ap.add_argument("--windows", default="20,100", help="맞은 뒤 몇 스텝까지를 '맞은 뒤'로 볼지(쉼표로 여럿)")
    ap.add_argument("--min-n", type=int, default=5)
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--set", nargs="*", default=[], help="읽은 뒤 덮어쓸 설정 이름=값")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import checkpoint as ckpt
    p = Path(a.path)
    if p.is_dir():
        p = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)[-1][1]
    world, meta = ckpt.load(p)
    if a.set:
        world.set_config(world.cfg.with_overrides(list(a.set)))
    res = watch(world, a.steps, [int(v) for v in a.windows.split(",") if v], a.min_n)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), **res}
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
