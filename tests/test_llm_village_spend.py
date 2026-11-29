"""LLM 마을 — 누계 장부 시험(임시 폴더, 가짜 백엔드). 모든 실행을 합친 지출 상한을 지키는가."""
import fcntl
import json
import os

import pytest

from kkumteul.llm_village.backend import Reply, Request
from kkumteul.llm_village.config import SeamConfig
from kkumteul.llm_village.run import Budgeted
from kkumteul.llm_village.seam_fake import SettlerFake
from kkumteul.llm_village.seam_run import main as seam_main
from kkumteul.llm_village.seam_run import run_play
from kkumteul.llm_village.spend import SpendCapExceeded, SpendLedger, default_path
from kkumteul.llm_village.spend import main as spend_main

REQ = Request("speak", "s", "u", ["a"], {})


class Pricey:
    """호출 하나에 입력 100만 토큰 — 값이 (1, 0)이면 $1."""

    def __init__(self):
        self.calls = 0

    def ask(self, req):
        self.calls += 1
        return Reply(text="a", in_tokens=1_000_000, out_tokens=0)


def _run_dir(tmp_path, name):
    d = tmp_path / "runs" / name
    d.mkdir(parents=True)
    return d


def _book(tmp_path, cap=100.0):
    return SpendLedger(tmp_path / "out-of-repo" / "spend.json", cap)


def test_a_run_reserves_its_cap_while_open_and_counts_what_it_spent_once_closed(tmp_path):
    book, d = _book(tmp_path), _run_dir(tmp_path, "a")
    book.open_run(d, max_usd=10.0, spent_usd=0.0)
    assert book.total()["counted_usd"] == 10.0 and book.total()["spent_usd"] == 0.0
    book.close_run(d, spent_usd=3.5)
    t = book.total()
    assert t["counted_usd"] == t["spent_usd"] == 3.5 and t["cap_usd"] == 100.0
    assert t["left_usd"] == 96.5


def test_a_run_that_would_pass_the_total_cap_is_refused_and_leaves_no_entry(tmp_path):
    book = _book(tmp_path, cap=20.0)
    a, b = _run_dir(tmp_path, "a"), _run_dir(tmp_path, "b")
    book.open_run(a, 10.0, 0.0)
    book.close_run(a, 9.0)
    with pytest.raises(SpendCapExceeded, match="누계"):
        book.open_run(b, 11.5, 0.0)                 # 9 + 11.5 > 20
    assert len(book.total()["runs"]) == 1
    book.open_run(b, 11.0, 0.0)                     # 9 + 11 = 20 — 딱 맞으면 된다


def test_a_run_still_going_counts_at_its_cap_not_at_what_it_spent_so_far(tmp_path):
    book = _book(tmp_path, cap=20.0)
    a, b = _run_dir(tmp_path, "a"), _run_dir(tmp_path, "b")
    fd = os.open(a, os.O_RDONLY)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)  # a가 돌고 있다(실행 폴더를 잠가 둔다)
    try:
        book.open_run(a, 12.0, 0.0)
        with pytest.raises(SpendCapExceeded):
            book.open_run(b, 9.0, 0.0)              # 12 + 9 > 20
    finally:
        os.close(fd)


def test_opening_the_same_run_again_does_not_count_its_own_spending_twice(tmp_path):
    book, a = _book(tmp_path, cap=20.0), _run_dir(tmp_path, "a")
    book.open_run(a, 18.0, 0.0)
    book.close_run(a, 15.0)
    book.open_run(a, 18.0, 15.0)                    # 상한 18은 이 실행의 누적에 건다
    book.close_run(a, 17.0)
    assert book.total()["spent_usd"] == 17.0


def test_a_run_folder_that_was_wiped_keeps_what_it_had_already_spent(tmp_path):
    book, a = _book(tmp_path, cap=20.0), _run_dir(tmp_path, "a")
    book.open_run(a, 10.0, 0.0)
    book.close_run(a, 8.0)
    book.open_run(a, 10.0, 0.0)                     # 폴더를 지우고 같은 이름으로 다시 — 장부가 0부터다
    assert book.total()["counted_usd"] == 18.0
    book.close_run(a, 2.0)
    assert book.total()["spent_usd"] == 10.0
    with pytest.raises(SpendCapExceeded):
        book.open_run(a, 10.5, 0.0)                 # 지난 것 10 + 10.5 > 20


def test_a_dead_run_whose_folder_was_wiped_counts_as_having_spent_its_whole_cap(tmp_path):
    book, a = _book(tmp_path, cap=100.0), _run_dir(tmp_path, "a")
    backend = Pricey()
    bud = Budgeted(backend, max_usd=50.0, prices=(40.0, 0.0), ledger=a / "ledger.json", spend=book)
    bud.ask(REQ)                                    # $40을 쓰고 닫지 못한 채 죽는다
    os.close(bud._lockfile)
    (a / "ledger.json").unlink()                    # 폴더를 비우고 같은 이름으로 다시
    with pytest.raises(SpendCapExceeded):
        Budgeted(backend, max_usd=50.5, prices=(40.0, 0.0), ledger=a / "ledger.json", spend=book)
    again = Budgeted(backend, max_usd=50.0, prices=(40.0, 0.0), ledger=a / "ledger.json", spend=book)
    assert book.total()["counted_usd"] == 100.0     # 죽은 것 50(상한) + 새것 50
    again.close()
    assert book.total()["spent_usd"] == 50.0


def test_a_dead_run_is_settled_from_the_ledger_in_its_folder(tmp_path):
    book = _book(tmp_path, cap=20.0)
    a, b = _run_dir(tmp_path, "a"), _run_dir(tmp_path, "b")
    book.open_run(a, 15.0, 0.0)                     # 닫지 못하고 죽었다(잠금은 풀려 있다)
    (a / "ledger.json").write_text(json.dumps({"usd": 2.0, "pending_usd": 0.5}))
    book.open_run(b, 17.0, 0.0)                     # 2.5 + 17 ≤ 20
    t = book.total()
    assert t["spent_usd"] == 2.5 and t["counted_usd"] == 19.5


def test_an_open_run_whose_folder_cannot_be_read_stays_at_its_cap(tmp_path):
    book = _book(tmp_path, cap=20.0)
    a, b = _run_dir(tmp_path, "a"), _run_dir(tmp_path, "b")
    book.open_run(a, 15.0, 0.0)
    a.rmdir()
    with pytest.raises(SpendCapExceeded):
        book.open_run(b, 6.0, 0.0)
    assert book.total()["counted_usd"] == 15.0


def test_a_broken_book_stops_everything_instead_of_starting_from_zero(tmp_path):
    book, a = _book(tmp_path), _run_dir(tmp_path, "a")
    book.path.parent.mkdir(parents=True)
    book.path.write_text("{")
    with pytest.raises(ValueError):
        book.open_run(a, 1.0, 0.0)


@pytest.mark.parametrize("cap", [float("nan"), float("inf"), -1.0])
def test_a_total_cap_that_is_not_a_plain_number_is_refused(tmp_path, cap):
    with pytest.raises(ValueError):
        SpendLedger(tmp_path / "s.json", cap)


def test_the_budget_wrapper_refuses_before_any_call_and_lets_go_of_the_run_folder(tmp_path):
    book, a = _book(tmp_path, cap=5.0), _run_dir(tmp_path, "a")
    backend = Pricey()
    with pytest.raises(SpendCapExceeded):
        Budgeted(backend, max_usd=6.0, prices=(1.0, 0.0), ledger=a / "ledger.json", spend=book)
    assert backend.calls == 0
    bud = Budgeted(backend, max_usd=5.0, prices=(1.0, 0.0), ledger=a / "ledger.json", spend=book)
    bud.ask(REQ)
    bud.ask(REQ)
    assert book.total()["counted_usd"] == 5.0       # 돌고 있는 동안은 상한만큼 잡아 둔다
    bud.close()
    bud.close()                                     # 두 번 닫아도 된다
    t = book.total()
    assert t["spent_usd"] == t["counted_usd"] == 2.0
    assert t["runs"][0]["calls"] == 2 and t["runs"][0]["open"] is False


def test_the_budget_wrapper_needs_a_money_cap_and_a_run_ledger_to_join_the_book(tmp_path):
    book, a = _book(tmp_path), _run_dir(tmp_path, "a")
    with pytest.raises(ValueError):
        Budgeted(Pricey(), max_calls=5, ledger=a / "ledger.json", spend=book)
    with pytest.raises(ValueError):
        Budgeted(Pricey(), max_usd=5.0, spend=book)


def test_runs_under_different_names_add_up_in_one_book(tmp_path):
    book, cfg = _book(tmp_path, cap=1.0), SeamConfig(n_days=2)
    kw = dict(cfg=cfg, max_usd=0.6, prices=(1000.0, 0.0), spend=book)   # 가짜는 토큰 0 — 값 0
    run_play(tmp_path, "one", "0", SettlerFake(), **kw)
    assert book.total()["spent_usd"] == 0.0 and not any(r["open"] for r in book.total()["runs"])
    # 값이 나가는 실행 둘 — 둘째는 첫째가 쓴 것 때문에 거절된다
    a, b = _run_dir(tmp_path, "pa"), _run_dir(tmp_path, "pb")
    bud = Budgeted(Pricey(), max_usd=0.6, prices=(0.5, 0.0), ledger=a / "ledger.json", spend=book)
    bud.ask(REQ)
    bud.close()
    with pytest.raises(SpendCapExceeded):
        Budgeted(Pricey(), max_usd=0.6, prices=(0.5, 0.0), ledger=b / "ledger.json", spend=book)


def test_the_cli_always_puts_a_real_model_run_on_the_book(tmp_path, monkeypatch):
    from kkumteul.llm_village import anthropic_backend

    made = []

    class FakeReal(Pricey):
        prices = (1.0, 0.0)

        def __init__(self, model, effort):
            super().__init__()
            made.append(self)

    monkeypatch.setattr(anthropic_backend, "AnthropicBackend", FakeReal)
    path = tmp_path / "book" / "spend.json"
    SpendLedger(path, 100.0).open_run(_run_dir(tmp_path, "old"), 95.0, 95.0)
    SpendLedger(path, 100.0).close_run(tmp_path / "runs" / "old", 95.0)
    argv = ["--name", "t", "--stage", "0", "--backend", "anthropic", "--model", "m",
            "--effort", "low", "--max-calls", "10", "--max-usd", "8", "--out", str(tmp_path / "o"),
            "--spend-ledger", str(path)]
    with pytest.raises(SystemExit) as e:
        seam_main(argv)                             # 95 + 8 > 100
    assert "누계" in str(e.value) and made[0].calls == 0


def test_the_default_book_lives_outside_the_repo(monkeypatch, tmp_path):
    monkeypatch.delenv("KKUMTEUL_LLM_SPEND", raising=False)
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "cfg"))
    assert default_path() == tmp_path / "cfg" / "kkumteul" / "llm_spend.json"
    monkeypatch.setenv("KKUMTEUL_LLM_SPEND", str(tmp_path / "x.json"))
    assert default_path() == tmp_path / "x.json"


def test_the_cli_prints_the_running_total(tmp_path, capsys):
    book, a = _book(tmp_path), _run_dir(tmp_path, "a")
    book.open_run(a, 10.0, 0.0)
    book.close_run(a, 4.25)
    spend_main(["--ledger", str(book.path)])
    out = capsys.readouterr().out
    assert "4.25" in out and "100" in out and str(tmp_path) not in out   # 폴더 이름만 보인다
