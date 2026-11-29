"""실제 모델 백엔드(Anthropic Messages API).

유료 호출이다 — 실행기의 호출 수 · 금액 상한 없이 쓰지 않는다. API 키는 SDK가
환경에서 읽는다(코드 · 기록에 남기지 않는다). 모델에 가는 것은 지시문과 물음뿐이고
`Request.info`(가짜 백엔드 · 기록용)는 보내지 않는다.

표본 뽑기 손잡이(temperature 등)는 최신 모델이 받지 않아 보내지 않는다. "고정"은
모델 ID · 노력도를 기록에 남기는 것으로 대신한다(설계 노트 4절).
"""
import json

from .backend import Reply

# (입력, 출력) 백만 토큰당 달러 — 프롬프트 10만 토큰 이하 기준
PRICES = {"claude-haiku-5-5": (0.10, 0.50), "claude-sonnet-5-5": (2.0, 10.0),
          "claude-opus-5-5": (4.0, 20.0)}


class AnthropicBackend:
    def __init__(self, model, effort, max_tokens=4000, client=None, prices=None):
        if prices is None and model not in PRICES:
            raise ValueError(f"'{model}'의 값을 모른다 — prices=(입력, 출력)을 적는다")
        if client is None:
            import anthropic
            client = anthropic.Anthropic(max_retries=5)
        self.model, self.effort, self.max_tokens, self.client = \
            model, effort, max_tokens, client
        self.prices = prices or PRICES[model]

    def describe(self):
        return {"backend": "anthropic", "model": self.model, "effort": self.effort,
                "thinking": "adaptive/summarized", "max_tokens": self.max_tokens,
                "fake": False}

    def ask(self, req):
        output_config = {"effort": self.effort}
        if req.options is not None:
            output_config["format"] = {"type": "json_schema", "schema": {
                "type": "object",
                "properties": {"choice": {"type": "string", "enum": list(req.options)}},
                "required": ["choice"], "additionalProperties": False}}
        resp = self.client.messages.create(
            model=self.model, max_tokens=self.max_tokens, system=req.system,
            messages=[{"role": "user", "content": req.user}],
            thinking={"type": "adaptive", "display": "summarized"},
            output_config=output_config)
        text = "".join(b.text for b in resp.content if b.type == "text")
        thinking = "\n".join(b.thinking for b in resp.content if b.type == "thinking")
        if resp.stop_reason in ("refusal", "max_tokens"):
            text = ""                      # 무효 답으로 센다(엔진이 다시 묻지 않는다)
        elif req.options is not None:
            try:
                text = json.loads(text)["choice"]
            except (ValueError, KeyError, TypeError):
                text = ""
        return Reply(text=text, thinking=thinking, in_tokens=resp.usage.input_tokens,
                     out_tokens=resp.usage.output_tokens)
