"""LLM 마을 — 실제 모델 백엔드의 요청 꼴 시험. 가짜 client를 넣는다(실제 호출 없음)."""
import json
from types import SimpleNamespace as NS

import pytest

from kkumteul.llm_village.anthropic_backend import AnthropicBackend
from kkumteul.llm_village.backend import Request


class FakeClient:
    def __init__(self, text, stop_reason="end_turn", thinking="속생각 요약"):
        self.calls, self._text, self._stop, self._thinking = [], text, stop_reason, thinking
        self.messages = self

    def create(self, **kw):
        self.calls.append(kw)
        return NS(content=[NS(type="thinking", thinking=self._thinking),
                           NS(type="text", text=self._text)],
                  stop_reason=self._stop, usage=NS(input_tokens=120, output_tokens=30))


PICK = Request("speak", "지시문", "물음", ["bcd", "fgh", "●"],
               {"agent": 3, "nonce": "r0", "memory": [{"secret": 1}]})
FREE = Request("free", "지시문", "닮은 것 물음", None, {"agent": 3})


def test_choice_request_constrains_the_answer_to_the_listed_options():
    c = FakeClient(json.dumps({"choice": "fgh"}))
    rep = AnthropicBackend("claude-haiku-5-5", effort="low", client=c).ask(PICK)
    kw = c.calls[0]
    assert set(kw) == {"model", "max_tokens", "system", "messages", "thinking",
                       "output_config"}                       # 표본 뽑기 손잡이 · info는 안 감
    assert kw["model"] == "claude-haiku-5-5" and kw["system"] == "지시문"
    assert kw["messages"] == [{"role": "user", "content": "물음"}]
    assert kw["thinking"] == {"type": "adaptive", "display": "summarized"}
    assert kw["output_config"]["effort"] == "low"
    schema = kw["output_config"]["format"]["schema"]
    assert kw["output_config"]["format"]["type"] == "json_schema"
    assert schema["properties"]["choice"]["enum"] == ["bcd", "fgh", "●"]
    assert schema["required"] == ["choice"] and schema["additionalProperties"] is False
    assert (rep.text, rep.thinking, rep.in_tokens, rep.out_tokens) == \
        ("fgh", "속생각 요약", 120, 30)


def test_free_request_has_no_format_and_returns_the_text_as_is():
    c = FakeClient("서로 암호를 맞추는 일 같다.")
    rep = AnthropicBackend("claude-haiku-5-5", effort="low", client=c).ask(FREE)
    assert "format" not in c.calls[0]["output_config"]
    assert rep.text == "서로 암호를 맞추는 일 같다."


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_refused_or_cut_off_answers_come_back_empty_but_still_counted(stop):
    c = FakeClient(json.dumps({"choice": "fgh"}), stop_reason=stop)
    rep = AnthropicBackend("claude-haiku-5-5", effort="low", client=c).ask(PICK)
    assert rep.text == "" and rep.in_tokens == 120 and rep.out_tokens == 30


def test_unparseable_answer_comes_back_empty():
    rep = AnthropicBackend("claude-haiku-5-5", effort="low",
                           client=FakeClient("fgh 같다")).ask(PICK)
    assert rep.text == ""


def test_describe_records_model_and_effort_and_prices_are_known_or_required():
    b = AnthropicBackend("claude-sonnet-5-5", effort="medium", client=FakeClient(""))
    assert b.describe() == {"backend": "anthropic", "model": "claude-sonnet-5-5",
                            "effort": "medium", "thinking": "adaptive/summarized",
                            "max_tokens": b.max_tokens, "fake": False}
    assert b.prices == (2.0, 10.0)
    with pytest.raises(ValueError):
        AnthropicBackend("claude-unknown-9", effort="low", client=FakeClient(""))
    assert AnthropicBackend("claude-unknown-9", effort="low", client=FakeClient(""),
                            prices=(1.0, 2.0)).prices == (1.0, 2.0)


def _status_error(cls, code, headers=None):
    import httpx2
    resp = httpx2.Response(code, headers=headers or {},
                           request=httpx2.Request("POST", "https://example.invalid"))
    return cls("m", response=resp, body=None)


def test_errors_are_sorted_into_send_again_and_maybe_charged():
    import anthropic
    import httpx2
    b = AnthropicBackend("claude-haiku-5-5", effort="low", client=FakeClient(""))
    req = httpx2.Request("POST", "https://example.invalid")
    # (다시 보낼까, 값이 나갔을 수 있나, 기다릴 초)
    assert b.classify(_status_error(anthropic.RateLimitError, 429, {"retry-after": "7"})) \
        == (True, False, 7.0)
    assert b.classify(_status_error(anthropic.InternalServerError, 529)) == (True, False, None)
    assert b.classify(_status_error(anthropic.BadRequestError, 400)) == (False, False, None)
    assert b.classify(_status_error(anthropic.InternalServerError, 500,
                                    {"x-should-retry": "false"})) == (False, False, None)
    assert b.classify(anthropic.APITimeoutError(request=req)) == (True, True, None)
    assert b.classify(anthropic.APIConnectionError(request=req)) == (True, True, None)
    assert b.classify(ValueError("모르는 오류")) == (False, True, None)


def test_the_worst_cost_of_one_call_covers_a_full_length_answer():
    from kkumteul.llm_village.config import RESERVE_IN_OVERHEAD, RESERVE_TOKENS_PER_CHAR
    b = AnthropicBackend("claude-sonnet-5-5", effort="low", client=FakeClient(""),
                         max_tokens=4000)
    n_in = len("지시문" + "물음") * RESERVE_TOKENS_PER_CHAR + RESERVE_IN_OVERHEAD
    assert b.ceiling_usd(PICK) == pytest.approx((n_in * 2.0 + 4000 * 10.0) / 1e6)
    assert RESERVE_TOKENS_PER_CHAR >= 4          # UTF-8 한 글자는 많아야 4바이트


def test_the_sdk_does_not_send_again_on_its_own(monkeypatch):
    from kkumteul.llm_village.config import MODEL_TIMEOUT_S
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-real-key")
    c = AnthropicBackend("claude-haiku-5-5", effort="low").client
    assert c.max_retries == 0 and c.timeout == MODEL_TIMEOUT_S


FIELDS = Request("seam-day", "지시문", "오늘", None, {"agent": 1},
                 fields={"움직임": ["머문다", "동"], "바구니": ["붉은빛", "흰빛"],
                         "말": None, "공책": None})


def test_fields_request_asks_for_one_object_with_every_field():
    body = json.dumps({"움직임": "동", "바구니": "흰빛", "말": "", "공책": "글"},
                      ensure_ascii=False)
    c = FakeClient(body)
    rep = AnthropicBackend("claude-haiku-5-5", effort="low", client=c).ask(FIELDS)
    fmt = c.calls[0]["output_config"]["format"]
    schema = fmt["schema"]
    assert fmt["type"] == "json_schema" and schema["additionalProperties"] is False
    assert schema["required"] == ["움직임", "바구니", "말", "공책"]
    assert schema["properties"]["움직임"] == {"type": "string", "enum": ["머문다", "동"]}
    assert schema["properties"]["말"] == {"type": "string"}      # 길이 제한은 못 건다
    assert "info" not in json.dumps(c.calls[0], ensure_ascii=False)
    assert json.loads(rep.text)["바구니"] == "흰빛"               # 엔진이 읽는 꼴 그대로


@pytest.mark.parametrize("text,stop", [("{깨진", "end_turn"), ("[1]", "end_turn"),
                                       ("{}", "refusal"), ("{}", "max_tokens")])
def test_fields_answer_that_is_not_an_object_or_was_cut_becomes_invalid(text, stop):
    c = FakeClient(text, stop_reason=stop)
    assert AnthropicBackend("claude-haiku-5-5", effort="low", client=c).ask(FIELDS).text == ""


def test_a_voided_answer_carries_why_it_stopped_and_a_whole_answer_carries_nothing():
    class Refusing(FakeClient):
        def create(self, **kw):
            resp = super().create(**kw)
            resp.stop_details = NS(type="refusal", category="reasoning_extraction")
            return resp

    ask = AnthropicBackend("claude-haiku-5-5", effort="low",
                           client=Refusing("{}", stop_reason="refusal")).ask
    assert ask(PICK).stop == "refusal:reasoning_extraction"
    for stop in ("refusal", "max_tokens"):
        b = AnthropicBackend("claude-haiku-5-5", effort="low",
                             client=FakeClient("{}", stop_reason=stop))
        assert b.ask(PICK).stop == stop
    whole = AnthropicBackend("claude-haiku-5-5", effort="low",
                             client=FakeClient(json.dumps({"choice": "fgh"}))).ask(PICK)
    assert whole.stop == ""
