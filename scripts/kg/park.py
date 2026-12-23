"""公園の中の遠くの大きな建物: 熊谷ドーム(白い膜の楕円の屋根)と、陸上競技場(すり鉢の輪、膜の屋根 10 枚、トラック、投光塔 4 本)。

PLATEAU LOD1 は箱なので、平面は国土地理院の空中写真(z18、1 画素 0.48 m)、高さは写真 B_06 から。
ドームの頂点は Z 38.1 m(輪郭 15 点から逆算、±1 m。PLATEAU の最高点は 35.9 m)。投光塔 4 本は空中写真の根もとと写真 B_06 の向きが 2 m 以内で一致し、頭の高さは 48.4 m(写真 K01 と同じ)。
"""
import math

from . import materials as M, terrain
from .util import MB, coll

DOME = dict(c=(-269.9, -626.4), a=128.0, b=70.6, rot=-4.0, z0=11.3, z1=40.1, p=0.90)      # 高さは地面(−2.0)から
MEMB = dict(c=(-315.0, -621.8), a=93.6, b=54.8, rot=-5.0)                                 # 白い膜の楕円(南の端はドームの縁で切れる)
TOWERS = [(-458.0, -691.0), (-536.0, -838.0), (-695.0, -763.0), (-632.0, -612.0)]
# 陸上競技場の平面(空中写真 refs/map_ath を 1500 画素にした絵の画素。1 m = 5 画素、(750, 750) = X −582 / Y −728)
ATH_OUT = [(640, 165), (750, 152), (850, 160), (940, 180), (1030, 215), (1100, 250), (1160, 300), (1210, 365), (1245, 440), (1262, 520), (1265, 600), (1250, 690), (1225, 790), (1180, 890),
           (1120, 1000), (1055, 1110), (980, 1200), (890, 1270), (800, 1310), (700, 1325), (600, 1310), (500, 1270), (410, 1210), (330, 1120), (260, 1020), (215, 920), (200, 830), (202, 740),
           (220, 640), (255, 530), (300, 440), (360, 360), (430, 285), (500, 220), (570, 185)]
ATH_IN = [(760, 260), (860, 262), (940, 285), (1020, 335), (1080, 390), (1140, 465), (1160, 530), (1165, 620), (1145, 710), (1110, 810), (1060, 910), (1000, 1010), (930, 1100), (850, 1165),
          (780, 1195), (700, 1195), (600, 1180), (500, 1130), (420, 1060), (365, 980), (352, 900), (352, 800), (365, 700), (400, 600), (440, 520), (490, 440), (540, 380), (600, 330), (690, 280)]
ROOF_OUT = [(497, 212), (432, 275), (390, 335), (350, 395), (318, 440), (292, 495), (268, 545), (243, 600), (222, 670), (212, 755), (210, 850)]
ROOF_IN = [(585, 330), (532, 382), (492, 435), (460, 485), (432, 540), (410, 590), (392, 640), (376, 695), (360, 750), (350, 800), (345, 850)]
# city.json・plateau_buildings.json の中の、ここで作り直した建物(平面の真ん中)
SKIP = [(-541.0, -654.0), (-578.0, -725.0), (-270.5, -628.0)]


def skip(cx, cy, area):
    return area > 3000 and any(math.hypot(cx - x, cy - y) < 40 for x, y in SKIP)


def _dome(c):
    D = DOME
    (x0, y0), a, b = D["c"], D["a"], D["b"]
    r = math.radians(D["rot"]); ca, sa = math.cos(r), math.sin(r)
    g = terrain.gz(x0, y0)
    skin, wall, glass, white = M.get("dome_skin"), M.get("concrete_light"), M.get("glass_dark"), M.get("white_steel")
    n, m = 120, 22

    def E(t, k, z, da=0.0):
        u, v = (a * k + da) * math.cos(t), (b * k + da) * math.sin(t)
        return (x0 + u * ca - v * sa, y0 + u * sa + v * ca, z)
    H = lambda k: g + D["z0"] + (D["z1"] - D["z0"]) * max(0.0, 1 - k * k) ** D["p"]
    P = lambda i, k: E(2 * math.pi * i / n, k, H(k))
    rs = [math.sin(math.pi / 2 * j / m) for j in range(m + 1)]
    mb = MB()
    for j in range(m):
        for i in range(n):
            q = [P(i, rs[j]), P(i, rs[j + 1]), P(i + 1, rs[j + 1]), P(i + 1, rs[j])]
            mb.face(q[1:] if j == 0 else q, skin)
    mb.build("kg_dome", c, smooth=True)
    mb = MB()
    ze = g + D["z0"]
    for i in range(n):
        t, q = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        mb.bar(E(t, 1.0, ze), E(q, 1.0, ze), 0.9, 1.0, white)
        mb.face((E(t, 1.0, ze - 0.5), E(q, 1.0, ze - 0.5), E(q, 1.0, ze - 0.4, -3.5), E(t, 1.0, ze - 0.4, -3.5)), M.get("concrete_dark"))
        mb.face((E(t, 1.0, g, -3.5), E(q, 1.0, g, -3.5), E(q, 1.0, ze - 0.4, -3.5), E(t, 1.0, ze - 0.4, -3.5)), glass if i % 4 in (1, 2) else wall)
        if i % 3 == 0 and math.cos(t) < 0.75:                       # 縁を支える白い斜めの柱(空中写真の 20 本ほどの影)
            mb.cyl(E(t, 1.0, g, 6.0), E(t, 1.0, ze - 0.3), 0.32, white, n=8)
    # 天窓 4 枚(膜の北の端のすぐ上、空中写真と写真 B_06)
    dark = M.get("glass_dark")
    for (px, py) in ((665, 471), (709, 474), (808, 481), (856, 490)):
        X, Y = -270.5 + (750 - py) / 5.0 - 4.5, -628.0 + (750 - px) / 5.0
        u = (X - x0) * ca + (Y - y0) * sa; v = -(X - x0) * sa + (Y - y0) * ca
        Q = []
        for du, dv in ((-3.2, -4.0), (3.2, -4.0), (3.2, 4.0), (-3.2, 4.0)):
            uu, vv = u + du, v + dv
            Q.append((x0 + uu * ca - vv * sa, y0 + uu * sa + vv * ca, H(math.hypot(uu / a, vv / b)) + 0.45))
        mb.face(Q, dark)
        for p, q in zip(Q, Q[1:] + Q[:1]):
            mb.bar(p, q, 0.35, 0.9, M.get("panel_side"))
    mb.build("kg_dome_wall", c)
    # 北を囲む弧の建物(屋上が広場の 2 階建て。高さは影から 6.5 m)
    mb = MB()
    D2 = lambda p: (-270.5 + (750 - p[1]) / 5.0 - 0.8, -628.0 + (750 - p[0]) / 5.0)
    OUT = [(315, 500), (345, 415), (390, 330), (435, 255), (480, 195), (540, 125), (600, 75), (650, 38), (700, 12), (755, -5), (800, -10), (850, -4), (900, 10), (955, 36), (1010, 74), (1050, 108), (1085, 150), (1120, 208), (1148, 300)]
    INN = [(368, 512), (400, 440), (438, 372), (480, 305), (520, 248), (562, 198), (605, 158), (648, 125), (695, 95), (750, 72), (800, 66), (850, 70), (895, 88), (935, 115), (970, 150), (1000, 190), (1025, 228), (1048, 262), (1062, 300)]
    con, deck = M.get("concrete"), M.get("ath_deck")
    A, B = [D2(p) for p in OUT], [D2(p) for p in INN]
    zt = g + 6.5
    for i, (p, q, u, v) in enumerate(zip(A, A[1:], B, B[1:])):
        mb.face(((*p, zt), (*u, zt), (*v, zt), (*q, zt)), deck)
        for k0, k1, m_ in ((0.0, 0.16, con), (0.16, 0.84, glass), (0.84, 1.0, con)):
            w = lambda k: (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
            mb.face(((*w(k0), g), (*w(k1), g), (*w(k1), zt - 1.6), (*w(k0), zt - 1.6)), m_)
        mb.face(((*p, zt - 1.6), (*q, zt - 1.6), (*q, zt + 1.1), (*p, zt + 1.1)), con)
        mb.face(((*u, g), (*v, g), (*v, zt + 1.1), (*u, zt + 1.1)), con)
    for u, v in ((A[0], B[0]), (A[-1], B[-1])):
        mb.face(((*u, g), (*v, g), (*v, zt + 1.1), (*u, zt + 1.1)), con)
    for (px, py, w, h, z) in ((620, 85, 13, 7, 3.0), (1085, 240, 7, 9, 3.2), (1000, 130, 6, 22, 2.6)):      # 屋上の小さな箱
        X, Y = D2((px, py)); mb.box(X - h / 2, X + h / 2, Y - w / 2, Y + w / 2, zt, zt + z, con)
    mb.build("kg_dome_wing", c)


def paved(x, y):
    """ドームと陸上競技場のまわりの舗装の中か(木を立てない)。"""
    r = math.radians(DOME["rot"]); dx, dy = x - DOME["c"][0], y - DOME["c"][1]
    u, v = dx * math.cos(r) + dy * math.sin(r), -dx * math.sin(r) + dy * math.cos(r)
    if (u / (DOME["a"] + 14)) ** 2 + (v / (DOME["b"] + 14)) ** 2 < 1.0:
        return True
    from .surround import _inside
    return _inside((x, y), [p for p in _ring(18.0)])


def _ring(d):
    """陸上競技場の外の縁から d m 外の輪。"""
    c0 = _px((735, 740))
    return [(c0[0] + (x - c0[0]) * (1 + d / math.dist((x, y), c0)), c0[1] + (y - c0[1]) * (1 + d / math.dist((x, y), c0))) for x, y in _polar([_px(p, 1.8) for p in ATH_OUT], c0, 72)]


def _paving(c):
    """まわりの舗装(空中写真): 競技場は縁から約 26 m、西の広場は 45 m。ドームは南の三日月形の広場。"""
    mb = MB()
    m = M.get("ath_deck")
    terrain.drape(mb, _ring(26.0), 0.011, m)
    r = math.radians(DOME["rot"])
    P = []
    for i in range(72):
        t = 2 * math.pi * i / 72
        k = 16.0 + 12.0 * max(0.0, -math.cos(t))
        u, v = (DOME["a"] + k) * math.cos(t), (DOME["b"] + k) * math.sin(t)
        P.append((DOME["c"][0] + u * math.cos(r) - v * math.sin(r), DOME["c"][1] + u * math.sin(r) + v * math.cos(r)))
    terrain.drape(mb, P, 0.011, m)
    mb.build("kg_park_paving", c)


def _px(p, lean=0.0):
    """空中写真の画素 → 座標。lean = 高い物が北へずれて写る分(m)。"""
    return (-582.0 + (750 - p[1]) / 5.0 - lean, -728.0 + (750 - p[0]) / 5.0)


def _polar(P, c0, n):
    """多角形を、中の点 c0 から見た角度 n 等分の半径の点に直す(外と内の縁を同じ角度で結ぶため)。"""
    A = sorted((math.atan2(y - c0[1], x - c0[0]) % (2 * math.pi), math.hypot(x - c0[0], y - c0[1])) for x, y in P)
    A = [(A[-1][0] - 2 * math.pi, A[-1][1])] + A + [(A[0][0] + 2 * math.pi, A[0][1])]
    out = []
    for i in range(n):
        t = 2 * math.pi * i / n
        for (t0, r0), (t1, r1) in zip(A, A[1:]):
            if t0 <= t <= t1:
                r = r0 + (r1 - r0) * (t - t0) / max(1e-9, t1 - t0)
                break
        out.append((c0[0] + r * math.cos(t), c0[1] + r * math.sin(t)))
    k = 2                                                            # 折れ線の角をならす
    return [tuple(sum(out[(i + j) % n][q] for j in range(-k, k + 1)) / (2 * k + 1) for q in (0, 1)) for i in range(n)]


def _stadium(c):
    """陸上競技場。平面は空中写真、屋根の縁 24.6 m・白い建物 13.4〜20.3 m は写真 B_06 から(±0.7 m)。屋根の内側の縁の高さと観覧席の勾配は推定。"""
    g = terrain.gz(-582.0, -728.0)
    n, c0 = 144, _px((735, 740))
    O, I = _polar([_px(p, 1.8) for p in ATH_OUT], c0, n), _polar([_px(p, 0.3) for p in ATH_IN], c0, n)
    main = math.atan2(*(lambda q: (q[1] - c0[1], q[0] - c0[0]))(_px((280, 540))))
    conc, dark = M.get("concrete_light"), M.get("concrete_dark")
    white, glass, st = M.get("white_steel"), M.get("glass_dark"), M.get("ath_steel")
    top = lambda t: 13.4 + 1.2 * math.cos(t - main)                  # メインの側が高い(写真 K01 と B_06 の縁)
    mix = lambda i, k: (O[i][0] + (I[i][0] - O[i][0]) * k, O[i][1] + (I[i][1] - O[i][1]) * k)

    def seat(t):                                                    # 席の色(空中写真): 屋根の両わきは青、北は薄茶、東は緑、南は灰
        d = math.degrees(t) % 360
        for a0, a1, m in ((95, 172, "blue"), (0, 95, "blue"), (285, 360, "beige"), (205, 285, "green"), (172, 205, "beige")):
            if a0 <= d < a1:
                return M.get("ath_seat_" + m)
    mb = MB()
    for i in range(n):
        j = (i + 1) % n
        t = 2 * math.pi * (i + 0.5) / n
        z0, z1 = g + top(2 * math.pi * i / n), g + top(2 * math.pi * (i + 1) / n)
        V = lambda k, za, zb: ((*mix(i, k), za), (*mix(j, k), zb))
        a, b = V(0, g, g); c1, d1 = V(0, z0, z1)
        mb.face((a, b, d1, c1), dark if i % 6 in (2, 3) else conc)
        for (k0, k1, h0, h1, m) in ((0, 0.10, 0, 0, conc), (0.10, 0.10, 0, -1.2, conc), (0.10, 0.52, -1.2, None, seat(t)), (0.52, 0.58, None, None, conc), (0.58, 1.0, None, "in", seat(t))):
            H = lambda z, h: g + 7.6 if h is None else g + 2.2 if h == "in" else z + h
            p, q = V(k0, H(z0, h0), H(z1, h0)); r, s_ = V(k1, H(z0, h1), H(z1, h1))
            mb.face((p, q, s_, r), m)
        p, q = V(1.0, g + 2.2, g + 2.2); r, s_ = V(1.0, g, g)
        mb.face((p, q, s_, r), conc)
        if i % 5 == 0:                                              # 通路の階段
            for k0, k1, h0, h1 in ((0.10, 0.52, z0 - 1.2, g + 7.6), (0.58, 1.0, g + 7.6, g + 2.2)):
                (x0, y0), (x1, y1) = mix(i, k0), mix(i, k1)
                mb.bar((x0, y0, h0 + 0.12), (x1, y1, h1 + 0.12), 1.0, 0.1, conc)
    # 掲示板 2 つ(縁の上の大きな箱。高さは影の長さから)
    for (p, q, z0, z1, d) in (((955, 185), (1100, 250), 9.0, 19.0, 4.0), ((445, 1243), (595, 1310), 11.0, 25.0, 4.0)):
        (x0, y0), (x1, y1) = _px(p, 2.0), _px(q, 2.0)
        L = math.hypot(x1 - x0, y1 - y0); nx, ny = -(y1 - y0) / L * d / 2, (x1 - x0) / L * d / 2
        mb.prism([(x0 - nx, y0 - ny), (x1 - nx, y1 - ny), (x1 + nx, y1 + ny), (x0 + nx, y0 + ny)], g + z0, g + z1, white)
        s = 1.0 if (c0[0] - x0) * nx + (c0[1] - y0) * ny > 0 else -1.0
        ux, uy = (x1 - x0) / L, (y1 - y0) / L
        F = lambda a, z: (x0 + ux * a + s * nx * 1.03, y0 + uy * a + s * ny * 1.03, g + z)
        mb.face((F(1.2, z0 + 1.0), F(L - 1.2, z0 + 1.0), F(L - 1.2, z1 - 0.8), F(1.2, z1 - 0.8)), dark)
        for a in (0.12, 0.38, 0.62, 0.88):
            x, y = x0 + (x1 - x0) * a, y0 + (y1 - y0) * a
            mb.box(x - 0.5, x + 0.5, y - 0.5, y + 0.5, g, g + z0, conc)
    # 外の階段と出入口(空中写真の箱 10 個)
    for (x, y, a, b, rot, h) in ((915, 118, 11, 13, 10, 6.5), (1172, 278, 9, 14, 40, 6.5), (1312, 622, 17, 8, 3, 6.5), (1275, 820, 18, 9, 15, 6.5), (1145, 1090, 18, 9, 30, 6.5), (1010, 1243, 7, 17, 42, 6.5),
                                 (647, 1362, 8, 16, 3, 6.5), (380, 1240, 8, 16, -28, 6.5), (163, 692, 15, 11, 10, 6.5), (155, 863, 14, 7, 3, 6.5)):
        X, Y = _px((x, y)); r = math.radians(-rot)                   # a = 図の横(Y)、b = 縦(X)
        P = [(X + u * b / 2 * math.cos(r) - v * a / 2 * math.sin(r), Y + u * b / 2 * math.sin(r) + v * a / 2 * math.cos(r)) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        mb.prism(P, g, g + h, conc)
    mb.build("kg_athletic", c)

    # 中: 緑の床、赤いトラック(直線 84.39 m、内側の半径 36.5 m、9 レーン)、芝
    mb = MB()
    mb.face([(x, y, g + 0.03) for x, y in reversed(I)], M.get("ath_apron"))
    cx, cy = _px((765, 745)); r = math.radians(-24.5)

    def oval(R, z, m):
        P = []
        for s, a0 in ((1, -90), (-1, 90)):
            for i in range(25):
                t = math.radians(a0 + 180 * i / 24)
                u, v = s * 42.195 + R * math.cos(t), R * math.sin(t)
                P.append((cx + u * math.cos(r) - v * math.sin(r), cy + u * math.sin(r) + v * math.cos(r), z))
        mb.face(P, m)
    oval(47.5, g + 0.06, M.get("track_red"))
    for k in range(1, 9):
        oval(47.5 - 1.22 * k + 0.05, g + 0.06 + 0.006 * k, M.get("line_white"))
        oval(47.5 - 1.22 * k - 0.05, g + 0.063 + 0.006 * k, M.get("track_red"))
    oval(36.5, g + 0.125, M.get("track_red"))
    q = [(u, v) for u, v in ((-53, -35.5), (53, -35.5), (53, 35.5), (-53, 35.5))]
    mb.face([(cx + u * math.cos(r) - v * math.sin(r), cy + u * math.sin(r) + v * math.cos(r), g + 0.14) for u, v in q], M.get("turf2"))
    mb.build("kg_athletic_field", c)

    # メインの膜の屋根 10 枚(1 枚ずつ山なり)、縁の梁、トラス、柱、裏の白い建物
    memb = M.get("dome_white")
    ZR, lean = 24.6, 3.2
    A, B = [_px(p, lean) for p in ROOF_OUT], [_px(p, lean) for p in ROOF_IN]
    mb = MB()
    lerp = lambda p, q, s: tuple(p[i] + (q[i] - p[i]) * s for i in range(len(p)))
    for j in range(10):
        w, e = 8, 4
        R = lambda s, d: (*lerp(lerp(A[j], A[j + 1], s), lerp(B[j], B[j + 1], s), d), ZR + 0.3 + 2.1 * math.sin(math.pi * s) * (1 - 0.15 * d))
        for i in range(w):
            for h in range(e):
                mb.face((R(i / w, h / e), R((i + 1) / w, h / e), R((i + 1) / w, (h + 1) / e), R(i / w, (h + 1) / e)), memb)
        for (P, Q) in ((A[j], A[j + 1]), (B[j], B[j + 1])):
            mb.bar((*P, ZR), (*Q, ZR), 0.7, 0.9, white)
    mb.build("kg_athletic_roof", c)
    mb = MB()
    zc = 20.9
    C = [lerp(A[j], B[j], 0.10) for j in range(11)]
    for j in range(11):
        a, b = A[j], B[j]
        mb.bar((*a, ZR - 0.2), (*b, ZR - 0.2), 0.4, 0.7, st)
        mb.cyl((*C[j], g), (*C[j], zc), 0.55, conc, n=10)
        for k in (0.0, 0.26):
            mb.cyl((*C[j], zc), (*lerp(a, b, k), ZR - 0.3), 0.24, st, n=6)
        mb.cyl((*lerp(a, b, 0.24), 17.5), (*lerp(a, b, 0.62), ZR - 0.3), 0.24, st, n=6)
        for i in (j - 1, j + 1):                                    # となりの柱との間へ開く枝
            if 0 <= i <= 10:
                m = lerp(C[j], C[i], 0.5)
                mb.cyl((*C[j], zc), (*lerp(C[j], C[i], 0.16), ZR - 0.3), 0.24, st, n=6)
                mb.cyl((*lerp(C[j], C[i], 0.16), ZR - 0.3), (*m, zc), 0.16, st, n=6)
        if j < 10:
            mb.cyl((*C[j], zc), (*C[j + 1], zc), 0.2, st, n=6)
    W0, W1 = [lerp(A[j], B[j], 0.06) for j in range(11)], [lerp(A[j], B[j], 0.40) for j in range(11)]
    W0[0], W1[0] = lerp(W0[0], W0[1], 1.0), lerp(W1[0], W1[1], 1.0)   # 北の端の 1 間は柱だけ
    for j in range(1, 10):
        mb.prism([W0[j], W0[j + 1], W1[j + 1], W1[j]], 13.4, 20.3, white)
        if j < 9:
            p, q = lerp(W0[j], W0[j + 1], 0.0 if j > 1 else 0.3), W0[j + 1]
            L = math.hypot(q[0] - p[0], q[1] - p[1]); nx, ny = (q[1] - p[1]) / L * 0.06, -(q[0] - p[0]) / L * 0.06
            if (nx * (c0[0] - p[0]) + ny * (c0[1] - p[1])) > 0:
                nx, ny = -nx, -ny
            mb.face(((p[0] + nx, p[1] + ny, 16.1), (q[0] + nx, q[1] + ny, 16.1), (q[0] + nx, q[1] + ny, 18.1), (p[0] + nx, p[1] + ny, 18.1)), glass)
    mb.build("kg_athletic_main", c)
    x0, y0 = c0
    # 投光塔: 太い 1 本の柱と、2 段の下すぼみの灯具の板
    pole, lens = M.get("tower_dark"), M.get("stad_lamp")
    mb = MB()
    for (x, y) in TOWERS:
        gz = terrain.gz(x, y)
        mb.cyl((x, y, gz), (x, y, 48.0), 1.3, pole, n=10, r1=0.75, caps=True)
        dx, dy = x0 - x, y0 - y
        L = math.hypot(dx, dy); dx, dy = dx / L, dy / L
        T = lambda s, z, o: (x - dy * s + dx * o, y + dx * s + dy * o, z)
        for (wt, wb, zt, zb) in ((10.6, 7.8, 48.4, 43.2), (7.3, 5.6, 42.8, 39.6)):
            rows = 4 if zt > 45 else 3
            for i in range(rows):
                z1, z0 = zt - (zt - zb) * i / rows - 0.12, zt - (zt - zb) * (i + 1) / rows + 0.12
                w = wt + (wb - wt) * (i + 0.5) / rows
                mb.face((T(w, z0, 1.6), T(-w, z0, 1.6), T(-w, z1, 1.9), T(w, z1, 1.9)), lens)
                mb.face((T(-w, z0, 1.5), T(w, z0, 1.5), T(w, z1, 1.8), T(-w, z1, 1.8)), pole)
            for s in (-1, -0.5, 0, 0.5, 1):
                mb.bar(T(wb * s, zb, 1.2), T(wt * s, zt, 1.5), 0.3, 0.3, pole)
    mb.build("kg_athletic_lights", c)


def build():
    c = coll("park")
    _dome(c)
    _paving(c)
    from . import park_ground
    park_ground.build(c)
    _stadium(c)
