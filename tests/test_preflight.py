"""판 띄우기 전 자동 검사(preflight)의 시험.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_preflight.py
    KK_PREFLIGHT_RUN=<실행 폴더> python3 -m pytest -q tests/test_preflight.py -k d_arm      # 판 직전에 돌리는 시험

test_d_arm_passes_preflight는 환경 변수 KK_PREFLIGHT_RUN(실행 폴더 경로 · 팔은 KK_PREFLIGHT_ARM 또는 폴더 이름 d-<팔>)이 있을 때만 돈다.
"""
import copy
import os
import sys
from pathlib import Path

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
B2G_SETS = ["am_out.strike.fear=2.0", "am_out.fwd.fear=1.0", "am_out.back.fear=1.0", "am_out.left.fear=1.0", "am_out.right.fear=1.0",
            "hp_out.strike.aver=2.0", "hp_out.fwd.aver=1.0", "hp_out.strike.fam=0.5", "soc_out.strike=1.0", "soc_out.fwd=0.5",
            "ctx_gain=default", "ctx_prune=default", "ctx_wm_m=draw"]
EVO_SETS = ["mut_model=1", "sex_enabled=1", "orn_enabled=1", "mate_choice=1", "contest_enabled=1", "neutral_n=16", "male_cost=0.3"]
HUM_SETS = ["human_enabled=1", "hum_horm_enabled=1",
            "hum_growth=1", "hum_fertile=1", "hum_senesce=1", "hum_muscle=1", "hum_wound=1",
            "hum_preg=1", "hum_carry_infant=1", "hum_lact=1", "hum_inbreed=1",
            "hum_day=1", "hum_temp=1", "hum_disease=1", "hum_nutri=1",
            "hum_store=1", "hum_biggame=1", "hum_patchy=1", "hum_life_stat=1"]
B2G_FIXED = B2G_SETS + ["am_flee=default"]      # arms.sh에는 없다: v17 이상 체크포인트(am_flee 칸이 있고 0)에서 갈라 따면 이것 없이는 산 개체의 물러나기 세기가 0인 채다
BASE_ON = ["carry_enabled=1", "prey_enabled=1"]      # 바탕 체크포인트(ON-s12)가 이미 켜 둔 것 가운데 인간 재료가 기대는 장치(안김 = 들기 · 큰 사냥감 = 사냥감)
ARM_ON = BASE_ON + ENV_SETS + BRAIN_SETS + EVO_SETS + HUM_SETS

BASE_PRESETS = ("stage4", "conflict", "brain2_hipp")       # 체크포인트가 이미 켜 둔 몸 · 뇌 틀(편도체 · 해마)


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
    assert {"뇌 바탕", "기억", "배움", "사회", "인간 재료", "진화", "환경"} <= groups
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
        pf.check_config(cfg, "off")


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
    assert {"am_out", "hp_out", "soc_out", "ctx_gain", "ctx_prune", "ctx_wm_m"} <= blocks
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
    assert pf.main([str(tmp_path)]) == 0
    assert capsys.readouterr().out.startswith("preflight 통과: ")
    # 설정이 꺼진 실행 폴더는 문제를 한 줄씩 찍고 1
    bad = small(*BASE_PRESETS)
    w = World(bad)
    ckpt.save(w, tmp_path / "bad" / "checkpoints")
    assert pf.main([str(tmp_path / "bad")]) == 1
    out = capsys.readouterr().out
    assert "기억: brain2_replay 꺼짐" in out and "사회: brain2_soc 꺼짐" in out


def test_cli_off_arm_is_skipped(world, tmp_path, capsys):
    run = tmp_path / "d-off"
    ckpt.save(World(small(*BASE_PRESETS)), run / "checkpoints")
    assert pf.main([str(run)]) == 0                       # 폴더 이름이 d-off면 검사하지 않는다
    assert "건너뜀" in capsys.readouterr().out
    assert pf.main([str(run), "--arm", "brain"]) == 1     # 팔을 지정하면 검사한다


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
    assert pf.main(argv(ARM_ON, B2G_SETS)) == 1
    assert "배움: 유전자 am_flee" in capsys.readouterr().out
    assert pf.main(argv(ARM_ON, B2G_FIXED)) == 0
    assert capsys.readouterr().out.strip().startswith("preflight 통과")
    # --b2g-set이 빠지면 산 개체의 그 칸이 0인 채 — 설정이 맞아도 실패
    assert pf.main(argv(ARM_ON, [])) == 1
    out = capsys.readouterr().out
    assert "유전자 ctx_wm_m" in out and "유전자 soc_out.strike" in out
    # 학습률 하나가 0이면 실패
    assert pf.main(argv([s for s in ARM_ON if not s.startswith("brain2_ctx_eta_floor")] + ["brain2_ctx_eta_floor=0"], B2G_FIXED)) == 1
    assert "배움: brain2_ctx_eta_floor = 0" in capsys.readouterr().out


def test_n_items_counts_rows_and_active_genes():
    cfg = on_cfg()
    assert pf.n_items(cfg, "on", genes=False) == len(pf.config_rows("on"))
    assert pf.n_items(cfg, "on") == len(pf.config_rows("on")) + len(pf.GENE_ROWS)
    d = Config()                                                          # 장치가 꺼져 있으면 그 유전자 줄은 안 센다
    assert pf.n_items(d, "on") == len(pf.config_rows("on")) + sum(1 for r in pf.GENE_ROWS if getattr(d, r.when))
    assert pf.n_items(d, "on") < pf.n_items(cfg, "on")


# ----------------------------------------------------------------------------- 판 직전 시험
def test_d_arm_passes_preflight():
    """KK_PREFLIGHT_RUN(실행 폴더)이 있으면 그 판의 설정 · 가장 새 체크포인트를 검사해 문제 0을 단언한다. 없으면 건너뛴다."""
    run = os.environ.get("KK_PREFLIGHT_RUN")
    if not run:
        pytest.skip("KK_PREFLIGHT_RUN(실행 폴더)이 없다 — 판 띄우기 직전에만 돈다")
    run = Path(run)
    arm = os.environ.get("KK_PREFLIGHT_ARM") or pf._infer_arm(run) or "on"
    if arm == "off":
        pytest.skip("끔 팔은 검사 대상이 아니다")
    ck = pf._latest_ckpt(run)
    problems = pf.check_config(ckpt.read_config(ck), arm) + pf.check_genes(ck, arm)
    cfg_json = run / "config.json"
    if cfg_json.exists():
        problems += [p for p in pf.check_config(Config.load(cfg_json), arm) if p not in problems]
    assert problems == [], "preflight 실패:\n" + "\n".join(problems)
