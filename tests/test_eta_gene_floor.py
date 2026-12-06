"""학습률 유전자의 아래 끝(eta_gene_floor) 시험 — 기본은 꺼짐(옛과 같다), 켜면 유전자가 그 아래로 못 내려가고 값도 그만큼 낸다.

    python3 -m pytest -q tests/test_eta_gene_floor.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402


def _run(steps, eta0=None, **kw):
    w = World(small("stage4", **kw))
    if eta0 is not None:
        w.s.eta[:] = eta0
    for _ in range(steps):
        w.step()
    return w


def test_off_by_default_slots_are_last_and_bad_values_are_refused():
    assert Config().eta_gene_floor == 0.0
    assert k.P_ETA_GFLOOR == k.N_FP - 1 and st.F_ETA_GFLOOR == st.N_FS - 1
    with pytest.raises(ValueError):
        small("stage4", eta_gene_floor=-0.1)
    with pytest.raises(ValueError):
        small("stage4", eta_gene_floor=1.0)


def test_floor_holds_newborn_genes_charges_the_cost_and_closes_the_ledger():
    off = _run(300, eta0=1e-9)
    on = _run(300, eta0=1e-9, eta_gene_floor=0.005)
    a = on.s.alive.astype(bool)
    born = a & (on.s.birth_step > 0)
    assert born.sum() > 0 and on.s.eta[born].min() >= 0.005      # 태어난 개체는 아래 끝 위
    assert off.s.eta[off.s.alive.astype(bool)].max() < 0.005      # 끄면 옛처럼 0 근처에 머문다
    assert on.s.ledger[k.L_BRAIN] > off.s.ledger[k.L_BRAIN]       # 값은 실제로 쓴 학습률에 붙는다
    assert rel_residual(on) < 1e-9 and rel_residual(off) < 1e-9   # 에너지 장부
