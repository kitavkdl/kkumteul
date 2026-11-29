"""LLM 마을 설정. 숫자는 모두 임시 결정이다(설계 노트 1절)."""
from dataclasses import dataclass

OBJECT_GLYPHS = ("●", "▲", "■", "◆", "★", "✚")


@dataclass(frozen=True)
class VillageConfig:
    n_agents: int = 8        # 짝수
    n_objects: int = 4
    n_symbols: int = 8
    n_rounds: int = 60       # 가짜 학습기 눈금: 30바퀴는 빠듯하다(설계 노트 1-8)
    memory_len: int = 12     # 자기가 겪은 최근 만남 수
    scramble: bool = False   # 음성 대조: 받는 기호를 무작위로 바꿔 건넨다
    seed: int = 0            # 마을 씨앗(짝 · 역할 · 대상 · 목록 순서)
    final_window: int = 10   # 판정에 쓰는 끝 바퀴 수

    @property
    def objects(self):
        return list(OBJECT_GLYPHS[: self.n_objects])
