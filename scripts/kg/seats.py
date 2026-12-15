"""⑤座席: 1 脚の形を点の上に並べる。色ごと・スタンドごとに点の集まりを分ける。

色: 紺・青・水色・白の 4 色を、高さに応じた割合(_mix の表 GRAD)で 1 席ずつ細かく混ぜる。下は紺、だんだん青と水色、
一番上に白が混じる。同じ段の中にも色が混ざる(本人の説明と空撮、2026-12-15)。混ぜ方は R2 列(_dither)で、種は固定。
写真から 1 席ずつ色を読む方法(tools/trace_seats.py)は使わない: 斜めの写真では 1 席が 3〜5 画素で、位置のずれ(2〜4 画素)と
日なた・日陰の読み違いが四角いまだらになり、全体を台無しにした(docs/remaining.md「席の色の失敗」)。
バックスタンドは縦通路の間の 1 ブロックに 1 文字ずつ白い席で文字を描く(下段 KUMAGAYA、上段 SAITAMA)。文字の箱の中の地は紺と青だけ。
メインの上段(stands.upper_treads)は白(写真 p01・SS2)。
"""
import random

import bpy

from . import config, layout, materials as M, stands
from .util import coll

COLORS = ("navy", "blue", "sky", "white")

# 5 x 7 の文字(上の行から)。1 が白い席
FONT = {
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "A": ["00100", "01010", "01010", "10001", "11111", "10001", "10001"],   # 上がとがった A(写真)
    "G": ["01110", "10001", "10000", "10011", "10001", "10001", "01110"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "I": ["00100", "00100", "00100", "00100", "00100", "00100", "00100"],   # 写真の I は縦の線だけ
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
}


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


def _dither(k, u, pitch, rng):
    """1 席ずつのしきい値(0〜1)。R2 列で、近い席どうしが同じ色に固まらないよう均等に散らす(小さい揺らぎつき)。"""
    i = round(u / pitch)
    return (0.5 + i * 0.7548776662 + k * 0.5698402910 + 0.12 * rng.random()) % 1.0


def _pick_v(v, w):
    """しきい値 v で 4 色から選ぶ。"""
    r = v * sum(w)
    for c, x in zip(COLORS, w):
        r -= x
        if r <= 0:
            return c
    return COLORS[-1]


def _letter_mask(name, st):
    """バックスタンドの文字の一覧。文字ごとに、段の範囲・中心の u・幅・斜体のずれ・字形。"""
    L = config.load()["seats"].get("letters", {}).get(name)
    if not L:
        return None
    T = [t for t in layout.treads(st) if t["kind"] == "row"]
    out = []
    for w in L:
        rows = [t for t in T if t["seg"] == w["seg"]]
        r0, r1 = w["rows"]
        n = len(w["word"])
        for i, ch in enumerate(w["word"]):
            uc = w["x_center"] + (i - (n - 1) / 2) * w["spacing"]
            out.append(dict(seg=w["seg"], rows=rows, r0=r0, r1=r1, uc=uc, w=w["spacing"] * w.get("fill", 0.78),
                            slant=w["slant"], glyph=FONT[ch]))
    return out


def _in_letter(mask, t, u):
    """t の段の u の席が文字の白か(True)、文字の箱の中の地か(False)、文字の外か(None)。"""
    for m in mask:
        if t["seg"] != m["seg"] or t not in m["rows"]:
            continue
        k = m["rows"].index(t)
        if not (m["r0"] <= k < m["r1"]):
            continue
        fy = (k - m["r0"] + 0.5) / (m["r1"] - m["r0"])       # 0=下、1=上
        uc = m["uc"] + (fy - 0.5) * m["slant"]
        j = (u - (uc - m["w"] / 2)) / m["w"] * 5
        if not (0 <= j < 5):
            continue
        row = min(6, int((1 - fy) * 7))
        return m["glyph"][row][int(j)] == "1"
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
        k = T.index(t)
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
                v = _dither(k, u, sc["pitch"], rng)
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
