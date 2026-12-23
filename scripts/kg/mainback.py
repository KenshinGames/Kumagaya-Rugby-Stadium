"""メインスタンドの裏(東の外): 白い波板の帯、縦じまの張り出し、窓の壁、外階段、ひさし、車寄せ。寸法は dimensions.json の main_building.back。

10 回目に写真 B_03(裏の運動場から)と Facade_01(南の端の真下から)のカメラを解き、2 枚の交わりで測った(±0.1〜0.2 m)。
北の半分は南の鏡映(写真 B_03 の遠い北の端で、張り出しの位置・縞の並び・階段の形が鏡映と合うのを確かめた)。
"""
import math

from . import config, layout, materials as M
from .roof import rim_curve
from .util import MB, coll, text_obj


def build():
    c = coll("main_back")
    b = config.load()["main_building"]
    K = b["back"]
    _band(c, b, K)
    _wall(c, b, K)
    _stripes(c, K)
    for s in (-1, 1):
        _stairs(c, K, s)
    _canopy(c, b, K)


def _band(c, b, K):
    """上の階を包む白い波板の帯: 断面は妻の白い縁と同じ曲線。溝は 0.415 m おき。両端 1.68 m は平らな縁。"""
    R = rim_curve(b, 28)[0]
    X, xe = b["x_gable"], K["band_edge"]
    rib, flat, j = M.get("band_metal"), M.get("roof_white"), M.get("joint_dark")
    # 屋根の裏へ回る下の唇から上の縁まで
    P = [(y, z) for (y, z) in R if y <= -74.19]
    a_, b_ = P[-2], P[-1]                                               # まっすぐな所も刻んで、継ぎ目を置けるようにする
    P = P[:-1] + [(a_[0] + (b_[0] - a_[0]) * k / 4, a_[1] + (b_[1] - a_[1]) * k / 4) for k in range(1, 5)]
    mb = MB()
    for (y0, z0), (y1, z1) in zip(P, P[1:]):
        mb.face(((-xe, y0, z0), (-xe, y1, z1), (xe, y1, z1), (xe, y0, z0))[::-1], rib)
        for s in (-1, 1):
            a, e = sorted((s * xe, s * X))
            mb.face(((a, y0 - 0.02, z0), (a, y1 - 0.02, z1), (e, y1 - 0.02, z1), (e, y0 - 0.02, z0))[::-1], flat)
            x = s * K["band_joint"]
            mb.face(((x - 0.008, y0 - 0.024, z0), (x - 0.008, y1 - 0.024, z1), (x + 0.008, y1 - 0.024, z1), (x + 0.008, y0 - 0.024, z0))[::-1], j)
    for s in (-1, 1):                                                   # 平らな縁の横の継ぎ目(写真 Facade_01)と、波板との段
        for z in K["band_seams"]:
            for (y0, z0), (y1, z1) in zip(P, P[1:]):
                if min(z0, z1) <= z < max(z0, z1) and y0 < -75.0:
                    y = y0 + (y1 - y0) * (z - z0) / (z1 - z0)
                    a, e = sorted((s * (xe + 0.05), s * X))
                    ty, tz = (y1 - y0), (z1 - z0)
                    k = 0.007 / math.hypot(ty, tz)
                    mb.face(((a, y - ty * k - 0.026, z - tz * k), (a, y + ty * k - 0.026, z + tz * k), (e, y + ty * k - 0.026, z + tz * k), (e, y - ty * k - 0.026, z - tz * k))[::-1], j)
                    break
    n = int(round(2 * xe / 0.415))
    N = []                                                              # 断面の外向き
    for i in range(len(P)):
        p, q = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        dy, dz = q[0] - p[0], q[1] - p[1]
        k = math.hypot(dy, dz)
        N.append((-dz / k, dy / k))
    h, w = 0.045, 0.014
    for i in range(n + 1):
        x = -xe + 2 * xe * i / n
        for k in range(len(P) - 1):
            (y0, z0), (y1, z1), (a0, b0), (a1, b1) = P[k], P[k + 1], N[k], N[k + 1]
            o0, o1 = (y0 + a0 * h, z0 + b0 * h), (y1 + a1 * h, z1 + b1 * h)
            mb.face(((x - w, *o0), (x - w, *o1), (x + w, *o1), (x + w, *o0))[::-1], rib)
            mb.face(((x - w, y0, z0), (x - w, y1, z1), (x - w, *o1), (x - w, *o0))[::-1], rib)
            mb.face(((x + w, y0, z0), (x + w, y1, z1), (x + w, *o1), (x + w, *o0)), rib)
    yt, zt = P[-1]                                                      # 上の縁の笠木
    mb.box(-xe, xe, yt - 0.05, yt + 0.25, zt - 0.05, zt - 0.01, flat)
    mb.box(-xe, xe, yt - 0.02, yt + 0.25, zt - 0.09, zt - 0.05, j)
    for s in (-1, 1):
        mb.box(s * xe, s * X, yt - 0.022, yt + 0.3, zt - 0.01, zt + 0.10, flat)
    # 小さな換気の口(写真 Facade_01・B_03)
    for x in K["vents"]:
        for s in (-1, 1):
            for z in (17.05, 15.63):
                y = min(P, key=lambda p: abs(p[1] - z))[0]
                mb.box(s * x - 0.52, s * x + 0.52, y - 0.09, y + 0.05, z, z + 0.035, M.get("roof_white"))
    # 帯の裏と、下の唇から壁までの暗い天井
    y0, z0 = P[0]
    zc = K["soffit"]
    dark = M.get("soffit_back")
    mb.face(((-X + 0.3, y0 + 0.02, z0), (X - 0.3, y0 + 0.02, z0), (X - 0.3, y0 + 0.02, zc), (-X + 0.3, y0 + 0.02, zc)), M.get("roof_white"))
    mb.face(((-X + 1.4, y0, zc), (-X + 1.4, K["wall_y"], zc), (X - 1.4, K["wall_y"], zc), (X - 1.4, y0, zc)), dark)
    for i in range(-13, 14):                                            # 天井の下の鋼の梁
        x = 4.8 * i
        if abs(x) > K["box"][1] or abs(x) < K["box"][0]:
            mb.box(x - 0.12, x + 0.12, y0 + 0.02, K["wall_y"], zc - 0.35, zc - 0.03, M.get("grey_steel"))
    mb.build("main_back_band", c)
    # 施設名(写真 2 枚の交わり: 上の行 X −60.3〜−52.45、高さ 1.04 m、下の行 X −60.72〜−52.24)
    T = K["text"]
    y = -76.38
    a = text_obj("sign_main_jp", "熊谷ラグビー場", 1.0, M.get("text_dark"), c, (0, 0, 0), (0, -1, 0), align="LEFT", jp=True, extrude=0.09)
    e = text_obj("sign_main_en", "Kumagaya Rugby Stadium", 0.62, M.get("text_dark"), c, (0, 0, 0), (0, -1, 0), align="LEFT", extrude=0.09, font=EN_FONT)
    for ob, (x0, x1, z0, z1) in ((a, T["jp"]), (e, T["en"])):
        xs, zs = [v.co.x for v in ob.data.vertices], [v.co.y for v in ob.data.vertices]
        sx, sz = (x1 - x0) / (max(xs) - min(xs)), (z1 - z0) / (max(zs) - min(zs))
        from mathutils import Matrix
        rot = ob.matrix_world.to_3x3().normalized().to_4x4()
        ob.matrix_world = Matrix.Translation((x0 - min(xs) * sx, y, z0 - min(zs) * sz)) @ rot @ Matrix.Diagonal((sx, sz, 1, 1))


EN_FONT = "/System/Library/Fonts/Supplemental/Verdana Bold.ttf"


def _room(mb, x0, x1, y0, y1, z0, z1, wall, ceil, floor, lights=None):
    """外(−Y)へ開いた部屋の内側の面。lights を渡すと天井に細長い灯り(X 向き 1.5 m)を並べる。"""
    mb.face(((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)), wall)
    mb.face(((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)), wall)
    mb.face(((x1, y1, z0), (x1, y0, z0), (x1, y0, z1), (x1, y1, z1)), wall)
    mb.face(((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0)), floor)
    mb.face(((x0, y0, z1), (x0, y1, z1), (x1, y1, z1), (x1, y0, z1)), ceil)
    if lights:
        n = max(1, int((x1 - x0) / 2.4))
        for i in range(n):
            x = x0 + (x1 - x0) * (i + 0.5) / n
            for k, y in enumerate((y0 + 1.0, y0 + 2.3, y0 + 3.6)):
                xx = x + (0.6 if k % 2 else 0.0)
                mb.box(xx - 0.95, xx + 0.95, y - 0.018, y + 0.018, z1 - 0.10, z1 - 0.07, lights)


def _wall(c, b, K):
    """裏の壁(Y −71.95)。4.8 m の倍数の柱、2 階の吹きさらしの通路、3 階の窓。"""
    yw = K["wall_y"]
    zg = K["ground"]
    conc, dark, blk = M.get("concrete_light"), M.get("panel_dark"), M.get("recess_dark")
    j = M.get("joint_dark")
    steel = M.get("grey_steel")
    lamp = M.emissive("concourse_lamp", (1.0, 0.95, 0.85, 1.0), 2.6, 9.0, base=(0.8, 0.8, 0.78, 1.0))
    xb0, xb1 = K["box"]
    L = K["levels"]
    mb = MB()
    def joints(x0, x1, z0, z1, pitch=2.4):
        n = int(round((x1 - x0) / pitch))
        for i in range(1, n):
            x = x0 + (x1 - x0) * i / n
            mb.box(x - 0.008, x + 0.008, yw - 0.004, yw, z0, z1, j, bottom=False)
    # 両端の 2 間(階段の所)
    wht = M.get("lintel_white")
    for s in (-1, 1):
        cx = [(s * p) for p in (62.4, 52.65)]
        a, e = sorted((s * 62.8, s * 61.7))
        mb.box(a, e, yw, -70.9, zg, 14.3, conc)                          # 角の柱
        for z in (9.34, 7.84, 4.29):
            mb.box(a, e, yw - 0.004, yw, z - 0.008, z + 0.008, j, bottom=False)
        mb.box(cx[1] - 0.52, cx[1] + 0.52, yw - 0.003, yw + 0.95, zg, K["soffit"], conc)
        for (p, q) in ((61.7, 53.17), (52.13, xb1)):
            x0, x1 = sorted((s * p, s * q))
            mb.box(x0, x1, yw + 0.35, yw + 0.4, zg, L["dark_top_end"], conc)
            for (u, v) in ((61.75, 54.92), (53.8, 50.25)):               # 1 階の濃い灰色の板(写真 K03・B_03)
                if s * u >= x0 - 0.1 and s * u <= x1 + 0.1:
                    a, e = sorted((s * u, s * v))
                    mb.box(a, e, yw - 0.01, yw + 0.02, zg, 2.82, dark)
            mb.box(x0, x1, yw + 0.02, yw + 0.42, L["dark_top_end"], L["sill"], conc)
            mb.box(x0, x1, yw + 0.0, yw + 0.45, L["sill"] - 0.05, L["sill"], M.get("coping"))
            _room(mb, x0, x1, yw + 0.42, yw + 6.4, L["floor2"], L["head"] + 0.12, M.get("room_wall"), M.get("room_ceiling"), M.get("concrete_floor"), lamp)
            mb.box(x0, x1, yw + 0.10, yw + 0.4, L["head"] + 0.08, L["beam"], wht)          # 開口の上の白い板と、その下の細い桟
            mb.box(x0, x1, yw + 0.16, yw + 0.3, L["head"], L["head"] + 0.05, wht)
            mb.box(x0, x1, yw + 0.10, yw + 0.4, L["head3"], L["head3"] + 0.22, wht)
            mb.box(x0, x1, yw + 0.02, yw + 0.42, L["beam"], L["floor3"], conc)
            joints(x0, x1, L["beam"], L["floor3"], 2.6)
            joints(x0, x1, L["dark_top_end"], L["sill"], 4.2)
            mb.box(x0, x1, yw + 0.012, yw + 0.02, 4.28, 4.296, j, bottom=False)
            mb.box(x0, x1, yw + 0.012, yw + 0.02, 14.05, 14.066, j, bottom=False)
            _room(mb, x0, x1, yw + 0.42, yw + 5.4, L["floor3"], L["head3"] + 0.1, M.get("lounge_grey"), M.get("room_ceiling"), M.get("concrete_floor"))
            mb.box(x0, x1, yw + 0.05, yw + 0.45, L["head3"] + 0.22, K["soffit"], conc)
            _guard(mb, [(x0, yw + 0.2, L["floor3"]), (x1, yw + 0.2, L["floor3"])], 1.1, M.get("dark_steel"))
    # 真ん中(張り出しの間)
    x0, x1 = -xb0, xb0
    ym = K["wall_mid"]
    mb.box(x0, x1, ym + 0.5, ym + 0.55, zg, L["dark_top"], dark)
    nm = 26
    for i in range(nm + 1):                                              # 1 階のガラスの方立
        x = x0 + (x1 - x0) * i / nm
        mb.box(x - 0.04, x + 0.04, ym + 0.4, ym + 0.5, zg, 1.9, M.get("frame_dark"))
    mb.box(x0, x1, ym + 0.42, ym + 0.46, zg + 0.1, 1.7, M.get("glass_dark"))
    mb.box(x0, x1, ym, ym + 0.4, L["dark_top"], L["sill_mid"], conc)
    _room(mb, x0, x1, ym + 0.4, -65.5, L["floor2"], L["head_mid"] + 0.12, M.get("room_wall"), M.get("room_ceiling"), M.get("concrete_floor"), lamp)
    mb.box(x0, x1, ym, ym + 0.4, L["head_mid"], L["glass0"], conc)
    k = -12
    while -24.5 + 2.4 * k < x1:                                         # 板の継ぎ目(写真 Facade_01 で X −24.6・−22.1)
        x = -24.5 + 2.4 * k
        k += 1
        if x > x0 + 0.3:
            for (p, q) in ((L["head_mid"], L["glass0"]), (L["dark_top"], L["sill_mid"])):
                mb.box(x - 0.007, x + 0.007, ym - 0.004, ym, p, q, j, bottom=False)
    mb.box(x0, x1, ym - 0.004, ym, 4.42, 4.434, j, bottom=False)
    for k in range(-3, 3):
        x = 9.6 * k + 4.8
        mb.box(x - 0.55, x + 0.55, ym + 0.5, ym + 1.4, L["sill_mid"] - 0.1, L["head_mid"] + 0.2, conc)
    glass = M.get("glass_back")
    mb.face(((x0, ym + 0.10, L["glass0"]), (x1, ym + 0.10, L["glass0"]), (x1, ym + 0.10, L["glass1"]), (x0, ym + 0.10, L["glass1"])), glass)
    mb.face(((x0, ym + 0.75, L["glass0"] - 0.5), (x1, ym + 0.75, L["glass0"] - 0.5), (x1, ym + 0.75, L["glass1"] + 0.3), (x0, ym + 0.75, L["glass1"] + 0.3)), M.get("blind_back"))      # 窓の内の明るい灰色(写真では 1 枚の淡い面に見える)
    fr = M.get("mullion_navy")
    x = -28.66 - 1.176
    while x < x1:                                                       # 方立の間隔 1.176 m(写真で 11 本)
        if x > x0 + 0.1:
            mb.box(x - 0.024, x + 0.024, ym - 0.015, ym + 0.10, L["glass0"], L["glass1"], fr)
        x += 1.176
    mb.box(x0, x1, ym - 0.012, ym + 0.12, L["glass0"], L["glass0"] + 0.05, fr)
    mb.box(x0, x1, ym - 0.012, ym + 0.12, L["glass1"] - 0.04, L["glass1"], fr)
    mb.box(x0, x1, ym + 0.02, ym + 0.4, L["glass1"], K["soffit"], M.get("siding_dark"))
    for i in range(1, 16):                                               # 濃い灰色の外壁の横の筋
        z = L["glass1"] + 0.15 * i
        mb.box(x0, x1, ym + 0.014, ym + 0.02, z, z + 0.012, blk, bottom=False)
    # 建物の中の躯体(見えるのは隙間だけ)
    mb.box(-61.2, 61.2, -65.4, -64.4, zg, 14.4, conc)
    mb.build("main_back_wall", c)


TONE = {"W": "stripe_white", "G": "stripe_grey", "M": "stripe_mid", "D": "stripe_dark", "R": "stripe_rib"}


def _stripes(c, K):
    """縦じまの張り出し。並びは写真 Facade_01 を正面に直して 1 本ずつ読んだ(27 本 × 4 段。R は細い縦の溝のある濃い灰色)。"""
    xb0, xb1 = K["box"]
    yf, yw = K["box_y"], K["wall_y"]
    zs = K["stripe_z"]
    rows = K["stripes"]
    x_in, x_out = K["stripe_x"]
    side, edge, j = M.get("panel_side"), M.get("stripe_grey"), M.get("stripe_joint")
    mb = MB()
    zg = K["ground"]
    for s in (-1, 1):
        a, e = sorted((s * xb0, s * xb1))
        mb.box(a, e, yf + 0.03, yw + 0.4, zg, zs[0] + 0.35, side)
        mb.box(a, e, yf - 0.02, yf + 0.03, zs[0], zs[0] + 0.33, M.get("stripe_white"))
        for (p, q) in ((xb1, x_out), (x_in, xb0)):                       # 両端の無地の板
            u, v = sorted((s * p, s * q))
            mb.box(u, v, yf, yf + 0.03, zg, zs[0], edge)
        x = s * (xb1 - 0.3)
        mb.box(x - 0.006, x + 0.006, yf - 0.003, yf, zg, zs[0], j, bottom=False)
        n = len(rows[0])
        w = (x_out - x_in) / n
        for r, row in enumerate(rows):
            z1, z0 = zs[r], (zs[r + 1] if r + 1 < len(zs) else zg)
            for i, t in enumerate(row):                                  # 南の端から内へ
                u, v = sorted((s * (x_out - i * w), s * (x_out - (i + 1) * w)))
                mb.face(((u, yf, z0), (v, yf, z0), (v, yf, z1), (u, yf, z1)), M.get(TONE[t]))
                if t == "R":
                    for k in range(5):
                        xx = u + (v - u) * (k + 0.7) / 5.4
                        mb.box(xx - 0.012, xx + 0.012, yf - 0.012, yf, z0, z1, M.get("stripe_line"), bottom=False)
        for z in zs[1:]:
            mb.box(a, e, yf - 0.006, yf, z - 0.018, z + 0.018, j, bottom=False)
        # 側面の目地と、南の側面の換気の口
        for sx in (xb0, xb1):
            sg = s if sx == xb1 else -s
            xx = s * sx
            for z in zs[1:3]:
                mb.box(xx, xx + sg * 0.004, yf, yw, z - 0.01, z + 0.01, blk_(), bottom=False)
        xx = s * xb1
        mb.box(xx, xx + s * 0.02, -73.5, -72.25, 7.35, 8.17, blk_())
        for k in range(7):
            mb.box(xx, xx + s * 0.05, -73.5, -72.25, 7.4 + 0.11 * k, 7.43 + 0.11 * k, M.get("dark_steel"))
    mb.build("main_back_stripes", c)


def blk_():
    return M.get("recess_dark")


def _guard(mb, pts, h, mat, pitch=0.12, hand=None):
    """縦の細い棒の手すり。pts は床の折れ線。hand を渡すと内側に丸い手すりを足す(その素材)。"""
    for p, q in zip(pts, pts[1:]):
        L = math.dist(p, q)
        if L < 0.02:
            continue
        mb.bar((p[0], p[1], p[2] + h), (q[0], q[1], q[2] + h), 0.045, 0.045, mat)
        mb.bar((p[0], p[1], p[2] + 0.1), (q[0], q[1], q[2] + 0.1), 0.03, 0.03, mat)
        n = max(1, int(round(math.hypot(q[0] - p[0], q[1] - p[1]) / pitch)))
        for i in range(n + 1):
            t = i / n
            x, y, z = (p[k] + (q[k] - p[k]) * t for k in range(3))
            w = 0.022 if i % 10 == 0 else 0.007
            mb.box(x - w, x + w, y - w, y + w, z + 0.08, z + h, mat)
        if hand:
            mb.cyl((p[0], p[1], p[2] + 0.82), (q[0], q[1], q[2] + 0.82), 0.02, hand, n=6)


def _stairs(c, K, s):
    """濃い灰色の鋼の外階段。写真 Facade_01 を拡大して、手すり・床・縦棒の下の端・下の梁の 4 本の折れ線を測った。
    縦棒は手すりから床の 0.8 m 下まで伸び、その下に別の梁(溝形鋼)が通る。床の縁には高さ 0.27 m の板。"""
    st, hand, und = M.get("stair_black"), M.get("rail_white"), M.get("stair_under")
    yo, yi = K["stair_y"], K["stair_yi"]
    mb = MB()

    def at(P, x):
        for (xa, za), (xb, zb) in zip(P, P[1:]):
            if min(xa, xb) - 1e-6 <= x <= max(xa, xb) + 1e-6:
                return za + (zb - za) * (x - xa) / (xb - xa) if abs(xb - xa) > 1e-9 else za
        return P[0][1] if abs(x - P[0][0]) < abs(x - P[-1][0]) else P[-1][1]
    for F in K["flights"]:
        fl, rail, scr, bm = ([(s * x, z) for (x, z) in F[k]] for k in ("floor", "rail", "screen", "beam"))
        for (xa, za), (xb, zb) in zip(fl, fl[1:]):
            a, e = sorted((xa, xb))
            if abs(zb - za) < 1e-6:                                      # 踊り場
                mb.box(a, e, yo + 0.05, yi - 0.05, za - 0.07, za, und)
                for y in (yo + 0.045, yi - 0.045):
                    mb.box(a, e, y - 0.012, y + 0.012, za - 0.20, za + 0.07, st)
            else:
                n = max(1, int(round(abs(zb - za) / 0.168)))
                for i in range(n):
                    x0, x1 = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n
                    z = za + (zb - za) * (i + 1) / n
                    mb.box(x0, x1, yo + 0.06, yi - 0.06, z - 0.05, z, und)
                    mb.box(x0 - 0.01, x0 + 0.01, yo + 0.06, yi - 0.06, z - 0.168, z - 0.04, und)
                for y in (yo + 0.045, yi - 0.045):
                    mb.bar((xa, y, za - 0.02), (xb, y, zb - 0.02), 0.024, 0.27, st)
        x, z = fl[0]
        mb.box(x - 0.012, x + 0.012, yo + 0.05, yi - 0.05, z - 0.20, z + 0.07, st)
        # 下の梁: 縦棒の下の端から、梁の下の線まで。両側に 1 本ずつ、内へ 0.2 m の下のつば
        xs = sorted({round(p[0], 4) for p in scr + bm} & {round(p[0], 4) for p in scr + bm})
        lo, hi = max(min(p[0] for p in scr), min(p[0] for p in bm)), min(max(p[0] for p in scr), max(p[0] for p in bm))
        xs = [lo] + [x for x in xs if lo < x < hi] + [hi]
        for y, sg in ((yo, 1), (yi, -1)):
            for x0, x1 in zip(xs, xs[1:]):
                a0, a1, b0, b1 = at(scr, x0), at(scr, x1), at(bm, x0), at(bm, x1)
                q = y + sg * 0.02
                for yy in (y, q):
                    mb.face(((x0, yy, b0), (x1, yy, b1), (x1, yy, a1), (x0, yy, a0)), st)
                mb.face(((x0, y, a0), (x1, y, a1), (x1, q, a1), (x0, q, a0)), st)
                mb.face(((x0, y, b0), (x0, y + sg * 0.20, b0), (x1, y + sg * 0.20, b1), (x1, y, b1)), st)
        for x in ((fl[0][0]), ) + ((fl[-1][0],) if fl[-1][1] < 10 else ()):                # 端の梁
            z0, z1 = at(bm, x), at(scr, x)
            sg = 1 if x == min(fl[0][0], fl[-1][0]) else -1
            mb.box(x, x + sg * 0.02, yo, yi, z0, z1, st)
            mb.box(x, x + sg * 0.22, yo, yi, z0, z0 + 0.012, st)
        # 手すりの縦棒の面
        for y, sg in ((yo, 1), (yi, -1)):
            for (xa, za), (xb, zb) in zip(rail, rail[1:]):
                mb.bar((xa, y, za), (xb, y, zb), 0.045, 0.012, st)
            x0, x1 = sorted((rail[0][0], rail[-1][0]))
            n = int(round((x1 - x0) / 0.118))
            for i in range(n + 1):
                x = x0 + (x1 - x0) * i / n
                w, t = (0.028, 0.008) if i % 10 == 0 else (0.0065, 0.0065)
                bot = at(scr, x) if y == yo else at(fl, x) - 0.2
                mb.box(x - t, x + t, y - w, y + w, bot, at(rail, x), st)
            for (xa, za), (xb, zb) in zip(fl, fl[1:]):                   # 白く光って見える握り棒
                mb.cyl((xa, y + sg * 0.09, za + 0.85), (xb, y + sg * 0.09, zb + 0.85), 0.018, hand, n=6)
        for k in ((0, -1) if fl[-1][1] < 10 else (0,)):
            x, zr = rail[k]
            mb.bar((x, yo, zr), (x, yi, zr), 0.045, 0.012, st)
            n = int(round((yi - yo) / 0.118))
            for i in range(n + 1):
                y = yo + (yi - yo) * i / n
                mb.box(x - 0.0065, x + 0.0065, y - 0.0065, y + 0.0065, at(scr, x), zr, st)
    mb.build("main_back_stairs_%s" % ("s" if s < 0 else "n"), c)


def _canopy(c, b, K):
    """1 階の細いひさし(白い縁)と、中央の車寄せ(平面は空中写真、高さは写真 B_03)。"""
    C = K["canopy"]
    dark, white = M.get("dark_steel"), M.get("white_paint")
    yw = K["wall_y"]
    zg = K["ground"]
    A = b["annex"]
    mb = MB()
    bx0, bx1 = C["box"]
    for (p, q) in ((-bx1, -bx0), (bx0, bx1)):                            # 張り出しをぐるりと囲む(写真 K03)
        mb.box(p, q, C["y"], yw + 0.3, C["z"], C["z"] + 0.12, dark)
        mb.box(p, q, C["y"] - 0.03, C["y"], C["z"] - 0.02, C["z"] + 0.14, white)
        for xx in ((p, q) if p > 0 else (q, p)):
            e = 0.03 if abs(xx) > 40 else 0.0
            if e:
                mb.box(min(xx, xx + e * (1 if xx > 0 else -1)), max(xx, xx + e * (1 if xx > 0 else -1)), C["y"] - 0.03, yw, C["z"] - 0.02, C["z"] + 0.14, white)
        mb.box(p, q, C["y"] + 0.10, yw, C["z"] + 0.14, C["z"] + 0.40, dark)
        n = int((q - p) / 0.6)
        for i in range(n + 1):
            x = p + (q - p) * i / n
            mb.bar((x, C["y"] + 0.02, C["z"] + 0.15), (x, (K["wall_mid"] if abs(x) < K["box"][0] else yw - 0.2) if abs(x) < K["box"][0] or abs(x) > K["box"][1] else K["box_y"], C["z"] + 0.42), 0.05, 0.1, dark)
    # 車寄せ: 濃い灰色の枠の屋根、角の太い柱 2 本、下に白い縁。先の半分は白いルーバー(空中写真の縞)
    x0, x1, y0, y1 = A["x0"], A["x1"], A["y0"], yw
    z0, z1 = C["porte_z"]
    mb.box(x0, x1, y0, y1, z0 + 0.12, z1 - 0.1, M.get("wall_grey"))
    for (p, q, u, v) in ((x0, x1, y0, y0 + 0.35), (x0, x0 + 0.35, y0, y1), (x1 - 0.35, x1, y0, y1)):
        mb.box(p, q, u, v, z0 + 0.1, z1, dark)
    mb.box(x0 - 0.03, x1 + 0.03, y0 - 0.03, y1, z0, z0 + 0.1, white)
    n = 9
    for i in range(n):
        x = x0 + 0.5 + (x1 - x0 - 1.0) * i / (n - 1)
        mb.box(x - 0.3, x + 0.3, y0 + 0.4, -81.4, z1 - 0.1, z1 + 0.05, white)
    for x in (x0 + 0.45, x1 - 0.45):
        mb.box(x - 0.3, x + 0.3, y0 + 0.1, y0 + 0.7, zg, z0, dark)
    mb.build("main_back_canopy", c)
