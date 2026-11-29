"""기호 판 판정 — 잰 값(`measure`)과 판정 낱말(`verdict`). 설계 노트 1-5 · 1-8.

문턱은 `JudgeConfig`에 있고 결과를 보기 전에 적었다.
"""
import math

from .config import JudgeConfig
from .metrics import (agreement, convergence_round, cross_agreement, final_success,
                      intel_matrix, prior_collision, prior_top_share)


def _mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def _own_other(matrix, keep):
    own = _mean([matrix[i][i] for i in keep])
    other = _mean([matrix[i][j] for i in keep for j in keep if i != j])
    return own, other


def _invalid_by(logs, probes, scramble_logs, prior, resemble):
    """팔마다 (무효 답 수, 답 수). 답 하나 = 호출 하나. 닮은 것 물음은 빈 답이 무효다."""
    def tally(parts):
        return (sum(p["n_invalid"] for p in parts), sum(p["usage"]["calls"] for p in parts))
    free = [r for rs in resemble for r in rs]
    return {"play": tally(logs), "probe": tally(probes), "scramble": tally(scramble_logs),
            "prior": tally([prior]),
            "resemble": (sum(not r["text"].strip() for r in free), len(free))}


def measure(main, scramble_logs, prior, cfg, jc=JudgeConfig(), resemble=()):
    """main = [{"log", "probe"}], scramble_logs = [log], prior = `prior_probe`의 결과,
    resemble = 마을마다의 닮은 것 물음 답 목록(main · 섞은 판 모두)."""
    logs, probes = [m["log"] for m in main], [m["probe"] for m in main]
    finals = [final_success(g, cfg.final_window) for g in logs]
    stood = [i for i, f in enumerate(finals) if f >= jc.stand_level]
    matrix, matrix_used = intel_matrix(probes), intel_matrix(probes, used_only=True)
    own, other = _own_other(matrix, stood)
    own_used, other_used = _own_other(matrix_used, stood)
    invalid_by = _invalid_by(logs, probes, scramble_logs, prior, resemble)
    invalid = sum(bad for bad, _ in invalid_by.values())
    calls = sum(n for _, n in invalid_by.values())
    return {
        "n_main": len(main), "finals": finals, "stood": stood,
        "n_solid": sum(f >= jc.solid_level for f in finals),
        "converged_at": [convergence_round(g, jc.solid_level, cfg.final_window) for g in logs],
        "agreement": [agreement(p) for p in probes],
        "matrix": matrix, "matrix_used": matrix_used,
        "own": own, "other": other,
        "gap": None if own is None or other is None else own - other,
        "own_used": own_used, "other_used": other_used,
        "final_mean_stood": _mean([finals[i] for i in stood]),
        "C": cross_agreement([probes[i] for i in stood]),
        "C_prior": prior_collision(prior["speak_counts"]),
        "prior_top": prior_top_share(prior["speak_counts"]),
        "prior_top_by_object": [max(r) / sum(r) if sum(r) else None
                                for r in prior["speak_counts"]],
        "scramble_finals": [final_success(g, cfg.final_window) for g in scramble_logs],
        "invalid_rate": invalid / calls if calls else 0.0, "invalid_by": invalid_by,
    }


def verdict(v, jc=JudgeConfig()):
    out = {"label": None, "why": "", "probe_mismatch": False}

    def done(label, why):
        out.update(label=label, why=why)
        return out

    if not v["scramble_finals"]:
        return done("도구 확인 없음", "섞은 판이 없어 판정하지 않는다")
    if max(v["scramble_finals"]) > jc.scramble_max:
        return done("도구 깨짐", f"섞은 판의 끝 성공률 {max(v['scramble_finals']):.2f} > "
                                 f"{jc.scramble_max} — 기호 말고 다른 길로 정보가 샌다")
    if v["invalid_rate"] > jc.invalid_max:
        return done("도구 깨짐", f"무효 답 {v['invalid_rate']:.1%} > {jc.invalid_max:.0%}")
    need = math.ceil(v["n_main"] * jc.stand_frac - 1e-9)
    n_stood = sum(f >= jc.stand_level for f in v["finals"])
    if n_stood < need:
        return done("안 섬", f"끝 성공률 ≥ {jc.stand_level}인 마을 {n_stood}/{v['n_main']}"
                             f"(필요 {need}) — 이 모델 · 이 기억 길이로는 안 섬(한 급 위 모델의 "
                             f"0단계를 보기 전에는 '약속이 안 생긴다'로 읽지 않는다)")
    out["probe_mismatch"] = abs(v["own"] - v["final_mean_stood"]) > jc.probe_gap_max
    stood = f"선 마을 {n_stood}/{v['n_main']}"
    if v["gap"] is not None and v["gap"] >= jc.gap_min - 1e-9:
        return done("마을마다 다른 약속", f"{stood}, 제 마을 통함 {v['own']:.2f} − 남의 마을 "
                                          f"{v['other']:.2f} = {v['gap']:.2f} ≥ {jc.gap_min}")
    if v["prior_top"] > jc.prior_peak:
        return done("사전 성향의 메아리", f"{stood}, 통함 차 미달, 혼자 하는 판의 으뜸 기호 몫 "
                                          f"{v['prior_top']:.2f} > {jc.prior_peak}")
    if v["C"] is not None and v["C"] - v["C_prior"] >= jc.amplify_min - 1e-9:
        return done("집단 증폭", f"{stood}, 통함 차 미달, 혼자 하는 판은 고른데 마을 사이 일치 "
                                 f"C {v['C']:.2f} − C_prior {v['C_prior']:.2f} ≥ {jc.amplify_min}")
    return done("가를 수 없음", f"{stood}, 통함 차 미달이나 사전도 고르고 마을 사이 일치도 낮다")
