"""판 띄우기 전 자동 검사(preflight)의 시험.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_preflight.py
    KK_PREFLIGHT_RUN=<실행 폴더> python3 -m pytest -q tests/test_preflight.py -k d_arm      # 판 직전에 돌리는 시험

test_d_arm_passes_preflight는 환경 변수 KK_PREFLIGHT_RUN(실행 폴더 경로 · 팔은 KK_PREFLIGHT_ARM 또는 폴더 이름 d-<팔>)이 있을 때만 돈다.
"""
import copy
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import preflight as pf  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

# ---- 켬 팔 설정: 팔 설정 묶음 arms.sh의 ENV_SETS · BRAIN_SETS · EVO_SETS · HUM_SETS와 같은 값(+ 호르몬 가지를 합친 뒤 켜질 hum_horm_enabled) ----
ENV_SETS = ["attack_damage=0.2", "juv_enabled=1"]
BRAIN_SETS = ["brain2_soc=1", "brain2_soc_out_strike=1.0", "brain2_soc_out_fwd=0.5", "brain2_ctx_w3=1", "brain2_ctx_eta_floor=0.005",
              "brain2_ctx_inh=1", "brain2_ctx_nm=1", "brain2_ctx_wmg=1", "brain2_ctx_prune=1", "brain2_ctx_mig=1", "perturb_sigma=0",
              "brain2_cb=1", "brain2_replay=1", "brain2_place=1", "brain2_sr=1", "brain2_gate_pfc_learn=1", "brain2_fear_dir=1",
              "brain2_gate_elig_lambda=0.8", "brain2_amyg_ph_now=0.5"]
BRAIN_SETS += ["brain2_place_ctx=0.5", "brain2_sr_gain=0.5"]     # arms.sh에는 아직 없다(값 미정 · 시험용 값): 위치 어림 · 이어짐 지도의 출력이 0이면 회로가 켜져도 안 닿는다 — 다음 바탕에서 값을 정해 싣는다
B2G_SETS = ["am_out.strike.fear=2.0", "am_out.fwd.fear=1.0", "am_out.back.fear=1.0", "am_out.left.fear=1.0", "am_out.right.fear=1.0",
            "hp_out.strike.aver=2.0", "hp_out.fwd.aver=1.0", "hp_out.strike.fam=0.5", "hp_out.fwd.like=-1.0", "soc_out.strike=1.0", "soc_out.fwd=0.5",
            "ctx_gain=default", "ctx_prune=default", "ctx_wm_m=draw"]
EVO_SETS = ["mut_model=1", "sex_enabled=1", "orn_enabled=1", "mate_choice=1", "contest_enabled=1", "neutral_n=16", "male_cost=0.3"]
HUM_SETS = ["human_enabled=1", "hum_horm_enabled=1",
            "hum_growth=1", "hum_fertile=1", "hum_senesce=1", "hum_muscle=1", "hum_wound=1",
            "hum_preg=1", "hum_carry_infant=1", "hum_lact=1", "hum_inbreed=1",
            "hum_day=1", "hum_temp=1", "hum_disease=1", "hum_nutri=1",
            "hum_biggame=1", "hum_patchy=1", "hum_life_stat=1"]
# 사람 값(두 팔 공통 · 사람 실측): 판을 가를 때 --set으로 싣는 값
HUMVAL_SETS = ["hum_fecund=0.22", "hum_puberty_y=14.8", "hum_subfec_y=5", "hum_subfec_lo=0.15", "hum_nut_death=0",
               "hum_env_inf_y=5.4", "hum_imm_tau_y=0.1", "hum_sick_y=0.0238", "hum_sick_cfr=0.002", "hum_sick_inf_mult=32.5",
               "hum_sick_juv_y=0", "hum_sick_hunger=8.7", "hum_juv_solid=1", "hum_orexin=0.22", "hum_walk_exp=0.17", "body_jaw_reflex=0.9",
               "brain_cost=0.00252", "synapse_cost=0.000252", "brain_activity_cost=0.00084", "max_age=12000",
               "season_period=141", "winter_len=42", "autumn_len=14", "pred_solo_max=6", "pred_pack_max=6",
               "vision_range=32", "body_orient_hit=1", "brain2_hipp_aver_free=1"]
# 끔 팔: 켬 팔에서 뇌 회로만 끄고 해마 출력 유전자의 변이를 묶은 것(진화 · 암수 · 중립 표지 · 몸 · 환경 재료는 그대로)
OFF_SETS = ["brain2_soc=0", "brain2_soc_out_strike=0", "brain2_soc_out_fwd=0", "brain2_ctx_w3=0", "brain2_ctx_eta_floor=0",
            "brain2_ctx_inh=0", "brain2_ctx_nm=0", "brain2_ctx_wmg=0", "brain2_ctx_prune=0", "brain2_ctx_mig=0",
            "brain2_cb=0", "brain2_replay=0", "brain2_place=0", "brain2_sr=0", "brain2_gate_pfc_learn=0", "brain2_fear_dir=0",
            "brain2_gate_elig_lambda=0", "brain2_amyg_ph_now=0", "brain2_hipp_out_lock=1"]
OFF_B2G = ["hp_out.strike.aver=0", "hp_out.fwd.aver=0", "hp_out.strike.fam=0", "hp_out.fwd.like=0"]
B2G_FIXED = B2G_SETS + ["sr_gain.0=0.5", "am_flee=default"]      # arms.sh에는 없다: v17 이상 체크포인트(am_flee 칸이 있고 0)에서 갈라 따면 이것 없이는 산 개체의 물러나기 세기가 0인 채다
BASE_ON = ["carry_enabled=1", "prey_enabled=1", "season_enabled=1"]      # 바탕 체크포인트(ON-s12)가 이미 켜 둔 것 가운데 인간 재료 · 사람 값이 기대는 장치(안김 = 들기 · 큰 사냥감 = 사냥감 · 가을 = 계절)
ARM_ON = BASE_ON + ENV_SETS + BRAIN_SETS + EVO_SETS + HUM_SETS + HUMVAL_SETS
ARM_OFF = ARM_ON + OFF_SETS

BASE_PRESETS = ("stage4", "conflict", "brain2_hipp")       # 체크포인트가 이미 켜 둔 몸 · 뇌 틀(편도체 · 해마)


# 시험 세계는 상구 · 말 회로가 꺼져 있다 — 꺼진 회로 검사를 지나려면 까닭을 적는다(띄우기 스크립트의 --off-why와 같은 꼴)
WHY = ["--off-why", "brain2_sc=시험 세계", "--off-why", "brain2_lang=시험 세계"]


def main(argv):
    return pf.main(list(argv) + WHY)


def on_cfg(extra=()) -> Config:
    """켬 팔 설정(작은 세계 위). 작은 세계가 돌릴 수 있는 뇌 틀 위에 팔 설정을 덧씌운다."""
    return small(*BASE_PRESETS).with_overrides(list(ARM_ON) + list(extra))


def tweak(cfg: Config, key: str, value) -> Config:
    """검증 없이 한 칸만 바꾼 사본(검사는 읽기만 하므로 "꺼진 설정"도 만들 수 있게)."""
    c = copy.copy(cfg)
    object.__setattr__(c, key, value)
    return c


def bad_value(row: pf.Row, cfg: Config):
    cur = getattr(cfg, row.key)
    if row.kind == "on":
        return False
    if row.kind == "off":
        return True
    if row.kind == "nz":
        return 0 if isinstance(cur, int) and not isinstance(cur, bool) else 0.0
    if row.kind == "eq":
        return 0 if row.want else 1
    if row.kind == "zero":
        return 0.5
    raise AssertionError(row.kind)


# ----------------------------------------------------------------------------- 설정 검사
def test_default_config_fails_in_every_group():
    p = pf.check_config(Config())
    assert len(p) >= 20
    groups = {line.split(":")[0] for line in p}
    assert {"뇌 바탕", "기억", "배움", "사회", "인간 재료", "사람 값", "진화", "환경"} <= groups
    assert "기억: brain2_replay 꺼짐" in p
    assert "인간 재료: hum_horm_enabled 꺼짐" in p


def test_all_table_keys_exist_in_config():
    names = set(Config().to_dict())
    assert {r.key for r in pf.CONFIG_ROWS} <= names
    assert {r.when for r in pf.GENE_ROWS} <= names
    assert all(r.arms and set(r.arms) <= set(pf.ALL) for r in pf.CONFIG_ROWS + pf.GENE_ROWS)


def test_on_arm_config_passes():
    assert pf.check_config(on_cfg()) == []


@pytest.mark.parametrize("row", [r for r in pf.CONFIG_ROWS if "on" in r.arms], ids=lambda r: r.key)
def test_each_switch_or_rate_zeroed_is_reported(row):
    cfg = on_cfg()
    p = pf.check_config(tweak(cfg, row.key, bad_value(row, cfg)))
    assert len(p) == 1 and row.key in p[0] and p[0].startswith(row.group), p


def test_message_format():
    cfg = on_cfg()
    assert pf.check_config(tweak(cfg, "brain2_ctx_eta_floor", 0.0)) == ["배움: brain2_ctx_eta_floor = 0"]
    assert pf.check_config(tweak(cfg, "brain2_replay", False)) == ["기억: brain2_replay 꺼짐"]


def test_arm_profiles_skip_groups():
    cfg = on_cfg()
    no_hum = tweak(tweak(cfg, "human_enabled", False), "hum_horm_enabled", False)
    assert pf.check_config(no_hum, "on") != []
    assert pf.check_config(no_hum, "nohum") == []                       # 인간 재료만 뺀 팔은 인간 재료를 안 본다
    brain_only = tweak(tweak(no_hum, "sex_enabled", False), "mut_model", 0)
    assert pf.check_config(brain_only, "brain") == []                   # 뇌 팔은 진화도 안 본다
    assert pf.check_config(brain_only, "nohum") != []
    with pytest.raises(ValueError):
        pf.check_config(cfg, "none")


def test_off_arm_needs_materials_on_and_circuits_off():
    """끔 팔: 몸 · 환경 재료 · 사람 값 · 진화는 켬 팔과 같아야 하고, 뇌 회로는 꺼져 있고 해마 출력 유전자의 변이는 묶여 있어야 한다."""
    on = on_cfg()
    p = pf.check_config(on, "off")                                      # 켬 팔 설정 그대로는 끔 팔이 아니다
    assert p and all(line.startswith("끔 팔:") for line in p)
    assert "끔 팔: brain2_replay 켜짐 (이 팔은 꺼져 있어야)" in p and "끔 팔: brain2_hipp_out_lock 꺼짐" in p
    off = on_cfg(OFF_SETS)
    assert pf.check_config(off, "off") == []
    assert pf.check_config(off, "on") != []
    assert pf.check_config(tweak(off, "hum_fecund", 1.0), "off") == ["사람 값: hum_fecund = 1 (이 팔은 0.22)"]
    assert pf.check_config(tweak(off, "hum_disease", False), "off") == ["인간 재료: hum_disease 꺼짐"]
    assert pf.check_config(tweak(off, "sex_enabled", False), "off") == ["진화: sex_enabled 꺼짐"]
    assert pf.check_config(tweak(off, "mut_model", 0), "off") == ["진화: mut_model = 0 (이 팔은 1)"]      # 진화는 끔 팔에도 켜져 있어야 한다
    assert pf.check_config(tweak(on, "brain2_hipp_out_lock", True), "on") == ["진화: brain2_hipp_out_lock 켜짐 (이 팔은 꺼져 있어야)"]


@pytest.mark.parametrize("row", [r for r in pf.CONFIG_ROWS if "off" in r.arms], ids=lambda r: r.key)
def test_off_arm_each_row_is_reported(row):
    cfg = on_cfg(OFF_SETS)
    p = pf.check_config(tweak(cfg, row.key, bad_value(row, cfg)), "off")
    assert len(p) == 1 and row.key in p[0] and p[0].startswith(row.group), p


# ----------------------------------------------------------------------------- 유전자 검사
@pytest.fixture(scope="module")
def world():
    w = World(on_cfg())
    w.set_b2g(B2G_SETS)                  # 팔이 갈래 때 하는 일
    return w


def test_genes_written_world_passes(world):
    assert pf.check_genes(world) == []


def test_genes_zeroed_world_reports_each_block(world):
    w = copy.copy(world)
    w.s = world.s._replace(b2g=world.s.b2g.copy())
    sel_all = {}
    for key in ("am_out", "hp_out", "soc_out", "ctx_gain", "ctx_prune", "ctx_wm_m"):
        _, sel, _, _ = b2.resolve_gene_key(w.cfg, key)
        w.s.b2g[:, sel] = 0.0
        sel_all[key] = sel
    p = pf.check_genes(w)
    blocks = {line.split("유전자 ")[1].split(".")[0].split(" ")[0] for line in p}
    assert {"am_out", "hp_out", "ctx_gain", "ctx_prune", "ctx_wm_m"} <= blocks
    assert all("0마리" in line for line in p)
    # 산 개체가 있는 칸만 센다: 죽은 칸이 0이어도 문제가 아니고, 산 개체 한 마리라도 0이 아니면 통과
    w2 = copy.copy(w)
    w2.s = w.s._replace(b2g=w.s.b2g.copy())
    j = int(np.flatnonzero(w2.s.alive)[0])
    for sel in sel_all.values():
        w2.s.b2g[j, sel] = 0.5
    assert [line for line in pf.check_genes(w2) if "am_out" in line or "ctx_wm_m" in line] == []


def test_genes_ignores_switch_that_is_off(world):
    w = copy.copy(world)
    w.cfg = tweak(world.cfg, "brain2_soc", False)
    w.s = world.s._replace(b2g=world.s.b2g.copy())
    _, sel, _, _ = b2.resolve_gene_key(w.cfg, "soc_out")
    w.s.b2g[:, sel] = 0.0
    assert [line for line in pf.check_genes(w) if "soc_out" in line] == []       # 꺼진 장치의 칸은 설정 검사가 잡는다


def test_genes_from_checkpoint_file_and_run_dir(world, tmp_path):
    ckpt.save(world, tmp_path / "checkpoints")
    npz = ckpt.latest(tmp_path / "checkpoints")
    assert pf.check_genes(npz) == [] and pf.check_genes(tmp_path) == []
    with np.load(npz) as z:
        arrays = {kk: z[kk] for kk in z.files}
    _, sel, _, _ = b2.resolve_gene_key(world.cfg, "ctx_wm_m")
    arrays["b2g"][:, sel] = 0.0
    zero = tmp_path / "z" / "checkpoints"
    zero.mkdir(parents=True)
    with open(zero / npz.name, "wb") as f:
        np.savez(f, **arrays)
    (zero / npz.name).with_suffix(".json").write_text(npz.with_suffix(".json").read_text())
    p = pf.check_genes(zero / npz.name)
    assert len(p) == 1 and "ctx_wm_m" in p[0]


# ----------------------------------------------------------------------------- 명령줄
def test_cli_run_dir_pass_and_fail(world, tmp_path, capsys):
    ckpt.save(world, tmp_path / "checkpoints")
    world.cfg.save(tmp_path / "config.json") if hasattr(world.cfg, "save") else None
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out.startswith("preflight 통과: ")
    # 설정이 꺼진 실행 폴더는 문제를 한 줄씩 찍고 1
    bad = small(*BASE_PRESETS)
    w = World(bad)
    ckpt.save(w, tmp_path / "bad" / "checkpoints")
    assert main([str(tmp_path / "bad")]) == 1
    out = capsys.readouterr().out
    assert "기억: brain2_replay 꺼짐" in out and "사회: brain2_soc 꺼짐" in out


def test_cli_off_arm_is_checked(world, tmp_path, capsys):
    """폴더 이름이 d-off면 끔 팔로 검사한다: 켬 팔 세계를 그대로 두면 실패, 끔 묶음 + 해마 출력 유전자 0이면 통과."""
    run = tmp_path / "d-off"
    ckpt.save(world, run / "checkpoints")
    assert main([str(run)]) == 1
    out = capsys.readouterr().out
    assert "끔 팔: brain2_soc 켜짐" in out and "끔 팔: 유전자 hp_out.strike.aver" in out
    npz = ckpt.latest(run / "checkpoints")

    def argv(b2g):
        return ["--from", str(npz), "--arm", "off"] + [a for s in OFF_SETS for a in ("--set", s)] + [a for s in b2g for a in ("--b2g-set", s)]

    assert main(argv([])) == 1                         # 설정만 끄면 산 개체의 해마 출력 유전자가 남는다
    out = capsys.readouterr().out
    assert "끔 팔: 유전자 hp_out.fwd.aver" in out and "켜짐" not in out
    assert main(argv(OFF_B2G)) == 0
    assert capsys.readouterr().out.strip().startswith("preflight 통과")


def test_off_arm_unborn_slots_must_be_zero_too(world):
    """태아 칸(alive False · egg_t −1)에 해마 출력 값이 남으면 끔 팔 검사가 잡는다 — set_b2g가 그 칸까지 0으로 쓰면 통과(12/04: 태아 18칸이 140년 뒤 2 ~ 5%로 퍼짐)."""
    s = world.s
    g0, e0 = s.b2g.copy(), s.egg_t.copy()
    try:
        a = np.flatnonzero(s.alive)
        j = int(np.flatnonzero(~s.alive & (s.egg_t == 0))[0])
        s.b2g[j] = s.b2g[a[0]]                              # 켬 값을 지닌 태아
        s.egg_t[j] = -1
        for key in pf.OFF_ZERO_GENES:
            _, sel, _, _ = b2.resolve_gene_key(world.cfg, key)
            s.b2g[np.ix_(a, sel)] = 0.0                     # 산 개체만 0(옛 set_b2g가 하던 일)
        p = [line for line in pf.check_genes(world, "off") if line.startswith("끔 팔")]
        assert len(p) == len(pf.OFF_ZERO_GENES) and all("태아 · 알 칸 1개" in line for line in p), p
        world.set_b2g(OFF_B2G)
        assert [line for line in pf.check_genes(world, "off") if line.startswith("끔 팔")] == []
    finally:
        s.b2g[:] = g0
        s.egg_t[:] = e0


def test_cli_dry_branch_matches_arm_sets(tmp_path, capsys):
    """갈래를 따기 전 마른 검사: 바탕 체크포인트 + 팔 설정 + --b2g-set. 팔 설정이 빠지면 실패한다."""
    base = World(small(*BASE_PRESETS))
    ckpt.save(base, tmp_path / "base" / "checkpoints")
    npz = ckpt.latest(tmp_path / "base" / "checkpoints")
    # 옛 체크포인트처럼: 갈래로는 안 채워지는 칸(이득 · 가지치기 · 작업 기억 이득 · 두려움 방향)을 0으로 비운다
    with np.load(npz) as z:
        arrays = {kk: z[kk] for kk in z.files}
    for key in ("ctx_gain", "ctx_prune", "ctx_wm_m", "am_flee", "hp_out", "soc_out"):
        _, sel, _, _ = b2.resolve_gene_key(base.cfg, key)
        arrays["b2g"][:, sel] = 0.0
    with open(npz, "wb") as f:
        np.savez(f, **arrays)

    def argv(sets, b2g):
        return ["--from", str(npz)] + [a for s in sets for a in ("--set", s)] + [a for s in b2g for a in ("--b2g-set", s)]

    # arms.sh 그대로(am_flee 없음)는 am_flee가 0인 바탕(v17 이상 체크포인트)에서 fear_dir가 산 개체에 안 먹는다 — 검사가 잡는다
    assert main(argv(ARM_ON, B2G_SETS)) == 1
    out = capsys.readouterr().out
    assert "배움: 유전자 am_flee" in out
    assert "기억: 유전자 sr_gain.0" in out      # 설정(--set)만 올리고 유전자는 옛 값 — 유전자 처음 값인 설정의 함정
    assert main(argv(ARM_ON, B2G_FIXED)) == 0
    assert capsys.readouterr().out.strip().startswith("preflight 통과")
    # --b2g-set이 빠지면 산 개체의 그 칸이 0인 채 — 설정이 맞아도 실패
    assert main(argv(ARM_ON, [])) == 1
    out = capsys.readouterr().out
    assert "유전자 ctx_wm_m" in out
    # 학습률 하나가 0이면 실패
    assert main(argv([s for s in ARM_ON if not s.startswith("brain2_ctx_eta_floor")] + ["brain2_ctx_eta_floor=0"], B2G_FIXED)) == 1
    assert "배움: brain2_ctx_eta_floor = 0" in capsys.readouterr().out


def test_n_items_counts_rows_and_active_genes():
    cfg = on_cfg()
    assert pf.n_items(cfg, "on", genes=False) == len(pf.config_rows("on"))
    assert pf.n_items(cfg, "on") == len(pf.config_rows("on")) + len(pf.GENE_ROWS)
    d = Config()                                                          # 장치가 꺼져 있으면 그 유전자 줄은 안 센다
    assert pf.n_items(d, "on") == len(pf.config_rows("on")) + sum(1 for r in pf.GENE_ROWS if getattr(d, r.when))
    assert pf.n_items(d, "on") < pf.n_items(cfg, "on")


# ----------------------------------------------------------------------------- 꺼진 실제 뇌 회로
def test_every_brain2_switch_is_classified():
    """brain2_* 불리언은 회로(REAL_CIRCUITS)거나 회로 아님(NOT_CIRCUIT) 가운데 꼭 한 곳에 — 새 스위치가 검사 밖으로 빠지지 않게."""
    d = Config().to_dict()
    switches = {k for k, v in d.items() if k.startswith("brain2_") and isinstance(v, bool)}
    assert set(pf.REAL_CIRCUITS) | set(pf.NOT_CIRCUIT) == switches
    assert not set(pf.REAL_CIRCUITS) & set(pf.NOT_CIRCUIT)


def test_circuit_off_blocks_unless_reason_given():
    all_on = on_cfg([f"{k}=1" for k in pf.REAL_CIRCUITS])
    assert pf.check_circuits(all_on, "on") == []
    cfg = on_cfg()                                                        # 시험 세계: 상구 · 말 회로 꺼짐
    out = pf.check_circuits(cfg, "on")
    assert [p.split()[2] for p in out] == ["brain2_sc", "brain2_lang"] and all(p.startswith("뇌 회로: ") for p in out)
    assert pf.check_circuits(cfg, "on", {"brain2_sc": "까닭", "brain2_lang": "까닭"}) == []
    assert len(pf.check_circuits(cfg, "on", {"brain2_sc": "까닭"})) == 1
    # 끔 팔: 검사표가 꺼져 있어야 한다고 적은 회로 묶음은 까닭 없이 지나가고, 표에 없는 상구는 끔 팔에서도 막힌다
    off = on_cfg(OFF_SETS)
    assert len(pf.check_circuits(off, "on")) > 2
    assert [p.split()[2] for p in pf.check_circuits(off, "off")] == ["brain2_sc", "brain2_lang"]


def test_cli_off_why(world, tmp_path, capsys):
    ckpt.save(world, tmp_path / "checkpoints")
    assert pf.main([str(tmp_path)]) == 1
    assert "뇌 회로: brain2_sc 꺼짐" in capsys.readouterr().out
    assert pf.main([str(tmp_path)] + WHY) == 0
    for bad in ("brain2_sc=", "vision_range=까닭"):                        # 빈 까닭 · 회로가 아닌 이름
        with pytest.raises(SystemExit):
            pf.main([str(tmp_path), "--off-why", bad])


# ----------------------------------------------------------------------------- 판 직전 시험
def test_d_arm_passes_preflight():
    """KK_PREFLIGHT_RUN(실행 폴더)이 있으면 그 판의 설정 · 가장 새 체크포인트를 검사해 문제 0을 단언한다. 없으면 건너뛴다."""
    run = os.environ.get("KK_PREFLIGHT_RUN")
    if not run:
        pytest.skip("KK_PREFLIGHT_RUN(실행 폴더)이 없다 — 판 띄우기 직전에만 돈다")
    run = Path(run)
    arm = os.environ.get("KK_PREFLIGHT_ARM") or pf._infer_arm(run) or "on"
    ck = pf._latest_ckpt(run)
    problems = pf.check_config(ckpt.read_config(ck), arm) + pf.check_genes(ck, arm)
    cfg_json = run / "config.json"
    if cfg_json.exists():
        problems += [p for p in pf.check_config(Config.load(cfg_json), arm) if p not in problems]
    assert problems == [], "preflight 실패:\n" + "\n".join(problems)


def test_live_problems_fail_only_on_enabled_common_acts(capsys):
    cfg = SimpleNamespace(conflict_enabled=True, social_enabled=False, brain2_lang=False, hum_lact=False, throw_enabled=True)
    counts = {name: 0 for name, _, _ in pf.LIVE_ACTS}
    counts.update({"이동": 3.5, "먹기": 4})
    bad = pf.live_problems(cfg, counts, 200)
    assert len(bad) == 2 and "치기" in bad[0] and "태어남" in bad[1]      # 끈 건네기 · 말하기 · 젖은 안 보고, 드문 던지기 0은 통과
    assert "던지기: 0" in capsys.readouterr().out


def test_live_totals_count_words_outside_the_talk_log_window():
    from kkumteul import brain2_lang as lg
    tot = np.zeros(lg.N_WORDS + 1, dtype=np.int64)
    tot[lg.N_WORDS] = 7
    s = SimpleNamespace(counters=np.zeros(128, np.int64), ledger=np.zeros(32), hm_rtot=np.zeros(16))
    w = SimpleNamespace(s=s, lang_tot=tot, drain_talk=lambda: np.empty(0))   # 기록 창 밖: talk 줄은 없고 낸 낱말은 있다
    assert pf._live_totals(w)["말하기"] == 7


def test_want_list_mismatch_fails():
    cfg = Config()
    assert pf.check_want(cfg, ["conflict_enabled=false"]) == []
    assert len(pf.check_want(cfg, ["conflict_enabled=true"])) == 1


def test_scenes_force_rare_acts_and_fail_when_the_step_skips_one(monkeypatch):
    """켜 둔 던지기 · 치기 · 건네기 · 붙잡기는 장면에서 1번 이상. 던지기 처리가 안 불리면(12/07 버그 꼴) 던지기만 실패한다."""
    from test_combo import ON
    from test_stages import small
    from kkumteul import tool
    from kkumteul.world import World

    def world():
        w = World(small("stage4", "ext", "conflict", "brain2", brain2_hipp=True, init_agents=30, min_agents=5, carry_enabled=True,
                        tool_enabled=True, tool_stone_n=3, tool_stick_n=3, throw_enabled=True, aim_last=True, aim_hand=True,
                        aim_grab=True, **ON))
        w.run(1)
        return w

    w = world()
    assert w.cfg.conflict_enabled and w.cfg.social_enabled
    assert pf.check_scenes(w) == []
    monkeypatch.setattr(tool, "throw_pass", lambda *a: None)
    bad = pf.check_scenes(world())
    assert len(bad) == 1 and "던지기" in bad[0]
