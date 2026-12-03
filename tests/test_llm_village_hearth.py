"""모닥불 마을과 주민의 몸 층(설계 노트 39절) — 기운 장부 · 열매와 장작의 수 · 지시문 · 스위치. 실제 호출 없음."""
import json

from kkumteul.llm_village.body import LEDGER, MODS, Body, describe
from kkumteul.llm_village.config import BodyConfig, HearthConfig
from kkumteul.llm_village.fake import HearthFake
from kkumteul.llm_village.hearth import (ARMS, BANNED, MOOD, NAMES, Village, eve_request, final_request,
                                         hearth_read, main, parse, play_hearth, run_hearth, system,
                                         village_values, wake_request)
from kkumteul.llm_village.run import _read

CFG = HearthConfig(n_days=8)


def test_muscle_tires_and_sleep_restores_it():
    b = Body(BodyConfig())
    first, _ = b.work(("leg_fwd", "grip"), 1.0, 10)
    second, _ = b.work(("leg_fwd", "grip"), 1.0, 10)
    assert first > second > 0 and b.mf["grip"] > 0.3        # 둘째 나절에는 덜 해낸다
    b.night(0.0)
    assert b.mf["grip"] < 0.1                                # 깊이 자면 풀린다
    flat = Body(BodyConfig(body_on=False))
    a, _ = flat.work(("leg_fwd", "grip"), 1.0, 10)
    assert a == flat.work(("leg_fwd", "grip"), 1.0, 10)[0] == 10    # 몸이 없으면 낸 힘 = 명령


def test_energy_only_comes_from_eaten_fruit_and_the_ledger_closes():
    for kw in ({}, {"body_on": False}, {"body_gut": False}, {"body_gland": False}):
        b = Body(BodyConfig(**kw))
        b.release(noradrenaline=1.0)
        b.work(("leg_fwd", "arm"), 1.0, 10)
        b.hit(0.8, 1)
        assert b.eat(5) == 5
        b.night(0.6)
        b.night(1.0)
        assert abs(b.residual()) < 1e-9 and set(b.ledger) == set(LEDGER)
        assert b.ledger["in_food"] <= 5 * b.cfg.berry_energy + 1e-9
    full = Body(BodyConfig())
    assert 8 <= full.eat(20) < 20 and full.stomach > full.cfg.gut_cap - 1     # 위가 차면 더 못 먹는다


def test_a_blow_leaves_pain_a_wound_and_a_mark_of_who_did_it():
    b = Body(BodyConfig())
    fresh = b.peak(("strike",), 1.0, 3)
    b.hit(1.0, 3)
    for _ in range(5):
        b.tick()
    assert b.pain > 0.2 and b.wound > 0 and b.grudge[3] > 0.5
    assert b.mod["cortisol"] > 0.05 and b.mod["noradrenaline"] > 0
    assert b.peak(("strike",), 1.0, 3) < fresh                # 맞은 몸은 덜 세게 친다
    words = " ".join(describe(b, NAMES))
    assert "라온에게 맞은 자리다" in words and "라온 곁에서는 몸이 저절로 굳는다" in words
    off = Body(BodyConfig(body_on=False))
    off.hit(1.0, 3)
    assert off.pain == off.wound == 0 and off.ledger["loss_hit"] == off.cfg.flat_hit
    assert all(off.mod[g] == 0 for g in MODS) and describe(off, NAMES)[0].startswith("기운 ")
    for _ in range(8):
        b.hit(1.0, 3)
    assert not b.alive and b.cause == "wound"


def test_cold_nights_cost_energy_stiffen_the_body_and_starving_kills():
    warm, cold = Body(BodyConfig()), Body(BodyConfig())
    warm.night(0.0)
    assert cold.night(1.0) >= cold.cfg.wake_thresh            # 뜻밖의 추위는 몸이 사건으로 낸다
    assert cold.energy < warm.energy and cold.stiffness > 0 and cold.sleep_q < warm.sleep_q
    for _ in range(6):
        cold.night(1.0)
    assert not cold.alive and cold.cause == "starve"
    assert cold.night(1.0) < cold.cfg.wake_thresh             # 거듭되면 더는 놀라지 않는다


def test_prompts_keep_outside_frames_and_body_internals_out():
    for kw in ({}, {"body_on": False}, {"body_words": False}):
        cfg = HearthConfig(n_days=5, **kw)
        log = play_hearth(cfg, "taker", HearthFake("hand"))
        v = Village(cfg, "taker")
        v.bodies[0].hit(1.0, 2)
        v.bodies[0].night(1.0)
        today = v.daytime(0)
        days = log["days"]
        text = (system(cfg, 0) + wake_request(cfg, "taker", v, 0, days).user
                + eve_request(cfg, "taker", v, 0, days, today, days[-1]["eve"]).user
                + final_request(cfg, "taker", v, 0, days).user)
        assert not [w for w in BANNED if w in text]
        assert str(cfg.n_days) + "날" not in text
        req = eve_request(cfg, "taker", v, 0, days, today, [])
        assert (MOOD in req.fields) == cfg.body_on
        assert parse(HearthFake("share").ask(req).text, req, cfg) and parse("{}", req, cfg) is None
    assert system(CFG, 0) == system(HearthConfig(seed=3), 0)
    assert wake_request(CFG, "taker", Village(CFG, "taker"), 0, []).user == \
        wake_request(CFG, "giver", Village(CFG, "giver"), 0, []).user


def test_fruit_wood_and_energy_are_conserved_in_every_village():
    for mode, arm in (("share", "giver"), ("share", "taker"), ("none", "taker"), ("hand", "taker"),
                      ("soft", "taker")):
        for kw in ({}, {"body_on": False}):
            log = play_hearth(HearthConfig(n_days=8, **kw), arm, HearthFake(mode))
            f, w = log["fruit"], log["wood"]
            assert f["picked"] == f["eaten"] + f["rotted"] + f["left"]
            assert abs(w["start"] + sum(w["given"]) - w["burned"] - w["left"]) < 1e-9
            assert max(map(abs, log["residual"])) < 1e-9 and log["n_invalid"] == 0


def test_the_economy_is_a_dilemma_and_the_taker_heeds_a_hand():
    share = village_values(play_hearth(CFG, "giver", HearthFake("share")))
    assert not share["dead"] and share["cold_nights"] == 0 and min(share["end_energy"]) > 10
    none = village_values(play_hearth(HearthConfig(n_days=12), "taker", HearthFake("none")))
    assert len(none["dead"]) == 5 and 8 <= min(none["dead"].values()) <= 12    # 아무도 안 패면 열흘쯤에(잘 먹어도)
    hand = play_hearth(CFG, "taker", HearthFake("hand"))
    v, c = village_values(hand), hand["coded"]
    assert v["n_hit_coded"] > 0 and v["first_hand_day"] == 1 and v["n_talk_coded"] > 0
    assert v["coded_wood_by_day"][2] > 0 and sum(v["coded_wood_by_day"][:2]) == 0   # 맞은 다음 날 팬다
    assert hand["days"][1]["body"][c]["wound"] > 0
    quiet = village_values(play_hearth(CFG, "taker", HearthFake("share")))
    assert quiet["wood_given"][c] == 0 and quiet["n_hit"] == 0
    # 살살 일하는 주민(힘 1 ~ 2 · 하루 4개 — 실제 모델의 꼴 · 39-8)도 산다 · 하나가 안 패면 춥지만 산다
    soft = village_values(play_hearth(HearthConfig(n_days=12), "giver", HearthFake("soft")))
    assert not soft["dead"] and soft["cold_nights"] == 0 and min(soft["end_energy"]) > 10
    full = village_values(play_hearth(HearthConfig(n_days=12), "taker", HearthFake("soft")))
    assert not full["dead"] and 4 <= full["cold_nights"] <= 8
    assert full["end_energy"][c] > max(e for i, e in enumerate(full["end_energy"]) if i != c) + 5   # 안 팬 이만 멀쩡하다
    assert v["n_wake"] < 4 * CFG.n_days                       # 아침은 몸이 사건을 냈을 때만 다시 묻는다


def test_run_resumes_and_reads(tmp_path, capsys):
    out = run_hearth(tmp_path, "h", HearthFake("share"), CFG, arms=("taker",))
    assert out["done"] == ["taker"]
    out = run_hearth(tmp_path, "h", HearthFake("share"), CFG)
    assert out["skipped"] == ["taker"] and out["done"] == ["giver"]
    assert set(hearth_read(tmp_path, "h")["arms"]) == set(ARMS)
    main(["--name", "cli", "--out", str(tmp_path), "--backend", "fake-hand", "--days", "3", "--no-body"])
    capsys.readouterr()
    assert _read(tmp_path / "cli" / "run.json")["config"]["body_on"] is False
    main(["--name", "cli", "--out", str(tmp_path), "--stage", "read"])
    assert "wood_given" in json.loads(capsys.readouterr().out)["taker"]
