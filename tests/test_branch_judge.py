"""진화 갈래 판정(branch_judge) 시험 — 합성 자료만(시뮬레이션 없음).

    python3 -m pytest -q tests/test_branch_judge.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "wayfinder" / "stage2-4"))

import branch_judge as bj  # noqa: E402

SIX = [0.17, 0.15, 0.18, 0.16, 0.17, 0.15]


def _shift(xs, by):
    return [x + by for x in xs]


def test_button_a_needs_both_pairs_past_two_sd():
    both = bj.button_a({"B-a": _shift(SIX, -0.10), "B-b": _shift(SIX, -0.08)}, {"B-a": SIX, "B-b": SIX})
    assert both["verdict"] == "줄었다(불신)"
    one = bj.button_a({"B-a": _shift(SIX, -0.10), "B-b": SIX[::-1]}, {"B-a": SIX, "B-b": SIX})
    assert one["verdict"] == "가를 수 없음"
    up = bj.button_a({"B-a": _shift(SIX, 0.10), "B-b": _shift(SIX, 0.07)}, {"B-a": SIX, "B-b": SIX})
    assert up["verdict"] == "늘었다"


def test_button_a_pairs_by_probe_seed():
    # 짝지으면 차가 한결같고(sd 0에 가까움), 섞으면 판 간 흩어짐에 묻힌다
    c = [0.10, 0.30, 0.20, 0.40, 0.25, 0.15]
    b = [x - 0.02 for x in c]
    got = bj.button_a({"B-a": b, "B-b": b}, {"B-a": c, "B-b": c})
    assert got["verdict"] == "줄었다(불신)"
    assert abs(got["pairs"]["B-a"]["mean"] + 0.02) < 1e-12


def test_button_b_selective_wholesale_and_neither():
    i = {"B-a": True, "B-b": True, "C-a": False, "C-b": False}
    n = {"B-a": True, "B-b": True, "C-a": True, "C-b": True}
    assert bj.button_b(i, n) == "가려서 불신"
    i = dict.fromkeys(i, False)
    assert bj.button_b(i, {"B-a": False, "B-b": False, "C-a": True, "C-b": True}) == "통째로 불신"
    assert bj.button_b(i, {"B-a": True, "B-b": False, "C-a": True, "C-b": True}) == "가를 수 없음"
    assert bj.button_b(i, n) == "가를 수 없음"


def test_convention_a_needs_size_and_seven_of_eight():
    flat = {"F-0": 0.55, "F-1": 0.56}
    play = {f"K-{i}": 0.80 + 0.01 * i for i in range(8)}
    got = bj.convention_a(play, flat)
    assert got["verdict"] == "늘었다" and got["above"] == 8 and got["hard"] == 0
    play["K-0"] = play["K-1"] = 0.50          # 여섯만 대조보다 높다
    assert bj.convention_a(play, flat)["verdict"] == "가를 수 없음"
    wide = {f"K-{i}": v for i, v in enumerate([0.57, 0.58, 0.95, 0.57, 0.99, 0.58, 0.57, 0.60])}
    got = bj.convention_a(wide, flat)          # 모두 높지만 갈래 간 흩어짐이 차보다 크다
    assert got["above"] == 8 and got["hard"] == 2 and got["verdict"] == "가를 수 없음"


def test_convention_b_follows_the_written_order():
    p = lambda *v: {f"K-{i}": x for i, x in enumerate(v)}  # noqa: E731
    assert bj.convention_b(p(0.9, 0.95, 0.1, 0.05, 0.5, 0.5, 0.5, 0.5))["verdict"] == "갈래마다 다르게 굳는다"
    assert bj.convention_b(p(0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.5, 0.5))["verdict"] == "출발점의 치우침이 정한다"
    assert bj.convention_b(p(0.9, 0.9, 0.9, 0.5, 0.5, 0.5, 0.5, 0.1))["verdict"] == "한쪽으로 굳지 않는다"
    assert bj.convention_b(p(0.9, 0.9, 0.9, 0.9, 0.9, 0.9, 0.1, 0.5))["verdict"] == "가를 수 없음"


def test_tail_means_take_last_100k_and_dedupe_resumed_rows(tmp_path):
    f = tmp_path / "progress.jsonl"
    rows = [{"rel": r, "A": 0.5 if r <= 400_000 else 0.9, "p": 0.3, "pop": 1000} for r in range(10_000, 500_001, 10_000)]
    rows.insert(5, {"rel": 500_000, "A": 0.0, "p": 0.0, "pop": 0})   # 이어 돌리기 전의 옛 줄 — 뒤의 것이 이긴다
    f.write_text("\n".join(json.dumps(r) for r in rows) + '\n{"rel": 510000, "A": 0.')   # 쓰다 만 끝 줄은 건너뛴다
    t = bj.tail_means(bj.read_rows(f))
    assert t["end"] == 500_000 and t["n"] == 10
    assert abs(t["A"] - 0.9) < 1e-12 and abs(t["A_prev"] - 0.5) < 1e-12


def test_extension_only_when_not_raised_and_six_rising():
    rising = {f"K-{i}": {"A": 0.6, "A_prev": 0.55} for i in range(6)}
    rising.update({"K-6": {"A": 0.5, "A_prev": 0.55}, "K-7": {"A": 0.5, "A_prev": 0.55}})
    assert bj.convention_extend("가를 수 없음", rising) is True
    assert bj.convention_extend("늘었다", rising) is False
    rising["K-0"] = {"A": 0.5, "A_prev": 0.55}
    assert bj.convention_extend("가를 수 없음", rising) is False


def test_extension_is_only_for_the_first_verdict_at_500k():
    rising = {f"K-{i}": {"A": 0.6, "A_prev": 0.55, "end": 500_000} for i in range(8)}
    assert bj.convention_extend("가를 수 없음", rising) is True
    for t in rising.values():
        t["end"] = 1_000_000
    assert bj.convention_extend("가를 수 없음", rising) is False


def test_convention_a_counts_only_branches_above_both_controls():
    flat = {"F-0": 0.55, "F-1": 0.80}
    play = {f"K-{i}": 0.75 for i in range(8)}      # 한 대조보다만 높다
    got = bj.convention_a(play, flat)
    assert got["above"] == 0 and got["verdict"] == "가를 수 없음"


def test_button_b_reads_selective_first_when_both_hold():
    i = {"B-a": True, "B-b": True, "C-a": False, "C-b": False}
    n = {"B-a": False, "B-b": False, "C-a": True, "C-b": True}
    assert bj.button_b(i, n) == "가려서 불신"


# ---- P20 둘째 계단
def _e(vals):
    return {f"E-{i}": v for i, v in enumerate(vals)}


def test_convention2_a_needs_size_five_of_six_and_floor():
    flat = {"EF-0": 0.49, "EF-1": 0.50}
    got = bj.convention2_a(_e([0.70, 0.72, 0.68, 0.71, 0.69, 0.78]), flat)
    assert got["verdict"] == "따른다" and got["above"] == 6 and got["clear"] == 1 and got["pred_hit"] is True
    low = bj.convention2_a(_e([0.520, 0.521, 0.522, 0.520, 0.521, 0.522]), flat)     # sd는 작지만 하한 0.55 아래
    assert low["verdict"] == "가를 수 없음" and low["pred_hit"] is False
    four = bj.convention2_a(_e([0.70, 0.72, 0.49, 0.71, 0.48, 0.70]), flat)          # 넷만 두 대조보다 높다
    assert four["above"] == 4 and four["verdict"] == "가를 수 없음"
    wide = bj.convention2_a(_e([0.56, 0.56, 0.95, 0.56, 0.95, 0.56]), flat)          # 모두 높지만 흩어짐이 차보다 크다
    assert wide["above"] == 6 and wide["verdict"] == "가를 수 없음"


def test_convention2_b_five_of_six_listen_and_tool_broken():
    heard = {f"E-{i}": True for i in range(6)}
    assert bj.convention2_b("따른다", heard)["verdict"] == "들어서"
    heard["E-0"] = False
    assert bj.convention2_b("따른다", heard)["verdict"] == "들어서"            # 여섯 가운데 다섯
    heard["E-1"] = False
    got = bj.convention2_b("따른다", heard)
    assert got["verdict"] == "도구 깨짐" and got["open_third"] is False
    assert bj.convention2_b("가를 수 없음", heard)["verdict"] == "듣지 않음"
    assert bj.convention2_b("가를 수 없음", heard)["open_third"] is False
    assert bj.convention2_b("따른다", {"E-0": True})["verdict"] == "대기"       # 탐침이 아직 다 안 나옴
    full = {f"E-{i}": True for i in range(6)}
    assert bj.convention2_b("따른다", full)["open_third"] is True
    assert bj.convention2_b("가를 수 없음", full)["open_third"] is False      # 가)가 서야 셋째 계단


def test_convention2_extend_needs_five_rising_at_first_verdict():
    t = {f"E-{i}": {"M": 0.54, "M_prev": 0.52, "end": 500_000} for i in range(5)}
    t["E-5"] = {"M": 0.50, "M_prev": 0.52, "end": 500_000}
    assert bj.convention2_extend("가를 수 없음", t) is True
    assert bj.convention2_extend("따른다", t) is False
    t["E-0"]["M"] = 0.50
    assert bj.convention2_extend("가를 수 없음", t) is False
    for v in t.values():
        v.update(M=0.54, end=1_000_000)
    assert bj.convention2_extend("가를 수 없음", t) is False


def test_tail_means2_reads_m_columns(tmp_path):
    f = tmp_path / "progress.jsonl"
    rows = [{"rel": r, "M": 0.5 if r <= 400_000 else 0.7, "M_fresh": 0.6, "M_settled": 0.72, "A": 0.55, "p": 0.5,
             "pop": 1000} for r in range(10_000, 500_001, 10_000)]
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n")
    t = bj.tail_means2(bj.read_rows(f))
    assert t["end"] == 500_000 and t["n"] == 10
    assert abs(t["M"] - 0.7) < 1e-12 and abs(t["M_prev"] - 0.5) < 1e-12
    assert abs(t["M_fresh"] - 0.6) < 1e-12 and abs(t["M_settled"] - 0.72) < 1e-12


def test_convention2_b_flags_fixed_signs_as_sorting_not_following():
    heard = {f"E-{i}": True for i in range(6)}
    one = bj.convention2_b("따른다", heard, 6, {"E-0": True})
    assert one["verdict"] == "들어서" and one["open_third"] is True          # 굳은 갈래 하나까지는 여섯 중 다섯
    two = bj.convention2_b("따른다", heard, 6, {"E-0": True, "E-3": True})
    assert two["verdict"] == "끼리끼리(부호 굳음)" and two["open_third"] is False


def test_convention2_refuses_until_all_eight_branches_are_done(tmp_path, capsys):
    for n in ("E-0", "E-1", "EF-0"):
        (tmp_path / n).mkdir()
        (tmp_path / n / "progress.jsonl").write_text(json.dumps({"rel": 300_000, "M": 0.6}) + "\n")
    (tmp_path / "E-0" / "done").write_text("x")
    assert set(bj.convention2_missing(tmp_path)) == {"E-1", "E-2", "E-3", "E-4", "E-5", "EF-0", "EF-1"}
    assert bj.main(["convention2", str(tmp_path)]) == 3
    assert "따른다" not in capsys.readouterr().out


def test_probe_ok_checks_checkpoint_seed_steps_and_reps():
    good = {"ckpt": "ckpt_000090111957.npz", "seed": 7300, "steps": 2000, "warm": 200, "reps": [{}] * 6,
            "mode": "elder-none", "elder": {}}
    assert bj.probe_ok(good, 90111957) is True
    assert bj.probe_ok(good, 90611957) is False                       # 연장 뒤의 끝과 다른 체크포인트
    assert bj.probe_ok({**good, "reps": [{}] * 2}, 90111957) is False  # 시험판
    assert bj.probe_ok({**good, "mode": "elder"}, 90111957) is False   # 낼 몫을 물린 서술용 탐침


def test_button_b_selective_distrust_needs_the_sign_of_the_real_meal_response():
    i = {"B-a": True, "B-b": True, "C-a": False, "C-b": False}
    n = dict.fromkeys(i, True)
    nvc = dict.fromkeys(i, -0.04)                                     # 진짜 끼니에 느려진다
    assert bj.button_b(i, n, dict.fromkeys(i, -0.06), nvc) == "가려서 불신"
    assert bj.button_b(i, n, dict.fromkeys(i, +0.06), nvc) == "가린다(방향 반대)"
    assert bj.button_b(i, n, {"B-a": -0.06, "B-b": 0.06, "C-a": 0.0, "C-b": 0.0}, nvc) == "가린다(방향 반대)"


# ---- P23 역조화 진화 갈래(M을 D = 1 − M으로)
def _a(vals):
    return {f"A-{i}": v for i, v in enumerate(vals)}


def test_anti_a_reads_mismatch_with_the_same_three_conditions():
    flat = {"AF-0": 0.52, "AF-1": 0.51}
    got = bj.anti_a(_a([0.60, 0.61, 0.59, 0.62, 0.60, 0.61]), flat)
    assert got["verdict"] == "어긋나게 낸다" and got["above"] == 6 and got["pred_hit"] is False
    low = bj.anti_a(_a([0.530, 0.531, 0.532, 0.530, 0.531, 0.532]), flat)       # 갈리지만 하한 0.55 아래
    assert low["verdict"] == "가를 수 없음" and low["pred_hit"] is True
    follow = bj.anti_a(_a([0.40, 0.41, 0.39, 0.42, 0.40, 0.41]), flat)          # 따르는 쪽(D가 낮다)은 통과가 아니다
    assert follow["verdict"] == "가를 수 없음" and follow["above"] == 0


def test_anti_listen_flips_the_sign_of_the_probe_share():
    assert bj.anti_listen({"listen_share": -0.08, "listen_sd": 0.01}) is True
    assert bj.anti_listen({"listen_share": +0.08, "listen_sd": 0.01}) is False   # 들어서 따르는 것은 역조화의 "들어서"가 아니다
    assert bj.anti_listen({"listen_share": -0.04, "listen_sd": 0.01}) is False   # 크기 문턱 0.05 아래
    assert bj.anti_listen({"listen_share": -0.08, "listen_sd": 0.05}) is False   # 판 간 sd의 2배 아래


def test_anti_b_and_extend_follow_the_second_stage_rules():
    heard = {f"A-{i}": i != 0 for i in range(6)}
    assert bj.anti_b("어긋나게 낸다", heard)["verdict"] == "들어서"
    heard["A-1"] = False
    assert bj.anti_b("어긋나게 낸다", heard)["verdict"] == "도구 깨짐"
    assert bj.anti_b("가를 수 없음", heard)["verdict"] == "듣지 않음"
    t = {f"A-{i}": bj.to_d({"M": 0.46, "M_prev": 0.48, "M_fresh": 0.5, "M_settled": 0.5, "end": 500_000}) for i in range(5)}
    t["A-5"] = bj.to_d({"M": 0.50, "M_prev": 0.48, "M_fresh": 0.5, "M_settled": 0.5, "end": 500_000})
    assert abs(t["A-0"]["D"] - 0.54) < 1e-12 and abs(t["A-0"]["D_prev"] - 0.52) < 1e-12
    assert bj.anti_extend("가를 수 없음", t) is True                              # 다섯에서 D가 오르는 중
    assert bj.anti_extend("어긋나게 낸다", t) is False


def test_convention_anti_end_to_end(tmp_path, capsys):
    step = 90_111_957
    for n in bj.ANTI_PLAY + bj.ANTI_FLAT:
        d = tmp_path / n
        d.mkdir()
        m = 0.40 if n.startswith("A-") else 0.48
        rows = [{"rel": r, "step": step - 500_000 + r, "M": m, "M_fresh": m, "M_settled": m, "A": 0.55, "p": 0.5,
                 "pop": 1000, "reach": 0.8, "awake": 0.67} for r in range(10_000, 500_001, 10_000)]
        (d / "progress.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n")
        assert bj.main(["convention-anti", str(tmp_path)]) == 3      # 안 끝난 갈래가 있으면 판정하지 않는다
        (d / "done").write_text("")
        share = -0.09 if n.startswith("A-") else 0.0
        (tmp_path / f"probe-{n}.json").write_text(json.dumps({
            "ckpt": f"ckpt_{step:012d}.npz", "seed": 7300, "steps": 2000, "warm": 200, "reps": [0] * 6, "mode": "elder-none",
            "elder": {"listen": False, "listen_share": share, "listen_sd": 0.01, "M": 0.41, "M_perm": 0.41 - share,
                      "constancy": 0.6, "fixed": False, "reach": 0.8, "reach_perm": 0.8}}))
    out = tmp_path / "judge.json"
    assert bj.main(["convention-anti", str(tmp_path), "--json", str(out)]) == 0
    j = json.loads(out.read_text())
    assert j["a"]["verdict"] == "어긋나게 낸다" and abs(j["a"]["play_mean"] - 0.60) < 1e-9
    assert j["b"]["verdict"] == "들어서" and j["b"]["yes"] == 6 and j["extend"] is False



# ---------- 역조화: 결과를 열기 전에 덧붙인 좁히는 조건(지표 해킹 공격 1·2번, 독립 검토 4번) ----------
def _probes(play_share, flat_share, play_m=0.41, flat_m=0.48):
    """갈래 이름 → 탐침 elder 블록. listen_share는 M의 keep − perm(역조화의 "들어서"는 음)."""
    p = {n: {"listen_share": s, "M": play_m} for n, s in zip(bj.ANTI_PLAY, play_share)}
    p.update({n: {"listen_share": s, "M": flat_m} for n, s in zip(bj.ANTI_FLAT, flat_share)})
    return p


PLAY_SHARE = [-0.09, -0.10, -0.08, -0.09, -0.10, -0.08]
NET = dict(zip(bj.ANTI_PLAY + bj.ANTI_FLAT, [-0.20, -0.21, -0.19, -0.20, -0.22, -0.18, -0.05, -0.04]))


def test_anti_narrow_waits_for_control_probes():
    p = _probes(PLAY_SHARE, [0.0, 0.0])
    del p["AF-1"]
    assert bj.anti_narrow("어긋나게 낸다", "들어서", p)["name"] == "대기(탐침 여덟이 다 있어야 한다)"


def test_anti_narrow_inherited_listening_when_controls_listen_as_much():
    p = _probes(PLAY_SHARE, [-0.09, -0.08])
    assert bj.anti_narrow("어긋나게 낸다", "들어서", p)["name"] == "대기(signal_bind 여덟 갈래)"   # 순 따름은 ⓐⓑ와 무관하게 잰다
    got = bj.anti_narrow("어긋나게 낸다", "들어서", p, NET)
    assert got["inherit"]["ok"] is False and got["bind"]["ok"] and got["name"] == "물려받은 듣기(놀이가 키운 것이 아님)"


def test_anti_narrow_only_inside_the_game_when_probe_d_does_not_split():
    got = bj.anti_narrow("어긋나게 낸다", "들어서", _probes(PLAY_SHARE, [0.0, 0.01], play_m=0.48, flat_m=0.48), NET)
    assert got["probe_d"]["ok"] is False and got["name"] == "놀이 안에서만 어긋남(솎임과 못 가름)"


def test_anti_narrow_needs_signal_bind_for_the_full_name():
    p = _probes(PLAY_SHARE, [0.0, 0.01])
    wait = bj.anti_narrow("어긋나게 낸다", "들어서", p)
    assert wait["inherit"]["ok"] and wait["probe_d"]["ok"] and wait["name"] == "대기(signal_bind 여덟 갈래)"
    net = dict(zip(bj.ANTI_PLAY + bj.ANTI_FLAT, [-0.20, -0.21, -0.19, -0.20, -0.22, -0.18, -0.05, -0.04]))
    assert bj.anti_narrow("어긋나게 낸다", "들어서", p, net)["name"] == "들어서 어긋나게 낸다"
    same = dict(zip(bj.ANTI_PLAY + bj.ANTI_FLAT, [-0.05, -0.04, -0.06, -0.05, -0.04, -0.05, -0.05, -0.04]))
    got = bj.anti_narrow("어긋나게 낸다", "들어서", p, same)
    assert got["bind"]["ok"] is False and got["name"] == "들은 것이 D를 바꾸나 부호를 바꾼 증거는 없음(자리 고르기·잠과 못 가름)"
    pos = {k: -v for k, v in net.items()}                    # 놀이 쪽이 양으로(따르는 쪽) 갈리면 역조화의 이름이 아니다
    assert bj.anti_narrow("어긋나게 낸다", "들어서", p, pos)["bind"]["ok"] is False


def test_anti_narrow_keeps_the_written_verdicts_when_they_did_not_pass():
    p = _probes(PLAY_SHARE, [0.0, 0.01])
    assert bj.anti_narrow("가를 수 없음", "듣지 않음", p)["name"] == "가를 수 없음"
    assert bj.anti_narrow("어긋나게 낸다", "도구 깨짐", p)["name"] == "도구 깨짐"
    got = bj.anti_narrow("가를 수 없음", "들어서", _probes(PLAY_SHARE, [-0.09, -0.08]))   # 가)가 안 서도 ⓐ는 적는다
    assert got["name"] == "가를 수 없음" and got["inherit"]["ok"] is False
    assert got["b_name"] == "물려받은 듣기(놀이가 키운 것이 아님)"


# ---- P37 통째인가 가려서인가(button-whole) ----
NEG = [-0.060, -0.055, -0.062, -0.058, -0.061, -0.057]      # 대조의 끼니 반응(음으로 갈림)
ZERO = [0.004, -0.003, 0.002, -0.004, 0.003, -0.002]


def _whole(nb, ib, nc=NEG, ic=ZERO, **kw):
    pairs = ("B-a", "B-b")
    return bj.button_whole({k: nb for k in pairs}, {k: nc for k in pairs}, {k: ib for k in pairs},
                           {k: ic for k in pairs}, **kw)


def test_button_whole_names_wholesale_when_real_meals_slow_less_in_both_pairs():
    out = _whole(_shift(NEG, 0.04), ZERO)
    assert out["verdict"] == "통째 쪽"
    assert out["dN"]["B-a"]["mean"] > 0 and out["dN"]["B-a"]["distinct"]


def test_button_whole_needs_both_pairs():
    out = bj.button_whole({"B-a": _shift(NEG, 0.04), "B-b": NEG[::-1]}, {"B-a": NEG, "B-b": NEG},
                          {"B-a": ZERO, "B-b": ZERO}, {"B-a": ZERO, "B-b": ZERO})
    assert out["verdict"] == "가를 수 없음"


def test_button_whole_names_selective_when_only_the_interaction_moves():
    out = _whole(NEG, _shift(ZERO, -0.05))
    assert out["verdict"] == "가려서 쪽"
    assert _whole(_shift(NEG, 0.04), _shift(ZERO, -0.05))["verdict"] == "통째로 줄고 그 위에 가린다"


def test_button_whole_reads_the_opposite_directions_by_their_own_names():
    assert _whole(_shift(NEG, -0.04), ZERO)["verdict"] == "진짜 끼니에는 더 느려진다"
    assert _whole(NEG, _shift(ZERO, 0.05))["verdict"] == "가린다(방향 반대)"


def test_button_whole_refuses_when_the_control_meal_response_does_not_stand():
    out = _whole(_shift(ZERO, 0.04), ZERO, nc=ZERO)
    assert out["verdict"] == "가를 수 없음(대조의 끼니 반응이 안 섬)"
    pos = _whole(_shift(NEG, 0.2), ZERO, nc=_shift(NEG, 0.12))        # 대조의 반응이 양으로 갈려도 안 선 것
    assert pos["verdict"] == "가를 수 없음(대조의 끼니 반응이 안 섬)"


def test_button_whole_scope_narrows_by_natural_meals():
    dn = [-0.050, -0.047, -0.052, -0.049, -0.051, -0.048]
    both = _whole(_shift(NEG, 0.04), ZERO, nat_b={k: _shift(dn, 0.03) for k in ("B-a", "B-b")},
                  nat_c={k: dn for k in ("B-a", "B-b")})
    assert both["scope"] == "심은 끼니와 자연 끼니 모두에서"
    only = _whole(_shift(NEG, 0.04), ZERO, nat_b={k: dn[::-1] for k in ("B-a", "B-b")},
                  nat_c={k: dn for k in ("B-a", "B-b")})
    assert only["scope"] == "심은 끼니에서만: 자연 끼니 앞뒤로는 대조와 못 가른다"
    flat = _whole(_shift(NEG, 0.04), ZERO, nat_b={k: ZERO for k in ("B-a", "B-b")},
                  nat_c={k: ZERO for k in ("B-a", "B-b")})
    assert flat["scope"] == "심은 끼니에서(자연 끼니 잣대는 안 섬)"
    assert "scope" not in _whole(_shift(NEG, 0.04), ZERO)               # 자연 끼니 자료가 없으면 범위를 안 붙인다
    assert "scope" not in _whole(NEG, ZERO, nat_b={k: dn for k in ("B-a", "B-b")}, nat_c={k: dn for k in ("B-a", "B-b")})


def test_cmd_button_whole_reads_the_folder(tmp_path, capsys):
    def mir(n, i, f):
        row = {"NvC": bj.stat(n), "I": bj.stat(i), "FvC": bj.stat(f)}
        return {"summary": {"thrust@1": row}, "reps": [{"seed": 9600 + k} for k in range(6)]}

    def nat(d):
        return {"summary": {"D": bj.stat(d), "R": bj.stat(d)}, "reps": [{"seed": 9800 + k} for k in range(6)]}

    dn = [-0.050, -0.047, -0.052, -0.049, -0.051, -0.048]
    for name in ("B-a", "B-b"):
        (tmp_path / f"miracle-{name}.json").write_text(json.dumps(mir(_shift(NEG, 0.04), ZERO, ZERO)))
        (tmp_path / f"natural-{name}.json").write_text(json.dumps(nat(_shift(dn, 0.03))))
    for name in ("C-a", "C-b"):
        (tmp_path / f"miracle-{name}.json").write_text(json.dumps(mir(NEG, ZERO, NEG)))
        (tmp_path / f"natural-{name}.json").write_text(json.dumps(nat(dn)))
    out_json = tmp_path / "judge.json"
    assert bj.main(["button-whole", str(tmp_path), "--json", str(out_json)]) == 0
    got = json.loads(out_json.read_text())
    assert got["verdict"] == "통째 쪽" and got["scope"] == "심은 끼니와 자연 끼니 모두에서"
    assert got["dF"]["B-a"]["mean"] > 0
    assert "통째 쪽" in capsys.readouterr().out
