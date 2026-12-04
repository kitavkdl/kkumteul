"""끝난 판의 중간 체크포인트를 지운다 — 끝 체크포인트 하나(와 다른 판의 출발점으로 쓰이는 것)만 남긴다.

    python scripts/ckpt_prune.py <판 폴더> [--scan <스크립트 폴더>]… [--keep-list <파일>] [--dry-run] [--force]
    python scripts/ckpt_prune.py --sweep <판 폴더들이 든 폴더> [같은 옵션]

지우는 조건(하나라도 어긋나면 그 판에서는 아무것도 안 지운다):
  1. 판이 끝났다 — 판 폴더에 `done` 파일이 있다(판을 띄우는 스크립트가 끝에 만든다). 손으로 멈춘 판은 `--force`.
  2. 끝 체크포인트(스텝이 가장 큰 것)가 읽힌다 — npz의 모든 칸을 끝까지 풀어 본다(CRC) · `alive` 칸이 있다 · 곁의 .json이 읽힌다.
남기는 것:
  - 끝 체크포인트.
  - 다른 판의 출발점: `--scan` 폴더의 *.sh와 보호 목록(`--keep-list` · 기본 <판 폴더의 부모>/ckpt-keep.txt) 어디든
    "<판 이름>/checkpoints/<파일 이름>"이 적혀 있는 체크포인트. 보호 목록에 판 이름만 한 줄로 적으면 그 판은 통째로 안 건드린다.
  - 판 폴더에 `keep-checkpoints` 파일이 있으면 그 판은 통째로 안 건드린다.
지운 것은 판 폴더의 `pruned-checkpoints.txt`에 한 줄씩 남긴다(시각 · 파일 · 크기). kkumteul을 불러오지 않는다(코드 사본 어디서든 돈다).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import zipfile
from pathlib import Path

_NAME = re.compile(r"^ckpt_(\d+)\.npz$")
LOG_NAME = "pruned-checkpoints.txt"
KEEP_MARK = "keep-checkpoints"


def list_checkpoints(ckpt_dir: Path) -> list[tuple[int, Path]]:
    out = []
    if ckpt_dir.is_dir():
        for p in ckpt_dir.iterdir():
            m = _NAME.match(p.name)
            if m:
                out.append((int(m.group(1)), p))
    return sorted(out)


def readable(path: Path) -> str:
    """끝 체크포인트가 읽히면 "" · 아니면 까닭."""
    try:
        with zipfile.ZipFile(path) as z:
            if "alive.npy" not in z.namelist():
                return "alive 칸이 없다"
            bad = z.testzip()                    # 모든 칸을 끝까지 풀어 CRC를 본다
            if bad is not None:
                return f"깨진 칸 {bad}"
    except Exception as e:                       # 잘린 파일 · zip 아님
        return f"npz를 못 연다({type(e).__name__})"
    side = path.with_suffix(".json")
    if not side.exists():
        return "곁의 .json이 없다"
    try:
        json.loads(side.read_text(encoding="utf-8"))
    except Exception as e:
        return f".json을 못 읽는다({type(e).__name__})"
    return ""


def reference_text(scan: list[Path], keep_list: Path | None) -> tuple[str, set[str]]:
    """(스크립트 · 보호 목록의 글 전체, 보호 목록에 이름만 적힌 판들)."""
    chunks: list[str] = []
    whole: set[str] = set()
    for d in scan:
        if d.is_dir():
            for p in sorted(d.glob("*.sh")):
                try:
                    chunks.append(p.read_text(encoding="utf-8", errors="replace"))
                except OSError:
                    pass
    if keep_list is not None and keep_list.exists():
        for line in keep_list.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            chunks.append(line)
            if "/" not in line:
                whole.add(line)
    return "\n".join(chunks), whole


def prune(run: Path, scan: list[Path], keep_list: Path | None = None, dry: bool = False, force: bool = False) -> tuple[str, list[Path]]:
    """(한 줄 요약, 지운(또는 지울) 경로들)."""
    run = run.resolve()
    cdir = run / "checkpoints"
    c = list_checkpoints(cdir)
    if len(c) <= 1:
        return f"{run.name}: 중간 체크포인트 없음({len(c)}개)", []
    if (run / KEEP_MARK).exists():
        return f"{run.name}: {KEEP_MARK} 표지 — 안 건드림", []
    if not force and not (run / "done").exists():
        return f"{run.name}: done 없음(아직 안 끝남) — 안 건드림", []
    if keep_list is None:
        keep_list = run.parent / "ckpt-keep.txt"
    text, whole = reference_text(scan, keep_list)
    if run.name in whole:
        return f"{run.name}: 보호 목록의 판 — 안 건드림", []
    last = c[-1][1]
    why = readable(last)
    if why:
        return f"{run.name}: 끝 체크포인트 {last.name} 확인 실패({why}) — 안 지움", []
    victims, kept = [], []
    for _, p in c[:-1]:
        if f"{run.name}/checkpoints/{p.name}" in text:
            kept.append(p.name)
        else:
            victims.append(p)
    freed = 0
    lines = []
    for p in victims:
        side = p.with_suffix(".json")
        size = p.stat().st_size + (side.stat().st_size if side.exists() else 0)
        freed += size
        lines.append(f"{time.strftime('%Y-%m-%d %H:%M:%S')}\t{p.name}\t{size}\t끝 체크포인트 {last.name} 확인 뒤 지움")
        if not dry:
            p.unlink()
            side.unlink(missing_ok=True)
    if lines and not dry:
        with open(run / LOG_NAME, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    msg = f"{run.name}: {'지울 것' if dry else '지움'} {len(victims)}개 · {freed / 1e9:.2f}GB · 남김 {last.name}"
    if kept:
        msg += f" + 출발점으로 쓰이는 {len(kept)}개({', '.join(kept)})"
    return msg, victims


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="끝난 판의 중간 체크포인트를 지운다(끝 체크포인트와 다른 판의 출발점은 남긴다)")
    ap.add_argument("run", nargs="?", type=Path, help="판 폴더(checkpoints/가 든 곳)")
    ap.add_argument("--sweep", type=Path, help="이 폴더 바로 아래의 판 폴더를 모두 본다")
    ap.add_argument("--scan", action="append", default=[], type=Path, metavar="폴더", help="출발점 경로를 찾을 스크립트 폴더(*.sh) — 여러 번 줄 수 있다")
    ap.add_argument("--keep-list", type=Path, help="보호 목록 파일(기본: <판 폴더의 부모>/ckpt-keep.txt)")
    ap.add_argument("--dry-run", action="store_true", help="지우지 않고 무엇을 지울지만 적는다")
    ap.add_argument("--force", action="store_true", help="done이 없어도(손으로 멈춘 판) 지운다")
    args = ap.parse_args(argv)
    if (args.run is None) == (args.sweep is None):
        ap.error("판 폴더 하나 또는 --sweep 폴더 하나를 준다")
    runs = [args.run] if args.run else sorted(p for p in args.sweep.iterdir() if (p / "checkpoints").is_dir())
    for r in runs:
        msg, _ = prune(r, args.scan, args.keep_list, args.dry_run, args.force)
        if args.run or "중간 체크포인트 없음" not in msg:
            print(msg, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
