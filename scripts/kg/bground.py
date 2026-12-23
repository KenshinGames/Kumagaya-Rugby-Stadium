"""東の練習グラウンド(B グラウンド)。メインスタンドの裏の道をはさんだ東側。

写真 B03(Commons、2018-12)を解いたカメラ(tools/cams/bundle.json)と、国土地理院の空中写真から測った。
- 芝: X −127.6…+31、Y −94…−182(空中写真、±1 m)。冬は枯れて黄土色
- 南の網の柵: X −128.4、高さ 0.87 m、柱の間隔 1.919 m、Y −137.84…−141.70 に 5 cm 低い門(写真、±0.2 m)。外に側溝のふた(X −128.9…−129.27)、れんがの道(X −129.5…−130.2)、落ち葉の芝生
- 西の手すり: Y −93.8、高さ 0.9 m・横 3 本、柱の間隔 2.1 m、X −117〜+25。後ろに青いベンチ 3 段と刈り込んだ生け垣(上端 Z +1.0)
- 北の土手: X 31 から上がり X 46〜49 が上(Z +1.0〜1.6)。上に低い生け垣とケヤキ 5 本(高さ 11.5〜12.5 m)、白い板と得点板
- ゴール: X +1.8 と −98.0、Y −139.7(写真と空中写真、±0.2 m)。緑の当て物の高さ 1.65 m
- 東の観客席・屋根・時計・建物、ラインの角、ゴールの高さ: 写真 B01・B02・B06(Commons、2018-12、Wakuna99、CC BY-SA 4.0)のカメラをゴールと柵で解いて読んだ(誤差 2〜6 画素、±0.2 m)
- 得点板の組み方: 写真 B07。チーム名は架空
推定: 東の観客席の裏の建物の奥行の細部、生け垣の厚さ、ベンチの奥行、写真に写らない所の木の高さ。
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

from . import materials as M, terrain
from .exterior_parts import _TUFTS
from .util import MB, coll, text_obj

X0, X1, Y0, Y1 = -128.6, 31.0, -182.0, -94.0       # 芝の範囲
FENCE_X, FENCE_H, FENCE_P = -128.44, 0.87, 1.919
RAIL_Y, RAIL_H = -93.8, 0.90
GOAL_X, GOAL_Y, GOAL_W = (-98.0, 1.8), -139.7, 5.6
GAPS = (-54.0, -45.5)                              # 西のベンチと生け垣の切れ目(空中写真)
KEYAKI_N = [(49.0, -95.4, 11.7), (49.0, -106.4, 12.4), (49.0, -116.0, 12.0), (49.0, -125.7, 13.0), (49.0, -135.1, 11.7),
            (49.0, -144.4, 12.3), (49.0, -153.7, 12.3), (49.0, -163.0, 12.3)]                    # 5 本目までは写真 B03、あとは空中写真の影
# 南の並木: 空中写真では X −132〜−137。写真 B03 で枝先だけが左上に写ることに合わせて X を決めた(±1 m)
KEYAKI_S = [(-137.0, -112.8, 9.0), (-139.4, -123.4, 13.8), (-143.5, -132.0, 9.5), (-139.5, -146.0, 11.5), (-137.5, -154.5, 9.0), (-136.5, -171.0, 9.0)]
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
    """芝の高さ: 中央が高いかまぼこ形。写真 B03 のゴールの根元が地形の値より 0.33 m 高いことから。両わきは写真 B06 の白線の角に合わせた。南の縁は写真の柵の根元(−1.42)に合わせて +0.13 m。"""
    t = max(0.0, 1.0 - ((y + 138.0) / 44.0) ** 4)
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


def _mesh_fence(mb, p, q, h, pitch=2.0, base=0.0, posts=None, twin=False):
    """網の柵: 上下の横棒と柱、間に半透明の網。posts は柱の割合(0..1)の一覧、twin は板ごとの柱が 2 本並ぶ形。"""
    g, net = M.get("bg_green"), M.get("bg_net")
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    n = max(1, round(L / pitch))
    ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
    pts = []
    for t in posts or [i / n for i in range(n + 1)]:
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        z = gz(x, y) + base
        pts.append((x, y, z))
        for e in ((-0.031, 0.031) if twin else (0.0,)):
            r = 0.024 if twin else 0.03
            cx, cy = x + ux * e, y + uy * e
            mb.box(cx - r, cx + r, cy - r, cy + r, z - 0.1, z + h + 0.02, g)
    for a, b in zip(pts, pts[1:]):
        for dz in (0.05, h):
            mb.cyl((a[0], a[1], a[2] + dz), (b[0], b[1], b[2] + dz), 0.021, g, n=6)
        mb.face(((a[0], a[1], a[2] + 0.06), (b[0], b[1], b[2] + 0.06), (b[0], b[1], b[2] + h - 0.01), (a[0], a[1], a[2] + h - 0.01)), net)


# 南の柵の出入口(写真 B_01): 5 cm 低い扉 2 枚と間の細い 1 枚。両端は太い柱
GATE = (-141.70, -140.16, -139.44, -137.84)


def _fences(c):
    mb = MB()
    xg = FENCE_X - 0.02
    y0, y1 = GATE[0], GATE[-1]
    _mesh_fence(mb, (FENCE_X - 0.011, y1), (FENCE_X - 0.0076 * 18 * FENCE_P, y1 + 18 * FENCE_P), FENCE_H, FENCE_P, twin=True)
    _mesh_fence(mb, (FENCE_X - 0.05, y0), (FENCE_X - 0.05, y0 - 22 * FENCE_P), FENCE_H, FENCE_P, twin=True)
    _mesh_fence(mb, (xg, y0), (xg, y1), FENCE_H, base=-0.06, posts=[(y - y0) / (y1 - y0) for y in GATE], twin=True)
    for y in (y0, y1):
        z = gz(xg, y)
        mb.box(xg - 0.045, xg + 0.045, y - 0.05, y + 0.05, z - 0.12, z + FENCE_H + 0.05, M.get("bg_green"))
        mb.box(xg - 0.09, xg + 0.09, y - 0.09, y + 0.09, z - 0.2, z - 0.045, M.get("gd_conc"))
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
    # 写真 B_06 はこの生け垣の北の端をすぐ上から撮っている。そこだけ、両面と上を細かい葉で埋める
    rng, near = random.Random(23), _TUFTS.setdefault("leaf_hedge_near", [])
    x = 2.0
    while x < 27.6:
        j = lambda: rng.uniform(-0.05, 0.05)
        z = terrain.gz(x, -90.8)
        while z < 0.92:
            near += [(x + j(), -90.24 + j() * 0.6, z + j()), (x + j(), -91.36 + j() * 0.6, z + j())]
            z += 0.15
        y = -91.3
        while y < -90.2:
            near.append((x + j(), y + j(), 0.84 + rng.uniform(-0.05, 0.05)))
            y += 0.14
        x += 0.14
    # 東の南寄りの低いベンチと、その後ろの高い生け垣(写真 B02・B06)
    x = -71.5
    while x > -124.0:
        z = terrain.gz(x, -183.9)
        mb.box(x - 4.1, x, -184.05, -183.75, z + 0.40, z + 0.45, M.get("bg_bench"))
        for d in (0.6, 3.5):
            mb.box(x - d - 0.06, x - d + 0.06, -184.0, -183.8, z, z + 0.40, M.get("bg_step"), bottom=False)
        x -= 4.4
    _hedge(mb, -126.0, -70.8, -186.6, -185.0, 0.10, pts, dense=0.34, seed=17)
    # 土手の上の低い生け垣と常緑の茂み
    _hedge_line(mb, [(27.5, -90.8, -1.5, 0.98), (34.0, -90.7, -1.2, 1.25), (43.0, -90.8, -0.2, 2.35), (48.3, -96.5, 0.6, 2.55), (48.3, -148.0, 1.0, 2.65)], pts)
    _TUFTS.setdefault("leaf_dark", []).extend(p for p in pts if not (p[0] > 2.0 and -91.5 < p[1] < -90.1))
    mb.build("bg_west", c)


def _board(c):
    """北の土手の得点板と、その前の長い白い板(写真 B07。位置は写真 B03 の X 43.5)。
    白い板は 15…1・空き・レフリー・空き・1…15 の 33 列で、列の幅 0.69 m(得点板の左の端との比)。得点板はゴールの線の真ん中に合う。"""
    mb = MB()
    w, dk, g, num, gl = M.get("bg_white"), M.get("text_dark"), M.get("bg_board_green"), M.get("bg_num_green"), M.get("gd_board_line")
    X = 43.5                                                           # 板の前の面。グラウンド(−X)を向く
    cw, n = 0.69, 33
    Y0 = -128.9                                                        # 左(西)の端
    z0, z1 = 1.06, 2.20
    mb.box(X, X + 0.06, Y0 - cw * n, Y0, z0, z1, w)
    for i in range(n + 1):
        y = Y0 - cw * i
        mb.box(X - 0.004, X, y - 0.012, y + 0.012, z0, z1, gl, bottom=False)
    for z in (z1 - 0.21, z1 - 0.34):
        mb.box(X - 0.004, X, Y0 - cw * n, Y0, z - 0.004, z + 0.004, gl, bottom=False)
    for i in range(0, n + 1, 3):
        y = Y0 - cw * i - 0.1
        zb = bank_z(X + 0.1, y)
        mb.box(X + 0.06, X + 0.16, y - 0.05, y + 0.05, zb - 0.2, z1 - 0.1, w)
        mb.bar((X + 0.14, y, z0 + 0.3), (X + 0.85, y, bank_z(X + 0.85, y)), 0.05, 0.08, w)
    N = Vector((-1.0, 0.0, 0.0))
    P = lambda s, z: Vector((X - 0.012, Y0 - s, z))
    lab = [str(15 - i) for i in range(15)] + ["", "レフリー", ""] + [str(i + 1) for i in range(15)]
    for i, s_ in enumerate(lab):
        if s_:
            text_obj("bgb_n%d" % i, s_, 0.12 if s_ == "レフリー" else 0.13, dk, c, P(cw * (i + 0.5), z1 - 0.105), N, jp=s_ == "レフリー", max_width=0.6)
    # 得点板
    A, W = 6.6, 8.5                                                    # 左の端(白い板の左の端から)と幅
    b0, b1 = 2.50, 4.34
    mb.box(X + 0.25, X + 0.37, Y0 - A - W, Y0 - A, b0, b1, g)
    for i in range(4):
        y = Y0 - A - 0.3 - (W - 0.6) * i / 3
        mb.box(X + 0.37, X + 0.49, y - 0.06, y + 0.06, bank_z(X + 0.4, y) - 0.2, b1, g)
    xf = X + 0.25
    S = lambda s0, s1, za, zb, m, d=0.004: mb.box(xf - d, xf, Y0 - A - s1, Y0 - A - s0, za, zb, m, bottom=False)
    z_ = [2.62, 3.23, 3.62, 4.28]                                      # 下のチーム・見出し・上のチームの 3 段
    cols = [0.08, 1.72, 3.22, 4.72, 6.42, 8.42]                        # TEAM・1ST・2ND・TOTAL・内訳
    for z in z_:
        S(cols[0], cols[-1], z - 0.016, z + 0.016, w)
    for x in cols:
        S(x - 0.016, x + 0.016, z_[0], z_[-1], w)
    t = lambda nm, s_, x, z, h, jp=False, m=None, mw=None: text_obj("bgs_" + nm, s_, h, m or w, c, Vector((xf - 0.02, Y0 - A - x, z)), N, jp=jp, max_width=mw)
    for x0, x1, s_ in zip(cols, cols[1:], ("TEAM", "1ST", "2ND", "TOTAL")):
        t(s_, s_, (x0 + x1) / 2, (z_[1] + z_[2]) / 2, 0.25, mw=(x1 - x0) * 0.86)
    sub = [cols[4] + 0.56 + 0.36 * i for i in range(5)]
    for k, s_ in enumerate(("T", "G", "PG", "DG")):
        t(s_, s_, (sub[k] + sub[k + 1]) / 2, (z_[1] + z_[2]) / 2, 0.19, mw=0.30)
    for r, (name, sc) in enumerate((("アラカワ", ("10", "7", "17")), ("サクラギ", ("8", "14", "22")))):
        za, zb = (z_[0], z_[1]) if r == 0 else (z_[2], z_[3])
        zm = (za + zb) / 2
        S(cols[0] + 0.22, cols[1] - 0.22, zm - 0.22, zm + 0.22, M.get("text_dark"))
        t("t%d" % r, name, (cols[0] + cols[1]) / 2, zm, 0.24, jp=True, mw=1.1)
        for x0, x1, v in zip(cols[1:4], cols[2:5], sc):
            for q in range(len(v)):
                xq = x1 - 0.12 - 0.52 * (len(v) - q) + 0.25
                S(xq - 0.24, xq + 0.24, za + 0.05, zb - 0.05, num, 0.012)
                t("v%d%.1f%d" % (r, x0, q), v[q], xq, zm, 0.40)
        S(sub[0], cols[-1], zm - 0.012, zm + 0.012, w)
        for x in sub[:4]:
            S(x - 0.012, x + 0.012, za, zb, w)
        t("a%d" % r, "前半", (cols[4] + sub[0]) / 2, (zm + zb) / 2, 0.17, jp=True, mw=0.46)
        t("b%d" % r, "後半", (cols[4] + sub[0]) / 2, (zm + za) / 2, 0.17, jp=True, mw=0.46)
    mb.build("bg_board", c)


def _east(c):
    """東の観客席: コンクリートの段 6 段と板のベンチ、屋根 2 つ、時計、裏の建物(写真 B02・B06)。"""
    mb = MB()
    con, blue, teal, dark = M.get("bg_stand"), M.get("bg_bench"), M.get("bg_bench_teal"), M.get("dark_steel")
    turq, bnet = M.get("bg_turquoise"), M.get("bg_backnet")
    n, tr, yf, top = 6, 0.87, -184.0, 1.50
    z0 = -1.42
    rise = (top - z0) / n

    def stand(x0, x1, mat):
        """x0 > x1。段は東へ上がる。"""
        for k in range(n):
            y = yf - tr * k
            zt = z0 + rise * (k + 1)
            mb.box(x1, x0, y - tr, y, z0 - 0.4, zt, con, bottom=False)
            mb.box(x1 + 0.03, x0 - 0.03, y - 0.30, y + 0.03, zt, zt + 0.05, mat)

    def aisle(x0, x1):
        for k in range(2 * n):
            y = yf - tr / 2 * k
            mb.box(x1, x0, y - tr * n + tr / 2 * k, y, z0 - 0.4, z0 + rise / 2 * (k + 1), con, bottom=False)
    for a, b, m in ((26.5, 5.6, blue), (4.6, -15.8, blue), (-17.0, -38.5, teal), (-56.4, -70.1, teal)):
        stand(a, b, m)
    aisle(5.6, 4.6); aisle(-15.8, -17.0)
    yb = yf - tr * n                                                   # −189.2
    for a, b in ((26.5, -38.5), (-56.4, -70.1)):                       # 後ろの通路と、暗い茶色の柵(上の端 Z 2.55)
        mb.box(b, a, yb - 1.1, yb, z0 - 0.4, top - 0.02, con, bottom=False)
        m = round((a - b) / 2.0)
        P = [(a + (b - a) * i / m, yb - 0.12) for i in range(m + 1)]
        for x, y in P:
            mb.box(x - 0.025, x + 0.025, y - 0.025, y + 0.025, top, 2.57, dark)
        mb.face(((a, yb - 0.12, top + 0.05), (b, yb - 0.12, top + 0.05), (b, yb - 0.12, 2.53), (a, yb - 0.12, 2.53)), bnet)
        for z in (top + 0.06, 2.54):
            mb.cyl((a, yb - 0.12, z), (b, yb - 0.12, z), 0.022, dark, n=6)
    # 両わきの階段: 屋根 2 の両側と、屋根 1 の南(写真で、暗い手すりのついた段)
    for x0, x1 in ((-38.5, -40.0), (-54.9, -56.4), (-70.1, -71.6)):
        aisle(x0, x1)
        x = x1 if x1 != -56.4 else x0
        for k in range(4):
            y = yf - (tr * n - 0.1) * k / 3
            z = z0 + (top - z0) * k / 3
            mb.cyl((x, y, z), (x, y, z + 1.0), 0.022, dark, n=6)
        for h in (0.5, 1.0):
            mb.cyl((x, yf, z0 + h), (x, yb + 0.1, top + h), 0.022, dark, n=6)
    # 屋根 2 つ
    for a, b in ((-26.5, -39.8), (-56.6, -70.1)):
        _shelter(mb, a, b, yb, top)
    # 青緑の手すり(高さ 0.92 m、柱 2.1 m おき)。時計の前は切れる
    for a, b in ((30.0, -39.0), (-56.0, -126.5)):
        m = round((a - b) / 2.1)
        P = [(a + (b - a) * i / m, -183.0) for i in range(m + 1)]
        P = [(x, y, gz(x, y)) for x, y in P]
        for x, y, z in P:
            mb.box(x - 0.05, x + 0.05, y - 0.035, y + 0.035, z - 0.1, z + 0.92, turq)
        for p, q in zip(P, P[1:]):
            for h in (0.10, 0.50, 0.90):
                mb.cyl((p[0], p[1], p[2] + h), (q[0], q[1], q[2] + h), 0.026, turq, n=6)
            mb.face(((p[0], p[1], p[2] + 0.1), (q[0], q[1], q[2] + 0.1), (q[0], q[1], q[2] + 0.9), (p[0], p[1], p[2] + 0.9)), M.get("bg_net"))
    # 2 つの観客席の間の舗装
    terrain.drape(mb, [(-40.0, -200.2), (-40.0, -183.2), (-54.9, -183.2), (-54.9, -200.2)][::-1], 0.03, M.get("bg_brick"))
    _drape(mb, -99.0, 0.5, -182.3, -177.2, 0.03, M.get("lawn"))       # ベンチの前の、冬も緑の芝の帯(空中写真)
    _clock(mb, c)
    _houses(mb)
    mb.build("bg_east", c)


def _shelter(mb, a, b, yb, top):
    """観客席の屋根: 前へ上がる片流れの波板、細い柱、後ろとわきのクリーム色の板(写真 B06)。"""
    post, pan, roof = M.get("bg_white"), M.get("bg_panel_cream"), M.get("gd_roof_brown")
    yf, zf, zr = yb + 4.7, 3.92, 3.62                                  # 前の縁と、前・後ろの高さ
    zz = lambda y: zr + (zf - zr) * (y - (yb - 0.5)) / (yf - yb + 0.5)
    e = 0.35
    c4 = [(a + e, yb - 0.5), (b - e, yb - 0.5), (b - e, yf), (a + e, yf)]
    top_ = M.get("bg_roof_green")
    mb.face([(x, y, zz(y) + 0.1) for x, y in c4[::-1]], top_)
    mb.face([(x, y, zz(y)) for x, y in c4], M.get("oval_soffit"))
    for p, q in zip(c4, c4[1:] + c4[:1]):
        mb.face(((*p, zz(p[1])), (*q, zz(q[1])), (*q, zz(q[1]) + 0.1), (*p, zz(p[1]) + 0.1)), roof)
    n = round((a - b + 2 * e) / 0.28)
    for i in range(n + 1):
        x = b - e + (a - b + 2 * e) * i / n
        mb.bar((x, yb - 0.5, zz(yb - 0.5) + 0.12), (x, yf, zz(yf) + 0.12), 0.10, 0.05, top_)
    ym = yb + 2.2                                                      # 前の柱
    for i in range(4):
        x = a - 0.15 + (b - a + 0.3) * i / 3
        mb.box(x - 0.06, x + 0.06, yb - 0.16, yb - 0.04, top - 0.1, zz(yb), post)
        if i in (0, 3):
            mb.box(x - 0.06, x + 0.06, ym - 0.06, ym + 0.06, 0.2, zz(ym), post)
        mb.bar((x, yb - 0.1, zz(yb) - 0.06), (x, yf - 0.1, zz(yf) - 0.06), 0.08, 0.12, post)
    for y in (yb - 0.1, ym, yf - 0.1):
        mb.bar((a, y, zz(y) - 0.06), (b, y, zz(y) - 0.06), 0.08, 0.1, post)
    for i in range(3):                                                 # 後ろの板 3 枚と桟
        x0, x1 = a - 0.25 + (b - a + 0.3) * i / 3, a - 0.05 + (b - a + 0.3) * (i + 1) / 3
        mb.box(x1, x0, yb - 0.10, yb - 0.07, top + 0.02, zr - 0.12, pan)
        for f in (0.33, 0.66):
            x = x0 + (x1 - x0) * f
            mb.box(x - 0.02, x + 0.02, yb - 0.07, yb - 0.04, top, zr - 0.1, M.get("gd_roof_brown"))
        mb.box(x1, x0, yb - 0.07, yb - 0.04, top + 0.95, top + 1.0, M.get("gd_roof_brown"))


def _clock(mb, c):
    """時計: 青い 2 本の柱(間隔 1.05 m)の間の白い文字盤。西を向く(写真 B06)。上の端 Z 4.5。"""
    b, w = M.get("bg_clock_blue"), M.get("bg_white")
    x, y = -49.5, -190.0
    z = terrain.gz(x, y)
    for s in (-0.525, 0.525):
        mb.box(x + s - 0.09, x + s + 0.09, y - 0.09, y + 0.09, z - 0.2, 4.5, b)
    mb.box(x - 0.44, x + 0.44, y - 0.12, y + 0.12, 3.05, 4.05, M.get("dark_steel"))
    mb.box(x - 0.41, x + 0.41, y + 0.12, y + 0.135, 3.08, 4.02, w)
    for zz in (1.9, 0.6):
        mb.box(x - 0.44, x + 0.44, y - 0.04, y + 0.04, zz, zz + 0.08, b)
    dk = M.get("text_dark")
    N = Vector((0.0, 1.0, 0.0))
    P = lambda r, a: Vector((x - r * math.sin(a), y + 0.15, 3.55 + r * math.cos(a)))
    for k in range(1, 13):
        text_obj("bgc_%d" % k, str(k), 0.085, dk, c, P(0.33, math.radians(30 * k)), N)
    for r, a, t in ((0.20, 335.0, 0.035), (0.29, 60.0, 0.025)):
        mb.bar(tuple(P(0.0, 0.0)), tuple(P(r, math.radians(a))), 0.012, t, dk)


def _houses(mb):
    """裏の平らな屋根の建物(PLATEAU [−62.9…−46.5, −207.9…−200.4])と、寄棟の屋根の休憩所([−74.2…−65.9, −211.1…−202.7])。"""
    cr, br, wh, dk = M.get("gd_cream"), M.get("gd_roof_brown"), M.get("bg_white"), M.get("wall_dark")
    X0, X1, Y0, Y1 = -62.9, -46.5, -207.9, -200.4
    z = min(terrain.gz(x, y) for x in (X0, X1) for y in (Y0, Y1))
    zt = 2.0
    mb.box(X0, X1, Y0, Y1, z - 0.3, zt, cr)
    mb.box(X0 - 0.5, X1 + 0.5, Y0 - 0.5, Y1 + 0.7, zt, zt + 0.24, br)
    f = Y1 + 0.02
    mb.box(-60.1, -49.2, Y1, Y1 + 0.03, z, z + 2.9, M.get("shutter_grey"))
    for a, b, m in ((-51.9, -49.5, dk), (-54.4, -52.1, dk), (-59.9, -54.7, wh)):
        mb.box(a, b, f, f + 0.03, z, z + (2.5 if m is dk else 2.8), m)
    mb.box(-61.75, -60.85, f - 0.02, f + 0.03, z + 1.3, z + 2.3, M.get("gd_window"))
    mb.box(-48.4, -47.5, f - 0.02, f + 0.03, z, z + 2.1, wh)
    # 休憩所
    x0, x1, y0, y1 = -74.2, -65.9, -211.1, -202.7
    z = terrain.gz(-70.0, -205.0)
    e, zr = 1.75, 2.95
    mb.box(x0 + 0.9, x1 - 0.9, y0 + 0.9, y1 - 0.9, z - 0.3, e, M.get("oval_wall"))
    mb.box(x0 + 2.2, x0 + 4.4, y1 - 0.9, y1 - 0.86, z, z + 2.2, dk)
    mb.box(x1 - 2.6, x1 - 1.2, y1 - 0.9, y1 - 0.86, z + 0.9, z + 1.9, wh)
    sh = M.get("bg_shingle")
    o = 0.35
    C = [(x0 - o, y0 - o), (x1 + o, y0 - o), (x1 + o, y1 + o), (x0 - o, y1 + o)]
    R = [((x0 + x1) / 2, (y0 + y1) / 2 - 0.3), ((x0 + x1) / 2, (y0 + y1) / 2 + 0.3)]
    F = lambda p, zz: (p[0], p[1], zz)
    mb.face((F(C[0], e), F(C[1], e), F(R[0], zr)), sh); mb.face((F(C[1], e), F(C[2], e), F(R[1], zr), F(R[0], zr)), sh)
    mb.face((F(C[2], e), F(C[3], e), F(R[1], zr)), sh); mb.face((F(C[3], e), F(C[0], e), F(R[0], zr), F(R[1], zr)), sh)
    for p, q in zip(C, C[1:] + C[:1]):
        mb.face((F(p, e - 0.14), F(q, e - 0.14), F(q, e), F(p, e)), M.get("dark_steel"))
    mb.face([F(p, e - 0.14) for p in C[::-1]], M.get("oval_soffit"))


def _lines(c):
    """ライン。写真 B02・B06 と空中写真の薄い線から: 西のタッチ Y −104.6、東 −174.6、デッドボール X 15.8 と −110。"""
    from . import grounds
    mb = MB()
    grounds.rugby_lines(mb, (GOAL_X[0] + GOAL_X[1]) / 2, GOAL_Y, 0.0, GOAL_X[1] - GOAL_X[0], 70.0, (14.5, 12.0), 0.034, gz, lw=0.10, mat="bg_line")
    mb.build("bg_lines", c)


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
            if x < -50:                                                  # 緑の当て物は南のゴールだけ(写真 B02。B06 の北のゴールにはない)
                mb.box(x - 0.1, x + 0.1, y - 0.1, y + 0.1, z, z + 1.65, g)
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
    put(-137.5, -130.2, -140.0, -112.0, 15000, 0.07)
    put(-140.4, -130.2, -172.0, -140.0, 9000, 0.07)
    put(-130.2, -129.5, -140.0, -110.0, 420, 0.035)
    put(-129.5, -129.3, -140.0, -108.0, 1500, 0.03)
    put(-128.88, -128.2, -140.0, -108.0, 4200, 0.03)
    put(-128.2, -118.0, -150.0, -100.0, 2600, 0.03)
    put(-118.0, -100.0, -150.0, -100.0, 1900, 0.03)
    # 柵の外の芝の葉(写真 B_01・B_02・B_03 の手前): 道のそばは密、木の下の土へ向かってまばら
    lawn = _TUFTS.setdefault("leaf_hedge_lawn", [])
    for _ in range(15000):
        x, y = -130.35 - abs(rs.normal(0, 2.3)), rs.uniform(-182.0, -122.0)
        w = 0.5 + 0.28 * math.sin(x * 2.1 + 1.6 * math.sin(y * 1.3)) + 0.28 * math.sin(y * 1.9 + 1.8 * math.sin(x * 1.1))       # 濃い所と薄い所
        if x > -139.5 and rs.uniform() < 0.25 + 0.75 * w:
            lawn.append((x, y, gz(x, y) - rs.uniform(0.05, 0.12)))
    V, F = [], []
    for (x, y, z) in out:
        a, L = rs.uniform(0, 6.283), rs.uniform(0.012, 0.028)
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
    _east(c)
    _board(c)
    _lines(c)
    _goals(c)
    _fallen(c)
    _trees(c)
