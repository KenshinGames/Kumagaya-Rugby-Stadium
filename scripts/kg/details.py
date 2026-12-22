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


def _loop_rail(mb, u0, u1, d, z, h, mid, mat):
    """両端が丸く下りる横通路の手すり(写真 SSs・SS2: ブロックごとに切れる)。"""
    if u1 - u0 < 0.8:
        return
    r = 0.14
    pts = [(u0, d, z), (u0, d, z + h - r)]
    for i in range(1, 5):
        a = math.pi / 2 * i / 4
        pts.append((u0 + r - r * math.cos(a), d, z + h - r + r * math.sin(a)))
    pts += [(u0 + u1 - p[0], d, p[2]) for p in reversed(pts)]
    for a, b in zip(pts, pts[1:]):
        mb.cyl(a, b, 0.026, mat, n=8)
    mb.cyl((u0, d, z + mid), (u1, d, z + mid), 0.018, mat, n=6)
    n = max(1, int(round((u1 - u0) / 1.6)))
    for i in range(1, n):
        u = u0 + (u1 - u0) * i / n
        mb.cyl((u, d, z), (u, d, z + h), 0.02, mat, n=6)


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
    n = int((u1 - u0) / 0.48)
    a = (u0 + u1) / 2 - (n - 1) * 0.24
    for i in range(n):
        u = a + 0.48 * i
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


def _west_box(mb, c, xf, st, v):
    """バックスタンドの出入口(写真 SSs・K25): ブロックいっぱいの、上の開いた浅い箱。両脇の壁の上は幅 0.25 m の白い笠木で前へ下がり、
    後ろの壁(灰色の板)の下が暗い口。番号は後ろの壁の左寄り(2025 年の写真)、緑の札が右寄り。"""
    from .stands import _wall
    wall, cop, stp = M.get("concrete_light"), M.get("coping"), M.get("concrete_step")
    u0, u1, d0, d1, t = v["u0"], v["u1"], v["d0"], v["d1"], v["t"]
    zf = v["zf"]
    ztop, zlint, zback = 8.9, 7.62, 5.45
    db = d0 + 1.95
    for u, sg in ((u0, -1.0), (u1, 1.0)):
        pts = [(d0 - 0.45, 7.75), (d0 - 0.15, 7.85), (db - 0.1, ztop), (db + 0.3, ztop)]
        for (da, za), (dd, zb) in zip(pts, pts[1:]):
            _wall(mb, (u, da), (u, dd), za, zb, zback - 0.2, t, (sg, 0.0), wall, cop)
    _wall(mb, (u0 - t, db), (u1 + t, db), ztop, ztop, zlint, 0.3, (0.0, 1.0), wall, cop)
    zn = [r for r in layout.treads(st) if r["d0"] >= d1 - 1e-6][0]["z"]
    mb.face(((u0 - t, db + 0.3, zn), (u1 + t, db + 0.3, zn), (u1 + t, d1, zn), (u0 - t, d1, zn)), stp)
    n = 7
    for k in range(n):
        a, b = d0 + (db - d0) * k / n, d0 + (db - d0) * (k + 1) / n
        z = zf - (zf - zback) * (k + 1) / n
        mb.box(u0, u1, a, b, z - 0.25, z, stp)
    dk = M.get("wall_dark")
    d2 = d1 + 3.0
    mb.face(((u0, d2, zback), (u1, d2, zback), (u1, d2, zlint), (u0, d2, zlint)), M.get("black"))
    mb.face(((u0, db, zback), (u1, db, zback), (u1, d2, zback), (u0, d2, zback)), stp)
    mb.face(((u0, db, zlint), (u0, d2, zlint), (u1, d2, zlint), (u1, db, zlint)), dk)
    for u, f in ((u0, 1), (u1, -1)):
        mb.face(((u, db, zback), (u, d2, zback), (u, d2, zlint), (u, db, zlint))[::f], dk)
    w = u1 - u0
    um = (u0 + u1) / 2
    zs = (ztop + zlint) / 2
    _exit_sign(mb, um + (0.35 if w > 4 else 0.4), db, zs + 0.05)
    if v["no"]:
        R = xf.to_3x3()
        text_obj("gate_no_" + v["no"], v["no"], 0.52, M.get("text_gate"), c,
                 xf @ Vector((um - (0.9 if w > 4 else 0.45), db - 0.012, zs)), (R @ Vector((0, -1, 0))).normalized())
        text_obj("gate_ns_" + v["no"], v["no"], 0.3, M.get("text_gate"), c,
                 xf @ Vector((u1 - 0.012, d0 + 1.0, 7.55)), (R @ Vector((-1, 0, 0))).normalized())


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


def _aisles(name, c):
    """縦通路(写真 EE: 段の半分の高さの、コンクリートの小さな段が前の縁に置かれる)と、折れ目にそう斜めの通路。"""
    st = layout.stand(name)
    T = layout.treads(st)
    V = layout.voms(st)
    f = layout.folds(st)
    fw = st["aisle_w"] / 2
    mb = MB(layout.xf(name))
    step = M.get("concrete_light")
    from .stands import row_cuts
    dmax = layout.reach(st)
    for t in T:
        if t["riser"] <= 0 or t["d1"] > dmax + 1e-6:
            continue
        ru, d1 = t["riser"], t["d1"]
        dB = d1 - 0.33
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
        if f[0]:
            lanes.append((am, am + fw, a1, a1 + fw))
        if f[1]:
            lanes.append((bm - fw, bm, b1 - fw, b1))
        cuts = [(p - 0.31, q + 0.31) for (p, q) in row_cuts(st, t)]
        for (p0, q0, p1, q1) in lanes:
            um = (p0 + q0) / 2
            if any(x0 < um < x1 for (x0, x1) in cuts):
                continue
            z, zt = t["z"], t["z"] + ru / 2
            step = M.get("concrete_step" if t["kind"] == "flat" else "concrete_light")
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
    cuts += [(a - 1, a + (fw if f[0] else 0.1)), (b - (fw if f[1] else 0.1), b + 1)]
    if st.get("deck"):
        w = st["deck"]["wall_y"]
        cuts.append((-w, w))
    for (p, q) in layout.subtract(a, b, cuts):
        if base == "west":
            _loop_rail(mb, p + 0.06, q - 0.06, d, t["z"], 0.66, 0.36, alu)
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
        nums = {"south": {-21.4: ("207", "201-206", "208-214"), 21.4: ("203", "201-202", "204-214"), -31.0: ("208", "201-207", "209-214"), 31.0: ("202", "201", "203-214")}, "north": {}}[base] if st["_k"] is None else {}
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
