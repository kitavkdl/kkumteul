"""실제 모델 백엔드(Anthropic Messages API).

유료 호출이다 — 실행기의 호출 수 · 금액 상한 없이 쓰지 않는다. API 키는 SDK가
환경에서 읽는다(코드 · 기록에 남기지 않는다). 모델에 가는 것은 지시문과 물음뿐이고
`Request.info`(가짜 백엔드 · 기록용)는 보내지 않는다.

표본 뽑기 손잡이(temperature 등)는 최신 모델이 받지 않아 보내지 않는다. "고정"은
모델 ID · 노력도를 기록에 남기는 것으로 대신한다(설계 노트 4절).
"""
import hashlib
import json
import time
from pathlib import Path

from .backend import BatchMiss, BatchPending, Reply
from .config import (BATCH_DISCOUNT, BATCH_POLL_S, BATCH_WAIT_MAX_S, MODEL_MAX_TOKENS,
                     MODEL_PRICES, MODEL_TIMEOUT_S, RESERVE_IN_OVERHEAD, RESERVE_TOKENS_PER_CHAR)


class AnthropicBackend:
    def __init__(self, model, effort, max_tokens=MODEL_MAX_TOKENS, client=None, prices=None,
                 batch=False, sleep=time.sleep):
        if prices is None and model not in MODEL_PRICES:
            raise ValueError(f"'{model}'의 값을 모른다 — prices=(입력, 출력)을 적는다")
        if client is None:
            import anthropic
            # 다시 보내기는 실행기의 계량기가 한다(다시 보낸 것도 세려고) — SDK 것은 끈다
            client = anthropic.Anthropic(max_retries=0, timeout=MODEL_TIMEOUT_S)
        self.model, self.effort, self.max_tokens, self.client = \
            model, effort, max_tokens, client
        self.prices = prices or MODEL_PRICES[model]
        # 묶음 길 — 한 번 묻고 끝나는 물음들만(`backend.ask_all`). 놀이의 `ask`는 그대로 하나씩
        self.batched, self.batch_discount, self._sleep = batch, BATCH_DISCOUNT, sleep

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

    def _params(self, req):
        """요청 하나의 꼴 — 하나씩 보낼 때와 묶음에 실을 때가 같다."""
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
        return {"model": self.model, "max_tokens": self.max_tokens, "system": req.system,
                "messages": [{"role": "user", "content": req.user}],
                "thinking": {"type": "adaptive", "display": "summarized"},
                "output_config": output_config}

    def _reply(self, resp, req):
        text = "".join(b.text for b in resp.content if b.type == "text")
        thinking = "\n".join(b.thinking for b in resp.content if b.type == "thinking")
        stop = ""
        if resp.stop_reason in ("refusal", "max_tokens"):
            text = ""                      # 무효 답으로 센다(엔진이 다시 묻지 않는다)
            kind = getattr(getattr(resp, "stop_details", None), "category", None)
            stop = resp.stop_reason + (f":{kind}" if kind else "")   # 까닭은 기록에 남긴다
        elif getattr(req, "fields", None) is not None:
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

    def ask(self, req):
        return self._reply(self.client.messages.create(**self._params(req)), req)

    def ask_batch(self, reqs, state_dir=None, on_new=None):
        """물음들을 묶음 하나로 보내고 끝날 때까지 기다린다 → (답들, 이어받은 묶음의 기록 | None).

        답들은 물음 차례 그대로 — 답을 받은 것은 `Reply`, 못 받은 것은 `BatchMiss`.
        `state_dir`을 주면 묶음 번호를 거기 적어 둔다(`batch-<물음들의 지문>.json`). 보낸 뒤
        답을 못 받고 끝난 실행을 같은 물음으로 다시 돌리면 다시 보내지 않고 그 묶음을 이어받는다.
        답을 다 받은 묶음은 다시 쓰지 않는다(같은 물음을 또 물으면 새 표본이다).
        `on_new()`는 새 묶음을 보내기 직전에 불린다 — 상한을 넘기면 거기서 멈추고, 돌려준
        것은 묶음 기록에 같이 적힌다. 보낸 뒤의 탈은 모두 `BatchPending`이다.
        """
        params = [self._params(r) for r in reqs]
        path = old = None
        if state_dir is not None:
            mark = hashlib.sha256(json.dumps(params, sort_keys=True, ensure_ascii=False)
                                  .encode()).hexdigest()[:12]
            path = Path(state_dir) / f"batch-{mark}.json"
            if path.exists():
                got = json.loads(path.read_text())
                old = got if got.get("status") == "sent" else None
        state = old
        if state is None:
            extra = on_new() if on_new else None
            batch = self.client.messages.batches.create(
                requests=[{"custom_id": f"r{i}", "params": p} for i, p in enumerate(params)])
            state = {"id": batch.id, "n": len(params), "status": "sent", **(extra or {})}
            self._keep(path, state)
        try:
            self._wait(state["id"])
            got = {r.custom_id: r.result for r in self.client.messages.batches.results(state["id"])}
        except BatchPending:
            raise
        except Exception as exc:
            raise BatchPending(f"묶음 {state['id']}의 답을 못 받았다({type(exc).__name__}) — "
                               "같은 명령을 다시 돌리면 이어받는다") from exc
        out = [self._item(got.get(f"r{i}"), r) for i, r in enumerate(reqs)]
        self._keep(path, {**state, "status": "done"})
        return out, old

    @staticmethod
    def _keep(path, state):
        if path is not None:
            tmp = path.with_name(path.name + ".tmp")
            tmp.write_text(json.dumps(state, ensure_ascii=False))
            tmp.replace(path)

    def _wait(self, batch_id):
        waited = 0
        while True:
            try:
                ended = self.client.messages.batches.retrieve(batch_id).processing_status == "ended"
            except Exception as exc:
                if not self.classify(exc)[0]:      # 지나가는 탈(연결 · 5xx · 429)만 넘긴다
                    raise
                ended = False
            if ended:
                return
            if waited >= BATCH_WAIT_MAX_S:
                raise BatchPending(f"묶음 {batch_id}이 {waited}초가 지나도 안 끝났다 — "
                                   "같은 명령을 다시 돌리면 이어받는다")
            self._sleep(BATCH_POLL_S)
            waited += BATCH_POLL_S

    def _item(self, res, req):
        if res is None:
            return BatchMiss("missing")
        if res.type == "succeeded":
            return self._reply(res.message, req)
        if res.type == "errored":
            err = getattr(res.error, "error", res.error)
            kind = getattr(err, "type", "") or ""
            return BatchMiss("errored", f"{kind}: {getattr(err, 'message', '')}",
                             retry="invalid_request" not in kind)
        return BatchMiss(res.type)
