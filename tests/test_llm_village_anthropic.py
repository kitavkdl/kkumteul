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
