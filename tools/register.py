"""写真と、同じカメラで描いた絵の細かいずれを、席の並ぶ面の上で測る(小さな窓ごとの相関)。カメラの検算と、解き直しの材料にする。

  blender -b build/kumagaya.blend -P scripts/compare.py -- --only 01,02 --width 1600 --samples 6 --dir reg
  $P tools/register.py 01 02 …                 # スタンドごとのずれ(画素、元の写真の大きさ)と、横・縦のずれ(m)
  $P tools/register.py --add OUT.json 01 02 …  # バンドルの観測として足した JSON を書く(点は席の札。模型の位置を ±8 cm で信じる)
"""
import json
import os
import re
import sys

import numpy as np

from px3d import Cam
from read_seats import ROOT, image, project, seats

W = 1600
TOL = 0.10              # 模型の席の位置をどこまで信じるか(m)
STANDS = ("west", "north", "east", "south", "north_c1", "south_c0")


def blur(a, r):
    """箱のぼかしを 2 回。"""
    for _ in range(2):
        for ax in (0, 1):
            p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in (0, 1)], mode="edge")
            c = np.cumsum(p, ax)
            a = (np.take(c, np.arange(2 * r + 1, c.shape[ax]), ax) - np.take(c, np.arange(0, c.shape[ax] - 2 * r - 1), ax)) / (2 * r + 1)
    return a


def high(im):
    g = np.sqrt(im.astype(np.float32) @ np.array([0.45, 0.45, 0.1], np.float32) / 255)
    g = g - blur(g, 14)
    return g / np.sqrt(blur(g * g, 20) + 2e-4)


def items():
    t = open(os.path.join(ROOT, "scripts", "compare.py"), encoding="utf-8").read()
    return {m[0][:2]: (m[0], m[1]) for m in re.findall(r'\("(\d\d_\w+)", "[^"]+", \w+, "(\w+)"', t)}


def match(P, R, x, y, pw, ph, R0):
    """写真 P の (x, y) のまわりの絵 R の切れ端が、どれだけずれているか。(dx, dy, 相関, 2 番目の山)"""
    x, y = int(round(x)), int(round(y))
    H, Wd = P.shape
    if x - pw - R0 < 0 or y - ph - R0 < 0 or x + pw + R0 >= Wd or y + ph + R0 >= H:
        return None
    a = R[y - ph:y + ph + 1, x - pw:x + pw + 1]
    a = (a - a.mean()) / (a.std() + 1e-6)
    b = P[y - ph - R0:y + ph + R0 + 1, x - pw - R0:x + pw + R0 + 1]
    F = np.fft.rfft2(b) * np.conj(np.fft.rfft2(a, b.shape))
    c = np.fft.irfft2(F, b.shape)[: 2 * R0 + 1, : 2 * R0 + 1] / a.size
    cs = lambda q: np.pad(np.cumsum(np.cumsum(q.astype(np.float64), 0), 1), ((1, 0), (1, 0)))
    box = lambda q: (lambda s, n, m: s[n:, m:] - s[:-n, m:] - s[n:, :-m] + s[:-n, :-m])(cs(q), 2 * ph + 1, 2 * pw + 1) / a.size
    c = c / np.sqrt(np.maximum(box(b * b) - box(b) ** 2, 1e-6))
    j, i = np.unravel_index(np.argmax(c), c.shape)
    v = c[j, i]
    m = c.copy(); m[max(0, j - 2):j + 3, max(0, i - 2):i + 3] = -1
    if not (0 < i < 2 * R0 and 0 < j < 2 * R0):
        return None
    sx = 0.5 * (c[j, i - 1] - c[j, i + 1]) / (c[j, i - 1] - 2 * v + c[j, i + 1])
    sy = 0.5 * (c[j - 1, i] - c[j + 1, i]) / (c[j - 1, i] - 2 * v + c[j + 1, i])
    return i + sx - R0, j + sy - R0, v, m.max()


def register(no, show=True, R0=14):
    name, key = items()[no]
    c = Cam(key)
    s = c.W / W                                                       # 元の写真の画素への倍率
    Hh = int(round(W * c.H / c.W / 2) * 2)
    P = high(image(c.file, W, Hh)); R = high(image("out/reg/%s.jpg" % name, W, Hh))
    out = []
    for st in STANDS:
        L = seats(st)
        w = np.array([*L[:, 8:10].mean(0), 0])
        q = project(c.c, L[:, 5:8], c.W, c.H) / s
        a = project(c.c, L[:, 5:8] + 0.45 * w, c.W, c.H) / s
        px = np.hypot(*(a - q).T)
        front = (L[:, 5:7] - c.loc[:2]) @ np.array([w[1], -w[0]]) * np.sign(-L[:, 5:7].mean(0) @ np.array([w[1], -w[0]]))
        ok = ((L[:, 5:8] - c.loc) @ c.f > 3) & (px > 1.8) & (px < 40) & (front < 0)
        if ok.sum() < 40:
            continue
        x, y = q[ok].T
        cell = {}
        for i, a, b in zip(np.where(ok)[0], (x // 70).astype(int), (y // 44).astype(int)):
            cell.setdefault((a, b), []).append(i)
        for (a, b), I in cell.items():
            cx, cy = a * 70 + 35, b * 44 + 22
            i = I[np.argmin((q[I, 0] - cx) ** 2 + (q[I, 1] - cy) ** 2)]
            m = match(P, R, *q[i], 40, 24, R0)
            if m and m[2] > 0.42 and m[2] - m[3] > 0.05:
                out.append((st, i, *(q[i] * s), m[0] * s, m[1] * s, m[2], px[i] * s / 0.45))
    if show:
        print("%s %s" % (no, key))
        for st in STANDS:
            o = np.array([v[2:] for v in out if v[0] == st])
            if len(o) >= 4:
                e = [np.percentile(o[:, k], (10, 50, 90)) for k in (2, 3)]
                print("   %-9s 窓 %3d  横 %s 画素  縦 %s 画素  中央の横のずれ %+.2f m  相関 %.2f" % (st, len(o), "/".join("%+.1f" % v for v in e[0]), "/".join("%+.1f" % v for v in e[1]), np.median(o[:, 2] / o[:, 5]), np.median(o[:, 4])))
    return key, out


def add(path, nos):
    """ずれを観測としてバンドルに足す。"""
    D = json.load(open(os.path.join(ROOT, "tools", "cams", "bundle.json"), encoding="utf-8"))
    for k in D["obs"]:
        D["obs"][k] = [o for o in D["obs"][k] if not o[0].startswith("S:")]
    D["soft"] = [s for s in D["soft"] if not str(s[1]).startswith("S:")]
    used = {}
    for no in nos:
        key, out = register(no)
        # 近くの窓と食い違うもの(人や旗)を除く
        for st in STANDS:
            o = [v for v in out if v[0] == st]
            if len(o) < 5:
                continue
            A = np.array([v[2:6] for v in o])
            B = np.stack([np.ones(len(A)), A[:, 0] / 2000, A[:, 1] / 2000], 1)
            wt = np.ones(len(A))
            for _ in range(10):
                k = np.linalg.lstsq(B * wt[:, None], A[:, 2:4] * wt[:, None], rcond=None)[0]
                e = np.hypot(*(A[:, 2:4] - B @ k).T); wt = 1 / (1 + (e / 1.5) ** 2)
            good = [o[i] for i in np.where(e < 4)[0]]
            step = max(1, len(good) // 14)
            for v in good[::step]:
                n = "S:%s:%d" % (st, v[1])
                D["obs"][key].append([n, round(v[2] + v[4], 1), round(v[3] + v[5], 1), 0.5])
                used[n] = seats(st)[v[1], 5:8]
    for n, p in used.items():
        for ax in range(3):
            D["soft"].append(["at", n, ax, round(float(p[ax]), 3), TOL])
        D["solved"]["points"].setdefault(n, [float(v) for v in p])
    json.dump(D, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("足した点", len(used), "観測", sum(1 for k in D["obs"] for o in D["obs"][k] if o[0].startswith("S:")))


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "--add":
        add(a[1], a[2:])
    else:
        for n in a:
            register(n)
