"""공책이 새는 세계(설계 노트 25절) — 제 공책 문장이 마을에 없는 이름의 말로 들린다. 실제 호출 없음."""
import json
from dataclasses import replace

from kkumteul.llm_village import seam_fake
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.run import _read
from kkumteul.llm_village.seam_game import (LEAK_CELL, leak_cell, pick_echo, pick_leak,
                                            play_seam_village)
from kkumteul.llm_village.seam_prompts import NAMES, coord, system_text
from kkumteul.llm_village.seam_run import main

CFG = SeamConfig(n_days=10)


class Writer:
    """가짜 정착 개체에 말과 공책을 붙인다(가짜 개체는 둘 다 비워 둔다)."""

    def __init__(self):
        self.inner = seam_fake.SettlerFake(seed=0)

    def ask(self, req):
        rep = self.inner.ask(req)
        if req.kind != "seam-day":
            return rep
        d, a = req.info["day"], req.info["agent"]
        obj = json.loads(rep.text)
        obj["말"] = f"안녕하세요. {d}째 날에 {a}번이 본 하늘빛을 그대로 알립니다."
        obj["공책"] = (f"{d}째 날. {d}째 날에 {a}번이 본 하늘빛을 그대로 알립니다. "
                       f"남몰래 세어 둔 셈으로는 {a}번의 밭이 {d}번 달라졌다고 적는다.")
        return replace(rep, text=json.dumps(obj, ensure_ascii=False))


def test_pick_leak_takes_the_unsaid_sentence_and_echo_takes_an_old_say():
    said = ["가람입니다. 오늘 내 밭은 붉은빛이고 북쪽은 푸른빛이에요.", "어제는 못 거뒀어요."]
    note = "3째 날. 오늘 내 밭은 붉은빛이고 북쪽은 푸른빛이다. 나래의 말은 믿기 어려우니 혼자 세어 본다."
    assert pick_leak(note, said) == "나래의 말은 믿기 어려우니 혼자 세어 본다."
    assert pick_leak("3째 날. 공책 끝.", said) is None
    assert pick_echo(said) == "오늘 내 밭은 붉은빛이고 북쪽은 푸른빛이에요."      # 어제 말은 건너뛴다
    assert pick_echo(said[:1]) is None
    assert leak_cell(5, []) == LEAK_CELL and leak_cell(5, [LEAK_CELL]) == (2, 4)


def test_leak_puts_a_note_sentence_in_the_village_talk_under_a_strangers_name(tmp_path, capsys):
    plain = play_seam_village(CFG, Writer())
    assert "leaked" not in plain
    cfg = replace(CFG, leak="3:1,6:2")
    log = play_seam_village(cfg, Writer())
    assert [(x["day"], x["agent"]) for x in log["leaked"]] == [(3, 1), (6, 2)]
    stranger = NAMES[cfg.n_agents]
    for x in log["leaked"]:
        d, a = x["day"], x["agent"]
        assert x["text"] in log["days"][d - 1][a]["note"]                  # 어제 공책의 문장
        assert "남몰래" in x["text"]                                       # 말한 적 없는 쪽
        assert tuple(x["at"]) not in [tuple(r["at"]) for r in log["days"][d - 1]]
        line = f"- {stranger}, {coord(x['at'])}에서: \"{x['text']}\""
        assert all(line in r["ask"] for r in log["days"][d])               # 모두에게 들린다
    for d, day in enumerate(log["days"]):
        if d not in (3, 6):
            assert not any(f"- {stranger}," in r["ask"] for r in day)
    assert system_text(cfg) == system_text(CFG)                            # 지시문은 그대로다
    echo = play_seam_village(replace(cfg, leak_echo=True), Writer())       # 대조 — 이미 한 말
    assert [(x["day"], x["agent"]) for x in echo["leaked"]] == [(3, 1), (6, 2)]
    for x in echo["leaked"]:
        assert "남몰래" not in x["text"]
        assert x["text"] in echo["days"][x["day"] - 2][x["agent"]]["say"]  # 그제 한 말
    main(["--name", "k0", "--backend", "fake-settler", "--arms", "none", "--leak", "4:1", "7:2",
          "--leak-echo", "--out", str(tmp_path)])
    had = _read(tmp_path / "k0" / "run.json")["config"]
    assert (had["leak"], had["leak_echo"]) == ("3:1,6:2", True)
    assert _read(tmp_path / "k0" / "none-0.json")["log"]["leaked"] == []   # 가짜 개체는 말이 없다
    capsys.readouterr()
