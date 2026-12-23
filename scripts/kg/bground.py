"""東の練習グラウンド(B グラウンド)。メインスタンドの裏の道をはさんだ東側。

写真 B03(Commons、2018-12)を解いたカメラ(tools/cams/bundle.json)と、国土地理院の空中写真から測った。
- 芝: X −127.6…+31、Y −94…−182(空中写真、±1 m)。冬は枯れて黄土色
- 南の網の柵: X −128.4、高さ 0.87 m、柱の間隔 1.886 m、Y −138.1 に太い柱(写真、±0.05 m)。外に側溝のふた(X −128.9…−129.27)、れんがの道(X −129.5…−130.2)、落ち葉の芝生
- 西の手すり: Y −93.8、高さ 0.9 m・横 3 本、柱の間隔 2.1 m、X −117〜+25。後ろに青いベンチ 3 段と刈り込んだ生け垣(上端 Z +1.0)
- 北の土手: X 31 から上がり X 46〜49 が上(Z +1.0〜1.6)。上に低い生け垣とケヤキ 5 本(高さ 11.5〜12.5 m)、白い板と得点板
- ゴール: X +2.1 と −98.1、Y −138.5(写真と空中写真、±0.3 m)。緑の当て物の高さ 1.65 m
推定: 東のベンチの形(空中写真の青い帯だけが根拠)、生け垣の厚さ、ベンチの奥行、写真に写らない所の木の高さ。
"""
import math
import random

import bpy
import numpy as np

from . import materials as M, terrain
from .util import MB, coll

X0, X1, Y0, Y1 = -128.6, 31.0, -182.0, -94.0       # 芝の範囲
FENCE_X, FENCE_H, FENCE_P = -128.44, 0.87, 1.919
RAIL_Y, RAIL_H = -93.8, 0.90
GOAL_X, GOAL_Y, GOAL_W = (-98.0, 1.8), -139.6, 5.6
GAPS = (-54.0, -45.5)                              # 西のベンチと生け垣の切れ目(空中写真)
KEYAKI_N = [(49.0, -95.4, 11.7), (49.0, -106.4, 12.4), (49.0, -116.0, 12.0), (49.0, -125.7, 13.0), (49.0, -135.1, 11.7),
            (49.0, -144.4, 12.3), (49.0, -153.7, 12.3), (49.0, -163.0, 12.3)]                    # 5 本目までは写真 B03、あとは空中写真の影
# 南の並木: 空中写真では X −132〜−137。写真 B03 で枝先だけが左上に写ることに合わせて X を決めた(±1 m)
KEYAKI_S = [(-137.0, -112.8, 9.0), (-139.4, -123.4, 13.8), (-143.5, -132.0, 9.5), (-139.5, -146.0, 9.0), (-137.5, -154.5, 9.0), (-136.5, -171.0, 9.0)]
SHRUBS = [(55.0, -89.3, 8.0, 0.95, "broad"), (54.0, -99.5, 8.6, 1.5, "conifer"), (56.0, -102.5, 9.8, 0.8, "keyaki"), (56.0, -109.2, 9.0, 0.8, "keyaki"),
          (55.0, -121.6, 11.2, 1.05, "meta"), (53.0, -129.1, 7.6, 0.7, "broad"), (53.0, -134.4, 8.4, 0.65, "broad"),
          (120.0, -62.6, 10.0, 1.25, "conifer"), (130.0, -55.3, 10.0, 0.8, "keyaki")]    # 土手の裏の常緑の木と赤茶の木(写真 B03 の向きと高さ)


def is_ground(a):
    """surroundings.json の運動場のうち、ここで作り直すもの。"""
    xs, ys = [p[0] for p in a["poly"]], [p[1] for p in a["poly"]]
    return a["kind"] == "pitch" and min(xs) < -120 and max(xs) < 40 and min(ys) > -190 and max(ys) < -85


def bank_z(x, y):
    """北の土手の高さ。"""
    t = max(0.0, min(1.0, (x - 31.6) / 14.4))
    top = 0.80 + 0.30 * max(0.0, min(1.0, (-y - 100) / 40.0))
    s = 1.0 - (1.0 - t) ** 1.25
    z = -1.52 + (top + 1.52) * s
    if x > 49.5:
        z = top - (x - 49.5) * 0.75
    return z


def gz(x, y):
    """芝の高さ: 中央が高いかまぼこ形。写真 B03 のゴールの根元が地形の値より 0.33 m 高いことから。南の縁は写真の柵の根元(−1.42)に合わせて +0.13 m。"""
    t = max(0.0, 1.0 - ((y + 138.0) / 44.0) ** 2)
    e = max(0.0, min(1.0, (x - X0) / 14.0)) * max(0.0, min(1.0, (X1 - x) / 14.0))
    s = max(0.0, min(1.0, (-118.0 - x) / 10.0))
    return terrain.gz(x, y) + 0.30 * t * e + 0.13 * s * min(1.0, max(0.0, (-97.0 - y) / 6.0))


def _drape(mb, x0, x1, y0, y1, dz, mat, step=2.0):
    nx, ny = max(1, round((x1 - x0) / step)), max(1, round((y1 - y0) / step))
    P = lambda i, j: (x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny)
    Q = lambda i, j: (*P(i, j), gz(*P(i, j)) + dz)
    for i in range(nx):
        for j in range(ny):
            mb.face((Q(i, j), Q(i + 1, j), Q(i + 1, j + 1), Q(i, j + 1)), mat)


def _ground(c):
    mb = MB()
    turf, lawn = M.get("bg_turf"), M.get("bg_lawn")
    _drape(mb, X0, X1, Y0, Y1, 0.014, turf)
    _drape(mb, -129.6, X0, Y0, -97.0, 0.01, M.get("bg_turf"), 1.0)
    _drape(mb, -140.5, -130.2, Y0, -101.0, 0.030, lawn, 1.0)
    # れんがの道と側溝のふた
    brick, slab = M.get("bg_brick"), M.get("bg_slab")
    _drape(mb, -130.2, -129.28, Y0, -99.0, 0.02, brick, 1.0)
    terrain.drape(mb, [(-130.2, -99.2), (-129.28, -99.2), (-118.6, -91.0), (-119.6, -90.4)], 0.024, brick)
    y = -181.0
    while y < -100.0:
        z = gz(-129.1, y + 0.25)
        d = 0.075 if -126.65 < y < -125.4 else 0.0                                    # 写真の、一段高い升のふた
        mb.box(-129.30, -128.88, y, y + 0.488, z - 0.1, z + 0.085 + d, slab, bottom=False)
        y += 0.5
    # 北の土手
    bank = M.get("bg_lawn_dry")
    xs = [31.6 + i * 1.28 for i in range(15)] + [51.0, 53.2]
    ys = [-91.4 - 1.6 * i for i in range(5)] + [-99.4 - 2.0 * i for i in range(44)]

    def P(x, y):
        e = min(1.0, max(0.0, min((-90.4 - y) / 8.0, (y + 186.0) / 6.0)))            # 両端は地面へすりつける
        g = terrain.gz(x, y)
        return (x, y, max(g + 0.02, g + (bank_z(x, y) - g) * e))
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            mb.face((P(xs[i], ys[j + 1]), P(xs[i + 1], ys[j + 1]), P(xs[i + 1], ys[j]), P(xs[i], ys[j])), bank)
    mb.build("bg_ground", c)


def _mesh_fence(mb, p, q, h, pitch=2.0, base=0.0):
    """網の柵: 上下の横棒と角の柱、間に半透明の網。"""
    g, net = M.get("bg_green"), M.get("bg_net")
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    n = max(1, round(L / pitch))
    pts = []
    for i in range(n + 1):
        x, y = p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n
        z = gz(x, y) + base
        pts.append((x, y, z))
        mb.box(x - 0.03, x + 0.03, y - 0.03, y + 0.03, z - 0.1, z + h + 0.02, g)
    for a, b in zip(pts, pts[1:]):
        for dz in (0.05, h):
            mb.cyl((a[0], a[1], a[2] + dz), (b[0], b[1], b[2] + dz), 0.021, g, n=6)
        mb.face(((a[0], a[1], a[2] + 0.06), (b[0], b[1], b[2] + 0.06), (b[0], b[1], b[2] + h - 0.01), (a[0], a[1], a[2] + h - 0.01)), net)


def _fences(c):
    mb = MB()
    _mesh_fence(mb, (FENCE_X, -138.10), (FENCE_X - 0.0076 * 19 * FENCE_P, -138.10 + 19 * FENCE_P), FENCE_H, FENCE_P)
    _mesh_fence(mb, (FENCE_X - 0.05, -138.22), (FENCE_X - 0.05, -138.22 - 23 * FENCE_P), FENCE_H, FENCE_P)
    z = gz(FENCE_X, -138.1)
    mb.box(FENCE_X - 0.05, FENCE_X + 0.05, -138.15, -138.05, z - 0.1, z + FENCE_H + 0.06, M.get("bg_green"))
    _mesh_fence(mb, (31.4, -181.5), (31.4, -97.0), 0.9)
    # 西の手すり
    t = M.get("bg_turquoise")
    n = round((25.0 + 117.1) / 2.1)
    pts = [(-117.1 + 2.1 * i, RAIL_Y) for i in range(n + 1)]
    pts = [(x, y, terrain.gz(x, y)) for x, y in pts]
    for x, y, z in pts:
        mb.box(x - 0.055, x + 0.055, y - 0.035, y + 0.035, z - 0.1, z + RAIL_H, t)
    for a, b in zip(pts, pts[1:]):
        if GAPS[0] + 1.5 < (a[0] + b[0]) / 2 < GAPS[1] - 1.5:
            continue
        for dz in (0.08, 0.48, RAIL_H - 0.02):
            mb.cyl((a[0], a[1], a[2] + dz), (b[0], b[1], b[2] + dz), 0.026, t, n=6)
    mb.build("bg_fences", c, auto_smooth_angle=40)


def _bench(mb, x0, x1, y, sgn, tiers, aisles):
    """段のベンチ。sgn=+1 は西側(奥へ行くほど Y が大きい)。青い板の座面と、コンクリートの段。"""
    blue, con, dark = M.get("bg_bench"), M.get("bg_step"), M.get("dark_steel")
    cuts = [x0] + [v for a in aisles if x0 < a < x1 for v in (a - 0.6, a + 0.6)] + [x1]
    for a, b in zip(cuts[0::2], cuts[1::2]):
        z = terrain.gz((a + b) / 2, y)
        for k in range(tiers):
            y0, y1 = y + sgn * 0.62 * k, y + sgn * 0.62 * (k + 1)
            zt = z + 0.36 * k
            if k:
                mb.box(a, b, y0, y1, z - 0.2, zt, con, bottom=False)
            ys = y0 + sgn * 0.30
            mb.box(a + 0.03, b - 0.03, ys, ys + sgn * 0.26, zt + 0.33, zt + 0.375, blue)
            x = a + 0.5
            while x < b:
                mb.box(x - 0.03, x + 0.03, ys + sgn * 0.05, ys + sgn * 0.2, zt, zt + 0.33, dark, bottom=False)
                x += 1.8
    for a in aisles:                                                                 # 段の通路
        if x0 < a < x1:
            z = terrain.gz(a, y)
            for k in range(1, 2 * tiers - 1):
                mb.box(a - 0.6, a + 0.6, y + sgn * 0.31 * (k + 1), y + sgn * 0.62 * tiers, z - 0.2, z + 0.18 * k, con, bottom=False)


def _hedge(mb, x0, x1, y0, y1, z1, pts, dense=0.24, seed=3):
    """刈り込んだ生け垣: 暗い芯の箱と、面に並べた葉の房。"""
    rng = random.Random(seed)
    core = M.get("bg_hedge_core")
    x = x0
    while x < x1:
        q = min(x1, x + 3.0)
        z = terrain.gz((x + q) / 2, y0)
        mb.box(x + 0.02 if x == x0 else x, q, y0 + 0.12, y1 - 0.12, z - 0.1, z1 - 0.13, core, bottom=False)
        x = q
    far = lambda x: 1.0 + max(0.0, (x + 90.0)) / 60.0                                # 遠い所は房をまばらに、大きくしない
    x = x0
    while x < x1:
        p = dense * min(2.0, far(x))
        g = terrain.gz(x, y0)
        z = g + 0.1
        while z < z1 - 0.1:
            pts.append((x + rng.uniform(-0.08, 0.08), y0 + rng.uniform(0.02, 0.12), z + rng.uniform(-0.08, 0.08)))
            z += p
        y = y0 + 0.1
        while y < y1:
            pts.append((x + rng.uniform(-0.08, 0.08), y + rng.uniform(-0.05, 0.05), z1 - 0.10 + rng.uniform(-0.05, 0.04)))
            y += p
        x += p


def _west(c):
    mb = MB()
    pts = []
    aisles = [-117.0 + 1.2, -94.0, -72.0, -30.0, -8.0, 12.0]
    for a, b in ((-117.0, GAPS[0]), (GAPS[1], 19.5)):
        _bench(mb, a, b, -93.35, 1, 3, aisles)
    for i, (a, b) in enumerate(((-118.0, GAPS[0] - 0.5), (GAPS[1] + 0.5, 27.5))):
        _hedge(mb, a, b, -91.35, -90.25, 0.98, pts, seed=5 + i)
    # 東のベンチ(空中写真の青い帯)
    _bench(mb, -24.0, 25.0, -183.2, -1, 6, [0.0])
    _bench(mb, -76.0, -70.0, -183.2, -1, 4, [])
    # 土手の上の低い生け垣と常緑の茂み
    _hedge_line(mb, [(27.5, -90.8, -1.5, 0.98), (34.0, -90.7, -1.2, 1.25), (43.0, -90.8, -0.2, 2.35), (48.3, -96.5, 0.6, 2.55), (48.3, -148.0, 1.0, 2.65)], pts)
    from .exterior_parts import _TUFTS
    _TUFTS.setdefault("leaf_dark", []).extend(pts)
    # 白い板と得点板(写真の右の端。X 43.5。空中写真の Y −134.5 と写真の −135.5 が合う)
    w, dk = M.get("bg_white"), M.get("dark_steel")
    z = bank_z(43.5, -135.0)
    mb.box(43.5, 43.6, -142.5, -128.9, 1.06, 2.20, w)
    for y in (-129.2, -132.4, -135.6, -139.0, -142.4):
        mb.box(43.6, 43.68, y - 0.04, y + 0.04, z - 0.2, 4.3 if y < -135 else 2.2, dk)
    for zz in (2.68, 3.22, 3.75, 4.28):
        mb.box(43.5, 43.6, -142.5, -135.5, zz - 0.02, zz + 0.02, w)
    for i in range(15):
        y = -135.5 - 0.5 * i
        mb.box(43.5, 43.6, y - 0.02, y + 0.02, 2.66, 4.30, w)
    mb.box(43.56, 43.6, -142.5, -135.5, 2.66, 4.30, dk)
    mb.build("bg_west", c)


def _hedge_line(mb, P, pts, w=1.1, dense=0.25, seed=9):
    """折れ線にそう生け垣。P: [(x, y, 根元の Z, 上の Z)]。空中写真の線(北の土手の上から、角を斜めに切って西の道ぞいへ)。"""
    rng = random.Random(seed)
    core = M.get("bg_hedge_core")
    for (x0, y0, a0, b0), (x1, y1, a1, b1) in zip(P, P[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        nx, ny = -uy, ux
        n = max(1, round(L / 2.5))
        for i in range(n):
            t = (i + 0.5) / n
            a, b = a0 + (a1 - a0) * t - 0.6, b0 + (b1 - b0) * t - 0.13
            p, q = L * i / n, L * (i + 1) / n
            mb.bar((x0 + ux * p, y0 + uy * p, (a + b) / 2), (x0 + ux * q, y0 + uy * q, (a + b) / 2), w - 0.24, b - a, core)
        s_ = 0.0
        while s_ < L:
            t = s_ / L
            a, b = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t
            for sg in (-1, 1):
                z = a
                while z < b - 0.08:
                    o = sg * (w / 2 - rng.uniform(0.0, 0.12))
                    e = rng.uniform(-0.1, 0.1)
                    pts.append((x0 + ux * (s_ + e) + nx * o, y0 + uy * (s_ + e) + ny * o, z + rng.uniform(-0.08, 0.08)))
                    z += dense
            o = -w / 2 + 0.1
            while o < w / 2:
                pts.append((x0 + ux * s_ + nx * o, y0 + uy * s_ + ny * o, b - 0.10 + rng.uniform(-0.06, 0.05)))
                o += dense
            s_ += dense


def _goals(c):
    mb = MB()
    w, g = M.get("bg_white"), M.get("bg_pad")
    for x in GOAL_X:
        for s in (-1, 1):
            y = GOAL_Y + s * GOAL_W / 2
            z = gz(x, y)
            mb.cyl((x, y, z - 0.2), (x, y, z + 3.0), 0.075, w, n=12)
            mb.cyl((x, y, z + 3.0), (x, y, z + 10.6), 0.06, w, n=10, r1=0.03, caps=True)
            mb.box(x - 0.12, x + 0.12, y - 0.12, y + 0.12, z, z + 1.65, g)
        mb.cyl((x, GOAL_Y - GOAL_W / 2, z + 3.0), (x, GOAL_Y + GOAL_W / 2, z + 3.0), 0.06, w, n=10)
    mb.build("bg_goals", c, auto_smooth_angle=40)


def _fallen(c):
    """落ち葉: 茶色の小さな葉を地面に散らす(冬だけ)。写真 B03 の手前で、芝生 1 m² に 20 枚ほど、芝の上は 1〜3 枚。"""
    rs = np.random.RandomState(12)
    out = []

    def put(x0, x1, y0, y1, n, dz):
        for _ in range(n):
            x, y = rs.uniform(x0, x1), rs.uniform(y0, y1)
            out.append((x, y, gz(x, y) + dz))
    put(-137.5, -130.2, -140.0, -112.0, 15000, 0.042)
    put(-130.2, -129.5, -140.0, -110.0, 420, 0.035)
    put(-129.5, -129.3, -140.0, -108.0, 1500, 0.03)
    put(-128.88, -128.2, -140.0, -108.0, 4200, 0.03)
    put(-128.2, -118.0, -150.0, -100.0, 2600, 0.03)
    put(-118.0, -100.0, -150.0, -100.0, 1900, 0.03)
    V, F = [], []
    for (x, y, z) in out:
        a, L = rs.uniform(0, 6.283), rs.uniform(0.014, 0.034)
        ux, uy = math.cos(a) * L, math.sin(a) * L
        t = rs.uniform(0.0, 0.022)
        n = len(V)
        V += [(x - ux, y - uy, z), (x + uy * 0.5, y - ux * 0.5, z + t), (x + ux, y + uy, z + 0.01), (x - uy * 0.5, y + ux * 0.5, z + t * 0.6)]
        F.append((n, n + 1, n + 2, n + 3))
    me = bpy.data.meshes.new("winter_fallen")
    me.from_pydata(V, [], F)
    me.materials.append(M.get("bg_fallen"))
    c.objects.link(bpy.data.objects.new("winter_fallen", me))


def _trees(c):
    from . import trees
    rnd = random.Random(4)
    for i, (x, y, h) in enumerate(KEYAKI_N + KEYAKI_S):
        z = bank_z(x, y) if x > 0 else terrain.gz(x, y)
        trees.keyaki_pair(c, "bg_%02d" % i, x, y, z - 0.05, h, rnd, w=1.05 if x > 0 else 1.0, far=x > 0)


def build():
    c = coll("bground")
    _ground(c)
    _fences(c)
    _west(c)
    _goals(c)
    _fallen(c)
    _trees(c)
