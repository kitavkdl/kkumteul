"""뇌가 정할 것을 프로그램이 정하던 곳의 스위치 시험: 수컷의 짝 뜻(mate_consent) · 젖은 어미 몸 앞에서(nurse_front) · 호르몬은 뇌를 거쳐(body_horm_brain).
셋 다 기본 꺼짐이고, 꺼짐 = 옛과 같음은 박아 둔 해시 시험들이 맡는다.

    python3 -m pytest -q tests/test_brain_choice.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_human_repro import ACT_REPRO, births, fetus_slots, lact_world, setup, tot_energy  # noqa: E402
from test_norm import regrid  # noqa: E402
from test_stages import small  # noqa: E402
from kkumteul import body, brain2 as B2, config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import Config  # noqa: E402


def test_defaults_off_and_requirements():
    c = Config()
    assert not c.mate_consent and not c.nurse_front and not c.body_horm_brain and not c.brain2_sc_food_value and c.mate_oxt == 0.0
    for bad in (dict(mate_consent=True), dict(nurse_front=True), dict(body_horm_brain=True), dict(mate_oxt=0.5)):
        with pytest.raises(ValueError):
            Config.from_dict({**c.to_dict(), **bad})


@pytest.mark.parametrize("consent, male_act, born", [(False, -1.0, 1), (True, -1.0, 0), (True, 1.0, 1)])
def test_male_needs_own_repro_output_only_when_consent_on(consent, male_act, born):
    w = setup(mate_consent=consent, hum_preg=True)
    w.s.act[1, ACT_REPRO] = male_act
    births(w, 10)
    assert fetus_slots(w).size == born


@pytest.mark.parametrize("front, heading, fed", [(False, math.pi, True), (True, math.pi, False), (True, 0.0, True)])
def test_milk_needs_infant_in_front_only_when_nurse_front_on(front, heading, fed):
    w = lact_world(nurse_front=front)               # 어미 (50, 50) · 젖먹이 (51, 50)
    s = w.s
    s.heading[0] = heading
    e0, tot0 = float(s.energy[2]), tot_energy(w)
    births(w, 10)
    assert (s.energy[2] > e0) == fed
    assert (s.hm_suck[0] > 0) == fed
    assert tot_energy(w) == pytest.approx(tot0, rel=1e-12)


def test_carried_infant_is_fed_even_behind():
    w = lact_world("ext", nurse_front=True, hum_carry_infant=True, carry_enabled=True)
    s = w.s
    s.heading[0] = math.pi
    s.hm_by[2], s.hm_hold[0] = 1, 3
    regrid(w)
    e0 = float(s.energy[2])
    births(w, 10)
    assert s.energy[2] > e0


def test_hormones_leave_the_muscle_and_close_the_strike_gate():
    on = small("stage4", "conflict", "brain2")
    bp0 = body.pack_body_params(on)
    bp1 = body.pack_body_params(Config.from_dict({**on.to_dict(), "body_horm_brain": True}))
    assert bp0[body.BP_S_5HT] > 0 and bp1[body.BP_S_5HT] == 0 and bp1[body.BP_S_CORT] == 0

    def gate(on_):
        lab = Lab(seed=3, body_horm_brain=on_, brain2_gate_explore=0.0, brain2_gate_explore_na=0.0)
        lab.body[:, B2.BI_NM0 + cfgmod.NM_5HT] = 0.8
        lab.body[:, B2.BI_NM0 + cfgmod.NM_CORT] = 0.8
        for _ in range(3):
            lab.step()
        return float(lab.b[0, lab.L[B2.K_GATE] + B2.CH_STRIKE]), float(lab.b[0, lab.L[B2.K_GATE] + B2.CH_GIVE])

    s0, g0 = gate(False)
    s1, g1 = gate(True)
    assert s1 < s0 * 0.5            # 치기 통로가 닫힌다
    assert g1 == pytest.approx(g0, rel=0.2)   # 딴 통로의 문턱은 안 건드린다


@pytest.mark.parametrize("amount", [0.0, 0.5])
def test_mating_raises_oxytocin_in_both_only_when_set(amount):
    w = setup("body_size", mate_oxt=amount, hum_preg=True, body_enabled=True) if amount else setup(hum_preg=True)
    s = w.s
    s.nm[:3, cfgmod.NM_OXT] = 0.0
    births(w, 10)
    assert fetus_slots(w).size == 1
    assert s.nm[0, cfgmod.NM_OXT] == pytest.approx(amount) and s.nm[1, cfgmod.NM_OXT] == pytest.approx(amount) and s.nm[2, cfgmod.NM_OXT] == 0.0
