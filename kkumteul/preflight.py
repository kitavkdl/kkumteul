"""판 띄우기 전 자동 검사(preflight).

왜: 배움 · 기억 · 사회 회로를 꺼 둔 채(또는 학습률 0으로) 판을 돌리고 "안 나온다"고 결론 낸 일이 여러 번 있었다.
켬 팔(D 판)의 설정을 넣으면, 켜져 있어야 할 장치가 하나라도 꺼져 있거나 그 학습률 · 이득이 0이면 실패하는 검사다. 판을 띄우기 직전에 돌린다.

검사 목록은 아래 표(CONFIG_ROWS · GENE_ROWS)가 전부다. 새 장치(몸 · 번식 · 환경 · 세계 가지)는 표 끝에 한 줄씩 덧붙인다.
  - ROW(묶음, 설정 이름, 종류, [값], 팔 목록):  종류 on = 켜져 있어야 · off = 꺼져 있어야 · nz = 0이 아니어야 · eq = 값이 같아야 · zero = 0이어야
  - GENE(묶음, 유전자 칸 이름, 이 스위치가 켜진 때만, 팔 목록): 산 개체 가운데 그 칸이 0이 아닌 개체가 하나도 없으면 문제
팔(profile): on = 켬 팔 전체 · off = 끔 팔(대조) · nohum = 인간 재료만 뺀 팔 · brain = 뇌 회로 + 환경만.
몸 · 환경 재료(인간 재료 · 사람 값 · 환경)는 켬 팔과 끔 팔에 똑같이 걸린다. 진화(새 변이 모형 · 유성생식 · 성선택 · 중립 표지)도 두 팔 공통이다(12/04 — 두 팔의 차이는 뇌 회로 묶음뿐).
끔 팔은 거기에 더해 뇌 회로가 꺼져 있고 해마 출력 유전자의 변이가 묶여 있어야(brain2_hipp_out_lock) 통과한다(켜진 채면 두 팔이 안 갈린다 · 안 묶으면 0으로 둔 출력이 진화로 떠돈다).
"값이 0이면 안 되는 이유"는 코드에서 그 값을 읽는 자리를 확인한 것이다(줄마다 주석).

쓰는 법:
  python -m kkumteul.preflight <실행 폴더 | config.json | 체크포인트.npz> [--arm on|off|nohum|brain]
  python -m kkumteul.preflight --from <체크포인트 | 실행 폴더> [--set k=v]… [--b2g-set 블록.통로.열=값]… [--arm …]   (갈래를 따기 전 마른 검사 — run branch와 같은 인자)
문제가 있으면 한 줄씩 찍고 종료 코드 1, 없으면 "preflight 통과: N항목" 찍고 0.
"""
from __future__ import annotations

import argparse
import tempfile
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import NamedTuple

import numpy as np

from .config import Config

ALL = ("on", "off", "nohum", "brain")  # 팔 이름(켬 팔 전체 · 끔 팔 · 인간 재료만 뺀 팔 · 뇌 회로만)
_CIRCUIT = ("on", "nohum", "brain")    # 뇌 회로가 켜진 팔(기억 · 배움 · 사회 줄의 기본)
_HUM = ("on", "off")                   # 몸 · 환경 재료를 싣는 팔(D 판의 두 팔 공통)
_ON_NOHUM = ("on", "nohum")
_SEX = ("on", "off", "nohum")          # 암수가 있는 팔
_ONLY_OFF = ("off",)
_NOT_OFF = ("on", "nohum", "brain")


class Row(NamedTuple):
    group: str      # 묶음 이름
    key: str        # Config 필드 이름
    kind: str       # on · off · nz · eq · zero
    want: object    # eq일 때 같아야 하는 값
    arms: tuple     # 이 줄이 걸리는 팔


def ROW(group: str, key: str, kind: str = "nz", want=None, arms: tuple = _CIRCUIT) -> Row:
    return Row(group, key, kind, want, arms)


class GeneRow(NamedTuple):
    group: str      # 묶음 이름
    key: str        # brain2.resolve_gene_key의 이름("am_out.strike.fear" · "ctx_gain.1" · "ctx_wm_m")
    when: str       # 이 설정 스위치가 켜져 있을 때만 본다(꺼져 있으면 설정 검사가 이미 잡는다)
    arms: tuple


def GENE(group: str, key: str, when: str, arms: tuple = _CIRCUIT) -> GeneRow:
    return GeneRow(group, key, when, arms)


# ====================================================================================================
# 설정 검사표. 묶음마다 "켜져 있어야 할 스위치(on)"와 "그 장치에 딸린, 0이면 안 되는 학습률 · 이득(nz)".
# 근거: 팔 설정 묶음(BRAIN_SETS · EVO_SETS · HUM_SETS · ENV_SETS)과 각 값을 읽는 커널 자리.
# ====================================================================================================
CONFIG_ROWS: list[Row] = [
    # ---- 뇌 바탕: 체크포인트가 이미 켜 둔 몸 · 뇌 틀(하나라도 꺼지면 아래 회로가 있어도 안 돈다) ----
    *[ROW("뇌 바탕", k, "on", arms=ALL) for k in (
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
    # 회로는 켜져 있어도 출력이 0이면 아무 데도 안 닿는다(12/05: 켬 팔에서 brain2_place를 끄나 켜나 비트까지 같았다 — 읽는 길은 이 둘뿐)
    ROW("기억", "brain2_place_ctx"),                # brain2_place.py place_ctx_bias — 위치 어림이 편도체 맥락에 얹히는 세기(0이면 위치 어림을 아무도 안 읽는다)
    ROW("기억", "brain2_sr_gain"),                  # brain2_core.py:455 — 이어짐 지도가 떠올린 값이 비평가 V에 더해지는 무게(유전자 처음 값 · 0이면 비평가는 모른다)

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
    ROW("배움", "synapse_cost", arms=("nohum", "brain")),   # 가지치기가 서려면 시냅스 유지비 > 0(설정 검사가 요구). 켬 팔은 "사람 값"의 eq 줄이 본다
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
    # brain2_soc_out_strike · brain2_soc_out_fwd는 안 본다(새 D는 0 — 아래 유전자 검사표의 같은 줄 참고)

    # ---- 인간 재료(호르몬 가지 · 신생아 반사 · 돌봄 · 울음 · 친족 단서 + 몸 · 번식 · 환경 · 세계 가지의 스위치) ----
    ROW("인간 재료", "human_enabled", "on", arms=_HUM),
    ROW("인간 재료", "hum_horm_enabled", "on", arms=_HUM),
    # 곱 칸 시험 값: 0이면 기초대사 · 속도 · 뇌 값 · 힘이 0이 된다(human.py:47~50) — 기본 1
    ROW("인간 재료", "hum_test_met", arms=_HUM),
    ROW("인간 재료", "hum_test_spd", arms=_HUM),
    ROW("인간 재료", "hum_test_brn", arms=_HUM),
    ROW("인간 재료", "hum_test_frc", arms=_HUM),
    # 신생아 반사(어미 냄새 쪽 돌기): human_horm.py:263 · :278 · :266
    ROW("인간 재료", "hum_reflex_gain", arms=_HUM),     # 충동의 크기(r(나이) × gain × 가까움 × 방위)
    ROW("인간 재료", "hum_reflex_y", arms=_HUM),        # 손 쥐기 반사가 사라지는 나이(0이면 태어나자마자 0)
    ROW("인간 재료", "hum_wean_y", arms=_HUM),          # 어미 냄새 반사가 사라지는 나이(0이면 태어나자마자 0)
    ROW("인간 재료", "hum_smell_r", arms=_HUM),         # 냄새 거리(0이면 이웃이 안 잡힌다)
    ROW("인간 재료", "hum_smell_tol", arms=_HUM),       # 각인 서명과 닮음 허용(0이면 아무도 어미로 안 친다)
    # 돌봄 호르몬 · 보상(human_horm.py:249 · :272 · :276)
    ROW("인간 재료", "hum_oxt_birth", arms=_HUM),
    ROW("인간 재료", "hum_oxt_suck", arms=_HUM),
    ROW("인간 재료", "hum_oxt_infant", arms=_HUM),
    ROW("인간 재료", "hum_prl_up", arms=_HUM),
    ROW("인간 재료", "hum_care_reward", arms=_HUM),     # 0이면 돌봄이 도파민 · 아편계 보상에 안 닿는다
    # 울음(human_horm.py cry_level · :275) · 친족 단서(:267)
    ROW("인간 재료", "hum_cry_y", arms=_HUM),
    ROW("인간 재료", "hum_cry_hunger", arms=_HUM),
    ROW("인간 재료", "hum_cry_na", arms=_HUM),
    ROW("인간 재료", "hum_kin_ref", arms=_HUM),
    # 몸 가지(human_body.pack의 스위치 비트): 자람 · 번식 창 · 노화 · 근육 · 부상
    *[ROW("인간 재료", k, "on", arms=_HUM) for k in ("hum_growth", "hum_fertile", "hum_senesce", "hum_muscle", "hum_wound")],
    # 번식 가지: 임신 · 안김 · 수유 · 근친의 값(+ 0이면 장치가 헛도는 값: 임신 기간 · 안길 수 있는 나이 · 젖 양)
    *[ROW("인간 재료", k, "on", arms=_HUM) for k in ("hum_preg", "hum_carry_infant", "hum_lact", "hum_inbreed")],
    *[ROW("인간 재료", k, arms=_HUM) for k in ("hum_gest_y", "hum_carry_y", "hum_milk")],
    # 환경 가지: 낮밤 · 기온 · 질병 · 영양소
    *[ROW("인간 재료", k, "on", arms=_HUM) for k in ("hum_day", "hum_temp", "hum_disease", "hum_nutri")],
    # 세계 가지: 큰 사냥감 · 들쭉날쭉한 먹이 · 평생 통계(hum_pred_group은 근거가 약해 끈다 · 저장 상한 hum_store는 첫 D 판에서 끈다 — 둘 다 검사 안 함)
    *[ROW("인간 재료", k, "on", arms=_HUM) for k in ("hum_biggame", "hum_patchy", "hum_life_stat")],

    # ---- 사람 값(두 팔 공통): 사람 실측으로 정한 값. 판을 가를 때 하나라도 빠지면(기본값으로 돌아가면) 실패한다. 출처는 config.py의 각 줄 주석 ----
    ROW("사람 값", "hum_fecund", "eq", 0.22, arms=_HUM),            # 월경 주기당 잉태 확률
    ROW("사람 값", "hum_puberty_y", "eq", 14.8, arms=_HUM),         # 초경 나이(Walker 2006 표 평균 · 설정 기본값은 14.0)
    ROW("사람 값", "hum_subfec_y", "eq", 5.0, arms=_HUM),           # 사춘기 불임기(년)
    ROW("사람 값", "hum_subfec_lo", "eq", 0.15, arms=_HUM),         # 초경 때 번식력 몫
    ROW("사람 값", "hum_nut_death", "eq", 0.0, arms=_HUM),          # 영양 바닥 직접 사망(사람 값 0)
    ROW("사람 값", "hum_env_inf_y", "eq", 5.4, arms=_HUM),          # 병: 환경 감염 · 면역 · 앓는 기간 · 치명률 · 옮김 배율 · 어린 나이 · 굶주림 배율
    ROW("사람 값", "hum_imm_tau_y", "eq", 0.1, arms=_HUM),
    ROW("사람 값", "hum_sick_y", "eq", 0.0238, arms=_HUM),
    ROW("사람 값", "hum_sick_cfr", "eq", 0.002, arms=_HUM),
    ROW("사람 값", "hum_sick_inf_mult", "eq", 32.5, arms=_HUM),
    ROW("사람 값", "hum_sick_juv_y", "eq", 0.0, arms=_HUM),
    ROW("사람 값", "hum_sick_hunger", "eq", 8.7, arms=_HUM),
    ROW("사람 값", "hum_juv_solid", "on", arms=_HUM),               # 젖먹이는 고형식을 거의 못 먹는다
    ROW("사람 값", "hum_orexin", "eq", 0.22, arms=_HUM),            # 굶주림 각성
    ROW("사람 값", "hum_walk_exp", "eq", 0.17, arms=_HUM),          # 걷는 힘 지수(걷는 빠르기 ∝ 몸무게^0.17 · 설정 기본값 1.0 = 옛 꼴)
    ROW("사람 값", "body_jaw_reflex", "eq", 0.9, arms=_HUM),        # 뇌줄기 섭식 반사(배가 차면 멈춤 · 뇌의 닫기 명령이 이긴다 · 설정 기본값 0 = 꺼짐)
    ROW("사람 값", "vision_range", "eq", 32, arms=_HUM),             # 시야 거리(16 → 32 · 12/04 맛보기에서 15세 생존 0.547 → 0.568 · 임시값 · 설정 기본값 16)
    ROW("사람 값", "body_orient_hit", "on", arms=_HUM),             # 향하기 반사(시야 밖에서 맞으면 맞은 쪽으로 돌아본다 · 설정 기본값 꺼짐)
    ROW("사람 값", "brain2_hipp_aver_free", "on", arms=_HUM),       # 꺼림 쪽 기억 쓰기는 옥시토신 곱을 안 받는다(설정 기본값 꺼짐)
    ROW("사람 값", "brain_cost", "eq", 0.00252, arms=_HUM),         # 뇌 비용(쉬는 대사의 20%)
    ROW("사람 값", "synapse_cost", "eq", 0.000252, arms=_HUM),
    ROW("사람 값", "brain_activity_cost", "eq", 0.00084, arms=_HUM),
    ROW("사람 값", "max_age", "eq", 12000, arms=_HUM),              # 한 스텝 2.6일 — 85년
    ROW("사람 값", "season_period", "eq", 141, arms=_HUM),          # 한 해 141스텝 · 겨울 42 · 가을 14
    ROW("사람 값", "winter_len", "eq", 42, arms=_HUM),
    ROW("사람 값", "autumn_len", "eq", 14, arms=_HUM),
    ROW("사람 값", "pred_solo_max", "eq", 6, arms=_HUM),            # 포식자 12마리(포식 사망 사람 쪽 0 ~ 7%)
    ROW("사람 값", "pred_pack_max", "eq", 6, arms=_HUM),

    # ---- 진화(EVO_SETS): 새 변이 모형 · 유성생식 · 성선택 · 중립 표지 — 끔 팔에도 똑같이(12/04) ----
    ROW("진화", "mut_model", "eq", 1, arms=_SEX),
    ROW("진화", "sex_enabled", "on", arms=_SEX),
    ROW("진화", "orn_enabled", "on", arms=_SEX),
    ROW("진화", "mate_choice", "eq", 1, arms=_SEX),
    ROW("진화", "contest_enabled", "on", arms=_SEX),
    ROW("진화", "brain2_hipp_out_lock", "off", arms=_NOT_OFF),   # 해마 출력 유전자의 변이 묶기는 끔 팔만(다른 팔에서 켜면 써 넣은 기억 출력이 진화하지 못한다)
    ROW("진화", "neutral_n", arms=_SEX),
    ROW("진화", "male_cost", arms=_SEX),            # 0이면 수컷의 짝짓기 비용이 없다(EVO_SETS가 0.3으로 값을 정한 것)

    # ---- 환경(ENV_SETS · 끔 팔과 공통) ----
    ROW("환경", "conflict_enabled", "on", arms=ALL),
    ROW("환경", "attack_damage", arms=ALL),
    ROW("환경", "juv_enabled", "on", arms=ALL),

    # ---- 끔 팔(대조): 뇌 회로(BRAIN_SETS)가 꺼져 있어야 한다. 켜진 채면 두 팔이 안 갈린다. 진화는 켬 팔과 같다(위 "진화" 줄) ----
    *[ROW("끔 팔", k, "off", arms=_ONLY_OFF) for k in (
        "brain2_soc", "brain2_ctx_w3", "brain2_ctx_inh", "brain2_ctx_nm", "brain2_ctx_wmg", "brain2_ctx_prune",
        "brain2_cb", "brain2_replay", "brain2_place", "brain2_sr", "brain2_gate_pfc_learn", "brain2_fear_dir")],
    *[ROW("끔 팔", k, "zero", arms=_ONLY_OFF) for k in (
        "brain2_ctx_eta_floor", "brain2_ctx_mig", "brain2_gate_elig_lambda", "brain2_amyg_ph_now")],
    ROW("끔 팔", "brain2_hipp_out_lock", "on", arms=_ONLY_OFF),   # 0으로 둔 해마 출력 유전자(OFF_ZERO_GENES)가 변이로 떠돌지 않게 σ 0
]

# 실제 뇌에 있는 회로의 스위치. 하나라도 꺼져 있으면 띄우기를 막는다(상구 brain2_sc가 바탕에서 꺼진 채 D 두 팔이 돈 일 · 12/04).
# 일부러 끈 것은 까닭이 적혀 있어야 통과한다: ① 그 팔의 검사표가 "꺼져 있어야"라고 적은 것(끔 팔의 회로 묶음 = 대조) ② 띄우기 스크립트의 --off-why 이름=까닭.
REAL_CIRCUITS = (
    "brain2_enabled", "brain2_stem", "brain2_nm", "brain2_thal", "brain2_critic", "brain2_gate", "brain2_stn", "brain2_clock",
    "brain2_wm", "brain2_sleep", "brain2_gate_pfc_learn", "brain2_amyg", "brain2_hipp", "brain2_sc", "brain2_replay", "brain2_cb",
    "brain2_soc", "brain2_place", "brain2_sr", "brain2_ctx_w3", "brain2_ctx_inh", "brain2_ctx_nm", "brain2_ctx_wmg", "brain2_ctx_prune",
    "brain2_lang", "brain2_fear_dir")
# brain2_* 불리언 가운데 회로가 아닌 것(값 · 대조 장치 · 재는 방식 · 자리만 있는 것). 새 스위치는 둘 중 한 곳에 넣어야 시험이 지나간다.
NOT_CIRCUIT = ("brain2_hipp_aver_free", "brain2_hipp_out_lock", "brain2_replay_rem", "brain2_soc_track", "brain2_place_sig_only", "brain2_sc_food", "brain2_sc_orient_mix", "brain2_sc_food_edible", "brain2_sc_food_value", "brain2_sc_sound", "brain2_sc_hit_out")

# 끔 팔에서 0 언저리여야 하는 유전자 칸: 해마 → 행동 출력. 뇌 바탕(해마)은 끔 팔에도 켜져 있어, 켬 팔이 써 넣은 값(0.5 ~ 2.0)이
# 산 개체에 남아 있으면 기억 회로가 끔 팔에서도 돈다. 팔을 가르기 전 세계의 값은 0 언저리(평균 |값| 0.03 아래)였다.
OFF_ZERO_GENES = ("hp_out.strike.aver", "hp_out.fwd.aver", "hp_out.strike.fam", "hp_out.fwd.like")
OFF_ZERO_TOL = 0.25
FECUND_START_TOL = 0.02     # 잉태 확률 유전 형질(hum_fecund_gene)을 켠 팔: 갈라 띄우는 순간 산 개체의 유전자 평균이 hum_fecund에서 이만큼 안에 있어야 한다(옛 체크포인트에서 갈라 켜면 정확히 같다 · 임시)

# ====================================================================================================
# 유전자 검사표. 팔 설정이 --b2g-set으로 산 개체에 써 넣는 칸(am_out · hp_out · soc_out · ctx_gain · ctx_prune · ctx_wm_m)과
# 배움 빠르기를 싣는 유전자 칸. 산 개체 가운데 그 칸이 0이 아닌 개체가 하나도 없으면 문제.
# (체크포인트의 유전자는 갈래 때 설정 처음 값으로 안 덮인다 — 그래서 설정 값이 맞아도 산 개체에는 0일 수 있다)
# ====================================================================================================
GENE_ROWS: list[GeneRow] = [
    # soc_out.strike · soc_out.fwd는 안 본다 — 새 D(12/05)는 기대 위반 → 치기 · 앞 출력을 0으로 둔다(특정 행동을 겨냥한 장치로 봄 · 사용자 승인). 뒤집으면 두 줄을 되살린다
    GENE("기억", "hp_out.strike.aver", "brain2_hipp"),
    GENE("기억", "hp_out.fwd.aver", "brain2_hipp"),
    GENE("기억", "hp_out.strike.fam", "brain2_hipp"),
    GENE("기억", "hp_out.fwd.like", "brain2_hipp"),     # 호감 → 다가감(꺼림 → 다가가기 삼감의 거울 값 −1.0 · 임시)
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
        raise ValueError(f"모르는 팔: {profile}(있는 것: {', '.join(ALL)})")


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
        if r.key == "hum_fecund" and cfg.hum_fecund_gene:
            continue        # 잉태 확률 유전 형질을 켠 팔: 고정 값 검사 대신 check_genes가 "유전자 평균이 hum_fecund에서 시작"을 본다
        v = getattr(cfg, r.key)
        if r.kind == "on":
            if not bool(v):
                out.append(f"{r.group}: {r.key} 꺼짐")
        elif r.kind == "off":
            if bool(v):
                out.append(f"{r.group}: {r.key} 켜짐 (이 팔은 꺼져 있어야)")
        elif r.kind == "nz":
            if not (isinstance(v, (int, float)) and not isinstance(v, bool) and float(v) != 0.0):
                out.append(f"{r.group}: {r.key} = {_fmt(v)}")
        elif r.kind == "eq":
            if v != r.want:
                out.append(f"{r.group}: {r.key} = {_fmt(v)} (이 팔은 {_fmt(r.want)})")
        elif r.kind == "zero":
            if float(v) != 0.0:
                out.append(f"{r.group}: {r.key} = {_fmt(v)} (이 팔은 0)")
        else:
            raise ValueError(f"모르는 검사 종류: {r.kind}")
    return out


def parse_off_why(items) -> dict:
    """--off-why 이름=까닭 줄들을 {이름: 까닭}으로. 까닭이 비었거나 회로 이름이 아니면 오류."""
    out = {}
    for it in items or ():
        k, _, why = str(it).partition("=")
        k, why = k.strip(), why.strip()
        if k not in REAL_CIRCUITS:
            raise ValueError(f"--off-why: 회로 스위치가 아니다: {k}")
        if not why:
            raise ValueError(f"--off-why: 끈 까닭이 비었다: {k}")
        out[k] = why
    return out


def check_circuits(cfg, profile: str = "on", off_why=None) -> list[str]:
    """꺼진 실제 뇌 회로를 한 줄씩. 그 팔의 검사표가 꺼져 있어야 한다고 적었거나 off_why에 까닭이 있으면 넘어간다."""
    cfg = _as_cfg(cfg)
    off_why = off_why or {}
    table_off = {r.key for r in config_rows(profile) if r.kind == "off"}
    return [f"뇌 회로: {k} 꺼짐 (실제 뇌에 있는 회로 — 켜거나 --off-why {k}=까닭)"
            for k in REAL_CIRCUITS if not bool(getattr(cfg, k)) and k not in table_off and k not in off_why]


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


def _unborn_mask(src) -> "np.ndarray | None":
    """아직 안 태어난 칸(태아 egg_t = −1 · 알 egg_t > 0 — alive는 False지만 유전자를 지녔다)의 마스크. egg_t가 없는 옛 체크포인트면 None."""
    if hasattr(src, "s") and hasattr(src, "cfg"):
        s = src.s
        if not hasattr(s, "egg_t"):
            return None
        return ~np.asarray(s.alive, dtype=bool) & (np.asarray(s.egg_t) != 0)
    path = Path(src)
    if path.is_dir():
        path = _latest_ckpt(path)
    with np.load(path) as z:
        if "egg_t" not in z.files:
            return None
        return ~np.asarray(z["alive"], dtype=bool) & (np.asarray(z["egg_t"]) != 0)


def check_genes(src, profile: str = "on", cfg=None) -> list[str]:
    """뇌 유전자의 문제를 한 줄씩. src = World · 체크포인트(.npz) · 실행 폴더. 표의 칸마다 산 개체의 0 아닌 비율을 보고, 0이면 문제."""
    _check_arm(profile)
    cfg, alive, b2g = _gene_arrays(src, cfg)
    unborn = _unborn_mask(src)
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
    # 설정이 "유전자 처음 값"인 칸: 갈래 때 --set만 주면 설정만 바뀌고 산 개체 유전자는 옛 값 그대로다(12/05 — 0에서 떠돈 값이라 위의 "0 아닌 개체" 검사로는 안 잡힌다)
    # ponytail: 지금은 brain2_sr_gain 하나만 본다 — 같은 함정이 다른 칸에서 나오면 여기에 (설정 이름, 유전자 열쇠)를 덧붙인다
    for name, key in (("brain2_sr_gain", "sr_gain.0"),):
        want = float(getattr(cfg, name))
        if want > 0.0:
            _, sel, _, _ = b2.resolve_gene_key(cfg, key)
            m = float(np.mean(g_alive[:, sel]))
            if m < 0.25 * want:
                out.append(f"기억: 유전자 {key} 산 개체 평균 {m:.3f} — 설정 {name}={want:g}가 산 개체에 안 실렸다(--b2g-set {key}={want:g})")
    if cfg.hum_fecund_gene:
        # 잉태 확률 유전 형질: 팔을 가르는 순간 산 개체의 유전자 평균이 설정 hum_fecund(사람 값 0.22)여야 한다. 0이면 영영 불임 — --b2g-set fecund=default
        _, sel, _, _ = b2.resolve_gene_key(cfg, "fecund")
        m = float(np.mean(g_alive[:, sel]))
        if abs(m - float(cfg.hum_fecund)) > FECUND_START_TOL:
            out.append(f"인간 재료: 유전자 fecund 산 개체 평균 {m:.3f} — 설정 hum_fecund={float(cfg.hum_fecund):g}에서 시작해야 한다(--b2g-set fecund=default)")
    if profile == "off" and bool(cfg.brain2_hipp):
        for key in OFF_ZERO_GENES:
            _, sel, _, _ = b2.resolve_gene_key(cfg, key)
            m = float(np.mean(np.abs(g_alive[:, sel])))
            if m > OFF_ZERO_TOL:
                out.append(f"끔 팔: 유전자 {key} 산 개체 평균 |값| {m:.2f} (이 팔은 0 언저리 — --b2g-set {key}=0)")
            if unborn is not None and unborn.any():             # 태아 · 알 칸에 옛 값이 남으면 갈래 뒤에 태어나 퍼진다(12/04: 태아 18칸에서 140년 뒤 산 개체의 2 ~ 5%)
                k = int(np.count_nonzero(np.any(b2g[unborn][:, sel] != 0.0, axis=1)))
                if k:
                    out.append(f"끔 팔: 유전자 {key} 태아 · 알 칸 {k}개에 0 아닌 값 (이 팔은 0 — --b2g-set {key}=0이 안 태어난 칸에도 닿아야 한다)")
    return out


def n_items(cfg, profile: str = "on", genes: bool = True) -> int:
    """이번 검사가 본 항목 수(설정 줄 + 켜진 장치의 유전자 줄)."""
    cfg = _as_cfg(cfg)
    n = len(config_rows(profile))
    if genes:
        n += sum(1 for r in GENE_ROWS if profile in r.arms and bool(getattr(cfg, r.when)))
        n += int(bool(cfg.hum_fecund_gene))
        if profile == "off" and bool(cfg.brain2_hipp):
            n += len(OFF_ZERO_GENES)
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
        if arm in ALL:
            return arm
    return None


def _dry_branch(src: Path, sets: list[str], b2g_sets: list[str]):
    """run branch가 만들 세계를 만들지 않고 (설정 · 산 개체 마스크 · 유전자 배열 · 태아/알 표지 egg_t)를 낸다. run branch와 같은 인자.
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
        egg_t = np.asarray(z["egg_t"]) if "egg_t" in z.files else np.zeros(len(alive), np.int32)      # 태아(−1) · 알(> 0) 칸 — set_b2g가 이 칸에도 쓴다
    if cfg.brain2_enabled:
        ng = b2.brain_layout(cfg)[2]
        if b2g.shape[1] < ng:                               # 옛 배치: World.load_arrays가 하듯 뒤를 넘어온 개체의 기본값으로 채운다
            ng_old = b2g.shape[1]
            full = np.zeros((b2g.shape[0], ng), dtype=b2g.dtype)
            full[:, :ng_old] = b2g
            full[alive, ng_old:] = b2.gene_defaults(cfg, False)[ng_old:]
            b2g = full
        if b2g_sets:
            s = SimpleNamespace(alive=alive, b2g=b2g, ids=ids, feed_g=feed_g, egg_t=egg_t, b2_l=b2.brain_layout(cfg)[0])
            World.set_b2g(SimpleNamespace(cfg=cfg, s=s), b2g_sets)
    return cfg, alive, b2g, egg_t


def _report(problems: list[str], n: int) -> int:
    if problems:
        for p in problems:
            print(p)
        print(f"preflight 실패: 문제 {len(problems)}줄 (본 항목 {n})", file=sys.stderr)
        return 1
    print(f"preflight 통과: {n}항목")
    return 0


# ---- 실측: 켠 행동이 실제로 일어나는가(--live N) ----
# (이름, 켜짐을 보는 설정 · None = 늘, 드문가). 드문 행동은 짧은 구간에서 0이어도 정상이라 찍기만 한다.
LIVE_ACTS = (("이동", None, False), ("먹기", None, False), ("치기", "conflict_enabled", False), ("건네기", "social_enabled", False),
             ("말하기", "brain2_lang", False), ("젖", "hum_lact", False), ("태어남", None, False), ("던지기", "throw_enabled", True))


def _live_totals(w) -> dict:
    """세계가 이미 세고 있는 누계. 말하기는 낸 낱말 누계(lang_tot) — talk 기록은 lang_log 창 안에서만 쌓여 짧은 실측이 창을 비껴가면 0이 된다."""
    from . import brain2_lang as lg
    from . import human_repro as R
    from . import kernels as k
    from . import tool
    c = w.s.counters
    return {"이동": float(w.s.ledger[k.L_MOVE]), "먹기": int(c[k.C_EATEN]), "치기": int(c[k.C_ATTACKS]), "건네기": int(c[k.C_GIFTS]),
            "말하기": int(w.lang_tot[lg.N_WORDS]), "젖": float(w.s.hm_rtot[R.HRT_MILK]), "태어남": int(c[k.C_BIRTHS]), "던지기": int(c[tool.C_THROWS])}


def live_problems(cfg, counts: dict, steps: int) -> list[str]:
    """구간 횟수를 찍고, 켜 둔 행동 가운데 드물지 않은 것이 0이면 문제 줄을 낸다."""
    out = []
    for name, key, rare in LIVE_ACTS:
        if key is not None and not getattr(cfg, key):
            continue
        n = counts[name]
        print(f"  실측 {steps}스텝 {name}: {n:g}" + (" (드묾 — 0이어도 실패 아님. 아래 장면에서 본다)" if rare else ""))
        if n <= 0 and not rare:
            out.append(f"실측: 켜 둔 {name}이(가) {steps}스텝 동안 0번")
    return out


# 드문 행동 장면: 횟수를 기다리지 않고 대상을 닿는 자리에 놓고 출력을 고정해 일어나게 한다. (이름, 켜짐을 보는 설정, 스텝 수)
SCENES = (("던지기", "throw_enabled", 10), ("치기", "conflict_enabled", 4), ("건네기", "social_enabled", 4), ("붙잡기", "aim_grab", 4))
SCENE_PAIRS = 5


def _scene(w, name: str, steps: int) -> float:
    """갈라낸 세계(버리는 것)를 steps만큼 돌려 name이 일어난 횟수를 낸다. 모두의 치기 · 건네기 · 붙잡기 출력을 끄고 고른 개체에게만 시키므로
    횟수는 장면의 것이다. 뇌가 매 스텝 출력을 다시 쓰므로 stages.after_think(출력이 마지막으로 정해지는 자리) 뒤에 덮어쓴다."""
    from . import kernels as k
    from . import stages as st
    from . import tool
    from .config import ACT_ATTACK, ACT_CARRY, ACT_GIVE, ACT_THRUST, ACT_TURN
    s, cfg = w.s, w.cfg
    free = (s.alive & (s.hm_by == 0) & (s.hm_hold == 0) & (s.gr_hold == 0) & (s.gr_by == 0) & (s.a_held < 0) & (s.a_held2 < 0)
            & (s.age >= s.hum_p[st.HU_ADULT_AGE]))
    who = np.flatnonzero(free)
    who = who[np.argsort(-s.energy[who])]                       # 건네기의 최소 에너지를 넘는 쪽부터(에너지는 넣지 않는다)
    grab_col = int(s.aim_p[st.AP_GRAB_COL]) if cfg.aim_grab else -1
    mute = [ACT_ATTACK, ACT_GIVE] + ([grab_col] if grab_col >= 0 else [])
    cmd: dict = {}
    if name == "던지기":
        items = np.flatnonzero(s.f_alive & k.tool_mask(s.f_kind))[:SCENE_PAIRS]
        for j in items:                                         # 누가 쥐고 있던 도구는 놓게 한다
            h = int(s.f_holder[j])
            if h >= 0:
                for held in (s.a_held, s.a_held2):
                    if held[h] == j:
                        held[h] = -1
                s.f_holder[j] = -1
        n = min(len(items), len(who))
        actors, targets, items = who[:n], who[:0], items[:n]
        counter = lambda: float(s.counters[tool.C_THROWS])
    else:
        n = min(SCENE_PAIRS, len(who) // 2)
        actors, targets = who[:n], who[n:2 * n]
        if name == "치기":
            cmd, counter = {ACT_ATTACK: 1.0}, lambda: float(s.counters[k.C_ATTACKS])
        elif name == "건네기":
            cmd, counter = {ACT_GIVE: 1.0}, lambda: float(s.counters[k.C_GIFTS])
        else:
            cmd, counter = {grab_col: 1.0, ACT_CARRY: -1.0}, lambda: float(s.aim_tot[st.CT0 + st.CT_GRAB])
    if n == 0:
        return 0.0
    both = np.concatenate([actors, targets])
    spots = [(float(s.x[i]), float(s.y[i])) for i in actors]
    q = 0

    def forced(s_, fs, isp, orig=st.after_think):
        orig(s_, fs, isp)
        for c in mute:
            s_.act[:, c] = 0.0
        s_.asleep[both] = 0.0
        s_.act[both, ACT_THRUST] = 0.0
        s_.act[both, ACT_TURN] = 0.0
        for c, v in cmd.items():
            s_.act[actors, c] = v
        if name == "던지기":                                     # 짝수 스텝에 쥐고 홀수 스텝에 놓으며 친다 — 놓는 스텝의 치기가 던지기다
            s_.act[actors, ACT_CARRY] = 1.0 if q % 2 == 0 else -1.0
            s_.act[actors, ACT_ATTACK] = 1.0
            if cfg.hand2_enabled:
                s_.act[actors, int(s_.tool_p[tool.TP_H2_COL])] = -1.0

    orig = st.after_think
    st.after_think = forced
    try:
        before = counter()
        for q in range(steps):
            for p, i in enumerate(actors):
                s.heading[i] = 0.0
                if name == "던지기":                              # 도구를 머리 앞 손 닿는 거리의 절반에(조준이 앞쪽만 고른다)
                    if s.a_held[i] < 0:
                        j = items[p]
                        s.x[i] = (s.fx[j] - 0.5 * (cfg.agent_radius + cfg.food_radius)) % cfg.world_w
                        s.y[i] = s.fy[j]
                else:                                             # 마주 본 쌍: 겹치지 않고(충돌이 밀어낸다) 닿는 거리 안
                    b = targets[p]
                    s.x[i], s.y[i] = spots[p]
                    s.x[b], s.y[b] = (spots[p][0] + 2.0 * cfg.agent_radius + 0.25) % cfg.world_w, spots[p][1]
                    s.heading[b] = np.pi
            w.step()
        return counter() - before
    finally:
        st.after_think = orig


def check_scenes(w) -> list[str]:
    """켜 둔 드문 행동을 장면으로 강제해 한 번도 안 일어나면 문제 줄을 낸다."""
    out = []
    for name, key, steps in SCENES:
        if not getattr(w.cfg, key):
            continue
        n = _scene(w, name, steps)
        print(f"  장면 {name}: {n:g}")
        if n <= 0:
            out.append(f"장면: 켜 둔 {name}를 시켜도 {steps}스텝 동안 0번")
    return out


def check_live(src: Path, sets: list[str], b2g_sets: list[str], steps: int) -> list[str]:
    """띄울 설정과 출발 체크포인트로 run branch와 똑같이 갈라(임시 폴더 · 끝나면 지움) steps만큼 돌리고 구간의 차로 센다."""
    from .run import Runner
    with tempfile.TemporaryDirectory(prefix="kk-preflight-") as d:
        w = Runner.branch(Path(src), Path(d) / "live", None, sets, False, False, b2g_set=b2g_sets).world
        before = _live_totals(w)
        w.run(steps)
        after = _live_totals(w)
        counts = {n: after[n] - before[n] for n in after}
        return live_problems(w.cfg, counts, steps) + check_scenes(w)


def check_want(cfg, want: list[str]) -> list[str]:
    """저장될 설정 값이 켜려던 목록(key=value)과 같은지 찍고, 다르면 문제 줄을 낸다."""
    out = []
    for item in want:
        key = item.split("=", 1)[0].strip()
        expect, got = getattr(cfg.with_overrides([item]), key), getattr(cfg, key)
        print(f"  설정 {key} = {got}" + ("" if got == expect else f"  ← 켜려던 값 {expect}"))
        if got != expect:
            out.append(f"설정: {key} = {got} (켜려던 값 {expect})")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="판 띄우기 전 자동 검사 — 켜져 있어야 할 배움 · 기억 · 사회 장치가 꺼졌거나 0이면 실패한다")
    ap.add_argument("target", nargs="?", type=Path, help="실행 폴더 · config.json · 체크포인트.npz")
    ap.add_argument("--from", dest="src", type=Path, help="갈래 따기 전 마른 검사: 바탕 체크포인트(또는 실행 폴더). --set · --b2g-set은 run branch와 같다")
    ap.add_argument("--set", action="append", default=[], metavar="key=value")
    ap.add_argument("--b2g-set", action="append", default=[], metavar="블록.통로.열=값")
    ap.add_argument("--off-why", action="append", default=[], metavar="이름=까닭", help="일부러 끈 뇌 회로 스위치와 끈 까닭(없으면 꺼진 회로에서 실패)")
    ap.add_argument("--arm", choices=ALL, default=None, help="팔(기본: 폴더 이름이 d-<팔>이면 그 팔, 아니면 on)")
    ap.add_argument("--want", action="append", default=[], metavar="key=value", help="켜려던 값 — 띄울 설정과 다르면 실패(--from과 함께)")
    ap.add_argument("--live", type=int, default=0, metavar="N", help="N스텝을 실제로 돌려 켠 행동이 0번이면 실패(--from과 함께 · 200 권장)")
    args = ap.parse_args(argv)
    if (args.want or args.live) and not args.src:
        ap.error("--want · --live는 --from과 함께 쓴다")
    if bool(args.target) == bool(args.src):
        ap.error("실행 폴더 · config.json · 체크포인트 중 하나, 또는 --from 중 하나만 준다")
    arm = args.arm or _infer_arm(args.target or args.src) or "on"
    try:
        off_why = parse_off_why(args.off_why)
    except ValueError as e:
        ap.error(str(e))
    nc = len(REAL_CIRCUITS)

    if args.src:
        cfg, alive, b2g, egg_t = _dry_branch(args.src, args.set, args.b2g_set)
        problems = check_config(cfg, arm) + check_circuits(cfg, arm, off_why)
        problems += check_genes(SimpleNamespace(s=SimpleNamespace(alive=alive, b2g=b2g, egg_t=egg_t), cfg=cfg), arm)
        problems += check_want(cfg, args.want)
        if args.live:
            problems += check_live(args.src, args.set, args.b2g_set, args.live)
        return _report(problems, n_items(cfg, arm) + nc + len(args.want))

    t = args.target
    problems: list[str] = []
    if t.is_dir():
        from . import checkpoint as ckpt
        ck = _latest_ckpt(t)
        cfgs = ([Config.load(t / "config.json")] if (t / "config.json").exists() else []) + [ckpt.read_config(ck)]
        for c in cfgs:
            for p in check_config(c, arm) + check_circuits(c, arm, off_why):
                if p not in problems:
                    problems.append(p)
        problems += check_genes(ck, arm)
        n = n_items(cfgs[-1], arm)
    elif t.suffix == ".npz":
        from . import checkpoint as ckpt
        cfg = ckpt.read_config(t)
        problems = check_config(cfg, arm) + check_circuits(cfg, arm, off_why) + check_genes(t, arm, cfg)
        n = n_items(cfg, arm)
    else:
        cfg = Config.load(t)
        problems = check_config(cfg, arm) + check_circuits(cfg, arm, off_why)
        n = n_items(cfg, arm, genes=False)
    return _report(problems, n + nc)


if __name__ == "__main__":
    sys.exit(main())
