"""말 부위 둘째 묶음(기본 꺼짐 스위치 넷) 시험 — 남 · 지난 일 · 앞일 · 약속을 말할 재료.

  lang_third      hit · give · eat · pain의 m을 시야 안 가장 가까운 남의 것으로(3인칭 — 세계의 hear_pass가 적는다)
  lang_m_tau      사건 낱말 hit · give · eat · pain의 m을 지수 이동평균으로("아까 쳤다")
  lang_intent     eat · hit · go · stop · give의 m을 문을 지나기 전 겉질의 제안 크기로(예고 · 위협 · 약속)
  lang_self_bind  제가 낸 낱말을 N스텝 동안 제 떠올림에도 얹는다(말이 제 몸을 묶는 약한 약속)

꺼짐 = 옛 해시(장치를 넣기 전 코드에서 뜬 값) · 켬 = 에너지 장부가 닫힌다 · 옛 배치(버전 15) 체크포인트를 켠 설정으로 branch 해도 돈다.

    python3 -m pytest -q tests/test_brain2_lang2.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_brain2_lang import TALKY, W, WORLD_SLEEPY, blank, hear, ls, mk, said  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import lexicon as lx  # noqa: E402
from kkumteul.config import ACT_ATTACK, ACT_GIVE, ACT_SIG0, ACT_THRUST, BOUT_JAW, Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

# 장치를 넣기 전 코드에서 300스텝 돌려 뜬 상태 해시. 넷 다 끄면 이 값과 비트까지 같아야 한다.
PINNED_TALKY_OFF = "8458d255352ed8295f8484cefccac75384a30dce7edaac767565b056671465b5"         # 말 부위(TALKY · WORLD_SLEEPY)
PINNED_REWARD_ON = "61efe19cdfa58f20d678cc02def3fbea6cb8b3b2b586278aaf3d9e69acfda516"         # 위 + 듣는 쪽 보상 배움(lang_hear_reward 20) — 둘째 묶음 꼬리가 0이면 해시에서 빠져 버전 15와 같다

ARMS = dict(third=dict(lang_third=True), tau=dict(lang_m_tau=8.0), intent=dict(lang_intent=True), bind=dict(lang_self_bind=10))
ALL = dict(lang_third=True, lang_m_tau=8.0, lang_intent=True, lang_self_bind=10)


def _l2(lab) -> np.ndarray:
    return lab.block("lang_hr")[0, b2.HR_L2:b2.HR_L2 + b2.N_L2]


def _m(lab, w: str) -> float:
    return float(lab.block("lang_m")[0, W[w]])


def _cfg(**kw) -> Config:
    return small("stage4", "conflict", "brain2_lang", **TALKY, **WORLD_SLEEPY, **kw)


# =====================================================================================================================
# 틀: 설정 · 배치
# =====================================================================================================================
def test_config_defaults_layout_and_validation():
    c = Config()
    assert (c.lang_third, c.lang_m_tau, c.lang_intent, c.lang_self_bind) == (False, 0.0, False, 0)
    on = _cfg(**ALL)
    on.validate()
    p = b2.pack_brain_params(on)
    assert (p[b2.BQ_LG_THIRD], p[b2.BQ_LG_MTAU], p[b2.BQ_LG_INTENT], p[b2.BQ_LG_BIND]) == (1.0, 8.0, 1.0, 10.0)
    assert b2.BQ_LG_BIND == b2.BQ_FEAR_DIR - 1 and b2.BQ_LG_THIRD == b2.BQ_LG_VRANGE + 1        # 설정 묶음 맨 끝에 덧붙였다(앞 칸 번호는 그대로)
    assert (b2.LS_SB_K, b2.LS_SB_N, b2.N_LS) == (22, 23, 24)                                  # 비어 있던 자리를 썼다
    assert b2.block_table(on)["lang_hr"][1] == b2.HR_L2 + b2.N_L2 and (b2.B2_HR_TAIL, b2.B2_L2_TAIL) == (b2.HR_L2, b2.N_L2)
    assert b2.B2_VERSION == 20 and 15 in b2.B2_READABLE and 17 in b2.B2_READABLE
    ov = Config().with_overrides(["preset=stage4", "preset=brain2_lang", "lang_third=1", "lang_m_tau=5", "lang_intent=1", "lang_self_bind=10"])
    assert (ov.lang_third, ov.lang_m_tau, ov.lang_intent, ov.lang_self_bind) == (True, 5.0, True, 10)
    for bad in (dict(lang_m_tau=0.5), dict(lang_m_tau=-1.0), dict(lang_m_tau=1001.0), dict(lang_self_bind=-1), dict(lang_self_bind=1001)):
        with pytest.raises(ValueError):
            _cfg(**bad).validate()
    for kw in ARMS.values():                                               # 말 부위 없이
        with pytest.raises(ValueError):
            small("stage4", "conflict", "brain2", **kw).validate()
    with pytest.raises(ValueError):                                        # 3인칭은 몸의 see_slot(body_sig 또는 body_face)이 있어야
        _cfg(lang_third=True, brain2_amyg=False, body_sig=False, body_face=False).validate()


# =====================================================================================================================
# 뇌만(Lab): 스위치마다 m이 무엇을 읽는가
# =====================================================================================================================
def test_off_keeps_new_cells_zero_and_old_meanings():
    lab = mk(0, voice=0.9)
    lab.u_fixed[0, ACT_ATTACK] = 0.6
    lab.step(blank(lab))
    assert said(lab) and not _l2(lab).any() and ls(lab, b2.LS_SB_K) == 0.0 and ls(lab, b2.LS_SB_N) == 0.0
    assert _m(lab, "hit") == pytest.approx(0.6, abs=1e-6)


def test_third_takes_cells_from_hear_pass_and_keeps_own_act_for_others():
    lab = mk(0, voice=0.0, lang_third=True, body_sig=True)                # 3인칭은 몸의 see_slot을 읽으므로 설정 검사가 body_sig를 요구한다
    lab.u_fixed[0, ACT_ATTACK] = 0.6
    l2 = _l2(lab)
    l2[b2.L2_TH0:b2.L2_TH0 + 4] = (0.3, 0.2, 0.9, 0.5)                    # 세계의 hear_pass가 적었을 남의 hit · give · eat · pain
    body = np.zeros(b2.N_BI)
    body[b2.BI_PAIN] = 0.1
    lab.step(blank(lab), body)
    assert [_m(lab, w) for w in ("hit", "give", "eat", "pain")] == pytest.approx([0.3, 0.2, 0.9, 0.5], abs=1e-6)
    assert l2[b2.L2_OWN_HIT] == pytest.approx(0.6, abs=1e-6) and l2[b2.L2_OWN_GIVE] == 0.0   # 제 행동은 남이 읽을 칸에
    assert not l2[b2.L2_EMA0:].any()


def test_m_tau_is_an_exponential_moving_average_of_event_words():
    tau = 4.0
    lab = mk(0, voice=0.0, lang_m_tau=tau)
    lab.u_fixed[0, ACT_ATTACK] = 1.0
    lab.step(blank(lab))
    assert _m(lab, "hit") == pytest.approx(1.0 / tau, abs=1e-6)
    lab.u_fixed[0, ACT_ATTACK] = 0.0
    lab.step(blank(lab))
    assert _m(lab, "hit") == pytest.approx(0.25 * 0.75, abs=1e-6)          # "아까 쳤다" — 줄어들며 남는다
    body = np.zeros(b2.N_BI)
    body[b2.BI_PAIN] = 0.8
    lab.step(blank(lab), body)
    assert _m(lab, "pain") == pytest.approx(0.8 / tau, abs=1e-6)
    assert _l2(lab)[b2.L2_EMA0 + 3] == pytest.approx(0.2, abs=1e-6) and not _l2(lab)[:b2.L2_EMA0].any()


def test_intent_reads_the_proposal_before_the_gate_not_what_happened():
    lab = mk(0, voice=0.0, lesion=False, lang_intent=True)                 # 문이 있다: 실제 명령 = 문 × 제안
    jaw = lab.cfg.body_out0 + BOUT_JAW
    lab.u_fixed[0, ACT_ATTACK] = 0.8
    lab.u_fixed[0, ACT_GIVE] = 0.4
    lab.u_fixed[0, ACT_THRUST] = 0.7
    if jaw < lab.cfg.n_out:
        lab.u_fixed[0, jaw] = 0.5
    act = lab.step(blank(lab))
    chu = lab.block("ch_u")[0]
    assert _m(lab, "hit") == pytest.approx(chu[b2.CH_STRIKE], abs=1e-6) == pytest.approx(0.8, abs=1e-6)
    assert _m(lab, "give") == pytest.approx(0.4, abs=1e-6) and _m(lab, "go") == pytest.approx(0.7, abs=1e-6)
    assert _m(lab, "stop") == pytest.approx(0.3, abs=1e-6)
    if jaw < lab.cfg.n_out:
        assert _m(lab, "eat") == pytest.approx(0.5, abs=1e-6)
    assert act[0, ACT_ATTACK] < 0.8 - 1e-3                                 # 문이 다 열리지는 않는다 — 의도는 일어난 일보다 크다
    off = mk(0, voice=0.0, lesion=False)
    off.u_fixed[...] = lab.u_fixed
    act0 = off.step(blank(off))
    assert _m(off, "hit") == pytest.approx(act0[0, ACT_ATTACK], abs=1e-6)  # 끄면 옛 뜻(문 지난 명령)
    les = mk(0, voice=0.0, lang_intent=True)                              # 문 병변: 제안이 곧 명령
    les.u_fixed[0, ACT_THRUST] = -0.6
    les.step(blank(les))
    assert _m(les, "go") == 0.0 and _m(les, "stop") == pytest.approx(0.4, abs=1e-6)


def test_self_bind_sets_when_speaking_evokes_own_word_like_hearing_and_runs_out():
    n = 3
    lab = mk(0, voice=0.9, lang_self_bind=n)
    lab.step(blank(lab))
    w = said(lab)
    assert w and ls(lab, b2.LS_SB_K) == W[w] + 1 and ls(lab, b2.LS_SB_N) == n
    s = lab.block("lang_s")
    s[0, b2.LS_SB_K] = W["no"] + 1                                         # 묶인 낱말을 no로 — 들은 no처럼 제 문턱을 민다
    s[0, b2.LS_SB_N] = n
    lab.u_fixed[0, ACT_SIG0] = 0.0                                         # 더 말하지 않는다(묶임을 덮지 않게)
    lab.step(blank(lab))
    ref = mk(0, voice=0.0)
    hear(ref, "no")
    ref.step(blank(ref))
    assert ls(lab, b2.LS_PUSH) > 0.0 and ls(lab, b2.LS_PUSH) == pytest.approx(ls(ref, b2.LS_PUSH), abs=1e-6)
    assert ls(lab, b2.LS_SB_N) == n - 1 and ls(lab, b2.LS_EV) == 0.0      # 들은 떠올림의 세기 칸은 안 건드린다
    lab.step(blank(lab))
    lab.step(blank(lab))
    assert ls(lab, b2.LS_SB_N) == 0.0 and ls(lab, b2.LS_SB_K) == 0.0 and ls(lab, b2.LS_PUSH) > 0.0   # N스텝째까지 얹는다
    lab.step(blank(lab))
    assert ls(lab, b2.LS_PUSH) == 0.0                                      # 다 풀렸다
    assert lx.LEX_EV[W["no"], 0, 0] == lx.LE_PUSH


# =====================================================================================================================
# 세계: 꺼짐 = 옛 해시 · 켬 = 장부가 닫히고 통계가 일한다 · 옛 체크포인트에서 branch
# =====================================================================================================================
NEW_STATS = ("lang_third", "lang_ema", "lang_intent", "lang_bind")


def test_all_off_equals_old_hash_and_reward_on_hash_unchanged():
    w = World(_cfg())
    w.run(300)
    assert w.state_hash() == PINNED_TALKY_OFF
    assert not w.s.b2[:, -b2.N_L2:].any() and not any(kk.startswith(NEW_STATS) for kk in w.summary())
    r = World(_cfg(lang_hear_reward=20.0))
    r.run(300)
    assert r.state_hash() == PINNED_REWARD_ON


@pytest.mark.parametrize("arm", ["third", "tau", "intent", "bind", "all"])
def test_world_each_switch_runs_ledger_closes_and_stat_shows_it_works(arm):
    kw = ALL if arm == "all" else ARMS[arm]
    w = World(_cfg(**kw))
    k2 = b2.block_table(w.cfg)["lang_hr"][0] + b2.HR_L2
    th_nz = 0.0
    for _ in range(20):                                                    # 3인칭 m은 사건이 있을 때만 0이 아니다 — 스텝마다 본다
        w.run(10)
        th_nz = max(th_nz, float(w.s.b2[w.s.alive, k2 + b2.L2_TH0:k2 + b2.L2_TH0 + 4].max()))
    w.check_sane()
    assert rel_residual(w) < 1e-9
    sm = w.summary()
    json.dumps(sm)
    if "lang_third" in kw:
        assert 0.0 < sm["lang_third_seen"] <= 1.0 and 0.0 <= sm["lang_third_nz"] <= 1.0 and th_nz > 0.0
        assert sorted(sm["lang_third_m"]) == sorted(("hit", "give", "eat", "pain"))
    else:
        assert th_nz == 0.0
    if "lang_m_tau" in kw:
        assert max(sm["lang_ema_m"].values()) > 0.0
    if "lang_intent" in kw:
        assert max(sm["lang_intent_m"].values()) > 0.0
    if "lang_self_bind" in kw:
        assert 0.0 < sm["lang_bind_frac"] <= 1.0


def _as_v15(path):
    """저장한 체크포인트를 둘째 묶음 앞 배치(버전 15)로 고쳐 쓴다: b2 줄 끝 N_L2칸을 잘라 내고 기록의 버전 · sha256을 맞춘다."""
    with np.load(path) as z:
        arrays = dict((kk, z[kk]) for kk in z.files)
    nb15 = arrays["b2"].shape[1] - sum(b2.block_table(ckpt.read_config(path))[k][1] for k in ("gate_e", "hab", "combo", "combo2")) - b2.N_L2      # 뒤에 덧붙은 gate_e · hab도 버전 15에는 없었다
    arrays["b2"] = arrays["b2"][:, :nb15]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = 15
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))
    return nb15


def test_v15_checkpoint_branches_into_each_switch(tmp_path):
    w = World(_cfg())
    w.run(120)
    path = ckpt.save(w, tmp_path.joinpath("old"))
    nb15 = _as_v15(path)
    for arm, kw in list(ARMS.items()) + [("all", ALL)]:
        on, m = ckpt.load(path, cfg=_cfg(**kw))
        assert m["b2_filled_from"][0] == nb15 and not on.s.b2[:, nb15:].any(), arm
        on.run(100)
        on.check_sane()
        assert rel_residual(on) < 1e-9, arm
        a = on.s.alive
        if "lang_third" in kw or "lang_m_tau" in kw:
            assert on.s.b2[a, nb15:].any(), arm
        if "lang_self_bind" in kw:
            ks = b2.block_table(on.cfg)["lang_s"][0]
            assert (on.s.b2[a, ks + b2.LS_SB_N] > 0).any(), arm
    off, _ = ckpt.load(path)                                               # 꺼진 채로 읽으면 새 칸은 0 그대로
    off.run(60)
    assert not off.s.b2[:, nb15:].any()


def test_switches_on_checkpoint_roundtrips_and_branching_off_clears(tmp_path):
    w2 = World(_cfg(**ALL))                                                # 켠 세계의 저장 → 읽기 → 이어 돌리기 = 끊지 않은 판
    w2.run(150)
    p2 = ckpt.save(w2, tmp_path.joinpath("on"))
    r, _ = ckpt.load(p2)
    assert r.state_hash() == w2.state_hash()
    w2.run(60)
    r.run(60)
    assert r.state_hash() == w2.state_hash() and rel_residual(r) < 1e-9
    off2, _ = ckpt.load(p2, cfg=_cfg())                                    # 켠 판을 끈 설정으로 branch: 둘째 묶음 칸을 비운다
    ks = b2.block_table(off2.cfg)["lang_s"][0]
    assert not off2.s.b2[:, -b2.N_L2:].any() and not off2.s.b2[:, ks + b2.LS_SB_K:ks + b2.LS_SB_N + 1].any()
