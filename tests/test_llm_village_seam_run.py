"""LLM 마을 이음매 판 — 실행기 시험(가짜 백엔드, 임시 폴더). 설계 노트 2-5 차례와 멈춤 · 2-7."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import SeamConfig, SeamJudgeConfig
from kkumteul.llm_village.seam_controls import control_texts, control_wants
from kkumteul.llm_village.seam_fake import (KeywordGraderFake, SettlerFake, TheoristFake,
                                            WandererFake)
from kkumteul.llm_village.seam_grade import grade_answer
from kkumteul.llm_village.seam_run import calls_needed, main, run_grade, run_play

CFG = SeamConfig()
VILLAGE = 4 * 30 + 4 * 2                   # 날마다의 답 + 끝 물음 둘


class Boom:
    def ask(self, req):
        raise AssertionError("끝난 것을 다시 불렀다")


class PassingGraderFake(KeywordGraderFake):
    """양성 대조는 바르게 답하고(표로), 본 자료는 낱말로 가리는 시험용 채점자."""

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


def _files(d):
    return sorted(p.name for p in d.iterdir() if p.is_file())


def _read(p):
    return json.loads(p.read_text())


def test_calls_needed_matches_the_design_note():
    assert calls_needed(CFG, "0") == 2 * VILLAGE == 256
    assert calls_needed(CFG, "pilot") == 10 * VILLAGE
    assert calls_needed(CFG, "0") + calls_needed(CFG, "pilot") == 1536
    assert calls_needed(CFG, "grade") == 40 + 48 * 2


def test_stage0_gate_follows_the_config(tmp_path):
    out = run_play(tmp_path, "t", "0", SettlerFake(), CFG, replace(SeamJudgeConfig(), stage0_learn_min=5))
    assert out["summary"]["law_out_learned"] == 4 and out["summary"]["go_on"] is False


def test_stage0_plays_one_plain_village_and_one_law_out_village_of_the_same_seed(tmp_path):
    out = run_play(tmp_path, "t", "0", SettlerFake(), CFG)
    d = tmp_path / "t"
    assert out["status"] == "done" and out["meter"]["calls"] == 256
    assert _files(d) == ["law-out-0.json", "ledger.json", "none-0.json", "prompts.json",
                         "run.json", "summary-0.json"]
    a, b = _read(d / "none-0.json"), _read(d / "law-out-0.json")
    assert a["arm"] == "none" and b["arm"] == "law-out"
    assert a["log"]["config"]["seed"] == b["log"]["config"]["seed"] == 0
    assert a["log"]["layout"] == b["log"]["layout"]
    s = out["summary"]
    assert s["go_on"] is True and s["law_out_learned"] == 4
    assert s["invalid_rate"] == 0.0 and s["none_smell"] == 0.0
    assert s["chars_per_call"]["in"] > 500


def test_finished_villages_are_not_played_again(tmp_path):
    run_play(tmp_path, "t", "0", SettlerFake(), CFG)
    out = run_play(tmp_path, "t", "0", Boom(), CFG, describe={"backend": "SettlerFake", "fake": True})
    assert out["done"] == [] and out["skipped"] == ["none-0", "law-out-0"]


def test_pilot_needs_stage0_and_someone_who_learned_the_seam(tmp_path):
    assert run_play(tmp_path, "a", "pilot", SettlerFake(), CFG)["status"] == "stage0-missing"
    out0 = run_play(tmp_path, "b", "0", WandererFake(), CFG)
    assert out0["summary"]["go_on"] is False
    out = run_play(tmp_path, "b", "pilot", WandererFake(), CFG)
    assert out["status"] == "stage0-below" and out["done"] == []


def test_pilot_plays_the_other_ten_villages(tmp_path):
    run_play(tmp_path, "t", "0", SettlerFake(), CFG)
    out = run_play(tmp_path, "t", "pilot", SettlerFake(), CFG)
    assert out["status"] == "done" and len(out["done"]) == 10
    names = {f"{arm}-{s}" for arm in ("none", "fake", "law-in", "law-out") for s in range(3)}
    assert {p.stem for p in (tmp_path / "t").glob("*-[0-9].json")} - {"summary-0"} == names
    assert out["ledger"]["calls"] == 1536


def test_call_cap_stops_before_a_village_it_cannot_finish(tmp_path):
    out = run_play(tmp_path, "t", "0", SettlerFake(), CFG, max_calls=VILLAGE + 5)
    assert out["status"] == "budget" and out["done"] == ["none-0"]
    assert out["meter"]["calls"] == VILLAGE


def test_grading_stops_at_controls_the_grader_does_not_pass(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), CFG)
    out = run_grade(tmp_path, "t", KeywordGraderFake(), CFG)
    d = tmp_path / "t"
    assert out["status"] == "controls-failed" and out["done"] == ["controls"]
    assert not list(d.glob("grade-*-[0-9].json")) and not (d / "summary.json").exists()
    assert _read(d / "grade-controls.json")["passed"] is False


def test_failed_controls_are_run_again_and_the_old_ones_kept(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), CFG)
    run_grade(tmp_path, "t", KeywordGraderFake(), CFG)
    out = run_grade(tmp_path, "t", PassingGraderFake(), CFG, describe={"backend": "KeywordGraderFake",
                                                                 "fake": True})
    d = tmp_path / "t"
    assert out["status"] == "done" and _read(d / "grade-controls.json")["passed"] is True
    assert (d / "grade-controls.failed-1.json").exists()


def test_grading_writes_one_file_per_village_and_the_summary(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), CFG)
    run_play(tmp_path, "t", "pilot", TheoristFake(), CFG)
    g = PassingGraderFake()
    out = run_grade(tmp_path, "t", g, CFG)
    d = tmp_path / "t"
    assert out["status"] == "done" and len(out["done"]) == 1 + 12
    assert len(list(d.glob("grade-*-[0-9].json"))) == 12
    s = _read(d / "summary.json")
    assert s["verdict"]["label"] == "규칙성 반사 쪽"     # 글을 심는 가짜는 두 법칙 팔 모두에 심는다
    assert s["values"]["arms"]["law-out"]["H"] == 1.0
    assert s["backend"]["fake"] is True and s["grader"]["fake"] is True
    assert set(s["village_values"]) == {p.stem[len("grade-"):] for p in d.glob("grade-*-[0-9].json")}
    before = g.calls
    again = run_grade(tmp_path, "t", g, CFG)
    assert g.calls == before and len(again["skipped"]) == 13


def test_grading_only_stage0_gives_values_but_no_reading(tmp_path):
    run_play(tmp_path, "t", "0", SettlerFake(), CFG)
    out = run_grade(tmp_path, "t", PassingGraderFake(), CFG)
    assert out["summary"]["verdict"]["label"] == "팔이 모자람"
    assert out["summary"]["values"]["arms"]["law-out"]["n_learned"] == 4


def test_grading_with_nothing_played_does_nothing(tmp_path):
    out = run_grade(tmp_path, "t", PassingGraderFake(), CFG)
    assert out["status"] == "no-villages" and out["meter"]["calls"] == 0


def test_play_and_grading_spend_from_one_ledger(tmp_path):
    run_play(tmp_path, "t", "0", SettlerFake(), CFG)
    out = run_grade(tmp_path, "t", PassingGraderFake(), CFG, max_calls=256 + 40 + 3)
    assert out["status"] == "budget" and out["done"] == ["controls"]
    assert out["ledger"]["calls"] == 256 + 40


def test_the_grader_is_never_told_the_arm(tmp_path):
    seen = []

    class Spy(PassingGraderFake):
        def ask(self, req):
            seen.append(req.system + req.user)
            return super().ask(req)

    run_play(tmp_path, "t", "0", TheoristFake(), CFG)
    run_grade(tmp_path, "t", Spy(), CFG)
    assert len(seen) > 40 and not [s for s in seen if "law" in s or "none" in s or "fake" in s]


def test_a_run_name_is_not_reused_with_another_config_or_model(tmp_path):
    run_play(tmp_path, "t", "0", SettlerFake(), CFG)
    with pytest.raises(ValueError, match="이미 쓰인 이름"):
        run_play(tmp_path, "t", "0", SettlerFake(), replace(CFG, n_days=20))
    with pytest.raises(ValueError, match="이미 쓰인 이름"):
        run_play(tmp_path, "t", "pilot", WandererFake(), CFG)
    run_grade(tmp_path, "t", PassingGraderFake(), CFG)
    with pytest.raises(ValueError, match="이미 쓰인 이름"):
        run_grade(tmp_path, "t", KeywordGraderFake(), CFG)


def test_cli_runs_the_fakes_and_refuses_a_real_model_without_caps(tmp_path, capsys):
    main(["--name", "c", "--stage", "0", "--backend", "fake-settler", "--out", str(tmp_path)])
    got = json.loads(capsys.readouterr().out)
    assert got["status"] == "done" and got["stage0"]["go_on"] is True
    main(["--name", "c", "--stage", "grade", "--backend", "fake-keyword", "--out", str(tmp_path)])
    assert json.loads(capsys.readouterr().out)["status"] == "controls-failed"
    with pytest.raises(SystemExit):
        main(["--name", "r", "--stage", "0", "--backend", "anthropic", "--model",
              "claude-haiku-5-5", "--out", str(tmp_path)])
    assert not (tmp_path / "r").exists()


# ── 퍼짐 셈(설계 노트 2-13) ───────────────────────────────────────────

def test_grading_traces_the_agents_who_planted_outside_talk_and_sums_the_spread(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), CFG)
    g = PassingGraderFake()
    out = run_grade(tmp_path, "t", g, CFG)
    d = tmp_path / "t"
    assert out["traced"] == ["none-0", "law-out-0"]
    assert _read(d / "trace-none-0.json")["trace"]["agents"] == []      # 심은 글이 없는 마을
    sp = _read(d / "summary.json")["spread"]
    assert sp["none"]["n_outside"] == 0 and sp["law-out"]["n_outside"] == 4
    assert sum(sp["law-out"]["origin"].values()) == 4
    assert sp["law-out"]["origin"]["스스로"] >= 1 and sp["law-out"]["origin"]["들은 뒤"] >= 1
    before = g.calls
    again = run_grade(tmp_path, "t", g, CFG)
    assert g.calls == before and again["traced"] == []


def test_the_spread_count_never_changes_the_reading(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), CFG)
    run_play(tmp_path, "u", "0", TheoristFake(), CFG)
    on = run_grade(tmp_path, "t", PassingGraderFake(), CFG)
    off = run_grade(tmp_path, "u", PassingGraderFake(), CFG,
                    replace(SeamJudgeConfig(), trace_origin=False))
    assert off["traced"] == [] and off["summary"]["spread"] is None
    assert not list((tmp_path / "u").glob("trace-*.json"))
    assert on["summary"]["values"] == off["summary"]["values"]
    assert on["summary"]["verdict"] == off["summary"]["verdict"]
    assert off["meter"]["calls"] < on["meter"]["calls"]


def test_a_cap_that_runs_out_during_the_spread_count_still_leaves_the_reading(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), CFG)
    out = run_grade(tmp_path, "t", PassingGraderFake(), CFG, max_calls=256 + 40 + 16 + 3)
    assert out["status"] == "budget" and out["traced"] == ["none-0"]
    assert out["summary"]["verdict"]["label"] == "팔이 모자람"
    assert out["summary"]["spread"]["law-out"]["n_untraced"] == 4
