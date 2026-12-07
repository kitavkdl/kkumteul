"""흐린 기억(brain2_hipp_blur) · 겉질 패턴 복기(brain2_replay_ctx) · REM 아픔 소거(brain2_replay_rem) 시험. 꺼진 상태의 비트 같음은 다른 시험과 해시 견주기가 본다.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain2_blur.py
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_brain2_replay import WORLD_SLEEPY, live_through_a_hit, mk, put_to_sleep, sig, slots  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_hipp as hp  # noqa: E402
from kkumteul.world import World  # noqa: E402


def test_blend_keeps_what_both_events_share():
    old = np.array([1.0, 2.0, 3.0, 4.0])
    b = np.array([2.0, 1.0, 5.0, 6.0])
    hp._blend_set(old, b, 0, 4, 0.5)
    assert list(b) == [1.0, 2.0, 5.0, 3.0]               # 공통 둘 + 새것만 절반 + 옛것만 절반
    for k in range(6):                                   # 늘 1 · 2가 있고 나머지는 매번 다른 일 여섯 번
        old = b.copy()
        b[:] = [1.0, 2.0, 10.0 + 2 * k, 11.0 + 2 * k]
        hp._blend_set(old, b, 0, 4, 0.5)
    assert list(b[:2]) == [1.0, 2.0] and 3.0 not in b    # 되풀이된 것은 남고 한 번뿐인 것은 빠진다
    old = np.array([225.5, 0.0])                         # 0.5(음의 활동 표지)가 있어도 같은 칸으로 친다
    b = np.array([225.0, 0.0])
    hp._blend_set(old, b, 0, 2, 0.5)
    assert list(b) == [225.0, 0.0]


def test_fade_erases_the_least_salient_first():
    b = np.arange(1.0, b2.HEV_W + 1.0)
    hp._fade_event(b, 0, 0.5)
    assert np.all(b[:8] > 0) and np.all(b[8:b2.HEV_ZS_N] == 0)
    assert np.all(b[b2.HEV_X:b2.HEV_X + 6] > 0) and np.all(b[b2.HEV_X + 6:b2.HEV_X + b2.N_HEV_X] == 0)
    assert np.all(b[b2.HEV_XV + 6:b2.HEV_XV + b2.N_HEV_X] == 0) and b[b2.HEV_STR] > 0 and b[b2.HEV_R] > 0
    again = b.copy()
    hp._fade_event(again, 0, 0.5)
    assert np.array_equal(again, b)


def test_vivid_event_stays_while_plain_ones_mix():
    lab = mk(0, brain2_hipp_blur=0.5)
    live_through_a_hit(lab, sig(0))

    def look(n):                                          # 같은 개체를 아프지 않게 다시 본다
        for _ in range(n):
            lab.clear_sens()
            lab.see(0, 3, 0.8, sig(0))
            lab.step()

    look(15)                                              # 맞은 직후(노르아드레날린이 남은 동안)의 쓰기는 같은 일의 이어짐이다
    ev = slots(lab)
    vivid = [e for e in range(b2.N_HEV) if ev[e, b2.HEV_PAIN] > 0 and ev[e, b2.HEV_STR] >= 0.8]
    assert vivid, ev[:, b2.HEV_STR]
    kept = ev[vivid[0], :b2.HEV_KEY_N].copy()
    look(40)
    assert np.array_equal(slots(lab)[vivid[0], :b2.HEV_KEY_N], kept)


def _slept(seed: int, steps: int = 80, **kw):
    lab = mk(seed, cortex=True, brain2_ctx_w3=True, **kw)
    live_through_a_hit(lab, sig(seed))
    for _ in range(steps):
        put_to_sleep(lab)
        lab.clear_sens()
        lab.step()
    return lab


def test_replay_teaches_the_cortex_pattern():
    off, on = _slept(0), _slept(0, brain2_replay_ctx=0.1)
    rec = lambda lab: np.concatenate([lab.block("ctx_slow")[0].ravel(), lab.Hrec[0].ravel()])
    assert not np.array_equal(rec(off), rec(on))
    assert np.abs(rec(on)).sum() > np.abs(rec(off)).sum()


def test_rem_dulls_pain_without_touching_fear_weights():
    off, on = _slept(0), _slept(0, brain2_replay_rem=True)
    assert on.block("rp_out")[0][b2.RPO_REM] > 0
    pain_e = lambda lab: lab.block("am_e")[0][b2.US_PAIN * b2.N_CTX:(b2.US_PAIN + 1) * b2.N_CTX].sum()
    assert pain_e(on) > pain_e(off)
    assert np.array_equal(on.block("am_w"), off.block("am_w"))


def test_world_ledger_with_all_new_switches_on():
    w = World(small("stage4", "conflict", "brain2_replay", brain2_cost_plast=0.001, brain2_ctx_w3=True, brain2_hipp_blur=0.5,
                    brain2_replay_ctx=0.1, brain2_replay_rem=True, brain2_thal_kappa_floor=0.7, brain2_thal_kappa_need=1.0, **WORLD_SLEEPY))
    w.run(500)
    assert rel_residual(w) < 1e-9 and np.isfinite(w.s.b2[w.s.alive]).all()
