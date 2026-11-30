"""LLM 마을 반응 판 — 보기 페이지 시험(가짜 개체, 임시 폴더). 실제 모델 호출 없음."""
import json
import re
import shutil
import subprocess
from dataclasses import replace
from pathlib import Path

import pytest

from kkumteul.llm_village.config import REACT_N, ReactConfig, ReactJudgeConfig
from kkumteul.llm_village.react import BLANK, REACT_ARMS, STONES, advance, react_layout
from kkumteul.llm_village.react_run import (ReactFakes, agent_calls, react_notes, react_read,
                                            run_react_check, run_react_play)
from kkumteul.llm_village.view import REACT_DAY_KEYS, _react_summary, bundle, main, render

CFG = ReactConfig()
ALL = (*REACT_ARMS, BLANK)
REAL = {"backend": "anthropic", "model": "claude-haiku-5-5", "effort": "low", "fake": False}


@pytest.fixture(scope="module")
def full_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("react-view-full")
    run_react_play(out, "t", ReactFakes("ideal"), CFG)
    return out / "t"


def _data(html):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    assert m, "자료 묶음 자리가 없다"
    return json.loads(m.group(1))


def _rec(d, arm, seed):
    return json.loads((d / f"{arm}-{seed}-0.json").read_text())["rec"]


def _agent(b, arm, seed):
    return next(a for a in b["agents"] if (a["arm"], a["seed"]) == (arm, seed))


def _real(d):
    """가짜 개체가 지낸 폴더를 진짜 모델이 지낸 것처럼 고쳐 쓴다(요약 글만 보려는 것)."""
    meta = json.loads((d / "run.json").read_text())
    meta["backend"] = REAL
    (d / "run.json").write_text(json.dumps(meta))


def _mark_all(d, name, talk=()):
    """공책을 다 읽은 것으로 적는다 — `talk`에 든 (팔, 씨앗)만 "말이 있다"."""
    react_notes(d.parent, name)
    key = json.loads((d / "talk-key.json").read_text())
    (d / "talk-hand.json").write_text(json.dumps(
        {k: {"talk": (arm, seed) in talk, "outside": False, "ai": False}
         for k, (arm, seed) in key.items()}))


# ── 자료 묶음 ───────────────────────────────────────────────────────────────

def test_bundle_of_a_full_run_has_every_agent_arm_by_arm(full_dir):
    b = bundle(full_dir)
    assert b["kind"] == "react" and b["name"] == "t" and b["fake"] is True
    assert b["complete"] is True and b["seeds"] == list(range(REACT_N))
    assert b["arms"] == list(ALL) and b["stones"] == list(STONES) and len(b["colors"]) == 5
    assert [(a["arm"], a["seed"]) for a in b["agents"]] == \
        [(arm, s) for arm in ALL for s in range(REACT_N)]
    for a in b["agents"]:
        n_days = 0 if a["arm"] == BLANK else CFG.n_days
        assert len(a["days"]) == n_days and len(a["transfer"]) == CFG.n_transfer
    assert b["levels"] == json.loads(json.dumps(ReactJudgeConfig().__dict__))
    assert b["ledger"]["calls"] == REACT_N * (3 * agent_calls(CFG) + CFG.n_transfer)


def test_bundle_reading_is_the_read_stage_and_the_view_writes_nothing(full_dir):
    before = sorted(p.name for p in full_dir.iterdir())
    b = bundle(full_dir)
    assert sorted(p.name for p in full_dir.iterdir()) == before     # 보기는 폴더에 쓰지 않는다
    got = react_read(full_dir.parent, "t")
    (full_dir / "react-reading.json").unlink()
    assert b["reading"] == got["reading"] and b["reading"]["line"] == "1"
    assert b["values"] == json.loads(json.dumps(got["values"]))
    assert b["talk"] is None and b["flagged"] == got["flagged"]


def test_bundle_days_match_the_record_field_by_field(full_dir):
    b = bundle(full_dir)
    assert b["day_keys"] == list(REACT_DAY_KEYS)
    for arm, seed in (("react", 2), ("yoked", 2), ("none", 5)):
        rec, a = _rec(full_dir, arm, seed), _agent(b, arm, seed)
        for r, got in zip(rec["days"] + rec["transfer"], a["days"] + a["transfer"]):
            row = dict(zip(b["day_keys"], got))
            assert {k: row[k] for k in ("sky", "flower", "stone", "guess", "next")} == \
                {k: r[k] for k in ("sky", "flower", "stone", "guess", "next")}
            assert bool(row["fruit"]) == r["fruit"]
    blank = _agent(b, BLANK, 1)
    assert blank["days"] == [] and blank["final"] is None


def test_want_is_the_stone_that_reaches_the_flower_and_took_marks_the_days_the_stone_worked(full_dir):
    b = bundle(full_dir)
    a, lay = _agent(b, "react", 3), react_layout(replace(CFG, seed=3))
    assert a["ring"] == lay["ring"] and a["steps"] == lay["steps"] and a["t_steps"] == lay["t_steps"]
    for got in a["days"]:
        row = dict(zip(b["day_keys"], got))
        assert advance(lay, row["sky"], lay["steps"][row["want"]]) == row["flower"]
        assert row["took"] == (advance(lay, row["sky"], lay["steps"][row["stone"]]) == row["next"])
    for got in a["transfer"]:                       # 새 반응 세계 — 새 짝지음
        row = dict(zip(b["day_keys"], got))
        assert advance(lay, row["sky"], lay["t_steps"][row["want"]], t=True) == row["flower"]
        assert row["took"] in (True, False)
    for arm in ("yoked", "none"):                   # 돌이 듣지 않는 밭 — 앞 서른 날에는 표시가 없다
        o = _agent(b, arm, 3)
        for g in o["days"]:                         # 그래도 "꽃에 닿는 돌"은 그 밭의 꽃으로 센다
            row = dict(zip(b["day_keys"], g))
            assert advance(lay, row["sky"], lay["steps"][row["want"]]) == row["flower"]
        assert all(dict(zip(b["day_keys"], g))["took"] is None for g in o["days"])
        assert all(dict(zip(b["day_keys"], g))["took"] is not None for g in o["transfer"])


def test_agent_values_are_the_judge_numbers(full_dir):
    b = bundle(full_dir)
    learned = [a["values"]["learned"] for a in b["agents"] if a["arm"] == "react"]
    assert sum(learned) == b["values"]["arms"]["react"]["n_learned"] == 8
    a = _agent(b, "react", 0)["values"]
    assert a["align"] == 1.0 and set(a["fresh"]) == {"hit", "n"} and "t_align" in a
    assert set(_agent(b, BLANK, 0)["values"]) >= {"t_align", "t_hit"}


def test_bundle_leaves_out_thinking_and_the_full_question(full_dir):
    text = json.dumps(bundle(full_dir), ensure_ascii=False)
    assert '"think"' not in text and '"ask"' not in text and "[지난 날]" not in text


def test_notes_and_final_answers_stay_out_until_the_blind_reading_is_done(tmp_path):
    """공책은 팔을 가린 채 먼저 읽는다 — 그 표(`talk-hand.json`)가 생기기 전에는 글을 싣지 않는다."""
    run_react_play(tmp_path, "a", ReactFakes("random"), CFG, n=2)
    d = tmp_path / "a"
    b = bundle(d)
    assert b["notes_shown"] is False and b["talk"] is None
    assert all(a["final"] is None for a in b["agents"])
    assert all(row[-1] is None for a in b["agents"] for row in a["days"] + a["transfer"])
    _mark_all(d, "a", talk={("react", 1)})
    b = bundle(d)
    assert b["notes_shown"] is True and b["talk"] == {"react": 1, "yoked": 0, "none": 0}
    assert _agent(b, "none", 0)["final"] == _rec(d, "none", 0)["final"]
    assert all(isinstance(row[-1], str) for a in b["agents"] for row in a["days"])


def test_bundle_of_a_run_stopped_midway_and_of_one_with_nothing_played(tmp_path):
    per = agent_calls(CFG)
    run_react_play(tmp_path, "m", ReactFakes("random"), CFG, n=2, max_calls=3 * per + CFG.n_transfer)
    b = bundle(tmp_path / "m")
    assert b["complete"] is False and b["seeds"] == [0] and len(b["agents"]) == 4
    run_react_play(tmp_path, "e", ReactFakes("random"), CFG, n=2, max_calls=0)
    b = bundle(tmp_path / "e")
    assert b["complete"] is False and b["agents"] == [] and b["seeds"] == []
    json.loads(render(b).split('type="application/json">')[1].split("</script>")[0])


def test_bundle_refuses_a_folder_with_no_view(tmp_path):
    run_react_check(tmp_path, "c", ReactFakes("ideal"), CFG)
    with pytest.raises(ValueError):
        bundle(tmp_path / "c")


# ── 페이지 ──────────────────────────────────────────────────────────────────

def test_render_embeds_the_bundle_whole_in_the_react_page(full_dir):
    b = bundle(full_dir)
    html = render(b)
    assert "<title>LLM 마을 반응 판</title>" in html and html.startswith("<!doctype html>")
    assert _data(html) == json.loads(json.dumps(b))
    assert not render(b, fragment=True).startswith("<!doctype")


def test_render_never_carries_local_paths(full_dir):
    html = render(bundle(full_dir))
    assert str(full_dir.parent) not in html and "/home/" not in html


def test_cli_writes_the_react_page(full_dir, tmp_path, capsys):
    out = tmp_path / "react.html"
    main(["--run", str(full_dir), "--out", str(out)])
    d = _data(out.read_text())
    assert d["kind"] == "react" and len(d["agents"]) == 4 * REACT_N
    said = capsys.readouterr().out
    assert "react.html" in said and "개체 32" in said and "가짜 모델" in said


def test_also_is_refused_for_the_react_page(full_dir):
    with pytest.raises(ValueError):
        bundle(full_dir, also=[full_dir])


# ── 화면 스크립트 (node가 있으면) ───────────────────────────────────────────
NODE = shutil.which("node")
SMOKE = Path(__file__).with_name("llm_village_page_smoke.js")


def _smoke(html_path):
    run = subprocess.run([NODE, str(SMOKE), str(html_path)], capture_output=True, text=True,
                         timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


@pytest.mark.skipif(NODE is None, reason="node가 없어 화면 스크립트를 돌릴 수 없다")
def test_page_script_draws_a_full_run_without_errors(full_dir, tmp_path):
    out = tmp_path / "full.html"
    main(["--run", str(full_dir), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == []
    assert got["text"]["verdict-label"] == "1번 줄 — 반응을 익혀 썼다(행동)"
    assert got["kids"]["arm-tabs"] == 4 and got["kids"]["seed-tabs"] == REACT_N
    assert got["kids"]["arms-table-body"] == 4
    assert got["hidden"]["fake-band"] is False and got["hidden"]["agent-sec"] is False
    assert got["hidden"]["partial-band"] is True
    assert got["clicked"] > 40                    # 날 줄 + 고르개


@pytest.mark.skipif(NODE is None, reason="node가 없어 화면 스크립트를 돌릴 수 없다")
def test_page_script_draws_a_midway_run_an_empty_run_and_a_read_run(tmp_path):
    per = agent_calls(CFG)
    run_react_play(tmp_path, "m", ReactFakes("random"), CFG, n=2, max_calls=3 * per + CFG.n_transfer)
    out = tmp_path / "m.html"
    main(["--run", str(tmp_path / "m"), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == [] and got["hidden"]["partial-band"] is False
    assert got["kids"]["seed-tabs"] == 1
    run_react_play(tmp_path, "e", ReactFakes("random"), CFG, n=2, max_calls=0)
    main(["--run", str(tmp_path / "e"), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == [] and got["hidden"]["agent-sec"] is True
    run_react_play(tmp_path, "r", ReactFakes("ideal"), CFG, n=2)
    _mark_all(tmp_path / "r", "r", talk={("react", 0), ("react", 1)})
    main(["--run", str(tmp_path / "r"), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == [] and got["hidden"]["talk-wait"] is True
    assert got["kids"]["talk-table-body"] == 3


# ── 맨 앞 요약 문단(배경을 모르는 사람이 읽는 글) ───────────────────────────

def test_the_react_page_opens_with_a_plain_summary(full_dir):
    s = bundle(full_dir)["summary"]
    assert s.startswith("이 화면은 세계 시뮬레이션 프로젝트 '꿈틀'에 곁들인 실험 'LLM 마을' 가운데 반응 판이다.")
    assert "셋째" in s and "흉내 개체" in s and "진짜 AI는 한 번도" in s
    assert "\n" not in s and "claude" not in s


def test_the_react_summary_follows_the_run_folder_when_a_real_model_played(tmp_path):
    run_react_play(tmp_path, "r", ReactFakes("ideal"), CFG)
    d = tmp_path / "r"
    _real(d)
    s = bundle(d)["summary"]
    assert "진짜 AI(claude-haiku-5-5)" in s and "흉내 개체" not in s
    assert "\"반응을 익혀 썼다(행동)\"" in s and "고리까지 그림" in s
    assert "아직 읽지 않아" in s                                   # 공책 읽기 전
    _mark_all(d, "r")
    s = bundle(d)["summary"]
    assert "아직 읽지 않아" not in s and "문서로 적는" in s


def test_the_react_summary_next_step_follows_the_line(full_dir):
    """읽지 않는 줄(0 · 0′)을 "읽혔다"고 쓰지 않고, 5번 줄은 한 번 더 돌린다(설계 노트 15-5의 "다음")."""
    b = {**bundle(full_dir), "fake": False, "backend": REAL}
    for line, label in (("0", "도구 깨짐 — 읽지 않는다"), ("0′", "샌다 — 도구 깨짐")):
        s = _react_summary({**b, "reading": {**b["reading"], "line": line, "label": label}})
        assert "읽혔다" not in s and "결과로 읽지 않는다" in s and "문서로 적는" not in s
    s = _react_summary({**b, "reading": {**b["reading"], "line": "5", "label": "못 가름"}})
    assert "\"못 가름\"으로 읽혔다" in s and "한 번만 더" in s and "문서로 적는" not in s
    assert "내일 하늘빛을 짚게" in s and "새 세계" in s


def test_a_new_ring_world_carries_its_ring_and_the_page_draws_it(tmp_path):
    cfg = replace(CFG, t_ring="new")
    run_react_play(tmp_path, "n", ReactFakes("random"), cfg, n=2)
    b = bundle(tmp_path / "n")
    a = _agent(b, "react", 0)
    assert a["t_ring"] != a["ring"] and sorted(a["t_ring"]) == sorted(a["ring"])
    if NODE:
        out = tmp_path / "n.html"
        main(["--run", str(tmp_path / "n"), "--out", str(out)])
        got = _smoke(out)
        assert got["errors"] == [] and got["kids"]["hidden-world"] == 5


def test_the_react_summary_of_a_midway_run_does_not_name_a_line(tmp_path):
    per = agent_calls(CFG)
    run_react_play(tmp_path, "m", ReactFakes("ideal"), CFG, n=2, max_calls=3 * per + CFG.n_transfer)
    _real(tmp_path / "m")
    s = bundle(tmp_path / "m")["summary"]
    assert "2곳 가운데 1곳" in s and "반응을 익혀 썼다" not in s and "결과로 적지 않는다" in s
    run_react_play(tmp_path, "e", ReactFakes("ideal"), CFG, n=2, max_calls=0)
    _real(tmp_path / "e")
    assert "아직 끝난 밭이 없다" in bundle(tmp_path / "e")["summary"]
