"""⑥大型映像装置(北西の角、北スタンドの西の端の後ろ。三菱電機オーロラビジョン、811 インチ)。

写真 3 枚で作り込んだ:
- LargeScaleVideoScreen 1・2(Wakuna99、CC BY-SA 4.0、右と正面から)、Kumagayarugby-09(Waka77、パブリックドメイン、左から)。
- 箱は濃い灰色(晴れの写真 09 で濃く、曇りの写真 2 で中くらいの灰色)。前の面の左 13 % が時計の板(上にアナログ時計、
  中ほどに 45 分の試合時間の丸い目盛りと「45」、下に黒い箱の白い数字の時刻)。残りはほぼ端まで映像。
- 左右の側面は縦の細かい通気の格子(写真 1 は右の側面、写真 09 は左の側面が見える。前の面には帯はない)。
- 上の縁に薄いふた。下の縁の中ほどに小さな器具。
- 脚は丸い灰色の柱 2 本(直径 約 0.9 m、写真 09 で箱の幅との比)、箱の幅の約 20 %・80 % の位置。
映し出す中身は架空(暗い地に施設名の白い文字と青い帯)。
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
    # 上の薄いふた(前と左右へ少し出る)と、下の縁の中ほどの器具
    mb.box(-w / 2 - 0.08, w / 2 + 0.08, h / 2, h / 2 + 0.12, -D - 0.08, 0.1, M.get("grey_steel"))
    for xx in (-1.6, 0.0, 1.6):
        mb.box(xx - 0.25, xx + 0.25, -h / 2 - 0.25, -h / 2, -0.3, 0.05, M.get("grey_steel"))
    # 左右の側面の通気の格子(縦の細い桟)
    for sx in (-1, 1):
        xs = sx * (w / 2 + 0.005)
        m = int((h - 0.4) / 0.12)
        for i in range(14):
            zz = -D + 0.1 + i * (D - 0.2) / 13
            mb.box(xs - 0.02, xs + 0.02, -h / 2 + 0.2, h / 2 - 0.2, zz - 0.03, zz + 0.03, M.get("grey_steel"), bottom=False)
    # 前の面: 左の時計の板、右の映像
    cf = S["clock_frac"] * 0.6
    xl = -w / 2 + 0.3
    xc = xl + w * cf
    xr = w / 2 - 0.3
    # 映像: 写真の映像装置は暗い地に明るい絵が光る。中身は架空(施設名と青い帯)
    vid = M.emissive("screen_video", (0.010, 0.018, 0.045, 1.0), 1.0, 1.2)
    mb.face(((xc + 0.1, -h / 2 + 0.3, 0.02), (xr, -h / 2 + 0.3, 0.02), (xr, h / 2 - 0.3, 0.02),
             (xc + 0.1, h / 2 - 0.3, 0.02)), vid)
    accent = M.emissive("screen_accent", (0.06, 0.32, 1.0, 1.0), 2.6, 3.2)
    ya, yb2 = -h / 2 + 1.0, -h / 2 + 2.4
    mb.face(((xc + 0.1, ya, 0.025), (xr, ya, 0.025), (xr, yb2 + 0.8, 0.025), (xc + 0.1, yb2, 0.025)), accent)
    thin = M.emissive("screen_accent2", (0.35, 0.75, 1.0, 1.0), 2.6, 3.2)
    mb.face(((xc + 0.1, yb2 + 0.25, 0.026), (xr, yb2 + 1.05, 0.026), (xr, yb2 + 1.3, 0.026), (xc + 0.1, yb2 + 0.5, 0.026)), thin)
    # 時計の板: 枠よりわずかに明るい灰色に細い升目(写真 2)
    mb.face(((xl, -h / 2 + 0.3, 0.012), (xc, -h / 2 + 0.3, 0.012), (xc, h / 2 - 0.3, 0.012), (xl, h / 2 - 0.3, 0.012)), M.get("screen_clock"))
    for i in range(1, 4):
        xg = xl + (xc - xl) * i / 4
        mb.box(xg - 0.015, xg + 0.015, -h / 2 + 0.3, h / 2 - 0.3, 0.012, 0.016, frame, bottom=False)
    for i in range(1, 8):
        yg = -h / 2 + 0.3 + (h - 0.6) * i / 8
        mb.box(xl, xc, yg - 0.015, yg + 0.015, 0.012, 0.016, frame, bottom=False)
    # 時刻の黒い箱(下)
    cx = (xl + xc) / 2
    mb.box(xl + 0.2, xc - 0.2, -h / 2 + 0.6, -h / 2 + 1.85, 0.012, 0.03, black)
    # 時計の目盛り(12 本)と針、試合時間の丸い目盛り(45 本)と縦の針
    lit = M.emissive("screen_white", (0.95, 0.95, 0.95, 1.0), 2.5, 3.0)
    r = (xc - xl) * 0.36
    # 試合時間の目盛りは右へ寄せ、左に「45」(写真 1・09)
    cx2, r2 = cx + r * 0.22, r * 0.82
    for (ccx, yc, rr) in ((cx, h / 2 - 1.9, r), (cx2, -0.1, r2)):
        big = yc > 0
        for k in range(12 if big else 45):
            ang = 2 * math.pi * k / (12 if big else 45)
            r0 = rr * (0.72 if big else 0.84)
            p0 = (ccx + r0 * math.sin(ang), yc + r0 * math.cos(ang), 0.03)
            p1 = (ccx + rr * math.sin(ang), yc + rr * math.cos(ang), 0.03)
            mb.bar(p0, p1, 0.13 if big else 0.045, 0.02, lit)
    yc = h / 2 - 1.9
    mb.bar((cx, yc, 0.04), (cx + r * 0.45, yc + r * 0.55, 0.04), 0.14, 0.02, lit)
    mb.bar((cx, yc, 0.04), (cx + r * 0.25, yc - r * 0.6, 0.04), 0.14, 0.02, lit)
    mb.bar((cx2, -0.1, 0.04), (cx2, -0.1 + r2 * 0.85, 0.04), 0.10, 0.02, lit)
    mb.bar((cx2 - r2 * 0.55, -0.1, 0.04), (cx2, -0.1, 0.04), 0.06, 0.02, lit)
    mb.build("screen_box", c)
    text_obj("screen_45", "45", 0.38, lit, c, xf @ Vector((cx2 - r2 * 1.25, 0.12, 0.05)), n)
    text_obj("screen_time", "12:30", 0.62, lit, c, xf @ Vector((cx, -h / 2 + 0.95, 0.05)), n)
    text_obj("screen_name", "KUMAGAYA RUGBY STADIUM", 0.8, lit, c,
             xf @ Vector(((xc + xr) / 2, 0.9, 0.05)), n)
    text_obj("screen_name_jp", "熊谷ラグビー場", 1.7, lit, c, xf @ Vector(((xc + xr) / 2, 2.7, 0.05)), n, jp=True)
    # 脚(丸い灰色の柱。写真 3 枚とも斜めの支えは見えない)
    mb = MB()
    for (x, y) in S["legs"]:
        mb.cyl((x, y, 0.0), (x, y, zb + 0.05), S["leg_r"], M.get("screen_leg"), n=20, caps=True)
    mb.build("screen_legs", c)
