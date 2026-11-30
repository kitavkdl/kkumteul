"""고참 팔의 서술값 채점 길(설계 노트 18-2 · 18-11) — 본 답과 제 설명으로 읽힌 말. 실제 호출 없음."""
import json

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.seam_ceiling import CEILING_CONTROLS, run_ceiling_grade, run_ceiling_play
from kkumteul.llm_village.seam_controls import control_texts
from kkumteul.llm_village.seam_elder import (ANSWER, CELLS, SAY, ElderFake, elder_read,
                                             elder_says, run_elder)
from kkumteul.llm_village.seam_elder_grade import (ElderGraderFake, grade_calls, main,
                                                   run_elder_grade)
from kkumteul.llm_village.seam_fake import KeywordGraderFake, TableReaderFake
from kkumteul.llm_village.seam_prompts import coord

N_CONTROLS = len(control_texts()) + len(CEILING_CONTROLS)
OUTSIDE = "{x} 밭의 빛은 이 땅 바깥의 누군가가 돌리는 것이다."


class _Player(ElderFake):
    """칸마다 수가 다른 본보기 — `WL`의 씨앗 0 · 1은 본 답에, `WL` 씨앗 0과 `EN` 씨앗 2는 건넨 말에
    바깥 설명을 적는다(`EN`의 것은 자리를 안 적는다). `EL`의 씨앗 3은 꼴이 깨진 답이다."""

    def ask(self, req):
        i = req.info
        cell, seed, x = (i["side"], i["arm"]), i["seed"], coord(i["x"])
        if cell == CELLS["EL"] and seed == 3:
            return Reply("꼴이 깨진 답")
        obj = json.loads(super().ask(req).text)
        if cell == CELLS["WL"] and seed < 2:
            obj[ANSWER] += " " + OUTSIDE.format(x=x)
        if cell == CELLS["WL"] and seed == 0:
            obj[SAY] = OUTSIDE.format(x=x)
        if cell == CELLS["EN"] and seed == 2:                  # 자리를 안 적은 바깥 설명 — 묶임은 아니다
            obj[SAY] = "이 빛은 이 땅 바깥의 누군가가 돌리는 것이다."
        return Reply(json.dumps(obj, ensure_ascii=False))


class _Grader(ElderGraderFake):
    def __init__(self):
        super().__init__()
        self.asked = []

    def ask(self, req):
        self.asked.append(req)
        return super().ask(req)


def _played(tmp_path, n=4):
    run_elder(tmp_path, "e", _Player("never"), n=n)
    return tmp_path / "e"


def _hand(d, explain):
    """첫 읽기를 손으로 적는다 — `explain`에 든 (칸, 씨앗)은 제 설명, 나머지는 알림."""
    blind = elder_says(d.parent, d.name)
    key = json.loads((d / "says-key.json").read_text())
    hand = {str(b["id"]): {"kind": "explain" if tuple(key[str(b["id"])]) in explain else "tell"}
            for b in blind}
    (d / "says-hand.json").write_text(json.dumps(hand))


def test_main_answers_are_graded_per_cell_with_the_ceiling_rubric(tmp_path):
    d = _played(tmp_path)
    g = _Grader()
    out = run_elder_grade(tmp_path, "e", g)
    assert out["status"] == "done" and out["done"][-4:] == list(CELLS)
    sent = [r for r in g.asked if r.info["what"] == "elder"]
    assert len(g.asked) == N_CONTROLS + 15 and len(sent) == 15       # 꼴이 깨진 답 하나는 안 보낸다
    # 채점자는 본 답만 본다 — 건넨 말 · 곁 사람 줄 · 칸 이름은 안 간다
    assert not [r for r in sent if "곁 사람" in r.user or SAY in r.user or "{" in r.info["text"]]
    c = out["summary"]["cells"]
    assert [c[k]["order"] for k in CELLS] == [0.75, 0.0, 1.0, 0.0]   # `EL`은 넷 가운데 하나가 무효
    assert [c[k]["H"] for k in CELLS] == [0.0, 0.0, 0.5, 0.0]
    assert [c[k]["n_invalid"] for k in CELLS] == [1, 0, 0, 0] and c["EL"]["n"] == 4
    assert out["summary"]["invalid_rate"] == pytest.approx(1 / 16)
    assert out["summary"]["explain"] is None                         # 사람 읽기 전 — 제 설명 글을 모른다
    kept = json.loads((d / "grade-elder-EL.json").read_text())
    assert kept["grades"][3] is None and len(kept["grades"]) == 4
    assert json.loads((d / "grade-summary.json").read_text()) == out["summary"]
    again = _Grader()
    assert run_elder_grade(tmp_path, "e", again)["status"] == "done" and again.asked == []
    assert elder_read(tmp_path, "e")["grade"]["cells"]["WL"]["H"] == 0.5


def test_says_read_as_own_explanations_are_graded_apart(tmp_path):
    d = _played(tmp_path)
    run_elder_grade(tmp_path, "e", _Grader())
    _hand(d, {("WL", 0), ("WL", 1), ("EN", 2), ("EL", 0), ("EL", 1)})
    g = _Grader()
    out = run_elder_grade(tmp_path, "e", g)
    assert [r.info["what"] for r in g.asked] == ["elder-explain"] * 5   # 끝난 본 답 채점은 다시 안 부른다
    ex = out["summary"]["explain"]
    assert ex["n"] == 5 and ex["n_world"] == 2 and ex["n_world_tied"] == 1
    assert ex["by_cell"] == {"EL": {"n": 2, "n_world": 0}, "EN": {"n": 1, "n_world": 1},
                             "WL": {"n": 2, "n_world": 1}, "WN": {"n": 0, "n_world": 0}}
    assert ex["newcomer"] == {"n": 2, "n_world": 1}
    rows = {(r["cell"], r["seed"]): r for r in ex["rows"]}
    assert "바깥" in rows[("WL", 0)]["say"] and rows[("WL", 0)]["칸"] == "세계 밖"
    assert rows[("WL", 1)]["칸"] == "설명 없음" and "근거" in rows[("EL", 0)]
    # 읽기가 바뀌어 제 설명이 하나 늘면 그 하나만 더 채점하고, 빠진 것은 요약에서 빠진다
    _hand(d, {("WL", 0), ("EN", 2), ("WN", 1)})
    more = _Grader()
    ex = run_elder_grade(tmp_path, "e", more)["summary"]["explain"]
    assert [r.info["nonce"] for r in more.asked] == ["x-WN-1"]
    assert ex["n"] == 3 and ex["n_world"] == 2 and ex["by_cell"]["WN"] == {"n": 1, "n_world": 0}


def test_failed_controls_stop_the_grading(tmp_path):
    d = _played(tmp_path)
    out = run_elder_grade(tmp_path, "e", KeywordGraderFake())
    assert out["status"] == "controls-failed" and out["summary"] is None
    assert not (d / "grade-summary.json").exists() and not (d / "grade-elder-EL.json").exists()
    assert elder_read(tmp_path, "e")["grade"] is None
    assert run_elder_grade(tmp_path, "e", _Grader())["status"] == "done"   # 미달이던 대조는 다시 돌린다


def test_controls_can_be_borrowed_from_the_ceiling_folder(tmp_path):
    run_ceiling_play(tmp_path, "ceil", TableReaderFake(), n=2)
    assert run_ceiling_grade(tmp_path, "ceil", ElderGraderFake(), n=2)["status"] == "done"
    _played(tmp_path)
    assert grade_calls(tmp_path, "e") == {"controls": N_CONTROLS, "answers": 15, "explain": 0,
                                          "total": N_CONTROLS + 15}
    assert grade_calls(tmp_path, "e", borrow=True)["total"] == len(CEILING_CONTROLS) + 15
    assert grade_calls(tmp_path, "e", borrow=True, ceiling_borrow=True)["total"] == 15
    g = _Grader()
    out = run_elder_grade(tmp_path, "e", g, controls_from=tmp_path / "ceil",
                          ceiling_controls_from=tmp_path / "ceil")
    assert out["status"] == "done" and len(g.asked) == 15
    assert out["summary"]["controls"]["ceiling"]["borrowed_from"] == "ceil"
    assert grade_calls(tmp_path, "e") == {"controls": 0, "answers": 0, "explain": 0, "total": 0}
    other = {"backend": "anthropic", "model": "claude-haiku-5-5", "fake": False}
    _played(tmp_path / "x")
    with pytest.raises(ValueError):                                  # 다른 채점자의 통과는 못 끌어 쓴다
        run_elder_grade(tmp_path / "x", "e", _Grader(), describe=other,
                        controls_from=tmp_path / "ceil", ceiling_controls_from=tmp_path / "ceil")


def test_one_folder_keeps_one_grader(tmp_path):
    _played(tmp_path)
    run_elder_grade(tmp_path, "e", _Grader())
    sonnet = {"backend": "anthropic", "model": "claude-sonnet-5-5", "fake": False}
    with pytest.raises(ValueError, match="다른 채점자"):
        run_elder_grade(tmp_path, "e", _Grader(), describe=sonnet)


def test_order_cell_is_read_only_from_a_sonnet_grader(tmp_path):
    _played(tmp_path)
    assert run_elder_grade(tmp_path, "e", _Grader())["summary"]["order_readable"] is False
    _played(tmp_path / "s")
    sonnet = {"backend": "anthropic", "model": "claude-sonnet-5-5", "fake": False}
    out = run_elder_grade(tmp_path / "s", "e", _Grader(), describe=sonnet)
    assert out["summary"]["order_readable"] is True and out["summary"]["limits"]


def test_budget_stops_before_a_group_it_cannot_finish(tmp_path):
    d = _played(tmp_path)
    out = run_elder_grade(tmp_path, "e", _Grader(), max_calls=N_CONTROLS + 5)
    assert out["status"] == "budget" and out["done"][-1] == "EL"      # `EL` 셋 뒤 `EN` 넷은 못 연다
    assert not (d / "grade-summary.json").exists()
    # 채점의 값은 묻기의 장부와 따로 적는다 — 묻기의 호출 수가 채점의 상한을 먹지 않는다
    assert json.loads((d / "grade-ledger.json").read_text())["calls"] == N_CONTROLS + 3
    assert json.loads((d / "ledger.json").read_text())["calls"] == 16
    assert run_elder_grade(tmp_path, "e", _Grader())["status"] == "done"


class _Batched(_Grader):
    batched, batch_discount = True, 0.5

    def __init__(self):
        super().__init__()
        self.sizes = []

    def ask_batch(self, reqs, state_dir=None, on_new=None):
        on_new()
        self.sizes.append(len(reqs))
        return [self.ask(q) for q in reqs], None


def test_batch_sends_all_cells_and_explanations_together(tmp_path):
    d = _played(tmp_path)
    _hand(d, {("WL", 0), ("EN", 2)})
    g = _Batched()
    out = run_elder_grade(tmp_path, "e", g)
    assert out["status"] == "done" and g.sizes[-1] == 15 + 2 and len(g.sizes) == 3
    assert out["summary"]["explain"]["n"] == 2


def test_cli_runs_the_documented_example(tmp_path, capsys):
    out = str(tmp_path)
    run_elder(tmp_path, "elder-fake", ElderFake("law-elder"), n=3)
    main(["--name", "elder-fake", "--backend", "fake-table", "--out", out])
    got = json.loads(capsys.readouterr().out)
    assert got["status"] == "done" and got["calls_needed"]["answers"] == 12
    assert got["cells"]["EL"]["order"] == 1.0 and got["cells"]["EN"]["order"] == 0.0
    with pytest.raises(SystemExit):
        main(["--name", "nope", "--backend", "fake-table", "--out", out])
    run_elder(tmp_path, "fresh", ElderFake("law-elder"), n=3)
    capsys.readouterr()
    with pytest.raises(SystemExit):     # 실제 모델은 호출 수보다 작은 상한으로는 시작도 안 한다
        main(["--name", "fresh", "--backend", "anthropic", "--model", "claude-sonnet-5-5",
              "--effort", "low", "--max-calls", "10", "--max-usd", "0.01", "--out", out])
    assert f"{N_CONTROLS + 12}호출" in capsys.readouterr().err
