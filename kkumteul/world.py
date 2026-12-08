"""세계 하나. 한 스텝의 순서와 사건 기록을 맡는다."""
from __future__ import annotations

import hashlib
import math

import numpy as np

from . import animals as an
from . import body as bd
from . import brain2 as b2m
from . import brain2_sound as b2snd
from . import brain2_lang as lg
from . import bush as bl
from . import egg as eg
from . import herb as hb
from . import human
from . import human_body, human_env, human_horm, human_repro, human_world
from . import pile as pl
from . import tool as tl
from . import kernels as k
from . import learn_off as lof
from . import stages as st
from .rng import S_OUT_RESEED, normal
from .config import (BOUT_GAZE, BOUT_WALK, ACT_ATTACK, ACT_CARRY, BOUT_JAW, BOUT_SPARE, EXT_CARRY, EXT_PRED, EXT_PREY, EXT_SEASON, N_NM, N_REFLEX_IN, WHEN_NEAR, Config,
                     N_REWARD)

# 2~4단계에서 새로 생긴 저장 필드. 옛 체크포인트에는 없어도 된다(그 밖의 필드가 없으면 깨진 것이다)
NEW_SINCE_STAGE1 = frozenset({"rw", "eta", "alpha", "horm", "mod", "exp_r", "e_prev", "fatigue", "asleep",
                              "epost", "epre_h", "epre_in", "Hin", "Hrec", "proto", "link", "last_proto",
                              "sig", "trail", "soil", "f_kind", "f_born", "a_held", "f_holder", "f_dropped"})

FOOD_NAMES = frozenset(f[0] for f in k.FOOD_FIELDS)
BIRTH_DTYPE = np.dtype([("id", "<i8"), ("parent", "<i8"), ("step", "<i8"),
                        ("gen", "<i4"), ("n_hidden", "<i4"), ("kind", "<i4")])
DEATH_DTYPE = np.dtype([("id", "<i8"), ("step", "<i8"), ("cause", "<i4"), ("age", "<i4"),
                        ("n_off", "<i4"), ("gen", "<i4"), ("n_hidden", "<i4"), ("eaten", "<f4")])
# 알 단속(egg_steps): 알이 먹힌 사건 하나. 칸 뜻은 egg.py 머리말 "사건 기록"
EGG_DTYPE = np.dtype([("step", "<i8"), ("eater", "<i8"), ("egg", "<i8"), ("mom", "<i8"),
                      ("gd_mom", "<f4"), ("gd_egg", "<f4"), ("bush", "<i4"), ("d_bush", "<f4"),
                      ("n_mom_bush", "<i4"), ("n_bush", "<i4"), ("n_eater_bush", "<i4"), ("mom_off", "<i4"), ("e", "<f4")])


def attack_newly_on(old: Config, new: Config) -> bool:
    """old에서 new로 바꾸며 공격 출력이 처음으로 쓰이게 되는가: 공격(conflict_enabled)이나 동물 장치가 새로 켜진다.
    꺼진 세계에서는 그 출력이 변이로 떠돌았으므로, 이때 편향을 새 개체와 같게 맞춘다(World.calm_attack).
    이미 공격이나 동물 장치가 켜져 있던 세계(출력이 쓰이고 있었다)에서 다른 쪽을 켜는 것은 처음이 아니다(먹이사슬 갈래가 진화한 공격을 지우지 않게)."""
    def used(c: Config) -> bool:
        return c.conflict_enabled or c.animals_on
    return used(new) and not used(old)


class World:
    def __init__(self, cfg: Config, populate: bool = True):
        cfg.validate()
        self.cfg = cfg
        self.fp, self.ip = k.pack_params(cfg)
        self.fs, self.isp = st.pack_stage_params(cfg)
        self.fa, self.ia = an.pack_animal_params(cfg)
        self.s = k.alloc_state(cfg)
        self.step_no = 0
        self.births: list[np.ndarray] = []   # 아직 파일에 안 쓴 사건
        self.deaths: list[np.ndarray] = []
        self.passive_births = None           # 대조 실행용: (스텝 배열, 횟수 배열)
        self.passive_deaths = None
        self.b2_filled_from = None           # 옛 뇌 2.0 배치(버전 3)에서 뒤를 채워 읽었다면 (옛 상태 칸 수, 옛 유전자 칸 수)
        self.lifetime_reset: list[str] = []  # 크기를 올려 읽을 때 0에서 다시 시작한 평생 학습 배열(내용이 있던 것만)
        self.lang_tot = np.zeros(lg.N_WORDS + 1, dtype=np.int64)   # 말 부위: 낱말별 발화 수 · 말한 개체-스텝 수(이 프로세스가 돈 것만 — 저장 안 함)
        self.talk: list[np.ndarray] = []     # 말 부위: 아직 파일에 안 쓴 talk 기록(lang_log_every 창 안의 말만)
        self.eggs: list[np.ndarray] = []     # 알 단속: 아직 파일에 안 쓴 알 먹힘 사건(EGG_DTYPE)
        self.egg_buf = np.zeros((2 * cfg.max_agents + 8, eg.N_EV), dtype=np.float64)    # 알 먹힘 사건 긁개(egg.egg_eat이 쓴다)
        self.region_moves = {"bushes": 0, "agents": 0}   # 지역(bush_regions)을 켜거나 끌 때 bush_relocate가 옮긴 덤불 · 개체 수(이 프로세스가 한 것만)
        self.hm_rprev = np.zeros(human_repro.N_HRT, dtype=np.float64)    # 번식 통계 창 기준: 지난 통계 줄 때의 hm_rtot(저장 안 함)
        self.hm_prev = np.zeros(human.N_HT, dtype=np.float64)    # 뇌 몫 창 계수: 지난 통계 줄 때의 hm_tot(저장 안 함)
        self.hw_deaths: list = []            # 세계 가지(hum_life_stat): 창 안에 죽은 개체의 (죽은 나이, 평생 둘레 몫) — 저장 안 함
        self.hw_cprev = np.zeros(5, dtype=np.float64)    # 사망 원인 몫 창 기준(저장 안 함)
        self.hw_alive0 = None                # 이번 스텝 시작 때 산 칸(죽음 줍기용 · 저장 안 함)
        self.reg_prev = None                 # 지역 이주 계수: 지난 창 끝의 (id 정렬 배열, 지역) — 저장 안 함(이어 읽은 첫 창은 0)
        if cfg.field_cap:
            self.recount_field()
        if populate:
            nb = k.populate_initial(self.s, cfg.init_agents, cfg.max_age, self.fp, self.ip)
            self._take_births(nb)
            if cfg.brain2_enabled:
                self.init_brain2(fresh=True)    # 처음 무리: 새 개체 기본값 + 개체마다 뽑은 작업 기억 읽기 무게(첫 스텝의 갈고리가 쓰기 전에)
            if cfg.learn_off_frac > 0.0:
                lof.mark(self.s, cfg)

    # ---- 설정 바꾸기(분기) ----
    def set_config(self, cfg: Config) -> None:
        """배열 크기를 바꾸지 않는 설정만 바꿀 수 있다."""
        old = self.cfg
        if old.brain2_hit_hold > 0 and cfg.brain2_hit_hold <= 0:
            self.s.hit_hold[...] = 0.0
            self.s.held_in[...] = 0.0
        for name in ("max_agents", "food_cap", "h_max", "vision_sectors", "n_spare_in",
                     "n_spare_out", "world_w", "world_h", "cell", "max_animals"):
            if getattr(old, name) != getattr(cfg, name):
                raise ValueError(f"{name}은 실행 중에 바꿀 수 없다(배열 크기가 달라진다)")
        if old.bush_enabled and cfg.bush_enabled and old.bush_n > cfg.bush_n:
            # 늘리기는 된다: 자리는 (seed, k)만으로 정해져 옛 덤불은 그대로 있고, 빠진 k만 스텝 앞에서 든 양 0으로 놓인다(bush_pass)
            raise ValueError("bush_n은 켠 채로는 실행 중에 줄일 수 없다(껐다 다시 켠다)")
        if cfg.food_slots > old.food_slots:
            raise ValueError("도구 수(tool_stone_n + tool_stick_n)는 실행 중에 먹이 배열보다 늘릴 수 없다(체크포인트를 켠 설정으로 읽는다)")
        cfg.validate()
        if self.s.bush_tot.shape[0] < k.bush_tot_len(cfg):
            # 두 열쇠 · 짝 거절을 갈래에서 새로 켠다(옛 체크포인트를 켠 설정으로 읽는 길도 여기를 지난다): 계수 칸을 0 꼬리로 늘린다.
            # 0 꼬리는 상태 해시에 안 들어가므로 늘리기만으로는 해시가 안 바뀐다
            bt = np.zeros(k.bush_tot_len(cfg), dtype=np.float64)
            bt[:self.s.bush_tot.shape[0]] = self.s.bush_tot
            self.s = self.s._replace(bush_tot=bt)
        # taste_g·soc_g는 지우지 않는다(속도 유전자는 장치를 끄고 켜도 몸에 남는다, 설계 5절)
        # juv_*를 런타임에 바꿔도 유전체는 그대로(미숙기 손잡이는 상태가 아니라 매 스텝 읽는 설정이다)
        if cfg.mind_enabled != old.mind_enabled or cfg.n_proto != old.n_proto:
            # 마음을 켜거나 끄면 평생 학습 배열의 크기가 바뀐다. 새로 만들고 0에서 시작한다
            fresh = k.alloc_state(cfg)
            self.s = self.s._replace(**{name: getattr(fresh, name) for name in k.LIFETIME_FLEX})
            self.s.last_proto[:] = 0
            self.s.e_prev[:] = self.s.energy    # 켠 첫 스텝에 엉뚱한 "에너지 변화"가 보상에 들어가지 않게
        elif (cfg.perturb_sigma > 0.0) != (old.perturb_sigma > 0.0):
            # 노드 섭동을 켜거나 끄면 연결별 흔적 배열의 크기만 바뀐다. 그때까지 배운 것(Hin, Hrec)은 그대로 둔다
            fresh = k.alloc_state(cfg)
            self.s = self.s._replace(**{name: getattr(fresh, name) for name in k.PERTURB_FLEX})
            # 두 규칙이 epost를 다른 뜻으로 쓴다(활동 흔적 / 이번 스텝에 흔든 양). 바꾸는 순간의 값이 섞이지 않게 비운다
            self.s.epost[:] = 0.0
            self.s.epre_in[:] = 0.0
            self.s.epre_h[:] = 0.0
        self.cfg = cfg
        self.fp, self.ip = k.pack_params(cfg)
        self.fs, self.isp = st.pack_stage_params(cfg)
        self.fa, self.ia = an.pack_animal_params(cfg)
        if cfg.egg_steps <= 0 and self.s.egg_t.any():
            eg.egg_hatch_all(self.s)    # 알 단속을 끈다: 남은 알을 곧바로 깨운다(에너지 그대로)
        if old.carry_enabled and not cfg.carry_enabled:
            self.release_all()
        if old.human_enabled:
            # 인간 재료 번식: 켜져 있던 임신 · 안김이 꺼지면 태아 칸을 비우고(저장고는 L_LOST) 든 아기를 내려놓는다
            human_repro.release_all(self.s, preg=old.hum_preg and not (cfg.human_enabled and cfg.hum_preg),
                                    carry=old.hum_carry_infant and not (cfg.human_enabled and cfg.hum_carry_infant))
        if old.prey_enabled and not cfg.prey_enabled:
            # 산 사냥감은 사라지고(에너지는 L_LOST), 쌓여 있던 사냥감 몫은 풀 몫으로 돌아간다
            self.clear_animals(an.ANIMAL_PREY)
            self.s.budget[0] += self.s.budget[2]
            self.s.budget[2] = 0.0
        if cfg.prey_enabled and cfg.prey_breed and not (old.prey_enabled and old.prey_breed) and self.s.budget.shape[0] > 2:
            # 초식 동물은 유입 몫을 안 쓴다: 쌓여 있던 사냥감 몫은 풀 몫으로 돌아간다
            self.s.budget[0] += self.s.budget[2]
            self.s.budget[2] = 0.0
        if old.predator_enabled and not cfg.predator_enabled:
            # 산 포식자는 사라진다(에너지는 L_LOST). 붙잡혀 있던 개체는 다음 스텝부터 그냥 움직인다
            self.clear_animals(an.ANIMAL_PRED)
            self.clear_animals(an.ANIMAL_PACK)
        if cfg.field_cap and not old.field_cap:
            self.recount_field()    # 꺼져 있던 동안 들판 알 수를 맞추지 않았다
        if old.field_cap and not cfg.field_cap:
            self.s.counters[k.C_NFIELD] = 0     # 꺼진 동안은 맞추지 않으니 남은 값이 낡지 않게 비운다
        if old.huddle_enabled and not cfg.huddle_enabled:
            self.s.huddle_cut[:] = 0.0          # 꺼진 동안 move가 지난 겨울의 절감을 쓰지 않게 비운다
        if old.taste_enabled and not cfg.taste_enabled:
            self.s.taste_m[:] = 0.0             # 꺼진 세계에 낡은 기억이 남아 해시·물려주기에 섞이지 않게 지운다
        if old.norm_enabled and not cfg.norm_enabled:
            # 꺼지면 norm_* 패스가 안 불려 기억 감쇠가 멈추고, 다시 켜면 낡은 표시·기억이 되살아난다 → 산 개체에서 지운다.
            # 유전체가 아니므로 후손에게는 안 간다
            self.clear_norm_state()
        self.s.body_p[:] = bd.pack_body_params(cfg)      # 저장 안 하는 몸 설정 묶음(kernels가 읽는다)
        if self.s.body_p[bd.BP_HITTR] == 0.0:
            self.s.hit_tr[:] = 0.0      # 최근 침 흔적을 안 쓰는 설정으로 바꾼다: 낡은 흔적이 남아 다시 켤 때 섞이지 않게(해시도 꺼진 세계와 같게)
        self.s.pile_p[:] = pl.pack_pile_params(cfg)      # 저장 안 하는 더미 설정 묶음(pile.py · after_move · eat가 읽는다)
        if old.pile_enabled and not cfg.pile_enabled:
            pl.pile_off(self.s)     # 끈다: 남은 더미는 사체로, 흩어 돌려줄 쌓인 몫은 L_LOST로(장부가 닫히게)
        self.s.bush_p[:] = bl.pack_bush_params(cfg)      # 저장 안 하는 덤불 설정 묶음(bush.py가 읽는다)
        self.s.aim_p[:] = k.pack_aim_params(cfg)         # 저장 안 하는 대상 고르기 설정 묶음
        new_cols = [cfg.body_out0 + col for col, now, was in ((BOUT_GAZE, cfg.brain2_sc_gaze, old.brain2_sc_gaze),
                                                              (BOUT_WALK, cfg.body_walk_gain, old.body_walk_gain),
                                                              (BOUT_SPARE + 1, cfg.aim_grab, old.aim_grab))
                    if cfg.body_enabled and now > 0.0 and not was > 0.0]
        if new_cols:
            self.reseed_out_rows(cfg, new_cols)          # 새로 읽기 시작하는 출력 줄(켜는 순간에만 — 이어 돌릴 때는 old도 켜져 있다)
        if (old.brain2_sc_w_cortex > 0.0 or old.brain2_sc_gaze > 0.0) and cfg.brain2_enabled and not (cfg.brain2_sc_w_cortex > 0.0 or cfg.brain2_sc_gaze > 0.0):
            self.s.b2[:, self.s.b2_l[b2m.K_SC_TOP]:self.s.b2_l[b2m.K_SC_OUT]] = 0.0     # 상구의 내림을 끈다: 낡은 값이 남지 않게
        if any(getattr(cfg, q) and not getattr(old, q) for q in ("aim_combo", "aim_last", "aim_hand", "aim_grab")):
            b2m.fill_combo(self.s, cfg)                  # 조합 행동을 새로 켠다: 타고난 무게를 개체마다 뽑는다(회로는 0에서 시작하지 않는다)
        if cfg.aim_grab and not old.aim_grab:
            self.s.bout[self.s.alive | (self.s.egg_t != 0), cfg.body_out0 + BOUT_SPARE + 1] = -1.0     # 붙잡기 명령은 놓은 쪽에서 출발(알 · 태아도 — 위의 다시 뽑기가 편향을 0으로 둔다)
        if old.aim_grab and not cfg.aim_grab:
            self.s.gr_hold[:] = 0
            self.s.gr_by[:] = 0
        self.s.tool_p[:] = k.pack_tool_params(cfg)       # 저장 안 하는 도구 설정 묶음(tool.py · 치기 · 이동이 읽는다)
        if cfg.hand2_enabled and not old.hand2_enabled:
            self.s.bout[self.s.alive, cfg.body_out0 + BOUT_SPARE] = -1.0     # 둘째 손을 새로 켠다: 쥐기 명령은 새 개체와 같게 놓은 쪽에서 출발(첫째 손의 calm_new_outputs와 같다)
        if old.hand2_enabled and not cfg.hand2_enabled:
            self.release_hand2()                                              # 끈다: 둘째 손의 물건은 든 개체의 자리에 내려놓는다
        if old.bush_enabled and old.bush_single and not (cfg.bush_enabled and cfg.bush_single and cfg.bush_arm == old.bush_arm):
            bl.bush_single_off(self.s)     # 한 마리만 뜯기를 끈다: 주인 표지를 지운다(덤불을 끄는 길보다 먼저)
        if old.bush_enabled and (old.bush_twokey_steps > 0) != (cfg.bush_twokey_steps > 0):
            bl.bush_single_off(self.s)     # 두 열쇠를 켜거나 끈다: 덤불 칸의 f_ax · f_ay를 주인 표지와 열쇠 기록이 서로 안 읽게 비운다
        if old.bush_enabled and (not cfg.bush_enabled or cfg.bush_arm != old.bush_arm):
            bl.bush_off(self.s)     # 끈다(또는 대조 팔로 바꾼다): 든 덤불은 사체로, 빈 덤불 칸은 비운다
        if cfg.bush_regions > 0 or old.bush_regions > 0:
            # 떨어진 여러 지역을 켜거나 끄거나 바꾼다: 덤불 칸을 새 자리로, 덤불 곁 개체를 같이 한 번 옮긴다(이미 제자리면 아무것도 안 한다)
            mv = bl.bush_relocate(self.s, cfg)
            self.region_moves = {key: self.region_moves[key] + v for key, v in mv.items()}
        if cfg.body_enabled and not old.body_enabled:
            self.init_body()        # 새로 켠다: 산 개체에 턱 편향·반사 처음 값을 넣는다(갈라 켜는 길)
        elif old.body_enabled and not cfg.body_enabled:
            self.clear_body()       # 끈다: 몸 상태와 반사를 지운다(다시 켜면 처음 값에서)
        elif cfg.body_enabled:
            self._switch_senses(self._sense_flags(old), self._sense_flags(cfg))   # 몸 쪽 감각 다섯을 갈라 켜고 끈다
        self._switch_sex(old, cfg)
        # 뇌 2.0: 설정 묶음 · 배치표(스위치) · 유전자 표를 다시 채운다(저장 안 하는 배열이라 제자리에서)
        L, nb, ng = b2m.brain_layout(cfg)
        self.s.b2_p[:] = b2m.pack_brain_params(cfg)
        if not cfg.brain2_sc_sound:
            self.s.say_prev[...] = 0.0
        self.s.b2_l[:] = L
        gt, grp, om = b2m.brain_tables(cfg)
        self.s.b2_gt[:] = gt
        self.s.b2_grp[:] = grp
        self.s.b2_om[:] = om
        self.s.b2_ex[:] = b2m.expand_table(cfg)
        if cfg.brain2_enabled and not old.brain2_enabled:
            self.s = self.s._replace(b2=np.zeros((cfg.max_agents, nb), dtype=np.float32),
                                     b2g=np.zeros((cfg.max_agents, ng), dtype=np.float32))
            self.init_brain2()      # 새로 켠다: 산 개체를 옛 뇌와 같게 넘어온 꼴로(문이 거의 열림 · G = N = 1 · 비평가 0)
        elif old.brain2_enabled and not cfg.brain2_enabled:
            self.clear_brain2()     # 끈다: 뇌 상태와 유전자를 지운다(다시 켜면 넘어온 꼴에서)
        if old.brain2_enabled and old.brain2_lang and cfg.brain2_enabled and not cfg.brain2_lang:
            # 말 부위를 끈다: 낸 · 들은 낱말과 뜻 · 적응 칸을 비운다(다시 켰을 때 낡은 낱말이 들리지 않게). 평생 가중치와 유전자는 남는다
            for name in ("lang_s", "lang_m", "lang_adapt"):
                c0, cn = b2m.block_table(cfg)[name]
                self.s.b2[:, c0:c0 + cn] = 0.0
        if cfg.brain2_enabled:
            # 말 부위 둘째 묶음: 꺼진 스위치의 칸을 비운다(끈 팔에 낡은 3인칭 · 이동평균 · 묶인 낱말이 남지 않게 — 처음부터 꺼진 세계에서는 이미 0이라 아무 일도 없다)
            lg.clear_lang2(self.s, cfg)
        # 겉질 보강(조각 14): 세 겹을 켜는 순간 옛 평생 몫을 w_fast = alpha ⊙ Hin으로 옮기고(넘어온 순간의 가중치가 같다), 끄는 순간 옛 꼴로 되돌리고 굳은 겹을 버린다.
        # 가지치기를 끄면 가리개를 풀고 유지비에서 빼던 수를 0으로 돌린다
        w3_old = old.brain2_enabled and old.brain2_ctx_w3 and old.mind_enabled
        w3_new = cfg.brain2_enabled and cfg.brain2_ctx_w3
        if w3_new and not w3_old:
            b2m.ctx_fast_in(self.s)
        elif w3_old and not w3_new:
            b2m.ctx_fast_out(self.s, clear=cfg.brain2_enabled)
        if not (cfg.brain2_enabled and cfg.brain2_ctx_prune):
            self.s.syn_off[:] = 0.0
            if old.brain2_enabled and old.brain2_ctx_prune and cfg.brain2_enabled:
                b2m.ctx_prune_clear(self.s)
        self._sync_sex_arrays(cfg)
        self.s.hum_p[:] = human.pack_human_params(cfg)    # 인간 재료: 설정 묶음을 새 설정으로(켜고 끄는 갈래)
        if cfg.hum_fecund_gene and not old.hum_fecund_gene and self.s.b2g.shape[1] > 1:
            # 잉태 확률 유전 형질을 켜는 갈래: 값이 0(안 쓰던 칸)인 산 개체 · 태아 · 알 칸에 처음 값 hum_fecund를 넣는다(0 그대로면 영영 불임). 이미 값이 있으면(진화한 값) 건드리지 않는다
            c = b2m.block_table(cfg, True)["fecund"][0]
            m = (self.s.alive | (self.s.egg_t != 0)) & (self.s.b2g[:, c] == 0.0)
            self.s.b2g[m, c] = np.float32(cfg.hum_fecund)
        self.s.hm_cap[:] = 1.0                            # 인간 재료 — 몸: 저장 상한 곱은 켜져 있으면 다음 스텝 머리가 다시 채운다
        lof.mark(self.s, cfg)                              # 평생 배움 끔: frac 0이면 표시를 모두 지운다
        if cfg.learn_off_frac > 0.0:
            lof.reset(self.s, cfg.brain2_enabled)          # 갈래에서 켠다: 산 개체 · 알 · 태아가 이미 배운 값도 갓난 값으로

    # ---- 유성생식 · 성선택 · 중립 표지 ----
    def _switch_sex(self, old, cfg) -> None:
        """설정을 바꾸는 순간 유성생식 장치를 맞춘다(갈라 켜는 길). 설정 묶음 sex_p를 다시 채우고,
        꺼짐 → 켜짐이면 산 개체를 반반으로 성 배정(개체 id 키 난수) · 장식 켜짐이면 orn = |N(0, σ)| · 선호 켜짐이면 선호 = N(0, σ),
        켜짐 → 꺼짐이면 성을 모두 0(무성)으로(유전자는 몸에 남는다). 중립 표지 수가 늘면 새 칸을 산 개체에 N(0, 1)로 뿌린다."""
        s = self.s
        s.sex_p[:] = k.pack_sex_params(cfg)
        fp, ip = k.pack_params(cfg)
        do_sex = cfg.sex_enabled and not old.sex_enabled
        do_orn = cfg.sex_enabled and cfg.orn_enabled and not (old.sex_enabled and old.orn_enabled)
        do_pref = cfg.sex_enabled and cfg.mate_choice == 1 and not (old.sex_enabled and old.mate_choice == 1)
        if old.sex_enabled and not cfg.sex_enabled:
            s.sex[:] = 0
            s.hit_step[:] = -1
            s.voice_tr[:] = 0.0
        if do_sex or do_orn or do_pref:
            k.sex_init_alive(s, ip, bool(do_sex), bool(do_orn), bool(do_pref))
        nn_old = old.neutral_n
        if cfg.neutral_n != nn_old:
            n_cols = max(1, cfg.neutral_n)
            if s.neu.shape[1] != n_cols:
                neu = np.zeros((s.neu.shape[0], n_cols), dtype=np.float32)
                c = min(s.neu.shape[1], n_cols)
                if nn_old > 0:
                    neu[:, :c] = s.neu[:, :c]
                self.s = s = s._replace(neu=neu)
            if cfg.neutral_n > nn_old:
                k.neutral_init_alive(s, ip, nn_old)

    def _sync_sex_arrays(self, cfg) -> None:
        """뇌 2.0 유전자 섞기용 저장 안 하는 배열(마스크 · 블록 경계)을 설정에 맞춘다. 마스크는 유성 + 뇌 2.0 세계만 (max_agents, 유전자 칸 수), 아니면 한 칸짜리."""
        s = self.s
        want = (s.alive.shape[0], s.b2g.shape[1]) if (cfg.sex_enabled and cfg.brain2_enabled) else (1, 1)
        if s.b2_xmask.shape != want:
            self.s = s = s._replace(b2_xmask=np.zeros(want, dtype=np.uint8))
        cuts = b2m.gene_cuts(cfg)
        if s.b2_cuts.shape != cuts.shape:
            self.s = s = s._replace(b2_cuts=cuts.copy())
        else:
            s.b2_cuts[:] = cuts

    # ---- 뇌 2.0 ----
    def init_brain2(self, fresh: bool = False) -> None:
        """산 개체 모두의 뇌 2.0 줄을 채운다. fresh=False(기본, 꺼진 세계에서 켤 때): 넘어온 꼴 기본값(문턱 −0.55로 문 g ≈ 0.9 · 시상 편향 6 · 작업 기억 읽기 무게 0).
        fresh=True(처음부터 켠 세계의 처음 무리): 새 개체 기본값에 읽기 무게를 개체마다 뽑는다. 죽은 칸은 0이다."""
        s, cfg = self.s, self.cfg
        s.b2[...] = 0.0
        s.b2g[...] = 0.0
        b2m.init_brain2_agents(s, b2m.gene_defaults(cfg, fresh), fresh)

    def fill_new_b2_genes(self) -> None:
        """옛 배치(버전 3)에서 채워 읽은 산 개체의 새 유전자 칸에 넘어온 개체의 기본값(지금 설정의)을 넣는다. 죽은 칸은 0 그대로. 체크포인트를 읽은 뒤
        설정을 바꿔(분기) 새 유전자의 처음 값을 바꾸려면 설정을 바꾼 다음 이 메서드를 다시 부른다(checkpoint.load가 그렇게 한다)."""
        s = self.s
        ng_old = self.b2_filled_from[1] if self.b2_filled_from else 0
        if ng_old < s.b2g.shape[1]:
            s.b2g[s.alive, ng_old:] = b2m.gene_defaults(self.cfg, False)[ng_old:]
            if self.cfg.hum_fecund_gene:
                c = b2m.block_table(self.cfg, True)["fecund"][0]
                if c >= ng_old:         # 안 태어난 칸(태아 · 알)도: 0인 채 태어나면 그 계통은 영영 불임이다
                    s.b2g[~s.alive & (s.egg_t != 0), c] = np.float32(self.cfg.hum_fecund)
            b2m.fill_ctx_m(s, self.cfg, ng_old)     # 조각 14: 작업 기억 → 겉질 이득의 무게 M(넘어온 개체는 0 — brain2_ctx_mig > 0이면 그 몫만큼 개체마다 뽑는다)
        b2m.fill_combo(s, self.cfg)     # 위에서 기본값(0)으로 덮인 뒤에 뽑는다(결정적 — 두 번 불러도 같다)

    def set_b2g(self, specs: list[str]) -> list[str]:
        """갈래를 딸 때 산 개체 전원의 뇌 유전자 칸에 값을 써 넣는다(체크포인트의 유전자는 갈래 때 안 덮이므로 설정 처음 값이 산 개체에 안 먹는다 — 이 길로만 넣는다).
        spec = "블록.통로.열=값"(예: am_out.strike.fear=2.0 · hp_out.strike.aver=2.0 · soc_out.fwd=0.5) · "블록.칸번호=값" · "블록=값"(블록 전체) ·
        "블록=default"(새 개체의 처음 값 · 지금 설정의 — 예: ctx_gain=default) · "ctx_wm_m=draw"(작업 기억 → 겉질 이득 M을 brain2_ctx_wm_sigma × brain2_ctx_mig 폭으로 개체마다 다시 뽑는다) · "feed_g=값"(몸 유전자 먹이 대주기 강도 0 ~ 1).
        값이 그 블록의 [아래 끝, 위 끝] 밖이면 거부한다. 손댄 것(스펙 · 마릿수)을 돌려준다 — 실행 기록 genome_edits에 남는다. 죽은 칸은 0 그대로.
        아직 안 태어난 칸(태아 egg_t = −1 · 알 egg_t > 0 — alive는 False지만 유전자를 이미 지녔다)에도 똑같이 쓴다: 빼먹으면 갈래 뒤에 태어나는 개체가 옛 값을 지닌 채 퍼진다."""
        s, cfg = self.s, self.cfg
        unborn = ~np.asarray(s.alive, dtype=bool) & (np.asarray(s.egg_t) != 0)
        a = np.flatnonzero(np.asarray(s.alive, dtype=bool) | unborn)
        who = f"산 개체 {int(np.count_nonzero(s.alive))}마리" + (f" + 태아 · 알 {int(unborn.sum())}칸" if unborn.any() else "")
        edits: list[str] = []
        for spec in specs:
            if "=" not in spec:
                raise ValueError(f"b2g-set은 이름=값이다: {spec}")
            key, val = (x.strip() for x in spec.split("=", 1))
            if key == "feed_g":
                v = float(val)
                if not 0.0 <= v <= 1.0:
                    raise ValueError(f"feed_g는 0 ~ 1이다: {v}")
                s.feed_g[a] = v
                edits.append(f"b2g_set: feed_g={v} ({who})")
                continue
            if not (cfg.brain2_enabled and s.b2g.shape[1] > 1):
                raise ValueError("뇌 2.0이 꺼진 세계에는 b2g-set을 쓸 수 없다")
            if key == "ctx_wm_m" and val == "draw":
                sig = float(cfg.brain2_ctx_wm_sigma) * float(cfg.brain2_ctx_mig)
                if sig <= 0.0:
                    raise ValueError("ctx_wm_m=draw는 brain2_ctx_mig > 0이 필요하다")
                for j in a:
                    b2m.draw_ctx_m(s.b2g[j], s.b2_l, int(cfg.seed), int(s.ids[j]), sig)
                edits.append(f"b2g_set: ctx_wm_m=draw (sigma={sig:g} · {who})")
                continue
            block, sel, lo, hi = b2m.resolve_gene_key(cfg, key)
            if val == "default":                                 # 새 개체의 처음 값(지금 설정의)을 산 개체 전원에게 — 예: ctx_gain=default (겉질 이득은 넘어온 개체의 기본이 0이라 갈래만으로는 안 들어간다)
                dv = b2m.gene_defaults(cfg, True)[sel].astype(np.float32)
                s.b2g[np.ix_(a, sel)] = dv[None, :]
                edits.append(f"b2g_set: {key}=default (새 개체 처음 값 · {who} · 칸 {int(sel[0])} ~ {int(sel[-1])} · 평균 {float(dv.mean()):.4g})")
                continue
            v = float(val)
            if not (lo <= v <= hi):
                raise ValueError(f"{key}={v}가 {block}의 범위 [{lo}, {hi}] 밖이다")
            s.b2g[np.ix_(a, sel)] = np.float32(v)
            edits.append(f"b2g_set: {key}={v:g} ({who} · 칸 {int(sel[0])}" + (f" ~ {int(sel[-1])}" if len(sel) > 1 else "") + ")")
        return edits

    def clear_brain2(self) -> None:
        """뇌 2.0 상태와 유전자를 지우고 배열을 한 칸짜리 0으로 돌린다(꺼진 세계의 모양 · 해시)."""
        n = self.cfg.max_agents
        self.s = self.s._replace(b2=np.zeros((n, 1), dtype=np.float32), b2g=np.zeros((n, 1), dtype=np.float32))

    # ---- 몸 2.0 ----
    def init_body(self) -> None:
        """몸 2.0을 새로 켠 세계의 산 개체를 새 개체와 같게 맞춘다: 턱 출력 편향, 반사 처음 값, 평형 기준(지금 방향·빠르기),
        몸의 평생 상태 0. 처음부터 켠 세계(World(cfg))는 random_genome이 하므로 안 부른다."""
        s, cfg = self.s, self.cfg
        self.clear_body()
        a = s.alive
        s.bout[a, cfg.body_out0 + BOUT_JAW] = cfg.body_jaw_bias
        s.reflex[a] = s.body_p[k.BP_REFLEX0:k.BP_REFLEX0 + N_NM * N_REFLEX_IN].reshape(N_NM, N_REFLEX_IN).astype(np.float32)
        s.bal[a, 0] = s.heading[a]
        s.bal[a, 1] = np.hypot(s.vx[a], s.vy[a])
        self._switch_senses((False,) * 5, self._sense_flags(cfg))      # 몸 쪽 감각 다섯 가운데 켜진 것도 산 개체에 맞춘다

    def clear_body(self) -> None:
        """몸의 평생 상태·반사 유전자를 모두 0으로, 턱 문은 열림(1)으로. 유전체가 아닌 상태가 꺼진 세계에 남지 않게 한다."""
        s = self.s
        for name in ("musc_a", "musc_f", "nm", "reflex", "pain", "hurt", "temp_ref", "bal", "since", "da_avg"):
            getattr(s, name)[...] = 0.0
        s.jaw_ok[:] = 1
        self._switch_senses((True,) * 5, (False,) * 5)

    @staticmethod
    def _sense_flags(cfg) -> tuple:
        """몸 쪽 감각 다섯(sig · dir · face · amount · own)이 실제로 켜져 있는가(body_enabled가 꺼져 있으면 모두 꺼짐)."""
        on = cfg.body_enabled
        return (on and cfg.body_sig, on and cfg.body_dir, on and cfg.body_face, on and cfg.body_amount, on and cfg.body_own)

    def _switch_senses(self, old, new) -> None:
        """몸 쪽 감각 스위치가 바뀐 만큼 산 개체의 상태를 맞춘다: 꺼지면 그 감각의 저장 필드를 기본값으로 지우고, 새로 켜지면
        산 개체마다 처음 값을 넣는다(서명은 새로 뽑아 드러냄, 에너지 기준은 지금 값). 갈라 켜는 길 · 끄는 길 모두 여기를 지난다."""
        s = self.s
        a = s.alive
        o_sig, o_dir, o_face, o_amt, o_own = old
        n_sig, n_dir, n_face, n_amt, n_own = new
        if o_sig and not n_sig:
            for name in ("sig_g", "sig_ng", "bsig", "see_sig"):
                getattr(s, name)[...] = 0.0
        if o_face and not n_face:
            s.face[...] = 0.0
            s.see_face[...] = 0.0
        if not (n_sig or n_face):
            s.see_slot[...] = -1
            s.see_c[...] = 0.0
        if (o_dir or o_amt) and not (n_dir or n_amt):
            s.lost[...] = 0.0
        if o_dir and not n_dir:
            for name in ("hit_in", "touch_in", "ctc_bear"):
                getattr(s, name)[...] = 0.0
        if o_amt and not n_amt:
            s.pain_new[...] = 0.0
        if o_own and not n_own:
            for name in ("own", "e_last", "held_last"):
                getattr(s, name)[...] = 0.0
        if n_sig and not o_sig:
            bd.body_init_sig(s, self.ip)        # 산 개체마다 서명을 새로 뽑고 드러낸다(처음 무리와 같은 식)
        if n_own and not o_own:
            s.e_last[a] = s.energy[a]           # 첫 감각의 변화가 0이 되게
            hh = s.a_held[a]
            val = np.zeros(int(a.sum()), dtype=np.float32)
            ok = hh >= 0
            ok[ok] = s.f_alive[hh[ok]] & (s.f_holder[hh[ok]] == np.flatnonzero(a)[ok])
            val[ok] = s.f_energy[hh[ok]]
            s.held_last[a] = val

    # ---- 들기: 물건 칸 ----
    def recount_field(self) -> None:
        """들판 알 수(C_NFIELD)를 살아 있는 들판 알(들판을 떠난 적 없고 사체·고기가 아닌 것) 수로 다시 센다."""
        s = self.s
        s.counters[k.C_NFIELD] = int((s.f_alive & (s.f_dropped == 0) & ~k.always_edible_mask(s.f_kind) & ~k.tool_mask(s.f_kind)).sum())

    def clear_animals(self, kind: int) -> float:
        """그 종류의 산 동물을 모두 없앤다. 몸에 든 에너지는 장부의 L_LOST로 가고, 그 합을 돌려준다."""
        s = self.s
        gone = s.an_alive & (s.an_kind == kind)
        e = 0.0
        for j in np.flatnonzero(gone):
            e += float(s.an_energy[j])
        s.ledger[k.L_LOST] += e
        s.an_energy[gone] = 0.0
        s.an_alive[gone] = False
        s.an_tgt[gone] = -1
        s.an_tid[gone] = -1
        if kind in (an.ANIMAL_PRED, an.ANIMAL_PACK):
            s.an_timer[gone] = 0
        return e

    def release_all(self) -> None:
        """모든 손을 푼다. 든 물건은 든 개체의 자리에 내려놓는다(f_dropped는 그대로 1이다)."""
        s = self.s
        items = np.flatnonzero(s.f_holder >= 0)
        holders = s.f_holder[items]
        s.fx[items] = s.x[holders]
        s.fy[items] = s.y[holders]
        s.f_holder[:] = -1
        s.a_held[:] = -1
        s.a_held2[:] = -1

    def release_hand2(self) -> None:
        """둘째 손만 푼다(hand2_enabled를 끌 때). 든 물건은 든 개체의 자리에 내려놓는다."""
        s = self.s
        h = np.flatnonzero(s.a_held2 >= 0)
        j = s.a_held2[h]
        s.fx[j] = s.x[h]
        s.fy[j] = s.y[h]
        s.f_holder[j] = -1
        s.a_held2[:] = -1

    def calm_new_outputs(self, old_n_out: int) -> list[str]:
        """크기를 올려 읽어 새로 생긴 출력 자리(old_n_out부터)의 편향을 새로 만든 개체의 기본값으로 맞춘다.
        0으로 채운 편향은 기본값과 같다. 다만 나르기(ACT_CARRY)만 새 개체가 -1에서 시작하므로 이것만 고친다.
        손댄 것을 돌려준다(없으면 빈 목록)."""
        if old_n_out <= ACT_CARRY < self.cfg.n_out:
            self.s.bout[self.s.alive, ACT_CARRY] = -1.0
            return ["bout[ACT_CARRY]=-1"]
        return []

    def reseed_out_rows(self, cfg: Config, cols: list[int]) -> None:
        """출력 줄 cols만 새 개체처럼 다시 뽑는다(편향 0 · init_w_out × 정규). 세계가 안 읽던 출력 줄은 돌연변이만 쌓여 ±1에 몰려 있다.
        산 칸 · 알 · 태아 칸 모두. 난수는 (seed, 개체 id, 줄 × h_max + 은닉 칸)의 상태 없는 해시다."""
        s = self.s
        hm = s.Wout.shape[2]
        for j in np.flatnonzero(s.alive | (s.egg_t != 0)):
            aid = int(s.ids[j])
            for o in cols:
                s.bout[j, o] = 0.0
                for q in range(hm):
                    s.Wout[j, o, q] = cfg.init_w_out * normal(cfg.seed, S_OUT_RESEED, aid, o * hm + q)

    def calm_attack(self) -> list[str]:
        """산 개체의 공격 출력 편향을 새로 만든 개체와 같은 -1로 맞춘다. 손댄 것을 돌려준다."""
        self.s.bout[self.s.alive, ACT_ATTACK] = -1.0
        return ["bout[ACT_ATTACK]=-1"]

    def reseed_attack_row(self, b0: float = -1.0, seed: int | None = None) -> list[str]:
        """산 개체의 공격 출력 행을 새 개체의 초기 분포로 다시 뽑는다: 편향 = b0(새 개체는 −1, 기울기 시작판은 −0.3),
        Wout[:, ACT_ATTACK, :] = init_w_out × 표준정규. 열은 n_hidden까지가 아니라 h_max 전체(random_genome과 같다:
        나중에 은닉이 늘어 새로 쓰이는 열도 새 개체와 같은 분포). 다른 출력 행·배열은 그대로.
        난수는 numpy 생성기(seed가 없으면 cfg.seed에서 파생)라 rng.py 용도 번호를 안 쓴다. 손댄 것을 돌려준다."""
        s = self.s
        a = np.flatnonzero(s.alive)
        gen = np.random.default_rng(self.cfg.seed + 7741 if seed is None else seed)
        s.bout[a, ACT_ATTACK] = b0
        s.Wout[a, ACT_ATTACK, :] = (self.cfg.init_w_out * gen.standard_normal((len(a), s.Wout.shape[2]))).astype(s.Wout.dtype)
        return [f"reseed_attack_row(b0={float(b0)})"]

    # ---- 사건 버퍼 ----
    def _take_births(self, nb: int) -> None:
        if nb:
            b = self.s.bbuf[:nb]
            rec = np.empty(nb, dtype=BIRTH_DTYPE)
            rec["id"], rec["parent"], rec["step"] = b[:, 0], b[:, 1], b[:, 2]
            rec["gen"], rec["n_hidden"], rec["kind"] = b[:, 3], b[:, 4], b[:, 5]
            self.births.append(rec)

    def _take_deaths(self, nd: int) -> None:
        if nd:
            d = self.s.dbuf[:nd]
            rec = np.empty(nd, dtype=DEATH_DTYPE)
            rec["id"], rec["step"], rec["cause"], rec["age"] = d[:, 0], d[:, 1], d[:, 2], d[:, 3]
            rec["n_off"], rec["gen"], rec["n_hidden"] = d[:, 4], d[:, 5], d[:, 6]
            rec["eaten"] = self.s.dbuf_f[:nd]
            self.deaths.append(rec)

    def drain_talk(self) -> np.ndarray:
        """아직 파일에 안 쓴 talk 기록(brain2_lang.TALK_DTYPE)을 꺼내고 비운다."""
        rec = np.concatenate(self.talk) if self.talk else np.empty(0, dtype=lg.TALK_DTYPE)
        self.talk = []
        return rec

    def _take_eggs(self, ne: int) -> None:
        if ne:
            b = self.egg_buf[:ne]
            rec = np.empty(ne, dtype=EGG_DTYPE)
            for c, name in ((eg.EV_STEP, "step"), (eg.EV_EATER, "eater"), (eg.EV_EGG, "egg"), (eg.EV_MOM, "mom"),
                            (eg.EV_GD_MOM, "gd_mom"), (eg.EV_GD_EGG, "gd_egg"), (eg.EV_BUSH, "bush"), (eg.EV_D_BUSH, "d_bush"),
                            (eg.EV_N_MOM_BUSH, "n_mom_bush"), (eg.EV_N_BUSH, "n_bush"), (eg.EV_N_EATER_BUSH, "n_eater_bush"),
                            (eg.EV_MOM_OFF, "mom_off"), (eg.EV_E, "e")):
                rec[name] = b[:, c]
            self.eggs.append(rec)

    def drain_eggs(self) -> np.ndarray:
        """아직 파일에 안 쓴 알 먹힘 사건(EGG_DTYPE)을 꺼내고 비운다."""
        rec = np.concatenate(self.eggs) if self.eggs else np.empty(0, dtype=EGG_DTYPE)
        self.eggs = []
        return rec

    def drain_events(self):
        b = np.concatenate(self.births) if self.births else np.empty(0, dtype=BIRTH_DTYPE)
        d = np.concatenate(self.deaths) if self.deaths else np.empty(0, dtype=DEATH_DTYPE)
        self.births, self.deaths = [], []
        return b, d

    # ---- 계절 ----
    def in_winter(self, t: int) -> bool:
        """스텝 t가 겨울인가: 해의 끝 winter_len 스텝. 겨울이 꺼져 있으면 늘 False."""
        cfg = self.cfg
        return cfg.season_enabled and t % cfg.season_period >= cfg.season_period - cfg.winter_len

    def in_autumn(self, t: int) -> bool:
        """스텝 t가 가을인가: 겨울 바로 앞 autumn_len 스텝. 겨울이 꺼져 있으면 늘 False."""
        cfg = self.cfg
        if not cfg.season_enabled:
            return False
        u = t % cfg.season_period
        return cfg.season_period - cfg.winter_len - cfg.autumn_len <= u < cfg.season_period - cfg.winter_len

    def season(self, t: int) -> tuple[float, float, float, float]:
        """스텝 t의 계절: (풀 배수, 기초 대사 배수, 해 위상 sin, cos).
        겨울은 해의 끝 winter_len 스텝, 가을은 그 바로 앞 autumn_len 스텝이다(갈라 켜는 스텝이 해의 배수면 봄에서 시작한다).
        가을·겨울 밖의 풀 배수는 해 평균이 1이 되게 잡는다. 꺼져 있으면 (1, 1, 0, 0)."""
        cfg = self.cfg
        if not cfg.season_enabled:
            return 1.0, 1.0, 0.0, 0.0
        P, W, A = cfg.season_period, cfg.winter_len, cfg.autumn_len
        ang = 2.0 * math.pi * ((t % P) / P)
        if self.in_winter(t):
            return float(cfg.winter_mult), float(cfg.winter_basal_mult), math.sin(ang), math.cos(ang)
        if self.in_autumn(t):
            return float(cfg.autumn_mult), 1.0, math.sin(ang), math.cos(ang)
        rest = (P - float(cfg.winter_mult) * W - float(cfg.autumn_mult) * A) / (P - W - A)
        return rest, 1.0, math.sin(ang), math.cos(ang)

    def spoil_mult(self, t: int) -> float:
        """스텝 t의 부패 속도 배수: 겨울이면 spoil_winter_mult, 아니면 1."""
        return float(self.cfg.spoil_winter_mult) if self.in_winter(t) else 1.0

    # ---- 한 스텝 ----
    def step(self) -> None:
        s, fp, ip = self.s, self.fp, self.ip
        fs, isp = self.fs, self.isp
        cfg = self.cfg
        mind, social, niche = cfg.mind_enabled, cfg.social_enabled, cfg.niche_enabled
        t = self.step_no
        gw, gh = int(ip[k.Q_GW]), int(ip[k.Q_GH])
        inv_cell = fp[k.P_INV_CELL]
        learn_off = cfg.learn_off_frac > 0.0
        if learn_off:
            lof.mark(s, cfg)         # 평생 배움 끔 표시: 어떤 배움보다 먼저(스텝 사이에 들어온 개체 포함)
        grass, basal, sn, cs = self.season(t)
        hum = s.hum_p[human.HU_ON] != 0.0
        hum_temp = hum and s.hum_p[human_env.HU_TEMP_ON] != 0.0
        if hum_temp:
            basal = 1.0     # 인간 재료 — 기온(hum_temp): 겨울 기초 대사 배수 대신 기온에서 셈한 떨림 곱 hm_met가 맡는다(두 번 셈 금지)
        g = grass       # 풀 몫의 배수. 사냥감이 켜지면 유입의 사냥감 몫을 먼저 떼어 낸다
        mix_t = isp[st.I_NORM_MIX_PERIOD]
        if mix_t > 0 and t > 0 and t % mix_t == 0:
            st.norm_mix(t, s, fs, isp)       # 섞기: 스텝 맨 앞(첫 build_grid 앞)이라 낡은 격자를 보는 커널이 없다
        if cfg.prey_enabled and not cfg.prey_breed:
            an.prey_inflow(s, self.fa, self.ia, grass)
            g = grass * (1.0 - cfg.prey_inflow_frac)
        if niche:
            st.niche_world(t, s, fs, isp, g)
        if cfg.tool_enabled:
            tl.tool_pass(t, s, fp, ip)              # 도구: 빠진 돌 · 막대기 칸을 놓는다(spawn_food 앞 · 먹이 상한과 무관)
        k.mark_bite_stun(s.alive, s.touch, s.bite_stun, cfg.hit_stops_eat)
        if cfg.bush_enabled:
            bl.bush_pass(t, s, fp, ip)              # 덤불: 빠진 칸을 놓고 다시 자라게 하고 상한 넘는 몫은 흩어진 먹이 유입으로(spawn_food 앞)
        if cfg.herb_enabled:
            hb.herb_pass(t, s, fp, ip)              # 약초: 드문드문 새 포기를 놓는다(spawn_food 앞 · 먹이 상한과 무관 · 영양 0이면 에너지가 안 들어온다)
        k.spawn_food(t, s, fp, ip, g)
        if cfg.spoil_enabled:
            k.spoil_food(t, s, fp, ip, self.spoil_mult(t))
        if cfg.pile_enabled:
            pl.pile_pass(s, fp, ip)                 # 더미: 썩히고 보태는 목록을 다시 짓는다(격자 짓기 앞)
        if cfg.prey_enabled and not cfg.prey_breed:
            an.spawn_prey(t, s, self.fa, self.ia)
        if (cfg.prey_enabled and cfg.prey_breed) or cfg.predator_enabled:
            an.fc_inject(t, s, self.fa, self.ia)    # 먹이사슬: 마릿수가 0인 종을 들여온다(L_INJECT)
        k.build_grid(s.x, s.y, s.alive, inv_cell, gw, gh, s.a_start, s.a_items, s.cursor)
        k.build_grid(s.fx, s.fy, s.f_alive, inv_cell, gw, gh, s.f_start, s.f_items, s.cursor)
        if hum:
            # 인간 재료(human_enabled): 곱 칸 넷 · 환경 신호를 되돌리고 환경 → 호르몬 → 몸 순서로 단계 함수를 부른다(감각 · 뇌 앞). 꺼져 있으면 곱 칸은 늘 1이다
            human.reset_mults(s, s.hum_p)
            human_env.step(t, s, s.hum_p, fp, ip)
            human_horm.step(t, s, s.hum_p, fp, ip)
            human_body.step(t, s, s.hum_p, fp, ip)
            human_repro.step(t, s, s.hum_p, fp, ip)     # 번식: 갓난이 속도 상한 · 임신 후기 속도(저장된 상태에서 다시 셈해 hm_spd에 곱한다 — 곱 칸은 스텝 머리에서만 효과가 있다)
            human_world.step(t, s, s.hum_p, fp, ip)      # 세계: 둘레의 어른 수 · 평생 둘레 몫(켜진 때만)
            if s.hum_p[human_world.HW_STAT_ON] != 0.0:
                human_world.begin_step(self)
        k.sense(t, s, fp, ip)
        if social:
            st.social_sense(s, fs, isp)
        if niche:
            st.trail_sense(s, fs, isp)
        if isp[st.I_NORM_ON]:
            st.norm_tick(s, fs, isp)                # 규범: 삼가기 기억 감쇠(감각 블록 앞)
            st.norm_sense(t, s, fs, isp)            # 규범 감각 블록(표시 시야·곁 밝기·방금 벌·내 기억)
        if cfg.season_enabled:
            k.write_ext2(s.alive, s.obs, cfg.ext_in0 + EXT_SEASON, sn, cs)
        if cfg.carry_enabled:
            k.write_held(s.alive, s.a_held, s.f_kind, s.obs, cfg.ext_in0 + EXT_CARRY)
            if cfg.hand_feels_infant:
                k.write_held_infant(s.alive, s.hm_hold, s.obs, cfg.ext_in0 + EXT_CARRY)
        if cfg.prey_enabled:
            an.sense_animals(s.alive, s.x, s.y, s.heading, s.obs, cfg.ext_in0 + EXT_PREY, s.an_alive, s.an_kind,
                             s.an_x, s.an_y, an.ANIMAL_PREY, cfg.prey_radius, fp[k.P_VRANGE], cfg.vision_fov,
                             cfg.world_w, cfg.world_h)
        if cfg.predator_enabled:
            # 먹이사슬: 가장 가까운 포식자(두 종) 방향. 본 개체만 아는 정보(경보 신호의 조건)
            an.sense_animals2(s.alive, s.x, s.y, s.heading, s.obs, cfg.ext_in0 + EXT_PRED, s.an_alive, s.an_kind,
                              s.an_x, s.an_y, an.ANIMAL_PRED, an.ANIMAL_PACK, cfg.pred_radius, fp[k.P_VRANGE],
                              cfg.vision_fov, cfg.world_w, cfg.world_h)
        body = cfg.body_enabled
        brain2 = cfg.brain2_enabled
        if body:
            egg_vis = cfg.egg_steps > 0 and bool(s.egg_t.any())
            if egg_vis:
                # 알 단속: 몸 시야(서명 · 표정)가 알을 개체로 보게 알을 넣은 격자를 짓고, 감각 뒤 산 개체만의 격자로 되돌린다(같은 자리라 맨 앞에 지은 것과 같다)
                k.build_grid(s.x, s.y, s.alive | (s.egg_t > 0), inv_cell, gw, gh, s.a_start, s.a_items, s.cursor)
            bd.body_sense(t, s, fp, ip)             # 몸 2.0: 통증·온도·평형·고유감각·호르몬·시간 감각(감각들이 다 쓴 뒤)
            if s.hum_p[human.HU_ON] != 0.0:
                human_body.sense(s)                 # 인간 재료 — 몸: 빈칸 BIN_INJURY에 상처를 싣는다
            if hum:
                human_env.sense_tail(t, s, s.hum_p, fp, ip)     # 인간 재료 환경: 몸 블록 빈칸(빛 · 멜라토닌 · 앓음 · 영양 모자람) — k.sense가 obs를 비운 뒤에 써야 남는다
            if cfg.hand2_enabled:
                k.write_held2(s.alive, s.a_held2, s.f_kind, s.obs, cfg.hand2_in)   # 둘째 손 감각(몸 블록 빈칸 · 첫째 손과 같은 값 규칙)
            if egg_vis:
                k.build_grid(s.x, s.y, s.alive, inv_cell, gw, gh, s.a_start, s.a_items, s.cursor)
        if mind:
            st.mind_update(s, fs, isp)
            if brain2:
                if cfg.brain2_lang:
                    # 말 부위(조각 15): 지난 스텝에 낸 낱말을 듣는 반경 안 가장 가까운 말한 개체에게서 듣는다(격자는 이 스텝 맨 앞에 지은 것). 창 안이면 talk 기록
                    rec = lg.hear_pass(t, s, fp, ip, cfg.bush_enabled and cfg.bush_arm != "scatter",
                                       lg.log_window(cfg.lang_log_every, cfg.lang_log_len, t - 1))
                    if rec is not None and len(rec):
                        self.talk.append(rec)
                if cfg.brain2_sc_sound or cfg.brain2_sc_hit_out:
                    b2snd.sense_pass(t, s, fp, ip, cfg)     # 소리 · 시야 밖 맞음의 방위 → 상구
                b2m.brain2_pre(t, s, fp, ip)        # 뇌 2.0: 뇌간 → 시상 → 뇌 블록 입력, mod = 앞 스텝의 도파민 터짐(body_gate 자리)
                if not cfg.brain2_nm and cfg.body_da_learn:
                    bd.body_gate(s)                 # 조절물질 핵을 끈 병변이면 임시 도파민 문이 맡는다(몸 세계와 같게)
            elif body and cfg.body_da_learn:
                bd.body_gate(s)                     # 임시: 학습 조절 신호를 도파민 수치의 변화로 덮는다(뇌 설계가 나오면 갈아 끼운다)
            if brain2 and b2m.ctx_active(s.b2_l):
                # 뇌 2.0 겉질 보강(조각 14): 스위치가 하나라도 켜지면 겉질 한 스텝을 brain2_ctx가 맡는다(모두 꺼져 있으면 아래 옛 커널이 그대로 돈다 — 비트까지 같다)
                b2m.brain2_think(t, s, fs[st.F_TRACE], 1.0 - fs[st.F_HEBB_DECAY], fs[st.F_SLEEP_FORGET], fs[st.F_SLEEP_KEEP])
            else:
                st.think_plastic(t, s, fs, isp)
        else:
            k.think(s)
        if brain2:
            if learn_off:
                lof.drop_recall(s)                   # 배움 끔: 떠올린 값은 비평가가 읽기 전에 지운다
            b2m.brain2_post(t, s, fp, ip, basal)    # 뇌 2.0: 기저핵 → 조절물질 → 운동핵(s.act를 문 지난 명령으로 덮음) · 뇌 값 빼기
            if cfg.brain2_lang:
                lg.speak_tail(s, cfg.lang_cost, self.lang_tot)   # 말 부위: 말 한 번의 값(장부의 이동 칸 — 옛 신호 비용과 같은 길) · 낱말별 누계
        if cfg.sleep_one:                           # 몸의 잠 = 뇌 잠(뇌가 깨면 이 스텝부터 몸이 명령을 따른다)
            st.sleep_sync(s.alive, s.asleep, s.b2, int(s.b2_l[b2m.K_SLEEP]) + b2m.SL_ASLEEP)
        if body:
            bd.body_act(t, s, fp, ip, basal)        # 몸 2.0: 뇌 출력을 근육·분비 명령으로 읽고 옛 행동 칸을 힘으로 덮는다
        if mind or social:
            st.after_think(s, fs, isp)
        if isp[st.I_NORM_ON]:
            st.norm_mark_events(t, s, fs, isp)     # 규범: sig 원천 표시와 잡음(출력이 정해진 뒤, 공격 앞)
        if cfg.sex_enabled:
            # 유성생식: 목소리 · 말 자취 갱신 + 수컷의 장식 유지비(행동이 정해진 뒤 · 이동 앞)
            k.sex_pass(s, int(s.b2_l[b2m.K_LANG_S] + b2m.LS_SAID) if (brain2 and cfg.brain2_lang) else -1)
        if cfg.huddle_enabled:
            if hum:
                k.huddle(s, fp, ip, human_env.huddle_on(t, s, s.hum_p, fp, self.in_winter(t)))   # 인간 재료 환경: 기온 장치가 켜지면 추운 개체가 있을 때만
                human_env.huddle_fix(t, s, s.hum_p, fp)                                           # 춥지 않은 개체는 뭉쳐도 안 준다
            else:
                k.huddle(s, fp, ip, self.in_winter(t))
        k.move(s, fp, ip, basal)
        if mind or niche:
            st.after_move(s, fs, isp, basal)
        if cfg.pile_enabled:
            pl.pile_deposit(t, s, fp, ip)           # 더미: 쌓기 출력을 내놓는다(켜져 있으면 after_move의 거름 쌓기는 쉰다)
        if cfg.animals_on:
            an.move_animals(t, s, self.fa, self.ia)
        if cfg.prey_enabled and cfg.prey_breed:
            an.prey_breed_pass(t, s, self.fa, self.ia)     # 초식 동물: 대사 · 달아나기 · 뜯기 · 굶음 · 나뉨
        if cfg.predator_enabled:
            an.pred_move(t, s, self.fa, self.ia)           # 포식자: 대사 · 쫓기 · 붙잡은 대상 묶기
        if cfg.aim_grab:
            st.grab_hold(s, fs, isp)                       # 붙잡힌 이는 이동 뒤에 손 닿는 거리 안으로 묶인다(격자를 짓기 전)
        if cfg.hum_carry_infant and s.hum_p[human.HU_ON] != 0.0 and s.hm_by.any():
            # 인간 재료 안김: 들린 아기는 든 개체의 자리에 겹쳐 있으므로 충돌 격자에서 뺀다(서로 밀리지 않게)
            k.build_grid(s.x, s.y, s.alive & (s.hm_by == 0), inv_cell, gw, gh, s.a_start, s.a_items, s.cursor)
        else:
            k.build_grid(s.x, s.y, s.alive, inv_cell, gw, gh, s.a_start, s.a_items, s.cursor)
        k.collide(s, fp, ip)
        if cfg.carry_enabled:
            k.carry(t, s, fp, ip)
            if cfg.hand2_enabled:
                k.carry2(t, s, fp, ip)              # 둘째 손: 첫째 손이 집은 뒤라 같은 물건을 두 손이 집지 않는다
        if cfg.aim_grab:
            st.grab_new(t, s, fs, isp)              # 물건 집기 뒤: 첫째 손이 비어 있을 때만 사람을 잡는다
        if cfg.throw_enabled:
            tl.throw_pass(t, s, fp, ip, self.fa, self.ia)     # 던지기: 이번 스텝에 놓은 도구 가운데 치기 출력이 > 0인 손의 것을 날린다(맞히면 피해)
        k.eat(t, s, fp, ip)
        if cfg.bush_enabled and cfg.bush_arm != "scatter":
            bl.bush_eat(t, s, fp, ip)               # 덤불: 곁의 n마리가 각자 bush_bite / n씩 뜯는다(juv_pass · watch_meals 앞)
        if brain2 and cfg.brain2_lang and cfg.lang_hear_reward > 0.0:
            lg.hear_reward_tail(s, float(fp[k.P_E_REPRO]))      # 말 부위: 듣는 쪽 보상 배움(먹기 · 덤불 뜯기가 끝난 뒤 — 읽기만 한다)
        if ip[k.Q_JUV_COUNT]:
            # 곁 머무름 계수기·졸업표(juv_enabled 또는 juv_measure). 격자를 안 쓰는 읽기 전용 측정이라 watch_meals 앞에 둔다
            k.juv_pass(t, s, fp, ip)
            if ip[k.Q_TEACH] and ip[k.Q_TEACH_WHEN] == WHEN_NEAR:
                k.teach_pass(t, s, fp, ip)      # 보여 주기 비용(near)
        if ip[k.Q_SOC]:
            # 보고 배우기: 충돌로 위치가 바뀐 뒤라 격자를 새로 짓는다(꺼져 있으면 추가 호출 없음). 켜면 give·attack도 새 격자를 본다
            k.build_grid(s.x, s.y, s.alive, inv_cell, gw, gh, s.a_start, s.a_items, s.cursor)
            k.watch_meals(t, s, fp, ip)
        if ip[k.Q_FEED]:
            k.feed_pass(t, s, fp, ip)           # 먹이 대주기(돌봄 대조). juv_pass가 채운 par_slot을 쓴다
        if social:
            st.give(s, fs, isp)
        if cfg.conflict_enabled:
            st.attack(t, s, fs, isp)
        if isp[st.I_NORM_ON]:
            # 규범: attack 뒤에 격자를 다시 지어(충돌로 바뀐 위치) 벌 보기, 그다음 유병률·만료 에피소드(process_deaths 앞).
            # 격자를 attack 앞에 지으면 attack이 보는 이웃이 꺼진 세계와 달라져 불활성 = 꺼짐 해시가 깨진다
            k.build_grid(s.x, s.y, s.alive, inv_cell, gw, gh, s.a_start, s.a_items, s.cursor)
            st.watch_pun(t, s, fs, isp)
            st.norm_account(t, s, fs, isp)
        if cfg.egg_steps > 0:
            ne = eg.egg_eat(t, s, fp, ip, self.egg_buf)     # 알 단속: 치기 출력을 낸 개체가 곁의 알을 먹는다(사망 긁개를 process_deaths 앞에 옮긴다)
            self._take_deaths(ne)
            self._take_eggs(ne)
        if cfg.prey_enabled or cfg.predator_enabled:
            an.attack_animals(t, s, self.fa, self.ia)
            if cfg.sync_prey_enabled:
                an.sync_prey(t, s, self.fa, self.ia)    # 때 맞춤: 물어뜯기의 아무는 채우기 다음에 이 채우기가 돈다
        if cfg.predator_enabled:
            self._take_deaths(an.pred_kill(t, s, self.fa, self.ia))    # 포식자: 붙잡기 끝 · 굶음 · 나뉨(사망 긁개를 process_deaths 앞에 옮긴다)
        if s.hum_p[human.HU_ON] != 0.0:
            human_body.tail(t, s, s.hum_p, fp, ip)  # 인간 재료 — 몸: 이번 스텝의 맞음 · 근육 쓰임을 저장 칸에 쌓는다 · 직접 사망(기본 꺼짐)
        if hum:
            human_env.reap(t, s, fp, ip, s.hum_p)    # 인간 재료 환경: 병 · 영양 모자람으로 죽을 개체의 에너지를 0으로(process_deaths가 처리)
        nd = k.process_deaths(t, s, fp, ip)
        self._take_deaths(nd)
        if s.hum_p[human_world.HW_STAT_ON] != 0.0:
            human_world.collect_deaths(self)        # 세계: 이번 스텝에 죽은 칸의 나이 · 둘레 몫을 줍는다(칸이 새 개체로 덮이기 전)
        nb = k.process_births(t, s, fp, ip)
        if self.cfg.passive:
            nb, nd = k.passive_events(t, s, fp, ip, self._passive_count(self.passive_births, t),
                                      self._passive_count(self.passive_deaths, t))
            self._take_deaths(nd)
        nb += k.reseed(t, s, fp, ip, nb)
        self._take_births(nb)
        if body:
            bd.body_inherit(t, s, fp, ip, basal)    # 몸 2.0: 새로 태어난 개체의 반사 변이·평형 맞춤, 추위 적어 두기
            if hum_temp:
                human_env.cold_tail(t, s, s.hum_p, fp, ip)      # 인간 재료 기온: 이미 있는 추위 감각에 새 기온에서 셈한 추위를 적는다
        if brain2:
            b2m.brain2_inherit(t, s, fp, ip)        # 뇌 2.0: 새로 태어난 개체의 유전자 변이·처음 상태, 독 아픔 옮겨 적기
        if cfg.egg_steps > 0:
            eg.egg_tick(t, s, nb, cfg.egg_steps)    # 알 단속: 알을 깨우고 이번 스텝의 자연 출생을 알로 바꾼다(몸 · 뇌의 처음 상태가 정해진 뒤)
        if learn_off:
            lof.mark(s, cfg)                         # 이번 스텝에 난 개체 · 알 · 태아도 첫 배움 전에 표시를 갖는다
            lof.reset(s, brain2)                     # 이 스텝의 모든 배움 · 복기 뒤: 표시 1의 배운 값을 갓난 값으로
        self.step_no = t + 1
        s.counters[k.C_STEP] = self.step_no

    def run(self, n: int) -> None:
        for _ in range(n):
            self.step()

    # ---- 재난 (각본) ----
    def strike(self, x: float, y: float, radius: float, kill: float = 1.0, burn_food: bool = True,
               key: int = 0) -> int:
        """운석. (x, y) 둘레 반지름 radius 안의 개체를 kill 확률로 죽이고 burn_food면 먹이도 없앤다.

        스텝과 스텝 사이에 부른다. 사망 기록의 스텝은 이제 돌 스텝(step_no)이다.
        key는 누가 죽는지 정하는 난수 번호다(같은 스텝에 여러 번 떨어뜨릴 때 서로 다르게 준다).
        죽은 수를 돌려준다.
        """
        cfg = self.cfg
        nd = k.strike(self.step_no, self.s, self.fp, self.ip, float(x) % cfg.world_w, float(y) % cfg.world_h,
                      float(radius), float(kill), bool(burn_food), int(key), 0)
        self._take_deaths(nd)
        return int(nd)

    @staticmethod
    def _passive_count(table, t: int) -> int:
        if table is None:
            return 0
        steps, counts = table
        i = np.searchsorted(steps, t)
        if i < len(steps) and steps[i] == t:
            return int(counts[i])
        return 0

    def set_passive_schedule(self, births: np.ndarray, deaths: np.ndarray) -> None:
        """본 실행의 사건 기록에서 스텝별 자연 출생·사망 횟수를 뽑아 대조 실행 일정으로 쓴다."""
        # 재주입도 따라 한다(재주입은 원래 살아 있는 무작위 개체의 복제라 대조 실행의 출생과 뜻이 같다).
        # 빼면 본 실행은 하한에서 버티는데 대조 실행만 무너진다.
        nat = births[(births["kind"] == k.BIRTH_NATURAL) | (births["kind"] == k.BIRTH_RESEED)]
        self.passive_births = np.unique(nat["step"], return_counts=True)
        self.passive_deaths = np.unique(deaths["step"], return_counts=True)

    # ---- 저장 ----
    def state_arrays(self) -> dict:
        return {name: getattr(self.s, name) for name in k.SAVED_FIELDS}

    def load_arrays(self, arrays: dict) -> bool:
        """저장된 배열을 읽는다. 옛 체크포인트(입출력 자리가 적거나 2~4단계 배열이 없는 것)도 받는다:
        모자란 입출력 자리는 0 가중치로 채우고, 없는 유전자는 기본값으로, 평생 상태는 0에서 시작한다."""
        s = self.s
        missing = []
        exact = True        # 저장된 것과 모양까지 똑같이 읽었는가(아니면 저장 때의 상태 해시와 견줄 수 없다)
        self.b2_filled_from = None      # 뇌 2.0 줄이 짧은 옛 배치(버전 3)였다면 (상태 칸 수, 유전자 칸 수) — 뒤는 채워 읽었다
        for name in k.SAVED_FIELDS:
            dst = getattr(s, name)
            if name not in arrays:
                if name in k.HASH_DEFAULTS or name in k.ANIMAL_SAVED:
                    # 이 필드가 생기기 전의 체크포인트. 기본값(동물은 빈 배열)에서 시작하고, 기본값뿐이거나 산 동물이
                    # 없으면 해시에 넣지 않으므로 저장 때의 상태 해시와 그대로 견줄 수 있다(빠진 것으로 치지 않는다)
                    continue
                if name not in NEW_SINCE_STAGE1:
                    raise ValueError(f"체크포인트에 {name}이 없다")
                missing.append(name)
                continue
            src = arrays[name]
            if dst.shape == src.shape:
                dst[...] = src
                continue
            was_exact, exact = exact, False
            if name in k.LIFETIME_FLEX:
                if src.any():
                    self.lifetime_reset.append(name)
                dst[...] = 0
            elif (name in ("b2", "b2g") and self.cfg.brain2_enabled and src.ndim == 2 and src.shape[0] == dst.shape[0]
                  and src.shape[1] < dst.shape[1]):
                # 뇌 2.0 배치가 블록을 끝에만 덧붙여 자랐다(버전 3 → 4): 옛 줄은 새 줄의 앞머리다. 뒤는 0으로 채운다(유전자 뒤는 아래에서 기본값으로)
                exact = False
                dst[...] = 0
                dst[:, :src.shape[1]] = src
                # 늘지 않은 쪽 줄은 모양이 같아 위 `continue`로 빠지므로 옛 칸 수 = 지금 칸 수다(0으로 두면 fill_new_b2_genes가 0번 칸부터
                # 산 개체의 진화한 유전자를 전부 기본값으로 덮는다 — 상태 줄만 늘어난 버전 올림에서 갈래 때 뇌 유전자가 지워진 버그). 읽는 차례와 무관하게 맞다
                prev = self.b2_filled_from or (self.s.b2.shape[1], self.s.b2g.shape[1])
                self.b2_filled_from = (src.shape[1] if name == "b2" else prev[0], src.shape[1] if name == "b2g" else prev[1])
            elif (src.ndim == dst.ndim and all(a <= b for a, b in zip(src.shape, dst.shape))
                  and (name in ("budget", "counters", "bush_tot") or (name in ("Win", "Wout", "bout")
                                            and src.shape[0] == dst.shape[0]))):
                dst[...] = 0
                dst[tuple(slice(0, n) for n in src.shape)] = src
                if name in ("budget", "counters", "bush_tot"):
                    exact = was_exact
            elif name == "neu" and src.ndim == 2 and src.shape[0] == dst.shape[0]:
                # 중립 표지 수(neutral_n)가 저장 때와 다르다: 겹치는 칸만 옮기고 나머지는 0(늘어난 칸의 처음 값은 set_config가 뿌린다)
                dst[...] = 0
                c = min(src.shape[1], dst.shape[1])
                dst[:, :c] = src[:, :c]
                exact = False
            elif name in k.ANIMAL_SAVED and src.ndim == 1 and src.shape[0] < dst.shape[0]:
                # 동물 배열을 늘려 읽는다(먹이사슬 갈래가 max_animals를 올림): 앞은 그대로, 뒤는 빈 칸. 해시는 산 칸만 보므로 같다
                dst[...] = k.HASH_DEFAULTS.get(name, 0)
                dst[:src.shape[0]] = src
                exact = was_exact
            elif name in FOOD_NAMES and src.ndim == 1 and src.shape[0] < dst.shape[0]:
                # 먹이 배열을 늘려 읽는다(갈래가 food_cap을 올림): 앞은 그대로, 뒤는 빈 칸(f_alive 거짓). 빈 칸을 훑어 찾으므로(_place_food) 차례가 안 바뀐다
                dst[...] = k.HASH_DEFAULTS.get(name, 0)
                dst[:src.shape[0]] = src
            elif name == "bush_tot" and src.ndim == 1 and src.shape[0] > dst.shape[0]:
                dst[...] = src[:dst.shape[0]]       # 두 열쇠를 끄고 이어 읽는다: 꼬리 계수는 버린다(해시에서도 빠진 칸)   # 늘어난 꼬리는 0이고 해시가 0 꼬리를 넣지 않으므로 저장 때와 같다
            else:
                raise ValueError(f"{name}: 크기가 다르다 {src.shape} != {dst.shape}")
        if self.b2_filled_from is not None:
            self.fill_new_b2_genes()
        if "eta" in missing:
            s.eta[:] = self.cfg.eta_init
        if "alpha" in missing:
            # 전부 0이면 갈라낸 직후 한 세대 동안 학습이 아무 효과도 낼 수 없다
            gen = np.random.default_rng(self.cfg.seed + 977)
            s.alpha[:] = (self.cfg.alpha_init * gen.standard_normal(s.alpha.shape)).astype(np.float32)
        if "rw" in missing:
            s.rw[:] = 0.0
            s.rw[:, :N_REWARD] = np.array([1.0, 0.5, 0.0, 0.2, 0.5, -0.2, 0.2, 0.0], dtype=np.float32)
        # f_born이 없던 옛 체크포인트의 먹이는 난 스텝이 0으로 채워진다. 부패를 켜면 모두 오래된 먹이로 취급된다
        if "e_prev" in missing:
            s.e_prev[:] = s.energy
        if self.cfg.field_cap:
            self.recount_field()
        if self.cfg.learn_off_frac > 0.0:
            lof.mark(self.s, self.cfg)       # 저장 안 하는 배움 끔 표시를 개체 id에서 다시 셈한다
        # 저장 안 하는 mark_pun(이 표시 에피소드에 벌 받았나)은 이어 읽으면 모른다: 표시가 있던 개체는 2(미지)로 두어
        # 그 에피소드를 표시당 집행 확률에서 뺀다(계수만; 동작은 mark_pun을 안 읽는다)
        s.mark_pun[(s.mark_t >= 0) & s.alive] = 2
        # 저장 안 하는 "제 지난 신호"는 저장된 sig로 채운다(이어 읽은 첫 스텝의 울림 판정이 이어 돌린 세계와 같게)
        s.own_sig[...] = s.sig
        s.own_sig_id[:] = s.ids
        self.step_no = int(s.counters[k.C_STEP])
        return exact and not missing

    def state_hash(self) -> str:
        """저장되는 상태 전체의 해시. 재현성 점검에 쓴다."""
        m = hashlib.sha256()
        s = self.s
        alive = s.alive
        if s.egg_t.any():
            alive = alive | (s.egg_t != 0)    # 알 단속(egg_t > 0) · 인간 재료 임신(태아 칸 egg_t = −1)인 칸도 저장되는 상태다(없으면 산 칸만 — 옛 해시 그대로)
        m.update(str(self.step_no).encode())
        for name, _, _, saved in k.AGENT_FIELDS:
            if saved:
                # 죽은 칸에 남은 값은 뜻이 없으므로 살아 있는 칸만 본다
                if name == "page_m" and not self.cfg.mut_model:
                    continue        # 새 변이 모형이 꺼져 있으면 낳은 부모 나이 칸은 해시에 안 넣는다(옛 해시와 같게)
                v = getattr(s, name)[alive]
                if name in ("b2", "b2g") and v.ndim == 2 and self.cfg.brain2_enabled:
                    tab = b2m.block_table(self.cfg, genes=name == "b2g")
                    for tail in (("fecund",) if name == "b2g" else ()) + ("combo2", "combo"):      # 맨 끝 꼬리(잉태 확률 유전자 · 조합 행동 둘)가 모두 0이면 넣지 않는다(꺼진 세계의 해시 = 옛 것). 다른 꼬리보다 먼저, 뒤의 것부터 뺀다
                        nc = tab[tail][1]
                        if v.shape[1] > nc and not v[:, -nc:].any():
                            v = v[:, :-nc]
                        else:
                            break
                if name == "b2" and v.ndim == 2 and self.cfg.brain2_enabled:
                    nh = b2m.block_table(self.cfg)["hab"][1]          # 무뎌짐 꼬리(맨 끝)가 모두 0이면 넣지 않는다(꺼진 세계의 해시 = 옛 것). gate_e보다 먼저 뺀다
                    if v.shape[1] > nh and not v[:, -nh:].any():
                        v = v[:, :-nh]
                if name == "b2" and v.ndim == 2 and self.cfg.brain2_enabled:
                    ne = b2m.block_table(self.cfg)["gate_e"][1]       # brain-innate: 문 자격 흔적 꼬리(맨 끝)가 모두 0이면 넣지 않는다(꺼진 세계의 해시가 이 장치가 생기기 전과 같게)
                    if v.shape[1] > ne and not v[:, -ne:].any():
                        v = v[:, :-ne]
                if name == "b2g" and v.ndim == 2 and self.cfg.brain2_enabled and v.shape[1] > 1 and not v[:, -1:].any():
                    v = v[:, :-1]                                       # brain-innate: 물러나기 유전자(맨 끝 한 칸)가 모두 0이면 넣지 않는다(brain2_fear_dir가 꺼진 세계 = 옛 해시)
                if name == "b2" and v.ndim == 2 and v.shape[1] > b2m.B2_L2_TAIL and not v[:, -b2m.B2_L2_TAIL:].any():
                    v = v[:, :-b2m.B2_L2_TAIL]      # 말 부위 둘째 묶음(3인칭 · 지난 일 · 의도) 꼬리가 모두 0이면 넣지 않는다(버전 15의 해시와 같게)
                if name == "b2" and v.ndim == 2 and v.shape[1] > b2m.B2_HR_TAIL and not v[:, -b2m.B2_HR_TAIL:].any():
                    v = v[:, :-b2m.B2_HR_TAIL]      # 보상 배움 꼬리가 모두 0이면 넣지 않는다(이 장치를 안 쓰는 세계의 해시가 장치가 생기기 전과 같게)
                if name in k.HASH_DEFAULTS and (v == k.HASH_DEFAULTS[name]).all():
                    continue    # 기본값뿐이면 넣지 않는다: 그 장치를 안 쓰는 세계의 해시가 이 필드가 생기기 전과 같게
                m.update(np.ascontiguousarray(v).tobytes())
        fa = s.f_alive
        for name, _, saved in k.FOOD_FIELDS:
            if saved:
                v = getattr(s, name)[fa]
                if name in k.HASH_DEFAULTS and (v == k.HASH_DEFAULTS[name]).all():
                    continue
                m.update(np.ascontiguousarray(v).tobytes())
        aa = s.an_alive
        if aa.any():    # 산 동물이 없으면 넣지 않는다(동물 장치를 안 쓰는 세계의 해시가 동물 배열이 생기기 전과 같게)
            for name in k.ANIMAL_SAVED:
                v = getattr(s, name)[aa]
                if name in k.HASH_DEFAULTS and (v == k.HASH_DEFAULTS[name]).all():
                    continue
                m.update(np.ascontiguousarray(v).tobytes())
        # 늘어난 꼬리가 모두 0이면 넣지 않는다(기본 길이 세계·옛 체크포인트의 해시와 같게)
        c = s.counters
        if not c[k.N_COUNTERS_BASE:].any():
            c = c[:k.N_COUNTERS_BASE]
        elif not c[k.N_COUNTERS_HARSH:].any():
            c = c[:k.N_COUNTERS_HARSH]      # 먹이사슬 꼬리가 모두 0이면 넣지 않는다(먹이사슬 앞 해시와 같게)
        elif not c[k.N_COUNTERS_EXT_OLD:].any():
            c = c[:k.N_COUNTERS_EXT_OLD]    # 던지기 꼬리(C_THROWS · C_THROW_HITS)가 모두 0이면 넣지 않는다(던지기 앞 해시와 같게)
        m.update(c.tobytes())
        m.update(s.ledger.tobytes())
        b = s.budget
        m.update((b[:k.N_BUDGET_BASE] if not b[k.N_BUDGET_BASE:].any() else b).tobytes())
        if s.trail.any() or s.soil.any():   # 땅이 비어 있으면 넣지 않는다(1~3단계 해시가 그대로 유효하게)
            m.update(s.trail.tobytes())
            m.update(s.soil.tobytes())
        if s.pile_tot.any():                # 더미를 안 쓴 세계는 넣지 않는다(더미 장치가 생기기 전 해시와 같게)
            m.update(s.pile_tot.tobytes())
        if s.bush_tot.any():                # 덤불을 안 쓴 세계는 넣지 않는다
            bt = s.bush_tot
            if not bt[k.N_BUSH_T_BASE:].any():
                bt = bt[:k.N_BUSH_T_BASE]
            elif not bt[k.N_BUSH_T:].any():
                bt = bt[:k.N_BUSH_T]           # 짝 거절 꼬리가 모두 0이면 넣지 않는다(두 열쇠 세계의 해시와 같게)
            m.update(bt.tobytes())
        if s.egg_tot.any():                 # 알을 안 쓴 세계는 넣지 않는다
            m.update(s.egg_tot.tobytes())
        if s.sex_tot.any():                 # 유성생식을 안 쓴 세계는 넣지 않는다
            m.update(s.sex_tot.tobytes())
        return m.hexdigest()

    # ---- 졸업표(저장하지 않는다: 이 프로세스가 미숙기 전체를 본 새끼만 쌓인다) ----
    def grad_table(self) -> dict:
        """태그 행(0~TAG_ROWS-1)마다 {GT_NAMES 이름: 값}. 태그가 범위 밖이면 가장자리 행에 접혀 있다."""
        tab = self.s.grad_tab
        return {row: {name: float(tab[row, c]) for c, name in enumerate(k.GT_NAMES)} for row in range(tab.shape[0])}

    def reset_grad_table(self) -> None:
        """졸업표를 0으로(관찰 창·겨루기 시작에서 부른다)."""
        self.s.grad_tab[:] = 0.0

    # ---- 규범의 씨앗: 상태 지우기와 계수표(계수표는 저장하지 않는다) ----
    def clear_norm_state(self) -> None:
        """산 개체의 표시·벌 시각·삼가기 기억과 계수용 칸을 기본값으로."""
        s = self.s
        a = s.alive
        s.mark_t[a] = -1
        s.pun_t[a] = -1
        s.mem[a] = 0.0
        s.loot[a] = 0.0
        s.loot_t[a] = -1
        s.mark_vslot[a] = -2
        s.mark_vid[a] = -2
        s.mark_pun[a] = 0
        s.pun_role[a] = -1

    def norm_table(self) -> dict:
        """태그 행(0~3, 4 = 접힌 칸)마다 {NT_NAMES 이름: 값}."""
        tab = self.s.norm_tab
        return {row: {name: float(tab[row, c]) for c, name in enumerate(k.NT_NAMES)} for row in range(tab.shape[0])}

    def norm_role_table(self) -> dict:
        """집행 역할(self·kin·stranger)마다 {벌금, 벌 비용, 벌 횟수}."""
        tab = self.s.norm_tab_role
        names = ("pun_fine", "pun_cost", "n_pun")
        return {role: {name: float(tab[r, c]) for c, name in enumerate(names)} for r, role in enumerate(k.RT_ROLES)}

    def reset_norm_tables(self) -> None:
        """규범 계수표·역할표·구간표를 0으로(관찰 창·겨루기 시작에서 부른다)."""
        self.s.norm_tab[:] = 0.0
        self.s.norm_tab_role[:] = 0.0
        self.s.norm_hist[:] = 0.0

    # ---- 요약 ----
    def summary(self, window: bool = True) -> dict:
        """산 개체 요약. window=True면 뇌 몫(brain_frac_*)의 창을 여기서 끊는다(통계 줄마다 한 번). 체크포인트 메타 같은 곁다리 호출은 window=False."""
        s = self.s
        a = s.alive
        n = int(a.sum())
        c = s.counters
        out = {
            "step": self.step_no,
            "pop": n,
            "food": int(c[k.C_NFOOD]),
            "births": int(c[k.C_BIRTHS]),
            "deaths_starve": int(c[k.C_DEATH_STARVE]),
            "deaths_age": int(c[k.C_DEATH_AGE]),
            "deaths_passive": int(c[k.C_DEATH_PASSIVE]),
            "deaths_disaster": int(c[k.C_DEATH_DISASTER]),
            "reseeds": int(c[k.C_RESEED]),
            "blocked": int(c[k.C_BLOCKED]),
            "eaten": int(c[k.C_EATEN]),
        }
        if n:
            out.update({
                "energy_mean": float(s.energy[a].mean()),
                "age_mean": float(s.age[a].mean()),
                "gen_mean": float(s.gen[a].mean()),
                "gen_max": int(s.gen[a].max()),
                "hidden_mean": float(s.n_hidden[a].mean()),
                "hidden_max": int(s.n_hidden[a].max()),
                "sigma_mean": float(s.sigma[a].mean()),
                "speed_mean": float(np.hypot(s.vx[a], s.vy[a]).mean()),
            })
            cfg = self.cfg
            if cfg.mind_enabled:
                out.update({
                    "eta_mean": float(s.eta[a].mean()),
                    "alpha_abs_mean": float(np.abs(s.alpha[a]).mean()),
                    "asleep_frac": float((s.asleep[a] > 0).mean()),
                    "hebb_abs_mean": float(np.abs(s.Hrec[a]).mean()),
                    "dopamine_mean": float(s.horm[a, 2].mean()),
                    "eta_gene_med": float(np.median(s.eta[a])),     # 학습률 유전자의 중앙값
                    "plast_cost_tot": float(s.plast_tot[0]),        # 학습 비용(plast_cost) 누계(이 프로세스가 돈 것만 — 저장 안 함)
                })
            if cfg.learn_off_frac > 0.0:
                out["learn_off_n"] = int(np.count_nonzero(s.learn_off[a]))
            if cfg.social_enabled:
                out.update({
                    "signal_abs_mean": float(np.abs(s.sig[a]).mean()),
                    "gifts": int(c[k.C_GIFTS]),
                })
            if cfg.conflict_enabled:
                out["attacks"] = int(c[k.C_ATTACKS])
                out["deaths_killed"] = int(c[k.C_DEATH_KILLED])
                if cfg.attack_team_steps > 0:
                    out["atk_team"] = int(s.atk_tot[k.AT_TEAM])     # 함께 친 맞힘 수 누계(피해가 다 들어간 것 · 이 프로세스가 돈 것만, 저장 안 함)
                    out["atk_solo"] = int(s.atk_tot[k.AT_SOLO])     # 혼자 친 맞힘 수 누계(피해가 줄어든 것 · 이 프로세스가 돈 것만)
            if cfg.aim_mode != "off":
                # 대상 고르기 누계(이 프로세스가 돈 것만): aim_<갈래>_<칸>. 칸의 뜻은 kernels.AIM_COLS
                for q, kind in enumerate(k.AIM_KINDS):
                    for c_, col in enumerate(k.AIM_COLS):
                        out[f"aim_{kind}_{col}"] = int(s.aim_tot[q * k.N_AIM_T + c_])
                if cfg.aim_combo:
                    for c_, col in ((k.CT_N, "multi"), (k.CT_RULE, "not_rule"), (k.CT_ACT, "give_ne_attack")):
                        out[f"combo_{col}"] = int(s.aim_tot[k.CT0 + c_])
                for on, c_, col in ((cfg.aim_hand, k.CT_OVER, "hand_over"), (cfg.aim_grab, k.CT_GRAB, "grab"),
                                    (cfg.aim_grab, k.CT_FREE, "grab_free"), (cfg.aim_last, k.CT_LAST, "last_pick")):
                    if on:
                        out[f"combo_{col}"] = int(s.aim_tot[k.CT0 + c_])
            if cfg.sex_enabled or cfg.neutral_n > 0:
                out.update(self.sex_stats())
            if cfg.sex_enabled:
                # 암수 나이 · 에너지의 중앙값(산 개체 · 그 성이 없으면 안 낸다)
                for nm_, code in (("f", 1), ("m", 2)):
                    g = a & (s.sex == code)
                    if g.any():
                        out["age_med_" + nm_] = float(np.median(s.age[g]))
                        out["e_med_" + nm_] = float(np.median(s.energy[g]))
            if s.hum_p[human_horm.HU_HORM_ON] != 0.0:
                out.update(human_horm.stats(s, s.hum_p, self.fp))      # 인간 재료 — 호르몬: hm_T_f · hm_T_m · hm_prl_mean · oxt_mean · cry_n
            if cfg.food_cap_replace:
                out["food_replaced"] = int(c[k.C_FOOD_REPLACED])
            if cfg.food_kinds_enabled:
                out["poisoned"] = int(c[k.C_POISONED])
                out["good_kind"] = k.cfg_good_kind(cfg, self.step_no)
            if cfg.taste_enabled:
                out["taste_plus"] = float(s.taste_m[a, 0].mean())     # +로 보이는 먹이의 기억 평균
                out["taste_minus"] = float(s.taste_m[a, 1].mean())    # -로 보이는 먹이의 기억 평균
                if cfg.food_kinds_enabled:
                    # 지금 독인 모양 쪽 기억의 평균. 방금 돈 스텝(step_no - 1) 기준이라
                    # 다음 스텝 값인 good_kind와 독이 바뀌는 순간에는 어긋날 수 있다
                    bad = 1 - k.cfg_good_kind(cfg, max(self.step_no - 1, 0))
                    out["taste_on_poison"] = float(s.taste_m[a, 1 if bad == k.KIND_B else 0].mean())
                if cfg.taste_gene_enabled:
                    # 산 개체의 실제 배움 속도 평균(유전자 장치). 추세는 판정이 아니라 단서
                    out["taste_rate_mean"] = float(np.clip(cfg.taste_rate + s.taste_g[a], 0.0, 1.0).mean())
                if cfg.soc_taste_enabled:
                    # 산 개체의 실제 보고 배우는 속도 평균(사회 학습). 추세는 판정이 아니라 단서
                    out["soc_rate_mean"] = float(np.clip(cfg.soc_rate + s.soc_g[a], 0.0, 1.0).mean())
                if cfg.teach_enabled:
                    out["show_g_mean"] = float(s.show_g[a].mean())     # 산 개체의 보여 주기 강도 평균(단서, 판정 아님)
            if cfg.feed_enabled:
                out["feed_g_mean"] = float(s.feed_g[a].mean())         # 산 개체의 먹이 대주기 강도 평균
            if c[k.C_MIGRANTS] > 0 or (s.tag[a] != 0).any():
                # 이주해 온 생물과 그 후손의 비율. 이주가 있었던 세계는 그 계통이 다 사라져도 0으로 적는다
                out["migrant_frac"] = float((s.tag[a] != 0).mean())
            if cfg.niche_enabled:
                out.update({
                    "trail_mean": float(s.trail.mean()),
                    "soil_total": float(s.soil.sum()),
                    "fertile_food": int(c[k.C_FERTILE]),
                })
        # 아래 키는 개체 수와 상관없이 낸다(모두 죽은 순간에도 열이 끊기지 않게)
        out.update(self.brain_frac(window))
        out.update(human_body.stats(self.s, self.s.hum_p))
        out.update(self.repro_stats(window))
        if s.hum_p[human.HU_ON] != 0.0:
            out.update(human_env.stats(self, window))     # 인간 재료 환경 통계(sleep_frac · sick_frac · hm_cold_frac …)
        if human_world.stat_on(self.cfg):
            out.update(human_world.life_stats(self, window))      # 세계: 혼자 대 무리 속 수명 · 사망 원인 몫(창을 여기서 끊는다)
        if self.cfg.juv_enabled or self.cfg.juv_measure:
            tot = self.s.grad_tab.sum(axis=0)
            grad, dead = float(tot[k.GT_GRAD]), float(tot[k.GT_DEAD])
            out["juv_births_recorded"] = int(grad + dead)
            if grad + dead > 0:
                out["grad_rate"] = grad / (grad + dead)
            if tot[k.GT_PAR_ALIVE] > 0:
                out["par_near_frac"] = float(tot[k.GT_PAR_NEAR] / tot[k.GT_PAR_ALIVE])
        if self.cfg.norm_measure or self.cfg.norm_enabled:
            tot = self.s.norm_tab.sum(axis=0)
            alive_steps = float(tot[k.NT_ALIVE_STEPS])
            if alive_steps > 0:
                out["norm_expo_frac"] = float(tot[k.NT_EXPO]) / alive_steps      # 설계의 θ_t: 닿는 이웃이 있는 개체 스텝 비율
                out["norm_take_per_step"] = float(tot[k.NT_TAKE]) / alive_steps
            # 맞공격·되치기 계수(누적, 계수표를 지운 뒤부터): 맞은 공격·같은 스텝 서로 친 쌍·경과 k스텝 안 되치기
            out["norm_hits"] = float(tot[k.NT_HIT])
            out["norm_mutual"] = float(tot[k.NT_MUTUAL])
            for kk, col in zip(k.RET_KS, (k.NT_RET1, k.NT_RET5, k.NT_RET20)):
                out[f"norm_ret{kk}"] = float(tot[col])
            out["norm_hit_hawk"] = float(tot[k.NT_HIT_HAWK])      # 맞은 대상의 뇌 공격 출력 > 0(매-비둘기 정의 후보)
            out["norm_hit_hawk5"] = float(tot[k.NT_HIT_HAWK5])    # > 0.5
            if self.cfg.norm_loot_steps > 0:
                # 노획물 털이(누적): 턴 공격 수·그 가운데 벌·턴 에너지
                out["norm_rob"] = float(tot[k.NT_ROB])
                out["norm_rob_pun"] = float(tot[k.NT_ROB_PUN])
                out["norm_rob_amt"] = float(tot[k.NT_ROB_AMT])
            if self.cfg.norm_coal_steps > 0:
                out["norm_coal"] = float(tot[k.NT_COAL])        # 연합 할인(누적): 함께 친 공격 수
            if self.cfg.norm_enabled:
                # p2 = 2자 벌 ÷ 내가 피해자인 표시된 이웃이 닿은 기회, p3 = 3자 벌 ÷ 산 남이 피해자인 기회(분모가 없으면 안 낸다)
                if tot[k.NT_OPP_SELF] > 0:
                    out["norm_pun_rate_2nd"] = float(tot[k.NT_PUN_2ND] / tot[k.NT_OPP_SELF])
                if tot[k.NT_OPP_OTHER] > 0:
                    out["norm_pun_rate_3rd"] = float((tot[k.NT_PUN_3_KIN] + tot[k.NT_PUN_3_STR]) / tot[k.NT_OPP_OTHER])
                if alive_steps > 0:
                    out["norm_mark_prevalence"] = float(tot[k.NT_MARKED_STEPS]) / alive_steps
                epis = float(tot[k.NT_MARK_EPIS0:k.NT_MARK_EPIS1 + 1].sum())
                if epis > 0:
                    # 표시당 집행 확률(만료·죽음으로 닫힌 에피소드 가운데 벌 받은 몫). 미지(종류 2: 이어 읽기 전에 붙은
                    # 표시)는 벌 여부를 몰라 뺀다
                    out["norm_punished_per_episode"] = float(tot[k.NT_MARK_EPIS_PUN0:k.NT_MARK_EPIS_PUN1 + 1].sum()) / epis
        if self.cfg.body_enabled:
            bt = s.body_tot
            if n:
                nmn = s.nm[a].mean(axis=0)
                for g, name in enumerate(("da", "5ht", "na", "oxt", "cort")):
                    out[f"body_nm_{name}"] = float(nmn[g])
                out["body_fatigue_mean"] = float(s.musc_f[a].mean())       # 근육 아홉의 지친 몫 평균
                out["body_pain_mean"] = float(s.pain[a].mean())
                out["body_jaw_shut_frac"] = float((s.jaw_ok[a] == 0).mean())      # 지금 턱 문이 닫힌 개체 몫
                if self.cfg.body_sig:
                    out["body_sig_spread"] = float(s.bsig[a].std(axis=0).mean())      # 산 개체 서명의 차원별 표준편차 평균
                if self.cfg.body_face:
                    fm = s.face[a].mean(axis=0)
                    out["body_face_mean_pain"], out["body_face_mean_fear"], out["body_face_mean_anger"] = (float(fm[0]), float(fm[1]), float(fm[2]))
            # 누계(이 프로세스가 돈 것만 — 저장 안 함)
            out["body_cost_muscle"] = float(bt[bd.BT_COST_MUSCLE])
            out["body_cost_hormone"] = float(bt[bd.BT_COST_HORMONE])
            out["body_cost_arousal"] = float(bt[bd.BT_COST_AROUSAL])
        if self.cfg.brain2_enabled:
            L2, bt2 = s.b2_l, s.b2_tot
            if n:
                def cols(name_k: int, width: int) -> np.ndarray:
                    return s.b2[:, L2[name_k]:L2[name_k] + width][a]       # 열을 먼저 자른다(행 전체를 복사하지 않게)
                out["b2_da_burst_mean"] = float(cols(b2m.K_NM_BURST, b2m.N_NM7)[:, b2m.NM_DA].mean())   # 도파민 터짐 평균
                out["b2_gate_mean"] = float(cols(b2m.K_GATE, b2m.CH_WM0).mean())                         # 운동 통로 열둘의 문 평균(앞이마 넷 뺌)
                out["b2_asleep_frac"] = float(cols(b2m.K_SLEEP, 5)[:, b2m.SL_ASLEEP].mean())             # 잠 스위치가 켜진 개체 몫
                out["b2_nogo_mean"] = float(cols(b2m.K_NOGO, int(L2[b2m.L_NC] * L2[b2m.L_NX])).mean())   # NoGo 가중치 평균
            out["b2_cost"] = float(bt2.sum())                       # 누계(이 프로세스가 돈 것만 — 저장 안 함): 쉬는 값 + 활동비 + 배움 값
            out["b2_cost_rest"] = float(bt2[b2m.BT2_REST])
            out["b2_cost_act"] = float(bt2[b2m.BT2_ACT])
            out["b2_cost_plast"] = float(bt2[b2m.BT2_PLAST])
            if self.cfg.brain2_lang:
                out.update(lg.lang_stats(s, self.lang_tot))        # 말 부위: 낱말별 발화 수 누계(이 프로세스가 돈 것만) · 말한 개체-스텝 수 · 지금 말하는 · 듣는 몫
        if self.cfg.pile_enabled:
            ps = pl.pile_stats(s)       # 통계 넷(deposited · owner_ate · other_ate · rot)과 잔여 칸. 읽는 법 docs/pile.md
            for key, v in ps.items():
                out[f"pile_{key}"] = v
        if self.cfg.bush_enabled:
            for key, v in bl.bush_stats(s).items():     # 덤불 통계. 읽는 법 docs/bush.md
                out[f"bush_{key}"] = v
        if self.cfg.bush_regions > 0:
            # 지역별 머릿수(지역 = 가장 가까운 지역 중심)
            cnt = np.bincount(bl.region_of(self.cfg, s.x[a], s.y[a]), minlength=self.cfg.bush_regions) if n else np.zeros(self.cfg.bush_regions, int)
            for r in range(self.cfg.bush_regions):
                out[f"reg{r}_n"] = int(cnt[r])
        if self.cfg.egg_steps > 0 or s.egg_tot.any():
            for key, v in eg.egg_stats(s).items():      # 알 단속 통계. 읽는 법 egg.egg_stats
                out[f"egg_{key}"] = v
        if self.cfg.huddle_enabled:
            out["huddle_cut_mean"] = float(s.huddle_cut[a].mean()) if n else 0.0
        if self.cfg.prey_enabled:
            out["prey_alive"] = int((s.an_alive & (s.an_kind == an.ANIMAL_PREY)).sum())
            out["prey_killed"] = int(c[k.C_PREY_KILLED])
            out["prey_hunters"] = int(c[k.C_HUNTERS])     # 쓰러뜨린 사냥감마다 붙어 있던 공격자 수의 합
            out["prey_hits"] = int(c[k.C_PREY_HITS])      # 사냥감을 친 개체-스텝 수
            pm = s.an_alive & (s.an_kind == an.ANIMAL_PREY)
            out["prey_body_mean"] = float(s.an_energy[pm].mean()) if pm.any() else 0.0   # 산 사냥감 몸 평균(뜯기면 준다)
            out["deaths_killed"] = int(c[k.C_DEATH_KILLED])
        if (self.cfg.prey_enabled and self.cfg.prey_breed) or self.cfg.predator_enabled:
            # 먹이사슬: 종별 마릿수 · 누계(animals.py 머리말 "먹이사슬")
            kinds = s.an_kind
            for name, kd in (("prey", an.ANIMAL_PREY), ("solo", an.ANIMAL_PRED), ("pack", an.ANIMAL_PACK)):
                msk = s.an_alive & (kinds == kd)
                out[f"fc_{name}_alive"] = int(msk.sum())
                out[f"fc_{name}_e_mean"] = float(s.an_energy[msk].mean()) if msk.any() else 0.0
            for key, ci in (("prey_born", k.C_FC_PREY_BORN), ("prey_starved", k.C_FC_PREY_STARVED),
                            ("prey_eaten", k.C_FC_PREY_EATEN), ("solo_born", k.C_FC_SOLO_BORN),
                            ("solo_starved", k.C_FC_SOLO_STARVED), ("solo_killed", k.C_FC_SOLO_KILLED),
                            ("pack_born", k.C_FC_PACK_BORN), ("pack_starved", k.C_FC_PACK_STARVED),
                            ("pack_killed", k.C_FC_PACK_KILLED), ("inject", k.C_FC_INJECT), ("grabs", k.C_FC_GRABS),
                            ("pred_hits", k.C_FC_PRED_HITS), ("pack_predated", k.C_FC_PACK_PREDATED),
                            ("aged", k.C_FC_AGED), ("rescues", k.C_RESCUES), ("chases", k.C_CHASES),
                            ("predated", k.C_DEATH_PREDATED)):
                out[f"fc_{key}"] = int(c[ci])
        if self.cfg.sync_prey_enabled:
            out["sync_bites"] = int(c[k.C_SYNC_BITES])              # 값을 얻은 울림 수
            out["sync_take"] = float(s.sync_tot[an.ST_TAKE])        # 얻은 한 입의 합(이 프로세스가 본 것만 — 저장 안 함)
        if self.cfg.tool_enabled or self.cfg.hand2_enabled:
            out.update(tl.tool_stats(s))                            # 도구를 켠 세계에만 적는다(꺼진 세계의 통계 줄은 그대로)
        return out

    def brain_frac(self, window: bool = True) -> dict:
        """뇌 몫(창 = 지난 통계 줄 이후): brain_frac_adult = Δ뇌 ÷ (Δ기초 + Δ뇌) — 어른(age >= repro_min_age)만, brain_frac_juv — 미숙 개체만.
        누계 hm_tot는 human_enabled와 무관하게 늘 센다(저장 안 함 · 이 프로세스가 돈 것만). 창에 센 것이 없으면 그 키는 안 낸다."""
        cur = self.s.hm_tot.copy()
        d = cur - self.hm_prev
        if window:
            self.hm_prev = cur
        out: dict = {}
        den = d[human.HT_BASAL_AD] + d[human.HT_BRAIN_AD]
        if den > 0.0:
            out["brain_frac_adult"] = float(d[human.HT_BRAIN_AD] / den)
        den = d[human.HT_BASAL_JUV] + d[human.HT_BRAIN_JUV]
        if den > 0.0:
            out["brain_frac_juv"] = float(d[human.HT_BRAIN_JUV] / den)
        return out

    def repro_stats(self, window: bool = True) -> dict:
        """인간 재료 번식 통계(켜진 장치만): hm_preg_n(임신 중인 태아 수) · hm_held_n(들린 아기 수) · hm_F_mean(근친 계수 > 0인 개체 평균) +
        창 안(지난 통계 줄 이후)의 hm_conceive(잉태) · hm_miscarry(유산 — 바탕 · 외상 · 굶주림 합) · hm_mom_died(어미가 죽어 잃은 태아) · hm_birth(출산) ·
        hm_milk(건넨 젖 합) · hm_inbred_death(근친 새끼의 사망). 창 누계는 저장 안 하는 hm_rtot(이 프로세스가 돈 것만)."""
        hu = self.s.hum_p
        if hu[human.HU_ON] == 0.0:
            return {}
        out = human_repro.stats(self.s, hu)
        cur = self.s.hm_rtot.copy()
        d = cur - self.hm_rprev
        if window:
            self.hm_rprev = cur
        R = human_repro
        if hu[R.HU_PREG_ON] != 0.0:
            out["hm_conceive"] = int(d[R.HRT_CONCEIVE])
            out["hm_miscarry"] = int(d[R.HRT_MISC_BASE] + d[R.HRT_MISC_HIT] + d[R.HRT_MISC_STARVE])
            out["hm_mom_died"] = int(d[R.HRT_MOM_DIED])
            out["hm_birth"] = int(d[R.HRT_BIRTH])
            if hu[R.HU_BIRTH_DEATH] != 0.0:
                out["hm_birth_death"] = int(d[R.HRT_BIRTH_DEATH])
        if hu[R.HU_LACT_ON] != 0.0:
            out["hm_milk"] = float(d[R.HRT_MILK])
        if hu[R.HU_INBREED_ON] != 0.0:
            out["hm_inbred_death"] = int(d[R.HRT_INBRED_DEATH])
        return out

    def sex_stats(self) -> dict:
        """유성생식 · 성선택 · 중립 표지 통계(stats.jsonl · 산 개체가 있을 때): 암수 머릿수 · 짝짓기 수 · 후보가 없어 못 낳은 수 · 후보 수 분포 · 번식한 수컷 몫(쏠림) ·
        선호 · 장식 평균과 표준편차 · 고른 수컷이 점수 1등이었던 몫 · 겨루기 잠금 횟수 · 중립 표지 평균 분산. 누계는 저장하는 sex_tot에서 읽는다."""
        s, cfg = self.s, self.cfg
        a = s.alive
        out: dict = {}
        if cfg.sex_enabled:
            t = s.sex_tot
            nf, nm = int((a & (s.sex == 1)).sum()), int((a & (s.sex == 2)).sum())
            out.update({"sex_f": nf, "sex_m": nm, "sex_0": int((a & (s.sex == 0)).sum()),
                        "matings": int(s.counters[k.C_MATINGS]), "mate_nocand": int(t[k.ST_NOCAND]),
                        "mate_cand": [int(t[k.ST_CAND1 + q]) for q in range(4)],      # 후보가 1 · 2 · 3 · 4마리 이상이었던 낳을 조건 갖춘 암컷 수(누계)
                        "mate_blocked": int(t[k.ST_BLOCKED]), "mate_locked": int(t[k.ST_LOCKED]),
                        "contest_hits": int(t[k.ST_CONTEST_HITS]), "mate_multi": int(t[k.ST_MULTI])})
            if (cfg.mate_choice == 1 or cfg.mate_choice_sc) and t[k.ST_MULTI] > 0:
                out["mate_top_frac"] = float(t[k.ST_TOP] / t[k.ST_MULTI])        # 후보가 둘 이상일 때 점수 1등을 고른 몫(무작위면 후보 수 분의 1 어림) · mate_choice_sc면 상구가 주목한 개체를 고른 몫
            if cfg.repro_gate_min > 0.0:
                out["repro_gate_blocked"], out["repro_gate_passed"] = int(s.gate_tot[0]), int(s.gate_tot[1])   # 이 실행 동안의 누계(저장 안 함)
            m = a & (s.sex == 2)
            if m.any():
                out["male_sired_frac"] = float((s.n_sire[m] > 0).mean())          # 산 수컷 가운데 한 번이라도 아비가 된 몫(작을수록 쏠림)
                out["male_sired_max"] = int(s.n_sire[m].max())
            for name in ("orn", "pref_orn", "pref_voice", "voice_tr"):
                v = getattr(s, name)[a].astype(np.float64)
                out[name + "_mean"] = float(v.mean())
                out[name + "_sd"] = float(v.std())
        if cfg.neutral_n > 0:
            v = s.neu[a].astype(np.float64)
            out["neu_mean"] = float(v.mean())
            out["neu_var"] = float(v.var(axis=0).mean())                          # 칸마다 개체 사이 분산의 평균(부동으로 줄어드는 양)
        return out

    def region_window(self) -> dict:
        """지역 이주 계수(stats.jsonl 창마다 한 번 · 저장 안 함): 지난 창 끝과 지금 둘 다 살아 있는 개체 가운데 가장 가까운 지역 중심이 바뀐 수.
        창 사이에 갔다 돌아온 개체는 안 센다. 이어 읽은 첫 창은 견줄 것이 없어 0."""
        if self.cfg.bush_regions <= 0:
            return {}
        s = self.s
        a = s.alive
        ids = s.ids[a].astype(np.int64)
        reg = bl.region_of(self.cfg, s.x[a], s.y[a])
        o = np.argsort(ids, kind="mergesort")
        ids, reg = ids[o], reg[o]
        moved = 0
        if self.reg_prev is not None:
            pid, preg = self.reg_prev
            both, ia, ib = np.intersect1d(pid, ids, assume_unique=True, return_indices=True)
            moved = int((preg[ia] != reg[ib]).sum())
        self.reg_prev = (ids, reg)
        return {"w_reg_moved": moved}

    def energy_balance(self) -> dict:
        """에너지 장부 점검. residual이 0에 가까워야 한다(새는 곳 감시)."""
        na, ea, nf, ef = k.totals(self.s)
        L = self.s.ledger
        soil = float(self.s.soil.sum())    # 땅에 쌓인 거름도 세계 안의 에너지다
        animals = float(an.animal_energy(self.s))   # 동물 몸에 든 에너지도 세계 안의 에너지다
        pile_buf = float(self.s.pile_tot[k.PT_BUF])   # 흩어 돌려주는 팔에서 아직 먹이 한 알이 못 된 쌓인 몫도 세계 안의 에너지다(더미 자체는 food에 든다)
        eggs = float(self.s.energy[eg.egg_mask(self.s)].sum())   # 알에 든 에너지도 세계 안의 에너지다(알은 alive가 아니라 totals가 안 센다)
        eggs += float(self.s.energy[(self.s.hm_gest > 0) & ~self.s.alive].sum())    # 인간 재료 임신: 태아 저장고(태아 칸 energy)도 세계 안의 에너지다
        expected = (L[k.L_SPAWN] + L[k.L_INJECT] - L[k.L_BASAL] - L[k.L_BRAIN]
                    - L[k.L_MOVE] - L[k.L_BIRTH] - L[k.L_LOST])
        return {
            "agents": float(ea), "food": float(ef), "soil": soil, "animals": animals,
            "eggs": eggs,
            "expected": float(expected), "residual": float(ea + ef + soil + animals + pile_buf + eggs - expected),
            "spawn": float(L[k.L_SPAWN]), "inject": float(L[k.L_INJECT]),
            "basal": float(L[k.L_BASAL]), "brain": float(L[k.L_BRAIN]),
            "move": float(L[k.L_MOVE]), "birth": float(L[k.L_BIRTH]),
            "lost": float(L[k.L_LOST]), "discard": float(L[k.L_DISCARD]),
        }

    def check_sane(self) -> None:
        s = self.s
        a = s.alive
        for name in ("x", "y", "vx", "vy", "heading", "energy"):
            v = getattr(s, name)[a]
            if not np.isfinite(v).all():
                raise FloatingPointError(f"{name}에 NaN/Inf")
        if a.any():
            if (s.x[a] < 0).any() or (s.x[a] >= self.cfg.world_w).any() \
                    or (s.y[a] < 0).any() or (s.y[a] >= self.cfg.world_h).any():
                raise ValueError("세계 밖으로 나간 개체가 있다")
            if not np.isfinite(s.h[a]).all():
                raise FloatingPointError("뇌 상태에 NaN/Inf")
        if int(a.sum()) != int(s.counters[k.C_NALIVE]):
            raise ValueError("살아 있는 수가 안 맞는다")
        if (a & (s.egg_t > 0)).any():
            raise ValueError("알이면서 살아 있는 칸이 있다")
        if (a & (s.hm_gest > 0)).any():
            raise ValueError("태아이면서 살아 있는 칸이 있다")
