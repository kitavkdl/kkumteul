"""eggwatch 시험: 알 몇 개짜리 작은 판(손으로 지은 실행 폴더)에서 창별 낳음 · 먹힘 · 제 알 · 남의 가문 비 · 많이 낳은 어미 율 · 쏠림이 손셈과 같은가,
베껴 둔 사건 칸(dtype)이 엔진과 같은가, 끝이 잘린 레코드를 버리는가, 체크포인트에서 무작위 짝 중앙값을 재는가.

    python3 -m pytest -q tests/test_eggwatch.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import eggwatch as ew  # noqa: E402


def test_copied_dtypes_match_engine():
    from kkumteul import kernels as k
    from kkumteul.world import BIRTH_DTYPE, EGG_DTYPE
    assert ew.EGG_DTYPE == EGG_DTYPE and ew.BIRTH_DTYPE == BIRTH_DTYPE and ew.BIRTH_NATURAL == k.BIRTH_NATURAL


def _run_dir(tmp_path: Path) -> Path:
    d = tmp_path / "run"
    (d / "events").mkdir(parents=True)
    (d / "checkpoints").mkdir()
    stats = [(0, 0, 0, 0), (1000, 6, 2, 1), (2000, 10, 4, 5)]
    with open(d / "stats.jsonl", "w") as f:
        f.write(json.dumps({"step": 0, "pop": 9}) + "\n")             # 알 칸이 없는 줄은 건너뛴다
        for s, l, e, h in stats:
            f.write(json.dumps({"step": s, "egg_laid": l, "egg_eaten": e, "egg_hatched": h}) + "\n")
        f.write('{"step": 3000, "egg_laid": 1')                        # 쓰다 만 끝줄
    br = np.zeros(8, dtype=ew.BIRTH_DTYPE)
    # (알 id, 어미, 낳은 스텝, 종류) — 어미 100은 넷(4번째는 1500), 200은 둘, 300은 하나, 8은 재주입(알 아님)
    for q, (i, p, s, kind) in enumerate([(1, 100, 10, 0), (2, 100, 20, 0), (3, 100, 30, 0), (5, 200, 40, 0),
                                         (6, 200, 1200, 0), (7, 300, 1300, 0), (4, 100, 1500, 0), (8, 300, 1700, 2)]):
        br[q]["id"], br[q]["parent"], br[q]["step"], br[q]["kind"] = i, p, s, kind
    br.tofile(d / "events" / "births_000000.bin")
    ev = np.zeros(4, dtype=ew.EGG_DTYPE)
    # (스텝, 먹은 개체, 알, 어미, gd_mom, mom_off)
    for q, (s, e, g, m, gd, mo) in enumerate([(50, 900, 3, 100, 0.5, 3), (60, 100, 2, 100, 0.0, 3),
                                              (1250, 900, 6, 200, 0.1, 2), (1600, 901, 4, 100, -1.0, -1)]):
        ev[q]["step"], ev[q]["eater"], ev[q]["egg"], ev[q]["mom"], ev[q]["gd_mom"], ev[q]["mom_off"] = s, e, g, m, gd, mo
    with open(d / "events" / "eggs_000000.bin", "wb") as f:
        f.write(ev.tobytes() + b"\x01\x02\x03")                        # 끝이 잘린 레코드 조각
    np.savez(d / "checkpoints" / "ckpt_000000002000.npz", alive=np.array([True, True, False]),
             color=np.array([[0.0, 0.0, 0.0], [1.0, 1.0, 1.0], [5.0, 5.0, 5.0]], dtype=np.float32))
    return d


def test_windows_match_hand_count(tmp_path):
    d = _run_dir(tmp_path)
    res = ew.analyze(d, win=1000, median=0.3)
    w0, w1 = res["windows"]
    assert (w0["laid"], w0["eaten"], w0["hatched"]) == (6, 2, 1) and (w1["laid"], w1["eaten"], w1["hatched"]) == (4, 2, 4)
    assert (w0["ev_eaten"], w0["own"], w0["other"]) == (2, 1, 1) and (w1["ev_eaten"], w1["own"], w1["other"]) == (2, 0, 2)
    assert (w0["far"], w0["near"], w0["far_near"], w0["far_frac"]) == (1, 0, None, 1.0)
    assert (w1["far"], w1["near"], w1["far_frac"]) == (0, 1, 0.0)                  # 어미가 죽은 알(gd_mom −1)은 뺀다
    # 낳을 때 자식 수 [1,2,3,1,2,1,4] → 위 사분위 2.5: 많이 낳은 어미의 알 = 3 · 4(둘 다 먹힘)
    assert res["off_q75"] == 2.5 and res["n_births_natural"] == 7
    assert (w0["laid_high"], w0["eaten_high"], w0["laid_rest"], w0["eaten_rest"]) == (1, 1, 3, 1)
    assert w0["high_rest"] == pytest.approx(3.0)
    assert (w1["laid_high"], w1["eaten_high"], w1["laid_rest"], w1["eaten_rest"]) == (1, 1, 2, 1) and w1["high_rest"] == pytest.approx(2.0)
    assert (w0["top10"], w0["n_eaters"]) == (1.0, 2)
    t = res["total"]
    assert (t["laid"], t["eaten"], t["hatched"], t["ev_eaten"], t["own"], t["mom_dead"]) == (10, 4, 5, 4, 1, 1)
    assert (t["far_near"], t["far_frac"]) == (1.0, 0.5)
    assert t["far_frac_slope"] == pytest.approx(-1.0) and (t["far_frac_first_half"], t["far_frac_second_half"]) == (1.0, 0.0)
    assert t["rate_high"] == 1.0 and t["rate_rest"] == pytest.approx(0.4) and t["high_rest"] == pytest.approx(2.5)
    assert (t["top10"], t["n_eaters"], t["mom_off_q75"]) == (1.0, 3, 3.0)


def test_median_from_checkpoint_and_cli(tmp_path, capsys):
    d = _run_dir(tmp_path)
    out = tmp_path / "o.json"
    assert ew.main([str(d), "--win", "1000", "--out", str(out)]) == 0
    res = json.loads(out.read_text())
    assert res["median"] == pytest.approx(1.0) and res["median_src"] == "ckpt_000000002000.npz"   # 산 개체 둘 — 모든 짝의 거리가 1
    assert res["total"]["far"] == 0 and res["total"]["near"] == 2
    assert "알 단속" in capsys.readouterr().out


def test_first_stats_line_already_counting(tmp_path):
    d = _run_dir(tmp_path)
    lines = [ln for ln in (d / "stats.jsonl").read_text().splitlines(keepends=True) if '"step": 0,' not in ln]   # 켠 줄(누계 0)이 없는 판
    (d / "stats.jsonl").write_text("".join(lines))
    res = ew.analyze(d, win=1000, median=0.3)
    assert res["on_from"] == 0 and [(w["laid"], w["eaten"], w["hatched"]) for w in res["windows"]] == [(6, 2, 1), (4, 2, 4)]
