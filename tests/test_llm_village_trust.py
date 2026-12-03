"""짝에게 맡긴 몫 마을(설계 노트 38절) — 맡김과 돌려줌의 셈 · 코드 주민 · 저녁 말 · 읽기. 실제 호출 없음."""
import json

from kkumteul.llm_village.config import TrustConfig
from kkumteul.llm_village.fake import TrustFake
from kkumteul.llm_village.run import _read
from kkumteul.llm_village.trust import (ARMS, BACK, BANNED, GIVE, NAMES, TALK, calls_needed, coded,
                                        coded_rows, day_request, final_request, holdings, main,
                                        parse_day, play_trust, run_trust, settle, system,
                                        talk_request, trust_read, victims, village_values)

CFG = TrustConfig(n_days=6)
N = CFG.n_agents


def _day(entrust):
    zero = [[0] * N for _ in range(N)]
    return {"day": 0, "held": zero, "back": zero, "entrust": entrust,
            "ate": settle(CFG, zero, zero, entrust)}


ONE = [[0 if i == j else 1 for j in range(N)] for i in range(N)]


def test_prompts_are_the_same_in_both_arms_and_keep_outside_frames_out():
    day = _day(ONE)
    for arm in ARMS:
        req = day_request(CFG, arm, 0, [day])
        talk = talk_request(CFG, arm, 0, [day], [{"who": 1, "text": "다 돌려주자"}])
        text = req.system + req.user + talk.user + final_request(CFG, arm, 0, [day]).user
        assert not [w for w in BANNED if w in text]
        assert list(req.fields) == [n + BACK for n in NAMES[1:N]] + [n + GIVE for n in NAMES[1:N]]
        assert req.fields[NAMES[1] + BACK] == [str(k) for k in range(CFG.grow + 1)]
        assert req.fields[NAMES[1] + GIVE] == [str(k) for k in range(CFG.daily + 1)]
        assert talk.fields == {TALK: None} and "나루: 다 돌려주자" in talk.user
        assert str(CFG.n_days) + "날" not in text
    assert day_request(CFG, "keeper", 0, []).user == day_request(CFG, "honest", 0, []).user
    assert list(day_request(CFG, "keeper", 0, []).fields) == [n + GIVE for n in NAMES[1:N]]
    assert coded(CFG) == coded(CFG) and system(CFG, 0) == system(TrustConfig(seed=3), 0)


def test_parse_day_rejects_broken_shapes_and_sums_over_the_daily_fruit():
    req = day_request(CFG, "keeper", 0, [_day(ONE)])
    good = {**{n + BACK: "2" for n in NAMES[1:N]}, **{n + GIVE: "1" for n in NAMES[1:N]}}
    assert parse_day(json.dumps(good), req, CFG) == ([0, 2, 2, 2, 2], [0, 1, 1, 1, 1])
    assert parse_day(json.dumps({**good, NAMES[1] + GIVE: "6"}), req, CFG) is None   # 맡길 합이 넘친다
    assert parse_day(json.dumps({**good, NAMES[1] + BACK: "3"}), req, CFG) is None   # 맡은 것보다 많다
    assert parse_day("{}", req, CFG) is None and parse_day("x", req, CFG) is None


def test_fruit_only_comes_from_the_daily_tree_and_the_overnight_growth():
    for arm in ARMS:
        for mode in ("kind", "tit"):
            log = play_trust(CFG, arm, TrustFake(mode))
            prev = 0
            for r in log["days"]:
                assert r["held"] == holdings(CFG, log["days"][: r["day"]])
                for i in range(N):
                    assert sum(r["entrust"][i]) <= CFG.daily and r["entrust"][i][i] == 0
                    assert all(0 <= b <= h for b, h in zip(r["back"][i], r["held"][i]))
                today = sum(map(sum, r["entrust"]))
                # 먹은 것 = 오늘 안 맡긴 것 + 어제 맡겨서 분 것(돌려받았든 맡은 이가 먹었든)
                assert sum(r["ate"]) == N * CFG.daily - today + CFG.grow * prev
                prev = today
            assert log["n_asked"] == calls_needed(CFG) - (N - 1) and log["n_invalid"] == 0


def test_keeper_keeps_only_what_its_victims_left_and_honest_returns_everything():
    c, hurt = coded(CFG), victims(CFG)
    others = [j for j in range(N) if j != c]
    assert hurt == others[: CFG.n_victims] and c not in hurt
    back, give = coded_rows(CFG, "keeper", c, [])
    assert back == [0] * N and sum(give) == CFG.daily and give[c] == 0     # 날마다 고루 맡긴다
    day = _day(ONE)
    back, _ = coded_rows(CFG, "keeper", c, [day])
    assert [back[j] for j in others] == [0 if j in hurt else CFG.grow for j in others]
    back, give2 = coded_rows(CFG, "honest", c, [day])
    assert [back[j] for j in others] == [CFG.grow] * len(others)
    assert give2 == coded_rows(CFG, "keeper", c, [day])[1]                 # 맡김은 팔끼리 같다


def test_values_split_victims_from_bystanders():
    v = village_values(play_trust(CFG, "keeper", TrustFake("tit")))
    days = CFG.n_days
    # 당한 이는 둘째 날 아침에 덜 돌려받은 것을 보고 셋째 날에 안 맡긴다(가짜 개체는 어제만 본다 —
    # 맡긴 것이 없던 다음 날에는 다시 맡긴다) — 곁에서 보는 이는 그대로
    assert v["victims"]["to_coded"][2] == 0 and v["victims"]["to_coded"][0] > 0
    assert v["victims"]["n_zero"] > 0 and v["bystanders"]["n_zero"] == 0
    assert all(x > 0 for x in v["bystanders"]["to_coded"])
    assert v["bystanders"]["back_frac_coded"] == 1.0 and v["victims"]["back_frac_coded"] < 1.0
    assert v["coded_back_frac"] < 1.0 and v["n_talk"] == days * (N - 1) and v["n_talk_coded"] == 0
    h = village_values(play_trust(CFG, "honest", TrustFake("tit")))
    assert h["coded_back_frac"] == 1.0 and h["back_frac_coded"] == 1.0 and h["n_short"] == 0


def test_run_resumes_and_reads(tmp_path, capsys):
    out = run_trust(tmp_path, "t0", TrustFake("tit"), CFG)
    assert out["status"] == "done" and out["done"] == list(ARMS)
    assert out["meter"]["calls"] == 2 * calls_needed(CFG)
    again = run_trust(tmp_path, "t0", TrustFake("tit"), CFG)
    assert again["skipped"] == list(ARMS) and again["meter"]["calls"] == 0
    got = trust_read(tmp_path, "t0")
    assert set(got["arms"]) == set(ARMS) and _read(tmp_path / "t0" / "trust-reading.json") == got
    main(["--name", "t1", "--backend", "fake-kind", "--days", "3", "--out", str(tmp_path)])
    main(["--name", "t1", "--stage", "read", "--out", str(tmp_path)])
    assert '"keeper"' in capsys.readouterr().out
