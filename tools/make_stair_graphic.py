"""南の大階段の蹴上げの絵(階段グラフィック)を描いて assets/stair_graphic.png に書く。

  blender -b --factory-startup -P tools/make_stair_graphic.py

実物の絵(株式会社コアの事例写真「熊谷ラグビー場 階段グラフィック」、見るだけ。refs/web/coa_stairs_1.jpg)の並びをまねて、図形で描いた。
形は正面の写真の上の位置(写真を 3 倍にした切り抜きの画素 U, V)で書き、階段の面の上の位置(Y, Z)へ直してから描く。
写真の階段の左右の端と段の高さは、解いたカメラと段の寸法(dimensions.json の grand)から計算した。
大会の印(商標)と左の印の板は描かず、ボールの文字は SAITAMA / KUMAGAYA だけにした。
絵は 13.2 m × 5.63 m(壁から壁の幅 × 上り切る高さ)。蹴上げのマテリアルが Y と Z から絵の位置を計算して貼る。
"""
import math
import os
import random

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "stair_graphic.png")
W, H = 13.2, 5.632
Y0 = -62.0                    # 絵の左の端の Y
PX = 180                      # 1 m あたりの画素
FONT = "/System/Library/Fonts/Supplemental/Arial Black.ttf"
random.seed(4)

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
_mats = {}

# 段の下の端の番号(0〜38)→ 切り抜きの V、左右の端の U。V は解いたカメラで計算し、写真の上下の端(485・18)に合わせた
KV = [(0, 485), (6, 375.5), (12, 282), (13, 272), (18, 208), (24, 140), (25, 138), (31, 80), (37, 28.5), (38, 18)]
KL = [(0, 20), (12, 210), (13, 325), (24, 462), (25, 520), (38, 640)]
KR = [(0, 1535), (12, 1470), (13, 1430), (24, 1392), (25, 1378), (38, 1310)]
YL = [(0, -62.05), (38, -62.36)]
YR = [(0, -74.70), (13, -73.55), (25, -72.55), (38, -71.45)]


def ip(T, x, a=0, b=1):
    T = sorted((t[a], t[b]) for t in T)
    if x <= T[0][0]:
        T = T[:2]
    elif x >= T[-1][0]:
        T = T[-2:]
    for p, q in zip(T, T[1:]):
        if x <= q[0] or q is T[-1]:
            return p[1] + (q[1] - p[1]) * (x - p[0]) / (q[0] - p[0])


def F(U, V):
    """写真の切り抜きの点 → 絵の面の上の点(m)。"""
    k = ip(KV, V, 1, 0)
    s = (U - ip(KL, k)) / (ip(KR, k) - ip(KL, k))
    y = ip(YL, k) + (ip(YR, k) - ip(YL, k)) * s
    return Y0 - y, k / 38 * H


def mat(c):
    if c not in _mats:
        m = bpy.data.materials.new("c")
        f = lambda c: (c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4
        m.diffuse_color = (f(c[0]) * 0.80, f(c[1]) * 0.86, f(c[2]) * 0.95, c[3] if len(c) > 3 else 1.0)       # 印刷の濃さ(写真 K03 の日なたの白 200,219,255)
        _mats[c] = m
    return _mats[c]


_z = [0.0]


def raw(pts, c):
    """面の上の多角形。描いた順に手前。"""
    _z[0] += 0.001
    me = bpy.data.meshes.new("p")
    me.from_pydata([(x, y, _z[0]) for (x, y) in pts], [], [list(range(len(pts)))])
    ob = bpy.data.objects.new("p", me)
    ob.data.materials.append(mat(c))
    sc.collection.objects.link(ob)


def poly(P, c, n=8):
    """写真の上の多角形。辺を細かく割ってから面へ移す。"""
    out = []
    for (a, b) in zip(P, P[1:] + P[:1]):
        out += [F(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(n)]
    raw(out, c)


def ell(cx, cy, rx, ry, c, rot=0.0, n=64, a0=0.0, a1=2 * math.pi):
    k, s = math.cos(rot), math.sin(rot)
    P = []
    for i in range(n):
        a = a0 + (a1 - a0) * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        P.append(F(cx + x * k - y * s, cy + x * s + y * k))
    raw(P, c)


def line(P, w, c):
    for (a, b) in zip(P, P[1:]):
        L = math.dist(a, b)
        n = (-(b[1] - a[1]) / L * w / 2, (b[0] - a[0]) / L * w / 2)
        poly([(a[0] + n[0], a[1] + n[1]), (b[0] + n[0], b[1] + n[1]), (b[0] - n[0], b[1] - n[1]), (a[0] - n[0], a[1] - n[1])], c, 4)


def text(s, u0, u1, v0, v1, c, shear=0.18):
    """写真の上の枠(左右 u0〜u1、上下 v0〜v1)にぴったり入る文字。"""
    cu = bpy.data.curves.new("t", "FONT")
    cu.body, cu.font, cu.size, cu.shear, cu.resolution_u = s, bpy.data.fonts.load(FONT, check_existing=True), 1.0, shear, 6
    ob = bpy.data.objects.new("t", cu)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(ob)
    bpy.data.objects.remove(ob)
    X, Y = [v.co.x for v in me.vertices], [v.co.y for v in me.vertices]
    x0, x1, y0, y1 = min(X), max(X), min(Y), max(Y)
    _z[0] += 0.001
    for v in me.vertices:
        x, y = F(u0 + (u1 - u0) * (v.co.x - x0) / (x1 - x0), v1 + (v0 - v1) * (v.co.y - y0) / (y1 - y0))
        v.co = (x, y, _z[0])
    o2 = bpy.data.objects.new("t", me)
    o2.data.materials.clear()
    o2.data.materials.append(mat(c))
    sc.collection.objects.link(o2)


mix = lambda a, b, k: tuple(int(p + (q - p) * k) for p, q in zip(a, b))
# 空: 上ほど濃い青
for i in range(17):
    v = 12 + 12 * i
    poly([(-100, v), (1800, v), (1800, v + 12.5), (-100, v + 12.5)], mix((108, 158, 222), (200, 216, 240), min(1, i / 8)))
# 雲(薄い楕円を重ねる)
for (cx, cy, rx, ry, n) in ((640, 70, 130, 34, 26), (700, 45, 110, 18, 16), (930, 60, 120, 22, 22), (1010, 40, 110, 14, 16), (1160, 34, 120, 9, 12), (560, 110, 120, 20, 14), (800, 100, 120, 12, 12)):
    for _ in range(n):
        ell(cx + random.gauss(0, 0.45) * rx, cy + random.gauss(0, 0.45) * ry, rx * random.uniform(0.18, 0.5), ry * random.uniform(0.25, 0.6), (236, 242, 251, 0.32), n=24)
# スタンドの上の段と屋根: 右へ行くほど高い
roof = [(610, 128), (720, 118), (850, 108), (960, 92), (1060, 74), (1180, 52), (1310, 24), (1400, 10), (1800, -40)]
poly(roof + [(1800, 215), (690, 215), (690, 165), (628, 138)], (112, 124, 142), 6)
top = lambda u: ip(roof, u)
for i in range(15):                                                       # 席の列(暗い線と明るい線)
    k = (i + 0.5) / 15
    P = [(u, top(u) + (190 - 0.035 * (u - 690) - top(u)) * k) for u in range(int(630 + 60 * k), 1800, 60)]
    line(P, 4.6, (62, 74, 96) if i % 2 == 0 else (150, 162, 178))
# 透ける屋根(青緑)と、波の形の影、その下の白いトラス、柱の立つ暗い帯、白い席と青い点(写真 K03 の拡大で上の 1/3 が見える)
U = list(range(740, 1801, 20))
poly([(u, top(u)) for u in U] + [(u, top(u) + 21) for u in U[::-1]], (170, 204, 200), 1)
for i in range(15):
    u = 800 + 62 * i
    poly([(u, top(u) + 9), (u + 30, top(u + 30) + 3), (u + 24, top(u + 24) + 19), (u + 4, top(u + 4) + 21)], (112, 148, 152), 2)
line([(u, top(u) + 1.5) for u in U], 2.6, (206, 226, 224))
poly([(u, top(u) + 21) for u in U] + [(u, top(u) + 44) for u in U[::-1]], (92, 104, 124), 1)
for o in (24, 33, 42):
    line([(u, top(u) + o) for u in U], 2.6, (232, 236, 240))
for i in range(44):
    u = 746 + 24 * i
    line([(u, top(u) + 24), (u + 12, top(u + 12) + 42), (u + 24, top(u + 24) + 24)], 1.8, (222, 228, 234))
poly([(u, top(u) + 45) for u in U] + [(u, top(u) + 68) for u in U[::-1]], (70, 78, 96), 1)
for i in range(16):
    u = 770 + 66 * i
    line([(u, top(u) + 45), (u, top(u) + 68)], 4, (214, 220, 226))
poly([(u, top(u) + 68) for u in U] + [(u, top(u) + 96) for u in U[::-1]], (214, 222, 232), 1)
for i in range(110):
    u, o = random.uniform(750, 1500), random.choice((74, 81, 88))
    poly([(u, top(u) + o), (u + 7, top(u) + o), (u + 7, top(u) + o + 4), (u, top(u) + o + 4)], random.choice(((92, 122, 190), (126, 150, 204), (60, 84, 150))), 1)
for i in range(60):                                                       # 2 階の人と席の色むら
    u, k = random.uniform(700, 1400), random.uniform(0.75, 0.95)
    v = top(u) + (186 - top(u)) * k
    poly([(u, v), (u + random.uniform(5, 16), v), (u + random.uniform(5, 16), v + 3), (u, v + 3)], random.choice(((206, 214, 224), (48, 60, 86), (88, 122, 176), (190, 196, 204))), 1)
poly([(690, 190), (1010, 178), (1400, 160), (1410, 176), (1010, 194), (690, 206)], (206, 212, 218))            # 中の通路の明るい壁
line([(690, 199), (1010, 187), (1405, 169)], 2.4, (120, 130, 144))
poly([(624, 138), (692, 164), (684, 196), (650, 206)], (226, 234, 240))                                        # 左の白い板
line([(624, 138), (650, 206), (690, 196)], 3, (92, 104, 122))
# 下の段: 青い席、前の帯
poly([(-100, 206), (690, 206), (1010, 195), (1800, 160), (1800, 266), (-100, 266)], (44, 82, 158))
for i in range(7):
    line([(-100, 212 + 8 * i), (690, 211 + 8 * i), (1010, 203 + 9 * i), (1800, 182 + 11.5 * i)], 2.6, (92, 130, 198) if i % 2 else (28, 56, 120))
for i in range(150):
    u = random.uniform(330, 1450)
    v = random.uniform(212, 258) - max(0, (u - 1000) * 0.02)
    w = random.uniform(4, 14)
    poly([(u, v), (u + w, v), (u + w, v + 3.4), (u, v + 3.4)], random.choice(((120, 156, 214), (24, 48, 108), (196, 206, 224), (70, 110, 186))), 1)
for u in (690, 790, 915, 1090, 1170, 1290, 1385):
    line([(u, 206), (u - 6, 262)], 3, (170, 182, 200))
poly([(-100, 262), (1800, 262), (1800, 273), (-100, 273)], (72, 82, 92))
line([(-100, 264), (1800, 264)], 2.4, (188, 196, 202))
# 芝: 奥ほど明るい緑、刈り目と葉のむら
for i in range(16):
    v0, v1 = 272 + 14 * i, 272 + 14 * (i + 1) + 0.5
    c = mix((104, 164, 74), (58, 126, 62), i / 15)
    poly([(-160, v0), (1800, v0), (1800, v1), (-160, v1)], mix(c, (120, 178, 88), 0.18) if (i // 2) % 2 else c)
for i in range(1500):
    v = 275 + 212 * random.random() ** 0.8
    u, w = random.uniform(-20, 1550), random.uniform(6, 26)
    poly([(u, v), (u + w, v - 1), (u + w, v + 1.6), (u, v + 2.4)], random.choice(((128, 184, 92, 0.5), (40, 104, 48, 0.5), (84, 150, 66, 0.5))), 1)
line([(-100, 279), (1800, 279)], 2.0, (212, 226, 206))
# 左の水色のボール(すけている)と、芝へ流れる影
ell(520, 300, 44, 60, (70, 178, 160, 0.35), rot=0.2)
ell(505, 200, 122, 80, (58, 190, 208, 0.72))
ell(498, 186, 96, 56, (120, 220, 228, 0.45))
ell(478, 176, 54, 28, (170, 236, 240, 0.40))
poly([(388, 214), (620, 214), (612, 240), (580, 264), (430, 264), (398, 240)], (34, 124, 188, 0.45))
# ゴールポスト
line([(1008, 214), (1006, 78)], 7, (240, 243, 245))
line([(853, 124), (1008, 171)], 5.5, (240, 243, 245))
line([(840, 182), (852, 124), (878, 16)], 8.5, (244, 246, 247))
poly([(998, 210), (1021, 210), (1021, 262), (996, 262)], (206, 52, 44))
poly([(822, 178), (858, 178), (839, 275), (804, 275)], (212, 54, 44))
# 右の大きなボール
ell(1177, 352, 240, 122, (38, 66, 124))
ell(1177, 340, 228, 112, (96, 168, 216))
for (u, v, rx, ry, r) in ((962, 372, 26, 66, 0.15), (1392, 378, 26, 62, -0.2), (1352, 420, 60, 20, -0.35), (1000, 432, 46, 16, 0.5)):
    ell(u, v, rx, ry, (26, 44, 92), rot=r)
for (a, b) in (((1322, 300), (1412, 378)), ((1320, 372), (1404, 428)), ((1300, 420), (1370, 446)), ((962, 300), (1002, 268)), ((944, 352), (990, 330)), ((948, 402), (992, 392))):
    line([a, b], 9, (236, 240, 244))
ell(1155, 350, 172, 126, (232, 237, 242))
ell(1140, 330, 140, 92, (244, 247, 249, 0.75))
ell(1160, 452, 120, 22, (188, 202, 218, 0.7))
text("SAITAMA", 1087, 1226, 336, 361, (44, 58, 100))
text("KUMAGAYA", 1072, 1250, 373, 401, (44, 58, 100))
# 左の文字
text("KUMAGAYA", 325, 641, 351, 393, (248, 250, 249))
text("RUGBY STADIUM", 303, 776, 402, 447, (248, 250, 249))

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
cam.data.ortho_scale = W
cam.location = (W / 2, H / 2, 20)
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
