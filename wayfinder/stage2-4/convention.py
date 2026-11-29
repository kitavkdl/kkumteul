"""관습 첫 계단(develop 3바퀴 P20): 대칭인 두 선택(신호 2번의 부호)을 이웃과 맞추면 덜 내는 세계(엔진 안 고침).

    PYTHONPATH=. python wayfinder/stage2-4/convention.py evolve <체크포인트.npz> --out <갈래 폴더> --seed 8200 --mode game
    PYTHONPATH=. python wayfinder/stage2-4/convention.py evolve <체크포인트.npz> --out <갈래 폴더> --seed 8200 --mode flat   # 대조
    PYTHONPATH=. python wayfinder/stage2-4/convention.py probe <체크포인트.npz> --reps 6 --seed 7300 --json <파일>

놀이(스텝마다, 스텝 사이에 값만 고침): 깨어 있고 신호 2번을 낸 개체는 듣는 거리 안의 그런 이웃 가운데 부호가 다른 비율만큼
cost를 낸다. 이웃이 없거나 자는 개체는 절반(0.5 × cost). 양·음은 값이 같다(부호를 통째로 뒤집어도 낼 몫이 같다).
낸 에너지는 신호 비용과 같은 장부 칸(L_MOVE)으로 사라진다 — 에너지가 생기는 길은 없다.
  game  위 놀이.   flat  모두가 늘 절반을 낸다(맞춤과 무관한 같은 크기의 세금 — 대조).   none  아무것도 안 낸다(재기만).

evolve는 log 스텝마다 맞춤 비율 A(이웃 쌍 가운데 같은 부호), 양 비율 p 등을 progress.jsonl에 남기고 save 스텝마다 체크포인트를
남긴다. 같은 --out으로 다시 부르면 마지막 체크포인트에서 이어 돈다.
probe는 놀이 없이(none) 팔 셋을 잰다: keep(그대로) · zero(들리는 신호 2번을 0으로) · perm(들리는 신호 2번을 깬 개체끼리 섞음).
--arms에 gap을 넣으면 가운데 --gap 스텝만 들릴 값을 지운 팔도 잰다 — 틈 앞·뒤 창에서 개체의 다수 부호가 같은 몫(stay).
무엇으로 맞추는지 가른다 — 듣고 맞춤(L): keep이 perm보다 높다 · 타고남(G): 개체가 늘 같은 부호 · 같은 처지(P): 둘 다 아닌데 높다.

설계·판정 기준: `sessions/develop/kkumteul-communication.md` 3바퀴 "P20 관습 첫 계단".
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from numba import njit

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

CH = 1                    # 놀이에 쓰는 신호 채널(신호 2번, s.sig[:, 1])
L_MOVE_SLOT = 3           # kernels.L_MOVE(신호 비용이 가는 칸)
LISTEN_MIN = 0.05         # "듣고 맞춤"의 크기 문턱(keep − perm). 임시 결정
FIXED_MIN = 0.9           # "타고남"의 문턱(한 개체가 다수 부호를 내는 스텝 비율의 중앙값). 임시 결정
RAISED_MIN = 0.1          # "맞춤이 높다"의 문턱(바탕 A보다). 임시 결정
ELDER_Q = 0.2             # 둘째 계단: 터줏대감(지역 부호를 내는 손 개체) 몫. 임시 결정
ELDER_REGION = 128.0      # 지역 한 변(세계 512면 4 × 4 = 16지역). 임시 결정
ELDER_BLOCK = 100         # 지역 부호는 이 스텝 수마다만 뒤집힐 수 있다
ELDER_FLIP = 0.2          # 구간 경계마다 지역이 뒤집힐 확률(평균 머무름 = ELDER_BLOCK ÷ ELDER_FLIP = 500스텝). 임시 결정
ELDER_FRESH = 20          # 지역이 뒤집힌 뒤 이 스텝 안은 "갓 뒤집힘"으로 따로 센다


@njit(cache=True)
def _match_counts(x, y, pos, idx, w, h, r2, same, tot):
    m = idx.shape[0]
    for a in range(m):
        i = idx[a]
        for b in range(a + 1, m):
            j = idx[b]
            dx = abs(x[i] - x[j])
            if dx > w - dx:
                dx = w - dx
            if dx * dx > r2:
                continue
            dy = abs(y[i] - y[j])
            if dy > h - dy:
                dy = h - dy
            if dx * dx + dy * dy > r2:
                continue
            tot[i] += 1
            tot[j] += 1
            if pos[i] == pos[j]:
                same[i] += 1
                same[j] += 1


def match_counts(x, y, pos, mask, w: float, h: float, r: float):
    """mask인 개체끼리, 둥근 세계의 거리 r 안 이웃 수 tot와 그 가운데 부호가 같은 수 same(개체 자리별)."""
    n = len(x)
    same, tot = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
    _match_counts(np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64), np.asarray(pos, dtype=np.bool_),
                  np.flatnonzero(mask).astype(np.int64), float(w), float(h), float(r) * float(r), same, tot)
    return same, tot


def pay_frac(same, tot, alive, mask, anti: bool = False):
    """낼 몫(0~1). 놀이에 든 개체(mask)가 이웃이 있으면 부호가 다른 이웃의 비율, 그 밖의 산 개체(혼자·자는 개체)는 0.5.
    anti면 놀이를 뒤집는다 — 부호가 **같은** 이웃의 비율을 낸다(역조화)."""
    f = np.where(alive, 0.5, 0.0)
    has = np.asarray(mask) & np.asarray(alive) & (tot > 0)
    share = same[has] / tot[has]
    f[has] = share if anti else 1.0 - share
    return f


def charge(s, frac, cost: float, ledger_slot: int = L_MOVE_SLOT) -> float:
    """개체마다 cost × frac을 에너지에서 빼고 장부에 적는다. 뺀 합을 돌려준다."""
    e = s.energy                                           # 상태 묶음의 칸은 바꿔 끼울 수 없다 — 배열 안에서 고친다
    before = e.astype(np.float64)
    e -= (cost * np.asarray(frac)).astype(e.dtype)
    paid = float((before - e.astype(np.float64)).sum())    # 실제로 빠진 양(반올림 포함)을 적는다
    s.ledger[ledger_slot] += paid
    return paid


def game_mask(s):
    """놀이에 드는 개체: 살아 있고 깨어 있고 이번 스텝에 신호 2번을 낸(0이 아닌) 개체. 갓 난 개체는 아직 낸 적이 없다."""
    return s.alive & (s.asleep <= 0.0) & (s.sig[:, CH] != 0.0)


def elder_mask(ids, q: float = ELDER_Q):
    """터줏대감인가 — 개체 번호의 해시로 정한다(물려받지 않고, 다시 불러도 같다)."""
    h = (np.asarray(ids).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)) >> np.uint64(40)     # 위 24비트
    return h.astype(np.float64) / float(1 << 24) < q


class Regions:
    """지역(한 변 size인 네모)마다의 부호 ±1. block 스텝마다 지역별로 flip 확률로 뒤집힌다.
    부호는 (seed, 구간 번호)만으로 정해져 이어 돌려도 같다. at(rel) → (부호 배열, 마지막 뒤집힘 뒤 스텝 수 배열)."""

    def __init__(self, seed: int, w: float, h: float, size: float = ELDER_REGION, block: int = ELDER_BLOCK,
                 flip: float = ELDER_FLIP):
        self.seed, self.size, self.block, self.flip = int(seed), float(size), int(block), float(flip)
        self.nx, self.ny = max(1, int(round(w / size))), max(1, int(round(h / size)))
        self.n = self.nx * self.ny
        self.k = 0                                                     # 지금까지 반영한 구간 번호
        self.sign = np.where(np.random.default_rng([self.seed, 771, 0]).random(self.n) < 0.5, -1.0, 1.0)
        self.last = np.zeros(self.n, dtype=np.int64)                   # 마지막으로 뒤집힌 rel 스텝

    def at(self, rel: int):
        k = int(rel) // self.block
        if k < self.k:
            raise ValueError("Regions는 앞으로만 간다")
        while self.k < k:
            self.k += 1
            f = np.random.default_rng([self.seed, 771, self.k]).random(self.n) < self.flip
            self.sign[f] *= -1.0
            self.last[f] = self.k * self.block
        return self.sign, int(rel) - self.last

    def of(self, x, y):
        """자리 (x, y)의 지역 번호."""
        ix = np.minimum((np.asarray(x) / self.size).astype(np.int64), self.nx - 1)
        iy = np.minimum((np.asarray(y) / self.size).astype(np.int64), self.ny - 1)
        return iy * self.nx + ix


def impose_elders(s, elders, regions: Regions, rel: int):
    """깨어 있는 터줏대감의 신호 2번을 자기 지역의 부호(크기 1)로 덮어쓴다. 다음 스텝에 이웃이 듣는 값이다.
    자는 개체·보통 개체·신호 1번은 안 건드린다. (지역 번호, 뒤집힌 뒤 스텝 수)를 개체 자리별로 돌려준다."""
    sign, since = regions.at(rel)
    reg = regions.of(s.x, s.y)
    m = elders & s.alive & (s.asleep <= 0.0)
    s.sig[m, CH] = sign[reg[m]].astype(s.sig.dtype)
    return reg, since[reg]


@njit(cache=True)
def _elder_counts(x, y, pos, free_idx, eld_idx, w, h, r2, same, tot):
    for a in range(free_idx.shape[0]):
        i = free_idx[a]
        for b in range(eld_idx.shape[0]):
            j = eld_idx[b]
            dx = abs(x[i] - x[j])
            if dx > w - dx:
                dx = w - dx
            if dx * dx > r2:
                continue
            dy = abs(y[i] - y[j])
            if dy > h - dy:
                dy = h - dy
            if dx * dx + dy * dy > r2:
                continue
            tot[i] += 1
            if pos[i] == pos[j]:
                same[i] += 1


def elder_counts(x, y, pos, free, eld, w: float, h: float, r: float):
    """보통 개체(free)마다, 둥근 세계의 거리 r 안 터줏대감(eld) 수 tot와 그 가운데 나와 부호가 같은 수 same."""
    n = len(x)
    same, tot = np.zeros(n, dtype=np.int64), np.zeros(n, dtype=np.int64)
    _elder_counts(np.asarray(x, dtype=np.float64), np.asarray(y, dtype=np.float64), np.asarray(pos, dtype=np.bool_),
                  np.flatnonzero(free).astype(np.int64), np.flatnonzero(eld).astype(np.int64),
                  float(w), float(h), float(r) * float(r), same, tot)
    return same, tot


class ElderTally:
    """둘째 계단의 한 구간: 보통 개체가 곁의 터줏대감과 같은 부호를 낸 비율 M(전체 · 갓 뒤집힌 지역 · 그 밖)."""

    def __init__(self):
        self.same = self.tot = self.same_f = self.tot_f = 0
        self.n_free = self.n_reach = self.n_eld = self.n_alive = 0

    def add(self, same, tot, free, eld, alive, fresh) -> None:
        self.same += int(same.sum())
        self.tot += int(tot.sum())
        self.same_f += int(same[fresh].sum())
        self.tot_f += int(tot[fresh].sum())
        self.n_free += int(free.sum())
        self.n_reach += int((free & (tot > 0)).sum())
        self.n_eld += int(eld.sum())
        self.n_alive += int(alive.sum())

    def row(self) -> dict:
        d = lambda a, b: a / b if b else None           # noqa: E731
        return {"M": d(self.same, self.tot), "M_fresh": d(self.same_f, self.tot_f),
                "M_settled": d(self.same - self.same_f, self.tot - self.tot_f),
                "reach": d(self.n_reach, self.n_free), "elders": d(self.n_eld, self.n_alive)}


def play_elder(world, mode: str, cost: float, regions: Regions, rel: int, tally=None, etally=None):
    """둘째 계단의 한 스텝: 터줏대감의 신호를 지역 부호로 덮어쓴 뒤, 깨어 있고 신호를 낸 보통 개체가 듣는 거리 안
    터줏대감 가운데 부호가 다른 비율 × cost를 낸다. 곁에 터줏대감이 없는 개체·자는 개체·터줏대감은 절반.
      elder 위 놀이 · elder-anti 뒤집은 놀이(부호가 같은 비율 × cost) · elder-flat 모두가 늘 절반(대조) · elder-none 아무것도 안 냄(재기만)."""
    s, cfg = world.s, world.cfg
    elders = elder_mask(s.ids)
    reg, since = impose_elders(s, elders, regions, rel)
    mask = game_mask(s)
    pos = s.sig[:, CH] > 0.0
    free, eld = mask & ~elders, mask & elders
    same, tot = elder_counts(s.x, s.y, pos, free, eld, cfg.world_w, cfg.world_h, cfg.hear_range)
    paid = 0.0
    if mode in ("elder", "elder-anti"):
        paid = charge(s, pay_frac(same, tot, s.alive, free, mode == "elder-anti"), cost)
    elif mode == "elder-flat":
        paid = charge(s, np.where(s.alive, 0.5, 0.0), cost)
    elif mode != "elder-none":
        raise ValueError(mode)
    if etally is not None:
        etally.add(same, tot, free, eld, s.alive, since <= ELDER_FRESH)
    if tally is not None:                                  # 보통 개체끼리의 맞춤 A·양 비율 p(터줏대감은 뺀다)
        fs, ft = match_counts(s.x, s.y, pos, free, cfg.world_w, cfg.world_h, cfg.hear_range)
        tally.add(fs, ft, pos, free, s.alive, paid)
    return pos, mask


def scramble_heard(sig_ch, mask, how: str, rng):
    """다음 스텝에 들릴 값을 고친다(이번 스텝에 낸 값은 이미 읽은 뒤). keep 그대로 · zero 0 · perm mask끼리 섞음."""
    if how == "zero":
        sig_ch[mask] = 0.0
    elif how == "perm":
        idx = np.flatnonzero(mask)
        sig_ch[idx] = sig_ch[rng.permutation(idx)]
    elif how != "keep":
        raise ValueError(how)
    return sig_ch


class Constancy:
    """한 개체가 깨어 있는 스텝 가운데 자기 다수 부호를 낸 비율. 자리의 개체가 바뀌면 그 자리는 뺀다."""

    def __init__(self, n: int):
        self.ids = None
        self.ok = np.ones(n, dtype=bool)
        self.n_pos = np.zeros(n, dtype=np.int64)
        self.n_all = np.zeros(n, dtype=np.int64)

    def add(self, ids, pos, mask) -> None:
        if self.ids is None:
            self.ids = np.array(ids).copy()
        self.ok &= (np.asarray(ids) == self.ids)
        self.n_pos[mask] += np.asarray(pos)[mask]
        self.n_all[mask] += 1

    def shares(self, min_steps: int = 100):
        m = self.ok & (self.n_all >= min_steps)
        frac = self.n_pos[m] / self.n_all[m]
        return np.maximum(frac, 1.0 - frac)


class Persist:
    """틈(들리지 않게 한 구간) 앞 창과 뒤 창에서 한 개체의 다수 부호가 같은가. 자리의 개체가 바뀌면 그 자리는 뺀다."""

    def __init__(self, n: int):
        self.ids = None
        self.ok = np.ones(n, dtype=bool)
        self.n_pos = np.zeros((2, n), dtype=np.int64)
        self.n_all = np.zeros((2, n), dtype=np.int64)

    def add(self, ids, pos, mask, phase: int) -> None:
        """phase 0 앞 창 · 1 뒤 창."""
        if self.ids is None:
            self.ids = np.array(ids).copy()
        self.ok &= (np.asarray(ids) == self.ids)
        self.n_pos[phase][mask] += np.asarray(pos)[mask]
        self.n_all[phase][mask] += 1

    def share(self, min_steps: int = 20):
        """(두 창의 다수 부호가 같은 개체의 몫, 센 개체 수). 한 창에서 반반인 개체는 뺀다."""
        m = self.ok & (self.n_all[0] >= min_steps) & (self.n_all[1] >= min_steps)
        m &= (2 * self.n_pos[0] != self.n_all[0]) & (2 * self.n_pos[1] != self.n_all[1])
        if not m.any():
            return math.nan, 0
        maj = 2 * self.n_pos[:, m] > self.n_all[:, m]
        return float((maj[0] == maj[1]).mean()), int(m.sum())


def gap_phase(t: int, mid: int, k: int, win: int):
    """잰 스텝 t(0부터)가 어느 창인가: pre [mid − win, mid) · gap [mid, mid + k) · post [mid + k, mid + k + win) · 그 밖 None."""
    if mid - win <= t < mid:
        return "pre"
    if mid <= t < mid + k:
        return "gap"
    if mid + k <= t < mid + k + win:
        return "post"
    return None


def gap_deaf(t: int, mid: int, k: int) -> bool:
    """스텝 t 뒤에 들릴 값을 지워야 하나 — 지운 값은 다음 스텝에 들리므로 gap 창의 스텝들이 "못 듣고 낸" 스텝이 된다."""
    return mid - 1 <= t < mid + k - 1


class Fan:
    """add를 여러 누적기에 그대로 넘긴다(전체 구간과 창별 구간을 같이 세려고)."""

    def __init__(self, targets):
        self.targets = [t for t in targets if t is not None]

    def add(self, *a) -> None:
        for t in self.targets:
            t.add(*a)


class Tally:
    """한 구간의 맞춤·부호·낸 양을 모은다."""

    def __init__(self):
        self.same = self.tot = self.n_mask = self.n_pos = self.n_alone = self.n_alive = self.steps = 0
        self.m_sum = 0.0
        self.m_n = 0
        self.paid = 0.0

    def add(self, same, tot, pos, mask, alive, paid: float) -> None:
        self.steps += 1
        self.same += int(same.sum())
        self.tot += int(tot.sum())
        self.n_mask += int(mask.sum())
        self.n_pos += int((pos & mask).sum())
        has = mask & (tot > 0)
        self.n_alone += int((mask & (tot == 0)).sum())
        self.n_alive += int(alive.sum())
        self.m_sum += float((same[has] / tot[has]).sum())
        self.m_n += int(has.sum())
        self.paid += paid

    def row(self) -> dict:
        d = lambda a, b: a / b if b else None           # noqa: E731
        p = d(self.n_pos, self.n_mask)
        return {"A": d(self.same, self.tot), "p": p, "A_rand": None if p is None else p * p + (1 - p) * (1 - p),
                "m": d(self.m_sum, self.m_n), "nbr": d(self.tot, self.n_mask), "alone": d(self.n_alone, self.n_mask),
                "awake": d(self.n_mask, self.n_alive), "paid": d(self.paid, self.n_alive)}


def play(world, mode: str, cost: float, tally: Tally | None):
    """방금 끝난 스텝의 신호로 놀이를 한 번 한다. (pos, mask)를 돌려준다."""
    s, cfg = world.s, world.cfg
    mask = game_mask(s)
    pos = s.sig[:, CH] > 0.0
    same, tot = match_counts(s.x, s.y, pos, mask, cfg.world_w, cfg.world_h, cfg.hear_range)
    paid = 0.0
    if mode == "game":
        paid = charge(s, pay_frac(same, tot, s.alive, mask), cost)
    elif mode == "flat":
        paid = charge(s, np.where(s.alive, 0.5, 0.0), cost)
    elif mode != "none":
        raise ValueError(mode)
    if tally is not None:
        tally.add(same, tot, pos, mask, s.alive, paid)
    return pos, mask


def cmd_evolve(a) -> int:
    from kkumteul import checkpoint as ckpt

    cdir = a.out / "checkpoints"
    meta_p = a.out / "convention.json"
    a.out.mkdir(parents=True, exist_ok=True)
    params = {"seed": a.seed, "mode": a.mode, "cost": a.cost, "channel": CH}
    if a.mode.startswith("elder"):                        # 둘째 계단의 상수도 남겨, 바꾼 뒤 같은 폴더로 이어 돌리면 멈춘다
        params.update({"elder_q": ELDER_Q, "elder_region": ELDER_REGION, "elder_block": ELDER_BLOCK, "elder_flip": ELDER_FLIP})
    last = ckpt.latest(cdir) if cdir.exists() else None
    if last is not None:
        meta = json.loads(meta_p.read_text())
        if {k: meta[k] for k in params} != params:
            print(f"이 폴더는 다른 설정으로 시작됐다: {meta}", file=sys.stderr)
            return 2
        world, _ = ckpt.load(last)
    else:
        saved = ckpt.read_config(a.ckpt)
        world, _ = ckpt.load(a.ckpt, saved.with_overrides([f"seed={a.seed}"]))
        meta = {**params, "parent": a.ckpt.name, "parent_step": int(world.step_no)}
        meta_p.write_text(json.dumps(meta, indent=1, ensure_ascii=False))
    s = world.s
    t0 = int(meta["parent_step"])
    end = t0 + a.steps                                    # steps는 처음부터 센 길이 — 늘려서 다시 부르면 이어 돈다
    tally, gens, births = Tally(), [], 0
    elder = a.mode.startswith("elder")
    regions = Regions(a.seed, world.cfg.world_w, world.cfg.world_h) if elder else None
    etally = ElderTally() if elder else None
    spend0 = float(s.ledger[1] + s.ledger[2] + s.ledger[3])
    with open(a.out / "progress.jsonl", "a") as prog:
        while world.step_no < end:
            world.step()
            rel = world.step_no - t0
            if elder:
                play_elder(world, a.mode, a.cost, regions, rel, tally, etally)
            else:
                play(world, a.mode, a.cost, tally)
            if rel % 1000 == 0:
                b, d = world.drain_events()
                births += len(b)
                if len(d):
                    gens.append(float(d["gen"].mean()))
            if rel % a.log == 0:
                world.check_sane()
                bal = world.energy_balance()
                den = bal["spawn"] + bal["inject"]
                spend1 = float(s.ledger[1] + s.ledger[2] + s.ledger[3])
                row = {"step": int(world.step_no), "rel": rel, "pop": int(s.alive.sum()), **tally.row(),
                       **(etally.row() if elder else {}),
                       "spend": (spend1 - spend0 - tally.paid) / tally.n_alive if tally.n_alive else None,
                       "gen": float(np.mean(gens)) if gens else None, "births": births,
                       "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0}
                prog.write(json.dumps(row) + "\n")
                prog.flush()
                tally, gens, births, spend0 = Tally(), [], 0, spend1
                etally = ElderTally() if elder else None
            if rel % a.save == 0 or world.step_no == end:
                ckpt.save(world, cdir, {"convention": meta})
    (a.out / "done").write_text(f"{world.step_no}\n")
    print(f"끝: step {world.step_no}, 개체 {int(s.alive.sum())}")
    return 0


def _msd(v):
    v = np.asarray(v, dtype=np.float64)
    return {"mean": float(v.mean()), "sd": float(v.std(ddof=1)) if len(v) > 1 else 0.0, "per_rep": [float(x) for x in v]}


def summarize(reps: list) -> dict:
    """판(rep)마다 {팔: {A, p, constancy}} → 팔별 평균·sd와 짝 차(keep − zero, keep − perm)."""
    arms = list(reps[0])
    out = {arm: {k: _msd([r[arm][k] for r in reps]) for k in ("A", "p", "constancy")} for arm in arms}
    for other in ("zero", "perm"):
        if "keep" in arms and other in arms:
            out[f"keep-{other}"] = _msd([r["keep"]["A"] - r[other]["A"] for r in reps])
    if "gap" in arms and all("stay" in r["gap"] for r in reps):
        out["gap"].update({k: _msd([r["gap"][k] for r in reps]) for k in ("stay", "A_pre", "A_gap", "A_post")})
        if "keep" in arms:                                   # 틈이 없던 팔의 같은 창과 견준다
            out["keep"].update({k: _msd([r["keep"][k] for r in reps]) for k in ("stay", "A_pre", "A_gap", "A_post")})
            out["stay_keep-gap"] = _msd([r["keep"]["stay"] - r["gap"]["stay"] for r in reps])
    return out


def classify(summary: dict, base_a: float) -> dict:
    """무엇으로 맞추나. L 듣고 맞춤 · G 타고남 · P 같은 처지·단서 · none 맞춤이 바탕보다 높지 않음."""
    a = summary["keep"]["A"]["mean"]
    d = summary["keep-perm"]
    listen = d["mean"] >= LISTEN_MIN and d["mean"] > 2.0 * d["sd"]
    fixed = summary["keep"]["constancy"]["mean"] >= FIXED_MIN
    raised = a >= base_a + RAISED_MIN
    route = "L" if listen else "G" if (fixed and raised) else "P" if raised else "none"
    return {"route": route, "A": a, "listen_share": d["mean"], "listen_sd": d["sd"],
            "constancy": summary["keep"]["constancy"]["mean"], "p": summary["keep"]["p"]["mean"]}


def elder_listen(reps: list) -> dict:
    """둘째 계단 탐침: 판마다 {keep: {M}, perm: {M}} → M의 keep − perm이 문턱(크기 · 판 간 sd의 2배)을 넘으면 "들어서"."""
    d = _msd([r["keep"]["M"] - r["perm"]["M"] for r in reps])
    out = {"listen": bool(d["mean"] >= LISTEN_MIN and d["mean"] > 2.0 * d["sd"]), "listen_share": d["mean"],
           "listen_sd": d["sd"], "M": float(np.mean([r["keep"]["M"] for r in reps])),
           "M_perm": float(np.mean([r["perm"]["M"] for r in reps])), "per_rep": d["per_rep"]}
    if all("constancy" in r["keep"] for r in reps):
        # 보조 지표: 부호는 안 바꾸고 자리만 옮겨(어긋난 터줏대감을 피해) M을 올리는 길을 가른다 — 그러면 한결같음이 높다
        c = float(np.mean([r["keep"]["constancy"] for r in reps]))
        out.update({"constancy": c, "fixed": bool(c >= FIXED_MIN),
                    "reach": float(np.mean([r["keep"]["reach"] for r in reps])),
                    "reach_perm": float(np.mean([r["perm"]["reach"] for r in reps]))})
    return out


def cmd_probe_elder(a) -> int:
    """둘째 계단 판정 나): 놀이 없이(elder-none) 터줏대감만 내게 하고, 들릴 신호 2번을 그대로(keep) · 깬 개체끼리 섞어(perm)
    보통 개체가 곁 터줏대감과 같은 부호를 내는 비율 M을 잰다. 지역 부호는 탐침 씨앗으로 새로 정한다(rel 0부터).
    보통 개체의 한결같음(한 개체가 자기 다수 부호를 낸 비율)도 같이 잰다. --elder-play elder면 낼 몫도 물린다(서술용)."""
    from kkumteul import checkpoint as ckpt

    saved = ckpt.read_config(a.ckpt)
    arms = [x for x in a.arms.split(",") if x != "zero"]
    reps = []
    for r in range(a.reps):
        rep = {}
        for arm in arms:
            world, _ = ckpt.load(a.ckpt, saved.with_overrides([f"seed={a.seed + r}"]))
            s = world.s
            g = np.random.default_rng([a.seed, r, 99])
            regions = Regions(a.seed + r, world.cfg.world_w, world.cfg.world_h)
            tally, etally, const = Tally(), ElderTally(), Constancy(len(s.alive))
            for t in range(1, a.warm + a.steps + 1):
                world.step()
                on = t > a.warm
                pos, mask = play_elder(world, a.elder_play, a.cost, regions, t, tally if on else None,
                                       etally if on else None)
                if on:
                    const.add(s.ids, pos, mask & ~elder_mask(s.ids))
                scramble_heard(s.sig[:, CH], mask, arm, g)
            sh = const.shares()
            bal = world.energy_balance()
            den = bal["spawn"] + bal["inject"]
            rep[arm] = {**tally.row(), **etally.row(), "constancy": float(np.median(sh)) if len(sh) else math.nan,
                        "n_const": int(len(sh)), "pop": int(s.alive.sum()),
                        "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0}
            print(f"판 {r} 팔 {arm}: M {rep[arm]['M']:.3f} (갓 {rep[arm]['M_fresh']:.3f}) A {rep[arm]['A']:.3f} "
                  f"p {rep[arm]['p']:.3f} 한결같음 {rep[arm]['constancy']:.3f} 개체 {rep[arm]['pop']}", file=sys.stderr, flush=True)
        reps.append(rep)
    out = {"ckpt": a.ckpt.name, "seed": a.seed, "steps": a.steps, "warm": a.warm, "mode": a.elder_play, "cost": a.cost,
           "reps": reps,
           "summary": {arm: {k: _msd([r[arm][k] for r in reps])
                             for k in ("M", "M_fresh", "M_settled", "A", "p", "constancy", "reach")} for arm in arms}}
    if "keep" in arms and "perm" in arms:
        out["elder"] = elder_listen(reps)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for arm, v in out["summary"].items():
        print(f"{arm}: M {v['M']['mean']:.3f} ± {v['M']['sd']:.3f} · A {v['A']['mean']:.3f} · p {v['p']['mean']:.3f}")
    if "elder" in out:
        e = out["elder"]
        print(f"keep-perm: {e['listen_share']:+.3f} ± {e['listen_sd']:.3f} → {'들어서' if e['listen'] else '듣지 않음'} · "
              f"한결같음 {e['constancy']:.3f}{' (굳은 부호)' if e['fixed'] else ''} · reach keep {e['reach']:.3f} perm {e['reach_perm']:.3f}")
    return 0


def cmd_probe(a) -> int:
    from kkumteul import checkpoint as ckpt

    if a.elder:
        return cmd_probe_elder(a)
    saved = ckpt.read_config(a.ckpt)
    arms = a.arms.split(",")
    reps = []
    for r in range(a.reps):
        rep = {}
        for arm in arms:
            world, _ = ckpt.load(a.ckpt, saved.with_overrides([f"seed={a.seed + r}"]))
            s = world.s
            g = np.random.default_rng([a.seed, r, 99])
            for _ in range(a.warm):
                world.step()
                scramble_heard(s.sig[:, CH], game_mask(s), "keep" if arm == "gap" else arm, g)   # gap 팔은 틈 전까지 keep과 같다
            tally, const = Tally(), Constancy(len(s.alive))
            # 틈 창(셋째 계단의 "들리지 않게 한 뒤에도 부호가 남는가"): 모든 팔에서 같은 창을 재고, gap 팔만 가운데 k스텝을 지운다
            mid, per, win = a.steps // 2, Persist(len(s.alive)), {k: Tally() for k in ("pre", "gap", "post")}
            for t in range(a.steps):
                world.step()
                ph = gap_phase(t, mid, a.gap, a.gap_win)
                pos, mask = play(world, "none", 0.0, Fan([tally, win.get(ph)]))
                const.add(s.ids, pos, mask)
                if ph in ("pre", "post"):
                    per.add(s.ids, pos, mask, 0 if ph == "pre" else 1)
                how = arm if arm != "gap" else ("zero" if gap_deaf(t, mid, a.gap) else "keep")
                scramble_heard(s.sig[:, CH], mask, how, g)
            sh = const.shares()
            bal = world.energy_balance()
            den = bal["spawn"] + bal["inject"]
            stay, n_stay = per.share()
            rep[arm] = {**tally.row(), "constancy": float(np.median(sh)) if len(sh) else math.nan, "n_const": int(len(sh)),
                        "pop": int(s.alive.sum()), "ledger_rel": abs(bal["residual"]) / den if den > 0 else 0.0,
                        "stay": stay, "n_stay": n_stay, **{f"A_{k}": v.row()["A"] for k, v in win.items()}}
            print(f"판 {r} 팔 {arm}: A {rep[arm]['A']:.3f} p {rep[arm]['p']:.3f} 한결같음 {rep[arm]['constancy']:.3f} "
                  f"개체 {rep[arm]['pop']}", file=sys.stderr, flush=True)
        reps.append(rep)
    summary = summarize(reps)
    out = {"ckpt": a.ckpt.name, "seed": a.seed, "steps": a.steps, "warm": a.warm, "reps": reps, "summary": summary}
    if "keep-perm" in summary:
        out["classify"] = classify(summary, a.base_a)
    text = json.dumps(out, indent=1, ensure_ascii=False)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(text)
    for k, v in summary.items():
        if "A" in v:
            print(f"{k}: A {v['A']['mean']:.3f} ± {v['A']['sd']:.3f} · p {v['p']['mean']:.3f} · 한결같음 {v['constancy']['mean']:.3f}"
                  + (f" · 틈 창 A 앞 {v['A_pre']['mean']:.3f} 틈 {v['A_gap']['mean']:.3f} 뒤 {v['A_post']['mean']:.3f} · "
                     f"남은 몫 {v['stay']['mean']:.3f}" if "stay" in v else ""))
        else:
            print(f"{k}: {v['mean']:+.3f} ± {v['sd']:.3f}")
    if "classify" in out:
        print("갈래:", out["classify"]["route"])
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("evolve")
    e.add_argument("ckpt", type=Path)
    e.add_argument("--out", type=Path, required=True)
    e.add_argument("--seed", type=int, required=True)
    e.add_argument("--mode", choices=("game", "flat", "none", "elder", "elder-anti", "elder-flat", "elder-none"), required=True)
    e.add_argument("--cost", type=float, required=True, help="스텝당 가장 많이 내는 양(모두 어긋날 때). 혼자·자는 개체는 그 절반")
    e.add_argument("--steps", type=int, default=500_000)
    e.add_argument("--save", type=int, default=100_000)
    e.add_argument("--log", type=int, default=10_000)
    e.set_defaults(fn=cmd_evolve)
    p = sub.add_parser("probe")
    p.add_argument("ckpt", type=Path)
    p.add_argument("--reps", type=int, default=6)
    p.add_argument("--seed", type=int, default=7300)
    p.add_argument("--steps", type=int, default=2000)
    p.add_argument("--warm", type=int, default=200)
    p.add_argument("--arms", default="keep,zero,perm", help="keep · zero · perm · gap(가운데 --gap 스텝만 들릴 값을 지움)")
    p.add_argument("--gap", type=int, default=20, help="gap 팔: 들리지 않게 하는 스텝 수")
    p.add_argument("--gap-win", type=int, default=100, help="틈 앞·뒤로 다수 부호를 재는 창의 길이")
    p.add_argument("--base-a", type=float, default=0.543, help="바탕 무리의 맞춤 비율(갈래 가르기의 기준)")
    p.add_argument("--elder", action="store_true", help="둘째 계단 탐침(elder-none, 팔 keep·perm에서 M)")
    p.add_argument("--elder-play", choices=("elder-none", "elder"), default="elder-none",
                   help="--elder 탐침 동안의 놀이. 판정 나)는 elder-none만 쓴다. elder는 낼 몫을 물리는 서술용(--cost와 함께)")
    p.add_argument("--cost", type=float, default=0.0)
    p.add_argument("--json", type=Path)
    p.set_defaults(fn=cmd_probe)
    a = ap.parse_args(argv)
    if getattr(a, "cost", 0.0) < 0:
        ap.error("--cost는 0 이상이어야 한다(음수면 에너지가 생긴다)")
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
