# 들리는 신호 2번 합에서 터줏대감 몫 vs 보통 개체 몫(거리 가중, 체크포인트 한 장, 시뮬레이션 없음)
import sys, numpy as np
sys.path.insert(0, "wayfinder/stage2-4")
import convention as cv
from kkumteul import checkpoint as ckpt
w, _ = ckpt.load(sys.argv[1]); s = w.s; cfg = w.cfg
al = s.alive & (s.asleep <= 0)
eld = cv.elder_mask(s.ids) & al
free = al & ~cv.elder_mask(s.ids)
x, y = s.x.astype(float), s.y.astype(float); r = cfg.hear_range
sig = np.abs(s.sig[:, 1].astype(float))
E, F, Fs = [], [], []
idx = np.flatnonzero(free)
for i in idx[:: max(1, len(idx)//400)]:
    dx = np.abs(x - x[i]); dx = np.minimum(dx, cfg.world_w - dx)
    dy = np.abs(y - y[i]); dy = np.minimum(dy, cfg.world_h - dy)
    d = np.sqrt(dx*dx + dy*dy); m = (d <= r); m[i] = False
    wg = 1 - d / r
    E.append((wg * (m & eld)).sum())            # 터줏대감은 크기 1
    F.append((wg * sig * (m & free)).sum())     # 보통 개체는 실제 크기
    Fs.append(np.median(sig[m & free]) if (m & free).any() else np.nan)
E, F = np.array(E), np.array(F)
has = E > 0
print("표본", len(E), "곁에 터줏대감 있는 몫", has.mean().round(3))
print("가중 합 중앙값: 터줏대감 %.2f · 보통 개체 %.2f · 터줏대감 몫 %.3f" % (np.median(E[has]), np.median(F[has]), np.median(E[has] / (E[has] + F[has]))))
print("보통 개체 |신호2| 중앙값 %.3f" % np.nanmedian(Fs))
