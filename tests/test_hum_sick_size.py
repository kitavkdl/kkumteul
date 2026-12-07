"""hum_sick_size: 병의 굶주림(감염 약함 · 치명률 곱)을 몸 크기 기준으로 잰다. 꺼짐 = 옛 값 그대로.

    python3 -m pytest -q tests/test_hum_sick_size.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import human, human_body as hb  # noqa: E402
from kkumteul.world import World  # noqa: E402

GROW = dict(human_enabled=True, hum_growth=True)


def test_reference_follows_body_size_only_when_on():
    off = human.pack_human_params(small("stage4", **GROW))
    on = human.pack_human_params(small("stage4", hum_sick_size=True, **GROW))
    cfg = small("stage4", **GROW)
    adult = int(30 * cfg.max_age / 85)
    assert hb.sick_ref(0, off, 100.0) == 100.0 and hb.sick_ref(adult, off, 100.0) == 100.0
    assert hb.sick_ref(adult, on, 100.0) == pytest.approx(100.0)            # 어른은 같다
    assert hb.sick_ref(0, on, 100.0) == pytest.approx(100.0 * max(cfg.hum_m0, cfg.hum_store_floor))


def test_off_by_default_needs_growth_and_keeps_ledger():
    assert not small("stage4").hum_sick_size
    with pytest.raises(ValueError):
        small("stage4", hum_sick_size=True)
    w = World(small("stage4", "conflict", hum_sick_size=True, **GROW))
    w.run(120)
    w.check_sane()
    assert rel_residual(w) < 1e-9
