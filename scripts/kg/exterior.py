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
    _west_back(c)
    _flagpoles(c)
    surround._trees(S, c)


def _plaza(c):
    """スタンドのまわりの舗装(空中写真の明るい灰色の帯)。範囲は空中写真から(±3 m)。"""
    mb = MB()
    mb.rect(-112.0, 112.0, -96.0, 100.0, -0.089, M.get("paving_light"))   # 公園の面(−0.096〜−0.091)より上、歩道(−0.087)より下、芝より下
    # 南の広場の赤い花壇(空中写真の南の広場の赤茶の帯)。位置は空中写真から
    for (x0, x1, y0, y1) in ((-108.0, -104.5, -30.0, 30.0), (-104.5, -92.0, 30.0, 33.0), (-104.5, -92.0, -33.0, -30.0)):
        mb.box(x0, x1, y0, y1, 0.0, 0.35, M.get("brick_wall"))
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
        m = 14
        for j in range(m):
            xa = xc - w / 2 + j * w / m
            mat = M.get("louver_grey") if j % 2 == 0 else M.get("white_paint")
            mb.box(xa, xa + w / m, yb - 2.75, yb - 2.6, 0.3, zb - 0.4, mat)
    mb.build("main_back", c)
    # 黒い鋼の外階段(写真: 2 階分ずつ折り返す)。位置は推定
    mb = MB()
    for xc in (-52.0, -19.0, 19.0, 52.0):
        ys = yb - 3.6
        for (za, zc, xa, xb) in ((0.0, 4.6, xc + 6, xc - 1), (4.6, 8.8, xc - 1, xc + 6), (8.8, 12.4, xc + 6, xc - 1)):
            mb.bar((xa, ys, za + 0.15), (xb, ys, zc), 1.4, 0.35, dark)
            mb.box(min(xa, xb) - 1.6, min(xa, xb), ys - 0.8, ys + 0.8, zc - 0.25, zc, dark) if xb < xa else \
                mb.box(max(xa, xb), max(xa, xb) + 1.6, ys - 0.8, ys + 0.8, zc - 0.25, zc, dark)
            for dy in (-0.75, 0.75):
                mb.cyl((xa, ys + dy, za + 1.1), (xb, ys + dy, zc + 1.1), 0.03, dark, n=5)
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
