"""덤불 곁에서 무슨 일이 나는가 — 치기가 덤불 곁에 몰리는가, 곁 다툼에서 먼저 있던 쪽이 남는가를 세는 읽기 도구.

체크포인트를 열어 N스텝 더 돌리며 스텝마다 "누가 어느 덤불 곁(bush_reach 안)에 있나", "이번 스텝에 누가 누구를 쳤나(hitby_*)"를
대조한다. 세계의 동작은 바꾸지 않는다(계수기 norm_measure만 켠다).

    python scripts/bushwatch.py <체크포인트.npz 또는 실행 폴더> [--steps 5000] [--code <코드 사본 폴더>]
                                [--set 이름=값 ...] [--hit-window 20] [--out 결과.json]

덤불 자리는 세계의 덤불 칸(먹이 종류 KIND_BUSH)에서 읽는다. 덤불 칸이 없는 세계(대조 팔 bush_arm=scatter · 꺼진 세계)에서는
씨앗이 정하는 같은 자리를 "덤불 없는 터"로 삼아 똑같이 센다 — 두 팔을 나란히 읽으면 "자리"가 아니라 "덤불"의 몫이 남는다.

읽는 법:
  attack_rate_near ÷ attack_rate_far  덤불 곁에서 치기가 얼마나 더 잦은가(개체 · 스텝당 맞은 횟수의 비)
  occupancy                           덤불 · 스텝 가운데 곁에 0 · 1 · 2마리 이상이 있던 몫
  tenure                              한 개체가 한 덤불 곁에 이어 머문 스텝 수(끝난 머묾만)
  contests                            곁에 딱 둘이 있다가 하나만 떠난 일(둘 다 살아 있음). prior_stays = 먼저 와 있던 쪽이 남은 몫
                                      (0.5면 먼저 온 것이 아무 힘이 없다), leaver_hit = 떠난 쪽이 남은 쪽에게 최근 W스텝 안에 맞은 몫
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np


def wdiff(d, size):
    """둥근 세계에서 가장 짧은 차이."""
    return d - size * np.round(d / size)


def nearest_bush(x, y, bx, by, reach, W, H):
    """개체마다 reach 안에서 가장 가까운 덤불의 번호(없으면 −1)."""
    if len(bx) == 0 or len(x) == 0:
        return np.full(len(x), -1, dtype=np.int64)
    dx = wdiff(bx[None, :] - x[:, None], W)
    dy = wdiff(by[None, :] - y[:, None], H)
    d2 = dx * dx + dy * dy
    j = d2.argmin(1)
    return np.where(d2[np.arange(len(x)), j] <= reach * reach, j, -1)


def bush_sites(world):
    """(x, y, 진짜 덤불인가). 덤불 칸이 있으면 그 자리, 없으면 씨앗이 정하는 자리(덤불 없는 터)."""
    s, cfg = world.s, world.cfg
    try:
        from kkumteul.kernels import KIND_BUSH
    except ImportError:
        KIND_BUSH = None
    if KIND_BUSH is not None:
        m = s.f_alive & (s.f_kind == KIND_BUSH)
        if m.any():
            return s.fx[m].astype(np.float64).copy(), s.fy[m].astype(np.float64).copy(), True
    from kkumteul import bush as bm          # 덤불 칸이 없는 세계: 같은 씨앗의 덤불 자리를 터로 쓴다
    x, y = bm.bush_xy(cfg)
    return np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64), False


class Tally:
    """스텝마다 update(…)에 곁 번호와 맞은 기록을 넣으면 치기 · 머묾 · 다툼을 센다(세계 없이도 시험할 수 있게 떼어 둠)."""

    def __init__(self, n_slots: int, n_bush: int, hit_window: int = 20):
        self.nb, self.hw = int(n_bush), int(hit_window)
        self.bush = np.full(n_slots, -1, dtype=np.int64)     # 지금 곁에 있는 덤불
        self.since = np.zeros(n_slots, dtype=np.int64)       # 그 곁에 온 스텝
        self.rid = np.full(n_slots, -1, dtype=np.int64)      # 그 기록의 개체 id
        self.steps_near = self.steps_far = 0
        self.hit_near = self.hit_far = 0
        self.occ = np.zeros(3, dtype=np.int64)
        self.tenures = []
        self.contests = self.prior_stays = self.ties = self.leaver_hit = 0

    def update(self, t, alive, ids, near, hit_now, hb_id, hb_t):
        """t: 방금 돈 스텝. near: 칸마다 곁 덤불 번호(−1 없음). hit_now: 이번 스텝에 맞은 칸. hb_id · hb_t: 마지막으로 친 개체 · 스텝."""
        ok_prev = (self.bush >= 0)
        same = alive & (ids == self.rid)
        # 다툼: 앞 스텝에 곁에 딱 둘이던 덤불에서 하나만 떠남(둘 다 살아 있음)
        prev = np.flatnonzero(ok_prev)
        if len(prev):
            cnt = np.bincount(self.bush[prev], minlength=self.nb)
            order = prev[np.argsort(self.bush[prev], kind="stable")]
            start = np.concatenate([[0], np.cumsum(cnt)])
            for b in np.flatnonzero(cnt == 2):
                p, q = order[start[b]], order[start[b] + 1]
                if not (same[p] and same[q]):
                    continue
                sp, sq = near[p] == b, near[q] == b
                if sp == sq:
                    continue
                stay, leave = (p, q) if sp else (q, p)
                self.contests += 1
                if self.since[p] == self.since[q]:
                    self.ties += 1
                elif self.since[stay] < self.since[leave]:
                    self.prior_stays += 1
                if hb_id[leave] == ids[stay] and 0 <= t - hb_t[leave] <= self.hw:
                    self.leaver_hit += 1
        # 머묾: 끝난 것(떠남 · 죽음 · 칸이 다른 개체로 바뀜)의 길이를 적고, 새로 온 것을 시작한다
        cont = ok_prev & same & (near == self.bush)
        ended = ok_prev & ~cont
        if ended.any():
            self.tenures.extend((t - self.since[ended]).tolist())
        new = alive & (near >= 0) & ~cont
        self.bush = np.where(alive, near, -1)
        self.since[new] = t
        self.rid = np.where(alive & (near >= 0), ids, -1)
        # 치기 · 차지
        a_near = alive & (near >= 0)
        self.steps_near += int(a_near.sum())
        self.steps_far += int((alive & (near < 0)).sum())
        self.hit_near += int((hit_now & a_near).sum())
        self.hit_far += int((hit_now & alive & (near < 0)).sum())
        c = np.bincount(near[a_near], minlength=self.nb)
        self.occ += np.array([(c == 0).sum(), (c == 1).sum(), (c >= 2).sum()])

    def result(self) -> dict:
        rn = self.hit_near / self.steps_near if self.steps_near else None
        rf = self.hit_far / self.steps_far if self.steps_far else None
        ten = np.asarray(self.tenures, dtype=np.float64)
        dec = self.contests - self.ties
        return {
            "agent_steps_near": self.steps_near, "agent_steps_far": self.steps_far,
            "hits_near": self.hit_near, "hits_far": self.hit_far,
            "attack_rate_near": rn, "attack_rate_far": rf,
            "attack_rate_ratio": rn / rf if rn is not None and rf else None,
            "occupancy": dict(zip(("0", "1", "2+"), (self.occ / max(1, self.occ.sum())).round(4).tolist())),
            "tenure": {"n": int(len(ten)), "mean": float(ten.mean()) if len(ten) else None,
                       "median": float(np.median(ten)) if len(ten) else None,
                       "p90": float(np.quantile(ten, 0.9)) if len(ten) else None,
                       "max": float(ten.max()) if len(ten) else None},
            "contests": {"n": self.contests, "ties": self.ties,
                         "prior_stays": self.prior_stays / dec if dec else None,
                         "leaver_hit": self.leaver_hit / self.contests if self.contests else None},
        }


def watch(world, steps: int, hit_window: int = 20, reach: float | None = None) -> dict:
    """세계를 steps만큼 돌리며 덤불 곁의 치기 · 머묾 · 다툼을 센다. 세계의 동작은 그대로다."""
    cfg = world.cfg
    if cfg.conflict_enabled and not cfg.norm_measure and not getattr(cfg, "norm_enabled", False):
        world.set_config(cfg.with_overrides(["norm_measure=true"]))    # hitby_*(누가 쳤나)는 계수가 켜져야 적힌다
        cfg = world.cfg
    s = world.s
    W, H = float(cfg.world_w), float(cfg.world_h)
    reach = float(reach if reach is not None else getattr(cfg, "bush_reach", 3.0))
    bx, by, real = bush_sites(world)
    if not real and getattr(cfg, "bush_enabled", False) and getattr(cfg, "bush_arm", "bush") == "bush":
        world.step()                           # 켜고 처음 도는 스텝에 덤불이 놓인다 — 한 스텝 돌린 뒤 다시 읽는다
        steps = int(steps) - 1
        bx, by, real = bush_sites(world)
    tally = Tally(len(s.alive), len(bx), hit_window)
    tot0 = np.array(getattr(s, "bush_tot", np.zeros(0)), dtype=np.float64).copy()
    pops = []
    for _ in range(int(steps)):
        t = int(world.step_no)
        world.step()
        alive = s.alive.copy()
        near = np.full(len(alive), -1, dtype=np.int64)
        rows = np.flatnonzero(alive)
        near[rows] = nearest_bush(s.x[rows], s.y[rows], bx, by, reach, W, H)
        hit_now = (s.hitby_t == t) & (s.hitby_own == s.ids)
        tally.update(t, alive, s.ids, near, hit_now, s.hitby_id, s.hitby_t)
        pops.append(len(rows))
    out = {"steps": int(steps), "end_step": int(world.step_no), "pop_mean": float(np.mean(pops)) if pops else 0.0,
           "sites": int(len(bx)), "sites_are_bushes": bool(real), "reach": reach, "hit_window": int(hit_window),
           **tally.result()}
    if len(tot0):
        out["bush_tot_delta"] = (np.array(s.bush_tot, dtype=np.float64) - tot0).tolist()    # 칸 뜻은 docs/bush.md
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("path", help="체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("--steps", type=int, default=5000)
    ap.add_argument("--hit-window", type=int, default=20)
    ap.add_argument("--reach", type=float, default=None, help="곁으로 칠 거리(기본: 설정의 bush_reach)")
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
    res = watch(world, a.steps, a.hit_window, a.reach)
    res = {"ckpt": Path(p).name, "ckpt_step": int(meta["step"]), "set": list(a.set), **res}
    text = json.dumps(res, ensure_ascii=False, indent=1)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
