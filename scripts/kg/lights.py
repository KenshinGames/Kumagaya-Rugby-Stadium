"""⑥照明: 西の 2 つの角の照明塔(丸い鋼管の柱、灯具 15 列 × 6 段)と、メインスタンドの屋根の下のキャットウォークの投光器。
夜は灯具のレンズを光らせ、照らす役は面の光に任せる。"""
import math

import bpy
from mathutils import Vector

from . import config, materials as M
from .util import MB, coll, frame_xf

LAMP_COLOR = (1.0, 0.96, 0.90, 1.0)


def _lens():
    return M.emissive("lamp_lens", LAMP_COLOR, 0.0, 90.0, base=(0.10, 0.11, 0.125, 1.0))


def _area(name, c, loc, direction, w, h, energy, spread=120.0):
    li = bpy.data.lights.new(name, "AREA")
    li.shape = "RECTANGLE"
    li.size = w
    li.size_y = h
    li.energy = energy
    li.color = LAMP_COLOR[:3]
    li.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, li)
    ob.location = loc
    ob.rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()
    ob.visible_camera = False
    c.objects.link(ob)
    return ob


def build():
    cfg = config.load()
    c = coll("lights")
    nc = coll("night_lights")
    for tag, H in cfg["towers"]["heads"].items():
        _tower(tag, H, cfg["towers"], c, nc)
    _catwalk(cfg["main_building"], c, nc)
    _outside(cfg, nc)


def _outside(cfg, nc):
    """夜の外の明かり。灯具の形と場所は写真から、明るさと、スタンドの下の天井灯の数は推定(夜の外の写真がない)。"""
    from . import westback
    down = (0.0, 0.0, -1.0)
    W = cfg["west_back"]
    for i, (x, y) in enumerate(W["lamps"]):                               # 裏の広場の街灯
        _area("street_w%d" % i, nc, (x + 0.27, y + 0.33, 3.92), down, 0.3, 0.3, 420.0, spread=165.0)
    for i, x in enumerate((-24.4, -14.8, 4.4, 23.6)):                     # 柱から前へ出る灯り
        y = westback.front(x + 0.4, 8.1)
        _area("column_w%d" % i, nc, (x, y + 0.55, 8.02), down, 0.3, 0.5, 520.0, spread=150.0)
    b = W["bay"]
    for i in range(-9, 10):                                               # スタンドの下の通路の天井灯
        x = b * i
        y = westback.rear(x)
        _area("under_w%d" % i, nc, (x, y + 1.6, min(westback.zrow(x), 9.0) - 0.4), (0.0, 0.25, -1.0), 3.4, 0.2, 330.0, spread=170.0)
        yd = 77.1 - 0.0034 * max(0.0, abs(x) - 25.0) ** 2 - 2.6            # 通路の床の前の縁(半直線で測った X 35・42・55 の値に合わせた線)から 2.6 m 奥
        _area("deck_w%d" % i, nc, (x, yd, 2.9), (0.0, 0.3, -1.0), 2.4, 0.2, 300.0, spread=170.0)
    for i, (x, y, z, s) in enumerate(cfg["end_back"]["grand"]["lamps"]):  # 南東の大階段の脇の街灯
        _area("street_s%d" % i, nc, (x, y + s * 0.35, z - 0.14), down, 0.14, 0.22, 420.0, spread=165.0)
    _area("street_se", nc, (-74.6, -64.05, 11.42), down, 0.16, 0.37, 420.0, spread=165.0)
    B = cfg["main_building"]
    A, C = B["annex"], B["back"]["canopy"]                                # メインの裏: 車寄せと 1 階のひさしの下、1 階のガラスの前
    for i, x in enumerate((A["x0"] + 2.2, A["x1"] - 2.2)):
        for j, y in enumerate((-85.5, -80.5)):
            _area("porte_%d%d" % (i, j), nc, (x, y, C["porte_z"][0] - 0.1), down, 0.5, 0.5, 380.0, spread=165.0)
    for sx in (-1, 1):
        for k in range(4):
            _area("eave_m%d_%d" % (sx, k), nc, (sx * (32.5 + 4.9 * k), C["y"] + 0.25, C["z"] - 0.06), down, 1.2, 0.15, 170.0, spread=170.0)
        for k in range(3):
            _area("foot_m%d_%d" % (sx, k), nc, (sx * (9.0 + 8.0 * k), -75.6, 2.9), (0.0, 0.3, -1.0), 1.2, 0.15, 260.0, spread=170.0)
    for sx in (-1, 1):                                                    # 両端のスタンドの下
        for k in range(-5, 5):
            _area("under_e%d_%d" % (sx, k), nc, (sx * 90.0, 9.0 * k + 0.5, 6.6), down, 0.2, 2.4, 330.0, spread=170.0)


def _tower(tag, H, T, c, nc):
    """照明塔: 丸い柱、奥に箱形の枠、投光器 15 列 × 6 段と、上に小さな灯 1 列、避雷針(写真 K25・K08・SE2)。
    H = [西の上の角, 東の上の角](X, Y)。"""
    pole, dark, lens = M.get("tower_pole"), M.get("tower_dark"), _lens()
    (ax, ay), (bx, by) = H
    cx, cy = (ax + bx) / 2, (ay + by) / 2
    w = math.hypot(bx - ax, by - ay)
    z0, z1 = T["head_bottom"], T["head_top"]
    t = Vector((bx - ax, by - ay, 0)).normalized()
    n = Vector((t.y, -t.x, 0))
    if n.dot(Vector((-cx, -cy, 0))) < 0:
        n = -n
    x, y = cx - n.x * 1.0, cy - n.y * 1.0
    mb = MB()
    mb.cyl((x, y, 0), (x, y, z0 + 0.3), T["pole_r_bottom"], pole, n=28, r1=T["pole_r_top"], caps=True)
    pw = T["plinth_w"] / 2
    mb.box(x - pw, x + pw, y - pw, y + pw, -0.2, T["plinth_h"], M.get("concrete_light"))
    mb.xf = frame_xf(Vector((cx, cy, z0)), n)                         # x = 右、y = 上、z = 前
    h = z1 - z0
    rows, cols = T["rows"], T["cols"]
    # 前と奥の四角い枠、奥行のつなぎ、段ごとの横の管と歩み板
    for zz in (0.0, -1.9):
        for xx in [-w / 2 + w * i / 5 for i in range(6)]:
            mb.box(xx - 0.05, xx + 0.05, 0.0, h, zz - 0.05, zz + 0.05, dark)
        for yy in (0.0, h):
            mb.box(-w / 2, w / 2, yy - 0.06, yy + 0.06, zz - 0.06, zz + 0.06, dark)
    for i in range(6):
        xx = -w / 2 + w * i / 5
        for r in range(rows + 1):
            yy = h * r / rows
            mb.box(xx - 0.035, xx + 0.035, yy - 0.035, yy + 0.035, -1.9, 0.0, dark)
        if i < 5:
            mb.bar((xx, 0.0, -1.9), (xx + w / 5, h, -1.9), 0.06, 0.06, dark)
    for r in range(rows):
        yy = h * r / rows
        mb.box(-w / 2, w / 2, yy - 0.02, yy + 0.03, -1.9, -0.25, M.get("grating_dark"))
        mb.box(-w / 2, w / 2, yy + 0.35, yy + 0.41, -0.1, 0.0, dark)
        for k in range(cols):
            xx = -w / 2 + w * (k + 0.5) / cols
            _lamp(mb, xx, yy + 0.46, 0.18, 0.37, dark, lens)
    for k in range(cols):                                              # 上の小さな灯
        xx = -w / 2 + w * (k + 0.5) / cols
        mb.box(xx - 0.02, xx + 0.02, h, h + 0.35, -0.03, 0.03, dark)
        mb.box(xx - 0.22, xx + 0.22, h + 0.3, h + 0.62, -0.2, 0.08, dark)
        mb.face(((xx - 0.18, h + 0.34, 0.085), (xx + 0.18, h + 0.34, 0.085), (xx + 0.18, h + 0.58, 0.085), (xx - 0.18, h + 0.58, 0.085)), lens)
    # 柱から枠を受ける腕と、避雷針
    for zz in (-1.9, 0.0):
        mb.bar((0, -0.6, -1.0), (-w * 0.3, 0.0, zz), 0.16, 0.2, dark)
        mb.bar((0, -0.6, -1.0), (w * 0.3, 0.0, zz), 0.16, 0.2, dark)
    mb.box(-w * 0.35, w * 0.35, -0.25, 0.0, -1.15, -0.85, dark)
    mb.cyl((0, h, -1.9), (0, h + 4.0, -1.9), 0.03, dark, n=6)
    mb.build("tower_" + tag, c)
    loc = Vector((cx, cy, (z0 + z1) / 2)) + n * 1.2
    _area("tower_light_" + tag, nc, loc, (Vector((x * 0.15, y * 0.15, 0.0)) - loc), w, h, 9.0e4, spread=100.0)


def _lamp(mb, x, y, z, r, dark, lens):
    """丸い投光器 1 台: 奥へすぼまる黒い笠と、丸いレンズ、上下の細い枠。局所の z が前。"""
    m = 12
    ring = [(x + r * math.cos(2 * math.pi * k / m), y + r * math.sin(2 * math.pi * k / m)) for k in range(m)]
    for k in range(m):
        (xa, ya), (xb, yb) = ring[k], ring[(k + 1) % m]
        s = 0.45
        mb.face(((x + (xb - x) * s, y + (yb - y) * s, z - 0.45), (x + (xa - x) * s, y + (ya - y) * s, z - 0.45), (xa, ya, z), (xb, yb, z))[::-1], dark)
    mb.face([(px, py, z - 0.03) for px, py in ring], lens)
    mb.box(x - 0.12, x + 0.12, y - 0.14, y + 0.14, z - 0.62, z - 0.42, dark)


def _catwalk(B, c, nc):
    """メインの屋根の下の通路の投光器(写真 K04・K01): 柱の間に 2 台ずつ、上下 2 段。真ん中と、南北の一部は空き。"""
    K = B["catwalk"]
    dark, lens = M.get("lamp_body"), _lens()
    mb = MB()
    aim = Vector((0, 0.93, -0.5)).normalized()
    n = int(round(2 * K["x"] / K["pitch"]))
    xs = []
    for i in range(n):
        if i in (10, 11, 12, n - 13, n - 12, n - 11, n // 2):
            continue
        for f in (0.27, 0.73):
            xs.append(-K["x"] + K["pitch"] * (i + f))
    for x in xs:
        for z in (K["z0"] + 0.75, K["z1"] + 0.05):
            mb.xf = frame_xf(Vector((x, K["y"] + 0.32, z)), aim)
            mb.box(-0.27, 0.27, -0.21, 0.21, -0.32, 0.0, dark)
            mb.face(((-0.24, -0.18, 0.005), (0.24, -0.18, 0.005), (0.24, 0.18, 0.005), (-0.24, 0.18, 0.005)), lens)
            for k in range(4):
                mb.box(-0.27, 0.27, -0.19 + 0.12 * k, -0.17 + 0.12 * k, -0.40, -0.32, dark)
            mb.xf = None
            mb.box(x - 0.03, x + 0.03, K["y"] - 0.02, K["y"] + 0.12, z - 0.35, z - 0.1, M.get("dark_steel"))
        mb.box(x - 0.03, x + 0.03, K["y"] - 0.02, K["y"] + 0.04, K["z0"], K["z1"] + 0.05, M.get("dark_steel"))
    mb.build("catwalk_lamps", c)
    X = K["x"]
    for i in range(6):
        x = -X + 2 * X * (i + 0.5) / 6
        loc = Vector((x, K["y"] + 0.9, K["z0"] + 0.9))
        _area("roof_light_%d" % i, nc, loc, Vector((x * 0.6, 10.0, 0.0)) - loc, X / 3, 1.0, 2.6e4, spread=110.0)
