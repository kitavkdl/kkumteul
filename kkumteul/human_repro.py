"""인간 재료 — 번식(hum-repro). 임신 · 수유 · 안김(아기와 닿음) · 근친의 값. 설계 runs/wk/plan-human.md · spec-hum-repro.md.

원칙: 사람 몸의 사실만 준다. 어미가 아기를 드는지 · 곁에 있는지 · 젖을 물리는지는 그 개체의 뇌가 정한다(행동을 미는 장치 없음).
전부 human_enabled=1이고 하위 스위치가 켜졌을 때만 돈다(꺼진 장치는 난수를 안 뽑고 상태를 안 바꾼다 — 꺼짐 = 옛과 비트까지 같다).

하위 스위치(config.py "인간 재료 — 번식"): hum_preg(임신) · hum_carry_infant(안김) · hum_lact(수유) · hum_inbreed(근친의 값).

이 파일은 kernels.py를 불러오지 않는다(kernels.py가 이 파일의 칸 번호를 쓴다). njit 커널(잉태 · 태아 저장고 · 출산 · 유산 · 젖 · 들기 · 근친 셈)은 kernels.py의
출산 둘레(`_child` · `process_births`의 `_repro_tick` · `carry` · `process_deaths`)에 있고, 이 파일은 칸 번호 · 설정 싣기 · 스텝 머리 곱 칸 · 통계를 맡는다.

## 한 스텝에서 이 장치가 도는 자리 (합칠 때 조심)
1. world.step 머리: `human_repro.step(t, s, s.hum_p, fp, ip)` — human_body.step 바로 아래. 저장된 상태(나이 · 임신 진행도)에서 매 스텝 다시 셈해 곱 칸 hm_spd에 곱한다
   (갓난이 속도 상한 × hum_infant_spd · 임신 후기 × (1 − hum_preg_slow × 진행)). 곱 칸은 스텝 머리에서 1로 되돌아가므로 출산 둘레(스텝 끝)에서는 곱하지 못한다.
2. world.step 충돌 앞 격자: 들린 아기(hm_by > 0)는 개체 격자에서 뺀다(들린 아기가 든 개체와 겹쳐 서로 밀리지 않게 · 켜진 세계에서 아기가 들려 있을 때만).
3. kernels.carry: 들기 장치가 아기도 든다(hum_carry_infant). 아기는 든 개체의 자리를 따라간다. 한 손이라 아기를 들면 먹이를 못 든다.
4. kernels.process_births 머리: `_repro_tick` — 표지 지우기 → 젖 타이머 → 태아 저장고(어미 → 태아 · 유산 · 어미 죽음) · 출산 → 젖 건넴 → 아기와 닿음 표지.
   잉태는 같은 함수의 번식 루프 안(임신 중이면 에너지를 안 떼고 `_child(… gest)`가 태아 칸만 잡는다).
5. kernels.process_deaths: 근친의 값(나이 < hum_inbreed_age_y인 근친 새끼의 스텝당 사망 위험).

## 저장 칸 (kernels.AGENT_FIELDS 끝 b2 앞 · 모두 저장 · HASH_DEFAULTS · _reset_body)
- hm_gest int32: 태아 칸의 남은 스텝(0 = 태아 아님). 태아 칸은 alive = False · egg_t = −1(자리 차지 표지 — 알 단속의 egg_t > 0과 섞이지 않는다)
- hm_mom int64: 태아 칸의 어미 id(−1) · hm_link int32: 태아 칸 = 어미 칸 + 1 · 임신 중인 어미 = 태아 칸 + 1(0 = 없음) · hm_mc int32: 이 임신이 끝나는 남은 스텝 문턱(0 = 유산 정해짐 없음)
- hm_lact int32: 출산 뒤 젖이 나오는 남은 스텝 · hm_lsuck int32: 마지막으로 젖을 물린 뒤 "최근" 남은 스텝
- hm_hold int32: 든 아기 칸 + 1 · hm_by int32: 나를 든 개체 칸 + 1(0 = 안 들림)
- hm_gp int64 × 4: 조부모 id(−1) · hm_F float32: 근친 계수(0)
- (뼈대가 선언한 칸) hm_suck · hm_birth · hm_inf — 이 파일이 매 스텝 채운다. hm_prl(호르몬 가지)이 0보다 크면 젖 조건에 읽는다.

## 한계 · 임시 (설정 칸 주석에도)
- 쉬는 대사 어림 RMR = 기초대사 P_BASAL × hm_met × (1 + hum_rmr_brain). 계절 배율 · 개체별 뇌 값은 안 넣는다(저장 상태만으로 셈해 이어 돌리기가 같아야 해서).
- 임신 · 젖 합성 손실은 L_BASAL(열로 사라짐)에 적는다.
- 근친: 유전체가 한 벌이라 실제 원인(열성 해로운 대립유전자)을 직접 셈하지 않고 근친 계수에 비례한 사망 위험으로 대신한다. 근친 계수는 부모–자식 · 남매 · 의붓남매 · 조부모를 나눈 사이만 본다.
- 몸 가지의 `fertility()`(번식 창 곱)와의 이음: `# 이음:` 주석 자리(kernels.process_births)에서 수유 잉태 확률에 곱한다.
"""
import numpy as np

from . import human

# ---- hum_p 번식 구간(40 ~ 69)의 칸 번호 ----
_B = human.HU_REPRO0
(HU_PREG_ON, HU_GEST, HU_PREG_LOSS, HU_PREG_SLOW, HU_MISCARRY, HU_MISC_HIT, HU_PREG_STARVE,
 HU_TRI1, HU_TRI2, HU_TRI3, HU_RMR_BRAIN) = range(_B, _B + 11)
(HU_CARRY_ON, HU_WALK, HU_INFANT_SPD, HU_CARRY_AGE, HU_CARRY_REACH, HU_INFANT_LOAD, HU_DROP_WOUND) = range(_B + 11, _B + 18)
(HU_LACT_ON, HU_WEAN, HU_DRY, HU_LACT_PRL, HU_MILK1, HU_MILK2, HU_MILK_SWITCH, HU_MILK_LOSS, HU_LACT_AMEN) = range(_B + 18, _B + 27)
(HU_INBREED_ON, HU_INBREED_K, HU_INBREED_AGE) = range(_B + 27, _B + 30)
HU_REPRO_USED_END = _B + 30      # 이 뒤로 번식 구간 끝(human.HU_REPRO_END)까지는 예비(지금은 꽉 참 — 더할 칸은 아래 덧구간 human.HU_REPRO2_0 ~)
HU_FECUND_GENE, HU_FECUND_EXP = human.HU_REPRO2_0, human.HU_REPRO2_0 + 1     # 잉태 확률 유전 형질(hum_fecund_gene): 유전자 칸 번호 + 1(0 = 안 씀) · 주기당 → 스텝당 지수(365.25 ÷ (주기 일수 × 한 해 스텝 수))
HU_BIRTH_DEATH = human.HU_REPRO2_0 + 2                                        # 출산 때 어미 사망 확률(hum_birth_death · 0 = 안 씀)
assert HU_REPRO_USED_END <= human.HU_REPRO_END

# ---- 통계 누계 hm_rtot(세계 배열 · 저장 안 함 · float64) 칸(HRT_*). World.summary가 창 안의 변화로 낸다 ----
(HRT_CONCEIVE, HRT_BIRTH, HRT_MISC_BASE, HRT_MISC_HIT, HRT_MISC_STARVE, HRT_MOM_DIED, HRT_MILK, HRT_INBRED_DEATH, HRT_GEST_LOSS, HRT_MILK_LOSS,
 HRT_FATE_MISC) = range(11)
HRT_BIRTH_DEATH = 11     # 출산 때 죽은 어미 수(hum_birth_death)
N_HRT = 12


CYCLE_DAYS = 29.5      # 월경 주기(일)


def pack(cfg, p) -> None:
    """hum_p의 번식 구간(40 ~ 69)을 채운다. 시간 설정은 년 → 스텝(human.years)."""
    p[human.HU_JUV_SOLID] = float(bool(cfg.hum_juv_solid))       # 하위 스위치와 무관(먹기 커널이 읽는다)
    p[human.HU_BIRTH_GIFT] = cfg.hum_birth_gift if cfg.hum_preg else 0.0
    # 주기당 잉태 확률 → 스텝당: 한 스텝 = 365.25 ÷ (한 해 스텝 수) 일, 주기 = CYCLE_DAYS일. 1이면 안 씀(옛) — 칸은 0으로 둔다(기본 설정이면 hum_p가 0 그대로)
    p[human.HU_FECUND] = 0.0 if cfg.hum_fecund >= 1.0 else 1.0 - (1.0 - cfg.hum_fecund) ** (365.25 / (CYCLE_DAYS * human.years(cfg, 1.0)))
    if cfg.hum_fecund_gene:
        from . import brain2     # 지연 import(brain2가 kernels를 거쳐 이 파일을 먼저 불러온다)
        p[HU_FECUND_GENE] = float(brain2.block_table(cfg, True)["fecund"][0] + 1)
        p[HU_FECUND_EXP] = 365.25 / (CYCLE_DAYS * human.years(cfg, 1.0))
    if not (cfg.hum_preg or cfg.hum_carry_infant or cfg.hum_lact or cfg.hum_inbreed):
        return          # 하위 스위치가 모두 꺼졌으면 번식 구간은 0 그대로(켜면 set_config가 다시 싣는다)

    def y(v):
        return human.years(cfg, v)
    p[HU_PREG_ON] = float(bool(cfg.hum_preg))
    p[HU_GEST] = float(max(1, round(y(cfg.hum_gest_y))))
    p[HU_PREG_LOSS] = cfg.hum_preg_loss
    p[HU_PREG_SLOW] = cfg.hum_preg_slow
    p[HU_MISCARRY] = cfg.hum_miscarry
    p[HU_MISC_HIT] = cfg.hum_miscarry_hit
    p[HU_PREG_STARVE] = cfg.hum_preg_starve
    p[HU_TRI1], p[HU_TRI2], p[HU_TRI3] = cfg.hum_tri1, cfg.hum_tri2, cfg.hum_tri3
    p[HU_RMR_BRAIN] = cfg.hum_rmr_brain
    p[HU_BIRTH_DEATH] = cfg.hum_birth_death
    p[HU_CARRY_ON] = float(bool(cfg.hum_carry_infant))
    p[HU_WALK] = float(round(y(cfg.hum_walk_y)))
    p[HU_INFANT_SPD] = cfg.hum_infant_spd
    p[HU_CARRY_AGE] = float(round(y(cfg.hum_carry_y)))
    p[HU_CARRY_REACH] = cfg.hum_touch_r
    p[HU_INFANT_LOAD] = cfg.hum_infant_load
    p[HU_DROP_WOUND] = cfg.hum_drop_wound
    p[HU_LACT_ON] = float(bool(cfg.hum_lact))
    p[HU_WEAN] = float(round(y(cfg.hum_wean_y)))
    p[HU_DRY] = float(max(1, round(y(cfg.hum_dry_y))))
    p[HU_LACT_PRL] = cfg.hum_lact_prl
    p[HU_MILK1], p[HU_MILK2] = cfg.hum_milk, cfg.hum_milk2
    p[HU_MILK_SWITCH] = float(round(y(cfg.hum_milk_switch_y)))
    p[HU_MILK_LOSS] = cfg.hum_milk_loss
    p[HU_LACT_AMEN] = cfg.hum_lact_amen
    p[HU_INBREED_ON] = float(bool(cfg.hum_inbreed))
    p[HU_INBREED_K] = cfg.hum_inbreed_k
    p[HU_INBREED_AGE] = float(max(1, round(y(cfg.hum_inbreed_age_y))))


def lact_fert(hu, s) -> np.ndarray:
    """수유 중 번식력 곱(개체마다 · 1 = 영향 없음): 지난 hum_dry_y 안에 젖을 물렸으면(hm_lsuck > 0) 1 − hum_lact_amen. 수유 스위치가 꺼졌으면 늘 1.
    커널(process_births)의 잉태 문턱이 같은 규칙을 쓴다. 몸 가지의 fertility()와는 곱으로 잇는다."""
    f = np.ones(s.alive.shape[0], dtype=np.float64)
    if hu[human.HU_ON] != 0.0 and hu[HU_LACT_ON] != 0.0:
        f[s.hm_lsuck > 0] = 1.0 - hu[HU_LACT_AMEN]
    return f


def step(t, s, hu, fp, ip) -> None:
    """스텝 머리(human_body.step 바로 아래) 곱 칸 단계 — 저장된 상태에서 매 스텝 다시 셈한다.
    ① 안김이 켜져 있으면 갓난이(나이 < hum_walk_y)의 속도 상한 × hum_infant_spd ② 임신이 켜져 있으면 임신 중인 어미의 속도 상한 ×
    (1 − hum_preg_slow × 진행도가 2/3를 넘은 몫(0 ~ 1)). 곱 칸 hm_spd에 *= 로만 넣는다."""
    if hu[HU_CARRY_ON] != 0.0:
        inf = s.alive & (s.age < hu[HU_WALK])
        if inf.any():
            s.hm_spd[inf] *= hu[HU_INFANT_SPD]
    if hu[HU_PREG_ON] != 0.0:
        mom = np.flatnonzero(s.alive & (s.hm_link > 0))
        if mom.size:
            fet = s.hm_link[mom].astype(np.int64) - 1
            ok = (s.hm_gest[fet] > 0) & (s.hm_mom[fet] == s.ids[mom]) & ~s.alive[fet]
            mom, fet = mom[ok], fet[ok]
            if mom.size:
                g = hu[HU_GEST]
                prog = 1.0 - s.hm_gest[fet].astype(np.float64) / g            # 0 → 1
                late = np.clip((prog - 2.0 / 3.0) * 3.0, 0.0, 1.0)             # 2/3를 넘은 몫 0 → 1
                s.hm_spd[mom] *= 1.0 - hu[HU_PREG_SLOW] * late


def stats(s, hu) -> dict:
    """지금 상태에서 센 번식 통계(누계 아님): hm_preg_n(임신 중인 태아 수) · hm_held_n(들린 아기 수) · hm_F_mean(근친 계수가 0보다 큰 산 개체의 평균, 없으면 키 생략) · hm_fecund_mean · hm_fecund_sd(hum_fecund_gene이 켜졌을 때 산 암컷의 잉태 확률 유전자 평균 · 표준편차)."""
    out = {}
    if hu[HU_PREG_ON] != 0.0:
        out["hm_preg_n"] = int(((s.hm_gest > 0) & ~s.alive).sum())
    if hu[HU_CARRY_ON] != 0.0:
        out["hm_held_n"] = int((s.alive & (s.hm_by > 0)).sum())
    if hu[HU_INBREED_ON] != 0.0:
        m = s.alive & (s.hm_F > 0)
        if m.any():
            out["hm_F_mean"] = float(s.hm_F[m].mean())
    gc = int(hu[HU_FECUND_GENE]) - 1
    if gc >= 0:
        m = s.alive & (s.sex != 2)          # 산 암컷(무성 세계는 모두) — 수컷의 값은 번식 루프가 안 읽는다
        if m.any():
            g = s.b2g[m, gc].astype(np.float64)
            out["hm_fecund_mean"] = float(g.mean())
            out["hm_fecund_sd"] = float(g.std())
    return out


def release_all(s, preg: bool = True, carry: bool = True) -> None:
    """장치를 끌 때(World.set_config): 태아 칸을 모두 비우고(저장고 에너지는 L_LOST — 장부 칸 5) 든 아기를 모두 내려놓는다. 켜져 있던 것만 부른다."""
    if preg:
        fet = np.flatnonzero((s.hm_gest > 0) & ~s.alive)
        if fet.size:
            s.ledger[5] += float(s.energy[fet].sum())       # kernels.L_LOST
            mom = s.hm_link[fet].astype(np.int64) - 1
            for j, m in zip(fet.tolist(), mom.tolist()):
                if m >= 0 and s.hm_link[m] == j + 1:
                    s.hm_link[m] = 0
            s.energy[fet] = 0.0
            s.egg_t[fet] = 0
            s.hm_gest[fet] = 0
            s.hm_mc[fet] = 0
            s.hm_link[fet] = 0
            s.hm_mom[fet] = -1
    if carry:
        s.hm_hold[:] = 0
        s.hm_by[:] = 0
