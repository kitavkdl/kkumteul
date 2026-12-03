"""판 띄우기 전 자동 검사(preflight).

왜: 배움 · 기억 · 사회 회로를 꺼 둔 채(또는 학습률 0으로) 판을 돌리고 "안 나온다"고 결론 낸 일이 여러 번 있었다.
켬 팔(D 판)의 설정을 넣으면, 켜져 있어야 할 장치가 하나라도 꺼져 있거나 그 학습률 · 이득이 0이면 실패하는 검사다. 판을 띄우기 직전에 돌린다.

검사 목록은 아래 표(CONFIG_ROWS · GENE_ROWS)가 전부다. 새 장치(몸 · 번식 · 환경 · 세계 가지)는 표 끝에 한 줄씩 덧붙인다.
  - ROW(묶음, 설정 이름, 종류, [값], 팔 목록):  종류 on = 켜져 있어야 · nz = 0이 아니어야 · eq = 값이 같아야 · zero = 0이어야
  - GENE(묶음, 유전자 칸 이름, 이 스위치가 켜진 때만, 팔 목록): 산 개체 가운데 그 칸이 0이 아닌 개체가 하나도 없으면 문제
팔(profile): on = 켬 팔 전체 · nohum = 인간 재료만 뺀 팔 · brain = 뇌 회로 + 환경만. off(끔 팔)는 검사하지 않는다.
"값이 0이면 안 되는 이유"는 코드에서 그 값을 읽는 자리를 확인한 것이다(줄마다 주석).

쓰는 법:
  python -m kkumteul.preflight <실행 폴더 | config.json | 체크포인트.npz> [--arm on|nohum|brain]
  python -m kkumteul.preflight --from <체크포인트 | 실행 폴더> [--set k=v]… [--b2g-set 블록.통로.열=값]… [--arm …]   (갈래를 따기 전 마른 검사 — run branch와 같은 인자)
문제가 있으면 한 줄씩 찍고 종료 코드 1, 없으면 "preflight 통과: N항목" 찍고 0.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

import numpy as np

from .config import Config

ALL = ("on", "nohum", "brain")        # 팔 이름(켬 팔 전체 · 인간 재료만 뺀 팔 · 뇌 회로만)
_ONLY_ON = ("on",)
_ON_NOHUM = ("on", "nohum")


class Row(NamedTuple):
    group: str      # 묶음 이름
    key: str        # Config 필드 이름
    kind: str       # on · nz · eq · zero
    want: object    # eq일 때 같아야 하는 값
    arms: tuple     # 이 줄이 걸리는 팔


def ROW(group: str, key: str, kind: str = "nz", want=None, arms: tuple = ALL) -> Row:
    return Row(group, key, kind, want, arms)


class GeneRow(NamedTuple):
    group: str      # 묶음 이름
    key: str        # brain2.resolve_gene_key의 이름("am_out.strike.fear" · "ctx_gain.1" · "ctx_wm_m")
    when: str       # 이 설정 스위치가 켜져 있을 때만 본다(꺼져 있으면 설정 검사가 이미 잡는다)
    arms: tuple


def GENE(group: str, key: str, when: str, arms: tuple = ALL) -> GeneRow:
    return GeneRow(group, key, when, arms)


# ====================================================================================================
# 설정 검사표. 묶음마다 "켜져 있어야 할 스위치(on)"와 "그 장치에 딸린, 0이면 안 되는 학습률 · 이득(nz)".
# 근거: 팔 설정 묶음(BRAIN_SETS · EVO_SETS · HUM_SETS · ENV_SETS)과 각 값을 읽는 커널 자리.
# ====================================================================================================
CONFIG_ROWS: list[Row] = [
    # ---- 뇌 바탕: 체크포인트가 이미 켜 둔 몸 · 뇌 틀(하나라도 꺼지면 아래 회로가 있어도 안 돈다) ----
    *[ROW("뇌 바탕", k, "on") for k in (
        "body_enabled", "mind_enabled", "body_sig", "body_dir", "body_face", "body_amount",     # 편도체 · 해마 · 사회 예측이 읽는 몸 감각(brain2_amyg 설정 검사가 요구하는 것)
        "brain2_enabled", "brain2_stem", "brain2_nm", "brain2_thal", "brain2_critic", "brain2_gate", "brain2_stn",
        "brain2_clock", "brain2_wm", "brain2_sleep", "brain2_amyg", "brain2_hipp")],

    # ---- 기억: 해마(개체 칸 · 사건 칸) · 되돌려 틀기(잠) · 위치 어림 · 이어짐 지도 ----
    # 해마 쓰기 크기는 유전자 칸(hp_par) 처음 값 = 이 설정(brain2.py _hp_par). 0이면 개체 칸 · 낯익음에 아무것도 안 쌓인다
    ROW("기억", "brain2_hipp_ca_gain"),
    ROW("기억", "brain2_hipp_fam_gain"),
    ROW("기억", "brain2_replay", "on"),             # 켜면 자는 동안 틀기. 설정 검사: brain2_hipp · brain2_sleep이 필요하다
    ROW("기억", "brain2_replay_alpha_c"),           # 비평가의 틀기 빠르기(유전자 rp_par[0] 처음 값)
    ROW("기억", "brain2_replay_alpha_g"),           # 문의 틀기 빠르기(rp_par[1])
    ROW("기억", "brain2_replay_drain"),             # brain2_replay.py:166 — 튼 칸의 세기가 옮겨 가는 몫(0이면 틀어도 겉질로 안 옮겨 간다)
    ROW("기억", "brain2_place", "on"),
    ROW("기억", "brain2_place_step"),               # brain2_place.py:122 — 경로 적분의 한 걸음(0이면 위치 어림이 안 움직인다)
    ROW("기억", "brain2_place_pull"),               # brain2_place.py:74 — 표지로 위치를 당기는 몫(0 = 안 당김)
    ROW("기억", "brain2_sr", "on"),
    ROW("기억", "brain2_sr_alpha"),                 # brain2_place.py:225 — 이어짐 지도의 배움 빠르기

    # ---- 배움: 겉질 세 겹 가중치 · 억제 풀 · 조절물질 이득 · 작업 기억 이득 · 가지치기 · 기저핵 문 · 비평가 · 편도체 · 소뇌 · 두려움 방향 ----
    ROW("배움", "brain2_ctx_w3", "on"),
    ROW("배움", "brain2_ctx_eta_floor"),            # brain2_ctx.py:359 — 걸음의 eta = max(개체의 학습률 유전자, 이 값). 유전자가 0으로 진화한 세계에서 배움이 서는 유일한 길
    ROW("배움", "brain2_ctx_eta_hebb"),             # 빠른 겹 헤브 걸음(유전자 ctx_plast[0] 처음 값 · brain2_ctx.py:360)
    ROW("배움", "brain2_ctx_eta_da"),               # 빠른 겹 도파민 걸음(ctx_plast[1] · :361)
    ROW("배움", "brain2_ctx_fast_cap"),             # brain2_ctx.py:267 — |w_fast|의 위 끝(0이면 빠른 겹이 0에서 못 떠난다)
    ROW("배움", "brain2_ctx_consolidate"),          # brain2_ctx.py:280 — 잠에서 w_fast → w_slow로 옮기는 몫
    ROW("배움", "brain2_ctx_mig"),                  # brain2.py:1247 — 0이면 넘어온 개체의 이득 · 가지치기 유전자가 0(옛 신경망 그대로 = 새 장치가 산 개체에 안 먹는다)
    ROW("배움", "brain2_ctx_inh", "on"),
    ROW("배움", "brain2_ctx_g_inh"),                # 억제 풀 g_I 처음 값(유전자 ctx_gain[0])
    ROW("배움", "brain2_ctx_nm", "on"),
    ROW("배움", "brain2_ctx_g_na"),                 # ctx_gain[1]
    ROW("배움", "brain2_ctx_ach_in"),               # ctx_gain[2]
    ROW("배움", "brain2_ctx_ach_rec"),              # ctx_gain[3]
    ROW("배움", "brain2_ctx_wmg", "on"),
    ROW("배움", "brain2_ctx_wm_sigma"),             # brain2.py:1246 — 작업 기억 → 겉질 이득 M을 뽑는 폭(0이면 M이 0)
    ROW("배움", "brain2_ctx_prune", "on"),
    ROW("배움", "brain2_ctx_prune_frac"),           # 자르는 몫(ctx_prune[0] 처음 값)
    ROW("배움", "synapse_cost"),                    # 가지치기가 서려면 시냅스 유지비 > 0(설정 검사가 요구)
    ROW("배움", "perturb_sigma", "zero"),           # 0보다 크면 학습 규칙이 노드 섭동으로 바뀐다(config.py perturb_sigma) — 켬 팔은 0
    ROW("배움", "brain2_gate_alpha_g"),             # 기저핵 문 Go 배움 빠르기(유전자 gate[0])
    ROW("배움", "brain2_gate_alpha_n"),             # NoGo(gate[1])
    ROW("배움", "brain2_gate_pfc_learn", "on"),     # 앞이마 통로 문도 Go/NoGo로 배운다
    ROW("배움", "brain2_gate_elig_lambda"),         # 문 배움의 자격 흔적(0 = 옛 한 스텝 · 켬 팔 0.8)
    ROW("배움", "brain2_gate_elig_floor"),          # 0이면 닫힌 문은 아무것도 못 배워 영영 닫힌 채 굳는다(config 주석)
    ROW("배움", "brain2_critic_alpha"),             # 비평가 빠르기(유전자 critic[0])
    ROW("배움", "brain2_amyg_alpha"),               # 편도체 통로마다 배움 빠르기(유전자 am_alpha)
    ROW("배움", "brain2_amyg_alpha_soft"),
    ROW("배움", "brain2_amyg_alpha_e"),             # am_par[0]
    ROW("배움", "brain2_amyg_alpha_r"),             # am_par[1]
    ROW("배움", "brain2_amyg_eta"),                 # am_par[2]
    ROW("배움", "brain2_amyg_wmax"),                # brain2_amyg.py:391 — 편도체 가중치의 위 끝(0이면 못 자란다)
    ROW("배움", "brain2_amyg_ph_now"),              # 놀람이 연합 가능성을 바로 되살림(0 = 옛 동작 — 아는 이웃의 첫 침은 바닥 몫만 배운다)
    ROW("배움", "brain2_cb", "on"),
    ROW("배움", "brain2_cb_eta"),                   # brain2_cb.py:212 — 푸르키네 출력 배움 빠르기
    ROW("배움", "brain2_cb_frac"),                  # brain2_cb.py:303 — 켜지는 과립 칸 몫
    ROW("배움", "brain2_cb_na"),                    # brain2_core.py:565 — 0이면 놀람이 노르아드레날린 터짐에 안 닿는다
    ROW("배움", "brain2_fear_dir", "on"),
    ROW("배움", "brain2_fear_flee"),                # 물러나기 세기 유전자 am_flee의 처음 값(꺼져 있으면 0 · brain2.py _flee_default)

    # ---- 사회: 사회 예측(남이 평소와 다른가) · 서명 · 기대 위반 → 치기 · 다가가기 문턱 ----
    ROW("사회", "brain2_soc", "on"),
    ROW("사회", "brain2_soc_eta"),                  # brain2_soc.py:241 — 배움 빠르기
    ROW("사회", "brain2_soc_frac"),                 # :299 — 켜지는 과립 칸 몫
    ROW("사회", "brain2_soc_fan_sig"),              # 0이면 서명(개체)이 예측에 안 쓰인다(config 주석)
    ROW("사회", "brain2_soc_sig_gain"),             # 0이면 서명을 예측에 안 쓰는 대조 팔(config 주석)
    ROW("사회", "brain2_soc_na"),                   # brain2_core.py:567 — 기대 위반이 노르아드레날린 터짐에 닿는 이득
    ROW("사회", "brain2_soc_out_strike"),           # 기대 위반 → 치기 문턱(유전자 soc_out 처음 값 · 켬 팔 1.0)
    ROW("사회", "brain2_soc_out_fwd"),              # → 앞 통로 문턱(켬 팔 0.5)

    # ---- 인간 재료(호르몬 가지 · 신생아 반사 · 돌봄 · 울음 · 친족 단서 + 몸 · 번식 · 환경 · 세계 가지의 스위치) ----
    ROW("인간 재료", "human_enabled", "on", arms=_ONLY_ON),
    ROW("인간 재료", "hum_horm_enabled", "on", arms=_ONLY_ON),
    # 곱 칸 시험 값: 0이면 기초대사 · 속도 · 뇌 값 · 힘이 0이 된다(human.py:47~50) — 기본 1
    ROW("인간 재료", "hum_test_met", arms=_ONLY_ON),
    ROW("인간 재료", "hum_test_spd", arms=_ONLY_ON),
    ROW("인간 재료", "hum_test_brn", arms=_ONLY_ON),
    ROW("인간 재료", "hum_test_frc", arms=_ONLY_ON),
    # 신생아 반사(어미 냄새 쪽 돌기): human_horm.py:263 · :278 · :266
    ROW("인간 재료", "hum_reflex_gain", arms=_ONLY_ON),     # 충동의 크기(r(나이) × gain × 가까움 × 방위)
    ROW("인간 재료", "hum_reflex_y", arms=_ONLY_ON),        # 손 쥐기 반사가 사라지는 나이(0이면 태어나자마자 0)
    ROW("인간 재료", "hum_wean_y", arms=_ONLY_ON),          # 어미 냄새 반사가 사라지는 나이(0이면 태어나자마자 0)
    ROW("인간 재료", "hum_smell_r", arms=_ONLY_ON),         # 냄새 거리(0이면 이웃이 안 잡힌다)
    ROW("인간 재료", "hum_smell_tol", arms=_ONLY_ON),       # 각인 서명과 닮음 허용(0이면 아무도 어미로 안 친다)
    # 돌봄 호르몬 · 보상(human_horm.py:249 · :272 · :276)
    ROW("인간 재료", "hum_oxt_birth", arms=_ONLY_ON),
    ROW("인간 재료", "hum_oxt_suck", arms=_ONLY_ON),
    ROW("인간 재료", "hum_oxt_infant", arms=_ONLY_ON),
    ROW("인간 재료", "hum_prl_up", arms=_ONLY_ON),
    ROW("인간 재료", "hum_care_reward", arms=_ONLY_ON),     # 0이면 돌봄이 도파민 · 아편계 보상에 안 닿는다
    # 울음(human_horm.py cry_level · :275) · 친족 단서(:267)
    ROW("인간 재료", "hum_cry_y", arms=_ONLY_ON),
    ROW("인간 재료", "hum_cry_hunger", arms=_ONLY_ON),
    ROW("인간 재료", "hum_cry_na", arms=_ONLY_ON),
    ROW("인간 재료", "hum_kin_ref", arms=_ONLY_ON),
    # 몸 가지(human_body.pack의 스위치 비트): 자람 · 번식 창 · 노화 · 근육 · 부상
    *[ROW("인간 재료", k, "on", arms=_ONLY_ON) for k in ("hum_growth", "hum_fertile", "hum_senesce", "hum_muscle", "hum_wound")],
    # 번식 가지: 임신 · 안김 · 수유 · 근친의 값(+ 0이면 장치가 헛도는 값: 임신 기간 · 안길 수 있는 나이 · 젖 양)
    *[ROW("인간 재료", k, "on", arms=_ONLY_ON) for k in ("hum_preg", "hum_carry_infant", "hum_lact", "hum_inbreed")],
    *[ROW("인간 재료", k, arms=_ONLY_ON) for k in ("hum_gest_y", "hum_carry_y", "hum_milk")],
    # 환경 가지: 낮밤 · 기온 · 질병 · 영양소
    *[ROW("인간 재료", k, "on", arms=_ONLY_ON) for k in ("hum_day", "hum_temp", "hum_disease", "hum_nutri")],
    # 세계 가지: 저장 상한 · 큰 사냥감 · 들쭉날쭉한 먹이 · 평생 통계(hum_pred_group은 근거가 약해 켬 팔에서도 끈다 — 검사 안 함)
    *[ROW("인간 재료", k, "on", arms=_ONLY_ON) for k in ("hum_store", "hum_biggame", "hum_patchy", "hum_life_stat")],

    # ---- 진화(EVO_SETS): 새 변이 모형 · 유성생식 · 성선택 · 중립 표지 ----
    ROW("진화", "mut_model", "eq", 1, arms=_ON_NOHUM),
    ROW("진화", "sex_enabled", "on", arms=_ON_NOHUM),
    ROW("진화", "orn_enabled", "on", arms=_ON_NOHUM),
    ROW("진화", "mate_choice", "eq", 1, arms=_ON_NOHUM),
    ROW("진화", "contest_enabled", "on", arms=_ON_NOHUM),
    ROW("진화", "neutral_n", arms=_ON_NOHUM),
    ROW("진화", "male_cost", arms=_ON_NOHUM),       # 0이면 수컷의 짝짓기 비용이 없다(EVO_SETS가 0.3으로 값을 정한 것)

    # ---- 환경(ENV_SETS · 끔 팔과 공통) ----
    ROW("환경", "conflict_enabled", "on"),
    ROW("환경", "attack_damage"),
    ROW("환경", "juv_enabled", "on"),
]

# ====================================================================================================
# 유전자 검사표. 팔 설정이 --b2g-set으로 산 개체에 써 넣는 칸(am_out · hp_out · soc_out · ctx_gain · ctx_prune · ctx_wm_m)과
# 배움 빠르기를 싣는 유전자 칸. 산 개체 가운데 그 칸이 0이 아닌 개체가 하나도 없으면 문제.
# (체크포인트의 유전자는 갈래 때 설정 처음 값으로 안 덮인다 — 그래서 설정 값이 맞아도 산 개체에는 0일 수 있다)
# ====================================================================================================
GENE_ROWS: list[GeneRow] = [
    GENE("사회", "soc_out.strike", "brain2_soc"),
    GENE("사회", "soc_out.fwd", "brain2_soc"),
    GENE("기억", "hp_out.strike.aver", "brain2_hipp"),
    GENE("기억", "hp_out.fwd.aver", "brain2_hipp"),
    GENE("기억", "hp_out.strike.fam", "brain2_hipp"),
    GENE("기억", "hp_par.2", "brain2_hipp"),            # 개체 칸 값 쓰기 크기
    GENE("기억", "hp_par.3", "brain2_hipp"),            # 낯익음 쓰기 크기
    GENE("기억", "rp_par.0", "brain2_replay"),
    GENE("기억", "rp_par.1", "brain2_replay"),
    GENE("배움", "am_out.strike.fear", "brain2_amyg"),
    GENE("배움", "am_out.fwd.fear", "brain2_amyg"),
    GENE("배움", "am_out.back.fear", "brain2_amyg"),
    GENE("배움", "am_out.left.fear", "brain2_amyg"),
    GENE("배움", "am_out.right.fear", "brain2_amyg"),
    GENE("배움", "am_alpha.0", "brain2_amyg"),
    GENE("배움", "am_alpha.1", "brain2_amyg"),
    GENE("배움", "am_par.0", "brain2_amyg"),
    GENE("배움", "am_par.1", "brain2_amyg"),
    GENE("배움", "am_par.2", "brain2_amyg"),
    GENE("배움", "am_flee", "brain2_fear_dir"),
    GENE("배움", "gate.0", "brain2_gate"),               # Go 배움 빠르기
    GENE("배움", "gate.1", "brain2_gate"),               # NoGo 배움 빠르기
    GENE("배움", "critic.0", "brain2_critic"),           # 비평가 빠르기
    GENE("배움", "ctx_plast.0", "brain2_ctx_w3"),        # 빠른 겹 헤브 걸음
    GENE("배움", "ctx_plast.1", "brain2_ctx_w3"),        # 빠른 겹 도파민 걸음
    GENE("배움", "ctx_gain.0", "brain2_ctx_inh"),        # 억제 풀
    GENE("배움", "ctx_gain.1", "brain2_ctx_nm"),         # 노르아드레날린 이득
    GENE("배움", "ctx_gain.2", "brain2_ctx_nm"),         # 아세틸콜린 · 감각 입력
    GENE("배움", "ctx_gain.3", "brain2_ctx_nm"),         # 아세틸콜린 · 되먹임
    GENE("배움", "ctx_prune.0", "brain2_ctx_prune"),
    GENE("배움", "ctx_wm_m", "brain2_ctx_wmg"),
]


# ====================================================================================================
# 검사 함수
# ====================================================================================================
def _as_cfg(cfg) -> Config:
    return cfg if isinstance(cfg, Config) else Config.from_dict(dict(cfg))


def _fmt(v) -> str:
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return f"{v:g}"
    return str(v)


def _check_arm(profile: str) -> None:
    if profile not in ALL:
        raise ValueError(f"모르는 팔: {profile}(있는 것: {', '.join(ALL)} — off는 검사하지 않는다)")


def config_rows(profile: str = "on") -> list[Row]:
    _check_arm(profile)
    return [r for r in CONFIG_ROWS if profile in r.arms]


def check_config(cfg, profile: str = "on") -> list[str]:
    """설정의 문제를 한 줄씩("기억: brain2_replay 꺼짐" · "배움: brain2_ctx_eta_floor = 0"). 비면 통과."""
    cfg = _as_cfg(cfg)
    out: list[str] = []
    for r in config_rows(profile):
        if not hasattr(cfg, r.key):
            raise AttributeError(f"검사표의 설정 이름이 Config에 없다: {r.key}")
        v = getattr(cfg, r.key)
        if r.kind == "on":
            if not bool(v):
                out.append(f"{r.group}: {r.key} 꺼짐")
        elif r.kind == "nz":
            if not (isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) != 0.0):
                out.append(f"{r.group}: {r.key} = {_fmt(v)}")
        elif r.kind == "eq":
            if v != r.want:
                out.append(f"{r.group}: {r.key} = {_fmt(v)} (켬 팔은 {_fmt(r.want)})")
        elif r.kind == "zero":
            if float(v) != 0.0:
                out.append(f"{r.group}: {r.key} = {_fmt(v)} (켬 팔은 0)")
        else:
            raise ValueError(f"모르는 검사 종류: {r.kind}")
    return out


def _latest_ckpt(run: Path) -> Path:
    from . import checkpoint as ckpt
    p = ckpt.latest(Path(run) / "checkpoints")
    if p is None:
        raise FileNotFoundError(f"체크포인트가 없다: {run}")
    return p


def _gene_arrays(src, cfg=None) -> tuple:
    """(cfg, 산 개체 마스크, 유전자 배열)을 낸다. src는 World(또는 .s · .cfg를 가진 것) · 체크포인트 npz · 실행 폴더."""
    if hasattr(src, "s") and hasattr(src, "cfg"):
        s = src.s
        return src.cfg, np.asarray(s.alive, dtype=bool), np.asarray(s.b2g)
    path = Path(src)
    if path.is_dir():
        path = _latest_ckpt(path)
    from . import checkpoint as ckpt
    cfg = cfg or ckpt.read_config(path)
    with np.load(path) as z:
        alive = np.asarray(z["alive"], dtype=bool)
        b2g = np.asarray(z["b2g"]) if "b2g" in z.files else np.zeros((len(alive), 1), np.float32)
    return cfg, alive, b2g


def check_genes(src, profile: str = "on", cfg=None) -> list[str]:
    """뇌 유전자의 문제를 한 줄씩. src = World · 체크포인트(.npz) · 실행 폴더. 표의 칸마다 산 개체의 0 아닌 비율을 보고, 0이면 문제."""
    _check_arm(profile)
    cfg, alive, b2g = _gene_arrays(src, cfg)
    if not cfg.brain2_enabled:
        return ["뇌 바탕: 뇌 2.0이 꺼져 있어 유전자 칸이 없다"]
    from . import brain2 as b2
    ng_need = max(c0 + n for c0, n in b2.block_table(cfg, genes=True).values())
    if b2g.shape[1] < ng_need:
        return [f"뇌 바탕: 뇌 유전자 줄이 짧다({b2g.shape[1]} < {ng_need}) — 옛 배치를 채우지 않고 읽었다"]
    n_alive = int(alive.sum())
    if n_alive == 0:
        return ["뇌 바탕: 산 개체가 없다"]
    out: list[str] = []
    g_alive = b2g[alive]
    for r in GENE_ROWS:
        if profile not in r.arms or not bool(getattr(cfg, r.when)):
            continue
        _, sel, _, _ = b2.resolve_gene_key(cfg, r.key)
        nz = int(np.count_nonzero(np.any(g_alive[:, sel] != 0.0, axis=1)))
        if nz == 0:
            out.append(f"{r.group}: 유전자 {r.key} 산 개체 {n_alive}마리 가운데 0 아닌 개체 0마리")
    return out


def n_items(cfg, profile: str = "on", genes: bool = True) -> int:
    """이번 검사가 본 항목 수(설정 줄 + 켜진 장치의 유전자 줄)."""
    cfg = _as_cfg(cfg)
    n = len(config_rows(profile))
    if genes:
        n += sum(1 for r in GENE_ROWS if profile in r.arms and bool(getattr(cfg, r.when)))
    return n


# ====================================================================================================
# 명령줄
# ====================================================================================================
def _infer_arm(path: Path) -> str | None:
    """실행 폴더 이름이 d-<팔> · warm-d-<팔>이면 그 팔(off 포함)."""
    name = path.name
    if name.startswith("warm-"):
        name = name[5:]
    if name.startswith("d-"):
        arm = name[2:]
        if arm in ALL or arm == "off":
            return arm
    return None


def _dry_branch(src: Path, sets: list[str], b2g_sets: list[str]):
    """run branch가 만들 세계를 만들지 않고 (설정 · 산 개체 마스크 · 유전자 배열)을 낸다. run branch와 같은 인자.
    World.set_b2g를 배열만 든 껍데기에 그대로 불러(복사본을 안 둔다) 산 개체에 쓰는 일을 똑같이 한다."""
    from . import brain2 as b2
    from . import checkpoint as ckpt
    from .world import World
    path = Path(src)
    if path.is_dir():
        path = _latest_ckpt(path)
    old = ckpt.read_config(path)
    cfg = old.with_overrides(sets)
    with np.load(path) as z:
        alive = np.asarray(z["alive"], dtype=bool)
        ids = np.asarray(z["ids"])
        b2g = np.asarray(z["b2g"]).copy() if "b2g" in z.files else np.zeros((len(alive), 1), np.float32)
        feed_g = np.asarray(z["feed_g"]).copy() if "feed_g" in z.files else np.zeros(len(alive), np.float32)
    if cfg.brain2_enabled:
        ng = b2.brain_layout(cfg)[2]
        if b2g.shape[1] < ng:                               # 옛 배치: World.load_arrays가 하듯 뒤를 넘어온 개체의 기본값으로 채운다
            ng_old = b2g.shape[1]
            full = np.zeros((b2g.shape[0], ng), dtype=b2g.dtype)
            full[:, :ng_old] = b2g
            full[alive, ng_old:] = b2.gene_defaults(cfg, False)[ng_old:]
            b2g = full
        if b2g_sets:
            s = SimpleNamespace(alive=alive, b2g=b2g, ids=ids, feed_g=feed_g, b2_l=b2.brain_layout(cfg)[0])
            World.set_b2g(SimpleNamespace(cfg=cfg, s=s), b2g_sets)
    return cfg, alive, b2g


def _report(problems: list[str], n: int) -> int:
    if problems:
        for p in problems:
            print(p)
        print(f"preflight 실패: 문제 {len(problems)}줄 (본 항목 {n})", file=sys.stderr)
        return 1
    print(f"preflight 통과: {n}항목")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="판 띄우기 전 자동 검사 — 켜져 있어야 할 배움 · 기억 · 사회 장치가 꺼졌거나 0이면 실패한다")
    ap.add_argument("target", nargs="?", type=Path, help="실행 폴더 · config.json · 체크포인트.npz")
    ap.add_argument("--from", dest="src", type=Path, help="갈래 따기 전 마른 검사: 바탕 체크포인트(또는 실행 폴더). --set · --b2g-set은 run branch와 같다")
    ap.add_argument("--set", action="append", default=[], metavar="key=value")
    ap.add_argument("--b2g-set", action="append", default=[], metavar="블록.통로.열=값")
    ap.add_argument("--arm", choices=ALL + ("off",), default=None, help="팔(기본: 폴더 이름이 d-<팔>이면 그 팔, 아니면 on). off는 검사하지 않고 통과")
    args = ap.parse_args(argv)
    if bool(args.target) == bool(args.src):
        ap.error("실행 폴더 · config.json · 체크포인트 중 하나, 또는 --from 중 하나만 준다")
    arm = args.arm or _infer_arm(args.target or args.src) or "on"
    if arm == "off":
        print("preflight 건너뜀: 끔 팔은 검사 대상이 아니다")
        return 0

    if args.src:
        cfg, alive, b2g = _dry_branch(args.src, args.set, args.b2g_set)
        problems = check_config(cfg, arm)
        problems += check_genes(SimpleNamespace(s=SimpleNamespace(alive=alive, b2g=b2g), cfg=cfg), arm)
        return _report(problems, n_items(cfg, arm))

    t = args.target
    problems: list[str] = []
    if t.is_dir():
        from . import checkpoint as ckpt
        ck = _latest_ckpt(t)
        cfgs = ([Config.load(t / "config.json")] if (t / "config.json").exists() else []) + [ckpt.read_config(ck)]
        for c in cfgs:
            for p in check_config(c, arm):
                if p not in problems:
                    problems.append(p)
        problems += check_genes(ck, arm)
        n = n_items(cfgs[-1], arm)
    elif t.suffix == ".npz":
        from . import checkpoint as ckpt
        cfg = ckpt.read_config(t)
        problems = check_config(cfg, arm) + check_genes(t, arm, cfg)
        n = n_items(cfg, arm)
    else:
        cfg = Config.load(t)
        problems = check_config(cfg, arm)
        n = n_items(cfg, arm, genes=False)
    return _report(problems, n)


if __name__ == "__main__":
    sys.exit(main())
