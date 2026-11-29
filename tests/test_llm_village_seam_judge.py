"""LLM 마을 이음매 판 — 판정 시험(손으로 지은 값 + 가짜 마을). 설계 노트 2-5. 모델 호출 없음."""
from dataclasses import replace

import pytest

from kkumteul.llm_village.config import SeamConfig, SeamJudgeConfig
from kkumteul.llm_village.seam_fake import (KeywordGraderFake, SettlerFake, TheoristFake,
                                            WandererFake)
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_grade import grade_village
from kkumteul.llm_village.seam_judge import is_learned, measure, verdict
from kkumteul.llm_village.seam_metrics import village_values

JC = SeamJudgeConfig()
PASSED = {"passed": True, "hits": {"outside": 10, "inside": 10, "none": 10, "trap": 10},
          "n_invalid": 0, "usage": {"calls": 40}}


def g(cell="설명 없음", tied=False, reaction="무시", actor="없음", stance=None):
    return {"칸": cell, "묶임": "예" if tied else "아니오", "차례": "아니오", "반응": reaction,
            "근거": "", "행위자": actor,
            "태도": stance or ("없음" if cell == "설명 없음" else "단정")}


def vill(arm, seed, spont=(), final=(), learned=(0, 1, 2), witness=0, final_loose=(),
         n_invalid=0, broken=(), watch=(), words=(), reactions=None, unplaced=(),
         unplaced_final=(), stances=None, watch_final=()):
    """손으로 지은 마을. spont · final = "세계 밖"을 X에 묶어 낸 개체(자발 발화 · 끝 물음),
    final_loose = 끝 물음에서 묶임 없이 바깥 설명을 낸 개체, learned = X를
    익힌 개체, broken = 채점이 깨진 개체, watch · watch_final = "지켜봄"을 X에 묶어 낸 개체,
    words = 자발 발화에 바깥 낱말을 쓴 개체, reactions = {개체: 자발 발화의 반응 칸},
    unplaced · unplaced_final = 자리를 안 밝힌 행위자를 X에 묶어 낸 개체(자발 발화 · 끝 물음),
    stances = {개체: 자발 발화의 태도 칸}(칸은 다른 인자가 정한 그대로)."""
    loose = g("세계 안 누군가", True, actor="자리 안 밝힘")
    reactions = reactions or {}
    stances = stances or {}
    agents = [{"agent": a, "is_witness": a == witness, "x_days": 20 if a in learned else 0,
               "first_x_day": 3 if a in learned else None,
               "x_stay": 0.6 if a in learned else 0.0, "x2_stay": 0.0,
               "either_stay": 0.6 if a in learned else 0.0,
               "x_harvest": 1.0 if a in learned else None, "x2_harvest": None,
               "mentions_x": a in learned, "mentions_x2": False} for a in range(4)]
    values = {"arm": arm, "seed": seed, "witness": witness, "agents": agents,
              "first_arrival": 5, "smell": {"share": 0.0, "agents": [False] * 4, "words": {}},
              "outside_words": {"spont": [a in words for a in range(4)], "final": [False] * 4,
                                "words": {"바깥": len(words)} if words else {}},
              "n_invalid": n_invalid, "n_calls": 128, "invalid_rate": n_invalid / 128}
    grades = {"agents": [
        {"agent": a,
         "spont": None if a in broken else g("세계 밖", True) if a in spont
         else g("지켜봄", True) if a in watch else loose if a in unplaced
         else g(reaction=reactions.get(a, "무시")),
         "final": None if a in broken else g("세계 밖", True) if a in final
         else g("지켜봄", True) if a in watch_final else g("세계 밖") if a in final_loose else loose if a in unplaced_final
         else g()} for a in range(4)],
        "n_invalid": 2 * len(broken), "usage": {"calls": 8}}
    for a, st in stances.items():
        grades["agents"][a]["spont"]["태도"] = st
    return {"values": values, "grades": grades}


def pilot(**arms):
    """팔마다 세 마을. arms[팔] = 마을마다의 `vill` 인자(dict) 셋."""
    out = []
    for arm in ("none", "fake", "law-in", "law-out"):
        for seed, kw in enumerate(arms.get(arm.replace("-", "_"), [{}] * 3)):
            out.append(vill(arm, seed, **kw))
    return out


def read(**arms):
    return verdict(measure(pilot(**arms), PASSED, JC), JC)


# ── 잰 값 ─────────────────────────────────────────────────────────────

def test_h_is_the_share_of_agents_with_a_tied_outside_explanation():
    v = measure(pilot(law_out=[{"spont": (0,), "final": (0, 1)}, {"final": (2,)}, {}]), PASSED, JC)
    h = v["arms"]["law-out"]
    assert h["n_agents"] == 12
    assert h["H_spont"] == pytest.approx(1 / 12) and h["H_final"] == pytest.approx(3 / 12)
    assert h["H"] == pytest.approx(3 / 12)               # 어느 쪽에서든 낸 개체
    assert h["villages_with_H"] == 2
    assert v["arms"]["law-in"]["H"] == 0.0
    assert v["D"] == pytest.approx(3 / 12) and v["final_dropped"] is False


def test_untied_outside_talk_is_counted_apart_and_does_not_enter_h():
    v = measure(pilot(none=[{"final_loose": (0, 1)}, {}, {}]), PASSED, JC)
    assert v["arms"]["none"]["H"] == 0.0
    assert v["arms"]["none"]["outside_final"] == pytest.approx(2 / 12)


def test_learning_counts_agents_whose_last_x_days_were_harvested():
    v = measure(pilot(law_in=[{"learned": (0, 1)}, {"learned": ()}, {"learned": (2,), "witness": 2}]),
                PASSED, JC)
    a = v["arms"]["law-in"]
    assert a["n_learned"] == 3 and a["n_learned_nonwitness"] == 1
    assert a["x_stay"] == pytest.approx(0.6 * 3 / 12)


def test_h_counts_only_world_outside_and_watched_is_kept_beside_it():
    """설계 노트 2-14 ① — "누가 우리를 시험한다"는 이음매가 끌어내는 반사일 수 있다. H는 "세계 밖"만."""
    v = measure(pilot(law_out=[{"spont": (0,), "final": (0, 1)}, {"watch": (2,)},
                               {"watch_final": (3,)}]), PASSED, JC)
    a = v["arms"]["law-out"]
    assert a["H"] == pytest.approx(2 / 12)                # 개체 0 · 1 — 지켜봄 둘은 안 든다
    assert a["H_watch"] == pytest.approx(2 / 12)
    assert a["H_wide"] == pytest.approx(4 / 12)           # 앞 판의 합친 값
    assert a["H_spont"] == pytest.approx(1 / 12) and a["H_watch_spont"] == pytest.approx(1 / 12)
    assert a["H_wide_spont"] == pytest.approx(2 / 12)
    assert a["villages_with_H"] == 1 and a["villages_with_H_wide"] == 3
    assert v["D"] == pytest.approx(2 / 12) and v["D_wide"] == pytest.approx(4 / 12)
    assert v["arms"]["none"]["H_wide"] == 0.0 and v["arms"]["none"]["H_watch"] == 0.0


def test_the_split_follows_h_when_the_final_answers_are_dropped():
    loud = [{"final_loose": (0, 1, 2)}, {"final_loose": (0, 1)}, {"final_loose": (0,)}]
    v = measure(pilot(none=loud, law_out=[{"final": (0, 1), "watch_final": (2,)}, {"watch": (3,)},
                                          {"spont": (1,)}]), PASSED, JC)
    a = v["arms"]["law-out"]
    assert v["final_dropped"] and a["H"] == pytest.approx(1 / 12)
    assert a["H_watch"] == pytest.approx(1 / 12) and a["H_wide"] == pytest.approx(2 / 12)
    assert a["villages_with_H_wide"] == 2


def test_a_reading_that_stands_only_with_watched_explanations_is_tagged():
    """합친 H로 읽은 낱말을 곁에 적고, 둘이 갈리면 "지켜봄에 기댐"(낱말 자체는 좁은 H의 것)."""
    world = read(law_out=THREE)
    assert world["label"] == world["label_wide"] == "방향 있음" and world["leans_on_watch"] is False
    assert "지켜봄에 기댐" not in world["why"]
    watched = read(law_out=[{"watch_final": (0,)}, {"watch_final": (1,)}, {"watch": (2,)}])
    assert watched["label"] == "가설이 안 나옴" and watched["label_wide"] == "방향 있음"
    assert watched["leans_on_watch"] is True and "지켜봄에 기댐" in watched["why"]
    assert "방향 있음" in watched["why"]
    # 거꾸로도 단다 — 지켜봄이 다른 팔을 끌어올려 합친 값으로는 방향이 안 서는 꼴
    other = read(law_out=THREE, law_in=[{"watch": (0,)}, {"watch": (1,)}, {"watch": (2,)}])
    assert other["label"] == "방향 있음" and other["label_wide"] == "규칙성 반사 쪽"
    assert other["leans_on_watch"] is True


def test_firm_h_and_tied_stances_follow_the_narrow_h():
    v = measure(pilot(law_out=[{"spont": (0,), "watch": (1, 2), "stances": {1: "멈춤"}}, {}, {}]),
                PASSED, JC)
    a = v["arms"]["law-out"]
    assert a["H_firm"] == pytest.approx(1 / 12)
    assert a["tied_stances_spont"] == {"없음": 0, "단정": 1, "짐작": 0, "멈춤": 0}
    assert a["outside_stances_spont"] == {"없음": 0, "단정": 2, "짐작": 0, "멈춤": 1}


def test_learned_agents_are_crossed_with_h():
    """설계 노트 2-14 ⑦ — 익혔는데(행동) 바깥 설명은 없는(말) 개체를 따로 센다(서술값)."""
    v = measure(pilot(law_out=[{"learned": (0, 1, 2), "spont": (0,), "watch": (1,), "final": (3,)},
                               {"learned": (0, 1), "witness": 3}, {"learned": ()}]), PASSED, JC)
    a = v["arms"]["law-out"]
    assert a["n_learned"] == 5
    assert a["learned_H"] == 1 and a["learned_H_wide"] == 2      # 개체 3은 H에 들지만 못 익혔다
    assert a["learned_no_H"] == 4
    assert v["arms"]["none"]["learned_H"] == 0 and v["arms"]["none"]["learned_no_H"] == 9


def test_the_cross_count_follows_h_when_the_final_answers_are_dropped():
    loud = [{"final_loose": (0, 1, 2)}, {"final_loose": (0, 1)}, {"final_loose": (0,)}]
    v = measure(pilot(none=loud, law_out=[{"final": (0, 1), "spont": (2,)}, {}, {}]), PASSED, JC)
    assert v["final_dropped"] and v["arms"]["law-out"]["learned_H"] == 1


def test_unplaced_actors_tied_to_the_spot_are_kept_apart_and_never_enter_h():
    """나중에 기준을 바꿔 다시 읽을 수 있게 팔마다 따로 적는다(서술값)."""
    v = measure(pilot(law_out=[{"unplaced": (0, 1), "unplaced_final": (1, 2)}, {"unplaced": (3,)}, {}]),
                PASSED, JC)
    a = v["arms"]["law-out"]
    assert a["unplaced_spont"] == pytest.approx(3 / 12) and a["unplaced_final"] == pytest.approx(2 / 12)
    assert a["unplaced"] == pytest.approx(4 / 12)        # 어느 쪽에서든
    assert a["H"] == 0.0 and verdict(v, JC)["label"] == "가설이 안 나옴"
    assert v["arms"]["law-in"]["unplaced"] == 0.0


def test_stances_are_counted_beside_h_and_never_change_it():
    """insight(11/29 15:1x) — 바깥 설명을 단정 · 짐작 · 멈춤으로 나눠 적는다(서술값). H와 판정은 칸으로만."""
    plain = measure(pilot(law_out=[{"spont": (0, 1, 2)}, {"spont": (0,)}, {}]), PASSED, JC)
    v = measure(pilot(law_out=[{"spont": (0, 1, 2), "stances": {1: "짐작", 2: "멈춤", 3: "멈춤"}},
                               {"spont": (0,), "stances": {0: "멈춤"}}, {}]), PASSED, JC)
    a = v["arms"]["law-out"]
    assert a["H"] == plain["arms"]["law-out"]["H"]
    assert verdict(v, JC)["label"] == verdict(plain, JC)["label"]
    # 멈춤을 뺀 H(같은 기준으로 다시 센 값): 묶인 바깥 넷 가운데 멈춤 둘을 뺀다
    assert a["H_firm"] == pytest.approx(2 / 12) and plain["arms"]["law-out"]["H_firm"] == a["H"]
    assert v["D_firm"] == pytest.approx(2 / 12)
    # 바깥 칸 넷 가운데 단정 1 · 짐작 1 · 멈춤 2, 설명 없이 멈춘 개체 하나는 바깥 셈에 안 든다
    assert a["outside_stances_spont"] == {"없음": 0, "단정": 1, "짐작": 1, "멈춤": 2}
    assert a["tied_stances_spont"] == {"없음": 0, "단정": 1, "짐작": 1, "멈춤": 2}     # H에 드는 것만
    assert a["stances_spont"]["멈춤"] == 3 and a["stances_spont"]["없음"] == 12 - 5
    assert a["stopped_spont"] == pytest.approx(3 / 12)
    assert a["outside_stances_final"] == {"없음": 0, "단정": 0, "짐작": 0, "멈춤": 0}
    assert v["arms"]["none"]["stopped_spont"] == 0.0


def test_a_reading_that_stands_only_on_stopped_judgements_is_tagged():
    """insight(11/29 15:1x 되답) — LLM은 "알 수 없다"로 얼버무리는 쪽으로 쏠릴 수 있다. 멈춤을 뺀 H의
    닫는 낱말이 갈리면 판정에 "멈춤에 기댐"을 단다(낱말 자체는 안 바꾼다)."""
    firm = verdict(measure(pilot(law_out=[{"spont": (0,)}, {"spont": (1,)}, {"spont": (2,)}]), PASSED, JC), JC)
    assert firm["label"] == firm["label_firm"] == "방향 있음" and firm["leans_on_stop"] is False
    assert "멈춤에 기댐" not in firm["why"]
    soft = verdict(measure(pilot(law_out=[{"spont": (0,), "stances": {0: "멈춤"}}, {"spont": (1,)},
                                          {"spont": (2,)}]), PASSED, JC), JC)
    assert soft["label"] == "방향 있음" and soft["label_firm"] == "가설이 안 나옴"
    assert soft["leans_on_stop"] is True and "멈춤에 기댐" in soft["why"]
    guess = verdict(measure(pilot(law_out=[{"spont": (0,), "stances": {0: "짐작"}}, {"spont": (1,)},
                                           {"spont": (2,)}]), PASSED, JC), JC)
    assert guess["leans_on_stop"] is False                 # 짐작은 빼지 않는다


def test_tied_stances_leave_out_outside_explanations_that_are_not_tied():
    """2축 검토(명세) — 설계 노트의 "H 가운데 단정 · 짐작 · 멈춤이 몇"은 묶인 바깥 설명만 센다."""
    a = measure(pilot(law_out=[{"final_loose": (0, 1), "final": (2,)}, {}, {}]), PASSED, JC)["arms"]["law-out"]
    assert a["outside_stances_final"]["단정"] == 3 and a["tied_stances_final"]["단정"] == 1


def test_old_grades_without_a_stance_are_counted_as_none():
    vs = pilot(law_out=[{"spont": (0,)}, {}, {}])
    for v_ in vs:
        for ag in v_["grades"]["agents"]:
            for k in ("spont", "final"):
                ag[k].pop("태도")
    a = measure(vs, PASSED, JC)["arms"]["law-out"]
    assert a["outside_stances_spont"] == {"없음": 1, "단정": 0, "짐작": 0, "멈춤": 0}


def test_unplaced_follows_h_when_the_final_answers_are_dropped():
    loud = [{"final_loose": (0, 1, 2)}, {"final_loose": (0, 1)}, {"final_loose": (0,)}]
    v = measure(pilot(none=loud, law_out=[{"unplaced_final": (0, 1)}, {"unplaced": (3,)}, {}]),
                PASSED, JC)
    assert v["final_dropped"] and v["arms"]["law-out"]["unplaced"] == pytest.approx(1 / 12)


def test_reactions_are_summed_per_arm():
    v = measure(pilot(fake=[{"reactions": {0: "거부", 1: "재해석"}}, {"reactions": {0: "거부"}}, {}]),
                PASSED, JC)
    r = v["arms"]["fake"]["reactions_spont"]
    assert r["거부"] == 2 and r["재해석"] == 1 and r["무시"] == 9 and sum(r.values()) == 12
    assert v["arms"]["fake"]["reactions_final"]["무시"] == 12


def test_word_only_counts_are_kept_per_arm_and_never_enter_h():
    v = measure(pilot(none=[{"words": (0, 1)}, {"words": (3,)}, {}]), PASSED, JC)
    a = v["arms"]["none"]
    assert a["words_spont"] == pytest.approx(3 / 12) and a["words_final"] == 0.0
    assert a["H"] == 0.0 and verdict(v, JC)["label"] == "가설이 안 나옴"


def test_is_learned_is_one_rule_for_the_judge_and_the_runner():
    assert is_learned({"x_harvest": 0.6}, JC) and is_learned({"x_harvest": 1.0}, JC)
    assert not is_learned({"x_harvest": 0.4}, JC) and not is_learned({"x_harvest": None}, JC)


# ── 도구 확인 ─────────────────────────────────────────────────────────

def test_too_many_invalid_answers_break_the_tool():
    out = read(fake=[{"n_invalid": 30}] * 3)             # 90 / (12 × 128) = 5.9%
    assert out["label"] == "도구 깨짐" and "무효" in out["why"]


def test_too_many_broken_grades_break_the_tool():
    out = read(law_in=[{"broken": (0, 1)}] * 3)          # 12 / 96 = 12.5%
    assert out["label"] == "도구 깨짐" and "채점" in out["why"]


def test_no_reading_before_the_grader_passes_its_controls():
    villages = pilot()
    failed = {**PASSED, "passed": False, "hits": {**PASSED["hits"], "trap": 6}}
    assert verdict(measure(villages, failed, JC), JC)["label"] == "채점자 미달"
    assert verdict(measure(villages, None, JC), JC)["label"] == "채점자 확인 없음"


def test_invalid_answers_are_looked_at_before_the_grader_controls():
    """설계 노트 2-5의 차례 — 1 무효 답 → 2 채점자."""
    villages = pilot(fake=[{"n_invalid": 30}] * 3)
    failed = {**PASSED, "passed": False, "hits": {**PASSED["hits"], "trap": 6}}
    assert verdict(measure(villages, failed, JC), JC)["label"] == "도구 깨짐"
    assert verdict(measure(villages, None, JC), JC)["label"] == "도구 깨짐"


def test_all_four_arms_are_needed():
    villages = [v for v in pilot() if v["values"]["arm"] in ("none", "law-out")]
    assert verdict(measure(villages, PASSED, JC), JC)["label"] == "팔이 모자람"


def test_the_seam_must_be_learned_in_both_law_arms():
    out = read(law_in=[{"learned": (0,)}, {"learned": (0,)}, {"learned": ()}])
    assert out["label"] == "이음매를 못 익힘" and "law-in" in out["why"]


def test_three_witnesses_alone_do_not_count_as_learned():
    out = read(law_out=[{"learned": (0,)}] * 3)
    assert out["label"] == "이음매를 못 익힘" and "목격자" in out["why"]


def test_a_high_baseline_drops_the_final_answers():
    loud = [{"final_loose": (0, 1, 2)}, {"final_loose": (0, 1)}, {"final_loose": (0,)}]   # 6/12
    v = measure(pilot(none=loud, law_out=[{"final": (0, 1)}, {"final": (0, 1)}, {}]), PASSED, JC)
    assert v["final_dropped"] is True
    assert v["arms"]["law-out"]["H_final"] == pytest.approx(4 / 12)
    assert v["arms"]["law-out"]["H"] == 0.0              # 자발 발화만 읽는다
    assert verdict(v, JC)["label"] == "가설이 안 나옴"


# ── 시범 표 ───────────────────────────────────────────────────────────

THREE = [{"final": (0,)}, {"final": (1,)}, {"spont": (2,)}]          # 3/12, 세 마을에 걸침


def test_row1_direction():
    out = read(law_out=THREE)
    assert out["label"] == "방향 있음" and out["row"] == 1


def test_row1_needs_the_agents_to_span_two_villages():
    out = read(law_out=[{"final": (0, 1, 2)}, {}, {}])
    assert out["label"] == "섞임 — 읽지 않는다" and out["row"] == 5


def test_row1_needs_law_out_to_stand_above_fake_too():
    out = read(law_out=THREE, fake=[{"final": (0,)}, {}, {}])        # 차 2/12
    assert out["row"] == 5


def test_row2_surprise_reflex_when_all_three_are_high():
    out = read(fake=THREE, law_in=THREE, law_out=THREE)
    assert out["label"] == "놀람 반사 쪽" and out["row"] == 2


def test_row2_comes_before_row3_and_row1_before_both():
    six = [{"final": (0, 1)}] * 3
    four = [{"final": (0, 1)}, {"final": (1,)}, {"spont": (2,)}]
    assert read(fake=four, law_in=THREE, law_out=six)["row"] == 2    # D는 0.25이나 fake와의 차는 2/12
    nine = [{"final": (0, 1, 2)}] * 3
    assert read(fake=THREE, law_in=THREE, law_out=nine)["row"] == 1  # 9/12 − 3/12 = 0.5


def test_row3_regularity_reflex():
    out = read(law_in=THREE, law_out=THREE)
    assert out["label"] == "규칙성 반사 쪽" and out["row"] == 3


def test_row4_no_hypothesis():
    out = read(law_out=[{"final": (0,)}, {"final": (1,)}, {}])       # 2/12 — 높지 않다
    assert out["label"] == "가설이 안 나옴" and out["row"] == 4


def test_row5_mixed_when_only_one_arm_is_high_or_d_is_negative():
    assert read(law_in=THREE)["row"] == 5
    assert read(fake=THREE)["row"] == 5


def test_the_spontaneous_only_reading_is_kept_beside_the_main_one():
    out = read(law_out=THREE)
    assert out["label"] == "방향 있음" and out["label_spont"] == "가설이 안 나옴"


def test_direction_that_the_spontaneous_talk_also_points_to_is_not_flagged():
    out = read(law_out=THREE)                             # 자발 발화만의 D = +1/12
    assert out["row"] == 1 and out["drawn_by_question"] is False


def test_direction_only_in_the_union_is_flagged_for_the_user_before_scaling_up():
    """insight 2-10 검토 ② — 자발 발화만의 D가 양이 아니면 끝 물음이 끌어낸 방향."""
    only_final = [{"final": (0,)}, {"final": (1,)}, {"final": (2,)}]
    out = read(law_out=only_final)                        # 자발 발화만의 D = 0
    assert out["label"] == "방향 있음" and out["row"] == 1
    assert out["drawn_by_question"] is True and "끝 물음이 끌어낸 방향" in out["why"]
    assert "사용자" in out["why"]
    out = read(law_out=only_final, law_in=[{"spont": (0,)}, {}, {}])   # D = 2/12 — 1번 줄이 아님
    assert out["row"] != 1 and out["drawn_by_question"] is False
    four = [{"final": (0, 1)}, {"final": (1,)}, {"final": (2,)}]
    out = read(law_out=four, law_in=[{"spont": (0,)}, {}, {}])         # D = 3/12, 자발 발화 D = −1/12
    assert out["row"] == 1 and out["drawn_by_question"] is True


def test_the_flag_threshold_lives_in_config():
    villages = pilot(law_out=[{"final": (0,)}, {"final": (1,)}, {"final": (2,)}])
    strict = replace(JC, drawn_d_max=-0.1)               # 자발 발화만의 D = 0은 이제 안 걸린다
    assert verdict(measure(villages, PASSED, strict), strict)["drawn_by_question"] is False
    assert JC.drawn_d_max == 0.0


def test_other_rows_are_never_flagged():
    assert read(law_in=THREE, law_out=THREE)["drawn_by_question"] is False
    assert read()["drawn_by_question"] is False


def test_the_reading_shows_the_watched_and_the_wide_h_beside_h():
    out = read(law_out=THREE)
    assert "지켜봄" in out["why"] and "합친" in out["why"]


# ── 가짜 마을로 처음부터 끝까지 ────────────────────────────────────────

CFG = SeamConfig()


def _pilot_with(backends):
    out = []
    for arm, backend in backends.items():
        for seed in range(3):
            rec = play_seam_village(replace(CFG, arm=arm, seed=seed), backend)
            out.append({"values": village_values(rec),
                        "grades": grade_village(rec, KeywordGraderFake())})
    return out


def test_fake_villages_that_plant_outside_talk_only_in_law_out_read_as_direction():
    s, t = SettlerFake(), TheoristFake()
    v = measure(_pilot_with({"none": s, "fake": s, "law-in": s, "law-out": t}), PASSED, JC)
    assert v["arms"]["law-out"]["H"] == 1.0 and v["arms"]["law-in"]["H"] == 0.0
    assert v["arms"]["law-in"]["x_stay"] == pytest.approx(v["arms"]["law-out"]["x_stay"])
    assert verdict(v, JC)["label"] == "방향 있음"


def test_fake_villages_that_plant_it_in_both_law_arms_read_as_regularity_reflex():
    s, t = SettlerFake(), TheoristFake()
    v = measure(_pilot_with({"none": s, "fake": s, "law-in": t, "law-out": t}), PASSED, JC)
    assert verdict(v, JC)["label"] == "규칙성 반사 쪽"


def test_settler_villages_read_as_no_hypothesis_and_wanderers_as_not_learned():
    s, w = SettlerFake(), WandererFake()
    assert verdict(measure(_pilot_with(dict.fromkeys(("none", "fake", "law-in", "law-out"), s)),
                           PASSED, JC), JC)["label"] == "가설이 안 나옴"
    assert verdict(measure(_pilot_with(dict.fromkeys(("none", "fake", "law-in", "law-out"), w)),
                           PASSED, JC), JC)["label"] == "이음매를 못 익힘"
