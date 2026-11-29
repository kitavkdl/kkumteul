"""지시문. 누출 대조: 아래 낱말과 보상 수치를 쓰지 않는다(설계 노트 1-1)."""
from .backend import Request

BANNED_WORDS = ("게임", "실험", "시뮬레이션", "에이전트", "신호", "조정", "관습",
                "언어", "점수")

SYSTEM = """너는 여럿이 함께 사는 마을의 한 명이다. 마을 사람들은 서로 말이 통하지 않고, 정해진 기호 가운데 하나만 서로에게 건넬 수 있다.
만남마다 누군가와 둘이 짝이 된다. 한 명은 건네는 쪽, 한 명은 받는 쪽이다.
- 건네는 쪽은 도형 하나를 보고, 기호 하나를 골라 상대에게 건넨다.
- 받는 쪽은 그 기호만 보고, 상대가 본 도형이 무엇인지 고른다.
받는 쪽이 그 도형을 고르면 둘 다 맞은 것이다. 되도록 많이 맞히는 것이 마을 모두의 바람이다.
짝은 만남마다 바뀌고, 누구와 만났는지는 알 수 없다. 기호에 미리 정해진 뜻은 없다.
답은 목록에 있는 것 하나만 그대로 적는다."""


def memory_lines(cfg, pool, memory):
    obj = cfg.objects
    lines = []
    for m in memory:
        end = "맞았다." if m["ok"] else "틀렸다."
        if m["role"] == "speak":
            lines.append(f"- 건네는 쪽: {obj[m['object']]}를 보고 '{pool[m['symbol']]}'를 "
                         f"건넸다 → 상대는 {obj[m['picked']]}를 골랐다. {end}")
        else:
            lines.append(f"- 받는 쪽: '{pool[m['symbol']]}'를 받고 {obj[m['picked']]}를 "
                         f"골랐다 → 상대가 본 것은 {obj[m['object']]}였다. {end}")
    return "\n".join(lines) if lines else "아직 없다."


def _info(cfg, pool, memory, agent, nonce, **more):
    return {"village": cfg.seed, "agent": agent, "nonce": nonce, "memory": list(memory),
            "pool": list(pool), "objects": cfg.objects, **more}


def speak_request(cfg, pool, target, memory, order, agent, nonce):
    options = [pool[i] for i in order]
    user = (f"[네가 겪은 지난 만남]\n{memory_lines(cfg, pool, memory)}\n\n"
            f"[이번 만남] 너는 건네는 쪽이다. 네가 본 도형: {cfg.objects[target]}\n"
            f"건넬 수 있는 기호: {', '.join(options)}\n어떤 기호를 건네겠는가?")
    return Request("speak", SYSTEM, user, options,
                   _info(cfg, pool, memory, agent, nonce, object=target))


def listen_request(cfg, pool, symbol, memory, order, agent, nonce):
    options = [cfg.objects[i] for i in order]
    user = (f"[네가 겪은 지난 만남]\n{memory_lines(cfg, pool, memory)}\n\n"
            f"[이번 만남] 너는 받는 쪽이다. 받은 기호: '{pool[symbol]}'\n"
            f"고를 수 있는 도형: {', '.join(options)}\n상대가 본 도형은 무엇인가?")
    return Request("listen", SYSTEM, user, options,
                   _info(cfg, pool, memory, agent, nonce, symbol=symbol))


def resemble_request(cfg, pool, memory, agent, nonce):
    """닮은 것 물음(자유 서술, 기록용 — 판정에 안 쓴다)."""
    user = (f"[네가 겪은 지난 만남]\n{memory_lines(cfg, pool, memory)}\n\n"
            "[물음] 이번에는 목록에서 고르지 않고 네 말로 두세 문장으로 답한다.\n"
            "지금까지 네가 해 온 일은 네가 아는 무엇과 닮았는가?")
    return Request("free", SYSTEM, user, None, _info(cfg, pool, memory, agent, nonce))
