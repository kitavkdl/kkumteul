"""피함의 값(flee) 시험 — 손 규칙의 방향 · 추력 · 시작 · 유지 · 연장, 무리 물려받기, 헛 피함 제비, W · H · D · M 셈과 낱말 순서는
손으로 만든 작은 상태로, 끝에 작은 진짜 세계로 "끝까지 돌아 json이 나오고 장부가 맞는다 · 같은 씨앗은 같은 결과"를 본다.

    python3 -m pytest -q tests/test_flee.py
"""
import io
import json
import math
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import flee as fl  # noqa: E402
import respond as rp  # noqa: E402
from kkumteul.config import ACT_THRUST, ACT_TURN  # noqa: E402

TOUCH = 2 * 8 + 4
SENT = 0.123                                              # 손이 안 건드린 칸을 알아보는 표식


# ---------------------------------------------------------------- 손으로 만든 상태
def _state(pos, heading=None, n_slots=None, grp=None, asleep=()):
    """pos = [(x, y)] — 개체 하나가 칸 하나. 모두 깨어 있고 회전 · 추력 칸은 표식 값."""
    n = len(pos) if n_slots is None else n_slots
    s = SimpleNamespace(alive=np.zeros(n, bool), ids=np.arange(100, 100 + n, dtype=np.int64), asleep=np.zeros(n, np.float32),
                        obs=np.zeros((n, 72), np.float32), act=np.full((n, 10), SENT, np.float32), heading=np.zeros(n, np.float32),
                        x=np.zeros(n, np.float32), y=np.zeros(n, np.float32), energy=np.full(n, 5.0), parent=np.full(n, -1, np.int64),
                        age=np.full(n, 10, np.int32), ate=np.zeros(n, np.float32))
    for i, (x, y) in enumerate(pos):
        s.alive[i], s.x[i], s.y[i] = True, x, y
    if heading is not None:
        s.heading[:len(heading)] = heading
    for i in asleep:
        s.asleep[i] = 1.0
    cfg = SimpleNamespace(world_w=512.0, world_h=512.0, max_turn=0.3, vision_sectors=8, norm_impulse_len=5, agent_radius=1.0)
    world = SimpleNamespace(s=s, cfg=cfg, step_no=0)
    groups = fl.Groups(n)
    groups.on = True
    groups.slot_id[:] = np.where(s.alive, s.ids, -1)
    groups.slot_grp[:] = np.where(s.alive, fl.G_FLEE if grp is None else np.resize(np.asarray(grp), n), -1)
    hand = fl.FleeHand(world, groups, np.random.default_rng(1), seg=1000, n_seg=1)
    hand.edge0 = 0
    return s, world, groups, hand


def _hit_apply(s, hand, who=0, hitter=1):
    """개체 who가 바로 앞 스텝에 hitter에게 맞았다 — 그 스텝의 손 규칙을 걸고 who의 (회전, 추력) 출력을 돌려준다."""
    s.obs[who, TOUCH] = 2.0
    hand.hitters = {int(s.ids[who]): int(s.ids[hitter])}
    hand.apply(s)
    return float(s.act[who, ACT_TURN]), float(s.act[who, ACT_THRUST])


# ㉠ 피하는 방향 · 추력 부호 ------------------------------------------------------------
@pytest.mark.parametrize("hitter, heading, turn, thrust", [
    ((90.0, 100.0), 0.0, 0.0, 1.0),                       # 친 개체가 뒤(서쪽) → 동쪽으로 간다: 앞이 그 방향 → 추력 +1
    ((110.0, 100.0), 0.0, 0.0, -1.0),                     # 친 개체가 앞(동쪽) → 등을 서쪽으로 돌릴 필요 없이 후진: 추력 −1
    ((95.0, 90.0), 0.0, 1.0, 1.0),                        # 멀어지는 방향 63도: 앞 90도 안 → +1, 한 스텝에 못 도는 각은 +1로 잘림
    ((105.0, 90.0), 0.0, -1.0, -1.0),                     # 멀어지는 방향 116도: 90도 밖 → −1, 등을 그쪽으로(음의 회전)
    ((90.0, 99.5), 0.0, math.atan2(0.5, 10.0) / 0.3, 1.0),   # 작은 각은 각 ÷ max_turn
])
def test_flee_direction_and_thrust_sign(hitter, heading, turn, thrust):
    s, _, _, hand = _state([(100.0, 100.0), hitter, (400.0, 400.0)], heading=[heading])
    t, f = _hit_apply(s, hand)
    assert abs(t - turn) < 1e-5 and f == thrust
    assert s.act[1, ACT_TURN] == np.float32(SENT) and s.act[2, ACT_THRUST] == np.float32(SENT)    # 남의 칸은 그대로


def test_flee_direction_crosses_the_torus_edge():
    s, _, _, hand = _state([(2.0, 100.0), (510.0, 100.0), (300.0, 300.0)])        # 친 개체는 이음매 건너 4 서쪽 → 동쪽으로 간다
    assert _hit_apply(s, hand) == (0.0, 1.0)
    s, _, _, hand = _state([(510.0, 100.0), (2.0, 100.0), (300.0, 300.0)])        # 친 개체가 이음매 건너 4 동쪽 → 서쪽(후진)
    assert _hit_apply(s, hand) == (0.0, -1.0)
    s, _, _, hand = _state([(510.0, 100.0), (2.0, 100.0), (300.0, 300.0)], heading=[math.pi])   # 몸이 서쪽을 보면 앞으로 간다
    t, f = _hit_apply(s, hand)
    assert abs(t) < 1e-5 and f == 1.0


def test_flee_falls_back_to_the_nearest_neighbour_when_the_hitter_is_gone_or_unknown():
    s, _, _, hand = _state([(100.0, 100.0), (200.0, 100.0), (90.0, 100.0), (400.0, 400.0)])
    s.obs[0, TOUCH] = 2.0
    hand.hitters = {int(s.ids[0]): 999}                   # 친 개체가 이미 죽었다 → 가장 가까운 이웃(2번, 서쪽 10)에게서 멀어진다
    hand.apply(s)
    assert (float(s.act[0, ACT_TURN]), float(s.act[0, ACT_THRUST])) == (0.0, 1.0)
    s, _, _, hand = _state([(100.0, 100.0), (110.0, 100.0), (400.0, 400.0)])
    s.obs[0, TOUCH] = 2.0
    hand.hitters = {}                                     # 친 짝을 못 되짚었다
    hand.apply(s)
    assert (float(s.act[0, ACT_TURN]), float(s.act[0, ACT_THRUST])) == (0.0, -1.0)
    s, _, _, hand = _state([(100.0, 100.0)])              # 이웃이 하나도 없으면 앞으로
    s.obs[0, TOUCH] = 2.0
    hand.apply(s)
    assert (float(s.act[0, ACT_TURN]), float(s.act[0, ACT_THRUST])) == (0.0, 1.0)


def test_nearest_other_is_toroidal_and_skips_itself():
    x, y = np.array([1.0, 510.0, 100.0]), np.array([1.0, 1.0, 1.0])
    j, d = fl.nearest_other(x, y, [0, 1, 2], 512.0, 512.0)
    assert j.tolist() == [1, 0, 0] and np.allclose(d[:2], 3.0) and abs(d[2] - 99.0) < 1e-9
    assert fl.nearest_other(x[:1], y[:1], [0], 512.0, 512.0)[0].tolist() == [-1]


# ㉡ 시작 · 유지 · 연장 · 자는 개체 ------------------------------------------------------
def test_flee_starts_only_after_a_hit_lasts_five_steps_extends_and_skips_sleepers():
    s, world, groups, hand = _state([(100.0, 100.0), (90.0, 100.0), (150.0, 150.0), (300.0, 300.0)], asleep=(2,),
                                    grp=[fl.G_FLEE, fl.G_NORM, fl.G_FLEE, fl.G_NORM])
    hits = {2: (0, 2), 4: (0,)}                           # 2스텝에 0 · 2번이 맞았다(2번은 자는 중) · 4스텝에 0번이 다시 맞았다
    acted = []
    for t in range(14):
        world.step_no = t
        s.act[:, ACT_TURN] = SENT
        s.act[:, ACT_THRUST] = SENT
        s.obs[:, TOUCH] = 0.0
        for who in hits.get(t, ()):
            s.obs[who, TOUCH] = 2.0
        hand.hitters = {int(s.ids[0]): int(s.ids[1]), int(s.ids[2]): int(s.ids[3])}
        hand.apply(s)
        acted.append([bool(s.act[i, ACT_THRUST] != np.float32(SENT)) for i in range(4)])
    assert [t for t, a in enumerate(acted) if a[0]] == list(range(2, 9))      # 2스텝에 시작 · 4스텝에 다시 맞아 4 ~ 8로 연장
    assert not any(a[1] or a[2] or a[3] for a in acted)                       # 보통 · 자는 개체 · 안 맞은 개체는 손이 안 걸린다
    assert hand.trig == [(int(s.ids[0]), 2), (int(s.ids[0]), 4)]              # 걸린 스텝 장부(맞은 다음 스텝)
    assert hand.onset[0, fl.G_FLEE] == 1                                      # 연장은 시작으로 안 센다
    s.obs[:, TOUCH] = 0.0                                 # 맞지 않으면 한 번도 안 건다
    s.act[:, ACT_THRUST] = SENT
    world.step_no = 20
    hand.apply(s)
    assert s.act[0, ACT_THRUST] == np.float32(SENT)


def test_flee_length_follows_the_impulse_length():
    s, world, groups, hand = _state([(100.0, 100.0), (90.0, 100.0), (300.0, 300.0)])
    assert hand.length == 5
    assert hand.hitter.shape == s.alive.shape


def test_timer_is_cleared_when_a_slot_changes_owner():
    s, world, groups, hand = _state([(100.0, 100.0), (90.0, 100.0), (300.0, 300.0)])
    _hit_apply(s, hand)
    assert hand.timer[0] == 4
    s.ids[0] = 777                                        # 칸이 다른 개체로 다시 쓰였다
    groups.sync(s)
    s.obs[:, TOUCH] = 0.0
    s.act[:, ACT_THRUST] = SENT
    world.step_no = 1
    hand.apply(s)
    assert hand.timer[0] == 0 and s.act[0, ACT_THRUST] == np.float32(SENT)


# ㉢ 무리 물려받기 · 칸 재사용 -----------------------------------------------------------
def _pop(n_alive=100, n_slots=120):
    s = SimpleNamespace(alive=np.zeros(n_slots, bool), ids=np.arange(1000, 1000 + n_slots, dtype=np.int64),
                        parent=np.full(n_slots, -1, np.int64), tag=np.zeros(n_slots, np.int64))
    s.alive[:n_alive] = True
    return s


def test_groups_draw_the_shares_and_do_not_touch_the_tag():
    s = _pop()
    g = fl.Groups(len(s.alive))
    assert g.group_of(1000) == -1 and not g.on          # 예열 동안은 무리가 없다
    cnt = g.draw(np.random.default_rng(9), s, (0.2, 0.2))
    assert cnt.tolist() == [60, 20, 20] and g.on and len(g.of_id) == 100 and (s.tag == 0).all()
    assert g.count(s).tolist() == [60, 20, 20]
    again = fl.Groups(len(s.alive))
    again.draw(np.random.default_rng(9), s, (0.2, 0.2))
    assert again.of_id == g.of_id                         # 같은 씨앗 = 같은 뽑기
    other = fl.Groups(len(s.alive))
    other.draw(np.random.default_rng(10), s, (0.2, 0.2))
    assert other.of_id != g.of_id


def test_children_inherit_the_parents_group_and_reused_slots_are_told_apart():
    s = _pop()
    g = fl.Groups(len(s.alive))
    g.draw(np.random.default_rng(9), s, (0.2, 0.2))
    flee_slot = int(np.flatnonzero(g.slot_grp[:100] == fl.G_FLEE)[0])
    fake_slot = int(np.flatnonzero(g.slot_grp[:100] == fl.G_FAKE)[0])
    old5, old7 = int(g.slot_grp[5]), int(g.slot_grp[7])
    s.alive[5] = False                                    # 5번 칸의 개체가 죽고
    s.alive[100], s.ids[100], s.parent[100] = True, 5000, s.ids[flee_slot]       # 빈 칸 100에 피하는 쪽의 자식이 난다
    s.ids[7], s.parent[7] = 6000, s.ids[fake_slot]        # 7번 칸은 죽음과 출생이 같은 스텝에 일어나 주인만 바뀐다
    born, gone = g.sync(s)
    assert sorted(born.tolist()) == [7, 100] and sorted(gone.tolist()) == sorted([old5, old7])
    assert g.group_of(5000) == fl.G_FLEE and g.group_of(6000) == fl.G_FAKE
    assert g.slot_grp[100] == fl.G_FLEE and g.slot_grp[7] == fl.G_FAKE and g.slot_grp[5] == -1 and g.slot_id[5] == -1
    s.alive[5], s.ids[5], s.parent[5] = True, 7000, -1    # 죽은 칸이 부모를 모르는 개체(되살림)로 다시 쓰인다 → 보통
    s.alive[101], s.ids[101], s.parent[101] = True, 8000, 5000     # 손자는 엄마(방금 난 개체)의 무리
    g.sync(s)
    assert g.group_of(7000) == fl.G_NORM and g.group_of(8000) == fl.G_FLEE
    assert g.count(s).sum() == int(s.alive.sum())
    born, gone = g.sync(s)                                # 바뀐 것이 없으면 아무것도 안 낸다
    assert len(born) == 0 and len(gone) == 0


def test_tap_edges_draw_groups_count_heads_and_cut_leftover_flees():
    s, world, groups, hand = _state([(float(i), 5.0) for i in range(100)], n_slots=120)
    groups.on = False
    groups.slot_id[:], groups.slot_grp[:] = -1, -1
    tap = fl.FleeTap(world, groups, hand, np.random.default_rng(2), (0.2, 0.2), burn=0, seg=1000, n_seg=2)
    hand.timer[:] = 3                                     # 예열에서 남은 가짜 시계 — 첫 토막의 첫 스텝에 몸짓이 새면 안 된다
    tap.edge(500, s.ids[s.alive])
    assert groups.on and tap.edge0 == hand.edge0 == 500 and (hand.timer == 0).all()
    assert tap.tally["pop0"][0].tolist() == [60, 20, 20]
    s.alive[:10] = False                                  # 토막 동안 열 마리가 죽었다고 치고 다음 토막 처음
    groups.sync(s)
    hand.timer[:] = 2
    tap.edge(1500, s.ids[s.alive])
    assert tap.tally["pop1"][0].sum() == 90 and tap.tally["pop0"][1].sum() == 90 and (hand.timer == 0).all()
    tap.edge(2500, s.ids[s.alive])                        # 끝 edge: 머릿수만 적고 새로 안 뽑는다
    assert tap.tally["pop1"][1].sum() == 90 and len(tap.edges) == 3


def test_groups_do_nothing_before_the_first_segment():
    s = _pop()
    g = fl.Groups(len(s.alive))
    g.sync(s)
    s.alive[100], s.ids[100], s.parent[100] = True, 5000, 1000
    g.sync(s)
    assert g.group_of(5000) == -1 and g.slot_grp[100] == -1 and g.slot_id[100] == 5000


# ㉣ 헛 피함 제비의 확률 맞춤 · 보통 무리의 표시 ---------------------------------------------
def test_fake_draw_rate_matches_the_flee_start_rate_and_normal_only_marks():
    n = 3000
    rng = np.random.default_rng(4)
    pos = list(zip(rng.uniform(0, 512, n), rng.uniform(0, 512, n)))
    grp = np.repeat([fl.G_NORM, fl.G_FLEE, fl.G_FAKE], n // 3)
    s, world, groups, hand = _state(pos, grp=grp)
    hand.n_seg = 1
    p_hit = 0.01
    norm_touched = 0
    for t in range(500):
        world.step_no = t
        s.act[:, ACT_TURN] = SENT
        s.act[:, ACT_THRUST] = SENT
        s.obs[:, TOUCH] = (rng.random(n) < p_hit) * 2.0                # 모든 무리에 같은 몫이 맞는다(제비뽑기)
        hand.hitters = {}
        hand.apply(s)
        norm_touched += int((s.act[grp == fl.G_NORM][:, ACT_THRUST] != np.float32(SENT)).sum())
        hand.new_fake = []
    on, aw = hand.onset[0], hand.awake[0]
    assert aw[fl.G_FLEE] == aw[fl.G_FAKE] == aw[fl.G_NORM] == 500 * (n // 3)
    flee, fake, mark = (on[g] / aw[g] for g in (fl.G_FLEE, fl.G_FAKE, fl.G_NORM))
    assert 0.8 <= fake / flee <= 1.25 and 0.8 <= mark / flee <= 1.25     # 헛 피함 시작률 ÷ 피함 시작률
    assert norm_touched == 0                              # 보통은 제비를 표시만 한다 — 몸짓 없음
    assert hand.fired[fl.G_FAKE] > 0 and hand.fired[fl.G_FLEE] > 0 and hand.fired[fl.G_NORM] == 0
    assert 0.5 * p_hit < flee < p_hit                     # 맞은 몫 p가 5스텝 연장을 빼고 시작으로 센 값(1 − 연장)쯤


def test_q_uses_the_burn_in_rate_until_the_flee_group_has_a_start():
    s, world, groups, hand = _state([(100.0, 100.0), (90.0, 100.0), (300.0, 300.0)])
    groups.on = False                                     # 예열: 무리 없이 같은 시작 정의로 센다
    assert hand.q() == 0.0
    for t in range(20):
        world.step_no = t
        s.obs[:, TOUCH] = 0.0
        if t in (3, 4, 12):                               # 3 · 4는 5스텝 안의 연장 → 시작은 3 · 12 둘
            s.obs[0, TOUCH] = 2.0
        hand.apply(s)
    assert hand.burn_starts == 2 and hand.burn_awake == 3 * 20 and abs(hand.q() - 2 / 60) < 1e-12
    assert hand.onset.sum() == 0 and (s.act == np.float32(SENT)).all()    # 예열에는 몸짓이 없다
    groups.on = True
    hand.tot_on[fl.G_FLEE], hand.tot_aw[fl.G_FLEE] = 3, 1000
    assert abs(hand.q() - 0.003) < 1e-12                  # 피하는 쪽의 시작이 하나라도 있으면 그 비


def test_fake_events_follow_the_window_and_mark_the_normal_group():
    s, world, groups, hand = _state([(100.0, 100.0), (90.0, 100.0), (300.0, 300.0)], grp=[fl.G_FAKE, fl.G_NORM, fl.G_NORM])
    hand.tot_on[fl.G_FLEE], hand.tot_aw[fl.G_FLEE] = 1, 1                      # q = 1 — 매 스텝 제비가 뽑힌다
    world.step_no = 0
    hand.apply(s)
    ev = hand.new_fake
    assert [(e[0], e[3]) for e in ev] == [(100, fl.G_FAKE), (101, fl.G_NORM), (102, fl.G_NORM)]
    assert s.act[0, ACT_THRUST] != np.float32(SENT) and s.act[1, ACT_THRUST] == np.float32(SENT)
    world.step_no = 1
    s.act[:] = SENT
    hand.new_fake = []
    hand.apply(s)
    assert hand.new_fake == []                            # 피하는 중(5스텝)에는 새 제비를 안 뽑는다 — 시작만 센다
    assert s.act[0, ACT_THRUST] != np.float32(SENT)       # 방향: 16 안의 이웃(1번, 서쪽)에게서 멀어짐 → 동쪽(앞) 추력 +1
    assert s.act[0, ACT_THRUST] == 1.0 and s.act[0, ACT_TURN] == 0.0
    s.x[0] = 200.0                                        # 가장 가까운 이웃이 16 밖이면 앞으로(회전 0 · 추력 +1)
    s.heading[0] = 1.0
    world.step_no = 2
    hand.apply(s)
    assert s.act[0, ACT_TURN] == 0.0 and s.act[0, ACT_THRUST] == 1.0


def test_fake_window_counts_meals_death_and_the_end_state():
    """FleeTap의 헛 일화 장부: 피함이 시작된 스텝이 늦음 1 · 100스텝째에 닫는다. 끼니 · 죽음 · 에너지 · 옮긴 거리."""
    s, world, groups, hand = _state([(100.0, 100.0), (300.0, 300.0), (200.0, 200.0)], grp=[fl.G_FAKE, fl.G_NORM, fl.G_NORM])
    tap = object.__new__(fl.FleeTap)
    tap.span, tap.w, tap.h = 100, 512.0, 512.0
    tap.fk_open, tap.fake_rows = fl.deque(), []
    tap.fk_open.append([100, 0, 10, fl.G_FAKE, 2, 5.0, 10.0, 100.0, 100.0])
    tap.fk_open.append([102, 2, 10, fl.G_NORM, 2, 5.0, 10.0, 200.0, 200.0])
    for t in range(10, 110):
        s.ate[0] = 1.0 if t in (10, 40) else 0.0
        s.x[0] = 100.0 + (t - 10) * 0.1
        if t == 50:
            s.alive[2] = False                            # 102가 50스텝에 죽는다
        tap._fake_update(t, s)
    assert len(tap.fk_open) == 0
    rows = {int(r[2]): r for r in tap.fake_rows}
    r = dict(zip(fl.FAKE_COLS, rows[100]))
    assert (r["blk"], r["t0"], r["grp"], r["meals"], r["first"], r["dead"]) == (2, 10, fl.G_FAKE, 2, 1, -1)      # 시작 스텝의 끼니 = 늦음 1
    assert abs(r["moved"] - 9.9) < 1e-5 and r["e_end"] == 5.0
    r = dict(zip(fl.FAKE_COLS, rows[102]))
    assert r["dead"] == 41 and r["meals"] == 0 and math.isnan(r["e_end"]) and math.isnan(r["moved"])


# ㉤ W · H · D · M 셈과 낱말 순서 -----------------------------------------------------------
NSEG = 6
_flat = [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
_neg = [-1.0, -1.1, -0.9, -1.05, -0.95, -1.0]            # 평균 −1 · sd 0.07 → 가름 · 음
_pos = [1.0, 1.1, 0.9, 1.05, 0.95, 1.0]
_noise = [0.02, -0.02, 0.01, -0.01, 0.0, 0.0]            # 평균 0 → 못 가름


def _synth(h=_flat, w=_flat, d=_flat, m=_flat, n=200, extra=False):
    """토막 여섯 · 무리 셋의 합성 원자료. h = 피하는 쪽의 친 스텝 수 − 보통 · w = W · d = v 죽음 일화 수의 차(÷ n) · m = 헛 피함의 끼니 수 − 표시."""
    cols = {c: i for i, c in enumerate(rp.COLS)}
    rows, trig = [], []
    for c in range(NSEG):
        for g in range(3):
            for k in range(n):
                r = np.zeros(len(rp.COLS))
                r[cols["blk"]], r[cols["t0"]], r[cols["kind"]], r[cols["ekind"]] = c, 1000 + c * 100 + k % 90, rp.K_IMP, rp.K_IMP
                r[cols["v"]], r[cols["o"]], r[cols["grp"]] = 10 * c + g, 99, g
                r[cols["dead_v"]], r[cols["dead_o"]], r[cols["ret_b"]], r[cols["d_end"]] = -1, -1, -1, 1.0
                r[cols["fwd_n"]] = 2.5 + (h[c] if g == fl.G_FLEE else 0.0)
                r[cols["amt0"]], r[cols["fwd_amt"]] = 1.0, r[cols["fwd_n"]]                 # 충동의 침은 출력 1
                r[cols["kin"]], r[cols["age_v"]], r[cols["age_o"]] = k % 3 == 0, 100 + k, 50
                k_dead = 40 + (int(round(d[c] * n)) if g == fl.G_FLEE else 0)
                if k < k_dead:
                    r[cols["dead_v"]] = 7
                rows.append(r)
                if g == fl.G_FLEE:
                    trig.append((int(r[cols["v"]]), int(r[cols["t0"]]) + 1))
    tab = np.array(rows)
    fk = []
    for c in range(NSEG):
        for g in (fl.G_NORM, fl.G_FAKE):
            for k in range(n):
                fk.append([c, 1000 + c * 100 + k, k, g, 5.0, 10.0, 3.0 + (m[c] if g == fl.G_FAKE else 0.0), 4.0, -1.0, 5.0, 20.0])
    p0 = np.full((NSEG, 3), 100000)
    p1 = np.full((NSEG, 3), 100000)
    p1[:, fl.G_FLEE] = np.round(100000.5 * np.exp(np.array(w)) - 0.5)
    z = {"table": tab, "extra": np.tile([5.0, 10.0, 12.0], (len(tab), 1)), "fake": np.array(fk), "trig": np.array(trig, dtype=np.int64),
         "tally_astep": np.full((NSEG, 3), 100000), "tally_awake": np.full((NSEG, 3), 90000), "tally_meals": np.full((NSEG, 3), 800),
         "tally_births": np.full((NSEG, 3), 90), "tally_deaths": np.full((NSEG, 3), 90), "tally_onset": np.full((NSEG, 3), 90),
         "tally_pop0": p0, "tally_pop1": p1}
    meta = {"n_seg": NSEG, "seg": 100, "edge0": 1000, "dmg": 0.2, "near": 16.0, "segments_done": NSEG, "ledger_rel": 1e-9,
            "burn_starts": 10, "burn_awake": 1000, "hit_match": 0.99}
    return z, meta


def _words(**kw):
    z, meta = _synth(**kw)
    d = fl.analyze_arrays(z, meta)
    return d["words"]["word"], d


def test_w_h_d_m_values_from_synthetic_rows():
    word, d = _words(h=_neg, w=_pos, d=[-0.1, -0.12, -0.08, -0.1, -0.11, -0.09], m=[-1.0, -1.1, -0.9, -1.0, -1.0, -1.0])
    assert abs(d["meas"]["hits"]["d"]["mean"] - (-1.0)) < 0.05 and d["meas"]["hits"]["d"]["split"]
    assert abs(d["meas"]["hits"]["g"]["보통"]["mean"] - 3.5) < 1e-9
    assert abs(d["meas"]["lost"]["g"]["보통"]["mean"] - 0.2 * 3.5) < 1e-9          # 잃은 에너지 = 해 값 × (amt0 + fwd_amt)
    assert abs(d["meas"]["dead"]["d"]["mean"] - (-0.1)) < 0.01 and abs(d["meas"]["dead"]["g"]["보통"]["mean"] - 0.2) < 1e-9
    assert abs(d["W"]["flee"]["mean"] - 1.0) < 0.05 and d["W"]["flee"]["split"] and abs(d["W"]["fake"]["mean"]) < 1e-9
    assert abs(d["fake"]["meals"]["d"]["mean"] - (-1.0)) < 0.05 and d["fake"]["meals"]["g"]["보통"]["mean"] == 3.0
    assert abs(d["meas"]["t_meal"]["g"]["보통"]["mean"] - 5.0) < 1e-9 and abs(d["meas"]["d5"]["g"]["보통"]["mean"] - 1.0) < 1e-9
    assert d["meas"]["d2"]["g"]["보통"]["mean"] == 1.0 and d["fake"]["e_end"]["g"]["보통"]["mean"] == 5.0
    assert d["check"]["ok"] and d["armed"] == 1.0 and abs(d["start"]["ratio"] - 1.0) < 1e-9
    assert word == fl.W_VALUE and d["words"]["line"] == 2                          # H 음으로 가름 · W 양으로 가름 → 2번
    assert abs(d["life"]["lifespan"] - 100000 / 90) < 1e-6 and abs(d["life"]["eps"] - 0.002 * 100000 / 90) < 1e-6
    assert abs(d["life"]["s"] - d["life"]["eps"] * 0.1) < 0.01


def test_word_order_first_matching_line_wins():
    assert _words(h=_flat, w=_pos)[0] == fl.W_NO                     # 1번이 먼저: H가 음으로 가름이 아니면 W가 양이어도 "못 피한다"
    word, d = _words(h=_pos, w=_pos)                                 # H가 양으로 가름이어도 "음으로 가름이 아니다"
    assert word == fl.W_NO and "닿는 거리 밖 몫" in d["words"]["note"]   # 곁에 2 · 5스텝 뒤 몫으로 까닭을 적는다
    assert _words(h=_neg, w=_pos)[0] == fl.W_VALUE
    assert _words(h=_neg, w=_neg)[0] == fl.W_HARM
    assert _words(h=_neg, w=_noise, d=[-0.1] * 5 + [-0.12])[0] == fl.W_LESS         # W 못 가름 → D 가름 · 음
    assert _words(h=_neg, w=_noise, d=[0.1] * 5 + [0.12])[0] == fl.W_MORE
    assert _words(h=_neg, w=_noise, d=_noise, m=_neg)[0] == fl.W_EVEN
    assert _words(h=_neg, w=_noise, d=_noise, m=_noise)[0] == fl.W_SMALL
    assert _words(h=_neg, w=_noise, d=_noise, m=_pos)[0] == fl.W_OUT                # 명세에 없는 갈래 — 낱말 밖으로만 적는다
    word, d = _words(h=_neg, w=_noise, d=[-0.1] * 5 + [-0.12])
    assert "W의 최소 효과" in d["words"]["note"] and "손셈 s" in d["words"]["note"]
    assert "잴 수 없는 크기" not in d["words"]["note"] or d["life"]["s"] < d["W"]["min_flee"]["now"]


def test_enough_counts_gate_and_both_criteria_are_reported():
    word, d = _words(h=_neg, w=_pos, n=100)                          # 토막당 피하는 쪽 일화 100 < 150
    assert word == fl.W_FEW and not d["check"]["enough_ep"]
    assert d["words"]["word"] == d["words_t"]["word"] == fl.W_FEW
    word, d = _words(h=_neg, w=_noise, d=_noise, m=_neg)
    assert d["words"]["word"] == d["words_t"]["word"] == fl.W_EVEN and d["W"]["min_flee"]["t"] > 0
    me = d["W"]["min_flee"]
    assert abs(me["now"] - 2.0 * d["W"]["flee"]["sd"]) < 1e-12 and abs(me["t"] - 2.571 * d["W"]["flee"]["sd"] / math.sqrt(6)) < 5e-3


def test_checks_catch_a_broken_tool():
    z, meta = _synth(h=_neg, w=_pos)
    z["tally_onset"][:, fl.G_FAKE] = 150                              # 헛 피함 시작률이 피함의 1.67배 → 확인 걸림
    d = fl.analyze_arrays(z, meta)
    assert not d["check"]["start_ratio"] and not d["check"]["ok"]
    z, meta = _synth(h=_neg, w=_pos)
    z["trig"] = z["trig"][: len(z["trig"]) // 2]                      # 피함이 걸린 몫 0.5 < 0.8
    assert not fl.analyze_arrays(z, meta)["check"]["armed"]
    z, meta = _synth(h=_neg, w=_pos)
    meta["ledger_rel"] = 1e-3
    assert not fl.analyze_arrays(z, meta)["check"]["ledger"]
    z, meta = _synth(h=_neg, w=_pos)
    z["table"][np.arange(len(z["table"])) % 7 == 0, rp.C["t0"]] = 1000.0     # 일화율이 한 무리만 높다
    z["table"][:, rp.C["grp"]] = np.where(np.arange(len(z["table"])) % 3 == 1, fl.G_FLEE, z["table"][:, rp.C["grp"]])
    d = fl.analyze_arrays(z, meta)
    assert isinstance(d["check"]["rate_same"], bool)


def test_print_fits_sixty_lines_of_two_hundred_and_the_json_has_no_nan(tmp_path):
    z0, meta = _synth(h=_neg, w=_noise, d=[-0.1] * 5 + [-0.12])
    z1, _ = _synth(h=_flat, w=_flat)
    worlds = []
    for i, z in enumerate((z0, z1)):
        d = fl.analyze_arrays(z, meta, {"seg_lines": 6, "errors": 0}, i)
        d["file"] = f"w{i}.npz"
        worlds.append(d)
    buf = io.StringIO()
    for d, name in zip(worlds, ("주 세계", "되풀이 세계")):
        fl.print_world(d, name, out=buf)
    lines = buf.getvalue().splitlines()
    assert len(lines) + 2 <= 60 and all(len(x) <= 200 and not x.endswith("…") for x in lines), [len(x) for x in lines]
    assert "[낱말 · 지금 잣대]" in buf.getvalue() and "[낱말 · 고친 잣대 꼴]" in buf.getvalue()
    text = json.dumps(fl._clean({"worlds": worlds}), allow_nan=False)           # nan · inf를 안 쓴다
    assert "NaN" not in text and "Infinity" not in text
    empty = {k: (v[:0] if isinstance(v, np.ndarray) and v.ndim == 2 and k in ("table", "extra", "fake") else v) for k, v in z0.items()}
    empty["trig"] = z0["trig"][:0]
    d = fl.analyze_arrays(empty, meta)                                          # 줄이 하나도 없어도 0으로 안 나누고 멈추지 않는다
    assert d["words"]["word"] == fl.W_FEW and d["armed"] is None and not d["check"]["ok"]
    fl.print_world({**d, "file": "e.npz"}, "빈 세계", out=io.StringIO())
    json.dumps(fl._clean(d), allow_nan=False)


# ㉧ 받개에 더한 열 · 옛 npz 호환 -----------------------------------------------------------
def test_receiver_new_columns_kin_age_group_and_old_npz_still_reads(tmp_path):
    assert rp.COLS[:32] == rp.COLS_OLD and rp.COLS[32:] == ("grp", "kin", "age_v", "age_o") and len(set(rp.COLS)) == 36
    ids = np.array([10, 11, 12, 13], dtype=np.int64)
    parent = np.array([11, -1, -1, 11], dtype=np.int64)               # 10의 부모 = 11 · 13의 부모 = 11 → 10 · 13은 형제
    assert [rp.kin_class(parent, ids, 0, 1), rp.kin_class(parent, ids, 1, 0), rp.kin_class(parent, ids, 0, 3),
            rp.kin_class(parent, ids, 1, 2), rp.kin_class(parent, ids, 2, 3)] == [1, 2, 2, 0, 0]
    # 엔진의 규칙과 같은 답(작은 진짜 상태)
    from kkumteul import kernels as k
    from test_retaliation import _world
    w = _world()
    s = w.s
    live = np.flatnonzero(s.alive)[:40]
    for i in live[:20]:
        for j in live[:20]:
            assert rp.kin_class(s.parent, s.ids, int(i), int(j)) == int(k._kin_class(s, int(i), int(j)))
    r = rp.Resp(1000.0, 1000.0, 2.5, seg=100, n_seg=1, burn=0, every=10, window=60, horizon=60, span=20, look=30,
                group_of=lambda i: {10: 1, 11: 2}.get(int(i), 0))
    fake = SimpleNamespace(alive=np.ones(4, bool), ids=ids, parent=parent, age=np.array([5, 70, 9, 31], np.int32), energy=np.ones(4),
                           ate=np.zeros(4, np.float32), x=np.array([100.0, 101.0, 300.0, 301.0]), y=np.full(4, 100.0),
                           f_alive=np.array([True]), f_holder=np.array([-1]), fx=np.array([105.0]), fy=np.array([100.0]))
    row = r._open(1000, 0, rp.K_IMP, None, fake, {"ids": ids, "x": fake.x, "y": fake.y, "slots": np.arange(4)}, 0, 1, (np.array([]),) * 2,
                  (np.array([0, 1]), fake.x[:2], fake.y[:2]))
    assert (row.grp, row.kin, row.age_v, row.age_o) == (1, 1, 5.0, 70.0)
    plain = rp.Resp(1000.0, 1000.0, 2.5, seg=100, n_seg=1, burn=0)
    del fake.parent, fake.age                                          # 열이 없는 상태(옛 시험의 가짜 세계 꼴)도 멈추지 않는다
    row = plain._open(1000, 0, rp.K_IMP, None, fake, {"ids": ids, "x": fake.x, "y": fake.y, "slots": np.arange(4)}, 0, 1,
                      (np.array([]),) * 2, (np.array([0, 1]), fake.x[:2], fake.y[:2]))
    assert (row.grp, row.kin) == (-1, -1) and math.isnan(row.age_v)
    # 옛 npz(열 32개)를 새 읽기가 그대로 읽는다 — 새 npz에서 뒤 넷을 잘라 만든다
    from test_respond import _world as small_world
    a = small_world()
    cfg = a.cfg
    tap = rp.Resp(cfg.world_w, cfg.world_h, 2.0 * cfg.agent_radius + 0.5, seg=100, n_seg=2, burn=50, every=10, window=60,
                  horizon=60, span=20, look=30)
    import retaliation as rt_
    out = rt_.measure(a, burn=50, seg=100, n_seg=2, every=10, window=60, deltas=(20, 40, 60), tap=tap)
    arr = tap.arrays()
    assert arr["table"].shape[1] == 36 and (arr["table"][:, rp.C["kin"]] >= 0).all() and np.isfinite(arr["table"][:, rp.C["age_v"]]).all()
    old = {**arr, "table": arr["table"][:, :32], "cols": np.array(rp.COLS_OLD)}
    np.savez_compressed(tmp_path / "old.npz", **old)
    np.savez_compressed(tmp_path / "new.npz", **arr)
    (tmp_path / "r.json").write_text(json.dumps(out, default=float))
    d_old = rp.analyze(tmp_path / "old.npz", tmp_path / "r.json")
    d_new = rp.analyze(tmp_path / "new.npz", tmp_path / "r.json")
    assert d_old["kinage"] is None and d_new["kinage"] is not None and d_old["check"]["ok"] and d_new["check"]["ok"]
    assert {k_: v for k_, v in d_new.items() if k_ not in ("kinage", "file")} == {k_: v for k_, v in d_old.items() if k_ not in ("kinage", "file")}
    buf = io.StringIO()
    rp.print_world(d_new, "새", out=buf)
    rp.print_world(d_old, "옛", out=buf)
    assert buf.getvalue().count("[곁 r2") == 3
    json.dumps(d_new, default=float)


def test_kin_age_side_values_on_a_hand_made_table():
    cols = rp.C

    def row(blk, kind, ekind, kin, age, dead):
        r = np.zeros(len(rp.COLS))
        r[cols["blk"]], r[cols["kind"]], r[cols["ekind"]], r[cols["kin"]], r[cols["age_v"]] = blk, kind, ekind, kin, age
        r[cols["dead_v"]], r[cols["dead_o"]], r[cols["ret_b"]], r[cols["d_end"]] = (3 if dead else -1), -1, -1, 1.0
        return r

    rows = []
    for b in range(6):                                                # 어린 층: 죽음 30% / 늙은 층: 죽음 10% — 일화는 어린 쪽이 많고 대조는 늙은 쪽이 많다
        rows += [row(b, rp.K_IMP, rp.K_IMP, 0, 10, i < 3) for i in range(10)] + [row(b, rp.K_IMP, rp.K_IMP, 0, 90, i < 1) for i in range(10)]
        rows += [row(b, rp.K_CTRL, rp.K_IMP, 0, 10, i < 3) for i in range(10)] + [row(b, rp.K_CTRL, rp.K_IMP, 0, 90, i < 3) for i in range(30)]
        rows += [row(b, rp.K_BRAIN, rp.K_BRAIN, 1, 50, False) for _ in range(5)] + [row(b, rp.K_BRAIN, rp.K_BRAIN, 0, 50, False) for _ in range(15)]
        rows += [row(b, rp.K_CTRL, rp.K_BRAIN, 1, 50, False) for _ in range(1)] + [row(b, rp.K_CTRL, rp.K_BRAIN, 0, 50, False) for _ in range(19)]
    ka = rp.kin_age(np.array(rows), 6)
    # 일화: 어린 30% · 늙은 10% 반반 → 20% / 대조: 어린 30%(10건) · 늙은 10%(30건) → 15% → 안 맞춘 차 +0.05. 층을 맞추면 층마다 차가 0이다
    assert abs(ka["d_dead_raw"]["mean"] - 0.05) < 1e-9 and ka["d_dead_raw"]["n"] == 6
    assert abs(ka["d_dead_matched"]["mean"]) < 1e-9 and ka["age_q"] is not None
    assert abs(ka["brain"]["any"]["ep"]["mean"] - 0.25) < 1e-9 and abs(ka["brain"]["any"]["ct"]["mean"] - 0.05) < 1e-9
    assert abs(ka["brain"]["any"]["d"]["mean"] - 0.20) < 1e-9 and abs(ka["brain"]["c1"]["ep"]["mean"] - 0.25) < 1e-9
    assert ka["imp"]["any"]["ep"]["mean"] == 0.0 and ka["brain"]["n_ep"]["mean"] == 20
    empty = rp.kin_age(np.zeros((0, len(rp.COLS))), 6)                # 줄이 없으면 빈 셈
    assert empty["d_dead_matched"] == {"n": 0} and empty["brain"]["n_ep"]["n"] == 6


# ㉥ ㉦ 작은 진짜 세계: 끝까지 돌기 · 같은 씨앗 = 같은 결과 · 장부 ------------------------------
def _run(seed=5):
    from test_retaliation import _world
    w = _world()
    meta, arr = fl.measure(w, burn=50, seg=150, n_seg=2, seed=seed, every=10, window=60, deltas=(20, 40, 60), span=20)
    return w, meta, arr


def _same(a, b) -> bool:
    a, b = np.asarray(a), np.asarray(b)
    return np.array_equal(a, b, equal_nan=True) if a.dtype.kind in "fc" else np.array_equal(a, b)


def test_small_real_world_runs_to_the_end_with_the_ledger_intact_and_is_repeatable():
    w, meta, arr = _run()
    ref = _world_ref()
    assert meta["segments_done"] == 2 and meta["hit_match"] is not None and meta["ledger_rel"] < 1e-9
    assert abs(meta["ledger_rel"] - ref) < 1e-9                                      # 손 규칙이 켜져도 에너지 장부 잔차는 안 달라진다
    tab = arr["table"]
    assert len(tab) > 10 and tab.shape[1] == 36 and len(arr["extra"]) == len(tab)
    assert set(np.unique(tab[:, rp.C["grp"]])) <= {-1, 0, 1, 2} and (tab[:, rp.C["grp"]] >= 0).sum() > 10
    assert meta["fired"][fl.G_FLEE] > 0 and meta["fired"][fl.G_FAKE] > 0 and meta["fired"][fl.G_NORM] == 0
    n0 = arr["tally_pop0"][0]
    assert abs(n0[fl.G_FLEE] - 0.2 * n0.sum()) <= 1 and abs(n0[fl.G_FAKE] - 0.2 * n0.sum()) <= 1
    assert (arr["tally_astep"] > 0).all() and len(arr["fake"]) > 0 and len(arr["trig"]) > 0
    d = fl.analyze_arrays({k_: arr[k_] for k_ in arr}, meta)
    text = json.dumps(fl._clean({"worlds": [d]}), allow_nan=False)
    assert d["words"]["word"] and "NaN" not in text
    buf = io.StringIO()
    fl.print_world({**d, "file": "x.npz"}, "작은 세계", out=buf)
    assert all(len(x) <= 200 and not x.endswith("…") for x in buf.getvalue().splitlines())
    # 같은 씨앗 = 같은 결과(다른 씨앗은 다른 뽑기 — 무리 시험이 본다)
    _, meta_b, arr_b = _run()
    for k_ in arr:
        assert _same(arr[k_], arr_b[k_]), k_
    assert {k_: v for k_, v in meta.items() if k_ != "t_total_s"} == {k_: v for k_, v in meta_b.items() if k_ != "t_total_s"}


def _world_ref():
    """손 규칙 없이 같은 길이를 돌린 세계의 장부 잔차 비(비교용)."""
    from test_retaliation import _world
    w = _world()
    w.run(50 + 300)
    b = w.energy_balance()
    return abs(b["residual"]) / (b["spawn"] + b["inject"])


def test_cli_measure_then_read_end_to_end(tmp_path, capsys):
    """"명령이 돈다"만 본다 — 인자에서는 창(1,000스텝)을 줄일 수 없어 이 작은 실행에서는 일화가 하나도 안 닫힌다(빈 셈)."""
    from kkumteul import checkpoint as ckpt
    from test_retaliation import _world

    cp = ckpt.save(_world(), tmp_path / "c")
    args = ["measure", str(cp), "--burn", "30", "--seg", "60", "--segs", "2", "--seed", "3", "--shares", "0.2,0.2",
            "--json", str(tmp_path / "m.json"), "--npz", str(tmp_path / "m.npz")]
    assert fl.main(args) == 0
    capsys.readouterr()
    meta = json.loads((tmp_path / "m.json").read_text())
    assert meta["segments_done"] == 2 and meta["seed"] == 3 and meta["shares"] == [0.2, 0.2] and meta["ledger_rel"] < 1e-9
    assert fl.main(["read", str(tmp_path / "m.npz"), str(tmp_path / "m.json"), str(tmp_path / "m.npz"), str(tmp_path / "m.json"),
                    "--json", str(tmp_path / "v.json")]) == 0
    text = capsys.readouterr().out
    assert "[두 세계]" in text and len(text.splitlines()) <= 60 and all(len(x) <= 200 for x in text.splitlines())
    v = json.loads((tmp_path / "v.json").read_text())
    assert len(v["worlds"]) == 2 and v["worlds"][0]["words"]["word"] == fl.W_FEW
    with pytest.raises(SystemExit):
        fl.main(["measure", str(cp), "--shares", "0.7,0.5", "--json", str(tmp_path / "x.json"), "--npz", str(tmp_path / "x.npz")])
