"""メインスタンド(東)の上: 貴賓室の階、上の階の段と記者の机、その後ろの部屋、柱、妻のガラスの下の壁。寸法は dimensions.json の main_building。

10 回目に、写真 K01(真正面)・EE(南から)・K03(外の南)・K04 を同時に解いたカメラの交わりで測って作り直した(±0.1〜0.2 m)。
柱・梁は 4.8 m の倍数の線に乗る。大屋根と妻は roof.py、記者席の箱は press.py、裏の外装は exterior.py。
座標は世界座標(Y が負の側。南は X が負)。
"""
import math

from . import config, layout, materials as M
from .details import tube_rail
from .util import MB, coll, text_obj


def B():
    return config.load()["main_building"]


def build():
    c = coll("main")
    _vip(c)
    _slab_upper(c)
    _lounge(c)
    _ends(c)


def treads():
    """上の階の踏み面 [(前の Y, 後ろの Y, z)]。1 段目は手すり壁の裏から。"""
    b = B()
    U, S = b["upper"], b["slab"]
    out = [(S["y"] - 0.2, U["y0"], U["z0"])]
    y = U["y0"]
    for i in range(1, U["rows"]):
        out.append((y, y - U["tread"], U["z0"] + U["riser"] * i))
        y -= U["tread"]
    return out


def upper_list():
    """上の階の席 [seats.seat_list と同じ形の dict]。局所座標はメインスタンド(u = −X、d = −44.1 − Y)。blk は u の小さい順。"""
    U = B()["upper"]
    y0 = layout.stand("east")["wall"]
    out = []
    for r, (_, yb, z) in enumerate(treads()):
        for k, (x0, x1) in enumerate(sorted(U["blocks"], key=lambda b: -b[1])):
            n = int(round((x1 - x0) / 0.479))
            p = (x1 - x0) / n
            for i in range(n):
                out.append(dict(seg=9, row=r, blk=k, col=i, n=n, u=-x1 + (i + 0.5) * p, d=y0 - yb, z=z, vip=False))
    return out


def terrace_list():
    """貴賓室の階の北の、柱の間の席(2 列。写真 K01 で前 13 席・後ろ 8 席)。"""
    V = B()["vip"]
    y0 = layout.stand("east")["wall"]
    out = []
    for k, (x0, x1) in enumerate(V["bays"]):
        for r, (n, y, z) in enumerate(((13, -62.05, V["floor"]), (8, -62.95, V["floor"] + 0.47))):
            p = 0.56
            m = (x0 + x1) / 2
            for i in range(n):
                g = 0.0 if n == 13 else (0.3 if i >= n / 2 else -0.3)
                out.append(dict(seg=8, row=r, blk=k, col=i, n=n, u=-m + (i - (n - 1) / 2) * p + g, d=y0 - y, z=z, vip=False))
    return out


def _pillars(mb, z0, z1, y=None):
    P = B()["pillars"]
    ya, yb = y or P["y"]
    for x in P["xs"]:
        for s in (-1, 1):
            mb.box(s * x - P["w"] / 2, s * x + P["w"] / 2, ya, yb, z0, z1, M.get("concrete_light"))


def _panel_rail(mb, x0, x1, y, z0, z1, glass=True):
    """ガラスの手すり(写真 EE): 約 1.2 m おきの細い柱、上の丸い棒、その下の細い棒、ガラス。"""
    alu = M.get("aluminium")
    mb.cyl((x0, y, z1), (x1, y, z1), 0.03, alu, n=8)
    mb.box(x0, x1, y - 0.015, y + 0.015, z1 - 0.13, z1 - 0.10, alu)
    n = max(1, int(round((x1 - x0) / 1.2)))
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        mb.box(x - 0.02, x + 0.02, y - 0.03, y + 0.03, z0, z1, alu)
    if glass:
        mb.face(((x0, y + 0.02, z0 + 0.02), (x1, y + 0.02, z0 + 0.02), (x1, y + 0.02, z1 - 0.14), (x0, y + 0.02, z1 - 0.14))[::-1], M.get("glass_rail"))


def _vip(c):
    """貴賓室の階: 前の斜めの壁、テラスの床、手すり、奥の暗いガラス。"""
    b = B()
    V, S = b["vip"], b["slab"]
    conc, cop, floor = M.get("concrete_light"), M.get("coping"), M.get("concrete_floor")
    glass, dark = M.get("glass_vip"), M.get("frame_dark")
    ya, yb = V["wall_y"]
    za, zb = V["wall_z"]
    zf, zs = V["floor"], S["z0"]
    xS, xN = max(-62.9, -b["x_wall"]), V["x_north"]                          # 妻の壁(X −62.95)より外へ出さない
    mb = MB()
    gaps = [(g - V["gap_w"] / 2, g + V["gap_w"] / 2) for g in V["gaps"]]
    # 前の壁: 下の段の後ろから外へ倒れて上る。上の幅は 0.2 m
    for (x0, x1) in layout.subtract(xS, xN, gaps):
        mb.face(((x1, ya, za - 0.3), (x0, ya, za - 0.3), (x0, ya, za + 0.33), (x1, ya, za + 0.33)), conc)
        mb.face(((x1, ya, za + 0.33), (x0, ya, za + 0.33), (x0, yb, zb), (x1, yb, zb)), conc)
        mb.face(((x1, yb, zb), (x0, yb, zb), (x0, yb - 0.2, zb), (x1, yb - 0.2, zb)), cop)
        mb.face(((x0, yb - 0.2, zf), (x1, yb - 0.2, zf), (x1, yb - 0.2, zb), (x0, yb - 0.2, zb))[::-1], conc)
        for x, f in ((x0, 1), (x1, -1)):
            q = [(x, ya, za - 0.3), (x, ya, za + 0.33), (x, yb, zb), (x, yb - 0.2, zb), (x, yb - 0.2, za - 0.3)]
            mb.face(q[::f], conc)
    for (x0, x1) in gaps:                                               # 縦通路の続き: 床へ上る 2 段と、黒い枠の戸、白い札
        mb.box(x0, x1, ya, ya - 0.4, za - 0.3, za + 0.42, conc)
        mb.box(x0, x1, ya - 0.4, yb - 0.2, za - 0.3, zf, conc)
        mb.box(x0 + 0.05, x1 - 0.05, yb - 0.24, yb - 0.2, zf + 0.05, V["rail_z"] - 0.05, M.get("frame_dark"))
        mb.box(x0 + 0.25, x1 - 0.3, yb - 0.2, yb - 0.19, zf + 0.72, zf + 1.0, M.get("sign_white"))
    # 床、天井は上の床板。北の席のある所は奥が 0.47 m 高い
    mb.box(xS, xN, V["glass_y"] - 0.3, yb - 0.2, zf - 0.3, zf, floor)
    for (x0, x1) in V["bays"]:
        mb.box(x0 - 0.2, x1 + 0.2, V["glass_y"], -62.1, zf, zf + 0.47, floor)
        n = 12
        for i in range(n):                                              # 席の間の黒い小さな台
            x = x0 + (x1 - x0) * (i + 0.5) / n
            mb.box(x - 0.02, x + 0.02, -62.0, -61.7, zf + 0.2, zf + 0.5, dark)
    x0, x1 = V["rail_glass"]
    for (p, q) in layout.subtract(x0, x1, [(a - 0.08, e + 0.08) for a, e in gaps]):
        _panel_rail(mb, p, q, yb - 0.1, zb + 0.08, V["rail_z"])
    p, q = V["rail_bar"]
    _panel_rail(mb, p, q, yb - 0.1, zb, V["rail_z"], glass=False)
    # 南の端のガラスの手すりは、柱の裏へ折れる(写真 EE)
    mb.box(-b["x_wall"] - 0.02, -b["x_wall"] + 0.02, yb - 0.1, -62.5, zb + 0.08, V["rail_z"], M.get("glass_rail"))
    # 奥のガラス(暗く、向かいのスタンドが映る)と方立、真ん中の扉
    yg = V["glass_y"]
    mb.face(((-53.6, yg, zf), (V["x_north"], yg, zf), (V["x_north"], yg, zs), (-53.6, yg, zs))[::-1], glass)
    x = -53.6
    while x < V["x_north"]:
        mb.box(x - 0.03, x + 0.03, yg, yg + 0.06, zf, zs, dark)
        x += 1.2
    mb.box(-53.6, V["x_north"], yg, yg + 0.05, zs - 0.12, zs, dark)
    mb.box(-6.7, -5.6, yg + 0.05, yg + 0.3, zf, zs, M.get("wall_grey"))
    mb.box(-6.5, -5.8, yg + 0.3, yg + 0.32, zf + 0.1, zf + 2.2, glass)
    # 南の端: 階段の口(奥に外の光)、明るい縦のルーバー、灰色の壁。北の端: 町が見える抜けと、ルーバーのガラス(写真 K01)
    zN = 9.33                                                           # 北の奥の床(段の一番上)
    for (x0, x1, m, z) in ((-57.6, -53.6, "wall_dark", zf), (-59.9, -57.6, "glass_vip", zf), (-62.9, -61.3, "wall_grey", zf),
                           (43.9, 52.1, "glass_vip", zN), (56.4, 59.6, "glass_vip", zN), (59.6, 61.7, "glass_teal", zN)):
        mb.face(((x0, yg, z), (x1, yg, z), (x1, yg, zs), (x0, yg, zs))[::-1], M.get(m))
        mb.box(max(x0 - 0.05, -62.85), x0 + 0.05, yg, yg + 0.08, z, zs, dark)       # 妻の壁(X −62.95)から出さない
    for (x0, x1) in ((-60.07, -59.87), (-60.69, -60.5), (-61.26, -61.05)):
        mb.box(x0, x1, yg - 0.1, yg + 0.1, zf, zs, M.get("white_paint"))
    for i in range(7):
        x = 59.75 + 0.3 * i
        mb.box(x, x + 0.1, yg, yg + 0.12, zN, zs, M.get("fin_teal"))
    mb.box(43.9, 63.4, yg - 3.0, -62.8, zN - 0.4, zN, floor)             # 北の奥の床
    mb.box(43.9, 51.1, -62.8, -62.05, zN - 0.8, zN - 0.38, floor)
    # 階段の影(外へ下りる踏み板)
    for sg, z in ((-1, zf), (1, zN)):
        for i in range(9):
            xx = sg * (53.8 + 0.28 * i)
            mb.box(xx - 0.15, xx + 0.15, yg - 2.2, yg - 1.0, z + 0.25 * i, z + 0.25 * i + 0.06, dark)
    _pillars(mb, zf - 0.6, zs)
    mb.build("main_vip", c)


def _slab_upper(c):
    """上の階: 前へ張り出す床板の縁、段、縦通路、記者の机、手すり。"""
    b = B()
    U, S = b["upper"], b["slab"]
    conc, cop, stp = M.get("concrete_light"), M.get("coping"), M.get("concrete_step")
    alu = M.get("aluminium")
    xd = b["x_deck"]
    ys = S["y"]
    mb = MB()
    # 縁(手すり壁)と、9.6 m おきの目地、床板の裏
    mb.box(-xd, xd, ys - 0.2, ys, S["z0"], S["z1"], conc)
    mb.box(-xd, xd, ys - 0.22, ys + 0.015, S["z1"] - 0.05, S["z1"] + 0.005, cop)
    for i in range(-12, 13):
        x = 4.8 * i
        mb.box(x - 0.01, x + 0.01, ys, ys + 0.004, S["z0"], S["z1"] - 0.05, M.get("joint_dark"), bottom=False)
    mb.face(((-xd, ys, S["z0"]), (-xd, -65.0, S["z0"]), (xd, -65.0, S["z0"]), (xd, ys, S["z0"])), conc)
    mb.box(-xd, xd, ys - 0.5, ys - 0.45, S["z0"] - 0.02, S["z0"], M.get("joint_dark"))
    # 段
    T = treads()
    zp = None
    for (y0, y1, z) in T + [(T[-1][1], -67.4, U["floor"])]:
        if zp is not None:
            mb.face(((xd, y0, zp), (-xd, y0, zp), (-xd, y0, z), (xd, y0, z)), stp)
        mb.face(((-xd, y0, z), (-xd, y1, z), (xd, y1, z), (xd, y0, z))[::-1], stp)
        zp = z
    # 縦通路の段(段の半分の高さ)と、列の端の丸い手すり
    bl = sorted(U["blocks"])
    lanes = [((p[1] + 0.02), (q[0] - 0.02)) for p, q in zip(bl, bl[1:]) if q[0] - p[1] < 2.0]
    for (x0, x1) in lanes + [(p + 0.1, q - 0.1) for p, q in U["stairs"]] + [(9.55, 11.15), (-11.5, -9.9)]:
        for (y0, y1, z) in T:
            if (y0, y1, z) != T[0] or True:
                mb.box(x0, x1, y1, y1 + 0.33, z, z + U["riser"] / 2, conc)
    for (x0, x1) in lanes:
        for i, (y0, y1, z) in enumerate(T):
            if i % 2 == 0:
                continue
            x = x1 + 0.03
            pts = [(x, y1 + 0.62, z), (x, y1 + 0.62, z + 0.85), (x, y1 + 0.5, z + 0.95), (x, y1 + 0.1, z + 1.05), (x, y1 + 0.02, z + 0.95), (x, y1 + 0.02, z)]
            for p, q in zip(pts, pts[1:]):
                mb.cyl(p, q, 0.02, alu, n=6)
    # 真ん中の区画の両脇の階段の長い手すり(写真 K01・EE)
    for (p, q) in U["stairs"]:
        for x in (p, (p + q) / 2, q):
            a, e = (x, T[0][1] + 0.6, T[0][2]), (x, T[-1][1] - 0.1, U["floor"])
            for h in (0.95, 0.55):
                mb.cyl((a[0], a[1], a[2] + h), (e[0], e[1], e[2] + h), 0.022, alu, n=6)
            for i in range(4):
                s = i / 3
                y, z = a[1] + (e[1] - a[1]) * s, a[2] + (e[2] - a[2]) * s
                mb.cyl((x, y, z), (x, y, z + 0.95), 0.02, alu, n=6)
    # 手すり壁の上の細い手すり
    for zz in (0.16, 0.34):
        mb.cyl((-xd, ys - 0.1, S["z1"] + zz), (xd, ys - 0.1, S["z1"] + zz), 0.018, alu, n=6)
    n = int(2 * xd / 2.4)
    for i in range(n + 1):
        x = -xd + 2 * xd * i / n
        mb.cyl((x, ys - 0.1, S["z1"]), (x, ys - 0.1, S["z1"] + 0.34), 0.016, alu, n=6)
    # 記者の机: 白い前板と天板、黒い足、黒い椅子
    white, blk = M.get("white_paint"), M.get("cup_black")
    for r, (y, zt) in enumerate(zip(U["desk_y"], U["desk_top"])):
        for (x0, x1) in (U["desk0"] if r == 0 else U["desks"]):
            zb = U["z0"] + 2 * U["riser"] * r
            mb.box(x0, x1, y - 0.03, y, zb + 0.02, zt, white)
            mb.box(x0, x1, y - 0.5, y + 0.02, zt - 0.03, zt, white)
            m = int((x1 - x0) / 0.62)
            for i in range(m):
                x = x0 + 0.4 + i * (x1 - x0 - 0.8) / max(1, m - 1)
                mb.box(x - 0.2, x + 0.2, y - 1.0, y - 0.96, zb + 0.42, zb + 0.78, blk)
                mb.box(x - 0.2, x + 0.2, y - 0.98, y - 0.62, zb + 0.40, zb + 0.44, blk)
            for x in (x0 + 0.02, x1 - 0.02):
                mb.box(x - 0.02, x + 0.02, y - 0.5, y, zb, zt, blk)
    # 段の下をふさぐ箱と、段の端の側面
    for s in (-1, 1):
        q = [(s * xd, ys, S["z0"]), (s * xd, ys, S["z1"])] + [(s * xd, y, z) for (y0, y1, z) in T for y in (y0, y1)] + [(s * xd, T[-1][1], U["floor"]), (s * xd, -67.4, U["floor"]), (s * xd, -67.4, S["z0"])]
        mb.face(q if s < 0 else q[::-1], conc)
    mb.build("main_upper", c)


def _lounge(c):
    """上の階の後ろ: 真ん中は窓の並ぶ壁、両側は柱の間が開いた奥行 4 m の席(写真 K01・EE)。上に明るい帯、黒い鋼の梁、空の抜ける隙間。"""
    b = B()
    L, U, K = b["lounge"], b["upper"], b["clerestory"]
    conc = M.get("concrete_light")
    dark, frame = M.get("dark_steel"), M.get("frame_dark")
    glass = M.emissive("lounge_glass", (1.0, 0.86, 0.66, 1.0), 0.0, 2.2, base=(0.035, 0.05, 0.05, 1.0))
    y = L["y"]
    zf, zs, zh = U["floor"], L["sill"], L["head"]
    xw = b["x_wall"]
    xa, xb = L["bays"][0][1], L["bays"][1][0]
    mb = MB()
    # 帯と梁
    mb.box(-xw, xw, y - 0.5, y, zh, L["beam"], conc)
    mb.box(-xw, xw, y - 0.45, y + 0.12, L["beam"], L["steel"], dark)
    # 真ん中の壁(窓と扉を除いた所)
    W, D = L["windows"], L["doors"]
    cuts = [tuple(w) for w in W] + [tuple(d) for d in D]
    for (p, q) in layout.subtract(xa, xb, cuts):
        mb.box(p, q, y - 0.4, y, 14.0, zh, conc)
    for (p, q) in W:
        mb.box(p, q, y - 0.4, y, 14.0, zs, conc)
        mb.face(((q, y - 0.12, zs), (p, y - 0.12, zs), (p, y - 0.12, zh), (q, y - 0.12, zh)), glass)
        for (a, e, u, v) in ((p, q, zs, zs + 0.05), (p, q, zh - 0.05, zh), (p, p + 0.05, zs, zh), (q - 0.05, q, zs, zh)):
            mb.box(a, e, y - 0.12, y - 0.05, u, v, frame)
        n = int((q - p) // 3.4)
        for i in range(1, n):
            x = p + (q - p) * i / n
            mb.box(x - 0.03, x + 0.03, y - 0.12, y - 0.06, zs, zh, frame)
    for (p, q) in D:                                                   # 扉の奥まり
        mb.box(p, q, y - 1.0, y - 0.95, zf, zh, M.get("wall_grey"))
        mb.box(p + 0.3, q - 0.15, y - 0.95, y - 0.92, zf, zf + 2.1, frame)
        mb.box(p + 0.42, q - 0.27, y - 0.92, y - 0.91, zf + 0.1, zf + 2.0, glass)
        for x in (p, q):
            mb.box(x - 0.02, x + 0.02, y - 1.0, y, zf, zh, conc)
    # 両側の開いた席: 奥の灰色の壁、天井、柱の横の番号、手すり、机と椅子
    yb = y - L["bay_depth"]
    grey = M.get("lounge_grey")
    alu = M.get("aluminium")
    names = {-62.4: "401", -52.8: "402", -43.2: "403", -33.6: "404"}
    for (p, q) in L["bays"]:
        mb.face(((q, yb, zf), (p, yb, zf), (p, yb, zh), (q, yb, zh)), grey)
        mb.face(((p, yb, zh - 0.02), (p, y - 0.4, zh - 0.02), (q, y - 0.4, zh - 0.02), (q, yb, zh - 0.02)), M.get("wall_dark"))
        for x in (p, q):
            mb.box(x - 0.1, x + 0.1, yb, y - 0.3, zf, zh, grey)
        s = -1 if p < 0 else 1
        for x in b["pillars"]["xs"]:                                   # 柱の奥の短い袖壁と、席の区画の番号
            if x > 30:
                mb.box(s * x - 0.55, s * x + 0.55, y - 1.9, y - 1.0, zf, zh, grey)
        # 床の縁の手すり(縦の棒は約 0.9 m おき、列ごとに切れる)
        for k, (x0, x1) in enumerate(U["blocks"]):
            if (x0 + x1) / 2 * s > 0:
                tube_rail(mb, [(max(x0, p + 0.2), y + 0.42, zf), (min(x1, q - 0.2), y + 0.42, zf)], 1.12, alu, 0.95, mid=0.6)
        for i in range(8):                                             # 奥の木の椅子と机
            x = p + 2.5 + i * (q - p - 5.0) / 7
            mb.box(x - 0.3, x + 0.3, y - 1.6, y - 1.0, zf + 0.68, zf + 0.72, M.get("wood_light"))
            for dx in (-0.55, 0.45):
                mb.box(x + dx, x + dx + 0.1, y - 1.5, y - 1.1, zf + 0.4, zf + 0.85, M.get("wood_light"))
    mb2 = MB()
    _pillars(mb2, zf - 1.0, zh, (y + 0.02, y - 1.0))
    # 部屋の屋根と箱、その上の空の抜ける隙間の鋼(4.8 m おきの束と X の筋かい)
    xq, ze = b["back"]["box"][0], b["back"]["soffit_end"]
    mb2.box(-xq, xq, -75.2, y - L["bay_depth"] - 0.1, zf - 0.6, L["steel"] - 0.1, conc)
    for s in (-1, 1):                                                  # 両端は軒の奥が Z 15.66 まで開いている(写真 Facade_01)
        a, e = sorted((s * xq, s * 62.4))
        mb2.box(a, e, -75.2, y - L["bay_depth"] - 0.1, ze + 0.02, L["steel"] - 0.1, conc)
        mb2.box(a, e, -70.9, y - L["bay_depth"] - 0.1, zf - 0.6, ze + 0.02, conc)
    mb2.box(-62.4, 62.4, y - L["bay_depth"] - 0.1, y - 0.4, zh, L["steel"] - 0.1, conc)
    yk = K["y"]
    z0, z1 = K["z0"] - 0.1, K["z1"] + 0.1
    for i in range(-13, 14):
        x = 4.8 * i
        w = 0.28 if i % 2 == 0 else 0.16
        mb2.box(x - w, x + w, yk - 0.2, yk + 0.2, z0, z1 + 0.6, dark)
        if i < 13:                                                     # 柱の足もとから、間の真ん中の上へ集まる筋かい(写真 K01)
            for xe in (x + 0.25, x + 4.55):
                mb2.bar((xe, yk, z0 + 0.12), (x + 2.4, yk, z1 + 0.1), 0.1, 0.13, dark)
            mb2.bar((x + 2.4, yk + 0.4, z1 - 0.05), (x + 2.4, yk + 2.4, z1 + 0.35), 0.12, 0.2, dark)
    # すき間の奥の、空の明るさの横じま(写真 K01・K07: 白と水色の細い横の線。半透明の板か羽板。どちらかは写真では決められない)
    n = 7
    for i in range(n):
        za, zb = z0 + 0.12 + (z1 - z0) * i / n, z0 + 0.12 + (z1 - z0) * (i + 1) / n
        m = M.emissive(*(("clere_white", (0.60, 0.70, 0.80, 1.0), 1.0, 0.0) if i % 2 else ("clere_blue", (0.46, 0.60, 0.77, 1.0), 1.0, 0.0)))
        mb2.face(((-62.0, yk - 0.9, za), (62.0, yk - 0.9, za), (62.0, yk - 0.9, zb), (-62.0, yk - 0.9, zb))[::-1], m)
    mb2.build("main_rooms", c)
    mb.build("main_lounge", c)
    for x, t in names.items():
        text_obj("seatblk_" + t, t, 0.42, M.get("text_gate"), c, (x + 1.25, yb + 0.02, zf + 1.75), (0, 1, 0))


def _ends(c):
    """妻のガラスの下(写真 EE・K03): 灰色の柱、明るい縦のルーバー(中に階段の影)、灰色の壁。白い縦の樋。北は南と同じ形とした(推定)。"""
    b = B()
    E = b["gable"]["end_wall"]
    G = b["gable"]
    conc = M.get("concrete_light")
    fin = M.get("fin_light")
    dark = M.get("wall_dark")
    mb = MB()

    def under(y):
        """白い縁の下の線の高さ。"""
        R = G["rim"]
        for (y0, z0), (y1, z1) in zip(R, R[1:]):
            if y1 <= y <= y0:
                return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
        return R[0][1]
    fz = E["fin_z"]
    for s in (-1, 1):
        x = s * E["x"]
        f0, f1, fp = E["fins"]
        c0, c1 = E["col"]
        w0, w1 = E["wall"]
        z0 = 4.3                                                       # 外の大階段の上の床から

        def wall(ya, yb, m, xx, za, n=4):
            """X = xx の面。上は白い縁の下の線まで。"""
            for i in range(n):
                p, q = ya + (yb - ya) * i / n, ya + (yb - ya) * (i + 1) / n
                r = [(xx, p, za), (xx, q, za), (xx, q, under(q) + 0.3), (xx, p, under(p) + 0.3)]
                mb.face(r if s < 0 else r[::-1], m)
        xc = x - s * 0.10                                              # 角の柱の面
        wall(c0, c1, conc, xc, z0)
        for y in (c0, c1):
            r = [(xc, y, z0), (xc - s * 1.1, y, z0), (xc - s * 1.1, y, under(y) + 0.3), (xc, y, under(y) + 0.3)]
            mb.face(r if (y == c1) == (s < 0) else r[::-1], conc)
        for z in (5.57, 7.93, 9.40):
            mb.box(min(xc, xc + s * 0.004), max(xc, xc + s * 0.004), c1, c0, z - 0.008, z + 0.008, M.get("joint_dark"), bottom=False)
        wall(w0, w1, conc, x, z0)                                      # スタンドの帯との間の壁
        mb.face([(x, w1, z0), (x - s * 0.8, w1, z0), (x - s * 0.8, w1, under(w1) + 0.3), (x, w1, under(w1) + 0.3)][::(-1 if s < 0 else 1)], conc)
        # 縦の格子と、奥のガラス(縦の桟 3 本、横の桟 3 本)
        xg = x - s * 0.65
        def pane(za, zb, m, xx=xg):
            for i in range(4):
                p, q = w1 + (c0 - w1) * i / 4, w1 + (c0 - w1) * (i + 1) / 4
                r = [(xx, p, za), (xx, q, za), (xx, q, under(q) + 0.3 if zb is None else zb), (xx, p, under(p) + 0.3 if zb is None else zb)]
                mb.face(r if s < 0 else r[::-1], m)
        pane(fz, E["bars"][0], M.get("panel_end"))                              # いちばん下の段は不透明な板
        pane(E["bars"][0], E["bars"][1], M.get("slot_end"))                            # 真ん中の段は素通しで、向こうの空が見える(写真 B_03)
        pane(E["bars"][1], None, M.get("glass_end"))
        for y in E["mull"]:
            mb.box(min(xg, xg + s * 0.08), max(xg, xg + s * 0.08), y - 0.04, y + 0.04, fz, under(y) + 0.2, M.get("gable_frame"))
        for z in E["bars"]:
            mb.box(min(xg, xg + s * 0.06), max(xg, xg + s * 0.06), c0, w1, z - 0.03, z + 0.03, M.get("gable_frame"))
        n = int(round((f0 - f1) / fp))
        for i in range(n + 1):
            yy = f0 - fp * i
            a, e = sorted((x - s * 0.06, x))                              # 奥行は 6 cm(写真 B_03 で、斜めから見ても間が 1/3 ほど透ける)
            # 前の面は明るく、側面は暗い灰色(写真 B_03 では側面だけが見えて暗い)
            mb.box(a, e, yy - 0.0185, yy + 0.0185, fz, under(yy) + 0.25, M.get("fin_side"))
            mb.box(min(x, x + s * 0.003), max(x, x + s * 0.003), yy - 0.0185, yy + 0.0185, fz, under(yy) + 0.25, fin, bottom=False)
        for z in (fz + 0.03, E["bars"][1]):
            mb.box(min(x - s * 0.15, x - s * 0.05), max(x - s * 0.15, x - s * 0.05), f1, f0, z - 0.02, z + 0.02, M.get("gable_frame"))
        # 格子の下は 2 階の通路への口。奥の暗い壁と天井
        mb.box(min(x, x - s * 5.0), max(x, x - s * 5.0), c0, w1, fz - 0.05, fz, M.get("room_ceiling"))
        xk = x - s * 5.0
        mb.face([(xk, w1, z0), (xk, c0, z0), (xk, c0, fz), (xk, w1, fz)][::(1 if s < 0 else -1)], M.get("room_wall"))
        r = [(x - s * 0.8, w1, z0), (xk, w1, z0), (xk, w1, fz), (x - s * 0.8, w1, fz)]
        mb.face(r if s < 0 else r[::-1], M.get("room_wall"))
        for k in range(3):
            y = w1 - 1.2 - 1.6 * k
            mb.box(min(x - s * 0.8, x - s * 2.2), max(x - s * 0.8, x - s * 2.2), y - 0.016, y + 0.016, fz - 0.42, fz - 0.39, M.emissive("concourse_lamp", (1.0, 0.95, 0.85, 1.0), 2.6, 9.0, base=(0.8, 0.8, 0.78, 1.0)))
        # 白い縦の樋(写真 EE・K01)
        mb.cyl((s * 63.62, -61.9, 9.0), (s * 63.62, -61.9, 10.95), 0.11, M.get("white_paint"), n=12)
    # 南の端の外の床(写真 EE: 段の後ろの踊り場)と、北も同じ
    for s, x0 in ((-1, 63.4), (1, 63.4)):
        a, e = sorted((s * x0, s * 71.6))
        if s < 0:
            mb.box(a, e, -63.15, -61.25, 8.3, 8.94, M.get("concrete_step"))
    mb.build("main_ends", c)
