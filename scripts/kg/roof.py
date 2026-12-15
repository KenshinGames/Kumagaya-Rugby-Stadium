"""④屋根。

- メインスタンド(東): 平らな片持ちの大屋根。前の縁の厚い帯、下面の鋼の片持ち梁、前寄りの照明の通路(キャットウォーク)、
  両端の青いガラスの台形の妻壁(写真 p01・SS1・SS2)
- バックスタンド(西)の記者席の屋根: 平らな薄い板で、前へ大きく張り出し、縁は波板(写真 SE2)
"""
import math

from . import config, materials as M
from .util import MB, coll


def build():
    c = coll("roof")
    _main_roof(c)
    _press_roof(c)


def _lerp(a, b, t):
    return a + (b - a) * t


def _main_roof(c):
    B = config.load()["main_building"]
    R, K, G = B["roof"], B["catwalk"], B["glass_end"]
    x0, x1 = R["x0"], R["x1"]
    yf, yb = R["y_front"], R["y_back"]
    mb = MB()
    sheet = M.get("roof_sheet")
    under = M.get("roof_under")
    white = M.get("white_steel")
    steel = M.get("grey_steel")

    def ztop(y):
        return _lerp(R["z_front"], R["z_back"], (y - yf) / (yb - yf))

    def zund(y):
        return _lerp(R["under_front"], R["under_back"], (y - yf) / (yb - yf))

    # 上の面(少し後ろへ下がる)と前の縁の帯
    mb.face(((x0, yf, ztop(yf)), (x0, yb, ztop(yb)), (x1, yb, ztop(yb)), (x1, yf, ztop(yf))), sheet)
    mb.box(x0, x1, yf - 0.05, yf + 0.25, ztop(yf) - R["fascia"], ztop(yf) + 0.05, white)
    # 下面: 前の縁から後ろへ、薄い板の下面(梁のあいだに見える)
    ys = yf + 0.25
    zs = ztop(yf) - R["fascia"]
    mb.face(((x0, ys, zs), (x1, ys, zs), (x1, yb, ztop(yb) - 1.0), (x0, yb, ztop(yb) - 1.0)), under)
    # 後ろの縁
    mb.face(((x0, yb, ztop(yb) - 1.0), (x1, yb, ztop(yb) - 1.0), (x1, yb, ztop(yb)), (x0, yb, ztop(yb))), white)
    # 片持ちの梁(約 9.3 m おき。後ろは深く前は浅い)。写真 p01 のガラスの柱の間隔と同じ
    n = int(round((x1 - x0) / 9.3))
    for i in range(n + 1):
        x = x0 + 0.4 + i * (x1 - x0 - 0.8) / n
        prof = [(ys, zs), (yb + 1.0, zund(yb)), (yb + 1.0, ztop(yb) - 1.0), (ys, zs + 0.6)]
        prof2 = [(ys, zs - 0.2), (yb + 1.0, zund(yb)), (yb + 1.0, ztop(yb) - 1.0), (ys, zs)]
        for (ya, za), (yc, zc) in zip(prof2, prof2[1:] + prof2[:1]):
            mb.face(((x - 0.3, ya, za), (x + 0.3, ya, za), (x + 0.3, yc, zc), (x - 0.3, yc, zc)), steel)
        mb.face([(x - 0.3, y, z) for (y, z) in reversed(prof2)], steel)
        mb.face([(x + 0.3, y, z) for (y, z) in prof2], steel)
        del prof
    # 梁を横につなぐ小梁(梁の下端の線にそって 3 本)
    for t in (0.25, 0.5, 0.75):
        y = _lerp(ys, yb + 1.0, t)
        z = _lerp(zs - 0.2, zund(yb), t)
        mb.box(x0 + 0.4, x1 - 0.4, y - 0.15, y + 0.15, z, z + 0.4, steel)
    # キャットウォーク: 屋根から吊った通路と手すり。灯具は lights.py
    yk, zk, wk = K["y"], K["z"], K["w"]
    mb.box(x0 + 2, x1 - 2, yk - wk / 2, yk + wk / 2, zk - 0.15, zk, steel)
    for s in (-1, 1):
        mb.box(x0 + 2, x1 - 2, yk + s * wk / 2 - 0.03, yk + s * wk / 2 + 0.03, zk + 1.0, zk + 1.06, steel)
    n = int((x1 - x0 - 4) / 6.0)
    for i in range(n + 1):
        x = x0 + 2 + i * (x1 - x0 - 4) / n
        z1 = zs - 0.1 + (yk - ys) * 0.0
        mb.box(x - 0.05, x + 0.05, yk - 0.05, yk + 0.05, zk, z1, steel)
    mb.build("main_roof", c)

    # 妻壁: 前は屋根の下の前寄り (y_ft, z_ft) から斜めに先端 (y_tp, z_tp) へ下り、下の縁は先から後ろへ斜めに上って
    # (bottom)、後ろの角で丸く上へ曲がり (corner)、屋根の後ろの縁へ。下の縁に白い太い縁(写真 Kumagayarugby-03)。
    # 下の縁より下で、もとの水平の縁(z_tp)より上は灰色の壁と白い縦のルーバー
    mb = MB()
    gl = M.get("glass_blue")
    fr = M.get("white_steel")
    rim = M.get("band_white")
    (y_ft, z_ft), (y_tp, z_tp) = G["front_top"], G["tip"]
    (y_bt, z_bt), (y_cn, z_cn) = G["bottom"], G["corner"]
    yb2 = G["back"]
    rw = G["rim"]
    # 丸い角: (y_bt, z_bt) から (y_cn, z_cn) へ、4 分の 1 円に近い曲線(6 分割)
    arc = []
    for i in range(1, 7):
        a_ = (math.pi / 2) * i / 6
        arc.append((y_bt + (y_cn - y_bt) * math.sin(a_), z_bt + (z_cn - z_bt) * (1 - math.cos(a_))))
    bottom = [(y_tp, z_tp), (y_bt, z_bt)] + arc
    zt_b = ztop(y_cn) - 1.0
    for x, s in ((B["x0"], -1), (B["x1"], 1)):
        poly = [(y_ft, ztop(y_ft) - 1.0)] + bottom + [(y_cn, zt_b)]
        for sg in (-1, 1):
            pts = [(x + sg * 0.05, y, z) for (y, z) in poly]
            mb.face(pts if sg > 0 else pts[::-1], gl)
        # 枠(前の斜めの縁)と、下の縁の白い太い縁(外へ 0.4 m 出る)、後ろの縦の縁
        mb.bar((x, y_ft, ztop(y_ft) - 1.0), (x, y_tp, z_tp), 0.35, 0.35, fr)
        for (p0, p1) in zip(bottom[:-1], bottom[1:]):
            mb.bar((x + s * 0.1, p0[0], p0[1] - rw / 2 + 0.15), (x + s * 0.1, p1[0], p1[1] - rw / 2 + 0.15), 0.8, rw, rim)
        mb.bar((x + s * 0.1, y_cn, z_cn), (x + s * 0.1, y_cn, ztop(y_cn)), 0.8, rw, rim)
        mb.box(x - 0.4, x + 0.4, yb2, y_cn - rw / 2 + 0.1, z_tp, ztop(yb2), rim)
        # 縦の桟(約 3 m おき): 上の縁から下の縁まで
        def zbot(y):
            for (p0, p1) in zip(bottom[:-1], bottom[1:]):
                if p1[0] <= y <= p0[0]:
                    return _lerp(p0[1], p1[1], (y - p0[0]) / (p1[0] - p0[0]))
            return z_tp
        k = int((y_tp - y_cn) / 3.0)
        for i in range(1, k + 1):
            y = y_tp - i * (y_tp - y_cn) / (k + 1)
            mb.bar((x, y, zbot(y)), (x, y, ztop(y) - 1.0), 0.15, 0.25, fr)
        for i in range(1, 3):
            t = i / 3
            ya, za = _lerp(y_ft, y_tp, t), _lerp(ztop(y_ft) - 1.0, z_tp, t)
            yc = y_tp - (za - z_tp) / max(1e-6, (z_bt - z_tp)) * (y_tp - y_bt)
            mb.bar((x, ya, za), (x, max(yc, y_cn), za), 0.12, 0.12, fr)
        # 下の縁の下の灰色の壁(1 m 奥へ)と白い縦のルーバー(写真の中ほど)
        xi = x - s * 1.0
        wall = [(y_tp, z_tp)] + bottom[1:] + [(yb2, zt_b), (yb2, z_tp)]
        pts = [(xi, y, z) for (y, z) in wall]
        mb.face(pts if s > 0 else pts[::-1], M.get("wall_grey"))
        for i in range(18):
            y = y_tp - 3.0 - i * 0.55
            if y < y_bt:
                break
            zb_ = zbot(y) - rw
            if zb_ > z_tp + 0.3:
                mb.box(xi + s * 0.05 - 0.04, xi + s * 0.05 + 0.04 + s * 0.3, y - 0.12, y + 0.12, z_tp, zb_, M.get("white_paint"))
    mb.build("main_glass_ends", c)


def _press_roof(c):
    P = config.load()["press_box"]
    R = P["roof"]
    mb = MB()
    sheet = M.get("roof_sheet")
    zt, th = R["z_top"], R["thick"]
    x0, x1, y0, y1 = R["x0"], R["x1"], R["y0"], R["y1"]
    # 上の面は前の縁へ少し下がる。前と左右の縁は細かい波板(灰色)
    mb.box(x0, x1, y0 + 0.4, y1, zt - th, zt, M.get("roof_under"))
    mb.box(x0 - 0.15, x1 + 0.15, y0, y0 + 0.4, zt - th - 0.2, zt, M.get("corrugated"))
    for x in (x0 - 0.15, x1):
        mb.box(x, x + 0.15, y0, y1, zt - th, zt, M.get("corrugated"))
    mb.face(((x0, y0 + 0.4, zt + 0.01), (x1, y0 + 0.4, zt + 0.01), (x1, y1, zt + 0.01), (x0, y1, zt + 0.01)), sheet)
    # 屋根の上のアンテナ(写真)
    mb.cyl((x0 + 6, y1 - 3, zt), (x0 + 6, y1 - 3, zt + 6.0), 0.08, M.get("grey_steel"))
    mb.build("press_roof", c)
