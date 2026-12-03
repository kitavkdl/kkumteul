"""LLM 마을 — 앞 주고받음 통로(`Request.prior`)의 시험. 가짜 client를 넣는다(실제 호출 없음).

앞 주고받음이 없는 요청은 꼴이 글자까지 그대로여야 한다(옛 실행 폴더의 지문 · 값 어림이 안 바뀐다).
"""
import json
from types import SimpleNamespace as NS

import pytest

from kkumteul.llm_village.anthropic_backend import AnthropicBackend
from kkumteul.llm_village.backend import Reply, Request, in_chars, messages_of
from kkumteul.llm_village.config import RESERVE_IN_OVERHEAD, RESERVE_TOKENS_PER_CHAR
from kkumteul.llm_village.record import _sample
from kkumteul.llm_village.run import Budgeted

PLAIN = Request("react-day", "지시문", "오늘 물음", None, {}, {"돌": ["가", "나"], "공책": None})
PRIOR = [["user", "어제 물음"], ["assistant", '{"돌": "가", "공책": ""}']]
TURN = Request("react-day", "지시문", "오늘 물음", None, {}, {"돌": ["가", "나"], "공책": None},
               prior=PRIOR)


class _Client:
    def __init__(self):
        self.calls, self.messages = [], self

    def create(self, **kw):
        self.calls.append(kw)
        return NS(content=[NS(type="text", text='{"돌": "가", "공책": ""}')],
                  stop_reason="end_turn", usage=NS(input_tokens=10, output_tokens=5))


def test_a_request_has_no_prior_unless_one_is_given():
    assert PLAIN.prior is None
    assert messages_of(PLAIN) == [{"role": "user", "content": "오늘 물음"}]
    assert in_chars(PLAIN) == len("지시문") + len("오늘 물음")


def test_prior_turns_come_before_today_and_today_stays_the_last_user_turn():
    assert messages_of(TURN) == [{"role": "user", "content": "어제 물음"},
                                 {"role": "assistant", "content": '{"돌": "가", "공책": ""}'},
                                 {"role": "user", "content": "오늘 물음"}]
    assert in_chars(TURN) == in_chars(PLAIN) + sum(len(t) for _, t in PRIOR)


@pytest.mark.parametrize("bad", [
    [["assistant", "답"]],                                   # user로 시작해야 한다
    [["user", "물음"]],                                      # assistant로 끝나야 한다(오늘 물음이 뒤에 온다)
    [["user", "물음"], ["user", "또"], ["assistant", "답"]],   # 번갈아야 한다
    [["user", "물음"], ["system", "끼어듦"]],                 # 모르는 역할
    [["user", "물음"], ["assistant", ""]],                   # 빈 글은 API가 안 받는다
    [],                                                      # 빈 목록은 None으로 적는다
])
def test_a_malformed_prior_is_refused_before_anything_is_sent(bad):
    req = Request("react-day", "지시문", "오늘 물음", None, prior=bad)
    with pytest.raises(ValueError):
        messages_of(req)
    c = _Client()
    with pytest.raises(ValueError):
        AnthropicBackend("claude-haiku-5-5", effort="low", client=c).ask(req)
    assert c.calls == []


def test_the_real_backend_sends_the_prior_and_charges_for_its_length():
    c = _Client()
    b = AnthropicBackend("claude-haiku-5-5", effort="low", client=c, max_tokens=100)
    b.ask(TURN)
    b.ask(PLAIN)
    assert c.calls[0]["messages"] == messages_of(TURN)
    assert c.calls[1]["messages"] == [{"role": "user", "content": "오늘 물음"}]
    assert {k: v for k, v in c.calls[0].items() if k != "messages"} == \
        {k: v for k, v in c.calls[1].items() if k != "messages"}      # 다른 칸은 그대로
    extra = sum(len(t) for _, t in PRIOR) * RESERVE_TOKENS_PER_CHAR * b.prices[0] / 1e6
    assert b.ceiling_usd(TURN) == pytest.approx(b.ceiling_usd(PLAIN) + extra)
    n_in = (len("지시문") + len("오늘 물음")) * RESERVE_TOKENS_PER_CHAR + RESERVE_IN_OVERHEAD
    assert b.ceiling_usd(PLAIN) == (n_in * b.prices[0] + 100 * b.prices[1]) / 1e6


def test_a_batch_carries_the_prior_too():
    made = []
    batches = NS(create=lambda requests: made.append(list(requests)) or NS(id="b1"),
                 retrieve=lambda i: NS(processing_status="ended"),
                 results=lambda i: [])
    b = AnthropicBackend("claude-haiku-5-5", effort="low", batch=True,
                         client=NS(messages=NS(batches=batches)))
    b.ask_batch([TURN, PLAIN])
    assert [r["params"]["messages"] for r in made[0]] == [messages_of(TURN), messages_of(PLAIN)]


class _Echo:
    def ask(self, req):
        return Reply("답", thinking="속")

    def ask_batch(self, reqs, state_dir=None, on_new=None):
        on_new()
        return [self.ask(r) for r in reqs], None

    batched, batch_discount = True, 0.5


def test_the_meter_counts_the_prior_as_input_characters():
    bud = Budgeted(_Echo())
    bud.ask(PLAIN)
    assert bud.meter["in_chars"] == in_chars(PLAIN)
    bud.ask(TURN)
    assert bud.meter["in_chars"] == in_chars(PLAIN) + in_chars(TURN)
    many = Budgeted(_Echo())
    many.ask_many([TURN, PLAIN])
    assert many.meter["in_chars"] == in_chars(PLAIN) + in_chars(TURN)


def test_the_sheet_sample_shows_a_prior_only_when_there_is_one():
    assert _sample(PLAIN) == {"user": "오늘 물음", "options": None,
                              "fields": {"돌": ["가", "나"], "공책": None}}
    assert _sample(TURN) == {**_sample(PLAIN), "prior": PRIOR}
    json.dumps(_sample(TURN))
