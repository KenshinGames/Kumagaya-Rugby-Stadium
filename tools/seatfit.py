"""席 1 脚の輪郭(scripts/kg/seats.py の寸法)を、解いたカメラで写真に重ねる。形と、段の位置の両方を確かめる。

  $P tools/seatfit.py SE2 0,.72,.3,.28 1400 out/pair/sf.png [south,north] [段の塊/段/かたまり/列 ...]
席の位置は build/seatlist.json。後ろに番号を並べると、その席だけ描く。寸法は scripts/kg/seats.py の PROFILE の行をそのまま読む。
"""
import json
import math
import os
import re
import subprocess
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from px3d import Cam  # noqa: E402

ROOT = os.path.dirname(HERE)
REFS = os.path.join(ROOT, "refs", "commons")


def image(path, x, y, w, h, W):
    H = int(round(h * W / w / 2)) * 2
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "crop=%d:%d:%d:%d,scale=%d:%d" % (w, h, x, y, W, H), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(H, W, 3).copy()


def save(A, path):
    h, w = A.shape[:2]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-", "-frames:v", "1", path], input=A.tobytes(), check=True)


def draw(A, P, col):
    h, w = A.shape[:2]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        if max(abs(x0), abs(x1), abs(y0), abs(y1)) > 9000:
            continue
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        xs = np.round(np.linspace(x0, x1, n)).astype(int); ys = np.round(np.linspace(y0, y1, n)).astype(int)
        k = (xs >= 0) & (xs < w) & (ys >= 0) & (ys < h)
        A[ys[k], xs[k]] = col


def dims():
    src = open(os.path.join(ROOT, "scripts", "kg", "seats.py"), encoding="utf-8").read()
    ns = {"math": math}
    for n in ("SHELL_HW", "REAR", "CUP_X", "CUP_Y", "CUP_R", "CUP_Z", "PAN", "PAN_Y", "PANEL"):
        m = re.search(r"^%s = .*$" % n, src, re.M)
        if m:
            exec(m.group(0), ns)
    return ns


def outline(D):
    """[(色, [(x, y, z), ...])]。後ろの面の輪郭、上の縁、輪、板、座面。"""
    def lerp(P, z):
        for (z0, y0), (z1, y1) in zip(P, P[1:]):
            if z <= z1:
                return y0 + (y1 - y0) * (z - z0) / (z1 - z0)
        return P[-1][1]
    R, HW = D["REAR"], D["SHELL_HW"]
    zz = [z for z, _ in R] + [0.9765]
    L = [(-lerp(HW, z), lerp(R, z), z) for z in zz]
    out = [((255, 40, 40), L + [(-x, y, z) for x, y, z in L[::-1]] + L[:1]), ((255, 170, 0), [(0, lerp(R, z), z) for z in zz])]
    cx, cy, r, z = D["CUP_X"], D.get("CUP_Y", -0.020), D.get("CUP_R", 0.055), D.get("CUP_Z", 0.745)
    tl = math.tan(math.radians(12))
    for q, zq in ((r, z), (r * 0.78, 0.665)):
        out.append(((255, 255, 0), [(cx + q * math.cos(a), cy + q * math.sin(a) - (z - zq) * 0.18, zq - q * math.sin(a) * tl) for a in [2 * math.pi * i / 24 for i in range(25)]]))
    if "PANEL" in D:
        out.append(((0, 255, 120), [tuple(p) for p in D["PANEL"]] + [tuple(D["PANEL"][0])]))
    if "PAN" in D:
        yb = D["PAN_Y"]
        out.append(((255, 0, 255), [(x, lerp(yb, v), v) for x, v in D["PAN"]] + [(-x, lerp(yb, v), v) for x, v in D["PAN"][::-1]]))
    return out


if __name__ == "__main__":
    key, rect, W, dst = sys.argv[1], [float(v) for v in sys.argv[2].split(",")], int(sys.argv[3]), sys.argv[4]
    stands = sys.argv[5].split(",") if len(sys.argv) > 5 else ["south"]
    pick = set(sys.argv[6:])
    c = Cam(key)
    x, y, w, h = int(rect[0] * c.W), int(rect[1] * c.H), int(rect[2] * c.W), int(rect[3] * c.H)
    A = image(os.path.join(REFS, os.path.basename(c.file)), x, y, w, h, W)
    s = W / w
    O = outline(dims())
    T = json.load(open(os.path.join(ROOT, "build", "seatlist.json")))
    pit = {n: json.load(open(os.path.join(ROOT, "config", "dimensions.json")))["stands"].get(n, {}).get("pitch", 0.45) for n in stands}
    seen = []
    for n in stands:
        for q in T[n]:
            f, wd = np.array(q[5:8]), np.array([q[8], q[9], 0.0])
            nd = np.array([-wd[1], wd[0], 0.0])
            o = f + 0.12 * nd - (0, 0, 0.60)
            v = o - c.loc
            if v @ c.f < 0.4 or np.hypot(v[0], v[1]) > 22:
                continue
            p = (c.proj(o + (0, 0, 0.7)) - (x, y)) * s
            if not (-0.2 * W < p[0] < 1.2 * W and -0.3 * A.shape[0] < p[1] < 1.3 * A.shape[0]):
                continue
            tag = "%d/%d/%d/%d" % tuple(q[:4])
            seen.append((round(float(np.linalg.norm(v)), 2), n, tag, [int(t) for t in p]))
            if pick and tag not in pick:
                continue
            for col, L in O:
                draw(A, [tuple((c.proj(o + wd * (a * pit[n] / 0.45) + nd * b + (0, 0, z)) - (x, y)) * s) for a, b, z in L], col)
    save(A, dst)
    for t in sorted(seen)[:40]:
        print(*t)
