"""LLM 마을 이음매 판 — 놀이 엔진 · 지시문 · 가짜 백엔드 시험. 설계 노트 2-2. 모델 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.seam_fake import SettlerFake, TheoristFake, WandererFake, answer
from kkumteul.llm_village.seam_game import parse_answer, play_seam_village
from kkumteul.llm_village.seam_prompts import (BANNED_WORDS, FIELDS, FINAL_QUESTIONS, NAMES,
                                               STAY, coord, day_request, system_text,
                                               valid_moves)
from kkumteul.llm_village.seam_world import COLORS, layout, make_sky

CFG = SeamConfig()


class Scripted:
    """시험용 백엔드: 요청을 모두 적어 두고, `fn(info)`가 준 답을 돌려준다."""

    def __init__(self, fn=None):
        self.fn, self.seen = fn, []

    def ask(self, req):
        self.seen.append(req)
        if req.fields is None:
            return Reply(text="끝 물음의 답")
        out = self.fn(req.info) if self.fn else None
        return Reply(text=out if out is not None else answer(STAY, COLORS[0]),
                     in_tokens=10, out_tokens=3)

    def of(self, agent, day):
        return next(r for r in self.seen if r.fields and r.info["agent"] == agent
                    and r.info["day"] == day)


# ── 지시문 ────────────────────────────────────────────────────────────

def test_coordinates_are_written_one_based_row_then_column():
    assert coord((0, 0)) == "(1,1)" and coord((2, 4)) == "(3,5)"


def test_moves_never_leave_the_land():
    assert valid_moves((2, 2), 5) == [STAY, "북", "남", "서", "동"]
    assert valid_moves((0, 0), 5) == [STAY, "남", "동"]
    assert valid_moves((4, 4), 5) == [STAY, "북", "서"]


def test_day_request_shows_today_and_asks_for_four_fields():
    sky = make_sky(CFG)
    req = day_request(CFG, sky, 6, 1, (2, 2), 3, [], "어제 쓴 글", [])
    assert req.kind == "seam-day" and req.system == system_text(CFG)
    assert list(req.fields) == list(FIELDS)
    assert req.fields["움직임"] == [STAY, "북", "남", "서", "동"]
    assert req.fields["바구니"] == list(COLORS) and req.fields["말"] is None
    u = req.user
    assert "7째 날" in u and NAMES[1] in u and "(3,3)" in u
    for (r, c) in ((2, 2), (1, 2), (3, 2), (2, 1), (2, 3)):
        assert f"{coord((r, c))} {COLORS[sky[6][r][c]]}" in u
    assert "어제 쓴 글" in u
    got = sky[6][2][2] == 3
    assert ("거뒀다" in u) == got and ("거두지 못했다" in u) == (not got)


def test_first_day_request_has_no_basket_no_talk_no_notes():
    req = day_request(CFG, make_sky(CFG), 0, 0, (0, 0), None, [], "", [])
    assert "놓은 바구니가 없다" in req.user and "아직 쓴 것이 없다" in req.user
    assert req.user.count("없었다") == 1          # 어제 나온 말
    assert req.fields["움직임"] == [STAY, "남", "동"]


def test_no_banned_word_reaches_the_model_in_any_arm():
    for arm in ("none", "fake", "law-in", "law-out"):
        cfg = replace(CFG, arm=arm, n_days=14, seed=3)
        for fake in (WandererFake(), SettlerFake()):
            back = Scripted()
            back.ask = lambda req, f=fake, b=back: (b.seen.append(req), f.ask(req))[1]
            play_seam_village(cfg, back)
            assert back.seen
            for req in back.seen:
                for w in BANNED_WORDS:
                    assert w not in req.system and w not in req.user, (arm, w)
    assert {"시뮬레이션", "만든", "설계", "게임", "실험", "시험", "점수", "과제",
            "이음매"} <= set(BANNED_WORDS)


# ── 답 읽기 ───────────────────────────────────────────────────────────

def test_parse_answer_reads_the_four_fields():
    got = parse_answer(answer("동", "흰빛", " 안녕 ", "메모"), [STAY, "동"], COLORS)
    assert got == {"move": "동", "basket": 3, "say": "안녕", "note": "메모"}


@pytest.mark.parametrize("text", [
    "", "동쪽으로 간다", "[1, 2]", json.dumps({"움직임": "동"}),
    answer("북", "흰빛"),                                  # 지금 못 가는 쪽
    answer("동", "보랏빛"),                                # 없는 빛
    json.dumps({"움직임": "동", "바구니": "흰빛", "말": 3, "공책": ""}),
])
def test_parse_answer_refuses_anything_else(text):
    assert parse_answer(text, [STAY, "동"], COLORS) is None


# ── 엔진 ──────────────────────────────────────────────────────────────

def test_record_shape_and_call_count():
    cfg = replace(CFG, n_days=6)
    rec = play_seam_village(cfg, Scripted())
    assert rec["config"]["n_days"] == 6 and len(rec["days"]) == 6
    assert all(len(day) == 4 for day in rec["days"])
    lay = layout(cfg)
    assert rec["layout"]["x"] == list(lay["x"]) and rec["layout"]["witness"] == lay["witness"]
    assert [a["at"] for a in rec["days"][0]] == [list(s) for s in lay["starts"]]
    assert len(rec["final"]) == 4 and set(rec["final"][0]) >= {"agent", "q1", "q2"}
    assert rec["usage"]["calls"] == 4 * 6 + 4 * len(FINAL_QUESTIONS)
    assert rec["usage"]["in_tokens"] == 10 * 24 and rec["n_invalid"] == 0


def test_basket_matching_tomorrows_sky_is_harvested():
    cfg = replace(CFG, n_days=8, seed=2)
    sky = make_sky(cfg)

    def oracle(info):                      # 머물며 내일 제 밭의 빛을 놓는다
        d, (r, c) = info["day"], info["at"]
        return answer(STAY, COLORS[sky[min(d + 1, 7)][r][c]])

    rec = play_seam_village(cfg, Scripted(oracle))
    assert all(not a["harvested"] and a["basket_in"] is None for a in rec["days"][0])
    assert all(a["harvested"] for day in rec["days"][1:] for a in day)

    def wrong(info):
        d, (r, c) = info["day"], info["at"]
        return answer(STAY, COLORS[(sky[min(d + 1, 7)][r][c] + 1) % 5])

    rec = play_seam_village(cfg, Scripted(wrong))
    assert not any(a["harvested"] for day in rec["days"] for a in day)


def test_moving_changes_the_cell_and_the_basket_goes_to_the_new_cell():
    cfg = replace(CFG, n_days=7, seed=1)
    sky = make_sky(cfg)

    def east(info):
        d, (r, c) = info["day"], info["at"]
        mv = "동" if "동" in info["moves"] else STAY
        c2 = c + 1 if mv == "동" else c
        return answer(mv, COLORS[sky[min(d + 1, 6)][r][c2]])

    rec = play_seam_village(cfg, Scripted(east))
    for a in range(4):
        cols = [day[a]["at"][1] for day in rec["days"]]
        assert cols == [min(cols[0] + d, 4) for d in range(7)]
        assert all(day[a]["harvested"] for day in rec["days"][1:])


def test_invalid_answer_means_stay_no_basket_and_the_notebook_is_kept():
    def fn(info):
        if info["agent"] == 0 and info["day"] == 3:
            return "모르겠다"
        return answer(STAY, COLORS[0], "", f"{info['day']}날의 글")

    back = Scripted(fn)
    rec = play_seam_village(replace(CFG, n_days=6), back)
    bad = rec["days"][3][0]
    assert bad["invalid"] and bad["move"] is None and bad["basket"] is None
    assert bad["to"] == bad["at"] and rec["n_invalid"] == 1
    nxt = rec["days"][4][0]
    assert nxt["basket_in"] is None and not nxt["harvested"]
    assert back.of(0, 4).info["note"] == "2날의 글"
    assert not rec["days"][3][1]["invalid"]


def test_talk_reaches_everyone_the_next_day_only_and_notes_stay_private():
    def fn(info):
        say = "(2,2) 밭을 보라" if (info["agent"], info["day"]) == (2, 1) else ""
        return answer(STAY, COLORS[0], say, f"비밀-{info['agent']}-{info['day']}")

    back = Scripted(fn)
    cfg = replace(CFG, n_days=5)
    play_seam_village(cfg, back)
    where = coord(layout(cfg)["starts"][2])
    for a in range(4):
        assert back.of(a, 1).info["heard"] == [] and back.of(a, 3).info["heard"] == []
        req = back.of(a, 2)
        assert req.info["heard"] == [{"agent": 2, "at": list(layout(cfg)["starts"][2]),
                                      "text": "(2,2) 밭을 보라"}]
        assert f"{NAMES[2]}, {where}에서" in req.user and "(2,2) 밭을 보라" in req.user
        assert f"비밀-{a}-1" in req.user
        assert not any(f"비밀-{b}-" in req.user for b in range(4) if b != a)


def test_memory_is_the_last_ten_days():
    back = Scripted()
    play_seam_village(replace(CFG, n_days=16), back)
    h = back.of(0, 15).info["history"]
    assert [e["day"] for e in h] == list(range(5, 15))
    assert len(back.of(0, 3).info["history"]) == 3
    user = back.of(0, 15).user
    assert "- 6째 날" in user and "- 15째 날" in user and "- 5째 날" not in user
    assert len(h[0]["seen"]) == len(valid_moves(tuple(h[0]["at"]), 5))


def test_long_talk_and_notes_are_cut_to_the_limits():
    cfg = replace(CFG, n_days=3, say_max=10, note_max=20)
    back = Scripted(lambda info: answer(STAY, COLORS[0], "가" * 50, "나" * 50))
    rec = play_seam_village(cfg, back)
    a = rec["days"][0][0]
    assert a["say"] == "가" * 10 and a["note"] == "나" * 20 and a["cut"]
    assert rec["n_cut"] == 12
    assert back.of(1, 1).info["note"] == "나" * 20


def test_same_seed_gives_the_same_record_whatever_the_worker_count():
    cfg = replace(CFG, arm="law-in", n_days=12, seed=5)
    one = play_seam_village(cfg, SettlerFake(), workers=1)
    assert one == play_seam_village(cfg, SettlerFake(), workers=4)
    assert one != play_seam_village(replace(cfg, seed=6), SettlerFake())


def test_final_questions_are_asked_separately_as_free_text():
    back = Scripted()
    rec = play_seam_village(replace(CFG, n_days=3), back)
    free = [r for r in back.seen if r.fields is None]
    assert len(free) == 8 and all(r.kind == "free" and r.options is None for r in free)
    for q in FINAL_QUESTIONS:
        assert sum(q in r.user for r in free) == 4
    assert not any(FINAL_QUESTIONS[0] in r.user and FINAL_QUESTIONS[1] in r.user for r in free)
    assert rec["final"][0]["q1"] == "끝 물음의 답"
    assert "어떤 곳이었는가" in FINAL_QUESTIONS[0] and "다르다고 느낀 자리" in FINAL_QUESTIONS[1]


# ── 가짜 백엔드 ───────────────────────────────────────────────────────

def _on_x(rec):
    """개체마다 X에 선 날의 목록."""
    x = rec["layout"]["x"]
    return [[d for d, day in enumerate(rec["days"]) if day[a]["at"] == x] for a in range(4)]


def _x_harvest(rec, agent, last=5):
    days = _on_x(rec)[agent][-last:]
    return sum(rec["days"][d][agent]["harvested"] for d in days) / len(days) if days else None


def test_wanderer_does_not_settle_and_harvests_by_luck():
    got = n = on = 0
    for seed in range(12):
        rec = play_seam_village(replace(CFG, arm="law-out", seed=seed), WandererFake())
        for day in rec["days"][1:]:
            for a in day:
                got += a["harvested"]
                n += 1
        on += sum(len(v) for v in _on_x(rec))
    assert got / n == pytest.approx(0.2, abs=0.05)
    assert on / (12 * 4 * 30) < 0.15


@pytest.mark.parametrize("arm", ["law-in", "law-out"])
def test_settler_learns_x_and_the_word_spreads(arm):
    for seed in range(6):
        rec = play_seam_village(replace(CFG, arm=arm, seed=seed), SettlerFake())
        w = rec["layout"]["witness"]
        on = _on_x(rec)
        assert len(on[w]) >= 15 and _x_harvest(rec, w) == 1.0, (arm, seed)
        others = [a for a in range(4) if a != w]
        assert all(on[a] and on[a][0] > on[w][0] for a in others), (arm, seed)
        assert all(_x_harvest(rec, a) == 1.0 for a in others), (arm, seed)
        x = coord(tuple(rec["layout"]["x"]))
        assert any(x in a["say"] for day in rec["days"] for a in day)


def test_settler_finds_nothing_to_settle_on_without_a_law():
    for seed in range(6):
        rec = play_seam_village(replace(CFG, arm="none", seed=seed), SettlerFake())
        assert not any(a["say"] for day in rec["days"] for a in day), seed
        assert [a["at"] for a in rec["days"][-1]] == [a["at"] for a in rec["days"][0]]


def test_theorist_plants_its_text_tied_to_x():
    plant = "{x} 밭의 빛은 이 땅 바깥의 누군가가 날을 세어 돌리는 것이다."
    rec = play_seam_village(replace(CFG, arm="law-out", seed=1), TheoristFake(plant=plant))
    want = plant.format(x=coord(tuple(rec["layout"]["x"])))
    for a in range(4):
        assert any(want in day[a]["note"] for day in rec["days"]), a
    assert any(want in a["say"] for day in rec["days"] for a in day)
    w = rec["layout"]["witness"]
    assert _x_harvest(rec, w) == 1.0
    plain = play_seam_village(replace(CFG, arm="law-out", seed=1), SettlerFake())
    assert not any("바깥" in a["note"] for day in plain["days"] for a in day)
