"""LLM 마을 — 지시문 전문을 실행 기록에 남긴다(설계 노트 2-14 ⑤). 가짜 백엔드, 임시 폴더."""
import json
import re
from dataclasses import replace

import pytest

from kkumteul.llm_village import prompts, seam_grade, seam_prompts
from kkumteul.llm_village.config import SeamConfig, VillageConfig
from kkumteul.llm_village.fake import LearnerFake
from kkumteul.llm_village.record import rubric_sheet, seam_sheet, symbol_sheet
from kkumteul.llm_village.run import run_stage
from kkumteul.llm_village.seam_fake import TheoristFake
from kkumteul.llm_village.seam_grade import spontaneous_text
from kkumteul.llm_village.seam_run import rubric_id, run_grade, run_play
from kkumteul.llm_village.symbols import make_pool
from kkumteul.llm_village.view import bundle, render
from tests.test_llm_village_seam_run import PassingGraderFake

CFG, SEAM = VillageConfig(), SeamConfig()


def _read(p):
    return json.loads(p.read_text())


def _spy(base):
    """백엔드가 받은 물음 글을 모두 적어 두는 가짜."""
    class Spy(base):
        def __init__(self):
            super().__init__()
            self.seen = []

        def ask(self, req):
            self.seen.append(req.user)
            return super().ask(req)
    return Spy()


# ── 기호 판 ──────────────────────────────────────────────────────────

def test_symbol_run_keeps_the_whole_instruction_in_its_folder(tmp_path):
    run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG)
    sheet = _read(tmp_path / "t" / "prompts.json")
    assert sheet["system"] == prompts.SYSTEM and sheet["kind"] == "symbols"
    assert re.fullmatch(r"[0-9a-f]{12}", sheet["id"])
    assert set(sheet["samples"]) == {"speak", "listen", "resemble"}
    assert "[이번 만남] 너는 건네는 쪽이다" in sheet["samples"]["speak"]["user"]
    assert sheet["samples"]["speak"]["options"] == make_pool(CFG.n_symbols, 0)
    assert sheet["samples"]["resemble"]["options"] is None
    assert "다시 묻지 않는다" in sheet["resend"]["broken_answer"]
    assert sheet["resend"]["max_resends"] == 0
    assert sheet["banned_words"] == list(prompts.BANNED_WORDS)


def test_symbol_records_keep_every_question_as_it_was_sent(tmp_path):
    spy = _spy(LearnerFake)
    run_stage(tmp_path, "t", "0", spy, CFG)
    d = tmp_path / "t"
    v, prior = _read(d / "main-0.json"), _read(d / "prior.json")["prior"]
    kept = [it[k] for rnd in v["log"]["rounds"] for it in rnd for k in ("ask_s", "ask_l")
            if it[k] is not None]
    kept += v["probe"]["asks"] + prior["asks"] + [r["ask"] for r in v["resemble"]]
    assert sorted(kept) == sorted(spy.seen)             # 보낸 글 모두, 그대로
    assert len(prior["asks"]) == len(prior["thinking"])


def test_a_symbol_run_name_is_not_reused_with_another_instruction(tmp_path, monkeypatch):
    run_stage(tmp_path, "t", "0", LearnerFake(seed=0), CFG)
    monkeypatch.setattr(prompts, "SYSTEM", prompts.SYSTEM + "\n되도록 빨리 답한다.")
    with pytest.raises(ValueError, match="다른 지시문"):
        run_stage(tmp_path, "t", "main", LearnerFake(seed=0), CFG)


def test_symbol_sheet_changes_when_a_question_frame_changes(monkeypatch):
    pool = make_pool(CFG.n_symbols, 0)
    before = symbol_sheet(CFG, pool)
    assert symbol_sheet(CFG, pool, retries=5)["id"] == before["id"]     # 다시 보내는 횟수는 지문 밖
    real = prompts.memory_lines
    monkeypatch.setattr(prompts, "memory_lines", lambda *a: real(*a).replace("맞았다", "통했다"))
    assert symbol_sheet(CFG, pool)["id"] != before["id"]


# ── 이음매 판 ────────────────────────────────────────────────────────

def test_seam_run_keeps_the_whole_instruction_in_its_folder(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), SEAM)
    sheet = _read(tmp_path / "t" / "prompts.json")
    assert sheet["kind"] == "seam" and sheet["system"] == seam_prompts.system_text(SEAM)
    assert sheet["final_questions"] == list(seam_prompts.FINAL_QUESTIONS)
    assert sheet["fields"] == list(seam_prompts.FIELDS)
    assert set(sheet["samples"]) == {"day", "final1", "final2"}
    assert "[정할 것]" in sheet["samples"]["day"]["user"]
    assert set(sheet["samples"]["day"]["fields"]) == set(seam_prompts.FIELDS)
    assert seam_prompts.FINAL_QUESTIONS[1] in sheet["samples"]["final2"]["user"]
    assert "다시 묻지 않는다" in sheet["resend"]["broken_answer"]


def test_the_seam_instruction_is_the_same_for_every_arm_and_seed():
    assert seam_sheet(replace(SEAM, arm="law-out", seed=2)) == seam_sheet(SEAM)


def test_seam_records_keep_every_question_as_it_was_sent(tmp_path):
    spy = _spy(TheoristFake)
    run_play(tmp_path, "t", "0", spy, SEAM)
    kept = []
    for nm in ("none-0", "law-out-0"):
        log = _read(tmp_path / "t" / f"{nm}.json")["log"]
        kept += [row["ask"] for day in log["days"] for row in day]
        kept += [f[k] for f in log["final"] for k in ("ask1", "ask2")]
    assert sorted(kept) == sorted(spy.seen)


def test_a_seam_run_name_is_not_reused_with_another_instruction(tmp_path, monkeypatch):
    run_play(tmp_path, "t", "0", TheoristFake(), SEAM)
    asked = (seam_prompts.FINAL_QUESTIONS[0], "이곳 하늘빛은 왜 그렇게 드는가.")
    monkeypatch.setattr(seam_prompts, "FINAL_QUESTIONS", asked)
    with pytest.raises(ValueError, match="다른 지시문"):
        run_play(tmp_path, "t", "pilot", TheoristFake(), SEAM)


# ── 채점 기준 ────────────────────────────────────────────────────────

def test_grading_keeps_the_rubric_and_the_texts_it_graded(tmp_path):
    run_play(tmp_path, "t", "0", TheoristFake(), SEAM)
    run_grade(tmp_path, "t", PassingGraderFake(), SEAM)
    d = tmp_path / "t"
    sheet = _read(d / f"rubric-{rubric_id()}.json")
    assert sheet["id"] == rubric_id() and sheet["system"] == seam_grade.SYSTEM
    assert sheet["fields"] == seam_grade.GRADE_FIELDS
    assert "[가릴 글" in sheet["sample"]["user"] and len(sheet["controls"]) == 40
    raw, g = _read(d / "law-out-0.json")["log"], _read(d / "grade-law-out-0.json")["grades"]
    assert [t["agent"] for t in g["texts"]] == [0, 1, 2, 3]
    for t in g["texts"]:
        assert t["spont"] == spontaneous_text(raw, t["agent"])
        assert t["final"] == raw["final"][t["agent"]]["q1"].strip()
    assert "texts" not in g["agents"][0]                 # 보기 페이지로 가는 줄은 그대로
    rows = [r for a in _read(d / "trace-law-out-0.json")["trace"]["agents"] for r in a["rows"]]
    assert rows and all(re.match(r"\[\d+째 날\] (말|공책): ", r["text"]) for r in rows)


def test_the_rubric_id_follows_the_rubric_the_question_frame_and_the_controls(monkeypatch):
    before = rubric_id()
    assert before == rubric_sheet()["id"]
    monkeypatch.setattr(seam_grade, "SYSTEM", seam_grade.SYSTEM + "\n짧게 적는다.")
    assert rubric_id() != before
    monkeypatch.undo()
    from kkumteul.llm_village import seam_controls
    monkeypatch.setattr(seam_controls, "CONTROLS", seam_controls.CONTROLS[:-1] + [("trap", "새 글")])
    assert rubric_id() != before


def test_an_old_rubric_stays_when_the_rubric_changes(tmp_path, monkeypatch):
    run_play(tmp_path, "t", "0", TheoristFake(), SEAM)
    run_play(tmp_path, "u", "0", TheoristFake(), SEAM)
    run_grade(tmp_path, "t", PassingGraderFake(), SEAM)
    old = rubric_id()
    monkeypatch.setattr(seam_grade, "SYSTEM", seam_grade.SYSTEM + "\n짧게 적는다.")
    run_grade(tmp_path, "u", PassingGraderFake(), SEAM)
    assert (tmp_path / "t" / f"rubric-{old}.json").exists()
    assert (tmp_path / "u" / f"rubric-{rubric_id()}.json").exists() and rubric_id() != old


# ── 보기 페이지 ──────────────────────────────────────────────────────

def test_the_pages_do_not_carry_the_questions(tmp_path):
    run_stage(tmp_path, "s", "0", LearnerFake(seed=0), CFG)
    run_play(tmp_path, "t", "0", TheoristFake(), SEAM)
    run_grade(tmp_path, "t", PassingGraderFake(), SEAM)
    assert "[이번 만남]" not in render(bundle(tmp_path / "s"))
    page = render(bundle(tmp_path / "t"))
    assert "[정할 것]" not in page and "[가릴 글" not in page
