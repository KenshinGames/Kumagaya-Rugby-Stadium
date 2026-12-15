"""写し取った席の点を写真の上に打って確かめる(紺=黒、青=青、水色=水色、白=赤、捨てた点=黄)。

  python3.13 tools/trace_debug.py カメラ x0 y0 w h 出力.png
"""
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from seat_classify import classify  # noqa: E402

cam, x0, y0, w, h, out = sys.argv[1], *map(int, sys.argv[2:6]), sys.argv[6]
import json  # noqa: E402
cfg = json.load(open(os.path.join(ROOT, "tools", "cams", cam + ".json")))
d = np.load(os.path.join(ROOT, "out", "trace", "raw.npz"))
o = d["obs"]
ci = list(d["cams"]).index(cam)
keys = d["keys"]
st = np.array([k.split("|")[0] for k in keys])
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", os.path.join(ROOT, cfg["photo"]), "-vf", "crop=%d:%d:%d:%d" % (w, h, x0, y0),
                      "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
img = np.frombuffer(raw, np.uint8).reshape(h, w, 3).copy()
col = {"N": (0, 0, 0), "B": (0, 60, 255), "S": (0, 230, 255), "W": (255, 0, 0), "": (255, 255, 0)}
m = o[:, 1] == ci
cls = np.full(len(o), "", dtype="<U1")
for s in np.unique(st):
    mm = m & (st[o[:, 0].astype(int)] == s)
    if mm.sum() >= 30:
        rgb = o[mm, 2:5]
        cls[mm] = classify(rgb)
for j in np.nonzero(m)[0]:
    x, y = int(round(o[j, 6])) - x0, int(round(o[j, 7])) - y0
    if 1 <= x < w - 1 and 1 <= y < h - 1:
        img[y, x] = col[cls[j]]
        img[y - 1, x] = img[y + 1, x] = img[y, x - 1] = img[y, x + 1] = col[cls[j]]
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-",
                "-vf", "scale=%d:%d:flags=neighbor" % (w * 2, h * 2), out], input=img.tobytes())
