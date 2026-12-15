"""南の大階段の蹴上げの絵(階段グラフィック)を描いて assets/stair_graphic.png に書く。

  blender -b --factory-startup -P tools/make_stair_graphic.py

実物の絵(株式会社コアの事例写真「熊谷ラグビー場 階段グラフィック」、見るだけ。refs/web/coa_stairs_1.jpg)の並びをまねた。
下から: 縞の芝と左の白い文字 KUMAGAYA / RUGBY STADIUM、右の大きな白いボール(両脇が青)、その上にスタンドの青い席とゴールポスト
(赤いパッド)、左に水色のボール、上に雲のある空。位置は写真の絵の中の割合で読んだ(±3 %)。
ボールの大会の印(商標)は描かず、ボールの文字は SAITAMA / KUMAGAYA だけにした。
絵は 11.5 m × 4.44 m(階段の幅 × 上り切る高さ)。蹴上げのマテリアルが Y と Z から絵の位置を計算して貼る。
"""
import math
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "stair_graphic.png")
W, H = 11.5, 4.44
PX = 200                      # 1 m あたりの画素
FONT = "/System/Library/Fonts/Supplemental/Arial Black.ttf"

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
_mats = {}


def mat(rgb):
    if rgb not in _mats:
        m = bpy.data.materials.new("c%d_%d_%d" % rgb)
        f = lambda c: (c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4
        m.diffuse_color = (f(rgb[0]), f(rgb[1]), f(rgb[2]), 1)
        _mats[rgb] = m
    return _mats[rgb]


def poly(pts, rgb, z):
    me = bpy.data.meshes.new("p")
    me.from_pydata([(x, y, z) for (x, y) in pts], [], [list(range(len(pts)))])
    ob = bpy.data.objects.new("p", me)
    ob.data.materials.append(mat(rgb))
    sc.collection.objects.link(ob)


def rect(fx0, fy0, fx1, fy1, rgb, z):
    poly([(fx0 * W, fy0 * H), (fx1 * W, fy0 * H), (fx1 * W, fy1 * H), (fx0 * W, fy1 * H)], rgb, z)


def ell(fcx, fcy, rx, ry, rgb, z, rot=0.0, n=72):
    """中心は割合、半径は m。"""
    cx, cy = fcx * W, fcy * H
    c, s = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * c - y * s, cy + x * s + y * c))
    poly(pts, rgb, z)


def text(s, fx, fy, size, rgb, z, align="LEFT"):
    cu = bpy.data.curves.new("t", "FONT")
    cu.body = s
    cu.font = bpy.data.fonts.load(FONT, check_existing=True)
    cu.size = size
    cu.align_x = align
    cu.shear = 0.12
    ob = bpy.data.objects.new("t", cu)
    ob.location = (fx * W, fy * H, z)
    ob.data.materials.append(mat(rgb))
    sc.collection.objects.link(ob)


# 空(上ほど濃い青)と雲
for i in range(10):
    f0 = 0.80 + 0.02 * i
    k = i / 9
    rect(0, f0, 1, f0 + 0.021, (int(175 - 95 * k), int(205 - 60 * k), int(232 - 12 * k)), 0.0)
for (fx, fy, rx, ry) in ((0.08, 0.93, 0.9, 0.10), (0.16, 0.95, 0.7, 0.08), (0.42, 0.90, 1.1, 0.07), (0.50, 0.93, 0.6, 0.06),
                         (0.70, 0.95, 0.9, 0.08), (0.86, 0.91, 1.0, 0.08), (0.95, 0.94, 0.5, 0.06), (0.30, 0.97, 0.7, 0.05)):
    ell(fx, fy, rx, ry, (240, 244, 248), 0.01)
# スタンド: 上の灰色の構造と席の列、青い席、前の灰色の壁
rect(0, 0.70, 1, 0.81, (150, 156, 166), 0.02)
for i in range(6):
    rect(0, 0.705 + 0.018 * i, 1, 0.712 + 0.018 * i, (196, 202, 210), 0.03)
rect(0, 0.81, 1, 0.825, (90, 96, 108), 0.02)          # 屋根の影
rect(0, 0.52, 1, 0.70, (38, 86, 168), 0.02)
for i in range(9):
    rect(0, 0.525 + 0.02 * i, 1, 0.531 + 0.02 * i, (78, 128, 204), 0.03)
for fx in (0.06, 0.2, 0.33, 0.47, 0.6, 0.74, 0.87):   # 縦通路
    rect(fx, 0.52, fx + 0.006, 0.81, (170, 176, 186), 0.035)
rect(0, 0.49, 1, 0.52, (118, 124, 132), 0.04)
# 芝(横の縞)とタッチライン
for i in range(10):
    rect(0, 0.049 * i, 1, 0.049 * (i + 1), (64, 158, 72) if i % 2 == 0 else (86, 180, 88), 0.02)
rect(0, 0.468, 1, 0.476, (236, 240, 236), 0.05)
# ゴールポスト(赤いパッド)
for fx in (0.530, 0.645):
    rect(fx - 0.004, 0.47, fx + 0.004, 1.0, (246, 246, 246), 0.08)
    rect(fx - 0.011, 0.47, fx + 0.011, 0.575, (214, 36, 40), 0.09)
rect(0.530, 0.605, 0.645, 0.613, (246, 246, 246), 0.08)
# 左の水色のボール
ell(0.345, 0.605, 0.95, 0.50, (50, 160, 214), 0.10, rot=0.18)
ell(0.330, 0.635, 0.55, 0.26, (128, 206, 238), 0.11, rot=0.18)
# 右の大きな白いボール(両脇の青い縁)
ell(0.765, 0.29, 1.78, 1.16, (28, 60, 150), 0.10)
ell(0.765, 0.29, 1.62, 1.16, (60, 120, 200), 0.11)
ell(0.765, 0.29, 1.42, 1.15, (242, 244, 247), 0.12)
text("SAITAMA", 0.765, 0.30, 0.34, (24, 44, 112), 0.15, align="CENTER")
text("KUMAGAYA", 0.765, 0.20, 0.34, (24, 44, 112), 0.15, align="CENTER")
# 左の文字
text("KUMAGAYA", 0.19, 0.25, 0.52, (255, 255, 255), 0.15)
text("RUGBY STADIUM", 0.19, 0.10, 0.52, (255, 255, 255), 0.15)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = W
cam.location = (W / 2, H / 2, 10)
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.engine = "BLENDER_WORKBENCH"
sc.display.shading.light = "FLAT"
sc.display.shading.color_type = "MATERIAL"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x = int(W * PX)
sc.render.resolution_y = int(H * PX)
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = OUT
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.render.render(write_still=True)
print("[stair_graphic]", OUT)
