"""席のブロック(通路と通路の間)の両端を、写真ごとに測る。背の殻の高さで横に色を読み、青(席)と灰(通路)の境目を探す。

  $P tools/block_edges.py west 1 K25 SE1 SE2 …     # スタンド、段の組(1 下段 / 4 上段)、写真
出力は「写真の境目 − 模型の境目」(m、横の向き +u。西は +X = 北)。どの写真でも同じ値なら通路の位置が違い、写真ごとに違えばカメラのずれ。
"""
import sys

import numpy as np

from read_seats import image, project, seats, _take
from px3d import Cam


def edges(name, seg, key, half=0.225):
    c = Cam(key)
    im = image(c.file, c.W, c.H)
    L = seats(name)
    L = L[L[:, 0] == seg]
    out = []
    w = np.array([*L[:, 8:10].mean(0), 0])
    n = np.array([w[1], -w[0], 0])
    if n[:2] @ -L[:, 5:7].mean(0) < 0:
        n = -n
    ends = {}
    for b in {(r, k) for r, k in L[:, 1:3].astype(int).tolist()}:
        s = L[(L[:, 1] == b[0]) & (L[:, 2] == b[1])]
        s = s[np.argsort(s[:, 3])]
        if len(s) < 4:
            continue
        u = s[:, 5] * w[0] + s[:, 6] * w[1]
        for side, p, x in ((-1, s[0, 5:8], u[0]), (1, s[-1, 5:8], u[-1])):
            ends.setdefault((side, round((x + side * half) / 0.1)), []).append(p)
    t = np.arange(-1.0, 1.001, 0.03)                                  # 境目からの横の距離。外向きが +
    res = []
    for (side, k), P in ends.items():
        P = np.array(P)
        if len(P) < 5:
            continue
        pts = P[:, None, None] + side * (half + t)[None, :, None, None] * w + np.array([[0, 0, z] for z in (0.03, 0.0, -0.03)])[None, None]
        q = project(c.c, pts.reshape(-1, 3), c.W, c.H).reshape(pts.shape[:3] + (2,))
        dep = (pts - c.loc) @ c.f
        ok = (dep.min((1, 2)) > 1) & ((c.loc - P) @ n > 0) & (q[..., 0].min((1, 2)) > 3) & (q[..., 0].max((1, 2)) < c.W - 4) & (q[..., 1].min((1, 2)) > 3) & (q[..., 1].max((1, 2)) < c.H - 4)
        if ok.sum() < 5:
            continue
        px = np.median(np.hypot(*(q[ok][:, -1, 1] - q[ok][:, 0, 1]).T)) / 2.0 * 0.45
        if px < 3:
            continue
        v = np.log(_take(im, q[ok]) + 0.004)
        h = np.median((v[..., 0] - v[..., 2]).mean(2), 0)             # 赤と青の比。席は小さく、コンクリートは大きい
        best = []
        for i in range(8, len(t) - 8):
            a, b = h[max(0, i - 12):i], h[i:i + 12]
            best.append(((b.mean() - a.mean()) / (0.08 + a.std() + b.std()), t[i], b.mean() - a.mean()))
        sc, x, d = max(best)
        res.append((side, k * 0.1, x * side, d, sc, px, ok.sum()))
    return sorted(res, key=lambda r: r[1])


if __name__ == "__main__":
    name, seg, keys = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    T = {}
    for k in keys:
        for side, u, x, d, sc, px, m in edges(name, seg, k):
            if d > 0.12 and sc > 1.0:
                T.setdefault((u, side), {})[k] = x
    print("u".rjust(7), "端", " ".join(k.rjust(6) for k in keys))
    for (u, side) in sorted(T):
        print("%7.1f %s %s" % (u, "左" if side < 0 else "右", " ".join(("%+.2f" % T[u, side][k]).rjust(6) if k in T[u, side] else "     ." for k in keys)))
