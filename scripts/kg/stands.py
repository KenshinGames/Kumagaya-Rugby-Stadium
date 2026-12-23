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
    _west_ends(c)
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
        out += [(-200.0, -st["pit"]["end"]), (st["pit"]["end"], 200.0)]
    if st.get("pit") and st["_k"] is not None and dm < st["pit"]["d_facet"]:      # 折れた面の前の 4 段はなく、踊り場(_west_ends)
        out.append((-200.0, 200.0))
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
        if t is T[0] and st["_base"] == "west":                   # 前の壁の裏から
            d0 = st["front_y"] - st["wall"] + 0.45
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
    if not L or st["_base"] == "west":                                 # バックスタンドの端は _west_ends
        return
    f = layout.folds(st)
    wall, cop = M.get("concrete_light"), M.get("coping")
    dE = layout.reach(st)
    d_front = min(p[1] for p in st["_poly"])
    for side, sg in ((0, -1.0), (1, 1.0)):
        if f[side]:
            continue
        ds = sorted(set([d_front] + [d for d, _ in L if d_front < d < dE] + [dE]))
        def U(d):
            return layout._poly_span([(p[0], p[1]) for p in _long(st, side)], d)[side]
        for da, db in zip(ds, ds[1:]):
            p, q = (U(da), da), (U(db), db)
            n = (q[1] - p[1], -(q[0] - p[0]))
            k = math.hypot(*n)
            n = (sg * n[0] / k, sg * n[1] / k)
            za, zb = _lerp_line(L, da), _lerp_line(L, db)
            _wall(mb, p, q, za, zb, 0.0, END_T, n, wall, cop)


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
            mb.face(((u0, i0, zi0), (u1, i1, zi1), (u1, o1 - 0.12, z1 + 0.06), (u0, o0 - 0.12, z0 + 0.06)), slab)
            mb.face(((u0, o0 - 0.12, z0 + 0.06), (u1, o1 - 0.12, z1 + 0.06), (u1, o1 - 0.12, z1 + 0.22), (u0, o0 - 0.12, z0 + 0.22)), lip)
            mb.face(((u0, o0 - 0.12, z0 + 0.22), (u1, o1 - 0.12, z1 + 0.22), (u1, o1, z1 + 0.22), (u0, o0, z0 + 0.22)), lip)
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


def west_end(S, w):
    """バックスタンドの端の壁(写真 WS・K07・SSs・K02 で解いた面)。S=前の角からの水平の長さ、w=外の面から内への厚み → (|X|, Y)。"""
    E = layout.stand("west")["end_wall"]
    (a, b), (ta, tb) = E["corner"], E["dir"]
    return a + ta * S - tb * w, b + tb * S + ta * w


def _west_ends(c):
    """バックスタンドの両端(10 回目に、写真 WS・K07・SSs・K02 の交わりで作り直し。±0.05 m。北は鏡映):
    斜めに上る端の壁と金属の笠木、前の角の、手すりのついた階段の口、その外の踊り場。"""
    st = layout.stand("west")
    G, E = st["pit"], st["end_wall"]
    wall, cap, floor = M.get("concrete_light"), M.get("cap_metal"), M.get("floor_west")
    jd, steel, blk = M.get("joint_dark"), M.get("aluminium"), M.get("cup_black")
    mb = MB(layout.west_m())
    for sx in (-1.0, 1.0):
        def fc(pts, m):
            q = [(sx * p[0], p[1], p[2]) for p in pts]
            mb.face(q if sx > 0 else q[::-1], m)

        def bx(a0, a1, b0, b1, z0, z1, m):
            mb.box(min(sx * a0, sx * a1), max(sx * a0, sx * a1), b0, b1, z0, z1, m)

        def pipe(pts, r, m=steel, n=10):
            q = [(sx * p[0], p[1], p[2]) for p in pts]
            for k, (p0, p1) in enumerate(zip(q, q[1:])):
                mb.cyl(p0, p1, r, m, n=n, caps=True)

        def slab(p, q, w0, w1, za, zb, h, nrm, ma, joints=(), seam=None):
            """笠木: 床の上の線 p→q から nrm の向きへ w0〜w1、上の面 za→zb、垂れ h(前後とも)。"""
            P = lambda s, w, z: (p[0] + (q[0] - p[0]) * s + nrm[0] * w, p[1] + (q[1] - p[1]) * s + nrm[1] * w, z + za + (zb - za) * s)
            fas = M.get("cap_fascia")
            fc((P(0, w0, 0), P(1, w0, 0), P(1, w1, 0), P(0, w1, 0)), ma)
            fc((P(0, w0, -h), P(1, w0, -h), P(1, w0, 0), P(0, w0, 0)), fas)
            fc((P(1, w1, -h), P(0, w1, -h), P(0, w1, 0), P(1, w1, 0)), fas)
            fc((P(0, w1, -h), P(0, w0, -h), P(0, w0, 0), P(0, w1, 0)), fas)
            fc((P(1, w0, -h), P(1, w1, -h), P(1, w1, 0), P(1, w0, 0)), fas)
            fc((P(0, w0, -h), P(0, w1, -h), P(1, w1, -h), P(1, w0, -h)), jd)
            L = math.dist(p, q)
            for s in joints:
                e = 0.005 / L
                fc((P(s - e, w0, 0.002), P(s + e, w0, 0.002), P(s + e, w1, 0.002), P(s - e, w1, 0.002)), jd)
                for w, o in ((w0, -0.002), (w1, 0.002)):
                    fc((P(s - e, w + o, -h), P(s + e, w + o, -h), P(s + e, w + o, 0), P(s - e, w + o, 0)), jd)
            if seam is not None:
                fc((P(0, seam - 0.004, 0.002), P(1, seam - 0.004, 0.002), P(1, seam + 0.004, 0.002), P(0, seam + 0.004, 0.002)), jd)
        # ---- 端の壁
        I = lambda S, w, z: (*west_end(S, w), z)
        z0, sl, S1, S2 = E["z0"], E["slope"], E["s_top"], E["s_end"]
        zo = lambda S: z0 + sl * min(S, S1)                                     # 笠木の外の上の縁
        zi = lambda S: (z0 + 0.01 + 0.05 * S) if S < 1.0 else zo(S) - 0.31      # 内の上の縁(内へ急に下がる)
        zf_ = lambda S: max(z0 - 0.07, zo(S) - 0.36)                            # 垂れの下
        zb = lambda S: min(E["band_z"][0] + E["band_z"][1] * S, E["band_z"][2])  # 帯の下(その下は奥の壁)
        zg = lambda S: max(2.47, zo(S) - 2.11 + 0.0135 * S)                     # 帯の溝。前の角の近くは水平
        TW, REC = 0.33, 0.63
        js = [1.0] + [2.23 + 2.133 * i for i in range(14)]
        ks = sorted(set([0.0, (0.36 - 0.07) / sl, 1.0, 3.17, S1, S2] + [k * 1.0 for k in range(2, int(S2) + 1)] + [(E["band_z"][2] - E["band_z"][0]) / E["band_z"][1]]))
        for a, b in zip(ks, ks[1:]):
            lo = lambda S: max(-0.3, zb(S))
            fc((I(a, 0.03, lo(a)), I(a, 0.03, zf_(a) + 0.02), I(b, 0.03, zf_(b) + 0.02), I(b, 0.03, lo(b))), wall)      # 外の面
            fc((I(a, TW, lo(a) - 0.0), I(b, TW, lo(b) - 0.0), I(b, TW, zi(b) - 0.03), I(a, TW, zi(a) - 0.03)), wall)    # 内の面
            fc((I(a, 0.0, zf_(a)), I(a, 0.0, zo(a)), I(b, 0.0, zo(b)), I(b, 0.0, zf_(b))), cap)                          # 垂れ
            fc((I(a, 0.0, zo(a)), I(a, 0.30, zi(a)), I(b, 0.30, zi(b)), I(b, 0.0, zo(b))), cap)                          # 上の面
            fc((I(a, 0.30, zi(a)), I(a, 0.30, zi(a) - 0.06), I(b, 0.30, zi(b) - 0.06), I(b, 0.30, zi(b))), cap)
            fc((I(a, 0.027, zf_(a) - 0.03), I(a, 0.027, zf_(a) + 0.01), I(b, 0.027, zf_(b) + 0.01), I(b, 0.027, zf_(b) - 0.03)), jd)
            fc((I(a, 0.026, zg(a) - 0.012), I(a, 0.026, zg(a) + 0.012), I(b, 0.026, zg(b) + 0.012), I(b, 0.026, zg(b) - 0.012)), jd)
            if zb(b) > -0.3:                                                    # 帯の下の面と、奥の壁
                fc((I(a, 0.03, lo(a)), I(b, 0.03, lo(b)), I(b, REC, lo(b)), I(a, REC, lo(a))), wall)
                fc((I(a, REC, -0.3), I(a, REC, lo(a) + 0.02), I(b, REC, lo(b) + 0.02), I(b, REC, -0.3)), wall)
                g = lambda S: 5.05 + 0.30 * (S - 13.47)
                if g(a) < zb(a) and a > 10.5:
                    fc((I(a, REC - 0.004, g(a) - 0.012), I(a, REC - 0.004, g(a) + 0.012), I(b, REC - 0.004, g(b) + 0.012), I(b, REC - 0.004, g(b) - 0.012)), jd)
        fc((I(S2, 0.03, zb(S2)), I(S2, 0.03, zo(S2)), I(S2, TW, zi(S2)), I(S2, TW, zb(S2))), wall)                          # 後ろの小口
        fc((I(S2 + 0.02, 0.0, zf_(S2)), I(S2 + 0.02, 0.0, zo(S2)), I(S2 + 0.02, 0.30, zi(S2)), I(S2 + 0.02, 0.30, zi(S2) - 0.06)), cap)
        for s in js:                                                            # 笠木の継ぎ目(垂れの面では坂に直角)
            if s > S2:
                continue
            e = 0.005
            fc((I(s - e, -0.002, zo(s) + 0.001), I(s + e, -0.002, zo(s) + 0.001), I(s + e + 0.1, 0.302, zi(s + 0.1) + 0.002), I(s - e + 0.1, 0.302, zi(s + 0.1) + 0.002)), jd)
            fc((I(s - e, -0.003, zo(s)), I(s + e, -0.003, zo(s)), I(s + e + 0.12, -0.003, zf_(s + 0.12)), I(s - e + 0.12, -0.003, zf_(s + 0.12))), jd)
        for i in range(4):                                                      # 縦の目地(帯・奥の壁)
            s, e = 3.24 + 8.93 * i, 0.010
            if s < S2:
                fc((I(s - e, 0.026, max(-0.3, zb(s))), I(s - e, 0.026, zf_(s)), I(s + e, 0.026, zf_(s)), I(s + e, 0.026, max(-0.3, zb(s)))), jd)
            s = 11.51 + 8.93 * i
            if s < S2:
                fc((I(s - e, REC - 0.004, -0.3), I(s - e, REC - 0.004, zb(s)), I(s + e, REC - 0.004, zb(s)), I(s + e, REC - 0.004, -0.3)), jd)
        # ---- 口の前の壁(X 64.15 から外へ 69.2 まで上り、その先は水平)
        a0, a1, a2, aP = G["u0"], G["ramp"][0], G["ramp"][1], E["corner"][0]
        yf, yi, zl = G["face"], G["inner"], E["z0"] + 0.01
        zc = lambda a: 2.03 + (zl - 2.03) * min(1.0, max(0.0, (a - a1) / (a2 - a1)))
        seg = [a0, a1, a1 + (a2 - a1) * (2.47 + 0.09 - 2.03) / (zl - 2.03), a2, aP]
        for p, q in zip(seg, seg[1:]):
            fc(((p, yf, -0.3), (q, yf, -0.3), (q, yf, zc(q) - 0.05), (p, yf, zc(p) - 0.05)), wall)
            fc(((q, yi, -0.3), (p, yi, -0.3), (p, yi, zc(p) - 0.05), (q, yi, zc(q) - 0.05)), wall)
        fc(((a0, yi, -0.3), (a0, yf, -0.3), (a0, yf, 1.9), (a0, yi, 1.9)), wall)
        g0 = seg[2]
        fc(((g0, yf - 0.004, 2.458), (aP + 0.02, yf - 0.004, 2.458), (aP + 0.02, yf - 0.004, 2.482), (g0, yf - 0.004, 2.482)), jd)
        fy = yf - 0.02
        posts = [64.27, 65.22, 66.13, 67.04, 67.96]
        slab((a1, fy), (a2, fy), 0.0, yi - fy + 0.01, zc(a1), zc(a2), 0.09, (0.0, 1.0), cap, [(p - a1) / (a2 - a1) for p in posts])
        slab((a2, fy), (aP, fy), 0.0, yi - fy + 0.01, zl, zl, 0.09, (0.0, 1.0), cap, [(p - a2) / (aP - a2) for p in (69.90, 70.80, 71.48)])
        # 前の手すり
        yr = 42.87
        pipe([(63.38, yr, 2.02), (63.38, yr, 2.55), (65.58, yr, 2.55), (69.20, yr, 3.50), (71.60, yr, 3.50), (71.84, yr + 0.22, 3.47), (71.86, yr + 0.24, 3.30)], 0.019)
        for p in posts + [69.20, 69.90, 70.80, 71.48]:
            z = 2.55 if p < 65.58 else min(3.50, 2.55 + 0.95 * (p - 65.58) / 3.62)
            pipe([(p, yr, zc(p)), (p, yr, z)], 0.016, n=8)
            pipe([(p, yr, zc(p)), (p, yr, zc(p) + 0.012)], 0.042, n=12)
        # ---- 口の内の壁(席の側の面 Y 44.72 にカップ入れ)、+X の端の返し、外の低い壁。どれも厚さ約 0.2 m で、高さ 17 cm の暗い土台に載る
        yb, ae, aw = G["seat_face"], G["end"], G["side"]
        yp = yb - 0.17
        kerb = M.get("kerb_dark")
        zw = lambda a: G["wall_top"][0] + (G["wall_top"][1] - G["wall_top"][0]) * (a - ae) / (aw - ae)
        zl_, zr2, xe = G["land"], G["land"] - 0.30, G["land_x"]          # 踊り場の床(3 列目と同じ)、2 列目の床、その境
        fc(((ae, yb, zr2 + 0.15), (xe - 0.32, yb, zr2 + 0.15), (xe - 0.32, yb, zw(xe - 0.32) - 0.03), (ae, yb, zw(ae) - 0.03)), wall)
        fc(((xe - 0.32, yb, zl_ + 0.17), (aw, yb, zl_ + 0.17), (aw, yb, zw(aw) - 0.03), (xe - 0.32, yb, zw(xe - 0.32) - 0.03)), wall)
        fc(((ae, yb + 0.004, zr2 - 0.1), (xe - 0.32, yb + 0.004, zr2 - 0.1), (xe - 0.32, yb + 0.004, zr2 + 0.15), (ae, yb + 0.004, zr2 + 0.15)), kerb)
        fc(((xe - 0.32, yb + 0.004, zr2 - 0.1), (aw + 0.004, yb + 0.004, zr2 - 0.1), (aw + 0.004, yb + 0.004, zl_ + 0.17), (xe - 0.32, yb + 0.004, zl_ + 0.17)), kerb)
        fc(((aw, yp, -0.3), (ae, yp, -0.3), (ae, yp, zw(ae) - 0.03), (aw, yp, zw(aw) - 0.03)), wall)
        slab((ae - 0.02, yp - 0.03), (aw + 0.04, yp - 0.03), 0.0, yb + 0.05 - yp + 0.03, zw(ae), zw(aw), 0.07, (0.0, 1.0), cap, [(65.45 - ae) / (aw - ae), (67.30 - ae) / (aw - ae), (69.10 - ae) / (aw - ae)])
        sm = yb - 0.05
        fc(((67.32, sm - 0.056, zw(67.32) + 0.003), (69.05, sm - 0.056, zw(69.05) + 0.003), (69.05, sm - 0.048, zw(69.05) + 0.003), (67.32, sm - 0.048, zw(67.32) + 0.003)), jd)
        ye, zt, zl2, tr = G["end_y"], zw(ae), 2.74, 0.21
        fc(((ae, ye, 1.4), (ae, yb, 1.4), (ae, yb, zt - 0.03), (ae, yp, zt - 0.03), (ae, ye, zl2 - 0.03)), wall)
        fc(((ae + tr, yp, 1.4), (ae + tr, ye, 1.4), (ae + tr, ye, zl2 - 0.03), (ae + tr, yp, zt - 0.03)), wall)
        fc(((ae + tr, ye, 1.4), (ae, ye, 1.4), (ae, ye, zl2 - 0.03), (ae + tr, ye, zl2 - 0.03)), wall)
        slab((ae - 0.02, ye - 0.03), (ae - 0.02, yp - 0.03), 0.0, tr + 0.04, zl2, zt, 0.07, (1.0, 0.0), cap)
        # 外の低い壁
        ai = aw - 0.18
        fc(((aw, yi, zl_ + 0.17), (aw, yb, zl_ + 0.17), (aw, yb, zl - 0.03), (aw, yi, zl - 0.03)), wall)
        fc(((ai, yp, -0.3), (ai, yi, -0.3), (ai, yi, zl - 0.03), (ai, yp, zl - 0.03)), wall)
        slab((ai - 0.03, yi - 0.02), (ai - 0.03, yp - 0.03), 0.0, 0.25, zl, zl + 0.02, 0.07, (1.0, 0.0), cap, [0.10], seam=0.10)
        # 土台(横の壁・前の壁・端の壁)
        fc(((aw + 0.004, yi, zl_ - 0.1), (aw + 0.004, yb + 0.004, zl_ - 0.1), (aw + 0.004, yb + 0.004, zl_ + 0.17), (aw + 0.004, yi, zl_ + 0.17)), kerb)
        fc(((aP + 0.1, yi + 0.004, zl_ - 0.1), (aw, yi + 0.004, zl_ - 0.1), (aw, yi + 0.004, zl_ + 0.17), (aP + 0.1, yi + 0.004, zl_ + 0.17)), kerb)
        fc((I(1.55, TW + 0.004, zl_ - 0.1), I(0.02, TW + 0.004, zl_ - 0.1), I(0.02, TW + 0.004, zl_ + 0.17), I(1.55, TW + 0.004, zl_ + 0.17)), kerb)
        # 内の手すり(横の壁と、カップの壁の上)
        pipe([(69.20, yr, 3.50), (69.22, sm, 3.52), (67.38, sm, 3.40)], 0.024)
        for p in ((69.21, 43.55), (69.22, 44.10), (69.22, sm), (68.31, sm), (67.41, sm)):
            z = zl if p[0] > 69 else zw(p[0])
            zr = 3.51 if p[0] > 69 else 3.40 + 0.12 * (p[0] - 67.38) / 1.84
            pipe([(p[0], p[1], z), (p[0], p[1], zr)], 0.021, n=8)
        for i in range(8):                                                      # カップ入れ(席 1 つに 1 つ)
            a = 64.07 + 0.447 * i
            mb.cyl((sx * a, yb + 0.055, 2.525), (sx * a, yb + 0.055, 2.61), 0.042, blk, n=12)
            mb.cyl((sx * a, yb + 0.055, 2.525), (sx * a, yb + 0.055, 2.528), 0.040, blk, n=12, caps=True)
            bx(a - 0.012, a + 0.012, yb, yb + 0.02, 2.545, 2.635, blk)
        # ---- 口の中(写真 WS): 1 列目の通路から段の箱を 1 つ上がった、2 列目の高さの床。壁に手すりと、門の形の手すり(写真の黄色い鎖は、その日だけの物なので作らない)
        zi_ = G["inside_z"]
        fc(((ae, yi, zi_), (ai, yi, zi_), (ai, yp, zi_), (ae, yp, zi_)), floor)
        fc(((ae, yi, 1.4), (ae, ye, 1.4), (ae, ye, zi_), (ae, yi, zi_)), floor)
        bx(63.19, 63.64, 43.85, 44.16, 1.506, 1.68, M.get("concrete_nose"))
        hy = yp - 0.06
        pipe([(ae + tr + 0.10, yp, 2.31), (ae + tr + 0.10, hy, 2.31), (65.7, hy, 2.31), (68.6, hy, 1.5)], 0.021)
        u0, ug, zg_ = 66.15, 44.17, 2.71
        pipe([(u0, ug, zi_), (u0, ug, zg_ - 0.1), (u0 + 0.03, ug, zg_ - 0.03), (u0 + 0.1, ug, zg_), (u0 + 0.5, ug, zg_), (u0 + 0.57, ug, zg_ - 0.03), (u0 + 0.6, ug, zg_ - 0.1), (u0 + 0.6, ug, zi_)], 0.02)
        # ---- 踊り場: 3 列目と同じ高さの平らな床(写真 WS・K07)。折れた面の前の 4 段はない
        c1, c2, w2 = G["fold1"], G["fold2"], G["inner_low"]
        fc([(*p, zl_) for p in ((xe, yb), (aw, yb), (aw, yi), (aP - 0.15, yi), w2, c2, c1, (c1[0] - 0.15, c1[1] - 0.9), (xe, c1[1] - 0.9))], floor)
        fc(((xe, c1[1] - 0.9, zr2), (xe, yb, zr2), (xe, yb, zl_), (xe, c1[1] - 0.9, zl_)), floor)
        fc([(*p, zr2) for p in ((ae, yb), (xe, yb), (xe, yb + 0.45), (ae, yb + 0.45))], floor)
        fc([(*p, zr2) for p in ((67.15, yb + 0.44), (xe, yb + 0.44), (xe, c1[1] - 0.9), (67.15, c1[1] - 0.9))], floor)
        dx, dy = G["drain"]
        mb.cyl((sx * dx, dy, zl_), (sx * dx, dy, zl_ + 0.006), 0.075, M.get("grey_steel"), n=16, caps=True)
    mb.build("west_ends", c)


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
