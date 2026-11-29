"""0단계 덧셈(`runs/sync-count/s0b.json`)을 develop 기록 "P19 엔진 판 0단계 덧셈" 절의 눈금으로 읽는다(신호 1번 · 거리 16 · keep).

    python3 sessions/develop/run5/sync0b_read.py <s0b.json> [<s0.json>]

값은 sync_bite 0.15로 치고 끼니 섭취의 %로 찍는다. 둘째 파일을 주면 앞 결과와 같은 숫자인지(도구 확인) 한 줄 찍는다.
"""
import json
import sys

B = 0.15
d = json.load(open(sys.argv[1]))
sm = d["summary"]["keep"]
x = sm["ch"]["0"]["r"]["16"]
intake = sm["intake_rate_k"]["mean"]
print(f"판 {len(d['reps'])} · 섭취(개체 1,000스텝당) {intake:.3f} · 곁에서 난 울림 {x['near_pulses_per_agent_k']['mean']:.3f} · "
      f"곁 울림 비율 {x['pulse_rate_near']['mean']:.4f}")
if len(sys.argv) > 2:
    o = json.load(open(sys.argv[2]))["summary"]["keep"]["ch"]["0"]["r"]["16"]
    print("앞 결과와 같은가: f75 한 입", x["rule"]["f75"]["bites_k"]["mean"], o["rule"]["f75"]["bites_k"]["mean"],
          "· 뒤처짐 0", x["pairs"]["0"]["ex_jit"]["mean"], o["pairs"]["0"]["ex_jit"]["mean"])


def pc(v):
    return f"{v * B / intake * 100:.2f}%"


PH = ("0.125", "0.25", "0.5", "1")
for r in ("m2", "f50", "f60", "f66", "f75", "s50", "lin"):
    a, f = x["arm"][r], x["rule"][r]["flip"]
    print(r, "같은 박자÷무작위", round(x["virt"][r]["sync_over_rand"]["mean"], 2),
          "| clock(φ 12.5·25·50·100%)", " ".join(pc(a[f"clock_{p}"]["mean"]) for p in PH),
          "| clock÷rand", " ".join(f"{a[f'clock_{p}']['mean'] / a[f'rand_{p}']['mean']:.1f}" for p in PH),
          "| 첫걸음 ㄱ", pc(a["lone_half"]["mean"] - a["lone_res"]["mean"]),
          "ㄴ", f"{x['near_pulses_per_agent_k']['mean'] * f['gain']['mean'] * B / intake * 100:.4f}%",
          "| 거저", pc(x["rule"][r]["bites_per_agent_k"]["mean"]), "| 식 바탕", pc(a["lone_res"]["mean"]))
