"""メインスタンドの裏(東の外): 白い波板の帯、縦じまの張り出し、窓の壁、外階段、ひさし、車寄せ。寸法は dimensions.json の main_building.back。

10 回目に写真 B_03(裏の運動場から)と Facade_01(南の端の真下から)のカメラを解き、2 枚の交わりで測った(±0.1〜0.2 m)。
北の半分は南の鏡映(写真 B_03 の遠い北の端で、張り出しの位置・縞の並び・階段の形が鏡映と合うのを確かめた)。
"""
import math

from mathutils import Vector

from . import config, layout, materials as M
from .roof import rim_curve
from .util import MB, coll, merge_by_distance, text_obj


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
    R = rim_curve(b, 60)[0]
    X, xe = b["x_gable"], K["band_edge"]
    rib, flat, j, rj, shade = M.get("band_metal"), M.get("roof_white"), M.get("joint_dark"), M.get("rim_joint"), M.get("rib_shade")
    # 屋根の裏へ回る下の唇から上の縁まで
    k0 = (R[2][1] - R[1][1]) / (R[2][0] - R[1][0])
    P = [(-73.94, R[2][1] + k0 * (-73.94 - R[2][0]))] + [(y, z) for (y, z) in R if y <= -74.19]      # 下の唇は、縁の下の線に沿って Y −73.94 まで回り込む(写真 Facade_01)
    a_, b_ = P[-2], P[-1]                                               # まっすぐな所も刻んで、継ぎ目を置けるようにする
    P = P[:-1] + [(a_[0] + (b_[0] - a_[0]) * k / 4, a_[1] + (b_[1] - a_[1]) * k / 4) for k in range(1, 5)]
    # 縦じまの張り出しの上では、帯は Z 14.96 で切れて、その下に白い縁が見える(写真 Facade_01)
    zq = K["band_cut"]
    kc = next(i for i, (y, z) in enumerate(P) if z > zq and y < -75.0)
    (ya, za), (yb, zb) = P[kc - 1], P[kc]
    P.insert(kc, (ya + (yb - ya) * (zq - za) / (zb - za), zq))
    q0, q1 = K["box"]
    boxed = lambda x: q0 < abs(x) < q1
    mb, sk = MB(), MB()
    for x0, x1 in ((-xe, -q1), (-q1, -q0), (-q0, q0), (q0, q1), (q1, xe)):
        for (y0, z0), (y1, z1) in list(zip(P, P[1:]))[kc if boxed((x0 + x1) / 2) else 0:]:
            sk.face(((x0, y0, z0), (x0, y1, z1), (x1, y1, z1), (x1, y0, z0))[::-1], rib)
    for s in (-1, 1):
        a, e = sorted((s * q0, s * q1))
        mb.box(a, e, P[kc][0], K["box_y"], zq, zq + 0.012, flat)
    for (y0, z0), (y1, z1) in zip(P, P[1:]):
        for s in (-1, 1):
            a, e = sorted((s * xe, s * X))
            sk.face(((a, y0 - 0.02, z0), (a, y1 - 0.02, z1), (e, y1 - 0.02, z1), (e, y0 - 0.02, z0))[::-1], flat)
            x = s * K["band_joint"]
            mb.face(((x - 0.016, y0 - 0.024, z0), (x - 0.016, y1 - 0.024, z1), (x + 0.016, y1 - 0.024, z1), (x + 0.016, y0 - 0.024, z0))[::-1], rj)
    merge_by_distance(sk.build("main_back_skin", c, smooth=True))
    for s in (-1, 1):                                                   # 平らな縁の横の継ぎ目(写真 Facade_01)と、波板との段
        for z in K["band_seams"]:
            for (y0, z0), (y1, z1) in zip(P, P[1:]):
                if min(z0, z1) <= z < max(z0, z1) and y0 < -75.0:
                    y = y0 + (y1 - y0) * (z - z0) / (z1 - z0)
                    a, e = sorted((s * (xe + 0.05), s * X))
                    ty, tz = (y1 - y0), (z1 - z0)
                    k = 0.007 / math.hypot(ty, tz)
                    mb.face(((a, y - ty * k - 0.026, z - tz * k), (a, y + ty * k - 0.026, z + tz * k), (e, y + ty * k - 0.026, z + tz * k), (e, y - ty * k - 0.026, z - tz * k))[::-1], flat)
                    break
    n = int(round(2 * xe / 0.415))
    N = []                                                              # 断面の外向き
    for i in range(len(P)):
        p, q = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        dy, dz = q[0] - p[0], q[1] - p[1]
        k = math.hypot(dy, dz)
        N.append((-dz / k, dy / k))
    h, w = 0.045, 0.014
    H = [0.008] + [h] * (len(P) - 1)                                    # 唇の先では溝の山が消える
    for i in range(n + 1):
        x = -xe + 2 * xe * i / n
        for k in range(kc if boxed(x) else 0, len(P) - 1):
            (y0, z0), (y1, z1), (a0, b0), (a1, b1) = P[k], P[k + 1], N[k], N[k + 1]
            o0, o1 = (y0 + a0 * H[k], z0 + b0 * H[k]), (y1 + a1 * H[k + 1], z1 + b1 * H[k + 1])
            mb.face(((x - w, *o0), (x - w, *o1), (x + w, *o1), (x + w, *o0))[::-1], rib)
            mb.face(((x - w, y0, z0), (x - w, y1, z1), (x - w, *o1), (x - w, *o0))[::-1], rib)
            mb.face(((x + w, y0, z0), (x + w, y1, z1), (x + w, *o1), (x + w, *o0)), rib)
            s0, s1 = (y0 + a0 * 0.003, z0 + b0 * 0.003), (y1 + a1 * 0.003, z1 + b1 * 0.003)      # 立ち上がりの付け根の影の線(写真 Facade_01 の拡大)
            mb.face(((x + w, *s0), (x + w, *s1), (x + w + 0.016, *s1), (x + w + 0.016, *s0))[::-1], shade)
    yt, zt = P[-1]                                                      # 上の縁の笠木
    mb.box(-xe, xe, yt - 0.05, yt + 0.70, zt - 0.05, zt - 0.01, flat)
    mb.box(-xe, xe, yt - 0.02, yt + 0.25, zt - 0.09, zt - 0.05, j)
    for s in (-1, 1):
        mb.box(s * xe, s * X, yt - 0.022, yt + 0.70, zt - 0.01, zt + 0.10, flat)
    # 小さな換気の口(写真 Facade_01・B_03)
    for x in K["vents"]:
        for s in (-1, 1):
            for z in (17.05, 15.63):
                y = min(P, key=lambda p: abs(p[1] - z))[0]
                mb.box(s * x - 0.52, s * x + 0.52, y - 0.09, y + 0.05, z, z + 0.035, M.get("roof_white"))
    # 帯の裏と、下の唇から壁までの天井。両端は壁が Z 15.66 まで上がり、その上に明るい灰色の面(写真 Facade_01)
    y0, z0 = P[0]
    zc, ze = K["soffit"], K["soffit_end"]
    dark = M.get("soffit_back")
    xb = K["box"][0]
    mb.box(-xe, xe, y0, y0 + 0.012, z0 - 0.012, z0 + 0.03, flat)
    mb.face(((-X + 0.3, y0 + 0.02, z0), (X - 0.3, y0 + 0.02, z0), (X - 0.3, y0 + 0.02, ze), (-X + 0.3, y0 + 0.02, ze)), M.get("soffit_end"))
    mb.face(((-xb, y0, zc), (-xb, K["wall_y"], zc), (xb, K["wall_y"], zc), (xb, y0, zc)), dark)
    for s in (-1, 1):
        a, e = sorted((s * xb, s * (X - 1.7)))
        mb.face(((a, y0, ze), (a, K["wall_y"], ze), (e, K["wall_y"], ze), (e, y0, ze)), M.get("soffit_end"))
    for i in range(-6, 7):                                              # 天井の下の鋼の梁
        x = 4.8 * i
        if abs(x) < xb:
            mb.box(x - 0.12, x + 0.12, y0 + 0.02, K["wall_y"], zc - 0.35, zc - 0.03, M.get("grey_steel"))
    for s in (-1, 1):                                                   # 縁の内側をふさぐ面
        r = [(s * (X - 1.75), y0 + 0.01, z0), (s * (X - 1.75), K["wall_y"], z0 - 0.5), (s * (X - 1.75), K["wall_y"], ze), (s * (X - 1.75), y0 + 0.01, ze)]
        mb.face(r if s < 0 else r[::-1], M.get("soffit_end"))
        for x in (62.12, 57.3, 52.4):
            mb.box(s * x - 0.15, s * x + 0.15, y0 + 0.03, K["wall_y"], 14.74, 14.76, M.get("dark_steel"))
            mb.box(s * x - 0.012, s * x + 0.012, y0 + 0.03, K["wall_y"], 14.76, ze, M.get("dark_steel"))
    mb.build("main_back_band", c)
    # 施設名(写真 2 枚の交わり: 上の行 X −60.3〜−52.45、高さ 1.04 m、下の行 X −60.72〜−52.24)
    T = K["text"]
    yz = lambda z: next(p[0] + (q[0] - p[0]) * (z - p[1]) / (q[1] - p[1]) for p, q in zip(P, P[1:]) if min(p[1], q[1]) <= z <= max(p[1], q[1]) and p[0] < -75.0)
    a = text_obj("sign_main_jp", "熊谷ラグビー場", 1.0, M.get("text_dark"), c, (0, 0, 0), (0, -1, 0), align="LEFT", jp=True, extrude=0.036)
    e = text_obj("sign_main_en", "Kumagaya Rugby Stadium", 0.62, M.get("text_dark"), c, (0, 0, 0), (0, -1, 0), align="LEFT", extrude=0.036, font=EN_FONT)
    for ob, (x0, x1, z0, z1), base in ((a, T["jp"], None), (e, T["en"], "K")):
        xs, zs = [v.co.x for v in ob.data.vertices], [v.co.y for v in ob.data.vertices]
        lo, hi = min(zs), max(zs)
        if base:                                                        # 英字は K の下の端と上の端で合わせる(g・y の下に出る分は含めない)
            w = min(xs) + (max(xs) - min(xs)) * 0.02
            k = [v.co.y for v in ob.data.vertices if v.co.x < w]
            lo, hi = min(k), max(k)
        sx, sz = (x1 - x0) / (max(xs) - min(xs)), (z1 - z0) / (hi - lo)
        from mathutils import Matrix
        # 文字は傾いた波板の面にじかに付く(写真 2 枚の交わりで、下の端が Y −76.1〜−76.2、上の端が −76.37)
        ya, yb_ = yz(z0), yz(z1)
        th = math.atan2(ya - yb_, z1 - z0)
        rot = Matrix.Rotation(th, 4, "X") @ ob.matrix_world.to_3x3().normalized().to_4x4()
        up = Vector((0.0, -math.sin(th), math.cos(th)))
        p0 = Vector((x0 - min(xs) * sx, ya - 0.036, z0)) - up * (lo * sz)
        ob.matrix_world = Matrix.Translation(p0) @ rot @ Matrix.Diagonal((sx, sz, 1, 1))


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
                mb.box(xx - 0.75, xx + 0.75, y - 0.014, y + 0.014, z1 - 0.20, z1 - 0.175, lights)


def _wall(c, b, K):
    """裏の壁(Y −71.95)。4.8 m の倍数の柱、2 階の吹きさらしの通路、3 階の窓。"""
    yw = K["wall_y"]
    zg = K["ground"]
    conc, dark, blk = M.get("concrete_light"), M.get("panel_dark"), M.get("recess_dark")
    eave = M.get("concrete_eave")                                       # 軒の奥。写真は暗い所を持ち上げる調子なので、少し光を足した同じコンクリート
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
    # 両端の 2 間(階段の所)。段の高さは写真 Facade_01 と B_03 の 2 枚で ±0.05 m にそろった
    ze = K["soffit_end"]
    wht = M.get("board_white")
    for s in (-1, 1):
        cx = [(s * p) for p in (62.4, 52.40)]
        a, e = sorted((s * 62.84, s * 61.54))
        yc = yw - 0.225                                                  # 角の柱は壁より 0.22 m 前
        mb.box(a, e, yc, -70.9, zg, 13.9, conc)                          # 角の柱
        for z in (9.34, 7.84, 4.29):
            mb.box(a, e, yc - 0.004, yc, z - 0.008, z + 0.008, j, bottom=False)
        mb.box(a, e, yc, -70.9, 13.9, ze, eave)
        mb.box(a, e, yc - 0.004, yc, 13.892, 13.908, j, bottom=False)
        mb.box(cx[1] - 0.52, cx[1] + 0.52, yw - 0.003, yw + 0.95, zg, 13.9, conc)
        mb.box(cx[1] - 0.52, cx[1] + 0.52, yw - 0.003, yw + 0.95, 13.9, ze, eave)
        for q in (cx[1] - 0.52, cx[1] + 0.52):
            mb.box(q - 0.009, q + 0.009, yw - 0.005, yw, zg, L["sill"], j, bottom=False)
        for (p, q) in ((61.54, 52.92), (51.88, xb1)):
            x0, x1 = sorted((s * p, s * q))
            wide = p > 60
            mb.box(x0, x1, yw + 0.04, yw + 0.10, zg, 2.85, M.get("shutter_black") if wide else dark)      # 1 階: 広い間は黒いシャッター、狭い間は青みの灰色の板(写真 B_03 の拡大)
            if wide:
                for k in range(1, 37):
                    mb.box(x0, x1, yw + 0.034, yw + 0.04, zg + 0.12 * k, zg + 0.12 * k + 0.012, blk, bottom=False)
            mb.box(x0, x1, yw, yw + 0.42, L["dark_top_end"], L["sill"], conc)
            mb.box(x0, x1, yw + 0.02, yw + 0.42, L["beam"], L["sill3"], conc)
            mb.box(x0, x1, yw + 0.10, yw + 0.42, 7.86, L["beam"], blk)      # 腰壁の下の影の溝、白い板、その下の白い桟
            mb.box(x0, x1, yw + 0.03, yw + 0.40, 7.60, 7.86, wht)
            mb.box(x0, x1, yw + 0.01, yw + 0.16, L["head"], 7.58, wht)
            mb.box(x0, x1, yw + 0.03, yw + 0.42, L["head3"], 13.87, eave)   # 3 階の開口の上の梁、影の溝、その上の壁
            mb.box(x0, x1, yw + 0.12, yw + 0.42, 13.87, 14.02, blk)
            mb.box(x0, x1, yw + 0.03, yw + 0.42, 14.02, ze, eave)
            mb.box(x0, x1, yw + 0.026, yw + 0.03, 15.345, 15.36, j, bottom=False)
            mb.box(x0, x1, yw - 0.004, yw, 4.374, 4.39, j, bottom=False)
            J = (57.93, 56.48) if wide else ()
            for xj in J:                                                # 板の縦の継ぎ目(写真 Facade_01)
                mb.box(s * xj - 0.009, s * xj + 0.009, yw - 0.004, yw, L["dark_top_end"], 4.38, j, bottom=False)
                mb.box(s * xj - 0.009, s * xj + 0.009, yw + 0.016, yw + 0.02, L["beam"], L["sill3"], j, bottom=False)
                mb.box(s * xj - 0.008, s * xj + 0.008, yw + 0.026, yw + 0.03, 7.60, 7.86, j, bottom=False)
            for (u, v) in (((61.54, 57.93), (56.48, 52.92)) if wide else ((51.88, 48.15),)):
                u, v = sorted((s * u, s * v))
                mb.box(u, v, yw + 0.016, yw + 0.02, 9.335, 9.35, j, bottom=False)
            for xj in ((59.84, 58.4, 56.6, 54.8) if wide else (50.2,)):
                mb.box(s * xj - 0.007, s * xj + 0.007, yw + 0.026, yw + 0.03, 14.02, ze, j, bottom=False)
            ga, ge = sorted((s * (p - 0.1), s * (q + 0.08)))
            _guard(mb, [(ga, yw + 0.10, L["sill3"]), (ge, yw + 0.10, L["sill3"])], 1.02, M.get("stair_black"), pitch=0.122)
        # 中は 2 間続き。2 階は細い桟の暗い天井に長い灯りが 5 列、3 階は明るい天井と暗い奥の壁(Y −67.5)
        x0, x1 = sorted((s * 61.5, s * 48.35))
        mb.box(min(s * 48.35, s * 48.15), max(s * 48.35, s * 48.15), yw + 0.02, yw + 0.4, L["sill"], ze, conc)
        _room(mb, x0, x1, yw + 0.42, -65.0, L["floor2"], 7.52, M.get("room_wall"), M.get("room_ceiling"), M.get("concrete_floor"))
        y = yw + 0.5
        while y < -65.1:
            mb.box(x0, x1, y, y + 0.03, 7.44, 7.50, M.get("room_slat"), bottom=True)
            y += 0.12
        for dy, xe_ in ((0.55, 55.56), (1.0, 57.81), (2.7, 55.92), (4.5, 56.0), (5.4, 57.16)):
            for k in range(-2, 4):
                q = xe_ - 4.08 * k
                u, v = max(48.5, q), min(61.3, q + 2.2)
                if v - u > 0.4:
                    u, v = sorted((s * u, s * v))
                    mb.box(u, v, yw + dy - 0.03, yw + dy + 0.03, 7.18, 7.23, lamp)
        mb.box(s * 50.05 - 0.1, s * 50.05 + 0.1, -65.2, -65.0, L["floor2"], 7.5, M.get("lounge_grey"))
        _room(mb, x0, x1, yw + 0.42, -67.5, L["floor3"], 13.62, M.get("lounge_grey"), M.get("ceiling_light"), M.get("concrete_floor"))
        for poly in (((55.4, 9.3), (52.58, 13.6), (51.4, 13.6), (51.35, 9.3)), ((49.95, 9.3), (49.95, 13.6), (48.4, 13.6), (48.4, 9.3))):
            r = [(s * x, -67.52, z) for (x, z) in poly]
            mb.face(r[::-1] if s > 0 else r, M.get("room_wall"))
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
    _room(mb, x0, x1, ym + 0.4, -65.5, L["floor2"], L["head_mid"] + 0.12, M.get("room_wall"), M.get("room_ceiling"), M.get("concrete_floor"), M.emissive("room_lamp", (1.0, 0.95, 0.85, 1.0), 0.5, 9.0, base=(0.8, 0.8, 0.78, 1.0)))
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
    """濃い灰色の鋼の外階段。写真 Facade_01 の拡大と B_03 の交わりで測り直した(±0.05 m)。
    外の手すりの面(Y −73.94)は、上の線も下の線も踊り場で折れずにまっすぐ。縦棒は 0.115 m おき、支柱は 1.04 m おき。床の縁は高さ 0.30 m の板。
    段を受けるのは手すりより 0.64 m 奥の H 形の梁(Y −73.3〜−73.02)と、壁ぎわのもう 1 本。梁には踊り場の端と段の途中に補強の板が入る。"""
    st, plate, hand, und = M.get("stair_black"), M.get("stair_plate"), M.get("rail_white"), M.get("stair_under")
    yo, yi = K["stair_y"], K["stair_yi"]
    mb = MB()

    def at(P, x):
        for (xa, za), (xb, zb) in zip(P, P[1:]):
            if min(xa, xb) - 1e-6 <= x <= max(xa, xb) + 1e-6:
                return za + (zb - za) * (x - xa) / (xb - xa) if abs(xb - xa) > 1e-9 else za
        return P[0][1] if abs(x - P[0][0]) < abs(x - P[-1][0]) else P[-1][1]
    for F in K["flights"]:
        fl, rail, scr, bm = ([(s * x, z) for (x, z) in F[k]] for k in ("floor", "rail", "screen", "beam"))
        top = fl[-1][1] < 10                                            # 上の端に踊り場があるか(上の階段は帯の裏へ消える)
        ka, kb = yo + 0.02, yi - 0.02                                   # 床の縁の板の外の面
        for (xa, za), (xb, zb) in zip(fl, fl[1:]):
            a, e = sorted((xa, xb))
            if abs(zb - za) < 1e-6:                                      # 踊り場
                mb.box(a, e, ka, kb, za - 0.07, za, und)
                for y in (ka, kb):
                    mb.box(a, e, y - 0.006, y + 0.006, za - 0.30, za + 0.005, plate)
            else:
                n = max(1, int(round(abs(zb - za) / 0.168)))
                for i in range(n):
                    x0, x1 = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n
                    z = za + (zb - za) * i / n                           # 段は縁の板の上の線より下に収まる
                    mb.box(x0, x1, ka + 0.01, kb - 0.01, z - 0.05, z, und)
                    mb.box(x0 - 0.01, x0 + 0.01, ka + 0.01, kb - 0.01, z - 0.12, z - 0.04, und)
                for y in (ka, kb):
                    for yy in (y - 0.006, y + 0.006):
                        q = ((xa, yy, za - 0.30), (xb, yy, zb - 0.30), (xb, yy, zb + 0.005), (xa, yy, za + 0.005))
                        mb.face(q if (yy < y) == (s < 0) else q[::-1], plate)
                    mb.face(((xa, y - 0.006, za - 0.30), (xa, y + 0.006, za - 0.30), (xb, y + 0.006, zb - 0.30), (xb, y - 0.006, zb - 0.30)), plate)
        for x, z in ((fl[0],) + ((fl[-1],) if top else ())):              # 端の縁の板
            mb.box(x - 0.006, x + 0.006, ka, kb, z - 0.30, z + 0.005, plate)
        # H 形の梁 2 本: 下のつば(幅 0.28 m)、腹板、補強の板
        ups = [i for i in range(len(bm) - 1) if abs(bm[i][1] - bm[i + 1][1]) > 0.1]
        for yf in (-73.30, -71.87):
            yw_ = yf + 0.14
            for (xa, za), (xb, zb) in zip(bm, bm[1:]):
                up = 0.20 if abs(zb - za) > 0.1 else 0.075
                for t in (0.0, 0.016):
                    q = ((xa, yf, za + t), (xb, yf, zb + t), (xb, yf + 0.28, zb + t), (xa, yf + 0.28, za + t))
                    mb.face(q if (t > 0) == (s < 0) else q[::-1], plate)
                mb.face(((xa, yf, za), (xb, yf, zb), (xb, yf, zb + 0.016), (xa, yf, za + 0.016)), plate)
                n = 8                                                   # 腹板の上の端は床の下の面まで
                for i in range(n):
                    x0, x1 = xa + (xb - xa) * i / n, xa + (xb - xa) * (i + 1) / n
                    z0, z1 = za + (zb - za) * i / n, za + (zb - za) * (i + 1) / n
                    mb.face(((x0, yw_, z0), (x1, yw_, z1), (x1, yw_, at(fl, x1) - up), (x0, yw_, at(fl, x0) - up)), plate)
            for i in ups:                                               # 段の途中の補強は梁に直角
                (xa, za), (xb, zb) = bm[i], bm[i + 1]
                L = math.hypot(xb - xa, zb - za)
                ux, uz = (xb - xa) / L, (zb - za) / L
                m = 0.43 if i < 2 else 0.56
                px, pz = xa + (xb - xa) * m, za + (zb - za) * m
                d = 0.52
                for t in (-0.007, 0.007):
                    q = [(px + ux * t, yf, pz + uz * t), (px + ux * t, yw_, pz + uz * t), (px + ux * t - uz * d, yw_, pz + uz * t + abs(ux) * d), (px + ux * t - uz * d, yf, pz + uz * t + abs(ux) * d)]
                    if s > 0:
                        q = [(px + ux * t, yf, pz + uz * t), (px + ux * t, yw_, pz + uz * t), (px + ux * t + uz * d, yw_, pz + uz * t + abs(ux) * d), (px + ux * t + uz * d, yf, pz + uz * t + abs(ux) * d)]
                    mb.face(q, st)
            for k, (x, z) in enumerate(bm):
                if k in (0, len(bm) - 1) and not (k == 0 or top):
                    continue
                mb.box(x - 0.008, x + 0.008, yf, yw_, z, at(fl, x) - 0.08, st)
        # 外の手すり: 支柱と縦棒(薄い平たい棒を面に直角に)。上下の線はまっすぐ
        kink = sorted((abs(p[0]) for p in fl[1:-1] if 1.0 < abs(p[0]) - 50.0 < 8.0))
        k0, k1 = kink[0], kink[1]                                       # 途中の踊り場の両端(X の小さい方・大きい方)
        lo, hi = abs(rail[-1][0]), abs(rail[0][0])
        n = max(1, int(round((hi - k1) / 1.04)))
        posts = [k1 + (hi - k1) * i / n for i in range(n + 1)] + [k0]
        n = max(1, int(round((k0 - lo) / 1.04)))
        posts = sorted(set(posts + [k0 - (k0 - lo) * i / n for i in range(1, n + 1)]))
        for y, sg in ((yo, 1), (yi, -1)):
            line = rail if y == yo else [(x, at(fl, x) + 0.98) for (x, z) in fl if abs(x) >= lo - 0.01] + ([] if top else [(rail[-1][0], at(fl, rail[-1][0]) + 0.98)])
            low = scr if y == yo else [(x, z - 0.28) for (x, z) in fl]
            for (xa, za), (xb, zb) in zip(line, line[1:]):
                mb.bar((xa, y, za), (xb, y, zb), 0.050, 0.012, st)
            if y == yo:
                xs = [p for p in scr if abs(p[0]) >= lo - 0.01] + ([] if top else [(rail[-1][0], at(scr, rail[-1][0]))])
                for (xa, za), (xb, zb) in zip(xs, xs[1:]):
                    mb.bar((xa, y, za), (xb, y, zb), 0.050, 0.012, st)
            for p, q in zip(posts, posts[1:]):
                m = max(1, int(round((q - p) / 0.115)))
                for i in range(m + (1 if q == posts[-1] else 0)):
                    x = s * (p + (q - p) * i / m)
                    w, t = (0.032, 0.009) if i in (0, m) else (0.025, 0.0045)
                    z0, z1 = at(low, x), at(line, x)
                    if y == yo and not top:                              # 帯の下の唇の所から上は隠れる(唇から突き出さないよう切る)
                        z1 = min(z1, 14.11)
                    if z1 - z0 > 0.02:
                        mb.box(x - t, x + t, y - w, y + w, z0, z1, st)
            for (xa, za), (xb, zb) in zip(fl, fl[1:]):                   # 白く光って見える握り棒
                mb.cyl((xa, y + sg * 0.09, za + 0.84), (xb, y + sg * 0.09, zb + 0.84), 0.018, hand, n=6)
            for p in posts:                                             # 握り棒の受け
                x = s * p
                mb.cyl((x, y, at(fl, x) + 0.76), (x, y + sg * 0.09, at(fl, x) + 0.82), 0.007, st, n=5)
        for k in ((0, -1) if top else (0,)):                              # 踊り場の端の手すり
            x, zr = rail[k]
            mb.bar((x, yo, zr), (x, yi, zr), 0.050, 0.012, st)
            mb.bar((x, yo, at(scr, x)), (x, yi, at(scr, x)), 0.050, 0.012, st)
            n = int(round((yi - yo) / 0.115))
            for i in range(n + 1):
                y = yo + (yi - yo) * i / n
                mb.box(x - 0.025, x + 0.025, y - 0.0045, y + 0.0045, at(scr, x), zr, st)
            q = x - (0.09 if x > fl[len(fl) // 2][0] else -0.09)
            mb.cyl((q, yo + 0.09, fl[k][1] + 0.84), (q, yi - 0.09, fl[k][1] + 0.84), 0.018, hand, n=6)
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
    # 張り出しの脇の壁ぎわ(X 49.4〜52.9)まで、浅いひさしが続く(写真 B_03 の左の端)
    for s in (-1, 1):
        a, e = sorted((s * bx1, s * C["x"]))
        mb.box(a, e, yw - 0.62, yw, C["z"], C["z"] + 0.12, dark)
        mb.box(a, e, yw - 0.65, yw - 0.62, C["z"] - 0.02, C["z"] + 0.14, white)
        q = s * C["x"]
        mb.box(min(q, q + s * 0.03), max(q, q + s * 0.03), yw - 0.65, yw, C["z"] - 0.02, C["z"] + 0.14, white)
        mb.box(a, e, yw - 0.5, yw, C["z"] + 0.14, C["z"] + 0.52, dark)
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
