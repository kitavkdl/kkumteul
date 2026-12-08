"""개체별 평생 배움 끔(learn_off_frac).

표시 `s.learn_off`(int8 0/1)는 u01(seed, S_LEARN_OFF, 개체 id) < learn_off_frac — 상태 없는 해시라 저장 · 해시에 넣지 않고
다시 셈한다. 유전되지 않는다. numba 안에서는 `s.learn_off[i] != 0`으로 읽는다(prange에는 배열 `s.learn_off`를 직접 넘긴다).

갱신 자리를 하나하나 막지 않는다. 배움 커널은 그대로 돌고(비용도 그대로), 스텝 끝에 `reset`이 표시 1인 개체의 **배운 값**을
갓 태어난 값으로 되돌린다: 0(kernels._reset_body · brain2.init_agent가 비우는 값), 문 G · N만 유전자 go0 · nogo0(brain2.init_go_nogo).
소뇌 · 해마 사건 기록 · 위치 어림 · 작업 기억 · 활동 흔적 · 눈금용 느린 평균 · 겉질 가지치기는 건드리지 않는다. 유전자(b2g)는 읽기만 한다.
맛 기억(taste_m)과 남 보고 배우기는 여기서 되돌리지 않는다(그 자리에서 s.learn_off를 읽어 막는다).
"""
from numba import njit, prange

from . import brain2 as b2m
from .lexicon import N_WORDS
from .rng import S_LEARN_OFF, u01


@njit(cache=True)
def _mark(alive, egg_t, ids, flag, seed, frac):
    for j in range(alive.shape[0]):
        on = (alive[j] or egg_t[j] != 0) and u01(seed, S_LEARN_OFF, ids[j], 0) < frac
        flag[j] = 1 if on else 0


def mark(s, cfg) -> None:
    """산 개체 · 알 · 태아 칸의 표시를 다시 셈한다(죽은 칸은 0). frac이 0이면 모두 0."""
    _mark(s.alive, s.egg_t, s.ids, s.learn_off, int(cfg.seed), float(cfg.learn_off_frac))


@njit(cache=True, parallel=True)
def _reset_old(flag, Hin, Hrec, elig_in, elig_rec, link):
    """뇌 2.0 밖의 배운 값: 겉질 빠른 겹(옛 평생 몫) · 노드 섭동의 자격 흔적 · 옛 호기심의 이어짐 횟수."""
    for i in prange(flag.shape[0]):
        if flag[i] == 0:
            continue
        Hin[i, :, :] = 0.0
        Hrec[i, :, :] = 0.0
        elig_in[i, :, :] = 0.0
        elig_rec[i, :, :] = 0.0
        link[i, :, :] = 0.0


@njit(cache=True, parallel=True)
def _reset_b2(flag, b2, b2g, L):
    """뇌 2.0 줄 안의 배운 값. 병렬 커널이라 배열을 직접 받는다(제 줄만 쓴다)."""
    nx, nk, nc, H = L[b2m.L_NX], L[b2m.L_NK], L[b2m.L_NC], L[b2m.L_H]
    for i in prange(flag.shape[0]):
        if flag[i] == 0:
            continue
        b = b2[i]
        b[L[b2m.K_CTX_SLOW]:L[b2m.K_CTX_USE]] = 0.0                         # 겉질 굳은 겹(빠른 겹 Hin · Hrec는 _reset_old)
        b[L[b2m.K_V_W]:L[b2m.K_V_W] + nx + nk] = 0.0                        # 비평가 v
        b[L[b2m.K_V_E]:L[b2m.K_V_E] + nx + nk] = 0.0                        # 그 흔적
        b2m.init_go_nogo(b, b2g[i], L)                                      # Go · NoGo = 유전자 처음 값
        b[L[b2m.K_GATE_E]:L[b2m.K_GATE_E] + nc * nx] = 0.0                  # 문 자격 흔적
        b[L[b2m.K_AM_W]:L[b2m.K_AM_W] + b2m.N_US * b2m.N_Z] = 0.0           # 편도체 연합
        b[L[b2m.K_AM_E]:L[b2m.K_AM_E] + b2m.N_US * b2m.N_CTX] = 0.0         # 소거
        b[L[b2m.K_AM_ASSOC]:L[b2m.K_AM_ASSOC] + b2m.N_Z] = 0.0              # 1 − 연합 가능성
        b[L[b2m.K_HP_CA]:L[b2m.K_HP_CA] + b2m.N_CA * b2m.CA_W] = 0.0        # 해마 개체 칸
        b[L[b2m.K_SR_M]:L[b2m.K_SR_M] + b2m.N_HEV * b2m.N_HEV] = 0.0        # 이어짐 지도 M
        b[L[b2m.K_SOC_W]:L[b2m.K_SOC_W] + b2m.N_SOCG * b2m.N_SOCY] = 0.0    # 사회 예측
        b[L[b2m.K_SOC_YH]:L[b2m.K_SOC_YH] + b2m.N_SOCY] = 0.0               # 그 가중치로 낸 다음 스텝 예측
        k = L[b2m.K_COMBO]
        b[k + b2m.CB_DW:k + b2m.CB_FEAT] = 0.0                              # 조합 고르기의 배운 몫 · 흔적
        k = L[b2m.K_COMBO2]
        b[k + b2m.C2_DW:k + b2m.C2_SIG] = 0.0                               # 둘째 묶음(붙든 서명은 둔다)
        b[L[b2m.K_LANG_W]:L[b2m.K_LANG_W] + N_WORDS * H] = 0.0              # 말 부위의 평생 배움 셋: 말하기 W
        b[L[b2m.K_LANG_V]:L[b2m.K_LANG_V] + N_WORDS * N_WORDS] = 0.0        # 듣기 V
        k = L[b2m.K_LANG_H]
        b[k + b2m.HR_Q0:k + b2m.HR_G0] = 0.0                                # 듣기 보상 Q · 흔적


def reset(s, brain2_on: bool) -> None:
    """표시 1인 칸(산 개체 · 알 · 태아)의 배운 값을 갓 태어난 값으로. 표시 0은 안 건드린다."""
    _reset_old(s.learn_off, s.Hin, s.Hrec, s.elig_in, s.elig_rec, s.link)
    if brain2_on:
        _reset_b2(s.learn_off, s.b2, s.b2g, s.b2_l)


@njit(cache=True)
def _drop_recall(flag, b2, col):
    for i in range(flag.shape[0]):
        if flag[i] != 0:
            b2[i, col + b2m.SRS_V] = 0.0
            b2[i, col + b2m.SRS_VPREV] = 0.0


def drop_recall(s) -> None:
    """뇌 2.0의 pre와 post 사이: "떠올린 값"(이어짐 지도 + 좋았던 곳 값)은 pre가 스텝마다 다시 짓고 post의 비평가가 같은 스텝에
    읽으므로 스텝 끝의 되돌림이 못 닿는다. 읽기 전에 지금 값 · 앞 값을 함께 0으로 둔다(한쪽만 지우면 δ가 한쪽으로 쏠린다)."""
    _drop_recall(s.learn_off, s.b2, int(s.b2_l[b2m.K_SR_S]))
