"""D グラウンドのまわりの建物(2021 年 9 月にできた、クラブハウス・屋内練習場・宿泊棟)。

外形と高さは PLATEAU(宿泊棟 [105.1…181.1, 250.9…271.6] 高さ 16.5 m、クラブハウス [112.5…163.7, 82.1…108.0] 高さ 8.7〜9.8 m)、
屋根と段の位置は空中写真(高さ 1 m につき北へ 0.39 m 倒れて写るぶんを引いた、±0.7 m)、
形と色は施設の公式写真(見るだけ。公開する比較画像には使わない)から。
- 宿泊棟: 4 階建て。グラウンド側(東)は上の階ほど下がる段々のテラスで、帯は灰色の縦の波板、上に白い手すり、部屋ごとに斜めの仕切り。1 階は柱とガラス。南の端に窓の少ない塔
- クラブハウス: 明るい灰色の金属の板で包んだ箱。南の端は壁と屋根が斜めに張り出し、軒の裏は木の色。2 階分のガラスに黒い枠。グラウンド側は奥まったガラスと青いベランダ・階段
チームの紋章・会社名・ホテル名は描かない。推定: 階の高さ(3.4 m)、部屋の幅(空中写真の仕切りの影 3.05 m おき)、裏側と妻の窓、屋上の機械。
"""
import math
import random

from mathutils import Vector

from . import materials as M, terrain
from .util import MB


def _glazing(mb, P, a0, a1, z0, z1, dx, zs, lit, frame, rnd, t=0.06, d=0.0, share=0.5, dark=None, solid=False):
    """ガラスの壁。P(a, o, z) は横・手前・高さ。縦桟 dx おき、横桟 zs。lit は夜に光る材料の並び。"""
    n = max(1, round((a1 - a0) / dx))
    Z = [z0] + list(zs) + [z1]
    dark = dark or M.get("oval_glass")
    for i in range(n):
        p, q = a0 + (a1 - a0) * i / n, a0 + (a1 - a0) * (i + 1) / n
        for za, zb in zip(Z, Z[1:]):
            m = lit[rnd.randrange(len(lit))] if rnd.random() < share else dark
            mb.face((P(p, d, za), P(q, d, za), P(q, d, zb), P(p, d, zb)), m)
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        mb.bar(P(a, d + 0.03, z0), P(a, d + 0.03, z1), t, t, frame)
    for z in Z:
        mb.bar(P(a0, d + 0.03, z), P(a1, d + 0.03, z), t, t, frame)


def _rail(mb, P, a0, a1, o, z, h=0.85, mat=None, step=0.14):
    """縦格子の白い手すり。"""
    m = mat or M.get("rail_white")
    n = max(1, int((a1 - a0) / step))
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        big = i % 12 == 0
        mb.bar(P(a, o, z), P(a, o, z + h), 0.05 if big else 0.016, 0.05 if big else 0.016, m)
    for zz in (z + 0.08, z + h):
        mb.bar(P(a0, o, zz), P(a1, o, zz), 0.045, 0.045, m)


# ---------------------------------------------------------------- 宿泊棟
def _hotel(c):
    g = terrain.gz(140.0, 249.5) + 0.03
    band, wall, white, frame = M.get("oval_band"), M.get("oval_wall"), M.get("oval_roof_white"), M.get("dark_steel")
    warm = [M.emissive("oval_room_warm", (1.0, 0.80, 0.55, 1.0), 0.015, 2.6, base=M.srgb(74, 72, 68)), M.emissive("oval_room_soft", (1.0, 0.88, 0.70, 1.0), 0.01, 1.2, base=M.srgb(206, 202, 196)),
            M.get("oval_curtain")]
    shop = [M.emissive("oval_shop", (1.0, 0.82, 0.58, 1.0), 0.03, 3.4, base=M.srgb(96, 84, 70)), M.emissive("oval_shop2", (1.0, 0.90, 0.74, 1.0), 0.02, 2.2, base=M.srgb(80, 80, 80))]
    rnd = random.Random(21)
    mb = MB()
    # P(a = X, o = グラウンドの側へ, z)。グラウンドは −Y の側
    P0 = lambda y: (lambda a, o, z: (a, y - o, g + z))
    # 階ごと: 帯の下・上の高さ、帯の前の Y、X の範囲、部屋の窓の Y
    F = [(3.55, 4.95, 250.9, 105.4, 181.1, 254.6), (6.95, 8.35, 253.7, 109.0, 179.3, 257.4), (10.35, 11.75, 256.5, 111.6, 177.4, 260.2), (13.55, 14.85, 259.3, 114.2, 175.4, None)]
    yb = 271.6
    lean = 0.55                                                       # 帯は上ほど前へ出る
    for k, (z0, z1, y, x0, x1, yw) in enumerate(F):
        lo = [(x0 + lean, y + lean), (x1 - lean, y + lean), (x1 - lean, yb), (x0 + lean, yb)]
        hi = [(x0, y), (x1, y), (x1, yb), (x0, yb)]
        for i in (0, 1, 3):                                           # 前と両わき
            a, b, d, e = lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]
            mb.face(((*a, g + z0), (*b, g + z0), (*d, g + z1), (*e, g + z1)), band)
        mb.face([(*p, g + z0) for p in lo[::-1]], M.get("oval_soffit"))
        mb.face([(*p, g + z1 - (0.0 if k == 3 else 0.12)) for p in hi], white if k == 3 else M.get("concrete_light"))
        mb.box(x0 - 0.02, x1 + 0.02, y - 0.03, y + 0.12, g + z1, g + z1 + 0.06, M.get("aluminium"))
        P = P0(y + 0.12)
        if k < 3:
            _rail(mb, P, x0 + 0.1, x1 - 0.1, 0.0, z1 + 0.06)
            for xs in (x0 + 0.12, x1 - 0.12):                         # 両端の手すり
                Q = lambda a, o, z, xs=xs: (xs + o, a, g + z)
                _rail(mb, Q, y + 0.12, F[k + 1][2] + 0.6, 0.0, z1 + 0.06)
        if yw is None:
            continue
        # 部屋の窓(帯の上から、次の帯の下まで)。1 部屋 3.05 m
        zt = F[k + 1][0]
        xa, xb = F[k + 1][3] + 1.2, F[k + 1][4] - 1.2
        Pw = P0(yw)
        n = round((xb - xa) / 3.05)
        lounge = 0.42 if k == 0 else 0.0                               # 2 階の南寄りは広間(仕切りなし)
        for i in range(n):
            a0, a1 = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n
            am = a0 + (a1 - a0) * 0.52
            on = rnd.random() < 0.62
            if i / n < lounge:
                _glazing(mb, Pw, a0, a1, z1 - 0.1, zt, 1.02, [], shop, frame, rnd, share=0.85)
            else:
                for (p, q, m) in ((a0, am, warm[0] if on else M.get("oval_glass")), (am, a1, warm[1] if on else M.get("oval_curtain"))):
                    mb.face((Pw(p, 0, z1 - 0.1), Pw(q, 0, z1 - 0.1), Pw(q, 0, zt), Pw(p, 0, zt)), m)
                for a in (a0, am, a1):
                    mb.bar(Pw(a, 0.03, z1 - 0.1), Pw(a, 0.03, zt), 0.07, 0.07, frame)
            if i and i / n >= lounge:                                  # 斜めの仕切り: 奥は高く、手すりへ向かって斜めに下がる
                fin = M.get("oval_fin")
                yf, D = y + 0.45, 0.06
                S = [(yw, z1 - 0.1), (yf, z1 - 0.1), (yf, z1 + 0.75), (yw - (yw - yf) * 0.45, zt - 0.55), (yw, zt - 0.35)]
                for s in (-D, D):
                    mb.face([(a0 + s, yy, g + zz) for yy, zz in (S if s < 0 else S[::-1])], fin)
                for (ya, za), (yc, zc) in zip(S[1:], S[2:]):
                    mb.face(((a0 - D, ya, g + za), (a0 + D, ya, g + za), (a0 + D, yc, g + zc), (a0 - D, yc, g + zc)), fin)
        # 帯の下から窓の上までの両わきの壁
        for xs, s in ((xa, -1), (xb, 1)):
            mb.box(xs, xs + 0.2 * s, yw, yb, g + z1 - 0.1, g + zt, wall)
    # 1 階: 柱と奥まったガラス
    for i in range(20):
        x = 107.4 + 3.78 * i
        mb.box(x - 0.42, x + 0.42, 252.2, 253.1, g - 0.2, g + 3.55, M.get("oval_column"))
        mb.box(x - 0.46, x + 0.46, 252.15, 253.15, g - 0.2, g + 0.75, M.get("concrete_light"))
    _glazing(mb, P0(255.2), 107.4, 179.2, 0.0, 3.55, 1.26, [2.55], shop, frame, rnd, t=0.07, share=0.88)
    mb.box(106.2, 180.4, 250.6, 255.2, g - 0.3, g + 0.02, M.get("gd_conc"))
    # 裏(西)と妻の壁
    mb.box(106.4, 180.0, 262.0, yb - 0.02, g - 0.3, g + 13.6, wall)
    for k in range(4):
        z = 1.1 + 3.4 * k
        for i in range(24):
            x = 116.0 + 2.55 * i
            if 142.0 < x < 174.0 and k < 3:
                continue
            on = rnd.random() < 0.4
            mb.box(x, x + 1.3, yb - 0.02, yb + 0.03, g + z, g + z + 1.35, warm[1] if on else M.get("oval_glass"))
    # 北の端の外の階段
    st = M.get("aluminium")
    for k in range(3):
        z = 3.4 * k
        mb.box(180.0, 183.2, 262.0, 268.5, g + z + 3.3, g + z + 3.42, st)
        for (ya, yc, za, zc) in ((262.2, 268.2, z, z + 1.7), (268.2, 262.2, z + 1.7, z + 3.4)):
            x = 180.8 if ya < yc else 182.4
            mb.bar((x, ya, g + za), (x, yc, g + zc), 1.2, 0.18, st)
    for x in (180.1, 183.1):
        for y in (262.1, 268.4):
            mb.box(x - 0.07, x + 0.07, y - 0.07, y + 0.07, g - 0.2, g + 14.0, st)
    # 南の塔
    tx0, tx1, ty0, ty1 = 105.1, 113.6, 261.6, 271.6
    mb.box(tx0, tx1, ty0, ty1, g - 0.3, g + 16.1, wall)
    mb.box(tx0 - 0.06, tx1 + 0.06, ty0 - 0.06, ty1 + 0.06, g + 16.1, g + 16.35, M.get("oval_roof_white"))
    for k in range(4):                                                 # 塔の小さな窓(公式写真: グラウンド側に縦に並ぶ)
        z = 2.2 + 3.4 * k
        for (x, w) in ((107.2, 1.2), (110.6, 0.8)):
            mb.box(x, x + w, ty0 - 0.03, ty0 + 0.02, g + z + 1.6, g + z + 2.9, warm[0] if k % 2 else M.get("oval_glass"))
        for y in (264.0, 268.2):
            mb.box(tx0 - 0.03, tx0 + 0.02, y, y + 1.2, g + z + 0.6, g + z + 1.9, M.get("oval_glass"))
    for z in (3.4, 6.8, 10.2, 13.6):                                   # 板の目地
        mb.box(tx0 - 0.012, tx1 + 0.012, ty0 - 0.012, ty1 + 0.012, g + z, g + z + 0.03, M.get("joint_dark"), bottom=False)
    # 屋上: 白い縁、太陽電池、機械の列
    zr = g + 14.85
    mb.box(114.2, 175.4, 259.3, 259.55, zr, zr + 0.35, white)
    mb.box(175.15, 175.4, 259.3, 271.6, zr, zr + 0.35, white)
    for i in range(3):
        for j in range(5):
            x0, y0 = 166.0 + 2.2 * i, 260.8 + 1.9 * j
            mb.face(((x0, y0, zr + 0.35), (x0 + 2.0, y0, zr + 1.05), (x0 + 2.0, y0 + 1.75, zr + 1.05), (x0, y0 + 1.75, zr + 0.35)), M.get("oval_solar"))
            mb.box(x0 + 1.85, x0 + 1.95, y0 + 0.1, y0 + 1.65, zr, zr + 1.0, M.get("grey_steel"))
    for i in range(16):
        x = 118.5 + 2.9 * i + rnd.uniform(-0.5, 0.5)
        y = 266.6 + rnd.uniform(-0.6, 0.6)
        h = rnd.choice((0.9, 1.3, 1.6))
        mb.box(x - 0.55, x + 0.55, y - 0.45, y + 0.45, zr + 0.15, zr + 0.15 + h, M.get("grey_steel"))
        if i % 3 == 0:
            mb.cyl((x, y, zr + 0.15 + h), (x, y, zr + 0.25 + h), 0.36, frame, n=12, caps=True)
    mb.box(117.0, 163.0, 268.2, 268.4, zr + 0.1, zr + 0.3, M.get("aluminium"))

    # 西の別棟(食堂・大浴場の棟とみられる 2 階建て。用途は推定): 薄い緑の屋根、南に白いひさし
    X0, X1, Y0, Y1, h = 142.7, 173.4, 271.6, 301.3, 9.6
    mb.box(X0, X1, Y0, Y1, g - 0.3, g + h, M.get("oval_wall_light"))
    mb.box(X0 + 0.25, X1 - 0.25, Y0 + 0.25, Y1 - 0.25, g + h, g + h + 0.03, M.get("oval_roof_green"))
    for (a, b, d, e) in ((X0, X1, Y0, Y0 + 0.25), (X0, X1, Y1 - 0.25, Y1), (X0, X0 + 0.25, Y0, Y1), (X1 - 0.25, X1, Y0, Y1)):
        mb.box(a, b, d, e, g + h, g + h + 0.35, white)
    for z in (1.0, 4.4, 7.4):
        for i in range(9):
            y = Y0 + 1.6 + 3.1 * i
            for xs, s in ((X0, -1), (X1, 1)):
                mb.box(xs - 0.02, xs + 0.02, y, y + 1.9, g + z, g + z + 1.4, warm[1] if rnd.random() < 0.35 else M.get("oval_glass"))
        for i in range(9):
            x = X0 + 1.6 + 3.2 * i
            mb.box(x, x + 1.9, Y1 - 0.02, Y1 + 0.02, g + z, g + z + 1.4, warm[1] if rnd.random() < 0.35 else M.get("oval_glass"))
    mb.box(139.4, X0, 273.2, 301.0, g + 3.3, g + 3.5, white)
    for y in (273.8, 280.4, 287.0, 293.6, 300.2):
        mb.box(139.6, 139.8, y - 0.1, y + 0.1, g - 0.2, g + 3.3, M.get("grey_steel"))
    for i in range(3):
        for j in range(3):
            x, y = 149.0 + 8.5 * i, 277.5 + 8.0 * j
            mb.box(x - 1.3, x + 1.3, y - 1.0, y + 1.0, g + h, g + h + 1.5, M.get("grey_steel"))
    mb.box(147.0, 160.0, 296.5, 297.3, g + h, g + h + 0.8, white)
    mb.build("oval_hotel", c)


# ---------------------------------------------------------------- クラブハウス
def _clubhouse(c):
    g = terrain.gz(138.0, 109.0) + 0.03
    met, roof, frame = M.get("club_metal"), M.get("gd_roof_grey"), M.get("club_frame")
    lit = [M.emissive("club_warm", (1.0, 0.78, 0.50, 1.0), 0.03, 3.2, base=M.srgb(92, 82, 70)), M.emissive("club_cool", (0.86, 0.92, 1.0, 1.0), 0.02, 2.0, base=M.srgb(70, 76, 82))]
    rnd = random.Random(5)
    Y0, Y1 = 82.1, 108.0                                              # 東(駐車場の側)と西(グラウンドの側)
    XN = 163.7
    XB, XT = 115.4, 112.5                                             # 南の端: 足もとと、張り出した上の先
    XG = 117.6                                                        # 南のガラスの面
    zt = lambda x: 9.8 + (8.7 - 9.8) * (x - XT) / (XN - XT)           # 屋根は南ほど高い
    xs = lambda z: XB + (XT - XB) * z / 9.8                           # 南の端の斜めの線
    T = 0.42                                                          # 包む板の厚み
    mb = MB()
    # 東の壁(外側・内側)。西の壁は開口つき
    def wall(y, out, holes=None):
        """y の面の壁。out は外へ向く側(+1 / −1)。"""
        O = [(xs(0.0), 0.0), (XN, 0.0), (XN, zt(XN)), (XT, zt(XT))]
        if holes is None:
            mb.face([(x, y, g + z) for x, z in (O if out < 0 else O[::-1])], met)
            return
        (b0, b1, s0, s1, zh) = holes                                  # 開口: 下の X 2 つ、上の X 2 つ、上の高さ
        L = [(xs(0.0), 0.0), (b0, 0.0), (s0, zh), (xs(zh), zh)]
        R_ = [(b1, 0.0), (XN, 0.0), (XN, zt(XN)), (s1, zh)]
        U = [(xs(zh), zh), (s0, zh), (s1, zh), (XN, zt(XN)), (XT, zt(XT))]
        for q in (L, R_, U):
            mb.face([(x, y, g + z) for x, z in (q if out < 0 else q[::-1])], met)
    wall(Y0, -1); wall(Y0 + T, 1)
    H = (118.0, 151.6, 115.9, 149.4, 7.7)
    wall(Y1, 1, H); wall(Y1 - T, -1, H)
    # 開口の見込み(壁の厚み)
    (b0, b1, s0, s1, zh) = H
    for (p, q) in (((b0, 0.0), (s0, zh)), ((s0, zh), (s1, zh)), ((s1, zh), (b1, 0.0))):
        mb.face(((p[0], Y1, g + p[1]), (q[0], Y1, g + q[1]), (q[0], Y1 - T, g + q[1]), (p[0], Y1 - T, g + p[1])), M.get("oval_soffit"))
    # 南の先の壁の小口と、屋根
    for (ya, yc) in ((Y0, Y0 + T), (Y1 - T, Y1)):
        mb.face(((xs(0), ya, g), (xs(0), yc, g), (XT, yc, g + 9.8), (XT, ya, g + 9.8)), met)
    e = 0.12
    mb.face(((XT - 0.1, Y0 - e, g + zt(XT) + 0.12), (XN + e, Y0 - e, g + zt(XN) + 0.12), (XN + e, Y1 + e, g + zt(XN) + 0.12), (XT - 0.1, Y1 + e, g + zt(XT) + 0.12)), roof)
    mb.face(((XT - 0.1, Y0 - e, g + zt(XT) - 0.55), (XT - 0.1, Y0 - e, g + zt(XT) + 0.12), (XT - 0.1, Y1 + e, g + zt(XT) + 0.12), (XT - 0.1, Y1 + e, g + zt(XT) - 0.55)), M.get("dark_steel"))
    for y, s in ((Y0 - e, 1), (Y1 + e, -1)):
        mb.face([(x, y, g + z) for x, z in ((XT - 0.1, zt(XT) - 0.1), (XN + e, zt(XN) - 0.1), (XN + e, zt(XN) + 0.12), (XT - 0.1, zt(XT) + 0.12))][::s], M.get("grey_steel"))
    n = 34
    for i in range(1, n):                                              # 屋根のうね
        x = XT + (XN - XT) * i / n
        mb.box(x - 0.03, x + 0.03, Y0, Y1, g + zt(x) + 0.12, g + zt(x) + 0.17, roof, bottom=False)
    # 北の壁
    mb.box(XN - T, XN, Y0, Y1, g - 0.3, g + zt(XN), met)
    for y in (86.0, 94.0, 101.0):
        mb.box(XN - 0.01, XN + 0.03, y, y + 3.0, g, g + 2.9, M.get("shutter_grey"))
    # 横の目地
    for y, s in ((Y0, -1), (Y1, 1)):
        for i in range(1, 8):
            z = 1.15 * i
            x0 = xs(z)
            segs = [(x0, XN)] if s < 0 or z > zh else [(x0, b0 + (s0 - b0) * z / zh), (b1 + (s1 - b1) * z / zh, XN)]
            for a, b in segs:
                mb.box(a, b, y + s * 0.001, y + s * 0.008, g + z, g + z + 0.02, M.get("joint_dark"), bottom=False)
    # 南の面: 2 階分のガラス、軒の裏は木の色(奥は低く、先へ向かって上がる)
    PS = lambda a, o, z: (XG - o, a, g + z)
    ya, yc = Y0 + T, Y1 - T
    _glazing(mb, PS, ya, yc, 0.0, 7.6, 1.27, [1.15, 2.6, 3.75, 4.95, 6.3], lit, frame, rnd, t=0.075, share=0.72)
    mb.bar(PS(ya, 0.06, 3.75), PS(yc, 0.06, 3.75), 0.2, 0.42, frame)
    for a in (ya + 0.2, ya + 6.6, ya + 12.7, ya + 18.9, yc - 0.2):
        mb.box(XG - 0.22, XG + 0.1, a - 0.2, a + 0.2, g, g + 7.6, frame)
    mb.face(((XG, ya, g + 7.6), (XG, yc, g + 7.6), (XT, yc, g + 9.22), (XT, ya, g + 9.22)), M.emissive("club_soffit", (1.0, 0.62, 0.30, 1.0), 0.02, 0.9, base=M.srgb(186, 142, 98)))
    for i in range(1, 22):                                             # 軒の裏の板の目地
        y = ya + (yc - ya) * i / 22
        mb.bar((XG, y, g + 7.592), (XT + 0.02, y, g + 9.212), 0.02, 0.01, M.get("oval_soffit"))
    # 入口の平らなひさし(東寄り)
    mb.box(XG - 3.0, XG, 85.2, 92.4, g + 2.95, g + 3.15, M.get("grey_steel"))
    for y in (85.4, 92.2):
        mb.box(XG - 2.9, XG - 2.78, y - 0.06, y + 0.06, g, g + 2.95, M.get("grey_steel"))
    # 南の前の舗装
    mb.box(106.0, XG, Y0 - 2.0, Y1 + 2.0, g - 0.25, g + 0.01, M.get("gd_conc"), bottom=False)
    # グラウンドの側: 奥まった黒い枠のガラス 2 階分、青いベランダと階段
    yg = Y1 - 2.7
    PW = lambda a, o, z: (a, yg + o, g + z)
    _glazing(mb, PW, 116.6, 152.0, 0.0, 3.35, 1.45, [2.45], lit, frame, rnd, t=0.08, share=0.55)
    _glazing(mb, PW, 115.6, 151.0, 3.95, 7.7, 1.45, [5.0, 6.6], lit, frame, rnd, t=0.08, share=0.45)
    mb.box(115.0, 152.2, yg - 0.1, yg + 0.12, g + 3.35, g + 3.95, frame)
    for i in range(9):
        x = 117.2 + 4.3 * i
        mb.box(x - 0.16, x + 0.16, yg, yg + 0.25, g, g + 7.7, frame)
    mb.face(((115.0, yg, g + 7.7), (152.0, yg, g + 7.7), (152.0, Y1 - T, g + 7.7), (115.0, Y1 - T, g + 7.7))[::-1], M.get("oval_soffit"))
    bl, bm = M.get("club_blue"), M.get("club_blue_mesh")
    bx0, bx1, by = 131.6, 148.2, Y1 - 0.55
    mb.box(bx0, bx1, yg + 0.12, by, g + 3.55, g + 3.72, bl)
    mb.face(((bx0, by, g + 3.45), (bx1, by, g + 3.45), (bx1, by, g + 4.85), (bx0, by, g + 4.85)), bm)
    for z in (3.45, 4.15, 4.85):
        mb.bar((bx0, by, g + z), (bx1, by, g + z), 0.05, 0.05, bl)
    for i in range(12):
        x = bx0 + (bx1 - bx0) * i / 11
        mb.bar((x, by, g + 3.45), (x, by, g + 4.85), 0.04, 0.04, bl)
    m = 20                                                             # 階段は南へ下りる
    xe = 125.8
    for i in range(m):
        x = bx0 - (bx0 - xe) * (i + 0.5) / m
        z = 3.72 * (1 - (i + 0.5) / m)
        mb.box(x - 0.16, x + 0.16, by - 1.3, by, g + z - 0.04, g + z, bl)
    for y in (by, by - 1.3):
        mb.face(((bx0, y, g + 3.5), (xe, y, g - 0.05), (xe, y, g + 1.15), (bx0, y, g + 4.85)), bm)
        for dz in (0.0, 1.2):
            mb.bar((bx0, y, g + 3.55 + dz), (xe, y, g - 0.05 + dz), 0.06, 0.14 if dz == 0 else 0.05, bl)
    mb.build("oval_clubhouse", c)


def build(c):
    _hotel(c)
    _clubhouse(c)
