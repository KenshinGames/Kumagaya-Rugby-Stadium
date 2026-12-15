"""⑦外側と周り。

周り(surround.py の汎用の部品): 地面、OSM の道路・公園・運動場、PLATEAU の建物 232 棟、空中写真の緑から置いた木。
スタジアムの外側(写真 Facade_01、2018-12-23、Wakuna99、CC BY-SA 4.0):
- メインスタンド(東)の裏: 上の階を包む白い縦の波板の帯(下の縁は丸い)、帯に「熊谷ラグビー場 / Kumagaya Rugby Stadium」の濃い灰色の文字、
  その下は灰色のコンクリートの床が重なる吹きさらしの階で、黒い鋼の外階段、灰色と白の縦じまの板を張った張り出し
- バックスタンド(西)の裏: 段を支える斜めの梁と、上の縁の帯。上の縁の旗竿(2025-08-16 の写真で、記者席の北に約 6 m おき)
- スタンドのまわりの舗装の広場
推定の所は各所に書いた。看板の位置(帯の南の端)は写真の向きからの推定。
"""
import math

from mathutils import Vector

from . import config, layout, materials as M, surround
from .util import MB, coll, text_obj


def build():
    S = surround.load()
    c = coll("exterior")
    surround._ground(c)
    _plaza(c)
    surround._areas(S, c)
    surround._roads(S, c)
    B = surround._plateau_load()
    if B:
        surround._plateau_buildings(S, B, c)
    _main_back(c)
    _main_south_stair(c)
    for name in ("north", "south"):
        _end_back(name, c)
        _end_corner(name, c)
    _west_back(c)
    _flagpoles(c)
    surround._trees(S, c)


def _plaza(c):
    """スタンドのまわりの舗装(空中写真の明るい灰色の帯)。範囲は空中写真から(±3 m)。"""
    mb = MB()
    # 舗装は黒っぽいアスファルト(写真 Kumagayarugby-02・03。空中写真では明るく写る)
    mb.rect(-112.0, 112.0, -96.0, 100.0, -0.089, M.get("asphalt"))   # 公園の面(−0.096〜−0.091)より上、歩道(−0.087)より下、芝より下
    # 南の広場の続き: 空中写真では X −143 まで舗装が続き、西の角は丸い。その外に幅 6 m の園路(±3 m)
    south = [(-112.0, 100.0), (-112.0, -96.0), (-149.0, -96.0), (-149.0, 40.0), (-147.0, 57.0),
             (-141.0, 71.0), (-130.0, 84.0), (-118.0, 95.0)]
    mb.face([(x, y, -0.089) for (x, y) in south[::-1]], M.get("asphalt"))
    # 南の広場の赤い花の植え込み(空中写真の南の広場の赤茶の帯、写真 02 の赤い花)。位置は空中写真から。縁は低いコンクリート
    for (x0, x1, y0, y1) in ((-108.0, -104.5, -30.0, 30.0), (-104.5, -92.0, 30.0, 33.0), (-104.5, -92.0, -33.0, -30.0)):
        mb.box(x0, x1, y0, y1, 0.0, 0.3, M.get("concrete_light"))
        mb.box(x0 + 0.15, x1 - 0.15, y0 + 0.15, y1 - 0.15, 0.3, 0.62, M.get("flowers_red"), bottom=False)
    mb.build("plaza", c)


def _main_back(c):
    B = config.load()["main_building"]
    x0, x1 = B["x0"], B["x1"]
    yb = B["lounge"]["y_back"]                 # −76.5
    zt = B["roof"]["z_back"]                   # 23.4
    zb = 15.6                                  # 帯の下の縁(写真の比からの推定、±1 m)
    mb = MB()
    rib = M.get("rib_white")
    conc = M.get("concrete_light")
    dark = M.get("dark_steel")
    # 白い帯(厚さ 1.2 m、下の縁は丸い)と両端の回り込み(10 m)
    yo = yb - 1.2
    mb.face(((x0, yo, zb + 0.6), (x1, yo, zb + 0.6), (x1, yo, zt), (x0, yo, zt)), rib)
    for i in range(4):                         # 丸い下の縁(4 分の 1 の円を 4 面で)
        a0, a1 = math.pi * i / 8, math.pi * (i + 1) / 8
        p = [(yo + 0.6 - 0.6 * math.cos(a), zb + 0.6 - 0.6 * math.sin(a)) for a in (a0, a1)]
        mb.face(((x0, p[0][0], p[0][1]), (x0, p[1][0], p[1][1]), (x1, p[1][0], p[1][1]), (x1, p[0][0], p[0][1])), rib)
    mb.face(((x0, yo + 0.6, zb), (x1, yo + 0.6, zb), (x1, yb, zb), (x0, yb, zb)), rib)
    for x, s in ((x0, -1), (x1, 1)):
        q = [(x + s * 0.3, yb + 10.0, zb), (x + s * 0.3, yo, zb), (x + s * 0.3, yo, zt), (x + s * 0.3, yb + 10.0, zt)]
        mb.face(q if s > 0 else q[::-1], rib)
    # 縦の波(0.5 m おきの細い出っ張り)
    n = int((x1 - x0) / 0.5)
    for i in range(n):
        x = x0 + (i + 0.5) * (x1 - x0) / n
        mb.box(x - 0.06, x + 0.06, yo - 0.06, yo, zb + 0.6, zt, rib, bottom=False)
    # 帯の下: 灰色の床の重なり(4 階、床の縁 0.5 m)、奥の壁(窓の帯)
    yw = yb + 1.5
    mb.face(((x0, yw, 0), (x1, yw, 0), (x1, yw, zb), (x0, yw, zb)), conc)
    for z in (4.6, 8.8, 12.4):
        mb.box(x0, x1, yb - 0.3, yw, z - 0.5, z, conc)
        mb.box(x0, x1, yw - 0.05, yw, z + 0.9, z + 2.6, M.get("glass_dark"))
    # 柱(8.6 m おき)
    k = int((x1 - x0) / 8.6)
    for i in range(k + 1):
        x = x0 + 0.5 + i * (x1 - x0 - 1.0) / k
        mb.box(x - 0.45, x + 0.45, yb - 0.6, yb + 0.3, 0.0, zb, conc)
    # 縦じまの板を張った張り出し(写真の右: 灰色と白の縦の帯)。位置は推定
    for xc in (-38.0, 0.0, 38.0):
        w = 9.0
        mb.box(xc - w / 2, xc + w / 2, yb - 2.6, yb - 0.3, 0.0, zb - 0.2, conc)
        # 写真 Facade_01: 細い縦の帯が約 26 本、白・明るい灰色・濃い灰色の 3 色が不規則に並ぶ。高さの 1/3 ごとに横の目地
        m = 26
        tones = ("white_paint", "concrete_light", "louver_grey")
        seq = [2, 0, 1, 2, 0, 2, 1, 0, 2, 1, 0, 0, 2, 1, 2, 0, 1, 2, 0, 1, 2, 2, 0, 1, 0, 2]
        for j in range(m):
            xa = xc - w / 2 + j * w / m
            mb.box(xa, xa + w / m, yb - 2.75, yb - 2.6, 0.3, zb - 0.4, M.get(tones[seq[j]]))
        for zj in (0.3 + (zb - 0.7) / 3, 0.3 + 2 * (zb - 0.7) / 3):
            mb.box(xc - w / 2, xc + w / 2, yb - 2.77, yb - 2.75, zj - 0.03, zj + 0.03, M.get("joint_dark"), bottom=False)
    mb.build("main_back", c)
    # 黒い鋼の外階段(写真 Facade_01: 1 階ごとに 1 本のまっすぐな段で、向きを交互に変えて上る。踏み板、両側の桁、
    # 端の踊り場、手すり(上の横棒と縦の細い桟)。位置は推定
    mb = MB()
    mesh = M.get("fence_mesh")
    for xc in (-52.0, -19.0, 19.0, 52.0):
        ys = yb - 3.6
        levels = (0.0, 4.6, 8.8, 12.4)
        for i in range(3):
            za, zc = levels[i], levels[i + 1]
            xa, xe = (xc - 1.0, xc + 6.0) if i % 2 == 0 else (xc + 6.0, xc - 1.0)
            sg = 1 if xe > xa else -1
            n = int(round((zc - za) / 0.18))
            run = abs(xe - xa) / n
            for k in range(n):
                x = xa + sg * run * k
                z = za + (zc - za) * (k + 1) / n
                mb.box(min(x, x + sg * run), max(x, x + sg * run), ys - 0.7, ys + 0.7, z - 0.05, z, dark)
            for dy in (-0.75, 0.75):
                mb.bar((xa, ys + dy, za - 0.1), (xe, ys + dy, zc - 0.1), 0.06, 0.32, dark)
                mb.cyl((xa, ys + dy, za + 1.1), (xe, ys + dy, zc + 1.1), 0.025, dark, n=5)
                mb.face(((xa, ys + dy, za + 0.1), (xe, ys + dy, zc + 0.1), (xe, ys + dy, zc + 1.05), (xa, ys + dy, za + 1.05)), mesh)
                m = int(abs(xe - xa) / 1.2)
                for j in range(m + 1):
                    x = xa + (xe - xa) * j / m
                    z = za + (zc - za) * j / m
                    mb.cyl((x, ys + dy, z), (x, ys + dy, z + 1.1), 0.02, dark, n=4)
            # 上の端の踊り場(床へ渡る)と、その手すり
            xl0, xl1 = (xe, xe + sg * 1.6)
            mb.box(min(xl0, xl1), max(xl0, xl1), ys - 0.8, ys + 0.8, zc - 0.2, zc, dark)
            mb.cyl((xl1, ys - 0.8, zc + 1.1), (xl1, ys + 0.8, zc + 1.1), 0.025, dark, n=5)
            mb.face(((xl1, ys - 0.8, zc + 0.1), (xl1, ys + 0.8, zc + 0.1), (xl1, ys + 0.8, zc + 1.05), (xl1, ys - 0.8, zc + 1.05)), mesh)
        mb.box(xc - 3.0, xc + 8.0, ys - 0.05, ys + 0.05, 0.0, 0.05, dark)
    mb.build("main_back_stairs", c)
    # 文字(帯の南の端の寄り。写真の文字の高さは帯の約 1/7)
    grey = M.get("text_dark")
    n = (0.0, -1.0, 0.0)
    xs = x0 + 12.0
    text_obj("sign_main_jp", "熊谷ラグビー場", 1.6, grey, c, (xs, yo - 0.08, zt - 2.4), n, align="LEFT", jp=True, extrude=0.04)
    text_obj("sign_main_en", "Kumagaya Rugby Stadium", 0.95, grey, c, (xs + 0.5, yo - 0.08, zt - 4.3), n, align="LEFT", extrude=0.03)


def _west_back(c):
    """バックスタンドの裏: 最上段の後ろの縁の帯と、段を支える斜めの梁(6.33 m おき)が地面の柱へ下りる。
    梁の下端は空中写真の外形(Y 78〜84 の弧)。形は推定(写真が少ない)。"""
    st = layout.stand("west")
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"]
    yE = st["wall"] + dE
    conc = M.get("concrete")
    mb = MB()

    def outline(x):
        ax = min(abs(x), 72.0)
        return 84.0 - 6.0 * (ax / 72.0) ** 2

    for u in layout.aisle_us(st):
        a, b = layout.u_range(st, dE)
        if not (a + 1 < u < b - 1):
            continue
        yo = outline(u)
        mb.bar((u, yE - 0.3, zE - 0.5), (u, yo, 0.0), 0.7, 1.2, conc)
        mb.box(u - 0.4, u + 0.4, yo - 0.4, yo + 0.4, 0.0, 2.8, conc)
    a, b = layout.u_range(st, dE)
    mb.box(a, b, yE, yE + 0.5, zE - 1.6, zE + st["back_parapet"], M.get("concrete_light"))
    mb.build("west_back", c)


def _flagpoles(c):
    """バックスタンドの上の縁の旗竿(2025-08-16 の写真で記者席の北に 12 本ほど、約 6.3 m おき)。南も同じとした。高さ 8 m は写真の比。"""
    st = layout.stand("west")
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"] + st["back_parapet"]
    P = config.load()["press_box"]
    mb = MB()
    a, b = layout.u_range(st, dE)
    for u in layout.aisle_us(st):
        if P["x0"] - 2 < u < P["x1"] + 2 or not (a + 1 < u < b - 1):
            continue
        y = st["wall"] + dE + 0.25
        mb.cyl((u, y, zE - 1.0), (u, y, zE + 8.0), 0.06, M.get("aluminium"), n=6)
    mb.build("flagpoles", c)


def _end_back(name, c):
    """北・南のスタンドの裏(写真 Kumagayarugby-02・03): 上の縁の角の丸い帯、帯を持ち上げる柱、屋根のある通路(広場より高い床)、
    段の裏の斜めの面と梁、奥の灰色の壁と色の扉、鉄の階段、柱の出入口の番号。寸法は end_back(写真の比からの推定)。"""
    E = config.load()["end_back"]
    st = layout.stand(name)
    xf = layout.xf(name)
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"]
    ph = st.get("back_parapet", 0.0)
    aE, bE = layout.u_range(st, dE)
    ztop = zE + ph
    zb = ztop - E["band_h"]
    do = dE + E["band_out"]
    r = E["band_r"]
    hp = E["podium_h"]
    band = M.get("band_white")
    conc = M.get("concrete_light")
    soff = M.get("concrete")
    mb = MB(xf)

    # 帯: 外の面、丸い下の縁(4 分の 1 円)、下の面、両端の回り込み
    mb.face(((bE, do, zb + r), (aE, do, zb + r), (aE, do, ztop), (bE, do, ztop)), band)
    for i in range(6):
        a0, a1 = (math.pi / 2) * i / 6, (math.pi / 2) * (i + 1) / 6
        p = [(do - r + r * math.cos(a), zb + r - r * math.sin(a)) for a in (a0, a1)]
        mb.face(((bE, p[0][0], p[0][1]), (aE, p[0][0], p[0][1]), (aE, p[1][0], p[1][1]), (bE, p[1][0], p[1][1])), band)
    mb.face(((aE, dE - 0.3, zb), (bE, dE - 0.3, zb), (bE, do - r, zb), (aE, do - r, zb)), band)
    mb.face(((aE, dE - 0.3, ztop), (bE, dE - 0.3, ztop), (bE, do, ztop), (aE, do, ztop)), band)
    for u, sg in ((aE, -1), (bE, 1)):
        q = [(u, dE - 0.3, zb), (u, do, zb), (u, do, ztop), (u, dE - 0.3, ztop)]
        mb.face(q if sg > 0 else q[::-1], band)
    # 帯の目地(3.6 m おきの縦、中ほどの横。写真の板の割り)
    joint = M.get("joint_dark")
    n = max(1, int((bE - aE) / 3.6))
    for i in range(1, n):
        u = aE + (bE - aE) * i / n
        mb.box(u - 0.02, u + 0.02, do, do + 0.01, zb + r, ztop, joint, bottom=False)
    mb.box(aE, bE, do, do + 0.01, zb + E["band_h"] * 0.55 - 0.02, zb + E["band_h"] * 0.55 + 0.02, joint, bottom=False)

    # 段の裏の斜めの面(通路の天井): 奥の壁の上から帯の下まで
    di = dE - E["room_set"]
    ti = [t for t in T if t["d0"] <= di < t["d1"]]
    zi = (ti[0]["z"] if ti else zE) - 0.6
    mb.face(((aE + 0.3, di, zi), (bE - 0.3, di, zi), (bE - 0.3, dE - 0.3, zb), (aE + 0.3, dE - 0.3, zb)), soff)

    # 柱と斜めの梁(縦通路の位置と両端)
    us = sorted(set([aE + 1.0, bE - 1.0] + [u for u in layout.aisle_us(st) if aE + 3 < u < bE - 3]))
    cw, cd = E["col_w"] / 2, E["col_d"]
    for u in us:
        mb.box(u - cw, u + cw, dE - 0.4, dE - 0.4 + cd, hp, zb + 0.05, conc)
        mb.bar((u, di, zi - 0.45), (u, dE - 0.4, zb - 0.45), 0.5, 0.9, conc)

    # 床(広場より高い)、前の縁、中ほどの広い階段
    d0p, d1p = di, dE + E["podium_out"]
    mb.box(aE + 0.3, bE - 0.3, d0p, d1p, 0.0, hp, M.get("paving_light"))
    uc, sw = (aE + bE) / 2 + 6.0, 16.0
    ns = 5
    for k in range(ns):
        dk = d1p + (ns - k) * 0.33
        mb.box(uc - sw / 2, uc + sw / 2, d1p, dk, 0.0, hp * (k + 1) / ns, M.get("paving_light"))

    # 奥の壁(便所・売店の列)と色の扉、暗い口
    wallg = M.get("wall_grey")
    mb.face(((bE - 1.0, di, hp), (aE + 1.0, di, hp), (aE + 1.0, di, E["room_h"]), (bE - 1.0, di, E["room_h"])), wallg)
    mb.face(((bE - 1.0, di, E["room_h"]), (aE + 1.0, di, E["room_h"]), (aE + 1.0, di, zi), (bE - 1.0, di, zi)), soff)
    L = bE - aE
    for (f, mat, w) in ((0.22, "door_red", 2.4), (0.34, "door_green", 2.4), (0.86, "door_blue", 2.4),
                        (0.10, "black", 3.0), (0.47, "glass_dark", 4.0), (0.58, "black", 3.0), (0.72, "grey_steel", 3.2)):
        u = bE - f * L
        mb.box(u - w / 2, u + w / 2, di + 0.02, di + 0.08, hp, hp + 2.6, M.get(mat))

    # 鉄の階段(2 か所、通路の中で u に沿って上る)。手すりつき
    steel = M.get("grey_steel")
    for uf, sgn in ((0.30, 1), (0.80, -1)):
        ua = bE - uf * L
        ub = ua + sgn * 9.0
        ds = dE - 4.2
        mb.bar((ua, ds, hp + 0.15), (ub, ds, 5.4), 1.6, 0.3, steel)
        for k in range(16):
            t0 = k / 16
            uk = ua + (ub - ua) * t0
            zk = hp + (5.4 - hp) * t0
            mb.box(min(uk, uk + sgn * 0.56), max(uk, uk + sgn * 0.56), ds - 0.8, ds + 0.8, zk + 0.1, zk + 0.16, steel)
        for dy in (-0.8, 0.8):
            mb.cyl((ua, ds + dy, hp + 1.1), (ub, ds + dy, 5.4 + 1.1), 0.03, steel, n=5)
        mb.box(min(ub, ub + sgn * 2.4), max(ub, ub + sgn * 2.4), ds - 0.9, ds + 0.9, 5.25, 5.4, steel)
    mb.build("end_back_" + name, c)

    # 柱の出入口の番号(西から数えた柱の番号に。写真 02 で S2〜S6)
    labels = E["labels"].get(name, [])
    if labels:
        cols = sorted(us, key=lambda u: -(xf @ Vector((u, 0, 0))).y)      # 西(+Y)から
        nrm = xf.to_3x3() @ Vector((0, 1, 0))
        for (k, txt) in labels:
            if k < len(cols):
                u = cols[k]
                pos = xf @ Vector((u, dE - 0.4 + cd + 0.02, hp + 0.62 * (zb - hp)))
                text_obj("gate_%s" % txt, txt, 0.55, M.get("text_dark"), c, pos, tuple(nrm), extrude=0.01)


def _obox(mb, a, t, n, ht, n0, n1, z0, z1, mat):
    """向きの任意な箱: 中心 a (u, d)、長さの向き t、外向き n(単位ベクトル)。t に ±ht、n に n0〜n1、高さ z0〜z1。"""
    def P(st, sn, z):
        return (a[0] + t[0] * st + n[0] * sn, a[1] + t[1] * st + n[1] * sn, z)
    ring = ((-ht, n0), (ht, n0), (ht, n1), (-ht, n1))
    for i in range(4):
        (s0, m0), (s1, m1) = ring[i], ring[(i + 1) % 4]
        mb.face((P(s0, m0, z0), P(s1, m1, z0), P(s1, m1, z1), P(s0, m0, z1)), mat)
    mb.face([P(st, sn, z1) for (st, sn) in ring], mat)


def _end_corner(name, c):
    """北・南のスタンドのメインスタンド側の角(写真 Kumagayarugby-03): 裏の帯が角で折れ、斜めの端にそって
    同じ高さのままメインスタンドの妻壁の手前まで続き、柱が支える。空中写真でもスタンドの斜めの端の外に帯の白い線がある。
    北の角は南と同じ形と仮定(推定)。"""
    E = config.load()["end_back"]
    st = layout.stand(name)
    xf = layout.xf(name)
    T = layout.treads(st)
    dE, zE = T[-1]["d1"], T[-1]["z"]
    ztop = zE + st.get("back_parapet", 0.0)
    zb = ztop - E["band_h"]
    bo, r = E["band_out"], E["band_r"]
    key = "u0" if len(st["u0"]) > 1 else "u1"
    (da, ua), (db, ub) = st[key][0], st[key][-1]
    sg = -1.0 if key == "u0" else 1.0             # 外向きの u の符号
    # 斜めの端の線: 前 (ua, da) → 後ろ (ub, db)。外向きの法線
    L = math.hypot(ub - ua, db - da)
    t = ((ub - ua) / L, (db - da) / L)
    n = (t[1], -t[0])
    if n[0] * sg < 0:
        n = (-n[0], -n[1])
    do = dE + bo
    # 外の線の角: 裏の帯の外の線 d = do と、斜めの端を bo だけ外へずらした線の交わり
    k = (do - (da + n[1] * bo)) / t[1]
    C = (ua + n[0] * bo + t[0] * k, do)
    d_end = E.get("corner_d_end", -5.0)            # メインの妻壁の 1 m 手前まで(X −64.5)
    k2 = (d_end - (da + n[1] * bo)) / t[1]
    Ept = (ua + n[0] * bo + t[0] * k2, d_end)
    u_cap = ub + sg * 0.0                          # 裏の帯の端(aE / bE)
    band = M.get("band_white")
    conc = M.get("concrete_light")
    mb = MB(xf)
    segs = [((u_cap - sg * 0.5, do), C, (0.0, 1.0)), (C, Ept, n)]
    for (A, B, nn) in segs:
        def P(s, off, z, A=A, B=B, nn=nn):
            return (A[0] + (B[0] - A[0]) * s + nn[0] * off, A[1] + (B[1] - A[1]) * s + nn[1] * off, z)
        quad = [P(0, 0, zb + r), P(1, 0, zb + r), P(1, 0, ztop), P(0, 0, ztop)]
        mb.face(quad, band)
        mb.face(quad[::-1], band)
        for i in range(6):
            a0, a1 = (math.pi / 2) * i / 6, (math.pi / 2) * (i + 1) / 6
            q = [(-r + r * math.cos(a), zb + r - r * math.sin(a)) for a in (a0, a1)]
            mb.face((P(0, q[0][0], q[0][1]), P(1, q[0][0], q[0][1]), P(1, q[1][0], q[1][1]), P(0, q[1][0], q[1][1])), band)
        w = bo + 0.6
        for z in (zb, ztop):
            f = [P(0, -r if z == zb else 0.0, z), P(1, -r if z == zb else 0.0, z), P(1, -w, z), P(0, -w, z)]
            mb.face(f if z == ztop else f[::-1], band)
        mb.face((P(0, -w, zb), P(1, -w, zb), P(1, -w, ztop), P(0, -w, ztop)), band)
    # 端の蓋(メインの側)
    def Pe(off, z):
        return (Ept[0] + n[0] * off, Ept[1] + n[1] * off, z)
    w = bo + 0.6
    mb.face((Pe(0, zb), Pe(-w, zb), Pe(-w, ztop), Pe(0, ztop)), band)
    # 柱(約 7 m おき)と、帯の目地
    Ls = math.hypot(Ept[0] - C[0], Ept[1] - C[1])
    tt = ((Ept[0] - C[0]) / Ls, (Ept[1] - C[1]) / Ls)
    m = max(1, int(Ls / 7.0))
    cw, cd = E["col_w"] / 2, E["col_d"]
    for i in range(m + 1):
        s = 1.0 + i * (Ls - 2.0) / m
        a = (C[0] + tt[0] * s, C[1] + tt[1] * s)
        _obox(mb, a, tt, n, cw, -cd, 0.0, 0.0, zb + 0.05, conc)
    joint = M.get("joint_dark")
    for i in range(1, int(Ls / 3.6)):
        s = i * Ls / int(Ls / 3.6)
        a = (C[0] + tt[0] * s, C[1] + tt[1] * s)
        _obox(mb, a, tt, n, 0.02, 0.0, 0.01, zb + r, ztop, joint)
    mb.build(f"end_corner_{name}", c)


def _main_south_stair(c):
    """メインスタンドの南の端の大階段(写真 Kumagayarugby-03、空中写真の南へ延びる帯): 広場から下段の横通路の高さ(4.4 m)へ、
    北向きに上る。幅 11.5 m(空中写真の明るい帯 Y −63〜−75)、途中に踊り場。蹴上げに芝の絵(写真)。位置と長さは空中写真から(±1.5 m)。"""
    y0, y1 = -75.5, -64.0
    x_top, z_top = -70.5, 4.44
    rise, run = 0.16, 0.32
    n = int(round(z_top / rise))
    half = n // 2
    mb = MB()
    pav = M.get("paving_light")
    riser = M.get("riser_green")
    x = x_top
    z = z_top
    for k in range(n):
        if k == half:
            mb.box(x - 2.0, x, y0, y1, 0.0, z, pav)          # 踊り場
            x -= 2.0
        mb.box(x - run, x, y0, y1, 0.0, z - rise, pav)
        mb.face(((x - run, y1, z - rise), (x - run, y0, z - rise), (x - run, y0, z - rise - 0.001), (x - run, y1, z - rise - 0.001)), riser)
        mb.box(x - run - 0.002, x - run, y0, y1, z - 2 * rise, z - rise, riser, bottom=False)
        x -= run
        z -= rise
    xb = x
    for yy in (y0 - 0.3, y1):
        mb.box(xb, x_top, yy, yy + 0.3, 0.0, 0.0, M.get("concrete_light"))
    # 両脇の低い壁(斜め)と手すり
    for yy in (y0 - 0.35, y1 + 0.05):
        mb.face(((xb, yy, 0.0), (x_top, yy, 0.0), (x_top, yy, z_top + 1.0), (xb, yy, 1.0)), M.get("concrete_light"))
        mb.face(((xb, yy + 0.3, 1.0), (x_top, yy + 0.3, z_top + 1.0), (x_top, yy + 0.3, 0.0), (xb, yy + 0.3, 0.0)), M.get("concrete_light"))
        mb.face(((xb, yy, 1.0), (x_top, yy, z_top + 1.0), (x_top, yy + 0.3, z_top + 1.0), (xb, yy + 0.3, 1.0)), M.get("concrete_light"))
        mb.cyl((xb, yy + 0.15, 1.9), (x_top, yy + 0.15, z_top + 1.9), 0.03, M.get("aluminium"), n=6)
    # 階段の右(東)の下のチケット売り場(写真: 階段の右の壁の下、正面は南、上に濃い灰色のひさしと「TICKET & INFORMATION」)。
    # 正面は階段の下の端より北(写真で階段の下の端が手前に出る)。大きさは写真の比(±1 m)
    xf_, xb_ = -79.5, -70.5
    mb.box(xf_, xb_, -86.0, -76.2, 0.0, 3.4, M.get("wall_grey"))
    for yw in (-84.6, -81.4):
        mb.box(xf_ - 0.05, xf_, yw, yw + 2.6, 0.9, 2.4, M.get("glass_dark"))
    mb.box(xf_ - 1.6, xb_, -87.5, -76.0, 3.4, 3.75, M.get("dark_steel"))
    mb.build("main_south_stair", c)
    text_obj("sign_ticket", "TICKET & INFORMATION", 0.22, M.get("white_paint"), c, (xf_ - 1.62, -81.8, 3.57), (-1.0, 0.0, 0.0), extrude=0.005)
