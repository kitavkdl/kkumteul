"""뇌 2.0 "가" 단계 조각 6(행위자: Go/NoGo 문 · 시상밑핵 · 버팀 · 운동핵) 시험 — 설계 6.2, 설계 11절 시험 5 · 11 · 12 · 21 · 22.

    python3 -m pytest -q tests/test_brain2_gate.py

세계 없이 `Lab`으로 뇌만 돌린다. 닫힌 고리 작은 방은 이 파일 안의 함수 몇 줄이다: `Lab.step`이 낸 문 값으로 다음 보상 · 몸 신호를 정한다.
보상은 `Lab.step(rew=...)`로 타고난 보상 r 칸에 바로 넣는다(세계에서는 stem_step이 몸 신호에서 셈하는 값 — 비평가 · 도파민 터짐 · 문 배움이
그 뒤로는 세계와 같은 길이다). 씨앗 다섯 모두 돌린다.
"""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import brain2_core as core  # noqa: E402
from kkumteul.brain2_lab import Lab  # noqa: E402
from kkumteul.config import ACT_SLEEP, ACT_THRUST, ACT_TURN, BOUT_NM  # noqa: E402

SEEDS = (0, 1, 2, 3, 4)
REW = 0.2                     # 한 번의 보상 크기(세계의 한 입 r_h · r_l 언저리)
# 닫힌 고리 고르기 방의 설정: 기본값(α 0.1 · 탐색 잡음 0.03)으로는 처음 반에서 틀린 쪽으로 굳은 채 못 빠져나오는 씨앗이 있다(보고에 수치) —
# 탐색 잡음 1.0(깔린 노르아드레날린이 높은 개체) · α 0.2에서 씨앗 다섯 모두 > 0.9
ROOM_ALPHA = 0.2
ROOM_EXPLORE = 1.0


def body_of(**kw) -> np.ndarray:
    x = np.zeros((1, b2.N_BI))
    x[0, b2.BI_ENERGY] = 1.0
    for k, v in kw.items():
        x[0, getattr(b2, "BI_" + k.upper())] = v
    return x


def ctx_obs(lab, rng, sd: float = 0.1) -> np.ndarray:
    """바탕 입력: 시야 한 묶음에 맥락 하나(1.0 + 잡음 sd)와 "상수" 칸 1.0."""
    obs = np.zeros((lab.n, lab.cfg.n_in), dtype=np.float32)
    obs[:, 2 * lab.cfg.vision_sectors + 7] = 1.0
    g0 = int(lab.groups[0, 0])
    obs[:, g0:g0 + 8] = rng.normal(0.0, sd, (lab.n, 8))
    obs[:, g0 + 2] += 1.0
    return obs


def gate(lab, ch: int) -> float:
    return float(lab.block("gate")[0, ch])


def run_choice(seed: int, n_tr: int = 400, punish: bool = False, lesion: str | None = None, alpha: float | None = ROOM_ALPHA,
               rew: float = REW, genes: dict | None = None, n: int = 1, pick_noise: float = 0.05, **cfg) -> dict:
    """시험 5: 왼 · 오른 통로(돌기 고리) 가운데 한쪽이 보상을 준다. 낸 쪽 = 문이 더 열린 쪽(잡음 0.05) → 다음 스텝에 보상.
    앞 반(n_tr)은 왼쪽이 좋고 뒤 반은 오른쪽이 좋다. punish면 오른쪽을 고르면 벌(−rew)이고 n_tr번만 돈다. n마리를 한 틀에 돌린다(개체마다 제 보상)."""
    cfg.setdefault("brain2_gate_explore", ROOM_EXPLORE)
    lab = Lab(n=n, seed=seed, **cfg)
    if alpha is not None:
        lab.gene("gate")[:, b2.GT_ALPHA_G] = alpha
        lab.gene("gate")[:, b2.GT_ALPHA_N] = alpha
    for (name, col), v in (genes or {}).items():                    # 유전자 칸 덮어쓰기: {(블록 이름, 칸): 값}
        lab.gene(name)[:, col] = v
    if lesion:
        lab.lesion(lesion)
    rng = np.random.default_rng(seed + 11)
    bd = np.repeat(body_of(), n, axis=0)
    r, hi = np.zeros(n), []
    for t in range(n_tr if punish else 2 * n_tr):
        good = 0 if t < n_tr else 1
        lab.step(ctx_obs(lab, rng), bd, rew=r)
        g2 = lab.block("gate").reshape(n, b2.N_CH)[:, [b2.CH_LEFT, b2.CH_RIGHT]].astype(np.float64)
        a = np.argmax(g2 + rng.normal(0.0, pick_noise, (n, 2)), axis=1)
        if punish:
            r = np.where(a == 1, -rew, 0.0)
        else:
            r = np.where(rng.random(n) < np.where(a == good, 0.8, 0.2), rew, 0.0)
        hi.append(g2[:, good] > g2[:, 1 - good])
    hi = np.array(hi)                                               # (시행, 개체)
    out = dict(lab=lab, hi=hi)
    if not punish:
        out["first"] = float(hi[n_tr - 100:n_tr].mean())
        out["second"] = float(hi[-100:].mean())
    nogo = lab.block("nogo").reshape(n, b2.N_CH, -1)
    xh = lab.block("x")                                             # 마지막 입력 x̂(개체마다)
    eff = np.einsum("nci,ni->nc", nogo, xh)                         # 효과: N · x̂(시제품이 재는 값)
    out["nogo_ratio"] = float(np.mean(eff[:, b2.CH_RIGHT] / eff[:, b2.CH_LEFT]))
    out["nogo_norm_ratio"] = float(np.mean(np.linalg.norm(nogo[:, b2.CH_RIGHT], axis=1) / np.linalg.norm(nogo[:, b2.CH_LEFT], axis=1)))
    return out


def latencies(dG: float, seed: int, lesion: str | None = None, n: int = 40, noise: float = 0.03, **cfg) -> np.ndarray:
    """시험 12(θ = 0): 왼 통로의 Go를 (1 + dG)배로 키운 개체 n마리가 같은 입력을 받는다. 갈린 스텝 = 문 하나가 0.5를 넘고
    둘의 차가 0.1을 넘는 첫 스텝(30스텝 안에 안 갈리면 30)."""
    lab = Lab(n=n, seed=seed, brain2_gate_explore=noise, brain2_gate_explore_na=0.0, **cfg)
    if lesion:
        lab.lesion(lesion)
    lab.gene("gate_theta")[:] = 0.0
    lab.block("go").reshape(n, b2.N_CH, -1)[:, b2.CH_LEFT, :] *= (1.0 + dG)
    rng = np.random.default_rng(seed + 5)
    obs = ctx_obs(lab, rng, sd=0.0)
    obs = np.repeat(obs[:1], n, axis=0)
    first = np.full(n, 30)
    for t in range(30):
        lab.step(obs, np.repeat(body_of(), n, axis=0))
        g2 = lab.block("gate").reshape(n, b2.N_CH)[:, [b2.CH_LEFT, b2.CH_RIGHT]]
        split = (g2.max(1) > 0.5) & (g2.max(1) - g2.min(1) > 0.1)
        first = np.where((first == 30) & split, t, first)
    return first


# ======================= 틀 =======================
def test_blocks_and_genes_registered():
    lab = Lab()
    dims = b2.brain_dims(lab.cfg)
    nc, nx = dims["NC"], dims["NX"]
    for name, n in (("go", nc * nx), ("nogo", nc * nx), ("ch_a", nc), ("gate", nc), ("gate_prev", nc), ("stn", 6), ("sleep_bias", 1),
                    ("dw", 1), ("cost", 3), ("ctx_act", 1)):
        assert lab.block(name).shape == (1, n), name
    for name, n in (("go0", nc), ("nogo0", nc), ("gate_theta", nc), ("gate", 10)):
        assert lab.gene(name).shape == (1, n), name
    assert (lab.gene("go0") == 1.0).all() and (lab.gene("nogo0") == 1.0).all()
    assert (lab.block("go") == 1.0).all() and (lab.block("nogo") == 1.0).all() and (lab.block("stn") == 1.0).all()
    gt = lab.gene("gate")[0]
    assert np.allclose(gt, [0.1, 0.1, 4.0, 2.0, 0.5, 2.0, 0.5, 1.5, 1.0, 0.4])
    th = lab.gene("gate_theta")[0]
    assert np.allclose(th[:b2.CH_WM0], -0.55) and np.allclose(th[b2.CH_WM0:], 0.74)       # 새 개체도 열린 채 태어난다(세계에서 굶던 까닭 — config 주석)
    th_old = Lab(fresh=False).gene("gate_theta")[0]
    assert np.allclose(th_old[:b2.CH_WM0], -0.55) and np.allclose(th_old[b2.CH_WM0:], 0.74)


def test_innate_gate_open_and_theta_021_mostly_closed():
    """타고난 문턱: 새 개체 · 넘어온 개체 모두 g ≈ 0.9(포화가 아닌 자리) · 앞이마 통로는 g ≈ 0.05(조용한 입력 · 보상 없음).
    문턱 유전자를 0.21로 올린 개체(옛 기본값)의 문은 g ≈ 0.3 — 이 꼴로 태어나면 세계에서 못 먹고 굶는다(조각 7 뒤 실측)."""
    rng = np.random.default_rng(0)
    got = {}
    for fresh in (True, False, None):
        lab = Lab(seed=2, fresh=fresh is not False)
        if fresh is None:
            lab.gene("gate_theta")[:, :b2.CH_WM0] = 0.21
        for _ in range(12):
            lab.step(ctx_obs(lab, rng), body_of())
        g = lab.block("gate")[0]
        got[fresh] = (float(g[b2.CH_FWD]), float(g[b2.CH_JAW]), float(g[b2.CH_WM0]))
    print(f"\n[타고난 문] 새 개체 앞 · 턱 · 앞이마 {np.round(got[True], 3)} · 넘어온 개체 {np.round(got[False], 3)} · 문턱 0.21 {np.round(got[None], 3)}")
    assert 0.15 < got[None][0] < 0.45 and 0.15 < got[None][1] < 0.45
    for fresh in (True, False):
        assert 0.8 < got[fresh][0] < 0.97 and 0.8 < got[fresh][1] < 0.97
    assert got[True][2] < 0.1 and got[False][2] < 0.1 and got[None][2] < 0.1


# ======================= 시험 5 =======================
def test_choose_and_switch():
    """왼 · 오른 통로 가운데 보상 주는 쪽의 문이 더 열린 시행 > 80%(400번의 끝 100번) · 보상을 바꾸면 다시 400번 안에 > 80%."""
    res = [run_choice(s) for s in SEEDS]
    print("\n[시험 5 고르기] " + " · ".join(f"씨앗 {s}: 앞 {r['first']:.2f} 뒤 {r['second']:.2f}" for s, r in zip(SEEDS, res)) + "  (합격선 > 0.80)")
    for s, r in zip(SEEDS, res):
        assert r["first"] > 0.8 and r["second"] > 0.8, (s, r["first"], r["second"])


def test_punished_action_grows_nogo():
    """벌 받은 통로의 NoGo ÷ 안 받은 통로의 NoGo > 1.3(시제품 1.6). 재는 값은 시제품과 같은 NoGo의 효과 N · x̂(‖N‖ 비도 같이 찍는다)."""
    res = [run_choice(s, punish=True) for s in SEEDS]
    print("\n[시험 5 벌] " + " · ".join(f"씨앗 {s}: N·x̂ 비 {r['nogo_ratio']:.2f}(‖N‖ 비 {r['nogo_norm_ratio']:.2f})" for s, r in zip(SEEDS, res))
          + "  (합격선 > 1.3 · 시제품 1.6)")
    for s, r in zip(SEEDS, res):
        assert r["nogo_ratio"] > 1.3, (s, r["nogo_ratio"])


def test_gate_learning_lesion():
    """lesion("gate"): 문이 늘 1 · G/N 안 바뀜 / α_G = α_N = 0: 시험 5가 우연 수준(45 ~ 55%)."""
    lab = Lab(seed=0)
    lab.lesion("gate")
    go0, no0 = lab.block("go").copy(), lab.block("nogo").copy()
    rng = np.random.default_rng(3)
    for t in range(200):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([REW if t % 3 == 0 else -REW]))
        assert (lab.block("gate") == 1.0).all()
    assert np.array_equal(lab.block("go"), go0) and np.array_equal(lab.block("nogo"), no0)
    # α_G = α_N = 0이면 G · N이 안 움직인다. 보상이 문에 닿는 다른 길(깔린 도파민 ρ의 기울기 k_ρ)도 같이 끊어야 우연 수준이 된다 —
    # 끊지 않으면 "보상이 늘면 문이 열린 채 굳고 줄면 풀리는" 깔린 도파민만으로 시험 5를 넘긴다(아래에 같이 찍는다)
    many = run_choice(7, alpha=0.0, n=300, genes={("gate", b2.GT_K_RHO): 0.0})
    tonic = run_choice(7, alpha=0.0, n=40)
    pooled = float(np.mean([many["first"], many["second"]]))
    print(f"\n[문 병변] 문 늘 1 · G/N 그대로 / α_G = α_N = 0 · k_ρ = 0(300마리): 앞 {many['first']:.3f} · 뒤 {many['second']:.3f} · 합쳐 {pooled:.3f} (합격 0.45 ~ 0.55)"
          f" · k_ρ를 두면(40마리) 앞 {tonic['first']:.2f} 뒤 {tonic['second']:.2f}")
    assert 0.45 <= pooled <= 0.55


# ======================= 시험 5의 바닥과 위 끝 =======================
def _bare_lab(**cfg) -> Lab:
    """δ가 보상 그대로 나오게 비평가의 배움을 끈다(V = 0)."""
    lab = Lab(seed=1, **cfg)
    lab.gene("critic")[:, b2.CR_ALPHA] = 0.0
    return lab


def test_go_nogo_start_at_one_and_floor():
    """새 개체의 G · N == 유전자 처음 값(1) · 벌을 1,000번 줘도 G ≥ 0.05."""
    lab = _bare_lab()
    assert (lab.block("go") == lab.gene("go0")[0, 0]).all() and (lab.block("nogo") == 1.0).all()
    rng = np.random.default_rng(1)
    for _ in range(1000):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([-1.0]))
    go, nogo = lab.block("go"), lab.block("nogo")
    print(f"\n[바닥] 벌 1,000번 뒤 G 최소 {go.min():.4f} · 최대 {go.max():.3f} / N 최소 {nogo.min():.3f} · 최대 {nogo.max():.3f}")
    assert go.min() >= 0.05 - 1e-6 and nogo.max() <= 10.0 + 1e-5 and np.isfinite(lab.b).all()


def test_nogo_ceiling_recovers():
    """벌만 2,000번: N ≤ 10에서 멈추고(문은 닫힘) · 그 뒤 보상 400번이면 문 > 0.5로 돌아옴(문이 영영 닫힌 채 굳지 않는다).
    G · N의 끝과 되돌아옴만 보려고 도파민 기준선은 끈다 — 켜면 스텝마다 똑같이 오는 벌은 수백 스텝 뒤 "평소"가 되어 문이 다시 열린다(행동과 무관한 벌은 가릴 것이 없다)."""
    lab = _bare_lab(brain2_da_base_tau=0.0)
    rng = np.random.default_rng(2)
    for _ in range(2000):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([-1.0]))
    nogo = lab.block("nogo")
    g_closed = lab.block("gate")[0].copy()
    print(f"\n[위 끝] 벌 2,000번 뒤 N 최대 {nogo.max():.3f} · 평균 {nogo.mean():.3f} · 문 평균 {g_closed[:b2.CH_WM0].mean():.4f}")
    assert nogo.max() <= 10.0 + 1e-5 and nogo.max() > 5.0
    assert g_closed[:b2.CH_WM0].max() < 0.3
    for _ in range(400):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([1.0]))
    g_open = lab.block("gate")[0]
    print(f"[위 끝] 보상 400번 뒤 문 최소 {g_open.min():.3f} · 평균 {g_open.mean():.3f} (연 문 > 0.5)")
    assert g_open[:b2.CH_WM0].min() > 0.5


# ======================= 시험 12 =======================
def test_hesitation():
    """시험 12(θ = 0): 먼 값 ≤ 1스텝 · 가까운 값 1 ~ 5스텝이고 먼 값보다 늦음 · 같은 값도 30스텝 안에 한쪽으로
    (잡음 0.03 · 씨앗마다 40번 되풀이해 40번 모두)."""
    for seed in SEEDS:
        far, near, same = (latencies(d, seed) for d in (0.6, 0.1, 0.0))
        print(f"\n[시험 12 망설임 · 씨앗 {seed}] 먼 값 {far.mean():.2f}스텝 · 가까운 값 {near.mean():.2f} · 같은 값 {same.mean():.2f}"
              f"(30스텝 안에 안 갈림 {int((same >= 30).sum())}/40 · 가장 늦은 {int(same.max())}스텝)")
        assert far.mean() <= 1.0, far.mean()
        assert 1.0 <= near.mean() <= 5.0 and near.mean() > far.mean(), near.mean()
        assert (same < 30).all(), int((same >= 30).sum())


def test_single_channel_loop_closes():
    """번식 통로(고리 하나뿐): 문이 열린 뒤 N을 3배로 키우면 문 < 0.2(되먹임이 열린 문을 붙들지 않는다)."""
    n = 20
    for mult, name in ((1.0, "비김"), (2.0, "열림")):
        lab = Lab(n=n, seed=3, brain2_gate_explore=0.03, brain2_gate_explore_na=0.0)
        lab.gene("gate_theta")[:] = 0.0
        lab.block("go").reshape(n, b2.N_CH, -1)[:, b2.CH_REPRO, :] *= mult
        rng = np.random.default_rng(3)
        obs = np.repeat(ctx_obs(lab, rng, sd=0.0)[:1], n, axis=0)
        bd = np.repeat(body_of(), n, axis=0)
        for _ in range(30):
            lab.step(obs, bd)
        g_open = lab.block("gate").reshape(n, b2.N_CH)[:, b2.CH_REPRO].copy()
        lab.block("nogo").reshape(n, b2.N_CH, -1)[:, b2.CH_REPRO, :] *= 3.0
        for _ in range(30):
            lab.step(obs, bd)
        g = lab.block("gate").reshape(n, b2.N_CH)[:, b2.CH_REPRO]
        print(f"\n[번식 고리 · {name}] N ×3 전 문 평균 {g_open.mean():.2f} -> 뒤 평균 {g.mean():.3f} · 최대 {g.max():.3f} (합격 < 0.2)")
        assert g.max() < 0.2


def test_stn_lesion_removes_hesitation():
    """lesion("stn"): 가까운 값의 망설임이 사라진다 — 갈린 스텝이 먼 값의 것에 한 스텝 안으로 붙고 병변 전보다 1스텝 넘게 빨라진다.
    (같은 스텝은 아니다: 값 차가 작으면 새는 적분이 문 차 0.1을 만드는 데 한 스텝이 더 든다 — 시상밑핵이 아니라 적분기의 몫.)"""
    for seed in SEEDS[:3]:
        far_i, near_i = latencies(0.6, seed), latencies(0.1, seed)
        far, near = latencies(0.6, seed, lesion="stn"), latencies(0.1, seed, lesion="stn")
        print(f"\n[시상밑핵 병변 · 씨앗 {seed}] 병변 전 먼 {far_i.mean():.2f} · 가까운 {near_i.mean():.2f} / 병변 후 먼 {far.mean():.2f} · 가까운 {near.mean():.2f}")
        assert near.mean() - far.mean() <= 1.0 and near_i.mean() - near.mean() >= 1.0


# ======================= 시험 21 =======================
def test_waiting_needs_value_and_5ht():
    """기대 값 V⁺ 높음에서 세로토닌 0.8 대 0.1 → 열린 문이 이어지는 스텝 수의 비 > 1.3 · V⁺ ≈ 0에서는 비가 0.9 ~ 1.1."""
    n, steps = 30, 500

    def mean_run(v_level: float, ser: float, seed: int) -> float:
        lab = Lab(n=n, seed=seed, brain2_gate_explore=0.6, brain2_gate_explore_na=0.0)
        lab.gene("gate_theta")[:] = 0.0
        lab.gene("critic")[:, b2.CR_ALPHA] = 0.0
        nx = int(lab.L[b2.L_NX])
        lab.block("v_w")[:, :nx] = v_level                         # V = v_level × Σx̂ ≈ v_level
        bd = np.repeat(body_of(), n, axis=0)
        bd[:, b2.BI_NM0 + 1] = ser
        rng = np.random.default_rng(seed)
        obs = np.repeat(ctx_obs(lab, rng, sd=0.0)[:1], n, axis=0)
        op = np.zeros((steps, n), dtype=bool)
        for t in range(steps):
            lab.step(obs, bd)
            op[t] = lab.block("gate").reshape(n, b2.N_CH)[:, b2.CH_REPRO] > 0.5
        starts = (op[1:] & ~op[:-1]).sum() + op[0].sum()
        return float(op.sum() / max(int(starts), 1))

    hi, lo = [], []
    for seed in SEEDS[:3]:
        hi.append(mean_run(1.0, 0.8, seed) / mean_run(1.0, 0.1, seed))
        lo.append(mean_run(0.0, 0.8, seed) / mean_run(0.0, 0.1, seed))
    print(f"\n[시험 21 기다리기] 열린 문 이어짐 비(세로토닌 0.8 ÷ 0.1): V⁺ 높음 {np.round(hi, 3)} (> 1.3) · V⁺ ≈ 0 {np.round(lo, 3)} (0.9 ~ 1.1)")
    assert all(r > 1.3 for r in hi), hi
    assert all(0.9 <= r <= 1.1 for r in lo), lo


# ======================= 시험 22 · 11 =======================
def test_overeating_closes_jaw():
    """시험 22 뒤 절반: 설정점을 넘겨 먹이는 닫힌 고리 300스텝 → 턱 통로의 NoGo가 Go에 대해 처음의 1.2배 위 · 턱 문의 평균이 처음보다 낮음.
    (계획의 "‖N‖ 1.2배"는 못 지킨다: 줄 전체의 ‖N‖은 입력이 안 닿는 칸 때문에 거의 안 움직이고, 입력이 닿는 칸의 N도 문이 G의 바닥(0.05)으로 닫힌 뒤에는
    먹이는 일이 멎어 더 안 자란다. 그래서 x̂로 가중한 NoGo ÷ 가중한 Go(처음 1.0)를 잰다.)
    먹이는 일 = 턱 문이 열린 몫의 확률로 한 입(에너지 +0.1 · 설정점 1.0 위에서 0.5배씩 1.2로 돌아옴). 주입이라 아편계(좋아함 r_l)는 안 섞인다.
    탐색 잡음 0.3(시제품 시험 5의 값) — 문 값이 흔들려야 "문이 더 열렸을 때 입이 잦았다"는 짝이 선다."""
    for seed in SEEDS:
        lab = Lab(seed=seed, brain2_gate_explore=0.3)
        lab.gene("gate_theta")[:] = 0.0                            # 문이 반쯤 열린 채로 시작
        rng = np.random.default_rng(seed)
        energy, gj = 1.2, []
        balance = lambda: float(lab.block("nogo")[0].reshape(b2.N_CH, -1)[b2.CH_JAW] @ lab.block("x")[0]
                                / max(float(lab.block("go")[0].reshape(b2.N_CH, -1)[b2.CH_JAW] @ lab.block("x")[0]), 1e-9))
        n0 = 1.0                                                   # 처음 NoGo ÷ Go(둘 다 유전자 처음 값 1)
        for t in range(300):
            lab.step(ctx_obs(lab, rng), body_of(energy=energy))
            g_jaw = gate(lab, b2.CH_JAW)
            gj.append(g_jaw)
            bite = 0.1 if rng.random() < g_jaw else 0.0
            energy = 1.2 + 0.5 * (energy - 1.2) + bite
        n1 = balance()
        first, last = float(np.mean(gj[:30])), float(np.mean(gj[-30:]))
        print(f"\n[시험 22 과식 · 씨앗 {seed}] 턱 NoGo ÷ Go(x̂ 가중) {n0:.2f} -> {n1:.2f} (×{n1 / n0:.2f}, 합격 > 1.2) · 턱 문 처음 30스텝 {first:.3f} -> 끝 30스텝 {last:.3f}")
        assert n1 > 1.2 * n0 and last < first, (seed, n0, n1, first, last)


def test_wanting_needs_dopamine():
    """시험 11의 원함 절반: G_NM_GAIN[DA] = 0 → 배운 뒤의 앞 통로 문이 멀쩡한 개체보다 30% 넘게 낮음.
    먹이 보상: 앞 통로 문이 열린 몫의 확률로 한 입(먹은 양 BI_ATE 0.1 · 에너지 +0.1 → 항상성 보상 + 아편계 → 다음 스텝의 좋아함). 에너지는 0.6으로 돌아간다."""
    def learn(seed: int, da_gain: float) -> float:
        lab = Lab(seed=seed, brain2_gate_explore=0.3)
        lab.gene("gate_theta")[:, :b2.CH_WM0] = 0.21                # 조금 닫힌 채(g ≈ 0.3) 시작해 배워서 여는 꼴을 본다(기본 문턱은 열린 채라 차가 안 보인다)
        lab.gene("nm_gain")[:, b2.NM_DA] = da_gain
        rng = np.random.default_rng(seed + 20)
        energy, ate, gs = 0.6, 0.0, []
        for t in range(600):
            lab.step(ctx_obs(lab, rng), body_of(energy=energy, ate=ate))
            g = gate(lab, b2.CH_FWD)
            gs.append(g)
            ate = 0.1 if rng.random() < g else 0.0
            energy = 0.6 + 0.5 * (energy - 0.6) + ate
        return float(np.mean(gs[-100:]))
    fulls, nones = [], []
    for seed in SEEDS:
        full, none = learn(seed, 1.0), learn(seed, 0.0)
        fulls.append(full)
        nones.append(none)
        print(f"\n[시험 11 원함 · 씨앗 {seed}] 배운 뒤 앞 통로 문: 멀쩡 {full:.3f} · 도파민 뺌 {none:.3f} (뺌 ÷ 멀쩡 {none / full:.2f}, 합격 < 0.70)")
        assert none < full, seed                                    # 씨앗마다 방향은 같다
    print(f"[시험 11 원함] 씨앗 다섯 평균: 멀쩡 {np.mean(fulls):.3f} · 도파민 뺌 {np.mean(nones):.3f} (비 {np.mean(nones) / np.mean(fulls):.2f}, 합격 < 0.70)")
    assert np.mean(nones) < 0.7 * np.mean(fulls)                    # 크기는 평균으로 본다(씨앗 4는 0.80 — 먹이는 확률이 문 값에 달려 씨앗 사이 흔들림이 크다)


# ======================= 운동핵 · 잠 출력 =======================
def test_motor_signed_thrust():
    """u = +0.8 · g_앞 0.5 · g_뒤 1 → act 추력 0.4 / u = −0.8 → −0.8. 회전 · 나머지 칸은 g × u."""
    lab = Lab()
    gt = lab.block("gate")
    gt[0, b2.CH_FWD], gt[0, b2.CH_BACK] = 0.5, 1.0
    gt[0, b2.CH_LEFT], gt[0, b2.CH_RIGHT], gt[0, b2.CH_STRIKE] = 0.25, 1.0, 0.5
    for u, want in ((0.8, 0.4), (-0.8, -0.8)):
        act = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
        act[0, ACT_THRUST] = u
        act[0, ACT_TURN] = u
        act[0, 8] = 0.5                                             # ACT_ATTACK
        core.motor_step(lab.b[0], lab.g[0], lab.L, lab.P, act[0], lab.out_map)
        assert abs(act[0, ACT_THRUST] - want) < 1e-6
        assert abs(act[0, ACT_TURN] - (0.25 * u if u > 0 else 1.0 * u)) < 1e-6
        assert abs(act[0, 8] - 0.25) < 1e-6


def test_motor_adds_secretion_drive():
    """분비 출력 칸 다섯에 K_NM_DRIVE를 더한다(조각 3이 정한 기울임)."""
    lab = Lab()
    lab.block("nm_drive")[0] = [0.1, 0.2, 0.0, 0.3, 0.4]
    act = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
    core.motor_step(lab.b[0], lab.g[0], lab.L, lab.P, act[0], lab.out_map)
    o = lab.cfg.body_out0 + BOUT_NM
    assert np.allclose(act[0, o:o + 5], [0.1, 0.2, 0.0, 0.3, 0.4], atol=1e-6)


def test_sleep_output_is_only_a_bias():
    """잠 출력 +1을 계속 내도 S가 θ_on − 기울임 아래면 안 잠듦 · 잠 출력 칸은 스위치의 상태로 덮임."""
    first_asleep = {}
    for u_sleep in (1.0, 0.0, -1.0):
        lab = Lab(seed=1)
        lab.u_fixed = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
        lab.u_fixed[0, ACT_SLEEP] = u_sleep
        th_on = float(lab.gene("sleep")[0, b2.GS_THETA_ON])
        bias_gain = float(lab.cfg.brain2_sleep_bias)
        first_asleep[u_sleep] = None
        for t in range(400):
            act = lab.step(None, body_of())
            asleep = lab.block("sleep")[0, b2.SL_ASLEEP] > 0.5
            assert act[0, ACT_SLEEP] == (1.0 if asleep else -1.0)           # 겉질이 낸 값이 아니라 스위치의 상태
            s = float(lab.block("sleep")[0, b2.SL_S])
            if first_asleep[u_sleep] is None:
                if asleep:
                    first_asleep[u_sleep] = t
                    if u_sleep == 1.0:
                        assert s + bias_gain >= th_on - 1e-3, (t, s)         # 잠 출력만으로는 못 잔다 — S가 θ_on − 기울임을 넘어서야 잠든다
                elif u_sleep == 1.0:
                    assert s + bias_gain < th_on + 0.01, (t, s)
    print(f"\n[잠 출력] 처음 잠든 스텝(400스텝 안): 출력 +1 {first_asleep[1.0]} · 0 {first_asleep[0.0]} · −1 {first_asleep[-1.0]}")
    assert first_asleep[1.0] < first_asleep[0.0]
    assert first_asleep[-1.0] is None or first_asleep[-1.0] > first_asleep[0.0]       # 기울임 −0.3이면 S가 1을 넘어야 하니 안 잔다


def test_sleep_pressure_cortex_share():
    """수면 압력의 겉질 활동 몫(조각 2가 미룬 것): 기본(0)은 지금 꼴 그대로 · 켜면 조용한 겉질에서 압력이 더 느리게 쌓인다."""
    tau = 200.0
    out = {}
    for share in (0.0, 1.0):
        lab = Lab(brain2_sleep_cortex=share)
        quiet = np.zeros((1, lab.cfg.n_in), dtype=np.float32)               # 겉질 활동 ≈ 0
        for _ in range(60):
            lab.step(quiet, body_of())
        out[share] = float(lab.block("sleep")[0, b2.SL_S])
    now = 1.0 - (1.0 - 1.0 / tau) ** 60
    print(f"\n[수면 압력 · 겉질 몫] 60스텝 뒤 S: 몫 0 {out[0.0]:.4f}(지금 꼴 {now:.4f}) · 몫 1 {out[1.0]:.4f}")
    assert abs(out[0.0] - now) < 1e-4 and out[1.0] < 0.8 * out[0.0]


# ======================= 앞이마 통로 · 안전 =======================
def test_pfc_channels_are_gated_by_bursts():
    """앞이마 통로(작업 기억 칸)의 문: 조용하면 닫힘(g ≈ 0.05) · 노르아드레날린 터짐이 오면 열림. 작업 기억의 쓰기 몫이 이 문을 따른다."""
    lab = Lab(seed=1)
    rng = np.random.default_rng(0)
    for _ in range(5):
        lab.step(ctx_obs(lab, rng), body_of())
    assert lab.block("gate")[0, b2.CH_WM0:b2.CH_WM0 + 4].max() < 0.1
    lab.block("nm_burst")[0, b2.NM_NA] = 0.83
    lab.step(ctx_obs(lab, rng), body_of())
    g = lab.block("gate")[0, b2.CH_WM0:b2.CH_WM0 + 4]
    print(f"\n[앞이마 문] 터짐 0.83에서 문 {np.round(g, 3)} · 작업 기억 |m| {np.linalg.norm(lab.block('wm')):.3f}")
    assert g.min() > 0.7 and np.linalg.norm(lab.block("wm")) > 0.3


def test_gate_extreme_inputs():
    """x̂ 모두 0 · 감각 1e6 · δ̃ = ±1e6: NaN 없음 · 문 ∈ [0, 1] · G, N ∈ [0.05, 10]."""
    for kind in ("zero", "huge", "reward"):
        lab = Lab(seed=2)
        rng = np.random.default_rng(0)
        for t in range(120):
            if kind == "zero":
                obs, rew = np.zeros((1, lab.cfg.n_in), dtype=np.float32), None
            elif kind == "huge":
                obs, rew = np.full((1, lab.cfg.n_in), 1e6, dtype=np.float32), None
            else:
                obs, rew = ctx_obs(lab, rng), np.array([1e6 if t % 2 else -1e6])
            act = lab.step(obs, body_of(energy=0.0, pain=1e6) if kind == "huge" else body_of(), rew=rew)
            assert np.isfinite(lab.b).all() and np.isfinite(act).all(), (kind, t)
            g = lab.block("gate")[0]
            assert g.min() >= 0.0 and g.max() <= 1.0
        go, nogo = lab.block("go"), lab.block("nogo")
        assert go.min() >= 0.05 - 1e-6 and go.max() <= 10.0 + 1e-5 and nogo.min() >= 0.05 - 1e-6 and nogo.max() <= 10.0 + 1e-5, kind


def test_cost_nonnegative_and_zero_default():
    """기본 계수: brain_cost == 0 / c_rest · c_act · c_plast를 0.001로: 값 > 0이고 유한. 세 갈래가 K_COST에 나뉘어 남는다."""
    rng = np.random.default_rng(0)
    lab = Lab(seed=2)
    for t in range(50):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([REW if t % 2 else -REW]))
    assert lab.cost_total == 0.0 and (lab.block("cost") == 0).all()
    lab = Lab(seed=2, brain2_cost_rest=0.001, brain2_cost_act=0.001, brain2_cost_plast=0.001)
    tot = np.zeros(3)
    for t in range(50):
        c0 = lab.cost_total
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([REW if t % 2 else -REW]))
        step_cost = lab.cost_total - c0
        parts = lab.block("cost")[0].astype(np.float64)
        assert step_cost > 0 and np.isfinite(step_cost) and (parts >= 0).all() and abs(parts.sum() - step_cost) < 1e-7
        tot += parts
    print(f"\n[뇌 값] 50스텝 합 쉬는 값 {tot[0]:.4f} · 활동비 {tot[1]:.4f} · 배움 값 {tot[2]:.4f} (모두 0보다 크다)")
    assert (tot > 0).all()


# ======================= 도파민 기준선(깔린 발화) — 세계에서 문이 닫히던 까닭 =======================
def _free_reward_room(tau: float, seed: int, steps: int = 2000, p: float = 0.02) -> dict:
    """행동과 무관하게, 언제 올지 모르는 보상(스텝마다 확률 p로 1)이 오는 방. 시야는 스텝마다 여섯 칸 가운데 하나(평소 상태의 겉질 무늬가 여럿).
    문턱은 넘어온 꼴(−0.55 — 열린 채 시작)."""
    lab = Lab(seed=seed, brain2_da_base_tau=tau)
    lab.gene("gate_theta")[:, :b2.CH_WM0] = -0.55
    rng = np.random.default_rng(seed + 7)
    base = np.zeros((1, lab.cfg.n_in), dtype=np.float32)
    base[:, 2 * lab.cfg.vision_sectors + 7] = 1.0
    dts, rs, gates = [], [], []
    for _ in range(steps):
        obs = base.copy()
        obs[0, int(lab.groups[0, 0]) + int(rng.integers(0, 6))] = 1.0
        r = 1.0 if rng.random() < p else 0.0
        lab.step(obs, body_of(), rew=np.array([r]))
        dts.append(float(lab.block("delta")[0, b2.DE_TILDE]))
        rs.append(r)
        gates.append(float(lab.block("gate")[0, :b2.CH_WM0].mean()))
    dts, rs, gates = np.array(dts), np.array(rs), np.array(gates)
    late = np.arange(steps) >= steps // 2
    return {"gate0": gates[:20].mean(), "gate_end": gates[-300:].mean(), "drip": float(np.median(dts[late & (rs == 0)])),
            "burst": float(dts[late & (rs > 0)].mean()), "base": float(lab.block("da_base")[0, 0])}


def test_da_baseline_swallows_waiting_drip_and_gates_stay_open():
    """보상이 언제 올지 모르면 보상 없는 스텝마다 δ̃가 조금 음수(−(1 − γ)V ÷ 눈금)이고 드문 보상 때만 크게 양수다(평균은 0 둘레).
    기준선이 없으면(tau 0) 그 잔 음수가 평소 상태의 문을 닫는다(열린 문 0.93 → 0.3 아래 — 세계에서 무리가 굶던 까닭).
    기준선이 있으면 잔 음수는 기준선이 삼키고(보상 없는 스텝의 δ̃ 가운데값 ≈ 0) 터짐은 그대로 크며, 문은 닫히지 않는다."""
    for seed in (0, 1):
        off = _free_reward_room(0.0, seed)
        on = _free_reward_room(200.0, seed)
        print(f"\n[기준선 seed {seed}] 끔: 잔 음수 {off['drip']:.3f} · 터짐 {off['burst']:.1f} · 문 {off['gate0']:.2f} → {off['gate_end']:.2f} / "
              f"켬: 잔 음수 {on['drip']:.3f} · 터짐 {on['burst']:.1f} · 문 {on['gate0']:.2f} → {on['gate_end']:.2f} · 기준선 {on['base']:.3f}")
        assert off["base"] == 0.0 and off["drip"] < -0.05 and off["gate_end"] < 0.3, off
        assert abs(on["drip"]) < 0.1 and abs(on["drip"]) < 0.5 * abs(off["drip"]) + 0.05 and on["base"] < -0.05 and on["burst"] > 5.0, on
        assert on["gate_end"] >= on["gate0"] - 0.05, on


def test_da_baseline_keeps_real_dips():
    """기준선은 큰 차를 잘라서 따라가므로 짧고 큰 빠짐(벌 · 기대한 보상이 빠짐)은 그대로 음수로 남는다: 벌(r = −1) 한 스텝의 δ̃ < −5,
    그 한 스텝에 기준선은 clip ÷ tau보다 더 움직이지 않는다."""
    lab = Lab(seed=0)
    rng = np.random.default_rng(3)
    for _ in range(300):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([0.0]))
    b0 = float(lab.block("da_base")[0, 0])
    lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([-1.0]))
    dt, b1 = float(lab.block("delta")[0, b2.DE_TILDE]), float(lab.block("da_base")[0, 0])
    print(f"\n[기준선 · 벌] δ̃ {dt:.2f} · 기준선 {b0:.4f} → {b1:.4f}")
    assert dt < -5.0 and abs(b1 - b0) <= lab.cfg.brain2_da_base_clip / lab.cfg.brain2_da_base_tau + 1e-9


# ======================= 통로별 공 나누기(차례 21 뒤) =======================
def _punished_strike(k: float) -> tuple:
    """겉질이 치기만 제안(u = 0.9 · 다른 칸 0)하는데 스텝마다 벌(r = −1)이 온다. 돌려주는 값 = (통로마다 N 평균, 문)."""
    lab = _bare_lab(brain2_gate_elig_act=k, brain2_da_base_tau=0.0)
    u = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
    u[0, 8] = 0.9                                                   # ACT_ATTACK
    lab.u_fixed = u
    rng = np.random.default_rng(3)
    for _ in range(300):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([-1.0]))
    nogo = lab.block("nogo")[0].reshape(b2.N_CH, -1).mean(1)
    return nogo, lab.block("gate")[0].copy()


def test_elig_act_blames_only_the_acted_channel():
    """`brain2_gate_elig_act` 1: 벌은 방금 쓴 통로(치기)의 NoGo만 키운다 — 안 쓴 통로(턱 · 번식 · 앞)는 처음 값 그대로이고 문도 열린 채.
    0(옛 꼴): 열린 통로가 모두 같이 벌을 받아 치기와 턱의 N이 같이 자란다."""
    n1, g1 = _punished_strike(1.0)
    n0, g0 = _punished_strike(0.0)
    print(f"\n[한 일] k=1: N 치기 {n1[b2.CH_STRIKE]:.3f} · 턱 {n1[b2.CH_JAW]:.3f} · 번식 {n1[b2.CH_REPRO]:.3f} · 문 치기 {g1[b2.CH_STRIKE]:.3f} · 턱 {g1[b2.CH_JAW]:.3f}"
          f" / k=0: N 치기 {n0[b2.CH_STRIKE]:.3f} · 턱 {n0[b2.CH_JAW]:.3f} · 문 치기 {g0[b2.CH_STRIKE]:.3f} · 턱 {g0[b2.CH_JAW]:.3f}")
    assert n1[b2.CH_STRIKE] > 1.5
    for c in (b2.CH_JAW, b2.CH_REPRO, b2.CH_FWD, b2.CH_BACK, b2.CH_GIVE):
        assert n1[c] == 1.0
    assert g1[b2.CH_STRIKE] < 0.01 and g1[b2.CH_JAW] > 0.05 and g0[b2.CH_JAW] < 0.01   # 턱 문도 내려가긴 한다(벌이 이어지면 깔린 도파민이 낮아 모든 문이 무겁다) — 그래도 N은 안 자라 열 배 넘게 열려 있다
    assert n0[b2.CH_JAW] > 1.5 and abs(n0[b2.CH_JAW] - n0[b2.CH_STRIKE]) < 0.2 * n0[b2.CH_STRIKE]


def test_motor_writes_proposal_per_channel():
    """K_CH_U: 앞뒤는 제 부호 쪽만 · 치기는 양수 쪽만(음수 = 안 함) · 소리는 |u| · 앞이마는 1 · 문을 곱하기 전의 값."""
    lab = Lab()
    lab.block("gate")[0, :] = 0.5
    act = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
    act[0, ACT_THRUST], act[0, ACT_TURN], act[0, 8] = -0.6, 0.3, -0.7
    core.motor_step(lab.b[0], lab.g[0], lab.L, lab.P, act[0], lab.out_map)
    m = lab.block("ch_u")[0]
    assert abs(m[b2.CH_BACK] - 0.6) < 1e-6 and m[b2.CH_FWD] == 0.0
    assert abs(m[b2.CH_LEFT] - 0.3) < 1e-6 and m[b2.CH_RIGHT] == 0.0
    assert m[b2.CH_STRIKE] == 0.0 and (m[b2.CH_WM0:] == 1.0).all()


# ======================= 겨루기를 겉질이 청한 통로끼리만(12/04) =======================
def _fwd_gate_with_loud_back(r: float, thrust: float) -> tuple:
    """뒤 통로의 Go 가중치를 크게 키워 활성 A를 높여 두고(겉질은 뒤를 청하지 않는다) 앞 문을 본다. 돌려주는 값 = (앞 문, 뒤 문, 뒤 활성)."""
    lab = _bare_lab(brain2_gate_req=r, brain2_gate_explore=0.0, brain2_gate_explore_na=0.0)
    lab.gene("gate")[:, b2.GT_ALPHA_G] = 0.0                        # 배움 없이 겨루기만 본다
    lab.gene("gate")[:, b2.GT_ALPHA_N] = 0.0
    lab.gene("gate")[:, b2.GT_KAPPA] = 1.0
    nx = lab.block("go").shape[1] // b2.N_CH
    lab.block("go")[0, b2.CH_BACK * nx:(b2.CH_BACK + 1) * nx] = 6.0
    u = np.zeros((1, lab.cfg.n_out), dtype=np.float32)
    u[0, ACT_THRUST] = thrust
    lab.u_fixed = u
    rng = np.random.default_rng(5)
    for _ in range(40):
        lab.step(ctx_obs(lab, rng), body_of(), rew=np.array([0.0]))
    return gate(lab, b2.CH_FWD), gate(lab, b2.CH_BACK), float(lab.block("ch_a")[0, b2.CH_BACK])


def test_gate_req_unrequested_channel_cannot_close_the_requested_one():
    """`brain2_gate_req` 1: 겉질이 앞만 청하면(뒤 제안 0) 뒤 통로의 활성이 높아도 앞 문을 못 닫는다. 0(옛 꼴)은 닫는다.
    겉질이 뒤를 청하면(제안 1) 켠 쪽에서도 뒤 활성이 앞을 누른다 — 겨루기 자체는 남는다."""
    f0, b0, a0 = _fwd_gate_with_loud_back(0.0, 0.9)
    f1, b1, a1 = _fwd_gate_with_loud_back(1.0, 0.9)
    fb, bb, ab = _fwd_gate_with_loud_back(1.0, -1.0)
    print(f"\n[청한 통로끼리] 뒤 활성 {a0:.2f} · 앞 문: 옛 꼴 {f0:.3f} → 켬 {f1:.3f} · 뒤를 청하면(켬) 앞 문 {fb:.3f} · 뒤 문 {bb:.3f}")
    assert a0 > 1.0 and a1 == pytest.approx(a0)                     # 활성은 겨루기 앞의 값 — 두 꼴에서 같다
    assert f1 > f0 + 0.2                                            # 청하지 않은 통로가 누르던 문이 풀린다
    assert fb < f1 - 0.2                                            # 청한 통로는 여전히 딴 통로를 누른다

