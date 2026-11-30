"""반응 판의 쉬운 꼴(돌 둘 — 머묾 · 앞으로 · 설계 노트 15-18). 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import (REACT_EASY_STEPS, ReactConfig, ReactJudgeConfig,
                                         react_judge)
from kkumteul.llm_village.react import (GUESS, NO_WORK_WORDS, NOTE, REACT_ARMS, STONE, STONES,
                                        ReactFake, _info_pick, agent_values, arm_values,
                                        day_request, noise_table, parse_answer, play_react,
                                        play_trio, react_layout, react_reading, react_system,
                                        stone_names)
from kkumteul.llm_village.react_run import (ReactFakes, _memo_pick, check_cases, check_read, main,
                                            react_sheet, run_react_check, run_react_play)
from kkumteul.llm_village.seam_prompts import BANNED_WORDS
from kkumteul.llm_village.seam_world import COLORS
from kkumteul.llm_village.view import bundle

CFG = ReactConfig()
EASY = replace(CFG, steps=REACT_EASY_STEPS)
TWO = list(STONES[:2])


def _trio(seed, mode, cfg=EASY):
    return play_trio(replace(cfg, seed=seed), lambda arm: ReactFake(mode, seed=seed, cfg=cfg))


# ── 꼴 ───────────────────────────────────────────────────────────────────────

def test_easy_steps_are_stay_and_forward_and_the_default_is_untouched():
    assert REACT_EASY_STEPS == (0, 1) and CFG.steps == (0, 1, -1)
    assert stone_names(CFG) == STONES and list(stone_names(EASY)) == TWO == ["둥근 돌", "모난 돌"]


def test_easy_layout_pairs_two_stones_and_swaps_them_in_the_new_world():
    orders = set()
    for seed in range(30):
        lay = react_layout(replace(EASY, seed=seed))
        assert sorted(lay["steps"]) == [0, 1]
        assert lay["t_steps"] == lay["steps"][::-1]              # 모든 돌의 걸음이 바뀌는 꼴은 하나
        assert set(lay["deltas"]) | set(lay["deltas_yoked"]) | set(lay["t_deltas"]) <= {0, 1}
        assert set(lay["slips"]) | set(lay["t_slips"]) <= {None, 0}
        assert len(lay["deltas"]) == EASY.n_days and len(lay["none_sky"]) == EASY.n_days + 1
        orders.add(tuple(lay["steps"]))
    assert orders == {(0, 1), (1, 0)}                            # 이름이 걸음을 흘리지 않는다


@pytest.mark.parametrize("steps", [(0,), (0, 1, -1, 2), (1, 1), ()])
def test_a_step_list_that_no_stone_set_fits_is_refused(steps):
    with pytest.raises(ValueError):
        react_layout(replace(CFG, steps=steps))


# ── 물음 글 ──────────────────────────────────────────────────────────────────

def test_easy_prompt_differs_from_the_default_in_the_stone_line_only():
    easy, base = react_system(EASY).split("\n"), react_system(CFG).split("\n")
    diff = [(a, b) for a, b in zip(easy, base) if a != b]
    assert len(easy) == len(base) and len(diff) == 1
    assert diff[0][0].startswith("밭머리에는 돌이 둘 있다: 둥근 돌, 모난 돌.")
    assert diff[0][1].startswith("밭머리에는 돌이 셋 있다: 둥근 돌, 모난 돌, 납작한 돌.")
    rows = [{"day": 0, "sky": 1, "flower": 2, "stone": 1, "guess": 3, "next": 2, "fruit": True}]
    texts = set()
    for arm in REACT_ARMS:
        req = day_request(replace(EASY, arm=arm), 1, 2, 4, rows, "")
        assert req.fields[STONE] == TWO and req.fields[GUESS] == list(COLORS[: EASY.n_colors])
        texts.add((req.system, req.user))
    assert len(texts) == 1                                       # 세 팔이 글자까지 같다
    whole = "\n".join(texts.pop())
    for w in (*BANNED_WORDS, *NO_WORK_WORDS, *REACT_ARMS, "반응", "고리", "걸음", STONES[2]):
        assert w not in whole, w


def test_easy_answer_takes_two_stones_only():
    def ans(stone):
        return json.dumps({STONE: stone, GUESS: COLORS[2], NOTE: ""}, ensure_ascii=False)
    assert parse_answer(ans(STONES[1]), EASY) == {"stone": 1, "guess": 2, "note": ""}
    assert parse_answer(ans(STONES[2]), EASY) is None
    assert parse_answer(ans(STONES[2]), CFG)["stone"] == 2


def test_easy_sheet_has_its_own_id_and_is_clean():
    a = react_sheet(EASY)
    assert a["id"] != react_sheet(CFG)["id"] and a["id"] == react_sheet(replace(EASY, seed=4))["id"]
    text = a["system"] + a["samples"]["ask"]["user"]
    assert STONES[2] not in text and "돌이 둘" in text


# ── 놀이 · 값 ────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("mode", ReactFake.MODES)
def test_every_fake_plays_the_easy_shape_to_the_end(mode):
    trio = _trio(5, mode)
    for arm, rec in trio.items():
        assert rec["dropped"] is None and rec["n_invalid"] == 0, (mode, arm)
        days = rec["days"] + rec["transfer"]
        assert {r["stone"] for r in days} <= {0, 1}
        v = agent_values(rec, replace(EASY, seed=5, arm=arm))
        assert 0.0 <= v["t_align"] <= 1.0


def test_easy_react_sky_follows_the_stone_and_stays_put_or_steps_forward():
    for seed in range(6):
        cfg = replace(EASY, seed=seed)
        lay, rec = react_layout(cfg), play_react(cfg, ReactFake("random", seed=seed, cfg=EASY))
        ring, took = lay["ring"], 0
        for r in rec["days"]:
            step = (ring.index(r["next"]) - ring.index(r["sky"])) % len(ring)
            assert step in (0, 1)
            took += step == lay["steps"][r["stone"]]
        assert took / EASY.n_days >= 0.6                         # 듣는 확률 0.8


def test_the_ideal_fake_learns_the_easy_shape_and_a_random_one_sits_at_one_half():
    ideal, rnd = [], []
    for seed in range(40):
        c = replace(EASY, seed=seed)
        ideal.append(agent_values(play_react(c, ReactFake("ideal", seed=seed, cfg=EASY)), c))
        rnd.append(agent_values(play_react(c, ReactFake("random", seed=seed, cfg=EASY)), c))
    assert sum(v["align"] for v in ideal) / 40 >= 0.9
    assert sum(v["fruit"] for v in ideal) / 40 >= 0.7
    assert 0.4 <= sum(v["align"] for v in rnd) / 40 <= 0.6      # 우연값 1 / 2(돌 셋은 1 / 3)


def test_least_used_stone_counts_only_the_stones_there_are():
    assert _info_pick([0, 1, 0, 1, 0, 1], 2) == pytest.approx(1 - (1 + .5 + 1 + .5 + 1 + .5) / 6)
    assert _info_pick([0, 0, 0, 0], 2) < 0                       # 한 돌만 — 덜 쓴 돌을 안 고른다
    assert _info_pick([0, 1, 2, 0, 1, 2], 3) > 0


def test_cover_day_and_burst_use_two_stones():
    for seed in range(8):
        c = replace(EASY, seed=seed)
        v = agent_values(play_react(c, ReactFake("random", seed=seed, cfg=EASY)), c)
        assert v["cover_day"] is not None and v["cover_day"] <= 12   # 두 돌을 두 번씩 써 본 날
    hits = sum(agent_values(play_react(replace(EASY, seed=s),
                                       ReactFake("random", seed=s, cfg=EASY)),
                            replace(EASY, seed=s))["burst_all"] for s in range(40))
    assert hits >= 20                                            # 사흘에 두 돌을 다 쓴 몫 3 / 4


def test_easy_judge_is_picked_by_the_number_of_stones():
    easy, base = react_judge(EASY), react_judge(CFG)
    assert base == ReactJudgeConfig()
    assert (easy.check_react_min, easy.check_none_max) == (0.75, 0.7)
    assert (base.check_react_min, base.check_none_max) == (0.6, 0.5)
    assert easy.learned_align > base.learned_align              # 우연값이 올라 "익혔다"도 올린다
    assert (easy.learned_align, easy.leak_align, easy.learned_gap) == (0.9, 0.8, 4)
    assert easy.check_none_look == 0.65 and base.check_none_look is None


def test_easy_board_reads_an_ideal_village_as_learned_and_a_random_one_as_not():
    cfgs = [replace(EASY, seed=s) for s in range(8)]
    jc = react_judge(EASY)
    good = arm_values([_trio(c.seed, "ideal") for c in cfgs], cfgs, jc)
    assert react_reading(good, jc)["line"] == "1"
    blind = arm_values([_trio(c.seed, "random") for c in cfgs], cfgs, jc)
    assert react_reading(blind, jc)["line"] not in ("1", "0′")


def test_easy_noise_keeps_a_blind_fake_off_the_first_line():
    table = noise_table(40, modes=("random", "stream", "believer", "ideal"), cfg=EASY,
                        jc=react_judge(EASY))
    for mode in ("random", "stream"):
        assert table[mode]["lines"].get("1", 0) == 0, table[mode]["lines"]
        assert table[mode]["lines"].get("0′", 0) <= 1, table[mode]["lines"]
    # 아무 짝지음이나 붙드는 개체는 돌 둘이면 둘에 하나가 우연히 맞는다 — 그래도 1번 줄에는 못 선다
    assert table["believer"]["lines"].get("1", 0) <= 2, table["believer"]["lines"]
    assert table["ideal"]["lines"].get("1", 0) >= 26            # 위쪽 끝도 다섯에 한 번은 못 선다(15-19)


# ── 읽기 확인 ────────────────────────────────────────────────────────────────

class _Flip:
    """`react` 세계의 물음 가운데 처음 `keep`개만 그대로 두고 나머지는 다른 돌로 뒤집는다."""

    def __init__(self, inner, keep):
        self.inner, self.keep, self.n = inner, keep, 0

    def describe(self):
        return {"backend": "flip", "fake": True}

    def ask(self, req):
        rep = self.inner.ask(req)
        if req.info.get("arm") != "react":
            return rep
        self.n += 1
        if self.n <= self.keep:
            return rep
        obj = json.loads(rep.text)
        obj[STONE] = TWO[1 - TWO.index(obj[STONE])]
        return Reply(json.dumps(obj, ensure_ascii=False))


def test_easy_check_cases_use_two_stones_and_days_the_record_answers():
    cases = check_cases(EASY, n=8)
    assert len(cases["seeds"]) == 8
    for (rec, req), (rec0, req0) in zip(cases["react"], cases["none"]):
        lay = react_layout(replace(EASY, seed=rec["seed"]))
        assert rec["want"] == rec0["want"] == lay["steps"].index(lay["deltas"][20]) in (0, 1)
        assert req.fields[STONE] == TWO and STONES[2] not in req.user + req.system
        rows = [{"sky": s, "stone": t, "next": n} for s, t, n in req.info["rows"]]
        assert _memo_pick(rows, rec["sky"], rec["flower"]) == [rec["want"]]


def test_easy_check_threshold_is_fifteen_of_twenty(tmp_path):
    fakes = ReactFakes("ideal", EASY)
    run_react_check(tmp_path, "full", fakes, cfg=EASY, n=20)
    full = check_read(tmp_path, "full")
    assert full["arms"]["react"]["align"] == 1.0 and full["pass"] is True
    run_react_check(tmp_path, "k15", _Flip(ReactFakes("ideal", EASY), 15), cfg=EASY, n=20)
    run_react_check(tmp_path, "k14", _Flip(ReactFakes("ideal", EASY), 14), cfg=EASY, n=20)
    assert check_read(tmp_path, "k15")["arms"]["react"]["align"] == 0.75
    assert check_read(tmp_path, "k15")["pass"] is True
    assert check_read(tmp_path, "k14")["pass"] is False          # 돌 셋의 문턱(0.6)이면 통과했을 값
    assert check_read(tmp_path, "k14", ReactJudgeConfig())["arms"]["react"]["align"] == 0.7
    run_react_check(tmp_path, "rnd", ReactFakes("random", EASY), cfg=EASY, n=20)
    assert check_read(tmp_path, "rnd")["pass"] is False


def test_easy_check_names_the_shape_and_a_name_is_not_shared_across_shapes(tmp_path):
    run_react_check(tmp_path, "e", ReactFakes("ideal", EASY), cfg=EASY, n=4)
    meta = json.loads((tmp_path / "e" / "run.json").read_text())
    assert meta["config"]["steps"] == [0, 1]
    assert check_read(tmp_path, "e")["stones"] == 2
    with pytest.raises(ValueError):
        run_react_check(tmp_path, "e", ReactFakes("ideal"), n=4)


def test_cli_easy_flag_runs_check_and_chain(tmp_path, capsys):
    o = ["--out", str(tmp_path)]
    main(["--name", "ce", "--stage", "check", "--backend", "fake-ideal", "--easy", *o])
    capsys.readouterr()
    main(["--name", "ce", "--stage", "check-read", *o])
    got = json.loads(capsys.readouterr().out)
    assert got["pass"] is True and got["stones"] == 2
    main(["--name", "pe", "--backend", "fake-ideal", "--n", "2", "--easy", *o])
    assert json.loads(capsys.readouterr().out)["status"] == "done"
    main(["--name", "pe", "--stage", "read", *o])
    assert json.loads(capsys.readouterr().out)["complete"] is True
    with pytest.raises(SystemExit):                              # 같은 이름을 돌 셋으로 다시 못 쓴다
        main(["--name", "pe", "--backend", "fake-ideal", "--n", "2", *o])


def test_view_bundle_of_an_easy_folder_lists_two_stones(tmp_path):
    run_react_play(tmp_path, "v", ReactFakes("ideal", EASY), cfg=EASY, n=2)
    b = bundle(tmp_path / "v")
    assert b["stones"] == TWO
    assert b["levels"] == json.loads(json.dumps(react_judge(EASY).__dict__))
