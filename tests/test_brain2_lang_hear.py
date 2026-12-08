"""듣는 쪽 평생 배움(lang_hear_eta · lang_hear_learn): 들은 낱말 k가 뒤따라 오는 뜻 m_j를 예측하게 배우고(V[k, j] — 델타 규칙), 그 낱말을 들으면 배운 뜻의 감각 칸을 떠올린다.
기본(lang_hear_eta = 0)은 옛 동작과 비트까지 같다.
"""
import hashlib
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_brain2_lang import ANG, TALKY, W, WORLD_SLEEPY, _make_old, blank, hear, ls, mk  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import lexicon as lx  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

NW = lx.N_WORDS
ETA = 0.1

# 듣는 쪽 평생 배움을 넣기 전의 코드(차례 47 기준 커밋 직전)로 같은 세계를 300스텝 돌려 얻은 해시(b2 줄은 lang_hs 블록 끝까지 — 뒤에 덧붙은 lang_v는 뺀다)
PINNED_LANG_300 = "4f6c3dd7ff7cacd797043b050bba15388ab3d53403da1bc3754f24ef1d4aa6cb"            # small stage4 conflict brain2_lang + TALKY
PINNED_LANG_ETA_300 = "d0e24c64f37596adec8d7e089de4c3d9263aa8e8e8e1c6547fce717e387f7e70"        # 같은 코드 · 말하는 쪽 평생 배움 lang_eta = 0.05 · 배움 비용 · 잠 문턱 낮춤


def _V(lab) -> np.ndarray:
    return lab.block("lang_v")[0].reshape(NW, NW).copy()


def _m(lab) -> np.ndarray:
    return lab.block("lang_m")[0].astype(np.float64).copy()


def _ng(cfg) -> int:
    gt = b2.block_table(cfg, genes=True)
    return gt["lang_dir"][0] + gt["lang_dir"][1]


def _hash300(**kw) -> tuple:
    w = World(small("stage4", "conflict", "brain2_lang", **kw))
    w.run(300)
    tab = b2.block_table(w.cfg)
    nb = tab["lang_hs"][0] + tab["lang_hs"][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :_ng(w.cfg)] if name == "b2g" else arr))     # 유전자 줄은 lang_dir 블록 끝까지(뒤에 붙은 am_flee 등은 고정값 뒤에 생김)
        h.update(name.encode())
        h.update(a.tobytes())
    return h.hexdigest(), w


def _hear_set(lab, k, j, v):
    lab.block("lang_v")[0, k * NW + j] = v


def test_config_slots_default_and_validation():
    cfg = Config()
    assert cfg.lang_hear_eta == 0.0 and cfg.lang_hear_learn == 1.0
    p = b2.pack_brain_params(cfg)
    assert len(p) == len(b2._BQ) and p[b2.BQ_LG_HEAR_ETA] == 0.0 and p[b2.BQ_LG_LEARN] == 1.0
    on = Config.from_dict({**cfg.to_dict(), "lang_hear_eta": ETA, "lang_hear_learn": 2.0})
    q = b2.pack_brain_params(on)
    assert q[b2.BQ_LG_HEAR_ETA] == pytest.approx(ETA) and q[b2.BQ_LG_LEARN] == pytest.approx(2.0)
    for bad in (dict(lang_hear_eta=-0.1), dict(lang_hear_eta=1.5), dict(lang_hear_learn=-1.0)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", "brain2_lang", **bad).validate()


def test_eta_zero_is_bit_identical_to_the_code_before_hearing_learning():
    """1) lang_hear_eta = 0이면(lang_hear_learn이 얼마든) 옛 동작과 한 비트도 안 다르다. V · 흔적 칸은 한 칸도 안 움직인다."""
    h, w = _hash300(**TALKY)
    assert h == PINNED_LANG_300
    tab = b2.block_table(w.cfg)
    assert not w.s.b2[:, tab["lang_v"][0]:].any()
    ks = tab["lang_s"][0]
    assert not w.s.b2[:, ks + b2.LS_HT_K:ks + b2.LS_HT_A + 1].any()
    assert "lang_hear_v_mean" not in w.summary()
    h2, w2 = _hash300(lang_hear_learn=3.0, **TALKY)
    assert h2 == PINNED_LANG_300 and not w2.s.b2[:, tab["lang_v"][0]:].any()
    h3, _ = _hash300(lang_eta=0.05, brain2_cost_plast=0.001, **TALKY, **WORLD_SLEEPY)
    assert h3 == PINNED_LANG_ETA_300                                  # 말하는 쪽 평생 배움을 켠 세계도


def test_delta_rule_moves_the_heard_row_toward_the_sensed_meaning():
    """2) 낱말 k를 계속 듣고 감각이 일정하면 V[k, ·]가 m 쪽으로 다가간다(다른 줄은 0 그대로 · 같은 스텝의 m은 안 쓴다)."""
    lab = mk(0, voice=0.0, lang_hear_eta=ETA)
    o = blank(lab)
    o[0, 3] = 0.9                                                     # 먹이가 보인다(m_food = 0.9) · 상수 칸 → m_me = 1
    k = W["you"]
    hear(lab, "you", ANG)
    lab.step(o)
    assert not lab.block("lang_v").any()                              # 들은 스텝에는 아직 배우지 않는다(흔적만 남는다)
    assert ls(lab, b2.LS_HT_K) == k + 1 and ls(lab, b2.LS_HT_A) == 1.0
    m = _m(lab)
    assert m[W["food"]] == pytest.approx(0.9, abs=1e-6) and m[W["me"]] == 1.0
    n = 12
    keep = [j for j in range(NW) if j not in (W["hit"], W["give"])]       # hit · give는 문 지난 명령이라 스텝 끝에 다시 적힌다
    prev = _V(lab)[k]
    for i in range(n):
        hear(lab, "you", ANG)
        lab.step(o)
        v = _V(lab)
        mm = _m(lab)
        assert np.allclose(v[k, keep], prev[keep] + ETA * (mm[keep] - prev[keep]), atol=1e-5)   # 낱말을 들은 스텝마다 흔적 1로 델타 규칙 한 걸음
        assert np.allclose(v[k, [W["me"], W["food"]]], np.array([1.0, 0.9]) * (1.0 - (1.0 - ETA) ** (i + 1)), atol=1e-5)    # 일정한 둘은 닫힌 꼴
        prev = v[k].copy()
    assert not np.delete(v, k, axis=0).any() and (0.0 <= v).all() and (v <= 1.0).all()
    assert v[k, W["me"]] > v[k, W["food"]] > 0.5 and v[k, W["pain"]] == 0.0                # 늘 참인 것 · 보이는 것은 오르고 없는 것은 0


def test_trace_decays_keeps_only_the_latest_word_and_stops_below_threshold():
    lab = mk(0, voice=0.0, lang_hear_eta=ETA, lang_elig=0.5)
    o = blank(lab)
    hear(lab, "food", 0.0)
    lab.step(o)
    hear(lab, "pain", 0.0)                                            # 곧바로 다른 낱말 — 흔적은 하나뿐이라 덮인다
    lab.step(o)
    assert ls(lab, b2.LS_HT_K) == W["pain"] + 1 and ls(lab, b2.LS_HT_A) == 1.0
    v1 = _V(lab)
    assert v1[W["food"], W["me"]] == pytest.approx(ETA, abs=1e-6) and not v1[W["pain"]].any()      # food 줄은 한 걸음(흔적 1), pain 줄은 아직
    hear(lab, "", 0.0)
    amps = []
    for _ in range(14):
        lab.step(o)
        amps.append(ls(lab, b2.LS_HT_A))
    assert amps[0] == pytest.approx(0.5) and amps[1] == pytest.approx(0.25)                # 스텝마다 lang_elig 몫으로 줄어든다
    vf = _V(lab)
    lab.step(o)
    assert np.array_equal(_V(lab), vf)                                                    # 세기 < 1e-3이면 배우지 않는다
    want = 1.0
    for i in range(10):                                                                   # 1 · 1/2 · 1/4 … 한 걸음씩(0.00195까지 — 그 아래는 안 배운다)
        want *= 1.0 - ETA * 0.5 ** i
    assert vf[W["pain"], W["me"]] == pytest.approx(1.0 - want, abs=1e-5)


def test_learned_evocation_adds_the_sensory_effect_of_the_meaning_word():
    """3) V[k, j]가 찬 개체는 k를 들을 때 j의 감각 칸 쪽 효과(여기서는 food의 시야 칸)를 e = hear_learn × 믿음 × lang_evoke × V만큼 더 얹는다."""
    k, j = W["you"], W["food"]
    base = mk(0, voice=0.0, lang_hear_eta=ETA)
    full = mk(0, voice=0.0, lang_hear_eta=ETA)
    _hear_set(full, k, j, 1.0)
    hear(base, "you", ANG)
    hear(full, "you", ANG)
    o = blank(base)
    base.step(o)
    full.step(o)
    cfg = base.cfg
    e = 1.0 * cfg.lang_trust * cfg.lang_evoke * 1.0                   # lang_hear_tie는 곱하지 않는다
    S = base.nsec
    sec = min(max(int(math.floor((ANG + cfg.vision_fov / 2) / cfg.vision_fov * S)), 0), S - 1)
    diff = full.obs[0].astype(np.float64) - base.obs[0]
    want = np.zeros_like(diff)
    want[sec] = e                                                     # food의 떠올림 줄: 먹이 시야 칸(채널 0) + 말한 쪽 방위
    assert np.allclose(diff, want, atol=1e-6), np.flatnonzero(np.abs(diff - want) > 1e-6)
    half = mk(0, voice=0.0, lang_hear_eta=ETA)                        # 반쯤 찬 V는 반만큼
    _hear_set(half, k, j, 0.5)
    hear(half, "you", ANG)
    half.step(o)
    assert (half.obs[0, sec] - base.obs[0, sec]) == pytest.approx(0.5 * e, abs=1e-6)
    z = mk(0, voice=0.0, lang_hear_eta=ETA, lang_hear_learn=0.0)      # lang_hear_learn = 0이면 배운 떠올림이 없다
    _hear_set(z, k, j, 1.0)
    hear(z, "you", ANG)
    z.step(o)
    assert np.array_equal(z.obs[0], base.obs[0])
    d = mk(0, voice=0.0, lang_hear_eta=ETA, lang_hear_learn=2.0)      # 세기에 곱한다
    _hear_set(d, k, j, 1.0)
    hear(d, "you", ANG)
    d.step(o)
    assert (d.obs[0, sec] - base.obs[0, sec]) == pytest.approx(2.0 * e, abs=1e-6)


def test_learned_evocation_works_without_the_innate_pair_and_needs_trust():
    """lang_hear_tie = 0(타고난 짝을 끈 대조 팔)에서도 배운 떠올림은 일한다. 믿음 유전자가 0이면(귀를 닫으면) 배운 떠올림도 없다."""
    k, j = W["you"], W["food"]
    base = mk(0, voice=0.0, lang_hear_eta=ETA, lang_hear_tie=0.0)
    full = mk(0, voice=0.0, lang_hear_eta=ETA, lang_hear_tie=0.0)
    _hear_set(full, k, j, 1.0)
    o = blank(base)
    for lab in (base, full):
        hear(lab, "you", ANG)
        lab.step(o)
    assert ls(base, b2.LS_EV) == 0.0 and ls(full, b2.LS_EV) == 0.0                       # 타고난 떠올림은 없다
    diff = full.obs[0].astype(np.float64) - base.obs[0]
    assert np.count_nonzero(np.abs(diff) > 1e-6) == 1 and diff.max() == pytest.approx(full.cfg.lang_trust * full.cfg.lang_evoke, abs=1e-6)
    deaf = mk(0, voice=0.0, lang_hear_eta=ETA, lang_trust=0.0)
    ref = mk(0, voice=0.0, lang_hear_eta=ETA, lang_trust=0.0)
    _hear_set(deaf, k, j, 1.0)
    for lab in (deaf, ref):
        hear(lab, "you", ANG)
        lab.step(o)
    assert np.array_equal(deaf.obs[0], ref.obs[0])                                       # 귀를 닫으면 배운 떠올림도 없다(낱말이 무엇인지는 뇌 입력으로 들어온다)


@pytest.mark.parametrize("meaning", ["no", "yes", "come", "away", "good", "bad"])
def test_learned_evocation_leaves_the_innate_reflex_rows_alone(meaning):
    """돌기 · 문턱 밀기 · 도파민은 타고난 반사라 배운 몫에 안 든다(no · yes · come · away 전부, good · bad는 감각 칸 줄만)."""
    k, j = W["you"], W[meaning]
    a = mk(0, voice=0.0, lang_hear_eta=ETA, lang_da=0.5)
    b = mk(0, voice=0.0, lang_hear_eta=ETA, lang_da=0.5)
    _hear_set(a, k, j, 1.0)
    o = blank(a)
    for lab in (a, b):
        hear(lab, "you", 0.4)
        lab.step(o)
    assert ls(a, b2.LS_PUSH) == ls(b, b2.LS_PUSH) and ls(a, b2.LS_TURN) == ls(b, b2.LS_TURN)
    assert a.block("nm_burst")[0, 0] == pytest.approx(b.block("nm_burst")[0, 0], abs=1e-6)
    sense_rows = [r for r in lx.LEXICON[j][3] if int(r[0]) in (lx.LE_VIS, lx.LE_ADD, lx.LE_MUL)]
    if not sense_rows:                                                # 감각 칸 쪽 줄이 하나도 없는 낱말: 입력이 하나도 안 달라진다
        assert np.array_equal(a.obs[0], b.obs[0])
    else:
        assert not np.array_equal(a.obs[0], b.obs[0])


def test_world_learns_ledger_closes_stats_and_newborns_start_empty():
    kw = dict(brain2_cost_plast=0.001, lang_hear_eta=0.05, **TALKY)
    w = World(small("stage4", "conflict", "brain2_lang", **kw))
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()                 # 6) 듣는 쪽 평생 배움을 켠 채 에너지 장부가 닫힌다
    tab = b2.block_table(w.cfg)
    c0 = tab["lang_v"][0]
    a = w.s.alive
    V = w.s.b2[:, c0:c0 + NW * NW][a].reshape(-1, NW, NW)
    assert V.any() and (V >= 0.0).all() and (V <= 1.0).all() and w.lang_tot[NW] > 100
    summ = w.summary()
    mean = float(V.mean())
    assert summ["lang_hear_v_mean"] == pytest.approx(mean, rel=1e-4) and mean > 0.0
    diag = float(np.einsum("nkk->nk", V).mean())
    off = float((V.sum(axis=(1, 2)) - np.einsum("nkk->nk", V).sum(axis=1)).mean() / (NW * (NW - 1)))
    assert summ["lang_hear_v_diag"] == pytest.approx(diag, rel=1e-4) and summ["lang_hear_v_off"] == pytest.approx(off, rel=1e-4)
    assert mean == pytest.approx((diag * NW + off * (NW - 1) * NW) / (NW * NW), rel=1e-3)
    seen = 0                                                                                # 4) 태어난 개체의 V는 0(유전 아님 · 부모의 것을 안 받는다)
    ks = tab["lang_s"][0]
    for _ in range(300):
        w.run(1)
        t = w.step_no - 1
        new = w.s.alive & (w.s.birth_step == t) & (w.s.parent >= 0)
        if new.any():
            seen += int(new.sum())
            assert not w.s.b2[new][:, c0:c0 + NW * NW].any()
            assert not w.s.b2[new][:, ks + b2.LS_HT_K:ks + b2.LS_HT_A + 1].any()
    assert seen > 0 and w.s.b2[w.s.alive][:, c0:c0 + NW * NW].any()                        # 새끼는 있었고 어른의 V는 여전히 차 있다
    w.check_sane()
    assert rel_residual(w) < 1e-9


def test_checkpoint_round_trip_keeps_V_and_resume_equals_uninterrupted(tmp_path):
    """5) 저장 → 읽기에서 V가 남고, 이어 돈 판이 끊지 않고 돈 판과 같다."""
    kw = dict(lang_hear_eta=0.05, **TALKY, **WORLD_SLEEPY)
    w = World(small("stage4", "conflict", "brain2_lang", **kw))
    w.run(150)
    c0, cn = b2.block_table(w.cfg)["lang_v"]
    assert w.s.b2[w.s.alive][:, c0:c0 + cn].any()
    path = ckpt.save(w, tmp_path / "ck")
    w2, meta = ckpt.load(path)
    assert meta["b2_filled_from"] is None and np.array_equal(w2.s.b2[:, c0:c0 + cn], w.s.b2[:, c0:c0 + cn]) and w2.state_hash() == w.state_hash()
    w.run(100)
    w2.run(100)
    assert w2.state_hash() == w.state_hash() and rel_residual(w2) < 1e-9


def test_version12_checkpoint_loads_with_empty_V_and_learning_switches_on(tmp_path):
    """옛 체크포인트(lang_v 블록이 없는 버전 12)에서 이어 돌 수 있다: V는 0에서 시작해 배운다."""
    w = World(small("stage4", "conflict", "brain2_lang", **TALKY, **WORLD_SLEEPY))
    w.run(150)
    path = ckpt.save(w, tmp_path / "ck")
    nb12, ng12 = _make_old(path, w, 12, "lang_v", "lang_tie")
    on_cfg = small("stage4", "conflict", "brain2_lang", lang_hear_eta=0.05, **TALKY, **WORLD_SLEEPY)
    on, meta = ckpt.load(path, cfg=on_cfg)
    assert meta["b2_filled_from"][0] == nb12
    c0, cn = b2.block_table(on.cfg)["lang_v"]
    assert c0 == nb12 and not on.s.b2[:, c0:c0 + cn].any()
    on.run(120)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all() and on.s.b2[on.s.alive][:, c0:c0 + cn].any()
    off, _ = ckpt.load(path)                                          # 꺼진 채로 읽으면 V는 0 그대로
    off.run(60)
    assert not off.s.b2[:, c0:c0 + cn].any()


# =====================================================================================================================
# 배경 대비(lang_hear_contrast · lang_hear_bar_rate): 소리가 배경보다 더 예고하는 것만 배운다
# =====================================================================================================================
CON = dict(lang_hear_eta=ETA, lang_hear_contrast=1.0)
PINNED_HEAR_ETA_300 = "0763d2d4f83aa7d020200c24646ddc1116e6e671d5b90bf8a98b7faed6279709"         # 배경 대비 넣기 전의 코드로 같은 세계(lang_hear_eta = 0.05 · 말하는 쪽 평생 배움 꺼짐 · 잠 문턱 낮춤)를 300스텝 돌려 얻은 해시(b2 줄은 lang_v 블록 끝까지)


def _bar(lab) -> np.ndarray:
    return lab.block("lang_vbar")[0].astype(np.float64).copy()


def test_contrast_config_slots_and_validation():
    cfg = Config()
    assert cfg.lang_hear_contrast == 0.0 and cfg.lang_hear_bar_rate == 0.01
    p = b2.pack_brain_params(cfg)
    assert p[b2.BQ_LG_CONTRAST] == 0.0 and p[b2.BQ_LG_BAR_RATE] == pytest.approx(0.01)
    on = Config.from_dict({**cfg.to_dict(), "lang_hear_contrast": 1.0, "lang_hear_bar_rate": 0.05})
    q = b2.pack_brain_params(on)
    assert q[b2.BQ_LG_CONTRAST] == 1.0 and q[b2.BQ_LG_BAR_RATE] == pytest.approx(0.05)
    for bad in (dict(lang_hear_contrast=-0.1), dict(lang_hear_contrast=1.5), dict(lang_hear_bar_rate=-0.1), dict(lang_hear_bar_rate=1.5)):
        with pytest.raises(ValueError):
            small("stage4", "conflict", "brain2_lang", **bad).validate()


def test_contrast_zero_is_bit_identical_and_never_touches_mbar():
    """1) lang_hear_contrast = 0이면(lang_hear_bar_rate가 얼마든) lang_hear_eta를 켠 판도 배경 대비를 넣기 전과 한 비트도 안 다르고, mbar 칸은 0 그대로다."""
    for kw in (dict(), dict(lang_hear_bar_rate=0.5)):
        w = World(small("stage4", "conflict", "brain2_lang", lang_hear_eta=0.05, **kw, **TALKY, **WORLD_SLEEPY))
        w.run(300)
        tab = b2.block_table(w.cfg)
        nb = tab["lang_v"][0] + tab["lang_v"][1]
        h = hashlib.sha256()
        for name, arr in sorted(w.state_arrays().items()):
            if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
                arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
            if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
                continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
            a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :_ng(w.cfg)] if name == "b2g" else arr))     # 유전자 줄은 lang_dir 블록 끝까지(뒤에 붙은 am_flee 등은 고정값 뒤에 생김)
            h.update(name.encode())
            h.update(a.tobytes())
        assert h.hexdigest() == PINNED_HEAR_ETA_300
        assert w.s.b2[:, tab["lang_v"][0]:tab["lang_v"][0] + NW * NW].any() and not w.s.b2[:, tab["lang_vbar"][0]:].any()
        assert "lang_hear_v_sd" in w.summary()


def test_contrast_constant_sense_gives_no_prediction():
    """2) m이 늘 같은 값이고 mbar가 그 값이면(배경과 같다) 낱말을 계속 들어도 V는 0 쪽에 머문다. 대비를 끄면 같은 입력에서 V가 m 쪽으로 간다."""
    k = W["you"]
    out = {}
    for name, extra in (("con", CON), ("off", dict(lang_hear_eta=ETA))):
        lab = mk(0, voice=0.0, **extra)
        o = blank(lab)
        o[0, 3] = 0.9
        hear(lab, "you", ANG)
        lab.step(o)
        if name == "con":
            lab.block("lang_vbar")[0, :] = lab.block("lang_m")[0, :]       # 배경 = 지금의 m
        for _ in range(30):
            hear(lab, "you", ANG)
            lab.step(o)
        out[name] = (_V(lab), lab)
    keep = [W["me"], W["food"], W["pain"]]
    v, lab = out["con"]
    assert np.abs(v[k, keep]).max() < 1e-3, v[k, keep]
    assert np.allclose(_bar(lab)[[W["me"], W["food"]]], [1.0, 0.9], atol=1e-5)               # 배경은 일정한 m 그대로
    assert out["off"][0][k, W["me"]] > 0.9 and out["off"][0][k, W["food"]] > 0.8


def test_contrast_only_the_cue_followed_meaning_is_learned():
    """3) 낱말 k를 들은 뒤에만 m_food가 오르면 V[k, food] > 0이고, 늘 같은 j(me · pain)는 0 근처다. 안 들은 줄은 0이다."""
    k, j = W["you"], W["food"]
    lab = mk(0, voice=0.0, **CON)
    on = blank(lab)
    on[0, 3] = 0.9
    off = blank(lab)
    hear(lab, "you", ANG)
    lab.step(off)
    lab.block("lang_vbar")[0, W["me"]] = 1.0
    lab.block("lang_vbar")[0, W["food"]] = 0.9 / 8
    for _ in range(12):
        hear(lab, "you", ANG)
        lab.step(off)                                                 # 낱말을 들은 스텝(m_food = 0)
        hear(lab, "", 0.0)
        lab.step(on)                                                  # 바로 다음 스텝에 먹이가 보인다(흔적 1로 배운다)
        for _ in range(6):
            lab.step(off)
    v = _V(lab)
    assert v[k, j] > 0.15, v[k, j]
    assert abs(v[k, W["me"]]) < 0.05 and abs(v[k, W["pain"]]) < 0.02
    assert v[k, j] > 5 * max(abs(v[k, W["me"]]), abs(v[k, W["pain"]]))
    assert not np.delete(v, k, axis=0).any() and (-1.0 <= v).all() and (v <= 1.0).all()


def test_contrast_negative_V_lowers_the_meaning_cell_and_mul_needs_positive():
    """3b) V < 0이면 그 뜻의 시야 칸을 낮춘다(LE_ADD · LE_VIS는 V 그대로). LE_MUL 줄은 V > 0일 때만 일한다."""
    k, j = W["you"], W["food"]
    base = mk(0, voice=0.0, **CON)
    neg = mk(0, voice=0.0, **CON)
    pos = mk(0, voice=0.0, **CON)
    _hear_set(neg, k, j, -1.0)
    _hear_set(pos, k, j, 1.0)
    o = blank(base)
    o[0, :base.nsec] = 0.5                                            # 먹이 시야 칸에 값이 있어야 낮춤이 보인다
    for lab in (base, neg, pos):
        hear(lab, "you", ANG)
        lab.step(o)
    cfg = base.cfg
    e = cfg.lang_trust * cfg.lang_evoke
    dn = neg.obs[0].astype(np.float64) - base.obs[0]
    dp = pos.obs[0].astype(np.float64) - base.obs[0]
    assert np.allclose(dn, -dp, atol=1e-6) and dn.min() == pytest.approx(-e, abs=1e-6) and dp.max() == pytest.approx(e, abs=1e-6)
    muls = [(w, q) for w in range(NW) for q in range(lx.MAX_EV) if int(lx.LEX_EV[w, q, 0]) == lx.LE_MUL]
    if muls:                                                          # 곱 효과만 있는 낱말이면 V < 0은 아무것도 안 한다
        w_, _q = muls[0]
        if all(int(lx.LEX_EV[w_, q, 0]) in (lx.LE_MUL, lx.LE_NONE) for q in range(lx.MAX_EV)):
            a = mk(0, voice=0.0, **CON)
            c = mk(0, voice=0.0, **CON)
            _hear_set(a, k, w_, -1.0)
            for lab in (a, c):
                hear(lab, "you", ANG)
                lab.step(o)
            assert np.array_equal(a.obs[0], c.obs[0])


def test_contrast_stats_use_abs_and_report_row_spread():
    kw = dict(brain2_cost_plast=0.001, lang_hear_eta=0.05, lang_hear_contrast=1.0, **TALKY)
    w = World(small("stage4", "conflict", "brain2_lang", **kw))
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()           # 5) 배경 대비를 켠 채 에너지 장부가 닫힌다
    tab = b2.block_table(w.cfg)
    c0 = tab["lang_v"][0]
    a = w.s.alive
    V = w.s.b2[:, c0:c0 + NW * NW][a].astype(np.float64).reshape(-1, NW, NW)
    assert V.any() and (V >= -1.0).all() and (V <= 1.0).all() and (V < 0.0).any()      # 음수 V가 실제로 생긴다
    summ = w.summary()
    assert summ["lang_hear_v_mean"] == pytest.approx(float(np.abs(V).mean()), rel=1e-4)
    diag = float(np.abs(np.einsum("nkk->nk", V)).mean())
    assert summ["lang_hear_v_diag"] == pytest.approx(diag, rel=1e-4)
    assert summ["lang_hear_v_sd"] == pytest.approx(float(V.std(axis=2).mean()), rel=1e-4) and summ["lang_hear_v_sd"] > 0.0
    mb = w.s.b2[:, tab["lang_vbar"][0]:tab["lang_vbar"][0] + NW][a]
    assert (mb >= 0.0).all() and (mb <= 1.0).all() and mb.any()                          # 배경 평균은 0 ~ 1 안에서 움직인다
    seen = 0                                                                             # 태어난 개체의 mbar도 0(유전 아님)
    for _ in range(300):
        w.run(1)
        new = w.s.alive & (w.s.birth_step == w.step_no - 1) & (w.s.parent >= 0)
        if new.any():
            seen += int(new.sum())
            assert not w.s.b2[new][:, tab["lang_vbar"][0]:tab["lang_vbar"][0] + NW].any()
    assert seen > 0
    w.check_sane()
    assert rel_residual(w) < 1e-9


def test_contrast_checkpoint_keeps_mbar_and_version13_reads_it_as_zero(tmp_path):
    """4) 저장 → 읽기에서 mbar가 남고 이어 돈 판이 끊지 않고 돈 판과 같다. 버전 13(lang_vbar 블록이 없던) 체크포인트를 읽으면 mbar는 0에서 시작해 이어 배운다."""
    kw = dict(lang_hear_eta=0.05, lang_hear_contrast=1.0, **TALKY, **WORLD_SLEEPY)
    w = World(small("stage4", "conflict", "brain2_lang", **kw))
    w.run(150)
    c0, cn = b2.block_table(w.cfg)["lang_vbar"]
    assert w.s.b2[w.s.alive][:, c0:c0 + cn].any()
    path = ckpt.save(w, tmp_path / "ck")
    w2, meta = ckpt.load(path)
    assert meta["b2_filled_from"] is None and np.array_equal(w2.s.b2[:, c0:c0 + cn], w.s.b2[:, c0:c0 + cn]) and w2.state_hash() == w.state_hash()
    w.run(100)
    w2.run(100)
    assert w2.state_hash() == w.state_hash() and rel_residual(w2) < 1e-9
    path13 = ckpt.save(w, tmp_path / "ck13")
    nb13, _ = _make_old(path13, w, 13, "lang_vbar", "lang_tie")
    on, meta13 = ckpt.load(path13, cfg=small("stage4", "conflict", "brain2_lang", **kw))
    assert meta13["b2_filled_from"][0] == nb13 and nb13 == c0
    assert not on.s.b2[:, c0:c0 + cn].any()                           # 옛 체크포인트의 mbar는 0
    assert on.s.b2[on.s.alive][:, b2.block_table(on.cfg)["lang_v"][0]:c0].any()      # V는 그대로 읽혔다
    on.run(120)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all() and on.s.b2[on.s.alive][:, c0:c0 + cn].any()
