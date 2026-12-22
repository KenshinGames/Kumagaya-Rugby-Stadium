"""解いたカメラで、写真の中の平らな面を正面から見た絵に直す(段を数える、窓や看板を測るため)。

  $P tools/rect.py SE1 原点x,y,z 横の終わりx,y,z 縦の終わりx,y,z 1mの画素数 出力 [--grid 1] [--prof]
原点から横・縦のベクトルの面。絵の左上が原点+縦、左下が原点。--grid は線の間隔(m)。--prof は横に平均した縦の明るさの山の位置を出す
"""
import os
import subprocess
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from bundle import ROOT, project  # noqa: E402
from px3d import Cam  # noqa: E402


def load(path, W, H):
    b = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, path), "-vf", "scale=%d:%d" % (W, H), "-f", "rawvideo",
                        "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(H, W, 3).astype(np.float32)


def save(img, path):
    h, w = img.shape[:2]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-",
                    "-q:v", "2", path], input=np.clip(img, 0, 255).astype(np.uint8).tobytes())


def rect(key, O, A, B, ppm):
    c = Cam(key)
    im = load(c.file, c.W, c.H)
    O, A, B = (np.array(v, float) for v in (O, A, B))
    a, b = A - O, B - O
    w, h = int(np.linalg.norm(a) * ppm), int(np.linalg.norm(b) * ppm)
    s, t = np.meshgrid((np.arange(w) + .5) / w, 1 - (np.arange(h) + .5) / h)
    P = O + s[..., None] * a + t[..., None] * b
    q = project(c.c, P.reshape(-1, 3), c.W, c.H)
    x, y = np.clip(q[:, 0] - .5, 0, c.W - 2), np.clip(q[:, 1] - .5, 0, c.H - 2)
    i, j = x.astype(int), y.astype(int)
    fx, fy = (x - i)[:, None], (y - j)[:, None]
    v = (im[j, i] * (1 - fx) + im[j, i + 1] * fx) * (1 - fy) + (im[j + 1, i] * (1 - fx) + im[j + 1, i + 1] * fx) * fy
    return v.reshape(h, w, 3)


if __name__ == "__main__":
    key = sys.argv[1]
    O, A, B = ([float(v) for v in s.split(",")] for s in sys.argv[2:5])
    ppm, out = float(sys.argv[5]), sys.argv[6]
    v = rect(key, O, A, B, ppm)
    if "--prof" in sys.argv:
        g = v.mean(2).mean(1)[::-1]
        g = g - np.convolve(g, np.ones(int(ppm * 1.2)) / int(ppm * 1.2), "same")
        F = np.abs(np.fft.rfft(g * np.hanning(len(g)), 16 * len(g)))
        f = np.fft.rfftfreq(16 * len(g), 1 / ppm)
        m = (f > .6) & (f < 3)
        k = np.argsort(F * m)[::-1]
        pk = []
        for i in k:
            if all(abs(f[i] - q) > .15 for q in pk):
                pk.append(f[i])
            if len(pk) == 4:
                break
        L = np.linalg.norm(np.array(B) - O)
        print("周期(m)", ["%.3f → %.1f 段" % (1 / q, L * q) for q in pk])
    if "--grid" in sys.argv:
        g = float(sys.argv[sys.argv.index("--grid") + 1])
        for n, ax in ((v.shape[1], 1), (v.shape[0], 0)):
            for k in range(int(n / ppm / g) + 1):
                p = int(k * g * ppm)
                if p < n:
                    p = p if ax == 1 else n - 1 - p
                    sl = (slice(None), p) if ax == 1 else (p, slice(None))
                    v[sl] = v[sl] * .5 + np.array([255, 230, 0]) * .5
    save(v, out)
    print(out, v.shape[1], "x", v.shape[0])
