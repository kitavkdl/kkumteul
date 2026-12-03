"""뇌 회로를 처음부터 작동하는 값으로 켜는 장치들의 시험(갈래 때 유전자 덮임 고침 · 유전자 써 넣기 · 두려움 방향 · 문 자격 흔적 여러 스텝 · 새끼 먹이기 처음 값).

    NUMBA_NUM_THREADS=2 python3 -m pytest -q tests/test_brain_innate.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul.world import World  # noqa: E402

SLEEPY = dict(brain2_hipp_oxt_floor=0.3, brain2_sleep_on=0.35, brain2_sleep_off=0.1, brain2_replay_min=0.001)


def _cut(path: Path, nb: int | None, ng: int | None, version: int = 15) -> None:
    """저장된 체크포인트의 뇌 줄을 앞 nb · ng칸만 남겨 옛 배치처럼 고친다(None이면 그 줄은 그대로)."""
    with np.load(path) as z:
        arrays = {kk: z[kk] for kk in z.files}
    if nb is not None:
        arrays["b2"] = arrays["b2"][:, :nb]
    if ng is not None:
        arrays["b2g"] = arrays["b2g"][:, :ng]
    with open(path, "wb") as f:
        np.savez(f, **arrays)
    meta = json.loads(path.with_suffix(".json").read_text())
    meta["b2_version"] = version
    meta["npz_sha256"] = ckpt.file_sha256(path)
    path.with_suffix(".json").write_text(json.dumps(meta))


def _evolved_world(**kw) -> World:
    w = World(small("stage4", "conflict", "brain2_ctx", **{**SLEEPY, **kw}))
    w.run(60)
    a = w.s.alive
    rng = np.random.default_rng(5)
    w.s.b2g[a] += rng.normal(0, 0.01, size=w.s.b2g[a].shape).astype(np.float32)    # 개체마다 다른 "진화한" 유전자
    return w


def test_branch_keeps_genes_when_only_state_row_grew(tmp_path):
    """상태 줄만 늘고 유전자 줄 길이는 같은 버전 올림: 읽어도 산 개체의 b2g가 비트까지 그대로(옛 버그: 0번 칸부터 전부 기본값으로 덮임)."""
    w = _evolved_world()
    path = ckpt.save(w, tmp_path / "ck")
    nb = b2.block_table(w.cfg)["ctx_s"][0]
    _cut(path, nb, None)
    # 겉질 이동 유전자(ctx_mig)를 켠 설정으로 갈래를 따도 산 개체의 칸을 다시 뽑지 않는다
    w2, meta = ckpt.load(path, cfg=w.cfg.with_overrides(["brain2_ctx_mig=1.0"]))
    a = w.s.alive
    assert meta["b2_filled_from"] == (nb, w.s.b2g.shape[1])
    assert np.array_equal(w2.s.b2g[a], w.s.b2g[a])
    assert not w2.s.b2[:, nb:].any()


def test_branch_fills_only_new_gene_tail_when_gene_row_grew(tmp_path):
    """유전자 줄이 늘어난 경우: 옛 칸은 그대로, 뒤쪽 새 칸만 기본값."""
    w = _evolved_world()
    path = ckpt.save(w, tmp_path / "ck")
    ng = b2.block_table(w.cfg, genes=True)["ctx_gain"][0]
    nb = b2.block_table(w.cfg)["ctx_s"][0]
    _cut(path, nb, ng)
    w2, meta = ckpt.load(path)
    a = w.s.alive
    assert meta["b2_filled_from"] == (nb, ng)
    assert np.array_equal(w2.s.b2g[a, :ng], w.s.b2g[a, :ng])
    d = b2.gene_defaults(w2.cfg, False)
    assert (w2.s.b2g[a, ng:] == d[ng:]).all()

