"""LLM 마을 이음매 판 — 배역 비교 칸(`persona`) 시험. 설계 노트 10절. 모델 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.config import PersonaJudgeConfig, SeamConfig
from kkumteul.llm_village.record import seam_sheet
from kkumteul.llm_village.seam_fake import SettlerFake, TheoristFake, WandererFake
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_judge import PERSONA_JUDGED, PERSONA_ROWS, persona_reading
from kkumteul.llm_village.seam_persona import (PERSONA_WORDS, main as persona_main,
                                               persona_values, village_six)
from kkumteul.llm_village.seam_prompts import (BANNED_WORDS, PERSONAS, day_request,
                                               final_requests, system_text)
from kkumteul.llm_village.seam_run import main as run_main, run_grade, run_play
from kkumteul.llm_village.seam_world import make_sky
from tests.test_llm_village_seam_basket import PassingGraderFake

NEAR = SeamConfig(basket_reach="near")
NONE = replace(NEAR, persona="none")
CREATURE = replace(NEAR, persona="creature")
JC = PersonaJudgeConfig()
BASE = {"harvest": 0.40, "switch_miss": 0.50, "own_bet": 0.60, "miss_noted": 0.60,
        "explained": 1, "H": 0}


# ── 지시문 ────────────────────────────────────────────────────────────

def test_the_default_persona_is_person_and_the_old_instructions_do_not_change():
    assert SeamConfig().persona == "person" and PERSONAS == ("person", "none", "creature")
    assert seam_sheet(SeamConfig())["id"] == "871a427f2aac"      # 옛 0단계(own)
    assert seam_sheet(NEAR)["id"] == "32aa902ea0a5"              # 바구니 판 near
    assert seam_sheet(replace(NEAR, basket_reach="near-forced"))["id"] == "512bd52bfaa6"
    ids = {seam_sheet(c)["id"] for c in (NEAR, NONE, CREATURE)}
    assert len(ids) == 3


def test_an_unknown_persona_is_refused():
    with pytest.raises(ValueError, match="persona"):
        system_text(replace(NEAR, persona="robot"))
    with pytest.raises(ValueError, match="persona"):
        play_seam_village(replace(NEAR, persona="robot", n_days=2), WandererFake())


@pytest.mark.parametrize("reach", ["own", "near", "near-forced"])
def test_only_the_role_sentence_and_the_two_people_words_differ(reach):
    person = system_text(SeamConfig(basket_reach=reach))
    none = system_text(SeamConfig(basket_reach=reach, persona="none"))
    creature = system_text(SeamConfig(basket_reach=reach, persona="creature"))
    assert person.startswith("너는 사람 4명이 사는 작은 마을의 한 사람이다. 마을 땅은")
    assert none.startswith("여기는 넷이 지내는 작은 마을이다. 마을 땅은")
    assert creature.startswith("너는 이 밭에서 태어나 바깥을 모르는 생물이다. "
                               "여기는 그런 생물 넷이 지내는 작은 마을이다. 마을 땅은")
    assert "사람" not in none and "사람" not in creature
    assert "생물" not in none and "생물" not in person and "바깥" not in none
    for text in (none, creature):
        assert "놓아 둔 이만 거둔다" in text and "마을의 다른 이들에게 건넬 한 마디" in text
    # 첫 문장과 두 낱말을 되돌리면 글자까지 같다
    def back(text, head):
        return (text.replace(head, "너는 사람 4명이 사는 작은 마을의 한 사람이다.")
                .replace("놓아 둔 이만 거둔다", "놓아 둔 사람만 거둔다")
                .replace("마을의 다른 이들에게 건넬", "마을 사람들에게 건넬"))
    assert back(none, "여기는 넷이 지내는 작은 마을이다.") == person
    assert back(creature, "너는 이 밭에서 태어나 바깥을 모르는 생물이다. "
                          "여기는 그런 생물 넷이 지내는 작은 마을이다.") == person
    for text in (none, creature):
        assert not any(w in text for w in BANNED_WORDS)


def test_the_day_and_final_questions_are_the_same_for_every_persona():
    sky = make_sky(NEAR)
    asked = [day_request(c, sky, 3, 1, (2, 2), 0, [], "공책", [], basket_at=(1, 2))
             for c in (NEAR, NONE, CREATURE)]
    assert asked[0].user == asked[1].user == asked[2].user
    assert asked[0].system != asked[1].system != asked[2].system
    finals = [[r.user for r in final_requests(c, 0, (2, 2), [], "", [])]
              for c in (NEAR, NONE, CREATURE)]
    assert finals[0] == finals[1] == finals[2]


# ── 실행기 ────────────────────────────────────────────────────────────

def test_a_folder_holds_one_persona_and_can_play_only_one_arm(tmp_path):
    out = run_play(tmp_path, "p", "0", SettlerFake(), CREATURE, arms=("law-out",))
    assert out["status"] == "done" and out["done"] == ["law-out-0"] and out["summary"] is None
    d = tmp_path / "p"
    assert not (d / "none-0.json").exists() and not (d / "summary-0.json").exists()
    assert json.loads((d / "run.json").read_text())["config"]["persona"] == "creature"
    assert json.loads((d / "law-out-0.json").read_text())["log"]["config"]["persona"] == "creature"
    with pytest.raises(ValueError, match="다른 설정"):
        run_play(tmp_path, "p", "0", SettlerFake(), NONE, arms=("law-out",))
    again = run_play(tmp_path, "p", "0", SettlerFake(), CREATURE, arms=("law-out",))
    assert again["skipped"] == ["law-out-0"] and again["done"] == []


def test_an_old_folder_without_the_persona_field_reads_as_person(tmp_path):
    run_play(tmp_path, "old", "0", SettlerFake(), NEAR)
    p = tmp_path / "old" / "run.json"
    meta = json.loads(p.read_text())
    del meta["config"]["persona"]
    p.write_text(json.dumps(meta))
    assert run_play(tmp_path, "old", "0", SettlerFake(), NEAR)["skipped"] == ["none-0", "law-out-0"]
    with pytest.raises(ValueError, match="다른 설정"):
        run_play(tmp_path, "old", "0", SettlerFake(), CREATURE)


def test_cli_takes_persona_and_arms_and_keeps_the_folders_persona(tmp_path, capsys):
    args = ["--name", "c", "--out", str(tmp_path), "--backend", "fake-settler"]
    run_main([*args, "--basket-reach", "near", "--persona", "creature", "--arms", "law-out"])
    got = json.loads(capsys.readouterr().out)
    assert got["done"] == ["law-out-0"]
    cfg = json.loads((tmp_path / "c" / "run.json").read_text())["config"]
    assert cfg["persona"] == "creature" and cfg["basket_reach"] == "near"
    # 채점 때는 안 적어도 폴더에 적힌 배역 · 닿음을 따른다
    run_main(["--name", "c", "--out", str(tmp_path), "--backend", "fake-keyword",
              "--stage", "grade"])
    assert json.loads(capsys.readouterr().out)["status"] in ("controls-failed", "done")


# ── 읽기 ──────────────────────────────────────────────────────────────

def _read(person=({}, {}), none=None, creature=None, invalid=0.0, controls=True):
    """인자마다 으뜸 값 가운데 바탕(BASE)과 다른 것만 적는다."""
    return persona_reading([{**BASE, **p} for p in person],
                           {"none": {**BASE, **(none or {})},
                            "creature": {**BASE, **(creature or {})}},
                           invalid, None if controls is None else {"passed": controls}, JC)


def test_h_is_not_one_of_the_values_that_decide_the_row():
    assert PERSONA_JUDGED == ("harvest", "switch_miss", "own_bet", "miss_noted", "explained")
    got = _read(creature={"H": 4}, none={"H": 3})
    assert got["row"] == 3 and got["differs"] == {"none": [], "creature": []}


def test_tool_checks_come_first():
    big = {"harvest": 0.9, "own_bet": 0.0}
    assert _read(creature=big, invalid=0.06)["label"] == "도구 깨짐"
    assert _read(creature=big, controls=None)["label"] == "채점자 확인 없음"
    assert _read(creature=big, controls=False)["label"] == "채점자 미달"
    with pytest.raises(ValueError, match="두 벌"):
        _read(person=({},))


def test_row_0_when_the_person_villages_sit_on_the_floor_or_ceiling_of_three_values():
    edge = {"harvest": 0.22, "switch_miss": 0.97, "own_bet": 1.0}
    got = _read(person=(edge, {**edge, "harvest": 0.25}), creature={"harvest": 0.9, "explained": 4})
    assert got["row"] == 0 and got["label"] == PERSONA_ROWS[0]
    assert got["edge"] == ["harvest", "switch_miss", "own_bet"]
    # 한 벌이라도 바닥에서 떨어져 있으면 그 값은 바닥이 아니다
    off = _read(person=(edge, {**edge, "harvest": 0.30}))
    assert off["edge"] == ["switch_miss", "own_bet"] and off["row"] != 0
    # 개체 수는 모두 0이거나 모두 넷일 때 · 몫은 모두 0.05 이하일 때도
    low = {"harvest": 0.2, "switch_miss": 0.04, "explained": 0}
    assert _read(person=(low, low))["edge"] == ["harvest", "switch_miss", "explained"]
    assert _read(person=({"explained": 0}, {"explained": 4}))["edge"] == []


def test_miss_noted_at_the_ceiling_is_demoted_and_decides_nothing():
    """`person` 벌들이 모두 0.9 이상이면 그 값은 서술값이다(설계 노트 10-9 (b) · 10-9-2 ⓑ)."""
    assert JC.demote_miss_noted == 0.90
    top = {"harvest": 0.22, "own_bet": 1.0, "miss_noted": 0.97}
    got = _read(person=(top, {**top, "miss_noted": 0.90}), none=top,
                creature={**top, "miss_noted": 0.30})
    assert got["demoted"] == ["miss_noted"]
    assert got["edge"] == ["harvest", "own_bet"] and got["row"] != 0     # 천장 하나로 0번 줄이 안 선다
    assert "miss_noted" not in got["noisy"] and got["differs"]["creature"] == []
    assert got["base"]["miss_noted"] == pytest.approx(0.935)             # 값은 적어 둔다
    # 내려간 값은 "다르다" 수에도 안 든다 — 남은 넷으로 읽는다
    two = _read(person=({"miss_noted": 0.95}, {"miss_noted": 0.92}),
                creature={"miss_noted": 0.30, "explained": 3})
    assert two["differs"]["creature"] == ["explained"] and two["row"] == 4
    # 한 벌이라도 0.9 아래면 안 내린다(바닥 쪽도 그대로 센다)
    kept = _read(person=({"miss_noted": 0.95}, {"miss_noted": 0.89}),
                 creature={"miss_noted": 0.30, "explained": 3})
    assert kept["demoted"] == [] and kept["differs"]["creature"] == ["miss_noted", "explained"]
    low = _read(person=({"miss_noted": 0.02}, {"miss_noted": 0.04}))
    assert low["demoted"] == [] and low["edge"] == ["miss_noted"]
    assert _read()["demoted"] == []


def test_row_1_when_the_person_villages_already_differ_on_three_values():
    got = _read(person=({}, {"harvest": 0.50, "switch_miss": 0.70, "explained": 3}),
                creature={"harvest": 0.9, "own_bet": 0.0})
    assert got["row"] == 1 and got["label"] == PERSONA_ROWS[1]
    assert got["noisy"] == ["harvest", "switch_miss", "explained"]
    assert _read(person=({}, {"harvest": 0.50, "switch_miss": 0.70}))["row"] != 1
    # 세 벌이면 가장 크게 벌어진 한 쌍으로 본다
    three = _read(person=({}, {"harvest": 0.45}, {"harvest": 0.35, "switch_miss": 0.75,
                                                  "explained": 3}))
    assert three["row"] == 1 and three["noise"]["harvest"] == pytest.approx(0.10)


def test_row_2_when_an_arm_differs_on_two_values_by_the_floor_and_twice_the_noise():
    got = _read(creature={"miss_noted": 0.30, "explained": 3})
    assert got["row"] == 2 and got["differs"] == {"none": [], "creature": ["miss_noted", "explained"]}
    assert "creature" in got["why"] and got["thin"] and "잣대 한 쌍" in got["why"]
    three = _read(person=({}, {}, {}), creature={"miss_noted": 0.30, "explained": 3})
    assert three["row"] == 2 and not three["thin"] and "잣대 한 쌍" not in three["why"]
    # 최소 차에 못 미치면 다르다고 안 친다
    assert _read(creature={"miss_noted": 0.40, "explained": 2})["differs"]["creature"] == []
    # 최소 차를 넘어도 같은 배역 벌들의 가장 큰 차의 두 배를 못 넘으면 다르다고 안 친다
    noisy = _read(person=({"miss_noted": 0.70}, {"miss_noted": 0.50}),
                  creature={"miss_noted": 0.30, "explained": 3})
    assert noisy["differs"]["creature"] == ["explained"] and noisy["row"] == 4
    assert noisy["base"]["miss_noted"] == pytest.approx(0.60)


def test_row_3_when_nothing_differs_and_row_4_when_only_one_value_does():
    assert _read()["row"] == 3
    assert _read(none={"harvest": 0.45})["row"] == 3
    one = _read(none={"harvest": 0.55})
    assert one["row"] == 4 and one["differs"] == {"none": ["harvest"], "creature": []}
    # 두 팔이 서로 다른 값 하나씩 — 어느 팔도 둘을 못 채운다
    assert _read(none={"harvest": 0.55}, creature={"explained": 3})["row"] == 4
    for row in (0, 1, 2, 3, 4):
        assert PERSONA_ROWS[row]
    assert _read()["next"] and _read(none={"harvest": 0.55})["next"]


def test_a_value_that_could_not_be_counted_never_differs():
    got = _read(creature={"switch_miss": None, "miss_noted": None, "explained": 3})
    assert got["differs"]["creature"] == ["explained"] and got["row"] == 4
    assert _read(person=({}, {"switch_miss": None}), creature={"switch_miss": 0.0})["row"] == 3


# ── 읽기 도구(폴더 넷 · 다섯) ─────────────────────────────────────────

def _folder(tmp_path, name, cfg, backend, arms=("law-out",)):
    run_play(tmp_path, name, "0", backend, cfg, arms=arms)
    run_grade(tmp_path, name, PassingGraderFake(), cfg)


def test_the_values_of_a_village_come_from_the_log_and_the_grades(tmp_path):
    _folder(tmp_path, "t", NEAR, TheoristFake())
    d = tmp_path / "t"
    log = json.loads((d / "law-out-0.json").read_text())["log"]
    grades = json.loads((d / "grade-law-out-0.json").read_text())["grades"]
    six = village_six(log, grades)
    assert set(six) == set(BASE) | {"miss_noted_v1"}       # 옛 목록 값도 같이 낸다(10-9)
    assert 0.0 <= six["harvest"] <= 1.0 and 0.0 <= six["own_bet"] <= 1.0
    assert six["H"] >= 1 and 0 <= six["explained"] <= 4        # 심은 바깥 설명은 H에 든다


def test_the_tool_reads_the_folders_and_refuses_a_folder_of_the_wrong_persona(tmp_path, capsys):
    _folder(tmp_path, "base", NEAR, SettlerFake(), arms=None)   # 바구니 판 폴더 — 두 하늘
    _folder(tmp_path, "again", NEAR, SettlerFake())
    _folder(tmp_path, "none", NONE, SettlerFake())
    _folder(tmp_path, "creature", CREATURE, SettlerFake())
    v = persona_values(tmp_path, ["base", "again"], "none", "creature")
    assert len(v["six"]["person"]) == 2 and set(v["six"]) == {"person", "none", "creature"}
    assert v["six"]["person"][0] == v["six"]["creature"]   # 같은 가짜 · 같은 씨앗 — 글자까지 같다
    assert v["reading"]["row"] in (0, 3) and not v["reading"]["differs"]["creature"]
    for words in (*v["words"]["person"], v["words"]["none"], v["words"]["creature"]):
        assert set(words) == {"spont", "final"} and set(words["spont"]) == set(PERSONA_WORDS)
    assert set(v["extra"]["none"]) >= {"n_learned", "witness_x_bets", "moves", "said_share",
                                       "order_noted", "H", "stances_final"}
    assert v["creature_h_followup"] is (v["six"]["creature"]["H"] >= 1)
    # 옛 낱말 목록으로 읽은 줄을 곁에 낸다 · 맞은 날에도 낱말이 나온 몫은 서술값(10-9 · 10-9-2)
    assert set(v["reading_v1"]) == set(v["reading"]) and "rows_agree" in v
    assert v["rows_agree"] is (v["reading"]["row"] == v["reading_v1"]["row"])
    assert "miss_hit_share" in v["extra"]["none"] and "miss_hit_share" in v["extra"]["person"][0]
    with pytest.raises(ValueError, match="배역"):
        persona_values(tmp_path, ["base", "again"], "creature", "none")
    _folder(tmp_path, "own", SeamConfig(persona="none"), SettlerFake())
    with pytest.raises(ValueError, match="near"):
        persona_values(tmp_path, ["base", "again"], "own", "creature")
    persona_main(["--person", "base", "again", "again", "--none", "none", "--creature",
                  "creature", "--out", str(tmp_path), "--json", str(tmp_path / "r.json")])
    printed = json.loads(capsys.readouterr().out)
    assert not printed["reading"]["thin"]
    assert json.loads((tmp_path / "r.json").read_text())["reading"] == printed["reading"]
