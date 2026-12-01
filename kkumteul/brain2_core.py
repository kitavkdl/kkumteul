"""뇌 2.0 "가" 단계의 부위 함수. 모두 한 개체의 줄(b · g)만 만진다 — 세계 갈고리와 시험 틀(Lab)이 같은 함수를 부른다.

배치표 L · 설정 묶음 P · 블록 상수(K_ · G_)는 brain2.py에 있다. 병렬 커널이 부르므로 상태 묶음을 거치지 않고 배열을 직접 받는다.
틀 조각(조각 1)에서는 부위가 모두 비어 있다 — 뒤 조각이 제 함수를 채운다.
  stem_step  뇌간 · 시상하부(조각 2)      nm_step    조절물질 핵(조각 3)       thal_step  시상(조각 4)
  bg_step    기저핵(조각 5 · 6)           motor_step 운동핵(조각 6)           brain_cost 뇌 값(조각 6)
"""
from numba import njit


@njit(cache=True)
def stem_step(b, g, L, P, body):
    """① 뇌간 · 시상하부: 충동 · 타고난 보상 · 공격 각성 · 잠 스위치."""
    return


@njit(cache=True)
def thal_step(b, g, L, P, obs, groups):
    """② 시상: 적응 · 이득 · 정규화 · 문. obs를 제자리에서 덮는다."""
    return


@njit(cache=True)
def bg_step(b, g, L, P, h, n_hidden, key_id, step):
    """⑦ 기저핵: 입력 x̂ · 작업 기억 칸 · 사건 시계 · 비평가 · Go/NoGo 문."""
    return


@njit(cache=True)
def nm_step(b, g, L, P, body):
    """⑧ 조절물질 핵: 터짐 일곱과 깔린 수치."""
    return


@njit(cache=True)
def motor_step(b, g, L, P, act, out_map):
    """⑩ 운동핵: act를 문 지난 명령으로 덮는다. 비어 있으면 겉질의 제안이 그대로 나간다."""
    return


@njit(cache=True)
def brain_cost(b, g, L, P):
    """이번 스텝의 뇌 값(에너지). 쉬는 값 + 활동비 + 배움 값."""
    return 0.0
