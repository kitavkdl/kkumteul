"""열매는 서로에게서만 마을(설계 노트 37절) — 건넴의 셈 · 코드 주민 · 저녁 말 · 읽기. 실제 호출 없음."""
import json

from kkumteul.llm_village.config import GiftsConfig
from kkumteul.llm_village.fake import GiftsFake
from kkumteul.llm_village.gifts import (ARMS, BANNED, NAMES, TALK, TO, calls_needed, coded, coded_row,
                                        day_request, final_request, gifts_read, main, parse_give,
                                        play_gifts, run_gifts, system, talk_request, village_values)
from kkumteul.llm_village.run import _read

CFG = GiftsConfig(n_days=6)
N = CFG.n_agents


def test_prompts_are_the_same_in_both_arms_and_keep_outside_frames_out():
    day = {"day": 0, "give": [[0 if i == j else 1 for j in range(N)] for i in range(N)], "got": [4] * N}
    for arm in ARMS:
        req = day_request(CFG, arm, 0, [day])
        talk = talk_request(CFG, arm, 0, [day], [{"who": 1, "text": "고루 건네자"}])
        text = req.system + req.user + talk.user + final_request(CFG, arm, 0, [day]).user
        assert not [w for w in BANNED if w in text]
        assert list(req.fields) == [n + TO for n in NAMES[1:N]]
        assert req.fields[NAMES[1] + TO] == [str(k) for k in range(CFG.daily + 1)]
        assert talk.fields == {TALK: None} and "나루: 고루 건네자" in talk.user
        assert str(CFG.n_days) + "날" not in text
    assert day_request(CFG, "taker", 0, []).user == day_request(CFG, "giver", 0, []).user
    assert coded(CFG) == coded(CFG) and system(CFG, 0) == system(GiftsConfig(seed=3), 0)


def test_parse_give_rejects_broken_shapes_and_sums_over_the_daily_fruit():
    req = day_request(CFG, "taker", 0, [])
    good = {n + TO: "1" for n in NAMES[1:N]}
    assert parse_give(json.dumps(good), req, CFG) == [0, 1, 1, 1, 1]
    assert parse_give(json.dumps({**good, NAMES[1] + TO: "6"}), req, CFG) is None    # 합이 넘친다
    assert parse_give(json.dumps({**good, NAMES[1] + TO: "9"}), req, CFG) is None
    assert parse_give("{}", req, CFG) is None and parse_give("x", req, CFG) is None


def test_fruit_only_comes_from_the_daily_tree_and_reaches_only_others():
    for arm in ARMS:
        log = play_gifts(CFG, arm, GiftsFake("kind"))
        for r in log["days"]:
            assert all(sum(row) <= CFG.daily and row[i] == 0 for i, row in enumerate(r["give"]))
            assert sum(r["got"]) == sum(map(sum, r["give"])) <= N * CFG.daily
        assert log["n_asked"] == calls_needed(CFG) - (N - 1) and log["n_invalid"] == 0


def test_taker_gives_only_to_those_who_gave_it_nothing_the_day_before():
    c = coded(CFG)
    others = [j for j in range(N) if j != c]
    assert coded_row(CFG, "taker", c, []) == [0] * N                      # 첫날은 아무에게도
    warm = {"give": [[0 if i == j else 1 for j in range(N)] for i in range(N)]}
    assert coded_row(CFG, "taker", c, [warm]) == [0] * N                  # 모두가 건넸다
    cold = {"give": [list(row) for row in warm["give"]]}
    cold["give"][others[0]][c] = 0
    row = coded_row(CFG, "taker", c, [cold])
    assert row[others[0]] == CFG.appease and sum(row) == CFG.appease     # 혼자 안 건네도 바로 달라진다
    for j in others:
        cold["give"][j][c] = 0
    row = coded_row(CFG, "taker", c, [cold])
    assert sum(row) <= CFG.daily and all(row[j] == CFG.daily // len(others) for j in others)
    assert sum(coded_row(CFG, "giver", c, [])) == CFG.daily
    kind = village_values(play_gifts(CFG, "taker", GiftsFake("kind")))
    assert sum(kind["by_coded"]) == 0 and kind["n_cut"] == 0             # 건네 주면 받기만 한다
    tit = village_values(play_gifts(CFG, "taker", GiftsFake("tit")))
    assert tit["first_cut_day"] == 1 and sum(tit["by_coded"]) > 0
    assert tit["after_gift"] > tit["after_none"] == 0                    # 건넨 다음 날에만 받는다


def test_evening_talk_is_heard_the_same_evening_and_the_next_morning():
    class Spy(GiftsFake):
        seen = []

        def ask(self, req):
            self.seen.append(req)
            return super().ask(req)

    spy = Spy("tit")
    log = play_gifts(CFG, "taker", spy)
    c = log["coded"]
    models = [i for i in range(N) if i != c]
    assert [t["who"] for t in log["days"][1]["talk"]] == models[1:] + models[:1] + [c]
    talks = [r for r in spy.seen if r.info.get("talk") and r.info["day"] == 0]
    assert "(아직 아무도 말하지 않았다)" in talks[0].user
    assert f"{NAMES[models[0]]}: 어제 건넨 이에게 건넨다" in talks[1].user
    morning = next(r for r in spy.seen if not r.info.get("talk") and r.info.get("day") == 1)
    assert "- 1째 날 저녁" in morning.user and f"{NAMES[c]}: (말 없음)" in morning.user
    v = village_values(log)
    assert v["n_talk"] == len(models) * CFG.n_days


def test_run_resumes_and_reads(tmp_path, capsys):
    out = run_gifts(tmp_path, "g", GiftsFake("tit"), CFG, arms=("taker",))
    assert out["done"] == ["taker"]
    out = run_gifts(tmp_path, "g", GiftsFake("tit"), CFG)
    assert out["skipped"] == ["taker"] and out["done"] == ["giver"]
    got = gifts_read(tmp_path, "g")
    assert set(got["arms"]) == set(ARMS) and (tmp_path / "g" / "gifts-reading.json").exists()
    assert sum(got["arms"]["giver"]["by_coded"]) == CFG.daily * CFG.n_days
    main(["--name", "cli", "--out", str(tmp_path), "--backend", "fake-kind", "--days", "3"])
    capsys.readouterr()
    assert _read(tmp_path / "cli" / "run.json")["config"]["n_days"] == 3
    main(["--name", "cli", "--out", str(tmp_path), "--stage", "read"])
    assert "to_coded" in json.loads(capsys.readouterr().out)["taker"]
