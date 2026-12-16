"""⑥照明: 西の 2 つの角の照明塔(丸い鋼管の柱、灯具 14 列 × 5 段)と、メインスタンドの屋根の下のキャットウォークの投光器。
夜は灯具のレンズを光らせ、照らす役は面の光に任せる。"""
import math

import bpy
from mathutils import Vector

from . import config, materials as M
from .util import MB, coll, frame_xf

LAMP_COLOR = (1.0, 0.96, 0.90, 1.0)


def _lens():
    return M.emissive("lamp_lens", LAMP_COLOR, 0.0, 90.0, base=(0.75, 0.76, 0.74, 1.0))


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
    T = cfg["towers"]
    pole = M.get("tower_pole")
    dark = M.get("dark_steel")
    lens = _lens()
    bw, bh = T["head_w"], T["head_top"] - T["head_bottom"]
    tilt = math.radians(T["tilt_deg"])
    for tag, (x, y) in T["positions"].items():
        mb = MB()
        zc = (T["head_top"] + T["head_bottom"]) / 2
        mb.cyl((x, y, 0), (x, y, zc), T["pole_r_bottom"], pole, n=24, r1=T["pole_r_top"], caps=True)
        pw = T.get("plinth_w", 0.0) / 2                  # 根元のコンクリートの台(記念碑の写真、CC BY 2.0)
        if pw:
            mb.box(x - pw, x + pw, y - pw, y + pw, -0.2, T["plinth_h"], M.get("concrete_light"))
        horiz = Vector((-x, -y, 0)).normalized()
        centre = Vector((x, y, zc)) + horiz * 1.4
        n = (horiz * math.cos(tilt) + Vector((0, 0, -1)) * math.sin(tilt)).normalized()
        mb.xf = frame_xf(centre, n)
        rows, cols = T["rows"], T["cols"]
        mb.box(-bw / 2, bw / 2, -bh / 2, bh / 2, -0.9, -0.6, dark)            # 灯具の後ろの板
        for r in range(rows):
            yy = -bh / 2 + bh * (r + 0.5) / rows
            mb.box(-bw / 2, bw / 2, yy - bh / rows / 2 + 0.05, yy - bh / rows / 2 + 0.15, -0.6, 0.3, dark)   # 歩み板
            for k in range(cols):
                xx = -bw / 2 + bw * (k + 0.5) / cols
                mb.box(xx - 0.36, xx + 0.36, yy - 0.36, yy + 0.36, -0.6, 0.25, dark)
                mb.face(((xx - 0.31, yy - 0.31, 0.255), (xx + 0.31, yy - 0.31, 0.255),
                         (xx + 0.31, yy + 0.31, 0.255), (xx - 0.31, yy + 0.31, 0.255)), lens)
        # 上の小さな灯具(写真 SS2)と、柱から枠への支え
        for xx in (-bw * 0.25, bw * 0.25):
            mb.box(xx - 0.3, xx + 0.3, bh / 2 + 0.1, bh / 2 + 0.7, -0.4, 0.2, dark)
        for xx in (-bw * 0.35, 0.0, bw * 0.35):
            mb.bar((0, -bh / 2 - 1.5, -1.6), (xx, -bh / 2, -0.75), 0.2, 0.2, dark)
        mb.build("tower_" + tag, c)
        loc = centre + n * 1.0
        _area("tower_light_" + tag, nc, loc, (Vector((x * 0.15, y * 0.15, 0.0)) - loc), bw, bh, 9.0e4, spread=100.0)

    # メインスタンドのキャットウォークの投光器(写真 p01・SS2: 通路の手すりの上に 2 灯ずつ並ぶ。数と間隔は推定)
    B = cfg["main_building"]
    K = B["catwalk"]
    mb = MB()
    x0, x1 = B["roof"]["x0"] + 3, B["roof"]["x1"] - 3
    n = 30
    aim = Vector((0, 0.95, -0.45)).normalized()
    for i in range(n):
        x = x0 + (x1 - x0) * (i + 0.5) / n
        for dx in (-0.45, 0.45):
            ctr = Vector((x + dx, K["y"] + 0.4, K["z"] + 1.5))
            mb.xf = frame_xf(ctr, aim)
            mb.box(-0.3, 0.3, -0.3, 0.3, -0.45, 0.0, dark)
            mb.face(((-0.26, -0.26, 0.005), (0.26, -0.26, 0.005), (0.26, 0.26, 0.005), (-0.26, 0.26, 0.005)), lens)
        mb.xf = None
        mb.box(x - 0.05, x + 0.05, K["y"] + 0.35, K["y"] + 0.45, K["z"], K["z"] + 1.2, dark)
    mb.build("catwalk_lamps", c)
    for i in range(6):
        x = x0 + (x1 - x0) * (i + 0.5) / 6
        loc = Vector((x, K["y"] + 1.0, K["z"] + 1.0))
        _area("roof_light_%d" % i, nc, loc, Vector((x * 0.6, 10.0, 0.0)) - loc, (x1 - x0) / 6, 1.0, 2.6e4, spread=110.0)
