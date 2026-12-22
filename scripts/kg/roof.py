"""④屋根: メインスタンドの片持ちの大屋根(前の縁の白い帯、明るい下の面の板、4.8 m おきの黒い梁、照明の通路)と、両端の妻のガラス。

10 回目に、写真 EE・K03・K04・K01 の交わりで測って作り直した(±0.1 m)。寸法は dimensions.json の main_building の roof・catwalk・gable。
記者席の屋根は press.py。
"""
import math

from . import config, materials as M
from .util import MB, coll


def build():
    c = coll("roof")
    b = config.load()["main_building"]
    _roof(c, b)
    _catwalk(c, b)
    for s in (-1, 1):
        _gable(c, b, s)


def _bez(p0, p1, p2, n):
    return [tuple((1 - t) ** 2 * a + 2 * t * (1 - t) * q + t * t * e for a, q, e in zip(p0, p1, p2)) for t in (i / n for i in range(n + 1))]


def rim_curve(b, n=10):
    """妻の白い縁の外の線と、ガラスの縁(内の線)の、下の後ろの角を丸くした点の列 [(Y, Z)]。同じ数。裏の帯の断面(mainback.py)も同じ外の線。"""
    G = b["gable"]
    R, P = [tuple(p) for p in G["rim"]], [tuple(p) for p in G["glass"]]
    k = (R[-1][0] - R[-2][0]) / (R[-1][1] - R[-2][1])                   # 後ろの面の傾き(上ほど外)
    out = R[:2] + _bez(R[2], (R[4][0] - k * (R[4][1] - 14.48), 14.48), (R[4][0] + k * (17.0 - R[4][1]), 17.0), n) + [R[-1]]
    m = (P[6][0] - P[5][0]) / (P[6][1] - P[5][1])
    ins = [(R[0][0], P[1][1] - 0.03), P[2]] + _bez(P[3], (P[5][0] - m * (P[5][1] - 14.98), 14.98), (P[5][0] + m * (16.9 - P[5][1]), 16.9), n) + [P[6]]
    return out, ins


def ztop(b, y):
    (y0, z0), (y1, z1) = b["roof"]["front"], b["roof"]["back"]
    return z0 + (z1 - z0) * (y - y0) / (y1 - y0)


def zsoffit(b, y):
    R = b["roof"]
    return R["soffit"][1] - R["slope"] * (R["soffit"][0] - y)


def zbeam(b, y):
    """梁の下の線(段より後ろ)。"""
    R = b["roof"]
    return R["beam_step"][1] - R["beam_slope"] * (R["beam_step"][0] - y)


def _roof(c, b):
    R = b["roof"]
    x = R["x"]
    (yf, zf), (yb, zb) = R["front"], R["back"]
    white, sheet = M.get("roof_white"), M.get("roof_sheet")
    pan, blk, steel = M.get("soffit_panel"), M.get("beam_black"), M.get("roof_black")
    j = M.get("joint_dark")
    mb = MB()
    # 上の面と、前の縁(上が前へ出た斜めの面)
    mb.face(((x, yf, zf), (-x, yf, zf), (-x, yb, zb), (x, yb, zb))[::-1], sheet)
    ys, zs = R["soffit"]
    yl = yf - 0.22                                                      # 前の縁の下の角
    zl = zs - 0.28
    mb.face(((-x, yl, zl), (x, yl, zl), (x, yf, zf - 0.12), (-x, yf, zf - 0.12))[::-1], white)
    mb.face(((-x, yf, zf - 0.12), (x, yf, zf - 0.12), (x, yf, zf), (-x, yf, zf))[::-1], white)
    mb.face(((-x, ys, zs - 0.03), (x, ys, zs - 0.03), (x, yl, zl), (-x, yl, zl))[::-1], white)
    # 下の面の明るい板: 前の縁から照明の通路の先まで。1.2 m おきの目地
    yp = R["panel_to"]
    mb.face(((-x, ys, zs), (-x, yp, zsoffit(b, yp)), (x, yp, zsoffit(b, yp)), (x, ys, zs)), pan)
    for k in range(1, 4):
        y = ys - (ys - yp) * k / 4
        mb.box(-x, x, y - 0.012, y + 0.012, zsoffit(b, y) - 0.004, zsoffit(b, y), j)
    n = int(2 * x / 2.4)
    for i in range(1, n):
        xx = -x + 2 * x * i / n
        mb.face(((xx - 0.01, ys, zs - 0.004), (xx - 0.01, yp, zsoffit(b, yp) - 0.004), (xx + 0.01, yp, zsoffit(b, yp) - 0.004), (xx + 0.01, ys, zs - 0.004)), j)
    # その後ろは黒い鋼の裏(波板と母屋)
    mb.face(((-x, yp, zsoffit(b, yp) - 0.05), (-x, yb, zsoffit(b, yb) - 0.05), (x, yb, zsoffit(b, yb) - 0.05), (x, yp, zsoffit(b, yp) - 0.05)), steel)
    y = yp - 1.2
    while y > -74.0:
        z = zsoffit(b, y)
        mb.box(-x + 0.3, x - 0.3, y - 0.06, y + 0.06, z - 0.22, z - 0.05, blk)
        y -= 1.6
    # 梁: 先は薄いくさび、Y −45.9 で段がついて下の縁の太い H 形になる
    N = int(62.4 / R["pitch"] + 0.5)
    y1, z1 = R["beam_step"]
    for i in range(-N, N + 1):
        xx = i * R["pitch"]
        w = 0.05
        A = [(ys + 0.02, zs), (y1, z1 + 0.15)]
        for sg in (-1, 1):
            p = [(xx + sg * w, ys + 0.02, zs), (xx + sg * w, y1, zsoffit(b, y1)), (xx + sg * w, y1, z1 + 0.15)]
            mb.face(p[::sg], blk)
        mb.face(((xx - 0.14, A[0][0], A[0][1] - 0.01), (xx - 0.14, A[1][0], A[1][1]), (xx + 0.14, A[1][0], A[1][1]), (xx + 0.14, A[0][0], A[0][1] - 0.01)), blk)
        y2 = -64.5
        mb.bar((xx, y1, z1 + 0.02), (xx, y2, zbeam(b, y2) + 0.02), 0.32, 0.05, blk)
        for sg in (-1, 1):
            q = [(xx + sg * w, y1, z1), (xx + sg * w, y1, zsoffit(b, y1)), (xx + sg * w, y2, zsoffit(b, y2)), (xx + sg * w, y2, zbeam(b, y2))]
            mb.face(q[::-sg], blk)
        mb.face(((xx - 0.16, y1, z1), (xx + 0.16, y1, z1), (xx + 0.16, y1, z1 + 0.15), (xx - 0.16, y1, z1 + 0.15))[::-1], blk)
    # 後ろの縁と左右の縁の下の面
    mb.face(((-x, yb, zb - 0.6), (x, yb, zb - 0.6), (x, yb, zb), (-x, yb, zb)), white)
    mb.build("main_roof", c)


def _catwalk(c, b):
    """照明の通路(写真 K01・K04・EE): 白い四角い枠(2.4 m おき)、筋かい、網の床。灯具は lights.py。"""
    K = b["catwalk"]
    wh, mesh, blk = M.get("white_steel"), M.get("fence_mesh"), M.get("dark_steel")
    y0, y1 = K["y"], K["y"] - K["w"]
    z0, z1 = K["z0"], K["z1"]
    X = K["x"]
    zm = z0 + 0.85
    mb = MB()
    for y in (y0, y1):
        mb.box(-X, X, y - 0.05, y + 0.05, z0, z0 + 0.1, wh)
        mb.box(-X, X, y - 0.04, y + 0.04, zm, zm + 0.07, wh)
        mb.box(-X, X, y - 0.03, y + 0.03, z0 + 1.35, z0 + 1.4, wh)
    mb.box(-X, X, y1 + 0.1, y0 - 0.1, z0 + 0.03, z0 + 0.06, M.get("grating"))
    n = int(round(2 * X / K["pitch"]))
    for i in range(n + 1):
        x = -X + 2 * X * i / n
        for y in (y0, y1):
            mb.box(x - 0.05, x + 0.05, y - 0.05, y + 0.05, z0, z1, wh)
        mb.box(x - 0.04, x + 0.04, y1, y0, z0, z0 + 0.08, wh)
        mb.bar((x, y0, z0 + 0.05), (x, y1, zm), 0.05, 0.05, wh)
        if i % 3 == 1:                                                  # 下の弦の近くの短い筋かい
            for sg in (-1, 1):
                mb.bar((x, y0, z0 + 0.05), (x + sg * 0.75, y0, z0 + 0.5), 0.04, 0.05, wh)
        for y in (y0, y1):                                              # 屋根の梁への吊り材
            mb.box(x - 0.035, x + 0.035, y - 0.035, y + 0.035, z1, zsoffit(b, y), blk)
    # 通路の下に吊った黒いスピーカー(写真 K01・EE)
    for x in (-46.0, -29.0, -12.5, 4.0, 21.0, 37.5, 50.5, -50.5):
        for k in range(5):
            y = y1 - 1.2 - 0.05 * k * k
            mb.box(x - 0.45, x + 0.45, y - 0.35, y + 0.35, z0 - 0.35 * k - 0.05, z0 - 0.35 * k + 0.27, blk)
        mb.cyl((x, y1 - 1.2, z0 + 0.2), (x, y1 - 1.2, zsoffit(b, y1 - 1.2)), 0.03, blk, n=6)
    mb.build("main_catwalk", c)


def _gable(c, b, s):
    """妻のガラス: 前の縁は黒い太い枠、縦の細い方立 1.2 m おき、横の桟 1 本、まわりは白い連続した縁(下の後ろの角は丸い)。"""
    G = b["gable"]
    x = s * b["x_gable"]
    gl, fr, rim = M.get("glass_gable"), M.get("gable_frame"), M.get("roof_white")
    P = [tuple(p) for p in G["glass"]]
    mb = MB()
    f = lambda q: q if s < 0 else q[::-1]
    Q = [P[0], P[1]] + rim_curve(b)[1][1:]
    mb.face(f([(x - s * 0.12, y, z) for (y, z) in Q]), gl)
    top = lambda y: P[0][1] + (P[-1][1] - P[0][1]) * (y - P[0][0]) / (P[-1][0] - P[0][0])

    def bottom(y):
        L = Q[1:]
        if y > P[1][0]:
            return P[0][1] + (P[1][1] - P[0][1]) * (y - P[0][0]) / (P[1][0] - P[0][0])
        for (y0, z0), (y1, z1) in zip(L, L[1:]):
            if y1 <= y <= y0 and y1 < y0:
                return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
        return L[-2][1]
    # 前の斜めの太い枠
    (ya, za), (yb, zb) = P[0], P[1]
    k = 0.45
    q = [(ya + 0.36, za - 0.06), (ya, za), (yb, zb), (yb + 0.34, zb - 0.06)]
    for xx, sg in ((x + s * 0.05, 1), (x - s * 0.5, -1)):
        mb.face(f([(xx, y, z) for (y, z) in q])[::sg], fr)
    for i in range(4):
        p0, p1 = q[i], q[(i + 1) % 4]
        r = [(x + s * 0.05, *p0), (x - s * 0.5, *p0), (x - s * 0.5, *p1), (x + s * 0.05, *p1)]
        mb.face(f(r), fr)
    # 方立、横の桟、上下の枠
    y = P[0][0] - 0.8
    while y > P[-1][0] + 0.4:
        a, e = sorted((x - s * 0.22, x - s * 0.04))                    # 奥行のある方立(写真 K01 の拡大: 斜めに見て、ガラスと半々に見える)
        mb.box(a, e, y - 0.04, y + 0.04, bottom(y), top(y), fr)
        y -= G["mullion"]
    zt = G["transom"]
    yt = P[0][0] + (P[1][0] - P[0][0]) * (zt - P[0][1]) / (P[1][1] - P[0][1])
    a, e = sorted((x - s * 0.24, x - s * 0.04))
    mb.box(a, e, P[-1][0] - 0.1, yt, zt - 0.05, zt + 0.05, fr)
    for (p, q2) in zip(Q[1:] + [Q[0]], Q[2:] + [Q[0], Q[0]]):
        if p != q2:
            mb.bar((x - s * 0.1, p[0], p[1]), (x - s * 0.1, q2[0], q2[1]), 0.12, 0.1, fr)
    # 白い縁: 外の線と、ガラスの線の間の面、下の面(内へ 0.9 m)
    R, ins = rim_curve(b)                                               # 外の線と、内の線(ガラスの縁)
    for (r0, r1, i0, i1) in zip(R, R[1:], ins, ins[1:]):
        mb.face(f([(x, *r0), (x, *i0), (x, *i1), (x, *r1)])[::-1], rim)
    for (r0, r1) in zip(R, R[1:]):
        mb.face(f([(x, *r0), (x, *r1), (x - s * 1.4, *r1), (x - s * 1.4, *r0)])[::-1], rim)
    mb.face(f([(x, *R[0]), (x - s * 1.4, *R[0]), (x - s * 1.4, *ins[0]), (x, *ins[0])])[::-1], rim)
    (yf, zf), (yk, zk) = b["roof"]["front"], b["roof"]["back"]          # 上の縁(屋根の横の面)
    mb.face(f([(x, yf - 0.22, b["roof"]["soffit"][1] - 0.28), (x, yf, zf), (x, yk, zk), (x, P[-1][0], P[-1][1]), (x, P[0][0], P[0][1])])[::-1], rim)
    mb.face(f([(x, yf - 0.22, b["roof"]["soffit"][1] - 0.28), (x, P[0][0], P[0][1]), (x - s * 1.6, P[0][0], P[0][1] + 0.15), (x - s * 1.6, yf - 0.22, b["roof"]["soffit"][1] - 0.2)])[::-1], M.get("soffit_panel"))
    mb.face(f([(x, *P[-1]), (x, yk, zk), (x, *R[-1])]), rim)
    # ガラスの奥: 床と段の側面をかくす、下の端の灰緑の板(写真 EE)
    T0 = (-58.2, 12.2)
    pan = [T0, (-62.4, 15.35), (-75.4, 15.45), (-74.8, 15.3), (-74.0, 14.78), (-60.4, 12.14)]
    mb.face(f([(x - s * 0.5, yy, zz) for (yy, zz) in pan]), M.get("spandrel"))
    # 後ろの部屋の壁(縦の柱と、灰色の板。写真 EE)
    xw = x - s * 1.6
    mb.face(f([(xw, -63.6, 15.4), (xw, -75.4, 15.4), (xw, -75.4, top(-75.4) - 0.2), (xw, -63.6, top(-63.6) - 0.9)]), M.get("lounge_grey"))
    for yy in (-63.4, -69.0, -73.2):
        mb.box(xw - 0.3, xw + 0.3, yy - 0.35, yy + 0.35, 15.4, top(yy) - 0.3, M.get("concrete_light"))
    for zz in (17.0, 18.6):
        mb.box(min(xw, xw + s * 0.1), max(xw, xw + s * 0.1), -75.3, -64.4, zz, zz + 0.05, M.get("white_paint"))
    mb.build("main_gable_%s" % ("s" if s < 0 else "n"), c)
