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
    yb, zb = yb + 0.35, zb + (zf - zb) * 0.35 / (yf - yb)               # 屋根の板の後ろの端は、裏の帯の内側でとめる(帯の外へ線になって出ていた)
    white, sheet = M.get("roof_white"), M.get("roof_sheet")
    pan, blk, steel = M.get("soffit_panel"), M.get("beam_black"), M.get("roof_black")
    j = M.get("joint_dark")
    mb = MB()
    # 上の面と、前の縁(上が前へ出た斜めの面)
    _top(mb, b, x, yf, zf, yb, zb, sheet)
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
    pit = R["pit"]                                                      # 空調のくぼみの所は、くぼみの底が下の面になる
    for (xa, xb, ya, y_) in ((-x, x, yp, pit["y"][0]), (-x, pit["x"][0], pit["y"][0], yb), (pit["x"][1], x, pit["y"][0], yb), (pit["x"][0], pit["x"][1], pit["y"][1], yb)):
        mb.face(((xa, ya, zsoffit(b, ya) - 0.05), (xa, y_, zsoffit(b, y_) - 0.05), (xb, y_, zsoffit(b, y_) - 0.05), (xb, ya, zsoffit(b, ya) - 0.05)), steel)
    y = yp - 1.2
    while y > pit["y"][0]:
        z = zsoffit(b, y)
        mb.box(-x + 0.8, x - 0.8, y - 0.06, y + 0.06, z - 0.22, z - 0.05, blk)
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
    mb.face(((-x, yb + 0.12, zb - 0.6), (x, yb + 0.12, zb - 0.6), (x, yb + 0.12, zb), (-x, yb + 0.12, zb)), white)      # 裏の帯の上の縁より内に置く
    stud = lambda xx, y, z: mb.cyl((xx, y, z - 0.02), (xx, y, z + 0.13), 0.022, white, n=6)
    for sg in (-1, 1):                                                  # 縁にそう白い小さな棒(導線の支え。写真 K03・EE の拡大で約 2 m おき)
        for k in range(17):
            y = yf - 0.4 + (yb + 0.8 - yf) * k / 16
            stud(sg * (x - 0.12), y, zf + (zb - zf) * (y - yf) / (yb - yf))
    for k in range(65):
        stud(-x + 0.12 + (2 * x - 0.24) * k / 64, yb + 0.15, zb + 0.01)
    mb.build("main_roof", c)


def _top(mb, b, x, yf, zf, yb, zb, sheet):
    """屋根の板の上の面。後ろ寄りに、空調の室外機と配管が並ぶ細長いくぼみがある(国土地理院の空中写真。位置は屋根の倒れを直して ±0.5 m、深さと機器の高さは推定)。"""
    K = b["roof"]["pit"]
    z = lambda y, o=0.0: zf + (zb - zf) * (y - yf) / (yb - yf) + o
    q = lambda xa, xb, ya, y_, m, o=0.0: mb.face(((xa, y_, z(y_, o)), (xb, y_, z(y_, o)), (xb, ya, z(ya, o)), (xa, ya, z(ya, o))), m)
    (px0, px1), (py0, py1), dep = K["x"], K["y"], K["depth"]                       # py0 が前(+Y の側)
    q(-x, x, yf, py0, sheet)
    q(-x, x, py1, yb, sheet)
    q(-x, px0, py0, py1, sheet)
    q(px1, x, py0, py1, sheet)
    wall, floor, unit, dark, pipe = M.get("wall_grey"), M.get("concrete"), M.get("lamp_grey"), M.get("recess_dark"), M.get("grey_steel")
    zfl = z(py1) - dep
    mb.face(((px0, py1, zfl), (px1, py1, zfl), (px1, py0, zfl), (px0, py0, zfl)), floor)
    for (p, r) in (((px0, py0), (px1, py0)), ((px1, py0), (px1, py1)), ((px1, py1), (px0, py1)), ((px0, py1), (px0, py0))):
        mb.face(((p[0], p[1], zfl), (r[0], r[1], zfl), (r[0], r[1], z(r[1])), (p[0], p[1], z(p[1]))), wall)
    mb.box(px0, px1, K["mid"] - 0.08, K["mid"] + 0.08, zfl, z(K["mid"]) - 0.25, wall)             # 前後の列を分ける低い壁
    def ac(cx, cy, w, d, h):
        mb.box(cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2, zfl + 0.12, zfl + h, unit)
        for sg in (-1, 1):                                                                         # 上の吹き出し口 2 つ
            mb.cyl((cx + sg * w / 4, cy, zfl + h), (cx + sg * w / 4, cy, zfl + h + 0.02), min(w / 4, d / 2) - 0.08, dark, n=14, caps=True)
    for (cy, d, runs) in K["rows"]:
        for (a, e, step) in runs:
            u = a + step / 2
            while u < e:
                ac(u, cy, step * 0.62, d, dep - 0.35)
                mb.cyl((u + step * 0.36, cy - d / 2, zfl + 0.5), (u + step * 0.36, cy + d / 2 + 0.3, zfl + 0.5), 0.07, pipe, n=8)
                u += step
        mb.cyl((runs[0][0], cy + d / 2 + 0.25, zfl + 0.45), (runs[-1][1], cy + d / 2 + 0.25, zfl + 0.45), 0.08, pipe, n=8)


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
    """妻のガラス。写真 K03・EE の交点と K01 で測った(±0.1 m): ガラスの面は白い縁の外の面から 0.5 m 奥。方立は 1.25 m おきの細い金属の
    キャップ(幅 6 cm)で、内側に奥行 0.22 m のひれ。横の桟 1 本と、そのすぐ奥の丸い鋼管。前の斜めの枠は奥行 1.1 m の箱。
    ガラスの奥 1.3 m に、板張りと波板の壁、太い柱 2 本、丸い柱 1 本。"""
    G = b["gable"]
    x = s * b["x_gable"]
    g = x - s * G["recess"]                                             # ガラスの面
    gl, fr, rim = M.get("glass_gable"), M.get("gable_frame"), M.get("roof_white")
    P = [tuple(p) for p in G["glass"]]
    mb = MB()
    f = lambda q: q if s < 0 else q[::-1]
    R, ins = rim_curve(b, 48)                                            # 外の線と、内の線(ガラスの縁)
    Q = [P[0], P[1]] + ins[1:]
    mb.face(f([(g, y, z) for (y, z) in Q]), gl)
    top = lambda y: P[0][1] + (P[-1][1] - P[0][1]) * (y - P[0][0]) / (P[-1][0] - P[0][0])

    def bottom(y):
        L = Q[1:]
        if y > P[1][0]:
            return P[0][1] + (P[1][1] - P[0][1]) * (y - P[0][0]) / (P[1][0] - P[0][0])
        for (y0, z0), (y1, z1) in zip(L, L[1:]):
            if y1 <= y <= y0 and y1 < y0:
                return z0 + (z1 - z0) * (y - y0) / (y1 - y0)
        return L[-2][1]
    xbox = lambda d0, d1: sorted((g + s * d0, g + s * d1))              # ガラスの面から外へ +、内へ −
    # 前の斜めの箱(外の縁は細く、ピッチから見ると幅 1.1 m の暗い面)
    (ya, za), (yb, zb) = P[0], P[1]
    q = [(ya + 0.05, za - 0.02), (ya - 0.17, za - 0.02), (yb - 0.17, zb), (yb + 0.05, zb)]
    for xx, sg in ((x + s * 0.02, 1), (x - s * 1.1, -1)):
        mb.face(f([(xx, y, z) for (y, z) in q[::-1]])[::sg], fr)
    for i in range(4):
        p0, p1 = q[i], q[(i + 1) % 4]
        r = [(x + s * 0.02, *p0), (x - s * 1.1, *p0), (x - s * 1.1, *p1), (x + s * 0.02, *p1)]
        mb.face(f(r)[::-1], fr)
    # 方立、横の桟と鋼管
    y = G["mullion_y0"]
    while y > P[-1][0] + 0.4:
        a, e = xbox(0.05, -0.02)
        mb.box(a, e, y - 0.026, y + 0.026, bottom(y), top(y) - 0.02, fr)
        a, e = xbox(-0.02, -0.24)
        mb.box(a, e, y - 0.025, y + 0.025, bottom(y), top(y), fr)
        y -= G["mullion"]
    zt = G["transom"]
    yt = P[0][0] + (P[1][0] - P[0][0]) * (zt - P[0][1]) / (P[1][1] - P[0][1])
    a, e = xbox(0.05, -0.04)
    mb.box(a, e, P[-1][0] + 0.05, yt, zt - 0.03, zt + 0.03, fr)
    mb.cyl((g - s * 0.45, P[-1][0] + 0.1, zt - 0.1), (g - s * 0.45, yt - 0.1, zt - 0.1), 0.18, M.get("gable_tube"), n=20)
    # まわりの枠と、上の枠の奥の明るい横材
    for (p, q2) in zip(Q[1:] + [Q[0]], Q[2:] + [Q[0], Q[0]]):
        if p != q2:
            mb.bar((g, p[0], p[1]), (g, q2[0], q2[1]), 0.1, 0.07, fr)
    mb.bar((g + s * 0.02, P[0][0] - 0.1, top(P[0][0] - 0.1) - 0.07), (g + s * 0.02, P[-1][0], top(P[-1][0]) - 0.07), 0.14, 0.07, M.get("beam_black"))     # ガラスの上の暗い枠
    mb.bar((g - s * 0.3, P[0][0] - 0.6, top(P[0][0] - 0.6) - 0.3), (g - s * 0.3, P[-1][0] + 0.1, top(P[-1][0] + 0.1) - 0.3), 0.1, 0.07, M.get("siding_light"))
    # 白い縁: 外の線と、ガラスの線の間の面、下の面(内へ 1.4 m)、ガラスまでの奥まりの面
    for (r0, r1, i0, i1) in zip(R, R[1:], ins, ins[1:]):
        mb.face(f([(x, *r0), (x, *i0), (x, *i1), (x, *r1)])[::-1], rim)
        mb.face(f([(x, *i0), (g, *i0), (g, *i1), (x, *i1)])[::-1], rim)
    RR = []                                                             # 下の面の幅は、裏の壁(Y −71.5)より外で 1.76 m、内で 1.56 m(写真 Facade_01)
    for (r0, r1) in zip(R, R[1:]):
        RR.append((r0, r1)) if not (r1[0] < -71.5 < r0[0]) else RR.extend(((r0, (-71.5, r0[1] + (r1[1] - r0[1]) * (-71.5 - r0[0]) / (r1[0] - r0[0]))), ((-71.5, r0[1] + (r1[1] - r0[1]) * (-71.5 - r0[0]) / (r1[0] - r0[0])), r1)))
    for (r0, r1) in RR:
        w = 1.76 if r1[0] < -71.6 else 1.56
        mb.face(f([(x, *r0), (x, *r1), (x - s * w, *r1), (x - s * w, *r0)])[::-1], rim)
    (ya, za), (yb, zb) = R[1], R[2]                                     # 下の面の細い継ぎ目: 縁に沿って 1 本、横に 3.25 m おき
    k = (zb - za) / (yb - ya)
    zz = lambda y: za + k * (y - ya)
    for xx in (x - s * 0.68,):
        mb.face(f([(xx - 0.008, ya, za - 0.003), (xx + 0.008, ya, za - 0.003), (xx + 0.008, yb, zb - 0.003), (xx - 0.008, yb, zb - 0.003)]), M.get("rim_joint_dark"))
    for y in (-74.1, -70.9, -67.7, -64.5):
        mb.face(f([(x, y - 0.007, zz(y - 0.007) - 0.003), (x - s * 1.55, y - 0.007, zz(y - 0.007) - 0.003), (x - s * 1.55, y + 0.007, zz(y + 0.007) - 0.003), (x, y + 0.007, zz(y + 0.007) - 0.003)]), M.get("rim_joint_dark"))
    mb.face(f([(x, *R[0]), (x - s * 1.4, *R[0]), (x - s * 1.4, *ins[0]), (x, *ins[0])])[::-1], rim)
    mb.face(f([(x, *P[-1]), (g, *P[-1]), (g, *P[0]), (x, *P[0])])[::-1], rim)
    (yf, zf), (yk, zk) = b["roof"]["front"], b["roof"]["back"]          # 上の縁(屋根の横の面)
    mb.face(f([(x, yf - 0.22, b["roof"]["soffit"][1] - 0.28), (x, yf, zf), (x, yk, zk), (x, P[-1][0], P[-1][1]), (x, P[0][0], P[0][1])])[::-1], rim)
    mb.face(f([(x, yf - 0.22, b["roof"]["soffit"][1] - 0.28), (x, P[0][0], P[0][1]), (x - s * 1.6, P[0][0], P[0][1] + 0.15), (x - s * 1.6, yf - 0.22, b["roof"]["soffit"][1] - 0.2)])[::-1], M.get("soffit_panel"))
    mb.face(f([(x, *P[-1]), (x, yk, zk), (x, *R[-1])]), rim)
    # ガラスの奥: 床と段の側面をかくす、下の端の灰緑の板(写真 EE)
    T0 = (-58.2, 12.2)
    pan = [T0, (-62.4, 15.35), (-75.4, 15.45), (-74.8, 15.3), (-74.0, 14.78), (-60.4, 12.14)]
    mb.face(f([(g - s * 0.045, yy, zz) for (yy, zz) in pan]), M.get("spandrel"))
    # 後ろの壁
    W = G["inner"]
    xw = s * W["wall_x"]
    lt, bd, jn, wh = M.get("siding_light"), M.get("gable_board"), M.get("siding_joint"), M.get("concrete_light")
    ztop = lambda y: zsoffit(b, y) - 0.05
    y0, y1 = W["board"][0], W["col_back"][1]
    mb.face(f([(xw, y0, 15.2), (xw, y1, 16.2), (xw, y1, ztop(y1)), (xw, y0, ztop(y0))]), lt)
    y = y0 - 0.06
    while y > y1:                                                       # 波板の山
        if y > W["board"][1] or W["corr"][1] < y < W["corr"][0]:
            a, e = sorted((xw, xw + s * 0.035))
            mb.box(a, e, y - 0.032, y + 0.032, W["board"][2] if y > W["board"][1] else (15.3 if y > -75.2 else 16.3), ztop(y) - 0.05, lt)
        y -= 0.13
    a, e = sorted((xw, xw + s * 0.09))
    mb.box(a, e, W["board"][1], y0, 15.2, W["board"][2], bd)
    a, e = sorted((xw + s * 0.09, xw + s * 0.095))
    for z in W["board_joints"]:
        mb.box(a, e, W["board"][1], y0, z - 0.015, z + 0.015, jn)
    for i in range(1, 4):
        yy = y0 + (W["board"][1] - y0) * i / 4
        mb.box(a, e, yy - 0.008, yy + 0.008, 15.2, W["board"][2], jn)
    a, e = sorted((xw + s * 0.035, xw + s * 0.16))
    for z in W["girts"]:
        mb.box(a, e, W["corr"][1], W["corr"][0], z - 0.05, z + 0.05, M.get("siding_mid"))
    for yy in W["posts"]:
        mb.box(a - 0.02, e + 0.02, yy - 0.05, yy + 0.05, 15.2, ztop(yy) - 0.05, M.get("siding_mid"))
    for (ya, yb, xf) in (W["col_front"], W["col_back"]):
        a, e = sorted((s * xf, s * (xf - 1.0)))
        mb.box(a, e, yb, ya, 16.4 if yb < -70 else 12.4, ztop(yb), wh)
        a, e = sorted((s * xf, s * (xf + 0.004)))
        mb.box(a, e, yb, ya, 20.62, 20.65, jn)
    (yp, rp, xp) = W["pipe"]
    mb.cyl((s * xp, yp, 15.2), (s * xp, yp, ztop(yp)), rp, wh, n=20)
    mb.cyl((s * xp, yp, 20.0), (s * xp, yp, 20.12), rp + 0.03, wh, n=20)
    mb.build("main_gable_%s" % ("s" if s < 0 else "n"), c)
