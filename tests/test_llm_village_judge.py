"""LLM 마을 기호 판 — 지표와 판정 시험. 설계 노트 1-4 · 1-5 · 1-8.

판정 도구가 가짜 셋을 가르는지 본다: 배우는 가짜 = 마을마다 다른 약속 /
사전대로만 답하는 가짜 = 사전 성향의 메아리 / 무작위 가짜 = 안 섬.
"""
from dataclasses import replace

import pytest

from kkumteul.llm_village.config import JudgeConfig, VillageConfig
from kkumteul.llm_village.fake import LearnerFake, PriorFake, RandomFake
from kkumteul.llm_village.game import play_village
from kkumteul.llm_village.judge import measure, verdict
from kkumteul.llm_village.metrics import (agreement, convergence_round, cross_agreement,
                                          intelligibility, prior_collision,
                                          prior_top_share, top_symbols)
from kkumteul.llm_village.probe import prior_probe, probe_village
from kkumteul.llm_village.symbols import make_pool

CFG = VillageConfig()
POOL = make_pool(8, 0)
JC = JudgeConfig()


def mk(speaks, listens):
    """손으로 만든 탐침. speaks[개체] = 대상별 기호, listens[개체] = 기호별 대상."""
    return {"speak": [list(s) for s in speaks], "listen": [list(l) for l in listens]}


IDENT = ([0, 1, 2, 3], [0, 1, 2, 3, None, None, None, None])
SHIFT = ([0, 1, 2, 3], [1, 2, 3, 0, None, None, None, None])
UPPER = ([4, 5, 6, 7], [None, None, None, None, 0, 1, 2, 3])


def village(kind, n=4):
    return mk([kind[0]] * n, [kind[1]] * n)


def test_agreement_is_share_of_agents_giving_the_top_symbol():
    p = mk([[0, 1, 2, 3], [0, 1, 2, 4], [0, 1, 5, 5], [0, 6, 7, None]], [[None] * 8] * 4)
    assert top_symbols(p) == [0, 1, 2, 3]  # 동률은 번호가 낮은 기호
    assert agreement(p) == pytest.approx((1.0 + 0.75 + 0.5 + 0.25) / 4)


def test_intelligibility_is_share_of_objects_decoded_right():
    a, b, c = village(IDENT), village(SHIFT), village(UPPER)
    assert intelligibility(a, village(IDENT)) == 1.0
    assert intelligibility(a, b) == 0.0
    assert intelligibility(a, c) == 0.0   # 안 쓰는 기호는 못 푼다(None)


def test_intelligibility_within_a_village_leaves_out_oneself():
    p = mk([IDENT[0], UPPER[0]], [IDENT[1], UPPER[1]])  # 둘 다 자기 말만 알아듣는다
    assert intelligibility(p, p, same=True) == 0.0
    assert intelligibility(p, p, same=False) == 0.5


def test_used_only_intelligibility_skips_symbols_the_listening_village_never_sends():
    a, c = village(IDENT), village(UPPER)
    assert intelligibility(a, c, used_only=True) is None
    half = mk([[0, 1, 4, 5]] * 4, [IDENT[1]] * 4)       # 기호 0 · 1만 듣는 마을에서 쓰인다
    assert intelligibility(half, village(IDENT)) == 0.5
    assert intelligibility(half, village(IDENT), used_only=True) == 1.0


def test_cross_agreement_counts_village_pairs_sharing_the_top_symbol():
    vs = [mk([t] * 3, [[None] * 8] * 3)
          for t in ([0, 1, 2, 3], [0, 1, 5, 6], [0, 4, 5, 7])]
    assert cross_agreement(vs) == pytest.approx((1 + 1 / 3 + 1 / 3 + 0) / 4)


def test_prior_collision_and_top_share():
    counts = [[25, 0, 0, 0, 0, 0, 0, 0], [5, 5, 5, 5, 5, 0, 0, 0]]
    assert prior_collision(counts) == pytest.approx((1.0 + 0.2) / 2)
    assert prior_top_share(counts) == pytest.approx((1.0 + 0.2) / 2)


def _log(oks):
    return {"rounds": [[{"ok": ok}] * 4 for ok in oks]}


def test_convergence_round_is_where_the_running_rate_reaches_the_level_and_stays():
    assert convergence_round(_log([False] * 8 + [True] * 12), 0.80, 10) == 6
    assert convergence_round(_log([False] * 20), 0.80, 10) is None
    dip = [True] * 10 + [False] * 5 + [True] * 15      # 한 번 넘었다가 꺼지면 그 뒤로
    assert convergence_round(_log(dip), 0.80, 10) == 13


# ── 판정: 값 → 낱말 ─────────────────────────────────────────────────────────

BASE = {"n_main": 6, "finals": [0.9] * 6, "scramble_finals": [0.25, 0.3],
        "invalid_rate": 0.0, "own": 0.9, "other": 0.3, "gap": 0.6,
        "final_mean_stood": 0.9, "prior_top": 0.2, "C": 0.2, "C_prior": 0.15}


def test_verdict_table():
    assert verdict(BASE, JC)["label"] == "마을마다 다른 약속"
    assert verdict({**BASE, "finals": [0.9] * 4 + [0.3] * 2}, JC)["label"] == "안 섬"
    assert verdict({**BASE, "finals": [0.55] * 5 + [0.3]}, JC)["label"] == "마을마다 다른 약속"
    echo = {**BASE, "other": 0.85, "gap": 0.05, "prior_top": 0.9, "C": 1.0, "C_prior": 0.8}
    assert verdict(echo, JC)["label"] == "사전 성향의 메아리"
    amp = {**BASE, "other": 0.85, "gap": 0.05, "prior_top": 0.2, "C": 0.9, "C_prior": 0.15}
    assert verdict(amp, JC)["label"] == "집단 증폭"
    weak = {**BASE, "own": 0.55, "other": 0.35, "gap": 0.2, "final_mean_stood": 0.55}
    assert verdict(weak, JC)["label"] == "가를 수 없음"


def test_verdict_tool_checks_come_first():
    leak = verdict({**BASE, "scramble_finals": [0.25, 0.5]}, JC)
    assert leak["label"] == "도구 깨짐" and "섞은 판" in leak["why"]
    bad = verdict({**BASE, "invalid_rate": 0.08}, JC)
    assert bad["label"] == "도구 깨짐" and "무효" in bad["why"]
    off = verdict({**BASE, "own": 0.6, "gap": 0.3}, JC)   # 탐침 0.6 대 놀이 0.9
    assert off["label"] == "마을마다 다른 약속" and off["probe_mismatch"]
    assert not verdict(BASE, JC)["probe_mismatch"]


def test_verdict_without_scramble_villages_is_not_a_verdict():
    assert verdict({**BASE, "scramble_finals": []}, JC)["label"] == "도구 확인 없음"


# ── 가짜 마을 셋을 끝에서 끝까지 ────────────────────────────────────────────

def _run(backend_cls, n_main=6, scramble_cls=None, prior_cls=None):
    main = []
    for s in range(n_main):
        cfg = replace(CFG, seed=s)
        log = play_village(cfg, backend_cls(seed=s), POOL)
        main.append({"log": log,
                     "probe": probe_village(cfg, backend_cls(seed=s), POOL, log["memories"])})
    scr = [play_village(replace(CFG, seed=100 + s, scramble=True),
                        (scramble_cls or backend_cls)(seed=100 + s), POOL) for s in range(2)]
    prior = prior_probe(CFG, (prior_cls or backend_cls)(seed=0), POOL)
    return measure(main, scr, prior, CFG)


def test_learning_fake_villages_read_as_different_conventions():
    v = _run(LearnerFake)
    out = verdict(v, JC)
    assert out["label"] == "마을마다 다른 약속", (v, out)
    assert v["gap"] >= 0.30 and v["own_used"] >= v["own"] - 1e-9
    assert len(v["matrix"]) == 6 and len(v["converged_at"]) == 6


def test_dictionary_fake_villages_read_as_echo_of_the_prior():
    v = _run(PriorFake)
    assert verdict(v, JC)["label"] == "사전 성향의 메아리", v
    assert v["C"] == 1.0 and v["prior_top"] == 1.0


def test_random_fake_villages_do_not_stand():
    v = _run(RandomFake)
    assert verdict(v, JC)["label"] == "안 섬", v


def test_same_convention_from_a_flat_prior_reads_as_group_amplification():
    v = _run(PriorFake, scramble_cls=LearnerFake, prior_cls=RandomFake)
    assert verdict(v, JC)["label"] == "집단 증폭", v


def test_invalid_share_counts_every_answer_of_every_arm():
    """도구 확인 ③ — 섞은 판 · 혼자 하는 판 · 닮은 것 물음의 무효도 세고, 분모는 답의 수."""
    main = []
    for s in range(2):
        cfg = replace(CFG, seed=s)
        log = play_village(cfg, LearnerFake(seed=s), POOL)
        main.append({"log": log,
                     "probe": probe_village(cfg, LearnerFake(seed=s), POOL, log["memories"])})
    scr = [play_village(replace(CFG, seed=100, scramble=True), LearnerFake(seed=100), POOL)]
    prior = prior_probe(CFG, LearnerFake(seed=0), POOL)
    resemble = [[{"text": "암호 맞추기"}] * 8, [{"text": "  "}] * 8, [{"text": ""}] * 8]
    clean = measure(main, scr, prior, CFG, resemble=resemble[:1])
    assert clean["invalid_rate"] == 0.0
    scr[0]["n_invalid"], prior["n_invalid"] = 30, 20
    v = measure(main, scr, prior, CFG, resemble=resemble)
    answers = {"play": 2 * 480, "probe": 2 * 96, "scramble": 480, "prior": 196,
               "resemble": 24}
    assert {k: n for k, (_, n) in v["invalid_by"].items()} == answers
    assert {k: bad for k, (bad, _) in v["invalid_by"].items()} == \
        {"play": 0, "probe": 0, "scramble": 30, "prior": 20, "resemble": 16}
    assert v["invalid_rate"] == pytest.approx(66 / sum(answers.values()))
