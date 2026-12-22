"""スタジアムのまわり(〜2.9 km)の地面の色・屋根の色・林の場所を、国土地理院の空中写真(z = 16、1 画素 約 1.9 m)から拾う。

  $P tools/around.py    → config/ground_far.jpg(模型の座標にそろえた地面の色、1 画素 3 m。建物と林の所は周りの色で埋める)、
                          config/around.json(林の点 [x, y]、町の建物の屋根の色の番号、番号ごとの色)
林: 暗い緑〜茶で、ざらざらした所(畑はなめらかなので入らない)。
出典: 国土地理院「地理院タイル(全国最新写真)」を加工。
"""
import json
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dem import ROOT  # noqa: E402

Z, R, PX = 16, 2900.0, 3.0
STEP = 9.0


def tile(q):
    p = os.path.join(ROOT, "refs", "map", "photo16_%d_%d.jpg" % q)
    if not os.path.exists(p):
        subprocess.run(["curl", "-sf", "-o", p, "https://cyberjapandata.gsi.go.jp/xyz/seamlessphoto/%d/%d/%d.jpg" % ((Z,) + q)])
    if not os.path.exists(p):
        return None
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.uint8).reshape(256, 256, 3)


def box(a, k):
    c = np.cumsum(np.cumsum(np.pad(a, ((k + 1, k), (k + 1, k)), mode="edge"), 0), 1)
    n = 2 * k + 1
    return (c[n:, n:] - c[:-n, n:] - c[n:, :-n] + c[:-n, :-n]) / n ** 2


def fill(M, b):
    """点の少ない多角形(建物)の画素。M に True を書く。"""
    n = M.shape[0]
    P = np.array(b, float).reshape(-1, 2)
    i, j = (P[:, 0] + R) / PX, (P[:, 1] + R) / PX
    a0, a1, b0, b1 = int(i.min()) - 1, int(i.max()) + 2, int(j.min()) - 1, int(j.max()) + 2
    M[max(0, a0):min(n, a1), max(0, b0):min(n, b1)] = True


def main():
    s = json.load(open(os.path.join(ROOT, "config", "dimensions.json"), encoding="utf-8"))["site"]
    lat, lon, az = s["latitude"], s["longitude"], math.radians(s["x_axis_azimuth_deg"])
    n = 2 ** Z * 256
    k = n / 360 / (111.32e3 * math.cos(math.radians(lat)))
    cx = (lon + 180) / 360 * n
    cy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n
    r = R * 1.43 * k
    X = range(int((cx - r) // 256), int((cx + r) // 256) + 1)
    Y = range(int((cy - r) // 256), int((cy + r) // 256) + 1)
    J = [(x, y) for y in Y for x in X]
    with ThreadPoolExecutor(6) as ex:
        T = list(ex.map(tile, J))
    A = np.zeros((len(Y) * 256, len(X) * 256, 3), np.uint8)
    for (x, y), t in zip(J, T):
        if t is not None:
            A[(y - Y[0]) * 256:(y - Y[0] + 1) * 256, (x - X[0]) * 256:(x - X[0] + 1) * 256] = t
    # 模型の座標にそろえる: G[i, j] は X = −R + i PX、Y = −R + j PX
    g = np.arange(-R, R, PX)
    XX, YY = np.meshgrid(g, g, indexing="ij")
    N, E = XX * math.cos(az) + YY * math.sin(az), XX * math.sin(az) - YY * math.cos(az)
    U = np.clip((cx + E * k - X[0] * 256).astype(int), 0, A.shape[1] - 1)
    V = np.clip((cy - N * k - Y[0] * 256).astype(int), 0, A.shape[0] - 1)
    G = A[V, U].astype(float)
    # 東の端は別の年・別の季節の写真で青白い。境目(列ごとの平均が急に変わる所)から先を、手前の平均に合わせる
    col = A[:, ::4].astype(float).mean(0)
    d = np.abs(np.convolve((col[:, 0] - col[:, 2]), np.r_[np.ones(20), -np.ones(20)] / 20, "same"))
    c0 = int(len(d) * 0.6) + int(d[int(len(d) * 0.6):-30].argmax())
    e = U > c0 * 4 + 2
    print("写真の境目 東へ %.0f m、差 %.1f" % ((c0 * 4 + X[0] * 256 - cx) / k, d[c0]))
    if d[c0] > 8:
        for ch in range(3):
            m0, s0, m1, s1 = G[~e][:, ch].mean(), G[~e][:, ch].std(), G[e][:, ch].mean(), G[e][:, ch].std()
            G[e, ch] = np.clip((G[e][:, ch] - m1) * (s0 / s1) + m0, 0, 255)
    L = G.mean(2)
    sd = np.sqrt(np.maximum(0, box(L * L, 2) - box(L, 2) ** 2))
    dark = (L < 92) & (G[..., 1] > G[..., 2] + 2) & (G[..., 1] > G[..., 0] - 14)
    D = box(dark.astype(float), 1)
    city = json.load(open(os.path.join(ROOT, "config", "city.json"), encoding="utf-8"))["buildings"]
    # 屋根の色: 建物の真ん中の 3×3 画素の中央の値を 10 色にまとめる
    C = []
    MB = np.zeros(L.shape, bool)
    for poly, h, use in city:
        P = np.array(poly).reshape(-1, 2)
        c = (P.min(0) + P.max(0)) / 2
        i, j = [int(np.clip((v + R) / PX, 1, len(g) - 2)) for v in c]
        C.append(np.median(G[i - 1:i + 2, j - 1:j + 2].reshape(-1, 3), 0))
        fill(MB, poly)
    C = np.array(C)
    rs = np.random.RandomState(3)
    K = C[rs.choice(len(C), 10, replace=False)]
    for _ in range(25):
        lab = ((C[:, None] - K[None]) ** 2).sum(2).argmin(1)
        K = np.array([C[lab == q].mean(0) if (lab == q).any() else K[q] for q in range(len(K))])
    # 林
    pts = []
    for x in np.arange(-R + 20, R - 20, STEP):
        for y in np.arange(-R + 20, R - 20, STEP):
            q = math.hypot(x, y)
            if q < 330 or q > R - 30 or rs.rand() > (1.0 if q < 1300 else 0.55):
                continue
            x2, y2 = x + rs.uniform(-3, 3), y + rs.uniform(-3, 3)
            i, j = int((x2 + R) / PX), int((y2 + R) / PX)
            if D[i, j] > 0.72 and sd[i, j] > 9.5 and not MB[i, j]:
                pts.append([round(x2), round(y2)])
    print("建物", len(city), "林の点", len(pts), "屋根の色", K.astype(int).tolist())
    json.dump(dict(source="国土地理院 全国最新写真 z16 の色から(tools/around.py)", trees=pts, roof=[int(v) for v in lab], colors=[[int(v) for v in c] for c in K]),
              open(os.path.join(ROOT, "config", "around.json"), "w"), separators=(",", ":"))
    # 地面: 建物・林の画素を、まわりの画素の平均で埋める
    bad = MB | (D > 0.5)
    H = G.copy()
    for kk in (2, 5, 12, 30):
        w = box((~bad).astype(float), kk)
        for ch in range(3):
            v = box(np.where(bad, 0, H[..., ch]), kk)
            H[..., ch] = np.where(bad & (w > 0.12), v / np.maximum(w, 1e-6), H[..., ch])
        bad = bad & (w <= 0.12)
    im = np.clip(H, 0, 255).astype(np.uint8)[:, ::-1]                       # 横 = −Y(右が東)、縦 = X(下が北)
    im = im[::-1]                                                           # 上が北
    h, w = im.shape[:2]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-", "-q:v", "4",
                    os.path.join(ROOT, "config", "ground_far.jpg")], input=im.tobytes())
    chk = G.copy()
    for x, y in pts:
        i, j = int((x + R) / PX), int((y + R) / PX)
        chk[i, j] = (255, 0, 0)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-",
                    os.path.join(ROOT, "refs", "map", "around_check.png")], input=chk.astype(np.uint8)[::-1, ::-1].tobytes())


if __name__ == "__main__":
    main()
