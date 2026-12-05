"""체크포인트. 압축 없는 npz + json을 임시 이름에 쓰고 fsync 뒤 rename한다(쓰다 꺼져도 옛 파일은 온전)."""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from pathlib import Path

import numpy as np

from . import SOURCE_HASH, STATE_VERSION, __version__
from .brain2 import B2_READABLE, B2_VERSION
from .config import N_ACTIONS, N_STAGE_IN, N_STAGE_OUT, Config
from .world import World

_NAME = re.compile(r"^ckpt_(\d+)\.npz$")


def _fsync_dir(path: Path) -> None:
    fd = os.open(str(path), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write_bytes(path: Path, data: bytes) -> None:
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    _fsync_dir(path.parent)


def file_sha256(path: Path) -> str:
    m = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            m.update(chunk)
    return m.hexdigest()


def save(world: World, ckpt_dir: Path, extra: dict | None = None) -> Path:
    """세계를 저장하고 npz 경로를 돌려준다. extra는 사건 파일 위치 같은 덧붙임 정보."""
    ckpt_dir.mkdir(parents=True, exist_ok=True)
    step = world.step_no
    path = ckpt_dir / f"ckpt_{step:012d}.npz"
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as f:
        np.savez(f, **world.state_arrays())
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    meta = {
        "state_version": STATE_VERSION,
        "code_version": __version__,
        "source_hash": SOURCE_HASH,
        "step": step,
        "config": world.cfg.to_dict(),
        "state_hash": world.state_hash(),
        "npz_sha256": file_sha256(path),
        "summary": world.summary(window=False),
    }
    if world.cfg.brain2_enabled:
        meta["b2_version"] = B2_VERSION        # 뇌 2.0 배치(블록 차례 · 길이)의 버전 — 다르면 읽기를 거부한다
    meta.update(extra or {})
    atomic_write_bytes(path.with_suffix(".json"), json.dumps(meta, indent=1).encode())
    return path


def _min_size(cd: dict) -> dict:
    """옛 체크포인트는 입출력 자리가 적다. 지금 최소 크기로 올린다(배열은 읽을 때 0으로 채운다)."""
    cd = dict(cd)
    cd["n_spare_in"] = max(cd.get("n_spare_in", 0), N_STAGE_IN)
    cd["n_spare_out"] = max(cd.get("n_spare_out", 0), N_STAGE_OUT)
    return cd


def read_config(path: Path) -> Config:
    """체크포인트에 저장된 설정을 지금 최소 크기로 올려 돌려준다. 세계는 만들지 않는다."""
    meta = json.loads(Path(path).with_suffix(".json").read_text())
    return Config.from_dict(_min_size(meta["config"]))


def load(path: Path, cfg: Config | None = None, verify: bool = True) -> tuple[World, dict]:
    """체크포인트에서 세계를 되살린다. cfg를 주면 그 설정으로(분기), 없으면 저장된 설정으로.

    cfg의 입출력 자리가 저장된 것보다 많으면 그 크기로 세계를 만들고 늘어난 자리는 0으로 채운다
    (cfg도 같은 크기로 맞춰 적용한다). meta["enlarged_out"]은 (저장된 n_out, 지금 n_out)."""
    path = Path(path)
    meta = json.loads(path.with_suffix(".json").read_text())
    if verify and meta.get("npz_sha256") and file_sha256(path) != meta["npz_sha256"]:
        raise ValueError(f"체크포인트 파일이 기록과 다르다(깨졌거나 바뀌었다): {path}")
    if meta["state_version"] != STATE_VERSION:
        raise ValueError(f"상태 형식이 다르다: {meta['state_version']} != {STATE_VERSION}")
    if meta.get("b2_version", B2_VERSION) not in B2_READABLE:
        raise ValueError(f"뇌 2.0 배치 버전이 다르다: {meta['b2_version']} != {B2_VERSION}(블록 차례가 바뀐 코드로는 이 체크포인트를 못 읽는다). "
                         f"읽을 수 있는 버전: {B2_READABLE}(3 → 4는 블록을 끝에만 덧붙여 뒤를 채워 읽는다)")
    cd = _min_size(meta["config"])
    if cfg is not None:
        cd["n_spare_in"] = max(cd["n_spare_in"], cfg.n_spare_in)
        cd["n_spare_out"] = max(cd["n_spare_out"], cfg.n_spare_out)
        cd["max_animals"] = max(cd.get("max_animals", cfg.max_animals), cfg.max_animals)    # 먹이사슬 갈래는 동물 칸을 늘려 읽는다
        cd["food_cap"] = max(cd["food_cap"], cfg.food_cap)    # 먹이 알 상한은 늘려 읽을 수 있다(뒤는 빈 칸): 알이 작아지는 갈래(hum_store)가 서 있는 먹이 에너지를 지키려고 올린다
    if cfg is not None:
        # 도구(tool_stone_n · tool_stick_n)를 새로 켜는 갈래: 도구 칸이 들어갈 먹이 배열 자리를 늘려 읽는다(뒤는 빈 칸). 켜기는 아래 set_config가 한다
        for name in ("tool_stone_n", "tool_stick_n"):
            v = max(cd.get(name, 0), getattr(cfg, name))
            if v != cd.get(name, 0):
                cd[name] = v      # 도구를 안 쓰던 옛 설정에는 키가 없다: 늘 때만 적어 옛 체크포인트가 "고쳐 읽음"으로 안 잡히게
    upgraded = cd != meta["config"]
    saved_cfg = Config.from_dict(cd)
    world = World(saved_cfg, populate=False)
    with np.load(path) as z:
        exact = world.load_arrays({k: z[k] for k in z.files})
    # 옛 형식(필드가 없거나 크기가 작던 것)을 채워 읽었거나 크기를 올려 읽은 경우는 저장 때의 상태 해시와
    # 견줄 수 없다. 그때도 파일 자체는 위의 sha256이 지킨다.
    if verify and exact and not upgraded and world.state_hash() != meta["state_hash"]:
        raise ValueError(f"체크포인트가 깨졌다: {path}")
    if cfg is not None:
        world.set_config(Config.from_dict({**cfg.to_dict(), "n_spare_in": saved_cfg.n_spare_in,
                                           "n_spare_out": saved_cfg.n_spare_out}))
        if world.b2_filled_from is not None:
            world.fill_new_b2_genes()      # 옛 배치에서 채워 읽었다: 새 유전자의 처음 값은 분기한 설정(cfg)의 것으로
    meta["b2_filled_from"] = world.b2_filled_from       # None 또는 (옛 상태 칸 수, 옛 유전자 칸 수)
    meta["enlarged_out"] = (N_ACTIONS + meta["config"].get("n_spare_out", 0), world.cfg.n_out)
    meta["lifetime_reset"] = list(world.lifetime_reset)    # 크기를 올려 읽어 0에서 다시 시작한 평생 학습 배열
    if meta.get("source_hash") not in (None, SOURCE_HASH):
        print(f"주의: {path.name}은 지금과 다른 계산 코드로 저장됐다. 이어 돌린 결과가 "
              "끊지 않고 돌린 결과와 달라질 수 있다.", file=sys.stderr, flush=True)
    return world, meta


def list_checkpoints(ckpt_dir: Path) -> list[tuple[int, Path]]:
    out = []
    if ckpt_dir.is_dir():
        for p in ckpt_dir.iterdir():
            m = _NAME.match(p.name)
            if m and p.with_suffix(".json").exists():
                out.append((int(m.group(1)), p))
    return sorted(out)


def latest(ckpt_dir: Path) -> Path | None:
    c = list_checkpoints(ckpt_dir)
    return c[-1][1] if c else None


def thin(ckpt_dir: Path, keep_last: int, keep_every: int) -> list[Path]:
    """최근 keep_last개와 keep_every 배수 스텝만 남기고 지운다. 지운 경로를 돌려준다."""
    c = list_checkpoints(ckpt_dir)
    removed = []
    for step, p in c[:-keep_last] if keep_last > 0 else c:
        if keep_every > 0 and step % keep_every == 0:
            continue
        p.unlink()
        p.with_suffix(".json").unlink(missing_ok=True)
        removed.append(p)
    return removed
