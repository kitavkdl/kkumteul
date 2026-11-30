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
    # 앞 주고받음 — [역할, 글] 짝의 목록("user"로 시작해 번갈고 "assistant"로 끝난다). 그 뒤에 `user`가
    # 오늘의 물음으로 붙는다. None이면 요청 꼴이 이 칸이 생기기 전과 글자까지 같다(설계 노트 16-1)
    prior: list | None = None


def messages_of(req):
    """모델에 보내는 차례 목록 — 앞 주고받음(있으면) 뒤에 오늘의 물음. 꼴이 틀리면 보내기 전에 멈춘다."""
    prior = getattr(req, "prior", None)
    if prior is None:
        return [{"role": "user", "content": req.user}]
    roles = [r for r, _ in prior]
    if not prior or roles != ["user", "assistant"] * (len(prior) // 2) \
            or not all(isinstance(t, str) and t for _, t in prior):
        raise ValueError("앞 주고받음은 user로 시작해 번갈고 assistant로 끝나는, 빈 글 없는 "
                         f"[역할, 글] 짝이어야 한다: {roles}")
    return [*({"role": r, "content": t} for r, t in prior), {"role": "user", "content": req.user}]


def in_chars(req):
    """모델이 읽는 글자 수 — 지시문 · 앞 주고받음 · 물음(값 어림과 계량기가 같이 쓴다)."""
    return len(req.system) + len(req.user) + \
        sum(len(t) for _, t in getattr(req, "prior", None) or ())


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
