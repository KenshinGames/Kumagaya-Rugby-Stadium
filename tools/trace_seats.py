"""席の色を写真から 1 席ずつ写し取る(トレース)。

  blender -b build/kumagaya.blend -P tools/trace_seats.py -- [--raw out/trace/raw.npz]

解いたカメラ(tools/cams/*.json の solved)で、模型の席の背もたれの中心を写真に投影し、その画素の色を拾う。
手前の物(手すり・出入口の箱・ほかのスタンド)に隠れる席と、写真の上で小さすぎる席(背もたれの幅が 3 画素未満)は捨てる。
1 席を何枚かの写真が写していれば、いちばん大きく写る写真を使う。
拾った色は tools/seat_classify.py が 紺・青・水色・白 に分けて data/seat_colors.json に書く(build はそれを読む)。
"""
import json
import math
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
sys.path.insert(0, os.path.join(ROOT, "tools"))

import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

from fitcam import basis, project  # noqa: E402
from kg import layout, seats  # noqa: E402

# 使うカメラ(rms が数画素のもの)。k25 は 28 画素で席 2〜3 脚ぶんずれるので使わない
CAMS = ["ss1", "ss2", "se2", "p01"]


def seat_list():
    """[(stand, d, u, 世界の背もたれの点, 世界の前向き)]。stand と (d, u) が席の名前(seats.seat_points と同じ)。"""
    out = []
    for n in layout.names():
        xf = layout.xf(n)
        R = xf.to_3x3()
        fwd = (R @ Vector((0, -1, 0))).normalized()
        for (u, d, z, _c) in seats.seat_points(n, traced=False):
            out.append((n, d, u, xf @ Vector((u, d + 0.30, z + 0.63)), fwd))
    for (x, y, z, _c) in seats._upper_points(traced=False):
        out.append(("east_upper", y, x, Vector((x, y - 0.30, z + 0.63)), Vector((0, 1, 0))))
    return out


def load_photo(path):
    im = bpy.data.images.load(path)
    W, H = im.size
    a = np.empty(W * H * 4, np.float32)
    im.pixels.foreach_get(a)
    a = a.reshape(H, W, 4)[::-1, :, :3]          # 上から下へ
    bpy.data.images.remove(im)
    return a


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    raw = argv[argv.index("--raw") + 1] if "--raw" in argv else os.path.join(ROOT, "out", "trace", "raw.npz")
    os.makedirs(os.path.dirname(raw), exist_ok=True)
    S = seat_list()
    P = np.array([tuple(s[3]) for s in S])
    F = np.array([tuple(s[4]) for s in S])
    scene = bpy.context.scene
    dg = bpy.context.evaluated_depsgraph_get()
    rows = []          # (seat 番号, カメラ番号, r, g, b, 背もたれの幅の画素, 写真の x, y)
    for ci, cn in enumerate(CAMS):
        cfg = json.load(open(os.path.join(ROOT, "tools", "cams", cn + ".json")))
        s = cfg["solved"]
        p = [s["x"], s["y"], s["z"], math.radians(s["yaw"]), math.radians(s["pitch"]), math.radians(s["roll"]), s["lens"]]
        W, H = cfg["W"], cfg["H"]
        img = load_photo(os.path.join(ROOT, cfg["photo"]))
        assert img.shape[0] == H and img.shape[1] == W, (cn, img.shape)
        C = np.array(p[:3])
        f, _, _ = basis(p[3], p[4], p[5])
        uv = project(p, P, W, H)
        depth = (P - C) @ f
        size = W * p[6] / 36.0 * 0.40 / np.maximum(depth, 1e-3)
        dist = np.linalg.norm(P - C, axis=1)
        facing = np.einsum("ij,ij->i", C - P, F) > 0
        ok = (depth > 1) & facing & (size >= 3.0) & (uv[:, 0] >= 2) & (uv[:, 0] < W - 2) & (uv[:, 1] >= 2) & (uv[:, 1] < H - 2)
        cv = Vector(tuple(C))
        vis = []
        for i in np.nonzero(ok)[0]:
            dirv = (Vector(tuple(P[i])) - cv).normalized()
            o = cv + dirv * 2.0                  # p01 のカメラは記者席の箱の窓ぎわ(箱の面の内側)なので 2 m 先から
            hit, loc, *_ = scene.ray_cast(dg, o, dirv, distance=float(dist[i]))
            if hit and (loc - cv).length < dist[i] - 0.45:
                continue
            vis.append(i)
        vis = np.array(vis, int)
        # スタンドごとに点の全体を少しずらして、点が席(青)に最もよく乗る所を探す(通路・空・縁に落ちると彩度が下がる)。
        # 模型と写真のずれ(解いたカメラの誤差と、スタンドの寸法の誤差)を数画素ぶん吸収する
        mx_, mn_ = img.max(2), img.min(2)
        sat = (mx_ - mn_) / np.maximum(mx_, 1e-3)
        # 区画(スタンド × 6 段 × 横 30 m)ごとに探す。遠いスタンドでは模型の段の高さの少しの差が数画素になるので、区画ごとに合わせる
        rank = {}
        for sn in set(s_[0] for s_ in S):
            ds = sorted(set(s_[1] for s_ in S if s_[0] == sn))
            for k, dd in enumerate(ds):
                rank[(sn, dd)] = k
        names = np.array(["%s/%d/%d" % (S[i][0], rank[(S[i][0], S[i][1])] // 6, int(math.floor(S[i][2] / 30.0))) for i in vis])
        nvis = 0
        for sn in np.unique(names):
            I = vis[names == sn]
            if len(I) < 40:
                continue
            R = int(min(30, max(6, np.median(size[I]) * 3.0)))
            best = (-1, 0, 0)
            for dy in range(-R, R + 1):
                for dx in range(-R, R + 1):
                    x = np.clip(np.round(uv[I, 0] + dx).astype(int), 0, W - 1)
                    y = np.clip(np.round(uv[I, 1] + dy).astype(int), 0, H - 1)
                    sc_ = sat[y, x].mean()
                    if sc_ > best[0]:
                        best = (sc_, dx, dy)
            for i in I:
                x, y = uv[i, 0] + best[1], uv[i, 1] + best[2]
                r = max(1, int(size[i] * 0.22))
                xi, yi = int(round(x)), int(round(y))
                patch = img[max(0, yi - r):yi + r + 1, max(0, xi - r):xi + r + 1]
                rgb = np.median(patch.reshape(-1, 3), axis=0)
                rows.append((i, ci, rgb[0], rgb[1], rgb[2], size[i], x, y))
                nvis += 1
        print("[trace] %s: 写る席 %d / %d" % (cn, nvis, len(S)))
    keys = np.array(["%s|%.2f|%.2f" % (s[0], s[1], s[2]) for s in S])
    np.savez(raw, keys=keys, obs=np.array(rows, float), cams=np.array(CAMS), P=P)
    print("[trace] 書いた", raw, len(rows))


main()
