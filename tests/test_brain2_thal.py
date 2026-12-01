"""뇌 2.0 "가" 단계 조각 4(시상) 시험 — 적응 · 몸 상태의 이득 · 나눗셈 정규화 · 문(설계 5.1, 설계 11절 시험 4).

    python3 -m pytest -q tests/test_brain2_thal.py

세계 없이 `Lab`으로 뇌만 돌린다. `thal_step`을 지난 값은 스텝 뒤의 `lab.obs`, 들어온 값은 `lab._obs_in`이다.
감각 묶음 번호는 `sense_groups`의 줄 차례다(0 · 1 시야 · 2 듣기 · 3 냄새 · 4 닿음 · 5 보이는 맛 · 6 입안의 맛 · 7 통증 · 8 온도 · 9 평형 · 10 고유감각).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import brain2 as b2  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402

G_VIS, G_HEAR, G_SMELL, G_PAIN = 0, 2, 3, 7


def body_of(energy=1.0, pain=0.0, **kw) -> np.ndarray:
    """몸 신호 한 줄 (1, N_BI). 기본은 설정점의 에너지 · 나머지 0."""
    x = np.zeros((1, b2.N_BI))
    x[0, b2.BI_ENERGY] = energy
    x[0, b2.BI_PAIN] = pain
    for k, v in kw.items():
        x[0, getattr(b2, "BI_" + k.upper())] = v
    return x


def quiet_obs(lab) -> np.ndarray:
    return np.zeros((lab.n, lab.cfg.n_in), dtype=np.float32)


def cols(lab, m: int) -> slice:
    s, n, _ = (int(x) for x in lab.groups[m])
    return slice(s, s + n)


def test_group_table_matches_constants():
    lab = Lab()
    kinds = [int(k) for k in lab.groups[:, 2]]
    assert len(lab.groups) == 11 and kinds[G_PAIN] == 1 and kinds[G_HEAR] == 2 and kinds[G_VIS] == 0
    assert lab.groups[G_SMELL, 1] == 1 and lab.groups[G_VIS, 1] == lab.cfg.vision_sectors
    assert lab.block("adapt").shape[1] == int(lab.groups[:, 1].sum())            # 시상을 거치는 칸마다 적응 상태 하나
    assert lab.block("thal_gate").shape[1] == len(lab.groups)
    assert lab.gene("thal").shape[1] == 5 * len(lab.groups)


def test_habituation_and_recovery():
    """시험 4: 한 칸에 1.0을 20스텝 → 나가는 값이 첫 스텝의 50% 아래 · 100스텝 쉰 뒤 80% 위."""
    lab = Lab()
    c = cols(lab, G_VIS).start + 2
    obs = quiet_obs(lab)
    obs[0, c] = 1.0
    outs = []
    for _ in range(20):
        lab.step(obs, body_of())
        outs.append(float(lab.obs[0, c]))
    rest = quiet_obs(lab)
    for _ in range(100):
        lab.step(rest, body_of())
        assert abs(float(lab.obs[0, c])) < 1e-6                                   # 쉬는 동안 되튐(음수)이 없다
    lab.step(obs, body_of())
    back = float(lab.obs[0, c])
    print(f"\n[습관화] 첫 스텝 {outs[0]:.4f} -> 20스텝째 {outs[-1]:.4f} (비 {outs[-1] / outs[0]:.3f}) · 100스텝 쉰 뒤 {back:.4f} (첫 값의 {back / outs[0]:.3f}배)")
    assert outs[-1] < 0.5 * outs[0]
    assert all(outs[i + 1] <= outs[i] + 1e-7 for i in range(len(outs) - 1))      # 되풀이할수록 줄기만 한다
    assert back > 0.8 * outs[0]


def test_habituation_is_column_specific():
    """그동안 같은 묶음의 딴 칸에 처음 준 자극은 길들지 않은 개체의 값과 5% 안."""
    a, b = Lab(seed=1), Lab(seed=1)
    for _ in range(20):
        b.step(quiet_obs(b), body_of())                                          # 대조도 같은 스텝 수를 살게 한다(깔린 아세틸콜린이 자리 잡도록)
    c0 = cols(a, G_VIS).start + 2
    c1 = cols(a, G_VIS).start + 5
    train = quiet_obs(a)
    train[0, c0] = 1.0
    for _ in range(20):
        a.step(train, body_of())
    probe = quiet_obs(a)
    probe[0, c0] = 1.0                                                           # 길든 칸은 계속 켜 둔 채
    probe[0, c1] = 0.8                                                           # 딴 칸에 처음 준다
    a.step(probe, body_of())
    b.step(probe, body_of())
    got, ref = float(a.obs[0, c1]), float(b.obs[0, c1])
    print(f"\n[칸 하나에만] 딴 칸의 값: 길든 개체 {got:.4f} · 안 길든 개체 {ref:.4f} (차 {abs(got - ref) / ref:.2%}) · 길든 칸 {float(a.obs[0, c0]):.4f} / {float(b.obs[0, c0]):.4f}")
    assert ref > 0.1 and abs(got - ref) <= 0.05 * ref
    assert a.obs[0, c0] < 0.6 * b.obs[0, c0]                                     # 길든 칸은 실제로 줄어 있다


def test_dishabituation_by_na_burst():
    """길든 뒤 K_NM_BURST[NM_NA] = 0.8 → 다음 스텝 나가는 값이 길든 값의 1.3배 위."""
    lab = Lab()
    c = cols(lab, G_VIS).start + 2
    obs = quiet_obs(lab)
    obs[0, c] = 1.0
    for _ in range(20):
        lab.step(obs, body_of())
    habituated = float(lab.obs[0, c])
    lab.block("nm_burst")[0, b2.NM_NA] = 0.8
    lab.step(obs, body_of())
    burst = float(lab.obs[0, c])
    lab.step(obs, body_of())                                                     # 터짐은 한두 스텝짜리 — 곧 도로 길든다
    print(f"\n[탈습관화] 길든 값 {habituated:.4f} -> 노르아드레날린 터짐 0.8 뒤 {burst:.4f} ({burst / habituated:.2f}배) · 한 스텝 더 {float(lab.obs[0, c]):.4f}")
    assert burst > 1.3 * habituated


def test_divisive_normalisation():
    """한 묶음에 [1, 2, 1]과 [10, 20, 10] → 나가는 무늬(합으로 나눈 것)의 차 < 0.05."""
    res = {}
    for scale in (1.0, 10.0):
        lab = Lab()
        s = cols(lab, G_VIS).start
        obs = quiet_obs(lab)
        obs[0, s:s + 3] = np.array([1, 2, 1], dtype=np.float32) * scale
        lab.step(obs, body_of())
        out = lab.obs[0, s:s + 8].astype(np.float64)
        res[scale] = (out / out.sum(), out.sum())
    diff = float(np.abs(res[1.0][0] - res[10.0][0]).max())
    print(f"\n[정규화] 무늬 차 {diff:.5f} · 합 {res[1.0][1]:.3f} -> {res[10.0][1]:.3f}(들어온 합은 열 배)")
    assert diff < 0.05
    assert res[10.0][1] < 1.5 * res[1.0][1]                                      # 크기는 눌린다(열 배 → 1.5배 아래)
    # 정규화 몫을 0으로 하면 크기가 그대로 간다(대조)
    lab = Lab()
    lab.gene("thal")[0, 2::5] = 0.0
    s = cols(lab, G_VIS).start
    obs = quiet_obs(lab)
    obs[0, s:s + 3] = [10, 20, 10]
    lab.step(obs, body_of())
    assert lab.obs[0, s:s + 8].sum() > 5 * res[1.0][1]


def test_sleep_closes_all_but_pain():
    """잠든 개체: 보통 묶음의 나가는 값 ≤ 바닥 × 들어온 값 · 통증 · 큰 소리 묶음은 깬 때와 같음."""
    awake, asleep = Lab(), Lab()
    asleep.block("sleep")[0, b2.SL_S] = 0.9
    asleep.block("sleep")[0, b2.SL_ASLEEP] = 1.0
    obs = quiet_obs(awake)
    for m in (G_VIS, 1, G_HEAR, G_PAIN):
        obs[0, cols(awake, m)] = 1.0
    awake.step(obs, body_of())
    asleep.step(obs, body_of())
    assert asleep.block("sleep")[0, b2.SL_ASLEEP] == 1.0 and awake.block("sleep")[0, b2.SL_ASLEEP] == 0.0
    floor = float(awake.gene("thal")[0, 4])
    for m in (G_VIS, 1):
        assert (asleep.obs[0, cols(asleep, m)] <= floor * obs[0, cols(asleep, m)] + 1e-7).all()
        assert (awake.obs[0, cols(awake, m)] > 2 * asleep.obs[0, cols(asleep, m)]).all()
    for m in (G_PAIN, G_HEAR):
        assert np.allclose(asleep.obs[0, cols(asleep, m)], awake.obs[0, cols(awake, m)], atol=1e-6)
    print(f"\n[잠] 시야 깬 {awake.obs[0, cols(awake, 0)][0]:.4f} -> 잠 {asleep.obs[0, cols(asleep, 0)][0]:.4f}(바닥 {floor}) · 통증 {awake.obs[0, cols(awake, G_PAIN)][0]:.4f} = {asleep.obs[0, cols(asleep, G_PAIN)][0]:.4f}")


def test_opioid_closes_pain_gate():
    """K_NM_BURST[NM_OPI] = 0.8 → 통증 묶음의 나가는 값이 줄어듦(다른 묶음은 그대로)."""
    base, burst = Lab(), Lab()
    burst.block("nm_burst")[0, b2.NM_OPI] = 0.8
    obs = quiet_obs(base)
    obs[0, cols(base, G_PAIN)] = 1.0
    obs[0, cols(base, G_VIS)] = 1.0
    base.step(obs, body_of())
    burst.step(obs, body_of())
    p0, p1 = float(base.obs[0, cols(base, G_PAIN)][0]), float(burst.obs[0, cols(burst, G_PAIN)][0])
    print(f"\n[아편계] 통증 묶음 {p0:.4f} -> {p1:.4f} ({p1 / p0:.2f}배) · 문 {float(base.block('thal_gate')[0, G_PAIN]):.3f} -> {float(burst.block('thal_gate')[0, G_PAIN]):.3f}")
    assert p1 < 0.9 * p0
    assert np.allclose(base.obs[0, cols(base, G_VIS)], burst.obs[0, cols(burst, G_VIS)], atol=1e-6)


def test_hunger_gain_on_smell_and_taste():
    """몸 상태의 이득: 굶주리면 냄새 묶음이 커지고(기본 이득 행렬), 시야는 그대로다."""
    full, hungry = Lab(), Lab()
    obs = quiet_obs(full)
    obs[0, cols(full, G_SMELL)] = 1.0
    obs[0, cols(full, G_VIS)] = 1.0
    full.step(obs, body_of(energy=1.0))
    hungry.step(obs, body_of(energy=0.4))
    sm0, sm1 = float(full.obs[0, cols(full, G_SMELL)][0]), float(hungry.obs[0, cols(hungry, G_SMELL)][0])
    print(f"\n[허기의 이득] 냄새 {sm0:.4f} -> {sm1:.4f} ({sm1 / sm0:.2f}배)")
    assert sm1 > 1.2 * sm0
    assert np.allclose(full.obs[0, cols(full, G_VIS)], hungry.obs[0, cols(hungry, G_VIS)], atol=1e-6)


def test_migrated_agent_is_identity():
    """fresh=False: thal_step 앞뒤의 obs가 같다 — 보통 묶음은 1e-3 안(문 편향 6 + 아세틸콜린), 통증 묶음은 3e-3 안(통증 문은 아세틸콜린이
    안 열어 σ(6) = 0.9975 그대로라 지나가는 몫이 0.2 + 0.8 · 0.9975 = 0.998). 첫 스텝은 깔린 아세틸콜린이 아직 0이라 보통 묶음도 3e-3 안."""
    lab = Lab(fresh=False, seed=3)
    rng = np.random.default_rng(5)
    worst, first, worst_pain = 0.0, 0.0, 0.0
    for t in range(30):
        obs = rng.uniform(0.0, 1.0, size=(1, lab.cfg.n_in)).astype(np.float32)
        lab.step(obs, body_of())
        diff = {m: float(np.abs(lab.obs[0, cols(lab, m)] - obs[0, cols(lab, m)]).max()) for m in range(len(lab.groups))}
        worst_pain = max(worst_pain, diff.pop(G_PAIN))
        d = max(diff.values())
        if t == 0:
            first = d
        else:
            worst = max(worst, d)
    print(f"\n[넘어온 개체] 보통 묶음: 첫 스텝 {first:.2e} · 이어 29스텝 최대 {worst:.2e} / 통증 묶음 최대 {worst_pain:.2e}")
    assert worst < 1e-3 and first < 3e-3 and worst_pain < 3e-3


def test_thal_lesion():
    """lesion("thal"): obs 그대로 · 20번 되풀이해도 안 줆."""
    lab = Lab()
    lab.lesion("thal")
    obs = quiet_obs(lab)
    obs[0, cols(lab, G_VIS)] = 1.0
    obs[0, cols(lab, G_PAIN)] = 1.0
    for _ in range(20):
        lab.step(obs, body_of())
        for m in (G_VIS, G_PAIN):
            assert np.array_equal(lab.obs[0, cols(lab, m)], obs[0, cols(lab, m)])
    assert np.abs(lab.block("adapt")).sum() == 0.0


def test_thal_extreme_inputs():
    """obs 모두 0 · 모두 1e6 · 부호가 섞인 큰 값: NaN · inf가 없고 문 ∈ [0, 1]."""
    for fill in (0.0, 1e6, -1e6):
        lab = Lab()
        obs = np.full((1, lab.cfg.n_in), fill, dtype=np.float32)
        for t in range(40):
            if t == 20:
                obs[0, ::2] = -obs[0, ::2]
            lab.step(obs, body_of(energy=0.0, pain=1e3))
        assert np.isfinite(lab.obs).all() and np.isfinite(lab.b).all()
        gate = lab.block("thal_gate")[0]
        assert ((gate >= 0.0) & (gate <= 1.0)).all()
        for m in range(len(lab.groups)):                                         # 부호를 뒤집지 않는다
            seg_in, seg_out = lab._obs_in[0, cols(lab, m)], lab.obs[0, cols(lab, m)]
            assert (seg_in * seg_out >= 0).all()
    # 잠든 개체에서도 같다
    lab = Lab()
    lab.block("sleep")[0, b2.SL_ASLEEP] = 1.0
    lab.block("sleep")[0, b2.SL_S] = 0.9
    lab.step(np.full((1, lab.cfg.n_in), 1e6, dtype=np.float32), body_of())
    assert np.isfinite(lab.obs).all()
    print("\n[극단] 0 · +1e6 · -1e6 · 잠든 개체: NaN 없음, 문 ∈ [0, 1]")
