"""되감기 판(설계 노트 21절) — 세계는 첫날로 돌아가고 기억 · 공책은 남는다. 실제 호출 없음."""
from dataclasses import replace

from kkumteul.llm_village import seam_fake
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_metrics import rewind_values
from kkumteul.llm_village.seam_prompts import system_text
from kkumteul.llm_village.seam_run import FAKES, main
from kkumteul.llm_village.seam_world import layout, make_sky
from kkumteul.llm_village.run import _read

CFG = SeamConfig(n_days=12, rewind=5)


def test_sky_repeats_the_first_block_and_off_is_the_old_sky():
    sky, plain = make_sky(CFG), make_sky(replace(CFG, rewind=0))
    assert sky[:5] == plain[:5] and plain[5:10] != plain[:5]
    assert all(sky[d] == plain[d % 5] for d in range(12))
    assert system_text(CFG) == system_text(replace(CFG, rewind=0))      # 지시문은 그대로다
    law = make_sky(replace(CFG, arm="law-out"))
    assert all(law[d] == law[d % 5] for d in range(12))


def test_places_and_baskets_go_back_but_days_memory_and_notes_stay():
    fake = getattr(seam_fake, FAKES["fake-settler"])(seed=0)
    log = play_seam_village(CFG, fake)
    starts = layout(CFG)["starts"]
    for d in (5, 10):
        assert [tuple(r["at"]) for r in log["days"][d]] == [tuple(s) for s in starts]
        assert all(r["basket_in"] is None for r in log["days"][d])
        assert f"[오늘] {d + 1}째 날" in log["days"][d][0]["ask"]          # 날 수는 이어 센다
        assert f"- {d}째 날 —" in log["days"][d][0]["ask"]                 # 어제까지의 기억이 남는다
    assert any(r["basket_in"] is not None for r in log["days"][6])
    vals = rewind_values(log)
    assert len(vals) == CFG.n_agents and all(len(v["harvest"]) == 3 for v in vals)
    assert rewind_values(play_seam_village(replace(CFG, rewind=0), fake), period=5)[0]["harvest"]


def test_cli_keeps_rewind_in_the_folder(tmp_path, capsys):
    main(["--name", "r0", "--backend", "fake-settler", "--arms", "none", "--rewind", "10",
          "--out", str(tmp_path)])
    assert _read(tmp_path / "r0" / "run.json")["config"]["rewind"] == 10
    log = _read(tmp_path / "r0" / "none-0.json")["log"]
    assert log["config"]["rewind"] == 10 and len(log["days"]) == 30
    capsys.readouterr()


def test_rewind_once_replays_the_first_block_once_then_goes_on(tmp_path, capsys):
    once = replace(CFG, rewind_once=True)
    sky, plain = make_sky(once), make_sky(replace(CFG, rewind=0))
    assert sky[:5] == plain[:5] and sky[5:10] == plain[:5] and sky[10:] == plain[5:7]
    log = play_seam_village(once, getattr(seam_fake, FAKES["fake-settler"])(seed=0))
    starts = [tuple(s) for s in layout(once)["starts"]]
    assert [tuple(r["at"]) for r in log["days"][5]] == starts
    assert all(r["basket_in"] is None for r in log["days"][5])
    assert any(r["basket_in"] is not None for r in log["days"][10])     # 둘째 되감기는 없다
    assert system_text(once) == system_text(replace(CFG, rewind=0))
    main(["--name", "r1", "--backend", "fake-settler", "--arms", "none", "--rewind", "10",
          "--rewind-once", "--out", str(tmp_path)])
    assert _read(tmp_path / "r1" / "run.json")["config"]["rewind_once"] is True
    capsys.readouterr()
