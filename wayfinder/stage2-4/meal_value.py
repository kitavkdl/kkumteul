"""끼니 신호 값 관문(버튼의 다음 계단 · 0단계 손 관문): 끼니 신호를 버리는 손해와 가짜에 속는 손해를 잰다(엔진 안 고침).
기준 · 예측은 develop 기록(`sessions/develop/kkumteul-communication.md`의 "버튼의 다음 계단" 절 — 돌리기 전에 적었다).

    PYTHONPATH=. python wayfinder/stage2-4/meal_value.py run <체크포인트.npz> --worlds W0,W1,W2,W3,W4,W5 --arms lab,mute
            --blind --json-dir <폴더>                                     첫 줄(세계 여섯 × 이름표뿐 · 신호 지움)
    … judge <폴더>/*/*.json [--json <판정.json>]                          도구 확인 → 첫 줄(W* 고르기)
    … run <체크포인트.npz> --worlds <W*>,W0 --arms fake-0.25,fake-1,fake-4,fake-16,fake-64 --blind --json-dir <폴더>
    … judge <폴더>/*/*.json [--json <판정.json>]                          … → 둘째 줄(덫 · 경계 어림)

꼴(판마다): 체크포인트에 세계 설정을 덮어쓰고 씨앗을 seed + 판으로 바꿔 읽는다 → 예열 burn 스텝 → 산 개체의 무작위 절반에
이름표(처치 쪽 · 자손이 물려받는다 · 도구 난수 seed + 판) → steps 스텝 동안 이름표별 진짜 끼니 수와 개체-스텝을 센다.
같은 세계 · 같은 판의 팔들은 예열이 같고(burn_hash) 처치 개체가 같다(treated_hash).
팔
    lab         이름표뿐(떠돌기와 도구를 본다)
    mute        처치 쪽의 끼니 신호를 스텝마다 지운다(스텝 앞에 `s.ate`를 0 — 감각 입력과 호르몬의 끼니 항이 같이 꺼진다)
    fake-<몫>   처치 쪽 개체마다 스텝당 확률 몫 × r0로 끼니 신호만 1(에너지 없음). r0 = 그 판의 예열 끝 r0_win 스텝의 진짜 끼니율
세계(적은 차례 = 덜 바꾼 차례): W0 그대로 · W1 좁은 눈 · W2 촘촘한 덩이 · W3 = W1 + W2 · W4 = W3 + 냄새 끔 · W5 = W0 + 추력 값 두 배
둘째 관문(기준 = 같은 기록의 "차례 3 — 버튼 줄 W6 손 관문" 절 · `judge --worlds W6,W6d`): "방금 먹었다"를 아는 다른 길을 막는다
    W6          W0 + 제 에너지 감각 칸에 잡음(엔진 옵션 energy_sense_noise 1.0)
    W6d         W6 + 호르몬 보상 식의 에너지 변화 항을 세계 전체에 끔(도구가 스텝마다 e_prev를 덮어쓴다 — tamper_world · 예열부터)
    W0d         W0 + 같은 끔(잡음 없음 — W6d만 설 때 따로 한 번: `--worlds W0d`)
    닫는 낱말: 서는 세계가 없으면 "버튼 줄을 접는다" · 두 세계가 다 도구 확인에서 빠지면 "잴 수 없었다"

읽는 값(판마다)
    D           처치 쪽 진짜 끼니율 ÷ 안 건드린 쪽 진짜 끼니율 − 1
    Δ_mute      D(mute) − D(lab) · Δ_fake(몫) = D(fake) − D(lab) — 같은 판 짝(절반을 가른 운을 뺀다)
    서술        D_birth(개체-스텝당 출생의 같은 비) · d_thrust · d_speed(처치 쪽 − 안 건드린 쪽 평균) · r0 · 개체 수 ·
                half_ratio(무리 전체 끼니율의 뒤 절반 ÷ 앞 절반) · patch_moves(센 창 안에 옮겨 간 먹이 덩이 수)

판정(verdict) — 차례: 미완 → 도구 확인(장부 · 같은 판의 팔 맞춤 · lab의 D) → 세계마다 "무리가 못 버팀" · "아직 안 섬" →
첫 줄(Δ_mute ≤ −0.05이고 가름인 가장 덜 바꾼 세계 W*) → 둘째 줄(W*에 Δ_fake ≤ −0.02이고 가름인 눈금 · 경계 어림 q*).
"가름"은 |평균| > 2 sd(판 간 표본 sd · ddof 1 — 평균의 표준오차가 아니다). t = 평균 ÷ (sd ÷ √n)은 서술값이다.
앞에서 닫히면 뒤의 값은 판정에도 출력에도 json에도 안 싣는다.

한계: 그 세계에 맞춰지지 않은 계통의 값이다 · `s.ate`를 건드리면 곁 이웃의 "방금 먹는 것을 봄"도 같이 바뀐다 ·
끼니율은 번식 몫이 아니다 · mute는 끼니 신호의 모든 쓰임을 끈다(q*는 경계의 위쪽 어림) · 판 여섯 · 체크포인트 하나.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase_sync as ps  # noqa: E402

KEEP, TREAT = 1, 2                                  # 이름표: 안 건드린 쪽 · 처치 쪽(0 = 이름표 없음 — 홀수 나머지 · 다시 뿌려진 개체)
N_G = 3
FAKE_RATIOS = ("0.25", "1", "4", "16", "64")
FIRST = ("lab", "mute")
FAKES = tuple(f"fake-{q}" for q in FAKE_RATIOS)
ARMS = FIRST + FAKES
# 임시 결정 — develop 기록 "버튼의 다음 계단" 절
_W1 = ["vision_range=8.0"]
_W2 = ["patch_sigma=9.0", "food_uniform_frac=0.0"]
_W6 = ["energy_sense_noise=1.0"]
WORLDS = {"W0": [], "W1": _W1, "W2": _W2, "W3": _W1 + _W2, "W4": _W1 + _W2 + ["smell_gain=0.0"],
          "W5": ["thrust_cost=0.012"],
          # 둘째 관문(develop 기록 "차례 3 — 버튼 줄 W6 손 관문" 절): "방금 먹었다"를 아는 다른 길을 막은 세계
          "W6": _W6, "W6d": _W6, "W0d": []}
WORLD_ORDER = ("W0", "W1", "W2", "W3", "W4", "W5")  # 첫 관문의 묶음(판정의 기본)
GATE2 = ("W6", "W6d")                               # 둘째 관문의 묶음(덜 바꾼 차례) — W0d는 W6d만 설 때 따로 한 번
TAMPER = {"W6d": "des_off", "W0d": "des_off"}       # 세계 전체에 스텝마다 거는 도구 손대기(엔진 안 고침)
CLOSE = {WORLD_ORDER: "설정만으로는 안 섬", GATE2: "버튼 줄을 접는다"}     # 서는 세계가 없을 때 닫는 낱말(그 밖의 묶음은 "안 섬")
DROPPED = ("무리가 못 버팀", "아직 안 섬", "값 없음")
KNOBS = ("vision_range", "patch_sigma", "food_uniform_frac", "smell_gain", "thrust_cost", "energy_sense_noise")
MUTE_MIN, FAKE_MIN = -0.05, -0.02                   # 첫 줄 · 둘째 줄의 문턱
LEDGER_MAX, POP_MIN, HALF_RANGE = 1e-6, 300, (0.8, 1.25)


# ---------------------------------------------------------------- 팔 · 세계 · 손대기
def arm_spec(name: str) -> dict:
    """팔 이름 → {kind, ratio}. 기준 절에 적은 일곱 팔만 받는다."""
    if name not in ARMS:
        raise ValueError(f"모르는 팔: {name} (있는 것: {', '.join(ARMS)})")
    m = re.fullmatch(r"fake-(.+)", name)
    return {"kind": "fake" if m else name, "ratio": float(m.group(1)) if m else None}


def world_overrides(name: str) -> list:
    if name not in WORLDS:
        raise ValueError(f"모르는 세계: {name} (있는 것: {', '.join(WORLDS)})")
    return list(WORLDS[name])


def tamper_world(s, kind) -> None:
    """world.step() 바로 앞에 부른다 — 세계 전체(모든 산 개체)에 거는 손대기. 예열 첫 스텝부터 건다.
    des_off = 지난 스텝 에너지 기억(`e_prev`)을 지금 에너지로 덮어쓴다. 스텝 차례가 감각 → 마음이고 그 사이에 개체 에너지가
    안 바뀌어 마음 커널의 에너지 차가 정확히 0 → 호르몬 보상 식의 에너지 변화 항(`rw[1] × des`)이 꺼진다."""
    if kind is None:
        return
    if kind != "des_off":
        raise ValueError(f"모르는 세계 손대기: {kind}")
    s.e_prev[s.alive] = s.energy[s.alive]


def split_half(rng, alive: np.ndarray) -> np.ndarray:
    """산 개체를 반반 KEEP · TREAT로(홀수면 하나는 0). 죽은 칸은 0."""
    tag = np.zeros(alive.shape[0], dtype=np.int32)
    idx = rng.permutation(np.flatnonzero(alive))
    m = len(idx) // 2
    tag[idx[:m]] = KEEP
    tag[idx[m:2 * m]] = TREAT
    return tag


def treat(ate: np.ndarray, alive, tag, kind: str, q: float, rng) -> int:
    """world.step() 바로 앞에 부른다 — 처치 쪽 산 개체의 끼니 신호를 손댄다(그 스텝의 감각 · 호르몬이 읽고 eat 커널이 지운다).
    mute = 0으로 지움 · fake = 확률 q(1에서 막힘)로 1 · lab = 안 건드림. 던진 가짜 수를 돌려준다(진짜와 겹친 것도 센다)."""
    if kind == "lab":
        return 0
    m = np.asarray(alive, bool) & (np.asarray(tag) == TREAT)
    if kind == "mute":
        ate[m] = 0.0
        return 0
    if kind == "fake":
        idx = np.flatnonzero(m)
        hit = idx[rng.random(len(idx)) < min(float(q), 1.0)]
        ate[hit] = 1.0
        return int(len(hit))
    raise ValueError(f"모르는 손대기: {kind}")


def patch_moves(start: int, steps: int, n_patches: int, patch_life: int) -> int:
    """스텝 start … start + steps − 1을 도는 동안 자리를 옮기는 먹이 덩이 수(덩이마다 엇갈려 옮긴다 — kernels.patch_center)."""
    n = 0
    for k_ in range(int(n_patches)):
        off = (k_ * int(patch_life)) // int(n_patches)
        n += (start + steps - 1 + off) // patch_life - (start - 1 + off) // patch_life
    return int(n)


# ---------------------------------------------------------------- 셈
class Tally:
    """이름표별 셈. world.step() 바로 뒤에 update를 부른다(끼니 신호는 그 스텝의 진짜 끼니만 남아 있다)."""

    def __init__(self, steps: int):
        self.total = int(steps)
        self.steps = 0
        self.astep, self.meal, self.births = (np.zeros(N_G, dtype=np.int64) for _ in range(3))
        self.thrust, self.speed = np.zeros(N_G), np.zeros(N_G)
        self.astep_h, self.meal_h = np.zeros((2, N_G), dtype=np.int64), np.zeros((2, N_G), dtype=np.int64)
        self.p_alive = self.p_ids = None

    def remember(self, alive, ids) -> None:
        self.p_alive, self.p_ids = np.asarray(alive, bool).copy(), np.asarray(ids).copy()

    def update(self, alive, ids, tag, ate, thrust, speed) -> None:
        alive, ids, tag = np.asarray(alive, bool), np.asarray(ids), np.asarray(tag)
        new = alive & ~(self.p_alive & (ids == self.p_ids))
        ate = alive & (np.asarray(ate) > 0.0)
        h = 0 if 2 * self.steps < self.total else 1
        for g in range(N_G):
            m = alive & (tag == g)
            n_m, n_e = int(m.sum()), int((m & ate).sum())
            self.astep[g] += n_m
            self.meal[g] += n_e
            self.astep_h[h, g] += n_m
            self.meal_h[h, g] += n_e
            self.births[g] += int((new & (tag == g)).sum())
            self.thrust[g] += float(np.asarray(thrust)[m].sum())
            self.speed[g] += float(np.asarray(speed)[m].sum())
        self.steps += 1
        self.remember(alive, ids)

    def lists(self) -> dict:
        return {key: getattr(self, key).tolist() for key in ("astep", "meal", "births", "thrust", "speed", "astep_h", "meal_h")}


def _ratio(a, b):
    return float(a) / float(b) if b else None


def rep_values(t: dict) -> dict:
    """셈(이름표별 목록) → 끼니율 · D · 서술값."""
    a, m, b = (np.asarray(t[key], dtype=float) for key in ("astep", "meal", "births"))
    th, sp = np.asarray(t["thrust"], dtype=float), np.asarray(t["speed"], dtype=float)
    ah, mh = np.asarray(t["astep_h"], dtype=float), np.asarray(t["meal_h"], dtype=float)

    def gap(num):
        k_, t_ = _ratio(num[KEEP], a[KEEP]), _ratio(num[TREAT], a[TREAT])
        return None if k_ is None or t_ is None or k_ <= 0 else t_ / k_ - 1.0

    def diff(num):
        k_, t_ = _ratio(num[KEEP], a[KEEP]), _ratio(num[TREAT], a[TREAT])
        return None if k_ is None or t_ is None else t_ - k_

    r_h = [_ratio(mh[q].sum(), ah[q].sum()) for q in (0, 1)]
    half = None if r_h[0] is None or r_h[1] is None or r_h[0] <= 0 else r_h[1] / r_h[0]
    return {"rate": [_ratio(m[g], a[g]) for g in range(N_G)], "rate_all": _ratio(m.sum(), a.sum()), "D": gap(m),
            "D_birth": gap(b), "d_thrust": diff(th), "d_speed": diff(sp), "half_ratio": half}


# ---------------------------------------------------------------- 판 하나
def run_rep(path: Path, rep: int, world: str, arm: str, seed: int = 9700, burn: int = 2000, steps: int = 8000,
            r0_win: int = 1000, log=None) -> dict:
    from kkumteul import checkpoint as ckpt
    from kkumteul.config import ACT_THRUST

    spec = arm_spec(arm)
    over = world_overrides(world)
    tamper = TAMPER.get(world)
    if not 0 < r0_win <= burn:
        raise ValueError(f"바탕 끼니율 창({r0_win})은 예열({burn}) 안에 있어야 한다")
    w, _ = ckpt.load(path, ckpt.read_config(path).with_overrides([f"seed={seed + rep}"] + over))
    s = w.s
    if w.cfg.norm_enabled or w.cfg.teach_enabled:
        raise ValueError("규범 · 가르침이 켜진 세계는 태그가 장치에 닿는다 — 이 도구로 재지 않는다")
    if int(np.abs(s.tag[s.alive]).max(initial=0)) != 0:
        raise ValueError("체크포인트에 이미 태그가 붙어 있다")
    start = int(w.step_no)
    t0 = time.time()
    label = f"{world} · {arm}"
    n0 = m0 = 0
    for i in range(burn):
        tamper_world(s, tamper)
        w.step()
        if i >= burn - r0_win:
            n0 += int(s.alive.sum())
            m0 += int((s.alive & (s.ate > 0.0)).sum())
        if log is not None and (i + 1) % 1000 == 0:
            print(f"  {label}: 예열 {i + 1}/{burn} · 개체 {int(s.alive.sum())} · {time.time() - t0:.0f}s", file=log, flush=True)
    r0 = _ratio(m0, n0)
    burn_hash = w.state_hash()
    s.tag[:] = split_half(np.random.default_rng(seed + rep), s.alive)
    treated = np.sort(s.ids[s.alive & (s.tag == TREAT)]).astype(np.int64)
    q_abs = None if spec["kind"] != "fake" or r0 is None else spec["ratio"] * r0
    rng = np.random.default_rng([seed + rep, 2])
    tally = Tally(steps)
    tally.remember(s.alive, s.ids)
    pop0 = [int((s.alive & (s.tag == g)).sum()) for g in range(N_G)]
    fakes = fake_den = 0
    for i in range(steps):
        if spec["kind"] == "fake":
            fake_den += int((s.alive & (s.tag == TREAT)).sum())
        fakes += treat(s.ate, s.alive, s.tag, spec["kind"], q_abs or 0.0, rng)
        tamper_world(s, tamper)
        w.step()
        tally.update(s.alive, s.ids, s.tag, s.ate, s.act[:, ACT_THRUST], np.hypot(s.vx, s.vy))
        if log is not None and (i + 1) % 1000 == 0:
            print(f"  {label}: {i + 1}/{steps} · 개체 {int(s.alive.sum())} · {time.time() - t0:.0f}s", file=log, flush=True)
    w.check_sane()
    bal = w.energy_balance()
    den = bal["spawn"] + bal["inject"]
    out = {"world": world, "arm": arm, "tamper": tamper, "rep": rep, "seed": seed + rep, "ckpt": Path(path).name,
           "start_step": start,
           "burn": burn, "steps": tally.steps, "r0_win": r0_win, "r0": r0, "q_abs": q_abs, "fakes": int(fakes),
           "fake_rate": _ratio(fakes, fake_den) if spec["kind"] == "fake" else None,
           "pop0": pop0, "pop1": [int((s.alive & (s.tag == g)).sum()) for g in range(N_G)],
           "burn_hash": burn_hash, "treated_hash": hashlib.sha1(treated.tobytes()).hexdigest()[:16],
           "config": {key: float(getattr(w.cfg, key)) for key in KNOBS},
           "patch_moves": patch_moves(start + burn, steps, w.cfg.n_patches, w.cfg.patch_life)}
    out.update(tally.lists())
    out.update(rep_values(out))
    out["ledger_rel"] = abs(bal["residual"]) / den if den > 0 else 0.0
    out["state_hash"] = w.state_hash()
    out["t_s"] = time.time() - t0
    return out


# ---------------------------------------------------------------- 판정
def _msd(v, split: bool = True) -> dict:
    """phase_sync.msd(평균 ± 표본 sd · |평균| > 2 sd) + 서술값 t = 평균 ÷ (sd ÷ √n)."""
    out = ps.msd(v, split=split)
    if out.get("n", 0) > 1 and out["sd"] > 0:
        out["t"] = out["mean"] / (out["sd"] / math.sqrt(out["n"]))
    return out


def _paired(reps: list, base: list, key: str = "D") -> list:
    """같은 판 번호끼리 reps − base(어느 쪽이든 값이 없으면 그 판은 뺀다)."""
    b = {r["rep"]: r.get(key) for r in base}
    return [r[key] - b[r["rep"]] for r in sorted(reps, key=lambda r: r["rep"])
            if r.get(key) is not None and b.get(r["rep"]) is not None]


def _complete(arms: dict, names, n: int) -> bool:
    ref = None
    for name in names:
        got = sorted(r["rep"] for r in arms.get(name, []))
        if len(got) != n or len(set(got)) != n or (ref is not None and got != ref):
            return False
        ref = got
    return True


def _side(reps: list, base: list) -> dict:
    return {key: _msd(_paired(reps, base, key), split=False) for key in ("D_birth", "d_thrust", "d_speed")}


def _wrong_world(w: str, r: dict) -> bool:
    """판이 그 세계의 꼴로 돌았는가 — 세계 손대기 이름과(옛 json에는 칸이 없다 = 없음) 세계 설정 값(`config` 칸이 있을 때)."""
    if r.get("tamper") != TAMPER.get(w):
        return True
    cfg = r.get("config")
    if cfg is None:
        return False
    return any(key not in cfg or float(cfg[key]) != float(val) for key, val in (o.split("=") for o in WORLDS[w]))


def verdict(tree: dict, n: int = 6, worlds=WORLD_ORDER) -> dict:
    """{세계: {팔: [판]}} → 적어 둔 차례대로의 판정. 앞에서 닫히면 뒤의 값은 안 싣는다.
    worlds = 묻는 세계 묶음(덜 바꾼 차례 · 기본은 첫 관문의 여섯). 서는 세계가 없을 때 닫는 낱말은 묶음마다 다르다(CLOSE)."""
    worlds = tuple(worlds)
    for w in worlds:
        world_overrides(w)
    out = {"tool": None, "first": None, "second": None, "word": None, "w_star": None, "q_star": {}, "worlds": {},
           "values": {}, "notes": []}
    if any(not _complete(tree.get(w, {}), FIRST, n) for w in worlds):
        out["word"] = "미완"
        return out

    # 도구 확인: 장부 · 같은 판의 팔 맞춤(예열 · 처치 개체 · 바탕 끼니율) · 판이 그 세계의 꼴로 돌았는가
    every = [r for w in worlds for reps in tree[w].values() for r in reps]
    tool = {"ledger_rel_max": max(r["ledger_rel"] for r in every), "mismatch": [], "wrong_world": [], "lab_D": {}}
    for w in worlds:
        seen: dict = {}
        for reps in tree[w].values():
            for r in reps:
                seen.setdefault(r["rep"], set()).add((r["burn_hash"], r["treated_hash"], r["r0"]))
                if _wrong_world(w, r):
                    tool["wrong_world"].append(f"{w} · {r.get('arm')} 판 {r['rep']}")
        tool["mismatch"] += [f"{w} 판 {rep}" for rep, keys in sorted(seen.items()) if len(keys) != 1]
    broken = []
    if tool["ledger_rel_max"] > LEDGER_MAX:
        broken.append(f"장부 상대 잔차 {tool['ledger_rel_max']:.1e}")
    if tool["mismatch"]:
        broken.append("같은 판의 팔들이 예열이나 처치 개체가 다르다(" + ", ".join(tool["mismatch"]) + ")")
    if tool["wrong_world"]:
        broken.append("세계의 손대기나 설정이 안 걸린 판이 있다(" + ", ".join(tool["wrong_world"]) + ")")
    world_desc = {}
    for w in worlds:
        lab = tree[w]["lab"]
        ends = [sum(r["pop1"]) for r in lab]
        world_desc[w] = {"r0": _msd([r["r0"] for r in lab], split=False), "pop0": float(np.mean([sum(r["pop0"]) for r in lab])),
                         "pop1": float(np.mean(ends)), "pop1_min": int(min(ends)),
                         "half_ratio": _msd([r["half_ratio"] for r in lab], split=False),
                         "patch_moves": sorted({r.get("patch_moves") for r in lab}, key=str)}
        if world_desc[w]["pop1"] < POP_MIN:
            out["worlds"][w] = "무리가 못 버팀"
            continue
        d_lab = _msd([r["D"] for r in lab])
        if d_lab["n"] != n:                          # D가 안 나오는 판(한쪽이 0)이 있는 세계는 뺀다
            out["worlds"][w] = "값 없음"
            continue
        tool["lab_D"][w] = d_lab
        if d_lab.get("split"):
            broken.append(f"{w}의 이름표뿐인 팔에서 끼니율이 갈린다")
    out["values"]["tool"] = tool
    if broken:
        out["tool"] = out["word"] = "도구 깨짐 — " + " · ".join(broken)
        return out
    out["tool"] = "섬"

    # 첫 줄: 버리는 손해
    first = {}
    for w in worlds:
        first[w] = dict(world_desc[w])
        if w in out["worlds"]:
            continue
        half = world_desc[w]["half_ratio"].get("mean")
        if half is None or not HALF_RANGE[0] <= half <= HALF_RANGE[1]:
            out["worlds"][w] = "아직 안 섬"
            continue
        d = _msd(_paired(tree[w]["mute"], tree[w]["lab"]))
        if d["n"] != n:
            out["worlds"][w] = "값 없음"
            continue
        first[w]["d_mute"] = d
        first[w]["side"] = _side(tree[w]["mute"], tree[w]["lab"])
        stands = d["mean"] <= MUTE_MIN and d["split"]
        out["worlds"][w] = "값이 선다" if stands else "안 섬"
        if stands and out["w_star"] is None:
            out["w_star"] = w
        if d["mean"] > 0 and d["split"]:
            out["notes"].append(f"{w}: 끼니 신호를 지우면 처치 쪽이 더 먹는다 — 버릴수록 이득인 반사(전제를 고친다)")
    out["values"]["first"] = first
    if out["w_star"] is None:
        # 첫 관문의 낱말은 그대로. 다른 묶음은 세계가 다 빠졌으면 "잴 수 없었다"(접는다와 다른 낱말)
        gone = worlds != WORLD_ORDER and all(out["worlds"][w] in DROPPED for w in worlds)
        out["first"] = out["word"] = "잴 수 없었다" if gone else CLOSE.get(worlds, "안 섬")
        return out
    out["first"] = "값이 선다"
    ws = out["w_star"]

    # 둘째 줄: 속는 손해(W*와 W0 — W0이 묶음에 없으면 W*만)
    pair = [ws] + (["W0"] if ws != "W0" and out["worlds"].get("W0") in ("값이 선다", "안 섬") else [])
    if ws != "W0" and "W0" in worlds and "W0" not in pair:
        out["notes"].append(f"W0은 '{out['worlds']['W0']}'이라 둘째 줄에서 뺀다")
    if any(not _complete(tree[w], ("lab",) + FAKES, n) for w in pair):
        out["word"] = f"값이 선다({ws}) — 둘째 줄 미완"
        return out
    second = {}
    for w in pair:
        c_m = -first[w]["d_mute"]["mean"]
        second[w] = {"c_m": c_m}
        costs = []
        for arm in FAKES:
            reps = tree[w][arm]
            d = _msd(_paired(reps, tree[w]["lab"]))
            second[w][arm] = {"d_fake": d, "fake_rate": _msd([r["fake_rate"] for r in reps], split=False),
                              "side": _side(reps, tree[w]["lab"])}
            costs.append(-d["mean"] if d.get("n") == n else None)
        if any(c is None for c in costs):
            out["word"] = f"값이 선다({ws}) — 둘째 줄 미완"
            return out
        over = [float(q) for q, c in zip(FAKE_RATIOS, costs) if c > c_m]
        out["q_star"][w] = over[0] if over else None
        second[w]["monotone"] = bool(all(b >= a for a, b in zip(costs, costs[1:])))
        second[w]["inside"] = bool(over and any(c < c_m for c in costs))
    out["values"]["second"] = second
    trap = any(second[ws][arm]["d_fake"]["mean"] <= FAKE_MIN and second[ws][arm]["d_fake"]["split"] for arm in FAKES)
    out["notes"].append("q*는 경계의 위쪽 어림이다 — mute는 끼니 신호의 모든 쓰임을 끈다(진화가 버리는 것은 그 일부일 수 있다)")
    if not trap:
        out["second"] = out["word"] = "덫이 얕다"
        return out
    out["second"] = "덫도 선다"
    if not second[ws]["inside"]:
        out["word"] = "경계가 사다리 밖"
        return out
    out["word"] = f"덫도 선다 — 진화 갈래를 연다(W* = {ws} · q* = {out['q_star'][ws]:g}배)"
    return out


# ---------------------------------------------------------------- 명령줄
def _fmt(v) -> str:
    if not isinstance(v, dict) or v.get("mean") is None:
        return "—"
    s_ = f"{v['mean']:+.4f} ± {v.get('sd', 0.0):.4f}"
    if "split" in v:
        s_ += f"({'가름' if v['split'] else '못 가름'}, {v['pos']}/{v['n']} 양)"
    if "t" in v:
        s_ += f" t {v['t']:+.1f}"
    return s_


def _show(label: str, x, out) -> None:
    if isinstance(x, dict) and ("mean" in x or set(x) == {"n"}):
        print(f"  {label}: {_fmt(x)}", file=out)
    elif isinstance(x, dict):
        for key, val in x.items():
            _show(f"{label}.{key}", val, out)
    else:
        print(f"  {label}: {x}", file=out)


def _load(files) -> dict:
    tree: dict = {}
    for path in files:
        d = json.loads(Path(path).read_text())
        tree.setdefault(d["world"], {}).setdefault(d["arm"], []).extend(d["reps"])
    return tree


def cmd_run(a) -> int:
    worlds, arms = [x for x in a.worlds.split(",") if x], [x for x in a.arms.split(",") if x]
    for w in worlds:
        world_overrides(w)
    for arm in arms:
        arm_spec(arm)
    for w in worlds:
        (a.json_dir / w).mkdir(parents=True, exist_ok=True)
        for arm in arms:
            reps = []
            for rep in range(a.rep0, a.rep0 + a.reps):
                r = run_rep(a.ckpt, rep, w, arm, a.seed, a.burn, a.steps, a.r0_win, log=sys.stderr)
                reps.append(r)
                print(f"[{w} · {arm}] 판 {rep}: 개체 {sum(r['pop0'])} → {sum(r['pop1'])} · r0 {r['r0']:.5f}"
                      + ("" if a.blind else f" · D {r['D']}") + f" · {r['t_s']:.0f}s", file=sys.stderr, flush=True)
                out = {"world": w, "arm": arm, "args": {k_: (str(v) if isinstance(v, Path) else v)
                                                        for k_, v in vars(a).items() if k_ != "fn"}, "reps": reps}
                (a.json_dir / w / f"{arm}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    return 0


def cmd_judge(a) -> int:
    vd = verdict(_load(a.files), a.n, [x for x in a.worlds.split(",") if x] if a.worlds else WORLD_ORDER)
    for stage in ("tool", "first", "second"):
        if stage in vd["values"]:
            print(f"[{stage}]")
            _show(stage, vd["values"][stage], sys.stdout)
    for key in ("tool", "worlds", "first", "w_star", "second", "q_star", "word"):
        print(f"{key}: {vd[key]}")
    for note in vd["notes"]:
        print(f"덧: {note}")
    if a.json:
        a.json.write_text(json.dumps({"verdict": vd}, indent=1, ensure_ascii=False, default=float))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("ckpt", type=Path)
    r.add_argument("--worlds", default=",".join(WORLD_ORDER))
    r.add_argument("--arms", default=",".join(FIRST))
    r.add_argument("--json-dir", type=Path, required=True)
    r.add_argument("--reps", type=int, default=6)
    r.add_argument("--rep0", type=int, default=0)
    r.add_argument("--seed", type=int, default=9700)
    r.add_argument("--burn", type=int, default=2000)
    r.add_argument("--steps", type=int, default=8000)
    r.add_argument("--r0-win", type=int, default=1000)
    r.add_argument("--blind", action="store_true", help="진행 줄에 끼니율 차를 안 찍는다")
    r.set_defaults(fn=cmd_run)
    j = sub.add_parser("judge", help="관문의 판정 — 적어 둔 차례대로")
    j.add_argument("files", type=Path, nargs="+")
    j.add_argument("--n", type=int, default=6)
    j.add_argument("--worlds", help="묻는 세계 묶음(덜 바꾼 차례 · 기본은 첫 관문의 여섯) — 둘째 관문은 W6,W6d")
    j.add_argument("--json", type=Path)
    j.set_defaults(fn=cmd_judge)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
