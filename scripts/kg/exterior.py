"""⑦外側と周り。

周り(surround.py の汎用の部品): 地面、OSM の道路・公園・運動場、PLATEAU の建物 232 棟、空中写真の緑から置いた木。
スタジアムの外側(写真 Facade_01、2018-12-23、Wakuna99、CC BY-SA 4.0):
- メインスタンド(東)の裏: 上の階を包む白い縦の波板の帯(下の縁は丸い)、帯に「熊谷ラグビー場 / Kumagaya Rugby Stadium」の濃い灰色の文字、
  その下は灰色のコンクリートの床が重なる吹きさらしの階で、黒い鋼の外階段、灰色と白の縦じまの板を張った張り出し
- バックスタンド(西)の裏は westback.py、南と北の裏は endback.py
- スタンドのまわりの舗装の広場
推定の所は各所に書いた。看板の位置(帯の南の端)は写真の向きからの推定。
"""
import math

import bpy
from mathutils import Vector

from . import config, layout, materials as M, surround, terrain
from .util import MB, coll, text_obj


def build():
    S = surround.load()
    c = coll("exterior")
    surround._ground(c)
    _plaza(c)
    old = set(bpy.data.objects)
    _monument(c)
    for ob in set(bpy.data.objects) - old:
        terrain.drop(ob, *MONUMENT)
    _nw_parking(c)
    surround._areas(S, c)
    surround._roads(S, c)
    B = surround._plateau_load()
    if B:
        surround._plateau_buildings(S, B, c)
    from . import around, endback, westback
    around.build()
    endback.build()
    westback.build()
    from . import bground, exterior_parts
    bground.build()
    exterior_parts.plant_all(c)
    surround._trees(S, c)


def _plaza(c):
    """スタンドのまわりの舗装(空中写真の明るい灰色の帯)。範囲は空中写真から(±3 m)。"""
    mb = MB()
    # 舗装は黒っぽいアスファルト(写真 Kumagayarugby-02・03。空中写真では明るく写る)
    terrain.drape(mb, [(-112.0, -96.0), (112.0, -96.0), (112.0, 100.0), (-112.0, 100.0)], 0.0095, M.get("asphalt"))   # 公園の面(−0.096〜−0.091)より上、歩道(−0.087)より下、芝より下
    # 南の広場の続き: 空中写真では X −143 まで舗装が続き、西の角は丸い。その外に幅 6 m の園路(±3 m)
    south = [(-112.0, 100.0), (-112.0, -96.0), (-149.0, -96.0), (-149.0, 40.0), (-147.0, 57.0),
             (-141.0, 71.0), (-130.0, 84.0), (-118.0, 95.0)]
    terrain.drape(mb, south, 0.0095, M.get("asphalt"))
    # 南の広場の赤い花の植え込みは、南スタンドの床の張り出しの縁(exterior._south_terrace)
    mb.build("plaza", c)


# 南の広場の西の花壇と、ラグビーワールドカップ 2019 開催記念のモニュメント(道しるべ)。
# 写真「ラグビーワールドカップ開催記念のモニュメント (53373674467)」(Nori Norisa、2023-11-11、CC BY 2.0)と国土地理院の空中写真。
# 花壇: 空中写真の茶色のくさび形(東の辺は Y 41.6 でまっすぐ、北の先は X −82、南は X −106、西の辺は斜め、±1 m)。
# 道しるべ: 解いたカメラ(tools/cams/mon.json)の 3.45 m 先(±1 m)。柱の太さ 0.2 m、板の長さ 1.0 m・高さ 0.3 m と各板の高さは
# 同じ写真の比から(±15%)。板の向きは各国の首都への大圏の方角(札の距離と 1 km 以内で合う。南アフリカはケープタウン)。
# 札の文字は写真のとおり(チームの紋章は描かない)。府中の会社のチームの札は距離だけ。青い札は写真で横向きで読めないので文字なし
SW_BED = [(-82.0, 41.6), (-106.0, 41.6), (-106.0, 48.4), (-104.8, 49.2), (-100.0, 49.2)]
MONUMENT = (-101.6, 45.0)
# (向き θ 度 = +X から反時計回り、高さ、地の色、文字の色、[(文字, 大きさ, 板の長さに対する位置 0〜1, 上下)])
MON_BOARDS = [
    (203.5, 3.95, "sign_maroon", "text_white", [("63 km", 0.10, 0.45, 0.0)]),
    (226.2, 3.55, "sign_blue", None, []),
    (99.7, 3.25, "sign_sa_green", "sign_yellow", [("14,720 km", 0.055, 0.22, 0.0), ("南アフリカ", 0.06, 0.62, 0.05), ("スプリングボクス", 0.035, 0.62, -0.07)]),
    (31.0, 2.85, "sign_maroon", "text_white", [("Russia", 0.06, 0.30, 0.04), ("Bears", 0.035, 0.30, -0.07), ("7,420 km", 0.05, 0.75, 0.0)]),
    (265.2, 2.40, "sign_sky", "text_dark", [("Uruguay", 0.06, 0.30, 0.04), ("Los Teros", 0.035, 0.30, -0.07), ("18,600 km", 0.065, 0.74, 0.0)]),
    (265.0, 2.03, "sign_sky", "text_white", [("Argentina", 0.06, 0.30, 0.04), ("Los Pumas", 0.035, 0.30, -0.07), ("18,395 km", 0.065, 0.74, 0.0)]),
    (326.3, 1.66, "sign_usa", "text_dark", [("USA", 0.06, 0.30, 0.04), ("Eagles", 0.035, 0.30, -0.07), ("10,870 km", 0.06, 0.74, 0.0)]),
]


def _bed_poly(mb, poly, z0, z1, mat, step=0.2, seed=7):
    """多角形の花壇: 格子の升ごとに中が多角形の中なら上の面を置き、外と接する辺に縁の面を立てる。高さは波と乱数(種は固定)。"""
    import random
    rng = random.Random(seed)
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, y0 = min(xs), min(ys)
    nx, ny = int((max(xs) - x0) / step) + 1, int((max(ys) - y0) / step) + 1
    ins = [[surround._inside((x0 + (i + 0.5) * step, y0 + (j + 0.5) * step), poly) for j in range(ny)] for i in range(nx)]
    H = [[z1 - 0.08 + 0.05 * math.sin(i * 0.5 + j * 0.23) + 0.025 * math.sin(i * 1.3 - j * 0.9) + rng.uniform(-0.02, 0.02)
          for j in range(ny + 1)] for i in range(nx + 1)]
    X = lambda i: x0 + i * step
    Y = lambda j: y0 + j * step
    for i in range(nx):
        for j in range(ny):
            if not ins[i][j]:
                continue
            mb.face(((X(i), Y(j), H[i][j]), (X(i + 1), Y(j), H[i + 1][j]), (X(i + 1), Y(j + 1), H[i + 1][j + 1]),
                     (X(i), Y(j + 1), H[i][j + 1])), mat)
            if i == 0 or not ins[i - 1][j]:
                mb.face(((X(i), Y(j + 1), z0), (X(i), Y(j), z0), (X(i), Y(j), H[i][j]), (X(i), Y(j + 1), H[i][j + 1])), mat)
            if i == nx - 1 or not ins[i + 1][j]:
                mb.face(((X(i + 1), Y(j), z0), (X(i + 1), Y(j + 1), z0), (X(i + 1), Y(j + 1), H[i + 1][j + 1]), (X(i + 1), Y(j), H[i + 1][j])), mat)
            if j == 0 or not ins[i][j - 1]:
                mb.face(((X(i), Y(j), z0), (X(i + 1), Y(j), z0), (X(i + 1), Y(j), H[i + 1][j]), (X(i), Y(j), H[i][j])), mat)
            if j == ny - 1 or not ins[i][j + 1]:
                mb.face(((X(i + 1), Y(j + 1), z0), (X(i), Y(j + 1), z0), (X(i), Y(j + 1), H[i][j + 1]), (X(i + 1), Y(j + 1), H[i + 1][j + 1])), mat)


def _monument(c):
    mb = MB()
    _bed_poly(mb, SW_BED, -0.09, 0.42, M.get("bed_dry"), step=0.15)
    kerb = M.get("concrete_light")
    for p, q in zip(SW_BED, SW_BED[1:] + SW_BED[:1]):             # 縁石(高さ 0.12 m、幅 0.15 m)
        L = math.dist(p, q)
        ux, uy = (q[0] - p[0]) / L, (q[1] - p[1]) / L
        nx, ny = uy * 0.15, -ux * 0.15
        a, b = (p[0] - nx / 2, p[1] - ny / 2), (q[0] - nx / 2, q[1] - ny / 2)
        quad = [(a[0], a[1]), (b[0], b[1]), (b[0] + nx, b[1] + ny), (a[0] + nx, a[1] + ny)]
        mb.face([(x, y, 0.12) for (x, y) in quad], kerb)
        for k in range(4):
            (xa, ya), (xb, yb) = quad[k], quad[(k + 1) % 4]
            mb.face(((xa, ya, -0.09), (xb, yb, -0.09), (xb, yb, 0.12), (xa, ya, 0.12)), kerb)
    mx, my = MONUMENT
    brown = M.get("mon_pole")
    mb.cyl((mx, my, -0.09), (mx, my, 4.05), 0.1, brown, n=12, caps=True)
    mb.cyl((mx, my, 3.0), (mx, my, 3.3), 0.115, brown, n=12, caps=True)       # 継ぎ目の帯(写真)
    th_, hh = 0.03, 0.3
    for (deg, z, bg, fg, texts) in MON_BOARDS:
        a = math.radians(deg)
        e = (math.cos(a), math.sin(a))
        n = (-e[1], e[0])
        P = lambda s, v, w: (mx + e[0] * s + n[0] * w, my + e[1] * s + n[1] * w, z + v)
        out = [(0.1, -hh / 2), (0.82, -hh / 2), (1.0, 0.0), (0.82, hh / 2), (0.1, hh / 2)]
        bgm = M.get(bg)
        mb.face([P(s, v, th_ / 2) for (s, v) in out], bgm)
        mb.face([P(s, v, -th_ / 2) for (s, v) in out[::-1]], bgm)
        for k in range(len(out)):
            (sa, va), (sb, vb) = out[k], out[(k + 1) % len(out)]
            mb.face((P(sa, va, -th_ / 2), P(sb, vb, -th_ / 2), P(sb, vb, th_ / 2), P(sa, va, th_ / 2)), M.get("sign_white"))
        if fg:
            for side in (1, -1):
                nn = (n[0] * side, n[1] * side, 0.0)
                for (txt, hgt, pos, dv) in texts:
                    s = 0.1 + 0.72 * pos
                    jp = any(ord(ch) > 0x3000 for ch in txt)
                    text_obj("mon_" + txt, txt, hgt, M.get(fg), c, P(s, dv, side * (th_ / 2 + 0.004)), nn, jp=jp,
                             max_width=0.36 if pos < 0.5 else 0.34, align="CENTER")
    # てっぺんのラグビーボール形の札「SAITAMA KUMAGAYA」(白に青緑の縁)
    zb = 4.25
    a = math.radians(120.0)
    e = (math.cos(a), math.sin(a))
    n = (-e[1], e[0])
    ell = [(0.32 * math.cos(2 * math.pi * k / 20), 0.2 * math.sin(2 * math.pi * k / 20)) for k in range(20)]
    for side in (1, -1):
        pts = [(mx + e[0] * u + n[0] * side * 0.015, my + e[1] * u + n[1] * side * 0.015, zb + v) for (u, v) in ell]
        mb.face(pts if side > 0 else pts[::-1], M.get("sign_white"))
        text_obj("mon_ball", "SAITAMA\nKUMAGAYA", 0.055, M.get("text_dark"), c,
                 (mx + n[0] * side * 0.02, my + n[1] * side * 0.02, zb), (n[0] * side, n[1] * side, 0.0), max_width=0.42)
    mb.cyl((mx, my, 4.05), (mx, my, zb - 0.18), 0.03, brown, n=6)
    # 案内の板(青い縁の白い板、柱の前、0.5 × 0.62 m)
    a = math.radians(218.0)                        # 写真で正面を向く(カメラの方)
    nrm = (math.cos(a), math.sin(a))
    tx, ty = -nrm[1], nrm[0]
    zc, w2, h2 = 1.14, 0.25, 0.31
    Q = lambda u, v, o: (mx + nrm[0] * (0.12 + o) + tx * u, my + nrm[1] * (0.12 + o) + ty * u, zc + v)
    mb.face((Q(-w2, -h2, 0.0), Q(w2, -h2, 0.0), Q(w2, h2, 0.0), Q(-w2, h2, 0.0))[::-1], M.get("sign_blue"))
    mb.face((Q(-w2 + 0.03, -h2 + 0.03, 0.004), Q(w2 - 0.03, -h2 + 0.03, 0.004), Q(w2 - 0.03, h2 - 0.1, 0.004),
             Q(-w2 + 0.03, h2 - 0.1, 0.004))[::-1], M.get("sign_white"))
    for (txt, hgt, v) in (("ラグビーワールドカップ 2019/ 埼玉・熊谷開催記念", 0.018, 0.13), ("埼玉県・熊谷市", 0.016, -0.24)):
        text_obj("mon_plate", txt, hgt, M.get("text_dark"), c, Q(0.0, v, 0.008), (nrm[0], nrm[1], 0.0), jp=True, max_width=0.42)
    for k in range(6):                             # 試合の一覧の行(細い線で表す)
        v = 0.06 - k * 0.045
        mb.face((Q(-0.19, v - 0.006, 0.006), Q(0.19, v - 0.006, 0.006), Q(0.19, v + 0.006, 0.006), Q(-0.19, v + 0.006, 0.006))[::-1],
                M.get("text_dark"))
    mb.build("sw_monument", c)


def _nw_parking(c):
    """北西の白いかまぼこ屋根の建物と青い屋根の建物のまわりの駐車場(空中写真、surround.KG_NW_PARKING)。
    区画の白線は空中写真の車の列から(東の列は Y 35〜45 で X 125〜165、上の列は X 175〜195。間隔 2.5 m、±1 m)"""
    mb = MB()
    poly = surround.KG_NW_PARKING
    terrain.drape(mb, poly, 0.0105, M.get("asphalt"))
    white = M.get("line_white")
    for (x0, x1, y0, y1, along) in ((125.0, 165.0, 35.5, 40.5, "x"), (125.0, 165.0, 41.0, 46.0, "x"), (176.0, 196.0, 92.0, 97.0, "x"),
                                    (176.0, 196.0, 98.0, 103.0, "x")):
        x = x0
        while x <= x1 + 1e-6:
            terrain.drape(mb, [(x - 0.06, y0), (x + 0.06, y0), (x + 0.06, y1), (x - 0.06, y1)], 0.016, white)
            x += 2.5
    mb.build("nw_parking", c)
