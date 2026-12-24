"""관전 기록: 판에 남은 실제 사건과 값만 한국어로 옮긴다. 해석하거나 지어내지 않는다.

python -m fallow.chronicle 연대기 <결과.npz> <무리> <시작 스텝> <끝 스텝>
python -m fallow.chronicle 일기 <결과.npz> <무리> <번호> <시작 스텝> <끝 스텝>
"""
import sys
import numpy as np
from .world import EAT, LEFT, RIGHT, PUNISH, SPEAK

PLACE = ["", "동", "남", "서", "북"]
DID = ["", "먹기", "벌", "말"]
WHEN = ["", "지금", "아까"]
SIGN = ["", "가", "나", "다"]
ACT = ["먹기", "왼쪽으로", "오른쪽으로", "벌", "말", "쉬기"]


class Log:
    def __init__(self, path, group):
        z = np.load(path)
        w = z["watch"].tolist()
        assert group in w, f"이 판에서 기록을 남긴 무리: {w}"
        self.n = z["rec_a"].shape[1] // len(w)
        i = w.index(group)
        s = slice(i * self.n, (i + 1) * self.n)
        self.r = {k[4:]: z[k][:, s] for k in z.files if k.startswith("rec_")}
        self.cut = int(z["cut"])
        # 같은 자리 번호라도 죽으면 다른 개체다: 번호-몇째
        d = self.r["dead"].astype(int)
        self.gen = np.vstack([np.zeros((1, self.n), int), np.cumsum(d, 0)[:-1]]) + 1

    def name(self, t, j):
        return f"{j + 1}번({self.gen[t, j]}째)"

    def msg(self, t, m):
        who = f"{m[0]}번" if m[0] else "_"
        parts = [who, PLACE[m[1]] or "_", DID[m[2]] or "_", WHEN[m[3]] or "_", SIGN[m[4]] or "_", SIGN[m[5]] or "_"]
        return "〔누가 {} · 어디 {} · 무엇 {} · 언제 {} · 어떻게 {} · 왜 {}〕".format(*parts)

    def near(self, t, j):
        d = np.abs(self.r["pos"][t] - self.r["pos"][t, j])
        return [k for k in np.nonzero(np.minimum(d, 4 - d) <= 1)[0] if k != j]

    def did(self, t, j):
        r, a = self.r, self.r["a"][t, j]
        here = PLACE[r["pos"][t, j] + 1]
        if a == EAT:
            return f"{here} 먹이터에서 먹음(+{r['got'][t, j]:.2f})"
        if a == PUNISH:
            f = r["fmark"][t, j]
            why = f"{PLACE[f]}에서 먹은 표식을 보고" if f else "표식은 못 본 채"
            return f"{self.name(t, r['focal'][t, j])}를 벌함({why})"
        if a == SPEAK:
            return "말함 " + self.msg(t, r["msg"][t, j])
        return {LEFT: "왼쪽으로 옮김", RIGHT: "오른쪽으로 옮김"}.get(a, "쉼")

    def chronicle(self, t0, t1):
        r = self.r
        for t in range(t0, min(t1, len(r["a"]))):
            if t == self.cut:
                yield "── 여기서 표식과 벌 보상을 걷어냄 ──"
            for j in range(self.n):
                a = r["a"][t, j]
                if a in (EAT, PUNISH, SPEAK):
                    line = f"{t} | {self.name(t, j)} {self.did(t, j)}"
                    if a == EAT:
                        line += " | 본 이: " + (", ".join(f"{k + 1}번" for k in self.near(t, j)) or "없음")
                    if a == SPEAK:
                        h = [f"{k + 1}번" for k in np.nonzero(r["src"][t] == j)[0]]
                        line += " | 들은 이: " + (", ".join(h) or "없음")
                    yield line
                if r["dead"][t, j]:
                    yield f"{t} | {self.name(t, j)} {'굶어 죽음' if r['starved'][t, j] else '늙어 죽음'} · 그 자리에 빈 머리 신생아"

    def diary(self, j, t0, t1):
        r = self.r
        for t in range(t0, min(t1, len(r["a"]))):
            out = [f"{t} · {self.name(t, j)} · {PLACE[r['pos'][t, j] + 1]} 먹이터"]
            f = r["focal"][t, j]
            if f >= 0:
                m = r["fmark"][t, j]
                out.append(f"눈앞에 {self.name(t, f)}, " + (f"{PLACE[m]}에서 먹은 표식" if m else "표식 안 보임"))
            if r["heard"][t, j].any():
                out.append("남아 있는 들은 말 " + self.msg(t, r["heard"][t, j]))
            out.append("매긴 값 " + " ".join(f"{n} {v:+.2f}" for n, v in zip(ACT, r["q"][t, j])))
            best = r["q"][t, j].argmax()
            out.append(f"고른 것: {self.did(t, j)}" + ("" if best == r["a"][t, j] else f" (가장 높게 매긴 것은 {ACT[best]})"))
            if r["hit"][t, j]:
                by = [self.name(t, k) for k in np.nonzero((r["a"][t] == PUNISH) & (r["focal"][t] == j))[0]]
                out.append("벌 받음: " + ", ".join(by))
            yield " | ".join(out)
            if r["dead"][t, j]:
                yield f"{t} · 죽음"


if __name__ == "__main__":
    kind, path, g, *rest = sys.argv[1:]
    log, rest = Log(path, int(g)), [int(x) for x in rest]
    for line in log.chronicle(*rest) if kind == "연대기" else log.diary(rest[0] - 1, *rest[1:]):
        print(line)
