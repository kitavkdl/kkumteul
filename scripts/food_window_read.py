"""먹이 곁 측정 읽기(새 판 없음): 굶어 죽는 어른 대 산 어른 — 죽기 전 100스텝 창마다 먹이 곁 값.

    python scripts/food_window_read.py <food-1209/out> s12 s13 s14
창 0 = 죽기 직전. 값은 (모든 개체의 분자 합) ÷ (분모 합)으로 모은다(개체별 비의 평균이 아님). 분모는 줄 이름 뒤 괄호.
`food_window_meas.py`가 만든 칸(XF)을 쓴다. 굶음 어른 = 병 아님 · 출산 죽음 아님 · cause 0.
"""
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
out = Path(sys.argv[1]); names = sys.argv[2:]
NW, PER = 15, 5
D, DR, S, SR = [], [], [], []
for n in names:
    z = np.load(out / f"{n}.npz"); FEAT = list(z["feat"]); T = int(z["t"])
    d, sn = z["dead"], z["snap"]
    last = {int(r["id"]): int(r["t"]) for r in d}
    keep = np.array([(int(r["id"]) not in last or last[int(r["id"])] > r["t"] + 1500) and r["t"] + 1500 <= T for r in sn], bool)
    D.append(d); DR.append(z["dead_ring"]); S.append(sn[keep]); SR.append(z["snap_ring"][keep])
    print(f"{n}: 죽은 어른 기록 {len(d)} · 어른 찍기(뒤 1,500스텝 산 것) {int(keep.sum())}")
dead, dring, snap, sring = map(np.concatenate, (D, DR, S, SR))
ix = {f: i for i, f in enumerate(FEAT)}
starve = (~dead["sickdeath"]) & (dead["cause"] == 0) & (~dead["birthdeath"])
ring, cring = dring[starve], sring
print(f"굶음 어른 {int(starve.sum())} · 대조 {len(cring)}")


def win(r, key):
    """개체 × 창 15 합(창 0 = 죽기 직전)."""
    x = r[:, -75:, ix[key]]
    return x[:, ::-1].reshape(len(r), NW, PER).sum(2)


def rate(r, num, den):
    a, b = win(r, num).sum(0), win(r, den).sum(0)
    return np.where(b > 0, a / np.maximum(b, 1e-12), np.nan)


ROWS = [
    ("깸 몫(걸음 칸 대비)", "aw", "steps"),
    ("먹이 보임(시야 거리 안)", "vis", "aw"),
    ("  시야각 안 먹이 있음", "visf", "aw"),
    ("  시야 안 쓸 만한 먹이 수", "nfov", "aw"),
    ("가장 가까운 먹이 거리", "dmin", "vis"),
    ("  그쪽으로 향하기 cos", "cosn", "vis"),
    ("  6칸 안에 먹이", "near", "aw"),
    ("  그 먹이에 나보다 가까운 남", "rival", "vis"),
    ("먹이 칸 주목(fwin)", "fwin", "aw"),
    ("  먹이 보이는데 주목", "fwin_vis", "vis"),
    ("열매 덤불 곁에 있음", "at_b", "aw"),
    ("  내가 주인", "mine_b", "at_b"),
    ("  남이 주인이라 막힘", "blk_b", "at_b"),
    ("다음 스텝 먹이가 남에게 사라짐(보임 기준)", "gone_oth_vis", "vis"),
    ("  내가 먹음/집음(보임 기준)", "gone_me_vis", "vis"),
    ("6칸 안 먹이가 남에게 사라짐", "near_gone_oth", "near"),
    ("  내가 먹음/집음", "near_gone_me", "near"),
    ("  6칸 안에서 먹은 스텝", "eat_near", "near"),
    ("다가간 거리(남은 먹이 · 스텝당)", "dapp", "dapp_n"),
    ("맞음(스텝당)", "hit", "steps"),
    ("  맞을 때 잃은 양", "hit_amt", "hit"),
]
print("\n창(죽기 전 스텝)   " + " ".join(f"{c:>7d}" for c in range(1400, -1, -100)))
for lab, num, den in ROWS:
    a = rate(ring, num, den)[::-1]; b = rate(cring, num, den)[::-1]
    print(f"{lab} ({den})")
    print("   굶음 " + " ".join(f"{v:7.4f}" for v in a))
    print("   대조 " + " ".join(f"{v:7.4f}" for v in b))
    print("   비   " + " ".join(f"{(x / y if y else np.nan):7.2f}" for x, y in zip(a, b)))
