"""客席の面(席の背の上端を結ぶ面)を、2 枚以上の写真を重ねて一番よく合う位置に合わせる。

  $P tools/planefit.py SE1,SS1 原点 横の終わり 縦の終わり [--range 1.5] [--ppm 24] [--out 名前]
面は原点から横(まっすぐな列の向き)と縦。横は動かさず、縦の両端の高さを動かして、写真どうしの明るさの相関が一番高い所を探す。
列は水平と仮定。手前の端の水平の位置は高さと入れ替わるので動かさない(面そのものは同じ)。
"""
import itertools
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bundle import project  # noqa: E402
from px3d import Cam  # noqa: E402
from rect import load, save  # noqa: E402

_im = {}


def image(k):
    if k not in _im:
        c = Cam(k)
        _im[k] = load(c.file, c.W, c.H)
    return _im[k]


def sample(k, O, a, b, ppm):
    c = Cam(k); im = image(k)
    w, h = int(np.linalg.norm(a) * ppm), int(np.linalg.norm(b) * ppm)
    s, t = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
    q = project(c.c, (O + s[..., None] * a + t[..., None] * b).reshape(-1, 3), c.W, c.H)
    x, y = np.clip(q[:, 0] - .5, 0, c.W - 2), np.clip(q[:, 1] - .5, 0, c.H - 2)
    i, j = x.astype(int), y.astype(int); fx, fy = (x - i)[:, None], (y - j)[:, None]
    v = (im[j, i] * (1 - fx) + im[j, i + 1] * fx) * (1 - fy) + (im[j + 1, i] * (1 - fx) + im[j + 1, i + 1] * fx) * fy
    return v.reshape(h, w, 3)


def _hp(g, n):
    k = np.ones(n) / n
    f = lambda m: np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 0, np.apply_along_axis(lambda r: np.convolve(r, k, "same"), 1, m))
    d = g - f(g)
    return d / np.sqrt(f(d * d) + 4)


def score(keys, O, a, b, ppm):
    v = [_hp(sample(k, O, a, b, ppm).mean(2), max(3, int(ppm * 2.5))) for k in keys]
    m = int(ppm)
    return np.mean([np.mean(p[m:-m, m:-m] * q[m:-m, m:-m]) for p, q in itertools.combinations(v, 2)])


def fit(keys, O, A, B, rng=1.5, ppm=12, bend=True):
    O, A, B = (np.array(v, float) for v in (O, A, B))
    z = np.array([0.0, 0.0]); z3 = np.array([0, 0, 1.0])
    for r in (rng, rng / 3, rng / 9, rng / 27):
        best = None
        for d0 in np.linspace(-r, r, 7):
            for d1 in np.linspace(-r, r, 7):
                o = O + z3 * (z[0] + d0); e = B + z3 * (z[1] + d1)
                s = score(keys, o, A - O, e - o, ppm if r < rng else ppm * .6)
                if best is None or s > best[0]:
                    best = (s, z[0] + d0, z[1] + d1)
        z = np.array(best[1:])
    return best, O + z3 * z[0], B + z3 * z[1]


if __name__ == "__main__":
    keys = sys.argv[1].split(",")
    O, A, B = ([float(v) for v in s.split(",")] for s in sys.argv[2:5])
    g = lambda n, d: type(d)(sys.argv[sys.argv.index(n) + 1]) if n in sys.argv else d
    ppm = g("--ppm", 24.0)
    best, o, e = fit(keys, O, A, B, g("--range", 1.5))
    print("相関 %.3f" % best[0], "手前の端", o.round(2), "奥の端", e.round(2), "勾配 %.3f" % ((e[2] - o[2]) / np.hypot(*(e - o)[:2])))
    out = g("--out", "")
    a = np.array(A) - np.array(O)
    for k in keys:
        v = sample(k, o, a, e - o, ppm)
        p = v.mean(2).mean(1)[::-1]; n = int(ppm * 1.2); p = p - np.convolve(p, np.ones(n) / n, "same")
        F = np.abs(np.fft.rfft(p * np.hanning(len(p)), 16 * len(p))); f = np.fft.rfftfreq(16 * len(p), 1 / ppm)
        m = (f > .85) & (f < 1.5); i = np.argmax(F * m); L = np.linalg.norm(e - o)
        per = 1 / f[i]
        print("  %s 列の間隔: 奥行 %.3f 高さ %.3f(%.1f 段分)" % (k, per * np.hypot(*(e - o)[:2]) / L, per * (e - o)[2] / L, L / per))
        if out:
            save(v, "out/r10/g/%s_%s.jpg" % (out, k))
