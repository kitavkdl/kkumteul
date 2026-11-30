"""실제 모델 백엔드(Anthropic Messages API).

유료 호출이다 — 실행기의 호출 수 · 금액 상한 없이 쓰지 않는다. API 키는 SDK가
환경에서 읽는다(코드 · 기록에 남기지 않는다). 모델에 가는 것은 지시문과 물음뿐이고
`Request.info`(가짜 백엔드 · 기록용)는 보내지 않는다.

표본 뽑기 손잡이(temperature 등)는 최신 모델이 받지 않아 보내지 않는다. "고정"은
모델 ID · 노력도를 기록에 남기는 것으로 대신한다(설계 노트 4절).
"""
import json

from .backend import Reply
from .config import (MODEL_MAX_TOKENS, MODEL_PRICES, MODEL_TIMEOUT_S, RESERVE_IN_OVERHEAD,
                     RESERVE_TOKENS_PER_CHAR)


class AnthropicBackend:
    def __init__(self, model, effort, max_tokens=MODEL_MAX_TOKENS, client=None, prices=None):
        if prices is None and model not in MODEL_PRICES:
            raise ValueError(f"'{model}'의 값을 모른다 — prices=(입력, 출력)을 적는다")
        if client is None:
            import anthropic
            # 다시 보내기는 실행기의 계량기가 한다(다시 보낸 것도 세려고) — SDK 것은 끈다
            client = anthropic.Anthropic(max_retries=0, timeout=MODEL_TIMEOUT_S)
        self.model, self.effort, self.max_tokens, self.client = \
            model, effort, max_tokens, client
        self.prices = prices or MODEL_PRICES[model]

    def describe(self):
        return {"backend": "anthropic", "model": self.model, "effort": self.effort,
                "thinking": "adaptive/summarized", "max_tokens": self.max_tokens,
                "fake": False}

    def ceiling_usd(self, req):
        """이 호출이 쓸 수 있는 가장 큰 값 — 입력은 글자 수로 넉넉히, 출력은 상한까지."""
        n_in = (len(req.system) + len(req.user)) * RESERVE_TOKENS_PER_CHAR + RESERVE_IN_OVERHEAD
        return (n_in * self.prices[0] + self.max_tokens * self.prices[1]) / 1e6

    def classify(self, exc):
        """(다시 보낼까, 값이 나갔을 수 있나, 기다릴 초 | None).

        오류 응답(4xx · 5xx)은 값을 치르지 않은 것으로 본다(임시 판단 — 청구서로 확인).
        답을 못 받은 채 끊긴 요청(시간 초과 · 연결 오류)은 서버가 끝까지 만들었을 수
        있으니 값이 나간 것으로 친다. 모르는 오류도 그렇게 친다.
        """
        import anthropic
        if isinstance(exc, anthropic.APIStatusError):
            h = exc.response.headers
            again = (exc.status_code in (408, 409, 429) or exc.status_code >= 500) \
                and h.get("x-should-retry") != "false"
            try:
                wait = float(h["retry-after"]) if again else None
            except (KeyError, ValueError):
                wait = None
            return again, False, wait
        if isinstance(exc, anthropic.APIConnectionError):
            return True, True, None
        return False, True, None

    def ask(self, req):
        output_config = {"effort": self.effort}
        fields = getattr(req, "fields", None)
        if fields is not None:                 # 여러 칸 — 고를 칸은 enum, 글 칸은 string
            output_config["format"] = {"type": "json_schema", "schema": {
                "type": "object",
                "properties": {k: {"type": "string", **({"enum": list(v)} if v else {})}
                               for k, v in fields.items()},
                "required": list(fields), "additionalProperties": False}}
        elif req.options is not None:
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
        stop = ""
        if resp.stop_reason in ("refusal", "max_tokens"):
            text = ""                      # 무효 답으로 센다(엔진이 다시 묻지 않는다)
            kind = getattr(getattr(resp, "stop_details", None), "category", None)
            stop = resp.stop_reason + (f":{kind}" if kind else "")   # 까닭은 기록에 남긴다
        elif fields is not None:
            try:
                text = text if isinstance(json.loads(text), dict) else ""
            except ValueError:
                text = ""
        elif req.options is not None:
            try:
                text = json.loads(text)["choice"]
            except (ValueError, KeyError, TypeError):
                text = ""
        return Reply(text=text, thinking=thinking, in_tokens=resp.usage.input_tokens,
                     out_tokens=resp.usage.output_tokens, stop=stop)
