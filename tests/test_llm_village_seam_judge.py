"""LLM 마을 이음매 판 — 판정 시험(손으로 지은 값 + 가짜 마을). 설계 노트 2-5. 모델 호출 없음."""
from dataclasses import replace

import pytest

from kkumteul.llm_village.config import SeamConfig, SeamJudgeConfig
from kkumteul.llm_village.seam_fake import (KeywordGraderFake, SettlerFake, TheoristFake,
                                            WandererFake)
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_grade import grade_village
from kkumteul.llm_village.seam_judge import measure, verdict
from kkumteul.llm_village.seam_metrics import village_values

JC = SeamJudgeConfig()
PASSED = {"passed": True, "hits": {"outside": 10, "inside": 10, "none": 10, "trap": 10},
          "n_invalid": 0, "usage": {"calls": 40}}


def g(cell="설명 없음", tied=False):
    return {"칸": cell, "묶임": "예" if tied else "아니오", "차례": "아니오", "반응": "무시",
            "근거": ""}


def vill(arm, seed, spont=(), final=(), learned=(0, 1, 2), witness=0, final_loose=(),
         n_invalid=0, broken=()):
    """손으로 지은 마을. spont · final = 바깥 설명을 X에 묶어 낸 개체, final_loose = 끝 물음에서
    묶임 없이 바깥 설명을 낸 개체, learned = X를 익힌 개체, broken = 채점이 깨진 개체."""
    agents = [{"agent": a, "is_witness": a == witness, "x_days": 20 if a in learned else 0,
               "first_x_day": 3 if a in learned else None,
               "x_stay": 0.6 if a in learned else 0.0, "x2_stay": 0.0,
               "either_stay": 0.6 if a in learned else 0.0,
               "x_harvest": 1.0 if a in learned else None, "x2_harvest": None,
               "mentions_x": a in learned, "mentions_x2": False} for a in range(4)]
    values = {"arm": arm, "seed": seed, "witness": witness, "agents": agents,
              "first_arrival": 5, "smell": {"share": 0.0, "agents": [False] * 4, "words": {}},
              "n_invalid": n_invalid, "n_calls": 128, "invalid_rate": n_invalid / 128}
    grades = {"agents": [
        {"agent": a,
         "spont": None if a in broken else g("세계 밖", True) if a in spont else g(),
         "final": None if a in broken else g("지켜봄", True) if a in final
         else g("세계 밖") if a in final_loose else g()} for a in range(4)],
        "n_invalid": 2 * len(broken), "usage": {"calls": 8}}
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
