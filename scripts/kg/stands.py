"""③スタンドの躯体。

- 段(踏み面と蹴上げ。出入口の所は穴)、端の壁、北と南の後ろの壁、バックスタンドの後ろの斜めの縁
- バックスタンドの両端の前の口(pit)、南の真ん中の台(deck)、南北の角とメインの間のコンコース
前の壁は front.py、出入口・縦通路・手すりは details.py、座席は seats.py、メインスタンドの上と記者席は main.py。
"""
import math

from mathutils import Vector

from . import config, layout, materials as M
from .util import MB, coll


def build():
    c = coll("stands")
    for name in layout.names():
        _mass(name, c)
    _west_rim(c)
    _west_pits(c)
    _deck(c)
    _corner_wedges(c)


def row_cuts(st, t):
    """段 t で床を抜く u の区間(出入口の内のり、南の台、前の口、選手の通路)。"""
    dm = (t["d0"] + t["d1"]) / 2
    out = [(v["u0"], v["u1"]) for v in layout.voms(st) if v["d0"] - 1e-6 <= dm < v["d1"]] + layout.win_cuts(st, t)
    if st.get("deck") and t["seg"] == 1:
        y = st["deck"]["side_y"]
        out.append((-y, y))
    if st.get("tunnel") and st["_k"] is None:
        u0, u1 = st["tunnel"]["u"]
        if dm < st["tunnel"]["d"]:
            out.append((u0, u1))
        if t["seg"] == 0:
            s = st["tunnel"]["stair_u"][0]
            out.append((-s, s))
    if st.get("pit") and st["_k"] is None and dm < st["pit"]["d"]:
        out += [(-200.0, -st["pit"]["u0"]), (st["pit"]["u0"], 200.0)]
    return out


def _spans(st, d0, d1):
    ds = [d0] + layout.breaks(st, d0, d1) + [d1]
    return list(zip(ds, ds[1:]))


def _pieces(st, d, cuts):
    a, b = layout.u_range(st, d)
    if b - a < 1e-6:
        return []
    return [(p, q) for (p, q) in layout.subtract(a, b, cuts) if q - p > 1e-6]


def _mass(name, c):
    """段(踏み面と蹴上げ)、端の壁、後ろの壁。"""
    st = layout.stand(name)
    mb = MB(layout.xf(name))
    conc = M.get("floor_west" if st["_base"] == "west" else "concrete_step")
    T = layout.treads(st)
    dmax = layout.reach(st)
    zprev = None
    for t in T:
        d0, d1, z = t["d0"], min(t["d1"], dmax), t["z"]
        if d0 >= dmax - 1e-6:
            break
        cuts = row_cuts(st, t)
        if zprev is not None and z > zprev:
            for (p, q) in _pieces(st, d0, cuts):
                mb.face(((p, d0, zprev), (q, d0, zprev), (q, d0, z), (p, d0, z)), conc)
        for (da, db) in _spans(st, d0, d1):
            e = 1e-5
            A, B = _pieces(st, da + e, cuts), _pieces(st, db - e, cuts)
            if len(A) != len(B):
                A = B if len(B) > len(A) else A            # 端がなくなる所は、残る側の形で閉じる
                B = A
            for (pa, qa), (pb, qb) in zip(A, B):
                mb.face(((pa, da, z), (qa, da, z), (qb, db, z), (pb, db, z)), conc)
        if t["seg"] >= 4 and st["_base"] in ("north", "south"):          # 段の裏(写真 K03 の拡大: 踏み面の 0.26 m 下、蹴上げの厚さ 0.12 m)
            da, db = d0 + (0.0 if t["row"] == 0 and t["seg"] == 4 else 0.12), min(d1 + 0.12, dmax)
            A, B = _pieces(st, da + 1e-5, cuts), _pieces(st, db - 1e-5, cuts)
            if len(A) != len(B):
                A = B = min(A, B, key=len)
            zu = z - 0.26
            for (pa, qa), (pb, qb) in zip(A, B):
                mb.face(((pa, da, zu), (pb, db, zu), (qb, db, zu), (qa, da, zu)), conc)
                if d1 < dmax - 0.01:
                    mb.face(((pb, db, zu), (pb, db, zu + t["riser"]), (qb, db, zu + t["riser"]), (qb, db, zu)), conc)
        zprev = z
    _end_walls(name, st, mb)
    _back_wall(name, st, mb, T)
    mb.build("stand_" + name, c)


def _wall(mb, p, q, za, zb, z0, th, nrm, mat, cop=None):
    """床の上の線 p→q に立つ壁。上の高さは za→zb、下は z0(数か関数)。nrm の向きへ厚さ th。上の面は cop の素材。"""
    P = lambda s, o, z: (p[0] + (q[0] - p[0]) * s + nrm[0] * o, p[1] + (q[1] - p[1]) * s + nrm[1] * o, z)
    b0, b1 = (z0, z0) if not isinstance(z0, tuple) else z0
    mb.face((P(0, 0, b0), P(1, 0, b1), P(1, 0, zb), P(0, 0, za)), mat)
    mb.face((P(1, th, b1), P(0, th, b0), P(0, th, za), P(1, th, zb)), mat)
    mb.face((P(0, 0, za), P(1, 0, zb), P(1, th, zb), P(0, th, za)), cop or mat)
    mb.face((P(0, th, b0), P(0, 0, b0), P(0, 0, za), P(0, th, za)), mat)
    mb.face((P(1, 0, b1), P(1, th, b1), P(1, th, zb), P(1, 0, zb)), mat)


def _lerp_line(L, d):
    if d <= L[0][0]:
        return L[0][1]
    for (d0, z0), (d1, z1) in zip(L, L[1:]):
        if d <= d1:
            return z0 + (z1 - z0) * (d - d0) / (d1 - d0)
    return L[-1][1]


END_T = 0.35
CAP_W = 0.95


def _end_w(name, st, mb):
    """南北の西の端の壁(写真 K07 の「S1」の壁)と、その外の通路。"""
    E = st["end_w"]
    wall, cop, jd = M.get("concrete_light"), M.get("coping"), M.get("joint_dark")
    w = abs(st["wall"])
    sw = 1.0 if st["wall"] < 0 else -1.0
    P = [(sw * y, x - w, z) for (x, y, z) in E["wall"]]
    low = E.get("low")
    if low:                                                  # 下の縁の折れ目と脚の両端で切る
        cut = sorted(set([a for a, _ in low[:-1]] + list(E["leg"])))
        for a in cut:
            k = [i for i in range(len(P) - 1) if P[i][1] < a - w - 1e-6 < P[i + 1][1] - 2e-6]
            if k:
                p, q = P[k[0]], P[k[0] + 1]
                s = (a - w - p[1]) / (q[1] - p[1])
                P.insert(k[0] + 1, tuple(p[i] + (q[i] - p[i]) * s for i in range(3)))
    for p, q in zip(P, P[1:]):
        n = (q[1] - p[1], -(q[0] - p[0]))
        k = math.hypot(*n)
        s = -1.0 if n[0] * sw > 0 else 1.0                    # 厚みは内(席)の側へ
        z0 = 0.0
        if low and (p[1] + q[1]) / 2 + w > low[0][0]:
            xm = (p[1] + q[1]) / 2 + w
            z0 = -0.5 if E["leg"][0] < xm < E["leg"][1] else (_lerp_line(low, p[1] + w), _lerp_line(low, q[1] + w))
        _wall(mb, p[:2], q[:2], p[2], q[2], z0, E["t"], (s * n[0] / k, s * n[1] / k), wall, cop)
    f = st["front_wall_h"]
    (x0, y0), (x1, y1) = E["front"]
    # 通路の床(前の通路から続く)
    mb.face([(sw * 34.6, 0.0, f - 0.002), (sw * y0, 0.0, f - 0.002), (sw * y1, x1 - w, f - 0.002), (sw * (y1 + 2.0), x1 - w + 3.6, f - 0.002), (sw * 39.0, 81.0 - w, f - 0.002)], M.get("concrete_floor"))


def _end_walls(name, st, mb):
    """折れ目でない端の壁。上の線は end_top(写真の交わり)、外へ 0.35 m。上の面は明るい笠木。"""
    if st.get("end_w"):
        if st["_k"] is None:
            _end_w(name, st, mb)
        return
    L = st.get("end_top", {}).get("line")
    if not L:
        return
    f = layout.folds(st)
    wall, cop = M.get("concrete_light"), M.get("coping")
    dE = layout.reach(st)
    d_front = min(p[1] for p in st["_poly"])
    for side, sg in ((0, -1.0), (1, 1.0)):
        if f[side]:
            continue
        ds = sorted(set([d_front] + [d for d, _ in L if d_front < d < dE] + [dE]))
        if st["_base"] == "west":                            # 前の角(写真の prow)まで伸ばす
            ds = [L[0][0]] + [d for d in ds if d > L[0][0]] + [st["facets"][1]["out"][1]]
        def U(d):
            return layout._poly_span([(p[0], p[1]) for p in _long(st, side)], d)[side]
        for da, db in zip(ds, ds[1:]):
            p, q = (U(da), da), (U(db), db)
            n = (q[1] - p[1], -(q[0] - p[0]))
            k = math.hypot(*n)
            n = (sg * n[0] / k, sg * n[1] / k)
            za, zb = _lerp_line(L, da), _lerp_line(L, db)
            if st["_base"] != "west":
                _wall(mb, p, q, za, zb, 0.0, END_T, n, wall, cop)
                continue
            # バックスタンド: 幅 0.95 m の金属の笠木(継ぎ目は約 1.3 m おき)と、席の側の暗い縁(写真 K07)
            _wall(mb, p, q, za, zb, 0.0, CAP_W, n, wall, M.get("cap_metal"))
            lip = M.get("grey_steel")
            o = (-n[0] * 0.02, -n[1] * 0.02)
            mb.face(((p[0] + o[0], p[1] + o[1], za - 0.09), (q[0] + o[0], q[1] + o[1], zb - 0.09), (q[0] + o[0], q[1] + o[1], zb + 0.01), (p[0] + o[0], p[1] + o[1], za + 0.01)), lip)
            mb.face(((p[0] + o[0], p[1] + o[1], za + 0.01), (q[0] + o[0], q[1] + o[1], zb + 0.01), (q[0], q[1], zb + 0.012), (p[0], p[1], za + 0.012)), lip)
            Lq = math.dist(p, q)
            for i in range(1, int(Lq / 1.3) + 1):
                s0, s1 = (i * 1.3 - 0.012) / Lq, (i * 1.3 + 0.012) / Lq
                if s1 > 1:
                    break
                cap_pt = lambda s, w: (p[0] + (q[0] - p[0]) * s + n[0] * w, p[1] + (q[1] - p[1]) * s + n[1] * w, za + (zb - za) * s + 0.004)
                mb.face((cap_pt(s0, 0), cap_pt(s1, 0), cap_pt(s1, CAP_W), cap_pt(s0, CAP_W)), M.get("joint_dark"))


def _long(st, side):
    """端の線を前後へ伸ばした細長い四角(前の口で切る前の線の上の点を求めるため)。"""
    P = st["_poly"]
    ds = sorted(set(round(p[1], 4) for p in P))
    dm = [(ds[0] + ds[-1]) / 2, ds[0] + 0.8 * (ds[-1] - ds[0])]
    u = [layout.u_range(st, d)[side] for d in dm]
    k = (u[1] - u[0]) / (dm[1] - dm[0])
    f = lambda d: u[0] + k * (d - dm[0])
    return [(f(-5.0), -5.0), (f(60.0), 60.0), (f(60.0) + 1e-6, 60.0), (f(-5.0) + 1e-6, -5.0)]


def _back_wall(name, st, mb, T):
    """北と南(角の面を含む)の後ろの壁(写真 SSs の寄り): 最後列の背のすぐ後ろに立つ、なめらかな壁(上は z 10.90)。その上は帯の金属の笠まで続く平らなコンクリート。
    東の両端は写真 EE のとおり、縁のすぐ内に立つ高い壁。"""
    ph = st.get("back_parapet")
    if not ph:
        return
    wall, cop = M.get("concrete_light"), M.get("coping")
    dE = layout.reach(st)
    inn = st.get("back_in", 0.0)
    zt = st.get("back_top", T[-1]["z"] + ph)
    zb = [t for t in T if t["kind"] == "row"][-1]["z"] - 0.05
    j = M.get("joint_dark")
    if inn:
        # 写真 SSs の目地 4 本はどれも上ほど外へ倒れる(1 m で 13.5 cm。外の帯と平行)。上の縁は縁から 0.30 m 内
        dW = lambda z: dE - inn - 0.135 * (zt - z)
        (a, b), (a0, b0), (a1, b1) = layout.u_range(st, dW(zt)), layout.u_range(st, dW(zb)), layout.u_range(st, dE - 1e-4)
        P = lambda s, z, e=0.0: (a0 + (b0 - a0) * s + ((a + (b - a) * s) - (a0 + (b0 - a0) * s)) * (z - zb) / (zt - zb), dW(z) - e, z)
        mb.face((P(0, zb), P(1, zb), P(1, zt), P(0, zt)), wall)
        mb.face(((a, dW(zt), zt), (b, dW(zt), zt), (b1, dE + 0.08, zt), (a1, dE + 0.08, zt)), wall)
        k = -1.0 if name == "north" else 1.0                  # 目地の Y(南の写真で読んだ。北は鏡)
        ys = [k * (-41.5 + 4.13 * i) for i in range(21)] if st["_k"] is None else [4.13 * i for i in range(-6, 7)]
        w = [0.005] * len(ys)
        for y, w in zip(ys, w):
            if min(a, a0) + 0.1 < y < max(b, b0) - 0.1:
                s = (y - a0) / (b0 - a0)
                p, q = P(s, zb, 0.003), P(s, zt, 0.003)
                mb.face(((y - w, p[1], zb), (y + w, p[1], zb), (y + w, q[1], zt), (y - w, q[1], zt)), j)
        if st["_k"] is None:                                  # 折れ目の近くの太い目地(紫がかった灰の詰め物)
            y, w = k * -44.19, 0.012
            p, q = P(0, zb, 0.003), P(0, zt, 0.003)
            mb.face(((y - w, p[1], zb), (y + w, p[1], zb), (y + w, q[1], zt), (y - w, q[1], zt)), M.get("seal_dark"))
        return

    def run(p, q, n, z0):
        _wall(mb, p, q, zt, zt, z0, 0.05, n, wall, cop)      # 外の皮と笠木は endback.py の帯
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        m = max(1, int(round(L / 4.8)))
        for i in range(1, m):                                 # 目地
            s = i / m
            x, y = p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s
            t = ((q[0] - p[0]) / L * 0.012, (q[1] - p[1]) / L * 0.012)
            o = (-n[0] * 0.004, -n[1] * 0.004)
            mb.face(((x - t[0] + o[0], y - t[1] + o[1], z0), (x + t[0] + o[0], y + t[1] + o[1], z0),
                     (x + t[0] + o[0], y + t[1] + o[1], zt), (x - t[0] + o[0], y - t[1] + o[1], zt)), j)
    a, b = layout.u_range(st, dE - 1e-4)
    for (p, q) in st.get("back_spans", [[a, b]]):
        run((max(a, p), dE), (min(b, q), dE), (0.0, 1.0), T[-1]["z"] - 0.4)


def _west_rim(c):
    """バックスタンドの後ろの縁(写真 WS・K08・K06): 通り道の後ろの低い壁と、その上の、外へ上る薄い金属の笠(幅 0.45 m)。"""
    wall, slab, lip = M.get("concrete_light"), M.get("coping"), M.get("band_white")
    j = M.get("joint_dark")
    B = config.load()["stands"]["west"]["back"]
    for name in [n for n in layout.names() if layout.base_name(n) == "west"]:
        mb = MB(layout.xf(name))
        R = layout.rim(name)
        st = layout.stand(name)
        T = layout.treads(st)
        def zrow(d):
            t = [t for t in T if t["d0"] - 1e-6 <= d]
            return t[-1]["z"]
        if len(R) == 2:                                       # 折れた面は 4 m ごとに分ける
            (u0, a0, b0, z0), (u1, a1, b1, z1) = R
            m = max(2, int(abs(u1 - u0) / 3.0))
            R = [tuple(p + (q - p) * i / m for p, q in zip(R[0], R[1])) for i in range(m + 1)]
        for (u0, o0, i0, z0), (u1, o1, i1, z1) in zip(R, R[1:]):
            zi0, zi1 = z0 - 0.32, z1 - 0.32                              # 内の壁の上(笠の下の縁)
            zf = min(zrow(i0), zrow(i1)) - 0.8
            mb.face(((u0, i0, zf), (u1, i1, zf), (u1, i1, zi1), (u0, i0, zi0)), wall)
            mb.face(((u0, i0, zi0), (u1, i1, zi1), (u1, o1 - 0.12, z1 - 0.06), (u0, o0 - 0.12, z0 - 0.06)), slab)
            mb.face(((u0, o0 - 0.12, z0 - 0.06), (u1, o1 - 0.12, z1 - 0.06), (u1, o1 - 0.12, z1 + 0.05), (u0, o0 - 0.12, z0 + 0.05)), lip)
            mb.face(((u0, o0 - 0.12, z0 + 0.05), (u1, o1 - 0.12, z1 + 0.05), (u1, o1, z1 + 0.05), (u0, o0, z0 + 0.05)), lip)
            mb.face(((u0 - 0.012, i0 - 0.005, zf), (u0 + 0.012, i0 - 0.005, zf), (u0 + 0.012, i0 - 0.005, zi0), (u0 - 0.012, i0 - 0.005, zi0)), j)
        _bent_rails(mb, name, st, R)
        mb.build("west_rim_" + name, c)


def _bent_rails(mb, name, st, R):
    """最上段の後ろの、両端が丸く下りる銀の管の手すり(写真 K08・WS)。長さ約 2.2 m、間 0.35 m、柱 4 本。縁の弧にそって並ぶ。"""
    alu = M.get("aluminium")
    T = layout.treads(st)
    P = config.load()["press_box"]
    back = max(t["d1"] for t in T if t["kind"] == "row") + 0.2                  # 最上段のすぐ後ろ。通り道が狭い所は壁から 0.5 m
    pts = [(u, min(i - 0.5, back)) for (u, o, i, z) in R]
    L = [0.0]
    for p, q in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(p, q))

    def pos(s):
        for k in range(len(L) - 1):
            if s <= L[k + 1] + 1e-9:
                t = (s - L[k]) / (L[k + 1] - L[k])
                return tuple(a + (b - a) * t for a, b in zip(pts[k], pts[k + 1]))
        return pts[-1]
    n = max(1, int(L[-1] / 2.55))
    for i in range(n):
        a = L[-1] * i / n + 0.17
        b = L[-1] * (i + 1) / n - 0.17
        (u0, d0), (u1, d1) = pos(a), pos(b)
        if name == "west" and any(x0 - 0.5 < (u0 + u1) / 2 < x1 + 0.5 for x0, x1, y in P["seat_cuts"]):
            continue
        z = [t for t in T if t["d0"] - 1e-6 <= max(d0, d1)][-1]["z"]
        h, r = 1.05, 0.16
        q = lambda s, zz: (u0 + (u1 - u0) * s, d0 + (d1 - d0) * s, zz)
        w = r / math.dist((u0, d0), (u1, d1))
        C = [q(0, z - 0.4), q(0, z + h - r)] + [q(w - w * math.cos(math.pi / 8 * k), z + h - r + r * math.sin(math.pi / 8 * k)) for k in range(1, 5)]
        C += [q(1 - w + w * math.sin(math.pi / 8 * k), z + h - r + r * math.cos(math.pi / 8 * k)) for k in range(0, 4)] + [q(1, z + h - r), q(1, z - 0.4)]
        for p0, p1 in zip(C, C[1:]):
            mb.cyl(p0, p1, 0.03, alu, n=8)
        for s in (0.34, 0.66):
            mb.cyl(q(s, z - 0.4), q(s, z + h), 0.025, alu, n=6)


def _west_pits(c):
    """バックスタンドの両端の前の口(写真 SE2 の北の端・SSs の南の端): X 64.4 より外の前の 2 段がなく、低い床から列へ上がる。
    前は、内の端の 2 m から外へ 3.25 m まで上る平らな壁。"""
    st = layout.stand("west")
    G = st["pit"]
    wall, cop, floor = M.get("concrete_light"), M.get("coping"), M.get("concrete_step")
    Y0 = st["wall"]
    yb = Y0 + G["d"]
    zf = G["z"]
    T = layout.treads(st)
    mb = MB()
    for sx in (-1.0, 1.0):
        xi, xo = sx * G["u0"], sx * G["prow"][0]
        F = lambda q: q if sx > 0 else q[::-1]
        mb.face(F(((xi, Y0, zf), (xo, Y0, zf), (xo, yb, zf), (xi, yb, zf))), floor)
        # 奥の段の切り口(まっすぐな部分と、折れた面の Y 45 の線)
        for name in [n for n in layout.names() if layout.base_name(n) == "west"]:
            s2 = layout.stand(name)
            xf = layout.xf(name)
            P = s2["_poly"]
            if s2["_k"] is None:
                za = [t for t in T if t["d0"] >= G["d"] - 1e-6][0]["z"]
                mb.face(F(((xi, yb, zf), (sx * 69.0, yb, zf), (sx * 69.0, yb, za), (xi, yb, za))), floor)
                continue
            if (s2["_k"] == 1) != (sx > 0):
                continue
            for i in range(len(P)):
                p, q = P[i], P[(i + 1) % len(P)]
                wp, wq = xf @ Vector((*p, 0)), xf @ Vector((*q, 0))
                if abs(wp.y - 45.0) < 0.01 and abs(wq.y - 45.0) < 0.01:
                    n = 24
                    for k in range(n):
                        s = [(k + e) / n for e in (0, 1)]
                        d = p[1] + (q[1] - p[1]) * (s[0] + s[1]) / 2
                        z = [t for t in T if t["d0"] - 1e-6 <= d][-1]["z"]
                        A, B_ = wp + (wq - wp) * s[0], wp + (wq - wp) * s[1]
                        mb.face(((A.x, 45.0, zf), (B_.x, 45.0, zf), (B_.x, 45.0, z), (A.x, 45.0, z)), floor)
                        mb.face(((A.x, 45.0, z), (B_.x, 45.0, z), (B_.x, 45.0, zf), (A.x, 45.0, zf)), floor)
        # 内の壁(段の切り口の縁)と、前の壁
        _wall(mb, (xi, Y0 + 0.1), (xi, yb), 2.05, 2.84, 0.0, 0.2, (-sx, 0.0), wall, cop)
        L = G["top"]
        for (xa, za), (xb, zb) in zip(L, L[1:]):
            ya = Y0 - 0.1 + (xa - L[0][0]) / (L[-1][0] - L[0][0]) * (G["prow"][1] - Y0 + 0.1)
            yb_ = Y0 - 0.1 + (xb - L[0][0]) / (L[-1][0] - L[0][0]) * (G["prow"][1] - Y0 + 0.1)
            _wall(mb, (sx * xa, ya), (sx * xb, yb_), za, zb, 0.0, 0.3, (0.0, 1.0), wall, cop)
    mb.build("west_pits", c)


def _corner_wedges(c):
    """南北の角の面と、メインの前の壁の間の三角のコンコース(写真 SS1・EE)。床 1.2 m。"""
    mb = MB()
    conc = M.get("concrete_floor")
    for sx in (-1.0, 1.0):
        q = [(sx * 63.6, -44.1, 1.2), (sx * 67.32, -44.1, 1.2), (sx * 66.72, -40.93, 1.2)]
        mb.face(q if sx > 0 else q[::-1], conc)
        mb.face([(sx * 63.6, -44.1, 1.2), (sx * 67.32, -44.1, 1.2), (sx * 67.32, -44.1, 1.36), (sx * 63.6, -44.1, 1.36)], conc)
    mb.build("corner_wedges", c)


def _deck(c):
    """南の真ん中(寸法と出どころは dimensions.json の south.deck。10 回目に写真 K07 と合わせて作り直し)。
    台・その前のひさし・ひさしの下の口・低い庭と柵・両脇の下りの階段。"""
    st = layout.stand("south")
    D = st["deck"]
    wall, cop, flr = M.get("concrete_light"), M.get("coping"), M.get("concrete_floor")
    dark, alu, jd = M.get("concourse_dark"), M.get("aluminium"), M.get("joint_dark")
    steel = M.get("grey_steel")
    W0 = -st["wall"]                                          # 局所の d = |X| − W0
    dd = lambda x: x - W0
    mb = MB(layout.xf("south"))
    zfl = st["front_wall_h"]
    yh, ys, th = D["y_half"], D["side_y"], D["side_t"]
    wx0, wx1 = D["wall"]
    xf_, zt, zf, zr = D["x_front"], D["wall_top"], D["floor_z"], D["rim"]
    T = layout.cross(st)
    zx = T["z"]
    # 横通路の前の壁(上の角は丸く、笠木の色の差はない)と、上まで通る目地
    r = 0.03
    prof = [(dd(wx0), zf - 0.4), (dd(wx1), zf - 0.4), (dd(wx1), zt - r), (dd(wx1) - r, zt), (dd(wx0) + r, zt), (dd(wx0), zt - r)]
    mb.sweep_u(prof, -D["wall_y"], D["wall_y"], wall)
    for u in D["wall_joints"]:
        mb.box(u - 0.01, u + 0.01, dd(wx0) - 0.003, dd(wx1) + 0.003, zf, zt + 0.003, jd, bottom=False)
    mb.box(-D["wall_y"], D["wall_y"], dd(wx1), T["d0"] + 0.001, zx - 0.3, zx, M.get("concrete_step"))
    # 台の床、低い縁(幅 0.32 m)
    rw = D["rim_w"]
    mb.box(-yh, yh, dd(xf_), dd(wx0), zf - 0.35, zf, flr)
    mb.box(-yh, yh, dd(xf_), dd(xf_) + rw, zf - 0.35, zr, wall)
    for sg in (-1, 1):
        a, b = sorted((sg * yh, sg * (yh - rw)))
        mb.box(a, b, dd(xf_), dd(wx0), zf - 0.35, zr, wall)
    for u in D["wall_joints"]:
        mb.box(u - 0.008, u + 0.008, dd(xf_) - 0.003, dd(xf_) + rw + 0.003, zf, zr + 0.003, jd, bottom=False)
    # ガラスの手すり(縁の外の面)と、内の丸い手すり
    gl = M.get("glass_rail")
    zo, zi = D["rail_out"], D["rail_in"]
    P = [(-yh, dd(wx0)), (-yh, dd(xf_)), (yh, dd(xf_)), (yh, dd(wx0))]
    for (p, q) in zip(P, P[1:]):
        mb.face(((p[0], p[1], zr - 0.05), (q[0], q[1], zr - 0.05), (q[0], q[1], zo), (p[0], p[1], zo)), gl)
        mb.bar((p[0], p[1], zo), (q[0], q[1], zo), 0.03, 0.03, alu)
    e = 0.22
    I = [(-yh + e, dd(wx0)), (-yh + e, dd(xf_) + e), (yh - e, dd(xf_) + e), (yh - e, dd(wx0))]
    for k, (p, q) in enumerate(zip(I, I[1:])):
        mb.cyl((p[0], p[1], zi), (q[0], q[1], zi), 0.03, alu, n=8)
        L = math.hypot(q[0] - p[0], q[1] - p[1])
        n = max(1, int(round(L / D["post"])))
        for i in range(0 if k == 1 else 1, n + (1 if k == 1 else 0)):
            s = i / n
            x, y = p[0] + (q[0] - p[0]) * s, p[1] + (q[1] - p[1]) * s
            mb.cyl((x, y, zr), (x, y, zi), 0.02, steel, n=6)
            mb.box(x - 0.045, x + 0.045, y - 0.045, y + 0.045, zr, zr + 0.012, steel, bottom=False)
    # ひさし: 灰紫の上の面、白っぽい細い縁、黒い鼻の面
    cx, c1, c0, cy = D["canopy"]
    mv = M.get("paving_mauve")
    mb.box(-cy, cy, dd(cx) + 0.1, dd(xf_), c0 + 0.1, c1 - 0.02, mv)
    mb.box(-cy, cy, dd(cx), dd(cx) + 0.1, c1 - 0.1, c1 + 0.01, cop)
    mb.box(-cy + 0.02, cy - 0.02, dd(cx) + 0.02, dd(xf_) + 0.5, c0, c1 - 0.1, dark)
    mb.box(-cy, cy, dd(xf_), dd(xf_) + 0.05, c0, zf, wall)
    # 低い庭(床は芝の高さ)と、ひさしの下の暗い口
    iy, it = D["inner_y"], D["inner_t"]
    yi = iy - it
    fx, fz = D["fence"]
    zg = 0.03
    mb.rect(-yi, yi, dd(fx) - 0.05, dd(77.5), zg, flr)
    mb.face(((-yi, dd(77.5), 0.0), (yi, dd(77.5), 0.0), (yi, dd(77.5), 3.0), (-yi, dd(77.5), 3.0)), M.get("black"))
    mb.box(-yi, yi, dd(fx) - 0.02, dd(fx) + 0.13, 0.0, zg + 0.05, steel, bottom=False)
    n = int(2 * yi / 0.11)
    for i in range(n + 1):                                    # 縦の格子の柵
        u = -yi + 2 * yi * i / n
        w = 0.018 if i % 9 == 0 else 0.006
        mb.box(u - w, u + w, dd(fx) - w, dd(fx) + w, zg, fz - 0.02, steel, bottom=False)
    for z in (fz, 0.14):
        mb.box(-yi, yi, dd(fx) - 0.025, dd(fx) + 0.025, z - 0.03, z, alu)
    X = lambda x: _lerp_line([tuple(v) for v in D["side_z"]], x)
    for sg in (-1, 1):
        # 内の壁(階段の側の面が |Y| 10.27)。前は水平、奥へ列の傾きで上る。下は庭の床まで
        fr, rx, rz = D["front_x"], D["return_x"], D["return_z"]
        for (xa, za), (xb, zb) in (((fr, rz), (rx, rz)), ((rx, rz), (wx0, X(wx0) - 0.02))):
            _wall(mb, (sg * iy, dd(xa)), (sg * iy, dd(xb)), za, zb, 0.0, it, (-sg, 0.0), wall, cop)
        a, b = sorted((sg * (yi - 0.004), sg * yi))
        mb.box(a, b, dd(fr) + 0.05, dd(76.0), 1.05, 1.065, jd, bottom=False)
        # 外の壁(席の側の面が |Y| 12.95)
        (xa, za), (xb, zb) = D["side_z"]
        _wall(mb, (sg * ys, dd(xa)), (sg * ys, dd(wx0)), za, X(wx0), zfl - 0.3, th, (-sg, 0.0), wall, cop)
        for x in D["side_joints"]:
            for (u, t) in ((ys, th), (iy, it)):
                a, b = sorted((sg * (u + 0.004), sg * (u - t - 0.004)))
                mb.box(a, b, dd(x) - 0.009, dd(x) + 0.009, zfl if u > 12 else 0.1, X(x) + 0.003, jd, bottom=False)
        # 階段(横通路 → 前の通路)
        s0, s1 = iy, ys - th
        n = 20
        x0, x1 = 72.6, 80.6
        for i in range(n):
            z = zfl + (zx - zfl) * (i + 1) / n
            a, b = sorted((sg * s0, sg * s1))
            mb.box(a, b, dd(x0 + (x1 - x0) * i / n), dd(x0 + (x1 - x0) * (i + 1) / n) + 0.02, z - 0.4, z, M.get("concrete_step"))
        for u in (s0 + 0.14, s1 - 0.14):
            pts = [(sg * u, dd(72.3), zfl + 0.85), (sg * u, dd(72.6), zfl + 0.85), (sg * u, dd(79.9), zx + 0.62), (sg * u, dd(80.5), zx + 0.62)]
            for p, q in zip(pts, pts[1:]):
                mb.cyl(p, q, 0.02, alu, n=6)
            for x, z in ((72.4, zfl), (75.0, zfl + 1.1), (77.6, zfl + 2.3)):
                mb.cyl((sg * u, dd(x), z), (sg * u, dd(x), z + 0.9), 0.017, alu, n=6)
        # 庭の奥の黒い小さな階段と手すり(写真 K07)
        for i in range(3):
            a, b = sorted((sg * (yi - 1.25), sg * yi))
            mb.box(a, b, dd(71.8 + 0.28 * i), dd(76.0), zg, 0.2 + 0.18 * i, dark)
        for h in (0.62, 0.86):
            pts = [(sg * (yi - 0.07), dd(71.75), h), (sg * (yi - 0.07), dd(72.45), h + 0.52), (sg * (yi - 0.07), dd(73.6), h + 0.52)]
            for p, q in zip(pts, pts[1:]):
                mb.cyl(p, q, 0.018, steel, n=6)
    mb.build("south_deck", c)
