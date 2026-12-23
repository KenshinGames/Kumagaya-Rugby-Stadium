"""試合の日の看板(写真 K25、2025-08-16)。バックスタンド側の芝の上に立つ板と、前の梁に掛けた布、北のゴールの裏の板。
位置と大きさは K25 のカメラと、芝の面・梁の面(Y 42.35)との交わり。社名はすべて架空(実在の企業名・ロゴは使わない)。
ほかの写真(2018・2019 年)には 1 枚もないので、集まり event_signs はふだん隠し、写真 05 との比較と EVENT=1 のときだけ描く。
"""
import os

from mathutils import Vector

from . import materials as M
from .util import MB, coll, text_obj

# (左の X, 右の X, 名前, 日本語か, 地の色, 字の色)。Y は 39.6、高さ 0.95 m
BOARDS = [
    (-38.0, -31.4, "TRYLINE SPORTS", False, "sign_white", "sign_navy"),
    (-31.3, -23.7, "ホシノカワ食品", True, "sign_white", "sign_green"),
    (-23.6, -17.85, "RUCK ENERGY", False, "sign_red", "text_white"),
    (-16.85, -11.05, "ナツゾラ運輸", True, "sign_white", "sign_red"),
    (-9.2, -3.6, "TOUCHLINE BANK", False, "sign_white", "sign_navy"),
    (-3.5, 0.1, "MAUL & CO.", False, "sign_white", "sign_red"),
    (0.15, 1.8, "TEN-MAN", False, "sign_gold", "text_dark"),
    (1.9, 8.15, "TOUCHLINE BANK", False, "sign_white", "sign_navy"),
    (10.05, 15.8, "ナツゾラ運輸", True, "sign_white", "sign_red"),
    (16.7, 19.6, "スクラムハウス", True, "sign_yellow", "text_dark"),
    (19.6, 22.5, "ムサシノ生命", True, "sign_white", "sign_green"),
    (22.5, 28.2, "LINEOUT COFFEE", False, "sign_navy", "text_white"),
    (28.2, 33.9, "TOUCHLINE BANK", False, "sign_white", "sign_navy"),
    (52.5, 54.9, "DROP GOAL", False, "sign_white", "sign_blue"),
]
BOARD_Y, BOARD_H = 39.6, 0.95
# 梁に掛けた布: (左の X, 右の X, 上の z, 下の z, ...)。最後は 2 行目の小さな字
CLOTHS = [
    (-14.9, -11.3, 2.42, 1.30, "ウチワ電機", True, "sign_white", "sign_blue"),
    (-11.2, -3.9, 2.47, 1.32, "ムサシノ新報", True, "sign_white", "text_dark"),
    (-3.8, 3.6, 2.47, 1.36, "みんなの声が、力になる。", True, "sign_white", "text_dark"),
    (5.1, 11.3, 2.52, 1.33, "HALFWAY.TV", False, "sign_black", "sign_yellow"),
    (11.45, 15.0, 2.56, 1.38, "maru ball", False, "sign_white", "sign_blue"),
]
# 北のゴールの裏(X 63.5): (Y の大きい側, 小さい側, ...)
NORTH = [
    (36.0, 31.5, "sign_white", "TRYLINE SPORTS", "sign_navy"), (31.4, 26.6, "sign_pink", "スクラムハウス", "text_white"), (26.5, 21.5, "sign_white", "DROP GOAL WATER", "sign_blue"),
    (21.4, 16.6, "sign_white", "ホシノカワ食品", "sign_green"), (16.5, 12.0, "sign_white", "MAUL & CO.", "sign_red"), (9.0, 4.0, "sign_white", "ウチワ電機", "sign_blue"), (3.9, -1.0, "sign_pink", "RUCK ENERGY", "text_white"),
]


def build():
    c = coll("event_signs")
    mb = MB()
    n = Vector((0, -1, 0))
    for i, (x0, x1, name, jp, bg, fg) in enumerate(BOARDS):
        mb.box(x0 + 0.02, x1 - 0.02, BOARD_Y, BOARD_Y + 0.03, 0.02, BOARD_H, M.get(bg))
        for x in (x0 + 0.4, x1 - 0.4):                                # 後ろの支え
            mb.bar((x, BOARD_Y + 0.03, 0.8), (x, BOARD_Y + 0.5, 0.02), 0.03, 0.03, M.get("aluminium"))
        text_obj("ev_b%02d" % i, name, 0.52 if jp else 0.42, M.get(fg), c, Vector(((x0 + x1) / 2, BOARD_Y - 0.004, 0.49)), n, jp=jp, max_width=(x1 - x0) * 0.78)
    for i, (x0, x1, z1, z0, name, jp, bg, fg) in enumerate(CLOTHS):
        y = 42.33
        k = max(6, int((x1 - x0) / 0.5))
        import math
        P = [(x0 + (x1 - x0) * j / k, y - 0.02 - 0.015 * math.sin(j * 1.7 + i)) for j in range(k + 1)]
        for (xa, ya), (xb, yb) in zip(P, P[1:]):                      # わずかに波打つ布
            mb.face(((xa, ya, z0), (xb, yb, z0), (xb, yb - 0.01, z1), (xa, ya - 0.01, z1)), M.get(bg))
        text_obj("ev_c%02d" % i, name, 0.62, M.get(fg), c, Vector(((x0 + x1) / 2, y - 0.055, (z0 + z1) / 2)), n, jp=jp, max_width=(x1 - x0) * 0.86)
    n = Vector((-1, 0, 0))
    for i, (ya, yb, bg, name, fg) in enumerate(NORTH):
        mb.box(63.5, 63.53, yb + 0.02, ya - 0.02, 0.02, BOARD_H, M.get(bg))
        text_obj("ev_n%02d" % i, name, 0.40, M.get(fg), c, Vector((63.494, (ya + yb) / 2, 0.49)), n, jp=not name.isascii(), max_width=(ya - yb) * 0.78)
    mb.build("event_boards", c)
    c.hide_render = not os.environ.get("EVENT")
    print("[signage] 試合の日の看板 %d 枚(社名は架空。ふだんは隠す)" % (len(BOARDS) + len(CLOTHS) + len(NORTH)))
