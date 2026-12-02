"""듣는 쪽 보상 배움(lang_hear_reward · Roth–Erev) 시험 — 기본은 꺼짐(옛 동작·옛 해시).
개체마다 평생 표 Q[낱말 k, 행동 a](행동 여덟 = 기저핵 문의 통로: 앞 · 뒤 · 왼 · 오른 · 치기 · 들기 · 주기 · 턱)가 있고,
낱말 k를 들은 스텝에 한 행동 a의 짝 (k, a)에 흔적을 세우고, 먹어 들어온 양 − 평소 이득(배경)이 흔적 × 걸음으로 Q에 쌓인다.
쓰임은 낱말을 들은 스텝에 통로 a의 문 문턱을 gain × 믿음 × Q만큼 낮추는 것(뇌 안 — 근육 직결이 아니다).

    python3 -m pytest -q tests/test_hear_reward.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_brain2_lang import TALKY, W, WORLD_SLEEPY, blank, hear, mk  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_lang as lg  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import lexicon as lx  # noqa: E402
from kkumteul.config import ACT_THRUST, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

NW = lx.N_WORDS
NA = b2.N_HR_A
FWD = list(b2.HR_NAMES).index("fwd")
BACK = list(b2.HR_NAMES).index("back")
R = 2.0

# 장치를 넣기 전 코드(8bafb28)에서 300스텝 돌려 뜬 상태 해시. 꺼짐은 이 값과 비트까지 같아야 한다.
PINNED_LANG_BUSH = "096a96342e09405586727b898e6d901e5a36e39a19d6d4979b53b98ba0640a8a"      # 말 부위 + 덤불 + 듣는 쪽 예측 배움(eta 0.2 · 배경 대비 0.5)
PINNED_BUSH = "046cd01a61e21509f0946c5eae8362e5e87b3d5579160192214c540a17d7277f"           # 뇌 1.0 + 덤불


def _hr(lab) -> np.ndarray:
    return lab.block("lang_hr")[0]


def _Q(lab) -> np.ndarray:
    return _hr(lab)[b2.HR_Q0:b2.HR_E0].reshape(NW, NA).astype(np.float64).copy()


def _E(lab) -> np.ndarray:
    return _hr(lab)[b2.HR_E0:b2.HR_G0].reshape(NW, NA).astype(np.float64).copy()


def _row(lab, eaten, e_repro=1.0):
    lg.hear_reward_row(lab.b[0], lab.L, lab.P, float(eaten), float(e_repro))


def _fwd_lab(**kw):
    """앞으로 가는 명령(추력 0.8)을 문 병변으로 그대로 내는 개체 하나. 말 부위 · 보상 배움 켬."""
    lab = mk(0, voice=0.0, **{"lang_hear_reward": R, **kw})
    lab.u_fixed[0, ACT_THRUST] = 0.8
    return lab


def test_config_defaults_validation_and_slots():
    c = Config()
    assert (c.lang_hear_reward, c.lang_hear_reward_win, c.lang_hear_reward_gain, c.lang_hear_reward_act, c.lang_hear_reward_bar) == (0.0, 20.0, 1.0, 0.3, 0.01)
    on = small("stage4", "conflict", "brain2_lang", lang_hear_reward=1.5, lang_hear_reward_gain=0.5)
    p = b2.pack_brain_params(on)
    assert p[b2.BQ_LG_HR] == 1.5 and p[b2.BQ_LG_HR_GAIN] == 0.5 and p[b2.BQ_LG_HR_WIN] == 20.0
    for bad in (dict(lang_hear_reward=-1.0), dict(lang_hear_reward=101.0), dict(lang_hear_reward_win=0.5), dict(lang_hear_reward_gain=-0.1),
                dict(lang_hear_reward_act=1.5), dict(lang_hear_reward_bar=-0.1)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", "brain2_lang", **{"lang_hear_reward": 1.0, **bad}).validate()
    with pytest.raises(ValueError):                                       # 말 부위 없이
        small("stage4", "conflict", "brain2", lang_hear_reward=1.0).validate()
    assert b2.B2_VERSION == 16 and 14 in b2.B2_READABLE and 15 in b2.B2_READABLE and 16 in b2.B2_READABLE
    assert sorted(b2.HR_NAMES) == sorted(("fwd", "back", "left", "right", "strike", "grip", "give", "jaw")) and NA == 8


def test_off_equals_old_hash_lang_bush_world_and_brain1_bush_world():
    """1) 끔이면 장치를 넣기 전 코드와 한 비트도 안 다르다(말 켠 세계 · 덤불 켠 세계). 새 블록은 한 칸도 안 움직인다."""
    w = World(small("stage4", "conflict", "brain2", brain2_lang=True, bush_enabled=True, lang_hear_eta=0.2, lang_hear_contrast=0.5))
    w.run(300)
    assert w.state_hash() == PINNED_LANG_BUSH
    assert not w.s.b2[:, -b2.B2_HR_TAIL:].any() and "lang_hr_q_sd" not in w.summary()
    assert w.s.b2[w.s.alive][:, b2.block_table(w.cfg)["lang_v"][0]:b2.block_table(w.cfg)["lang_vbar"][0]].any()     # 옛 장치(듣는 쪽 예측 배움)는 실제로 돌았다
    z = World(small("stage4", "conflict", bush_enabled=True))
    z.run(300)
    assert z.state_hash() == PINNED_BUSH


def test_q_rises_with_gain_falls_with_loss_and_trace_gates_it():
    """2) 낱말 food를 듣고 앞으로 간 뒤: 먹어 들어오면 Q[food, fwd]가 오르고, 배경보다 못하면 내리며, 안 한 행동 · 안 들은 낱말 · 흔적 밖은 안 바뀐다."""
    lab = _fwd_lab(lang_hear_reward=0.5)
    _row(lab, 0.0)                                                   # 처음 한 번은 누계만 적는다
    assert not _Q(lab).any()
    hear(lab, "food")
    lab.step(blank(lab))
    e = _E(lab)
    assert e[W["food"], FWD] == 1.0 and e[W["food"], BACK] == 0.0 and e.sum() == 1.0      # 한 행동(앞)만 흔적 · 다른 낱말 · 다른 행동은 없다
    hear(lab, "")
    _row(lab, 0.4)                                                    # 이번 스텝에 0.4 먹었다(배경 0 → r = 0.4)
    q = _Q(lab)
    assert q[W["food"], FWD] == pytest.approx(0.5 * 0.4 * 1.0, abs=1e-6)       # 걸음 × r × 흔적
    assert np.delete(q, (W["food"]), axis=0).sum() == 0.0 and q[W["food"], np.arange(NA) != FWD].sum() == 0.0
    assert _E(lab)[W["food"], FWD] == pytest.approx(0.95, abs=1e-6)  # 흔적이 (1 − 1/20)씩 남는다
    # 손해: 배경이 높은데 안 먹으면 r < 0이라 내려간다
    lab2 = _fwd_lab()
    _hr(lab2)[b2.HR_G0 + b2.HG_BAR] = 0.2
    _hr(lab2)[b2.HR_G0 + b2.HG_INIT] = 1.0
    hear(lab2, "food")
    lab2.step(blank(lab2))
    hear(lab2, "")
    _row(lab2, 0.0)
    assert _Q(lab2)[W["food"], FWD] == pytest.approx(-R * 0.2 * 1.0, abs=1e-6)
    # 흔적 밖: 창을 1로 줄이면 흔적이 한 걸음 만에 0이 되고, 그 뒤의 이득은 Q를 안 바꾼다
    lab3 = _fwd_lab(lang_hear_reward_win=1.0)
    _row(lab3, 0.0)
    hear(lab3, "food")
    lab3.step(blank(lab3))
    hear(lab3, "")
    _row(lab3, 0.0)
    assert not _E(lab3).any() and not _Q(lab3).any()
    _row(lab3, 5.0)
    assert not _Q(lab3).any()


def test_q_clipped_and_off_does_nothing():
    lab = _fwd_lab()
    _row(lab, 0.0)
    hear(lab, "food")
    lab.step(blank(lab))
    hear(lab, "")
    _row(lab, 100.0)
    assert _Q(lab).max() == 1.0 and _Q(lab).min() >= -1.0
    off = mk(0, voice=0.0, lang_hear_reward=0.0)
    off.u_fixed[0, ACT_THRUST] = 0.8
    hear(off, "food")
    off.step(blank(off))
    assert not _E(off).any() and off.block("lang_s")[0, b2.LS_HR_K] == 0.0
    _row(off, 0.0)
    _row(off, 9.0)
    assert not _hr(off).any()


def test_action_threshold_and_only_acted_channels_get_a_trace():
    """행동 문턱(lang_hear_reward_act)을 넘은 통로만 흔적: 뒤로 가는 명령은 back에, 문턱 아래는 아무 데도 안 선다. 못 들은 스텝에도 안 선다."""
    lab = mk(0, voice=0.0, lang_hear_reward=R)
    lab.u_fixed[0, ACT_THRUST] = -0.8
    hear(lab, "bad")
    lab.step(blank(lab))
    e = _E(lab)
    assert e[W["bad"], BACK] == 1.0 and e[W["bad"], FWD] == 0.0 and e.sum() == 1.0
    lab = mk(0, voice=0.0, lang_hear_reward=R, lang_hear_reward_act=0.9)
    lab.u_fixed[0, ACT_THRUST] = 0.8
    hear(lab, "bad")
    lab.step(blank(lab))
    assert not _E(lab).any()                            # 0.8 < 0.9
    lab = mk(0, voice=0.0, lang_hear_reward=R)
    lab.u_fixed[0, ACT_THRUST] = 0.8
    lab.step(blank(lab))                                              # 못 들었다 → 흔적 없다
    assert not _E(lab).any()


def _gate_fwd(lab, word="food"):
    """낱말을 듣고 한 스텝 돌린 뒤 앞 통로의 문 값 · 문턱 밀기 칸."""
    hear(lab, word)
    lab.step(blank(lab))
    return float(lab.block("gate")[0, b2.CH_FWD]), float(lab.block("lang_s")[0, b2.LS_HR_B])


def test_q_lowers_gate_threshold_of_the_acted_channel_through_the_gate_only():
    """3) 배운 Q는 통로 a의 문 문턱을 낮춘다(문을 거친다 — 근육 직결 아님). Q < 0이면 높이고, gain 0이면 안 쓰고, lang_hear_tie = 0이어도 일한다."""
    def lab_with(qv, **kw):
        lab = mk(0, voice=0.0, lesion=False, **{"lang_hear_reward": R, **kw})
        _hr(lab)[b2.HR_Q0 + W["food"] * NA + FWD] = qv
        return lab
    g0, b0 = _gate_fwd(lab_with(0.0))
    gp, bp = _gate_fwd(lab_with(1.0))
    gn, _ = _gate_fwd(lab_with(-1.0))
    assert bp == pytest.approx(1.0) and b0 == pytest.approx(1.0) and gp > g0 > gn          # 믿음 1 × gain 1
    g_gain0, bg = _gate_fwd(lab_with(1.0, lang_hear_reward_gain=0.0))                       # 배우기만 하고 안 쓴다(대조)
    assert bg == 0.0 and g_gain0 == g0
    g_tie0, _ = _gate_fwd(lab_with(1.0, lang_hear_tie=0.0))                                 # 타고난 떠올림을 꺼도 일한다
    g_tie0_ref, _ = _gate_fwd(lab_with(0.0, lang_hear_tie=0.0))
    assert g_tie0 > g_tie0_ref
    gother, _ = _gate_fwd(lab_with(1.0), word="pain")                                       # 다른 낱말을 들으면 안 민다
    gother_ref, _ = _gate_fwd(lab_with(0.0), word="pain")
    assert gother == gother_ref
    lab = lab_with(1.0)                                                                      # 낱말을 안 들은 스텝에는 문턱 밀기가 없다
    lab.step(blank(lab))
    assert lab.block("lang_s")[0, b2.LS_HR_K] == 0.0 and lab.block("lang_s")[0, b2.LS_HR_B] == 0.0


def test_gate_on_world_runs_learns_ledger_closes_and_stats():
    """4) 켠 세계: 에너지 장부가 닫히고(이 장치는 에너지를 안 만든다) · Q가 움직이고 · 통계가 JSON이다. 쓰임을 끈 팔(gain 0 · tie 0)도 같은 길로 배운다."""
    kw = dict(brain2_cost_plast=0.001, **TALKY)
    w = World(small("stage4", "conflict", "brain2_lang", lang_hear_reward=20.0, **kw))
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
    a = w.s.alive
    q0 = b2.block_table(w.cfg)["lang_hr"][0] + b2.HR_Q0
    Q = w.s.b2[a][:, q0:q0 + NW * NA]
    assert Q.any() and (np.abs(Q) <= 1.0).all()
    smm = w.summary()
    assert smm["lang_hr_q_sd"] > 0.0 and set(smm["lang_hr_top"]) >= {"come", "bush", "kin"} and len(smm["lang_hr_top"]["come"]) == 3
    json.dumps(smm)
    z = World(small("stage4", "conflict", "brain2_lang", lang_hear_reward=20.0, lang_hear_reward_gain=0.0, lang_hear_tie=0.0, **kw))
    z.run(200)
    assert rel_residual(z) < 1e-9 and z.s.b2[z.s.alive][:, q0:q0 + NW * NA].any()


def test_old_checkpoint_branches_into_reward_on_and_on_roundtrips(tmp_path):
    """5) 보상 배움 앞 배치(버전 14)의 체크포인트를 켠 설정으로 branch 해도 돈다 · 켠 세계의 체크포인트는 저장 → 읽기로 이어 돌린 판이 끊지 않은 판과 같다."""
    w = World(small("stage4", "conflict", "brain2_lang", **TALKY, **WORLD_SLEEPY))
    w.run(120)
    path = ckpt.save(w, tmp_path / "old")
    nb14 = b2.block_table(w.cfg)["lang_hr"][0]
    with np.load(path) as z:
        arrays = {kk: z[kk] for kk in z.files}
    arrays["b2"] = arrays["b2"][:, :nb14]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = 14
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))
    on_cfg = small("stage4", "conflict", "brain2_lang", lang_hear_reward=20.0, **TALKY, **WORLD_SLEEPY)
    on, m = ckpt.load(path, cfg=on_cfg)
    assert m["b2_filled_from"][0] == nb14 and not on.s.b2[:, nb14:].any()
    on.run(150)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and on.s.b2[on.s.alive][:, nb14:].any()
    off, _ = ckpt.load(path)                                           # 꺼진 채로 읽으면 새 블록은 0 그대로
    off.run(60)
    assert not off.s.b2[:, nb14:].any()
    w2 = World(on_cfg)                                                 # 켠 세계의 저장 → 읽기 → 이어 돌리기
    w2.run(150)
    p2 = ckpt.save(w2, tmp_path / "on")
    r, _ = ckpt.load(p2)
    assert r.state_hash() == w2.state_hash()
    w2.run(60)
    r.run(60)
    assert r.state_hash() == w2.state_hash() and rel_residual(r) < 1e-9
