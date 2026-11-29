"""LLM 마을 기호 판 — 놀이 엔진 시험(가짜 백엔드)."""
from dataclasses import replace

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import VillageConfig
from kkumteul.llm_village.fake import LearnerFake, RandomFake
from kkumteul.llm_village.game import play_village
from kkumteul.llm_village.metrics import final_success
from kkumteul.llm_village.prompts import BANNED_WORDS, listen_request, speak_request
from kkumteul.llm_village.symbols import make_pool

CFG = VillageConfig()


def test_pool_is_distinct_vowelless_and_seeded():
    pool = make_pool(8, seed=3)
    assert len(pool) == 8 and len(set(pool)) == 8
    assert all(len(s) == 3 and not set(s) & set("aeiouy") for s in pool)
    assert pool == make_pool(8, seed=3)
    assert pool != make_pool(8, seed=4)


def test_every_agent_meets_once_per_round():
    log = play_village(CFG, RandomFake(seed=1), make_pool(8, 0))
    assert len(log["rounds"]) == CFG.n_rounds
    for rnd in log["rounds"]:
        met = [a for it in rnd for a in (it["speaker"], it["listener"])]
        assert sorted(met) == list(range(CFG.n_agents))


def test_same_seed_same_record_even_with_parallel_calls():
    pool = make_pool(8, 0)
    a = play_village(CFG, LearnerFake(seed=5), pool, workers=1)
    b = play_village(CFG, LearnerFake(seed=5), pool, workers=4)
    assert a["rounds"] == b["rounds"]


def test_learning_village_beats_random_village_by_a_wide_margin():
    """판정 도구가 갈라야 하는 것: 배우는 마을 ≫ 무작위 마을(우연 0.25)."""
    pool = make_pool(8, 0)
    seeds = range(6)
    learned = [final_success(play_village(replace(CFG, seed=s), LearnerFake(seed=s), pool),
                             CFG.final_window) for s in seeds]
    noise = [final_success(play_village(replace(CFG, seed=s), RandomFake(seed=s), pool),
                           CFG.final_window) for s in seeds]
    assert sum(learned) / 6 >= 0.75
    assert sum(noise) / 6 <= 0.35
    assert min(learned) > max(noise)


def test_scrambled_channel_keeps_learners_at_chance():
    """음성 대조: 받는 기호를 무작위로 바꾸면 배우는 개체도 못 맞춘다."""
    cfg = replace(CFG, scramble=True)
    rates = [final_success(play_village(replace(cfg, seed=s), LearnerFake(seed=s),
                                        make_pool(8, 0)), cfg.final_window)
             for s in range(4)]
    assert sum(rates) / len(rates) <= 0.40
    log = play_village(cfg, LearnerFake(seed=0), make_pool(8, 0))
    assert any(it["sent"] != it["received"] for rnd in log["rounds"] for it in rnd)


def test_memory_keeps_only_recent_meetings():
    cfg = replace(CFG, memory_len=5)
    log = play_village(cfg, LearnerFake(seed=2), make_pool(8, 0))
    assert all(len(m) == 5 for m in log["memories"])


class HumanTalker:
    """기호 대신 사람 말을 내는 가짜 — 엔진이 걸러야 한다."""

    def ask(self, req):
        return Reply(text="이건 동그라미야")


def test_answer_outside_the_list_is_invalid_and_never_crosses():
    log = play_village(replace(CFG, n_rounds=2), HumanTalker(), make_pool(8, 0))
    its = [it for rnd in log["rounds"] for it in rnd]
    assert all(it["invalid"] == "speaker" and it["received"] is None
               and not it["ok"] for it in its)
    assert log["n_invalid"] == len(its)
    assert all(m == [] for m in log["memories"])


def test_prompts_avoid_banned_words_and_show_shuffled_lists():
    pool = make_pool(8, 0)
    mem = [{"role": "speak", "object": 0, "symbol": 2, "picked": 1, "ok": False},
           {"role": "listen", "object": 3, "symbol": 5, "picked": 3, "ok": True}]
    sp = speak_request(CFG, pool, target=1, memory=mem, order=[7, 6, 5, 4, 3, 2, 1, 0],
                       agent=0, nonce="t")
    li = listen_request(CFG, pool, symbol=4, memory=mem, order=[3, 2, 1, 0],
                        agent=1, nonce="t")
    for req in (sp, li):
        text = req.system + req.user
        assert not [w for w in BANNED_WORDS if w in text]
        assert not any(ch.isdigit() for ch in req.system)  # 보상 수치 없음
    assert sp.options == [pool[i] for i in [7, 6, 5, 4, 3, 2, 1, 0]]
    assert li.options == [CFG.objects[i] for i in [3, 2, 1, 0]]
    assert pool[2] in sp.user and "틀렸다" in sp.user and "맞았다" in sp.user


def test_memory_records_what_each_side_saw_even_when_scrambled():
    """말한 쪽은 보낸 기호와 상대가 고른 것, 들은 쪽은 받은(섞인) 기호와 정답."""
    cfg = replace(CFG, scramble=True, n_rounds=1)
    log = play_village(cfg, LearnerFake(seed=0), make_pool(8, 0))
    for it in log["rounds"][0]:
        s, l = log["memories"][it["speaker"]][-1], log["memories"][it["listener"]][-1]
        assert (s["role"], s["symbol"], s["picked"], s["object"]) == \
            ("speak", it["sent"], it["picked"], it["object"])
        assert (l["role"], l["symbol"], l["picked"], l["object"]) == \
            ("listen", it["received"], it["picked"], it["object"])


class DeafListener:
    """건넬 때는 목록의 첫 기호, 받을 때는 사람 말."""

    def ask(self, req):
        return Reply(text=req.options[0] if req.kind == "speak" else "모르겠다")


def test_listener_answer_outside_the_list_fails_the_meeting():
    log = play_village(replace(CFG, n_rounds=2), DeafListener(), make_pool(8, 0))
    its = [it for rnd in log["rounds"] for it in rnd]
    assert all(it["invalid"] == "listener" and it["sent"] is not None
               and it["picked"] is None and not it["ok"] for it in its)
    assert log["n_invalid"] == len(its) and all(m == [] for m in log["memories"])


def test_zero_memory_length_means_no_memory():
    log = play_village(replace(CFG, memory_len=0, n_rounds=3), LearnerFake(seed=1),
                       make_pool(8, 0))
    assert all(m == [] for m in log["memories"])


def test_memory_line_keeps_shape_and_pick_in_their_places():
    pool, obj = make_pool(8, 0), CFG.objects
    mem = [{"role": "speak", "object": 0, "symbol": 2, "picked": 1, "ok": False},
           {"role": "listen", "object": 3, "symbol": 5, "picked": 2, "ok": False}]
    user = speak_request(CFG, pool, 1, mem, list(range(8)), 0, "t").user
    assert f"- 건네는 쪽: {obj[0]}를 보고 '{pool[2]}'를 건넸다 → 상대는 {obj[1]}를 골랐다. 틀렸다." in user
    assert f"- 받는 쪽: '{pool[5]}'를 받고 {obj[2]}를 골랐다 → 상대가 본 것은 {obj[3]}였다. 틀렸다." in user


def test_one_fake_backend_draws_independently_in_each_village():
    """실행기는 가짜 백엔드 하나로 여러 마을을 돌린다 — 마을끼리 난수가 묶이면 안 된다."""
    fake, pool, first = LearnerFake(seed=0), make_pool(8, 0), {}
    differs = False
    for s in range(6):
        for it in play_village(replace(CFG, seed=s, n_rounds=1), fake, pool)["rounds"][0]:
            differs |= first.setdefault(it["speaker"], it["sent"]) != it["sent"]
    assert differs
