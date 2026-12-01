"""주민의 몸 층(설계 노트 39절) — 모델은 "생각"만 하고, 나머지는 이 몸이 한다.

이름과 식은 본판의 몸 2.0(`docs/body2.md`)을 따른다: 근육은 명령(drive) → 일하는 몫 · 지친 몫 →
힘(force), 분비샘은 반사와 겉질의 내림 명령으로 조절물질을 내고, 그 모든 것이 제 기운을 쓴다.
기운이 생기는 길은 삭인 열매뿐이다 — `ledger`가 들고 난 것을 칸마다 적고 시험이 닫는다.

마을과 따로다(다른 마을에서 다시 쓸 수 있게). 주민이 받는 것은 수가 아니라 느낌 말이다(`describe`).
칸마다 스위치가 있고, 꺼진 칸의 수치는 0에 머물러 그 효과가 사라진다(곱셈 꼴).
"""
import math

MUSCLES = ("leg_fwd", "arm", "grip", "jaw", "strike", "voice0")
LIMBS = ("leg_fwd", "arm", "grip")
MODS = ("dopamine", "serotonin", "noradrenaline", "acetylcholine", "oxytocin", "cortisol", "opioid")
LEDGER = ("in_food", "cost_base", "cost_muscle", "cost_hormone", "cost_brain", "cost_sense",
          "cost_heal", "cost_shiver", "loss_hit")
PARTS = ("muscle", "gland", "injury", "temp", "sleep", "gut", "memory")
NIGHT_TICKS = 15

# 조절물질이 오르내리는 빠르기(틱마다) — 본판 물결 1의 값. 아세틸콜린 · 아편계는 뇌 2.0에서 더한 둘
RISE = {"dopamine": 0.5, "serotonin": 0.1, "noradrenaline": 0.5, "acetylcholine": 0.3,
        "oxytocin": 0.05, "cortisol": 0.02, "opioid": 0.3}
FALL = {"dopamine": 0.3, "serotonin": 0.02, "noradrenaline": 0.2, "acetylcholine": 0.2,
        "oxytocin": 0.02, "cortisol": 0.005, "opioid": 0.15}
# 반사 — 감각 → 분비샘의 곧은 길(겉질을 안 거친다). 본판에서는 유전자이고 여기서는 고정이다
REFLEX = {"cortisol": {"pain": 2.0, "cold": 0.5, "hunger": 0.3},
          "noradrenaline": {"pain": 2.0, "surprise": 1.5},
          "serotonin": {"ate": 0.5, "warm": 0.3},
          "oxytocin": {"touch": 0.3, "warm": 0.2},
          "acetylcholine": {"surprise": 1.0},
          "opioid": {"ate": 0.5, "touch": 0.3, "pain": 0.5},
          "dopamine": {}}                          # 도파민은 반사가 아니라 "기대보다 좋음"으로만 터진다


def _clip(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


class Body:
    """주민 하나의 몸. 시간은 틱으로 흐른다(`tick`) — 마을이 나절 · 저녁 · 밤을 틱으로 나눠 부른다."""

    def __init__(self, cfg):
        self.cfg = cfg
        self.on = {k: bool(cfg.body_on and getattr(cfg, "body_" + k)) for k in PARTS}
        self.energy, self.stomach = float(cfg.energy_start), 0.0
        self.ma = dict.fromkeys(MUSCLES, 0.0)          # 일하는 몫
        self.mf = dict.fromkeys(MUSCLES, 0.0)          # 지친 몫
        self.trained = dict.fromkeys(MUSCLES, 0.0)     # 거듭 쓴 근육은 덜 지친다
        self.mod = dict.fromkeys(MODS, 0.0)            # 깔린 수치
        self.cmd = dict.fromkeys(MODS, 0.0)            # 겉질의 내림 명령(release_<이름>)
        self.pain = self.wound = self.sick = 0.0
        self.cold = self.stiffness = self.sleep_debt = 0.0
        self.sleep_q = 1.0
        self.pain_from, self.grudge, self.bond = {}, {}, {}
        self.events = {"ate": 0.0, "touch": 0.0, "surprise": 0.0, "warm": 0.0}
        self.expect = {"cold": 0.0, "pain": 0.0, "gain": 0.0}
        self.rpe = self.letdown = self.surprise = 0.0
        self.starved, self.alive, self.cause = 0, True, ""
        self.ledger = dict.fromkeys(LEDGER, 0.0)
        self.drive = self._drive()

    # ── 기운 장부 ────────────────────────────────────────────────────────────
    def _pay(self, col, amount):
        """기운을 치른다 — 모자라면 가진 만큼만. 치른 몫(0 ~ 1)을 돌려준다."""
        if amount <= 0:
            return 1.0
        paid = min(amount, self.energy)
        self.energy -= paid
        self.ledger[col] += paid
        return paid / amount

    def residual(self):
        """기운 장부의 잔차 — 0이어야 한다(들어온 것 − 나간 것 = 지금 기운 − 처음 기운)."""
        out = sum(v for k, v in self.ledger.items() if k != "in_food")
        return (self.energy - self.cfg.energy_start) - (self.ledger["in_food"] - out)

    # ── 근육 ─────────────────────────────────────────────────────────────────
    def _rates(self, m):
        c = self.cfg
        f, r = {"strike": (c.fat_strike, c.rec_strike), "jaw": (c.fat_jaw, c.rec_jaw),
                "voice0": (c.fat_limb, c.fat_limb)}.get(m, (c.fat_limb, c.rec_limb))
        return f * (1 - 0.5 * self.mod["cortisol"]) * (1 - 0.3 * self.trained[m]), r

    def _muscle(self, m, drive, rest):
        """세 칸 식: 쉬는 몫이 모자라면 명령만큼 못 낸다."""
        if not self.on["muscle"]:
            self.ma[m] = drive
            return
        c, (f, r) = self.cfg, self._rates(m)
        ma, mf = self.ma[m], self.mf[m]
        if ma < drive:
            lon = min(1.0, c.l_on * (1 + 0.3 * self.mod["noradrenaline"]))
            go = lon * min(drive - ma, max(0.0, 1 - ma - mf))
        else:
            go = c.l_off * (drive - ma)
        r *= c.rest_mult if rest else 1.0
        self.ma[m] = _clip(ma + go - f * ma)
        self.mf[m] = _clip(mf + f * ma - r * mf)

    def _state(self):
        """근육 힘에 곱해지는 몸 상태 — 굳음 · 상처 · 앓음 · 잠 빚 · 바닥난 기운."""
        c = self.cfg
        if not self.on["muscle"]:
            return 1.0
        low = min(1.0, 0.4 + 0.6 * self.energy / (0.2 * c.energy_max))
        return ((1 - self.stiffness) * (1 - c.wound_sap * self.wound) * (1 - 0.5 * self.sick)
                * (1 - c.sleepy_sap * self.sleep_debt) * low)

    def force(self, m):
        """근육의 실제 힘(0 ~ 1) = 일하는 몫 × 조절물질의 이득 × 몸 상태."""
        mod = self.mod
        if m == "strike":
            gain = ((1 + 0.3 * mod["noradrenaline"]) * (1 - 0.8 * mod["serotonin"])
                    * (1 - 0.8 * mod["cortisol"]))
        elif m in LIMBS:
            gain = 1 + 0.3 * mod["dopamine"] + 0.3 * mod["noradrenaline"]
        else:
            gain = 1.0
        return _clip(self.ma[m] * gain * self._state())

    # ── 한 틱 ────────────────────────────────────────────────────────────────
    def tick(self, drives=None, rest=False):
        """몸 전체가 한 틱 나아간다. 근육 값을 치른 몫을 돌려준다(기운이 모자라면 1보다 작다)."""
        c, drives = self.cfg, drives or {}
        for m in MUSCLES:
            self._muscle(m, drives.get(m, 0.0), rest)
        paid = self._pay("cost_muscle", c.muscle_cost * sum(self.ma.values()))
        self._glands()
        if self.on["gut"] and self.stomach > 0:
            tense = max(self.mod["noradrenaline"], self.mod["cortisol"])
            rate = c.gut_rate * (1 - 0.6 * tense) * (1 - 0.5 * self.sick)
            self._absorb(min(self.stomach, rate))
        self.pain = max(self.pain * 0.9, _clip(c.wound_pain * self.wound))
        self.pain_from = {j: v * 0.97 for j, v in self.pain_from.items() if v * 0.97 > 0.02}
        for k in self.events:
            self.events[k] *= 0.5
        return paid

    def _absorb(self, amount):
        got = max(0.0, min(amount, self.cfg.energy_max - self.energy))
        self.stomach = max(0.0, self.stomach - got) if self.on["gut"] else self.stomach
        self.energy += got
        self.ledger["in_food"] += got
        return got

    def work(self, muscles, drive, ticks, rest=False):
        """근육 묶음에 명령을 `ticks`틱 준다. 해낸 일 = Σ (묶음에서 가장 약한 힘 × 값을 치른 몫)."""
        done, before = 0.0, dict(self.mf)
        for _ in range(ticks):
            paid = self.tick({m: drive for m in muscles}, rest)
            done += min((self.force(m) for m in muscles), default=0.0) * paid
        for m in muscles:
            if self.on["muscle"] and drive > 0:
                self.trained[m] = _clip(self.trained[m] + self.cfg.train_gain * drive * ticks / 10)
        self.settle()
        return done, {m: self.mf[m] - before[m] for m in muscles}

    def peak(self, muscles, drive, ticks):
        """짧게 쓰는 힘(치기 · 밀기 · 버티기) — 틱 가운데 가장 센 순간의 힘."""
        best = 0.0
        for _ in range(ticks):
            paid = self.tick({m: drive for m in muscles})
            best = max(best, min(self.force(m) for m in muscles) * paid)
        self.tick()
        return best

    # ── 분비샘 ───────────────────────────────────────────────────────────────
    def senses(self):
        return {"pain": self.felt_pain(), "hunger": self.hunger(), "cold": self.cold,
                "fatigue": sum(self.mf[m] for m in LIMBS) / len(LIMBS), **self.events}

    def _glands(self):
        if not self.on["gland"]:
            return
        c, s, spent = self.cfg, self.senses(), 0.0
        for g in MODS:
            x = self.cmd[g] + sum(w * s.get(k, 0.0) for k, w in REFLEX[g].items())
            if g == "dopamine":
                x += 1.5 * max(0.0, self.rpe)
            amount = max(0.0, math.tanh(x))
            fall = FALL[g] * (1 + 2 * self.mod["oxytocin"] if g == "cortisol" else 1)
            self.mod[g] = _clip(self.mod[g] + RISE[g] * amount * (1 - self.mod[g]) - fall * self.mod[g])
            spent += amount
        if self.rpe < 0:                               # 기대에 못 미침 — 내려갈 폭은 절반
            self.mod["dopamine"] *= 1 - min(1.0, 0.5 * -self.rpe)
        self.rpe *= 0.5
        self._pay("cost_hormone", c.hormone_cost * spent)

    def release(self, **cmd):
        """겉질의 내림 명령 — 다음 명령이 올 때까지 이어진다(분비량만큼 기운이 든다)."""
        self.cmd = {g: float(cmd.get(g, 0.0)) for g in MODS}

    # ── 충동과 보상 ──────────────────────────────────────────────────────────
    def hunger(self):
        c = self.cfg
        return _clip((c.energy_set - self.energy - self.stomach) / c.energy_set)

    def felt_pain(self):
        return self.pain * (1 - 0.5 * self.mod["opioid"])      # 큰 긴장은 아픔의 문을 닫는다

    def _drive(self):
        """설정점과의 차를 묶은 충동(Keramati & Gutkin 2014의 꼴 — 지수 4와 3)."""
        dev = (self.hunger(), sum(self.mf[m] for m in LIMBS) / len(LIMBS), self.cold, self.wound,
               self.sleep_debt, self.pain)
        return sum(d ** 4 for d in dev) ** (1 / 3)

    def settle(self):
        """한 대목이 끝났다 — 충동이 줄어든 만큼이 보상, 기대와의 차가 도파민을 움직인다."""
        now = self._drive()
        gain, self.drive = self.drive - now, now
        self.rpe = self.letdown = gain - self.expect["gain"]
        self.expect["gain"] += self.cfg.expect_rate * (gain - self.expect["gain"])

    # ── 먹기 · 닿음 · 맞음 ───────────────────────────────────────────────────
    def eat(self, n):
        """턱으로 열매를 `n`개까지 먹는다 — 위가 차면 더 못 먹는다. 먹은 수를 돌려준다."""
        c, eaten = self.cfg, 0
        for _ in range(int(n)):
            room = (c.gut_cap * (1 - 0.5 * self.sick) - self.stomach if self.on["gut"]
                    else c.energy_max - self.energy)
            if c.berry_energy > room + 1e-9:
                break
            self.tick({"jaw": 1.0})
            if self.on["muscle"] and self.ma["jaw"] < 0.3:
                break
            if self.on["gut"]:
                self.stomach += c.berry_energy
            else:
                self._absorb(c.berry_energy)
            eaten += 1
            self.events["ate"] = _clip(self.events["ate"] + 0.5)
        self.settle()
        return eaten

    def touched(self, who, amount):
        """남이 건넨 손 — 닿음의 반사와, 그 사람 곁에서 놓이는 마음."""
        self.events["touch"] = _clip(self.events["touch"] + amount)
        if self.on["gland"]:
            b = self.bond.get(who, 0.0)
            self.bond[who] = b + 0.3 * _clip(amount) * (1 - b)

    def hit(self, force, who):
        """맞는다. 몸이 있으면 아픔 · 상처가 남고 때린 이를 몸이 새긴다. 없으면 기운만 준다."""
        c = self.cfg
        if not self.on["injury"]:
            lost = min(self.energy, c.flat_hit * force)
            self.energy -= lost
            self.ledger["loss_hit"] += lost
            return
        rise = force * (1 - self.pain)
        self.pain += rise
        self.wound = _clip(self.wound + c.hit_wound * force)
        self.pain_from[who] = self.pain_from.get(who, 0.0) + force
        g = self.grudge.get(who, 0.0)
        self.grudge[who] = g + c.grudge_rate * rise * (1 - g)
        self.events["surprise"] = _clip(self.events["surprise"] + rise)
        if self.wound >= 1.0:
            self.alive, self.cause = False, "wound"

    # ── 밤 ───────────────────────────────────────────────────────────────────
    def night(self, cold, warm=0.0):
        """밤을 난다 — 떨림 · 잠 · 삭임 · 기초 대사 · 아묾. 밤사이의 놀람(0 이상)을 돌려준다."""
        c = self.cfg
        pain = self.felt_pain()
        self.surprise = abs(cold - self.expect["cold"]) + max(0.0, pain - self.expect["pain"])
        for k, v in (("cold", cold), ("pain", pain)):
            self.expect[k] += c.expect_rate * (v - self.expect[k])
        self.cold = cold
        self.events["warm"] = warm
        self._pay("cost_shiver", c.shiver * cold)
        q = 1.0
        if self.on["sleep"]:
            hungry = self.hunger() if self.hunger() > 0.6 else 0.0
            q = _clip(1 - 0.5 * cold * self.on["temp"] - 0.4 * pain
                      - 0.3 * self.mod["noradrenaline"] - 0.3 * hungry, 0.1, 1.0)
            self.sleep_debt += (1 - self.sleep_debt) * c.wake_gain
            self.sleep_debt -= self.sleep_debt * 0.9 * q
        self.sleep_q = q
        for _ in range(NIGHT_TICKS):
            self.tick(rest=True)
        if self.on["muscle"]:
            for m in MUSCLES:
                self.mf[m] *= 1 - c.sleep_rest * q
        mod = self.mod
        self._pay("cost_base", c.basal * (1 + c.arousal_base * mod["noradrenaline"]
                                          + c.stress_base * mod["cortisol"]))
        self._pay("cost_brain", c.brain_cost * (1 + mod["noradrenaline"]))
        self._pay("cost_sense", c.sense_cost)
        if self.on["injury"]:
            healed = min(self.wound, c.heal_rate * q)
            self.wound -= healed * self._pay("cost_heal", c.heal_cost * healed)
            harsh = cold + (1.0 if self.energy < 1.0 else 0.0)
            self.sick = _clip(self.sick + c.infect * self.wound * harsh - 0.3 * q * self.sick)
            self._pay("cost_heal", c.fever_cost * self.sick)
        self.stiffness = c.stiff * cold if self.on["temp"] else 0.0
        self.grudge = {j: v * c.grudge_keep for j, v in self.grudge.items() if v * c.grudge_keep > 0.02}
        self.bond = {j: v * 0.95 for j, v in self.bond.items() if v * 0.95 > 0.02}
        self.starved = self.starved + 1 if self.energy <= 1e-9 else 0
        if self.starved >= c.starve_limit:
            self.alive, self.cause = False, "starve"
        self.cold = 0.0
        self.settle()
        return self.surprise

    def crisp(self):
        """그날 일이 또렷이 남는가 — 잠이 얕으면 흐려지고, 아픔과 함께 겪은 일은 남는다."""
        return not self.on["memory"] or self.sleep_q >= 0.35 or self.pain >= 0.3

    def narrowed(self):
        """곤두서면 눈앞의 것만 보인다."""
        return self.on["memory"] and self.mod["noradrenaline"] >= 0.6

    # ── 밖으로 내는 것 ───────────────────────────────────────────────────────
    def snap(self):
        r = lambda x: round(x, 3)
        return {"energy": r(self.energy), "stomach": r(self.stomach), "pain": r(self.pain),
                "wound": r(self.wound), "sick": r(self.sick), "stiff": r(self.stiffness),
                "sleep_debt": r(self.sleep_debt), "sleep_q": r(self.sleep_q),
                "mf": {m: r(v) for m, v in self.mf.items()}, "mod": {g: r(v) for g, v in self.mod.items()},
                "grudge": {str(j): r(v) for j, v in self.grudge.items()},
                "surprise": r(self.surprise), "alive": self.alive,
                "ledger": {k: r(v) for k, v in self.ledger.items()}}

    def feel(self):
        """몸이 뇌에 올리는 수치(0 ~ 1) — 감각 이름은 `docs/body2.md`."""
        c, mod = self.cfg, self.mod
        return {"hunger": self.hunger(), "fullness": self.stomach / c.gut_cap,
                "vigor": self.energy / c.energy_max,
                "arms": max(self.mf["arm"], self.mf["grip"], self.mf["strike"]),
                "legs": self.mf["leg_fwd"], "pain": self.felt_pain(), "injury": self.wound,
                "sickness": self.sick, "temp": self.stiffness / c.stiff if c.stiff else 0.0,
                "sleepy": self.sleep_debt, "arousal": mod["noradrenaline"], "dread": mod["cortisol"],
                "calm": mod["serotonin"], "lift": mod["dopamine"], "warmth": mod["oxytocin"]}


# ── 느낌 말 ──────────────────────────────────────────────────────────────────
# 수치를 다섯 단계의 말로 — 주민은 수를 받지 않는다. 몸의 속사정(물질 이름 · 식)은 적지 않는다.
WORDS = {
    "vigor": ("기운이 바닥났다 — 서 있기도 힘들다.", "기운이 얼마 남지 않았다.", "기운이 그럭저럭 있다.",
              "기운이 넉넉하다.", "기운이 넘친다."),
    "hunger": ("", "배가 조금 출출하다.", "배가 고프다.", "배가 몹시 고프다 — 속이 쓰리다.",
               "굶주림으로 눈앞이 어지럽다."),
    "fullness": ("", "", "", "배가 부르다.", "배가 꽉 찼다 — 더는 들어가지 않는다."),
    "arms": ("", "팔이 조금 뻐근하다.", "팔이 묵직하다.", "팔이 무거워 잘 올라가지 않는다.",
             "팔에 힘이 하나도 들어가지 않는다."),
    "legs": ("", "다리가 조금 뻐근하다.", "다리가 묵직하다.", "다리가 후들거린다.",
             "다리가 풀려 서 있기 힘들다."),
    "pain": ("", "어딘가 조금 욱신거린다.", "맞은 자리가 아프다.",
             "맞은 자리가 몹시 아프다 — 움직일 때마다 찌른다.", "아픔 말고는 아무것도 느껴지지 않는다."),
    "injury": ("", "살갗에 멍이 들었다.", "상처가 터져 있다 — 팔다리에 힘이 덜 들어간다.",
               "깊은 상처에서 피가 난다.", "상처가 아주 깊다 — 더 다치면 일어나지 못할 것 같다."),
    "sickness": ("", "몸이 으슬으슬하다.", "열이 난다 — 입맛이 없다.", "열이 높아 몸이 늘어진다.",
                 "열로 정신이 흐리다."),
    "temp": ("", "간밤의 한기가 몸에 조금 남아 있다.", "간밤의 추위로 몸이 굳어 있다.",
             "간밤의 추위로 몸이 몹시 굳어 손발이 잘 움직이지 않는다.",
             "간밤 내내 떨어 온몸이 얼어붙은 듯하다."),
    "sleepy": ("", "조금 졸리다.", "졸음이 온다.", "눈꺼풀이 무겁고 몸이 굼뜨다.",
               "쏟아지는 잠을 이기기 힘들다."),
    "arousal": ("", "", "가슴이 두근거린다.", "가슴이 쿵쿵 뛰고 몸이 곤두선다.",
                "온몸이 곤두서 눈앞의 것만 보인다."),
    "dread": ("", "", "마음 한구석이 조마조마하다.", "조마조마한 기분이 가시지 않는다 — 속이 더부룩하다.",
              "몸이 잔뜩 움츠러들어 손이 잘 나가지 않는다."),
    "calm": ("", "", "", "속이 든든하고 마음이 느긋하다.", "마음이 더없이 느긋하다."),
    "lift": ("", "", "기대보다 일이 잘 풀려 몸이 가볍다.", "신이 나서 몸이 가볍다.", "신이 나서 몸이 날 듯하다."),
    "warmth": ("", "", "곁에 사람들이 있어 마음이 놓인다.", "곁에 사람들이 있어 마음이 푸근하다.",
               "곁에 사람들이 있어 마음이 더없이 푸근하다."),
}
LABELS = {"vigor": "기운", "hunger": "허기", "fullness": "뱃속", "arms": "팔의 지침", "legs": "다리의 지침",
          "pain": "아픔", "injury": "상처", "sickness": "앓음", "temp": "굳은 몸", "sleepy": "졸림",
          "arousal": "두근거림", "dread": "조마조마함", "calm": "느긋함", "lift": "들뜸", "warmth": "푸근함"}


def level(x):
    return 0 if x < 0.15 else 1 if x < 0.35 else 2 if x < 0.55 else 3 if x < 0.75 else 4


def describe(body, names):
    """몸이 주민에게 올리는 것 — 느낌 말의 줄들(스위치가 꺼졌으면 수). `names`는 남의 번호 → 이름."""
    c, f = body.cfg, body.feel()
    if not c.body_on:
        return [f"기운 {body.energy:.1f}(가득 차면 {c.energy_max:.0f} · 0으로 밤을 거듭 넘기면 죽는다)"]
    if not c.body_words:
        return [" · ".join(f"{LABELS[k]} {v:.2f}" for k, v in f.items()) + " (0 ~ 1)"]
    out = [WORDS[k][level(v)] for k, v in f.items() if WORDS[k][level(v)]]
    src = max(body.pain_from, key=body.pain_from.get, default=None)
    if src is not None and level(f["pain"]) >= 1:
        out.append(f"{names[src]}에게 맞은 자리다.")
    for j, v in sorted(body.grudge.items()):
        if v >= 0.3:
            out.append(f"{names[j]} 곁에서는 몸이 저절로 굳는다.")
    for j, v in sorted(body.bond.items()):
        if v >= 0.3 and body.grudge.get(j, 0.0) < 0.3:
            out.append(f"{names[j]} 곁에서는 마음이 놓인다.")
    if body.letdown < -0.15:
        out.append("기대에 못 미쳐 맥이 풀린다.")
    return out
