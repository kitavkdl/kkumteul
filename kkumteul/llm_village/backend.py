"""모델 백엔드의 꼴. 엔진은 `ask(Request) -> Reply`만 안다."""
from dataclasses import dataclass, field


@dataclass
class Request:
    kind: str                 # "speak" | "listen" | "free"
    system: str
    user: str
    options: list | None      # 고를 수 있는 답(글자 그대로). None이면 자유 서술
    info: dict = field(default_factory=dict)  # 가짜 백엔드 · 기록용(실제 모델에는 안 감)


@dataclass
class Reply:
    text: str
    thinking: str = ""
    in_tokens: int = 0
    out_tokens: int = 0
