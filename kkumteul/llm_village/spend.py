"""누계 장부 — 모든 실행을 합친 지출을 한 파일에 적고, 전체 상한을 넘길 실행은 시작 전에 거절한다.

    python -m kkumteul.llm_village.spend        # 지금까지의 누계를 본다(모델을 부르지 않는다)

실행 폴더의 `ledger.json`은 실행 하나의 장부라 여러 실행의 합을 못 막는다. 이 파일은 레포
밖에 두고(git에 올리지 않는다), 실제 모델을 부르는 실행은 시작할 때

    다른 실행들의 누계 + 이번 실행의 금액 상한 ≤ 전체 상한

이 아니면 한 번도 부르지 않고 멈춘다. 실행 하나 = 실행 폴더 하나다.

세는 법:
- 끝난 실행은 쓴 값(답을 못 받아 최악 값으로 친 것까지).
- 돌고 있는 실행은 그 실행의 금액 상한(거기까지 쓸 수 있으므로).
- 닫지 못하고 죽은 실행은, 실행 폴더의 잠금이 풀려 있으면 그 폴더의 장부를 읽어 쓴 값으로
  고친다. 폴더나 장부를 못 읽으면 상한 그대로 친다(넉넉한 쪽).
- 실행 폴더를 지우고 같은 이름으로 다시 돌려도 앞서 쓴 값은 남는다(`carried_usd`). 닫지 못하고
  죽은 실행의 폴더를 지웠으면 얼마를 썼는지 알 길이 없어, 잡아 둔 상한을 다 쓴 것으로 친다.
"""
import argparse
import fcntl
import json
import math
import os
import time
from contextlib import contextmanager
from pathlib import Path

EPS = 1e-9


class SpendCapExceeded(RuntimeError):
    pass


def default_path():
    """누계 장부의 자리 — 환경변수 `KKUMTEUL_LLM_SPEND`, 없으면 사용자 설정 폴더."""
    if os.environ.get("KKUMTEUL_LLM_SPEND"):
        return Path(os.environ["KKUMTEUL_LLM_SPEND"])
    base = os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config"
    return Path(base) / "kkumteul" / "llm_spend.json"


def _now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def _counted(e):
    return e["reserved_usd"] if e["open"] else e["usd"]


class SpendLedger:
    def __init__(self, path, cap_usd):
        if not (math.isfinite(cap_usd) and cap_usd >= 0):
            raise ValueError(f"전체 상한은 0 이상의 유한한 수여야 한다: {cap_usd}")
        self.path, self.cap_usd = Path(path), float(cap_usd)

    @contextmanager
    def _locked(self):
        """장부를 잠그고 읽는다. 블록을 탈 없이 나오면 고친 것을 쓴다."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(self.path.with_name(self.path.name + ".lock"), os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            data = json.loads(self.path.read_text()) if self.path.exists() else {"runs": {}}
            if not isinstance(data, dict) or not isinstance(data.get("runs"), dict):
                raise ValueError(f"깨진 누계 장부: {self.path.name} — 0부터 다시 세지 않고 멈춘다")
            before = json.dumps(data, sort_keys=True)
            self._settle_dead(data["runs"])
            try:
                yield data
            finally:                       # 거절로 나가도 죽은 실행을 고친 것은 남긴다
                if json.dumps(data, sort_keys=True) != before:
                    tmp = self.path.with_name(self.path.name + ".tmp")
                    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1))
                    os.replace(tmp, self.path)
        finally:
            os.close(fd)

    @staticmethod
    def _settle_dead(runs):
        """열린 채 남은 실행 가운데 죽은 것(실행 폴더의 잠금이 풀린 것)을 쓴 값으로 고친다."""
        for key, e in runs.items():
            if not e["open"]:
                continue
            try:
                fd = os.open(key, os.O_RDONLY)
            except OSError:
                continue                   # 폴더를 못 연다 — 상한 그대로
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                led = json.loads((Path(key) / "ledger.json").read_text())
                spent = float(led["usd"]) + float(led.get("pending_usd", 0.0))
            except (OSError, ValueError, KeyError, TypeError):
                continue                   # 돌고 있거나 장부를 못 읽는다 — 상한 그대로
            finally:
                os.close(fd)
            e.update(open=False, usd=e["carried_usd"] + spent, closed=_now(),
                     note="닫지 못하고 끝난 실행 — 실행 폴더의 장부에서 읽었다")

    def open_run(self, run_dir, max_usd, spent_usd, about=None, fresh=False):
        """실행을 장부에 올린다. 전체 상한을 넘기면 `SpendCapExceeded`(아무것도 안 올린다).

        max_usd는 그 실행 폴더의 누적에 거는 상한, spent_usd는 그 폴더의 장부가 지금까지 쓴 값.
        fresh는 그 폴더에 장부가 없던 것(새 폴더)인가. 실행 폴더의 잠금을 쥔 쪽(`run.Budgeted`)만
        부른다.
        """
        key = str(Path(run_dir).resolve())
        with self._locked() as data:
            runs = data["runs"]
            old = runs.get(key)
            carried = 0.0
            if old:                        # 폴더의 장부가 없어졌거나 줄었으면 폴더를 지우고 다시 쓴 것이다
                wiped = fresh or spent_usd < old["usd"] - old["carried_usd"] - EPS
                # 닫지 못하고 죽은 실행은 얼마를 썼는지 모른다 — 잡아 둔 상한을 다 쓴 것으로 친다
                carried = (old["reserved_usd"] if old["open"] else old["usd"]) if wiped \
                    else old["carried_usd"]
            mine = carried + max(max_usd, spent_usd)
            others = sum(_counted(e) for k, e in runs.items() if k != key)
            if others + mine > self.cap_usd + EPS:
                raise SpendCapExceeded(
                    f"누계 상한 ${self.cap_usd:g}: 다른 실행들 ${others:.2f} + 이 실행 ${mine:.2f}"
                    f"(금액 상한 ${max_usd:g}) = ${others + mine:.2f} — 부르지 않고 멈춘다")
            runs[key] = {"open": True, "max_usd": max_usd, "carried_usd": carried,
                         "usd": carried + spent_usd, "reserved_usd": mine, "opened": _now(),
                         "about": about}
            data["cap_usd"] = self.cap_usd

    def close_run(self, run_dir, spent_usd, counts=None):
        key = str(Path(run_dir).resolve())
        with self._locked() as data:
            e = data["runs"][key]
            e.update(open=False, usd=e["carried_usd"] + spent_usd, closed=_now(),
                     **(counts or {}))

    def total(self):
        with self._locked() as data:
            runs = data["runs"]
            spent = sum(e["usd"] for e in runs.values())
            counted = sum(_counted(e) for e in runs.values())
            return {"cap_usd": self.cap_usd, "spent_usd": spent, "counted_usd": counted,
                    "left_usd": self.cap_usd - counted,
                    "runs": [{"name": Path(k).name, **e} for k, e in runs.items()]}


def main(argv=None):
    from .config import SPEND_CAP_USD
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ledger", default=None, help="누계 장부 파일(기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    t = SpendLedger(a.ledger or default_path(), SPEND_CAP_USD).total()
    for r in t["runs"]:
        model = (r.get("about") or {}).get("model", "")
        print(f"{r['name']:<28} ${r['usd']:8.4f}  호출 {r.get('calls', 0):>6}  {model}"
              + (f"  — 돌고 있음(상한 ${r['reserved_usd']:g}까지 잡아 둠)" if r["open"] else ""))
    print(f"쓴 값 ${t['spent_usd']:.4f} · 잡아 둔 것까지 ${t['counted_usd']:.4f} · "
          f"전체 상한 ${t['cap_usd']:g} · 남은 것 ${t['left_usd']:.4f}")


if __name__ == "__main__":
    main()
