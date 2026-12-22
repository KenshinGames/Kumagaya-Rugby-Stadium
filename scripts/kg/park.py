"""公園の中の遠くの大きな建物: 熊谷ドーム(白い膜の楕円の屋根)と、陸上競技場(すり鉢の輪、膜の屋根 7 枚、投光塔 4 本)。

PLATEAU LOD1 は箱なので、平面は国土地理院の空中写真(z17、1 画素 0.96 m)、高さは PLATEAU の最高点(35.9 m)と写真 K01 の輪郭 5 点から。
投光塔は、空中写真の柱の根もと 2 本と写真 K01 の向きが一致し、頭の高さが 2 本とも 48.4 m になった(±1 m)。
"""
import math

from . import materials as M, terrain
from .util import MB, coll

DOME = dict(c=(-270.5, -628.0), a=126.5, b=71.0, z0=6.0, z1=35.9, p=0.86)
MEMB = dict(c=(-318.0, -623.0), a=87.0, b=54.0)
STAD = dict(c=(-582.0, -728.0), a=122.0, b=107.0, ia=95.0, ib=77.0, rot=17.0)
TOWERS = [(-458.0, -688.0), (-542.0, -840.0), (-706.0, -768.0), (-622.0, -616.0)]
# city.json・plateau_buildings.json の中の、ここで作り直した建物(平面の真ん中)
SKIP = [(-541.0, -654.0), (-578.0, -725.0), (-270.5, -628.0)]


def skip(cx, cy, area):
    return area > 3000 and any(math.hypot(cx - x, cy - y) < 40 for x, y in SKIP)


def _dome(c):
    D = DOME
    (x0, y0), a, b = D["c"], D["a"], D["b"]
    g = terrain.gz(x0, y0)
    metal, memb, wall, glass = M.get("dome_metal"), M.get("dome_white"), M.get("concrete_light"), M.get("glass_dark")
    n, m = 96, 22
    P = lambda i, k: (x0 + a * k * math.cos(2 * math.pi * i / n), y0 + b * k * math.sin(2 * math.pi * i / n),
                      g + D["z0"] + (D["z1"] - D["z0"]) * max(0.0, 1 - k * k) ** D["p"])
    rs = [math.sin(math.pi / 2 * j / m) for j in range(m + 1)]
    mb = MB()
    for j in range(m):
        for i in range(n):
            q = [P(i, rs[j]), P(i, rs[j + 1]), P(i + 1, rs[j + 1]), P(i + 1, rs[j])]
            cx, cy = sum(p[0] for p in q) / 4, sum(p[1] for p in q) / 4
            w = ((cx - MEMB["c"][0]) / MEMB["a"]) ** 2 + ((cy - MEMB["c"][1]) / MEMB["b"]) ** 2 < 1
            mb.face(q[1:] if j == 0 else q, memb if w else metal)
    mb.build("kg_dome", c, smooth=True)
    mb = MB()
    for i in range(n):
        p, q = P(i, 1.0), P(i + 1, 1.0)
        mb.face(((p[0], p[1], g), (q[0], q[1], g), q, p), glass if i % 4 in (1, 2) else wall)
        mb.bar((p[0], p[1], p[2]), (q[0], q[1], q[2]), 0.8, 0.8, wall)
    mb.build("kg_dome_wall", c)


def _stadium(c):
    S = STAD
    (x0, y0) = S["c"]
    g = terrain.gz(x0, y0)
    r = math.radians(S["rot"])
    ca, sa = math.cos(r), math.sin(r)
    # 長い軸は X から r だけ +Y の側へ
    def E(t, a, b, z):
        u, v = a * math.cos(t), b * math.sin(t)
        return (x0 + u * ca - v * sa, y0 + u * sa + v * ca, g + z)
    top = lambda t: 14.0 + 1.4 * math.sin(t)                    # メイン(+Y の側)が高い(写真 K01 の縁 13〜15.3 m)
    conc, seat, dark = M.get("concrete_light"), M.get("stad_seat"), M.get("concrete_dark")
    n = 96
    mb = MB()
    for i in range(n):
        t0, t1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        zt0, zt1 = top(t0), top(t1)
        A, B = S["a"], S["b"]
        mb.face((E(t0, A, B, 0), E(t1, A, B, 0), E(t1, A, B, zt1), E(t0, A, B, zt0)), dark if i % 6 in (2, 3) else conc)
        mb.face((E(t0, A, B, zt0), E(t1, A, B, zt1), E(t1, A - 2.5, B - 2.5, zt1), E(t0, A - 2.5, B - 2.5, zt0)), conc)
        mb.face((E(t0, A - 2.5, B - 2.5, zt0), E(t1, A - 2.5, B - 2.5, zt1), E(t1, A - 2.5, B - 2.5, zt1 - 1.2), E(t0, A - 2.5, B - 2.5, zt0 - 1.2)), conc)
        mb.face((E(t0, A - 2.5, B - 2.5, zt0 - 1.2), E(t1, A - 2.5, B - 2.5, zt1 - 1.2), E(t1, S["ia"], S["ib"], 1.6), E(t0, S["ia"], S["ib"], 1.6)), seat)
        mb.face((E(t0, S["ia"], S["ib"], 1.6), E(t1, S["ia"], S["ib"], 1.6), E(t1, S["ia"], S["ib"], 0), E(t0, S["ia"], S["ib"], 0)), conc)
    mb.build("kg_athletic", c)
    # メインの膜の屋根 7 枚(1 枚ずつ山なり)と白い柱
    memb, st = M.get("dome_white"), M.get("white_steel")
    mb = MB()
    a0, a1, k = math.radians(48), math.radians(128), 7
    for j in range(k):
        p, q = a0 + (a1 - a0) * j / k, a0 + (a1 - a0) * (j + 1) / k
        w = 6
        def R(s, d):
            t = p + (q - p) * s
            f = 1.02 - 0.24 * d
            return E(t, S["a"] * f, S["b"] * f, 20.0 + 3.6 * d + 1.9 * math.sin(math.pi * s))
        for i in range(w):
            for h in range(4):
                mb.face((R(i / w, h / 4), R((i + 1) / w, h / 4), R((i + 1) / w, (h + 1) / 4), R(i / w, (h + 1) / 4)), memb)
        for t in (p, q):
            f0 = E(t, S["a"] * 0.97, S["b"] * 0.97, 12.5)
            mb.cyl(f0, E(t, S["a"] * 0.97, S["b"] * 0.97, 20.6), 0.45, st, n=8)
            mb.bar(E(t, S["a"] * 1.02, S["b"] * 1.02, 20.0), E(t, S["a"] * 0.78, S["b"] * 0.78, 23.6), 0.4, 0.6, st)
            mb.bar(E(t, S["a"] * 0.97, S["b"] * 0.97, 16.5), E(t, S["a"] * 0.80, S["b"] * 0.80, 22.8), 0.3, 0.3, st)
    mb.build("kg_athletic_roof", c)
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
    _stadium(c)
