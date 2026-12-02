"""함께 쳐야 먹히는 치기(attack_team_steps · attack_solo_frac) 시험 — 기본은 꺼짐(옛 동작·옛 해시).
켜면 맞은 대상을 이 공격자가 아닌 다른 개체가 창 W스텝 안(같은 스텝 포함)에 마지막으로 쳤을 때만 피해가 다 들어가고,
아니면 피해가 attack_solo_frac배다. 얻는 몫은 깎인 피해에 비례하고 비용은 그대로다. norm_enabled와 상관없이 돈다.

    python3 -m pytest -q tests/test_attack_team.py
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_norm import hand_world, put, regrid  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import config as cfgmod  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import stages as st  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

ATK = cfgmod.ACT_ATTACK

# 장치를 넣기 전 코드(차례 49 끝 커밋)에서 300스텝 돌려 뜬 상태 해시. 꺼짐은 이 값과 비트까지 같아야 한다.
PINNED_FORCED = "c920fef3f82b1bbc0a1d0b93dfc53ce317f528d29e7103b9b8bf018edc1028e6"     # 뇌 1.0 세계, 공격 편향을 3으로 고정
PINNED_LANG = "2cbcb5ba55010eedebe393da348721153acc7a93f412c06362bcaf8c03defa9b"       # 뇌 2.0 + 말 부위 + 덤불 하나에 한 마리 + 떨리는 손


def _lang(**kw):
    return small("stage4", "conflict", "brain2", brain2_lang=True, bush_enabled=True, bush_single=True,
                 norm_impulse=0.5, norm_impulse_len=5, **kw)


def _trio(**kw):
    """대상 4를 사이에 두고 0과 2가 양쪽에 닿아 있다(0과 2는 서로 안 닿는다). norm_enabled 없음."""
    w = hand_world(**kw)
    assert not w.cfg.norm_enabled and w.isp[st.I_NORM_ON] == 0
    put(w, 0, 100.0, 100.0)
    put(w, 4, 101.5, 100.0)
    put(w, 2, 103.0, 100.0)
    regrid(w)
    return w


def _hit(w, i, step):
    s = w.s
    s.act[:, ATK] = 0.0
    s.act[i, ATK] = 1.0
    st.attack(step, s, w.fs, w.isp)


def _took(w, i, step):
    """i가 step에 한 번 치고 난 뒤 (대상 4가 잃은 에너지, i의 순이익)."""
    e4, ei = float(w.s.energy[4]), float(w.s.energy[i])
    _hit(w, i, step)
    return e4 - float(w.s.energy[4]), float(w.s.energy[i]) - ei


def test_team_config_checks():
    c = Config()
    assert (c.attack_team_steps, c.attack_solo_frac) == (0, 0.25)
    for kw in (dict(attack_team_steps=-1), dict(attack_solo_frac=1.5), dict(attack_solo_frac=-0.1)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", **kw)
    with pytest.raises(ValueError):
        small("stage4", attack_team_steps=5)                     # 공격(conflict_enabled) 없이
    fs, isp = st.pack_stage_params(small("stage4", "conflict", attack_team_steps=7, attack_solo_frac=0.4))
    assert isp[st.I_ATK_TEAM] == 7 and fs[st.F_ATK_SOLO] == 0.4
    assert st.pack_stage_params(small("stage4", "conflict"))[1][st.I_ATK_TEAM] == 0


def test_off_equals_old_hash_forced_attack():
    w = World(small("stage4", "conflict"))
    w.s.bout[:, ATK] = 3.0
    w.run(300)
    assert w.s.counters[k.C_ATTACKS] > 100                       # 공격이 실제로 돌았다
    assert not w.s.atk_tot.any()
    assert w.state_hash() == PINNED_FORCED


def test_off_equals_old_hash_lang_world():
    w = World(_lang())
    w.run(300)
    assert w.s.counters[k.C_ATTACKS] > 100
    assert not w.s.atk_tot.any() and not w.cfg.norm_enabled
    assert w.state_hash() == PINNED_LANG
    assert "atk_team" not in w.summary() and "atk_solo" not in w.summary()


def test_solo_hit_is_scaled_and_second_hitter_in_window_is_full():
    w = _trio(attack_team_steps=5, attack_solo_frac=0.25)
    cfg = w.cfg
    dmg, gain = cfg.attack_damage, cfg.attack_gain
    d, g = _took(w, 0, 100)                                       # 혼자 침
    assert d == pytest.approx(0.25 * dmg) and g == pytest.approx(0.25 * dmg * gain - cfg.attack_cost)
    d, g = _took(w, 2, 102)                                       # 0이 2스텝 전에 친 대상 → 함께 침
    assert d == pytest.approx(dmg) and g == pytest.approx(dmg * gain - cfg.attack_cost)
    d, g = _took(w, 0, 103)                                       # 마지막으로 친 쪽이 2(다른 개체) → 0도 함께 침
    assert d == pytest.approx(dmg)
    assert (float(w.s.atk_tot[k.AT_TEAM]), float(w.s.atk_tot[k.AT_SOLO])) == (2.0, 1.0)
    assert w.s.counters[k.C_ATTACKS] == 3


def test_same_step_counts_as_together():
    w = _trio(attack_team_steps=1, attack_solo_frac=0.0)           # 창 1 = 같은 스텝만, 혼자면 피해 0
    dmg = w.cfg.attack_damage
    d, _ = _took(w, 0, 50)
    assert d == 0.0
    d, _ = _took(w, 2, 50)                                         # 같은 스텝에 다른 개체가 친 대상
    assert d == pytest.approx(dmg)
    d, _ = _took(w, 2, 51)                                         # 다음 스텝: 마지막으로 친 쪽이 나 자신 → 혼자
    assert d == 0.0


def test_outside_window_or_same_hitter_is_solo():
    w = _trio(attack_team_steps=5, attack_solo_frac=0.25)
    dmg = w.cfg.attack_damage
    _hit(w, 2, 100)
    d, _ = _took(w, 0, 104)                                        # 경과 4 < 5 → 함께
    assert d == pytest.approx(dmg)
    w = _trio(attack_team_steps=5, attack_solo_frac=0.25)
    _hit(w, 2, 100)
    d, _ = _took(w, 0, 105)                                        # 경과 5 = 창 밖 → 혼자
    assert d == pytest.approx(0.25 * dmg)
    w = _trio(attack_team_steps=5, attack_solo_frac=0.25)
    _hit(w, 0, 100)
    d, _ = _took(w, 0, 101)                                        # 같은 개체가 거듭 쳐도 혼자
    assert d == pytest.approx(0.25 * dmg)


def test_stale_slot_record_is_ignored():
    """칸이 다른 개체로 바뀌면(hitby_own이 지금 id와 다르면) 앞선 기록은 없는 것으로 친다."""
    w = _trio(attack_team_steps=5, attack_solo_frac=0.25)
    _hit(w, 2, 100)
    w.s.ids[4] += 1000                                             # 4번 칸에 새 개체가 들어왔다
    d, _ = _took(w, 0, 101)
    assert d == pytest.approx(0.25 * w.cfg.attack_damage)


def test_energy_ledger_holds_with_scaled_hits():
    w = _trio(attack_team_steps=5, attack_solo_frac=0.25)
    s = w.s
    move, lost = float(s.ledger[k.L_MOVE]), float(s.ledger[k.L_LOST])
    tot = float(s.energy[s.alive].sum())
    for i, step in ((0, 100), (2, 101), (0, 102), (0, 120), (2, 121)):
        _hit(w, i, step)
    d_led = (float(s.ledger[k.L_MOVE]) - move) + (float(s.ledger[k.L_LOST]) - lost)
    assert tot - float(s.energy[s.alive].sum()) == pytest.approx(d_led)    # 몸의 합이 준 만큼이 장부에 있다(생기지 않는다)
    assert d_led > 0.0


def test_works_without_norm_in_lang_world_and_counts_add_up():
    w = World(_lang(attack_team_steps=5, attack_solo_frac=0.25))
    assert not w.cfg.norm_enabled and w.cfg.brain2_lang and w.isp[st.I_NORM_ON] == 0
    w.run(300)
    a = int(w.s.counters[k.C_ATTACKS])
    team, solo = int(w.s.atk_tot[k.AT_TEAM]), int(w.s.atk_tot[k.AT_SOLO])
    assert a > 100 and team + solo == a and team > 0 and solo > 0
    sm = w.summary()
    assert sm["atk_team"] == team and sm["atk_solo"] == solo and sm["attacks"] == a
    assert rel_residual(w) < 1e-9
    w.check_sane()
