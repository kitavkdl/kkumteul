"""hum_voice_size: 소리 값(신호 · 말)이 몸 크기를 따른다. 꺼짐 = 옛 값 그대로.

    python3 -m pytest -q tests/test_hum_voice_size.py
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2_lang as lg  # noqa: E402
from kkumteul import human, human_body as hb  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_SIG0  # noqa: E402
from kkumteul.world import World  # noqa: E402

GROW = dict(human_enabled=True, hum_growth=True)


@pytest.mark.parametrize("on", [False, True])
def test_signal_cost_follows_body_size_only_when_on(on):
    w = World(small("stage4", "conflict", hum_voice_size=on, **GROW))
    s = w.s
    i, j = np.flatnonzero(s.alive)[:2]
    s.age[i], s.age[j] = 0, int(30 * w.cfg.max_age / 85)
    s.asleep[[i, j]] = 0.0
    s.act[[i, j]] = 0.0
    s.act[[i, j], ACT_SIG0] = 1.0
    e0 = s.energy[[i, j]].copy()
    st.after_think(s, w.fs, w.isp)
    paid = e0 - s.energy[[i, j]]
    baby = w.cfg.hum_m0 if on else 1.0
    assert paid == pytest.approx(w.cfg.signal_cost * np.array([baby, 1.0]), rel=1e-5)


@pytest.mark.parametrize("on", [False, True])
def test_word_cost_follows_body_size_only_when_on(on):
    cfg = small("stage4", "conflict", hum_voice_size=on, **GROW)
    hu = human.pack_human_params(cfg)
    alive = np.array([True, True])
    energy = np.array([1.0, 1.0])
    ledger = np.zeros(16)
    b2 = np.zeros((2, lg.LS_SAID + 1), dtype=np.float32)
    b2[:, lg.LS_SAID] = 1
    tot = np.zeros(lg.N_WORDS + 1, dtype=np.int64)
    age = np.array([0, int(30 * cfg.max_age / 85)], dtype=np.int32)
    lg._speak_tail(alive, energy, ledger, b2, 0, 0.01, tot, age, hu)
    baby = 0.01 * (cfg.hum_m0 if on else 1.0)
    assert 1.0 - energy == pytest.approx([baby, 0.01])
    assert ledger[lg.L_MOVE] == pytest.approx(baby + 0.01)


def test_off_by_default_needs_growth_and_keeps_ledger():
    assert not small("stage4").hum_voice_size
    assert hb.voice_mult(0, human.pack_human_params(small("stage4", **GROW))) == 1.0
    with pytest.raises(ValueError):
        small("stage4", hum_voice_size=True)
    w = World(small("stage4", "conflict", "brain2", brain2_lang=True, hum_voice_size=True, **GROW))
    w.run(60)
    w.check_sane()
    assert rel_residual(w) < 1e-9
