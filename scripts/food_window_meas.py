"""어른이 굶어 죽기 직전 구간 측정 + 먹이 곁 칸(읽기만 · 12/09). 세계에는 아무것도 안 쓴다.
`death_window_meas.py`의 사본에 먹이 곁 칸(XF)을 덧붙였다: 모든 깬 개체(젖 뗀 뒤)를 모든 스텝에서 잰다 — 가장 가까운 쓸 만한 먹이까지 거리 ·
향하기 cos · 시야 안 수 · 남이 더 가까운지 · 덤불 곁 주인 막힘 · 다음 스텝에 그 먹이가 남에게 사라졌는지 · 다가간 거리 · 맞음.
먹이 정의는 engine3 `meas_starve.py` `starve_pre`와 `reach.py` 그대로(쓸 만한 = 알 kind<5 에너지 ≥ 0.3 · 덤불 kind 5 에너지 ≥ 0.16 · 아무도 안 든 것).
아래 설명은 앞 측정 그대로.

체크포인트에서 이어 돌리며 개체마다 20스텝 칸(80칸 = 1,600스텝)에 스텝 수 · 잠 · 병 · 걸음(이동 거리) · 먹은 양 ·
쓰는 쪽을 함수마다(에너지 차) 모은다. 죽은 어른(15살+)은 죽는 스텝에 직전 1,600스텝 칸을 덤프하고,
안 굶은 어른과 견주려고 500스텝마다 산 어른 전부의 칸을 찍는다(뒤 1,500스텝 안에 죽었는지는 읽을 때 가른다).
지출 함수 감싸기는 지출 측정(meas_spend)과 같은 방식: 세계 파일이 부르는 `모듈.함수(` 마다 앞뒤 에너지 차를 모은다.

쓰기: death_window_meas.py <코드 폴더> <체크포인트> <스텝> <이름> <결과 폴더> [--set k=v]…
"""
import inspect
import json
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, sys.argv[1])
from kkumteul import brain2 as B, checkpoint as ckpt, human_env, kernels as k  # noqa: E402
from kkumteul import world as W_  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.human_body import HU_SPY  # noqa: E402
from kkumteul.kernels import P_BASAL, P_BRAIN, P_SYN, P_BRAIN_ACT, Q_H_MAX  # noqa: E402
from kkumteul.run import attack_newly_on  # noqa: E402

path, T, name, out = Path(sys.argv[2]), int(sys.argv[3]), sys.argv[4], Path(sys.argv[5])
rest = sys.argv[6:]
sets = [rest[i + 1] for i, a in enumerate(rest) if a == "--set"]
assert 2 * len(sets) == len(rest), f"인자는 --set 짝이어야 한다: {rest}"
out.mkdir(parents=True, exist_ok=True)

old = ckpt.read_config(path)
world, cmeta = ckpt.load(path, Config.from_dict(old.with_overrides(sets).to_dict()))
cfg = world.cfg
edits = world.calm_new_outputs(cmeta["enlarged_out"][0])
if cmeta["lifetime_reset"]:
    edits.append("lifetime_reset: " + ", ".join(cmeta["lifetime_reset"]))
if attack_newly_on(old, cfg):
    edits += world.calm_attack()
s = world.s
NS = len(s.ids)
Y = float(s.hum_p[HU_SPY]) or cfg.max_age / 85.0
ADULT = 15 * Y
WW, HH = cfg.world_w, cfg.world_h
sdiff = lambda d, L: (d + .5 * L) % L - .5 * L
(out / f"{name}.config.json").write_text(json.dumps(cfg.to_dict(), ensure_ascii=False, indent=1))
print(f"[{name}] 바뀐 설정: { {key: [getattr(old, key), v] for key, v in cfg.to_dict().items() if getattr(old, key) != v} }")
print(f"[{name}] 유전체 손댐: {edits}")
print(f"[{name}] 시작 머릿수 {int(s.alive.sum())} · 어른 {int((s.alive & (s.age >= ADULT)).sum())} · 한 살 {Y:.0f}스텝 · 칸 수 NS={NS}", flush=True)

# 병 · 영양 죽음은 reap이 에너지를 0으로 만든 뒤 process_deaths가 굶음으로 적는다 → reap을 감싸 id를 따로 모은다
sick_ids: set = set()
_reap = human_env.reap


def reap(t, s_, fp, ip, hu):
    before = s_.alive & (s_.energy > 0.0)
    _reap(t, s_, fp, ip, hu)
    sick_ids.update(s_.ids[before & (s_.energy <= 0.0)].tolist())


human_env.reap = reap

# ---- 지출 함수 감싸기 ----
STG: dict = {}
BAS = np.zeros(NS)
BRN = np.zeros(NS)


class _Px:
    """세계 파일(world.py)의 모듈 이름만 대신하는 껍데기. 모듈 자체의 이름은 안 바꾼다 — numba 함수가 같은 모듈의 다른 numba 함수를
    전역 이름으로 찾아 쓰므로 모듈의 이름을 파이썬 껍데기로 바꾸면 새 캐시 컴파일에서 타입 오류가 난다(12/09 06:18)."""
    def __init__(self, m):
        object.__setattr__(self, "_m", m)

    def __getattr__(self, n):
        return getattr(object.__getattribute__(self, "_m"), n)


PX: dict = {}


def wrap(alias, mod, nm):
    px = PX.get(alias)
    if px is None:
        px = PX[alias] = _Px(mod)
        setattr(W_, alias, px)
    orig = getattr(px, nm)
    key = f"{alias}.{nm}"
    STG[key] = np.zeros(NS)

    def w(*a, **kw):
        e0 = s.energy.astype(np.float64)
        r = orig(*a, **kw)
        STG[key] += s.energy - e0
        return r
    setattr(px, nm, w)


_move0 = k.move


def move_w(s_, fp_, ip_, basal_mult=1.0):
    al_ = s_.alive
    nh = s_.n_hidden.astype(float)
    hmax = float(ip_[Q_H_MAX])
    n_io = s_.obs.shape[1] + s_.act.shape[1]
    synmax = hmax * hmax + hmax * n_io
    b = fp_[P_BRAIN] * nh / hmax + fp_[P_SYN] * (nh * nh + nh * n_io - s_.syn_off) / synmax
    if fp_[P_BRAIN_ACT] > 0.0:
        b = b + fp_[P_BRAIN_ACT] * np.abs(s_.h).sum(1) / hmax
    BRN[:] = np.where(al_, b * s_.hm_brn, 0.0)
    BAS[:] = np.where(al_, fp_[P_BASAL] * basal_mult * (1.0 - s_.huddle_cut) * s_.hm_met, 0.0)
    e0 = s_.energy.astype(np.float64)
    r = _move0(s_, fp_, ip_, basal_mult)
    STG["k.move"] += s_.energy - e0
    return r


k.move = move_w
STG["k.move"] = np.zeros(NS)
PAIRS = sorted(set(re.findall(r"\b([a-z_0-9]+)\.([a-z_0-9]+)\(", inspect.getsource(W_))))
MODS = {alias: getattr(W_, alias, None) for alias, _ in PAIRS}
for alias, nm in PAIRS:
    mod = MODS[alias]
    if inspect.ismodule(mod) and mod.__name__.startswith("kkumteul") and callable(getattr(mod, nm, None)) and not (alias == "k" and nm in ("move", "build_grid")):
        wrap(alias, mod, nm)
FUNCS = sorted(k_ for k_ in STG if k_ != "k.move")
# 칸 값(F): 0 steps · 1 asleep · 2 sick · 3 dist · 4 eaten · 5 en(에너지 합) · 6 basal · 7 brain · 8 move(걷기 등 = k.move − 기초 − 뇌) · 9 dE · 10 이후 함수별 에너지 차
# 먹이 곁 칸(XF · 칸 값 뒤에 붙임): 깬 개체(젖 뗀 뒤)만 센다. 분모는 aw(깸) · vis(쓸 만한 먹이가 시야 거리 안) · near(6칸 안) · at_b(열매 덤불 곁)
XF = ["aw", "vis", "visf", "nfov", "dmin", "cosn", "near", "rival", "fwin", "fwin_vis", "at_b", "mine_b", "blk_b",
      "gone_oth_vis", "gone_me_vis", "near_gone_oth", "near_gone_me", "eat_near", "dapp", "dapp_n", "hit", "hit_amt"]
FEAT = ["steps", "asleep", "sick", "dist", "eaten", "en", "basal", "brain", "move", "dE"] + FUNCS + XF
X0 = 10 + len(FUNCS)
F = len(FEAT)
BW, NB = 20, 80
RING = np.zeros((NS, NB, F), np.float32)
slot_id = np.full(NS, -1, np.int64)
print(f"[{name}] 감싼 함수 {len(FUNCS)}개 · 먹이 곁 칸 {len(XF)}개 · 칸 값 {F}개", flush=True)
WEAN = cfg.hum_wean_y * Y
VR, FOV, BR = cfg.vision_range, cfg.vision_fov, cfg.bush_reach
KSC = s.b2_l[B.K_SC_OUT]
EAT_D = 2.5      # 먹은 것으로 읽는 거리(reach.py와 같음)
NEAR_D = 6.0


dead_rows, dead_ring = [], []
snap_rows, snap_ring = [], []
SNAP_EVERY = 500


def ordered(slot, b):
    idx = [(b - NB + 1 + j) % NB for j in range(NB)]
    return RING[slot][idx].copy()


def save(t):
    np.savez_compressed(
        out / f"{name}.npz", feat=np.array(FEAT), spy=Y, t=t, bw=BW, nb=NB,
        dead=np.array(dead_rows, dtype=DT) if dead_rows else np.zeros(0, DT), dead_ring=np.array(dead_ring, np.float32) if dead_ring else np.zeros((0, NB, F), np.float32),
        snap=np.array(snap_rows, dtype=ST) if snap_rows else np.zeros(0, ST), snap_ring=np.array(snap_ring, np.float32) if snap_ring else np.zeros((0, NB, F), np.float32))


DT = np.dtype([("id", "<i8"), ("t", "<i8"), ("cause", "<i4"), ("age", "<i4"), ("sex", "<i4"), ("sickdeath", "?"), ("birthdeath", "?"),
               ("pregnant", "?"), ("lact", "?"), ("e_pre", "<f4")])
ST = np.dtype([("id", "<i8"), ("t", "<i8"), ("age", "<i4"), ("sex", "<i4"), ("pregnant", "?"), ("lact", "?"), ("e", "<f4")])

n_dead_ad = 0
for t in range(1, T + 1):
    al, ids, age = s.alive.copy(), s.ids.copy(), s.age.copy()
    x0, y0, eaten0, e0 = s.x.astype(float), s.y.astype(float), s.eaten.copy(), s.energy.astype(np.float64)
    sex0, link0, lsuck0, lact0, gest0 = s.sex.copy(), s.hm_link.copy(), s.hm_lsuck.copy(), s.hm_lact.copy(), s.hm_gest.copy()
    for v in STG.values():
        v[:] = 0.0
    basal_mult = world.season(world.step_no)[1]
    b = (t // BW) % NB
    if t % BW == 0:
        RING[:, b, :] = 0.0
    new = np.flatnonzero(s.alive & (s.ids != slot_id))
    if len(new):
        RING[new] = 0.0
        slot_id[new] = s.ids[new]
    # ---- 먹이 곁 칸 · 스텝 앞(읽기만) ----
    xv = {n: np.zeros(NS) for n in XF}
    hit0 = s.hit_t.copy()
    I = np.flatnonzero(al & (age >= WEAN) & (s.asleep < .5))
    tg = None
    if len(I):
        xv["aw"][I] = 1.0
        J = np.flatnonzero(s.f_alive & (s.f_holder < 0))
        kind, fe = s.f_kind[J], s.f_energy[J].astype(float)
        good = ((kind < 5) & (fe >= .3)) | ((kind == 5) & (fe >= .16))
        x, y, hd = s.x.astype(float), s.y.astype(float), s.heading.astype(float)
        fx, fy = s.fx[J].astype(float), s.fy[J].astype(float)
        dx, dy = sdiff(fx[None] - x[I, None], WW), sdiff(fy[None] - y[I, None], HH)
        d_ = np.hypot(dx, dy)
        # 열매 있는 덤불 곁(닿는 거리) · 주인 막힘
        rb = (d_ <= BR) & ((kind == 5) & (fe > 0))[None]
        otag = s.f_otag[J]
        at = rb.any(1)
        mine = (rb & (otag[None] == ids[I][:, None])).any(1)
        oth = (rb & (otag[None] >= 0) & (otag[None] != ids[I][:, None])).any(1)
        xv["at_b"][I] = at
        xv["mine_b"][I] = at & mine
        xv["blk_b"][I] = at & ~mine & oth
        gi = np.flatnonzero(good)
        if len(gi):
            dg = d_[:, gi]
            jn = dg.argmin(1)
            dmin = dg[np.arange(len(I)), jn]
            vis = dmin <= VR
            ang = np.abs((np.arctan2(dy[:, gi], dx[:, gi]) - hd[I, None] + np.pi) % (2 * np.pi) - np.pi)
            nf = ((dg <= VR) & (ang <= FOV / 2)).sum(1)
            jj = gi[jn]
            u = np.maximum(dmin, 1e-9)
            cosn = (dx[np.arange(len(I)), jj] * np.cos(hd[I]) + dy[np.arange(len(I)), jj] * np.sin(hd[I])) / u
            A = np.flatnonzero(al & (age >= Y))
            fxn, fyn = fx[jj], fy[jj]
            da_ = np.hypot(sdiff(x[A][None] - fxn[:, None], WW), sdiff(y[A][None] - fyn[:, None], HH))
            da_[A[None] == I[:, None]] = 1e9
            rival = da_.min(1) < dmin
            near = vis & (dmin <= NEAR_D)
            fw = s.b2[I, KSC + B.SCO_FWIN] > 0
            xv["vis"][I] = vis
            xv["visf"][I] = nf > 0
            xv["nfov"][I] = nf
            xv["dmin"][I] = np.where(vis, dmin, 0.0)
            xv["cosn"][I] = np.where(vis, cosn, 0.0)
            xv["near"][I] = near
            xv["rival"][I] = vis & rival
            xv["fwin"][I] = fw
            xv["fwin_vis"][I] = fw & vis
            tg = (I, J[jj], s.f_born[J[jj]].copy(), dmin, vis, near)
    world.run(1)
    same = al & s.alive & (s.ids == ids)
    # ---- 먹이 곁 칸 · 스텝 뒤: 가장 가까웠던 먹이가 어찌 됐나 · 다가간 거리 · 맞음 ----
    if tg is not None:
        I, slot, fb, dmin, vis, near = tg
        ok = same[I] & vis
        gone = ~s.f_alive[slot] | (s.f_born[slot] != fb) | (s.f_holder[slot] >= 0)
        ate = (s.eaten[I] - eaten0[I]) > 0
        me = gone & (((dmin <= EAT_D) & ate) | (s.f_holder[slot] == I))
        oth = gone & ~me
        d_post = np.hypot(sdiff(s.fx[slot].astype(float) - s.x[I].astype(float), WW), sdiff(s.fy[slot].astype(float) - s.y[I].astype(float), HH))
        stay = ok & ~gone
        xv["gone_oth_vis"][I] = ok & oth
        xv["gone_me_vis"][I] = ok & me
        xv["near_gone_oth"][I] = ok & near & oth
        xv["near_gone_me"][I] = ok & near & me
        xv["eat_near"][I] = ok & near & ate
        xv["dapp"][I] = np.where(stay, dmin - d_post, 0.0)
        xv["dapp_n"][I] = stay
    hit_new = s.hit_t != hit0
    xv["hit"][:] = hit_new
    xv["hit_amt"][:] = np.where(hit_new, s.hit_amt, 0.0)
    m = np.flatnonzero(same)
    if len(m):
        r = RING[:, b, :]
        r[m, 0] += 1.0
        r[m, 1] += (s.asleep[m] > 0.5)
        r[m, 2] += (s.hm_sick[m] > 0.0)
        r[m, 3] += np.hypot(sdiff(s.x[m].astype(float) - x0[m], WW), sdiff(s.y[m].astype(float) - y0[m], HH))
        r[m, 4] += s.eaten[m] - eaten0[m]
        r[m, 5] += s.energy[m]
        r[m, 6] += BAS[m]
        r[m, 7] += BRN[m]
        r[m, 8] += -STG["k.move"][m] - BAS[m] - BRN[m]
        r[m, 9] += s.energy[m] - e0[m]
        for j, fn in enumerate(FUNCS):
            r[m, 10 + j] += STG[fn][m]
        for j, nx in enumerate(XF):
            r[m, X0 + j] += xv[nx][m]
    births, deaths = world.drain_events()
    parents = set(births["parent"].tolist()) if len(births) else set()
    for ev in deaths:
        i = int(ev["id"])
        sl = np.flatnonzero((ids == i) & al)
        if not len(sl) or ev["age"] < ADULT:
            continue
        sl = int(sl[0])
        dead_rows.append((i, t, int(ev["cause"]), int(ev["age"]), int(sex0[sl]), i in sick_ids, i in parents,
                          bool(link0[sl] > 0), bool(lsuck0[sl] > 0 or lact0[sl] > 0), float(e0[sl])))
        dead_ring.append(ordered(sl, b))
    if t % SNAP_EVERY == 0 and t >= 1500:
        ad = np.flatnonzero(s.alive & (s.age >= ADULT) & (s.ids == slot_id))
        for sl in ad:
            snap_rows.append((int(s.ids[sl]), t, int(s.age[sl]), int(s.sex[sl]), bool(s.hm_link[sl] > 0), bool(s.hm_lsuck[sl] > 0 or s.hm_lact[sl] > 0), float(s.energy[sl])))
            snap_ring.append(ordered(int(sl), b))
    if t % 2000 == 0 or t == T:
        print(f"[{name}] {t}스텝 · 머릿수 {int(s.alive.sum())} · 죽은 어른 기록 {len(dead_rows)} · 어른 찍기 {len(snap_rows)}", flush=True)
        save(t)
save(T)
print(f"[{name}] 끝 · 죽은 어른 {len(dead_rows)} · 병 죽음 id {len(sick_ids)}")
