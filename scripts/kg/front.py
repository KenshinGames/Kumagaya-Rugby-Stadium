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
    st = layout.stand("east")
    beam, cop, dark = M.get("concrete_light"), M.get("coping"), M.get("recess_dark")
    white, glass = M.get("white_paint"), M.get("glass_dark")
    alu = M.get("aluminium")
    mb = MB(layout.xf("east"))
    U1 = 63.6
    zb = 0.93
    G = [v for v in layout.voms(st) if v["seg"] == 0]
    T = st["tunnel"]
    s0, s1 = T["stair_u"]
    cuts = [(v["u0"], v["u1"]) for v in G] + [(-s0, s0)]
    prof = [(0.0, zb), (0.28, zb), (0.28, 1.86), (0.0, 1.76)]
    for (p, q) in layout.subtract(-U1, U1, cuts):
        mb.sweep_u(prof[::-1], p, q, beam)
        mb.face(((p, -0.02, 1.765), (q, -0.02, 1.765), (q, 0.3, 1.868), (p, 0.3, 1.868)), cop)
        tube_rail(mb, [(p + 0.1, 0.24, 1.86), (q - 0.1, 0.24, 1.86)], 0.32, post=2.4)
        # 下の白い壁(0.45 m 奥)、梁の下の面、裾の白い段、窓
        mb.face(((p, 0.0, zb), (p, 0.45, zb), (q, 0.45, zb), (q, 0.0, zb)), M.get("concrete"))
        mb.face(((p, 0.45, 0.0), (q, 0.45, 0.0), (q, 0.45, zb), (p, 0.45, zb)), beam)
        mb.box(p, q, -0.12, 0.45, 0.0, 0.1, white)
    for sg in (-1, 1):
        for u in [9.0] + [12.63 + 4.8 * i for i in range(6)] + [45.83 + 4.8 * i for i in range(4)]:
            w = 1.7 if u == 9.0 else 3.55
            a, b = sg * u - w / 2, sg * u + w / 2
            if abs(b) > U1 - 0.3 and abs(a) > U1 - 0.3:
                continue
            mb.box(a, b, 0.435, 0.46, 0.13, 0.83, glass, bottom=False)
            for k in range(3):
                x = a + (b - a) * k / 2
                mb.box(x - 0.03, x + 0.03, 0.42, 0.45, 0.13, 0.83, M.get("dark_steel"), bottom=False)
            mb.box(a, b, 0.42, 0.45, 0.80, 0.84, M.get("dark_steel"), bottom=False)
    # X ±41.8 の口(グラウンドの高さの通り抜け。両脇の壁は段なりに上り、後ろの壁の上は 2.9 m)
    for v in G:
        u0, u1, d1 = v["u0"], v["u1"], v["d1"]
        zt = 2.92
        for u, sg in ((u0, -1), (u1, 1)):
            pts = [(-0.35, 1.05), (0.0, 1.80), (d1 - 0.7, zt), (d1, zt)]
            for (da, za), (db, zb_) in zip(pts, pts[1:]):
                _wall(mb, (u, da), (u, db), za, zb_, 0.0, 0.3, (sg, 0.0), beam, cop)
        _wall(mb, (u0 - 0.3, d1), (u1 + 0.3, d1), zt, zt, 2.05, 0.28, (0.0, 1.0), beam, cop)
        mb.face(((u0, 0.0, 0.015), (u1, 0.0, 0.015), (u1, d1 + 3.0, 0.015), (u0, d1 + 3.0, 0.015)), M.get("concrete_strip"))
        for u, f in ((u0, 1), (u1, -1)):
            q = ((u, d1, 0.0), (u, d1 + 3.0, 0.0), (u, d1 + 3.0, 2.05), (u, d1, 2.05))
            mb.face(q[::f], M.get("wall_dark"))
        mb.face(((u0, d1 + 3.0, 0.0), (u1, d1 + 3.0, 0.0), (u1, d1 + 3.0, 2.05), (u0, d1 + 3.0, 2.05)), M.get("black"))
        mb.face(((u0, d1, 2.05), (u1, d1, 2.05), (u1, d1 + 3.0, 2.05), (u0, d1 + 3.0, 2.05))[::-1], M.get("wall_dark"))
    # 選手の通路: 奥の壁と暗い口、両脇の壁(上が段なりに上る)、列から下りる階段と斜めの前の壁
    a, b = T["u"]
    d1, zt, zd = T["d"], T["z_top"], T["door_z"]
    steps = M.get("concrete_step")
    _wall(mb, (a - 0.3, d1), (b + 0.3, d1), zt, zt, zd, 0.3, (0.0, 1.0), beam, cop)
    um = (a + b) / 2
    for (p, q) in ((a, um - 1.35), (um + 1.35, b)):
        mb.box(p, q, d1 - 0.02, d1 + 0.2, 0.0, zd, beam)
    mb.face(((um - 1.35, d1 + 2.5, 0.0), (um + 1.35, d1 + 2.5, 0.0), (um + 1.35, d1 + 2.5, zd), (um - 1.35, d1 + 2.5, zd)), M.get("black"))
    mb.face(((um - 1.35, d1, zd), (um + 1.35, d1, zd), (um + 1.35, d1 + 2.5, zd), (um - 1.35, d1 + 2.5, zd))[::-1], M.get("wall_dark"))
    mb.rect(a, b, -0.2, d1 + 2.5, 0.015, M.get("concrete_strip"))
    for u, sg in ((a, -1), (b, 1)):
        pts = [(0.7, 2.25), (d1 - 0.8, zt), (d1, zt)]
        for (da, za), (db, zb_) in zip(pts, pts[1:]):
            _wall(mb, (u, da), (u, db), za, zb_, 0.0, 0.3, (sg, 0.0), beam, cop)
        # 通路の脇の平らな壁(列の前の切り口)
        p, q = sorted((u, sg * s0))
        mb.face(((p, 0.7, 0.0), (q, 0.7, 0.0), (q, 0.7, 1.36), (p, 0.7, 1.36)), beam)
        _wall(mb, (p, 0.7), (q, 0.7), 2.25, 2.25, 1.2, 0.18, (0.0, 1.0), beam, cop)
        # 階段: s0(床 1.36 m)から s1(グラウンド)へ下りる
        n = 8
        for k in range(n):
            x0, x1 = sorted((sg * (s0 - (s0 - s1) * k / n), sg * (s0 - (s0 - s1) * (k + 1) / n)))
            mb.box(x0, x1, 0.12, 0.7, 0.0, 1.36 * (1 - (k + 1) / (n + 1)), steps)
        _wall(mb, (sg * s0, 0.0), (sg * (s1 + 0.1), 0.0), 1.80, T["stair_z"], 0.0, 0.14, (0.0, 1.0), beam, cop)
        tube_rail(mb, [(sg * s0, 0.07, 1.80), (sg * (s1 + 0.1), 0.07, T["stair_z"])], 0.45, post=0.9)
    mb.build("front_east", c)
