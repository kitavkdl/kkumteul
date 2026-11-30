"""LLM 마을 기호 판 — 보기 페이지 시험(가짜 백엔드, 임시 폴더). 실제 모델 호출 없음."""
import json
import re

import pytest

from kkumteul.llm_village.config import JudgeConfig, VillageConfig
from kkumteul.llm_village.fake import LearnerFake
from kkumteul.llm_village.run import run_stage
from kkumteul.llm_village.view import bundle, main, render

CFG = VillageConfig()


@pytest.fixture(scope="module")
def full_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("view-full")
    run_stage(out, "t", "all", LearnerFake(seed=0), CFG)
    return out / "t"


@pytest.fixture(scope="module")
def stage0_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("view-zero")
    run_stage(out, "z", "0", LearnerFake(seed=0), CFG)
    return out / "z"


def _data(html):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    assert m, "자료 묶음 자리가 없다"
    return json.loads(m.group(1))


def test_bundle_of_a_full_run_has_every_village_and_the_fake_flag(full_dir):
    b = bundle(full_dir)
    assert b["name"] == "t" and b["fake"] is True
    assert b["pool"] and len(b["pool"]) == 8 and len(b["objects"]) == 4
    assert [v["name"] for v in b["villages"]] == \
        [f"main-{i}" for i in range(6)] + ["scramble-0", "scramble-1"]
    assert all(len(v["rounds"]) == 60 and len(v["rounds"][0]) == 4 for v in b["villages"])
    assert b["verdict"]["label"] == "마을마다 다른 약속"
    assert len(b["values"]["matrix"]) == 6 and b["values"]["gap"] > 0.3
    assert len(b["prior"]["speak_counts"]) == 4
    assert b["ledger"]["calls"] == 4676


def test_bundle_meetings_match_the_log_field_by_field(full_dir):
    b = bundle(full_dir)
    raw = json.loads((full_dir / "scramble-1.json").read_text())
    it, got = raw["log"]["rounds"][7][2], b["villages"][7]["rounds"][7][2]
    assert b["meeting_keys"] == ["speaker", "listener", "object", "sent", "received",
                                 "picked", "ok", "invalid"]
    assert dict(zip(b["meeting_keys"], got)) == {k: it[k] for k in b["meeting_keys"]}
    main3 = b["villages"][3]
    raw3 = json.loads((full_dir / "main-3.json").read_text())
    assert main3["probe"] == {"speak": raw3["probe"]["speak"],
                              "listen": raw3["probe"]["listen"]}
    assert b["villages"][7]["probe"] is None          # 섞은 판은 탐침이 없다
    assert [r["agent"] for r in main3["resemble"]] == list(range(8))


def test_bundle_success_lines_are_the_judge_numbers(full_dir):
    b = bundle(full_dir)
    for i, v in enumerate(b["villages"][:6]):
        assert len(v["success"]) == 60
        assert len(v["moving"]) == 60 - CFG.final_window + 1
        assert v["moving"][-1] == pytest.approx(b["values"]["finals"][i])
        assert v["final"] == pytest.approx(b["values"]["finals"][i])
    assert b["levels"] == {"chance": 0.25, "stand": JudgeConfig().stand_level,
                           "solid": JudgeConfig().solid_level,
                           "scramble_max": JudgeConfig().scramble_max}


def test_bundle_leaves_out_thinking_and_memories(full_dir):
    text = json.dumps(bundle(full_dir), ensure_ascii=False)
    assert "think" not in text and "memories" not in text


def test_bundle_of_stage0_only_has_one_village_and_no_verdict(stage0_dir):
    b = bundle(stage0_dir)
    assert [v["name"] for v in b["villages"]] == ["main-0"]
    assert b["verdict"] is None and b["values"] is None
    assert b["stage0"]["go_on"] is True and b["stage0"]["main0_final"] == b["villages"][0]["final"]
    assert b["prior"] is not None


def test_bundle_of_a_run_with_nothing_done_yet(tmp_path):
    d = tmp_path / "empty"
    d.mkdir()
    (d / "run.json").write_text(json.dumps(
        {"name": "empty", "config": {"n_agents": 8, "n_objects": 4, "n_symbols": 8,
                                     "n_rounds": 60, "memory_len": 12, "scramble": False,
                                     "seed": 0, "final_window": 10},
         "pool": list("abcdefgh"), "backend": {"backend": "X", "fake": False},
         "n_main": 6, "n_scramble": 2}))
    b = bundle(d)
    assert b["villages"] == [] and b["prior"] is None and b["stage0"] is None
    assert b["fake"] is False and b["ledger"] is None
    assert _data(render(b))["villages"] == []


def test_bundle_refuses_a_folder_that_is_not_a_run(tmp_path):
    with pytest.raises(FileNotFoundError):
        bundle(tmp_path)


def test_render_embeds_the_bundle_whole(full_dir):
    b = bundle(full_dir)
    html = render(b)
    assert _data(html) == json.loads(json.dumps(b))
    assert html.lstrip().lower().startswith("<!doctype html>")
    assert "가짜 모델 — 시연용" in html


def test_render_escapes_closing_tags_inside_the_data(full_dir):
    b = bundle(full_dir)
    evil = "</script><script>window.pwned=1</script><!--   & 끝"
    b["villages"][0]["resemble"][0]["text"] = evil
    html = render(b)
    assert html.count("</script>") == render(bundle(full_dir)).count("</script>")
    assert "<script>window.pwned" not in html
    assert _data(html)["villages"][0]["resemble"][0]["text"] == evil


def test_render_fragment_has_no_document_tags_for_the_page_host(full_dir):
    html = render(bundle(full_dir), fragment=True)
    low = html.lower()
    assert "<!doctype" not in low and "<html" not in low and "<body" not in low \
        and "<head>" not in low
    assert low.lstrip().startswith("<title>")
    assert _data(html)["name"] == "t"


def test_render_never_carries_local_paths(full_dir):
    html = render(bundle(full_dir))
    assert str(full_dir) not in html and str(full_dir.parent) not in html


def test_cli_writes_the_page(stage0_dir, tmp_path, capsys):
    out = tmp_path / "page.html"
    main(["--run", str(stage0_dir), "--out", str(out)])
    d = _data(out.read_text())
    assert d["name"] == "z" and len(d["villages"]) == 1
    assert "page.html" in capsys.readouterr().out


def test_render_refuses_nan_instead_of_writing_a_page_that_cannot_parse(full_dir):
    b = bundle(full_dir)
    b["values"]["gap"] = float("nan")
    with pytest.raises(ValueError):
        render(b)


# ── 맨 앞 요약 문단(배경을 모르는 사람이 읽는 글) ─────────────────────

REAL = {"backend": "anthropic", "model": "claude-haiku-5-5", "effort": "low", "fake": False}


def test_the_page_opens_with_a_plain_summary_of_what_this_is_and_where_it_stands(full_dir):
    b = bundle(full_dir)
    s = b["summary"]
    assert "기호 판" in s and "규범" in s and "첫째" in s         # 무엇을 보려는가(목표 셋 가운데)
    assert "만들어 둔 것" in s and "시연용" in s and "다음" in s    # 만든 것 · 지금 · 다음
    html = render(b)
    assert html.index('id="summary"') < html.index('<header class="head">')


def test_the_summary_of_a_fake_stage0_run_says_no_real_model_was_called(stage0_dir):
    s = bundle(stage0_dir)["summary"]
    assert "진짜 AI는 한 번도 부르지 않았다" in s and "0단계" in s


def test_the_summary_follows_the_run_folder_when_a_real_model_played(tmp_path):
    run_stage(tmp_path, "r", "0", LearnerFake(seed=0), CFG, describe=REAL)
    s = bundle(tmp_path / "r")["summary"]
    assert "시연용" not in s and "claude-haiku-5-5" in s and "0단계" in s
    assert "780번" in s and "본판" in s                           # 부른 수 · 다음 단계
    run_stage(tmp_path, "r", "main", LearnerFake(seed=0), CFG, describe=REAL)
    s = bundle(tmp_path / "r")["summary"]
    assert "마을마다 다른 약속" in s and "0단계 결과" not in s


def test_the_summary_counts_the_villages_done_when_the_main_stage_stopped_midway(tmp_path):
    run_stage(tmp_path, "m", "0", LearnerFake(seed=0), CFG, describe=REAL)
    run_stage(tmp_path, "m", "main", LearnerFake(seed=0), CFG, describe=REAL, max_calls=780 + 1200)
    s = bundle(tmp_path / "m")["summary"]
    assert "마을 3곳(모두 8곳)이 끝났다" in s and "나머지 마을 5곳" in s


# ── 같은 단계를 다른 모델로도 돌렸을 때(주소 하나에 실행 폴더 둘) ─────────────

REAL_B = {"backend": "anthropic", "model": "claude-sonnet-5-5", "effort": "low", "fake": False}


def test_the_summary_adds_one_sentence_for_the_same_stage_run_with_another_model(tmp_path):
    run_stage(tmp_path, "a", "0", LearnerFake(seed=0), CFG, describe=REAL)
    run_stage(tmp_path, "b", "0", LearnerFake(seed=0), CFG, describe=REAL_B)
    plain = bundle(tmp_path / "a")
    both = bundle(tmp_path / "a", also=[tmp_path / "b"])
    s = both["summary"]
    assert "claude-sonnet-5-5" not in plain["summary"]
    assert "다른 AI(claude-sonnet-5-5)로도" in s and "맞혔다" in s
    assert s.index("claude-sonnet-5-5") < s.index("다음 단계")      # 다음 단계 문장 앞에 선다
    # 곁들인 실행은 문장 하나만 보탠다 — 화면의 나머지 자료는 그대로다
    assert {k: v for k, v in both.items() if k != "summary"} == \
           {k: v for k, v in plain.items() if k != "summary"}
    assert bundle(tmp_path / "a", also=[])["summary"] == plain["summary"]


def test_the_summary_keeps_the_other_model_sentence_after_the_verdict(tmp_path):
    """본판까지 끝나 판정이 난 뒤에도 곁들인 실행의 문장이 남는다 — 그쪽의 판정을 적는다."""
    for name, desc in (("a", REAL), ("b", REAL_B)):
        run_stage(tmp_path, name, "0", LearnerFake(seed=0), CFG, describe=desc)
        run_stage(tmp_path, name, "main", LearnerFake(seed=0), CFG, describe=desc)
    plain = bundle(tmp_path / "a")
    s = bundle(tmp_path / "a", also=[tmp_path / "b"])["summary"]
    assert "claude-sonnet-5-5" not in plain["summary"]
    assert "다른 AI(claude-sonnet-5-5)로도" in s and "끝까지" in s
    tail = s[s.index("claude-sonnet-5-5"):]
    assert "마을마다 다른 약속" in tail and "맞혔다" not in tail      # 0단계 값이 아니라 판정
    assert s.index("claude-sonnet-5-5") < s.index("다음 단계")
    # 곁들인 쪽이 0단계까지만 돌았으면 0단계 문장 그대로다
    run_stage(tmp_path, "c", "0", LearnerFake(seed=0), CFG, describe=REAL_B)
    s = bundle(tmp_path / "a", also=[tmp_path / "c"])["summary"]
    assert "같은 시험판을 돌렸다" in s and "맞혔다" in s


def test_also_refuses_a_fake_run_and_a_run_with_no_stage0(tmp_path, stage0_dir):
    run_stage(tmp_path, "a", "0", LearnerFake(seed=0), CFG, describe=REAL)
    with pytest.raises(ValueError):                                 # 흉내 자료를 진짜 곁에 안 적는다
        bundle(tmp_path / "a", also=[stage0_dir])
    (tmp_path / "e").mkdir()
    (tmp_path / "e" / "run.json").write_text(
        (tmp_path / "a" / "run.json").read_text())
    with pytest.raises(ValueError):
        bundle(tmp_path / "a", also=[tmp_path / "e"])


def test_cli_takes_also(tmp_path, capsys):
    run_stage(tmp_path, "a", "0", LearnerFake(seed=0), CFG, describe=REAL)
    run_stage(tmp_path, "b", "0", LearnerFake(seed=0), CFG, describe=REAL_B)
    out = tmp_path / "p.html"
    main(["--run", str(tmp_path / "a"), "--also", str(tmp_path / "b"), "--out", str(out)])
    assert "claude-sonnet-5-5" in _data(out.read_text())["summary"]
