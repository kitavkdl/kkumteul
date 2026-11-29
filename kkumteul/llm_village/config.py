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


@dataclass(frozen=True)
class JudgeConfig:
    """판정 문턱 — 결과를 보기 전에 적은 임시 결정(설계 노트 1-5 · 1-8)."""
    stand_level: float = 0.50    # (가1) 끝 바퀴 성공률이 이 값 이상이면 "섰다"
    stand_frac: float = 5 / 6    # (가1) 선 마을이 이 몫 이상(여섯 가운데 다섯)
    solid_level: float = 0.80    # (가2) 굳음 — 서술값
    gap_min: float = 0.30        # (나) 제 마을 통함 − 남의 마을 통함
    scramble_max: float = 0.45   # 도구 확인 ① 섞은 판의 끝 성공률 상한
    probe_gap_max: float = 0.15  # 도구 확인 ② 탐침 제 마을 통함과 놀이 성공률의 차
    invalid_max: float = 0.05    # 도구 확인 ③ 무효 답의 몫
    prior_peak: float = 0.35     # 혼자 하는 판의 으뜸 기호 몫(대상 평균)이 이보다 크면 "뾰족"
    amplify_min: float = 0.30    # C − C_prior가 이 값 이상이면 "집단 증폭"
