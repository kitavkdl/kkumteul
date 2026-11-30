"""모델 백엔드의 꼴. 엔진은 `ask(Request) -> Reply`만 안다."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field


@dataclass
class Request:
    kind: str                 # "speak" | "listen" | "free" | "seam-day"
    system: str
    user: str
    options: list | None      # 고를 수 있는 답(글자 그대로). None이면 자유 서술
    info: dict = field(default_factory=dict)  # 가짜 백엔드 · 기록용(실제 모델에는 안 감)
    fields: dict | None = None  # 여러 칸으로 답할 때: 칸 이름 → 고를 목록(None이면 글)


@dataclass
class Reply:
    text: str
    thinking: str = ""
    in_tokens: int = 0
    out_tokens: int = 0
    stop: str = ""            # 답이 무효가 된 까닭("refusal[:분류]" · "max_tokens") — 온전한 답은 빈 글


@dataclass
class BatchMiss:
    """묶음에서 답을 못 받은 물음 하나(값은 안 나간다)."""
    kind: str                 # "errored" | "expired" | "canceled" | "missing"
    detail: str = ""
    retry: bool = True        # 하나씩 다시 물어도 되는가 — 꼴이 틀려 거절된 물음은 아니다


class BatchPending(RuntimeError):
    """보낸 묶음의 답을 아직 못 받았다 — 같은 명령을 다시 돌리면 다시 보내지 않고 이어받는다."""


class BatchFailed(RuntimeError):
    """묶음의 물음이 꼴이 틀려 거절됐거나 너무 많이 비었다 — 하나씩 다시 묻지 않고 멈춘다."""


def ask_all(backend, reqs, workers=1):
    """한 번 묻고 끝나는 물음들의 답(물음 차례 그대로).

    백엔드가 묶음 길을 켰으면(`batched`) 묶음 하나로 보낸다 — 값이 싸고 답이 늦다. 아니면
    동시에 하나씩 묻는다. 앞 답이 다음 물음이 되는 놀이에는 쓰지 않는다.
    """
    reqs = list(reqs)
    if getattr(backend, "batched", False) and hasattr(backend, "ask_many"):
        return backend.ask_many(reqs)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return list(ex.map(backend.ask, reqs))
