"""バックスタンド(西)の裏: 帯、段の裏と斜めの梁、柱、外の通路、大階段、両端の階段、1 階、石の柱、旗竿、生け垣。

10 回目に写真 Kumagayarugby-06(南西から北を見る)のカメラ K06 を解き直して測った(手前 ±0.1〜0.3 m、X が正の側 ±1 m)。寸法は dimensions.json の west_back。
- 構造は 9.6 m の格子(柱の中心 X = ±4.8, ±14.4, …)に乗り、斜めの梁は 4.8 m おき。梁の下の線は段と平行で、帯の下の縁へ続く。
- 縁の線(平面の弧と高さ)は layout.rim() から。
- 両端の階段は、空中写真の形(約 17° 開く)と写真 06 の遠くに見える北の階段の壁とが同じ線に乗った。
南だけが写真に写る。北は同じ形の鏡映とした(推定)。箱・石の柱・赤い札は写真のある所だけ。
"""
import math
import random

import bpy
from mathutils import Matrix, Vector

from . import config, layout, materials as M, terrain
from .util import MB, coll, merge_by_distance, text_obj


def K():
    return config.load()["west_back"]


def build():
    c = coll("west_back")
    _band(c)
    _soffit(c)
    _frames(c)
    _inner(c)
    for s in (-1, 1):
        _passage(c, s)
        _ground_floor(c, s)
        _end_stair(c, s)
        _poles(c, s)
    _grand(c)
    _boxes(c)
    _pillars(c)
    _road(c)


def _mb(s):
    """X が負の側で書いて、s = 1 なら X を裏返す。"""
    return MB(None if s < 0 else Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))


# ---- 縁の線 ------------------------------------------------------------

_RIM = []


def rim_pts():
    """縁の外の線の点 [(x, y, z)](世界座標、X の小さい順。折れた面も含む)。"""
    if not _RIM:
        P = []
        for name in layout.names():
            if layout.base_name(name) == "west":
                xf = layout.xf(name)
                for (u, o, i, z) in layout.rim(name):
                    p = xf @ Vector((u, o, 0.0))
                    P.append((p.x, p.y, z))
        P.sort()
        for p in P:
            if not _RIM or p[0] - _RIM[-1][0] > 0.05:
                _RIM.append(p)
    return _RIM


def at(x):
    """X での縁の (y, z)。"""
    P = rim_pts()
    x = min(max(x, P[0][0]), P[-1][0])
    for (x0, y0, z0), (x1, y1, z1) in zip(P, P[1:]):
        if x <= x1 + 1e-9:
            t = (x - x0) / (x1 - x0)
            return y0 + (y1 - y0) * t, z0 + (z1 - z0) * t
    return P[-1][1:]


def yf(x):
    """柱の前の面の Y。"""
    return at(x)[0] - K()["col_set"]


def zlow(x, y):
    """斜めの梁の下の線の高さ: 奥の壁の上から帯の下の縁までまっすぐ。"""
    k = K()
    yr, zr = at(x)
    return k["raker_z"] + (zr - k["band_h"] - k["raker_z"]) * (y - k["wall_y"]) / (yr - 0.3 - k["wall_y"])


def zsoff(y):
    """段の裏(踏み板の下)の高さのおよその線。"""
    T = [t for t in layout.treads(layout.stand("west")) if t["seg"] >= 4]
    Y0 = layout.stand("west")["wall"]
    a, b = T[0], [t for t in T if t["seg"] == 4][-1]
    return a["z"] + (b["z"] - a["z"]) * (y - Y0 - a["d0"]) / (b["d0"] - a["d0"]) - 0.50      # 段の後ろの縁でも床から 14 cm 下(−0.2 では、柱の梁が段の床の上へ出ていた)


# ---- 帯 ----------------------------------------------------------------

def _band(c):
    k = K()
    h, hc = k["band_h"], k["cope_h"]
    skin, cop, j, lip = M.get("concrete_band"), M.get("coping_blue"), M.get("joint_dark"), M.get("concrete_light")
    P = rim_pts()
    mb, sk = MB(), MB()
    N = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        N.append((-(b[1] - a[1]) / L, (b[0] - a[0]) / L))                    # 外向き
    Q = lambda i, o, dz: (P[i][0] + N[i][0] * o, P[i][1] + N[i][1] * o, P[i][2] + dz)
    for i in range(len(P) - 1):
        sk.face((Q(i + 1, 0.0, -h), Q(i, 0.0, -h), Q(i, 0.0, -hc), Q(i + 1, 0.0, -hc)), skin)
        mb.face((Q(i + 1, 0.035, -hc), Q(i, 0.035, -hc), Q(i, 0.035, 0.06), Q(i + 1, 0.035, 0.06)), cop)
        mb.face((Q(i + 1, 0.035, 0.06), Q(i, 0.035, 0.06), Q(i, -0.3, 0.06), Q(i + 1, -0.3, 0.06)), cop)
        mb.face((Q(i + 1, 0.035, -hc), Q(i, 0.035, -hc), Q(i, -0.02, -hc), Q(i + 1, -0.02, -hc))[::-1], cop)
        mb.face((Q(i, 0.0, -h), Q(i + 1, 0.0, -h), Q(i + 1, -0.3, -h), Q(i, -0.3, -h)), lip)
        mb.face((Q(i, -0.3, -h), Q(i + 1, -0.3, -h), Q(i + 1, -0.3, -0.5), Q(i, -0.3, -0.5)), lip)
    for i in (0, len(P) - 1):
        mb.face((Q(i, 0.0, -h), Q(i, -0.3, -h), Q(i, -0.3, 0.0), Q(i, 0.0, 0.0)), skin)

    def strip(x, w, z0, z1, e, mat):
        (ya, za), (yb, zb) = at(x - w), at(x + w)
        mb.face(((x + w, yb + e, zb + z0), (x - w, ya + e, za + z0), (x - w, ya + e, za + z1), (x + w, yb + e, zb + z1)), mat)
    for x in k["joints"]:
        for s in (-1, 1):
            strip(s * x, 0.012, -h, -hc, 0.006, j)
    strip(-k["pipe_x"], 0.07, -h - 0.03, 0.0, 0.03, M.get("white_paint"))          # 旗竿の下の白い縦の帯(伸縮の継ぎ目)
    strip(k["pipe_x"], 0.07, -h - 0.03, 0.0, 0.03, M.get("white_paint"))
    x = -92.0
    while x < 92.5:
        strip(x, 0.008, -hc, 0.05, 0.042, j)
        x += 1.85
    mb.build("west_band_trim", c)
    merge_by_distance(sk.build("west_band", c, smooth=True))
    # 帯の文字「熊谷ラグビー場 / Kumagaya Rugby Stadium」
    S = k["sign"]
    x = S["x"]
    (ya, za), (yb, zb) = at(x - 2.0), at(x + 2.0)
    y, z = at(x)
    L = math.hypot(4.0, yb - ya)
    n = (-(yb - ya) / L, 4.0 / L, 0.0)
    up = (-S["tilt"], 0.0, 1.0)                                          # 縁にそって南へ少し下がる
    t = M.get("sign_char")
    o = lambda dz: (x + n[0] * 0.05, y + n[1] * 0.05 - 0.02, dz)
    a = text_obj("sign_back_jp", "熊谷ラグビー場", S["h_jp"], t, c, o(S["z_jp"]), n, jp=True, extrude=0.05, max_width=S["w_jp"], up=up)
    b = text_obj("sign_back_en", "Kumagaya Rugby Stadium", S["h_en"], t, c, o(S["z_en"]), n, extrude=0.045, max_width=S["w_en"], up=up)


# ---- 段の裏 ------------------------------------------------------------

def _soffit(c):
    """段の裏(写真 06): 踏み板の下の面と、段ごとに下がる小梁が交互に並ぶ。最上段の後ろは帯の内側まで斜めの板。"""
    conc = M.get("concrete")
    for name in [n for n in layout.names() if layout.base_name(n) == "west"]:
        st = layout.stand(name)
        T = [t for t in layout.treads(st) if t["seg"] >= 4]
        mb = MB(layout.xf(name))
        R = layout.rim(name)
        if len(R) == 2:
            m = 4
            R = [tuple(p + (q - p) * i / m for p, q in zip(R[0], R[1])) for i in range(m + 1)]
        ur = {}

        def cl(u, d):
            if d not in ur:
                ur[d] = layout.u_range(st, d)
            a, b = ur[d]
            return min(max(u, a), b)
        for (u0, o0, i0, z0), (u1, o1, i1, z1) in zip(R, R[1:]):
            last = None
            for t in T:
                a0, a1, b0, b1 = min(t["d0"], i0), min(t["d0"], i1), min(t["d1"], i0), min(t["d1"], i1)
                if b0 - a0 < 1e-6 and b1 - a1 < 1e-6:
                    continue
                za, zb = t["z"] - 0.15, t["z"] - 0.15 - max(t["riser"], 0.3) - 0.16
                q = lambda u, d, z: (cl(u, d), d, z)
                mb.face((q(u0, a0, za), q(u0, b0, za), q(u1, b1, za), q(u1, a1, za)), conc)
                w = 0.2
                a0, a1 = a0 + 0.03, a1 + 0.03                  # 段の立ち上がりと同じ面に重ねない(重なると黒くなる)
                if b0 - a0 > w and b1 - a1 > w:
                    mb.face((q(u0, a0 + w, zb), q(u1, a1 + w, zb), q(u1, a1 + w, za), q(u0, a0 + w, za)), conc)
                    mb.face((q(u0, a0, zb), q(u1, a1, zb), q(u1, a1 + w, zb), q(u0, a0 + w, zb))[::-1], conc)
                    mb.face((q(u0, a0, zb), q(u1, a1, zb), q(u1, a1, za), q(u0, a0, za))[::-1], conc)
                last = za
            if last is not None:
                e0, e1 = max(i0, 0.0), max(i1, 0.0)
                mb.face(((u0, e0, last - 0.25), (u0, o0 - 0.3, z0 - 0.45), (u1, o1 - 0.3, z1 - 0.45), (u1, e1, last - 0.25)), conc)
        mb.build("west_soffit_" + name, c)


# ---- 柱と斜めの梁 ------------------------------------------------------

def _plate(mb, x, w, pts, mat):
    """X 方向の厚さ 2w の板。pts は (y, z) の輪郭。"""
    n = len(pts)
    for i in range(n):
        (y0, z0), (y1, z1) = pts[i], pts[(i + 1) % n]
        mb.face(((x - w, y0, z0), (x + w, y0, z0), (x + w, y1, z1), (x - w, y1, z1)), mat)
    mb.face([(x - w, y, z) for (y, z) in pts], mat)
    mb.face([(x + w, y, z) for (y, z) in pts[::-1]], mat)


def cols():
    k = K()
    n = k["col_n"]
    return [k["bay"] * (i + 0.5) for i in range(n)]


def _frames(c):
    k = K()
    conc, j = M.get("concrete_light"), M.get("joint_dark")
    mb = MB()
    w, dp = k["col_w"] / 2, k["col_d"]
    yw = k["wall_y"]
    X = sorted([s * x for x in cols() for s in (-1, 1)])
    mids = sorted([s * k["bay"] * i for i in range(k["col_n"] + 1) for s in (-1, 1) if i or s > 0])
    xe = k["bay"] * k["col_n"]
    for x in X + mids:
        main = x in X
        yr, zr = at(x)
        top = lambda y: min(zsoff(y) - 0.02, zr - 0.5)
        ys = [yw + (yr - 0.3 - yw) * i / 6 for i in range(7)]
        low = [(y, zlow(x, y)) for y in ys]
        up = [(y, top(y)) for y in ys[::-1]]
        _plate(mb, x, (0.45 if main else 0.32), low + up, conc)
    for x in X:
        y1 = yf(x)
        y0 = y1 - dp
        zg = terrain.gz(x, y1) - 0.4
        zt = zsoff(y0) - 0.05
        mb.box(x - w, x + w, y0, y1, zg, zt, conc)
        for z in k["col_joints"]:
            mb.box(x - w - 0.004, x + w + 0.004, y0 - 0.004, y1 + 0.004, z - 0.01, z + 0.01, j, bottom=False)
    # 柱の間の長い梁(柱の前から 0.95 m 奥)。写真のある 3 か所は柱の南の脇で下へ太くなる
    H = [s * h for h in k["haunch"] for s in (-1, 1)]
    XX = [-xe - 0.6] + X + [xe + 0.6]
    for xa, xb in zip(XX, XX[1:]):
        a, b = xa + (w if xa in X else 0.0), xb - (w if xb in X else 0.0)
        ya, yb = yf(xa) - k["beam_set"], yf(xb) - k["beam_set"]
        F = lambda x: ya + (yb - ya) * (x - xa) / (xb - xa)
        zb = lambda x: zlow(x, F(x)) - 0.05
        pts = [(a, zb(a)), (b, zb(b))]
        if xb in H and xb < 0:
            pts = [(a, zb(a)), (b - 1.8, zb(b - 1.8)), (b, zb(b) - 0.62)]
        if xa in H and xa > 0:
            pts = [(a, zb(a) - 0.62), (a + 1.8, zb(a + 1.8)), (b, zb(b))]
        for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
            for o in (0.0, -k["beam_t"]):
                mb.face(((x0, F(x0) + o, z0), (x1, F(x1) + o, z1), (x1, F(x1) + o, zsoff(F(x1) + o)), (x0, F(x0) + o, zsoff(F(x0) + o)))[::(-1 if o == 0 else 1)], conc)
            mb.face(((x0, F(x0), z0), (x0, F(x0) - k["beam_t"], z0), (x1, F(x1) - k["beam_t"], z1), (x1, F(x1), z1)), conc)
    # 奥の壁の上の梁
    mb.box(-xe - 4.0, xe + 4.0, yw, yw + 0.45, k["raker_z"] - 0.15, zsoff(yw), conc)
    # 帯の継ぎ目から奥へ下る 2 本の管
    pipe = M.get("lamp_grey")
    for s in (-1, 1):
        x = s * k["pipe_x"]
        yr, zr = at(x)
        for o in (-0.11, 0.11):
            mb.cyl((x + o, yr - 0.35, zr - k["band_h"] - 0.12), (x + o, yw + 0.5, k["raker_z"] - 0.1), 0.06, pipe, n=8)
    mb.build("west_frames", c)
    # 出入口の札(柱の南の面。写真は W8。ほかは同じ形とした)
    t = M.get("text_dark")
    for (x, no) in k["labels"]:
        x = float(x)
        s = -1 if x < 0 else 1
        y = yf(x) - 1.18
        xo = x + s * (w + 0.008)
        n = (float(s), 0.0, 0.0)
        text_obj("gate_t_" + no, "GATE", 0.13, t, c, (xo, y, 7.19), n, extrude=0.004)
        text_obj("gate_" + no, no, 0.57, t, c, (xo, y, 6.6), n, extrude=0.006, max_width=0.85)
        ab = MB()
        for (p, q) in (((-0.42, 0.0), (0.42, 0.0)), ((0.42, 0.0), (0.27, 0.13)), ((0.42, 0.0), (0.27, -0.13))):
            ab.bar((xo, y - p[0], 6.12 + p[1]), (xo, y - q[0], 6.12 + q[1]), 0.03, 0.03, t)
        ab.build("gate_a_" + no, c)


# ---- 奥の壁 ------------------------------------------------------------

def _inner(c):
    """奥の壁: 明るい板、出入口の口(両脇の壁が奥へ入る)、青緑の小窓、丸い換気口。"""
    k = K()
    wall, j, dark, stp = M.get("concrete_band"), M.get("joint_dark"), M.get("wall_dark"), M.get("concrete_floor")
    mb = MB()
    yw, zf, zt = k["wall_y"], k["floor"], k["raker_z"] - 0.15
    G = sorted([v["us"][i] for v in layout.stand("west")["voms"] if v["seg"] == 2 for i in range(len(v["us"]))])
    hw = k["mouth_w"] / 2
    xe = 70.5
    cur = -xe
    for g in G + [None]:
        b = xe if g is None else g - hw
        mb.face(((b, yw, zf - 1.4), (cur, yw, zf - 1.4), (cur, yw, zt), (b, yw, zt)), wall)
        if g is None:
            break
        a1, b1, y2, zl = g - hw, g + hw, 66.4, 7.1
        for x, f in ((a1, 1), (b1, -1)):
            mb.face(((x, y2, zf), (x, yw, zf), (x, yw, zl), (x, y2, zl))[::f], wall)
        mb.face(((b1, y2, zf), (a1, y2, zf), (a1, y2, zl), (b1, y2, zl)), M.get("black"))
        mb.face(((a1, y2, zl), (b1, y2, zl), (b1, yw, zl), (a1, yw, zl)), dark)
        mb.face(((b1, yw, zl), (a1, yw, zl), (a1, yw, zt), (b1, yw, zt)), wall)
        mb.rect(a1, b1, y2, yw, zf, stp)
        cur = b1
    teal, vent, fr = M.get("glass_teal"), M.get("lamp_grey"), M.get("aluminium")
    e = yw + 0.006
    line = lambda x0, x1, z0, z1: mb.face(((x1, e, z0), (x0, e, z0), (x0, e, z1), (x1, e, z1)), j)
    for s in (-1, 1):
        for g in (-9.5, -28.5, -47.5, -66.5):
            m = lambda dx: s * (g + dx)
            for dx in (5.2, 6.5, 7.8, -5.3, -6.6):
                x = m(dx)
                mb.box(x - 0.29, x + 0.29, yw, yw + 0.012, 4.9, 5.72, teal, bottom=False)
                for (a, b, z0, z1) in ((-0.32, 0.32, 5.7, 5.74), (-0.32, -0.28, 4.9, 5.74), (0.28, 0.32, 4.9, 5.74)):
                    mb.box(x + a, x + b, yw, yw + 0.03, z0, z1, fr, bottom=False)
            for dx in (2.6, 3.1, 5.2, 6.5, 7.9, -4.8, -5.2, -6.6):
                x = m(dx)
                if abs(dx) < hw + 0.2:
                    continue
                mb.cyl((x, yw, 6.5), (x, yw + 0.07, 6.5), 0.13, vent, n=14, caps=True)
            for dx in (3.7, 4.6, 7.0, 9.4, -3.6, -6.0):
                x = m(dx)
                line(x - 0.01, x + 0.01, zf, zt)
            a, b = sorted((m(hw), m(19.0 - hw)))
            line(a, min(b, 0.0) if s < 0 else b, 6.05, 6.07)
    # 出入口の横の大きな番号(写真 06 の奥に「W6」が見える)
    mb.build("west_inner_wall", c)
    t = M.get("text_dark")
    for no, g in (("W9", -66.5), ("W7", -28.5), ("W6", -9.5), ("W5", 9.5), ("W4", 28.5), ("W2", 66.5)):
        text_obj("gate_in_" + no, no, 0.6, t, c, (g + (3.0 if g < 0 else -3.0), yw + 0.02, 5.3), (0.0, 1.0, 0.0), extrude=0.005)


# ---- 外の通路 ----------------------------------------------------------

def _seg(mb, p, q, o0, o1, z0, z1, mat, bottom=True):
    """平面の線 p→q を、外へ o0〜o1(負は内)ずらした厚い板。"""
    L = math.dist(p, q)
    n = (-(q[1] - p[1]) / L, (q[0] - p[0]) / L)
    P = [(p[0] + n[0] * o0, p[1] + n[1] * o0), (q[0] + n[0] * o0, q[1] + n[1] * o0), (q[0] + n[0] * o1, q[1] + n[1] * o1), (p[0] + n[0] * o1, p[1] + n[1] * o1)]
    mb.prism(P, min(z0, z1), max(z0, z1), mat)


def _rail(mb, P, h, mat, r=0.03, post=1.9, ends=True):
    """折れ線にそう手すり(端は下へ曲がる)。P は (x, y, z) の足もとの点。"""
    up = [(p[0], p[1], p[2] + h) for p in P]
    for p, q in zip(up, up[1:]):
        mb.cyl(p, q, r, mat, n=8)
    if ends:
        for p in (0, -1):
            mb.cyl(up[p], P[p], r, mat, n=8)
    for p, q in zip(P, P[1:]):
        L = math.dist(p, q)
        m = max(1, int(round(L / post)))
        for i in range(0 if not ends else 1, m):
            s = i / m
            a = [p[t] + (q[t] - p[t]) * s for t in range(3)]
            mb.cyl(a, (a[0], a[1], a[2] + h), r * 0.8, mat, n=6)


def bays():
    """南の外の通路の区間 [(北の X, 南の X)](柱の間)。最後は端の階段まで。"""
    k = K()
    w = k["col_w"] / 2
    X = [x for x in cols() if x > 31.0]
    out = [(-k["bay_x0"], -X[0] + w)]
    for a, b in zip(X, X[1:]):
        out.append((-a - w, -b + w))
    out.append((-X[-1] - w, -k["end_x"]))
    return out


def _passage(c, s):
    k = K()
    conc, band, j, alu, fl = M.get("concrete_light"), M.get("concrete_band"), M.get("joint_dark"), M.get("rail_grey"), M.get("concrete_floor")
    mb = _mb(s)
    zf, yw = k["floor"], k["wall_y"]
    zp = k["parapet_z"]
    for (xa, xb) in bays():
        p, q = (xb, yf(xb)), (xa, yf(xa))
        # 床と裏
        for z, f in ((zf, 1), (zf - 0.5, -1)):
            mb.face([(p[0], yw, z), (q[0], yw, z), (q[0], q[1] - 0.05, z), (p[0], p[1] - 0.05, z)][::f], fl if f > 0 else conc)
        _seg(mb, p, q, -0.2, 0.0, zf - 0.16, zp, band)
        _seg(mb, p, q, -0.02, 0.012, zf + 0.0, zf + 0.015, j)
        _seg(mb, p, q, -0.62, -0.3, k["fascia_z"], zf - 0.05, conc)
        a, b = p, q
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        e = 0.12
        _rail(mb, [(a[0] + t[0] * e, a[1] + t[1] * e - 0.1, zp), (b[0] - t[0] * e, b[1] - t[1] * e - 0.1, zp)], k["rail_z"] - zp, alu)
    # 柱の後ろの床(区間のすき間)
    w = k["col_w"] / 2
    for x in [x for x in cols() if x > 31.0]:
        y1 = yf(x) - k["col_d"]
        for z, f in ((zf, 1), (zf - 0.5, -1)):
            mb.face([(-x - w, yw, z), (-x + w, yw, z), (-x + w, y1, z), (-x - w, y1, z)][::f], fl if f > 0 else conc)
    # 柱の脇を下りる管と、通路の端の箱(写真 06 の柱 X −52.8 と −33.6)
    pipe = M.get("lamp_grey")
    for x in (52.8, 33.6):
        px, py = -x + w + 0.12, yf(x) - 0.25
        zg = terrain.gz(s * -px, py)
        mb.cyl((px, py, zg), (px, py, 2.45), 0.07, pipe, n=8)
        mb.cyl((px, py, 2.45), (px, py + 0.02, 2.75), 0.07, pipe, n=8)
        mb.cyl((px, py, 2.45), (px - 0.12 - 2 * w - 0.45, py + 0.32, 2.45), 0.06, pipe, n=8)
        mb.box(px - 0.18, px + 0.18, py - 0.1, py + 0.2, 1.85, 2.3, conc)
    mb.build("west_passage_" + ("s" if s < 0 else "n"), c)


# ---- 1 階 --------------------------------------------------------------

def _ground_floor(c, s):
    """1 階(写真 06): 奥まった暗い通り抜け、ガラスの店(飾りの銀の球)、窓のある奥の部屋。北は鏡映(推定)。"""
    k = K()
    conc, wall, j = M.get("concrete_light"), M.get("concrete_band"), M.get("joint_dark")
    dark, blk, gl, alu = M.get("wall_dark"), M.get("recess_dark"), M.get("glass_dark"), M.get("aluminium")
    mb = _mb(s)
    zc = k["floor"] - 0.5
    B = bays()
    yb = k["room_y"]
    zg = lambda x, y: terrain.gz(s * -x, y) if s > 0 else terrain.gz(x, y)
    x0, x1 = B[0][0], B[-1][1]
    xo = -29.5                                                          # 通り抜けの奥の壁はここから南(写真 06 ではその北は奥まで暗い)
    mb.face(((xo, yb, -1.9), (x1, yb, -1.9), (x1, yb, zc), (xo, yb, zc)), wall)
    mb.face(((xo, 58.0, -1.9), (xo, yb, -1.9), (xo, yb, zc), (xo, 58.0, zc)), blk)
    mb.face(((-20.0, 58.0, -1.9), (xo, 58.0, -1.9), (xo, 58.0, zc), (-20.0, 58.0, zc)), blk)
    # 部屋の仕切り(柱の線)
    for x in (43.2, 52.8):                                              # 店の横の壁(奥行 1.5 m)
        mb.box(-x - 0.15, -x + 0.15, yf(x) - k["col_d"] - 0.3, yf(x) - k["col_d"], -1.9, zc, conc)
    # 通り抜け(X −33.6〜−43.2)の奥: 横長の暗い窓、濃い灰色の板、扉
    e = yb + 0.01
    fr = M.get("aluminium")
    for (xa, xb_, za, zb, m) in ((-37.0, -34.7, 0.6, 1.1, gl), (-36.95, -35.2, -0.5, 0.35, M.get("panel_dark")), (-34.1, -33.85, 0.15, 0.4, dark)):
        mb.box(xa, xb_, yb, e + 0.03, za, zb, m, bottom=False)
    mb.box(-35.87, -35.83, yb, e + 0.05, 0.6, 1.1, fr, bottom=False)
    for x in (-32.65, -31.95, -31.2, -30.45):                           # 折り畳みの柵
        mb.box(x - 0.03, x + 0.03, yb + 0.5, yb + 0.56, -1.25, 0.45, M.get("dark_steel"), bottom=False)
    for z in (-1.1, -0.3, 0.42):
        mb.box(-32.65, -30.45, yb + 0.5, yb + 0.55, z - 0.02, z + 0.02, M.get("dark_steel"), bottom=False)
    for x in (-34.5, -37.3, -39.7, -42.0):
        mb.box(x - 0.01, x + 0.01, yb, e, -1.4, zc, j, bottom=False)
    # 店(X −43.2〜−52.8)
    (xa, xb) = B[2]
    p, q = (xb, yf(xb) - 0.35), (xa, yf(xa) - 0.35)
    L = math.dist(p, q)
    t = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (-t[1], t[0])
    F = lambda a, o, z: (p[0] + t[0] * a + n[0] * o, p[1] + t[1] * a + n[1] * o, z)

    def blk_(a0, a1, o0, o1, z0, z1, m):
        R = ((a0, o0), (a1, o0), (a1, o1), (a0, o1))
        for u, v in zip(R, R[1:] + R[:1]):
            mb.face((F(*u, z0), F(*v, z0), F(*v, z1), F(*u, z1)), m)
        mb.face([F(*u, z1) for u in R], m)
        mb.face([F(*u, z0) for u in R[::-1]], m)
    zt = k["fascia_z"]
    base = [(0.0, 0.0), (L, 0.0), (L, 0.55), (0.0, 0.55)]                      # 前へふくらむ白い低い壁(上は少し引っ込む)
    top = [(0.15, 0.0), (L - 0.15, 0.0), (L - 0.15, 0.3), (0.15, 0.3)]
    zb0, zb1 = -1.55, -0.6
    for i in range(4):
        a, b = i, (i + 1) % 4
        mb.face((F(*base[a], zb0), F(*base[b], zb0), F(*top[b], zb1), F(*top[a], zb1)), wall)
    mb.face([F(*u, zb1) for u in top], wall)
    half = [F(L * 0.5 + 0.62 * math.cos(math.pi + math.pi * i / 14), 0.43, -0.66 + 0.42 * math.sin(math.pi + math.pi * i / 14)) for i in range(15)]
    mb.face(half, M.get("steel_dark_plate"))
    blk_(0.0, L, -1.5, -1.45, zb1, zt, blk)                                     # 店の中(暗い)
    fr2 = M.get("aluminium")
    fr = M.get("frosted_panel")
    nm = 8
    for i in range(nm + 1):
        a = L * i / nm
        blk_(max(0.0, a - 0.11), min(L, a - 0.03), -0.12, 0.1, zb1, zt, M.get("dark_steel"))
        blk_(max(0.0, a - 0.02), min(L, a + 0.05), -0.1, 0.06, zb1, 1.55, M.get("beige_post"))
        if i < nm:
            for (z0, z1) in ((-0.5, 0.2), (0.32, 0.85), (0.97, 1.55)):
                blk_(a + 0.07, a + L / nm - 0.14, 0.0, 0.02, z0, z1, fr)
            blk_(a + L / nm * 0.5 - 0.09, a + L / nm * 0.5 + 0.09, 0.02, 0.28, 1.98, 2.1, alu)   # 上の小さな灯り
    for z in (0.26, 0.91):
        blk_(0.0, L, -0.1, 0.03, z - 0.05, z + 0.05, M.get("dark_steel"))
    # 飾りの球: 光る帯を編んだ横長の球(幅 1.5 m、高さ 1.1 m)
    ce = Vector(F(L * 0.5, 0.42, 0.78))
    sil = M.get("steel_shiny")
    rng = random.Random(5)
    ex = (Vector((t[0], t[1], 0)), Vector((n[0], n[1], 0)), Vector((0, 0, 1)))
    for i in range(15):
        ax = Vector((rng.uniform(-0.7, 0.7), rng.uniform(-0.25, 0.25), rng.choice((-1, 1)) * rng.uniform(0.35, 1.0))).normalized()
        u = ax.orthogonal().normalized()
        v = ax.cross(u)
        off = rng.uniform(-0.62, 0.62)
        rr = math.sqrt(1 - off * off)
        d_ = rng.uniform(0.92, 1.06)
        E = lambda r, d, d_=d_: ce + (ex[0] * r.x * 0.75 * d + ex[1] * r.y * 0.34 * d + ex[2] * r.z * 0.55 * d) * d_
        N = 28
        for m in range(N):
            a0, a1 = 2 * math.pi * m / N, 2 * math.pi * (m + 1) / N
            pts = []
            for (a, w) in ((a0, -0.065), (a1, -0.065), (a1, 0.065), (a0, 0.065)):
                pts.append(E(ax * (off + w) + (u * math.cos(a) + v * math.sin(a)) * rr, 1.0))
            mb.face(pts, sil)
    # 南の部屋(X −52.8〜−62.4): 低い窓と奥の窓
    mb.box(-61.5, -52.0, yb, yb + 0.03, 0.5, 0.97, gl, bottom=False)
    mb.box(-61.5, -52.2, yb, yb + 0.05, -0.5, 0.28, M.get("glass_dark"), bottom=False)
    for i in range(8):
        x = -52.2 - i * 1.3
        mb.box(x - 0.03, x + 0.03, yb, yb + 0.07, -0.5, 0.97, fr2, bottom=False)
    mb.build("west_ground_" + ("s" if s < 0 else "n"), c)


# ---- 大階段 ------------------------------------------------------------

def foot(x):
    """大階段の足もとの線。"""
    k = K()
    return k["foot_y"] - k["foot_sag"] * (x / 30.5) ** 2


def xw(y):
    """大階段の脇の壁の内の面の |X|(弧に直角な斜めの線)。"""
    (xa, ya), (xb, yb) = K()["wall_line"]
    return xa + (xb - xa) * (y - ya) / (yb - ya)


def _flight(mb, X, Y, z0, n, rise, run, mat, nose):
    """弧にそう段。X は分点(関数なら段ごとの Y のずれから求める)、Y(x) は最初の蹴上げの線。"""
    XF = X if callable(X) else (lambda o: X)
    for i in range(n):
        o, z = i * run, z0 + i * rise
        X = XF(o)
        for a, b in zip(X, X[1:]):
            ya, yb = Y(a) - o, Y(b) - o
            mb.face(((b, yb, z - (0.35 if i == 0 else 0.0)), (a, ya, z - (0.35 if i == 0 else 0.0)), (a, ya, z + rise), (b, yb, z + rise)), mat)
            mb.face(((b, yb + 0.003, z + rise - 0.045), (a, ya + 0.003, z + rise - 0.045), (a, ya + 0.003, z + rise - 0.004), (b, yb + 0.003, z + rise - 0.004)), nose)
            if i < n - 1:
                mb.face(((a, ya, z + rise), (a, ya - run, z + rise), (b, yb - run, z + rise), (b, yb, z + rise))[::-1], mat)
        # 石の縦の目地(1 段ごとにずらす)
        x = X[0] + 0.45 + (i * 0.37) % 0.9
        while x < X[-1]:
            y = Y(x) - o
            mb.box(x - 0.009, x + 0.009, y, y + 0.004, z, z + rise - 0.03, nose, bottom=False)
            x += 0.9
    return (n - 1) * run, z0 + n * rise


def _hand(mb, p, q, mat):
    """段の手すり 1 本: 下は足もとの柱から折れて上り、上は丸く曲がって下りる(写真 06)。p, q は足もとの点。"""
    h = 0.88
    a, b = Vector(p) + Vector((0, 0, h)), Vector(q) + Vector((0, 0, h))
    d = (b - a)
    dh = Vector((d.x, d.y, 0)).normalized()
    e = b + dh * 0.12 + Vector((0, 0, 0.02))
    g = b + dh * 0.22 + Vector((0, 0, -0.1))
    r = 0.027
    for u, v in ((Vector(p), a), (a, b), (b, e), (e, g), (g, Vector((g.x, g.y, q[2])))):
        mb.cyl(u, v, r, mat, n=8)
    for t in (0.34, 0.68):
        m = a + d * t
        mb.cyl((m.x, m.y, m.z), (m.x, m.y, m.z - h - 0.05), r * 0.8, mat, n=6)


def _grand(c):
    k = K()
    stone, nose, conc, band = M.get("stair_stone"), M.get("stair_line"), M.get("concrete_light"), M.get("concrete_band")
    alu = M.get("rail_grey")
    mb = MB()
    n, rise, run, land = k["steps"], k["rise"], k["run"], k["land"]
    x1 = k["stair_x"]
    dl, dr = k["divider"]
    zl = k["platform"] - n * rise
    z0 = zl - n * rise
    y2 = lambda x: foot(x) - (n - 1) * run - land                      # 2 つ目の段の最初の線
    ye = lambda x: y2(x) - (n - 1) * run                               # 台の縁
    for (xa, xb) in ((-x1, dl), (dr, x1)):
        def XX(o, xa=xa, xb=xb):
            e = xw(foot(x1) - o)
            a, b = (-e, xb) if xa < 0 else (xa, e)
            return [a + (b - a) * i / 14 for i in range(15)]
        X = XX(0.0)
        _flight(mb, XX, foot, z0, n, rise, run, stone, nose)
        for a, b in zip(X, X[1:]):
            mb.face(((a, foot(a) - (n - 1) * run, zl), (a, y2(a), zl), (b, y2(b), zl), (b, foot(b) - (n - 1) * run, zl))[::-1], stone)
        _flight(mb, lambda o: XX(o + (n - 1) * run + land), y2, zl, n, rise, run, stone, nose)
    # 台(柱のまわり)と、その奥の短い段、通路の高さの床
    zp, zf, yw = k["platform"], k["floor"], k["wall_y"]
    X = [-29.4 + 2 * 29.4 * i / 28 for i in range(29)]
    yi = lambda x: yf(x) - k["inner_set"]
    ni = k["inner_steps"]
    ri = (zf - zp) / ni
    for a, b in zip(X, X[1:]):
        yq = lambda x: yi(x) if not -15.5 < (a + b) / 2 < 20.2 else 72.5
        mb.face(((a, ye(a), zp), (a, yq(a), zp), (b, yq(b), zp), (b, ye(b), zp))[::-1], stone)
        yt = lambda x: yi(x) - (ni - 1) * 0.3
        yt2 = lambda x: yt(x) if not -15.5 < (a + b) / 2 < 20.2 else 72.5
        mb.face(((a, yt2(a), zf), (a, yw, zf), (b, yw, zf), (b, yt2(b), zf))[::-1], M.get("concrete_floor"))
    for (xa, xb) in ((-28.4, -15.0), (19.8, 28.4)):
        XX = [xa + (xb - xa) * i / 6 for i in range(7)]
        _flight(mb, XX, yi, zp, ni, ri, 0.3, stone, nose)
        for i in range(5):
            x = xa + (xb - xa) * (i + 0.5) / 5
            _hand(mb, (x, yi(x), zp + ri), (x, yi(x) - (ni - 1) * 0.3 - 0.1, zf), alu)
        # 上の柵(白い鋼の縦の棒)
        a, b = (xa + 5.5, xb - 0.5) if xa < 0 else (xa + 0.5, xb - 5.5)
        y0 = yi((a + b) / 2) - (ni - 1) * 0.3 - 0.5
        g = M.get("grey_steel")
        for z in (zf + 0.12, zf + 1.15):
            mb.bar((a, y0, z), (b, y0, z), 0.05, 0.05, g)
        x = a
        while x <= b + 1e-6:
            mb.bar((x, y0, zf), (x, y0, zf + 1.15), 0.035, 0.035, g)
            x += 0.42
    XX = [-15.0 + 34.8 * i / 12 for i in range(13)]                     # 段のない所(箱の間)の奥の壁
    for a, b in zip(XX, XX[1:]):
        mb.face(((b, 72.5, zp), (a, 72.5, zp), (a, 72.5, zsoff(72.5)), (b, 72.5, zsoff(72.5))), conc)
    for x in (-15.0, 19.8):                                             # 台の奥の脇
        mb.face(((x, 72.5, zp), (x, yi(x) - (ni - 1) * 0.3, zp), (x, yi(x) - (ni - 1) * 0.3, zf + 1.1), (x, 72.5, zf + 1.1)), conc)
    # 両脇の壁(段にそって折れ、下は空いて 1 階が見える)
    for s in (-1, 1):
        t = 0.28
        f = foot(x1)
        ya, yb, yc = f - (n - 1) * run, y2(x1), ye(x1)
        G = lambda y, o: s * (xw(y) + o)
        top = [(f + 0.12, z0 + 1.1), (ya + 0.15, zl + 0.98), (yb + 0.15, zl + 0.95), (yc + 0.05, zp + 0.9), (k["wall_line"][1][1], zp + 0.88)]
        bot = [(f + 0.12, -1.6), (f - 0.5, -1.6), (f - 0.75, z0 + 0.15), (ya + 0.0, zl - 0.14), (yb - 0.35, zl - 0.12), (yc - 0.15, zp - 0.3), (k["wall_line"][1][1], zp - 0.3)]
        pts = bot + top[::-1]
        for o in (0.0, t):
            mb.face([(G(y, o), y, z) for (y, z) in pts][::(1 if (o == 0.0) == (s < 0) else -1)], band)
        for (p, q) in zip(pts, pts[1:] + pts[:1]):
            m = M.get("coping_grey") if p in top and q in top else band
            mb.face(((G(p[0], 0), *p), (G(p[0], t), *p), (G(q[0], t), *q), (G(q[0], 0), *q)), m)
        _rail(mb, [(G(y - 0.1, t / 2), y - 0.1, z) for (y, z) in top], 0.2, alu, r=0.028, post=1.6)
    # 段の裏(斜めの板)と、下の暗い壁
    for (xa, xb) in ((-x1, dl), (dr, x1)):
        L = [(foot(0) - foot(0) - 0.6, z0), (-(n - 1) * run, zl - 0.2), (-(n - 1) * run - land - 0.1, zl - 0.2), (-2 * (n - 1) * run - land, zp - 0.3)]
        X = [xa + (xb - xa) * i / 7 for i in range(8)]
        for (o0, q0), (o1, q1) in zip(L, L[1:]):
            for a, b in zip(X, X[1:]):
                mb.face(((a, foot(a) + o0, q0), (b, foot(b) + o0, q0), (b, foot(b) + o1, q1), (a, foot(a) + o1, q1)), conc)
        for a, b in zip(X, X[1:]):
            mb.face(((a, ye(a), zp - 0.3), (b, ye(b), zp - 0.3), (b, yw, zp - 0.3), (a, yw, zp - 0.3)), conc)
    for s in (-1, 1):
        x = s * (x1 - 5.0)
        f = foot(x)
        P = [(yw, -1.8), (f - 0.8, -1.8), (f - (n - 1) * run, zl - 0.3), (f - (n - 1) * run - land, zl - 0.3), (ye(x), zp - 0.4), (yw, zp - 0.4)]
        mb.face([(x, y, z) for (y, z) in P], M.get("recess_dark"))
        x = s * k["bay_x0"]
        mb.face(((x, yw, zp - 0.3), (x, yf(x) - 0.1, zp - 0.3), (x, yf(x) - 0.1, zf), (x, yw, zf)), conc)
    # 真ん中の仕切り: 斜めの上の面に鋼の笠木がついた 2 枚の壁と、間の溝(空中写真で暗い)
    P = [(foot(0) + 1.0, z0 + 1.05), (foot(0) - (n - 1) * run + 0.6, zl + 0.95), (y2(0) + 0.9, zl + 0.97), (ye(0) + 0.35, zp + 0.92), (ye(0) - 0.6, zp + 0.92)]
    zz = -1.6
    for (xa, xb) in ((dl, dl + 0.32), (dr - 0.75, dr)):
        for (p, q) in zip(P, P[1:]):
            for x, f in ((xa, -1), (xb, 1)):
                mb.face(((x, p[0], zz), (x, q[0], zz), (x, q[0], q[1]), (x, p[0], p[1]))[::f], band)
            mb.bar((xa + 0.16, p[0], p[1] + 0.03), (xa + 0.16, q[0], q[1] + 0.03), 0.3, 0.07, M.get("coping_blue"))
            if xb - xa > 0.5:
                mb.face(((xa, *p), (xb, *p), (xb, *q), (xa, *q)), M.get("coping"))
        _rail(mb, [((xa + xb) / 2, y, z) for (y, z) in P], 0.42, alu, post=2.2)
    a, b = dl + 0.32, dr - 0.75
    mb.face(((b, P[0][0], zz), (dl, P[0][0], zz), (dl, P[0][0], P[0][1]), (b, P[0][0], P[0][1])), band)
    mb.face(((dr, P[0][0], zz), (b, P[0][0], zz), (b, P[0][0], P[0][1]), (dr, P[0][0], P[0][1])), band)
    for (p, q) in zip(P, P[1:]):
        mb.face(((a, p[0], p[1] - 0.9), (b, p[0], p[1] - 0.9), (b, q[0], q[1] - 0.9), (a, q[0], q[1] - 0.9))[::-1], M.get("asphalt_dark"))
    # 手すり(約 3.7 m おき。下の段と上の段で別)
    XR = [x for x in k["rails"]]
    for x in XR:
        f = foot(x)
        _hand(mb, (x, f + 0.05, z0), (x, f - (n - 1) * run, zl), alu)
        _hand(mb, (x, y2(x) + 0.05, zl), (x, ye(x), zp), alu)
    mb.build("west_grand_stair", c)
    # 街灯: 大階段の南の脇(濃い茶の角の柱に平たい頭)と、北の先の 2 本
    lb = MB()
    pole, hd = M.get("lamp_brown"), M.get("lamp_grey")
    for (x, y) in k["lamps"]:
        z = terrain.gz(x, y)
        t = 4.25
        lb.box(x - 0.08, x + 0.08, y - 0.08, y + 0.08, z - 0.1, t, pole)
        lb.bar((x, y, t - 0.12), (x + 0.35, y + 0.4, t - 0.12), 0.04, 0.05, pole)
        cx, cy = x + 0.52, y + 0.6
        for (r0, r1, za, zb, m) in ((0.36, 0.30, t - 0.16, t - 0.06, hd), (0.30, 0.12, t - 0.06, t + 0.06, M.get("dark_steel")), (0.18, 0.34, t - 0.32, t - 0.16, M.get("glass_rail"))):
            lb.cyl((cx, cy, za), (cx, cy, zb), r0, m, n=8, r1=r1, caps=True)
    # 柱から前へ出る横長の灯り(台の柱)
    for x in (-24.0, -14.4, 4.8, 24.0):
        y = yf(x)
        lb.bar((x + 0.3, y, 7.95), (x + 0.3, y + 0.3, 8.02), 0.05, 0.05, hd)
        lb.bar((x + 0.3, y + 0.22, 8.05), (x + 0.3, y + 0.85, 8.14), 0.3, 0.1, hd)
    # 赤い案内の札(柱 X −14.4 の足もと。文字は読めないので白い帯だけ)
    x, y = -15.6, yf(-15.0) + 0.08
    lb.box(x - 0.42, x + 0.42, y, y + 0.05, zp + 0.18, zp + 0.95, M.get("sign_red"))
    for i in range(3):
        lb.box(x - 0.34, x - 0.16, y + 0.05, y + 0.055, zp + 0.28 + 0.22 * i, zp + 0.42 + 0.22 * i, M.get("sign_white"))
        lb.box(x - 0.08, x + 0.32, y + 0.05, y + 0.055, zp + 0.33 + 0.22 * i, zp + 0.37 + 0.22 * i, M.get("sign_white"))
    lb.build("west_lamps", c)


# ---- 台の上の 2 つの箱 --------------------------------------------------

def _boxes(c):
    """柱の間の大きな箱(写真 06): 前は柱の線、上は段の裏まで。横の目地は 4.3 m おき。"""
    k = K()
    band, j = M.get("concrete_band"), M.get("joint_dark")
    mb = MB()
    zp = k["platform"]
    for B in k["boxes"]:
        x0, x1, y0 = B["x0"], B["x1"], B["y0"]
        y1 = B["y1"]
        n = 5
        ys = [y0 + (y1 - y0) * i / n for i in range(n + 1)]
        for a, b in zip(ys, ys[1:]):
            za, zb = zsoff(a) - 0.02, zsoff(b) - 0.02
            for x, f in ((x0, 1), (x1, -1)):
                mb.face(((x, b, zp - 0.1), (x, a, zp - 0.1), (x, a, za), (x, b, zb))[::f], band)
        mb.face(((x1, y1, zp - 0.1), (x0, y1, zp - 0.1), (x0, y1, zsoff(y1)), (x1, y1, zsoff(y1))), band)
        for z in (4.25, 8.55, 12.8):
            mb.box(x0 - 0.005, x1 + 0.005, y0, y1 + 0.005, z - 0.01, z + 0.01, j, bottom=False)
        if B["kind"] == "door":
            # 南の面: 黒い縦の溝と扉の板。前の面: ガラスの扉
            mb.box(x0 - 0.02, x0, y1 - 0.95, y1 - 0.78, zp + 0.35, 4.15, M.get("black"), bottom=False)
            for (a, b, z0, z1) in ((y1 - 0.6, y1 - 0.585, zp, 4.3), (y1 - 1.75, y1 - 1.735, zp, 4.3), (y1 - 1.75, y1 - 0.585, 4.29, 4.305)):
                mb.box(x0 - 0.006, x0, a, b, z0, z1, j, bottom=False)
            mb.box(x1 - 1.5, x1 - 0.2, y1, y1 + 0.02, zp, 4.1, M.get("glass_dark"), bottom=False)
            for x in (x1 - 1.5, x1 - 0.85, x1 - 0.2):
                mb.box(x - 0.03, x + 0.03, y1, y1 + 0.05, zp, 4.13, M.get("aluminium"), bottom=False)
        else:
            # 南の面の網の窓(縦の格子)
            a, b, z0, z1 = y1 - 2.15, y1 - 0.25, 3.75, 6.05
            mb.box(x0 - 0.01, x0, a, b, z0, z1, M.get("black"), bottom=False)
            for (p, q, u, v) in ((a - 0.12, b + 0.12, z1, z1 + 0.12), (a - 0.12, b + 0.12, z0 - 0.12, z0), (a - 0.12, a, z0, z1), (b, b + 0.12, z0, z1)):
                mb.box(x0 - 0.03, x0, p, q, u, v, band, bottom=False)
            y = a + 0.06
            while y < b:
                mb.box(x0 - 0.04, x0 - 0.015, y, y + 0.02, z0, z1, M.get("dark_steel"), bottom=False)
                y += 0.09
            for i in range(28):
                t0, t1 = 2 * math.pi * i / 28, 2 * math.pi * (i + 1) / 28
                cy, cz = (a + b) / 2, (z0 + z1) / 2
                mb.cyl((x0 - 0.012, cy + 0.78 * math.cos(t0), cz + 0.98 * math.sin(t0)), (x0 - 0.012, cy + 0.78 * math.cos(t1), cz + 0.98 * math.sin(t1)), 0.03, M.get("grey_steel"), n=5)
    mb.build("west_boxes", c)


# ---- 両端の階段 --------------------------------------------------------

def _end_stair(c, s):
    """端の階段: 足もとは |X| 77.6、約 17° 斜めに 16 段上って長い踊り場(大階段の台と同じ高さ)、そこから内へ 8 段で外の通路へ。"""
    k = K()
    E = k["end_stair"]
    stone, nose, conc, band, alu = M.get("stair_stone"), M.get("stair_line"), M.get("concrete_light"), M.get("concrete_band"), M.get("rail_grey")
    mb = _mb(s)
    a = math.radians(E["deg"])
    fx, fy = E["foot"]
    ax = (math.cos(a), -math.sin(a))                                   # 上る向き(南の座標: X が増え、Y が減る)
    nx = (-math.sin(a), -math.cos(a))                                  # 幅の向き(内へ)
    W = E["w"]
    P = lambda u, v, z: (-fx + ax[0] * u + nx[0] * v, fy + ax[1] * u + nx[1] * v, z)
    n, rise, run = E["n"], k["rise"], k["run"]
    zp = k["platform"]
    z0 = zp - n * rise
    for i in range(n):
        u, z = i * run, z0 + i * rise
        mb.face((P(u, 0, z - (0.3 if i == 0 else 0)), P(u, W, z - (0.3 if i == 0 else 0)), P(u, W, z + rise), P(u, 0, z + rise)), stone)
        mb.face((P(u - 0.003, 0, z + rise - 0.03), P(u - 0.003, W, z + rise - 0.03), P(u - 0.003, W, z + rise - 0.004), P(u - 0.003, 0, z + rise - 0.004)), nose)
        if i < n - 1:
            mb.face((P(u, 0, z + rise), P(u, W, z + rise), P(u + run, W, z + rise), P(u + run, 0, z + rise)), stone)
    ul, ue = (n - 1) * run, E["len"]
    mb.face((P(ul, 0, zp), P(ul, W, zp), P(ue, W, zp), P(ue, 0, zp)), stone)
    for (q0, q1) in (((0.7, z0), (ul, zp - 0.3)), ((ul, zp - 0.3), (ue, zp - 0.3))):
        mb.face((P(q0[0], 0, q0[1]), P(q1[0], 0, q1[1]), P(q1[0], W, q1[1]), P(q0[0], W, q0[1])), conc)
    # 壁: 外の長い壁、足もとの内の壁、踊り場の端の壁
    top = [(-0.1, z0 + 1.05), (ul - 0.1, zp + 0.98), (ue, zp + 0.98)]
    bot = [(-0.1, -1.7), (0.55, -1.7), (0.8, z0 + 0.1), (ul + 0.2, zp - 0.3), (ue, zp - 0.3)]
    t = 0.25
    for v0, v1 in ((-t, 0.0), (W, W + t)):
        pts = bot + top[::-1]
        for v in (v0, v1):
            mb.face([P(u, v, z) for (u, z) in pts], band)
        for p, q in zip(pts, pts[1:] + pts[:1]):
            mb.face((P(p[0], v0, p[1]), P(p[0], v1, p[1]), P(q[0], v1, q[1]), P(q[0], v0, q[1])), M.get("coping_grey") if p in top and q in top else band)
        _rail(mb, [P(u, (v0 + v1) / 2, z) for (u, z) in top], 0.2, alu, post=1.8)
    # 踊り場の端(|X| の小さい側)の壁と、内へ上る 8 段
    ex, ey = P(ue, 0, 0)[:2]
    ix, iy = E["up"]                                                   # 上の段の足もとの (|X| の内の端, Y)
    ni = k["inner_steps"]
    ri = (k["floor"] - zp) / ni
    q0, q1 = P(ue, -t, 0)[:2], (-ix, iy)
    wx = E["up_w"]
    mb.face(((*P(ue, 0, 0)[:2], zp), (*P(ue, W, 0)[:2], zp), (-ix - wx, iy, zp), (-ix, iy, zp)), stone)
    for i in range(ni):
        y, z = iy - 0.3 * i, zp + ri * i
        mb.face(((-ix - wx, y, z), (-ix, y, z), (-ix, y, z + ri), (-ix - wx, y, z + ri)), stone)
        mb.rect(-ix - wx, -ix, y - 0.3, y, z + ri, stone)
    ye = iy - 0.3 * ni
    mb.rect(-ix - wx, -ix, k["wall_y"], ye, k["floor"], M.get("concrete_floor"))
    mb.rect(-ix - wx, -ix, k["wall_y"], ye, k["floor"] - 0.5, conc)
    for (p, q, zpq) in ((q0, q1, (zp + 0.98, zp + 0.98)), (q1, (-ix, ye), (zp + 0.98, k["parapet_z"])), ((-ix - wx, iy), (-ix - wx, ye), (zp + 0.98, k["parapet_z"]))):
        L = math.dist(p, q)
        o = ((q[1] - p[1]) / L * 0.22, -(q[0] - p[0]) / L * 0.22)
        R = [(p[0], p[1]), (q[0], q[1]), (q[0] + o[0], q[1] + o[1]), (p[0] + o[0], p[1] + o[1])]
        zz = (zpq[0], zpq[1], zpq[1], zpq[0])
        for i in range(4):
            m = (i + 1) % 4
            mb.face(((*R[i], zp - 0.3), (*R[m], zp - 0.3), (*R[m], zz[m]), (*R[i], zz[i])), band)
        mb.face([(*R[i], zz[i]) for i in range(4)], M.get("coping_grey"))
    # 下の暗い面(階段の下は抜けている)
    mb.face((P(ul, W * 0.8, -1.6), P(ue, W * 0.8, -1.6), P(ue, W * 0.8, zp - 0.3), P(ul, W * 0.8, zp - 0.3)), M.get("wall_dark"))
    for v in (W / 3, 2 * W / 3):
        _hand(mb, P(0.0, v, z0), P(ul, v, zp), alu)
    mb.build("west_end_stair_" + ("s" if s < 0 else "n"), c)


# ---- 旗竿 --------------------------------------------------------------

def _inner_y(x):
    """X での、縁の内の壁の前の面の Y。旗の柱はその前に立つ(写真 K08・WS)。"""
    return at(x)[0] - config.load()["stands"]["west"]["back"]["cap_w"] * (1.0 if abs(x) < 73 else 1.12)


def _poles(c, s):
    """旗の柱(片側 14 本、約 3.2 m おき。写真 WS・K08・06)と、その間のカメラの柱。根もとは最上段の後ろの床。"""
    k = K()
    mb = _mb(s)
    alu = M.get("aluminium")
    for x in k["poles"] + (k["poles_n"] if s > 0 else []):
        y, z = at(x)
        y = _inner_y(x) - 0.16
        mb.cyl((-x, y, z - 1.6), (-x, y, z + k["pole_h"]), 0.055, alu, n=8, r1=0.04)
        mb.cyl((-x, y, z + k["pole_h"]), (-x, y, z + k["pole_h"] + 0.09), 0.055, alu, n=8, caps=True)
    x = k["camera_x"]
    y, z = at(x)
    y = _inner_y(x) - 0.16
    mb.cyl((-x, y, z - 1.6), (-x, y, z + 2.2), 0.06, alu, n=8)
    mb.box(-x - 0.18, -x + 0.18, y + 0.06, y + 0.3, z + 0.35, z + 0.85, M.get("lamp_grey"))
    mb.box(-x - 0.28, -x + 0.02, y - 0.06, y + 0.12, z + 1.95, z + 2.15, M.get("white_paint"))
    mb.build("flagpoles_" + ("s" if s < 0 else "n"), c)
    if s > 0:
        return
    # 風のない日にたれた旗(3 枚。柄は架空: 写真の旗はチームの旗なので色だけ似せた)
    fb = MB()
    for (x, cols_) in k["flags"]:
        y, z = at(x)
        y = _inner_y(x) - 0.16
        zt = z + k["pole_h"] - 0.15
        rng = random.Random(int(abs(x) * 10))
        nz, nu = 12, 10
        ph = rng.uniform(0, 6)
        G = []
        for i in range(nz + 1):
            v = i / nz
            w = 0.16 + 0.38 * math.sin(math.pi * min(1.0, v * 0.75 + 0.12))
            G.append([(x - w * u / nu, y + 0.09 * math.sin(u * 1.5 + ph + v * 2.2) * (0.4 + u / nu), zt - 2.3 * v - 0.55 * (u / nu) * (1 - v * 0.4)) for u in range(nu + 1)])
        for i in range(nz):
            m = M.get(cols_[min(len(cols_) - 1, int(i / nz * len(cols_)))])
            for u in range(nu):
                fb.face((G[i][u], G[i + 1][u], G[i + 1][u + 1], G[i][u + 1]), m)
    merge_by_distance(fb.build("west_flags", c, smooth=True))


# ---- 石の柱 ------------------------------------------------------------

def _egg(mb, cen, rl, rs, deg, az, mat, n=20, m=12):
    """ラグビーボール: 長い軸を水平から deg 度起こし、向きは az(ラジアン)。"""
    d = math.radians(deg)
    ax = Vector((math.cos(d) * math.cos(az), math.cos(d) * math.sin(az), math.sin(d)))
    u = ax.orthogonal().normalized()
    v = ax.cross(u)
    G = []
    for j in range(m + 1):
        th = math.pi * j / m
        r = rs * math.sin(th) ** 1.12 if 0 < j < m else 0.0
        G.append([Vector(cen) + ax * (rl * math.cos(th)) + (u * math.cos(2 * math.pi * i / n) + v * math.sin(2 * math.pi * i / n)) * r for i in range(n)])
    for j in range(m):
        for i in range(n):
            i2 = (i + 1) % n
            mb.face((G[j][i], G[j][i2], G[j + 1][i2], G[j + 1][i]), mat)


def _pillars(c):
    """ラグビーボールをのせた石の柱 5 本。北へ行くほど約 1 m ずつ高く、ボールの傾きも変わる(蹴ったボールの飛ぶ形)。"""
    k = K()
    pink, grey = M.get("stone_pink"), M.get("stone_ball")
    mb, sm = MB(), MB()
    for (x, y, zcap, deg) in k["pillars"]:
        z0 = terrain.gz(x, y)
        mb.box(x - 0.36, x + 0.36, y - 0.36, y + 0.36, z0 - 0.2, z0 + 0.26, pink)
        sm.cyl((x, y, z0 + 0.26), (x, y, z0 + 0.5), 0.33, pink, n=24, r1=0.28)
        sm.cyl((x, y, z0 + 0.5), (x, y, zcap - 0.24), 0.27, pink, n=24, r1=0.225)
        for (a, b, r) in ((zcap - 0.24, zcap - 0.17, 0.26), (zcap - 0.15, zcap - 0.08, 0.245), (zcap - 0.06, zcap, 0.265)):
            mb.cyl((x, y, a), (x, y, b), r, pink, n=24, caps=True)
        sm.cyl((x, y, zcap), (x, y, zcap + 0.16), 0.2, grey, n=20, r1=0.17)
        sm.cyl((x, y, zcap + 0.16), (x, y, zcap + 0.3), 0.17, grey, n=20, r1=0.09)
        _egg(sm, (x, y, zcap + 0.52), 0.4, 0.245, deg, math.radians(25.0), grey)
    mb.build("west_pillars", c)
    merge_by_distance(sm.build("west_pillar_shafts", c, smooth=True))


# ---- 前の道 ------------------------------------------------------------

def _road(c):
    """前の歩道の砂利の帯、道の線、暗い赤の生け垣(写真 06 と空中写真)。"""
    from .exterior_parts import plant_poly
    k = K()["road"]
    mb = MB()
    terrain.drape(mb, [tuple(p) for p in k["gravel"]], 0.018, M.get("gravel"))
    terrain.drape(mb, [tuple(p) for p in k["asphalt"]], 0.013, M.get("asphalt"))
    I0 = [tuple(p) for p in k["island"]]
    terrain.drape(mb, I0, 0.03, M.get("lawn"))
    plant_poly([(-48.9, 101.5), (-48.2, 100.5), (-46.0, 100.1), (-43.5, 100.6), (-44.5, 103.5), (-47.5, 103.6)], terrain.gz, 0.6, pitch=0.18, mat="leaf_dark")
    for p, q in zip(I0[:7], I0[1:7]):
        mb.bar((*p, terrain.gz(*p) + 0.05), (*q, terrain.gz(*q) + 0.05), 0.18, 0.24, M.get("stone_kerb"))
    L = [tuple(p) for p in k["yellow"]]
    for p, q in zip(L, L[1:]):
        d = math.dist(p, q)
        n = (-(q[1] - p[1]) / d * 0.07, (q[0] - p[0]) / d * 0.07)
        terrain.drape(mb, [(p[0] - n[0], p[1] - n[1]), (q[0] - n[0], q[1] - n[1]), (q[0] + n[0], q[1] + n[1]), (p[0] + n[0], p[1] + n[1])], 0.02, M.get("line_yellow"))
    for (x0, x1, y) in k["dashes"]:
        terrain.drape(mb, [(x0, y - 0.07), (x1, y - 0.07), (x1, y + 0.07), (x0, y + 0.07)], 0.02, M.get("line_white"))
    # 生け垣: 石の縁と、刈りそろえた葉
    H = [tuple(p) for p in k["hedge"]]
    st = M.get("stone_kerb")
    n = len(H)
    gz = terrain.gz
    for i in range(n):
        p, q = H[i], H[(i + 1) % n]
        d = math.dist(p, q)
        m = max(1, int(round(d / 0.75)))
        for a in range(m):
            t0, t1 = a / m + 0.006, (a + 1) / m - 0.006
            pa = (p[0] + (q[0] - p[0]) * t0, p[1] + (q[1] - p[1]) * t0)
            pb = (p[0] + (q[0] - p[0]) * t1, p[1] + (q[1] - p[1]) * t1)
            mb.bar((*pa, gz(*pa) + 0.08), (*pb, gz(*pb) + 0.08), 0.24, 0.3, st)
    cx, cy = sum(p[0] for p in H) / n, sum(p[1] for p in H) / n
    I = []
    for i in range(n):                                                  # 縁石の内側 0.15 m
        a, b, d = H[i - 1], H[i], H[(i + 1) % n]
        e = []
        for (p, q) in ((a, b), (b, d)):
            l = math.dist(p, q)
            e.append((-(q[1] - p[1]) / l, (q[0] - p[0]) / l))
        nx, ny = e[0][0] + e[1][0], e[0][1] + e[1][1]
        l = math.hypot(nx, ny)
        I.append((b[0] + nx / l * 0.15, b[1] + ny / l * 0.15))
    A = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(H, H[1:] + H[:1]))
    if A < 0:
        I = [(2 * b[0] - p[0], 2 * b[1] - p[1]) for b, p in zip(H, I)]
    terrain.drape(mb, I if A > 0 else I[::-1], 0.32, M.get("shrub_red"))
    plant_poly(I, gz, k["hedge_h"], pitch=0.17, mat="leaf_hedge")
    mb.build("west_road", c)
