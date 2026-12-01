"""quellwatch(늘 치는 소수의 치기만 막으면 남은 개체들끼리의 다툼이 느는가) 시험: base는 세계를 안 바꿈 · top K=1은 모두 한 번만 침 · 막는 감싸개는 출력 원본을 되돌림 ·
대조 고르기 · ctrl은 일정대로 고르고 그 뒤 침이 없음 · K 표 · 요약 산수.

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_quellwatch.py
"""
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from kkumteul import stages as st  # noqa: E402
from kkumteul.config import ACT_ATTACK  # noqa: E402
from kkumteul.world import World  # noqa: E402
from test_stages import small  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
_spec = importlib.util.spec_from_file_location("quellwatch", ROOT / "scripts" / "quellwatch.py")
qw = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(qw)

N = 80


def mk():
    cfg = small("stage4", "conflict", world_w=96.0, world_h=96.0, max_agents=300, init_agents=150, seed=4)
    w = World(cfg)
    w.s.bout[:, ACT_ATTACK] = 1.0
    return w


# ---------------------------------------------------------------- ① base: 세계를 안 바꿈
def test_base_arm_leaves_world_unchanged_and_replay_matches():
    a, b = mk(), mk()
    a.run(N)
    res = qw.watch(b, N, "base", cmax=10)
    assert b.state_hash() == a.state_hash()
    assert hasattr(st.attack, "py_func")                              # 감싼 공격 단계를 되돌려 놓았다
    assert res["replay"]["bad_steps"] == 0 and res["hits"]["sp"] > 100 and res["n_blocked"] == 0
    assert res["blocked"]["all"]["alive_steps"] == 0
    tx = qw.table(res)
    assert "[검증]" in tx and "[K 표]" in tx and len(tx.splitlines()) <= 40
    assert json.loads(json.dumps(res, ensure_ascii=False))["steps"] == N


# ---------------------------------------------------------------- ② top K=1: 누구도 두 번 안 침
@pytest.fixture(scope="module")
def top1():
    return qw.watch(mk(), N, "top", k=1, cmax=10)


def test_top_arm_k1_blocks_everyone_after_first_hit(top1):
    res = top1
    h = res["final_hist"]
    assert res["replay"]["bad_steps"] == 0
    assert sum(h[2:]) == 0 and h[1] > 5                               # 어느 개체도 끝 cnt > 1이 아니다
    assert len(res["schedule"]) == h[1] == res["n_blocked"]
    assert np.asarray(res["acc"]["hits"])[:, 1:].sum() == 0           # c ≥ 1 칸에는 침이 없다
    assert all(c == 1 for _, c in res["blocked_cnt"])
    assert res["blocked"]["all"]["hits_on_blocked"] >= 0 and res["blocked"]["all"]["alive_steps"] > 0
    assert all(e["t"] > 0 and "age" in e for e in res["schedule"])
    assert "[팔] 막은 개체" in qw.table(res)


# ---------------------------------------------------------------- ③ 막는 감싸개: 눌렀다가 되돌림
def test_block_wrapper_zeroes_blocked_attack_only_during_stage_and_restores():
    w = mk()
    w.run(5)
    s = w.s
    ids = s.ids[s.alive]
    victim = [int(ids[0]), int(ids[1])]
    seen = []
    orig = st.attack

    def spy(step, s_, fs, isp):                                       # 엔진 공격 단계 자리에서 본 막힌 개체의 출력
        seen.append(s_.act[:, ACT_ATTACK].copy())
        orig(step, s_, fs, isp)

    st.attack = spy
    box, state = [], {"blk_arr": np.array(victim, dtype=np.int64), "last": None}
    try:
        o = qw._install_block(st, box, state)
        s.act[:, ACT_ATTACK] = 1.0
        before = s.act[:, ACT_ATTACK].copy()
        st.attack(int(w.step_no), s, w.fs, w.isp)
    finally:
        st.attack = orig
    st.attack = o
    m = np.isin(s.ids, victim) & s.alive
    assert m.sum() == 2 and np.all(seen[0][m] == 0.0) and np.all(seen[0][~m & s.alive] == 1.0)
    assert np.array_equal(s.act[:, ACT_ATTACK], before)               # 나온 뒤 원본으로 돌아와 있다
    act0, mask = state["last"]
    assert np.array_equal(act0, before) and np.array_equal(mask, m)
    assert box and np.all(box[0]["act"][m] == 0.0)                    # 스냅샷은 눌린 값을 본다(다시 셈이 맞는 까닭)
    st.attack = orig


# ---------------------------------------------------------------- ④ 대조 고르기
def test_pick_control_nearest_age_ties_smallest_id_none_when_empty():
    ids = np.array([10, 11, 12, 13, 14])
    ages = np.array([100, 90, 110, 95, 200])
    ok = np.array([True, True, True, True, False])
    assert qw.pick_control(ids, ages, ok, 100) == 10                    # 나이 100 정확히
    assert qw.pick_control(ids, ages, ok, 105) == 10                    # 100(차 5) · 110(차 5) 동률 → 작은 id 10
    assert qw.pick_control(ids, ages, ok, 93) == 13                     # 95(차 2)
    assert qw.pick_control(ids, ages, ok, 199) == 12                    # 14는 못 고름
    assert qw.pick_control(ids, ages, np.zeros(5, dtype=bool), 100) is None


# ---------------------------------------------------------------- ⑤ ctrl: 일정대로 · 그 뒤 침 없음
def test_ctrl_arm_follows_schedule_and_picked_never_hit(top1):
    sched = top1["schedule"]
    res = qw.watch(mk(), N, "ctrl", k=1, sched=sched, cmax=10)
    assert res["replay"]["bad_steps"] == 0
    assert len(res["picked"]) + res["skipped"] == len(sched) and len(res["picked"]) > 0
    assert res["n_blocked"] == len(res["picked"])
    assert all(c == 0 for _, c in res["blocked_cnt"])                   # 고른 개체는 읽는 동안 한 번도 안 쳤다
    assert all(p["t"] >= 1 for p in res["picked"]) and len({p["id"] for p in res["picked"]}) == len(res["picked"])
    assert "[팔] 고른 대조" in qw.table(res)


def test_top_and_ctrl_reject_impulse_world():
    w = mk()
    w.set_config(w.cfg.with_overrides(["norm_impulse=0.2"]))
    with pytest.raises(ValueError):
        qw.watch(w, 3, "top", k=1)
    with pytest.raises(ValueError):
        qw.watch(w, 3, "ctrl", sched=[])
    with pytest.raises(ValueError):
        qw.watch(mk(), 3, "top")                                        # k 없음


# ---------------------------------------------------------------- ⑥ K 표 · 요약 산수
def test_k_table_and_suggest():
    rows = qw.k_table([0, 0, 1, 2, 5, 12], kmax=5)                      # 침 합 20
    assert [r["n_ge"] for r in rows] == [4, 3, 2, 2, 2]
    assert rows[0]["share_ge"] == pytest.approx(1.0) and rows[1]["share_ge"] == pytest.approx(19 / 20)
    assert rows[4]["share_ge"] == pytest.approx(17 / 20)
    assert rows[0]["share_over"] == pytest.approx((0 + 1 + 4 + 11) / 20) and rows[4]["share_over"] == pytest.approx(7 / 20)
    assert qw.k_suggest(rows) == 3                                      # 몫 1.0 · 0.95 · 0.85(K=3 · 4 · 5 동률) — 0.5에 가장 가까운 것 중 작은 K
    rows = qw.k_table([1] * 5 + [6, 6], kmax=6)                         # 합 17: ≥1 → 1.0 · ≥2~6 → 12/17=0.706
    assert qw.k_suggest(rows) == 2                                      # 동률(0.706)이면 작은 K
    assert qw.k_suggest(qw.k_table([0, 0], 3)) is None


def test_summarize_arithmetic_by_half_and_k():
    z = lambda: np.zeros((2, 4))                                        # cmax = 3
    acc = {k_: z() for k_ in qw.ARR}
    acc["alive_steps"][0] = [1000, 500, 200, 100]
    acc["alive_steps"][1] = [2000, 0, 0, 100]
    acc["hits"][0] = [10, 5, 3, 0]
    acc["hits"][1] = [20, 0, 0, 9]
    acc["touch_lines"][0] = [100, 50, 30, 10]
    acc["touch_lines"][1] = [200, 0, 0, 40]
    acc["loss"][0] = [1.0, 2.0, 3.0, 99.0]
    acc["near_bush"][0] = [500, 100, 0, 0]
    acc["awake_rows"][0] = [800, 400, 100, 0]
    acc["cmd_rows"][0] = [80, 40, 10, 0]
    acc["eaten"][1] = [4.0, 0, 0, 50.0]
    s = qw.summarize(acc, 2)                                            # c < 2 = 칸 0 · 1
    f, b, a = s["front"], s["back"], s["all"]
    assert f["alive_steps"] == 1500 and f["hits"] == 15 and f["hit_per_touch"] == pytest.approx(15 / 150)
    assert f["hits_per_1k"] == pytest.approx(10.0) and f["starters"] == 10 and f["starters_per_1k"] == pytest.approx(10.0)
    assert f["loss_per_1k"] == pytest.approx(3000 / 1500 / 1.0 * 1.0) and f["bush_share"] == pytest.approx(600 / 1500)
    assert f["cmd_share"] == pytest.approx(120 / 1200)
    assert b["alive_steps"] == 2000 and b["hits"] == 20 and b["hit_per_touch"] == pytest.approx(0.1) and b["eaten_per_1k"] == pytest.approx(2.0)
    assert a["alive_steps"] == 3500 and a["hits"] == 35 and a["starters_per_1k"] == pytest.approx(30 / 3000 * 1000)
    assert qw.summarize(acc, 3)["front"]["alive_steps"] == 1700
    assert s["back"]["cmd_share"] is None                               # 분모 0
    with pytest.raises(ValueError):
        qw.summarize(acc, 4)                                            # K는 cmax 이하
