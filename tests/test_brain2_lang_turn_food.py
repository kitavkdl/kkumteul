"""말 부위의 먹이 · 덤불 낱말 기울임(lang_turn_food): food · bush를 들은 개체도 돌기 명령이 말한 쪽으로 기운다. 기본 0 = 옛 동작.

    python3 -m pytest -q tests/test_brain2_lang_turn_food.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_brain2_lang import ANG, TALKY, W, _pair, ls  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import lexicon as lx  # noqa: E402
from kkumteul.config import ACT_TURN, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

TF = 0.3


def _turn_of(a, c) -> float:
    return float(a.act[0, ACT_TURN]) - float(c.act[0, ACT_TURN])


def test_only_food_and_bush_carry_the_new_turn_row():
    with_row = {w for w in lx.WORDS for q in range(lx.MAX_EV) if int(lx.LEX_EV[W[w], q, 0]) == lx.LE_TURN_F}
    assert with_row == {"food", "bush"}
    for w in with_row:
        assert lx.LEX_EV[W[w], :, 3][lx.LEX_EV[W[w], :, 0] == lx.LE_TURN_F].tolist() == [1.0]     # 눈금 +1 = 말한 쪽으로
        assert int(lx.LEX_EV[W[w], 0, 0]) == lx.LE_VIS                                              # 옛 떠올림 줄은 그대로 앞에 있다
    assert int(lx.LEX_EV[W["come"], 0, 0]) == int(lx.LEX_EV[W["away"], 0, 0]) == lx.LE_TURN


def test_config_slot_default_and_validation():
    cfg = Config()
    assert cfg.lang_turn_food == 0.0
    p = b2.pack_brain_params(cfg)
    assert len(p) == len(b2._BQ) and p[b2.BQ_LG_TURN_F] == 0.0 and p[b2.BQ_LG_TURN] == cfg.lang_turn
    assert b2.pack_brain_params(Config.from_dict({**cfg.to_dict(), "lang_turn_food": TF}))[b2.BQ_LG_TURN_F] == pytest.approx(TF)
    with pytest.raises(ValueError):
        small("stage4", "conflict", "brain2_lang", lang_turn_food=-0.1)


@pytest.mark.parametrize("word", ["food", "bush"])
def test_zero_does_not_tilt(word):
    """lang_turn_food = 0(기본)이면 돌기 명령도 기울임 칸도 안 들은 개체와 같다."""
    a, c = _pair(word)
    assert ls(a, b2.LS_TURN) == 0.0 and ls(c, b2.LS_TURN) == 0.0
    assert _turn_of(a, c) == 0.0


@pytest.mark.parametrize("word", ["food", "bush"])
@pytest.mark.parametrize("ang", [ANG, -0.4])
def test_positive_tilts_toward_the_speaker_with_the_same_form_as_come(word, ang):
    a, c = _pair(word, ang=ang, lang_turn_food=TF)
    bel = a.cfg.lang_hear_tie * a.cfg.lang_trust                      # 믿음 = 타고난 짝 × 유전자 믿음
    want = TF * bel * math.sin(ang)
    assert ls(a, b2.LS_TURN) == pytest.approx(want, abs=1e-6) and want != 0.0
    assert _turn_of(a, c) == pytest.approx(want, abs=1e-6)            # 말한 쪽(왼쪽 +)으로 기운다 — 오른쪽이면 음수
    assert (_turn_of(a, c) > 0) == (ang > 0)
    # come은 같은 설정에서도 lang_turn 크기 그대로(새 칸이 옛 낱말을 안 건드린다)
    a2, c2 = _pair("come", ang=ang, lang_turn_food=TF)
    assert _turn_of(a2, c2) == pytest.approx(a2.cfg.lang_turn * bel * math.sin(ang), abs=1e-6)


def test_other_words_are_not_tilted_by_the_new_slot():
    for word in ("you", "pain", "hungry", "good"):
        a, c = _pair(word, lang_turn_food=TF)
        assert ls(a, b2.LS_TURN) == 0.0 and _turn_of(a, c) == 0.0


def test_food_evocation_cell_is_unchanged_by_the_new_slot():
    """떠올림의 감각 칸 쪽은 lang_turn_food와 무관하다(기울임만 더한다)."""
    a0, c0 = _pair("food")
    a1, c1 = _pair("food", lang_turn_food=TF)
    assert np.array_equal(a0.obs[0], a1.obs[0]) and np.array_equal(c0.obs[0], c1.obs[0])


def test_world_runs_with_the_tilt_and_ledger_closes():
    z = World(small("stage4", "conflict", "brain2_lang", **{**TALKY, "lang_turn_food": TF}, bush_enabled=True))
    z.run(100)
    assert rel_residual(z) < 1e-9 and z.lang_tot[lx.N_WORDS] > 0
