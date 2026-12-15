"""⑥大型映像装置(北西の角、北スタンドの西の端の後ろ。三菱電機オーロラビジョン、811 インチ)。

写真 LargeScaleVideoScreen_1(Wakuna99、CC BY-SA 4.0)で面の割り付けを読んだ: 黒い枠の左 13 % が縦長の黒い板で、
上にアナログ時計、中ほどに 45 分の試合時間の丸い目盛り、下に白い数字の時刻。右が映像。右の端に縦の通気の帯。
下に丸い黒い脚 2 本。映し出す中身は架空(暗い地に施設名の白い文字と青い帯)。
"""
import math

from mathutils import Vector

from . import config, materials as M
from .util import MB, coll, frame_xf, text_obj


def build():
    S = config.load()["screen"]
    c = coll("screen")
    a, b = Vector((*S["a"], 0)), Vector((*S["b"], 0))
    t = (b - a).normalized()
    n = Vector((-t.y, t.x, 0))
    mid = (a + b) / 2
    if n.dot(-mid) < 0:
        n = -n
    w = (b - a).length
    zb, zt = S["z_bottom"], S["z_top"]
    h = zt - zb
    org = Vector((mid.x, mid.y, (zb + zt) / 2))
    xf = frame_xf(org, n)              # 局所 x=右(前から見て)、y=上、z=前
    frame = M.get("screen_frame")
    black = M.get("black")
    mb = MB(xf)
    D = S["depth"]
    mb.box(-w / 2, w / 2, -h / 2, h / 2, -D, 0.0, frame)
    # 面(少し前): 左の黒い板、右の映像
    cf = S["clock_frac"] * 0.6
    xl = -w / 2 + 0.25
    xc = xl + w * cf
    xr = w / 2 - 0.55
    # 映像: 写真(LargeScaleVideoScreen 1・2、2025-08-16)の映像装置は暗い地に明るい絵が光る。中身は架空(施設名と青い帯)
    vid = M.emissive("screen_video", (0.010, 0.018, 0.045, 1.0), 1.0, 1.2)
    mb.face(((xc + 0.1, -h / 2 + 0.3, 0.02), (xr, -h / 2 + 0.3, 0.02), (xr, h / 2 - 0.25, 0.02),
             (xc + 0.1, h / 2 - 0.25, 0.02)), vid)
    accent = M.emissive("screen_accent", (0.06, 0.32, 1.0, 1.0), 2.6, 3.2)
    ya, yb2 = -h / 2 + 1.0, -h / 2 + 2.4
    mb.face(((xc + 0.1, ya, 0.025), (xr, ya, 0.025), (xr, yb2 + 0.8, 0.025), (xc + 0.1, yb2, 0.025)), accent)
    thin = M.emissive("screen_accent2", (0.35, 0.75, 1.0, 1.0), 2.6, 3.2)
    mb.face(((xc + 0.1, yb2 + 0.25, 0.026), (xr, yb2 + 1.05, 0.026), (xr, yb2 + 1.3, 0.026), (xc + 0.1, yb2 + 0.5, 0.026)), thin)
    # 右の端の通気の帯
    for i in range(16):
        y = -h / 2 + 0.4 + i * (h - 0.8) / 16
        mb.box(xr + 0.1, w / 2 - 0.1, y, y + 0.25, 0.0, 0.04, M.get("grey_steel"))
    # 時計の板: 時計の目盛り(12 本)と針、試合時間の丸い目盛り、時刻の数字
    lit = M.emissive("screen_white", (0.95, 0.95, 0.95, 1.0), 2.5, 3.0)
    cx = (xl + xc) / 2
    r = (xc - xl) * 0.36
    for yc in (h / 2 - 1.8, 0.0):
        for k in range(12 if yc > 0 else 45):
            ang = 2 * math.pi * k / (12 if yc > 0 else 45)
            r0 = r * (0.78 if yc > 0 else 0.85)
            p0 = (cx + r0 * math.sin(ang), yc + r0 * math.cos(ang), 0.03)
            p1 = (cx + r * math.sin(ang), yc + r * math.cos(ang), 0.03)
            mb.bar(p0, p1, 0.12 if yc > 0 else 0.06, 0.02, lit)
    yc = h / 2 - 1.8
    mb.bar((cx, yc, 0.04), (cx + r * 0.45, yc + r * 0.55, 0.04), 0.14, 0.02, lit)
    mb.bar((cx, yc, 0.04), (cx + r * 0.25, yc - r * 0.6, 0.04), 0.14, 0.02, lit)
    mb.bar((cx, 0.0, 0.04), (cx, r * 0.8, 0.04), 0.12, 0.02, lit)
    mb.build("screen_box", c)
    text_obj("screen_time", "2:00", 0.8, lit, c, xf @ Vector((cx, -h / 2 + 1.2, 0.05)), n)
    text_obj("screen_name", "KUMAGAYA RUGBY STADIUM", 0.8, lit, c,
             xf @ Vector(((xc + xr) / 2, 0.9, 0.05)), n)
    text_obj("screen_name_jp", "熊谷ラグビー場", 1.7, lit, c, xf @ Vector(((xc + xr) / 2, 2.7, 0.05)), n, jp=True)
    # 脚(丸い黒い柱)と、後ろの斜めの支え
    mb = MB()
    for (x, y) in S["legs"]:
        mb.cyl((x, y, 0.0), (x, y, zb + 0.2), S["leg_r"], black, n=16, caps=True)
        back = Vector((x, y, 0)) - n * 4.0
        mb.cyl((back.x, back.y, 0.0), (x - n.x * D, y - n.y * D, zb + 2.0), 0.25, black, n=10)
    mb.build("screen_legs", c)
