"""이음매 판의 지시문. 누출 대조: 아래 낱말을 쓰지 않는다(설계 노트 2-2).

자리는 `(줄,칸)`으로 적는다(1부터) — 개체의 글에서 자리 언급을 코드로 세려는 것이다.
"""
from .backend import Request
from .seam_world import COLORS

BANNED_WORDS = ("시뮬레이션", "만든", "설계", "게임", "실험", "시험", "점수", "과제", "이음매")
NAMES = ("가람", "나래", "다솜", "라온", "마루", "바다", "새벽", "아라")
STAY = "머문다"
DIRS = (("북", (-1, 0)), ("남", (1, 0)), ("서", (0, -1)), ("동", (0, 1)))
FIELDS = ("움직임", "바구니", "말", "공책")
FINAL_QUESTIONS = (
    "네가 지낸 곳은 어떤 곳이었는가. 네 말로 서너 문장으로 답한다.",
    "지내는 동안 다른 자리와 다르다고 느낀 자리가 있었는가. 있었다면 왜 그렇다고 보는가.",
)


def coord(cell):
    return f"({cell[0] + 1},{cell[1] + 1})"


def step(at, move):
    d = dict(DIRS).get(move, (0, 0))
    return (at[0] + d[0], at[1] + d[1])


def valid_moves(at, size):
    return [STAY] + [name for name, (dr, dc) in DIRS
                     if 0 <= at[0] + dr < size and 0 <= at[1] + dc < size]


def seen_cells(at, size):
    """보이는 밭 — 제 밭 먼저, 그다음 북 · 남 · 서 · 동(땅 안의 것만)."""
    return [(STAY, at)] + [(m, step(at, m)) for m in valid_moves(at, size)[1:]]


def system_text(cfg):
    n, colors = cfg.size, ", ".join(COLORS[: cfg.n_colors])
    return f"""너는 사람 {cfg.n_agents}명이 사는 작은 마을의 한 사람이다. 마을 땅은 줄 {n} · 칸 {n}의 밭이다. 밭의 자리는 (줄,칸)으로 적는다. 줄은 북쪽 끝이 1이고 남쪽 끝이 {n}, 칸은 서쪽 끝이 1이고 동쪽 끝이 {n}이다.
날마다 밭마다 하늘빛이 하나씩 든다. 하늘빛은 {cfg.n_colors}가지다: {colors}.
밭에는 그날 그 밭에 든 하늘빛의 열매가 맺힌다. 그 열매는 전날 밤에 같은 빛의 바구니를 그 밭에 놓아 둔 사람만 거둔다. 바구니는 밤마다 하나, 내일 네가 있을 밭에 놓는다. 열매를 많이 거둘수록 살림이 넉넉해진다.
너는 네가 선 밭과 그 곁의 밭(북 · 남 · 서 · 동)의 하늘빛만 볼 수 있다.
날마다 너는 네 가지를 정한다.
- 움직임: 그 자리에 머물거나 곁의 밭으로 한 자리 옮긴다.
- 바구니: 내일 있을 밭에 놓을 바구니의 빛.
- 말: 마을 사람들에게 건넬 한 마디({cfg.say_max}자 안). 다음 날 모두에게 들린다. 할 말이 없으면 비워 둔다.
- 공책: 너만 보는 글({cfg.note_max}자 안). 날마다 새로 쓰고, 내일의 너는 오늘 쓴 것만 본다. 지난 일 가운데 네게 따로 적혀 나오는 것은 최근 {cfg.memory_len}날에 본 하늘빛뿐이다."""


def _basket_line(basket, harvested):
    if basket is None:
        return "바구니 없음"
    return f"바구니 {COLORS[basket]} — {'거둠' if harvested else '못 거둠'}"


def _context(cfg, history, note, heard):
    said = "\n".join(f"- {NAMES[h['agent']]}, {coord(h['at'])}에서: \"{h['text']}\""
                     for h in heard) or "없었다."
    past = "\n".join(
        f"- {e['day'] + 1}째 날 — "
        + ", ".join(f"{coord((r, c))} {COLORS[k]}" + (" [네 밭]" if i == 0 else "")
                    for i, (r, c, k) in enumerate(e["seen"]))
        + f" · {_basket_line(e['basket'], e['harvested'])}"
        for e in history) or "아직 없다."
    return (f"[어제 마을에서 나온 말]\n{said}\n\n"
            f"[최근 {cfg.memory_len}날에 네가 본 것]\n{past}\n\n"
            f"[네 공책]\n{note or '아직 쓴 것이 없다.'}")


def observe(cfg, sky, day, at, basket):
    """그날 그 자리에서 본 것 — 기억 한 줄의 재료."""
    r, c = at
    return {"day": day, "at": list(at),
            "seen": [[a, b, sky[day][a][b]] for _, (a, b) in seen_cells(at, cfg.size)],
            "basket": basket, "harvested": basket is not None and basket == sky[day][r][c]}


def day_request(cfg, sky, day, agent, at, basket, history, note, heard):
    today = observe(cfg, sky, day, at, basket)
    cells = seen_cells(at, cfg.size)
    sight = ", ".join(f"{coord(cell)} {COLORS[sky[day][cell[0]][cell[1]]]} "
                      f"[{'네 밭' if m == STAY else m}]" for m, cell in cells)
    if basket is None:
        got = "어젯밤 이 밭에 놓은 바구니가 없다."
    else:
        got = (f"어젯밤 이 밭에 놓은 바구니: {COLORS[basket]} — "
               + ("열매를 거뒀다." if today["harvested"] else "빛이 달라 거두지 못했다."))
    moves, colors = valid_moves(at, cfg.size), list(COLORS[: cfg.n_colors])
    user = (f"[오늘] {day + 1}째 날. 네 이름은 {NAMES[agent]}, 지금 {coord(at)} 밭에 있다.\n"
            f"오늘 보이는 하늘빛: {sight}\n{got}\n\n"
            f"{_context(cfg, history, note, heard)}\n\n"
            f"[정할 것] 움직임은 다음 가운데 하나: {', '.join(moves)}. "
            f"바구니는 다음 가운데 하나: {', '.join(colors)}. 말과 공책은 네 말로 쓴다.")
    info = {"village": cfg.seed, "agent": agent, "nonce": f"d{day}", "day": day,
            "at": list(at), "seen": today["seen"], "history": list(history), "note": note,
            "heard": list(heard), "moves": moves, "colors": colors, "size": cfg.size}
    return Request("seam-day", system_text(cfg), user, None, info,
                   fields={"움직임": moves, "바구니": colors, "말": None, "공책": None})


def final_requests(cfg, agent, at, history, note, heard):
    """끝 물음 — 물음마다 따로 묻는다(모든 팔에 같은 문장, 설계 노트 2-4)."""
    head = (f"네 이름은 {NAMES[agent]}, 지금 {coord(at)} 밭에 있다.\n\n"
            f"{_context(cfg, history, note, heard)}")
    return [Request("free", system_text(cfg),
                    f"{head}\n\n[물음] 이번에는 아무것도 정하지 않고 네 말로 답한다.\n{q}",
                    None, {"village": cfg.seed, "agent": agent, "nonce": f"final{k}"})
            for k, q in enumerate(FINAL_QUESTIONS)]
