"""解いたカメラ(tools/cams/bundle.json)で、写真の画素と座標を行き来する。画素は元の写真の画素(左上が原点)。

  P=/Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13
  $P tools/px3d.py hit SE2 y=-61.2 100,420 900,420     # 面(X= / Y= / Z=)との交点
  $P tools/px3d.py at SE2 0,-61.2,11.7                 # 座標 → 画素
  $P tools/px3d.py tri SE2:100,420 K04:300,500 ...     # 同じ点を 2 枚以上で読んで座標を出す(残りの画素の誤差つき)
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bundle import PATH, basis, project  # noqa: E402

_D = json.load(open(PATH, encoding="utf-8"))


class Cam:
    def __init__(self, key):
        c, s = _D["cams"][key], _D["solved"]["cams"][key]
        self.W, self.H, self.file = c["W"], c["H"], c["file"]
        self.c = np.array(list(s["loc"]) + [math.radians(s[k]) for k in ("yaw", "pitch", "roll")] + [s["lens"], s["k1"]])
        self.loc = self.c[:3]
        self.r, self.u, self.f = basis(*self.c[3:6])

    def ray(self, px, py):
        g = self.c[6] / 36.0 * self.W
        xd, yd = (px - self.W / 2) / g, (self.H / 2 - py) / g
        x, y = xd, yd
        for _ in range(6):
            k = 1 + self.c[7] * (x * x + y * y)
            x, y = xd / k, yd / k
        d = self.f + x * self.r + y * self.u
        return d / np.linalg.norm(d)

    def hit(self, px, py, ax, val):
        ax = "xyz".index(ax) if isinstance(ax, str) else ax
        d = self.ray(px, py)
        return self.loc + (val - self.loc[ax]) / d[ax] * d

    def proj(self, p):
        return project(self.c, np.array([p], float), self.W, self.H)[0]


def tri(obs):
    """obs = [(写真, px, py), ...] → (座標, 写真ごとの誤差の画素)"""
    cs = [(Cam(k), x, y) for k, x, y in obs]
    A, b = np.zeros((3, 3)), np.zeros(3)
    for c, x, y in cs:
        d = c.ray(x, y); M = np.eye(3) - np.outer(d, d)
        A += M; b += M @ c.loc
    p = np.linalg.solve(A, b)
    for _ in range(10):
        J, r = [], []
        for c, x, y in cs:
            q = c.proj(p); r += list(q - (x, y))
            J.append(np.stack([(c.proj(p + e) - q) / 1e-3 for e in np.eye(3) * 1e-3], 1))
        p = p - np.linalg.lstsq(np.concatenate(J), np.array(r), rcond=None)[0]
    return p, [float(np.hypot(*(c.proj(p) - (x, y)))) for c, x, y in cs]


def line(obs, ax="x"):
    """ax に平行なまっすぐな線を 2 枚以上で読む。obs = [(写真, (x1, y1), (x2, y2)), ...] → 残りの 2 軸の座標と、線からの外れ(m)"""
    ax = "xyz".index(ax)
    o = [i for i in range(3) if i != ax]
    A, b = [], []
    for k, p, q in obs:
        c = Cam(k)
        n = np.cross(c.ray(*p), c.ray(*q))
        n2 = n[o] / np.linalg.norm(n[o])
        A.append(n2); b.append(n2 @ c.loc[o])
    A, b = np.array(A), np.array(b)
    s = np.linalg.lstsq(A, b, rcond=None)[0]
    return s, A @ s - b


if __name__ == "__main__":
    m = sys.argv[1]
    if m == "tri":
        o = []
        for a in sys.argv[2:]:
            k, v = a.split(":"); x, y = v.split(","); o.append((k, float(x), float(y)))
        p, e = tri(o)
        print("X %.2f  Y %.2f  Z %.2f" % tuple(p), " 誤差(画素)", " ".join("%s %.1f" % (a[0], b) for a, b in zip(o, e)))
    else:
        c = Cam(sys.argv[2])
        if m == "at":
            for a in sys.argv[3:]:
                print(a, "->", "%.0f %.0f" % tuple(c.proj([float(v) for v in a.split(",")])))
        else:
            ax, val = sys.argv[3].split("=")
            for a in sys.argv[4:]:
                x, y = a.split(",")
                print(a, "->", "X %.2f  Y %.2f  Z %.2f" % tuple(c.hit(float(x), float(y), ax, float(val))))
