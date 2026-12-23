"""地面の起伏(国土地理院の標高 1 m 目から。config/terrain.json)。

gz(x, y) が地面の高さ。面を地面に沿わせるときは drape() を使う: 多角形を地面の格子の三角形ごとに切って載せるので、
地面と平行になり、めり込みやちらつきが出ない。
"""
import json
import math
import os

from mathutils.geometry import tessellate_polygon
from mathutils import Vector

from . import config

_T = {}


def _t():
    if not _T:
        with open(os.path.join(config.ROOT, "config", "terrain.json"), encoding="utf-8") as f:
            d = json.load(f)
        # 南の広場: 標高データはスタンドの床の張り出しをならして高く出るので、舗装の高さ(写真 K02: 階段の先で −1.14)まで下げる
        for i, row in enumerate(d["z"]):
            x = d["min"] + d["step"] * i
            if -117.0 < x < -83.0:
                for j in range(len(row)):
                    y = d["min"] + d["step"] * j
                    if -40.0 < y < 41.0:
                        row[j] = min(row[j], -114 - max(0.0, -106.0 - x) * 1.7 if x < -103.0 else -130)
            # 南の大階段の足もと: 段の数と高さ(写真 K03・正面の参考写真)から舗装は −1.22。壁の先の外は 6 m でもとの高さへ戻す
            if -109.0 < x < -88.0:
                for j in range(len(row)):
                    y = d["min"] + d["step"] * j
                    w = max(0.0, min(1.0, (x + 109.0) / 6.0)) * max(0.0, min(1.0, (y + 80.0) / 3.0))
                    w *= max(0.0, min(1.0, (-56.0 - y) / 5.0)) if x < -100.6 else float(y < -61.6)
                    row[j] += (min(row[j], -124 if x > -98.0 else -124 - (-98.0 - x) * 1.0) - row[j]) * w
        # バックスタンドの前の歩道と道: 石の柱 5 本の足もと(写真 06)と、道の線・生け垣の縁(空中写真)から、標高データより 5〜14 cm 低い
        W = ((72, 0.0), (75, 5.0), (79, 8.0), (84, 8.7), (88, 14.0), (94, 13.0), (100, 10.0), (106, 5.0), (110, 0.0))
        for i, row in enumerate(d["z"]):
            x = d["min"] + d["step"] * i
            w = max(0.0, min(1.0, (x + 76.0) / 12.0)) * max(0.0, min(1.0, (-28.0 - x) / 10.0))
            for j in range(len(row)):
                y = d["min"] + d["step"] * j
                if w > 0 and 72 < y < 110:
                    for (a, da), (b, db) in zip(W, W[1:]):
                        if y <= b:
                            row[j] -= w * (da + (db - da) * (y - a) / (b - a))
                            break
        _T.update(z=d["z"], a=d["min"], s=d["step"], o=d["outer_cm"] / 100.0, n=len(d["z"]))
    return _T


def node(i, j):
    T = _t()
    if 0 <= i < T["n"] and 0 <= j < T["n"]:
        return T["z"][i][j] / 100.0
    return T["o"]


def gz(x, y):
    """地面の高さ。格子の升を対角線(左下 → 右上)で 2 つに割った面の上。"""
    T = _t()
    fx, fy = (x - T["a"]) / T["s"], (y - T["a"]) / T["s"]
    i, j = math.floor(fx), math.floor(fy)
    u, v = fx - i, fy - j
    a, c = node(i, j), node(i + 1, j + 1)
    if u >= v:
        b = node(i + 1, j)
        return a + (b - a) * u + (c - b) * v
    b = node(i, j + 1)
    return a + (b - a) * v + (c - b) * u


def _clip(poly, a, b, c):
    """a x + b y <= c の側を残す。"""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        dp, dq = a * p[0] + b * p[1] - c, a * q[0] + b * q[1] - c
        if dp <= 0:
            out.append(p)
        if (dp < 0 < dq) or (dq < 0 < dp):
            t = dp / (dp - dq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


def drape(mb, poly, dz, mat):
    """平面の多角形を地面の dz 上に載せる。"""
    T = _t()
    s, lo, hi = T["s"], T["a"], T["a"] + T["s"] * (T["n"] - 1)
    P = [Vector((p[0], p[1], 0.0)) for p in poly]
    tris = tessellate_polygon([P])
    for t in tris:
        q = [(P[k].x, P[k].y) for k in t]
        A = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1])
        if abs(A) < 1e-6:
            continue
        if A < 0:
            q = q[::-1]
        x0, x1 = min(p[0] for p in q), max(p[0] for p in q)
        y0, y1 = min(p[1] for p in q), max(p[1] for p in q)
        if x0 < lo or x1 > hi or y0 < lo or y1 > hi:                      # 格子の外は平ら
            for (a, b, c) in ((-1, 0, -hi), (1, 0, lo)):
                r = _clip(q, a, b, c)
                if len(r) > 2:
                    mb.face([(p[0], p[1], T["o"] + dz) for p in r], mat)
            m = _clip(_clip(q, 1, 0, hi), -1, 0, -lo)
            for (a, b, c) in ((0, -1, -hi), (0, 1, lo)):
                r = _clip(m, a, b, c) if len(m) > 2 else []
                if len(r) > 2:
                    mb.face([(p[0], p[1], T["o"] + dz) for p in r], mat)
            q = _clip(_clip(m, 0, 1, hi), 0, -1, -lo) if len(m) > 2 else []
            if len(q) < 3:
                continue
            x0, x1, y0, y1 = max(x0, lo), min(x1, hi), max(y0, lo), min(y1, hi)
        for i in range(int((x0 - lo) // s), min(T["n"] - 1, int((x1 - lo) // s) + 1)):
            xa, xb = lo + s * i, lo + s * (i + 1)
            col = _clip(_clip(q, -1, 0, -xa), 1, 0, xb)
            if len(col) < 3:
                continue
            ya, yb = min(p[1] for p in col), max(p[1] for p in col)
            for j in range(int((ya - lo) // s), min(T["n"] - 1, int((yb - lo) // s) + 1)):
                yc, yd = lo + s * j, lo + s * (j + 1)
                cell = _clip(_clip(col, 0, -1, -yc), 0, 1, yd)
                if len(cell) < 3:
                    continue
                k = xa - yc                                               # 対角線 x − y = k
                z00, z10, z11, z01 = node(i, j), node(i + 1, j), node(i + 1, j + 1), node(i, j + 1)
                if abs(z00 + z11 - z10 - z01) < 1e-6:                     # 平らな升は 1 枚
                    mb.face([(p[0], p[1], z00 + (z10 - z00) * (p[0] - xa) / s + (z01 - z00) * (p[1] - yc) / s + dz) for p in cell], mat)
                    continue
                r = _clip(cell, -1, 1, -k)
                if len(r) > 2:
                    mb.face([(p[0], p[1], z00 + (z10 - z00) * (p[0] - xa) / s + (z11 - z10) * (p[1] - yc) / s + dz) for p in r], mat)
                r = _clip(cell, 1, -1, k)
                if len(r) > 2:
                    mb.face([(p[0], p[1], z00 + (z01 - z00) * (p[1] - yc) / s + (z11 - z01) * (p[0] - xa) / s + dz) for p in r], mat)


def ground(mb, mat):
    """地面そのもの(格子)と、その外の平らな面。"""
    T = _t()
    s, lo, n, o = T["s"], T["a"], T["n"], T["o"]
    hi = lo + s * (n - 1)
    for i in range(n - 1):
        for j in range(n - 1):
            x, y = lo + s * i, lo + s * j
            a, b, c, d = (x, y, node(i, j)), (x + s, y, node(i + 1, j)), (x + s, y + s, node(i + 1, j + 1)), (x, y + s, node(i, j + 1))
            mb.face((a, b, c), mat)
            mb.face((a, c, d), mat)
    F = 4000.0
    for (x0, x1, y0, y1) in ((-F, F, hi, F), (-F, F, -F, lo), (-F, lo, lo, hi), (hi, F, lo, hi)):
        mb.rect(x0, x1, y0, y1, o, mat)


def drop(ob, x, y):
    """物をその場所の地面の高さまで動かす。"""
    ob.location.z += gz(x, y)
    return ob
