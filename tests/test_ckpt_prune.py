"""ckpt_prune(끝난 판의 중간 체크포인트 지우기) 시험: 끝 체크포인트는 늘 남는다 · done 없으면 안 지운다 · 끝이 안 읽히면 안 지운다 ·
다른 판의 출발점(스크립트 · 보호 목록에 적힌 것)은 남는다 · 지운 목록이 판 폴더에 남는다 · dry-run은 안 지운다.

    python3 -m pytest -q tests/test_ckpt_prune.py
"""
import importlib.util
from pathlib import Path

import numpy as np

_spec = importlib.util.spec_from_file_location("ckpt_prune", Path(__file__).resolve().parent.parent / "scripts" / "ckpt_prune.py")
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)


def make_run(root: Path, name: str = "taste-a", steps=(100, 200, 300), done: bool = True) -> Path:
    run = root / name
    (run / "checkpoints").mkdir(parents=True)
    for st in steps:
        p = run / "checkpoints" / f"ckpt_{st:012d}.npz"
        np.savez(p, alive=np.ones(4, dtype=bool), x=np.arange(8))
        p.with_suffix(".json").write_text('{"step": %d}' % st, encoding="utf-8")
    if done:
        (run / "done").touch()
    return run


def names(run: Path) -> list[str]:
    return sorted(p.name for p in (run / "checkpoints").glob("*.npz"))


def test_prunes_all_but_last_and_logs(tmp_path):
    run = make_run(tmp_path)
    msg, gone = cp.prune(run, [])
    assert names(run) == ["ckpt_000000000300.npz"] and len(gone) == 2 and "지움 2개" in msg
    assert not (run / "checkpoints" / "ckpt_000000000100.json").exists()            # 곁의 json도 같이
    assert (run / "checkpoints" / "ckpt_000000000300.json").exists()
    log = (run / cp.LOG_NAME).read_text(encoding="utf-8").splitlines()
    assert len(log) == 2 and "ckpt_000000000100.npz" in log[0] and "ckpt_000000000200.npz" in log[1]
    assert cp.prune(run, [])[1] == []                                               # 다시 돌려도 더 지울 것 없음


def test_not_done_or_marked_is_untouched(tmp_path):
    run = make_run(tmp_path, done=False)
    msg, gone = cp.prune(run, [])
    assert gone == [] and len(names(run)) == 3 and "done 없음" in msg
    assert len(cp.prune(run, [], force=True)[1]) == 2                               # 손으로 멈춘 판은 --force
    run2 = make_run(tmp_path, "taste-b")
    (run2 / cp.KEEP_MARK).touch()
    assert cp.prune(run2, [])[1] == [] and len(names(run2)) == 3


def test_unreadable_last_checkpoint_blocks_everything(tmp_path):
    run = make_run(tmp_path)
    last = run / "checkpoints" / "ckpt_000000000300.npz"
    data = last.read_bytes()
    last.write_bytes(data[: len(data) // 2])                                        # 잘린 파일
    msg, gone = cp.prune(run, [])
    assert gone == [] and len(names(run)) == 3 and "확인 실패" in msg
    last.write_bytes(data)
    last.with_suffix(".json").unlink()                                              # 곁의 json이 없다
    assert cp.prune(run, [])[1] == [] and len(names(run)) == 3
    last.with_suffix(".json").write_text("{", encoding="utf-8")                     # 깨진 json
    assert cp.prune(run, [])[1] == [] and len(names(run)) == 3
    run3 = make_run(tmp_path, "taste-c")
    np.savez(run3 / "checkpoints" / "ckpt_000000000300.npz", x=np.arange(3))        # alive 칸이 없다
    assert cp.prune(run3, [])[1] == [] and len(names(run3)) == 3


def test_start_points_named_in_scripts_or_keep_list_survive(tmp_path):
    run = make_run(tmp_path)
    sdir = tmp_path / "sh"
    sdir.mkdir()
    (sdir / "launch.sh").write_text('BASE="$R/runs/taste-a/checkpoints/ckpt_000000000100.npz"\n', encoding="utf-8")
    msg, gone = cp.prune(run, [sdir])
    assert names(run) == ["ckpt_000000000100.npz", "ckpt_000000000300.npz"] and len(gone) == 1 and "출발점" in msg
    run2 = make_run(tmp_path, "taste-b")
    (tmp_path / "ckpt-keep.txt").write_text("# 보호 목록\ntaste-b/checkpoints/ckpt_000000000200.npz\ntaste-z\n", encoding="utf-8")
    cp.prune(run2, [])                                                              # 기본 보호 목록 = 판 폴더의 부모/ckpt-keep.txt
    assert names(run2) == ["ckpt_000000000200.npz", "ckpt_000000000300.npz"]
    run3 = make_run(tmp_path, "taste-z")                                            # 이름만 적힌 판은 통째로
    assert cp.prune(run3, [])[1] == [] and len(names(run3)) == 3


def test_dry_run_and_sweep(tmp_path, capsys):
    a, b = make_run(tmp_path, "r1"), make_run(tmp_path, "r2", done=False)
    assert cp.main(["--sweep", str(tmp_path), "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "r1: 지울 것 2개" in out and "r2: done 없음" in out
    assert len(names(a)) == 3 and not (a / cp.LOG_NAME).exists()                    # dry-run은 안 지우고 목록도 안 쓴다
    assert cp.main(["--sweep", str(tmp_path)]) == 0
    assert len(names(a)) == 1 and len(names(b)) == 3
    assert cp.main([str(a)]) == 0 and "중간 체크포인트 없음" in capsys.readouterr().out
