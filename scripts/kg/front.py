"""スタンドの前の壁(グラウンド側)。10 回目に写真の寄りから作り直した。高さと位置は写真の交わり(±0.1〜0.3 m)。

- バックスタンド(写真 WS・K07・SSs・SE2): 灰色の梁(1.35〜1.87 m)と金属の平らな笠木、その下の浅い奥まり(黒いガラスの帯と低い壁)、
  前に 2 段の手すりと、うす緑の犬走り・溝・明るい舗装の板
- 北(写真 SS1・SE2): 前の床の縁の梁(0.5〜1.2 m)、暗い奥まり、9.6 m おきの太い柱と間の細い柱。列の前に低い手すり
- 南(写真 SS2・SE2・K04): 車いすのコンコースの前の厚い手すり壁(1.83 m)と、その上の細い手すり、黒い区画の札
- メイン(写真 K04・SS1): 梁(0.93〜1.80 m)、下に白い壁と横長の暗い窓(4.8 m おき)、X ±41.8 の口、中央の選手の通路と両脇の階段
"""
import math

from mathutils import Vector

from . import config, layout, materials as M
from .details import _cups, rail_u, tube_rail
from .stands import _wall
from .util import MB, coll, text_obj


def build():
    c = coll("front")
    _west(c)
    for name in ("north", "south"):
        _end(name, c)
    _east(c)


def _west(c):
    """バックスタンドの前の帯(10 回目に、直したカメラ K07 と WS・SSs・SE2 の交わりで測り直し。±0.03 m。世界座標 = 局所の u と X が同じ)。"""
    st = layout.stand("west")
    P = st["pit"]
    F = st["front_w"]
    u1, uc = F["end"], P["ramp"][0]                               # 帯の下の角、笠木が上り始める所
    mb = MB(layout.west_m())
    beam, cap, dark, jd = M.get("concrete_light"), M.get("cap_metal"), M.get("recess_dark"), M.get("joint_dark")
    y0 = st["front_y"]                                            # 笠木の前の縁
    yb, yr, yw = y0 + 0.02, y0 + 0.48, F["window_y"]
    zb, zt, zr = F["beam_z"], F["top"], F["top"] - 0.03
    zf = st["front_wall_h"]
    mb.sweep_u([(yb, zb), (yw + 0.02, zb), (yw + 0.02, zf - 0.12), (yr, zf - 0.12), (yr, zr - 0.02), (yb, zt - 0.05)][::-1], -u1, u1, beam)
    for sg in (-1, 1):                                            # 帯の下の角より外(口の前の壁の手前まで)
        q = [(sg * u1, yr, zf - 0.12), (sg * uc, yr, zf - 0.12), (sg * uc, yr, zr - 0.02), (sg * u1, yr, zr - 0.02)]
        mb.face(q[::-1] if sg > 0 else q, beam)
    # 金属の平らな笠木(前の垂れ 0.16 m、後ろの返し 5 cm)
    mb.sweep_u([(y0, zt - 0.16), (y0 + 0.02, zt - 0.16), (y0 + 0.02, zt - 0.05), (yr - 0.02, zr - 0.05), (y0 + 0.50, zr - 0.05), (y0 + 0.50, zr), (y0, zt)][::-1], -uc, uc, cap)
    mb.face(((-uc, y0 - 0.001, zt - 0.16), (uc, y0 - 0.001, zt - 0.16), (uc, y0 - 0.001, zt - 0.004), (-uc, y0 - 0.001, zt - 0.004)), M.get("cap_fascia"))
    for u in [-57.5 + 9.5833 * i for i in range(13)]:             # 梁の目地
        mb.box(u - 0.010, u + 0.010, yb - 0.004, yb, zb, zt - 0.16, jd, bottom=False)
    for u in (-28.75, 28.75):                                     # 伸び縮みの継ぎ目の茶色い当て板(写真 SS1)
        mb.box(u - 0.11, u + 0.11, y0 - 0.03, y0 + 0.02, zb - 0.12, zt + 0.01, M.get("coping_brown"))
    # 笠木の上の低い手すり(1 本の管と、根元に丸い座のある柱)と、1 列目の人のための飲み物入れ(壁の裏に 1 席ごと)
    alu = M.get("aluminium")
    ur, yp, zt_ = 63.38, 42.87, 2.34
    n = int(round(2 * ur / 0.905))
    zc = zt - 0.03 * (yp - y0) / 0.5
    for i in range(n + 1):
        u = -ur + 2 * ur * i / n
        if 0 < i < n:
            mb.cyl((u, yp, zc), (u, yp, zt_), 0.019, alu, n=8)
            mb.cyl((u, yp, zc), (u, yp, zc + 0.012), 0.045, alu, n=12, caps=True)
        uj = u + 0.05
        mb.face([(uj - 0.005, y0 - 0.001, zt + 0.002), (uj + 0.005, y0 - 0.001, zt + 0.002), (uj + 0.005, y0 + 0.501, zr + 0.002), (uj - 0.005, y0 + 0.501, zr + 0.002)], jd)
        mb.face([(uj - 0.005, y0 - 0.002, zt - 0.16), (uj + 0.005, y0 - 0.002, zt - 0.16), (uj + 0.005, y0 - 0.002, zt), (uj - 0.005, y0 - 0.002, zt)], jd)
    mb.cyl((-ur, yp, zt_), (ur, yp, zt_), 0.021, alu, n=10, caps=True)
    blk = M.get("cup_black")
    from . import seats
    for s in seats.seat_list("west"):
        if s["seg"] != 1 or s["row"] != 0 or abs(s["u"]) > uc - 0.4:
            continue
        u, d = s["u"], yr + 0.06
        mb.cyl((u, d, 1.70), (u, d, 1.79), 0.042, blk, n=12, caps=False)
        mb.cyl((u, d, 1.70), (u, d, 1.703), 0.040, blk, n=12, caps=True)
        mb.box(u - 0.012, u + 0.012, yr, d - 0.035, 1.72, 1.82, blk)
    # 梁の下の浅い奥まり: 低い暗い灰色の壁の上に、黒いガラスの帯。明るい桟 4.65 m おきと、その間の暗い柱
    lo, gl, mu, pier = M.get("band_wall"), M.get("band_glass"), M.get("aluminium"), M.get("dark_steel")
    zl = F["low_wall"]
    op = F["open"]                                                # ガラスがなく、中の廊下と階段の見える所(写真 SE2)
    for (a, b) in ((-u1, op[0]), (op[1], u1)):
        mb.box(a, b, yw, yw + 0.12, 0.0, zl, lo)
        mb.face(((a, yw + 0.03, zl), (b, yw + 0.03, zl), (b, yw + 0.03, zb), (a, yw + 0.03, zb)), gl)
    mb.box(op[0], F["gate"][0], yw, yw + 0.12, 0.0, zl, lo)
    k0 = -60.46
    for i in range(27):
        u = k0 + 4.65 * i
        if u < u1 and not op[0] + 0.2 < u < op[1] - 0.2:
            mb.box(u - 0.025, u + 0.025, yw - 0.005, yw + 0.04, zl, zb, mu)
        v = u - 2.325
        if v < u1:
            mb.box(v - 0.13, v + 0.13, yw + 0.005, yw + 0.10, zl, zb, pier)
    d1 = 45.13                                                    # 中の廊下
    mb.face(((op[0], d1, 0.0), (op[1], d1, 0.0), (op[1], d1, zb), (op[0], d1, zb)), dark)
    mb.face(((op[0], d1, zb), (op[1], d1, zb), (op[1], yw, zb), (op[0], yw, zb))[::-1], M.get("concrete"))
    mb.rect(op[0], op[1], yw, d1, 0.02, M.get("concrete_strip"))
    for u in op:
        mb.face(((u, yw, 0.0), (u, d1, 0.0), (u, d1, zb), (u, yw, zb)), dark)
    for a in [op[0] + 0.5 + 1.55 * i for i in range(int((op[1] - op[0] - 1.0) / 1.55))]:
        mb.box(a, a + 1.35, d1 - 0.03, d1 - 0.01, 0.35, 1.1, gl, bottom=False)
    # 2 段の手すり
    for z in (0.37, 0.77):
        mb.cyl((-u1, yp, z), (u1, yp, z), 0.021, alu, n=8)
    k = int(round(2 * u1 / 0.96))
    for i in range(k + 1):
        u = -u1 + 0.03 + (2 * u1 - 0.06) * i / k
        mb.cyl((u, yp - 0.03, 0.0), (u, yp - 0.03, 0.77), 0.016, alu, n=6)
    # 前の口(X −9.5)へ上る鉄の階段(写真 SS1・SE2 で廊下の中に斜めに見える)
    steel = M.get("grey_steel")
    for y in (43.35, 44.0):
        mb.bar((-14.2, y, 0.05), (-11.3, y, 1.28), 0.06, 0.2, steel)
        mb.cyl((-14.2, y, 0.85), (-12.2, y, 1.28), 0.02, steel, n=6)
    for i in range(7):
        mb.box(-14.2 + 0.41 * i, -13.9 + 0.41 * i, 43.35, 44.0, 0.1 + 0.17 * i, 0.13 + 0.17 * i, steel)
    for sg in (-1, 1):                                            # 帯の下の角(口の前の壁の小口)
        q = [(sg * u1, yb, -0.3), (sg * u1, yw + 0.2, -0.3), (sg * u1, yw + 0.2, zb), (sg * u1, yb, zb)]
        mb.face(q if sg > 0 else q[::-1], beam)
    # 足元: うす緑のコンクリートの犬走り、細い溝、明るい舗装の板(0.45 m おきの目地)、格子のふた、芝の縁の暗いすき間
    G = F["ground"]
    ya, yd, ye = G["edge"], G["pave"], G["drain"]
    mb.rect(-75.0, 75.0, ye, 45.2, 0.018, M.get("strip_green"))
    mb.rect(-75.0, 75.0, yd, ye, 0.018, M.get("paver_light"))
    mb.rect(-75.0, 75.0, ye - 0.012, ye + 0.022, 0.0195, jd)
    mb.rect(-75.0, 75.0, ya + 0.02, yd, 0.012, M.get("recess_dark"))
    for i in range(int(150 / 0.45) + 1):
        u = -75.0 + 0.45 * i
        mb.rect(u - 0.004, u + 0.004, yd, ye - 0.012, 0.0195, jd)
    for i in range(20):
        u = -55.2 - 7.8 * 2 + 7.8 * i
        if u > 75:
            break
        mb.rect(u - 0.2, u + 0.2, ya - 0.05, ye - 0.012, 0.022, M.get("grate_grey"))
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
    """南北の前(10 回目に写真 K07・SE1・SE2・SS1 で測り直し、±0.05 m): 前の通路の床 0.93 m、内の面 |X| 70.1 の低い壁(上 1.50 m)、
    壁の上の丸い手すり 1.77 m(柱 0.96 m ごと)。壁の下は部屋の高窓の奥まり。"""
    st = layout.stand(name)
    beam, dark, cop = M.get("concrete_light"), M.get("recess_dark"), M.get("coping")
    jd = M.get("joint_dark")
    F = st["front"]
    th, zt, zb, zr = F["wall_t"], F["top"], F["beam_z"], F["rail"]
    fl = st["front_wall_h"]
    a, b = st["span"]
    E = st["end_w"]
    yc = E["front"][0][1]                                      # 西の端は |Y| 37.27 で外へ折れる
    a, b = max(a, -yc), min(b, yc)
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
        w = D["inner_y"] - D["inner_t"] if D and i == 0 else 0.0
        for (p, q) in layout.subtract(u0, u1, [(-w, w)] if w else []):
            mb.box(p, q, -th, 0.0, zb, zt - 0.02, beam)
            mb.box(p, q, -th, 0.0, zt - 0.02, zt, cop)
            lo, hi = p + (0.12 if p > u0 else 0.0), q - (0.12 if q < u1 else 0.0)
            tube_rail(mb, [(lo, -0.13, zt), (hi, -0.13, zt)], zr - zt, post=0.957, r=0.022)
            js = [k * v for v in F["joints"] for k in (-1, 1)] if i == 0 else [sg * L * 0.5]
            for u in js:
                if p + 0.3 < u < q - 0.3:
                    for d in (-th - 0.004, 0.004):
                        mb.box(u - 0.009, u + 0.009, d - 0.002, d + 0.002, zb, zt, jd, bottom=False)
            # 奥まりと柱
            d1 = 1.7
            mb.face(((p, -th, zb), (p, d1, zb), (q, d1, zb), (q, -th, zb)), M.get("concrete"))
            mb.face(((p, d1, 0.0), (q, d1, 0.0), (q, d1, zb), (p, d1, zb)), dark)
            mb.rect(p, q, -0.8 - th, d1, 0.02, M.get("concrete_strip"))
            for u in piers:
                if p < u < q:
                    mb.box(u - 0.45, u + 0.45, 0.1 - th, 0.7, 0.0, zb, beam)
            ps = sorted(u for u in piers if p - 0.1 <= u <= q + 0.1)
            for x, y in zip(ps, ps[1:]):
                for f in (1 / 3, 2 / 3) if y - x < 7 else (0.25, 0.5, 0.75):
                    u = x + (y - x) * f
                    mb.box(u - 0.04, u + 0.04, 0.3 - th, 0.38 - th, 0.0, zb, M.get("grey_steel"))
            mb.box(p, q, 0.6, 0.66, 0.0, 0.18, M.get("wall_grey"))
        if i == 0:
            _wheel_marks(mb, u0, u1, fl, w)
        mb.build("front_%s_%d" % (name, i), c)
    # 西の端の、外へ折れる低い壁と手すり(写真 SS2・K07)
    from .stands import _wall
    mb = MB(layout.xf(name))
    w0 = abs(st["wall"])
    sw = 1.0 if st["wall"] < 0 else -1.0
    (x0, y0), (x1, y1) = E["front"]
    p, q = (sw * y0, x0 - w0), (sw * y1, x1 - w0)
    L = math.hypot(q[0] - p[0], q[1] - p[1])
    n = (sw * (q[1] - p[1]) / L, -abs(q[0] - p[0]) / L)       # 外(ピッチとバックスタンドの側)
    _wall(mb, p, q, zt, zt, 0.0, th, n, beam, cop)
    mb.face([(p[0], p[1], 0.0), (p[0], p[1] - th, 0.0), (p[0], p[1] - th, zt), (p[0], p[1], zt)], beam)
    mb.face([(p[0], p[1], zt), (p[0], p[1] - th, zt), (p[0] + n[0] * th, p[1] + n[1] * th, zt)][::int(-sw)], cop)
    mb.face([(p[0], p[1] - th, 0.0), (p[0] + n[0] * th, p[1] + n[1] * th, 0.0), (p[0] + n[0] * th, p[1] + n[1] * th, zt), (p[0], p[1] - th, zt)], beam)
    o = (n[0] * 0.13, n[1] * 0.13)
    tube_rail(mb, [(p[0], -0.13, zt), (p[0] + o[0], p[1] + o[1], zt), (q[0] + o[0], q[1] + o[1], zt)], zr - zt, post=0.957, r=0.022)
    mb.build("front_%s_w" % name, c)
    # 端の壁の番号「S1」「N1」(写真 K07。北は同じとみた)と目地
    mb = MB(layout.xf(name))
    (xa, ya, za), (xb, yb, zb_) = E["wall"][:2]
    m = 1.0 / math.hypot(xb - xa, yb - ya)
    nw = (layout.xf(name).to_3x3() @ Vector((sw * (xb - xa) * m, -(yb - ya) * m, 0))).normalized()
    at = lambda x, z, o=0.006: Vector((sw * (ya + (yb - ya) * (x - xa) / (xb - xa)) + sw * (xb - xa) * m * o, x - w0 - (yb - ya) * m * o, z))
    x, z, h = E["s1"]
    text_obj("end_no_" + name, "S1" if name == "south" else "N6", h, M.get("text_gate"), c, layout.xf(name) @ at(x, z), nw, wide=1.09)
    for x in E["joints"]:
        zz = za + (zb_ - za) * (x - xa) / (xb - xa)
        mb.face([at(x - 0.009, 0.9), at(x + 0.009, 0.9), at(x + 0.009, zz), at(x - 0.009, zz)], jd)
    mb.build("end_joints_" + name, c)
    if name == "south":
        _south_signs(c)


def _wheel_marks(mb, u0, u1, z, w):
    """前の通路の床の、車いすの場所の印と排水の丸いふた(写真 SE1・K07。北は南と同じとみた)。"""
    wh, gr, jd = M.get("white_paint"), M.get("grey_steel"), M.get("joint_dark")
    z += 0.004
    ok = lambda u: (abs(u) > w + 0.5) and u0 + 1.0 < u < u1 - 1.0
    n = int(max(abs(u0), abs(u1)) / 0.9) + 1
    for i in range(-n, n + 1):
        u = 0.9 * i + 0.4
        if not ok(u) or any(abs(abs(u) - q) < 1.25 for q in (14.4, 24.0, 33.6)):
            continue
        mb.rect(u - 0.13, u + 0.13, 1.27, 1.33, z, wh)
        mb.rect(u + 0.43, u + 0.47, 1.65, 1.95, z, wh)
    for v in (12.9, 19.3, 28.9, 35.0):
        for s in (-1, 1):
            if not ok(s * v):
                continue
            mb.rect(s * v - 0.006, s * v + 0.006, 0.02, 2.48, z, jd)
            for d in (0.76, 1.92):
                for o in (-0.15, 0.15):
                    mb.cyl((s * v + o, d, z - 0.02), (s * v + o, d, z + 0.002), 0.07, gr, n=12, caps=True)


def _south_signs(c):
    """コンコースの手すり壁の黒い区画の札(写真 SS1・SS2・EE: 201、204、205、210)。"""
    xf = layout.xf("south")
    mb = MB(xf)
    blk, txt = M.get("sign_black"), M.get("text_white")
    nrm = (xf.to_3x3() @ Vector((0, 1, 0))).normalized()
    for (u, num, arrow) in ((36.54, "201", "→"), (11.45, "204", "←"), (-11.45, "206", "→"), (-35.6, "210", "←")):
        s = 1.0 if arrow == "←" else -1.0                   # 席から見ると右が -u
        mb.box(u - 0.29, u + 0.29, 0.004, 0.02, 1.2, 1.46, blk)
        # 札の中身(写真 SE2・K04 の拡大): 矢印の側に小さい番号、反対の端に大きい番号と BLOCK
        text_obj("cblk_" + num, num, 0.085, txt, c, xf @ Vector((u - s * 0.17, 0.023, 1.31)), nrm)
        text_obj("cblk_t_" + num, "BLOCK", 0.03, txt, c, xf @ Vector((u - s * 0.17, 0.023, 1.4)), nrm)
        text_obj("cblk_a_" + num, arrow, 0.06, txt, c, xf @ Vector((u + s * 0.24, 0.023, 1.31)), nrm, jp=True)
        text_obj("cblk_b_" + num, {"204": "201-203", "206": "207-210", "201": "202-204", "210": "206-209"}[num], 0.04, txt, c, xf @ Vector((u + s * 0.1, 0.023, 1.31)), nrm)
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
        _cups(mb, p + 0.3, q - 0.3, 0.28, 1.64)                          # 1 列目の席の前の、飲み物入れの輪(写真 SE1・EE)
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
