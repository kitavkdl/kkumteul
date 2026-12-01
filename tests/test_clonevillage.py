"""복제 마을(scripts/clonevillage.py) 시험: 작은 세계의 체크포인트를 팔 셋으로 복제해 쓰고, 이어 돌려 본다.

    NUMBA_NUM_THREADS=3 python3 -m pytest -q tests/test_clonevillage.py
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_stages import rel_residual, small  # noqa: E402
from kkumteul import brain2 as b2  # noqa: E402
from kkumteul import checkpoint as ckpt  # noqa: E402
from kkumteul import kernels as k  # noqa: E402
from kkumteul.run import Runner  # noqa: E402
from kkumteul.world import World  # noqa: E402

_spec = importlib.util.spec_from_file_location("clonevillage", ROOT / "scripts" / "clonevillage.py")
cv = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cv)


@pytest.fixture(scope="module")
def base(tmp_path_factory):
    """편도체를 켠 작은 세계를 400스텝 돌려 체크포인트로 저장한다(출생 · 사망이 이미 있다)."""
    w = World(small("stage4", "conflict", "brain2_amyg"))
    w.run(400)
    assert w.s.counters[k.C_BIRTHS] > 0
    return ckpt.save(w, tmp_path_factory.mktemp("base") / "ck")


def test_every_saved_field_is_classified():
    assert cv.classify_check(k.AGENT_FIELDS) == []
    assert not (set(cv.GENOME) & set(cv.RESET)) and not (set(cv.GENOME) & set(cv.KEEP)) and not (set(cv.RESET) & set(cv.KEEP))


def test_genome_fields_are_what_a_birth_copies(tmp_path):
    """변이를 끈 세계의 새끼는 부모와 GENOME 필드가 모두 같다 — 목록이 copy_genome이 베끼는 것을 다 덮는지 본다(빠지면 새끼가 달라진다)."""
    w = World(small("stage4", "conflict", "brain2_amyg", mutation_enabled=False))
    for _ in range(600):
        w.step()
        s = w.s
        kids = np.flatnonzero(s.alive & (s.birth_step == w.step_no - 1) & (s.parent >= 0))
        for j in kids:
            par = np.flatnonzero(s.alive & (s.ids == s.parent[j]))
            if len(par) == 0:
                continue
            for name in cv.GENOME:
                if name in ("sig_g", "sig_ng"):
                    continue
                assert np.array_equal(getattr(s, name)[j], getattr(s, name)[par[0]]), name
            return
    pytest.fail("600스텝 안에 부모가 산 새끼를 못 봤다")


def test_pick_donor_is_the_oldest_alive(base):
    w, _ = ckpt.load(base)
    j, why = cv.pick_donor(w.s)
    a = np.flatnonzero(w.s.alive)
    assert w.s.age[j] == w.s.age[a].max() and "가장 오래 산" in why
    j2, why2 = cv.pick_donor(w.s, int(w.s.ids[a[3]]))
    assert j2 == a[3] and "지정" in why2
    with pytest.raises(SystemExit):
        cv.pick_donor(w.s, 10 ** 12)


@pytest.mark.parametrize("arm", cv.ARMS)
def test_arm_writes_a_run_that_resumes_without_births(base, tmp_path, arm):
    out = tmp_path / "clone"
    assert cv.main([str(base), str(out), "--arm", arm, "--seed", "7"]) == 0
    # 쓴 체크포인트: 읽으면 유전체가 모두 같다
    w0, meta0 = ckpt.load(ckpt.list_checkpoints(out / "checkpoints")[-1][1])
    s0 = w0.s
    a0 = s0.alive
    assert cv.distinct_genomes(w0) == {}
    assert not w0.cfg.mutation_enabled and w0.cfg.repro_min_age >= cv.NEVER and w0.cfg.min_agents == int(a0.sum())
    assert w0.cfg.brain2_amyg == (arm != "amyg-off")
    sg = s0.bsig[a0]
    if arm == "sig-diff":
        assert (s0.sig_g[a0] == s0.sig_g[a0][0]).all() and s0.sig_ng[a0][0] > 0 and sg.std(axis=0).mean() > 0.01
    else:
        assert (sg == sg[0]).all() and (s0.sig_ng[a0] == 0).all()
    for name in cv.RESET:                                   # 배운 상태는 처음으로
        v = getattr(s0, name)[a0]
        assert (v == cv.RESET[name]).all(), name
    assert not s0.Hin[a0].any() and not s0.taste_m[a0].any()
    # 이어 돌린다
    r = Runner.resume(out)
    try:
        w = r.world
        births0, reseed0, n0 = int(w.s.counters[k.C_BIRTHS]), int(w.s.counters[k.C_RESEED]), int(w.s.alive.sum())
        step0 = w.step_no
        w.run(200)
        w.check_sane()
        s = w.s
        assert w.step_no == step0 + 200
        assert int(s.counters[k.C_BIRTHS]) == births0, "번식이 꺼졌는데 자연 출생이 있다"            # (가) 출생 0
        assert int(s.alive.sum()) >= n0 and int(s.counters[k.C_RESEED]) > reseed0                 # 채움이 돌아 머릿수를 지킨다
        assert cv.distinct_genomes(w) == {}, "이어 돌린 뒤 유전체가 달라졌다"                       # (나)
        assert rel_residual(w) < 1e-9                                                             # 에너지 장부
        L = b2.block_table(w.cfg)
        st = L["am_w"][0]
        am_end = L["am_out"][0] + L["am_out"][1]
        amyg_state = s.b2[s.alive][:, st:am_end]
        if arm == "amyg-off":                                                                      # (다) 편도체 꺼짐
            assert not w.cfg.brain2_amyg and not amyg_state.any()
        else:
            assert w.cfg.brain2_amyg and np.isfinite(amyg_state).all()
        if arm != "sig-diff":                                                                       # 채워진 개체의 서명도 같다
            assert (s.bsig[s.alive] == s.bsig[s.alive][0]).all()
        elif int(s.counters[k.C_RESEED]) > reseed0:
            assert s.bsig[s.alive].std(axis=0).mean() > 0.01
    finally:
        r.close()


def test_no_refill_and_refusal(base, tmp_path):
    out = tmp_path / "nr"
    assert cv.main([str(base), str(out), "--arm", "sig-same", "--no-refill"]) == 0
    w, _ = ckpt.load(ckpt.list_checkpoints(out / "checkpoints")[-1][1])
    assert w.cfg.min_agents == 0
    with pytest.raises(SystemExit):                          # 이미 있는 실행 폴더에는 쓰지 않는다
        cv.main([str(base), str(out), "--arm", "sig-same"])
    assert cv.main([str(base), str(tmp_path / "dry"), "--arm", "sig-diff", "--dry-run"]) == 0
    assert not (tmp_path / "dry").exists()
