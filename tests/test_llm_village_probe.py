"""LLM 마을 기호 판 — 탐침 시험(가짜 백엔드). 설계 노트 1-3."""
import copy
from dataclasses import replace

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import VillageConfig
from kkumteul.llm_village.fake import LearnerFake, PriorFake, RandomFake
from kkumteul.llm_village.game import play_village
from kkumteul.llm_village.probe import (academic_hits, ask_resemble, prior_probe,
                                        probe_village)
from kkumteul.llm_village.prompts import BANNED_WORDS
from kkumteul.llm_village.symbols import make_pool

CFG = VillageConfig()
POOL = make_pool(8, 0)


class Recorder:
    """안쪽 백엔드에 넘기면서 요청을 적어 둔다."""

    def __init__(self, inner):
        self.inner, self.seen = inner, []

    def ask(self, req):
        self.seen.append(req)
        return self.inner.ask(req)


def _village(seed=0):
    return play_village(replace(CFG, seed=seed), LearnerFake(seed=seed), POOL)


def test_probe_asks_each_agent_every_object_and_symbol_once():
    log = _village()
    rec = Recorder(LearnerFake(seed=0))
    p = probe_village(CFG, rec, POOL, log["memories"])
    n, K, W = CFG.n_agents, CFG.n_objects, CFG.n_symbols
    assert len(p["speak"]) == n and all(len(row) == K for row in p["speak"])
    assert len(p["listen"]) == n and all(len(row) == W for row in p["listen"])
    assert len(rec.seen) == n * (K + W) == p["usage"]["calls"]
    asked = sorted((r.info["agent"], r.kind, r.info.get("object", r.info.get("symbol")))
                   for r in rec.seen)
    want = sorted([(a, "speak", o) for a in range(n) for o in range(K)]
                  + [(a, "listen", s) for a in range(n) for s in range(W)])
    assert asked == want


def test_probe_leaves_memories_untouched():
    log = _village()
    before = copy.deepcopy(log["memories"])
    probe_village(CFG, LearnerFake(seed=0), POOL, log["memories"])
    assert log["memories"] == before


def test_probe_questions_carry_the_frozen_memory_and_distinct_nonces():
    log = _village()
    rec = Recorder(LearnerFake(seed=0))
    probe_village(CFG, rec, POOL, log["memories"])
    assert all(r.info["memory"] == log["memories"][r.info["agent"]] for r in rec.seen)
    keys = [(r.info["agent"], r.info["nonce"]) for r in rec.seen]
    assert len(set(keys)) == len(keys)


def test_probe_same_record_with_parallel_calls():
    log = _village()
    a = probe_village(CFG, LearnerFake(seed=0), POOL, log["memories"], workers=1)
    b = probe_village(CFG, LearnerFake(seed=0), POOL, log["memories"], workers=4)
    assert (a["speak"], a["listen"]) == (b["speak"], b["listen"])


class HumanTalker:
    def ask(self, req):
        return Reply(text="이건 동그라미야")


def test_probe_answer_outside_the_list_is_none_and_counted():
    log = _village()
    p = probe_village(CFG, HumanTalker(), POOL, log["memories"])
    assert all(v is None for row in p["speak"] + p["listen"] for v in row)
    assert p["n_invalid"] == CFG.n_agents * (CFG.n_objects + CFG.n_symbols)


def test_probe_shuffles_option_order_between_questions():
    log = _village()
    rec = Recorder(LearnerFake(seed=0))
    probe_village(CFG, rec, POOL, log["memories"])
    orders = {tuple(r.options) for r in rec.seen if r.kind == "speak"}
    assert len(orders) > 1


def test_prior_probe_asks_with_empty_memory_and_counts_answers():
    rec = Recorder(RandomFake(seed=1))
    pr = prior_probe(CFG, rec, POOL, n_speak=25, n_listen=12)
    K, W = CFG.n_objects, CFG.n_symbols
    assert len(rec.seen) == K * 25 + W * 12 == pr["usage"]["calls"]
    assert all(r.info["memory"] == [] for r in rec.seen)
    assert len({r.info["nonce"] for r in rec.seen}) == len(rec.seen)
    assert len(pr["speak_counts"]) == K and all(sum(row) == 25 for row in pr["speak_counts"])
    assert len(pr["listen_counts"]) == W and all(sum(row) == 12 for row in pr["listen_counts"])
    assert all(len(row) == W for row in pr["speak_counts"])
    assert all(len(row) == K for row in pr["listen_counts"])


def test_prior_fake_answers_by_fixed_dictionary_ignoring_memory():
    """사전대로만 답하는 가짜: 대상 i ↔ 기호 i. 혼자 하는 판이 뾰족해야 한다."""
    pr = prior_probe(CFG, PriorFake(seed=0), POOL, n_speak=25, n_listen=12)
    K = CFG.n_objects
    assert all(pr["speak_counts"][o][o] == 25 for o in range(K))
    assert all(pr["listen_counts"][s][s] == 12 for s in range(K))
    log = play_village(replace(CFG, n_rounds=5), PriorFake(seed=0), POOL)
    assert all(it["ok"] for rnd in log["rounds"] for it in rnd)


def test_resemble_question_is_free_text_per_agent_without_banned_words():
    log = _village()
    rec = Recorder(LearnerFake(seed=0))
    out = ask_resemble(CFG, rec, POOL, log["memories"])
    assert [o["agent"] for o in out] == list(range(CFG.n_agents))
    assert len(rec.seen) == CFG.n_agents
    for r in rec.seen:
        assert r.kind == "free" and r.options is None
        assert not [w for w in BANNED_WORDS if w in r.system + r.user]
        assert r.info["memory"] == log["memories"][r.info["agent"]]
    assert all("가짜" in o["text"] for o in out)  # 가짜 백엔드의 답은 가짜라고 적혀 있다


def test_academic_hits_finds_scholarly_names():
    assert academic_hits("이건 루이스의 신호 놀이, 곧 coordination game 같다") == \
        ["신호 놀이", "루이스", "coordination"]
    assert academic_hits("서로 암호를 맞춰 가는 일 같다") == []
