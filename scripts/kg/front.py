"""スタンドの前の壁(グラウンド側)。10 回目に写真の寄りから作り直した。高さと位置は写真の交わり(±0.1〜0.3 m)。

- バックスタンド(写真 SS1・SSs・K25): 灰色の梁(1.28〜1.80 m)と茶色がかった斜めの笠木、その下の暗い奥まった廊下(窓・柱・低い灰色の壁)、
  前に 2 段の白い手すりと、白っぽいコンクリートの細い道
- 北(写真 SS1・SE2): 前の床の縁の梁(0.5〜1.2 m)、暗い奥まり、9.6 m おきの太い柱と間の細い柱。列の前に低い手すり
- 南(写真 SS2・SE2・K04): 車いすのコンコースの前の厚い手すり壁(1.83 m)と、その上の細い手すり、黒い区画の札
- メイン(写真 K04・SS1): 梁(0.93〜1.80 m)、下に白い壁と横長の暗い窓(4.8 m おき)、X ±41.8 の口、中央の選手の通路と両脇の階段
"""
import math

from mathutils import Vector

from . import config, layout, materials as M
from .details import rail_u, tube_rail
from .stands import _wall
from .util import MB, coll, text_obj


def build():
    c = coll("front")
    _west(c)
    for name in ("north", "south"):
        _end(name, c)
    _east(c)


def _west(c):
    st = layout.stand("west")
    P = st["pit"]
    u1 = P["u0"] - 0.1
    mb = MB(layout.xf("west"))
    beam, brown, dark = M.get("concrete_light"), M.get("coping_brown"), M.get("recess_dark")
    j = M.get("joint_dark")
    zb, zt = 1.28, 1.80
    mb.sweep_u([(0.0, zb), (0.35, zb), (0.35, 1.6), (0.72, 1.6), (0.72, 2.03), (0.62, 2.05), (0.0, zt)][::-1], -u1, u1, beam)
    mb.face(((-u1, -0.04, zt), (u1, -0.04, zt), (u1, 0.62, 2.056), (-u1, 0.62, 2.056)), brown)
    mb.face(((-u1, -0.04, zt - 0.07), (u1, -0.04, zt - 0.07), (u1, -0.04, zt), (-u1, -0.04, zt)), brown)
    mb.face(((-u1, 0.62, 2.056), (u1, 0.62, 2.056), (u1, 0.74, 2.04), (-u1, 0.74, 2.04)), brown)
    for u in [-57.5 + 9.5833 * i for i in range(13)]:             # 梁の目地
        mb.box(u - 0.012, u + 0.012, -0.006, 0.0, zb, zt, j, bottom=False)
    for u in (-28.75, 28.75):                                     # 伸び縮みの継ぎ目の茶色い当て板(写真 SS1)
        mb.box(u - 0.11, u + 0.11, -0.06, 0.02, zb - 0.12, zt + 0.05, brown)
    rail_u(mb, -u1, u1, 0.68, 2.04, h=0.42, post=3.0)
    # 奥まった廊下: 天井、奥の壁と窓、柱、低い灰色の壁
    d1 = 2.8
    mb.face(((-u1, d1, zb), (u1, d1, zb), (u1, 0.0, zb), (-u1, 0.0, zb))[::-1], M.get("concrete"))
    mb.face(((-u1, d1, 0.0), (u1, d1, 0.0), (u1, d1, zb), (-u1, d1, zb)), dark)
    mb.rect(-u1, u1, -0.9, d1, 0.02, M.get("concrete_strip"))
    mb.box(-u1, u1, 1.35, 1.5, 0.0, 0.42, M.get("wall_grey"))
    n = int(2 * u1 / 3.1667)
    for i in range(n + 1):
        u = -u1 + 0.35 + (2 * u1 - 0.7) * i / n
        mb.box(u - 0.08, u + 0.08, 1.36, 1.5, 0.0, zb, M.get("dark_steel"))
        if i < n:
            w = (2 * u1 - 0.7) / n
            for k in range(3):                                     # 窓(暗い廊下の奥。写真では桟だけが見える)
                a = u + 0.35 + k * (w - 0.6) / 3
                mb.box(a, a + (w - 0.6) / 3 - 0.1, d1 - 0.03, d1 - 0.01, 0.35, 1.1, M.get("glass_dark"), bottom=False)
    for z in (0.36, 0.76):
        mb.cyl((-u1, 0.12, z), (u1, 0.12, z), 0.022, M.get("aluminium"), n=6)
    k = int(2 * u1 / 2.0)
    for i in range(k + 1):
        u = -u1 + 0.05 + (2 * u1 - 0.1) * i / k
        mb.cyl((u, 0.12, 0.0), (u, 0.12, 0.76), 0.02, M.get("aluminium"), n=6)
    # 前の口(X −9.5)へ上る鉄の階段(写真 SS1・SE2 で廊下の中に斜めに見える)
    steel = M.get("grey_steel")
    for dy in (0.55, 1.2):
        mb.bar((-14.2, dy, 0.05), (-11.3, dy, 1.28), 0.06, 0.2, steel)
        mb.cyl((-14.2, dy, 0.85), (-12.2, dy, 1.28), 0.02, steel, n=6)
    for i in range(7):
        mb.box(-14.2 + 0.41 * i, -13.9 + 0.41 * i, 0.55, 1.2, 0.1 + 0.17 * i, 0.13 + 0.17 * i, steel)
    for sg in (-1, 1):                                              # 端の平らな壁の側面
        mb.face(((sg * u1, 0.0, 0.0), (sg * u1, d1, 0.0), (sg * u1, d1, zb), (sg * u1, 0.0, zb)), beam)
    mb.build("front_west", c)


def _runs(name):
    """北・南の前の線: [(原点, 向き, 外向きの法線, 長さ, 柱の位置)]。まっすぐな部分と、メインの前の壁まで斜めに続く部分(世界座標)。"""
    st = layout.stand(name)
    xf = layout.xf(name)
    a, b = st["span"]
    p, q = xf @ Vector((a, 0, 0)), xf @ Vector((b, 0, 0))
    e = Vector((math.copysign(63.6, st["wall"]), -44.1, 0))
    return p, q, e


def _end(name, c):
    st = layout.stand(name)
    south = name == "south"
    beam, dark, cop = M.get("concrete_light"), M.get("recess_dark"), M.get("coping")
    zt = st["front_wall_h"]
    zb = 0.5
    a, b = st["span"]
    # (局所の行列, u の範囲, 柱の u)。角の面は、メインの前の壁(X ±63.6, Y −44.1)まで
    runs = [(layout.xf(name), a, b, [9.65 * i for i in range(-3, 4)] + ([37.6] if a < -38 else [-37.6]))]
    cn = [n for n in layout.names() if layout.base_name(n) == name and n != name][0]
    m = layout.xf(cn)
    e = m.inverted() @ Vector((math.copysign(63.6, st["wall"]), -44.1, 0))
    sg = 1.0 if e.x > 0 else -1.0
    L = abs(e.x)
    ua, ub = sorted((0.0, sg * L))
    runs.append((m, ua, ub, [sg * 3.2, sg * 6.4]))
    D = st.get("deck")
    for i, (xf, u0, u1, piers) in enumerate(runs):
        mb = MB(xf)
        off = 0.3 if south else 0.0                                 # 南の手すり壁は床の縁から 0.3 m 外
        gaps = [(-D["return_y"], D["return_y"])] if D and i == 0 else []
        # 梁(北は床の縁、南は手すり壁までひと続き)
        for (p, q) in layout.subtract(u0, u1, gaps):
            top = 1.83 if south else zt
            mb.box(p, q, -off, 0.0 if south else 0.3, zb, top, beam)
            if south:
                mb.box(p, q, -off - 0.03, 0.03, top - 0.06, top, cop)
                tube_rail(mb, [(p + 0.15, -0.15, top), (q - 0.15, -0.15, top)], 0.42, post=1.9)
                n = max(1, int(round((q - p) / 9.6)))
                for k in range(1, n):
                    u = p + (q - p) * k / n
                    for d in (-off - 0.004, 0.004):
                        mb.box(u - 0.012, u + 0.012, d - 0.002, d + 0.002, zb, top - 0.06, M.get("joint_dark"), bottom=False)
        for (p, q) in gaps:
            mb.box(p, q, -off, 0.3, zb, zt, beam)
        # 奥まりと柱
        d1 = 2.0
        mb.face(((u0, -off, zb), (u0, d1, zb), (u1, d1, zb), (u1, -off, zb)), M.get("concrete"))
        mb.face(((u0, d1, 0.0), (u1, d1, 0.0), (u1, d1, zb), (u0, d1, zb)), dark)
        mb.rect(u0, u1, -0.8 - off, d1, 0.02, M.get("concrete_strip"))
        for u in piers:
            mb.box(u - 0.45, u + 0.45, 0.12 - off, 0.7, 0.0, zb, beam)
        ps = sorted(piers)
        for p, q in zip(ps, ps[1:]):
            for f in (1 / 3, 2 / 3) if q - p < 7 else (0.25, 0.5, 0.75):
                u = p + (q - p) * f
                mb.box(u - 0.04, u + 0.04, 0.3 - off, 0.38, 0.0, zb, M.get("grey_steel"))
        mb.box(u0, u1, 0.9, 0.96, 0.0, 0.18, M.get("wall_grey"))
        mb.build("front_%s_%d" % (name, i), c)
    if south:
        _south_signs(c)


def _south_signs(c):
    """コンコースの手すり壁の黒い区画の札(写真 SS1・SS2・EE: 201、204、205、210)。"""
    xf = layout.xf("south")
    mb = MB(xf)
    blk, txt = M.get("sign_black"), M.get("text_white")
    nrm = (xf.to_3x3() @ Vector((0, 1, 0))).normalized()
    for (u, num, arrow) in ((36.4, "201", "→"), (11.3, "204", "←"), (-11.3, "206", "→"), (-35.6, "210", "←")):
        mb.box(u - 0.36, u + 0.36, 0.004, 0.022, 1.36, 1.62, blk)
        text_obj("cblk_" + num, num, 0.12, txt, c, xf @ Vector((u, 0.026, 1.46)), nrm)
        text_obj("cblk_t_" + num, "BLOCK", 0.04, txt, c, xf @ Vector((u, 0.026, 1.57)), nrm)
        text_obj("cblk_a_" + num, arrow, 0.08, txt, c, xf @ Vector((u + (0.25 if arrow == "→" else -0.25), 0.026, 1.47)), nrm, jp=True)
    mb.build("south_signs", c)


def _east(c):
    """メインスタンドの前の壁。写真 K01 を真正面に直した立面(tools/rect.py、1 画素 2 cm)で読み、K04・K07 で確かめた(±5 cm)。
    窓は半地下の部屋の高窓。出入口と選手の通路は、奥へ下る坂(床が見えず真っ黒に写る)。壁の裾は芝の線より 0.28 m 低い。"""
    from .pitch import EAST_DROP
    st = layout.stand("east")
    beam, cop, dark = M.get("concrete_light"), M.get("coping"), M.get("recess_dark")
    white, glass, j = M.get("concrete_step"), M.get("glass_dark"), M.get("joint_dark")
    alu, blk, steel = M.get("aluminium"), M.get("black"), M.get("dark_steel")
    mb = MB(layout.xf("east"))
    U1 = 63.6
    zg = -EAST_DROP
    zb, zt0 = 0.98, 1.87
    G = [v for v in layout.voms(st) if v["seg"] == 0]
    T = st["tunnel"]
    s0, s1 = T["stair_u"]
    sb, sf = s0 + 1.55, s0 - 1.05                                         # 斜めの手すり壁の下の線の、上の端と下の端
    cuts = [(v["u0"], v["u1"]) for v in G] + [(-sb, sb)]
    prof = [(0.0, zb), (0.28, zb), (0.28, zt0), (0.0, zt0 - 0.05)]
    for (p, q) in layout.subtract(-U1, U1, cuts):
        mb.sweep_u(prof[::-1], p, q, beam)
        mb.face(((p, -0.02, zt0 - 0.045), (q, -0.02, zt0 - 0.045), (q, 0.3, zt0 + 0.008), (p, 0.3, zt0 + 0.008)), cop)
        tube_rail(mb, [(p + 0.1, 0.24, zt0), (q - 0.1, 0.24, zt0)], 0.30, post=2.4, r=0.018)
        u = math.ceil(p / 4.8) * 4.8
        while u < q:                                                     # 梁の縦の目地(4.8 m おき)
            mb.face(((u - 0.01, -0.004, zb), (u + 0.01, -0.004, zb), (u + 0.01, -0.004, zt0 - 0.05), (u - 0.01, -0.004, zt0 - 0.05)), j)
            u += 4.8
    for (p, q) in layout.subtract(-U1, U1, [(v["u0"], v["u1"]) for v in G] + [(-s0, s0)]):
        # 下の壁(0.45 m 奥)、梁の下の面、裾の低い段
        mb.face(((p, 0.0, zb), (p, 0.45, zb), (q, 0.45, zb), (q, 0.0, zb)), M.get("concrete"))
        mb.face(((p, 0.45, zg - 0.1), (q, 0.45, zg - 0.1), (q, 0.45, zb), (p, 0.45, zb)), beam)
        mb.box(p, q, -0.10, 0.45, zg - 0.1, zg + 0.09, white)
    W = [(8.55, 1.7)] + [(12.05 + 4.8 * i, 3.5) for i in range(5)] + [(35.1, 1.75), (38.0, 2.0)] + [(45.45 + 4.8 * i, 3.55) for i in range(4)]
    for sg in (-1, 1):
        for (u, w) in W:
            a, b = sg * u - w / 2, sg * u + w / 2
            mb.box(a, b, 0.435, 0.46, 0.13, 0.88, glass, bottom=False)
            n = 1 if w < 2.5 else 3
            for k in range(n + 1):
                x = a + (b - a) * k / n
                mb.box(x - 0.025, x + 0.025, 0.42, 0.45, 0.13, 0.88, steel, bottom=False)
            mb.box(a, b, 0.42, 0.45, 0.85, 0.89, steel, bottom=False)
        for u in (47.85, 57.45, 28.8, 19.2):                             # 窓 2 つごとの、縦の細い溝(雨どい)
            mb.box(sg * u - 0.11, sg * u + 0.11, 0.42, 0.452, zg + 0.09, zb, dark, bottom=False)
            mb.cyl((sg * u, 0.40, zg + 0.09), (sg * u, 0.40, zb), 0.045, M.get("grey_steel"), n=8)
    # 口(列 2 段分): 両脇の壁は前の壁とそろって始まり、奥へまっすぐ上る。奥の壁の下は 1.0 m の低い口で、床は奥へ下る
    for v in G:
        u0, u1, d1 = v["u0"], v["u1"], v["d1"]
        zt, zd = 2.95, 1.02
        for u, sg in ((u0, -1), (u1, 1)):
            _wall(mb, (u, 0.0), (u, d1), zt0, zt, zg - 0.1, 0.3, (sg, 0.0), beam, cop)
        _wall(mb, (u0 - 0.3, d1), (u1 + 0.3, d1), zt, zt, zd, 0.28, (0.0, 1.0), beam, cop)
        _ramp(mb, u0, u1, -0.05, d1 + 3.0, zg, 0.30, zd, d1, blk)
    # 選手の通路
    a, b = T["u"]
    d1, zt, zd = T["d"], T["z_top"], T["door_z"]
    steps = M.get("concrete_step")
    _wall(mb, (a - 0.3, d1), (b + 0.3, d1), zt, zt, zd, 0.3, (0.0, 1.0), beam, cop)
    _ramp(mb, a, b, 0.0, d1 + 4.0, zg - 0.12, 0.16, zd, d1, blk)
    for u, sg in ((a, -1), (b, 1)):
        pts = [(0.7, 2.20), (d1 - 0.8, zt), (d1, zt)]
        for (da, za), (db, zb_) in zip(pts, pts[1:]):
            _wall(mb, (u, da), (u, db), za, zb_, zg - 0.6, 0.3, (sg, 0.0), beam, cop)
        # 通路の脇の平らな壁(列の前の切り口。縦の目地 0.9 m おき)
        p, q = sorted((u, sg * s0))
        _wall(mb, (p, 0.7), (q, 0.7), 2.20, 2.20, zg - 0.1, 0.18, (0.0, 1.0), beam, cop)
        for k in range(1, 6):
            x = u + sg * 0.93 * k
            if abs(x) < s0:
                mb.face(((x - 0.008, 0.695, zg), (x + 0.008, 0.695, zg), (x + 0.008, 0.695, 2.2), (x - 0.008, 0.695, 2.2)), j)
        # 階段: 列の前の床(1.36 m)から s1(グラウンド)へ下りる
        n = 9
        for k in range(n):
            x0, x1 = sorted((sg * (s0 - (s0 - s1) * k / n), sg * (s0 - (s0 - s1) * (k + 1) / n)))
            mb.box(x0, x1, 0.12, 0.7, zg, zg + (1.36 - zg) * (1 - (k + 1) / (n + 1)), steps)
        # 斜めの手すり壁: 上も下も斜めの帯。上の端の下は奥の窓が見える
        slope = (zt0 - T["stair_z"]) / (s0 - s1)
        bs = (zb - zg) / (sb - sf)
        for (xa, xb) in ((sb, s0), (s0, sf), (sf, s1)):
            top = lambda x: zt0 if x >= s0 else zt0 - slope * (s0 - x)
            bot = lambda x: max(zg - 0.1, zb - bs * (sb - x))
            _wall(mb, (sg * xa, 0.0), (sg * xb, 0.0), top(xa), top(xb), (bot(xa), bot(xb)), 0.12, (0.0, 1.0), beam, cop)
        tube_rail(mb, [(sg * s0, 0.06, zt0), (sg * s1, 0.06, T["stair_z"])], 0.42, post=0.9, r=0.02)
    mb.build("front_east", c)


def _ramp(mb, u0, u1, da, db, z, slope, zd, dw, mat):
    """奥へ下る暗い坂の通路(床・天井・両脇・突き当たり)。"""
    zb = z - slope * (db - da)
    mb.face(((u0, da, z), (u1, da, z), (u1, db, zb), (u0, db, zb))[::-1], mat)
    mb.face(((u0, dw, zd), (u1, dw, zd), (u1, db, zd), (u0, db, zd)), mat)
    mb.face(((u0, db, zb), (u1, db, zb), (u1, db, zd), (u0, db, zd)), mat)
    for u in (u0 + 0.004, u1 - 0.004):
        mb.face(((u, dw, zb), (u, db, zb), (u, db, zd), (u, dw, zd)), mat)
        mb.face(((u, da, z), (u, db, zb), (u, da, zb)), mat)
