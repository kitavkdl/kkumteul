"""뇌 2.0 조각 15: 말 부위(brain2_lang) — 영어 낱말 24개를 뜻과 1:1로 짝지어 주고 쓰임은 뇌에 맡긴다.

뇌만 떼어 `Lab`으로: 타고난 짝(대상이 있으면 그 낱말) · 문이 닫히면 말 없음 · 적응 · 같으면 낮은 칸 · 겉질 가중치로 타고난 짝과 다른 낱말(거짓말) ·
제 직전 낱말이 다음 스텝 뇌 입력으로 · 들은 낱말의 떠올림이 맞는 칸에 맞는 세기로 · 믿음 유전자 · 평생 배움.
세계에서: 가장 가까운 말한 개체의 낱말이 들림 · 말 값 장부 · 꺼짐 = 비트 동일 · 체크포인트 왕복 · 옛 버전 읽기 · 기록에 영어 낱말.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_lang as lg  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul import lexicon as lx  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import (ACT_ATTACK, ACT_GIVE, ACT_SIG0, ACT_TURN, BIN_FATIGUE, BIN_PAIN, BIN_TEMP, EXT_CARRY, IN_KIN, IN_SAWEAT, N_BODY_IN,  # noqa: E402
                             N_INTERNAL, N_STAGE_IN, NM_DA, Config)
from kkumteul.run import Runner  # noqa: E402
from kkumteul.world import World  # noqa: E402

AMYG = dict(brain2_amyg=True, body_sig=True, body_dir=True, body_face=True, body_amount=True)
NW = lx.N_WORDS
W = {w: i for i, w in enumerate(lx.WORDS)}


def mk(seed: int = 0, voice: float = 0.9, lesion: bool = True, **kw) -> Lab:
    """말 부위를 켠 개체 하나. 기본은 문 병변(겉질의 목소리 제안이 그대로 명령이 된다 — 문 자체는 조각 6 시험이 본다)에 목소리 제안을 voice로 고정한다."""
    lab = Lab(n=1, seed=seed, **{"brain2_lang": True, **kw})
    if lesion:
        lab.lesion("gate")
    lab.u_fixed = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
    lab.u_fixed[0, ACT_SIG0] = voice
    return lab


def blank(lab: Lab) -> np.ndarray:
    """아무것도 안 보이고 가만있는 감각 한 줄(상수 칸만 1)."""
    o = np.zeros((1, lab.cfg.n_in), dtype=np.float32)
    o[0, 2 * lab.nsec + 7] = 1.0
    return o


def said(lab: Lab) -> str:
    v = int(lab.block("lang_s")[0, b2.LS_SAID]) - 1
    return lx.WORDS[v] if v >= 0 else ""


def ls(lab: Lab, cell: int) -> float:
    return float(lab.block("lang_s")[0, cell])


def hear(lab: Lab, word: str, ang: float = 0.0, near: float = 0.5) -> None:
    """세계의 hear_pass가 하는 일을 흉내 낸다: 들은 낱말 · 말한 쪽 방향(제 머리 방향 기준 각 ang) · 가까움."""
    s = lab.block("lang_s")
    s[0, b2.LS_HEARD] = W[word] + 1 if word else 0
    s[0, b2.LS_H_COS], s[0, b2.LS_H_SIN], s[0, b2.LS_H_NEAR] = math.cos(ang), math.sin(ang), near


# =====================================================================================================================
# 틀: 낱말 표 · 배치 · 버전 · 설정
# =====================================================================================================================
def test_lexicon_is_24_english_words_with_one_meaning_each():
    assert lx.N_WORDS == 24 and len(lx.LEXICON) == 24 and len(set(lx.WORDS)) == 24
    assert lx.WORDS == ("food", "bush", "you", "me", "kin", "pain", "fear", "hungry", "full", "tired", "cold", "eat", "hit", "give", "go", "stop",
                        "sleep", "mine", "good", "bad", "no", "yes", "come", "away")              # 칸 번호는 유전자 · 평생 가중치의 자리다 — 차례를 바꾸지 않는다
    for word, meaning, gain, ev in lx.LEXICON:
        assert word.isascii() and word.islower() and word.isalpha() and meaning and 0.0 < gain <= 1.0 and 1 <= len(ev) <= lx.MAX_EV
    assert lx.LEX_GAIN.shape == (24,) and lx.LEX_EV.shape == (24, lx.MAX_EV, 5) and (lx.LEX_EV[:, 0, 0] != lx.LE_NONE).all()
    kinds = {w: int(lx.LEX_EV[i, 0, 0]) for w, i in W.items()}
    assert kinds["no"] == kinds["yes"] == lx.LE_PUSH and lx.LEX_EV[W["no"], 0, 3] > 0 > lx.LEX_EV[W["yes"], 0, 3]         # no = 멈춤 쪽 · yes = Go 쪽
    assert kinds["come"] == kinds["away"] == lx.LE_TURN and lx.LEX_EV[W["come"], 0, 3] > 0 > lx.LEX_EV[W["away"], 0, 3]   # come = 말한 쪽으로 · away = 반대로
    assert lx.word_of(0) == "food" and lx.word_of(23) == "away" and lx.word_of(-1) == "?" and lx.word_of(24) == "?"


def test_layout_appends_only_and_version():
    assert b2.B2_VERSION == 21 and b2.B2_READABLE == (3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21) and b2.MAX_BLOCKS == 112
    assert b2.SWITCHES[-1] == "lang" and b2.SWITCHES[-2] == "ctx_prune" and len(b2.SWITCHES) == 24
    assert b2.L_SW_LANG == b2.L_SW0 + 23 and b2.L_K0 == b2.L_SW0 + 24
    names = [n for n, _ in b2.STATE_BLOCKS if n not in ("gate_e", "hab", "combo", "combo2")]      # 맨 뒤에 덧붙인 블록(brain-innate · 무뎌짐)은 뺀다
    assert names[-8:] == ["lang_s", "lang_m", "lang_adapt", "lang_w", "lang_hs", "lang_v", "lang_vbar", "lang_hr"] and names[-9] == "ctx_use" and len(names) == 96      # 새 상태 블록은 끝에만
    gnames = [e[0] for e in b2.GENE_BLOCKS if e[0] not in ("am_flee", "combo", "combo2", "fecund")]
    assert gnames[-6:] == ["lang_tie", "lang_trust", "lang_say", "lang_in", "lang_own", "lang_dir"] and gnames[-7] == "ctx_prune" and len(gnames) == 43
    cfg = Config().with_overrides(["preset=stage4", "preset=brain2_lang"])
    tab, gtab = b2.block_table(cfg), b2.block_table(cfg, genes=True)
    H = cfg.h_max
    assert [tab[n][1] for n in names[-8:]] == [b2.N_LS, 24, 24, 24 * H, H, 24 * 24, 24, 2 * 24 * b2.N_HR_A + 3 + b2.N_L2]
    assert [gtab[n][1] for n in gnames[-6:]] == [24, 24, 24 * H, 24 * b2.N_LEMB_H, 24 * b2.N_LEMB_O, 1]
    L, nb, ng = b2.brain_layout(cfg)
    assert L[b2.L_SW_LANG] == 1 and tab["lang_hr"][0] + 2 * 24 * b2.N_HR_A + 3 + b2.N_L2 + tab["gate_e"][1] + tab["hab"][1] + tab["combo"][1] + tab["combo2"][1] == nb and gtab["lang_dir"][0] + 1 + 1 + gtab["combo"][1] + gtab["combo2"][1] + gtab["fecund"][1] == ng      # 뒤에 brain-innate의 gate_e · am_flee가 덧붙었다
    assert b2.brain_layout(Config().with_overrides(["preset=stage4", "preset=brain2_ctx"]))[0][b2.L_SW_LANG] == 0       # 기본 꺼짐
    assert (b2.BIN2_LANG_H0, b2.BIN2_LANG_O0, b2.BIN2_LANG_DIR, b2.BIN2_USED) == (26, 32, 36, 38) and b2.BIN2_USED <= 40


def test_validation_preset_and_default_genes():
    cfg = Config().with_overrides(["preset=stage4", "preset=brain2_lang"])
    assert cfg.brain2_lang and cfg.brain2_ctx_w3 and cfg.brain2_place                              # 묶음 = 겉질 보강 묶음 + 말 부위
    assert not Config().brain2_lang and Config().lang_eta == 0.0 and Config().lang_da == 0.0       # 기본은 꺼짐 · 평생 배움 꺼짐 · 말이 도파민에 안 닿음
    for bad in (dict(lang_say_tie=-1.0), dict(lang_adapt_decay=1.5), dict(lang_evoke=2.0), dict(lang_log_every=-1), dict(lang_cost=-0.1)):
        with pytest.raises(ValueError):
            Config.from_dict({**cfg.to_dict(), **bad}).validate()
    lab = mk(0, lang_trust=0.7, lang_dir_gain=0.3)
    assert np.allclose(lab.gene("lang_tie")[0], lx.LEX_GAIN) and np.allclose(lab.gene("lang_trust")[0], 0.7)
    assert lab.gene("lang_dir")[0, 0] == pytest.approx(0.3)
    assert not lab.gene("lang_say").any() and not lab.gene("lang_in").any() and not lab.gene("lang_own").any()     # 겉질 쪽 가중치는 0에서 시작한다
    # 변이 폭: 켠 세계에서만 움직인다(꺼진 세계의 유전자는 처음 값 그대로 — 켜는 순간 타고난 짝만으로 시작한다)
    on, off = b2.gene_bounds(cfg)[0], b2.gene_bounds(Config.from_dict({**cfg.to_dict(), "brain2_lang": False}))[0]
    gt = b2.block_table(cfg, genes=True)
    a, n = gt["lang_tie"][0], gt["lang_dir"][0] + 1
    assert (on[a:n] > 0).all() and not off[a:n].any() and np.array_equal(on[:a], off[:a])
    s0 = gt["lang_say"][0]
    assert on[s0] == np.float32(cfg.lang_w_sigma) and on[a] == np.float32(0.05)


def test_off_means_untouched():
    """스위치가 꺼지면 목소리를 내도 · 낱말이 들려도 말 부위 블록과 뇌 입력 칸이 안 움직인다."""
    lab = mk(0, brain2_lang=False)
    o = blank(lab)
    o[0, 3] = 0.9
    tab = b2.block_table(lab.cfg)
    for _ in range(10):
        hear(lab, "pain", 0.3)
        lab.step(o)
        i0 = lab.cfg.brain_in0
        assert not lab.obs[0, i0 + b2.BIN2_LANG_H0:i0 + 40].any()
    blk = lab.b[0, tab["lang_s"][0]:]
    blk[b2.LS_HEARD:b2.LS_H_NEAR + 1] = 0.0            # 이 시험이 손으로 넣은 칸
    assert not blk.any()


# =====================================================================================================================
# 말하기: 타고난 짝 · 문 · 적응 · 같으면 낮은 칸
# =====================================================================================================================
def _food(lab, o):
    o[0, 3] = 0.9


def _food_b(lab, o):
    o[0, 5] = -0.9


def _you(lab, o):
    o[0, lab.nsec + 2] = 0.9


def _kin(lab, o):
    o[0, 2 * lab.nsec + N_INTERNAL + IN_KIN] = 1.0


def _body(cell, v):
    def f(lab, o):
        lab.body[0, cell] = v
    return f


def _act(col):
    def f(lab, o):
        lab.u_fixed[0, col] = 0.9
    return f


def _go(lab, o):
    o[0, 2 * lab.nsec + 2] = 0.9


def _me(lab, o):
    o[0, 2 * lab.nsec + 2] = 0.15                     # 조금 움직인다: stop은 0 · go는 약하다 → 달리 할 말이 없을 때의 "나 여기"


def _ls(cell, v):
    def f(lab, o):
        lab.block("lang_s")[0, cell] = v
    return f


def _da(v):
    def f(lab, o):
        lab.block("nm_burst")[0, NM_DA] = v
    return f


def _touch(v):
    def f(lab, o):
        o[0, 2 * lab.nsec + 4] = v
    return f


def _away(lab, o):
    lab.block("persist")[0, b2.PS_A] = 0.95


def _fear(lab, o):
    lab.block("persist")[0, b2.PS_FEAR] = 0.9


def _come(lab, o):
    lab.block("am_out")[0, b2.AO_ATTR] = 0.9


def _sleepy(lab, o):
    lab.block("sleep")[0, b2.SL_S] = 0.6


INNATE = [("food", _food, {}), ("food", _food_b, {}), ("bush", _ls(b2.LS_BUSH, 0.9), {}), ("you", _you, {}), ("kin", _kin, {}),
          ("pain", _body(b2.BI_PAIN, 0.8), {}), ("hungry", _body(b2.BI_ENERGY, 0.2), {}), ("full", _body(b2.BI_ENERGY, 2.0), {}),
          ("tired", _body(b2.BI_FATIGUE, 0.9), {}), ("cold", _body(b2.BI_TEMP, 0.5), {}), ("eat", _body(b2.BI_ATE, 0.1), {}),
          ("hit", _act(ACT_ATTACK), {}), ("give", _act(ACT_GIVE), {}), ("go", _go, {}), ("stop", lambda lab, o: None, {}), ("me", _me, {}),
          ("mine", _ls(b2.LS_MINE, 1.0), {}), ("good", _da(0.8), {}), ("bad", _da(-0.8), {}), ("no", _touch(2.0), {}), ("yes", _touch(1.0), {}),
          ("away", _away, {}), ("fear", _fear, AMYG), ("come", _come, AMYG), ("sleep", _sleepy, {})]


@pytest.mark.parametrize("word,setup,kw", INNATE, ids=[f"{i}-{c[0]}" for i, c in enumerate(INNATE)])
def test_innate_pair_names_what_is_there(word, setup, kw):
    """타고난 짝: 대상 · 상태 · 제 행동이 있으면 그 이름이 나온다(겉질 쪽 가중치는 0 — 뜻만으로)."""
    lab = mk(0, **kw)
    o = blank(lab)
    setup(lab, o)
    lab.step(o)
    assert said(lab) == word, (word, said(lab), lab.block("lang_m")[0].round(2))
    assert ls(lab, b2.LS_ZTRUE) == pytest.approx(ls(lab, b2.LS_ZMAX)) and ls(lab, b2.LS_ZMAX) > lab.cfg.lang_z_min     # 이긴 z가 통째로 타고난 짝의 몫
    assert ls(lab, b2.LS_N_SAID) == 1.0
    m = lab.block("lang_m")[0]
    assert (m >= 0).all() and (m <= 1).all() and m[W[word]] > 0.1


def test_closed_gate_means_silence():
    """낼지 말지는 문이 정한다: 문을 지난 목소리 명령이 lang_gate_thr 아래면 대상이 있어도 말이 없다."""
    quiet = mk(0, voice=0.05)                                  # 문 병변 · 약한 제안(문턱 0.1 아래)
    o = blank(quiet)
    o[0, 3] = 0.9
    for _ in range(6):
        quiet.step(o)
        assert said(quiet) == "" and ls(quiet, b2.LS_VOICE) == pytest.approx(0.05, abs=1e-6) and 0.05 < quiet.cfg.lang_gate_thr
    assert ls(quiet, b2.LS_N_SAID) == 0.0 and not quiet.block("lang_adapt").any()
    assert quiet.block("lang_m")[0, W["food"]] == pytest.approx(0.9, abs=1e-6)       # 뜻은 서 있다 — 입만 닫혔다
    # 진짜 문: 목소리 통로의 문턱 유전자가 높으면(문이 닫힘) 겉질이 세게 내도 말이 없고, 낮으면 말한다
    for theta, talks in ((3.0, False), (-3.0, True)):
        lab = mk(0, voice=0.9, lesion=False)
        lab.gene("gate_theta")[0, b2.CH_VOICE0] = theta
        n = 0
        for _ in range(12):
            lab.step(o)
            n += said(lab) != ""
        assert (n >= 10) == talks and (n == 0) == (not talks), (theta, n)
    # 참인 낱말도 겉질의 밀기도 없으면(타고난 짝을 끈 팔) 문이 열려도 말이 없다
    mute = mk(0, lang_say_tie=0.0)
    for _ in range(4):
        mute.step(o)
        assert said(mute) == "" and ls(mute, b2.LS_VOICE) > 0.8


def test_adaptation_cycles_and_no_randomness():
    """한 스텝에 많아야 하나 · 방금 낸 낱말은 잠깐 덜 나와 참인 낱말들이 번갈아 나온다 · 난수가 없어 같은 줄은 늘 같은 말."""
    def run(**kw):
        lab = mk(0, **kw)
        o = blank(lab)
        o[0, 3] = 0.9
        o[0, lab.nsec + 2] = 0.9
        out = []
        for _ in range(10):
            lab.step(o)
            out.append(said(lab))
        return out
    a, b = run(), run()
    assert a == b and a[0] == "food" and a[1] == "you" and all(w for w in a) and len(set(a)) >= 2, a
    assert set(run(lang_adapt=0.0)) == {"food"}                # 적응을 끄면 가장 센 낱말만 되풀이한다
    assert all(len(w.split()) == 1 for w in a)


def test_tie_goes_to_lower_slot():
    lab = mk(0)
    o = blank(lab)
    o[0, 3] = 1.0                                              # food = 1 × 이득 1
    lab.block("lang_s")[0, b2.LS_BUSH] = 1.0                   # bush = 1 × 이득 1 — 똑같다
    lab.step(o)
    assert said(lab) == "food" and lab.block("lang_m")[0, W["food"]] == lab.block("lang_m")[0, W["bush"]] == 1.0
    lab = mk(0)
    lab.gene("lang_tie")[0, W["food"]] = 0.999
    lab.block("lang_s")[0, b2.LS_BUSH] = 1.0
    lab.step(o)
    assert said(lab) == "bush"


# =====================================================================================================================
# 겉질이 마음대로 고르는 길: 거짓말 · 제 직전 낱말의 되먹임 · 평생 배움
# =====================================================================================================================
def _push_word(lab: Lab, word: str, size: float = 0.3) -> None:
    """겉질 → 낱말 유전 가중치의 한 줄을 지금 겉질 무늬 쪽으로 준다(그 낱말을 미는 겉질)."""
    H = lab.cfg.h_max
    lab.gene("lang_say")[0, W[word] * H:(W[word] + 1) * H] = size * np.sign(lab.h[0])


def test_cortex_weights_can_say_what_is_not_there():
    """타고난 짝과 다른 낱말: 먹이가 없는데 "food"(거짓말)가 나올 수 있고, 아픈데 "full"이라고 할 수 있다 — 겉질 → 낱말 가중치(유전 · 처음 값 0)가 타고난 짝을 덮는다."""
    lab = mk(0)
    o = blank(lab)
    lab.step(o)
    assert said(lab) == "stop"                                 # 가중치 0: 타고난 짝대로
    _push_word(lab, "food")
    for _ in range(4):
        lab.step(o)
        assert said(lab) == "food" and lab.block("lang_m")[0, W["food"]] == 0.0        # 먹이는 없다
        assert ls(lab, b2.LS_ZTRUE) == 0.0 and ls(lab, b2.LS_ZMAX) > 1.0               # 타고난 짝의 몫 0 — 통째로 겉질이 민 것
    hurt = mk(0)
    hurt.body[0, b2.BI_PAIN] = 0.8
    hurt.step(o)
    assert said(hurt) == "pain"
    _push_word(hurt, "full")
    hurt.step(o)
    assert said(hurt) == "full" and hurt.block("lang_m")[0, W["pain"]] > 0.7           # 아픔은 그대로 참이다
    # 타고난 짝을 끈 팔(lang_say_tie = 0): 먹이가 보여도 말이 없고, 겉질 가중치가 있어야만 말한다
    arm = mk(0, lang_say_tie=0.0)
    o[0, 3] = 0.9
    arm.step(o)
    assert said(arm) == ""
    _push_word(arm, "kin")
    arm.step(o)
    assert said(arm) == "kin"


def test_own_last_word_returns_as_brain_input():
    """직전에 제가 낸 낱말은 다음 스텝 제 뇌 입력으로 돌아온다(차례 잇기의 바탕). 유전 가중치가 0이면(기본) 칸은 0이다."""
    lab = mk(0)
    row_food, row_you = np.array([0.5, -0.4, 0.3, 0.2], np.float32), np.array([-0.1, 0.6, 0.0, -0.7], np.float32)
    g = lab.gene("lang_own")
    g[0, W["food"] * 4:W["food"] * 4 + 4] = row_food
    g[0, W["you"] * 4:W["you"] * 4 + 4] = row_you
    o = blank(lab)
    o[0, 3] = 0.9
    o[0, lab.nsec + 2] = 0.9
    i0 = lab.cfg.brain_in0 + b2.BIN2_LANG_O0
    lab.step(o)
    assert said(lab) == "food" and not lab.obs[0, i0:i0 + 4].any()        # 첫 스텝: 아직 낸 말이 없었다
    lab.step(o)
    assert np.array_equal(lab.obs[0, i0:i0 + 4], row_food) and said(lab) == "you"
    lab.step(o)
    assert np.array_equal(lab.obs[0, i0:i0 + 4], row_you)
    plain = mk(0)
    for _ in range(3):
        plain.step(o)
        assert not plain.obs[0, lab.cfg.brain_in0 + b2.BIN2_LANG_H0:lab.cfg.brain_in0 + 40].any()


def test_lifetime_learning_is_three_factor_and_off_by_default():
    """평생 배움(lang_eta > 0): 직전에 낸 낱말의 줄 W[k, ·] += η × 도파민 신호 × 그때의 겉질 h. 기본(0)이면 평생 가중치는 안 움직인다."""
    out = {}
    for name, eta, rew in (("off", 0.0, 2.0), ("up", 0.05, 2.0), ("down", 0.05, -2.0)):
        lab = mk(0, lang_eta=eta, brain2_cost_plast=0.01)
        o = blank(lab)
        o[0, 3] = 0.9
        lab.step(o)
        assert said(lab) == "food" and not lab.block("lang_w").any()
        hs = lab.h[0].copy()
        c0 = lab.cost_total
        lab.step(o, rew=np.array([rew]))
        H = lab.cfg.h_max
        w = lab.block("lang_w")[0].reshape(NW, H).copy()
        da = float(np.clip(lab.block("delta")[0, b2.DE_TILDE], -20, 20)) * float(lab.gene("nm_gain")[0, NM_DA])
        out[name] = (w, da, hs, ls(lab, b2.LS_DW), lab.cost_total - c0)
        if eta == 0.0:
            assert not w.any() and ls(lab, b2.LS_DW) == 0.0 and not lab.block("lang_hs").any()
        else:
            assert da != 0.0 and np.allclose(w[W["food"]], eta * da * hs, atol=1e-5) and not np.delete(w, W["food"], axis=0).any()
            assert ls(lab, b2.LS_DW) == pytest.approx(np.abs(w).sum(), rel=1e-4)
    assert out["up"][1] > 0 > out["down"][1]                              # 보상 뒤에는 그 말을 더, 벌 뒤에는 덜
    assert float(out["up"][0][W["food"]] @ out["up"][2]) > 0 > float(out["down"][0][W["food"]] @ out["down"][2])
    assert out["up"][4] - out["off"][4] == pytest.approx(0.01 * out["up"][3], rel=1e-3)      # 배움 값은 뇌 칸 비용으로 나간다


# =====================================================================================================================
# 듣기: 뇌 입력 · 떠올림(맞는 칸에 맞는 세기로) · 믿음
# =====================================================================================================================
ANG = 0.3            # 말한 쪽 방위(왼쪽 앞)


def _sensed(lab: Lab) -> np.ndarray:
    o = blank(lab)
    S = lab.nsec
    o[0, :S] = 0.3                                             # 먹이가 흐릿하게 보인다
    o[0, S:2 * S] = 0.2                                        # 이웃도
    o[0, 2 * S + 0] = 1.0                                      # 에너지
    o[0, 2 * S + 2], o[0, 2 * S + 3] = 0.5, 0.2                # 걷는 중
    return o


def _pair(word: str, ang: float = ANG, **kw):
    """같은 개체 둘: 하나만 낱말을 듣는다. (들은 쪽, 안 들은 쪽)."""
    a, c = mk(0, voice=0.0, **kw), mk(0, voice=0.0, **kw)
    o = _sensed(a)
    hear(a, word, ang)
    a.step(o)
    c.step(o)
    return a, c


def _expected(lab: Lab, base: np.ndarray, word: str, e: float, ang: float) -> np.ndarray:
    """낱말 표를 따로 읽어 지은 기대값(커널과 다른 길로 셈한다)."""
    S, cfg = lab.nsec, lab.cfg
    want = base.astype(np.float64).copy()
    r0 = {lx.R_BASE: 2 * S, lx.R_STAGE: 2 * S + N_INTERNAL, lx.R_EXT: 2 * S + N_INTERNAL + N_STAGE_IN, lx.R_BODY: cfg.body_in0, lx.R_BRAIN: cfg.brain_in0}
    for kind, a1, cell, sc, cnt in lx.LEXICON[W[word]][3]:
        if kind == lx.LE_VIS:
            sec = min(max(int(math.floor((ang + cfg.vision_fov / 2) / cfg.vision_fov * S)), 0), S - 1)
            want[a1 * S + sec] = np.clip(want[a1 * S + sec] + sc * e, -1, 1)
        elif kind == lx.LE_ADD:
            want[r0[a1] + cell:r0[a1] + cell + cnt] += sc * e
        elif kind == lx.LE_MUL:
            want[r0[a1] + cell:r0[a1] + cell + cnt] *= 1 - sc * e
    return want


@pytest.mark.parametrize("word", lx.WORDS)
def test_evocation_lands_on_the_meaning_cell_with_the_right_size(word):
    """떠올림: 들은 낱말의 뜻 칸에 lang_hear_tie × 믿음 × lang_evoke(= 0.15)만큼 약한 복사. 다른 칸 · 몸 신호 · 보상은 그대로다."""
    a, c = _pair(word)
    e = a.cfg.lang_hear_tie * a.cfg.lang_trust * a.cfg.lang_evoke
    assert e == pytest.approx(0.15) and ls(a, b2.LS_EV) == pytest.approx(e, abs=1e-6) and ls(c, b2.LS_EV) == 0.0
    want = _expected(a, c.obs[0], word, e, ANG)
    assert np.allclose(a.obs[0], want, atol=1e-6), np.flatnonzero(np.abs(a.obs[0] - want) > 1e-6)
    kinds = [int(r[0]) for r in lx.LEXICON[W[word]][3]]
    if lx.LE_PUSH not in kinds and lx.LE_TURN not in kinds:
        assert not np.array_equal(a.obs[0], c.obs[0])                                    # 감각 · 뇌 입력 칸 어딘가가 달라졌다
        assert np.abs(a.obs[0].astype(np.float64) - c.obs[0]).max() <= 0.15 + 1e-6       # 진짜 감각(0 ~ 1)보다 훨씬 작다
    push = lx.LEX_EV[W[word], 0, 3] * a.cfg.lang_push if lx.LE_PUSH in kinds else 0.0
    turn = lx.LEX_EV[W[word], 0, 3] * a.cfg.lang_turn * math.sin(ANG) if lx.LE_TURN in kinds else 0.0
    assert ls(a, b2.LS_PUSH) == pytest.approx(push, abs=1e-6) and ls(a, b2.LS_TURN) == pytest.approx(turn, abs=1e-6)
    assert float(a.act[0, ACT_TURN]) - float(c.act[0, ACT_TURN]) == pytest.approx(turn, abs=1e-6)      # come = 말한 쪽(왼쪽 +)으로 · away = 반대로
    # 에너지 · 먹은 양 · 보상은 안 건드린다: 몸 신호 묶음 · 보상 통로 · 타고난 보상 · 도파민 터짐(lang_da = 0)이 안 들은 쪽과 같다
    for _ in range(2):
        hear(a, word, ANG)
        a.step()
        c.step()
    assert np.array_equal(a.body, c.body) and a.cost_total == c.cost_total
    for blk in ("rew", "evt_sig", "drive", "nm_burst"):
        assert np.array_equal(a.block(blk), c.block(blk)), blk
    assert ls(a, b2.LS_N_HEARD) == 3.0 and ls(c, b2.LS_N_HEARD) == 0.0


def test_evocation_cells_are_the_named_ones():
    """표의 칸이 정말 그 뜻의 칸인가(몇 개를 이름으로 짚는다)."""
    S = 8
    def moved(word, **kw):
        a, c = _pair(word, **kw)
        return {int(i): float(a.obs[0, i]) - float(c.obs[0, i]) for i in np.flatnonzero(a.obs[0] != c.obs[0])}, a.cfg
    d, cfg = moved("food")
    assert list(d) == [5] and d[5] == pytest.approx(0.15, abs=1e-6)                      # 먹이 시야(채널 0)의 말한 쪽 칸 — 각 0.3 rad는 여덟 칸 가운데 5번
    d, _ = moved("me")
    assert list(d) == [S + 5]                                                            # 개체 시야(채널 1)의 말한 쪽 칸
    d, _ = moved("food", ang=-2.5)
    assert list(d) == [0]                                                                # 시야 밖 오른쪽 뒤 → 오른쪽 끝 칸
    d, _ = moved("pain")
    assert list(d) == [cfg.body_in0 + BIN_PAIN]
    d, _ = moved("cold")
    assert list(d) == [cfg.body_in0 + BIN_TEMP]
    d, _ = moved("tired")
    assert list(d) == list(range(cfg.body_in0 + BIN_FATIGUE, cfg.body_in0 + BIN_FATIGUE + 9))
    d, _ = moved("hungry")
    assert list(d) == [2 * S] and d[2 * S] == pytest.approx(-0.15, abs=1e-6)             # 에너지 감각이 낮아진다
    d, _ = moved("full")
    assert d[2 * S] == pytest.approx(0.15, abs=1e-6)
    d, _ = moved("eat")
    assert list(d) == [2 * S + N_INTERNAL + IN_SAWEAT]
    d, _ = moved("kin")
    assert list(d) == [2 * S + N_INTERNAL + IN_KIN]
    d, _ = moved("mine")
    assert list(d) == [cfg.ext_in0 + EXT_CARRY]
    d, _ = moved("stop")
    assert list(d) == [2 * S + 2, 2 * S + 3] and d[2 * S + 2] == pytest.approx(-0.5 * 0.15, abs=1e-6)     # 제 속도 감각이 줄어든다
    d, _ = moved("fear")
    assert list(d) == [cfg.brain_in0 + b2.BIN2_FEAR]
    d, _ = moved("good")
    assert list(d) == [cfg.brain_in0 + b2.BIN2_BURST0 + NM_DA]
    d, _ = moved("bad")
    assert d[cfg.brain_in0 + b2.BIN2_BURST0 + NM_DA] == pytest.approx(-0.15, abs=1e-6)
    d, _ = moved("no")
    assert not d                                                                         # no · yes · come · away는 감각 칸이 아니라 문턱 · 돌기에 닿는다
    assert cfg.body_in0 == cfg.brain_in0 - N_BODY_IN


def test_no_closes_and_yes_opens_motor_gates_a_little():
    """no = 약한 멈춤(운동 통로 문턱 +) · yes = 약한 Go(문턱 −). 앞이마 통로는 안 건드린다."""
    def gates(word):
        lab = mk(0, voice=0.5, lesion=False)
        lab.u_fixed[0, :] = 0.5
        o = _sensed(lab)
        for _ in range(3):
            hear(lab, word)
            lab.step(o)
        return lab.block("gate")[0].copy()
    g0, gn, gy = gates(""), gates("no"), gates("yes")
    m = slice(0, b2.CH_WM0)
    assert (gn[m] < g0[m]).all() and (gy[m] > g0[m]).all()
    assert np.array_equal(gn[b2.CH_WM0:], g0[b2.CH_WM0:]) and np.array_equal(gy[b2.CH_WM0:], g0[b2.CH_WM0:])
    assert (g0[m] - gn[m]).max() < 0.5                                                   # 약하게: 문을 닫아걸지는 않는다


def test_trust_gene_scales_evocation_and_hear_tie_arm():
    """믿음(유전)이 떠올림에 곱해진다 — 0이면 귀를 닫는다. 낱말이 무엇인지는 뇌 입력(유전 가중치 · 처음 값 0)으로 따로 들어온다."""
    def run(trust=None, row=None, dirg=None, **kw):
        a, c = mk(0, voice=0.0, **kw), mk(0, voice=0.0, **kw)
        for lab in (a, c):
            if trust is not None:
                lab.gene("lang_trust")[0, W["food"]] = trust
            if row is not None:
                lab.gene("lang_in")[0, W["food"] * 6:W["food"] * 6 + 6] = row
            if dirg is not None:
                lab.gene("lang_dir")[0, 0] = dirg
        o = _sensed(a)
        hear(a, "food", ANG, near=0.5)
        a.step(o)
        c.step(o)
        return a, c
    a, c = run()
    i0 = a.cfg.brain_in0
    assert float(a.obs[0, 5]) - float(c.obs[0, 5]) == pytest.approx(0.15, abs=1e-6)
    assert not a.obs[0, i0 + b2.BIN2_LANG_H0:i0 + 40].any()                              # 유전 가중치 0(기본): 켠 순간 겉질 입력은 떠올림뿐이다
    a, c = run(trust=0.5)
    assert float(a.obs[0, 5]) - float(c.obs[0, 5]) == pytest.approx(0.075, abs=1e-6)
    row = np.array([0.3, -0.2, 0.1, 0.5, -0.6, 0.4], np.float32)
    for kw in (dict(trust=0.0), dict(lang_hear_tie=0.0)):                                # 귀를 닫은 개체 · 듣는 쪽 짝을 끈 팔: 떠올림은 없고 낱말은 여전히 들어온다
        a, c = run(row=row, dirg=1.0, **kw)
        j = i0 + b2.BIN2_LANG_H0
        assert np.array_equal(a.obs[0, :i0], c.obs[0, :i0]) and ls(a, b2.LS_EV) == 0.0
        assert np.array_equal(a.obs[0, j:j + 6], row) and not c.obs[0, j:j + 6].any()
        assert np.allclose(a.obs[0, i0 + b2.BIN2_LANG_DIR:i0 + b2.BIN2_LANG_DIR + 2], [0.5 * math.cos(ANG), 0.5 * math.sin(ANG)], atol=1e-6)
    a, c = run(trust=2.0, lang_hear_tie=0.5, lang_evoke=0.1)
    assert float(a.obs[0, 5]) - float(c.obs[0, 5]) == pytest.approx(0.5 * 2.0 * 0.1, abs=1e-6)


def test_lang_da_arm_makes_good_and_bad_real_bursts():
    """실험 팔 lang_da > 0: good · bad가 듣는 쪽 도파민 터짐에 닿는다(기본 0이면 안 닿는다 — 위 떠올림 시험)."""
    for word, sign in (("good", 1.0), ("bad", -1.0)):
        a, c = mk(0, voice=0.0, lang_da=0.4), mk(0, voice=0.0, lang_da=0.4)
        o = _sensed(a)
        a.step(o)
        c.step(o)
        hear(a, word)
        b2.agent_pre_s(a.b[0], a.g[0], a.L, a.P, a.obs[0], a.body[0], a.groups, 0, 1, a.sens[0], a.ex)
        b2.agent_pre_s(c.b[0], c.g[0], c.L, c.P, c.obs[0], c.body[0], c.groups, 0, 1, c.sens[0], c.ex)
        d = float(a.block("nm_burst")[0, NM_DA]) - float(c.block("nm_burst")[0, NM_DA])
        assert d == pytest.approx(sign * 0.4, abs=1e-6)


def test_sleeping_agent_neither_speaks_nor_hears():
    lab = mk(0)
    o = blank(lab)
    o[0, 3] = 0.9
    lab.step(o)
    assert said(lab) == "food"
    for _ in range(3):
        lab.block("sleep")[0, b2.SL_ASLEEP] = 1.0
        hear(lab, "pain")
        c = lab.obs[0].copy()
        b2.agent_pre_s(lab.b[0], lab.g[0], lab.L, lab.P, c, lab.body[0], lab.groups, 0, lab.step_no, lab.sens[0], lab.ex)
        if lab.block("sleep")[0, b2.SL_ASLEEP] > 0.5:                                    # 뇌간이 깨우지 않았으면
            assert ls(lab, b2.LS_EV) == 0.0 and ls(lab, b2.LS_N_HEARD) == 0.0
            b2.agent_post(lab.b[0], lab.g[0], lab.L, lab.P, lab.h[0], int(lab.n_hidden[0]), lab.u_fixed[0].copy(), lab.out_map, lab.body[0], 0, lab.step_no)
            assert said(lab) == ""


# =====================================================================================================================
# 세계: 듣기 커널 · 말 값 장부 · 짧은 판 · 꺼짐 = 비트 동일 · 끊고 이음 · 옛 체크포인트 · 기록
# =====================================================================================================================
def _stage(w: World, places: dict) -> int:
    """세계의 개체를 몇 마리만 남기고 자리 · 방향 · 낸 낱말을 손으로 놓는다. places: 칸 번호 → (x, y, 머리 방향, 낸 낱말 또는 "")."""
    s = w.s
    ks = b2.block_table(w.cfg)["lang_s"][0]
    s.alive[:] = False
    s.b2[:, ks:ks + b2.N_LS] = 0.0
    for i, (x, y, hd, word) in places.items():
        s.alive[i] = True
        s.x[i], s.y[i], s.heading[i] = x, y, hd
        s.b2[i, ks + b2.LS_SAID] = W[word] + 1 if word else 0
    k.build_grid(s.x, s.y, s.alive, w.fp[k.P_INV_CELL], int(w.ip[k.Q_GW]), int(w.ip[k.Q_GH]), s.a_start, s.a_items, s.cursor)
    return ks


def test_nearest_speaker_is_heard_with_direction_and_log():
    """듣는 반경(24) 안에서 가장 가까운 말한 개체의 낱말 하나 + 그 방향. 기록에는 영어 낱말과 그 말을 들은 가장 가까운 개체."""
    w = World(small("stage4", "conflict", "brain2_lang"))
    s = w.s
    ks = _stage(w, {0: (100.0, 100.0, 0.0, ""), 1: (106.0, 100.0, 0.0, "pain"), 2: (100.0, 110.0, 0.0, "food"), 3: (160.0, 100.0, 0.0, "bush"),
                    4: (104.0, 100.0, math.pi / 2, ""), 5: (100.0, 200.0, 0.0, "")})
    e0, l0 = s.energy.copy(), s.ledger.copy()
    rec = lg.hear_pass(7, s, w.fp, w.ip, False, True)
    def h(i):
        v = int(s.b2[i, ks + b2.LS_HEARD]) - 1
        return lx.WORDS[v] if v >= 0 else ""
    assert [h(i) for i in range(6)] == ["pain", "food", "pain", "", "pain", ""]          # 0: 6 떨어진 1 · 1: 제 말이 아니라 2 · 2: 1 · 3: 반경 밖 · 4: 1 · 5: 멀다
    assert s.b2[0, ks + b2.LS_H_COS] == pytest.approx(1.0) and s.b2[0, ks + b2.LS_H_SIN] == pytest.approx(0.0, abs=1e-6)        # 바로 앞
    assert s.b2[0, ks + b2.LS_H_NEAR] == pytest.approx(1 - 6 / 24)
    assert s.b2[4, ks + b2.LS_H_COS] == pytest.approx(0.0, abs=1e-6) and s.b2[4, ks + b2.LS_H_SIN] == pytest.approx(-1.0)       # 4는 위를 본다 — 말한 쪽은 오른쪽
    assert s.b2[3, ks + b2.LS_H_NEAR] == 0.0
    assert np.array_equal(s.energy, e0) and np.array_equal(s.ledger, l0)                 # 듣기는 에너지 · 장부를 안 건드린다
    assert rec.dtype == lg.TALK_DTYPE and len(rec) == 3 and (rec["step"] == 6).all()     # 스텝 7에 듣는 말은 스텝 6에 낸 말
    by = {lx.WORDS[int(r["word"])]: r for r in rec}
    assert int(by["pain"]["id"]) == int(s.ids[1]) and int(by["pain"]["heard"]) == int(s.ids[4])      # pain을 들은 셋(0 · 2 · 4) 가운데 가장 가까운 4
    assert int(by["food"]["heard"]) == int(s.ids[1]) and int(by["bush"]["heard"]) == -1
    assert float(by["pain"]["x"]) == pytest.approx(106.0)
    text = lg.talk_lines(rec)
    assert f"6\t{int(s.ids[1])}\tpain\t106.0\t100.0\t{int(s.ids[4])}\n" in text and "\tfood\t" in text and "\tbush\t" in text
    assert lg.hear_pass(7, s, w.fp, w.ip, False, False) is None
    # 말 값: 말한 개체만 lang_cost를 내고 장부의 이동 칸(옛 신호 비용과 같은 칸)에 적힌다 — 에너지가 생기는 길은 없다
    tot = np.zeros(NW + 1, dtype=np.int64)
    lg.speak_tail(s, 0.01, tot)
    d = e0.astype(np.float64) - s.energy
    assert np.allclose(d[[1, 2, 3]], 0.01, atol=1e-6) and not d[[0, 4, 5]].any()
    assert s.ledger[k.L_MOVE] - l0[k.L_MOVE] == pytest.approx(0.03) and np.array_equal(np.delete(s.ledger, k.L_MOVE), np.delete(l0, k.L_MOVE))
    assert tot[NW] == 3 and tot[W["pain"]] == tot[W["food"]] == tot[W["bush"]] == 1 and tot.sum() == 6
    # 아무도 말하지 않은 스텝: 들은 낱말이 지워진다
    s.b2[:, ks + b2.LS_SAID] = 0.0
    lg.hear_pass(8, s, w.fp, w.ip, False, False)
    assert not s.b2[:, ks + b2.LS_HEARD].any()


def test_bush_and_mine_come_from_the_world():
    w = World(small("stage4", "conflict", "brain2_lang", bush_enabled=True, bush_single=True))
    w.run(2)
    s = w.s
    bi = np.flatnonzero(s.f_alive & (s.f_kind == k.KIND_BUSH))
    assert len(bi) == w.cfg.bush_n
    bx, by = float(s.fx[bi[0]]), float(s.fy[bi[0]])
    far = None
    for cx in np.arange(4.0, 256.0, 8.0):                    # 덤불에서 먼 자리 하나
        for cy in np.arange(4.0, 256.0, 8.0):
            dx = np.minimum(np.abs(s.fx[bi] - cx), 256 - np.abs(s.fx[bi] - cx))
            dy = np.minimum(np.abs(s.fy[bi] - cy), 256 - np.abs(s.fy[bi] - cy))
            if np.hypot(dx, dy).min() > w.cfg.vision_range + 1:
                far = (float(cx), float(cy))
    assert far is not None
    ks = _stage(w, {0: (bx, by, 0.0, ""), 1: (far[0], far[1], 0.0, ""), 2: ((bx + 8.0) % 256, by, 0.0, "")})
    s.a_held[:3] = -1
    s.a_held[1] = 0                                          # 1은 무언가를 들었다
    s.f_otag[bi] = -1
    s.f_otag[bi[0]] = s.ids[2]                               # 2가 그 덤불의 주인
    lg.hear_pass(3, s, w.fp, w.ip, True, False)
    assert s.b2[0, ks + b2.LS_BUSH] == pytest.approx(1.0) and s.b2[1, ks + b2.LS_BUSH] == 0.0
    assert s.b2[2, ks + b2.LS_BUSH] == pytest.approx(1 - 8 / w.cfg.vision_range, abs=1e-5)
    assert [float(s.b2[i, ks + b2.LS_MINE]) for i in range(3)] == [0.0, 1.0, 1.0]
    lg.hear_pass(3, s, w.fp, w.ip, False, False)             # 덤불이 없는 세계(또는 흩뿌림 팔): 덤불은 0 · 든 것만 제 것
    assert not s.b2[:3, ks + b2.LS_BUSH].any() and [float(s.b2[i, ks + b2.LS_MINE]) for i in range(3)] == [0.0, 1.0, 0.0]


TALKY = dict(lang_gate_thr=0.05, lang_cost=0.001, lang_log_every=50, lang_log_len=10)


def test_world_short_run_talks_hears_and_ledger_closes():
    w = World(small("stage4", "conflict", "brain2_lang", brain2_cost_plast=0.001, **TALKY))
    gt = b2.block_table(w.cfg, genes=True)
    s0, s1 = gt["lang_say"][0], gt["lang_dir"][0] + 1
    assert not w.s.b2g[:, s0:s1].any()                                                   # 처음 무리: 겉질 쪽 가중치 0 — 타고난 짝만으로 말한다
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()               # 말 값을 켠 채 에너지 장부가 닫힌다
    tot = w.lang_tot
    assert tot[NW] > 100 and tot[:NW].sum() == tot[NW] and (tot[:NW] > 0).sum() >= 4, tot
    tab = b2.block_table(w.cfg)
    ks = tab["lang_s"][0]
    a = w.s.alive
    assert w.s.b2[a, ks + b2.LS_N_HEARD].sum() > 0 and w.s.b2[a, ks + b2.LS_N_SAID].sum() > 0
    assert (w.s.b2[a][:, tab["lang_m"][0]:tab["lang_m"][0] + NW] <= 1.0).all()
    rec = w.drain_talk()
    assert len(rec) > 0 and not w.talk and set(np.unique(rec["step"])) <= {st for st in range(300) if st % 50 < 10}      # 창 안의 스텝만
    assert ((rec["word"] >= 0) & (rec["word"] < NW)).all() and (rec["heard"] >= -1).all() and (rec["heard"] != rec["id"]).all()
    assert (rec["heard"] >= 0).any()
    lines = lg.talk_lines(rec).splitlines()
    assert len(lines) == len(rec) and all(ln.split("\t")[2] in W for ln in lines)        # 기록에 영어 낱말
    summ = w.summary()
    assert summ["lang_said"] == int(tot[NW]) and tuple(summ["lang_words"]) == lx.WORDS and sum(summ["lang_words"].values()) == summ["lang_said"]
    assert 0.0 <= summ["lang_say_frac"] <= 1.0 and 0.0 <= summ["lang_hear_frac"] <= 1.0 and summ["lang_voice_mean"] >= 0.0
    json.dumps(summ)
    # 새끼의 겉질 쪽 가중치는 변이로 0에서 떠난다(켠 세계에서만)
    born = a & (w.s.birth_step > 0) & (w.s.parent >= 0)
    if born.any():
        assert w.s.b2g[born, s0:s1].any()
    # 말 값이 0인 팔과 견주면 장부의 이동 칸이 말한 횟수 × lang_cost만큼 다르지는 않아도(행동이 갈린다) 둘 다 닫힌다
    z = World(small("stage4", "conflict", "brain2_lang", **{**TALKY, "lang_cost": 0.0}))
    z.run(100)
    assert rel_residual(z) < 1e-9 and z.lang_tot[NW] > 0


PINNED_CTX_300 = "ee3b10383b4ba14968e8c8d7cd25f186cb045078d7014d2287387c32a890fe04"           # 조각 15 앞(커밋 f343d3f의 코드)으로 같은 세계(small stage4 conflict brain2_ctx)를 300스텝 돌린 해시
PINNED_CTX_SLEEPY_300 = "4e7c201dfe07b1a50dfad40b18386f38589d976905bc07b9ad023f976c6167e4"    # 같은 코드 · 잠 문턱을 낮추고 배움 비용을 켠 세계
PINNED_CTX_BUSH_300 = "e424e3e6ddde55a01b8f90b04b6ffb2f6da17c83f7a100dec6a60a0f70dd1187"      # 같은 코드 · 덤불을 켠 세계
WORLD_SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def _hash300(**kw) -> str:
    w = World(small("stage4", "conflict", "brain2_ctx", **kw))
    w.run(300)
    tab, gtab = b2.block_table(w.cfg), b2.block_table(w.cfg, genes=True)
    nb = tab["ctx_use"][0] + tab["ctx_use"][1]
    ng = gtab["ctx_prune"][0] + gtab["ctx_prune"][1]
    h = hashlib.sha256()
    for name, arr in sorted(w.state_arrays().items()):
        if name == "counters" and arr.shape[0] > 40 and not arr[40:].any():
            arr = arr[:40]     # 먹이사슬 계수기 꼬리(40~) — 꺼진 세계에서는 늘 0
        if name == "page_m" or (name == "a_held2" and (arr == -1).all()) or (name in ("hit_tr", "egg_t", "egg_sig", "egg_tot", "sex", "father_age", "n_sire", "orn", "pref_orn", "pref_voice", "voice_tr", "neu", "sex_tot", "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_imprint", "hm_gest", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_F", "hm_imm", "hm_nut", "hm_soc", "hm_scar", "say_prev", "hit_hold", "gr_hold", "gr_by", "ate_bad") and not np.any(arr)) or (name in ("an_tgt", "an_tid", "father", "hit_step", "hm_mom", "hm_gp") and (arr == -1).all()):
            continue    # 고정값 뒤에 생긴 칸(짝 거절 · 알 단속) — 꺼진 세계에서는 늘 0이라 건너뛴다
        a = np.ascontiguousarray(arr[:, :nb] if name == "b2" else (arr[:, :ng] if name == "b2g" else arr))
        h.update(name.encode())
        h.update(a.tobytes())
    assert not w.s.b2[:, nb:].any() and not w.lang_tot.any() and not w.talk               # 뒤에 덧붙은 말 부위 블록은 한 칸도 안 움직였다
    d = b2.gene_defaults(w.cfg, True)
    assert (w.s.b2g[w.s.alive, ng:] == d[ng:]).all()                                      # 말 부위 유전자는 처음 값 그대로(꺼진 세계에서는 변이도 없다)
    assert "lang_said" not in w.summary()
    return h.hexdigest()


def test_lang_off_is_bit_identical_to_ctx_code():
    assert _hash300() == PINNED_CTX_300
    assert _hash300(brain2_cost_plast=0.001, **WORLD_SLEEPY) == PINNED_CTX_SLEEPY_300
    assert _hash300(bush_enabled=True) == PINNED_CTX_BUSH_300


def test_resume_equals_uninterrupted(tmp_path):
    w = World(small("stage4", "conflict", "brain2_lang", **TALKY, **WORLD_SLEEPY))
    w.run(120)
    path = ckpt.save(w, tmp_path / "ck")
    w.run(120)
    want = w.state_hash()
    w2, _ = ckpt.load(path)
    w2.run(120)
    assert w2.state_hash() == want
    a = World(small("stage4", "conflict", "brain2_lang", **TALKY))                        # 같은 씨앗의 두 판은 같은 말을 한다(난수 없음)
    b = World(small("stage4", "conflict", "brain2_lang", **TALKY))
    a.run(80)
    b.run(80)
    assert a.state_hash() == b.state_hash() and np.array_equal(a.lang_tot, b.lang_tot) and np.array_equal(a.drain_talk(), b.drain_talk())


def _make_old(path: Path, w: World, version: int, cut_state: str, cut_gene: str) -> tuple:
    """저장된 체크포인트를 옛 배치처럼 고친다(cut_* 블록 앞까지만 남기고 b2_version = version). (옛 상태 칸 수, 옛 유전자 칸 수)."""
    nb = b2.block_table(w.cfg)[cut_state][0]
    ng = b2.block_table(w.cfg, genes=True)[cut_gene][0]
    with np.load(path) as z:
        arrays = {kk: z[kk] for kk in z.files}
    arrays["b2"] = arrays["b2"][:, :nb]
    arrays["b2g"] = arrays["b2g"][:, :ng]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = version
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))
    return nb, ng


def test_version11_checkpoint_loads_filled_and_lang_switches_on(tmp_path):
    ctx = small("stage4", "conflict", "brain2_ctx", **WORLD_SLEEPY)                      # 버전 11 시절의 켠 세계: 말 부위 없음
    w = World(ctx)
    w.run(200)
    path = ckpt.save(w, tmp_path / "ck")
    ref = ckpt.save(w, tmp_path / "ref")
    nb11, ng11 = _make_old(path, w, 11, "lang_s", "lang_tie")
    w11, meta = ckpt.load(path)
    assert meta["b2_filled_from"] == (nb11, ng11)
    a = w11.s.alive
    assert np.array_equal(w11.s.b2[:, :nb11], w.s.b2[:, :nb11]) and np.array_equal(w11.s.b2g[:, :ng11], w.s.b2g[:, :ng11])
    assert not w11.s.b2[:, nb11:].any()                                # 새 상태 블록은 0
    d = b2.gene_defaults(w11.cfg, False)
    assert (w11.s.b2g[a, ng11:] == d[ng11:]).all()                     # 새 유전자 블록은 넘어온 개체의 기본값
    w12, meta12 = ckpt.load(ref)
    assert meta12["b2_filled_from"] is None
    w11.run(120)
    w12.run(120)                                                       # 꺼져 있으면 이어 돈 행동이 버전 12 줄에서 이어 돈 것과 같다
    al = w11.s.alive
    for name in w11.state_arrays():
        if name == "b2g":                                              # 죽은 칸에 남은 줄은 뜻이 없다(채워 읽을 때 새 유전자는 산 개체에만 넣는다)
            assert np.array_equal(w11.s.b2g[:, :ng11], w12.s.b2g[:, :ng11]) and np.array_equal(w11.s.b2g[al], w12.s.b2g[al])
        else:
            assert np.array_equal(getattr(w11.s, name), getattr(w12.s, name)), name
    assert rel_residual(w11) < 1e-9
    # 같은 체크포인트에서 말 부위를 켠다(run branch --set brain2_lang=1): 새 가중치는 0에서 시작하고 타고난 짝만으로 말이 나온다
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_lang", **TALKY, **WORLD_SLEEPY))
    assert on.s.b2_l[b2.L_SW_LANG] == 1
    gt = b2.block_table(on.cfg, genes=True)
    al = on.s.alive
    assert not on.s.b2g[al, gt["lang_say"][0]:gt["lang_dir"][0] + 1].any()
    assert np.allclose(on.s.b2g[al, gt["lang_tie"][0]:gt["lang_tie"][0] + NW], lx.LEX_GAIN) and (on.s.b2g[al, gt["lang_trust"][0]:gt["lang_trust"][0] + NW] == 1.0).all()
    on.run(1)
    ks = b2.block_table(on.cfg)["lang_s"][0]
    sp = on.s.alive & (on.s.b2[:, ks + b2.LS_SAID] > 0)
    assert sp.any() and np.array_equal(on.s.b2[sp, ks + b2.LS_ZTRUE], on.s.b2[sp, ks + b2.LS_ZMAX])     # 첫 스텝의 말은 통째로 타고난 짝의 몫
    on.run(120)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all() and on.lang_tot[NW] > 50
    # 돌고 있는 세계에서 켜고 끄기(World.set_config)
    live = World(ctx)
    live.run(40)
    live.set_config(small("stage4", "conflict", "brain2_lang", **TALKY, **WORLD_SLEEPY))
    assert not live.s.b2g[live.s.alive, gt["lang_say"][0]:gt["lang_dir"][0] + 1].any()   # 꺼진 동안 변이가 없었다
    live.run(40)
    assert live.lang_tot[NW] > 0 and rel_residual(live) < 1e-9
    live.set_config(ctx)
    tab = b2.block_table(ctx)
    assert not live.s.b2[:, tab["lang_s"][0]:tab["lang_w"][0]].any()                     # 끄면 낸 · 들은 낱말이 지워진다
    live.run(20)
    assert rel_residual(live) < 1e-9


def test_older_checkpoints_still_load(tmp_path):
    w = World(small("stage4", "conflict", "brain2"))                   # 버전 3 시절의 켠 세계
    w.run(100)
    path = ckpt.save(w, tmp_path / "ck")
    _make_old(path, w, 3, "am_w", "am_us")
    on, _ = ckpt.load(path, cfg=small("stage4", "conflict", "brain2_lang", **TALKY))     # 버전 3 줄에서 말 부위까지 켠다
    on.run(100)
    on.check_sane()
    assert rel_residual(on) < 1e-9 and np.isfinite(on.s.b2[on.s.alive]).all() and on.lang_tot[NW] > 0


def test_checkpoint_still_refuses_other_versions(tmp_path):
    w = World(small("stage4", "conflict", "brain2_lang"))
    w.run(5)
    path = ckpt.save(w, tmp_path / "ck")
    for bad in (2, b2.B2_VERSION + 1):
        meta = json.loads(path.with_suffix(".json").read_text())
        meta["b2_version"] = bad
        path.with_suffix(".json").write_text(json.dumps(meta))
        with pytest.raises(ValueError, match="뇌 2.0"):
            ckpt.load(path)


def test_runner_writes_talk_in_english_and_stats(tmp_path):
    """실행 폴더: talk.tsv(스텝 · 말한 개체 id · 영어 낱말 · 자리 · 들은 가장 가까운 개체 id — 창 안의 말만) · stats.jsonl의 낱말별 누계."""
    cfg = small("stage4", "conflict", "brain2_lang", **{**TALKY, "lang_log_every": 40, "lang_log_len": 5})
    r = Runner.new(tmp_path / "run", cfg)
    r.loop(400, quiet=True)
    r.close()
    text = (tmp_path / "run" / "talk.tsv").read_text()
    lines = text.splitlines()
    assert lines[0] == "step\tid\tword\tx\ty\theard_by" and len(lines) > 20
    steps = set()
    for ln in lines[1:]:
        f = ln.split("\t")
        assert len(f) == 6 and f[2] in W and int(f[1]) >= 0 and int(f[5]) >= -1 and 0 <= float(f[3]) <= 256 and 0 <= float(f[4]) <= 256
        steps.add(int(f[0]))
    assert steps <= {st for st in range(400) if st % 40 < 5} and len(steps) >= 10
    rows = [json.loads(ln) for ln in (tmp_path / "run" / "stats.jsonl").read_text().splitlines()]
    assert rows and tuple(rows[-1]["lang_words"]) == lx.WORDS and rows[-1]["lang_said"] == sum(rows[-1]["lang_words"].values()) > 0
    # 이어 돌리면 체크포인트 뒤에 쓴 줄은 잘라 내고 다시 쓴다(같은 줄이 두 번 안 남는다)
    two = Runner.resume(tmp_path / "run")
    assert (tmp_path / "run" / "talk.tsv").read_text() == text
    two.loop(100, quiet=True)
    two.close()
    more = (tmp_path / "run" / "talk.tsv").read_text()
    assert more.startswith(text) and len(more) > len(text) and more.count("step\tid\tword") == 1
    seen = [ln.split("\t")[0] + "\t" + ln.split("\t")[1] for ln in more.splitlines()[1:]]
    assert len(seen) == len(set(seen))                                                    # (스텝, 개체)마다 많아야 한 낱말
    # 창을 끄면(lang_log_every = 0) 파일을 안 만든다
    r0 = Runner.new(tmp_path / "quiet", small("stage4", "conflict", "brain2_lang", **{**TALKY, "lang_log_every": 0}))
    r0.loop(60, quiet=True)
    r0.close()
    assert not (tmp_path / "quiet" / "talk.tsv").exists() and r0.world.lang_tot[NW] > 0
