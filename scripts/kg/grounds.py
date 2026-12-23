"""周りのグラウンド: D グラウンド(北西、ラグビー練習場)、C グラウンド(南東)、ソフトボール場、西グラウンド、北の舗装。

B グラウンドは bground.py、D グラウンドのまわりの宿泊棟・クラブハウスは ovalfort.py。
位置は国土地理院の空中写真(±0.5〜1 m)、高さは写真から:
- C: Commons「Kumagaya Rugby Ground C - Aug 8, 2026」(Nori Norisa、CC BY 4.0)。カメラを南スタンドの柱 4 本とメインの屋根の先で解いた(誤差 3 画素)
- ソフトボール場: Commons「KumagayaRugbyGround-B 02・06」(Wakuna99、CC BY-SA 4.0)の背景。カメラは B グラウンドのゴールと柵で解いた(誤差 2〜6 画素)
- D: 空中写真の線と影。ゴールの高さ 13.9 m は施設の公式写真(見るだけ)のクロスバー 3 m との比
推定: 網の柱の高さ(D 10 m、西 9 m)、C の南のゴール(写真に写るのは北の 1 組だけ)、C の照明 6 基のうち木に隠れた 1 基、西グラウンドの空中写真の外の範囲。
"""
import math
import random

import bpy
from mathutils import Vector

from . import materials as M, terrain
from .util import MB, coll, frame_xf, text_obj

# 森を取り除く範囲(OSM の林と空中写真の木は、D グラウンドができる前のもの)
D_AREA = [(91.0, 103.0), (199.0, 103.0), (199.0, 250.0), (191.0, 308.0), (178.0, 320.0), (130.0, 326.0), (103.0, 318.0), (94.0, 302.0), (98.0, 262.0), (91.0, 250.0)]
C_LAWN = [(-165.0, -13.5), (-165.5, -37.0), (-169.0, -50.0), (-179.0, -70.0), (-218.0, -125.0), (-235.0, -160.0), (-249.0, -188.5), (-254.0, -189.0), (-270.0, -180.0),
          (-298.0, -165.0), (-309.0, -154.0), (-311.5, -140.0), (-302.0, -123.0), (-286.0, -96.0), (-273.0, -70.0), (-261.0, -50.0), (-258.0, -33.0), (-250.0, -27.0),
          (-242.0, -17.0), (-220.0, -14.5), (-190.0, -13.5)]
W_LAWN = [(338.0, 340.0), (280.5, 245.5), (223.5, 279.0), (226.5, 302.0), (250.0, 340.0), (262.0, 362.0), (300.0, 372.0), (330.0, 362.0)]
S_RING = [(-104.7, -211.0), (-173.0, -211.3), (-177.0, -214.7), (-178.7, -223.0), (-176.0, -239.0), (-170.0, -254.0), (-161.0, -268.0), (-145.0, -280.0),
          (-127.0, -288.0), (-110.0, -291.0), (-99.8, -290.0), (-97.3, -286.0), (-97.3, -218.5)]
S_PARK = [(-84.5, -201.0), (-84.5, -304.0), (-121.0, -304.0), (-150.0, -284.0), (-172.0, -262.0), (-183.0, -225.0), (-180.0, -201.0)]      # 柵の中と土手
B_EAST = [(31.0, -182.0), (31.0, -194.0), (-38.0, -194.0), (-40.0, -201.0), (-64.0, -209.5), (-76.0, -212.0), (-76.0, -199.0), (-84.0, -202.0), (-150.0, -202.0), (-150.0, -182.0)]
KEEP_OUT = [D_AREA, C_LAWN, S_PARK, B_EAST, W_LAWN, [(110.0, -47.0), (162.0, -47.0), (162.0, 30.0), (110.0, 30.0)]]      # 木を立てない所
REPLACED = ("ab11fb89", "a918d34b", "15fe0b30", "b7807492", "9adc5224", "7cf6f9f5", "755097b1", "5289a23b", "06c33362", "1b0932a6")     # 手で作る建物(PLATEAU の箱は使わない)
SKIP_AREAS = (385185049, 385185052)
SKIP_ROADS = (126755299,)                           # C グラウンドを回る道(OSM の線は 3〜5 m ずれている)。_red_path で空中写真から引き直す
GONE = [(-188.1, -88.0, 8.0), (-262.0, -28.0, 9.0)]  # PLATEAU の箱のうち使わない所 (x, y, 半径): 北東のベンチの屋根(_dugout で作る)、2026 年の写真にない西の小屋


def gone(x, y):
    return any(math.hypot(x - a, y - b) < r for a, b, r in GONE)

CU, CN = (-0.4706, -0.8824), (-0.8824, 0.4706)      # C グラウンドの長辺の向き(南東へ)と、芝の内向き
CS = (-183.0, -76.5)                                # 北東の段のベンチの北の端


# ---------------------------------------------------------------- 共通の部品
def strip(mb, p, q, w, dz, mat, gzf=None):
    """p から q への幅 w の帯を地面に載せる。gzf があればその高さ(2 m ごと)、なければ地形にそう。"""
    dx, dy = q[0] - p[0], q[1] - p[1]
    L = math.hypot(dx, dy)
    if L < 1e-6:
        return
    nx, ny = -dy / L * w / 2, dx / L * w / 2
    if gzf is None:
        terrain.drape(mb, [(p[0] + nx, p[1] + ny), (p[0] - nx, p[1] - ny), (q[0] - nx, q[1] - ny), (q[0] + nx, q[1] + ny)], dz, mat)
        return
    n = max(1, math.ceil(L / 2.0))
    R = [(p[0] + dx * i / n, p[1] + dy * i / n) for i in range(n + 1)]
    for a, b in zip(R, R[1:]):
        F = lambda x, y: (x, y, gzf(x, y) + dz)
        mb.face((F(a[0] - nx, a[1] - ny), F(b[0] - nx, b[1] - ny), F(b[0] + nx, b[1] + ny), F(a[0] + nx, a[1] + ny)), mat)


def path(mb, P, w, dz, mat, edge=None):
    """折れ線の道。edge は片側の白線の材料。"""
    for p, q in zip(P, P[1:]):
        strip(mb, p, q, w, dz, mat)
        if edge:
            L = math.dist(p, q)
            o = (-(q[1] - p[1]) / L * (w / 2 - 0.08), (q[0] - p[0]) / L * (w / 2 - 0.08))
            strip(mb, (p[0] + o[0], p[1] + o[1]), (q[0] + o[0], q[1] + o[1]), 0.12, dz + 0.004, edge)
    for p in P[1:-1]:
        terrain.drape(mb, [(p[0] + w / 2 * math.cos(math.pi * i / 6), p[1] + w / 2 * math.sin(math.pi * i / 6)) for i in range(12)], dz - 0.002, mat)


def rugby_lines(mb, cx, cy, ang, L, W, ig, dz, gzf=None, lw=0.10, mat="line_white", marks=True):
    """ラグビーのライン。ang は長辺の向き(度)、ig はインゴールの奥行(正の側, 負の側)。"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    m = M.get(mat)
    P = lambda a, b: (cx + c * a - s * b, cy + s * a + c * b)
    seg = lambda a0, b0, a1, b1: strip(mb, P(a0, b0), P(a1, b1), lw, dz, m, gzf)
    h, w = L / 2, W / 2
    for sy in (-1, 1):
        seg(-h - ig[1], sy * w, h + ig[0], sy * w)
    for a in (-h - ig[1], -h, -h + 22.0, 0.0, h - 22.0, h, h + ig[0]):
        seg(a, -w, a, w)
    if not marks:
        return
    y5, y15, d = w - 5.0, w - 15.0, 2.5
    for sx in (-1, 1):
        for b in (-y5, -y15, -10.0, 0.0, 10.0, y15, y5):
            seg(sx * 10.0, b - d, sx * 10.0, b + d)
        for b in (-y5, -y15, -2.5 - d, 2.5 + d, y15, y5):
            seg(sx * (h - 5.0), b - d, sx * (h - 5.0), b + d)
        for sy in (-1, 1):
            for b in (y5, y15):
                seg(sx * (h - 5.0), sy * b, sx * (h - 10.0), sy * b)
    for sy in (-1, 1):
        for b in (y5, y15):
            for a in (0.0, -10.0, 10.0, -h + 22.0, h - 22.0):
                seg(a - d, sy * b, a + d, sy * b)


def goal(mb, x, y, ang, H, pad=None, pad_h=1.85, z=None, r=0.06, white="bg_white", gap=5.6, arm=0.0):
    """ゴール 1 組。ang は 2 本の柱を結ぶ向き(度)。"""
    c, s = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    w = M.get(white)
    z = terrain.gz(x, y) if z is None else z
    Q = [(x + c * o * gap / 2, y + s * o * gap / 2) for o in (-1, 1)]
    for px, py in Q:
        mb.cyl((px, py, z - 0.2), (px, py, z + 3.2), r * 1.25, w, n=12)
        mb.cyl((px, py, z + 3.2), (px, py, z + H), r, w, n=10, r1=r * 0.6, caps=True)
        if pad:
            b = 0.19
            P = [(px + c * i * b - s * j * b, py + s * i * b + c * j * b) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            mb.prism(P, z, z + pad_h, M.get(pad))
    mb.cyl((*Q[0], z + 3.0), (*Q[1], z + 3.0), r, w, n=10)


def net_fence(mb, pts, h, pitch, post, net, r=0.07, rails=(1.0,), base=0.0, gzf=None):
    """柱と網の柵。pts は折れ線。"""
    gzf = gzf or terrain.gz
    for p, q in zip(pts, pts[1:]):
        n = max(1, round(math.dist(p, q) / pitch))
        R = [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n + 1)]
        Z = [gzf(*a) + base for a in R]
        for (x, y), z in zip(R, Z):
            mb.cyl((x, y, z - 0.3), (x, y, z + h), r, post, n=6, caps=True)
        for a, b, za, zb in zip(R, R[1:], Z, Z[1:]):
            for f in rails:
                mb.cyl((*a, za + h * f), (*b, zb + h * f), min(r * 0.6, 0.03), post, n=5)
            mb.face(((*a, za + 0.05), (*b, zb + 0.05), (*b, zb + h), (*a, za + h)), net)


def floodlight(mb, x, y, H, aim, rows=2, cols=4, w=3.4, pole="dark_steel", lens=None, r=0.16):
    """照明の柱 1 本。aim は照らす先 (x, y)。"""
    z, pm, dk = terrain.gz(x, y), M.get(pole), M.get("lamp_body")
    lens = lens or M.emissive("ground_lens", (1.0, 0.96, 0.88, 1.0), 0.0, 60.0, base=(0.55, 0.56, 0.58, 1.0))
    mb.cyl((x, y, z - 0.3), (x, y, z + H), r, pm, n=10, r1=r * 0.55, caps=True)
    mb.box(x - 0.3, x + 0.3, y - 0.3, y + 0.3, z - 0.3, z + 0.12, M.get("concrete_light"))
    d = Vector((aim[0] - x, aim[1] - y, 0.0)).normalized()
    t = Vector((-d.y, d.x, 0.0))
    n = (d * 0.86 - Vector((0, 0, 0.51))).normalized()
    for k in range(rows):
        o = Vector((x, y, z + H - 0.25 - 0.95 * k))
        mb.bar(o - t * (w / 2), o + t * (w / 2), 0.09, 0.09, pm)
        for i in range(cols):
            p = o + t * (-w / 2 + w * (i + 0.5) / cols) + d * 0.18 + Vector((0, 0, 0.18))
            old, mb.xf = mb.xf, frame_xf(p, n)
            mb.box(-0.25, 0.25, -0.22, 0.22, -0.22, 0.0, dk)
            mb.face(((-0.22, -0.19, 0.006), (0.22, -0.19, 0.006), (0.22, 0.19, 0.006), (-0.22, 0.19, 0.006)), lens)
            mb.xf = old
    return z + H


def park_light(mb, x, y, H=4.6):
    """公園の灯: 黒い柱と丸い灯具(写真 B06 の笠の形)。"""
    z, d = terrain.gz(x, y), M.get("dark_steel")
    mb.cyl((x, y, z - 0.2), (x, y, z + H), 0.055, d, n=8)
    mb.cyl((x, y, z + H), (x, y, z + H + 0.28), 0.17, M.get("stone_ball"), n=10, r1=0.2)
    mb.cyl((x, y, z + H + 0.28), (x, y, z + H + 0.42), 0.36, d, n=12, r1=0.05, caps=True)


def slab_steps(mb, p, u, n, L, rows, tread, rise, z, mat, board=None, board_t=0.05):
    """段のベンチ: p から u の向きへ長さ L。段は n(後ろ)へ上がる。"""
    P = lambda a, b, zz: (p[0] + u[0] * a + n[0] * b, p[1] + u[1] * a + n[1] * b, zz)
    for k in range(rows):
        b0, b1, z1 = tread * k, tread * rows, z + rise * (k + 1)
        q = [P(0, b0, 0), P(L, b0, 0), P(L, b1, 0), P(0, b1, 0)]
        A = (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[2][0] - q[0][0]) * (q[1][1] - q[0][1])
        q = q if A > 0 else q[::-1]
        mb.prism(q, z - 0.4, z1, mat)
        if board:
            s = [P(0.04, b0 - 0.02, 0), P(L - 0.04, b0 - 0.02, 0), P(L - 0.04, b0 + 0.3, 0), P(0.04, b0 + 0.3, 0)]
            mb.prism(s if A > 0 else s[::-1], z1, z1 + board_t, board)


# ---------------------------------------------------------------- D グラウンド
def _d_ground(c):
    mb = MB()
    conc, lawn, turf = M.get("gd_conc"), M.get("lawn"), M.get("gd_turf_d")
    R = lambda x0, x1, y0, y1, dz, m: terrain.drape(mb, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], dz, m)
    terrain.drape(mb, D_AREA, 0.012, lawn)
    R(95.6, 195.0, 104.5, 250.8, 0.030, conc)
    R(99.5, 187.6, 111.6, 247.4, 0.040, lawn)
    R(105.75, 179.75, 116.25, 242.25, 0.046, M.get("bg_white"))       # 芝の縁の細い白いコンクリート(公式写真)
    R(106.0, 179.5, 116.5, 242.0, 0.052, turf)
    R(130.0, 155.5, 106.4, 111.6, 0.040, M.get("gd_deck"))
    R(91.2, 95.6, 104.0, 250.0, 0.026, M.get("asphalt"))              # 南の道
    # 宿泊棟のまわりの駐車場(空中写真)
    lot = [(100.0, 250.8), (187.0, 250.8), (188.5, 272.0), (188.0, 306.0), (178.0, 318.0), (150.0, 324.0), (128.0, 322.0), (112.0, 305.0), (97.0, 300.0), (108.0, 280.0), (100.0, 272.0)]
    terrain.drape(mb, lot, 0.020, M.get("asphalt"))
    w = M.get("line_white")
    ux, uy = 0.846, -0.533                                            # 斜めの車の列の向き
    for ox, oy in ((113.0, 316.0), (122.0, 325.5)):
        for i in range(13):
            p = (ox + ux * 2.5 * i, oy + uy * 2.5 * i)
            strip(mb, p, (p[0] - uy * 5.0, p[1] + ux * 5.0) if ox < 115 else (p[0] + uy * 5.0, p[1] - ux * 5.0), 0.12, 0.026, w)
    for i in range(9):                                                # 別棟の西の列
        strip(mb, (146.0 + 2.5 * i, 304.0), (146.0 + 2.5 * i, 309.0), 0.12, 0.026, w)
    rugby_lines(mb, 143.5, 179.5, 90.0, 100.0, 70.0, (10.0, 11.0), 0.058)
    mb.build("d_ground", c)

    mb = MB()
    for y in (229.5, 129.5):
        goal(mb, 143.8, y, 0.0, 13.9, pad="gd_pad_navy", z=terrain.gz(143.8, y) + 0.05)
    # 北と西の高い網(柱は空中写真の影の間隔 8.6 m)
    steel, net = M.get("gd_net_pole"), M.get("gd_net")
    net_fence(mb, [(187.8, 129.5), (187.8, 247.6)], 10.0, 8.6, steel, net, r=0.10, rails=(1.0, 0.5))
    net_fence(mb, [(187.8, 247.6), (176.0, 249.6)], 10.0, 6.0, steel, net, r=0.10, rails=(1.0,))
    # 低い白い柵: 南の道と練習場の間
    net_fence(mb, [(95.4, 112.0), (95.4, 175.5)], 1.0, 2.0, M.get("aluminium"), M.get("gd_rail"), r=0.03, rails=(1.0, 0.1))
    net_fence(mb, [(95.4, 185.0), (95.4, 247.5)], 1.0, 2.0, M.get("aluminium"), M.get("gd_rail"), r=0.03, rails=(1.0, 0.1))
    nc = coll("night_lights")
    from . import lights
    for i, (x, y) in enumerate(((104.0, 209.5), (101.5, 149.5), (186.6, 209.5), (186.6, 149.5))):
        aim = (143.5, 179.5 + (y - 179.5) * 0.7)
        zt = floodlight(mb, x, y, 16.5, aim, rows=2, cols=5, w=4.2, pole="gd_net_pole", r=0.19)
        loc = Vector((x, y, zt - 0.4))
        lights._area("d_light_%d" % i, nc, loc, Vector((aim[0], aim[1], 0.0)) - loc, 4.0, 1.4, 1.5e4, spread=125.0)
    mb.build("d_goals_nets", c, smooth=False)

    # 見張り台(PLATEAU [96.2…100.8, 176.3…184.3] 高さ 7.7 m。形は公式写真: 下は窓のない白い箱、上は柱と手すりだけの階、平らな屋根、外の階段)
    mb = MB()
    z = terrain.gz(98.5, 180.0)
    wall, al, rf = M.get("gd_white_wall"), M.get("aluminium"), M.get("gd_roof_grey")
    x0, x1, y0, y1 = 96.3, 100.7, 178.4, 184.2
    mb.box(x0, x1, y0, y1, z - 0.3, z + 3.6, wall)
    mb.box(x0 - 0.15, x1 + 0.15, y0 - 0.15, y1 + 0.15, z + 3.6, z + 3.82, M.get("concrete_light"))
    for x in (x0 + 0.12, x1 - 0.12):
        for y in (y0 + 0.12, (y0 + y1) / 2, y1 - 0.12):
            mb.box(x - 0.09, x + 0.09, y - 0.09, y + 0.09, z + 3.82, z + 6.9, wall)
    mb.box(x0 - 0.55, x1 + 0.55, y0 - 0.55, y1 + 0.55, z + 6.9, z + 7.05, wall)
    mb.box(x0 - 0.6, x1 + 0.6, y0 - 0.6, y1 + 0.6, z + 7.05, z + 7.45, rf)
    ring = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
    for p, q in zip(ring, ring[1:]):
        for f in (0.35, 0.7, 1.05):
            mb.cyl((*p, z + 3.82 + f), (*q, z + 3.82 + f), 0.025, al, n=6)
    mb.box(x1 + 0.005, x1 + 0.03, 180.4, 181.4, z, z + 2.05, M.get("door_grey"))
    for i in range(18):                                               # 階段は南の道の側へ
        yy = y0 - 0.15 - 0.10 * i
        mb.box(x0 + 0.4, x0 + 1.5, yy - 0.28, yy, z + 3.6 - 0.2 * (i + 1), z + 3.65 - 0.2 * (i + 1), al)
    for x in (x0 + 0.4, x0 + 1.5):
        mb.bar((x, y0 - 0.1, z + 3.7), (x, y0 - 2.0, z + 0.1), 0.06, 0.2, al)
        mb.bar((x, y0 - 0.1, z + 4.7), (x, y0 - 2.0, z + 1.1), 0.04, 0.04, al)
    mb.build("d_tower", c)

    # 北東の細長い物置(PLATEAU [185.3…192.4, 111.2…128.4] 高さ 3.4 m)
    mb = MB()
    z = terrain.gz(188.0, 120.0)
    mb.box(185.4, 192.2, 111.3, 128.2, z - 0.3, z + 3.1, M.get("club_metal"))
    mb.box(185.0, 192.6, 110.9, 128.6, z + 3.1, z + 3.35, rf)
    for i in range(4):
        y = 113.2 + 4.1 * i
        mb.box(185.36, 185.41, y, y + 3.0, z, z + 2.5, M.get("shutter_grey"))
    mb.build("d_storage", c)


# ---------------------------------------------------------------- C グラウンド
def _c_at(t, o=0.0):
    """北東の縁にそう座標: t = 南東へ、o = 芝の内へ。"""
    return (CS[0] + CU[0] * t + CN[0] * o, CS[1] + CU[1] * t + CN[1] * o)


def _c_ground(c):
    mb = MB()
    terrain.drape(mb, C_LAWN, 0.012, M.get("gd_turf_c"))
    con, st = M.get("gd_conc"), M.get("gd_step")
    # 段のベンチの前の、伸びた芝の帯
    a, b, d, e = _c_at(-2.5, 0.2), _c_at(95.0, 0.2), _c_at(95.0, 2.9), _c_at(-2.5, 2.9)
    terrain.drape(mb, [e, d, b, a], 0.017, M.get("lawn"))
    back = (-CN[0], -CN[1])
    for (t0, t1) in ((0.0, 7.9), (18.9, 31.2), (32.3, 48.2), (50.4, 60.1), (61.8, 77.1), (91.2, 102.0)):
        p = _c_at(t0)
        slab_steps(mb, p, CU, back, t1 - t0, 3, 0.75, 0.22, terrain.gz(*p) - 0.02, st)
        # 段の後ろの、白い鎖の柵
        n = max(1, round((t1 - t0) / 3.0))
        P = [_c_at(t0 + (t1 - t0) * i / n, -2.5) for i in range(n + 1)]
        _chain(mb, P, 0.95, terrain.gz(*p) + 0.6)
    # ベンチ(青い丸い屋根、白い柱 4 本、3 区画。写真)
    for t0 in (8.7, 78.2):
        _dugout(mb, t0, 10.0)
    # 南西の土手(標高データ: 走路 −1.8 m → 上 −1.2 m → 芝 −2.4 m)。乾いた草と、上に並ぶ平らなコンクリートの床 4 枚(空中写真の角と写真の角)
    terrain.drape(mb, [(-261.0, -30.0), (-273.0, -31.0), (-274.4, -38.0), (-277.2, -46.5), (-284.0, -60.0), (-293.0, -77.0), (-305.0, -101.0), (-316.5, -122.0), (-319.0, -133.0),
                       (-311.5, -140.0), (-302.0, -123.0), (-286.0, -96.0), (-273.0, -70.0), (-261.0, -50.0), (-258.0, -33.0)], 0.02, M.get("gd_bank"))
    for P in (((-271.0, -46.2), (-267.4, -48.4), (-263.4, -40.7), (-266.3, -38.0)), ((-272.8, -50.9), (-284.4, -71.0), (-280.9, -73.6), (-269.9, -52.2)),
              ((-288.0, -80.0), (-298.6, -99.5), (-295.8, -101.1), (-285.3, -82.0)), ((-300.2, -104.0), (-311.2, -120.5), (-307.8, -124.0), (-297.6, -104.8))):
        _slab(mb, P, con)
    # 白い鎖の柵(写真の手前): 細い鉄の棒を土手に差しただけの物で、7 m ほどの間隔
    _chain(mb, [(-265.3, -36.6), (-271.2, -40.7), (-273.3, -46.7), (-277.0, -53.5), (-280.4, -59.7), (-283.8, -66.0), (-287.0, -72.0), (-290.4, -78.2), (-293.8, -84.4), (-297.2, -90.6), (-300.6, -96.8), (-304.0, -103.0)],
           1.3, post="gd_rod", span=99.0, sag=0.42, r=0.013)
    # 庭石と、道の足もとの灯(写真)
    x, y = -269.5, -49.7
    z = terrain.gz(x, y)
    R = [(0.44, 0.0, 0.0), (0.33, 0.27, 0.0), (-0.05, 0.36, 0.0), (-0.40, 0.22, 0.0), (-0.46, -0.10, 0.0), (-0.18, -0.35, 0.0), (0.28, -0.30, 0.0)]
    tp = [(0.34, 0.02, 0.95), (0.24, 0.20, 1.00), (-0.03, 0.27, 1.03), (-0.30, 0.17, 0.97), (-0.35, -0.08, 0.90), (-0.12, -0.25, 0.94), (0.22, -0.22, 0.97)]
    st2 = M.get("gd_rock")
    for i in range(7):
        j = (i + 1) % 7
        a_, b_, c_, d_ = R[i], R[j], tp[j], tp[i]
        mb.face([(x + v[0], y + v[1], z - 0.1 + v[2]) for v in (a_, b_, c_, d_)], st2)
    mb.face([(x + v[0], y + v[1], z - 0.1 + v[2]) for v in tp], st2)
    for x, y in ((-275.6, -42.6), (-283.4, -56.0), (-291.0, -70.5), (-299.5, -86.5)):
        z = terrain.gz(x, y)
        mb.box(x - 0.09, x + 0.09, y - 0.09, y + 0.09, z - 0.1, z + 0.45, M.get("dark_steel"))
        mb.box(x - 0.09, x + 0.09, y - 0.09, y + 0.09, z + 1.22, z + 1.30, M.get("dark_steel"))
        for s in (-1, 1):
            mb.box(x - 0.09, x + 0.09, y + s * 0.075 - 0.015, y + s * 0.075 + 0.015, z + 0.45, z + 1.22, M.get("bg_white"))
        mb.cyl((x, y, z + 0.45), (x, y, z + 1.22), 0.04, M.get("aluminium"), n=8)
    # ゴール: 写真に写るのは北の 1 組(高さ 10 m、奥行は ±3 m)。南の 1 組は長さ 100 m として置いた推定
    g = (-208.6, -55.5)
    ang = math.degrees(math.atan2(CN[1], CN[0]))
    goal(mb, *g, ang, 10.0, r=0.05)
    goal(mb, g[0] + CU[0] * 100.0, g[1] + CU[1] * 100.0, ang, 10.0, r=0.05)
    # 照明 6 基(県の資料: 1000 W の水銀灯 8 台ずつ。高さ 14 m は写真)
    for p in ((-173.0, -62.0), (-205.0, -120.0), (-233.0, -172.0), (-240.0, -23.5), (-277.0, -78.0), (-308.5, -136.5)):
        k = (p[0] - CS[0]) * CU[0] + (p[1] - CS[1]) * CU[1]
        floodlight(mb, *p, 14.0, _c_at(min(80.0, max(20.0, k)), 42.0), rows=2, cols=4, w=3.5, r=0.15)
    x, y = -172.0, -65.5                                              # 照明の足もとの電気の箱
    z = terrain.gz(x, y)
    mb.box(x - 0.6, x + 0.6, y - 1.2, y + 1.2, z - 0.1, z + 1.75, M.get("gd_box_brown"))
    mb.box(x - 0.68, x + 0.68, y - 1.28, y + 1.28, z + 1.75, z + 1.85, M.get("gd_box_brown"))
    # 北の縁の公園のベンチ 3 脚と、車止めの灯
    wd, dk = M.get("gd_bench_wood"), M.get("dark_steel")
    for y in (-33.5, -38.0, -42.5):
        x = -162.6
        z = terrain.gz(x, y)
        for i in range(3):
            mb.box(x - 0.24 + 0.16 * i, x - 0.10 + 0.16 * i, y - 0.9, y + 0.9, z + 0.40, z + 0.44, wd)
        for i in range(2):
            mb.box(x + 0.26, x + 0.29, y - 0.9, y + 0.9, z + 0.55 + 0.16 * i, z + 0.67 + 0.16 * i, wd)
        for s in (-0.7, 0.7):
            mb.box(x - 0.24, x + 0.28, y + s - 0.03, y + s + 0.03, z, z + 0.40, dk, bottom=False)
            mb.box(x + 0.24, x + 0.28, y + s - 0.03, y + s + 0.03, z + 0.4, z + 0.86, dk, bottom=False)
    for x, y in ((-163.4, -46.5),):
        z = terrain.gz(x, y)
        mb.cyl((x, y, z), (x, y, z + 0.85), 0.075, M.get("bg_white"), n=10, caps=True)
        mb.cyl((x, y, z + 0.85), (x, y, z + 1.0), 0.095, M.get("aluminium"), n=10, caps=True)
    for p in ((-150.0, -47.0), (-157.0, -59.0), (-186.0, -104.0), (-197.0, -121.5), (-219.0, -157.0)):
        park_light(mb, *p)
    mb.build("c_ground", c)
    _red_path(c)
    # 植え込み: 道ぞいの赤茶の低い木(空中写真)と、北の生け垣(写真)
    from .exterior_parts import plant_poly
    for P in ([(-163.0, -70.0), (-177.0, -95.0), (-182.0, -90.0), (-180.0, -85.0), (-170.0, -76.0)], [(-194.0, -127.0), (-194.0, -130.0), (-205.0, -150.0), (-207.0, -148.0), (-201.0, -129.0)],
              [(-171.0, -106.0), (-170.5, -110.0), (-180.0, -129.0), (-187.0, -143.0), (-192.0, -143.0), (-185.0, -125.0), (-178.0, -113.0)]):
        plant_poly(P, terrain.gz, 0.55, 0.42, "leaf_hedge_green")
    plant_poly([(-154.5, -30.0), (-158.0, -30.5), (-164.2, -51.0), (-162.6, -55.0), (-157.5, -47.0)], terrain.gz, 0.65, 0.36, "leaf_hedge_green")
    plant_poly([(-149.0, 19.0), (-148.5, 5.0), (-148.2, -8.0), (-148.6, -16.5), (-152.0, -18.0), (-155.0, -13.0), (-155.0, -9.0), (-153.6, -2.0), (-152.3, 6.0), (-152.3, 15.0)], terrain.gz, 0.60, 0.42, "leaf_hedge_green")
    B = [(-148.9, -26.5), (-149.1, -36.0), (-150.6, -46.0), (-153.8, -54.0), (-159.0, -65.0), (-164.2, -75.0)]
    for p, q in zip(B, B[1:]):
        d = math.dist(p, q)
        nx, ny = -(q[1] - p[1]) / d * 1.1, (q[0] - p[0]) / d * 1.1
        plant_poly([(p[0] + nx, p[1] + ny), (q[0] + nx, q[1] + ny), (q[0] - nx, q[1] - ny), (p[0] - nx, p[1] - ny)], terrain.gz, 0.55, 0.42, "leaf_hedge_green")


def _slab(mb, P, mat):
    """平らなコンクリートの床。上の面は地面のいちばん高い所に合わせる。"""
    m = (sum(p[0] for p in P) / len(P), sum(p[1] for p in P) / len(P))
    E = [(p[0] + (q[0] - p[0]) * i / 8, p[1] + (q[1] - p[1]) * i / 8) for p, q in zip(P, list(P[1:]) + [P[0]]) for i in range(8)]
    zt = max(terrain.gz(m[0] + (e[0] - m[0]) * k, m[1] + (e[1] - m[1]) * k) for e in E for k in (0.0, 0.5, 1.0)) + 0.045
    A = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    mb.prism(list(P) if A > 0 else list(P)[::-1], zt - 1.3, zt, mat)


def _chain(mb, P, h, z=None, post="bg_white", span=3.0, sag=0.22, r=0.03):
    """白い柱と、たるんだ白い鎖。"""
    w, pm = M.get("bg_white"), M.get(post)
    Q = []
    for p, q in zip(P, P[1:]):
        n = max(1, round(math.dist(p, q) / span))
        Q += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
    Q.append(P[-1])
    Z = [terrain.gz(*p) if z is None else z for p in Q]
    for p, zz in zip(Q, Z):
        mb.cyl((*p, zz - 0.3), (*p, zz + h), r, pm, n=6, caps=True)
    for p, q, a, b in zip(Q, Q[1:], Z, Z[1:]):
        R = []
        for i in range(7):
            t = i / 6
            R.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t, a + (b - a) * t + h - 0.06 - sag * 4 * t * (1 - t)))
        for u, v in zip(R, R[1:]):
            mb.cyl(u, v, 0.016, w, n=4)


def _dugout(mb, t0, L):
    wh, blue = M.get("white_steel"), M.get("gd_dug_blue")
    z = terrain.gz(*_c_at(t0 + L / 2))
    P = lambda a, o, zz: (*_c_at(t0 + a, o), z + zz)
    D = 2.3                                                            # 奥行(空中写真の屋根 2.5 m)
    for i in range(4):
        a = L * i / 3
        mb.cyl(P(a, 0.0, -0.2), P(a, 0.0, 2.45), 0.05, wh, n=8)
        mb.cyl(P(a, -D, -0.2), P(a, -D, 2.45), 0.05, wh, n=8)
        mb.cyl(P(a, 0.1, 2.45), P(a, -D - 0.1, 2.45), 0.04, wh, n=8)
    for o in (0.05, -D):
        mb.cyl(P(0, o, 2.45), P(L, o, 2.45), 0.045, wh, n=8)
    k = 8
    for i in range(3):                                                 # 3 つの低いかまぼこ
        a0, a1 = L * i / 3 + 0.06, L * (i + 1) / 3 - 0.06
        arc = [(a0 + (a1 - a0) * j / k, 2.47 + 0.42 * math.sin(math.pi * j / k)) for j in range(k + 1)]
        for (u, zu), (v, zv) in zip(arc, arc[1:]):
            mb.face((P(u, 0.12, zu), P(v, 0.12, zv), P(v, -D - 0.12, zv), P(u, -D - 0.12, zu)), blue)
        for o in (0.12, -D - 0.12):
            for (u, zu), (v, zv) in zip(arc, arc[1:]):
                mb.cyl(P(u, o, zu), P(v, o, zv), 0.022, wh, n=5)
        am = (a0 + a1) / 2                                             # 背のない木のベンチ
        for o in (-D + 0.45, -D + 0.62):
            mb.bar(P(am - 1.0, o, 0.43), P(am + 1.0, o, 0.43), 0.15, 0.04, M.get("gd_bench_wood"))
        for s in (-0.8, 0.8):
            mb.bar(P(am + s, -D + 0.53, 0.0), P(am + s, -D + 0.53, 0.41), 0.3, 0.05, M.get("dark_steel"))
    # 後ろの黒い縦格子の柵
    n = int(L / 0.14)
    for i in range(n + 1):
        a = L * i / n
        mb.cyl(P(a, -D - 0.25, 0.1), P(a, -D - 0.25, 1.15), 0.009, M.get("dark_steel"), n=4)
    for zz in (0.12, 1.15):
        mb.cyl(P(0, -D - 0.25, zz), P(L, -D - 0.25, zz), 0.025, M.get("dark_steel"), n=6)


def _red_path(c):
    """C グラウンドを回る赤い走路と、道ぞいの赤い帯(空中写真)。幅 2.2 m、片側に白線。"""
    mb = MB()
    r, w = M.get("gd_path_red"), M.get("line_white")
    path(mb, [(-150.0, -52.0), (-152.5, -56.0), (-160.0, -69.0), (-168.5, -83.0), (-179.0, -100.0), (-188.0, -119.0), (-195.5, -133.0), (-203.0, -150.0), (-210.0, -162.0)], 2.2, 0.034, r, w)
    path(mb, [(-219.0, -174.5), (-229.0, -193.0), (-239.0, -211.0)], 2.2, 0.034, r)
    path(mb, [(-215.0, -162.5), (-218.0, -160.0), (-222.0, -160.0), (-227.0, -163.0), (-231.5, -170.0), (-236.0, -180.0), (-242.0, -193.0), (-245.0, -198.2), (-247.8, -199.6), (-251.0, -198.0),
              (-256.0, -195.0), (-268.0, -188.0), (-281.0, -180.0), (-300.0, -172.0), (-310.0, -165.0), (-317.0, -153.0), (-321.0, -139.0), (-318.0, -125.0), (-305.5, -100.0), (-290.0, -70.0),
              (-275.5, -43.0), (-273.5, -35.0), (-274.5, -26.0), (-280.0, -17.0), (-293.0, 0.0)], 2.2, 0.034, r, w)
    # 走路の外側に、同じ幅の濃い舗装がそう(空中写真)
    path(mb, [(-296.0, -1.5), (-283.0, -18.5), (-277.4, -26.8), (-276.3, -35.0), (-278.2, -44.2), (-292.7, -71.4), (-308.1, -101.4), (-320.7, -126.0), (-323.9, -139.5), (-319.7, -154.4), (-311.9, -167.2),
              (-301.4, -174.6), (-282.4, -182.6)], 3.2, 0.030, M.get("asphalt"))
    mb.build("red_path", c)


# ---------------------------------------------------------------- ソフトボール場
def _inset(P, d):
    """多角形を内へ d 縮める(角は 2 辺の交点)。"""
    A = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    s = 1.0 if A > 0 else -1.0
    out, n = [], len(P)
    for i in range(n):
        a, b, e = P[i - 1], P[i], P[(i + 1) % n]
        u, v = Vector((b[0] - a[0], b[1] - a[1])).normalized(), Vector((e[0] - b[0], e[1] - b[1])).normalized()
        n1, n2 = Vector((-u.y, u.x)) * s, Vector((-v.y, v.x)) * s
        m = (n1 + n2)
        m = m / max(0.35, m.dot(m) / 2)
        out.append((b[0] + m.x * d, b[1] + m.y * d))
    return out


def _softball(c):
    mb = MB()
    pick, gp = M.get("gd_picket"), M.get("gd_green_post")
    terrain.drape(mb, S_RING, 0.012, M.get("gd_track"))
    terrain.drape(mb, _inset(S_RING, 1.1), 0.018, M.get("gd_sb_grass"))
    px = lambda x, y: (-70.0 - y / 15.0, -190.0 - x / 15.0)            # 空中写真の切り抜きの画素から
    dirt = [px(*p) for p in ((318, 505), (420, 408), (800, 425), (806, 540), (838, 562), (866, 610), (884, 670), (890, 740), (880, 810), (858, 875), (822, 930), (770, 970), (700, 995), (620, 998),
                             (540, 985), (470, 960), (400, 915), (320, 925))]
    terrain.drape(mb, dirt, 0.024, M.get("gd_clay"))
    chalk = M.get("line_white")
    H = (-108.9, -221.0)
    strip(mb, H, (H[0], -289.0), 0.09, 0.030, chalk)
    strip(mb, H, (-177.0, H[1]), 0.09, 0.030, chalk)
    b = 18.29
    for x, y in ((H[0], H[1] - b), (H[0] - b, H[1] - b), (H[0] - b, H[1])):
        z = terrain.gz(x, y) + 0.03
        mb.box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, z, z + 0.07, M.get("bg_white"))
    q = 13.11 / math.sqrt(2)
    for x, y, r in ((H[0], H[1], 0.22), (H[0] - q, H[1] - q, 0.2)):
        z = terrain.gz(x, y) + 0.032
        mb.rect(x - r, x + r, y - r, y + r, z, M.get("bg_white"))
    # 打席の枠
    for sx, sy in ((1, -1), (-1, 1)):
        t, n = Vector((-1, -1)).normalized(), Vector((sx, sy)).normalized()
        o = Vector(H) + n * 1.0
        K = [o + t * e + n * f for e, f in ((-0.9, -0.45), (1.2, -0.45), (1.2, 0.45), (-0.9, 0.45), (-0.9, -0.45))]
        for p, r in zip(K, K[1:]):
            strip(mb, tuple(p), tuple(r), 0.07, 0.030, chalk)
    # 緑の床(ベンチの前後)と、青いベンチの段
    gf = M.get("gd_green_floor")
    for x0, x1, y0, y1 in ((-95.4, -88.4, -225.5, -217.5), (-96.4, -88.0, -256.5, -225.5), (-120.7, -103.6, -208.8, -202.5), (-142.5, -120.7, -210.0, -202.5)):
        terrain.drape(mb, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], 0.03, gf)
    conc, blue, dk = M.get("gd_step"), M.get("bg_bench"), M.get("dark_steel")
    for k in range(9):                                                 # 段は地面の傾きにそう
        x = -95.9 - 0.0 + 0.86 * k
        _plank(mb, (x, -234.8), (x, -240.9), blue, dk); _plank(mb, (x, -241.9), (x, -247.7), blue, dk); _plank(mb, (x, -248.7), (x, -254.6), blue, dk)
    for k in range(8):
        y = -209.4 + 0.86 * k
        _plank(mb, (-121.3, y), (-127.5, y), blue, dk); _plank(mb, (-128.5, y), (-134.7, y), blue, dk); _plank(mb, (-135.7, y), (-141.7, y), blue, dk)
    # 中の柵(グラウンドの縁)と外の柵。緑の縦格子
    net_fence(mb, S_RING[:-1] + [S_RING[-1]], 1.35, 2.0, gp, pick, r=0.035, rails=(1.0, 0.06))
    net_fence(mb, [(-142.0, -202.2), (-108.0, -202.2)], 1.5, 2.0, gp, pick, r=0.035, rails=(1.0, 0.06))
    net_fence(mb, [(-103.0, -202.2), (-92.0, -202.4), (-88.8, -204.0), (-87.5, -207.0), (-87.5, -256.7)], 1.5, 2.0, gp, pick, r=0.035, rails=(1.0, 0.06))
    net_fence(mb, [(-87.5, -260.7), (-86.3, -288.0), (-89.0, -297.0), (-97.0, -302.0), (-104.0, -302.8), (-121.0, -302.7)], 1.5, 2.0, gp, pick, r=0.035, rails=(1.0, 0.06))
    _backstop(mb)
    _press_box(mb)
    _sb_steps(mb)
    mb.build("softball", c)
    _sb_board(c)


def _plank(mb, p, q, mat, leg):
    """地面の傾きにそう 1 列の板のベンチ。"""
    z = max(terrain.gz(*p), terrain.gz(*q)) + 0.42
    along_y = abs(q[1] - p[1]) > abs(q[0] - p[0])
    x0, x1, y0, y1 = min(p[0], q[0]), max(p[0], q[0]), min(p[1], q[1]), max(p[1], q[1])
    w = 0.15
    mb.box(*((x0 - w, x1 + w, y0, y1) if along_y else (x0, x1, y0 - w, y1 + w)), z - 0.04, z, mat)
    n = 4
    for i in range(n):
        t = (i + 0.5) / n
        x, y = p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
        mb.box(x - 0.1, x + 0.1, y - 0.1, y + 0.1, z - 0.6, z - 0.04, M.get("gd_step"), bottom=False)


def _backstop(mb):
    """本塁の後ろの網: はしご形の柱と、グラウンドへかぶさる上の枠(写真 B02。上の先 Z 7.1、柱の上 Z 6.2)。"""
    st, net = M.get("gd_net_pole"), M.get("gd_net")
    P = [(-96.7, -218.0), (-104.7, -210.0)]
    line = [(P[0][0] + (P[1][0] - P[0][0]) * i / 7, P[0][1] + (P[1][1] - P[0][1]) * i / 7) for i in range(8)]
    ends = [((-96.7, -227.0), (-1.0, 0.0))] + [(p, (-0.7071, -0.7071)) for p in line] + [((-109.4, -210.4), (0.0, -1.0)), ((-114.1, -210.6), (0.0, -1.0))]
    prev = None
    for (x, y), d in ends:
        z0 = terrain.gz(x, y)
        zt, zp = 6.2, 7.1
        B = lambda o, z: (x + d[0] * o, y + d[1] * o, z)
        for o in (0.0, -0.55):                                        # 2 本の柱と横のさん
            mb.cyl(B(o, z0 - 0.2), B(o, zt if o == 0 else zt - 1.0), 0.06, st, n=6)
        z = z0 + 0.7
        while z < zt - 1.0:
            mb.cyl(B(0.0, z), B(-0.55, z), 0.035, st, n=5)
            z += 1.15
        mb.cyl(B(-0.55, zt - 1.0), B(0.0, zt), 0.05, st, n=6)
        mb.cyl(B(0.0, zt), B(2.1, zp), 0.055, st, n=6)
        cur = (B(0.0, z0 + 0.05), B(0.0, (z0 + zt) / 2), B(0.0, zt), B(2.1, zp))
        if prev:
            for a, b in zip(prev[1:], cur[1:]):
                mb.cyl(a, b, 0.04, st, n=5)
            mb.face((prev[0], cur[0], cur[2], prev[2]), net)
            mb.face((prev[2], cur[2], cur[3], prev[3]), net)
        prev = cur


def _press_box(mb):
    """本塁の後ろの小屋(写真 B02・B06): 白い壁、赤茶の片流れの波板の屋根(グラウンド側が高い)、窓 2 つ。45° 回っている。"""
    cx, cy = -94.4, -207.2
    u, v = Vector((-0.7071, 0.7071)), Vector((0.7071, 0.7071))         # u = 横(南西へ)、v = 奥(グラウンドの反対)
    z0 = min(terrain.gz(cx + a, cy + b) for a in (-3, 0, 3) for b in (-3, 0, 3))
    wall, roof, win = M.get("gd_cream"), M.get("gd_roof_brown"), M.get("gd_window")
    P = lambda a, b, z: (cx + u.x * a + v.x * b, cy + u.y * a + v.y * b, z)
    A, B = 3.0, 2.1
    zl, zh = 3.85, 4.42
    pts = [(-A, -B), (A, -B), (A, B), (-A, B)]
    top = lambda b: zh + (zl - zh) * (b + B) / (2 * B)
    for (a0, b0), (a1, b1) in zip(pts, pts[1:] + pts[:1]):
        mb.face((P(a0, b0, z0 - 0.2), P(a1, b1, z0 - 0.2), P(a1, b1, top(b1)), P(a0, b0, top(b0)))[::-1], wall)
    e = 0.35
    for dz in (0.0, 0.14):
        mb.face([P(a, b, top(b) + dz) for a, b in ((-A - e, -B - e), (A + e, -B - e), (A + e, B + e), (-A - e, B + e))][::(-1 if dz else 1)], roof)
    for (a0, b0), (a1, b1) in zip(((-A - e, -B - e), (A + e, -B - e), (A + e, B + e), (-A - e, B + e)), ((A + e, -B - e), (A + e, B + e), (-A - e, B + e), (-A - e, -B - e))):
        mb.face((P(a0, b0, top(b0)), P(a1, b1, top(b1)), P(a1, b1, top(b1) + 0.14), P(a0, b0, top(b0) + 0.14)), roof)
    n = 24
    for i in range(n + 1):                                             # 波板のうね
        a = -A - e + (2 * A + 2 * e) * i / n
        mb.bar(P(a, -B - e, top(-B - e) + 0.15), P(a, B + e, top(B + e) + 0.15), 0.09, 0.05, roof)

    def panel(a0, a1, b0, b1, za, zb, m):
        mb.face((P(a0, b0, za), P(a1, b1, za), P(a1, b1, zb), P(a0, b0, zb)), m)
    f = M.get("aluminium")
    for a in (-1.6, 1.6):                                              # 北を向く低い側の窓 2 つ
        panel(a - 0.86, a + 0.86, B + 0.012, B + 0.012, z0 + 1.35, z0 + 2.75, f)
        panel(a - 0.78, a + 0.78, B + 0.02, B + 0.02, z0 + 1.43, z0 + 2.67, win)
        panel(a - 0.03, a + 0.03, B + 0.03, B + 0.03, z0 + 1.43, z0 + 2.67, f)
    panel(-2.6, 2.6, -B - 0.012, -B - 0.012, z0 + 1.15, z0 + 2.7, win)  # グラウンドを見る横長の窓
    panel(A + 0.012, A + 0.012, -0.5, 0.5, z0 + 1.0, z0 + 2.9, f)
    panel(A + 0.02, A + 0.02, -0.42, 0.42, z0 + 1.9, z0 + 2.8, win)


def _sb_steps(mb):
    """B グラウンドの側から土手を上がる階段と、下の通用口のコンクリートの門(写真 B02)。"""
    con, al = M.get("concrete_light"), M.get("aluminium")
    x0, x1 = -107.8, -103.2
    zb, zt = terrain.gz(-105.5, -196.8), terrain.gz(-105.5, -202.5)
    n = max(4, round((zt - zb) / 0.17))
    for i in range(n):
        y = -197.2 - 0.36 * i
        mb.box(x0, x1, -202.4, y, zb - 0.3, zb + (zt - zb) * (i + 1) / n, con, bottom=False)
    for x in (x0 + 0.1, (x0 + x1) / 2, x1 - 0.1):
        a, b = (x, -197.0, zb), (x, -197.2 - 0.36 * n, zt)
        for q in (a, b):
            mb.cyl(q, (q[0], q[1], q[2] + 0.95), 0.03, al, n=6)
        for h in (0.5, 0.95):
            mb.cyl((*a[:2], a[2] + h), (*b[:2], b[2] + h), 0.026, al, n=6)
    # 門: 両わきの斜めの壁と、奥の暗い扉
    X0, X1 = -115.0, -110.6
    z0 = terrain.gz(-112.8, -196.5)
    mb.box(X0, X1, -201.6, -200.2, z0 - 0.3, z0 + 2.2, con)
    mb.box(X0 + 0.9, X1 - 0.9, -200.2, -200.15, z0, z0 + 1.75, M.get("wall_dark"))
    for x in (X0, X1):
        s = 0.14
        Q = [(-200.2, z0 + 2.2), (-196.6, z0 + 0.35), (-196.6, z0 - 0.3), (-200.2, z0 - 0.3)]
        mb.face([(x - s, y, z) for y, z in Q], con); mb.face([(x + s, y, z) for y, z in Q[::-1]], con)
        for (ya, za), (yb, zb_) in zip(Q, Q[1:] + Q[:1]):
            mb.face(((x - s, ya, za), (x + s, ya, za), (x + s, yb, zb_), (x - s, yb, zb_)), con)


def _sb_board(c):
    """外野の得点板(写真 B06): 濃い緑、上に TEAM 1〜10 R、右下に B・S・O と H・E。上の縁 Z 4.9。"""
    a, b = Vector((-154.9, -278.9, 0)), Vector((-166.2, -267.6, 0))
    mid = (a + b) / 2
    n = Vector((0.7071, 0.7071, 0))
    z0, z1 = terrain.gz(mid.x, mid.y), 4.9
    xf = frame_xf(Vector((mid.x, mid.y, 0)), n)
    mb = MB(xf)
    W = 16.4
    g, w = M.get("gd_board"), M.get("text_white")
    mb.box(-W / 2, W / 2, z0 - 0.3, z1, -0.5, 0.0, g)
    mb.box(-W / 2 - 0.1, W / 2 + 0.1, z1, z1 + 0.1, -0.6, 0.12, g)
    ln = M.get("gd_board_line")
    for y in (4.05, 2.95, 1.85):
        mb.box(-W / 2 + 0.3, W * 0.36, y - 0.02, y + 0.02, 0.0, 0.012, ln, bottom=False)
    xs = [-W / 2 + 0.3, -W / 2 + 2.2] + [-W / 2 + 2.2 + 0.98 * (i + 1) for i in range(10)] + [W * 0.36]
    for x in xs:
        mb.box(x - 0.02, x + 0.02, 1.85, 4.75, 0.0, 0.012, ln, bottom=False)
    mb.build("sb_board", c)
    t = lambda s, x, y, h: text_obj("sb_" + s, s, h, w, c, xf @ Vector((x, y, 0.02)), n)
    t("TEAM", -W / 2 + 1.25, 4.4, 0.42)
    for i in range(10):
        t(str(i + 1), -W / 2 + 2.2 + 0.98 * (i + 0.5), 4.4, 0.42)
    t("R", (xs[-2] + xs[-1]) / 2, 4.4, 0.42)
    for i, s in enumerate("BSO"):
        t(s, W * 0.40, 3.5 - 0.62 * i, 0.4)
    t("H", W * 0.47, 3.9, 0.36); t("E", W * 0.47, 3.2, 0.36)


# ---------------------------------------------------------------- 西グラウンド・北の舗装
def _west_ground(c):
    mb = MB()
    lawn = M.get("lawn")
    terrain.drape(mb, W_LAWN, 0.012, M.get("gd_turf_w"))
    terrain.drape(mb, [(260.0, 220.0), (255.0, 208.0), (221.0, 219.0), (226.0, 240.0)][::-1], 0.016, M.get("gravel"))
    path(mb, [(282.0, 242.0), (268.0, 214.0), (255.0, 203.0), (238.0, 205.0), (217.0, 214.0), (216.0, 232.0), (221.0, 274.0)], 2.0, 0.018, M.get("gd_path_grey"))
    u = Vector((280.5 - 223.5, 245.5 - 279.0)).normalized()            # 南の短い辺の向き
    goal(mb, 272.5, 296.7, math.degrees(math.atan2(u.y, u.x)), 10.5, r=0.055)
    gp, net, hd = M.get("gd_green_post"), M.get("gd_net"), M.get("bg_hedge_core")
    net_fence(mb, [(281.5, 244.0), (223.0, 278.3)], 9.0, 7.5, gp, net, r=0.09, rails=(1.0, 0.5))
    net_fence(mb, [(223.0, 278.3), (226.0, 302.5), (249.5, 340.0)], 9.0, 7.5, gp, net, r=0.09, rails=(1.0, 0.5))
    x, y = 251.5, 201.2
    z = terrain.gz(x, y)
    mb.box(x - 1.3, x + 1.3, y - 2.0, y + 2.0, z - 0.2, z + 2.3, M.get("gd_white_wall"))
    mb.box(x - 1.45, x + 1.45, y - 2.15, y + 2.15, z + 2.3, z + 2.42, M.get("gd_roof_grey"))
    mb.box(x + 1.3, x + 1.33, y - 0.8, y + 0.8, z, z + 1.95, M.get("shutter_grey"))
    mb.build("west_ground", c)


def _north_lot(c):
    """北スタンドの外の黒い舗装(空中写真 X 112…160、Y −45…28)。"""
    mb = MB()
    terrain.drape(mb, [(112.0, -45.0), (155.0, -45.0), (160.0, -38.0), (160.0, 20.0), (156.0, 28.0), (112.0, 28.0)], 0.0098, M.get("asphalt"))
    mb.build("north_lot", c)


def _myrtles(c):
    """C グラウンドのまわりの木。写真(2026-08-08)の向きと高さ、空中写真の根もとの位置から:
    南西の土手のサルスベリ(根もとから何本にも分かれて開く、高さ 8〜10 m)と丸い常緑樹、南の広場の縁の木。"""
    from . import trees
    trees._materials()
    s = M.srgb
    if "myrtle_leaf" not in M._cache:
        M._cache["myrtle_leaf"] = trees._foliage("myrtle_leaf", [(0.0, s(50, 66, 32)), (0.5, s(84, 102, 48)), (0.85, s(118, 128, 66)), (1.0, s(150, 128, 84))], s(120, 140, 56))
        M._cache["myrtle_flower"] = trees._foliage("myrtle_flower", [(0.0, s(196, 74, 112)), (0.6, s(224, 104, 138)), (1.0, s(240, 150, 172))], s(230, 120, 150))
        M._cache["foliage_c"] = trees._foliage("foliage_c", [(0.0, s(40, 56, 26)), (0.35, s(58, 80, 36)), (0.75, s(84, 106, 48)), (1.0, s(132, 146, 84))], s(100, 124, 44))
        M._cache["myrtle_bark"] = M._principled("myrtle_bark", s(120, 98, 82), rough=0.85)
    lf, fl, bk = (M._cache["myrtle_" + k] for k in ("leaf", "flower", "bark"))
    S = [trees._bare(k, bk, 0.005, 3, bloom=(lf, fl)) for k in (71, 72)]
    W = [trees._bare(k, bk, 0.005, 5, leaves=0) for k in (71, 72)]
    rnd = random.Random(8)
    for i, (x, y, h, w) in enumerate(((-265.0, -35.0, 8.3, 0.9), (-270.8, -51.0, 10.2, 1.05), (-282.3, -74.8, 10.5, 1.2), (-295.0, -102.6, 10.0, 1.1), (-298.8, -118.0, 6.0, 1.0),
                                      (-146.0, -12.0, 5.2, 1.2), (-145.5, 21.5, 5.0, 1.0))):
        a = (0.0, 2.2, 4.0, 1.1, 5.2, 0.6, 3.3)[i]
        for nm, me in (("summer_", S[i % 2]), ("winter_", W[i % 2])):
            ob = bpy.data.objects.new("%smyrtle_%d" % (nm, i), me)
            k = h / trees.H0
            ob.scale = (k * w, k * w, k)
            ob.rotation_euler = (0, 0, a)
            ob.location = (x, y, terrain.gz(x, y) - 0.05)
            ob.hide_render = nm == "winter_"
            c.objects.link(ob)
    me = trees._camphor(9, M._cache["foliage_c"], M._cache["bark"])                     # 左の丸い常緑樹(葉の下の端は地面から 1.8 m)
    ob = bpy.data.objects.new("c_evergreen", me)
    ob.scale = (0.9, 0.9, 1.08); ob.location = (-270.9, -34.4, terrain.gz(-270.9, -34.4) - 0.9)
    c.objects.link(ob)
    # 広場の縁の植え込みの木: 円柱の形に刈った常緑樹と、低い木 3 本
    for i, (x, y, h, w) in enumerate(((-149.5, -31.4, 12.1, 0.62), (-151.0, -37.4, 5.9, 1.05), (-151.5, -44.3, 7.4, 1.15), (-152.0, -52.1, 7.4, 1.2), (-153.5, -58.9, 12.0, 0.5), (-162.0, -70.7, 13.0, 0.72),
                                      (-205.0, -103.0, 11.9, 0.8))):
        ob = bpy.data.objects.new("c_tree_%d" % i, trees._proto("broad", 210 + i % 3, M._cache["foliage_c"], M._cache["bark"]) if "tree_broad_%d" % (210 + i % 3) not in bpy.data.meshes else bpy.data.meshes["tree_broad_%d" % (210 + i % 3)])
        k = h / trees.H0
        ob.scale = (k * w, k * w, k); ob.rotation_euler = (0, 0, i * 1.3)
        ob.location = (x, y, terrain.gz(x, y) - 0.05)
        c.objects.link(ob)


def build():
    c = coll("grounds")
    _c_ground(c)
    _softball(c)
    _west_ground(c)
    _north_lot(c)
    _myrtles(c)
    d = coll("since_2021")                                             # 2021 年にできた物。2018・2019 年の写真との比較では隠す(compare.py)
    _d_ground(d)
    from . import ovalfort
    ovalfort.build(d)
