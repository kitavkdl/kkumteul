"""평생 배움 끔(learn_off_frac — kkumteul/learn_off.py).

    python3 -m pytest -q tests/test_learn_off.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import learn_off as lof  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_GIVE, Config  # noqa: E402
from kkumteul.rng import S_LEARN_OFF, u01  # noqa: E402
from kkumteul.world import World  # noqa: E402

STEPS = 600


def cfg(frac: float, **kw) -> Config:
    """배우는 장치를 모두 켠 뇌 2.0 세계(조각들 + 조합 행동 + 말 부위의 평생 배움 + 좋았던 곳 값)."""
    return small("stage4", "conflict", "brain2_lang", aim_mode="on", aim_combo=True, aim_last=True,
                 brain2_gate_elig_lambda=0.8, brain2_ctx_prune=True, brain2_replay_rem=True, brain2_sr_gain=0.5, brain2_place_val=1.0,
                 lang_eta=0.05, lang_hear_eta=0.05, lang_hear_reward=1.0, learn_off_frac=frac, **kw)


# 상태 블록 → 되돌리는 앞 칸 수(None = 블록 전체). go · nogo는 유전자 처음 값이라 따로 본다
ZEROED = {"ctx_slow": None, "v_w": None, "v_e": None, "gate_e": None, "am_w": None, "am_e": None, "am_assoc": None,
          "hp_ca": None, "sr_m": None, "soc_w": None, "soc_yhat": None, "combo": b2.CB_FEAT, "combo2": b2.C2_SIG,
          "lang_w": None, "lang_v": None, "lang_hr": b2.HR_G0}
KEPT = ("hp_ev", "cb_w", "pl_s", "soc_rs", "x_prev", "ctx_use")       # 끈 개체도 쓰는 칸(소뇌 · 사건 기록 · 위치 어림 · 눈금 · 활동)
OLD_ARRAYS = ("Hin", "Hrec", "link")


def rows(w: World, name: str, who: np.ndarray, n: int | None = None, genes: bool = False) -> np.ndarray:
    start, length = b2.block_table(w.cfg, genes=genes)[name]
    src = w.s.b2g if genes else w.s.b2
    return src[who][:, start:start + (length if n is None else n)]


def newborn_gate(w: World, name: str, who: np.ndarray) -> np.ndarray:
    """그 개체들의 갓난 G(go) · N(nogo): 유전자 go0 · nogo0을 통로마다 모든 입력 칸에."""
    g0 = np.clip(rows(w, name + "0", who, genes=True), b2.GATE_MIN, b2.GATE_MAX)
    nx = int(w.s.b2_l[b2.L_NX])
    return np.repeat(g0, nx, axis=1)


def assert_newborn(w: World, who: np.ndarray) -> None:
    assert who.any()
    for name, n in ZEROED.items():
        assert not rows(w, name, who, n).any(), name
    for name in ("go", "nogo"):
        np.testing.assert_array_equal(rows(w, name, who), newborn_gate(w, name, who), err_msg=name)
    for name in OLD_ARRAYS:
        assert not getattr(w.s, name)[who].any(), name


def changed(w: World, who: np.ndarray) -> list[str]:
    """갓난 값에서 벗어난 대상의 이름."""
    out = [name for name, n in ZEROED.items() if rows(w, name, who, n).any()]
    out += [name for name in ("go", "nogo") if not np.array_equal(rows(w, name, who), newborn_gate(w, name, who))]
    out += [name for name in OLD_ARRAYS if getattr(w.s, name)[who].any()]
    return out


COMBO = ("combo", "combo2")          # 앞에 후보가 둘 이상일 때만 배운다 — 빽빽한 세계에서 따로 본다(test_combo_learned_part)
ALL_TARGETS = [n for n in ZEROED if n not in COMBO] + ["go", "nogo"] + list(OLD_ARRAYS)


def srs(w: World, who: np.ndarray) -> np.ndarray:
    return rows(w, "sr_s", who)[:, [b2.SRS_V, b2.SRS_VPREV]]


def run_world(frac: float) -> World:
    w = World(cfg(frac))
    w.run(STEPS)
    w.check_sane()
    return w


@pytest.fixture(scope="module")
def w_on():
    return run_world(0.0)


@pytest.fixture(scope="module")
def w_off():
    return run_world(1.0)


@pytest.fixture(scope="module")
def w_half():
    return run_world(0.5)


def test_frac_zero_runs_nothing_new(monkeypatch):
    def boom(*a, **kw):
        raise AssertionError("frac 0에서는 부르지 않는다")
    for name in ("reset", "drop_recall"):
        monkeypatch.setattr(lof, name, boom)
    base = Config.from_dict({k: v for k, v in cfg(0.0).to_dict().items() if k != "learn_off_frac"})
    a, b = World(base), World(cfg(0.0))
    a.run(50)
    b.run(50)
    assert a.state_hash() == b.state_hash() and not b.s.learn_off.any()
    assert "learn_off_n" not in b.summary()


def test_learning_world_changes_every_target(w_on):
    got = changed(w_on, w_on.s.alive)
    assert sorted(set(ALL_TARGETS) - set(got)) == []
    assert srs(w_on, w_on.s.alive).any()
    assert not w_on.s.learn_off.any()


def combo_seen(frac: float, steps: int) -> tuple[set, int]:
    """빽빽한 세계에서 치기 · 주기를 켜고, 스텝 끝마다 보며 배운 몫이 0이 아닌 적이 있던 블록과 돈 스텝 수."""
    w = World(cfg(frac, world_w=128.0, world_h=128.0))
    w.s.bout[:, ACT_ATTACK] = 1.0
    w.s.bout[:, ACT_GIVE] = 1.0
    seen = set()
    for t in range(1, steps + 1):
        w.step()
        a = w.s.alive
        seen |= {n for n in COMBO if rows(w, n, a, ZEROED[n]).any()}
        if frac == 0.0 and len(seen) == len(COMBO):
            break
    assert w.summary()["combo_multi"] > 0       # 후보가 둘 이상인 고르기가 실제로 있었다
    return seen, t


def test_combo_learned_part():
    seen, t = combo_seen(0.0, 600)
    assert seen == set(COMBO)
    assert combo_seen(1.0, t)[0] == set()


def test_all_off_stays_newborn(w_off):
    s = w_off.s
    who = s.alive.copy()
    assert (s.learn_off[who] == 1).all() and not s.learn_off[~who & (s.egg_t == 0)].any()
    assert_newborn(w_off, who)
    assert not srs(w_off, who).any()                     # 떠올린 값(이어짐 지도 + 좋았던 곳)도 비평가에 안 닿는다
    for name in KEPT:
        assert rows(w_off, name, who).any(), name
    out = w_off.summary()
    assert out["learn_off_n"] == out["pop"] > 20
    assert out["plast_cost_tot"] > 0.0 and out["eta_gene_med"] > 0.0
    assert rel_residual(w_off) < 1e-9


def test_half(w_half):
    s = w_half.s
    a = s.alive.copy()
    want = np.array([u01(w_half.cfg.seed, S_LEARN_OFF, int(i), 0) < 0.5 for i in s.ids[a]])
    np.testing.assert_array_equal(s.learn_off[a] == 1, want)
    assert 0.3 < want.mean() < 0.7
    off, on = a & (s.learn_off == 1), a & (s.learn_off == 0)
    assert_newborn(w_half, off)
    got = changed(w_half, on)
    for name in ("Hin", "Hrec", "go", "nogo", "v_w", "am_w", "hp_ca", "link"):
        assert name in got, name
    assert rel_residual(w_half) < 1e-9


def test_branch_resets_adults(w_on, tmp_path):
    path = ckpt.save(w_on, tmp_path)
    w, _ = ckpt.load(path, cfg(1.0))
    a = w.s.alive.copy()
    assert changed(w_on, a)
    assert_newborn(w, a)
    np.testing.assert_array_equal(w.s.b2g, w_on.s.b2g)              # 유전자는 안 건드린다
    for name in KEPT:
        np.testing.assert_array_equal(rows(w, name, a), rows(w_on, name, a), err_msg=name)
    # 알 · 태아 칸(alive가 아니고 egg_t != 0)도 같은 함수가 되돌린다
    j = int(np.flatnonzero(~w.s.alive)[0])
    w.s.egg_t[j] = -1
    w.s.Hin[j] = 1.0
    lof.mark(w.s, w.cfg)
    lof.reset(w.s, True)
    assert w.s.learn_off[j] == 1 and not w.s.Hin[j].any()
    # 다시 끄면 표시가 지워진다
    w.s.egg_t[j] = 0
    w.set_config(cfg(0.0))
    assert not w.s.learn_off.any()


def test_checkpoint_keeps_flags_and_run(w_half, tmp_path):
    path = ckpt.save(w_half, tmp_path)
    w, _ = ckpt.load(path)
    np.testing.assert_array_equal(w.s.learn_off, np.where(w.s.alive, w_half.s.learn_off, 0))
    twin, _ = ckpt.load(path)
    w.run(30)
    twin.run(30)
    assert w.state_hash() == twin.state_hash()


def test_old_cortex_path_with_perturbation():
    """뇌 2.0 없이(옛 커널): 노드 섭동의 연결 흔적까지 되돌린다."""
    names = ("Hin", "Hrec", "elig_in", "elig_rec", "link")
    on = World(small("stage2", perturb_sigma=0.1))
    off = World(small("stage2", perturb_sigma=0.1, learn_off_frac=1.0))
    on.run(300)
    off.run(300)
    for name in names:
        assert getattr(on.s, name)[on.s.alive].any(), name
        assert not getattr(off.s, name)[off.s.alive].any(), name
    assert rel_residual(off) < 1e-9
