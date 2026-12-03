"""인간 재료 — 세계(hum-world). 몸 저장고를 중간값으로 줄이기 · 큰 사냥감은 여럿이 · 먹이 찾기의 들쭉날쭉 · 포식자는 무리 앞에서 물러남.
설계 runs/wk/spec-hum-env.md 뒤쪽(T ~ W), 값 조사 docs/research/raw/2026-12-03-human-cooperation-ecology.md.

원칙(사용자 결정): 협력 · 나눔 · 뭉침에 덤(보상)을 주는 장치는 없다. 세계의 물리 규칙만 — 큰 사냥감은 여럿이 아니면 생채기도 못 내고,
저장고는 작아 며칠 못 먹으면 바닥나고, 포식자는 무리 앞에서 덤비지 않는다. 누가 누구와 뭉치는지 · 나누는지는 그들 뇌의 몫이다.
네 장치는 제 스위치 + human_enabled가 둘 다 켜져야 돈다(제 스위치가 꺼져 있으면 난수를 안 뽑고 상태를 안 바꾼다).

## 설정을 바꿔치는 길(eff)
T · U · V는 "설정 값 자체"를 바꾼다. 설정 파일(cfg)은 그대로 두고, 설정 묶음을 싣는 자리(kernels.pack_params · stages.pack_stage_params ·
animals.pack_animal_params · pile.pack_pile_params · measure)가 맨 앞에서 `cfg = human_world.eff(cfg)`를 부른다. 켜져 있지 않으면 cfg 자신이 그대로
돌아오므로 옛 동작과 비트까지 같다. 체크포인트에는 원래 cfg가 실린다(eff는 저장되지 않는다 — 이어 읽어도 같은 eff가 다시 나온다).
  T 저장고(hum_store): 저장 상한 e_max = 쉬는 대사 × years(hum_starve_y). 에너지 눈금 q = e_max(새) ÷ e_max(옛 설정)를 곱해 같이 줄이는 것:
    에너지 양 — poison · fight_extra · give_rate · give_min_energy · deposit_rate · pile_rate · feed_rate,
    힘 눈금 — attack_damage · prey_strike · pred_strike · prey_hp · prey_regen · pred_solo_hp · pred_pack_hp · pred_regen(맞는 쪽 저장고가 줄었으니 피해도 같은 비율로).
    상한에 대한 비율로 읽는 것: e_repro(hum_repro_frac) · e_start(hum_start_frac) · 먹이 한 알 food_energy(hum_food_frac) · birth_cost(hum_birth_frac).
    안 맞춘 것(판을 띄울 때 `--set`으로 본다): 덤불(bush_*)의 크기 · 동물 몸 에너지(prey_breed_* · pred_*) · 먹이 알 상한(food_cap — 배열 크기라 못 바꾼다).
  U 큰 사냥감(hum_biggame): 사냥감의 가죽 armor = (hum_game_n − 0.5) × attack_damage(스텝당) — 한 스텝에 쌓인 피해가 이보다 작으면 체력이 안 깎인다
    (hum_game_n마리 미만이 같은 스텝에 쳐서는 못 쓰러뜨린다). 체력 = hum_game_ttk × 0.5 × attack_damage(정확히 hum_game_n마리가 칠 때 hum_game_ttk스텝에 쓰러진다).
    쓰러뜨린 뒤 고기의 양은 사냥감 몸에서 나온다(여럿이 쳤다고 더 생기지 않는다). hum_game_meals > 0이면 사냥감이 유입에서 생기는 판(prey_breed 꺼짐)의
    고기 총량을 저장 상한의 그만큼 배로 둔다.
  V 들쭉날쭉(hum_patchy): 먹이 자리 설정을 드물고 작고 자주 옮겨 가는 것으로(n_patches · patch_sigma · food_uniform_frac · patch_life). 평균 공급은 그대로(food_inflow).
W 포식자(hum_pred_group)는 animals.pred_move가 읽는다: 겨눈 개체 둘레 hum_pred_r 안의 깨어 있는 어른(자신 포함)이 hum_pred_n 이상이면 그 개체는 겨누지
  않는다(hum_pred_p > 0이면 그 확률로만 덤빈다 — 난수 S_HUM_WORLD_PRED_GROUP). 둘레 수는 이 파일의 step이 스텝 머리에서 hw_near에 셈한다.
재는 것(hum_life_stat): hw_near · 개체마다 평생 평균 hm_soc(둘레에 다른 깨어 있는 어른이 있던 스텝의 몫 · 저장) → 죽을 때 값이 낮은 1/3 · 높은 1/3의
  죽은 나이 평균 life_solo · life_group + 사망 원인 몫(summary가 life_stats를 부른다).

이음: 몸 가지의 hum_growth_store(나이에 따른 저장 상한)가 합쳐지면 store_cap이 둘 가운데 작은 쪽을 쓰게 한다(개체마다 상한은 아직 없다 — 지금은 세계 전체 한 값).
이음: 질병 · 영양 바닥 사망 몫(dshare_sick · dshare_nutri)은 환경 가지의 누계 hm_dn(DN_SICK_DEATH · DN_NUT_DEATH)에서 창마다 뺀 값이다(굶음 칸에서 덜어 옮김).
"""
import dataclasses
import math

import numpy as np
from numba import njit

from .human_eat import DN_NUT_DEATH, DN_SICK_DEATH

# ---- hum_p 세계 구간 125 ~ 139 ----
(HW_NEAR_ON, HW_NEAR_R, HW_STAT_ON) = (125, 126, 127)   # 128 ~ 139 예비
HW_END = 140

LIFE_YEARS = 85.0

# 에너지 눈금 q를 곱하는 설정 이름(저장 상한이 줄 때 같이 줄인다)
Q_SCALED = ("poison", "fight_extra", "give_rate", "give_min_energy", "deposit_rate", "pile_rate", "feed_rate",
            "attack_damage", "prey_strike", "pred_strike", "prey_hp", "prey_regen", "pred_solo_hp", "pred_pack_hp", "pred_regen")


# ---- 켜졌는가 ----
def store_on(cfg) -> bool:
    return bool(cfg.human_enabled and cfg.hum_store)


def biggame_on(cfg) -> bool:
    return bool(cfg.human_enabled and cfg.hum_biggame and cfg.prey_enabled)


def patchy_on(cfg) -> bool:
    return bool(cfg.human_enabled and cfg.hum_patchy)


def pred_group_on(cfg) -> bool:
    return bool(cfg.human_enabled and cfg.hum_pred_group and cfg.predator_enabled)


def stat_on(cfg) -> bool:
    return bool(cfg.human_enabled and cfg.hum_life_stat)


# ---- T 몸 저장고 ----
def rest_ref(cfg) -> float:
    """쉬는 대사(스텝당). hum_rest_ref가 0이면 기초 대사 + 뇌 값의 절반(최대 뇌의 절반 — 0.006, 옛 해설의 0.004 ~ 0.006)."""
    return cfg.hum_rest_ref if cfg.hum_rest_ref > 0.0 else cfg.basal_cost + 0.5 * cfg.brain_cost


def store_cap(cfg) -> float:
    """가득 찬 어른이 굶어 버티는 시간이 hum_starve_y년이 되는 저장 상한 = 쉬는 대사 × years(hum_starve_y). 이음: 몸 가지의 hum_growth_store와는 작은 쪽."""
    return rest_ref(cfg) * cfg.hum_starve_y * cfg.max_age / LIFE_YEARS


def eff(cfg):
    """설정 묶음을 싣는 자리가 쓰는 설정. 장치가 하나도 안 켜져 있으면 cfg 자신(같은 객체)을 돌려준다 — 옛 동작과 비트까지 같다."""
    if not cfg.human_enabled:
        return cfg
    ch = {}
    if cfg.hum_store:
        cap = store_cap(cfg)
        q = cap / cfg.e_max
        ch.update(e_max=cap, e_repro=cfg.hum_repro_frac * cap, e_start=cfg.hum_start_frac * cap,
                  food_energy=cfg.hum_food_frac * cap, birth_cost=cfg.hum_birth_frac * cap)
        for name in Q_SCALED:
            ch[name] = getattr(cfg, name) * q
    if cfg.hum_biggame and cfg.prey_enabled:
        dmg = ch.get("attack_damage", cfg.attack_damage)
        hp_old = ch.get("prey_hp", cfg.prey_hp)
        hp = cfg.hum_game_ttk * 0.5 * dmg
        ch["prey_hp"] = hp
        ch["prey_regen"] = ch.get("prey_regen", cfg.prey_regen) * hp / hp_old     # 아무는 데 걸리는 시간은 그대로
    if cfg.hum_patchy:
        ch.update(n_patches=cfg.hum_patch_n, patch_sigma=cfg.hum_patch_sigma, food_uniform_frac=cfg.hum_patch_uniform,
                  patch_life=cfg.hum_patch_life)
    return dataclasses.replace(cfg, **ch) if ch else cfg


def game_armor(cfg) -> float:
    """U: 사냥감 가죽(스텝당) = (hum_game_n − 0.5) × attack_damage(eff 값). 꺼져 있으면 0."""
    if not biggame_on(cfg):
        return 0.0
    return (cfg.hum_game_n - 0.5) * eff(cfg).attack_damage


def game_meat_energy(cfg) -> float:
    """U: hum_game_meals > 0이면 유입에서 생기는 사냥감의 고기 총량 = meals × 저장 상한(0이면 안 바꾼다)."""
    if not biggame_on(cfg) or cfg.hum_game_meals <= 0.0:
        return 0.0
    return cfg.hum_game_meals * eff(cfg).e_max


# ---- 설정 묶음 ----
def pack(cfg, p) -> None:
    """hum_p의 세계 구간(125 ~ 139)을 채운다. 둘레 셈은 포식자 규칙이나 평생 통계가 켜졌을 때만."""
    near = pred_group_on(cfg) or stat_on(cfg)
    p[HW_NEAR_ON] = float(near)
    if near:
        p[HW_NEAR_R] = cfg.hum_pred_r
    p[HW_STAT_ON] = float(stat_on(cfg))


# ---- W · 재는 것: 둘레의 깨어 있는 어른 수 ----
@njit(cache=True)
def near_adults(x, y, alive, asleep, age, a_start, a_items, w, h, inv_cell, gw, gh, r, adult_age, out):
    """산 개체마다 중심 거리 r 안의 다른 깨어 있는(asleep <= 0) 어른(age >= adult_age) 수를 out에 쓴다. 죽은 칸은 0. 순차 커널(격자는 스텝 머리에 지어져 있다)."""
    span = int(math.ceil(r * inv_cell))
    r2 = r * r
    for i in range(x.shape[0]):
        out[i] = 0.0
        if not alive[i]:
            continue
        cx = int(x[i] * inv_cell)
        cy = int(y[i] * inv_cell)
        if cx >= gw:
            cx = gw - 1
        if cy >= gh:
            cy = gh - 1
        n = 0
        for oy in range(-span, span + 1):
            yy = (cy + oy) % gh
            for ox in range(-span, span + 1):
                xx = (cx + ox) % gw
                c = yy * gw + xx
                for q in range(a_start[c], a_start[c + 1]):
                    j = a_items[q]
                    if j == i or not alive[j] or asleep[j] > 0.0 or age[j] < adult_age:
                        continue
                    dx = x[j] - x[i]
                    dy = y[j] - y[i]
                    if dx > 0.5 * w:
                        dx -= w
                    elif dx < -0.5 * w:
                        dx += w
                    if dy > 0.5 * h:
                        dy -= h
                    elif dy < -0.5 * h:
                        dy += h
                    if dx * dx + dy * dy <= r2:
                        n += 1
        out[i] = n


def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(감각 앞 · human_body.step 뒤). 둘레 수 hw_near를 셈하고(포식자 규칙 · 평생 통계가 켜졌을 때만) 평생 평균 hm_soc를 갱신한다.
    곱 칸은 안 만진다(스텝 머리에서 reset_mults가 1로 되돌리고, 이 장치는 곱하지 않는다). 꺼져 있으면 아무것도 안 한다."""
    if hu[HW_NEAR_ON] == 0.0:
        return
    from . import human, kernels as k      # 지연 import(kernels가 이 파일을 불러온다)
    near_adults(s.x, s.y, s.alive, s.asleep, s.age, s.a_start, s.a_items, fp[k.P_W], fp[k.P_H], fp[k.P_INV_CELL],
                int(ip[k.Q_GW]), int(ip[k.Q_GH]), hu[HW_NEAR_R], hu[human.HU_ADULT_AGE], s.hw_near)
    if hu[HW_STAT_ON] != 0.0:
        a = s.alive
        flag = (s.hw_near[a] > 0.0).astype(np.float32)
        # 평생 평균: 이번 스텝까지 센 스텝 수 age + 1(move가 age를 올리기 전)로 나눈 누적 평균
        cnt = s.age[a].astype(np.float32) + 1.0
        s.hm_soc[a] += (flag - s.hm_soc[a]) / cnt


# ---- 재는 것: 죽은 나이 · 사망 원인 몫 ----
def begin_step(world) -> None:
    """스텝 머리에서 이번 스텝 시작 때 산 칸을 적어 둔다(죽음 줍기용). hum_life_stat이 켜졌을 때만."""
    world.hw_alive0 = world.s.alive.copy()


def collect_deaths(world) -> None:
    """process_births 앞(그 스텝의 죽음이 다 끝난 뒤 · 칸이 새 개체로 안 덮이기 전)에 이번 스텝에 죽은 칸의 (나이, hm_soc)를 모은다.
    각본의 재난(strike)은 스텝 사이라 안 센다. 에너지 · 상태를 안 바꾼다."""
    s = world.s
    prev = getattr(world, "hw_alive0", None)
    if prev is None:
        return
    died = prev & ~s.alive
    if died.any():
        world.hw_deaths.append(np.stack([s.age[died].astype(np.float64), s.hm_soc[died].astype(np.float64)], axis=1))


_CAUSES = ("starve", "age", "killed", "predated")


def life_stats(world, window: bool = True) -> dict:
    """창(지난 통계 줄 이후)의 죽음에서: life_solo · life_group(둘레 몫이 낮은 1/3 · 높은 1/3의 죽은 나이 평균 · 죽음이 여섯 미만이면 생략) · hw_deaths_n ·
    사망 원인 몫 dshare_*(굶음 · 늙음 · 맞음 · 포식 · 병 · 영양 — 병 · 영양은 환경 가지가 센 수 · 나머지 원인(재난 · 대조 일정)은 other)."""
    from . import kernels as k
    c = world.s.counters
    def cnt(i):
        return float(c[i]) if i < len(c) else 0.0       # 계수기는 설정에 따라 길이가 다르다(포식자가 꺼진 세계는 짧다)
    cur = np.array([cnt(k.C_DEATH_STARVE), cnt(k.C_DEATH_AGE), cnt(k.C_DEATH_KILLED), cnt(k.C_DEATH_PREDATED),
                    cnt(k.C_DEATH_PASSIVE) + cnt(k.C_DEATH_DISASTER)], dtype=np.float64)
    d = cur - world.hw_cprev
    dn = world.s.hm_dn
    cur_dn = np.array([dn[DN_SICK_DEATH], dn[DN_NUT_DEATH]], dtype=np.float64)     # 환경 가지가 센 것(이 프로세스가 돈 것만)
    d_dn = cur_dn - getattr(world, "hw_dnprev", np.zeros(2))
    rec = np.concatenate(world.hw_deaths) if world.hw_deaths else np.empty((0, 2))
    if window:
        world.hw_cprev = cur
        world.hw_dnprev = cur_dn
        world.hw_deaths = []
    out: dict = {"hw_deaths_n": int(len(rec))}
    if len(rec) >= 6:
        lo, hi = np.quantile(rec[:, 1], [1.0 / 3.0, 2.0 / 3.0])
        solo, grp = rec[rec[:, 1] <= lo], rec[rec[:, 1] >= hi]
        out["life_solo"] = float(solo[:, 0].mean())
        out["life_group"] = float(grp[:, 0].mean())
        out["hw_soc_lo"] = float(lo)
        out["hw_soc_hi"] = float(hi)
    tot = float(d.sum())
    if tot > 0.0:
        # 이음(환경 가지): 병 · 영양 바닥으로 죽을 개체는 에너지가 0이 되어 process_deaths에서 "굶음"으로 세진다 → 그 수만큼 굶음 칸에서 덜어 제 칸으로
        sick_n = min(float(d_dn[0]), float(d[0]))
        nut_n = min(float(d_dn[1]), float(d[0]) - sick_n)
        d[0] -= sick_n + nut_n
        for nm, v in zip(_CAUSES + ("other",), d):
            out["dshare_" + nm] = float(v / tot)
        out["dshare_sick"] = sick_n / tot
        out["dshare_nutri"] = nut_n / tot
    return out
