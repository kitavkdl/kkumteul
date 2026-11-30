"""LLM 마을 — 묶음 호출 길(Message Batches)의 시험. 가짜 client를 넣는다(실제 호출 없음)."""
import json
from types import SimpleNamespace as NS

import pytest

from kkumteul.llm_village.anthropic_backend import AnthropicBackend
from kkumteul.llm_village.backend import (BatchFailed, BatchMiss, BatchPending, Reply, Request,
                                          ask_all)
from kkumteul.llm_village.config import (BATCH_DISCOUNT, BATCH_POLL_S, BATCH_WAIT_MAX_S)
from kkumteul.llm_village.run import BudgetExceeded, Budgeted


def _msg(text, stop="end_turn", kind=None):
    m = NS(content=[NS(type="thinking", thinking="속"), NS(type="text", text=text)],
           stop_reason=stop, usage=NS(input_tokens=100, output_tokens=20))
    if kind:
        m.stop_details = NS(type="refusal", category=kind)
    return m


def _ok(text, **kw):
    return NS(type="succeeded", message=_msg(text, **kw))


def _err(kind="overloaded_error"):
    return NS(type="errored", error=NS(type="error", error=NS(type=kind, message="왜")))


class Batches:
    """가짜 묶음 끝점 — 물음 차례를 뒤집어 돌려준다(결과는 차례가 없다)."""

    def __init__(self, answer=lambda i, p: _ok("답"), polls=0, fail_wait=None):
        self.created, self.polled, self._answer, self._polls = [], 0, answer, polls
        self.fail_wait = fail_wait

    def create(self, requests):
        self.created.append(list(requests))
        return NS(id=f"batch_{len(self.created)}", processing_status="in_progress")

    def retrieve(self, batch_id):
        self.polled += 1
        if self.fail_wait:
            raise self.fail_wait
        return NS(processing_status="ended" if self.polled > self._polls else "in_progress")

    def results(self, batch_id):
        reqs = self.created[int(batch_id.split("_")[1]) - 1]
        for i, r in reversed(list(enumerate(reqs))):
            got = self._answer(i, r["params"])
            if got is not None:
                yield NS(custom_id=r["custom_id"], result=got)


class Client:
    def __init__(self, batches, text="하나씩 답"):
        self.calls, self._text = [], text
        self.messages = NS(create=self._create, batches=batches)

    def _create(self, **kw):
        self.calls.append(kw)
        return _msg(self._text)


def _backend(batches=None, model="claude-sonnet-5-5", **kw):
    batches = batches or Batches()
    waits = []
    b = AnthropicBackend(model, effort="low", client=Client(batches), batch=True,
                         sleep=waits.append, **kw)
    return b, batches, waits


REQS = [Request("free", "지시문", f"물음 {i}", None, {"nonce": f"n{i}"}) for i in range(4)]
PICK = Request("speak", "지시문", "고르기", ["가", "나"], {})


# --- 백엔드 -------------------------------------------------------------------------------

def test_a_batch_carries_the_same_request_as_a_single_call():
    b, batches, _ = _backend()
    b.ask(PICK)
    single = b.client.calls[0]
    items, old = b.ask_batch([PICK])
    sent = batches.created[0]
    assert sent[0]["params"] == single                      # 묶음에 실리는 꼴 = 하나씩 보내는 꼴
    assert not {"stream", "fallbacks", "speed"} & set(single)
    assert old is None and len(items) == 1


def test_answers_come_back_in_the_order_asked_whatever_order_the_results_arrive_in():
    b, batches, _ = _backend(Batches(lambda i, p: _ok(p["messages"][0]["content"] + " 답")))
    items, _ = b.ask_batch(REQS)
    assert [r.text for r in items] == [f"물음 {i} 답" for i in range(4)]
    ids = [r["custom_id"] for r in batches.created[0]]
    assert len(set(ids)) == 4 and len(batches.created) == 1
    assert (items[0].thinking, items[0].in_tokens, items[0].out_tokens) == ("속", 100, 20)


def test_a_batched_answer_is_read_exactly_like_a_single_one():
    def answer(i, p):
        return [_ok(json.dumps({"choice": "나"})), _ok("나 같다"),
                _ok("{}", stop="refusal", kind="reasoning_extraction"),
                _ok("{}", stop="max_tokens")][i]
    b, _, _ = _backend(Batches(answer))
    items, _ = b.ask_batch([PICK] * 4)
    assert [r.text for r in items] == ["나", "", "", ""]
    assert [r.stop for r in items] == ["", "", "refusal:reasoning_extraction", "max_tokens"]


def test_requests_with_no_answer_come_back_as_misses():
    def answer(i, p):
        return [_err(), _err("invalid_request_error"), NS(type="expired"), None][i]
    b, _, _ = _backend(Batches(answer))
    items, _ = b.ask_batch(REQS)
    assert all(isinstance(m, BatchMiss) for m in items)
    assert [m.kind for m in items] == ["errored", "errored", "expired", "missing"]
    assert [m.retry for m in items] == [True, False, True, True]   # 꼴이 틀린 물음은 다시 안 묻는다
    assert "invalid_request_error" in items[1].detail


def test_the_backend_waits_until_the_batch_has_ended():
    b, batches, waits = _backend(Batches(polls=3))
    b.ask_batch(REQS)
    assert batches.polled == 4 and waits == [BATCH_POLL_S] * 3


def test_a_batch_that_takes_too_long_is_left_pending_not_sent_again(tmp_path):
    b, batches, waits = _backend(Batches(polls=10 ** 9))
    with pytest.raises(BatchPending) as exc:
        b.ask_batch(REQS, tmp_path)
    assert "batch_1" in str(exc.value) and sum(waits) >= BATCH_WAIT_MAX_S
    (state,) = tmp_path.glob("batch-*.json")
    assert json.loads(state.read_text())["status"] == "sent"
    b2, batches2, _ = _backend()                             # 다시 돌린 실행 — 이어받는다
    batches2.created = batches.created
    items, old = b2.ask_batch(REQS, tmp_path)
    assert len(batches2.created) == 1 and old["id"] == "batch_1"
    assert [r.text for r in items] == ["답"] * 4
    assert json.loads(state.read_text())["status"] == "done"


def test_the_batch_id_is_on_disk_before_the_wait_begins(tmp_path):
    seen = []

    class Peek(Batches):
        def retrieve(self, batch_id):
            seen.append([json.loads(p.read_text()) for p in tmp_path.glob("batch-*.json")])
            return super().retrieve(batch_id)

    b, _, _ = _backend(Peek())
    b.ask_batch(REQS, tmp_path, on_new=lambda: {"reserved_usd": 0.5})
    assert seen[0] == [{"id": "batch_1", "n": 4, "status": "sent", "reserved_usd": 0.5}]


def test_a_finished_batch_is_not_reused_for_the_same_questions(tmp_path):
    b, batches, _ = _backend()
    b.ask_batch(REQS, tmp_path)
    _, old = b.ask_batch(REQS, tmp_path)                     # 같은 물음을 또 — 새 표본이다
    assert len(batches.created) == 2 and old is None
    b.ask_batch(REQS[:2], tmp_path)                          # 다른 물음 묶음은 다른 기록
    assert len(list(tmp_path.glob("batch-*.json"))) == 2


def test_a_failure_after_sending_leaves_the_batch_to_be_picked_up(tmp_path):
    import anthropic
    import httpx2
    resp = httpx2.Response(404, request=httpx2.Request("GET", "https://example.invalid"))
    b, batches, _ = _backend(Batches(fail_wait=anthropic.NotFoundError("m", response=resp,
                                                                       body=None)))
    with pytest.raises(BatchPending):
        b.ask_batch(REQS, tmp_path)
    assert len(batches.created) == 1


def test_a_passing_error_while_waiting_does_not_end_the_wait():
    import anthropic
    import httpx2

    class Blip(Batches):
        def retrieve(self, batch_id):
            if self.polled == 0:
                self.polled += 1
                raise anthropic.APIConnectionError(
                    request=httpx2.Request("GET", "https://example.invalid"))
            return super().retrieve(batch_id)

    b, batches, waits = _backend(Blip())
    items, _ = b.ask_batch(REQS)
    assert len(items) == 4 and waits == [BATCH_POLL_S]


# --- 계량기 -------------------------------------------------------------------------------

def _bud(tmp_path=None, batches=None, **kw):
    b, batches, waits = _backend(batches)
    ledger = tmp_path / "ledger.json" if tmp_path else None
    return Budgeted(b, prices=b.prices, ledger=ledger, **kw), b, batches


def test_a_batch_costs_half_and_every_request_counts_as_a_call(tmp_path):
    bud, b, _ = _bud(tmp_path)
    reps = bud.ask_many(REQS)
    assert [r.text for r in reps] == ["답"] * 4 and BATCH_DISCOUNT == 0.5
    t = bud.total
    assert (t["calls"], t["batched"], t["in_tokens"], t["out_tokens"]) == (4, 4, 400, 80)
    assert t["usd"] == pytest.approx(4 * (100 * 2.0 + 20 * 10.0) / 1e6 * 0.5)
    assert t["usd_unconfirmed"] == 0 and bud._pending == 0
    assert json.loads((tmp_path / "ledger.json").read_text())["batched"] == 4
    bud.close()


def test_a_batch_that_would_pass_a_cap_is_not_sent():
    for kw in ({"max_calls": 3}, {"max_usd": 3 * 0.5 * AnthropicBackend(
            "claude-sonnet-5-5", "low", client=Client(Batches())).ceiling_usd(REQS[0])}):
        bud, _, batches = _bud(**kw)
        with pytest.raises(BudgetExceeded):
            bud.ask_many(REQS)
        assert batches.created == [] and bud.total["calls"] == 0


def test_the_ledger_holds_the_worst_cost_while_the_batch_is_out(tmp_path):
    seen = []

    class Peek(Batches):
        def retrieve(self, batch_id):
            seen.append(json.loads((tmp_path / "ledger.json").read_text()))
            return super().retrieve(batch_id)

    bud, b, _ = _bud(tmp_path, Peek())
    bud.ask_many(REQS)
    cap = sum(b.ceiling_usd(r) for r in REQS) * 0.5
    assert seen[0]["pending_usd"] == pytest.approx(cap) and seen[0]["calls"] == 4
    bud.close()


def test_a_few_misses_are_asked_again_one_by_one_at_full_price(tmp_path):
    reqs = REQS * 5
    bud, b, _ = _bud(tmp_path, Batches(lambda i, p: _err() if i == 7 else _ok("답")))
    reps = bud.ask_many(reqs)
    assert [r.text for r in reps] == ["답"] * 7 + ["하나씩 답"] + ["답"] * 12
    one = (100 * 2.0 + 20 * 10.0) / 1e6
    assert bud.total["calls"] == 21 and bud.total["batched"] == 20
    assert bud.total["usd"] == pytest.approx(19 * one * 0.5 + one)
    bud.close()


def test_a_request_refused_as_malformed_stops_the_run(tmp_path):
    bud, b, _ = _bud(tmp_path, Batches(lambda i, p: _err("invalid_request_error")))
    with pytest.raises(BatchFailed):
        bud.ask_many(REQS)
    assert len(b.client.calls) == 0 and bud.total["usd"] == 0 and bud._pending == 0
    bud.close()


def test_a_batch_that_mostly_failed_is_not_quietly_redone_at_full_price(tmp_path):
    bud, b, _ = _bud(tmp_path, Batches(lambda i, p: NS(type="expired")))
    with pytest.raises(BatchFailed):
        bud.ask_many(REQS * 5)
    assert len(b.client.calls) == 0
    bud.close()


def test_a_batch_left_pending_is_charged_at_its_ceiling_then_trued_up_when_picked_up(tmp_path):
    bud, b, batches = _bud(tmp_path, Batches(polls=10 ** 9))
    with pytest.raises(BatchPending):
        bud.ask_many(REQS)
    cap = sum(b.ceiling_usd(r) for r in REQS) * 0.5
    assert bud.total["usd"] == pytest.approx(cap) == bud.total["usd_unconfirmed"]
    bud.close()
    bud2, b2, batches2 = _bud(tmp_path)                      # 같은 폴더로 다시
    batches2.created = batches.created
    reps = bud2.ask_many(REQS)
    assert len(batches2.created) == 1 and [r.text for r in reps] == ["답"] * 4
    t = bud2.total
    assert t["usd"] == pytest.approx(4 * (100 * 2.0 + 20 * 10.0) / 1e6 * 0.5)
    assert t["usd_unconfirmed"] == pytest.approx(0) and t["calls"] == 4 and t["batched"] == 4
    assert (t["in_tokens"], t["out_tokens"]) == (400, 80)
    bud2.close()


def test_a_batch_that_never_got_sent_costs_nothing(tmp_path):
    import anthropic
    import httpx2

    class Down(Batches):
        def create(self, requests):
            resp = httpx2.Response(529, request=httpx2.Request("POST", "https://example.invalid"))
            raise anthropic.InternalServerError("m", response=resp, body=None)

    bud, _, _ = _bud(tmp_path, Down())
    with pytest.raises(anthropic.InternalServerError):
        bud.ask_many(REQS)
    assert bud.total["usd"] == 0 and bud._pending == 0 and bud.total["calls"] == 4
    bud.close()


# --- 한 번 묻는 물음들의 한 길 --------------------------------------------------------------

class Plain:
    def __init__(self):
        self.asked = []

    def ask(self, req):
        self.asked.append(req.user)
        return Reply(text=req.user + " 답")


def test_ask_all_uses_the_batch_only_when_the_backend_has_it_switched_on():
    plain = Plain()
    assert [r.text for r in ask_all(Budgeted(plain), REQS, workers=2)] == \
        [f"물음 {i} 답" for i in range(4)]
    b, batches, _ = _backend()
    b.batched = False                                        # 묶음 길이 있어도 꺼져 있으면 하나씩
    assert [r.text for r in ask_all(Budgeted(b, prices=b.prices), REQS)] == ["하나씩 답"] * 4
    assert batches.created == []
    b.batched = True
    assert [r.text for r in ask_all(Budgeted(b, prices=b.prices), REQS)] == ["답"] * 4
    assert len(batches.created) == 1
    assert ask_all(Budgeted(b, prices=b.prices), []) == []


def test_the_batch_switch_reaches_the_backend_and_play_still_asks_one_by_one(monkeypatch, tmp_path):
    import argparse

    from kkumteul.llm_village.run import real_backend
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    a = NS(max_calls=1, max_usd=1.0, model="claude-haiku-5-5", effort="low", max_tokens=None,
           spend_ledger=str(tmp_path / "spend.json"), batch=True)
    assert real_backend(argparse.ArgumentParser(), a)[0].batched is True
    a.batch = False
    assert real_backend(argparse.ArgumentParser(), a)[0].batched is False
    b, batches, _ = _backend()                               # 놀이의 `ask`는 묶음을 안 탄다
    assert b.ask(REQS[0]).text == "하나씩 답" and batches.created == []


@pytest.mark.parametrize("mod", ["run", "seam_run", "seam_ceiling", "seam_spread",
                                 "react_authority"])
def test_every_tool_that_asks_one_shot_questions_has_the_batch_switch(mod, capsys):
    import importlib
    with pytest.raises(SystemExit):
        importlib.import_module(f"kkumteul.llm_village.{mod}").main(["--help"])
    assert "--batch" in capsys.readouterr().out


def test_one_miss_in_a_small_batch_is_still_asked_again(tmp_path):
    bud, b, _ = _bud(tmp_path, Batches(lambda i, p: _err() if i == 0 else _ok("답")))
    assert [r.text for r in bud.ask_many(REQS)] == ["하나씩 답", "답", "답", "답"]
    bud.close()
