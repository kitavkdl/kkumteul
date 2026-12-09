"""굶음 줄이기 판(runs/wk/starve-1208) 기록 읽기 둘째 장 — 새 판 없음 · 읽기 전용.

    NUMBA_DISABLE_JIT=1 python scripts/starve_ramp_read2.py <판 폴더 starve-1208>

① 4년 단계 줄임(ramp-s1) 대 대조(ctl)에서 스텝당 먹는 양이 −9%인 까닭
   a 눈금: 먹은 에너지는 같은 절대 에너지(대사는 hum_store가 안 줄임). 저장 상한 대비로 바꾼 값도 같이.
   b 배부름: 끝 저장에서 에너지가 상한에 닿은 몫(먹기는 에너지 ≥ 상한이면 멈춤)
   c 병목: 먹이를 알(들판) / 덤불로 가른 1인당 먹은 양(덤불 먹은 양은 stats의 bush_eaten 차)
   d 나이 구성: 죽은 나이 칸별 스텝당 먹은 양(나이 구성 차를 뺀다)
② 2년 단계(ramp-s2)의 굶어 죽은 어른이 출산 · 젖 지출 직후에 몰리는가
   죽은 어른(15살+ · 굶음)의 암수는 판 시작 저장의 sex로 안다(시작 뒤에 태어난 개체는 '모름').
   위험률 = 죽음 수 ÷ 위험 개체-스텝(25스텝마다 표집). 건넴(주기)은 개체별 기록이 없어 못 잰다.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import starve_ramp_read as r1   # noqa: E402
from kkumteul import events      # noqa: E402
from kkumteul import kernels as k  # noqa: E402

STEP_YEAR = r1.STEP_YEAR
ADULT = 15 * STEP_YEAR
WEAN = 2.5 * STEP_YEAR


def ckpt(run: Path, name: str):
    return np.load(run / "checkpoints" / name)


def part1(D: Path, B: int, seed: int, frac: float) -> None:
    print("== ① 4년 단계 평평 구간(스텝 4,000 ~ 10,000)")
    caps = {"ramp-s1": 3.1059, "ctl": 8.0}
    pops = {}
    bush = {}
    for name in ("ramp-s1", "ctl"):
        st = [x for x in r1.stats(D / name) if B + 4000 < x["step"] <= B + 10000]
        pops[name] = np.mean([x["pop"] for x in st])
        bush[name] = (st[-1]["bush_eaten"] - st[0]["bush_eaten"]) / (st[-1]["step"] - st[0]["step"])
    print("a/c 눈금 · 1인당 (절대 에너지 / 스텝)")
    res = {}
    for name in ("ramp-s1", "ctl"):
        d = r1.window(r1.deaths(D / name, seed, frac), B + 4000, B + 10000)
        tot = d["eaten"].sum() / (6000 * pops[name])      # 창 안 죽은 개체의 한 생애 먹은 양 합 ÷ (스텝 × 머릿수): 정상 상태 어림
        life = d["eaten"].sum() / max(d["age"].sum(), 1)
        b = bush[name] / pops[name]
        res[name] = (life, tot, b)
        print(f"   {name}: 산 스텝당(죽음 기록) {life:.5f} · 창 합 ÷ (스텝 × 머릿수) {tot:.5f} · 덤불 {b:.5f}(stats 차 ÷ 머릿수) · 덤불 뺀 나머지(알 등) {tot - b:.5f}"
              f" · 저장 상한 {caps[name]} → 상한 대비 몫 {life / caps[name]:.5f}/스텝 · 머릿수 {pops[name]:.0f}")
    (l1, t1, b1), (l0, t0, b0) = res["ramp-s1"], res["ctl"]
    print(f"   줄임/대조: 죽음 기록 {l1 / l0:.3f} · 창 합 {t1 / t0:.3f} · 덤불 {b1 / b0:.3f} · 나머지 {(t1 - b1) / (t0 - b0):.3f}")

    print("b 배부름: 끝 저장(91,950,000)에서 산 개체 에너지 ÷ 상한")
    for name in ("ramp-s1", "ctl"):
        z = ckpt(D / name, "ckpt_000091950000.npz")
        al = z["alive"].astype(bool) & (z["egg_t"] == 0)
        e = z["energy"][al] / caps[name]
        ad = z["age"][al] >= ADULT
        print(f"   {name}: 산 {al.sum()} · 평균 {e.mean():.3f} · 상한 이상 {np.mean(e >= 1.0):.3f} · 0.9 이상 {np.mean(e >= 0.9):.3f}"
              f" · 0.75 이상 {np.mean(e >= 0.75):.3f} · 0.5 아래 {np.mean(e < 0.5):.3f} / 어른 상한 이상 {np.mean(e[ad] >= 1.0):.3f} · 0.9 이상 {np.mean(e[ad] >= 0.9):.3f}")

    print("d 죽은 나이 칸별 스텝당 먹은 양 (줄임 / 대조 · 죽음 수)")
    ds = {n: r1.window(r1.deaths(D / n, seed, frac), B + 4000, B + 10000) for n in ("ramp-s1", "ctl")}
    for lo, hi, lab in r1.BUCKETS:
        row = []
        for n in ("ramp-s1", "ctl"):
            d = ds[n]
            x = d[(d["age"] >= lo * STEP_YEAR) & (d["age"] < hi * STEP_YEAR)]
            row.append((x["eaten"].sum() / max(x["age"].sum(), 1), len(x)))
        print(f"   {lab}: {row[0][0]:.5f} / {row[1][0]:.5f}(비 {row[0][0] / row[1][0]:.2f}) · 죽음 {row[0][1]} / {row[1][1]}")
    # 나이 구성만 대조 쪽 구성으로 맞춘 가중 평균
    w, num = [], 0.0
    for lo, hi, lab in r1.BUCKETS:
        rr = []
        for n in ("ramp-s1", "ctl"):
            d = ds[n]
            x = d[(d["age"] >= lo * STEP_YEAR) & (d["age"] < hi * STEP_YEAR)]
            rr.append((x["eaten"].sum() / max(x["age"].sum(), 1), x["age"].sum()))
        num += rr[0][0] * rr[1][1]
        w.append(rr[1][1])
    print(f"   나이 구성을 대조에 맞춘 줄임 스텝당 먹은 양 {num / sum(w):.5f} (대조 {res['ctl'][0]:.5f}, 비 {num / sum(w) / res['ctl'][0]:.3f})")


def part2(D: Path, B: int, seed: int, frac: float) -> None:
    print("== ② 2년 단계(ramp-s2) 어른 굶음과 출산 · 젖")
    run = D / "ramp-s2"
    S0 = B + 10000
    cfg = json.loads((run / "config.json").read_text())
    z0 = ckpt(run, "ckpt_000091950000.npz")
    # 판 시작에 산 개체 → 암수
    al0 = z0["alive"].astype(bool)
    sexmap = dict(zip(z0["ids"][al0].tolist(), z0["sex"][al0].tolist()))
    lact0 = z0["hm_lact"][al0]
    sex_l = np.unique(z0["sex"][al0][lact0 > 0]) if (lact0 > 0).any() else []
    print(f"   판 시작 산 {al0.sum()} · 젖 나오는 개체의 sex 값 {list(sex_l)} · 전체 sex 값 {np.unique(z0['sex'][al0]).tolist()}")
    fem = int(sex_l[0]) if len(sex_l) else 2
    male = 1 if fem == 2 else 2
    seg = cfg.get("event_segment_steps", 2000000)
    b = events.load(run, "births", seg, 0, 1 << 30)
    d = events.load(run, "deaths", seg, 0, 1 << 30)
    dstep = dict(zip(d["id"].tolist(), d["step"].tolist()))
    # 아이 표: id → (어미, 태어난 스텝). 시작에 산 아이는 ckpt의 parent · birth_step
    kids = {}
    for i, p, bs in zip(z0["ids"][al0].tolist(), z0["parent"][al0].tolist(), z0["birth_step"][al0].tolist()):
        if p >= 0:
            kids[i] = (p, bs)
    for i, p, s in zip(b["id"].tolist(), b["parent"].tolist(), b["step"].tolist()):
        kids[i] = (p, s)
    by_mom: dict[int, list] = {}
    for i, (p, s) in kids.items():
        by_mom.setdefault(p, []).append((s, i))

    def flags(mid: int, t: int):
        """어미 mid가 스텝 t에 (최근 출산까지 스텝, 젖먹이 있음)."""
        last = None
        lact = False
        for s, i in by_mom.get(mid, ()):
            if s <= t:
                if last is None or s > last:
                    last = s
                if t - s < WEAN and dstep.get(i, 1 << 60) > t:
                    lact = True
        return (None if last is None else t - last), lact

    # 위험 집합: 25스텝마다, 시작에 산 어른 개체(나이 = 시작 나이 + 경과) 가운데 그때 산 개체
    ids0 = z0["ids"][al0]
    age0 = z0["age"][al0]
    sx0 = z0["sex"][al0]
    eg0 = z0["egg_t"][al0] == 0
    dd = np.array([dstep.get(int(i), 1 << 60) for i in ids0])
    print(f"   {'구간':<11} {'암수':<3} {'위험 개체-스텝':>9} {'죽음(굶음 어른)':>8} {'위험률(/천 개체-스텝)':>14}   (젖먹이 있음 / 없음 · 최근 출산 100스텝 안 / 밖)")
    for lo, hi in ((0, 1000), (1000, 2000), (2000, 3500)):
        for sx, lab in ((fem, "암"), (male, "수")):
            ex = {"젖있음": [0, 0], "젖없음": [0, 0], "출산100안": [0, 0], "출산100밖": [0, 0]}   # [개체-스텝, 죽음]
            tot_ps = 0
            for t in range(S0 + lo + 25, S0 + hi + 1, 25):
                m = (sx0 == sx) & eg0 & (dd > t) & (age0 + (t - S0) >= ADULT)
                for i in ids0[m].tolist():
                    since, lact = flags(i, t)
                    ex["젖있음" if lact else "젖없음"][0] += 25
                    ex["출산100안" if (since is not None and since < 100) else "출산100밖"][0] += 25
                    tot_ps += 25
            dead = d[(d["step"] > S0 + lo) & (d["step"] <= S0 + hi) & (d["cause"] == k.DEATH_STARVE) & (d["age"] >= ADULT)]
            nd = 0
            unk = 0
            for i, t in zip(dead["id"].tolist(), dead["step"].tolist()):
                if i not in sexmap:
                    unk += 1
                    continue
                if sexmap[i] != sx:
                    continue
                nd += 1
                since, lact = flags(i, t)
                ex["젖있음" if lact else "젖없음"][1] += 1
                ex["출산100안" if (since is not None and since < 100) else "출산100밖"][1] += 1
            fmt = lambda a: f"{a[1]}/{a[0]}={1000 * a[1] / max(a[0], 1):.2f}"
            print(f"   {lo:>4}~{hi:<5} {lab:<3} {tot_ps:>9} {nd:>8}(시작 뒤 태어남 {unk}) 전체 {1000 * nd / max(tot_ps, 1):.2f}   젖 {fmt(ex['젖있음'])} / {fmt(ex['젖없음'])} · 출산100 {fmt(ex['출산100안'])} / {fmt(ex['출산100밖'])}")
    # 끝 저장으로 젖 판정 검증: 재구성한 '젖먹이 있음'과 hm_lact
    z1 = ckpt(run, "ckpt_000091953706.npz")
    al1 = z1["alive"].astype(bool) & (z1["egg_t"] == 0) & (z1["sex"] == fem) & (z1["age"] >= ADULT)
    t1 = 91953706
    # 끝 저장의 아이 · 죽음은 기록 파일이 끝 스텝까지 있으니 같은 함수로
    mine = np.array([flags(int(i), t1)[1] for i in z1["ids"][al1]])
    hl = z1["hm_lact"][al1] > 0
    print(f"   검증(끝 저장 산 어른 암 {al1.sum()}): 재구성 젖먹이 있음 {mine.sum()} · hm_lact>0 {hl.sum()} · 둘 다 {(mine & hl).sum()}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("dir", type=Path)
    ap.add_argument("--base-step", type=int, default=91940000)
    a = ap.parse_args()
    cfg = json.loads((a.dir / "ctl" / "config.json").read_text())
    part1(a.dir, a.base_step, cfg["seed"], cfg["learn_off_frac"])
    part2(a.dir, a.base_step, cfg["seed"], cfg["learn_off_frac"])


if __name__ == "__main__":
    main()
