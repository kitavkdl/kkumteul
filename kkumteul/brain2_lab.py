"""뇌 2.0 시험 틀 `Lab`: 세계 없이 뇌만 떼어 돌린다. 각본(감각 줄을 정해진 대로 넣고 수치를 읽는다)과 닫힌 고리 작은 방
(낸 명령에 따라 다음 감각 · 보상이 바뀌는 함수 몇 줄)이 같은 틀을 쓴다.

세계 갈고리와 같은 함수(`agent_pre` · `agent_post`)를 개체마다 부른다. 겉질은 기본이 "대역"이다 — 씨앗으로 뽑은 고정 가중치의
tanh 한 층(h = tanh(Win · obs), u = tanh(Wout · h)). `Lab(cortex=True)`면 진짜 겉질 커널을 세계와 같은 차례로 부른다(조각 14):
겉질 보강 스위치(`brain2_ctx_*`)가 하나라도 켜져 있으면 `brain2_ctx.ctx_par`, 아니면 옛 커널 `stages._think_plastic_par`(순환 신경망 + 옛 평생 배움).
"""
import numpy as np

from . import brain2 as b2
from . import brain2_ctx as b2ctx
from . import stages as st
from .config import ACT_SLEEP, Config


class Lab:
    """뇌 2.0 개체 n마리를 세계 없이 돌리는 틀.

    속성(배열): b (n, NB) 평생 상태 · g (n, NG) 유전자 · obs (n, n_in) 스텝 뒤에는 시상을 지난 값 · h (n, H) 대역 겉질의 은닉 ·
    u (n, n_out) 대역 겉질의 운동 제안 · act (n, n_out) 문을 지난 명령 · body (n, N_BI) 몸 신호(BI_* 칸) ·
    sens (n, 14S + 4) 몸 쪽 감각 묶음(조각 8 — 편도체가 읽는다. 채우는 도우미: `see` · `hit` · `touch` · `clear_sens`).
    `u_fixed`를 주면 겉질의 제안을 이 값으로 덮는다. `cost_total`은 지금까지의 뇌 값 합이다.
    """

    def __init__(self, n: int = 1, seed: int = 0, fresh: bool = True, n_hidden: int | None = None, cortex: bool = False, **cfg_overrides):
        base = Config().with_overrides(["preset=stage4", "preset=brain2"])
        self.cfg = Config.from_dict({**base.to_dict(), "seed": seed, **cfg_overrides})
        cfg = self.cfg
        self.n = n
        self.L, nb, ng = b2.brain_layout(cfg)
        self.P = b2.pack_brain_params(cfg)
        self.groups = b2.sense_groups(cfg)
        self.out_map = b2.out_map_of(cfg)
        self.b = np.zeros((n, nb), dtype=np.float32)
        self.g = np.tile(b2.gene_defaults(cfg, fresh), (n, 1)).astype(np.float32)
        if fresh:                                    # 작업 기억 읽기 가중치는 개체마다 뽑는다(넘어온 개체는 0 — 옛 뇌에 없던 것)
            for i in range(n):
                b2.draw_wm_w(self.g[i], self.L, int(cfg.seed), i, float(cfg.brain2_wm_sigma))
                b2.draw_ctx_m(self.g[i], self.L, int(cfg.seed), i, float(cfg.brain2_ctx_wm_sigma))
        elif cfg.brain2_ctx_mig > 0.0:               # 넘어온 개체: 기본 0 — brain2_ctx_mig만큼만(init_agent와 같다)
            for i in range(n):
                b2.draw_ctx_m(self.g[i], self.L, int(cfg.seed), i, float(cfg.brain2_ctx_wm_sigma) * float(cfg.brain2_ctx_mig))
        n_in, n_out, hmax = cfg.n_in, cfg.n_out, cfg.h_max
        self.n_hidden = np.full(n, hmax if n_hidden is None else int(n_hidden), dtype=np.int32)
        self.obs = np.zeros((n, n_in), dtype=np.float32)
        self.h = np.zeros((n, hmax), dtype=np.float32)
        self.u = np.zeros((n, n_out), dtype=np.float32)
        self.act = np.zeros((n, n_out), dtype=np.float32)
        self.body = np.zeros((n, b2.N_BI), dtype=np.float64)
        self.body[:, b2.BI_ENERGY] = 1.0            # 기본은 설정점의 에너지(배부른 개체)
        self.nsec = int(cfg.vision_sectors)
        self.sens = np.zeros((n, b2.SENS_PER * self.nsec + 4), dtype=np.float32)    # 몸 쪽 감각 묶음(기본은 아무도 안 보임 · 안 맞음)
        self.ex = np.array(b2.expand_table(cfg))     # 펼침 층 · 맥락 층의 연결 표(세계의 b2_ex와 같은 표)
        self.u_fixed = None
        self.cost_total = 0.0
        self.step_no = 0
        self._obs_in = np.zeros((n, n_in), dtype=np.float32)       # 들어온 감각(시상이 obs를 덮어도 남는다)
        # 대역 겉질: 개체마다 고정 가중치(씨앗으로 뽑는다)
        gen = np.random.default_rng(1_000_003 * int(seed) + 17)
        self._win = (cfg.init_w_in * gen.standard_normal((n, n_in, hmax))).astype(np.float32)
        self._wout = (cfg.init_w_out * gen.standard_normal((n, n_out, hmax))).astype(np.float32)
        if "go" in b2.block_table(cfg):             # 문 상태(G · N · 시상밑핵)는 출생 때 유전자 처음 값으로 채운다(시험이 배치를 갈아 끼운 틀이면 건너뛴다)
            for i in range(n):
                b2.init_gate(self.b[i], self.g[i], self.L)
        self._hmask = (np.arange(hmax)[None, :] < self.n_hidden[:, None]).astype(np.float32)   # 안 쓰는 은닉 칸은 0
        # 진짜 겉질(cortex=True): 세계의 배열과 같은 이름 · 모양. 유전 가중치는 씨앗으로 뽑고(입력 · 출력은 대역과 같은 값), 평생 몫 · 흔적은 0에서 시작한다
        self.cortex = bool(cortex)
        if self.cortex:
            self.Win, self.Wout = self._win, self._wout
            self.Wrec = (cfg.init_w_rec * gen.standard_normal((n, hmax, hmax))).astype(np.float32)
            self.alpha = (cfg.alpha_init * gen.standard_normal((n, hmax))).astype(np.float32)      # 옛 평생 배움의 뉴런별 가소성 유전자(세 겹은 안 읽는다)
            self.eta = np.full(n, cfg.eta_init, dtype=np.float32)
            self.bh = np.zeros((n, hmax), dtype=np.float32)
            self.bout = np.zeros((n, n_out), dtype=np.float32)
            self.Hin = np.zeros((n, n_in, hmax), dtype=np.float32)
            self.Hrec = np.zeros((n, hmax, hmax), dtype=np.float32)
            self.epre_in = np.zeros((n, n_in), dtype=np.float32)
            self.epre_h = np.zeros((n, hmax), dtype=np.float32)
            self.epost = np.zeros((n, hmax), dtype=np.float32)
            self.hnew = np.zeros((n, hmax), dtype=np.float32)
            self.mod = np.zeros(n, dtype=np.float32)          # 학습 조절 신호(조절물질 핵이 켜져 있으면 스텝마다 앞 스텝의 도파민 터짐으로 덮는다 — brain2_pre와 같다)
            self.fatigue = np.zeros(n, dtype=np.float32)
            self.asleep = np.zeros(n, dtype=np.float32)       # 옛 잠 표지(세계에서는 after_think가 적는다 — 여기서는 스텝 끝에 뇌 2.0 잠 스위치의 값을 옮긴다)
            self.age = np.zeros(n, dtype=np.int32)            # 나이(스텝 — 스텝마다 1씩 는다)
            self.syn_off = np.zeros(n, dtype=np.float64)
            self._alive = np.ones(n, dtype=np.bool_)
            self._ids = np.arange(n, dtype=np.int64)
            self._fs, self._isp = st.pack_stage_params(cfg)
            self._elig = np.zeros((n, 1, 1), dtype=np.float32)

    # ---- 읽기 ----
    def block(self, name: str) -> np.ndarray:
        """상태 블록의 보기(view) (n, 길이)."""
        start, n = b2.block_table(self.cfg)[name]
        return self.b[:, start:start + n]

    def gene(self, name: str) -> np.ndarray:
        """유전자 블록의 보기 (n, 길이)."""
        start, n = b2.block_table(self.cfg, genes=True)[name]
        return self.g[:, start:start + n]

    def lesion(self, part: str) -> None:
        """부위 스위치("stem" · "nm" · "thal" · "critic" · "gate" · "stn" · "clock" · "wm" · "sleep")를 끈다."""
        if part not in b2.SWITCHES:
            raise ValueError(f"모르는 부위: {part} (있는 것: {b2.SWITCHES})")
        self.L[b2.L_SW0 + b2.SWITCHES.index(part)] = 0

    # ---- 몸 쪽 감각 묶음 채우기(각본용) ----
    def clear_sens(self, i: int | None = None) -> None:
        """몸 쪽 감각 묶음을 비운다(아무도 안 보이고 맞지도 닿지도 않음). i를 주면 그 개체만."""
        if i is None:
            self.sens[...] = 0.0
        else:
            self.sens[i] = 0.0

    def see(self, i: int, sector: int, closeness: float, sig, face_pain: float = 0.0) -> None:
        """개체 i의 방위 칸 sector에 서명 sig(8차원) · 가까움 closeness의 개체를 보인다(표정의 통증 색 face_pain). 칸마다 하나."""
        S = self.nsec
        self.sens[i, sector] = closeness
        self.sens[i, S + sector * b2.N_SIG:S + (sector + 1) * b2.N_SIG] = np.asarray(sig, dtype=np.float32)
        self.sens[i, 9 * S + sector * 3] = face_pain

    def unsee(self, i: int, sector: int) -> None:
        """개체 i의 방위 칸 sector를 비운다."""
        S = self.nsec
        self.sens[i, sector] = 0.0
        self.sens[i, S + sector * b2.N_SIG:S + (sector + 1) * b2.N_SIG] = 0.0
        self.sens[i, 9 * S + sector * 3:9 * S + sector * 3 + 3] = 0.0

    def hit(self, i: int, sector: int, amount: float) -> None:
        """개체 i가 방위 칸 sector(시야 밖이면 sector = 시야 칸 수)에서 맞는다: 맞은 몫(pain_new[0]) = amount · hit_in(방위) = amount. 닿음도 같은 방위에 적는다(맞으면 닿는다)."""
        S = self.nsec
        self.sens[i, 12 * S + sector] = amount
        self.sens[i, 13 * S + 1 + sector] = 1.0
        self.sens[i, 14 * S + 2] = amount

    def touch(self, i: int, sector: int) -> None:
        """개체 i가 방위 칸 sector에서 맞지 않은 닿음을 받는다."""
        self.sens[i, 13 * self.nsec + 1 + sector] = 1.0

    # ---- 한 스텝 ----
    def step(self, obs: np.ndarray | None = None, body: np.ndarray | None = None, rew: np.ndarray | None = None) -> np.ndarray:
        """agent_pre → 대역 겉질 → agent_post. 돌려주는 값 = 문을 지난 act (n, n_out). 스텝 번호는 안에서 센다.
        obs · body를 안 주면 지난번에 준 값을 다시 쓴다(obs는 매 스텝 들어온 값으로 되돌린 뒤 시상이 덮는다).
        rew (n,)를 주면 이번 스텝의 타고난 보상 r(K_REW의 R_TOT)을 이 값으로 덮는다 — 몸 신호로 보상을 만드는 길 대신 보상을 손으로 정하는 닫힌 고리 시험용
        (비평가 · 도파민 터짐 · 문 배움은 그 뒤로 세계와 같은 길이다)."""
        if obs is not None:
            self._obs_in[...] = obs
        if body is not None:
            self.body[...] = body
        self.obs[...] = self._obs_in
        t = self.step_no
        for i in range(self.n):
            b2.agent_pre_s(self.b[i], self.g[i], self.L, self.P, self.obs[i], self.body[i], self.groups, i, t, self.sens[i], self.ex)
        if rew is not None:
            self.block("rew")[:, b2.R_TOT] = np.asarray(rew, dtype=np.float64).reshape(self.n)
        if self.cortex:
            # 진짜 겉질(세계의 world.step과 같은 차례): mod = 앞 스텝의 도파민 터짐 → 겉질 보강 커널 또는 옛 커널
            fs = self._fs
            if self.L[b2.L_SW_NM] != 0:
                self.mod[:] = self.b[:, self.L[b2.K_NM_BURST] + b2.NM_DA]
            if b2.ctx_active(self.L):
                b2ctx.ctx_par(self._alive, self.n_hidden, self.obs, self.h, self.hnew, self.u, self.Win, self.Wrec, self.bh, self.Wout,
                              self.bout, self.alpha, self.eta, self.mod, self.fatigue, self.asleep, self.Hin, self.Hrec, self.epre_in,
                              self.epre_h, self.epost, self.age, self.syn_off, self.b, self.g, self.L, self.P, float(fs[st.F_TRACE]),
                              float(1.0 - fs[st.F_HEBB_DECAY]), float(fs[st.F_SLEEP_FORGET]), float(fs[st.F_SLEEP_KEEP]))
            else:
                st._think_plastic_par(fs, int(self.cfg.seed), t, int(self.cfg.h_max), self._alive, self._ids, self.n_hidden, self.obs, self.h,
                                      self.hnew, self.u, self.Win, self.Wrec, self.bh, self.Wout, self.bout, self.alpha, self.eta, self.mod,
                                      self.fatigue, self.asleep, self.Hin, self.Hrec, self.epre_in, self.epre_h, self.epost, self._elig,
                                      self._elig)
        else:
            # 대역 겉질
            self.h[...] = np.tanh(np.einsum("ni,nih->nh", self.obs, self._win)) * self._hmask
            self.u[...] = np.tanh(np.einsum("nh,noh->no", self.h, self._wout))
        if ACT_SLEEP < self.u.shape[1]:
            self.u[:, ACT_SLEEP] = 0.0           # 대역 겉질은 잠 출력을 안 낸다(잠의 기울임은 u_fixed로 시험한다 — 안 그러면 잠 시험이 겉질 잡음에 흔들린다)
        self.act[...] = self.u if self.u_fixed is None else np.asarray(self.u_fixed, dtype=np.float32)
        for i in range(self.n):
            self.cost_total += float(b2.agent_post(self.b[i], self.g[i], self.L, self.P, self.h[i], int(self.n_hidden[i]),
                                                   self.act[i], self.out_map, self.body[i], i, t))
        if self.cortex:
            self.age += 1
            if self.L[b2.L_SW_SLEEP] != 0:
                self.asleep[:] = self.b[:, self.L[b2.K_SLEEP] + b2.SL_ASLEEP]
        self.step_no += 1
        return self.act.copy()
