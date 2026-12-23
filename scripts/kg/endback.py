"""南と北のスタンドの裏(外側)、メインとの角、南の大階段、チケット売り場。寸法は dimensions.json の end_back。

10 回目に写真 K02(南の広場から)と K03(南の階段の前から)のカメラで測り直した(±0.1〜0.3 m)。
座標は南の世界座標(X が負の側)で書き、北は X を裏返した鏡映(北の裏の写真はないので推定。床と花壇は空中写真に合わせて南と変えた)。
"""
import math

import bpy
from mathutils import Matrix, Vector

from . import config, layout, materials as M, terrain
from .exterior_parts import flower_bed, stair_flight
from .util import MB, coll, merge_by_distance, text_obj


def K():
    return config.load()["end_back"]


def build():
    c = coll("end_back")
    for s in (-1, 1):
        _band(c, s)
        _columns(c, s)
        _rooms(c, s)
        _gate_stairs(c, s)
    _south_terrace(c)
    _north_floor(c)
    _grand_stair(c)
    _north_ramp(c)
    _ticket(c)


def fz(x):
    """南の床の高さ(外へゆるく下がる)。"""
    L, a = K()["floor_line"], abs(x)
    for (a0, z0), (a1, z1) in zip(L, L[1:]):
        if a <= a1:
            return z0 + (z1 - z0) * (max(a, a0) - a0) / (a1 - a0)
    return L[-1][1]


def _mb(s):
    return MB(None if s < 0 else Matrix.Diagonal((-1.0, 1.0, 1.0, 1.0)))


# ---- 帯 ----------------------------------------------------------------

def _corner(p, a, b, r, n=6):
    """折れ線の角 p を、両側 r のところから 2 次曲線で丸める。"""
    def to(q):
        L = math.dist(p, q)
        return (p[0] + (q[0] - p[0]) * r / L, p[1] + (q[1] - p[1]) * r / L)
    A, B = to(a), to(b)
    return [tuple((1 - t) ** 2 * A[i] + 2 * t * (1 - t) * p[i] + t * t * B[i] for i in (0, 1)) for t in (k / n for k in range(n + 1))]


def path(s=-1):
    """帯の外の線(南の世界座標): 南西の端 → 角 → 角 → メインの建物の手前。角は丸める。戻り値 (点, 角の点)"""
    th = K()["wall_t"]
    L = []
    for name in ("south", "south_c0", "east"):
        st, xf = layout.stand(name), layout.xf(name)
        d = layout.reach(st) + th
        a, b = xf @ Vector((-5.0, d, 0.0)), xf @ Vector((5.0, d, 0.0))
        L.append(((a.x, a.y), (b.x, b.y)))

    def inter(m, n):
        (x1, y1), (x2, y2), (x3, y3), (x4, y4) = *m, *n
        D = (x1 - x2) * (y3 - y4) - (y1 - y2) * (x3 - x4)
        p, q = x1 * y2 - y1 * x2, x3 * y4 - y3 * x4
        return ((p * (x3 - x4) - (x1 - x2) * q) / D, (p * (y3 - y4) - (y1 - y2) * q) / D)
    A, B = inter(L[0], L[1]), inter(L[1], L[2])
    P0 = (L[0][0][0], K()["west_end_y"])
    P3 = (K()["east_end_x"], L[2][0][1])
    P = [P0] + _corner(A, P0, B, 0.5) + _corner(B, A, P3, 0.4) + [P3]
    return P, A, B


def _normals(P):
    """点ごとの内向きの単位法線(角では二等分線、長さは面までの距離に合わせて伸ばす)。"""
    out = []
    for i in range(len(P)):
        ns = []
        for a, b in ((i - 1, i), (i, i + 1)):
            if a >= 0 and b < len(P):
                dx, dy = P[b][0] - P[a][0], P[b][1] - P[a][1]
                k = math.hypot(dx, dy)
                ns.append((-dy / k, dx / k))
        nx, ny = sum(n[0] for n in ns) / len(ns), sum(n[1] for n in ns) / len(ns)
        k2 = nx * nx + ny * ny
        out.append((nx / k2, ny / k2))
    return out


def _inward(P):
    N = _normals(P)
    # 内 = 原点の側
    return [(n[0], n[1]) if n[0] * -p[0] + n[1] * -p[1] > 0 else (-n[0], -n[1]) for n, p in zip(N, P)]


def _band(c, s):
    """上の縁の帯(写真 K03 と B_03 でメインの手前の切り口の形を読んだ): 上はわずかに外へ倒れ、下は丸く内へ回り込む。"""
    k = K()
    F = [tuple(q) for q in k["profile"]]                                  # (内へのずれ, z)
    P, A, B = path()
    N = _inward(P)
    skin, cop, j = M.get("concrete_band"), M.get("coping"), M.get("joint_dark")
    mb, sk = _mb(s), _mb(s)                                               # sk は丸くつながる外の面だけ(なめらかに見せる)
    Q = lambda i, o, z: (P[i][0] + N[i][0] * o, P[i][1] + N[i][1] * o, z)
    for i in range(len(P) - 1):
        for (o0, z0), (o1, z1) in zip(F, F[1:]):
            sk.face((Q(i, o0, z0), Q(i, o1, z1), Q(i + 1, o1, z1), Q(i + 1, o0, z0)), skin)
        o0, z0 = F[0]
        # 金属の笠(写真 SSs の寄り): 内へわずかに下がる幅 0.36 m の板と、その内の縁の折り返し。下に暗いすき間があり、内の壁の頭(z 10.90)へ続く
        mb.face((Q(i, o0, z0), Q(i + 1, o0, z0), Q(i + 1, 0.35, z0 - 0.055), Q(i, 0.35, z0 - 0.055)), M.get("coping_metal"))
        mb.face((Q(i, 0.35, z0 - 0.055), Q(i + 1, 0.35, z0 - 0.055), Q(i + 1, 0.35, z0 - 0.075), Q(i, 0.35, z0 - 0.075)), M.get("coping_metal"))
        mb.face((Q(i, 0.32, z0 - 0.07), Q(i + 1, 0.32, z0 - 0.07), Q(i + 1, 0.32, z0 - 0.16), Q(i, 0.32, z0 - 0.16)), M.get("joint_dark"))
        o1, z1 = F[-1]
        mb.face((Q(i, o1, z1), Q(i, o1, z1 + 1.2), Q(i + 1, o1, z1 + 1.2), Q(i + 1, o1, z1)), skin)
    for i in (0, len(P) - 1):                                             # 端のふた
        o1, z1 = F[-1]                                                    # 内の上の角は、席の端の壁の線より下で切る(写真 WS: 手前に出っ張りはない)
        if i == 0:                                                        # 西の端: 端の壁(|X| 90.98 まで)と 1 つの面(写真 K02)
            G = [(o, z) for (o, z) in F if o <= 1.1 + 1e-6]
            mb.face([Q(i, o, z) for (o, z) in G] + [Q(i, 1.1, F[0][1] - 0.075), Q(i, 0.35, F[0][1] - 0.06)], skin)
            continue
        mb.face([Q(i, o, z) for (o, z) in F] + [Q(i, o1, min(z1 + 1.2, F[0][1] - 0.75)), Q(i, 0.5, F[0][1])], skin)
    # 笠の上の避雷の線(写真 SSs の寄り): 2.45 m おきの、内へ少し倒れた細い棒と、2 本の線
    rod, wire = M.get("stainless"), M.get("aluminium")
    pts, acc = [], (P[0][1] + 40.0) % 2.45
    for i in range(len(P) - 1):
        L = math.dist(P[i], P[i + 1])
        while acc < L:
            t = acc / L
            pts.append([(P[i][k] + (P[i + 1][k] - P[i][k]) * t, N[i][k] + (N[i + 1][k] - N[i][k]) * t) for k in (0, 1)])
            acc += 2.45
        acc -= L
    R = lambda q, o, z: (q[0][0] + q[0][1] * o, q[1][0] + q[1][1] * o, z)
    z0 = F[0][1]
    for q in pts:
        mb.cyl(R(q, 0.06, z0 - 0.02), R(q, 0.10, z0 + 0.10), 0.006, rod, n=6)
        mb.cyl(R(q, 0.06, z0 - 0.02), R(q, 0.06, z0 - 0.002), 0.030, rod, n=8, caps=True)
    for q, r in zip(pts, pts[1:]):
        for (o, z) in ((0.097, z0 + 0.09), (0.082, z0 + 0.045)):
            mb.cyl(R(q, o, z), R(r, o, z), 0.0022, wire, n=4)
    # 横の目地と、縦の目地(写真で読んだ位置)
    zj = k["joint_z"]
    oj = [o0 + (o1 - o0) * (z0 - zj) / (z0 - z1) for (o0, z0), (o1, z1) in zip(F, F[1:]) if z1 <= zj <= z0][0]
    for i in range(len(P) - 1):
        mb.face((Q(i, oj - 0.006, zj - 0.012), Q(i + 1, oj - 0.006, zj - 0.012), Q(i + 1, oj - 0.006, zj + 0.012), Q(i, oj - 0.006, zj + 0.012)), j)

    def vj(p, n, w=0.011):
        t = (-n[1] * w, n[0] * w)
        for (o0, z0), (o1, z1) in zip(F, F[1:]):
            a = lambda o, z, q: (p[0] + n[0] * (o - 0.006) + t[0] * q, p[1] + n[1] * (o - 0.006) + t[1] * q, z)
            mb.face((a(o0, z0, -1), a(o0, z0, 1), a(o1, z1, 1), a(o1, z1, -1)), j)
    x0 = P[0][0]
    y = k["joint_y0"]
    while y > -38.0:
        vj((x0, y), (1.0, 0.0))
        y -= k["joint_dy"]
    for y in k["joint_west"]:                                            # 角の手前は割りつけが変わる(写真 K03)
        vj((x0, y), (1.0, 0.0))
    L = math.dist(A, B)
    r2 = math.sqrt(0.5)
    for d in k["joint_corner"]:
        vj((A[0] + (B[0] - A[0]) * d / L, A[1] + (B[1] - A[1]) * d / L), (r2, r2))
    for x in k["joint_east"]:
        vj((x, P[-1][1]), (0.0, 1.0), 0.004)
    # 笠木の前の縁の濃い水切り(写真 K03 の拡大)と、帯の下半分の四角い点検口
    for i in range(len(P) - 1):
        mb.face((Q(i, -0.004, F[0][1] - 0.035), Q(i + 1, -0.004, F[0][1] - 0.035), Q(i + 1, -0.004, F[0][1] - 0.002), Q(i, -0.004, F[0][1] - 0.002)), M.get("dark_steel"))
    off = lambda z: [o0 + (o1 - o0) * (z0 - z) / (z0 - z1) for (o0, z0), (o1, z1) in zip(F, F[1:]) if z1 <= z <= z0][0]
    for (kind, v, zc) in k["hatch"]:
        if kind == "x":
            o, t, n = (x0, v), (0.0, 1.0), (1.0, 0.0)
        else:
            o, t, n = (A[0] + (B[0] - A[0]) * v / L, A[1] + (B[1] - A[1]) * v / L), ((B[0] - A[0]) / L, (B[1] - A[1]) / L), (r2, r2)
        w = 0.42
        q = lambda a, z, e: (o[0] + t[0] * a + n[0] * (off(z) - e), o[1] + t[1] * a + n[1] * (off(z) - e), z)
        za, zb = zc - 0.24, zc + 0.24
        mb.face((q(-w, za, 0.012), q(w, za, 0.012), q(w, zb, 0.012), q(-w, zb, 0.012)), skin)      # 帯と同じ色の板(写真 K03)
        for (a0, a1, z0, z1) in ((-w - 0.015, -w, za, zb), (w, w + 0.015, za, zb), (-w - 0.015, w + 0.015, zb, zb + 0.015), (-w - 0.015, w + 0.015, za - 0.015, za)):
            mb.face((q(a0, z0, 0.013), q(a1, z0, 0.013), q(a1, z1, 0.013), q(a0, z1, 0.013)), j)
    # 上の縁の小さなカメラ(白い丸い頭、写真 K02・K03)と、南東の角の濃い街灯
    w = M.get("white_paint")
    for (x, y) in ((x0 + 0.2, 24.5), (-86.4, -51.9)):
        mb.cyl((x, y, 10.93), (x, y, 11.36), 0.045, w, n=10)              # 太い支柱、斜めに見下ろす筒の頭 2 つ(写真 K02 の寄り)
        for (dx, dy, r) in ((-0.10, 0.03, 0.085), (0.05, -0.17, 0.075)):
            mb.cyl((x, y, 11.30), (x + dx, y + dy, 11.42), 0.03, w, n=8)
            mb.cyl((x + dx * 0.9, y + dy * 0.9, 11.36), (x + dx * 1.6, y + dy * 1.6, 11.56), r, w, n=16, caps=True)
    n = M.get("lamp_navy")
    x, y = -74.6, -62.8                                                  # 根もとは最上段の床(写真 EE): 広がった足、太い下の部分、細い上の部分
    # 写真 EE の拡大: まっすぐな柱、根もとの 0.36 m は裾広がり。柱の上に添えた細い腕が立ち上がって東へ曲がり、先に平たい灯り
    mb.cyl((x, y, 9.47), (x, y, 9.83), 0.135, n, n=16, r1=0.07)
    mb.cyl((x, y, 9.83), (x, y, 11.40), 0.062, n, n=16, caps=True)
    pts = [(x, y - 0.10, 11.10), (x, y - 0.17, 11.20), (x, y - 0.18, 11.33), (x, y - 0.22, 11.43), (x, y - 0.32, 11.48), (x, y - 1.02, 11.50)]
    for p, q in zip(pts, pts[1:]):
        mb.cyl(p, q, 0.022, n, n=8)
    for z in (11.18, 11.32):
        mb.cyl((x, y, z), (x, y - 0.18, z), 0.018, n, n=6)
    mb.box(x - 0.10, x + 0.10, y - 1.46, y - 1.02, 11.46, 11.54, n)
    mb.box(x - 0.08, x + 0.08, y - 1.43, y - 1.06, 11.45, 11.46, M.get("street_lens"))
    mb.box(-74.78, -74.50, -63.45, -63.165, 9.0, 10.66, M.get("concrete_light"))          # 東と南の後ろの壁の合わせ目のすき間をふさぐ
    mb.build("end_band_trim_" + ("s" if s < 0 else "n"), c)
    merge_by_distance(sk.build("end_band_" + ("s" if s < 0 else "n"), c, smooth=True))


# ---- 柱と梁 ------------------------------------------------------------

def col_list():
    """柱 [(前の面の中心, 内向きの単位ベクトル, 札, 五角形か)](南の座標)。角の 2 本は折れ目にそう五角形(写真 K03 の拡大)。"""
    k = K()
    out = []
    lab = {int(a): b for a, b in k["labels"]}
    for i in range(9):
        out.append(((k["col_x"], k["col_y0"] - k["col_dy"] * i), (1.0, 0.0), lab.get(i), False))
    c8, s8 = math.cos(math.pi / 8), math.sin(math.pi / 8)
    out.append((tuple(k["col_fold"]), (c8, s8), "S6", True))
    for (x, y, a) in k["col_diag"]:                                      # 斜めの所の 3 本は四角い柱(写真 K03。a は内向きの角度)
        out.append(((x, y), (math.cos(math.radians(a)), math.sin(math.radians(a))), None, False))
    for q in k["col_east"]:
        out.append((tuple(q), (0.0, 1.0), None, False))
    return out


def _corner_beam(mb, P, R, mat):
    """3 本目の柱の梁(写真 K03 の拡大)。下の面は幅 0.8 m、横の面は上の客席の段の裏(踏み面の 0.26 m 下)まで。"""
    st, inv = layout.stand("south_c0"), layout.xf("south_c0").inverted()
    T = layout.treads(st)
    for (b0, z0), (b1, z1) in zip(R, R[1:]):
        mb.face((P(-0.4, b0, z0), P(0.4, b0, z0), P(0.4, b1, z1), P(-0.4, b1, z1)), mat)
    zu = lambda b: [za + (zb - za) * (b - ba) / (bb - ba) for (ba, za), (bb, zb) in zip(R, R[1:]) if ba <= b <= bb][0]
    n = 160
    B = [R[0][0] + (R[-1][0] - R[0][0]) * i / n for i in range(n + 1)]
    for e in (-0.4, 0.4):
        for b0, b1 in zip(B, B[1:]):
            q = P(e, (b0 + b1) / 2, 0.0)
            d = (inv @ Vector((abs(q[0]) * -1.0, q[1], 0.0))).y
            top = [t["z"] for t in T if t["d0"] <= d < t["d1"]]
            top = min(top[0] - 0.02 if top else 9.0, 8.6 - 0.4643 * (b0 - 1.0))
            mb.face((P(e, b0, zu(b0)), P(e, b1, zu(b1)), P(e, b1, max(top, zu(b1))), P(e, b0, max(top, zu(b0)))), mat)


def _columns(c, s):
    k = K()
    w, d = k["col_w"] / 2, k["col_d"]
    conc, j = M.get("concrete_light"), M.get("joint_dark")
    mb = _mb(s)
    side = "s" if s < 0 else "n"
    for (p, n, lab, pent) in col_list():
        t = (-n[1], n[0])
        zb = -1.9 if pent or n != (1.0, 0.0) else fz(k["col_x"]) - 0.25
        P = lambda a, b, z: (p[0] + t[0] * a + n[0] * b, p[1] + t[1] * a + n[1] * b, z)
        dd = 1.0 if n == (0.0, 1.0) else d                              # 4 本目(メインの下)は奥行 1.0 m(写真 K03)
        ring = ((-w, 0.0), (w, 0.0), (w, dd), (-w, dd))
        if pent:
            q, D = 0.8, 0.8                                              # 幅 0.8 m の 2 つの面が南の面と斜めの面にそれぞれ平行。側面は各面に直角(写真 K03 の拡大)
            u, v = q * math.cos(math.pi / 8), q * math.sin(math.pi / 8)
            u2, v2 = u - D * math.sin(math.pi / 8), v + D * math.cos(math.pi / 8)
            ring = ((-u, v), (0.0, 0.0), (u, v), (u2, v2), (-u2, v2))
        corner = p == tuple(k["col_diag"][2][:2])                        # メインの手前の五角形の柱
        if corner:
            ring = tuple(((x - p[0]) * t[0] + (y - p[1]) * t[1], (x - p[0]) * n[0] + (y - p[1]) * n[1]) for (x, y) in k["col3_ring"])
        zt = k["col_top"]                                                # 帯の丸みに前の角が少し出る。上は平らに切る(写真 K02 の 9 本)
        mb.face([P(a, b, zt) for (a, b) in ring], conc)
        for (a0, b0), (a1, b1) in zip(ring, ring[1:] + ring[:1]):
            mb.face((P(a0, b0, zb), P(a1, b1, zb), P(a1, b1, zt), P(a0, b0, zt)), conc)
            for z in (() if n == (0.0, 1.0) else (6.83, 5.05)):
                q = lambda a, b, z: P(a * 1.006, b + (-0.003 if b < d / 2 else 0.003), z)
                mb.face((q(a0, b0, z - 0.008), q(a1, b1, z - 0.008), q(a1, b1, z + 0.008), q(a0, b0, z + 0.008)), j)
        # 段を受ける斜めの梁(写真 K02 の 5 本で読んだ下の線: 客席の傾きと平行に、柱の z 6.9 から下りる)
        mid = lab in ("S3", "S4") or abs(p[1] - (k["col_y0"] - k["col_dy"] * 4)) < 0.1
        R = [tuple(q) for q in k["raker_mid" if mid else "raker"]]       # 真ん中の 3 本は奥の紺の壁の手前で縦に切れる
        V = R + ([(4.95, 5.75), (d - 0.05, 7.9)] if mid else [(12.0, 2.2), (6.6, 4.9), (d - 0.05, 7.9)])   # 段の床の下で止める
        raw = M.get("concrete_step")                                     # 段の裏と同じ打ち放し(写真 K02: 梁と段の裏は同じ暗さ)
        if corner:                                                       # 背の高い梁: 横の面は客席の段の裏まで
            _corner_beam(mb, P, [tuple(q) for q in k["raker3"]], raw)
            continue
        if n == (0.0, 1.0):                                              # メインの下は奥が暗い(写真 K03)
            raw = M.get("concrete_deep")
        for e in (-0.4, 0.4):
            mb.face([P(e, b, z) for (b, z) in V][::(1 if e > 0 else -1)], raw)
        for (b0, z0), (b1, z1) in zip(R, R[1:]):
            mb.face((P(-0.4, b0, z0), P(0.4, b0, z0), P(0.4, b1, z1), P(-0.4, b1, z1)), raw)
        if mid:                                                          # 奥の切り口
            mb.face((P(-0.4, 4.95, 4.55), P(0.4, 4.95, 4.55), P(0.4, 4.95, 5.75), P(-0.4, 4.95, 5.75)), raw)
        for e in (-0.06, 0.06):                                          # 梁の下の細い照明(写真で白い線)
            (b0, z0), (b1, z1) = R[0], R[1]
            if mid:
                (b0, z0), (b1, z1) = R[1], R[-1]
            f = lambda q: P(e, b0 + (b1 - b0) * q, z0 + (z1 - z0) * q - 0.03)
            if e > 0:
                mb.bar(f(0.42 if mid else 0.62), f(0.92), 0.12, 0.05, M.get("aluminium"))
        if s < 0 and lab:                                               # 出入口の札(西を向く側の面、写真 K02)
            o = Vector(P(w + 0.006, d * 0.5, 5.43)) if not pent else Vector(P(0.626, (d + 0.25) / 2, 5.56))
            nn = (t[0], t[1], 0.0)
            if pent:                                                     # 札は西を向く側面(法線 +Y)
                nn = (0.0, 1.0, 0.0)
                o = Vector((*P((u + u2) / 2, (v + v2) / 2, 5.56)[:2], 5.56)) + Vector((0.0, 0.006, 0.0))
            text_obj("gate_" + lab, lab, 0.58, M.get("text_gate"), c, o, nn, extrude=0.004)
            text_obj("gate_w_" + lab, "GATE", 0.13, M.get("text_gate"), c, o + Vector((0, 0, 0.42)), nn, extrude=0.004)
    # メインの妻の壁の続き(写真 K03: 4 本目の柱の右は灰色の壁で、妻の壁との間に 6 cm の黒いすき間)
    mb.box(-62.9, -62.6, -62.86, -60.4, 4.3, 8.4, conc)
    mb.box(-62.78, -62.6, -62.96, -62.86, 4.3, 8.4, M.get("wall_dark"))
    # 柱の黒い小さな掲示板(K02 で 3 本目と 7 本目)
    x = k["col_x"]
    for i in (2, 6):
        y = k["col_y0"] - k["col_dy"] * i
        mb.box(x - 0.03, x, y - 0.24, y + 0.24, 1.28, 1.76, M.get("sign_black"))
        for (z, a, b) in ((1.6, -0.14, 0.12), (1.5, -0.17, 0.17), (1.42, -0.1, 0.1)):
            mb.box(x - 0.034, x - 0.03, y + a, y + b, z, z + 0.05, M.get("text_white"), bottom=False)
    # 上の口(S2・S5)の上の横の梁(写真 K02)と、柱の頭のカメラ
    xs, z0, z1 = k["spandrel"]
    for i in (1, 6):
        ya, yb = (k["col_y0"] - k["col_dy"] * q for q in (i, i + 1))
        if i == 6:
            ya, yb = (k["col_y0"] - k["col_dy"] * q for q in (6, 7))
        mb.box(xs, xs + 0.35, min(ya, yb) + 0.4, max(ya, yb) - 0.4, z0, z1 - 0.05, conc)
    y = k["col_y0"] - k["col_dy"] * 2 - 0.05
    mb.box(x - 0.22, x, y - 0.06, y + 0.06, 7.3, 7.42, M.get("white_paint"))
    mb.cyl((x - 0.22, y, 7.34), (x - 0.22, y, 7.14), 0.1, M.get("white_paint"), n=12, caps=True)
    mb.build("end_columns_" + side, c)


# ---- 奥の部屋 ----------------------------------------------------------

def _siding(mb, x, y0, y1, z0, z1, mat, pitch=0.3, joint=None):
    """横張りの板: 面と細い横の目地。−X を向く。"""
    mb.face(((x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)), mat)
    n = int((z1 - z0) / pitch + 0.5)
    for i in range(1, n):
        z = z0 + (z1 - z0) * i / n
        mb.face(((x - 0.003, y1, z - 0.006), (x - 0.003, y0, z - 0.006), (x - 0.003, y0, z + 0.006), (x - 0.003, y1, z + 0.006)), joint or M.get("siding_joint"))


def _under(x):
    """客席の段の裏の高さ(外へ |x| の所)。部屋の壁や天井が段を突き抜けないように使う。台(deck)の所はその床の裏。"""
    st = layout.stand("south")
    d = abs(x) - abs(st["wall"])
    z = [t["z"] for t in layout.treads(st) if t["d1"] > d - 0.9 and t["d0"] < d + 0.9]
    z = min(z) if z else 99.0
    if abs(x) < 80.6:
        z = min(z, 3.3)
    return z - 0.42


def _rooms(c, s):
    """奥の部屋(写真 K02): 西・真ん中・東の 3 棟、間の出入口、色の扉、真ん中のガラスの戸。"""
    k = K()
    x = k["room_x"]
    zf = k["floor"]
    grey, mid, light = M.get("siding_grey"), M.get("siding_mid"), M.get("siding_light")
    dark, roof = M.get("wall_dark"), M.get("concrete")
    mb = _mb(s)
    for (y0, y1, zt) in k["rooms"]:
        xb = x + 1.0
        while xb < -78.5 and _under(xb + 0.25) > zt + 0.1:
            xb += 0.25
        if zt > 4:                                                      # 真ん中の棟: 下から白・灰・濃い灰
            Z = [zf, 1.33, 2.4, 3.0, 3.56, zt - 0.02]                    # 写真 K02 の寄り: 色の変わる高さ
            for q, (za, zb) in enumerate(zip(Z, Z[1:])):
                _siding(mb, x, y0, y1, za, zb, M.get("siding_s%d" % q), pitch=0.15, joint=M.get("siding_sj%d" % q))
        else:
            _siding(mb, x, y0, y1, zf, zt, grey)
        mb.box(x - 0.04, xb, y0 - 0.05, y1 + 0.05, zt - 0.02, zt + 0.1, M.get("siding_joint"))
        for y in (y0, y1):
            mb.face(((x, y, zf), (xb, y, zf), (xb, y, zt), (x, y, zt)), M.get("concrete_light"))
            a = xb
            while a < -78.6:                                             # その奥は段の裏の高さで切る(写真 K02: 出入口の横の壁は奥まで明るいコンクリート)
                b = min(a + 0.5, -78.5)
                za, zb = min(zt, _under(a)), min(zt, _under(b))
                mb.face(((a, y, zf), (b, y, zf), (b, y, zb), (a, y, za)), M.get("concrete_light"))
                a = b
        mb.box(x - 0.05, x, y0, y1, zf, zf + 0.12, M.get("concrete_light"))
    # 部屋の奥と上の暗い壁(真ん中は上まで紺の壁)
    y0, y1, zt = k["rooms"][1]
    h = min(7.6, _under(x + 0.5))
    mb.face(((x + 0.5, y1, zt), (x + 0.5, y0, zt), (x + 0.5, y0, h), (x + 0.5, y1, h)), dark)
    xb = -78.5
    h = _under(xb)
    mb.face(((xb, 39.0, zf - 0.3), (xb, -52.0, zf - 0.3), (xb, -52.0, h), (xb, 39.0, h)), dark)
    # 扉
    for (y, w, h, mat) in k["doors"]:
        h -= zf                                                         # 表の値は上の端の Z
        mb.box(x - 0.03, x + 0.1, y - w / 2, y + w / 2, zf, zf + h, M.get(mat))
        if mat != "door_white":
            mb.box(x - 0.05, x - 0.03, y - w / 2 + 0.12, y + w / 2 - 0.12, zf + h - 0.42, zf + h - 0.14, M.get("text_white"))
        mb.box(x - 0.045, x - 0.03, y - w / 2 + 0.1, y - w / 2 + 0.14, zf + 0.9, zf + 1.15, M.get("aluminium"))
    # 扉の横の大きな白い人の絵(写真 K02: 高さ約 2 m)
    wh = M.get("white_paint")
    for (y, kind) in k["picto"]:
        f = lambda q: [(x - 0.008, y + a, b) for a, b in q]
        mb.face(f([(0.15 * math.cos(math.pi * i / 6), 2.12 + 0.15 * math.sin(math.pi * i / 6)) for i in range(12)]), wh)
        body = [(-0.12, 1.95), (0.12, 1.95), (0.3, 0.95), (-0.3, 0.95)] if kind == "w" else [(-0.24, 1.95), (0.24, 1.95), (0.22, 0.95), (-0.22, 0.95)]
        mb.face(f(body), wh)
        for a in (-0.1, 0.1):
            mb.face(f([(a - 0.075, 0.95), (a + 0.075, 0.95), (a + 0.065, 0.12), (a - 0.065, 0.12)]), wh)
    # ガラスの戸
    y0, y1, h = k["shop"]
    h -= zf
    mb.box(x - 0.02, x + 0.1, y0, y1, zf, zf + h, M.get("glass_dark"))
    for (t, w) in ((0.0, 0.03), (0.46, 0.022), (0.625, 0.03), (0.65, 0.018), (0.81, 0.022), (0.985, 0.03)):   # 縦の枠(写真 K02 の寄り。西の端から)
        y = y1 + (y0 - y1) * t
        mb.box(x - 0.05, x - 0.02, y - w, y + w, zf + 0.12, zf + h, M.get("grey_steel"))
    mb.box(x - 0.05, x - 0.02, y0, y1, zf + h - 0.05, zf + h, M.get("dark_steel"))
    mb.box(x - 0.05, x - 0.02, y0, y1, zf + 0.12, zf + 0.17, M.get("grey_steel"))
    # 出入口の黒い札の壁と丸い札(GATE S3・S4)
    for (y, zt) in k["panels"]:
        mb.box(x - 0.25, x + 0.1, y - 0.2, y + 0.2, zf, zt, M.get("sign_black"))
    mb.build("end_rooms_" + ("s" if s < 0 else "n"), c)
    if s < 0:
        for (y, _), t in zip(k["panels"], ("S3", "S4")):
            text_obj("gate_v_" + t, t, 0.19, M.get("text_white"), c, (x - 0.256, y, 2.12), (-1, 0, 0), up=(0, -1, 0), extrude=0.003, wide=1.45)   # 上から下へ読む向き。上に小さく GATE(写真 K02)
            text_obj("gate_vg_" + t, "GATE", 0.1, M.get("text_white"), c, (x - 0.256, y, 2.68), (-1, 0, 0), up=(0, -1, 0), extrude=0.003)
            m2 = MB()
            m2.cyl((x - 0.42, y - 0.3, 2.84), (x - 0.5, y - 0.3, 2.84), 0.25, M.get("sign_black"), n=24, caps=True)
            m2.box(x - 0.42, x, y - 0.32, y - 0.28, 2.82, 2.86, M.get("sign_black"))
            m2.build("gate_disc_" + t, c)
            text_obj("gate_d_" + t, t, 0.2, M.get("text_white"), c, (x - 0.505, y - 0.3, 2.84), (-1, 0, 0), extrude=0.003)


def _gate_stairs(c, s):
    """上の口(S2・S5)へ上る鉄の階段(写真 K02): 踊り場(z 2.6)から左右の下へ 1 本ずつ、奥の口へ 1 本。踊り場は丸い柱 1 本で受ける。"""
    k = K()
    st, hand = M.get("stair_steel"), M.get("grey_steel")
    zf, zl = k["floor"], k["landing_z"]
    x0, x1 = k["landing_x"]
    conc = M.get("concrete_light")
    st0 = layout.stand("south")
    G = [v for v in layout.voms(st0) if v["seg"] == 2]
    from .details import GATE
    zc = GATE[("south", 2)]["zback"]
    xt = st0["wall"] - G[0]["d1"]                                      # 口の床(z 3.7)の外の端
    mb = _mb(s)
    for yc in (20.85, -20.85):
        w = k["landing_w"]
        mb.box(x0, x1, yc - w, yc + w, zl - 0.06, zl, st)
        mb.box(x0, x0 + 0.08, yc - w, yc + w, zl - 0.43, zl + 0.02, st)
        for y in (yc - w, yc, yc + w - 0.08):
            mb.box(x0, x1, y, y + 0.08, zl - 0.3, zl, st)
        xm = (x0 + x1) / 2
        zf = fz(xm)
        mb.cyl((xm, yc, zf - 0.1), (xm, yc, zl - 0.25), 0.11, st, n=12)
        for sg in (-1, 1):
            stair_flight(mb, (xm, yc + sg * (w + k["flight_run"]), zf), (xm, yc + sg * w, zl), x1 - x0 - 0.15, st)
        n = int(2 * w / 0.12)
        for i in range(n + 1):                                          # 踊り場の前の手すり
            y = yc - w + 2 * w * i / n
            mb.box(x0 - 0.01, x0 + 0.01, y - 0.008, y + 0.008, zl, zl + 1.1, st, bottom=False)
        mb.box(x0 - 0.025, x0 + 0.025, yc - w, yc + w, zl + 1.08, zl + 1.13, st)
        n = max(2, int(round((zc - zl) / 0.166)))                        # 口へ上る段。両脇は濃い灰色の板の腰壁(写真 K02)
        for i in range(n):
            a = x1 + (xt - x1) * i / n
            b = x1 + (xt - x1) * (i + 1) / n
            z = zl + (zc - zl) * (i + 1) / n
            mb.box(a, b, yc - 1.2, yc + 1.2, z - 0.17, z, conc)
        for sg in (-1, 1):
            y = yc + sg * 1.24
            for e in (-0.03, 0.03):
                q = [(x1 - 0.1, y + e, zl - 0.35), (xt, y + e, zc - 0.35), (xt, y + e, zc + 1.15), (xt - 0.3, y + e, zc + 1.15), (x1 - 0.1, y + e, zl + 1.1)]
                mb.face(q if sg * e > 0 else q[::-1], st)
            mb.bar((x1 - 0.1, y - sg * 0.1, zl + 0.95), (xt, y - sg * 0.1, zc + 0.95), 0.04, 0.04, hand)
            u, v = sorted((yc + sg * w, yc + sg * 1.27))                 # 踊り場の奥の、階段の両脇の手すり
            m = int((v - u) / 0.12)
            for i in range(m + 1):
                yy = u + (v - u) * i / m
                mb.box(x1 - 0.01, x1 + 0.01, yy - 0.008, yy + 0.008, zl, zl + 1.1, st, bottom=False)
            mb.box(x1 - 0.02, x1 + 0.02, u, v, zl + 1.08, zl + 1.13, st)
    mb.build("end_gate_stairs_" + ("s" if s < 0 else "n"), c)


# ---- 床 ----------------------------------------------------------------

def _south_terrace(c):
    """南の床(空中写真と写真 K02): 外へゆるく下がる床、真ん中に幅 18.6 m の白い 4 段の階段、両脇の赤い花壇、両端の下り坂、西の枯れ草の三角。"""
    k = K()
    T = k["terrace"]
    pave, kerb, fl = M.get("paving_light"), M.get("concrete_light"), M.get("flowers_red")
    mb = MB(layout.stand_world("S"))                                    # 局所: u = Y、d = −X
    u0, u1 = T["u"]
    d1, zp = T["d1"], T["pave_z"]

    def slab(a, b, e0, e1):                                             # 床(下がり勾配)と前の切り口
        D = [e0] + [q for q, _ in k["floor_line"] if e0 < q < e1] + [e1]
        for p, q in zip(D, D[1:]):
            mb.face(((a, p, fz(p)), (b, p, fz(p)), (b, q, fz(q)), (a, q, fz(q))), pave)
        mb.face(((a, e1, -1.9), (a, e1, fz(e1)), (b, e1, fz(e1)), (b, e1, -1.9)), kerb)
    s0, s1 = T["steps"]
    b0, b1 = T["bed"]
    slab(s0, s1, 78.0, d1)
    for (a, b) in layout.subtract(u0, u1, [(s0, s1)]):
        slab(a, b, 78.0, b0)
    n, run = T["step_n"], T["step_run"]
    zt = fz(d1)
    white, jd = M.get("stair_white"), M.get("joint_dark")
    for i in range(1, n):                                               # 上から i 段目の踏み面
        z = zt + (zp - zt) * i / n
        e0, e1 = d1 + run * (i - 1), d1 + run * i
        mb.box(s0, s1, d1 - 0.02, e1, -1.9, z, white)
    for i in range(n):                                                  # 段の先の濃い線
        z, e = zt + (zp - zt) * i / n, d1 + run * i
        mb.box(s0, s1, e, e + 0.004, z - 0.05, z - 0.018, jd, bottom=False)
    alu = M.get("aluminium")
    e = d1 + run * (n - 1)
    for u in (s0 + 0.12, s1 - 0.12):                                    # 階段の端の手すり(写真 K02: 上で 1 度水平に、下は段の先で折れて下りる)
        P = [(u, 104.90, 0.10), (u, 104.90, 0.17), (u, 104.94, 0.235), (u, 105.00, 0.26), (u, 105.10, 0.245), (u, 106.02, -0.10), (u, 106.09, -0.145), (u, 106.12, -0.21)]
        for p, q in zip(P, P[1:]):
            mb.cyl(p, q, 0.021, alu, n=10)
        for (dd, za, zb) in ((104.90, 0.10, zt - 0.02), (105.33, 0.16, zt + (zp - zt) / n - 0.02), (106.12, -0.21, zp + (zt - zp) / n - 0.02)):
            mb.cyl((u, dd, zb), (u, dd, za), 0.019, alu, n=10)
    for (a, b) in layout.subtract(u0, u1, [(s0, s1)]):                  # 前の花壇
        flower_bed(mb, a, b, b0, b1, zp - 0.02, fz(b0) + 0.27, fl)
    for (a, b) in T["side_beds"]:
        # 横の花壇: 坂の側は坂の面まで葉が垂れる(写真 K02)
        from .exterior_parts import plant_poly
        e0, e2, z2 = T["ramp_d0"], T["ramp_d1"], T["ramp_z"]
        zr = lambda q: fz(e0) + (z2 - fz(e0)) * max(0.0, q - e0) / (e2 - e0)
        W = [(-T["side_d0"], a), (-T["side_d0"], b), (-b0 - 0.2, b), (-b0 - 0.2, a)]
        plant_poly(W, lambda x, y: zr(-x) + 0.02, lambda x, y: fz(-x) + 0.30 - zr(-x))
        q0, q1 = T["side_d0"] + 0.15, b1 - 0.35
        for y in (a + 0.18, b - 0.18):
            mb.face(((y, q0, zr(q0) - 0.1), (y, q1, zr(q1) - 0.1), (y, q1, fz(b0) - 0.05), (y, q0, fz(q0) - 0.02)), M.get("soil_dark"))
        mb.face(((a + 0.18, q0, fz(q0) - 0.02), (b - 0.18, q0, fz(q0) - 0.02), (b - 0.18, q1, fz(b0) - 0.05), (a + 0.18, q1, fz(b0) - 0.05)), M.get("soil_dark"))
    for (a, b) in T["ramps"]:
        e0, e2, z2 = T["ramp_d0"], T["ramp_d1"], T["ramp_z"]
        for p, q in ((78.0, 86.1), (86.1, 92.0), (92.0, e0)):
            mb.face(((a, p, fz(p)), (b, p, fz(p)), (b, q, fz(q)), (a, q, fz(q))), pave)
        mb.face(((a, e0, fz(e0)), (b, e0, fz(e0)), (b, e2, z2), (a, e2, z2)), pave)
        for u in (a, b):
            mb.face(((u, 78.0, -1.9), (u, e2, -1.9), (u, e2, z2), (u, e0, fz(e0)), (u, 78.0, fz(78.0))), kerb)
        mb.face(((a, e2, -1.9), (a, e2, z2), (b, e2, z2), (b, e2, -1.9)), kerb)
        mb.box(a, b, e2 + 0.005, e2 + 0.085, terrain.gz(-e2 - 0.04, (a + b) / 2) - 0.1, z2 + 0.006, M.get("line_ochre"))   # 坂の先の細い黄色の線(写真 K02)
    mb.build("south_terrace", c)
    _dry_bed(c)
    _sw_fence(c)
    _lids(c)


def _dry_bed(c):
    """南スタンドの西の端の外の、三角の植え込み(空中写真)。冬は赤茶に枯れた細い茎(写真 K02)、夏は緑。"""
    import random
    P = [(-80.4, 41.75), (-80.4, 41.2 + 0.6), (-98.0, 48.4), (-101.5, 49.8), (-104.6, 49.3), (-105.8, 47.2), (-105.9, 41.75)]
    zg = lambda x: -0.13 + (-1.2 + 0.13) * min(1.0, max(0.0, (-80.4 - x) / 25.4))
    lo = lambda x: 41.75
    hi = lambda x: 41.8 + (48.4 - 41.8) * (-80.4 - x) / 17.6 if x > -98.0 else 48.4 + (49.8 - 48.4) * (-98.0 - x) / 3.5 if x > -101.5 else 49.8 - 2.6 * ((-101.5 - x) / 4.4) ** 2
    for tag in ("winter", "summer"):
        mb = MB()
        rng = random.Random(5)
        q = [(x / 10.0) for x in range(-1059, -803, 6)]
        for a, b in zip(q, q[1:]):
            mb.face(((a, lo(a), zg(a) + 0.02), (b, lo(b), zg(b) + 0.02), (b, hi(b), zg(b) + 0.02), (a, hi(a), zg(a) + 0.02)), M.get("bed_soil"))
        for _ in range(15000):
            x = -105.8 + 25.0 * rng.random() ** 1.35
            y = lo(x) + 0.05 + (hi(x) - lo(x) - 0.1) * rng.random()
            h = rng.uniform(0.35, 0.72)
            a = rng.uniform(0, 6.283)
            l = rng.gauss(0, 0.13), rng.gauss(0, 0.13)
            w = rng.uniform(0.005, 0.011)
            dx, dy = w * math.cos(a), w * math.sin(a)
            z = zg(x)
            m = M.get(("dry_stem_a" if rng.random() < 0.6 else "dry_stem_b") if tag == "winter" else ("bush_green_a" if rng.random() < 0.6 else "bush_green_b"))
            mb.face(((x - dx, y - dy, z), (x + dx, y + dy, z), (x + l[0] + dx * 0.5, y + l[1] + dy * 0.5, z + h), (x + l[0] - dx * 0.5, y + l[1] - dy * 0.5, z + h)), m)
            for _k in range(2):                                         # 小枝
                t = rng.uniform(0.4, 0.95)
                b0 = (x + l[0] * t, y + l[1] * t, z + h * t)
                e = (b0[0] + rng.gauss(0, 0.09), b0[1] + rng.gauss(0, 0.09), b0[2] + rng.uniform(0.05, 0.16))
                mb.face((b0, (b0[0] + dx, b0[1] + dy, b0[2]), e), m)
        mb.build(tag + "_dry_bed", c)


def _sw_fence(c):
    """南スタンドの西の端と、バックスタンドの間をふさぐ柵(写真 K02): 灰色の羽板の板 0.95 m おき、背の高い板 1 枚、黒い幕を張った門。"""
    mb = MB()
    x = -80.6
    fr, lv, blk = M.get("fence_frame"), M.get("fence_louver"), M.get("screen_mesh")
    z0, z1 = -0.13, 1.18

    def panel(ya, yb, za, zb):
        mb.box(x - 0.03, x + 0.03, ya, ya + 0.07, za, zb, fr)
        mb.box(x - 0.03, x + 0.03, yb - 0.07, yb, za, zb, fr)
        for z in (za + 0.02, zb - 0.06):
            mb.box(x - 0.03, x + 0.03, ya, yb, z, z + 0.06, fr)
        n = int((zb - za - 0.16) / 0.06)
        for i in range(n):
            z = za + 0.09 + (zb - za - 0.16) * i / n
            mb.face(((x - 0.02, yb - 0.07, z), (x - 0.02, ya + 0.07, z), (x + 0.012, ya + 0.07, z + 0.055), (x + 0.012, yb - 0.07, z + 0.055)), lv)
    y = 41.95
    while y < 47.4:
        panel(y, y + 0.93, z0, z1)
        y += 0.97
    panel(41.45, 41.92, 0.28, 2.0)
    mb.box(x - 0.03, x + 0.03, 39.44, 39.5, -0.2, 2.0, fr)
    mb.box(x - 0.03, x + 0.03, 41.38, 41.45, -0.2, 2.02, fr)
    mb.box(x - 0.03, x + 0.03, 39.44, 41.45, 1.95, 2.0, fr)
    mb.box(x - 0.012, x + 0.012, 39.5, 41.38, 0.21, 1.95, blk)
    mb.build("sw_fence", c)


def _lids(c):
    """南の広場の点検口のふた(写真 K02 の 5 つ): 四角い明るい縁と丸い鉄のふた。手前の 1 つは丸い埋め戻しの跡。"""
    mb = MB()
    fr, lid, dk = M.get("lid_frame"), M.get("lid_iron"), M.get("joint_dark")
    for (x, y, w, r, a) in ((-138.4, 34.0, 0.0, 0.32, 0), (-132.4, 27.2, 0.95, 0.34, 8), (-134.5, 25.5, 1.2, 0.42, 6), (-126.4, 18.2, 0.96, 0.34, 0), (-130.0, 18.8, 1.03, 0.36, 4)):
        z = terrain.gz(x, y) + 0.006
        c1, s1 = math.cos(math.radians(a)), math.sin(math.radians(a))
        sx, sy = [(terrain.gz(x + 1.0 * p, y + 1.0 * q) - terrain.gz(x - 1.0 * p, y - 1.0 * q)) / 2 for p, q in ((1, 0), (0, 1))]
        P = lambda u, v, e: (x + u * c1 - v * s1, y + u * s1 + v * c1, z + e + (u * c1 - v * s1) * sx + (u * s1 + v * c1) * sy)
        ring = lambda q, e: [P(q * math.cos(math.pi * i / 18), q * math.sin(math.pi * i / 18), e) for i in range(36)]
        if w:
            h = w / 2
            mb.face([P(-h, -h, 0), P(h, -h, 0), P(h, h, 0), P(-h, h, 0)], fr)
            mb.face(ring(r + 0.02, 0.002), dk)
            mb.face(ring(r, 0.004), lid)
        else:
            mb.face(ring(r, 0.0), M.get("lid_patch"))
    mb.build("plaza_lids", c)


def _north_floor(c):
    """北の床(空中写真で X 116 に細い縁石。写真がないので高さは国土地理院の標高 −0.4 から)。"""
    mb = MB()
    zf = K()["floor"]
    pave, kerb = M.get("paving_light"), M.get("concrete_light")
    mb.box(78.0, 95.5, -47.0, 40.5, -1.8, zf, pave)
    for i in range(3):
        mb.box(95.5, 95.5 + 0.36 * (3 - i), -44.0, 39.0, -1.8, zf - 0.13 * (3 - i) + 0.0, pave)
    P = [(116.0, y) for y in range(-38, 41, 6)]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        za, zb = terrain.gz(x0, y0), terrain.gz(x1, y1)
        mb.bar((x0, y0, za + 0.05), (x1, y1, zb + 0.05), 0.3, 0.25, kerb)
    mb.build("north_floor", c)


# ---- 南の大階段とチケット売り場 ----------------------------------------

# 北東の曲がった坂。(東の壁の上の線 x, y), (西の壁の上の線 x, y), 東の壁の上の高さ。
# 平面は国土地理院の空中写真(高い所は 1 m につき +X 0.37・−Y 0.057 ずれて写るので戻した)、高さは X 75〜91 が写真 B03(±0.15 m)、その先は影の長さ(±0.4 m)
RAMP = [((114.75, -46.75), (106.75, -41.75), 0.30), ((113.7, -49.0), (106.0, -44.5), 0.65), ((110.5, -55.0), (103.5, -50.0), 1.35), ((106.7, -61.0), (100.5, -55.5), 2.35),
        ((103.0, -66.5), (98.3, -59.3), 3.20), ((99.0, -69.5), (96.0, -61.5), 3.70), ((95.0, -71.2), (93.5, -62.7), 4.05), ((90.0, -71.7), (89.5, -63.2), 4.36),
        ((82.5, -71.9), (82.5, -63.4), 4.80), ((74.2, -71.9), (74.2, -63.4), 5.36), ((71.6, -71.9), (71.6, -63.4), 5.52)]
RAMP_PARAPET = 1.11


def _north_ramp(c):
    """北東の角の外を回って、地面から 2 階のデッキ(Z 4.41)へ上がる幅 8.5 m の坂。両側は壁で、上の縁に笠木。坂の下はふさがっている。"""
    pav, conc, cop, j = M.get("ramp_deck"), M.get("concrete_light"), M.get("coping"), M.get("joint_dark")
    un = lambda p, z: (p[0] - 0.37 * (z + 1.0), p[1] + 0.057 * (z + 1.0))
    R = [(*un(a, z), *un(b, z), z) for (a, b, z) in RAMP]
    P = []
    for i in range(len(R) - 1):                                          # なめらかな曲線(Catmull–Rom)
        q = [R[max(0, i - 1)], R[i], R[i + 1], R[min(len(R) - 1, i + 2)]]
        for k in range(8):
            t = k / 8
            P.append(tuple(0.5 * (2 * q[1][m] + (q[2][m] - q[0][m]) * t + (2 * q[0][m] - 5 * q[1][m] + 4 * q[2][m] - q[3][m]) * t * t
                                  + (3 * q[1][m] - q[0][m] - 3 * q[2][m] + q[3][m]) * t ** 3) for m in range(5)))
    P.append(R[-1])
    P.append((62.9, P[-1][1], 62.9, P[-1][3], 5.52))
    mb = MB()
    t_ = 0.3
    W = []                                                               # 壁の内と外: (外 xy, 内 xy) × 2
    for i, p in enumerate(P):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]
        w = []
        for o, sg in ((0, 1.0), (2, -1.0)):
            dx, dy = b[o] - a[o], b[o + 1] - a[o + 1]
            k = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / k * sg, dx / k * sg                           # 坂の内へ向く法線
            if (p[2 - o] - p[o]) * nx + (p[3 - o] - p[o + 1]) * ny < 0:
                nx, ny = -nx, -ny
            w.append(((p[o], p[o + 1]), (p[o] + nx * t_, p[o + 1] + ny * t_)))
        W.append(w)
    zd = lambda p: p[4] - RAMP_PARAPET
    dist = [0.0, 0.0]
    for i in range(len(P) - 1):
        p, q = P[i], P[i + 1]
        (o0, i0), (o1, i1) = W[i]
        (O0, I0), (O1, I1) = W[i + 1]
        mb.face(((*i0, zd(p)), (*I0, zd(q)), (*I1, zd(q)), (*i1, zd(p))), pav)
        for s, ((o, n), (O, N)) in enumerate(((W[i][0], W[i + 1][0]), (W[i][1], W[i + 1][1]))):
            if s == 1 and i == len(P) - 2:                               # デッキの西は、スタンドの上の通路へつながる
                continue
            za, zb = min(-1.0, terrain.gz(*o)) - 0.6, min(-1.0, terrain.gz(*O)) - 0.6
            mb.face(((*o, za), (*O, zb), (*O, q[4]), (*o, p[4])), conc)
            mb.face(((*n, zd(p) - 0.05), (*N, zd(q) - 0.05), (*N, q[4]), (*n, p[4])), conc)
            mb.face(((*o, p[4]), (*O, q[4]), (*N, q[4]), (*n, p[4])), cop)
            L = math.hypot(O[0] - o[0], O[1] - o[1])                     # 目地 3 m おき
            if int((dist[s] + L) / 3.0) > int(dist[s] / 3.0):
                f = (3.0 * int((dist[s] + L) / 3.0) - dist[s]) / L
                x, y = o[0] + (O[0] - o[0]) * f, o[1] + (O[1] - o[1]) * f
                ux, uy = (O[0] - o[0]) / L, (O[1] - o[1]) / L
                nx, ny = o[0] - n[0], o[1] - n[1]
                e = 0.004 / t_
                a_, b_ = (x - ux * 0.007 + nx * e, y - uy * 0.007 + ny * e), (x + ux * 0.007 + nx * e, y + uy * 0.007 + ny * e)
                mb.face(((*a_, za), (*b_, za), (*b_, p[4] + (q[4] - p[4]) * f - 0.03), (*a_, p[4] + (q[4] - p[4]) * f - 0.03)), j)
            dist[s] += L
    for s in (0, 1):                                                     # 下の端
        o, n = W[0][s]
        mb.face(((*o, -1.6), (*n, -1.6), (*n, P[0][4]), (*o, P[0][4])), conc)
    alu = M.get("aluminium")                                             # 内側の手すり
    for s in (0, 1):
        for i in range(2, len(P) - 2, 2):
            pts = []
            for k in (i, i + 2):
                o, n = W[min(k, len(P) - 2)][s]
                pts.append((n[0] + (n[0] - o[0]) * 0.27, n[1] + (n[1] - o[1]) * 0.27, zd(P[min(k, len(P) - 2)]) + 0.85))
            mb.cyl(pts[0], pts[1], 0.02, alu, n=6)
    y = P[-1][1]                                                         # デッキの下の濃い灰色の板(写真 B03: X 63〜71.3、上の端 2.93 m)
    mb.box(62.9, 71.3, y - 0.012, y, -1.7, 2.93, M.get("panel_dark"))
    mb.build("north_ramp", c, auto_smooth_angle=30)


def _grand_stair(c):
    """南の大階段。寸法は写真 K03 の段の先の線・壁の上の線から解いた(dimensions.json の grand)。蹴上げに 1 枚の絵。"""
    G = K()["grand"]
    t = G["wall_t"]
    (xa, ya), (xb, yb) = G["wall_e_out"]
    yo = lambda x: ya if x > xa else ya + (yb - ya) * (x - xa) / (xb - xa)     # 東の壁の外の面
    ye = lambda x: yo(x) + t                                                  # 内の面
    (wa, va), (wb, vb) = G["wall_w_in"]
    yw = lambda x: va if x > wa else va + (vb - va) * (x - wa) / (wb - wa)     # 西の壁の内の面
    pav, conc, cop = M.get("paving_light"), M.get("stair_wall"), M.get("stair_wall")
    riser = M.get("stair_graphic")
    rise, run = G["rise"], G["run"]
    ct, st = math.cos(math.radians(G["theta"])), math.sin(math.radians(G["theta"]))
    mb = MB()
    zd = G["deck_z"]

    def ends(s):
        """段の線 s と、西・東の壁の内の面の交わり。"""
        out = []
        for f in (yw, ye):
            y = f(-85.0)
            for _ in range(12):
                y = f((s - y * st) / ct)
            out.append(((s - y * st) / ct, y))
        return out
    S = [G["s_top"]]                                                     # 段の先の s(下から)
    for f in (2, 1, 0):
        S += [S[-1] - run * (i + 1) for i in range(G["flights"][f] - 1)]
        if f:
            S.append(S[-1] - run - G["land"][f - 1])
    S = S[::-1]
    n = len(S)
    Z = [zd - rise * (n - 1 - i) for i in range(n)]
    last = [sum(G["flights"][:i + 1]) - 1 for i in range(3)]             # 踊り場(と上のデッキ)の前の段
    for i, (s, z) in enumerate(zip(S, Z)):
        (wx, wy), (ex, ey) = ends(s)
        mb.face(((wx, wy, z - rise), (ex, ey, z - rise), (ex, ey, z), (wx, wy, z)), riser)
        o = 0.013
        mb.bar((wx + ct * o, wy + st * o, z - 0.005), (ex + ct * o, ey + st * o, z - 0.005), 0.034, 0.014, M.get("stair_nose"))
        if i < n - 1:
            (wx2, wy2), (ex2, ey2) = ends(S[i + 1])
            mb.face(((ex, ey, z), (ex2, ey2, z), (wx2, wy2, z), (wx, wy, z)), pav if i in last else M.get("stair_white"))
    # デッキと、段の下から壁の下の端までの明るい舗装(ゆるい坂)
    (wx, wy), (ex, ey) = ends(S[-1])
    D = [(ex, ey), (-72.4, ya + t), (-72.4, va), (wx, wy)]
    mb.face([(x, y, zd) for (x, y) in D], pav)
    mb.face([(x, y, zd - 0.4) for (x, y) in D[::-1]], conc)
    mb.box(-72.4, -62.6, ya + 0.15, -61.4, zd - 0.4, zd, pav)
    xf = G["foot"][0]
    (wx, wy), (ex, ey) = ends(S[0])
    A, B = G["apron"]                                                    # 段の先の白い帯の端(空中写真の細い線)。その先は明るい舗装
    A, B = (A, yw(A) + 0.02), (B, ye(B) - 0.02)
    u = lambda p, e: (p[0] - ct * e, p[1] - st * e)
    terrain.drape(mb, [(wx, wy + 0.02), A, B, (ex, ey - 0.02)], 0.018, M.get("asphalt"))
    terrain.drape(mb, [A, u(A, 0.05), u(B, 0.05), B], 0.018, M.get("joint_dark"))
    terrain.drape(mb, [u(A, 0.05), (xf, yw(xf) + t), (xf, ye(xf) - t), u(B, 0.05)], 0.018, M.get("asphalt"))

    def wall(P, fy, o):
        """fy(x) が内の面の Y、o が厚さの向き(±t)。上の線 P は写真で読んだもの。"""
        for (xp, zp), (xq, zq) in zip(P, P[1:]):
            a, b = (xp, fy(xp)), (xq, fy(xq))
            for e in (0.0, o):
                mb.face(((a[0], a[1] + e, -1.9), (b[0], b[1] + e, -1.9), (b[0], b[1] + e, zq), (a[0], a[1] + e, zp)), conc)
            mb.face(((a[0], a[1], zp), (b[0], b[1], zq), (b[0], b[1] + o, zq), (a[0], a[1] + o, zp)), cop)
        for (xp, zp) in (P[0], P[-1]):
            y = fy(xp)
            mb.face(((xp, y, -1.9), (xp, y + o, -1.9), (xp, y + o, zp), (xp, y, zp)), conc)
    E, W = [tuple(q) for q in G["wall_e"]], [tuple(q) for q in G["wall_w"]]
    wall(E, ye, -t)
    wall(W, yw, t)
    j = M.get("joint_dark")
    top = lambda P, x: [za + (zb - za) * (x - xp) / (xq - xp) for (xp, za), (xq, zb) in zip(P, P[1:]) if xp <= x <= xq][0]
    soft = M.get("joint_soft")
    for (P, fy, o) in ((E, yo, -0.003), (E, ye, 0.004), (W, yw, -0.004), (W, lambda x: yw(x) + t, 0.004)):
        pitch = 2.4 if P is E else G["joint_w"][1]
        xx = P[0][0] + 2.4 if P is E else G["joint_w"][0] - pitch * int((G["joint_w"][0] - P[0][0]) / pitch)
        while xx < P[-1][0] - 0.5:
            y = fy(xx)
            mb.box(xx - (0.003 if P is E else 0.006), xx + (0.003 if P is E else 0.006), min(y, y + o), max(y, y + o), -1.9, top(P, xx) - 0.03, soft if P is E else j, bottom=False)
            xx += pitch
    # デッキの東の壁(メインの角の柱まで)。外の面に、濃い灰色の三角・白い縦の樋・少し暗い板(写真 K03)
    mb.box(xa, -62.8, ya, ya + t, -1.9, 5.56, conc)
    mb.box(xa, -62.8, ya, ya + t, 5.56, 5.60, cop)
    T = [tuple(q) for q in G["tri"]]
    mb.face([(x, yo(x) - 0.006, z) for (x, z) in (T[0], (xa, T[0][1]), T[1])], M.get("panel_tri"))
    mb.face([(x, ya - 0.006, z) for (x, z) in ((xa, T[0][1]), T[3], T[2], T[1])], M.get("panel_tri"))
    x0, x1 = G["pipe"]
    mb.box(x0, x1, ya - 0.10, ya, -1.6, 5.58, M.get("pipe_white"))
    # 段の傾きにそう細い溝(写真 K03): デッキの壁の横の目地の端から、壁の外の面を斜めに下る
    Gv = [tuple(q) for q in G["groove"]]
    for (xp, zp), (xq, zq) in zip(Gv, Gv[1:]):
        mb.face(((xp, yo(xp) - 0.004, zp - 0.009), (xq, yo(xq) - 0.004, zq - 0.009), (xq, yo(xq) - 0.004, zq + 0.009), (xp, yo(xp) - 0.004, zp + 0.009)), j)
    x0, x1, z0, z1 = G["panel"]
    mb.box(x0, x1, ya - 0.012, ya, -1.6, z1, M.get("panel_mid"))
    xx = -71.47
    while xx < -63.0:                                                    # 目地(写真 B_03 で X −69.23・−66.99)
        mb.box(xx - 0.003, xx + 0.003, ya - 0.003, ya, z1, 5.55, soft, bottom=False)
        xx += 2.24
    mb.box(-72.9, -62.8, ya - 0.004, ya, 4.30, 4.312, j, bottom=False)
    mb.box(-63.1, -62.8, ya - 0.010, ya, -1.6, 2.82, M.get("panel_dark"))
    # 手すり: 両脇の壁の内の面。段の先から 0.88 m。踊り場では水平に折れ、両端は壁へ戻る。その下に細い目地(段の先から 0.30 m)
    alu = M.get("aluminium")
    for k, o in ((0, -0.08), (1, 0.08)):
        E = [ends(s)[k] for s in S]
        A, B = [], []
        i0 = 0
        for f, m in enumerate(G["flights"]):
            for i in (i0, i0 + m - 1):
                A.append((*E[i], Z[i] + 0.88))
                B.append((*E[i], Z[i] + 0.30))
            i0 += m
        fy = (yw, ye)[k]
        x0 = A[0][0] - 0.3
        A = [(x0, fy(x0), A[0][2] - 0.10)] + A + [(A[-1][0] + 2.3, fy(A[-1][0] + 2.3), A[-1][2])]
        B = [(E[0][0] - 1.2, fy(E[0][0] - 1.2), B[0][2] - 0.40)] + B + [(B[-1][0] + 2.3, fy(B[-1][0] + 2.3), B[-1][2])]
        for p, q in zip(A, A[1:]):
            mb.cyl((p[0], p[1] + o, p[2]), (q[0], q[1] + o, q[2]), 0.02, alu, n=8)
            L = math.dist(p, q)
            m = max(1, round(L / 1.25))
            for i in range(m):
                h = (i + 0.5) / m
                r = [p[w] + (q[w] - p[w]) * h for w in (0, 1, 2)]
                mb.cyl((r[0], r[1] + o, r[2] - 0.015), (r[0], r[1], r[2] - 0.075), 0.009, alu, n=5)
        for p in (A[0], A[-1]):
            mb.cyl((p[0], p[1] + o, p[2]), (p[0], p[1], p[2]), 0.02, alu, n=8)
        d = 0.004 if o > 0 else -0.004
        for p, q in zip(B, B[1:]):
            mb.face(((p[0], p[1] + d, p[2] - 0.009), (q[0], q[1] + d, q[2] - 0.009), (q[0], q[1] + d, q[2] + 0.009), (p[0], p[1] + d, p[2] + 0.009)), j)
    mb.build("grand_stair", c)

    # 足もとの花壇 2 つと、間の手すりつきの坂(写真 K03、空中写真)
    fb = MB()
    fl, kerb = M.get("flowers_red"), M.get("concrete_light")
    for name, h in (("bed_back", 0.42), ("bed_front", 0.45)):
        P = [tuple(q) for q in G[name]]
        zs = [terrain.gz(*q) for q in P]
        n = len(P)
        cx, cy = sum(p[0] for p in P) / n, sum(p[1] for p in P) / n
        for a, b in zip(range(n), [*range(1, n), 0]):
            fb.bar((*P[a], zs[a] + 0.03), (*P[b], zs[b] + 0.03), 0.15, 0.22, kerb)
        from .exterior_parts import plant_poly
        plant_poly(P, lambda x, y: terrain.gz(x, y) + 0.02, h)
        terrain.drape(fb, P if _ccw(P) else P[::-1], 0.03, M.get("soil_dark"))
    Q = G["steps"]
    (x0, x1), (zu, zl) = Q["x"], Q["z"]
    Y = Q["y"]
    fb.box(x0 - 0.9, x1 + 0.1, Y[0], -75.95, zu - 0.5, zu, pav, bottom=False)              # 上の舗装
    zz = zu
    for i, y in enumerate(Y):
        zz -= (zu - zl) / 3
        fb.box(x0, x1, Y[i + 1] if i < 2 else -79.3, y, zz - 0.4, zz, pav, bottom=False)
    for (xk, ys) in ((x0 - 0.10, -76.35), (x1 + 0.10, -76.05)):                            # 両わきの低い縁(段にそって下がる)
        P = [(ys, zu + 0.12), (-76.95, zu + 0.12), (-78.15, zl + 0.14), (-79.35, zl + 0.14)]
        for (ya_, za), (yb_, zb) in zip(P, P[1:]):
            for xx in (xk - 0.10, xk + 0.10):
                fb.face(((xx, ya_, za - 0.6), (xx, yb_, zb - 0.6), (xx, yb_, zb), (xx, ya_, za)), kerb)
            fb.face(((xk - 0.10, ya_, za), (xk - 0.10, yb_, zb), (xk + 0.10, yb_, zb), (xk + 0.10, ya_, za)), kerb)
        for (y, z) in (P[0], P[-1]):
            fb.face(((xk - 0.10, y, z - 0.6), (xk + 0.10, y, z - 0.6), (xk + 0.10, y, z), (xk - 0.10, y, z)), kerb)
    for xr in Q["rail_x"]:
        P = [(xr, y, z) for (y, z) in Q["rail"]]
        for p, q in zip(P, P[1:]):
            fb.cyl(p, q, 0.024, alu, n=12)
        for y in Q["posts"]:
            z = [za + (zb - za) * (y - ya_) / (yb_ - ya_) for (ya_, za), (yb_, zb) in zip(Q["rail"], Q["rail"][1:]) if yb_ <= y <= ya_][0]
            fb.cyl((xr, y, zl - 0.1), (xr, y, z), 0.019, alu, n=10)
    lamp = M.get("lamp_navy")
    for (x, y, zt, sg) in G["lamps"]:                                     # 街灯: 丸い柱(径 8.6 cm、下 2.4 m は太い)と、横へ出る平たい頭(写真 K03 の拡大)
        z = terrain.gz(x, y)
        fb.cyl((x, y, z), (x, y, zt), 0.043, lamp, n=16, caps=True)
        fb.cyl((x, y, z), (x, y, 0.72), 0.058, lamp, n=16, caps=True)
        fb.bar((x, y, zt - 0.05), (x, y + sg * 0.17, zt - 0.05), 0.045, 0.04, lamp)
        head = M.get("lamp_head")
        R = []
        for (o, w, zu, zm, zd) in ((0.15, 0.05, -0.035, -0.06, -0.085), (0.21, 0.10, -0.005, -0.06, -0.105), (0.42, 0.11, 0.0, -0.065, -0.105), (0.62, 0.02, -0.075, -0.09, -0.10)):
            yy = y + sg * o
            R.append([(x - w, yy, zt + zm), (x - w * 0.55, yy, zt + zu), (x + w * 0.55, yy, zt + zu), (x + w, yy, zt + zm), (x + w * 0.8, yy, zt + zd), (x - w * 0.8, yy, zt + zd)])
        for p, q in zip(R, R[1:]):
            for i in range(6):
                k = (i + 1) % 6
                fb.face((p[i], p[k], q[k], q[i]), head)
        fb.face(R[0], head)
        fb.face(R[-1][::-1], head)
        ya_, yb_ = sorted((y + sg * 0.24, y + sg * 0.46))
        fb.box(x - 0.07, x + 0.07, ya_, yb_, zt - 0.112, zt - 0.10, M.get("street_lens"))
    fb.build("grand_stair_beds", c)


def _ccw(P):
    return sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(P, P[1:] + P[:1])) > 0


def _ticket(c):
    """チケット売り場(写真 K03、空中写真): 大階段の斜めの東の壁につく、くさび形の平屋。前の白い帯は壁から離れて東へ延びる。"""
    G = K()["grand"]
    k = K()["ticket"]
    a, b = (tuple(q) for q in k["front"])
    L = math.dist(a, b)
    t = ((b[0] - a[0]) / L, (b[1] - a[1]) / L)
    n = (t[1], -t[0])                                                   # 外向き(−Y)
    (xa, ya), (xb, yb) = G["wall_e_out"]
    ye = lambda x: ya if x > xa else ya + (yb - ya) * (x - xa) / (xb - xa)
    zg = -1.75
    z0, z1, zr = k["fascia"]
    white, dark, wall = M.get("white_paint"), M.get("dark_steel"), M.get("siding_light")
    mb = MB()
    P = lambda s, o, z: (a[0] + t[0] * s + n[0] * o, a[1] + t[1] * s + n[1] * o, z)

    def slab(s0, s1, o, za, zb, mat):
        """前の線から o 引っ込んだ面を前の面として、大階段の壁までの台形の板。"""
        while P(s0, o, 0)[1] > ye(P(s0, o, 0)[0]) and s0 < s1:           # 大階段の壁の中から始めない(前の面が斜めに出て窓を隠すため)
            s0 += 0.05
        p, q = P(s0, o, 0), P(s1, o, 0)
        r = [(p[0], min(p[1], ye(p[0]))), (q[0], q[1]), (q[0], ye(q[0])), (p[0], ye(p[0]))]
        for u, v in zip(r, r[1:] + r[:1]):
            if math.dist(u, v) > 1e-4:
                mb.face(((*u, za), (*v, za), (*v, zb), (*u, zb)), mat)
        mb.face([(*u, zb) for u in r], mat)
        mb.face([(*u, za) for u in r[::-1]], mat)

    def block(s0, s1, o0, o1, za, zb, mat):
        r = ((s0, o0), (s1, o0), (s1, o1), (s0, o1))
        for (p, q) in zip(r, r[1:] + r[:1]):
            mb.face((P(*p, za), P(*q, za), P(*q, zb), P(*p, zb)), mat)
        mb.face([P(*p, zb) for p in r], mat)
        mb.face([P(*p, za) for p in r[::-1]], mat)
    slab(0.0, L, 0.0, z0, z1, white)
    slab(0.0, L, -0.02, z1, z1 + 0.03, dark)
    slab(0.3, L - 1.05, -0.12, z1 + 0.03, zr - 0.05, dark)
    slab(0.3, L - 1.05, -0.08, zr - 0.05, zr, M.get("siding_dark"))
    o = -k["set"]
    slab(0.6, k["end_s"], o, zg, z0, wall)
    w0, w1 = k["window_s"]
    za, zb = k["window_z"]
    alu = M.get("aluminium")
    block(w0, w1, o, o + 0.02, za, zb, M.get("ticket_glass"))
    for s_ in (w0, k["mullion_s"], w1):
        block(s_ - 0.025, s_ + 0.025, o, o + 0.05, za, zb, alu)
    block(w0, w1, o, o + 0.05, zb - 0.045, zb, alu)
    block(w0 - 0.05, w1 + 0.25, o, o + 0.30, za - 0.06, za, white)                        # 台
    block(w0 - 0.05, w0 + 1.45, o, o + 0.06, za - 0.40, za - 0.06, M.get("siding_mid"))
    d0, d1 = k["door_s"]
    block(d0, d1, o, o + 0.02, zg, z0 - 0.04, M.get("panel_dark"))
    block(d1, d1 + 0.18, o, o + 0.05, zg, z0 - 0.04, alu)
    g0, g1 = k["glass_s"]
    block(g0, g1, o, o + 0.03, zg, z0 - 0.04, M.get("siding_mid"))
    block(k["end_s"], L - 0.3, o - 1.2, o - 1.15, zg, z0, M.get("panel_dark"))             # 端の奥の暗い壁
    mb.build("ticket_office", c)
    zc = (z0 + z1) / 2
    nn = (n[0], n[1], 0.0)
    text_obj("sign_ticket", "TICKET & INFORMATION", 0.18, M.get("text_dark"), c, Vector(P(k["sign_s"], 0.012, zc)), nn, extrude=0.004, align="LEFT", max_width=2.6)
    m2 = MB()
    p = Vector(P(k["sign_s"] - 0.28, 0.006, zc))
    m2.cyl(p, p + Vector(nn) * 0.012, 0.14, M.get("sign_blue"), n=20, caps=True)
    m2.build("sign_ticket_i", c)
    text_obj("sign_ticket_it", "i", 0.17, M.get("text_white"), c, p + Vector(nn) * 0.014, nn, extrude=0.002)
