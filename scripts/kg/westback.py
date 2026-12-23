"""バックスタンド(西)の裏: 帯、段の裏と斜めの梁、柱、外の通路、大階段、両端の階段、1 階、石の柱、旗竿、生け垣。

10 回目に写真 Kumagayarugby-06(南西から北を見る)のカメラ K06 を、縦の角 10 本・段の線 9 列・旗竿・屋根・縁・道の線で解き直して測った(手前 ±0.05〜0.15 m、X が正の側 ±0.5 m)。寸法は dimensions.json の west_back。
- 構造は 9.6 m の格子(柱の中心 X = 9.6 (i + 0.5)、帯の目地だけ 0.2 m 北)に乗る。柱は奥の面が垂直で、前の面は下へ行くほど奥へ傾く。
- 斜めの梁は 4.8 m おき。間の梁は段と平行(傾き 0.34)、柱の前の梁だけ 0.59 で柱の前の面へ下りる。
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
    old = set(bpy.data.objects)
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
    bpy.context.view_layer.update()
    layout.west_place([o for o in bpy.data.objects if o not in old])      # ここまでは X 0 に対称の座標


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
                xf = layout.xf0(name)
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


def _side(s):
    """南(s = -1)か北(1)の縁の線を |X| から引く関数の組 (at, yf)。"""
    a, y = at, yf
    return (lambda x: a(s * abs(x))), (lambda x: y(s * abs(x)))


def row_in(x):
    """南の端へ行くほど、柱と奥の列が縁から余計に離れる分(写真 06 の柱 W8 で 0.2 m、その南の柱で 0.52 m。縁の線は弧のまま)。北は縁の側が内へ入っているので 0。"""
    if x >= 0:
        return 0.0
    a, b = K()["row_in"]
    return b * (-x / a) ** 4 if -x < a else b + 0.02 * (-x - a)


def row(x):
    """柱と奥の列の位置を決める線(縁の外の線から row_in だけ内)。"""
    return at(x)[0] - row_in(x)


def yf(x):
    """柱の前の面の Y(足もと。3.4 m より上は front())。"""
    return row(x) - K()["col_set"]


def front(x, z):
    """柱の前の面の Y。足もとの目地(Z 3.4)から上は、1 m につき 8 cm ずつ手前へ傾く。"""
    k = K()
    return yf(x) + k["col_lean"] * max(0.0, z - k["col_joints"][0])


def zmain(x, y):
    """柱の前の梁の下の線の高さ。"""
    yr, zr = at(x)
    return zr - 2.62 - 0.59 * (yr - 0.55 - y)


MID = [(60.0, 5.95), (65.8, 7.62), (69.8, 8.77), (73.5, 10.25), (77.3, 11.7), (79.0, 12.42), (90.0, 16.14)]        # 間の梁の下の線 (Y, Z)


def rear(x):
    """奥の列(壁・柱・梁の前の面)の Y。真ん中はまっすぐ、|X| が 28 m より外は縁と平行な弧(写真 06: 窓の上 5.85・換気口 6.69・配管 6.28 m がどこでも同じ高さになる線)。"""
    k = K()
    return min(k["rear_mid"], row(x) - k["rear_back"])


def zrow(x):
    """奥の列の上の梁の下の線の高さ。"""
    T = K()["rear_beam"]
    x = abs(x)
    for (a, za), (b, zb) in zip(T, T[1:]):
        if x <= b:
            return za + (zb - za) * (x - a) / (b - a)
    return T[-1][1]


def zraker(x):
    """斜めの梁の下の線が、奥の列の面に当たる高さ。"""
    T = K()["raker_rear"]
    x = abs(x)
    for (a, za), (b, zb) in zip(T, T[1:]):
        if x <= b:
            return za + (zb - za) * (x - a) / (b - a)
    return T[-1][1]


def zmid(y):
    for (y0, z0), (y1, z1) in zip(MID, MID[1:]):
        if y <= y1:
            return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
    return MID[-1][1]


def zrear(y):
    """柱の後ろの梁の下の線の高さ。"""
    return 10.13 + 0.405 * (y - 74.1)


def zsoff(y):
    """段の裏(踏み板の下)の高さのおよその線。"""
    T = [t for t in layout.treads(layout.stand("west")) if t["seg"] >= 4]
    Y0 = layout.stand("west")["wall"]
    a, b = T[0], [t for t in T if t["seg"] == 4][-1]
    return a["z"] + (b["z"] - a["z"]) * (y - Y0 - a["d0"]) / (b["d0"] - a["d0"]) - 0.50      # 段の後ろの縁でも床から 14 cm 下(−0.2 では、柱の梁が段の床の上へ出ていた)


def stair_top(y0, y1, up=0.02):
    """Y の y0〜y1 での段の裏の線 [(y, z)](段ごとに折れる)。斜めの梁の上の端はこれにそわせて、段との間にすき間を作らない。"""
    st = layout.stand("west")
    T = [t for t in layout.treads(st) if t["seg"] >= 4]
    Y0 = st["wall"]
    out = []
    for t in T:
        a, b = max(y0, Y0 + t["d0"]), min(y1, Y0 + t["d1"])
        if b - a > 1e-6:
            z = t["z"] - 0.15 + up
            out += [(a, z), (b, z)]
    return out or [(y0, zsoff(y0)), (y1, zsoff(y1))]


# ---- 帯 ----------------------------------------------------------------

def _band(c):
    """帯: 厚さ 0.6 m の箱。上は青灰色の笠(2.4 m おきの継ぎ目)、面は 4.8 m おきの縦の目地。"""
    k = K()
    h, ht, hc, t = k["band_h"], k["cope_top"], k["cope_bot"], k["band_t"]
    skin, cop, j, lip = M.get("concrete_band"), M.get("coping_blue"), M.get("joint_band"), M.get("concrete_light")
    P = rim_pts()
    mb, sk = MB(), MB()
    N = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        N.append((-(b[1] - a[1]) / L, (b[0] - a[0]) / L))                    # 外向き
    Q = lambda i, o, dz: (P[i][0] + N[i][0] * o, P[i][1] + N[i][1] * o, P[i][2] + dz)
    for i in range(len(P) - 1):
        sk.face((Q(i + 1, 0.0, -h), Q(i, 0.0, -h), Q(i, 0.0, hc), Q(i + 1, 0.0, hc)), skin)
        mb.face((Q(i + 1, 0.035, hc), Q(i, 0.035, hc), Q(i, 0.035, ht), Q(i + 1, 0.035, ht)), cop)
        mb.face((Q(i + 1, 0.035, ht), Q(i, 0.035, ht), Q(i, -0.12, ht), Q(i + 1, -0.12, ht)), cop)
        mb.face((Q(i + 1, 0.035, hc), Q(i, 0.035, hc), Q(i, -0.02, hc), Q(i + 1, -0.02, hc))[::-1], cop)
        mb.face((Q(i, 0.0, -h), Q(i + 1, 0.0, -h), Q(i + 1, -t, -h), Q(i, -t, -h)), lip)
        mb.face((Q(i, -t, -h), Q(i + 1, -t, -h), Q(i + 1, -t, -0.9), Q(i, -t, -0.9)), lip)
    for i in (0, len(P) - 1):
        mb.face((Q(i, 0.0, -h), Q(i, -t, -h), Q(i, -t, -0.3), Q(i, 0.0, 0.0)), skin)

    def strip(x, w, z0, z1, e, mat):
        (ya, za), (yb, zb) = at(x - w), at(x + w)
        mb.face(((x + w, yb + e, zb + z0), (x - w, ya + e, za + z0), (x - w, ya + e, za + z1), (x + w, yb + e, zb + z1)), mat)
    dx = k["grid_dx"]
    for i in range(-18, 19):
        x = 4.8 * i + dx
        if abs(abs(x) - 28.8) > 0.6:
            strip(x, 0.008, -h, hc, 0.006, j)
    for x in (-28.55, 28.95):                                            # 伸縮の継ぎ目の白い板(上と下の端は笠と同じ青)
        strip(x, 0.13, -h + 0.06, hc, 0.02, M.get("white_paint"))
        strip(x, 0.10, -h - 0.05, -h + 0.06, 0.025, cop)
        strip(x, 0.02, -h + 0.06, hc, 0.024, M.get("aluminium"))
    for i in range(-38, 39):
        strip(2.4 * i + dx, 0.012, hc, ht - 0.01, 0.042, M.get("rim_joint"))
    mb.build("west_band_trim", c)
    merge_by_distance(sk.build("west_band", c, smooth=True))
    # 帯の文字「熊谷ラグビー場 / Kumagaya Rugby Stadium」(壁から浮かせた箱文字)
    S = k["sign"]
    x = S["x"]
    (ya, za), (yb, zb) = at(x - 3.0), at(x + 3.0)
    y, z = at(x)
    L = math.hypot(6.0, yb - ya)
    n = (-(yb - ya) / L, 6.0 / L, 0.0)
    up = (-(zb - za) / 6.0, 0.0, 1.0)                                    # 縁にそって南へ少し下がる
    t = M.get("sign_char")
    o = lambda dz: (x + n[0] * 0.12, y + n[1] * 0.12 - 0.02, z + dz)
    text_obj("sign_back_jp", "熊谷ラグビー場", S["h_jp"], t, c, o(S["z_jp"]), n, jp=True, extrude=0.06, max_width=S["w_jp"], up=up)
    text_obj("sign_back_en", "Kumagaya Rugby Stadium", S["h_en"], t, c, o(S["z_en"]), n, extrude=0.05, max_width=S["w_en"], up=up)


# ---- 段の裏 ------------------------------------------------------------

def _soffit(c):
    """段の裏(写真 06): 踏み板の下の面と、段ごとに下がる小梁が交互に並ぶ。最上段の後ろは帯の内側まで斜めの板。"""
    conc = M.get("concrete")
    for name in [n for n in layout.names() if layout.base_name(n) == "west"]:
        st = layout.stand(name)
        T = [t for t in layout.treads(st) if t["seg"] >= 4]
        mb = MB(layout.xf0(name))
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
                mb.face(((u0, e0, last - 0.25), (u0, o0 - 0.6, z0 - 0.9), (u1, o1 - 0.6, z1 - 0.9), (u1, e1, last - 0.25)), conc)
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


def cols(s=-1):
    """柱の中心の |X|。"""
    k = K()
    return [k["bay"] * (i + 0.5) for i in range(k["col_n"])]


def _frames(c):
    k = K()
    conc, j = M.get("concrete_light"), M.get("joint_dark")
    mb = MB()
    w, dx = k["col_w"] / 2, 0.0
    yw = k["wall_y"]
    nb = k["col_n"]
    X = [k["bay"] * (i + 0.5) + dx for i in range(-nb, nb)]
    mids = [k["bay"] * i + dx for i in range(-nb, nb + 1)]
    yi, tb = k["rear_y"], k["band_t"]
    for x in X:
        yr, zr = at(x)
        yb = row(x) - k["col_back"]
        zg = terrain.gz(x, yf(x)) - 0.4
        z1 = k["col_joints"][0]
        ztop = zsoff(yb + 2.4) - 0.06                                    # 前の面は段の裏まで続く
        P = [(yb, zg), (yf(x), zg), (yf(x), z1), (front(x, ztop), ztop), (yb, zsoff(yb) - 0.06)]
        _plate(mb, x, w, P, conc)
        for z in k["col_joints"]:
            y1 = front(x, z)
            mb.box(x - w - 0.004, x + w + 0.004, yb - 0.004, y1 + 0.004, z - 0.008, z + 0.008, j, bottom=False)
        # 柱の前の梁(急な傾き)と、後ろの梁
        yc = front(x, 11.5)
        ys = [yc - 0.6, yc, yr - tb]
        _plate(mb, x, 0.42, [(y, zmain(x, y)) for y in ys] + [(yr - tb, zr - 0.6)] + stair_top(yc - 0.6, yr - 1.35)[::-1], conc)
        yw = rear(x)
        zw = zraker(x)
        L = [(yi, zw - 0.29 * (yw - yi)), (yw, zw), (yb + 0.1, zrear(yb + 0.1))]
        _plate(mb, x, 0.42, L + stair_top(L[0][0], L[-1][0])[::-1], conc)
        # 奥の列の柱(出入口の番号のある柱)。前の面は壁と同じ面
        mb.prism([(x - w, yw - 1.05), (x + w, yw - 1.05), (x + w, rear(x + w)), (x - w, rear(x - w))], k["floor"] - 0.3, zsoff(yw - 1.05) - 0.05, conc)
    for x in mids:
        yr, zr = at(x)
        yw = rear(x)
        zw = zraker(x)
        L = [(yi, zw - 0.29 * (yw - yi)), (yw, zw)] + [(y, zmid(y)) for y in (73.5, 77.3, 79.0) if y < yr - tb - 0.3] + [(yr - tb, max(zmid(yr - tb), zr - k["band_h"] - 0.02))]
        _plate(mb, x, 0.3, L + [(yr - tb, zr - 0.6)] + stair_top(L[0][0], yr - 1.35)[::-1], conc)
    # 柱の間の長い梁(柱の奥の半分)。外の側(|X| の大きい側)の柱の脇で下へ太くなる
    fr, bk = k["beam_front"], k["beam_back"]
    H = {round(float(a), 1): v for a, v in k["haunch"].items()}
    xe = X[-1] + 4.8
    XX = [-xe] + X + [xe]
    for xa, xb in zip(XX, XX[1:]):
        a, b = xa + (w if xa in X else 0.0), xb - (w if xb in X else 0.0)
        F = lambda x, o: row(x) - o
        zb = lambda x: zmid(F(x, fr)) - 0.03
        drop, run = H.get(round(abs(xb), 1), k["haunch_default"]) if xb < 0 else ((0, 0) if xa < 0 else H.get(round(abs(xa), 1), k["haunch_default"]))
        m = (a + b) / 2
        if xb < 0:
            Q = [(a, zb(a)), (min(m, b - run), zb(min(m, b - run)))] + ([(m, zb(m))] if b - run > m + 0.2 else []) + [(b - run, zb(b - run)), (b, zb(b) - drop)]
        elif xa > 0:
            Q = [(a, zb(a) - drop), (a + run, zb(a + run))] + [(b, zb(b))]
        else:
            Q = [(a, zb(a)), (m, zb(m)), (b, zb(b))]
        Q = [q for n_, q in enumerate(Q) if n_ == 0 or q[0] - Q[n_ - 1][0] > 0.01]
        for (x0, z0), (x1, z1) in zip(Q, Q[1:]):
            for o in (fr, bk):
                y0, y1 = F(x0, o), F(x1, o)
                mb.face(((x0, y0, z0), (x1, y1, z1), (x1, y1, zsoff(y1)), (x0, y0, zsoff(y0)))[::(-1 if o == fr else 1)], conc)
            mb.face(((x0, F(x0, fr), z0), (x0, F(x0, bk), z0), (x1, F(x1, bk), z1), (x1, F(x1, fr), z1)), conc)
    # 奥の列の上の梁(前の面は壁と同じ面)と、大階段の奥の区間だけにある 2 本ずつの灯り
    xs = sorted({t * q for (t, _) in k["rear_beam"] for q in (-1, 1)} | {float(q) for q in range(-66, 67, 6)} | {-xe, xe})
    for a, b in zip(xs, xs[1:]):
        if b - a < 0.02:
            continue
        ya, yb = rear(a), rear(b)
        za, zb_ = zrow(a), zrow(b)
        for o, f in ((0.0, 1), (-0.6, -1)):
            mb.face(((b, yb + o, zb_), (a, ya + o, za), (a, ya + o, zsoff(ya + o)), (b, yb + o, zsoff(yb + o)))[::f], conc)
        mb.face(((a, ya, za), (b, yb, zb_), (b, yb - 0.6, zb_), (a, ya - 0.6, za)), conc)
    lamp, tube = M.get("lamp_grey"), M.get("tube_lamp")
    for i in (-2, 1):
        xm = k["bay"] * (i + 1)
        for e in (-1.98, 1.98):
            y = rear(xm + e)
            mb.box(xm + e - 1.75, xm + e + 1.75, y - 0.16, y + 0.02, zrow(xm) - 0.10, zrow(xm), lamp)
            mb.box(xm + e - 1.7, xm + e + 1.7, y - 0.03, y + 0.05, zrow(xm) - 0.13, zrow(xm) - 0.08, tube)
    # 帯の継ぎ目から奥へ下る 2 本の管と、その先の樋(下が開いた浅い溝。写真 06 の柱の間に見える)
    pipe = M.get("lamp_grey")
    for x in (-28.42, 28.98):
        yr, zr = at(x)
        for o in (-0.09, 0.09):
            L = [(yr - tb - 0.05, zmid(yr - tb - 0.05) - 0.08), (77.3, zmid(77.3) - 0.08), (73.5, zmid(73.5) - 0.08), (71.2, zmid(71.2) - 0.08)]
            for (ya, za), (yb, zb_) in zip(L, L[1:]):
                mb.cyl((x + o, ya, za), (x + o, yb, zb_), 0.055, pipe, n=8)
        yw = rear(x)
        L = [(71.3, zmid(71.3)), (yw, zraker(x)), (yi, zraker(x) - 0.29 * (yw - yi))]
        for (ya, za), (yb, zb_) in zip(L, L[1:]):
            for (o0, o1, d0, d1, m) in ((-0.2, 0.2, 0.0, 0.05, pipe), (-0.2, -0.17, 0.05, 0.24, pipe), (0.17, 0.2, 0.05, 0.24, pipe)):
                P = [(x + o0, ya, za - d1), (x + o1, ya, za - d1), (x + o1, yb, zb_ - d1), (x + o0, yb, zb_ - d1)]
                Q = [(x + o0, ya, za - d0), (x + o1, ya, za - d0), (x + o1, yb, zb_ - d0), (x + o0, yb, zb_ - d0)]
                mb.face(P, m)
                for u in range(4):
                    v = (u + 1) % 4
                    mb.face((P[u], Q[u], Q[v], P[v]), m)
    mb.build("west_frames", c)
    # 出入口の札(柱の南の面。写真は W8。ほかは同じ形とした)
    t = M.get("text_dark")
    for (x, no) in k["labels"]:
        x = float(x)
        s = -1 if x < 0 else 1
        y = yf(x) - 1.0
        xo = x + s * (w + 0.008)
        n = (float(s), 0.0, 0.0)
        text_obj("gate_t_" + no, "GATE", 0.13, t, c, (xo, y, 7.24), n, extrude=0.004)
        text_obj("gate_" + no, no, 0.57, t, c, (xo, y, 6.65), n, extrude=0.006, max_width=0.85)
        ab = MB()
        for (p, q) in (((-0.42, 0.0), (0.42, 0.0)), ((0.42, 0.0), (0.27, 0.13)), ((0.42, 0.0), (0.27, -0.13))):
            ab.bar((xo, y - p[0], 6.17 + p[1]), (xo, y - q[0], 6.17 + q[1]), 0.03, 0.03, t)
        ab.build("gate_a_" + no, c)
    # 奥の列の柱の南の面の大きな番号(写真 06 の奥の「W6」)
    for no, i in (("W9", -7), ("W8", -5), ("W7", -3), ("W6", -1), ("W5", 0), ("W4", 2), ("W3", 4), ("W2", 6)):
        x = k["bay"] * (i + 0.5) + dx
        text_obj("gate_in_" + no, no, 0.36, t, c, (x + (-w - 0.008 if i < 0 else w + 0.008), rear(x) - 0.5, 5.75), (-1.0 if i < 0 else 1.0, 0.0, 0.0), extrude=0.005, max_width=0.9)


# ---- 奥の壁 ------------------------------------------------------------

def _inner(c):
    """奥: 出入口のある区間は奥まで開いて暗い。間の区間は部屋の壁(縁と平行な弧。青緑の小窓、丸い換気口、配管。寸法は写真 06 の柱 X −33.6〜−52.8 の間)。"""
    k = K()
    wall, j, stp = M.get("concrete_band"), M.get("joint_dark"), M.get("concrete_floor")
    teal, vent, fr, dark = M.get("glass_teal"), M.get("lamp_grey"), M.get("aluminium"), M.get("wall_dark")
    yi, yp, zf, w = k["rear_y"], k["wall_y"], k["floor"], k["col_w"] / 2
    for s in (-1, 1):
        mb = _mb(s)
        R = lambda x: rear(s * -x)                                        # X が負の側で書く
        zb = lambda x: zrow(x)
        xe = k["bay"] * k["col_n"] + 2.0
        mb.face(((0.0, yi, zf - 0.4), (-xe, yi, zf - 0.4), (-xe, yi, zsoff(yi)), (0.0, yi, zsoff(yi))), M.get("concrete"))
        mb.rect(-xe, 0.0, yi, yp, zf, stp)
        for g in k["gates"]:                                              # 席へ上る出入口の口
            mb.box(-g - k["mouth_w"] / 2, -g + k["mouth_w"] / 2, yi, yi + 0.02, zf, 5.6, M.get("black"), bottom=False)
        cols_ = [-k["bay"] * (i + 0.5) for i in range(k["col_n"])]
        B = k["rooms"]
        for (a, b, yb) in B:                                              # 部屋の壁 [南の端, 北の端, 脇の壁の奥の Y]
            n = max(2, int((b - a) / 1.2))
            X = [a + (b - a) * i / n for i in range(n + 1)]
            for p, q in zip(X, X[1:]):
                mb.face(((q, R(q), zf - 0.4), (p, R(p), zf - 0.4), (p, R(p), zb(p) + 0.02), (q, R(q), zb(q) + 0.02)), wall)
                for z in (6.51, 5.89):
                    mb.face(((q, R(q) + 0.005, z - 0.007), (p, R(p) + 0.005, z - 0.007), (p, R(p) + 0.005, z + 0.007), (q, R(q) + 0.005, z + 0.007)), j)
                if not any(abs((p + q) / 2 - x) < w for x in cols_):      # 梁との境の目地
                    mb.face(((q, R(q) + 0.005, zb(q) - 0.01), (p, R(p) + 0.005, zb(p) - 0.01), (p, R(p) + 0.005, zb(p) + 0.01), (q, R(q) + 0.005, zb(q) + 0.01)), j)
            for (x, f) in ((a, 1), (b, -1)):                              # 脇の壁
                mb.face(((x, yb, zf), (x, R(x), zf), (x, R(x), zsoff(R(x))), (x, yb, zsoff(yb)))[::f], wall)
                for z in (6.51, 5.89):
                    o = -0.005 * f
                    mb.face(((x + o, yb, z - 0.007), (x + o, R(x), z - 0.007), (x + o, R(x), z + 0.007), (x + o, yb, z + 0.007))[::f], j)
            for x in cols_:
                for e in (-w, w):
                    if a + 0.05 < x + e < b - 0.05:
                        y = R(x + e)
                        mb.box(x + e - 0.007, x + e + 0.007, y - 0.01, y + 0.005, zf, zb(x + e), j, bottom=False)
        for x in k["windows"]:                                            # 青緑の小窓(枠は壁の中)
            p, q = (x - 0.285, R(x - 0.285)), (x + 0.285, R(x + 0.285))
            _seg(mb, p, q, -0.05, 0.004, 5.22, 5.85, teal)
            _seg(mb, p, q, 0.004, 0.012, 5.81, 5.85, dark)
            for (u, v) in ((-0.285, -0.25), (0.25, 0.285)):
                _seg(mb, (x + u, R(x + u)), (x + v, R(x + v)), -0.05, 0.014, 5.22, 5.85, fr)
        for x in k["vents"]:
            y = R(x)
            mb.cyl((x, y - 0.02, 6.69), (x, y + 0.09, 6.69), 0.135, vent, n=16, caps=True)
        P = [(x, R(x) + 0.05, 6.28) for x in (-39.0, -40.4, -41.8, -43.0)]                       # 細い配管と、箱・灯り
        for p, q in zip(P, P[1:]):
            mb.cyl(p, q, 0.02, vent, n=6)
        _seg(mb, (-39.25, R(-39.25)), (-38.95, R(-38.95)), 0.0, 0.16, 6.42, 6.85, vent)
        _seg(mb, (-39.2, R(-39.2)), (-39.05, R(-39.05)), 0.0, 0.12, 6.1, 6.4, vent)
        x = -42.64
        mb.cyl((x, R(x) + 0.09, 5.92), (x, R(x) + 0.09, 6.27), 0.12, M.get("white_paint"), n=12, caps=True, r1=0.09)
        mb.build("west_inner_wall_" + ("s" if s < 0 else "n"), c)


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


def bays(s=-1):
    """外の通路の区間 [(内の X, 外の X)](X が負の側で書く)。手すり壁の端は柱の中心から 0.45 m。最後は端の階段まで。"""
    k = K()
    g = k["bay_gap"]
    X = [x for x in cols(s) if x > 31.0]
    out = [(-k["bay_x0"], -X[0] + g)]
    for a, b in zip(X, X[1:]):
        out.append((-a - g, -b + g))
    out.append((-X[-1] - g, -k["end_x"]))
    return out


def _passage(c, s):
    k = K()
    conc, band, j, alu, fl = M.get("concrete_light"), M.get("concrete_band"), M.get("joint_dark"), M.get("rail_grey"), M.get("concrete_floor")
    mb = _mb(s)
    at, yf = _side(s)
    zf, yw = k["floor"], k["wall_y"]
    zp, zb, zj = k["parapet_z"], k["parapet_b"], k["parapet_j"]
    ds = k["col_set"] - k["parapet_set"]                                  # 手すり壁は柱の足もとの面より 0.43 m 手前
    X = [x for x in cols(s) if x > 31.0]
    w = k["col_w"] / 2
    B = bays(s)
    for (xa, xb) in B:
        p, q = (xb, yf(xb) + ds), (xa, yf(xa) + ds)
        for z, f in ((zf, 1), (zb + 0.02, -1)):                           # 床と裏
            mb.face([(p[0], yw, z), (q[0], yw, z), (q[0], q[1] - 0.05, z), (p[0], p[1] - 0.05, z)][::f], fl if f > 0 else conc)
        _seg(mb, p, q, -0.3, 0.0, zb, zp, band)
        _seg(mb, p, q, -0.02, 0.006, zj - 0.008, zj + 0.008, j)
        a, b = p, q
        L = math.dist(a, b)
        t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
        e = 0.06
        _rail(mb, [(a[0] + t[0] * e, a[1] + t[1] * e - 0.15, zp), (b[0] - t[0] * e, b[1] - t[1] * e - 0.15, zp)], k["rail_z"] - zp, alu, post=0.93)
    # 1 階の上の梁(柱の間。前の面は柱の前より 0.7 m 奥)と、柱の後ろの床
    E = [-k["bay_x0"]] + [-x for x in X] + [-k["end_x"]]
    for xa, xb in zip(E, E[1:]):
        a, b = xa - (w if -xa in X else 0.0), xb + (w if -xb in X else 0.0)
        _seg(mb, (b, yf(b) - 0.72), (a, yf(a) - 0.72), -0.5, 0.0, k["fascia_z"], zb + 0.02, conc)
    for x in X:
        y1 = row(s * abs(x)) - k["col_back"]
        for z, f in ((zf, 1), (zb + 0.02, -1)):
            mb.face([(-x - w, yw, z), (-x + w, yw, z), (-x + w, y1, z), (-x - w, y1, z)][::f], fl if f > 0 else conc)
        for sx in (-1, 1):                                                # 柱の脇の、床のすき間
            a, b = sorted((-x + sx * k["bay_gap"], -x + sx * w))
            mb.face([(a, yw, zf), (b, yw, zf), (b, yf(x) - 0.02, zf), (a, yf(x) - 0.02, zf)], fl)
    # 柱の前の面を下りる管と箱(写真 06 の柱 X −33.6 と −52.8。箱から横へ出て、手すり壁の床の裏へ立ち上がる)
    pipe, gb = M.get("lamp_grey"), M.get("wall_grey")
    for (px, bx0, bx1, ex) in ((-33.45, -33.5, -33.18, -32.78), (-52.79, -52.94, -52.54, -53.55)):
        py = yf(px) + 0.07
        zg = terrain.gz(s * -px, py) if s > 0 else terrain.gz(px, py)
        mb.cyl((px, py, zg), (px, py, 2.5), 0.045, pipe, n=10)
        for z in (-0.9, 0.3, 1.4, 2.26):
            mb.box(px - 0.075, px + 0.075, py - 0.07, py + 0.052, z - 0.015, z + 0.015, pipe)
        mb.box(bx0, bx1, py - 0.07, py + 0.13, 2.45, 3.08, gb)
        q = bx1 if ex > bx1 else bx0
        mb.cyl((q, py, 2.88), (ex, py, 2.88), 0.055, pipe, n=10)
        mb.cyl((ex, py, 2.83), (ex, py, 3.26), 0.055, pipe, n=10)
        mb.cyl((ex - 0.05, py, 2.88), (ex + 0.05, py, 2.88), 0.066, pipe, n=10, caps=True)
    px = -33.33                                                        # 丸い監視カメラ
    py = yf(px) + 0.2
    mb.box(px - 0.05, px + 0.05, py - 0.2, py, 3.66, 3.76, M.get("white_paint"))
    mb.cyl((px, py, 3.55), (px, py, 3.74), 0.17, M.get("white_paint"), n=20, caps=True, r1=0.13)
    for m in range(5):
        a0, a1 = math.pi / 2 * m / 5, math.pi / 2 * (m + 1) / 5
        mb.cyl((px, py, 3.55 - 0.19 * math.sin(a1)), (px, py, 3.55 - 0.19 * math.sin(a0)), max(0.004, 0.16 * math.cos(a1)), M.get("steel_shiny"), n=20, r1=0.16 * math.cos(a0))
    # 階段の横の区間: 梁の後ろを横へ走る管と、茶色の格子の箱
    y = yf(-31.5) - 1.3
    mb.cyl((-33.2, y, 2.0), (-29.1, y, 2.0), 0.06, pipe, n=10, caps=True)
    mb.cyl((-33.45, yf(-33.45) + 0.07, 2.0), (-33.2, y, 2.0), 0.05, pipe, n=8)
    mb.box(-31.9, -29.3, y - 0.45, y - 0.05, 2.08, 2.42, M.get("lamp_brown"))
    mb.build("west_passage_" + ("s" if s < 0 else "n"), c)


# ---- 1 階 --------------------------------------------------------------

def _ground_floor(c, s):
    """1 階(写真 06): 奥まった暗い通り抜け、ガラスの店(飾りの銀の球)、窓のある奥の部屋。北は鏡映(推定)。"""
    k = K()
    conc, wall, j = M.get("concrete_light"), M.get("ground_wall"), M.get("joint_dark")
    dark, blk, gl, alu = M.get("wall_dark"), M.get("recess_dark"), M.get("glass_dark"), M.get("aluminium")
    mb = _mb(s)
    at, yf = _side(s)
    R = lambda x: rear(s * abs(x))
    zc = k["floor"] - 0.5
    B = bays(s)
    seg = lambda xa, xb, z0, z1, e, m, e0=-0.02: _seg(mb, (xa, R(xa)), (xb, R(xb)), e0, e, z0, z1, m)      # 奥の壁の面に貼る板
    zg = lambda x, y: terrain.gz(s * -x, y) if s > 0 else terrain.gz(x, y)
    x0, x1 = B[0][0], B[-1][1]
    xo = -29.5                                                          # 通り抜けの奥の壁はここから南(写真 06 ではその北は奥まで暗い)
    X = [xo + (x1 - xo) * i / 24 for i in range(25)]
    for a, b in zip(X, X[1:]):
        mb.face(((a, R(a), -1.9), (b, R(b), -1.9), (b, R(b), zc), (a, R(a), zc)), wall)
        mb.face([(p, y, zg(p, y) + 0.03) for (p, y) in ((a, R(a)), (b, R(b)), (b, yf(b)), (a, yf(a)))][::-1], M.get("stair_stone"))      # 通り抜けの石の床(柱の前の線まで)
    mb.face(((xo, 58.0, -1.9), (xo, R(xo), -1.9), (xo, R(xo), zc), (xo, 58.0, zc)), blk)
    mb.face(((-20.0, 58.0, -1.9), (xo, 58.0, -1.9), (xo, 58.0, zc), (-20.0, 58.0, zc)), blk)
    # 部屋の仕切り(柱の線)
    XC = [x for x in cols(s) if x > 31.0]
    for x in XC[1:3]:                                                   # 店の横の壁(奥行 1.5 m)
        mb.box(-x - 0.15, -x + 0.15, row(s * abs(x)) - k["col_back"] - 0.3, row(s * abs(x)) - k["col_back"] + 0.05, -1.9, zc, conc)
    # 通り抜け(X −33.6〜−43.2)の奥: 横長の暗い窓、濃い灰色の板、扉
    fr = M.get("aluminium")
    ds = M.get("dark_steel")
    seg(-38.4, -34.05, 0.655, 1.175, 0.03, gl)
    for (xa, xb_, za, zb) in ((-38.44, -34.0, 0.61, 0.655), (-38.44, -34.0, 1.175, 1.2), (-35.12, -35.08, 0.655, 1.175), (-36.8, -36.76, 0.655, 1.175), (-34.05, -34.0, 0.61, 1.2)):
        seg(xa, xb_, za, zb, 0.05, fr)
    seg(-37.6, -34.4, -0.475, 0.425, 0.04, M.get("panel_dark"))
    seg(-33.4, -33.2, 0.2, 0.45, 0.04, dark)
    seg(-33.0, -29.9, -1.19, 0.55, 0.05, M.get("gate_white"))              # 白い扉 3 枚(濃い柱で分かれる)
    for x in (-30.16, -31.58, -33.0):
        seg(x - 0.045, x + 0.045, -1.25, 0.56, 0.09, ds)
    seg(-33.0, -29.9, -1.0, -0.96, 0.07, j)
    for x in (-33.9, -36.6, -39.0, -41.3):
        seg(x - 0.01, x + 0.01, -1.2, zc, 0.005, j)
    # 店(柱 X −43.2 と −52.8 の間)。正面は柱の列と平行。s は北の柱の面からの長さ、o は正面の板の面から外への出(写真 06 の板の四隅から。±0.03 m)
    xa, xb = -XC[1] - k["col_w"] / 2, -XC[2] + k["col_w"] / 2
    p, q = (xa, yf(xa) - 0.90), (xb, yf(xb) - 0.90)
    L = math.dist(p, q)
    t = ((q[0] - p[0]) / L, (q[1] - p[1]) / L)
    n = (t[1], -t[0])
    F = lambda a, o, z: (p[0] + t[0] * a + n[0] * o, p[1] + t[1] * a + n[1] * o, z)

    def blk_(a0, a1, o0, o1, z0, z1, m):
        R = ((a0, o0), (a0, o1), (a1, o1), (a1, o0))
        for u, v in zip(R, R[1:] + R[:1]):
            mb.face((F(*u, z0), F(*v, z0), F(*v, z1), F(*u, z1))[::-1], m)
        mb.face([F(*u, z1) for u in R[::-1]], m)
        mb.face([F(*u, z0) for u in R], m)
    zt = k["fascia_z"] + 0.03
    zb0, zb1 = -1.55, -0.54                                              # 前へふくらむ白い低い壁(上は少し引っ込む)
    base = [(0.0, -0.3), (0.0, 0.24), (L, 0.24), (L, -0.3)]
    top = [(0.0, -0.3), (0.0, 0.06), (L, 0.06), (L, -0.3)]
    for i in range(4):
        a, b = i, (i + 1) % 4
        mb.face((F(*base[b], zb0), F(*base[a], zb0), F(*top[a], zb1), F(*top[b], zb1)), M.get("shop_wall"))
    mb.face([F(*u, zb1) for u in top[::-1]], M.get("shop_wall"))
    fo = lambda z: 0.06 + (0.24 - 0.06) * (zb1 - z) / (zb1 - zb0) + 0.004       # 傾いた面の上の出
    A = [(0.7 + 7.4 * i / 24, -0.68 - 0.043 * (0.7 + 7.4 * i / 24 - 4.4) ** 2) for i in range(25)]
    for (a0, z0), (a1, z1) in zip(A, A[1:]):                            # 弧の目地
        mb.face((F(a1, fo(z1), z1 - 0.007), F(a0, fo(z0), z0 - 0.007), F(a0, fo(z0), z0 + 0.007), F(a1, fo(z1), z1 + 0.007)), j)
    half = [(4.28 + 0.61 * math.cos(math.pi + math.pi * i / 18), -0.72 + 0.28 * math.sin(math.pi + math.pi * i / 18)) for i in range(19)]
    mb.face([F(a, fo(z) + 0.006, z) for a, z in half], M.get("steel_dark_plate"))
    blk_(3.8, 4.7, fo(-0.76) + 0.004, fo(-0.76) + 0.008, -0.775, -0.745, M.get("panel_text"))
    blk_(0.0, L, -1.55, -1.5, zb1 - 0.3, zt, blk)                                 # 店の中(暗い)
    blk_(0.0, L, -1.5, -0.3, zb1 - 0.32, zb1 - 0.3, dark)
    ds, pb, bg, fp = M.get("dark_steel"), M.get("post_brown"), M.get("beige_post"), M.get("frosted_panel")
    rows = ((-0.34, 0.25), (0.34, 0.95), (1.03, 1.63))
    for i in range(8):
        a = 0.275 + 1.035 * i
        for zz in ((zb1, -0.34), (1.63, zt)):                                      # 板の左の細い柱(板の上と下)
            blk_(a, a + 0.08, -0.12, -0.04, *zz, pb)
        for (z0, z1) in rows:
            blk_(a, a + 0.085, -0.12, 0.0, z0, z1, bg)
        if i != 4:
            for r, (z0, z1) in enumerate(rows):
                if i == 3 and r:
                    continue
                blk_(a + 0.088, a + 0.825, -0.06, -0.02, z0, z1, fp)
        else:
            blk_(a + 0.088, a + 0.825, -0.06, -0.02, *rows[0], fp)
            blk_(a - 1.035 + 0.088, a + 0.825, -0.05, -0.01, rows[1][0], rows[2][1], fp)            # 球の後ろの大きな板(2 列 × 2 段)
        for r, (z0, z1) in enumerate(rows):                                      # 板の上の 1 行(読めない大きさ)
            if i in (3, 4) and r:
                continue
            for (u0, u1) in ((0.12, 0.29), (0.33, 0.36), (0.375, 0.55)):
                blk_(a + 0.088 + u0, a + 0.088 + u1, -0.03, -0.018, z1 - 0.115, z1 - 0.075, M.get("panel_text"))
        blk_(a + 0.835, a + 0.925, -0.2, -0.1, 0.0, zt, ds)                               # 板の右の濃い柱。足もとだけ日が当たって明るい
        blk_(a + 0.835, a + 0.925, -0.2, -0.1, zb1, 0.0, pb)
        blk_(a + 0.12, a + 0.32, -0.02, 0.12, 2.14, 2.27, alu)                      # 上の箱の灯りと丸い灯り
        mb.cyl(F(a + 0.22, 0.12, 2.205), F(a + 0.22, 0.15, 2.205), 0.05, M.get("lamp_grey"), n=12, caps=True)
        mb.cyl(F(a - 0.02, -0.02, 2.2), F(a - 0.02, 0.1, 2.2), 0.05, M.get("lamp_grey"), n=12, caps=True)
    for z in (0.295, 0.99):
        blk_(0.275, 8.4, -0.12, -0.07, z - 0.045, z + 0.045, ds)
    mb.cyl(F(0.0, 0.03, 2.285), F(L, 0.03, 2.285), 0.016, alu, n=8)
    for (a0, a1, o, z1) in ((1.35, 1.9, -0.5, -0.36), (2.45, 3.3, -0.45, -0.34), (3.45, 4.1, -0.5, -0.38), (4.6, 5.3, -0.45, -0.36), (5.65, 6.5, -0.5, -0.35), (6.72, 7.0, -0.4, -0.37)):
        blk_(a0, a1, o - 0.3, o, zb1 - 0.3, z1, M.get("white_paint"))                    # 店の中の白い箱
    # 飾りの球: まっすぐな角棒 20 本を、横長の球(幅 1.6 m、高さ 1.1 m)に接するように組む。真ん中は穴
    ce, sil = Vector(F(4.45, 0.30, 0.99)), M.get("steel_shiny")
    ex = (Vector((t[0], t[1], 0.0)), Vector((n[0], n[1], 0.0)), Vector((0.0, 0.0, 1.0)))
    G = lambda a, o, z: ce + ex[0] * a + ex[1] * o + ex[2] * z
    rng = random.Random(8)
    for i in range(20):
        a0 = 2 * math.pi * i / 20 + rng.uniform(-0.07, 0.07)
        a1 = a0 + (2.45 if i % 2 else 2.15) + rng.uniform(-0.12, 0.12)
        o0, o1 = (-0.16, 0.12) if i % 2 else (0.14, -0.10)
        u, v = G(0.78 * math.cos(a0), o0, 0.53 * math.sin(a0)), G(0.78 * math.cos(a1), o1, 0.53 * math.sin(a1))
        m_ = (u + v) / 2 + ex[1] * 0.10
        for (c0, c1) in ((u, m_), (m_, v)):
            mb.bar(tuple(c0), tuple(c1), 0.075, 0.05, sil)
    hole = [G(0.36 * math.cos(2 * math.pi * i / 24), -0.26, 0.24 * math.sin(2 * math.pi * i / 24)) for i in range(24)]
    mb.face([tuple(h) for h in hole[::-1]], M.get("black"))
    # 南の部屋(X −50.5〜−62): 高い横長の窓と、腰の高さまでの硝子
    seg(-61.8, -50.2, 0.64, 1.16, 0.03, gl)
    seg(-61.8, -50.2, 0.59, 0.64, 0.06, fr)
    seg(-61.8, -50.4, -0.49, 0.45, 0.03, M.get("glass_dark"))
    x = -50.4
    while x > -61.8:
        seg(x - 0.05, x + 0.05, -0.49, 0.45, 0.05, wall)
        seg(x - 0.55 - 0.02, x - 0.55 + 0.02, 0.64, 1.16, 0.05, fr)
        x -= 1.15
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
    n, rise, run = k["steps"], k["rise"], k["run"]
    land = lambda x: k["land"] + k["land_mid"] * (1 - (x / 30.5) ** 2)                # 踊り場は真ん中ほど広い
    x1 = k["stair_x"]
    dl, dr = k["divider"]
    zl = k["platform"] - n * rise
    z0 = zl - n * rise
    y2 = lambda x: foot(x) - (n - 1) * run - land(x)                   # 2 つ目の段の最初の線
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
        _flight(mb, lambda o: XX(o + (n - 1) * run + k["land"]), y2, zl, n, rise, run, stone, nose)
    # 台(柱のまわり)と、その奥の短い段、通路の高さの床
    zp, zf, yw = k["platform"], k["floor"], k["wall_y"]
    X = [-29.4 + 2 * 29.4 * i / 28 for i in range(29)]
    yi = lambda x: yf(x) - k["inner_set"]
    ir = k["inner_run"]
    xs0, xs1, xn0, xn1 = -28.4, -14.95, 14.95, 28.4                      # 奥の短い段の範囲(南、北)
    ni = k["inner_steps"]
    ri = (zf - zp) / ni
    for a, b in zip(X, X[1:]):
        m = (a + b) / 2
        inn = xs1 < m < xn0
        yq = lambda x: yi(x) if not inn else 72.5
        mb.face(((a, ye(a), zp), (a, yq(a), zp), (b, yq(b), zp), (b, ye(b), zp))[::-1], stone)
        yt2 = lambda x: yi(x) - (ni - 1) * ir if not inn else 72.5
        mb.face(((a, yt2(a), zf), (a, yw, zf), (b, yw, zf), (b, yt2(b), zf))[::-1], M.get("concrete_floor"))
    for (xa, xb) in ((xs0, xs1), (xn0, xn1)):
        XX = [xa + (xb - xa) * i / 8 for i in range(9)]
        _flight(mb, XX, yi, zp, ni, ri, ir, stone, nose)
        inner = xb if xa < 0 else xa                                      # 真ん中に近い端
        sg = -1.0 if xa < 0 else 1.0
        # 真ん中に近い端の低い壁(柱の後ろ。前へ行くほど外へ開く)
        y9 = yi(inner) - (ni - 1) * ir
        R = [(inner, y9 + 1.45), (inner + sg * 1.45, y9 + 1.45), (inner + sg * 0.25, y9 - 0.05), (inner, y9 - 0.05)]
        mb.prism(R if sg > 0 else R[::-1], zp - 0.1, zf + 0.012, band)
        for d in (4.75, 8.15, 11.3):                                      # 手すり
            x = inner + sg * d
            _hand(mb, (x, yi(x) + 0.05, zp), (x, yi(x) - (ni - 1) * ir - 0.05, zf), alu)
        # 上の柵(白い鋼。上と下に太い棒、縦の棒は太いのと細いのが交互)
        g = M.get("grey_steel")
        f0, f1 = inner + sg * 0.3, inner + sg * 3.7
        y0 = y9 - 0.28
        for (q0, q1) in (((f0, y0), (f1, y0)), ((f1, y0), (f1, y0 - 1.6)), ((f1 + sg * 0.2, y0), (inner + sg * 12.6, yi(inner + sg * 12.6) - (ni - 1) * ir - 0.28))):
            for z, h_ in ((zf + 0.1, 0.07), (zf + 1.06, 0.08)):
                mb.bar((*q0, z), (*q1, z), 0.05, h_, g)
            L = math.dist(q0, q1)
            m_ = max(1, int(round(L / 0.46)))
            for i in range(m_ + 1):
                e = i / m_
                x, y = q0[0] + (q1[0] - q0[0]) * e, q0[1] + (q1[1] - q0[1]) * e
                r = 0.085 if i % 2 == 0 else 0.04
                mb.bar((x, y, zf), (x, y, zf + 1.06), r, 0.045, g)
    bx0, bx1 = k["boxes"][0]["x0"], k["boxes"][1]["x1"]
    for (a, b) in ((xs1, bx0), (bx1, xn0)):                               # 箱と柱の間は奥まで開いている(写真 06)。台の高さの差の壁だけ
        mb.face(((b, 72.5, zp), (a, 72.5, zp), (a, 72.5, zf), (b, 72.5, zf)), conc)
    c0, c1 = k["boxes"][0]["x1"], k["boxes"][1]["x0"]
    for (a, b) in ((bx0, c0), (c1, bx1)):                                 # 箱の後ろ
        mb.face(((b, 72.5, zp), (a, 72.5, zp), (a, 72.5, zf), (b, 72.5, zf)), conc)
        mb.face(((a, 75.2, zp), (b, 75.2, zp), (b, 75.2, zsoff(75.2)), (a, 75.2, zsoff(75.2))), conc)
    XX = [c0 + (c1 - c0) * i / 12 for i in range(13)]                     # 段のない所(箱の間)の奥の壁
    for a, b in zip(XX, XX[1:]):
        mb.face(((b, 72.5, zp), (a, 72.5, zp), (a, 72.5, zsoff(72.5)), (b, 72.5, zsoff(72.5))), conc)
    for x in (xs1, xn0):                                                  # 台の奥の脇
        mb.face(((x, 72.5, zp), (x, yi(x) - (ni - 1) * ir, zp), (x, yi(x) - (ni - 1) * ir, zf), (x, 72.5, zf)), conc)
    # 両脇の壁(段にそって折れ、下は空いて 1 階が見える)
    for s in (-1, 1):
        t = 0.28
        f = foot(x1)
        ya, yb, yc = f - (n - 1) * run, y2(x1), ye(x1)
        G = lambda y, o: s * (xw(y) + o)
        ye_ = k["wall_line"][1][1]
        top = [(f + 0.05, z0 + 0.91), (85.37, zl + 0.83), (82.78, zl + 0.83), (80.71, zp + 0.82), (78.45, zp + 0.85), (77.05, k["parapet_z"] - 0.6)]
        bot = [(f + 0.05, -1.6), (f - 0.6, -1.6), (f - 1.05, z0 + 0.35), (85.07, zl - 0.16), (82.45, zl - 0.13), (80.48, zp - 0.17), (78.11, zp - 0.12), (77.05, zp - 0.12)]
        pts = bot + top[::-1]
        for o in (0.0, t):
            mb.face([(G(y, o), y, z) for (y, z) in pts][::(1 if (o == 0.0) == (s < 0) else -1)], band)
        for (p, q) in zip(pts, pts[1:] + pts[:1]):
            m = M.get("coping_grey") if p in top and q in top else band
            mb.face(((G(p[0], 0), *p), (G(p[0], t), *p), (G(q[0], t), *q), (G(q[0], 0), *q)), m)
        _rail(mb, [(G(y - 0.1, t / 2), y - 0.1, z) for (y, z) in top], 0.25, alu, r=0.028, post=1.5)
    # 段の裏(斜めの板)と、下の暗い壁
    for (xa, xb) in ((-x1, dl), (dr, x1)):
        S0 = (n - 1) * run
        L = [(lambda x: -0.6, z0), (lambda x: -S0, zl - 0.2), (lambda x: -S0 - land(x) - 0.4, zl - 0.2), (lambda x: -2 * S0 - land(x) - 0.3, zp - 0.3)]      # 踊り場の奥行は真ん中ほど広い
        X = [xa + (xb - xa) * i / 7 for i in range(8)]
        for (o0, q0), (o1, q1) in zip(L, L[1:]):
            for a, b in zip(X, X[1:]):
                mb.face(((a, foot(a) + o0(a), q0), (b, foot(b) + o0(b), q0), (b, foot(b) + o1(b), q1), (a, foot(a) + o1(a), q1)), conc)
        for a, b in zip(X, X[1:]):
            mb.face(((a, ye(a), zp - 0.3), (b, ye(b), zp - 0.3), (b, yw, zp - 0.3), (a, yw, zp - 0.3)), conc)
    for s in (-1, 1):
        x = s * (x1 - 5.0)
        f = foot(x)
        ym = 77.6
        P = [(ym, -1.8), (f - 0.8, -1.8), (f - (n - 1) * run, zl - 0.3), (f - (n - 1) * run - land(x), zl - 0.3), (ye(x), zp - 0.4), (ym, zp - 0.4)]
        mb.face([(x, y, z) for (y, z) in P], M.get("under_stair"))
        mb.face([(x, y, z) for (y, z) in ((yw, -1.8), (ym, -1.8), (ym, zp - 0.4), (yw, zp - 0.4))], M.get("recess_dark"))
        x = s * k["bay_x0"]
        mb.face(((x, yw, zp - 0.3), (x, yf(x) - 0.1, zp - 0.3), (x, yf(x) - 0.1, zf), (x, yw, zf)), conc)
        # 短い段の横の面: 段の裏の斜めの線と、台の縁の下の梁(写真 06)
        x = s * 28.72
        _plate(mb, x, 0.15, [(76.95, k["fascia_z"] + 0.15), (75.95, 1.94), (77.05, 1.25), (77.05, 0.7), (77.65, 0.7), (77.65, 1.22), (78.12, zp - 0.12), (78.12, 2.82), (77.4, 3.22), (76.95, 3.24)], conc)
    # 真ん中の仕切り: 斜めの上の面に鋼の笠木がついた 2 枚の壁と、間の溝(空中写真で暗い)
    P = [(foot(0) - 0.15, z0 + 0.98), (foot(0) - (n - 1) * run - 0.25, zl + 0.85), (y2(0) + 0.2, zl + 0.85), (ye(0) + 0.1, zp + 0.83), (ye(0) - 0.6, zp + 0.83)]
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
    for a in k["rails"]:
        for x in (-a, a):
            f = foot(x)
            _hand(mb, (x, f + 0.05, z0), (x, f - (n - 1) * run, zl), alu)
    for a in k["rails_up"]:
        for x in (-a, a):
            _hand(mb, (x, y2(x) + 0.05, zl), (x, ye(x), zp), alu)
    a, b = k["rails"][5], k["rails"][6]                                   # 近い 2 本の間の低い横棒
    for x0_, x1_ in ((-a, -b), (b, a)):
        mb.cyl((x0_, foot(x0_) + 0.05, z0 + 0.72), (x1_, foot(x1_) + 0.05, z0 + 0.72), 0.022, alu, n=6)
    mb.build("west_grand_stair", c)
    # 街灯: 大階段の南の脇(濃い茶の角の柱に平たい頭)と、北の先の 2 本
    lb = MB()
    pole, hd = M.get("lamp_brown"), M.get("lamp_grey")
    for (x, y) in k["lamps"]:
        z = terrain.gz(x, y)
        t = 4.18
        lb.box(x - 0.08, x + 0.08, y - 0.08, y + 0.08, z - 0.1, t, pole)
        lb.bar((x, y, t - 0.12), (x + 0.18, y + 0.22, t - 0.12), 0.04, 0.05, pole)
        cx, cy = x + 0.27, y + 0.33
        for (r0, r1, za, zb, m) in ((0.36, 0.30, t - 0.16, t - 0.06, hd), (0.30, 0.12, t - 0.06, t + 0.06, M.get("dark_steel")), (0.18, 0.34, t - 0.32, t - 0.16, M.get("glass_rail"))):
            lb.cyl((cx, cy, za), (cx, cy, zb), r0, m, n=8, r1=r1, caps=True)
        lb.cyl((cx, cy, t - 0.20), (cx, cy, t - 0.165), 0.13, M.get("street_lens"), n=12, caps=True)
    # 柱から前へ出る横長の灯り(台の柱)
    for x0_ in (-24.0, -14.4, 4.8, 24.0):
        y = front(x0_, 8.1)
        x = x0_ - 0.4
        lb.box(x - 0.04, x + 0.04, y, y + 0.05, 7.98, 8.3, hd, bottom=False)
        lb.bar((x, y, 8.1), (x, y + 0.25, 8.15), 0.05, 0.05, hd)
        lb.bar((x, y + 0.2, 8.14), (x, y + 0.86, 8.27), 0.3, 0.09, hd)
        lb.bar((x, y + 0.24, 8.09), (x, y + 0.82, 8.205), 0.25, 0.02, M.get("tube_lamp"))
    # 赤い案内の札(柱 X −14.4 の南の面。文字は読めないので白い帯だけ)
    x = -14.4 - k["col_w"] / 2
    lb.box(x - 0.012, x, 78.35, 78.88, 1.97, 2.45, M.get("sign_red"))
    for i in range(3):
        z = 2.02 + 0.145 * i
        lb.box(x - 0.016, x - 0.012, 78.74, 78.84, z, z + 0.1, M.get("sign_white"))
        lb.box(x - 0.016, x - 0.012, 78.43, 78.70, z + 0.035, z + 0.06, M.get("sign_white"))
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
        for z in (4.06, 8.09, 12.13):
            mb.box(x0 - 0.005, x1 + 0.005, y0, y1 + 0.005, z - 0.01, z + 0.01, j, bottom=False)
        if B["kind"] == "door":
            # 南の面: 黒い縦の溝と扉の板。前の面: ガラスの扉
            mb.box(x0 - 0.012, x0, y1 - 1.6, y1 - 0.54, zp, 4.09, M.get("concrete_light"), bottom=False)
            mb.box(x0 - 0.02, x0, y1 - 0.94, y1 - 0.75, zp + 0.32, 3.93, M.get("black"), bottom=False)
            for (a, b, z0, z1) in ((y1 - 0.54, y1 - 0.53, zp, 4.1), (y1 - 1.61, y1 - 1.6, zp, 4.1), (y1 - 1.61, y1 - 0.53, 4.09, 4.1)):
                mb.box(x0 - 0.016, x0, a, b, z0, z1, j, bottom=False)
            for z in (2.2, 3.0, 3.85):                                     # 蝶番と取っ手
                mb.cyl((x0 - 0.02, y1 - 1.6, z - 0.06), (x0 - 0.02, y1 - 1.6, z + 0.06), 0.015, M.get("aluminium"), n=6)
            mb.box(x0 - 0.05, x0 - 0.012, y1 - 0.69, y1 - 0.6, 2.86, 3.08, M.get("aluminium"), bottom=False)
            mb.box(x1 - 2.0, x1 - 0.05, y1 - 0.02, y1 + 0.004, zp, 3.9, M.get("glass_dark"), bottom=False)
            for x in (x1 - 2.0, x1 - 1.05, x1 - 0.05):
                mb.box(x - 0.03, x + 0.03, y1, y1 + 0.03, zp, 3.93, M.get("aluminium"), bottom=False)
        else:
            # 南の面の網の窓(縦の格子)
            a, b, z0, z1 = y1 - 2.2, y1 - 0.45, 3.49, 5.68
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
                mb.cyl((x0 - 0.012, cy + 0.7 * math.cos(t0), cz + 0.92 * math.sin(t0)), (x0 - 0.012, cy + 0.7 * math.cos(t1), cz + 0.92 * math.sin(t1)), 0.022, M.get("grey_steel"), n=5)
            mb.box(x0 - 0.008, x0, y1 - 1.95, y1 - 1.2, zp, 2.95, M.get("concrete_light"), bottom=False)        # 下の小さな扉
            for (p, q, u, v) in ((y1 - 1.96, y1 - 1.95, zp, 2.96), (y1 - 1.2, y1 - 1.19, zp, 2.96), (y1 - 1.96, y1 - 1.19, 2.95, 2.96)):
                mb.box(x0 - 0.012, x0, p, q, u, v, j, bottom=False)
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
    ir = k["inner_run"]
    q0, q1 = P(ue, -t, 0)[:2], (-ix, iy)
    wx = E["up_w"]
    mb.face(((*P(ue, 0, 0)[:2], zp), (*P(ue, W, 0)[:2], zp), (-ix - wx, iy, zp), (-ix, iy, zp)), stone)
    for i in range(ni):
        y, z = iy - ir * i, zp + ri * i
        mb.face(((-ix - wx, y, z), (-ix, y, z), (-ix, y, z + ri), (-ix - wx, y, z + ri)), stone)
        mb.rect(-ix - wx, -ix, y - ir, y, z + ri, stone)
    ye = iy - ir * ni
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
    for x in k["poles"] + (k["poles_n"] if s > 0 else []):               # 縁の線は南と北で少し違うので、世界の X(s * x)で引く
        y, z = at(s * x)
        y = _inner_y(s * x) - 0.16
        mb.cyl((-x, y, z - 1.6), (-x, y, z + k["pole_h"]), 0.055, alu, n=8, r1=0.04)
        mb.cyl((-x, y, z + k["pole_h"]), (-x, y, z + k["pole_h"] + 0.09), 0.055, alu, n=8, caps=True)
    if s < 0:                                                            # 継ぎ目の横の細い竿(写真 06)
        y, z = at(-28.45)
        mb.cyl((-28.45, y - 0.15, z - 0.3), (-28.45, y - 0.15, z + 4.4), 0.045, alu, n=8, r1=0.025)
    x = k["camera_x"]
    y, z = at(s * x)
    y = _inner_y(s * x) - 0.16
    mb.cyl((-x, y, z - 1.6), (-x, y, z + 2.2), 0.06, alu, n=8)
    mb.box(-x - 0.18, -x + 0.18, y + 0.06, y + 0.3, z + 0.35, z + 0.85, M.get("lamp_grey"))
    mb.box(-x - 0.28, -x + 0.02, y - 0.06, y + 0.12, z + 1.95, z + 2.15, M.get("white_paint"))
    mb.build("flagpoles_" + ("s" if s < 0 else "n"), c)
    if s > 0:
        return
    # 風のない日にたれた旗(3 枚。柄は架空: 写真の旗はチームの旗なので色だけ似せた)
    for nm, flags in (("west_flags", k["flags"]), ("west_flags_2018", k["flags_2018"])):   # 2018 年の写真(曇りの日)は白っぽい別の旗。ふだんは隠し、compare.py が入れ替える
        fb = MB()
        for (x, cols_) in flags:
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
        merge_by_distance(fb.build(nm, c, smooth=True))
    bpy.data.objects["west_flags_2018"].hide_render = True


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
        a = math.atan2(at(x + 2.0)[0] - at(x - 2.0)[0], 4.0)                 # 台石は縁の弧と平行(写真では 7〜13°)
        ca, sa = math.cos(a) * 0.308, math.sin(a) * 0.308
        mb.prism([(x + p * ca - q * sa, y + p * sa + q * ca) for (p, q) in ((-1, -1), (1, -1), (1, 1), (-1, 1))], z0 - 0.2, z0 + 0.285, pink)
        prof = ((0.285, 0.290), (0.33, 0.303), (0.40, 0.305), (0.46, 0.298), (0.515, 0.284), (0.52, 0.276), (0.525, 0.284), (0.585, 0.282), (0.60, 0.262), (0.605, 0.257))
        for (za, ra), (zb, rb) in zip(prof, prof[1:]):
            sm.cyl((x, y, z0 + za), (x, y, z0 + zb), ra, pink, n=32, r1=rb)
        sm.cyl((x, y, z0 + 0.605), (x, y, zcap - 0.32), 0.257, pink, n=32, r1=0.199)
        for (a, b, r) in ((zcap - 0.33, zcap - 0.248, 0.260), (zcap - 0.24, zcap - 0.166, 0.262), (zcap - 0.158, zcap, 0.284)):
            mb.cyl((x, y, a), (x, y, a + 0.012), r - 0.012, pink, n=32, caps=True, r1=r)
            mb.cyl((x, y, a + 0.012), (x, y, b - 0.012), r, pink, n=32)
            mb.cyl((x, y, b - 0.012), (x, y, b), r, pink, n=32, caps=True, r1=r - 0.012)
        mb.cyl((x, y, zcap - 0.25), (x, y, zcap - 0.15), 0.245, pink, n=32)
        prof = ((0.0, 0.250), (0.10, 0.246), (0.15, 0.234), (0.20, 0.212), (0.25, 0.184), (0.31, 0.155))
        for (za, ra), (zb, rb) in zip(prof, prof[1:]):
            sm.cyl((x, y, zcap + za), (x, y, zcap + zb), ra, grey, n=28, r1=rb)
        _egg(sm, (x, y, zcap + 0.48), 0.39, 0.225, deg, 0.0, grey)
    mb.build("west_pillars", c)
    merge_by_distance(sm.build("west_pillar_shafts", c, smooth=True))


# ---- 前の道 ------------------------------------------------------------

def _road(c):
    """前の歩道の砂利の帯、道の線、暗い赤の生け垣(写真 06 と空中写真)。"""
    from .exterior_parts import plant_poly
    k = K()["road"]
    mb = MB()
    terrain.drape(mb, [tuple(p) for p in k["gravel"]], 0.018, M.get("gravel"))
    terrain.drape(mb, [tuple(p) for p in k["asphalt"]], 0.013, M.get("asphalt_entry"))
    I0 = [tuple(p) for p in k["island"]]
    terrain.drape(mb, I0, 0.03, M.get("lawn"))
    plant_poly([(-47.75, 101.5), (-47.65, 101.15), (-46.9, 100.78), (-45.6, 100.52), (-43.5, 100.85), (-42.5, 102.0), (-44.5, 103.5), (-47.2, 103.6)], terrain.gz, 0.86, pitch=0.12, mat="leaf_hedge_green", smooth=0.5)
    # 舗装のやり直していない古い道(広場より明るい)
    terrain.drape(mb, [(-112.0, 87.6), *[tuple(p) for p in k["yellow"][1:]], (-22.0, 108.0), (-28.0, 106.0), (-33.6, 104.0), (-40.0, 107.0), (-49.0, 107.0), (-112.0, 107.0)], 0.011, M.get("asphalt_road"))
    rng = random.Random(4)

    def kerb(p, q, w, h, dz, st):
        """道の縁の石(長さ 0.45 m ほどの粗い石を、少しずつずらして並べる。写真 06)。"""
        d = math.dist(p, q)
        m = max(1, int(round(d / 0.45)))
        n = (-(q[1] - p[1]) / d, (q[0] - p[0]) / d)
        for a in range(m):
            t0, t1, o, e = a / m + 0.008 / d, (a + 1) / m - 0.008 / d, rng.uniform(-0.012, 0.012), rng.uniform(-0.014, 0.014)
            pa = (p[0] + (q[0] - p[0]) * t0 + n[0] * o, p[1] + (q[1] - p[1]) * t0 + n[1] * o)
            pb = (p[0] + (q[0] - p[0]) * t1 + n[0] * o, p[1] + (q[1] - p[1]) * t1 + n[1] * o)
            for (w_, z0, z1) in ((w, -0.2, h - 0.025), (w - 0.05, h - 0.025, h)):
                ca = (terrain.gz(*pa) + terrain.gz(*pb)) / 2 + dz + e
                mb.bar((*pa, ca + (z0 + z1) / 2), (*pb, ca + (z0 + z1) / 2), w_, z1 - z0, st)
    for p, q in zip(I0[:9], I0[1:9]):
        kerb(p, q, 0.2, 0.17, 0.0, M.get("stone_kerb"))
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
        kerb(p, q, 0.24, 0.22, 0.0, st)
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
    terrain.drape(mb, I if A > 0 else I[::-1], 0.2, M.get("shrub_red"))
    plant_poly(I, gz, k["hedge_h"] + 0.10, pitch=0.12, mat="leaf_hedge", smooth=0.5)
    mb.build("west_road", c)
