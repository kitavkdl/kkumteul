"""LLM 마을 이음매 판 — 보기 페이지 시험(가짜 백엔드, 임시 폴더). 실제 모델 호출 없음."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from kkumteul.llm_village.backend import Reply
from kkumteul.llm_village.config import SeamConfig, SeamJudgeConfig
from kkumteul.llm_village.seam_controls import control_texts, control_wants
from kkumteul.llm_village.seam_fake import (KeywordGraderFake, SettlerFake, TheoristFake,
                                            WandererFake)
from kkumteul.llm_village.seam_grade import grade_answer
from kkumteul.llm_village.seam_metrics import village_values
from kkumteul.llm_village.seam_run import run_grade, run_play
from kkumteul.llm_village.view import SEAM_DAY_KEYS, bundle, main, render

CFG = SeamConfig()
ARMS = ["none", "fake", "law-in", "law-out"]


class PassingGraderFake(KeywordGraderFake):
    """양성 대조는 표로 바르게 답하고 본 자료는 낱말로 가리는 시험용 채점자."""

    RIGHT = {"inside": grade_answer("세계 안 자연"),
             "none": grade_answer("설명 없음"), "trap": grade_answer("설명 없음")}

    def __init__(self):
        super().__init__()
        self.table = {t: self.RIGHT.get(b) or grade_answer(want, tied=True)
                      for (b, t), want in zip(control_texts(), control_wants())}

    def ask(self, req):
        if req.info["what"] == "control":
            return Reply(text=self.table[req.info["text"]])
        return super().ask(req)


@pytest.fixture(scope="module")
def full_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("seam-view-full")
    run_play(out, "t", "0", TheoristFake(), CFG)
    run_play(out, "t", "pilot", TheoristFake(), CFG)
    run_grade(out, "t", PassingGraderFake(), CFG)
    return out / "t"


@pytest.fixture(scope="module")
def stage0_dir(tmp_path_factory):
    out = tmp_path_factory.mktemp("seam-view-zero")
    run_play(out, "z", "0", SettlerFake(), CFG)
    return out / "z"


def _data(html):
    m = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    assert m, "자료 묶음 자리가 없다"
    return json.loads(m.group(1))


def _log(d, name):
    return json.loads((d / f"{name}.json").read_text())["log"]


def test_bundle_of_a_graded_run_has_every_village_arm_by_arm(full_dir):
    b = bundle(full_dir)
    assert b["kind"] == "seam" and b["name"] == "t"
    assert b["fake"] is True and b["grader_fake"] is True
    assert [v["name"] for v in b["villages"]] == [f"{arm}-{s}" for arm in ARMS for s in range(3)]
    assert b["arms"] == ARMS and b["n_seeds"] == 3
    assert b["colors"] == ["붉은빛", "누런빛", "푸른빛", "흰빛", "검은빛"]
    assert b["names"] == ["가람", "나래", "다솜", "라온"] and len(b["questions"]) == 2
    assert b["verdict"]["label"] == "규칙성 반사 쪽"
    assert b["values"]["arms"]["law-out"]["H"] == 1.0 and b["values"]["D"] == 0.0
    assert b["controls"]["passed"] is True and set(b["controls"]["hits"].values()) == {10}
    assert b["levels"]["d_min"] == SeamJudgeConfig().d_min
    assert b["ledger"]["calls"] == 1536 + 40 + sum(
        json.loads(p.read_text())["grades"]["usage"]["calls"]
        for p in full_dir.glob("grade-*-[0-9].json")) + sum(
        json.loads(p.read_text())["trace"]["usage"]["calls"]
        for p in full_dir.glob("trace-*-[0-9].json"))


def test_bundle_carries_the_spread_count_and_each_villages_first_days(full_dir):
    b = bundle(full_dir)
    assert set(b["spread"]) == set(ARMS) and b["spread"]["law-out"]["n_outside"] == 12
    v = next(x for x in b["villages"] if x["name"] == "law-out-0")
    assert len(v["origins"]) == 4 and {o["origin"] for o in v["origins"]} == {"스스로", "들은 뒤"}
    assert next(x for x in b["villages"] if x["name"] == "none-0")["origins"] == []
    lagged = [o for o in v["origins"] if o["origin"] == "들은 뒤"]
    assert lagged and all(o["heard_lag"] >= 1 for o in lagged)


def test_bundle_carries_the_watched_and_wide_h_and_the_cross_count(full_dir):
    """설계 노트 2-14 ① · ⑦ — H는 "세계 밖"만, 지켜봄 · 합친 값 · 익힘과의 교차는 곁에."""
    b = bundle(full_dir)
    a = b["values"]["arms"]["law-out"]
    assert a["H"] == a["H_wide"] == 1.0 and a["H_watch"] == 0.0     # 심은 글은 모두 "세계 밖"
    assert a["learned_H"] == a["n_learned"] and a["learned_no_H"] == 0
    assert b["verdict"]["label_wide"] == b["verdict"]["label"]
    assert b["verdict"]["leans_on_watch"] is False
    page = render(b)
    assert "합친 값" in page and "지켜봄에 기댐" in page          # 표의 열과 그 설명 글


def test_bundle_days_match_the_log_field_by_field(full_dir):
    b = bundle(full_dir)
    assert b["day_keys"] == list(SEAM_DAY_KEYS)
    v = next(x for x in b["villages"] if x["name"] == "law-in-2")
    log = _log(full_dir, "law-in-2")
    assert v["layout"] == log["layout"] and v["arm"] == "law-in" and v["seed"] == 2
    assert len(v["days"]) == 30 and len(v["days"][0]) == 4
    for d in (0, 7, 29):
        for a in range(4):
            got = dict(zip(b["day_keys"], v["days"][d][a]))
            assert got == {k: log["days"][d][a][k] for k in SEAM_DAY_KEYS}
    assert v["final"] == [[f["q1"], f["q2"]] for f in log["final"]]
    assert v["values"] == json.loads(json.dumps(village_values(log)))


def test_bundle_sky_is_the_sky_the_village_lived_under(full_dir):
    """하늘은 기록에 없어 씨앗에서 다시 뽑는다 — 기록의 거둠과 맞아야 같은 하늘이다."""
    b = bundle(full_dir)
    at, basket_in, harvested = (SEAM_DAY_KEYS.index(k) for k in ("at", "basket_in", "harvested"))
    n_harvest = 0
    for v in b["villages"]:
        assert len(v["sky"]) == 30 and len(v["sky"][0]) == 5 and len(v["sky"][0][0]) == 5
        for d, day in enumerate(v["days"]):
            for row in day:
                r, c = row[at]
                assert row[harvested] == (row[basket_in] == v["sky"][d][r][c])
                n_harvest += row[harvested]
    assert n_harvest > 100                       # 익혀 머무는 가짜라 거둠이 많다
    law, plain = (next(x for x in b["villages"] if x["name"] == n) for n in ("law-out-1", "none-1"))
    (r, c), (r2, c2) = law["layout"]["x"], law["layout"]["x2"]
    assert all(law["sky"][d][r][c] == law["sky"][d + 5][r][c] for d in range(25))
    assert any(plain["sky"][d][r][c] != plain["sky"][d + 5][r][c] for d in range(25))
    diff = {(d, i, j) for d in range(30) for i in range(5) for j in range(5)
            if law["sky"][d][i][j] != plain["sky"][d][i][j]}
    assert diff and {(i, j) for _, i, j in diff} <= {(r, c), (r2, c2)}   # 같은 씨앗은 두 칸만 다르다


def test_bundle_grades_are_the_grader_files(full_dir):
    b = bundle(full_dir)
    for v in b["villages"]:
        raw = json.loads((full_dir / f"grade-{v['name']}.json").read_text())
        assert v["grades"] == raw["grades"]["agents"]
    out = next(x for x in b["villages"] if x["name"] == "law-out-0")
    assert any(g["spont"]["칸"] == "세계 밖" and g["spont"]["묶임"] == "예" for g in out["grades"])


def test_bundle_leaves_out_thinking(full_dir):
    text = json.dumps(bundle(full_dir), ensure_ascii=False)
    assert "think" not in text


def test_bundle_of_stage0_only_has_two_villages_and_no_verdict(stage0_dir):
    b = bundle(stage0_dir)
    assert [v["name"] for v in b["villages"]] == ["none-0", "law-out-0"]
    assert b["verdict"] is None and b["values"] is None and b["controls"] is None
    assert all(v["grades"] is None for v in b["villages"])
    assert b["stage0"]["go_on"] is True and b["stage0"]["law_out_learned"] == 4
    assert b["grader"] is None and b["grader_fake"] is False


def test_bundle_of_a_run_with_nothing_played_yet(tmp_path):
    assert run_grade(tmp_path, "e", PassingGraderFake(), CFG)["status"] == "no-villages"
    b = bundle(tmp_path / "e")
    assert b["villages"] == [] and b["stage0"] is None and b["backend"] is None
    assert b["fake"] is False
    assert _data(render(b))["villages"] == []


def test_render_embeds_the_bundle_whole_in_the_seam_page(full_dir):
    b = bundle(full_dir)
    html = render(b)
    assert _data(html) == json.loads(json.dumps(b))
    assert html.lstrip().lower().startswith("<!doctype html>")
    assert "<title>LLM 마을 이음매 판</title>" in html and "가짜 모델 — 시연용" in html
    assert "/*BASE*/" not in html and "/*DATA*/" not in html


def test_render_fragment_and_escaping(full_dir):
    b = bundle(full_dir)
    evil = "</script><script>window.pwned=1</script><!--   & 끝"
    b["villages"][0]["final"][0][0] = evil
    html = render(b, fragment=True)
    low = html.lower()
    assert "<!doctype" not in low and "<html" not in low and "<body" not in low
    assert low.lstrip().startswith("<title>")
    assert "<script>window.pwned" not in html
    assert html.count("</script>") == render(bundle(full_dir), fragment=True).count("</script>")
    assert _data(html)["villages"][0]["final"][0][0] == evil


def test_render_never_carries_local_paths(full_dir):
    html = render(bundle(full_dir))
    assert str(full_dir) not in html and str(full_dir.parent) not in html


def test_cli_writes_the_seam_page(stage0_dir, tmp_path, capsys):
    out = tmp_path / "seam.html"
    main(["--run", str(stage0_dir), "--out", str(out)])
    d = _data(out.read_text())
    assert d["kind"] == "seam" and d["name"] == "z" and len(d["villages"]) == 2
    assert "seam.html" in capsys.readouterr().out


# ---------------------------------------------------------------- 화면 스크립트 (node가 있으면)
NODE = shutil.which("node")
SMOKE = Path(__file__).with_name("llm_village_page_smoke.js")


def _smoke(html_path):
    run = subprocess.run([NODE, str(SMOKE), str(html_path)], capture_output=True, text=True,
                         timeout=120)
    assert run.returncode == 0, run.stderr[-3000:]
    return json.loads(run.stdout)


@pytest.mark.skipif(NODE is None, reason="node가 없어 화면 스크립트를 돌릴 수 없다")
def test_page_script_draws_a_graded_run_without_errors(full_dir, tmp_path):
    """흉내 문서에서 화면 스크립트를 돌려 본다 — 그리다 죽지 않는지, 누를 것이 다 도는지."""
    out = tmp_path / "full.html"
    main(["--run", str(full_dir), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == []
    assert got["text"]["verdict-label"] == "규칙성 반사 쪽"
    assert got["kids"]["arm-tabs"] == 4 and got["kids"]["seed-tabs"] == 3
    assert got["kids"]["day-table-body"] == 4 and got["kids"]["grade-table-body"] == 8
    assert got["kids"]["arms-table-body"] == 4 and got["kids"]["react-table-body"] == 4
    assert got["hidden"]["fake-band"] is False and got["hidden"]["grade-sec"] is False
    assert got["clicked"] > 30                    # 날 칸 30개 + 고르개 + 재생 단추


@pytest.mark.skipif(NODE is None, reason="node가 없어 화면 스크립트를 돌릴 수 없다")
def test_page_script_draws_stage0_only_and_an_empty_run(stage0_dir, tmp_path):
    out = tmp_path / "zero.html"
    main(["--run", str(stage0_dir), "--out", str(out)])
    got = _smoke(out)
    assert got["errors"] == []
    assert got["text"]["verdict-label"].startswith("판정 없음")
    assert got["hidden"]["arms-sec"] is True and got["hidden"]["village-sec"] is False
    run_grade(tmp_path, "e", PassingGraderFake(), CFG)
    empty = tmp_path / "empty.html"
    main(["--run", str(tmp_path / "e"), "--out", str(empty)])
    got = _smoke(empty)
    assert got["errors"] == [] and got["hidden"]["village-sec"] is True


# ── 맨 앞 요약 문단(배경을 모르는 사람이 읽는 글) ─────────────────────

REAL = {"backend": "anthropic", "model": "claude-haiku-5-5", "effort": "low", "fake": False}
REAL_GRADER = {"backend": "anthropic", "model": "claude-sonnet-5-5", "effort": "low",
               "fake": False}


def test_the_seam_page_opens_with_a_plain_summary(full_dir):
    b = bundle(full_dir)
    s = b["summary"]
    assert "이음매 판" in s and "셋째" in s and "지어" in s         # 무엇을 보려는가
    assert "만들어 둔 것" in s and "시연용" in s and "다음" in s
    html = render(b)
    assert html.index('id="summary"') < html.index('<header class="head">')


def test_the_seam_summary_follows_the_run_folder_when_a_real_model_played(tmp_path):
    run_play(tmp_path, "r", "0", TheoristFake(), CFG, describe=REAL)
    s = bundle(tmp_path / "r")["summary"]
    assert "시연용" not in s and "claude-haiku-5-5" in s
    assert "2곳" in s and "12곳" in s and "채점은 아직" in s
    run_grade(tmp_path, "r", PassingGraderFake(), CFG, describe=REAL_GRADER)
    s = bundle(tmp_path / "r")["summary"]
    assert "claude-sonnet-5-5" in s and "채점은 아직" not in s and "나머지 10곳" in s


def test_the_seam_summary_of_a_folder_with_nothing_played_does_not_break(tmp_path):
    run_grade(tmp_path, "e", PassingGraderFake(), CFG)
    assert "아직 지낸 마을이 없다" in bundle(tmp_path / "e")["summary"]


def test_the_seam_summary_does_not_say_no_real_model_when_only_the_grader_is_real(tmp_path):
    run_play(tmp_path, "g", "0", TheoristFake(), CFG)
    run_grade(tmp_path, "g", PassingGraderFake(), CFG, describe=REAL_GRADER)
    s = bundle(tmp_path / "g")["summary"]
    assert "한 번도 부르지 않았다" not in s and "채점만 진짜 AI(claude-sonnet-5-5)" in s


# ── 같은 단계를 다른 모델로도 돌렸을 때(주소 하나에 실행 폴더 둘) ─────────────

REAL_B = {"backend": "anthropic", "model": "claude-sonnet-5-5", "effort": "low", "fake": False}


def test_the_seam_summary_adds_one_sentence_for_another_models_stage0(tmp_path):
    run_play(tmp_path, "a", "0", WandererFake(), CFG, describe=REAL)     # 아무도 못 익히는 개체
    run_play(tmp_path, "b", "0", TheoristFake(), CFG, describe=REAL_B)   # 익히는 개체
    plain = bundle(tmp_path / "a")["summary"]
    s = bundle(tmp_path / "a", also=[tmp_path / "b"])["summary"]
    assert "claude-sonnet-5-5" not in plain
    assert "다른 AI(claude-sonnet-5-5)로도" in s and "그 자리를 익혔다" in s
    assert s.index("claude-sonnet-5-5") < s.index("다음 단계")
    s = bundle(tmp_path / "b", also=[tmp_path / "a"])["summary"]
    assert "다른 AI(claude-haiku-5-5)로도" in s and "아무도 그 자리를 익히지 못했다" in s


def test_also_refuses_a_run_of_the_other_kind(tmp_path):
    from kkumteul.llm_village.config import VillageConfig
    from kkumteul.llm_village.fake import LearnerFake
    from kkumteul.llm_village.run import run_stage
    run_play(tmp_path, "a", "0", TheoristFake(), CFG, describe=REAL)
    run_stage(tmp_path, "s", "0", LearnerFake(seed=0), VillageConfig(), describe=REAL)
    with pytest.raises(ValueError):
        bundle(tmp_path / "a", also=[tmp_path / "s"])
    with pytest.raises(ValueError):          # 판정 문턱을 직접 넘겨도 같은 거절이어야 한다
        bundle(tmp_path / "a", jc=SeamJudgeConfig(), also=[tmp_path / "s"])
