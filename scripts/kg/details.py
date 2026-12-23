"""⑤細部: 縦通路の段、出入口の箱、横通路の手すり。10 回目に写真の寄り(SSs・SE2・SS1・K04・EE・K25)から作り直した。"""
import math

from mathutils import Vector

from . import config, layout, materials as M
from .util import MB, coll, text_obj


def tube_rail(mb, pts, h, mat=None, post=1.6, r=0.026, mid=None, posts=True):
    """床の点の列 pts に沿う丸い手すり(高さ h)。mid があれば、その高さの中桟も。"""
    mat = mat or M.get("aluminium")
    up = [(p[0], p[1], p[2] + h) for p in pts]
    for a, b in zip(up, up[1:]):
        mb.cyl(a, b, r, mat, n=8)
    if mid:
        for a, b in zip(pts, pts[1:]):
            mb.cyl((a[0], a[1], a[2] + mid), (b[0], b[1], b[2] + mid), r * 0.7, mat, n=6)
    if posts:
        for a, b in zip(pts, pts[1:]):
            L = math.dist(a, b)
            if L < 0.2:
                continue
            n = max(1, int(round(L / post)))
            for i in range(n + 1):
                q = [p + (s - p) * i / n for p, s in zip(a, b)]
                mb.cyl(q, (q[0], q[1], q[2] + h), 0.02, mat, n=6)


def rail_u(mb, u0, u1, d, z, h=1.1, mat=None, post=1.5):
    if u1 - u0 > 0.3:
        tube_rail(mb, [(u0, d, z), (u1, d, z)], h, mat, post, mid=h * 0.5)


def rail_line(mb, p0, p1, h=1.0, mat=None, post=1.5):
    tube_rail(mb, [p0, p1], h, mat, post)


def _loop_rail(mb, u0, u1, d, z, h, mat, step=0.845, r1=0.024):
    """西の横通路の手すり(写真 K08): 磨いた管 1 本で、ブロックの両端が丸く下りる。柱 0.845 m おき、根元に丸い座。中の桟はない。"""
    if u1 - u0 < 0.8:
        return
    r = 0.12
    pts = [(u0, d, z), (u0, d, z + h - r)]
    for i in range(1, 6):
        a = math.pi / 2 * i / 5
        pts.append((u0 + r - r * math.cos(a), d, z + h - r + r * math.sin(a)))
    pts += [(u0 + u1 - p[0], d, p[2]) for p in reversed(pts)]
    for a, b in zip(pts, pts[1:]):
        mb.cyl(a, b, r1, mat, n=10)
    n = max(1, int(round((u1 - u0) / step)))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        if 0 < i < n:
            mb.cyl((u, d, z), (u, d, z + h), r1 - 0.003, mat, n=8)
        mb.cyl((u, d, z), (u, d, z + 0.008), 0.05, mat, n=12, caps=True)


def _baluster_rail(mb, u0, u1, d, z, h, mat):
    """縦の細い格子の手すり(メインの横通路の前。写真 EE・K04)。"""
    if u1 - u0 < 0.5:
        return
    for zz, r in ((h, 0.026), (0.12, 0.016)):
        mb.cyl((u0, d, z + zz), (u1, d, z + zz), r, mat, n=6)
    n = max(1, int(round((u1 - u0) / 0.13)))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        big = i % 12 == 0
        w = 0.02 if big else 0.007
        mb.box(u - w, u + w, d - w, d + w, z + (0.0 if big else 0.12), z + h, mat, bottom=False)


# 出入口の寸法(写真の交わり): 前の壁の高さ、後ろの壁の上、口の上の端、床の下がり(奥の床の高さ)
GATE = {
    ("east", 2): dict(front=5.88, top=8.11, lintel=7.2, zback=4.735, text=0.78),
    # 南北は 10 回目に SE2・K25 で測り直し: 両脇の壁の上は、横通路の縁(北の下は前の壁)まで真っすぐ下る。番号は横の壁 0.85 m・奥の壁 0.62 m
    ("north", 2): dict(front=5.7, top=7.72, lintel=5.95, zback=3.7, text=0.8, text_b=0.62, df=-0.55),
    ("south", 2): dict(front=5.7, top=7.72, lintel=5.95, zback=3.7, text=0.8, text_b=0.62, df=-0.55),
    ("north", 0): dict(front=1.5, top=3.9, lintel=2.95, zback=0.9, text=0.75, text_b=0.62, df=-1.9),
    ("facet", 0): dict(front=2.05, top=3.9, lintel=2.95, zback=0.9, text=0.9, df=-0.12),
}


def _exit_sign(mb, u, d, z):
    mb.box(u - 0.17, u + 0.17, d - 0.07, d, z - 0.17, z + 0.17, M.emissive("exit_green", (0.02, 0.42, 0.16, 1.0), 0.25, 2.0, base=(0.02, 0.24, 0.10, 1.0)))
    mb.box(u - 0.07, u + 0.05, d - 0.075, d - 0.07, z - 0.1, z + 0.1, M.emissive("exit_white", (0.9, 1.0, 0.92, 1.0), 0.3, 2.5), bottom=False)


def _cups(mb, u0, u1, d, z):
    """後ろの壁の裏に並ぶドリンクの輪(写真 SE2: 出入口の後ろの列の前)。"""
    n = int((u1 - u0) / 0.45 + 0.01)
    a = (u0 + u1) / 2 - (n - 1) * 0.225
    for i in range(n):
        u = a + 0.45 * i
        mb.cyl((u, d + 0.09, z - 0.05), (u, d + 0.09, z + 0.05), 0.055, M.get("cup_black"), n=10)
        mb.box(u - 0.03, u + 0.03, d, d + 0.05, z - 0.03, z + 0.03, M.get("cup_black"))


def _gate(mb, c, xf, st, v):
    """両脇の壁の間を奥へ入る出入口(メイン・北・南)。壁の上は明るい笠木で、前は低く、段なりに上って、後ろの壁の高さで水平になる。"""
    from .stands import _wall
    south_north = st["_base"] in ("north", "south")
    G = GATE[("facet", 0) if south_north and st["_k"] is not None else (st["_base"], v["seg"])]
    wall, cop, stp = M.get("concrete_light"), M.get("coping"), M.get("concrete_step")
    u0, u1, d0, d1, t = v["u0"], v["u1"], v["d0"], v["d1"], v["t"]
    zf, zt = v["zf"], G["top"]
    df = d0 - 0.05 if v["seg"] else d0 - 0.12
    db = d1 - 0.3                                              # 後ろの壁の前の面
    for u, sg in ((u0, -1.0), (u1, 1.0)):
        pts = [(df, G["front"]), (df + 0.35, G["front"]), (db - 0.45, zt), (d1, zt)]
        if south_north:
            pts = [(d0 + G["df"], G["front"]), (db + 0.01, zt - 0.09)]
        for (da, za), (dd, zb) in zip(pts, pts[1:]):
            _wall(mb, (u, da), (u, dd), za, zb, min(zf, G["zback"]) - 0.3, t, (sg, 0.0), wall, cop)
    _wall(mb, (u0 - t, db), (u1 + t, db), zt, zt, G["lintel"], 0.3, (0.0, 1.0), wall, cop)
    # 床(段で下りる)と、口の中
    n = max(1, int(round((zf - G["zback"]) / 0.17)))
    L = db - d0
    for k in range(n):
        a, b = d0 + L * k / n, d0 + L * (k + 1) / n
        z = zf - (zf - G["zback"]) * (k + (1 if n > 1 else 0)) / n
        mb.box(u0, u1, a, b, z - 0.25, z + 0.004, stp)
    zb, zl = G["zback"], G["lintel"]
    dk = M.get("wall_dark")
    d2 = d1 + (3.5 if not v["open_stair"] else 0.05)                # 外の階段へ抜ける口は奥が開いている(写真 K02 で空が見える)
    if not v["open_stair"]:
        mb.face(((u0, d2, zb), (u1, d2, zb), (u1, d2, zl), (u0, d2, zl)), M.get("black"))
    mb.face(((u0, db, zb), (u1, db, zb), (u1, d2, zb), (u0, d2, zb)), stp)
    if v["open_stair"]:
        dk = wall
    mb.face(((u0, db, zl), (u0, d2, zl), (u1, d2, zl), (u1, db, zl)), dk)
    for u, f in ((u0, 1), (u1, -1)):
        mb.face(((u, db, zb), (u, d2, zb), (u, d2, zl), (u, db, zl))[::f], dk)
    um = (u0 + u1) / 2
    _exit_sign(mb, um, db, zl + (0.35 if zt - zl > 0.7 else 0.3))
    if v["seg"]:
        _cups(mb, u0, u1, d1, zt - 0.22)
    if v["no"]:
        R = xf.to_3x3()
        zz = min(zf + 1.75, (G["front"] + zt) / 2 - 0.45)
        for u, sg in ((u0, 1.0), (u1, -1.0)):                  # 両脇の壁の内の面に大きな番号
            p = xf @ Vector((u + sg * 0.012, d0 + (d1 - d0) * 0.46, zz))
            if south_north:
                p.z = zf + 0.42 + G["text"] / 2 + 0.25
            text_obj("gate_no_%s_%d" % (v["no"], int(sg)), v["no"], G["text"], M.get("text_gate"), c, p, (R @ Vector((sg, 0, 0))).normalized())
        if G.get("text_b"):                                     # 奥の壁の番号(写真 K25)
            text_obj("gate_nb_" + v["no"], v["no"], G["text_b"], M.get("text_gate"), c, xf @ Vector((um - 0.25 * (u1 - u0), db - 0.012, zt - 0.62)), (R @ Vector((0, -1, 0))).normalized())


def _metal_cop(mb, u0, u1, prof, joints=(), th=0.07, caps=True):
    """金属の笠木。prof は上の面の線 [(d, z), …](前から後ろへ)、u0〜u1 は幅。joints は目地の (d, z) か ('u', 値)。"""
    m, jd = M.get("coping_metal"), M.get("joint_dark")
    for (da, za), (dd, zb) in zip(prof, prof[1:]):
        mb.face(((u0, da, za), (u1, da, za), (u1, dd, zb), (u0, dd, zb)), m)
        mb.face(((u0, da, za - th), (u0, da, za), (u0, dd, zb), (u0, dd, zb - th)), m)
        mb.face(((u1, dd, zb - th), (u1, dd, zb), (u1, da, za), (u1, da, za - th)), m)
        mb.face(((u0, da, za - th), (u0, dd, zb - th), (u1, dd, zb - th), (u1, da, za - th)), m)
    if caps:
        (da, za), (dd, zb) = prof[0], prof[-1]
        mb.face(((u0, da, za - th), (u1, da, za - th), (u1, da, za), (u0, da, za)), m)
        mb.face(((u1, dd, zb - th), (u0, dd, zb - th), (u0, dd, zb), (u1, dd, zb)), m)
    e, w = 0.002, 0.007
    for j in joints:
        if j[0] == "u":                                                  # 奥の笠の目地(前後に走る)
            (da, za), (dd, zb) = prof[0], prof[-1]
            for q in (j[1],):
                mb.box(q - w, q + w, da - e, dd + e, za - th - e, za + e, jd, bottom=False)
        else:
            d, z = j
            mb.box(u0 - e, u1 + e, d - w, d + w, z - th - e, z + e, jd, bottom=False)


def _row_guide(mb, c, name, at, nrm, sg):
    """出入口の内の壁の列の案内(写真 K08): 奥の側に「40〜18」、段の線と両端の矢印、前の側に「17〜1」。
    at(d, z) は壁の面の点、sg は壁の内の面が向く u の向き。"""
    ink = M.get("text_gate")
    u = at[0] + sg * 0.004
    y0, z0 = at[1], at[2]
    k = 0.0025                                                           # 写真 1 画素の長さ
    P = [(0, 0), (38, 0), (38, 25), (63, 25), (63, 52), (136, 52), (136, 80), (163, 80), (163, 105), (198, 105)]
    P = [(y0 - x * k, z0 - y * k) for x, y in P]
    w = 0.005

    def seg(a, b):
        (d0, za), (d1, zb) = a, b
        L = math.hypot(d1 - d0, zb - za)
        n = (-(zb - za) / L * w, (d1 - d0) / L * w)
        q = [(u, d0 + n[0], za + n[1]), (u, d1 + n[0], zb + n[1]), (u, d1 - n[0], zb - n[1]), (u, d0 - n[0], za - n[1])]
        mb.face(q if sg > 0 else q[::-1], ink)
        mb.face(q[::-1] if sg > 0 else q, ink)
    for a, b in zip(P, P[1:]):
        ex = lambda p, q: (p[0] + math.copysign(w, p[0] - q[0]) if abs(p[0] - q[0]) > 1e-6 else p[0], p[1] + math.copysign(w, p[1] - q[1]) if abs(p[1] - q[1]) > 1e-6 else p[1])
        seg(ex(a, b), ex(b, a))
    for p, s in ((P[0], -1), (P[-1], 1)):                                # 矢じり
        for v in (-1, 1):
            seg(p, (p[0] + s * 0.034, p[1] + v * 0.034))
    R = nrm[1]
    for t, dy, dz, h in (("40", 0.085, 0.082, 0.105), ("18", 0.085, -0.095, 0.105), ("17", -0.57, -0.175, 0.105), ("1", -0.57, -0.35, 0.105)):
        text_obj("%s_%s" % (name, t), t, h, ink, c, nrm[0] @ Vector((u, y0 + dy, z0 + dz)), R)
    for dy, z in ((0.085, 0.0), (-0.57, -0.265)):                        # 「〜」
        seg((y0 + dy + 0.008, z0 + z + 0.018), (y0 + dy - 0.004, z0 + z + 0.002))
        seg((y0 + dy + 0.004, z0 + z - 0.002), (y0 + dy - 0.008, z0 + z - 0.018))


# バックスタンドの出入口の箱(写真 K08 の W9 を、席・手すりと一緒に解いたカメラで読んだ。±2 cm)。d は前の壁の線から、z は芝から
WBOX = dict(front=(17.643, 7.762), bend=(20.156, 8.861), back=(20.411, 8.904), joint=(18.916, 8.317), cop=0.33, over=0.025, wall=0.28,
            panel=((17.696, 7.113), (20.263, 8.151), (20.263, 8.212), (20.392, 8.215)), lintel=7.76, floor=4.6, slope=0.63)


def _west_box(mb, c, xf, st, v):
    """バックスタンドの出入口(写真 K08・K25・SSs): ブロックいっぱいの、上の開いた浅い箱。笠木は艶のある金属で、両脇は一直線に前へ下がり、
    後ろは平ら。外の面は段より 1 cm 出た板で、下の縁が段の勾配にそう。後ろの壁の下が口で、横通路から段で下りる。"""
    B = WBOX
    wall, base, stp = M.get("concrete_light"), M.get("concrete_wall_base"), M.get("concrete_step")
    um = (v["u0"] + v["u1"]) / 2
    ho = (v["u1"] - v["u0"]) / 2 + v["t"]                                # 笠木の外の縁まで
    hw = ho - B["over"]                                                  # 壁の外の面
    hi = hw - B["wall"]                                                  # 壁の内の面
    (df, zf_), (dn, zn_), (db, zb_) = B["front"], B["bend"], B["back"]
    zw, d0 = v["zf"], v["d0"]
    th = 0.07
    wide = hi > 1.8
    for sg in (-1.0, 1.0):
        a, b = sorted((um + sg * (ho - B["cop"]), um + sg * ho))
        _metal_cop(mb, a, b, [(df, zf_), (dn, zn_)], [B["joint"]])
        ui, uo = um + sg * hi, um + sg * hw
        dfw, dbw = df + B["over"], db - B["over"]
        top = lambda d: min(zf_ + (zn_ - zf_) * (d - df) / (dn - df), zb_) - th + 0.002
        ds = [dfw, dn, dbw]
        for p, q in zip(ds, ds[1:]):
            # 内の面
            F = ((ui, p, zw - 2.2), (ui, q, zw - 2.2), (ui, q, top(q)), (ui, p, top(p)))
            mb.face(F if sg < 0 else F[::-1], wall)
        # 外の面: 板(下の縁は段の勾配)と、その下の奥まった壁
        (p0, q0), (p1, q1), (p2, q2), (p3, q3) = B["panel"]
        out = [(dfw, q0 + (dfw - p0) * 0.4), (p1, q1), (p2, q2), (dbw, q3), (dbw, top(dbw)), (dn, top(dn)), (dfw, top(dfw))]
        F = [(uo, d, z) for d, z in out]
        mb.face(F if sg > 0 else F[::-1], wall)
        ur = uo - sg * 0.014
        F = [(ur, dfw + 0.01, zw - 0.4), (ur, dbw - 0.01, zw - 0.4), (ur, dbw - 0.01, q3 + 0.05), (ur, p1, q1 + 0.05), (ur, dfw + 0.01, q0 + 0.05)]
        mb.face(F if sg > 0 else F[::-1], base)
        for (d, z), (e, y) in zip(out[:3], out[1:4]):                    # 板の下の縁の厚み
            F = ((uo, d, z), (ur, d, z), (ur, e, y), (uo, e, y))
            mb.face(F if sg > 0 else F[::-1], M.get("joint_dark"))
        # 前の小口
        a, b = sorted((ui, uo))
        mb.face(((a, dfw, zw - 0.05), (b, dfw, zw - 0.05), (b, dfw, top(dfw)), (a, dfw, top(dfw))), wall)
        # 内の手すり(磨いた管、段と同じ勾配)と、前の端の灰色の柱
        r = M.get("stainless")
        ur = um + sg * (hi - 0.075)
        rz = lambda d: 7.43 - (d - 17.735) * B["slope"]
        mb.cyl((ur, 17.735, rz(17.735)), (ur, 20.9, rz(20.9)), 0.019, r, n=10, caps=True)
        for d in (17.99, 19.2, 20.4):
            mb.cyl((ur, d, rz(d)), (ur, d, rz(d) - 0.07), 0.009, r, n=6)
            mb.cyl((ur, d, rz(d) - 0.07), (ui, d, rz(d) - 0.07), 0.009, r, n=6)
            mb.box(min(ui, ui - sg * 0.008), max(ui, ui - sg * 0.008), d - 0.03, d + 0.03, rz(d) - 0.10, rz(d) - 0.04, r)
        mb.box(min(ui, ui - sg * 0.06), max(ui, ui - sg * 0.06), 17.68, 17.78, zw, zw + 0.53, M.get("grey_steel"))
        # 番号(奥の側の上)と列の案内
        nrm = (xf.to_3x3() @ Vector((-sg, 0, 0))).normalized()
        if v["no"]:
            text_obj("gate_ns_%s_%d" % (v["no"], int(sg)), v["no"], 0.56, M.get("text_gate"), c, xf @ Vector((ui - sg * 0.004, 19.69, 7.93)), nrm, wide=1.13)
        if wide:
            _row_guide(mb, c, "guide_%s_%d" % (v["no"], int(sg)), (ui, 18.402, 7.818), (xf, nrm), -sg)
    # 奥の笠木・壁(両脇の壁の外の面まで通る)
    _metal_cop(mb, um - ho, um + ho, [(dn - 0.01, zb_), (db, zb_)], [("u", um - ho / 3), ("u", um + ho / 3)] if wide else [("u", um)])
    di = dn + 0.02
    zl = B["lintel"] if wide else 7.32                                    # 両端の W1・W10 は口の上の縁が低い(写真 K25)
    a, b = um - hw + 0.001, um + hw - 0.001
    zt = zb_ - th + 0.002
    mb.face(((um - hi, di, zl), (um + hi, di, zl), (um + hi, di, zt), (um - hi, di, zt)), wall)
    zo = [r for r in layout.treads(st) if r["d0"] >= v["d1"] - 1e-6][0]["z"] - 0.2
    mb.face(((b, db - B["over"], zo), (a, db - B["over"], zo), (a, db - B["over"], zt), (b, db - B["over"], zt)), wall)
    # 口: 段で外の通路の床まで下りる
    n = int(round((zw - B["floor"]) / 0.167))
    tr = 0.167 / B["slope"]
    ds = d0 - 0.02
    for k in range(n):
        z = zw - (zw - B["floor"]) * (k + 1) / n
        a = ds + tr * k
        mb.box(um - hi, um + hi, a, a + tr + (3.0 if k == n - 1 else 0.0), z - 0.3, z, stp)
        mb.box(um - hi, um + hi, a, a + 0.04, z + 0.001, z + 0.003, M.get("dark_steel"), bottom=False) if k else None
    dk = M.get("wall_dark")
    d2 = ds + tr * n + 3.0
    zb = B["floor"]
    if wide:                                                             # 真ん中の手すり
        r = M.get("stainless")
        mb.cyl((um, 17.735, rz(17.735)), (um, 20.9, rz(20.9)), 0.019, r, n=10, caps=True)
        for d in (17.80, 19.3, 20.8):
            mb.cyl((um, d, rz(d)), (um, d, rz(d) - 0.85), 0.017, r, n=8)
    mb.face(((um - hi, d2, zb), (um + hi, d2, zb), (um + hi, d2, zl), (um - hi, d2, zl)), M.get("black"))
    mb.face(((um - hi, di, zl), (um - hi, d2, zl), (um + hi, d2, zl), (um + hi, di, zl)), dk)
    for u, f in ((um - hi, 1), (um + hi, -1)):
        mb.face(((u, db - 0.03, zb), (u, d2, zb), (u, d2, zl), (u, db - 0.03, zl))[::f], dk)
    _exit_sign(mb, um, di, 8.12 if wide else 7.61)
    if v["no"]:
        # 奥の壁の大きな番号(写真 K25、2025 年。W2・W4〜W6 で読んで ±3 cm): 字の高さ 57 cm。広い箱は、北の半分では右、南の半分では左へ 1.4 m 寄る
        text_obj("gate_no_" + v["no"], v["no"], 0.57, M.get("text_gate"), c,
                 xf @ Vector((um + (math.copysign(1.4, um) if wide else 0.0), di - 0.004, 8.34)), (xf.to_3x3() @ Vector((0, -1, 0))).normalized(), wide=1.17)
    # 後ろの壁の裏の輪(前の列の席の輪と同じ高さ・間隔)
    rows = [t for t in layout.treads(st) if t["kind"] == "row" and t["d1"] <= v["d1"] + 1e-6]
    _cups(mb, um - ho, um + ho, db - B["over"], rows[-1]["z"] + 0.65)
    # 前の排水の格子(写真 K08: 幅 0.2 m、箱の幅いっぱい、細い棒が横通路にそって並ぶ)
    g0, g1 = 17.23, 17.42
    mb.box(um - hi, um + hi, g0, g1, zw - 0.02, zw + 0.003, M.get("black"), bottom=False)
    nb = 5
    for k in range(nb):
        x = g0 + (g1 - g0) * (k + 0.5) / nb
        mb.box(um - hi, um + hi, x - 0.012, x + 0.012, zw, zw + 0.006, M.get("grating"), bottom=False)


def _west_mouth(mb, st, v):
    """バックスタンドの下段の前の口(X −9.5。写真 SS1・SE2・K25): 白い壁の浅い箱で、下の廊下から上ってくる。"""
    from .stands import _wall
    wall, cop, stp = M.get("concrete_light"), M.get("coping"), M.get("concrete_step")
    u0, u1, d1, t = v["u0"], v["u1"], v["d1"], v["t"]
    top = 3.05
    for u, sg in ((u0, -1.0), (u1, 1.0)):
        for (da, za), (dd, zb) in (((0.95, 2.35), (1.4, 2.4)), ((1.4, 2.4), (d1 - 0.5, top)), ((d1 - 0.5, top), (d1, top))):
            _wall(mb, (u, da), (u, dd), za, zb, 0.0, t, (sg, 0.0), wall, cop)
    _wall(mb, (u0 - t, d1 - 0.25), (u1 + t, d1 - 0.25), top, top, 0.0, 0.25, (0.0, 1.0), wall, cop)
    mb.face(((u0, 0.72, 1.6), (u1, 0.72, 1.6), (u1, 1.35, 1.6), (u0, 1.35, 1.6)), stp)
    mb.face(((u0, 1.35, 0.3), (u1, 1.35, 0.3), (u1, 1.35, 1.6), (u0, 1.35, 1.6))[::-1], wall)
    mb.face(((u0, 1.35, 0.3), (u1, 1.35, 0.3), (u1, d1, 0.3), (u0, d1, 0.3)), M.get("concourse_dark"))


def _noses(name, c):
    """南北の上段の床の目地(写真 SSs の寄りで読んだ): 段を横切る 6.05 m おきの継ぎ目と、最後列の床だけにある、縁から 15 cm 後ろの溝と 2.4 m おきの細い目地。茶色くよごれている。"""
    from .stands import row_cuts
    st = layout.stand(name)
    if st["_base"] in ("east", "west"):
        return
    T = layout.treads(st)
    dmax = layout.reach(st)
    xf = layout.xf(name)
    mb = MB(xf)
    j = M.get("joint_brown")
    r2 = math.sqrt(0.5)
    def val(u):
        """継ぎ目を読んだ軸(南の世界座標。北は鏡)。"""
        p = xf @ Vector((u, 90.0, 0.0))
        x, y = -abs(p.x), p.y
        return y if st["_k"] is None else (x - y) * r2
    v0, k = val(0.0), val(1.0) - val(0.0)
    org = -38.52 if st["_k"] is None else -17.25
    rows = [t for t in T if t["kind"] == "row" and t["seg"] > layout.cross_seg(st) and t["d1"] <= dmax + 1e-6]
    def cross(d0, d1, z, step, o, w):
        a, b = (max(p) if i == 0 else min(p) for i, p in enumerate(zip(layout.u_range(st, d0 + 0.001), layout.u_range(st, d1 - 0.001))))
        for n in range(-30, 31):
            u = (org + o + step * n - v0) / k
            if a + 0.05 < u < b - 0.05 and not any(q < u < r for q, r in row_cuts(st, t)):
                mb.face(((u - w, d0, z), (u + w, d0, z), (u + w, d1, z), (u - w, d1, z)), j)
    for t in rows:
        z = t["z"] + 0.0016
        cross(t["d0"] + 0.002, t["d1"], z, 6.05, 0.0, 0.006)
    t = rows[-1]
    z = t["z"] + 0.0018
    d = t["d0"] + 0.15
    a, b = layout.u_range(st, d)
    for u0, u1 in layout.subtract(a, b, row_cuts(st, t)):
        mb.face(((u0, d - 0.007, z), (u1, d - 0.007, z), (u1, d + 0.007, z), (u0, d + 0.007, z)), j)
    cross(d, t["d1"], z, 2.42, 0.25, 0.005)
    if not mb.empty():
        mb.build("noses_" + name, c)


def _aisles(name, c):
    """縦通路(写真 EE: 段の半分の高さの、コンクリートの小さな段が前の縁に置かれる)と、折れ目にそう斜めの通路。"""
    st = layout.stand(name)
    T = layout.treads(st)
    V = layout.voms(st)
    f = layout.folds(st)
    fw = st["aisle_w"] / 2 + 0.03                                         # 段は両脇の席の端の下まで入る(写真 K08)
    mb = MB(layout.xf(name))
    step = M.get("concrete_light")
    from .stands import row_cuts
    dmax = layout.reach(st)
    for t, t2 in zip(T, T[1:]):
        ru, d1 = t2["z"] - t["z"], t["d1"]
        if ru <= 0.05 or d1 > dmax + 1e-6 or (st.get("back_in") and t2 is T[-1]):      # 南北の最後列の後ろはすぐ壁(写真 SSs)
            continue
        dB = d1 - (0.45 if st["_base"] == "west" else 0.33)              # 段の奥行き(写真 K08・WS では踏み面のちょうど半分)
        a0, b0 = layout.u_range(st, t["d0"] + 1e-4)
        a1, b1 = layout.u_range(st, d1 - 1e-4)
        k = (dB - t["d0"]) / (d1 - t["d0"])
        am, bm = a0 + (a1 - a0) * k, b0 + (b1 - b0) * k
        if min(b0 - a0, b1 - a1) < 2 * fw + 0.3:
            continue
        lanes = []
        for u, w in layout.aisles(st, t["seg"]):
            if a1 + 0.2 < u < b1 - 0.2:
                lanes.append((u - w / 2, u + w / 2, u - w / 2, u + w / 2))
        west = bool(st.get("fold_gap"))
        g = layout.fold_gap(st, t["seg"]) if west else (fw, fw)              # 折れ目の通路(西は片側に寄る)と、端の壁ぎわの通路
        if (f[0] or west) and g[0] > 0.4:
            lanes.append((am, am + g[0], a1, a1 + g[0]))
        if (f[1] or west) and g[1] > 0.4:
            lanes.append((bm - g[1], bm, b1 - g[1], b1))
        cuts = [(p - 0.31, q + 0.31) for (p, q) in row_cuts(st, t)]
        for (p0, q0, p1, q1) in lanes:
            um = (p0 + q0) / 2
            if any(x0 < um < x1 for (x0, x1) in cuts):
                continue
            z, zt = t["z"], t["z"] + ru / 2
            step = M.get("step_west" if st["_base"] == "west" else "concrete_step" if t["kind"] == "flat" else "concrete_light")      # 西は床と同じ灰色の塗り(写真 K08)
            mb.face(((p0, dB, z), (q0, dB, z), (q0, dB, zt), (p0, dB, zt)), step)
            mb.face(((p0, dB, zt), (q0, dB, zt), (q1, d1, zt), (p1, d1, zt)), step)
            mb.face(((p0, dB, z), (p0, dB, zt), (p1, d1, zt), (p1, d1, z)), step)
            mb.face(((q0, dB, zt), (q0, dB, z), (q1, d1, z), (q1, d1, zt)), step)
    if not mb.empty():
        mb.build("aisles_" + name, c)


def _cross_rails(name, c):
    """横通路の前の手すり(ブロックごと)と、北の 1 列目の前の低い手すり。"""
    st = layout.stand(name)
    T = layout.treads(st)
    t = layout.cross(st)
    base = st["_base"]
    f = layout.folds(st)
    fw = st["aisle_w"] / 2
    mb = MB(layout.xf(name))
    alu = M.get("aluminium")
    d = t["d0"] + 0.06
    a, b = layout.u_range(st, d)
    cuts = [(u - w / 2, u + w / 2) for u, w in layout.aisles(st, 1)]
    g = layout.fold_gap(st, 1) if st.get("fold_gap") else tuple(fw if q else 0.1 for q in f)
    cuts += [(a - 1, a + g[0]), (b - g[1], b + 1)]
    if st.get("deck"):
        w = st["deck"]["wall_y"]
        cuts.append((-w, w))
    for (p, q) in layout.subtract(a, b, cuts):
        if base == "west":
            _loop_rail(mb, p + 0.13, q - 0.13, t["d0"] + 0.14, t["z"], 0.775, M.get("stainless"), *((0.845, 0.024) if st["_k"] is None else (1.02, 0.028)))     # 角の面は柱 1.02 m おき(写真 K07)
        elif base == "east":
            _baluster_rail(mb, p + 0.04, q - 0.04, d, t["z"], 1.0, alu)
        else:
            tube_rail(mb, [(p + 0.05, d, t["z"]), (q - 0.05, d, t["z"])], 0.81, alu, 0.99, mid=0.47)
    if base == "north" and name.startswith("north"):           # 列の前の低い手すり(写真 SS1)
        d = st["segments"][0][1] - 0.35
        a, b = layout.u_range(st, d)
        cuts = [(v["u0"], v["u1"]) for v in layout.voms(st) if v["seg"] == 0]
        for (p, q) in []:                                      # 10 回目: 前の壁の上の手すり(front.py)と同じ物だった
            pass
    if base in ("north", "south"):                              # 横通路の手すりの黒い区画の札(写真 SS2・SE2)
        # 札は手すりの柱の間、上の棒のすぐ下(写真 SE2 の 207、SS2 の 203 で |Y| 20.9〜21.9)
        nums = {"south": {-21.4: ("207", "201-206", "208-214"), 21.4: ("203", "201-202", "204-214")}, "north": {}}[base] if st["_k"] is None else {}
        R = layout.xf(name).to_3x3()
        for u, n in nums.items():
            n, lo, hi = n
            D1, tw = t["d0"] + 0.095, M.get("text_white")
            at = lambda o, z: layout.xf(name) @ Vector((u + o, D1 + 0.004, t["z"] + z))
            nn = R @ Vector((0, 1, 0))
            mb.box(u - 0.46, u + 0.46, t["d0"] + 0.075, D1, t["z"] + 0.54, t["z"] + 0.78, M.get("sign_black"))
            text_obj("blk_" + n, n, 0.1, tw, c, at(0, 0.62), nn)
            text_obj("blk_t_" + n, "BLOCK", 0.032, tw, c, at(0, 0.725), nn)
            for o, s, w in ((0.26, lo, "l"), (-0.24, hi, "h")):
                text_obj("blk_%s_%s" % (w, n), s, 0.05, tw, c, at(o, 0.63), nn)
            for o, s in ((0.42, "←"), (-0.42, "→")):
                text_obj("blk_a%s_%s" % (s, n), s, 0.07, tw, c, at(o, 0.63), nn, jp=True)
    if not mb.empty():
        mb.build("rails_" + name, c, smooth=True)


def build():
    c = coll("details")
    for name in layout.names():
        st = layout.stand(name)
        xf = layout.xf(name)
        _aisles(name, c)
        _noses(name, c)
        mb = MB(xf)
        for v in layout.voms(st):
            if v["kind"] == "west":
                _west_box(mb, c, xf, st, v)
            elif v["kind"] == "gate":
                _gate(mb, c, xf, st, v)
            elif st["_base"] == "west":
                _west_mouth(mb, st, v)
        if not mb.empty():
            mb.build("voms_" + name, c)
        _cross_rails(name, c)
