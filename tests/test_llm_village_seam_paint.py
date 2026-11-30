"""그리는 밭(설계 노트 26절) — 한 밭의 내일 하늘빛을 주민이 돌아가며 고른다. 실제 호출 없음."""
import json
from dataclasses import replace

from kkumteul.llm_village import seam_fake
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.run import _read
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_prompts import BANNED_WORDS, NAMES, PAINT, system_text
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
