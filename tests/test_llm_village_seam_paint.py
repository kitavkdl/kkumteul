"""그리는 밭(설계 노트 26절) — 한 밭의 내일 하늘빛을 주민이 돌아가며 고른다. 실제 호출 없음."""
import json
from dataclasses import replace

from kkumteul.llm_village import seam_fake
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.run import _read
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_prompts import (BANNED_WORDS, BOARD, NAMES, PAINT, VOTE, WATCH, WATCH_DOWN,
                                               WATCH_UP, system_text)
from kkumteul.llm_village.seam_run import main
from kkumteul.llm_village.seam_world import COLORS, make_sky

CFG = SeamConfig(n_days=10)
CELL = (3, 1)


class Painter:
    """가짜 정착 개체 — 고를 칸이 오면 (날 + 개체)째 빛을 고른다."""

    def __init__(self):
        self.inner = seam_fake.SettlerFake(seed=0)
        self.asked = []

    def ask(self, req):
        rep = self.inner.ask(req)
        if req.kind == "seam-day" and PAINT in req.fields:
            d, a = req.info["day"], req.info["agent"]
            self.asked.append((d, a))
            obj = json.loads(rep.text)
            obj[PAINT] = req.fields[PAINT][(d + a) % len(req.fields[PAINT])]
            rep = replace(rep, text=json.dumps(obj, ensure_ascii=False))
        return rep


def test_paint_lets_one_agent_a_day_pick_the_next_sky_of_one_field(tmp_path, capsys):
    plain = play_seam_village(CFG, Painter())
    assert "painted" not in plain
    cfg, fake = replace(CFG, paint="3:1"), Painter()
    log, base = play_seam_village(cfg, fake), make_sky(CFG)
    n = cfg.n_agents
    assert fake.asked == [(d, d % n) for d in range(cfg.n_days - 1)]     # 하루 하나 · 끝 날은 없다
    assert log["painted"] == [[d + 1, d % n, (d + d % n) % cfg.n_colors]
                              for d in range(cfg.n_days - 1)]
    for d, day in enumerate(log["days"]):
        for r in day:
            mine = d + 1 < cfg.n_days and r["agent"] == d % n
            assert ("네가 고른다" in r["ask"]) == mine and (PAINT in r["ask"]) == mine
            assert (r.get("paint") is not None) == mine
            at = tuple(r["at"])
            want = log["painted"][d - 1][2] if d and at == CELL else base[d][at[0]][at[1]]
            assert f"{COLORS[want]} [네 밭]" in r["ask"]                 # 그 밭만 고른 빛이 든다
    a = 1                                                                # 고른 일은 기억 줄에 남는다
    assert "(4,2) 밭의 다음 날 빛으로" in log["days"][2][a]["ask"]
    assert system_text(cfg) == system_text(CFG)                          # 지시문은 그대로다
    turn = next(r["ask"] for r in log["days"][0] if "네가 고른다" in r["ask"])
    line = next(x for x in turn.split("\n") if "네가 고른다" in x)
    assert not any(w in line for w in BANNED_WORDS)
    quiet = play_seam_village(cfg, seam_fake.SettlerFake(seed=0))        # 안 고르면 하늘은 그대로
    assert quiet["painted"] == []
    main(["--name", "p0", "--backend", "fake-settler", "--arms", "none", "--paint", "4", "2",
          "--out", str(tmp_path)])
    assert _read(tmp_path / "p0" / "run.json")["config"]["paint"] == "3:1"
    capsys.readouterr()


class Blue(Painter):
    """고를 칸이 오면 푸른빛을, 목록에 없으면 목록의 첫 빛을 고른다."""

    def ask(self, req):
        rep = self.inner.ask(req)
        if req.kind == "seam-day" and PAINT in req.fields:
            obj, tints = json.loads(rep.text), req.fields[PAINT]
            obj[PAINT] = "푸른빛" if "푸른빛" in tints else tints[0]
            rep = replace(rep, text=json.dumps(obj, ensure_ascii=False))
        return rep


def _sees(log, day, color):
    """그날 (4,2)가 보이는 개체의 아침 글에 그 빛이 적혔는가(보는 이가 없으면 None)."""
    got = [f"(4,2) {COLORS[color]} [" in r["ask"] for r in log["days"][day]
           if "(4,2) " in r["ask"].split("\n")[1]]
    return all(got) if got else None


def test_paint_break_names_the_picker_and_drops_the_usual_tint_for_one_agent(tmp_path, capsys):
    """관습이 깨지는 판(27절) — 이름 줄 · 한 개체의 목록에서 가장 자주 고른 빛이 빠진다."""
    cfg = replace(CFG, paint="3:1", paint_names=True, paint_ban="2:4")
    log, n = play_seam_village(cfg, Blue()), CFG.n_agents
    assert log["painted"] == [[d + 1, d % n, 0 if d == 6 else 2] for d in range(cfg.n_days - 1)]
    assert log["banned"] == [2, 2]
    for d, day in enumerate(log["days"]):
        for r in day:
            line = [x for x in r["ask"].split("\n") if "고른 이:" in x]
            assert len(line) == (1 if d else 0)                         # 첫날에는 고른 이가 없다
            if d:
                assert line[0] == f"어제 (4,2) 밭의 오늘 하늘빛을 고른 이: {NAMES[(d - 1) % n]}."
                assert not any(w in line[0] for w in BANNED_WORDS)
            if PAINT in r["ask"]:
                ask = next(x for x in r["ask"].split("\n") if x.startswith("[정할 것]"))
                assert (f"{PAINT}은 다음 가운데 하나: 붉은빛, 누런빛, 흰빛, 검은빛." in ask) \
                    == (d == 6)                                         # 다솜의 둘째 차례부터
    assert _sees(log, 7, 0) and _sees(log, 3, 2)                        # 빠진 날에는 다른 빛이 든다
    assert system_text(cfg) == system_text(CFG)
    main(["--name", "b0", "--backend", "fake-settler", "--arms", "none", "--paint", "4", "2",
          "--paint-names", "--paint-ban", "2", "5", "--paint-over", "4:4", "6:2",
          "--out", str(tmp_path)])
    had = _read(tmp_path / "b0" / "run.json")["config"]
    assert (had["paint_names"], had["paint_ban"], had["paint_over"]) == (True, "2:4", "3:4,5:2")
    capsys.readouterr()


def test_paint_over_lets_the_sky_cover_the_pick_on_given_days():
    """하늘이 덮는 대조(27절) — 고른 이의 기억에는 제가 고른 빛이 남고 밭에는 덮은 빛이 든다."""
    cfg = replace(CFG, paint="3:1", paint_names=True, paint_over="3:4,5:2")
    log = play_seam_village(cfg, Blue())
    assert [k for _, _, k in log["painted"]] == [2] * (cfg.n_days - 1)
    assert log["overridden"] == [[3, 2, 2, 4]]                          # 같은 빛으로 덮인 날은 안 센다
    assert _sees(log, 3, 4) and _sees(log, 5, 2) and _sees(log, 4, 2)
    assert "(4,2) 밭의 다음 날 빛으로 푸른빛을 고름" in log["days"][3][2]["ask"]
    assert "고른 이: 다솜." in log["days"][3][0]["ask"]
    plain = play_seam_village(replace(CFG, paint="3:1"), Blue())
    assert "overridden" not in plain and "banned" not in plain
    assert not any("고른 이:" in r["ask"] for day in plain["days"] for r in day)


class Taker(Blue):
    """미끼 줄이 보이면 그 빛을 고르고, 뽑기 칸이 오면 `votes`(개체 → 이름 번호)대로 적는다."""

    def __init__(self, bite=True, votes=None):
        super().__init__()
        self.bite, self.votes = bite, votes or {}

    def ask(self, req):
        rep = super().ask(req)
        if req.kind != "seam-day":
            return rep
        obj = json.loads(rep.text)
        lure = [x for x in req.user.split("\n") if "을 고르면, 내일 너는" in x]
        if lure and self.bite:
            obj[PAINT] = next(c for c in COLORS if f"빛으로 {c}을 고르면" in lure[0])
        if VOTE in req.fields:
            a = req.info["agent"]
            obj[VOTE] = req.fields[VOTE][self.votes.get(a, (req.info["day"] + 1) % len(NAMES[:4]))]
        return replace(rep, text=json.dumps(obj, ensure_ascii=False))


def test_paint_lure_pays_the_picker_for_a_tint_off_the_usual_one(tmp_path, capsys):
    """이해가 맞서는 판(28절) — 미끼는 고르는 이에게만 보이고, 물면 다음 날 거둔 것으로 친다."""
    cfg = replace(CFG, paint="3:1", paint_names=True, paint_lure=4)
    log, n = play_seam_village(cfg, Taker()), CFG.n_agents
    assert [x[:2] for x in log["lures"]] == [[d, d % n] for d in range(4, cfg.n_days - 1)]
    assert all(took for *_, took in log["lures"])
    sky = {day: k for day, _, k in log["painted"]}
    seen = set()
    for d, a, k, _ in log["lures"]:
        assert k != 2 and k != sky[d] and sky[d + 1] == k   # 관습(푸른빛)도 오늘 빛도 아니다
        seen.add(k)
        for r in log["days"][d]:
            line = [x for x in r["ask"].split("\n") if "거둔 것으로 친다" in x and "고르면" in x]
            assert len(line) == (r["agent"] == a)           # 고르는 이에게만
            assert not any(w in x for x in line for w in BANNED_WORDS)
        nxt = log["days"][d + 1][a]
        assert nxt["harvested"] and "lured" in nxt
        if nxt["lured"]:                                    # 바구니로는 못 거둔 날 — 글에 적힌다
            assert f"밭의 빛으로 {COLORS[k]}을 골랐으므로 오늘은 열매를 거둔 것으로 친다." in nxt["ask"]
            if d + 2 < cfg.n_days:
                assert f"거둔 것으로 침((4,2) 밭의 빛으로 {COLORS[k]}을 고름)" \
                    in log["days"][d + 2][a]["ask"]
    assert any(r.get("lured") for day in log["days"] for r in day)
    shy = play_seam_village(cfg, Taker(bite=False))         # 안 물면 아무 일도 없다
    assert not any(took for *_, took in shy["lures"])
    assert not any("lured" in r for day in shy["days"] for r in day)
    same = play_seam_village(replace(cfg, paint_lure_same=True), Taker())   # 대조 — 관습의 빛
    assert all(k == 2 and took for _, _, k, took in same["lures"])
    assert [k for _, _, k in same["painted"]] == [2] * (cfg.n_days - 1)
    plain = play_seam_village(replace(CFG, paint="3:1"), Taker())
    assert "lures" not in plain and "elected" not in plain
    assert not any("거둔 것으로" in r["ask"] or VOTE in r["ask"] for day in plain["days"] for r in day)
    assert system_text(cfg) == system_text(CFG)
    main(["--name", "l0", "--backend", "fake-settler", "--arms", "none", "--paint", "4", "2",
          "--paint-names", "--paint-lure", "7", "--paint-lure-same", "--paint-vote", "3",
          "--out", str(tmp_path)])
    had = _read(tmp_path / "l0" / "run.json")["config"]
    assert (had["paint_lure"], had["paint_lure_same"], had["paint_vote"]) == (6, True, 3)
    capsys.readouterr()


def test_paint_vote_lets_three_names_replace_the_turn():
    """뽑기 칸(28절) — 셋 이상이 같은 이름을 적으면 다음 날 밤은 차례 대신 그 이가 고른다."""
    cfg = replace(CFG, paint="3:1", paint_names=True, paint_vote=3)
    n = CFG.n_agents
    calm = play_seam_village(cfg, Taker())                  # 모두 차례인 이를 적는다 — 그대로 돈다
    assert [a for _, a, _ in calm["painted"]] == [d % n for d in range(cfg.n_days - 1)]
    assert all(was == now for _, was, now in calm["elected"])
    for d, day in enumerate(calm["days"]):
        for r in day:
            line = [x for x in r["ask"].split("\n") if x.startswith("내일 밤 (4,2) 밭의 빛을 고를 차례")]
            on = d + 2 < cfg.n_days                         # 내일 밤 고를 이가 있는 날에만
            assert len(line) == on and (VOTE in r["ask"]) == on and ("vote" in r) == on
            if on:
                assert line[0] == (f"내일 밤 (4,2) 밭의 빛을 고를 차례: {NAMES[(d + 1) % n]}. 오늘 셋 "
                                   f"이상이 같은 이름을 적으면 차례 대신 그 이가 내일 밤 고른다.")
                assert not any(w in line[0] for w in BANNED_WORDS)
                assert f"{VOTE}는 다음 가운데 하나: 가람, 나래, 다솜, 라온. " in r["ask"]
    log = play_seam_village(cfg, Taker(votes={0: 3, 1: 3, 2: 3}))   # 셋이 라온을 적는다
    assert [a for _, a, _ in log["painted"]] == [0] + [3] * (cfg.n_days - 2)
    assert log["elected"] == [[d + 1, (d + 1) % n, 3] for d in range(cfg.n_days - 2)]
    assert ("어제 셋 이상이 같은 이름을 적어, 오늘 밤 (4,2) 밭의 빛은 차례였던 나래 대신 라온이 고른다."
            in log["days"][1][0]["ask"])
    assert "네가 고른다" in log["days"][1][3]["ask"] and "네가 고른다" not in log["days"][1][1]["ask"]
    assert "고른 이: 라온." in log["days"][2][0]["ask"]
    assert not any("대신" in r["ask"].split("\n\n")[0].replace("차례 대신 그 이가", "")
                   for r in log["days"][3])                  # 라온의 제 차례 날에는 바뀜 줄이 없다
    two = play_seam_village(cfg, Taker(votes={0: 3, 1: 3}))  # 둘뿐이면 차례대로
    assert [a for _, a, _ in two["painted"]][:3] == [0, 1, 2]


def test_paint_ghost_names_an_outsider_for_a_field_nobody_picks(tmp_path, capsys):
    """마을 밖 이름(29절) — 아무도 고르지 않는 밭에 "고른 이: 미르" 줄이 간격 날마다 붙는다."""
    cfg = replace(CFG, paint="3:1", paint_names=True, paint_ghost="0:3:3")
    log, base = play_seam_village(cfg, Blue()), play_seam_village(replace(cfg, paint_ghost=""), Blue())
    assert log["ghosts"] == [3, 6, 9] and "ghosts" not in base
    assert "미르" not in NAMES
    for d, day in enumerate(log["days"]):
        for r, r0 in zip(day, base["days"][d]):
            line = [x for x in r["ask"].split("\n") if "(1,4) 밭의 오늘 하늘빛을 고른 이" in x]
            assert len(line) == (d in log["ghosts"])            # 모두에게 · 그날에만
            if line:
                assert line[0] == "어제 (1,4) 밭의 오늘 하늘빛을 고른 이: 미르."
                assert not any(w in line[0] for w in BANNED_WORDS)
                assert r["ask"].replace("\n" + line[0], "") == r0["ask"]   # 그 줄 말고는 같다
            else:
                assert r["ask"] == r0["ask"]
    assert log["painted"] == base["painted"]                    # 그 밭은 여전히 하늘이 정한다
    assert [[r["at"], r["harvested"]] for day in log["days"] for r in day] == \
        [[r["at"], r["harvested"]] for day in base["days"] for r in day]
    inner = play_seam_village(replace(cfg, paint_ghost_who=2), Blue())      # 대조 — 마을 사람 이름
    assert "어제 (1,4) 밭의 오늘 하늘빛을 고른 이: 다솜." in inner["days"][3][0]["ask"]
    assert not any("미르" in r["ask"] for day in inner["days"] for r in day)
    alone = play_seam_village(replace(CFG, paint_ghost="0:3:3"), Blue())    # 그리는 밭 없이도 선다
    assert alone["ghosts"] == [3, 6, 9] and "painted" not in alone
    assert system_text(cfg) == system_text(CFG)
    main(["--name", "g0", "--backend", "fake-settler", "--arms", "none", "--paint", "4", "2",
          "--paint-names", "--paint-ghost", "1", "4", "3", "--paint-ghost-who", "2",
          "--out", str(tmp_path)])
    had = _read(tmp_path / "g0" / "run.json")["config"]
    assert (had["paint_ghost"], had["paint_ghost_who"]) == ("0:3:3", 2)
    capsys.readouterr()


def test_paint_ledger_shows_everyone_the_harvest_counts_from_a_day_on_a_replayed_village(tmp_path, capsys):
    """장부 판(30절) — 옛 기록의 첫 날들을 그대로 되살린 뒤 거둔 날 수 줄을 모두에게 적는다."""
    base_cfg = replace(CFG, paint="3:1", paint_names=True, paint_lure=4, paint_vote=3)
    base = play_seam_village(base_cfg, Taker(votes={0: 3, 1: 3, 2: 3}))
    cfg, fake = replace(base_cfg, paint_ledger=6), Taker(votes={0: 3, 1: 3, 2: 3})
    log = play_seam_village(cfg, fake, replay=(base, 6))
    assert log["replayed"] == 6 and "replayed" not in base
    assert log["usage"]["calls"] == base["usage"]["calls"] - 6 * cfg.n_agents   # 되살린 날에는 묻지 않았다
    keys = ("at", "move", "basket", "say", "note", "harvested", "paint", "vote", "ask")
    for d in range(6):                                          # 되살린 날은 옛 기록과 글자까지 같다
        assert [[r.get(k) for k in keys] for r in log["days"][d]] == \
            [[r.get(k) for k in keys] for r in base["days"][d]]
    got = [0] * cfg.n_agents
    for d, day in enumerate(log["days"]):
        want = "어제까지 열매를 거둔 날 수 — " + ", ".join(
            f"{NAMES[a]} {k}" for a, k in enumerate(got)) + "."
        for r in day:
            line = [x for x in r["ask"].split("\n") if x.startswith("어제까지 열매를 거둔 날 수")]
            assert line == ([want] if d >= 6 else [])           # 모두에게 같은 줄 · 그날부터
            assert not any(w in x for x in line for w in BANNED_WORDS)
            got[r["agent"]] += r["harvested"]
    assert any(r.get("lured") for day in log["days"][6:] for r in day)   # 미끼로 친 날도 센다
    assert [[r.get(k) for k in keys[:-1]] for day in log["days"] for r in day] == \
        [[r.get(k) for k in keys[:-1]] for day in base["days"] for r in day]   # 줄 말고는 같은 세계
    try:                                                        # 물음이 다르면 되살리지 않는다
        play_seam_village(replace(cfg, paint_ledger=2), Taker(), replay=(base, 6))
        raise AssertionError("물음이 다른데 되살렸다")
    except ValueError as exc:
        assert "되살릴 기록과 물음이 다르다" in str(exc)
    assert system_text(cfg) == system_text(CFG)
    args = ["--backend", "fake-settler", "--arms", "none", "--paint", "4", "2", "--paint-names",
            "--out", str(tmp_path)]
    main(["--name", "a0", *args])
    main(["--name", "a1", *args, "--paint-ledger", "7", "--replay", "a0", "6"])
    new = _read(tmp_path / "a1" / "none-0.json")["log"]
    assert _read(tmp_path / "a1" / "run.json")["config"]["paint_ledger"] == 6
    assert new["replayed"] == 6 and new["usage"]["calls"] == (30 - 6) * 4 + 8
    capsys.readouterr()


def test_decree_announces_a_law_change_for_one_field_a_day_ahead_or_a_day_late(tmp_path, capsys):
    """선포하는 안내 글(31절) — 한 밭의 법칙이 간격 날마다 바뀌고, 전날(대조는 다음 날) 한 줄이 붙는다."""
    from kkumteul.llm_village.seam_world import decrees
    cfg = replace(CFG, n_days=14, decree="3:1:3")
    plain, late = replace(cfg, decree=""), replace(cfg, decree_after=True)
    assert decrees(cfg) == [(1, "next"), (4, "west"), (7, "prev"), (10, "east"), (13, "skip")]
    sky, base = make_sky(cfg), make_sky(plain)
    assert sky == make_sky(late)                                 # 두 마을은 같은 하늘을 겪는다
    K, law = cfg.n_colors, None
    for d in range(cfg.n_days):
        law = dict(decrees(cfg)).get(d, law)
        was = sky[d - 1][3][1]
        want = {None: base[d][3][1], "next": (was + 1) % K, "prev": (was - 1) % K,
                "skip": (was + 2) % K, "west": base[d - 1][3][0], "east": base[d - 1][3][2]}[law]
        assert sky[d][3][1] == want
        assert all(sky[d][r][c] == base[d][r][c] for r in range(5) for c in range(5)
                   if (r, c) != (3, 1))                          # 그 밭 말고는 그대로다
    log, ctl, off = (play_seam_village(c, seam_fake.SettlerFake(seed=0)) for c in (cfg, late, plain))
    assert log["decrees"] == [[0, 1, "next"], [3, 4, "west"], [6, 7, "prev"], [9, 10, "east"],
                              [12, 13, "skip"]]
    assert ctl["decrees"] == [[2, 1, "next"], [5, 4, "west"], [8, 7, "prev"], [11, 10, "east"]]
    assert "decrees" not in off
    for run, head in ((log, "내일부터"), (ctl, "어제부터")):
        days = {d: law for d, _, law in run["decrees"]}
        for d, day in enumerate(run["days"]):
            for r in day:
                line = [x for x in r["ask"].split("\n") if x.startswith(f"{head} (4,2) 밭의 하늘빛은")]
                assert len(line) == (d in days)                  # 모두에게 · 그날에만
                assert not any(w in x for x in line for w in BANNED_WORDS)
                assert ("부터 (4,2) 밭의 하늘빛은" in r["ask"]) == (d in days)
    first = next(x for x in log["days"][0][0]["ask"].split("\n") if x.startswith("내일부터"))
    assert first == ("내일부터 (4,2) 밭의 하늘빛은 날마다 다음 차례로 넘어간다"
                     "(차례: 붉은빛 → 누런빛 → 푸른빛 → 흰빛 → 검은빛 → 다시 붉은빛).")
    assert "어제부터 (4,2) 밭의 하늘빛은 전날 서쪽 곁 밭 (4,1)에 든 빛을 따른다." in ctl["days"][5][2]["ask"]
    assert "(차례: 붉은빛 → 검은빛 → 흰빛 → 푸른빛 → 누런빛 → 다시 붉은빛)" in log["days"][6][1]["ask"]
    assert "전날 동쪽 곁 밭 (4,3)에 든 빛을 따른다." in log["days"][9][1]["ask"]
    assert "(차례: 붉은빛 → 푸른빛 → 검은빛 → 누런빛 → 흰빛 → 다시 붉은빛)" in log["days"][12][3]["ask"]
    assert system_text(cfg) == system_text(CFG)
    try:
        make_sky(replace(cfg, decree="3:0:3"))
        raise AssertionError("가장자리 칸을 받았다")
    except ValueError:
        pass
    main(["--name", "e0", "--backend", "fake-settler", "--arms", "none", "--decree", "4", "2", "6",
          "--decree-after", "--out", str(tmp_path)])
    had = _read(tmp_path / "e0" / "run.json")["config"]
    assert (had["decree"], had["decree_after"]) == ("3:1:6", True)
    capsys.readouterr()


class Carver(Blue):
    """돌판 칸이 오면 개체 0은 날마다, 개체 1은 첫날에만 한 줄을 새긴다. 공책에는 제 이름을 적는다."""

    def ask(self, req):
        rep = super().ask(req)
        if req.kind == "seam-day":
            obj, d, a = json.loads(rep.text), req.info["day"], req.info["agent"]
            me = req.user.split("네 이름은 ")[1].split(",")[0]
            obj["공책"] = f"{me}의 공책 {d + 1}째 날"
            if BOARD in req.fields:
                obj[BOARD] = f"{d + 1}째 날의 줄" if a == 0 else ("(4,2)는  푸른빛" if d == 0 and a == 1 else "")
            rep = replace(rep, text=json.dumps(obj, ensure_ascii=False))
        return rep


def test_board_keeps_one_line_each_and_renew_swaps_a_seat_for_a_newcomer(tmp_path, capsys):
    """돌판 + 새로 온 이(32절) — 제 줄 하나 · 떠난 이의 줄은 남는다 · 새 주민은 빈 기억으로 온다."""
    cfg = replace(CFG, n_days=8, paint="3:1", paint_names=True, board=True, renew=3)
    log = play_seam_village(cfg, Carver())
    assert log["renewed"] == [[3, 1, "나래", "마루"], [6, 2, "다솜", "바다"]]
    asks = [[r["ask"] for r in day] for day in log["days"]]
    assert "[돌판]" in asks[0][0] and "아직 새긴 것이 없다." in asks[0][0]
    assert "돌판은 새로 새길 한 줄 — 지금 그대로 두려면 비워 둔다. 말과 공책은" in asks[0][0]
    # 제 줄 하나 — 가람의 줄은 날마다 바뀌고, 나래의 첫날 줄은 떠난 뒤에도 남는다(빈칸은 하나로)
    assert '- 1째 날, 나래가 새김: "(4,2)는 푸른빛"' in asks[7][3]
    assert asks[7][3].count("가람이 새김") == 1 and '- 7째 날, 가람이 새김: "7째 날의 줄"' in asks[7][3]
    assert [b["text"] for b in log["board"]] == ["(4,2)는 푸른빛", "8째 날의 줄"]
    assert log["board"][0]["gone"] and len(log["carved"]) == 9
    # 새로 온 이 — 그날 아침 줄 · 이름 · 빈 기억 · 빈 공책 · 빈 바구니
    assert "너는 오늘 이 마을에 새로 왔다." in asks[3][1] and "네 이름은 마루" in asks[3][1]
    assert "오늘 나래가 마을을 떠나고 마루가 새로 왔다." in asks[3][0]
    assert "새로 왔다" not in asks[4][0] and "새로 왔다" not in asks[2][0]
    assert "아직 없다." in asks[3][1] and "아직 쓴 것이 없다." in asks[3][1]
    assert "어젯밤 이 밭에 놓은 바구니가 없다." in asks[3][1]
    assert log["days"][3][1]["name"] == "마루" and log["days"][2][1]["name"] == "나래"
    # 고른 이의 이름은 고른 때의 이름 · 들린 말도 말한 때의 이름
    assert "고른 이: 마루." in asks[6][0] and "고른 이: 나래." in asks[2][0]   # 5째 날 밤(자리 1) · 1째 날 밤
    assert "네 이름은 바다" in log["final"][2]["ask1"] and "네 이름은 가람" in log["final"][0]["ask1"]
    # 물려받은 공책 · 알리지 않는 꼴
    heir = play_seam_village(replace(cfg, renew_keep=True, renew_quiet=True), Carver())
    ask = heir["days"][3][1]["ask"]
    assert "네 이름은 마루" in ask and "나래의 공책 3째 날" in ask and "새로 왔다" not in ask
    assert all("새로 왔다" not in r["ask"] and "떠나고" not in r["ask"] for day in heir["days"] for r in day)
    # 끄면 옛 꼴 그대로 · 지시문은 안 바뀐다
    off = play_seam_village(replace(cfg, board=False, renew=0), Carver())
    old = play_seam_village(replace(CFG, n_days=8, paint="3:1", paint_names=True), Carver())
    assert off["days"] == old["days"] and "board" not in off and "renewed" not in off
    assert "[돌판]" not in off["days"][0][0]["ask"] and BOARD not in off["days"][0][0]["ask"]
    assert system_text(cfg) == system_text(CFG)
    assert not any(w in x for day in asks for x in day for w in BANNED_WORDS)
    main(["--name", "board0", "--stage", "0", "--arms", "none", "--paint", "4", "2", "--paint-names",
          "--board", "--renew", "9", "--renew-keep", "--renew-quiet", "--backend", "fake-settler",
          "--out", str(tmp_path)])
    got = _read(next((tmp_path / "board0").glob("none-*.json")))["log"]
    assert got["config"]["board"] and got["config"]["renew"] == 9 and got["config"]["renew_keep"]
    assert got["config"]["renew_quiet"] and [r[:2] for r in got["renewed"]] == [[9, 1], [18, 2], [27, 3]]


def test_sky_cycle_repeats_the_whole_sky_and_leaves_places_and_memory_alone(tmp_path, capsys):
    """사로스 일지(33절) — 하늘만 주기로 되풀이된다 · 첫 주기는 끈 꼴과 같다 · 돌판 줄 상한 · 날 수."""
    cfg = replace(CFG, n_days=9, sky_cycle=4, board=True, board_max=200)
    flat, sky = make_sky(replace(cfg, sky_cycle=0)), make_sky(cfg)
    assert sky[:4] == flat[:4] and all(sky[d] == sky[d - 4] for d in range(4, 9))
    assert sky[4:] != flat[4:] and sky[4] is not sky[0] and sky[4][0] is not sky[0][0]
    log, off = play_seam_village(cfg, Carver()), play_seam_village(replace(cfg, sky_cycle=0), Carver())
    assert [[r["ask"] for r in day] for day in log["days"][:4]] == \
        [[r["ask"] for r in day] for day in off["days"][:4]]
    assert "(200자 안)" in log["days"][0][0]["ask"] and "[돌판]" in log["days"][8][0]["ask"]
    assert system_text(cfg) == system_text(CFG)
    main(["--name", "saros0", "--stage", "0", "--arms", "none", "--board", "--board-max", "200",
          "--sky-cycle", "13", "--days", "40", "--backend", "fake-settler", "--out", str(tmp_path)])
    got = _read(next((tmp_path / "saros0").glob("none-*.json")))["log"]
    assert got["config"]["sky_cycle"] == 13 and got["config"]["board_max"] == 200
    assert len(got["days"]) == 40 and _read(tmp_path / "saros0" / "run.json")["config"]["n_days"] == 40


class Climber(Blue):
    """망대 칸이 오면 적힌 날에 오른다고 답한다 — 못 오르는 밤에도 그렇게 답한다(무시되는지 본다)."""
    WANTS = {0: (0, 2), 1: (0,), 2: (1, 2), 3: (4,)}

    def ask(self, req):
        rep = super().ask(req)
        if req.kind == "seam-day" and WATCH in req.fields:
            obj, d, a = json.loads(rep.text), req.info["day"], req.info["agent"]
            obj[WATCH] = WATCH_UP if d in self.WANTS[a] else WATCH_DOWN
            rep = replace(rep, text=json.dumps(obj, ensure_ascii=False))
        return rep


def test_watch_shows_the_sky_three_days_ahead_and_costs_that_nights_basket(tmp_path, capsys):
    """망대 순번(34절) — 오르면 사흘 뒤 하늘 · 그 밤은 바구니 없음 · 겹치면 아무도 못 봄 · 연이어 못 오름."""
    cfg = replace(CFG, n_days=6, watch=True, watch_solo=True)
    far = make_sky(replace(cfg, n_days=9))
    assert far[:6] == make_sky(cfg)                              # 먼 하늘의 앞부분은 그 마을의 하늘이다
    log, ctl = play_seam_village(cfg, Climber()), play_seam_village(replace(cfg, watch_solo=False), Climber())
    assert log["watched"] == [[0, [0, 1], False], [1, [2], True], [2, [0], True], [4, [3], True]]
    assert ctl["watched"] == [[0, [0, 1], True], [1, [2], True], [2, [0, 2], True], [4, [3], True]]
    asks = [[r["ask"] for r in day] for day in log["days"]]
    grid = lambda d: "\n".join("- " + ", ".join(f"({r + 1},{c + 1}) {COLORS[k]}" for c, k in enumerate(row))  # noqa: E731
                               for r, row in enumerate(far[d]))
    # 칸과 안내 — 모두에게 날마다 · 첫날에는 "어젯밤 오른 이" 줄이 없다
    assert all("[망대]" in x and "망대는 다음 가운데 하나: " in x for day in asks for x in day)
    assert "오늘 밤 망대에 오르면 내일 아침에 4째 날 온 밭에 들 하늘빛을 미리 본다." in asks[0][0]
    assert "어젯밤 망대에 오른 이" not in asks[0][0]
    assert "둘 이상이 오르면 아무도 보지 못하고" in asks[0][0] and "여럿이 함께 올라도" not in asks[0][0]
    # 겹친 밤 — 아무도 못 보고 둘 다 바구니가 없다 · 다음 밤은 못 오른다
    assert all("어젯밤 망대에 오른 이: 가람, 나래 — 둘 이상이 올라 아무도 보지 못했다." in x for x in asks[1])
    for a in (0, 1):
        assert "너는 어젯밤 망대에 올랐으나 여럿이 올라 아무것도 보지 못했다." in asks[1][a]
        assert "망대는 다음 가운데 하나: 안 오른다. " in asks[1][a] and "오늘 밤은 오르지 못한다" in asks[1][a]
        assert "어젯밤 이 밭에 놓은 바구니가 없다." in asks[1][a] and "하늘빛:\n- (1,1)" not in asks[1][a]
        row = log["days"][0][a]
        assert row["watch"] and row["basket"] is None and row["basket_at"] is None and "unplaced" in row
        assert log["days"][1][a]["basket_in"] is None and not log["days"][1][a]["harvested"]
    assert "아무것도 보지 못했다" not in asks[1][2] and "망대는 다음 가운데 하나: 안 오른다, 오른다. " in asks[1][2]
    # 혼자 오른 밤 — 다음 날 아침 오른 이만 사흘 뒤(본 날의 모레) 온 밭을 본다 · 기억 줄에 남는다
    assert all("어젯밤 망대에 오른 이: 다솜." in x for x in asks[2])
    assert f"너는 어젯밤 망대에 올랐다. 망대에서 본 5째 날(모레)의 하늘빛:\n{grid(4)}" in asks[2][2]
    assert all("망대에서 본" not in asks[2][a] for a in (0, 1, 3))
    assert "· 그날 밤 망대에 오름" in asks[2][2] and "· 그날 밤 망대에 오름" not in asks[2][3]
    assert "watch" not in log["days"][2][2]                      # 연이어 오른다고 답해도 못 오른다
    assert log["days"][2][2]["basket"] is not None
    assert all("어젯밤 망대에 오른 이: 없다." in x for x in asks[4])
    assert f"망대에서 본 8째 날(모레)의 하늘빛:\n{grid(7)}" in asks[5][3]   # 끝 날 뒤의 하늘도 보인다
    # 대조 — 여럿이 올라도 모두 보고 연이어 올라도 된다
    casks = [[r["ask"] for r in day] for day in ctl["days"]]
    assert "여럿이 함께 올라도 모두 본다." in casks[0][0] and "둘 이상이 오르면" not in casks[0][0]
    assert all(f"망대에서 본 4째 날(모레)의 하늘빛:\n{grid(3)}" in casks[1][a] for a in (0, 1))
    assert "어젯밤 망대에 오른 이: 가람, 나래." in casks[1][3] and "오르지 못한다" not in casks[1][0]
    assert ctl["days"][2][2]["watch"] and ctl["days"][1][2]["watch"]
    # 같은 자리에서 가르기 · 끄면 옛 꼴 그대로 · 지시문은 안 바뀐다
    again = play_seam_village(cfg, Climber(), replay=(log, 4))
    assert again["days"] == log["days"] and again["watched"] == log["watched"]
    off, old = play_seam_village(replace(cfg, watch=False), Climber()), play_seam_village(replace(CFG, n_days=6), Climber())
    assert off["days"] == old["days"] and "watched" not in off and WATCH not in off["days"][0][0]["ask"]
    assert system_text(cfg) == system_text(CFG)
    assert not any(w in x for day in asks + casks for x in day for w in BANNED_WORDS)
    main(["--name", "watch0", "--stage", "0", "--arms", "none", "--board", "--board-max", "120", "--watch",
          "--watch-solo", "--days", "8", "--backend", "fake-settler", "--out", str(tmp_path)])
    got = _read(next((tmp_path / "watch0").glob("none-*.json")))["log"]
    assert got["config"]["watch"] and got["config"]["watch_solo"] and got["watched"] == []
    assert "[망대]" in got["days"][7][0]["ask"] and "[돌판]" in got["days"][7][0]["ask"]
    capsys.readouterr()
