"""⑥大型映像装置(北西の角、北スタンドの西の端の後ろ。三菱電機オーロラビジョン、811 インチ)。

写真 3 枚で作り込んだ:
- LargeScaleVideoScreen 1・2(Wakuna99、CC BY-SA 4.0、右と正面から)、Kumagayarugby-09(Waka77、パブリックドメイン、左から)。
- 箱は濃い灰色(晴れの写真 09 で濃く、曇りの写真 2 で中くらいの灰色)。前の面の左 13 % が時計の板(上にアナログ時計、
  中ほどに 45 分の試合時間の丸い目盛りと「45」、下に黒い箱の白い数字の時刻)。残りはほぼ端まで映像。
- 左右の側面は縦の細かい通気の格子(写真 1 は右の側面、写真 09 は左の側面が見える。前の面には帯はない)。
- 上の縁に薄いふた。下の縁の中ほどに小さな器具。
- 脚は丸い灰色の柱 2 本(直径 約 0.9 m、写真 09 で箱の幅との比)、箱の幅の約 20 %・80 % の位置。
映し出す中身は試合中の得点表(写真 2・09 と同じ組み方)。チーム名・選手名・点は架空。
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
    # 映像: 試合中の得点表(写真 2・09 と同じ組み方)。チーム名・選手名・点は架空
    vid = M.emissive("screen_video", (0.012, 0.012, 0.016, 1.0), 1.0, 1.2)
    v0, v1, w0, w1 = xc + 0.1, xr, -h / 2 + 0.3, h / 2 - 0.3
    mb.face(((v0, w0, 0.02), (v1, w0, 0.02), (v1, w1, 0.02), (v0, w1, 0.02)), vid)
    VW, VH = v1 - v0, w1 - w0
    U = lambda fx, fy: (v0 + VW * fx, w0 + VH * fy)
    def panel(fx0, fy0, fx1, fy1, mat, z=0.024):
        (x0, y0), (x1, y1) = U(fx0, fy0), U(fx1, fy1)
        mb.face(((x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)), mat)
    cell = M.emissive("screen_cell", (0.075, 0.075, 0.08, 1.0), 1.0, 1.2)
    red = M.emissive("screen_red", (0.75, 0.012, 0.02, 1.0), 0.9, 1.2)
    green = M.emissive("screen_green", (0.02, 0.42, 0.06, 1.0), 0.9, 1.2)
    title = M.emissive("screen_title", (0.05, 0.05, 0.07, 1.0), 1.0, 1.2)
    panel(0.0, 0.925, 0.285, 1.0, red)
    panel(0.715, 0.925, 1.0, 1.0, green)
    panel(0.29, 0.925, 0.71, 1.0, title)
    panel(0.29, 0.86, 0.71, 0.92, title)
    for k in range(15):                                  # 選手の行の地(1 行ずつ暗い灰色)
        fy1 = 0.905 - k * 0.058
        for fx0, fx1 in ((0.0, 0.285), (0.715, 1.0)):
            panel(fx0, fy1 - 0.052, fx1, fy1, cell, 0.022)
    cols = (0.33, 0.405, 0.5, 0.595, 0.67)               # 後半・前半・項目・前半・後半
    for r_ in range(5):                                  # T・G・PG・DG・Score の升
        fy1 = 0.80 - r_ * 0.085
        for fx in cols:
            panel(fx - 0.034, fy1 - 0.072, fx + 0.034, fy1, title if fx == 0.5 else cell, 0.022)
    for fx in (0.367, 0.633):                            # Total の大きい数字の赤い枠
        panel(fx - 0.075, 0.07, fx + 0.075, 0.245, red, 0.022)
        panel(fx - 0.068, 0.08, fx + 0.068, 0.235, cell, 0.023)
    panel(0.46, 0.10, 0.54, 0.215, cell, 0.022)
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
    lit = M.emissive("screen_dial", (0.62, 0.66, 0.70, 1.0), 0.6, 1.6)      # 時計の線は昼は灰色に見える(写真 SS1・09)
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
    text_obj("screen_time", "62:15", 0.62, lit, c, xf @ Vector((cx, -h / 2 + 0.95, 0.05)), n)
    # 得点表の文字(架空)
    lit = M.emissive("screen_white", (0.95, 0.95, 0.95, 1.0), 1.0, 3.0)
    def txt(name, body, size, fx, fy, align="CENTER", jp=True):
        x, y = U(fx, fy)
        text_obj("scr_" + name, body, size, lit, c, xf @ Vector((x, y, 0.05)), n, align=align, jp=jp)
    txt("home", "サクラギ ホークス", 0.34, 0.1425, 0.9625)
    txt("away", "アラカワ ブルーズ", 0.34, 0.8575, 0.9625)
    txt("league", "ラグビー リーグ 2026", 0.30, 0.5, 0.9625)
    txt("round", "第 5 節", 0.30, 0.5, 0.89)
    home = ["佐藤 健", "鈴木 大輔", "高橋 翔", "田中 誠", "伊藤 亮", "渡辺 拓", "山本 悠", "中村 剛", "小林 蓮", "加藤 陸",
            "吉田 颯", "山田 航", "佐々木 優", "山口 匠", "松本 隼"]
    away = ["井上 聡", "木村 直", "林 大地", "清水 豊", "山崎 晃", "森 隆", "池田 誠", "橋本 敦", "阿部 光", "石川 遼",
            "山下 駿", "中島 翼", "石井 歩", "小川 迅", "前田 輝"]
    for k in range(15):
        fy = 0.905 - k * 0.058 - 0.026
        txt("h%d" % k, "%d %s" % (k + 1, home[k]), 0.31, 0.012, fy, "LEFT")
        txt("a%d" % k, "%d %s" % (k + 1, away[k]), 0.31, 0.727, fy, "LEFT")
    for fx, lab in zip(cols, ("2nd", "1st", "", "1st", "2nd")):
        if lab:
            txt("hd%.2f" % fx, lab, 0.26, fx, 0.835, jp=False)
    rows = (("T", (1, 2), (1, 1)), ("G", (0, 2), (1, 1)), ("PG", (1, 0), (0, 1)), ("DG", (0, 0), (0, 0)), ("Score", (8, 14), (7, 10)))
    for r_, (lab, hs, as_) in enumerate(rows):
        fy = 0.80 - r_ * 0.085 - 0.036
        txt("lab" + lab, lab, 0.3 if lab != "Score" else 0.24, 0.5, fy, jp=False)
        for fx, v in zip(cols[:2] + cols[3:], hs + as_[::-1]):
            txt("v%s%.2f" % (lab, fx), str(v), 0.34, fx, fy, jp=False)
    txt("total", "Total", 0.28, 0.5, 0.157, jp=False)
    txt("th", "22", 0.85, 0.367, 0.157, jp=False)
    txt("ta", "17", 0.85, 0.633, 0.157, jp=False)
    # 脚(丸い灰色の柱。写真 3 枚とも斜めの支えは見えない)
    mb = MB()
    for (x, y) in S["legs"]:
        mb.cyl((x, y, 0.0), (x, y, zb + 0.05), S["leg_r"], M.get("screen_leg"), n=20, caps=True)
    mb.build("screen_legs", c)
