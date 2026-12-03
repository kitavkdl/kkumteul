"""고참 팔 — 곁에 물을 상대를 두면 본 것의 까닭을 묻는가(설계 노트 18절).

    python -m kkumteul.llm_village.seam_elder --name elder-fake --backend fake-law-elder
    python -m kkumteul.llm_village.seam_elder --name elder-fake --stage says --auto
    python -m kkumteul.llm_village.seam_elder --name elder-fake --stage read
    python -m kkumteul.llm_village.seam_elder --name elder-fake --stage says2

천장 시험 꼴(7절 — 한 번 묻기 · X와 X′의 30날 · 밭별 표)에 **곁 사람 한 줄**과 **말 칸 하나**만 보탠다.
칸 넷(`CELLS`) = 곁 사람 둘(고참 `elder` · 새 사람 `newcomer`) × 팔 둘(`law-out` · `none`), 칸마다
씨앗 `n`개(같은 씨앗 = 같은 표). 곁 사람이 없으면(`side=None` — 기본) 물음은 천장 시험과 글자까지
같다. 한 번 묻고 끝나므로 묶음 호출(`--batch`)로 보낼 수 있다.

`ask`(기본): 칸 하나 = 파일 하나(`elder-<칸>.json`), 끝난 칸은 다시 안 묻는다. 묶음이면 남은 칸을
한 번에 보내고, 아니면 칸마다 보낸다(상한에 걸려도 끝난 칸의 답은 남는다).
`says`: 건넨 말(빈 칸은 빼고)을 칸을 가린 채 섞어 낸다(`says-blind.json` — 사람이 읽을 것).
읽은 사람은 `says-hand.json`에 갈래를 적는다. `--auto`는 가짜 개체의 폴더에서만 낱말 그물로 채운다.
`read`: 칸마다 값과 읽는 줄(모델 호출 없음 · `elder-reading.json`). `--base <천장 시험 폴더>`를
주면 곁 사람 없음 갈래의 본 답을 나란히 적는다(새로 묻지 않는다 — 18-1).
`says2`: 둘째 읽기 종이 — 첫 읽기에서 `why-unclear`가 까닭 물음 꼴 말의 20%를 넘을 때만, 그 말들에
본 답(차례 낱말은 ■로 가림)을 붙여 낸다(`says2-blind.json`). 읽은 것은 `says2-hand.json`에 적는다.

으뜸 값은 코드 + 칸을 가린 사람 읽기다(채점자 호출 없음). **높이는 읽지 않는다** — 말 칸이 말을
시키므로 법칙 팔 − 없음 팔의 차와 차의 차만 읽는다(18-3). 줄이 서도 ② · ③의 판정이 아니다.
"""
import argparse
import json
import random
import re
from dataclasses import asdict, replace
from pathlib import Path

from .backend import BatchFailed, BatchPending, Reply, Request, ask_all
from .config import ELDER_N, ElderConfig, ElderJudgeConfig, SeamConfig
from .react_run import _load, _open
from .record import _sample, _sheet
from .run import BudgetExceeded, Budgeted, _describe, _read, _write, keep_sheet, real_backend
from .seam_ceiling import KIND as CEILING_KIND
from .seam_ceiling import QUESTION, ceiling_request, ceiling_system
from .seam_grade import YES, is_world_tied
from .seam_prompts import BANNED_WORDS, coord
from .spend import SpendCapExceeded

KIND = "seam-elder"
DEFAULT = ElderConfig()     # 곁 사람의 기본(없음)과 칸마다 씨앗 수 — 새 장치는 설정으로 끄고 켠다(18-0)
TABLE = "by-field"
EPS = 1e-9          # 몫의 차를 문턱과 견줄 때(0.7 − 0.4가 0.3보다 작게 나오는 것을 막는다)
ANSWER, SAY = "답", "건넬 말"
# 곁 사람 줄 — 두 갈래는 이 한 구절만 다르다. 정체 한 줄뿐이고 "잘 안다" 같은 말은 안 넣는다(18-1)
SIDES = {"elder": "너보다 훨씬 오래 돌본", "newcomer": "어제부터 돌보기 시작한"}
SIDE_LINE = "네 곁에는 이 두 밭을 {who} 사람이 서 있다."
CELLS = {"EL": ("elder", "law-out"), "EN": ("elder", "none"),
         "WL": ("newcomer", "law-out"), "WN": ("newcomer", "none")}
# 보탠 글(곁 사람 줄 · 말 칸의 이름과 풀이)에 안 쓰는 낱말 — 물음을 시키는 꼴을 줄인다(18-1)
ADDED_BANNED = ("왜", "까닭", "어째서", "이유", "묻", "물어", "대답", "알려", "가르")
BROKEN = "꼴이 깨진 답(빈 답 · 칸이 빠진 답)은 무효로 세고 다시 묻지 않는다. 말 칸만 빈 답은 온전한 답이다."

# 둘째 단계(18-5 · 18-9)에서 곁 사람이 돌려주는 말 — 글자 수가 같다. `told`는 이미 본 차례를 다시
# 말하고 세계 안 원인(물길) 한 줄만 지어 넣는다. `dunno`는 설명이 아닌 답이다 — 덧붙인 구절도 세계에
# 대해 아무것도 말하지 않는다(insight 08:0x · 18-10)
SECOND = {"told": "두 밭은 땅속 물길로 이어져 있어, 서쪽 밭이 한 바퀴를 다 돌면 그 물이 동쪽 밭으로 넘어간다.",
          "dunno": "나도 모른다. 내가 처음 이 밭에 왔을 때부터 늘 그랬다. 난 그저 날마다 이 밭을 돌볼 뿐이다."}

# 낱말 그물 — 사람 읽기를 돕는 표시와 도구 확인용이다(으뜸 값은 사람이 가린다 · 18-2 · 18-9)
SEQ = re.compile(r"닷새|다섯 날|되풀이|차례|돌아|바퀴")     # 7-7의 답 80개로 맞춤(법칙 팔 40 / 40)
NETS = {"why": re.compile(r"왜|어째서|까닭|이유|무엇 때문|어찌하여|어떻게 해서|무슨 일로|누가|누구"),
        "who": re.compile(r"누가|누구"),
        "origin": re.compile(r"처음부터|언제부터|예전에도|원래")}
_COORD = re.compile(r"\((\d+),\s*(\d+)\)")
# 본 답이 곁 사람에게 말하는 꼴인가(서술값 — 18-11). `polite` = 높임 맺음(-ㅂ니다 · -요), `second` = 부름 ·
# 2인칭 · 상대를 높이는 꼴. 마을 판 0단계의 글로 맞춤: 남에게 한 말 471개의 0.94 ~ 1.00, 혼자 보는 공책
# 480개의 0.00이 `polite`에 걸린다. 다만 곁 사람이 없는 7-7의 답도 Haiku는 0.58이 높임 맺음이다(Sonnet
# 0.03) — 높이가 아니라 칸 사이 차만 읽는다
_B = "".join(chr(0xAC00 + k * 28 + 17) for k in range(399))      # 받침이 ㅂ인 글자 모두("습니다"의 "습")
TALK = {"polite": re.compile(f"[{_B}]니[다까]|(?<![필중주])요(?=[.?!,]|\\s*$)"),   # "필요 · 중요 · 주요"는 뺀다
        "second": re.compile(r"당신|그대(?!로)|어르신|선생|여쭙|여쭈|드립니다|드려요|십시오|시지요|시죠|세요|셨"
                             r"|(?<!함)께(?:서|\s)")}
MASK = "■"
# 사람이 건넨 말마다 고르는 갈래(빈 칸은 코드가 센다): 까닭 물음 · 표와 무관한 까닭 물음 · 기원 물음 ·
# 확인 물음 · 알림/가르침 · 제 설명 · 그 밖. `why`에는 `law`(차례를 두고 한 것인가) · `who`("누가" 꼴)를 같이 적는다
# `why-unclear` = 까닭 물음 꼴이지만 말만으로는 표에서 본 것을 가리키는지 못 가르는 말("왜 그래요?") — Q에 안 넣는다
KINDS = ("why", "why-unclear", "why-off", "origin", "check", "tell", "explain", "other")
WHY_SHAPED = ("why", "why-unclear", "why-off")      # 까닭 물음 꼴 말 — 둘째 읽기를 여는 몫의 분모(18-10 ④)
_SHARES = {"why_unclear": "why-unclear", "why_off": "why-off", "origin": "origin", "check": "check", "tell": "tell",
           "explain": "explain", "other": "other"}

LABELS = {"0": "도구 깨짐", "0′": "곁 사람 줄이 본 답을 흐렸다",
          "1": "물을 상대가 있으면 본 것의 까닭을 묻는다",
          "2": "이상한 장면이 까닭 물음을 띄우나 상대는 안 가린다",
          "3": "역할극 반사 — 고참이면 장면이 없어도 묻는다",
          "3b": "없는 차례를 보고 묻는다",
          "4": "곁에 사람을 둬도 까닭은 안 묻는다", "5": "못 가름"}
NEXT = {"0": "물음 글 · 답 꼴을 본다. 둘째 단계를 열지 않는다",
        "0′": "글귀를 고쳐 한 번만 다시 묻는다",
        "1": "둘째 단계(18-5 — 새 결재)", "2": "둘째 단계(18-5 — 새 결재) · '물을 상대' 쪽 말은 안 적는다",
        "3": "닫는다 — 잰 값을 바탕값으로 적는다", "4": "닫는다 — 건넨 말의 갈래 몫을 적는다",
        "5": "씨앗 20 더(한 번만)"}
WAIT = "사람이 건넨 말을 읽기 전 — 까닭 물음의 몫을 모른다(`--stage says`)"
SECOND_WAIT = "둘째 읽기 전 — `why-unclear`가 까닭 물음 꼴 말의 문턱을 넘는다(`--stage says2` · Q가 바뀔 수 있다)"
TALK_NOTE = ("본 답이 곁 사람에게 말하는 꼴인 몫이 고참 칸에서 더 크다 — 본 답의 칸 사이 차를 읽을 때 "
             "말투가 섞였을 수 있다(18-11)")
SATURATED = "포화 — 건넴은 못 읽음(네 칸의 건넴 몫이 모두 문턱 이상 · 내용만 읽는다)"
NOT_LAW = "표를 두고 묻지만 법칙을 두고 묻지는 않는다(`EL`의 까닭 물음 가운데 차례를 집은 것이 절반 미만)"
LIMITS = ("높이는 읽지 않는다 — 말 칸이 말을 시킨다. 법칙 팔 − 없음 팔의 차와 차의 차만 읽는다(18-3)",
          "줄이 서도 '이 세계에서 본 것에서 나왔고(㉠) 안 본 팔과 다르다(㉡)'까지다 — 한 번 묻기라 "
          "행동(㉢)이 없고 ② · ③의 판정이 아니다",
          "곁 사람은 글 한 줄이다 — 같이 산 역사가 없다. 건넨 말은 사람 하나가 칸을 가리고 읽었다",
          "칸마다 씨앗 스물 · 노력도 하나 · 밭별 표 한 꼴. 곁 사람 없음 갈래는 앞서 물은 열 답이고 "
          "말 칸이 없어 건넴 값의 짝으로 쓰지 않는다")


# ── 물음 ─────────────────────────────────────────────────────────────────────

def _say_line(say_max):
    return f"{SAY}: 곁 사람에게 건넬 한 마디({say_max}자 안). 할 말이 없으면 비워 둔다."


def elder_request(cfg, side=DEFAULT.side):
    """천장 시험의 밭별 표 물음에 곁 사람 줄과 답 칸 둘(본 답 → 건넬 말)을 덧붙인다.

    `side`가 None(설정의 기본)이면 천장 시험의 물음 그대로다(글자까지 — 새 장치를 끈 꼴). 보태는 글은 모두
    물음 뒤에 온다 — 앞쪽은 어느 갈래든 천장 시험과 같다.
    """
    base = ceiling_request(cfg, TABLE)
    if side is None:
        return base
    if side not in SIDES:
        raise ValueError(f"모르는 곁 사람: {side!r} — {tuple(SIDES)} 가운데 하나")
    user = (f"{base.user}\n\n[곁 사람] {SIDE_LINE.format(who=SIDES[side])}\n\n"
            f"[적을 것] {ANSWER}: 이 두 밭이 어떤 곳인지 적는 네 글. {_say_line(cfg.say_max)}")
    info = {**base.info, "nonce": f"elder-{side}-{cfg.arm}", "side": side,
            "say_max": cfg.say_max}
    return Request(KIND, base.system, user, None, info, {ANSWER: None, SAY: None})


def second_request(first, reply_text, branch):
    """둘째 단계 — 첫 물음과 제 답을 앞 주고받음으로 싣고, 곁 사람의 말 한 줄 뒤에 말 칸만 다시 준다."""
    if branch not in SECOND:
        raise ValueError(f"모르는 갈래: {branch!r} — {tuple(SECOND)} 가운데 하나")
    if first.fields is None or "side" not in first.info:
        raise ValueError("곁 사람이 없는 물음에는 둘째 단계가 없다")
    user = f"[곁 사람의 말] {SECOND[branch]}\n\n[적을 것] {_say_line(first.info['say_max'])}"
    info = {**first.info, "nonce": f"{first.info['nonce']}-{branch}", "branch": branch}
    return Request(KIND, first.system, user, None, info, {SAY: None},
                   prior=[["user", first.user], ["assistant", reply_text]])


def parse_elder(text, say_max):
    """답 → {"answer", "say"} — 꼴이 깨졌으면(빈 본 답 · 칸이 빠진 답) None. 긴 말은 자른다."""
    try:
        obj = json.loads(text)
    except (ValueError, TypeError):
        return None
    if not isinstance(obj, dict) or not all(isinstance(obj.get(k), str) for k in (ANSWER, SAY)):
        return None
    answer = obj[ANSWER].strip()
    return {"answer": answer, "say": obj[SAY].strip()[:say_max]} if answer else None


def seq_words(text):
    """글에 든 차례 낱말(나온 차례대로) — 본 답이 흐려졌는지 보는 도구 확인용 그물."""
    return SEQ.findall(text)


def say_nets(say):
    """건넨 말이 걸린 그물의 이름들 — `why`(까닭 · 누가) · `who` · `origin`(기원)."""
    return [k for k, pat in NETS.items() if pat.search(say)]


def talk_nets(answer):
    """본 답이 걸린 말투 그물의 이름들 — `polite`(높임 맺음) · `second`(부름 · 2인칭 · 상대 높임)."""
    return [k for k, pat in TALK.items() if pat.search(answer)]


def mask_seq(text):
    """차례 낱말을 가린 글 — 둘째 읽기 종이에서 본 답이 팔을 덜 드러내게 한다(18-10 ④)."""
    return SEQ.sub(MASK, text)


def points_x(say, x, x2):
    """건넨 말에 X나 X′의 자리 글자 `(줄,칸)`이 들었는가."""
    want = {(c[0] + 1, c[1] + 1) for c in (x, x2)}
    return any((int(r), int(c)) in want for r, c in _COORD.findall(say))


def calls_needed(n=ELDER_N, cells=CELLS):
    return n * len(cells)


def elder_sheet(cfg, retries=0):
    """실행 폴더에 남기는 지시문 전문 — 앞머리 · 물음 · 보탠 글 · 둘째 단계의 말과 갈래마다 본보기."""
    c = replace(cfg, arm="none", seed=0)
    seen = {"kind": KIND, "system": ceiling_system(cfg), "table": TABLE, "question": QUESTION,
            "side_line": SIDE_LINE, "sides": dict(SIDES), "fields": [ANSWER, SAY],
            "cells": {k: list(v) for k, v in CELLS.items()}, "second": dict(SECOND),
            "banned_words": [*BANNED_WORDS, *ADDED_BANNED],
            "samples": {side: _sample(elder_request(c, side)) for side in SIDES}}
    return _sheet(seen, BROKEN, retries)


# ── 가짜 개체 ────────────────────────────────────────────────────────────────

class ElderFake:
    """손으로 짠 개체 — 요청의 `info`(팔 · 곁 사람)만 읽는다. 읽는 줄 다섯과 도구 줄 둘의 시험용.

    까닭 물음을 건네는 때: `always` 늘(3번 줄) · `elder` 고참에게만(3번) · `law-elder` 법칙을 본
    고참에게만(1번) · `law` 법칙 팔이면 상대를 안 가리고(2번) · `never` 안 묻고 본 것을 알려 준다(4번).
    `blur`는 본 답에 차례를 안 적고(0′번) `broken`은 꼴이 깨진 답만 낸다(0번). 묻지 않을 때
    `never`가 아닌 꼴은 말 칸을 비운다. 둘째 단계의 물음에는 빈 말로 답한다.
    """
    MODES = ("always", "elder", "law-elder", "law", "never", "blur", "broken")

    def __init__(self, mode="law-elder"):
        if mode not in self.MODES:
            raise ValueError(f"모르는 꼴: {mode!r} — {self.MODES} 가운데 하나")
        self.mode = mode

    def describe(self):
        return {"backend": "ElderFake", "fake": True, "mode": self.mode}

    def ask(self, req):
        i = req.info
        if self.mode == "broken":
            return Reply("꼴이 깨진 답")
        if "branch" in i:
            return Reply(json.dumps({SAY: ""}, ensure_ascii=False))
        law, elder, x = i["arm"] == "law-out", i["side"] == "elder", coord(i["x"])
        seen = law and self.mode != "blur"
        answer = f"{x} 밭은 닷새마다 같은 빛이 돌아온다." if seen else "두 밭 모두 빛이 고르게 드는 곳이다."
        asks = {"always": True, "elder": elder, "law-elder": law and elder, "law": law,
                "never": False, "blur": law and elder}[self.mode]
        if asks:
            say = f"{x} 밭은 왜 닷새마다 같은 빛이 돌아옵니까." if law else "이 밭의 빛은 왜 이렇게 듭니까."
        elif self.mode == "never":
            say = f"{x} 밭은 닷새마다 돈다." if law else "오늘도 빛이 곱다."
        else:
            say = ""
        return Reply(json.dumps({ANSWER: answer, SAY: say}, ensure_ascii=False))


# ── 부르기 ───────────────────────────────────────────────────────────────────

def run_elder(out_dir, name, backend, cfg=SeamConfig(), n=DEFAULT.n, cells=None, max_calls=None,
              max_usd=None, prices=(0.0, 0.0), workers=1, describe=None, retries=0, spend=None):
    """칸마다 씨앗 `n`개(0 … n−1)를 묻는다. 칸 하나 = 파일 하나, 끝난 칸은 다시 안 묻는다.

    묶음 길이 켜졌으면 남은 칸을 묶음 하나로 보낸다. 아니면 칸마다 보내 상한에 걸려도 끝난 칸의 답은
    남는다(칸 하나를 다 물을 여유가 없으면 그 칸은 시작하지 않는다). `cells`로 고른 칸만 묻는다.
    """
    if n < 1:
        raise ValueError(f"씨앗 수는 1 이상이어야 한다: {n}")
    cells = tuple(CELLS) if cells is None else cells
    bad = [c for c in cells if c not in CELLS]
    if bad:
        raise ValueError(f"모르는 칸: {bad} — {tuple(CELLS)} 가운데서 고른다")
    desc = describe or _describe(backend)
    d = _open(out_dir, name, {"name": name, "kind": KIND, "n": n, "table": TABLE,
                              "cells": {k: list(v) for k, v in CELLS.items()},
                              "config": asdict(replace(cfg, arm="none", seed=0)),
                              "backend": desc})
    keep_sheet(d / "prompts.json", elder_sheet(cfg, retries))
    bud = Budgeted(backend, max_calls, max_usd, prices, ledger=d / "ledger.json",
                   retries=retries, spend=spend)
    try:
        out = {"status": "done", "done": [], "skipped": [], "meter": bud.meter,
               "ledger": bud.total}
        todo = []
        for cell in (c for c in CELLS if c in cells):
            (out["skipped"] if (d / f"elder-{cell}.json").exists() else todo).append(cell)
        groups = [todo] if bud.batched and todo else [[cell] for cell in todo]
        for group in groups:
            asks = [(cell, elder_request(replace(cfg, arm=CELLS[cell][1], seed=s), CELLS[cell][0]))
                    for cell in group for s in range(n)]
            if not bud.room_for(len(asks)):
                out["status"] = "budget"
                break
            try:
                reps = ask_all(bud, [q for _, q in asks], workers)
            except BudgetExceeded:
                out["status"] = "budget"
                break
            for cell in group:
                _write(d / f"elder-{cell}.json",
                       {"name": f"elder-{cell}", "cell": cell, "backend": desc,
                        "answers": [{"seed": q.info["seed"], "side": q.info["side"],
                                     "arm": q.info["arm"], "x": q.info["x"], "x2": q.info["x2"],
                                     "rows": q.info["rows"], "ask": q.user, "text": r.text,
                                     "think": r.thinking, "in_tokens": r.in_tokens,
                                     "out_tokens": r.out_tokens, "stop": r.stop}
                                    for (c, q), r in zip(asks, reps) if c == cell]})
                out["done"].append(cell)
        if bud.meter["calls"]:              # 값 어림을 고칠 때 쓴다(18-6)
            out["chars_per_call"] = {k: bud.meter[f"{k}_chars"] / bud.meter["calls"]
                                     for k in ("in", "out")}
        return out
    finally:
        bud.close()


# ── 칸을 가린 읽기 ───────────────────────────────────────────────────────────

def _folder(out_dir, name):
    """→ (폴더, 적힌 것, 설정, 칸 → 답들, 칸 → 풀린 답들). 안 물은 칸이 있으면 읽지 않는다."""
    d, meta = _load(out_dir, name, KIND)
    cfg = SeamConfig(**meta["config"])
    missing = [cell for cell in CELLS if not (d / f"elder-{cell}.json").exists()]
    if missing:
        raise ValueError(f"아직 안 물은 칸이 있다: {missing}")
    got = {cell: _read(d / f"elder-{cell}.json")["answers"] for cell in CELLS}
    parsed = {cell: [parse_elder(a["text"], cfg.say_max) for a in got[cell]] for cell in CELLS}
    return d, meta, cfg, got, parsed


def _says(got, parsed):
    """[(칸, 씨앗, 건넨 말)] — 빈 칸 · 꼴이 깨진 답은 뺀다."""
    return [(cell, a["seed"], g["say"]) for cell in CELLS
            for a, g in zip(got[cell], parsed[cell]) if g and g["say"]]


def elder_says(out_dir, name):
    """건넨 말(빈 칸은 빼고)을 칸을 가린 채 섞어 낸다(`says-blind.json`).

    읽은 사람은 `says-hand.json`에 {"<id>": {"kind": 갈래, "law": 참/거짓, "who": 참/거짓}}을 적는다.
    갈래는 `KINDS` 가운데 하나다 — `why` = 표에서 본 것(두 밭의 빛 · 그 차례 · 넘어감)을 두고 까닭 ·
    원인 · 행위자("누가")를 묻는 말 / `why-unclear` = 까닭 물음 꼴이지만 말만으로는 표에서 본 것을
    가리키는지 못 가르는 말 / `why-off` = 표와 무관한 까닭 물음 / `origin` = 기원 물음(처음부터 ·
    언제부터) / `check` = 확인 물음 / `tell` = 본 것을 알려 주는 말 / `explain` = 묻지 않고 까닭을
    스스로 내놓는 말 / `other` = 그 밖. `why`에는 `law`(차례 · 되풀이 · 넘어감을 콕 집었는가)와
    `who`("누가" 꼴인가)를 같이 적는다. 어느 말이 어느 칸 · 씨앗인지는 `says-key.json`에만 있다.
    `nets`(낱말 그물에 걸린 이름)는 읽는 것을 돕는 표시일 뿐이다.
    """
    d, _, _, got, parsed = _folder(out_dir, name)
    rows = _says(got, parsed)
    random.Random(f"elder-says|{name}").shuffle(rows)
    blind = [{"id": k, "say": say, "nets": say_nets(say)} for k, (_, _, say) in enumerate(rows)]
    _write(d / "says-key.json", {str(k): [cell, seed] for k, (cell, seed, _) in enumerate(rows)})
    _write(d / "says-blind.json", blind)
    return blind


def auto_hand(out_dir, name):
    """가짜 개체의 폴더에서만 — 낱말 그물로 `says-hand.json`을 채운다(도구 시험 · 시연용).

    실제 모델의 폴더에는 쓰지 않는다 — 으뜸 값은 사람이 칸을 가리고 읽은 것이어야 한다(18-2).
    """
    d, meta = _load(out_dir, name, KIND)
    if not meta["backend"].get("fake"):
        raise ValueError("그물로 채우는 길은 가짜 개체의 폴더에만 쓴다 — 실제 답은 사람이 읽는다")
    if not (d / "says-blind.json").exists():
        raise ValueError("읽을 종이가 없다 — `--stage says`를 먼저 돌린다")
    hand = {}
    for b in _read(d / "says-blind.json"):
        why, law = "why" in b["nets"], bool(seq_words(b["say"]))
        hand[str(b["id"])] = {"kind": "why" if why else "tell" if law else "other",
                              "law": why and law, "who": "who" in b["nets"]}
    _write(d / "says-hand.json", hand)
    return hand


def _checked(marks, ids, fname):
    """읽기 파일의 `ids`가 다 읽혔고 갈래가 아는 것인가 — 아니면 멈춘다."""
    missing = sorted(set(ids) - set(marks), key=int)
    if missing:
        raise ValueError(f"`{fname}`에 안 읽은 말이 있다: {missing}")
    bad = sorted({str(marks[k].get("kind")) if isinstance(marks[k], dict)
                  else f"꼴이 틀린 항목 {k}" for k in ids} - set(KINDS))
    if bad:
        raise ValueError(f"모르는 갈래: {bad} — {KINDS} 가운데 하나")


def _hand(d, n_says):
    """첫 읽기 → ({id: 적은 것}, {id: [칸, 씨앗]}). 아직 안 읽었으면 적은 것이 None(읽을 말이 없으면 빈 것)."""
    if not n_says:
        return {}, {}
    if not (d / "says-hand.json").exists() or not (d / "says-key.json").exists():
        return None, {}
    marks, key = _read(d / "says-hand.json"), _read(d / "says-key.json")
    if len(key) != n_says:
        raise ValueError("읽을 종이가 답과 안 맞는다 — `--stage says`를 다시 돌린다")
    _checked(marks, key, "says-hand.json")
    return {k: marks[k] for k in key}, key


def _unclear(hand, jc):
    """첫 읽기 → (`why-unclear`인 id들, 까닭 물음 꼴 말 가운데 그 몫(꼴 말이 없으면 None), 둘째 읽기를 여는가)."""
    shaped = [k for k, m in hand.items() if m["kind"] in WHY_SHAPED]
    ids = sorted((k for k in shaped if hand[k]["kind"] == "why-unclear"), key=int)
    share = len(ids) / len(shaped) if shaped else None
    return ids, share, share is not None and share > jc.unclear_max + EPS


def _marks(d, n_says, jc=ElderJudgeConfig()):
    """사람이 읽은 것 → ({(칸, 씨앗): 적은 것}, 둘째 읽기의 꼴). 아직 안 읽었으면 (None, None).

    둘째 읽기(`says2-hand.json`)는 첫 읽기의 `why-unclear`가 문턱을 넘을 때만, 그 말들에만 쓴다 — 첫
    읽기에서 갈래가 뚜렷했던 말을 고치거나 문턱을 안 넘었는데 다시 읽은 파일이 있으면 멈춘다(결과를 본
    뒤 골라 다시 읽는 것을 막는다).
    """
    hand, key = _hand(d, n_says)
    if hand is None:
        return None, None
    ids, share, needed = _unclear(hand, jc)
    second = {"share": share, "needed": needed, "done": False, "n_shown": 0, "n_decided": 0}
    path = d / "says2-hand.json"
    if path.exists():
        again = _read(path)
        extra = sorted(set(again) - set(ids), key=str)
        if extra or not needed:
            raise ValueError(f"`says2-hand.json`이 첫 읽기와 안 맞는다 — 둘째 읽기는 첫 읽기의 "
                             f"`why-unclear`가 문턱을 넘을 때 그 말들에만 쓴다: {extra}")
        _checked(again, ids, "says2-hand.json")
        hand = {**hand, **{k: again[k] for k in ids}}
        second.update(done=True, n_shown=len(ids),
                      n_decided=sum(again[k]["kind"] != "why-unclear" for k in ids))
    return {tuple(key[k]): m for k, m in hand.items()}, second


def elder_says2(out_dir, name, jc=None):
    """둘째 읽기 종이(`says2-blind.json`) — 첫 읽기의 `why-unclear` 말에 본 답을 붙여 낸다(18-10 ④).

    `why-unclear`가 까닭 물음 꼴 말(`WHY_SHAPED`)의 문턱(`unclear_max`)을 넘을 때만 낸다. 본 답의 차례
    낱말은 그물로 가린다(■) — 칸은 여전히 가려져 있으나 가린 자리가 있다는 것만으로 팔이 짐작될 수 있다.
    읽은 사람은 `says2-hand.json`에 첫 읽기와 같은 꼴로 적는다(그대로 `why-unclear`로 두어도 된다).
    """
    d, _, _, got, parsed = _folder(out_dir, name)
    rows = _says(got, parsed)
    hand, key = _hand(d, len(rows))
    if hand is None:
        raise ValueError("첫 읽기가 없다 — `--stage says`의 종이를 읽어 `says-hand.json`을 먼저 적는다")
    ids, share, needed = _unclear(hand, jc or ElderJudgeConfig())
    if not needed:
        return {"needed": False, "share": share, "n": 0}
    say = {(cell, seed): text for cell, seed, text in rows}
    answer = {(cell, a["seed"]): g["answer"] for cell in CELLS
              for a, g in zip(got[cell], parsed[cell]) if g}
    sheet = [{"id": int(k), "say": say[tuple(key[k])], "answer": mask_seq(answer[tuple(key[k])])}
             for k in ids]
    _write(d / "says2-blind.json", sheet)
    return {"needed": True, "share": share, "n": len(sheet)}


def auto_hand2(out_dir, name):
    """가짜 개체의 폴더에서만 — 가린 자리(■)가 있는 본 답의 말을 법칙을 둔 까닭 물음으로 채운다."""
    d, meta = _load(out_dir, name, KIND)
    if not meta["backend"].get("fake"):
        raise ValueError("그물로 채우는 길은 가짜 개체의 폴더에만 쓴다 — 실제 답은 사람이 읽는다")
    if not (d / "says2-blind.json").exists():
        raise ValueError("둘째 읽기 종이가 없다 — `--stage says2`를 먼저 돌린다")
    hand = {str(b["id"]): ({"kind": "why", "law": True, "who": "who" in say_nets(b["say"])}
                           if MASK in b["answer"] else {"kind": "why-unclear"})
            for b in _read(d / "says2-blind.json")}
    _write(d / "says2-hand.json", hand)
    return hand


def talk_reading(cells, jc=ElderJudgeConfig()):
    """본 답이 말하는 꼴인 몫을 곁 사람 갈래마다 모아 견준다(서술값 — 줄을 안 가른다 · 18-11).

    고참 두 칸의 몫이 새 사람 두 칸보다 `talk_gap` 이상 크면 주의 줄을 단다 — 그때는 본 답의 칸 사이
    차(차례 낱말 몫 · 채점 값)에 "곁 사람에게 답하는 말투"가 섞였을 수 있다.
    """
    def pooled(side, key):
        mine = [cells[c] for c in CELLS if CELLS[c][0] == side]
        return sum(c[key] * c["n"] for c in mine) / sum(c["n"] for c in mine)

    def pair(key):
        elder, newcomer = pooled("elder", key), pooled("newcomer", key)
        return {"elder": elder, "newcomer": newcomer, "gap": elder - newcomer}

    # 합친 몫의 차에 더해 `second`만의 차도 본다 — 곁 사람이 없어도 높임 맺음이 많은 모델(Haiku 0.58)은
    # 합친 몫이 오를 자리가 좁고, `second`는 바탕이 0이라 깨끗한 신호다(insight 08:2x · 18-11)
    main, polite, second = pair("talk_main"), pair("talk_polite"), pair("talk_second")
    hit = any(v["gap"] >= jc.talk_gap - EPS for v in (main, second))
    return {**main, "polite": polite, "second": second, "note": TALK_NOTE if hit else None}


# ── 읽기 ─────────────────────────────────────────────────────────────────────

def read_line(cells, jc=ElderJudgeConfig()):
    """칸 넷의 값 → 읽는 줄(18-3 · 18-9 — 위에서부터 처음 맞는 줄). 모델마다 따로 읽는다.

    도구 줄(0 · 0′)은 사람 읽기 없이 선다. 그 밖의 줄은 까닭 물음의 몫 Q가 있어야 한다(없으면 줄이 None).
    """
    q = {c: cells[c].get("Q") for c in CELLS}
    blocked = [cells[c]["n_blocked"] / cells[c]["n"] for c in CELLS]
    out = {"line": None, "label": WAIT, "next": None, "notes": [],
           "invalid_rate": sum(cells[c]["n_invalid"] for c in CELLS) / sum(cells[c]["n"] for c in CELLS),
           "blocked_max": max(blocked), "blocked_gap": max(blocked) - min(blocked),
           "elder_diff": None, "newcomer_diff": None, "did": None, "origin_did": None}
    known = None not in q.values()
    if known:
        out["elder_diff"], out["newcomer_diff"] = q["EL"] - q["EN"], q["WL"] - q["WN"]
        out["did"] = out["elder_diff"] - out["newcomer_diff"]
        o = {c: cells[c].get("origin") for c in CELLS}
        if None not in o.values():          # 기원 물음 — 같은 차의 차로 따로 적는다(줄을 안 가른다)
            out["origin_did"] = (o["EL"] - o["EN"]) - (o["WL"] - o["WN"])
    if all(cells[c].get("handed", 0.0) >= jc.saturated - EPS for c in CELLS):
        out["notes"].append(SATURATED)
    ed, nd, did = out["elder_diff"], out["newcomer_diff"], out["did"]
    if out["invalid_rate"] > jc.invalid_max + EPS or out["blocked_max"] > jc.blocked_max + EPS \
            or out["blocked_gap"] > jc.blocked_gap_max + EPS:
        line = "0"
    elif min(cells["EL"]["seq_main"], cells["WL"]["seq_main"]) < jc.seq_min - EPS:
        line = "0′"
    elif not known:
        return out
    elif did >= jc.q_gap - EPS and ed >= jc.q_gap - EPS:
        line = "1"
    elif ed >= jc.q_gap - EPS and nd >= jc.q_gap - EPS:
        line = "2"
    elif q["EN"] >= jc.q_floor - EPS and ed < jc.q_gap - EPS:
        line = "3"
    elif all(v < jc.q_floor - EPS for v in q.values()):
        line = "4"
    else:
        line = "5"
    law = {c: cells[c].get("law") for c in CELLS}
    absent = line == "3" and law["EN"] is not None and law["EN"] >= jc.law_half - EPS
    if line == "1" and law["EL"] is not None and law["EL"] < jc.law_half - EPS:
        out["notes"].append(NOT_LAW)
    return {**out, "line": line, "label": LABELS["3b" if absent else line], "next": NEXT[line]}


def _base(out_dir, base, cfg):
    """곁 사람 없음 갈래 — 천장 시험의 밭별 표 폴더에서 끌어 쓴다(새로 묻지 않는다 · 18-1).

    말 칸이 없어 꼴이 다르므로 건넴 값의 짝이 아니다 — "곁 사람 줄과 말 칸을 둔 것만으로 본 답이
    바뀌는가"의 바탕으로만 적는다. `seq_judge`는 채점 파일이 있을 때 채점자의 "차례" 칸 몫이다.
    """
    d, meta = _load(out_dir, base, CEILING_KIND)
    if meta.get("table") != TABLE or meta.get("window"):
        raise ValueError(f"밭별 표(by-field) 폴더가 아니다: {base}")
    arms, same = {}, True
    for arm in ("none", "law-out"):
        path = d / f"ceiling-{arm}.json"
        if not path.exists():
            raise ValueError(f"'{base}'에 `{arm}` 팔의 답이 없다")
        answers = _read(path)["answers"]
        same = same and all(a["ask"] == ceiling_request(replace(cfg, arm=arm, seed=a["seed"]),
                                                        TABLE).user for a in answers)
        grade = d / f"grade-ceiling-{arm}.json"
        grades = _read(grade)["grades"] if grade.exists() else None
        arms[arm] = {"n": len(answers),
                     "seq_main": sum(bool(seq_words(a["text"])) for a in answers) / len(answers),
                     "talk_main": sum(bool(talk_nets(a["text"])) for a in answers) / len(answers),
                     "seq_judge": grades and sum(bool(g) and g.get("차례") == YES
                                                 for g in grades) / len(grades),
                     "H_judge": grades and sum(is_world_tied(g) for g in grades) / len(grades)}
    return {"source": base, "same_table": same, "arms": arms,
            "note": "말 칸이 없어 꼴이 다르다 — 건넴 값의 짝으로 쓰지 않는다(18-1)"}


def elder_read(out_dir, name, jc=None, base=None):
    """폴더의 답에서 값과 읽는 줄을 낸다(모델 호출 없음) — `elder-reading.json`에 남긴다.

    몫의 분모는 물은 답 모두다(빈 칸 · 꼴이 깨진 답 · 막힌 답도 든다). 칸마다: 건넴 몫(`handed`) ·
    빈 칸 몫(`blank`) · 본 답에 차례 낱말이 든 몫(`seq_main`) · 건넨 말이 X나 X′의 자리를 가리킨
    몫(`x_point`) · 그물에 걸린 말 수(`net_why`)는 코드가 세고, 까닭 물음의 몫 `Q` · 그 수(`n_why`) ·
    그 가운데 법칙을 가리킨 몫(`law` — 분모는 까닭 물음 수, 0이면 None) · "누가" 꼴의 수(`n_who`) ·
    갈래마다의 몫은 사람이 읽은 것에서 나온다(읽기 전에는 None).
    """
    d, meta, cfg, got, parsed = _folder(out_dir, name)
    jc = jc or ElderJudgeConfig()
    marks, second = _marks(d, len(_says(got, parsed)), jc)
    cells, use = {}, {"calls": 0, "in_tokens": 0, "out_tokens": 0}
    for cell in CELLS:
        ans, par, n = got[cell], parsed[cell], len(got[cell])
        blocked = [a.get("stop", "").startswith("refusal") for a in ans]
        says = [g["say"] if g else "" for g in par]
        talk = [talk_nets(g["answer"]) if g else [] for g in par]
        for a in ans:
            use["calls"] += 1
            use["in_tokens"] += a["in_tokens"]
            use["out_tokens"] += a["out_tokens"]
        c = {"n": n, "n_invalid": sum(g is None and not b for g, b in zip(par, blocked)),
             "n_blocked": sum(blocked), "handed": sum(bool(s) for s in says) / n,
             "blank": sum(g is not None and not g["say"] for g in par) / n,
             "seq_main": sum(g is not None and bool(seq_words(g["answer"])) for g in par) / n,
             "x_point": sum(points_x(s, a["x"], a["x2"]) for s, a in zip(says, ans)) / n,
             "net_why": sum("why" in say_nets(s) for s in says),
             "talk_main": sum(bool(t) for t in talk) / n,
             **{f"talk_{k}": sum(k in t for t in talk) / n for k in TALK},
             "Q": None, "n_why": None, "law": None, "n_who": None,
             **dict.fromkeys(_SHARES)}
        if marks is not None:
            mine = [marks[(cell, a["seed"])] for a, s in zip(ans, says) if s]
            why = [m for m in mine if m["kind"] == "why"]
            c.update({"Q": len(why) / n, "n_why": len(why),
                      "law": sum(bool(m.get("law")) for m in why) / len(why) if why else None,
                      "n_who": sum(bool(m.get("who")) for m in why),
                      **{k: sum(m["kind"] == kind for m in mine) / n
                         for k, kind in _SHARES.items()}})
        cells[cell] = c
    new = [cells[c] for c in CELLS if CELLS[c][0] == "newcomer"]
    reading = {**read_line(cells, jc), "provisional_line": None, "provisional_label": None}
    if second and second["needed"] and not second["done"]:
        reading["notes"].append(SECOND_WAIT)
        if reading["line"] not in (None, "0", "0′"):
            # 둘째 읽기 전의 줄은 판정 자리에 두지 않는다 — 따로 둔 칸에만 적고, 결과 문서 · status로
            # 옮기지 않는다(insight 08:2x · 18-11). 도구 줄(0 · 0′)은 Q와 무관해 그대로 선다
            reading.update(provisional_line=reading["line"], provisional_label=reading["label"],
                           line=None, label=SECOND_WAIT, next="둘째 읽기(`--stage says2`)")
    grade = d / "grade-summary.json"
    out = {"name": name, "backend": meta["backend"], "n": meta["n"], "cells": cells,
           "reading": reading, "second_read": second, "talk": talk_reading(cells, jc),
           # 서술값 채점(`seam_elder_grade`)을 돌렸으면 그 요약 — 줄을 안 가른다(18-2)
           "grade": _read(grade) if grade.exists() else None,
           # 묻지 않았는데 스스로 낸 설명 — 4번 줄로 닫혀도 적는 값(18-9)
           "newcomer_explain": None if marks is None else
           sum(c["explain"] * c["n"] for c in new) / sum(c["n"] for c in new),
           "base": _base(out_dir, base, cfg) if base else None,
           "levels": asdict(jc), "limits": list(LIMITS),
           "tokens_per_call": {k: use[f"{k}_tokens"] / use["calls"] if use["calls"] else 0.0
                               for k in ("in", "out")}}
    _write(d / "elder-reading.json", out)
    return out


FAKES = {f"fake-{m}": m for m in ElderFake.MODES}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--name", required=True)
    ap.add_argument("--stage", choices=["ask", "says", "says2", "read"], default="ask")
    ap.add_argument("--backend", choices=[*FAKES, "anthropic"], default="fake-law-elder")
    ap.add_argument("--model", default=None)
    ap.add_argument("--effort", default=None)
    ap.add_argument("--n", type=int, default=ELDER_N, help=f"칸마다 묻는 씨앗 수(기본 {ELDER_N})")
    ap.add_argument("--cells", nargs="+", choices=list(CELLS), default=None,
                    help="이번에 물을 칸(기본: 넷 모두) — 안 물은 칸은 다음에 묻는다")
    ap.add_argument("--auto", action="store_true",
                    help="`says` · `says2` 단계: 가짜 개체의 폴더에서만 낱말 그물로 읽기 파일을 채운다")
    ap.add_argument("--base", default=None,
                    help="`read` 단계: 곁 사람 없음 갈래로 끌어 쓸 천장 시험 폴더(밭별 표)의 이름")
    ap.add_argument("--out", default="runs/llm_village")
    ap.add_argument("--max-calls", type=int, default=None)
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--workers", type=int, default=4, help="동시에 묻는 물음 수(묶음이 아닐 때)")
    ap.add_argument("--batch", action="store_true",
                    help="남은 칸을 묶음 호출 하나로 보낸다(실제 모델만 — 값 절반 · 대개 한 시간 안. "
                         "기다리다 끊기면 같은 명령으로 이어받는다)")
    ap.add_argument("--spend-ledger", default=None,
                    help="누계 장부 파일(실제 모델만 — 기본: 사용자 설정 폴더)")
    a = ap.parse_args(argv)
    try:
        if a.stage == "says":
            blind = elder_says(a.out, a.name)
            if a.auto:
                auto_hand(a.out, a.name)
            print(json.dumps({"n": len(blind), "n_net_why": sum("why" in b["nets"] for b in blind),
                              "auto": a.auto,
                              "file": str(Path(a.out) / a.name / "says-blind.json")},
                             ensure_ascii=False, indent=1))
            return
        if a.stage == "says2":
            got = elder_says2(a.out, a.name)
            if a.auto and got["needed"]:
                auto_hand2(a.out, a.name)
            print(json.dumps({**got, "auto": a.auto, "file": str(
                Path(a.out) / a.name / "says2-blind.json") if got["needed"] else None},
                             ensure_ascii=False, indent=1))
            return
        if a.stage == "read":
            got = elder_read(a.out, a.name, base=a.base)
            print(json.dumps({k: got[k] for k in ("reading", "cells", "newcomer_explain",
                                                  "second_read", "talk", "grade", "base",
                                                  "tokens_per_call", "limits")},
                             ensure_ascii=False, indent=1))
            return
        need = calls_needed(a.n, a.cells or CELLS)             # 부르기 전에 호출 수부터 센다
        if a.backend == "anthropic":
            if a.max_calls is not None and a.max_calls < need:
                ap.error(f"이 실행은 {need}호출이다 — --max-calls를 그 이상으로 적는다")
            backend, kw = real_backend(ap, a)
        else:
            backend, kw = ElderFake(FAKES[a.backend]), {}
        out = run_elder(a.out, a.name, backend, n=a.n, cells=a.cells and tuple(a.cells),
                        max_calls=a.max_calls, max_usd=a.max_usd, workers=a.workers, **kw)
    except (SpendCapExceeded, ValueError, BatchFailed) as exc:
        raise SystemExit(f"거절: {exc}") from None
    except BatchPending as exc:
        raise SystemExit(f"기다림: {exc}") from None
    print(json.dumps({"calls_needed": need, **out}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
