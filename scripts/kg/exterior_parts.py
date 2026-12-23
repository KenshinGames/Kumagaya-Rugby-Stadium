"""外側の共通の部品: 赤い葉の花壇、鉄の階段。

花壇は、低い土台の面の上に「葉の房」(1 房 約 70 枚の小さな葉)を点に並べて作る。房は 5 種類、色は 1 房ごとに少しずつ変わる。
"""
import math
import random

import bpy

from . import materials as M

_TUFTS = {}                                        # 葉の房を置く点 {マテリアルの名前: [(x, y, z)]}。plant_all() で並べる


def plant_poly(poly, gz, h, pitch=0.2, mat="leaf_red", smooth=0.0):
    """多角形(世界座標)の中に房を並べる。gz(x, y) が根元の高さ、h が茂みの高さ。"""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    rng = random.Random(int(abs(xs[0]) * 31 + abs(ys[0]) * 7))
    n = len(poly)

    def edge(x, y):                                  # 内なら縁までの距離、外なら負
        d, ins = 1e9, False
        for i in range(n):
            (x0, y0), (x1, y1) = poly[i], poly[(i + 1) % n]
            if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                ins = not ins
            L2 = (x1 - x0) ** 2 + (y1 - y0) ** 2
            t = max(0.0, min(1.0, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L2))
            d = min(d, math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0)))
        return d if ins else -d
    x = min(xs)
    while x < max(xs):
        y = min(ys)
        while y < max(ys):
            px, py = x + rng.uniform(-0.09, 0.09), y + rng.uniform(-0.09, 0.09)
            e = edge(px, py)
            if e > 0.06:
                k = math.sqrt(min(1.0, e / 0.35))
                hh = h(px, py) if callable(h) else h
                w = 0.5 + 0.25 * math.sin(px * 7.3 + 1.7 * math.sin(py * 4.1)) + 0.25 * math.sin(py * 8.1 + 1.9 * math.sin(px * 3.7))      # 株ごとのふくらみ(約 0.8 m おき)
                top = gz(px, py) + hh * (0.55 + 0.45 * k) * (1 + (rng.uniform(0.86, 1.04) * (0.80 + 0.24 * w) - 1) * (1 - smooth))
                nj = max(2, int((top - gz(px, py) + 0.05) / 0.17)) if e < 0.45 else 2   # 縁は舗装まで葉がある
                for j in range(nj):
                    _TUFTS.setdefault(mat, []).append((px, py, top - 0.16 - 0.17 * j))
            y += pitch
        x += pitch


NEAR = (-63.82, -90.98)                             # 写真 Facade_01 のカメラの場所


def plant_all(c):
    """集めた点に房を並べる。"""
    for mat, P in _TUFTS.items():
        _plant(c, mat, list(P))
    _TUFTS.clear()


def _plant(c, mat, P):
    leaf = M.get(mat)
    P = [p for p in P if (p[0] - NEAR[0]) ** 2 + (p[1] - NEAR[1]) ** 2 > 1.2 ** 2]                 # 写真 F1 は生け垣の上にカメラを出して撮っている。その手前だけ空ける
    rng = random.Random(11)
    rng.shuffle(P)
    nk = 5
    fine = 0.45 if mat.startswith("leaf_hedge") else 1.0             # 西の生け垣は葉が細かい(写真 06)
    for k in range(nk):
        V, F = [], []
        for _ in range(46 if fine == 1.0 else 110):                                    # 1 枚 = 折れた菱形(長さ 6〜10 cm。写真 K02 の寄り)
            th, up = rng.uniform(0, 2 * math.pi), rng.uniform(-0.25, 1.0)
            r = 0.17 * math.sqrt(rng.random())
            o = (r * math.cos(th), r * math.sin(th), 0.16 * rng.random())
            a = rng.uniform(0, 2 * math.pi)
            L, w = fine * rng.uniform(0.06, 0.10), fine * rng.uniform(0.016, 0.028)
            d = (math.cos(a) * math.cos(up), math.sin(a) * math.cos(up), math.sin(up))
            s = (-math.sin(a), math.cos(a), rng.uniform(-0.5, 0.5))
            q = lambda u, v, dz=0.0: (o[0] + d[0] * u + s[0] * v, o[1] + d[1] * u + s[1] * v, o[2] + d[2] * u + s[2] * v + dz)
            i = len(V)
            V += [q(0, 0), q(L * 0.45, w, 0.006), q(L, 0, -0.012), q(L * 0.45, -w, 0.006)]
            F += [(i, i + 1, i + 2), (i, i + 2, i + 3)]
        me = bpy.data.meshes.new("%s_tuft_%d" % (mat, k))
        me.from_pydata(V, [], F)
        me.materials.append(leaf)
        pm = bpy.data.meshes.new("%s_pts_%d" % (mat, k))
        pm.from_pydata(P[k::nk], [], [])
        ob = bpy.data.objects.new(pm.name, pm)
        c.objects.link(ob)
        ob.instance_type = "VERTS"
        ch = bpy.data.objects.new(me.name, me)
        c.objects.link(ch)
        ch.parent = ob
    print("[plants] %s の房 %d" % (mat, len(P)))


def flower_bed(mb, u0, u1, d0, d1, z0, z1, fl):
    """花壇(mb の局所座標の長方形): 土の色の低い土台の上に葉の房を並べる。z0 = 根元、z1 = 葉の上の高さ。"""
    h = z1 - z0
    mb.box(u0 + 0.25, u1 - 0.25, d0 + 0.2, d1 - 0.35, z0 - 0.02, z0 + h * 0.35, fl)
    x = mb.xf
    P = [(u0, d0), (u1, d0), (u1, d1), (u0, d1)]
    if x is not None:
        from mathutils import Vector
        P = [tuple((x @ Vector((p[0], p[1], 0.0)))[:2]) for p in P]
    plant_poly(P, lambda a, b: z0, h)


def stair_flight(mb, p0, p1, w, steel, rail=True):
    """鉄の階段 1 本: p0 (下) から p1 (上) へ、幅 w。側桁 2 本、踏み板、両側の手すり(縦の格子)。局所座標。"""
    dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
    L = math.hypot(dx, dy)
    tx, ty = dx / L, dy / L
    nx, ny = -ty, tx
    nst = max(2, round(dz / 0.18))
    for sgn in (-1, 1):
        o = (nx * sgn * w / 2, ny * sgn * w / 2)
        a = (p0[0] + o[0], p0[1] + o[1], p0[2] - 0.15)
        b = (p1[0] + o[0], p1[1] + o[1], p1[2] - 0.15)
        mb.bar(a, b, 0.08, 0.45, steel)
        if rail:
            mb.cyl((a[0], a[1], a[2] + 1.25), (b[0], b[1], b[2] + 1.25), 0.03, steel, n=5)
            nb = max(2, int(L / 0.12))
            for j in range(nb + 1):
                s = j / nb
                q = (a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s, a[2] + (b[2] - a[2]) * s)
                mb.box(q[0] - 0.01, q[0] + 0.01, q[1] - 0.01, q[1] + 0.01, q[2] + 0.2, q[2] + 1.25, steel, bottom=False)
    for k in range(nst):
        s = (k + 0.5) / nst
        cx, cy = p0[0] + dx * s, p0[1] + dy * s
        z = p0[2] + dz * (k + 1) / nst
        hl = L / nst / 2 + 0.02
        pts = [(cx + tx * a + nx * b, cy + ty * a + ny * b) for (a, b) in ((-hl, -w / 2), (hl, -w / 2), (hl, w / 2), (-hl, w / 2))]
        mb.face([(x, y, z) for (x, y) in pts], steel)
        mb.face([(x, y, z - 0.05) for (x, y) in pts[::-1]], steel)
