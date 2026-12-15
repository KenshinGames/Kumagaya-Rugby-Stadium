"""解いたカメラ(tools/cams/*.json の solved)で、模型の芝のラインとポスト、足した線を写真の上に描く。
ラインと写真の線が重なればカメラは正しい。重ならない所が、見立ての間違いか模型の違い。

  $PY tools/overlay.py tools/cams/se2.json out.png [--scale 0.5] [--extra tools/cams/extra.json]

extra.json は {"名前": [[X, Y, Z], ...], ...} の折れ線(スタンドの縁など、確かめたい物)。
"""
import json
import math
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fitcam import cam_of, project  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def field_lines(ig=11.0):
    L = []
    for y in (35, -35):
        L.append(("touch", [(-50 - ig, y, 0), (50 + ig, y, 0)]))
    for x in (-50, 50, -28, 28, 0, -50 - ig, 50 + ig):
        L.append(("x%g" % x, [(x, -35, 0), (x, 35, 0)]))
    for x in (-10, 10):
        L.append(("x%g" % x, [(x, -35, 0), (x, 35, 0)]))
    for y in (30, -30, 20, -20):
        L.append(("dash", [(-50, y, 0), (50, y, 0)]))
    for x in (-45, 45):
        L.append(("dash", [(x, -35, 0), (x, 35, 0)]))
    for x in (-50, 50):
        for y in (2.875, -2.875):
            L.append(("post", [(x, y, 0), (x, y, 13.6)]))
        L.append(("post", [(x, 2.875, 3.0), (x, -2.875, 3.0)]))
    return L


def main():
    cfgp, out = sys.argv[1], sys.argv[2]
    scale = float(sys.argv[sys.argv.index("--scale") + 1]) if "--scale" in sys.argv else 0.5
    ig = float(sys.argv[sys.argv.index("--ingoal") + 1]) if "--ingoal" in sys.argv else 11.0
    cfg = json.load(open(cfgp))
    W, H = cfg["W"], cfg["H"]
    w, h = int(W * scale), int(H * scale)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, cfg["photo"]), "-vf", "scale=%d:%d" % (w, h),
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True).stdout
    img = np.frombuffer(raw, np.uint8).reshape(h, w, 3).copy()
    p = cam_of(cfg)
    lines = field_lines(ig)
    if "--extra" in sys.argv:
        for k, v in json.load(open(sys.argv[sys.argv.index("--extra") + 1])).items():
            lines.append(("extra:" + k, v))
    col = {"touch": (255, 0, 255), "post": (255, 255, 0), "dash": (0, 255, 255)}
    C = np.array(p[:3])
    from fitcam import basis
    f, _, _ = basis(p[3], p[4], p[5])
    for name, pts in lines:
        c = col.get(name, (255, 60, 60) if not name.startswith("extra") else (60, 255, 60))
        P = np.array(pts, float)
        # 細かく分けて、カメラの前にある点だけ描く
        for a, b in zip(P[:-1], P[1:]):
            n = max(2, int(np.linalg.norm(b - a) * 4))
            S = np.linspace(a, b, n)
            S = S[(S - C) @ f > 1.0]
            if len(S) < 2:
                continue
            q = project(p, S, W, H) * scale
            for (x0, y0), (x1, y1) in zip(q[:-1], q[1:]):
                m = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
                for t in np.linspace(0, 1, m):
                    x, y = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
                    if 0 <= x < w and 0 <= y < h:
                        img[y, x] = c
    for q in cfg["points"]:
        x, y = q[3] * scale, q[4] * scale
        for d in range(-4, 5):
            for (xx, yy) in ((x + d, y), (x, y + d)):
                if 0 <= int(xx) < w and 0 <= int(yy) < h:
                    img[int(yy), int(xx)] = (0, 255, 0)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h),
                    "-i", "-", out], input=img.tobytes(), check=True)
    print("書いた", out)


if __name__ == "__main__":
    main()
