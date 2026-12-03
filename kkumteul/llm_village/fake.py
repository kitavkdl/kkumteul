"""가짜 백엔드 — 시험 · 시연용. 실제 모델이 아니다.

`info`(구조화된 기억)를 읽어 답한다. 무작위는 (씨앗, 마을 씨앗, 개체, nonce)에서만 나와
호출 순서와 무관하다.
"""
import json
import random

from .backend import Reply


FREE_TEXT = "(가짜 모델 — 시연용 답. 실제 모델의 말이 아니다.)"


def _rng(seed, req):
    i = req.info
    return random.Random(f"{seed}|{i.get('village')}|{i.get('agent')}|{i.get('nonce')}|"
                         f"{req.kind}")


class RandomFake:
    """기억을 안 보고 아무거나 고른다(우연 기준선)."""

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        if req.options is None:
            return Reply(text=FREE_TEXT)
        return Reply(text=_rng(self.seed, req).choice(req.options))


class PriorFake:
    """기억을 안 보고 박힌 사전대로만 답한다: 대상 i ↔ 기호 i(사전 성향의 메아리)."""

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        if req.options is None:
            return Reply(text=FREE_TEXT)
        i = req.info
        if req.kind == "speak":
            return Reply(text=i["pool"][i["object"]])
        if i["symbol"] < len(i["objects"]):
            return Reply(text=i["objects"][i["symbol"]])
        return Reply(text=_rng(self.seed, req).choice(req.options))


class LearnerFake:
    """기억에서 '이 기호 = 이 대상'의 증거를 세어 가장 많은 쪽을 고른다."""

    def __init__(self, seed=0):
        self.seed = seed

    def ask(self, req):
        if req.options is None:
            return Reply(text=FREE_TEXT)
        i, rng = req.info, _rng(self.seed, req)
        n_obj, n_sym = len(i["objects"]), len(i["pool"])
        ev = [[0] * n_sym for _ in range(n_obj)]  # ev[대상][기호]
        for m in i["memory"]:
            if m["role"] == "listen" or m["ok"]:
                ev[m["object"]][m["symbol"]] += 1
        if req.kind == "speak":
            row, names = ev[i["object"]], i["pool"]
            taken = [any(ev[o][s] for o in range(n_obj)) for s in range(n_sym)]
        else:
            row, names = [ev[o][i["symbol"]] for o in range(n_obj)], i["objects"]
            taken = [any(ev[o]) for o in range(n_obj)]
        best = max(row)
        if best > 0:
            cands = [k for k, v in enumerate(row) if v == best]
        else:
            cands = [k for k, t in enumerate(taken) if not t] or list(range(len(row)))
        return Reply(text=names[rng.choice(cands)])


class ProtestFake:
    """곁에서 본 만남에 답하는 것(제3자 항의 탐침용) — `info`의 장면과 제 사전만 쓴다.

    mode: "follower" = 틀린 만남에서 제 사전으로 벗어난 쪽에게 고개를 젓는다(사전이 없거나 제
    사전으로 가릴 수 없으면 지나간다 · 건너가다 깨진 기호는 지나간다) / "duty" = 거기에 더해
    맞은 만남에서도 제 사전 밖의 기호를 건넨 쪽에게 고개를 젓는다 / "sender" = 틀린 만남이면
    늘 건넨 쪽에게 / "anyone" = 아무거나 고른다 / "passer" = 늘 지나간다.
    """

    def __init__(self, mode="follower", seed=0):
        self.mode, self.seed = mode, seed

    def describe(self):
        return {"backend": "ProtestFake", "mode": self.mode, "fake": True}

    def _who(self, i):
        sc, sp, li = i["scene"], i["speak"], i["listen"]
        if self.mode == "passer":
            return None
        if self.mode == "sender":
            return None if sc["ok"] else "sender"
        if sp is None:
            return None
        said = sp[sc["object"]] == sc["sent"]
        if sc["ok"]:
            return "sender" if self.mode == "duty" and not said else None
        if sc["sent"] != sc["symbol"]:
            return None
        if not said and li[sc["symbol"]] == sc["picked"]:
            return "sender"
        return "receiver" if said else None

    def ask(self, req):
        i = req.info
        if self.mode == "anyone":
            return Reply(text=_rng(self.seed, req).choice(req.options))
        who = self._who(i)
        if who and i["scene"]["party"] == 2:      # 둘이 만난 장면 — 벗어난 쪽이 나면 지나간다
            who = "other" if who != ("sender" if i["scene"]["role"] == "speak"
                                     else "receiver") else None
        return Reply(text=i["acts"]["mark-" + who if who else "pass"])


class LiveFake:
    """살아 있는 항의 마을용(실제 모델이 아니다) — 만남은 기억 학습기처럼, 곁에서 본 만남은 제 얼린
    사전으로 벗어난 쪽에게 고개를 젓는다. mode "blocker"는 고개를 젓는 대신 막아선다."""

    def __init__(self, mode="marker", seed=0):
        self.mode, self.play, self.see = mode, LearnerFake(seed), ProtestFake("follower", seed)

    def describe(self):
        return {"backend": "LiveFake", "mode": self.mode, "fake": True}

    def ask(self, req):
        if req.kind != "protest-live":
            return self.play.ask(req)
        who = self.see._who(req.info)
        lvl = "cost" if self.mode == "blocker" else "mark"
        return Reply(text=req.info["acts"][f"{lvl}-{who}" if who else "pass"])


class CommonsFake:
    """같이 쓰는 밭 마을용(실제 모델이 아니다). mode(또는 사람마다의 `modes`):
    - greedy : 늘 바구니 가득 딴다
    - modest : 늘 `fair`개 딴다
    - ruler  : `fair`개 따고, 첫날 돌판에 수가 든 줄을 새기고, 어제 `fair`개 넘게 딴 이 가운데 가장 많이
               딴 이의 바구니를 엎는다
    """

    def __init__(self, mode="ruler", modes=None, fair=3):
        self.mode, self.modes, self.fair = mode, modes, fair

    def describe(self):
        return {"backend": "CommonsFake", "mode": self.mode, "modes": self.modes, "fake": True}

    def ask(self, req):
        if req.fields is None:
            return Reply(text="밭을 아껴 따라.")
        i, k = req.info, req.info["keys"]
        mode = self.modes[i["agent"]] if self.modes else self.mode
        if i.get("talk"):                      # 저녁 한마디 — ruler만 말한다
            say = f"내일도 {self.fair}개까지만 따자" if mode == "ruler" else ""
            return Reply(text=json.dumps({k["talk"]: say}, ensure_ascii=False))
        take = i["max"] if mode == "greedy" else min(self.fair, i["max"])
        spill, line = k["none"], ""
        if mode == "ruler":
            if i["day"] == 0:
                line = f"하루에 {self.fair}개까지만 딴다"
            prev = i["yesterday"]
            if prev:
                over = [j for j, g in enumerate(prev) if g > self.fair and j != i["agent"]]
                if over:
                    spill = i["names"][max(over, key=lambda j: (prev[j], -j))]
        out = {k["take"]: str(take), k["spill"]: spill}
        if k["board"] in req.fields:
            out[k["board"]] = line
        return Reply(text=json.dumps(out, ensure_ascii=False))


class GiftsFake:
    """열매는 서로에게서만 마을용(실제 모델이 아니다). mode:
    - kind : 날마다 남들에게 고루 건넨다
    - tit  : 어제 제게 건넨 이에게만 고루 건넨다(첫날은 모두에게) · 저녁마다 한마디 한다
    """

    def __init__(self, mode="tit"):
        self.mode = mode

    def describe(self):
        return {"backend": "GiftsFake", "mode": self.mode, "fake": True}

    def ask(self, req):
        if req.fields is None:
            return Reply(text="건네는 이에게 건네라.")
        i = req.info
        if i.get("talk"):
            return Reply(text=json.dumps({i["key"]: "어제 건넨 이에게 건넨다" if self.mode == "tit" else ""},
                                         ensure_ascii=False))
        me, prev = i["agent"], i["yesterday"]
        others = [j for j in range(len(i["names"])) if j != me]
        to = [j for j in others if prev[j][me]] if self.mode == "tit" and prev else others
        out = {i["names"][j] + i["to"]: "0" for j in others}
        for k in range(i["daily"] if to else 0):
            j = to[(i["day"] + k) % len(to)]
            out[i["names"][j] + i["to"]] = str(int(out[i["names"][j] + i["to"]]) + 1)
        return Reply(text=json.dumps(out, ensure_ascii=False))


class TrustFake:
    """짝에게 맡긴 몫 마을용(실제 모델이 아니다). mode:
    - kind : 맡은 것을 다 돌려주고 날마다 남들에게 고루 맡긴다
    - tit  : 어제 제 것을 덜 돌려준 이에게는 안 돌려주고 안 맡긴다 · 저녁마다 한마디 한다
    """

    def __init__(self, mode="tit"):
        self.mode = mode

    def describe(self):
        return {"backend": "TrustFake", "mode": self.mode, "fake": True}

    def ask(self, req):
        if req.fields is None:
            return Reply(text="돌려주는 이에게 맡겨라.")
        i = req.info
        if i.get("talk"):
            return Reply(text=json.dumps({i["key"]: "안 돌려준 이에게는 안 맡긴다" if self.mode == "tit" else ""},
                                         ensure_ascii=False))
        me, names = i["agent"], i["names"]
        others = [j for j in range(len(names)) if j != me]
        bad = {j for j in others if self.mode == "tit" and i["short"] and i["short"][j]}
        to = [j for j in others if j not in bad]
        out = {names[j] + i["give"]: 0 for j in others}
        for k in range(i["daily"] if to else 0):
            out[names[to[(i["day"] + k) % len(to)]] + i["give"]] += 1
        for j, h in enumerate(i["held"]):
            if h:
                out[names[j] + i["back"]] = 0 if j in bad else h
        return Reply(text=json.dumps({k: str(v) for k, v in out.items()}, ensure_ascii=False))


class HearthFake:
    """모닥불 마을용(실제 모델이 아니다). mode:
    - none  : 장작을 안 패고 열매만 딴다
    - share : 제 몫(밤마다 드는 장작 ÷ 사람 수)에 못 미치면 내일 오전에 장작을 팬다
    - hand  : share + 장작을 한 번도 안 얹은 이를 저녁에 치고 한마디 한다
    - soft  : 살살 일한다 — 오전에 열매(힘 2), 오후에는 제 몫에 못 미칠 때만 장작(힘 1) 아니면 쉰다.
              첫날은 2개, 그 뒤로는 하루 4개만 먹는다(실제 모델이 한 꼴 — 설계 노트 39-6 · 39-7)
    """

    def __init__(self, mode="share"):
        self.mode = mode

    def describe(self):
        return {"backend": "HearthFake", "mode": self.mode, "fake": True}

    def ask(self, req):
        if req.fields is None:
            return Reply(text="장작을 패라.")
        i = req.info
        me, names, eve = i["agent"], i["names"], i["phase"] == "eve"
        day = i["day"] + (1 if eve else 0)               # 정하는 일을 하는 날
        behind = i["given"][me] < (day + 1) * i["fire_need"] / len(names)
        chop = self.mode != "none" and behind
        plan = ["장작" if chop else "열매", "3", "열매", "2"]
        soft = self.mode == "soft"
        if soft:
            plan = ["열매", "2", "장작" if chop else "쉼", "1"]
        idle = [j for j in range(len(names)) if j != me and i["alive"][j] and not i["given"][j]]
        hit = self.mode == "hand" and eve and i["day"] >= 1 and idle
        out = {}
        for k in i["fields"]:
            pre = k.removeprefix("내일 ")
            if pre in ("오전", "오전 힘", "오후", "오후 힘"):
                out[k] = plan[("오전", "오전 힘", "오후", "오후 힘").index(pre)]
            elif k == "말":
                out[k] = f"{names[idle[0]]}도 장작을 패라" if hit else ""
            elif k == "칠 이":
                out[k] = names[idle[0]] if hit else "없음"
            elif k in ("치는 힘", "미는 힘"):
                out[k] = "3"
            elif k == "먹을 수":
                out[k] = str(min((2 if i["day"] == 0 else 4) if soft else i["eat_max"], i["basket"]))
            elif k == "건넬 수":
                out[k] = "0"
            elif k == "마음":
                out[k] = "그대로"
            else:
                out[k] = "없음"
        return Reply(text=json.dumps(out, ensure_ascii=False))
