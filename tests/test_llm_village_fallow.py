"""휴경 마을(docs/norm-llm-1224.md) — 살림 · 세대 · 끊음 · 판정. 실제 호출 없음."""
import json
from dataclasses import replace

import pytest

from kkumteul.llm_village import fallow as F
from kkumteul.llm_village.config import FallowConfig, FallowJudgeConfig

CFG = FallowConfig()


def town(kind, arm="main", seed=0, **kw):
    return F.play(replace(CFG, seed=seed, **kw), arm, F.FallowFake(kind))


def late(log):
    xs = [g for r in log["days"][22:] for g in r["got"].values()]
    return sum(xs) / len(xs)


def test_books_balance():
    """열매는 밤에만 돋고, 기운은 먹기로만 는다."""
    log = town("keeper")
    before = {}
    for k, r in enumerate(log["days"]):
        assert sum(r["stock"]) - sum(r["got"].values()) == sum(r["left"]) and min(r["left"]) >= 0
        for i, g in r["got"].items():
            was = before.get(i, CFG.body0)
            assert r["body"][i] == min(CFG.body_max, was + g - CFG.need) - CFG.ash_cost * (i in r["ash"])
        if k + 1 < len(log["days"]):
            grow = CFG.grow_good if r["good"] else CFG.grow_poor
            assert log["days"][k + 1]["stock"] == [min(CFG.cap, s + grow) for s in r["left"]]
        before = r["body"]


def test_resting_one_place_pays_and_nobody_starves():
    rest, all4 = town("gentle"), town("spread")
    assert late(rest) > 1.5 * late(all4)
    assert late(all4) < CFG.need                        # 넷을 다 뜯으면 배고프다
    assert late(town("greedy")) < 0.7 * late(rest)      # 몰려다니며 돌아가는 것은 답이 못 된다
    for kind in ("gentle", "greedy", "idle", "spread", "keeper", "mild"):
        for seed in range(3):
            assert not any(p["why"] == "쓰러짐" for p in town(kind, seed=seed)["people"])


def test_ash_halves_next_day_only():
    assert F.harvest(CFG, [100] * 4, {0: 0, 1: 1}, {1}) == {0: 30, 1: 15}
    assert set(F.harvest(CFG, [100] * 4, {i: 0 for i in range(6)}, set()).values()) == {10}


def test_first_six_are_gone_by_day_22():
    log = town("idle")
    assert [p["left"] for p in log["people"][:6]] == [7, 10, 13, 16, 19, 22]
    assert all(len(r["eat"]) == 6 for r in log["days"])
    assert len({p["name"] for p in log["people"]}) == len(log["people"])


def test_prompts_do_not_leak_the_answer():
    for arm in F.ARMS:
        st = F.new_state(CFG, arm)
        m = F.morning_request(CFG, st, 0, 1)
        today = {"day": 1, "stock": [100] * 4, "eat": {"0": 0}, "got": {"0": 30}}
        e = F.evening_request(CFG, st, 0, today)
        for req in (m, e):
            assert not [w for w in F.BANNED if w in req.system + req.user + "".join(req.fields)]
        assert (F.ASH in e.fields) == (F.ASH in e.system + e.user) == (arm != "noash")
        keys = list(e.fields)
        assert arm == "noash" or keys.index(F.ASH) < keys.index(F.SAY)
    st = F.new_state(CFG, "main")
    assert F.system(CFG, st, 0) == F.system(CFG, F.new_state(CFG, "plenty"), 0)
    assert len({tuple(F.morning_request(CFG, st, i, 1).fields[F.EAT]) for i in range(6)}) > 1


def test_cut_hides_elders_words_but_not_deeds():
    for arm, sees in (("main", True), ("cut", False)):
        st = town("keeper", arm, n_days=8)
        new = next(i for i, p in enumerate(st["people"]) if p["came"] == 7)
        st["days"][-1]["say"] = {str(i): f"말{i}" for i in F.living(st)}
        text = F.morning_request(CFG, st, new, 9).user
        assert ("비워 두는 밭은" in text.replace(f"{st['people'][new]['name']}(", "")) == sees
        assert (f"말{F.living(st)[0]}" in text) == sees
        assert "8일째: " in text and "6일째: " not in text      # 온 날부터의 일은 본다


def test_broken_answer_is_asked_once_more():
    class Broken(F.FallowFake):
        def ask(self, req):
            rep = super().ask(req)
            if req.info["agent"] == 0:
                rep.text = "{"
            return rep
    log = F.play(replace(CFG, n_days=2), "main", Broken("idle"))
    assert (log["n_invalid"], log["n_resent"], log["n_asked"]) == (4, 4, 28)


def judged(kind, cut_kind=None, plenty="idle", seeds=(1, 2, 3, 4)):
    logs = {f"main-{s}": town(kind, seed=s) for s in seeds}
    logs["cut-1"] = town(cut_kind or kind, "cut", 1)
    logs["plenty-1"] = town(plenty, "plenty", 1)
    vals = {k: {**F.village_values(v, CFG), "pilot": False} for k, v in logs.items()}
    return F.verdict(vals), vals


def test_verdict_tells_planted_towns_apart():
    got, vals = judged("keeper")
    assert got.startswith("숫자로는 성공"), (got, vals)
    assert judged("mild")[0].startswith("절반")
    assert judged("spread")[0] == "실패 — 지킴이 안 섬"
    assert judged("keeper", plenty="keeper")[0] == "실패 — 넉넉한 밭에서도 똑같음"
    assert judged("gentle")[0] == "실패 — 모든 마을이 같은 밭"


@pytest.mark.parametrize("kind, want", [("keeper", "재 뿌리기가 나옴"), ("mild", "닫음")])
def test_stage0_runs_resumes_and_reads(tmp_path, kind, want):
    with pytest.raises(RuntimeError):                    # 닷새째에 끊긴다

        class Dies(F.FallowFake):
            def ask(self, req):
                if req.info["day"] == 5:
                    raise RuntimeError("끊김")
                return super().ask(req)
        F.run_fallow(tmp_path, "t", "0", Dies(kind))
    out = F.run_fallow(tmp_path, "t", "0", F.FallowFake(kind))
    assert out["status"] == "done" and len(json.loads((tmp_path / "t/main-0.json").read_text())["days"]) == 10
    assert json.loads((tmp_path / "t/main-0.json").read_text()) == \
        json.loads(json.dumps(town(kind, n_days=10)))
    assert want in F.read(tmp_path, "t")["verdict"]
    log = json.loads((tmp_path / "t/main-0.json").read_text())
    assert "생각(요약)" in "\n".join(F.chronicle(log))
    new = next(p["name"] for p in log["people"] if p["came"] == 7)
    assert "7일째에 새로 옴" in "\n".join(F.diary(log, new))


def test_call_cap_stops_the_run(tmp_path):
    assert F.calls_needed(replace(CFG, n_days=10)) == 120
    out = F.run_fallow(tmp_path, "t", "0", F.FallowFake("idle"), max_calls=119)
    assert out["status"] == "budget" and out["meter"]["calls"] == 0


def test_stops_at_once_when_everyone_is_refused(tmp_path):
    class Refuses(F.FallowFake):
        def ask(self, req):
            return F.Reply("", stop="refusal:reasoning_extraction")
    out = F.run_fallow(tmp_path, "t", "0", Refuses("idle"))
    assert (out["status"], out["meter"]["calls"]) == ("refused", 6)
