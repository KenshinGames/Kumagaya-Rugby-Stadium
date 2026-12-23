"""まわりの地面の高さを国土地理院の標高タイル(DEM1A、なければ DEM5A)から取り、グラウンドの面を 0 とした格子にする。

  $P tools/dem.py            → refs/map/dem.npy(1 m 目、X・Y とも −400〜+400、行 = X、列 = Y)と、点の一覧の表示
出典: 国土地理院「地理院タイル(標高タイル)」
"""
import json
import math
import os
import subprocess

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 400
OUTER = -2.0          # 格子の外(±400 m より先)の高さ


def tile(kind, z, x, y):
    d = os.path.join(ROOT, "refs", "map", "dem")
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, f"{kind}_{z}_{x}_{y}.png")
    if not os.path.exists(p):
        subprocess.run(["curl", "-sf", "-o", p, f"https://cyberjapandata.gsi.go.jp/xyz/{kind}/{z}/{x}/{y}.png"])
    if not os.path.exists(p):
        return None
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    a = np.frombuffer(b, np.uint8).reshape(256, 256, 3).astype(float)
    v = a[..., 0] * 65536 + a[..., 1] * 256 + a[..., 2]
    h = np.where(v < 2 ** 23, v, v - 2 ** 24) * 0.01
    h[v == 2 ** 23] = np.nan
    return h


def main():
    s = json.load(open(os.path.join(ROOT, "config", "dimensions.json"), encoding="utf-8"))["site"]
    lat, lon, az = s["latitude"], s["longitude"], math.radians(s["x_axis_azimuth_deg"])
    g = np.arange(-R, R + 1.0)
    X, Y = np.meshgrid(g, g, indexing="ij")
    n = X * math.cos(az) + Y * math.sin(az)            # 北へ
    e = X * math.sin(az) - Y * math.cos(az)            # 東へ(+Y は +X の左)
    la = lat + n / 110950.0
    lo = lon + e / (111320.0 * math.cos(math.radians(lat)))
    out = None
    for kind, z in (("dem1a_png", 17), ("dem5a_png", 15)):
        N = 2 ** z * 256
        px = (lo + 180) / 360 * N
        py = (1 - np.arcsinh(np.tan(np.radians(la))) / math.pi) / 2 * N
        H = np.full(X.shape, np.nan)
        for tx in range(int(px.min() // 256), int(px.max() // 256) + 1):
            for ty in range(int(py.min() // 256), int(py.max() // 256) + 1):
                t = tile(kind, z, tx, ty)
                if t is None:
                    continue
                m = (px // 256 == tx) & (py // 256 == ty)
                H[m] = t[(py[m] % 256).astype(int), (px[m] % 256).astype(int)]
        print(kind, "値のある割合", np.isfinite(H).mean())
        out = H if out is None else np.where(np.isfinite(out), out, H)
    z0 = np.nanmedian(out[R - 40:R + 41, R - 30:R + 31])
    print("グラウンドの標高", z0)
    D = out - z0
    np.save(os.path.join(ROOT, "refs", "map", "dem.npy"), D)
    # 模型で使う 4 m 目の格子(config/terrain.json、cm の整数)。むらをならし、グラウンドとスタンドの下は少し下げ、端は一定の高さへ
    D = np.where(np.isfinite(D), D, np.nanmedian(D))
    def soft(D, sig):
        k = np.exp(-0.5 * (np.arange(-6, 7) / sig) ** 2); k /= k.sum()
        for ax in (0, 1):
            D = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 6, mode="edge"), k, "valid"), ax, D)
        return D
    r = np.maximum(np.abs(X), np.abs(Y))
    w = np.clip((r - 212) / 12, 0, 1)                                       # 外側(C グラウンドの土手など)は、段がなまらないよう弱めにならす
    D = soft(D, 2.0) * (1 - w) + soft(D, 0.8) * w
    inner = (np.abs(X) < 74) & (np.abs(Y) < 62)
    D = np.where(inner, np.minimum(D, -0.35), D)
    back = (np.abs(X) >= 72) & (np.abs(X) < 104) & (Y > -46) & (Y < 42)     # 南北の裏の床(endback.py が床を置く)の下
    D = np.where(back, np.minimum(D, -0.35), D)
    r = np.maximum(np.abs(X), np.abs(Y))
    w = np.clip((r - 350) / 45, 0, 1)
    D = D * (1 - w) + OUTER * w
    G = np.rint(D[::4, ::4] * 100).astype(int)
    with open(os.path.join(ROOT, "config", "terrain.json"), "w", encoding="utf-8") as f:
        json.dump({"_comment": "地面の高さ(cm、グラウンドが 0)。国土地理院の標高タイル DEM1A から tools/dem.py で作った。行 = X、列 = Y、どちらも −400 から 4 m おき",
                   "min": -R, "step": 4, "outer_cm": int(OUTER * 100), "z": G.tolist()}, f, ensure_ascii=False)


if __name__ == "__main__":
    main()
