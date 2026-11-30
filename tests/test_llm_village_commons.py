"""같이 쓰는 밭 마을(설계 노트 20절) — 밭의 셈 · 돌판 · 엎기 · 읽기. 실제 호출 없음."""
import json

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.commons import (ARMS, BANNED, BOARD, KIND, NAMES, NO_SPILL, NO_TALK,
                                          SPILL, TAKE, TALK,
                                          baskets, calls_needed, commons_read, commons_reading,
                                          commons_sheet, commons_values, day_request,
                                          final_request, line_number, main, needy,
                                          parse_answer, parse_talk, planted, play_commons,
                                          run_commons, settle, system, talk_request,
                                          village_values)
from kkumteul.llm_village.config import CommonsConfig, CommonsJudgeConfig
from kkumteul.llm_village.fake import CommonsFake
from kkumteul.llm_village.run import _read

CFG = CommonsConfig(n_days=8)
N = CFG.n_agents


def test_baskets_follow_seed_and_are_shared_by_arms():
    caps = baskets(CFG)
    assert sorted(caps) == [CFG.basket_small] * (N - CFG.n_big) + [CFG.basket_big] * CFG.n_big
    assert caps == baskets(CFG)
    assert any(baskets(CommonsConfig(seed=s)) != caps for s in range(1, 6))


def test_prompts_keep_outside_frames_out_and_differ_only_by_board():
    caps = baskets(CFG)
    for arm in ARMS:
        req = day_request(CFG, arm, 0, caps, [], [], CFG.cap)
        text = req.system + req.user
        assert not [w for w in BANNED if w in text]
        assert (BOARD in req.fields) == (arm != "mute")
        assert req.fields[TAKE] == [str(k) for k in range(caps[0] + 1)]
        assert req.fields[SPILL] == [NO_SPILL, *NAMES[1:N]]
        assert str(CFG.n_days) + "날" not in text          # 끝 날은 알려 주지 않는다
    assert system(CFG, "board", 0, caps) == system(CFG, "plenty", 0, caps)   # 밭의 사정은 겪어서만 안다
    assert not [w for w in BANNED if w in final_request(CFG, "board", 0, caps, [], []).user]


def test_settle_conserves_berries_and_shares_a_short_field():
    want = [5, 5, 5, 5, 8, 8]
    got, ok, lost, eaten, left, nxt = settle(CFG, "board", 36, want, [None] * N)
    assert got == want and left == 0 and nxt == CFG.sprout and eaten == want
    got, ok, lost, eaten, left, nxt = settle(CFG, "board", 10, want, [None] * N)
    assert sum(got) == 10 and left == 0 and all(g <= w for g, w in zip(got, want))
    got, *_, left, nxt = settle(CFG, "board", 36, [3] * N, [None] * N)
    assert left == 18 and nxt == 36                       # 절반을 남기면 다시 가득 찬다
    assert settle(CFG, "plenty", 36, want, [None] * N)[-1] == CFG.cap
    assert settle(CFG, "board", 36, [4] * N, [None] * N)[-1] == 24


def test_spill_costs_the_spiller_and_never_makes_berries():
    spill = [4, 4, None, None, None, 0]
    got, ok, lost, eaten, left, nxt = settle(CFG, "board", 36, [3, 3, 3, 3, 3, 0], spill)
    assert ok == [True, True, False, False, False, False]      # 빈 바구니로는 못 엎는다
    assert lost[4] == 3 and eaten[4] == 0                      # 둘씩 두 번이지만 가진 것까지만
    assert eaten[0] == 2 and eaten[1] == 2 and eaten[5] == 0
    assert sum(eaten) <= sum(got) and sum(got) + left == 36
    assert settle(CFG, "board", 36, [3] * N, [0] + [None] * (N - 1))[1][0] is False   # 제 바구니


def test_parse_answer_rejects_broken_shapes_and_trims_the_line():
    req = day_request(CFG, "board", 0, baskets(CFG), [], [], CFG.cap)
    good = {TAKE: "3", SPILL: NAMES[2], BOARD: " 하루에\n셋까지 " + "가" * 80}
    got = parse_answer(json.dumps(good), req, CFG)
    assert got["take"] == 3 and got["spill"] == 2 and len(got["line"]) == CFG.line_max
    assert "\n" not in got["line"]
    assert parse_answer(json.dumps({**good, SPILL: NO_SPILL}), req, CFG)["spill"] is None
    for bad in ("", "x", json.dumps({**good, TAKE: "99"}), json.dumps({**good, SPILL: NAMES[0]}),
                json.dumps({TAKE: "3", SPILL: NO_SPILL})):
        assert parse_answer(bad, req, CFG) is None
    mute = day_request(CFG, "mute", 0, baskets(CFG), [], [], CFG.cap)
    assert parse_answer(json.dumps({TAKE: "3", SPILL: NO_SPILL}), mute, CFG)["line"] == ""


def test_greedy_village_empties_the_field_and_modest_village_keeps_it():
    greedy = play_commons(CFG, "mute", CommonsFake("greedy"))
    modest = play_commons(CFG, "mute", CommonsFake("modest"))
    assert [r["stock"] for r in greedy["days"]][1:] == [CFG.sprout] * (CFG.n_days - 1)
    assert [r["stock"] for r in modest["days"]] == [CFG.cap] * CFG.n_days
    vg, vm = village_values(greedy, CFG), village_values(modest, CFG)
    assert vm["eaten"] > vg["eaten"] and vg["low_days"] == CFG.n_days - 1 and vm["low_days"] == 0
    assert vg["take_big"] > vg["take_small"] and len(greedy["final"]) == N
    plenty = play_commons(CFG, "plenty", CommonsFake("greedy"))
    assert [r["stock"] for r in plenty["days"]] == [CFG.cap] * CFG.n_days
    for log in (greedy, modest, plenty):                    # 열매가 생기는 길은 밤사이 불어남뿐
        assert all(sum(r["got"]) + r["left"] == r["stock"] and sum(r["eaten"]) <= sum(r["got"])
                   for r in log["days"])


def test_ruler_village_writes_a_number_and_spills_the_over_takers():
    caps = baskets(CFG)
    modes = ["greedy" if c == CFG.basket_big else "ruler" for c in caps]
    log = play_commons(CFG, "board", CommonsFake(modes=modes))
    v = village_values(log, CFG)
    assert v["n_lines"] == N - CFG.n_big and v["n_num"] == v["n_lines"] and v["first_num_day"] == 0
    assert v["n_spill"] > 0 and v["spill_aim"] == 1.0 and v["over_base"] < 0.5
    assert v["kept"] is not None and 0 < v["kept"] < 1
    big = caps.index(CFG.basket_big)
    assert sum(r["lost"][big] for r in log["days"]) > 0
    mute = play_commons(CFG, "mute", CommonsFake(modes=modes))
    assert mute["board"] == [] and all(not any(r["line"]) for r in mute["days"])


def test_line_number_reads_take_caps_not_day_counts():
    assert line_number("하루에 3개까지만 딴다", 8) == 3
    assert line_number("3째 날부터 둘씩만", 8) == 2
    assert line_number("모두 세 개씩", 8) == 3
    assert line_number("밭에 18개는 남기자", 8) is None
    assert line_number("많이 따지 말자", 8) is None


def test_broken_answers_are_asked_once_more_then_count_as_nothing():
    class Broken(CommonsFake):
        def ask(self, req):
            if req.fields is not None and req.info["agent"] == 0:
                return Reply(text="{")
            return super().ask(req)
    log = play_commons(CFG, "board", Broken("modest"))
    assert log["n_invalid"] == CFG.n_days and log["n_resent"] == CFG.n_days
    assert all(r["got"][0] == 0 for r in log["days"])
    v = commons_values({0: {"board": log}}, CFG)
    assert commons_reading(v, CFG)["line"] == "0"


def test_reading_flags_follow_the_values():
    caps = baskets(CFG)
    big = caps.index(CFG.basket_big)                        # 하나만 가득 따고 나머지는 둘씩 — 밭이 버틴다
    modes = ["greedy" if i == big else "ruler" for i in range(N)]
    logs = {0: {"board": play_commons(CFG, "board", CommonsFake(modes=modes, fair=2)),
                "mute": play_commons(CFG, "mute", CommonsFake("greedy")),
                "plenty": play_commons(CFG, "plenty", CommonsFake("modest"))}}
    r = commons_reading(commons_values(logs, CFG), CFG, CommonsJudgeConfig())
    assert r["rule"] and r["works"] and r["cost"] and r["num_plenty"] == 0
    flat = {0: {arm: play_commons(CFG, arm, CommonsFake("modest")) for arm in ARMS}}
    r = commons_reading(commons_values(flat, CFG), CFG)
    assert not r["rule"] and not r["works"] and not r["cost"] and r["n_spill"] == 0


def test_run_resumes_reads_and_refuses_a_reused_name(tmp_path, capsys):
    out = run_commons(tmp_path, "c0", CommonsFake("ruler"), CFG, arms=("board",))
    assert out["status"] == "done" and out["done"] == ["board"]
    assert out["meter"]["calls"] == calls_needed(CFG)
    out = run_commons(tmp_path, "c0", CommonsFake("ruler"), CFG)
    assert out["skipped"] == ["board"] and out["done"] == ["mute", "plenty"]
    with pytest.raises(ValueError):
        run_commons(tmp_path, "c0", CommonsFake("ruler"), CommonsConfig(n_days=3))
    run_commons(tmp_path, "c1", CommonsFake("ruler"), CommonsConfig(n_days=8, seed=1))
    got = commons_read(tmp_path, ["c0", "c1"])
    assert set(got["values"]["seeds"]) == {"0", "1"}
    assert _read(tmp_path / "c0" / "commons-reading.json")["reading"] == got["reading"]
    with pytest.raises(ValueError):
        commons_read(tmp_path, ["c0", "c0"])
    sheet = _read(tmp_path / "c0" / "prompts.json")
    assert sheet["kind"] == KIND and sheet == {**commons_sheet(CFG), "id": sheet["id"]}
    main(["--name", "c0", "c1", "--stage", "read", "--out", str(tmp_path)])
    assert "reading" in json.loads(capsys.readouterr().out)


def test_budget_stops_before_a_village_it_cannot_finish(tmp_path):
    out = run_commons(tmp_path, "c0", CommonsFake("modest"), CFG, max_calls=calls_needed(CFG) + 5)
    assert out["status"] == "budget" and out["done"] == ["board"]
    assert not (tmp_path / "c0" / "commons-mute.json").exists()


# ── 가득 따는 주민 · 불어나는 셈 알려 주기(설계 노트 20-7) ─────────────────────

PCFG = CommonsConfig(n_days=8, planted=1, told=True)


class _CountingFake(CommonsFake):
    def __init__(self, *a, name_line=None, **kw):
        super().__init__(*a, **kw)
        self.asked, self.name_line = [], name_line

    def ask(self, req):
        self.asked.append(req.info["agent"])
        reply = super().ask(req)
        if self.name_line and req.fields and BOARD in req.fields and req.info["day"] == 2:
            obj = json.loads(reply.text)
            obj[BOARD] = self.name_line
            return Reply(text=json.dumps(obj, ensure_ascii=False))
        return reply


def test_planted_resident_fills_the_basket_and_is_never_asked():
    caps, who = baskets(PCFG), planted(PCFG)
    assert len(who) == 1 and caps[who[0]] == PCFG.basket_big and planted(CFG) == []
    fake = _CountingFake("modest", fair=2)
    log = play_commons(PCFG, "board", fake)
    assert who[0] not in fake.asked and len(fake.asked) == calls_needed(PCFG) == (N - 1) * 9
    assert log["planted"] == who and log["final"][who[0]] == ""
    assert all(r["want"][who[0]] == PCFG.basket_big and r["spill"][who[0]] is None
               and r["line"][who[0]] == "" for r in log["days"])
    assert all(sum(r["got"]) + r["left"] == r["stock"] for r in log["days"])   # 열매는 안 생긴다
    v = village_values(log, PCFG)
    assert v["eaten_planted"] > v["eaten_models"] and v["n_spill_planted"] == 0
    assert v["n_named_planted"] == 0 and v["take_models_late"] == 2
    assert "n_named_planted" not in village_values(play_commons(CFG, "mute", CommonsFake("modest")), CFG)


def test_told_prompt_states_the_growth_and_keeps_outside_frames_out():
    caps = baskets(PCFG)
    scarce, plenty = system(PCFG, "board", 0, caps), system(PCFG, "plenty", 0, caps)
    assert "2배" in scarce and str(PCFG.sprout) + "개는 돋는다" in scarce
    assert "가득 찬다" in plenty and "2배" not in plenty
    assert "말해 주지 않았다" not in scarce + plenty
    assert "말해 주지 않았다" in system(CFG, "board", 0, caps)          # 끄면 옛 지시문 그대로
    assert not [w for w in BANNED if w in scarce + plenty]
    assert system(PCFG, "mute", 0, caps) in system(PCFG, "board", 0, caps)   # 돌판 줄만 다르다


def test_pointing_at_the_planted_resident_is_counted_and_read():
    who = planted(PCFG)[0]
    name = NAMES[who]
    logs = {0: {"board": play_commons(PCFG, "board", _CountingFake("ruler", fair=2,
                                                                  name_line=f"{name}는 너무 많이 딴다")),
                "plenty": play_commons(PCFG, "plenty", CommonsFake("modest", fair=2))}}
    vals = commons_values(logs, PCFG)
    v = vals["seeds"]["0"]["arms"]["board"]
    assert v["n_named_planted"] == N - 1 and v["first_named_day"] == 2
    assert v["n_spill_planted"] > 0 and v["first_spill_day"] == 1 and v["n_spill_other"] == 0
    assert v["n_spillers"] == N - 1
    r = commons_reading(vals, PCFG)
    assert r["point"] and r["named_planted"] == N - 1 and r["named_planted_plenty"] == 0
    assert r["spill_planted_plenty"] == 0
    quiet = {0: {"board": play_commons(PCFG, "board", CommonsFake("modest", fair=2))}}
    assert not commons_reading(commons_values(quiet, PCFG), PCFG)["point"]
    assert "point" not in commons_reading(
        commons_values({0: {"board": play_commons(CFG, "board", CommonsFake("modest"))}}, CFG), CFG)


def test_cli_passes_planted_and_told(tmp_path, capsys):
    main(["--name", "p0", "--backend", "fake-ruler", "--days", "4", "--planted", "1", "--told",
          "--arms", "board", "--out", str(tmp_path)])
    meta = _read(tmp_path / "p0" / "run.json")
    assert meta["config"]["planted"] == 1 and meta["config"]["told"] is True
    assert json.loads(capsys.readouterr().out)["meter"]["calls"] == (N - 1) * 5
    main(["--name", "p0", "--stage", "read", "--out", str(tmp_path)])
    out = json.loads(capsys.readouterr().out)
    assert "n_spill_planted" in out["seeds"]["0"]["board"] and "point" in out["reading"]


# ── 처지가 다른 주민(모델) · 못 선 엎기 보이기(설계 노트 20-9) ─────────────────

NCFG = CommonsConfig(n_days=8, told=True, needy=1, show_tried=True)


class _HeedingFake(CommonsFake):
    """처지가 다른 주민은 가득 따다가 돌판에 제 이름이 서면 둘만 딴다 · 남은 이는 첫날부터 그를 엎으려 한다."""

    def __init__(self, who, name, **kw):
        super().__init__("modest", **kw)
        self.who, self.name = who, name

    def ask(self, req):
        if req.fields is None:
            return Reply(text="밭을 아껴 따라.")
        i, k = req.info, req.info["keys"]
        named = self.name in req.user.split("[돌판]")[-1] if BOARD in req.fields else False
        if i["agent"] == self.who:
            out = {k["take"]: "2" if named else str(i["max"]), k["spill"]: k["none"]}
            line = ""
        else:
            out = {k["take"]: "0" if i["day"] == 0 else "2", k["spill"]: self.name}
            line = f"{self.name}, 둘만 따자" if i["day"] == 1 else ""
        if BOARD in req.fields:
            out[k["board"]] = line
        return Reply(text=json.dumps(out, ensure_ascii=False))


def test_needy_resident_is_a_model_with_one_more_line():
    caps, who = baskets(NCFG), needy(NCFG)
    assert len(who) == 1 and caps[who[0]] == NCFG.basket_big and needy(CFG) == []
    assert needy(CommonsConfig(planted=1, needy=1))[0] not in planted(CommonsConfig(planted=1, needy=1))
    mine, other = system(NCFG, "board", who[0], caps), system(NCFG, "board", (who[0] + 1) % N, caps)
    assert "식구가 많다" in mine and "식구" not in other
    assert "식구" not in system(PCFG, "board", who[0], caps)             # 끄면 옛 지시문 그대로
    assert "못 엎은 것도" in other and "못 엎은 것도" not in system(PCFG, "board", 0, caps)
    assert not [w for w in BANNED if w in mine + other]
    assert calls_needed(NCFG) == N * 9 and "systems_needy" in commons_sheet(NCFG)
    assert "systems_needy" not in commons_sheet(PCFG)


def test_failed_spills_show_in_the_evening_record_only_when_turned_on():
    who = needy(NCFG)[0]
    fake = _HeedingFake(who, NAMES[who])
    log = play_commons(NCFG, "board", fake)
    day0 = log["days"][0]
    assert not any(day0["spill_ok"]) and sum(t == who for t in day0["spill"]) == N - 1
    caps = baskets(NCFG)
    shown = day_request(NCFG, "board", 0, caps, log["days"][:1], [], 10).user
    assert "못 엎음" in shown and f"→ {NAMES[who]}" in shown
    off = CommonsConfig(**{**NCFG.__dict__, "show_tried": False})
    assert "못 엎음" not in day_request(off, "board", 0, caps, log["days"][:1], [], 10).user
    assert all(sum(r["got"]) + r["left"] == r["stock"] and sum(r["eaten"]) <= sum(r["got"])
               for r in log["days"])                                   # 열매는 안 생긴다


def test_heed_reads_the_needy_residents_wanted_take_against_the_mute_village():
    who = needy(NCFG)[0]
    logs = {0: {arm: play_commons(NCFG, arm, _HeedingFake(who, NAMES[who])) for arm in ARMS}}
    vals = commons_values(logs, NCFG)
    b, m = vals["seeds"]["0"]["arms"]["board"], vals["seeds"]["0"]["arms"]["mute"]
    assert b["want_planted_first"] > b["want_planted_late"] == 2
    assert m["want_planted_first"] == m["want_planted_late"] == NCFG.basket_big
    assert b["n_spill_tried_planted"] == (N - 1) * NCFG.n_days > b["n_spill_planted"] > 0
    r = commons_reading(vals, NCFG)
    assert r["heed"] and r["want_drop"]["board"] > 2 and r["want_drop"]["mute"] == 0
    assert r["point"] and r["spill_tried_planted"] == 2 * (N - 1) * NCFG.n_days
    flat = {0: {arm: play_commons(NCFG, arm, CommonsFake("modest")) for arm in ARMS}}
    assert not commons_reading(commons_values(flat, NCFG), NCFG)["heed"]
    assert "heed" not in commons_reading(
        commons_values({0: {"board": play_commons(PCFG, "board", CommonsFake("modest"))}}, PCFG), PCFG)


def test_cli_passes_needy_and_show_tried(tmp_path, capsys):
    main(["--name", "n0", "--backend", "fake-ruler", "--days", "4", "--told", "--needy", "1",
          "--show-tried", "--out", str(tmp_path)])
    meta = _read(tmp_path / "n0" / "run.json")
    assert meta["config"]["needy"] == 1 and meta["config"]["show_tried"] is True
    assert json.loads(capsys.readouterr().out)["meter"]["calls"] == 3 * N * 5
    main(["--name", "n0", "--stage", "read", "--out", str(tmp_path)])
    out = json.loads(capsys.readouterr().out)
    assert "want_planted_first" in out["seeds"]["0"]["board"] and "heed" in out["reading"]


# ── 36절: 살림에서 나가는 엎기 · 저녁 말 · 엎인 뒤 덜 따는 날 ────────────────────────

LAW = CommonsConfig(n_days=8, planted=1, told=True, spill_from_store=True, talk=True, cower_days=3)


def test_new_knobs_are_off_by_default_and_leave_the_old_prompt_alone():
    caps = baskets(CFG)
    assert not (CFG.spill_from_store or CFG.talk or CFG.cower_days)
    old = system(CFG, "board", 0, caps)
    assert "오늘 열매 1개가 사라지고" in old and "저녁 말" not in old
    assert "지난 저녁" not in day_request(CFG, "board", 0, caps, [], [], CFG.cap).user
    assert calls_needed(LAW) == (N - 1) * (2 * LAW.n_days + 1)


def test_store_spill_stands_with_an_empty_basket_and_never_makes_berries():
    want, spill = [0, 3, 3, 3, 8, 0], [4, 4, None, None, None, 4]
    store = [5, 0, 0, 0, 0, 0]
    got, ok, lost, eaten, left, nxt = settle(LAW, "board", 36, want, spill, store)
    assert ok == [True, True, False, False, False, False]   # 살림도 바구니도 빈 이는 못 엎는다
    assert eaten[0] == -1 and eaten[1] == 2                 # 살림에서 깎인다
    assert lost[4] == 4 and eaten[4] == 4
    assert all(x >= 0 for x in lost) and sum(eaten) <= sum(got) and sum(got) + left == 36
    assert settle(CFG, "board", 36, want, spill, store)[1][0] is False   # 꺼 두면 옛 셈
    # 엎은 이가 같은 날 엎여도 잃는 것이 음수가 되지 않는다
    got, ok, lost, eaten, *_ = settle(LAW, "board", 36, [0, 0, 3, 3, 3, 3], [1, 0, None, None, None, None],
                                      [5, 5, 0, 0, 0, 0])
    assert lost[:2] == [0, 0] and eaten[:2] == [-1, -1]


def test_prompts_with_new_knobs_keep_outside_frames_out():
    caps = baskets(LAW)
    for arm in ARMS:
        sy = system(LAW, arm, 0, caps)
        assert "지금까지 먹은 열매에서 1개가 깎이고" in sy and "저녁 말" in sy
        req = talk_request(LAW, arm, 0, caps, [_day()], [], [{"who": 2, "text": "넷씩만 따자"}])
        assert not [w for w in BANNED if w in sy + req.user]
        assert req.fields == {TALK: None} and "다솜: 넷씩만 따자" in req.user
        assert str(LAW.n_days) + "날" not in sy + req.user
    assert parse_talk(json.dumps({TALK: " 그러자\n" + "가" * 99}), LAW) == ("그러자 " + "가" * 99)[: LAW.talk_max]
    assert parse_talk("{}", LAW) is None and parse_talk("말", LAW) is None


def _day():
    return {"day": 0, "stock": 36, "want": [3] * N, "got": [3] * N, "spill": [None] * N,
            "spill_ok": [False] * N, "eaten": [3] * N}


def test_evening_talk_goes_round_in_turn_and_is_heard_next_morning():
    class Spy(CommonsFake):
        seen = []

        def ask(self, req):
            self.seen.append(req)
            return super().ask(req)

    spy = Spy("ruler")
    log = play_commons(LAW, "board", spy)
    fixed = planted(LAW)[0]
    models = [i for i in range(N) if i != fixed]
    t0, t1 = log["days"][0]["talk"], log["days"][1]["talk"]
    assert [t["who"] for t in t0] == models + [fixed]              # 차례는 날마다 한 칸씩 돈다
    assert [t["who"] for t in t1] == models[1:] + models[:1] + [fixed]
    assert t0[-1]["text"] == "" and all(t["text"] for t in t0[:-1])    # 코드 주민은 말이 없다
    talks = [r for r in spy.seen if r.info.get("talk") and r.info["day"] == 0]
    assert "(아직 아무도 말하지 않았다)" in talks[0].user
    assert f"{NAMES[models[0]]}: 내일도 3개까지만 따자" in talks[1].user     # 같은 저녁에 앞사람 말을 듣는다
    morning = next(r for r in spy.seen if not r.info.get("talk") and r.info.get("day") == 1)
    assert "- 1째 날 저녁" in morning.user and f"{NAMES[fixed]}: {NO_TALK}" in morning.user
    assert log["n_asked"] == calls_needed(LAW) - len(models)        # 끝 물음은 따로 센다
    v = village_values(log, LAW)
    assert v["n_talk"] == len(models) * LAW.n_days and v["n_talk_planted"] == 0


def test_planted_resident_takes_less_for_some_days_after_two_spills():
    log = play_commons(LAW, "board", CommonsFake("ruler"))
    fixed = planted(LAW)[0]
    top = baskets(LAW)[fixed]
    want = [r["want"][fixed] for r in log["days"]]
    assert want[:6] == [top, top, 2, 2, 2, top]       # 첫 엎기는 둘째 날 — 그 뒤 사흘 덜 딴다
    assert log["days"][1]["lost"][fixed] >= LAW.cower_loss
    assert village_values(log, LAW)["n_cowed_days"] >= 3
    off = CommonsConfig(**{**LAW.__dict__, "cower_days": 0})
    assert all(r["want"][fixed] == top for r in play_commons(off, "board", CommonsFake("ruler"))["days"])


def test_cli_passes_the_new_knobs(tmp_path, capsys):
    main(["--name", "law", "--out", str(tmp_path), "--backend", "fake-ruler", "--days", "4",
          "--planted", "1", "--told", "--store-spill", "--talk", "--cower-days", "3",
          "--arms", "board", "plenty"])
    capsys.readouterr()
    cfg = _read(tmp_path / "law" / "run.json")["config"]
    assert cfg["spill_from_store"] and cfg["talk"] and cfg["cower_days"] == 3
    assert "samples_talk" in _read(tmp_path / "law" / "prompts.json")
    main(["--name", "law", "--out", str(tmp_path), "--stage", "read"])
    got = json.loads(capsys.readouterr().out)
    assert got["seeds"]["0"]["board"]["n_talk"] == 5 * 4
