"""⑤座席: 1 脚の形を点の上に並べる。色ごと・スタンドごとに点の集まりを分ける。

色: 紺・青・水色・白の 4 色を、高さに応じた割合(_mix の表 GRAD)で 1 席ずつ細かく混ぜる。下は紺、だんだん青と水色、
一番上に白が混じる。同じ段の中にも色が混ざる(本人の説明と空撮、2026-12-15)。混ぜ方は乱数(種は固定)。本物は規則的ではないので R2 列はやめた。
写真から 1 席ずつ色を読む方法(tools/trace_seats.py)は使わない: 斜めの写真では 1 席が 3〜5 画素で、位置のずれ(2〜4 画素)と
日なた・日陰の読み違いが四角いまだらになり、全体を台無しにした(docs/remaining.md「席の色の失敗」)。
バックスタンドは縦通路の間の 1 ブロックに 1 文字ずつ白い席で文字を描く(下段 KUMAGAYA、上段 SAITAMA)。字は線分で決め、席の升目で太さをそろえる(縦 2 席・横 1 段)。まっすぐ立てる。文字の箱の中の地は紺と青だけ。
メインの上段(stands.upper_treads)は白(写真 p01・SS2)。
"""
import random

import bpy

from . import config, layout, materials as M, stands
from .util import coll

COLORS = ("navy", "blue", "sky", "white")

# 文字は線分の集まり(左下 0,0 〜 右上 1,1)。細い直線の幾何学的な字で、A と M は頂点がとがる(2025-08-16 の写真)
STROKES = {
    "K": [((0, 0), (0, 1)), ((1, 1), (0, 0.42)), ((0.32, 0.6), (1, 0))],
    "U": [((0, 1), (0, 0)), ((0, 0), (1, 0)), ((1, 0), (1, 1))],
    "M": [((0, 0), (0, 1)), ((0, 1), (0.5, 0.3)), ((0.5, 0.3), (1, 1)), ((1, 1), (1, 0))],
    "A": [((0, 0), (0.5, 1)), ((0.5, 1), (1, 0)), ((0.24, 0.4), (0.76, 0.4))],
    "G": [((1, 1), (0, 1)), ((0, 1), (0, 0)), ((0, 0), (1, 0)), ((1, 0), (1, 0.5)), ((1, 0.5), (0.5, 0.5))],
    "Y": [((0, 1), (0.5, 0.5)), ((0.5, 0.5), (1, 1)), ((0.5, 0.5), (0.5, 0))],
    "S": [((1, 1), (0, 1)), ((0, 1), (0, 0.5)), ((0, 0.5), (1, 0.5)), ((1, 0.5), (1, 0)), ((1, 0), (0, 0))],
    "I": [((0.5, 0), (0.5, 1))],
    "T": [((0, 1), (1, 1)), ((0.5, 1), (0.5, 0))],
}
L_COLS = 10        # 文字の幅(席)。1 ブロック 12 席の両脇 1 席を空ける
ROW_SEATS = 2.1    # 1 段の見かけの高さ(席の幅で数えて)。正面から見て段 0.96 m / 席 0.45 m
L_HW = 1.05        # 線の太さの半分(席)。縦の線は 2 席、横の線は 1 段になる


def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / L2))
    ex, ey = ax + t * dx - p[0], ay + t * dy - p[1]
    return (ex * ex + ey * ey) ** 0.5


def _seat_mesh(name, mat):
    """背もたれつきの座席 1 脚(前は -Y)。幅 0.42 m、背もたれ 0.4 m(推定)。"""
    from .util import MB
    mb = MB()
    dark = M.get("dark_steel")
    W0 = 0.21
    mb.box(-W0, W0, -0.20, 0.20, 0.38, 0.44, mat)
    mb.face(((-W0, 0.20, 0.42), (W0, 0.20, 0.42), (W0 - 0.03, 0.27, 0.84), (-W0 + 0.03, 0.27, 0.84)), mat)
    mb.face(((W0, 0.26, 0.42), (-W0, 0.26, 0.42), (-W0 + 0.03, 0.33, 0.84), (W0 - 0.03, 0.33, 0.84)), mat)
    mb.face(((-W0 + 0.03, 0.27, 0.84), (W0 - 0.03, 0.27, 0.84), (W0 - 0.03, 0.33, 0.84), (-W0 + 0.03, 0.33, 0.84)), mat)
    for sg in (-1, 1):
        q = ((sg * W0, 0.20, 0.42), (sg * W0, 0.26, 0.42), (sg * (W0 - 0.03), 0.33, 0.84), (sg * (W0 - 0.03), 0.27, 0.84))
        mb.face(q if sg > 0 else q[::-1], mat)
    mb.box(-0.035, 0.035, 0.02, 0.22, 0.0, 0.38, dark)
    ob = mb.build(name, coll("seat_proto"))
    return ob.data


def _ss(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


GRAD = ((0.00, (0.80, 0.20, 0.00, 0.00)),
        (0.30, (0.45, 0.50, 0.05, 0.00)),
        (0.55, (0.15, 0.60, 0.22, 0.03)),
        (0.80, (0.03, 0.40, 0.42, 0.15)),
        (1.00, (0.00, 0.15, 0.40, 0.45)))


def _mix(f):
    """高さの割合 f(0=最前、1=最上段)での 4 色(紺・青・水色・白)の割合。下は紺、だんだん青と水色、一番上に白が混じる
    (本人の説明と空撮 2026-12-15)。表の間は直線でつなぐ。"""
    f = min(1.0, max(0.0, f))
    for (f0, w0), (f1, w1) in zip(GRAD, GRAD[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            return [a + (b - a) * t for a, b in zip(w0, w1)]
    return list(GRAD[-1][1])


def _pick_v(v, w):
    """しきい値 v で 4 色から選ぶ。"""
    r = v * sum(w)
    for c, x in zip(COLORS, w):
        r -= x
        if r <= 0:
            return c
    return COLORS[-1]


def _letter_mask(name, st):
    """バックスタンドの文字の一覧。文字ごとに、段の範囲・ブロックの中心の u・字の線。斜体にはしない(本物はまっすぐ)。"""
    L = config.load()["seats"].get("letters", {}).get(name)
    if not L:
        return None
    T = [t for t in layout.treads(st) if t["kind"] == "row"]
    A = sorted(layout.aisle_us(st))
    centers = [(p + q) / 2 for p, q in zip(A, A[1:])]
    out = []
    for w in L:
        rows = [t for t in T if t["seg"] == w["seg"]]
        r0, r1 = w["rows"]
        n = len(w["word"])
        for i, ch in enumerate(w["word"]):
            uc = w["x_center"] + (i - (n - 1) / 2) * w["spacing"]
            uc = min(centers, key=lambda c: abs(c - uc))          # 通路の間のブロックの真ん中にそろえる
            out.append(dict(seg=w["seg"], rows=rows, r0=r0, r1=r1, uc=uc, strokes=STROKES[ch]))
    return out


def _in_letter(mask, t, u):
    """t の段の u の席が文字の白か(True)、文字の箱の中の地か(False)、文字の外か(None)。
    席を升目(列 c・段 r)で数え、線分からの距離(段は ROW_SEATS 倍)が L_HW 以下なら白。"""
    pitch = config.load()["seats"]["pitch"]
    for m in mask:
        if t["seg"] != m["seg"] or t not in m["rows"]:
            continue
        k = m["rows"].index(t)
        if not (m["r0"] <= k < m["r1"]):
            continue
        c = (u - m["uc"]) / pitch + (L_COLS - 1) / 2          # 0 〜 L_COLS-1 が文字の列
        if not (-1.6 <= c <= L_COLS + 0.6):
            continue
        n = m["r1"] - m["r0"]
        p = (c, (k - m["r0"]) * ROW_SEATS)
        W = L_COLS - 2                                      # 線の中心が通る範囲: 列 0.5〜W+0.5、段 0〜n-1
        for (x0, y0), (x1, y1) in m["strokes"]:
            a = (0.5 + x0 * W, round(y0 * (n - 1)) * ROW_SEATS)     # 端は段の中心にそろえる(横の線がちょうど 1 段になる)
            b = (0.5 + x1 * W, round(y1 * (n - 1)) * ROW_SEATS)
            if _seg_dist(p, a, b) <= L_HW:
                return True
        return False
    return None


def seat_points(name):
    """スタンドの席 [(u, d, z, 色)](局所座標)。縦通路、両端、出入口の前後をよける。"""
    sc = config.load()["seats"]
    st = layout.stand(name)
    V = layout.voms(st)
    A = layout.aisle_us(st)
    T = layout.treads(st)
    zt = layout.top_z(st)
    mask = _letter_mask(name, st)
    rng = random.Random(sum(map(ord, name)) + 7)
    pts = []
    for t in T:
        if t["kind"] != "row":
            continue
        d = t["d0"] + 0.45
        a, b = layout.u_range(st, d)
        if b - a < 2 * sc["edge_w"] + sc["pitch"]:
            continue
        cuts = [(a - 1, a + sc["edge_w"]), (b - sc["edge_w"], b + 1)]
        for u in A:
            cuts.append((u - sc["aisle_w"] / 2, u + sc["aisle_w"] / 2))
        for v in V:
            if v["d0"] - 1e-6 <= t["d0"] < v["d1"] - 1e-6:
                cuts.append((v["u0"] - 0.35, v["u1"] + 0.35))
        if name == "west":
            P = config.load()["press_box"]
            if st["wall"] + t["d1"] > P["y0"] + 0.05:         # 記者席の箱の下の段は席なし(箱の前面より後ろの段だけ)
                cuts.append((P["x0"] - 0.3, P["x1"] + 0.3))
        f = (t["z"] - st["front_wall_h"]) / max(1e-6, zt - st["front_wall_h"])
        base = _mix(f)
        box = [base[0], base[1] + base[2] + base[3], 0.0, 0.0]   # 文字の箱の中の地: 水色と白を青に
        for (x0, x1) in layout.subtract(a, b, cuts):
            n = int((x1 - x0 + 1e-6) // sc["pitch"])
            if n <= 0:
                continue
            off = x0 + ((x1 - x0) - n * sc["pitch"]) / 2 + sc["pitch"] / 2
            for i in range(n):
                u = off + i * sc["pitch"]
                lt = _in_letter(mask, t, u) if mask is not None else None
                v = rng.random()
                if lt is True:
                    col = "white"
                elif lt is False:
                    col = _pick_v(v, box)
                else:
                    col = _pick_v(v, base)
                pts.append((u, d, t["z"], col))
    return pts


MEDIA_X = 29.5     # メイン上段の中央 X ±29.5 m は白い机の記者席。写真 p01 を正面から読み直した(机の列は上段の幅の約 45 %、±2 m)
UP_BLOCK = 8.25    # 机の外の席は片側 4 ブロック(写真 p01、約 8.25 m おきの縦通路)


def _upper_points():
    """メイン上段の白い席(世界座標)。"""
    sc = config.load()["seats"]
    U = config.load()["main_building"]["upper"]
    pts = []
    rng = random.Random(11)
    for (y0, y1, z) in stands.upper_treads()[1:]:
        x = U["x0"] + sc["edge_w"]
        k = 0
        while x < U["x1"] - sc["edge_w"]:
            a = abs(x) - MEDIA_X
            if a > 0.6 and min(a % UP_BLOCK, UP_BLOCK - a % UP_BLOCK) > 0.45:   # 中央は記者席の机、外は縦通路で 4 ブロック
                col = "white" if rng.random() < 0.45 else "blue"
                pts.append((x, y0 - 0.45, z, col))
            x += sc["pitch"]
            k += 1
    return pts


def build():
    from mathutils import Matrix
    c = coll("seats")
    meshes = {k: _seat_mesh("seat_" + k, M.get("kseat_" + k)) for k in COLORS}
    proto = bpy.data.collections["seat_proto"]
    proto.hide_render = True
    proto.hide_viewport = True
    total = 0
    sets = [(n, seat_points(n), layout.xf(n)) for n in layout.names()]
    # メイン上段は前が -Y を向くので、局所の点を 180 度回して置く(座席の形の前は -Y)
    up = [(-x, -y, z, col) for (x, y, z, col) in _upper_points()]
    sets.append(("east_upper", up, Matrix.Rotation(3.14159265, 4, "Z")))
    for name, pts, xf in sets:
        total += len(pts)
        groups = {k: [] for k in COLORS}
        for p in pts:
            groups[p[3]].append(p[:3])
        print("[seats] %-10s %5d 席(%s)" % (name, len(pts), "、".join("%s %d" % (k, len(v)) for k, v in groups.items())))
        for col, plist in groups.items():
            if not plist:
                continue
            me = bpy.data.meshes.new("seatpts_%s_%s" % (name, col))
            me.from_pydata(plist, [], [])
            ob = bpy.data.objects.new(me.name, me)
            ob.matrix_world = xf
            c.objects.link(ob)
            ob.instance_type = "VERTS"
            child = bpy.data.objects.new("seat_%s_%s" % (name, col), meshes[col])
            c.objects.link(child)
            child.parent = ob
    print("[seats] 合計 %d 席(公式 約 24,000、コトブキ 23,706)" % total)
    # 記者席の白い机(段ごとに 1 本の長い机と、その後ろの白い席)
    from .util import MB
    mb = MB()
    for (y0, y1, z) in stands.upper_treads()[1:]:
        mb.box(-MEDIA_X, MEDIA_X, y0 - 0.35, y0 - 0.05, z + 0.72, z + 0.78, M.get("white_paint"))
        mb.box(-MEDIA_X, MEDIA_X, y0 - 0.33, y0 - 0.07, z + 0.1, z + 0.72, M.get("white_paint"))
    mb.build("media_desks", c)
