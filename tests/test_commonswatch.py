"""commonswatch(공유지 덤불 읽기)의 순수 함수 시험 — 다시 자란 양 다시 셈 · 뒤 창의 맞음 세기 · 덤불 가르기."""
import importlib.util
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("commonswatch", ROOT / "scripts" / "commonswatch.py")
cw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cw)


def test_commons_add_matches_engine_rule():
    # 턱 0.5 · 바닥 0.25배 · 다시 자람 0.08 · 상한 4: 바닥(0)은 0.25배, 턱의 반(0.25)은 0.625배, 턱 이상은 1배
    add = cw.commons_add([0.0, 0.25, 0.5, 2.0], 0.08, 4.0, 0.5, 0.25)
    assert np.allclose(add, [0.02, 0.05, 0.08, 0.08])
    # 상한에 걸리면 남은 자리만큼만 · 가득 차면 0
    assert np.allclose(cw.commons_add([3.95, 4.0], 0.08, 4.0, 0.5, 0.25), [0.05, 0.0])
    # 공유지를 끄면(턱 0) 늘 다시 자람 그대로
    assert np.allclose(cw.commons_add([0.0, 0.25, 3.99], 0.08, 4.0, 0.0, 0.25), [0.08, 0.08, 0.01])


def test_commons_add_equals_bush_pass_in_engine():
    from kkumteul.config import Config
    if not hasattr(Config(), "bush_commons_knee"):
        return
    from kkumteul.world import World
    cfg = Config().with_overrides(["bush_enabled=true", "bush_n=4", "bush_regrow=0.08", "bush_bite=0.16", "bush_commons_knee=0.5", "bush_commons_lo=0.25",
                                   "world_w=64", "world_h=64"])
    w = World(cfg)
    w.step()
    s = w.s
    bj = np.flatnonzero(s.f_alive & (s.f_kind == cw.KIND_BUSH))
    for _ in range(30):
        e_pre, tot0 = s.f_energy[bj].astype(np.float64), np.array(s.bush_tot, dtype=np.float64)
        w.step()
        add = cw.commons_add(e_pre, cfg.bush_regrow, cfg.bush_cap, cfg.bush_commons_knee, cfg.bush_commons_lo)
        d = np.array(s.bush_tot, dtype=np.float64) - tot0
        assert abs(add.sum() - d[0]) < 1e-9
        assert abs(np.clip(e_pre + add - s.f_energy[bj], 0.0, None).sum() - d[2]) < 1e-9


def test_bitelog_counts_hits_in_the_following_window_only():
    log = cw.BiteLog(window=5)
    log.add(10, [1, 2], [0, 2])              # 개체 1은 턱 아래에서 뜯음 · 2는 곁
    log.hit(10, [1])                         # 같은 스텝의 맞음은 안 센다
    log.hit(12, [1])
    log.hit(15, [1, 2])
    log.hit(16, [1])                         # 창(10 + 5) 밖
    log.add(20, [1], [1])                    # 턱 이상에서 뜯음 · 뒤에 안 맞음
    log.add(30, [3], [0])                    # 창이 읽기 끝(32)을 넘는다 → 빠진다
    r = log.result(32)
    assert r["eat_lo"] == {"rows": 1, "hit_rows": 1, "hit_frac": 1.0, "hits_per_row": 2.0}
    assert r["by_lo"]["rows"] == 1 and r["by_lo"]["hits_per_row"] == 1.0
    assert r["eat_hi"] == {"rows": 1, "hit_rows": 0, "hit_frac": 0.0, "hits_per_row": 0.0}
    assert r["by_hi"]["rows"] == 0 and r["by_hi"]["hit_frac"] is None


def test_bitelog_prune_keeps_open_rows():
    log = cw.BiteLog(window=5)
    log.add(10, [1], [0])
    log.add(100, [2], [0])
    log.prune(103)
    assert 1 not in log.recent and 2 in log.recent
    log.hit(104, [2])
    assert log.result(200)["eat_lo"]["hit_rows"] == 1


def test_bush_split_separates_kept_and_bare_bushes():
    r = cw.bush_split([0.9, 0.6, 0.1, 0.0], [1.0, 3.0, 4.0, 6.0])
    assert r == {"kept_n": 2, "kept_mean": 2.0, "bare_n": 2, "bare_mean": 5.0}
    assert cw.bush_split([0.0], [2.0])["kept_mean"] is None
