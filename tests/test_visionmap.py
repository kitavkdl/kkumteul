"""시야 칸 가르기(visionmap) 시험 — vision_fovea가 0이면 옛 식과 비트까지 같고, 켜면 가운데 칸이 좁고 가장자리 칸이 넓다.

    python3 -m pytest -q tests/test_visionmap.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_body import _place, hand_world  # noqa: E402
from test_stages import rel_residual, small  # noqa: E402
from kkumteul import body as bd  # noqa: E402
from kkumteul import visionmap as vm  # noqa: E402
from kkumteul.config import Config  # noqa: E402
from kkumteul.world import World  # noqa: E402

WIDE = dict(vision_fov=3.49, vision_fovea=math.radians(2.5))     # 사람 가로 시야 200도 · E2 2.5도(시험용 값)


def test_off_equals_the_old_uniform_formula_bit_for_bit():
    rs = np.random.RandomState(0)
    for fov, nsec in ((2.094, 8), (3.49, 8), (2.094, 5)):
        half = 0.5 * fov
        for a in rs.uniform(-4.0, 4.0, 3000):
            a = float(a)
            assert vm.sec_bin(a, half, fov, nsec, 0.0) == int(math.floor((a + half) / fov * nsec))
            assert vm.sec_bin(a, half, 2.0 * half, nsec, 0.0) == int(math.floor((a + half) / (2.0 * half) * nsec))
        for k in range(nsec):
            assert vm.sec_center(k, half, nsec, 0.0) == -half + (k + 0.5) * 2.0 * half / nsec
        assert vm.mid_center(half, nsec, 0.0) == half / nsec


def test_on_is_narrow_in_the_middle_wide_at_the_edge_and_symmetric():
    fov, nsec, e2 = WIDE["vision_fov"], 8, WIDE["vision_fovea"]
    half = 0.5 * fov
    aa = np.linspace(-half + 1e-9, half - 1e-9, 40001)
    ss = np.array([vm.sec_bin(float(a), half, fov, nsec, e2) for a in aa])
    assert ss.min() == 0 and ss.max() == nsec - 1 and np.all(np.diff(ss) >= 0)
    width = np.array([(ss == k).sum() for k in range(nsec)]) * (aa[1] - aa[0])
    assert np.allclose(width, width[::-1], rtol=2e-2)                       # 좌우 대칭
    assert width[4] < width[5] < width[6] < width[7]                        # 가운데에서 가장자리로 갈수록 넓다
    assert math.degrees(width[4]) < 6.0 and math.degrees(width[7]) > 50.0
    for k in range(nsec):
        c = vm.sec_center(k, half, nsec, e2)
        assert vm.sec_bin(c, half, fov, nsec, e2) == k                      # 칸의 가운데 각은 그 칸에 든다
        assert vm.sec_center(nsec - 1 - k, half, nsec, e2) == pytest.approx(-c)
    assert vm.sec_bin(vm.mid_center(half, nsec, e2), half, fov, nsec, e2) == nsec // 2
    assert vm.sec_bin(half + 0.1, half, fov, nsec, e2) >= nsec and vm.sec_bin(-half - 0.1, half, fov, nsec, e2) < 0


def test_config_rejects_negative_values():
    for bad in ("vision_fovea=-0.1", "body_face_ecc=-1"):
        with pytest.raises(ValueError):
            Config().with_overrides([bad])


def _three(**kw):
    """0번이 +x를 보고, 1번은 왼쪽 80도 · 2번은 오른쪽 5도에 거리 8로 선 세계. 1 · 2번의 표정을 손으로 적어 둔다."""
    w = hand_world(3, body_sig=True, body_face=True, **kw)
    s = w.s
    bd.body_init_sig(s, w.ip)
    _place(w, 0, 100.0, 100.0, 0.0)
    for q, deg in ((1, 80.0), (2, -5.0)):
        t = math.radians(deg)
        _place(w, q, 100.0 + 8.0 * math.cos(t), 100.0 + 8.0 * math.sin(t), 0.0)
    s.face[1, :] = 0.7
    s.face[2, :] = 0.4
    w.step()
    return w


def test_wide_eye_sees_the_side_and_reads_faces_only_near_the_middle():
    # 옛 눈(120도 · 같은 폭): 옆 80도의 개체는 안 보인다
    s = _three().s
    assert not (s.see_slot[0] == 1).any() and (s.see_slot[0] == 2).any()
    # 넓은 눈(200도 · 가운데가 좁은 칸): 옆 개체가 왼쪽 끝 칸에 보이고, 앞 개체는 가운데 쪽 칸에 보인다
    s = _three(**WIDE).s
    side, front = np.flatnonzero(s.see_slot[0] == 1), np.flatnonzero(s.see_slot[0] == 2)
    assert list(side) == [7] and len(front) >= 2 and front.min() >= 2 and front.max() <= 5
    assert np.allclose(s.see_face[0, 7], 0.7, atol=1e-6)                    # 표정 한계가 꺼져 있으면 끝 칸에서도 읽힌다
    for q in front:
        assert np.allclose(s.see_face[0, q], 0.4, atol=1e-6)
    # 표정 한계 35도: 끝 칸(가운데 각 60도쯤)의 개체는 보이되 표정은 안 읽히고, 가운데 쪽은 그대로 읽힌다
    s = _three(body_face_ecc=math.radians(35.0), **WIDE).s
    assert list(np.flatnonzero(s.see_slot[0] == 1)) == [7] and s.see_c[0, 7] > 0.0
    assert not s.see_face[0, 7].any()
    for q in np.flatnonzero(s.see_slot[0] == 2):
        assert np.allclose(s.see_face[0, q], 0.4, atol=1e-6)


def test_wide_eye_world_runs_and_conserves_energy():
    w = World(small("stage4", "conflict", "brain2_lang", body_face_ecc=math.radians(35.0), **WIDE))
    w.run(300)
    w.check_sane()
    assert rel_residual(w) < 1e-9 and w.summary()["pop"] > 20
