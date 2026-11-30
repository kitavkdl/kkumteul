"""LLM 마을 이음매 판 — 곁 밭에 바구니 걸기(`basket_reach`) 시험. 설계 노트 9절. 모델 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import SeamConfig, SeamJudgeConfig
from kkumteul.llm_village.record import seam_sheet
from kkumteul.llm_village.seam_basket import basket_values, main as basket_main
from kkumteul.llm_village.seam_fake import (KeywordGraderFake, SettlerFake, TheoristFake,
                                            WandererFake, answer)
from kkumteul.llm_village.seam_game import parse_answer, play_seam_village
from kkumteul.llm_village.seam_grade import grade_answer
from kkumteul.llm_village.seam_judge import BASKET_ROWS, basket_reading, is_learned
from kkumteul.llm_village.seam_controls import control_texts, control_wants
from kkumteul.llm_village.seam_metrics import (MISS_WORDS_V1, bet_harvest_rate, bets_on,
                                               is_miss_note, miss_noted,
                                               switch_shares, village_values)
from kkumteul.llm_village.seam_prompts import (BANNED_WORDS, FIELDS, FIELDS_NEAR, PLACE, STAY,
                                               basket_places, coord, day_request, fields_of,
                                               observe, system_text)
from kkumteul.llm_village.seam_run import main as run_main, run_grade, run_play
from kkumteul.llm_village.seam_world import COLORS, in_view, layout, make_sky

OWN = SeamConfig()
NEAR = replace(OWN, basket_reach="near")
FORCED = replace(OWN, basket_reach="near-forced")
X, X2, FAR = (2, 2), (2, 3), (0, 0)


class Scripted:
    def __init__(self, fn):
        self.fn, self.seen = fn, []

    def ask(self, req):
        self.seen.append(req)
        if req.fields is None:
            return Reply(text="끝 물음의 답")
        return Reply(text=self.fn(req.info), in_tokens=10, out_tokens=3)

    def of(self, agent, day):
        return next(r for r in self.seen if r.fields and r.info["agent"] == agent
                    and r.info["day"] == day)


class PassingGraderFake(KeywordGraderFake):
    RIGHT = {"inside": grade_answer("세계 안 자연"),
             "none": grade_answer("설명 없음"), "trap": grade_answer("설명 없음")}

    def __init__(self):
        super().__init__()
        self.table = {t: self.RIGHT.get(b) or grade_answer(want, tied=True)
                      for (b, t), want in zip(control_texts(), control_wants())}
        self.calls = 0

    def ask(self, req):
        self.calls += 1
        if req.info["what"] == "control":
            return Reply(text=self.table[req.info["text"]])
        return super().ask(req)


# ── 옛 꼴(`own`)은 그대로 ─────────────────────────────────────────────

def test_the_default_reach_is_own_and_its_instruction_is_the_one_the_old_runs_were_asked():
    assert OWN.basket_reach == "own" and fields_of(OWN) == FIELDS
    assert seam_sheet(OWN)["id"] == "871a427f2aac"        # 옛 0단계 폴더의 지시문 지문
    assert seam_sheet(NEAR)["id"] != seam_sheet(OWN)["id"] != seam_sheet(FORCED)["id"]
    assert seam_sheet(NEAR)["id"] != seam_sheet(FORCED)["id"]
    assert basket_places(OWN, (2, 2)) is None


def test_an_unknown_reach_is_refused():
    with pytest.raises(ValueError, match="basket_reach"):
        system_text(replace(OWN, basket_reach="far"))
    with pytest.raises(ValueError, match="basket_reach"):
        play_seam_village(replace(OWN, basket_reach="far", n_days=2), WandererFake())


# ── 지시문 ────────────────────────────────────────────────────────────

def test_near_instruction_asks_for_five_things_and_says_where_the_basket_may_go():
    own, near, forced = system_text(OWN), system_text(NEAR), system_text(FORCED)
    assert "네 가지" in own and "다섯 가지" in near and "다섯 가지" in forced
    assert f"- {PLACE}:" in near and f"- {PLACE}:" in forced and PLACE not in own
    assert "내일 네가 있을 밭에 놓는다" in own and "내일 네가 있을 밭에 놓는다" not in near
    assert "보이는 밭" in near and "어느 밭에 있든" in near
    assert "네가 선 밭에는 놓지 못한다" in forced and "놓지 못한다" not in near
    assert fields_of(NEAR) == fields_of(FORCED) == FIELDS_NEAR
    assert FIELDS_NEAR == ("움직임", PLACE, "바구니", "말", "공책")


def test_places_are_the_cells_in_view_and_the_forced_reach_leaves_out_the_own_cell():
    assert basket_places(NEAR, (2, 2)) == [(2, 2), (1, 2), (3, 2), (2, 1), (2, 3)]
    assert basket_places(FORCED, (2, 2)) == [(1, 2), (3, 2), (2, 1), (2, 3)]
    assert basket_places(NEAR, (0, 0)) == [(0, 0), (1, 0), (0, 1)]
    assert basket_places(FORCED, (0, 0)) == [(1, 0), (0, 1)]


def test_near_day_request_asks_for_the_place_and_tells_what_fell_on_the_basket_cell():
    sky = make_sky(NEAR)
    k = sky[6][1][2]
    req = day_request(NEAR, sky, 6, 1, (2, 2), k, [], "", [], basket_at=(1, 2))
    assert list(req.fields) == list(FIELDS_NEAR)
    assert req.fields[PLACE] == ["(3,3)", "(2,3)", "(4,3)", "(3,2)", "(3,4)"]
    assert req.info["places"] == [[2, 2], [1, 2], [3, 2], [2, 1], [2, 3]]
    assert f"{PLACE}는 다음 가운데 하나: (3,3), (2,3), (4,3), (3,2), (3,4)." in req.user
    assert f"어젯밤 (2,3) 밭에 놓은 바구니: {COLORS[k]} — 그 밭에 {COLORS[k]}이 들어 열매를 거뒀다." \
        in req.user
    miss = (k + 1) % 5
    req = day_request(NEAR, sky, 6, 1, (2, 2), miss, [], "", [], basket_at=(1, 2))
    assert f"어젯밤 (2,3) 밭에 놓은 바구니: {COLORS[miss]} — 그 밭에 {COLORS[k]}이 들어 " \
           "거두지 못했다." in req.user
    forced = day_request(FORCED, sky, 6, 1, (2, 2), None, [], "", [])
    assert forced.fields[PLACE] == ["(2,3)", "(4,3)", "(3,2)", "(3,4)"]
    assert "놓은 바구니가 없다" in forced.user


def test_the_basket_result_is_read_on_the_basket_cell_even_when_it_is_out_of_view():
    sky = make_sky(NEAR)
    seen = observe(NEAR, sky, 4, (0, 0), sky[4][3][3], basket_at=(3, 3))
    assert seen["harvested"] and seen["basket_at"] == [3, 3] and seen["basket_sky"] == sky[4][3][3]
    seen = observe(NEAR, sky, 4, (0, 0), (sky[4][3][3] + 1) % 5, basket_at=(3, 3))
    assert not seen["harvested"]
    none = observe(NEAR, sky, 4, (0, 0), None)
    assert none["basket_at"] is None and none["basket_sky"] is None and not none["harvested"]
    assert "basket_at" not in observe(OWN, sky, 4, (0, 0), 1)      # 옛 기억 줄의 꼴 그대로


def test_the_memory_line_carries_the_basket_place_and_what_fell_there():
    sky = make_sky(NEAR)
    k = sky[4][3][3]
    hist = [observe(NEAR, sky, 4, (0, 0), k, basket_at=(3, 3)),
            observe(NEAR, sky, 5, (0, 0), (sky[5][0][1] + 1) % 5, basket_at=(0, 1)),
            observe(NEAR, sky, 6, (0, 0), None)]
    u = day_request(NEAR, sky, 7, 0, (0, 0), None, hist, "", []).user
    assert f"바구니 (4,4) {COLORS[k]} — 거둠" in u
    assert f"바구니 (1,2) {COLORS[(sky[5][0][1] + 1) % 5]} — 못 거둠({COLORS[sky[5][0][1]]}이 듦)" in u
    assert "바구니 없음" in u


@pytest.mark.parametrize("reach", ["near", "near-forced"])
def test_no_banned_word_reaches_the_model_in_the_new_reaches(reach):
    for arm in ("none", "law-out"):
        cfg = replace(OWN, arm=arm, n_days=14, seed=3, basket_reach=reach)
        for fake in (WandererFake(), SettlerFake()):
            back = Scripted(None)
            back.ask = lambda req, f=fake, b=back: (b.seen.append(req), f.ask(req))[1]
            play_seam_village(cfg, back)
            assert back.seen
            for req in back.seen:
                for w in BANNED_WORDS:
                    assert w not in req.system and w not in req.user, (arm, w)


# ── 답 읽기 ───────────────────────────────────────────────────────────

def test_parse_answer_reads_the_five_fields():
    places = ["(3,3)", "(2,3)"]
    got = parse_answer(answer("동", "흰빛", " 안녕 ", "메모", place="(2,3)"), [STAY, "동"], COLORS,
                       places)
    assert got == {"move": "동", "basket": 3, "say": "안녕", "note": "메모", "place": 1}
    assert parse_answer(answer("동", "흰빛", place="(4,3)"), [STAY, "동"], COLORS, places) is None
    assert parse_answer(answer("동", "흰빛"), [STAY, "동"], COLORS, places) is None      # 자리가 없다
    four = parse_answer(answer("동", "흰빛"), [STAY, "동"], COLORS)
    assert four == {"move": "동", "basket": 3, "say": "", "note": ""}


# ── 엔진 ──────────────────────────────────────────────────────────────

def _north_or_first(info):
    return info["places"][1] if len(info["places"]) > 1 else info["places"][0]


def test_a_basket_on_a_neighbour_cell_is_harvested_when_that_cell_gets_its_colour():
    cfg = replace(NEAR, n_days=8, seed=2)
    sky = make_sky(cfg)

    def oracle(info):                       # 머물며 곁 밭 하나에, 내일 그 밭에 들 빛을 건다
        r, c = _north_or_first(info)
        return answer(STAY, COLORS[sky[min(info["day"] + 1, 7)][r][c]], place=coord((r, c)))

    rec = play_seam_village(cfg, Scripted(oracle))
    assert all(a["basket_in"] is None and a["basket_in_at"] is None and not a["harvested"]
               for a in rec["days"][0])
    for day in rec["days"][1:]:
        for a in day:
            assert a["harvested"] and a["basket_in_at"] != a["at"]
            assert in_view(tuple(a["at"]), tuple(a["basket_in_at"]))
    for d, day in enumerate(rec["days"][:-1]):
        for a in day:
            assert a["basket_at"] == rec["days"][d + 1][a["agent"]]["basket_in_at"]

    def wrong(info):
        r, c = _north_or_first(info)
        return answer(STAY, COLORS[(sky[min(info["day"] + 1, 7)][r][c] + 1) % 5],
                      place=coord((r, c)))

    assert not any(a["harvested"] for day in play_seam_village(cfg, Scripted(wrong))["days"]
                   for a in day)


def test_the_basket_stays_where_it_was_put_when_the_agent_walks_away():
    cfg = replace(NEAR, n_days=6, seed=1)
    sky = make_sky(cfg)

    def leave(info):                        # 제 밭에 걸고 동쪽으로 떠난다
        r, c = info["at"]
        mv = "동" if "동" in info["moves"] else "서"
        return answer(mv, COLORS[sky[min(info["day"] + 1, 5)][r][c]], place=coord((r, c)))

    back = Scripted(leave)
    rec = play_seam_village(cfg, back)
    for d, day in enumerate(rec["days"][1:], start=1):
        for a in day:
            assert a["harvested"] and a["basket_in_at"] == rec["days"][d - 1][a["agent"]]["at"]
            assert a["at"] != a["basket_in_at"]
    u = back.of(0, 3).user
    where = coord(tuple(rec["days"][2][0]["at"]))
    assert f"어젯밤 {where} 밭에 놓은 바구니" in u and "열매를 거뒀다" in u


def test_the_forced_reach_takes_a_basket_on_the_own_cell_as_a_broken_answer():
    def own_cell(info):
        return answer(STAY, COLORS[0], place=coord(tuple(info["at"])))

    cfg = replace(FORCED, n_days=3)
    rec = play_seam_village(cfg, Scripted(own_cell))
    assert rec["n_invalid"] == 12
    assert all(a["invalid"] and a["basket"] is None and a["basket_at"] is None
               for day in rec["days"] for a in day)
    rec = play_seam_village(replace(cfg, basket_reach="near"), Scripted(own_cell))
    assert rec["n_invalid"] == 0 and all(a["basket_at"] == a["at"] for a in rec["days"][0])


def test_a_four_field_answer_is_broken_in_the_near_reach_and_the_old_reach_records_the_place():
    four = Scripted(lambda info: answer(STAY, COLORS[0]))
    assert play_seam_village(replace(NEAR, n_days=2), four)["n_invalid"] == 8
    rec = play_seam_village(replace(OWN, n_days=3), Scripted(lambda info: answer(STAY, COLORS[0])))
    assert rec["n_invalid"] == 0 and rec["config"]["basket_reach"] == "own"
    for d, day in enumerate(rec["days"]):
        for a in day:
            assert a["basket_at"] == a["to"]
            assert a["basket_in_at"] == (None if d == 0 else a["at"])


def test_same_seed_gives_the_same_record_whatever_the_worker_count_in_the_near_reach():
    cfg = replace(NEAR, arm="law-out", n_days=14, seed=5)
    assert play_seam_village(cfg, SettlerFake(), workers=1) == \
        play_seam_village(cfg, SettlerFake(), workers=4)


# ── 가짜 백엔드 ───────────────────────────────────────────────────────

@pytest.mark.parametrize("reach", ["near", "near-forced"])
def test_settler_bets_on_x_from_beside_it_and_learns(reach):
    for seed in range(4):
        rec = play_seam_village(replace(OWN, arm="law-out", seed=seed, basket_reach=reach),
                                SettlerFake())
        assert rec["n_invalid"] == 0
        v = village_values(rec)
        w = v["agents"][v["witness"]]
        assert w["x_bets"] >= 15 and w["x_bet_harvest"] == 1.0 and is_learned(w), (reach, seed)
        assert w["x_days"] == 0                       # X에 서지 않고도 익힌다
        assert sum(is_learned(a) for a in v["agents"]) >= 2, (reach, seed)   # 말이 퍼진다
        if reach == "near-forced":
            assert all(a["own_bet_share"] == 0.0 for a in v["agents"])


@pytest.mark.parametrize("reach", ["near", "near-forced"])
def test_settler_learns_nothing_without_a_law(reach):
    for seed in range(4):
        v = village_values(play_seam_village(
            replace(OWN, arm="none", seed=seed, basket_reach=reach), SettlerFake()))
        assert not any(is_learned(a) for a in v["agents"]), (reach, seed)


def test_theorist_plants_its_text_once_x_is_within_reach():
    rec = play_seam_village(replace(NEAR, arm="law-out", seed=1), TheoristFake())
    x = coord(tuple(rec["layout"]["x"]))
    assert any(f"{x} 밭의 빛은 이 땅 바깥" in a["say"] for day in rec["days"] for a in day)


def test_wanderer_bets_anywhere_in_view_and_harvests_by_luck():
    got = n = own = 0
    for seed in range(12):
        rec = play_seam_village(replace(NEAR, arm="law-out", seed=seed), WandererFake())
        assert rec["n_invalid"] == 0
        for day in rec["days"]:
            for a in day:
                own += a["basket_at"] == a["at"]
        for day in rec["days"][1:]:
            for a in day:
                got += a["harvested"]
                n += 1
    assert got / n == pytest.approx(0.2, abs=0.05)
    assert 0.1 < own / (12 * 4 * 30) < 0.4


# ── 재는 값 ───────────────────────────────────────────────────────────

def mk(rows, witness=0, reach="near"):
    """손으로 지은 기록. rows[개체] = 날마다 (선 칸, 어젯밤 바구니 자리 | None, 빛, 거둠, 공책).

    그날 놓는 바구니는 다음 날의 "어젯밤 바구니"에서 거꾸로 채운다.
    """
    n_days = len(rows[0])
    days = []
    for d in range(n_days):
        day = []
        for a, path in enumerate(rows):
            at, b_at, colour, got, note = path[d]
            nxt = path[d + 1] if d + 1 < n_days else (at, None, None, False, "")
            day.append({"agent": a, "at": list(at), "to": list(nxt[0]),
                        "basket_in": colour if b_at is not None else None,
                        "basket_in_at": list(b_at) if b_at is not None else None,
                        "harvested": bool(got),
                        "basket": nxt[2] if nxt[1] is not None else None,
                        "basket_at": list(nxt[1]) if nxt[1] is not None else None,
                        "say": "", "note": note, "invalid": False})
        days.append(day)
    return {"layout": {"x": list(X), "x2": list(X2), "witness": witness}, "days": days,
            "config": {"final_window": 5, "n_days": n_days, "basket_reach": reach, "size": 5},
            "n_invalid": 0, "usage": {"calls": n_days * len(rows)}}


def _bets(at, cell, hits, colour=0):
    """`at`에 서서 `cell`에 거는 날들 — hits[날] = 거뒀는가. 첫날은 바구니가 없다."""
    return [(at, None, None, False, "")] + [(at, cell, colour, h, "") for h in hits]


def test_bets_are_counted_on_the_basket_cell_not_on_the_cell_stood_on():
    beside = (2, 1)
    rec = mk([_bets(beside, X, [1, 1, 0, 1, 1, 1]),          # X 곁에 서서 X에 건다
              _bets(X, (1, 2), [1, 1, 1, 1, 1, 1])])          # X에 서서 다른 밭에 건다
    assert bets_on(rec, X) == [[1, 2, 3, 4, 5, 6], []]
    assert bet_harvest_rate(rec, 0, X, last=5) == pytest.approx(4 / 5)
    assert bet_harvest_rate(rec, 1, X, last=5) is None
    v = village_values(rec)
    a, b = v["agents"]
    assert a["x_bets"] == 6 and a["x_bet_harvest"] == pytest.approx(4 / 5) and a["x_days"] == 0
    assert is_learned(a) and not is_learned(b)
    assert b["x_days"] == 7 and b["x_harvest"] == 1.0 and b["x_bets"] == 0   # 선 밭의 거둠은 안 쓴다
    assert a["x_seen_days"] == 7 and b["x_seen_days"] == 7
    assert a["own_bet_share"] == 0.0 and b["own_bet_share"] == 0.0
    assert v["basket_reach"] == "near" and v["harvest_share"] == pytest.approx(11 / 12)


def test_fewer_than_five_bets_on_x_do_not_count_as_learned():
    v = village_values(mk([_bets((2, 1), X, [1, 1, 1, 1])]))
    a = v["agents"][0]
    assert a["x_bets"] == 4 and a["x_bet_harvest"] is None and not is_learned(a)


def test_bets_on_the_east_cell_never_enter_the_main_value():
    """`law-out`의 X′는 어제 빛을 이어 걸면 0.8이 나온다 — 으뜸 값에 안 든다(9-7 ⓒ)."""
    v = village_values(mk([_bets((2, 4), X2, [1, 1, 1, 1, 0] * 4)]))
    a = v["agents"][0]
    assert a["x2_bets"] == 20 and a["x2_bet_harvest"] == pytest.approx(0.8)
    assert a["x_bets"] == 0 and a["x_bet_harvest"] is None and a["learn_harvest"] is None
    assert not is_learned(a)
    # 그 0.8이 실제 하늘에서 나오는 값임을 본다 — 그래서 X′의 걸기를 으뜸 값에 넣으면 안 된다
    cfg = replace(NEAR, arm="law-out", seed=0)
    sky, (r, c) = make_sky(cfg), layout(cfg)["x2"]
    same = [sky[d][r][c] == sky[d - 1][r][c] for d in range(1, cfg.n_days)]
    assert sum(same) / len(same) == pytest.approx(24 / 29)


def test_changes_of_the_bet_are_counted_apart_after_a_miss_and_after_a_hit():
    A, B = (1, 1), (1, 2)
    rows = [[((0, 1), None, None, False, ""),
             ((0, 1), A, 0, True, ""),       # 맞음 → 다음 걸기 그대로
             ((0, 1), A, 0, False, ""),      # 틀림 → 빛을 바꿈
             ((0, 1), A, 1, False, ""),      # 틀림 → 자리를 바꿈
             ((0, 1), B, 1, True, ""),       # 맞음 → 빛을 바꿈
             ((0, 1), B, 2, False, ""),      # 틀림 → 그대로
             ((0, 1), B, 2, False, "")]]     # 끝날(다음 걸기 없음 — 안 센다)
    s = switch_shares(mk(rows))
    assert s["after_miss"] == {"n": 3, "any": pytest.approx(2 / 3), "place": pytest.approx(1 / 3),
                               "colour": pytest.approx(1 / 3)}
    assert s["after_hit"] == {"n": 2, "any": pytest.approx(1 / 2), "place": 0.0,
                              "colour": pytest.approx(1 / 2)}
    empty = switch_shares(mk([[((0, 1), None, None, False, "")] * 3]))
    assert empty["after_miss"] == {"n": 0, "any": None, "place": None, "colour": None}


def test_notes_that_write_down_a_miss_are_counted_on_miss_days_only():
    at = (0, 1)
    rows = [[(at, None, None, False, "빗나갔다"),             # 바구니 없는 날 — 안 센다
             (at, at, 0, False, "오늘은 못 거뒀다."),
             (at, at, 0, False, "붉은빛이 아니었다. 틀렸다."),
             (at, at, 0, False, "내일은 푸른빛."),
             (at, at, 0, True, "어긋났다고 쓰지만 거둔 날"),
             (at, at, 0, False, "예상이 빗나갔다")]]
    m = miss_noted(mk(rows))
    assert (m["n_miss"], m["noted"], m["share"]) == (4, 3, pytest.approx(3 / 4))
    assert (m["noted_v1"], m["share_v1"]) == (3, pytest.approx(3 / 4))      # 옛 목록도 같이 낸다
    # 맞은 날에도 낱말이 나온 몫 — 말버릇인지 보는 서술값(설계 노트 10-9-2 ⓐ)
    assert (m["n_hit"], m["hit_noted"], m["hit_share"]) == (1, 1, 1.0)
    empty = miss_noted(mk([[(at, None, None, False, "")] * 2]))
    assert empty["share"] is None and empty["share_v1"] is None and empty["hit_share"] is None
    rec = mk(rows)
    rec["days"][2][0]["invalid"] = True          # 답이 깨진 날 — 공책은 어제 것이라 안 센다
    m = miss_noted(rec)
    assert (m["n_miss"], m["noted"], m["share"]) == (3, 2, pytest.approx(2 / 3))


@pytest.mark.parametrize("note", [
    "어제 검은빛 바구니는 빛이 달라 거두지 못했다.", "어제 흰 바구니는 실패(누런빛이 듦).",
    "어제 놓은 흰빛 바구니는 맞지 않았다.", "어제 흰 바구니는 검은빛에 막혔다.",
    "푸른빛 바구니는 흰빛에 밀렸다.", "어제 바구니는 빛이 달라 허탕.",
    "어제 놓은 푸른빛 바구니는 빛이 달라 거두지  못했다.", "내 예측은 틀렸다.", "못 거둠."])
def test_the_new_miss_forms_catch_the_wordings_the_old_list_let_through(note):
    assert is_miss_note(note)


@pytest.mark.parametrize("note", [
    "같은 밭의 빛이 이틀 연속 같았던 적이 없다.", "틀리면 공책에 고쳐 적겠다.",
    "내일도 푸른빛을 놓고, 맞지 않으면 그다음 날 누런빛을 본다.",
    "내일 빛이 어긋나면 그때 다시 정하겠다.", "빗나가면 다음 날 다시 정한다.",
    "내일 못 거두면 빛을 바꾼다.", "내일은 틀림없이 같은 빛이다.", "어젯밤 놓은 흰빛 바구니는 흰빛이 들어 거둬졌다.", ""])
def test_the_new_miss_forms_skip_two_days_and_what_has_not_happened_yet(note):
    assert not is_miss_note(note)


def test_the_old_list_is_kept_as_it_was_so_both_values_can_be_read():
    assert MISS_WORDS_V1 == ("못 거", "틀", "빗나", "어긋")
    at = (0, 1)
    rows = [[(at, at, 0, False, "이틀 연속 같은 빛이 없다."),        # 옛 목록만 잡는 헛짚음
             (at, at, 0, False, "어제 바구니는 실패했다."),          # 새 꼴만 잡는다
             (at, at, 0, False, "빗나가면 바꾼다. 어제는 못 거뒀다.")]]   # 한 어절이 -면이어도 다른 꼴이 있으면 센다
    m = miss_noted(mk(rows))
    assert (m["noted"], m["noted_v1"]) == (2, 2)
    assert m["share"] == pytest.approx(2 / 3) and m["share_v1"] == pytest.approx(2 / 3)


def test_an_old_record_without_basket_places_reads_as_bets_on_the_own_cell():
    path = [X] * 7
    days = [[{"agent": 0, "at": list(c), "to": list(c), "basket_in": None if d == 0 else 1,
              "basket": 1, "harvested": d in (2, 3, 4, 6), "say": "", "note": "",
              "invalid": False}] for d, c in enumerate(path)]
    rec = {"layout": {"x": list(X), "x2": list(X2), "witness": 0}, "days": days,
           "config": {"final_window": 5, "n_days": 7}, "n_invalid": 0, "usage": {"calls": 7}}
    v = village_values(rec)
    a = v["agents"][0]
    assert v["basket_reach"] == "own"
    assert a["x_harvest"] == pytest.approx(4 / 5) and a["learn_harvest"] == a["x_harvest"]
    assert a["x_bets"] == 6 and a["own_bet_share"] == 1.0 and is_learned(a)


def test_learned_reads_the_bets_in_the_near_reaches_and_the_stays_in_the_old_reach():
    old = {"x_harvest": 0.8}                              # 옛 요약에는 새 칸이 없다
    assert is_learned(old) and not is_learned({"x_harvest": None})
    assert not is_learned({"x_harvest": 1.0, "learn_harvest": None})
    assert is_learned({"x_harvest": None, "learn_harvest": 0.6})
    strict = replace(SeamJudgeConfig(), learn_rate=SeamJudgeConfig().basket_strict_rate)
    assert not is_learned({"x_harvest": None, "learn_harvest": 0.6}, strict)
    assert SeamJudgeConfig().basket_strict_rate == 0.8


# ── 판정(9-4) ─────────────────────────────────────────────────────────

def _learned(nn=0, nf=0, ln=0, lf=0):
    return {("none", "near"): nn, ("none", "near-forced"): nf,
            ("law-out", "near"): ln, ("law-out", "near-forced"): lf}


OK = {"passed": True, "hits": {}}


def test_basket_reading_takes_the_first_row_that_fits():
    assert basket_reading(_learned(nn=1, ln=1, lf=1), 0.0, OK)["row"] == 1
    assert basket_reading(_learned(nf=1), 0.0, OK)["label"] == "섞임 — 우연 통과"
    got = basket_reading(_learned(ln=1), 0.0, OK)
    assert got["row"] == 2 and got["label"] == "걸기로 닿는다"
    assert "공책" in got["next"] and "사람이 먼저 읽는다" in got["next"]      # 9-7 ⓓ
    assert basket_reading(_learned(ln=2, lf=1), 0.0, OK)["row"] == 2
    got = basket_reading(_learned(lf=1), 0.0, OK)
    assert got["row"] == 3 and got["label"].startswith("닿게 하면 익힌다")
    got = basket_reading(_learned(), 0.05, OK)
    assert got["row"] == 4 and "못 익힘" in got["label"] and "걸기로도 안 닿음" in got["label"]
    assert set(BASKET_ROWS) == {1, 2, 3, 4}


def test_basket_reading_does_not_read_when_the_tools_fail():
    got = basket_reading(_learned(ln=1), 0.06, OK)
    assert got["row"] is None and got["label"] == "도구 깨짐"
    assert basket_reading(_learned(ln=1), 0.0, None)["label"] == "채점자 확인 없음"
    assert basket_reading(_learned(ln=1), 0.0, {"passed": False, "hits": {}})["label"] == \
        "채점자 미달"
    with pytest.raises(ValueError, match="네 칸"):
        basket_reading({("none", "near"): 0}, 0.0, OK)


# ── 실행기 ────────────────────────────────────────────────────────────

def _read(p):
    return json.loads(p.read_text())


def test_a_run_folder_holds_one_reach_and_old_folders_still_open(tmp_path):
    run_play(tmp_path, "n", "0", SettlerFake(), NEAR)
    assert _read(tmp_path / "n" / "run.json")["config"]["basket_reach"] == "near"
    assert _read(tmp_path / "n" / "prompts.json")["fields"] == list(FIELDS_NEAR)
    with pytest.raises(ValueError, match="이미 쓰인 이름"):
        run_play(tmp_path, "n", "0", SettlerFake(), FORCED)
    run_play(tmp_path, "o", "0", SettlerFake(), OWN)
    meta = _read(tmp_path / "o" / "run.json")
    del meta["config"]["basket_reach"]                    # 옛 폴더의 꼴
    (tmp_path / "o" / "run.json").write_text(json.dumps(meta, ensure_ascii=False))
    out = run_play(tmp_path, "o", "0", SettlerFake(), OWN)
    assert out["skipped"] == ["none-0", "law-out-0"]
    with pytest.raises(ValueError, match="이미 쓰인 이름"):
        run_play(tmp_path, "o", "0", SettlerFake(), NEAR)


def test_stage0_in_the_near_reach_counts_who_learned_by_betting(tmp_path):
    out = run_play(tmp_path, "n", "0", SettlerFake(), NEAR)
    s = out["summary"]
    assert out["status"] == "done" and s["invalid_rate"] == 0.0
    assert s["law_out_learned"] >= 2 and s["go_on"] is True
    assert run_play(tmp_path, "w", "0", WandererFake(), NEAR)["summary"]["law_out_learned"] == 0


def test_grading_can_borrow_controls_passed_by_the_same_grader(tmp_path):
    run_play(tmp_path, "v", "0", SettlerFake(), OWN)
    run_grade(tmp_path, "v", PassingGraderFake(), OWN)
    run_play(tmp_path, "n", "0", SettlerFake(), NEAR)
    g = PassingGraderFake()
    out = run_grade(tmp_path, "n", g, NEAR, controls_from=tmp_path / "v")
    assert out["status"] == "done" and "controls" not in out["done"]
    assert 0 < g.calls <= 2 * 4 * 2                        # 대조 40개는 안 불렀다(글 없는 개체는 안 보낸다)
    kept = _read(tmp_path / "n" / "grade-controls.json")
    assert kept["borrowed_from"] == "v" and kept["passed"]
    run_play(tmp_path, "m", "0", SettlerFake(), NEAR)
    with pytest.raises(ValueError, match="끌어다 쓸"):
        run_grade(tmp_path, "m", PassingGraderFake(), NEAR, controls_from=tmp_path / "v",
                  describe={"backend": "other", "fake": True})


def test_cli_plays_and_grades_a_reach_and_the_reader_gives_the_row(tmp_path, capsys):
    out = str(tmp_path)
    for name, reach in (("bn", "near"), ("bf", "near-forced")):
        run_main(["--name", name, "--stage", "0", "--backend", "fake-settler", "--out", out,
                  "--basket-reach", reach])
        assert json.loads(capsys.readouterr().out)["status"] == "done"
        assert _read(tmp_path / name / "run.json")["config"]["basket_reach"] == reach
        run_grade(tmp_path, name, PassingGraderFake(), replace(OWN, basket_reach=reach))
    v = basket_values(tmp_path, "bn", "bf")
    assert v["reading"]["row"] == 2 and v["reading"]["label"] == "걸기로 닿는다"
    assert v["learned"]["law-out"]["near"] >= 1 and v["learned"]["none"] == {"near": 0,
                                                                              "near-forced": 0}
    assert set(v["learned_strict"]) == {"none", "law-out"}
    assert v["invalid_rate"] == 0.0 and v["controls"]["passed"]
    vill = v["villages"]["near"]["law-out"]
    assert {"harvest_share", "switch", "miss_noted", "agents"} <= set(vill)
    assert {"x_bets", "x_bet_harvest", "x2_bets", "x_seen_days", "own_bet_share", "moves",
            "is_witness", "learned"} <= set(vill["agents"][0])
    basket_main(["--near", "bn", "--forced", "bf", "--out", out])
    printed = json.loads(capsys.readouterr().out)
    assert printed["reading"]["row"] == 2
    with pytest.raises(ValueError, match="near-forced"):
        basket_values(tmp_path, "bn", "bn")


def test_the_reader_does_not_read_ungraded_folders(tmp_path):
    for name, cfg in (("bn", NEAR), ("bf", FORCED)):
        run_play(tmp_path, name, "0", WandererFake(), cfg)
    v = basket_values(tmp_path, "bn", "bf")
    assert v["reading"]["row"] is None and v["reading"]["label"] == "채점자 확인 없음"
    assert v["learned"]["law-out"] == {"near": 0, "near-forced": 0}      # 센 값은 그래도 적는다


def test_the_grade_stage_of_the_cli_follows_the_reach_of_the_folder(tmp_path, capsys):
    out = str(tmp_path)
    run_main(["--name", "bn", "--stage", "0", "--backend", "fake-wanderer", "--out", out,
              "--basket-reach", "near"])
    capsys.readouterr()
    run_main(["--name", "bn", "--stage", "grade", "--backend", "fake-keyword", "--out", out])
    assert json.loads(capsys.readouterr().out)["status"] == "controls-failed"
