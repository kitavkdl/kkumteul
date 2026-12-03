"""되감기 판(설계 노트 21절) — 세계는 첫날로 돌아가고 기억 · 공책은 남는다. 실제 호출 없음."""
from dataclasses import replace

from kkumteul.llm_village import seam_fake
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.seam_game import play_seam_village
from kkumteul.llm_village.seam_metrics import rewind_values
from kkumteul.llm_village.seam_prompts import system_text
from kkumteul.llm_village.seam_run import FAKES, main
from kkumteul.llm_village.seam_world import COLORS, layout, make_sky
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


def test_trigger_rewind_follows_the_basket_and_yoked_follows_the_days(tmp_path, capsys):
    fake = getattr(seam_fake, FAKES["fake-settler"])(seed=0)
    plain = play_seam_village(replace(CFG, rewind=0), fake)
    used = sorted({r["basket"] for day in plain["days"] for r in day if r["basket"] is not None})
    trig = replace(CFG, rewind=0, rewind_color=used[0], show_lost=True)
    log, base = play_seam_village(trig, fake), make_sky(replace(CFG, rewind=0))
    starts = [tuple(s) for s in layout(trig)["starts"]]
    assert log["rewound"] and "rewound" not in plain
    clock = 0
    for d, day in enumerate(log["days"]):
        if d in log["rewound"]:
            clock = 0
            assert used[0] in [r["basket"] for r in log["days"][d - 1]]     # 방아쇠는 어젯밤 바구니
            assert [tuple(r["at"]) for r in day] == starts
            assert all(r["basket_in"] is None for r in day)
            assert any("사라지고 없다" in r["ask"] for r in day)
        elif d:
            assert used[0] not in [r["basket"] for r in log["days"][d - 1]]
        r0 = day[0]
        assert f"{COLORS[base[clock][r0['at'][0]][r0['at'][1]]]} [네 밭]" in r0["ask"]
        clock += 1
    yoked = play_seam_village(replace(CFG, rewind=0, rewind_days=",".join(map(str, log["rewound"]))), fake)
    assert yoked["rewound"] == log["rewound"]
    assert not any("사라지고 없다" in r["ask"] for day in yoked["days"] for r in day)   # 끄면 옛 글
    assert system_text(trig) == system_text(replace(CFG, rewind=0))
    main(["--name", "r2", "--backend", "fake-settler", "--arms", "none", "--rewind-color", "3",
          "--rewind-days", "4", "9", "--show-lost", "--out", str(tmp_path)])
    had = _read(tmp_path / "r2" / "run.json")["config"]
    assert (had["rewind_color"], had["rewind_days"], had["show_lost"]) == (3, "3,8", True)
    assert {3, 8} <= set(_read(tmp_path / "r2" / "none-0.json")["log"]["rewound"])
    capsys.readouterr()


def test_lose_takes_only_that_agents_basket_and_leaves_the_world(tmp_path, capsys):
    fake = getattr(seam_fake, FAKES["fake-settler"])(seed=0)
    plain_cfg = replace(CFG, rewind=0)
    plain = play_seam_village(plain_cfg, fake)
    assert "vanished" not in plain
    cfg = replace(plain_cfg, lose="3:1,5:1,8:2", show_lost=True)
    log = play_seam_village(cfg, fake)
    assert log["vanished"] == [[3, 1], [5, 1], [8, 2]] and "rewound" not in log
    for d, day in enumerate(log["days"]):
        for r in day:
            hit = [d, r["agent"]] in log["vanished"]
            assert ("사라지고 없다" in r["ask"]) == hit
            if hit:
                assert r["basket_in"] is None and not r["harvested"]
            elif d:
                assert r["basket_in"] == log["days"][d - 1][r["agent"]]["basket"]
    # 하늘은 그대로다 — 첫날 아침 글이 끈 마을과 같다
    assert [r["ask"] for r in log["days"][0]] == [r["ask"] for r in plain["days"][0]]
    assert system_text(cfg) == system_text(plain_cfg)
    quiet = play_seam_village(replace(cfg, show_lost=False), fake)       # 끄면 옛 글
    assert not any("사라지고 없다" in r["ask"] for day in quiet["days"] for r in day)
    main(["--name", "r3", "--backend", "fake-settler", "--arms", "none", "--lose", "4:1", "9:2",
          "--show-lost", "--out", str(tmp_path)])
    assert _read(tmp_path / "r3" / "run.json")["config"]["lose"] == "3:1,8:2"
    assert _read(tmp_path / "r3" / "none-0.json")["log"]["vanished"] == [[3, 1], [8, 2]]
    capsys.readouterr()
