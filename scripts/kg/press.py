"""バックスタンドの上の記者席(写真 K08・K25・SE2 の交わり、±0.1 m。寸法は dimensions.json の press_box)。座標は世界座標(Y が正の側)。"""
import math

import bpy

from . import config, layout, materials as M
from .details import tube_rail
from .util import MB, coll


def build():
    P = config.load()["press_box"]
    c = coll("press")
    old = set(bpy.data.objects)
    _box(P, c)
    _lower(P, c)
    _roof(P, c)
    bpy.context.view_layer.update()
    layout.west_place([o for o in bpy.data.objects if o not in old])


def _box(P, c):
    wall, cop, post = M.get("press_wall"), M.get("coping"), M.get("white_paint")
    glass = M.emissive("press_glass", (1.0, 0.86, 0.66, 1.0), 0.0, 2.0, base=(0.085, 0.105, 0.108, 1.0))
    x0, x1, y0, y1 = P["x0"], P["x1"], P["y0"], P["y1"]
    z0, (w0, w1), zb, zt = P["z0"], P["win"], P["band"], P["top"]
    mb = MB()
    mb.box(x0, x1, y0, y1, z0, w0, wall)                                 # 窓の下の腰
    mb.box(x0, x1, P["top_y"] - 0.02, y1, w0, w1, wall)                  # 窓の奥(横の壁は窓 1 枚分だけガラス)
    mb.box(x0 + 0.12, x1 - 0.12, y0 + 0.10, P["top_y"], w0, w1, M.get("wall_dark"))
    mb.face(((x0, y0 + 0.08, w0), (x1, y0 + 0.08, w0), (x1, y0 + 0.08, w1), (x0, y0 + 0.08, w1)), glass)
    for x, sg in ((x0 + 0.08, -1), (x1 - 0.08, 1)):
        q = [(x, y0 + 0.1, w0), (x, P["top_y"] - 0.02, w0), (x, P["top_y"] - 0.02, w1), (x, y0 + 0.1, w1)]
        mb.face(q[::sg], glass)
        a, b = sorted((x, x + sg * 0.08))
        for (ya, yb, za, zc) in ((y0 + 0.02, y0 + 0.12, w0, w1), (P["top_y"] - 0.1, P["top_y"] - 0.02, w0, w1), (y0, P["top_y"], w0, w0 + 0.06), (y0, P["top_y"], w1 - 0.06, w1)):
            mb.box(a, b, ya, yb, za, zc, post)
    n = int(round((x1 - x0) / P["post"]))
    for i in range(n + 1):                                              # 白い太い柱と、間の細い桟
        x = x0 + (x1 - x0) * i / n
        x = min(max(x, x0 + 0.05), x1 - 0.05)
        mb.box(x - 0.05, x + 0.05, y0 + 0.0, y0 + 0.08, w0, w1, post)
        if i < n:
            xm = x + (x1 - x0) / n / 2
            mb.box(xm - 0.02, xm + 0.02, y0 + 0.04, y0 + 0.08, w0, w1, M.get("aluminium"))
    mb.box(x0, x1, y0 - 0.02, y0 + 0.08, w0, w0 + 0.06, post)
    # 前へ倒れた庇の帯と、その上の床、箱の上
    yf = P["band_y"]
    ty = P["top_y"]
    prof = [(y0 - 0.28, w1), (yf, zb), (ty, zb), (ty, w1)]
    for (p, q) in zip(prof, prof[1:] + prof[:1]):
        mb.face(((x0 - 0.02, p[0], p[1]), (x1 + 0.1, p[0], p[1]), (x1 + 0.1, q[0], q[1]), (x0 - 0.02, q[0], q[1])), wall)
    mb.face([(x0 - 0.02, y, z) for y, z in prof], wall)
    mb.face([(x1 + 0.1, y, z) for y, z in prof[::-1]], wall)
    mb.box(x0, x1, ty, y1, w1, zt, wall)
    mb.box(x0 - 0.02, x1 + 0.02, ty - 0.02, y1 + 0.02, zt - 0.06, zt, cop)
    mb.box(x0 - 0.02, x1 + 0.1, yf - 0.02, ty, zb - 0.05, zb, cop)
    for x in (-13.6, -9.3, -5.0):                                        # 南の壁の目地(横と縦)
        pass
    j = M.get("joint_dark")
    for y in (76.0, 79.2):
        mb.box(x0 - 0.004, x0, y - 0.01, y + 0.01, z0 if y < 78.5 else 14.0, zt, j)
    mb.box(x0 - 0.004, x0, P["low_y"], y1, z0 - 0.01, z0 + 0.01, j)
    # 南の壁の黒いスピーカーと灯(写真 K08)
    blk = M.get("cup_black")
    mb.box(x0 - 0.32, x0 - 0.02, 80.35, 80.6, 16.65, 17.2, blk)
    mb.box(x0 - 0.18, x0, 78.75, 79.0, 17.0, 17.15, M.get("white_paint"))
    # 裏の壁の下へ続く部分と、南の裏の小さな箱
    mb.box(x0, x1, P["low_y"], min(y1, 83.0), 15.0, z0, wall)            # 裏の帯(westback)の内側に収まる。帯より下は見えない(写真 06)
    mb.box(x0 - 0.95, x0, y1 - 0.4, 83.0, 15.6, 17.40, wall)             # 写真 K08・SSs: 箱のすぐ脇の、縁の壁と同じ高さの小さな箱
    # 床の裏の灯
    for x in (-13.5, -6.0, 0.5, 6.0, 13.8):
        mb.box(x - 0.18, x + 0.18, y0 + 0.5, y0 + 0.75, z0 - 0.18, z0, M.emissive("press_lamp", (1.0, 0.96, 0.86, 1.0), 0.2, 6.0, base=(0.8, 0.8, 0.78, 1.0)))
    # 北の端の、屋根までのガラスの囲い
    gl = M.get("glass_rail")
    mb.box(x1 + 0.06, x1 + 0.1, 73.95, 77.6, zb, 21.3, gl)
    mb.build("press_box", c)


def _lower(P, c):
    """下の階: 奥の壁と扉、柱、前の床、低い壁と格子の手すり。"""
    wall, cop = M.get("press_wall"), M.get("coping")
    dark, alu = M.get("wall_grey"), M.get("aluminium")
    x0, x1 = P["x0"], P["x1"]
    yl, zf, z0 = P["low_y"], P["floor"], P["z0"]
    yd = P["deck_y"]
    mb = MB()
    mb.box(x0, x1 - 1.9, yl - 0.05, yl, zf, z0, dark)
    mb.box(x1 - 2.0, x1 - 1.7, yd + 1.8, yl, zf, z0, dark)
    for x in (-14.3, -9.6, -4.8, 0.0, 4.8, 9.6, 14.0):                   # 柱
        mb.box(x - 0.22, x + 0.22, yl - 1.1, yl - 0.66, zf, z0, dark)
    for (a, b, m) in ((-12.6, -11.7, "wall_dark"), (5.4, 6.3, "black"), (13.2, 14.0, "wall_dark"), (-2.0, -1.2, "door_grey")):
        mb.box(a, b, yl - 0.08, yl - 0.05, zf, zf + 2.0, M.get(m))
    # 床と前の低い壁。真ん中は前へ出る
    xa, xb, yc, zc = P["centre"]
    mb.box(x0, x1, yd, yl, zf - 0.4, zf, M.get("concrete_floor"))
    mb.box(xa, xb, yc, yd + 0.01, zf - 0.4, zf, M.get("concrete_floor"))
    zw = P["low_wall"]
    for (p, q) in ((x0, xa), (xb, x1)):
        mb.box(p, q, yd - 0.02, yd + 0.16, 11.5, zw, wall)
        mb.box(p, q, yd - 0.03, yd + 0.17, zw - 0.03, zw, cop)
    mb.box(xa, xb, yc - 0.02, yc + 0.18, 11.2, zc, wall)
    mb.box(xa - 0.01, xb + 0.01, yc - 0.03, yc + 0.19, zc - 0.03, zc + 0.005, cop)
    for x in (xa, xb):
        a, b = sorted((x, x + (0.18 if x < 0 else -0.18)))
        mb.box(a, b, yc, yd + 0.1, 11.2, zc, wall)
    for x in (x0, x1):
        a, b = sorted((x, x + (0.18 if x < 0 else -0.18)))
        mb.box(a, b, yd, yl, 11.8, zw, wall)

    def grid(p, q, y):                                                  # 縦の格子の手すり
        z = P["rail"]
        mb.cyl((p, y, z), (q, y, z), 0.026, alu, n=8)
        mb.box(p, q, y - 0.012, y + 0.012, zw + 0.06, zw + 0.09, alu)
        n = max(1, int(round((q - p) / 0.16)))
        for i in range(n + 1):
            x = p + (q - p) * i / n
            w = 0.02 if i % 8 == 0 else 0.008
            mb.box(x - w, x + w, y - w, y + w, zw + (0.0 if i % 8 == 0 else 0.06), z, alu, bottom=False)
    grid(x0 + 0.1, xa, yd + 0.07)
    grid(xb, x1 - 0.1, yd + 0.07)
    for zz in (0.2, 0.36, 0.52, 0.68, P["rail"] - zw):                   # 南の端は横の棒
        mb.cyl((x0 + 0.1, yd + 0.07, zw + zz), (x0 + 0.1, yd + 2.0, zw + zz), 0.02 if zz > 0.7 else 0.012, alu, n=6)
    for y in (yd + 0.07, yd + 1.0, yd + 2.0):
        mb.cyl((x0 + 0.1, y, zw - 0.1), (x0 + 0.1, y, P["rail"]), 0.02, alu, n=6)
    # 真ん中の床の上の細い手すり
    tube_rail(mb, [(xa + 0.1, yc + 0.3, zf), (xb - 0.1, yc + 0.3, zf)], 1.05, alu, 1.4)
    mb.build("press_lower", c)


def _roof(P, c):
    """屋根: 後ろへ下がる薄い板。前の縁は波板のまま薄く出て、左右の縁は明るい帯と灰色の板、下は黒い梁。"""
    R = P["roof"]
    (yf, zf), (yb, zb) = R["front"], R["back"]
    x0, x1 = R["x"]
    zt = lambda y: zf + (zb - zf) * (y - yf) / (yb - yf)
    ye = R["edge_y"]
    sheet, edge, grey, blk = M.get("roof_sheet"), M.get("press_edge"), M.get("wall_grey"), M.get("press_beam")
    alu = M.get("aluminium")
    mb = MB()
    # 波板の上の面(前の縁の波が見える。0.35 m おき、高さ 0.12 m)
    n = int(round((x1 - x0) / 0.175))
    prev = None
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        h = 0.12 if i % 2 == 0 else 0.0
        cur = (x, h)
        if prev:
            (xa, ha) = prev
            mb.face(((xa, yf, zf + ha - 0.12), (x, yf, zf + h - 0.12), (x, yb, zb + h - 0.12), (xa, yb, zb + ha - 0.12)), sheet)
            mb.face(((x, yf, zf + h - 0.135), (xa, yf, zf + ha - 0.135), (xa, yb, zb + ha - 0.135), (x, yb, zb + h - 0.135)), M.get("press_soffit"))
            mb.face(((x, yf, zf + h - 0.12), (xa, yf, zf + ha - 0.12), (xa, yf, zf + ha - 0.135), (x, yf, zf + h - 0.135)), sheet)
        prev = cur
    # 左右の縁: 上に明るい帯、下に灰色の板
    for x, sg in ((x0, -1), (x1, 1)):
        for (za, zb_, m, o) in ((-0.32, 0.02, edge, 0.06), (-R["fascia"], -0.32, grey, 0.0)):
            a, b = sorted((x + sg * o, x - sg * 0.12))
            q = lambda xx: [(xx, ye, zt(ye) + za), (xx, yb, zt(yb) + za), (xx, yb, zt(yb) + zb_), (xx, ye, zt(ye) + zb_)]
            mb.face(q(a), m); mb.face(q(b)[::-1], m)
            for e in (0, 1):
                y = (ye, yb)[e]
                r = [(a, y, zt(y) + za), (b, y, zt(y) + za), (b, y, zt(y) + zb_), (a, y, zt(y) + zb_)]
                mb.face(r if e == 0 else r[::-1], m)
            mb.face([(a, ye, zt(ye) + za), (a, yb, zt(yb) + za), (b, yb, zt(yb) + za), (b, ye, zt(ye) + za)], m)
    # 下: 前の縁の横の梁と、縦の梁 5 本、間の細い梁
    d = 0.62
    mb.box(x0 + 0.12, x1 - 0.12, ye - 0.05, ye + 0.15, zt(ye) - R["fascia"], zt(ye) - 0.14, blk)
    for i in range(6):
        x = x0 + 0.4 + (x1 - x0 - 0.8) * i / 5
        mb.bar((x, ye, zt(ye) - 0.42), (x, yb, zt(yb) - 0.42), 0.16, d - 0.1, blk)
    for y in (69.5, 73.0, 76.5, 80.0):
        mb.box(x0 + 0.2, x1 - 0.2, y - 0.06, y + 0.06, zt(y) - 0.42, zt(y) - 0.14, blk)
    # 箱の上から屋根を支える柱(写真 K08・SE2)
    for x in (-14.5, -7.2, 0.2, 7.5, 14.8):
        for y in (76.6, 81.4):
            mb.box(x - 0.2, x + 0.2, y - 0.2, y + 0.2, P["top"] - 0.02, zt(y) - 0.3, M.get("press_beam"))
    for (x, y) in ((-16.6, 75.1), (-12.0, 75.0), (-4.0, 75.0), (6.8, 75.0)):   # 庇の上の設備
        mb.box(x - 0.45, x + 0.45, y - 0.3, y + 0.35, P["band"], P["band"] + 0.75, M.get("wall_grey"))
    # 後ろの縁の箱の樋
    ya, yc = R["box_y"]
    z0, z1 = R["box_z"]                                                 # 台形の樋(前の面は下が 0.16 m 引っ込む)。上の端は屋根の板より 0.3 m 低い
    Q = [(ya, z0), (yc - 0.16, z0), (yc, z1), (ya, z1)]
    for i in range(4):
        (p, q), (u, v) = Q[i], Q[(i + 1) % 4]
        mb.face(((x0 - 0.1, p, q), (x1 + 0.1, p, q), (x1 + 0.1, u, v), (x0 - 0.1, u, v)), M.get("press_gutter") if i < 2 else edge)
    for x, f in ((x0 - 0.1, 1), (x1 + 0.1, -1)):
        mb.face([(x, p, q) for (p, q) in Q][::f], edge)
    # 箱の後ろの庇: 前の縁が白く、裏は壁へ下がる斜めの面。丸い灯りが 2.8 m おき
    E = R["eave"]
    (X0, X1), yw_ = E["x"], P["y1"] - 0.02
    for (p, q) in (((yw_, E["z"][0]), (E["y"], E["z"][1])), ((E["y"], E["z"][1]), (E["y"], E["z"][2])), ((E["y"], E["z"][2]), (yw_, E["z"][3]))):
        mb.face(((X0, *p), (X1, *p), (X1, *q), (X0, *q)), edge)
    for x, f in ((X0, 1), (X1, -1)):
        mb.face([(x, yw_, E["z"][0]), (x, E["y"], E["z"][1]), (x, E["y"], E["z"][2]), (x, yw_, E["z"][3])][::f], edge)
    x = -13.87
    while x < X1:
        mb.cyl((x, 81.75, 19.55), (x, 81.75, 19.66), 0.11, M.get("white_paint"), n=12, caps=True, r1=0.13)
        x += 2.8
    # アンテナと細い柱(写真 K08)
    xa = x0 - 0.12
    mb.cyl((xa, 78.4, 21.08), (xa, 78.4, 25.67), 0.04, alu, n=8, r1=0.028)
    mb.cyl((xa, 80.12, 20.98), (xa, 80.12, 22.95), 0.055, alu, n=8)
    mb.box(xa - 0.03, x0, 79.9, 80.34, 20.98, 21.6, alu)                      # 柱を留める板
    for y in (81.15, 80.69, 76.1, 70.2):                                   # 灰色の板の継ぎ目と、つなぎの金物
        mb.box(x0 - 0.02, x0, y - 0.03, y + 0.03, zt(y) - R["fascia"], zt(y) - 0.32, blk)
    for y in (74.42, 73.2, 71.7):
        mb.box(x0 - 0.05, x0, y - 0.04, y + 0.04, zt(y) - R["fascia"] - 0.04, zt(y) - 0.3, alu)
    cen = (x0 - 0.38, 80.32, 22.18)
    r = 0.46
    ring = [(cen[0] - 0.12, cen[1] + r * math.cos(a) * 0.95, cen[2] + r * math.sin(a)) for a in [2 * math.pi * k / 16 for k in range(16)]]
    for k in range(16):
        mb.face((cen, ring[k], ring[(k + 1) % 16]), M.get("press_edge"))
        mb.face((cen, ring[(k + 1) % 16], ring[k]), M.get("press_edge"))
    mb.cyl((cen[0], cen[1], cen[2] - 0.3), (cen[0] - 0.7, cen[1] + 0.1, cen[2] - 0.1), 0.012, alu, n=5)
    # 八木アンテナ: 前へ長い棒(少し上向き)と、短い横の棒
    mb.cyl((xa, 79.55, 22.92), (xa, 81.12, 23.16), 0.018, alu, n=6)
    for i in range(9):
        y = 79.7 + 0.17 * i
        z = 22.94 + 0.0255 * i
        mb.cyl((xa - 0.13, y, z), (xa + 0.13, y, z), 0.007, alu, n=4)
    for dz in (-0.2, 0.2):
        mb.cyl((xa, 79.6, 22.92), (xa, 79.55 - abs(dz) * 0.2, 22.92 + dz), 0.012, alu, n=5)
    mb.build("press_roof", c)
