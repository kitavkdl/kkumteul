"""실행 통로 `scripts/llm-call` — 허용 목록 밖의 모듈은 거절하고, 키 값은 출력하지 않는다. 실제 호출 없음."""
import importlib
import os
import re
import shutil
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "llm-call"
KEY = "test-key-not-real-0123456789"


def _allowed():
    text = SCRIPT.read_text(encoding="utf-8")
    return re.search(r"^ALLOWED=\((.*?)\)", text, re.S | re.M).group(1).split()


@pytest.fixture
def stub(tmp_path):
    """스크립트의 복사본과 그 곁 `.venv`의 가짜 파이썬 — 받은 인자와 키를 파일에 적고 끝난다."""
    root = tmp_path / "checkout"
    (root / "scripts").mkdir(parents=True)
    (root / ".venv" / "bin").mkdir(parents=True)
    script = shutil.copy2(SCRIPT, root / "scripts" / "llm-call")
    py = root / ".venv" / "bin" / "python"
    py.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$STUB_OUT/argv"\n'
                  'printf "%s" "${ANTHROPIC_API_KEY-}" > "$STUB_OUT/key"\npwd > "$STUB_OUT/cwd"\n',
                  encoding="utf-8")
    py.chmod(py.stat().st_mode | stat.S_IEXEC)
    envfile = tmp_path / "anthropic.env"
    envfile.write_text(f"# 주석\nOTHER=1; touch {tmp_path}/ran-as-shell\n"
                       f'ANTHROPIC_API_KEY="{KEY}"\n', encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    env.update(KKUMTEUL_LLM_ENV=str(envfile), STUB_OUT=str(tmp_path))

    def call(*args, **more):
        return subprocess.run([str(script), *args], capture_output=True, text=True, timeout=30,
                              cwd=tmp_path, env={**env, **more})
    call.dir, call.root = tmp_path, root
    return call


def test_only_listed_modules_run_and_everything_else_is_refused(stub):
    for bad in ((), ("nope",), ("react",), ("../run",), ("run;spend",), ("run spend",),
                ("-c",), ("spend.x",), ("",), ("kkumteul.llm_village.run",), ("RUN",)):
        got = stub(*bad, "--name", "x")
        assert got.returncode == 2 and not (stub.dir / "argv").exists(), bad
        assert "모듈:" in got.stderr
    assert KEY not in got.stderr + got.stdout


def test_a_listed_module_gets_its_arguments_verbatim_and_the_key_without_printing_it(stub):
    got = stub("react_run", "--name", "a b", "--model", "$(echo x)", "--max-usd", "0.1")
    assert got.returncode == 0 and got.stdout == "" and got.stderr == ""
    assert (stub.dir / "argv").read_text(encoding="utf-8").split("\n")[:-1] == [
        "-m", "kkumteul.llm_village.react_run", "--name", "a b", "--model", "$(echo x)",
        "--max-usd", "0.1"]
    assert (stub.dir / "key").read_text(encoding="utf-8") == KEY
    assert Path((stub.dir / "cwd").read_text(encoding="utf-8").strip()) == stub.root
    assert not (stub.dir / "ran-as-shell").exists()        # 키 파일을 셸로 실행하지 않는다
    kept = stub("spend", ANTHROPIC_API_KEY="already-set")
    assert kept.returncode == 0 and (stub.dir / "key").read_text(encoding="utf-8") == "already-set"
    none = stub("spend", KKUMTEUL_LLM_ENV=str(stub.dir / "missing.env"))
    assert none.returncode == 0 and (stub.dir / "key").read_text(encoding="utf-8") == ""
    # 환경변수로 실행 파일을 바꿀 수 없다 — 다른 것을 가리켜도 곁의 .venv가 돈다
    other = stub.dir / "other"
    other.write_text('#!/bin/sh\ntouch "$STUB_OUT/other-ran"\n', encoding="utf-8")
    other.chmod(0o755)
    (stub.dir / "argv").unlink()
    assert stub("spend", KKUMTEUL_PYTHON=str(other)).returncode == 0
    assert (stub.dir / "argv").exists() and not (stub.dir / "other-ran").exists()


def test_every_listed_module_exists_with_an_entry_point_and_the_script_names_no_local_path():
    allowed = _allowed()
    assert "spend" in allowed and "react_run" in allowed and len(set(allowed)) == len(allowed)
    for name in allowed:
        assert callable(importlib.import_module(f"kkumteul.llm_village.{name}").main), name
    text = SCRIPT.read_text(encoding="utf-8")
    assert "/home/" not in text and "set -x" not in text and "eval" not in text
    assert "KKUMTEUL_PYTHON" not in text
    assert os.access(SCRIPT, os.X_OK)
