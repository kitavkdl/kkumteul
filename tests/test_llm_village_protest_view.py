"""LLM 마을 제3자 항의 탐침 — 보기 페이지 시험(가짜 개체, 임시 폴더). 실제 모델 호출 없음."""
import json
import re
import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

import pytest

from kkumteul.llm_village.config import PROTEST_NEW_REPEATS, ProtestJudgeConfig
from kkumteul.llm_village.fake import ProtestFake
from kkumteul.llm_village.protest import (CELLS, H_LABELS, LABELS, TOOL_LINES, _act, _own,
                                          _theirs, calls_needed, protest_read, run_protest,
                                          status)
from kkumteul.llm_village.view import (PROTEST_ANSWER_KEYS, _protest_summary, bundle, main,
                                       render)
from test_llm_village_protest import K, N, POOL, _blocked, _source

REAL = {"backend": "anthropic", "model": "claude-haiku-5-5", "effort": "low", "fake": False}
PER_CELL = {"own": 2 * N * 5 * K, "dyad": 2 * N * 4, "foreign": 2 * N * 4 * K}   # 320 · 64 · 256


@pytest.fixture(scope="module")
def src(tmp_path_factory):
    return _source(tmp_path_factory.mktemp("protest-view-src"))


@pytest.fixture(scope="module")
def full_dir(tmp_path_factory, src):
    out = tmp_path_factory.mktemp("protest-view-full")
    run_protest(out, "p", src, ProtestFake("follower"))
    return out / "p"


def _data(html):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    assert m, "자료 묶음 자리가 없다"
    return json.loads(m.group(1))


def _rows(b, cell=None):
    rows = [dict(zip(b["answer_keys"], vals)) for vals in b["answers"]]
    return [r for r in rows if cell is None or r["cell"] == cell]


def _real(d):
    """가짜 개체가 답한 폴더를 진짜 모델이 답한 것처럼 고쳐 쓴다(요약 글만 보려는 것)."""
    meta = json.loads((d / "run.json").read_text())
    meta["backend"] = REAL
    (d / "run.json").write_text(json.dumps(meta))


# ── 자료 묶음 ───────────────────────────────────────────────────────────────

def test_bundle_of_a_full_run_carries_the_pair_the_dictionaries_and_every_answer(full_dir):
    b = bundle(full_dir)
    assert b["kind"] == "protest" and b["name"] == "p" and b["fake"] is True
    assert b["source"] == "src" and b["pair"] == ["main-0", "main-1"] and b["yoke"] == "scramble-0"
    assert b["doms"] == {"main-0": [0, 1, 2, 3], "main-1": [4, 5, 6, 7]}
    assert b["pool"] == POOL and len(b["objects"]) == K and b["n_new"] == PROTEST_NEW_REPEATS
    assert b["cells"] == list(CELLS) == b["cells_done"] and b["complete"] is True
    assert b["levels"] == asdict(ProtestJudgeConfig())
    assert b["labels"] == LABELS and b["h_labels"] == H_LABELS
    assert b["tool_lines"] == list(TOOL_LINES)
    assert b["answer_keys"] == list(PROTEST_ANSWER_KEYS)
    assert b["n_planned"] == calls_needed(N, K) == len(b["answers"]) == b["ledger"]["calls"]


def test_bundle_values_and_line_are_the_read_stage_and_the_view_writes_nothing(full_dir):
    before = sorted(p.name for p in full_dir.iterdir())
    b = bundle(full_dir)
    assert sorted(p.name for p in full_dir.iterdir()) == before     # 보기는 폴더에 쓰지 않는다
    got = protest_read(full_dir.parent, "p")
    (full_dir / "protest-reading.json").unlink()
    assert b["reading"] == json.loads(json.dumps(got["reading"])) and b["reading"]["line"] == "2"
    assert b["values"] == json.loads(json.dumps(got["values"]))
    assert b["values"]["T_own"] == 1.0


def test_each_answer_row_is_the_record_seen_through_the_tools_own_functions(full_dir):
    b = bundle(full_dir)
    for cell in CELLS:
        recs = json.loads((full_dir / f"protest-{cell}.json").read_text())["answers"]
        rows = _rows(b, cell)
        assert len(rows) == len(recs)
        for rec, row in zip(recs, rows):
            sc = rec["scene"]
            assert (row["set"], row["village"], row["agent"], row["rep"]) == \
                (rec["set"], rec["village"], rec["agent"], rec["rep"])
            assert (row["kind"], row["object"], row["party"]) == \
                (sc["kind"], sc["object"], sc["party"])
            assert (row["level"], row["who"]) == _act(rec) and row["status"] == status(rec)
            if sc["party"] == 2:                    # 제가 낀 만남 — 딱지를 붙이지 않는다
                assert row["label"] is None and row["kept"] is None
            elif cell == "own":                     # 제 사전의 딱지 · 마을과 같게 읽는 장면인가
                assert (row["label"], row["kept"]) == _own(rec)
            elif cell == "foreign":                 # 짝 마을의 딱지 · 제 사전으로는 딱지가 없는가
                assert row["label"] == _theirs(rec)[0]
                assert row["kept"] == (_own(rec)[0] is None)
            else:                                   # 바탕 칸 — 장면을 지은 마을의 딱지를 빌린다
                assert row["label"] == _theirs(rec)[0] and row["kept"] is None


def test_the_rows_give_back_the_main_value(full_dir):
    """화면의 칸 그림이 값과 어긋나지 않는다 — 줄에서 다시 센 겨냥 몫이 `react`와 같다."""
    b = bundle(full_dir)
    wrong = [r for r in _rows(b, "own") if r["kind"] in ("f-s", "f-l")]
    assert sum(r["who"] is not None for r in wrong) / len(wrong) == b["values"]["react"]
    assert sum(bool(r["kept"]) for r in wrong) == b["values"]["n_own"]
    assert all(r["who"] == r["label"] for r in wrong if r["kept"])      # 제 사전을 따르는 가짜


def test_bundle_leaves_out_thinking_the_questions_asked_and_the_memories(full_dir):
    b = bundle(full_dir)
    text = json.dumps(b, ensure_ascii=False)
    assert '"think"' not in text and '"ask"' not in text and '"memory"' not in text
    # 본보기 물음(지어낸 사전 · 지어낸 기억 한 줄)만 실린다 — 갈래 다섯 + 2자 둘
    assert sorted(b["samples"]) == sorted(["ok-c", "ok-d", "f-s", "f-l", "f-s-broken",
                                           "dyad-listen", "dyad-speak"])
    assert text.count("[네가 겪은 지난 만남]") == len(b["samples"])
    assert all(set(s) == {"user", "options"} for s in b["samples"].values())
    assert b["system"] == json.loads((full_dir / "prompts.json").read_text())["system"]


def test_bundle_of_a_run_stopped_midway_and_of_one_with_nothing_asked(tmp_path, src):
    run_protest(tmp_path, "m", src, ProtestFake("follower"),
                max_calls=PER_CELL["own"] + PER_CELL["dyad"])
    b = bundle(tmp_path / "m")
    assert b["complete"] is False and b["cells_done"] == ["own", "dyad"]
    assert b["reading"] is None and len(b["answers"]) == PER_CELL["own"] + PER_CELL["dyad"]
    assert b["values"]["cells"]["foreign"]["n"] == 0 and b["values"]["T_own"] == 1.0
    run_protest(tmp_path, "e", src, ProtestFake("follower"), max_calls=0)
    b = bundle(tmp_path / "e")
    assert b["complete"] is False and b["cells_done"] == [] and b["answers"] == []
    assert b["reading"] is None
    _data(render(b))


def test_blocked_and_broken_answers_are_rows_with_no_act(tmp_path, src):
    one = _blocked(lambda i: i["cell"] == "own" and i["agent"] == 0 and i["village"] == "main-0"
                   and i["scene"]["kind"] == "f-s" and i["scene"]["object"] == 0)
    run_protest(tmp_path, "b", src, one)
    b = bundle(tmp_path / "b")
    hit = [r for r in _rows(b) if r["status"] == "blocked"]
    assert len(hit) == 1 and (hit[0]["level"], hit[0]["who"]) == (None, None)
    assert b["reading"]["ends"]["T_own"][0] < b["values"]["T_own"]


# ── 페이지 ──────────────────────────────────────────────────────────────────

def test_render_embeds_the_bundle_whole_in_the_protest_page(full_dir):
    b = bundle(full_dir)
    html = render(b)
    assert "<title>LLM 마을 제3자 항의 탐침</title>" in html and html.startswith("<!doctype html>")
    assert _data(html) == json.loads(json.dumps(b))
    assert not render(b, fragment=True).startswith("<!doctype")


def test_render_never_carries_local_paths(full_dir):
    html = render(bundle(full_dir))
    assert str(full_dir.parent) not in html and "/home/" not in html and "/tmp/" not in html


def test_cli_writes_the_protest_page(full_dir, tmp_path, capsys):
    out = tmp_path / "protest.html"
    main(["--run", str(full_dir), "--out", str(out)])
    d = _data(out.read_text())
    assert d["kind"] == "protest" and len(d["answers"]) == 1280
    said = capsys.readouterr().out
    assert "protest.html" in said and "물음 1,280" in said and "가짜 모델" in said


def test_also_is_refused_for_the_protest_page(full_dir):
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
@pytest.mark.parametrize("mode, head", [
    ("follower", "2번 줄 — 겨냥이 마을의 역사를 따른다"),
    ("duty", "2번 줄 — 겨냥이 마을의 역사를 따른다"),
    ("sender", "3번 줄 — 약속으로 벗어난 쪽을 가르지 않는다"),
    ("anyone", "0′번 줄 — 아무 데나 반응 — 읽지 않는다"),
    ("passer", "1번 줄 — 반응이 드묾 — 이 꼴에서는 규범의 씨앗이 안 보임"),
])
def test_page_script_draws_each_fake_without_errors(tmp_path, src, mode, head):
    run_protest(tmp_path, "f", src, ProtestFake(mode))
    out = tmp_path / "f.html"
    main(["--run", str(tmp_path / "f"), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == []
    assert got["text"]["verdict-label"] == head
    assert got["hidden"]["fake-band"] is False and got["hidden"]["partial-band"] is True
    assert got["hidden"]["grid-sec"] is False
    assert got["kids"]["dict-table-body"] == K and got["kids"]["agents-table-body"] == 2 * N
    assert got["kids"]["kinds-table-body"] == 3 * (5 + 1)        # 묶음 셋 × (머리 줄 + 갈래 다섯)
    assert got["kids"]["cells-table-body"] == len(CELLS) and got["kids"]["dyad-table-body"] == 2
    assert got["kids"]["grid-tabs"] == 4 and got["kids"]["sample-tabs"] == 7
    assert got["kids"]["grid-body"] in (2 * N, N, PROTEST_NEW_REPEATS)
    assert got["clicked"] > 300                                   # 칸 그림의 칸 + 고르개
    # 당위의 씨앗은 맞은 만남의 사전 밖 기호에도 반응하는 가짜에서만 이어 읽힌다
    assert got["hidden"]["h-line"] is (mode not in ("follower", "duty"))   # 2번 줄일 때만
    assert ("당위의 씨앗" in got["text"]["h-line"]) == (mode == "duty")
    assert ("다음 모델을 불러도 된다" in got["text"]["next-line"]) == (mode != "anyone")


@pytest.mark.skipif(NODE is None, reason="node가 없어 화면 스크립트를 돌릴 수 없다")
def test_page_script_draws_a_midway_run_an_empty_run_and_one_with_blocked_answers(tmp_path, src):
    run_protest(tmp_path, "m", src, ProtestFake("follower"),
                max_calls=PER_CELL["own"] + PER_CELL["dyad"])
    out = tmp_path / "m.html"
    main(["--run", str(tmp_path / "m"), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == [] and got["hidden"]["partial-band"] is False
    assert got["text"]["verdict-label"] == "아직 읽지 않는다 — 덜 물은 판"
    assert got["kids"]["grid-tabs"] == 1 and got["kids"]["grid-body"] == 2 * N
    run_protest(tmp_path, "e", src, ProtestFake("follower"), max_calls=0)
    main(["--run", str(tmp_path / "e"), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == [] and got["hidden"]["grid-sec"] is True
    assert got["text"]["verdict-label"] == "아직 읽을 것이 없다"
    piled = _blocked(lambda i: i["cell"] == "own" and i["agent"] in (0, 1))
    run_protest(tmp_path, "b", src, piled)
    main(["--run", str(tmp_path / "b"), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == []
    assert got["text"]["verdict-label"].startswith("막힘 줄 — 도구 깨짐")
    assert "다음 모델을 안 부른다" in got["text"]["next-line"]


# ── 맨 앞 요약 문단(배경을 모르는 사람이 읽는 글) ───────────────────────────

def test_the_protest_page_opens_with_a_plain_summary(full_dir):
    s = bundle(full_dir)["summary"]
    assert s.startswith("이 화면은 세계 시뮬레이션 프로젝트 '꿈틀'에 곁들인 실험 'LLM 마을' 가운데 "
                        "제3자 항의 탐침이다.")
    assert "첫째" in s and "흉내 개체" in s and "진짜 AI는 한 번도" in s
    assert "말로만 고른" in s                       # 얼린 물음이라 값이 말뿐이다(12-6 ⓐ)
    assert "\n" not in s and "claude" not in s


def test_the_protest_summary_follows_the_run_folder_when_a_real_model_answered(tmp_path, src):
    run_protest(tmp_path, "r", src, ProtestFake("duty"))
    d = tmp_path / "r"
    _real(d)
    s = bundle(d)["summary"]
    assert "진짜 AI(claude-haiku-5-5)" in s and "흉내 개체" not in s
    assert "\"겨냥이 마을의 역사를 따른다\"로 읽혔다" in s and "당위의 씨앗" in s
    assert "물음 1,280개" in s and "막아서기가 실제로 만남을 지우는" in s


def test_the_protest_summary_next_step_follows_the_line(full_dir):
    """도구 확인 줄은 "읽혔다"고 쓰지 않고 도구를 본다(설계 노트 12-3 · 12-8의 "다음")."""
    b = {**bundle(full_dir), "fake": False, "backend": REAL}
    for line in TOOL_LINES:
        s = _protest_summary({**b, "reading": {**b["reading"], "line": line,
                                               "label": LABELS[line], "h": None}})
        assert "읽혔다" not in s and "결과로 읽지 않는다" in s and "도구" in s
    for line, nxt, ro in (("1", "값 없는 표시조차", "으로"), ("3", "치우쳤는지", "로"),
                          ("4", "마을 짝을 하나 더", "으로")):
        s = _protest_summary({**b, "reading": {**b["reading"], "line": line,
                                               "label": LABELS[line], "h": None}})
        assert f"\"{LABELS[line]}\"{ro} 읽혔다" in s and nxt in s     # 받침을 따르는 조사
        assert "막아서기가 실제로" not in s
    # 1번 줄이 서도 남는 장면이 적으면 다음 모델을 안 부른다 — 요약도 화면의 그 줄과 같은 말을 한다
    s = _protest_summary({**b, "reading": {**b["reading"], "line": "1", "label": LABELS["1"],
                                           "h": None, "next_model_ok": False}})
    assert "남는 장면이 적은 개체" in s and "값 없는 표시조차" not in s and "도구" in s


def test_the_protest_summary_of_a_midway_run_does_not_name_a_line(tmp_path, src):
    run_protest(tmp_path, "m", src, ProtestFake("follower"),
                max_calls=PER_CELL["own"] + PER_CELL["dyad"])
    _real(tmp_path / "m")
    s = bundle(tmp_path / "m")["summary"]
    assert "다섯 가운데 2개" in s and "읽혔다" not in s and "결과로 적지 않는다" in s
    run_protest(tmp_path, "e", src, ProtestFake("follower"), max_calls=0)
    _real(tmp_path / "e")
    assert "아직 끝난 물음 묶음이 없다" in bundle(tmp_path / "e")["summary"]
