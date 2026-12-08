"""복제 마을 — 산 개체 하나의 유전체를 산 개체 전부에 복제하고, 변이와 번식을 끈 새 실행 폴더를 쓰는 도구.

체크포인트 하나를 읽어 ① 기증자 한 개체를 고르고(없으면 가장 오래 산 개체) ② 그 개체의 유전체(옛 유전자 + 뇌 2.0 유전자 줄 전부)를 산 개체 전부에
덮어쓰고 ③ 삶 동안 배운 상태를 갓 난 개체처럼 처음으로 돌리고(몸 상태 — 에너지 · 자리 · 나이 · 호르몬 — 는 그대로) ④ 변이를 끄고 번식을 끈 설정으로
새 실행 폴더(`python -m kkumteul.run resume --run <폴더> --steps N`으로 바로 이어 돌릴 수 있다)를 쓴다. 세계 코드 · 난수 용도 번호는 건드리지 않는다.

    python scripts/clonevillage.py <체크포인트.npz 또는 실행 폴더> <새 실행 폴더> --arm sig-diff|sig-same|amyg-off
                                   [--donor 개체번호] [--seed 0] [--sig-noise 0.15] [--no-refill] [--min-agents N]
                                   [--code <코드 사본 폴더>] [--dry-run]

팔 셋(무늬 서명 = 몸 쪽 감각 body_sig의 서명: 유전자 sig_g[8] · 발생 잡음 크기 sig_ng · 겉으로 드러난 서명 bsig[8]. 다른 개체가 보는 것은 bsig):
  sig-diff   유전체는 모두 같고(서명 유전자 sig_g · 잡음 크기 sig_ng도 모두 같다) 드러난 서명 bsig만 개체마다 새로 뽑는다 —
             bsig = sig_g + sig_ng × 표준 정규(±1에서 자름) · 세계가 개체를 낳을 때 쓰는 식 그대로, 난수만 --seed의 numpy 난수.
  sig-same   서명까지 모두 같다: sig_g = bsig = 기증자의 드러난 서명 · sig_ng = 0(그래야 빈 자리를 채우는 새 개체도 같은 서명으로 나온다).
  amyg-off   sig-same + 편도체(brain2_amyg) 끔.
세 팔은 서명 중심(기증자의 드러난 서명)이 같고, sig-diff만 잡음이 있다. --sig-noise를 주면 sig-diff의 sig_ng를 모두 그 값으로 맞춘다(기본: 기증자의 값).

번식 끄기: repro_min_age를 아무도 못 닿는 값으로(새 스위치 없음). 변이 끄기: mutation_enabled=False.
머릿수: 번식이 없으면 줄어들므로 세계에 이미 있는 채움 길(min_agents — 산 개체의 복제본을 넣는다, 변이가 꺼져 있으면 정확한 복제)을 시작 머릿수로
켠다(--no-refill이면 끈다). 채워진 개체는 출생 기록에는 reseed(BIRTH_RESEED)로 남고 장부에는 L_INJECT로 적힌다. 자세히는 docs/clonevillage.md.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ARMS = ("sig-diff", "sig-same", "amyg-off")
NEVER = 10 ** 9      # repro_min_age: 나이가 max_age에 닿으면 죽으므로 이 나이에는 아무도 못 닿는다

# 유전체 — random_genome · copy_genome이 채우는 것(kernels.py). 기증자의 값을 산 개체 전부에 덮어쓴다
GENOME = ("n_hidden", "sigma", "Win", "Wrec", "bh", "Wout", "bout", "color", "rw", "eta", "alpha",
          "taste_g", "soc_g", "show_g", "feed_g", "reflex", "sig_g", "sig_ng", "b2g", "orn", "pref_orn", "pref_voice", "neu")
# 삶 동안 배운 · 쌓인 신경 상태 — _reset_body가 갓 난 개체에 주는 값(이름 → 처음 값)으로 돌린다. 뇌 2.0 평생 상태 b2는 따로(아래)
RESET = {"h": 0.0, "horm": 0.0, "mod": 0.0, "exp_r": 0.0, "epost": 0.0, "epre_h": 0.0, "epre_in": 0.0, "Hin": 0.0, "Hrec": 0.0,
         "proto": 0.0, "link": 0.0, "last_proto": 0, "elig_in": 0.0, "elig_rec": 0.0, "taste_m": 0.0, "mark_t": -1, "pun_t": -1,
         "mem": 0.0, "da_avg": 0.0,
         "hm_imprint": 0.0}      # hm_imprint = 낳아 준 개체의 서명 각인(서명을 새로 정하므로 처음으로)
# 그대로 두는 것 — 몸 · 자리 · 나이 · 호르몬 · 그 스텝의 감각과 마지막 신호(저장 필드 가운데 위 둘에 안 드는 것)
KEEP = ("alive", "ids", "parent", "gen", "tag", "birth_step", "x", "y", "vx", "vy", "heading", "energy", "age", "n_off", "eaten",
        "touch", "ate", "ate_bad", "e_prev", "fatigue", "asleep", "sig", "a_held", "a_held2", "loot", "loot_t", "musc_a", "musc_f", "nm", "pain", "hurt",
        "temp_ref", "bal", "since", "see_slot", "see_c", "see_sig", "see_face", "face", "lost", "hit_in", "touch_in", "ctc_bear",
        "pain_new", "e_last", "held_last", "own", "hit_tr", "egg_t", "egg_sig", "page_m",
        "sex", "father", "father_age", "n_sire", "voice_tr", "hit_step",
        "hm_musc", "hm_wound", "hm_T", "hm_prl", "hm_sick", "hm_suck", "hm_birth", "hm_inf", "hm_win", "hm_soc", "hm_scar",
        "hm_gest", "hm_mom", "hm_link", "hm_mc", "hm_lact", "hm_lsuck", "hm_hold", "hm_by", "hm_gp", "hm_F", "hm_imm", "hm_nut",
        "hit_hold", "say_prev", "gr_hold", "gr_by")      # 인간 재료 신호 칸(몸 · 호르몬 · 환경 · 번식 · 세계 — 몸 상태라 그대로)
SIGNATURE = ("bsig",)      # 드러난 서명: 팔마다 따로 정한다


def classify_check(agent_fields) -> list:
    """저장하는 개체 필드 가운데 위 넷(GENOME · RESET · KEEP · SIGNATURE) 어디에도 안 든 것의 이름. 새 필드를 만들고 분류를 빠뜨리면 시험이 잡는다."""
    known = set(GENOME) | set(RESET) | set(KEEP) | set(SIGNATURE) | {"b2"}
    return [f[0] for f in agent_fields if f[3] and f[0] not in known]


def pick_donor(s, donor_id=None):
    """(칸 번호, 고른 까닭). 기본은 산 개체 가운데 나이가 가장 많은 개체(같으면 번호가 작은 쪽)."""
    alive = np.flatnonzero(s.alive)
    if len(alive) == 0:
        raise SystemExit("산 개체가 없다")
    if donor_id is not None:
        hit = alive[s.ids[alive] == donor_id]
        if len(hit) == 0:
            raise SystemExit(f"산 개체 중에 번호 {donor_id}가 없다")
        return int(hit[0]), f"--donor로 지정한 개체 {donor_id}"
    order = np.lexsort((s.ids[alive], -s.age[alive].astype(np.int64)))
    j = int(alive[order[0]])
    ages = s.age[alive]
    return j, (f"가장 오래 산 개체: 번호 {int(s.ids[j])} · 나이 {int(s.age[j])} "
               f"(산 개체 {len(alive)}마리의 나이 중앙값 {int(np.median(ages))} · 최대 {int(ages.max())})")


def clone_world(world, arm, donor_slot, rng, sig_noise=None) -> dict:
    """world의 산 개체 전부를 기증자의 유전체로 덮고 배운 상태를 처음으로 돌린다(제자리). 한 일을 담은 사전을 돌려준다."""
    from kkumteul import brain2 as b2m
    s, cfg = world.s, world.cfg
    if arm not in ARMS:
        raise ValueError(f"모르는 팔: {arm}")
    a = np.flatnonzero(s.alive)
    n = len(a)
    d = donor_slot
    sig_on = bool(cfg.body_enabled and cfg.body_sig)
    donor_bsig = s.bsig[d].copy()
    donor_sig_ng = float(s.sig_ng[d])
    rep = {"arm": arm, "n_cloned": n, "donor_id": int(s.ids[d]), "donor_age": int(s.age[d]), "donor_gen": int(s.gen[d]),
           "donor_n_hidden": int(s.n_hidden[d]), "donor_sig_ng": donor_sig_ng, "sig_on": sig_on}
    # ① 유전체 복제
    for name in GENOME:
        arr = getattr(s, name)
        arr[a] = arr[d]
    # ② 서명
    if sig_on:
        noise = donor_sig_ng if sig_noise is None else float(sig_noise)
        if arm == "sig-diff":
            if noise > cfg.body_sig_noise_max:
                raise SystemExit(f"--sig-noise {noise}가 body_sig_noise_max {cfg.body_sig_noise_max}보다 크다")
            s.sig_g[a] = donor_bsig                       # 중심 = 기증자의 드러난 서명(세 팔이 같다)
            s.sig_ng[a] = noise
            z = rng.standard_normal((n, s.bsig.shape[1]))
            s.bsig[a] = np.clip(s.sig_g[a].astype(np.float64) + noise * z, -1.0, 1.0).astype(np.float32)
            rep["sig_noise"] = noise
        else:
            s.sig_g[a] = donor_bsig
            s.sig_ng[a] = 0.0
            s.bsig[a] = donor_bsig
            rep["sig_noise"] = 0.0
        rep["bsig_spread"] = float(s.bsig[a].std(axis=0).mean())      # 드러난 서명의 차원별 표준편차 평균(world.summary의 body_sig_spread와 같은 셈)
    # ③ 배운 상태를 처음으로
    for name, v in RESET.items():
        getattr(s, name)[a] = v
    reset = sorted(RESET)
    if cfg.brain2_enabled:
        L = s.b2_l
        kh = int(L[b2m.K_HURT_LAST])
        for j in a:
            s.b2[j] = 0.0
            b2m.init_gate(s.b2[j], s.b2g[j], L)           # 갓 난 개체의 문 처음 값(brain2_inherit와 같다)
            s.b2[j, kh] = s.hurt[j]                       # 스텝 끝 갈고리가 옮겨 적던 독 아픔
        reset.append("b2")
    rep["reset"] = reset
    rep["kept"] = sorted(KEEP)
    return rep


def clone_config(cfg, arm, n_alive, refill=True, min_agents=None):
    """새 설정과 바뀐 것 {이름: [옛, 새]}."""
    from kkumteul.config import Config
    d = cfg.to_dict()
    new = {"mutation_enabled": False, "repro_min_age": NEVER,
           "min_agents": (n_alive if min_agents is None else int(min_agents)) if refill else 0}
    if arm == "amyg-off":
        new["brain2_amyg"] = False
    d.update(new)
    out = Config.from_dict(d)
    out.validate()
    return out, {k_: [getattr(cfg, k_), v] for k_, v in new.items() if getattr(cfg, k_) != v}


def distinct_genomes(world) -> dict:
    """산 개체끼리 유전체 필드가 다른 필드의 이름 → 다른 개체 수(모두 같으면 빈 사전). 복제가 됐는지 · 이어 돌린 뒤에도 그런지 본다."""
    s = world.s
    a = np.flatnonzero(s.alive)
    out = {}
    for name in GENOME:
        arr = getattr(s, name)[a]
        diff = (arr != arr[0]).reshape(len(a), -1).any(axis=1)
        if diff.any():
            out[name] = int(diff.sum())
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("src", help="입력 체크포인트 .npz 또는 실행 폴더(그 안의 마지막 체크포인트)")
    ap.add_argument("out", help="새 실행 폴더(이미 run.json이 있으면 멈춘다)")
    ap.add_argument("--arm", required=True, choices=ARMS)
    ap.add_argument("--donor", type=int, default=None, help="기증자 개체 번호(없으면 가장 오래 산 개체)")
    ap.add_argument("--seed", type=int, default=0, help="sig-diff의 서명을 뽑는 numpy 난수의 씨앗(세계의 난수와 무관)")
    ap.add_argument("--sig-noise", type=float, default=None, help="sig-diff의 서명 발생 잡음 크기 sig_ng를 모두 이 값으로(기본: 기증자의 값)")
    ap.add_argument("--no-refill", action="store_true", help="빈 자리를 채우지 않는다(min_agents=0) — 머릿수가 줄어든다")
    ap.add_argument("--min-agents", type=int, default=None, help="채움의 하한(기본: 시작 머릿수)")
    ap.add_argument("--code", default=None, help="체크포인트를 만든 코드 사본 폴더(안에 kkumteul/)")
    ap.add_argument("--dry-run", action="store_true", help="아무것도 쓰지 않고 무엇을 할지만 출력한다")
    a = ap.parse_args(argv)
    code = Path(a.code).resolve() if a.code else Path(__file__).resolve().parents[1]
    if not (code / "kkumteul").is_dir():
        raise SystemExit(f"kkumteul/ 이 없는 폴더다: {code}")
    sys.path.insert(0, str(code))
    from kkumteul import checkpoint as ckpt
    from kkumteul.run import Runner, acquire_lock

    p = Path(a.src)
    run_src = p
    if p.is_dir():
        cands = ckpt.list_checkpoints(p / "checkpoints" if (p / "checkpoints").is_dir() else p)
        if not cands:
            raise SystemExit(f"체크포인트가 없다: {p}")
        p = cands[-1][1]
    else:
        run_src = p.parent.parent
    out = Path(a.out)
    if (out / "run.json").exists():
        raise SystemExit(f"이미 있는 실행이다: {out}")
    old = ckpt.read_config(p)
    world, cmeta = ckpt.load(p)
    s = world.s
    n_alive0 = int(s.alive.sum())
    cfg, diff = clone_config(old, a.arm, n_alive0, refill=not a.no_refill, min_agents=a.min_agents)
    if a.arm == "amyg-off" and not old.brain2_amyg:
        print("주의: 입력 체크포인트에서 편도체가 이미 꺼져 있다")
    donor, why = pick_donor(s, a.donor)
    print(f"입력: {p.name} (step {int(cmeta['step'])} · 산 개체 {n_alive0}마리)")
    print(f"기증자: {why}")
    print(f"설정 바뀜: {json.dumps(diff, ensure_ascii=False)}")
    if a.dry_run:
        print("--dry-run: 여기서 멈춘다(쓴 것 없음)")
        return 0
    world.set_config(cfg)
    rep = clone_world(world, a.arm, donor, np.random.default_rng(a.seed), a.sig_noise)
    bad = distinct_genomes(world)
    al = world.s.alive
    bsig_same = bool((world.s.bsig[al] == world.s.bsig[al][0]).all())
    rep.update(donor_why=why, genomes_distinct=bad, bsig_all_same=bsig_same, seed=a.seed)
    print(f"복제: {rep['n_cloned']}마리 · 유전체가 서로 다른 필드: {bad or '없음'}")
    if rep["sig_on"]:
        print(f"서명: 드러난 서명 차원별 표준편차 평균 {rep['bsig_spread']:.4f} · sig_ng {rep['sig_noise']:.4f} · 모두 같은가 {bsig_same}")
    else:
        print("서명: body_sig가 꺼져 있어 서명 손질 없음")
    print(f"처음으로 돌린 것: {', '.join(rep['reset'])}")
    print("그대로 둔 것(몸 · 자리 · 나이 · 호르몬 · 그 스텝의 감각): " + ", ".join(rep["kept"]))
    if bad:
        raise SystemExit("복제가 안 됐다(유전체가 같지 않다) — 쓰지 않는다")
    edits = [f"clonevillage arm={a.arm} donor={rep['donor_id']} n={rep['n_cloned']}",
             "genome: 산 개체 전부 = 기증자(" + ", ".join(GENOME) + ")",
             "reset: " + ", ".join(rep["reset"])]
    lock = acquire_lock(out)
    meta = {
        "created": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "kind": "clone",
        "parent_run": str(run_src.resolve()),
        "parent_run_rel": os.path.relpath(run_src.resolve(), out.resolve()),
        "parent_checkpoint": p.name,
        "parent_npz_sha256": cmeta["npz_sha256"],
        "parent_step": cmeta["step"],
        "config_diff": diff,
        "genome_edits": edits,
        "rng": "same_stream",
        "clonevillage": {k_: v for k_, v in rep.items() if k_ not in ("kept",)},
    }
    r = Runner._create(out, world, meta, lock, None)
    path = r.checkpoint()
    r.close()
    print(f"썼다: {out} ({path.name}) — 이어 돌리기: python -m kkumteul.run resume --run {out} --steps N")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
