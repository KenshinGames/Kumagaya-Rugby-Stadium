"""席のブロックを、解いたカメラで真正面に直して並べる: blocks.py KEY スタンド upper|lower 出力 [1 席の画素]
1 段が 1 行。ブロックごとに切り出し、縦に並べて比べる。最後に中央値の画像も付ける。"""
import sys, math, subprocess
import numpy as np
sys.path.insert(0, "tools")
from px3d import Cam
import json
ROOT = "."
B = json.load(open("tools/cams/bundle.json"))

def load(key):
    c = B["cams"][key]
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", c["file"], "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(r, np.uint8).reshape(c["H"], c["W"], 3).astype(float)

# スタンド: (局所→世界, 前の段の d0, 奥行, 蹴上げ, 最初の z, 段数, ブロックの中心の u, 席数, 席幅)
W = lambda u, d: (u, 42.8 + d)
E = lambda u, d: (-u, -44.1 - d)
N = lambda u, d: (70.8 + d, -u)
S = lambda u, d: (-70.3 - d, u)
ST = {
 ("north", "upper"): (N, 11.15, 0.80, 0.402, 4.96, 12, [-28.8, -19.2, -9.6, 0, 9.6, 19.2, 28.8], 18, 0.48),
 ("north", "lower"): (N, 2.6, 0.75, 0.34, 1.2, 10, [-28.8, -19.2, -9.6, 0, 9.6, 19.2, 28.8], 18, 0.48),
 ("south", "upper"): (S, 11.65, 0.80, 0.402, 4.96, 12, [-28.8, -19.2, -9.6, 0, 9.6, 19.2, 28.8], 18, 0.48),
 ("east", "upper"): (E, 9.15, 0.80, 0.385, 5.09, 9, [-60.7, -51.1, -41.5, -31.9, -22.3, -12.7, 12.7, 22.3, 31.9, 41.5, 51.1, 60.7], 18, 0.48),
 ("east", "lower"): (E, 0.7, 0.80, 0.375, 1.36, 9, [-60.7, -51.1, -41.5, -31.9, -22.3, -12.7, 12.7, 22.3, 31.9, 41.5, 51.1, 60.7], 18, 0.48),
 ("west", "upper"): (W, 17.95, 0.855, 0.356, 6.98, 22, [-3.1667 + 6.3333 * k for k in range(-10, 12)], 12, 0.45),
 ("west", "lower"): (W, 1.35, 0.85, 0.30, 1.6, 17, [-3.1667 + 6.3333 * k for k in range(-10, 12)], 12, 0.45),
}

def sample(img, x, y):
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    h, w = img.shape[:2]
    ok = (x0 >= 0) & (y0 >= 0) & (x0 < w - 1) & (y0 < h - 1)
    x0c, y0c = np.clip(x0, 0, w - 2), np.clip(y0, 0, h - 2)
    fx, fy = (x - x0)[..., None], (y - y0)[..., None]
    v = (img[y0c, x0c] * (1 - fx) * (1 - fy) + img[y0c, x0c + 1] * fx * (1 - fy) + img[y0c + 1, x0c] * (1 - fx) * fy + img[y0c + 1, x0c + 1] * fx * fy)
    v[~ok] = 0
    return v

def rect(cam, img, spec, uc, ppm=14, du=0.0, dz=0.0, dset=-0.25, h=0.6):
    f, d0, tr, ri, z0, rows, _, n, p = spec
    w = int(n * ppm)
    H = int(rows * ppm)
    cc, rr = np.meshgrid((np.arange(w) + 0.5) / ppm - n / 2, rows - (np.arange(H) + 0.5) / ppm)   # rr: 下からの段(小数)
    u = uc + cc * p + du
    t = rr - 0.5
    d = d0 + (t + 1) * tr + dset
    z = z0 + t * ri + h + dz
    x, y = f(u, d)
    P = np.stack([x, y, z], -1).reshape(-1, 3)
    q = np.array([cam.proj(tuple(v)) for v in P[:1]])
    from px3d import project
    xy = project(cam.c, P, cam.W, cam.H).reshape(H, w, 2)
    return sample(img, xy[..., 0], xy[..., 1])

def save(a, out, scale=1):
    a = np.clip(a, 0, 255).astype(np.uint8)
    h, w = a.shape[:2]
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (w, h), "-i", "-",
                    "-vf", "scale=iw*%d:ih*%d:flags=neighbor" % (scale, scale), "-q:v", "2", out], input=a.tobytes())

if __name__ == "__main__":
    key, name, tier, out = sys.argv[1:5]
    ppm = int(sys.argv[5]) if len(sys.argv) > 5 else 14
    cam, img, sp = Cam(key), load(key), ST[(name, tier)]
    R = []
    for uc in sp[6]:
        a = rect(cam, img, sp, uc, ppm)
        ok = (a.sum(-1) > 0).mean()
        print("ブロック u %.1f 写る割合 %.2f 明るさ %.0f" % (uc, ok, a.mean()))
        if ok > 0.9:
            R.append(a)
    med = np.median(np.stack(R), 0)
    g = np.zeros((6, R[0].shape[1], 3)) + [255, 60, 60]
    rows = []
    for a in R + [med]:
        rows += [a, g]
    save(np.concatenate(rows, 0), out)
    print(out, len(R))
