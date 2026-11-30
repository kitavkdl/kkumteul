"""침입 시험(P19): 박자만 반 칸 민 손 계통을 소수로 심으면 그 몫이 주는가.
기준 · 예측은 develop 기록(`sessions/develop/kkumteul-communication.md`의 "P19 침입 시험" 절 — 돌리기 전에 적었다).

    PYTHONPATH=. python wayfinder/stage2-4/sync_invade.py run <시작 상태.npz …> --arms lab-s10 --set sync_bite=<세기>
            --rep0 20 --blind --json-dir <사다리>/<세기>                  세기 사다리(이름표뿐인 팔만 · 가림)
    … select <사다리>/*/lab-s10.json [--json <고름.json>]                 조건 두 값과 도구 확인 값만 읽어 세기를 고른다
    … run <시작 상태 여섯> --arms <팔들> --set sync_bite=<고른 세기> --rep0 20 --blind --json-dir <폴더>
    … judge <폴더>/*.json [--json <판정.json>] [--base-reason "<근거>"]    적어 둔 차례대로, 앞이 깨지면 뒤는 안 찍는다

손 계통 — A = 시계(박자 0) · B = 반 칸 민 시계(박자 1). 산 개체 모두가 A나 B이고 자손이 물려받는다.
팔 이름 `<박자>-<심기><소수 몫 %>[-<소수 쪽>]`
    lab-…   이름표뿐: B도 박자 0(세계는 한 박자 — 떠돌기와 도구를 본다). 소수 쪽은 B
    inv-…   박자: B는 박자 1. 끝의 -b · -a가 소수 쪽(같은 개체를 소수로 삼고 이름표만 맞바꾼 거울 짝). 반반(s50)은 끝 글자 없음
    off-…   맞춤 값을 끈 박자 팔(sync_bite 0 — 박자 어긋남이 한 입 말고 다른 길로 몫을 움직이는가)
    심기 s = 흩어(산 개체에서 무작위) · c = 덩어리(도구 난수로 고른 사냥감 하나에 가까운 차례 — 감긴 거리)
심는 난수는 seed + 판 번호 하나로 정한다(거울 짝 · 같은 심기의 팔들은 같은 개체를 고른다).

읽는 값(판마다)
    m          끝 무리에서 소수 쪽의 몫 − 심을 때의 몫(몫 그대로 — 이름표가 중립이면 떠돌기만으로는 기대값 0).
               "심을 때"는 예열 앞이다(예열 200스텝의 변화도 m에 든다 — 손 규칙은 예열에도 돈다)
    share_mid  센 스텝 mid(기본 4,000 — 한 해)에서 소수 쪽의 몫(자취에 그 줄이 없으면 None)
    trace      [센 스텝, A 수, B 수] — trace_every 스텝마다
    그 밖      sync_gate의 판 값 그대로(한 입 · 끼니 · 박자 일치 · 출생 · 사망 · 사냥감 · 장부 …)

판정(verdict) — 차례: 바탕 → 세기 확인 → 맞춤 값을 끈 팔 → 이름표뿐인 팔 → 반반 → 주 판정(흩어 · f 0.10) → 몫 사다리 · 덩어리(서술).
주 값 M = (m_소수가 B + m_소수가 A) ÷ 2(같은 판) · 치우침 b = (m_소수가 B − m_소수가 A) ÷ 2. "가름"은 |평균| > 2 sd(판 간 표본 sd).
앞에서 닫히면 뒤의 값은 판정에도 출력에도 json에도 안 싣는다.

한계: 맞춤 값은 보상 꼴이 정한 것이다 — 재는 것은 그것이 번식 몫까지 닿는가뿐 · 손 계통(배우지 않고 물려받는다) ·
한 실행의 두 해 간격 토막 여섯 · 몫 값은 바닥(−f)이 있다.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase_sync as ps  # noqa: E402
import sync_gate as sg  # noqa: E402

A, B = sg.A, sg.B
LAB = ("lab-s05", "lab-s10", "lab-s25", "lab-s50", "lab-c10", "lab-c25")
INV = ("inv-s05-b", "inv-s05-a", "inv-s10-b", "inv-s10-a", "inv-s25-b", "inv-s25-a", "inv-s50",
       "inv-c10-b", "inv-c10-a", "inv-c25-b", "inv-c25-a")
OFF = ("off-s10-b", "off-s10-a")
ARMS = LAB + INV + OFF
HAND = {"label": dict(a="clock", b="clock", shape="lin", ear="own"),
        "shift": dict(a="clock", b="shift", shape="lin", ear="own")}
PLANTS = {"s": "scatter", "c": "clump"}
# 임시 결정 — develop 기록 "P19 침입 시험" 절
LADDER = (0.0375, 0.0265, 0.01875)                 # 세기 사다리(이름표뿐 · 흩어 0.10 팔로 고른다)
SELECT_ARM = "lab-s10"
F_MAIN, REL, B_MIN = 0.10, 0.30, 0.03              # 주 판정의 소수 몫 · 문턱(몫의 30%) · 치우침의 바닥
LEDGER_MAX, M_ONE, M_ZERO = 1e-6, 0.999, 0.001
MID = 4000                                         # 한 해 시점(서술)
EPS = 1e-12


# ---------------------------------------------------------------- 팔 이름과 심기
def arm_spec(name: str) -> dict:
    """팔 이름 → {beat, plant, f, minor, off}. 기준 절에 적은 열아홉 팔만 받는다."""
    m = re.fullmatch(r"(lab|inv|off)-([sc])(\d\d)(?:-([ab]))?", str(name))
    if name not in ARMS or m is None:
        raise ValueError(f"모르는 팔: {name} (있는 것: {', '.join(ARMS)})")
    return {"beat": "label" if m.group(1) == "lab" else "shift", "plant": PLANTS[m.group(2)],
            "f": int(m.group(3)) / 100.0, "minor": A if m.group(4) == "a" else B, "off": m.group(1) == "off"}


def plant(rng, alive, f: float, mode: str, minor: int = B, x=None, y=None, prey_xy=None, w=None, h=None) -> np.ndarray:
    """산 개체 모두에 이름표를 붙인다: 소수 쪽 round(f × 산 수)마리는 minor, 나머지는 다른 쪽. 죽은 칸은 0.
    scatter = 무작위 · clump = 난수로 고른 사냥감 하나에 감긴 거리로 가까운 차례(같으면 칸 번호 차례)."""
    alive = np.asarray(alive, bool)
    idx = np.flatnonzero(alive)
    n_minor = int(round(float(f) * len(idx)))
    if mode == "scatter":
        order = rng.permutation(idx)
    elif mode == "clump":
        prey_xy = np.asarray(prey_xy, dtype=float).reshape(-1, 2) if prey_xy is not None else np.zeros((0, 2))
        if len(prey_xy) == 0 or x is None or y is None:
            raise ValueError("덩어리 심기에는 산 사냥감과 개체 자리가 있어야 한다")
        px, py = prey_xy[int(rng.integers(len(prey_xy)))]
        dx, dy = np.abs(np.asarray(x, float)[idx] - px), np.abs(np.asarray(y, float)[idx] - py)
        dx, dy = np.minimum(dx, w - dx), np.minimum(dy, h - dy)
        order = idx[np.argsort(dx * dx + dy * dy, kind="stable")]
    else:
        raise ValueError(f"모르는 심기: {mode}")
    tag = np.zeros(alive.shape[0], dtype=np.int32)
    tag[order[:n_minor]] = minor
    tag[order[n_minor:]] = A if minor == B else B
    return tag


def _share(row_a, row_b, minor: int):
    tot = row_a + row_b
    return (row_b if minor == B else row_a) / tot if tot > 0 else None


def run_rep(path: Path, rep: int, arm: str, seed: int = 9600, burn: int = 200, steps: int = 8000, log=None,
            extra=(), trace_every: int = 500, mid: int = MID) -> dict:
    from kkumteul import animals as an
    from kkumteul import checkpoint as ckpt

    spec = arm_spec(arm)
    extra = sg.check_extra(extra)
    if spec["off"]:
        extra = [e for e in extra if e.partition("=")[0].strip() != "sync_bite"] + ["sync_bite=0.0"]
    over = ["sync_prey_enabled=true", "sync_shape=lin", "sig_hand_enabled=true"] + extra
    world, _ = ckpt.load(path, ckpt.read_config(path).with_overrides(over))
    s = world.s
    if world.cfg.norm_enabled or world.cfg.teach_enabled:
        raise ValueError("규범 · 가르침이 켜진 세계는 태그가 장치에 닿는다 — 이 도구로 재지 않는다")
    if int(np.abs(s.tag[s.alive]).max(initial=0)) != 0:
        raise ValueError("체크포인트에 이미 태그가 붙어 있다")
    start = int(world.step_no)
    prey = s.an_alive & (s.an_kind == an.ANIMAL_PREY)
    s.tag[:] = plant(np.random.default_rng(seed + rep), s.alive, spec["f"], spec["plant"], spec["minor"], s.x, s.y,
                     np.stack([s.an_x[prey], s.an_y[prey]], axis=1), float(world.cfg.world_w), float(world.cfg.world_h))
    out = sg.run_world(world, arm, seed + rep, burn, steps, log, spec=HAND[spec["beat"]], trace_every=trace_every)
    minor = spec["minor"]
    share0 = _share(out["pop0"][A], out["pop0"][B], minor)
    share_end = _share(out["pop1"][A], out["pop1"][B], minor)
    at_mid = [row for row in out.get("trace", []) if row[0] == mid]
    out.update({"rep": rep, "seed": seed + rep, "ckpt": Path(path).name, "start_step": start, "f": spec["f"],
                "plant": spec["plant"], "beat": spec["beat"], "minor": minor, "off": spec["off"], "share0": share0,
                "share_end": share_end, "m": None if share0 is None or share_end is None else share_end - share0,
                "share_mid": _share(at_mid[0][1], at_mid[0][2], minor) if at_mid else None})
    return out


# ---------------------------------------------------------------- 세기 고르기와 판정
def select(reps: list, n: int = 6) -> dict:
    """이름표뿐 · 흩어 0.10 팔의 사다리 → 조건 둘을 맞추는 가장 큰 세기(몫의 변화는 읽지도 내지도 않는다)."""
    return sg.select(reps, n, arm=SELECT_ARM, ladder=LADDER)


def _by_rep(reps: list, key: str = "m") -> dict:
    return {r["rep"]: r.get(key) for r in reps}


def _mirror(by_arm: dict, stem: str, key: str = "m") -> dict:
    """거울 짝(<stem>-b · <stem>-a)을 판 번호로 짝지어 M = (m_b + m_a) ÷ 2 · b = (m_b − m_a) ÷ 2."""
    mb, ma = _by_rep(by_arm[stem + "-b"], key), _by_rep(by_arm[stem + "-a"], key)
    reps = sorted(mb)
    ok = [r for r in reps if mb[r] is not None and ma.get(r) is not None]
    return {"M": ps.msd([(mb[r] + ma[r]) / 2.0 for r in ok], True), "b": ps.msd([(mb[r] - ma[r]) / 2.0 for r in ok], True),
            "m_b": ps.msd([mb[r] for r in ok], True), "m_a": ps.msd([ma[r] for r in ok], True),
            "per_rep": {r: (mb[r] + ma[r]) / 2.0 for r in ok}}


def _logit_change(r: dict):
    """소수 쪽 몫의 로짓 변화(수에 0.5를 더해 0을 피한다)."""
    mi = r["minor"]
    n0, n1 = r["pop0"][A] + r["pop0"][B], r["pop1"][A] + r["pop1"][B]
    lg = lambda k_, n_: math.log((k_ + 0.5) / (n_ - k_ + 0.5))   # noqa: E731
    return lg(r["pop1"][mi], n1) - lg(r["pop0"][mi], n0)


def _extinct(reps: list) -> list:
    """소수 쪽이 0이 된 판마다 자취에서 처음 0이 된 센 스텝."""
    out = []
    for r in reps:
        col = B if r["minor"] == B else A
        hit = [row[0] for row in r.get("trace", []) if row[col] == 0]
        if hit:
            out.append(hit[0])
    return out


def _side(r: dict, key: str, minor: bool):
    v = r.get(key)
    if not isinstance(v, list):
        return None
    return v[r["minor"]] if minor else v[A if r["minor"] == B else B]


def _describe(by_arm: dict, stem: str) -> dict:
    """거울 짝의 서술값: 한 해 시점 M · 로짓 변화 · 소수 쪽과 다수 쪽의 출생 · 사망 · 곁에 머문 몫 · 한 입 차."""
    both = by_arm[stem + "-b"] + by_arm[stem + "-a"]
    mid = {arm: [None if r.get("share_mid") is None else r["share_mid"] - r["share0"] for r in by_arm[arm]]
           for arm in (stem + "-b", stem + "-a")}
    out = {"M_year1": ps.msd([None if x is None or y is None else (x + y) / 2.0
                              for x, y in zip(mid[stem + "-b"], mid[stem + "-a"])], True),
           "logit_change": ps.msd([_logit_change(r) for r in both]),
           "d_minor": ps.msd([None if r.get("d") is None else (r["d"] if r["minor"] == A else -r["d"]) for r in both], True)}
    # 섭취율 D는 A ÷ B − 1로 적혀 있다 — 소수 쪽 ÷ 다수 쪽 − 1로 돌려 읽는다
    out["D_minor"] = ps.msd([None if r.get("D") is None else (r["D"] if r["minor"] == A else 1.0 / (1.0 + r["D"]) - 1.0)
                             for r in both], True)
    for key in ("birth_rate", "death_rate", "near_share"):
        out[key] = {"minor": ps.msd([_side(r, key, True) for r in both]), "major": ps.msd([_side(r, key, False) for r in both])}
    ext = _extinct(both)
    out["extinct"], out["extinct_steps"] = len(ext), ext
    return out


def verdict(by_arm: dict, base_reason: str | None = None, n: int = 6) -> dict:
    """팔별 판 목록 → 침입 시험의 판정. 앞에서 닫히면 뒤의 칸은 None이고 values에도 그 단계의 값이 없다(읽지 않는다)."""
    out = {"word": None, "sync_bite": None, "base": None, "strength": None, "off": None, "labels": None, "half": None,
           "main": None, "ladder": None, "clump": None, "notes": [], "values": {}}
    # ---- 미완
    bad = [f"{arm} 팔 없음" for arm in ARMS if arm not in by_arm]
    have = {arm: by_arm[arm] for arm in ARMS if arm in by_arm}
    rep_sets = {arm: sorted(r.get("rep") for r in reps) for arm, reps in have.items()}
    for arm, ids in rep_sets.items():
        if len(ids) != n or len(set(ids)) != n:
            bad.append(f"{arm}: 판 {len(ids)}개(있어야 할 수 {n})")
    if len({tuple(ids) for ids in rep_sets.values()}) > 1:
        bad.append("팔마다 판 번호가 다르다")
    bites = {float(r.get("sync_bite")) for arm in LAB + INV if arm in have for r in have[arm] if r.get("sync_bite") is not None}
    if len(bites) != 1 or any(r.get("sync_bite") is None for arm in LAB + INV if arm in have for r in have[arm]):
        bad.append("세기가 섞였거나 안 적혔다")
    if any(float(r.get("sync_bite") or 0.0) != 0.0 for arm in OFF if arm in have for r in have[arm]):
        bad.append("맞춤 값을 끈 팔의 세기가 0이 아니다")
    if bad:
        out["word"] = "미완 — " + " · ".join(bad)
        return out
    out["sync_bite"] = bites.pop()
    # ---- 바탕
    off_base = []
    every = [(arm, r) for arm in ARMS for r in have[arm]]
    led = max(float(r.get("ledger_rel") or 0.0) for _, r in every)
    killed = sum(int(r.get("prey_killed") or 0) for _, r in every)
    prey_low = min(float(r["prey_n_mean"]) - float(r["n_prey"]) for _, r in every)
    same = [r[k_] for _, r in every for k_ in ("M_A", "M_B") if r.get(k_) is not None]
    cross_inv = [r["M_AB"] for arm, r in every if arm not in LAB and r.get("M_AB") is not None]
    cross_lab = [r["M_AB"] for arm, r in every if arm in LAB and r.get("M_AB") is not None]
    if led > LEDGER_MAX:
        off_base.append(f"장부 상대 잔차 {led:.2e}")
    if killed:
        off_base.append(f"사냥으로 죽은 사냥감 {killed}")
    if prey_low < -sg.PREY_MEAN_SLACK - EPS:
        off_base.append(f"사냥감 수 평균이 {prey_low:+.3f}")
    if same and min(same) < M_ONE:
        off_base.append(f"같은 이름표끼리 박자 일치 {min(same):.3f}")
    if cross_inv and max(cross_inv) > M_ZERO:
        off_base.append(f"박자 팔에서 A와 B의 박자 일치 {max(cross_inv):.3f}")
    if cross_lab and min(cross_lab) < M_ONE:
        off_base.append(f"이름표뿐인 팔에서 A와 B의 박자 일치 {min(cross_lab):.3f}")
    out["values"]["base"] = {"ledger_rel_max": led, "prey_killed": killed, "prey_n_mean_low": prey_low,
                             "M_same_min": min(same) if same else None, "M_AB_inv_max": max(cross_inv) if cross_inv else None,
                             "M_AB_lab_min": min(cross_lab) if cross_lab else None}
    if off_base:
        out["base"] = "벗어남 — " + " · ".join(off_base)
        if not base_reason:
            out["word"] = "바탕 벗어남"
            return out
        out["notes"].append(f"바탕이 벗어났으나 이어 읽는다 — 근거: {base_reason}")
    else:
        out["base"] = "맞음"
    # ---- 세기 확인(맞춤 값을 끈 팔은 뺀다)
    cut = {arm: ps.msd([r.get("body_cut_step_share") for r in have[arm]]) for arm in LAB + INV}
    worst = max(cut, key=lambda a_: cut[a_].get("mean", 0.0))
    out["values"]["strength"] = {"body_cut_step_share_max": cut[worst], "arm": worst,
                                 "bite_share": {arm: ps.msd([r.get("bite_share") for r in have[arm]])
                                                for arm in ("lab-s10", "inv-s10-b", "inv-s50")}}
    inv_worst = max((cut[arm].get("mean", 0.0) for arm in INV), default=0.0)
    if inv_worst > sg.CUT_BREAK + EPS:
        out["strength"] = f"깨짐 — 박자 팔의 몸이 모자란 스텝 {inv_worst:.3f}"
        out["word"] = "세기 깨짐"
        return out
    out["strength"] = "맞음"
    if inv_worst > sg.CUT_MAX + EPS:
        out["notes"].append(f"박자 팔의 몸이 모자란 스텝 {inv_worst:.3f} — 0.05는 넘고 0.10 아래")
    # ---- 맞춤 값을 끈 박자 팔
    off = _mirror(have, "off-s10")
    out["values"]["off"] = {k_: off[k_] for k_ in ("M", "b", "m_b", "m_a")}
    if off["M"].get("split"):
        out["off"] = f"갈림 — 맞춤 값이 0인데 소수 몫이 {off['M']['mean']:+.3f}"
        out["word"] = "박자 어긋남의 다른 몫"
        return out
    out["off"] = "안 갈림"
    # ---- 이름표뿐인 팔
    lab = {arm: ps.msd([r.get("m") for r in have[arm]], True) for arm in LAB}
    out["values"]["labels"] = lab
    moved = [arm for arm in LAB if lab[arm].get("split")]
    if moved:
        out["labels"] = "갈림 — " + " · ".join(moved)
        out["word"] = "도구 깨짐 — 이름표만으로 몫이 움직인다"
        return out
    out["labels"] = "안 갈림"
    # ---- 반반
    half = ps.msd([r.get("m") for r in have["inv-s50"]], True)
    out["values"]["half"] = half
    out["half"] = "갈림" if half.get("split") else "안 갈림"
    if half.get("split"):
        out["notes"].append(f"박자 치우침 — 반반 팔의 B 몫 변화 {half['mean']:+.3f}")
    # ---- 주 판정(흩어 · f 0.10)
    main = _mirror(have, "inv-s10")
    thr = -REL * F_MAIN
    M, b = main["M"], main["b"]
    out["values"]["main"] = {"M": M, "b": b, "m_b": main["m_b"], "m_a": main["m_a"], "threshold": thr,
                             "drift_sd": lab["lab-s10"].get("sd"), "drift": lab["lab-s10"]}
    falls = bool(M.get("split") and M["mean"] <= thr + EPS)
    both_down = bool(main["m_b"].get("mean", 0.0) < 0.0 and main["m_a"].get("mean", 0.0) < 0.0)
    b_stands = bool(b.get("split") and abs(b["mean"]) >= B_MIN - EPS)
    if falls and both_down:
        word = "드물면 준다 — 맞춤 보상이 번식 몫까지 닿는다(임의의 두 박자 사이 자기 강화 균형의 실측)"
        if b.get("split"):
            out["notes"].append(f"박자 치우침도 있다 — b {b['mean']:+.3f}")
    elif M.get("split") and M["mean"] >= -thr - EPS:
        word = "드물면 는다"
    elif b_stands:
        word = "빈도와 무관 — 박자 자체의 득실"
    else:
        word = "못 가름"
    if falls and not both_down:
        out["notes"].append("M은 문턱을 넘었으나 두 거울 팔이 함께 줄지 않았다")
    out["main"] = out["word"] = word
    out["values"]["desc"] = _describe(have, "inv-s10")
    # ---- 몫 사다리(서술)
    out["ladder"], out["values"]["ladder"] = {}, {}
    for pct in ("05", "25"):
        f = int(pct) / 100.0
        mm = _mirror(have, f"inv-s{pct}")
        d_ = _describe(have, f"inv-s{pct}")
        over = bool(mm["M"].get("split") and mm["M"]["mean"] <= -REL * f + EPS)
        out["values"]["ladder"][f"{f:.2f}"] = {"M": mm["M"], "b": mm["b"], "threshold": -REL * f, "over": over,
                                               "drift": lab[f"lab-s{pct}"], "extinct": d_["extinct"],
                                               "extinct_steps": d_["extinct_steps"], "M_year1": d_["M_year1"]}
        out["ladder"][f"{f:.2f}"] = "문턱 넘음" if over else "못 미침"
    # ---- 덩어리(서술)
    out["clump"], out["values"]["clump"] = {}, {}
    for pct in ("10", "25"):
        f = int(pct) / 100.0
        mc, ms_ = _mirror(have, f"inv-c{pct}"), _mirror(have, f"inv-s{pct}")
        C = ps.msd([mc["per_rep"][r] - ms_["per_rep"][r] for r in sorted(mc["per_rep"]) if r in ms_["per_rep"]], True)
        if C.get("split") and C["mean"] >= REL * f - EPS:
            w_ = "덩어리가 지킨다"
        elif mc["M"].get("split") and mc["M"]["mean"] <= -REL * f + EPS and not C.get("split"):
            w_ = "덩어리도 못 지킨다"
        else:
            w_ = "못 가름"
        out["clump"][f"{f:.2f}"] = w_
        out["values"]["clump"][f"{f:.2f}"] = {"M": mc["M"], "b": mc["b"], "C": C, "drift": lab[f"lab-c{pct}"],
                                              "extinct": _describe(have, f"inv-c{pct}")["extinct"]}
    return out


# ---------------------------------------------------------------- 명령줄
def cmd_run(a) -> int:
    arms = [x for x in a.arms.split(",") if x]
    sg.check_extra(a.set)
    for arm in arms:
        arm_spec(arm)
    a.json_dir.mkdir(parents=True, exist_ok=True)
    for arm in arms:
        reps = []
        for r, path in enumerate(a.ckpts):
            rep = run_rep(path, a.rep0 + r, arm, a.seed, a.burn, a.steps, log=sys.stderr, extra=a.set, trace_every=a.trace_every)
            reps.append(rep)
            print(sg.progress_line(arm, rep, True) if a.blind else
                  f"[{arm}] 판 {rep['rep']}: m {rep['m']} · 한 입/끼니 {rep['bite_share']} · {rep['t_s']:.0f}s",
                  file=sys.stderr, flush=True)
            out = {"arm": arm, "args": {k_: (str(v) if isinstance(v, Path) else [str(x) for x in v] if isinstance(v, list)
                                             else v) for k_, v in vars(a).items() if k_ != "fn"}, "reps": reps}
            (a.json_dir / f"{arm}{a.suffix}.json").write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    return 0


def cmd_select(a) -> int:
    reps = [r for rr in sg._load(a.files).values() for r in rr]
    out = select(reps, a.n)
    for row in out["rows"]:
        print(f"[세기 {row['sync_bite']}] n {row['n']} · ① 몸이 모자란 스텝 {sg._fmt(row['body_cut_step_share'])}"
              f"({'맞음' if row['ok_cut'] else '안 맞음'}) · ② 한 입/끼니 {sg._fmt(row['bite_share'])}"
              f"({'맞음' if row['ok_share'] else '안 맞음'}) · 사냥감 수 {sg._fmt(row['prey_n_mean'])} · 최소 {row['prey_n_min']}"
              f" · 사냥으로 죽은 수 {row['prey_killed']} · 사냥감 몸 {sg._fmt(row['prey_body_mean'])}"
              f" · 빈 자리에 잘린 몫 {sg._fmt(row['room_cut_share'])} · 장부 {row['ledger_rel_max']}")
    print(f"word: {out['word']}")
    print(f"chosen: {out['chosen']}")
    if a.json:
        a.json.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    return 0


def cmd_judge(a) -> int:
    vd = verdict(sg._load(a.files), a.base_reason, a.n)
    print(f"세기: {vd['sync_bite']}")
    for stage in ("base", "strength", "off", "labels", "half", "main", "desc", "ladder", "clump"):
        if stage in vd["values"]:
            print(f"[{stage}]")
            sg._show(stage, vd["values"][stage], sys.stdout)
    for key in ("base", "strength", "off", "labels", "half", "main", "ladder", "clump", "word"):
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
    r.add_argument("ckpts", type=Path, nargs="+", help="판마다의 시작 상태(차례대로 판 rep0, rep0 + 1, …)")
    r.add_argument("--arms", default=",".join(ARMS))
    r.add_argument("--json-dir", type=Path, required=True)
    r.add_argument("--suffix", default="")
    r.add_argument("--rep0", type=int, default=20)
    r.add_argument("--seed", type=int, default=9600)
    r.add_argument("--burn", type=int, default=200)
    r.add_argument("--steps", type=int, default=8000)
    r.add_argument("--trace-every", type=int, default=500)
    r.add_argument("--set", action="append", default=[], metavar="k=v", help="덮어쓸 설정(예: sync_bite=0.0375)")
    r.add_argument("--blind", action="store_true", help="진행 줄에 몫의 변화를 안 찍는다")
    r.set_defaults(fn=cmd_run)
    c = sub.add_parser("select", help="이름표뿐인 팔의 세기 사다리에서 조건 두 값만 읽어 세기를 고른다")
    c.add_argument("files", type=Path, nargs="+")
    c.add_argument("--n", type=int, default=6)
    c.add_argument("--json", type=Path)
    c.set_defaults(fn=cmd_select)
    j = sub.add_parser("judge", help="침입 시험의 판정 — 적어 둔 차례대로")
    j.add_argument("files", type=Path, nargs="+")
    j.add_argument("--n", type=int, default=6)
    j.add_argument("--base-reason", default=None, help="바탕이 벗어났을 때 이어 읽는 근거(결과 절에 같이 적는다)")
    j.add_argument("--json", type=Path)
    j.set_defaults(fn=cmd_judge)
    a = ap.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
