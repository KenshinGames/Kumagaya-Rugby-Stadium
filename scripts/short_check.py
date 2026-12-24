"""ショート動画のコマに、描き損じ(急に黒くなる・急に絵が変わる)がないかを調べる。
使い方: /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13 scripts/short_check.py [カット番号,...]
メモリが足りないと、一部の物だけが真っ黒に描かれることがある(2026-12-24 に起きた)。前後のコマと比べて見つける。
"""
import glob
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H, B = 270, 480, 15
ids = [int(v) for v in sys.argv[1].split(",")] if len(sys.argv) > 1 else range(1, 8)
for sid in ids:
    files = [p for p in sorted(glob.glob(os.path.join(ROOT, "build/short/s%02d/f*.jpg" % sid))) if not p.endswith(".part.jpg")]
    if len(files) < 3:
        continue
    lst = os.path.join(ROOT, "build", "short_check.txt")
    with open(lst, "w") as fh:
        fh.write("".join("file '%s'\n" % p for p in files))
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-vf", "scale=%d:%d" % (W, H), "-fps_mode", "passthrough",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)
    no = [int(os.path.basename(p)[1:5]) for p in files]
    if len(v) != len(files):
        print("カット %d: 読めたコマ %d / %d" % (sid, len(v), len(files)))
    black = (v.max(axis=3) < 8).mean(axis=(1, 2)) * 100
    g = v.astype(np.float32).mean(axis=3)
    d = np.abs(np.diff(g, axis=0)).reshape(len(v) - 1, H // B, B, W // B, B).mean(axis=(2, 4))   # 区画ごとの、前のコマとの差
    out = []
    for i in range(1, len(v)):
        if no[i] != no[i - 1] + 1:
            continue
        j = [k for k in range(max(0, i - 4), min(len(d), i + 3)) if k != i - 1]
        base = np.median(d[j], axis=0)
        jump = int(((d[i - 1] > 14) & (d[i - 1] > 5 * (base + 1))).sum())
        db = black[i] - black[i - 1]
        if jump >= 6 or abs(db) > 0.25:
            out.append("f%d(区画 %d、黒 %+.2f%%)" % (no[i], jump, db))
    print("カット %d: %d コマ、黒 %.2f〜%.2f%%  急な変化: %s" % (sid, len(v), black.min(), black.max(), " ".join(out) or "なし"))
