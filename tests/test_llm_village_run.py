"""LLM 마을 기호 판 — 실행기 시험(가짜 백엔드, 임시 폴더). 설계 노트 1-5 차례와 멈춤 · 1-7."""
import json
import threading
import time

import pytest

from kkumteul.llm_village.backend import Reply, Request
from kkumteul.llm_village.config import VillageConfig
from kkumteul.llm_village.fake import LearnerFake, RandomFake
from kkumteul.llm_village.run import (BudgetExceeded, Budgeted, calls_needed, main,
                                     run_stage)

CFG = VillageConfig()
STAGE0_CALLS = 196 + 480 + 96 + 8          # 혼자 하는 판 + 놀이 + 탐침 + 닮은 것 물음
REQ = Request("speak", "s", "u", ["a"], {})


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
    assert _files(d) == ["ledger.json", "main-0.json", "prior.json", "prompts.json",
                         "run.json", "summary-0.json"]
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
    want = [f"main-{i}.json" for i in range(6)] + ["ledger.json", "prior.json", "prompts.json", "run.json",
            "scramble-0.json", "scramble-1.json", "summary-0.json", "summary.json"]
    assert _files(d) == sorted(want)
    scr = json.loads((d / "scramble-0.json").read_text())
    assert scr["arm"] == "scramble" and scr["config"]["scramble"] and scr["probe"] is None
    assert len(scr["resemble"]) == CFG.n_agents            # 닮은 것 물음은 모든 팔에
    s = json.loads((d / "summary.json").read_text())
    assert s["verdict"]["label"] == "마을마다 다른 약속"
    assert len(s["values"]["finals"]) == 6 and s["usage"]["calls"] == calls_needed(CFG, "all")
    answers = sum(n for _, n in s["values"]["invalid_by"].values())
    assert answers == calls_needed(CFG, "all")              # 무효 답 몫의 분모 = 모든 답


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
    assert _files(tmp_path / "t") == ["ledger.json", "prior.json", "prompts.json", "run.json"]


def test_caps_count_every_run_made_under_the_same_name(tmp_path):
    run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG, max_calls=500)      # 196번 씀
    out = run_stage(tmp_path, "t", "0", Boom(), CFG, max_calls=600,
                    describe={"backend": "LearnerFake", "fake": True})
    assert out["status"] == "budget" and out["meter"]["calls"] == 0             # 196 + 584 > 600
    out = run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG, max_calls=STAGE0_CALLS)
    assert out["status"] == "done" and out["skipped"] == ["prior"]
    assert out["meter"]["calls"] == 584 and out["ledger"]["calls"] == STAGE0_CALLS
    on_disk = json.loads((tmp_path / "t" / "ledger.json").read_text())
    assert on_disk["calls"] == STAGE0_CALLS and on_disk["pending_usd"] == 0


def test_calls_of_a_village_cut_short_stay_on_the_ledger(tmp_path):
    class LateCost(LearnerFake):      # 혼자 하는 판은 공짜, 그 뒤는 호출당 $0.001 — 어림이 빗나간다
        n = 0

        def ask(self, req):
            rep = super().ask(req)
            self.n += 1
            rep.in_tokens = 10_000 if self.n > 196 else 0
            return rep
    desc = {"backend": "LateCost", "fake": True}
    out = run_stage(tmp_path, "t", "0", LateCost(seed=0), CFG, max_usd=0.05,
                    prices=(0.10, 0.50), describe=desc)
    spent = out["meter"]["calls"]
    assert out["status"] == "budget" and 196 + 45 <= spent <= 196 + 55
    assert "main-0.json" not in _files(tmp_path / "t")
    out = run_stage(tmp_path, "t", "0", Boom(), CFG, max_usd=0.05, prices=(0.10, 0.50),
                    describe=desc)
    assert out["status"] == "budget" and out["meter"]["calls"] == 0     # 다시 결제하지 않는다
    assert out["ledger"]["calls"] == spent and out["ledger"]["usd"] >= 0.05


def test_stage_all_stops_after_a_first_village_that_did_not_stand(tmp_path):
    out = run_stage(tmp_path, "t", "all", RandomFake(seed=0), CFG)
    assert out["status"] == "stage0-below" and out["meter"]["calls"] == STAGE0_CALLS
    assert "main-1.json" not in _files(tmp_path / "t")


def test_two_runs_cannot_spend_from_one_ledger_at_once(tmp_path):
    a = Budgeted(Pricey(), ledger=tmp_path / "ledger.json")
    with pytest.raises(RuntimeError):
        Budgeted(Pricey(), ledger=tmp_path / "ledger.json")
    a.close()
    Budgeted(Pricey(), ledger=tmp_path / "ledger.json").close()


class Pricey:
    def ask(self, req):
        return Reply(text=req.options[0], in_tokens=1_000_000, out_tokens=100_000)


def test_budget_wrapper_refuses_calls_past_the_caps():
    b = Budgeted(Pricey(), max_calls=3)
    req = REQ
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


class Slow:
    """붙잡아 둘 수 있는 백엔드 — 호출 하나의 최악 값은 $0.40, 실제 값은 $0.10."""

    def __init__(self):
        self.gate, self.entered = threading.Event(), threading.Semaphore(0)

    def ask(self, req):
        self.entered.release()
        self.gate.wait(5)
        return Reply(text="a", in_tokens=1_000_000, out_tokens=0)

    def ceiling_usd(self, req):
        return 0.40


def test_money_cap_counts_the_calls_still_in_flight():
    slow, results = Slow(), []
    b = Budgeted(slow, max_usd=1.0, prices=(0.10, 0.50))

    def go():
        try:
            b.ask(REQ)
            results.append("ok")
        except BudgetExceeded:
            results.append("no")
    ts = [threading.Thread(target=go) for _ in range(4)]
    for t in ts:
        t.start()
    assert slow.entered.acquire(timeout=5) and slow.entered.acquire(timeout=5)
    for _ in range(500):                       # 셋째 · 넷째는 자리가 없어 거절된다
        if len(results) == 2:
            break
        time.sleep(0.01)
    assert results == ["no", "no"]
    slow.gate.set()
    for t in ts:
        t.join()
    assert sorted(results) == ["no", "no", "ok", "ok"]
    assert b.meter["calls"] == 2 and b.meter["usd"] == pytest.approx(0.20)


class Flaky:
    """처음 몇 번은 끊기는 백엔드. verdict = (다시 보낼까, 값이 나갔을 수 있나, 기다릴 초)."""

    def __init__(self, fails, verdict):
        self.left, self.verdict, self.sent = fails, verdict, 0

    def ask(self, req):
        self.sent += 1
        if self.left:
            self.left -= 1
            raise OSError("끊김")
        return Reply(text="a", in_tokens=1_000_000, out_tokens=0)

    def classify(self, exc):
        return self.verdict

    def ceiling_usd(self, req):
        return 0.40


def test_a_request_sent_again_counts_as_another_call():
    f, waits = Flaky(2, (True, False, None)), []
    b = Budgeted(f, max_calls=10, prices=(0.10, 0.50), retries=5, sleep=waits.append)
    assert b.ask(REQ).text == "a"
    assert b.meter["calls"] == 3 and b.meter["retries"] == 2 and f.sent == 3
    assert b.meter["usd"] == pytest.approx(0.10) and waits == [1, 2]


def test_sending_again_stops_at_the_call_cap():
    f = Flaky(5, (True, False, None))
    b = Budgeted(f, max_calls=2, retries=5, sleep=lambda s: None)
    with pytest.raises(BudgetExceeded):
        b.ask(REQ)
    assert b.meter["calls"] == 2 and f.sent == 2


def test_sending_again_gives_up_after_the_retry_limit():
    f = Flaky(9, (True, False, None))
    b = Budgeted(f, retries=2, sleep=lambda s: None)
    with pytest.raises(OSError):
        b.ask(REQ)
    assert f.sent == 3 and b.meter["calls"] == 3


def test_a_request_of_unknown_fate_is_charged_at_its_ceiling():
    b = Budgeted(Flaky(1, (True, True, None)), max_usd=5, prices=(0.10, 0.50), retries=5,
                 sleep=lambda s: None)
    b.ask(REQ)
    assert b.meter["usd"] == pytest.approx(0.50)
    assert b.meter["usd_unconfirmed"] == pytest.approx(0.40)


def test_an_error_that_should_not_be_sent_again_is_raised_at_once():
    f = Flaky(3, (False, False, None))
    b = Budgeted(f, retries=5, sleep=lambda s: None)
    with pytest.raises(OSError):
        b.ask(REQ)
    assert f.sent == 1 and b.meter["calls"] == 1 and b.meter["usd"] == 0


def test_the_wait_the_server_asks_for_is_kept():
    waits = []
    Budgeted(Flaky(1, (True, False, 7)), retries=5, sleep=waits.append).ask(REQ)
    assert waits == [7]


def test_the_ledger_on_disk_shows_a_call_while_it_is_in_flight(tmp_path):
    p = tmp_path / "ledger.json"

    class Peek(Flaky):
        def ask(self, req):
            self.seen = json.loads(p.read_text())
            return super().ask(req)
    k = Peek(0, None)
    Budgeted(k, prices=(0.10, 0.50), ledger=p).ask(REQ)
    assert k.seen["calls"] == 1 and k.seen["pending_usd"] == pytest.approx(0.40)
    after = json.loads(p.read_text())
    assert after["pending_usd"] == 0 and after["usd"] == pytest.approx(0.10)


def test_calls_a_killed_run_left_in_flight_are_charged_at_their_ceiling(tmp_path):
    p = tmp_path / "ledger.json"
    p.write_text(json.dumps({"calls": 3, "usd": 0.2, "pending_usd": 0.8}))
    b = Budgeted(Pricey(), max_usd=1.0, prices=(0.10, 0.50), ledger=p)
    assert b.total["usd"] == pytest.approx(1.0)
    assert b.total["usd_unconfirmed"] == pytest.approx(0.8) and b.total["calls"] == 3
    with pytest.raises(BudgetExceeded):
        b.ask(REQ)
    assert b.meter["calls"] == 0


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


def test_cli_refuses_a_real_model_without_model_effort_and_both_caps(tmp_path, capsys):
    base = ["--name", "t", "--backend", "anthropic", "--out", str(tmp_path)]
    full = ["--model", "claude-haiku-5-5", "--effort", "low", "--max-calls", "10",
            "--max-usd", "1"]
    for i in range(0, len(full), 2):               # 넷 가운데 하나라도 빠지면 거절
        with pytest.raises(SystemExit):
            main(base + full[:i] + full[i + 2:])
    assert not list(tmp_path.iterdir())            # 아무것도 만들지 않았다


@pytest.mark.parametrize("cap", [float("nan"), float("inf"), -1.0])
def test_a_cap_that_is_not_a_plain_number_is_refused(cap):
    with pytest.raises(ValueError):                 # nan · inf는 어떤 비교도 안 걸려 상한이 사라진다
        Budgeted(Pricey(), max_usd=cap)
    with pytest.raises(ValueError):
        Budgeted(Pricey(), max_calls=cap)


def test_a_broken_ledger_stops_the_run_and_lets_go_of_the_lock(tmp_path):
    p = tmp_path / "ledger.json"
    p.write_text("{깨진 장부")
    with pytest.raises(ValueError):
        Budgeted(Pricey(), ledger=p)
    p.unlink()
    Budgeted(Pricey(), ledger=p).close()            # 잠금이 남아 있지 않다
