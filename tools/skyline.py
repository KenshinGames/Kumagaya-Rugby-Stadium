"""遠くの山並みを、国土地理院の標高タイル(z = 10、1 画素 約 120 m)から作る。

  $P tools/skyline.py      → config/skyline.json
スタジアムの目の高さ(グラウンドの面から 10 m)から見て、方位 0.25°ごとに、距離の帯ごとの稜線(いちばん高く見える点)の距離と、
丸い地球と大気の曲がりを引いたあとの高さを求める。帯は手前から 4 つ。角度の低い所(0.15°より下)は家や木に隠れるので 0 にする。
出典: 国土地理院「地理院タイル(標高タイル)」
"""
import json
import math
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dem import ROOT, tile  # noqa: E402

Z = 10
RMAX = 130e3
BANDS = [(6e3, 28e3), (28e3, 48e3), (48e3, 75e3), (75e3, RMAX)]
RE = 6371e3 * 1.15          # 大気で光が曲がるぶん、地球を大きくみなす


def main():
    s = json.load(open(os.path.join(ROOT, "config", "dimensions.json"), encoding="utf-8"))["site"]
    lat, lon = s["latitude"], s["longitude"]
    n = 2 ** Z

    def pix(la, lo):
        x = (lo + 180) / 360 * n * 256
        y = (1 - np.arcsinh(np.tan(np.radians(la))) / math.pi) / 2 * n * 256
        return x, y
    dlat = RMAX / 111e3
    dlon = dlat / math.cos(math.radians(lat))
    x0, y0 = pix(lat + dlat, lon - dlon)
    x1, y1 = pix(lat - dlat, lon + dlon)
    tx = range(int(x0 // 256), int(x1 // 256) + 1)
    ty = range(int(y0 // 256), int(y1 // 256) + 1)
    G = np.zeros((len(ty) * 256, len(tx) * 256))
    jobs = [(i, j, x, y) for j, y in enumerate(ty) for i, x in enumerate(tx)]
    with ThreadPoolExecutor(4) as ex:
        T = list(ex.map(lambda q: tile("dem_png", Z, q[2], q[3]), jobs))
    for (i, j, _, _), t in zip(jobs, T):
        if t is not None:
            G[j * 256:(j + 1) * 256, i * 256:(i + 1) * 256] = np.nan_to_num(t)
    print("タイル", len(jobs), "なし", sum(t is None for t in T), "最高", G.max())
    az = np.arange(0, 360, 0.25)
    r = np.arange(5e3, RMAX, 100.0)
    A, R = np.meshgrid(np.radians(az), r, indexing="ij")
    la = lat + R * np.cos(A) / 110.95e3
    lo = lon + R * np.sin(A) / (111.32e3 * np.cos(np.radians((la + lat) / 2)))
    px, py = pix(la, lo)
    h = G[np.clip((py - ty[0] * 256).astype(int), 0, G.shape[0] - 1), np.clip((px - tx[0] * 256).astype(int), 0, G.shape[1] - 1)]
    base = s.get("ground_elevation", 30.0)
    hz = h - base - R ** 2 / (2 * RE)
    ang = (hz - 10.0) / R
    out = []
    for (a, b) in BANDS:
        m = (r >= a) & (r < b)
        k = ang[:, m].argmax(1)
        rr = r[m][k]
        zz = hz[:, m][np.arange(len(az)), k]
        el = np.degrees(np.arctan2(zz - 10, rr))
        out.append(dict(r=[int(v) for v in rr], z=[int(v) if e > 0.12 else -200 for v, e in zip(zz, el)], h=[int(v) for v in h[:, m][np.arange(len(az)), k]]))
        i = int(el.argmax())
        print("帯 %d-%d km: 最も高く見える方位 %.1f 高さ %.2f°(距離 %.0f km、標高 %d m)" % (a / 1e3, b / 1e3, az[i], el[i], rr[i] / 1e3, out[-1]["h"][i]))
    json.dump(dict(step=0.25, bands=out, source="国土地理院 標高タイル dem_png z10"), open(os.path.join(ROOT, "config", "skyline.json"), "w"), separators=(",", ":"))


if __name__ == "__main__":
    main()
