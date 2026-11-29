"""LLM 마을 기호 판 — 실행기 시험(가짜 백엔드, 임시 폴더). 설계 노트 1-5 차례와 멈춤 · 1-7."""
import json

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import VillageConfig
from kkumteul.llm_village.fake import LearnerFake, RandomFake
from kkumteul.llm_village.run import (BudgetExceeded, Budgeted, calls_needed, run_stage)

CFG = VillageConfig()
STAGE0_CALLS = 196 + 480 + 96 + 8          # 혼자 하는 판 + 놀이 + 탐침 + 닮은 것 물음


class Boom:
    def ask(self, req):
        raise AssertionError("끝난 마을을 다시 불렀다")


def _files(d):
    return sorted(p.name for p in d.iterdir() if p.is_file())


def test_calls_needed_matches_the_design_note():
    assert calls_needed(CFG, "0") == STAGE0_CALLS
    assert calls_needed(CFG, "all") == 196 + 8 * 480 + 6 * 96 + 8 * 8


def test_stage0_writes_prior_and_one_village_each_in_its_own_file(tmp_path):
    out = run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG)
    d = tmp_path / "t"
    assert out["status"] == "done" and out["meter"]["calls"] == STAGE0_CALLS
    assert _files(d) == ["main-0.json", "prior.json", "run.json", "summary-0.json"]
    v = json.loads((d / "main-0.json").read_text())
    assert v["arm"] == "main" and v["config"]["seed"] == 0
    assert len(v["log"]["rounds"]) == CFG.n_rounds
    assert len(v["probe"]["speak"]) == CFG.n_agents and len(v["resemble"]) == CFG.n_agents
    s = json.loads((d / "summary-0.json").read_text())
    assert s["main0_final"] == out["summary"]["main0_final"] >= 0.5
    assert 0 < s["prior_top"] <= 1 and s["go_on"] is True


def test_finished_villages_are_not_run_again(tmp_path):
    run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG)
    before = (tmp_path / "t" / "main-0.json").read_text()
    out = run_stage(tmp_path, "t", "0", Boom(), CFG, describe={"backend": "LearnerFake", "fake": True})
    assert out["status"] == "done" and out["meter"]["calls"] == 0
    assert sorted(out["skipped"]) == ["main-0", "prior"]
    assert (tmp_path / "t" / "main-0.json").read_text() == before


def test_main_stage_runs_the_rest_and_writes_the_verdict(tmp_path):
    run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG)
    out = run_stage(tmp_path, "t", "main", LearnerFake(seed=0), CFG)
    d = tmp_path / "t"
    assert out["status"] == "done"
    assert out["meter"]["calls"] == calls_needed(CFG, "all") - STAGE0_CALLS
    want = [f"main-{i}.json" for i in range(6)] + ["prior.json", "run.json",
            "scramble-0.json", "scramble-1.json", "summary-0.json", "summary.json"]
    assert _files(d) == sorted(want)
    scr = json.loads((d / "scramble-0.json").read_text())
    assert scr["arm"] == "scramble" and scr["config"]["scramble"] and scr["probe"] is None
    assert len(scr["resemble"]) == CFG.n_agents            # 닮은 것 물음은 모든 팔에
    s = json.loads((d / "summary.json").read_text())
    assert s["verdict"]["label"] == "마을마다 다른 약속"
    assert len(s["values"]["finals"]) == 6 and s["usage"]["calls"] == calls_needed(CFG, "all")


def test_main_stage_stops_when_the_first_village_did_not_stand(tmp_path):
    run_stage(tmp_path, "t", "0", RandomFake(seed=0), CFG)
    out = run_stage(tmp_path, "t", "main", RandomFake(seed=0), CFG)
    assert out["status"] == "stage0-below" and out["meter"]["calls"] == 0
    assert "main-1.json" not in _files(tmp_path / "t")


def test_main_stage_needs_stage0_first(tmp_path):
    out = run_stage(tmp_path, "t", "main", LearnerFake(seed=0), CFG)
    assert out["status"] == "stage0-missing" and out["meter"]["calls"] == 0


def test_call_cap_stops_before_a_village_it_cannot_finish(tmp_path):
    out = run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG, max_calls=500)
    assert out["status"] == "budget" and out["meter"]["calls"] == 196
    assert _files(tmp_path / "t") == ["prior.json", "run.json"]
    out = run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG, max_calls=600)
    assert out["status"] == "done" and out["skipped"] == ["prior"]


class Pricey:
    def ask(self, req):
        return Reply(text=req.options[0], in_tokens=1_000_000, out_tokens=100_000)


def test_budget_wrapper_refuses_calls_past_the_caps():
    b = Budgeted(Pricey(), max_calls=3)
    from kkumteul.llm_village.backend import Request
    req = Request("speak", "s", "u", ["a"], {})
    for _ in range(3):
        b.ask(req)
    with pytest.raises(BudgetExceeded):
        b.ask(req)
    b = Budgeted(Pricey(), max_usd=0.5, prices=(0.10, 0.50))   # 한 번에 $0.15
    for _ in range(4):
        b.ask(req)                                              # 0.60 — 넘은 뒤 다음부터 거절
    with pytest.raises(BudgetExceeded):
        b.ask(req)
    assert b.meter["calls"] == 4 and b.meter["usd"] == pytest.approx(0.60)
    assert b.meter["in_chars"] == 4 * 2 and b.meter["out_chars"] == 4


def test_money_cap_stops_between_villages(tmp_path):
    class Costly(LearnerFake):
        def ask(self, req):
            rep = super().ask(req)
            rep.in_tokens, rep.out_tokens = 10_000, 0
            return rep
    # 혼자 하는 판 196호출 = $0.196. 다음 마을(584호출 ≈ $0.584)은 상한 $0.5를 넘긴다
    out = run_stage(tmp_path, "t", "0", Costly(seed=0), CFG, max_usd=0.5, prices=(0.10, 0.50))
    assert out["status"] == "budget" and out["meter"]["calls"] == 196


def test_a_run_name_is_not_reused_with_a_different_model_or_config(tmp_path):
    run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG)
    with pytest.raises(ValueError):
        run_stage(tmp_path, "t", "0", RandomFake(seed=0), CFG)
    with pytest.raises(ValueError):
        run_stage(tmp_path, "t", "0", LearnerFake(seed=0), VillageConfig(memory_len=5))


def test_fake_runs_are_labelled_as_fake(tmp_path):
    run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG)
    meta = json.loads((tmp_path / "t" / "run.json").read_text())
    assert meta["backend"] == {"backend": "LearnerFake", "fake": True}
    assert json.loads((tmp_path / "t" / "main-0.json").read_text())["backend"]["fake"] is True
