"""그리는 밭(설계 노트 26절) — 한 밭의 내일 하늘빛을 주민이 돌아가며 고른다. 실제 호출 없음."""
import json
from dataclasses import replace

from kkumteul.llm_village import seam_fake
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.run import _read
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_prompts import BANNED_WORDS, PAINT, system_text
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
