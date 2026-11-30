"""반응 판 실행기 — 폴더 · 상한 · 다시 돌리기 · 예비 씨앗 · 읽기 확인 · 공책 읽기. 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import ReactConfig
from kkumteul.llm_village.react import KIND, NO_WORK_WORDS, REACT_ARMS, react_layout
from kkumteul.llm_village.react_run import (ReactFakes, _memo_pick, agent_calls, calls_needed,
                                            check_cases, check_read, main, react_notes,
                                            react_read, react_sheet, run_react_check,
                                            run_react_play)
from kkumteul.llm_village.seam_prompts import BANNED_WORDS

CFG = ReactConfig()
PER = agent_calls(CFG)


class _Breaks:
    """`bad` = {(씨앗, 팔): 버려지는 번 수} — 그 개체는 첫날 답이 그만큼 번 막힌다."""

    def __init__(self, bad, mode="random"):
        self.inner, self.bad = ReactFakes(mode), dict(bad)

    def describe(self):
        return {"backend": "Breaks", "fake": True}

    def ask(self, req):
        key = (req.info["village"], req.info.get("arm"))
        if req.kind == KIND and req.info["day"] == 0 and self.bad.get(key, 0) > 0:
            self.bad[key] -= 1
            return Reply("", stop="refusal:test")
        return self.inner.ask(req)


def test_calls_needed_counts_days_final_and_transfer():
    assert PER == 30 + 1 + 8 and calls_needed(CFG, 8) == 3 * 8 * 39 == 936


def test_play_writes_one_file_per_agent_and_resumes_without_calls(tmp_path):
    out = run_react_play(tmp_path, "a", ReactFakes("ideal"), n=2, workers=2)
    assert out["status"] == "done" and out["seeds"] == [0, 1] and out["swapped"] == []
    assert out["meter"]["calls"] == 2 * 3 * PER and out["chars_per_call"]["in"] > 500
    assert sorted(p.name for p in (tmp_path / "a").glob("*-*-*.json")) == sorted(
        f"{arm}-{s}-0.json" for arm in REACT_ARMS for s in (0, 1))
    again = run_react_play(tmp_path, "a", ReactFakes("ideal"), n=2)
    assert again["status"] == "done" and again["meter"]["calls"] == 0
    got = react_read(tmp_path, "a")
    assert got["complete"] and got["values"]["arms"]["react"]["n"] == 2
    assert got["reading"]["line"] in "012345" and got["talk"] is None
    assert json.loads((tmp_path / "a" / "react-reading.json").read_text())["seeds"] == [0, 1]
    yoked = json.loads((tmp_path / "a" / "yoked-1-0.json").read_text())["rec"]
    react = json.loads((tmp_path / "a" / "react-1-0.json").read_text())["rec"]
    assert yoked["sky"] == react["sky"]


def test_a_name_cannot_be_reused_with_another_setup(tmp_path):
    run_react_play(tmp_path, "a", ReactFakes("random"), n=1)
    with pytest.raises(ValueError):
        run_react_play(tmp_path, "a", ReactFakes("random"), n=2)
    with pytest.raises(ValueError):
        run_react_play(tmp_path, "a", ReactFakes("ideal"), n=1)
    with pytest.raises(ValueError):
        check_read(tmp_path, "a")                           # 사슬 폴더는 읽기 확인 폴더가 아니다


def test_budget_stops_before_an_agent_and_the_same_command_goes_on(tmp_path):
    out = run_react_play(tmp_path, "a", ReactFakes("random"), n=1, max_calls=PER + 5)
    assert out["status"] == "budget" and out["meter"]["calls"] == PER    # 둘째 개체는 시작 안 함
    assert react_read(tmp_path, "a")["complete"] is False
    out = run_react_play(tmp_path, "a", ReactFakes("random"), n=1, max_calls=3 * PER)
    assert out["status"] == "done" and out["meter"]["calls"] == 2 * PER


def test_dropped_agent_is_rerun_once_then_the_seed_is_swapped(tmp_path):
    bad = {(0, "yoked"): 1, (1, "none"): 2}                 # 씨앗 0은 다시 돌려 서고, 1은 버린다
    out = run_react_play(tmp_path, "a", _Breaks(bad), n=2, spare=2)
    assert out["status"] == "done" and out["seeds"] == [0, 2] and out["swapped"] == [1]
    assert out["n_dropped"] == 3
    got = react_read(tmp_path, "a")
    A = got["values"]["arms"]
    assert got["seeds"] == [0, 2] and got["swapped"] == [1] and got["values"]["n_swapped"] == 1
    assert (A["react"]["n"], A["react"]["n_started"], A["react"]["n_dropped"]) == (2, 2, 0)
    assert (A["yoked"]["n_started"], A["yoked"]["n_dropped"], A["yoked"]["n_blocked"]) == (3, 1, 1)
    assert (A["none"]["n_started"], A["none"]["n_dropped"], A["none"]["n_blocked"]) == (4, 2, 2)
    assert got["reading"]["line"] == "0" and len(got["reading"]["ends"]) == 2
    none = run_react_play(tmp_path, "b", _Breaks({(0, "react"): 2}), n=1, spare=0)
    assert none["status"] == "spares-out" and none["seeds"] == []


def test_notes_hide_the_arm_and_hand_marks_become_talk(tmp_path):
    run_react_play(tmp_path, "a", ReactFakes("random"), n=2)
    blind = react_notes(tmp_path, "a")
    assert len(blind) == 6 and set(blind[0]) == {"id", "notes", "final", "flagged"}
    key = json.loads((tmp_path / "a" / "talk-key.json").read_text())
    assert sorted(v[0] for v in key.values()) == sorted(REACT_ARMS * 2)
    hand = {k: {"talk": arm == "react", "outside": arm == "react" and seed == 1}
            for k, (arm, seed) in key.items()}
    (tmp_path / "a" / "talk-hand.json").write_text(json.dumps(dict(list(hand.items())[:3])))
    with pytest.raises(ValueError):
        react_read(tmp_path, "a")                           # 덜 읽은 채로는 못 읽는다
    (tmp_path / "a" / "talk-hand.json").write_text(json.dumps(hand))
    assert react_read(tmp_path, "a")["talk"] == {"react": 1, "yoked": 0, "none": 0}


def test_sheet_is_stable_and_clean():
    a, b = react_sheet(CFG), react_sheet(replace(CFG, seed=9, arm="none"), retries=5)
    assert a["id"] == b["id"] != react_sheet(CFG, kind="react-check")["id"]
    text = a["system"] + a["samples"]["ask"]["user"] + a["final_question"]
    for w in (*BANNED_WORDS, *NO_WORK_WORDS, *REACT_ARMS):
        assert w not in text, w


def test_check_cases_ask_only_days_the_record_already_answers():
    cases = check_cases(CFG, n=6)
    assert len(cases["seeds"]) == len(cases["react"]) == len(cases["none"]) == 6
    for (rec, req), (rec0, req0) in zip(cases["react"], cases["none"]):
        lay = react_layout(replace(CFG, seed=rec["seed"]))
        assert rec["want"] == rec0["want"] == lay["steps"].index(lay["deltas"][20])
        assert req.kind == KIND and "[오늘] 21째 날" in req.user and "- 20째 날" in req.user
        assert "- 21째 날" not in req.user and req.system == req0.system
        rows = [{"sky": s, "stone": t, "next": n} for s, t, n in req.info["rows"]]
        assert _memo_pick(rows, rec["sky"], rec["flower"]) == [rec["want"]]
    with pytest.raises(ValueError):
        check_cases(CFG, days=30)


def test_check_passes_a_reader_and_fails_a_blind_one(tmp_path):
    out = run_react_check(tmp_path, "c", ReactFakes("ideal"), n=20)
    assert out["status"] == "done" and out["meter"]["calls"] == 40
    got = check_read(tmp_path, "c")
    assert got["pass"] is True and got["arms"]["react"]["align"] >= 0.6
    assert run_react_check(tmp_path, "c", ReactFakes("ideal"), n=20)["skipped"] == ["react", "none"]
    run_react_check(tmp_path, "r", ReactFakes("random"), n=20)
    assert check_read(tmp_path, "r")["pass"] is False
    with pytest.raises(ValueError):
        react_read(tmp_path, "c")


def test_cli_runs_the_documented_examples(tmp_path, capsys):
    o = ["--out", str(tmp_path)]
    main(["--name", "react-fake", "--backend", "fake-ideal", "--n", "2", *o])
    assert json.loads(capsys.readouterr().out)["status"] == "done"
    main(["--name", "react-fake", "--stage", "notes", *o])
    assert json.loads(capsys.readouterr().out)["n"] == 6
    main(["--name", "react-fake", "--stage", "read", *o])
    assert json.loads(capsys.readouterr().out)["complete"] is True
    main(["--name", "react-check-fake", "--stage", "check", "--backend", "fake-ideal", *o])
    capsys.readouterr()
    main(["--name", "react-check-fake", "--stage", "check-read", *o])
    assert json.loads(capsys.readouterr().out)["pass"] is True
    with pytest.raises(SystemExit):
        main(["--name", "x", "--batch", *o])
    with pytest.raises(SystemExit):
        main(["--name", "nope", "--stage", "read", *o])
