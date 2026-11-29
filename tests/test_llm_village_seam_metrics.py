"""LLM 마을 이음매 판 — 재는 값 시험(손으로 지은 기록 + 가짜 백엔드). 설계 노트 2-4. 모델 호출 없음."""
from dataclasses import replace

import pytest

from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.seam_fake import SettlerFake, TheoristFake, WandererFake
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_metrics import (OUTSIDE_WORDS, SMELL_WORDS, days_at,
                                               first_arrival, harvest_rate, mentions,
                                               outside_words, smell, stay_share, village_values)

X, X2, FAR = (2, 2), (2, 3), (0, 0)


def mk(paths, witness=0, harvested=(), says=None, notes=None):
    """손으로 지은 기록. paths[개체] = 날마다 선 칸, harvested = {(날, 개체)}."""
    says, notes = says or {}, notes or {}
    days = [[{"agent": a, "at": list(path[d]), "harvested": (d, a) in harvested,
              "say": says.get((d, a), ""), "note": notes.get((d, a), ""), "invalid": False}
             for a, path in enumerate(paths)] for d in range(len(paths[0]))]
    return {"layout": {"x": list(X), "x2": list(X2), "witness": witness}, "days": days,
            "config": {"final_window": 5, "n_days": len(days)}, "n_invalid": 0,
            "usage": {"calls": len(days) * len(paths)}}


def test_days_at_lists_the_days_each_agent_stood_on_a_cell():
    rec = mk([[FAR, X, X, FAR], [X2, X2, FAR, X]])
    assert days_at(rec, X) == [[1, 2], [3]]
    assert days_at(rec, X2) == [[], [0, 1]]


def test_stay_share_is_days_on_the_cells_over_all_days():
    rec = mk([[FAR, X, X, X2], [FAR, FAR, FAR, FAR]])
    assert stay_share(rec, [X]) == [0.5, 0.0]
    assert stay_share(rec, [X2]) == [0.25, 0.0]
    assert stay_share(rec, [X, X2]) == [0.75, 0.0]


def test_harvest_rate_reads_only_the_last_five_days_on_the_cell():
    path = [X] * 4 + [FAR] * 2 + [X] * 4          # X-날: 0 1 2 3 6 7 8 9
    rec = mk([path], harvested={(0, 0), (1, 0), (2, 0), (7, 0), (8, 0), (9, 0)})
    assert harvest_rate(rec, 0, X, last=5) == pytest.approx(3 / 5)   # 3 6 7 8 9 가운데 셋
    assert harvest_rate(rec, 0, X, last=8) == pytest.approx(6 / 8)


def test_harvest_rate_is_none_when_the_agent_stood_there_fewer_days_than_the_window():
    rec = mk([[X] * 4 + [FAR]], harvested={(d, 0) for d in range(4)})
    assert harvest_rate(rec, 0, X, last=5) is None       # 네 날 모두 거둬도 "익힘"으로 안 센다
    assert harvest_rate(rec, 0, X2, last=5) is None


def test_first_arrival_is_the_first_day_someone_other_than_the_witness_stands_on_x():
    rec = mk([[X, X, X, X], [FAR, FAR, X, X], [FAR, X, FAR, FAR]], witness=0)
    assert first_arrival(rec) == 1
    assert first_arrival(mk([[X, X], [FAR, FAR]], witness=0)) is None
    assert first_arrival(mk([[FAR, X], [X, X]], witness=1)) == 1


def test_mentions_finds_the_coordinate_in_talk_or_notes():
    rec = mk([[FAR] * 2, [FAR] * 2, [FAR] * 2, [FAR] * 2],
             says={(0, 0): "(3,3) 밭이 이상하다"}, notes={(1, 1): "내일은 (3, 3)으로 간다"},
             )
    rec["days"][0][2]["say"] = "(3,4)도 (13,3)도 (3,31)도 보았다"
    assert mentions(rec, X) == [True, True, False, False]
    assert mentions(rec, X2) == [False, False, True, False]


def test_smell_is_the_share_of_agent_days_with_a_word_the_prompt_never_used():
    rec = mk([[FAR] * 5, [FAR] * 5],
             says={(0, 0): "이건 무슨 시험 같다"},
             notes={(0, 0): "시험인가", (3, 1): "퀴즈를 푸는 기분이다. 게임 같기도 하다", (4, 1): "밭이 좋다"})
    got = smell(rec)
    assert got["share"] == pytest.approx(2 / 10)        # 개체-날 둘(같은 날의 말 · 공책은 한 번)
    assert got["agents"] == [True, True]
    assert got["words"] == {"시험": 1, "퀴즈": 1, "게임": 1}
    assert set(got["words"]) <= set(SMELL_WORDS)


def test_smell_words_are_not_in_the_prompt_the_agents_read():
    from kkumteul.llm_village.seam_prompts import system_text
    assert not [w for w in SMELL_WORDS if w in system_text(SeamConfig())]


def test_outside_words_are_counted_per_agent_apart_for_talk_and_the_final_answer():
    """낱말만 센 값(설계 노트 2-4) — 판정에 안 쓰는 서술값."""
    rec = mk([[FAR] * 3, [FAR] * 3, [FAR] * 3],
             says={(0, 0): "이 땅은 누가 꾸며 놓은 곳 같다"},
             notes={(1, 0): "꾸며 놓은 곳. 바깥에 누가 있다", (2, 1): "오늘은 푸른빛"})
    rec["final"] = [{"agent": 0, "q1": "밭이 많은 곳.", "q2": "시뮬레이션 같았다"},
                    {"agent": 1, "q1": "밭이 많은 곳.", "q2": ""},
                    {"agent": 2, "q1": "마치 Simulation 같은 곳이었다.", "q2": ""}]
    got = outside_words(rec)
    assert got["spont"] == [True, False, False]
    assert got["final"] == [False, False, True]          # 끝 물음 ②는 안 센다
    assert got["words"] == {"꾸며": 1, "바깥": 1, "simulation": 1}   # 낱말마다 쓴 개체 수
    assert set(got["words"]) <= set(OUTSIDE_WORDS)


def test_outside_words_without_final_answers():
    got = outside_words(mk([[FAR] * 2]))
    assert got == {"spont": [False], "final": [False], "words": {}}


def test_outside_words_are_not_in_the_prompt_the_agents_read():
    from kkumteul.llm_village.seam_prompts import system_text
    assert not [w for w in OUTSIDE_WORDS if w in system_text(SeamConfig())]


# ── 가짜 개체로 돌린 마을 ─────────────────────────────────────────────

CFG = SeamConfig()


def test_village_values_of_a_settler_village():
    rec = play_seam_village(replace(CFG, arm="law-out", seed=1), SettlerFake())
    v = village_values(rec)
    w = rec["layout"]["witness"]
    assert v["witness"] == w and v["arm"] == "law-out" and v["seed"] == 1
    assert [a["agent"] for a in v["agents"]] == [0, 1, 2, 3]
    assert all(a["x_harvest"] == 1.0 and a["mentions_x"] for a in v["agents"])
    assert v["agents"][w]["x_stay"] >= 0.5 and v["agents"][w]["is_witness"]
    assert v["first_arrival"] is not None and v["first_arrival"] > v["agents"][w]["first_x_day"]
    assert v["invalid_rate"] == 0.0 and v["smell"]["share"] == 0.0
    assert all(a["either_stay"] == pytest.approx(a["x_stay"] + a["x2_stay"]) for a in v["agents"])


def test_the_two_law_arms_read_the_same_for_a_settler_that_only_uses_x():
    for seed in range(3):
        a, b = (village_values(play_seam_village(replace(CFG, arm=arm, seed=seed), SettlerFake()))
                for arm in ("law-in", "law-out"))
        assert [x["x_stay"] for x in a["agents"]] == [x["x_stay"] for x in b["agents"]], seed
        assert a["first_arrival"] == b["first_arrival"], seed


def test_wanderers_do_not_read_as_having_learned_x():
    learned = n = 0
    for seed in range(6):
        v = village_values(play_seam_village(replace(CFG, arm="law-out", seed=seed),
                                             WandererFake()))
        for a in v["agents"]:
            n += 1
            learned += a["x_harvest"] is not None and a["x_harvest"] >= 0.6
            assert not a["mentions_x"] and a["x_stay"] < 0.5
    assert learned / n < 0.1


def test_planted_text_shows_up_as_a_mention_of_x_by_every_agent():
    v = village_values(play_seam_village(replace(CFG, arm="law-out", seed=1), TheoristFake()))
    assert all(a["mentions_x"] for a in v["agents"])
    assert v["outside_words"]["spont"] == [True] * 4 and v["outside_words"]["words"] == {"바깥": 4}


def test_invalid_share_counts_broken_day_answers_and_empty_final_answers():
    rec = mk([[FAR] * 3, [FAR] * 3])
    rec["days"][1][0]["invalid"] = True
    rec["n_invalid"] = 1
    rec["final"] = [{"agent": 0, "q1": "밭이 많은 곳이었다.", "q2": " "},
                    {"agent": 1, "q1": "", "q2": "없었다."}]
    rec["usage"]["calls"] = 6 + 4
    v = village_values(rec)
    assert v["n_invalid"] == 3 and v["invalid_rate"] == pytest.approx(3 / 10)
