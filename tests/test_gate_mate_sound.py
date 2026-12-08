"""번식 문(repro_gate_min) · 닿아야 짝(mate_touch) · 상구가 고르는 짝(mate_choice_sc) · 상구의 소리 방위(brain2_sc_sound) · 시야 밖 맞음(brain2_sc_hit_out) 시험.
다섯 다 기본 꺼짐이고, 꺼짐 = 옛과 같음은 박아 둔 해시 시험들이 맡는다.

    python3 -m pytest -q tests/test_gate_mate_sound.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_human_repro import births, fetus_slots, setup  # noqa: E402
from test_norm import regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import body  # noqa: E402
from kkumteul import brain2_sound as snd  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

BRAIN = ("stage4", "conflict", "brain2")
SC = dict(body_sig=True, body_dir=True, body_face=True, body_amount=True, brain2_amyg=True, brain2_sc=True)
NSEC, HALF = 8, math.pi / 3


def test_defaults_off_and_requirements():
    c = Config()
    assert c.repro_gate_min == 0.0 and not (c.mate_touch or c.mate_choice_sc or c.brain2_sc_sound or c.brain2_sc_hit_out)
    for bad in (dict(repro_gate_min=0.5), dict(repro_gate_min=1.5), dict(mate_touch=True), dict(mate_choice_sc=True),
                dict(brain2_sc_sound=True), dict(brain2_sc_hit_out=True)):
        with pytest.raises(ValueError):
            Config.from_dict({**c.to_dict(), **bad})


# ---------------------------------------------------------------- 닿아야 짝
@pytest.mark.parametrize("touch, reach, born", [(False, 3.0, 1), (True, 3.0, 0), (True, 0.9, 1)])
def test_mate_must_be_within_touch_only_when_on(touch, reach, born):
    w = setup(mate_touch=touch, hum_preg=True)
    r = 2.0 * w.cfg.agent_radius + w.cfg.hum_touch_r
    assert 3.0 * r < w.cfg.mate_range
    w.s.x[1] = w.s.x[0] + reach * r
    regrid(w)
    births(w, 10)
    assert fetus_slots(w).size == born


# ---------------------------------------------------------------- 번식 문
@pytest.mark.parametrize("gate_f, gate_m, consent, born", [(0.9, 0.0, False, 1), (0.1, 0.9, False, 0),
                                                           (0.9, 0.1, True, 0), (0.9, 0.9, True, 1)])
def test_repro_gate_blocks_the_mother_and_with_consent_the_father(gate_f, gate_m, consent, born):
    w = setup(*BRAIN, repro_gate_min=0.5, mate_consent=consent, hum_preg=True)
    s = w.s
    col = int(s.sex_p[k.SX_GATE_COL]) - 1
    assert col >= 0
    s.b2[0, col], s.b2[1, col] = gate_f, gate_m
    births(w, 10)
    assert fetus_slots(w).size == born
    assert (s.gate_tot[0] >= 1.0) == (gate_f < 0.5)


# ---------------------------------------------------------------- 상구가 고르는 짝
def test_mate_choice_sc_takes_the_attended_one_else_the_one_ahead():
    w = setup(*BRAIN, mate_choice_sc=True, **SC)
    s = w.s
    col = int(s.sex_p[k.SX_SC_COL]) - 1
    assert col >= 0
    s.x[1], s.y[1] = 52.0, 50.0                      # 앞(+x)
    s.x[2], s.y[2] = 50.0, 52.0                      # 왼쪽(+y)
    s.heading[0] = 0.0
    cand = np.array([1, 2], dtype=np.int64)
    s.b2[0, col] = 0.0                               # 주목한 칸 없음
    assert k._choose_mate(s, 0, 10, w.fp, w.ip, cand, 2) == (0, False)
    s.heading[0] = math.pi / 2
    assert k._choose_mate(s, 0, 10, w.fp, w.ip, cand, 2) == (1, False)
    s.see_slot[0, :] = -1
    s.see_slot[0, 3] = 1
    s.b2[0, col] = 4.0                               # 칸 번호 + 1
    assert k._choose_mate(s, 0, 10, w.fp, w.ip, cand, 2) == (0, True)


# ---------------------------------------------------------------- 소리의 방위
def _emit(sig, say_prev):
    n = sig.shape[0]
    new, rad = np.empty(n), np.empty(n)
    snd._emit(10, 1, np.ones(n, bool), np.arange(n, dtype=np.int64), sig, np.zeros(n, np.float32), np.zeros(n, np.float32),
              say_prev, 20.0, 0.0, 0.0, new, rad)
    return new, rad


def test_only_the_newly_louder_part_is_heard():
    sig = np.array([[0.6, -0.2]], np.float32)
    prev = np.zeros(1, np.float32)
    assert _emit(sig, prev)[0][0] == pytest.approx(0.4)
    assert _emit(sig, prev)[0][0] == 0.0             # 늘 나는 소리는 안 들린다
    assert _emit(sig * 2.0, prev)[0][0] == pytest.approx(0.4)


@pytest.mark.parametrize("dx, dy, slot", [(5.0, 0.0, None), (-5.0, 0.1, NSEC), (-5.0, -0.1, NSEC + 1)])
def test_sound_lands_on_its_bearing(dx, dy, slot):
    alive = np.ones(2, bool)
    x = np.array([50.0, 50.0 + dx])
    y = np.array([50.0, 50.0 + dy])
    start, items, cursor = np.zeros(101, np.int32), np.zeros(2, np.int32), np.zeros(101, np.int32)
    k.build_grid(x, y, alive, 0.1, 10, 10, start, items, cursor)
    out = np.zeros((2, NSEC + 4), np.float32)
    snd._listen_par(alive, x, y, np.zeros(2), np.array([0.0, 1.0]), np.full(2, 20.0), start, items, 10, 10, 100.0, 100.0,
                    0.1, 2, HALF, NSEC, 0.0, out)
    hit = np.flatnonzero(out[0])
    assert hit.size == 1
    assert (hit[0] < NSEC) if slot is None else (hit[0] == slot)
    assert out[0, hit[0]] == pytest.approx(1.0 - math.hypot(dx, dy) / 20.0, rel=1e-6)
    assert not out[1].any()                          # 낸 이는 제 소리를 안 듣는다


# ---------------------------------------------------------------- 시야 밖 맞음
def test_hit_from_out_of_view_marks_the_side():
    alive = np.ones(4, bool)
    hit_in = np.zeros((4, NSEC + 1), np.float32)
    hit_in[:3, NSEC] = 0.1                            # 셋째까지 시야 밖에서 맞음
    bear = np.zeros((4, 4), np.float32)
    bear[0, 2:] = (-0.6, 0.8)
    bear[1, 2:] = (-0.6, -0.8)
    bear[3, 2:] = (-1.0, 0.0)                         # 방위는 있지만 맞지 않음
    out = np.zeros((4, NSEC + 4), np.float32)
    snd._hit_out(alive, hit_in, bear, NSEC, out)
    assert out[0, NSEC + 2] == 1.0 and out[1, NSEC + 3] == 1.0
    assert out.sum() == 2.0                           # 방위 없는 맞음 · 안 맞은 이는 빈칸


def test_new_route_turns_off_the_direct_orient_reflexes():
    off = small(*BRAIN, **SC, body_orient_hit=True, body_pain_cry=0.5, body_orient_cry=True)
    on = Config.from_dict({**off.to_dict(), "brain2_sc_sound": True, "brain2_sc_hit_out": True})
    a, b = body.pack_body_params(off), body.pack_body_params(on)
    assert a[body.BP_ORIENT_HIT] == 1.0 and a[body.BP_ORIENT_CRY] == 1.0
    assert b[body.BP_ORIENT_HIT] == 0.0 and b[body.BP_ORIENT_CRY] == 0.0


def test_world_run_with_all_five_on_keeps_ledger_closed():
    w = World(small(*BRAIN, **SC, brain2_sc_sound=True, brain2_sc_hit_out=True, brain2_sc_orient_mix=True,
                    sex_enabled=True, mate_touch=True, mate_choice_sc=True, repro_gate_min=0.05))
    w.run(200)
    assert rel_residual(w) < 1e-9
